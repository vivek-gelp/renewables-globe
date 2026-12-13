import json

import numpy as np
import pandas as pd
import pytest

from services.jobs.build_site.job import COLUMNS, nearest_ctuil, quantize


def test_quantize_round_trips_within_half_a_step_and_clamps():
    v = np.array([0.0, 1.23, 7.77, np.nan, -3.0, 999.0])
    q = quantize(v, "u1", 10)
    assert q.dtype == np.dtype("<u1")
    assert list(q[:3] / 10) == [0.0, 1.2, 7.8]
    assert q[3] == 0 and q[4] == 0 and q[5] == 255  # NaN -> 0, below 0 -> 0, above range -> 255


def test_columns_fit_their_dtype_for_real_ranges():
    hi = {"u1": 255, "u2": 65535}
    # largest real values in Tamil Nadu: 1,900 m peaks, 60 deg slopes, 120 km to a 220 kV station
    worst = {"elev_m": 2700, "slope_mean_deg": 25.5, "slope_p90_deg": 63.75, "rel_elev_5km_m": 63.75,
             "dist_sub220_km": 127.5, "dist_ctuil_km": 255}
    for name, dtype, scale in COLUMNS:
        if name in worst:
            assert worst[name] * scale <= hi[dtype], name


def _files(tmp_path):
    grid = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [78.0, 11.0]}, "properties": {"ctuil_name": "Karur PS"}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [79.0, 10.0]}, "properties": {"ctuil_name": "Pugalur"}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [77.0, 9.0]}, "properties": {"ctuil_name": "Old SS"}},
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [77.5, 9.5]}, "properties": {}}]}
    readiness = {"substations": [
        {"name": "Karur PS", "in_latest": True, "solar": {"margin_mw": 120.0}},
        {"name": "Pugalur", "in_latest": True, "solar": None},
        {"name": "Old SS", "in_latest": False, "solar": {"margin_mw": 900.0}}]}
    g, r = tmp_path / "grid.geojson", tmp_path / "readiness.json"
    g.write_text(json.dumps(grid))
    r.write_text(json.dumps(readiness))
    return g, r


def test_nearest_ctuil_uses_only_linked_stations_in_the_latest_declaration(tmp_path):
    g, r = _files(tmp_path)
    df = pd.DataFrame({"lon": [78.0, 78.9, 77.0], "lat": [11.0, 10.1, 9.0]})
    names, margin = nearest_ctuil(df, g, r)
    assert names == ["Karur PS", "Pugalur"]  # Old SS is not in the latest declaration
    assert [names[i] for i in df["ctuil"]] == ["Karur PS", "Pugalur", "Pugalur"]
    assert df["dist_ctuil_km"].iloc[0] == pytest.approx(0.0)
    assert 10 < df["dist_ctuil_km"].iloc[1] < 20
    assert df["ctuil_solar_margin_mw"].iloc[0] == 120.0
    assert pd.isna(df["ctuil_solar_margin_mw"].iloc[1])  # unknown margin stays unknown, never 0
    assert margin["Pugalur"] is None


def test_nearest_ctuil_stops_when_nothing_is_linked(tmp_path):
    g, r = _files(tmp_path)
    r.write_text(json.dumps({"substations": []}))
    with pytest.raises(ValueError):
        nearest_ctuil(pd.DataFrame({"lon": [78.0], "lat": [11.0]}), g, r)
