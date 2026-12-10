"""Stable ids shared by every layer. Same input always gives the same id, so reloads don't churn."""
import hashlib
import re


def stable_id(prefix: str, source_id: str, source_ref: str) -> str:
    h = hashlib.sha1(f"{source_id}:{source_ref}".encode()).hexdigest()[:12]
    return f"{prefix}_{h}"


def plant_id(source_id: str, source_ref: str) -> str:
    return stable_id("pl", source_id, source_ref)


def substation_id(source_id: str, source_ref: str) -> str:
    return stable_id("ss", source_id, source_ref)


_ROMAN = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6"}


def name_key(name: str) -> str:
    """Normalise a substation name so CTUIL, OSM and CEA spellings meet.

    'Bhadla-II PS (PG)' -> 'bhadla-2'; '765/400kV Fatehgarh-III' -> 'fatehgarh-3'.
    """
    s = name.lower()
    s = re.sub(r"\(.*?\)", " ", s)                       # owner tags like (PG), (ISTS)
    s = re.sub(r"\b\d{2,3}\s*/\s*\d{2,3}(\s*/\s*\d{2,3})?\s*kv\b", " ", s)
    s = re.sub(r"\b\d{2,3}\s*kv\b", " ", s)
    s = re.sub(r"\b(pooling station|pooling|substation|sub-station|s/s|ss|ps|gis|ais|new)\b", " ", s)
    s = re.sub(r"[^a-z0-9]+", " ", s).strip()
    parts = [_ROMAN.get(p, p) for p in s.split()]
    return "-".join(parts)
