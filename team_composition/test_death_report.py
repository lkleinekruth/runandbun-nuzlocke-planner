from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from team_composition.death_report import (
    BoxDeaths, cause_label, concentration, faint_causes, killer_rows, load_unit, unit_section, victim_rows,
)


def _record(policy, pairs, won=True, stages=None, seed=1):
    record = {"policy": policy, "seed": seed, "won": won, "deathPairs": list(pairs), "error": None,
              "playerFainted": [pair.split("|")[0].title() for pair in pairs]}
    if stages is not None:
        record["stages"] = stages
    return record


def _write_box(folder: Path, start_policy, records, team=("Seadra", "Grotle")):
    folder.mkdir(parents=True)
    setup = {
        "trainer": "Leader Test", "max_turns": 100,
        "opponent_team": [{"species": "Scraggy", "level": 21, "moves": ["Rock Tomb"], "ability": "Shed Skin",
                           "item": "Eviolite"},
                          {"species": "Hitmontop", "level": 20, "moves": ["Mach Punch"], "ability": "Technician",
                           "item": "Protective Pads"}],
        "player_team": [{"species": name} for name in team],
    }
    results = {"label": "Leader Test", "optional": False, "tier": "hard", "start_policy": start_policy,
               "final_setup": setup}
    (folder / "results.json").write_text(json.dumps(results), encoding="utf-8")
    (folder / "heldout.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")


class FaintCauseTests(unittest.TestCase):
    def test_a_moves_fatal_hit_names_its_user_and_marks_crit_and_super_effective(self):
        log = [
            "|move|p2a: Hitmontop|Rock Slide|p1a: Yanmega (route-1",
            "|-supereffective|p1a: Yanmega (route-1",
            "|-crit|p1a: Yanmega (route-1",
            "|split|p1",
            "|-damage|p1a: Yanmega (route-1|0 fnt",
            "|-damage|p1a: Yanmega (route-1|0 fnt",
            "|faint|p1a: Yanmega (route-1",
        ]
        [cause] = faint_causes(log)
        self.assertEqual(cause, {"victim": "yanmega", "kind": "move", "by": "Hitmontop", "move": "Rock Slide",
                                 "crit": True, "super": True, "notes": []})
        self.assertEqual(cause_label(cause), "Hitmontop: Rock Slide")

    def test_pursuit_on_a_switch_out_is_noted_and_the_note_does_not_leak_to_the_next_move(self):
        log = [
            "|move|p2a: Hitmontop|Pursuit|p1a: Seadra",
            "|debug|Pursuit damage boost",
            "|-damage|p1a: Seadra|0 fnt",
            "|faint|p1a: Seadra",
            "|move|p2a: Lopunny|Retaliate|p1a: Grotle",
            "|-damage|p1a: Grotle|0 fnt",
            "|faint|p1a: Grotle",
        ]
        pursuit, retaliate = faint_causes(log)
        self.assertEqual(pursuit["notes"], ["hit as we switched out (double power)"])
        self.assertEqual(retaliate["notes"], [])

    def test_residual_damage_is_told_apart_from_the_last_move(self):
        log = [
            "|move|p2a: Sunflora|Energy Ball|p1a: Litleo",
            "|-damage|p1a: Litleo|5/50",
            "|move|p1a: Staryu|Water Pulse|p2a: Sunflora",
            "|-damage|p1a: Litleo|0 fnt|[from] Leech Seed|[of] p2a: Sunflora",
            "|faint|p1a: Litleo",
            "|-damage|p1a: Staryu|0 fnt|[from] psn",
            "|faint|p1a: Staryu",
            "|-damage|p1a: Grotle|0 fnt|[from] move: Infestation|[partiallytrapped]",
            "|faint|p1a: Grotle",
        ]
        causes = faint_causes(log)
        self.assertEqual([c["victim"] for c in causes], ["litleo", "staryu", "grotle"])
        self.assertEqual([cause_label(c) for c in causes],
                         ["Leech Seed (Sunflora)", "poison", "Infestation (trap or delayed damage)"])

    def test_a_faint_without_a_fatal_damage_line_and_our_own_move(self):
        log = [
            "|move|p1a: Geodude|Self-Destruct|p2a: Scraggy",
            "|faint|p1a: Geodude",
            "|move|p1a: Tepig|Take Down|p2a: Scraggy",
            "|-damage|p1a: Tepig|0 fnt",
            "|faint|p1a: Tepig",
        ]
        first, second = faint_causes(log)
        self.assertEqual(first["kind"], "other")
        self.assertEqual(cause_label(first), "our own Self-Destruct (self-KO, no damage line)")
        self.assertEqual(cause_label(second), "our own Take Down")
        [bond] = faint_causes(["|move|p2a: Duskull|Destiny Bond|p2a: Duskull", "|faint|p1a: Tepig"])
        self.assertEqual(cause_label(bond), "Duskull: Destiny Bond (no damage line)")
        self.assertFalse([c for c in faint_causes(["|faint|p2a: Scraggy"])])


