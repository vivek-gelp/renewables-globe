# Worldwide renewables globe: brief

Validation thread, 10 Dec 2026. Desk research only, no spike. Every claim links to a page opened today (see prior-art.md, sources.md). Does not repeat the India grid availability map (ideas/grid-availability-map/).

## The idea
One open 3D globe showing every renewable plant in the world, with grid lines, substations and live weather, used as the shared base layer that grid availability, forecasting and site selection build on.

## Scorecard

| Gate | Finding (one line of evidence) | Verdict |
|---|---|---|
| 1 Problem | "See all plants on a globe" still names no one's cost. The pain it can carry: a developer, investor or data-centre siting team screening a new country has to stitch GEM, OSM and national PDFs by hand to see plants, lines and resource together, and nobody shows what each plant is producing right now. | Go only as "show + shared base"; weak as a standalone paid product |
| 2 User | Showpiece purpose skips the five-users bar. Audience: energy people on LinkedIn/X/HN, students, journalists; plus our own India products, which need the same plant/grid/weather tables. Paying users for the global layer: not identified. | Go for show; open for sell |
| 3 Prior art | Free world maps already do the static part: OpenGridWorks (120k+ plants, 2.7M lines, 800k substations, free, globe view, Fast Company Jul 2026), Open Infrastructure Map (OSM, ODbL), GEM trackers, Global Renewables Watch (Planet/Microsoft), Electricity Maps (live, but per zone, not per plant). Paid: S&P, Rystad, WoodMac, Enerdata. None shows live estimated output per plant on a 3D globe with source and as-of on every record. | Go, wedge = "live" not "all plants" |
| 4 Data (desk) | Plants: GEM GIPT (180k+ facilities, Sept 2026, CC BY 4.0 per GEM download wording quoted by a third party, commercial exemption form exists), Global Renewables Watch (MIT, 375k turbines + 86k solar, to Q2 2024). Grid: OSM via Open Infrastructure Map (ODbL; about 76% global coverage, 85% excl. China, per MapYourGrid FOSDEM 2026). Weather: ECMWF real-time catalogue CC BY 4.0 since 1 Oct 2025; GFS public domain. TZ-SAM is CC BY-NC (cannot sell without licence). | Go: every core layer has a legal open source; GEM licence to confirm on its own page |
| 5 Feasibility | Not run. Riskiest piece: estimating live output for ~100k plants from gridded weather every hour and serving it fast on a globe. Static plants+grid as vector tiles is routine (OpenGridWorks, OpenInfraMap prove it). | Spike needed, 2 days |
| 6 Risk | Countries are tightening grid data: Russia banned publishing plant and grid locations (resolution, Dec 2026); US CEII rules; India sensitive-attribute list. Estimated output can be wrong. Cesium ion free tier is non-commercial; World Monitor and Open-Meteo code are AGPL. | Open, mitigations in risks.md |
| 7 Smallest proof | See v1.md: global plants + OSM grid + live weather + estimated live output per plant, India as the first deep layer. | Go as scope, 3 weeks |

**Recommendation: GO, as a showpiece and the shared base layer, not as a separate paid product.** Selling the global globe on its own: PARK until a paying user group is named. Effort to version 1: about 3 weeks. Shares its plant, grid and weather tables with grid availability, forecasting, site selection, plant twin.

## Purpose
Show, and use ourselves. Selling stays with the India deep layers (grid readiness, site reports, forecasts). This keeps gate 2 light for the globe and puts the paid bar where the pain is.

## Wedge (what we do clearly better than OpenGridWorks and the rest)
1. **Live, per plant**: estimated output now for every solar and wind plant (capacity x local irradiance or wind from ECMWF/GFS), with country totals checked against Electricity Maps or national data where public. Nobody shows this per plant worldwide.
2. **Every record traceable**: source, licence and as-of date on each plant and line, and a "confidence" flag where GEM, GRW and OSM disagree. OpenGridWorks has had attribution gaps (HN, Apr 2026).
3. **Deep layers by country**: India first with CTUIL connection readiness; the globe is the front door to them. A competitor that is wide and free has no reason to go this deep in one country.
4. **Open API / MCP** over the joined plant-grid-weather graph, so any thread or user can query it.

How we reach users: the showpiece route that worked for God's Eye View (#1 GitHub Trending) and OpenGridWorks (Show HN, Fast Company): a launch post with a short video of the live globe, then a link from every plant in India to the paid readiness card.

## How it relates to the India-first version
Not either/or. Build one data model (plants, grid, weather, per-country adapters, as in the framework's "Planning for scale"), render it as a global globe, and make India the first deep layer. The India grid availability map stays the first thing sold; the globe is how people find it. The earlier "world coverage waits" note changes to: world coverage of open layers now (cheap, already public), world coverage of deep layers waits.

## Red-team (self, not independent)
Strongest case against: OpenGridWorks is free, already loved, and could add live weather in a weekend, so our globe wins attention once and then nobody returns. Answer: true for the globe alone, which is why it is not the product. It only earns its keep if (a) the live per-plant layer is good enough to be cited, and (b) it sends traffic to the India layers. Stop condition in v1.md tests both.

## What would change our mind
- Live output estimates miss country totals by more than 30% in the spike: drop the live wedge, keep a plain base map only.
- GEM confirms its tracker data needs a commercial licence for our use: switch to GRW + OSM plants, or request the exemption.
- Launch gets under 1,000 visits and fewer than 20 clicks to India layers: park the global front end.

## Next steps
1. Read GEM's own download-page licence text and send the commercial exemption form if needed (gate 4, 30 min).
2. 2-day spike: load GEM solar+wind for India and Germany, compute hourly output from ECMWF open data for one week, compare with Grid-India and Energy-Charts totals (gate 5).
3. Pick the globe base: God's Eye View (MIT, confirmed in its LICENSE file) without Cesium ion assets, or MapLibre globe; avoid World Monitor (AGPL) and self-hosted Open-Meteo (AGPL code).
4. Done 10 Dec: Vivek chose show + shared base.
