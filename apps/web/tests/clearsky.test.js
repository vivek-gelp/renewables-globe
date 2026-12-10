import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { currentHour, estimateClearsky } from '../src/clearsky.js';

// Reference rows are written by the Python implementation (scripts/make_clearsky_fixture.py) in CI.
const rows = JSON.parse(readFileSync(new URL('./fixtures/clearsky.json', import.meta.url)));

test('browser clear-sky matches the Python reference within 0.1% of capacity', () => {
  assert.ok(rows.length >= 30);
  for (const r of rows) {
    const js = estimateClearsky(r.lat, r.lon, r.cap, new Date(r.valid_at));
    assert.ok(Math.abs(js - r.est_mw) <= 0.001 * r.cap, `${r.valid_at} ${r.lat},${r.lon}: js ${js} py ${r.est_mw}`);
  }
});

test('some reference rows are night (zero) and some are producing', () => {
  assert.ok(rows.some((r) => r.est_mw === 0) && rows.some((r) => r.est_mw > 0.5 * r.cap));
});

test('current hour is the hour ending at the next full hour', () => {
  assert.equal(currentHour(new Date('2026-12-10T13:20:00Z')).toISOString(), '2026-12-10T14:00:00.000Z');
});
