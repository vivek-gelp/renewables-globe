#!/usr/bin/env bash
# Vercel build: produce the served plant data with the Python job (pinned, hash-checked GPPD), then build
# the site. Output estimates are computed in the browser for the current hour, so nothing goes stale
# between deploys.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$ROOT"
python3 -m pip install --quiet --target .pydeps numpy pandas pdfplumber
# weather step (ECMWF IFS open data); if anything here fails the site still builds with clear-sky only
python3 -m pip install --quiet --target .pydeps ecmwf-opendata xarray cfgrib eccodes || echo "weather deps failed; clear-sky only"
export PYTHONPATH="$ROOT/.pydeps:$ROOT"
WEATHER="${GLOBE_WEATHER:-auto}"  # set GLOBE_WEATHER=off in Vercel to skip
python3 -m services.jobs.build_globe --out apps/web/public/data --weather "$WEATHER" --api-out apps/web/api-data
# India readiness from the archived CTUIL Annex-C PDFs (a scheduled CTUIL job replaces this in milestone 4)
python3 -m services.jobs.build_readiness --pdfs data/sources/ctuil/archive --out apps/web/public/data
# what changed in the latest declaration (changes.json, feed.xml) for the watch list and feed readers
python3 -m services.jobs.watch_changes --readiness apps/web/public/data/readiness.json --out apps/web/public/data
# India grid from the committed OSM extract; readiness.json above supplies the CTUIL names to link
python3 -m services.jobs.build_grid --osm data/sources/osm_power/cleaned --readiness apps/web/public/data/readiness.json --out apps/web/public/data
# power lines outside India: committed vector tiles (sha256 checked), read by area in the browser
python3 -m services.jobs.build_grid_world --publish --out apps/web/public/data
# site screening cells (v1.1, Tamil Nadu): static rasters + live CTUIL links and margins
python3 -m services.jobs.build_site --out apps/web/public/data
python3 -m services.jobs.scan_sources export --out apps/web/public/data  # sources/v1 from data/registry
# the API (apps/web/api, routes in vercel.json) serves the same register file
cp apps/web/public/data/sources.json apps/web/api-data/sources.json
cd apps/web && npx vite build
