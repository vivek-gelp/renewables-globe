// Site screening for one state (v1.1, Tamil Nadu first): ~1 km cells from /data/site_<state>.bin, scored in
// the browser with the user's weights (same rule as features/site_score, parity-tested), painted on the
// map as an image, and a one-page report when a cell is clicked. A screening aid, not a site assessment.
import { escapeHtml } from './format.js';

export const FACTORS = ['slope', 'low_ground', 'land', 'grid', 'ctuil'];
export const FACTOR_LABEL = { slope: 'Flat ground', low_ground: 'Not low-lying', land: 'Open land', grid: 'Near a 220 kV+ substation', ctuil: 'Near an ISTS substation with room' };
const LAND_VALUE = { lc_bare: 1, lc_shrub_grass: 1, lc_crop: 0.6, lc_tree: 0.2, lc_built: 0, lc_water: 0, lc_wetland: 0 };
export const DEFAULT_WEIGHTS = { slope: 3, low_ground: 3, land: 2, grid: 3, ctuil: 2 };

const isNum = (v) => typeof v === 'number' && Number.isFinite(v);
function ramp(v, good, bad) {
  if (!isNum(v)) return 0;
  return Math.max(0, Math.min(1, (v - bad) / (good - bad)));
}
const round = (v, d) => { const f = 10 ** d; return Math.round((v + Number.EPSILON) * f) / f; };

export function exclusions(c) {
  const out = [];
  if ((c.lc_water || 0) + (c.lc_wetland || 0) > 0.3) out.push('mostly water or wetland');
  if ((c.lc_built || 0) > 0.5) out.push('mostly built-up');
  if ((c.slope_p90_deg || 0) > 20) out.push('steep (slope over 20 degrees in parts)');
  return out;
}

export function factors(c, plantMw = 50) {
  const m = c.ctuil_solar_margin_mw;
  const room = isNum(m) && m >= plantMw;
  let land = 0;
  for (const [k, v] of Object.entries(LAND_VALUE)) land += (c[k] || 0) * v;
  return {
    slope: ramp(c.slope_mean_deg, 2, 8),
    low_ground: ramp(c.rel_elev_5km_m, 5, 1),
    land: Math.max(0, Math.min(1, land)),
    grid: ramp(c.dist_sub220_km, 5, 30),
    ctuil: ramp(c.dist_ctuil_km, 25, 150) * (room ? 1 : 0.3),
  };
}

export function siteScore(c, weights = null, plantMw = 50) {
  const w = { ...DEFAULT_WEIGHTS, ...(weights || {}) };
  const f = factors(c, plantMw);
  const ex = exclusions(c);
  let total = 0; let sum = 0;
  for (const k of FACTORS) { const wk = Math.max(0, w[k]); total += wk; sum += wk * f[k]; }
  const score = ex.length || total === 0 ? 0 : (100 * sum) / total;
  return { score: round(score, 1), factors: f, excluded: ex };
}

/** Binary columns -> typed arrays, as described by site_<state>.json. */
export function decode(meta, buf) {
  const cols = {};
  for (const c of meta.columns) {
    const T = c.dtype === 'u2' ? Uint16Array : Uint8Array;
    cols[c.name] = { a: new T(buf, c.offset, meta.n), scale: c.scale, dtype: c.dtype };
  }
  const index = new Int32Array(meta.nx * meta.ny).fill(-1);
  for (let i = 0; i < meta.n; i += 1) index[cols.iy.a[i] * meta.nx + cols.ix.a[i]] = i;
  return { meta, cols, index };
}

const MAX = { u1: 255, u2: 65535 };

export function cellAt(site, i) {
  const c = { capped: {} };
  for (const [name, { a, scale, dtype }] of Object.entries(site.cols)) {
    c[name] = a[i] / scale;
    if (a[i] === MAX[dtype]) c.capped[name] = true;   // stored at the column's ceiling: true value is higher
  }
  const ct = site.meta.ctuil[c.ctuil] || {};
  c.ctuil_name = ct.name;
  c.ctuil_solar_margin_mw = ct.solar_margin_mw ?? null;
  c.lon = site.meta.bbox[0] + (c.ix + 0.5) * site.meta.step;
  c.lat = site.meta.bbox[1] + (c.iy + 0.5) * site.meta.step;
  return c;
}

export function indexAt(site, lon, lat) {
  const { bbox, step, nx, ny } = site.meta;
  const ix = Math.floor((lon - bbox[0]) / step);
  const iy = Math.floor((lat - bbox[1]) / step);
  if (ix < 0 || iy < 0 || ix >= nx || iy >= ny) return -1;
  return site.index[iy * nx + ix];
}

