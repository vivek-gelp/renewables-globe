# ecmwf_open

## Purpose

ECMWF IFS real-time open data fetcher: solar radiation, temperature and 100 m wind for the live-output estimate. The one weather feed for every product.

## Inputs

ECMWF open data portal via the `ecmwf-opendata` client.

## Outputs

Raw GRIB2 plus `manifest.json` (run time, params, steps, fetch time) under `data/raw/ecmwf/<YYYYMMDDHH>/`.

## How to run and test

Runs in the `live-output` workflow: `python -c 'from data.sources.ecmwf_open.adapter import fetch_latest; fetch_latest("data/raw/ecmwf")'`.

## Depends on

`ecmwf-opendata` (Apache 2.0), network access to data.ecmwf.int.

## How it fails

Run not yet published (fetch too early) raises from the client; the job keeps the previous estimate and marks it stale.

## Data freshness

4 runs a day, about 7 to 9 h delay. CC BY 4.0 since 1 Oct 2025; attribution and no-liability notice shown in the app.

## Owner and status

Vivek decides. Status: code ready, untested here (this cloud session cannot reach ECMWF).
