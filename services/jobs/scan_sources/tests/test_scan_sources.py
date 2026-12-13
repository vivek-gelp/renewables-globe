import json

from services.jobs.scan_sources import job as S


def test_export_writes_sources_v1(tmp_path):
    assert S.main(["export", "--out", str(tmp_path)]) == 0
    doc = json.loads((tmp_path / "sources.json").read_text())
    assert doc["contract"] == "sources/v1" and doc["count"] > 150 and doc["lead_count"] > 1000
    assert not any("RUS" in s["countries"] for s in doc["sources"] + doc["leads"])


def test_check_records_status_and_changes(tmp_path, monkeypatch):
    pages = {"https://a.example/": (200, b"Report 10 Dec"), "https://b.example/": (0, b"")}
    monkeypatch.setattr(S, "fetch", lambda url, headers=None: (pages[url][0], url, pages[url][1], "" if pages[url][0] else "URLError"))
    rows = [{"id": "a", "url": "https://a.example/"}, {"id": "b", "url": "https://b.example/"}]
    first = S.check(rows, tmp_path)
    assert [s["http"] for s in first] == [200, 0]
    pages["https://a.example/"] = (200, b"Report 17 Dec, new table")
    second = S.check(rows, tmp_path / "2", previous=tmp_path / "status.csv")
    assert second[0]["changed"] is True and second[1]["changed"] is False
    text = S.summary(second, [], 3)
    assert "not answering: 1 " in text and "Changed since last scan: 1" in text and "New leads in curated lists: 3" in text


def test_leads_command(tmp_path):
    md = tmp_path / "l.md"
    md.write_text("* (India) [CEA](https://cea.example/) (2025) (report)\n")
    out = tmp_path / "leads.csv"
    assert S.main(["leads", "--out", str(out), "--lists", f"x={md}"]) == 0
    assert "https://cea.example/,CEA,IND" in out.read_text()
