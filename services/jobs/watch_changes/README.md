# watch_changes

## Purpose

Writes what changed in the latest CTUIL declaration as served files, and renders test alert emails. Milestone 5.

## Inputs

`readiness.json` from `services/jobs/build_readiness`. For test alerts, a watchers file: `[{"email": ..., "watch": [CTUIL substation names]}]` (sample: `tests/watchers_sample.json`).

## Outputs

`changes.json` (events with before/after MW, PDF URL and page) and `feed.xml` (Atom), both served from `/data/`. With `--test-alerts`, one `.eml` per watcher whose substations changed, in `--outbox`; the sender is a `.invalid` address so a test file can never be mailed by mistake.

## How to run and test

`python -m services.jobs.watch_changes --readiness apps/web/public/data/readiness.json --out apps/web/public/data [--test-alerts services/jobs/watch_changes/tests/watchers_sample.json --outbox out/alerts]`; `python -m pytest services/jobs/watch_changes`. Runs in `apps/web/scripts/vercel-build.sh` after build_readiness.

## Depends on

features/watch.

## How it fails

A missing or malformed readiness.json stops the job (and the site build), so the site never shows a changes list from another build. One declaration gives an empty list.

## Data freshness

Rebuilt on every deploy; changes only when a new declaration is archived.

## Owner and status

Vivek decides. Status: live with milestone 5. No mail is sent.
