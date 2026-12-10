import datetime as dt

import numpy as np
import pandas as pd
import pytest

from features.live_output import WeatherGrid, estimate, solar, wind

UTC = dt.UTC


def ts(*a):
    return dt.datetime(*a, tzinfo=UTC).timestamp()


def test_zenith_equator_equinox_noon():
    # 20 Mar 2026 ~12:07 UTC is solar noon at 0,0 (equation of time about -7.5 min)
    z = solar.solar_zenith(np.array([0.0]), np.array([0.0]), ts(2026, 3, 20, 12, 7))
    assert z[0] < 1.5


def test_zenith_jaipur_june_noon():
    # Jaipur 26.92N 75.82E: solar noon ~ 06:59 UTC on 21 Jun, zenith ~ 26.92 - 23.44 = 3.5 deg
    z = solar.solar_zenith(np.array([26.92]), np.array([75.82]), ts(2026, 6, 21, 6, 59))
    assert abs(z[0] - 3.5) < 0.5


def test_night_is_zero():
    z = solar.solar_zenith(np.array([26.92]), np.array([75.82]), ts(2026, 6, 21, 20, 0))
    assert solar.clearsky_ghi(z)[0] == 0.0


def test_clearsky_overhead():
    assert solar.clearsky_ghi(np.array([0.0]))[0] == pytest.approx(1037, abs=2)


def test_pv_clips_at_ac_capacity_and_cold_beats_hot():
    cap = np.array([100.0, 100.0])
    p_cold = solar.pv_output_mw(cap, np.array([1000.0, 600.0]), np.array([10.0, 40.0]), np.array([27.0, 27.0]), 5.0)
    p_hot = solar.pv_output_mw(cap, np.array([1000.0, 600.0]), np.array([10.0, 40.0]), np.array([27.0, 27.0]), 45.0)
    assert p_cold[0] <= 100.0 and p_hot[1] < p_cold[1]


def test_wind_curve():
    p = wind.normalised_power(np.array([0, 2.9, 3, 7.5, 12, 20, 25.1]))
    assert list(p[[0, 1, 2, 4, 5, 6]]) == [0, 0, 0, 1, 1, 0]
    assert 0 < p[3] < 1


PLANTS = pd.DataFrame({
    "plant_id": ["a", "b", "c"],
    "technology": ["solar", "wind", "hydro"],
    "capacity_ac_mw": [100.0, 50.0, 10.0],
    "lat": [26.92, 22.0, 30.0],
    "lon": [75.82, 70.0, 78.0],
    "country_code": ["IND"] * 3,
})


def test_estimate_clearsky_only_solar():
    out = estimate(PLANTS, dt.datetime(2026, 6, 21, 7, 0, tzinfo=UTC))
    assert list(out["plant_id"]) == ["a"] and out["method"][0] == "clearsky-v1"
    assert 60 < out["est_mw"][0] <= 100


def test_estimate_with_weather_grid_and_interpolation():
    lats = np.arange(-90, 90.25, 0.25)
    lons = np.arange(-180, 180, 0.25)
    shape = (len(lats), len(lons))
    g = WeatherGrid(lats, lons, dt.datetime(2026, 6, 21, 7, tzinfo=UTC), dt.datetime(2026, 6, 21, 0, tzinfo=UTC),
                    ghi=np.full(shape, 500.0), t2m_c=np.full(shape, 30.0), ws100=np.full(shape, 12.0))
    out = estimate(PLANTS, g.valid_at, g).set_index("plant_id")
    assert out.loc["b", "est_mw"] == pytest.approx(50 * 0.88)
    assert 30 < out.loc["a", "est_mw"] < 70
    # interpolation midway between two values gives the mean
    f = np.zeros(shape)
    f[:, lons >= 0] = 10.0
    assert g.sample(f, np.array([10.0]), np.array([-0.125]))[0] == pytest.approx(5.0)


def test_naive_time_rejected():
    with pytest.raises(ValueError):
        estimate(PLANTS, dt.datetime(2026, 6, 21, 7))
