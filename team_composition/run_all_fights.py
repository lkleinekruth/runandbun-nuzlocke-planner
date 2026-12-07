"""Plan every fight of the progression from sampled Nuzlocke boxes.

For each fight unit and box seed (a "unit" is one fight, or a gauntlet of
fights played without healing: the Slateport Museum grunts, fights 19-20):

1. the run's box at the fight (`LegalTeamSampler.sample_run_box`: the same
   seed holds the same catches at every fight, each area's encounter taken
   as soon as the area is reached), with genders fixed per catch;
2. the opponent: fight 1's rival team follows the box's starter;
3. the box planner's party screen (plan-free battles), then the screened
   party's plan-free result on the held-out seeds;
4. a budget that follows difficulty (the frozen version for the final
   run): no search when the screened party already wins without a death in at
   least `--trivial-deathless` of the held-out battles ("trivial"); otherwise
   the plan + move + item search, up to `--rounds` rounds (3), stopped
   after a round once a check shows that deathless rate ("searched"); if the
   searched team still wins deathless in under `--hard-below` of the check
   battles ("hard"), the same pipeline on the party screen's next best
   parties (`--party-restarts` parties in all, ranked on `--rank-battles`
   common seeds under the screen's policy), the best of them and the screened
   party picked on `--validation-battles` fresh seeds (the
   plan-free screen cannot rank parties that end far apart once searched;
   ties keep the screened party). Plan searches from scratch on the
   searched team (`--restarts`) are available and off by default;
5. the final team and plan on the held-out seeds.

Once a box has every fight planned, the online turn engine runs on
its units whose final plan wins deathless in under `--engine-below` of the
held-out battles, on their first `--engine-seeds` held-out seeds, paired with
the plan alone on the same seeds. Then the next box starts, so a run stopped
early leaves complete runs across all fights.

Every evaluation (party screen, search, held-out, engine) is logged for the
team evaluator (`team_composition/evaluation_log.py`). The run is resumable:
a unit with `results.json` is skipped, an interrupted unit starts over, and
engine battles are journaled one by one. On one machine, `table.md` and
`summary.json` are rebuilt after every unit.

On a SLURM cluster (`hpc/`) every (fight unit, box) is one array
task: `--list-tasks` writes the task list, `--task $SLURM_ARRAY_TASK_ID`
plans one unit and plays its engine battles, touching only that unit's
folder, and one final `--phase table` job builds the tables. Same results as
the one-machine loop; only the order differs.

Example (repository root):
    python -m team_composition.run_all_fights \\
        --fights 1-27 --boxes 1-6 --output outputs/all-fights
"""

from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass, replace
import json
import os
from pathlib import Path
import platform
import shutil
import statistics
import sys
import time
import traceback
from typing import Any, Callable, Mapping, Sequence

from battle_solver.fight_planner import (
    EvaluationJob, ExecutorPool, FightPlan, FightSetup, OnlineConfig, PlanSearch, SearchConfig,
    death_pair_frequencies, describe_plan, ko_credit, online_usage, paired_comparison, policy_spec, summarize, to_id,
)
from rollout.campaign import FightFixture, load_opponent_team
from rollout.import_trainers import DEFAULT_DATABASE
from team_composition.box_planner import (
    BoxCandidate, PartyConfig, PartySearch, assign_genders, build_box, candidate_label, evaluate, party_names,
    profile_candidates, starting_moves,
)
from team_composition.evaluation_log import EvaluationLog, drop_partial_line
from team_composition.moveset_planner import MovesetConfig, MovesetSearch, describe_team
from value_estimator.legal_team_sampler import LegalTeamSampler

FORMAT = "gen8runbun"
STARTER_TOKEN = "littleroot-starter"
HELD_OUT_SEED_BASE = 1_500_000_000
VALIDATION_SEED_BASE = 1_400_000_000
CHECK_SEED_BASE = 1_300_000_000
# Parties ranked for the hard tier's party restarts.
RANK_SEED_BASE = 1_770_000_000


# ---------------------------------------------------------------------------
# Fights


@dataclass(frozen=True)
class FightUnit:
    """One fight, or a gauntlet of fights played back to back without healing."""

    fights: tuple[int, ...]
    label: str
    optional: bool = False

    @property
    def key(self) -> str:
        return "fight" + "-".join(f"{number:02d}" for number in self.fights)


def fight_units(sampler: LegalTeamSampler) -> list[FightUnit]:
    """The progression's fights in order, a gauntlet's fights as one unit."""

    groups: list[list[Mapping[str, Any]]] = []
    gauntlets: dict[str, int] = {}
    for raw in sampler.progression["checkpoints"]:
        gauntlet = raw.get("gauntlet_id")
        if gauntlet in gauntlets:
            groups[gauntlets[gauntlet]].append(raw)
            continue
        if gauntlet:
            gauntlets[gauntlet] = len(groups)
        groups.append([raw])
    units = []
    for members in groups:
        trainers = " + ".join(str(raw.get("display_trainer") or raw["trainer"]) for raw in members)
        units.append(FightUnit(
            fights=tuple(int(raw["order"]) for raw in members),
            label=f"{trainers} ({members[0]['location']})" + (", gauntlet" if len(members) > 1 else ""),
            optional=any(bool(raw.get("optional")) for raw in members),
        ))
    return units


def fight_fixture(sampler: LegalTeamSampler, order: int, starter: str | None) -> FightFixture:
    """The fight's trainer team as `load_opponent_team` selects it.

    Fight 1's rival has one team per player starter (`trainer_variants`); the
    box's starter picks it.
    """

    checkpoint = sampler.checkpoint_state(order)
    raw = sampler.progression["checkpoints"][order - 1]
    lead = raw.get("lead_species")
    variants = raw.get("trainer_variants") or ()
    if variants:
        matches = [entry for entry in variants if to_id(entry["when_player_starter"]) == to_id(starter or "")]
        if len(matches) != 1:
            raise LookupError(f"fight {order}: no trainer variant for starter {starter!r}")
        lead = matches[0]["lead_species"]
    return FightFixture(
        number=order, location=checkpoint.location, trainer=checkpoint.trainer, lead_species=lead,
        unlocks=(), level_cap=checkpoint.level_cap,
    )


def parse_numbers(text: str) -> list[int]:
    """'1-3,7' -> [1, 2, 3, 7]."""

    result: list[int] = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            low, high = part.split("-", 1)
            result.extend(range(int(low), int(high) + 1))
        else:
            result.append(int(part))
    return result


def write_atomic(path: Path, text: str) -> None:
    """Write `path` through a temporary file and a rename: `results.json` and
    `engine.json` mark a finished unit, so a job killed mid-write must never leave one half written."""

    temporary = path.with_name(path.name + ".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


# ---------------------------------------------------------------------------
# Planning one (fight unit, box)


@dataclass(frozen=True)
class Budget:
    held_out: int = 1000
    max_turns: int = 100
    party: PartyConfig = PartyConfig()
    # Up to 3 move + item + plan rounds (round 3 lifted the hard units, round 4 added nothing
    # measurable).
    moveset: MovesetConfig = MovesetConfig(rounds=3)
    plan: SearchConfig = SearchConfig(objective="nuzlocke", top_pairs=6, death_pairs=4)
    trivial_deathless: float = 0.995
    stop_deathless: float = 0.995
    check_battles: int = 300
    hard_below: float = 0.8
    # Hard tier: the same pipeline on the party screen's next best
    # parties, `party_restarts` parties in all (the screened one included),
    # ranked on `rank_battles` common seeds under the screen's own policy; the
    # best of them picked on `validation_battles` fresh seeds. 1 = off.
    party_restarts: int = 3
    rank_battles: int = 300
    # Plan searches from scratch on the searched team, each capped at
    # `restart_rounds` rounds and at its battle budget (25,000 battles per
    # search for fights with <= 4 opponents, 35,000 else). Off by default.
    restarts: int = 0
    restart_rounds: int = 6
    restart_battles_small: int = 25_000
    restart_battles: int = 35_000
    validation_battles: int = 2000
    engine_below: float = 0.95
    engine_seeds: int = 30
    online: OnlineConfig = OnlineConfig()
    # The ablation arms (`ablation_budget`): which arm, and whether the
    # party screen runs (off: the screen's calc-only start party).
    ablation: str = "none"
    party_screen: bool = True


# The ablation arms. Every arm plans one party and plays no engine
# battles: its reference is the run's first party's searched team and plan
# (the party restarts and the engine are measured on the run itself), so an
# arm differs from that reference only in the part it leaves out. "reference"
# leaves out nothing (a check that the arms' code gives the run's results).
ABLATIONS = (
    "none", "reference", "no-moves", "no-items", "no-plan", "no-death-price", "no-party-screen",
    "budget-half", "budget-double",
)


def scaled_search(budget: Budget, factor: float) -> Budget:
    """The plan and move/item searches' screen and confirm battles times `factor`; the party screen,
    checks, validation and held-out battles stay as they are."""

    def scale(count: int) -> int:
        return max(1, round(count * factor))

    return replace(
        budget,
        plan=replace(budget.plan, screen_battles=scale(budget.plan.screen_battles),
                     confirm_battles=scale(budget.plan.confirm_battles)),
        moveset=replace(budget.moveset, screen_battles=scale(budget.moveset.screen_battles),
                        confirm_battles=scale(budget.moveset.confirm_battles)),
    )


def ablation_budget(budget: Budget, name: str) -> Budget:
    """`budget` with one part left out; "none" is the frozen version itself."""

    if name not in ABLATIONS:
        raise ValueError(f"unknown ablation {name!r}")
    if name == "none":
        return budget
    arm = replace(budget, ablation=name, party_restarts=1, engine_below=0.0)
    if name == "no-moves":
        return replace(arm, moveset=replace(arm.moveset, search_moves=False))
    if name == "no-items":
        return replace(arm, moveset=replace(arm.moveset, search_items=False))
    if name == "no-plan":
        # The plan stays the plan-free default the search starts from; moves and items are searched under it.
        return replace(arm, moveset=replace(arm.moveset, plan_rounds=0))
    if name == "no-death-price":
        # Death factor 1: the nuzlocke value becomes the soft win, for the party screen, the search
        # and its deadly-matchup focus alike.
        return replace(arm, plan=replace(arm.plan, death_factor=1.0))
    if name == "no-party-screen":
        return replace(arm, party_screen=False)
    if name == "budget-half":
        return scaled_search(arm, 0.5)
    if name == "budget-double":
        return scaled_search(arm, 2.0)
    return arm


def compact(record: Mapping[str, Any]) -> dict[str, Any]:
    """What the tables and the paired comparisons need of a battle record."""

    keys = ("seed", "won", "turns", "playerFainted", "opponentFainted", "deathPairs", "stages", "error")
    return {key: record[key] for key in keys if key in record}


def deathless_rate(records: Sequence[Mapping[str, Any]]) -> float:
    if not records:
        return 0.0
    return sum(bool(r.get("won")) and not r.get("playerFainted") for r in records) / len(records)


def setup_from_json(payload: Mapping[str, Any]) -> FightSetup:
    return FightSetup.from_json(payload)


def stage_summary(records: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]] | None:
    """Per gauntlet battle: how many reached it, won it, and our deaths after it."""

    if not records or "stages" not in records[0]:
        return None
    count = max(len(record["stages"]) for record in records)
    result = []
    for index in range(count):
        reached = [record["stages"][index] for record in records if len(record["stages"]) > index]
        result.append({
            "battle": index + 1,
            "trainer": reached[0]["trainer"] if reached else None,
            "reached": len(reached) / len(records),
            "won": sum(bool(stage["won"]) for stage in reached) / len(records),
            "mean_deaths_after": (
                sum(len(stage["playerFainted"]) for stage in reached) / len(reached) if reached else None
            ),
        })
    return result


