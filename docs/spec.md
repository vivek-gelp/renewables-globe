# Version 1 spec (gate 7)

Combined from the dossiers `docs/dossier/ideas/renewables-globe/v1.md`, `docs/dossier/ideas/grid-availability-map/brief.md` and `docs/dossier/ideas/site-selection-map/v1.md`. Scope changes edit this file first.

## In
1. **Free globe.** Every solar, wind and hydro plant we can source (WRI GPPD now, GEM once its licence is confirmed), India transmission lines and substations from OSM, and the estimated output this hour for every solar and wind plant from ECMWF open data. Source, licence and record date on every plant. Country totals compared daily with Grid-India (India) and Energy-Charts (Germany).
2. **India connection readiness (paid).** Every ISTS RE substation in CTUIL's declarations: solar-hour and non-solar-hour margin, queue under process, free bays, history since 2022, 12-month trend and months until full, with each number linked to its PDF page. A user enters MW and hour type and gets green, amber, red or grey with reasons. Every Indian substation on the globe links to its card.
3. **Watch a substation**, get an email when a new declaration changes it.

## Out (by name)
Site selection (version 1.1, states in this order: Tamil Nadu, Andhra Pradesh, Gujarat, Rajasthan), forecasting (separate product repo), plant twin and plant operations (`plant-ledger` repo), state STU margins, deep layers outside India, user portfolios, payments, mobile app, Cesium photoreal tiles.

## Success measure (counted on 8 Jan 2027, 4 weeks after the first public preview)
- 1,000+ visits to the globe and 20+ clicks from the globe into India readiness cards (web analytics).
- Estimated country totals within 30% of Grid-India and Energy-Charts for 7 consecutive days (the `live_output_checks` table).
- 5 named users look at the readiness cards twice in two weeks, and 2 say they would pay (Vivek's interviews).

## Stop condition
- Estimates off by more than 30%: drop the live wedge, keep a plain base map.
- Under 20 clicks into India layers: park the global front end.
- None of the 5 users return, or CTUIL terms forbid reuse: park readiness.

## Milestones (riskiest first; each ends deployed)
| # | Slice | Shown working by | Days |
|---|---|---|---|
| 0 | World plants from GPPD -> clear-sky estimate in the browser -> globe with India boundary (PR 1) | Preview link + screenshot | 1 |
| 1 | (PR 2) CTUIL: archive all margin PDFs since 2022 -> parse the Aug 2025 summary and 13 Aug 2026 Annex-C -> totals check -> match 90% to coordinates -> one readiness card on the globe | Totals check report, match rate, card on preview | 3 |
| 2 | (PR 4) ECMWF 3-hourly weather factors -> browser estimate for every solar and wind plant -> daily capacity-factor check against Energy-Charts (Germany; India once a reachable source exists) | Accuracy table for 3 days on branch checks/accuracy | 2 |
| 3 | OSM India lines and substations on the globe; substation click opens readiness card (PR 7: 22,895 lines and 3,069 substations at 220 kV+, 37 of 101 CTUIL substations linked; PoK and Aksai Chin grid hidden) | Preview | 1 |
| 4 | (PR 11) All ISTS substations in the latest declaration (101) with margin history since Dec 2023 (21 monthly files matching CTUIL's totals, then the Aug 2026+ declarations), MW and hour-type inputs judged in the browser. API and MCP for plants and sources moved forward (PR 10). Not yet: Supabase (waits on Vivek's plan choice), 2022 to Nov 2023 files (other layout) | Preview | 3 |
| 5 | (PR 12) Watch without an account: watch list in the browser, "what changed" in the latest declaration with PDF links, Atom changes feed, daily CTUIL check in Actions (new file -> branch + issue -> reviewed PR), alert email rendered as a test .eml. Not yet: sign-in and sending email (wait on Vivek: Supabase plan and a sender) | Test alert email (.eml) + preview | 2 |
| 6 | (PR 13) Launch checklist (`docs/launch-checklist.md`): licences and dates shown (CTUIL and grid lines in the sources list), error tracking (`/api/client-error` to Vercel logs), Vercel Web Analytics with `/india` counted. Report-wrong-data waits on Vivek (address or token) | Checklist ticked | 1 |
| 1.1 | (PR 14) Site screening, Tamil Nadu: 155,128 cells of about 1 km scored on slope, low-lying ground (height above the local low), open land (WorldCover), distance to a 220 kV+ substation and to a CTUIL substation with room for the plant; weights adjustable in the browser; click a cell for its report. Checked against 59 operating solar plants with exact locations (GEM): median at the 80th percentile of cell scores. Andhra Pradesh added (PR 15): 198,202 cells, 39 plants at the 83rd percentile. Not yet: solar resource, protected areas, land ownership, Gujarat, Rajasthan | Preview + validation number | 5+ |

## Open (needs Vivek)
- Five named users for readiness (gate 2).
- Gate 4: GEM licence on GEM's own page; CTUIL terms of use. Gate 6: DST sensitive-attribute list for substations.
