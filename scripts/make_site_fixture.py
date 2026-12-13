"""Python reference cases for the browser's site score (apps/web/src/site.js siteScore).

    python scripts/make_site_fixture.py apps/web/tests/fixtures/site_cases.json

Deterministic (seeded) values on the served quantization grid; CI regenerates the file and fails if it
changed, so the Python and browser rules cannot drift.
"""
import json
import random
import sys

from features.site_score import site_score

rng = random.Random(20261213)
cases = []
weights_sets = [None, {"grid": 10, "ctuil": 0}, {"slope": 0, "low_ground": 6, "land": 1}]
for i in range(600):
    lc = [rng.randint(0, 200) for _ in range(7)]
    tot = sum(lc) or 1
    shares = [round(v / tot * 200) / 200 for v in lc]
    c = {
        "slope_mean_deg": rng.randint(0, 120) / 10, "slope_p90_deg": rng.randint(0, 120) / 4,
        "rel_elev_5km_m": rng.randint(0, 60) / 4,
        "lc_tree": shares[0], "lc_shrub_grass": shares[1], "lc_crop": shares[2], "lc_built": shares[3],
        "lc_bare": shares[4], "lc_water": shares[5], "lc_wetland": shares[6],
        "dist_sub220_km": rng.randint(0, 100) / 2, "dist_ctuil_km": rng.randint(0, 255),
        "ctuil_solar_margin_mw": rng.choice([None, 0.0, 49.0, 50.0, 175.9, 323.9, 2400.0]),
    }
    w = weights_sets[i % 3]
    mw = [50.0, 1.0, 500.0][i % 5 % 3]
    r = site_score(c, w, mw)
    cases.append({"cell": c, "weights": w, "mw": mw, "score": r["score"], "excluded": r["excluded"]})
out = sys.argv[1] if len(sys.argv) > 1 else "apps/web/tests/fixtures/site_cases.json"
with open(out, "w") as f:
    json.dump(cases, f, separators=(",", ":"))
    f.write("\n")
print(f"{len(cases)} cases -> {out}")
