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

Unmatched names come back with empty coordinates and are listed in the job log; they are never guessed.

## Data freshness

Follows CTUIL declarations.

## Owner and status

Vivek decides. Status: experimental (milestone 1).
