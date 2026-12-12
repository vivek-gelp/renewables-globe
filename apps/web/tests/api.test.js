// plants/v1, sources/v1 and MCP on real sample records (fixtures cut from the GEM build and the register).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { BadRequest, findPlants, getPlant, haversineKm, makeStore, MAX_LIMIT } from '../server/plants.js';
import { findSources } from '../server/sources.js';
import { handleRpc, TOOLS } from '../server/mcp.js';
import { mcpHandler, plantsHandler, sourcesHandler } from '../server/http.js';

const fixture = (f) => JSON.parse(readFileSync(new URL(`./fixtures/${f}`, import.meta.url), 'utf8'));
const store = makeStore(fixture('plants_v1_sample.json'));
const sourcesDoc = fixture('sources_v1_sample.json');
const deps = { plants: () => store, sources: () => sourcesDoc };
const BHADLA = '27.54,71.91';
const KEYS = ['plant_id', 'source_id', 'source_ref', 'name', 'country_code', 'state_code', 'technology', 'status',
  'capacity_ac_mw', 'capacity_dc_mwp', 'connection', 'commissioned_year', 'lat', 'lon', 'as_of'];

test('records carry every plants/v1 field, with source and as_of', () => {
  const p = store.plants[0];
  assert.deepEqual(Object.keys(p), KEYS);
  assert.ok(store.plants.every((x) => x.source_id === 'gem-gipt' && x.as_of === '2026-09-01'));
});

test('get_plant by id, null when missing', () => {
  const p = store.plants[3];
  assert.equal(getPlant(store, p.plant_id), p);
  assert.equal(getPlant(store, 'pl_000000000000'), null);
});

test('filters combine, and state codes are the current ISO ones', () => {
  const rj = findPlants(store, { country_code: 'ind', state_code: 'IN-RJ', technology: 'solar' });
  assert.ok(rj.plants.length > 10);
  assert.ok(rj.plants.every((p) => p.country_code === 'IND' && p.state_code === 'IN-RJ' && p.technology === 'solar'));
  assert.equal(findPlants(store, { state_code: 'IN-TS' }).total, 5);
  assert.equal(findPlants(store, { state_code: 'IN-TG' }).total, 0);
  assert.equal(findPlants(store, { country_code: 'RUS' }).total, 0);
});

test('near + radius_km: nearest first, all within the radius, with distance_km', () => {
  const r = findPlants(store, { near: BHADLA, radius_km: '25' });
  assert.ok(r.plants.length > 5);
  const d = r.plants.map((p) => p.distance_km);
  assert.deepEqual(d, [...d].sort((a, b) => a - b));
  assert.ok(r.plants.every((p) => haversineKm(27.54, 71.91, p.lat, p.lon) <= 25));
  assert.ok(r.plants.some((p) => p.name.startsWith('Bhadla')));
  // Bhadla to Jodhpur is about 190 km
  assert.ok(Math.abs(haversineKm(27.54, 71.91, 26.24, 73.02) - 182) < 10);
});

test('pages with next_cursor cover every match once', () => {
  const all = findPlants(store, { country_code: 'IND', limit: 1000 });
  const seen = [];
  let cursor;
  do {
    const page = findPlants(store, { country_code: 'IND', limit: 7, cursor });
    seen.push(...page.plants.map((p) => p.plant_id));
    cursor = page.next_cursor;
  } while (cursor);
  assert.deepEqual(seen, all.plants.map((p) => p.plant_id));
  assert.equal(all.next_cursor, null);
});

test('bad arguments are refused with a reason', () => {
  const bad = [{ limit: MAX_LIMIT + 1 }, { limit: '0' }, { limit: '2.5' }, { near: BHADLA }, { radius_km: 5 },
    { near: '91,0', radius_km: 5 }, { near: 'a,b', radius_km: 5 }, { near: BHADLA, radius_km: 5000 },
    { technology: 'coal' }, { country_code: 'IN' }, { state_code: 'Rajasthan' }, { cursor: 'nope' }, { colour: 'red' }];
  for (const args of bad) assert.throws(() => findPlants(store, args), BadRequest, JSON.stringify(args));
});

test('find_sources: country includes global rows; kind, product, subdivision, leads', () => {
  const ind = findSources(sourcesDoc, { country: 'IND' });
  assert.ok(ind.sources.some((s) => s.id === 'ind-ctuil') && ind.sources.some((s) => s.id === 'gem-gipt'));
  assert.ok(!ind.sources.some((s) => s.id === 'opsd'));
  assert.equal(ind.lead_count, 0);
  const grid = findSources(sourcesDoc, { country: 'IND', kind: 'grid', product: 'globe' });
  assert.ok(grid.sources.every((s) => s.kinds.includes('grid') && s.used_by.includes('globe')));
  assert.deepEqual(findSources(sourcesDoc, { subdivision: 'in-rj' }).sources.map((s) => s.id), ['ind-sldc-rj']);
  const leads = findSources(sourcesDoc, { country: 'DEU', include_leads: 'true' });
  assert.ok(leads.lead_count > 0 && leads.leads.every((l) => l.countries.includes('DEU')));
  assert.equal(findSources(sourcesDoc, {}).count, sourcesDoc.count);
  assert.throws(() => findSources(sourcesDoc, { include_leads: 'yes' }), BadRequest);
  assert.throws(() => findSources(sourcesDoc, { country: 'India' }), BadRequest);
});

const rpc = (method, params, id = 1) => handleRpc({ jsonrpc: '2.0', id, method, params }, deps);