# The two plan-free defaults a search from scratch starts from, in restart
# order: the highest-damage fallback, then the trainer AI's clicks for our side.
SCRATCH_STARTS: tuple[tuple[str, Mapping[str, Any]], ...] = (
    ("damage-fallback", {"fallback": "damage"}),
    ("ai-fallback", {}),
)


def scratch_starts(setup: FightSetup, count: int) -> list[tuple[str, FightPlan]]:
    """`count` start plans for searches from scratch, the two plan-free defaults in turn."""

    starts = []
    for index in range(count):
        label, rules = SCRATCH_STARTS[index % len(SCRATCH_STARTS)]
        starts.append((label, FightPlan(lead=setup.player_species[0], rules=dict(rules))))
    return starts


def restart_budget(budget: Budget, setup: FightSetup) -> int:
    """Battles per search from scratch (a gauntlet's opponents count together)."""

    return budget.restart_battles_small if setup.opponent_count <= 4 else budget.restart_battles


def hard_tier(
    pool: Any, incumbent: FightPlan, setup: FightSetup, plan_config: SearchConfig, budget: Budget,
    record: Callable[[dict[str, Any]], None] | None = None, log: EvaluationLog | None = None,
) -> tuple[FightPlan, list[dict[str, Any]]]:
    """Plan searches from scratch and the incumbent, the best picked on validation seeds.

    Every search starts from a plan-free default (the damage fallback and the
    trainer AI's clicks in turn) with its own seed, not from the incumbent:
    restarts from the incumbent tend to stay in its basin. Searches from
    scratch are uneven, so
    the incumbent stays among the candidates and wins ties. Returns the pick
    and one entry per candidate, then {"chosen": label}.
    """

    battles = restart_budget(budget, setup)
    candidates: list[tuple[str, FightPlan, dict[str, Any]]] = [("searched", incumbent, {})]
    if log is not None:
        log.stage = "restarts"
    for index, (start_label, start) in enumerate(scratch_starts(setup, budget.restarts)):
        config = replace(plan_config, rounds=budget.restart_rounds, max_battles=battles,
                         seed=plan_config.seed + 1000 + index)
        print(f"  plan restart {index + 1} from scratch ({start_label}, seed {config.seed}, "
              f"{battles:,} battles)", flush=True)
        before = pool.battles_played
        result = PlanSearch(pool, config, on_evaluation=record).run(start)
        candidates.append((f"restart {index + 1}", result.plan.prune(setup),
                           {"start": start_label, "seed": config.seed, "battles": pool.battles_played - before}))
    if log is not None:
        log.stage = "validation"
    seeds = [VALIDATION_SEED_BASE + offset for offset in range(budget.validation_battles)]
    validated = pool.evaluate_many([EvaluationJob(policy_spec(plan), seeds) for _, plan, _ in candidates])
    entries: list[dict[str, Any]] = []
    best: tuple[float, str, FightPlan] | None = None
    for (label, plan, info), results in zip(candidates, validated):
        score = summarize(results, setup.opponent_count)
        value = score.objective(plan_config.removed_weight, plan_config.objective, plan_config.soft_base,
                                plan_config.death_factor)
        entries.append({"label": label, **info, "plan": plan.to_json(), "validation": score.to_dict(),
                        "objective": value})
        print(f"  validation {label}: objective {value:.4f}, deathless {score.deathless_win_rate:.1%}", flush=True)
        if best is None or value > best[0]:
            best = (value, label, plan)
    assert best is not None
    entries.append({"chosen": best[1]})
    return best[2], entries


@dataclass
class UnitContext:
    """A (fight unit, box) before any battle: the box, the opponents, the fight's inventory."""

    unit: FightUnit
    box_seed: int
    box: list[BoxCandidate]
    starter: str | None
    fixtures: list[FightFixture]
    opponent_team: tuple[Mapping[str, Any], ...]
    next_battles: tuple[tuple[str, tuple[Mapping[str, Any], ...]], ...]
    all_opponents: list[Mapping[str, Any]]
    names: dict[str, str]
    single_use: dict[str, int]
    items: dict[str, int | None]
    starting_item: str | None
    heart_scales: int
    # A legal team for starting the executor pool; every evaluation sets its own.
    placeholder: FightSetup


def prepare_unit(sampler: LegalTeamSampler, unit: FightUnit, box_seed: int, max_turns: int) -> UnitContext:
    checkpoint = sampler.checkpoint_state(unit.fights[0])
    rare_candy = sampler.rare_candy_available(checkpoint)
    single_use = {move: int(count) for move, count in sampler._single_use_move_inventory(checkpoint).items()}
    items = {
        name: (None if count == float("inf") else int(count))
        for name, count in sampler._item_inventory(checkpoint).items()
    }
    starting_item = "Oran Berry" if "Oran Berry" in items else None
    heart_scales = sampler.heart_scales(checkpoint)
    box = build_box(sampler, checkpoint, box_seed, rare_candy, consistent=True)
    starter = next((c.caught for c in box if c.token == STARTER_TOKEN and not c.candy), None)
    fixtures = [fight_fixture(sampler, order, starter) for order in unit.fights]
    teams = [tuple(load_opponent_team(DEFAULT_DATABASE, fixture)[1]) for fixture in fixtures]
    opponent_team = teams[0]
    next_battles = tuple((fixture.trainer, team) for fixture, team in zip(fixtures[1:], teams[1:]))
    all_opponents = [member for team in teams for member in team]
    names = {
        move: str(sampler.move_ranking[move]["move_name"])
        for candidate in box for move in candidate.legal + candidate.relearn
    }
    print(f"[{unit.key} box {box_seed}] {unit.label}; {heart_scales} Heart Scale(s); box: "
          + ", ".join(candidate_label(c) for c in box), flush=True)
    placeholder = FightSetup(
        player_team=tuple(
            dict(candidate.showdown) | {"moves": [names[m] for m in candidate.legal[:4]]}
            for candidate in [c for c in box if not c.candy and not c.scales][:6]
        ),
        opponent_team=opponent_team, trainer=fixtures[0].trainer, format_id=FORMAT,
        max_turns=max_turns, next_battles=next_battles,
    )
    return UnitContext(
        unit=unit, box_seed=box_seed, box=box, starter=starter, fixtures=fixtures, opponent_team=opponent_team,
        next_battles=next_battles, all_opponents=all_opponents, names=names, single_use=single_use, items=items,
        starting_item=starting_item, heart_scales=heart_scales, placeholder=placeholder,
    )


