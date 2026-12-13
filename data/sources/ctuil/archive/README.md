# ctuil/archive

## Purpose

The CTUIL Annex-C declarations the live site is built from: one untouched PDF per declaration, named by the first 16 hex digits of its sha256, with its fetch manifest (URL, title, sha256, fetch time) beside it. Kept apart from `../samples`, which are fixed test files and never change when CTUIL publishes.

## Inputs

PDFs from https://ctuil.in/renewable-energy, added by `services/jobs/check_ctuil --add` in the daily ctuil-watch workflow, then merged through a reviewed PR.

## Outputs

Read by `services/jobs/build_readiness` in `apps/web/scripts/vercel-build.sh`, CI and the ctuil-watch workflow.

## How to run and test

`python -m services.jobs.build_readiness --pdfs data/sources/ctuil/archive --out apps/web/public/data`. Every PDF must pass its own totals check or the build stops.

## Depends on

Nothing; files only.

## How it fails

A PDF that fails its totals check stops the site build with its title in the error, so a bad file cannot be published. Remove or fix the file in a PR.

## Data freshness

Irregular CTUIL declarations (13 Aug, 1 Oct, 16 Nov 2026 so far); checked daily.

## Owner and status

Vivek decides. Status: live from milestone 6 (13 Dec 2026); before that the site read `../samples`.
