"""Regression checks for the Run & Bun evolution graph and resolver."""

from __future__ import annotations

import json
from pathlib import Path
import unittest

from value_estimator.evolution_resolver import (
    EvolutionState,
    load_catalogue,
    resolve_earliest_legal_forms,
)


HERE = Path(__file__).resolve().parent


class EvolutionCatalogueTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.catalogue = load_catalogue()

    def resolve(self, species: str, level_cap: int, **kwargs):
        return resolve_earliest_legal_forms(
            species,
            EvolutionState(level_cap=level_cap, **kwargs),
            self.catalogue,
        )

    def test_catalogue_is_fully_resolved(self) -> None:
        summary = self.catalogue["summary"]
        self.assertEqual(summary["documented_species"], 554)
        self.assertEqual(summary["documented_evolution_statements"], 302)
        self.assertEqual(summary["edges"], 305)
        self.assertEqual(summary["unresolved_statements"], 0)
        self.assertFalse(self.catalogue["unresolved_statements"])

    def test_level_chain_uses_current_cap(self) -> None:
        before = self.resolve("Bulbasaur", 15)
        self.assertEqual(before[0]["species"], "Bulbasaur")
        self.assertEqual(before[0]["pending_target"], "Ivysaur")
        middle = self.resolve("Bulbasaur", 16)
        self.assertEqual(middle[0]["species"], "Ivysaur")
        final = self.resolve("Bulbasaur", 32)
        self.assertEqual(final[0]["species"], "Venusaur")
        self.assertEqual(len(final[0]["path"]), 2)

    def test_item_branches_remain_separate_histories(self) -> None:
        unavailable = self.resolve("Pikachu", 50)
        self.assertEqual({outcome["pending_target"] for outcome in unavailable}, {"Raichu", "Raichu-Alola"})
        available = self.resolve(
            "Pikachu",
            50,
            available_items=frozenset({"Thunder Stone", "Sun Stone"}),
        )
        self.assertEqual({outcome["species"] for outcome in available}, {"Raichu", "Raichu-Alola"})

    def test_later_branch_is_not_deleted_by_available_sibling(self) -> None:
        outcomes = self.resolve("Slowpoke", 37)
        self.assertIn("Slowbro", {outcome["species"] for outcome in outcomes})
        waiting = next(outcome for outcome in outcomes if outcome["pending_target"] == "Slowking")
        self.assertEqual(waiting["species"], "Slowpoke")

    def test_explicit_branch_choice_can_wait(self) -> None:
        outcomes = self.resolve(
            "Gloom",
            50,
            available_items=frozenset({"Leaf Stone"}),
            branch_choices={"Gloom": "Bellossom"},
        )
        self.assertEqual(len(outcomes), 1)
        self.assertEqual(outcomes[0]["species"], "Gloom")
        self.assertEqual(outcomes[0]["pending_target"], "Bellossom")

    def test_stat_branch_can_be_determined(self) -> None:
        outcomes = self.resolve("Tyrogue", 20, attack=60, defense=40)
        self.assertEqual([outcome["species"] for outcome in outcomes], ["Hitmonlee"])

    def test_move_and_location_requirements(self) -> None:
        aipom = self.resolve("Aipom", 30, available_moves=frozenset({"Double Hit"}))
        self.assertEqual(aipom[0]["species"], "Ambipom")
        basculin = self.resolve(
            "Basculin", 30, accessible_locations=frozenset({"Abandoned Ship"})
        )
        self.assertEqual(basculin[0]["species"], "Basculegion")

    def test_koffing_does_not_gain_unintended_galar_branch(self) -> None:
        outcomes = self.resolve("Koffing", 35)
        self.assertEqual([outcome["species"] for outcome in outcomes], ["Weezing"])

    def test_branch_determinism_is_not_invented(self) -> None:
        toxel = [edge for edge in self.catalogue["edges"] if edge["source_species"] == "Toxel"]
        tyrogue = [edge for edge in self.catalogue["edges"] if edge["source_species"] == "Tyrogue"]
        self.assertEqual({edge["branch_determinism"] for edge in toxel}, {"unspecified_form_rule"})
        self.assertEqual({edge["branch_determinism"] for edge in tyrogue}, {"stat_comparison"})

    def test_every_source_resolves_without_cycles(self) -> None:
        edges = self.catalogue["edges"]
        state = EvolutionState(
            level_cap=100,
            available_items=frozenset(
                edge["requirements"]["item"] for edge in edges if edge["requirements"]["item"]
            ),
            available_moves=frozenset(
                edge["requirements"]["known_move"]
                for edge in edges
                if edge["requirements"]["known_move"]
            ),
            accessible_locations=frozenset(
                edge["requirements"]["location"]
                for edge in edges
                if edge["requirements"]["location"]
            ),
            environments=frozenset(
                edge["requirements"]["environment"]
                for edge in edges
                if edge["requirements"]["environment"]
            ),
        )
        for source in {edge["source_species"] for edge in edges}:
            with self.subTest(source=source):
                self.assertTrue(resolve_earliest_legal_forms(source, state, self.catalogue))


if __name__ == "__main__":
    unittest.main()
