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


def test_cards_carry_monthly_history_before_the_split(tmp_path):
    samples = Path(__file__).parents[4] / "data/sources/ctuil/samples"
    res = build_readiness.build(str(samples), str(tmp_path), today=dt.date(2026, 12, 10))
    assert res["monthly_months"] >= 21 and res["cards_with_monthly_history"] >= 75
    doc = json.loads((tmp_path / "readiness.json").read_text())
    b2 = next(s for s in doc["substations"] if s["display_name"] == "Bhadla-II")
    h = b2["monthly_history"]
    assert h[0]["as_of"] == "2023-12-31" and h[-1]["as_of"] == "2025-08-31"
    assert all(p["url"].startswith("https://ctuil.in/") and p["page"] >= 1 for p in h)
    assert doc["monthly_totals"][-1]["margin_mw"] == 31988
