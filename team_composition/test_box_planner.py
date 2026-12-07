from __future__ import annotations

import unittest

from battle_solver.fight_planner import ExecutorPool, FightSetup, SearchConfig
from team_composition.box_planner import (
    BoxCandidate, CandidateProfile, PartyConfig, PartySearch, build_box, profile_candidates, solo_score,
    starting_moves,
)
from value_estimator.legal_team_sampler import LegalTeamSampler

OPPONENTS = 2


def _profile(damage, incoming=(50.0, 50.0), faster=(True, False), priority=None, accuracy=None):
    return CandidateProfile(
        damage={move: tuple(row) for move, row in damage.items()},
        accuracy=accuracy or {move: 1.0 for move in damage},
        priority=priority or {move: 0 for move in damage},
        incoming=tuple(incoming),
        faster=tuple(faster),
    )


def _candidate(key, species, legal, token=None, candy=False):
    return BoxCandidate(
        key=key, token=token or key, species=species, level=22 if candy else 21, candy=candy,
        showdown={"name": species, "species": species, "ability": "Run Away", "nature": "Hardy",
                  "level": 22 if candy else 21, "ivs": {}, "evs": {}},
        legal=tuple(legal), sampled_moves=tuple(legal[:4]),
    )


class StartingMovesTests(unittest.TestCase):
    def test_greedy_coverage_then_status_fill(self):
        profile = _profile({
            "aircutter": (120, 40), "bugbite": (20, 30), "tackle": (15, 15),
            "detect": (0, 0), "growl": (0, 0), "quickattack": (15, 15),
        }, priority={"aircutter": 0, "bugbite": 0, "tackle": 0, "detect": 4, "growl": 0, "quickattack": 1})
        moves = starting_moves(profile, ("aircutter", "bugbite", "tackle", "detect", "growl", "quickattack"))
        self.assertEqual(moves[0], "aircutter")
        self.assertEqual(len(moves), 4)
        self.assertIn("detect", moves)  # the preferred status move fills a free slot
        self.assertNotIn("growl", moves)

    def test_excluded_tm_is_not_chosen(self):
        profile = _profile({"swagger": (0, 0), "aircutter": (80, 80), "tackle": (20, 20)})
        self.assertNotIn("swagger", starting_moves(profile, ("swagger", "aircutter", "tackle"), frozenset({"swagger"})))

    def test_solo_score_rewards_coverage_bulk_and_speed(self):
        strong = _profile({"aircutter": (100, 100)}, incoming=(10, 10), faster=(True, True))
        weak = _profile({"tackle": (10, 10)}, incoming=(90, 90), faster=(False, False))
        self.assertGreater(solo_score(strong, ("aircutter",)), solo_score(weak, ("tackle",)))


class _FakePool:
    """Parties with Yanmega win; the setup records which party was played."""

    def __init__(self):
        self.setup = FightSetup(player_team=(), opponent_team=({"species": "A"}, {"species": "B"}))
        self.battles_played = 0

    def evaluate_many(self, jobs):
        results = []
        for job in jobs:
            species = [member["species"] for member in job.setup.player_team]
            removed = 2 if "Yanmega" in species else 1
            results.append([
                {"seed": seed, "won": removed == 2, "opponentFainted": ["A", "B"][:removed], "playerFainted": [],
                 "deathPairs": [], "pairActions": {}, "rules": {}, "switches": 0, "turns": 5, "error": None}
                for seed in job.seeds
            ])
            self.battles_played += len(job.seeds)
        return results


