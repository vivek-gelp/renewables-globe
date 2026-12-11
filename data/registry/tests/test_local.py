from data import registry as R


def test_socrata_rows_tag_state_level_and_locality():
    payload = {"results": [
        {"resource": {"name": "Solar Permits Issued", "description": "Rooftop solar installations", "updatedAt": "2026-11-02T00:00:00Z",
                      "attribution": "City of Austin"},
         "metadata": {"domain": "data.austintexas.gov"}, "permalink": "https://data.austintexas.gov/d/abcd-1234"},
        {"resource": {"name": "Electricity consumption by building", "attribution": "Montgomery County, Maryland"},
         "metadata": {"domain": "data.montgomerycountymd.gov"}, "permalink": "https://data.montgomerycountymd.gov/d/wxyz-9876"},
        {"resource": {"name": "Power plants", "attribution": "State of New York"},
         "metadata": {"domain": "data.ny.gov"}, "permalink": "https://data.ny.gov/d/pppp-0000"},
        {"resource": {"name": "Restaurant inspections"}, "metadata": {"domain": "data.ny.gov"}, "permalink": "https://data.ny.gov/d/rrrr"},
    ]}
    rows = {r["url"]: r for r in R.socrata_rows(payload)}
    austin = rows["https://data.austintexas.gov/d/abcd-1234"]
    assert austin["level"] == "city" and austin["locality"] == "Austin" and austin["country"] == "USA"
    assert "plants" in austin["kinds"] and austin["updated"] == "2026-11-02"
    mc = rows["https://data.montgomerycountymd.gov/d/wxyz-9876"]
    assert mc["level"] == "county" and mc["subdivision"] == "US-MD" and "demand" in mc["kinds"]
    ny = rows["https://data.ny.gov/d/pppp-0000"]
    assert ny["subdivision"] == "US-NY" and ny["level"] == "state"
    assert "https://data.ny.gov/d/rrrr" not in rows


def test_arcgis_hub_rows():
    payload = {"features": [
        {"id": "f1", "properties": {"id": "abc123", "title": "Hosting Capacity Map", "orgName": "Xcel Energy utility",
                                    "region": "US", "url": ""}},
        {"id": "f2", "properties": {"title": "Parks", "orgName": "City of X"}},
        {"id": "f3", "properties": {"title": "Wind turbines", "orgName": "Landkreis Aurich", "region": "DE",
                                    "url": "https://opendata-aurich.hub.arcgis.com/datasets/wind"}},
    ]}
    rows = R.arcgis_hub_rows(payload)
    assert [r["url"] for r in rows] == ["https://hub.arcgis.com/datasets/abc123", "https://opendata-aurich.hub.arcgis.com/datasets/wind"]
    assert rows[0]["level"] == "utility" and "grid" in rows[0]["kinds"] and rows[0]["country"] == "USA"
    assert rows[1]["level"] == "county" and rows[1]["country"] == "DEU"


def test_eu_portal_rows():
    payload = {"result": {"results": [
        {"id": "pv-anlagen-muenchen", "title": {"de": "Photovoltaikanlagen in München"}, "publisher": {"name": "Landeshauptstadt München"},
         "country": {"id": "de"}},
        {"id": "x", "title": {"en": "Bus stops"}, "country": {"id": "de"}},
    ]}}
    rows = R.eu_portal_rows(payload)
    assert len(rows) == 1 and rows[0]["country"] == "DEU" and rows[0]["level"] == "city"
    assert rows[0]["url"] == "https://data.europa.eu/data/datasets/pv-anlagen-muenchen"


def test_merge_and_publishers():
    a = {"url": "https://x/d/1", "title": "Solar", "publisher": "City of A", "level": "city", "country": "USA", "subdivision": "US-TX",
         "locality": "A", "portal": "socrata", "domain": "x", "kinds": "plants", "updated": ""}
    b = dict(a, url="https://x/d/2", kinds="demand")
    rows = R.merge_local([[a, b], [dict(a)]])
    assert len(rows) == 2
    pubs = R.publishers(rows)
    assert pubs == [{"country": "USA", "subdivision": "US-TX", "publisher": "City of A", "level": "city", "locality": "A",
                     "portal": "socrata", "domain": "x", "datasets": 2, "kinds": "demand;plants"}]


def test_queries_cover_all_plant_types_and_consumption():
    q = " ".join(R.QUERIES)
    for word in ("coal", "nuclear", "hydro", "natural gas", "biomass", "geothermal", "consumption", "generation", "solar", "wind"):
        assert word in q
