from __future__ import annotations

import subprocess
import unittest

from rng_branching import (
    AIEnumeration,
    ExactProbability,
    ShowdownRNGClient,
    enumerate_ai_choices,
    enumerate_ai_reachable_choices,
    enumerate_ai_with_showdown,
    enumerate_rng_successors,
    enumerate_rng_reachable_states,
    enumerate_with_showdown,
    mechanical_state_key,
)
from test import read_message, send_json, start_showdown


class RNGBranchingTests(unittest.TestCase):
    def test_compact_rng_enumeration_keeps_only_unique_states(self) -> None:
        def execute(state, choices, decisions):
            del state, choices
            if not decisions:
                return {
                    "status": "branch",
                    "decisions": [],
                    "point": {"options": [0, 1, 2]},
                }
            return {
                "status": "complete",
                "state": {"hp": 10 if decisions[0] < 2 else 5},
                "decisions": decisions,
            }

        result = enumerate_rng_reachable_states(
            execute, {}, {"p1": "move 1"}
        )

        self.assertEqual({state["hp"] for state in result.states}, {5, 10})
        self.assertEqual(result.executions, 4)
        self.assertEqual(result.branch_points, 1)

    def test_compact_ai_enumeration_keeps_only_unique_commands(self) -> None:
        def execute(state, side, decisions):
            del state, side
            if not decisions:
                return {
                    "status": "branch",
                    "decisions": [],
                    "point": {"options": [0, 1, 2]},
                }
            return {
                "status": "complete",
                "choice": "move 1" if decisions[0] < 2 else "move 2",
                "decisions": decisions,
            }

        result = enumerate_ai_reachable_choices(execute, {})

        self.assertEqual(result.choices, ("move 1", "move 2"))
        self.assertEqual(result.executions, 4)
        self.assertEqual(result.branch_points, 1)

    def test_enumerates_weighted_ai_choices(self) -> None:
        def execute(state, side, decisions):
            del state
            self.assertEqual(side, "p2")
            if not decisions:
                return {
                    "status": "branch",
                    "decisions": [],
                    "events": [],
                    "point": {"options": [False, True]},
                }
            selected = bool(decisions[0])
            return {
                "status": "complete",
                "choice": "move 2" if selected else "move 1",
                "action": "move",
                "decisions": decisions,
                "events": [
                    {
                        "context": {"kind": "ai-score-tie"},
                        "probability": {"numerator": 1, "denominator": 2},
                    }
                ],
                "moveScores": [{"move": "tackle", "score": 6}],
                "switchScores": [],
                "assumptions": ["test assumption"],
            }

        result: AIEnumeration = enumerate_ai_choices(execute, {})

        self.assertEqual(result.executions, 3)
        self.assertEqual(result.branch_points, 1)
        self.assertEqual(
            {choice.choice for choice in result.choices}, {"move 1", "move 2"}
        )
        self.assertTrue(
            all(
                choice.combined_probability == ExactProbability(1, 2)
                for choice in result.choices
            )
        )
        self.assertEqual(result.total_probability, ExactProbability(1, 1))

    def test_enumerates_and_deduplicates_successors(self) -> None:
        def event(kind, outcome, numerator, denominator):
            return {
                "context": {"kind": kind},
                "outcome": outcome,
                "probability": {
                    "numerator": numerator,
                    "denominator": denominator,
                },
            }

        def execute(state, choices, decisions):
            del state, choices
            if decisions == []:
                return {
                    "status": "branch",
                    "decisions": [],
                    "events": [],
                    "point": {"options": [False, True]},
                }
            if decisions == [False]:
                return {
                    "status": "branch",
                    "decisions": [False],
                    "events": [event("critical-hit", False, 1, 2)],
                    "point": {"options": [0, 1]},
                }
            if decisions in ([False, 0], [False, 1]):
                return {
                    "status": "complete",
                    "decisions": decisions,
                    "events": [
                        event("critical-hit", False, 1, 2),
                        event("damage-roll", decisions[-1], 1, 2),
                    ],
                    "state": {
                        "hp": 10,
                        "log": [f"roll {decisions[-1]}"],
                        "prng": f"seed-{decisions[-1]}",
                    },
                }
            if decisions == [True]:
                return {
                    "status": "complete",
                    "decisions": [True],
                    "events": [event("critical-hit", True, 1, 2)],
                    "state": {"hp": 5, "log": ["critical"], "prng": "seed-crit"},
                }
            raise AssertionError(f"unexpected decisions: {decisions!r}")

        result = enumerate_rng_successors(execute, {}, {"p1": "move 1"})

        self.assertEqual(result.executions, 5)
        self.assertEqual(result.branch_points, 2)
        self.assertEqual(len(result.successors), 2)
        self.assertEqual(
            {successor.state["hp"] for successor in result.successors}, {5, 10}
        )
        merged = next(
            successor.transition
            for successor in result.successors
            if successor.state["hp"] == 10
        )
        self.assertEqual(len(merged.rng_paths), 2)
        self.assertEqual(merged.combined_probability, ExactProbability(1, 2))
        self.assertEqual(result.total_probability, ExactProbability(1, 1))

    def test_state_key_ignores_only_output_and_rng_bookkeeping(self) -> None:
        first = {"hp": 10, "turn": 2, "log": ["a"], "prng": "one"}
        equivalent = {"hp": 10, "turn": 2, "log": ["b"], "prng": "two"}
        different = {"hp": 9, "turn": 2, "log": ["a"], "prng": "one"}

        self.assertEqual(mechanical_state_key(first), mechanical_state_key(equivalent))
        self.assertNotEqual(mechanical_state_key(first), mechanical_state_key(different))

    def test_enforces_execution_limit(self) -> None:
        def execute(state, choices, decisions):
            del state, choices
            return {
                "status": "branch",
                "decisions": decisions,
                "events": [],
                "point": {"options": [0, 1]},
            }

        with self.assertRaisesRegex(RuntimeError, "execution limit"):
            enumerate_rng_successors(
                execute, {}, {"p1": "move 1"}, max_executions=3
            )

    def test_live_showdown_snapshot_restore_and_rng_expansion(self) -> None:
        process = start_showdown()
        try:
            send_json(process, "start", {"formatid": "gen8runbun"})
            send_json(
                process,
                "player p1",
                {
                    "name": "Player",
                    "team": [
                        {
                            "species": "Chansey",
                            "ability": "Natural Cure",
                            "gender": "F",
                            "moves": ["Splash"],
                        }
                    ],
                },
            )
            send_json(
                process,
                "player p2",
                {
                    "name": "Opponent",
                    "team": [
                        {
                            "species": "Mew",
                            "ability": "Synchronize",
                            "gender": "N",
                            "moves": ["Swift"],
                        }
                    ],
                },
            )

            assert process.stdout is not None
            requests = 0
            while requests < 2:
                if read_message(process.stdout, process).startswith("sideupdate\n"):
                    requests += 1

            client = ShowdownRNGClient(process)
            state = client.request_state()
            restored = client.restore_state(state)
            self.assertEqual(restored["requestState"], "move")

            ai_result = enumerate_ai_with_showdown(
                client,
                state,
                max_executions=100,
            )
            self.assertEqual(len(ai_result.choices), 1)
            self.assertEqual(ai_result.choices[0].choice, "move 1")
            self.assertEqual(ai_result.total_probability, ExactProbability(1, 1))
            self.assertTrue(
                all(
                    event["context"]["kind"].startswith("ai-")
                    for path in ai_result.choices[0].paths
                    for event in path.events
                )
            )

            result = enumerate_with_showdown(
                client,
                state,
                {"p1": "move splash", "p2": "move swift"},
                max_executions=100,
            )

            self.assertEqual(result.executions, 35)
            self.assertEqual(result.branch_points, 3)
            self.assertGreater(len(result.successors), 1)
            self.assertLessEqual(len(result.successors), 32)
            self.assertEqual(result.total_probability, ExactProbability(1, 1))
            self.assertTrue(
                all(
                    [event["context"]["kind"] for event in path.events]
                    == ["critical-hit", "damage-roll"]
                    for transition in result.transitions
                    for path in transition.rng_paths
                )
            )
            self.assertTrue(
                all(successor.state["turn"] == 2 for successor in result.successors)
            )

            batched_ai = client.enumerate_ai_reachability(state, "p2", 100)
            self.assertEqual(batched_ai["status"], "complete")
            self.assertEqual(batched_ai["choices"], ["move 1"])
            self.assertEqual(batched_ai["executions"], ai_result.executions)

            batched_rng = client.enumerate_rng_reachability(
                state,
                {"p1": "move splash", "p2": "move swift"},
                100,
            )
            self.assertEqual(batched_rng["status"], "complete")
            self.assertEqual(batched_rng["executions"], result.executions)
            self.assertEqual(
                {mechanical_state_key(item) for item in batched_rng["states"]},
                {mechanical_state_key(item.state) for item in result.successors},
            )
        finally:
            if process.stdin and not process.stdin.closed:
                process.stdin.write(">forcetie\n")
                process.stdin.close()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait(timeout=5)
            if process.stdout:
                process.stdout.close()
            if process.stderr:
                process.stderr.close()


if __name__ == "__main__":
    unittest.main()
