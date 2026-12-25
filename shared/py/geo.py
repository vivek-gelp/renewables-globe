"""Line helpers used by sources and layers: Douglas-Peucker simplification and Google-style polyline text."""
from __future__ import annotations

import numpy as np


def simplify(coords: list[list[float]], tol: float) -> list[list[float]]:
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


def encode_line(coords: list[list[float]], decimals: int = 5) -> str:
    """[[lon, lat], ...] -> polyline text (difference coded, 5 decimals = ~1 m). About a tenth of the JSON size."""
    f, out, px, py = 10 ** decimals, [], 0, 0
    for lon, lat in coords:
        x, y = round(lon * f), round(lat * f)
        for d in (y - py, x - px):
            v = ~(d << 1) if d < 0 else d << 1
            while v >= 0x20:
                out.append(chr((0x20 | (v & 0x1F)) + 63))
                v >>= 5
            out.append(chr(v + 63))
        px, py = x, y
    return "".join(out)


def decode_line(text: str, decimals: int = 5) -> list[list[float]]:
    """Inverse of `encode_line`."""
    f, vals, v, shift = 10 ** decimals, [], 0, 0
    for ch in text:
        c = ord(ch) - 63
        v |= (c & 0x1F) << shift
        shift += 5
        if c < 0x20:
            vals.append(~(v >> 1) if v & 1 else v >> 1)
            v = shift = 0
    lat = np.cumsum(vals[0::2]) / f
    lon = np.cumsum(vals[1::2]) / f
    return [[float(x), float(y)] for x, y in zip(np.round(lon, decimals), np.round(lat, decimals), strict=True)]