def screen_inputs(pool: ExecutorPool, context: UnitContext) -> tuple[list[BoxCandidate], dict[str, Any]]:
    """The box with genders fixed per catch, and every candidate's calc profile against the opponents."""

    box = assign_genders(pool, context.box, context.box_seed)
    return box, profile_candidates(pool, box, context.all_opponents, context.names, FORMAT)


def make_party_search(
    pool: Any, context: UnitContext, box: Sequence[BoxCandidate], profiles: Mapping[str, Any],
    plan_config: SearchConfig, budget: Budget, record: Callable[[dict[str, Any]], None] | None = None,
    screen_plan: FightPlan | None = None,
) -> PartySearch:
    return PartySearch(
        pool, box, profiles, context.opponent_team, context.single_use, context.names, plan_config, budget.party,
        trainer=context.fixtures[0].trainer, max_turns=budget.max_turns, on_evaluation=record,
        next_battles=context.next_battles, starting_item=context.starting_item, heart_scales=context.heart_scales,
        screen_plan=screen_plan, format_id=context.placeholder.format_id,
    )


def confirmed_parties(entries: Sequence[Mapping[str, Any]]) -> list[tuple[str, ...]]:
    """The distinct parties a screen confirmed (its `party-confirm` evaluations), first seen first."""

    seen: set[frozenset[str]] = set()
    parties = []
    for entry in entries:
        if entry.get("stage") != "party-confirm":
            continue
        party = tuple(entry["party"])
        if frozenset(party) not in seen:
            seen.add(frozenset(party))
            parties.append(party)
    return parties


def top_parties(
    pick: Sequence[str], candidates: Sequence[Sequence[str]], values: Sequence[float], count: int,
) -> list[tuple[str, ...]]:
    """The screen's pick, then the best other candidates by `values` (one per candidate): `count` in all.
    Ties keep the candidate seen first."""

    others = [
        (value, index, tuple(party)) for index, (party, value) in enumerate(zip(candidates, values))
        if frozenset(party) != frozenset(pick)
    ]
    others.sort(key=lambda item: (-item[0], item[1]))
    return [tuple(pick)] + [party for _, _, party in others[: max(0, count - 1)]]


def rank_parties(
    pool: Any, party_search: PartySearch, parties: Sequence[Sequence[str]], seeds: Sequence[int],
) -> list[float]:
    """Each party's objective under the screen's own policy, all on the same seeds."""

    jobs = [EvaluationJob(policy_spec(party_search.screen_plan), seeds, party_search.setup(party)) for party in parties]
    return [party_search.scorer.objective_of(results) for results in pool.evaluate_many(jobs)]


@dataclass
class TeamSearch:
    """The searched path's result for one party: tier "searched" or "hard"."""

    tier: str
    plan: FightPlan
    setup: FightSetup
    steps: list[Any]
    restarts: list[dict[str, Any]]


def search_team(
    pool: Any, party_setup: FightSetup, space: Any, start_plan: FightPlan, plan_config: SearchConfig,
    budget: Budget, check: Callable[[FightPlan, FightSetup, str], float],
    record: Callable[[dict[str, Any]], None] | None = None, log: EvaluationLog | None = None,
    lap: Callable[[str], None] | None = None,
) -> TeamSearch:
    """Plan + move + item search from `start_plan`, stopped after a round once `check` (a deathless
    rate on fresh battles) reaches `stop_deathless`; then the hard tier below `hard_below`."""

    pool.set_setup(party_setup)
    if log is not None:
        log.stage = "moveset-plan"
    search = MovesetSearch(pool, space, plan_config, budget.moveset, on_evaluation=record)
    rounds_done = []

    def stop(plan: FightPlan, choice: Any, setup: FightSetup) -> bool:
        rounds_done.append(1)
        return check(plan.prune(setup), setup, f"after round {len(rounds_done)}") >= budget.stop_deathless

    report = search.run(replace(start_plan, lead=party_setup.player_species[0]), stop=stop)
    problems = space.violations(report.choice)
    if problems:
        raise RuntimeError("the search produced an illegal team: " + "; ".join(problems))
    result = TeamSearch("searched", report.plan.prune(report.setup), report.setup, report.steps, [])
    if lap is not None:
        lap("search")
    if check(result.plan, result.setup, "searched") < budget.hard_below:
        result.tier = "hard"
        if budget.restarts > 0:
            pool.set_setup(result.setup)
            result.plan, result.restarts = hard_tier(pool, result.plan, result.setup, plan_config, budget, record,
                                                     log)
            if lap is not None:
                lap("restarts")
    return result


@dataclass
class PartyRun:
    """One party through the pipeline: its plan-free start on the held-out seeds, its tier, the result."""

    party: tuple[str, ...]
    space: Any
    start_plan: FightPlan
    ai: tuple[dict[str, Any], list[dict[str, Any]]]
    damage: tuple[dict[str, Any], list[dict[str, Any]]]
    tier: str
    plan: FightPlan
    setup: FightSetup
    steps: list[Any]
    restarts: list[dict[str, Any]]
    checks: list[dict[str, Any]]
    battles: int
    seconds: float

    @property
    def screened(self) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """The better plan-free default (the search's start) on the held-out seeds."""
        return self.damage if self.start_plan.rules else self.ai


def run_party(
    pool: Any, party_search: PartySearch, party: Sequence[str], items: Mapping[str, int | None], budget: Budget,
    record: Callable[[dict[str, Any]], None] | None, log: EvaluationLog,
    lap: Callable[[str], None] | None = None,
) -> PartyRun:
    """The better plan-free default on the held-out seeds; no search when it already wins deathless in
    `trivial_deathless` of them; else the plan + move + item search with its checks (fresh seeds from
    CHECK_SEED_BASE, the same for every party of a unit)."""

    started, before = time.time(), pool.battles_played
    plan_config = budget.plan
    held_out = [HELD_OUT_SEED_BASE + offset for offset in range(budget.held_out)]
    party_setup = party_search.setup(party)
    # Without a plan, our side clicks what the trainer AI would click for
    # it, which can be Growl seven turns running (fight 1, level 12
    # against level 5). The highest-damage fallback is the other
    # plan-free default; the better of the two decides whether the
    # fight needs a search and is where the search starts.
    log.stage = "screened-heldout"
    ai = evaluate(pool, "screened-ai", FightPlan(), party_setup, held_out, plan_config)
    damage_plan = FightPlan(rules={"fallback": "damage"})
    damage = evaluate(pool, "screened-damage", damage_plan, party_setup, held_out, plan_config)
    if lap is not None:
        lap("screened_heldout")
    start_plan, start_results = FightPlan(), ai[1]
    if damage[0]["objective"] > ai[0]["objective"]:
        start_plan, start_results = damage_plan, damage[1]
    space = party_search.moveset_space(party, items)
    checks: list[dict[str, Any]] = []
    check_seed = CHECK_SEED_BASE

    def check(plan: FightPlan, setup: FightSetup, label: str) -> float:
        nonlocal check_seed
        seeds = list(range(check_seed, check_seed + budget.check_battles))
        check_seed += budget.check_battles
        previous, log.stage = log.stage, "check"
        results = pool.evaluate(policy_spec(plan), seeds, setup=setup)
        log.stage = previous
        rate = deathless_rate(results)
        checks.append({"label": label, "battles": len(results), "deathless": rate,
                       "win": sum(bool(r.get("won")) for r in results) / len(results)})
        print(f"  check {label}: deathless {rate:.1%}", flush=True)
        return rate

    screened_deathless = deathless_rate(start_results)
    if screened_deathless >= budget.trivial_deathless:
        print(f"  trivial: the screened party wins deathless in {screened_deathless:.1%}; no search", flush=True)
        tier, plan, setup, steps, restarts = "trivial", start_plan, party_setup, [], []
    else:
        searched = search_team(pool, party_setup, space, start_plan, plan_config, budget, check, record, log, lap)
        tier, plan, setup, steps, restarts = (searched.tier, searched.plan, searched.setup, searched.steps,
                                              searched.restarts)
    return PartyRun(tuple(party), space, start_plan, ai, damage, tier, plan, setup, steps, restarts, checks,
                    pool.battles_played - before, time.time() - started)


def pick_party(pool: Any, runs: Sequence[PartyRun], budget: Budget) -> tuple[int, list[dict[str, Any]]]:
    """The party whose final team and plan score best on the validation seeds; ties keep the earlier
    one (the screened party first). Returns its index and each party's validation entry."""

    config = budget.plan
    seeds = [VALIDATION_SEED_BASE + offset for offset in range(budget.validation_battles)]
    validated = pool.evaluate_many([EvaluationJob(policy_spec(run.plan), seeds, run.setup) for run in runs])
    entries: list[dict[str, Any]] = []
    best = 0
    for index, (run, results) in enumerate(zip(runs, validated)):
        score = summarize(results, run.setup.opponent_count)
        value = score.objective(config.removed_weight, config.objective, config.soft_base, config.death_factor)
        entries.append({"objective": value, "validation": score.to_dict()})
        if value > entries[best]["objective"]:
            best = index
    return best, entries


