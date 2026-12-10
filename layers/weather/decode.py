"""Decode ECMWF IFS open-data GRIB into one IfsRun: regular grids for every forecast step.

ssrd is accumulated from the run start in J/m2, so the mean GHI (W/m2) over the interval ending at
step s is (ssrd[s] - ssrd[s-1]) / seconds between the steps. IFS open data steps are 3-hourly.
2 m temperature and 100 m wind are instantaneous at each step. Longitudes are shifted to
[-180, 180) and latitudes sorted ascending, which features/live_output expects.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class IfsRun:
    """One model run. Arrays: ghi (n_steps-1, n_lat, n_lon) for the interval ending at steps_h[1:];
    t2m_c and ws100 (n_steps, n_lat, n_lon) at steps_h."""
    run: dt.datetime
    steps_h: np.ndarray
    lats: np.ndarray
    lons: np.ndarray
    ghi: np.ndarray
    t2m_c: np.ndarray
    ws100: np.ndarray
    model: str = "ecmwf-ifs"

    def valid_times(self) -> list[dt.datetime]:
        return [self.run + dt.timedelta(hours=int(h)) for h in self.steps_h]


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


def load_ifs(grib_path: str | Path) -> IfsRun:
    """Read one IFS open-data GRIB file holding ssrd, 2t, 100u, 100v at several steps."""
    import xarray as xr  # needs cfgrib + eccodes (extra: weather)

    def open_param(short):
        return xr.open_dataset(grib_path, engine="cfgrib",
                               backend_kwargs={"filter_by_keys": {"shortName": short}, "indexpath": ""})

    ssrd, t2, u, v = (open_param(s) for s in ("ssrd", "2t", "100u", "100v"))
    run = dt.datetime.fromisoformat(str(ssrd.time.values)[:19]).replace(tzinfo=dt.UTC)
    steps_h = (ssrd.step.values / np.timedelta64(1, "h")).astype(int)
    for other in (t2, u, v):
        if not np.array_equal((other.step.values / np.timedelta64(1, "h")).astype(int), steps_h):
            raise ValueError("parameters in the GRIB file have different steps")
    if len(steps_h) < 2 or steps_h[0] != 0:
        raise ValueError(f"need steps starting at 0, got {steps_h.tolist()}")
    lats, lons = ssrd.latitude.values, ssrd.longitude.values
    ghi = hourly_from_accumulated(ssrd["ssrd"].values, steps_h)
    t2m = t2["t2m"].values - 273.15
    ws = np.hypot(u["u100"].values, v["v100"].values)
    la, lo, ghi = normalise_grid(lats, lons, ghi)
    _, _, t2m = normalise_grid(lats, lons, t2m)
    _, _, ws = normalise_grid(lats, lons, ws)
    return IfsRun(run, steps_h, la, lo, ghi.astype(np.float32), t2m.astype(np.float32), ws.astype(np.float32))


def subset(r: IfsRun, lat_min: float, lat_max: float, lon_min: float, lon_max: float) -> IfsRun:
    """Cut a lat/lon box out of a run (for small test samples)."""
    i = (r.lats >= lat_min) & (r.lats <= lat_max)
    j = (r.lons >= lon_min) & (r.lons <= lon_max)
    return IfsRun(r.run, r.steps_h, r.lats[i], r.lons[j], r.ghi[:, i][:, :, j], r.t2m_c[:, i][:, :, j],
                  r.ws100[:, i][:, :, j], r.model)


def save_npz(r: IfsRun, path: str | Path) -> None:
    np.savez_compressed(path, run=np.array(r.run.isoformat()), steps_h=r.steps_h, lats=r.lats, lons=r.lons,
                        ghi=r.ghi, t2m_c=r.t2m_c, ws100=r.ws100, model=np.array(r.model))


def load_npz(path: str | Path) -> IfsRun:
    z = np.load(path)
    return IfsRun(dt.datetime.fromisoformat(str(z["run"])), z["steps_h"], z["lats"], z["lons"], z["ghi"],
                  z["t2m_c"], z["ws100"], str(z["model"]))
