"""Write reference clear-sky estimates from features/live_output for the JS parity test.

    python scripts/make_clearsky_fixture.py apps/web/tests/fixtures/clearsky.json
"""
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd

from features.live_output import estimate

PLANTS = pd.DataFrame({
    "plant_id": ["jaipur", "bhadla", "kurnool", "berlin", "atacama", "sydney", "nunavut"],
    "technology": ["solar"] * 7,
    "capacity_ac_mw": [100.0, 2245.0, 1000.0, 50.0, 300.0, 20.0, 5.0],
    "lat": [26.92, 27.54, 15.68, 52.52, -24.5, -33.87, 70.0],
    "lon": [75.82, 71.91, 78.28, 13.40, -69.25, 151.21, -90.0],
    "country_code": ["IND", "IND", "IND", "DEU", "CHL", "AUS", "CAN"],
})
TIMES = [dt.datetime(2026, m, d, h, tzinfo=dt.UTC) for m, d, h in [(6, 21, 7), (12, 10, 7), (3, 20, 12), (9, 1, 23), (12, 21, 2)]]


def main(out: str):
    rows = []
    for t in TIMES:
        e = estimate(PLANTS, t).set_index("plant_id")["est_mw"]
        for p in PLANTS.itertuples():
            rows.append({"valid_at": t.isoformat(), "lat": p.lat, "lon": p.lon, "cap": p.capacity_ac_mw,
                         "est_mw": round(float(e.get(p.plant_id, 0.0)), 6)})
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(rows, indent=1))
    print(f"{len(rows)} reference rows -> {out}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "apps/web/tests/fixtures/clearsky.json")
