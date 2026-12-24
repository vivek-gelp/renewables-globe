import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ageLabel, escapeHtml, methodLabel, mw } from '../src/format.js';

test('mw formats MW and GW', () => {
  assert.equal(mw(12.34), '12.3 MW');
  assert.equal(mw(2500), '2.5 GW');
  assert.equal(mw(null), '–');
});

test('age label marks stale data', () => {
  assert.equal(ageLabel('2021-06-02', new Date('2026-12-10')), '5.5 years old');
  assert.equal(ageLabel('2026-12-01', new Date('2026-12-10')), '9 days old');
  assert.equal(ageLabel('2026-12-24', new Date('2026-12-24T16:00:00Z')), 'today');
  assert.equal(ageLabel('2026-12-24', new Date('2026-12-25T16:00:00Z')), '1 day old');
});

test('clear-sky is labelled as an upper bound', () => {
  assert.match(methodLabel('clearsky-v1'), /upper bound/i);
  assert.match(methodLabel('ecmwf-ifs-v1'), /India accuracy is not yet checked/);
});

test('escapeHtml neutralises markup in any field', () => {
  assert.equal(escapeHtml('<img src=x onerror=1>'), '&lt;img src=x onerror=1&gt;');
  assert.equal(escapeHtml(null), '');
});
