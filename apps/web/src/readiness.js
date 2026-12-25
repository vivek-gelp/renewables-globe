// India connection readiness panel (milestone 1): national margin trend and a searchable substation list.
// Cards come from services/jobs/build_readiness; every figure links to its CTUIL PDF.
import { escapeHtml, mw } from './format.js';
import { loadWatched, renderChanges, toggleWatched, watchButton } from './watch.js';
import { markVisit } from './analytics.js';

const STATUS_LABEL = { green: 'Room', amber: 'Tight', red: 'Full', grey: 'Not yet set' };

export function statusChip(status) {
  return `<span class="chip ${escapeHtml(status)}">${STATUS_LABEL[status] || escapeHtml(status)}</span>`;
}

export const STALE_DAYS = 180;
const f0 = (v) => Number(v).toFixed(0);

export function daysOld(isoDate, today = new Date()) {
  const t = Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), today.getUTCDate());
  return Math.round((t - Date.parse(`${isoDate}T00:00:00Z`)) / 86400000);
}

/** Same rule as features/grid_readiness status_for (parity: tests/fixtures/readiness_cases.json). */
export function statusFor(margin, queue, bays, days, requestedMw, hour) {
  const reasons = [];
  let status;
  if (days > STALE_DAYS) {
    status = 'grey';
    reasons.push(`last CTUIL figure is ${days} days old`);
  } else if (margin == null) {
    status = 'grey';
    reasons.push('no margin figure in the latest declaration');
  } else if (margin < requestedMw) {
    status = 'red';
    reasons.push(`${hour}-hour margin ${f0(margin)} MW is below the ${f0(requestedMw)} MW asked`);
  } else {
    status = 'green';
    reasons.push(`${hour}-hour margin ${f0(margin)} MW covers ${f0(requestedMw)} MW`);
    if (bays === 0) {
      status = 'amber';
      reasons.push('no free bays declared');
    }
    if (queue != null && margin - queue < requestedMw) {
      status = 'amber';
      reasons.push(`${f0(queue)} MW under process ahead of you would leave ${f0(Math.max(margin - queue, 0))} MW`);
    }
  }
  return { status, reasons };
}

/** A served card re-judged for the user's MW request. */
export function judge(c, requestedMw, today = new Date()) {
  return { ...c, ...statusFor(c.margin_mw, c.under_process_mw, c.bays_free, daysOld(c.as_of, today), requestedMw, c.hour) };
}

// The request the user typed (MW and hour type); popups on the map use the same request.
export const request = { mw: 50, hour: 'solar' };
const ORDER = { green: 0, amber: 1, red: 2, grey: 3 };

/** Small SVG line of margin over time; points link to nothing, the card links the PDF. */
export function sparkline(history, w = 220, h = 44) {
  const pts = (history || []).filter((p) => p.margin_mw != null);
  if (pts.length < 2) return '';
  const t = pts.map((p) => Date.parse(p.as_of));
  const v = pts.map((p) => p.margin_mw);
  const t0 = Math.min(...t); const t1 = Math.max(...t);
  const vmax = Math.max(...v, 1);
  const x = (i) => (t1 === t0 ? 0 : ((t[i] - t0) / (t1 - t0)) * (w - 8) + 4);
  const y = (i) => h - 4 - (v[i] / vmax) * (h - 8);
  const d = pts.map((_, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(i).toFixed(1)}`).join('');
  const dots = pts.map((p, i) => `<circle class="${p.kind ? 'before' : ''}" cx="${x(i).toFixed(1)}" cy="${y(i).toFixed(1)}" r="2"><title>${escapeHtml(p.as_of)}: ${mw(p.margin_mw)}${p.kind ? ` (${escapeHtml(p.kind)})` : ''}</title></circle>`).join('');
  return `<svg class="spark" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}" role="img" aria-label="Margin history, ${pts.length} declarations from ${escapeHtml(pts[0].as_of)} to ${escapeHtml(pts[pts.length - 1].as_of)}"><path d="${d}"/>${dots}</svg>`
    + `<div class="axis" style="width:${w}px"><span>${escapeHtml(pts[0].as_of.slice(0, 7))}</span><span>max ${mw(vmax)}</span><span>${escapeHtml(pts[pts.length - 1].as_of.slice(0, 7))}</span></div>`;
}

/** One substation's margin over time for an hour type: the monthly whole-station figures (Dec 2023 to
 * Aug 2025, one margin for any hour) followed by the Annex-C declarations for that hour. */
const BUS_SECTION = /\b(bus section|sec)[\s-]*[ivx\d]+\b/i;

/** Visible note under a chart whose hollow points are the whole station, not this bus section. */
export function historyNote(s) {
  if (!(s.monthly_history || []).length || !BUS_SECTION.test(s.display_name || '')) return '';
  return '<div class="sub">Hollow points are the whole station, all bus sections and planned phases together, from CTUIL\'s monthly files.</div>';
}

