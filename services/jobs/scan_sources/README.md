# scan_sources

## Purpose

Keeps the source register honest: checks every registered URL, proposes new sources, imports curated lead lists and exports the served sources/v1 file.

## Inputs

`data/registry/sources.csv` and `leads.csv`; the web (CKAN portals, GitHub, Zenodo searches) for `check`, `discover` and `all`.

## Outputs

`sources.json` (sources/v1, `export`); weekly `scan_out/{status,candidates,leads,new_leads}.csv` and `summary.md`.

## How to run and test

`python -m services.jobs.scan_sources export|check|discover|all|leads [--out DIR]`; `python -m pytest services/jobs/scan_sources` (network mocked).

## Depends on

data/registry.

## How it fails

`export` stops if the register fails validation (`data/registry` problems are printed). Network errors in `check` are recorded per URL, not fatal.

## Data freshness

Weekly, Mondays 08:00 IST (`.github/workflows/source-scan.yml`); export on every deploy.

## Owner and status

Vivek decides. Status: live.
