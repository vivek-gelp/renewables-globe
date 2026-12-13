"""CTUIL margin PDFs: list, classify and archive them untouched. Parsing is in annex_c.py.

Source page: https://ctuil.in/renewable-energy (links to /uploads/assets/*Margin*.pdf).
Formats seen (desk research, 10 Dec 2026):
  * monthly "Summary Margin" (region totals; used for the totals check)
  * monthly "RE SS Margin" / "Non RE SS Margin" (per substation, up to Aug 2025)
  * irregular declarations since 13 Aug 2026 with solar-hour and non-solar-hour margins (Annex-C)
Reuse terms are NOT stated on the site (gate 4 open). Until confirmed we show the figures with a link
to the original PDF and do not resell the PDFs themselves.

Older monthly formats (to Aug 2025) are not parsed yet: only the Annex-C layout used since 13 Aug 2026
has a parser with real-sample tests.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import urllib.parse
import urllib.request
from pathlib import Path

INDEX_URL = "https://ctuil.in/renewable-energy"
ARCHIVE_URL = "https://ctuil.in/renewable-energy-ol"  # monthly margin and bay files, Aug 2022 to Aug 2025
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

# words in the file names of margin, summary, bay-allocation and coordinates PDFs (current and archive page)
LINK_WORDS = ("margin", "annex", "coordinat", "summary", "re ss", "allocation of bays", "bay allocation")
PDF_LINK = re.compile(r'href="([^"]+?\.pdf)"', re.IGNORECASE)


CTUIL_HOSTS = ("ctuil.in", "www.ctuil.in")


def ctuil_url(url: str) -> bool:
    """Only http(s) links on CTUIL's own host: these URLs end up in hrefs on the site and in the feed."""
    u = urllib.parse.urlsplit(url)
    return u.scheme in ("https", "http") and (u.hostname or "").lower() in CTUIL_HOSTS


def list_pdfs(index_html: str, base: str = INDEX_URL, allowed=ctuil_url) -> list[dict]:
    out, seen = [], set()
    for href in PDF_LINK.findall(index_html):
        url = urllib.parse.urljoin(base, href.replace(" ", "%20"))
        if not allowed(url):
            continue
        name = urllib.parse.unquote(url.rsplit("/", 1)[-1])
        if not any(k in name.lower() for k in LINK_WORDS):
            continue
        if url in seen:
            continue
        seen.add(url)
        out.append({"url": url, "title": name, "kind": classify(name), "as_of": date_in_name(name)})
    return out


def classify(name: str) -> str:
    n = name.lower()
    if re.search(r"annex(ure)?[-_ ]?c\b|annex(ure)?-c[._ ]", n):
        return "annex-c"
    if "summary" in n:
        return "summary"
    if "allocation of bays" in n or "bay allocation" in n:
        return "bay-allocation"
    if "status of margins" in n:
        return "status-margins"
    if "non re" in n or "non-re" in n:
        return "non-re-ss-margin"
    if "re ss" in n or "re-ss" in n:
        return "re-ss-margin"
    return "other"


def date_in_name(name: str) -> str | None:
    m = re.search(r"(\d{2})[-_.](\d{2})[-_.](\d{4})", name) or re.search(r"(?<!\d)(\d{2})(\d{2})(20\d{2})(?!\d)", name)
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
    with urllib.request.urlopen(urllib.request.Request(doc["url"], headers=UA), timeout=60) as r:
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
