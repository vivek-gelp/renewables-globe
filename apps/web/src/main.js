import * as maplibregl from 'maplibre-gl';
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url';
import { feature } from 'topojson-client';
import countries110 from 'world-atlas/countries-110m.json';
import { TECH_COLORS, ageLabel, methodLabel, mw } from './format.js';

maplibregl.setWorkerUrl(workerUrl);

const DATA = import.meta.env.VITE_DATA_BASE || '/data';
const countries = feature(countries110, countries110.objects.countries);

const map = new maplibregl.Map({
  container: 'map',
  center: [78, 22],
  zoom: 2.2,
  attributionControl: { compact: true },
  style: {
    version: 8,
    projection: { type: 'globe' },
    sky: { 'atmosphere-blend': ['interpolate', ['linear'], ['zoom'], 0, 1, 5, 1, 7, 0] },
    sources: {
      countries: { type: 'geojson', data: countries, attribution: 'Natural Earth (public domain)' },
    },
    layers: [
      { id: 'bg', type: 'background', paint: { 'background-color': '#071021' } },
      { id: 'land', type: 'fill', source: 'countries', paint: { 'fill-color': '#121a2b' } },
      { id: 'borders', type: 'line', source: 'countries', paint: { 'line-color': '#26324a', 'line-width': 0.6 } },
    ],
  },
});
map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), 'top-right');

const CAP_SQRT = ['sqrt', ['coalesce', ['get', 'capacity_ac_mw'], 1]];
const LIVE_SCALE = ['case', ['in', ['get', 'technology'], ['literal', ['solar', 'wind']]], 1, 0.45];
const techMatch = ['match', ['get', 'technology'], ...Object.entries(TECH_COLORS).flat(), '#adb5bd'];

// data loads in parallel with the map, so the panel works even where WebGL is slow
const dataReady = Promise.all([
  fetch(`${DATA}/meta.json`).then((r) => r.json()),
  fetch(`${DATA}/plants.geojson`).then((r) => r.json()),
]).then(([meta, plants]) => { renderPanel(meta, plants); return [meta, plants]; });

async function load() {
  const [meta, plants] = await dataReady;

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
      'circle-radius': ['interpolate', ['linear'], ['zoom'],
        1, ['*', 0.3, ['sqrt', ['coalesce', ['get', 'capacity_ac_mw'], 1]]],
        6, ['*', 1.6, ['sqrt', ['coalesce', ['get', 'capacity_ac_mw'], 1]]]],
      'circle-blur': 1,
      'circle-opacity': ['*', 0.55, ['coalesce', ['get', 'est_cf'], 0]],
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
      // plants producing now are bright, idle ones dim; hydro etc. without an estimate stay mid
      'circle-opacity': ['case', ['has', 'est_cf'], ['+', 0.25, ['*', 0.75, ['get', 'est_cf']]], 0.35],
      'circle-stroke-width': 0,
    },
  });

  map.on('click', 'plants', (e) => {
    const p = e.features[0].properties;
    const est = p.est_mw != null && p.est_mw !== 'null'
      ? `<div class="est">Estimated now: ${mw(+p.est_mw)} (${Math.round(+p.est_cf * 100)}% of capacity)</div>` : '';
    const src = meta.sources.find((s) => s.source_id === p.source_id);
    new maplibregl.Popup({ closeButton: false, maxWidth: '300px' })
      .setLngLat(e.lngLat)
      .setHTML(`<div class="popup"><h3>${escapeHtml(p.name)}</h3>
        <div class="row"><span>Technology</span><span>${p.technology}</span></div>
        <div class="row"><span>Capacity</span><span>${mw(+p.capacity_ac_mw)}</span></div>
        <div class="row"><span>Country</span><span>${p.country_code}</span></div>
        <div class="row"><span>Record date</span><span>${p.as_of} (${ageLabel(p.as_of)})</span></div>
        <div class="row"><span>Source</span><span>${src ? `<a href="${src.url}" target="_blank" rel="noopener">${escapeHtml(src.name)}</a>` : p.source_id}</span></div>
        ${est}</div>`)
      .addTo(map);
  });
  map.on('mouseenter', 'plants', () => { map.getCanvas().style.cursor = 'pointer'; });
  map.on('mouseleave', 'plants', () => { map.getCanvas().style.cursor = ''; });

  map.once('idle', () => { window.__globeReady = true; });

  document.getElementById('only-live').addEventListener('change', (ev) => {
    const f = ev.target.checked ? ['in', ['get', 'technology'], ['literal', ['solar', 'wind']]] : null;
    map.setFilter('plants', f);
  });
}

function renderPanel(meta, plants) {
  const t = new Date(meta.valid_at);
  document.getElementById('when').textContent =
    `Hour ending ${t.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })} (your time)`;
  const totalNow = plants.features.reduce((a, f) => a + (f.properties.est_mw || 0), 0);
  const cap = plants.features.reduce((a, f) => a + (f.properties.capacity_ac_mw || 0), 0);
  document.getElementById('stats').innerHTML = `
    <div class="stat"><b>${meta.plants.toLocaleString()}</b><span>plants shown</span></div>
    <div class="stat"><b>${mw(cap)}</b><span>capacity</span></div>
    <div class="stat"><b>${mw(totalNow)}</b><span>est. solar + wind now</span></div>
    <div class="stat"><b>${(meta.by_technology.solar || 0).toLocaleString()}</b><span>solar plants</span></div>`;
  document.getElementById('legend').innerHTML = Object.entries(TECH_COLORS)
    .filter(([k]) => meta.by_technology[k])
    .map(([k, c]) => `<span><i style="background:${c}"></i>${k}</span>`).join('');
  document.getElementById('top').innerHTML = Object.entries(meta.top_countries_now)
    .slice(0, 8).map(([c, v]) => `<li>${c}<span>${mw(v)}</span></li>`).join('');
  document.getElementById('method').textContent = methodLabel(meta.method);
  document.getElementById('sources').innerHTML = meta.sources
    .map((s) => `<li><a href="${s.url}" target="_blank" rel="noopener">${escapeHtml(s.name)}</a>: ${escapeHtml(s.licence)}</li>`).join('');
  document.getElementById('report').href =
    'https://github.com/vivek-gelp/re-products/issues/new?title=Wrong%20data%20on%20globe';
}

function escapeHtml(s) {
  return String(s).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

map.on('load', load);
