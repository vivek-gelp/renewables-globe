# jobs

## Purpose

Scheduled jobs that turn sources into served data. Every job can be re-run safely and prints what it read.

## Inputs

Raw files under `data/raw/`.

## Outputs

`apps/web/public/data/plants.geojson`, `meta.json` and `readiness.json`. No estimate is frozen in them; the browser computes the current hour.

## How to run and test

`python -m services.jobs.build_globe` (fetches the pinned GPPD file if missing); `python -m services.jobs.build_readiness --pdfs data/raw/ctuil` (CTUIL Annex-C PDFs to `readiness.json`); `python -m services.jobs.ctuil_spike` (network: archives PDFs and the coordinates page); `python -m pytest services/jobs`.

## Depends on

All layers and features above.

## How it fails

Any validation failure stops the job before writing (exit code 1 in Actions, which alerts by email).

## Data freshness

Driven by the workflows in `.github/workflows/`.

## Owner and status

Vivek decides. Status: live.
