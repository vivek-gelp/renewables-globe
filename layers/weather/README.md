# weather

## Purpose

Turns raw ECMWF (later GFS) GRIB into hourly regular grids of irradiance, temperature and 100 m wind.

## Inputs

GRIB files from `data/sources/ecmwf_open`.

## Outputs

`WeatherGrid` objects (see `features/live_output`).

## How to run and test

`python -m pytest layers/weather` (pure maths); decoding needs `xarray cfgrib eccodes`, installed only in the workflow.

## Depends on

xarray, cfgrib, eccodes.

## How it fails

cfgrib errors usually mean eccodes is missing or a parameter was not in the file; check the manifest params.

## Data freshness

Follows ECMWF runs (4 a day).

## Owner and status

Vivek decides. Status: experimental.
