# design (tokens for the Steel Survey look)

## Purpose
Design tokens (DTCG `tokens.json`) for the web app's look; `apps/web/DESIGN.md` explains each one.

## Inputs
None; edited by hand when the look changes (a decision note goes in `docs/decisions/`).

## Outputs
`apps/web/src/tokens.css`, built with the design-directions skill's `tokens_build.py tokens.json --out ../src/tokens.css`.

## How to run and test
Run the build above; it exits 1 if any declared text or control pair fails WCAG 2.2 AA contrast.

## Depends on
Nothing at runtime.

## How it fails
A failing colour pair stops the build with the pair named; a hand edit to `tokens.css` is lost on the next build.

## Data freshness
Not a data source.

## Owner and status
Globe thread; live since the Steel Survey PR (13 Dec 2026).
