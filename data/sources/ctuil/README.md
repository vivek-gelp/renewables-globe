# ctuil

## Purpose

CTUIL connectivity-margin PDFs: archive every published PDF untouched and extract per-substation margins with page references. Core of the paid India layer.

## Inputs

The CTUIL renewable-energy page and the PDFs it links (`/uploads/assets/*Margin*.pdf`, Annex-C declarations).

## Outputs

Archived PDFs keyed by sha256 with a JSON manifest. From Annex-C PDFs (Aug 2026 onwards, `annex_c.py`): one record per substation or bus section with solar-hour and non-solar-hour margin, granted capacity, spare 220/400 kV bays, the queue under process, page number and raw row text, plus a totals check against the PDF's own Total row.

## How to run and test

`python -m pytest data/sources/ctuil`. Tests run on three real Annex-C PDFs in `samples/` (13 Aug, 1 Oct and 16 Nov 2026); each must match its own printed totals within 1 MW.

## Depends on

pdfplumber, network access to ctuil.in.

## How it fails

A new layout shows up as a failed totals check (`checks.ok` false) and the readiness job refuses to publish; look at `label_columns` in `annex_c.py` first. Columns are found by group and label words, so an added column group (as in Nov 2026) does not shift fields. Non-PDF responses raise `not a PDF`. Older monthly formats (to Aug 2025) are not parsed yet.

## Data freshness

Monthly to Aug 2025, then irregular declarations since 13 Aug 2026 (solar and non-solar hour). Reuse terms not stated on the site: to confirm before selling.

## Owner and status

Vivek decides. Status: experimental (milestone 1).
