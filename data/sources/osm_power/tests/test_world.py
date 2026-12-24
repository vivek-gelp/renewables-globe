import gzip
import json
from pathlib import Path

import numpy as np
import pytest

from data.sources.osm_power import REGIONS, load, load_world, pack, write_packed
from data.sources.osm_power.world import WORLD_VOLTAGE_RE, region_query

SAMPLE = Path(__file__).parents[1] / "samples/osm_power_bhadla_20261210.json.gz"


def test_boxes_tile_the_globe_once():
    seen = np.zeros((180, 360), dtype=int)
    for s, w, n, e in REGIONS.values():
        seen[s + 90:n + 90, w + 180:e + 180] += 1
    assert (seen == 1).all()
    assert list(REGIONS)[0].startswith("europe") and "gulf" in list(REGIONS)[:15]


def test_voltage_filter_takes_values_used_outside_india():
    import re

    for ok in ("220000", "110000;220000", "132000; 230000", "287500", "1100000", "380000;110000"):
        assert re.search(WORLD_VOLTAGE_RE, ok), ok
    for no in ("132000", "20000", "219000", "2200000", "medium"):
        assert not re.search(WORLD_VOLTAGE_RE, no), no
    assert "(12,34,34,64)" in region_query(REGIONS["gulf"])


def test_packed_extract_reads_back_as_the_same_network(tmp_path):
    doc = json.loads(gzip.decompress(SAMPLE.read_bytes()))
    a_lines, a_subs, _ = load(SAMPLE)
    lines, subs = pack(doc)
    out = write_packed(lines, subs, {"regions": [{"osm_base": "2026-12-10T17:43:18Z"}], "failed": {}}, tmp_path)
    b_lines, b_subs, meta = load_world(out)
    assert set(b_lines["osm_id"]) == set(a_lines["osm_id"]) and set(b_subs["substation_id"]) == set(a_subs["substation_id"])
    assert set(b_lines["line_id"]) == set(a_lines["line_id"]) and str(b_lines["as_of"].iloc[0]) == "2026-12-10"
    a, b = a_lines.set_index("osm_id"), b_lines.set_index("osm_id")
    for i in b.index:
        for end in (0, -1):
            assert a.loc[i, "coords"][end] == pytest.approx(b.loc[i, "coords"][end], abs=1.1e-5)
    assert out.stat().st_size < SAMPLE.stat().st_size


def test_extract_with_a_missing_box_is_refused(tmp_path):
    out = write_packed({}, {}, {"regions": [], "failed": {"gulf": "timeout"}}, tmp_path)
    with pytest.raises(RuntimeError, match="gulf"):
        load_world(out)


def test_a_cut_off_run_keeps_its_boxes_and_resumes(tmp_path, monkeypatch):
    from data.sources.osm_power import world

    doc = json.loads(gzip.decompress(SAMPLE.read_bytes()))
    half = {**doc, "elements": doc["elements"][:200]}
    asked = []

    def fake(docs, fail=()):
        def fetch_region(name, raw_dir, tries=5):
            asked.append(name)
            if name in fail:
                raise RuntimeError("timeout")
            (raw_dir / f"{name}.json.gz").write_bytes(gzip.compress(json.dumps(docs[name]).encode()))
            return {"region": name, "osm_base": "2026-12-24T15:00:00Z"}
        return fetch_region

    monkeypatch.setattr(world, "REGIONS", {"gulf": (12, 34, 34, 64), "rest": (0, 0, 1, 1)})
    monkeypatch.setattr(world, "fetch_region", fake({"gulf": half, "rest": doc}, fail=("rest",)))
    first = world.fetch_world(tmp_path / "raw", tmp_path / "a")
    with pytest.raises(RuntimeError, match="rest"):
        load_world(first)
    asked.clear()
    monkeypatch.setattr(world, "fetch_region", fake({"gulf": half, "rest": doc}))
    second = world.fetch_world(tmp_path / "raw", tmp_path / "b", resume=first)
    lines, subs, meta = load_world(second)
    assert asked == ["rest"] and meta["failed"] == {} and len(lines) == 380 and len(subs) == 40
