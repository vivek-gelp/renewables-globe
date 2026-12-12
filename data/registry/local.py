"""Local publishers: counties, districts, cities, towns and utilities that publish energy datasets.

There are tens of thousands of local governments, and most publish through a few catalogue platforms:
Socrata (US and Canadian cities, counties and states), ArcGIS Hub (local governments and utilities worldwide),
CKAN portals and the EU's data.europa.eu, which harvests every EU member state's national, regional and municipal
portals. The weekly harvest (services/jobs/scan_sources.py `local`) searches them for energy datasets. These
functions turn each response into rows tagged with country, state and locality, so they can be tested offline.
"""
from __future__ import annotations

import csv
import re
from pathlib import Path

from .areas import region_to_subdivision
from .scan import guess_country, host

LOCAL_COLUMNS = ["url", "title", "publisher", "level", "country", "subdivision", "locality", "portal", "domain", "kinds",
                 "updated", "lon", "lat"]

# Energy searches, in the main languages of the catalogues.
# Every plant type, the grid, and electricity consumption and production (Vivek, 11 Dec 2026: "all types of power
# plants, electricity consumption and production data", as fine as possible).
QUERIES = [
    "power plant", "power station", "generating units", "solar", "photovoltaic", "solar permits", "rooftop solar",
    "wind turbine", "hydroelectric", "hydropower dam", "coal power", "natural gas power plant", "nuclear power",
    "biomass energy", "geothermal", "battery storage", "combined heat and power", "diesel generator",
    "electric substation", "transmission line", "distribution feeder", "hosting capacity", "interconnection queue",
    "electricity consumption", "electricity usage", "energy consumption buildings", "energy benchmarking",
    "electricity generation", "energy production", "net metering", "electric utility", "streetlight energy",
]
QUERIES_EU = ["kraftwerk", "stromverbrauch", "energieverbrauch", "centrale électrique", "consommation électrique",
              "central eléctrica", "consumo eléctrico", "centrale elettrica", "consumo energetico", "elektriciteitsverbruik",
              "energieverbruik", "elforbrug", "sähkönkulutus", "zużycie energii", "hydro", "biomass", "nuclear",
              "photovoltaik", "solaranlagen", "windkraft", "photovoltaïque", "éolien", "fotovoltaica", "fotovoltaico",
              "zonnepanelen", "windturbines", "solcelle", "aurinkovoima", "fotowoltaika", "energia rinnovabile",
              "solar", "wind turbine", "renewable energy", "electricity"]

KIND_WORDS = {
    "plants": ["solar", "photovolta", "pv ", "wind", "turbine", "power plant", "power station", "generat", "rooftop",
               "photovoltaik", "fotovolta", "zonnepan", "windkraft", "éolien", "solaire", "aurinko", "solcelle", "fotowoltai",
               "hydro", "dam ", "coal", "natural gas", "nuclear", "biomass", "biogas", "geothermal", "battery", "storage",
               "chp", "cogeneration", "diesel", "kraftwerk", "centrale", "central eléctrica", "usina"],
    "grid": ["substation", "transmission", "power line", "distribution line", "feeder", "hosting capacity", "grid",
             "umspann", "netz", "réseau"],
    "demand": ["consumption", "usage", "demand", "load", "verbrauch", "consommation", "consumo", "benchmarking",
               "kwh", "verbruik", "forbrug", "kulutus", "zużycie"],
    "generation": ["generation", "production", "output", "erzeugung", "produktion", "production d", "producción",
                   "produzione", "opwek", "megawatt hours", "mwh"],
    "capacity": ["capacity", "installed", "kapazit", "leistung", "puissance"],
}
_LEVEL_PATTERNS = [
    ("state", r"^(kanton|canton|regione|generalitat|bundesland|freistaat|land) "),  # 'Kanton Basel-Stadt' is a canton
    ("county", r"\b(county|counties|district|parish|borough|kreis|landkreis|département|departement|provincia|province of|"
               r"council|regional municipality|comarca|okres|powiat|maakunta|län|provincie|provincia di|diputación|"
               r"conseil départemental|bezirk)\b"),
    ("city", r"\b(city|town|village|township|municipal|municipality|\w*gemeinde|\w*stadt|kommune|ville|commune|ayuntamiento|"
             r"concello|ajuntament|comune|comune di|gemeente|metropolitan|metro|mairie|cité|ciudad|prefeitura|nagar|corporation of|"
             r"commune de|ville de|métropole|agglomération|communauté de communes|stad|kaupunki|kommun|gmina|miasto)\b"),
    ("utility", r"\b(utility|utilities|electric cooperative|co-op|power company|energy company|stadtwerke|discom|"
                r"electricity board|power district|light and power|water and power|public power)\b"),
    ("state", r"\b(state of|commonwealth of|department of energy|state energy|land |freistaat|région|region |regione|comunidad|"
              r"generalitat|junta de|kanton|canton|bundesland|provincial government)\b"),
]
US_STATES = {
    "al": "US-AL", "ak": "US-AK", "az": "US-AZ", "ar": "US-AR", "ca": "US-CA", "co": "US-CO", "ct": "US-CT", "de": "US-DE",
    "fl": "US-FL", "ga": "US-GA", "hi": "US-HI", "id": "US-ID", "il": "US-IL", "in": "US-IN", "ia": "US-IA", "ks": "US-KS",
    "ky": "US-KY", "la": "US-LA", "me": "US-ME", "md": "US-MD", "ma": "US-MA", "mi": "US-MI", "mn": "US-MN", "ms": "US-MS",
    "mo": "US-MO", "mt": "US-MT", "ne": "US-NE", "nv": "US-NV", "nh": "US-NH", "nj": "US-NJ", "nm": "US-NM", "ny": "US-NY",
    "nc": "US-NC", "nd": "US-ND", "oh": "US-OH", "ok": "US-OK", "or": "US-OR", "pa": "US-PA", "ri": "US-RI", "sc": "US-SC",
    "sd": "US-SD", "tn": "US-TN", "tx": "US-TX", "ut": "US-UT", "vt": "US-VT", "va": "US-VA", "wa": "US-WA", "wv": "US-WV",
    "wi": "US-WI", "wy": "US-WY", "dc": "US-DC",
}
_ISO2_TO_ISO3 = None


