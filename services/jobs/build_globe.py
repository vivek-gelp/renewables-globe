"""Job: build the static data the globe serves. Safe to re-run; prints what it read.

    python -m services.jobs.build_globe [--gppd data/raw/gppd/gppd.csv] [--out apps/web/public/data]

Steps: data/sources/gppd (pinned, hash-checked) -> layers/plants (validate) -> served GeoJSON + meta.json.
No output estimate is frozen into the files: the browser computes the clear-sky estimate for the
current hour (apps/web/src/clearsky.js, checked against features/live_output by a parity test).
Milestone 2 adds hourly weather-based estimates written by a scheduled job.
Fails, and publishes nothing, if validation fails.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

from data.sources import gppd
from layers.plants import to_geojson, validate

MIN_PLANTS = 10_000  # validation floor for a world build; a broken download fails here
# Countries whose law restricts publishing plant and grid locations. Plants there are dropped from
# served files. Source and date for each entry are in docs/decisions/ (2026-12-10-setup.md).
HIDDEN_COUNTRIES = {"RUS"}


def build(gppd_path: str, out: str) -> dict:
    plants = validate(gppd.load(gppd_path))
    if len(plants) < MIN_PLANTS:
        raise RuntimeError(f"only {len(plants)} plants, expected >= {MIN_PLANTS}; not publishing")
    plants = plants[~plants["country_code"].isin(HIDDEN_COUNTRIES)].reset_index(drop=True)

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
        "by_technology": plants["technology"].value_counts().to_dict(),
        "sources": [gppd.SOURCE],
        "estimate": {"method": "clearsky-v1", "computed": "in the browser for the current hour"},
    }
    (out_dir / "plants.geojson").write_text(json.dumps(gj, separators=(",", ":"), default=str))
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gppd", default="data/raw/gppd/gppd.csv", help="fetched (pinned + hash-checked) if missing")
    ap.add_argument("--out", default="apps/web/public/data")
    a = ap.parse_args()
    gppd.fetch(a.gppd)
    meta = build(a.gppd, a.out)
    print(json.dumps({k: meta[k] for k in ("plants", "by_technology", "hidden_countries")}, indent=2))


if __name__ == "__main__":
    main()
