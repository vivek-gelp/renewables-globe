# grid_world_spike

## Purpose

Fetches the world's power lines, cables and substations at 220 kV and above from OpenStreetMap, box by box.

## Inputs

Overpass API (`data/sources/osm_power`, `REGIONS`), about 45 queries, two at a time.

## Outputs

`osm_power_world_<date>.jsonl.gz` (packed extract, read by `load_world`) and its `.meta.json` (query, OSM time stamp, sha256, and per box: line counts, time taken, lines without a voltage tag).

## How to run and test

Push a `spike/grid-world-<n>` branch (job `grid_world` in `.github/workflows/spikes.yml`); the result lands on `spike-results/grid-world-<n>`. Test: `python -m pytest services/research/grid_world_spike`.

## Depends on

data/sources/osm_power, services/jobs/build_globe (hidden countries), services/jobs/india_boundary.

## How it fails

A box that fails five times is listed under `failed` in the meta file, and `load_world` refuses the extract. The extract is rewritten after every box; `--resume <extract>` fetches only the boxes a cut-off run lacks. Hidden countries (Russia) are dropped before the file is written, so nothing about them reaches the public branch. The raw answers (several hundred MB) are not kept; their sha256 and OSM time stamp are in the meta file.

## Data freshness

Run by hand. One run downloads several hundred MB from a free public server, so not more than about once a month.

## Owner and status

Vivek decides. Status: used for the world grid layer.
