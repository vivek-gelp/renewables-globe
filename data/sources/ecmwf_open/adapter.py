"""ECMWF real-time open data (IFS 0.25 deg) -> raw GRIB files for layers/weather.

Licence: CC BY 4.0 since 1 Oct 2025 (https://www.ecmwf.int/node/29328). Attribution required.
Runs 00/06/12/18 UTC; open data appears ~7-9 h after the run time. We fetch the latest run's
first 48 h, 3-hourly steps (IFS open data has no hourly steps) of: ssrd (surface solar radiation downwards, accumulated J/m2),
2t (2 m temperature, K), 100u / 100v (100 m wind, m/s).

Needs `pip install ecmwf-opendata` (fetch) and `cfgrib` + eccodes (decode, in layers/weather).
Raw files are written untouched to data/raw/ecmwf/<run>/ with a fetch manifest.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

SOURCE = {
    "source_id": "ecmwf-ifs",
    "name": "ECMWF IFS real-time open data",
    "url": "https://www.ecmwf.int/en/forecasts/datasets/open-data",
    "licence": "CC BY 4.0",
    "attribution": "Contains modified ECMWF open data (CC BY 4.0). ECMWF accepts no liability.",
    "commercial_ok": True,
}
PARAMS = ["ssrd", "2t", "100u", "100v"]
STEPS = list(range(0, 49, 3))  # 3-hourly to 48 h; IFS open data is 3-hourly to 144 h


def fetch_latest(out_dir: str | Path, steps: list[int] = STEPS) -> Path:
    from ecmwf.opendata import Client  # imported here so the rest of the repo does not need it

    client = Client(source="ecmwf", model="ifs", resol="0p25")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "ifs.grib2"
    result = client.retrieve(type="fc", param=PARAMS, step=steps, target=str(target))
    run = result.datetime if isinstance(result.datetime, dt.datetime) else dt.datetime.fromisoformat(str(result.datetime))
    run = run.replace(tzinfo=dt.UTC)
    final_dir = out_dir / run.strftime("%Y%m%d%H")
    final_dir.mkdir(exist_ok=True)
    final = final_dir / "ifs.grib2"
    target.replace(final)
    (final_dir / "manifest.json").write_text(json.dumps({
        "source_id": SOURCE["source_id"], "run": run.isoformat(), "params": PARAMS, "steps": steps,
        "urls": list(getattr(result, "urls", []) or []),
        "fetched_at": dt.datetime.now(dt.UTC).isoformat(),
    }, indent=2))
    return final
