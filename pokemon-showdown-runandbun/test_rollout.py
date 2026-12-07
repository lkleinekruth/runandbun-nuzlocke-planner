from __future__ import annotations

import json
from pathlib import Path
import unittest
import uuid

from rollout.campaign import (
    CampaignState,
    STATS,
    level_up_moves,
    load_fixture,
    load_opponent_team,
)
from rollout.import_trainers import DEFAULT_SOURCE, import_trainers, parse_pokemon
from rollout.run_first_ten import player_choice


class TrainerImportTests(unittest.TestCase):
    def test_parses_item_moves_nature_and_ability(self) -> None:
        pokemon = parse_pokemon(
            "Carvanha Lv.11 @Oran Berry: Bite, Water Pulse, Aqua Jet, Poison Fang "
            "[Naive|Rough Skin]"
        )
        self.assertIsNotNone(pokemon)
        assert pokemon is not None
        self.assertEqual(pokemon.species, "Carvanha")
        self.assertEqual(pokemon.level, 11)
        self.assertEqual(pokemon.item, "Oran Berry")
        self.assertEqual(
            pokemon.moves, ("Bite", "Water Pulse", "Aqua Jet", "Poison Fang")
        )
        self.assertEqual(pokemon.nature, "Naive")
        self.assertEqual(pokemon.ability, "Rough Skin")

    def test_imports_source_and_resolves_all_first_ten_fights(self) -> None:
        database = (
            Path(__file__).parent
            / "rollout"
            / "data"
            / f"test-trainers-{uuid.uuid4().hex}.sqlite3"
        )
        try:
            counts = import_trainers(DEFAULT_SOURCE, database)
            self.assertEqual(counts, (447, 1851))

            fixture = load_fixture()
            leads = []
            for fight in fixture.fights:
                _, team = load_opponent_team(database, fight)
                self.assertTrue(team)
                leads.append(team[0]["species"])
            self.assertEqual(
                leads,
                [
                    "Treecko",
                    "Poochyena",
                    "Grubbin",
                    "Skiddo",
                    "Swirlix",
                    "Krabby",
                    "Magikarp",
                    "Minccino",
                    "Carvanha",
                    "Staryu",
                ],
            )
        finally:
            database.unlink(missing_ok=True)


class CampaignFixtureTests(unittest.TestCase):
    def test_uses_run_and_bun_level_up_moves_at_the_fight_level(self) -> None:
        self.assertEqual(level_up_moves("Mudkip", 5), ("Tackle", "Growl", "Water Gun"))
        self.assertEqual(level_up_moves("Lillipup", 5), ("Leer", "Tackle", "Odor Sleuth"))
        self.assertEqual(level_up_moves("Growlithe", 5), ("Ember", "Bite"))
        self.assertEqual(level_up_moves("Gossifleur", 5), ("Leafage", "Sing", "Rapid Spin"))
        self.assertEqual(level_up_moves("Treecko", 5), ("Absorb", "Leer", "Pound"))

    def test_roster_grows_and_player_sets_use_requested_spreads(self) -> None:
        fixture = load_fixture()
        campaign = CampaignState(fixture)
        parties = []
        for fight in fixture.fights:
            campaign.unlock_for_fight(fight)
            parties.append(campaign.party_for_fight(fight, level=13))

        self.assertEqual(len(campaign.roster), 8)
        self.assertEqual(
            [member["species"] for member in campaign.roster],
            [
                "Mudkip",
                "Lillipup",
                "Growlithe",
                "Gossifleur",
                "Starly",
                "Paras",
                "Tyrogue",
                "Staryu",
            ],
        )
        for member in parties[-1]:
            self.assertEqual(member["level"], 13)
            self.assertEqual(member["ivs"], {stat: 31 for stat in STATS})
            self.assertEqual(member["evs"], {stat: 0 for stat in STATS})

        first_fight = CampaignState(fixture)
        first_fight.unlock_for_fight(fixture.fights[0])
        moves = {
            member["species"]: tuple(member["moves"])
            for member in first_fight.party_for_fight(fixture.fights[0], level=5)
        }
        self.assertEqual(moves["Mudkip"], ("Tackle", "Growl", "Water Gun"))
        self.assertNotIn("Mud-Slap", moves["Mudkip"])

    def test_fixture_is_valid_json_with_ten_numbered_fights(self) -> None:
        fixture_path = Path(__file__).parent / "rollout" / "first_ten.json"
        raw = json.loads(fixture_path.read_text(encoding="utf-8"))
        self.assertEqual([fight["number"] for fight in raw["fights"]], list(range(1, 11)))
        self.assertEqual(
            [fight["level_cap"] for fight in raw["fights"]],
            [12, 12, 12, 12, 12, 12, 12, 12, 12, 17],
        )

    def test_first_fight_uses_level_twelve_movesets(self) -> None:
        fixture = load_fixture()
        fight = fixture.fights[0]
        campaign = CampaignState(fixture)
        campaign.unlock_for_fight(fight)
        party = campaign.party_for_fight(fight, fight.level_cap)
        moves = {member["species"]: member["moves"] for member in party}

        self.assertTrue(all(member["level"] == 12 for member in party))
        self.assertEqual(
            moves["Growlithe"], ["Bite", "Covet", "Odor Sleuth", "Flame Wheel"]
        )
        self.assertEqual(
            moves["Mudkip"], ["Growl", "Water Gun", "Mud Slap", "Rock Throw"]
        )


class PlaceholderPolicyTests(unittest.TestCase):
    def test_selects_first_legal_move(self) -> None:
        request = {
            "active": [
                {
                    "moves": [
                        {"move": "Tackle", "disabled": True, "pp": 10},
                        {"move": "Bite", "disabled": False, "pp": 20},
                    ]
                }
            ]
        }
        self.assertEqual(player_choice(request), "move 2")

    def test_selects_first_healthy_bench_member(self) -> None:
        request = {
            "forceSwitch": [True],
            "side": {
                "pokemon": [
                    {"active": True, "condition": "0 fnt"},
                    {"active": False, "condition": "0 fnt"},
                    {"active": False, "condition": "12/20"},
                ]
            },
        }
        self.assertEqual(player_choice(request), "switch 3")


if __name__ == "__main__":
    unittest.main()
