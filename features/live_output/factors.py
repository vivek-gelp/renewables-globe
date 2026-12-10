"""Weather factors the browser applies to its own clear-sky estimate (method 'ecmwf-ifs-v1').

IFS open data is 3-hourly, but the globe shows the current hour. So the job does not freeze MW
values. For each served solar and wind plant it writes one byte per forecast step:

  solar, column k >= 1: clearness kt = model mean GHI / clear-sky mean GHI over the interval ending
                        at step k, stored as round(kt * KT_SCALE), capped at KT_MAX. Column 0 is NONE.
                        Where the clear-sky mean is below MIN_CLEARSKY_W (night, dawn), NONE.
  wind, every column:   100 m wind speed at step k, stored as round(ws * WS_SCALE), capped at 250.

NONE (255) means "no factor": the browser then uses kt = 1 (solar) or shows no wind estimate.
The browser takes the clear-sky MW for the current hour times kt for the interval that holds it,
and puts the wind speed interpolated in time through wind.normalised_power. estimate_from_factors()
below is the Python reference for that browser code.
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

from . import solar, wind

KT_SCALE = 200.0
KT_MAX = 1.25
WS_SCALE = 10.0
NONE = 255
MIN_CLEARSKY_W = 20.0
SUBSTEPS = 6  # clear-sky samples per interval for its mean
MAX_RUN_AGE_H = 30  # older runs count as stale: no weather estimate, the app falls back to clear-sky


def served_rows(plants: pd.DataFrame) -> pd.DataFrame:
    """Solar and wind plants with capacity, in served order. The browser numbers them the same way."""
    return plants[plants["technology"].isin(["solar", "wind"]) & plants["capacity_ac_mw"].gt(0)]


def _sample(run, field: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    """Bilinear interpolation on a regular ascending grid, wrapping in longitude."""
    dlat = run.lats[1] - run.lats[0]
    dlon = run.lons[1] - run.lons[0]
    fi = (lat - run.lats[0]) / dlat
    fj = np.mod(lon - run.lons[0], 360.0) / dlon
    i0 = np.clip(np.floor(fi).astype(int), 0, len(run.lats) - 2)
    j0 = np.floor(fj).astype(int) % len(run.lons)
    j1 = (j0 + 1) % len(run.lons)
    wi = np.clip(fi - i0, 0, 1)
    wj = fj - np.floor(fj)
    return (field[..., i0, j0] * (1 - wi) * (1 - wj) + field[..., i0, j1] * (1 - wi) * wj
            + field[..., i0 + 1, j0] * wi * (1 - wj) + field[..., i0 + 1, j1] * wi * wj)


def weather_factors(plants: pd.DataFrame, run) -> np.ndarray:
    """uint8 array (n_rows, n_steps) for served_rows(plants), from an IfsRun (layers/weather)."""
    rows = served_rows(plants)
    lat = rows["lat"].to_numpy(float)
    lon = rows["lon"].to_numpy(float)
    is_solar = (rows["technology"] == "solar").to_numpy()
    n_steps = len(run.steps_h)
    out = np.full((len(rows), n_steps), NONE, dtype=np.uint8)

    ws = _sample(run, run.ws100, lat, lon)  # (n_steps, n_rows)
    out[~is_solar, :] = np.clip(np.round(ws[:, ~is_solar].T * WS_SCALE), 0, 250).astype(np.uint8)

    ghi = _sample(run, run.ghi, lat[is_solar], lon[is_solar])  # (n_steps - 1, n_solar)
    t0 = run.run.timestamp()
    for k in range(1, n_steps):
        a, b = t0 + run.steps_h[k - 1] * 3600.0, t0 + run.steps_h[k] * 3600.0
        ts = a + (np.arange(SUBSTEPS) + 0.5) * (b - a) / SUBSTEPS
        cs = np.mean([solar.clearsky_ghi(solar.solar_zenith(lat[is_solar], lon[is_solar], t)) for t in ts], axis=0)
        kt = np.where(cs >= MIN_CLEARSKY_W, ghi[k - 1] / np.maximum(cs, 1e-6), np.nan)
        col = np.where(np.isnan(kt), NONE, np.clip(np.round(np.minimum(kt, KT_MAX) * KT_SCALE), 0, 250))
        out[np.flatnonzero(is_solar), k] = col.astype(np.uint8)
    return out


def estimate_from_factors(plants: pd.DataFrame, valid_at: dt.datetime, run_at: dt.datetime,
                          steps_h: np.ndarray, factors: np.ndarray) -> pd.DataFrame:
    """Python reference for the browser: est_mw per served row for the hour ending at valid_at."""
    if valid_at.tzinfo is None:
        raise ValueError("valid_at must be timezone-aware UTC")
    rows = served_rows(plants)
    lat = rows["lat"].to_numpy(float)
    lon = rows["lon"].to_numpy(float)
    cap = rows["capacity_ac_mw"].to_numpy(float)
    is_solar = (rows["technology"] == "solar").to_numpy()
    h = (valid_at - run_at).total_seconds() / 3600.0
    steps = np.asarray(steps_h, float)
    est = np.full(len(rows), np.nan)
    if not (steps[0] <= h <= steps[-1]) or h > MAX_RUN_AGE_H:
        return pd.DataFrame({"plant_id": rows["plant_id"].to_numpy(), "est_mw": est})

    zen = solar.solar_zenith(lat, lon, valid_at.timestamp() - 1800)
    cs_mw = solar.pv_output_mw(cap, solar.clearsky_ghi(zen), zen, lat)
    k = int(np.clip(np.searchsorted(steps, h, side="left"), 1, len(steps) - 1))  # interval (steps[k-1], steps[k]]
    kt_raw = factors[:, k].astype(float)
    kt = np.where(kt_raw == NONE, 1.0, kt_raw / KT_SCALE)
    est[is_solar] = (cs_mw * kt)[is_solar]

    w = (h - steps[k - 1]) / (steps[k] - steps[k - 1])
    ws_a, ws_b = factors[:, k - 1].astype(float), factors[:, k].astype(float)
    ws = ((1 - w) * ws_a + w * ws_b) / WS_SCALE
    ok = ~is_solar & (ws_a != NONE) & (ws_b != NONE)
    est[ok] = wind.wind_output_mw(cap[ok], ws[ok])
    return pd.DataFrame({"plant_id": rows["plant_id"].to_numpy(), "est_mw": est})
