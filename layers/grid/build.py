"""Grid layer: OSM transmission lines and substations -> validated tables and served GeoJSON.

Public entry: build_country(raw_overpass_json, iso3, as_of, out_dir)
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from data.sources.osm_power import adapter as osm

MIN_LINES = {"IND": 2000}  # validation floor per country; a truncated Overpass answer fails here


def build_country(raw_path: str | Path, iso3: str, as_of: dt.date, out_dir: str | Path) -> dict:
    lines, subs = osm.parse(raw_path, iso3, as_of)
    floor = MIN_LINES.get(iso3, 1)
    if len(lines) < floor:
        raise RuntimeError(f"{iso3}: only {len(lines)} lines >= {osm.MIN_KV} kV, expected >= {floor}; not publishing")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    gl = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "LineString", "coordinates": ln["coords"]},
         "properties": {"line_id": ln["line_id"], "name": ln["name"], "voltage_kv": ln["voltage_kv"],
                        "source_id": ln["source_id"], "as_of": str(as_of)}} for ln in lines]}
    gs = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [round(s["lon"], 4), round(s["lat"], 4)]},
         "properties": {"substation_id": s["substation_id"], "name": s["name"],
                        "voltage_kv": (s["voltage_kv"] or [None])[0], "source_id": s["source_id"], "as_of": str(as_of)}}
        for s in subs]}
    (out / f"grid_lines_{iso3}.geojson").write_text(json.dumps(gl, separators=(",", ":")))
    (out / f"substations_{iso3}.geojson").write_text(json.dumps(gs, separators=(",", ":")))
    return {"country": iso3, "lines": len(lines), "substations": len(subs), "as_of": str(as_of)}
