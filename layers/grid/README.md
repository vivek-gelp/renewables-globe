# grid

## Purpose

Turns OSM lines and substations into the compact GeoJSON the globe draws: simplified lines, substation points, clipped to India.

## Inputs

Line and substation tables from `data/sources/osm_power`; an `inside(lat, lon)` function for the outline to keep.

## Outputs

`lines_geojson`, `substations_geojson`, `drop_foreign` (FeatureCollections with source and as-of on every feature), `keep_inside`, `simplify` (Douglas-Peucker, about 100 m).

## How to run and test

`python -m pytest layers/grid`.

## Depends on

numpy, pandas.

## How it fails

A line crossing the border is kept whole if any vertex is inside India. `drop_foreign` then hides Pakistan's and China's grid that falls inside India's outline (a line with any vertex in Pakistan or China proper, plus the reviewed OSM ids in `exclusions.csv`); a new OSM line wholly inside PoK or Aksai Chin is caught only once added to that file, so check `hidden` in `grid_meta.json` after each refresh. Simplification can move a drawn line by up to about 100 m; substation points are not simplified.

## Data freshness

Follows `data/sources/osm_power`.

## Owner and status

Vivek decides. Status: added in milestone 3.
