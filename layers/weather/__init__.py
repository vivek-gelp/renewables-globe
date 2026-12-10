"""Public entry for layers/weather. Decoding needs xarray + cfgrib (installed in the refresh job only)."""
from .decode import hourly_from_accumulated, normalise_grid


def load_ifs(path):
    from .decode import load_ifs as _l
    return _l(path)


__all__ = ["hourly_from_accumulated", "load_ifs", "normalise_grid"]
