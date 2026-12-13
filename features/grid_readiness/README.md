# grid_readiness

## Purpose

Connection readiness card per India ISTS substation: margin for solar or non-solar hours, queue ahead, free bays, 12-month trend and months until full, each number linked to its PDF page. The paid product.

## Inputs

Margin history per substation: Annex-C declarations (Aug 2026 on, solar and non-solar hours) and the monthly RE SS files (Dec 2023 to Aug 2025, one whole-station margin), both from `data/sources/ctuil`.

## Outputs

Card dict: status (green, amber, red, grey), reasons, figures, trend, history with source links (`readiness.py`). `status_for` is the rule alone; the browser has the same rule (`apps/web/src/readiness.js`) so users can type their plant size, kept equal by `scripts/make_readiness_fixture.py`. `history.py` matches monthly names to Annex-C stations (`history_key`) and sums a month's parts (`monthly_points`).

## How to run and test

`python -m pytest features/grid_readiness` (includes a card built from the three real CTUIL samples).

## Depends on

numpy, pandas.

## How it fails

A monthly name that `history_key` cannot match leaves that card without the older history (80 of 105 matched on 13 Dec 2026; the rest are new stations, "Others" rows, or unsure matches such as Parli, left empty on purpose). An existing substation (PG, S/s, SS), a pooling station and a "(New)" station of one town get different keys, so their figures are never summed. No declaration in 180 days gives grey, never green. Fewer than 3 points or under 2 months gives no trend. A slope under 0.5 MW/month counts as flat (0), so float noise on an unchanged margin never reads as falling. The app says how many declarations a "full in N months" rests on.

## Data freshness

Follows CTUIL declarations.

## Owner and status

Vivek decides. Status: experimental. Switch: `ENABLED`.
