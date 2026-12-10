# Risks: worldwide renewables globe

| Risk | Mitigation |
|---|---|
| Countries restrict grid data: Russia banned publishing plant/grid locations (Dec 2026, [oilprice](https://oilprice.com/Latest-Energy-News/World-News/Russia-Bans-Power-Grid-Data-as-Ukrainian-Drones-Close-In.amp.html)); US CEII; India sensitive attributes | Show only already-public open data; per-country switch to hide a layer; no added attributes beyond source |
| Live output estimate is wrong and gets quoted | Label "estimate", show method and as-of, compare to country totals daily and hide where error > threshold |
| Licence traps: TZ-SAM NC, Cesium ion free tier non-commercial, AGPL in World Monitor and Open-Meteo code, ODbL share-alike | Source register checked per layer; keep the joined OSM database open if redistributed; no AGPL code in a closed service |
| Coverage gaps (China ~ biggest OSM gap, Africa sparse) | Show coverage/confidence per country; do not imply completeness |
| Attention without return (showpiece only) | Stop condition in v1.md: clicks into India layers |
