"""Parser for CTUIL's monthly "RE SS Margin" / "Cluster wise RE SS Margin" PDFs (May 2023 to Aug 2025).

Layout (checked on every archived month): a header row of column groups
  Sl./Sr. No. | Pooling Station | [State] | RE Potential (1 or 3 cols) | Expected CoD | Connectivity
  Granted/Agreed (220, 400, Total) | Connectivity Under Process (220, 400, Total) | Margin for Connectivity
  (220, 400, Total) | [Additional Margin ... (220, 400, Total)] | Effectiveness of GNA ...
then a row of detail labels. Data rows are numbered ("1", "2") for a pooling station or complex and
lettered ("a", "b") for the stations inside a complex; region, section ("A. Existing ..."), "Sub-Total"
and "Total (NR)" rows carry no number. The last table has "Total (All India)".

Columns are found by group words, never by position. The totals check: the numbered rows' "Margin for
Connectivity" total must equal the printed All-India total (or, in files without one, the sum of the
printed region totals). One margin per station: these files predate the solar / non-solar hour split
of Aug 2026, so the figure applies to any hour.
"""
from __future__ import annotations

import re
from pathlib import Path

from .annex_c import _norm, number

PARSER_VERSION = "ctuil-monthly-re-1"
FIELDS = ("granted", "under_process", "margin")


def label_columns(group_row: list, detail_row: list) -> dict[int, str]:
    groups, cur = [], ""
    for g in group_row:
        if g:
            cur = _norm(g)
        groups.append(cur)
    out: dict[int, str] = {}
    detail = [_norm(x) for x in detail_row] + [""] * len(groups)
    for i, g in enumerate(groups):
        d = detail[i]
        field = None
        if g.startswith(("sl", "sr")) and i == 0:
            field = "no"
        elif g.startswith("pooling station") or g == "name of pooling station":
            field = "name"
        elif g == "state":
            field = "state"
        elif g.startswith("connectivity granted"):
            field = "granted"
        elif g.startswith("connectivity under process"):
            field = "under_process"
        elif g.startswith(("margin for connectivity", "available margin", "margin available")):
            field = "margin"
        if field in FIELDS:
            if "220" in d:
                field += "_220"
            elif "400" in d:
                field += "_400"
            elif "total" in d or not d:
                field += "_mw"
            else:
                continue
        if field:
            out[i] = field
    return out


def _header_at(table: list[list]) -> int | None:
    for i, row in enumerate(table[:6]):
        if row and _norm(row[0]).startswith(("sl. no", "sr. no", "sl no", "s. no", "s.no")):
            return i
    return None


def parse_tables(pages: list[list[list[list]]]) -> dict:
    rows, totals, all_india = [], [], None
    mapping: dict[int, str] | None = None
    parent = None
    for pno, tables in enumerate(pages, start=1):
        for table in tables:
            h = _header_at(table)
            if h is not None and h + 1 < len(table):
                mapping = label_columns(table[h], table[h + 1])
                body = table[h + 2:]
            else:
                body = table
            if not mapping or "margin_mw" not in mapping.values():
                continue
            for raw in body:
                cells = {f: (raw[i] if i < len(raw) else None) for i, f in mapping.items()}
                no = _norm(cells.get("no"))
                name = re.sub(r"\s+", " ", (cells.get("name") or "")).strip()
                first = _norm(raw[0] if raw else "")
                label = f"{first} {_norm(name)}".strip()
                rec = {f: number(cells.get(f)) for f in mapping.values() if f not in ("no", "name", "state")}
                if "total" in label:
                    rec["label"] = label
                    if "all india" in label:
                        all_india = rec
                    elif "sub" not in label:
                        totals.append(rec)
                    continue
                if not name or not re.fullmatch(r"\d+|[a-z]|[ivx]+", no or ""):
                    continue
                level = "station" if no.isdigit() else "part"
                rec.update(name=name, display_name=name.replace("*", "").strip(), state=(cells.get("state") or "").strip() or None,
                           level=level, page=pno, parsed_with=PARSER_VERSION,
                           row_text=" | ".join("" if c is None else str(c).replace("\n", " ") for c in raw))
                if level == "station":
                    parent = name
                    rec["parent"] = None
                else:
                    rec["parent"] = parent
                rows.append(rec)
    return {"rows": rows, "region_totals": totals, "total": all_india}


def totals_check(parsed: dict, tol_mw: float = 1.0) -> dict:
    top = [r for r in parsed["rows"] if r["level"] == "station"]
    extracted = sum(r.get("margin_mw") or 0 for r in top)
    if parsed.get("total") and parsed["total"].get("margin_mw") is not None:
        printed, basis = parsed["total"]["margin_mw"], "All India total"
    elif parsed["region_totals"]:
        printed, basis = sum(t.get("margin_mw") or 0 for t in parsed["region_totals"]), "sum of region totals"
    else:
        return {"ok": False, "reason": "no total row found"}
    diff = round(extracted - printed, 1)
    return {"ok": abs(diff) <= tol_mw, "basis": basis, "extracted": round(extracted, 1), "printed": printed, "diff": diff,
            "stations": len(top), "parts": len(parsed["rows"]) - len(top)}


