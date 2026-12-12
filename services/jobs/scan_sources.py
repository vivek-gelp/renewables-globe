"""Job: weekly scan of the source register, plus the served sources.json.

    python -m services.jobs.scan_sources check    [--out scan_out]   # is every registered URL alive? did it change?
    python -m services.jobs.scan_sources discover [--out scan_out]   # look for new sources not yet registered
    python -m services.jobs.scan_sources pings    [--out scan_out]   # call each source's test link: does it return data?
    python -m services.jobs.scan_sources reports  [--out scan_out]   # new files in each report series (CEA-style PDFs)
    python -m services.jobs.scan_sources export   [--out apps/web/public/data]  # sources.json + coverage.json
    python -m services.jobs.scan_sources local    [--out scan_out]   # local publishers (counties, cities, utilities)
    python -m services.jobs.scan_sources coverage [--out data/registry/coverage.csv]  # country and state coverage table

check and discover run in GitHub Actions (.github/workflows/source-scan.yml), because Claude's cloud sessions
cannot reach most of these hosts. They never edit data/registry/sources.csv: they write CSV reports that a
person (or a Claude session) reviews, then good candidates are added to sources.csv in a normal PR.
Read-only towards every site: GET requests only, one per URL, polite user agent, timeouts.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from data import registry

UA = "renewables-globe-source-scan/1.0 (+https://github.com/vivek-gelp/renewables-globe)"
TIMEOUT = 25
MAX_BYTES = 2_000_000

# CKAN portals searched for new datasets: (package_search URL, ISO3 or '' for many countries).
CKAN_PORTALS = [
    ("https://energydata.info/api/3/action/package_search", ""),
    ("https://catalog.data.gov/api/3/action/package_search", "USA"),
    ("https://open.canada.ca/data/api/3/action/package_search", "CAN"),
    ("https://ckan.publishing.service.gov.uk/api/action/package_search", "GBR"),
    ("https://api.neso.energy/api/3/action/package_search", "GBR"),
    ("https://data.gov.au/data/api/3/action/package_search", "AUS"),
    ("https://opendata.swiss/api/3/action/package_search", "CHE"),
    ("https://dadosabertos.aneel.gov.br/api/3/action/package_search", "BRA"),
    ("https://dados.ons.org.br/api/3/action/package_search", "BRA"),
]
CKAN_QUERIES = ["power plant", "transmission line", "substation", "solar farm", "wind farm", "generation capacity"]
GITHUB_QUERIES = ["power plant database", "transmission grid dataset", "renewable capacity dataset",
                  "solar farm locations", "interconnection queue data", "electricity grid open data"]
ZENODO_QUERIES = ["power plant database", "transmission network dataset", "solar farm dataset", "wind farm dataset"]
# Curated Markdown lists in the register whose links are read every week (row id; raw file is the row's api_docs).
SEED_LISTS = ["awesome-grid-mapping", "emaps-data-sources"]
PING_COLUMNS = ["id", "checked_at", "http", "bytes", "content_type", "looks_like_data", "skipped", "error"]
REPORT_SEEN_COLUMNS = ["report_id", "url", "first_seen"]
STATUS_COLUMNS = ["id", "url", "checked_at", "http", "final_url", "fingerprint", "previous_fingerprint", "changed", "error"]


def fetch(url: str, headers: dict | None = None) -> tuple[int, str, bytes, str]:
    """(http status, final url, body, error). Never raises."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.geturl(), r.read(MAX_BYTES), ""
    except urllib.error.HTTPError as e:
        return e.code, url, b"", f"HTTP {e.code}"
    except Exception as e:  # DNS, TLS, timeout
        return 0, url, b"", type(e).__name__ + ": " + str(e)[:150]


LAST_ERROR: dict[str, str] = {}


def fetch_json(url: str, headers: dict | None = None) -> dict:
    code, _, body, err = fetch(url, {"Accept": "application/json", **(headers or {})})
    LAST_ERROR["error"] = "" if code == 200 else str(err or code)
    if code != 200:
        print(f"  skip {url}: {err or code}", file=sys.stderr)
        return {}
    try:
        return json.loads(body)
    except ValueError:
        LAST_ERROR["error"] = f"not JSON or cut at {MAX_BYTES} bytes"
        return {}


def safe(fn, *args, label: str = "") -> list[dict]:
    """Run one discovery step; a crash in one site's page or one portal must not stop the scan."""
    try:
        return fn(*args)
    except Exception as e:  # noqa: BLE001 - logged and skipped by design
        print(f"  discovery step failed ({label}): {type(e).__name__}: {e}", file=sys.stderr)
        return []


