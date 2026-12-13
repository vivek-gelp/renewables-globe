# site_score

## Purpose

Scores a site-screening cell 0-100 for a solar plant of a given size, with plain reasons, and checks the score against where developers actually built. Screening only, not a site assessment.

## Inputs

A cell from `layers/site_cells` plus the nearest CTUIL substation's distance and solar-hour margin (added by `services/jobs/build_site`); weights; plant size in MW.

## Outputs

`site_score(cell, weights, plant_mw)` -> score, factor values 0-1 and exclusion reasons. `factors`, `exclusions`, `DEFAULT_WEIGHTS` (slope 3, low ground 3, land 2, grid 3, CTUIL 2), `LAND_VALUE`, `LIMITS`. `plant_percentiles` (validate.py): where real plants' cells sit among all cell scores. The browser has the same rule (`apps/web/src/site.js`) so users can move the weights, kept equal by `scripts/make_site_fixture.py` (600 seeded cases).

Rule: each factor ramps from 1 (good) to 0 (bad): mean slope 2 to 8 degrees; height above the local low 5 to 1 m; land value bare or grass 1, crop 0.6, tree 0.2, built, water or wetland 0; 220 kV+ substation 5 to 30 km; CTUIL substation 25 to 150 km, times 0.3 when its margin is below the plant size or unknown. Score = weighted mean x 100. Excluded (score 0): water plus wetland over 30%, built over 50%, 90th-percentile slope over 20 degrees.

## How to run and test

`python -m pytest features/site_score`; `python scripts/make_site_fixture.py && git diff --exit-code apps/web/tests/fixtures/site_cases.json` (CI does this).

## Depends on

numpy.

## How it fails

The ramps and weights are judgement, not fitted; the validation number (median percentile of GEM operating plants, 80.5 on 13 Dec 2026, 59 plants) is the check that they are not wrong. Not scored: solar resource (Global Solar Atlas licence to confirm), protected areas (WDPA not free for commercial use), land ownership, flood history. JS and Python can differ by 0.1 on rounding ties.

## Data freshness

Follows the cells and the latest CTUIL declaration.

## Owner and status

Vivek decides. Status: experimental (v1.1). Switch: `ENABLED`.