def _iso3(iso2: str) -> str:
    global _ISO2_TO_ISO3
    if _ISO2_TO_ISO3 is None:
        from .areas import countries
        _ISO2_TO_ISO3 = {c["iso2"].upper(): iso3 for iso3, c in countries().items()}
    return _ISO2_TO_ISO3.get((iso2 or "").upper()[:2], "")


# A dataset counts only if it is about electricity or energy: words such as "plant", "dam" or "load" alone also
# match fish hatcheries, water districts and traffic counts (first harvest, 11 Dec 2026).
_ENERGY = re.compile(
    r"electric|electricity|energy|power|solar|photovolt|wind (farm|turbine|energy|power|generat)|wind ?turbine|kwh|mwh|"
    r"megawatt|kilowatt|substation|transmission line|hydroelectric|hydropower|nuclear|geothermal|biomass|biogas|"
    r"cogeneration|combined heat|net metering|interconnection|hosting capacity|strom|energie|kraftwerk|elektri|"
    r"énergie|électri|energía|eléctric|energia|elettric|fotovolt|photovolta|éolien|eólic|eolic|windkraft|"
    r"zonnepan|windturbine|elforbrug|sähkö|aurinkovoima|fotowoltai|solcelle|usina")


def is_energy(text: str) -> bool:
    return bool(_ENERGY.search((text or "").lower()))


def kinds_of(text: str) -> str:
    if not is_energy(text):
        return ""
    t = f" {text.lower()} "
    return ";".join(k for k, words in KIND_WORDS.items() if any(w in t for w in words))


# ArcGIS Online accounts of individuals look like 'jsmith_agol', 'name@uni.edu_UNI' or 'Teslovychmariana'.
_PERSON = re.compile(r"@|^[^\s]+_[^\s]+$|^[a-z0-9.]+$|^[A-Za-z]+[0-9]+$")  # 'TVA-GIS', 'CSIRO' pass


def is_person(name: str) -> bool:
    return not name or bool(_PERSON.search(name.strip()))


def level_of(publisher: str, domain: str = "") -> str:
    """Government level of a publisher from its name (and domain): county, city, utility, state or country."""
    text = f"{publisher} {domain.replace('.', ' ')}".lower()
    for level, pattern in _LEVEL_PATTERNS:
        if re.search(pattern, text):
            return level
    d = domain.lower()
    if re.search(r"cityof|townof|villageof|\.city$|city\.|municipal", d):
        return "city"
    if "county" in d or re.search(r"\.co\.[a-z]{2}\.us$", d):
        return "county"
    if re.fullmatch(r"(data|opendata|www)\.[a-z]{2}\.gov", d) and d.split(".")[1] in US_STATES:
        return "state"
    return "unknown"


