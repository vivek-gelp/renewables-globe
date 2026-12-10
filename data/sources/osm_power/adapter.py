"""OpenStreetMap power lines and substations -> grid layer, one country at a time via Overpass.

Licence: ODbL 1.0. Attribution "(c) OpenStreetMap contributors". Share-alike applies to a derived
database we distribute publicly, so the joined grid table is published openly if redistributed.

v1 pulls transmission only (>= 66 kV) per country through Overpass. Upgrade trigger (see README):
when a country query passes ~5 min or we add >10 countries, switch to Geofabrik extracts + osmium.
"""
from __future__ import annotations

import datetime as dt
import json
import urllib.parse
import urllib.request
from pathlib import Path

SOURCE = {
    "source_id": "osm-power",
    "name": "OpenStreetMap power infrastructure",
    "url": "https://www.openstreetmap.org/copyright",
    "licence": "ODbL 1.0",
    "attribution": "(c) OpenStreetMap contributors",
    "commercial_ok": True,
}
OVERPASS = "https://overpass-api.de/api/interpreter"
MIN_KV = 66


def query(iso2: str) -> str:
    return f"""
[out:json][timeout:600];
area["ISO3166-1"="{iso2}"][admin_level=2]->.a;
(
  way["power"="line"]["voltage"](area.a);
  way["power"="substation"](area.a);
  node["power"="substation"](area.a);
);
out tags geom;
"""


def fetch_country(iso2: str, out_dir: str | Path) -> Path:
    out_dir = Path(out_dir) / iso2.upper()
    out_dir.mkdir(parents=True, exist_ok=True)
    data = urllib.parse.urlencode({"data": query(iso2)}).encode()
    req = urllib.request.Request(OVERPASS, data=data, headers={"User-Agent": "re-products-grid-layer/0.1"})
    with urllib.request.urlopen(req, timeout=900) as r:
        body = r.read()
    stamp = dt.datetime.now(dt.UTC).strftime("%Y%m%d")
    path = out_dir / f"overpass_{stamp}.json"
    path.write_bytes(body)
    return path


def parse_kv(v: str | None) -> list[int]:
    """'400000;220000' -> [400, 220]. Ignores junk values."""
    out = []
    for part in (v or "").replace(",", ";").split(";"):
        part = part.strip()
        if part.isdigit():
            kv = int(part) // 1000 if int(part) >= 1000 else int(part)
            out.append(kv)
    return sorted(set(out), reverse=True)


def parse(path: str | Path, country_code: str, as_of: dt.date):
    """Return (lines, substations) as lists of dicts in the shared schema shape."""
    from shared.py.ids import stable_id, substation_id

    els = json.loads(Path(path).read_text())["elements"]
    lines, subs = [], []
    for e in els:
        tags = e.get("tags", {})
        kvs = parse_kv(tags.get("voltage"))
        ref = f"{e['type']}/{e['id']}"
        if tags.get("power") == "line":
            if not kvs or kvs[0] < MIN_KV or "geometry" not in e:
                continue
            lines.append({
                "line_id": stable_id("ln", SOURCE["source_id"], ref), "source_id": SOURCE["source_id"], "source_ref": ref,
                "name": tags.get("name"), "country_code": country_code, "voltage_kv": kvs[0],
                "circuits": int(tags["circuits"]) if tags.get("circuits", "").isdigit() else None,
                "coords": [[round(p["lon"], 5), round(p["lat"], 5)] for p in e["geometry"]], "as_of": as_of,
            })
        elif tags.get("power") == "substation":
            if e["type"] == "node":
                lat, lon = e["lat"], e["lon"]
            elif "geometry" in e:
                lat = sum(p["lat"] for p in e["geometry"]) / len(e["geometry"])
                lon = sum(p["lon"] for p in e["geometry"]) / len(e["geometry"])
            else:
                continue
            if kvs and kvs[0] < MIN_KV:
                continue
            subs.append({
                "substation_id": substation_id(SOURCE["source_id"], ref), "source_id": SOURCE["source_id"],
                "source_ref": ref, "name": tags.get("name"), "country_code": country_code,
                "voltage_kv": kvs, "operator": tags.get("operator"), "lat": lat, "lon": lon, "as_of": as_of,
            })
    return lines, subs
