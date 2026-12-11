import csv
import json
from pathlib import Path

import pytest

from data import registry as R

SAMPLES = Path(__file__).parent / "samples"


def rows():
    return R.load()


def test_register_is_valid():
    rs = R.validate(rows())
    assert len(rs) >= 150
    countries = {c for r in rs for c in R.split(r["countries"])} - {"*"}
    assert len(countries) >= 80


def test_known_adapters_keep_their_source_ids():
    by_id = {r["id"]: r for r in rows()}
    assert by_id["wri-gppd"]["source_id"] == "wri-gppd"
    assert by_id["ind-ctuil"]["source_id"] == "ctuil-margin"
    assert by_id["osm-power"]["source_id"] == "osm-power"


def test_every_product_has_sources():
    rs = rows()
    for p in ("globe", "forecast", "ledger"):
        assert R.find(rs, product=p), p


def test_find_country_includes_global_rows():
    ind_grid = {r["id"] for r in R.find(rows(), country="IND", kind="grid")}
    assert {"ind-ctuil", "osm-power"} <= ind_grid
    assert "usa-hifld" not in ind_grid
    direct = {r["id"] for r in R.find(rows(), subdivision="IN-RJ", direct_only=True)}
    assert {"ind-sldc-rj", "ind-rj-serc", "ind-rj-stu", "ind-rj-nodal"} == direct


@pytest.mark.parametrize("change, message", [
    ({"countries": "India"}, "alpha-3"),
    ({"kinds": "plants;stuff"}, "unknown kinds"),
    ({"access": "ftp"}, "access"),
    ({"url": "ftp://x"}, "not a web address"),
    ({"subdivision": "Rajasthan"}, "ISO 3166-2"),
    ({"licence": ""}, "licence is empty"),
    ({"used_by": "billing"}, "unknown used_by"),
])
def test_bad_rows_are_caught(change, message):
    r = dict(rows()[0], **change)
    assert any(message in p for p in R.problems([r]))


def test_duplicate_id_and_url_are_caught():
    r = rows()[0]
    bad = R.problems([r, dict(r)])
    assert any("duplicate id" in p for p in bad) and any("same url" in p for p in bad)


