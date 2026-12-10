"""India point-of-view outline for build jobs: point-in-polygon on the same file the map draws."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

# The India point-of-view outline the map draws (apps/web/src/data/README.md). A plant inside it that the
# source codes to another country (GEM puts some PoK and Aksai Chin plants in PAK/CHN) is not served: it would
# show a plant labelled Pakistan or China inside India. Hidden, not relabelled, so the source is not misstated.
INDIA_BOUNDARY = Path(__file__).parents[2] / "apps/web/src/data/countries_ne_ind.json"


@lru_cache(maxsize=8)
def _rings(iso3: str) -> tuple[np.ndarray, ...]:
    doc = json.loads(INDIA_BOUNDARY.read_text())
    geom = next(f["geometry"] for f in doc["features"] if f["properties"].get("iso3") == iso3)
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return tuple(np.asarray(ring, dtype=float) for poly in polys for ring in poly)


def inside_india(lat, lon) -> np.ndarray:
    """True where (lat, lon) is inside the India point-of-view outline (even-odd rule over all rings)."""
    return inside_country("IND", lat, lon)


def inside_country(iso3: str, lat, lon) -> np.ndarray:
    """Same test for any country of that file (India point of view, so PAK and CHN exclude PoK and Aksai Chin)."""
    y, x = np.asarray(lat, dtype=float), np.asarray(lon, dtype=float)
    inside = np.zeros(x.shape, dtype=bool)
    for ring in _rings(iso3):
        # only points inside the ring's bounding box can be inside the ring
        box = (x >= ring[:, 0].min()) & (x <= ring[:, 0].max()) & (y >= ring[:, 1].min()) & (y <= ring[:, 1].max())
        if not box.any():
            continue
        bx, by = x[box], y[box]
        flip = np.zeros(bx.shape, dtype=bool)
        x1, y1 = ring[:-1, 0], ring[:-1, 1]
        x2, y2 = ring[1:, 0], ring[1:, 1]
        for a, b, c, d in zip(x1, y1, x2, y2, strict=True):
            if b == d:
                continue
            crosses = (b > by) != (d > by)
            xc = a + (by - b) * (c - a) / (d - b)
            flip ^= crosses & (bx < xc)
        inside[box] ^= flip
    return inside
