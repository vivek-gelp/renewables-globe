"""Job: daily accuracy check of the live estimate against public actuals (milestone 2 measure:
country totals within 30%). Germany only for now: Energy-Charts gives 15-min actuals and installed
capacity. India waits for a source reachable from the runners (Grid-India refuses GitHub-hosted
runners, checked 10 Dec 2026).

Capacity factors are compared, not MW: GPPD (2021) lists only part of each country's plants, so
our MW total is far below the national one while the weather signal (capacity factor) is comparable.

    python -m services.jobs.check_accuracy --log checks/accuracy.csv [--weather auto|<npz>] [--raw-out DIR]

Appends one row per past forecast hour and technology. Exit code 0 even when the error is large;
the log and the step summary are the output.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd

from data.sources import energy_charts, gppd
from features.live_output import estimate_from_factors, served_rows, weather_factors
from layers.plants import validate
from services.jobs.build_globe import HIDDEN_COUNTRIES, load_weather

CHECKS = {"DEU": "de"}
TOLERANCE = 0.30


def compare(plants: pd.DataFrame, run, actual: pd.DataFrame, installed_gw: dict, country: str,
            now: dt.datetime) -> list[dict]:
    f = weather_factors(plants, run)
    rows = served_rows(plants)
    in_country = (rows["country_code"] == country).to_numpy()
    out = []
    for t in run.valid_times()[1:]:
        if t > now - dt.timedelta(hours=1):
            break
        est = estimate_from_factors(plants, t, run.run, run.steps_h, f)["est_mw"].to_numpy()
        hour = actual[(actual.index > t - dt.timedelta(hours=1)) & (actual.index <= t)]
        for tech in ("solar", "wind"):
            sel = in_country & (rows["technology"] == tech).to_numpy()
            cap = rows["capacity_ac_mw"].to_numpy()[sel].sum()
            if not cap or hour.empty or not installed_gw.get(tech):
                continue
            ours = float(np.nansum(est[sel]) / cap)
            theirs = float(hour[tech].mean() / (installed_gw[tech] * 1000))
            err = (ours - theirs) / theirs if theirs > 0.02 else None  # relative error is meaningless near zero
            out.append({"run": run.run.isoformat(), "valid_at": t.isoformat(), "country": country, "technology": tech,
                        "our_cf": round(ours, 4), "actual_cf": round(theirs, 4),
                        "rel_error": None if err is None else round(err, 3),
                        "within_tolerance": None if err is None else abs(err) <= TOLERANCE})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default="checks/accuracy.csv")
    ap.add_argument("--weather", default="auto")
    ap.add_argument("--gppd", default="data/raw/gppd/gppd.csv")
    ap.add_argument("--raw-out", default="data/raw/energy_charts")
    a = ap.parse_args()
    now = dt.datetime.now(dt.UTC)
    gppd.fetch(a.gppd)
    plants = validate(gppd.load(a.gppd))
    plants = plants[~plants["country_code"].isin(HIDDEN_COUNTRIES)].reset_index(drop=True)
    run = load_weather(a.weather)
    rows = []
    for iso3, ec in CHECKS.items():
        start = run.run - dt.timedelta(hours=1)
        stamp = now.strftime("%Y%m%dT%H%M")
        raw = Path(a.raw_out)
        actual = energy_charts.parse_public_power(
            energy_charts.fetch_public_power(ec, start, now, raw / f"public_power_{ec}_{stamp}.json"))
        inst = energy_charts.parse_installed(
            energy_charts.fetch_installed_power(ec, raw / f"installed_power_{ec}_{stamp}.json"), now.year)
        rows += compare(plants, run, actual, inst, iso3, now)
    log = Path(a.log)
    log.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(log, mode="a", header=not log.exists(), index=False)
    print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()
