from __future__ import annotations

from dataclasses import replace
import math
import random
import unittest

from rollout.campaign import FightFixture, load_opponent_team
from rollout.import_trainers import DEFAULT_DATABASE
from battle_runtime import initial_battle_state
from value_estimator.legal_team_sampler import (
    NATURE_ATTACK_DEFENSE,
    LegalTeamSampler,
    NATURES,
    PROTOTYPE_MOVE_PRIORITY_ADJUSTMENTS,
    hidden_power_type,
    stat_value,
    to_id,
)


class LegalTeamSamplerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sampler = LegalTeamSampler()

    def test_may_checkpoint_contains_only_the_starter(self) -> None:
        state = self.sampler.checkpoint_state(1)
        self.assertEqual(
            [source["id"] for source in state.acquisition_sources],
            ["littleroot-starter"],
        )
        team = self.sampler.sample_team(1, seed=17)
        self.assertEqual(len(team.roster), 1)
        self.assertEqual(team.roster[0].acquisition_token, "littleroot-starter")
        self.assertIn(team.roster[0].encountered_species, {"Turtwig", "Chimchar", "Piplup"})

    def test_poke_ball_unlocks_make_early_tokens_legal_for_fight_two(self) -> None:
        state = self.sampler.checkpoint_state(2)
        self.assertEqual(
            {source["id"] for source in state.acquisition_sources},
            {
                "littleroot-starter",
                "littleroot-town-fishing-encounter",
                "route-101-encounter",
                "oldale-town-encounter",
                "route-103-encounter",
                "route-102-encounter",
            },
        )

    def test_route_104_token_adds_fishing_outcomes_without_adding_a_second_catch(self) -> None:
        fight_six = self.sampler.checkpoint_state(6)
        source_six = next(
            source for source in fight_six.acquisition_sources
            if source["id"] == "route-104-south-encounter"
        )
        self.assertEqual(len(self.sampler.legal_outcomes(source_six, fight_six)), 11)
        self.assertNotIn("Horsea", self.sampler.legal_outcomes(source_six, fight_six))

        fight_seven = self.sampler.checkpoint_state(7)
        source_seven = next(
            source for source in fight_seven.acquisition_sources
            if source["id"] == "route-104-south-encounter"
        )
        self.assertEqual(len(self.sampler.legal_outcomes(source_seven, fight_seven)), 16)
        self.assertIn("Horsea", self.sampler.legal_outcomes(source_seven, fight_seven))

    def test_checkpoint_resources_obey_strict_available_after_semantics(self) -> None:
        self.assertNotIn("rockblast", self.sampler.checkpoint_state(11).available_move_resources)
        self.assertIn("rockblast", self.sampler.checkpoint_state(12).available_move_resources)
        self.assertNotIn("hiddenpower", self.sampler.checkpoint_state(17).available_move_resources)
        self.assertIn("hiddenpower", self.sampler.checkpoint_state(18).available_move_resources)
        self.assertNotIn("seismictoss", self.sampler.checkpoint_state(27).available_move_resources)

    def test_optional_and_gauntlet_metadata_are_preserved(self) -> None:
        self.assertTrue(self.sampler.checkpoint_state(18).optional)
        self.assertEqual(self.sampler.checkpoint_state(19).gauntlet_id, "museum-aqua-1-2")
        self.assertEqual(self.sampler.checkpoint_state(20).gauntlet_id, "museum-aqua-1-2")

    def test_seeded_sampling_is_reproducible(self) -> None:
        first = self.sampler.sample_team(27, seed=20260820).to_dict()
        second = self.sampler.sample_team(27, seed=20260820).to_dict()
        self.assertEqual(first, second)

    def test_forced_outcome_is_legal_and_is_kept_in_the_party(self) -> None:
        team = self.sampler.sample_team(
            27,
            seed=4,
            party_size=1,
            forced_outcomes={"route-104-south-encounter": "Weedle"},
        )
        self.assertEqual(team.party[0].acquisition_token, "route-104-south-encounter")
        self.assertEqual(team.party[0].encountered_species, "Weedle")
        self.assertEqual(team.party[0].species, "Beedrill")

    def test_late_method_outcome_cannot_be_forced_early(self) -> None:
        with self.assertRaisesRegex(ValueError, "not a legal outcome"):
            self.sampler.sample_team(
                6,
                seed=1,
                forced_outcomes={"route-104-south-encounter": "Horsea"},
            )

    def test_one_realization_per_acquisition_token(self) -> None:
        team = self.sampler.sample_team(27, seed=99)
        tokens = [member.acquisition_token for member in team.roster]
        self.assertEqual(len(tokens), len(set(tokens)))
        self.assertEqual(len(team.party), 6)

    def test_movesets_are_legal_bounded_and_showdown_ready(self) -> None:
        team = self.sampler.sample_team(27, seed=9)
        for member in team.roster:
            self.assertGreaterEqual(len(member.moves), 1)
            self.assertLessEqual(len(member.moves), 4)
            self.assertTrue(member.ability)
            self.assertEqual(member.level, 21)
            self.assertEqual(len(member.to_showdown_set()["moves"]), len(member.moves))

    def test_ordinary_acquisitions_never_sample_hidden_abilities(self) -> None:
        for seed in range(20):
            team = self.sampler.sample_team(27, seed=seed)
            self.assertTrue(team.roster)
            self.assertTrue(
                all(member.ability_slot in {"1", "2"} for member in team.roster)
            )

    def test_both_normal_ability_slots_can_occur_naturally(self) -> None:
        observed = {
            self.sampler.sample_team(
                2,
                seed=seed,
                party_size=1,
                forced_outcomes={"route-101-encounter": "Lillipup"},
            ).party[0].ability
            for seed in range(20)
        }
        # Run & Bun's documented slots: Vital Spirit / Run Away; never the hidden Scrappy.
        self.assertEqual(observed, {"Vital Spirit", "Run Away"})

    def test_abilities_follow_the_run_and_bun_document(self) -> None:
        # the Showdown mod kept vanilla abilities (Litleo's Rivalry, Yanma's Speed Boost in slot 1).
        abilities = self.sampler.abilities
        self.assertEqual(abilities["litleo"], {"1": "Unnerve"})
        self.assertEqual(abilities["yanma"], {"1": "Compound Eyes", "hidden": "Speed Boost"})
        self.assertEqual(abilities["luxio"], {"1": "Intimidate", "hidden": "Guts"})
        self.assertFalse(any("Rivalry" in slots.values() for slots in abilities.values()))

    def test_natures_and_ivs_vary_while_evs_remain_zero(self) -> None:
        samples = [
            self.sampler.sample_team(
                1,
                seed=seed,
                forced_outcomes={"littleroot-starter": "Turtwig"},
            ).party[0]
            for seed in range(20)
        ]
        self.assertGreater(len({member.nature for member in samples}), 1)
        self.assertTrue(all(member.nature in NATURES for member in samples))
        self.assertGreater(
            len({tuple(member.ivs.values()) for member in samples}),
            1,
        )
        self.assertTrue(
            all(0 <= iv <= 31 for member in samples for iv in member.ivs.values())
        )
        self.assertTrue(
            all(ev == 0 for member in samples for ev in member.evs.values())
        )

    def test_hidden_power_type_uses_iv_parity(self) -> None:
        self.assertEqual(hidden_power_type({stat: 0 for stat in ("hp", "atk", "def", "spa", "spd", "spe")}), "Fighting")
        self.assertEqual(hidden_power_type({stat: 31 for stat in ("hp", "atk", "def", "spa", "spd", "spe")}), "Dark")

    def test_item_allocation_respects_inventory_and_showdown_output(self) -> None:
        fight = FightFixture(27, "Dewford Gym", "Leader Brawly", "Kubfu", (), 21)
        _, opponent = load_opponent_team(DEFAULT_DATABASE, fight)
        sampled = self.sampler.sample_team(27, seed=10)
        equipped = self.sampler.apply_items(sampled, opponent)
        legal_inventory = self.sampler._item_inventory(equipped.checkpoint)
        assigned = {}
        for member in equipped.party:
            if member.held_item:
                assigned[member.held_item] = assigned.get(member.held_item, 0) + 1
                self.assertEqual(member.to_showdown_set()["item"], member.held_item)
        self.assertTrue(assigned)
        self.assertTrue(
            all(quantity <= legal_inventory[item] for item, quantity in assigned.items())
        )

    def test_cheri_berry_responds_to_opponent_paralysis_moves(self) -> None:
        fight = FightFixture(8, "Route 104 (South)", "Lady Cindy", None, (), 12)
        _, opponent = load_opponent_team(DEFAULT_DATABASE, fight)
        equipped = self.sampler.apply_items(
            self.sampler.sample_team(8, seed=22),
            opponent,
        )
        self.assertIn("Cheri Berry", {member.held_item for member in equipped.party})

    def test_unlocked_berry_bushes_are_unlimited(self) -> None:
        inventory = self.sampler._item_inventory(self.sampler.checkpoint_state(8))
        self.assertTrue(math.isinf(inventory["Oran Berry"]))
        self.assertTrue(math.isinf(inventory["Pecha Berry"]))
        self.assertTrue(math.isinf(inventory["Cheri Berry"]))
        self.assertTrue(math.isinf(inventory["Chesto Berry"]))

    def test_single_use_move_inventory_covers_only_tm_and_hm_before_brawly(self) -> None:
        inventory = self.sampler._single_use_move_inventory(self.sampler.checkpoint_state(27))
        self.assertEqual(
            dict(inventory),
            {"rockblast": 1, "defog": 1, "flash": 1, "swagger": 1},
        )
        # Tutor moves are unlimited-use (paid, not consumed), so they must
        # never be treated as a scarce single-copy resource.
        self.assertNotIn("hiddenpower", inventory)
        self.assertNotIn("secretpower", inventory)

    def test_reconcile_resolves_a_forced_single_use_move_collision(self) -> None:
        team = self.sampler.sample_team(27, seed=13)
        self.assertGreaterEqual(len(team.party), 2)
        party = list(team.party)
        # Force an illegal double-Swagger collision: only one TM37 exists
        # pre-Brawly, so two party members can never both legally know it.
        for index in (0, 1):
            member = party[index]
            move_ids = ("swagger",) + member.move_ids[1:]
            party[index] = replace(
                member,
                legal_move_ids=tuple(sorted(set(member.legal_move_ids) | {"swagger"})),
                move_ids=move_ids,
                move_types=("Normal",) + member.move_types[1:],
                moves=("Swagger",) + member.moves[1:],
            )
        collided_team = replace(team, party=tuple(party))
        resolved = self.sampler.reconcile_single_use_moves(collided_team, seed=5)
        holders = [
            index for index, member in enumerate(resolved.party)
            if "swagger" in member.move_ids
        ]
        self.assertLessEqual(len(holders), 1)
        self.assertFalse(
            "swagger" in resolved.party[0].move_ids
            and "swagger" in resolved.party[1].move_ids
        )
        for index in (0, 1):
            if index not in holders:
                self.assertNotIn("swagger", resolved.party[index].legal_move_ids)
                self.assertTrue(resolved.party[index].moves)

    def test_reconcile_never_lets_two_party_members_share_a_single_use_move(self) -> None:
        for seed in range(30):
            team = self.sampler.sample_team(27, seed=seed)
            resolved = self.sampler.reconcile_single_use_moves(team, seed=seed)
            counts: dict[str, int] = {}
            for member in resolved.party:
                for move_id in member.move_ids:
                    counts[move_id] = counts.get(move_id, 0) + 1
            inventory = self.sampler._single_use_move_inventory(resolved.checkpoint)
            for move_id, quantity in inventory.items():
                with self.subTest(seed=seed, move_id=move_id):
                    self.assertLessEqual(counts.get(move_id, 0), quantity)

    def test_reconcile_then_apply_items_uses_the_reconciled_moveset(self) -> None:
        fight = FightFixture(27, "Dewford Gym", "Leader Brawly", "Kubfu", (), 21)
        _, opponent = load_opponent_team(DEFAULT_DATABASE, fight)
        team = self.sampler.sample_team(27, seed=13)
        reconciled = self.sampler.reconcile_single_use_moves(team, seed=5)
        equipped = self.sampler.apply_items(reconciled, opponent)
        for member in equipped.party:
            if member.held_item:
                self.assertEqual(member.to_showdown_set()["item"], member.held_item)

    def test_context_dependent_moves_have_reduced_prototype_priority(self) -> None:
        self.assertEqual(
            PROTOTYPE_MOVE_PRIORITY_ADJUSTMENTS,
            {
                "hiddenpower": -50.0,
                "naturepower": -50.0,
                "secretpower": -60.0,
                "swagger": -50.0,
            },
        )

    def test_movesets_explore_but_remain_seed_reproducible(self) -> None:
        movesets = {
            self.sampler.sample_team(
                1,
                seed=seed,
                forced_outcomes={"littleroot-starter": "Turtwig"},
            ).party[0].move_ids
            for seed in range(20)
        }
        self.assertGreater(len(movesets), 1)

    def test_stab_adds_half_of_immediate_damage_to_move_priority(self) -> None:
        tackle = self.sampler.move_ranking["tackle"]
        neutral = self.sampler._prototype_move_score(tackle, "Normal", ("Water",), set())
        stab = self.sampler._prototype_move_score(tackle, "Normal", ("Normal",), set())
        self.assertEqual(stab - neutral, 0.5 * float(tackle["immediate_safe"]))

    def test_silk_scarf_is_slanted_toward_the_stronger_normal_attack(self) -> None:
        member = self.sampler.sample_team(10, seed=5).party[0]
        weak = replace(
            member,
            move_ids=("scratch",),
            move_types=("Normal",),
            moves=("Scratch",),
        )
        strong = replace(
            member,
            move_ids=("secretpower",),
            move_types=("Normal",),
            moves=("Secret Power",),
        )
        self.assertGreater(
            self.sampler._item_suitability("Silk Scarf", strong, {}),
            self.sampler._item_suitability("Silk Scarf", weak, {}),
        )

    def test_every_documented_outcome_can_build_at_its_first_legal_fight(self) -> None:
        rng = random.Random(1234)
        for source in self.sampler.progression["acquisition_sources"]:
            for outcome in source["outcomes"]:
                fight = int(outcome["available_after_fight"]) + 1
                state = self.sampler.checkpoint_state(fight)
                member = self.sampler._build_member(
                    source, str(outcome["species"]), state, rng
                )
                with self.subTest(token=source["id"], species=outcome["species"]):
                    self.assertTrue(member.moves)
                    self.assertTrue(member.ability)
                    self.assertEqual(
                        to_id(member.encountered_species),
                        to_id(str(outcome["species"])),
                    )

    def test_sampled_brawly_team_is_accepted_by_showdown(self) -> None:
        sample = self.sampler.sample_team(27, seed=42)
        fight = FightFixture(
            number=27,
            location="Dewford Gym",
            trainer="Leader Brawly",
            lead_species="Kubfu",
            unlocks=(),
            level_cap=21,
        )
        _, opponent = load_opponent_team(DEFAULT_DATABASE, fight)
        sample = self.sampler.apply_items(sample, opponent)
        battle, client, state = initial_battle_state(
            "gen8runbun",
            42,
            fight.trainer,
            sample.showdown_team(),
            opponent,
        )
        try:
            info = client.solver_state(state, "p1")
            self.assertEqual(info["playerRemaining"], 6)
            self.assertEqual(info["opponentRemaining"], 6)
            self.assertTrue(info["actions"])
        finally:
            battle.close()

    def test_prinplup_does_not_evolve_at_the_brawly_level_cap(self) -> None:
        # The documentation repeats Piplup's "Evolves at level 16" under
        # Prinplup; the catalogue corrects it to 36 (evolution_paths.json).
        roster = self.sampler.sample_roster(
            27, random.Random(5), {"littleroot-starter": "Piplup"}
        )
        self.assertEqual(roster[0].species, "Prinplup")


class DupesClauseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.sampler = LegalTeamSampler()
        cls.brawly = cls.sampler.checkpoint_state(27)

    def _families(self, roster) -> list[str]:
        return [self.sampler.evolution_family(member.encountered_species) for member in roster]

    def _tokens(self, *outcome_lists: tuple[str, ...]):
        return replace(self.brawly, acquisition_sources=tuple(
            {
                "id": f"token-{index}",
                "location": f"Area {index}",
                "outcomes": [{"species": species, "available_after_fight": 0} for species in outcomes],
            }
            for index, outcomes in enumerate(outcome_lists)
        ))

    def test_families_join_stages_and_forms_but_not_different_species(self) -> None:
        family = self.sampler.evolution_family
        self.assertEqual(family("Tympole"), family("Seismitoad"))
        self.assertEqual(family("Tyrogue"), family("Hitmontop"))
        self.assertEqual(family("Zigzagoon-Galar"), family("Linoone"))
        self.assertEqual(family("Shellos-East"), family("Gastrodon"))
        self.assertNotEqual(family("Nidoran-F"), family("Nidoran-M"))
        self.assertNotEqual(family("Tympole"), family("Lotad"))

    def test_no_box_repeats_a_family(self) -> None:
        for seed in range(40):
            roster = self.sampler.sample_roster(27, random.Random(seed), dupes_clause=True)
            families = self._families(roster)
            self.assertEqual(len(families), len(set(families)), seed)

    def test_a_box_without_dupes_is_the_box_the_seed_gives_without_the_clause(self) -> None:
        unchanged = 0
        for seed in range(40):
            plain = self.sampler.sample_roster(27, random.Random(seed))
            if len(set(self._families(plain))) < len(plain):
                continue
            unchanged += 1
            with_clause = self.sampler.sample_roster(27, random.Random(seed), dupes_clause=True)
            self.assertEqual(with_clause, plain, seed)
        self.assertGreater(unchanged, 0)

    def test_a_dupe_is_redrawn_among_new_families(self) -> None:
        state = self._tokens(("Tympole",), ("Tympole", "Lotad", "Surskit"))
        seen = set()
        for seed in range(60):
            roster = self.sampler.sample_roster(state, random.Random(seed), dupes_clause=True)
            self.assertEqual(roster[0].encountered_species, "Tympole")
            seen.add(roster[1].encountered_species)
        self.assertEqual(seen, {"Lotad", "Surskit"})

    def test_a_token_whose_outcomes_are_all_dupes_yields_nothing(self) -> None:
        state = self._tokens(("Tympole",), ("Tympole",), ("Lotad",))
        roster = self.sampler.sample_roster(state, random.Random(1), dupes_clause=True)
        self.assertEqual([member.acquisition_token for member in roster], ["token-0", "token-2"])

    def test_forced_outcomes_claim_their_family_before_earlier_tokens(self) -> None:
        state = self._tokens(("Tympole", "Lotad"), ("Tympole", "Surskit"))
        for seed in range(20):
            roster = self.sampler.sample_roster(
                state, random.Random(seed), {"token-1": "Tympole"}, dupes_clause=True
            )
            self.assertEqual([member.encountered_species for member in roster], ["Lotad", "Tympole"])
        with self.assertRaisesRegex(ValueError, "dupes clause"):
            self.sampler.sample_roster(
                state, random.Random(0), {"token-0": "Tympole", "token-1": "Tympole"}, dupes_clause=True
            )


