from features.grid_readiness import history_key, monthly_points


def test_monthly_names_reduce_to_the_annex_c_station():
    same = [
        ("(Barmer Complex) Barmer-I", "Barmer-I"),
        ("Bhadla Complex (Bhadla-IV)", "Bhadla-IV"),
        ("Fatehgarh Complex (Fatehgarh-III) (Section-II)", "Fatehgarh-III (Sec-II)"),
        ("Ramgarh Complex Ramgarh-II", "Ramgarh-II"),
        ("Khavda I PS (Sec I)", "KPS-1 (400 kV Bus Section-I)"),
        ("Kallam PS (Ph-II)", "Kallam PS"),
        ("Bhadla-II*", "Bhadla-II"),
        ("Kadappa-II", "Kadapa-II PS"),
        ("Nagaur Complex (Merta-II)", "Merta-II"),
    ]
    for monthly, annex in same:
        assert history_key(monthly) == history_key(annex), (monthly, annex)
    assert history_key("Bhadla-II") != history_key("Bhadla-III")
    assert history_key("Koppal PS") != history_key("Koppal-II PS")


def test_parts_of_a_month_are_summed_and_complex_rows_skipped():
    rows = [
        {"as_of": "2025-08-31", "name": "X Complex", "display_name": "X Complex", "level": "station", "parent": None,
         "margin_mw": 900.0, "url": "u", "page": 1},
        {"as_of": "2025-08-31", "name": "a", "display_name": "Kallam PS (Ph-I)", "level": "part", "parent": "X Complex",
         "margin_mw": 100.0, "url": "u", "page": 1},
        {"as_of": "2025-08-31", "name": "b", "display_name": "Kallam PS (Ph-II)", "level": "part", "parent": "X Complex",
         "margin_mw": 50.0, "url": "u", "page": 2},
    ]
    pts = monthly_points(rows)
    assert list(pts) == ["kallam"]
    assert pts["kallam"][0]["margin_mw"] == 150.0


def test_existing_substations_and_new_stations_keep_their_own_key():
    assert history_key("Solapur S/s") == history_key("Solapur PG") != history_key("Solapur PS (1.5GW)")
    assert history_key("Parli (New)") != history_key("Parli PG SS")
    assert history_key("Radhanesda PS") != history_key("Raghanesda (GIS)")
    assert history_key("Raghanesda (GIS)") == history_key("Raghanesda PS")
