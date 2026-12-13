// Node (req, res) handlers shared by the Vercel functions in ../api and the local server
// (scripts/api-server.mjs). Only plain Node APIs are used, so both runtimes behave the same.
import { BadRequest, findPlants, getPlant, plantResponse } from './plants.js';
import { findSources } from './sources.js';
import { handleRpc } from './mcp.js';
import { errorRecord, MAX_REPORT } from './clientError.js';

const MAX_BODY = 64 * 1024;
const CACHE = 'public, max-age=300, s-maxage=3600, stale-while-revalidate=86400';

function send(res, status, body, extra = {}) {
  res.statusCode = status;
  res.setHeader('Access-Control-Allow-Origin', '*');
  for (const [k, v] of Object.entries(extra)) res.setHeader(k, v);
  if (body === undefined) return res.end();
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.end(JSON.stringify(body));
}

function preflight(req, res, methods) {
  if (req.method !== 'OPTIONS') return false;
  send(res, 204, undefined, {
    'Access-Control-Allow-Methods': methods,
    'Access-Control-Allow-Headers': 'Content-Type, Accept, Mcp-Protocol-Version, Mcp-Session-Id',
    'Access-Control-Max-Age': '86400',
  });
  return true;
}

/** Query arguments from the URL; Vercel rewrites put path params (id) in the query too. */
export function queryOf(req) {
  const u = new URL(req.url || '/', 'http://x');
  const q = {};
  for (const [k, v] of u.searchParams) {
    if (k in q) throw new BadRequest(`${k} given more than once`);
    q[k] = v;
  }
  const m = u.pathname.match(/\/v1\/plants\/([^/]+)$/);
  if (m) {
    try {
      q.id = decodeURIComponent(m[1]);
    } catch {
      throw new BadRequest('plant_id is not a valid URL path segment');
    }
  }
  return q;
}

function getOnly(req, res) {
  if (preflight(req, res, 'GET, OPTIONS')) return false;
  if (req.method !== 'GET' && req.method !== 'HEAD') {
    send(res, 405, { error: 'use GET' }, { Allow: 'GET, OPTIONS' });
    return false;
  }
  return true;
}

function guard(res, fn) {
  try {
    fn();
  } catch (e) {
    if (e instanceof BadRequest) return send(res, 400, { error: e.message });
    console.error(e);
    send(res, 500, { error: 'internal error' });
  }
}

export function plantsHandler(deps) {
  return (req, res) => guard(res, () => {
    if (!getOnly(req, res)) return;
    const { id, ...args } = queryOf(req);
    const store = deps.plants();
    if (id !== undefined) {
      const p = getPlant(store, id);
      if (!p) return send(res, 404, { error: `no plant with plant_id ${id}` });
      return send(res, 200, plantResponse(store, p), { 'Cache-Control': CACHE });
    }
    send(res, 200, findPlants(store, args), { 'Cache-Control': CACHE });
  });
}

export function sourcesHandler(deps) {
  return (req, res) => guard(res, () => {
    if (!getOnly(req, res)) return;
    send(res, 200, findSources(deps.sources(), queryOf(req)), { 'Cache-Control': CACHE });
  });
}

async function readBody(req) {
  if (req.body !== undefined) return typeof req.body === 'string' ? req.body : JSON.stringify(req.body);
  let size = 0;
  const chunks = [];
  for await (const c of req) {
    size += c.length;
    if (size > MAX_BODY) throw new BadRequest('request body too large');
    chunks.push(c);
  }
  return Buffer.concat(chunks).toString('utf8');
}

export function mcpHandler(deps) {
  return async (req, res) => {
    if (preflight(req, res, 'POST, OPTIONS')) return;
    if (req.method !== 'POST') {
      // no server-initiated stream (GET) and no sessions (DELETE)
      return send(res, 405, { error: 'MCP endpoint: POST JSON-RPC messages here' }, { Allow: 'POST, OPTIONS' });
    }
    let msg;
    try {
      const body = await readBody(req);
      if (body.length > MAX_BODY) throw new BadRequest('request body too large');
      msg = JSON.parse(body);
    } catch (e) {
      return send(res, 400, { jsonrpc: '2.0', id: null, error: { code: -32700, message: e instanceof BadRequest ? e.message : 'Parse error' } });
    }
    try {
      const reply = handleRpc(msg, deps);
      if (reply === null) return send(res, 202);
      send(res, 200, reply);
    } catch (e) {
      console.error(e);
      send(res, 500, { jsonrpc: '2.0', id: msg?.id ?? null, error: { code: -32603, message: 'internal error' } });
    }
  };
}

/** POST /api/client-error: one log line per browser error report, always 204 (nothing to tell the page). */
export function clientErrorHandler(log = (rec) => console.error('[client-error]', JSON.stringify(rec))) {
  return async (req, res) => {
    if (req.method !== 'POST') return send(res, 405, { error: 'POST an error report' }, { Allow: 'POST' });
    const h = req.headers || {};
    if (!/^application\/json\b/i.test(h['content-type'] || '')) return send(res, 415, { error: 'send JSON' });
    // Same-origin only: a browser on another site sends its own Origin; no Origin (curl, beacons on old browsers) is allowed.
    const host = String(h['x-forwarded-host'] || h.host || '').split(',')[0].trim().toLowerCase();
    if (h.origin && host) {
      let from = '';
      try { from = new URL(h.origin).host.toLowerCase(); } catch { /* bad Origin */ }
      if (from !== host) return send(res, 403, { error: 'reports only from this site' });
    }
    try {
      const body = await readBody(req);
      if (body.length > MAX_REPORT) return send(res, 413, { error: 'report too large' });
      const rec = errorRecord(JSON.parse(body));
      if (rec) log(rec);
    } catch {
      /* malformed report: ignore */
    }
    send(res, 204);
  };
}
