# india_boundary

## Purpose

Point-in-polygon tests against the India point-of-view outlines, so served data never shows Indian territory as another country's.

## Inputs

`apps/web/src/data/countries_ne_ind.json` (Natural Earth, India point of view).

## Outputs

`inside_india(lat, lon)` and `inside_country(iso3, lat, lon)`, vectorised over arrays; `bounds(iso3)` and `country_list()`.

## How to run and test

Imported by build_globe, build_grid and build_grid_world; tested in their tests (`test_inside_india_boundary`).

## Depends on

numpy and the outline file only.

## How it fails

A changed outline file changes what is hidden; tests pin Gilgit, Muzaffarabad and Aksai Chin inside India.

## Data freshness

Outline downloaded 10 Dec 2026 (public domain).

## Owner and status

Vivek decides. Status: live.
