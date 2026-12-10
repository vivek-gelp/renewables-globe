"""WRI Global Power Plant Database v1.3 -> plants layer.

Bootstrap source only: CC BY 4.0, ~35k plants, frozen in 2021. GEM (data/sources/gem) replaces it
as the main source once its licence is confirmed; GPPD stays as a fallback and cross-check.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

from shared.py.ids import plant_id

SOURCE_ID = "wri-gppd"
URL = "https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv"
SOURCE = {
    "source_id": SOURCE_ID,
    "name": "WRI Global Power Plant Database v1.3",
    "url": "https://datasets.wri.org/dataset/globalpowerplantdatabase",
    "licence": "CC BY 4.0",
    "attribution": "Global Power Plant Database, World Resources Institute (CC BY 4.0)",
    "commercial_ok": True,
}
AS_OF = dt.date(2021, 6, 2)  # v1.3.0 release

TECH = {
    "Solar": "solar", "Wind": "wind", "Hydro": "hydro", "Storage": "storage",
    "Geothermal": "geothermal", "Biomass": "biomass", "Wave and Tidal": "other",
}


def load(path: str | Path, renewables_only: bool = True) -> pd.DataFrame:
    raw = pd.read_csv(path, low_memory=False)
    if renewables_only:
        raw = raw[raw["primary_fuel"].isin(TECH)]
    df = pd.DataFrame({
        "source_id": SOURCE_ID,
        "source_ref": raw["gppd_idnr"].astype(str),
        "name": raw["name"].astype(str),
        "country_code": raw["country"].astype(str),
        "state_code": None,
        "technology": raw["primary_fuel"].map(TECH).fillna("other"),
        "status": "operating",
        "capacity_ac_mw": pd.to_numeric(raw["capacity_mw"], errors="coerce"),
        "capacity_dc_mwp": None,
        "connection": None,
        "commissioned_year": pd.to_numeric(raw["commissioning_year"], errors="coerce").round().astype("Int64"),
        "lat": pd.to_numeric(raw["latitude"], errors="coerce"),
        "lon": pd.to_numeric(raw["longitude"], errors="coerce"),
        "as_of": AS_OF,
    })
    df = df.dropna(subset=["lat", "lon"])
    df["plant_id"] = [plant_id(SOURCE_ID, r) for r in df["source_ref"]]
    return df
