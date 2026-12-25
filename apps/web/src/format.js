// Pure helpers, tested in tests/format.test.js

// Plant dots on the light steel map (DESIGN.md): marks only, each 3:1 or more on land #eef1f4
export const TECH_COLORS = {
  solar: '#c25e0c',
  wind: '#1f5fa6',
  hydro: '#0e7c7b',
  storage: '#7b3fbf',
  geothermal: '#b0306a',
  biomass: '#4d7a12',
  other: '#6d747a',
};

export function mw(v) {
  if (v == null || Number.isNaN(v)) return '–';
  if (v >= 1000) return `${(v / 1000).toFixed(v >= 10000 ? 0 : 1)} GW`;
  return `${v.toFixed(v >= 100 ? 0 : 1)} MW`;
}

export function ageLabel(isoDate, now = new Date()) {
  const days = Math.floor((now - new Date(isoDate)) / 86400000);
  if (days < 1) return 'today';
  if (days < 60) return `${days} day${days === 1 ? '' : 's'} old`;
  const months = Math.round(days / 30.4);
  if (months < 24) return `${months} months old`;
  return `${(days / 365.25).toFixed(1)} years old`;
}

export function methodLabel(method) {
  if (method === 'clearsky-v1') return 'Clear-sky estimate: what solar plants would make under a cloudless sky this hour, recomputed in your browser as the hour turns. It is an upper bound, and wind is not estimated yet. A weather-based estimate replaces it in a later release.';
  if (method && method.startsWith('ecmwf-ifs')) return 'Estimate from the ECMWF IFS open-data forecast (3-hourly irradiance and 100 m wind) and each plant\'s capacity, recomputed in your browser every hour. Not metered output. Checked daily against actual output in Germany; India accuracy is not yet checked. At dawn and dusk, solar shows the clear-sky value.';
  return 'Estimate method unknown.';
}

export function escapeHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}
