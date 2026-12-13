"""Entry for services/jobs/check_ctuil: find new CTUIL Annex-C declarations, download and check them."""
from .job import check, known_urls, main

__all__ = ["check", "known_urls", "main"]
