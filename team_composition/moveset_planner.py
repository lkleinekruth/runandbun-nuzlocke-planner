"""Plan-aware moveset and item choice, searched together with the fight plan.

The fight planner (`battle_solver.fight_planner`) scores a team by simulating
whole battles against the trainer AI under a searched fight plan. This module
adds each member's four moves and held item as search dimensions:

- A member's moves come from its legal pool at the checkpoint: level-up moves
  along its evolution path up to its own level, plus compatible TM/HM/tutor
  moves available by then (exported per member, `moveset-space.json`).
- TM/HM moves are consumed on use, so a TM move can be on at most as many
  members as there are copies (`single_use`); tutor moves are unlimited.
- A member's `relearn` moves come back only through the move relearner, one
  Heart Scale each, and its `scales` are what its evolution needed; across
  the team they spend at most the fight's `heart_scales`.
- Held items come from the checkpoint's inventory (`items`): unique items are
  limited to their copies across the team, farmed berries are unlimited.
- A pass tries every legal single change of one member (one move swapped, or
  its item replaced) against the current plan on shared seeds, and keeps the
  best change only if it passes the plan search's paired acceptance test. Plan
  passes (`PlanSearch`) follow, because a plan's orders name moves and a new
  move needs orders to be used well.

The objective is whatever the plan search optimises (`SearchConfig`), normally
the death-aware "nuzlocke" score.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field, replace
import json
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

from battle_solver.fight_planner import (
    EvaluationJob, ExecutorPool, FightPlan, FightSetup, PlanSearch, SearchConfig, policy_spec, to_id,
)

# Moveset passes draw seeds from here, apart from the plan search's ranges
# (seed * 1,000,003 + counter), validation (1.4e9+) and held-out (1.5e9+).
MOVESET_SEED_BASE = 300_000_000


@dataclass(frozen=True)
class MemberPool:
    species: str
    moves: tuple[str, ...]
    legal: tuple[str, ...]
    item: str | None = None
    # The part of `legal` that costs a Heart Scale per move, and the scales
    # this form's evolution already spent.
    relearn: tuple[str, ...] = ()
    scales: int = 0


@dataclass(frozen=True)
class TeamChoice:
    """What the search varies: each member's moves (ids) and held item (name)."""

    movesets: tuple[tuple[str, ...], ...]
    items: tuple[str | None, ...]

    def with_moves(self, member: int, moves: Sequence[str]) -> TeamChoice:
        return replace(self, movesets=self.movesets[:member] + (tuple(moves),) + self.movesets[member + 1:])

    def with_item(self, member: int, item: str | None) -> TeamChoice:
        return replace(self, items=self.items[:member] + (item,) + self.items[member + 1:])


