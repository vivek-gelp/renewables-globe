// plants/v1 queries (docs/contracts/plants-v1.md). Pure functions over the columnar file that
// services/jobs/build_globe.py writes (--api-out); no I/O here, so tests run on a fixture.

export const CONTRACT = 'plants/v1';
export const MAX_LIMIT = 1000;
export const DEFAULT_LIMIT = 100;
export const MAX_RADIUS_KM = 2000;
const FILTERS = new Set(['country_code', 'state_code', 'technology', 'near', 'radius_km', 'limit', 'cursor']);
const TECHNOLOGIES = new Set(['solar', 'wind', 'hydro', 'storage', 'geothermal', 'biomass', 'other']);

export class BadRequest extends Error {}

/** Columnar doc -> store with records and an id index. */
export function makeStore(doc) {
  if (doc.contract !== CONTRACT) throw new Error(`expected ${CONTRACT}, got ${doc.contract}`);
  const cols = doc.columns;
  const plants = doc.rows.map((r) => Object.fromEntries(cols.map((c, i) => [c, r[i]])));
  const byId = new Map(plants.map((p) => [p.plant_id, p]));
  return { plants, byId, as_of: doc.as_of, built_at: doc.built_at, count: plants.length };
}

export function getPlant(store, plantId) {
  return store.byId.get(String(plantId ?? '')) ?? null;
}

const R_KM = 6371.0088;
export function haversineKm(lat1, lon1, lat2, lon2) {
  const r = Math.PI / 180;
  const dlat = (lat2 - lat1) * r;
  const dlon = (lon2 - lon1) * r;
  const h = Math.sin(dlat / 2) ** 2 + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(dlon / 2) ** 2;
  return 2 * R_KM * Math.asin(Math.min(1, Math.sqrt(h)));
}

function encodeCursor(offset) {
  return Buffer.from(JSON.stringify({ o: offset })).toString('base64url');
}

function decodeCursor(c) {
  try {
    const o = JSON.parse(Buffer.from(String(c), 'base64url').toString()).o;
    if (Number.isInteger(o) && o >= 0) return o;
  } catch { /* fall through */ }
  throw new BadRequest('cursor is not one this API returned');
}

function num(name, v) {
  const n = Number(v);
  if (v === '' || v === null || !Number.isFinite(n)) throw new BadRequest(`${name} must be a number`);
  return n;
}

/** Validate query arguments (strings from a URL or values from an MCP call) into a plain object. */
export function parseQuery(args) {
  const a = {};
  for (const [k, v] of Object.entries(args ?? {})) {
    if (v === undefined || v === null || v === '') continue;
    if (!FILTERS.has(k)) throw new BadRequest(`unknown argument ${k}; allowed: ${[...FILTERS].join(', ')}`);
    a[k] = v;
  }
  const q = { limit: DEFAULT_LIMIT, offset: 0 };
  if (a.country_code) {
    q.country_code = String(a.country_code).toUpperCase();
    if (!/^[A-Z]{3}$/.test(q.country_code)) throw new BadRequest('country_code must be ISO 3166-1 alpha-3, e.g. IND');
  }
  if (a.state_code) {
    q.state_code = String(a.state_code).toUpperCase();
    if (!/^[A-Z]{2}-[A-Z0-9]{1,3}$/.test(q.state_code)) throw new BadRequest('state_code must be ISO 3166-2, e.g. IN-RJ');
  }
  if (a.technology) {
    q.technology = String(a.technology).toLowerCase();
    if (!TECHNOLOGIES.has(q.technology)) throw new BadRequest(`technology must be one of ${[...TECHNOLOGIES].join(', ')}`);
  }
  if ((a.near === undefined) !== (a.radius_km === undefined)) throw new BadRequest('near and radius_km go together');
  if (a.near !== undefined) {
    const parts = Array.isArray(a.near) ? a.near : String(a.near).split(',');
    if (parts.length !== 2) throw new BadRequest('near must be lat,lon');
    const [lat, lon] = parts.map((p) => num('near', p));
    if (Math.abs(lat) > 90 || Math.abs(lon) > 180) throw new BadRequest('near is out of range');
    const radius = num('radius_km', a.radius_km);
    if (radius <= 0 || radius > MAX_RADIUS_KM) throw new BadRequest(`radius_km must be > 0 and <= ${MAX_RADIUS_KM}`);
    q.near = { lat, lon, radius };
  }
  if (a.limit !== undefined) {
    const n = num('limit', a.limit);
    if (!Number.isInteger(n) || n < 1 || n > MAX_LIMIT) throw new BadRequest(`limit must be a whole number from 1 to ${MAX_LIMIT}`);
    q.limit = n;
  }
  if (a.cursor !== undefined) q.offset = decodeCursor(a.cursor);
  return q;
}

/** find_plants: all filters must match; with near, results are nearest first and carry distance_km. */
export function findPlants(store, args) {
  const q = parseQuery(args);
  let hits = [];
  for (const p of store.plants) {
    if (q.country_code && p.country_code !== q.country_code) continue;
    if (q.state_code && p.state_code !== q.state_code) continue;
    if (q.technology && p.technology !== q.technology) continue;
    if (q.near) {
      const d = haversineKm(q.near.lat, q.near.lon, p.lat, p.lon);
      if (d > q.near.radius) continue;
      hits.push({ p, d });
    } else {
      hits.push({ p });
    }
  }
  if (q.near) hits.sort((x, y) => x.d - y.d || (x.p.plant_id < y.p.plant_id ? -1 : 1));
  const page = hits.slice(q.offset, q.offset + q.limit);
  const end = q.offset + page.length;
  return {
    contract: CONTRACT,
    as_of: store.as_of,
    total: hits.length,
    next_cursor: end < hits.length ? encodeCursor(end) : null,
    plants: page.map(({ p, d }) => (d === undefined ? p : { ...p, distance_km: Math.round(d * 100) / 100 })),
  };
}

export function plantResponse(store, plant) {
  return { contract: CONTRACT, as_of: store.as_of, next_cursor: null, plants: [plant] };
}
