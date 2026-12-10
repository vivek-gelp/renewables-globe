"""Generic wind farm power curve on hub-height wind speed. Method 'nwp-v1'.

Hub height wind is taken from the model's 100 m wind (ECMWF 100u/100v). A single normalised curve
for a modern ~3 MW onshore turbine; farm losses (wake, availability, electrical) at 12 percent.
Swap in per-farm curves when turbine models are known.
"""
from __future__ import annotations

import numpy as np

CUT_IN = 3.0
RATED = 12.0
CUT_OUT = 25.0
FARM_LOSS = 0.12


def normalised_power(ws: np.ndarray) -> np.ndarray:
    ws = np.asarray(ws, dtype=float)
    p = np.where((ws >= CUT_IN) & (ws < RATED), ((ws ** 3 - CUT_IN ** 3) / (RATED ** 3 - CUT_IN ** 3)), 0.0)
    p = np.where((ws >= RATED) & (ws <= CUT_OUT), 1.0, p)
    return np.clip(p, 0.0, 1.0)


def wind_output_mw(capacity_mw: np.ndarray, ws_100m: np.ndarray) -> np.ndarray:
    return np.asarray(capacity_mw, dtype=float) * normalised_power(ws_100m) * (1 - FARM_LOSS)
