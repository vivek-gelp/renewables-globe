from shared.py.ids import name_key, plant_id


def test_plant_id_stable():
    assert plant_id("gem-gipt", "G1") == plant_id("gem-gipt", "G1") != plant_id("wri-gppd", "G1")


def test_name_key_variants_meet():
    assert name_key("Bhadla-II PS (PG)") == name_key("400kV Bhadla II Pooling Station") == "bhadla-2"
    assert name_key("765/400kV Fatehgarh-III") == "fatehgarh-3"