@dataclass(frozen=True)
class MovesetSpace:
    """Legal moves per member, TM/HM copies, the item inventory, and move names.

    `items` maps an item name to its copies, or to None when it is unlimited
    (farmed berries). An empty `items` leaves held items out of the search.
    `heart_scales`: the Heart Scales the team may spend (None: no limit).
    """

    members: tuple[MemberPool, ...]
    single_use: Mapping[str, int]
    names: Mapping[str, str]
    items: Mapping[str, int | None] = field(default_factory=dict)
    heart_scales: int | None = None

    @classmethod
    def load(cls, path: Path | str, team_index: int) -> MovesetSpace:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        team = next(entry for entry in payload["teams"] if int(entry["index"]) == team_index)
        return cls.from_payload(payload, team["members"])

    @classmethod
    def from_payload(cls, payload: Mapping[str, Any], members: Sequence[Mapping[str, Any]]) -> MovesetSpace:
        return cls(
            members=tuple(
                MemberPool(
                    species=str(member["species"]),
                    moves=tuple(to_id(move) for move in member["moves"]),
                    legal=tuple(to_id(move) for move in member["legal"]),
                    item=member.get("item"),
                    relearn=tuple(to_id(move) for move in member.get("relearn", ())),
                    scales=int(member.get("scales", 0)),
                )
                for member in members
            ),
            single_use={to_id(move): int(count) for move, count in payload.get("single_use", {}).items()},
            names={to_id(move): str(name) for move, name in payload.get("names", {}).items()},
            items={str(name): (None if count is None else int(count)) for name, count in payload.get("items", {}).items()},
            heart_scales=payload.get("heart_scales"),
        )

    def scales_spent(self, choice: TeamChoice) -> int:
        """Heart Scales the team uses: evolutions plus relearned moves."""

        return sum(
            member.scales + len(set(moves) & set(member.relearn))
            for member, moves in zip(self.members, choice.movesets)
        )

    def start(self) -> TeamChoice:
        return TeamChoice(
            movesets=tuple(member.moves for member in self.members),
            items=tuple(member.item for member in self.members),
        )

    def violations(self, choice: TeamChoice) -> list[str]:
        """Every way `choice` breaks the legality rules (empty when legal)."""

        movesets, items = choice.movesets, choice.items
        if len(movesets) != len(self.members) or len(items) != len(self.members):
            return [f"expected {len(self.members)} members"]
        problems = []
        for member, moves in zip(self.members, movesets):
            if not 1 <= len(moves) <= 4:
                problems.append(f"{member.species} has {len(moves)} moves")
            if len(set(moves)) != len(moves):
                problems.append(f"{member.species} repeats a move")
            illegal = sorted(set(moves) - set(member.legal))
            if illegal:
                problems.append(f"{member.species} cannot know {', '.join(illegal)}")
        used = Counter(move for moves in movesets for move in set(moves))
        for move, copies in self.single_use.items():
            if used[move] > copies:
                problems.append(f"{move} is on {used[move]} members but only {copies} TM/HM exists")
        if self.heart_scales is not None and self.scales_spent(choice) > self.heart_scales:
            problems.append(f"the team needs {self.scales_spent(choice)} Heart Scales but has {self.heart_scales}")
        if self.items:
            held = Counter(item for item in items if item)
            for item, count in held.items():
                if item not in self.items:
                    problems.append(f"{item} is not available at this checkpoint")
                elif self.items[item] is not None and count > self.items[item]:
                    problems.append(f"{item} is held by {count} members but only {self.items[item]} exists")
        return problems

    def move_swaps(self, choice: TeamChoice, member: int) -> list[tuple[str, TeamChoice]]:
        """Legal single-move swaps for one member: (label "out->in", new choice)."""

        current = choice.movesets[member]
        result = []
        for slot, outgoing in enumerate(current):
            for incoming in self.members[member].legal:
                if incoming in current:
                    continue
                trial = choice.with_moves(member, current[:slot] + (incoming,) + current[slot + 1:])
                if not self.violations(trial):
                    result.append((f"{outgoing}->{incoming}", trial))
        return result

    def item_swaps(self, choice: TeamChoice, member: int) -> list[tuple[str, TeamChoice]]:
        """Legal held-item changes for one member: (label "old->new", new choice)."""

        current = choice.items[member]
        result = []
        for item in sorted(self.items):
            if item == current:
                continue
            trial = choice.with_item(member, item)
            if not self.violations(trial):
                result.append((f"{current or 'none'}->{item}", trial))
        return result

    def name(self, move: str) -> str:
        return self.names.get(move, move)

    def setup_for(self, base: FightSetup, choice: TeamChoice) -> FightSetup:
        team = [dict(member) for member in base.player_team]
        for index, moves in enumerate(choice.movesets):
            team[index]["moves"] = [self.name(move) for move in moves]
            if choice.items[index]:
                team[index]["item"] = choice.items[index]
            else:
                team[index].pop("item", None)
        return replace(base, player_team=tuple(team))


@dataclass(frozen=True)
class MovesetConfig:
    rounds: int = 2
    screen_battles: int = 64
    confirm_battles: int = 288
    finalists: int = 3
    plan_rounds: int = 1
    search_items: bool = True
    # False keeps the starting movesets (the no-moves ablation arm).
    search_moves: bool = True


@dataclass
class MovesetStep:
    kind: str
    member: str
    accepted: str | None
    current_objective: float
    best_objective: float
    candidates: int


