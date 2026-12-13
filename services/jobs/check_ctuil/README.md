# check_ctuil

## Purpose

Finds new CTUIL Annex-C declarations so the readiness cards and the watch alerts do not wait for someone to notice. Milestone 5.

## Inputs

The CTUIL page https://ctuil.in/renewable-energy (or a saved copy with `--html`) and the archived declarations in `data/sources/ctuil/archive` (their fetch manifests' URLs).

## Outputs

A report (`--report`, JSON): files listed, already archived, new ones with as-of date, rows and totals check. New PDFs are stored untouched in `--raw` with a fetch manifest. With `--add`, a new PDF that passes is copied into the samples folder.

## How to run and test

`python -m services.jobs.check_ctuil --add --raw out/ctuil-new --report out/ctuil-watch.json`; `python -m pytest services/jobs/check_ctuil` (offline: the test serves real sample PDFs from file URLs). Daily in `.github/workflows/ctuil-watch.yml`, which commits a passing file to a `ctuil-watch/<date>` branch and opens an issue with the changes; publishing still goes through a reviewed PR.

## Depends on

data/sources/ctuil.

## How it fails

No Annex-C link on the page stops the job ("layout may have changed"). A new PDF that fails its own totals check, has no date, or cannot be parsed is reported in `new_failed` and never added; the workflow opens one issue per failing file (title keyed on its hash) and no branch. Only http(s) links on ctuil.in are followed. ctuil.in is slow: the workflow allows 25 minutes. Cloud sessions cannot reach ctuil.in; run it in Actions.

## Data freshness

CTUIL publishes irregularly (13 Aug, 1 Oct, 16 Nov 2026); checked daily at 09:45 IST.

## Owner and status

Vivek decides. Status: built with milestone 5; the workflow starts running once merged to main.