class RunBoxTests(unittest.TestCase):
    """`sample_run_box`: one run's box, the same catches at every fight."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.sampler = LegalTeamSampler()

    @staticmethod
    def _identity(roster):
        return [
            (m.acquisition_token, m.encountered_species, m.nature, tuple(sorted(m.ivs.items())), m.ability_slot)
            for m in roster
        ]

    def test_a_later_box_keeps_every_earlier_catch(self) -> None:
        for seed in range(12):
            previous = []
            for fight in range(1, 28):
                identity = self._identity(self.sampler.sample_run_box(fight, seed))
                self.assertEqual(identity[: len(previous)], previous, (seed, fight))
                previous = identity

    def test_members_evolve_and_level_with_the_fight(self) -> None:
        early = {m.acquisition_token: m for m in self.sampler.sample_run_box(10, 3)}
        late = {m.acquisition_token: m for m in self.sampler.sample_run_box(27, 3)}
        for token, member in early.items():
            self.assertEqual(member.level, 17)
            self.assertEqual(late[token].level, 21)
            self.assertEqual(
                self.sampler.evolution_family(member.species), self.sampler.evolution_family(late[token].species)
            )

    def test_an_area_is_caught_from_what_it_offers_when_first_reached(self) -> None:
        source = next(
            s for s in self.sampler.progression["acquisition_sources"] if s["id"] == "route-104-south-encounter"
        )
        first = self.sampler.first_outcomes(source)
        self.assertIn("Yanma", first)
        self.assertNotIn("Horsea", first)  # fishing there opens one fight later
        caught = {
            m.encountered_species
            for seed in range(80)
            for m in self.sampler.sample_run_box(27, seed)
            if m.acquisition_token == "route-104-south-encounter"
        }
        self.assertLessEqual(caught, set(first))

    def test_run_boxes_follow_the_dupes_clause_and_differ_by_seed(self) -> None:
        boxes = [self.sampler.sample_run_box(27, seed) for seed in range(30)]
        for roster in boxes:
            families = [self.sampler.evolution_family(m.encountered_species) for m in roster]
            self.assertEqual(len(families), len(set(families)))
        self.assertGreater(len({tuple(m.encountered_species for m in roster) for roster in boxes}), 25)
        self.assertEqual(self._identity(self.sampler.sample_run_box(27, 7)),
                         self._identity(self.sampler.sample_run_box(27, 7)))


class CatchLevelTests(unittest.TestCase):
    """catch levels decide the moves; Heart Scales relearn the rest, per fight."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.sampler = LegalTeamSampler()

    def test_every_outcome_is_caught_below_the_cap_of_its_first_fight(self) -> None:
        caps = {int(c["order"]): int(c["ordinary_level_cap"]) for c in self.sampler.progression["checkpoints"]}
        for source in self.sampler.progression["acquisition_sources"]:
            for outcome in source["outcomes"]:
                levels = self.sampler.catch_levels(source, outcome["species"])
                self.assertLess(max(levels), caps[int(outcome["available_after_fight"]) + 1], outcome)
        starter = next(s for s in self.sampler.progression["acquisition_sources"] if s["id"] == "littleroot-starter")
        self.assertEqual(self.sampler.catch_levels(starter, "Piplup"), (5,))

    def test_catch_moves_are_the_last_four_in_learnset_order(self) -> None:
        # Togedemaru's four level-1 moves come in ROM order; U-turn is pushed out by level 8.
        self.assertEqual(self.sampler.catch_moves("Togedemaru", 8), ("tickle", "nuzzle", "metalclaw", "twineedle"))
        self.assertEqual(self.sampler.catch_moves("Yanma", 5), ("bugbite", "tackle", "foresight", "quickattack"))
        self.assertEqual(self.sampler.catch_moves("Abra", 5), ("kinesis",))

    def test_ordered_learnsets_hold_the_catalogue_moves(self) -> None:
        for species_id, moves in self.sampler.level_moves.items():
            self.assertEqual(sorted(set(self.sampler.ordered_learnsets[species_id])), sorted(set(moves)), species_id)

    def test_heart_scales_by_fight(self) -> None:
        counts = {fight: self.sampler.heart_scales(self.sampler.checkpoint_state(fight)) for fight in (7, 8, 9, 10, 27)}
        self.assertEqual(counts, {7: 0, 8: 1, 9: 1, 10: 2, 27: 2})

    def test_yanmega_needs_a_heart_scale_for_ancient_power(self) -> None:
        state = self.sampler.checkpoint_state(27)
        outcome = self.sampler._evolution_outcomes("Yanma", state)[0]
        free, scaled = self.sampler.evolution_options("Yanma", outcome, state, 5)
        self.assertEqual((free["outcome"]["species"], free["scales"]), ("Yanma", 0))
        self.assertEqual((scaled["outcome"]["species"], scaled["scales"]), ("Yanmega", 1))
        yanma_legal, yanma_relearn = self.sampler.move_pools("Yanma", free["outcome"], state, 5)
        self.assertNotIn("ancientpower", yanma_legal)
        self.assertIn("ancientpower", yanma_relearn)
        yanmega_legal, _ = self.sampler.move_pools("Yanma", scaled["outcome"], state, 5)
        self.assertIn("ancientpower", yanmega_legal)  # paid by the evolution's scale
        self.assertIn("aircutter", yanmega_legal)

    def test_an_evolved_form_learns_its_moves_at_the_evolution_level(self) -> None:
        state = self.sampler.checkpoint_state(27)
        kadabra = self.sampler._evolution_outcomes("Abra", state)[0]
        legal, relearn = self.sampler.move_pools("Abra", kadabra, state, 5)
        self.assertIn("confusion", legal)  # Kadabra learns it at 16, the level Abra evolves at
        self.assertIn("disable", legal)

    def test_moves_below_the_catch_level_need_a_heart_scale(self) -> None:
        state = self.sampler.checkpoint_state(27)
        outcome = self.sampler._evolution_outcomes("Qwilfish", state)[0]
        legal, relearn = self.sampler.move_pools("Qwilfish", outcome, state, 10)
        self.assertIn("spikes", relearn)
        self.assertNotIn("spikes", legal)
        self.assertIn("venomdrench", legal)  # learned at 9, still known when caught at 10
        self.assertFalse(legal & relearn)

    def test_run_box_members_carry_their_catch_level(self) -> None:
        for seed in range(10):
            early = {m.acquisition_token: m for m in self.sampler.sample_run_box(12, seed)}
            for member in self.sampler.sample_run_box(27, seed):
                source = next(
                    s for s in self.sampler.progression["acquisition_sources"] if s["id"] == member.acquisition_token
                )
                self.assertIn(member.catch_level, self.sampler.catch_levels(source, member.encountered_species))
                self.assertFalse(set(member.legal_move_ids) & set(member.relearn_move_ids))
                if member.acquisition_token in early:
                    self.assertEqual(early[member.acquisition_token].catch_level, member.catch_level)


