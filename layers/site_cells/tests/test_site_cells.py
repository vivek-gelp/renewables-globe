import gzip

import pytest

from layers.site_cells import CellsInvalid, load, provenance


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
