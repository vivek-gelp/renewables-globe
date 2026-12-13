"""Job: OSM India power network -> grid_lines.geojson + grid_substations.geojson, with CTUIL substations matched.

    python -m services.jobs.build_grid --osm data/sources/osm_power/cleaned --readiness apps/web/public/data/readiness.json

Lines and substations outside India's point-of-view outline are dropped (the query uses a bounding box).
CTUIL substations from readiness.json are matched to OSM substations by name (layers/substations_india);
a matched substation carries `ctuil_name`, which the map uses to open its readiness card.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import pandas as pd

from data.sources import osm_power
from layers.grid import drop_foreign, keep_inside, lines_geojson, substations_geojson
from layers.substations_india import apply_aliases, match, match_rate
from services.jobs.india_boundary import inside_country, inside_india

MIN_LINK_KV = 400  # a CTUIL pooling station is 400 kV or more; a lower OSM station of the same name is the town's state GSS


def _in_pak_or_chn(lat, lon):
    return inside_country("PAK", lat, lon) | inside_country("CHN", lat, lon)


def latest(path: str | Path) -> Path:
    p = Path(path)
    if p.is_file():
        return p
    files = sorted(p.glob("osm_power_india_*.json.gz"))
    if not files:
        raise FileNotFoundError(f"no osm_power_india_*.json.gz in {p}")
    return files[-1]


def build(osm: str, out: str, readiness: str | None = None, min_lines: int = 2_000,
          min_subs: int = 500) -> dict:
    lines, subs, meta = osm_power.load(latest(osm))
    lines, subs = keep_inside(lines, subs, inside_india)
    lines, subs, hidden = drop_foreign(lines, subs, _in_pak_or_chn)
    osm_power.check_counts(lines, subs, min_lines, min_subs)

    matched = None
    rp = Path(readiness) if readiness else None
    if rp and rp.exists():
        cards = json.loads(rp.read_text())["substations"]
        names = pd.DataFrame({"name": [c["display_name"] for c in cards if c.get("in_latest")], "voltage_kv": None})
        m = match(names, None, subs[["substation_id", "name", "voltage_kv", "lat", "lon"]])
        # a name match onto a station below 400 kV is the wrong site (Pugalur 230 kV, Pavagada 220 kV ...): unlink it
        kv = subs.set_index("substation_id")["max_kv"]
        low = m["substation_id"].notna() & (m["substation_id"].map(kv) < MIN_LINK_KV)
        below = sorted(m.loc[low, "display_name"].tolist())
        m.loc[low, ["substation_id", "lat", "lon", "match_method", "match_confidence"]] = None
        m = apply_aliases(m, subs[["substation_id", "osm_id", "lat", "lon"]])
        # bus sections of one CTUIL substation share an OSM substation; the card opened is the first section's
        hit = m.dropna(subset=["substation_id"]).drop_duplicates("substation_id")
        subs = subs.merge(hit[["substation_id", "display_name", "match_method"]].rename(columns={"display_name": "ctuil_name"}),
                          on="substation_id", how="left")
        matched = {"ctuil_substations": len(m), "matched_to_osm": int(m["substation_id"].notna().sum()),
                   "match_rate": round(match_rate(m), 3),
                   "below_400kv_not_linked": below,
                   "unmatched": sorted(m.loc[m["substation_id"].isna(), "display_name"].tolist())}

    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "grid_lines.geojson").write_text(json.dumps(lines_geojson(lines), separators=(",", ":"), default=str))
    (out_dir / "grid_substations.geojson").write_text(json.dumps(substations_geojson(subs), separators=(",", ":"), default=str))
    doc = {"built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "source": osm_power.SOURCE,
           "as_of": str(lines["as_of"].iloc[0]), "fetched_at": meta.get("fetched_at"), "min_kv": osm_power.MIN_KV,
           "lines": len(lines), "lines_by_kv": {str(k): int(v) for k, v in lines["voltage_kv"].value_counts().sort_index().items()},
           "substations": len(subs), "hidden": hidden, "ctuil_match": matched}
    (out_dir / "grid_meta.json").write_text(json.dumps(doc, indent=2, default=str))
    return doc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--osm", default="data/sources/osm_power/cleaned")
    ap.add_argument("--readiness", default="apps/web/public/data/readiness.json")
    ap.add_argument("--out", default="apps/web/public/data")
    a = ap.parse_args()
    doc = build(a.osm, a.out, a.readiness)
    print(json.dumps({k: v for k, v in doc.items() if k != "source"}, indent=2, default=str)[:3000])


if __name__ == "__main__":
    main()
