import { test } from 'node:test';
import assert from 'node:assert/strict';
import { statusChip } from '../src/readiness.js';

test('status chips use plain words and escape unknown values', () => {
  assert.match(statusChip('red'), /Full/);
  assert.match(statusChip('<x>'), /&lt;x&gt;/);
});

import { readFileSync } from 'node:fs';
import { daysOld, judge, statusFor } from '../src/readiness.js';

test('browser readiness rule matches the Python rule on every reference case', () => {
  const cases = JSON.parse(readFileSync(new URL('./fixtures/readiness_cases.json', import.meta.url), 'utf8'));
  assert.ok(cases.length > 1000);
  for (const c of cases) assert.deepEqual(statusFor(...c.in), { status: c.status, reasons: c.reasons }, JSON.stringify(c.in));
});

test('a card is re-judged for the MW asked', () => {
  const c = { hour: 'solar', margin_mw: 296, under_process_mw: 0, bays_free: 12, as_of: '2026-11-16' };
  const today = new Date('2026-12-12T10:00:00Z');
  assert.equal(daysOld('2026-11-16', today), 26);
  assert.equal(judge(c, 50, today).status, 'green');
  assert.equal(judge(c, 300, today).status, 'red');
  assert.equal(judge(c, 50, new Date('2027-06-01')).status, 'grey');
});
