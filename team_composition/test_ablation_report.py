from __future__ import annotations

import json
import math
from pathlib import Path
import statistics
import tempfile
import unittest

from team_composition.ablation_report import (
    arm_section, clustered, estimates, load_arm, load_run, round_checks, run_parts_section, baseline_section,
)


def _score(value, deathless=0.5, within2=0.8, win=0.9, deaths=1.0):
    return {"nuzlocke_value": value, "win_rate": win, "mean_player_fainted": deaths,
            "win_within_deaths": {"0": deathless, "1": deathless, "2": within2, "3": win},
            "battles": 1000}


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _result(tier, final, chosen=0, checks=()):
    restarts = [{"names": ["A"]}, {"names": ["B"]}, {"chosen": chosen}] if tier == "hard" else []
    return {
        "label": "x", "tier": tier, "reports": [{"score": _score(0.1)}, {"score": final}],
        "screened_policies": {"ai-fallback": _score(0.1, 0.1), "damage-fallback": _score(0.2, 0.2)},
        "party_restarts": restarts, "checks": list(checks), "budget": {"stop_deathless": 0.995},
        "seconds": 3600, "workers": 16, "timings": {"party_restarts": 1800 if tier == "hard" else 0},
    }


class EstimateTests(unittest.TestCase):
    def test_one_value_per_box_gives_the_standard_error_of_the_mean(self):
        values = [0.1, 0.3, 0.2, 0.6]
        found = clustered({box: [value] for box, value in enumerate(values)})
        self.assertAlmostEqual(found.mean, statistics.fmean(values))
        self.assertAlmostEqual(found.se, statistics.stdev(values) / math.sqrt(len(values)))
        self.assertEqual((found.boxes, found.units), (4, 4))

    def test_pooled_units_are_clustered_by_box(self):
        per_box = {1: [1.0, 1.0], 2: [0.0], 3: [0.5, 0.5, 0.5]}
        found = clustered(per_box)
        self.assertAlmostEqual(found.mean, 3.5 / 6)
        mean = 3.5 / 6
        spread = (2 - 2 * mean) ** 2 + (0 - mean) ** 2 + (1.5 - 3 * mean) ** 2
        self.assertAlmostEqual(found.se, math.sqrt(3 / 2 * spread) / 6)
        self.assertTrue(math.isinf(clustered({1: [0.2]}).se))
        self.assertEqual(clustered({}).units, 0)
        self.assertEqual(set(estimates([(1, {"value": 0.1, "win": 1.0})])), {"value", "win"})

    def test_rounds_that_ran(self):
        def checks(*pairs):
            return [{"label": label, "deathless": rate} for label, rate in pairs]

        three = checks(("after round 1", 0.2), ("after round 2", 0.5), ("searched", 0.7))
        self.assertEqual(round_checks(three, 0.995), [0.2, 0.5, 0.7])
        stopped = checks(("after round 1", 0.2), ("after round 2", 0.996), ("searched", 0.99))
        self.assertEqual(round_checks(stopped, 0.995), [0.2, 0.996])
        first = checks(("after round 1", 1.0), ("searched", 0.99))
        self.assertEqual(round_checks(first, 0.995), [1.0])


