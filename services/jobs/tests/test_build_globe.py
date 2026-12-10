import datetime as dt
import json
from pathlib import Path

from services.jobs import build_globe

SAMPLE = Path(__file__).parents[3] / "data/sources/gppd/samples/gppd_sample.csv"


def test_build_on_sample(tmp_path, monkeypatch):
    monkeypatch.setattr(build_globe, "MIN_PLANTS", 1)
    meta = build_globe.build(str(SAMPLE), str(tmp_path), at=dt.datetime(2026, 6, 21, 7, tzinfo=dt.UTC))
    gj = json.loads((tmp_path / "plants.geojson").read_text())
    assert meta["method"] == "clearsky-v1" and meta["plants"] == len(gj["features"])
    assert all(f["properties"]["source_id"] == "wri-gppd" and f["properties"]["as_of"] for f in gj["features"])
    assert "RUS" in meta["hidden_countries"]


def test_too_few_plants_publishes_nothing(tmp_path):
    try:
        build_globe.build(str(SAMPLE), str(tmp_path))
    except RuntimeError as e:
        assert "not publishing" in str(e)
    assert not (tmp_path / "plants.geojson").exists()
