import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { cellAt, decode, indexAt, paint, reportHtml, siteScore, topShare, DEFAULT_WEIGHTS } from '../src/site.js';

const cases = JSON.parse(readFileSync(new URL('./fixtures/site_cases.json', import.meta.url)));

test('browser site score matches Python on every fixture case', () => {
  assert.ok(cases.length >= 600);
  for (const k of cases) {
    const r = siteScore(k.cell, k.weights, k.mw);
    // both round to 0.1; Python rounds the exact binary value, JS rounds value*10, so a tie can differ by 0.1
    assert.ok(Math.abs(r.score - k.score) <= 0.1 + 1e-9, JSON.stringify(k));
    assert.deepEqual(r.excluded, k.excluded);
  }
});

function tinySite() {
  // 2 x 2 grid, 3 cells; columns as build_site writes them
  const meta = { state: 'Test', n: 3, nx: 2, ny: 2, bbox: [78, 10, 78 + 2 / 120, 10 + 2 / 120], step: 1 / 120,
    ctuil: [{ name: 'Karur PS', solar_margin_mw: 323.9 }], not_scored: ['solar resource'], columns: [] };
  const spec = [['ix', 'u2', 1, [0, 1, 0]], ['iy', 'u2', 1, [0, 0, 1]], ['elev_m', 'u2', 1, [120, 130, 140]],
    ['slope_mean_deg', 'u1', 10, [10, 50, 90]], ['slope_p90_deg', 'u1', 4, [12, 40, 100]], ['rel_elev_5km_m', 'u1', 4, [40, 2, 255]],
    ['lc_tree', 'u1', 200, [0, 0, 0]], ['lc_shrub_grass', 'u1', 200, [200, 100, 0]], ['lc_crop', 'u1', 200, [0, 100, 0]],
    ['lc_built', 'u1', 200, [0, 0, 0]], ['lc_bare', 'u1', 200, [0, 0, 0]], ['lc_water', 'u1', 200, [0, 0, 200]],
    ['lc_wetland', 'u1', 200, [0, 0, 0]], ['dist_sub220_km', 'u1', 2, [6, 40, 6]], ['dist_ctuil_km', 'u1', 1, [10, 100, 255]], ['ctuil', 'u1', 1, [0, 0, 0]]];
  let off = 0;
  const parts = [];
  for (const [name, dtype, scale, vals] of spec) {
    const T = dtype === 'u2' ? Uint16Array : Uint8Array;
    const a = T.from(vals);
    parts.push(new Uint8Array(a.buffer));
    meta.columns.push({ name, dtype, scale, offset: off });
    off += a.byteLength;
  }
  const buf = new Uint8Array(off);
  let o = 0;
  for (const p of parts) { buf.set(p, o); o += p.length; }
  return decode(meta, buf.buffer);
}

test('decoding, cell lookup, painting and the report', () => {
  const site = tinySite();
  const c = cellAt(site, 0);
  assert.equal(c.slope_mean_deg, 1);
  assert.equal(c.lc_shrub_grass, 1);
  assert.equal(c.ctuil_name, 'Karur PS');
  assert.equal(indexAt(site, 78 + 0.5 / 120, 10 + 0.5 / 120), 0);
  assert.equal(indexAt(site, 78 + 1.5 / 120, 10 + 1.5 / 120), -1);   // no cell there
  assert.equal(indexAt(site, 70, 10), -1);
  const scores = [siteScore(cellAt(site, 0)).score, siteScore(cellAt(site, 1)).score, siteScore(cellAt(site, 2)).score];
  assert.ok(scores[0] > 90 && scores[1] < scores[0] && scores[2] === 0);
  const px = paint(site, Float32Array.from(scores));
  assert.equal(px.length, 2 * 2 * 4);
  assert.equal(px[(1 * 2 + 0) * 4 + 3], 170);      // cell 0 (iy 0) is on the bottom row, painted
  assert.equal(px[(0 * 2 + 1) * 4 + 3], 0);        // the empty cell stays transparent
  assert.equal(topShare(Float32Array.from(scores)), 1 / 3);
  const html = reportHtml(site, cellAt(site, 2), DEFAULT_WEIGHTS, 50);
  assert.match(html, /excluded/);
  assert.match(html, /mostly water or wetland/);
  assert.match(reportHtml(site, c, DEFAULT_WEIGHTS, 50), /Karur PS \(324 MW solar-hour margin, CTUIL\)/);
});

test('values stored at the column ceiling read "over X", others exact', () => {
  const site = tinySite();
  const c = cellAt(site, 2);
  assert.deepEqual(c.capped, { rel_elev_5km_m: true, dist_ctuil_km: true });
  const html = reportHtml(site, c, DEFAULT_WEIGHTS, 50);
  assert.match(html, /over 63\.0 m above the lowest ground/);
  assert.match(html, /over 255 km to Karur PS/);
  assert.doesNotMatch(reportHtml(site, cellAt(site, 0), DEFAULT_WEIGHTS, 50), /\bover \d/);
});
