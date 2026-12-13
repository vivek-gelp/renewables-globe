# ctuil_spike

## Purpose

Archives every CTUIL margin, summary, bay-allocation and coordinates PDF linked from the current page and the archive page (monthly files since Aug 2022), and parses the Annex-C ones with the totals check.

## Inputs

https://ctuil.in/renewable-energy, https://ctuil.in/renewable-energy-ol, https://ctuil.in/Tentative-Coordinates-of-RE-PS.

## Outputs

`data/raw/ctuil/<sha16>.pdf` + manifest JSON, and `spike_ctuil/{report.json,index.html,archive.html,coordinates.html}` on branch `spike-results/<name>-ctuil`.

## How to run and test

Push a `spike/<name>` branch (job `ctuil`), or `python -m services.research.ctuil_spike --raw data/raw/ctuil --report spike_ctuil` with network.

## Depends on

data/sources/ctuil.

## How it fails

A failed download or parse is recorded in report.json and the run carries on.

## Data freshness

As of the run.

## Owner and status

Vivek decides. Status: experimental.
