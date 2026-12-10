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


def test_alias_table_fills_spelling_gaps_only():
    from layers.substations_india import apply_aliases

    ctuil = pd.DataFrame({"name": ["Bhadla-II", "Nowhere"], "voltage_kv": [None, None]})
    osm = pd.DataFrame({"substation_id": ["ss_x"], "osm_id": ["w1143180503"], "name": ["Badla 2 Powergrid 765kV"],
                        "voltage_kv": [[765, 400, 220]], "lat": [27.51], "lon": [72.48]})
    m = apply_aliases(match(ctuil, None, osm), osm).set_index("display_name")
    assert m.loc["Bhadla-II", "substation_id"] == "ss_x" and m.loc["Bhadla-II", "match_method"] == "osm-alias-table"
    assert pd.isna(m.loc["Nowhere", "substation_id"])
