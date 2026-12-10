# osm_power

## Purpose

India's transmission network from OpenStreetMap: power lines and substations at 220 kV and above, for the grid layer and for placing CTUIL substations.

## Inputs

One Overpass query (`QUERY` in `adapter.py`) over a bounding box around India (6-37.5 N, 68-97.5 E). A bounding box, not OSM's India area, because OSM's admin boundary does not follow India's official boundary; `services/jobs/build_grid.py` keeps what falls inside the India point-of-view outline.

## Outputs

`fetch()` stores the Overpass response untouched, gzipped, as `osm_power_india_<date>.json.gz` with a `.meta.json` (endpoint, query, fetch time, OSM base timestamp, sha256). `load()` returns lines (`line_id`, `osm_id`, name, operator, `voltage_kv`, coords) and substations (`substation_id`, `osm_id`, name, operator, `voltage_kv` list, `max_kv`, lat, lon), each with `source_id` and `as_of`. The committed copy the build reads is in `cleaned/`.

## How to run and test

Fetching needs network that Claude sessions lack: push a `spike/*` branch (job `grid` in `.github/workflows/spikes.yml`) or run `python -m services.jobs.grid_spike`. Tests: `python -m pytest data/sources/osm_power` (a real cut of the response in `samples/`).

## Depends on

Standard library and pandas; `shared/py` for ids.

## How it fails

Overpass busy or timing out: three tries across two public endpoints, then an error. A sha256 that does not match the meta file stops `load()`. Fewer than 2,000 lines or 500 substations stops the build (`check_counts`). Substations without a voltage tag, or below 220 kV, are dropped; OSM coverage is uneven, so a missing substation usually means it is not mapped or not tagged.

## Data freshness

OSM changes daily; the committed extract carries its OSM base timestamp, shown as the record date. Refresh by re-running the spike and committing the new file (a scheduled refresh is milestone 5 work).

Licence: ODbL 1.0. Files served from it are a derivative database under ODbL, credited "(c) OpenStreetMap contributors" on the map.

## Owner and status

Vivek decides. Status: added in milestone 3.
