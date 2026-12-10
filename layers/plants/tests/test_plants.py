"""Real sample: 40 rows cut from WRI GPPD v1.3 (CC BY 4.0), see samples/README.md."""
from pathlib import Path

import pandas as pd
import pytest

from data.sources.gppd import adapter as gppd
from layers.plants import PlantValidationError, to_geojson, validate

SAMPLE = Path(__file__).parents[3] / "data/sources/gppd/samples/gppd_sample.csv"


def test_gppd_sample_validates_and_serialises():
    df = validate(gppd.load(SAMPLE))
    assert len(df) > 10 and set(df["technology"]) <= {"solar", "wind", "hydro", "biomass", "geothermal", "storage", "other"}
    gj = to_geojson(df.head(3))
    assert gj["features"][0]["properties"]["source_id"] == "wri-gppd"


def test_validation_stops_on_bad_rows():
    df = gppd.load(SAMPLE)
    bad = pd.concat([df, df.head(1)])
    with pytest.raises(PlantValidationError, match="duplicate"):
        validate(bad)
    bad = df.copy()
    bad.loc[bad.index[0], "lat"] = 123
    with pytest.raises(PlantValidationError, match="coordinates"):
        validate(bad)
