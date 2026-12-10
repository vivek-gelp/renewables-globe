import json
from pathlib import Path

import pytest

from data.sources.energy_charts import parse_installed, parse_public_power

S = Path(__file__).parent.parent / "samples"


def test_public_power_real_sample():
    df = parse_public_power(json.loads((S / "public_power_de_20261210.json").read_text()))
    assert list(df.columns) == ["solar", "wind"]
    assert len(df) == 25 and str(df.index.tz) == "UTC"
    assert (df["wind"] > 10_000).all()          # a windy December day in Germany
    assert df["solar"].max() < 20_000            # winter sun


def test_installed_uses_ac_solar_and_both_winds():
    got = parse_installed(json.loads((S / "installed_power_de_yearly.json").read_text()), 2026)
    assert 60 < got["wind"] < 100 and 50 < got["solar"] < 200


def test_missing_series_fails_loudly():
    with pytest.raises(ValueError):
        parse_public_power({"unix_seconds": [0], "production_types": [{"name": "Solar", "data": [1]}]})
