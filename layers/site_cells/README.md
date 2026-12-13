# site_cells

## Purpose

Cleaned site-screening cells per state (about 1 km, 1/120 degree), loaded and checked before anything scores them. Tamil Nadu and Andhra Pradesh (v1.1); Gujarat and Rajasthan next.

## Inputs

`cleaned/cells_<state>.csv.gz`, `cells_<state>_report.json` and `cells_<state>_sources.json`, made by `services/jobs/site_cells` in GitHub Actions (run named in the report's `generated_by`).

## Outputs

`load(state)`: a DataFrame with lon, lat, elev_m, slope_mean_deg, slope_p90_deg, rel_elev_5km_m, seven WorldCover shares (`LAND`), dist_sub220_km. `provenance(state)`: sources and report. `has_cells(state)`. Constants `STEP`, `STATES` (name, ISO code, bbox, minimum cell count).

## How to run and test

`python -m pytest layers/site_cells` (checks every committed state file).

## Depends on

pandas, numpy.

## How it fails

`load` stops with ValueError on: a missing column, fewer cells than the state's minimum (120,000 for Tamil Nadu, 170,000 for Andhra Pradesh), a cell outside the bbox, slope outside 0-90, a land share outside 0-1, land shares not summing to 0.98-1.01 (three-decimal rounding), a negative distance, or more than 1% of cells without a DEM value. Look first at the report file, then the Actions run it names.

## Data freshness

Copernicus DEM GLO-30 (2011-2015; free, credit line in the sources file), ESA WorldCover 2021 v200 (CC BY 4.0), OSM substations (ODbL) as of the run (13 Dec 2026).

## Owner and status

Vivek decides. Status: experimental (v1.1).
