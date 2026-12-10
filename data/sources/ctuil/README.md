# ctuil

## Purpose

CTUIL connectivity-margin PDFs: archive every published PDF untouched and extract per-substation margins with page references. Core of the paid India layer.

## Inputs

The CTUIL renewable-energy page and the PDFs it links (`/uploads/assets/*Margin*.pdf`, Annex-C declarations).

## Outputs

Archived PDFs keyed by sha256 with a JSON manifest; margin records with page and raw row text; a totals check against the summary PDF.

## How to run and test

`python -m pytest data/sources/ctuil`. The current tests use hand-built rows in the described layouts; real-PDF sample tests are added in milestone 1.

## Depends on

pdfplumber, network access to ctuil.in.

## How it fails

New table layout: `rows_to_records` returns nothing for that table (no name column) and the totals check fails. Fix by adding header aliases. Non-PDF response raises `not a PDF`.

## Data freshness

Monthly to Aug 2025, then irregular declarations since 13 Aug 2026 (solar and non-solar hour). Reuse terms not stated on the site: to confirm before selling.

## Owner and status

Vivek decides. Status: experimental (milestone 1).
