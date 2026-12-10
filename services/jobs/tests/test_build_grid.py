import json
from pathlib import Path

from services.jobs import build_grid, build_readiness

ROOT = Path(__file__).parents[3]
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