def test_wrong_columns_stop_load(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text("id,name\nx,y\n")
    with pytest.raises(ValueError):
        R.load(p)


def test_served_drops_hidden_countries_and_retired():
    rs = rows()
    extra = [dict(rs[0], id="rus-only", url="https://so-ups.ru/", countries="RUS"),
             dict(rs[0], id="old", url="https://old.example/", status="retired"),
             dict(rs[0], id="mixed", url="https://mixed.example/", countries="RUS;KAZ")]
    leads = [{"url": "https://a.ru", "title": "t", "countries": "RUS", "region": "", "year": "", "licence": "", "tags": "",
              "list_id": "x", "section": ""}]
    doc = R.served(rs + extra, "2026-12-10", leads)
    ids = {s["id"]: s for s in doc["sources"]}
    assert "rus-only" not in ids and "old" not in ids
    assert ids["mixed"]["countries"] == ["KAZ"]
    assert doc["contract"] == "sources/v1" and doc["count"] == len(doc["sources"])
    assert doc["leads"] == [] and doc["lead_count"] == 0
    assert not any("RUS" in s["countries"] for s in doc["sources"])
    json.dumps(doc)  # serialisable


def test_committed_leads_cover_most_countries():
    leads = R.load_leads()
    assert len(leads) > 1000
    assert set(leads[0]) == set(R.LEAD_COLUMNS)
    countries = {c for x in leads for c in R.split(x["countries"])} - {"*"}
    assert len(countries) >= 150
    assert any(x["url"] == "https://iced.niti.gov.in/" and x["countries"] == "IND" for x in leads)


def test_awesome_list_parsing_real_sample():
    md = (SAMPLES / "awesome_grid_mapping.md").read_text(encoding="utf-8")
    leads = R.list_leads(md, "awesome-grid-mapping", R.load_country_names())
    by_url = {x["url"]: x for x in leads}
    kerala = by_url["http://pse.kseb.in/PSEHome/resources/gridnew/index.html"]
    assert kerala["countries"] == "IND" and kerala["region"] == "Kerala" and kerala["year"] == "2024" and kerala["tags"] == "map"
    assert by_url["https://openinframap.org/"]["countries"] == "*"
    assert len({x["url"] for x in leads}) == len(leads)


def test_nested_country_list_parsing():
    md = "### Sources\n- Canada:\n  - Alberta: [AESO](https://aeso.example/)\n- Argentina: [Cammesa](https://cammesa.example/)\n" \
         "- Åland\n  - Wind: [Assoc](https://wind.example/)\n- Benin;Togo [CEB](https://ceb.example/)\n"
    leads = {x["title"]: x for x in R.list_leads(md, "t", R.load_country_names())}
    assert leads["AESO"]["countries"] == "CAN" and leads["AESO"]["region"] == "Alberta"
    assert leads["Cammesa"]["countries"] == "ARG"
    assert leads["Assoc"]["countries"] == "ALA"


def test_outbound_links_become_candidates():
    html = (SAMPLES / "portal_page.html").read_text()
    known = {R.site_key("https://www.entsoe.eu/")}
    cands = R.outbound_candidates(html, "https://portal.example.org/", known, "test")
    urls = [c["url"] for c in cands]
    assert "https://transparency.example-tso.ro/generation" in urls
    assert "https://data.example-regulator.gr/power-plants" in urls
    assert not any("facebook" in u or "entsoe" in u or "news.example" in u for u in urls)
    ro = next(c for c in cands if "example-tso.ro" in c["url"])
    assert ro["countries"] == "ROU"


def test_broken_links_do_not_crash():
    html = '<a href="http://[broken">Transmission data</a><a href="https://grid.example-tso.pl/plants">Power plant register</a>'
    cands = R.outbound_candidates(html, "https://portal.example.org/", set(), "test")
    assert [c["url"] for c in cands] == ["https://grid.example-tso.pl/plants"]


def test_ckan_github_zenodo_candidates():
    ck = R.ckan_candidates(json.loads((SAMPLES / "ckan_search.json").read_text()), "https://energydata.info/api/3/action/package_search",
                           "", set(), set())
    assert ck[0]["countries"] == "KEN"  # from the 'Kenya - ...' title
    assert [c["url"] for c in ck] == ["https://energydata.info/dataset/electricity-transmission-network-kenya",
                                      "https://example-utility.co.ke/data/solar"]
    zn = R.zenodo_candidates(json.loads((SAMPLES / "zenodo_search.json").read_text()), set())
    assert [c["url"] for c in zn] == ["https://zenodo.org/records/1234567"]
    gh = R.github_candidates(json.loads((SAMPLES / "github_search.json").read_text()), set())
    assert gh and all(c["url"].startswith("https://github.com/") for c in gh)


def test_merge_keeps_best_per_site_and_skips_known():
    a = {"url": "https://x.example/a", "title": "", "countries": "", "found_via": "link", "found_on": "", "score": 3, "reason": ""}
    b = dict(a, url="https://x.example/b", score=7)
    c = dict(a, url="https://known.example/", score=9)
    out = R.merge_candidates([[a, c], [b]], {"known.example"})
    assert [o["url"] for o in out] == ["https://x.example/b"]


def test_fingerprint_ignores_digits_scripts_and_tokens():
    assert R.fingerprint(b"Updated 10 Dec 2026") == R.fingerprint(b"Updated 17 Dec 2026")
    a = b'<html><script>var n="a1"</script><input value="Zx9QpL2mN8rT4vW6yB1cD3eF5gH7"><p>Plant list</p></html>'
    b = b'<html><script>var n="b2"</script><input value="Qa8WsE2rT5yU7iO9pA1sD3fG4hJ6"><p>Plant list</p></html>'
    assert R.fingerprint(a) == R.fingerprint(b)
    assert R.fingerprint(b"a") != R.fingerprint(b"b")


def test_country_names_table():
    with open(Path(R.DEFAULT_PATH).parent / "country_names.csv", newline="", encoding="utf-8") as f:
        names = {r["name"]: r["iso3"] for r in csv.DictReader(f)}
    assert names["india"] == "IND" and names["united states"] == "USA" and names["bosnia-herzegovina"] == "BIH"


def test_every_row_has_a_granularity_and_india_states_are_covered():
    rs = rows()
    assert all(r["granularity"] in R.GRANULARITY for r in rs)
    states = {r["subdivision"] for r in rs if r["countries"] == "IND" and r["subdivision"]}
    assert len(states) >= 22


def test_state_query_adds_national_sources_that_reach_state_level():
    rs = rows()
    rj = {r["id"] for r in R.find(rs, subdivision="IN-RJ")}
    assert {"ind-rj-stu", "ind-cea", "osm-power"} <= rj  # own publisher, national state-level, global point data
    assert "ind-iex" not in rj  # national-only market data
    assert "ind-gj-stu" not in rj  # another state's publisher
    county = {r["id"] for r in R.find(rs, country="USA", level="county")}
    assert {"usa-uspvdb", "usa-uswtdb"} <= county and "usa-eia-state" not in county


@pytest.mark.parametrize("change, message", [
    ({"granularity": "street"}, "granularity"),
    ({"ping_template": "https://x.example/?q={town}"}, "unknown placeholder"),
    ({"ping": "https://x.example/?state={state2}"}, "concrete example"),
    ({"countries": "IND", "subdivision": "IN-ZZ"}, "not a current top-level"),
    ({"countries": "IND", "subdivision": "US-TX"}, "is not in countries"),
])
def test_area_rules(change, message):
    r = dict(rows()[0], **change)
    assert any(message in p for p in R.problems([r]))


def test_secret_placeholders_are_allowed_in_pings():
    r = dict(rows()[0], ping="https://x.example/?api_key={EIA_API_KEY}", ping_template="https://x.example/?s={state2}&k={EIA_API_KEY}")
    assert R.problems([r]) == []


def test_reports_are_valid_and_cover_cea_and_every_pdf_source():
    rs, reps = rows(), R.load_reports()
    assert R.report_problems(reps, {r["id"] for r in rs}) == []
    ids = {x["id"] for x in reps}
    assert {"ind-cea-capacity", "ind-cea-transmission", "ind-ctuil-margins"} <= ids
    watched = {x["source"] for x in reps}
    assert all(r["id"] in watched for r in rs if r["access"] == "pdf")
    bad = dict(reps[0], link_pattern="(unclosed", source="nope")
    assert len(R.report_problems([bad], {r["id"] for r in rs})) == 2


def test_report_links_find_new_pdfs():
    html = ('<a href="/wp-content/uploads/2026/11/installed_capacity_Nov.pdf">Nov</a>'
            '<a href="/about">About</a><a href="https://cea.nic.in/x/Oct.xlsx">Oct</a><a href="http://[bad">x</a>')
    links = R.report_links(html, "https://cea.nic.in/installed-capacity-report/?lang=en", r"(?i)\.(pdf|xlsx?)$")
    assert links == ["https://cea.nic.in/wp-content/uploads/2026/11/installed_capacity_Nov.pdf", "https://cea.nic.in/x/Oct.xlsx"]


def test_leads_get_state_codes_from_region_names():
    tagged = R.tag_leads([{"url": "u", "countries": "IND", "region": "Kerala"},
                          {"url": "v", "countries": "IND", "region": "MADHYA PRADESH"},
                          {"url": "w", "countries": "CAN", "region": "Québec"},
                          {"url": "x", "countries": "IND;PAK", "region": "Punjab"}])
    assert [t["subdivision"] for t in tagged] == ["IN-KL", "IN-MP", "CA-QC", ""]


def test_coverage_has_every_country_and_state_and_is_up_to_date():
    cov = R.coverage(rows(), R.load_leads(), R.load_reports(), R.load_local_publishers())
    countries = [c for c in cov if c["level"] == "country"]
    states = [c for c in cov if c["level"] == "state"]
    assert len(countries) >= 240 and len(states) >= 3400
    assert not any(c["country"] == "RUS" for c in cov)
    rj = next(c for c in states if c["subdivision"] == "IN-RJ")
    assert rj["direct"] == 4 and rj["via_national"] > 20 and rj["reports"] > 5
    with open(Path(R.DEFAULT_PATH).parent / "coverage.csv", newline="", encoding="utf-8") as f:
        committed = list(csv.DictReader(f))
    assert committed == [{k: str(v) for k, v in c.items()} for c in cov], \
        "coverage.csv is stale: run python -m services.jobs.scan_sources coverage --out data/registry/coverage.csv"


def test_committed_local_tier_is_below_national_and_well_formed():
    pubs, data = R.load_local_publishers(), R.load_local()
    assert len(pubs) > 300 and len(data) >= len(pubs)
    assert {p["level"] for p in pubs} <= R.LOCAL_LEVELS and {d["level"] for d in data} <= R.LOCAL_LEVELS
    iso3, subs = set(R.countries()), R.subdivisions()
    assert all(p["country"] in iso3 for p in pubs if p["country"]) and not any(p["country"] == "RUS" for p in pubs)
    assert all(subs[p["subdivision"]]["country"] == p["country"] for p in pubs if p["subdivision"])
    assert all(d["url"].startswith("https://") or d["url"].startswith("http://") for d in data)
    assert sum(p["datasets"] for p in pubs) == len(data)
