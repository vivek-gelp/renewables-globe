# Architecture

```
data/sources/{gppd,gem}      -> layers/plants ----------\
data/sources/osm_power       -> layers/grid ------------+-> features/live_output   -> services/jobs/build_globe -> apps/web (globe)
data/sources/ecmwf_open      -> layers/weather ---------/
data/sources/ctuil           -> layers/substations_india -> features/grid_readiness -> (milestone 4) Supabase + API -> apps/web cards
                                                         -> features/site_selection (1.1)
```

Raw data: `data/raw/<source>/...` (gitignored, kept in Actions artifacts / Supabase storage). Served data: `apps/web/public/data/` now, Supabase + CDN tiles later. The plants table column names are the contract with the other product repos.
