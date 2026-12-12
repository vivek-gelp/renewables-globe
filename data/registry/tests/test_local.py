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
                                    "orgId": "o1", "owner": "xcel_gis", "region": "US", "url": ""}},
        {"id": "f0", "properties": {"title": "Power_plant", "source": "Teslovychmariana", "owner": "Teslovychmariana"}},
        {"id": "f9", "properties": {"title": "Solar farms", "source": "kkresek_public", "orgId": "o9"}},
        {"id": "f2", "properties": {"title": "Parks", "orgName": "City of X"}},
        {"id": "f3", "properties": {"title": "Wind turbines", "orgName": "Landkreis Aurich", "orgId": "o3", "region": "DE",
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
                     "portal": "socrata", "domain": "x", "datasets": 2, "kinds": "demand;plants",
                     "lon": "", "lat": ""}]


def test_queries_cover_all_plant_types_and_consumption():
    q = " ".join(R.QUERIES)
    for word in ("coal", "nuclear", "hydro", "natural gas", "biomass", "geothermal", "consumption", "generation", "solar", "wind"):
        assert word in q


def test_real_harvest_samples():
    """First 20 results of each platform from the 11 Dec 2026 harvest (GitHub Actions run 48837134319)."""
    import json
    from pathlib import Path
    here = Path(__file__).parent / "samples"
    hub = R.arcgis_hub_rows(json.loads((here / "arcgis_hub.json").read_text()))
    assert hub and all(r["publisher"] and "@" not in r["publisher"] for r in hub)
    assert not any(r["publisher"] in {"Teslovychmariana", "kkresek_public"} for r in hub)  # personal accounts
    us = R.socrata_rows(json.loads((here / "socrata_us.json").read_text()))
    assert us and all(r["kinds"] for r in us)
    eu = R.eu_portal_rows(json.loads((here / "data_europa_eu.json").read_text()))
    assert any(r["level"] == "city" and r["country"] == "ESP" for r in eu)
    assert not R.is_energy("West Coast Fish Facilities") and R.is_energy("Municipal electricity consumption")


def test_ckan_datagouv_ods_rows_and_centre():
    ckan = {"result": {"results": [
        {"name": "solar-permits", "title": "Solar permits", "notes": "Rooftop PV installations",
         "organization": {"title": "City of Boulder, Colorado"}},
        {"name": "fish", "title": "Fish hatchery plants", "organization": {"title": "County of X"}},
        {"name": "strom", "title": "Stromverbrauch der Stadt", "organization": {"title": "Stadt Leipzig"}},
    ]}}
    us = R.ckan_rows(ckan, "catalog.data.gov", "USA")
    assert [r["url"] for r in us] == ["https://catalog.data.gov/dataset/solar-permits",
                                     "https://catalog.data.gov/dataset/strom"]
    assert us[0]["level"] == "city" and us[0]["subdivision"] == "US-CO" and us[0]["portal"] == "ckan:catalog.data.gov"
    fr = R.datagouv_rows({"data": [{"page": "https://www.data.gouv.fr/fr/datasets/conso-elec/",
                                    "title": "Consommation électrique par commune", "organization": {"name": "Ville de Paris"}}]})
    assert fr[0]["country"] == "FRA" and fr[0]["level"] == "city"
    ods = R.ods_rows({"results": [{"dataset_id": "production-solaire@lyon", "metas": {"default": {
        "title": "Production photovoltaïque", "publisher": "Métropole de Lyon", "territory": ["FR"]}}}]})
    assert ods[0]["country"] == "FRA" and ods[0]["level"] == "city"
    assert R.local.centre([[-105.3, 39.9], [-105.2, 40.1]]) == ("-105.2500", "40.0000")
    assert R.local.centre([[-180, -90], [180, 90]]) == ("", "")


def test_datagov_v4_and_swiss_names_and_polygon_extent():
    rows = R.datagov_rows({"results": [
        {"slug": "solar-installs", "title": "Solar installations", "publisher": "Montgomery County, MD",
         "organization": {"organization_type": "County Government"}},
        {"slug": "eia", "title": "Electricity generation", "publisher": "Energy Information Administration",
         "organization": {"organization_type": "Federal Government"}},
    ]})
    assert rows[0]["level"] == "county" and rows[0]["subdivision"] == "US-MD"
    assert rows[0]["url"] == "https://catalog.data.gov/dataset/solar-installs" and rows[1]["level"] == "unknown"
    ch = R.ckan_rows({"result": {"results": [{"name": "pv", "title": {"de": "Photovoltaikanlagen", "en": "Solar plants"},
                                               "organization": {"title": {"de": "Kanton Basel-Landschaft",
                                                                          "en": "Canton of Basel-Country"}}}]}},
                     "opendata.swiss", "CHE")
    assert ch[0]["publisher"] == "Canton of Basel-Country" and ch[0]["level"] == "state"
    poly = {"type": "Polygon", "coordinates": [[[-105.3, 40.1], [-105.2, 40.1], [-105.2, 39.9], [-105.3, 39.9]]]}
    assert R.local.centre(poly) == ("-105.2500", "40.0000")
