"""Spike: fetch OSM India power data once from Actions and report counts (no network in Claude sessions).

    python -m services.research.grid_spike --raw data/raw/osm --out spike_grid
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from data.sources import osm_power


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/osm")
    ap.add_argument("--out", default="spike_grid")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    path = osm_power.fetch(a.raw)
    lines, subs, meta = osm_power.load(path)
    rep = {"file": path.name, "bytes": meta["bytes"], "osm_base": meta.get("osm_base"),
           "lines": len(lines), "lines_by_kv": lines["voltage_kv"].value_counts().sort_index().to_dict(),
           "substations": len(subs), "subs_named": int(subs["name"].notna().sum()),
           "subs_by_max_kv": subs["max_kv"].value_counts().sort_index().to_dict()}
    (out / "report.json").write_text(json.dumps(rep, indent=2, default=str))
    print(json.dumps(rep, indent=2, default=str))


if __name__ == "__main__":
    main()
