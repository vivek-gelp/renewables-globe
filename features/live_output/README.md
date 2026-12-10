# live_output

## Purpose

Estimated output now for every solar and wind plant: the free globe's wedge. Vectorised for ~100k plants per call.

## Inputs

Plants (`layers/plants`) and, from milestone 2, a `WeatherGrid` from the weather feed.

## Outputs

One row per plant per hour: est_mw, est_cf, method, weather run. Country totals for the daily accuracy check.

## How to run and test

`python -m pytest features/live_output`. The browser port (`apps/web/src/clearsky.js`) is checked against this code by `scripts/make_clearsky_fixture.py` + `apps/web/tests/clearsky.test.js` in CI.

## Depends on

numpy, pandas. Detailed per-plant modelling lives in the plant product's `shared/pv-model` (repo plant-ledger), which we may depend on by tagged git URL.

## How it fails

Without weather it falls back to `clearsky-v1` (labelled as an upper bound). Naive datetimes raise.

## Data freshness

Clear-sky: recomputed in the browser every hour. Weather method (milestone 2): with each ECMWF run.

## Owner and status

Vivek decides. Status: live (clear-sky), weather method experimental. Switch: `ENABLED` in `__init__.py`.
