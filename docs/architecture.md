# Architecture

In this branch (milestone 0):

```
data/sources/gppd -> layers/plants -> services/jobs/build_globe -> apps/web/public/data -> apps/web (globe)
                                      features/live_output (Python reference) == apps/web/src/clearsky.js (browser, parity-tested)
```

Coming in milestone branches:

```
milestone-1-ctuil:   data/sources/ctuil -> layers/substations_india -> features/grid_readiness -> cards on the globe
milestone-2-weather: data/sources/ecmwf_open -> layers/weather -> features/live_output (nwp) ; data/sources/osm_power -> layers/grid
```

Tier order (checked by `scripts/check_imports.py`): shared <- data/sources <- layers <- features <- services. Apps read served files only.
Raw data: `data/raw/<source>/` (gitignored). Served data: `apps/web/public/data/` now, Supabase + CDN tiles later. The plants column names are the contract with the other product repos.
