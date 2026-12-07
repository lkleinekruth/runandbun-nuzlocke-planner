from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from battle_solver.run_settings import DEFAULT_FORMAT, RunSettings
from team_composition.real_box import (
    REAL_FORMAT, SPENDABLE, BoxError, RealPokemon, Resources, bag_for, cap_after, checkpoint_after, fight_checkpoint,
    parse_box, parse_resources, preparation, read_run, real_candidates, real_unit, run_resources,
)
from team_composition.run_all_fights import fight_units
from value_estimator.legal_team_sampler import LegalTeamSampler

REPOSITORY = Path(__file__).resolve().parents[1]

EXPORT = """Grotle @ Oran Berry
Ability: Overgrow
Level: 17
Naive Nature
IVs: 26 HP / 5 Atk / 4 Def / 8 SpA / 10 SpD / 11 Spe
- Razor Leaf
- Absorb
- Bite
- Flash

Dragonfly (Yanma) (F)
Ability: Speed Boost
Level: 12
Hardy Nature
IVs: 15 HP / 15 Atk / 15 Def / 15 SpA / 15 SpD / 15 Spe
- Quick Attack
- Tackle
- Air Cutter
- Hidden Power Dragon
"""


def pokemon(species, level, moves, ability, number=1, nature="Hardy", item=None):
    return RealPokemon(
        species=species, level=level, nature=nature, ability=ability,
        ivs={stat: 15 for stat in ("hp", "atk", "def", "spa", "spd", "spe")}, moves=tuple(moves), item=item,
        number=number,
    )


def unit_of(sampler, fight):
    return next(unit for unit in fight_units(sampler) if fight in unit.fights)


class ReadingTests(unittest.TestCase):
    def test_the_exporters_text_is_read_block_by_block(self):
        grotle, yanma = parse_box(EXPORT)
        self.assertEqual((grotle.species, grotle.item, grotle.level, grotle.nature, grotle.ability),
                         ("Grotle", "Oran Berry", 17, "Naive", "Overgrow"))
        self.assertEqual(grotle.ivs, {"hp": 26, "atk": 5, "def": 4, "spa": 8, "spd": 10, "spe": 11})
        self.assertEqual(grotle.moves, ("Razor Leaf", "Absorb", "Bite", "Flash"))
        self.assertEqual((yanma.species, yanma.nickname, yanma.item, yanma.token), ("Yanma", "Dragonfly", None, "real-2"))

    def test_a_block_that_misses_something_is_an_error_naming_it(self):
        with self.assertRaisesRegex(BoxError, "missing IV spa, IV spd, IV spe"):
            parse_box("Grotle\nAbility: Overgrow\nLevel: 17\nNaive Nature\nIVs: 1 HP / 2 Atk / 3 Def\n- Bite\n")
        with self.assertRaisesRegex(BoxError, "cannot read the line"):
            parse_box(EXPORT.replace("Ability: Overgrow", "Abillity: Overgrow"))
        with self.assertRaisesRegex(BoxError, "no Pokemon"):
            parse_box("\n# nothing here\n")
        # The exporter's other buffer: met locations, but no levels or items.
        with self.assertRaisesRegex(BoxError, "'Encounter List'.*Paste the 'Showdown Export' buffer"):
            parse_box("location, mon, ability, nature, HP, Atk, Def, SpA, SpD, Spe, Move1, Move2, Move3, Move4\n"
                      "FATEFUL_ENCOUNTER, Chimchar, Vital Spirit, Hardy, 31, 30, 31, 20, 31, 9, Scratch, Leer, , \n")

    def test_resources_say_what_is_in_the_bag(self):
        resources = parse_resources(
            "Starter: Turtwig\nHeart Scales: 1   # one spent on Yanmega\nTMs: Rock Blast, Defog\n"
            "Rare Candy: no\nDead: Poochyena, Dragonfly\n"
        )
        self.assertEqual(resources, Resources(
            starter="Turtwig", heart_scales=1, tms=("Rock Blast", "Defog"), rare_candy=False,
            dead=("Poochyena", "Dragonfly"),
        ))
        self.assertEqual(parse_resources("TMs: none\n").tms, ())
        self.assertEqual(parse_resources(""), Resources())
        with self.assertRaisesRegex(BoxError, "cannot read"):
            parse_resources("Heart Scale: 1\n")


