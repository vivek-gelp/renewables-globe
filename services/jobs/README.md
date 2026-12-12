# jobs

## Purpose

Scheduled jobs that turn sources into served data. Every job can be re-run safely and prints what it read.

## Inputs

Raw files under `data/raw/`.

## Outputs

`apps/web/public/data/plants.geojson` and `meta.json` (build_globe); `readiness.json` (build_readiness); `sources.json`, `coverage.json` and `local.json` (scan_sources export); weekly scan reports `scan_out/{status,pings,candidates,leads,new_leads,reports_seen,new_reports}.csv`, the local harvest `scan_out/local_{datasets,publishers,requests}.csv` and `local_*_below_national.csv` (the part to review into data/registry), samples in `scan_out/raw/`, and `summary.md` (scan_sources all). No estimate is frozen in them; the browser computes the current hour.

## How to run and test

`python -m services.jobs.build_globe` (fetches the pinned GPPD file if missing); `python -m services.jobs.build_readiness --pdfs data/raw/ctuil` (CTUIL Annex-C PDFs to `readiness.json`); `python -m services.jobs.ctuil_spike` (network: archives PDFs and the coordinates page); `python -m services.jobs.scan_sources export|check|discover|pings|reports|local|coverage|all|leads`; `python -m pytest services/jobs`.

## Depends on

All layers and features above.

## How it fails

Any validation failure stops the job before writing (exit code 1 in Actions, which alerts by email).

`build_globe` drops plants in `HIDDEN_COUNTRIES` (Russia) and plants inside India's point-of-view outline (`apps/web/src/data/countries_ne_ind.json`) that the source codes to another country; `meta.json` lists both. If a plant looks missing near India's borders, check `hidden_inside_india` first.

## Data freshness

Driven by the workflows in `.github/workflows/` (source-scan.yml: Mondays 08:00 IST).

## Owner and status

Vivek decides. Status: live.
