"""Milestone-1 spike: archive CTUIL margin PDFs, parse each, report rows, formats and totals.

    python -m services.jobs.ctuil_spike --raw data/raw/ctuil --report spike_ctuil

Writes report.json (one entry per PDF: kind, as_of, pages, rows parsed, sample rows) and margins.csv.
Re-runnable: PDFs are stored by hash, so a second run downloads but does not duplicate.
"""
from __future__ import annotations

import argparse
import json
import urllib.request
from pathlib import Path

import pandas as pd

from data.sources.ctuil import adapter as ctuil


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/raw/ctuil")
    ap.add_argument("--report", default="spike_ctuil")
    a = ap.parse_args()
    out = Path(a.report)
    out.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(ctuil.INDEX_URL, headers=ctuil.UA), timeout=60) as r:
        html = r.read().decode("utf-8", "replace")
    (out / "index.html").write_text(html)
    docs = ctuil.list_pdfs(html)
    report, all_rows = [], []
    for d in docs:
        entry = {k: d[k] for k in ("url", "title", "kind", "as_of")}
        try:
            meta = ctuil.archive(d, a.raw)
            recs = ctuil.extract_tables(meta["storage_path"])
            entry.update(sha256=meta["sha256"], rows=len(recs), sample=recs[:3])
            for r in recs:
                all_rows.append({**r, "url": d["url"], "as_of": d["as_of"], "kind": d["kind"]})
        except Exception as e:  # spike: record and carry on
            entry["error"] = f"{type(e).__name__}: {e}"
        report.append(entry)
        print(entry.get("rows"), entry.get("error", ""), d["title"])
    (out / "report.json").write_text(json.dumps(report, indent=2, default=str))
    pd.DataFrame(all_rows).to_csv(out / "margins.csv", index=False)
    print(f"{len(docs)} PDFs, {len(all_rows)} rows")


if __name__ == "__main__":
    main()