def parse_pdf(path: str | Path) -> dict:
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        pages = [p.extract_tables() for p in pdf.pages]
    out = parse_tables(pages)
    out["checks"] = totals_check(out)
    return out


# ---------- cleaned extract (raw PDFs stay in project files data-raw/ctuil; see README) ----------

CLEANED = Path(__file__).parent / "cleaned" / "re_ss_monthly.csv.gz"
COLUMNS = ["as_of", "name", "display_name", "state", "level", "parent", "granted_mw", "under_process_mw", "margin_mw",
           "margin_220", "margin_400", "page", "url", "sha256", "row_text", "parsed_with"]


def _upload_stamp(title: str) -> int:
    m = re.match(r"(\d{10,13})", title)
    return int(m.group(1)) if m else 0


def extract_dir(raw_dir: str | Path) -> tuple[list[dict], list[dict]]:
    """Every archived monthly RE SS file in raw_dir (with its manifest JSON) -> rows of the files that pass
    their own totals check. One file per month: a revision (later upload) replaces the first issue.
    Returns (rows, report); the report lists every file with its check and whether it was used."""
    import json

    files = []
    for meta_path in sorted(Path(raw_dir).glob("*.json")):
        meta = json.loads(meta_path.read_text())
        if not isinstance(meta, dict) or meta.get("kind") != "re-ss-margin":
            continue
        files.append((meta, meta_path.with_suffix(".pdf")))
    report, by_month = [], {}
    for meta, pdf in files:
        entry = {"title": meta["title"], "url": meta["url"], "as_of": meta.get("as_of"), "sha256": meta.get("sha256")}
        try:
            parsed = parse_pdf(pdf)
            entry["checks"] = parsed["checks"]
        except Exception as e:  # noqa: BLE001 - recorded, file not used
            entry["checks"] = {"ok": False, "reason": f"{type(e).__name__}: {e}"}
            parsed = None
        if not entry["as_of"]:
            entry["checks"] = {**entry["checks"], "ok": False, "reason": "no date in the file name"}
        report.append(entry)
        if parsed and entry["checks"]["ok"]:
            best = by_month.get(entry["as_of"])
            if best is None or _upload_stamp(meta["title"]) > _upload_stamp(best[0]["title"]):
                by_month[entry["as_of"]] = (meta, parsed)
    rows = []
    for as_of, (meta, parsed) in sorted(by_month.items()):
        for r in parsed["rows"]:
            rows.append({**r, "as_of": as_of, "url": meta["url"], "sha256": meta["sha256"]})
    used = {m["url"] for m, _ in by_month.values()}
    for e in report:
        e["used"] = e["url"] in used
    return rows, report


def load(path: str | Path = CLEANED) -> list[dict]:
    """Cleaned monthly rows (numbers as floats, page as int) plus the manifest's per-month All-India totals."""
    import csv
    import gzip

    with gzip.open(path, "rt", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        for k in ("granted_mw", "under_process_mw", "margin_mw", "margin_220", "margin_400"):
            r[k] = float(r[k]) if r[k] not in ("", None) else None
        r["page"] = int(r["page"])
        r["parent"] = r["parent"] or None
    return rows


def totals(path: str | Path = CLEANED) -> list[dict]:
    """All-India printed margin per month used (from the manifest), oldest first."""
    import json

    man = json.loads(Path(path).with_name("re_ss_monthly_manifest.json").read_text())
    return sorted(({"as_of": f["as_of"], "margin_mw": f["checks"]["printed"], "url": f["url"]}
                   for f in man["files"] if f.get("used")), key=lambda x: x["as_of"])


def main(raw_dir: str):
    import csv
    import gzip
    import json

    rows, report = extract_dir(raw_dir)
    if len({r["as_of"] for r in rows}) < 12:
        raise SystemExit(f"only {len({r['as_of'] for r in rows})} months passed their totals check; not writing")
    CLEANED.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(CLEANED, "wt", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    CLEANED.with_name("re_ss_monthly_manifest.json").write_text(json.dumps(
        {"parser": PARSER_VERSION, "raw_location": "project files data-raw/ctuil (spike-results/history-2-ctuil, 12 Dec 2026)",
         "months": sorted({r["as_of"] for r in rows}), "rows": len(rows), "files": report}, indent=2, default=str))
    print(f"{len(rows)} rows from {len({r['as_of'] for r in rows})} months; "
          f"{sum(not e['checks']['ok'] for e in report)} files failed their totals check (listed in the manifest)")


if __name__ == "__main__":
    import sys

    main(sys.argv[1])
