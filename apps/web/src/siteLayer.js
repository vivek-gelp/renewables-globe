// Map and panel wiring for site screening (src/site.js has the rule and the report). The cells are only
// downloaded when someone opens the layer (about 3 MB), then scored in the browser on every weight change.
import * as maplibregl from 'maplibre-gl';
import { escapeHtml } from './format.js';
import { request } from './readiness.js';
import { markVisit } from './analytics.js';
import { DEFAULT_WEIGHTS, FACTOR_LABEL, FACTORS, cellAt, decode, indexAt, paint, reportHtml, scoreAll, topShare } from './site.js';

function toDataUrl(site, px) {
  const cv = document.createElement('canvas');
  cv.width = site.meta.nx;
  cv.height = site.meta.ny;
  cv.getContext('2d').putImageData(new ImageData(px, site.meta.nx, site.meta.ny), 0, 0);
  return cv.toDataURL('image/png');
}

// One line per source and licence for the page's sources list (Copernicus asks for its full credit line).
export function siteSourceLines(meta) {
  return Object.values(meta.sources || {})
    .filter((s) => s && s.url && s.licence)
    .map((s) => `<li><a href="${escapeHtml(s.url)}" target="_blank" rel="noopener">${escapeHtml(s.url.replace(/^https?:\/\/(www\.)?/, '').split('/')[0])}</a>: ${escapeHtml(s.licence)} (site screening)</li>`)
    .join('');
}

async function getJson(url) {
  return fetch(url).then((r) => (r.ok ? r.json() : null)).catch(() => null);
}

export async function setupSite(map, el, data, onSources = () => {}) {
  // states with files (site_states.json, written by build_site); older builds had Tamil Nadu only
  const list = (await getJson(`${data}/site_states.json`)) || [{ code: 'tn', name: 'Tamil Nadu' }];
  const metas = {};
  const cells = {};
  let state = list[0]?.code;
  let meta = state && await getJson(`${data}/site_${state}.json`);
  if (!meta || !Array.isArray(meta.columns)) return;
  metas[state] = meta;
  el.hidden = false;
  onSources(siteSourceLines(meta));
  const weights = { ...DEFAULT_WEIGHTS };
  let site = null;
  let shown = false;
  const box = () => [meta.bbox[0], meta.bbox[1], meta.bbox[0] + meta.nx * meta.step, meta.bbox[1] + meta.ny * meta.step];

  function render(stats = '') {
    const v = meta.validation || {};
    const left = v.left_out_inexact ?? (v.plants_in_state != null && v.plants != null ? v.plants_in_state - v.plants : null);
    const picker = list.length > 1
      ? `<div class="ask"><label for="site-state">State</label><select id="site-state">${list.map((s) => `<option value="${escapeHtml(s.code)}"${s.code === state ? ' selected' : ''}>${escapeHtml(s.name)}</option>`).join('')}</select></div>`
      : '';
    el.innerHTML = `<h2>Site screening: ${escapeHtml(meta.state)} (preview)</h2>
      ${picker}
      <p class="note">About 1 km cells scored on slope, low-lying ground, open land and distance to the grid, for a ${escapeHtml(request.mw)} MW plant (plant size is set in the India grid view). Screening only, not a site assessment.</p>
      <button id="site-toggle" class="btn primary" aria-pressed="${shown}">${shown ? 'Hide' : 'Show'} on the map</button>
      ${shown ? `<div class="weights">${FACTORS.map((k) => `<label>${escapeHtml(FACTOR_LABEL[k])} <input type="range" min="0" max="10" step="1" data-w="${k}" value="${weights[k]}" /> <b>${weights[k]}</b></label>`).join('')}</div>` : ''}
      <p class="note" id="site-stats">${stats}</p>
      <p class="note">Check against reality: of ${escapeHtml(v.plants ?? '?')} operating solar plants in ${escapeHtml(meta.state)} with exact locations (GEM${left ? `; ${escapeHtml(left)} of ${escapeHtml(v.plants_in_state)} left out for inexact locations` : ''}), the median sits at the ${escapeHtml(v.median_percentile ?? '?')}th percentile of cell scores and ${Math.round((v.share_in_top_30pct || 0) * 100)}% are in the top 30%. Not scored yet: ${escapeHtml((meta.not_scored || []).join('; '))}.</p>`;
    el.querySelector('#site-toggle').addEventListener('click', toggle);
    el.querySelector('#site-state')?.addEventListener('change', (e) => switchState(e.target.value));
    el.querySelectorAll('[data-w]').forEach((inp) => inp.addEventListener('change', () => {
      weights[inp.dataset.w] = Number(inp.value);
      redraw();
    }));
  }

  function redraw() {
    const [x0, y0, x1, y1] = box();
    const scores = scoreAll(site, weights, request.mw);
    const url = toDataUrl(site, paint(site, scores));
    const coordinates = [[x0, y1], [x1, y1], [x1, y0], [x0, y0]];
    const src = map.getSource('site');
    if (src) src.updateImage({ url, coordinates });
    else {
      map.addSource('site', { type: 'image', url, coordinates });
      map.addLayer({ id: 'site', type: 'raster', source: 'site', paint: { 'raster-resampling': 'nearest', 'raster-opacity': 0.85 } });
    }
    render(`${Math.round(topShare(scores) * 100)}% of ${meta.n.toLocaleString()} cells score 70 or more with these weights. Click a cell for its report.`);
    window.__siteReady = true;
    window.__siteState = state;
  }

  async function loadCells() {
    if (!cells[state]) cells[state] = decode(meta, await fetch(`${data}/site_${state}.bin`).then((r) => r.arrayBuffer()));
    site = cells[state];
  }

  async function switchState(code) {
    const m = metas[code] || await getJson(`${data}/site_${code}.json`);
    if (!m || !Array.isArray(m.columns)) return;
    metas[code] = m;
    state = code;
    meta = m;
    window.__siteReady = false;
    if (!shown) { site = null; render(); return; }
    await loadCells();
    redraw();
    const [x0, y0, x1, y1] = box();
    map.fitBounds([[x0, y0], [x1, y1]], { padding: 30, duration: 0 });
  }

  async function toggle() {
    shown = !shown;
    if (shown) {
      markVisit('/india/site');
      await loadCells();
      redraw();
      const [x0, y0, x1, y1] = box();
      map.fitBounds([[x0, y0], [x1, y1]], { padding: 30, duration: 0 });
    } else {
      if (map.getLayer('site')) map.setLayoutProperty('site', 'visibility', 'none');
      render();
      return;
    }
    if (map.getLayer('site')) map.setLayoutProperty('site', 'visibility', 'visible');
  }

  map.on('click', (e) => {
    if (!shown || !site) return;
    const i = indexAt(site, e.lngLat.lng, e.lngLat.lat);
    if (i < 0) return;
    new maplibregl.Popup({ closeButton: true, maxWidth: '340px' })
      .setLngLat(e.lngLat).setHTML(reportHtml(site, cellAt(site, i), weights, request.mw)).addTo(map);
  });
  render();
}
