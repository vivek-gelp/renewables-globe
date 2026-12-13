# watch

## Purpose

Tells people when CTUIL changes a substation they care about: what changed between the two latest declarations (`changes.py`), an Atom feed of those changes (`feed.py`), and the alert email text for one person's watched substations (`alert.py`). Milestone 5.

## Inputs

The served readiness document from `services/jobs/build_readiness` (each card's Annex-C history per hour type, with PDF URL and page). A watch list (substation names) for an alert.

## Outputs

`latest_changes(doc)`: `{latest, previous, min_mw, events}`, one event per substation and hour type, kind `margin` (moved by at least 1 MW), `new` (first listed in the latest declaration) or `not_in_latest`. `atom(changes, site_url, updated)`: an Atom feed, one entry per substation linking to its card (`/?ss=<CTUIL name>`). `render_alert(changes, watched, site_url)`: subject and plain text, or None when nothing watched changed. `to_eml(...)`: an .eml file for a test alert.

## How to run and test

`python -m pytest features/watch`. Used by `services/jobs/watch_changes`.

## Depends on

Standard library only. Reads the readiness document's shape (`features/grid_readiness` cards); imports nothing from other folders.

## How it fails

Fewer than two declarations gives no events (not an error). A substation missing from the previous declaration but listed earlier is not called "new" and gets no delta. A margin that becomes "not stated" is reported with no delta. Nothing here sends mail: sending needs sign-in and a sender, which wait on Vivek (`docs/decisions/2026-12-13-milestone-5-watch.md`).

## Data freshness

As fresh as the newest archived declaration; `services/jobs/check_ctuil` looks for new ones daily.

## Owner and status

Vivek decides. Status: changes, feed and test alert built (milestone 5); email sending and sign-in not started.
