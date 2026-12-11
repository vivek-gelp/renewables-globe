"""Pure parsing for the weekly source scan. No network here: services/jobs/scan_sources.py fetches,
these functions turn responses into candidate rows, so they can be tested on saved samples.

A candidate is a web address that looks like a grid or plant data source and is not yet in the register.
Candidates are never trusted automatically; a person reviews them.
"""
from __future__ import annotations

import hashlib
import re
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse

CANDIDATE_COLUMNS = ["url", "title", "countries", "found_via", "found_on", "score", "reason"]

# Words that suggest a page or dataset holds grid or plant data, in the main languages of the register.
KEYWORDS = [
    "power plant", "power station", "generating unit", "generation", "installed capacity", "transmission",
    "substation", "grid", "transparency", "open data", "opendata", "dataset", "api", "renewable", "solar",
    "wind", "photovoltaic", "interconnection", "queue", "hosting capacity", "connection capacity", "register",
    # de, fr, es/pt, it, nl
    "kraftwerk", "netz", "anlagen", "centrale", "réseau", "données", "datos", "dados", "usina", "central eléctrica",
    "red eléctrica", "impianti", "rete", "elektriciteit", "net",
]
STRONG = ["power plant", "power station", "installed capacity", "transmission", "substation", "transparency",
          "kraftwerk", "usina", "impianti", "hosting capacity", "connection capacity", "interconnection queue"]
SKIP_HOSTS = ("facebook.com", "twitter.com", "x.com", "linkedin.com", "youtube.com", "instagram.com", "wikipedia.org",
              "google.com", "apple.com", "microsoft.com", "whatsapp.com", "t.me", "flickr.com", "mailto")
SKIP_EXT = (".jpg", ".jpeg", ".png", ".gif", ".svg", ".css", ".js", ".ico", ".mp4", ".zip")

# Country-code top-level domains -> ISO3, for guessing a candidate's country. Generic TLDs give no guess.
TLD_ISO3 = {
    "in": "IND", "de": "DEU", "fr": "FRA", "es": "ESP", "it": "ITA", "uk": "GBR", "nl": "NLD", "be": "BEL", "dk": "DNK",
    "no": "NOR", "se": "SWE", "fi": "FIN", "pl": "POL", "pt": "PRT", "ie": "IRL", "at": "AUT", "ch": "CHE", "tr": "TUR",
    "au": "AUS", "nz": "NZL", "jp": "JPN", "kr": "KOR", "cn": "CHN", "tw": "TWN", "vn": "VNM", "ph": "PHL", "id": "IDN",
    "th": "THA", "my": "MYS", "sg": "SGP", "pk": "PAK", "bd": "BGD", "lk": "LKA", "np": "NPL", "sa": "SAU", "ae": "ARE",
    "za": "ZAF", "eg": "EGY", "ma": "MAR", "ke": "KEN", "ng": "NGA", "gh": "GHA", "br": "BRA", "cl": "CHL", "ar": "ARG",
    "co": "COL", "pe": "PER", "mx": "MEX", "ca": "CAN", "gr": "GRC", "ro": "ROU", "cz": "CZE", "hu": "HUN", "ua": "UKR",
    "il": "ISR", "jo": "JOR", "om": "OMN", "qa": "QAT", "kw": "KWT", "uz": "UZB", "kz": "KAZ", "et": "ETH", "tz": "TZA",
}


def host(url: str) -> str:
    h = urlparse(url).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def site_key(url: str) -> str:
    """Registrable-ish part of a host: 'data.rte-france.com' -> 'rte-france.com', 'cea.nic.in' -> 'cea.nic.in'."""
    parts = host(url).split(".")
    if len(parts) >= 3 and (parts[-2] in {"co", "com", "gov", "org", "ac", "nic", "net", "go", "gob", "gouv"}):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def guess_country(url: str) -> str:
    tld = host(url).rsplit(".", 1)[-1]
    return TLD_ISO3.get(tld, "")


def score(text: str) -> tuple[int, str]:
    t = text.lower()
    hits = [k for k in KEYWORDS if re.search(r"(?<![a-zà-ü])" + re.escape(k) + r"s?(?![a-zà-ü])", t)]
    strong = [k for k in hits if k in STRONG]
    return len(hits) + 2 * len(strong), ";".join(hits[:6])


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self._href, self._text = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href, self._text = dict(attrs).get("href"), []

    def handle_data(self, data):
        if self._href is not None:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href:
            self.links.append((self._href, " ".join("".join(self._text).split())))
            self._href = None


