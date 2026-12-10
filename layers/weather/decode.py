"""Decode ECMWF/GFS GRIB into hourly WeatherGrid objects (the one weather feed for every product).

ssrd is accumulated from the run start in J/m2, so mean GHI (W/m2) over the interval ending at
step s is (ssrd[s] - ssrd[s-1]) / (seconds between the steps); IFS open data steps are 3-hourly. Longitudes are shifted to [-180, 180) and latitudes sorted
ascending, which is what features/live_output.WeatherGrid expects.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np


def hourly_from_accumulated(acc: np.ndarray, steps_h: np.ndarray | None = None) -> np.ndarray:
    """acc shaped (steps, ...) in J/m2 since run start -> mean W/m2 over each interval ending at step 1..n.

    steps_h gives the step hours (IFS open data is 3-hourly); default assumes hourly steps.
    """
    dt_s = np.ones(acc.shape[0] - 1) * 3600.0 if steps_h is None else np.diff(np.asarray(steps_h, float)) * 3600.0
    rate = np.diff(acc, axis=0) / dt_s.reshape((-1,) + (1,) * (acc.ndim - 1))
    return np.clip(rate, 0, None)


def normalise_grid(lats: np.ndarray, lons: np.ndarray, field: np.ndarray):
    """Sort lats ascending and lons into [-180, 180). field shaped (..., n_lat, n_lon)."""
    lons = np.where(lons >= 180, lons - 360, lons)
    lon_order = np.argsort(lons)
    lat_order = np.argsort(lats)
    field = field[..., lat_order, :][..., :, lon_order]
    return lats[lat_order], lons[lon_order], field


def load_ifs(grib_path: str | Path):
    """Yield WeatherGrid per hourly step from one IFS open-data GRIB file."""
    import xarray as xr  # needs cfgrib + eccodes

    from features.live_output import WeatherGrid

    def open_param(short):
        return xr.open_dataset(grib_path, engine="cfgrib",
                               backend_kwargs={"filter_by_keys": {"shortName": short}, "indexpath": ""})

    ssrd = open_param("ssrd")
    t2 = open_param("2t")
    u = open_param("100u")
    v = open_param("100v")
    run = dt.datetime.fromisoformat(str(ssrd.time.values)[:19]).replace(tzinfo=dt.UTC)
    lats = ssrd.latitude.values
    lons = ssrd.longitude.values
    steps_h = (ssrd.step.values / np.timedelta64(1, "h")).astype(int)
    ghi_h = hourly_from_accumulated(ssrd["ssrd"].values, steps_h)
    for k in range(1, len(steps_h)):
        _, _, ghi = normalise_grid(lats, lons, ghi_h[k - 1])
        _, _, t2m = normalise_grid(lats, lons, t2["t2m"].values[k] - 273.15)
        ws = np.hypot(u["u100"].values[k], v["v100"].values[k])
        la, lo, ws = normalise_grid(lats, lons, ws)
        yield WeatherGrid(la, lo, run + dt.timedelta(hours=int(steps_h[k])), run, ghi, t2m, ws, model="ecmwf-ifs")
