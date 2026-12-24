# Scale plan

Designed for 100x the first load, built for the first load. Upgrade only when the trigger is measured.

| What grows | Day-one choice | Upgrade when |
|---|---|---|
| Map data | Postgres + PostGIS as the store (`data/schema`). v1 serves one compact GeoJSON from the CDN (GEM, PR 5: 82.8k plants, 22.7 MB, gzip ~1.5 MB) | A layer passes 100k features (GEM will) or the globe takes over 2 s to load: build PMTiles with tippecanoe in the refresh job and serve from the CDN |
| Users | Static site + CDN; the API (later) holds no state; public data cached | p95 response over 500 ms |
| Countries and sources | Every record carries `country_code` and `source_id`; each source is an adapter folder with the same output shape | A new country or source is a new folder under `data/sources/`; nothing else changes |
| Features | Each feature behind its `__init__.py` and an `ENABLED` switch | A feature needs its own scaling, then it becomes its own service |
| Paying customers | Private rows (`watches`) carry `user_id`, access by Supabase row-level security; public and customer data in separate tables | First customer asking for SSO or own hosting |
| Jobs | Re-runnable; raw files kept by date and hash; manifests record what was fetched | A job runs over 10 min: move to a queue with workers |
| Live estimates | Batch job writes `live_output`; app only reads | Users need fresher than hourly |
| Weather | One ECMWF fetch per run, 4 params, 25 steps (~100 MB) | Need more variables or 15-min data: add GFS/regional models as adapters |
| OSM grid | India: one Overpass query, GeoJSON. World (24 Dec 2026): about 50 Overpass boxes, one 13 MB PMTiles file in git (284k lines, 29k substations) | A refresh more than a few times a year: move the tiles out of git. Below 220 kV, or Overpass refusing: Geofabrik extracts + osmium |
| Cost | Free tiers (GitHub Actions, Vercel hobby, Supabase free). Budget: USD 50/month with alerts once paid tiers start | Spend over budget two months running |
| Restricted countries | `HIDDEN_COUNTRIES` in services/jobs/build_globe drops plants from served files (RUS since Dec 2026 ban) | A country restricts publication, or a user flags one |
| Reliability | Actions emails on failure; last good data stays served; record age shown | First paying customer: error tracking (Sentry), uptime check, daily DB backups, stated uptime |
| People | README per folder, decisions folder, review on every PR | Second developer joins: named folder owners |
