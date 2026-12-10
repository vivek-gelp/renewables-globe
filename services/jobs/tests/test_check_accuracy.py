import datetime as dt
import json
from pathlib import Path

import pandas as pd

from data.sources.energy_charts import parse_installed, parse_public_power
from layers.weather import load_npz
from services.jobs.check_accuracy import compare

ROOT = Path(__file__).parents[3]


def test_compare_on_real_samples():
    """Real IFS cut (Rajasthan box) and real Energy-Charts Germany responses: checks the mechanics
    (hours in the past only, CF maths), not the accuracy, since the plants sit outside the sample box."""
    run = load_npz(ROOT / "layers/weather/samples/ifs_rajasthan_2026121006.npz")
    ec = ROOT / "data/sources/energy_charts/samples"
    actual = parse_public_power(json.loads((ec / "public_power_de_20261210.json").read_text()))
    inst = parse_installed(json.loads((ec / "installed_power_de_yearly.json").read_text()), 2026)
    plants = pd.DataFrame({"plant_id": ["a", "b"], "technology": ["solar", "wind"], "capacity_ac_mw": [10.0, 20.0],
                           "lat": [27.0, 27.5], "lon": [72.0, 72.5], "country_code": ["DEU", "DEU"]})
    rows = compare(plants, run, actual, inst, "DEU", now=dt.datetime(2026, 12, 10, 13, 5, tzinfo=dt.UTC))
    assert {r["valid_at"] for r in rows} == {"2026-12-10T09:00:00+00:00", "2026-12-10T12:00:00+00:00"}
    wind = [r for r in rows if r["technology"] == "wind"]
    assert all(0.3 < r["actual_cf"] < 0.5 for r in wind)  # 30.8 and 35.6 GW of 84.4 GW installed
