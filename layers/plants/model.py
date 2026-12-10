"""The plants layer: one normalised table of plants from any source.

Every adapter in data/sources/* returns a DataFrame with exactly PLANT_COLUMNS.
`validate` fails loudly instead of silently dropping data.
"""
from __future__ import annotations

import pandas as pd

PLANT_COLUMNS = [
    "plant_id", "source_id", "source_ref", "name", "country_code", "state_code",
    "technology", "status", "capacity_ac_mw", "capacity_dc_mwp", "connection",
    "commissioned_year", "lat", "lon", "as_of",
]
TECHNOLOGIES = {"solar", "wind", "hydro", "storage", "geothermal", "biomass", "other"}
STATUSES = {"operating", "construction", "announced", "retired"}


class PlantValidationError(ValueError):
    pass


def validate(df: pd.DataFrame) -> pd.DataFrame:
    missing = [c for c in PLANT_COLUMNS if c not in df.columns]
    if missing:
        raise PlantValidationError(f"missing columns: {missing}")
    df = df[PLANT_COLUMNS].copy()
    problems = []
    if df["plant_id"].duplicated().any():
        problems.append(f"{int(df['plant_id'].duplicated().sum())} duplicate plant_id")
    bad_tech = set(df["technology"].unique()) - TECHNOLOGIES
    if bad_tech:
        problems.append(f"unknown technology {sorted(bad_tech)}")
    bad_status = set(df["status"].unique()) - STATUSES
    if bad_status:
        problems.append(f"unknown status {sorted(bad_status)}")
    if not df["lat"].between(-90, 90).all() or not df["lon"].between(-180, 180).all():
        problems.append("coordinates out of range")
    if (df["capacity_ac_mw"].fillna(0) < 0).any():
        problems.append("negative capacity")
    if df["as_of"].isna().any():
        problems.append("rows without as_of")
    if problems:
        raise PlantValidationError("; ".join(problems))
    return df.reset_index(drop=True)


def to_geojson(df: pd.DataFrame, extra: pd.DataFrame | None = None, decimals: int = 4) -> dict:
    """Compact GeoJSON for the globe. `extra` (indexed by plant_id) adds columns like est_mw."""
    if extra is not None:
        df = df.join(extra, on="plant_id")
    feats = []
    keep = [c for c in df.columns if c not in ("lat", "lon")]
    for row in df.itertuples(index=False):
        r = row._asdict()
        props = {k: (None if pd.isna(r[k]) else (str(r[k]) if k == "as_of" else r[k])) for k in keep}
        feats.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [round(r["lon"], decimals), round(r["lat"], decimals)]},
            "properties": props,
        })
    return {"type": "FeatureCollection", "features": feats}
