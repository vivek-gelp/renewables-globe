// Clear-sky solar estimate for the current hour, computed in the browser so the globe stays live
// without a rebuild. Port of features/live_output/solar.py (method 'clearsky-v1'); the parity test
// (tests/clearsky.test.js) checks it against numbers the Python code writes in CI.

const DEG = Math.PI / 180;

export function solarZenith(lat, lon, tsUnix) {
  const t = (tsUnix / 86400 + 2440587.5 - 2451545.0) / 36525.0;
  const l0 = (((280.46646 + t * (36000.76983 + t * 0.0003032)) % 360) + 360) % 360;
  const m = 357.52911 + t * (35999.05029 - 0.0001537 * t);
  const e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t);
  const c = Math.sin(m * DEG) * (1.914602 - t * (0.004817 + 0.000014 * t))
    + Math.sin(2 * m * DEG) * (0.019993 - 0.000101 * t) + Math.sin(3 * m * DEG) * 0.000289;
  const omega = 125.04 - 1934.136 * t;
  const appLong = l0 + c - 0.00569 - 0.00478 * Math.sin(omega * DEG);
  const eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60;
  const eps = eps0 + 0.00256 * Math.cos(omega * DEG);
  const decl = Math.asin(Math.sin(eps * DEG) * Math.sin(appLong * DEG));
  const y = Math.tan((eps / 2) * DEG) ** 2;
  const eqTime = (4 / DEG) * (y * Math.sin(2 * l0 * DEG) - 2 * e * Math.sin(m * DEG)
    + 4 * e * y * Math.sin(m * DEG) * Math.cos(2 * l0 * DEG)
    - 0.5 * y * y * Math.sin(4 * l0 * DEG) - 1.25 * e * e * Math.sin(2 * m * DEG));
  const minutesUtc = (((tsUnix % 86400) + 86400) % 86400) / 60;
  const tst = (((minutesUtc + eqTime + 4 * lon) % 1440) + 1440) % 1440;
  const ha = tst / 4 - 180;
  const cz = Math.sin(lat * DEG) * Math.sin(decl) + Math.cos(lat * DEG) * Math.cos(decl) * Math.cos(ha * DEG);
  return Math.acos(Math.min(1, Math.max(-1, cz))) / DEG;
}

export function clearskyGhi(zenithDeg) {
  const cz = Math.cos(zenithDeg * DEG);
  return cz > 0.01 ? 1098 * cz * Math.exp(-0.057 / cz) : 0;
}

export function pvOutputMw(capAc, ghi, zenithDeg, lat, airTempC = 25, dcAc = 1.3, pr = 0.8, gamma = -0.0035) {
  const tiltGain = 1 + 0.25 * Math.min(Math.abs(lat) / 45, 1) * Math.sin(Math.min(Math.max(zenithDeg, 0), 85) * DEG);
  const poa = ghi * tiltGain;
  const tCell = airTempC + (poa / 800) * 25;
  const p = capAc * dcAc * (poa / 1000) * pr * (1 + gamma * (tCell - 25));
  return Math.min(Math.max(p, 0), capAc);
}

/** Estimate for the hour ending at `validAt` (Date), using the sun at the middle of that hour. */
export function estimateClearsky(lat, lon, capAc, validAt) {
  const ts = validAt.getTime() / 1000 - 1800;
  const z = solarZenith(lat, lon, ts);
  return pvOutputMw(capAc, clearskyGhi(z), z, lat);
}

export function currentHour(now = new Date()) {
  const d = new Date(now);
  d.setUTCMinutes(0, 0, 0);
  d.setUTCHours(d.getUTCHours() + 1); // hour ending at the next full hour
  return d;
}
