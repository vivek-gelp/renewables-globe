#!/usr/bin/env bash
# Vercel build: produce the served data with the Python job, then build the site.
# Until the refresh workflow publishes data to storage, every deploy rebuilds it from GPPD (clear-sky).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$ROOT"
python3 -m pip install --quiet --target .pydeps numpy pandas
export PYTHONPATH="$ROOT/.pydeps:$ROOT"
mkdir -p data/raw/gppd
curl -sSfL -o data/raw/gppd/gppd.csv https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/global_power_plant_database.csv
python3 -m services.jobs.build_globe --gppd data/raw/gppd/gppd.csv --out apps/web/public/data
cd apps/web && npx vite build
