import datetime as dt
import json
import re
from collections import defaultdict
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


def _station(name):
    """Name without its bus-section qualifier: 'KPS-1 (400 kV Bus Section-I)' -> 'KPS-1'."""
    return re.sub(r"\s*\((?:\d+\s*kV\s*)?(?:bus section|sec)[\s-]*[ivx\d]+\)\s*$", "", name, flags=re.I).strip()


def test_cards_share_a_monthly_history_only_as_bus_sections_of_one_station(tmp_path):
    samples = Path(__file__).parents[4] / "data/sources/ctuil/samples"
    build_readiness.build(str(samples), str(tmp_path), today=dt.date(2026, 12, 10))
    doc = json.loads((tmp_path / "readiness.json").read_text())
    by_station = defaultdict(set)
    for s in doc["substations"]:
        if s["monthly_history"]:
            by_station[s["monthly_station"]].add(_station(s["display_name"]))
    shared = {k: v for k, v in by_station.items() if len(v) > 1}
    assert not shared, shared
    cards = {s["display_name"]: s for s in doc["substations"]}
    # different stations of one town stay apart (review of PR 11)
    assert cards["Solapur PG"]["monthly_history"][0]["margin_mw"] == 1000
    assert cards["Solapur PS (400 kV Bus Section-I)"]["monthly_history"][0]["margin_mw"] == 1250
    assert cards["Radhanesda PS"]["monthly_station"] != cards["Raghanesda PS"]["monthly_station"]
    assert not cards["Parli (New)"]["monthly_history"] and not cards["Parli PG SS"]["monthly_history"]
