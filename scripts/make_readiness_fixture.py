"""Python reference cases for the browser's readiness rule (apps/web/src/readiness.js statusFor).

    python scripts/make_readiness_fixture.py apps/web/tests/fixtures/readiness_cases.json

CI regenerates the file and fails if it changed, so the two rules cannot drift.
"""
import itertools
import json
import sys

from features.grid_readiness import status_for

cases = []
for margin, queue, bays, days, mw, hour in itertools.product(
        [None, 0.0, 49.0, 50.0, 120.0, 296.0, 2830.0], [None, 0.0, 80.0, 300.0], [None, 0, 3],
        [0, 180, 181], [1.0, 50.0, 250.0], ["solar", "nonsolar"]):
    status, reasons = status_for(margin, queue, bays, days, mw, hour)
    cases.append({"in": [margin, queue, bays, days, mw, hour], "status": status, "reasons": reasons})
out = sys.argv[1] if len(sys.argv) > 1 else "apps/web/tests/fixtures/readiness_cases.json"
with open(out, "w") as f:
    json.dump(cases, f, separators=(",", ":"))
    f.write("\n")
print(f"{len(cases)} cases -> {out}")
