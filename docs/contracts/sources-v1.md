# Contract: sources/v1

How other products (forecasting `open-re-forecast`, `plant-ledger`) and the globe's own web app read the source register: which websites publish grid, plant, generation, market and weather data for a country. This repo owns the register (`data/registry/`) and the shape. Agreed with the globe build thread on 10 Dec 2026; Vivek's rule applies: each product has its own database and products share no code, only this API or MCP.

## Rules
- Consumers never copy `sources.csv`; they read `sources.json` or the API, and may cache it for up to 7 days.
- `id` is stable. A removed site is kept with `status: retired` in the CSV and dropped from the served file.
- Fields are only added inside v1, never renamed, retyped or removed. A breaking change is `sources/v2`, served next to v1 for at least 90 days.
- `source_id`, when set, is the key of the `sources` table (`data/schema/001_base.sql`) and of `plants/v1` records, so a plant's `source_id` links to the site it came from.
- Licence: `licence_status: read` means someone read the terms; `to_confirm` means do not build a paid feature on it yet.
- Hidden countries (today `RUS`) are never returned, same as `plants/v1`.
- `leads` are unreviewed links from curated lists. Show them as "unchecked"; never ingest from a lead.

## Endpoints
Now: `GET {GLOBE_WEB_URL}/data/sources.json` (static, rebuilt on every deploy from `data/registry`).

Now: `GET {GLOBE_WEB_URL}/data/coverage.json`: one entry per country and per top-level state (`level`, `country`, `subdivision`, `name`, `direct`, `via_national`, `county_capable`, `pingable`, `reports`, `leads`, `local_publishers`, `source_ids`).

Now: `GET {GLOBE_WEB_URL}/data/local.json`: local publishers (counties, districts, cities, towns, utilities and state agencies) and their energy datasets, found by the harvest of the catalogue platforms they publish on. `publishers[]`: `country`, `subdivision`, `publisher`, `level` (`county`, `city`, `utility`, `state`), `locality`, `portal`, `domain`, `datasets`, `kinds`, `lon`, `lat`. `datasets[]`: `url`, `title`, `publisher`, `level`, `country`, `subdivision`, `locality`, `portal`, `domain`, `kinds`, `updated`, `lon`, `lat` (centre of the dataset's map extent when it is local-sized, else empty). `country` or `subdivision` is empty when the catalogue does not say where the publisher is. Milestone 4 adds `GET /v1/local?country=&subdivision=&level=&kind=` and MCP `find_local(...)`.

Milestone 4 API: `GET {GLOBE_API_URL}/v1/sources?country=IND&kind=grid&product=forecast&subdivision=IN-RJ&level=county&include_leads=false`. `country` matches the code or a global (`*`) row. `subdivision` returns that state's own publishers plus national and global sources whose `granularity` reaches state level. `level=state|county` keeps only sources that reach that level. `GET /v1/reports?country=IND&subdivision=IN-RJ` lists report series and `GET /v1/reports/new?since=2026-12-01` lists new report files. The MCP server exposes `find_sources(...)`, `find_reports(...)` and `area_coverage(country, subdivision)` with the same arguments and responses.

Added 11 Dec 2026 (v1, additive): `granularity`, `ping`, `ping_template` and `needs_key` on sources, `subdivision` on leads, and `reports` / `report_count`. Later the same day: `city` granularity, `local.json`, and `local_publishers` on coverage.

## Response
```json
{
  "contract": "sources/v1",
  "as_of": "2026-12-10",
  "count": 1,
  "sources": [{
    "id": "ind-ctuil",
    "name": "CTUIL connectivity margins and RE pooling stations",
    "publisher": "Central Transmission Utility of India",
    "countries": ["IND"],
    "subdivision": null,
    "kinds": ["grid", "queue"],
    "access": "pdf",
    "auth": "none",
    "url": "https://ctuil.in/renewable-energy-ol",
    "api_docs": null,
    "formats": ["pdf"],
    "update_freq": "monthly to irregular",
    "licence": "reuse terms not stated",
    "licence_status": "to_confirm",
    "source_id": "ctuil-margin",
    "used_by": ["globe"],
    "status": "in_use",
    "notes": "Annex-B and Annex-C substation margins; tentative RE PS coordinates",
    "granularity": "point",
    "ping": null,
    "ping_template": null,
    "needs_key": false
  }],
  "lead_count": 1,
  "leads": [{
    "url": "http://pse.kseb.in/PSEHome/resources/gridnew/index.html",
    "title": "GRID MAP OF KERALA",
    "countries": ["IND"],
    "region": "Kerala",
    "year": "2024",
    "licence": null,
    "tags": ["map"],
    "list_id": "awesome-grid-mapping",
    "subdivision": "IN-KL"
  }],
  "report_count": 1,
  "reports": [{
    "id": "ind-cea-capacity",
    "source": "ind-cea",
    "title": "CEA installed capacity report (all India and state-wise)",
    "countries": ["IND"],
    "subdivision": null,
    "frequency": "monthly",
    "listing_url": "https://cea.nic.in/installed-capacity-report/?lang=en",
    "link_pattern": "(?i)\\.(pdf|xlsx?)$",
    "kinds": ["capacity"],
    "notes": "State-wise capacity by fuel incl. RE"
  }]
}
```
Allowed values for `kinds`, `access`, `auth`, `status` and `used_by` are listed in `data/registry/README.md`. Unknown values are null, never empty strings.

## What each product uses it for
- Globe: the "Data sources" panel per country, and the list of next adapters to build (`kind=plants|grid`).
- Forecasting: per-country generation, demand and weather feeds (`product=forecast`, `kind=generation|demand|weather`).
- Plant Ledger: Indian settlement and market sources (`country=IND&product=ledger`), e.g. RPC DSM accounts and IEX prices.