export function scoreAll(site, weights, plantMw) {
  const out = new Float32Array(site.meta.n);
  for (let i = 0; i < site.meta.n; i += 1) out[i] = siteScore(cellAt(site, i), weights, plantMw).score;
  return out;
}

// colour ramp: red (poor) -> amber -> green (good); excluded cells grey, transparent outside the state
function colour(s) {
  if (s <= 0) return [120, 120, 120, 110];
  const t = Math.max(0, Math.min(1, (s - 30) / 60));
  const r = t < 0.5 ? 215 : Math.round(215 - (t - 0.5) * 2 * 170);
  const g = t < 0.5 ? Math.round(60 + t * 2 * 120) : 180;
  return [r, g, 60, 170];
}

/** RGBA pixels (row 0 = north) for an image source over the state's bounding box. */
export function paint(site, scores) {
  const { nx, ny, n } = site.meta;
  const px = new Uint8ClampedArray(nx * ny * 4);
  for (let i = 0; i < n; i += 1) {
    const row = ny - 1 - site.cols.iy.a[i];
    const o = (row * nx + site.cols.ix.a[i]) * 4;
    const [r, g, b, a] = colour(scores[i]);
    px[o] = r; px[o + 1] = g; px[o + 2] = b; px[o + 3] = a;
  }
  return px;
}

export function topShare(scores, threshold = 70) {
  let k = 0;
  for (const s of scores) if (s >= threshold) k += 1;
  return k / (scores.length || 1);
}

const pct = (v) => `${Math.round(v * 100)}%`;
/** A value stored at its column's ceiling is shown as "over X" (X rounded down), never as if exact. */
export function shown(c, name, text) {
  return c.capped?.[name] ? `over ${text(Math.floor(c[name]))}` : text(c[name]);
}
export function reportHtml(site, c, weights, plantMw) {
  const r = siteScore(c, weights, plantMw);
  const m = site.meta;
  const rows = FACTORS.map((k) => `<div class="row"><span>${escapeHtml(FACTOR_LABEL[k])} (weight ${escapeHtml(weights[k])})</span><span>${Math.round(r.factors[k] * 100)}/100</span></div>`).join('');
  const land = `tree ${pct(c.lc_tree)}, shrub/grass ${pct(c.lc_shrub_grass)}, crop ${pct(c.lc_crop)}, built ${pct(c.lc_built)}, bare ${pct(c.lc_bare)}, water/wetland ${pct(c.lc_water + c.lc_wetland)}`;
  const margin = c.ctuil_solar_margin_mw == null ? 'margin not stated' : `${Math.round(c.ctuil_solar_margin_mw)} MW solar-hour margin`;
  return `<div class="popup"><h3>Site screening: ${r.excluded.length ? 'excluded' : `${r.score}/100`}</h3>
    ${r.excluded.length ? `<div class="sub">${r.excluded.map(escapeHtml).join('; ')}</div>` : ''}
    <div class="sub">Cell ${c.lat.toFixed(3)}, ${c.lon.toFixed(3)} (about 1 km), ${escapeHtml(m.state)}, for a ${escapeHtml(plantMw)} MW plant.</div>
    ${rows}
    <div class="sub">Slope ${shown(c, 'slope_mean_deg', (v) => `${v.toFixed(1)}°`)} mean, ${shown(c, 'slope_p90_deg', (v) => `${v.toFixed(0)}°`)} in the steepest tenth; ${shown(c, 'rel_elev_5km_m', (v) => `${v.toFixed(1)} m`)} above the lowest ground within 5 km; elevation ${Math.round(c.elev_m)} m.</div>
    <div class="sub">Land: ${escapeHtml(land)}.</div>
    <div class="sub">${shown(c, 'dist_sub220_km', (v) => `${v.toFixed(1)} km`)} to the nearest 220 kV+ substation (OpenStreetMap); ${shown(c, 'dist_ctuil_km', (v) => `${Math.round(v)} km`)} to ${escapeHtml(c.ctuil_name || 'an ISTS substation')} (${escapeHtml(margin)}, CTUIL).</div>
    <div class="sub">Not scored: ${escapeHtml(m.not_scored.join('; '))}. Sources: Copernicus DEM GLO-30, ESA WorldCover 2021 (CC BY 4.0), OpenStreetMap (ODbL), CTUIL. Screening only: check land, title and flooding on the ground.</div></div>`;
}
