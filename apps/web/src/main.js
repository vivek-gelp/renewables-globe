import '@fontsource/ibm-plex-sans/400.css';
import '@fontsource/ibm-plex-sans/500.css';
import '@fontsource/ibm-plex-sans/600.css';
import '@fontsource/ibm-plex-mono/400.css';
import '@fontsource/ibm-plex-mono/500.css';
import * as maplibregl from 'maplibre-gl';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url';
import countries from './data/countries_ne_ind.json';
import { currentHour, estimateClearsky } from './clearsky.js';
import { renderReadiness } from './readiness.js';
import { deepLinkQuery } from './watch.js';
import { setupSite } from './siteLayer.js';
import { markVisit, startAnalytics } from './analytics.js';
import { startErrorTracking } from './errors.js';
import { setupViews } from './views.js';

startErrorTracking();
startAnalytics();
const views = setupViews();

// Sources and licences: the base list from meta.json plus one line per optional layer (grid, CTUIL),
// whichever loads first, so a late base render never drops a layer's line.
const sourceLines = { base: '', extra: new Map() };
function renderSources() {
  const el = document.getElementById('sources');
  if (el) el.innerHTML = sourceLines.base + [...sourceLines.extra.values()].join('');
}
function addSource(key, html) {
  sourceLines.extra.set(key, html);
  renderSources();
}
import { SUBSTATION_FILL, kvColor, substationHtml } from './grid.js';
import { FAILED_NOTE, WORLD_LAYERS, SUBSTATION_ZOOM, addWorldGrid, backboneFirst, gridNote, kvLegend, lineOpacity, lineWidth } from './gridWorld.js';
import { estimateRow, weatherFor } from './weather.js';
import { TECH_COLORS, ageLabel, escapeHtml, methodLabel, mw } from './format.js';

maplibregl.setWorkerUrl(workerUrl);

const DATA = import.meta.env.VITE_DATA_BASE || '/data';
const REPORT_EMAIL = import.meta.env.VITE_REPORT_EMAIL || '';
const REFRESH_MS = 10 * 60 * 1000;

const map = new maplibregl.Map({
  container: 'map',
  center: [78, 22],
  zoom: 2.2,
  attributionControl: false,
  style: {
    version: 8,
    projection: { type: 'globe' },
    // Steel Survey (DESIGN.md): pale steel sky, survey-sheet land, grey-blue sea
    sky: { 'sky-color': '#d2dae1', 'horizon-color': '#eef2f5', 'fog-color': '#d2dae1',
      'atmosphere-blend': ['interpolate', ['linear'], ['zoom'], 0, 0.6, 5, 0.6, 7, 0] },
    sources: {
      countries: { type: 'geojson', data: countries, attribution: 'Natural Earth (public domain), India boundary as per Survey of India' },
    },
    layers: [
      { id: 'bg', type: 'background', paint: { 'background-color': '#c3ccd4' } },
      { id: 'land', type: 'fill', source: 'countries', paint: { 'fill-color': '#eef1f4' } },
      { id: 'borders', type: 'line', source: 'countries', paint: { 'line-color': '#8d99a4', 'line-width': 0.7 } },
    ],
  },
});
window.__map = map; // for the smoke test
map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right');
// Attribution: collapsed to its (i) button so it never covers the panel or the focus order; on a phone the
// panel is a bottom sheet, so the credit sits top-left instead.
const phoneMedia = window.matchMedia('(max-width: 640px)');
const phone = phoneMedia.matches;
map.addControl(new maplibregl.AttributionControl({ compact: true }), phone ? 'top-left' : 'bottom-right');
// Centre the globe in the space the panel leaves free: beside it, or above the peeking sheet on a phone
function clearOfPanel() {
  const { offsetLeft, offsetWidth } = document.getElementById('panel');
  map.setPadding(phoneMedia.matches ? { left: 0, bottom: 120 } : { left: offsetLeft + offsetWidth, bottom: 0 });
}
clearOfPanel();
phoneMedia.addEventListener('change', clearOfPanel);
const collapseAttribution = () => document.querySelector('.maplibregl-ctrl-attrib')?.classList.remove('maplibregl-compact-show');
map.once('load', collapseAttribution);
map.once('idle', collapseAttribution);

const CAP_SQRT = ['sqrt', ['coalesce', ['get', 'capacity_ac_mw'], 1]];
const LIVE_SCALE = ['case', ['in', ['get', 'technology'], ['literal', ['solar', 'wind']]], 1, 0.45];
const techMatch = ['match', ['get', 'technology'], ...Object.entries(TECH_COLORS).flat(), '#6d747a'];

