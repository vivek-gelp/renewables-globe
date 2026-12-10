"""OpenStreetMap power network for India (lines and substations at 220 kV and above) via Overpass.

The query uses a bounding box, not OSM's India area, because OSM's admin boundary does not follow
India's official boundary; the build job keeps what falls inside the India point-of-view outline.
Licence: ODbL 1.0. Served files derived from it stay under ODbL and the map credits
"(c) OpenStreetMap contributors".
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

from shared.py import stable_id, substation_id

SOURCE_ID = "osm-power"
SOURCE = {
    "source_id": SOURCE_ID,
    "name": "OpenStreetMap power lines and substations",
    "url": "https://www.openstreetmap.org/copyright",
    "licence": "ODbL 1.0",
    "attribution": "(c) OpenStreetMap contributors (ODbL)",
    "commercial_ok": True,
}
ENDPOINTS = ["https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter"]
BBOX = (6.0, 68.0, 37.5, 97.5)  # south, west, north, east
MIN_KV = 220
VOLTAGE_RE = r"^(2[2-9][0-9]|[3-9][0-9][0-9]|1[0-9]{3})[0-9]{3}([;,].*)?$"  # 220 kV .. 1999 kV, first value
MIN_LINES, MIN_SUBS = 2_000, 500  # floors: a truncated download stops the job

QUERY = f"""[out:json][timeout:900][maxsize:2000000000];
(
  way["power"="line"]["voltage"~"{VOLTAGE_RE}"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  way["power"="substation"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  node["power"="substation"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
  relation["power"="substation"]({BBOX[0]},{BBOX[1]},{BBOX[2]},{BBOX[3]});
);
out tags geom qt;"""


def fetch(dest_dir: str | Path, tries: int = 3) -> Path:
    """Run the query and store the response untouched (gzipped) with a .meta.json (URL, time, sha256)."""
    dest_dir = Path(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    body = urllib.parse.urlencode({"data": QUERY}).encode()
    last = None
    for i in range(tries):
        url = ENDPOINTS[i % len(ENDPOINTS)]
        try:
            req = urllib.request.Request(url, data=body, headers={"User-Agent": "renewables-globe-data-job"})
            with urllib.request.urlopen(req, timeout=1200) as r:
                raw = r.read()
            doc = json.loads(raw)
            if doc.get("remark") and "error" in doc["remark"].lower():
                raise RuntimeError(doc["remark"][:300])
            fetched = dt.datetime.now(dt.UTC)
            out = dest_dir / f"osm_power_india_{fetched:%Y%m%d}.json.gz"
            out.write_bytes(gzip.compress(raw))
            meta = {"url": url, "query": QUERY, "fetched_at": fetched.isoformat(timespec="seconds"),
                    "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                    "osm_base": doc.get("osm3s", {}).get("timestamp_osm_base")}
            out.with_name(out.name.replace(".json.gz", ".meta.json")).write_text(json.dumps(meta, indent=2))
            return out
        except Exception as e:  # noqa: BLE001 - retried on the other endpoint, then raised
            last = e
            time.sleep(30 * (i + 1))
    raise RuntimeError(f"Overpass failed after {tries} tries: {last}")


def voltages_kv(tag: str | None) -> list[int]:
    """'400000;220000' -> [400, 220]. Unparseable parts are dropped."""
    out = []
    for p in re.split(r"[;,]", tag or ""):
        p = p.strip()
        if p.isdigit() and int(p) >= 1000:
            out.append(int(p) // 1000)
    return out


def _centre(el: dict) -> tuple[float | None, float | None]:
    if el["type"] == "node":
        return el.get("lat"), el.get("lon")
    b = el.get("bounds")
    if b:
        return (b["minlat"] + b["maxlat"]) / 2, (b["minlon"] + b["maxlon"]) / 2
    g = el.get("geometry") or []
    pts = [p for p in g if p]
    if not pts:
        return None, None
    return sum(p["lat"] for p in pts) / len(pts), sum(p["lon"] for p in pts) / len(pts)


def parse(doc: dict, as_of: dt.date) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Overpass JSON -> (lines, substations).

    lines: line_id, osm_id, name, operator, voltage_kv (max), voltages_kv, circuits, coords [[lon, lat], ...]
    substations: substation_id, osm_id, name, operator, voltage_kv (list), max_kv, lat, lon
    Substations below MIN_KV (or without a voltage) are dropped; lines are already filtered by the query.
    """
    lines, subs = [], []
    for el in doc.get("elements", []):
        t = el.get("tags", {})
        osm_id = f"{el['type'][0]}{el['id']}"
        kv = voltages_kv(t.get("voltage"))
        if t.get("power") == "line" and el["type"] == "way":
            coords = [[round(p["lon"], 5), round(p["lat"], 5)] for p in el.get("geometry", []) if p]
            if len(coords) < 2 or not kv or max(kv) < MIN_KV:
                continue
            lines.append({"line_id": stable_id("ln", SOURCE_ID, osm_id), "osm_id": osm_id, "name": t.get("name"),
                          "operator": t.get("operator"), "voltage_kv": max(kv), "voltages_kv": kv,
                          "circuits": t.get("circuits"), "coords": coords})
        elif t.get("power") == "substation":
            if not kv or max(kv) < MIN_KV:
                continue
            lat, lon = _centre(el)
            if lat is None:
                continue
            subs.append({"substation_id": substation_id(SOURCE_ID, osm_id), "osm_id": osm_id, "name": t.get("name"),
                         "operator": t.get("operator"), "voltage_kv": kv, "max_kv": max(kv),
                         "lat": round(lat, 5), "lon": round(lon, 5)})
    ln, ss = pd.DataFrame(lines), pd.DataFrame(subs)
    for df in (ln, ss):
        df["source_id"] = SOURCE_ID
        df["as_of"] = as_of
    return ln, ss


def load(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Read a stored response, parse it and check counts. Returns (lines, substations, meta)."""
    path = Path(path)
    meta_path = path.with_name(path.name.replace(".json.gz", ".meta.json"))
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    raw = gzip.decompress(path.read_bytes())
    if meta.get("sha256") and hashlib.sha256(raw).hexdigest() != meta["sha256"]:
        raise RuntimeError(f"{path.name}: sha256 does not match its meta file")
    base = meta.get("osm_base") or meta.get("fetched_at")
    as_of = dt.date.fromisoformat(base[:10]) if base else dt.date.today()
    ln, ss = parse(json.loads(raw), as_of)
    return ln, ss, meta


def check_counts(lines: pd.DataFrame, subs: pd.DataFrame, min_lines: int = MIN_LINES, min_subs: int = MIN_SUBS) -> None:
    if len(lines) < min_lines or len(subs) < min_subs:
        raise RuntimeError(f"only {len(lines)} lines / {len(subs)} substations (floors {min_lines} / {min_subs}); not publishing")
