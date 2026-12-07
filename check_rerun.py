"""Compare rerun units with a published run's per-box results.

    python check_rerun.py <rerun folder> <published summary.json>

The rerun folder is what `run_all_fights --output` wrote: <unit>/box<N>/results.json. The summary is
the published run's `summary.json` (results/<run>/ in the digital appendix): for every box and unit,
the final team and plan's deathless win rate and mean deaths on the 1,000 held-out battles. Both
numbers must be exactly equal. Python 3.10 or newer, standard library only.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    rerun, summary = Path(sys.argv[1]), Path(sys.argv[2])
    boxes = {row["box"]: row for row in json.loads(summary.read_text(encoding="utf-8"))["boxes"]}
    paths = sorted(rerun.glob("*/box*/results.json"))
    if not paths:
        print(f"no <unit>/box<N>/results.json under {rerun}")
        return 2
    different = 0
    for path in paths:
        result = json.loads(path.read_text(encoding="utf-8"))
        unit, box = result["unit"], result["box_seed"]
        row = boxes.get(box)
        if row is None or unit not in row["deathless"]:
            print(f"{unit} box {box}: not in {summary}")
            different += 1
            continue
        got = (result["final_deathless"], result["reports"][1]["score"]["mean_player_fainted"])
        want = (row["deathless"][unit], row["deaths"][unit])
        same = got == want
        different += not same
        print(f"{unit} box {box}: deathless {got[0]} (published {want[0]}), deaths per battle {got[1]} "
              f"(published {want[1]}): {'same' if same else 'DIFFERENT'}")
    print(f"{len(paths) - different} of {len(paths)} units the same")
    return 1 if different else 0


if __name__ == "__main__":
    sys.exit(main())
