"""Estimate output now (or at any hour) for every solar and wind plant.

Two methods:
  clearsky-v1  no weather: solar under clear sky, wind not estimated. Upper bound, labelled as such.
  nwp-v1       weather grid from layers/weather (ECMWF IFS open data, GFS fallback):
               solar from model GHI + 2 m temperature, wind from 100 m wind speed.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import solar, wind


@dataclass
class WeatherGrid:
    """Regular lat/lon grid for one valid time. Arrays shaped (n_lat, n_lon); lats ascending, lons in [-180, 180)."""
    lats: np.ndarray
    lons: np.ndarray
    valid_at: dt.datetime
    run: dt.datetime
    ghi: np.ndarray            # W/m2, mean over the hour ending at valid_at
    t2m_c: np.ndarray          # deg C
    ws100: np.ndarray          # m/s
    model: str = "ecmwf-ifs"

    def sample(self, field: np.ndarray, lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
        """Bilinear interpolation, wrapping in longitude."""
        dlat = self.lats[1] - self.lats[0]
        dlon = self.lons[1] - self.lons[0]
        fi = (np.asarray(lat) - self.lats[0]) / dlat
        fj = (np.mod(np.asarray(lon) - self.lons[0], 360.0)) / dlon
        i0 = np.clip(np.floor(fi).astype(int), 0, len(self.lats) - 2)
        j0 = np.floor(fj).astype(int) % len(self.lons)
        j1 = (j0 + 1) % len(self.lons)
        wi = np.clip(fi - i0, 0, 1)
        wj = fj - np.floor(fj)
        f00, f01 = field[i0, j0], field[i0, j1]
        f10, f11 = field[i0 + 1, j0], field[i0 + 1, j1]
        return (f00 * (1 - wi) * (1 - wj) + f01 * (1 - wi) * wj + f10 * wi * (1 - wj) + f11 * wi * wj)


def estimate(plants: pd.DataFrame, valid_at: dt.datetime, weather: WeatherGrid | None = None) -> pd.DataFrame:
    """Return one row per solar/wind plant: plant_id, valid_at, est_mw, est_cf, method, weather_run."""
    if valid_at.tzinfo is None:
        raise ValueError("valid_at must be timezone-aware UTC")
    p = plants[plants["technology"].isin(["solar", "wind"]) & plants["capacity_ac_mw"].gt(0)]
    lat = p["lat"].to_numpy()
    lon = p["lon"].to_numpy()
    cap = p["capacity_ac_mw"].to_numpy()
    is_solar = (p["technology"] == "solar").to_numpy()
    # for an hourly value, use sun position at the middle of the hour ending at valid_at
    ts = valid_at.timestamp() - 1800
    zen = solar.solar_zenith(lat, lon, ts)
    est = np.full(len(p), np.nan)

    if weather is None:
        ghi = solar.clearsky_ghi(zen)
        est[is_solar] = solar.pv_output_mw(cap[is_solar], ghi[is_solar], zen[is_solar], lat[is_solar])
        method, run = "clearsky-v1", None
    else:
        ghi = weather.sample(weather.ghi, lat, lon)
        t2m = weather.sample(weather.t2m_c, lat, lon)
        ws = weather.sample(weather.ws100, lat, lon)
        est[is_solar] = solar.pv_output_mw(cap[is_solar], ghi[is_solar], zen[is_solar], lat[is_solar], t2m[is_solar])
        est[~is_solar] = wind.wind_output_mw(cap[~is_solar], ws[~is_solar])
        method, run = f"{weather.model}-v1", weather.run

    out = pd.DataFrame({
        "plant_id": p["plant_id"].to_numpy(),
        "valid_at": valid_at,
        "est_mw": est,
        "est_cf": est / cap,
        "method": method,
        "weather_run": run,
    })
    return out.dropna(subset=["est_mw"]).reset_index(drop=True)


def country_totals(plants: pd.DataFrame, est: pd.DataFrame) -> pd.DataFrame:
    """Sum estimates by country and technology, for the daily check against public totals."""
    j = est.merge(plants[["plant_id", "country_code", "technology", "capacity_ac_mw"]], on="plant_id")
    return (j.groupby(["country_code", "technology"])
             .agg(est_mw=("est_mw", "sum"), capacity_mw=("capacity_ac_mw", "sum"), plants=("plant_id", "count"))
             .reset_index())
