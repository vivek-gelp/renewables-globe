# renewables-globe

Free live globe of the world's renewable plants, and the paid India grid-readiness layer behind it. Live at https://globe.shiroienergy.com (the first address, https://renewables-globe.vercel.app, still works), with an API and MCP server for other products (`docs/contracts/`).

Start with `docs/spec.md` (what version 1 is), then `CLAUDE.md` (folder rules, how to run and test). Every folder below has a README with the same eight headings.

| Folder | What is in it |
|---|---|
| `data/sources/` | one adapter per outside source (GEM, GPPD, CTUIL, OSM, ECMWF): fetch, parse, validate, samples, tests |
| `data/registry/` | the source register (which websites publish what, per country) |
| `data/schema/` | database tables and migrations (Supabase, not live yet) |
| `layers/` | one folder per map layer: plants, grid (India and world power lines), India substations, weather, site cells (1 km, Tamil Nadu) |
| `features/` | product features with an on/off switch: live output estimate, grid readiness, watch (changes, feed, alerts), site score |
| `apps/web/` | the site: `src/` (globe page), `api/` + `server/` (API and MCP), `scripts/` (build, smoke, local API) |
| `services/jobs/` | live jobs, one folder each, run on every deploy or on a schedule |
| `services/research/` | one-off spikes and studies, run in GitHub Actions |
| `shared/py/` | ids and country codes used across tiers |
| `scripts/` | CI checks (READMEs, import rules) and fixture generators |
| `infra/` | hosting notes |
| `docs/` | spec, architecture, scale plan, decisions (one file each), contracts, validation dossiers (`docs/dossier/`) |
