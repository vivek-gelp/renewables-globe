"""Entry for services/research/ctuil_spike: Spike: archive every CTUIL margin PDF linked from the index page and the archive page (monthly files since 2022), parse the Annex-C ones with the"""
from .job import COORDINATES_URL, get, main

__all__ = ["COORDINATES_URL", "get", "main"]