def restart_parties(
    pool: Any, party_search: PartySearch, screened: PartyRun, screen_entries: Sequence[Mapping[str, Any]],
    items: Mapping[str, int | None], budget: Budget, record: Callable[[dict[str, Any]], None] | None,
    log: EvaluationLog,
) -> tuple[PartyRun, list[dict[str, Any]]]:
    """The hard tier: the screen's next best parties through the same pipeline, the best of
    them and the screened party picked on the validation seeds. Returns the pick and one entry per party
    (the screened party first), then {"chosen": index}; [] when the screen confirmed no other party."""

    candidates = [screened.party] + [
        party for party in confirmed_parties(screen_entries) if frozenset(party) != frozenset(screened.party)
    ]
    if len(candidates) < 2:
        print("  party restarts: the screen confirmed no other party", flush=True)
        return screened, []
    log.stage = "party-rank"
    values = rank_parties(pool, party_search, candidates,
                          [RANK_SEED_BASE + offset for offset in range(budget.rank_battles)])
    rank = {frozenset(party): value for party, value in zip(candidates, values)}
    slate = top_parties(screened.party, candidates, values, budget.party_restarts)
    runs = [screened]
    for number, party in enumerate(slate[1:], start=2):
        print(f"  party {number}/{len(slate)}: {', '.join(party_names(party_search.box, party))}", flush=True)
        runs.append(run_party(pool, party_search, party, items, budget, record, log))
        print(f"  party {number} done in {runs[-1].seconds / 60:.1f} min: tier {runs[-1].tier}", flush=True)
    log.stage = "party-validation"
    best, validation = pick_party(pool, runs, budget)
    entries: list[dict[str, Any]] = []
    for number, (run, entry) in enumerate(zip(runs, validation), start=1):
        print(f"  validation party {number}: objective {entry['objective']:.4f}", flush=True)
        entries.append({
            "party": list(run.party), "names": party_names(party_search.box, run.party),
            "rank_objective": rank[frozenset(run.party)], "tier": run.tier,
            "start_policy": "damage-fallback" if run.start_plan.rules else "ai-fallback",
            "checks": run.checks, "restarts": run.restarts, "steps": len(run.steps),
            "plan": run.plan.to_json(), "final_setup": run.setup.to_json(),
            "battles": run.battles, "seconds": round(run.seconds), **entry,
        })
    entries.append({"chosen": best})
    print(f"  party restarts: party {best + 1} chosen", flush=True)
    return runs[best], entries


def plan_unit(
    sampler: LegalTeamSampler, unit: FightUnit, box_seed: int, budget: Budget, workers: int, folder: Path,
    context: UnitContext | None = None,
) -> dict[str, Any]:
    """Plan one (fight unit, box). `context` replaces the sampled box of `box_seed` with a given one: a
    real playthrough's box (`team_composition.real_box`)."""

    started = time.time()
    if context is None:
        context = prepare_unit(sampler, unit, box_seed, budget.max_turns)
    box, names, items, fixtures = context.box, context.names, context.items, context.fixtures
    heart_scales, starting_item, starter = context.heart_scales, context.starting_item, context.starter
    held_out = [HELD_OUT_SEED_BASE + offset for offset in range(budget.held_out)]
    log = EvaluationLog(folder / "evaluations.jsonl", {"unit": unit.key, "fights": list(unit.fights), "box": box_seed})
    search_log = (folder / "search-log.jsonl").open("w", encoding="utf-8")

    def record(entry: dict[str, Any]) -> None:
        entry["time"] = round(time.time(), 1)
        search_log.write(json.dumps(entry) + "\n")
        search_log.flush()

    timings: dict[str, float] = {}
    mark = time.time()

    def lap(name: str) -> None:
        nonlocal mark
        timings[name] = round(time.time() - mark, 1)
        mark = time.time()

    plan_config = budget.plan
    screen_entries: list[dict[str, Any]] = []

    def screen_record(entry: dict[str, Any]) -> None:
        # The party screen's evaluations, kept for the hard tier's party restarts.
        screen_entries.append(dict(entry))
        record(entry)

    try:
        with ExecutorPool(context.placeholder, workers=workers) as pool:
            pool.recorder = log
            box, profiles = screen_inputs(pool, context)
            party_search = make_party_search(pool, context, box, profiles, plan_config, budget, screen_record)
            (folder / "box.json").write_text(json.dumps([
                {
                    "key": c.key, "species": c.species, "caught": c.caught, "catch_level": c.catch_level,
                    "level": c.level, "candy": c.candy, "scales": c.scales,
                    "gender": c.showdown.get("gender", ""), "solo_score": round(party_search.solo[c.key], 3),
                    "starting_moves": [names[m] for m in starting_moves(
                        profiles[c.key], c.legal, relearn=c.relearn, relearn_budget=max(0, heart_scales - c.scales),
                    )],
                    "legal": [names[m] for m in c.legal], "relearn": [names[m] for m in c.relearn],
                    "set": dict(c.showdown),
                }
                for c in sorted(box, key=lambda c: -party_search.solo[c.key])
            ], indent=1) + "\n", encoding="utf-8")
            log.stage = "party"
            first = party_search.initial()
            if budget.party_screen:
                screened_party, party_steps = party_search.run(first)
            else:
                # The no-party-screen arm: the screen's own start, the six best calc solo scores.
                screened_party, party_steps = first, []
            print(f"  party: {', '.join(party_names(party_search.box, screened_party))}", flush=True)
            lap("party")
            screened = run_party(pool, party_search, screened_party, items, budget, record, log, lap)
            ai_report, ai_results = screened.ai
            damage_report, damage_results = screened.damage
            screened_report, screened_results = screened.screened
            start_plan, tier = screened.start_plan, screened.tier
            chosen, party_restarts = screened, []
            if tier == "hard" and budget.party_restarts > 1:
                chosen, party_restarts = restart_parties(pool, party_search, screened, screen_entries, items,
                                                         budget, record, log)
                lap("party_restarts")
            party, space = chosen.party, chosen.space
            final_plan, final_setup, steps = chosen.plan, chosen.setup, chosen.steps
            checks, restarts = screened.checks, chosen.restarts
            log.stage = "final-heldout"
            if tier == "trivial":
                # The final team and plan are the screened ones: same battles.
                final_report, final_results = {**screened_report, "label": "final"}, screened_results
            else:
                final_report, final_results = evaluate(pool, "final", final_plan, final_setup, held_out, plan_config)
            lap("final_heldout")
            examples = []
            losses = [r for r in final_results if not r["won"]][:1]
            wins = sorted((r for r in final_results if r["won"]), key=lambda r: len(r["playerFainted"]))[:2]
            for result in wins + losses:
                trace = pool.trace(policy_spec(final_plan), result["seed"], setup=final_setup)
                examples.append({
                    "seed": result["seed"], "won": trace["won"], "player_fainted": trace["playerFainted"],
                    "timeline": trace["timeline"], "log": [line for line in trace["log"] if not line.startswith("|t:|")],
                })
            battles_played = pool.battles_played
    finally:
        search_log.close()
        log.close()
    team_card = describe_team(final_setup, space.start(), space)
    plan_card = describe_plan(final_plan, final_setup)
    (folder / "team.txt").write_text(team_card + "\n", encoding="utf-8")
    (folder / "plan.txt").write_text(plan_card + "\n", encoding="utf-8")
    (folder / "plan.json").write_text(json.dumps(final_plan.to_json(), indent=1) + "\n", encoding="utf-8")
    (folder / "team.json").write_text(json.dumps([dict(m) for m in final_setup.player_team], indent=1) + "\n",
                                      encoding="utf-8")
    (folder / "examples.json").write_text(json.dumps(examples, indent=1) + "\n", encoding="utf-8")
    with (folder / "heldout.jsonl").open("w", encoding="utf-8") as handle:
        for label, results in (("screened-ai", ai_results), ("screened-damage", damage_results),
                               ("final", final_results)):
            for result in results:
                handle.write(json.dumps({"policy": label, **compact(result)}) + "\n")
    print("\n".join("    " + line for line in (team_card + "\n" + plan_card).splitlines()), flush=True)
    payload = {
        "unit": unit.key, "fights": list(unit.fights), "label": unit.label, "optional": unit.optional,
        "box_seed": box_seed, "starter": starter, "starting_item": starting_item, "heart_scales": heart_scales,
        "trainers": [fixture.trainer for fixture in fixtures],
        "box": [candidate_label(c) for c in box],
        "party": party_names(party_search.box, party), "party_keys": list(party),
        "party_steps": [step.__dict__ for step in party_steps],
        # The screen's pick; differs from "party" when the hard tier's party restarts chose another.
        "screened_party": party_names(party_search.box, screened_party), "screened_party_keys": list(screened_party),
        "party_restarts": party_restarts,
        "tier": tier, "checks": checks, "restarts": restarts,
        "reports": [screened_report, final_report],
        # reports[0] is the better plan-free default (the search's start).
        "start_policy": "damage-fallback" if start_plan.rules else "ai-fallback",
        "screened_policies": {"ai-fallback": ai_report["score"], "damage-fallback": damage_report["score"]},
        "final_deathless": deathless_rate(final_results),
        "final_stages": stage_summary(final_results),
        "death_pairs": dict(list(death_pair_frequencies(final_results).items())[:12]),
        "ko_share": ko_credit(final_results, final_setup.opponent_species),
        "steps": [step.__dict__ for step in steps],
        "final_setup": final_setup.to_json(),
        "seconds": round(time.time() - started), "timings": timings,
        # Where and on how many executors it ran (hpc/scaling_report.py; the results do not depend on them).
        "workers": workers, "host": platform.node(),
        "battles_played": battles_played, "evaluations_logged": log.evaluations,
        "budget": {
            "held_out": budget.held_out, "trivial_deathless": budget.trivial_deathless,
            "stop_deathless": budget.stop_deathless, "check_battles": budget.check_battles,
            "hard_below": budget.hard_below, "party_restarts": budget.party_restarts,
            "rank_battles": budget.rank_battles, "restarts": budget.restarts, "restart_rounds": budget.restart_rounds,
            "restart_battles_small": budget.restart_battles_small, "restart_battles": budget.restart_battles,
            "restart_start": "scratch", "validation_battles": budget.validation_battles, "plan": plan_config.__dict__,
            "party": budget.party.__dict__,
            # The arms' switches only when an arm sets them, so the frozen version's results.json keeps its form.
            "moveset": {key: value for key, value in budget.moveset.__dict__.items()
                        if key != "search_moves" or not value},
            **({"ablation": budget.ablation, "party_screen": budget.party_screen}
               if budget.ablation != "none" else {}),
        },
    }
    write_atomic(folder / "results.json", json.dumps(payload, indent=1) + "\n")
    print(f"  done in {payload['seconds'] / 60:.1f} min: tier {tier}, final win "
          f"{final_report['score']['win_rate']:.1%}, deathless {payload['final_deathless']:.1%}", flush=True)
    return payload


