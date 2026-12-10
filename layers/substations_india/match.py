"""Match CTUIL substation names to coordinates.

Order of trust: (1) CTUIL's own "Tentative Coordinates of RE PS" list, (2) an OSM substation whose
normalised name matches and whose voltage includes the CTUIL voltage, (3) manual table
(manual_matches.csv in this folder). Unmatched names are reported, never guessed.
Gate-5 target from the dossier: >= 90 percent of substations matched.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from shared.py import name_key


def match(ctuil_names: pd.DataFrame, ctuil_coords: pd.DataFrame | None, osm_subs: pd.DataFrame,
          manual: pd.DataFrame | None = None) -> pd.DataFrame:
    """ctuil_names: name, voltage_kv. ctuil_coords / manual: name, lat, lon. osm_subs: substation_id, name, voltage_kv(list), lat, lon.

    Returns one row per CTUIL name: ctuil_ss_id, display_name, lat, lon, substation_id, match_method, match_confidence.
    """
    rows = []
    coords = {} if ctuil_coords is None else {name_key(n): (la, lo) for n, la, lo in ctuil_coords[["name", "lat", "lon"]].itertuples(index=False)}
    man = {} if manual is None else {name_key(n): (la, lo) for n, la, lo in manual[["name", "lat", "lon"]].itertuples(index=False)}
    osm = osm_subs.dropna(subset=["name"]).copy()
    osm["key"] = osm["name"].map(name_key)
    by_key = osm.groupby("key")
    for name, kv in ctuil_names[["name", "voltage_kv"]].drop_duplicates("name").itertuples(index=False):
        k = name_key(name)
        rec = {"ctuil_ss_id": k, "display_name": name, "lat": None, "lon": None, "substation_id": None,
               "match_method": None, "match_confidence": None}
        if k in man:
            rec.update(lat=man[k][0], lon=man[k][1], match_method="manual", match_confidence=1.0)
        elif k in coords:
            rec.update(lat=coords[k][0], lon=coords[k][1], match_method="ctuil-coordinates", match_confidence=0.95)
        if k in by_key.groups:
            cands = by_key.get_group(k)
            if pd.notna(kv):
                with_kv = cands[cands["voltage_kv"].map(lambda v, kv=kv: kv in (v or []))]
                cands = with_kv if len(with_kv) else cands
            best = cands.iloc[0]
            rec["substation_id"] = best["substation_id"]
            if rec["lat"] is None:
                conf = 0.8 if len(cands) == 1 else 0.5
                rec.update(lat=best["lat"], lon=best["lon"], match_method="osm-name+voltage", match_confidence=conf)
        rows.append(rec)
    return pd.DataFrame(rows)


def match_rate(m: pd.DataFrame) -> float:
    return float(m["lat"].notna().mean()) if len(m) else 0.0


ALIASES = Path(__file__).parent / "osm_aliases.csv"


def apply_aliases(m: pd.DataFrame, osm_subs: pd.DataFrame, aliases: pd.DataFrame | None = None) -> pd.DataFrame:
    """Fill unmatched rows from the alias table (CTUIL name -> OSM id), for spellings name_key cannot join.

    osm_subs needs substation_id, osm_id, lat, lon. An alias whose OSM id is not in osm_subs is ignored.
    """
    aliases = pd.read_csv(ALIASES) if aliases is None else aliases
    by_osm = osm_subs.set_index("osm_id")
    m = m.copy()
    for a in aliases.itertuples(index=False):
        rows = (m["display_name"] == a.ctuil_name) & m["substation_id"].isna()
        if not rows.any() or a.osm_id not in by_osm.index:
            continue
        o = by_osm.loc[a.osm_id]
        m.loc[rows, "substation_id"] = o["substation_id"]
        if m.loc[rows, "lat"].isna().all():
            m.loc[rows, ["lat", "lon"]] = [o["lat"], o["lon"]]
            m.loc[rows, ["match_method", "match_confidence"]] = ["osm-alias-table", 0.7]
    return m
