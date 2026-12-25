import json
import shutil

import pytest

from data.sources import osm_power
from layers.grid import EXCLUSIONS
from services.jobs.build_grid_world import build, country_codes, prepare
from services.jobs.build_grid_world import job as world_job
from shared.py import encode_line


def row(i, pts, volt="400000", kind="line"):
    return [i, kind, volt, None, None, None, None, encode_line(pts)]


LINES = {r[0]: r for r in [
    row("w1", [[8.0, 50.0], [9.0, 50.2]]),                             # Germany
    row("w2", [[54.4, 24.4], [55.3, 25.2]], "220000;132000"),          # UAE
    row("w3", [[4.0, 55.0], [6.0, 57.0]], "525000", "cable"),          # North Sea cable
    row("w4", [[77.2, 28.6], [77.6, 28.2]]),                           # Delhi: India's own layer draws it
    row("w5", [[73.0, 31.0], [76.0, 31.0]], "500000"),                 # Pakistan into India: cut at the outline
    row("w6", [[27.5, 61.0], [31.0, 60.5]], "330000"),                 # Finland into Russia: cut at the outline
    row("w7", [[131.9, 43.05], [131.95, 43.0]], "220000"),             # Vladivostok's coast, outside the coarse outline
    row("w247469155", [[73.64, 33.14], [73.2, 33.5]], "220000"),       # Mangla to Rawat, hidden by the India layer
]}
SUBS = {r[0]: r for r in [["w11", "400000", "Frankfurt", None, 50.1, 8.6], ["w12", "400000", "Delhi", None, 28.6, 77.2],
                          ["w13", "330000", "Moscow", None, 55.7, 37.6], ["w14", "220000", "Aksai Chin", None, 35.3, 79.4], ["w15", "400000", "Kudankulam", None, 8.168, 77.712]]}


@pytest.fixture
def extract(tmp_path):
    osm_power.write_packed(LINES, SUBS, {"regions": [{"osm_base": "2026-12-24T15:00:00Z"}], "failed": {}}, tmp_path)
    return tmp_path


def test_india_russia_and_the_hidden_list_are_cut(extract):
    lines, subs, _ = osm_power.load_world(next(extract.glob("*.jsonl.gz")))
    lines, subs, report = prepare(lines, subs)
    world_job.check_borders(lines, subs)
    assert set(lines["osm_id"]) == {"w1", "w2", "w3", "w5", "w6"}
    assert subs["osm_id"].tolist() == ["w11", "w15"]  # not Delhi, Moscow or Aksai Chin; Kudankulam is on neither layer without this one
    by_id = lines.set_index("osm_id")["coords"]
    assert by_id["w5"][0] == [73.0, 31.0] and by_id["w5"][-1][0] < 75.0
    assert by_id["w6"][0] == [27.5, 61.0] and by_id["w6"][-1][0] < 30.0
    assert report["cut"]["IND"]["removed"] == 1 and report["cut"]["RUS"]["cut"] == 1


def test_everything_the_india_layer_hides_stays_hidden():
    import pandas as pd

    _, hidden = world_job.india_ids()
    assert set(pd.read_csv(EXCLUSIONS)["osm_id"]) <= hidden


def test_border_check_stops_the_job(extract):
    lines, subs, _ = osm_power.load_world(next(extract.glob("*.jsonl.gz")))
    with pytest.raises(RuntimeError, match="not publishing"):
        world_job.check_borders(lines, subs)


def test_country_codes_use_the_india_view():
    assert country_codes([28.6, 35.3, 35.9, 24.45, 0.0], [77.2, 79.4, 74.3, 54.38, -30.0]).tolist() == ["IND", "IND", "IND", "ARE", ""]


@pytest.mark.skipif(not shutil.which("tippecanoe"), reason="tippecanoe is only needed to refresh the tiles")
def test_tiles_are_built_with_their_meta(extract, tmp_path):
    doc = build(str(extract), str(tmp_path / "out"), min_lines=1, min_subs=1)
    f = tmp_path / "out" / doc["tiles"]["file"]
    assert f.read_bytes()[:7] == b"PMTiles" and f.stat().st_size == doc["tiles"]["bytes"]
    assert doc["lines"] == 5 and doc["cables"] == 1 and doc["as_of"] == "2026-12-24"
    assert json.loads((tmp_path / "out/grid_world_meta.json").read_text())["countries"]["ARE"]["220-329"] > 50


def test_publish_copies_only_tiles_that_match_their_hash(tmp_path):
    import hashlib

    src = tmp_path / "src"
    src.mkdir()
    (src / "grid_world_1.pmtiles").write_bytes(b"PMTiles-sample")
    meta = {"lines": 1, "countries": {}, "report": {}, "extract": {},
            "tiles": {"file": "grid_world_1.pmtiles", "sha256": hashlib.sha256(b"PMTiles-sample").hexdigest()}}
    (src / "grid_world_meta.json").write_text(json.dumps(meta))
    out = tmp_path / "out"
    out.mkdir()
    (out / "grid_world_0.pmtiles").write_bytes(b"old")
    world_job.publish(str(out), src)
    assert sorted(p.name for p in out.iterdir()) == ["grid_world_1.pmtiles", "grid_world_meta.json"]
    assert set(json.loads((out / "grid_world_meta.json").read_text())) == {"lines", "tiles"}
    (src / "grid_world_1.pmtiles").write_bytes(b"changed")
    with pytest.raises(RuntimeError, match="sha256"):
        world_job.publish(str(out), src)


def test_country_count_leaves_out_india_and_clipped_corners():
    r = {"220-329": 0, "330-599": 0, "600+": 0, "substations": 0}
    assert world_job.with_grid({"DEU": {**r, "330-599": 900}, "SGP": {**r, "substations": 8}, "LIE": {**r, "330-599": 7},
                                "IND": {**r, "330-599": 232}}) == 2
