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


@lru_cache(maxsize=1)
def _india_rings() -> tuple[np.ndarray, ...]:
    doc = json.loads(INDIA_BOUNDARY.read_text())
    geom = next(f["geometry"] for f in doc["features"] if f["properties"].get("iso3") == "IND")
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    return tuple(np.asarray(ring, dtype=float) for poly in polys for ring in poly)


def inside_india(lat, lon) -> np.ndarray:
    """True where (lat, lon) is inside the India point-of-view outline (even-odd rule over all rings)."""
    y, x = np.asarray(lat, dtype=float), np.asarray(lon, dtype=float)
    inside = np.zeros(x.shape, dtype=bool)
    for ring in _india_rings():
        x1, y1 = ring[:-1, 0], ring[:-1, 1]
        x2, y2 = ring[1:, 0], ring[1:, 1]
        for a, b, c, d in zip(x1, y1, x2, y2, strict=True):
            if b == d:
                continue
            crosses = (b > y) != (d > y)
            xc = a + (y - b) * (c - a) / (d - b)
            inside ^= crosses & (x < xc)
    return inside
