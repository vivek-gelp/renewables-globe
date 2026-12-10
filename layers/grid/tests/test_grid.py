from pathlib import Path

import numpy as np

from data.sources.osm_power import load
from layers.grid import keep_inside, lines_geojson, simplify, substations_geojson

SAMPLE = Path(__file__).parents[3] / "data/sources/osm_power/samples/osm_power_bhadla_20261210.json.gz"


def test_simplify_drops_near_straight_points_keeps_ends():
    pts = [[0, 0], [1, 0.0001], [2, 0], [3, 1]]
    assert simplify(pts) == [[0.0, 0.0], [2.0, 0.0], [3.0, 1.0]]
    assert simplify([[0, 0], [1, 1]]) == [[0, 0], [1, 1]]


def test_real_sample_to_geojson_is_smaller_and_keeps_source():
    lines, subs, _ = load(SAMPLE)
    gl = lines_geojson(lines)
    before = sum(len(c) for c in lines["coords"])
    after = sum(len(f["geometry"]["coordinates"]) for f in gl["features"])
    assert len(gl["features"]) == len(lines) and after < before
    p = gl["features"][0]["properties"]
    assert p["source_id"] == "osm-power" and p["as_of"] == "2026-12-10" and p["voltage_kv"] >= 220
    gs = substations_geojson(subs)
    badla = next(f for f in gs["features"] if f["properties"]["name"] == "Badla 2 Powergrid 765kV")
    assert badla["properties"]["voltages"] == "765/400/220"


def test_keep_inside_clips_by_vertex_and_point():
    lines, subs, _ = load(SAMPLE)
    east_of_72 = lambda lat, lon: np.asarray(lon) > 72.0  # noqa: E731
    ln, ss = keep_inside(lines, subs, east_of_72)
    assert (ss["lon"] > 72.0).all() and 0 < len(ss) < len(subs)
    assert all(any(x > 72.0 for x, _ in c) for c in ln["coords"]) and 0 < len(ln) < len(lines)
