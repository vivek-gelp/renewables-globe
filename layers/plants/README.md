# plants

## Purpose

One normalised plants table from any source, with validation that stops a bad update.

## Inputs

DataFrames from `data/sources/*` adapters.

## Outputs

Validated DataFrame (`PLANT_COLUMNS`) and compact GeoJSON for the globe.

## How to run and test

`python -m pytest layers/plants`.

## Depends on

pandas.

## How it fails

`PlantValidationError` names the problem (duplicate ids, bad coordinates, unknown technology, missing as_of). Nothing is published.

## Data freshness

Inherits from sources; every row carries `as_of`.

## Owner and status

Vivek decides. Status: live.
