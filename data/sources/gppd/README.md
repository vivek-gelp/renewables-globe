# gppd

## Purpose

WRI Global Power Plant Database adapter. Bootstrap plants source so the globe works before GEM is licensed; later a fallback and cross-check.

## Inputs

`global_power_plant_database.csv` from the WRI GitHub repo at a pinned commit, checked against a pinned sha256 (`COMMIT`, `SHA256` in `adapter.py`), saved untouched to `data/raw/gppd/`.

## Outputs

DataFrame in the `layers/plants` shape (renewables only by default). `SOURCE` dict for attribution.

## How to run and test

`python -m pytest data/sources/gppd layers/plants` (uses `samples/gppd_sample.csv`, 40 real rows).

## Depends on

pandas, `shared/py/ids`.

## How it fails

A changed upstream file fails the sha256 check in `fetch` and nothing is used. Column rename gives a KeyError naming the column. Missing coordinates are dropped (counted in the job log).

## Data freshness

Frozen: v1.3, June 2021. CC BY 4.0, commercial use allowed with attribution. Show the record age on every plant.

## Owner and status

Vivek decides. Status: live (bootstrap).
