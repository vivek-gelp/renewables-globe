import xml.etree.ElementTree as ET
from email import message_from_bytes

from features.watch import atom, latest_changes, render_alert, to_eml


def _card(name, solar, nonsolar=None):
    def hist(pts):
        return {"history": [{"as_of": a, "margin_mw": m, "url": f"https://ctuil.in/{a}.pdf", "page": 2} for a, m in pts]}
    return {"name": name, "display_name": name, "state": "Rajasthan", "solar": hist(solar), "nonsolar": hist(nonsolar or [])}


DOC = {
    "declarations": [{"as_of": "2026-10-01"}, {"as_of": "2026-08-13"}, {"as_of": "2026-11-16"}],
    "substations": [
        _card("Bhadla-II", [("2026-08-13", 500), ("2026-10-01", 300), ("2026-11-16", 0)]),
        _card("Steady PS", [("2026-10-01", 300), ("2026-11-16", 300.4)]),
        _card("Fresh PS", [("2026-11-16", 1200)]),
        _card("Gone PS", [("2026-08-13", 80), ("2026-10-01", 50)]),
        _card("Gap PS", [("2026-08-13", 80), ("2026-11-16", 90)]),
        _card("Odd <&> PS", [("2026-10-01", 10), ("2026-11-16", 60)]),
    ],
}


def test_changes_compare_the_two_latest_declarations():
    ch = latest_changes(DOC)
    assert (ch["latest"], ch["previous"]) == ("2026-11-16", "2026-10-01")
    got = {(e["name"], e["kind"]): e for e in ch["events"]}
    assert got[("Bhadla-II", "margin")]["delta_mw"] == -300
    assert got[("Bhadla-II", "margin")]["url"] == "https://ctuil.in/2026-11-16.pdf"
    assert got[("Fresh PS", "new")]["after_mw"] == 1200
    assert got[("Gone PS", "not_in_latest")]["before_mw"] == 50
    assert ("Steady PS", "margin") not in got            # under 1 MW is not a change
    # skipped the previous declaration but listed earlier: not "new", and no fake delta
    assert not any(e["name"] == "Gap PS" for e in ch["events"])
    assert ch["events"][0]["name"] == "Bhadla-II"         # biggest move first


def test_one_declaration_gives_no_changes():
    doc = {"declarations": [{"as_of": "2026-08-13"}], "substations": DOC["substations"]}
    assert latest_changes(doc)["events"] == []


def test_feed_is_valid_atom_and_escaped():
    xml = atom(latest_changes(DOC), "https://example.test/", "2026-12-13T00:00:00Z")
    root = ET.fromstring(xml)
    ns = {"a": "http://www.w3.org/2005/Atom"}
    entries = root.findall("a:entry", ns)
    assert len(entries) == 4
    titles = [e.find("a:title", ns).text for e in entries]
    assert titles[0].startswith("Bhadla-II: Margin in solar hours fell from 300 MW to 0 MW")
    assert any(t.startswith("Odd <&> PS") for t in titles)
    link = entries[0].find("a:link", ns).get("href")
    assert link == "https://example.test/?ss=Bhadla-II"


def test_alert_only_for_watched_substations():
    ch = latest_changes(DOC)
    assert render_alert(ch, ["Steady PS"], "https://example.test") is None
    one = render_alert(ch, ["Bhadla-II"], "https://example.test")
    assert one["subject"] == "CTUIL margins changed at Bhadla-II"
    assert "fell from 300 MW to 0 MW" in one["text"] and "page 2" in one["text"]
    two = render_alert(ch, ["Bhadla-II", "Fresh PS", "Steady PS"], "https://example.test")
    assert two["subject"] == "CTUIL margins changed at 2 substations you watch"
    eml = message_from_bytes(to_eml(two, "watcher@example.test", "alerts@example.test"))
    assert eml["Subject"] == two["subject"] and "Fresh PS" in eml.get_payload(decode=True).decode()
