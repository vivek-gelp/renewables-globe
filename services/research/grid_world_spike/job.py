"""Fetch the world's 220 kV+ power network from OpenStreetMap (no network in Claude sessions, so this runs in Actions).

    python -m services.research.grid_world_spike --raw data/raw/osm_world --out spike_grid_world

Hidden countries (services/jobs/build_globe HIDDEN_COUNTRIES) are cut out before anything is stored, because the
result goes to a branch of a public repository.
"""
from __future__ import annotations

import argparse
import json

import pandas as pd

from data.sources import osm_power
from services.jobs.build_grid_world import cut_hidden
from shared.py import decode_line, encode_line


def drop_hidden(lines: dict, subs: dict) -> tuple[dict, dict, dict]:
    """Cut hidden countries out of packed rows. A line that crosses the border keeps only its part outside."""
    ln = pd.DataFrame({"row": list(lines.values()), "coords": [decode_line(r[-1]) for r in lines.values()]})
    ss = pd.DataFrame([{"row": r, "lat": r[-2], "lon": r[-1]} for r in subs.values()], columns=["row", "lat", "lon"])
    ln, ss, report = cut_hidden(ln, ss.astype({"lat": float, "lon": float}))
    rows = [[*r[:-1], encode_line(c)] for r, c in zip(ln["row"], ln["coords"], strict=True)]
    return osm_power.keyed(rows), osm_power.keyed(list(ss["row"])), report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/osm_world")
    ap.add_argument("--out", default="spike_grid_world")
    ap.add_argument("--resume", help="packed extract of a run that was cut off; only the boxes it lacks are fetched")
    a = ap.parse_args()
    out = osm_power.fetch_world(a.raw, a.out, drop=drop_hidden, resume=a.resume)
    meta = json.loads(out.with_name(out.name.replace(".jsonl.gz", ".meta.json")).read_text())
    print(f"{out.name}: {out.stat().st_size / 1e6:.1f} MB, {meta['lines']} lines, {meta['substations']} substations, failed: {meta['failed']}")


if __name__ == "__main__":
    main()
