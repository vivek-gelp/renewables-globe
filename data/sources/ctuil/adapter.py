"""CTUIL connectivity-margin PDFs -> archived raw PDFs + extracted margin rows.

Source page: https://ctuil.in/renewable-energy (links to /uploads/assets/*Margin*.pdf).
Formats seen (desk research, 10 Dec 2026):
  * monthly "Summary Margin" (region totals; used for the totals check)
  * monthly "RE SS Margin" / "Non RE SS Margin" (per substation, up to Aug 2025)
  * irregular declarations since 13 Aug 2026 with solar-hour and non-solar-hour margins (Annex-C)
Reuse terms are NOT stated on the site (gate 4 open). Until confirmed we show the figures with a link
to the original PDF and do not resell the PDFs themselves.

Design: `extract_tables` (pdfplumber, needs the PDF) is kept apart from `rows_to_records` (pure, tested
with recorded rows) so a new layout is fixed by adding header aliases, not by rewriting the parser.
PARSER_VERSION goes into every row so results can be re-derived.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

PARSER_VERSION = "ctuil-0.1"
INDEX_URL = "https://ctuil.in/renewable-energy"
SOURCE = {
    "source_id": "ctuil-margin",
    "name": "CTUIL margins at ISTS substations",
    "url": INDEX_URL,
    "licence": "Terms not stated (to confirm)",
    "attribution": "Central Transmission Utility of India Ltd (CTUIL). Figures are indicative; see source PDF.",
    "commercial_ok": None,
}
UA = {"User-Agent": "re-products-ctuil-archiver/0.1"}

# ---------- fetch and archive ----------

PDF_LINK = re.compile(r'href="([^"]+?\.pdf)"', re.IGNORECASE)


def list_pdfs(index_html: str, base: str = INDEX_URL) -> list[dict]:
    out, seen = [], set()
    for href in PDF_LINK.findall(index_html):
        url = urllib.parse.urljoin(base, href.replace(" ", "%20"))
        name = urllib.parse.unquote(url.rsplit("/", 1)[-1])
        if "margin" not in name.lower() and "annex" not in name.lower():
            continue
        if url in seen:
            continue
        seen.add(url)
        out.append({"url": url, "title": name, "kind": classify(name), "as_of": date_in_name(name)})
    return out


def classify(name: str) -> str:
    n = name.lower()
    if "summary" in n:
        return "summary"
    if "non re" in n or "non-re" in n:
        return "non-re-ss-margin"
    if "re ss" in n or "re-ss" in n:
        return "re-ss-margin"
    if "annex" in n:
        return "annex-c" if "annex-c" in n or "annex c" in n else "other"
    return "other"


def date_in_name(name: str) -> str | None:
    m = re.search(r"(\d{2})[-_.](\d{2})[-_.](\d{4})", name)
    if not m:
        return None
    d, mth, y = map(int, m.groups())
    try:
        return dt.date(y, mth, d).isoformat()
    except ValueError:
        return None


def archive(doc: dict, raw_dir: str | Path) -> dict:
    """Download one PDF untouched, store by sha256, write a manifest next to it. Safe to re-run."""
    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(doc["url"], headers=UA), timeout=120) as r:
        body = r.read()
    if not body.startswith(b"%PDF"):
        raise ValueError(f"not a PDF: {doc['url']}")
    sha = hashlib.sha256(body).hexdigest()
    path = raw_dir / f"{sha[:16]}.pdf"
    if not path.exists():
        path.write_bytes(body)
    meta = {**doc, "sha256": sha, "storage_path": str(path), "fetched_at": dt.datetime.now(dt.UTC).isoformat()}
    path.with_suffix(".json").write_text(json.dumps(meta, indent=2))
    return meta


# ---------- parse ----------

HEADER_ALIASES = {
    "name": ["name of substation", "name of ists substation", "substation", "pooling station", "name of s/s", "ists s/s"],
    "region": ["region"],
    "state": ["state"],
    "voltage_kv": ["voltage", "kv level", "voltage level"],
    "margin_solar_mw": ["solar hour", "solar hours"],
    "margin_nonsolar_mw": ["non-solar hour", "non solar hour", "non-solar hours", "non solar hours"],
    "margin_total_mw": ["available connectivity margin", "margin available", "available margin", "margin (mw)"],
    "granted_mw": ["connectivity granted", "granted/agreed", "granted"],
    "under_process_mw": ["under process"],
    "bays_free": ["bays available", "spare bays", "no. of bays", "bays"],
    "remarks": ["remarks", "remark"],
}
# when two aliases both match a header, the more specific field wins
PRIORITY = ["margin_nonsolar_mw", "margin_solar_mw", "under_process_mw", "granted_mw", "margin_total_mw",
            "bays_free", "voltage_kv", "region", "state", "remarks", "name"]
NUM = re.compile(r"-?\d+(?:\.\d+)?")


def map_header(cells: list[str | None]) -> dict[int, str]:
    mapping: dict[int, str] = {}
    for i, c in enumerate(cells):
        h = re.sub(r"\s+", " ", (c or "").lower()).strip()
        if not h:
            continue
        for field in PRIORITY:
            if field in mapping.values():
                continue
            if any(a in h for a in HEADER_ALIASES[field]):
                mapping[i] = field
                break
    return mapping


def to_number(s: str | None) -> float | None:
    if s is None:
        return None
    s = s.replace(",", "")
    m = NUM.search(s)
    return float(m.group()) if m else None


def rows_to_records(table: list[list[str | None]], page: int) -> list[dict]:
    """One table (first rows = header, possibly two header lines) -> margin records.

    Region/subtotal/total lines are dropped; a row needs a substation name and at least one number.
    """
    if not table:
        return []
    header_rows = 1
    mapping = map_header(table[0])
    if len(table) > 1:  # two-line headers: merge the second line where it adds fields
        merged = [" ".join(filter(None, [a, b])) for a, b in zip(table[0], table[1], strict=False)]
        m2 = map_header(merged)
        if len(m2) > len(mapping):
            mapping, header_rows = m2, 2
    if "name" not in mapping.values():
        return []
    out = []
    current_region = None
    for row in table[header_rows:]:
        cells = {f: (row[i] if i < len(row) else None) for i, f in mapping.items()}
        name = (cells.get("name") or "").replace("\n", " ").strip()
        low = name.lower()
        if not name:
            continue
        if low.endswith("region") or low in {"nr", "wr", "sr", "er", "ner"}:
            current_region = name
            continue
        if low.startswith(("total", "sub-total", "subtotal", "grand total")):
            continue
        rec = {
            "name": name,
            "region": (cells.get("region") or current_region),
            "state": cells.get("state"),
            "voltage_kv": int(to_number(cells.get("voltage_kv"))) if to_number(cells.get("voltage_kv")) else None,
            "remarks": cells.get("remarks"),
            "page": page,
            "row_text": " | ".join("" if c is None else str(c).replace("\n", " ") for c in row),
            "parsed_with": PARSER_VERSION,
        }
        for f in ["margin_solar_mw", "margin_nonsolar_mw", "margin_total_mw", "granted_mw", "under_process_mw"]:
            rec[f] = to_number(cells.get(f))
        b = to_number(cells.get("bays_free"))
        rec["bays_free"] = int(b) if b is not None else None
        if all(rec[f] is None for f in ["margin_solar_mw", "margin_nonsolar_mw", "margin_total_mw"]):
            continue
        out.append(rec)
    return out


def extract_tables(pdf_path: str | Path) -> list[dict]:
    import pdfplumber

    recs = []
    with pdfplumber.open(pdf_path) as pdf:
        for pno, page in enumerate(pdf.pages, start=1):
            for table in page.extract_tables():
                recs.extend(rows_to_records(table, pno))
    return recs


def check_totals(records: list[dict], summary_total_mw: float, field: str = "margin_total_mw", tol: float = 0.02) -> dict:
    """Framework rule: compare the sum of extracted rows with the total printed in the PDF."""
    s = sum(r[field] or 0 for r in records)
    err = abs(s - summary_total_mw) / summary_total_mw if summary_total_mw else 0.0
    return {"extracted_sum": s, "printed_total": summary_total_mw, "rel_error": err, "ok": err <= tol}
