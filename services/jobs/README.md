# jobs

## Purpose

Live jobs that turn sources into served data, one folder per job. Each is re-runnable, prints what it read, and runs as `python -m services.jobs.<job>`.

| Folder | Job |
|---|---|
| `build_globe/` | plants and weather files for the globe, plants/v1 records for the API |
| `build_grid/` | India grid layer from OSM |
| `build_readiness/` | CTUIL readiness cards |
| `site_cells/` | site-screening cells for one state from DEM, land cover and OSM (Actions, on demand) |
| `build_site/` | served site-screening grid (site_<state>.json + .bin), nearest CTUIL per cell, check against real plants |
| `watch_changes/` | what changed in the latest declaration: changes.json, feed.xml, test alert emails |
| `check_ctuil/` | daily look for new CTUIL declarations (Actions) |
| `scan_sources/` | source register checks and sources/v1 export |
| `check_accuracy/` | daily estimate vs measured generation |
| `india_boundary/` | shared point-in-India test used by the jobs above |

One-off experiments live in `services/research/`, not here.

## Inputs

See each job's README.

## Outputs

See each job's README.

## How to run and test

`python -m pytest services/jobs`.

## Depends on

Data sources, layers and features below this tier.

## How it fails

Any validation failure stops the job before writing (exit code 1 in Actions, which alerts by email).

## Data freshness

Driven by the Vercel build and the workflows in `.github/workflows/`.

## Owner and status

Vivek decides. Status: live.
