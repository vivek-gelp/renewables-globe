# registry

## Purpose

The register of websites, per country, that publish grid and renewable plant data (plus the weather and resource sources the products use). One place every product looks up "where does country X publish plants, grid, generation, queues?", and the seed list for new `data/sources/<source>` adapters. Asked for by Vivek on 10 Dec 2026.

Two tiers:
- `sources.csv`: hand-checked rows, one per site, with access method, API docs, auth, licence finding and which product uses it. 159 rows, 85+ countries.
- `leads.csv`: about 1,360 unreviewed links for 179 countries, imported from two curated lists (Awesome Electrical Grid Mapping, CC0; Electricity Maps DATA_SOURCES.md). A lead becomes a source when a person checks it and adds a row to `sources.csv`.

## Inputs

- `sources.csv` (edited by hand in PRs). Columns: `id, name, publisher, countries, subdivision, kinds, access, auth, url, api_docs, formats, update_freq, licence, licence_status, source_id, used_by, status, notes`.
  - `countries`: ISO 3166-1 alpha-3 codes joined by `;`, or `*` for global. `subdivision`: ISO 3166-2 (e.g. `IN-RJ`) for state publishers.
  - `kinds`: plants, grid, generation, demand, capacity, market, queue, outages, weather, resource, regulation.
  - `access`: api, download, pdf, html. `auth`: none, free_key, account, paid.
  - `licence_status`: `read` only when someone read the terms; otherwise `to_confirm`. Detailed licence findings stay in the `docs/dossier/shared-sources.md`.
  - `source_id`: equals the adapter's `SOURCE_ID` and the `sources` table key (`data/schema/001_base.sql`) when we already ingest it.
  - `used_by`: globe, forecast, ledger. `status`: listed, sampled, in_use, retired.
- `leads.csv`, rebuilt from saved copies of the curated lists with `python -m services.jobs.scan_sources leads`.
- `country_names.csv`: country name and alias to alpha-3, used to read the lists.

## Outputs

Python entry (`from data.registry import ...`): `load`, `validate`, `problems`, `find(country=, kind=, product=, subdivision=)`, `load_leads`, `served` (the `sources/v1` document, see `docs/contracts/sources-v1.md`), and the pure scan parsers used by `services/jobs/scan_sources`.

## How to run and test

`python -m pytest data/registry`. Samples in `tests/samples/`: the real Awesome Electrical Grid Mapping README (10 Dec 2026), a real GitHub search response, and small hand-written CKAN, Zenodo and HTML samples.

## Depends on

Python standard library only.

## How it fails

`validate` raises with every broken rule listed (bad country code, unknown kind, duplicate id or URL, empty licence), and every scan command stops before fetching anything. CI runs the tests, so a bad row cannot merge.

## Data freshness

`sources.csv` rows were written from desk research on 10 Dec 2026 and none is sampled yet unless `status` says so. The weekly scan (`.github/workflows/source-scan.yml`) checks every URL still answers, flags changed pages, re-reads the curated lists and looks for new sources; results land on the `source-scan-results/latest` branch for review.

First scan (10 Dec 2026, GitHub's US runners): 129 of 160 URLs answered. 11 returned 403 or 429 (sites that block bots, e.g. IRENA, Ember, AEMO), and 14 failed on DNS, timeout, reset or TLS. Six Indian government sites (Grid-India, Vidyut PRAVAH, MERIT, CERC, SRPC, data.gov.in) reset, refused or timed out from that runner, while other Indian sites (CTUIL, CEA, NPP, ERPC, SECI, IEX) answered. The cause is untested: it may be a block on foreign IPs, on data-centre IPs or on our user agent. Test from a browser-like user agent and from an India-hosted machine before deciding where Indian jobs run. Dead URLs found in that scan were corrected (HIFLD, Ofgem, GSE, CAMMESA, REE).

## Owner and status

Vivek decides. Status: built; weekly scan live once merged.
