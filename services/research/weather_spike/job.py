"""Spike: fetch the latest ECMWF IFS open-data run, decode it, write weather factors for the served
plants, and compare the estimate with Energy-Charts (Germany) for the hours already past.
Runs in GitHub Actions (this cloud session cannot reach ECMWF). Writes into --out:

  report.json       run time, steps, decode checks, factor stats, Germany comparison, host checks
  ifs_india.npz     India box subset (6-38N, 68-98E), the test sample for layers/weather
  ifs_germany.npz   Germany box subset (47-55.5N, 5.5-15.5E)
  energy_charts_*.json  raw responses, untouched

    python -m services.research.weather_spike --out spike_weather
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from data.sources import ecmwf_open, gppd
from features.live_output import estimate_from_factors, served_rows, weather_factors
from layers.plants import validate
from layers.weather import load_ifs, save_npz, subset

EC = "https://api.energy-charts.info"
HOSTS = ["https://ctuil.in/", "https://grid-india.in/", "https://report.grid-india.in/", "https://cea.gov.in/",
         "https://cercind.gov.in/", "https://data.gov.in/", "https://merit-india.in/", "https://vidyutpravah.in/"]


def get_json(url: str, save: Path | None = None):
    req = urllib.request.Request(url, headers={"User-Agent": "renewables-globe-spike"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    if save:
        save.write_bytes(body)
    return json.loads(body)


def host_check(url: str) -> str:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 renewables-globe-spike"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return f"HTTP {r.status}"
    except Exception as e:  # noqa: BLE001 - we want the error text in the report
        return f"{type(e).__name__}: {e}"[:200]


def germany_check(plants: pd.DataFrame, run, factors: np.ndarray, out: Path) -> list[dict]:
    now = dt.datetime.now(dt.UTC)
    past = [t for t in run.valid_times()[1:] if t <= now - dt.timedelta(hours=1)]
    if not past:
        return []
    start, end = (past[0] - dt.timedelta(hours=3)).strftime("%Y-%m-%dT%H:%MZ"), past[-1].strftime("%Y-%m-%dT%H:%MZ")
    pp = get_json(f"{EC}/public_power?country=de&start={start}&end={end}", out / "energy_charts_public_power.json")
    inst = get_json(f"{EC}/installed_power?country=de&time_step=yearly&installation_decommission=false",
                    out / "energy_charts_installed_power.json")
    times = np.array(pp["unix_seconds"])
    series = {p["name"]: np.array([np.nan if v is None else v for v in p["data"]], float) for p in pp["production_types"]}
    installed = {p["name"]: next((v for v in reversed(p["data"]) if v is not None), None) for p in inst["production_types"]}
    rows = served_rows(plants)
    de = (rows["country_code"] == "DEU").to_numpy()
    res = []
    for t in past:
        est = estimate_from_factors(plants, t, run.run, run.steps_h, factors)["est_mw"].to_numpy()
        # actuals: mean over the hour ending at t
        m = (times > t.timestamp() - 3600) & (times <= t.timestamp())
        item = {"valid_at": t.isoformat()}
        for tech, names in (("solar", ["Solar"]), ("wind", ["Wind onshore", "Wind offshore"])):
            sel = de & (rows["technology"] == tech).to_numpy()
            cap = rows["capacity_ac_mw"].to_numpy()[sel].sum()
            ours = np.nansum(est[sel])
            act = sum(np.nanmean(series[n][m]) for n in names if n in series and m.any())
            inst_gw = sum((installed.get(n) or 0) for n in names)
            item[tech] = {"our_cf": round(ours / cap, 3) if cap else None, "plants_mw": round(cap),
                          "actual_mw": round(float(act)), "installed_gw": inst_gw,
                          "actual_cf": round(float(act) / (inst_gw * 1000), 3) if inst_gw else None}
        res.append(item)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="spike_weather")
    ap.add_argument("--raw", default="data/raw/ecmwf")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    report: dict = {"hosts": {h: host_check(h) for h in HOSTS}}
    try:
        grib = ecmwf_open.fetch_latest(a.raw)
        run = load_ifs(grib)
        report["run"] = run.run.isoformat()
        report["steps_h"] = run.steps_h.tolist()
        report["grid"] = {"lats": [float(run.lats[0]), float(run.lats[-1]), len(run.lats)],
                          "lons": [float(run.lons[0]), float(run.lons[-1]), len(run.lons)]}
        report["ranges"] = {"ghi_max": float(run.ghi.max()), "ghi_min": float(run.ghi.min()),
                            "t2m_c": [float(run.t2m_c.min()), float(run.t2m_c.max())],
                            "ws100_max": float(run.ws100.max())}
        save_npz(subset(run, 6, 38, 68, 98), out / "ifs_india.npz")
        save_npz(subset(run, 47, 55.5, 5.5, 15.5), out / "ifs_germany.npz")
        gppd.fetch("data/raw/gppd/gppd.csv")
        plants = validate(gppd.load("data/raw/gppd/gppd.csv"))
        f = weather_factors(plants, run)
        report["factors"] = {"rows": int(f.shape[0]), "steps": int(f.shape[1]),
                             "none_share": round(float((f == 255).mean()), 3), "bytes": int(f.nbytes)}
        report["germany"] = germany_check(plants, run, f, out)
    except Exception as e:  # noqa: BLE001
        report["error"] = f"{type(e).__name__}: {e}"
        raise
    finally:
        (out / "report.json").write_text(json.dumps(report, indent=2, default=str))
        print(json.dumps(report, indent=2, default=str)[:4000])


if __name__ == "__main__":
    main()
