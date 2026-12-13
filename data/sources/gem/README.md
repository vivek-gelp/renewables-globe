# gem

## Purpose

Global Energy Monitor's Global Integrated Power Tracker (GIPT): the globe's main plants source. One row per operating renewable plant location (solar, wind, hydro, pumped storage, biomass, geothermal).

## Inputs

The release XLSX ("Global Integrated Power September 2026 V2.xlsx", sha256 in `adapter.py`). It sits behind a form on globalenergymonitor.org, so it is downloaded by hand and kept untouched in the project's files, not in git.

## Outputs

`cleaned/gipt_2026-09_renewables_operating.csv.gz` (committed, about 1.8 MB, 83k plants) and `cleaned/gipt_2026-09_manifest.json` (raw hash, counts, rows dropped). `load()` returns the plants columns of `data/schema/001_base.sql`. `load_locations()` returns name, state_code, technology, lon, lat, capacity_ac_mw and location_accuracy, for checks that must use exact positions only (site screening).

## How to run and test

Extract after a new release: `python -m data.sources.gem.adapter "<path to xlsx>"` (refuses a file whose hash is not the pinned release). Tests: `python -m pytest data/sources/gem` (a real 138-unit cut of the release in `samples/`, plus the committed extract).

## Depends on

pandas, openpyxl; `shared/py` for plant ids and Indian state codes.

## How it fails

A renamed column raises with the full column list. Fewer than 40,000 solar, 10,000 wind or 3,000 hydro plants stops before writing. A country name missing from the release's own country table is listed in the manifest's `unmapped_countries` and those rows are dropped.

## Data freshness

GEM releases each tracker once or twice a year (solar and wind: February 2026 in this file; the integrated file is dated September 2026). Record date shown per plant is the release date.

Licence: CC BY 4.0 (the release's About sheet). Rows sourced from TransitionZero's Solar Asset Mapper (a TZ ID in "Other IDs (unit/phase)") are CC BY-NC 4.0 and are dropped in `extract`: 18,730 operating units in this release. MWp-rated solar units are converted to AC at 1.25 and keep their DC figure. Units rated "unknown" (21,830 solar units) are taken as AC, which overstates AC capacity where they are really DC.

## Owner and status

Vivek decides. Status: main plants source from PR 5; WRI GPPD stays as a fallback (`--plants gppd`).
