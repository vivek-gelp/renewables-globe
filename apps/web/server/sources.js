// sources/v1 queries (docs/contracts/sources-v1.md) over the sources.json that
// `python -m services.jobs.scan_sources export` writes. Same rules as data/registry find().
import { BadRequest } from './plants.js';

export const CONTRACT = 'sources/v1';
const FILTERS = new Set(['country', 'kind', 'product', 'subdivision', 'include_leads']);

export function parseSourceQuery(args) {
  const q = {};
  for (const [k, v] of Object.entries(args ?? {})) {
    if (v === undefined || v === null || v === '') continue;
    if (!FILTERS.has(k)) throw new BadRequest(`unknown argument ${k}; allowed: ${[...FILTERS].join(', ')}`);
    q[k] = v;
  }
  if (q.country) {
    q.country = String(q.country).toUpperCase();
    if (!/^[A-Z]{3}$/.test(q.country)) throw new BadRequest('country must be ISO 3166-1 alpha-3, e.g. IND');
  }
  if (q.subdivision) {
    q.subdivision = String(q.subdivision).toUpperCase();
    if (!/^[A-Z]{2}-[A-Z0-9]{1,3}$/.test(q.subdivision)) throw new BadRequest('subdivision must be ISO 3166-2, e.g. IN-RJ');
  }
  if (q.kind) q.kind = String(q.kind).toLowerCase();
  if (q.product) q.product = String(q.product).toLowerCase();
  const leads = q.include_leads;
  if (leads === undefined) q.include_leads = false;
  else if (leads === true || leads === 'true' || leads === '1') q.include_leads = true;
  else if (leads === false || leads === 'false' || leads === '0') q.include_leads = false;
  else throw new BadRequest('include_leads must be true or false');
  return q;
}

/** find_sources: rows for a country (global '*' rows included), kind, product (used_by), subdivision. */
export function findSources(doc, args) {
  if (doc.contract !== CONTRACT) throw new Error(`expected ${CONTRACT}, got ${doc.contract}`);
  const q = parseSourceQuery(args);
  const sources = doc.sources.filter((s) => {
    const cs = s.countries ?? [];
    if (q.country && !(cs.includes(q.country) || (cs.length === 1 && cs[0] === '*'))) return false;
    if (q.kind && !(s.kinds ?? []).includes(q.kind)) return false;
    if (q.product && !(s.used_by ?? []).includes(q.product)) return false;
    if (q.subdivision && s.subdivision !== q.subdivision) return false;
    return true;
  });
  const leads = !q.include_leads ? [] : doc.leads.filter((l) => !q.country || (l.countries ?? []).includes(q.country));
  return { contract: CONTRACT, as_of: doc.as_of, count: sources.length, sources, lead_count: leads.length, leads };
}
