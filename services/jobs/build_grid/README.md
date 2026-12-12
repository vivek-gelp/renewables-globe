# build_grid

## Purpose

India grid layer: OSM lines and substations at 220 kV and above, clipped to India's point-of-view outline, with CTUIL substations linked by name.

## Inputs

`data/sources/osm_power/cleaned` (committed extract) and `readiness.json` from build_readiness for the CTUIL names.

## Outputs

`grid_lines.geojson`, `grid_substations.geojson` (with `ctuil_name`, `match_method`), `grid_meta.json` (hidden features, match rate).

## How to run and test

`python -m services.jobs.build_grid --osm data/sources/osm_power/cleaned --readiness apps/web/public/data/readiness.json --out apps/web/public/data`; `python -m pytest services/jobs/build_grid`.

## Depends on

layers/grid, layers/substations_india, services/jobs/india_boundary.

## How it fails

Stops if line or substation counts fall below the floors in `data/sources/osm_power`. Pakistan or China grid inside India's outline is hidden (`grid_meta.hidden`); review `layers/grid/exclusions.csv` when a new extract adds stations in PoK or Aksai Chin. A CTUIL name matched to an OSM station below `MIN_LINK_KV` is not linked.

## Data freshness

OSM extract of 10 Dec 2026 (ODbL); refreshed by the `grid` spike job when needed.

## Owner and status

Vivek decides. Status: live.
