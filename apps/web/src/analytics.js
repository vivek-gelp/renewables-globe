// Usage analytics with Vercel Web Analytics (no cookies; free tier: 50,000 events a month, page views
// only). The spec's success measure counts visits to the globe and clicks into India readiness cards,
// so the first India interaction of a visit is recorded as a page view of /india.
import { inject, pageview } from '@vercel/analytics';

let started = false;
const seen = new Set();

/** Only on the deployed site: local and CI servers have no /_vercel/insights script. */
export function analyticsHost(hostname) {
  return !!hostname && !/^(localhost|127\.0\.0\.1|\[::1\])$/.test(hostname) && !hostname.endsWith('.localhost');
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
