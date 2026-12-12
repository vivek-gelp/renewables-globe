"""Load, validate and query the source register (sources.csv).

The register lists websites, per country, that publish grid and renewable plant data. It is
hand-curated: the weekly scan (services/jobs/scan_sources.py) only proposes candidates and records
whether each URL still answers; a person moves a row into sources.csv.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

HERE = Path(__file__).parent
DEFAULT_PATH = HERE / "sources.csv"
LEADS_PATH = HERE / "leads.csv"
SUBDIVISIONS_PATH = HERE / "subdivisions.csv"

COLUMNS = [
    "id", "name", "publisher", "countries", "subdivision", "kinds", "access", "auth", "url", "api_docs",
    "formats", "update_freq", "licence", "licence_status", "source_id", "used_by", "status", "notes",
    "granularity", "ping", "ping_template",
]
REQUIRED = ["id", "name", "publisher", "countries", "kinds", "access", "auth", "url", "licence", "licence_status", "status",
            "granularity"]
# Finest area the data can be cut to: a national total, a state (ISO 3166-2), a county or district, a city, town,
# postcode or neighbourhood, or a point
# (plant, turbine, substation or weather grid point, which can be aggregated to any area).
GRANULARITY = ["country", "state", "county", "city", "point"]
# Placeholders allowed in ping_template. {..._KEY} / {..._TOKEN} come from environment settings, never the repo.
PLACEHOLDERS = {"country", "country2", "country2_lower", "country_name", "subdivision", "state2", "state_name", "county",
                "lat", "lon", "start", "end", "eic", "ree_ccaa_id", "city", "postcode", "municipality"}
_PLACEHOLDER = re.compile(r"(?<!\{)\{([A-Za-z0-9_]+)\}(?!\})")
KINDS = {"plants", "grid", "generation", "demand", "capacity", "market", "queue", "outages", "weather", "resource", "regulation"}
ACCESS = {"api", "download", "pdf", "html"}
AUTH = {"none", "free_key", "account", "paid"}
LICENCE_STATUS = {"read", "to_confirm"}
STATUS = {"listed", "sampled", "in_use", "retired"}
PRODUCTS = {"globe", "forecast", "ledger"}
# Countries whose law restricts publishing plant and grid locations; never served (same list as build_globe).
HIDDEN_COUNTRIES = {"RUS"}

_ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,40}$")
_ISO3 = re.compile(r"^[A-Z]{3}$")
_SUBDIV = re.compile(r"^[A-Z]{2}-[A-Z0-9]{1,3}$")


_SUBDIVISIONS: dict[str, dict] | None = None


def subdivisions() -> dict[str, dict]:
    """Top-level ISO 3166-2 subdivisions (states, provinces, regions): code -> {country, code, name, type}."""
    global _SUBDIVISIONS
    if _SUBDIVISIONS is None:
        with open(SUBDIVISIONS_PATH, newline="", encoding="utf-8") as f:
            _SUBDIVISIONS = {r["code"]: r for r in csv.DictReader(f)}
    return _SUBDIVISIONS


def subdivision_country(code: str) -> str:
    sub = subdivisions().get(code)
    return sub["country"] if sub else ""


def split(value: str) -> list[str]:
    """'a;b' -> ['a', 'b']; '' -> []."""
    return [v.strip() for v in (value or "").split(";") if v.strip()]


def load(path: str | Path = DEFAULT_PATH) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"{path}: columns {reader.fieldnames} != {COLUMNS}")
        return list(reader)


def problems(rows: list[dict]) -> list[str]:
    """Every rule broken, as 'id: message'. Empty list = valid."""
    bad, seen, urls = [], set(), {}
    for i, r in enumerate(rows, start=2):
        rid = r.get("id") or f"line {i}"
        for c in REQUIRED:
            if not (r.get(c) or "").strip():
                bad.append(f"{rid}: {c} is empty")
        if not _ID.match(r.get("id", "")):
            bad.append(f"{rid}: id must be lowercase letters, digits and dashes")
        if rid in seen:
            bad.append(f"{rid}: duplicate id")
        seen.add(rid)
        countries = split(r.get("countries", ""))
        if countries != ["*"] and not all(_ISO3.match(c) for c in countries):
            bad.append(f"{rid}: countries must be '*' or ISO 3166-1 alpha-3 codes separated by ';'")
        if r.get("subdivision"):
            if not _SUBDIV.match(r["subdivision"]):
                bad.append(f"{rid}: subdivision must be ISO 3166-2 like IN-RJ")
            elif r["subdivision"] not in subdivisions():
                bad.append(f"{rid}: subdivision {r['subdivision']} is not a current top-level ISO 3166-2 code")
            elif subdivision_country(r["subdivision"]) not in countries:
                bad.append(f"{rid}: subdivision {r['subdivision']} is not in countries {countries}")
        for c, allowed in (("kinds", KINDS), ("used_by", PRODUCTS)):
            extra = set(split(r.get(c, ""))) - allowed
            if extra:
                bad.append(f"{rid}: unknown {c} {sorted(extra)}")
        for c, allowed in (("access", ACCESS), ("auth", AUTH), ("licence_status", LICENCE_STATUS), ("status", STATUS)):
            if r.get(c) and r[c] not in allowed:
                bad.append(f"{rid}: {c} '{r[c]}' not in {sorted(allowed)}")
        if r.get("granularity") and r["granularity"] not in GRANULARITY:
            bad.append(f"{rid}: granularity '{r['granularity']}' not in {GRANULARITY}")
        for name in _PLACEHOLDER.findall(r.get("ping_template") or ""):
            if name not in PLACEHOLDERS and not name.endswith(("_KEY", "_TOKEN")):
                bad.append(f"{rid}: unknown placeholder {{{name}}} in ping_template")
        for name in _PLACEHOLDER.findall(r.get("ping") or ""):
            if not name.endswith(("_KEY", "_TOKEN")):
                bad.append(f"{rid}: ping must be a concrete example; only {{..._KEY}} or {{..._TOKEN}} may stay")
        for c in ("url", "api_docs", "ping", "ping_template"):
            v = r.get(c) or ""
            if v and not v.startswith(("https://", "http://")):
                bad.append(f"{rid}: {c} is not a web address")
        u = (r.get("url") or "").rstrip("/")
        if u in urls:
            bad.append(f"{rid}: same url as {urls[u]}")
        urls[u] = rid
        if r.get("status") in {"sampled", "in_use"} and r.get("licence_status") != "read" and not r.get("notes"):
            bad.append(f"{rid}: in use with an unread licence needs a note saying why")
    return bad


def validate(rows: list[dict]) -> list[dict]:
    bad = problems(rows)
    if bad:
        raise ValueError("source register invalid:\n" + "\n".join(bad))
    return rows


def finer_or_equal(granularity: str, level: str) -> bool:
    """True if data at `granularity` can be cut to `level` ('point' data can be cut to any area)."""
    return GRANULARITY.index(granularity or "country") >= GRANULARITY.index(level)


def find(rows: list[dict], country: str | None = None, kind: str | None = None, product: str | None = None,
         subdivision: str | None = None, level: str | None = None, direct_only: bool = False) -> list[dict]:
    """Rows for a country (ISO3; global '*' rows included), a kind, a product.

    `subdivision` (ISO 3166-2) returns the state's own publishers plus, unless `direct_only`, every source for its
    country (or global) whose data can be cut to state level. `level` ('state' or 'county') keeps only sources whose
    granularity is that fine or finer.
    """
    if subdivision and not country:
        country = subdivision_country(subdivision)
    out = []
    for r in rows:
        cs = split(r["countries"])
        if country and not (country in cs or cs == ["*"]):
            continue
        if subdivision:
            direct = r["subdivision"] == subdivision
            if r["subdivision"] and not direct:
                continue  # another state's publisher
            if not direct and (direct_only or not finer_or_equal(r["granularity"], "state")):
                continue
        if level and not finer_or_equal(r["granularity"], level):
            continue
        if kind and kind not in split(r["kinds"]):
            continue
        if product and product not in split(r["used_by"]):
            continue
        out.append(r)
    return out


def load_leads(path: str | Path = LEADS_PATH) -> list[dict]:
    """Unreviewed per-country links imported from curated lists (see README). Empty list if the file is absent."""
    p = Path(path)
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _visible(countries: list[str]) -> list[str] | None:
    """Countries left after hiding; None if nothing is left to show."""
    if countries == ["*"] or not countries:
        return countries
    kept = [c for c in countries if c not in HIDDEN_COUNTRIES]
    return kept or None


def served(rows: list[dict], as_of: str, leads: list[dict] | None = None, reports: list[dict] | None = None) -> dict:
    """The sources/v1 document (docs/contracts/sources-v1.md). Hidden countries are dropped."""
    items = []
    for r in rows:
        if r["status"] == "retired":
            continue
        cs = _visible(split(r["countries"]))
        if cs is None:
            continue
        item = {k: r[k] or None for k in COLUMNS}
        item.update(countries=cs, kinds=split(r["kinds"]), formats=split(r["formats"]), used_by=split(r["used_by"]),
                    needs_key=bool(re.search(r"\{[A-Z0-9_]+_(KEY|TOKEN)\}", r["ping"] or r["ping_template"] or "")))
        items.append(item)
    out_leads = []
    for lead in leads or []:
        cs = _visible(split(lead["countries"]))
        if cs is None:
            continue
        out_leads.append({"url": lead["url"], "title": lead["title"], "countries": cs, "region": lead["region"] or None,
                          "subdivision": lead.get("subdivision") or None,
                          "year": lead["year"] or None, "licence": lead["licence"] or None, "tags": split(lead["tags"]),
                          "list_id": lead["list_id"]})
    out_reports = []
    for rep in reports or []:
        cs = _visible(split(rep["countries"]))
        if cs is None:
            continue
        out_reports.append({**{k: rep[k] or None for k in rep}, "countries": cs, "kinds": split(rep["kinds"])})
    return {"contract": "sources/v1", "as_of": as_of, "count": len(items), "sources": items,
            "lead_count": len(out_leads), "leads": out_leads, "report_count": len(out_reports), "reports": out_reports}
