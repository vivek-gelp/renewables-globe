"""Tests on three real CTUIL Annex-C PDFs (samples/README.md) plus small edge cases."""
import datetime as dt
from pathlib import Path

import pytest

from data.sources.ctuil import classify, ctuil_url, date_in_name, list_pdfs, parse_pdf, parse_tables

SAMPLES = Path(__file__).parents[1] / "samples"
# as_of, substation rows, India-wide solar-hour and non-solar-hour margin printed in the Total row
EXPECTED = {
    "7f83d9f79dbaeac7.pdf": (dt.date(2026, 8, 13), 101, 22424, 116988),  # title repeated per page is not a row
    "466c1091ebea578c.pdf": (dt.date(2026, 10, 1), 102, 18098, 116425),
    "cb7fba27fcdb69f4.pdf": (dt.date(2026, 11, 16), 101, 9163, 87758),
}


@pytest.fixture(scope="module", params=sorted(EXPECTED))
def parsed(request):
    return request.param, parse_pdf(SAMPLES / request.param)


def test_real_pdf_parses_and_matches_its_own_totals(parsed):
    name, r = parsed
    as_of, n_rows, solar_total, nonsolar_total = EXPECTED[name]
    assert r["as_of"] == as_of
    assert len(r["rows"]) == n_rows
    assert r["checks"]["ok"], r["checks"]
    assert r["total"]["margin_solar_mw"] == solar_total
    assert r["total"]["margin_nonsolar_mw"] == nonsolar_total


def test_repeated_page_titles_are_not_substations(parsed):
    _, r = parsed
    junk = [x["name"] for x in r["rows"] if x["name"].startswith(("Details of", "(Date"))]
    assert junk == []


def test_real_pdf_known_row(parsed):
    _, r = parsed
    bhadla = next(x for x in r["rows"] if x["name"] == "Bhadla PS")
    assert bhadla["region"] == "NR" and bhadla["state"] == "Rajasthan"
    assert bhadla["margin_solar_mw"] == 0 and bhadla["margin_nonsolar_mw"] == 2830
    assert bhadla["page"] == 1 and "Bhadla PS" in bhadla["row_text"]


def test_unidentified_systems_are_flagged():
    r = parse_pdf(SAMPLES / "466c1091ebea578c.pdf")
    flagged = [x for x in r["rows"] if not x["system_identified"]]
    assert len(flagged) >= 5
    assert all("identified" not in x["display_name"].lower() for x in flagged)


def test_na_is_empty_and_nil_dash_are_zero():
    header = [["Substation", "Region", "State", "Potential (MW)", "Balance Margins at Substation", None],
              [None, None, None, None, "Solar Hour Access (MW)", "Non-Solar Hour Access (MW)"]]
    rows = [["A", "NR", "Rajasthan", "10", "NA", "Nil"], ["B", "NR", "Rajasthan", "", "-", "5"], ["Total", "", "", "", "0", "5"]]
    r = parse_tables([[header + rows]])
    a, b = r["rows"]
    assert a["margin_solar_mw"] is None and a["margin_nonsolar_mw"] == 0
    assert b["margin_solar_mw"] == 0 and r["total"]["margin_nonsolar_mw"] == 5


def test_continuation_page_without_header_reuses_mapping():
    header = [["Substation", "Region", "State", "Balance Margins at Substation", None],
              [None, None, None, "Solar Hour Access (MW)", "Non-Solar Hour Access (MW)"]]
    r = parse_tables([[header + [["A", "NR", "RJ", "1", "2"]]], [[["B", "WR", "GJ", "3", "4"]]]])
    assert [(x["name"], x["page"], x["margin_nonsolar_mw"]) for x in r["rows"]] == [("A", 1, 2), ("B", 2, 4)]


def test_list_and_classify_links():
    html = ('<a href="/uploads/assets/179491242381Annexure-C.pdf">c</a>'
            '<a href="/uploads/assets/179085665016Annex-C_Substation wise margins_01102026_A.pdf">c2</a>'
            '<a href="/uploads/assets/179491239580Annexure-B.pdf">b</a><a href="/uploads/assets/tender.pdf">t</a>')
    docs = list_pdfs(html)
    assert [d["kind"] for d in docs] == ["annex-c", "annex-c", "other"]
    assert " " not in docs[1]["url"]
    assert classify("Summary Margin-31-08-2025_approved.pdf") == "summary"
    assert date_in_name("Summary Margin-31-08-2025.pdf") == "2025-08-31"


def test_archive_page_links_are_listed_and_classified():
    # Names as linked from https://ctuil.in/renewable-energy-ol (monthly files, Aug 2022 to Aug 2025)
    names = {
        "Non RE Ss_28-02-2025.pdf": "non-re-ss-margin",
        "RE Ss_28-02-2025.pdf": "re-ss-margin",
        "Summary_31-01-2025_final.pdf": "summary",
        "RE Margin at Non RE SS_31-01-2024.pdf": "non-re-ss-margin",
        "Cluster Wise RE SS Margin_31-01-2024.pdf": "re-ss-margin",
        "Margins in ISTS_Summary_31-12-2023_approved.pdf": "summary",
        "Allocation of bays Aug25_Approved.pdf": "bay-allocation",
        "Status of allocation of bays 30042023.pdf": "bay-allocation",
        "Status of margins available at existing ISTS_31-12-2022_final_new.pdf": "status-margins",
    }
    html = "".join(f'<a href="/uploads/assets/17{i:010d}{n}">x</a>' for i, n in enumerate(names))
    html += '<a href="/uploads/assets/CTUIL Holiday Calender 2026..pdf">h</a>'
    docs = list_pdfs(html, "https://ctuil.in/renewable-energy-ol")
    assert [d["kind"] for d in docs] == list(names.values())
    assert date_in_name("Status of allocation of bays 30042023.pdf") == "2023-04-30"


def test_only_ctuil_http_links_are_listed():
    html = "".join(f'<a href="{h}">x</a>' for h in [
        "/uploads/assets/1Annex-C_margins_16112026.pdf",                 # relative: joined to ctuil.in
        "https://www.ctuil.in/uploads/assets/2Annex-C_margins.pdf",
        "javascript:alert(1)//Annex-C.pdf",
        "https://evil.example/Annex-C_margins.pdf",
        "file:///etc/Annex-C.pdf",
        "https://ctuil.in.evil.example/Annex-C.pdf",
    ])
    urls = [d["url"] for d in list_pdfs(html)]
    assert urls == ["https://ctuil.in/uploads/assets/1Annex-C_margins_16112026.pdf",
                    "https://www.ctuil.in/uploads/assets/2Annex-C_margins.pdf"]
    assert ctuil_url("http://ctuil.in/x.pdf") and not ctuil_url("ftp://ctuil.in/x.pdf")
