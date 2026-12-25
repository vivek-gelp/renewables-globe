"""OpenStreetMap power network for the whole world (lines, cables and substations at 220 kV and above).

One Overpass query per box in `REGIONS`; together the boxes tile the globe, and a way that crosses two
boxes is kept once. The merged extract is a compact text file (`pack`), because the raw answers together
are several hundred MB. Europe and the Gulf are fetched first.
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import gzip
import hashlib
import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pandas as pd

from shared.py import decode_line, encode_line, simplify, stable_id, substation_id

from .adapter import ENDPOINTS, MIN_KV, SOURCE_ID, _centre, voltages_kv

# Any listed value from 220 kV to 1,999 kV. Wider than the India query: spaces after ';' and values such as
# 287500 or 236500 are used outside India.
WORLD_VOLTAGE_RE = "(^|[;, ])(2[2-9][0-9]|[3-9][0-9][0-9]|1[0-9]{3})[0-9]{3}($|[;, ])"
MAX_KV = 1200  # the highest AC voltage in service; a larger value is a typing slip
PACK_TOL_DEG = 0.0001  # ~10 m: drops towers on a straight run, keeps every bend
MIN_WORLD_LINES, MIN_WORLD_SUBS = 100_000, 15_000  # floors: a truncated download stops the job

# name: (south, west, north, east)
REGIONS: dict[str, tuple[float, float, float, float]] = {
    "europe-nordic-west": (56, -30, 90, 15), "europe-nordic-east": (56, 15, 90, 32),
    "europe-british-isles": (50, -30, 56, 2), "europe-north-sea": (50, 2, 56, 10),
    "europe-germany-east": (50, 10, 56, 15), "europe-poland-baltic": (50, 15, 56, 32),
    "europe-iberia": (34, -30, 45, 1), "europe-france-north": (45, -30, 50, 5), "europe-france-med": (34, 1, 45, 9),
    "europe-alps": (45, 5, 50, 12), "europe-austria-czechia": (45, 12, 50, 18), "europe-carpathian": (45, 18, 50, 32),
    "europe-italy-balkans": (34, 9, 45, 21), "europe-greece-turkey-west": (34, 21, 45, 32),
    "gulf": (12, 34, 34, 64),
    "turkey-caucasus-iran": (34, 32, 45, 64), "ukraine-volga": (45, 32, 56, 64), "russia-north-west": (56, 32, 90, 64),
    "asia-central-siberia": (45, 64, 90, 98), "asia-north-east": (45, 98, 90, 180),
    "asia-india-north": (24, 64, 45, 80), "asia-himalaya-tibet": (24, 80, 45, 98), "asia-india-south": (-10, 64, 24, 98),
    "china-north-west": (34, 98, 45, 110), "china-north": (34, 110, 45, 117), "china-north-east": (34, 117, 45, 125),
    "china-south-west": (24, 98, 34, 110), "china-south-east": (24, 110, 34, 117), "china-east": (24, 117, 34, 125),
    "korea-japan": (24, 125, 45, 180), "asia-south-east": (12, 98, 24, 180), "asia-equator": (-10, 98, 12, 180),
    "oceania": (-60, 64, -10, 180),
    "africa-north-west": (12, -30, 34, 34), "africa-gulf-of-guinea": (0, -30, 12, 15), "africa-central": (0, 15, 12, 32),
    "africa-horn": (0, 32, 12, 64), "africa-congo-angola": (-20, -30, 0, 25), "africa-lakes-mozambique": (-20, 25, 0, 64),
    "africa-southern": (-60, -30, -20, 64),
    "south-america-north": (-15, -90, 12, -30), "south-america-south": (-60, -90, -15, -30), "pacific-south": (-60, -180, 12, -90),
    "caribbean-mexico": (12, -180, 26, -30),
    "usa-south-west": (26, -180, 37, -105), "usa-texas": (26, -105, 37, -92), "usa-south-east": (26, -92, 37, -30),
    "usa-west": (37, -180, 49, -105), "usa-plains": (37, -105, 49, -88), "usa-north-east": (37, -88, 49, -30),
    "canada-west": (49, -180, 90, -100), "canada-east": (49, -100, 90, -30),
}
REGIONS["antarctica"] = (-90, -180, -60, 180)


def region_query(box: tuple[float, float, float, float]) -> str:
    """Lines and cables with their shape, substations with their centre, and a count of lines nobody gave a voltage."""
    b = ",".join(str(v) for v in box)
    return f"""[out:json][timeout:900][maxsize:1610612736];
