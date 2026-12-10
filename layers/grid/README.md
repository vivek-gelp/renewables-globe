# grid

## Purpose

Transmission lines and substations (OSM first) as validated tables and served GeoJSON per country.

## Inputs

Raw Overpass JSON from `data/sources/osm_power`.

## Outputs

`grid_lines_<ISO3>.geojson`, `substations_<ISO3>.geojson` for the app; rows for the `lines` and `substations` tables.

## How to run and test

`python -m pytest data/sources/osm_power` (parser); layer test added with the first India pull.

## Depends on

`data/sources/osm_power`.

## How it fails

Fewer lines than the country floor (`MIN_LINES`) raises and publishes nothing, usually a truncated Overpass answer.

## Data freshness

Weekly. ODbL.

## Owner and status

Vivek decides. Status: experimental.
