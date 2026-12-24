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
world-grid:          Overpass (about 50 boxes) -> services/research/grid_world_spike (Actions, by hand) -> packed extract on spike-results/*
                     -> services/jobs/build_grid_world (tippecanoe, by hand) -> layers/grid/world_tiles (committed) -> --publish on every deploy -> browser reads byte ranges
milestone-5-watch:   ctuil.in -> services/jobs/check_ctuil (daily, Actions) -> ctuil-watch/<date> branch + issue -> reviewed PR
                     readiness.json -> features/watch -> services/jobs/watch_changes -> changes.json, feed.xml -> watch list in the browser
v1.1-site-tn:        Copernicus DEM + ESA WorldCover + OSM -> services/jobs/site_cells (Actions, on demand) -> layers/site_cells (cleaned, committed)
                     -> services/jobs/build_site (+ grid_substations.geojson, readiness.json: nearest CTUIL and margin, every deploy)
                     -> site_tn.json + site_tn.bin -> browser scores every cell with the user's weights (src/site.js = features/site_score)
```

Tier order (checked by `scripts/check_imports.py`): shared <- data/sources <- layers <- features <- services. Apps read served files only.

Source register (tier 1, `data/registry`): per-country websites for grid and plant data, plus leads from curated lists.

```
data/registry/{sources,leads}.csv -> services/jobs/scan_sources export -> apps/web/public/data/sources.json (sources/v1)
                                  -> services/jobs/scan_sources all (weekly, .github/workflows/source-scan.yml) -> branch source-scan-results/latest
```

Raw data: `data/raw/<source>/` (gitignored). Served data: `apps/web/public/data/` now, Supabase + CDN tiles later. The plants column names are the contract with the other product repos.