class ReportTests(unittest.TestCase):
    """A run of two units in four boxes, its extra battles, and one arm that loses 0.1 of value."""

    def test_reference_baselines_parts_and_an_arm(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for box in range(1, 5):
                _write(root / f"run/fight05/box{box}/results.json", _result(
                    "searched", _score(0.9),
                    checks=[{"label": "after round 1", "deathless": 0.5}, {"label": "after round 2", "deathless": 0.7},
                            {"label": "searched", "deathless": 0.8}]))
                # Box 1's hard unit picked the second party: its reference is the first party's (extras).
                _write(root / f"run/fight27/box{box}/results.json", _result("hard", _score(0.5), chosen=int(box == 1)))
                _write(root / f"run/fight27/box{box}/engine.json", {
                    "paired": {"nuzlocke_value_difference": 0.1 * box, "mean_deaths_difference": -0.5},
                    "plan": _score(0.5, 0.0), "engine": _score(0.6, 0.1), "seconds_this_session": 360, "workers": 16})
                for unit in ("fight05", "fight27"):
                    reference = ({"party": "first", "names": ["A"], "score": _score(0.4),
                                  "final_minus_cell": {"nuzlocke_value_difference": 0.1}}
                                 if unit == "fight27" and box == 1 else {"party": "final", "names": ["B"]})
                    _write(root / f"extras/{unit}/box{box}/extras.json", {
                        "cells": {cell: {"score": _score(0.05, 0.01 * box)} for cell in
                                  ("naive-default-ai", "naive-default-damage", "naive-calc-ai", "naive-calc-damage",
                                   "screened-default-ai", "screened-default-damage")},
                        "reference": reference})
                    reference_value = 0.4 if (unit == "fight27" and box == 1) else (0.9 if unit == "fight05" else 0.5)
                    _write(root / f"arm/{unit}/box{box}/results.json", {
                        "tier": "searched", "reports": [{}, {"score": _score(reference_value - 0.1 - 0.03 * box)}],
                        "seconds": 1800, "workers": 16, "budget": {"ablation": "no-moves"}})
            # Boxes 5-6: the run has both units, the arm's extension only the hard fight (value -0.2 each).
            for box in (5, 6):
                _write(root / f"run/fight05/box{box}/results.json", _result("searched", _score(0.9)))
                _write(root / f"run/fight27/box{box}/results.json", _result("hard", _score(0.5)))
                _write(root / f"extension/fight27/box{box}/results.json", {
                    "tier": "hard", "reports": [{}, {"score": _score(0.3)}], "seconds": 1800, "workers": 16,
                    "budget": {"ablation": "no-moves"}})
            with_extension = {**load_arm(root / "arm"), **load_arm(root / "extension")}
            extended = arm_section(load_run(root / "run", root / "extras"), {"no-moves": with_extension})[1]["no-moves"]
            self.assertEqual(extended["boxes"], [1, 2, 3, 4])
            self.assertAlmostEqual(extended["pooled"]["value"]["mean"], -0.175)
            self.assertEqual(extended["per_fight"]["fight27"]["value"]["boxes"], 6)
            self.assertAlmostEqual(extended["per_fight"]["fight27"]["value"]["mean"], (-0.7 - 0.4) / 6)
            for box in (5, 6):
                for unit in ("fight05", "fight27"):
                    (root / f"run/{unit}/box{box}/results.json").unlink()
            run = load_run(root / "run", root / "extras")
            self.assertEqual(len(run), 8)
            self.assertEqual(run[("fight27", 1)].reference["value"], 0.4)
            self.assertEqual(run[("fight27", 2)].reference["value"], 0.5)
            self.assertEqual(run[("fight27", 1)].restart_gain, 0.1)
            self.assertEqual(run[("fight27", 2)].restart_gain, 0.0)

            lines, data = arm_section(run, {"no-moves": load_arm(root / "arm")})
            arm = data["no-moves"]
            self.assertEqual((arm["units"], arm["boxes"]), (8, [1, 2, 3, 4]))
            self.assertAlmostEqual(arm["pooled"]["value"]["mean"], -0.175)
            self.assertEqual(arm["reading"], "removing it hurts")
            self.assertAlmostEqual(arm["per_fight"]["fight27"]["value"]["mean"], -0.175)
            self.assertEqual(arm["core_hours"], {"arm": 8 * 8.0, "reference": 4 * 16.0 + 4 * 8.0})
            # fight27 is hard in every box; its 2 SE (0.039) is wider than 0.02: extend.
            self.assertEqual(arm["extend"], ["fight27"])
            self.assertTrue(any(line.startswith("| no-moves |") for line in lines))

            parts_lines, parts = run_parts_section(run)
            self.assertAlmostEqual(parts["engine"]["all"]["value"]["mean"], 0.25)
            self.assertAlmostEqual(parts["party_restarts"]["all"]["mean"], 0.025)
            self.assertAlmostEqual(parts["rounds"]["searched"]["2"]["mean"], 0.2)
            self.assertAlmostEqual(parts["rounds"]["searched"]["3"]["mean"], 0.1)
            base_lines, base = baseline_section(run)
            self.assertAlmostEqual(base["deathless"]["fight05"]["naive-default-ai"]["mean"], 0.025)
            self.assertAlmostEqual(base["deathless"]["fight05"]["final"]["mean"], 0.5)
            self.assertAlmostEqual(base["box_deaths"]["final"]["mean"], 2.0)

            # A unit that failed in the cluster's extras (error.txt, no extras.json) and was rerun elsewhere:
            # the rerun's folder fills it in, whichever order the folders come in.
            failed = root / "extras/fight05/box3"
            (root / "extras-fix/fight05/box3").mkdir(parents=True)
            (failed / "extras.json").rename(root / "extras-fix/fight05/box3/extras.json")
            (failed / "error.txt").write_text("RuntimeError", encoding="utf-8")
            self.assertIsNone(load_run(root / "run", root / "extras")[("fight05", 3)].extras)
            for order in ([root / "extras", root / "extras-fix"], [root / "extras-fix", root / "extras"]):
                merged = load_run(root / "run", order)
                self.assertIsNotNone(merged[("fight05", 3)].extras)
                self.assertIsNotNone(merged[("fight05", 2)].extras)

    def test_engine_without_aborted_battles(self):
        """Box 1 has one aborted engine battle, box 2 none, box 3 only aborted ones."""

        def battle(seed, won=True, deaths=0, error=None, policy=None):
            record = {"seed": seed, "won": won, "playerFainted": ["X"] * deaths,
                      "opponentFainted": ["A", "B"] if won else [], "error": error}
            return {**record, "policy": policy} if policy else record

        def lines(records):
            return "\n".join(json.dumps(record) for record in records) + "\n"

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            final = {**_score(0.9), "mean_removed": 2.0, "removed_fraction": 1.0}
            for box in (1, 2, 3):
                folder = root / f"run/fight05/box{box}"
                _write(folder / "results.json", _result("searched", final))
                errors = {1: 1, 2: 0, 3: 2}[box]
                _write(folder / "engine.json", {
                    "paired": {"nuzlocke_value_difference": 0.3, "mean_deaths_difference": -0.5},
                    "plan": _score(0.5, 0.0), "engine": {**_score(0.6, 0.1), "errors": errors},
                    "seconds_this_session": 360, "workers": 16})
                engine = ([battle(10), battle(11, won=False, error="Rejected p1 choice"), battle(12)] if box == 1
                          else [battle(10, won=False, error="x"), battle(11, won=False, error="x")])
                (folder / "engine").mkdir()
                (folder / "engine/journal.jsonl").write_text(lines(engine), encoding="utf-8")
                plan = [battle(10, deaths=1, policy="final"), battle(11, policy="final"), battle(12, policy="final"),
                        battle(10, won=False, deaths=3, policy="screened-ai"), battle(13, deaths=2, policy="final")]
                (folder / "heldout.jsonl").write_text(lines(plan), encoding="utf-8")
            run = load_run(root / "run", None)
            # Box 1, seeds 10 and 12: engine 1.0 and 1.0, plan 0.75 and 1.0.
            clean = run[("fight05", 1)].engine_clean
            self.assertEqual(clean["seeds"], 2)
            self.assertAlmostEqual(clean["value"], 0.125)
            self.assertAlmostEqual(clean["deathless"], 0.5)
            self.assertAlmostEqual(clean["deaths"], -0.5)
            self.assertIsNone(run[("fight05", 2)].engine_clean)
            self.assertIsNone(run[("fight05", 3)].engine_clean)
            lines_, parts = run_parts_section(run)
            self.assertAlmostEqual(parts["engine"]["fight05"]["value"]["mean"], 0.3)
            without = parts["engine_without_aborted"]["fight05"]["value"]
            # Box 1's clean seeds and box 2's paired value; box 3 has no seed left.
            self.assertEqual((without["boxes"], without["units"]), (2, 2))
            self.assertAlmostEqual(without["mean"], (0.125 + 0.3) / 2)
            self.assertTrue(any(line.startswith("| fight05 | 2 |") and line.endswith("| 3 | 1 |") for line in lines_))


if __name__ == "__main__":
    unittest.main()
