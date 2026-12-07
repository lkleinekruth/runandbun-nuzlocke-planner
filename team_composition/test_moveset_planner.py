from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

from battle_solver.fight_planner import FightPlan, FightSetup, SearchConfig
from team_composition.moveset_planner import (
    MemberPool, MovesetConfig, MovesetSearch, MovesetSpace, TeamChoice, describe_team,
)


def _set(species, ability, moves, item=None, level=21):
    result = {
        "name": species, "species": species, "ability": ability, "moves": moves, "nature": "Hardy",
        "level": level,
        "ivs": {stat: 15 for stat in ("hp", "atk", "def", "spa", "spd", "spe")},
        "evs": {stat: 0 for stat in ("hp", "atk", "def", "spa", "spd", "spe")},
    }
    if item:
        result["item"] = item
    return result


PLAYER = (
    _set("Palpitoad", "Swift Swim", ["Mud-Slap", "Growl", "Bubble", "Swagger"]),
    _set("Yanmega", "Speed Boost", ["Detect", "Bug Bite", "Defog", "Ancient Power"]),
)
OPPONENT = (
    _set("Kubfu", "Inner Focus", ["Brick Break", "Mega Punch", "Zen Headbutt", "Sucker Punch"], "Iapapa Berry", 20),
    _set("Lopunny", "Limber", ["Retaliate", "Headbutt", "Drain Punch"], "Eject Button", 19),
)
SETUP = FightSetup(player_team=PLAYER, opponent_team=OPPONENT, trainer="Leader Brawly", max_turns=60)
NAMES = {
    "mudslap": "Mud-Slap", "growl": "Growl", "bubble": "Bubble", "swagger": "Swagger", "mudshot": "Mud Shot",
    "bubblebeam": "Bubble Beam", "detect": "Detect", "bugbite": "Bug Bite", "defog": "Defog",
    "ancientpower": "Ancient Power", "aircutter": "Air Cutter",
}
SPACE = MovesetSpace(
    members=(
        MemberPool("Palpitoad", ("mudslap", "growl", "bubble", "swagger"),
                   ("mudslap", "growl", "bubble", "swagger", "mudshot", "bubblebeam"), "Oran Berry"),
        MemberPool("Yanmega", ("detect", "bugbite", "defog", "ancientpower"),
                   ("detect", "bugbite", "defog", "ancientpower", "aircutter", "swagger"), "Oran Berry"),
    ),
    single_use={"swagger": 1, "defog": 1},
    names=NAMES,
    items={"Oran Berry": None, "Soft Sand": 1, "Silk Scarf": 1},
)


def _moves(movesets):
    return TeamChoice(movesets=tuple(tuple(m) for m in movesets), items=SPACE.start().items)


