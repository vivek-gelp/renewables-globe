"""Job: look for new CTUIL Annex-C declarations on https://ctuil.in/renewable-energy.

Lists the page's Annex-C PDFs, compares them with the archived declarations in
data/sources/ctuil/archive, downloads any new one untouched, and runs the parser with its totals check.
With --add, a new PDF that passes is copied (with its fetch manifest) into the samples folder, so the
next site build includes it and services/jobs/watch_changes reports what changed.

Runs daily in GitHub Actions (.github/workflows/ctuil-watch.yml), which commits a passing file to a
ctuil-watch/<date> branch and opens an issue; the file reaches the live site only through a reviewed PR.

    python -m services.jobs.check_ctuil --archive data/sources/ctuil/archive --raw out/ctuil-new --report out/ctuil-watch.json [--add]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import urllib.request
from pathlib import Path

from data.sources.ctuil import INDEX_URL, UA, archive, ctuil_url, list_pdfs, parse_pdf


def known_urls(samples: Path) -> set[str]:
    out = set()
    for meta in samples.glob("*.json"):
        try:
            m = json.loads(meta.read_text())
        except (OSError, ValueError):
            continue
        if isinstance(m, dict) and m.get("url"):
            out.add(m["url"])
    return out


def check(index_html: str, samples: str | Path, raw_dir: str | Path, add: bool = False, base: str = INDEX_URL,
          allowed=ctuil_url) -> dict:
    """samples: the archive folder of served declarations (data/sources/ctuil/archive)."""
    samples = Path(samples)
    listed = [d for d in list_pdfs(index_html, base, allowed) if d["kind"] == "annex-c"]
    if not listed:
        raise RuntimeError("no Annex-C links on the CTUIL page: the page layout may have changed")
    known = known_urls(samples)
    found = []
    for d in listed:
        if d["url"] in known:
            continue
        meta = archive(d, raw_dir)
        try:
            parsed = parse_pdf(meta["storage_path"])
            ok = bool(parsed["checks"]["ok"]) and parsed["as_of"] is not None
            rec = {"url": d["url"], "title": d["title"], "sha256": meta["sha256"], "ok": ok,
                   "as_of": parsed["as_of"].isoformat() if parsed["as_of"] else None, "rows": len(parsed["rows"]),
                   "checks": parsed["checks"]}
        except Exception as e:  # a PDF we cannot parse is reported, never published
            rec = {"url": d["url"], "title": d["title"], "sha256": meta["sha256"], "ok": False, "error": repr(e)[:300]}
        if rec["ok"] and add:
            src = Path(meta["storage_path"])
            dst = samples / src.name
            shutil.copyfile(src, dst)
            dst.with_suffix(".json").write_text(json.dumps({**meta, "storage_path": f"data/raw/ctuil/{src.name}"}, indent=2))
            rec["added"] = str(dst)
        found.append(rec)
    return {"checked_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "page": base,
            "listed": len(listed), "known": len(known), "new": found,
            "new_ok": [r for r in found if r["ok"]], "new_failed": [r for r in found if not r["ok"]]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", dest="samples", default="data/sources/ctuil/archive")
    ap.add_argument("--raw", default="out/ctuil-new")
    ap.add_argument("--report", default="out/ctuil-watch.json")
    ap.add_argument("--html", help="a saved copy of the CTUIL page (tests); default fetches it")
    ap.add_argument("--add", action="store_true", help="copy new passing PDFs into the samples folder")
    a = ap.parse_args()
    if a.html:
        html = Path(a.html).read_text()
    else:
        with urllib.request.urlopen(urllib.request.Request(INDEX_URL, headers=UA), timeout=90) as r:
            html = r.read().decode("utf-8", "replace")
    rep = check(html, a.samples, a.raw, a.add)
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(rep, indent=2, default=str))
    print(json.dumps({k: rep[k] for k in ("listed", "known")} | {"new_ok": len(rep["new_ok"]), "new_failed": len(rep["new_failed"])}))


if __name__ == "__main__":
    main()
