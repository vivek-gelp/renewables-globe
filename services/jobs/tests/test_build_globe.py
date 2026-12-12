import json
from pathlib import Path

from services.jobs import build_globe

SAMPLE = Path(__file__).parents[3] / "data/sources/gppd/samples/gppd_sample.csv"


def test_build_on_sample(tmp_path, monkeypatch):
    monkeypatch.setattr(build_globe, "MIN_PLANTS", 1)
    meta = build_globe.build(str(SAMPLE), str(tmp_path))
    gj = json.loads((tmp_path / "plants.geojson").read_text())
    assert meta["plants"] == len(gj["features"])
    props = gj["features"][0]["properties"]
    assert props["source_id"] == "wri-gppd" and props["as_of"] and "est_mw" not in props
    assert "RUS" in meta["hidden_countries"]


def test_too_few_plants_publishes_nothing(tmp_path):
    try:
        build_globe.build(str(SAMPLE), str(tmp_path))
    except RuntimeError as e:
        assert "not publishing" in str(e)
    assert not (tmp_path / "plants.geojson").exists()


def test_build_readiness_on_real_samples(tmp_path):
    import datetime as dt

    from services.jobs import build_readiness

    samples = Path(__file__).parents[3] / "data/sources/ctuil/samples"
    res = build_readiness.build(str(samples), str(tmp_path), today=dt.date(2026, 12, 10))
    assert res["declarations"] == 3 and res["latest"] == "2026-11-16" and res["substations"] > 100
    doc = json.loads((tmp_path / "readiness.json").read_text())
    assert [d["as_of"] for d in doc["declarations"]] == ["2026-08-13", "2026-10-01", "2026-11-16"]
    c = next(s for s in doc["substations"] if s["name"] == "Bhadla PS")
    assert c["solar"]["status"] == "red" and c["nonsolar"]["margin_mw"] == 2830


WX = Path(__file__).parents[3] / "layers/weather/samples/ifs_rajasthan_2026121006.npz"


def test_build_with_weather_sample(tmp_path, monkeypatch):
    monkeypatch.setattr(build_globe, "MIN_PLANTS", 1)
    meta = build_globe.build(str(SAMPLE), str(tmp_path), weather=str(WX))
    w = meta["weather"]
    gj = json.loads((tmp_path / "plants.geojson").read_text())
    rows = [f for f in gj["features"] if f["properties"]["technology"] in ("solar", "wind")
            and (f["properties"]["capacity_ac_mw"] or 0) > 0]
    assert w["rows"] == len(rows)
    assert (tmp_path / "weather.bin").stat().st_size == w["rows"] * len(w["steps_h"])
    assert meta["estimate"]["method"] == "ecmwf-ifs-v1" and any(s["source_id"] == "ecmwf-ifs" for s in meta["sources"])


def test_weather_failure_still_builds_clearsky(tmp_path, monkeypatch):
    monkeypatch.setattr(build_globe, "MIN_PLANTS", 1)
    meta = build_globe.build(str(SAMPLE), str(tmp_path), weather=str(tmp_path / "missing.npz"))
    assert "weather" not in meta and "weather_error" in meta
    assert meta["estimate"]["method"] == "clearsky-v1"
    assert (tmp_path / "plants.geojson").exists() and not (tmp_path / "weather.bin").exists()


def test_build_from_committed_gem_extract(tmp_path):
    meta = build_globe.build(None, str(tmp_path), source="gem")
    assert meta["plants"] > 80_000 and meta["sources"][0]["source_id"] == "gem-gipt"
    gj = json.loads((tmp_path / "plants.geojson").read_text())
    assert all(f["properties"]["country_code"] != "RUS" for f in gj["features"])


def test_inside_india_boundary():
    # Mangla dam and Neelum-Jhelum (coded PAK by GEM), Aksai Chin solar (coded CHN), Delhi; Lahore, Kathmandu outside
    lat = [33.14, 34.34, 34.98, 28.61, 31.55, 27.70]
    lon = [73.64, 73.85, 79.79, 77.21, 74.34, 85.32]
    assert build_globe.inside_india(lat, lon).tolist() == [True, True, True, True, False, False]


def test_gem_build_hides_foreign_coded_plants_inside_india(tmp_path):
    meta = build_globe.build(None, str(tmp_path), source="gem")
    gj = json.loads((tmp_path / "plants.geojson").read_text())
    names = {f["properties"]["name"] for f in gj["features"] if f["properties"]["country_code"] in ("PAK", "CHN")}
    assert not any(n.startswith(("Mangla", "Neelum", "Karot", "Gulpur")) or "224 Regiment" in n for n in names)
    feats = [f for f in gj["features"] if f["properties"]["country_code"] != "IND"]
    lat = [f["geometry"]["coordinates"][1] for f in feats]
    lon = [f["geometry"]["coordinates"][0] for f in feats]
    assert not build_globe.inside_india(lat, lon).any()
    assert meta["hidden_inside_india"]["count"] >= 7


def _api_rows(api_dir):
    import gzip

    doc = json.loads(gzip.decompress((api_dir / "plants_v1.json.gz").read_bytes()))
    return doc, [dict(zip(doc["columns"], r, strict=True)) for r in doc["rows"]]


def test_api_export_matches_served_plants_and_contract(tmp_path):
    # plants/v1 (docs/contracts/plants-v1.md) is served from this file by apps/web/api; same plants as the globe
    from layers.plants import PLANT_COLUMNS

    meta = build_globe.build(None, str(tmp_path / "web"), source="gem", api_out=str(tmp_path / "api"))
    doc, rows = _api_rows(tmp_path / "api")
    assert doc["contract"] == "plants/v1" and doc["columns"] == PLANT_COLUMNS
    assert doc["count"] == len(rows) == meta["plants"]
    assert all(r["country_code"] != "RUS" for r in rows)
    foreign = [r for r in rows if r["country_code"] != "IND"]
    assert not build_globe.inside_india([r["lat"] for r in foreign], [r["lon"] for r in foreign]).any()
    states = {r["state_code"] for r in rows if r["state_code"]}
    assert {"IN-TS", "IN-OD", "IN-CG", "IN-UK", "IN-RJ"} <= states and not {"IN-TG", "IN-OR", "IN-CT", "IN-UT"} & states
    # unknowns are null, never NaN or 0; ids sorted so pages are stable
    for r in rows[:2000]:
        for k, v in r.items():
            assert v == v, (k, r)  # NaN != NaN
    assert any(r["capacity_dc_mwp"] is None for r in rows) and all(r["connection"] is None for r in rows)
    assert all(isinstance(r["commissioned_year"], int | None) for r in rows)
    assert [r["plant_id"] for r in rows] == sorted(r["plant_id"] for r in rows)
    assert rows[0]["as_of"] == "2026-09-01" and rows[0]["status"] == "operating"


def test_api_export_is_optional(tmp_path, monkeypatch):
    monkeypatch.setattr(build_globe, "MIN_PLANTS", 1)
    build_globe.build(str(SAMPLE), str(tmp_path / "web"))
    assert not (tmp_path / "api").exists()
