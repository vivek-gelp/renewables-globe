# build_site

## Purpose

Turns the site cells into the files the browser scores and paints, links each cell to its nearest CTUIL substation using the current grid and readiness files, and checks the default score against real solar plants.

## Inputs

`layers/site_cells` (cells), `apps/web/public/data/grid_substations.geojson` (from build_grid) and `readiness.json` (from build_readiness), GEM plant locations (`gem.load_locations`) for the validation.

## Outputs

`site_states.json` (states with files, for the picker), and per state `site_<state>.json` (columns with dtype, scale and byte offset, grid size, CTUIL list with solar margins, default weights, sources, validation, summary) and `site_<state>.bin` (one quantized column after another, little-endian, about 3 MB for Tamil Nadu) in `apps/web/public/data`.

## How to run and test

`python -m services.jobs.build_site --out apps/web/public/data` (every state with cells; `--state ap` for one) (after build_grid and build_readiness; vercel-build.sh and CI run it). `python -m pytest services/jobs/build_site`.

## Depends on

layers/site_cells, features/site_score, data/sources/gem, numpy, pandas.

## How it fails

No CTUIL-linked substation in the latest declaration stops the build. More than 255 CTUIL substations stops it (the ctuil column is one byte). Values beyond a column's range are clamped (largest real values fit, tested). A CTUIL margin that is missing stays unknown and scores as too small, never as enough. Validation uses only plants with exact locations (the count left out is written and shown); few plants make the percentile noisy. `median_percentile_sensitivity` repeats it with the grid, and grid plus CTUIL, weights at zero, to show which factors carry it.

## Data freshness

Cells static (see layers/site_cells); CTUIL links and margins rebuilt on every deploy, so they follow the latest declaration.

## Owner and status

Vivek decides. Status: experimental (v1.1).
