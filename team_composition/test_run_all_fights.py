from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

from battle_solver.fight_planner import ExecutorPool, FightPlan, FightSetup, OnlineConfig, SearchConfig, SearchReport
from battle_solver.test_fight_planner import OPPONENT, SETUP, _record
from team_composition.box_planner import assign_genders, build_box
from team_composition.evaluation_log import drop_partial_line, read_evaluations
from team_composition.run_all_fights import (
    ABLATIONS, VALIDATION_SEED_BASE, Budget, PartyRun, ablation_budget, array_tasks, build_table, check_task_list,
    comparable_record,
    default_workers, engine_unit, fight_fixture, fight_units, game_default_moves, hard_tier, naive_party,
    needs_engine, parse_numbers, pick_party, plan_unit, restart_budget, restart_parties, scratch_starts, smoke_budget,
    task_entries, write_atomic,
)
from value_estimator.legal_team_sampler import LegalTeamSampler, _document_species_id

REPOSITORY = Path(__file__).resolve().parents[1]


class FightUnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sampler = LegalTeamSampler()

    def test_units_cover_every_fight_once_and_join_the_gauntlet(self):
        units = fight_units(self.sampler)
        self.assertEqual(len(units), 26)
        self.assertEqual(sorted(number for unit in units for number in unit.fights), list(range(1, 28)))
        gauntlet = next(unit for unit in units if len(unit.fights) > 1)
        self.assertEqual((gauntlet.key, gauntlet.fights), ("fight19-20", (19, 20)))
        self.assertIn("gauntlet", gauntlet.label)
        self.assertTrue(next(unit for unit in units if unit.fights == (18,)).optional)

    def test_the_rival_team_follows_the_starter(self):
        leads = {starter: fight_fixture(self.sampler, 1, starter).lead_species
                 for starter in ("Piplup", "Turtwig", "Chimchar")}
        self.assertEqual(leads, {"Piplup": "Treecko", "Turtwig": "Torchic", "Chimchar": "Mudkip"})
        with self.assertRaises(LookupError):
            fight_fixture(self.sampler, 1, "Pikachu")
        self.assertEqual(fight_fixture(self.sampler, 19, "Piplup").lead_species, "Murkrow")
        self.assertIsNone(fight_fixture(self.sampler, 27, None).lead_species)

    def test_number_ranges(self):
        self.assertEqual(parse_numbers("1-3, 7,19-20"), [1, 2, 3, 7, 19, 20])

    def test_genders_are_fixed_per_catch_and_shared_by_candy_variants(self):
        checkpoint = self.sampler.checkpoint_state(27)
        box = build_box(self.sampler, checkpoint, 2, rare_candy=True, consistent=True)
        setup = FightSetup(player_team=(), opponent_team=())
        with ExecutorPool(setup, workers=1) as pool:
            first = assign_genders(pool, box, 2)
            again = assign_genders(pool, build_box(self.sampler, checkpoint, 2, True, consistent=True), 2)
            earlier = assign_genders(pool, build_box(self.sampler, self.sampler.checkpoint_state(13), 2, False,
                                                     consistent=True), 2)
        genders = {c.key: c.showdown.get("gender", "") for c in first}
        self.assertEqual(genders, {c.key: c.showdown.get("gender", "") for c in again})
        for candidate in first:
            if candidate.candy:
                base = genders[candidate.token]
                if base:  # an evolution may fix the gender (none in these boxes)
                    self.assertIn(genders[candidate.key], (base, "M", "F"))
        for candidate in earlier:
            if candidate.key in genders and candidate.showdown.get("gender"):
                self.assertEqual(candidate.showdown["gender"], genders[candidate.key], candidate.key)


class _ValidationPool:
    """Validation battles whose outcome depends only on the plan's lead: lead -> (removed, fainted)."""

    def __init__(self, outcomes):
        self.setup = SETUP
        self.outcomes = outcomes
        self.battles_played = 0
        self.jobs = []

    def evaluate_many(self, jobs):
        self.jobs.extend(jobs)
        results = []
        for job in jobs:
            removed, fainted = self.outcomes[job.policy["plan"]["lead"]]
            self.battles_played += len(job.seeds)
            results.append([_record(seed, removed, fainted) for seed in job.seeds])
        return results


