"""Build one or all L61 gardens: python3 build_gardens_l61.py [module ...]  -> drawings/<slug>/"""
import importlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE / "gardens"))
import landscape_l61 as L  # noqa: E402


def modules(): return sorted(p.stem for p in (HERE / "gardens").glob("*.py") if not p.stem.startswith("_"))


def run(names=None, out=HERE / "drawings", quiet=False):
    recs = []
    for n in names or modules():
        g, cut = importlib.import_module(n).garden(); slug = g.id.split("/")[-1]; rec = L.build(g, Path(out) / slug, cut, f"gardens/{n}.py"); recs.append(rec)
        if not quiet:
            print(f"{slug}: {len(rec['elements'])} elements, routes {sum(r['reached'] for r in rec['routes'])}/{len(rec['routes'])}, errors {len(g.errors)}, warnings {len(g.warnings)}")
            for e in g.errors: print("  ERROR", e)
            for e in g.warnings: print("  warn ", e)
    return recs


if __name__ == "__main__": sys.exit(1 if any(r["checks"]["errors"] for r in run(sys.argv[1:] or None)) else 0)
