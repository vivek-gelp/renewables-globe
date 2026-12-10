# ecmwf_open

## Purpose

ECMWF IFS real-time open data fetcher: solar radiation, temperature and 100 m wind for the live-output estimate. 

## Inputs

ECMWF open data portal via the `ecmwf-opendata` client: latest IFS 0.25 deg run, steps 0 to 48 h every 3 h, params ssrd, 2t, 100u, 100v (about 70 MB).

## Outputs

Raw GRIB2 plus `manifest.json` (run time, params, steps, fetch time) under `data/raw/ecmwf/<YYYYMMDDHH>/`.

## How to run and test

Called by `python -m services.jobs.build_globe --weather auto` (the Vercel build) and by the `live` workflow's accuracy check. Needs `pip install -e ".[weather]" eccodes`. No unit tests here (network only); decoding is tested in `layers/weather` on a real sample.

## Depends on

`ecmwf-opendata` (Apache 2.0), network access to data.ecmwf.int.

## How it fails

Run not yet published (fetch too early) raises from the client; the job keeps the previous estimate and marks it stale.

## Data freshness

4 runs a day, about 7 to 9 h delay. CC BY 4.0 since 1 Oct 2025; attribution and no-liability notice shown in the app.

## Owner and status

Vivek decides. Status: working; first run fetched and decoded in GitHub Actions on 10 Dec 2026 (spike-results/weather-1-weather).
