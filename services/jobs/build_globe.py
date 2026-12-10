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
import json
from pathlib import Path

import numpy as np

from data.sources import ecmwf_open, gem, gppd
from features.live_output import ENABLED as LIVE_ENABLED
from features.live_output import KT_SCALE, WS_SCALE, served_rows, weather_factors
from layers.plants import to_geojson, validate
from layers.weather import load_ifs, load_npz

MIN_PLANTS = 10_000  # validation floor for a world build; a broken download fails here
# Countries whose law restricts publishing plant and grid locations. Plants there are dropped from
# served files. Source and date for each entry are in docs/decisions/ (2026-12-10-setup.md).
HIDDEN_COUNTRIES = {"RUS"}


WEATHER_FILE = "weather.bin"

# The India point-of-view outline the map draws (apps/web/src/data/README.md). A plant inside it that the
# source codes to another country (GEM puts some PoK and Aksai Chin plants in PAK/CHN) is not served: it would
# show a plant labelled Pakistan or China inside India. Hidden, not relabelled, so the source is not misstated.
INDIA_BOUNDARY = Path(__file__).parents[2] / "apps/web/src/data/countries_ne_ind.json"


def _india_rings() -> list[np.ndarray]:
    doc = json.loads(INDIA_BOUNDARY.read_text())
    geom = next(f["geometry"] for f in doc["features"] if f["properties"].get("iso3") == "IND")
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return [np.asarray(ring, dtype=float) for poly in polys for ring in poly]


def inside_india(lat, lon) -> np.ndarray:
    """True where (lat, lon) is inside the India point-of-view outline (even-odd rule over all rings)."""
    y, x = np.asarray(lat, dtype=float), np.asarray(lon, dtype=float)
    inside = np.zeros(x.shape, dtype=bool)
    for ring in _india_rings():
        x1, y1 = ring[:-1, 0], ring[:-1, 1]
        x2, y2 = ring[1:, 0], ring[1:, 1]
        for a, b, c, d in zip(x1, y1, x2, y2, strict=True):
            if b == d:
                continue
            crosses = (b > y) != (d > y)
            xc = a + (y - b) * (c - a) / (d - b)
            inside ^= crosses & (x < xc)
    return inside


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


def load_plants(source: str, path: str | None):
    if source == "gem":
        return gem.load(path or gem.CLEANED), gem.SOURCE
    if source == "gppd":
        return gppd.load(path), gppd.SOURCE
    raise ValueError(f"unknown plants source {source!r}")


def build(plants_path: str | None, out: str, weather: str = "off", source: str = "gppd") -> dict:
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
    (out_dir / "plants.geojson").write_text(json.dumps(gj, separators=(",", ":"), default=str))
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plants", default="gem", choices=["gem", "gppd"], help="gem: committed GIPT extract; gppd: WRI 2021")
    ap.add_argument("--gppd", default="data/raw/gppd/gppd.csv", help="fetched (pinned + hash-checked) if missing")
    ap.add_argument("--out", default="apps/web/public/data")
    ap.add_argument("--weather", default="off", help="auto (fetch latest ECMWF run), off, or a .grib2/.npz path")
    a = ap.parse_args()
    if a.plants == "gppd":
        gppd.fetch(a.gppd)
    meta = build(a.gppd if a.plants == "gppd" else None, a.out, a.weather, source=a.plants)
    keys = ("plants", "by_technology", "hidden_countries", "estimate", "weather_error")
    print(json.dumps({k: meta[k] for k in keys if k in meta}, indent=2, default=str))
    if "weather" in meta:
        print(f"weather: run {meta['weather']['run']}, {meta['weather']['rows']} rows x {len(meta['weather']['steps_h'])} steps")


if __name__ == "__main__":
    main()