way["power"~"^(line|cable)$"]["voltage"~"{WORLD_VOLTAGE_RE}"]({b});
out tags geom qt;
nwr["power"="substation"]["voltage"~"{WORLD_VOLTAGE_RE}"]({b});
out tags center qt;
way["power"="line"]({b});
out count;
way["power"="line"][!"voltage"]({b});
out count;"""


def _post(url: str, query: str) -> bytes:
    req = urllib.request.Request(url, data=urllib.parse.urlencode({"data": query}).encode(),
                                 headers={"User-Agent": "renewables-globe-data-job", "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=1200) as r:
        raw = r.read()
        return gzip.decompress(raw) if r.headers.get("Content-Encoding") == "gzip" else raw


def fetch_region(name: str, raw_dir: Path, tries: int = 5) -> dict:
    """Fetch one box, keep the answer untouched (gzipped) and return its meta record."""
    query, last = region_query(REGIONS[name]), None
    for i in range(tries):
        url = ENDPOINTS[i % len(ENDPOINTS)]
        t0 = time.time()
        try:
            raw = _post(url, query)
            doc = json.loads(raw)
            if "error" in (doc.get("remark") or "").lower():
                raise RuntimeError(doc["remark"][:300])
            (raw_dir / f"{name}.json.gz").write_bytes(gzip.compress(raw, 6))
            counts = [int(e["tags"]["total"]) for e in doc["elements"] if e["type"] == "count"]
            return {"region": name, "box": REGIONS[name], "url": url, "bytes": len(raw), "seconds": round(time.time() - t0, 1),
                    "sha256": hashlib.sha256(raw).hexdigest(), "osm_base": doc["osm3s"]["timestamp_osm_base"],
                    "all_lines": counts[0], "lines_without_voltage": counts[1]}
        except Exception as e:  # noqa: BLE001 - retried, then raised
            last = e
            print(f"{name}: try {i + 1} on {url} failed: {str(e)[:200]}", flush=True)
            time.sleep(45 * (i + 1))
    raise RuntimeError(f"{name}: Overpass failed after {tries} tries: {last}")


def pack(doc: dict) -> tuple[dict[str, list], dict[str, list]]:
    """Overpass JSON -> (lines, substations) as short rows keyed by OSM id.

    lines: [osm_id, kind ("line" or "cable"), voltage tag, name, operator, circuits, frequency, polyline]
    substations: [osm_id, voltage tag, name, operator, lat, lon]
    """
    lines, subs = {}, {}
    for el in doc.get("elements", []):
        t = el.get("tags", {})
        osm_id = f"{el['type'][0]}{el['id']}" if "id" in el else None
        if el["type"] == "way" and t.get("power") in ("line", "cable"):
            coords = [[p["lon"], p["lat"]] for p in el.get("geometry") or [] if p]
            if len(coords) >= 2:
                lines[osm_id] = [osm_id, t["power"], t.get("voltage"), t.get("name"), t.get("operator"), t.get("circuits"),
                                 t.get("frequency"), encode_line(simplify(coords, PACK_TOL_DEG))]
        elif t.get("power") == "substation":
            lat, lon = (el["center"]["lat"], el["center"]["lon"]) if el.get("center") else _centre(el)
            if lat is not None:
                subs[osm_id] = [osm_id, t.get("voltage"), t.get("name"), t.get("operator"), round(lat, 5), round(lon, 5)]
    return lines, subs


def _read_packed(path: Path) -> tuple[list, list, dict]:
    """Packed extract -> (line rows, substation rows, meta), after checking its sha256."""
    meta = json.loads(path.with_name(path.name.replace(".jsonl.gz", ".meta.json")).read_text())
    body = gzip.decompress(path.read_bytes())
    if hashlib.sha256(body).hexdigest() != meta["sha256"]:
        raise RuntimeError(f"{path.name}: sha256 does not match its meta file")
    rows = [json.loads(x) for x in body.decode().split("\n")]
    n = rows[0][1]
    return rows[1:n + 1], rows[n + 2:], meta


def keyed(rows: list) -> dict:
    """Rows by OSM id. A line cut into pieces has one row per piece: w1, w1#2, w1#3."""
    out: dict = {}
    for r in rows:
        k, i = r[0], 2
        while k in out:
            k, i = f"{r[0]}#{i}", i + 1
        out[k] = r
    return out


