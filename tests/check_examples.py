"""Build every example without rendering and fail if check() reports anything.
Run: python tests/check_examples.py"""
import glob, os, runpy, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "paper-arch-diagram")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import archdraw  # noqa: E402

found = {}
archdraw.Diagram.save = lambda self, *a, **k: found.__setitem__(script, self.check())
bad = 0
for script in sorted(glob.glob(os.path.join(ROOT, "examples", "*.py"))):
    runpy.run_path(script, run_name="__main__")
    warns = found.get(script, [])
    print(f"{os.path.basename(script)}: {len(warns)} warnings")
    for w in warns:
        print("  WARN", w)
    bad += len(warns)
sys.exit(1 if bad else 0)
