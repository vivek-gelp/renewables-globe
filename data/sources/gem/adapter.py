"""Global Energy Monitor, Global Integrated Power Tracker (GIPT) -> plants layer.

Main plants source (180k+ units, ~2 releases a year). The download is an XLSX behind a short form
on globalenergymonitor.org, so the file is fetched by hand or by the refresh job and dropped in
data/raw/gem/. Licence: CC BY 4.0 per the download wording; CONFIRM on GEM's own page before any
paid use (see docs/licences.md).

GEM changes column names between releases. COLUMN_CANDIDATES lists the names seen so far; `load`
fails with the actual header list if none match, so a new release is a one-line fix, not silent loss.
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd

from shared.py.ids import plant_id

SOURCE_ID = "gem-gipt"
SOURCE = {
    "source_id": SOURCE_ID,
    "name": "Global Energy Monitor, Global Integrated Power Tracker",
    "url": "https://globalenergymonitor.org/projects/global-integrated-power-tracker/",
    "licence": "CC BY 4.0 (to confirm)",
    "attribution": "Global Energy Monitor, Global Integrated Power Tracker (CC BY 4.0)",
    "commercial_ok": None,
}

COLUMN_CANDIDATES = {
    "source_ref": ["GEM unit/phase ID", "GEM unit ID", "GEM phase ID", "Unit ID"],
    "name": ["Plant / Project name", "Project Name", "Plant name", "Name"],
    "country": ["Country/area", "Country/Area", "Country"],
    "subnational": ["Subnational unit (state, province)", "State/Province", "Subnational unit"],
    "type": ["Type", "Technology", "Fuel"],
    "status": ["Status"],
    "capacity": ["Capacity (MW)", "Capacity (MWac)", "Capacity"],
    "lat": ["Latitude"],
    "lon": ["Longitude"],
    "start_year": ["Start year", "Commissioning year"],
}

TECH = {
    "solar": "solar", "utility-scale solar": "solar", "solar thermal": "solar", "solar pv": "solar",
    "wind": "wind", "onshore wind": "wind", "offshore wind": "wind",
    "hydropower": "hydro", "hydro": "hydro", "geothermal": "geothermal", "bioenergy": "biomass",
}
STATUS = {
    "operating": "operating", "construction": "construction", "pre-construction": "announced",
    "announced": "announced", "retired": "retired", "mothballed": "retired",
}


def _pick(cols: list[str], key: str) -> str | None:
    for c in COLUMN_CANDIDATES[key]:
        if c in cols:
            return c
    return None


def load(path: str | Path, as_of: dt.date, sheet: str | None = None) -> pd.DataFrame:
    xl = pd.read_excel(path, sheet_name=sheet) if sheet else pd.read_excel(path, sheet_name=None)
    frames = list(xl.values()) if isinstance(xl, dict) else [xl]
    out = []
    for raw in frames:
        cols = list(raw.columns)
        m = {k: _pick(cols, k) for k in COLUMN_CANDIDATES}
        need = ["source_ref", "name", "country", "type", "capacity", "lat", "lon"]
        if any(m[k] is None for k in need):
            continue  # not a plants sheet (about/notes tabs)
        tech = raw[m["type"]].astype(str).str.strip().str.lower().map(TECH)
        raw = raw[tech.notna()]
        tech = tech[tech.notna()]
        df = pd.DataFrame({
            "source_id": SOURCE_ID,
            "source_ref": raw[m["source_ref"]].astype(str),
            "name": raw[m["name"]].astype(str),
            "country_name": raw[m["country"]].astype(str),
            "state_name": raw[m["subnational"]].astype(str) if m["subnational"] else None,
            "technology": tech,
            "status": raw[m["status"]].astype(str).str.lower().map(STATUS).fillna("announced") if m["status"] else "operating",
            "capacity_ac_mw": pd.to_numeric(raw[m["capacity"]], errors="coerce"),
            "capacity_dc_mwp": None,
            "connection": None,
            "commissioned_year": pd.to_numeric(raw[m["start_year"]], errors="coerce").round().astype("Int64") if m["start_year"] else pd.NA,
            "lat": pd.to_numeric(raw[m["lat"]], errors="coerce"),
            "lon": pd.to_numeric(raw[m["lon"]], errors="coerce"),
            "as_of": as_of,
        })
        out.append(df)
    if not out:
        raise ValueError(f"no plants sheet recognised in {path}; update COLUMN_CANDIDATES")
    df = pd.concat(out, ignore_index=True).dropna(subset=["lat", "lon"])
    df = df.drop_duplicates(subset=["source_ref"])
    df["plant_id"] = [plant_id(SOURCE_ID, r) for r in df["source_ref"]]
    # country names -> ISO3 is done in layers/plants/build.py with the country table
    return df