def us_state(domain: str, publisher: str = "") -> str:
    """'data.ny.gov' -> 'US-NY'; 'data.cityofchicago.org' + 'City of Chicago, Illinois' -> 'US-IL'."""
    parts = domain.lower().split(".")
    if len(parts) >= 2 and parts[-1] == "gov" and parts[-2] in US_STATES:
        return US_STATES[parts[-2]]
    if len(parts) >= 3 and parts[-1] == "us" and parts[-2] in US_STATES:  # e.g. data.co.boulder.us style
        return US_STATES[parts[-2]]
    m = re.search(r",\s*([A-Z]{2})\b", publisher or "")  # 'Montgomery County, MD'
    if m and m.group(1).lower() in US_STATES:
        return US_STATES[m.group(1).lower()]
    for word in re.findall(r"[A-Za-z][A-Za-z ]+", publisher or ""):
        code = region_to_subdivision("USA", word.strip())
        if code:
            return code
    text = f" {(publisher or '').lower()} "  # 'California Energy Commission', 'Lake County Illinois GIS'
    for name, code in _us_state_names():
        if f" {name} " in text and not (name == "washington" and "washington dc" in text):
            return code
    return ""


_US_NAMES: list[tuple[str, str]] = []


def _us_state_names() -> list[tuple[str, str]]:
    if not _US_NAMES:
        from .registry import subdivisions
        _US_NAMES.extend(sorted(((v["name"].lower(), k) for k, v in subdivisions().items() if v["country"] == "USA"),
                                key=lambda x: -len(x[0])))
    return _US_NAMES


def locality_of(publisher: str) -> str:
    """'City of Boulder' -> 'Boulder'; 'Montgomery County, MD' -> 'Montgomery County'."""
    p = re.sub(r"(?i)^(the\s+)?(city|town|village|county|municipality|borough|district)\s+of\s+", "", publisher or "").strip()
    return p.split(",")[0].strip()[:80]


def socrata_rows(payload: dict) -> list[dict]:
    """Socrata Discovery API (api.us.socrata.com / api.eu.socrata.com /api/catalog/v1) -> rows."""
    out = []
    for res in payload.get("results") or []:
        r, meta = res.get("resource") or {}, res.get("metadata") or {}
        domain = meta.get("domain") or host(res.get("permalink") or res.get("link") or "")
        dmeta = {d.get("key", ""): d.get("value", "") for d in (res.get("classification") or {}).get("domain_metadata") or []}
        publisher = (r.get("attribution") or dmeta.get("Common-Core_Publisher") or (res.get("owner") or {}).get("display_name")
                     or domain)
        url = res.get("permalink") or res.get("link") or ""
        title = r.get("name") or ""
        if not url or not kinds_of(f"{title} {r.get('description') or ''}"):
            continue
        country = guess_country(url) or ("USA" if domain.endswith((".gov", ".us")) or "api.us" in str(payload.get("_api", ""))
                                         else "")
        sub = us_state(domain, publisher) if country == "USA" else ""
        level = level_of(publisher, domain)
        out.append({"url": url, "title": title[:160], "publisher": publisher[:120], "level": level, "country": country,
                    "subdivision": sub, "locality": locality_of(publisher) if level in {"city", "county"} else "",
                    "portal": "socrata", "domain": domain, "kinds": kinds_of(f"{title} {r.get('description') or ''}"),
                    "updated": (r.get("updatedAt") or "")[:10], "lon": "", "lat": ""})
    return out


def centre(extent, max_deg: float = 10.0) -> tuple[str, str]:
    """Centre of an ArcGIS extent [[xmin, ymin], [xmax, ymax]] (WGS84) when it is local-sized (under max_deg across),
    so a publisher whose catalogue entry names no country can still be placed. Returns ('', '') otherwise."""
    if isinstance(extent, dict):  # GeoJSON polygon, as the Hub OGC search returns it
        try:
            xs = [pt[0] for pt in extent["coordinates"][0]]
            ys = [pt[1] for pt in extent["coordinates"][0]]
            extent = [[min(xs), min(ys)], [max(xs), max(ys)]]
        except (KeyError, IndexError, TypeError):
            return "", ""
    try:
        (x0, y0), (x1, y1) = extent
        x0, y0, x1, y1 = float(x0), float(y0), float(x1), float(y1)
    except (TypeError, ValueError):
        return "", ""
    if not (-180 <= x0 <= x1 <= 180 and -90 <= y0 <= y1 <= 90) or x1 - x0 > max_deg or y1 - y0 > max_deg:
        return "", ""
    return f"{(x0 + x1) / 2:.4f}", f"{(y0 + y1) / 2:.4f}"


