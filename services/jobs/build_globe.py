"""Job: build the data the globe serves. Safe to re-run; records what it read and when.

    python -m services.jobs.build_globe --gppd data/raw/gppd/gppd.csv [--gem data/raw/gem/GIPT.xlsx --gem-as-of 2026-09-01]
                                        [--ifs data/raw/ecmwf/<run>/ifs.grib2] [--out apps/web/public/data]

Steps: sources -> layers/plants (validate) -> features/live_output (estimate for the current hour)
-> served files (GeoJSON + meta.json). Fails, and publishes nothing, if validation fails.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import pandas as pd

from data.sources.gppd import adapter as gppd
from features import live_output
from layers.plants import model as plants_model

MIN_PLANTS = 10_000  # validation floor for a world build; a broken download fails here
# Countries whose law restricts publishing plant/grid locations (Russia banned it in Dec 2026).
# Plants there are dropped from served files; add a country here, never edit the data.
HIDDEN_COUNTRIES = {"RUS"}


def build(gppd_path: str, out: str, gem_path: str | None = None, gem_as_of: str | None = None,
          ifs_path: str | None = None, at: dt.datetime | None = None) -> dict:
    frames, sources = [gppd.load(gppd_path)], [gppd.SOURCE]
    if gem_path:
        from data.sources.gem import adapter as gem
        frames.append(gem.load(gem_path, dt.date.fromisoformat(gem_as_of)))
        sources.append(gem.SOURCE)
    plants = plants_model.validate(pd.concat(frames, ignore_index=True))
    if len(plants) < MIN_PLANTS:
        raise RuntimeError(f"only {len(plants)} plants, expected >= {MIN_PLANTS}; not publishing")

    plants = plants[~plants["country_code"].isin(HIDDEN_COUNTRIES)].reset_index(drop=True)
    at = at or dt.datetime.now(dt.UTC).replace(minute=0, second=0, microsecond=0)
    weather = None
    if ifs_path:
        from layers.weather.decode import load_ifs
        grids = list(load_ifs(ifs_path))
        weather = min(grids, key=lambda g: abs((g.valid_at - at).total_seconds()))
        at = weather.valid_at
        from data.sources.ecmwf_open.adapter import SOURCE as ECMWF
        sources.append(ECMWF)
    est = live_output.estimate(plants, at, weather) if live_output.ENABLED else pd.DataFrame()
    totals = live_output.country_totals(plants, est) if len(est) else pd.DataFrame()

    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    extra = est.set_index("plant_id")[["est_mw", "est_cf"]].round(2) if len(est) else None
    # served file stays small: only what the map and popup show (details come from the API later)
    slim = plants[["plant_id", "name", "country_code", "technology", "capacity_ac_mw",
                   "source_id", "as_of", "lat", "lon"]].copy()
    slim["capacity_ac_mw"] = slim["capacity_ac_mw"].round(1)
    gj = plants_model.to_geojson(slim, extra, decimals=3)
    (out_dir / "plants.geojson").write_text(json.dumps(gj, separators=(",", ":"), default=str))
    meta = {
        "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "valid_at": at.isoformat(),
        "method": est["method"].iloc[0] if len(est) else None,
        "weather_run": weather.run.isoformat() if weather else None,
        "plants": len(plants),
        "hidden_countries": sorted(HIDDEN_COUNTRIES),
        "by_technology": plants["technology"].value_counts().to_dict(),
        "sources": sources,
        "top_countries_now": (totals.groupby("country_code")["est_mw"].sum().sort_values(ascending=False)
                              .head(15).round(0).to_dict() if len(totals) else {}),
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, default=str))
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gppd", required=True)
    ap.add_argument("--gem")
    ap.add_argument("--gem-as-of")
    ap.add_argument("--ifs")
    ap.add_argument("--at", help="ISO time UTC, default = this hour")
    ap.add_argument("--out", default="apps/web/public/data")
    a = ap.parse_args()
    at = dt.datetime.fromisoformat(a.at).replace(tzinfo=dt.UTC) if a.at else None
    meta = build(a.gppd, a.out, a.gem, a.gem_as_of, a.ifs, at)
    print(json.dumps({k: meta[k] for k in ("valid_at", "method", "plants", "by_technology")}, indent=2))


if __name__ == "__main__":
    main()
