# renewables-globe

## Purpose
A free, live 3D globe of the world's renewable plants (estimated output now, per plant, with source and date on every record) that is the front door to paid India layers: connection readiness per ISTS substation from CTUIL margins, then site selection for one state. Spec: `docs/spec.md`. Validation dossiers: `docs/dossier/ideas/`.

## Stack
- Data jobs: Python 3.12+, pandas, numpy, pdfplumber; run in GitHub Actions.
- Database: Supabase (Postgres + PostGIS), migrations in `data/schema/`.
- Web: Vite + MapLibre GL (globe projection) in `apps/web`, hosted on Vercel.
- No AGPL code in this repo (World Monitor, Open-Meteo server excluded). No Cesium ion free-tier assets.

## Layout and folder rules
`data/sources/<source>` -> `layers/<layer>` -> `features/<feature>` -> `apps/web`, plus `services/jobs/<job>` (live jobs, one folder each), `services/research/<study>` (spikes, kept apart), `shared/py`, `infra`. Docs: `docs/spec.md`, `docs/architecture.md`, `docs/decisions/` (one dated file per decision), `docs/contracts/`, `docs/dossier/` (validation).
- Dependencies run one way: sources, layers, features, apps. Never back up the chain.
- Import a folder only through its `__init__.py` (Python) or `src/` entry (web), never its internals.
- A feature can be removed by deleting its folder; each feature has an `ENABLED` switch.
- Tests and sample data live in the folder they test.
- Every unit folder has a README with: Purpose; Inputs; Outputs; How to run and test; Depends on; How it fails; Data freshness; Owner and status. `python scripts/check_readmes.py` and `python scripts/check_imports.py` (tier order and entry-file imports) enforce this in CI. Update the README in the same PR as the code.

## Run and test
```
pip install -e ".[dev]"
python -m pytest -q
python scripts/check_readmes.py
python scripts/check_imports.py
ruff check .
python -m services.jobs.build_globe            # fetches pinned GPPD if missing
python scripts/make_clearsky_fixture.py        # Python reference for the browser estimate
python scripts/make_readiness_fixture.py       # Python reference for the browser readiness rule
python scripts/make_site_fixture.py            # Python reference for the browser site score
python -m services.jobs.build_site            # site_<state>.json + .bin per state with cells, site_states.json (after build_grid, build_readiness)
python -m services.jobs.build_globe --api-out apps/web/api-data && python -m services.jobs.scan_sources export --out apps/web/api-data
python -m services.jobs.watch_changes --test-alerts services/jobs/watch_changes/tests/watchers_sample.json --outbox out/alerts  # changes.json, feed.xml, test .eml
python -m services.jobs.check_ctuil --report out/ctuil-watch.json   # new CTUIL declarations (needs ctuil.in; runs daily in Actions)
cd apps/web && npm ci && npm run build && npm test && npm run dev
API_DATA_DIR=api-data node scripts/api-server.mjs 8787   # /v1/plants, /v1/sources, /mcp locally
```

## Build rules
- One pull request per milestone or coherent feature, opened as a draft, reviewed (code review + security review) before merge. Commit locally and push once the batch is ready; avoid fix-up pushes, since every push uses one of the Vercel account's 100 deployments a day, shared by all products (Vivek, 11 Dec 2026).
- Every parser and calculation has tests with real sample files; one smoke test per screen; a bug fix starts with a failing test.
- Secrets only in environment settings (GitHub secrets, Vercel, Supabase), never in the repo.
- Every PR gets a preview link; production changes only by merging to main.
- Maps of India use the India point-of-view boundary (`apps/web/src/data/README.md`); never a default world outline.
- Data: raw, cleaned and served data kept apart; raw files stored untouched with fetch date and URL; validate counts, required fields and ranges on ingest and stop on failure; every record shows its source and as-of date; stale data must look stale; PDF extraction is checked against the PDF's own totals.
- A milestone is done when tests pass and the deployed preview shows it, with a link or screenshot.
- One thread per milestone, started from `docs/spec.md` and the dossier.
- Decisions a later session would have to ask again go in `docs/decisions/`, one dated file per decision (`YYYY-MM-DD-topic.md`). Dropping a rule needs its reason written there.

## Other product repos
Vivek wants one repo per product (10 Dec 2026) and, since the same day, a separate database per product with no shared code between repos. This repo owns the plants, grid and weather base. Other products (forecasting, `plant-ledger`) keep their own database, store our `plant_id` as a foreign key, and pull plant data from this repo's API or MCP server (`/v1/plants`, `/v1/sources`, `/mcp`; `apps/web/server`) under the `plants/v1` and `sources/v1` contracts (`docs/contracts/`). Never copy code between repos and never point another product at this database. A contract change is versioned (`plants/v2`), never edited in place.
