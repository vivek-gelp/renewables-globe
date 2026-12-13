# Sources from the rival and data briefing, 10 Dec 2026
From the project's briefing (https://claude.ai/artifact/1UW34QNJTiEqoi9nT2w41v, "What each product should use"). Not yet confirmed by Vivek; verify licences on each source's own page before use.
- OpenGridWorks has no API or export. Use it only as a coverage benchmark and pull its upstreams directly (OSM, ENTSO-E, GEM, EIA, HIFLD, PNNL, WRI).
- OSM grid (milestone 3): Geofabrik extracts filtered with osmium for power=line, cable, substation, plant, generator. ODbL 1.0: show attribution, and treat any served database that merges OSM features as ODbL share-alike. So keep OSM-derived tables apart from paid CTUIL data, and serve the paid layer as a "produced work" that links to substations by id. Decide before milestone 3.
- GEM's API (api.globalenergymonitor.org) covers coal, oil and gas, and bioenergy only. Solar and wind stay on the GIPT XLSX once GEM's licence is confirmed; GPPD remains the default until then.
- Ember API (free key, CC BY 4.0): monthly country generation, used as a second check on estimated output next to Grid-India and Energy-Charts.
- Open-Meteo satellite radiation (Himawari-9, 5 km, 10 min, about 30 min delay) would improve India live output, but commercial use needs its paid API plan. Candidate after milestone 2; the AGPL server stays excluded.
- India: the CEA API (15 endpoints, including capacity by state and transmission lines) is a candidate source for milestone 4 checks.
- India Energy Atlas sells an API (Rs 2,999/month, 10k calls/day) and an MCP connector. It is the benchmark for readiness.
- MapYourGrid Global Transmission Length Index (CC BY 4.0, 131 countries) shows where OSM grid data is thin; use it to set per-country coverage notes.
- Validation only, never served or sold: Electricity Maps free tier (non-commercial) and TZ-SAM (NC).
- Runners: another thread reported that Indian government sites (Grid-India, CERC, MERIT, Vidyut PRAVAH, data.gov.in) refuse US-hosted GitHub runners. CTUIL does not: our spike fetched ctuil.in from a default GitHub runner (one PDF dropped once). Test each Indian host from Actions before adding it. Use a self-hosted India runner only for the hosts that fail.
