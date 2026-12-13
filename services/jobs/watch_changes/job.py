"""Job: readiness.json -> changes.json + feed.xml (served), and optional test alert emails (.eml files).

    python -m services.jobs.watch_changes --readiness apps/web/public/data/readiness.json --out apps/web/public/data
    python -m services.jobs.watch_changes ... --test-alerts services/jobs/watch_changes/tests/watchers_sample.json --outbox out/alerts

No mail is sent from here: a sender and sign-in wait on Vivek (docs/decisions/2026-12-13-milestone-5-watch.md).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from features.watch import atom, latest_changes, render_alert, to_eml

SITE_URL = "https://renewables-globe.vercel.app"
TEST_SENDER = "alerts@renewables-globe.invalid"  # .invalid: a test file can never be mailed by mistake


def build(readiness: str, out: str, site_url: str = SITE_URL, min_mw: float = 1.0) -> dict:
    doc = json.loads(Path(readiness).read_text())
    ch = latest_changes(doc, min_mw=min_mw)
    ch["built_at"] = doc.get("built_at")
    ch["source"] = doc.get("source")
    out_dir = Path(out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "changes.json").write_text(json.dumps(ch, separators=(",", ":"), allow_nan=False))
    (out_dir / "feed.xml").write_text(atom(ch, site_url, doc.get("built_at") or f"{ch['latest']}T00:00:00Z"))
    kinds = {}
    for e in ch["events"]:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    return {"latest": ch["latest"], "previous": ch["previous"], "events": len(ch["events"]), "by_kind": kinds,
            "_changes": ch}


def test_alerts(changes: dict, watchers_file: str, outbox: str, site_url: str = SITE_URL) -> list[str]:
    """watchers_file: [{"email": ..., "watch": [substation names]}]. Writes one .eml per watcher with changes."""
    watchers = json.loads(Path(watchers_file).read_text())
    box = Path(outbox)
    box.mkdir(parents=True, exist_ok=True)
    written = []
    for w in watchers:
        msg = render_alert(changes, w["watch"], site_url)
        if msg is None:
            continue
        safe = re.sub(r"[^a-z0-9]+", "_", w["email"].lower()).strip("_")
        path = box / f"{changes['latest']}_{safe}.eml"
        path.write_bytes(to_eml(msg, w["email"], TEST_SENDER))
        written.append(str(path))
    return written


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--readiness", default="apps/web/public/data/readiness.json")
    ap.add_argument("--out", default="apps/web/public/data")
    ap.add_argument("--site", default=SITE_URL)
    ap.add_argument("--min-mw", type=float, default=1.0)
    ap.add_argument("--test-alerts", help="watchers JSON; renders .eml files, sends nothing")
    ap.add_argument("--outbox", default="out/alerts")
    a = ap.parse_args()
    res = build(a.readiness, a.out, a.site, a.min_mw)
    ch = res.pop("_changes")
    if a.test_alerts:
        res["test_alerts"] = test_alerts(ch, a.test_alerts, a.outbox, a.site)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
