// India grid layer (milestone 3): OSM lines and substations at 220 kV and above, from
// services/jobs/build_grid. A substation matched to a CTUIL name opens its readiness card.
// The rest of the world is in gridWorld.js; its substations use the same popup without the CTUIL lines.
import { historyFor, historyNote, judge, request, sparkline, statusChip } from './readiness.js';
import { ageLabel, escapeHtml, mw } from './format.js';

export const KV_COLORS = [[765, '#ff6b6b'], [400, '#f59f00'], [220, '#748ffc']];

// MapLibre colour expression on voltage_kv / max_kv
export function kvColor(prop) {
  return ['step', ['coalesce', ['get', prop], 0], '#495057', 220, '#748ffc', 330, '#f59f00', 600, '#ff6b6b'];
}

export function cardFor(doc, ctuilName) {
  if (!doc || !ctuilName) return null;
  return doc.substations.find((s) => s.display_name === ctuilName && s.in_latest) || null;
}

export function substationHtml(p, readinessDoc) {
  const osmUrl = `https://www.openstreetmap.org/${{ n: 'node', w: 'way', r: 'relation' }[String(p.osm_id)[0]]}/${String(p.osm_id).slice(1)}`;
  const c = cardFor(readinessDoc, p.ctuil_name);
  const ready = c
    ? ['solar', 'nonsolar'].map((h) => {
      const x = judge(c[h], request.mw);
      const margin = x.margin_mw != null ? mw(x.margin_mw) : 'not yet determined';
      return `<div class="row"><span>${h === 'solar' ? 'Solar hours' : 'Non-solar hours'}</span><span>${statusChip(x.status)} ${margin}</span></div>`;
    }).join('') + `<div class="sub">For a ${escapeHtml(request.mw)} MW plant (change it in the India panel).</div>${sparkline(historyFor(c, request.hour))}${historyNote(c)}<div class="sub">CTUIL "${escapeHtml(c.display_name)}", <a href="${escapeHtml(c.solar.source_url)}" target="_blank" rel="noopener">declaration of ${escapeHtml(c.solar.as_of)}</a>. Matched by name to this OSM substation; check the location before relying on it.</div>`
    : p.world ? '' : '<div class="sub">Not an ISTS connection point in the latest CTUIL declaration, or its name did not match.</div>';
  return `<div class="popup"><h3>${escapeHtml(p.name || 'Unnamed substation')}</h3>
    <div class="row"><span>Voltage</span><span>${escapeHtml(p.voltages || p.max_kv)} kV</span></div>
    ${p.operator ? `<div class="row"><span>Operator</span><span>${escapeHtml(p.operator)}</span></div>` : ''}
    <div class="row"><span>Record date</span><span>${escapeHtml(p.as_of)} (${ageLabel(p.as_of)})</span></div>
    <div class="row"><span>Source</span><span><a href="${osmUrl}" target="_blank" rel="noopener">OpenStreetMap</a> (ODbL)</span></div>
    ${ready}</div>`;
}
