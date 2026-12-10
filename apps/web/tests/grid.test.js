import { test } from 'node:test';
import assert from 'node:assert/strict';
import { cardFor, substationHtml } from '../src/grid.js';

const doc = { substations: [{ display_name: 'Bhadla-II PS', in_latest: true,
  solar: { status: 'red', margin_mw: 0, source_url: 'https://ctuil.in/x.pdf', as_of: '2026-11-16' },
  nonsolar: { status: 'green', margin_mw: 2830, source_url: 'https://ctuil.in/x.pdf', as_of: '2026-11-16' } }] };

test('matched substation shows its readiness card with the CTUIL source', () => {
  const html = substationHtml({ name: 'Bhadla II', osm_id: 'w123', voltages: '765/400', as_of: '2026-12-10', ctuil_name: 'Bhadla-II PS' }, doc);
  assert.match(html, /Full/);
  assert.match(html, /Room/);
  assert.match(html, /ctuil\.in\/x\.pdf/);
  assert.match(html, /openstreetmap\.org\/way\/123/);
});

test('unmatched substation says so and escapes names', () => {
  const html = substationHtml({ name: '<b>x</b>', osm_id: 'n9', max_kv: 220, as_of: '2026-12-10' }, doc);
  assert.match(html, /&lt;b&gt;/);
  assert.match(html, /Not an ISTS connection point/);
  assert.equal(cardFor(doc, null), null);
});
