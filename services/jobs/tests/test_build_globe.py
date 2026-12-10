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
