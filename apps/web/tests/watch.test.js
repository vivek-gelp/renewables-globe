import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deepLinkQuery, describe, groupChanges, loadWatched, renderChanges, toggleWatched, watchButton } from '../src/watch.js';

function memStore() {
  const m = new Map();
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)) };
}

const CH = {
  latest: '2026-11-16',
  previous: '2026-10-01',
  events: [
    { name: 'Bhadla-II', display_name: 'Bhadla-II', hour: 'nonsolar', kind: 'margin', before_mw: 2542, after_mw: 984, delta_mw: -1558, url: 'https://ctuil.in/a.pdf', page: 1 },
    { name: 'X<script>', display_name: 'X<script>', hour: 'solar', kind: 'new', before_mw: null, after_mw: 100, delta_mw: null, url: 'https://ctuil.in/a.pdf', page: 3 },
    { name: 'Gone', display_name: 'Gone', hour: 'solar', kind: 'not_in_latest', before_mw: 50, after_mw: null, delta_mw: null, url: 'https://ctuil.in/b.pdf', page: 2 },
  ],
};

test('watch list is kept in storage and toggles', () => {
  const s = memStore();
  assert.deepEqual(loadWatched(s), []);
  assert.deepEqual(toggleWatched('Bhadla-II', s), ['Bhadla-II']);
  assert.deepEqual(loadWatched(s), ['Bhadla-II']);
  assert.deepEqual(toggleWatched('Bhadla-II', s), []);
  s.setItem('globe.watched.v1', '{"bad":1}');
  assert.deepEqual(loadWatched(s), []);
  assert.deepEqual(loadWatched(null), []);
});

test('changes describe each kind and put watched substations first', () => {
  assert.match(describe(CH.events[0]), /non-solar hours: 2.5 GW to 984 MW \(−1.6 GW\)/);
  assert.match(describe(CH.events[1]), /^new: 100 MW/);
  assert.match(describe(CH.events[2]), /^not listed/);
  const g = groupChanges(CH, ['Gone']);
  assert.deepEqual(g.mine.map((x) => x.name), ['Gone']);
  assert.equal(g.restCount, 2);
});

test('changes panel and button escape names', () => {
  const html = renderChanges(CH, ['Bhadla-II']);
  assert.ok(html.includes('★ <b>Bhadla-II</b>'));
  assert.ok(!html.includes('<script>') && html.includes('X&lt;script&gt;'));
  assert.ok(html.includes('href="/data/feed.xml"'));
  assert.match(renderChanges(CH, ['Nobody']), /None of the substations you watch changed/);
  assert.equal(renderChanges({ latest: '2026-11-16', previous: null, events: [] }), '');
  assert.match(watchButton('A"b', ['A"b']), /data-watch="A&quot;b" aria-pressed="true"/);
});

test('deep link finds the card by its CTUIL name', () => {
  const doc = { substations: [{ name: 'Barmer-II*', display_name: 'Barmer-II' }] };
  assert.equal(deepLinkQuery('?ss=Barmer-II%2A', doc), 'Barmer-II');
  assert.equal(deepLinkQuery('?ss=Nope', doc), '');
  assert.equal(deepLinkQuery('', doc), '');
});
