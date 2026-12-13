"""Global Energy Monitor, Global Integrated Power Tracker (GIPT) -> plants layer. Main plants source.

Licence: CC BY 4.0, per the release's own About sheet (September 2026 release, checked 10 Dec 2026).
Exception: rows whose "Other IDs (unit/phase)" carry a TZ ID come from TransitionZero's Solar Asset
Mapper, which is CC BY-NC 4.0. They are dropped in `extract`, because the globe is the front of a paid
product. See docs/decisions/2026-12-10-milestone-2-weather.md and 2026-12-10-gem-plants.md.

The release is an XLSX behind a form on globalenergymonitor.org, so it cannot be fetched by a job.
Flow: raw XLSX (kept untouched in project files, sha256 below) -> `extract` -> cleaned CSV committed in
`cleaned/` with a manifest -> `load` at build time. A new release is a new RELEASES entry plus a re-run
of `python -m data.sources.gem.adapter <xlsx>`.

One plant = one GEM location (GEM location ID): units at a location are summed. Only operating units
of renewable types are kept. Solar units rated in MWp are converted to AC at DC_AC_RATIO and the DC
figure is kept in capacity_dc_mwp; "unknown" ratings are treated as AC.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

from shared.py import INDIA_STATES, plant_id

SOURCE_ID = "gem-gipt"
SOURCE = {
    "source_id": SOURCE_ID,
    "name": "Global Energy Monitor, Global Integrated Power Tracker (September 2026)",
    "url": "https://globalenergymonitor.org/projects/global-integrated-power-tracker/",
    "licence": "CC BY 4.0",
    "attribution": "Global Energy Monitor, Global Integrated Power Tracker, September 2026 release (CC BY 4.0)",
    "commercial_ok": True,
}
RELEASE = "2026-09"
AS_OF = dt.date(2026, 9, 1)
RAW_NAME = "Global Integrated Power September 2026 V2.xlsx"
RAW_SHA256 = "34749042643b15cac4423ae67864ad36c391013aa2d5acc65ae7492c5e33ee27"
CLEANED = Path(__file__).parent / "cleaned" / f"gipt_{RELEASE}_renewables_operating.csv.gz"
MANIFEST = CLEANED.with_name(f"gipt_{RELEASE}_manifest.json")

TYPES = {"utility-scale solar": "solar", "wind": "wind", "hydropower": "hydro", "bioenergy": "biomass",
         "geothermal": "geothermal"}
DC_AC_RATIO = 1.25
NC_MARKER = "TZ"          # TransitionZero ids in "Other IDs (unit/phase)": CC BY-NC, dropped
MIN_ROWS = {"solar": 40_000, "wind": 10_000, "hydro": 3_000}  # floor per technology for a world release
COLS = ["Type", "Country/area", "Plant / Project name", "Capacity (MW)", "Status", "Start year", "Technology",
        "Capacity rating (solar only)", "Latitude", "Longitude", "Location accuracy",
        "Subnational unit (state, province)", "Other IDs (unit/phase)", "GEM location ID", "GEM unit/phase ID"]


def sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_xlsx(path: str | Path) -> tuple[pd.DataFrame, dict[str, str]]:
    """Raw units sheet and the country name -> ISO3 table from the release."""
    units = pd.read_excel(path, sheet_name="Power facilities")
    missing = [c for c in COLS if c not in units.columns]
    if missing:
        raise ValueError(f"GEM release lacks columns {missing}; columns are {list(units.columns)}")
    regions = pd.read_excel(path, sheet_name="Regions, area, and countries")
    iso3 = dict(zip(regions["GEM Standard Country Name/Area"], regions["ISO-alpha3 Code"], strict=False))
    return units, iso3


def extract(units: pd.DataFrame, iso3: dict[str, str]) -> tuple[pd.DataFrame, dict]:
    """Raw unit rows -> one cleaned row per operating renewable location. Returns (rows, counts)."""
    counts = {"units_in": len(units)}
    u = units[units["Type"].isin(TYPES) & units["Status"].eq("operating")].copy()
    counts["operating_renewable_units"] = len(u)
    nc = u["Other IDs (unit/phase)"].astype(str).str.contains(NC_MARKER, na=False)
    counts["dropped_noncommercial_units"] = int(nc.sum())
    u = u[~nc]
    cap = pd.to_numeric(u["Capacity (MW)"], errors="coerce")
    dc = u["Capacity rating (solar only)"].eq("MWp/dc") & u["Type"].eq("utility-scale solar")
    u["ac"] = cap.where(~dc, cap / DC_AC_RATIO)
    u["dc"] = cap.where(dc)
    u["tech"] = u["Type"].map(TYPES)
    u.loc[u["Type"].eq("hydropower") & u["Technology"].eq("pumped storage"), "tech"] = "storage"
    u["start"] = pd.to_numeric(u["Start year"], errors="coerce")
    g = u.groupby("GEM location ID", sort=True).agg(
        name=("Plant / Project name", "first"), country=("Country/area", "first"),
        state=("Subnational unit (state, province)", "first"), technology=("tech", "first"),
        capacity_ac_mw=("ac", "sum"), capacity_dc_mwp=("dc", lambda s: s.sum() if s.notna().any() else None),
        commissioned_year=("start", "min"), lat=("Latitude", "first"), lon=("Longitude", "first"),
        location_accuracy=("Location accuracy", "first"), units=("GEM unit/phase ID", "count"),
    ).reset_index().rename(columns={"GEM location ID": "source_ref"})
    g["country_code"] = g["country"].map(iso3)
    unmapped = sorted(g.loc[g["country_code"].isna(), "country"].dropna().unique())
    counts["unmapped_countries"] = unmapped
    g = g.dropna(subset=["country_code", "lat", "lon"])
    g["state_code"] = [INDIA_STATES.get(str(s).strip().lower()) if c == "IND" else None
                       for c, s in zip(g["country_code"], g["state"], strict=False)]
    g["capacity_ac_mw"] = g["capacity_ac_mw"].round(3)
    g["commissioned_year"] = g["commissioned_year"].round().astype("Int64")
    counts["plants_out"] = len(g)
    counts["by_technology"] = g["technology"].value_counts().to_dict()
    return g.drop(columns=["country", "state"]), counts


def check_counts(counts: dict) -> None:
    for tech, floor in MIN_ROWS.items():
        got = counts["by_technology"].get(tech, 0)
        if got < floor:
            raise ValueError(f"only {got} {tech} plants, expected >= {floor}; not writing the cleaned file")


def load_locations(path: str | Path = CLEANED) -> pd.DataFrame:
    """Cleaned extract -> name, state_code, technology, lon, lat, capacity_ac_mw, location_accuracy (for checks that
    need to know which plant positions are exact; load() drops location_accuracy)."""
    c = pd.read_csv(path, dtype={"source_ref": str})
    cols = ["name", "state_code", "technology", "lon", "lat", "capacity_ac_mw", "location_accuracy"]
    missing = [k for k in cols if k not in c.columns]
    if missing:
        raise ValueError(f"GEM cleaned extract lacks {missing}")
    return c[cols].copy()


def load(path: str | Path = CLEANED) -> pd.DataFrame:
    """Cleaned extract -> DataFrame with PLANT_COLUMNS (layers/plants validates it)."""
    c = pd.read_csv(path, dtype={"source_ref": str})
    df = pd.DataFrame({
        "source_id": SOURCE_ID,
        "source_ref": c["source_ref"],
        "name": c["name"].astype(str),
        "country_code": c["country_code"],
        "state_code": c["state_code"].where(c["state_code"].notna(), None),
        "technology": c["technology"],
        "status": "operating",
        "capacity_ac_mw": c["capacity_ac_mw"],
        "capacity_dc_mwp": c["capacity_dc_mwp"],
        "connection": None,
        "commissioned_year": c["commissioned_year"].astype("Int64"),
        "lat": c["lat"], "lon": c["lon"],
        "as_of": AS_OF,
    })
    df["plant_id"] = [plant_id(SOURCE_ID, r) for r in df["source_ref"]]
    return df


def main(xlsx: str):
    got = sha256(xlsx)
    if got != RAW_SHA256:
        raise SystemExit(f"{xlsx}: sha256 {got} is not the pinned {RELEASE} release {RAW_SHA256}; add a RELEASES entry first")
    units, iso3 = read_xlsx(xlsx)
    rows, counts = extract(units, iso3)
    check_counts(counts)
    CLEANED.parent.mkdir(parents=True, exist_ok=True)
    rows.to_csv(CLEANED, index=False, compression={"method": "gzip", "mtime": 0})
    MANIFEST.write_text(json.dumps({
        "source": SOURCE, "release": RELEASE, "as_of": AS_OF.isoformat(), "raw_file": RAW_NAME,
        "raw_sha256": RAW_SHA256, "raw_location": "project files (downloaded by Vivek via GEM's form, 10 Dec 2026)",
        "extracted_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "cleaned_sha256": sha256(CLEANED),
        "counts": counts, "dc_ac_ratio": DC_AC_RATIO,
    }, indent=2, default=str))
    print(json.dumps(counts, indent=2, default=str))


if __name__ == "__main__":
    main(sys.argv[1])