def _recording_search(leads):
    """A PlanSearch stand-in: records each search's config and start, returns a plan led by the next lead."""

    calls = []

    class Search:
        def __init__(self, pool, config, log=None, on_evaluation=None):
            self.pool, self.config = pool, config

        def run(self, initial=None):
            calls.append((self.config, initial))
            self.pool.battles_played += 7
            return SearchReport(plan=FightPlan(lead=leads[len(calls) - 1]), steps=[], battles_played=7)

    return Search, calls


class HardTierTests(unittest.TestCase):
    """restarts from scratch, the incumbent kept in the validation pick."""

    PLAN_CONFIG = SearchConfig(objective="nuzlocke", top_pairs=6, death_pairs=4, seed=1)
    INCUMBENT = FightPlan(lead="Yanmega", answers={"kubfu": ("palpitoad",)}, rules={"escape": True})

    def run_hard_tier(self, outcomes, leads, budget):
        pool = _ValidationPool(outcomes)
        search, calls = _recording_search(leads)
        with mock.patch("team_composition.run_all_fights.PlanSearch", search), \
                mock.patch("builtins.print"):
            chosen, entries = hard_tier(pool, self.INCUMBENT, SETUP, self.PLAN_CONFIG, budget)
        return pool, calls, chosen, entries

    def test_restarts_start_from_scratch_from_both_defaults_with_new_seeds(self):
        budget = replace(Budget(), restarts=3, validation_battles=10)
        outcomes = {"Yanmega": (1, 1), "Palpitoad": (2, 0), "Fletchinder": (1, 0)}
        pool, calls, chosen, entries = self.run_hard_tier(outcomes, ["Palpitoad", "Fletchinder", "Fletchinder"],
                                                          budget)
        starts = [start.to_json() for _, start in calls]
        damage = {"lead": "Fletchinder", "rules": {"fallback": "damage"}}
        self.assertEqual(starts, [damage, {"lead": "Fletchinder"}, damage])  # never the incumbent
        configs = [config for config, _ in calls]
        self.assertEqual([config.seed for config in configs], [1001, 1002, 1003])
        self.assertTrue(all(config.max_battles == budget.restart_battles_small for config in configs))  # 2 opponents
        self.assertTrue(all(config.rounds == budget.restart_rounds for config in configs))
        self.assertTrue(all(replace(config, seed=1, max_battles=0, rounds=2) == self.PLAN_CONFIG for config in configs))
        # One validation call: the incumbent and every restart on the same fresh seeds.
        self.assertEqual(len(pool.jobs), 4)
        seeds = list(range(VALIDATION_SEED_BASE, VALIDATION_SEED_BASE + 10))
        self.assertTrue(all(list(job.seeds) == seeds for job in pool.jobs))
        self.assertEqual([entry.get("label") for entry in entries[:-1]],
                         ["searched", "restart 1", "restart 2", "restart 3"])
        self.assertEqual([entry.get("start") for entry in entries[:-1]],
                         [None, "damage-fallback", "ai-fallback", "damage-fallback"])
        self.assertEqual([entry.get("battles") for entry in entries[1:-1]], [7, 7, 7])
        self.assertEqual(entries[-1], {"chosen": "restart 1"})
        self.assertEqual(chosen.lead, "Palpitoad")

    def test_the_incumbent_is_kept_unless_a_restart_beats_it(self):
        budget = replace(Budget(), restarts=2, validation_battles=8)
        outcomes = {"Yanmega": (2, 0), "Palpitoad": (2, 0), "Fletchinder": (1, 0)}  # a tie and a worse plan
        _, _, chosen, entries = self.run_hard_tier(outcomes, ["Palpitoad", "Fletchinder"], budget)
        self.assertEqual(entries[-1], {"chosen": "searched"})
        self.assertEqual(chosen, self.INCUMBENT)
        self.assertEqual(entries[0]["objective"], entries[1]["objective"])

    def test_restart_budget_counts_a_gauntlets_opponents_together(self):
        budget = Budget()
        gauntlet = replace(SETUP, next_battles=(("Grunt", OPPONENT), ("Grunt", OPPONENT)))
        self.assertEqual(restart_budget(budget, SETUP), budget.restart_battles_small)  # 2 opponents
        self.assertEqual(restart_budget(budget, gauntlet), budget.restart_battles)  # 6
        self.assertEqual(scratch_starts(SETUP, 0), [])
        self.assertEqual([label for label, _ in scratch_starts(SETUP, 2)], ["damage-fallback", "ai-fallback"])