def read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def check(rows: list[dict], out: Path, previous: Path | None = None) -> list[dict]:
    """One GET per registered URL; compare a digit-free page hash with the last run."""
    prev = {r["id"]: r for r in read_csv(previous)} if previous else {}
    now = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")

    def one(r):
        code, final, body, err = fetch(r["url"])
        fp = registry.fingerprint(body) if body else ""
        old = prev.get(r["id"], {}).get("fingerprint", "")
        return {"id": r["id"], "url": r["url"], "checked_at": now, "http": code, "final_url": final, "fingerprint": fp,
                "previous_fingerprint": old, "changed": bool(fp and old and fp != old), "error": err}

    with ThreadPoolExecutor(max_workers=8) as ex:
        status = list(ex.map(one, rows))
    write_csv(out / "status.csv", STATUS_COLUMNS, status)
    return status


def fill_secrets(url: str) -> tuple[str, str]:
    """Replace {NAME_KEY} / {NAME_TOKEN} from the environment. Returns (url, missing name or '')."""
    for name in re.findall(r"\{([A-Z0-9_]+_(?:KEY|TOKEN))\}", url):
        if not os.environ.get(name):
            return url, name
        url = url.replace("{" + name + "}", urllib.parse.quote(os.environ[name], safe=""))
    return url, ""


def looks_like_data(body: bytes, content_type: str) -> bool:
    head = body[:4000].lstrip()
    if head[:1] in (b"{", b"[") or "json" in content_type:
        try:
            json.loads(body)
            return True
        except ValueError:
            return head[:1] in (b"{", b"[")  # truncated at MAX_BYTES but clearly JSON
    if b"<?xml" in head[:100] or "xml" in content_type or "csv" in content_type:
        return True
    if b"<html" in head[:500].lower():
        return b"Index of" in head or b"<a href" in body[:20000]  # directory listings count as data
    return head.count(b",") > 5 and head.count(b"\n") > 1  # CSV served as text/plain


