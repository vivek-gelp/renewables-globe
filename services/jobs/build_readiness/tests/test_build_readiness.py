import datetime as dt
import json
from pathlib import Path

from services.jobs.build_readiness import job as build_readiness


def test_build_readiness_on_real_samples(tmp_path):
    samples = Path(__file__).parents[4] / "data/sources/ctuil/samples"
    res = build_readiness.build(str(samples), str(tmp_path), today=dt.date(2026, 12, 10))
    assert res["declarations"] == 3 and res["latest"] == "2026-11-16" and res["substations"] > 100
    doc = json.loads((tmp_path / "readiness.json").read_text())
    assert [d["as_of"] for d in doc["declarations"]] == ["2026-08-13", "2026-10-01", "2026-11-16"]
    c = next(s for s in doc["substations"] if s["name"] == "Bhadla PS")
    assert c["solar"]["status"] == "red" and c["nonsolar"]["margin_mw"] == 2830