def _party_run(lead):
    return PartyRun(party=(lead,), space=None, start_plan=FightPlan(), ai=({}, []), damage=({}, []), tier="hard",
                    plan=FightPlan(lead=lead), setup=SETUP, steps=[], restarts=[], checks=[], battles=0, seconds=0.0)


class FrozenVersionTests(unittest.TestCase):
    """3 rounds, party restarts in the hard tier, no plan restarts."""

    def test_the_frozen_budget(self):
        frozen = Budget()
        self.assertEqual((frozen.moveset.rounds, frozen.party_restarts, frozen.restarts), (3, 3, 0))
        self.assertEqual(smoke_budget().restarts, 0)

    def test_the_best_party_on_validation_wins_and_ties_keep_the_screened_one(self):
        budget = replace(Budget(), validation_battles=10)
        pool = _ValidationPool({"Palpitoad": (1, 1), "Fletchinder": (2, 0), "Yanmega": (2, 0)})
        best, entries = pick_party(pool, [_party_run("Palpitoad"), _party_run("Fletchinder"), _party_run("Yanmega")],
                                   budget)
        self.assertEqual(best, 1)  # Yanmega ties Fletchinder: the earlier stays
        self.assertEqual(len(entries), 3)
        self.assertGreater(entries[1]["objective"], entries[0]["objective"])
        self.assertEqual(pool.jobs[0].seeds[0], VALIDATION_SEED_BASE)
        tie_pool = _ValidationPool({"Palpitoad": (2, 0), "Fletchinder": (2, 0)})
        self.assertEqual(pick_party(tie_pool, [_party_run("Palpitoad"), _party_run("Fletchinder")], budget)[0], 0)

    def test_no_party_restarts_when_the_screen_confirmed_no_other_party(self):
        screened = _party_run("Palpitoad")
        entries = [{"stage": "party-screen", "party": ["Fletchinder"]}, {"stage": "party-confirm", "party": ["Palpitoad"]}]
        chosen, restarts = restart_parties(None, None, screened, entries, {}, Budget(), None, None)
        self.assertIs(chosen, screened)
        self.assertEqual(restarts, [])


