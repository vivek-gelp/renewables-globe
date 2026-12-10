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
