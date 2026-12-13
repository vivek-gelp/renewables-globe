# site_tn_spike

## Purpose

Feasibility spike for version 1.1 (site selection, Tamil Nadu first): can open rasters give a 1 km screening grid with slope, a low-lying-ground proxy, land cover and distance to grid, in minutes, from GitHub Actions? Not served.

## Inputs

geoBoundaries IND ADM1 (state outline), Copernicus DEM GLO-30 tiles (AWS open data), ESA WorldCover 2021 v200 tiles (AWS), our `grid_substations.geojson` and `readiness.json` built from the repo.

## Outputs

`cells.csv.gz` (one row per ~1 km cell), `report.json` (counts, percentiles, timing), `sources.json` (URLs and licences), committed by the spikes workflow to `spike-results/<branch>-site`.

## How to run and test

Push a `spike/site-tn*` branch (spikes workflow, job `site_tn`). Locally it needs network access to the hosts above, which Claude's cloud sessions do not have.

## Depends on

numpy, scipy, rasterio, shapely (installed in the workflow job); files from services/jobs/build_readiness and build_grid.

## How it fails

A missing DEM or WorldCover tile (sea) leaves those cells empty and is counted in the report. geoBoundaries unreachable stops the run. Relative elevation is only a proxy for waterlogging; it must be checked against known sites before it scores anything.

## Data freshness

Static rasters (DEM 2011-2015, WorldCover 2021); substations and margins as of the repo's files.

## Owner and status

Vivek decides. Status: spike for v1.1, 13 Dec 2026.
