# registry

## Purpose

The register of websites, per country, that publish grid and renewable plant data (plus the weather and resource sources the products use). One place every product looks up "where does country X publish plants, grid, generation, queues?", and the seed list for new `data/sources/<source>` adapters. Asked for by Vivek on 10 Dec 2026.

It answers three questions for any area. For a country or a state, who publishes energy data there? Down to which level (country, state, county or point) can each source be cut? And what link can we call to get data? It also watches recurring official reports (CEA-style monthly and annual PDFs) for new issues.

Files:
- `sources.csv`: hand-checked rows, one per site, with access method, API docs, auth, licence finding and which product uses it. 159 rows, 85+ countries.
- `reports.csv`: 83 report series to watch (CEA installed capacity, transmission and executive summary reports, CTUIL margins, EIA Electric Power Monthly and 860M, DESNZ Energy Trends, Bundesnetzagentur Kraftwerksliste, AEMO generation information, and others). It also holds a generic series for every PDF-only publisher, including each Indian state's regulator and transmission company. The scan lists matching files on each listing page and reports the files it has not seen before.
- `coverage.csv` (generated, checked by a test): one line per country (248) and per top-level state or province (3,507, ISO 3166-2). Each line counts own publishers, national sources that reach state level, sources that reach county level, sources with a test link, report series and leads.
- `subdivisions.csv`, `countries.csv`: ISO 3166-1 and top-level ISO 3166-2 lists (from the Debian iso-codes data via pycountry, 11 Dec 2026).
- `local_publishers.csv` and `local_datasets.csv`: the local tier. Counties, districts, cities, towns, utilities and state agencies that publish energy datasets (every plant type, the grid, electricity consumption and production), found by the weekly harvest of the catalogue platforms they publish on: Socrata (US and Canadian cities, counties and states), ArcGIS Hub (local governments and utilities worldwide) and data.europa.eu (which gathers every EU country's national, regional and municipal portals). Only publishers below national level are committed; national bodies stay in `sources.csv`. `country` or `subdivision` is empty when the catalogue does not say where a publisher is. Vivek asked for this on 11 Dec 2026: "if there are cities or towns giving us this data get it".
- `leads.csv`: about 1,360 unreviewed links for 179 countries, imported from two curated lists (Awesome Electrical Grid Mapping, CC0; Electricity Maps DATA_SOURCES.md). A lead becomes a source when a person checks it and adds a row to `sources.csv`.

## Inputs

- `sources.csv` (edited by hand in PRs). Columns: `id, name, publisher, countries, subdivision, kinds, access, auth, url, api_docs, formats, update_freq, licence, licence_status, source_id, used_by, status, notes`.
  - `countries`: ISO 3166-1 alpha-3 codes joined by `;`, or `*` for global. `subdivision`: ISO 3166-2 (e.g. `IN-RJ`) for state publishers.
  - `kinds`: plants, grid, generation, demand, capacity, market, queue, outages, weather, resource, regulation.
  - `access`: api, download, pdf, html. `auth`: none, free_key, account, paid.
  - `licence_status`: `read` only when someone read the terms; otherwise `to_confirm`. Detailed licence findings stay in the root `shared-sources.md`.
  - `source_id`: equals the adapter's `SOURCE_ID` and the `sources` table key (`data/schema/001_base.sql`) when we already ingest it.
  - `used_by`: globe, forecast, ledger. `status`: listed, sampled, in_use, retired.
  - `granularity`: the finest area the data can be cut to: `country`, `state`, `county`, `city` or `point` (plants, turbines, substations or weather points, which can be summed to any area).
  - `ping`: a concrete link that should return data (JSON, CSV, XML or a file listing). `ping_template`: the same link with placeholders such as `{state2}`, `{county}`, `{lat}`, `{lon}` or `{subdivision}`, for asking about one area. API keys appear only as `{EIA_API_KEY}`-style placeholders and come from environment settings.

Counties and districts are not written into `sources.csv` one by one, because there are tens of thousands of them. Those that publish their own energy data are found by the harvest and kept in the local tier above. A county is also served by every source for its country whose `granularity` is `county`, `city` or `point`, and the `ping_template` shows how to ask for it (e.g. USGS solar and wind databases by `p_county`, Energinet by municipality, ODRÉ by département).
- `leads.csv`, rebuilt from saved copies of the curated lists with `python -m services.jobs.scan_sources leads`.
- `country_names.csv`: country name and alias to alpha-3, used to read the lists.

## Outputs

Python entry (`from data.registry import ...`): `load`, `validate`, `problems`, `find(country=, kind=, product=, subdivision=, level=, direct_only=)`, `coverage`, `load_reports`, `report_problems`, `tag_leads`, `load_leads`, `served` (the `sources/v1` document, see `docs/contracts/sources-v1.md`), `load_local`, `load_local_publishers`, `local_only`, and the pure scan and harvest parsers used by `services/jobs/scan_sources.py`.

## How to run and test

`python -m pytest data/registry`. Samples in `tests/samples/`: the real Awesome Electrical Grid Mapping README (10 Dec 2026), a real GitHub search response, the first 20 results each from the 11 Dec 2026 harvest of ArcGIS Hub, Socrata and data.europa.eu, and small hand-written CKAN, Zenodo and HTML samples.

## Depends on

Python standard library only.

## How it fails

`validate` raises with every broken rule listed (bad country code, unknown kind, duplicate id or URL, empty licence), and every scan command stops before fetching anything. CI runs the tests, so a bad row cannot merge.

## Data freshness

`sources.csv` rows were written from desk research on 10 Dec 2026 and none is sampled yet unless `status` says so. The weekly scan (`.github/workflows/source-scan.yml`) checks every URL still answers, flags changed pages, re-reads the curated lists and looks for new sources; results land on the `source-scan-results/latest` branch for review.

First scan (10 Dec 2026, GitHub's US runners): 129 of 160 URLs answered. 11 returned 403 or 429 (sites that block bots, e.g. IRENA, Ember, AEMO), and 14 failed on DNS, timeout, reset or TLS. Six Indian government sites (Grid-India, Vidyut PRAVAH, MERIT, CERC, SRPC, data.gov.in) reset, refused or timed out from that runner, while other Indian sites (CTUIL, CEA, NPP, ERPC, SECI, IEX) answered. The cause is untested: it may be a block on foreign IPs, on data-centre IPs or on our user agent. Test from a browser-like user agent and from an India-hosted machine before deciding where Indian jobs run. Dead URLs found in that scan were corrected (HIFLD, Ofgem, GSE, CAMMESA, REE).

Second scan (11 Dec 2026, after adding areas): 165 of 235 URLs answered. Of the 75 new Indian state publisher sites, most timed out or failed TLS from GitHub's runners, while 4 had dead hostnames, which were fixed or dropped. 23 of the 26 test links that need no key returned data. Whether the Indian state sites block foreign IPs, data-centre IPs or bots is still untested; checking them from a machine in India is the next step.

Local harvest (11 and 12 Dec 2026, five runs in GitHub Actions). The latest run made about 1,700 searches over ArcGIS Hub, Socrata, data.gov, data.europa.eu, data.gouv.fr, the Opendatasoft hub and the national CKAN catalogues of the UK, Australia, Canada, Ireland, Germany, Italy, Switzerland, the Netherlands and open.africa. It found 20,186 energy datasets from 3,852 publishers in 61 countries. 920 of those publishers are below national level (418 cities and towns, 340 counties, districts and councils, 149 state or regional bodies, 13 utilities) with 2,379 datasets; 597 are placed in a country (176 in the US, 144 placed in a state) and 205 of the other 323 have a map point from their ArcGIS extent. Lessons: the first run was mostly noise (personal ArcGIS accounts, and "plant" matching fish facilities), so a dataset needs an electricity or energy word and ArcGIS items need an organisation account; catalog.data.gov left CKAN in 2025 and is read through api.data.gov (`DATA_GOV_KEY`, else DEMO_KEY at about 50 calls a day); data.govt.nz responses exceed the 2 MB fetch cap. Most local governments publish no energy datasets on catalogues; their figures reach us through national sources at county or point level (EIA-861 per utility, EIA-923 per plant). Next: review the 920 by hand into `sources.csv` where a publisher has several useful datasets, and place the 205 map points into countries and states.

## Owner and status

Vivek decides. Status: built; weekly scan live once merged.
