"""Connection readiness card per India ISTS substation, from the CTUIL margin history.

Inputs (from layers/substations_india): margin rows, one per substation per declaration, each with
as_of, margins, queue, bays and its source URL + page. Output: one card per substation.

Readiness rule v1 (explainable, every input shown on the card):
  green  margin for the asked hour type >= requested MW, and free bays > 0 (or bays unknown)
  amber  margin >= requested MW but the queue under process would consume it, or bays = 0
  red    margin < requested MW
  grey   no declaration in the last 180 days
Trend: MW change per month over the last 12 months (least squares), and months until the margin
reaches zero at that rate ("months_to_full"), only when the trend is falling.
"""
from __future__ import annotations

import datetime as dt

import numpy as np
import pandas as pd

STALE_DAYS = 180


def _val(row: pd.Series, col: str):
    v = row.get(col)
    return None if v is None or pd.isna(v) else v


def _queue_for(row: pd.Series, hour: str) -> float | None:
    col = "under_process_solar_mw" if hour == "solar" else "under_process_nonsolar_total_mw"
    v = _val(row, col)
    if v is None:
        v = _val(row, "under_process_mw")
    return None if v is None else float(v)


def _bays_free(row: pd.Series) -> int | None:
    parts = [_val(row, c) for c in ("bays_free_220", "bays_free_400")]
    if all(p is None for p in parts):
        b = _val(row, "bays_free")
        return None if b is None else int(b)
    return int(sum(p or 0 for p in parts))


def _margin_for(row: pd.Series, hour: str) -> float | None:
    if hour == "solar":
        v = row.get("margin_solar_mw")
    else:
        v = row.get("margin_nonsolar_mw")
    if v is None or pd.isna(v):
        v = row.get("margin_total_mw")
    return None if v is None or pd.isna(v) else float(v)


FLAT_MW_PER_MONTH = 0.5  # slopes smaller than this are "no change", not a trend


def trend_per_month(history: pd.DataFrame, value_col: str = "margin") -> float | None:
    h = history.dropna(subset=[value_col])
    if len(h) < 3:
        return None
    t0 = h["as_of"].min()
    months = np.array([(d - t0).days / 30.44 for d in h["as_of"]])
    if months.max() - months.min() < 2:
        return None
    slope = float(np.polyfit(months, h[value_col].to_numpy(dtype=float), 1)[0])
    return 0.0 if abs(slope) < FLAT_MW_PER_MONTH else slope


def status_for(margin: float | None, queue: float | None, bays: int | None, days_old: int,
               requested_mw: float, hour: str) -> tuple[str, list[str]]:
    """The readiness rule for one substation, hour type and request. apps/web/src/readiness.js has the
    same rule for the MW input in the browser; tests/fixtures/readiness_cases.json keeps them equal."""
    reasons = []
    if days_old > STALE_DAYS:
        status = "grey"
        reasons.append(f"last CTUIL figure is {days_old} days old")
    elif margin is None:
        status = "grey"
        reasons.append("no margin figure in the latest declaration")
    elif margin < requested_mw:
        status = "red"
        reasons.append(f"{hour}-hour margin {margin:.0f} MW is below the {requested_mw:.0f} MW asked")
    else:
        status = "green"
        reasons.append(f"{hour}-hour margin {margin:.0f} MW covers {requested_mw:.0f} MW")
        if bays == 0:
            status = "amber"
            reasons.append("no free bays declared")
        if queue is not None and margin - queue < requested_mw:
            status = "amber"
            reasons.append(f"{queue:.0f} MW under process ahead of you would leave {max(margin - queue, 0):.0f} MW")
    return status, reasons


def card(history: pd.DataFrame, requested_mw: float = 50.0, hour: str = "solar", today: dt.date | None = None) -> dict:
    """history: all declarations for ONE substation (columns: as_of, margin_solar_mw, margin_nonsolar_mw,
    under_process_solar_mw, under_process_nonsolar_total_mw, bays_free_220, bays_free_400, url, page;
    older generic names margin_total_mw, under_process_mw, bays_free are also accepted)."""
    today = today or dt.datetime.now(dt.UTC).date()
    h = history.sort_values("as_of").copy()
    h["margin"] = [_margin_for(r, hour) for _, r in h.iterrows()]
    last = h.iloc[-1]
    since = (today - last["as_of"]).days
    margin = last["margin"]
    queue = _queue_for(last, hour)
    bays = _bays_free(last)

    status, reasons = status_for(margin, queue, bays, since, requested_mw, hour)

    slope = trend_per_month(h[h["as_of"] >= last["as_of"] - dt.timedelta(days=366)])
    months_to_full = None
    if slope is not None and slope < 0 and margin:
        months_to_full = round(margin / -slope, 1)

    return {
        "status": status,
        "reasons": reasons,
        "hour": hour,
        "requested_mw": requested_mw,
        "margin_mw": margin,
        "under_process_mw": queue,
        "bays_free": bays,
        "trend_mw_per_month": None if slope is None else round(slope, 1),
        "months_to_full": months_to_full,
        "as_of": last["as_of"].isoformat(),
        "source_url": last.get("url"),
        "source_page": None if pd.isna(last.get("page")) else int(last.get("page")),
        "history": [{"as_of": r["as_of"].isoformat(), "margin_mw": r["margin"], "url": r.get("url"), "page": r.get("page")}
                    for _, r in h.iterrows()],
    }
