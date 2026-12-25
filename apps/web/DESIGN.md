# DESIGN.md: Steel Survey

Chosen by Vivek on 13 Dec 2026 (option B of three, `/mnt/project-files/reviews/globe-directions/`). Tokens: `design/tokens.json`, built to `src/tokens.css` with design-directions `tokens_build.py` (exit 0).

## Feel
A survey sheet pinned to a transmission tower: pale galvanised steel, ink lines, figures set like a CTUIL table. Calm, exact, no glow. Colour is spent only on data (plant types, voltage, room/short/full); the interface itself is steel and ink.

## Signature
The **headroom bar** under each substation: its margin on one scale for the whole list, with a black tick at the plant size the user typed. A green bar past the tick = room; amber = the margin covers it but no bay is free or others are ahead; grey = full, stale or not known (the chip says which).

## Colour (semantic tokens; never use primitives in components)
| Token | Value | Use | Never |
|---|---|---|---|
| surface-default | #d2dae1 | panel, page | text |
| surface-raised | #eef2f5 | cards, stat tiles, segmented off | |
| surface-inset | #fcfdfd | inputs, popups | panel background |
| text-default / link / action-primary | #151b20 | text, links (underlined), the one primary button, focus ring | decoration |
| text-muted | #3f4a54 | secondary text (6.4:1 on panel) | the only cue for a state |
| border-subtle | #b4bfc8 | dividers, bar track | control boundaries |
| border-control | #5d6974 | inputs, buttons (3:1) | |
| status room / short / full / unknown | #1e5e22 on #cfe6cf, #7a4100 on #f3dcc0, #8e1c16 on #f4d2cf, #3f4a54 on #e2e6ea | readiness chips and bars only | brand or decoration |
| map: ocean, land, borders | #c3ccd4, #eef1f4, #8d99a4 | basemap | |
| plant dots | solar #c25e0c, wind #1f5fa6, hydro #0e7c7b, storage #7b3fbf, geothermal #b0306a, biomass #4d7a12, other #6d747a | marks only; hues are 3:1+ on land at full strength, drawn part-transparent so crowded areas still show density; never text | text colour |
| voltage | 600 kV and above #a3241b, 330 to 599 kV #8f4700, 220 to 329 kV #3d55b8, lower #6d747a | power lines, cables (dashed) and substation rings, India and world alike | plant dots |

No brand accent. Rejected looks: dark backgrounds with gold highlights; cream or parchment (Vivek).

## Type
IBM Plex Sans (body, headings, 400/500/600) and IBM Plex Mono (every MW, count and date in figures), self-hosted with @fontsource. Latin only today; Indic scripts not covered (glyph check not run). Sizes: all running text (notes, reasons, sources) 16 px at every width (FL3); labels, chips, tabs, figure lines and the hour line 13 px (14 px on phones); popup text is 13 px too (14 on phones), its title 15; nothing smaller except the map attribution (12 px, MapLibre control). h1 20, h2 16, sentence case, no all-caps.

## Space, shape, depth
4/8/12/16/24/32 px. Radius: controls 6, cards 8, chips 4. Controls 40 px (44 on touch); small inline buttons 32 px. One hairline border on the panel; one soft shadow on popups only. No glass, no blur.

## Layout
List-detail: the globe fills the screen; the panel (384 px) sits top-left with three tabs, Globe / India grid / Site screening (`#globe`, `#india`, `#site`; `?ss=` opens India). Phone (≤ 640 px): bottom sheet with peek (header and tabs only), half and full heights; attribution moves top-left. Attribution is collapsed to its (i) button. The map is centred in the space the panel leaves free, so India and the globe never open behind it. Zoom buttons follow the control size (40, 44 on touch).

## Components
- Substation row: chip, name, Watch toggle (aria-pressed), figure line (mono), headroom bar, "Why, history and source" disclosure with reasons, sparkline and the PDF link.
- Segmented control (solar / non-solar hours): aria-pressed buttons, ink when on.
- Tabs: ARIA tabs, arrow/Home/End keys.
- Map key (Globe tab, above the country list): plant dots with "Only solar and wind", then power lines with their switch and a legend drawn as short strokes, cable dashed. What the lines cover and leave out sits behind a disclosure; a failed download is said in plain text, in the default ink, beside the switch.
- Power lines on the map: opacity 0.65 on the whole globe rising to 0.9 from zoom 5, so every voltage keeps 3:1 on land and on sea once zoomed in; 330 kV and above from the whole globe, the rest from zoom 4. Substations are popup-white dots in a voltage ring, from zoom 5.5 everywhere (at country zoom they buried India's lines).

## Motion
Half to full sheet height 200 ms ease-out (peek opens and closes at once), off under reduced motion. Nothing else animates.

## Accessibility minimums
Focus ring 2 px ink, offset 2 (12.3:1 on panel). Targets ≥ 24 px, controls 40/44. Inputs 16 px. Text 4.5:1 on every surface (all pairs checked with contrast.py).

## Rejected directions (ledger)
- A Night Grid: axes: surface=dark, accent=green (feeder), type=grotesk, layout=list-detail, density=compact, shape=sharp. Not chosen (Vivek picked B, 13 Dec 2026); dark is also close to his rejected dark+gold.
- C Cell Blue: axes: surface=mid-grey, accent=blue (PV cell), type=serif headings, layout=split, density=comfortable, shape=round. Not chosen (Vivek picked B, 13 Dec 2026).

## Decision log
- 13 Dec 2026: Steel Survey chosen (Vivek, "go with the recommended picks. Globe: B, Steel Survey").
- 13 Dec 2026: one long panel split into three tabs (design review P1: site screening sat 16,400 px down).
- 13 Dec 2026: readiness cards compacted; details behind a disclosure; state filter and "only with room" added.
- 24 Dec 2026: world power lines added. The map key moved above the country list, because the lines are on screen from the first view. The 330 to 599 kV colour went from #b35c00 to #8f4700: the old one was 2.9:1 on the sea and close to the solar dots.
