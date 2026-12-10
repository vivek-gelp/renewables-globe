import { test } from 'node:test';
import assert from 'node:assert/strict';
import { statusChip } from '../src/readiness.js';

test('status chips use plain words and escape unknown values', () => {
  assert.match(statusChip('red'), /Full/);
  assert.match(statusChip('<x>'), /&lt;x&gt;/);
});
