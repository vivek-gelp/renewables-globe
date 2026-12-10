"""Energy-Charts (Fraunhofer ISE) public API: actual generation and installed capacity by country.

Used only to check the globe's estimates (daily accuracy check), never served as plant data.
Licence: CC BY 4.0 (https://api.energy-charts.info, "Data license" section). Attribution:
"Energy-Charts.info, Fraunhofer ISE". Reachable from GitHub-hosted runners (checked 10 Dec 2026).
"""
from __future__ import annotations

import datetime as dt
import json
import urllib.request
from pathlib import Path

import pandas as pd

SOURCE = {
    "source_id": "energy-charts",
    "name": "Energy-Charts, Fraunhofer ISE",
    "url": "https://api.energy-charts.info",
    "licence": "CC BY 4.0",
    "attribution": "Energy-Charts.info, Fraunhofer ISE (CC BY 4.0)",
    "commercial_ok": True,
}
BASE = "https://api.energy-charts.info"
# generation series names -> our technology
GENERATION = {"solar": ["Solar"], "wind": ["Wind onshore", "Wind offshore"]}
# installed-capacity series names (GW) -> our technology; Solar AC matches our AC capacities
INSTALLED = {"solar": ["Solar AC"], "wind": ["Wind onshore", "Wind offshore"]}


def _get(url: str, save: Path | None) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "renewables-globe"})
    with urllib.request.urlopen(req, timeout=60) as r:
        body = r.read()
    if save:
        save.parent.mkdir(parents=True, exist_ok=True)
        save.write_bytes(body)  # raw, untouched
    return json.loads(body)


def fetch_public_power(country: str, start: dt.datetime, end: dt.datetime, save: Path | None = None) -> dict:
    fmt = "%Y-%m-%dT%H:%MZ"
    return _get(f"{BASE}/public_power?country={country}&start={start.strftime(fmt)}&end={end.strftime(fmt)}", save)


def fetch_installed_power(country: str, save: Path | None = None) -> dict:
    return _get(f"{BASE}/installed_power?country={country}&time_step=yearly&installation_decommission=false", save)


def parse_public_power(doc: dict) -> pd.DataFrame:
    """MW by technology, indexed by UTC time (15-min for Germany). Missing values stay NaN."""
    idx = pd.to_datetime(doc["unix_seconds"], unit="s", utc=True)
    series = {p["name"]: p["data"] for p in doc["production_types"]}
    out = {}
    for tech, names in GENERATION.items():
        cols = [pd.Series(series[n], index=idx, dtype=float) for n in names if n in series]
        if not cols:
            raise ValueError(f"no {tech} series in Energy-Charts response; names: {sorted(series)}")
        out[tech] = sum(cols)
    return pd.DataFrame(out)


def parse_installed(doc: dict, year: int) -> dict[str, float]:
    """Installed GW by technology for the latest year up to `year` that has a value."""
    years = [int(y) for y in doc["time"]]
    series = {p["name"]: p["data"] for p in doc["production_types"]}
    out = {}
    for tech, names in INSTALLED.items():
        total = 0.0
        for n in names:
            vals = [(y, v) for y, v in zip(years, series.get(n, []), strict=False) if v is not None and y <= year]
            if not vals:
                raise ValueError(f"no installed value for {n} up to {year}")
            total += vals[-1][1]
        out[tech] = total
    return out