export function historyFor(s, hour) {
  const before = (s.monthly_history || []).map((p) => ({ ...p, kind: 'monthly, whole station, any hour' }));
  return [...before, ...(s[hour].history || [])];
}

/** All-India margin: monthly totals, then the declarations' totals for the hour type. */
export function nationalHistory(doc, hour) {
  const before = (doc.monthly_totals || []).map((p) => ({ ...p, kind: 'monthly, any hour' }));
  const key = hour === 'solar' ? 'margin_solar_mw' : 'margin_nonsolar_mw';
  return [...before, ...doc.declarations.map((d) => ({ as_of: d.as_of, margin_mw: d.total[key] }))];
}

/** Cards in the latest declaration, judged for the request and sorted best first. */
export function rankCards(doc, req = request, query = '', today = new Date()) {
  const q = query.trim().toLowerCase();
  return doc.substations
    .filter((s) => s.in_latest)
    .filter((s) => !q || `${s.display_name} ${s.state}`.toLowerCase().includes(q))
    .map((s) => ({ s, c: judge(s[req.hour], req.mw, today) }))
    .sort((a, b) => ORDER[a.c.status] - ORDER[b.c.status] || (b.c.margin_mw ?? -1) - (a.c.margin_mw ?? -1));
}

/** Headroom bar: margin on one scale for the whole list, with a tick at the plant size asked. */
export function headroomBar(margin, requestedMw, scaleMax, status) {
  if (margin == null || !(scaleMax > 0)) return '';
  const pct = (v) => Math.max(0, Math.min(100, (v / scaleMax) * 100)).toFixed(1);
  return `<div class="bar ${escapeHtml(status)}" role="img" aria-label="Margin ${escapeHtml(mw(margin))} against ${escapeHtml(mw(requestedMw))} asked"><span class="fill" style="width:${pct(margin)}%"></span><span class="tick" style="left:${pct(requestedMw)}%"></span></div>`;
}

/** States in the latest declaration, for the filter. */
export function statesIn(doc) {
  return [...new Set(doc.substations.filter((s) => s.in_latest).map((s) => s.state).filter(Boolean))].sort();
}

const sentence = (t) => (t ? t[0].toUpperCase() + t.slice(1) : t);

// filters the user set in the India view (state, only those with room)
const filters = { state: '', fitOnly: false };

