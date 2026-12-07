from __future__ import annotations

import unittest

from rollout.campaign import FightFixture
from rollout.gauntlet import (
    carryover_from_state,
    load_museum_gauntlet,
    run_gauntlet,
)


class GauntletTests(unittest.TestCase):
    def test_serialized_battle_order_is_restored_to_original_team_order(self) -> None:
        def member(species: str, hp: int) -> dict[str, object]:
            return {
                "set": {"species": species, "item": "Oran Berry"},
                "hp": hp,
                "maxhp": 40,
                "status": "",
                "item": "oranberry",
                "ateBerry": False,
                "moveSlots": [{"id": "tackle", "pp": 30}],
            }

        state = {
            "sides": [{
                # The second original member is currently in the active slot.
                "team": "213",
                "pokemon": [member("Bulbasaur", 20), member("Pikachu", 0), member("Squirtle", 40)],
            }]
        }
        carryover = carryover_from_state(state)
        self.assertEqual(
            [pokemon.species for pokemon in carryover.pokemon],
            ["Pikachu", "Bulbasaur", "Squirtle"],
        )

    def test_eaten_berry_stays_consumed_but_battle_only_item_loss_does_not(self) -> None:
        state = {
            "sides": [{
                "team": "12",
                "pokemon": [
                    {
                        "set": {"species": "Pikachu", "item": "Oran Berry"},
                        "hp": 20,
                        "maxhp": 40,
                        "status": "",
                        "item": "",
                        "ateBerry": True,
                        "moveSlots": [{"id": "tackle", "pp": 30}],
                    },
                    {
                        "set": {"species": "Bulbasaur", "item": "Silk Scarf"},
                        "hp": 30,
                        "maxhp": 40,
                        "status": "",
                        "item": "",
                        "itemKnockedOff": True,
                        "ateBerry": False,
                        "moveSlots": [{"id": "tackle", "pp": 30}],
                    },
                ],
            }]
        }
        carryover = carryover_from_state(state)
        self.assertEqual(carryover.pokemon[0].item, "")
        self.assertEqual(carryover.pokemon[1].item, "silkscarf")

    def test_linked_battle_keeps_fainted_lead_and_used_pp(self) -> None:
        team = [
            {
                "species": "Golem",
                "level": 100,
                "ability": "Rock Head",
                "moves": ["Explosion"],
                "item": "Silk Scarf",
            },
            {
                "species": "Pikachu",
                "level": 100,
                "ability": "Static",
                "moves": ["Thunderbolt"],
                "item": "Oran Berry",
            },
        ]
        fights = tuple(
            (
                FightFixture(number, "Test", f"Weak Trainer {number}", None, (), 1),
                [{
                    "species": "Magikarp",
                    "level": 1,
                    "ability": "Swift Swim",
                    "moves": ["Splash"],
                }],
            )
            for number in (1, 2)
        )
        results = run_gauntlet("gen8runbun", fights, team, seed=4, max_turns=10)

        self.assertEqual([result.winner for result in results], ["Player", "Player"])
        self.assertEqual(results[0].player_party, results[1].player_party)
        self.assertEqual(results[0].carryover.pokemon[0].hp, 0)
        self.assertEqual(results[1].carryover.pokemon[0].hp, 0)
        self.assertEqual(results[0].carryover.pokemon[1].moves[0].pp - 1,
                         results[1].carryover.pokemon[1].moves[0].pp)
        self.assertEqual(results[1].carryover.pokemon[1].item, "oranberry")

    def test_museum_gauntlet_uses_verified_story_order(self) -> None:
        fights = load_museum_gauntlet()
        self.assertEqual([fight.number for fight, _ in fights], [19, 20])
        self.assertEqual([fight.lead_species for fight, _ in fights], ["Murkrow", "Mareanie"])


if __name__ == "__main__":
    unittest.main()
