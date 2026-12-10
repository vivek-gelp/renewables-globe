# grid_readiness

## Purpose

Connection readiness card per India ISTS substation: margin for solar or non-solar hours, queue ahead, free bays, 12-month trend and months until full, each number linked to its PDF page. The paid product.

## Inputs

Margin history per substation (from `data/sources/ctuil` via `layers/substations_india`).

## Outputs

Card dict: status (green, amber, red, grey), reasons, figures, trend, history with source links.

## How to run and test

`python -m pytest features/grid_readiness` (includes a card built from the three real CTUIL samples).

## Depends on

numpy, pandas.

## How it fails

No declaration in 180 days gives grey, never green. Fewer than 3 points or under 2 months gives no trend. A slope under 0.5 MW/month counts as flat (0), so float noise on an unchanged margin never reads as falling. The app says how many declarations a "full in N months" rests on.

## Data freshness

Follows CTUIL declarations.

## Owner and status

Vivek decides. Status: experimental. Switch: `ENABLED`.
