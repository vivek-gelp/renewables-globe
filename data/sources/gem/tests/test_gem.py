"""Tests on a real 138-unit cut of GEM GIPT September 2026 (samples/), plus the committed extract."""
from pathlib import Path

import pandas as pd
import pytest

from data.sources.gem import CLEANED, MANIFEST, check_counts, extract, load

S = Path(__file__).parents[1] / "samples"


@pytest.fixture(scope="module")
def sample():
    units = pd.read_csv(S / "gipt_2026-09_units_sample.csv")
    c = pd.read_csv(S / "gipt_2026-09_countries_sample.csv")
    iso3 = dict(zip(c["GEM Standard Country Name/Area"], c["ISO-alpha3 Code"], strict=False))
    return units, extract(units, iso3)


def test_noncommercial_transitionzero_rows_never_pass(sample):
    units, (rows, counts) = sample
    tz_locs = set(units.loc[units["Other IDs (unit/phase)"].astype(str).str.contains("TZ"), "GEM location ID"])
    assert counts["dropped_noncommercial_units"] >= 15
    clean_locs = set(units.loc[~units["Other IDs (unit/phase)"].astype(str).str.contains("TZ"), "GEM location ID"])
    assert not (set(rows["source_ref"]) & (tz_locs - clean_locs))


def test_only_operating_renewables(sample):
    units, (rows, _) = sample
    allowed = set(units.loc[units["Status"].eq("operating") & units["Type"].isin(
        ["utility-scale solar", "wind", "hydropower", "bioenergy", "geothermal"]), "GEM location ID"])
    assert set(rows["source_ref"]) <= allowed
    assert set(rows["technology"]) <= {"solar", "wind", "hydro", "storage", "biomass", "geothermal"}


def test_units_sum_per_location_and_dc_is_converted(sample):
    _, (rows, _) = sample
    r = rows.set_index("source_ref")
    assert r.loc["L100000800375", "capacity_ac_mw"] == 140.0          # Bhadla (Charisma): 2 x 70 MWac
    assert r.loc["L100000800492", "capacity_dc_mwp"] == 262.0          # Bhadla (Azure) rated 262 MWp
    assert r.loc["L100000800492", "capacity_ac_mw"] == pytest.approx(262 / 1.25)
    assert r.loc["L100000800375", "state_code"] == "IN-RJ"
    assert (rows.loc[rows["country_code"] != "IND", "state_code"].isna()).all()
    assert r.loc["L100000900026", "capacity_ac_mw"] > 0                # multi-unit wind location


def test_pumped_storage_is_storage(sample):
    _, (rows, _) = sample
    assert (rows["technology"] == "storage").sum() >= 1


def test_count_floor_stops_a_partial_release(sample):
    _, (_, counts) = sample
    with pytest.raises(ValueError, match="not writing"):
        check_counts(counts)


def test_committed_extract_loads_and_validates():
    plants = load(CLEANED)  # layers/plants validation runs in services/jobs tests (tier order)
    assert plants[["lat", "lon", "capacity_ac_mw"]].notna().all().all()
    assert len(plants) > 80_000
    assert plants["source_id"].eq("gem-gipt").all() and plants["plant_id"].is_unique
    import json
    m = json.loads(MANIFEST.read_text())
    assert m["counts"]["plants_out"] == len(plants) and m["counts"]["dropped_noncommercial_units"] > 0


def test_load_locations_keeps_location_accuracy():
    from data.sources import gem
    d = gem.load_locations()
    assert {"lon", "lat", "state_code", "location_accuracy"} <= set(d.columns)
    tn = d[(d["state_code"] == "IN-TN") & d["technology"].str.contains("solar", case=False)]
    assert set(tn["location_accuracy"]) <= {"exact", "approximate"} and (tn["location_accuracy"] == "exact").sum() >= 50