# ---------------------------------------------------------------------------
# Online engine on the units that need it


def needs_engine(result: Mapping[str, Any], budget: Budget) -> bool:
    return result["final_deathless"] < budget.engine_below and budget.engine_seeds > 0


def engine_unit(result: Mapping[str, Any], budget: Budget, workers: int, folder: Path) -> dict[str, Any]:
    started = time.time()
    setup = setup_from_json(result["final_setup"])
    plan = FightPlan.from_json(json.loads((folder / "plan.json").read_text(encoding="utf-8")))
    seeds = [HELD_OUT_SEED_BASE + offset for offset in range(min(budget.engine_seeds, budget.held_out))]
    plan_records = {}
    for line in (folder / "heldout.jsonl").read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        if entry.pop("policy") == "final":
            plan_records[entry["seed"]] = entry
    engine_dir = folder / "engine"
    engine_dir.mkdir(exist_ok=True)
    journal = engine_dir / "journal.jsonl"
    drop_partial_line(journal)
    done: dict[int, dict[str, Any]] = {}
    if journal.exists():
        for line in journal.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            done[entry["seed"]] = entry
    remaining = [seed for seed in seeds if seed not in done]
    print(f"[{result['unit']} box {result['box_seed']}] engine: {len(seeds)} seeds, {len(remaining)} to play "
          f"(plan alone deathless {result['final_deathless']:.1%})", flush=True)
    if remaining:
        log = EvaluationLog(folder / "evaluations.jsonl", {"unit": result["unit"], "fights": result["fights"],
                                                            "box": result["box_seed"]})
        log.stage = "engine"
        try:
            with ExecutorPool(setup, workers=min(workers, len(remaining)), chunk_size=1) as pool, \
                    journal.open("a", encoding="utf-8") as handle:
                pool.recorder = log

                def on_record(record: dict[str, Any]) -> None:
                    entry = {**compact(record), "online": record.get("online"), "deviations": record.get("deviations")}
                    handle.write(json.dumps(entry) + "\n")
                    handle.flush()
                    done[record["seed"]] = entry
                    print(f"    engine seed {record['seed']}: won {record['won']}, "
                          f"deaths {len(record['playerFainted'])}, overrides "
                          f"{(record.get('online') or {}).get('deviations', 0)} ({len(done)}/{len(seeds)})", flush=True)

                pool.evaluate_streaming(policy_spec(plan, kind="online", online=budget.online), remaining, on_record)
        finally:
            log.close()
    engine_records = [done[seed] for seed in seeds]
    base_records = [plan_records[seed] for seed in seeds]
    opponents = setup.opponent_count
    plan_score = summarize(base_records, opponents).to_dict()
    engine_score = summarize(engine_records, opponents).to_dict()
    payload = {
        "unit": result["unit"], "box_seed": result["box_seed"], "seeds": len(seeds),
        "plan": plan_score, "engine": engine_score,
        "paired": paired_comparison(base_records, engine_records, opponents),
        "usage": {key: value for key, value in online_usage(engine_records).items() if key != "events"},
        "overrides": online_usage(engine_records)["events"],
        "config": budget.online.to_json(),
        "seconds_this_session": round(time.time() - started),
        "workers": min(workers, len(remaining)) if remaining else 0, "host": platform.node(),
    }
    write_atomic(folder / "engine.json", json.dumps(payload, indent=1) + "\n")
    paired = payload["paired"]
    print(f"  engine: deathless {plan_score['win_within_deaths']['0']:.1%} -> "
          f"{engine_score['win_within_deaths']['0']:.1%}, value {paired['nuzlocke_value_difference']:+.3f}", flush=True)
    return payload


# ---------------------------------------------------------------------------
# Extra battles on a finished run

# The two plan-free defaults, as the run's screened_policies name them.
EXTRA_POLICIES: tuple[tuple[str, Mapping[str, Any]], ...] = (("ai", {}), ("damage", {"fallback": "damage"}))
# The run's own baseline battles replayed on this many held-out seeds: the same box, team and battles, or the
# task stops (the extra battles would not be comparable with the run).
EXTRA_CHECK_SEEDS = 100


def comparable_record(record: Mapping[str, Any]) -> dict[str, Any]:
    """A battle record for the extras' replay check: an errored battle keeps only its error's first line. The
    rest is a stack trace that names the code's folder (`~/planner` for final-v1, `~/planner-ablation` for its
    extras), so the same battle would otherwise compare as different."""

    error = record.get("error")
    return {**record, "error": error.splitlines()[0] if error else error}


def naive_party(party_search: PartySearch, sampler: LegalTeamSampler) -> tuple[str, ...]:
    """A team picked without looking at the opponent (the baseline): the six highest base stat totals
    within the party rules (one form per catch, one Rare Candy, the fight's Heart Scales), highest first,
    ties by key."""

    party: list[str] = []
    order = sorted(party_search.box, key=lambda key: (-sampler.base_stat_total(party_search.box[key].species), key))
    for key in order:
        if len(party) < 6 and party_search.legal(party + [key]):
            party.append(key)
    return tuple(party)


def game_default_moves(sampler: LegalTeamSampler, candidate: BoxCandidate, checkpoint: Any) -> tuple[tuple[str, ...], list[str]]:
    """The candidate's moves at its level when the player never manages them
    (`LegalTeamSampler.default_moves`), kept to its move pools; returns the moves and those dropped for being
    outside the pools (none expected; recorded, not hidden)."""

    if candidate.catch_level is None:
        raise ValueError(f"{candidate.key}: no catch level (not a run box)")
    state = replace(checkpoint, level_cap=candidate.level)
    outcome = {"species": candidate.species, "path": list(candidate.path)}
    moves = sampler.default_moves(candidate.caught or candidate.species, outcome, state, candidate.catch_level)
    allowed = set(candidate.legal) | set(candidate.relearn)
    return tuple(move for move in moves if move in allowed), [move for move in moves if move not in allowed]


def default_setup(
    party_search: PartySearch, party: Sequence[str], sampler: LegalTeamSampler, checkpoint: Any,
) -> tuple[FightSetup, dict[str, list[str]]]:
    """`party_search.setup(party)` (order, starting item, gauntlet) with the game's default moves."""

    base = party_search.setup(party)
    team, dropped = [], {}
    for key, member in zip(party, base.player_team):
        moves, outside = game_default_moves(sampler, party_search.box[key], checkpoint)
        if not moves:
            raise RuntimeError(f"{key}: no default move inside its move pools")
        if outside:
            dropped[key] = outside
        team.append({**member, "moves": [party_search.names.get(move, move) for move in moves]})
    return replace(base, player_team=tuple(team)), dropped


