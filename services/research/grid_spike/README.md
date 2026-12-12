# grid_spike

## Purpose

Fetches the India grid from Overpass and checks counts, for refreshing the OSM extract.

## Inputs

Overpass API (overpass-api.de, kumi mirror).

## Outputs

Raw gzip + meta in `data/raw/osm`, a report in `spike_grid`, on branch `spike-results/<name>-grid`.

## How to run and test

Push a `spike/grid-<name>` branch (job `grid`).

## Depends on

data/sources/osm_power.

## How it fails

Overpass 502 or timeout: the query must stay voltage-filtered (see data/sources/osm_power README).

## Data freshness

As of the run.

## Owner and status

Vivek decides. Status: experimental.
