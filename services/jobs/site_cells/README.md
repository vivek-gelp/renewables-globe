# site_cells

## Purpose

Builds the static site-screening cells for one state (`--state tn` or `ap`; boxes in `STATES`, same as layers/site_cells): about 1 km cells (1/120 degree) with slope, a low-lying-ground proxy, land cover shares and distances to the grid. Started as the v1.1 feasibility spike (13 Dec 2026) and kept as the job that refreshes `layers/site_cells/cleaned/`.

## Inputs

geoBoundaries IND ADM1 (state outline, used to clip), Copernicus DEM GLO-30 tiles and ESA WorldCover 2021 v200 tiles (both AWS open data, read in place with GDAL `/vsicurl/`), our `grid_substations.geojson` and `readiness.json` built from the repo.

## Outputs

`cells.csv.gz` (one row per cell), `report.json` (counts, percentiles, missing tiles, timing), `sources.json` (URLs, licences and every DEM and WorldCover tile read, with read time), committed by the spikes workflow to `spike-results/<branch>-site`. A person copies them into `layers/site_cells/cleaned/` as `cells_<state>.csv.gz`, `cells_<state>_report.json` (with `generated_by` naming the Actions run) and `cells_<state>_sources.json`, in a reviewed PR.

## How to run and test

Push a `spike/site-<state>-<n>` branch, e.g. `spike/site-ap-1` (spikes workflow, job `site_cells`; about 3 minutes for Tamil Nadu, 7 for Andhra Pradesh). Locally it needs network access to the hosts above, which Claude's cloud sessions do not have. The output is checked by `layers/site_cells` (`python -m pytest layers/site_cells`) when it is copied in.

## Depends on

numpy, scipy, rasterio, shapely (installed in the workflow job); files from services/jobs/build_readiness and build_grid.

## How it fails

geoBoundaries unreachable stops the run. A missing DEM or WorldCover tile (sea) leaves those cells empty and is counted in the report; `layers/site_cells` refuses the file if more than 1% of cells lack a DEM value. Relative elevation (height above the lowest point within about 5 km) is a proxy for waterlogging, not a flood map. The CTUIL distance written here is ignored by the served build: `services/jobs/build_site` recomputes it from the current grid and readiness files.

## Data freshness

Static rasters (DEM 2011-2015, WorldCover 2021); re-run only when a source changes or a state is added. Substations as of the run.

## Owner and status

Vivek decides. Status: experimental (v1.1, Tamil Nadu), 13 Dec 2026.