def arcgis_hub_rows(payload: dict) -> list[dict]:
    """ArcGIS Hub OGC search (hub.arcgis.com/api/search/v1/collections/dataset/items) -> rows."""
    out = []
    for f in payload.get("features") or []:
        p = f.get("properties") or {}
        title = p.get("title") or p.get("name") or ""
        publisher = p.get("orgName") or p.get("source") or ""
        if not p.get("orgId") or publisher == p.get("owner") or is_person(publisher):
            continue  # personal ArcGIS Online accounts: student work and copies, not publishers
        item_id = p.get("id") or f.get("id") or ""
        url = p.get("url") or ""
        if not url.startswith("http") and item_id:
            url = f"https://hub.arcgis.com/datasets/{item_id}"
        if not url:
            continue
        text = f"{title} {p.get('snippet') or ''} {p.get('description') or ''}"
        if not kinds_of(text):
            continue
        culture = str(p.get("culture") or "")
        # The organisation's locale ('en-nz') is the best country hint the search gives; en-us is also the default
        # for many non-US accounts, so a US guess needs a US state in the name as well.
        country = _iso3(p.get("region") or "") or guess_country(url)
        if not country and re.fullmatch(r"[a-z]{2}-[a-z]{2}", culture):
            guess = _iso3(culture[-2:])
            country = guess if guess != "USA" or us_state("", publisher) else ""
        level = level_of(publisher)
        sub = us_state(host(url), publisher) if country == "USA" else ""
        modified = p.get("modified")
        updated = str(modified)[:10] if isinstance(modified, str) else ""
        lon, lat = centre(p.get("extent") or f.get("geometry"))
        out.append({"url": url, "title": title[:160], "publisher": publisher[:120], "level": level, "country": country,
                    "subdivision": sub, "locality": locality_of(publisher) if level in {"city", "county"} else "",
                    "portal": "arcgis-hub", "domain": host(url), "kinds": kinds_of(text), "updated": updated,
                    "lon": lon, "lat": lat})
    return out


def _text(value) -> str:
    """data.europa.eu gives titles as {'en': ..., 'de': ...}."""
    if isinstance(value, dict):
        return value.get("en") or next(iter(value.values()), "") or ""
    return value or ""


def eu_portal_rows(payload: dict) -> list[dict]:
    """data.europa.eu search API (/api/hub/search/search?filter=dataset) -> rows."""
    out = []
    for d in (payload.get("result") or {}).get("results") or []:
        title = _text(d.get("title"))
        desc = _text(d.get("description"))
        if not kinds_of(f"{title} {desc}"):
            continue
        pub = d.get("publisher") or {}
        publisher = pub.get("name") if isinstance(pub, dict) else str(pub)
        country = (d.get("country") or {}).get("id", "") if isinstance(d.get("country"), dict) else ""
        cat = d.get("catalog") or {}
        country = country or ((cat.get("country") or {}).get("id", "") if isinstance(cat, dict) else "")
        iso3 = _iso3(country)
        url = f"https://data.europa.eu/data/datasets/{d.get('id')}" if d.get("id") else ""
        if not url:
            continue
        level = level_of(publisher or "", "")
        out.append({"url": url, "title": title[:160], "publisher": (publisher or "")[:120], "level": level, "country": iso3,
                    "subdivision": "", "locality": locality_of(publisher or "") if level in {"city", "county"} else "",
                    "portal": "data.europa.eu", "domain": host(url), "kinds": kinds_of(f"{title} {desc}"),
                    "updated": str(d.get("modified") or "")[:10], "lon": "", "lat": ""})
    return out


