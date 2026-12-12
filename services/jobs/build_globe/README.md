# build_globe

## Purpose

Builds the globe's served plant files and the plants/v1 records the API serves. Entry: `python -m services.jobs.build_globe`.

## Inputs

Plants from `data/sources/gem` (committed GIPT extract, default) or `data/sources/gppd` (pinned, hash-checked, fetched if missing); weather from `data/sources/ecmwf_open` with `--weather auto`.

## Outputs

`apps/web/public/data/plants.geojson`, `meta.json`, `weather.bin` (when weather works); with `--api-out apps/web/api-data`, `plants_v1.json.gz` (every plants/v1 field, sorted by plant_id).

## How to run and test

`python -m services.jobs.build_globe [--plants gem|gppd] [--weather auto|off|FILE] [--api-out DIR]`; `python -m pytest services/jobs/build_globe`.

## Depends on

layers/plants, layers/weather, features/live_output, services/jobs/india_boundary.

## How it fails

Stops before writing if plant validation fails or fewer than `MIN_PLANTS` plants load. Drops Russia (`HIDDEN_COUNTRIES`) and plants inside India's outline coded to another country (`meta.hidden_inside_india`): if a plant looks missing near India's borders, look there first. A weather failure still builds, with `meta.weather_error`.

## Data freshness

Rebuilt on every Vercel deploy; plants as of the GEM release (Sept 2026), weather the latest ECMWF run at build time.

## Owner and status

Vivek decides. Status: live.
