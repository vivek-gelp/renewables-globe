import { test } from 'node:test';
import assert from 'node:assert/strict';
import { substationHtml } from '../src/grid.js';
import { gridNote, kvLegend, worldLayers, worldSource } from '../src/gridWorld.js';

const world = { lines: 1000, substations: 200, countries_with_grid: 90, as_of: '2026-12-24', backbone_kv: 330, min_kv: 220,
  tiles: { file: 'grid_world.pmtiles' }, source: { attribution: '(c) OpenStreetMap contributors (ODbL)' } };
const india = { lines: 500, substations: 50, as_of: '2026-12-10', min_kv: 220 };

test('the note adds India to the world and says a gap may be unmapped', () => {
  const n = gridNote(world, india);
  assert.match(n, /1,500 lines and cables and 250 substations in 91 countries/);
  assert.match(n, /2026-12-24, India 2026-12-10/);
  assert.match(n, /not on OpenStreetMap yet/);
  assert.match(gridNote(null, india), /^India only: 500 lines/);
  assert.doesNotMatch(gridNote(world, null), /India|undefined/);
});

test('world tiles are credited and read from the same site', () => {
  const s = worldSource('/data', world, 'https://example.org/?ss=Bhadla');
  assert.equal(s.url, 'pmtiles://https://example.org/data/grid_world.pmtiles');
  assert.match(s.attribution, /OpenStreetMap contributors/);
  assert.deepEqual(worldLayers().map((l) => l['source-layer']), ['lines', 'lines', 'substations']);
});

test('a substation outside India shows no CTUIL text, and the legend covers every line colour', () => {
  const html = substationHtml({ name: 'Ras Al Khair', osm_id: 'w1', voltages: '380', as_of: '2026-12-24', world: true }, null);
  assert.doesNotMatch(html, /ISTS|CTUIL/);
  assert.match(html, /openstreetmap\.org\/way\/1/);
  assert.equal(kvLegend().match(/class="line"/g).length, 3);
});
