"""Entry for services/jobs/watch_changes: readiness.json -> changes.json, feed.xml, test alert emails."""
from .job import SITE_URL, build, main, test_alerts

__all__ = ["SITE_URL", "build", "main", "test_alerts"]
