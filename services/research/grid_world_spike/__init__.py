"""Entry for services/research/grid_world_spike: fetch the world's 220 kV+ power network from OpenStreetMap, once, in GitHub Actions."""
from .job import drop_hidden, main

__all__ = ["drop_hidden", "main"]