class PlanUnitTests(unittest.TestCase):
    """Tiny budgets: a trivial unit, the engine gate, the log and the tables."""

    @classmethod
    def setUpClass(cls):
        cls.sampler = LegalTeamSampler()

    def test_trivial_unit_then_engine_then_tables(self):
        unit = next(unit for unit in fight_units(self.sampler) if unit.fights == (2,))
        budget = replace(smoke_budget(), held_out=12, trivial_deathless=0.0, engine_below=2.0, engine_seeds=2,
                         online=OnlineConfig(batches=(2,), confirm=2, max_rollouts=20))
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            folder = output / unit.key / "box1"
            folder.mkdir(parents=True)
            result = plan_unit(self.sampler, unit, 1, budget, 2, folder)
            self.assertEqual(result["tier"], "trivial")
            self.assertIsNone(result["starting_item"])  # no items before fight 4
            self.assertTrue(all("item" not in member for member in result["final_setup"]["player_team"]))
            self.assertTrue(all(member.get("gender") in ("M", "F", "") for member in result["final_setup"]["player_team"]))
            self.assertIn(result["start_policy"], ("ai-fallback", "damage-fallback"))
            for name in ("box.json", "team.txt", "plan.txt", "plan.json", "team.json", "examples.json",
                         "heldout.jsonl", "evaluations.jsonl", "results.json"):
                self.assertTrue((folder / name).exists(), name)
            self.assertTrue(needs_engine(result, budget))
            engine = engine_unit(result, budget, 2, folder)
            self.assertEqual(engine["seeds"], 2)
            self.assertEqual(engine["paired"]["seeds"], 2)
            teams, policies, evaluations = read_evaluations(folder / "evaluations.jsonl")
            stages = {line["stage"] for line in evaluations}
            # (no "party" stage: a box of six or fewer has no swaps to screen)
            self.assertLessEqual({"screened-heldout", "engine"}, stages)
            self.assertTrue(all(line["team"] in teams and line["policy"] in policies for line in evaluations))
            self.assertTrue(all(line["unit"] == "fight02" and line["box"] == 1 for line in evaluations))
            summary = build_table(output, [unit], [1])
            self.assertEqual(summary["fights"][0]["boxes"], 1)
            self.assertEqual(summary["fights"][0]["engine"]["boxes"], 1)
            self.assertIn("fight02", (output / "table.md").read_text(encoding="utf-8"))

    def test_command_line_resumes_finished_units(self):
        with tempfile.TemporaryDirectory() as directory:
            command = [sys.executable, "-m", "team_composition.run_all_fights", "--smoke", "--fights", "2",
                       "--boxes", "1", "--workers", "2", "--phase", "plan", "--output", directory]
            subprocess.run(command, cwd=REPOSITORY, check=True, capture_output=True)
            results = Path(directory) / "fight02" / "box1" / "results.json"
            first = json.loads(results.read_text(encoding="utf-8"))
            self.assertEqual(first["tier"], "hard")  # the smoke budget takes every path
            self.assertEqual(first["restarts"], [])  # no plan restarts by default
            # Fight 2's box has six or fewer members: the screen confirms no other party to restart with.
            self.assertEqual(first["party_restarts"], [])
            self.assertEqual(first["party"], first["screened_party"])
            self.assertEqual(first["budget"]["party_restarts"], 2)
            stamp = results.stat().st_mtime
            subprocess.run(command, cwd=REPOSITORY, check=True, capture_output=True)
            self.assertEqual(results.stat().st_mtime, stamp)


# What a results.json may differ in between two runs of the same unit: wall-clock times, executor count, host.
TIMING_KEYS = ("seconds", "timings", "workers", "host")


def _without_timings(payload):
    return {key: value for key, value in payload.items() if key not in TIMING_KEYS}


