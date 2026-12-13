import numpy as np

from features.site_score import plant_percentiles, site_score
from layers.site_cells import load

GOOD = {"slope_mean_deg": 1.0, "slope_p90_deg": 3.0, "rel_elev_5km_m": 12.0, "lc_bare": 0.2, "lc_shrub_grass": 0.6,
        "lc_crop": 0.2, "lc_tree": 0.0, "lc_built": 0.0, "lc_water": 0.0, "lc_wetland": 0.0,
        "dist_sub220_km": 3.0, "dist_ctuil_km": 10.0, "ctuil_solar_margin_mw": 300.0}


def test_good_cell_scores_high_and_each_factor_moves_it():
    best = site_score(GOOD)
    assert best["score"] > 95 and not best["excluded"]
    assert site_score({**GOOD, "slope_mean_deg": 8.0})["factors"]["slope"] == 0
    assert site_score({**GOOD, "rel_elev_5km_m": 0.5})["factors"]["low_ground"] == 0
    assert site_score({**GOOD, "rel_elev_5km_m": 3.0})["factors"]["low_ground"] == 0.5
    assert site_score({**GOOD, "dist_sub220_km": 17.5})["factors"]["grid"] == 0.5
    # margin below the plant size: CTUIL factor cut to 0.3
    assert site_score(GOOD, plant_mw=500)["factors"]["ctuil"] == 0.3
    assert site_score({**GOOD, "ctuil_solar_margin_mw": float("nan")})["factors"]["ctuil"] == 0.3


def test_exclusions_give_zero_with_reasons():
    r = site_score({**GOOD, "lc_water": 0.25, "lc_wetland": 0.1})
    assert r["score"] == 0 and r["excluded"] == ["mostly water or wetland"]
    assert site_score({**GOOD, "lc_built": 0.6})["excluded"] == ["mostly built-up"]
    assert site_score({**GOOD, "slope_p90_deg": 25})["excluded"][0].startswith("steep")


def test_weights_change_the_score_and_zero_weights_are_safe():
    c = {**GOOD, "dist_sub220_km": 40.0}
    assert site_score(c, {"grid": 10})["score"] < site_score(c, {"grid": 0})["score"]
    assert site_score(c, {k: 0 for k in ("slope", "low_ground", "land", "grid", "ctuil")})["score"] == 0


def test_percentiles_of_plant_cells():
    cells = np.arange(100, dtype=float)
    r = plant_percentiles(cells, np.array([95.0, 80.0, 10.0]))
    assert r["plants"] == 3 and r["median_percentile"] == 81.0 and r["share_in_top_30pct"] == round(2 / 3, 3)


def test_real_tamil_nadu_cells_score_in_range():
    df = load("tn").head(2000)
    scores = [site_score(r)["score"] for r in df.to_dict("records")]
    assert all(0 <= s <= 100 for s in scores) and max(scores) > 30