def outbound_candidates(html: str, page_url: str, known_sites: set[str], found_on: str, min_score: int = 3) -> list[dict]:
    """Links on a registered page that point to other sites and look like data sources."""
    p = _Links()
    try:
        p.feed(html)
    except Exception:  # broken HTML: keep what was parsed
        pass
    out, seen = [], set()
    for href, text in p.links:
        try:
            url = urljoin(page_url, href).split("#")[0]
            host(url)
        except ValueError:  # e.g. 'http://[broken' in a page
            continue
        if not url.startswith(("http://", "https://")) or url.lower().endswith(SKIP_EXT):
            continue
        h = host(url)
        if any(s in h for s in SKIP_HOSTS) or site_key(url) in known_sites or site_key(url) == site_key(page_url):
            continue
        s, why = score(f"{text} {url.replace('-', ' ').replace('_', ' ')}")
        if s < min_score or site_key(url) in seen:
            continue
        seen.add(site_key(url))
        out.append({"url": url, "title": text[:120], "countries": guess_country(url), "found_via": "link",
                    "found_on": found_on, "score": s, "reason": why})
    return out


def ckan_candidates(payload: dict, portal: str, country: str, known_sites: set[str], known_urls: set[str]) -> list[dict]:
    """CKAN package_search response -> candidates (one per dataset page)."""
    out = []
    base = portal.split("/api/")[0]
    for pkg in (payload.get("result") or {}).get("results", []):
        url = pkg.get("url") or ""
        if not url.startswith("http") or site_key(url) == site_key(base):
            url = f"{base}/dataset/{pkg.get('name')}"
        if url.rstrip("/") in known_urls:
            continue
        title = pkg.get("title") or pkg.get("name") or ""
        s, why = score(f"{title} {pkg.get('notes') or ''}")
        if s < 3:
            continue
        cc = country
        if not cc and " - " in title:  # energydata.info titles start with the country: 'Tanzania - ...'
            cc = ";".join(to_iso3(title.split(" - ", 1)[0], load_country_names()))
        out.append({"url": url, "title": title[:120], "countries": cc or guess_country(url), "found_via": "ckan",
                    "found_on": base, "score": s, "reason": why})
    return out


def github_candidates(payload: dict, known_urls: set[str]) -> list[dict]:
    """GitHub search/repositories response -> candidates."""
    out = []
    for repo in payload.get("items", []):
        url = repo.get("html_url", "")
        if not url or url in known_urls or repo.get("fork") or repo.get("archived"):
            continue
        text = f"{repo.get('name', '')} {repo.get('description') or ''} {' '.join(repo.get('topics') or [])}"
        s, why = score(text.replace("-", " ").replace("_", " "))
        if s < 3:
            continue
        out.append({"url": url, "title": (repo.get("description") or repo.get("full_name") or "")[:120], "countries": "",
                    "found_via": "github", "found_on": "api.github.com", "score": s, "reason": why})
    return out


def zenodo_candidates(payload: dict, known_urls: set[str]) -> list[dict]:
    """Zenodo /api/records response -> candidates."""
    out = []
    for rec in (payload.get("hits") or {}).get("hits", []):
        url = (rec.get("links") or {}).get("self_html") or (rec.get("links") or {}).get("html") or ""
        if not url or url in known_urls:
            continue
        md = rec.get("metadata") or {}
        title = md.get("title") or ""
        s, why = score(f"{title} {' '.join(md.get('keywords') or [])}")
        if s < 3:
            continue
        out.append({"url": url, "title": title[:120], "countries": "", "found_via": "zenodo", "found_on": "zenodo.org",
                    "score": s, "reason": why})
    return out


def fingerprint(body: bytes) -> str:
    """Hash of a page's visible text, without scripts, tags, digits or long tokens, so session ids, nonces,
    dates and counters alone do not count as a change."""
    t = re.sub(rb"(?is)<(script|style|noscript)\b.*?</\1>", b" ", body)
    t = re.sub(rb"(?s)<[^>]*>", b" ", t)
    t = re.sub(rb"[A-Za-z0-9_+/=-]{24,}|\d+", b"", t)
    return hashlib.sha256(b" ".join(t.split())).hexdigest()[:16]


def merge_candidates(lists: list[list[dict]], known_sites: set[str]) -> list[dict]:
    """One candidate per site (highest score wins), not already registered, best first."""
    best: dict[str, dict] = {}
    for c in (c for lst in lists for c in lst):
        k = c["url"].rstrip("/") if c["found_via"] in {"github", "zenodo", "ckan"} else site_key(c["url"])
        if c["found_via"] == "link" and k in known_sites:
            continue
        if k not in best or c["score"] > best[k]["score"]:
            best[k] = c
    return sorted(best.values(), key=lambda c: (-c["score"], c["url"]))