def fetch_world(raw_dir: str | Path, dest_dir: str | Path, workers: int = 2, drop=None, resume: str | Path | None = None) -> Path:
    """Fetch every box (two at a time, the public server's limit), merge, and write the packed extract with its meta file.

    The extract is rewritten after every box, so a run that is cut off keeps what it has; `resume` takes such a file
    and fetches only the boxes it lacks. `drop(lines, substations)` removes rows that must not be stored
    (services/research/grid_world_spike passes the hidden countries); it returns the two dicts and its counts.
    """
    raw_dir, dest_dir = Path(raw_dir), Path(dest_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    dest_dir.mkdir(parents=True, exist_ok=True)
    lines, subs, regions = {}, {}, []
    if resume:
        line_rows, sub_rows, old = _read_packed(Path(resume))
        lines, subs, regions = keyed(line_rows), keyed(sub_rows), old["regions"]
    todo = [n for n in REGIONS if n not in {r["region"] for r in regions}]
    failed = {n: "not fetched yet" for n in todo}
    query = region_query(("s", "w", "n", "e"))
    with cf.ThreadPoolExecutor(workers) as pool:
        jobs = {pool.submit(fetch_region, n, raw_dir): n for n in todo}
        for job in cf.as_completed(jobs):
            name = jobs[job]
            try:
                rec = job.result()
            except Exception as e:  # noqa: BLE001 - every other box is still kept; load_world refuses while `failed` is not empty
                failed[name] = str(e)[:300]
                continue
            ln, ss = pack(json.loads(gzip.decompress((raw_dir / f"{name}.json.gz").read_bytes())))
            rec |= {"lines": len(ln), "substations": len(ss)}
            if drop:
                ln, ss, rec["dropped_before_storing"] = drop(ln, ss)
            print(json.dumps(rec), flush=True)
            regions.append(rec)
            lines |= ln
            subs |= ss
            del failed[name]
            write_packed(lines, subs, {"regions": regions, "failed": failed, "query": query}, dest_dir)
    if not regions:
        raise RuntimeError(f"no box was fetched: {failed}")
    return write_packed(lines, subs, {"regions": regions, "failed": failed, "query": query}, dest_dir)


def write_packed(lines: dict, subs: dict, meta: dict, dest_dir: Path) -> Path:
    now = dt.datetime.now(dt.UTC)
    body = "\n".join(json.dumps(r, separators=(",", ":"), ensure_ascii=False)
                     for part in ([["lines", len(lines)]], [lines[k] for k in sorted(lines)],
                                  [["substations", len(subs)]], [subs[k] for k in sorted(subs)]) for r in part).encode()
    out = Path(dest_dir) / f"osm_power_world_{now:%Y%m%d}.jsonl.gz"
    bases = [r["osm_base"] for r in meta.get("regions", [])]
    doc = {"fetched_at": now.isoformat(timespec="seconds"), "osm_base": min(bases) if bases else None, "sha256": hashlib.sha256(body).hexdigest(),
           "bytes": len(body), "lines": len(lines), "substations": len(subs), **meta}
    # written beside the old pair and moved into place, so a run killed here still leaves a readable extract
    parts = {out: gzip.compress(body, 9, mtime=0), out.with_name(out.name.replace(".jsonl.gz", ".meta.json")): json.dumps(doc, indent=1).encode()}
    for f, data in parts.items():
        f.with_name(f.name + ".tmp").write_bytes(data)
    for f in parts:
        f.with_name(f.name + ".tmp").replace(f)
    for old in Path(dest_dir).glob("osm_power_world_*"):  # a run that passes midnight writes under the new date
        if old not in parts:
            old.unlink()
    return out


def _kv(tag: str | None) -> list[int]:
    return [v for v in voltages_kv((tag or "").replace(" ", ";")) if v <= MAX_KV]


def load_world(path: str | Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Packed extract -> (lines, substations, meta), same columns as `load` plus `kind` and `is_dc` on lines."""
    line_rows, sub_rows, meta = _read_packed(Path(path))
    if meta.get("failed"):
        raise RuntimeError(f"{Path(path).name}: boxes not fetched: {sorted(meta['failed'])}")
    as_of = dt.date.fromisoformat(meta["osm_base"][:10])
    lines, subs = [], []
    for osm_id, kind, volt, name, operator, circuits, freq, geom in line_rows:
        kv = _kv(volt)
        if kv and max(kv) >= MIN_KV:
            lines.append({"line_id": stable_id("ln", SOURCE_ID, osm_id), "osm_id": osm_id, "kind": kind, "name": name,
                          "operator": operator, "voltage_kv": max(kv), "voltages_kv": kv, "circuits": circuits,
                          "is_dc": (freq or "").strip() == "0", "coords": decode_line(geom)})
    for osm_id, volt, name, operator, lat, lon in sub_rows:
        kv = _kv(volt)
        if kv and max(kv) >= MIN_KV:
            subs.append({"substation_id": substation_id(SOURCE_ID, osm_id), "osm_id": osm_id, "name": name, "operator": operator,
                         "voltage_kv": kv, "max_kv": max(kv), "lat": lat, "lon": lon})
    ln, ss = pd.DataFrame(lines), pd.DataFrame(subs)
    for df in (ln, ss):
        df["source_id"] = SOURCE_ID
        df["as_of"] = as_of
    return ln, ss, meta