def pings(rows: list[dict], out: Path) -> list[dict]:
    """Call each source's concrete test link once. Keys come from environment settings; without one, skip."""
    now = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")

    def one(r):
        url, missing = fill_secrets(r["ping"])
        if missing:
            return {"id": r["id"], "checked_at": now, "skipped": f"needs {missing}"}
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json, text/csv, */*"})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                body, ctype, code = resp.read(MAX_BYTES), resp.headers.get("Content-Type", ""), resp.status
        except urllib.error.HTTPError as e:
            return {"id": r["id"], "checked_at": now, "http": e.code, "error": f"HTTP {e.code}"}
        except Exception as e:  # noqa: BLE001
            return {"id": r["id"], "checked_at": now, "http": 0, "error": type(e).__name__ + ": " + str(e)[:150]}
        return {"id": r["id"], "checked_at": now, "http": code, "bytes": len(body), "content_type": ctype[:60],
                "looks_like_data": looks_like_data(body, ctype), "error": ""}

    with ThreadPoolExecutor(max_workers=8) as ex:
        result = list(ex.map(one, [r for r in rows if r["ping"]]))
    write_csv(out / "pings.csv", PING_COLUMNS, result)
    return result


def watch_reports(reports: list[dict], out: Path, previous: Path | None = None) -> list[dict]:
    """List matching files on each series' listing page; files not seen in the last run are new issues."""
    seen = {(r["report_id"], r["url"]): r["first_seen"] for r in read_csv(previous)} if previous else {}
    first_run = not seen
    today = dt.date.today().isoformat()

    def one(rep):
        code, final, body, _ = fetch(rep["listing_url"])
        if code != 200 or not body:
            return []
        return [(rep["id"], u) for u in registry.report_links(body.decode("utf-8", "replace"), final, rep["link_pattern"])]

    found = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        for lst in ex.map(lambda rep: safe(one, rep, label=rep["id"]), reports):
            found.extend(lst)
    all_rows = [{"report_id": rid, "url": u, "first_seen": seen.get((rid, u), today)} for rid, u in found]
    write_csv(out / "reports_seen.csv", REPORT_SEEN_COLUMNS, all_rows)
    new = [] if first_run else [r for r in all_rows if (r["report_id"], r["url"]) not in seen]
    write_csv(out / "new_reports.csv", REPORT_SEEN_COLUMNS, new)
    return new


SOCRATA_APIS = ["https://api.us.socrata.com/api/catalog/v1", "https://api.eu.socrata.com/api/catalog/v1"]
HUB_API = "https://hub.arcgis.com/api/search/v1/collections/dataset/items"
EU_API = "https://data.europa.eu/api/hub/search/search"
EU_PAGE = 25


def _trim(payload):
    """First 20 results of a response, still valid JSON, for test samples."""
    if not isinstance(payload, dict):
        return payload
    small = json.loads(json.dumps(payload))
    for holder in (small, small.get("result") if isinstance(small.get("result"), dict) else None):
        for key in ("results", "features"):
            if holder and isinstance(holder.get(key), list):
                holder[key] = holder[key][:20]
    return small


def harvest_local(out: Path, pages: int = 10, hub_pages: int = 30) -> list[dict]:
    """Search the catalogue platforms local governments publish on, for energy datasets (all plant types,
    grid, consumption and production). Saves the first raw response of each platform for test samples."""
    found: list[list[dict]] = []
    raw = out / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    saved: set[str] = set()
    log: list[dict] = []

    def keep(name, payload, q="", page=0, url="", rows=(), returned=0, error=None):
        log.append({"platform": name, "query": q, "page": page, "returned": returned, "kept": len(rows),
                    "error": LAST_ERROR.get("error", "") if error is None else error, "url": url})
        if name not in saved and payload:
            saved.add(name)
            (raw / f"{name}.json").write_text(json.dumps(_trim(payload)))

    for api in SOCRATA_APIS:
        name = "socrata_" + api.split("//api.")[1][:2]
        for q in registry.QUERIES:
            for page in range(pages):
                url = api + "?" + urllib.parse.urlencode({"q": q, "only": "dataset", "limit": 100, "offset": page * 100})
                payload = fetch_json(url)
                rows = safe(registry.socrata_rows, payload, label=name)
                n = len(payload.get("results") or [])
                keep(name, payload, q, page, url, rows, n)
                found.append(rows)
                if n < 100:
                    break
    for q in registry.QUERIES:
        for page in range(hub_pages):
            url = HUB_API + "?" + urllib.parse.urlencode({"q": q, "limit": 100, "startindex": page * 100 + 1})
            payload = fetch_json(url)
            rows = safe(registry.arcgis_hub_rows, payload, label="arcgis-hub")
            n = len(payload.get("features") or [])
            keep("arcgis_hub", payload, q, page, url, rows, n)
            found.append(rows)
            if n < 100:
                break
    for q in registry.QUERIES_EU:
        for page in range(pages):
            # 100 multilingual records run past MAX_BYTES, so 34 of 35 searches parsed as empty on 11 Dec 2026.
            url = EU_API + "?" + urllib.parse.urlencode({"q": q, "filter": "dataset", "limit": EU_PAGE, "page": page})
            payload = fetch_json(url)
            rows = safe(registry.eu_portal_rows, payload, label="data.europa.eu")
            n = len((payload.get("result") or {}).get("results") or [])
            keep("data_europa_eu", payload, q, page, url, rows, n)
            found.append(rows)
            if n < EU_PAGE:
                break
    # National catalogues that carry their cities' and counties' datasets, data.gouv.fr and the Opendatasoft hub,
    # one thread per catalogue.
    def get(url):
        code, _, body, err = fetch(url, {"Accept": "application/json"})
        if code != 200:
            return {}, str(err or code)
        try:
            return json.loads(body), ""
        except ValueError:
            return {}, f"not JSON or cut at {MAX_BYTES} bytes"

    def paged(name, queries, make_url, parse, count, size, max_pages):
        rows_all = []
        for q in queries:
            for page in range(max_pages):
                url = make_url(q, page)
                payload, err = get(url)
                rows = safe(parse, payload, label=name)
                n = count(payload)
                keep(name, payload, q, page, url, rows, n, err)
                rows_all.extend(rows)
                if n < size:
                    break
        return rows_all

    jobs = []
    for portal, (country, api) in registry.CKAN_PORTALS.items():
        qs = registry.QUERIES_CKAN + ([] if country in {"USA", "GBR", "AUS", "CAN", "NZL", "IRL", ""} else registry.QUERIES_EU)
        jobs.append((f"ckan_{portal}", qs,
                     lambda q, page, api=api: api + "?" + urllib.parse.urlencode({"q": q, "rows": 50, "start": page * 50}),
                     lambda p, portal=portal, country=country: registry.ckan_rows(p, portal, country),
                     lambda p: len((p.get("result") or {}).get("results") or []), 50, pages * 2))
    jobs.append(("data_gouv_fr", registry.QUERIES_CKAN + registry.QUERIES_EU,
                 lambda q, page: registry.DATAGOUV_API + "?" + urllib.parse.urlencode({"q": q, "page_size": 100,
                                                                                        "page": page + 1}),
                 registry.datagouv_rows, lambda p: len(p.get("data") or []), 100, pages))
    jobs.append(("opendatasoft", registry.QUERIES_CKAN + registry.QUERIES_EU,
                 lambda q, page: registry.ODS_API + "?" + urllib.parse.urlencode({"where": f'"{q}"', "limit": 100,
                                                                                  "offset": page * 100}),
                 registry.ods_rows, lambda p: len(p.get("results") or []), 100, pages))
    def datagov():
        """api.data.gov search pages by cursor; DEMO_KEY when DATA_GOV_KEY is not set (about 50 calls a day)."""
        key, rows_all = os.environ.get("DATA_GOV_KEY") or "DEMO_KEY", []
        for q in registry.QUERIES_CKAN:
            after = ""
            for page in range(pages if key != "DEMO_KEY" else 2):
                params = {"q": q, "per_page": 100, **({"after": after} if after else {})}
                url = registry.DATAGOV_API + "?" + urllib.parse.urlencode(params)
                code, _, body, err = fetch(url, {"Accept": "application/json", "X-Api-Key": key})
                payload, error = {}, "" if code == 200 else str(err or code)
                if code == 200:
                    try:
                        payload = json.loads(body)
                    except ValueError:
                        error = f"not JSON or cut at {MAX_BYTES} bytes"
                rows = safe(registry.datagov_rows, payload, label="data.gov")
                keep("data_gov", payload, q, page, url, rows, len(payload.get("results") or []), error)
                rows_all.extend(rows)
                after = payload.get("after") or ""
                if not after:
                    break
        return rows_all

    with ThreadPoolExecutor(max_workers=6) as ex:
        found.extend(ex.map(lambda j: paged(*j), jobs))
    found.append(datagov())
    write_csv(out / "local_requests.csv", ["platform", "query", "page", "returned", "kept", "error", "url"], log)
    local = registry.merge_local(found)
    write_csv(out / "local_datasets.csv", registry.LOCAL_COLUMNS, local)
    write_csv(out / "local_publishers.csv", registry.PUBLISHER_COLUMNS, registry.publishers(local))
    # The part worth reviewing for data/registry: publishers below national level, with their datasets.
    below = registry.local_only(local)
    write_csv(out / "local_datasets_below_national.csv", registry.LOCAL_COLUMNS, below)
    write_csv(out / "local_publishers_below_national.csv", registry.PUBLISHER_COLUMNS, registry.publishers(below))
    return local


def discover(rows: list[dict], out: Path, html_pages: int = 400) -> list[dict]:
    known_urls = {r["url"].rstrip("/") for r in rows} | {r["api_docs"].rstrip("/") for r in rows if r["api_docs"]}
    known_sites = {registry.site_key(u) for u in known_urls}
    found: list[list[dict]] = []

    # 1. Links on registered pages (data portals often link to their peers and new national portals).
    def links(r):
        code, final, body, _ = fetch(r["url"])
        if code != 200 or not body:
            return []
        return registry.outbound_candidates(body.decode("utf-8", "replace"), final, known_sites, r["id"])

    with ThreadPoolExecutor(max_workers=8) as ex:
        found.extend(ex.map(lambda r: safe(links, r, label=r["id"]), rows[:html_pages]))

    # 2. Curated lists kept by others (new entries there are usually new national sources). The full lead list
    #    is rewritten to out/leads.csv; leads not in the committed data/registry/leads.csv go in new_leads.csv.
    names = registry.load_country_names()
    leads: list[dict] = []
    for r in rows:
        if r["id"] in SEED_LISTS and r["api_docs"]:
            code, _, body, _ = fetch(r["api_docs"])
            if code == 200:
                md = body.decode("utf-8", "replace")
                leads.extend(safe(registry.list_leads, md, r["id"], names, label=r["id"]))
                found.append(safe(registry.markdown_candidates, md, r["id"], known_sites, names, label=r["id"]))
    if leads:
        old = {lead["url"] for lead in registry.load_leads()}
        write_csv(out / "leads.csv", registry.LEAD_COLUMNS, leads)
        write_csv(out / "new_leads.csv", registry.LEAD_COLUMNS, [x for x in leads if x["url"] not in old])

    # 3. Open-data portals (CKAN).
    for portal, country in CKAN_PORTALS:
        for q in CKAN_QUERIES:
            url = portal + "?" + urllib.parse.urlencode({"q": q, "rows": 50, "sort": "metadata_modified desc"})
            found.append(safe(lambda u=url, p=portal, c=country: registry.ckan_candidates(fetch_json(u), p, c, known_sites, known_urls),
                              label=portal))

    # 4. GitHub repositories updated in the last 60 days.
    since = (dt.date.today() - dt.timedelta(days=60)).isoformat()
    gh_headers = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"} if os.environ.get("GITHUB_TOKEN") else {}
    for q in GITHUB_QUERIES:
        url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode(
            {"q": f"{q} pushed:>{since}", "sort": "updated", "per_page": 30})
        found.append(safe(lambda u=url: registry.github_candidates(fetch_json(u, gh_headers), known_urls), label="github"))

    # 5. Zenodo records, newest first.
    for q in ZENODO_QUERIES:
        url = "https://zenodo.org/api/records?" + urllib.parse.urlencode({"q": q, "sort": "mostrecent", "size": 25})
        found.append(safe(lambda u=url: registry.zenodo_candidates(fetch_json(u), known_urls), label="zenodo"))

    candidates = registry.merge_candidates(found, known_sites)
    write_csv(out / "candidates.csv", registry.CANDIDATE_COLUMNS, candidates)
    return candidates


def export(rows: list[dict], out: Path) -> dict:
    leads, reports = registry.tag_leads(registry.load_leads()), registry.load_reports()
    doc = registry.served(rows, as_of=dt.date.today().isoformat(), leads=leads, reports=reports)
    out.mkdir(parents=True, exist_ok=True)
    (out / "sources.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")))
    local_pubs = registry.load_local_publishers()
    cov = registry.coverage(rows, leads, reports, local_pubs)
    (out / "local.json").write_text(json.dumps(
        {"contract": "sources/v1", "as_of": doc["as_of"], "publishers": local_pubs, "datasets": registry.load_local()},
        ensure_ascii=False, separators=(",", ":")))
    (out / "coverage.json").write_text(json.dumps({"contract": "sources/v1", "as_of": doc["as_of"], "areas": cov},
                                                  ensure_ascii=False, separators=(",", ":")))
    return doc


def write_coverage(rows: list[dict], path: Path) -> list[dict]:
    cov = registry.coverage(rows, registry.load_leads(), registry.load_reports(), registry.load_local_publishers())
    write_csv(path, registry.COVERAGE_COLUMNS, cov)
    return cov


def summary(status: list[dict], candidates: list[dict], new_leads: int = 0, ping_rows: list[dict] | None = None,
            new_reports: list[dict] | None = None) -> str:
    ok = {"200", "201", "202", "203", "204"}
    dead = [s for s in status if str(s["http"]) not in ok]
    blocked = [s for s in dead if str(s["http"]) in {"401", "403", "429"}]
    gone = [s for s in dead if str(s["http"]) in {"404", "410"} or "address" in s["error"] or "not known" in s["error"]]
    changed = [s for s in status if str(s["changed"]) == "True"]
    lines = [f"# Source scan {dt.date.today().isoformat()}", "",
             f"- Registered URLs checked: {len(status)}; answering: {len(status) - len(dead)}; not answering: {len(dead)} "
             f"(blocks bots: {len(blocked)}; gone or moved: {len(gone)}; timeouts, resets, TLS: {len(dead) - len(blocked) - len(gone)})",
             f"- Changed since last scan: {len(changed)}", f"- New candidates: {len(candidates)}", f"- New leads in curated lists: {new_leads}"]
    ping_rows, new_reports = ping_rows or [], new_reports or []
    if ping_rows:
        ok = [p for p in ping_rows if str(p.get("looks_like_data")) == "True"]
        skipped = [p for p in ping_rows if p.get("skipped")]
        lines.append(f"- Test links: {len(ping_rows)}; returned data: {len(ok)}; skipped (no key): {len(skipped)}; "
                     f"failed: {len(ping_rows) - len(ok) - len(skipped)}")
    lines += [f"- New report files: {len(new_reports)}", ""]
    if new_reports:
        lines += ["## New report files", ""] + [f"- {r['report_id']}: {r['url']}" for r in new_reports[:100]] + [""]
    bad_pings = [p for p in ping_rows if not p.get("skipped") and str(p.get("looks_like_data")) != "True"]
    if bad_pings:
        lines += ["## Test links that did not return data", ""] + [f"- {p['id']}: {p.get('error') or p.get('content_type')}"
                                                                     for p in bad_pings] + [""]
    if dead:
        lines += ["## Not answering", ""] + [f"- {s['id']}: {s['url']} ({s['error'] or s['http']})" for s in dead] + [""]
    if changed:
        lines += ["## Changed", ""] + [f"- {s['id']}: {s['url']}" for s in changed] + [""]
    if candidates:
        lines += ["## Top candidates", ""] + [f"- [{c['score']}] {c['url']} ({c['countries'] or '?'}, via {c['found_via']} "
                                               f"{c['found_on']}): {c['title']}" for c in candidates[:40]]
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["check", "discover", "export", "all", "leads", "pings", "reports", "coverage", "local"])
    ap.add_argument("--previous-reports", help="reports_seen.csv from the last run, to find new report files")
    ap.add_argument("--lists", nargs="*", help="leads: local Markdown files as list_id=path (offline import)")
    ap.add_argument("--register", default=str(registry.DEFAULT_PATH))
    ap.add_argument("--out", default="scan_out")
    ap.add_argument("--previous", help="status.csv from the last run, to detect changed pages")
    a = ap.parse_args(argv)
    rows = registry.validate(registry.load(a.register))  # an invalid register stops every command
    out = Path(a.out)
    if a.command == "leads":  # offline: rebuild data/registry/leads.csv from saved copies of the seed lists
        names, leads = registry.load_country_names(), []
        for spec in a.lists or []:
            list_id, path = spec.split("=", 1)
            leads.extend(registry.list_leads(Path(path).read_text(encoding="utf-8"), list_id, names))
        write_csv(Path(a.out), registry.LEAD_COLUMNS, leads)
        print(f"{len(leads)} leads -> {a.out}")
        return 0
    if a.command == "coverage":
        cov = write_coverage(rows, Path(a.out))
        print(f"coverage: {len(cov)} areas -> {a.out}")
        return 0
    reports = registry.load_reports()
    bad = registry.report_problems(reports, {r["id"] for r in rows})
    if bad:
        raise ValueError("reports.csv invalid:\n" + "\n".join(bad))
    if a.command == "export":
        doc = export(rows, out)
        print(f"sources.json: {doc['count']} sources, {doc['lead_count']} leads")
        return 0
    status = check(rows, out, Path(a.previous) if a.previous else None) if a.command in {"check", "all"} else []
    candidates = discover(rows, out) if a.command in {"discover", "all"} else []
    ping_rows = pings(rows, out) if a.command in {"pings", "all"} else []
    local = harvest_local(out) if a.command in {"local", "all"} else []
    prev_rep = Path(a.previous_reports) if a.previous_reports else None
    new_reports = watch_reports(reports, out, prev_rep) if a.command in {"reports", "all"} else []
    new_leads = len(read_csv(out / "new_leads.csv"))
    text = summary(status, candidates, new_leads, ping_rows, new_reports)
    if local:
        pubs = registry.publishers(local)
        by_level = {}
        for p in pubs:
            by_level[p["level"]] = by_level.get(p["level"], 0) + 1
        text += (f"\n## Local publishers\n\n- Energy datasets found: {len(local)} from {len(pubs)} publishers in "
                 f"{len({p['country'] for p in pubs if p['country']})} countries\n- Publishers by level: "
                 + ", ".join(f"{k} {v}" for k, v in sorted(by_level.items())) + "\n")
        req = out / "local_requests.csv"
        if req.exists():
            per: dict[str, list[int]] = {}
            for r in csv.DictReader(req.open()):
                t = per.setdefault(r["platform"], [0, 0, 0, 0])
                t[0] += 1
                t[1] += int(r["returned"] or 0)
                t[2] += int(r["kept"] or 0)
                t[3] += int(r["returned"] or 0) == 0
            text += "- Searches: " + "; ".join(f"{k} {v[0]} requests, {v[1]} results, {v[2]} kept, {v[3]} empty"
                                               for k, v in sorted(per.items())) + "\n"
    (out / "summary.md").write_text(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
