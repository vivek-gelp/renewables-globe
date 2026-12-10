# energy_charts

## Purpose

Actual generation and installed capacity by country from Energy-Charts (Fraunhofer ISE). Used only for the daily accuracy check of the globe's estimates; never served as plant data.

## Inputs

`https://api.energy-charts.info/public_power` and `/installed_power` (no key).

## Outputs

`parse_public_power` -> MW by technology (solar, wind) per 15 minutes, UTC. `parse_installed` -> installed GW by technology for a year. Raw responses saved untouched when a `save` path is given.

## How to run and test

`python -m pytest data/sources/energy_charts` (real responses from 10 Dec 2026 in `samples/`).

## Depends on

Python standard library, pandas.

## How it fails

A renamed series raises `ValueError` listing the names the API returned (solar installed is "Solar AC"; generation is "Solar", "Wind onshore", "Wind offshore"). Network errors raise from urllib; the check job reports and keeps going.

## Data freshness

Generation every 15 minutes, a few minutes behind. Installed capacity yearly. Licence CC BY 4.0, attribution "Energy-Charts.info, Fraunhofer ISE".

## Owner and status

Vivek decides. Status: used by the milestone 2 accuracy check (Germany).
