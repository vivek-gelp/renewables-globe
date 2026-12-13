"""CI check: every unit folder has a README.md with all required headings."""
import sys
from pathlib import Path

REQUIRED = ["Purpose", "Inputs", "Outputs", "How to run and test", "Depends on", "How it fails", "Data freshness", "Owner and status"]
PARENTS = ["data/sources", "layers", "features", "apps", "apps/web", "apps/web/src", "services", "services/jobs", "services/research", "shared"]
SINGLE = ["data/schema", "data/registry", "infra"]
# sample and fixture folders hold data, not code; their READMEs list provenance only
SKIP = {"tests", "samples", "fixtures", "__pycache__", "node_modules", "dist", "public", "scripts", "api-data"}


def units(root: Path):
    for p in PARENTS:
        for d in sorted((root / p).iterdir()):
            if d.is_dir() and d.name not in SKIP and not d.name.startswith("."):
                yield d
    for s in SINGLE:
        yield root / s


def main(root="."):
    root = Path(root)
    bad = []
    for d in units(root):
        r = d / "README.md"
        if not r.exists():
            bad.append(f"{d}: no README.md")
            continue
        heads = {x[3:].strip() for x in r.read_text().splitlines() if x.startswith("## ")}
        missing = [h for h in REQUIRED if h not in heads]
        if missing:
            bad.append(f"{d}: missing {missing}")
    for b in bad:
        print(b)
    print(f"{'FAIL' if bad else 'OK'}: README check")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
