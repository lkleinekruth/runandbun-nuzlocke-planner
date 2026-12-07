"""Tests of the Section 4.3 figures computed from measured AI decisions."""

from __future__ import annotations

import unittest

from battle_solver.ai_certainty_figures import figures


def decision(box: int, index: int, request: str, counts: dict[str, int], legal: list[str]) -> dict:
    return {"box": box, "seed": 1500000000, "index": index, "request": request, "samples": 10,
            "counts": counts, "legal": legal}


ROWS = [
    decision(1, 0, "move", {"tackle": 10}, ["tackle", "growl", "switch:b"]),
    decision(1, 1, "move", {"tackle": 6, "growl": 4}, ["tackle", "growl", "ember", "switch:b"]),
    decision(1, 2, "switch", {"switch:b": 10}, ["switch:b"]),
    decision(2, 0, "move", {"ember": 5, "switch:c": 5}, ["ember", "switch:c"]),
]


class AICertaintyFiguresTest(unittest.TestCase):
    def test_counts_shares_and_options(self):
        result = figures(ROWS)
        self.assertEqual((result["battles"], result["decisions"], result["turn_actions"]), (2, 4, 3))
        self.assertEqual((result["replacements"], result["replacements_certain"]), (1, 1))
        self.assertAlmostEqual(result["turn_actions_certain"][0], 1 / 3)
        self.assertAlmostEqual(result["mean_top_probability"][0], (1.0 + 0.6 + 0.5) / 3)
        self.assertAlmostEqual(result["legal_moves_per_turn"], 6 / 3)
        self.assertAlmostEqual(result["legal_switches_per_turn"], 3 / 3)
        self.assertAlmostEqual(result["moves_picked_per_turn"], 4 / 3)
        self.assertEqual(result["switches_picked"], 1)
        self.assertAlmostEqual(result["legal_moves_never_picked"][0], 2 / 6)

    def test_standard_error_is_zero_when_every_box_has_the_same_ratio(self):
        rows = [decision(box, 0, "move", {"tackle": 10}, ["tackle", "growl"]) for box in (1, 2, 3)]
        share, error = figures(rows)["legal_moves_never_picked"]
        self.assertAlmostEqual(share, 0.5)
        self.assertAlmostEqual(error, 0.0)


if __name__ == "__main__":
    unittest.main()