class TallyTests(unittest.TestCase):
    def test_box_tally_counts_killers_first_deaths_pairs_and_gauntlet_stages(self):
        box = BoxDeaths()
        box.add(_record("final", ["seadra|scraggy", "grotle|hitmontop"], won=True,
                        stages=[{"playerFainted": ["Seadra"]}, {"playerFainted": ["Seadra", "Grotle"]}]))
        box.add(_record("final", ["seadra|scraggy"], won=False))
        box.add(_record("final", [], won=True))
        self.assertEqual((box.battles, box.deaths, box.deathless_wins), (3, 3, 1))
        self.assertEqual(box.killers, {"scraggy": 2, "hitmontop": 1})
        self.assertEqual(box.first_killers, {"scraggy": 2})
        self.assertEqual(box.pair_battles["seadra|scraggy"], 2)
        self.assertEqual(box.stage_deaths, {1: 1, 2: 1})

    def test_a_unit_reads_the_final_plan_and_the_plan_free_default_its_search_started_from(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            _write_box(run / "fight27" / "box2", "damage-fallback", [
                _record("final", ["seadra|scraggy"] * 2, seed=1), _record("final", [], seed=2),
                _record("screened-ai", ["grotle|hitmontop"], seed=1), _record("screened-ai", [], seed=2),
                _record("screened-damage", ["seadra|scraggy", "grotle|hitmontop"], seed=1),
                _record("screened-damage", ["grotle|hitmontop"], seed=2),
            ])
            _write_box(run / "fight27" / "box10", "ai-fallback", [
                _record("final", ["grotle|hitmontop"], seed=1), _record("final", ["grotle|hitmontop"], seed=2),
                _record("screened-ai", ["grotle|hitmontop"] * 2, seed=1), _record("screened-ai", [], seed=2),
                _record("screened-damage", [], seed=1), _record("screened-damage", [], seed=2),
            ], team=("Grotle", "Staryu"))
            data = load_unit(run, "fight27")
            self.assertEqual(data.boxes, [2, 10])
            self.assertEqual([box.deaths for box in data.plan_free], [3, 2])  # damage default, then the AI's
            rows = {row["opponent"]: row for row in killer_rows(data.final, ["scraggy", "hitmontop"])}
            self.assertAlmostEqual(rows["scraggy"]["deaths_per_battle"], (1.0 + 0.0) / 2)
            self.assertAlmostEqual(rows["scraggy"]["share"], 0.5)
            self.assertAlmostEqual(rows["hitmontop"]["top_in_boxes"], 0.5)
            self.assertAlmostEqual(rows["hitmontop"]["first_death_share"], 2 / 3)
            victims = {row["species"]: row for row in victim_rows(data, 5)}
            self.assertEqual(victims["Grotle"]["boxes"], 2)
            self.assertAlmostEqual(victims["Grotle"]["deaths_where_fielded"], 0.5)
            self.assertEqual(victims["Seadra"]["top_killer"], "Scraggy")
            self.assertEqual(victims["Staryu"]["share"], 0.0)
            text, payload = unit_section(data, None, 5)
            self.assertIn("| Scraggy | Lv 21, Eviolite, Shed Skin; Rock Tomb |", text)
            self.assertEqual(payload["final"]["battles"], 4)

    def test_concentration_skips_boxes_with_few_deaths(self):
        many, few = BoxDeaths(), BoxDeaths()
        for seed in range(10):
            many.add(_record("final", ["seadra|scraggy", "seadra|scraggy", "grotle|hitmontop"], seed=seed))
        few.add(_record("final", ["grotle|hitmontop"]))
        found = concentration([many, few])
        self.assertEqual(found["boxes"], 1)
        self.assertAlmostEqual(found["top_pair_share_mean"], 2 / 3)
        self.assertAlmostEqual(found["top_pair_rate_mean"], 1.0)


if __name__ == "__main__":
    unittest.main()