class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = LegalTeamSampler()
        cls.resources = Resources(starter="Turtwig", heart_scales=2, tms=("Rock Blast", "Defog", "Flash"),
                                  rare_candy=True)

    def candidates(self, fight, member, spend=()):
        checkpoint = self.sampler.checkpoint_state(fight)
        notes: list[str] = []
        found = real_candidates(self.sampler, checkpoint, member, bag_for(self.sampler, checkpoint, self.resources, spend),
                                notes)
        return found, notes

    def test_a_pokemon_keeps_its_moves_and_learns_on_the_way_to_the_cap(self):
        # Fight 12's cap is 17: Turtwig evolves at 18 in the wild but is Grotle by the cap here.
        turtwig = pokemon("Turtwig", 12, ["Bite", "Confide", "Absorb", "Growl"], "Overgrow")
        (grotle,), notes = self.candidates(12, turtwig)
        self.assertEqual((grotle.key, grotle.species, grotle.level, grotle.caught), ("real-1", "Grotle", 17, "Turtwig"))
        self.assertEqual(grotle.showdown["ability"], "Overgrow")
        self.assertEqual(grotle.showdown["name"], "Grotle (real-1)")
        # Its four moves, and Razor Leaf (14) and Sand Tomb (16) from levelling up.
        self.assertEqual(set(grotle.legal), {"bite", "confide", "absorb", "growl", "razorleaf", "sandtomb"})
        self.assertEqual(grotle.relearn, ())
        self.assertEqual(notes, [])

    def test_a_forgotten_move_costs_a_heart_scale(self):
        # At the cap already, knowing four moves: every other level-up move of its form is a relearn.
        yanma = pokemon("Yanma", 17, ["Quick Attack", "Tackle", "Air Cutter", "Detect"], "Speed Boost")
        (only,), _ = self.candidates(12, yanma)
        self.assertEqual(set(only.legal), {"quickattack", "tackle", "aircutter", "detect"})
        self.assertEqual(set(only.relearn), {"ancientpower", "bugbite", "foresight", "sonicboom"})

    def test_one_time_resources_are_used_only_when_spent(self):
        yanma = pokemon("Yanma", 12, ["Quick Attack", "Tackle", "Air Cutter", "Foresight"], "Speed Boost")
        thrifty, _ = self.candidates(12, yanma)
        self.assertEqual([c.species for c in thrifty], ["Yanma"])
        self.assertNotIn("defog", thrifty[0].legal)
        spent, _ = self.candidates(12, yanma, ("heart-scales", "tms"))
        self.assertEqual([(c.species, c.scales, c.key) for c in spent],
                         [("Yanma", 0, "real-1"), ("Yanmega", 1, "real-1:scale:yanmega")])
        # The TMs in the bag join the free moves; Yanmega relearned Ancient Power to evolve.
        self.assertTrue({"defog", "flash"} <= set(spent[0].legal))
        self.assertIn("ancientpower", spent[1].legal)
        # A Yanma already at the cap cannot level up any more, so it cannot evolve.
        capped = pokemon("Yanma", 17, ["Quick Attack", "Tackle", "Air Cutter", "Detect"], "Speed Boost")
        self.assertEqual([c.species for c in self.candidates(12, capped, ("heart-scales",))[0]], ["Yanma"])

    def test_the_rare_candy_adds_a_level_where_that_changes_something(self):
        yanma = pokemon("Yanma", 21, ["Quick Attack", "Tackle", "Air Cutter", "Detect"], "Speed Boost")
        found, _ = self.candidates(21, yanma, SPENDABLE)
        self.assertEqual([(c.species, c.level, c.candy, c.scales) for c in found],
                         [("Yanma", 21, False, 0), ("Yanma", 22, True, 0), ("Yanmega", 22, True, 1)])
        self.assertIn("silverwind", found[1].legal)
        # The tutors (after fight 17) are free and not a spendable resource.
        self.assertTrue({"hiddenpower", "secretpower"} <= set(self.candidates(21, yanma)[0][0].legal))

    def test_what_the_documentation_does_not_know_is_said_or_refused(self):
        odd = pokemon("Yanma", 17, ["Quick Attack", "Tackle", "Air Cutter", "Detect"], "Levitate")
        (only,), notes = self.candidates(12, odd)
        self.assertEqual(only.showdown["ability"], "Levitate")
        self.assertIn("WARNING: Yanma's ability Levitate", notes[0])
        with self.assertRaisesRegex(BoxError, "unknown move 'Double Team'"):
            self.candidates(12, pokemon("Yanma", 17, ["Double Team"], "Speed Boost"))
        with self.assertRaisesRegex(BoxError, "unknown species 'Yanmo'.*Yanma"):
            self.candidates(12, pokemon("Yanmo", 17, ["Tackle"], "Speed Boost"))
        with self.assertRaisesRegex(BoxError, "level cap is 17"):
            self.candidates(12, pokemon("Yanma", 19, ["Tackle"], "Speed Boost"))

    def test_spending_needs_the_bag_to_be_stated(self):
        checkpoint = self.sampler.checkpoint_state(21)
        with self.assertRaisesRegex(BoxError, "needs a 'Heart Scales:' line"):
            bag_for(self.sampler, checkpoint, Resources(), ("heart-scales",))
        with self.assertRaisesRegex(BoxError, "cannot spend potions"):
            bag_for(self.sampler, checkpoint, Resources(), ("potions",))
        with self.assertRaisesRegex(BoxError, "TM Swagger cannot be found before fight 12"):
            bag_for(self.sampler, self.sampler.checkpoint_state(12), Resources(tms=("Swagger",)), ("tms",))
        thrifty = bag_for(self.sampler, checkpoint, Resources(), ())
        self.assertEqual((thrifty.heart_scales, dict(thrifty.tms), thrifty.rare_candy), (0, {}, False))
        self.assertEqual(thrifty.withheld, ("Heart Scales", "TMs", "the Rare Candy"))


class UnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = LegalTeamSampler()
        cls.members = [
            pokemon("Grotle", 17, ["Razor Leaf", "Absorb", "Bite", "Flash"], "Overgrow", 1, item="Oran Berry"),
            pokemon("Yanma", 12, ["Quick Attack", "Tackle", "Air Cutter", "Foresight"], "Speed Boost", 2),
            pokemon("Shellder", 17, ["Icicle Spear", "Rock Blast", "Tackle", "Water Gun"], "Shell Armor", 3),
            pokemon("Poochyena", 17, ["Bite", "Yawn", "Tackle", "Odor Sleuth"], "Run Away", 4),
        ]

    def test_the_bag_is_the_campaign_data_less_what_played_fights_used(self):
        def fight(run: Path, name: str, unit: str, spent: dict, played: bool) -> None:
            folder = run / name
            folder.mkdir()
            (folder / "real.json").write_text(json.dumps({"unit": unit, "spent": spent}), encoding="utf-8")
            if played:
                (folder / "mirror-log.jsonl").write_text(json.dumps({"type": "result", "won": True}) + "\n",
                                                        encoding="utf-8")

        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            fight(run, "fight10", "fight10", {"heart_scales": 1, "tms": [], "rare_candy": None}, True)
            # Planned with spending but not played: nothing used.
            fight(run, "fight11-spend", "fight11", {"heart_scales": 1, "tms": ["Defog (Yanmega)"]}, False)
            fight(run, "fight12-spend", "fight12", {"heart_scales": 0, "tms": ["Rock Blast (Shellder)"]}, True)
            fight(run, "fight12-old-20261203-120000", "fight12", {"heart_scales": 1}, True)
            twelve, thirteen = self.sampler.checkpoint_state(12), self.sampler.checkpoint_state(13)
            bag, notes = run_resources(self.sampler, twelve, Resources(), run)
            self.assertEqual((bag.heart_scales, bag.tms, bag.rare_candy), (1, ("Defog", "Flash", "Rock Blast"), False))
            self.assertIn("the campaign data less what fight10 used", notes[0])
            bag, _ = run_resources(self.sampler, thirteen, Resources(), run)
            self.assertEqual((bag.heart_scales, bag.tms), (1, ("Defog", "Flash")))
            # A line in resources.txt wins over the data.
            bag, notes = run_resources(self.sampler, thirteen, Resources(heart_scales=2, tms=()), run)
            self.assertEqual((bag.heart_scales, bag.tms), (2, ()))
            self.assertIn("Heart Scales, TMs from resources.txt", notes[0])
            # The Rare Candy is behind optional Camper Gavi (fight 18): it counts once he is beaten in the run.
            museum = self.sampler.checkpoint_state(19)
            bag, notes = run_resources(self.sampler, museum, Resources(), run)
            self.assertFalse(bag.rare_candy)
            self.assertIn("the Rare Candy only once Camper Gavi (fight 18) is beaten", notes[0])
            fight(run, "fight18", "fight18", {"heart_scales": 0, "tms": []}, True)
            self.assertTrue(run_resources(self.sampler, museum, Resources(), run)[0].rare_candy)
            # Without the run folder: the data alone, and spending needs no line any more.
            real = real_unit(self.sampler, unit_of(self.sampler, 12), self.members[:2], Resources(), ("heart-scales",),
                             run=run)
            self.assertEqual(real.bag.heart_scales, 1)
            self.assertIn("Bag before this fight: 1 Heart Scale", real.notes[0])

    def test_an_optional_fight_put_off_gets_the_cap_and_bag_of_its_time(self):
        """Camper Gavi (optional fight 18, cap 17 in the data) fought after the Museum (19-20), under cap 21
        (user)."""

        def fight(run: Path, name: str, unit: str, spent: dict, won: bool | None, after: int | None = None) -> None:
            folder = run / name
            folder.mkdir()
            (folder / "real.json").write_text(json.dumps({"unit": unit, "spent": spent, "played_after": after}),
                                              encoding="utf-8")
            if won is not None:
                (folder / "mirror-log.jsonl").write_text(json.dumps({"type": "result", "won": won}) + "\n",
                                                        encoding="utf-8")

        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            # Before the Museum is won Gavi is fought in his place: the data's checkpoint, unchanged.
            checkpoint, after = fight_checkpoint(self.sampler, 18, RunSettings(), read_run(run))
            self.assertEqual((checkpoint, after), (self.sampler.checkpoint_state(18), None))
            fight(run, "fight19-20", "fight19-20", {"heart_scales": 1, "tms": ["Swagger (Yanmega)"]}, True)
            record = read_run(run)
            checkpoint, after = fight_checkpoint(self.sampler, 18, RunSettings(), record)
            self.assertEqual((after, checkpoint.level_cap, checkpoint.order, checkpoint.trainer),
                             (20, 21, 18, "Camper Gavi"))
            # Everything obtainable after fight 20 (the data's checkpoint 21), Gavi's own Rare Candy included ...
            self.assertEqual({r["id"] for r in checkpoint.resources},
                             {r["id"] for r in self.sampler.checkpoint_state(21).resources})
            # ... which counts only once he is beaten; the Museum's spending comes before him.
            bag, notes = run_resources(self.sampler, checkpoint, Resources(), run, after=after, record=record)
            self.assertEqual((bag.heart_scales, bag.tms, bag.rare_candy), (1, ("Defog", "Flash", "Rock Blast"), False))
            self.assertIn("less what fight19-20 used; the Rare Candy only once Camper Gavi (fight 18) is beaten", notes[0])
            real = real_unit(self.sampler, unit_of(self.sampler, 18),
                             [pokemon("Yanma", 21, ["Quick Attack", "Tackle", "Air Cutter", "Detect"], "Speed Boost")],
                             Resources(), run=run)
            self.assertEqual((real.level_cap, real.played_after), (21, 20))
            self.assertEqual({candidate.level for candidate in real.context.box}, {21})
            self.assertTrue(real.notes[0].startswith("Played after fight 20 (optional, put off): level cap 21"))
            # Gavi won after the Museum: his place is kept, the candy counts from then, his spending too.
            fight(run, "fight18", "fight18", {"heart_scales": 1, "tms": []}, True, after=20)
            record = read_run(run)
            self.assertEqual((record.places[18], sorted(place for place, _, _ in record.played)), (20, [19, 20.5]))
            dewford = self.sampler.checkpoint_state(21)
            bag, notes = run_resources(self.sampler, dewford, Resources(), run, record=record)
            self.assertEqual((bag.heart_scales, bag.rare_candy), (0, True))
            self.assertIn("less what fight18, fight19-20 used", notes[0])
            # The Museum's own bag (played before Gavi) does not count his spending.
            museum, _ = fight_checkpoint(self.sampler, 19, RunSettings(), record)
            self.assertEqual(run_resources(self.sampler, museum, Resources(), run, record=record)[0].heart_scales, 2)

        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            # Gavi fought in his place, the Museum after him: his checkpoint stays the data's.
            fight(run, "fight18", "fight18", {}, True)
            fight(run, "fight19-20", "fight19-20", {}, True)
            checkpoint, after = fight_checkpoint(self.sampler, 18, RunSettings(), read_run(run))
            self.assertEqual((after, checkpoint.level_cap), (None, 17))
            # A box over his cap with no later fight won: the error says how to put him off.
            with self.assertRaisesRegex(BoxError, "level cap is 17.*played_after"):
                real_unit(self.sampler, unit_of(self.sampler, 18),
                          [pokemon("Yanma", 21, ["Tackle"], "Speed Boost")], Resources(), run=Path(root) / "nothing")

    def test_run_json_sets_caps_and_puts_off_fights_and_refuses_what_does_not_fit(self):
        settings = RunSettings(level_caps={12: 15, 21: 22}, played_after={18: 20})
        self.assertEqual(fight_checkpoint(self.sampler, 12, settings)[0].level_cap, 15)
        # Stated in run.json, Gavi is put off before the Museum is played; the cap after fight 20 is fight 21's.
        checkpoint, after = fight_checkpoint(self.sampler, 18, settings)
        self.assertEqual((after, checkpoint.level_cap), (20, 22))
        self.assertEqual(cap_after(self.sampler, 27), 25)  # after the last fight: its cap after victory (Brawly's badge)
        with self.assertRaisesRegex(BoxError, "fight 19 is not optional"):
            fight_checkpoint(self.sampler, 19, RunSettings(played_after={19: 21}))
        with self.assertRaisesRegex(BoxError, "must come later"):
            fight_checkpoint(self.sampler, 18, RunSettings(played_after={18: 12}))
        real = real_unit(self.sampler, unit_of(self.sampler, 12), [self.members[1]], Resources(), settings=settings)
        self.assertEqual(real.level_cap, 15)
        self.assertIn("Level cap 15 from run.json (the campaign data says 17).", real.notes)
        # The checkpoint "after fight k - 1" is the sampler's own for every fight in its place.
        for order in (2, 9, 12, 19, 21, 27):
            base = self.sampler.checkpoint_state(order)
            self.assertEqual(checkpoint_after(self.sampler, base, order - 1), base)

    def test_what_any_optional_fight_unlocks_counts_once_it_is_won(self):
        """The Rare Candy gate, for any resource: here TM Swagger, moved behind Gavi in a copy of the data."""

        progression = json.loads(RunSettings().campaign_path.read_text(encoding="utf-8"))
        for resource in progression["resources"]:
            if resource["name"] == "Swagger":
                resource["available_after_fight"] = 18
        with tempfile.TemporaryDirectory() as root:
            campaign = Path(root) / "campaign.json"
            campaign.write_text(json.dumps(progression), encoding="utf-8")
            sampler = LegalTeamSampler(progression_path=campaign)
            run = Path(root) / "run"
            run.mkdir()
            museum = sampler.checkpoint_state(19)
            bag, notes = run_resources(sampler, museum, Resources(), run)
            self.assertNotIn("Swagger", bag.tms)
            self.assertIn("the Rare Candy and TM Swagger only once Camper Gavi (fight 18) is beaten", notes[0])
            # Without a run folder the data alone counts, as before.
            self.assertIn("Swagger", run_resources(sampler, museum, Resources(), None)[0].tms)
            (run / "fight18").mkdir()
            (run / "fight18" / "real.json").write_text(json.dumps({"unit": "fight18", "spent": {}}), encoding="utf-8")
            (run / "fight18" / "mirror-log.jsonl").write_text('{"type": "result", "won": true}\n', encoding="utf-8")
            bag, notes = run_resources(sampler, museum, Resources(), run)
            self.assertIn("Swagger", bag.tms)
            self.assertTrue(bag.rare_candy)
            self.assertNotIn("only once", notes[0])

    def test_the_battle_format_is_the_runs(self):
        self.assertEqual(REAL_FORMAT, DEFAULT_FORMAT)
        real = real_unit(self.sampler, unit_of(self.sampler, 12), self.members[:2], Resources(),
                         settings=RunSettings(format="gen8runbun"))
        self.assertEqual(real.context.placeholder.format_id, "gen8runbun")

    def test_the_context_holds_the_living_box_and_the_real_tm_copies(self):
        resources = Resources(heart_scales=2, tms=("Defog",), rare_candy=False, dead=("Poochyena", "Wingull"))
        real = real_unit(self.sampler, unit_of(self.sampler, 12), self.members, resources, ("heart-scales", "tms"))
        context = real.context
        self.assertEqual([member.species for member in real.members], ["Grotle", "Yanma", "Shellder"])
        self.assertEqual({candidate.token for candidate in context.box}, {"real-1", "real-2", "real-3"})
        self.assertEqual(context.heart_scales, 2)
        # Flash and Rock Blast are already on a member (no copy left in the bag); Defog has its copy.
        self.assertEqual(context.single_use, {"flash": 1, "rockblast": 1, "defog": 1})
        self.assertEqual(len(context.placeholder.player_team), 3)
        # The real run's battles give every move its base PP.
        self.assertEqual(context.placeholder.format_id, "gen8runbun@@@Run and Bun Base PP")
        self.assertIn("Dead: Wingull is not in the box file (nothing to leave out).", real.notes)
        thrifty = real_unit(self.sampler, unit_of(self.sampler, 12), self.members, resources)
        self.assertEqual((thrifty.context.heart_scales, thrifty.context.single_use["defog"]), (0, 0))
        self.assertIn("Not used in this plan: Heart Scales, TMs (--spend allows them).", thrifty.notes)

    def test_fight_one_needs_the_starter(self):
        turtwig = [pokemon("Turtwig", 5, ["Bite", "Growl", "Absorb"], "Overgrow")]
        with self.assertRaisesRegex(BoxError, "add 'Starter: <species>'.*Piplup, Turtwig or Chimchar"):
            real_unit(self.sampler, unit_of(self.sampler, 1), turtwig, Resources())
        # The player chooses a Sinnoh starter; May leads with the Hoenn one.
        with self.assertRaisesRegex(BoxError, "'Starter:' is the Pokemon you chose, Piplup, Turtwig or Chimchar"):
            real_unit(self.sampler, unit_of(self.sampler, 1), turtwig, Resources(starter="Mudkip"))

    def test_the_preparation_lists_what_to_do_and_what_it_uses_up(self):
        resources = Resources(heart_scales=2, tms=("Defog",), rare_candy=False)
        real = real_unit(self.sampler, unit_of(self.sampler, 12), self.members[:2], resources, ("heart-scales", "tms"))
        box = {candidate.key: candidate for candidate in real.context.box}
        team = [
            dict(box["real-2:scale:yanmega"].showdown) | {
                "moves": ["Ancient Power", "Air Cutter", "Defog", "Detect"], "item": "Oran Berry"},
            dict(box["real-1"].showdown) | {"moves": ["Razor Leaf", "Sand Tomb", "Bite", "Flash"], "item": "Oran Berry"},
        ]
        lines, spent = preparation(real, {"final_setup": {"player_team": team}})
        self.assertEqual(lines[0], (
            "Yanma: relearn Ancient Power (Heart Scale) before levelling up; level 12 -> 17; evolve into Yanmega; "
            "teach Defog (TM); learn Detect (level-up); forget Quick Attack, Tackle, Foresight; hold Oran Berry.  "
            "[Ancient Power / Air Cutter / Defog / Detect]"
        ))
        self.assertEqual(lines[1], "Grotle: relearn Sand Tomb (Heart Scale); forget Absorb.  "
                                   "[Razor Leaf / Sand Tomb / Bite / Flash]")
        self.assertEqual(lines[2], "Uses up: 2 Heart Scales, TM Defog (Yanmega).")
        self.assertEqual(spent, {"heart_scales": 2, "tms": ["Defog (Yanmega)"], "rare_candy": None})
        # A move outside the member's pools is a planner error, not something to print.
        team[0]["moves"][3] = "Bug Bite"
        with self.assertRaisesRegex(RuntimeError, "Yanmega cannot have Bug Bite"):
            preparation(real, {"final_setup": {"player_team": team}})

    def test_preparation_distinguishes_rare_candy_variant_from_base_candidate(self):
        # From fight 24 of the real run: both Lumineon and Diggersby have same-species Rare Candy
        # variants at level 22, sharing showdown["name"] with their level-21 base candidates. Only the
        # candidate actually chosen at level 22 must be marked as receiving the Rare Candy.
        members = [
            pokemon("Lumineon", 21, ["Air Cutter", "Water Pulse", "Secret Power", "Hidden Power"], "Water Veil",
                    number=1, item="Oran Berry"),
            pokemon("Diggersby", 21, ["Take Down", "Quick Attack", "Dig", "Secret Power"], "Cheek Pouch",
                    number=2, item="Oran Berry"),
        ]
        resources = Resources(heart_scales=2, rare_candy=True)
        real = real_unit(self.sampler, unit_of(self.sampler, 24), members, resources, ("heart-scales", "rare-candy"))
        box = {candidate.key: candidate for candidate in real.context.box}
        self.assertIn("real-1:candy:lumineon", box)
        self.assertIn("real-2:candy:diggersby", box)
        team = [
            dict(box["real-1:candy:lumineon"].showdown) | {
                "moves": ["Bounce", "Air Cutter", "Water Pulse", "Gust"], "item": "Oran Berry"},
            dict(box["real-2"].showdown) | {
                "moves": ["Take Down", "Quick Attack", "Dig", "Secret Power"], "item": "Oran Berry"},
        ]
        for payload in (
            {"party_keys": ["real-1:candy:lumineon", "real-2"], "final_setup": {"player_team": team}},
            {"final_setup": {"player_team": team}},
        ):
            lines, spent = preparation(real, payload)
            self.assertIn("level 21 -> 22 (Rare Candy)", lines[0])
            self.assertEqual(lines[1], "Diggersby: nothing to change.  [Take Down / Quick Attack / Dig / Secret Power]")
            self.assertEqual(lines[2], "Uses up: 1 Heart Scale, the Rare Candy (Lumineon).")
            self.assertEqual(spent, {"heart_scales": 1, "tms": [], "rare_candy": "Lumineon"})


