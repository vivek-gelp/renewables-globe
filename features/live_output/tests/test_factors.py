import datetime as dt

import numpy as np
import pandas as pd
import pytest

from features.live_output import NONE, estimate, estimate_from_factors, served_rows, weather_factors
from features.live_output import wind as _wind  # test-only access to the curve
from layers.weather import IfsRun

RUN = dt.datetime(2026, 6, 21, 0, tzinfo=dt.UTC)
STEPS = np.arange(0, 25, 3)
LATS = np.arange(-90.0, 90.1, 1.0)
LONS = np.arange(-180.0, 180.0, 1.0)

PLANTS = pd.DataFrame({
    "plant_id": ["bhadla", "hydro", "jaisalmer_wind", "night_solar", "zero_cap"],
    "technology": ["solar", "hydro", "wind", "solar", "solar"],
    "capacity_ac_mw": [1000.0, 500.0, 300.0, 50.0, 0.0],
    "lat": [27.54, 30.0, 26.9, 40.0, 27.0],
    "lon": [71.91, 78.0, 70.9, -100.0, 72.0],
    "country_code": ["IND", "IND", "IND", "USA", "IND"],
})


def run_with(ghi_value: float, ws_value: float) -> IfsRun:
    n = len(STEPS)
    shape = (len(LATS), len(LONS))
    return IfsRun(RUN, STEPS, LATS, LONS, np.full((n - 1, *shape), ghi_value, np.float32),
                  np.full((n, *shape), 25.0, np.float32), np.full((n, *shape), ws_value, np.float32))


def test_rows_are_solar_and_wind_with_capacity_in_order():
    assert served_rows(PLANTS)["plant_id"].tolist() == ["bhadla", "jaisalmer_wind", "night_solar"]


def test_factor_encoding():
    f = weather_factors(PLANTS, run_with(ghi_value=0.0, ws_value=8.0))
    assert f.shape == (3, len(STEPS)) and f.dtype == np.uint8
    assert (f[1] == 80).all()                       # wind: 8 m/s * 10
    assert f[0, 0] == NONE                          # no interval ends at step 0
    # Bhadla, interval 03-06 UTC (08:30-11:30 local) is daylight: model GHI 0 -> kt 0
    assert f[0, 2] == 0
    # Bhadla at 18-21 UTC is night -> no factor; the US plant at 03-06 UTC is night too
    assert f[0, 7] == NONE and f[2, 2] == NONE


def test_kt_capped():
    f = weather_factors(PLANTS, run_with(ghi_value=5000.0, ws_value=0.0))
    assert f[0, 2] == 250


def test_estimate_from_factors_matches_clearsky_times_kt_and_wind_curve():
    run = run_with(ghi_value=0.0, ws_value=8.0)
    f = weather_factors(PLANTS, run)
    f[0, 2] = 100  # kt 0.5 for the interval 03-06 UTC
    t = RUN + dt.timedelta(hours=5)
    got = estimate_from_factors(PLANTS, t, RUN, STEPS, f).set_index("plant_id")["est_mw"]
    cs = estimate(PLANTS, t).set_index("plant_id")["est_mw"]
    assert got["bhadla"] == pytest.approx(0.5 * cs["bhadla"], rel=1e-9)
    assert got["jaisalmer_wind"] == pytest.approx(float(_wind.wind_output_mw(np.array([300.0]), np.array([8.0]))[0]))


def test_wind_interpolates_between_steps():
    f = weather_factors(PLANTS, run_with(ghi_value=0.0, ws_value=0.0))
    f[1, 1], f[1, 2] = 60, 120  # 6 m/s at 03 UTC, 12 m/s at 06 UTC
    got = estimate_from_factors(PLANTS, RUN + dt.timedelta(hours=4), RUN, STEPS, f).set_index("plant_id")["est_mw"]
    assert got["jaisalmer_wind"] == pytest.approx(float(_wind.wind_output_mw(np.array([300.0]), np.array([8.0]))[0]))


def test_outside_forecast_window_gives_no_estimate():
    f = weather_factors(PLANTS, run_with(0.0, 8.0))
    got = estimate_from_factors(PLANTS, RUN + dt.timedelta(hours=30), RUN, STEPS, f)
    assert got["est_mw"].isna().all()


def test_stale_run_gives_no_estimate():
    steps = np.arange(0, 49, 3)
    n = len(steps)
    shape = (len(LATS), len(LONS))
    run = IfsRun(RUN, steps, LATS, LONS, np.zeros((n - 1, *shape), np.float32), np.zeros((n, *shape), np.float32),
                 np.full((n, *shape), 8.0, np.float32))
    f = weather_factors(PLANTS, run)
    assert estimate_from_factors(PLANTS, RUN + dt.timedelta(hours=29), RUN, steps, f)["est_mw"].notna().any()
    assert estimate_from_factors(PLANTS, RUN + dt.timedelta(hours=31), RUN, steps, f)["est_mw"].isna().all()


def test_real_rajasthan_run_gives_plausible_clearness_and_wind():
    """10 Dec 2026 06 UTC IFS run, Rajasthan cut (layers/weather/samples). A clear winter day."""
    from pathlib import Path

    from layers.weather import load_npz

    r = load_npz(Path(__file__).parents[3] / "layers" / "weather" / "samples" / "ifs_rajasthan_2026121006.npz")
    p = pd.DataFrame({"plant_id": ["bhadla", "jaisalmer"], "technology": ["solar", "wind"],
                      "capacity_ac_mw": [2245.0, 300.0], "lat": [27.54, 26.9], "lon": [71.91, 70.9]})
    f = weather_factors(p, r)
    midday = list(r.steps_h).index(3)          # interval 06-09 UTC = 11:30-14:30 IST
    assert 0.6 < f[0, midday] / 200 < 1.1
    assert f[0, list(r.steps_h).index(15)] == NONE   # night
    assert (f[1] != NONE).all() and f[1].max() < 120  # 100 m wind under 12 m/s all day