// Fill est_mw / est_cf on every solar and wind plant for the hour ending at validAt, from the
// ECMWF factors when they cover this hour, else clear-sky (solar only). Rows are numbered in served
// order over solar and wind plants with capacity, as in features/live_output/factors.py.
// Returns { totals by country, method actually used }.
function applyEstimates(meta, plants, validAt, wxBytes) {
  const wx = weatherFor(meta, wxBytes, validAt);
  const totals = {};
  let row = -1;
  for (const f of plants.features) {
    const p = f.properties;
    if (!(p.technology === 'solar' || p.technology === 'wind') || !(p.capacity_ac_mw > 0)) continue;
    row += 1;
    const [lon, lat] = f.geometry.coordinates;
    let est = null;
    if (wx) est = estimateRow(p.technology, lat, lon, p.capacity_ac_mw, row, validAt, wx);
    else if (p.technology === 'solar') est = estimateClearsky(lat, lon, p.capacity_ac_mw, validAt);
    if (est == null) { delete p.est_mw; delete p.est_cf; continue; }
    p.est_mw = Math.round(est * 100) / 100;
    p.est_cf = Math.round((est / p.capacity_ac_mw) * 1000) / 1000;
    totals[p.country_code] = (totals[p.country_code] || 0) + est;
  }
  return { totals, method: wx ? meta.weather.method : 'clearsky-v1', run: wx ? wx.run : null };
}

// data loads in parallel with the map, so the panel works even where WebGL is slow
const loadWeather = (meta) => (meta.weather
  ? fetch(`${DATA}/${meta.weather.file}`).then((r) => (r.ok ? r.arrayBuffer() : null)).then((b) => (b ? new Uint8Array(b) : null)).catch(() => null)
  : Promise.resolve(null));
const dataReady = Promise.all([
  fetch(`${DATA}/meta.json`).then((r) => r.json()),
  fetch(`${DATA}/plants.geojson`).then((r) => r.json()),
]).then(async ([meta, plants]) => {
  const wxBytes = await loadWeather(meta);
  const validAt = currentHour();
  const est = applyEstimates(meta, plants, validAt, wxBytes);
  renderPanel(meta, plants, validAt, est);
  return [meta, plants, wxBytes];
});

