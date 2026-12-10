"""Public entry for data/sources/energy_charts (validation only)."""
from .adapter import SOURCE, fetch_installed_power, fetch_public_power, parse_installed, parse_public_power

SOURCE_ID = SOURCE["source_id"]

__all__ = ["SOURCE", "SOURCE_ID", "fetch_installed_power", "fetch_public_power", "parse_installed", "parse_public_power"]
