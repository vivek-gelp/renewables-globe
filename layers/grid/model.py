"""Grid layer: OSM lines and substations -> compact GeoJSON for the globe.

Lines are simplified (Douglas-Peucker, about 100 m) and rounded to 4 decimals so India's 220 kV+
network stays a few MB. Every feature keeps its source and as-of date.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SIMPLIFY_DEG = 0.001  # ~100 m; invisible at the zoom levels the globe uses for lines


def simplify(coords: list[list[float]], tol: float = SIMPLIFY_DEG) -> list[list[float]]:
    """Douglas-Peucker on [lon, lat] pairs; keeps both end points."""
    if len(coords) < 3:
        return coords
    pts = np.asarray(coords, dtype=float)
    keep = np.zeros(len(pts), dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        if j <= i + 1:
            continue
        a, b = pts[i], pts[j]
        seg = pts[i + 1:j]
        d = b - a
        n = np.hypot(*d)
        rel = seg - a
        dist = np.abs(d[0] * rel[:, 1] - d[1] * rel[:, 0]) / n if n else np.hypot(rel[:, 0], rel[:, 1])
        k = int(np.argmax(dist))
        if dist[k] > tol:
            m = i + 1 + k
            keep[m] = True
            stack += [(i, m), (m, j)]
    return pts[keep].tolist()


def _props(row: dict, cols: list[str]) -> dict:
    out = {}
    for c in cols:
        v = row.get(c)
        if isinstance(v, float) and np.isnan(v):
            v = None
        out[c] = str(v) if c == "as_of" and v is not None else v
    return out


def lines_geojson(lines: pd.DataFrame, decimals: int = 4) -> dict:
    cols = ["line_id", "osm_id", "name", "operator", "voltage_kv", "circuits", "source_id", "as_of"]
    feats = []
    for r in lines.to_dict("records"):
        c = [[round(x, decimals), round(y, decimals)] for x, y in simplify(r["coords"])]
        feats.append({"type": "Feature", "geometry": {"type": "LineString", "coordinates": c}, "properties": _props(r, cols)})
    return {"type": "FeatureCollection", "features": feats}


def substations_geojson(subs: pd.DataFrame, decimals: int = 4) -> dict:
    cols = [c for c in ["substation_id", "osm_id", "name", "operator", "max_kv", "voltages", "ctuil_name",
                        "match_method", "source_id", "as_of"] if c in subs.columns or c == "voltages"]
    feats = []
    for r in subs.to_dict("records"):
        r = {**r, "voltages": "/".join(str(v) for v in sorted(set(r["voltage_kv"]), reverse=True))}
        feats.append({"type": "Feature",
                      "geometry": {"type": "Point", "coordinates": [round(r["lon"], decimals), round(r["lat"], decimals)]},
                      "properties": _props(r, cols)})
    return {"type": "FeatureCollection", "features": feats}


def keep_inside(lines: pd.DataFrame, subs: pd.DataFrame, inside) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Keep substations inside the outline and lines with at least one vertex inside. `inside(lat, lon)` -> bool array."""
    s = subs[inside(subs["lat"], subs["lon"])] if len(subs) else subs
    if not len(lines):
        return lines, s.reset_index(drop=True)
    owner = np.repeat(np.arange(len(lines)), lines["coords"].map(len).to_numpy())
    pts = np.concatenate([np.asarray(c, dtype=float) for c in lines["coords"]])
    hit = np.zeros(len(lines), dtype=bool)
    np.logical_or.at(hit, owner, inside(pts[:, 1], pts[:, 0]))
    return lines[hit].reset_index(drop=True), s.reset_index(drop=True)


EXCLUSIONS = Path(__file__).parent / "exclusions.csv"


def drop_foreign(lines: pd.DataFrame, subs: pd.DataFrame, in_foreign, exclusions: pd.DataFrame | None = None):
    """Hide grid that is not India's although it lies inside India's outline (PoK, Aksai Chin).

    Two rules, both needed: any line with a vertex in `in_foreign(lat, lon)` (Pakistan or China proper) is
    dropped, and a reviewed list (exclusions.csv) catches stations and short lines wholly inside PoK or
    Aksai Chin. Hidden, never relabelled. Returns (lines, subs, report).
    """
    ex = pd.read_csv(EXCLUSIONS) if exclusions is None else exclusions
    ex_ids = set(ex["osm_id"])
    foreign = np.zeros(len(lines), dtype=bool)
    if len(lines):
        owner = np.repeat(np.arange(len(lines)), lines["coords"].map(len).to_numpy())
        pts = np.concatenate([np.asarray(c, dtype=float) for c in lines["coords"]])
        np.logical_or.at(foreign, owner, in_foreign(pts[:, 1], pts[:, 0]))
    drop_l = foreign | lines["osm_id"].isin(ex_ids).to_numpy()
    drop_s = subs["osm_id"].isin(ex_ids).to_numpy()
    report = {"count": int(drop_l.sum() + drop_s.sum()), "lines": int(drop_l.sum()), "substations": int(drop_s.sum()),
              "by_rule": int(foreign.sum()), "osm_ids": sorted(lines.loc[drop_l, "osm_id"].tolist() + subs.loc[drop_s, "osm_id"].tolist()),
              "reason": "inside India's outline but part of Pakistan's or China's grid (PoK, Aksai Chin)"}
    return lines[~drop_l].reset_index(drop=True), subs[~drop_s].reset_index(drop=True), report
