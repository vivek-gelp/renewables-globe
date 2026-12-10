# jobs

## Purpose

Scheduled jobs that turn sources into served data. Every job can be re-run safely and prints what it read.

## Inputs

Raw files under `data/raw/`.

## Outputs

`apps/web/public/data/*` now; Supabase tables once connected.

## How to run and test

`python -m services.jobs.build_globe --gppd data/raw/gppd/gppd.csv`

## Depends on

All layers and features above.

## How it fails

Any validation failure stops the job before writing (exit code 1 in Actions, which alerts by email).

## Data freshness

Driven by the workflows in `.github/workflows/`.

## Owner and status

Vivek decides. Status: live.
