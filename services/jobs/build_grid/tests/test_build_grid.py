import json
from pathlib import Path

from services.jobs import build_readiness
from services.jobs.build_grid import job as build_grid

ROOT = Path(__file__).parents[4]
SAMPLE = ROOT / "data/sources/osm_power/samples/osm_power_bhadla_20261210.json.gz"


def test_build_grid_on_real_samples_links_ctuil_cards(tmp_path):
    import datetime as dt

    build_readiness.build(str(ROOT / "data/sources/ctuil/samples"), str(tmp_path), today=dt.date(2026, 12, 10))
    doc = build_grid.build(str(SAMPLE), str(tmp_path), str(tmp_path / "readiness.json"), min_lines=100, min_subs=10)
    assert doc["lines"] > 100 and doc["source"]["licence"] == "ODbL 1.0" and doc["as_of"] == "2026-12-10"
    subs = json.loads((tmp_path / "grid_substations.geojson").read_text())["features"]
    linked = {f["properties"]["ctuil_name"]: f["properties"] for f in subs if f["properties"].get("ctuil_name")}
    assert linked["Bhadla-II"]["name"] == "Badla 2 Powergrid 765kV"
    assert linked["Bhadla-II"]["match_method"] == "osm-alias-table"
    assert doc["ctuil_match"]["matched_to_osm"] >= 2 and "Bhadla-V" in doc["ctuil_match"]["unmatched"]


def test_build_grid_stops_below_floors(tmp_path):
    try:
        build_grid.build(str(SAMPLE), str(tmp_path))
    except RuntimeError as e:
        assert "not publishing" in str(e)
    assert not (tmp_path / "grid_lines.geojson").exists()


def test_full_extract_hides_pakistan_and_china_grid_inside_india(tmp_path):
    from services.jobs.india_boundary import inside_country

    doc = build_grid.build(str(ROOT / "data/sources/osm_power/cleaned"), str(tmp_path))
    lines = json.loads((tmp_path / "grid_lines.geojson").read_text())["features"]
    subs = json.loads((tmp_path / "grid_substations.geojson").read_text())["features"]
    ids = {f["properties"]["osm_id"] for f in lines} | {f["properties"]["osm_id"] for f in subs}
    for osm_id in ("w247469155", "w1201766691", "w253889963", "w1342704816", "w245066468", "w1342715791"):
        assert osm_id not in ids  # Mangla-Rawat, Nokhar-Karot, K.S. Kaku-Mangla, Aksai Chin; Mangla HPP, Aksai Chin 220 kV
    assert "w418808569" in ids  # Uri, on India's side of the LoC, stays
    for f in lines:
        lon, lat = zip(*f["geometry"]["coordinates"], strict=True)
        assert not inside_country("PAK", list(lat), list(lon)).any()
        assert not inside_country("CHN", list(lat), list(lon)).any()
    assert doc["hidden"]["count"] >= 16 and doc["hidden"]["lines"] >= 12


def test_ctuil_links_need_400_kv_unless_aliased(tmp_path):
    import datetime as dt

    build_readiness.build(str(ROOT / "data/sources/ctuil/samples"), str(tmp_path), today=dt.date(2026, 12, 10))
    doc = build_grid.build(str(ROOT / "data/sources/osm_power/cleaned"), str(tmp_path), str(tmp_path / "readiness.json"))
    subs = json.loads((tmp_path / "grid_substations.geojson").read_text())["features"]
    linked = [f["properties"] for f in subs if f["properties"].get("ctuil_name")]
    assert linked and all(p["max_kv"] >= 400 or p["match_method"] == "osm-alias-table" for p in linked)
    # Pugalur: never the 230 kV TANTRANSCO station of the same name (w338030194); only the aliased 400 kV HVDC station
    pug = [p for p in linked if p["ctuil_name"].split()[0] == "Pugalur"]
    assert [p["osm_id"] for p in pug] in ([], ["w657435006"])
    assert all(p["max_kv"] >= 400 and p["match_method"] == "osm-alias-table" for p in pug)
    assert doc["ctuil_match"]["below_400kv_not_linked"]