_MD_LINK = re.compile(r"\[([^\]]{1,300})\]\((https?://[^)\s]+)\)")
_LEAD_PAREN = re.compile(r"^\s*[*-]\s+\(([^)]{2,120})\)\s*(?:\(([^)]{2,60})\)\s*)?\[")
_TAG = re.compile(r"\((\d{4}|[a-z0-9.\- ]{2,25})\)")
LEAD_COLUMNS = ["url", "title", "countries", "region", "year", "licence", "tags", "list_id", "section"]
_LICENCE_WORDS = ("cc", "odbl", "mit", "gpl", "agpl", "apache", "public", "ogl", "licence", "license", "proprietary", "odc")


def load_country_names(path=None) -> dict[str, str]:
    import csv
    from pathlib import Path
    p = Path(path) if path else Path(__file__).parent / "country_names.csv"
    with open(p, newline="", encoding="utf-8") as f:
        return {r["name"]: r["iso3"] for r in csv.DictReader(f)}


def to_iso3(text: str, names: dict[str, str]) -> list[str]:
    """'India' -> ['IND']; 'Benin;Togo' or 'Canada, US' -> ['BEN', 'TGO']; unknown -> []."""
    whole = names.get(text.strip().lower())
    if whole:
        return [whole]
    out = []
    for part in re.split(r"[;,/]| and ", text):
        c = names.get(part.strip().lower())
        if c and c not in out:
            out.append(c)
    return out


def list_leads(md: str, list_id: str, names: dict[str, str]) -> list[dict]:
    """Every link in a curated Markdown list, with the country the list gives it.

    Understands '* (India) (Kerala) [Title](url) (2024) (cc-by-4.0) (map)' (Awesome Electrical Grid Mapping) and
    '- Canada:' / '  - Alberta: [AESO](url)' (Electricity Maps DATA_SOURCES.md). A link with no country line
    falls back to the nearest heading if that heading is a country, else '*' in a global section, else ''.
    """
    out: dict[str, dict] = {}
    heading, parent = "", ""
    for line in md.splitlines():
        if line.startswith("#"):
            heading, parent = line.lstrip("#").strip(), ""
            continue
        links = _MD_LINK.findall(line)
        countries, region = [], ""
        m = _LEAD_PAREN.match(line)
        if m:
            countries, region = to_iso3(m.group(1), names), (m.group(2) or "")
        elif line.lstrip()[:2] in {"* ", "- "}:
            indent = len(line) - len(line.lstrip())
            body = line.lstrip()[2:]
            before = body.split("[", 1)[0]
            name = before.split(":", 1)[0].strip() if (":" in before or "[" not in body) else ""
            name = re.sub(r"\s*\(.*?\)", "", name).strip()
            if indent == 0:
                parent = name
                countries = to_iso3(name, names)
            else:
                countries, region = to_iso3(parent, names), name
        if not countries:
            countries = to_iso3(heading, names) or (["*"] if "global" in heading.lower() or "international" in heading.lower() else [])
        tags = [t for t in _TAG.findall(line.split(")", 1)[-1] if m else line)]
        year = next((t for t in tags if t.isdigit()), "")
        lic = next((t for t in tags if not t.isdigit() and t.lower().startswith(_LICENCE_WORDS)), "")
        kinds = [t for t in tags if t not in {year, lic}]
        for text, url in links[:1] if m else links:
            h = host(url)
            if any(s in h for s in SKIP_HOSTS) or url.lower().endswith(SKIP_EXT) or "shields.io" in h:
                continue
            if url in out:
                continue
            out[url] = {"url": url, "title": " ".join(text.split())[:160], "countries": ";".join(countries),
                        "region": region.strip(), "year": year, "licence": lic, "tags": ";".join(kinds[:5]),
                        "list_id": list_id, "section": heading[:80]}
    return list(out.values())


def markdown_candidates(md: str, list_id: str, known_sites: set[str], names: dict[str, str] | None = None) -> list[dict]:
    """Leads from a curated list whose site is not yet in the register, as scan candidates."""
    names = names if names is not None else load_country_names()
    out, seen = [], set()
    for lead in list_leads(md, list_id, names):
        k = site_key(lead["url"])
        if k in known_sites or k in seen:
            continue
        seen.add(k)
        s, why = score(f"{lead['section']} {lead['title']} {lead['tags']}")
        out.append({"url": lead["url"], "title": f"[{lead['section']}] {lead['title']}"[:120],
                    "countries": lead["countries"] or guess_country(lead["url"]), "found_via": "list", "found_on": list_id,
                    "score": s + 3, "reason": why or "curated list"})
    return out


def report_links(html: str, page_url: str, pattern: str) -> list[str]:
    """Absolute links on a listing page whose URL matches the series' pattern (new report files)."""
    p = _Links()
    try:
        p.feed(html)
    except Exception:
        pass
    rx, out = re.compile(pattern), []
    for href, _text in p.links:
        try:
            url = urljoin(page_url, href).split("#")[0]
        except ValueError:
            continue
        if url.startswith(("http://", "https://")) and rx.search(url) and url not in out:
            out.append(url)
    return out
