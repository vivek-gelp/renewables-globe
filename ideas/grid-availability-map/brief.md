# Grid availability map (India first)

Validation thread, 10 Dec 2026. Desk research only; no spike run. Checked links are in prior-art.md and sources.md.

## Scorecard

| Gate | Finding (one line of evidence) | Verdict |
|---|---|---|
| 1 Problem | A developer siting a plant in India cannot tell from public data whether a substation can actually take power on their date: CTUIL's monthly margin PDFs stopped after Aug 2025 and came back as irregular declarations (13 Aug 2026, 1 Oct 2026), the figures are "indicative" and subject to studies and Reg 11C reallocation, and 36 critical ISTS lines were past their commissioning date in June 2026. MNRE told states in Dec 2025 to publish spare capacity because developers need it to plan. | Go |
| 2 User | Developers, land aggregators, grid consultants, lenders' engineers. Vivek works in this sector. Still missing: five named people and what each uses today. | Go, pending names |
| 3 Prior art | Two India tools already do close to this: India Energy Atlas (full grid map, substation loading, "hosting capacity", ₹0 to ₹9,999 a month, MCP connector) and Growthifye's transmission page (STU margins, mostly Maharashtra, WhatsApp alerts, visible parsing errors). CTUIL itself has no map. | Go, but the wedge is narrower than the first pass assumed |
| 4 Data (desk) | CTUIL margin PDFs exist back to 2022, with a new solar/non-solar format since Aug 2026, no coordinates, and an irregular schedule. Coordinates: CTUIL "Tentative Coordinates of RE PS" page, plus OpenStreetMap (ODbL, share-alike). Delay data: CEA monthly transmission reports. CTUIL terms of use not yet read. | Open: source exists, freshness and licence unconfirmed |
| 5 Feasibility | Not run (desk only). Riskiest piece is unchanged: PDF to clean rows with coordinates, now across at least two table formats. | Spike needed, 2 days |
| 6 Risk | Wrong numbers could steer an investment; India's sensitive-attribute list for maps not yet checked for substations; OSM share-alike if we sell the joined dataset. | Open |
| 7 Smallest proof | See "Version 1, revised" below. | Go as scope |

**Recommendation: go to research (gates 4 to 6), with the version 1 reframed.** Effort to version 1: about 3 to 4 weeks. Shares the substation and coordinate layer with site selection, curtailment forecasting and the revenue leak finder.

## Problem sentence

"A renewable developer in India spends months and study fees learning whether a substation can take their plant, because CTUIL margins are published irregularly as PDFs, are only indicative, and say nothing about whether the lines behind the substation will be ready."

Note: the pain is not that no data exists. It is that the public number is late, hard to read, and does not answer "can I connect and evacuate on my date".

## Purpose

Sell, and show. Selling means gate 2 needs real names before the build starts.

## Wedge (what we do clearly better)

India Energy Atlas is the one to beat. Our wedge is depth on one question, "is this substation ready for me", not breadth:

1. **Connection readiness per substation**: net margin (solar and non-solar hours), free bays, the under-process queue ahead of you, and the commissioning status and delay of the lines that evacuate it, in one card.
2. **History and change alerts**: every declaration since 2022 kept, so a user sees margin being eaten month by month and gets told when a substation they watch changes.
3. **Every number traceable**: each figure links to its source PDF page and as-of date. Competitors' visible parsing errors make this a real point of difference.
4. **ISTS and state together**: CTUIL plus the STU lists MNRE told states to publish.

How we reach users: Vivek's own network first (five named users), then the LinkedIn and WhatsApp groups where developers already share CTUIL PDFs, with a free public map and paid alerts and history.

Weak spot to test first: if India Energy Atlas's substation pages already show CTUIL margins with history, points 1 and 3 are all that is left. One hour on their free tier settles this.

## Version 1, revised

A map of ISTS RE substations in India showing net solar and non-solar margin, bays and queue, with as-of date and source link on every number, 12+ months of history, and the status of the lines that serve each one. Watch a substation, get an email when it changes. Out: state STUs (version 2), forecasting, the globe, world coverage.

Success measure: 5 named users look at it twice in two weeks, and 2 say they would pay. Stop if none of the five return.

## What would change our mind

- India Energy Atlas already shows CTUIL margins, history and line status per substation: park, unless the five users say it is wrong or too costly.
- CTUIL terms forbid reuse, or the margin series stays irregular past mid-2027: park.
- The spike cannot match 90% of substations to coordinates in 2 days: park.

## Next steps

1. Try India Energy Atlas free tier and look at one substation page (gate 3, 1 hour).
2. Read CTUIL Terms of Use and Copyright Policy, and DST's sensitive-attributes list (gates 4 and 6).
3. Vivek names 5 users and what each uses today (gate 2).
4. 2-day spike: parse Aug 2025 summary and the 13 Aug 2026 Annex-C, match to coordinates, check totals (gate 5).
