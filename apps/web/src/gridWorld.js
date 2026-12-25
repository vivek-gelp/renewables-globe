// World power lines (220 kV and above, from services/jobs/build_grid_world): vector tiles in one file, read in
// small byte ranges, so the page downloads only the area and zoom on screen. India has its own files (grid.js).
import { PMTiles, Protocol } from 'pmtiles';
import { KV_COLORS, SUBSTATION_FILL, kvColor } from './grid.js';

export const BACKBONE_KV = 330; // drawn from the whole-globe view; 220-329 kV joins at REGIONAL_ZOOM
export const REGIONAL_ZOOM = 4;
export const SUBSTATION_ZOOM = 5.5; // earlier than this, substations bury the lines they sit on
export const WORLD_LAYERS = ['grid-world-lines', 'grid-world-cables', 'grid-world-subs'];

// Shared with the India lines, so the two sources read as one network
export const backboneFirst = ['>=', ['get', 'voltage_kv'], ['step', ['zoom'], BACKBONE_KV, REGIONAL_ZOOM, 0]];
export const lineOpacity = ['interpolate', ['linear'], ['zoom'], 0, 0.65, 3, 0.8, 5, 0.9];
export const lineWidth = ['interpolate', ['linear'], ['zoom'], 0, 0.4, 3, 0.6, 8, ['step', ['get', 'voltage_kv'], 1, 400, 1.6, 600, 2.4]];

const KV_LABELS = { 765: '600 kV and above', 400: '330 to 599 kV', 220: '220 to 329 kV' };
export const kvLegend = () => KV_COLORS.map(([kv, c]) => `<span><i class="line" style="background:${c}"></i>${KV_LABELS[kv]}</span>`).join('')
  + '<span><i class="line dashed"></i>cable</span>';

const count = (n) => Number(n).toLocaleString();

export function gridNote(world, india) {
  const parts = [];
  if (world) {
    parts.push(`${count(world.lines + (india?.lines || 0))} lines and cables and ${count(world.substations + (india?.substations || 0))} substations in ${count(world.countries_with_grid + (india ? 1 : 0))} countries, from OpenStreetMap (${world.as_of}${india ? `, India ${india.as_of}` : ''}).`);
    parts.push(`Lines under ${world.backbone_kv} kV and substations appear as you zoom in. A gap can mean the line is not on OpenStreetMap yet, not that there is none.`);
  } else if (india) {
    parts.push(`India only: ${count(india.lines)} lines and ${count(india.substations)} substations at ${india.min_kv} kV and above, from OpenStreetMap (${india.as_of}). Zoom in to see them.`);
  }
  if (india) parts.push('In India, substations with a thick outline open their CTUIL readiness card.');
  return parts.join(' ');
}

export const FAILED_NOTE = 'Some power lines outside India did not load. Check your connection, then reload the page.';

export function worldSource(dataBase, meta, origin) {
  return { type: 'vector', url: `pmtiles://${new URL(`${dataBase}/${meta.tiles.file}`, origin).href}`, attribution: meta.source.attribution };
}

export function worldLayers() {
  const line = { type: 'line', source: 'grid-world', 'source-layer': 'lines' };
  const paint = { 'line-color': kvColor('voltage_kv'), 'line-opacity': lineOpacity, 'line-width': lineWidth };
  return [
    { ...line, id: 'grid-world-lines', filter: ['!', ['has', 'cable']], paint },
    { ...line, id: 'grid-world-cables', filter: ['has', 'cable'], paint: { ...paint, 'line-dasharray': [3, 2] } },
    { id: 'grid-world-subs', type: 'circle', source: 'grid-world', 'source-layer': 'substations', minzoom: SUBSTATION_ZOOM,
      paint: { 'circle-color': SUBSTATION_FILL, 'circle-stroke-color': kvColor('max_kv'), 'circle-stroke-width': 1.2,
        'circle-radius': ['interpolate', ['linear'], ['zoom'], SUBSTATION_ZOOM, 2, 9, 4] } },
  ];
}

export function addWorldGrid(maplibregl, map, dataBase, meta, before) {
  const protocol = new Protocol();
  const source = worldSource(dataBase, meta, window.location.href);
  protocol.add(new PMTiles(source.url.slice('pmtiles://'.length)));
  maplibregl.addProtocol('pmtiles', protocol.tile);
  map.addSource('grid-world', source);
  for (const layer of worldLayers()) map.addLayer(layer, layer.type === 'line' ? before : undefined);
}