class CommandLineTests(unittest.TestCase):
    """One real box planned with tiny budgets (about a minute)."""

    def test_a_fight_is_planned_from_the_box_file_and_not_planned_twice(self):
        sampler = LegalTeamSampler()

        def block(member):
            labels = (("hp", "HP"), ("atk", "Atk"), ("def", "Def"), ("spa", "SpA"), ("spd", "SpD"), ("spe", "Spe"))
            ivs = " / ".join(f"{member.ivs[stat]} {label}" for stat, label in labels)
            return "\n".join([member.species, f"Ability: {member.ability}", f"Level: {member.level}",
                              f"{member.nature} Nature", f"IVs: {ivs}", *(f"- {move}" for move in member.moves)])

        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            (run / "box.txt").write_text("\n\n".join(block(m) for m in sampler.sample_run_box(5, 3)) + "\n",
                                         encoding="utf-8")
            command = [sys.executable, "-m", "team_composition.run_real_fight", "--run", str(run), "--fight", "5",
                       "--smoke", "--workers", "2"]
            first = subprocess.run(command, cwd=REPOSITORY, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(first.returncode, 0, first.stderr[-2000:])
            folder = run / "fight05"
            for name in ("box.txt", "resources.txt", "prepare.txt", "team.txt", "plan.txt", "plan.json", "team.json",
                         "results.json", "real.json"):
                self.assertTrue((folder / name).exists(), name)
            real = json.loads((folder / "real.json").read_text(encoding="utf-8"))
            self.assertEqual((real["fight"], real["spend"], real["spent"]["heart_scales"]), (5, [], 0))
            # the cap it was planned under, in its place, with the run's settings (written with the defaults).
            self.assertEqual((real["level_cap"], real["played_after"], real["format"]), (12, None, REAL_FORMAT))
            self.assertTrue((run / "run.json").exists())
            self.assertEqual(real["preparation"][-1], "Uses up: nothing.")
            result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
            self.assertTrue(all("(real-" in member["name"] for member in result["final_setup"]["player_team"]))
            # The base-PP rule reaches the planned setup, which the override search and the mirror read.
            self.assertEqual(result["final_setup"]["format_id"], REAL_FORMAT)
            self.assertIn("Before the fight:", first.stdout)
            again = subprocess.run(command, cwd=REPOSITORY, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(again.returncode, 0, again.stderr[-2000:])
            self.assertIn("is already planned", again.stdout)
            self.assertEqual([path.name for path in run.iterdir() if path.is_dir()], ["fight05"])
            # The bag comes from the campaign data now, so spending needs no line in resources.txt;
            # what cannot be spent is still refused.
            unknown = subprocess.run(command + ["--spend", "gold"], cwd=REPOSITORY,
                                     capture_output=True, text=True, encoding="utf-8")
            self.assertNotEqual(unknown.returncode, 0)
            self.assertIn("cannot spend gold", unknown.stderr)


if __name__ == "__main__":
    unittest.main()
