"""Areas and report series: which sources serve each country and each state, and the recurring official
reports (CEA-style monthly and annual PDFs and spreadsheets) to watch for new issues.

Counties and districts are not listed one by one (there are tens of thousands). A source serves county level when
its granularity is 'county' or 'point' (plants, turbines, weather points), and its ping_template shows how to ask
for one county.
"""
from __future__ import annotations

import csv
import re
import unicodedata
from pathlib import Path

from .registry import GRANULARITY, HIDDEN_COUNTRIES, finer_or_equal, split, subdivision_country, subdivisions

HERE = Path(__file__).parent
REPORTS_PATH = HERE / "reports.csv"
COUNTRIES_PATH = HERE / "countries.csv"
REPORT_COLUMNS = ["id", "source", "title", "countries", "subdivision", "frequency", "listing_url", "link_pattern", "kinds", "notes"]
COVERAGE_COLUMNS = ["level", "country", "subdivision", "name", "direct", "via_national", "county_capable", "pingable",
                    "reports", "leads", "local_publishers", "source_ids"]


def _norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", t).split())


def countries() -> dict[str, dict]:
    with open(COUNTRIES_PATH, newline="", encoding="utf-8") as f:
        return {r["iso3"]: r for r in csv.DictReader(f)}


def region_to_subdivision(country: str, region: str) -> str:
    """'IND', 'Kerala' -> 'IN-KL'; 'IND', 'MADHYA PRADESH' -> 'IN-MP'; unknown -> ''."""
    want = _norm(region)
    if not want:
        return ""
    for code, sub in subdivisions().items():
        if sub["country"] == country and _norm(sub["name"]) == want:
            return code
    return ""


def tag_leads(leads: list[dict]) -> list[dict]:
    """Add a 'subdivision' to each lead whose region names a state of its (single) country."""
    out = []
    for lead in leads:
        cs = split(lead["countries"])
        code = region_to_subdivision(cs[0], lead.get("region", "")) if len(cs) == 1 else ""
        out.append({**lead, "subdivision": code})
    return out


def load_reports(path: str | Path = REPORTS_PATH) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != REPORT_COLUMNS:
            raise ValueError(f"{path}: columns {reader.fieldnames} != {REPORT_COLUMNS}")
        return list(reader)


def report_problems(reports: list[dict], source_ids: set[str]) -> list[str]:
    bad, seen = [], set()
    for r in reports:
        rid = r["id"]
        if rid in seen:
            bad.append(f"{rid}: duplicate report id")
        seen.add(rid)
        if r["source"] not in source_ids:
            bad.append(f"{rid}: source {r['source']} is not in sources.csv")
        if not r["listing_url"].startswith(("https://", "http://")):
            bad.append(f"{rid}: listing_url is not a web address")
        try:
            re.compile(r["link_pattern"])
        except re.error as e:
            bad.append(f"{rid}: link_pattern does not compile ({e})")
        if r["subdivision"] and subdivision_country(r["subdivision"]) not in split(r["countries"]):
            bad.append(f"{rid}: subdivision {r['subdivision']} not in its countries")
    return bad


def coverage(rows: list[dict], leads: list[dict], reports: list[dict], local: list[dict] | None = None) -> list[dict]:
    """One line per country and per top-level state: how many sources serve it, at what depth, and which.

    direct: publishers registered for exactly that country (national rows) or that state.
    via_national: sources covering the whole country (or world) whose data can be cut to state level.
    county_capable: of all sources serving the area, those with county or point granularity.
    pingable: of those, how many have a test link or template we can call.
    local_publishers: counties, cities, utilities and state agencies found by the local harvest (local_publishers.csv).
    """
    from collections import defaultdict

    names = countries()
    out = []
    leads_by: dict[tuple[str, str], int] = defaultdict(int)
    for lead in tag_leads(leads):
        for c in split(lead["countries"]):
            leads_by[(c, "")] += 1
            if lead["subdivision"]:
                leads_by[(c, lead["subdivision"])] += 1
    local_by: dict[tuple[str, str], int] = defaultdict(int)
    for p in local or []:
        if p["country"]:
            local_by[(p["country"], "")] += 1
            if p["subdivision"]:
                local_by[(p["country"], p["subdivision"])] += 1
    world_reports = sum(1 for x in reports if split(x["countries"]) == ["*"])
    reports_by: dict[tuple[str, str], int] = defaultdict(int)
    for x in reports:
        for c in split(x["countries"]):
            if c != "*":
                reports_by[(c, x["subdivision"])] += 1
    subs_by_country: dict[str, list[tuple[str, dict]]] = defaultdict(list)
    for code, sub in sorted(subdivisions().items()):
        subs_by_country[sub["country"]].append((code, sub))
    live = [r for r in rows if r["status"] != "retired"]
    world = [r for r in live if split(r["countries"]) == ["*"]]

    def line(level, country, code, name, direct, national):
        serving = direct + national
        n_reports = world_reports + reports_by[(country, "")] + (reports_by[(country, code)] if code else 0)
        out.append({"level": level, "country": country, "subdivision": code, "name": name, "direct": len(direct),
                    "via_national": len(national),
                    "county_capable": sum(1 for r in serving if finer_or_equal(r["granularity"], "county")),
                    "pingable": sum(1 for r in serving if r["ping"] or r["ping_template"]), "reports": n_reports,
                    "leads": leads_by[(country, code)],
                    "local_publishers": local_by[(country, code)], "source_ids": ";".join(sorted(r["id"] for r in direct))})

    for iso3, c in sorted(names.items()):
        if iso3 in HIDDEN_COUNTRIES:
            continue
        mine = [r for r in live if iso3 in split(r["countries"]) and not r["subdivision"]]
        line("country", iso3, "", c["name"], mine, world)
        national = [r for r in mine + world if finer_or_equal(r["granularity"], "state")]
        for code, sub in subs_by_country[iso3]:
            direct = [r for r in live if r["subdivision"] == code]
            line("state", iso3, code, sub["name"], direct, national)
    return out


__all__ = ["COVERAGE_COLUMNS", "GRANULARITY", "REPORT_COLUMNS", "coverage", "load_reports", "region_to_subdivision",
           "report_problems", "tag_leads"]
