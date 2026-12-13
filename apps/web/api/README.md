# api (Vercel functions)

## Purpose

Thin Vercel functions for `/v1/plants`, `/v1/sources`, `/mcp` and `/api/client-error` (browser error reports, written to Vercel's runtime logs); all logic is in `../server`.

## Inputs

Requests routed by `vercel.json` rewrites; data files in `../api-data` bundled by `functions.includeFiles`.

## Outputs

JSON answers (see `../server/README.md`).

## How to run and test

`npm test` covers the handlers through `../server`; `API_DATA_DIR=api-data node scripts/api-server.mjs` runs the same routes locally.

## Depends on

`../server` only.

## How it fails

404 on `/v1/...` while `/api/plants` answers means the rewrites changed; 500 means a missing data file (see the deploy's build log).

## Data freshness

As fresh as the deploy.

## Owner and status

Vivek decides. Status: live since 12 Dec 2026.
