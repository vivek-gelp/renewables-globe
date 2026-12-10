import datetime as dt
import gzip
import json
from pathlib import Path

import pytest

from data.sources.osm_power import check_counts, compact, load, parse, voltages_kv

SAMPLE = Path(__file__).parents[1] / "samples/osm_power_bhadla_20261210.json.gz"


def test_voltages():
    assert voltages_kv("765000;400000;220000") == [765, 400, 220]
    assert voltages_kv("220000;medium") == [220]
    assert voltages_kv(None) == []


def test_load_real_sample_bhadla():
    lines, subs, meta = load(SAMPLE)
    assert meta["osm_base"].startswith("2026-12-10")
    assert len(lines) > 300 and len(subs) > 30
    assert lines["voltage_kv"].min() >= 220 and subs["max_kv"].min() >= 220
    badla2 = subs[subs["name"] == "Badla 2 Powergrid 765kV"].iloc[0]
    assert badla2["voltage_kv"] == [765, 400, 220] and 27 < badla2["lat"] < 28 and 72 < badla2["lon"] < 73
    assert lines["line_id"].is_unique and subs["substation_id"].is_unique
    assert set(lines["source_id"]) == {"osm-power"} and lines["as_of"].iloc[0] == dt.date(2026, 12, 10)
    assert all(len(c) >= 2 for c in lines["coords"])


def test_compact_keeps_what_parse_reads():
    doc = json.loads(gzip.decompress(SAMPLE.read_bytes()))
    a = parse(doc, dt.date(2026, 12, 10))
    b = parse(compact(doc), dt.date(2026, 12, 10))
    assert len(a[0]) == len(b[0]) and len(a[1]) == len(b[1])
    assert a[1]["name"].tolist() == b[1]["name"].tolist()


def test_counts_floor_stops_publishing():
    lines, subs, _ = load(SAMPLE)
    with pytest.raises(RuntimeError, match="not publishing"):
        check_counts(lines, subs)