class PartySearchTests(unittest.TestCase):
    def setUp(self):
        legal = ("tackle", "swagger")
        self.box = [_candidate(f"t{i}", f"Mon{i}", legal) for i in range(7)]
        self.box.append(_candidate("t7", "Yanmega", ("aircutter", "swagger")))
        self.box.append(_candidate("t0:candy", "Mon0Evolved", legal, token="t0", candy=True))
        self.box.append(_candidate("t1:candy", "Mon1Evolved", legal, token="t1", candy=True))
        self.profiles = {
            c.key: _profile({move: ((60, 60) if c.species != "Yanmega" else (5, 5)) if move == "tackle"
                             else ((5, 5) if move == "aircutter" else (0, 0)) for move in c.legal})
            for c in self.box
        }
        self.search = PartySearch(
            _FakePool(), self.box, self.profiles, ({"species": "A"}, {"species": "B"}), {"swagger": 1},
            {"tackle": "Tackle", "swagger": "Swagger", "aircutter": "Air Cutter"},
            SearchConfig(objective="nuzlocke"), PartyConfig(screen_battles=4, confirm_battles=8, iterations=3),
            log=lambda _: None,
        )

    def test_party_rules(self):
        self.assertTrue(self.search.legal(["t0", "t1", "t2", "t3", "t4", "t5"]))
        self.assertFalse(self.search.legal(["t0", "t0:candy", "t2", "t3", "t4", "t5"]))  # same box slot
        self.assertFalse(self.search.legal(["t0:candy", "t1:candy", "t2", "t3", "t4", "t5"]))  # one candy

    def test_single_use_tm_goes_to_one_member(self):
        party = self.search.ordered(["t0", "t1", "t2", "t3", "t4", "t5"])
        holders = [moves for moves in self.search.movesets(party) if "swagger" in moves]
        self.assertLessEqual(len(holders), 1)

    def test_search_brings_the_winning_member_in(self):
        start = ["t0", "t1", "t2", "t3", "t4", "t5"]  # Yanmega has the worst solo score, so it starts outside
        party, steps = self.search.run(start)
        self.assertIn("t7", party)
        self.assertTrue(self.search.legal(party))
        self.assertTrue(any(step.accepted for step in steps))
        space = self.search.moveset_space(party, {"Oran Berry": None})
        self.assertEqual(space.violations(space.start()), [])


class ProfileTests(unittest.TestCase):
    def test_move_scores_through_the_real_executor(self):
        member = {"name": "Yanmega", "species": "Yanmega", "ability": "Speed Boost", "nature": "Hardy", "level": 21,
                  "ivs": {}, "evs": {}}
        opponent = {"name": "Kubfu", "species": "Kubfu", "ability": "Inner Focus", "nature": "Hardy", "level": 20,
                    "moves": ["Brick Break", "Mega Punch"]}
        candidate = _candidate("t0", "Yanmega", ("aircutter", "tackle", "detect"))
        candidate = BoxCandidate(**{**candidate.__dict__, "showdown": member})
        setup = FightSetup(player_team=(member | {"moves": ["Tackle"]},), opponent_team=(opponent,))
        with ExecutorPool(setup, workers=2) as pool:
            profiles = profile_candidates(
                pool, [candidate], [opponent], {"aircutter": "Air Cutter", "tackle": "Tackle", "detect": "Detect"},
                "gen8runbun",
            )
        profile = profiles["t0"]
        self.assertGreater(profile.damage["aircutter"][0], profile.damage["tackle"][0])
        self.assertEqual(profile.damage["detect"][0], 0)
        self.assertEqual(profile.priority["detect"], 4)
        self.assertGreater(profile.incoming[0], 0)