// Power lines (optional files: present once the grid jobs have run). Drawn under the plants. India comes from
// its own GeoJSON files with the CTUIL links; the rest of the world from vector tiles (gridWorld.js).
const readinessReady = fetch(`${DATA}/readiness.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
const gridMeta = { world: null, india: null };
function renderGridNote() {
  if (!gridMeta.world && !gridMeta.india) return;
  document.getElementById('grid').hidden = false;
  document.getElementById('grid-legend').innerHTML = kvLegend();
  document.getElementById('grid-note').textContent = gridNote(gridMeta.world, gridMeta.india);
  const src = (gridMeta.world || gridMeta.india).source;
  addSource('grid', `<li><a href="${escapeHtml(src.url)}" target="_blank" rel="noopener">${escapeHtml(src.name)}</a>: ${escapeHtml(src.licence)} (power lines)</li>`);
}

const getJson = (f) => fetch(`${DATA}/${f}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
const underPlants = () => (map.getLayer('plants-glow') ? 'plants-glow' : undefined);
const gridLayers = [];

function onSubstationClick(layer, html) {
  map.on('click', layer, (e) => {
    const f = e.features[0];
    new maplibregl.Popup({ closeButton: false, maxWidth: '320px' }).setLngLat(f.geometry.coordinates).setHTML(html(f.properties)).addTo(map);
  });
  map.on('mouseenter', layer, () => { map.getCanvas().style.cursor = 'pointer'; });
  map.on('mouseleave', layer, () => { map.getCanvas().style.cursor = ''; });
}

// The checkbox works before the files arrive: a layer added later starts in the state it shows
function showGrid() {
  const on = document.getElementById('show-grid').checked;
  for (const id of gridLayers) if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', on ? 'visible' : 'none');
}

async function loadIndiaGrid() {
  const [lines, subs, gmeta] = await Promise.all(['grid_lines.geojson', 'grid_substations.geojson', 'grid_meta.json'].map(getJson));
  if (!lines || !subs) return;
  window.__gridLoading = true;
  const attribution = gmeta ? gmeta.source.attribution : '(c) OpenStreetMap contributors (ODbL)';
  map.addSource('grid-lines', { type: 'geojson', data: lines, attribution });
  map.addSource('grid-subs', { type: 'geojson', data: subs });
  map.addLayer({ id: 'grid-lines', type: 'line', source: 'grid-lines', filter: backboneFirst,
    paint: { 'line-color': kvColor('voltage_kv'), 'line-opacity': lineOpacity, 'line-width': lineWidth } }, underPlants());
  map.addLayer({ id: 'grid-subs', type: 'circle', source: 'grid-subs', minzoom: SUBSTATION_ZOOM,
    paint: { 'circle-color': SUBSTATION_FILL, 'circle-stroke-color': kvColor('max_kv'),
      'circle-stroke-width': ['case', ['has', 'ctuil_name'], 2.2, 1.2],
      'circle-radius': ['interpolate', ['linear'], ['zoom'], SUBSTATION_ZOOM, 2, 9, ['case', ['has', 'ctuil_name'], 6, 4]] } });
  gridLayers.push('grid-lines', 'grid-subs');
  showGrid();
  const doc = await readinessReady;
  onSubstationClick('grid-subs', (p) => {
    if (p.ctuil_name) markVisit('/india');  // a click from the globe into a readiness card
    return substationHtml(p, doc);
  });
  window.__gridReady = true;
  gridMeta.india = gmeta;
  renderGridNote();
}

async function loadWorldGrid() {
  const meta = await getJson('grid_world_meta.json');
  if (!meta) return;
  addWorldGrid(maplibregl, map, DATA, meta, underPlants());
  gridLayers.push(...WORLD_LAYERS);
  showGrid();
  onSubstationClick('grid-world-subs', (p) => substationHtml({ ...p, as_of: meta.as_of, world: true }, null));
  map.on('error', (e) => {
    console.error(e.error);  // MapLibre only logs errors itself while nobody listens for them
    if (e.sourceId !== 'grid-world') return;
    const el = document.getElementById('grid-error');
    el.textContent = FAILED_NOTE;
    el.hidden = false;
  });
  window.__worldGridReady = true;
  gridMeta.world = meta;
  renderGridNote();
}

async function load() {
  const [meta, plants, wxBytes] = await dataReady;

  map.addSource('plants', {
    type: 'geojson',
    data: plants,
    attribution: meta.sources.map((s) => s.attribution).join(' · '),
  });
  map.addLayer({
    id: 'plants-glow',
    type: 'circle',
    source: 'plants',
    filter: ['>', ['coalesce', ['get', 'est_cf'], 0], 0.02],
    paint: {
      'circle-color': techMatch,
      'circle-radius': ['interpolate', ['linear'], ['zoom'], 1, ['*', 0.3, CAP_SQRT], 6, ['*', 1.6, CAP_SQRT]],
      'circle-blur': 1,
      'circle-opacity': ['*', 0.3, ['coalesce', ['get', 'est_cf'], 0]],
    },
  });
  map.addLayer({
    id: 'plants',
    type: 'circle',
    source: 'plants',
    paint: {
      'circle-color': techMatch,
      // solar and wind are the live story; hydro and the rest are drawn smaller and dimmer
      'circle-radius': ['interpolate', ['linear'], ['zoom'],
        1, ['*', LIVE_SCALE, ['max', 0.8, ['*', 0.12, CAP_SQRT]]],
        8, ['*', LIVE_SCALE, ['max', 3, ['*', 0.9, CAP_SQRT]]]],
      'circle-opacity': ['case', ['has', 'est_cf'], ['+', 0.45, ['*', 0.55, ['get', 'est_cf']]], 0.5],
      'circle-stroke-width': 0,
    },
  });

  map.on('click', 'plants', (e) => {
    const p = e.features[0].properties;
    const label = plants.__method === 'clearsky-v1' ? 'Clear-sky estimate this hour' : 'Estimated output this hour';
    const est = p.est_mw != null && p.est_mw !== 'null'
      ? `<div class="est">${label}: ${mw(+p.est_mw)} (${Math.round(+p.est_cf * 100)}% of capacity)</div>` : '';
    const src = meta.sources.find((s) => s.source_id === p.source_id);
    new maplibregl.Popup({ closeButton: false, maxWidth: '300px' })
      .setLngLat(e.lngLat)
      .setHTML(`<div class="popup"><h3>${escapeHtml(p.name)}</h3>
        <div class="row"><span>Technology</span><span>${escapeHtml(p.technology)}</span></div>
        <div class="row"><span>Capacity</span><span>${mw(+p.capacity_ac_mw)}</span></div>
        <div class="row"><span>Country</span><span>${escapeHtml(p.country_code)}</span></div>
        <div class="row"><span>Record date</span><span>${escapeHtml(p.as_of)} (${ageLabel(p.as_of)})</span></div>
        <div class="row"><span>Source</span><span>${src ? `<a href="${escapeHtml(src.url)}" target="_blank" rel="noopener">${escapeHtml(src.name)}</a>` : escapeHtml(p.source_id)}</span></div>
        ${est}</div>`)
      .addTo(map);
  });
  map.on('mouseenter', 'plants', () => { map.getCanvas().style.cursor = 'pointer'; });
  map.on('mouseleave', 'plants', () => { map.getCanvas().style.cursor = ''; });
  loadIndiaGrid().catch(() => {});
  loadWorldGrid().catch(() => {});
  document.getElementById('show-grid').addEventListener('change', showGrid);
  const siteEl = document.getElementById('site');
  setupSite(map, siteEl, DATA, (html) => addSource('site', html))
    .then(() => { if (!siteEl.hidden) views.enable('site'); }).catch(() => {});
  map.once('idle', () => { window.__globeReady = true; });

  // keep it live: recompute when the hour turns
  setInterval(() => {
    const validAt = currentHour();
    if (validAt.getTime() === plants.__validAt) return;
    plants.__validAt = validAt.getTime();
    const est = applyEstimates(meta, plants, validAt, wxBytes);
    map.getSource('plants').setData(plants);
    renderPanel(meta, plants, validAt, est);
  }, REFRESH_MS);
  plants.__validAt = currentHour().getTime();

  document.getElementById('only-live').addEventListener('change', (ev) => {
    const f = ev.target.checked ? ['in', ['get', 'technology'], ['literal', ['solar', 'wind']]] : null;
    map.setFilter('plants', f);
  });
}

function renderPanel(meta, plants, validAt, { totals, method, run }) {
  plants.__method = method;
  document.getElementById('when').textContent =
    `Hour ending ${validAt.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })} (your time)`;
  const totalNow = Object.values(totals).reduce((a, v) => a + v, 0);
  const cap = plants.features.reduce((a, f) => a + (f.properties.capacity_ac_mw || 0), 0);
  document.getElementById('stats').innerHTML = `
    <div class="stat"><b>${meta.plants.toLocaleString()}</b><span>plants shown</span></div>
    <div class="stat"><b>${mw(cap)}</b><span>capacity</span></div>
    <div class="stat"><b>${mw(totalNow)}</b><span>${method === 'clearsky-v1' ? 'solar now, clear-sky estimate' : 'solar and wind now, estimated'}</span></div>
    <div class="stat"><b>${(meta.by_technology.solar || 0).toLocaleString()}</b><span>solar plants</span></div>`;
  document.getElementById('legend').innerHTML = Object.entries(TECH_COLORS)
    .filter(([k]) => meta.by_technology[k])
    .map(([k, c]) => `<span><i style="background:${c}"></i>${k}</span>`).join('');
  document.getElementById('top').innerHTML = Object.entries(totals)
    .sort((a, b) => b[1] - a[1]).slice(0, 8)
    .map(([c, v]) => `<li>${escapeHtml(c)}<span>${mw(v)}</span></li>`).join('');
  const stale = meta.weather && method === 'clearsky-v1'
    ? ' The weather forecast on file does not cover this hour, so the clear-sky estimate is shown instead.' : '';
  const runNote = run ? ` Forecast run: ${new Date(run).toUTCString().replace(' GMT', ' UTC')}.` : '';
  document.getElementById('method').textContent = methodLabel(method) + runNote + stale;
  sourceLines.base = meta.sources
    .map((s) => `<li><a href="${escapeHtml(s.url)}" target="_blank" rel="noopener">${escapeHtml(s.name)}</a>: ${escapeHtml(s.licence)}</li>`).join('')
    + (meta.hidden_countries?.length ? `<li>Not shown: ${meta.hidden_countries.map(escapeHtml).join(', ')} (national rules on publishing grid and plant locations)</li>` : '')
    + '<li>Visits are counted with Vercel Web Analytics (no cookies). Your watch list stays in this browser.</li>';
  renderSources();
  const report = document.getElementById('report-line');
  if (REPORT_EMAIL) {
    document.getElementById('report').href = `mailto:${REPORT_EMAIL}?subject=${encodeURIComponent('Wrong data on the renewables globe')}`;
  } else {
    report.hidden = true;
  }
  window.__globePanelReady = true;
}

// India readiness (optional file: present once the CTUIL job has run)
const changesReady = fetch(`${DATA}/changes.json`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
Promise.all([readinessReady, changesReady]).then(([doc, changes]) => {
  if (!doc) return;
  const el = document.getElementById('readiness');
  el.hidden = false;
  if (doc.source) {
    addSource('ctuil', `<li><a href="${escapeHtml(doc.source.url)}" target="_blank" rel="noopener">${escapeHtml(doc.source.name)}</a>: ${escapeHtml(doc.source.licence)}. ${escapeHtml(doc.source.attribution || '')} (India readiness)</li>`);
  }
  const q = deepLinkQuery(window.location.search, doc);
  renderReadiness(el, doc, q, changes);
  views.enable('india');
}).catch(() => {});

map.on('load', load);
