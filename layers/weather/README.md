# weather

## Purpose

Turns raw ECMWF IFS open-data GRIB into one `IfsRun`: regular grids of interval-mean irradiance, 2 m temperature and 100 m wind for every forecast step.

## Inputs

GRIB files from `data/sources/ecmwf_open` (ssrd, 2t, 100u, 100v; 3-hourly steps from 0 h).

## Outputs

`IfsRun` (run time, steps, lats ascending, lons in [-180, 180), arrays per step). `save_npz` / `load_npz` / `subset` for small test samples.

## How to run and test

`python -m pytest layers/weather` (maths plus a real Rajasthan cut of the 10 Dec 2026 06 UTC run in `samples/`). Decoding GRIB needs `pip install -e ".[weather]" eccodes`.

## Depends on

numpy; xarray, cfgrib and eccodes for GRIB only.

## How it fails

`ValueError` if parameters have different steps or steps do not start at 0. cfgrib errors usually mean eccodes is missing or a parameter was not in the file; check the fetch manifest.

## Data freshness

Follows ECMWF runs (4 a day, about 7 to 9 hours after run time).

## Owner and status

Vivek decides. Status: used by milestone 2 (`features/live_output` weather factors).
