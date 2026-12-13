// Usage analytics with Vercel Web Analytics (no cookies; free tier: 50,000 events a month, page views
// only). The spec's success measure counts visits to the globe and clicks into India readiness cards,
// so the first India interaction of a visit is recorded as a page view of /india.
import { inject, pageview } from '@vercel/analytics';

let started = false;
const seen = new Set();

// Production host only: previews, local and CI servers are not counted (previews would inflate visits).
export const PRODUCTION_HOST = import.meta.env?.VITE_ANALYTICS_HOST || 'renewables-globe.vercel.app';

export function analyticsHost(hostname, production = PRODUCTION_HOST) {
  return !!hostname && hostname.toLowerCase() === production;
}

export function startAnalytics(hostname = globalThis.location?.hostname) {
  if (started || !analyticsHost(hostname)) return false;
  inject({ mode: 'production', framework: 'vite' });
  started = true;
  return true;
}

/** Record a virtual page once per visit (e.g. '/india'); returns true the first time. */
export function markVisit(path) {
  if (seen.has(path)) return false;
  seen.add(path);
  if (started) pageview({ route: path, path });
  return true;
}
