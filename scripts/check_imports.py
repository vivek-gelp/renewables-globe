"""CI check for the folder rules in CLAUDE.md:

1. Dependencies run one way: shared <- data/sources <- layers <- features <- services. A folder never
   imports from a tier above it (a layer importing a feature fails).
2. Other folders are imported only through their entry file: `from layers.plants import validate` is
   fine, `from layers.plants.model import validate` from outside layers/plants fails.
Tests inside a folder may import that folder's own internals.
"""
import ast
import sys
from pathlib import Path

TIERS = {"shared": 0, "data": 1, "layers": 2, "features": 3, "services": 4}


def unit_of(parts: tuple[str, ...]) -> tuple[str, ...]:
    """('data','sources','gppd','adapter') -> ('data','sources','gppd'); ('layers','plants','model') -> ('layers','plants')."""
    if parts[:2] == ("data", "sources"):
        return parts[:3]
    if parts[0] == "shared":
        return parts[:2]
    if parts[:2] in (("services", "jobs"), ("services", "research")):
        return parts[:3]  # one folder per job or study
    return parts[:2]


def check(root: Path) -> list[str]:
    bad = []
    for py in sorted(root.rglob("*.py")):
        rel = py.relative_to(root)
        if rel.parts[0] not in TIERS:
            continue
        me = unit_of(rel.with_suffix("").parts)
        my_tier = TIERS[rel.parts[0]]
        tree = ast.parse(py.read_text(), filename=str(py))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            else:
                continue
            for name in names:
                parts = tuple(name.split("."))
                if parts[0] not in TIERS:
                    continue
                if TIERS[parts[0]] > my_tier:
                    bad.append(f"{rel}:{node.lineno}: {name} is a higher tier than {rel.parts[0]}")
                target = unit_of(parts)
                if target != me and len(parts) > len(target):
                    bad.append(f"{rel}:{node.lineno}: import {name} reaches inside {'/'.join(target)}; use its entry file")
    return bad


def main(root="."):
    bad = check(Path(root))
    for b in bad:
        print(b)
    print(f"{'FAIL' if bad else 'OK'}: import check")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
