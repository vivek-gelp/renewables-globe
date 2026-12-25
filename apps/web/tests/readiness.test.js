import { test } from 'node:test';
import assert from 'node:assert/strict';
import { statusChip } from '../src/readiness.js';

test('status chips use plain words and escape unknown values', () => {
  assert.match(statusChip('red'), /Full/);
  assert.match(statusChip('<x>'), /&lt;x&gt;/);
});

import { readFileSync } from 'node:fs';
import { daysOld, headroomBar, judge, statesIn, statusFor } from '../src/readiness.js';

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

import { historyFor, nationalHistory, rankCards, sparkline } from '../src/readiness.js';

const card = (name, margin, asOf = '2026-11-16') => ({
  display_name: name, state: 'RJ', in_latest: true,
  monthly_history: [{ as_of: '2025-07-31', margin_mw: 400, url: 'u', page: 1 }, { as_of: '2025-08-31', margin_mw: 300, url: 'u', page: 1 }],
  solar: { hour: 'solar', margin_mw: margin, under_process_mw: 0, bays_free: 2, as_of: asOf, history: [{ as_of: asOf, margin_mw: margin }] },
  nonsolar: { hour: 'nonsolar', margin_mw: margin * 2, under_process_mw: 0, bays_free: 2, as_of: asOf, history: [{ as_of: asOf, margin_mw: margin * 2 }] },
});

test('history joins the monthly figures before the declarations and marks them', () => {
  const h = historyFor(card('A', 120), 'nonsolar');
  assert.deepEqual(h.map((p) => p.as_of), ['2025-07-31', '2025-08-31', '2026-11-16']);
  assert.equal(h[2].margin_mw, 240);
  assert.ok(h[0].kind && !h[2].kind);
  const svg = sparkline(h);
  assert.equal((svg.match(/<circle/g) || []).length, 3);
  assert.equal((svg.match(/class="before"/g) || []).length, 2);
  assert.equal(sparkline([{ as_of: '2026-01-01', margin_mw: 5 }]), '');
});

test('national history uses the hour type of the declarations', () => {
  const doc = { monthly_totals: [{ as_of: '2025-08-31', margin_mw: 31988 }],
    declarations: [{ as_of: '2026-11-16', total: { margin_solar_mw: 9163, margin_nonsolar_mw: 20000 } }] };
  assert.deepEqual(nationalHistory(doc, 'solar').map((p) => p.margin_mw), [31988, 9163]);
});

test('cards rank by status for the MW asked, then by margin', () => {
  const doc = { substations: [card('Small', 60), card('Big', 900), card('Zero', 0)] };
  const today = new Date('2026-12-12');
  assert.deepEqual(rankCards(doc, { mw: 100, hour: 'solar' }, '', today).map((r) => [r.s.display_name, r.c.status]),
    [['Big', 'green'], ['Small', 'red'], ['Zero', 'red']]);
  assert.deepEqual(rankCards(doc, { mw: 50, hour: 'solar' }, 'sma', today).map((r) => r.c.status), ['green']);
});

import { historyNote } from '../src/readiness.js';

test('a bus-section card says in visible text that hollow points are the whole station', () => {
  const pts = [{ as_of: '2024-01-31', margin_mw: 10 }];
  assert.match(historyNote({ display_name: 'Solapur PS (400 kV Bus Section-I)', monthly_history: pts }), /whole station/);
  assert.match(historyNote({ display_name: 'Fatehgarh-III (Sec-II)', monthly_history: pts }), /planned phases/);
  assert.equal(historyNote({ display_name: 'Solapur PG', monthly_history: pts }), '');
  assert.equal(historyNote({ display_name: 'KPS-1 (400 kV Bus Section-I)', monthly_history: [] }), '');
});

test('the headroom bar puts the margin and the plant size on one scale', () => {
  assert.equal(headroomBar(null, 50, 100, 'grey'), '');
  assert.equal(headroomBar(10, 50, 0, 'red'), '');
  assert.match(headroomBar(50, 20, 200, 'green'), /class="bar green".*width:25\.0%.*left:10\.0%/);
  assert.match(headroomBar(-5, 900, 200, 'red'), /width:0\.0%.*left:100\.0%/);
});

test('the state filter lists each state of the latest declaration once', () => {
  const substations = [['Tamil Nadu', true], ['Andhra Pradesh', true], ['Tamil Nadu', true], ['Gujarat', false], [null, true]].map(([state, in_latest]) => ({ state, in_latest }));
  assert.deepEqual(statesIn({ substations }), ['Andhra Pradesh', 'Tamil Nadu']);
});