class MovesetSpaceTests(unittest.TestCase):
    def test_legal_start_and_each_violation(self):
        start = SPACE.start()
        self.assertEqual(SPACE.violations(start), [])
        illegal = _moves([("mudslap", "growl", "bubble", "earthquake"), start.movesets[1]])
        self.assertIn("Palpitoad cannot know earthquake", SPACE.violations(illegal))
        repeated = _moves([("mudslap", "mudslap", "bubble", "swagger"), start.movesets[1]])
        self.assertIn("Palpitoad repeats a move", SPACE.violations(repeated))
        two_tms = _moves([start.movesets[0], ("detect", "bugbite", "swagger", "ancientpower")])
        self.assertTrue(any("swagger is on 2 members" in problem for problem in SPACE.violations(two_tms)))
        two_scarves = start.with_item(0, "Silk Scarf").with_item(1, "Silk Scarf")
        self.assertTrue(any("Silk Scarf is held by 2" in problem for problem in SPACE.violations(two_scarves)))
        self.assertIn("Leftovers is not available at this checkpoint", SPACE.violations(start.with_item(0, "Leftovers")))

    def test_heart_scales_limit_relearned_moves_and_scaled_evolutions(self):
        space = MovesetSpace(
            members=(
                MemberPool("Togedemaru", ("nuzzle", "tickle"), ("nuzzle", "tickle", "uturn", "steelroller"),
                           relearn=("uturn", "steelroller")),
                MemberPool("Yanmega", ("aircutter", "ancientpower"), ("aircutter", "ancientpower"), scales=1),
            ),
            single_use={}, names={}, heart_scales=2,
        )
        start = space.start()
        self.assertEqual(space.scales_spent(start), 1)
        one = start.with_moves(0, ("nuzzle", "uturn"))
        self.assertEqual(space.violations(one), [])
        two = start.with_moves(0, ("uturn", "steelroller"))
        self.assertTrue(any("needs 3 Heart Scales but has 2" in p for p in space.violations(two)))
        swaps = [label for label, _ in space.move_swaps(one, 0)]
        self.assertNotIn("nuzzle->steelroller", swaps)  # a second relearn would need a third scale
        self.assertIn("uturn->steelroller", swaps)
        card = describe_team(space.setup_for(FightSetup(
            player_team=({"species": "Togedemaru"}, {"species": "Yanmega"}), opponent_team=({"species": "A"},),
        ), one), start, space)
        self.assertIn("Heart Scale: uturn", card)
        self.assertIn("Heart Scale x1 to evolve", card)

    def test_swaps_respect_the_tm_inventory(self):
        swaps = SPACE.move_swaps(SPACE.start(), 1)
        incoming = {label.split("->")[1] for label, _ in swaps}
        # Swagger's only TM is on Palpitoad, so Yanmega may only gain Air Cutter.
        self.assertEqual(incoming, {"aircutter"})
        self.assertEqual(len(swaps), 4)
        palpitoad = {label for label, _ in SPACE.move_swaps(SPACE.start(), 0)}
        self.assertIn("growl->mudshot", palpitoad)
        self.assertEqual(len(palpitoad), 8)

    def test_item_swaps_respect_unique_items(self):
        start = SPACE.start().with_item(1, "Soft Sand")
        labels = {label for label, _ in SPACE.item_swaps(start, 0)}
        # Soft Sand's only copy is on Yanmega, so Palpitoad can take Silk Scarf but not Soft Sand.
        self.assertEqual(labels, {"Oran Berry->Silk Scarf"})

    def test_setup_uses_display_names(self):
        choice = SPACE.start().with_moves(0, ("mudslap", "mudshot", "bubble", "swagger")).with_item(0, "Soft Sand")
        setup = SPACE.setup_for(SETUP, choice)
        self.assertEqual(setup.player_team[0]["moves"], ["Mud-Slap", "Mud Shot", "Bubble", "Swagger"])
        self.assertEqual(setup.player_team[0]["item"], "Soft Sand")
        self.assertEqual(SETUP.player_team[0]["moves"], ["Mud-Slap", "Growl", "Bubble", "Swagger"])

    def test_load_reads_one_team(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "space.json"
            path.write_text(json.dumps({
                "single_use": {"swagger": 1},
                "names": {"growl": "Growl"},
                "items": {"Oran Berry": None, "Silk Scarf": 1},
                "teams": [{"index": 3, "members": [
                    {"species": "Palpitoad", "moves": ["growl"], "legal": ["growl", "bubble"], "item": "Oran Berry"},
                ]}],
            }), encoding="utf-8")
            space = MovesetSpace.load(path, 3)
        self.assertEqual(space.members[0].legal, ("growl", "bubble"))
        self.assertEqual(space.single_use, {"swagger": 1})
        self.assertEqual(space.items, {"Oran Berry": None, "Silk Scarf": 1})
        self.assertEqual(space.start().items, ("Oran Berry",))

    def test_team_card_marks_changes(self):
        choice = SPACE.start().with_moves(0, ("mudslap", "mudshot", "bubble", "swagger")).with_item(1, "Silk Scarf")
        card = describe_team(SPACE.setup_for(SETUP, choice), SPACE.start(), SPACE)
        self.assertIn(
            "Palpitoad @ Oran Berry (Swift Swim): Mud-Slap / Mud Shot* / Bubble / Swagger   (dropped Growl)", card
        )
        self.assertIn(
            "Yanmega @ Silk Scarf* (Speed Boost): Detect / Bug Bite / Defog / Ancient Power   (was Oran Berry)", card
        )


def _record(seed, removed, fainted):
    return {
        "seed": seed, "won": removed == 2, "opponentFainted": ["Kubfu", "Lopunny"][:removed],
        "playerFainted": ["Yanmega"] * fainted, "deathPairs": ["yanmega|kubfu"] * fainted,
        "pairActions": {"palpitoad|kubfu": {"m": 1}}, "rules": {}, "switches": 0, "turns": 10, "error": None,
    }


class _FakePool:
    """Mud Shot or Soft Sand on Palpitoad wins more; otherwise a coin flip on knockouts."""

    def __init__(self):
        self.setup = SETUP
        self.battles_played = 0
        self.setups = []

    def set_setup(self, setup):
        self.setup = setup
        self.setups.append(setup)

    def evaluate(self, policy, seeds, setup=None):
        team = (setup or self.setup).player_team
        good = "Mud Shot" in team[0]["moves"] or team[0].get("item") == "Soft Sand"
        self.battles_played += len(seeds)
        return [_record(seed, 2 if good or seed % 2 else 1, 1) for seed in seeds]


class MovesetSearchTests(unittest.TestCase):
    def test_search_finds_the_better_move_and_keeps_movesets_legal(self):
        pool = _FakePool()
        search = MovesetSearch(
            pool, SPACE, SearchConfig(objective="nuzlocke", screen_battles=4, confirm_battles=6, top_pairs=1,
                                      death_pairs=1),
            MovesetConfig(rounds=1, screen_battles=6, confirm_battles=12, plan_rounds=1),
            log=lambda _: None,
        )
        report = search.run(FightPlan(lead="Palpitoad"))
        self.assertIn("mudshot", report.movesets[0])
        self.assertEqual(SPACE.violations(report.choice), [])
        self.assertIn("Mud Shot", report.setup.player_team[0]["moves"])
        self.assertTrue(pool.setups and "Mud Shot" in pool.setups[-1].player_team[0]["moves"])
        kinds = {step.kind for step in report.steps}
        self.assertEqual(kinds, {"moves", "item", "plan"})
        accepted = [step.accepted for step in report.steps if step.kind == "moves" and step.accepted]
        self.assertTrue(any(label.endswith("->mudshot") for label in accepted))

    def test_illegal_start_is_refused(self):
        space = MovesetSpace(
            members=(MemberPool("Palpitoad", ("earthquake",), ("mudslap",), "Oran Berry"), SPACE.members[1]),
            single_use={}, names=NAMES,
        )
        with self.assertRaises(ValueError):
            MovesetSearch(_FakePool(), space, log=lambda _: None).run()


class CommandLineTests(unittest.TestCase):
    def test_tiny_end_to_end_run(self):
        from team_composition import run_moveset_planner

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "teams.json").write_text(json.dumps({
                "format_id": SETUP.format_id, "trainer": SETUP.trainer, "opponent_team": list(OPPONENT),
                "teams": [{"index": 1, "showdown_team": list(PLAYER)}],
            }), encoding="utf-8")
            (root / "space.json").write_text(json.dumps({
                "single_use": dict(SPACE.single_use), "names": NAMES, "items": dict(SPACE.items),
                "teams": [{"index": 1, "members": [
                    {"species": member.species, "moves": list(member.moves), "legal": list(member.legal),
                     "item": member.item}
                    for member in SPACE.members
                ]}],
            }), encoding="utf-8")
            arguments = [
                "run_moveset_planner", "--teams", str(root / "teams.json"), "--moveset-space", str(root / "space.json"),
                "--workers", "2", "--held-out-battles", "4", "--rounds", "1", "--plan-rounds", "1",
                "--moveset-screen-battles", "2", "--moveset-confirm-battles", "2", "--top-pairs", "1",
                "--death-pairs", "1", "--max-turns", "60", "--output", str(root / "out"),
            ]
            with mock.patch.object(sys, "argv", arguments), mock.patch("builtins.print"):
                run_moveset_planner.main()
            team_dir = root / "out" / "team1"
            for name in ("results.json", "plan.json", "plan.txt", "team.txt", "team.json", "examples.json",
                         "search-log.jsonl"):
                self.assertTrue((team_dir / name).exists(), name)
            results = json.loads((team_dir / "results.json").read_text(encoding="utf-8"))
            self.assertEqual([report["label"] for report in results["reports"]], ["start", "final"])
            final = TeamChoice(
                movesets=tuple(tuple(m) for m in results["movesets"]["final"]),
                items=tuple(results["items"]["final"]),
            )
            self.assertEqual(SPACE.violations(final), [])
            self.assertTrue(all(report["score"]["errors"] == 0 for report in results["reports"]))


if __name__ == "__main__":
    unittest.main()
