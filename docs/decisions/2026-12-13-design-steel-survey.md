# 2026-12-13: Steel Survey look and three-view panel

**Decision.** The web app moves to the "Steel Survey" look (light steel panel and map, ink text, IBM Plex Sans + Mono, colour only on data) and the single long panel becomes three tabs: Globe, India grid, Site screening, with a bottom sheet on phones.

**Why.** Vivek's design review (13 Dec, `/mnt/project-files/reviews/globe-design-review-2026-12-13.md`) found Floor failures (focus ring 1.01:1, text under 12 px, focus hidden under the attribution, small targets, phone panel over the globe) and a 16,700 px panel. Three directions were rendered; Vivek picked B.

**Rules now.** `apps/web/DESIGN.md` is the source of truth for the look; tokens in `apps/web/design/tokens.json` build `src/tokens.css` (`python3 tokens_build.py design/tokens.json --out src/tokens.css`). Components use semantic tokens only. Dark-with-gold and cream/parchment are rejected looks.

**Update, 24 Dec 2026.** Joined with the world power lines (`2026-12-24-world-grid.md`): the map key now sits above the country list, lines are drawn stronger for the light map, and the 330 to 599 kV colour is darker (#8f4700) so it keeps 3:1 on the sea. Goes live only when Vivek has seen the pictures.
