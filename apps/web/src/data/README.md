# data (country outlines)

## Purpose

Country outlines: Natural Earth 1:10m admin-0 countries, **India point of view** (`ne_10m_admin_0_countries_ind.geojson`, public domain), so India's boundary follows the Survey of India line (all of Jammu and Kashmir, Ladakh including Aksai Chin). Downloaded 10 Dec 2026 from nvkelso/natural-earth-vector master, sha256 3e67a5a6ddeff3247ca8400cd2514fd4a5ac6e5432823b25d610a7028597d45f, simplified at 0.15 deg and rounded to 0.01 deg. `tests/boundary.test.js` checks that Gilgit, Muzaffarabad and Aksai Chin fall inside India. Do not replace with world-atlas or any default Natural Earth file.

## Inputs

`ne_10m_admin_0_countries_ind.geojson` from nvkelso/natural-earth-vector.

## Outputs

`countries_ne_ind.json` (simplified), used by the map and by `services/jobs/india_boundary`.

## How to run and test

`npm test` (`tests/boundary.test.js`).

## Depends on

Nothing.

## How it fails

If a disputed area shows as another country, the file was replaced: restore it from the sha256 above.

## Data freshness

Natural Earth is updated rarely; checked 10 Dec 2026.

## Owner and status

Vivek decides. Status: live.
