# src (browser code)

## Purpose

The globe page: MapLibre globe, plant layer with the live estimate, power lines (India in `grid.js`, the rest of the world in `gridWorld.js`), and a panel with three views (`views.js`: Globe, India grid, Site screening as ARIA tabs with `#globe`/`#india`/`#site` links; bottom sheet on phones). The look follows `../DESIGN.md` (Steel Survey); `tokens.css` is generated from `../design/tokens.json`, do not edit it by hand.

## Inputs

Served files in `public/data` (plants, meta, weather, readiness, grid, sources) and outlines in `data/`.

## Outputs

The page in `index.html`; Vite bundles it into `dist/`.

## How to run and test

`npm test` (pure modules: format, clearsky, weather, readiness, grid, gridWorld, views); `npm run smoke` screenshots the built page and fails on console errors.

## Depends on

maplibre-gl; `main.js` wires the modules: `clearsky.js` and `weather.js` (estimate, parity with Python), `readiness.js` (cards, MW check, history chart), `grid.js` (India grid layer, substation popups), `gridWorld.js` (power lines outside India: vector tiles in one PMTiles file, read by area with the `pmtiles` package; legend and note), `watch.js` (watch list in localStorage, "what changed" list from `/data/changes.json`, `?ss=` deep links), `analytics.js` (Vercel Web Analytics on the deployed host only; first India interaction counted as a `/india` page view), `errors.js` (uncaught errors to `/api/client-error`, at most 5 per visit), `format.js`.

## How it fails

A blank globe with a console error: check `public/data` and the MapLibre worker URL. A parity test failure means the browser estimate or readiness rule drifted from the Python one.

If "Some power lines outside India did not load" shows, the host did not answer a byte-range request for `grid_world_<date>_<hash>.pmtiles`, or the file is missing.

## Data freshness

The estimate is recomputed every hour in the browser; other data is as of the deploy and shows its date.

## Owner and status

Vivek decides. Status: live.
