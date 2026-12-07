import unittest

from value_estimator.moveset_candidate_pool import (
    build_candidate_pool,
    candidate_priority,
    coverage_summary,
    marginal_super_effective_coverage,
)


class MovesetCandidatePoolTests(unittest.TestCase):
    def test_preserves_lower_score_new_type_coverage(self):
        moves = [
            {"move_id": "water1", "type": "Water", "category": "Special", "automatic_score": 100, "role_tags": "damage"},
            {"move_id": "water2", "type": "Water", "category": "Special", "automatic_score": 90, "role_tags": "damage"},
            {"move_id": "ice1", "type": "Ice", "category": "Special", "automatic_score": 55, "role_tags": "damage"},
        ]
        ids = {move["move_id"] for move in build_candidate_pool(moves, attacks_per_type_and_category=1, global_attacks=1)}
        self.assertEqual(ids, {"water1", "ice1"})

    def test_preserves_status_roles_despite_low_scalar_scores(self):
        moves = [
            {"move_id": "attack", "type": "Normal", "category": "Physical", "automatic_score": 100, "role_tags": "damage"},
            {"move_id": "recover", "type": "Normal", "category": "Status", "general_score": 20, "role_tags": "recovery"},
            {"move_id": "agility", "type": "Psychic", "category": "Status", "general_score": 10, "role_tags": "setup|control"},
        ]
        ids = {move["move_id"] for move in build_candidate_pool(moves)}
        self.assertEqual(ids, {"attack", "recover", "agility"})

    def test_newly_learned_move_gets_temporary_candidate_priority(self):
        moves = [
            {"move_id": "old", "type": "Water", "category": "Special", "automatic_score": 80},
            {"move_id": "new", "type": "Water", "category": "Special", "automatic_score": 74},
        ]
        pool = build_candidate_pool(
            moves,
            attacks_per_type_and_category=1,
            global_attacks=0,
            newly_learned_move_ids={"new"},
        )
        self.assertEqual([move["move_id"] for move in pool], ["new"])

    def test_search_priority_adjustment_can_demote_a_contextual_move(self):
        contextual = {
            "move_id": "contextual",
            "automatic_score": 80,
            "search_priority_adjustment": -35,
        }
        ordinary = {"move_id": "ordinary", "automatic_score": 60}
        self.assertLess(candidate_priority(contextual), candidate_priority(ordinary))

    def test_coverage_summary_and_marginal_gain(self):
        fire = {
            "move_id": "fire", "type": "Fire", "category": "Special",
            "coverage_super_effective_types": "Bug|Grass|Ice|Steel",
        }
        water = {
            "move_id": "water", "type": "Water", "category": "Special",
            "coverage_super_effective_types": "Fire|Ground|Rock",
        }
        summary = coverage_summary([fire, water])
        self.assertEqual(summary["distinct_attacking_types"], ["Fire", "Water"])
        self.assertEqual(marginal_super_effective_coverage(water, [fire]), 3)


if __name__ == "__main__":
    unittest.main()
