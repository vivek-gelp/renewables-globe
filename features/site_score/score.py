"""Site screening score for one ~1 km cell (version 1.1, Tamil Nadu first).

A screening aid, not a site assessment: it ranks cells on open data so a developer knows where to look.
Each factor is 0 (bad) to 1 (good); the score is their weighted mean times 100. Hard exclusions give 0
with the reason. The browser has the same rule (apps/web/src/site.js), kept equal by
scripts/make_site_fixture.py, so users can change the weights.

Factors (inputs from layers/site_cells):
  slope       mean slope: 1 up to 2 degrees, 0 from 8 degrees
  low_ground  height above the lowest ground within ~5 km: 0 below 1 m (water collects), 1 from 5 m
  land        WorldCover shares valued bare/shrub/grass 1, crop 0.6, tree 0.2, built/water/wetland 0
  grid        distance to a 220 kV+ substation: 1 within 5 km, 0 from 30 km
  ctuil       distance to the nearest CTUIL ISTS substation we can place: 1 within 25 km, 0 from 150 km,
              times 0.3 when its solar-hour margin is below the plant size (or unknown)
Not scored yet: solar resource (licence of the Global Solar Atlas layer to confirm), protected areas.
"""
from __future__ import annotations

import math

DEFAULT_WEIGHTS = {"slope": 3, "low_ground": 3, "land": 2, "grid": 3, "ctuil": 2}
LAND_VALUE = {"lc_bare": 1.0, "lc_shrub_grass": 1.0, "lc_crop": 0.6, "lc_tree": 0.2,
              "lc_built": 0.0, "lc_water": 0.0, "lc_wetland": 0.0}
LIMITS = {"water": 0.3, "built": 0.5, "slope_p90": 20.0}


def _ramp(v: float, good: float, bad: float) -> float:
    """1 at `good` or better, 0 at `bad` or worse, linear between (works for either direction)."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return 0.0
    t = (v - bad) / (good - bad)
    return max(0.0, min(1.0, t))


def exclusions(c: dict) -> list[str]:
    out = []
    if (c.get("lc_water") or 0) + (c.get("lc_wetland") or 0) > LIMITS["water"]:
        out.append("mostly water or wetland")
    if (c.get("lc_built") or 0) > LIMITS["built"]:
        out.append("mostly built-up")
    if (c.get("slope_p90_deg") or 0) > LIMITS["slope_p90"]:
        out.append("steep (slope over 20 degrees in parts)")
    return out


def factors(c: dict, plant_mw: float = 50.0) -> dict:
    margin = c.get("ctuil_solar_margin_mw")
    has_room = margin is not None and not (isinstance(margin, float) and math.isnan(margin)) and margin >= plant_mw
    return {
        "slope": _ramp(c.get("slope_mean_deg"), 2.0, 8.0),
        "low_ground": _ramp(c.get("rel_elev_5km_m"), 5.0, 1.0),
        "land": max(0.0, min(1.0, sum((c.get(k) or 0) * v for k, v in LAND_VALUE.items()))),
        "grid": _ramp(c.get("dist_sub220_km"), 5.0, 30.0),
        "ctuil": _ramp(c.get("dist_ctuil_km"), 25.0, 150.0) * (1.0 if has_room else 0.3),
    }


def site_score(c: dict, weights: dict | None = None, plant_mw: float = 50.0) -> dict:
    w = {**DEFAULT_WEIGHTS, **(weights or {})}
    f = factors(c, plant_mw)
    ex = exclusions(c)
    total = sum(max(0.0, w[k]) for k in f)
    score = 0.0 if ex or total == 0 else 100.0 * sum(max(0.0, w[k]) * f[k] for k in f) / total
    return {"score": round(score, 1), "factors": {k: round(v, 3) for k, v in f.items()}, "excluded": ex}