def extras_unit(
    sampler: LegalTeamSampler, unit: FightUnit, box_seed: int, budget: Budget, workers: int, folder: Path,
    source: Path,
) -> dict[str, Any]:
    """The extra battles for one unit of a finished run (`source`, its unit folder), all on the run's
    held-out seeds:

    - the baseline grid, plan-free: team (the run's screened party, or `naive_party`) x moves (the screen's
      calc-picked starting moves, or the game's default) x policy (the trainer AI's clicks for our side, or
      the highest-damage move). The run already played the screened party with calc moves under both
      policies (`heldout.jsonl`); the other six cells are played here.
    - the ablation arms' reference where the run's hard tier picked another party: the first party's
      searched team and plan (elsewhere the run's final team and plan are that reference).

    Writes `extras.json`: each cell's score and its seed-by-seed comparison with the run's final plan."""

    started = time.time()
    result = json.loads((source / "results.json").read_text(encoding="utf-8"))
    if (result["budget"]["held_out"], result["budget"].get("ablation", "none")) != (budget.held_out, "none"):
        raise ValueError(f"{source}: held-out battles {result['budget']['held_out']} (here {budget.held_out}) "
                         f"or an ablation arm; the extra battles pair with a frozen-version run's held-out seeds")
    run_records: dict[str, dict[int, dict[str, Any]]] = {}
    for line in (source / "heldout.jsonl").read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        run_records.setdefault(entry.pop("policy"), {})[entry["seed"]] = entry
    context = prepare_unit(sampler, unit, box_seed, budget.max_turns)
    checkpoint = sampler.checkpoint_state(unit.fights[0])
    held_out = [HELD_OUT_SEED_BASE + offset for offset in range(budget.held_out)]
    check_seeds = held_out[:EXTRA_CHECK_SEEDS]
    final = [run_records["final"][seed] for seed in held_out]
    with ExecutorPool(context.placeholder, workers=workers) as pool:
        box, profiles = screen_inputs(pool, context)
        party_search = make_party_search(pool, context, box, profiles, budget.plan, budget)
        teams = {"screened": tuple(result["screened_party_keys"]), "naive": naive_party(party_search, sampler)}
        setups: dict[str, FightSetup] = {}
        dropped: dict[str, dict[str, list[str]]] = {}
        for team, party in teams.items():
            setups[f"{team}-calc"] = party_search.setup(party)
            setups[f"{team}-default"], dropped[team] = default_setup(party_search, party, sampler, checkpoint)
        cells = [(f"{moves}-{policy}", moves, rules) for moves in setups if moves != "screened-calc"
                 for policy, rules in EXTRA_POLICIES]
        jobs = [EvaluationJob(policy_spec(FightPlan(rules=dict(rules))), held_out, setups[moves])
                for _, moves, rules in cells]
        jobs += [EvaluationJob(policy_spec(FightPlan(rules=dict(rules))), check_seeds, setups["screened-calc"])
                 for _, rules in EXTRA_POLICIES]
        restarts = result.get("party_restarts") or []
        chosen = restarts[-1]["chosen"] if restarts else 0
        if chosen:
            first = restarts[0]
            jobs.append(EvaluationJob(policy_spec(FightPlan.from_json(first["plan"])), held_out,
                                      FightSetup.from_json(first["final_setup"])))
        before = pool.battles_played
        outputs = pool.evaluate_many(jobs)
        battles = pool.battles_played - before
    opponents = setups["screened-calc"].opponent_count

    def ordered(records: Sequence[Mapping[str, Any]], seeds: Sequence[int]) -> list[dict[str, Any]]:
        by_seed = {record["seed"]: compact(record) for record in records}
        return [by_seed[seed] for seed in seeds]

    for (policy, _), records in zip(EXTRA_POLICIES, outputs[len(cells):len(cells) + len(EXTRA_POLICIES)]):
        replayed = [comparable_record(record) for record in ordered(records, check_seeds)]
        expected = [comparable_record(run_records[f"screened-{policy}"][seed]) for seed in check_seeds]
        if replayed != expected:
            raise RuntimeError(f"the run's screened-{policy} battles came out differently on its first "
                               f"{len(check_seeds)} held-out seeds: not the run's box, team or engine")

    def cell_entry(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        records = ordered(records, held_out)
        return {"score": summarize(records, opponents).to_dict(),
                "final_minus_cell": paired_comparison(records, final, opponents)}

    if chosen:
        reference = {"party": "first", "names": restarts[0]["names"], **cell_entry(outputs[-1])}
    else:
        reference = {"party": "final", "names": result["party"]}
    names = {team: party_names(party_search.box, party) for team, party in teams.items()}
    payload = {
        "unit": unit.key, "fights": list(unit.fights), "label": unit.label, "box_seed": box_seed,
        "source": str(source), "tier": result["tier"],
        "teams": names, "team_keys": {team: list(party) for team, party in teams.items()},
        "movesets": {moves: [member["moves"] for member in setup.player_team] for moves, setup in setups.items()},
        "default_moves_dropped": dropped,
        "cells": {label: cell_entry(records) for (label, _, _), records in zip(cells, outputs)},
        "check": {"seeds": len(check_seeds), "policies": [policy for policy, _ in EXTRA_POLICIES],
                  "identical": True},
        "reference": reference,
        "battles": battles, "seconds": round(time.time() - started), "workers": workers, "host": platform.node(),
    }
    write_atomic(folder / "extras.json", json.dumps(payload, indent=1) + "\n")
    print(f"  extras: {len(cells)} baseline cells" + (", first party's reference" if chosen else "")
          + f", {battles:,} battles in {payload['seconds'] / 60:.1f} min; naive team: "
          + ", ".join(names["naive"]), flush=True)
    return payload


def build_extras_table(output: Path, units: Sequence[FightUnit], boxes: Sequence[int]) -> dict[str, Any]:
    """Per fight, the baseline grid's deathless win rates (means over the boxes with extra battles)."""

    labels = [f"{team}-{moves}-{policy}" for team in ("screened", "naive") for moves in ("calc", "default")
              for policy, _ in EXTRA_POLICIES]
    rows = []
    for unit in units:
        entries = []
        for box in boxes:
            path = output / unit.key / f"box{box}" / "extras.json"
            if path.exists():
                entries.append(json.loads(path.read_text(encoding="utf-8")))
        row: dict[str, Any] = {"unit": unit.key, "label": unit.label, "boxes": len(entries)}
        if entries:
            row["deathless"] = {
                label: statistics.fmean(entry["cells"][label]["score"]["win_within_deaths"]["0"] for entry in entries)
                for label in labels if label in entries[0]["cells"]
            }
            row["references"] = sum(entry["reference"]["party"] == "first" for entry in entries)
        rows.append(row)
    summary = {"fights": rows, "updated": time.strftime("%Y-%m-%d %H:%M")}
    write_atomic(output / "summary.json", json.dumps(summary, indent=1) + "\n")
    shown = [label for label in labels if label != "screened-calc-ai" and label != "screened-calc-damage"]
    lines = [
        f"# Extra battles, updated {summary['updated']}", "",
        "Deathless win rate per fight, mean over boxes, no plan. Team: screened = the run's party screen, naive =",
        "the six highest base stat totals; moves: calc = the screen's starting moves, default = the game's; policy:",
        "ai = the trainer AI's clicks for our side, damage = the highest-damage move. The run's own screened-calc",
        "cells are in its table. References = boxes where the hard tier picked another party (first party played).",
        "", "| fight | boxes | " + " | ".join(shown) + " | references |",
        "|---|---:|" + "---:|" * (len(shown) + 1),
    ]
    for row in rows:
        values = " | ".join(_pct(row.get("deathless", {}).get(label)) for label in shown)
        lines.append(f"| {row['unit']} | {row['boxes']} | {values} | {row.get('references', '-')} |")
    write_atomic(output / "table.md", "\n".join(lines) + "\n")
    return summary


# ---------------------------------------------------------------------------
# Tables


def _pct(value: float | None) -> str:
    return "-" if value is None else f"{100 * value:.1f}%"


def build_table(output: Path, units: Sequence[FightUnit], boxes: Sequence[int]) -> dict[str, Any]:
    """Per fight across boxes, and per box across fights, from the files on disk."""

    rows = []
    per_box: dict[int, dict[str, Any]] = {box: {} for box in boxes}
    for unit in units:
        results, engines = [], []
        for box in boxes:
            folder = output / unit.key / f"box{box}"
            path = folder / "results.json"
            if not path.exists():
                continue
            result = json.loads(path.read_text(encoding="utf-8"))
            results.append(result)
            per_box[box][unit.key] = result
            if (folder / "engine.json").exists():
                engine = json.loads((folder / "engine.json").read_text(encoding="utf-8"))
                engines.append(engine)
                result["engine"] = engine
        if not results:
            rows.append({"unit": unit.key, "label": unit.label, "boxes": 0})
            continue
        finals = [result["reports"][1]["score"] for result in results]
        screened = [result["reports"][0]["score"] for result in results]
        killers: Counter[str] = Counter()
        for result in results:
            for pair, count in result["death_pairs"].items():
                killers[pair.split("|")[1]] += count
        mean = statistics.fmean
        rows.append({
            "unit": unit.key, "label": unit.label, "optional": unit.optional, "boxes": len(results),
            "tiers": dict(Counter(result["tier"] for result in results)),
            "screened_win": mean(s["win_rate"] for s in screened),
            "screened_deathless": mean(s["win_within_deaths"]["0"] for s in screened),
            "win": mean(f["win_rate"] for f in finals),
            "within": {k: mean(f["win_within_deaths"][k] for f in finals) for k in ("0", "1", "2")},
            "deaths": mean(f["mean_player_fainted"] for f in finals),
            "worst_box_deathless": min(f["win_within_deaths"]["0"] for f in finals),
            "minutes": mean(result["seconds"] for result in results) / 60,
            "killers": dict(killers.most_common(4)),
            "engine": {
                "boxes": len(engines),
                "deathless_plan": mean(e["plan"]["win_within_deaths"]["0"] for e in engines) if engines else None,
                "deathless_engine": mean(e["engine"]["win_within_deaths"]["0"] for e in engines) if engines else None,
                "deaths_plan": mean(e["plan"]["mean_player_fainted"] for e in engines) if engines else None,
                "deaths_engine": mean(e["engine"]["mean_player_fainted"] for e in engines) if engines else None,
                "value_difference": mean(e["paired"]["nuzlocke_value_difference"] for e in engines) if engines else None,
            },
            "stages": [result.get("final_stages") for result in results if result.get("final_stages")],
        })
    box_rows = []
    for box in boxes:
        planned = per_box[box]
        deaths = {key: result["reports"][1]["score"]["mean_player_fainted"] for key, result in planned.items()}
        box_rows.append({
            "box": box, "units": len(planned),
            "starter": next((result.get("starter") for result in planned.values()), None),
            "deathless": {key: result["final_deathless"] for key, result in planned.items()},
            "deaths": deaths,
            "total_mean_deaths": sum(deaths.values()),
            "lowest_win": min((result["reports"][1]["score"]["win_rate"] for result in planned.values()), default=None),
        })
    summary = {"fights": rows, "boxes": box_rows, "updated": time.strftime("%Y-%m-%d %H:%M")}
    write_atomic(output / "summary.json", json.dumps(summary, indent=1) + "\n")

    lines = [
        f"# All fights: box planner results (updated {summary['updated']})", "",
        "Per fight, means over the planned boxes. Screened = the screened party under the better of the two",
        "plan-free defaults (the trainer AI's clicks for our side, or the highest-damage move); final = the",
        "searched team and plan (the screened ones for trivial fights). Tiers: trivial = no search needed,",
        "searched = plan + move + item search, hard = still below the hard-tier deathless rate after that",
        "search: the same search on the party screen's next best parties, the best party picked on validation",
        "seeds (plus plan searches from scratch when --restarts is set). Win rates",
        "and deaths on the held-out seeds. Killers = opponent species out when our Pokémon fainted (final, all",
        "boxes). Engine = the online turn engine on its first held-out seeds, on units below the engine gate.", "",
        "| fight | trainer | boxes | tiers | screened win / deathless | final win | ≤0 | ≤1 | ≤2 deaths "
        "| deaths/battle | worst box ≤0 | engine ≤0 plan→engine (boxes) | killers | min/box |",
        "|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|---|---:|",
    ]
    for row in rows:
        if not row["boxes"]:
            lines.append(f"| {row['unit']} | {row['label']} | 0 | | | | | | | | | | | |")
            continue
        engine = row["engine"]
        engine_text = (
            f"{_pct(engine['deathless_plan'])} → {_pct(engine['deathless_engine'])} ({engine['boxes']})"
            if engine["boxes"] else "-"
        )
        tiers = ", ".join(f"{name} {count}" for name, count in sorted(row["tiers"].items()))
        killers = ", ".join(f"{species} {count}" for species, count in row["killers"].items())
        lines.append(
            f"| {row['unit']} | {row['label']}{' (optional)' if row['optional'] else ''} | {row['boxes']} | {tiers} "
            f"| {_pct(row['screened_win'])} / {_pct(row['screened_deathless'])} | {_pct(row['win'])} "
            f"| {_pct(row['within']['0'])} | {_pct(row['within']['1'])} | {_pct(row['within']['2'])} "
            f"| {row['deaths']:.2f} | {_pct(row['worst_box_deathless'])} | {engine_text} | {killers} "
            f"| {row['minutes']:.1f} |"
        )
    gauntlets = [row for row in rows if row.get("stages")]
    for row in gauntlets:
        lines += ["", f"Gauntlet {row['unit']} (final plans, per box): battle reached / won / our mean deaths after it"]
        for stages in row["stages"]:
            lines.append("- " + "; ".join(
                f"battle {s['battle']}: {_pct(s['reached'])} / {_pct(s['won'])} / "
                f"{'-' if s['mean_deaths_after'] is None else format(s['mean_deaths_after'], '.2f')}"
                for s in stages
            ))
    lines += [
        "", "## Per box (run)", "",
        "Deaths per battle of each fight's final plan, summed over the planned fights. Each fight starts from the",
        "run's full box (fights are independent; deaths do not carry over), so the sum is how many Pokémon the",
        "run would lose in expectation if every fight were played from a full box.", "",
        "| box | starter | fights planned | sum of deaths/battle | lowest final win | fights below 99% deathless |",
        "|---:|---|---:|---:|---:|---|",
    ]
    for row in box_rows:
        risky = ", ".join(f"{key} {_pct(rate)}" for key, rate in row["deathless"].items() if rate < 0.99)
        lines.append(
            f"| {row['box']} | {row['starter'] or '-'} | {row['units']} | {row['total_mean_deaths']:.2f} "
            f"| {_pct(row['lowest_win'])} | {risky or '-'} |"
        )
    write_atomic(output / "table.md", "\n".join(lines) + "\n")
    return summary


# ---------------------------------------------------------------------------
# Command line


def smoke_budget() -> Budget:
    """Tiny budgets that still take every path of the frozen version on every fight: search, the
    hard tier's party restarts (where the screen confirmed another party), engine. Plan restarts stay
    off, as in the final run (`replace(smoke_budget(), restarts=2)` exercises them)."""

    return Budget(
        held_out=40,
        party=PartyConfig(screen_battles=8, confirm_battles=16, finalists=2, iterations=1, neighbours=2),
        moveset=MovesetConfig(rounds=2, screen_battles=8, confirm_battles=16, finalists=2, plan_rounds=1),
        plan=SearchConfig(objective="nuzlocke", top_pairs=2, death_pairs=2, screen_battles=8, confirm_battles=16,
                          finalists=2, rounds=1),
        trivial_deathless=2.0, stop_deathless=2.0, check_battles=20, hard_below=2.0,
        party_restarts=2, rank_battles=20, restarts=0, restart_rounds=1,
        restart_battles_small=200, restart_battles=200,
        validation_battles=40, engine_below=2.0, engine_seeds=1,
        online=OnlineConfig(batches=(4, 4), confirm=8, max_rollouts=80),
    )


def default_workers() -> int:
    """`$SLURM_CPUS_PER_TASK` inside a SLURM job, else 10 (the 6-core PC)."""

    return int(os.environ.get("SLURM_CPUS_PER_TASK") or 10)


def array_tasks(units: Sequence[FightUnit], boxes: Sequence[int]) -> list[tuple[FightUnit, int]]:
    """One SLURM array task per (fight unit, box), box-major like the one-machine loop: task
    `i * len(units) + j` is box `boxes[i]`, unit `units[j]`."""

    return [(unit, box) for box in boxes for unit in units]


def task_entries(tasks: Sequence[tuple[FightUnit, int]]) -> list[dict[str, Any]]:
    return [{"task": index, "unit": unit.key, "fights": list(unit.fights), "box": box}
            for index, (unit, box) in enumerate(tasks)]


def check_task_list(output: Path, tasks: Sequence[tuple[FightUnit, int]]) -> None:
    """A task must mean what it meant when the array was submitted: the `tasks.json` that
    `--list-tasks` wrote, when there is one, has to equal these --fights and --boxes' tasks.
    A run folder keeps the task list it started with."""

    path = output / "tasks.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8")) != task_entries(tasks):
        raise SystemExit(f"{path} lists other tasks than these --fights and --boxes give; a run folder keeps "
                         "the tasks it was listed with (use another --output for other fights or boxes)")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fights", default="1-27", help="fight numbers, e.g. 1-27 or 3,19 (a gauntlet fight selects the gauntlet)")
    parser.add_argument("--boxes", default="1-6", help="box (run) seeds, e.g. 1-6")
    parser.add_argument("--phase", choices=("all", "plan", "engine", "table"), default="all")
    parser.add_argument("--workers", type=int, default=default_workers(),
                        help="executor processes (default: $SLURM_CPUS_PER_TASK, else 10)")
    parser.add_argument("--list-tasks", action="store_true",
                        help="write tasks.json and command.txt, print one line per array task (index, unit, box); "
                             "plan nothing")
    parser.add_argument("--task", type=int, default=None,
                        help="run only this array task (e.g. $SLURM_ARRAY_TASK_ID): its unit's planning, then the "
                             "engine if the gate says so; no tables (a final --phase table builds them)")
    parser.add_argument("--smoke", action="store_true", help="tiny budgets through every path (search, party restarts, engine)")
    defaults = Budget()
    parser.add_argument("--held-out-battles", type=int, default=defaults.held_out)
    parser.add_argument("--max-turns", type=int, default=defaults.max_turns)
    parser.add_argument("--trivial-deathless", type=float, default=defaults.trivial_deathless,
                        help="no search when the screened party wins deathless in at least this share of held-out battles")
    parser.add_argument("--stop-deathless", type=float, default=defaults.stop_deathless,
                        help="stop the move/plan search after a round once a check wins deathless this often")
    parser.add_argument("--check-battles", type=int, default=defaults.check_battles)
    parser.add_argument("--hard-below", type=float, default=defaults.hard_below,
                        help="hard tier when the searched team wins deathless in fewer check battles than this")
    parser.add_argument("--party-restarts", type=int, default=defaults.party_restarts,
                        help="hard tier: parties searched in all, the screened one and the screen's next best "
                             "(1 = off)")
    parser.add_argument("--rank-battles", type=int, default=defaults.rank_battles,
                        help="common seeds ranking the screen's confirmed parties for the party restarts")
    parser.add_argument("--restarts", type=int, default=defaults.restarts,
                        help="hard tier: plan searches from scratch on the searched team, alternating the "
                             "damage and AI fallbacks as starts (0 = off, the default)")
    parser.add_argument("--restart-rounds", type=int, default=defaults.restart_rounds,
                        help="at most this many rounds per search from scratch")
    parser.add_argument("--restart-battles", type=int, default=defaults.restart_battles,
                        help="battles per search from scratch, fights with >= 5 opponents")
    parser.add_argument("--restart-battles-small", type=int, default=defaults.restart_battles_small,
                        help="battles per search from scratch, fights with <= 4 opponents")
    parser.add_argument("--validation-battles", type=int, default=defaults.validation_battles)
    parser.add_argument("--engine-below", type=float, default=defaults.engine_below,
                        help="online engine on units whose final plan wins deathless in fewer held-out battles than this")
    parser.add_argument("--engine-seeds", type=int, default=defaults.engine_seeds)
    parser.add_argument("--engine-max-rollouts", type=int, default=defaults.online.max_rollouts)
    parser.add_argument("--rounds", type=int, default=defaults.moveset.rounds, help="move/item pass + plan pass repetitions")
    parser.add_argument("--plan-rounds", type=int, default=defaults.moveset.plan_rounds)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--ablation", choices=ABLATIONS, default="none",
                        help="ablation arm: one part left out, one party, no engine (none = the frozen "
                             "version; reference = one party, no engine, nothing left out)")
    parser.add_argument("--extras-of", default=None,
                        help="play the extra battles (baseline grid, first-party reference) for this finished "
                             "run instead of planning: a run folder, or a run name next to --output")
    parser.add_argument("--no-redraw-hidden", action="store_true",
                        help="the online engine's rollouts keep the drawn lengths of sleep, confusion, partial "
                             "trapping and locked moves, as in the production run final-v1 (default: redraw them)")
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    # Species and the tables use characters the Windows console code page lacks.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if arguments.smoke:
        budget = smoke_budget()
    else:
        budget = replace(
            defaults,
            held_out=arguments.held_out_battles, max_turns=arguments.max_turns,
            trivial_deathless=arguments.trivial_deathless, stop_deathless=arguments.stop_deathless,
            check_battles=arguments.check_battles, hard_below=arguments.hard_below,
            party_restarts=arguments.party_restarts, rank_battles=arguments.rank_battles, restarts=arguments.restarts,
            restart_rounds=arguments.restart_rounds, restart_battles=arguments.restart_battles,
            restart_battles_small=arguments.restart_battles_small, validation_battles=arguments.validation_battles,
            engine_below=arguments.engine_below, engine_seeds=arguments.engine_seeds,
            moveset=replace(defaults.moveset, rounds=arguments.rounds, plan_rounds=arguments.plan_rounds),
            plan=replace(defaults.plan, seed=arguments.seed),
            online=replace(defaults.online, max_rollouts=arguments.engine_max_rollouts),
        )
    budget = ablation_budget(budget, arguments.ablation)
    if arguments.no_redraw_hidden:
        budget = replace(budget, online=replace(budget.online, redraw_hidden=False))
    if arguments.extras_of and arguments.ablation != "none":
        parser.error("--extras-of plays a finished run's extra battles; it takes no --ablation")
    sampler = LegalTeamSampler()
    wanted = set(parse_numbers(arguments.fights))
    units = [unit for unit in fight_units(sampler) if wanted & set(unit.fights)]
    boxes = parse_numbers(arguments.boxes)
    tasks = array_tasks(units, boxes)
    output = arguments.output
    output.mkdir(parents=True, exist_ok=True)
    extras_source: Path | None = None
    if arguments.extras_of:
        extras_source = Path(arguments.extras_of)
        if not extras_source.is_absolute() and not extras_source.exists():
            extras_source = output.parent / arguments.extras_of
        if not extras_source.is_dir() or extras_source.resolve() == output.resolve():
            parser.error(f"--extras-of {arguments.extras_of}: no finished run folder there (other than --output)")

    def folder_of(unit: FightUnit, box: int) -> Path:
        return output / unit.key / f"box{box}"

    def plan_step(unit: FightUnit, box: int) -> str:
        """"skip" (already planned), "ok" or "failed"."""
        folder = folder_of(unit, box)
        if (folder / "results.json").exists():
            return "skip"
        if folder.exists():
            # An interrupted or failed unit starts over.
            shutil.rmtree(folder)
        folder.mkdir(parents=True)
        try:
            plan_unit(sampler, unit, box, budget, arguments.workers, folder)
        except Exception:  # noqa: BLE001 - one failed unit must not end a multi-day run
            message = traceback.format_exc()
            (folder / "error.txt").write_text(message, encoding="utf-8")
            print(f"[{unit.key} box {box}] FAILED:\n{message}", flush=True)
            return "failed"
        return "ok"

    def engine_step(unit: FightUnit, box: int) -> str:
        """"skip" (not planned, already played, or above the gate), "ok" or "failed"."""
        folder = folder_of(unit, box)
        path = folder / "results.json"
        if not path.exists() or (folder / "engine.json").exists():
            return "skip"
        result = json.loads(path.read_text(encoding="utf-8"))
        if not needs_engine(result, budget):
            return "skip"
        try:
            engine_unit(result, budget, arguments.workers, folder)
        except Exception:  # noqa: BLE001
            message = traceback.format_exc()
            (folder / "engine-error.txt").write_text(message, encoding="utf-8")
            print(f"[{unit.key} box {box}] ENGINE FAILED:\n{message}", flush=True)
            return "failed"
        return "ok"

    def extras_step(unit: FightUnit, box: int) -> str:
        """"skip" (already played), "ok" or "failed" (also when the run has not planned the unit)."""
        assert extras_source is not None
        folder = folder_of(unit, box)
        if (folder / "extras.json").exists():
            return "skip"
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True)
        source = extras_source / unit.key / f"box{box}"
        try:
            if not (source / "results.json").exists():
                raise FileNotFoundError(f"{source / 'results.json'}: the run has not planned this unit")
            print(f"[{unit.key} box {box}] extra battles of {source}", flush=True)
            extras_unit(sampler, unit, box, budget, arguments.workers, folder, source)
        except Exception:  # noqa: BLE001
            message = traceback.format_exc()
            (folder / "error.txt").write_text(message, encoding="utf-8")
            print(f"[{unit.key} box {box}] EXTRAS FAILED:\n{message}", flush=True)
            return "failed"
        return "ok"

    if arguments.list_tasks:
        check_task_list(output, tasks)
        write_atomic(output / "command.txt", " ".join(sys.argv) + "\n")
        write_atomic(output / "tasks.json", json.dumps(task_entries(tasks), indent=1) + "\n")
        for entry in task_entries(tasks):
            print(f"{entry['task']}\t{entry['unit']}\tbox{entry['box']}", flush=True)
        return

    if arguments.task is not None:
        # One array task: one unit, planned and then played by the engine in the same
        # job, since the box-major order only matters on one machine. Tasks write only their own folder;
        # command.txt, tasks.json and the tables have one writer each (--list-tasks, --phase table).
        if arguments.phase == "table":
            parser.error("--task runs one unit; build the tables with --phase table and no --task")
        if not 0 <= arguments.task < len(tasks):
            parser.error(f"--task {arguments.task}: these --fights and --boxes give {len(tasks)} tasks "
                         f"(0-{len(tasks) - 1})")
        check_task_list(output, tasks)
        unit, box = tasks[arguments.task]
        print(f"task {arguments.task}: {unit.key} box {box}, {arguments.workers} workers -> {output}", flush=True)
        statuses = []
        if extras_source is not None:
            sys.exit(1 if extras_step(unit, box) == "failed" else 0)
        if arguments.phase in ("all", "plan"):
            statuses.append(plan_step(unit, box))
        if arguments.phase in ("all", "engine"):
            statuses.append(engine_step(unit, box))
        # A failed unit fails its task, so `sacct` shows it; its error.txt says why.
        sys.exit(1 if "failed" in statuses else 0)

    if arguments.phase != "table":
        # (the tables-only job after an array keeps the command --list-tasks recorded)
        write_atomic(output / "command.txt", " ".join(sys.argv) + "\n")
    print(f"{len(units)} fight units x {len(boxes)} boxes -> {output}", flush=True)
    if extras_source is not None:
        if arguments.phase != "table":
            for box in boxes:
                for unit in units:
                    extras_step(unit, box)
        build_extras_table(output, units, boxes)
        print((output / "table.md").read_text(encoding="utf-8"), flush=True)
        return
    # Box-major: each box (run) gets every fight planned, then the engine on its
    # gated units, before the next box starts. A run stopped early leaves
    # complete runs across all fights rather than every run without Brawly.
    for box in boxes:
        if arguments.phase in ("all", "plan"):
            for unit in units:
                if plan_step(unit, box) != "skip":
                    build_table(output, units, boxes)
        if arguments.phase in ("all", "engine"):
            for unit in units:
                if engine_step(unit, box) != "skip":
                    build_table(output, units, boxes)
    build_table(output, units, boxes)
    print((output / "table.md").read_text(encoding="utf-8"), flush=True)


if __name__ == "__main__":
    main()
