"""Job: build the static data the globe serves. Safe to re-run; prints what it read.

    python -m services.jobs.build_globe [--plants gem|gppd] [--gppd data/raw/gppd/gppd.csv]
                                        [--out apps/web/public/data] [--weather auto|off|<ifs.grib2|run.npz>]

Steps: plants source (GEM GIPT cleaned extract, committed; or WRI GPPD, pinned and hash-checked)
-> layers/plants (validate) -> served GeoJSON + meta.json,
then (unless --weather off) the latest ECMWF IFS run -> layers/weather -> features/live_output
weather factors -> weather.bin + meta.weather.
No MW value is frozen into the files: the browser computes the current hour from clear-sky
(apps/web/src/clearsky.js) times the weather factors (apps/web/src/weather.js), both checked against
features/live_output by parity tests. If the weather step fails the site still builds, with
clear-sky only and meta.weather_error saying why.
Fails, and publishes nothing, if plant validation fails.
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd

from data.sources import ecmwf_open, gem, gppd
from features.live_output import ENABLED as LIVE_ENABLED
from features.live_output import KT_SCALE, WS_SCALE, served_rows, weather_factors
from layers.plants import PLANT_COLUMNS, to_geojson, validate
from layers.weather import load_ifs, load_npz
from services.jobs.india_boundary import inside_india

MIN_PLANTS = 10_000  # validation floor for a world build; a broken download fails here
# Countries whose law restricts publishing plant and grid locations. Plants there are dropped from
# served files. Source and date for each entry are in docs/decisions/2026-12-10-pre-merge-review.md.
HIDDEN_COUNTRIES = {"RUS"}


WEATHER_FILE = "weather.bin"
API_FILE = "plants_v1.json.gz"  # read by apps/web/api (plants/v1, docs/contracts/plants-v1.md)



def load_weather(spec: str, raw_dir: str = "data/raw/ecmwf"):
    """IfsRun from 'auto' (fetch the latest run), a .npz sample or a GRIB file."""
    if spec == "auto":
        return load_ifs(ecmwf_open.fetch_latest(raw_dir))
    return load_npz(spec) if spec.endswith(".npz") else load_ifs(spec)


def write_weather(slim, run, out_dir: Path) -> dict:
    f = weather_factors(slim, run)
    if f.shape[0] != len(served_rows(slim)):
        raise RuntimeError("weather rows do not match served solar and wind plants")
    (out_dir / WEATHER_FILE).write_bytes(np.ascontiguousarray(f, dtype=np.uint8).tobytes())
    return {
        "file": WEATHER_FILE, "method": f"{run.model}-v1", "model": run.model,
        "run": run.run.isoformat(), "steps_h": [int(h) for h in run.steps_h], "rows": int(f.shape[0]),
        "kt_scale": KT_SCALE, "ws_scale": WS_SCALE, "none": 255,
    }


def _json_value(v):
    """pandas/numpy scalar -> JSON value; missing -> None (the contract says null, never NaN or 0)."""
    if v is None or v is pd.NA or (isinstance(v, float) and np.isnan(v)):
        return None
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return float(v)
    if isinstance(v, dt.date):
        return v.isoformat()
    return v


def write_plants_v1(plants, api_dir: Path, built_at: str) -> dict:
    """The plants/v1 records the API serves: every PLANT_COLUMN, same plants as the globe, sorted by plant_id.
    Columnar (columns + rows) to keep the bundled file small; the API turns rows into records."""
    df = plants[PLANT_COLUMNS].sort_values("plant_id").reset_index(drop=True)
    rows = [[_json_value(v) for v in rec] for rec in df.itertuples(index=False, name=None)]
    as_of = max((r[PLANT_COLUMNS.index("as_of")] for r in rows if r[PLANT_COLUMNS.index("as_of")]), default=None)
    doc = {"contract": "plants/v1", "built_at": built_at, "as_of": as_of, "count": len(rows),
           "columns": PLANT_COLUMNS, "rows": rows}
    api_dir.mkdir(parents=True, exist_ok=True)
    (api_dir / API_FILE).write_bytes(gzip.compress(json.dumps(doc, separators=(",", ":")).encode(), mtime=0))
    return {"file": API_FILE, "count": len(rows), "as_of": as_of}


def load_plants(source: str, path: str | None):
    if source == "gem":
        return gem.load(path or gem.CLEANED), gem.SOURCE
    if source == "gppd":
        return gppd.load(path), gppd.SOURCE
    raise ValueError(f"unknown plants source {source!r}")


def build(plants_path: str | None, out: str, weather: str = "off", source: str = "gppd",
          api_out: str | None = None) -> dict:
    raw, plants_source = load_plants(source, plants_path)
    plants = validate(raw)
    if len(plants) < MIN_PLANTS:
        raise RuntimeError(f"only {len(plants)} plants, expected >= {MIN_PLANTS}; not publishing")
    plants = plants[~plants["country_code"].isin(HIDDEN_COUNTRIES)].reset_index(drop=True)
    foreign_in_india = (plants["country_code"] != "IND") & inside_india(plants["lat"], plants["lon"])
    hidden_in_india = plants.loc[foreign_in_india, "country_code"].value_counts().to_dict()
    plants = plants[~foreign_in_india].reset_index(drop=True)

    # served file stays small: only what the map and popup show
    slim = plants[["plant_id", "name", "country_code", "technology", "capacity_ac_mw",
                   "source_id", "as_of", "lat", "lon"]].copy()
    slim["capacity_ac_mw"] = slim["capacity_ac_mw"].round(1)
    gj = to_geojson(slim, decimals=3)

    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = {
        "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "plants": len(plants),
        "hidden_countries": sorted(HIDDEN_COUNTRIES),
        "hidden_inside_india": {"count": int(foreign_in_india.sum()), "by_source_country": hidden_in_india,
                                "reason": "inside India's boundary but coded to another country by the source"},
        "by_technology": plants["technology"].value_counts().to_dict(),
        "sources": [plants_source],
        "estimate": {"method": "clearsky-v1", "computed": "in the browser for the current hour"},
    }
    if weather != "off" and LIVE_ENABLED:
        try:
            run = load_weather(weather)
            meta["weather"] = write_weather(slim, run, out_dir)
            meta["sources"].append(ecmwf_open.SOURCE)
            meta["estimate"] = {"method": meta["weather"]["method"],
                                "computed": "in the browser: clear-sky for the current hour times the forecast factors"}
        except Exception as e:  # noqa: BLE001 - the site still builds with clear-sky; the error is shown in meta
            meta["weather_error"] = f"{type(e).__name__}: {e}"[:300]
            (out_dir / WEATHER_FILE).unlink(missing_ok=True)
    if api_out:
        meta["api"] = write_plants_v1(plants, Path(api_out), meta["built_at"])
    (out_dir / "plants.geojson").write_text(json.dumps(gj, separators=(",", ":"), default=str))
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plants", default="gem", choices=["gem", "gppd"], help="gem: committed GIPT extract; gppd: WRI 2021")
    ap.add_argument("--gppd", default="data/raw/gppd/gppd.csv", help="fetched (pinned + hash-checked) if missing")
    ap.add_argument("--out", default="apps/web/public/data")
    ap.add_argument("--weather", default="off", help="auto (fetch latest ECMWF run), off, or a .grib2/.npz path")
    ap.add_argument("--api-out", default=None, help="also write plants/v1 records for the API (apps/web/api-data)")
    a = ap.parse_args()
    if a.plants == "gppd":
        gppd.fetch(a.gppd)
    meta = build(a.gppd if a.plants == "gppd" else None, a.out, a.weather, source=a.plants, api_out=a.api_out)
    keys = ("plants", "by_technology", "hidden_countries", "estimate", "weather_error", "api")
    print(json.dumps({k: meta[k] for k in keys if k in meta}, indent=2, default=str))
    if "weather" in meta:
        print(f"weather: run {meta['weather']['run']}, {meta['weather']['rows']} rows x {len(meta['weather']['steps_h'])} steps")


if __name__ == "__main__":
    main()
