import json

import numpy as np
import pandas as pd

from layers.grid import cut_inside, densify, length_by_country, line_features, substation_features


def box(lat, lon):  # a country between 10 and 20 E
    return (np.asarray(lon) >= 10) & (np.asarray(lon) <= 20)


def frame(*coords, kv=400, kind="line"):
    return pd.DataFrame({"osm_id": [f"w{i}" for i in range(len(coords))], "voltage_kv": kv, "kind": kind, "coords": list(coords)})


def test_only_the_part_inside_the_outline_is_cut():
    lines = frame([[0, 0], [5, 0]], [[12, 1], [15, 1]], [[5, 2], [25, 2]])
    out, report = cut_inside(lines, box, (-5, 10, 5, 20))
    assert report == {"removed": 1, "cut": 1}
    assert out["osm_id"].tolist() == ["w0", "w2", "w2"]  # w1 is gone, w2 keeps both ends
    for c in out["coords"]:
        assert not box(None, densify(c)[:, 0]).any()  # no drawn point inside, even between vertices
    assert out["coords"].iloc[1][0] == [5.0, 2.0] and out["coords"].iloc[2][-1] == [25.0, 2.0]


def test_line_with_no_vertex_inside_is_still_cut():
    out, _ = cut_inside(frame([[9.9, 0], [20.1, 0]]), box, (-5, 10, 5, 20))
    assert len(out) == 2


def test_length_by_country_and_class():
    t = length_by_country(frame([[9, 0], [11, 0]]), lambda lat, lon: np.where(box(lat, lon), "XXX", ""))
    assert abs(t.loc["XXX", "330-599"] - 111.2) < 1
    assert abs(t["330-599"].sum() - 222.4) < 1


def test_features_carry_only_what_the_map_uses():
    f = [json.loads(x) for x in line_features(pd.concat([frame([[0, 0], [1, 1]], kv=220), frame([[0, 0], [1, 1]], kv=525, kind="cable")]))]
    assert f[0]["properties"] == {"voltage_kv": 220} and f[0]["tippecanoe"]["minzoom"] == 4
    assert f[1]["properties"] == {"voltage_kv": 525, "cable": 1} and f[1]["tippecanoe"]["minzoom"] == 0
    s = pd.DataFrame([{"osm_id": "w5", "name": None, "operator": float("nan"), "max_kv": 400, "voltage_kv": [400, 220, 400], "lat": 1.0, "lon": 2.0}])
    p = json.loads(next(iter(substation_features(s))))
    assert p["properties"] == {"osm_id": "w5", "max_kv": 400, "voltages": "400/220"}
