# server (plants/v1, sources/v1 and MCP)

## Purpose

Serves what the globe owns to other products, live, so no product keeps its own copy (Vivek, 12 Dec 2026): plant records under `plants/v1` (`docs/contracts/plants-v1.md`), the source register under `sources/v1` (`docs/contracts/sources-v1.md`), and an MCP server with tools `get_plant`, `find_plants` and `find_sources`.

`clientError.js` checks and trims browser error reports (message, script file name, line, page path; nothing personal) for `/api/client-error`, which logs one line each and answers 204.

## Inputs

`apps/web/api-data/plants_v1.json.gz` (written by `python -m services.jobs.build_globe --api-out apps/web/api-data`) and `apps/web/api-data/sources.json` (copied from `scan_sources export`). Both are built on every deploy by `scripts/vercel-build.sh` and bundled with the functions (`vercel.json` `functions.includeFiles`). They are not in git.

## Outputs

| Route | Function | Answer |
|---|---|---|
| `GET /v1/plants/{plant_id}` | `api/plants.js` | one plant, or 404 |
| `GET /v1/plants?country_code&state_code&technology&near=lat,lon&radius_km&limit&cursor` | `api/plants.js` | matching plants; `next_cursor` pages; with `near`, nearest first and `distance_km` |
| `GET /v1/sources?country&kind&product&subdivision&include_leads` | `api/sources.js` | register rows; `country` includes global `*` rows |
| `POST /mcp` | `api/mcp.js` | MCP (Streamable HTTP, JSON replies, no sessions): `initialize`, `tools/list`, `tools/call` |

All answers are JSON with CORS open (`*`), cached at the edge for an hour. Bad arguments get 400 with the reason; MCP tool calls get `isError: true` with the same reason.

## How to run and test

`npm test` (tests/api.test.js, on fixtures cut from the real build). Locally against the full build: `python -m services.jobs.build_globe --api-out apps/web/api-data && python -m services.jobs.scan_sources export --out apps/web/api-data`, then `API_DATA_DIR=api-data node scripts/api-server.mjs 8787`. CI runs the same and curls every route. Any MCP client can connect to `{site}/mcp`, e.g. `claude mcp add --transport http globe https://<site>/mcp`.

## Depends on

Node 22 built-ins only. `plants.js` and `sources.js` are pure query code; `data.js` reads the files; `http.js` holds the Node `(req, res)` handlers that both the Vercel functions and the local server use; `mcp.js` is the JSON-RPC layer.

## How it fails

- 500 with "internal error" and a log line in Vercel's function logs: usually a missing `api-data` file (the build step failed or `includeFiles` changed). Check the deployment's build log for `api` in build_globe's printout.
- 404 on `/v1/...` while `/api/plants` answers: the rewrites in `vercel.json` changed.
- A cursor from before a redeploy can skip or repeat records, because cursors are offsets into the current build. Start again without a cursor.
- Cold starts read 3.5 MB gzip (about 0.3 s); later calls reuse it.

## Data freshness

As fresh as the deploy: plants carry `as_of` (GEM GIPT, 2026-09-01 today) and the register its `as_of`. Same records and hiding rules as the globe (Russia and foreign-coded plants inside India's outline are never returned).

## Owner and status

Vivek decides. Status: built 12 Dec 2026, live after merge. No auth or rate limit yet (public data); add one before any paid layer is served here.
