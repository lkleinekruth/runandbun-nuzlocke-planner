"""Run all Python unit tests of this repository.

    python run_tests.py            # every test
    python run_tests.py -k mirror  # only tests whose name contains "mirror"

The engine must be built first (README.md, Setup).
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "pokemon-showdown-runandbun"
FOLDERS = ("battle_solver", "team_composition", "value_estimator")


def modules() -> list[str]:
    names = []
    for folder in FOLDERS:
        names += [f"{folder}.{path.stem}" for path in sorted((ROOT / folder).glob("test_*.py"))]
    names += [path.stem for path in sorted(ENGINE.glob("test_*.py"))]
    names += [f"rollout.{path.stem}" for path in sorted((ENGINE / "rollout").glob("test_*.py"))]
    return names


def main() -> int:
    for path in (ROOT, ENGINE):
        if str(path) not in sys.path:
            sys.path.insert(0, str(path))
    # Child processes started by the tests import the same way.
    paths = [str(ROOT), str(ENGINE), *filter(None, os.environ.get("PYTHONPATH", "").split(os.pathsep))]
    os.environ["PYTHONPATH"] = os.pathsep.join(dict.fromkeys(paths))
    program = unittest.main(module=None, argv=[sys.argv[0], *modules(), *sys.argv[1:]], exit=False)
    return 0 if program.result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
