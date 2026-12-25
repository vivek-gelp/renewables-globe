"""Job: OSM world power network -> grid_world_<date>_<hash>.pmtiles (vector tiles) + grid_world_meta.json.

    python -m services.jobs.build_grid_world --osm out/grid_world

    python -m services.jobs.build_grid_world --publish --out apps/web/public/data      # every deploy: copy the committed tiles

The first form is run by hand after `services/research/grid_world_spike` has fetched an extract; needs tippecanoe on the PATH.
India is drawn from its own files, so everything inside India's point-of-view outline is cut here, and the
features `build_grid` hides (PoK, Aksai Chin) are never added back. Hidden countries (Russia) are cut too.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

from data.sources import osm_power
from layers.grid import (
    BACKBONE_KV,
    cut_inside,
    densify,
    drop_foreign,
    keep_inside,
    length_by_country,
    line_features,
    substation_features,
)
from services.jobs.build_globe import HIDDEN_COUNTRIES
from services.jobs.india_boundary import bounds, country_list, inside_country, inside_india

MAX_ZOOM = 8  # ~40 m per tile unit; the map draws z8 tiles at every closer zoom
TILES_DIR = Path(__file__).parents[3] / "layers/grid/world_tiles"  # committed, copied to the site on every deploy
INDIA_EXTRACT = Path(__file__).parents[3] / "data/sources/osm_power/cleaned"


def _codes(lat: np.ndarray, lon: np.ndarray) -> np.ndarray:
    out = np.full(lat.shape, "", dtype="<U3")
    for iso3 in country_list():
        left = np.flatnonzero(out == "")
        out[left[inside_country(iso3, lat[left], lon[left])]] = iso3
    return out


def country_codes(lat, lon) -> np.ndarray:
    """ISO3 code of the outline each point falls in; "" at sea.

    The outlines are coarse at the coast (Abu Dhabi city falls outside), so a point outside every outline takes
    the country found within 0.15 degrees (~15 km). Used for the counts per country only, never for cutting.
    """
    lat, lon = np.asarray(lat, dtype=float), np.asarray(lon, dtype=float)
    out = _codes(lat, lon)
    for dy, dx in ((0, 0.15), (0, -0.15), (0.15, 0), (-0.15, 0), (0.1, 0.1), (0.1, -0.1), (-0.1, 0.1), (-0.1, -0.1)):
        left = np.flatnonzero(out == "")
        out[left] = _codes(lat[left] + dy, lon[left] + dx)
    return out


@lru_cache(maxsize=1)
def india_ids() -> tuple[set[str], set[str]]:
    """OSM ids the India layer draws, and the ones it hides (Pakistan's and China's grid inside India's outline)."""
    files = sorted(INDIA_EXTRACT.glob("osm_power_india_*.json.gz"))
    lines, subs, _ = osm_power.load(files[-1])
    lines, subs = keep_inside(lines, subs, inside_india)
    kept_l, kept_s, hidden = drop_foreign(lines, subs, lambda a, o: inside_country("PAK", a, o) | inside_country("CHN", a, o))
    return set(kept_l["osm_id"]) | set(kept_s["osm_id"]), set(hidden["osm_ids"])


def not_drawn(iso3: str, lat, lon) -> np.ndarray:
    """Points the world layer must not show for this country.

    India: inside its outline, the same test the India layer uses, so between them the two layers draw everything
    (Kudankulam, Trombay and other coastal stations fall just outside the coarse outline and come from here).
    A hidden country: also the coast and ports that its coarse outline misses.
    """
    return inside_country(iso3, lat, lon) if iso3 == "IND" else country_codes(lat, lon) == iso3


def _around(iso3: str, pad: float = 0.2) -> tuple[float, float, float, float]:
    s, w, n, e = bounds(iso3)
    return s - pad, w - pad, n + pad, e + pad


def cut_hidden(lines, subs):
    """Cut every hidden country's grid. Also run before an extract is stored (services/research/grid_world_spike)."""
    report = {}
    for iso3 in sorted(HIDDEN_COUNTRIES):
        lines, cut = cut_inside(lines, lambda a, o, c=iso3: not_drawn(c, a, o), _around(iso3))
        gone = not_drawn(iso3, subs["lat"], subs["lon"])
        subs = subs[~gone]
        report[iso3] = {**cut, "substations": int(gone.sum())}
    return lines, subs, report


def prepare(lines, subs):
    """Everything the India layer does not draw, less the hidden countries. Returns (lines, substations, report)."""
    drawn, hidden = india_ids()
    n_l, n_s = len(lines), len(subs)
    lines = lines[~lines["osm_id"].isin(drawn | hidden)]
    subs = subs[~subs["osm_id"].isin(drawn | hidden)]
    report = {"in_india_layer": n_l - len(lines) + n_s - len(subs), "hidden_with_india_layer": len(hidden)}
    lines, cut = cut_inside(lines, lambda a, o: not_drawn("IND", a, o), bounds("IND"))
    gone = not_drawn("IND", subs["lat"], subs["lon"])
    lines, subs, hidden_cut = cut_hidden(lines, subs[~gone])
    report["cut"] = {"IND": {**cut, "substations": int(gone.sum())}, **hidden_cut}
    return lines.reset_index(drop=True), subs.reset_index(drop=True), report


def check_borders(lines, subs) -> None:
    """Stop if anything is still drawn inside India or a hidden country."""
    pts = np.concatenate([densify(c, 0.05) for c in lines["coords"]] + [subs[["lon", "lat"]].to_numpy(dtype=float)])
    for iso3 in ["IND", *sorted(HIDDEN_COUNTRIES)]:
        n = int(not_drawn(iso3, pts[:, 1], pts[:, 0]).sum())
        if n:
            raise RuntimeError(f"{n} points of the world grid are inside {iso3}; not publishing")


def tiles(lines, subs, dest: Path) -> None:
    exe = shutil.which("tippecanoe")
    if not exe:
        raise RuntimeError("tippecanoe is not installed (pip install tippecanoe, or apt install tippecanoe)")
    with tempfile.TemporaryDirectory() as tmp:
        parts = {"lines": line_features(lines), "substations": substation_features(subs)}
        args = []
        for name, feats in parts.items():
            f = Path(tmp) / f"{name}.geojsonl"
            f.write_text("\n".join(feats))
            args += ["-L", f"{name}:{f}"]
        subprocess.run([exe, "-o", str(dest), "--force", "-Z0", f"-z{MAX_ZOOM}", "--quiet", "--read-parallel",
                        # nothing is dropped to fit a tile: a missing line would read as a gap in the grid
                        "--no-feature-limit", "--no-tile-size-limit", "--drop-rate=1",
                        # lines with the same voltage are joined into one feature, which is most of the saving
                        "--coalesce", "--reorder", "--simplification=4", "--simplification-at-maximum-zoom=1",
                        "--name=World power grid 220 kV and above", "--attribution=(c) OpenStreetMap contributors (ODbL)", *args], check=True)


def with_grid(countries: dict[str, dict]) -> int:
    """Countries and territories other than India with a grid on this layer: 20 km of line or one substation.

    Less than that is a neighbour's line clipping a coarse outline.
    """
    return sum(r["substations"] > 0 or sum(r.values()) >= 20 for c, r in countries.items() if c != "IND" and c not in HIDDEN_COUNTRIES)


def build(osm: str, out: str, min_lines: int = osm_power.MIN_WORLD_LINES, min_subs: int = osm_power.MIN_WORLD_SUBS) -> dict:
    files = sorted(Path(osm).glob("osm_power_world_*.jsonl.gz"))
    if not files:
        raise FileNotFoundError(f"no osm_power_world_*.jsonl.gz in {osm}")
    lines, subs, meta = osm_power.load_world(files[-1])
    osm_power.check_counts(lines, subs, min_lines, min_subs)
    lines, subs, report = prepare(lines, subs)
    check_borders(lines, subs)
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp = out_dir / "grid_world.pmtiles"
    tiles(lines, subs, tmp)
    digest = hashlib.sha256(tmp.read_bytes()).hexdigest()
    # date and content in the name, so a browser may keep the file for good
    dest = tmp.rename(out_dir / f"grid_world_{lines['as_of'].iloc[0]:%Y%m%d}_{digest[:8]}.pmtiles")
    km = length_by_country(lines, country_codes)
    n_subs = {}
    for c in country_codes(subs["lat"], subs["lon"]):
        n_subs[c] = n_subs.get(c, 0) + 1
    countries = {c: {**{k: round(float(v)) for k, v in r.items()}, "substations": n_subs.get(c, 0)} for c, r in km.to_dict("index").items() if c}
    doc = {"built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "source": osm_power.SOURCE,
           "as_of": str(lines["as_of"].iloc[0]), "fetched_at": meta["fetched_at"], "min_kv": osm_power.MIN_KV, "backbone_kv": BACKBONE_KV,
           "lines": int(lines["osm_id"].nunique()), "cables": int(lines.loc[lines["kind"] == "cable", "osm_id"].nunique()),
           "substations": len(subs), "route_km": round(float(km.to_numpy().sum())),
           "countries_with_grid": with_grid(countries),
           "hidden_countries": sorted(HIDDEN_COUNTRIES), "report": report, "countries": countries,
           "tiles": {"file": dest.name, "bytes": dest.stat().st_size, "max_zoom": MAX_ZOOM, "sha256": digest},
           "extract": {"file": files[-1].name, "sha256": meta["sha256"], "osm_base": meta["osm_base"]}}
    (out_dir / "grid_world_meta.json").write_text(json.dumps(doc, indent=1))
    return doc


def publish(out: str, tiles_dir: str | Path = TILES_DIR) -> dict:
    """Copy the committed tiles and their meta file to the served folder, after checking the tiles' sha256."""
    meta = json.loads((Path(tiles_dir) / "grid_world_meta.json").read_text())
    src = Path(tiles_dir) / meta["tiles"]["file"]
    if hashlib.sha256(src.read_bytes()).hexdigest() != meta["tiles"]["sha256"]:
        raise RuntimeError(f"{src.name}: sha256 does not match grid_world_meta.json")
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("grid_world_*.pmtiles"):
        old.unlink()
    shutil.copy(src, out_dir / src.name)
    # the page needs the counts, not the audit trail
    served = {k: v for k, v in meta.items() if k not in ("report", "countries", "extract")}
    (out_dir / "grid_world_meta.json").write_text(json.dumps(served, separators=(",", ":")))
    return served


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--osm", default="out/grid_world", help="folder with the packed extract")
    ap.add_argument("--out", default=str(TILES_DIR), help="where the tiles are written, or served from with --publish")
    ap.add_argument("--publish", action="store_true", help="only copy the committed tiles to --out (every deploy)")
    a = ap.parse_args()
    if a.publish:
        print(json.dumps(publish(a.out)["tiles"]))
        return
    doc = build(a.osm, a.out)
    print(json.dumps({k: v for k, v in doc.items() if k not in ("source", "countries")}, indent=1))


if __name__ == "__main__":
    main()
