import pandas as pd

from layers.substations_india import match, match_rate


def test_match_order_and_rate():
    ctuil = pd.DataFrame({"name": ["Bhadla-II PS", "Fatehgarh-III", "Nowhere"], "voltage_kv": [400, 765, 400]})
    coords = pd.DataFrame({"name": ["Fatehgarh III PS"], "lat": [26.9], "lon": [70.9]})
    osm = pd.DataFrame({"substation_id": ["ss_a", "ss_b"], "name": ["Bhadla II 400kV", "Bhadla II 220kV"],
                        "voltage_kv": [[400], [220]], "lat": [27.5, 27.6], "lon": [71.9, 71.8]})
    m = match(ctuil, coords, osm).set_index("ctuil_ss_id")
    assert m.loc["bhadla-2", "substation_id"] == "ss_a" and m.loc["bhadla-2", "match_method"] == "osm-name+voltage"
    assert m.loc["fatehgarh-3", "match_method"] == "ctuil-coordinates"
    assert pd.isna(m.loc["nowhere", "lat"])
    assert abs(match_rate(m.reset_index()) - 2 / 3) < 1e-9
