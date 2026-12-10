# web

## Purpose

The globe web app: MapLibre globe with plants coloured by technology and lit by estimated output, popups with source and record age, sources panel, report-wrong-data link.

## Inputs

`public/data/plants.geojson` and `public/data/meta.json` built by `services/jobs/build_globe.py` (later: vector tiles and the API).

## Outputs

Static site for Vercel (`vercel.json`, build script `scripts/vercel-build.sh` regenerates the data on each deploy).

## How to run and test

`npm ci && npm run build && npm test`; `npm run dev` for local. Smoke test: `node scripts/smoke.mjs` takes a screenshot and fails on console errors.

## Depends on

maplibre-gl (BSD-3), topojson-client (ISC), world-atlas (ISC, Natural Earth public domain), vite (MIT).

## How it fails

Blank globe with a console error: check `public/data` exists and the MapLibre worker URL. Style errors name the layer and property.

## Data freshness

Shows the as-of date of every record and the hour of the estimate.

## Owner and status

Vivek decides. Status: live preview.
