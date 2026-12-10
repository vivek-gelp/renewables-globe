// India connection readiness panel (milestone 1): national margin trend and a searchable substation list.
// Cards come from services/jobs/build_readiness.py; every figure links to its CTUIL PDF.
import { escapeHtml, mw } from './format.js';

const STATUS_LABEL = { green: 'Room', amber: 'Tight', red: 'Full', grey: 'Not yet set' };

export function statusChip(status) {
  return `<span class="chip ${escapeHtml(status)}">${STATUS_LABEL[status] || escapeHtml(status)}</span>`;
}

export function renderReadiness(el, doc, hour = 'solar', query = '') {
  const decls = doc.declarations;
  const trend = decls.map((d) => `<li><a href="${escapeHtml(d.url)}" target="_blank" rel="noopener">${escapeHtml(d.as_of)}</a>`
    + `<span>${mw(d.total.margin_solar_mw)} solar · ${mw(d.total.margin_nonsolar_mw)} non-solar</span></li>`).join('');
  const q = query.trim().toLowerCase();
  const subs = doc.substations
    .filter((s) => s.in_latest)
    .filter((s) => !q || `${s.display_name} ${s.state}`.toLowerCase().includes(q))
    .sort((a, b) => (b[hour].margin_mw ?? -1) - (a[hour].margin_mw ?? -1));
  const list = subs.slice(0, 60).map((s) => {
    const c = s[hour];
    const trendTxt = c.trend_mw_per_month != null && c.trend_mw_per_month < 0
      ? ` · falling ${mw(-c.trend_mw_per_month)}/month${c.months_to_full != null ? `, full in ~${c.months_to_full} months at that rate (from ${c.history.length} declarations)` : ''}` : '';
    return `<li class="card">${statusChip(c.status)} <b>${escapeHtml(s.display_name)}</b> <small>${escapeHtml(s.state || '')}</small>
      <div class="sub">${c.margin_mw != null ? `${mw(c.margin_mw)} ${hour === 'solar' ? 'solar-hour' : 'non-solar-hour'} margin` : 'Margin not yet determined'}${trendTxt}</div>
      <div class="sub">${c.reasons.map(escapeHtml).join('; ')} · <a href="${escapeHtml(c.source_url)}" target="_blank" rel="noopener">CTUIL ${escapeHtml(c.as_of)}, p.${c.source_page}</a></div></li>`;
  }).join('');
  el.innerHTML = `
    <h2>India: ISTS connection margin</h2>
    <p class="note">All-India margin by CTUIL declaration:</p>
    <ol class="decls">${trend}</ol>
    <div class="seg"><button data-hour="solar" class="${hour === 'solar' ? 'on' : ''}">Solar hours</button><button data-hour="nonsolar" class="${hour === 'nonsolar' ? 'on' : ''}">Non-solar hours</button></div>
    <input id="ss-q" type="search" placeholder="Search substation or state" value="${escapeHtml(query)}" />
    <p class="note">Status for a ${doc.requested_mw} MW request. ${subs.length} substations in the latest declaration.</p>
    <ul class="cards">${list}</ul>`;
  el.querySelectorAll('[data-hour]').forEach((b) => b.addEventListener('click', () => renderReadiness(el, doc, b.dataset.hour, el.querySelector('#ss-q').value)));
  el.querySelector('#ss-q').addEventListener('input', (e) => {
    const pos = e.target.selectionStart;
    renderReadiness(el, doc, hour, e.target.value);
    const input = el.querySelector('#ss-q');
    input.focus();
    input.setSelectionRange(pos, pos);
  });
}
