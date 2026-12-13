# research

## Purpose

One-off studies and data spikes, one folder per study, kept apart from the live jobs in `services/jobs`. They need network that Claude sessions lack, so they run in GitHub Actions (`.github/workflows/spikes.yml`, push a `spike/*` branch) and commit their output to a `spike-results/*` branch.

## Inputs

See each study's README.

## Outputs

Reports and archived raw files on `spike-results/*` branches; never served.

## How to run and test

`python -m services.research.<study> ...`; studies reuse tested source adapters and have no tests of their own.

## Depends on

Data sources and layers.

## How it fails

A study records errors per item and carries on; read its report on the results branch.

## Data freshness

As of the run.

## Owner and status

Vivek decides. Status: experimental.