class StatEvolutionTests(unittest.TestCase):
    """a run box's Tyrogue becomes the Hitmon its Attack and Defense at level 20 decide."""

    def test_tyrogue_follows_its_stats_and_keeps_what_the_catch_fixed(self) -> None:
        sampler = LegalTeamSampler()
        checkpoint = sampler.checkpoint_state(27)
        seen = set()
        for seed in range(1, 121):
            for member in sampler.sample_run_box(checkpoint, seed):
                if member.encountered_species != "Tyrogue":
                    continue
                attack_percent, defense_percent = NATURE_ATTACK_DEFENSE.get(member.nature, (100, 100))
                attack = stat_value(35, member.ivs["atk"], 20, attack_percent)
                defense = stat_value(35, member.ivs["def"], 20, defense_percent)
                expected = "Hitmonlee" if attack > defense else "Hitmonchan" if attack < defense else "Hitmontop"
                self.assertEqual(member.species, expected, (seed, member.nature, member.ivs))
                seen.add(expected)
        self.assertEqual(seen, {"Hitmonlee", "Hitmonchan", "Hitmontop"})
        # Seed 41's catch keeps its nature and IVs (read ahead, not redrawn).
        tyrogue = next(m for m in sampler.sample_run_box(checkpoint, 41) if m.encountered_species == "Tyrogue")
        self.assertEqual((tyrogue.nature, tyrogue.ivs["atk"], tyrogue.ivs["def"]), ("Quiet", 17, 27))

    def test_stat_values_use_the_games_integer_arithmetic(self) -> None:
        self.assertEqual(stat_value(35, 17, 20), 22)  # (70 + 17) * 20 // 100 + 5
        self.assertEqual(stat_value(35, 27, 20, 90), 21)  # 24 lowered by 10%, rounded down
        self.assertEqual(stat_value(35, 31, 20, 110), 27)  # 25 raised by 10%, rounded down


if __name__ == "__main__":
    unittest.main()
