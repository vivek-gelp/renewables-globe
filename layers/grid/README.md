# grid

## Purpose

Turns OSM lines and substations into what the globe draws: compact GeoJSON for India (`model.py`) and features for the world's vector tiles (`world.py`), with India and hidden countries cut out of the world part.

## Inputs

Line and substation tables from `data/sources/osm_power`; an `inside(lat, lon)` function for the outline to keep.

## Outputs

`lines_geojson`, `substations_geojson`, `drop_foreign` (FeatureCollections with source and as-of on every feature), `keep_inside`, `simplify` (Douglas-Peucker, about 100 m). World: `cut_inside` (cuts the part of a line inside an outline, checked every ~1 km, not only at its vertices), `length_by_country` (route km by voltage class), `line_features` and `substation_features` (one GeoJSON feature per line, with the zoom it first shows at: 330 kV and above from the whole-globe view, the rest from zoom 4).

## How to run and test

`python -m pytest layers/grid`.

## Depends on

numpy, pandas.

## How it fails

A line crossing the border is kept whole if any vertex is inside India. `drop_foreign` then hides Pakistan's and China's grid that falls inside India's outline (a line with any vertex in Pakistan or China proper, plus the reviewed OSM ids in `exclusions.csv`); a new OSM line wholly inside PoK or Aksai Chin is caught only once added to that file, so check `hidden` in `grid_meta.json` after each refresh. World lines are cut, not dropped, at India's outline and at a hidden country's outline; the outline is coarse (up to ~15 km), so a cut line can stop short of the border. Simplification can move a drawn line by up to about 100 m; substation points are not simplified.

## Data freshness

Follows `data/sources/osm_power`.

## Owner and status

Vivek decides. Status: India added in milestone 3; world added 24 Dec 2026.