# National CKAN catalogues that also carry their cities', counties' and regions' datasets (harvested or published
# directly). Country is fixed per portal; the organisation names the publisher.
CKAN_PORTALS = {
    "data.gov.uk": ("GBR", "https://data.gov.uk/api/action/package_search"),
    "data.gov.au": ("AUS", "https://data.gov.au/data/api/3/action/package_search"),
    "open.canada.ca": ("CAN", "https://open.canada.ca/data/api/action/package_search"),
    "catalogue.data.govt.nz": ("NZL", "https://catalogue.data.govt.nz/api/3/action/package_search"),
    "data.gov.ie": ("IRL", "https://data.gov.ie/api/3/action/package_search"),
    "govdata.de": ("DEU", "https://www.govdata.de/ckan/api/3/action/package_search"),
    "dati.gov.it": ("ITA", "https://www.dati.gov.it/opendata/api/3/action/package_search"),
    "opendata.swiss": ("CHE", "https://opendata.swiss/api/3/action/package_search"),
    "data.overheid.nl": ("NLD", "https://data.overheid.nl/data/api/3/action/package_search"),
    "open.africa": ("", "https://open.africa/api/3/action/package_search"),
}
QUERIES_CKAN = ["power plant", "solar", "photovoltaic", "wind turbine", "hydropower", "electricity consumption",
                "energy consumption", "energy production", "electricity generation", "substation", "biomass", "nuclear",
                "coal", "geothermal", "battery storage", "combined heat and power", "energy benchmarking", "net metering"]
# catalog.data.gov left CKAN in 2025 (its package_search answered 404 on 12 Dec 2026); the new search API is on
# api.data.gov and needs a free key (DEMO_KEY allows about 50 calls a day). Organisations carry their type
# ('City Government', 'County Government', 'State Government'), which sets the level directly.
DATAGOV_API = "https://api.gsa.gov/technology/datagov/v4/search"
_ORG_TYPES = {"city": "city", "municipal": "city", "county": "county", "state": "state", "tribal": "county",
              "utility": "utility"}
DATAGOUV_API = "https://www.data.gouv.fr/api/1/datasets/"
ODS_API = "https://data.opendatasoft.com/api/explore/v2.1/catalog/datasets"


def _row(url, title, publisher, country, portal, text, updated="", domain="") -> dict | None:
    kinds = kinds_of(text)
    if not url or not kinds or not publisher:
        return None
    level = level_of(publisher, domain)
    sub = us_state(domain, publisher) if country == "USA" else ""
    if not sub and country and level in {"state", "county", "city"}:
        sub = region_to_subdivision(country, publisher) or ""
    return {"url": url, "title": (title or "")[:160], "publisher": publisher[:120], "level": level, "country": country,
            "subdivision": sub, "locality": locality_of(publisher) if level in {"city", "county"} else "",
            "portal": portal, "domain": domain or host(url), "kinds": kinds, "updated": (updated or "")[:10],
            "lon": "", "lat": ""}


def ckan_rows(payload: dict, portal: str, country: str) -> list[dict]:
    """CKAN package_search (national catalogues: data.gov, data.gov.uk, GovData, dati.gov.it, ...) -> rows."""
    out = []
    base = "https://" + portal
    for d in (payload.get("result") or {}).get("results") or []:
        org = d.get("organization") or {}
        extras = {e.get("key"): e.get("value") for e in d.get("extras") or [] if isinstance(e, dict)}
        publisher = extras.get("publisher") or (org.get("title") if isinstance(org, dict) else "") or d.get("author") or ""
        publisher = _text(publisher)  # opendata.swiss gives {'de': ..., 'en': ..., 'fr': ...}
        title = _text(d.get("title"))
        url = f"{base}/dataset/{d.get('name') or d.get('id')}" if (d.get("name") or d.get("id")) else ""
        row = _row(url, title, str(publisher), country or guess_country(d.get("url") or ""), f"ckan:{portal}",
                   f"{title} {_text(d.get('notes'))}", d.get("metadata_modified") or "")
        if row:
            out.append(row)
    return out


def datagov_rows(payload: dict) -> list[dict]:
    """api.data.gov catalog search v4 (catalog.data.gov) -> rows. Federal datasets are dropped later by local_only."""
    out = []
    for d in payload.get("results") or []:
        org = d.get("organization") or {}
        otype = str(org.get("organization_type") or "").lower()
        publisher = d.get("publisher") or org.get("name") or ""
        slug = d.get("slug") or ""
        row = _row(f"https://catalog.data.gov/dataset/{slug}" if slug else "", d.get("title"), str(publisher), "USA",
                   "data.gov", f"{d.get('title') or ''} {d.get('description') or ''}", d.get("modified") or "")
        if row:
            level = next((v for k, v in _ORG_TYPES.items() if k in otype), "")
            if level:
                row["level"] = level
                row["locality"] = locality_of(str(publisher)) if level in {"city", "county"} else ""
            elif "federal" in otype:
                row["level"] = "unknown"
            out.append(row)
    return out


