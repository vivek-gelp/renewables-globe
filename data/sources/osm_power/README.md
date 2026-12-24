# osm_power

## Purpose

Transmission networks from OpenStreetMap at 220 kV and above: India (`adapter.py`: lines and substations, for the grid layer and for placing CTUIL substations) and the world (`world.py`: lines, cables and substations).

## Inputs

One Overpass query (`QUERY` in `adapter.py`) over a bounding box around India (6-37.5 N, 68-97.5 E). A bounding box, not OSM's India area, because OSM's admin boundary does not follow India's official boundary; `services/jobs/build_grid` keeps what falls inside the India point-of-view outline.

World: one query per box in `REGIONS`; the boxes tile the globe and a way crossing two boxes is kept once. Cables are included because many links between countries are under the sea.

## Outputs

`fetch()` stores the Overpass response untouched, gzipped, as `osm_power_india_<date>.json.gz` with a `.meta.json` (endpoint, query, fetch time, OSM base timestamp, sha256). `load()` returns lines (`line_id`, `osm_id`, name, operator, `voltage_kv`, coords) and substations (`substation_id`, `osm_id`, name, operator, `voltage_kv` list, `max_kv`, lat, lon), each with `source_id` and `as_of`. The committed copy the build reads is in `cleaned/`.

`fetch_world()` writes one packed text file, `osm_power_world_<date>.jsonl.gz`, with a meta file (query, OSM time stamp, sha256 of each raw answer, and per box the number of lines nobody gave a voltage). Straight runs are thinned to ~10 m. `load_world()` returns the same tables as `load()`, plus `kind` (line or cable) and `is_dc`.

## How to run and test

Fetching needs network that Claude sessions lack: push a `spike/grid-<n>` branch for India or `spike/grid-world-<n>` for the world (jobs `grid` and `grid_world` in `.github/workflows/spikes.yml`) or run `python -m services.jobs.grid_spike`. Tests: `python -m pytest data/sources/osm_power` (a real cut of the response in `samples/`).

## Depends on

Standard library and pandas; `shared/py` for ids.

## How it fails

Overpass busy or timing out: three tries across two public endpoints, then an error. A sha256 that does not match the meta file stops `load()`. Fewer than 2,000 lines or 500 substations stops the build (`check_counts`). Substations without a voltage tag, or below 220 kV, are dropped; OSM coverage is uneven, so a missing substation usually means it is not mapped or not tagged.

World: a box that fails five times is named in the meta file and `load_world()` refuses the extract; under 100,000 lines or 15,000 substations stops the build. Voltages above 1,200 kV are read as typing slips and ignored. A line without a voltage tag is not fetched, so it does not show.

## Data freshness

OSM changes daily; the committed extract carries its OSM base timestamp, shown as the record date. Refresh by re-running the spike and committing the new file (a scheduled refresh is milestone 5 work).

Licence: ODbL 1.0. Files served from it are a derivative database under ODbL, credited "(c) OpenStreetMap contributors" on the map.

## Owner and status

Vivek decides. Status: India added in milestone 3; world added 24 Dec 2026.
