"""Check the score against where developers actually built: existing solar plants in the state.

If the score is useful, cells holding operating solar plants should rank well above the state's typical
cell. Reports the plants' score percentile among all scored cells (median, share in the top 30 percent).
This is a sanity check, not proof: plants were sited with land and tariff facts the score does not see.
"""
from __future__ import annotations

import numpy as np


def plant_percentiles(cell_scores: np.ndarray, plant_cell_scores: np.ndarray) -> dict:
    s = np.sort(cell_scores)
    pct = 100.0 * np.searchsorted(s, plant_cell_scores, side="right") / len(s)
    return {"plants": int(len(plant_cell_scores)),
            "median_percentile": round(float(np.median(pct)), 1) if len(pct) else None,
            "share_in_top_30pct": round(float((pct >= 70).mean()), 3) if len(pct) else None,
            "share_excluded": round(float((plant_cell_scores == 0).mean()), 3) if len(pct) else None}
