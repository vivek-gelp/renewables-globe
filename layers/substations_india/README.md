# substations_india

## Purpose

Places CTUIL substations on the map by matching names to CTUIL's own coordinates list, OSM substations, or a manual table.

## Inputs

CTUIL substation names (from `data/sources/ctuil`), CTUIL tentative coordinates, OSM substations (`layers/grid`), `manual_matches.csv`.

## Outputs

One row per CTUIL substation with coordinates, linked OSM substation, method and confidence; `match_rate` for the gate-5 check (target 90 percent).

## How to run and test

`python -m pytest layers/substations_india`.

## Depends on

`shared/py/ids.name_key`.

## How it fails

Unmatched names come back with empty coordinates and are listed in `grid_meta.json` (`ctuil_match.unmatched`); they are never guessed. Spellings that `name_key` cannot join (OSM writes Bhadla as "Badla") go in `osm_aliases.csv` with the OSM id and who checked it; `apply_aliases` uses them only for names still unmatched. Most names still unmatched in December 2026 are planned pooling stations not yet built or not yet in OSM (Bhadla-III to V, Barmer-I to IV, Bikaner-IV to VI).

## Data freshness

Follows CTUIL declarations.

## Owner and status

Vivek decides. Status: experimental (milestone 1).
