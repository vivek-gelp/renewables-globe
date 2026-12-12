"""Monthly RE SS margin files (Dec 2023 to Aug 2025) on real archived PDFs."""
import shutil
from pathlib import Path

from data.sources.ctuil import monthly

S = Path(__file__).parents[1] / "samples" / "monthly"
AUG_2025 = S / "4d5cb52c94402724.pdf"
JAN_2024 = S / "fdb1f044e2cdaf84.pdf"   # "Cluster Wise" title, same layout as the later files
MAY_2023 = S / "2c03b2b061fcd36a.pdf"   # older layout: unnumbered complexes, lettered stand-alone stations


def test_aug_2025_matches_its_all_india_total():
    r = monthly.parse_pdf(AUG_2025)
    c = r["checks"]
    assert c["ok"] and c["basis"] == "All India total" and c["printed"] == 31988 and abs(c["diff"]) <= 1
    by = {x["display_name"]: x for x in r["rows"]}
    assert by["Bhadla Complex"]["level"] == "station" and by["Bhadla-II"]["parent"] == "Bhadla Complex"
    assert by["Bhadla-II"]["granted_mw"] == 5945 and by["Bhadla-II"]["state"] == "Rajasthan"
    assert all(x["page"] >= 1 and x["row_text"] for x in r["rows"])


def test_jan_2024_cluster_wise_title_parses_the_same():
    c = monthly.parse_pdf(JAN_2024)["checks"]
    assert c["ok"] and c["printed"] == 55713


def test_may_2023_layout_fails_its_check_and_is_not_used():
    # documented gap: 2022-23 files use a different numbering, so their figures are not published
    assert not monthly.parse_pdf(MAY_2023)["checks"]["ok"]


def test_extract_dir_takes_the_revision_and_skips_failed_files(tmp_path):
    for p in S.glob("*"):
        shutil.copy(p, tmp_path / p.name)
    rows, report = monthly.extract_dir(tmp_path)
    months = sorted({r["as_of"] for r in rows})
    assert months == ["2024-01-31", "2024-04-30", "2025-08-31"]
    april = [e for e in report if e["as_of"] == "2024-04-30"]
    assert [e["used"] for e in sorted(april, key=lambda e: e["title"])] == [False, True]  # rev-1 (later upload) wins
    assert not next(e for e in report if e["as_of"] == "2023-05-31")["used"]


def test_cleaned_extract_loads_with_provenance():
    rows = monthly.load()
    assert len({r["as_of"] for r in rows}) >= 21
    assert all(r["url"].startswith("https://ctuil.in/") and r["sha256"] for r in rows)
    t = monthly.totals()
    assert t[0]["as_of"] == "2023-12-31" and t[-1] == {"as_of": "2025-08-31", "margin_mw": 31988.0, "url": t[-1]["url"]}
