"""Margin history before the solar / non-solar split: CTUIL's monthly RE SS files (Dec 2023 to Aug 2025),
matched to the stations of the current Annex-C declarations.

The monthly files name stations differently ("Bhadla Complex (Bhadla-IV)", "Khavda I PS (Sec I)",
"Kallam PS (Ph-I)") and give one margin per whole station, while Annex-C splits some stations into bus
sections. So `history_key` reduces a name to the station: complex wrappers, parenthesised qualifiers
(phase, section, potential, kV) and words like PS / GIS are dropped. PG / S/s / SS (an existing
substation) and "(New)" are kept, because a town can have an existing substation and a new pooling
station that CTUIL lists separately (Solapur, Parli). Rows of one month with the
same key are summed (Ph-I + Ph-II). Every point keeps its PDF URL and page; a bus-section card shows
the whole station's monthly figure, labelled so.
"""
from __future__ import annotations

import re

ROMAN = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6"}
SPELLINGS = [("kadappa", "kadapa"), ("ananthapuram", "anantapur"), ("khvada", "khavda")]


def history_key(name: str) -> str:
    s = (name or "").lower().replace("*", "")
    s = re.sub(r"^\(([^)]*?)\s+complex\)\s*", "", s)              # "(Barmer Complex) Barmer-I"
    s = re.sub(r"^[^()]*?\s+complex\s*\(([^)]*)\)", r"\1", s)        # "Bhadla Complex (Bhadla-IV)"
    s = re.sub(r"^[^()]*?\s+complex\s+", "", s)                      # "Ramgarh Complex Ramgarh-II"
    s = re.sub(r"\(\s*new\s*\)", " new ", s)                         # "Parli (New)" is a different station
    s = re.sub(r"\([^)]*\)", " ", s)                                 # qualifiers: phase, section, GW, kV
    for a, b in SPELLINGS:
        s = s.replace(a, b)
    s = re.sub(r"\bkhavda[\s-]+(i{1,3}|iv|v|vi)\b", lambda m: f"kps {ROMAN[m.group(1)]}", s)
    # An existing substation (PG, S/s, SS) and a pooling station of the same town are different stations.
    s = re.sub(r"\b(pg|s/s|ss|substation|sub-station)\b(\s+(pg|s/s|ss))*", " ss ", s)
    s = re.sub(r"\b(ps|pooling station|gis|ists|sec[\w-]*)\b", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    s = re.sub(r"\b(\d)\b", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def monthly_points(rows: list[dict]) -> dict[str, list[dict]]:
    """Cleaned monthly rows -> {history_key: [{as_of, margin_mw, url, page, kind}]}, one point per month.
    A complex row is skipped when its parts are listed (the parts carry the figures)."""
    parents = {(r["as_of"], r["parent"]) for r in rows if r.get("level") == "part" and r.get("parent")}
    acc: dict[tuple[str, str], dict] = {}
    for r in rows:
        if r.get("level") == "station" and (r["as_of"], r["name"]) in parents:
            continue
        k = history_key(r["display_name"])
        if not k:
            continue
        p = acc.setdefault((k, r["as_of"]), {"as_of": r["as_of"], "margin_mw": 0.0, "url": r["url"], "page": r["page"],
                                              "kind": "monthly, whole station, any hour", "rows": []})
        p["margin_mw"] += float(r["margin_mw"] or 0)
        p["rows"].append(r["display_name"])
    out: dict[str, list[dict]] = {}
    for (k, _), p in sorted(acc.items(), key=lambda x: x[0][1]):
        out.setdefault(k, []).append(p)
    return out
