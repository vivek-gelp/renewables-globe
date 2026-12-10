# live_output

## Purpose

Estimated output now for every solar and wind plant: the free globe's wedge. Vectorised for ~100k plants per call.

## Inputs

Plants (`layers/plants`) and an `IfsRun` from `layers/weather` (ECMWF IFS open data, 3-hourly steps).

## Outputs

- `weather_factors`: one byte per served solar/wind plant per forecast step (solar: clearness kt of the 3-hour interval ending at the step; wind: 100 m wind speed at the step). Written to `weather.bin` by `services/jobs/build_globe`.
- `estimate_from_factors`: the Python reference for the browser (`apps/web/src/weather.js`): clear-sky MW for the current hour times kt; wind speed interpolated linearly between steps, through the power curve. No estimate when the run is older than 30 h.
- `estimate` (clear-sky or a single weather grid) and `country_totals`.

## How to run and test

`python -m pytest features/live_output` (synthetic grids plus a real Rajasthan cut of the 10 Dec 2026 06 UTC IFS run). The browser ports are checked against this code: `scripts/make_clearsky_fixture.py` + `apps/web/tests/clearsky.test.js`, and `scripts/make_weather_fixture.py` + `apps/web/tests/weather.test.js`, regenerated and diffed in CI.

## Depends on

numpy, pandas. Plant-level modelling for the plant product lives in that product's own repo (no shared code; decision of 10 Dec 2026).

## How it fails

No weather, a stale run (over 30 h) or an hour outside the forecast window: the app falls back to clear-sky (solar only), labelled as an upper bound, and says why. Clearness is only computed where the clear-sky interval mean is at least 20 W/m2; at dawn and dusk the ratio is noisy, so those hours use kt = 1 (the clear-sky upper bound, a small share of daily energy) and the app's method note says so. Naive datetimes raise.

## Data freshness

Clear-sky: recomputed in the browser every hour. Weather factors: with each ECMWF run, when the site rebuilds (`live` workflow triggers the rebuild after each run).

## Owner and status

Vivek decides. Status: live (clear-sky), weather method in milestone 2. Switch: `ENABLED` in `__init__.py` (the build skips weather when False).
