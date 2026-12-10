# gem

## Purpose

Global Energy Monitor Global Integrated Power Tracker adapter. Main plants source: 180k+ units with status and phases.

## Inputs

GIPT XLSX dropped by hand in `data/raw/gem/` (download is behind a form).

## Outputs

DataFrame in the `layers/plants` shape; country names still to be mapped to ISO3 in the job.

## How to run and test

`python -m pytest data/sources/gem` once a real sample sheet is added to `samples/` (to do after licence check).

## Depends on

pandas, openpyxl, `shared/py/ids`.

## How it fails

A new release with renamed columns raises `no plants sheet recognised`; add the new header to `COLUMN_CANDIDATES`.

## Data freshness

About two releases a year (Sept 2026 latest). Licence: CC BY 4.0 per download wording, NOT yet confirmed on GEM's own page; commercial exemption form exists. Not used in production until confirmed.

## Owner and status

Vivek decides. Status: experimental, blocked on licence check.
