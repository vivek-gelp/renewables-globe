"""Spike: archive every CTUIL margin PDF linked from the index page and the archive page (monthly files since 2022), parse the Annex-C ones with the
totals check, and save the "Tentative Coordinates of RE PS" page for substation matching.

    python -m services.research.ctuil_spike --raw data/raw/ctuil --report spike_ctuil

Writes report.json (per PDF: kind, sha256, rows, totals check) and coordinates.html.
Re-runnable: PDFs are stored by hash.
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

from data.sources.ctuil import ARCHIVE_URL, INDEX_URL, UA, archive, list_pdfs, parse_pdf

COORDINATES_URL = "https://ctuil.in/Tentative-Coordinates-of-RE-PS"


def get(url: str) -> bytes:
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return r.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/ctuil")
    ap.add_argument("--report", default="spike_ctuil")
    a = ap.parse_args()
    out = Path(a.report)
    out.mkdir(parents=True, exist_ok=True)
    html = get(INDEX_URL).decode("utf-8", "replace")
    (out / "index.html").write_text(html)
    coords_html = get(COORDINATES_URL).decode("utf-8", "replace")
    (out / "coordinates.html").write_text(coords_html)
    archive_html = get(ARCHIVE_URL).decode("utf-8", "replace")
    (out / "archive.html").write_text(archive_html)  # its tables give each monthly file's month
    # files linked from the coordinates page (PDF or spreadsheet) are archived too
    docs = list_pdfs(html) + [d | {"kind": "coordinates"} for d in list_pdfs(coords_html, COORDINATES_URL)]
    seen = {d["url"] for d in docs}
    docs += [d | {"page": ARCHIVE_URL} for d in list_pdfs(archive_html, ARCHIVE_URL) if d["url"] not in seen]
    report = []
    for d in docs:
        entry = {k: d[k] for k in ("url", "title", "kind")}
        try:
            meta = archive(d, a.raw)
            entry["sha256"] = meta["sha256"]
            if d["kind"] == "annex-c":
                r = parse_pdf(meta["storage_path"])
                entry.update(as_of=str(r["as_of"]), rows=len(r["rows"]), checks=r["checks"])
        except Exception as e:  # spike: record and carry on
            entry["error"] = f"{type(e).__name__}: {e}"
        report.append(entry)
        print(entry.get("rows"), entry.get("checks", {}).get("ok"), entry.get("error", ""), d["title"])
    (out / "report.json").write_text(json.dumps(report, indent=2, default=str))


if __name__ == "__main__":
    main()
