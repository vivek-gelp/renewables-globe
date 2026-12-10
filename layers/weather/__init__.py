"""Public entry for layers/weather. Decoding GRIB needs xarray + cfgrib (extra: weather); the rest is numpy."""
from .decode import IfsRun, hourly_from_accumulated, load_npz, normalise_grid, save_npz, subset


def load_ifs(path) -> IfsRun:
    from .decode import load_ifs as _load
    return _load(path)


__all__ = ["IfsRun", "hourly_from_accumulated", "load_ifs", "load_npz", "normalise_grid", "save_npz", "subset"]
