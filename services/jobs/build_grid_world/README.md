# build_grid_world

## Purpose

World power lines, cables and substations at 220 kV and above, outside India, as one vector tile file the globe reads by area.

## Inputs

A packed world extract from `services/research/grid_world_spike` (branch `spike-results/grid-world-<n>`), and `data/sources/osm_power/cleaned` for the India features to leave out.

## Outputs

In `layers/grid/world_tiles` (committed): `grid_world_<date>_<hash>.pmtiles` (layers `lines`: `voltage_kv`, `cable`; `substations`: name, operator, voltages, OSM id; zoom 0 to 8) and `grid_world_meta.json` (date, counts, route km and substations per country, what was cut, sha256 of the tiles).

## How to run and test

`python -m services.jobs.build_grid_world --osm <folder with the extract>` builds the committed tiles (delete the old file in the same commit); `--publish --out apps/web/public/data` checks their sha256 and copies them, on every deploy. Building needs tippecanoe on the PATH (`pip install tippecanoe`). `python -m pytest services/jobs/build_grid_world` (the tile test is skipped without tippecanoe).

## Depends on

layers/grid, data/sources/osm_power, services/jobs/india_boundary, services/jobs/build_globe (hidden countries), tippecanoe.

## How it fails

Stops if a box is missing from the extract, if counts fall below the floors, or if any point is still inside India's outline or a hidden country (`check_borders`). India inside its outline is drawn from `build_grid`, never from here: features the India layer hides (PoK, Aksai Chin) are left out by OSM id, and everything else is cut at India's outline. The outline is coarse (up to ~15 km), so about 60 coastal Indian stations (Kudankulam, Trombay, Hazira, New Navsari) fall outside it: the India layer has never shown them, they come from here, and their popup has no CTUIL link. Russia is cut at its outline and within ~15 km of its coast; a Russian feature within ~15 km of a land border can fall inside the neighbour's outline and still show. A cut line can stop short of the border. Counts per country give a coastal point to the nearest country within ~15 km. No line is dropped to make a tile smaller.

## Data freshness

OSM changes daily; the tiles carry the OSM date of the extract. Refreshed by hand: run the spike, then this job, then update the pinned file.

## Owner and status

Vivek decides. Status: live once merged.
