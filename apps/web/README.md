# web

## Purpose

The globe web app: MapLibre globe with plants coloured by technology and lit by estimated output, popups with source and record age, sources panel, and a report-wrong-data email link (shown only when `VITE_REPORT_EMAIL` is set; the repo is private, so visitors cannot file issues).

## Inputs

`public/data/plants.geojson` and `public/data/meta.json` built by `services/jobs/build_globe.py`; country outlines in `src/data/`. The clear-sky estimate for the current hour is computed in the browser (`src/clearsky.js`) and refreshed as the hour turns.

## Outputs

The live API and MCP server (`/v1/plants`, `/v1/sources`, `/mcp`; functions in `api/`, query code and README in `server/`). Static site for Vercel (`vercel.json`, build script `scripts/vercel-build.sh` regenerates the data on each deploy).

## How to run and test

`npm ci && npm run build && npm test`; `npm run dev` for local. Smoke test: `node scripts/smoke.mjs` takes a screenshot and fails on console errors.

## Depends on

maplibre-gl (BSD-3), vite (MIT), Natural Earth India point-of-view outlines (public domain, `src/data/README.md`).

## How it fails

Blank globe with a console error: check `public/data` exists and the MapLibre worker URL. Style errors name the layer and property.

A push that made no Vercel deployment: `scripts/vercel-ignore.sh` skips job data branches (`spike/*`, `spike-results/*`, `source-scan*/*`, `checks/*`) to stay under the free plan's 100 deployments a day. Every other branch and main still build. The same rule is set in the Vercel dashboard (Ignored Build Step) for older branches whose vercel.json predates it.

## Data freshness

Shows the as-of date of every record and the hour of the estimate. The estimate never goes stale between deploys.

## Owner and status

Vivek decides. Status: live preview.
