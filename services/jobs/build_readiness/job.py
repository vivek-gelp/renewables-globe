"""Job: CTUIL Annex-C PDFs -> readiness cards for every ISTS RE substation -> served JSON.

    python -m services.jobs.build_readiness --pdfs data/raw/ctuil --out apps/web/public/data

Every PDF must pass its own totals check (sum of rows == printed Total) or the job stops and
publishes nothing. Cards use a 50 MW request by default; the MW input arrives in milestone 4.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
from pathlib import Path

import pandas as pd

from data.sources.ctuil import SOURCE, classify, monthly, parse_pdf
from features.grid_readiness import card, history_key, monthly_points

DEFAULT_MW = 50.0


def _clean(v):
    """NaN -> None recursively, so the served file is strict JSON."""
    if isinstance(v, dict):
        return {k: _clean(x) for k, x in v.items()}
    if isinstance(v, list):
        return [_clean(x) for x in v]
    if isinstance(v, float) and v != v:
        return None
    return v


def load_history(pdf_dir: str | Path) -> tuple[pd.DataFrame, list[dict]]:
    rows, decls = [], []
    for pdf in sorted(Path(pdf_dir).glob("*.pdf")):
        meta_path = pdf.with_suffix(".json")
        meta = json.loads(meta_path.read_text()) if meta_path.exists() else {"title": pdf.name, "url": pdf.name}
        if classify(meta["title"]) != "annex-c":
            continue
        r = parse_pdf(pdf)
        if not r["checks"]["ok"]:
            raise RuntimeError(f"{meta['title']}: totals check failed {r['checks']}; not publishing")
        decls.append({"as_of": r["as_of"].isoformat(), "title": meta["title"], "url": meta["url"],
                      "rows": len(r["rows"]), "total": {k: r["total"].get(k) for k in ("margin_solar_mw", "margin_nonsolar_mw")}})
        for x in r["rows"]:
            rows.append({**x, "as_of": r["as_of"], "url": meta["url"]})
    if not rows:
        raise RuntimeError(f"no Annex-C declarations found in {pdf_dir}")
    return pd.DataFrame(rows), sorted(decls, key=lambda d: d["as_of"])


def _monthly_station_keys(hist: pd.DataFrame, before: dict) -> dict[str, str]:
    """Annex-C card key -> monthly station key, only where the match is sure.

    Exact station keys match. An existing substation ("Jamnagar S/s", key "jamnagar ss") may also take
    a monthly row that names the town alone ("Jamnagar"), but only when no other card is a different
    station of that town (a pooling station "Jamnagar PS") and the monthly files have no "jamnagar ss"
    row. Anything else is left without history rather than merged with another station."""
    last = hist.sort_values("as_of").groupby("key").tail(1)
    keys = {r["key"]: history_key(r["display_name"]) for _, r in last.iterrows()}
    card_stations = set(keys.values())
    out = {}
    for card_key, k in keys.items():
        if k in before:
            out[card_key] = k
        elif k.endswith(" ss"):
            town = k[: -len(" ss")]
            if town in before and town not in card_stations:
                out[card_key] = town
    return out


def build(pdf_dir: str, out: str, today: dt.date | None = None, monthly_path: str | None = None) -> dict:
    hist, decls = load_history(pdf_dir)
    mpath = monthly_path or monthly.CLEANED
    before = monthly_points(monthly.load(mpath))
    today = today or dt.datetime.now(dt.UTC).date()
    latest = hist["as_of"].max()
    cards = []
    # the same substation is sometimes printed with a footnote mark ("Barmer-II*"); bus sections stay apart
    hist["key"] = hist["name"].map(lambda n: re.sub(r"\s+", " ", n.replace("*", "")).strip().lower())
    station_of = _monthly_station_keys(hist, before)
    for _, h in hist.groupby("key", sort=True):
        name = h.sort_values("as_of").iloc[-1]["name"]
        last = h.sort_values("as_of").iloc[-1]
        cards.append({
            "name": name,
            "display_name": last["display_name"].replace("*", "").strip(),
            "footnote": "*" in last["name"],
            "region": last.get("region"),
            "state": last.get("state"),
            "system_identified": bool(last["system_identified"]),
            "in_latest": last["as_of"] == latest,
            "solar": card(h, DEFAULT_MW, "solar", today),
            "nonsolar": card(h, DEFAULT_MW, "nonsolar", today),
            # monthly CTUIL files before the solar / non-solar split (whole station, one margin for any hour)
            "monthly_station": station_of.get(last["key"]),
            "monthly_history": [{k: p[k] for k in ("as_of", "margin_mw", "url", "page")}
                                for p in before.get(station_of.get(last["key"]), [])],
        })
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = {"built_at": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "requested_mw": DEFAULT_MW,
           "source": SOURCE, "declarations": decls, "substations": cards,
           "monthly_totals": monthly.totals(mpath)}
    (out_dir / "readiness.json").write_text(json.dumps(_clean(doc), separators=(",", ":"), default=str, allow_nan=False))
    with_monthly = sum(bool(c["monthly_history"]) for c in cards)
    return {"declarations": len(decls), "substations": len(cards), "latest": latest.isoformat(),
            "monthly_months": len(doc["monthly_totals"]), "cards_with_monthly_history": with_monthly}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdfs", default="data/raw/ctuil")
    ap.add_argument("--out", default="apps/web/public/data")
    a = ap.parse_args()
    print(json.dumps(build(a.pdfs, a.out), indent=2))


if __name__ == "__main__":
    main()
