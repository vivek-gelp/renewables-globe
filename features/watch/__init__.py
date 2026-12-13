"""Public entry for features/watch: what changed in the latest CTUIL declaration, as data, an Atom feed
and an alert email (rendered only; sending waits on a sender and sign-in, see docs/decisions)."""
from .alert import render_alert, to_eml
from .changes import latest_changes
from .feed import atom

ENABLED = True

__all__ = ["ENABLED", "atom", "latest_changes", "render_alert", "to_eml"]
