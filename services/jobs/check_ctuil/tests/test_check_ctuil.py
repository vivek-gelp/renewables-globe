import json
import shutil
from pathlib import Path

import pytest

from services.jobs.check_ctuil import job as check_ctuil

SAMPLES = Path(__file__).parents[4] / "data/sources/ctuil/samples"


def _setup(tmp_path):
    """A samples folder holding two of the three real declarations, and a page listing all three."""
    samples = tmp_path / "samples"
    samples.mkdir()
    metas = sorted(SAMPLES.glob("*.json"))
    hrefs = []
    for m in metas:
        meta = json.loads(m.read_text())
        if "13082026" in meta["title"]:
            new_pdf = tmp_path / "web" / "Annex-C_Substation wise margins_13082026.pdf"
            new_pdf.parent.mkdir()
            shutil.copyfile(m.with_suffix(".pdf"), new_pdf)
            hrefs.append(new_pdf.as_uri())
        else:
            shutil.copyfile(m, samples / m.name)
            shutil.copyfile(m.with_suffix(".pdf"), samples / m.with_suffix(".pdf").name)
            hrefs.append(meta["url"])
    html = "".join(f'<a href="{h}">x</a>' for h in hrefs) + '<a href="/uploads/assets/notes.pdf">other</a>'
    return samples, html


def test_new_declaration_is_found_checked_and_added(tmp_path):
    samples, html = _setup(tmp_path)
    rep = check_ctuil.check(html, samples, tmp_path / "raw", add=True, allowed=lambda u: True)
    assert rep["listed"] == 3 and rep["known"] == 2
    assert len(rep["new_ok"]) == 1 and not rep["new_failed"]
    new = rep["new_ok"][0]
    assert new["as_of"] == "2026-08-13" and new["checks"]["ok"]
    added = Path(new["added"])
    assert added.exists() and json.loads(added.with_suffix(".json").read_text())["sha256"] == new["sha256"]
    # a second run finds nothing new
    again = check_ctuil.check(html, samples, tmp_path / "raw", add=True, allowed=lambda u: True)
    assert again["new"] == []


def test_a_page_without_annex_c_links_stops(tmp_path):
    with pytest.raises(RuntimeError, match="layout may have changed"):
        check_ctuil.check('<a href="/x/notes.pdf">x</a>', tmp_path, tmp_path / "raw")
