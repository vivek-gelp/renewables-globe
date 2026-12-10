"""Shape tests. The rows below are hand-built in the layouts described in the dossier, NOT copied
from a real PDF. Real-sample tests (framework rule) are added in the CTUIL spike: tests/samples/."""
from data.sources.ctuil.adapter import check_totals, classify, date_in_name, list_pdfs, map_header, rows_to_records


def test_list_pdfs_filters_and_classifies():
    html = ('<a href="/uploads/assets/176415763298Summary Margin-31-08-2025_approved.pdf">x</a>'
            '<a href="/uploads/assets/175975416641Non RE SS Margin-31-07-2025_approved.pdf">y</a>'
            '<a href="/uploads/assets/tender.pdf">z</a>')
    docs = list_pdfs(html)
    assert [d["kind"] for d in docs] == ["summary", "non-re-ss-margin"]
    assert docs[0]["as_of"] == "2025-08-31"
    assert " " not in docs[0]["url"]


def test_classify_and_date():
    assert classify("RE SS Margin_30-04-2025.pdf") == "re-ss-margin"
    assert date_in_name("no date.pdf") is None


def test_two_line_header_with_solar_nonsolar():
    table = [
        ["Sl. No.", "Name of ISTS Substation", "Voltage (kV)", "Margin available (MW)", None, "Under process (MW)", "Bays available"],
        [None, None, None, "Solar hour", "Non-Solar hour", None, None],
        ["", "Northern Region", None, None, None, None, None],
        ["1", "Bhadla-II PS", "400", "1,200", "300", "500", "2"],
        ["2", "Fatehgarh-III", "765", "0", "0", "0", "0"],
        ["", "Total", None, "1200", "300", "500", None],
    ]
    recs = rows_to_records(table, page=3)
    assert [r["name"] for r in recs] == ["Bhadla-II PS", "Fatehgarh-III"]
    r = recs[0]
    assert (r["margin_solar_mw"], r["margin_nonsolar_mw"], r["under_process_mw"], r["bays_free"]) == (1200, 300, 500, 2)
    assert r["region"] == "Northern Region" and r["voltage_kv"] == 400 and r["page"] == 3
    assert "Bhadla-II PS" in r["row_text"]


def test_header_mapping_prefers_specific_fields():
    m = map_header(["Substation", "Non-Solar hour margin", "Solar hour margin", "Connectivity granted"])
    assert m == {0: "name", 1: "margin_nonsolar_mw", 2: "margin_solar_mw", 3: "granted_mw"}


def test_no_name_column_returns_nothing():
    assert rows_to_records([["A", "B"], ["1", "2"]], 1) == []


def test_totals_check():
    recs = [{"margin_total_mw": 100.0}, {"margin_total_mw": 50.0}]
    assert check_totals(recs, 150.0)["ok"]
    assert not check_totals(recs, 200.0)["ok"]
