# ctuil

## Purpose

CTUIL connectivity-margin PDFs: archive every published PDF untouched and extract per-substation margins with page references. Core of the paid India layer.

## Inputs

The CTUIL renewable-energy page and its archive page (https://ctuil.in/renewable-energy-ol, monthly files from Aug 2022 to Aug 2025), and the PDFs they link (Annex-C declarations, monthly Summary, RE SS and Non-RE SS margin files, bay allocations).

## Outputs

Archived PDFs keyed by sha256 with a JSON manifest. From Annex-C PDFs (Aug 2026 onwards, `annex_c.py`): one record per substation or bus section with solar-hour and non-solar-hour margin, granted capacity, spare 220/400 kV bays, the queue under process, page number and raw row text, plus a totals check against the PDF's own Total row. From the monthly RE SS files: a committed cleaned extract `cleaned/re_ss_monthly.csv.gz` (one row per station or part per month, with URL, sha256, page and raw row text) and `re_ss_monthly_manifest.json` (every file, its check, used or not). Rebuild with `python -m data.sources.ctuil.monthly <raw_dir>`; the raw PDFs are in project files `data-raw/ctuil` (and branch `spike-results/history-2-ctuil`), not in git.

## How to run and test

`python -m pytest data/sources/ctuil`. Tests run on three real Annex-C PDFs in `samples/` (13 Aug, 1 Oct and 16 Nov 2026) and five monthly files in `samples/monthly/` (Jan 2024, Apr 2024 and its revision, Aug 2025, and a May 2023 file that must fail); each used file must match its own printed totals within 1 MW.

## Depends on

pdfplumber, network access to ctuil.in.

## How it fails

A new layout shows up as a failed totals check (`checks.ok` false) and the readiness job refuses to publish; look at `label_columns` in `annex_c.py` first. Columns are found by group and label words, so an added column group (as in Nov 2026) does not shift fields. Non-PDF responses raise `not a PDF`. Monthly RE SS files (`monthly.py`): Dec 2023 to Aug 2025 parse and match their All-India totals (21 months, revisions replace first issues). The 2022 to Nov 2023 files use another numbering and fail the check, so they are not used; the manifest lists each with its result.

## Data freshness

Monthly to Aug 2025, then irregular declarations since 13 Aug 2026 (solar and non-solar hour). Reuse terms not stated on the site: to confirm before selling.

## Owner and status

Vivek decides. Status: experimental (milestone 1).
