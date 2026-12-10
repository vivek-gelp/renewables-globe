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
    assert {r["id"] for r in R.find(rows(), subdivision="IN-RJ")} == {"ind-sldc-rj"}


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
