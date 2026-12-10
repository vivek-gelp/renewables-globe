import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { estimateRow, weatherFor, windOutputMw } from '../src/weather.js';

const fx = JSON.parse(readFileSync(new URL('./fixtures/weather.json', import.meta.url)));
const bytes = Uint8Array.from(fx.bytes);
const meta = { weather: fx.weather };

test('JS weather estimate matches Python (features/live_output) on a real IFS run', () => {
  let checked = 0;
  for (const c of fx.cases) {
    const at = new Date(c.valid_at);
    const wx = weatherFor({ weather: { ...fx.weather } }, bytes, at);
    fx.rows.forEach((r, i) => {
      const py = c.est_mw[i];
      const js = wx ? estimateRow(r.technology, r.lat, r.lon, r.cap, i, at, wx) : null;
      if (py == null) { assert.equal(js, null, `${c.valid_at} row ${i}`); return; }
      assert.ok(Math.abs(js - py) <= 0.001 * r.cap, `${c.valid_at} row ${i}: js ${js} py ${py}`);
      checked += 1;
    });
  }
  assert.ok(checked > 40);
});

test('outside the forecast window or a size mismatch means no weather', () => {
  assert.equal(weatherFor(meta, bytes, new Date(Date.parse(fx.weather.run) + 49 * 3600e3)), null);
  assert.equal(weatherFor(meta, bytes.slice(1), new Date(Date.parse(fx.weather.run) + 3600e3)), null);
  assert.equal(weatherFor({}, bytes, new Date()), null);
});

test('wind curve', () => {
  assert.equal(windOutputMw(100, 2), 0);
  assert.equal(windOutputMw(100, 15), 88);
  assert.equal(windOutputMw(100, 26), 0);
});