def datagouv_rows(payload: dict) -> list[dict]:
    """data.gouv.fr /api/1/datasets/ -> rows (communes, départements and régions publish there)."""
    out = []
    for d in payload.get("data") or []:
        org = d.get("organization") or {}
        publisher = org.get("name") if isinstance(org, dict) else ""
        row = _row(d.get("page") or "", d.get("title"), publisher or "", "FRA", "data.gouv.fr",
                   f"{d.get('title') or ''} {d.get('description') or ''}", d.get("last_modified") or "")
        if row:
            out.append(row)
    return out


def ods_rows(payload: dict) -> list[dict]:
    """Opendatasoft data hub (data.opendatasoft.com explore v2.1 catalog) -> rows. Many French, Swiss and Belgian
    cities and regions run Opendatasoft portals that federate into the hub."""
    out = []
    for d in payload.get("results") or []:
        m = (d.get("metas") or {}).get("default") or {}
        ds = d.get("dataset_id") or ""
        publisher = m.get("publisher") or ""
        territory = m.get("territory") or []
        country = ""
        if isinstance(territory, list) and territory:
            country = _iso3(str(territory[0])[:2]) if len(str(territory[0])) == 2 else ""
        row = _row(f"https://data.opendatasoft.com/explore/dataset/{ds}/" if ds else "", m.get("title"), publisher,
                   country, "opendatasoft", f"{m.get('title') or ''} {m.get('description') or ''} {' '.join(m.get('keyword') or [])}",
                   m.get("modified") or "")
        if row:
            out.append(row)
    return out


def merge_local(lists: list[list[dict]]) -> list[dict]:
    """One row per dataset URL, sorted by country, state, level, publisher."""
    best: dict[str, dict] = {}
    for row in (r for lst in lists for r in lst):
        best.setdefault(row["url"].rstrip("/"), row)
    order = {"state": 0, "county": 1, "city": 2, "utility": 3, "unknown": 4}
    return sorted(best.values(), key=lambda r: (r["country"], r["subdivision"], order.get(r["level"], 9), r["publisher"], r["title"]))


def publishers(rows: list[dict]) -> list[dict]:
    """Local publishers with how many energy datasets each has: the list of sites to watch per area."""
    agg: dict[tuple, dict] = {}
    for r in rows:
        k = (r["country"], r["subdivision"], r["publisher"], r["domain"])
        a = agg.setdefault(k, {"country": r["country"], "subdivision": r["subdivision"], "publisher": r["publisher"],
                               "level": r["level"], "locality": r["locality"], "portal": r["portal"], "domain": r["domain"],
                               "datasets": 0, "kinds": set(), "lon": "", "lat": ""})
        a["datasets"] += 1
        if not a["lon"] and r.get("lon"):
            a["lon"], a["lat"] = r["lon"], r.get("lat", "")
        a["kinds"].update(k2 for k2 in r["kinds"].split(";") if k2)
    out = [{**a, "kinds": ";".join(sorted(a["kinds"]))} for a in agg.values()]
    return sorted(out, key=lambda a: (a["country"], a["subdivision"], -a["datasets"], a["publisher"]))


PUBLISHER_COLUMNS = ["country", "subdivision", "publisher", "level", "locality", "portal", "domain", "datasets", "kinds",
                     "lon", "lat"]


LOCAL_LEVELS = {"county", "city", "utility", "state"}
DATASETS_PATH = Path(__file__).parent / "local_datasets.csv"
PUBLISHERS_PATH = Path(__file__).parent / "local_publishers.csv"


def load_local(path: str | Path = DATASETS_PATH) -> list[dict]:
    """Committed local datasets (counties, cities, utilities, state agencies), from the reviewed harvest."""
    p = Path(path)
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_local_publishers(path: str | Path = PUBLISHERS_PATH) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    with p.open(newline="", encoding="utf-8") as f:
        return [{**r, "datasets": int(r["datasets"] or 0)} for r in csv.DictReader(f)]


def local_only(rows: list[dict]) -> list[dict]:
    """Rows from publishers below national level (or state agencies); national bodies and unknowns dropped."""
    return [r for r in rows if r["level"] in LOCAL_LEVELS]
