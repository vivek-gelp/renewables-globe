# check_accuracy

## Purpose

Daily accuracy check of the live estimate: country totals from our plants and weather against measured generation.

## Inputs

Served plants, the latest ECMWF run, Energy-Charts (Germany) actual solar and wind.

## Outputs

A row per country and day appended to `checks/accuracy.csv` on branch `checks/accuracy`.

## How to run and test

`python -m services.jobs.check_accuracy --log checks/accuracy.csv`; `python -m pytest services/jobs/check_accuracy`.

## Depends on

services/jobs/build_globe (hidden countries, weather loader), layers, features/live_output.

## How it fails

A row is flagged when the estimate is more than 30% (`TOLERANCE`) off; network failures fail the workflow run, which emails the owner.

## Data freshness

Daily (`.github/workflows/live.yml`). India waits for a reachable source.

## Owner and status

Vivek decides. Status: live for Germany.
