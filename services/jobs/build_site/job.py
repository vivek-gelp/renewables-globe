"""Job: site-selection cells -> served binary grid for the browser, plus a check against real plants.

    python -m services.jobs.build_site --state tn --out apps/web/public/data

Writes site_<state>.json (columns, scales, CTUIL list, sources, validation) and site_<state>.bin (one
column after another, little-endian). The browser scores cells with the user's weights
(apps/web/src/site.js, same rule as features/site_score) and paints them on the map.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import numpy as np

from data.sources import gem
from features.site_score import DEFAULT_WEIGHTS, LAND_VALUE, LIMITS, plant_percentiles, site_score
from layers.site_cells import LAND, STATES, STEP, load, provenance
from layers.site_cells import has_cells as layer_has

# (column, dtype, scale): stored = round(value * scale), clamped to the dtype; value = stored / scale
COLUMNS = [
    ("ix", "u2", 1), ("iy", "u2", 1), ("elev_m", "u2", 1),
    ("slope_mean_deg", "u1", 10), ("slope_p90_deg", "u1", 4), ("rel_elev_5km_m", "u1", 4),
    *[(c, "u1", 200) for c in LAND],
    ("dist_sub220_km", "u1", 2), ("dist_ctuil_km", "u1", 1), ("ctuil", "u1", 1),
]


def quantize(v: np.ndarray, dtype: str, scale: float) -> np.ndarray:
    hi = 255 if dtype == "u1" else 65535
    q = np.round(np.nan_to_num(v.astype(float), nan=0.0) * scale)
    return np.clip(q, 0, hi).astype("<" + dtype)


def nearest_ctuil(df, grid_path: str | Path, readiness_path: str | Path) -> tuple[list[str], dict]:
    """Nearest CTUIL-linked substation (in the latest declaration) per cell, recomputed on every build so the
    margins and links are as fresh as the readiness and grid files; the raster cells stay static."""
    subs = json.loads(Path(grid_path).read_text())["features"]
    doc = json.loads(Path(readiness_path).read_text())
    margin = {s["name"]: (s.get("solar") or {}).get("margin_mw") for s in doc["substations"] if s.get("in_latest")}
    pts = {}
    for f in subs:
        n = f["properties"].get("ctuil_name")
        if n in margin and n not in pts:
            pts[n] = f["geometry"]["coordinates"]
    if not pts:
        raise ValueError("no CTUIL-linked substations in the grid file")
    names = sorted(pts)
    xy = np.array([pts[n] for n in names])
    k = np.cos(np.radians(df["lat"].mean()))
    best_d = np.full(len(df), np.inf)
    best_i = np.zeros(len(df), dtype=int)
    lon, lat = df["lon"].to_numpy(), df["lat"].to_numpy()
    for i, (x, y) in enumerate(xy):
        d = np.hypot((lon - x) * k, lat - y) * 111.32
        closer = d < best_d
        best_d[closer], best_i[closer] = d[closer], i
    df["dist_ctuil_km"] = best_d
    df["ctuil"] = best_i
    df["ctuil_solar_margin_mw"] = [margin[names[i]] for i in best_i]
    return names, margin


def build(state: str = "tn", out: str = "apps/web/public/data", grid: str = "apps/web/public/data/grid_substations.geojson",
          readiness: str = "apps/web/public/data/readiness.json") -> dict:
    meta = STATES[state]
    df = load(state)
    x0, y0 = meta["bbox"][0], meta["bbox"][1]
    df["ix"] = np.round((df["lon"] - x0) / STEP - 0.5).astype(int)
    df["iy"] = np.round((df["lat"] - y0) / STEP - 0.5).astype(int)
    names, margin_of = nearest_ctuil(df, grid, readiness)
    if len(names) > 255:
        raise ValueError("more than 255 CTUIL substations: widen the ctuil column")

    # scores on the full-precision cells (validation and the summary)
    recs = df.to_dict("records")
    scores = np.array([site_score(r)["score"] for r in recs])
    plants = gem.load_locations()
    p = plants[(plants["state_code"] == meta["iso"]) & plants["technology"].str.contains("solar", case=False)]
    exact = p[p["location_accuracy"] == "exact"]
    idx = {(a, b): i for i, (a, b) in enumerate(zip(df["ix"], df["iy"], strict=True))}
    pix = np.round((exact["lon"] - x0) / STEP - 0.5).astype(int)
    piy = np.round((exact["lat"] - y0) / STEP - 0.5).astype(int)
    hits = [idx.get((a, b)) for a, b in zip(pix, piy, strict=True)]
    hit_scores = np.array([scores[i] for i in hits if i is not None])
    hit_idx = [i for i in hits if i is not None]
    # sensitivity: is the check carried by distance to the grid (plants have their own substations in OSM)?
    sens = {}
    for label, off in (("without_grid", ("grid",)), ("without_grid_or_ctuil", ("grid", "ctuil"))):
        w = {**DEFAULT_WEIGHTS, **{k: 0 for k in off}}
        s2 = np.array([site_score(r, w)["score"] for r in recs])
        sens[label] = plant_percentiles(s2, s2[hit_idx])["median_percentile"]
    validation = {**plant_percentiles(scores, hit_scores), "plants_in_state": int(len(p)), "exact_locations": int(len(exact)),
                  "left_out_inexact": int(len(p) - len(exact)), "median_percentile_sensitivity": sens,
                  "source": "GEM GIPT Sept 2026, operating solar, exact locations",
                  "reading": "a median percentile well above 50 means cells where developers built score high"}

    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    blobs, cols, offset = [], [], 0
    for name, dtype, scale in COLUMNS:
        b = quantize(df[name].to_numpy(), dtype, scale).tobytes()
        cols.append({"name": name, "dtype": dtype, "scale": scale, "offset": offset})
        blobs.append(b)
        offset += len(b)
    (out_dir / f"site_{state}.bin").write_bytes(b"".join(blobs))
    prov = provenance(state)
    doc = {"state": meta["name"], "built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "n": int(len(df)),
           "bbox": meta["bbox"], "step": STEP, "nx": int(df["ix"].max() + 1), "ny": int(df["iy"].max() + 1),
           "columns": cols, "bytes": offset,
           "ctuil": [{"name": n, "solar_margin_mw": margin_of.get(n)} for n in names],
           "weights": DEFAULT_WEIGHTS, "land_value": LAND_VALUE, "limits": LIMITS,
           "summary": {"median_score": round(float(np.median(scores)), 1), "share_excluded": round(float((scores == 0).mean()), 3)},
           "validation": validation, "sources": {k: v for k, v in prov["sources"].items() if k != "tiles"}, "cells_built": prov["report"].get("built_at"),
           "not_scored": ["solar resource (Global Solar Atlas licence to confirm)", "protected areas", "land ownership"]}
    (out_dir / f"site_{state}.json").write_text(json.dumps(doc, separators=(",", ":"), allow_nan=False))
    write_index(out_dir)
    return {"cells": doc["n"], "bytes": offset, "ctuil": len(names), "median_score": doc["summary"]["median_score"],
            "validation": validation}


def write_index(out_dir: Path) -> list[dict]:
    """site_states.json: the states whose files are present, in Vivek's order (the browser's state picker)."""
    have = [{"code": k, "name": v["name"]} for k, v in STATES.items() if (out_dir / f"site_{k}.json").exists()]
    (out_dir / "site_states.json").write_text(json.dumps(have, separators=(",", ":")))
    return have


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="all", help="a state code, or all states that have cells")
    ap.add_argument("--out", default="apps/web/public/data")
    ap.add_argument("--grid", default="apps/web/public/data/grid_substations.geojson")
    ap.add_argument("--readiness", default="apps/web/public/data/readiness.json")
    a = ap.parse_args()
    states = [k for k in STATES if layer_has(k)] if a.state == "all" else [a.state]
    for s in states:
        print(s, json.dumps(build(s, a.out, a.grid, a.readiness), indent=2))


if __name__ == "__main__":
    main()
