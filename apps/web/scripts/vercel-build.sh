#!/usr/bin/env bash
# Vercel build: produce the served plant data with the Python job (pinned, hash-checked GPPD), then build
# the site. Output estimates are computed in the browser for the current hour, so nothing goes stale
# between deploys.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
cd "$ROOT"
python3 -m pip install --quiet --target .pydeps numpy pandas
export PYTHONPATH="$ROOT/.pydeps:$ROOT"
python3 -m services.jobs.build_globe --out apps/web/public/data
python3 -m services.jobs.scan_sources export --out apps/web/public/data  # sources/v1 from data/registry
cd apps/web && npx vite build
