import gzip

import pytest

from layers.site_cells import STATES, CellsInvalid, has_cells, load, provenance


def test_tamil_nadu_cells_load_and_pass_checks():
    df = load("tn")
    assert len(df) > 150_000
    assert df["elev_m"].isna().sum() == 0
    p = provenance("tn")
    assert p["report"]["cells"] == len(df)
    assert "CC BY 4.0" in p["sources"]["worldcover"]["licence"]


def test_a_broken_file_stops(tmp_path):
    bad = tmp_path / "cells.csv.gz"
    with gzip.open(bad, "wt") as f:
        f.write("lon,lat\n78,10\n")
    with pytest.raises(CellsInvalid, match="missing columns"):
        load("tn", bad)


@pytest.mark.parametrize("state", [s for s in STATES if has_cells(s)])
def test_every_committed_state_loads_with_its_tile_list(state):
    df = load(state)
    p = provenance(state)
    assert p["report"]["cells"] == len(df)
    assert p["report"]["generated_by"]["actions_run"]
    tiles = p["sources"]["tiles"]  # raw-data rule: every raster tile read, with when
    assert tiles["dem"] and tiles["worldcover"]
    assert all(t["url"].startswith("https://") and t["read_at"] for t in tiles["dem"] + tiles["worldcover"])
