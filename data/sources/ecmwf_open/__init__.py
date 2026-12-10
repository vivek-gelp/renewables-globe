"""Public entry for data/sources/ecmwf_open. Fetching needs `ecmwf-opendata` (extra: weather)."""
from .adapter import PARAMS, SOURCE, STEPS, fetch_latest

SOURCE_ID = SOURCE["source_id"]

__all__ = ["PARAMS", "SOURCE", "SOURCE_ID", "STEPS", "fetch_latest"]
