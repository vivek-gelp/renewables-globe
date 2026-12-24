"""Fetch the world's 220 kV+ power network from OpenStreetMap (no network in Claude sessions, so this runs in Actions).

    python -m services.research.grid_world_spike --raw data/raw/osm_world --out spike_grid_world

Rows wholly inside a hidden country (services/jobs/build_globe HIDDEN_COUNTRIES) are dropped before anything is
stored, because the result goes to a branch of a public repository.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

from data.sources import osm_power
from services.jobs.build_globe import HIDDEN_COUNTRIES
from services.jobs.india_boundary import inside_country
from shared.py import decode_line


def drop_hidden(lines: dict, subs: dict) -> tuple[dict, dict, dict]:
    """Drop packed rows with every point inside a hidden country. Lines that cross its border stay whole here."""
    keep_l, keep_s = dict(lines), dict(subs)
    ids = list(lines)
    coords = [np.asarray(decode_line(lines[i][-1])) for i in ids]
    owner = np.repeat(np.arange(len(ids)), [len(c) for c in coords])
    pts = np.concatenate(coords) if coords else np.zeros((0, 2))
    sub_ids = list(subs)
    sub_pts = np.array([subs[i][-2:] for i in sub_ids], dtype=float).reshape(-1, 2)
    for iso3 in sorted(HIDDEN_COUNTRIES):
        outside = np.zeros(len(ids), dtype=bool)
        np.logical_or.at(outside, owner, ~inside_country(iso3, pts[:, 1], pts[:, 0]))
        for i in np.flatnonzero(~outside):
            keep_l.pop(ids[i], None)
        for i in np.flatnonzero(inside_country(iso3, sub_pts[:, 0], sub_pts[:, 1])):
            keep_s.pop(sub_ids[i], None)
    return keep_l, keep_s, {"countries": sorted(HIDDEN_COUNTRIES), "lines": len(lines) - len(keep_l), "substations": len(subs) - len(keep_s)}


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