test('MCP: initialize, tools/list, notifications', () => {
  const init = rpc('initialize', { protocolVersion: '2025-06-18', capabilities: {}, clientInfo: { name: 't', version: '1' } });
  assert.equal(init.result.protocolVersion, '2025-06-18');
  assert.ok(init.result.capabilities.tools);
  assert.equal(rpc('initialize', { protocolVersion: '1999-01-01' }).result.protocolVersion, '2025-11-25');
  assert.equal(handleRpc({ jsonrpc: '2.0', method: 'notifications/initialized' }, deps), null);
  assert.deepEqual(rpc('tools/list').result.tools.map((t) => t.name), ['get_plant', 'find_plants', 'find_sources']);
  assert.ok(TOOLS.every((t) => t.inputSchema.type === 'object' && t.annotations.readOnlyHint));
  assert.equal(rpc('nope').error.code, -32601);
  assert.equal(handleRpc([{ jsonrpc: '2.0', id: 1, method: 'ping' }], deps).error.code, -32600);
});

test('MCP tools return the same shape as the API', () => {
  const id = store.plants[0].plant_id;
  const one = rpc('tools/call', { name: 'get_plant', arguments: { plant_id: id } }).result;
  assert.equal(one.isError, false);
  assert.equal(one.structuredContent.plants[0].plant_id, id);
  assert.deepEqual(JSON.parse(one.content[0].text), one.structuredContent);
  const missing = rpc('tools/call', { name: 'get_plant', arguments: { plant_id: 'pl_x' } }).result;
  assert.equal(missing.isError, true);
  const near = rpc('tools/call', { name: 'find_plants', arguments: { near: BHADLA, radius_km: 25, limit: 3 } }).result;
  assert.equal(near.structuredContent.plants.length, 3);
  assert.deepEqual(near.structuredContent, findPlants(store, { near: BHADLA, radius_km: 25, limit: 3 }));
  const bad = rpc('tools/call', { name: 'find_plants', arguments: { limit: 5000 } }).result;
  assert.equal(bad.isError, true);
  assert.match(bad.content[0].text, /limit/);
  const src = rpc('tools/call', { name: 'find_sources', arguments: { country: 'IND', kind: 'market' } }).result;
  assert.ok(src.structuredContent.sources.some((s) => s.id === 'ind-iex'));
  assert.equal(rpc('tools/call', { name: 'nope', arguments: {} }).error.code, -32602);
});

// --- HTTP handlers with Node-style req/res stand-ins ---
function call(handler, { method = 'GET', url = '/', body } = {}) {
  return new Promise((resolve) => {
    const headers = {};
    const res = {
      statusCode: 200,
      setHeader: (k, v) => { headers[k.toLowerCase()] = v; },
      end: (b) => resolve({ status: res.statusCode, headers, json: b ? JSON.parse(b) : undefined }),
    };
    const req = { method, url, async *[Symbol.asyncIterator]() { if (body !== undefined) yield Buffer.from(body); } };
    handler(req, res);
  });
}

test('HTTP: /v1/plants/{id} 200 and 404, list with filters, 400 on bad input, CORS', async () => {
  const h = plantsHandler(deps);
  const id = store.plants[0].plant_id;
  const one = await call(h, { url: `/v1/plants/${id}` });
  assert.equal(one.status, 200);
  assert.equal(one.json.plants[0].plant_id, id);
  assert.equal(one.headers['access-control-allow-origin'], '*');
  assert.equal((await call(h, { url: `/api/plants?id=${id}` })).json.plants[0].plant_id, id);
  assert.equal((await call(h, { url: '/v1/plants/pl_000000000000' })).status, 404);
  assert.equal((await call(h, { url: '/v1/plants/%E0%A4' })).status, 400); // malformed percent-escape
  const list = await call(h, { url: `/v1/plants?near=${BHADLA}&radius_km=25&limit=2` });
  assert.equal(list.json.contract, 'plants/v1');
  assert.equal(list.json.plants.length, 2);
  assert.ok(list.json.next_cursor);
  const bad = await call(h, { url: '/v1/plants?limit=5000' });
  assert.equal(bad.status, 400);
  assert.match(bad.json.error, /limit/);
  assert.equal((await call(h, { url: '/v1/plants?limit=1&limit=2' })).status, 400);
  assert.equal((await call(h, { method: 'POST', url: '/v1/plants' })).status, 405);
  assert.equal((await call(h, { method: 'OPTIONS', url: '/v1/plants' })).status, 204);
});

test('HTTP: /v1/sources', async () => {
  const r = await call(sourcesHandler(deps), { url: '/v1/sources?country=IND&kind=grid' });
  assert.equal(r.status, 200);
  assert.ok(r.json.sources.some((s) => s.id === 'ind-ctuil'));
});

test('HTTP: /mcp JSON-RPC over POST; notification 202; bad JSON 400; GET 405', async () => {
  const h = mcpHandler(deps);
  const body = JSON.stringify({ jsonrpc: '2.0', id: 7, method: 'tools/call', params: { name: 'find_plants', arguments: { state_code: 'IN-TS' } } });
  const r = await call(h, { method: 'POST', url: '/mcp', body });
  assert.equal(r.status, 200);
  assert.equal(r.json.id, 7);
  assert.equal(r.json.result.structuredContent.total, 5);
  assert.equal((await call(h, { method: 'POST', url: '/mcp', body: '{"jsonrpc":"2.0","method":"notifications/initialized"}' })).status, 202);
  assert.equal((await call(h, { method: 'POST', url: '/mcp', body: '{nope' })).status, 400);
  assert.equal((await call(h, { method: 'POST', url: '/mcp', body: 'x'.repeat(70000) })).status, 400);
  assert.equal((await call(h, { method: 'GET', url: '/mcp' })).status, 405);
});
