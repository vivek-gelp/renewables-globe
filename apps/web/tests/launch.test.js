import { test } from 'node:test';
import assert from 'node:assert/strict';
import { analyticsHost, markVisit } from '../src/analytics.js';
import { reportFrom, shouldSend } from '../src/errors.js';
import { errorRecord, MAX_REPORT } from '../server/clientError.js';
import { clientErrorHandler } from '../server/http.js';
import { Readable } from 'node:stream';

test('analytics runs only on the deployed site and counts a virtual page once', () => {
  for (const h of ['globe.shiroienergy.com', 'renewables-globe.vercel.app']) assert.equal(analyticsHost(h), true);
  for (const h of ['localhost', '127.0.0.1', '[::1]', 'globe.localhost', 'shiroienergy.com', '', 'renewables-globe-git-v11-vivek-gelps-projects.vercel.app']) assert.equal(analyticsHost(h), false);
  assert.equal(markVisit('/india-test'), true);
  assert.equal(markVisit('/india-test'), false);
});

test('browser reports keep only message, file name, line and path, and stop at 5 per visit', () => {
  const r = reportFrom({ type: 'error', message: 'boom', filename: 'https://x.test/assets/main-abc.js?v=1', lineno: 3, colno: 9 }, '/');
  assert.deepEqual(r, { kind: 'error', message: 'boom', file: 'main-abc.js', line: 3, col: 9, path: '/' });
  assert.equal(reportFrom({ type: 'unhandledrejection', reason: new Error('nope') }, '/').message, 'nope');
  assert.equal(shouldSend(r), true);
  assert.equal(shouldSend(r), false);                       // same error once
  for (let i = 0; i < 10; i += 1) shouldSend({ ...r, message: `m${i}` });
  assert.equal(shouldSend({ ...r, message: 'late' }), false); // cap reached
});

test('server trims a report and refuses anything else', () => {
  const rec = errorRecord({ message: 'a\nb', file: 'https://evil.test/x/y.js?token=1', line: 5, col: -1, path: '/?ss=Bhadla', ip: '1.2.3.4' });
  assert.deepEqual(rec, { kind: 'error', message: 'a b', file: 'y.js', line: 5, col: null, path: '/' });
  assert.equal(errorRecord({}), null);
  assert.equal(errorRecord([1]), null);
  assert.equal(errorRecord('x'), null);
});

function call(handler, method, body, headers = { 'content-type': 'application/json', host: 'renewables-globe.vercel.app' }) {
  const req = Readable.from(body === undefined ? [] : [Buffer.from(body)]);
  req.method = method;
  req.headers = headers;
  return new Promise((resolve) => {
    const res = { headers: {}, setHeader(k, v) { this.headers[k] = v; }, end(b) { resolve({ status: this.statusCode, body: b }); } };
    handler(req, res);
  });
}

test('client-error endpoint logs valid reports, answers 204, and rejects big or wrong requests', async () => {
  const logged = [];
  const h = clientErrorHandler((r) => logged.push(r));
  assert.equal((await call(h, 'POST', JSON.stringify({ message: 'boom', file: 'a.js', line: 1, col: 2, path: '/' }))).status, 204);
  assert.equal((await call(h, 'POST', 'not json')).status, 204);
  assert.equal((await call(h, 'POST', 'x'.repeat(MAX_REPORT + 1))).status, 413);
  assert.equal((await call(h, 'GET')).status, 405);
  const ok = JSON.stringify({ message: 'x', path: '/' });
  assert.equal((await call(h, 'POST', ok, { 'content-type': 'text/plain', host: 'a.test' })).status, 415);
  assert.equal((await call(h, 'POST', ok, { 'content-type': 'application/json', host: 'a.test', origin: 'https://evil.test' })).status, 403);
  assert.equal((await call(h, 'POST', ok, { 'content-type': 'application/json', host: 'x', origin: 'not a url' })).status, 403);
  assert.equal((await call(h, 'POST', JSON.stringify({ message: 'same', path: '/' }), { 'content-type': 'application/json; charset=utf-8', host: 'a.test', origin: 'https://a.test' })).status, 204);
  assert.equal(logged.length, 2);
  assert.equal(logged[0].message, 'boom');
});