class BuildBoxTests(unittest.TestCase):
    def test_boxes_follow_the_dupes_clause_unless_told_otherwise(self):
        sampler = LegalTeamSampler()
        checkpoint = sampler.checkpoint_state(27)

        def caught(box):
            return [sampler.evolution_family(c.species) for c in box if not c.candy]

        # Box seed 1 drew Staravia on Route 101 and again on Route 102 (boxes-v1).
        without = caught(build_box(sampler, checkpoint, 1, rare_candy=True, dupes_clause=False))
        self.assertLess(len(set(without)), len(without))
        families = caught(build_box(sampler, checkpoint, 1, rare_candy=True))
        self.assertEqual(len(set(families)), len(families))

    def test_run_boxes_offer_heart_scale_forms_within_the_fight_budget(self):
        sampler = LegalTeamSampler()
        # Run box seed 2 caught Yanma on Route 104 at level 5, without Ancient Power.
        for fight, scaled in ((7, False), (8, True), (27, True)):
            box = build_box(sampler, sampler.checkpoint_state(fight), 2, rare_candy=fight > 18, consistent=True)
            yanma = next(c for c in box if c.key == "route-104-south-encounter")
            self.assertEqual((yanma.species, yanma.scales, yanma.catch_level), ("Yanma", 0, 5))
            self.assertIn("ancientpower", yanma.relearn)
            variants = [c for c in box if c.token == "route-104-south-encounter" and c.scales]
            self.assertEqual(bool(variants), scaled, fight)
            for variant in variants:
                self.assertEqual((variant.species, variant.scales), ("Yanmega", 1))
                self.assertIn("ancientpower", variant.legal)
            for candidate in box:
                self.assertFalse(set(candidate.legal) & set(candidate.relearn))

    def test_rare_candy_variants_stay_on_the_members_own_branch(self):
        # Run box seed 41's Tyrogue (Dewford Town) is a Hitmonchan by fight 27 (its stats); its
        # candy variant must not be another Hitmon.
        sampler = LegalTeamSampler()
        box = build_box(sampler, sampler.checkpoint_state(27), 41, rare_candy=True, consistent=True)
        forms = {c.species for c in box if c.token == "dewford-town-encounter"}
        self.assertEqual(forms & {"Hitmonlee", "Hitmonchan", "Hitmontop"}, {"Hitmonchan"}, forms)


class HeartScaleTests(unittest.TestCase):
    def test_starting_moves_spend_at_most_the_budget(self):
        profile = _profile({"uturn": (90, 90), "steelroller": (80, 80), "nuzzle": (20, 20), "tickle": (0, 0)})
        legal, relearn = ("nuzzle", "tickle"), ("uturn", "steelroller")
        self.assertEqual(set(starting_moves(profile, legal, relearn=relearn)), {"nuzzle", "tickle"})
        one = starting_moves(profile, legal, relearn=relearn, relearn_budget=1)
        self.assertEqual(sum(move in relearn for move in one), 1)
        self.assertIn("uturn", one)

    def test_party_and_movesets_share_the_fight_heart_scales(self):
        def candidate(key, species, legal, relearn=(), scales=0, token=None):
            return BoxCandidate(**{**_candidate(key, species, legal, token=token).__dict__,
                                   "relearn": tuple(relearn), "scales": scales})

        box = [candidate(f"t{i}", f"Mon{i}", ("tackle",), relearn=("uturn",)) for i in range(6)]
        box.append(candidate("t0:scale:mon0evolved", "Mon0Evolved", ("tackle",), scales=1, token="t0"))
        box.append(candidate("t1:scale:mon1evolved", "Mon1Evolved", ("tackle",), scales=1, token="t1"))
        profiles = {c.key: _profile({"tackle": (30, 30), "uturn": (60, 60)}) for c in box}
        search = PartySearch(
            _FakePool(), box, profiles, ({"species": "A"}, {"species": "B"}), {},
            {"tackle": "Tackle", "uturn": "U-turn"}, SearchConfig(objective="nuzlocke"), log=lambda _: None,
            heart_scales=1,
        )
        self.assertTrue(search.legal(["t0:scale:mon0evolved", "t2", "t3", "t4", "t5"]))
        self.assertFalse(search.legal(["t0:scale:mon0evolved", "t1:scale:mon1evolved", "t2", "t3"]))
        party = ["t0", "t1", "t2", "t3", "t4", "t5"]
        movesets = search.movesets(party)
        self.assertEqual(sum("uturn" in moves for moves in movesets), 1)  # one scale, one relearn
        evolved = ["t0:scale:mon0evolved", "t1", "t2", "t3", "t4", "t5"]
        self.assertFalse(any("uturn" in moves for moves in search.movesets(evolved)))  # the evolution took it
        space = search.moveset_space(party, {})
        self.assertEqual(space.violations(space.start()), [])
        self.assertEqual(space.heart_scales, 1)


if __name__ == "__main__":
    unittest.main()
