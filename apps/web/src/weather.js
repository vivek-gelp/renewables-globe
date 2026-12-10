// Weather-based estimate for the current hour (method 'ecmwf-ifs-v1'). Port of
// features/live_output/factors.py:estimate_from_factors; tests/weather.test.js checks it against
// numbers the Python code writes in CI.
//
// The job ships one byte per plant per forecast step (weather.bin): for solar the clearness kt of
// the 3-hour interval ending at that step, for wind the 100 m wind speed at that step. The browser
// multiplies its own clear-sky estimate for the current hour by kt, and runs the wind speed
// (interpolated in time) through the power curve, so the view moves every hour between runs.
import { estimateClearsky } from './clearsky.js';

export const KT_SCALE = 200;
export const WS_SCALE = 10;
export const NONE = 255;
export const MAX_RUN_AGE_H = 30; // older runs are stale: fall back to clear-sky and say so

const CUT_IN = 3;
const RATED = 12;
const CUT_OUT = 25;
const FARM_LOSS = 0.12;

export function windOutputMw(cap, ws) {
  let p = 0;
  if (ws >= CUT_IN && ws < RATED) p = (ws ** 3 - CUT_IN ** 3) / (RATED ** 3 - CUT_IN ** 3);
  else if (ws >= RATED && ws <= CUT_OUT) p = 1;
  return cap * Math.min(Math.max(p, 0), 1) * (1 - FARM_LOSS);
}

/** Usable weather for validAt, or null (missing, outside the forecast window, or too old). */
export function weatherFor(meta, bytes, validAt) {
  const w = meta?.weather;
  if (!w || !bytes || bytes.length !== w.rows * w.steps_h.length) return null;
  const runMs = Date.parse(w.run);
  const h = (validAt.getTime() - runMs) / 3600000;
  const steps = w.steps_h;
  if (!(h >= steps[0] && h <= steps[steps.length - 1])) return null;
  if (h > MAX_RUN_AGE_H) return null;
  let k = steps.findIndex((s) => s >= h);
  k = Math.min(Math.max(k, 1), steps.length - 1);
  return { k, frac: (h - steps[k - 1]) / (steps[k] - steps[k - 1]), n: steps.length, bytes, run: w.run };
}

/** est MW for one served row (solar or wind with capacity), or null when there is no estimate. */
export function estimateRow(tech, lat, lon, cap, row, validAt, wx) {
  const at = (col) => wx.bytes[row * wx.n + col];
  if (tech === 'solar') {
    const raw = at(wx.k);
    const kt = raw === NONE ? 1 : raw / KT_SCALE;
    return estimateClearsky(lat, lon, cap, validAt) * kt;
  }
  const a = at(wx.k - 1);
  const b = at(wx.k);
  if (a === NONE || b === NONE) return null;
  const ws = ((1 - wx.frac) * a + wx.frac * b) / WS_SCALE;
  return windOutputMw(cap, ws);
}
