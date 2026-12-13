# weather_spike

## Purpose

Checks which weather and generation hosts answer from Actions, and compares an ECMWF-based estimate with Energy-Charts for Germany.

## Inputs

ECMWF open data, Energy-Charts and the hosts in `HOSTS`.

## Outputs

`spike_weather` report on branch `spike-results/<name>-weather`.

## How to run and test

Push a `spike/<name>` branch (job `weather`).

## Depends on

data/sources/ecmwf_open, layers/weather, features/live_output.

## How it fails

Unreachable hosts are listed, not fatal.

## Data freshness

As of the run.

## Owner and status

Vivek decides. Status: experimental.
