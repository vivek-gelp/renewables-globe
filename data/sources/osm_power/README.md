# osm_power

## Purpose

OpenStreetMap power lines and substations, pulled per country from Overpass.

## Inputs

Overpass API (`overpass-api.de`), query in `adapter.py`. Raw JSON saved untouched to `data/raw/osm/<ISO2>/`.

## Outputs

Lists of line and substation dicts (>= 66 kV) for `layers/grid`.

## How to run and test

`python -m pytest data/sources/osm_power`.

## Depends on

Overpass API (network), `shared/py/ids`.

## How it fails

Overpass timeouts or HTTP 429 on big countries: retry later or move to Geofabrik extracts (trigger in docs/scale.md). Voltage tags in odd formats are skipped by `parse_kv`.

## Data freshness

OSM updates continuously; we refresh weekly. ODbL 1.0: attribute 'OpenStreetMap contributors'; a redistributed derived database must stay open.

## Owner and status

Vivek decides. Status: code ready, first India pull runs in GitHub Actions.
