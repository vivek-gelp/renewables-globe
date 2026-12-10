# Contract: plants/v1

How other products (forecasting, `plant-ledger`) read plant records from this product. Agreed with the Plant Ledger thread on 10 Dec 2026 (their copy: `plant-ledger` `docs/contracts/plant-data.md`). This repo owns the shape. The API and MCP server ship in milestone 4; until then consumers use the sample response below in their tests.

## Rules
- Each product has its own database. Consumers store `plant_id` as a key and never read this database directly (decision of 10 Dec 2026).
- `plant_id` is stable across reloads: `pl_` + sha1(`source_id:source_ref`)[:12] (`shared/py/ids.py`).
- Fields are only added inside v1, never renamed, retyped or removed. A breaking change is `plants/v2`, served next to v1 for at least 90 days.
- Every record carries `source_id` and `as_of`; consumers show both.
- Hidden countries (today `RUS`) are never returned.

## Endpoints
`GET {GLOBE_API_URL}/v1/plants/{plant_id}` returns one plant, or 404.

`GET {GLOBE_API_URL}/v1/plants?country_code=IND&state_code=IN-RJ&technology=solar&near=26.9,75.8&radius_km=50&limit=500&cursor=...` returns plants matching all given filters. `near` and `radius_km` go together. `limit` is at most 1000; `next_cursor` is null on the last page.

The MCP server exposes the same two calls as tools `get_plant(plant_id)` and `find_plants(...)` with the same arguments and response.

## Response
```json
{
  "contract": "plants/v1",
  "next_cursor": null,
  "plants": [{
    "plant_id": "pl_3f2a9c1b7d4e",
    "source_id": "wri-gppd",
    "source_ref": "IND0000123",
    "name": "Bhadla Solar Park",
    "country_code": "IND",
    "state_code": "IN-RJ",
    "technology": "solar",
    "status": "operating",
    "capacity_ac_mw": 2245.0,
    "capacity_dc_mwp": null,
    "connection": "ists",
    "commissioned_year": 2018,
    "lat": 27.54,
    "lon": 71.91,
    "as_of": "2021-06-02"
  }]
}
```
Field meanings and allowed values are those of the `plants` table in `data/schema/001_base.sql`: `country_code` ISO 3166-1 alpha-3, `state_code` ISO 3166-2 or null, `technology` one of solar, wind, hydro, storage, geothermal, biomass, other, `connection` one of ists, state, distribution or null. Unknown numbers are null, never 0.

## Not in v1
Live estimated output, grid and substation data, and weather. Each gets its own contract when a consumer needs it.
