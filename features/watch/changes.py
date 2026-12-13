"""Changes between the two latest CTUIL declarations, per substation and hour type.

Input is the served readiness document (services/jobs/build_readiness): each substation card holds its
Annex-C history per hour type. A change is one of:
  margin         the margin moved by at least `min_mw` between the previous and the latest declaration
  new            the substation first appears in the latest declaration
  not_in_latest  it was in the previous declaration and is missing from the latest
Every event keeps the latest PDF URL and page (or the previous one for not_in_latest), so an alert can
link straight to the figure.
"""
from __future__ import annotations

HOURS = ("solar", "nonsolar")


def _point(history: list[dict], as_of: str) -> dict | None:
    return next((p for p in history if p.get("as_of") == as_of), None)


def latest_changes(doc: dict, min_mw: float = 1.0) -> dict:
    decls = sorted(d["as_of"] for d in doc.get("declarations", []))
    if len(decls) < 2:
        return {"latest": decls[-1] if decls else None, "previous": None, "events": []}
    latest, previous = decls[-1], decls[-2]
    events = []
    for s in doc.get("substations", []):
        for hour in HOURS:
            c = s.get(hour) or {}
            hist = c.get("history") or []
            now, before = _point(hist, latest), _point(hist, previous)
            base = {"name": s["name"], "display_name": s.get("display_name") or s["name"], "state": s.get("state"),
                    "hour": hour}
            if now and not before:
                if not any(p.get("as_of", "") < latest for p in hist):
                    events.append({**base, "kind": "new", "before_mw": None, "after_mw": now.get("margin_mw"),
                                   "delta_mw": None, "as_of": latest, "url": now.get("url"), "page": now.get("page")})
            elif before and not now:
                events.append({**base, "kind": "not_in_latest", "before_mw": before.get("margin_mw"), "after_mw": None,
                               "delta_mw": None, "as_of": previous, "url": before.get("url"), "page": before.get("page")})
            elif now and before:
                a, b = now.get("margin_mw"), before.get("margin_mw")
                if a is None or b is None:
                    if (a is None) != (b is None):
                        events.append({**base, "kind": "margin", "before_mw": b, "after_mw": a, "delta_mw": None,
                                       "as_of": latest, "url": now.get("url"), "page": now.get("page")})
                    continue
                if abs(a - b) >= min_mw:
                    events.append({**base, "kind": "margin", "before_mw": b, "after_mw": a, "delta_mw": round(a - b, 1),
                                   "as_of": latest, "url": now.get("url"), "page": now.get("page")})
    order = {"margin": 0, "new": 1, "not_in_latest": 2}
    events.sort(key=lambda e: (order[e["kind"]], -(abs(e["delta_mw"] or 0)), e["display_name"], e["hour"]))
    return {"latest": latest, "previous": previous, "min_mw": min_mw, "events": events}
