import numpy as np

from layers.weather import hourly_from_accumulated, normalise_grid


def test_accumulated_to_hourly_watts():
    acc = np.array([[0.0], [3600 * 200.0], [3600 * 500.0]])
    assert hourly_from_accumulated(acc)[:, 0].tolist() == [200.0, 300.0]


def test_normalise_grid_sorts_and_wraps():
    lats = np.array([10.0, 0.0])
    lons = np.array([0.0, 90.0, 180.0, 270.0])
    f = np.arange(8.0).reshape(2, 4)
    la, lo, g = normalise_grid(lats, lons, f)
    assert la.tolist() == [0.0, 10.0] and lo.tolist() == [-180.0, -90.0, 0.0, 90.0]
    assert g[0].tolist() == [6.0, 7.0, 4.0, 5.0]


def test_three_hourly_steps():
    acc = np.array([[0.0], [3 * 3600 * 200.0], [6 * 3600 * 300.0]])
    assert hourly_from_accumulated(acc, np.array([0, 3, 6]))[:, 0].tolist() == [200.0, 400.0]


def test_real_ifs_sample_rajasthan():
    """Cut from the 10 Dec 2026 06 UTC IFS run (spike-results/weather-1-weather), 24-30.5N 68.5-76.5E."""
    from pathlib import Path

    from layers.weather import load_npz

    r = load_npz(Path(__file__).parent.parent / "samples" / "ifs_rajasthan_2026121006.npz")
    assert r.steps_h[0] == 0 and (np.diff(r.steps_h) == 3).all()
    assert r.ghi.shape[0] == len(r.steps_h) - 1
    assert (np.diff(r.lats) > 0).all() and (np.diff(r.lons) > 0).all()
    # run 06 UTC: step 3 ends 09 UTC, so that interval is 11:30-14:30 IST, strong sun;
    # step 15 ends 21 UTC (02:30 IST), night
    assert r.run.hour == 6
    assert 300 < r.ghi[list(r.steps_h).index(3) - 1].mean() < 1000
    assert r.ghi[list(r.steps_h).index(15) - 1].max() < 5
    assert 0 < r.t2m_c.mean() < 40 and r.ws100.max() < 40
