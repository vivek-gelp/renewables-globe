import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

// India's outline must follow the Survey of India line (see src/data/README.md).
const fc = JSON.parse(readFileSync(new URL('../src/data/countries_ne_ind.json', import.meta.url)));

function inRing(pt, ring) {
  let inside = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i];
    const [xj, yj] = ring[j];
    if ((yi > pt[1]) !== (yj > pt[1]) && pt[0] < ((xj - xi) * (pt[1] - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}
function inGeom(pt, g) {
  const polys = g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
  return polys.some((p) => inRing(pt, p[0]) && !p.slice(1).some((h) => inRing(pt, h)));
}
const country = (pt) => fc.features.find((f) => inGeom(pt, f.geometry))?.properties.iso3;

test('Gilgit, Muzaffarabad, Aksai Chin and Srinagar are inside India', () => {
  for (const [name, pt] of Object.entries({ Gilgit: [74.31, 35.92], Muzaffarabad: [73.47, 34.37], AksaiChin: [79.5, 35.0], Srinagar: [74.8, 34.08] })) {
    assert.equal(country(pt), 'IND', name);
  }
});

test('Lahore and Lhasa are not India', () => {
  assert.equal(country([74.35, 31.55]), 'PAK');
  assert.equal(country([91.1, 29.65]), 'CHN');
});
