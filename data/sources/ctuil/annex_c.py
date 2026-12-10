"""Parser for CTUIL "Annex-C: substation-wise solar / non-solar connectivity and margins" (Aug 2026 onwards).

Layout (checked on the 13 Aug 2026, 1 Oct 2026 and latest "Annexure-C" PDFs):
  row 0: column groups  Substation | Region | State | Potential | Connectivity granted/agreed (4 cols)
         | [Substation capacity (4 cols), newest only] | Balance Margins at Substation (4 cols)
         | Under process applications (3 or 4 cols)
  row 1: detail labels inside each group (Solar Hour Access, Non-Solar Hour Access, spare 220/400 kV bays...)
  then one row per substation (or bus section), with "Subtotal (<state|region>)" and a final "Total" row.
Columns are found by group + detail words, never by position, so the added "Substation capacity"
group does not shift anything. "NA" means not yet determined (system yet to be identified) and stays
empty; "Nil", "-" and "" in a number column mean zero only where CTUIL prints them in a data row.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

PARSER_VERSION = "ctuil-annex-c-1"

NA = {"na", "n/a", "tbd"}
ZERO = {"nil", "-", "--", "–"}


def _norm(s: str | None) -> str:
    s = (s or "").replace("\n", " ").lower()
    s = re.sub(r"non-\s+", "non-", s)
    s = re.sub(r"non\s+solar", "non-solar", s)
    return re.sub(r"\s+", " ", s).strip()


def label_columns(group_row: list, detail_row: list) -> dict[int, str]:
    """Map column index -> field name from the two header rows."""
    groups, cur = [], ""
    for g in group_row:
        if g:
            cur = _norm(g)
        groups.append(cur)
    out: dict[int, str] = {}
    for i, (g, d) in enumerate(zip(groups, [_norm(x) for x in detail_row] + [""] * len(groups), strict=False)):
        if i >= len(group_row):
            break
        if g.startswith("substation") and not d and i == 0:
            out[i] = "name"
        elif g == "region":
            out[i] = "region"
        elif g == "state":
            out[i] = "state"
        elif g.startswith("potential"):
            out[i] = "potential_mw"
        elif g.startswith("connectivity granted"):
            if "non-solar" in d:
                out[i] = "granted_nonsolar_mw"
            elif "solar" in d:
                out[i] = "granted_solar_mw"
            elif "220" in d:
                out[i] = "bays_allocated_220"
            elif "400" in d:
                out[i] = "bays_allocated_400"
        elif g.startswith("balance margin"):
            if "non-solar" in d:
                out[i] = "margin_nonsolar_mw"
            elif "solar" in d:
                out[i] = "margin_solar_mw"
            elif "220" in d:
                out[i] = "bays_free_220"
            elif "400" in d:
                out[i] = "bays_free_400"
        elif g.startswith("under process"):
            if "solar component" in d and "non-solar" not in d:
                out[i] = "under_process_solar_mw"
            elif "non-solar" in d and "component" in d:
                out[i] = "under_process_nonsolar_41_mw"
            elif "rofr" in d:
                out[i] = "under_process_rofr_mw"
            elif "total" in d or "non-solar hour access" in d:
                out[i] = "under_process_nonsolar_total_mw"
    return out


def number(cell: str | None) -> float | None:
    if cell is None:
        return None
    s = cell.strip().lower().replace(",", "")
    if s in NA:
        return None
    if s in ZERO or s == "":
        return 0.0
    m = re.fullmatch(r"-?\d+(\.\d+)?", s)
    return float(s) if m else None


NUMERIC = {"potential_mw", "granted_solar_mw", "granted_nonsolar_mw", "bays_allocated_220", "bays_allocated_400",
           "margin_solar_mw", "margin_nonsolar_mw", "bays_free_220", "bays_free_400", "under_process_solar_mw",
           "under_process_nonsolar_41_mw", "under_process_rofr_mw", "under_process_nonsolar_total_mw"}


def find_header(table: list[list]) -> int | None:
    for i, row in enumerate(table[:6]):
        if row and _norm(row[0]) == "substation":
            return i
    return None


def parse_tables(pages: list[list[list[list]]]) -> dict:
    """pages = [page][table][row][cell] as pdfplumber returns. Returns rows, subtotals and the Total row."""
    rows, subtotals, total = [], [], None
    mapping: dict[int, str] | None = None
    for pno, tables in enumerate(pages, start=1):
        for table in tables:
            h = find_header(table)
            if h is not None and h + 1 < len(table):
                mapping = label_columns(table[h], table[h + 1])
                body = table[h + 2:]
            else:
                body = table
            if not mapping or "name" not in mapping.values():
                continue
            for raw in body:
                cells = {f: (raw[i] if i < len(raw) else None) for i, f in mapping.items()}
                name = re.sub(r"\s+", " ", (cells.get("name") or "")).strip()
                if not name:
                    continue
                rec = {"name": name, "page": pno, "row_text": " | ".join("" if c is None else str(c).replace("\n", " ") for c in raw),
                       "parsed_with": PARSER_VERSION}
                for f in mapping.values():
                    if f in NUMERIC:
                        rec[f] = number(cells.get(f))
                    elif f != "name":
                        rec[f] = (cells.get(f) or "").strip() or None
                low = name.lower()
                # page titles ("Details of solar and non-solar hour access...", "(Date: 13.08.2026)")
                # repeat on every page of some PDFs and land in the name column: no region, no numbers
                if not rec.get("region") and all(rec.get(f) is None for f in mapping.values() if f in NUMERIC) \
                        and low not in ("total",) and not low.startswith(("subtotal", "sub-total")):
                    continue
                if low == "total":
                    total = rec
                elif low.startswith("subtotal") or low.startswith("sub-total"):
                    subtotals.append(rec)
                else:
                    rec["system_identified"] = "yet to be identified" not in low
                    rec["display_name"] = re.sub(r"\s*\((system )?yet to be identified\)", "", name, flags=re.I).strip()
                    rows.append(rec)
    return {"rows": rows, "subtotals": subtotals, "total": total}


DATE = re.compile(r"Date:\s*(\d{1,2})\.(\d{1,2})\.(\d{4})")


def parse_pdf(path: str | Path) -> dict:
    import pdfplumber

    with pdfplumber.open(path) as pdf:
        first_text = pdf.pages[0].extract_text() or ""
        pages = [p.extract_tables() for p in pdf.pages]
    m = DATE.search(first_text)
    as_of = dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
    out = parse_tables(pages)
    out["as_of"] = as_of
    out["checks"] = totals_check(out)
    return out


SUMMED = ["granted_solar_mw", "granted_nonsolar_mw", "margin_solar_mw", "margin_nonsolar_mw"]


def totals_check(parsed: dict, tol_mw: float = 1.0) -> dict:
    """Framework rule: the sum of extracted substation rows must equal the PDF's own Total row."""
    total = parsed.get("total")
    if not total:
        return {"ok": False, "reason": "no Total row found"}
    res = {"ok": True, "fields": {}}
    for f in SUMMED:
        if total.get(f) is None:
            continue
        s = sum(r.get(f) or 0 for r in parsed["rows"])
        diff = s - total[f]
        res["fields"][f] = {"extracted": round(s, 1), "printed": total[f], "diff": round(diff, 1)}
        if abs(diff) > tol_mw:
            res["ok"] = False
    return res
