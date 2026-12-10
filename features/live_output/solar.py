"""Vectorised solar geometry, clear-sky irradiance and PV output for ~100k plants at once.

Deliberately simple and explainable (v1 method 'clearsky-v1' / 'nwp-v1'):
  sun position: NOAA solar calculator equations (accurate to ~0.1 deg, enough for hourly output)
  clear-sky GHI: Haurwitz model, GHI = 1098 * cos(z) * exp(-0.057 / cos(z))
  PV output: P = P_dc * (POA_proxy / 1000) * PR * temp_factor, clipped at AC capacity
             POA_proxy = GHI * tilt_gain(lat) for fixed-tilt (most Indian utility plants are fixed or 1-axis)
Per-plant detailed modelling (real tilt, azimuth, trackers) belongs to the plant operations product,
in its own repo; no code is shared between product repos.
"""
from __future__ import annotations

import numpy as np

DEG = np.pi / 180.0


def _julian_century(ts_unix: np.ndarray) -> np.ndarray:
    jd = ts_unix / 86400.0 + 2440587.5
    return (jd - 2451545.0) / 36525.0


def solar_zenith(lat: np.ndarray, lon: np.ndarray, ts_unix: np.ndarray | float) -> np.ndarray:
    """Solar zenith angle in degrees. lat/lon arrays (deg), ts_unix seconds UTC (scalar or broadcastable)."""
    lat = np.asarray(lat, dtype=float)
    lon = np.asarray(lon, dtype=float)
    t = _julian_century(np.asarray(ts_unix, dtype=float))
    l0 = np.mod(280.46646 + t * (36000.76983 + t * 0.0003032), 360.0)
    m = 357.52911 + t * (35999.05029 - 0.0001537 * t)
    e = 0.016708634 - t * (0.000042037 + 0.0000001267 * t)
    c = (np.sin(m * DEG) * (1.914602 - t * (0.004817 + 0.000014 * t))
         + np.sin(2 * m * DEG) * (0.019993 - 0.000101 * t) + np.sin(3 * m * DEG) * 0.000289)
    true_long = l0 + c
    omega = 125.04 - 1934.136 * t
    app_long = true_long - 0.00569 - 0.00478 * np.sin(omega * DEG)
    eps0 = 23 + (26 + (21.448 - t * (46.815 + t * (0.00059 - t * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * np.cos(omega * DEG)
    decl = np.arcsin(np.sin(eps * DEG) * np.sin(app_long * DEG))
    y = np.tan(eps / 2 * DEG) ** 2
    eq_time = 4 / DEG * (y * np.sin(2 * l0 * DEG) - 2 * e * np.sin(m * DEG)
                         + 4 * e * y * np.sin(m * DEG) * np.cos(2 * l0 * DEG)
                         - 0.5 * y * y * np.sin(4 * l0 * DEG) - 1.25 * e * e * np.sin(2 * m * DEG))
    minutes_utc = np.mod(np.asarray(ts_unix, dtype=float), 86400.0) / 60.0
    true_solar_time = np.mod(minutes_utc + eq_time + 4 * lon, 1440.0)
    hour_angle = true_solar_time / 4 - 180.0
    cos_z = (np.sin(lat * DEG) * np.sin(decl) + np.cos(lat * DEG) * np.cos(decl) * np.cos(hour_angle * DEG))
    return np.degrees(np.arccos(np.clip(cos_z, -1.0, 1.0)))


def clearsky_ghi(zenith_deg: np.ndarray) -> np.ndarray:
    cz = np.cos(np.asarray(zenith_deg) * DEG)
    out = np.zeros_like(cz)
    up = cz > 0.01
    out[up] = 1098.0 * cz[up] * np.exp(-0.057 / cz[up])
    return out


def tilt_gain(lat: np.ndarray, zenith_deg: np.ndarray) -> np.ndarray:
    """Rough plane-of-array gain for a latitude-tilted fixed array, from 1.0 (sun overhead) up to ~1.25.

    Grows as the sun drops, capped, and 1.0 near the equator. An explainable proxy, not a transposition model.
    """
    lat_factor = np.clip(np.abs(lat) / 45.0, 0, 1)
    z = np.clip(np.asarray(zenith_deg), 0, 85)
    return 1.0 + 0.25 * lat_factor * np.sin(z * DEG)


def pv_output_mw(capacity_ac_mw: np.ndarray, ghi: np.ndarray, zenith_deg: np.ndarray, lat: np.ndarray,
                 air_temp_c: np.ndarray | float = 25.0, dc_ac_ratio: float = 1.3,
                 performance_ratio: float = 0.80, gamma_per_c: float = -0.0035) -> np.ndarray:
    cap_ac = np.asarray(capacity_ac_mw, dtype=float)
    cap_dc = cap_ac * dc_ac_ratio
    poa = np.asarray(ghi, dtype=float) * tilt_gain(lat, zenith_deg)
    t_cell = np.asarray(air_temp_c, dtype=float) + poa / 800.0 * 25.0   # NOCT-style rise
    temp_factor = 1.0 + gamma_per_c * (t_cell - 25.0)
    p = cap_dc * poa / 1000.0 * performance_ratio * temp_factor
    return np.clip(p, 0.0, cap_ac)