class ArrayTaskTests(unittest.TestCase):
    """One (unit, box) per SLURM array task, each writing only its own folder."""

    @classmethod
    def setUpClass(cls):
        cls.units = fight_units(LegalTeamSampler())

    def test_tasks_are_box_major_and_the_workers_follow_slurm(self):
        units = self.units[:3]
        tasks = array_tasks(units, [4, 7])
        self.assertEqual([(unit.key, box) for unit, box in tasks],
                         [(unit.key, box) for box in (4, 7) for unit in units])
        self.assertEqual(task_entries(tasks)[4], {"task": 4, "unit": units[1].key, "fights": list(units[1].fights),
                                                  "box": 7})
        with mock.patch.dict(os.environ, {"SLURM_CPUS_PER_TASK": "16"}):
            self.assertEqual(default_workers(), 16)
        with mock.patch.dict(os.environ):
            os.environ.pop("SLURM_CPUS_PER_TASK", None)
            self.assertEqual(default_workers(), 10)

    def test_a_task_list_from_other_arguments_is_refused(self):
        tasks = array_tasks(self.units[:2], [1])
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            check_task_list(output, tasks)  # no list yet: nothing to compare
            write_atomic(output / "tasks.json", json.dumps(task_entries(tasks)))
            check_task_list(output, tasks)
            with self.assertRaises(SystemExit):
                check_task_list(output, array_tasks(self.units[:2], [2]))

    def test_partial_lines_are_dropped_and_writes_are_atomic(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "log.jsonl"
            drop_partial_line(path)  # no file: nothing to do
            self.assertFalse(path.exists())
            for written, kept in ((b'{"a": 1}\n{"b": 2', b'{"a": 1}\n'), (b'{"a": 1', b""),
                                  (b'{"a": 1}\n', b'{"a": 1}\n'), (b"", b"")):
                path.write_bytes(written)
                drop_partial_line(path)
                self.assertEqual(path.read_bytes(), kept)
            target = Path(directory) / "results.json"
            write_atomic(target, '{"done": true}\n')
            write_atomic(target, '{"done": false}\n')
            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"done": False})
            self.assertEqual(sorted(p.name for p in Path(directory).iterdir()), ["log.jsonl", "results.json"])

    def test_list_then_a_task_then_the_table(self):
        def run(arguments, workers=None):
            env = dict(os.environ)
            env.pop("SLURM_CPUS_PER_TASK", None)
            if workers:
                env["SLURM_CPUS_PER_TASK"] = str(workers)
            return subprocess.run([sys.executable, "-m", "team_composition.run_all_fights", *arguments],
                                  cwd=REPOSITORY, env=env, capture_output=True, text=True, encoding="utf-8")

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            base = ["--smoke", "--fights", "2-3", "--boxes", "1", "--output", directory]
            listed = run(base + ["--list-tasks"])
            self.assertEqual(listed.returncode, 0, listed.stderr)
            self.assertEqual(listed.stdout.splitlines(), ["0\tfight02\tbox1", "1\tfight03\tbox1"])
            self.assertEqual([entry["unit"] for entry in json.loads((output / "tasks.json").read_text("utf-8"))],
                             ["fight02", "fight03"])
            command = (output / "command.txt").read_text(encoding="utf-8")
            self.assertIn("--list-tasks", command)
            again = run(base + ["--list-tasks"])  # a resubmission with the same arguments
            self.assertEqual(again.stdout, listed.stdout)
            relisted = run(["--smoke", "--fights", "2", "--boxes", "1", "--output", directory, "--list-tasks"])
            self.assertNotEqual(relisted.returncode, 0)
            self.assertIn("tasks.json", relisted.stderr)
            self.assertEqual(len(json.loads((output / "tasks.json").read_text("utf-8"))), 2)
            command = (output / "command.txt").read_text(encoding="utf-8")

            beyond = run(base + ["--task", "2"])
            self.assertEqual(beyond.returncode, 2)
            self.assertIn("2 tasks", beyond.stderr)
            other = run(["--smoke", "--fights", "2", "--boxes", "1", "--output", directory, "--task", "0"])
            self.assertNotEqual(other.returncode, 0)
            self.assertIn("tasks.json", other.stderr)
            self.assertFalse((output / "fight02").exists())

            # Task 0 on SLURM's core count: the unit planned, then its engine battle (the smoke gate takes all).
            task = run(base + ["--task", "0"], workers=2)
            self.assertEqual(task.returncode, 0, task.stdout[-3000:] + task.stderr[-3000:])
            self.assertIn("task 0: fight02 box 1, 2 workers", task.stdout)
            folder = output / "fight02" / "box1"
            self.assertEqual(json.loads((folder / "results.json").read_text("utf-8"))["workers"], 2)
            self.assertTrue((folder / "engine.json").exists())
            # Only its own folder: no tables, no other unit, the recorded command untouched.
            self.assertFalse((output / "table.md").exists() or (output / "summary.json").exists())
            self.assertFalse((output / "fight03").exists())
            self.assertEqual((output / "command.txt").read_text(encoding="utf-8"), command)
            self.assertEqual([p.name for p in folder.rglob("*.tmp")], [])

            # A job killed mid-write: the journal's last line cut short, no engine.json. The task resumes.
            journal = folder / "engine" / "journal.jsonl"
            lines = journal.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            journal.write_text(lines[0][:40], encoding="utf-8")
            (folder / "engine.json").unlink()
            resumed = run(base + ["--task", "0", "--phase", "engine"], workers=2)
            self.assertEqual(resumed.returncode, 0, resumed.stdout[-3000:] + resumed.stderr[-3000:])
            self.assertEqual(journal.read_text(encoding="utf-8").splitlines(), lines)
            self.assertTrue((folder / "engine.json").exists())
            read_evaluations(folder / "evaluations.jsonl")  # every line parses

            # The same unit through the one-machine loop on another worker count: the same results.
            loop_output = output / "loop"
            looped = run(["--smoke", "--fights", "2", "--boxes", "1", "--workers", "3", "--phase", "plan",
                          "--output", str(loop_output)])
            self.assertEqual(looped.returncode, 0, looped.stderr[-3000:])
            self.assertEqual(
                _without_timings(json.loads((loop_output / "fight02" / "box1" / "results.json").read_text("utf-8"))),
                _without_timings(json.loads((folder / "results.json").read_text(encoding="utf-8"))),
            )

            table = run(base + ["--phase", "table"])
            self.assertEqual(table.returncode, 0, table.stderr)
            summary = json.loads((output / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual([(row["unit"], row["boxes"]) for row in summary["fights"]], [("fight02", 1), ("fight03", 0)])
            self.assertEqual(summary["fights"][0]["engine"]["boxes"], 1)
            self.assertEqual((output / "command.txt").read_text(encoding="utf-8"), command)


def _run_driver(arguments):
    env = dict(os.environ)
    env.pop("SLURM_CPUS_PER_TASK", None)
    return subprocess.run([sys.executable, "-m", "team_composition.run_all_fights", *arguments],
                          cwd=REPOSITORY, env=env, capture_output=True, text=True, encoding="utf-8")


class AblationTests(unittest.TestCase):
    """the ablation arms leave out one part each; the extra battles of a finished run."""

    @classmethod
    def setUpClass(cls):
        cls.sampler = LegalTeamSampler()

    def test_each_arm_leaves_out_one_part_of_one_party_without_the_engine(self):
        frozen = Budget()
        self.assertIs(ablation_budget(frozen, "none"), frozen)
        arms = {name: ablation_budget(frozen, name) for name in ABLATIONS if name != "none"}
        for name, arm in arms.items():
            self.assertEqual((arm.ablation, arm.party_restarts, arm.engine_below), (name, 1, 0.0))
            self.assertFalse(needs_engine({"final_deathless": 0.0}, arm))
        reference = arms["reference"]
        self.assertEqual(replace(reference, ablation="none", party_restarts=3, engine_below=0.95), frozen)
        changed = {
            "no-moves": replace(reference, moveset=replace(reference.moveset, search_moves=False)),
            "no-items": replace(reference, moveset=replace(reference.moveset, search_items=False)),
            "no-plan": replace(reference, moveset=replace(reference.moveset, plan_rounds=0)),
            "no-death-price": replace(reference, plan=replace(reference.plan, death_factor=1.0)),
            "no-party-screen": replace(reference, party_screen=False),
        }
        for name, expected in changed.items():
            self.assertEqual(replace(arms[name], ablation="reference"), expected, name)
        half, double = arms["budget-half"], arms["budget-double"]
        self.assertEqual((half.plan.screen_battles, half.plan.confirm_battles, half.moveset.screen_battles,
                          half.moveset.confirm_battles), (48, 144, 32, 144))
        self.assertEqual((double.plan.screen_battles, double.plan.confirm_battles, double.moveset.screen_battles,
                          double.moveset.confirm_battles), (192, 576, 128, 576))
        self.assertEqual((half.party, half.check_battles, half.held_out), (frozen.party, 300, 1000))
        with self.assertRaises(ValueError):
            ablation_budget(frozen, "no-search")

    def test_an_arm_records_itself_and_the_frozen_version_does_not(self):
        with tempfile.TemporaryDirectory() as directory:
            base = ["--smoke", "--fights", "2", "--boxes", "1", "--workers", "2"]
            frozen = _run_driver(base + ["--phase", "plan", "--output", str(Path(directory) / "frozen")])
            self.assertEqual(frozen.returncode, 0, frozen.stderr[-3000:])
            arm = _run_driver(base + ["--ablation", "no-moves", "--output", str(Path(directory) / "arm")])
            self.assertEqual(arm.returncode, 0, arm.stderr[-3000:])
            frozen_budget = json.loads((Path(directory) / "frozen/fight02/box1/results.json").read_text("utf-8"))["budget"]
            self.assertNotIn("ablation", frozen_budget)
            self.assertNotIn("search_moves", frozen_budget["moveset"])
            arm_folder = Path(directory) / "arm/fight02/box1"
            arm_result = json.loads((arm_folder / "results.json").read_text("utf-8"))
            self.assertEqual((arm_result["budget"]["ablation"], arm_result["budget"]["party_screen"],
                              arm_result["budget"]["moveset"]["search_moves"], arm_result["budget"]["party_restarts"]),
                             ("no-moves", True, False, 1))
            self.assertFalse((arm_folder / "engine.json").exists())  # no engine in an arm
            self.assertFalse(any(step["kind"] == "moves" for step in arm_result["steps"]))
            # The same screened party: an arm changes only what comes after the screen.
            frozen_result = json.loads((Path(directory) / "frozen/fight02/box1/results.json").read_text("utf-8"))
            self.assertEqual(arm_result["screened_party_keys"], frozen_result["screened_party_keys"])
            self.assertEqual(arm_result["screened_policies"], frozen_result["screened_policies"])

    def test_extra_battles_pair_with_the_run_and_stop_when_they_cannot(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = ["--smoke", "--fights", "2", "--boxes", "1", "--workers", "2"]
            planned = _run_driver(base + ["--phase", "plan", "--output", str(root / "run")])
            self.assertEqual(planned.returncode, 0, planned.stderr[-3000:])
            extras = _run_driver(base + ["--extras-of", "run", "--output", str(root / "extras")])
            self.assertEqual(extras.returncode, 0, extras.stdout[-3000:] + extras.stderr[-3000:])
            payload = json.loads((root / "extras/fight02/box1/extras.json").read_text("utf-8"))
            self.assertEqual(sorted(payload["cells"]), sorted(
                f"{team}-{moves}-{policy}" for team, moves in (("screened", "default"), ("naive", "calc"),
                                                               ("naive", "default")) for policy in ("ai", "damage")))
            self.assertTrue(payload["check"]["identical"])
            self.assertEqual(payload["reference"]["party"], "final")  # no party restarts on fight 2
            self.assertEqual(payload["default_moves_dropped"], {"screened": {}, "naive": {}})
            for cell in payload["cells"].values():
                self.assertEqual(cell["score"]["battles"], 40)
                self.assertEqual(cell["final_minus_cell"]["seeds"], 40)
            self.assertIn("naive-default-ai", (root / "extras/table.md").read_text(encoding="utf-8"))
            # A run whose baseline battles come out differently (here: edited) stops the task.
            heldout = root / "run/fight02/box1/heldout.jsonl"
            lines = heldout.read_text(encoding="utf-8").splitlines()
            first = json.loads(lines[0])
            first["won"] = not first["won"]
            heldout.write_text("\n".join([json.dumps(first)] + lines[1:]) + "\n", encoding="utf-8")
            listed = _run_driver(base + ["--extras-of", "run", "--output", str(root / "extras-2"), "--list-tasks"])
            self.assertEqual(listed.returncode, 0, listed.stderr)
            refused = _run_driver(base + ["--extras-of", "run", "--output", str(root / "extras-2"), "--task", "0"])
            self.assertEqual(refused.returncode, 1)
            self.assertIn("came out differently", (root / "extras-2/fight02/box1/error.txt").read_text("utf-8"))
            missing = _run_driver(base + ["--extras-of", "nowhere", "--output", str(root / "extras-3")])
            self.assertEqual(missing.returncode, 2)
            both = _run_driver(base + ["--extras-of", "run", "--ablation", "no-moves", "--output", str(root / "x")])
            self.assertEqual(both.returncode, 2)

    def test_the_replay_check_compares_an_error_by_its_message_not_its_stack_trace(self):
        record = {"seed": 1, "won": False, "turns": 2, "playerFainted": [], "error": None}
        trace = "Error: Rejected p1 choice move 3\n    at runLoop ({}/battle_solver/plan_executor.js:1028:58)"
        run = {**record, "error": trace.format("/home/u/planner")}
        extras = {**record, "error": trace.format("/home/u/planner-ablation")}
        self.assertNotEqual(run, extras)
        self.assertEqual(comparable_record(run), comparable_record(extras))
        self.assertEqual(comparable_record(record), record)
        other = {**record, "error": "Error: Rejected p1 choice move 2\n    at runLoop (x)"}
        self.assertNotEqual(comparable_record(run), comparable_record(other))

    def test_default_moves_follow_the_game_and_stay_in_the_pools(self):
        checked = 0
        for fight in (8, 19, 27):
            checkpoint = self.sampler.checkpoint_state(fight)
            for seed in (1, 2, 3):
                for candidate in build_box(self.sampler, checkpoint, seed, self.sampler.rare_candy_available(checkpoint),
                                           consistent=True):
                    moves, dropped = game_default_moves(self.sampler, candidate, checkpoint)
                    self.assertEqual(dropped, [], candidate.key)
                    self.assertTrue(1 <= len(moves) <= 4 and len(set(moves)) == len(moves), candidate.key)
                    if not candidate.path and candidate.catch_level == candidate.level:
                        # Caught at its level, never evolved: what the game fills a new moveset with.
                        self.assertEqual(moves, self.sampler.catch_moves(candidate.caught, candidate.level))
                    checked += 1
        self.assertGreater(checked, 50)
        # Unevolved, caught below its level: the catch moves, then each later level-up move in learnset
        # order, the oldest pushed out.
        sampler = self.sampler
        catch = next(c for c in build_box(sampler, sampler.checkpoint_state(27), 1, False, consistent=True)
                     if not c.path and c.catch_level and c.catch_level < c.level)
        expected = list(sampler.catch_moves(catch.caught, catch.catch_level))
        for level, move in sampler.ordered_learnsets[_document_species_id(catch.species)]:
            if catch.catch_level < level <= catch.level and move not in expected:
                expected = (expected + [move])[-4:]
        moves, _ = game_default_moves(sampler, catch, sampler.checkpoint_state(27))
        self.assertEqual(list(moves), expected)

    def test_the_naive_party_takes_the_highest_base_stat_totals_within_the_rules(self):
        class Party:
            def __init__(self, box):
                self.box = {candidate.key: candidate for candidate in box}

            def legal(self, party):
                tokens = [self.box[key].token for key in party]
                return len(set(tokens)) == len(tokens) and sum(self.box[key].candy for key in party) <= 1

        checkpoint = self.sampler.checkpoint_state(27)
        box = build_box(self.sampler, checkpoint, 2, True, consistent=True)
        party = naive_party(Party(box), self.sampler)
        self.assertEqual(len(party), 6)
        by_key = {candidate.key: candidate for candidate in box}
        self.assertEqual(len({by_key[key].token for key in party}), 6)
        totals = [self.sampler.base_stat_total(by_key[key].species) for key in party]
        self.assertEqual(totals, sorted(totals, reverse=True))
        lowest = min(totals)
        chosen_tokens = {by_key[key].token for key in party}
        # No left-out member of a catch not in the team beats the lowest pick (a second candy aside).
        for candidate in box:
            if candidate.token not in chosen_tokens and not candidate.candy:
                self.assertLessEqual(self.sampler.base_stat_total(candidate.species), lowest, candidate.key)
        self.assertEqual(self.sampler.base_stat_total("Abomasnow"), 90 + 92 + 75 + 92 + 85 + 60)


if __name__ == "__main__":
    unittest.main()
