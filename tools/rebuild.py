# -*- coding: utf-8 -*-
"""One-shot rebuild: fonts, diagram, tables, checks, tests."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

STEPS = [
    ("tools/font_subset.py", "rebuild bundled font subsets"),
    ("tools/build_diagram.py", "build drawio / svg / png / pdf"),
    ("tools/build_tables.py", "build xlsx / csv / stats"),
    ("tools/check_ac.py", "run acceptance checks"),
    ("-m pytest tests -q", "run test suite"),
]


def main():
    for args, label in STEPS:
        cmd = [sys.executable] + args.split()
        print("==>", label)
        proc = subprocess.run(cmd, cwd=str(ROOT))
        if proc.returncode != 0:
            print("FAILED:", label)
            return proc.returncode
    print("ALL DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())