export function renderReadiness(el, doc, query = '', changes = null) {
  const req = request;
  const watched = loadWatched();
  const hour = req.hour;
  const decls = doc.declarations;
  const trend = decls.map((d) => `<li><a href="${escapeHtml(d.url)}" target="_blank" rel="noopener">${escapeHtml(d.as_of)}</a>`
    + `<span class="num">${d.total.margin_solar_mw != null ? `${mw(d.total.margin_solar_mw)} solar · ${mw(d.total.margin_nonsolar_mw)} non-solar` : `${mw(d.total.margin_mw)} (one margin)`}</span></li>`).join('');
  const ranked = rankCards(doc, req, query).filter((r) => !filters.state || r.s.state === filters.state);
  const fits = ranked.filter((r) => r.c.status === 'green').length;
  const listed = filters.fitOnly ? ranked.filter((r) => r.c.status === 'green') : ranked;
  // watched substations first, so they are always in the list
  const shown = [...listed.filter((r) => watched.includes(r.s.name)), ...listed.filter((r) => !watched.includes(r.s.name))].slice(0, 80);
  const scaleMax = Math.max(req.mw, ...shown.map((r) => r.c.margin_mw ?? 0));
  const hourWord = hour === 'solar' ? 'solar-hour' : 'non-solar-hour';
  const list = shown.map(({ s, c }) => {
    const trendTxt = c.trend_mw_per_month != null && c.trend_mw_per_month < 0
      ? `Falling ${mw(-c.trend_mw_per_month)} a month${c.months_to_full != null ? `, full in about ${c.months_to_full} months at that rate` : ''}. ` : '';
    return `<li class="card">
      <div class="card-top">${statusChip(c.status)}<b>${escapeHtml(s.display_name)}</b>${watchButton(s.name, watched)}</div>
      <div class="fig">${c.margin_mw != null ? `${mw(c.margin_mw)} <span class="muted">${hourWord} margin</span>` : '<span class="muted">Margin not yet determined</span>'}${c.bays_free != null ? ` · ${c.bays_free} <span class="muted">free bays</span>` : ''} <span class="muted">· ${escapeHtml(s.state || '')}</span></div>
      ${headroomBar(c.margin_mw, req.mw, scaleMax, c.status)}
      <details data-key="${escapeHtml(s.name)}"><summary>Why, history and source</summary>
        <div class="sub">${escapeHtml(trendTxt)}${escapeHtml(sentence(c.reasons.join('; ')))}.</div>
        ${sparkline(historyFor(s, hour))}${historyNote(s)}
        <div class="sub"><a href="${escapeHtml(c.source_url)}" target="_blank" rel="noopener">CTUIL declaration of ${escapeHtml(c.as_of)}, page ${escapeHtml(c.source_page)}</a></div>
      </details></li>`;
  }).join('');
  const states = statesIn(doc);
  el.innerHTML = `
    <h2>Connection margin at ISTS substations</h2>
    <div class="ask">
      <label for="ss-mw">Plant size (MW)</label><input id="ss-mw" type="number" inputmode="numeric" min="1" max="5000" step="1" value="${escapeHtml(req.mw)}" />
      <label for="ss-state">State</label><select id="ss-state"><option value="">All states</option>${states.map((st) => `<option${st === filters.state ? ' selected' : ''}>${escapeHtml(st)}</option>`).join('')}</select>
      <label for="ss-q">Search</label><input id="ss-q" type="search" placeholder="Substation name" value="${escapeHtml(query)}" />
    </div>
    <div class="seg" role="group" aria-label="Hours"><button data-hour="solar" aria-pressed="${hour === 'solar'}">Solar hours</button><button data-hour="nonsolar" aria-pressed="${hour !== 'solar'}">Non-solar hours</button></div>
    <label class="toggle"><input type="checkbox" id="ss-fit"${filters.fitOnly ? ' checked' : ''} /> Only substations with room</label>
    <p class="note" id="ss-count"><b>${fits}</b> of ${ranked.length} substations have room for ${escapeHtml(req.mw)} MW in ${hour === 'solar' ? 'solar' : 'non-solar'} hours, by the latest declaration. Bars share one scale; the black tick is your plant size. Indicative only: CTUIL decides on application.</p>
    <ul class="cards">${list}</ul>
    ${listed.length > shown.length ? `<p class="note">Showing the first ${shown.length} of ${listed.length}. Search or pick a state to see the rest.</p>` : ''}
    ${(() => { const ch = renderChanges(changes, watched); return ch ? `<details data-key="#changes"${watched.length ? ' open' : ''}><summary>What changed in the latest declaration</summary>${ch}</details>` : ''; })()}
    <details data-key="#national"><summary>All-India margin since Dec 2023</summary>
      <p class="note">Hollow points are CTUIL's monthly figures, before it split solar and non-solar hours in Aug 2026.</p>
      ${sparkline(nationalHistory(doc, hour), 300, 56)}
      <p class="note">Latest declarations:</p>
      <ol class="decls">${trend}</ol>
    </details>`;
  if (!el.dataset.counted) {
    // the first interaction with the India panel counts as a click into the readiness cards
    el.dataset.counted = '1';
    el.addEventListener('click', () => markVisit('/india'));
    el.addEventListener('input', () => markVisit('/india'));
  }
  // A re-render replaces the list: keep what the user had opened, and their place in it
  const rerender = () => {
    const open = new Map([...el.querySelectorAll('details[data-key]')].map((d) => [d.dataset.key, d.open]));
    const scroller = el.closest('.views');
    const top = scroller?.scrollTop;
    renderReadiness(el, doc, el.querySelector('#ss-q').value, changes);
    el.querySelectorAll('details[data-key]').forEach((d) => { if (open.has(d.dataset.key)) d.open = open.get(d.dataset.key); });
    if (scroller) scroller.scrollTop = top;
  };
  el.querySelectorAll('[data-hour]').forEach((b) => b.addEventListener('click', () => {
    req.hour = b.dataset.hour;
    rerender();
    el.querySelector(`[data-hour="${req.hour}"]`).focus();
  }));
  el.querySelectorAll('[data-watch]').forEach((b) => b.addEventListener('click', () => {
    const name = b.dataset.watch;
    toggleWatched(name);
    markVisit('/india/watch');
    rerender();
    [...el.querySelectorAll('[data-watch]')].find((x) => x.dataset.watch === name)?.focus({ preventScroll: true });
  }));
  const keepFocus = (id, fn) => (e) => {
    const pos = e.target.selectionStart;
    fn(e);
    rerender();
    const input = el.querySelector(id);
    input.focus();
    if (pos != null && input.type === 'search') input.setSelectionRange(pos, pos);
  };
  el.querySelector('#ss-q').addEventListener('input', keepFocus('#ss-q', () => {}));
  el.querySelector('#ss-mw').addEventListener('change', keepFocus('#ss-mw', (e) => {
    const v = Number(e.target.value);
    if (Number.isFinite(v) && v > 0 && v <= 5000) req.mw = v;
  }));
  el.querySelector('#ss-state').addEventListener('change', keepFocus('#ss-state', (e) => { filters.state = e.target.value; }));
  el.querySelector('#ss-fit').addEventListener('change', keepFocus('#ss-fit', (e) => { filters.fitOnly = e.target.checked; }));
}
