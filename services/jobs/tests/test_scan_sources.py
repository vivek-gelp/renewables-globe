import json

from services.jobs import scan_sources as S


def test_export_writes_sources_v1(tmp_path):
    assert S.main(["export", "--out", str(tmp_path)]) == 0
    doc = json.loads((tmp_path / "sources.json").read_text())
    assert doc["contract"] == "sources/v1" and doc["count"] > 150 and doc["lead_count"] > 1000
    assert not any("RUS" in s["countries"] for s in doc["sources"] + doc["leads"] + doc["reports"])
    assert doc["report_count"] > 50
    cov = json.loads((tmp_path / "coverage.json").read_text())
    assert len(cov["areas"]) > 3000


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


def test_pings_skip_without_key_and_judge_data(tmp_path, monkeypatch):
    class Resp:
        def __init__(self, body, ctype):
            self.body, self.headers, self.status = body, {"Content-Type": ctype}, 200
        def read(self, n):
            return self.body
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False

    pages = {"https://a.example/data": Resp(b'{"rows": [1, 2]}', "application/json"),
             "https://b.example/page": Resp(b"<html><body>Login</body></html>", "text/html")}
    monkeypatch.setattr(S.urllib.request, "urlopen", lambda req, timeout: pages[req.full_url])
    monkeypatch.delenv("EIA_API_KEY", raising=False)
    rows = [{"id": "a", "ping": "https://a.example/data"}, {"id": "b", "ping": "https://b.example/page"},
            {"id": "c", "ping": "https://c.example/?api_key={EIA_API_KEY}"}, {"id": "d", "ping": ""}]
    out = {r["id"]: r for r in S.pings(rows, tmp_path)}
    assert out["a"]["looks_like_data"] is True and out["b"]["looks_like_data"] is False
    assert out["c"]["skipped"] == "needs EIA_API_KEY" and "d" not in out
    monkeypatch.setenv("EIA_API_KEY", "k&1")
    assert S.fill_secrets("https://c.example/?api_key={EIA_API_KEY}") == ("https://c.example/?api_key=k%261", "")


def test_watch_reports_flags_only_files_not_seen_before(tmp_path, monkeypatch):
    html = {"v": b'<a href="/r/oct.pdf">Oct</a>'}
    monkeypatch.setattr(S, "fetch", lambda url, headers=None: (200, url, html["v"], ""))
    reps = [{"id": "cea", "listing_url": "https://cea.example/list", "link_pattern": r"\.pdf$"}]
    assert S.watch_reports(reps, tmp_path / "1") == []  # first run only records what exists
    html["v"] = b'<a href="/r/oct.pdf">Oct</a><a href="/r/nov.pdf">Nov</a>'
    new = S.watch_reports(reps, tmp_path / "2", previous=tmp_path / "1" / "reports_seen.csv")
    assert [n["url"] for n in new] == ["https://cea.example/r/nov.pdf"]
