# build_readiness

## Purpose

Turns CTUIL margin declarations into one readiness card per ISTS substation (status, reasons, queue, bays, trend, months to full, history), the paid India layer.

## Inputs

Archived CTUIL PDFs (`data/sources/ctuil`): Annex-C declarations since Aug 2026 and, from milestone 4, the monthly RE SS margin files back to 2022.

## Outputs

`readiness.json` (served) with every declaration, its totals and the cards; each figure carries its PDF URL and page.

## How to run and test

`python -m services.jobs.build_readiness --pdfs data/sources/ctuil/samples --out apps/web/public/data`; `python -m pytest services/jobs/build_readiness`.

## Depends on

data/sources/ctuil, features/grid_readiness.

## How it fails

Every PDF must match its own printed totals or the job stops and publishes nothing; the error names the PDF. Cards say grey when the last figure is over 180 days old.

## Data freshness

As fresh as the newest archived declaration (irregular, last 16 Nov 2026).

## Owner and status

Vivek decides. Status: live (milestone 1); history and MW input in milestone 4.