@dataclass
class MovesetReport:
    plan: FightPlan
    choice: TeamChoice
    setup: FightSetup
    steps: list[MovesetStep] = field(default_factory=list)

    @property
    def movesets(self) -> tuple[tuple[str, ...], ...]:
        return self.choice.movesets


class MovesetSearch:
    """Alternate move and item passes (one member at a time) with plan passes."""

    def __init__(
        self,
        pool: ExecutorPool,
        space: MovesetSpace,
        plan_config: SearchConfig = SearchConfig(objective="nuzlocke"),
        config: MovesetConfig = MovesetConfig(),
        log: Callable[[str], None] | None = None,
        on_evaluation: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.pool = pool
        self.space = space
        self.plan_config = plan_config
        self.config = config
        self.log = log or (lambda message: print(message, flush=True))
        self.on_evaluation = on_evaluation
        self.base_setup = pool.setup
        self.scorer = PlanSearch(pool, plan_config, log=lambda _: None)
        self._next_seed = MOVESET_SEED_BASE + 10_000_000 * plan_config.seed

    def _seeds(self, count: int) -> list[int]:
        start = self._next_seed
        self._next_seed += count
        return list(range(start, start + count))

    def _record(self, entry: dict[str, Any]) -> None:
        if self.on_evaluation:
            self.on_evaluation(entry)

    def _evaluate(self, plan: FightPlan, choices: Sequence[TeamChoice], seeds: Sequence[int]):
        spec = policy_spec(plan)
        jobs = [EvaluationJob(spec, seeds, self.space.setup_for(self.base_setup, choice)) for choice in choices]
        evaluate_many = getattr(self.pool, "evaluate_many", None)
        if evaluate_many is None:
            return [self.pool.evaluate(job.policy, job.seeds, setup=job.setup) for job in jobs]
        return evaluate_many(jobs)

    def choose_change(
        self, kind: str, member: int, choice: TeamChoice, plan: FightPlan,
        candidates: Sequence[tuple[str, TeamChoice]],
    ) -> TeamChoice:
        """Screen one member's candidate changes; keep the best that passes the test."""

        species = self.space.members[member].species
        if not candidates:
            return choice
        cfg = self.config
        screen = self._seeds(cfg.screen_battles)
        baseline, *results = self._evaluate(plan, [choice, *(trial for _, trial in candidates)], screen)
        screened = []
        for (label, trial), trial_results in zip(candidates, results):
            objective = self.scorer.objective_of(trial_results)
            screened.append((objective, label, trial, trial_results))
            self._record({"stage": f"{kind}-screen", "member": species, "change": label, "objective": objective})
        screened.sort(key=lambda item: -item[0])
        finalists = screened[: cfg.finalists]
        confirm = self._seeds(cfg.confirm_battles)
        current_confirm, *finalist_confirms = self._evaluate(
            plan, [choice, *(trial for _, _, trial, _ in finalists)], confirm
        )
        current_pooled = baseline + current_confirm
        current_objective = self.scorer.objective_of(current_pooled)
        best, best_label, best_objective = choice, None, current_objective
        for (_, label, trial, screen_results), confirm_results in zip(finalists, finalist_confirms):
            pooled = screen_results + confirm_results
            accepted, gain, error = self.scorer.accepts(pooled, current_pooled)
            objective = self.scorer.objective_of(pooled)
            self._record({
                "stage": f"{kind}-confirm", "member": species, "change": label, "objective": objective,
                "paired_gain": gain, "paired_se": error, "accepted": accepted,
            })
            if accepted and objective > best_objective:
                best, best_label, best_objective = trial, label, objective
        self.steps.append(MovesetStep(
            kind=kind, member=species, accepted=best_label, current_objective=current_objective,
            best_objective=best_objective, candidates=len(candidates),
        ))
        self.log(
            f"  {kind}[{species}]: {len(candidates)} options, current {current_objective:.3f} -> "
            + (f"accepted {best_label} ({best_objective:.3f})" if best_label else "kept")
        )
        return best

    def run(
        self, initial: FightPlan | None = None, start: TeamChoice | None = None,
        stop: Callable[[FightPlan, TeamChoice, FightSetup], bool] | None = None,
        first_round: int = 1,
    ) -> MovesetReport:
        """`stop`, called after each round with the round's plan, choice and
        team, ends the search early when it returns True (e.g. once the team
        already wins without deaths, `team_composition/run_all_fights.py`).

        `first_round` > 1 continues an earlier search from its plan and choice
        (`team_composition/run_search_depth_ab.py`): rounds are numbered from
        it, so the plan passes take that round's seeds, and the move and item
        screens draw from a block (1,000,000 seeds per round from the base)
        that rounds before it never reach."""

        self.steps: list[MovesetStep] = []
        plan = initial or FightPlan(lead=self.base_setup.player_species[0])
        choice = start or self.space.start()
        problems = self.space.violations(choice)
        if problems:
            raise ValueError("the starting team is not legal: " + "; ".join(problems))
        if first_round > 1:
            self._next_seed = MOVESET_SEED_BASE + 10_000_000 * self.plan_config.seed + 1_000_000 * (first_round - 1)
        last_round = first_round + self.config.rounds - 1
        for round_index in range(first_round, last_round + 1):
            if self.config.search_moves:
                self.log(f"round {round_index}: moves")
                for member in range(len(self.space.members)):
                    choice = self.choose_change("moves", member, choice, plan, self.space.move_swaps(choice, member))
            if self.config.search_items and self.space.items:
                self.log(f"round {round_index}: items")
                for member in range(len(self.space.members)):
                    choice = self.choose_change("item", member, choice, plan, self.space.item_swaps(choice, member))
            self.pool.set_setup(self.space.setup_for(self.base_setup, choice))
            self.log(f"round {round_index}: plan")
            plan_config = replace(
                self.plan_config, rounds=self.config.plan_rounds, seed=self.plan_config.seed + 100 * round_index
            )
            result = PlanSearch(self.pool, plan_config, log=self.log, on_evaluation=self.on_evaluation).run(plan)
            plan = result.plan
            self.steps.extend(
                MovesetStep(
                    kind="plan", member=step.variable, accepted=step.accepted,
                    current_objective=step.current_objective, best_objective=step.best_objective,
                    candidates=step.candidates,
                )
                for step in result.steps
            )
            if stop is not None and round_index < last_round and stop(
                plan, choice, self.space.setup_for(self.base_setup, choice)
            ):
                self.log(f"round {round_index}: stopping early")
                break
        return MovesetReport(
            plan=plan, choice=choice, setup=self.space.setup_for(self.base_setup, choice), steps=self.steps,
        )


def describe_team(setup: FightSetup, start: TeamChoice, space: MovesetSpace) -> str:
    """The team as a player would write it, marking moves and items that changed."""

    lines = []
    for index, member in enumerate(setup.player_team):
        original = set(start.movesets[index])
        final_ids = {to_id(move) for move in member.get("moves", ())}
        moves = [
            f"{move}*" if to_id(move) not in original else str(move)
            for move in member.get("moves", ())
        ]
        dropped = [space.name(move) for move in start.movesets[index] if move not in final_ids]
        item = member.get("item")
        item_text = f" @ {item}{'*' if item != start.items[index] else ''}" if item else ""
        line = f"{member['species']}{item_text} ({member.get('ability', '?')}): {' / '.join(moves)}"
        notes = []
        pool = space.members[index] if index < len(space.members) else None
        if pool is not None:
            relearned = [space.name(move) for move in pool.relearn if move in final_ids]
            if pool.scales:
                notes.append(f"Heart Scale x{pool.scales} to evolve")
            if relearned:
                notes.append(f"Heart Scale: {', '.join(relearned)}")
        if dropped:
            notes.append(f"dropped {', '.join(dropped)}")
        if item != start.items[index] and start.items[index]:
            notes.append(f"was {start.items[index]}")
        if notes:
            line += f"   ({'; '.join(notes)})"
        lines.append(line)
    lines.append("* = changed by the search")
    return "\n".join(lines)
