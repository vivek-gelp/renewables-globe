import datetime as dt
import json

from data.sources.osm_power.adapter import parse, parse_kv


def test_parse_kv():
    assert parse_kv("400000;220000") == [400, 220]
    assert parse_kv("medium") == []


def test_parse_filters_low_voltage(tmp_path):
    els = {"elements": [
        {"type": "way", "id": 1, "tags": {"power": "line", "voltage": "400000"},
         "geometry": [{"lat": 26.0, "lon": 72.0}, {"lat": 26.1, "lon": 72.1}]},
        {"type": "way", "id": 2, "tags": {"power": "line", "voltage": "11000"},
         "geometry": [{"lat": 26.0, "lon": 72.0}, {"lat": 26.1, "lon": 72.1}]},
        {"type": "node", "id": 3, "lat": 27.0, "lon": 71.0, "tags": {"power": "substation", "voltage": "765000;400000", "name": "Bhadla"}},
    ]}
    p = tmp_path / "o.json"
    p.write_text(json.dumps(els))
    lines, subs = parse(p, "IND", dt.date(2026, 12, 10))
    assert len(lines) == 1 and lines[0]["voltage_kv"] == 400
    assert subs[0]["voltage_kv"] == [765, 400] and subs[0]["name"] == "Bhadla"
