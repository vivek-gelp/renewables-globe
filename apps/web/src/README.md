# src (browser code)

## Purpose

The globe page: MapLibre globe, plant layer with the live estimate, India grid layer, and a panel with three views (`views.js`: Globe, India grid, Site screening as ARIA tabs with `#globe`/`#india`/`#site` links; bottom sheet on phones). The look follows `../DESIGN.md` (Steel Survey); `tokens.css` is generated from `../design/tokens.json`, do not edit it by hand.

## Inputs

Served files in `public/data` (plants, meta, weather, readiness, grid, sources) and outlines in `data/`.

## Outputs

The page in `index.html`; Vite bundles it into `dist/`.

## How to run and test

`npm test` (pure modules: format, clearsky, weather, readiness, grid, views); `npm run smoke` screenshots the built page and fails on console errors.

## Depends on

maplibre-gl; `main.js` wires the modules: `clearsky.js` and `weather.js` (estimate, parity with Python), `readiness.js` (cards, MW check, history chart), `grid.js` (grid layer popups), `watch.js` (watch list in localStorage, "what changed" list from `/data/changes.json`, `?ss=` deep links), `analytics.js` (Vercel Web Analytics on the deployed host only; first India interaction counted as a `/india` page view), `errors.js` (uncaught errors to `/api/client-error`, at most 5 per visit), `format.js`.

## How it fails

A blank globe with a console error: check `public/data` and the MapLibre worker URL. A parity test failure means the browser estimate or readiness rule drifted from the Python one.

## Data freshness

The estimate is recomputed every hour in the browser; other data is as of the deploy and shows its date.

## Owner and status

Vivek decides. Status: live.
