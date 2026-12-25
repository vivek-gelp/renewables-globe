"""World grid: cut out what must not be drawn, count what is there per country, and write features for the tile builder.

India is drawn from its own files (`services/jobs/build_grid`), so anything inside India's outline is cut here.
"""
from __future__ import annotations

import json
from collections.abc import Callable, Iterable

import numpy as np
import pandas as pd

from .model import simplify

STEP_DEG = 0.01  # ~1 km: spacing of the extra points used to find where a line crosses an outline
BACKBONE_KV = 330  # drawn from the whole-globe view; 220-329 kV joins at REGIONAL_ZOOM
REGIONAL_ZOOM = 4
SUB_ZOOM = {True: 5, False: 6}  # substations: backbone first, then the rest


def densify(coords: list[list[float]], step: float = STEP_DEG) -> np.ndarray:
    """Add points along each segment so no gap is longer than `step` degrees."""
    p = np.asarray(coords, dtype=float)
    out = [p[:1]]
    for a, b in zip(p[:-1], p[1:], strict=True):
        n = max(1, int(np.ceil(np.abs(b - a).max() / step)))
        out.append(a + (b - a) * (np.arange(1, n + 1) / n)[:, None])
    return np.concatenate(out)


def cut_inside(lines: pd.DataFrame, inside: Callable, bounds: tuple[float, float, float, float]) -> tuple[pd.DataFrame, dict]:
    """Cut the part of every line where `inside(lat, lon)` is true. A line that leaves and returns becomes several rows.

    `bounds` (south, west, north, east) of the outline skips lines that cannot touch it.
    """
    s, w, n, e = bounds
    dens, idx = [], []
    for i, c in enumerate(lines["coords"]):
        a = np.asarray(c, dtype=float)
        if a[:, 0].max() >= w and a[:, 0].min() <= e and a[:, 1].max() >= s and a[:, 1].min() <= n:
            dens.append(densify(c))
            idx.append(i)
    if not dens:
        return lines.reset_index(drop=True), {"removed": 0, "cut": 0}
    pts = np.concatenate(dens)
    hit = inside(pts[:, 1], pts[:, 0])
    ends = np.cumsum([len(d) for d in dens])
    rows, drop, removed, cut = [], [], 0, 0
    for i, d, h in zip(idx, dens, np.split(hit, ends[:-1]), strict=True):
        if not h.any():
            continue
        drop.append(i)
        edges = np.flatnonzero(np.diff(np.concatenate([[True], h, [True]]).astype(int)))
        runs = [(a, b) for a, b in zip(edges[::2], edges[1::2], strict=True) if b - a >= 2]
        if runs:
            cut += 1
        else:
            removed += 1
        rec = lines.iloc[i].to_dict()
        rows += [{**rec, "coords": simplify(d[a:b].tolist(), 1e-4)} for a, b in runs]
    kept = lines.drop(index=lines.index[drop])
    if rows:
        kept = pd.concat([kept, pd.DataFrame(rows)])
    return kept.reset_index(drop=True), {"removed": removed, "cut": cut}


def length_by_country(lines: pd.DataFrame, country_of: Callable) -> pd.DataFrame:
    """Route length in km per country and voltage class. `country_of(lat, lon)` -> array of codes ("" at sea)."""
    segs = []
    for i, c in enumerate(lines["coords"]):
        p = densify(c, 0.25)
        d = np.diff(p, axis=0)
        mid = (p[:-1] + p[1:]) / 2
        km = 111.195 * np.hypot(d[:, 1], d[:, 0] * np.cos(np.radians(mid[:, 1])))
        segs.append(np.column_stack([np.full(len(km), i), mid, km]))
    a = np.concatenate(segs)
    kv = lines["voltage_kv"].to_numpy()[a[:, 0].astype(int)]
    df = pd.DataFrame({"country": country_of(a[:, 2], a[:, 1]), "km": a[:, 3],
                       "kv_class": np.select([kv >= 600, kv >= BACKBONE_KV], ["600+", "330-599"], "220-329")})
    return df.pivot_table(index="country", columns="kv_class", values="km", aggfunc="sum", fill_value=0.0)


def _feature(geometry: dict, props: dict, minzoom: int) -> str:
    props = {k: v for k, v in props.items() if v is not None and v == v and v != ""}
    return json.dumps({"type": "Feature", "tippecanoe": {"minzoom": minzoom}, "properties": props, "geometry": geometry},
                      separators=(",", ":"), ensure_ascii=False)


def line_features(lines: pd.DataFrame) -> Iterable[str]:
    """One GeoJSON feature per line, with only what the map draws by: voltage, and whether it is a cable."""
    for kv, kind, coords in zip(lines["voltage_kv"], lines["kind"], lines["coords"], strict=True):
        yield _feature({"type": "LineString", "coordinates": [[round(x, 5), round(y, 5)] for x, y in coords]},
                       {"voltage_kv": int(kv), "cable": 1 if kind == "cable" else None}, 0 if kv >= BACKBONE_KV else REGIONAL_ZOOM)


def substation_features(subs: pd.DataFrame) -> Iterable[str]:
    for r in subs.itertuples(index=False):
        yield _feature({"type": "Point", "coordinates": [round(r.lon, 5), round(r.lat, 5)]},
                       {"osm_id": r.osm_id, "name": r.name, "operator": r.operator, "max_kv": int(r.max_kv),
                        "voltages": "/".join(str(v) for v in sorted(set(r.voltage_kv), reverse=True))}, SUB_ZOOM[r.max_kv >= BACKBONE_KV])
