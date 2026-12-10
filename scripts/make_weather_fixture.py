"""Write reference weather-based estimates from features/live_output for the JS parity test.

Uses the real Rajasthan cut of the 10 Dec 2026 06 UTC IFS run (layers/weather/samples).

    python scripts/make_weather_fixture.py apps/web/tests/fixtures/weather.json
"""
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd

from features.live_output import estimate_from_factors, served_rows, weather_factors
from layers.weather import load_npz

SAMPLE = Path("layers/weather/samples/ifs_rajasthan_2026121006.npz")
PLANTS = pd.DataFrame({
    "plant_id": ["bhadla", "jaisalmer_wind", "hydro", "jodhpur", "barmer_wind", "bikaner"],
    "technology": ["solar", "wind", "hydro", "solar", "wind", "solar"],
    "capacity_ac_mw": [2245.0, 300.0, 100.0, 50.0, 150.0, 700.0],
    "lat": [27.54, 26.9, 25.0, 26.3, 25.75, 28.0],
    "lon": [71.91, 70.9, 74.0, 73.0, 71.4, 73.3],
})
HOURS = [1, 2, 3.5, 4, 7, 10, 20, 26, 27, 30, 47, 49]  # hours after the run (49 is outside the window)


def main(out: str):
    run = load_npz(SAMPLE)
    f = weather_factors(PLANTS, run)
    rows = served_rows(PLANTS)
    cases = []
    for h in HOURS:
        t = run.run + dt.timedelta(hours=h)
        est = estimate_from_factors(PLANTS, t, run.run, run.steps_h, f)["est_mw"]
        cases.append({"valid_at": t.isoformat(), "est_mw": [None if pd.isna(v) else round(float(v), 6) for v in est]})
    doc = {
        "weather": {"run": run.run.isoformat(), "steps_h": [int(x) for x in run.steps_h], "rows": int(f.shape[0]),
                    "method": "ecmwf-ifs-v1"},
        "bytes": f.ravel().tolist(),
        "rows": [{"technology": r.technology, "lat": r.lat, "lon": r.lon, "cap": r.capacity_ac_mw} for r in rows.itertuples()],
        "cases": cases,
    }
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(doc, indent=1))
    print(f"{len(cases)} cases x {len(rows)} rows -> {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "apps/web/tests/fixtures/weather.json")
