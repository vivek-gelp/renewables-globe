import { test } from 'node:test';
import assert from 'node:assert/strict';
import { nextSheet, viewFromUrl } from '../src/views.js';

test('viewFromUrl reads the hash, and ?ss= opens India', () => {
  assert.equal(viewFromUrl('#india', ''), 'india');
  assert.equal(viewFromUrl('#site', '?ss=Bhadla'), 'site');
  assert.equal(viewFromUrl('', '?ss=Bhadla-II'), 'india');
  assert.equal(viewFromUrl('#nonsense', ''), 'globe');
  assert.equal(viewFromUrl('', ''), 'globe');
});

test('nextSheet cycles peek, half, full', () => {
  assert.equal(nextSheet('peek'), 'half');
  assert.equal(nextSheet('half'), 'full');
  assert.equal(nextSheet('full'), 'peek');
  assert.equal(nextSheet(undefined), 'peek');
});
