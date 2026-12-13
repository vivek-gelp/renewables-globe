import datetime as dt
import json
import xml.etree.ElementTree as ET
from email import message_from_bytes
from pathlib import Path

from services.jobs.build_readiness import job as build_readiness
from services.jobs.watch_changes import job as watch_changes

ROOT = Path(__file__).parents[4]


def test_real_declarations_give_changes_feed_and_a_test_alert(tmp_path):
    build_readiness.build(str(ROOT / "data/sources/ctuil/samples"), str(tmp_path), today=dt.date(2026, 12, 10))
    res = watch_changes.build(str(tmp_path / "readiness.json"), str(tmp_path), site_url="https://example.test")
    ch = res.pop("_changes")
    assert (res["latest"], res["previous"]) == ("2026-11-16", "2026-10-01")
    assert res["events"] > 20 and set(res["by_kind"]) <= {"margin", "new", "not_in_latest"}
    served = json.loads((tmp_path / "changes.json").read_text())
    assert served["events"] == ch["events"]
    assert all(e["url"].startswith("https://ctuil.in/") for e in served["events"])
    b2 = next(e for e in served["events"] if e["name"] == "Bhadla-II" and e["hour"] == "nonsolar")
    assert (b2["before_mw"], b2["after_mw"]) == (2542.0, 984.0)
    ET.fromstring((tmp_path / "feed.xml").read_text())

    written = watch_changes.test_alerts(ch, str(Path(__file__).parent / "watchers_sample.json"), str(tmp_path / "box"),
                                        "https://example.test")
    assert len(written) == 1                                  # the quiet watcher gets nothing
    eml = message_from_bytes(Path(written[0]).read_bytes())
    assert eml["To"] == "solar-developer@example.test" and eml["From"].endswith(".invalid")
    body = eml.get_payload(decode=True).decode()
    assert "Bhadla-II" in body and "from 2,542 MW to 984 MW" in body
    assert "https://example.test/?ss=Bhadla-II" in body
