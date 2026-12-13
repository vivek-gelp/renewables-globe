"""The 1 km screening cells for site selection, as built by services/jobs/site_cells in Actions.

One row per ~1 km cell (1/120 degree, aligned to Copernicus DEM tiles) inside the state: slope, relative
elevation (low-lying ground proxy), ESA WorldCover shares, distance to 220 kV+ substations and to the
nearest CTUIL-linked substation with its solar-hour margin. Loading validates counts, required columns
and ranges and stops on failure, so a broken rebuild never reaches the site.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent / "cleaned"
STEP = 1 / 120
LAND = ["lc_tree", "lc_shrub_grass", "lc_crop", "lc_built", "lc_bare", "lc_water", "lc_wetland"]
NUM = ["lon", "lat", "elev_m", "slope_mean_deg", "slope_p90_deg", "rel_elev_5km_m", *LAND, "dist_sub220_km",
       "ctuil_solar_margin_mw", "dist_ctuil_km"]
# Vivek's order (10 Dec 2026): Tamil Nadu, Andhra Pradesh, Gujarat, Rajasthan. bbox = the job's grid origin.
STATES = {
    "tn": {"name": "Tamil Nadu", "iso": "IN-TN", "bbox": (76.2, 8.0, 80.4, 13.6), "min_cells": 120_000},
    "ap": {"name": "Andhra Pradesh", "iso": "IN-AP", "bbox": (76.6, 12.5, 84.9, 20.0), "min_cells": 170_000},
}


def has_cells(state: str) -> bool:
    return (HERE / f"cells_{state}.csv.gz").exists()


class CellsInvalid(ValueError):
    pass


def load(state: str = "tn", path: str | Path | None = None) -> pd.DataFrame:
    meta = STATES[state]
    df = pd.read_csv(path or HERE / f"cells_{state}.csv.gz")
    missing = [c for c in [*NUM, "nearest_ctuil"] if c not in df.columns]
    if missing:
        raise CellsInvalid(f"missing columns {missing}")
    if len(df) < meta["min_cells"]:
        raise CellsInvalid(f"{len(df)} cells, expected at least {meta['min_cells']}")
    x0, y0, x1, y1 = meta["bbox"]
    checks = {
        "lon in bbox": df["lon"].between(x0, x1).all(),
        "lat in bbox": df["lat"].between(y0, y1).all(),
        "slope 0-90": df["slope_mean_deg"].dropna().between(0, 90).all(),
        "land shares 0-1": df[LAND].stack().between(0, 1).all(),
        "land shares sum ~1": (df[LAND].sum(axis=1).dropna().between(0.98, 1.01)).all(),  # 3-decimal rounding
        "distances >= 0": (df[["dist_sub220_km", "dist_ctuil_km"]].dropna() >= 0).all().all(),
        "few missing DEM": df["elev_m"].isna().mean() < 0.01,
    }
    bad = [k for k, ok in checks.items() if not ok]
    if bad:
        raise CellsInvalid(f"range checks failed: {bad}")
    return df


def provenance(state: str = "tn") -> dict:
    return {"report": json.loads((HERE / f"cells_{state}_report.json").read_text()),
            "sources": json.loads((HERE / f"cells_{state}_sources.json").read_text())}
