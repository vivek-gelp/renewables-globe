import datetime as dt

import pandas as pd

from features.grid_readiness import card

D = dt.date


def hist(rows):
    return pd.DataFrame(rows, columns=["as_of", "margin_solar_mw", "margin_nonsolar_mw", "margin_total_mw",
                                       "under_process_mw", "bays_free", "url", "page"])


def test_green_amber_red_grey():
    today = D(2026, 12, 10)
    base = [D(2026, 10, 1), 500, 100, None, 0, 2, "u", 4]
    assert card(hist([base]), 50, "solar", today)["status"] == "green"
    assert card(hist([base]), 200, "nonsolar", today)["status"] == "red"
    queued = base.copy()
    queued[4] = 480
    c = card(hist([queued]), 50, "solar", today)
    assert c["status"] == "amber" and "under process" in c["reasons"][-1]
    nobay = base.copy()
    nobay[5] = 0
    assert card(hist([nobay]), 50, "solar", today)["status"] == "amber"
    old = base.copy()
    old[0] = D(2026, 1, 1)
    assert card(hist([old]), 50, "solar", today)["status"] == "grey"


def test_old_format_falls_back_to_total_margin():
    c = card(hist([[D(2026, 11, 1), None, None, 300, None, None, "u", 1]]), 50, "nonsolar", D(2026, 12, 10))
    assert c["margin_mw"] == 300 and c["status"] == "green"


def test_trend_and_months_to_full():
    rows = [[D(2026, m, 1), 600 - 50 * (m - 1), None, None, None, None, f"u{m}", 1] for m in range(1, 12)]
    c = card(hist(rows), 50, "solar", D(2026, 12, 1))
    assert c["trend_mw_per_month"] < -45
    assert 1 < c["months_to_full"] < 3
    assert c["source_url"] == "u11" and len(c["history"]) == 11


def test_card_from_real_ctuil_history():
    """Three real Annex-C declarations (data/sources/ctuil/samples) for one substation."""
    from pathlib import Path

    from data.sources.ctuil import parse_pdf

    samples = Path(__file__).parents[3] / "data/sources/ctuil/samples"
    rows = []
    for f in sorted(samples.glob("*.pdf")):
        r = parse_pdf(f)
        for x in r["rows"]:
            if x["name"] == "Fatehgarh-II":
                rows.append({**x, "as_of": r["as_of"], "url": f.name})
    h = pd.DataFrame(rows)
    assert len(h) == 3
    c = card(h, 50, "nonsolar", D(2026, 12, 10))
    assert c["as_of"] == "2026-11-16" and len(c["history"]) == 3
    assert c["status"] in {"green", "amber", "red"} and c["margin_mw"] is not None
