"""Fight planner: search over readable fight plans for one exact team.

A fight plan (`FightPlan`) is what a Nuzlocke player writes before a boss:
who leads, who answers each opposing Pokemon, what to open with and what to
click in the matchups that matter, and where to switch out to save a member.
Plans are scored by simulating whole battles against the Run & Bun trainer AI
in `plan_executor.js`, which runs battles entirely inside Node; this module
manages a pool of those processes and runs a coordinate-ascent search over the
plan's fields with common random numbers.

The planner treats the trainer AI as a known stochastic environment, not as an
adversary: a plan's value is its simulated outcome distribution (win rate,
deaths, opponents removed), not a worst-case proof. It complements, and does
not replace, the proof and existential modes in `battle_solver.py`.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
import json
import math
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import threading
from typing import Any, Callable, Iterable, Mapping, Sequence

EXECUTOR = Path(__file__).resolve().with_name("plan_executor.js")
REPOSITORY = EXECUTOR.parents[1]
# Opponent moves that a status move or Protect makes fail (plan_executor.js default).
BAIT_TRIGGERS = ("suckerpunch", "fakeout")
# Nuzlocke objective: each of our deaths multiplies a battle's value by this.
DEATH_FACTOR = 0.75


def to_id(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).casefold())


# ---------------------------------------------------------------------------
# Plans


@dataclass(frozen=True)
class FightPlan:
    """A readable plan; see `planPolicy` in plan_executor.js for semantics.

    `answers` maps an opponent species to own species in preference order
    ("species@NN": only while that member has at least NN% HP); `openings`,
    `moves`, `escapes`, `baits` and `conditions` are keyed ``"own|opponent"``
    (species ids). A `conditions` entry is a tuple of rules
    ``{"if": {...}, "do": action}``. Anything not mentioned falls back
    to the executor's defaults.
    """

    lead: str | None = None
    answers: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    openings: Mapping[str, str] = field(default_factory=dict)
    moves: Mapping[str, str] = field(default_factory=dict)
    escapes: Mapping[str, str] = field(default_factory=dict)
    baits: Mapping[str, str] = field(default_factory=dict)
    rules: Mapping[str, Any] = field(default_factory=dict)
    conditions: Mapping[str, tuple[Mapping[str, Any], ...]] = field(default_factory=dict)

    def to_json(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        if self.lead:
            result["lead"] = self.lead
        for name in ("openings", "moves", "escapes", "baits", "rules"):
            table = getattr(self, name)
            if table:
                result[name] = dict(sorted(table.items()))
        if self.answers:
            result["answers"] = {key: list(value) for key, value in sorted(self.answers.items())}
        if self.conditions:
            result["conditions"] = {
                key: [{"if": dict(rule["if"]), "do": rule["do"]} for rule in rules]
                for key, rules in sorted(self.conditions.items())
            }
        return result

    @classmethod
    def from_json(cls, payload: Mapping[str, Any]) -> FightPlan:
        return cls(
            lead=payload.get("lead"),
            answers={
                key: tuple(value) if isinstance(value, (list, tuple)) else (value,)
                for key, value in (payload.get("answers") or {}).items()
            },
            openings=dict(payload.get("openings") or {}),
            moves=dict(payload.get("moves") or {}),
            escapes=dict(payload.get("escapes") or {}),
            baits=dict(payload.get("baits") or {}),
            rules=dict(payload.get("rules") or {}),
            conditions={
                key: tuple({"if": dict(rule.get("if") or {}), "do": str(rule.get("do", ""))} for rule in rules)
                for key, rules in (payload.get("conditions") or {}).items()
            },
        )

    def with_entry(self, table: str, key: str, value: Any) -> FightPlan:
        """Copy with one table entry set, or removed when `value` is None."""

        current = dict(getattr(self, table))
        if value is None:
            current.pop(key, None)
        else:
            current[key] = value
        return replace(self, **{table: current})

    def describe(self) -> str:
        return json.dumps(self.to_json(), sort_keys=True)

    def prune(self, setup: FightSetup) -> FightPlan:
        """Drop move orders naming a move the member does not know in `setup`,
        and condition rules whose action names an unknown move or member.

        The executor already skips such orders (a move-search may have
        replaced the move), so pruning never changes play; it keeps the plan
        card truthful.
        """

        def known(table: Mapping[str, str]) -> dict[str, str]:
            kept = {}
            for pair, move in table.items():
                own = pair.split("|")[0]
                if to_id(move) in setup.moves_of(own):
                    kept[pair] = move
            return kept

        members = {to_id(species) for species in setup.player_species}

        def possible(pair: str, rule: Mapping[str, Any]) -> bool:
            action = str(rule.get("do", ""))
            if action.startswith("move:"):
                return to_id(action[5:]) in setup.moves_of(pair.split("|")[0])
            if action.startswith("switch:"):
                return to_id(action[7:]) in members
            return action == "escape"

        conditions = {}
        for pair, rules in self.conditions.items():
            kept = tuple(rule for rule in rules if possible(pair, rule))
            if kept:
                conditions[pair] = kept
        return replace(
            self, openings=known(self.openings), moves=known(self.moves), baits=known(self.baits),
            conditions=conditions,
        )


@dataclass(frozen=True)
class OnlineConfig:
    """Settings of the online turn engine (`searchDecision` in plan_executor.js).

    At every decision with two or more legal options, each option is played
    out on shared rollout seeds (that option now, the plan afterwards) and
    raced against the plan's choice; the plan is overridden only when the best
    option's paired gain clears `z_select` standard errors after racing and is
    then confirmed on `confirm` fresh seeds by `z_confirm` standard errors.
    """

    objective: str = "nuzlocke"
    soft_base: float = 2.0
    death_factor: float = DEATH_FACTOR
    # Rollouts per option added in each racing round (cumulative 16 ... 256).
    batches: tuple[int, ...] = (16, 16, 32, 64, 128)
    z_drop: float = 2.0
    z_select: float = 2.0
    confirm: int = 128
    z_confirm: float = 2.0
    min_gain: float = 0.0
    max_rollouts: int = 1500
    horizon: int = 0
    replacements: bool = True
    # Redraw the running hidden lengths (sleep, confusion, partial trapping,
    # locked moves) in every rollout, so the search does not know when they end.
    # False keeps them, as in the production run final-v1.
    redraw_hidden: bool = True
    # Traces only: exact one-turn risk at every searched decision, e.g.
    # {"aiSamples": 64, "maxExecutions": 20000}.
    exact_risk: Mapping[str, Any] | None = None

    def to_json(self) -> dict[str, Any]:
        result = {
            "objective": self.objective,
            "base": self.soft_base,
            "deathFactor": self.death_factor,
            "batches": list(self.batches),
            "zDrop": self.z_drop,
            "zSelect": self.z_select,
            "confirm": self.confirm,
            "zConfirm": self.z_confirm,
            "minGain": self.min_gain,
            "maxRollouts": self.max_rollouts,
            "horizon": self.horizon,
            "replacements": self.replacements,
            "redrawHidden": self.redraw_hidden,
        }
        if self.exact_risk:
            result["exactRisk"] = dict(self.exact_risk)
        return result


def policy_spec(
    plan: FightPlan | None = None,
    kind: str = "plan",
    replan: Mapping[str, Any] | None = None,
    online: OnlineConfig | Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Executor policy: a plan, a plan with replanning rollouts or the online engine, or a baseline.

    `replan` options (kind "replan"): rollouts per option (6), margin over the
    plan's own choice (0.0), objective "soft-win"/"win", horizon in turns (0 =
    play to the end). `online` (kind "online"): an `OnlineConfig` or its JSON.
    """

    if kind == "plan":
        return {"kind": "plan", "plan": (plan or FightPlan()).to_json()}
    if kind == "replan":
        return {"kind": "replan", "plan": (plan or FightPlan()).to_json(), "replan": dict(replan or {})}
    if kind == "online":
        settings = online.to_json() if isinstance(online, OnlineConfig) else dict(online or {})
        return {"kind": "online", "plan": (plan or FightPlan()).to_json(), "online": settings}
    return {"kind": kind}


# ---------------------------------------------------------------------------
# Executor processes


class ExecutorError(RuntimeError):
    pass


class ExecutorWorker:
    """One `plan_executor.js` process speaking newline-delimited JSON."""

    def __init__(self) -> None:
        node = os.environ.get("SHOWDOWN_NODE") or shutil.which("node")
        if not node:
            raise ExecutorError("Node.js is not installed or is not on PATH")
        self.process = subprocess.Popen(
            [node, str(EXECUTOR)],
            cwd=REPOSITORY,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self._next_id = 0

    def request(self, command: str, **payload: Any) -> dict[str, Any]:
        if self.process.stdin is None or self.process.stdout is None:
            raise ExecutorError("executor pipes are closed")
        self._next_id += 1
        message = {"id": self._next_id, "cmd": command, **payload}
        self.process.stdin.write(json.dumps(message, separators=(",", ":")) + "\n")
        self.process.stdin.flush()
        line = self.process.stdout.readline()
        if not line:
            stderr = self.process.stderr.read() if self.process.stderr else ""
            raise ExecutorError(f"plan executor exited: {stderr.strip()}")
        response = json.loads(line)
        if not response.get("ok"):
            raise ExecutorError(str(response.get("error")))
        return response

    def close(self) -> None:
        if self.process.poll() is None:
            try:
                if self.process.stdin:
                    self.process.stdin.close()
                self.process.wait(timeout=5)
            except (OSError, subprocess.TimeoutExpired):
                self.process.kill()
                self.process.wait(timeout=5)
        for stream in (self.process.stdout, self.process.stderr):
            if stream:
                stream.close()


@dataclass(frozen=True)
class FightSetup:
    """One exact matchup: our six sets against the trainer's, in a format.

    `next_battles` makes the fight a gauntlet: (trainer, team) battles that
    follow without healing, our HP, status, PP and eaten berries carried over
    (`rollout/gauntlet.py`; the Slateport Museum grunts, fights 19-20). A
    gauntlet is won only if every battle is; its opponents count together.
    """

    player_team: tuple[Mapping[str, Any], ...]
    opponent_team: tuple[Mapping[str, Any], ...]
    trainer: str = "Trainer"
    format_id: str = "gen8runbun"
    max_turns: int = 100
    next_battles: tuple[tuple[str, tuple[Mapping[str, Any], ...]], ...] = ()

    def to_json(self) -> dict[str, Any]:
        result = {
            "format_id": self.format_id,
            "trainer": self.trainer,
            "player_team": [dict(member) for member in self.player_team],
            "opponent_team": [dict(member) for member in self.opponent_team],
            "max_turns": self.max_turns,
        }
        if self.next_battles:
            result["next_battles"] = [
                {"trainer": trainer, "opponent_team": [dict(member) for member in team]}
                for trainer, team in self.next_battles
            ]
        return result

    @classmethod
    def from_json(cls, payload: Mapping[str, Any]) -> FightSetup:
        """The inverse of `to_json` (e.g. a run's saved `final_setup`)."""

        return cls(
            player_team=tuple(payload["player_team"]),
            opponent_team=tuple(payload["opponent_team"]),
            trainer=str(payload.get("trainer", "Trainer")),
            format_id=str(payload.get("format_id", "gen8runbun")),
            max_turns=int(payload.get("max_turns", 100)),
            next_battles=tuple(
                (str(entry.get("trainer", "Trainer")), tuple(entry["opponent_team"]))
                for entry in payload.get("next_battles", ())
            ),
        )

    @property
    def player_species(self) -> tuple[str, ...]:
        return tuple(str(member["species"]) for member in self.player_team)

    @property
    def all_opponents(self) -> tuple[Mapping[str, Any], ...]:
        """Every opposing Pokemon of the fight, gauntlet battles included."""

        return tuple(self.opponent_team) + tuple(member for _, team in self.next_battles for member in team)

    @property
    def opponent_count(self) -> int:
        return len(self.all_opponents)

    @property
    def opponent_species(self) -> tuple[str, ...]:
        return tuple(str(member["species"]) for member in self.all_opponents)

    def moves_of(self, species: str) -> tuple[str, ...]:
        return _moves_in(self.player_team, species)

    def opponent_moves_of(self, species: str) -> tuple[str, ...]:
        return _moves_in(self.all_opponents, species)

    def with_moves(self, member: int, moves: Sequence[str]) -> FightSetup:
        """Copy with party member `member` (0-based) knowing `moves` (display names)."""

        team = [dict(entry) for entry in self.player_team]
        team[member]["moves"] = list(moves)
        return replace(self, player_team=tuple(team))


def _moves_in(team: Sequence[Mapping[str, Any]], species: str) -> tuple[str, ...]:
    for member in team:
        if to_id(member["species"]) == to_id(species):
            return tuple(to_id(move) for move in member.get("moves", ()))
    return ()


@dataclass(frozen=True)
class EvaluationJob:
    """One policy on one seed list, optionally with its own team."""

    policy: Mapping[str, Any]
    seeds: Sequence[int]
    setup: FightSetup | None = None


class ExecutorPool:
    """Several executor processes sharing one queue of small seed chunks.

    Every evaluation is cut into chunks of `chunk_size` seeds that idle workers
    pull from a shared queue, and `evaluate_many` puts several evaluations
    (e.g. all candidates of one search step) into the same queue. A battle's
    result depends only on its policy, team and seed, so the scheduling
    changes nothing but how long the workers wait for each other.

    `recorder`, if set, is called once per finished evaluation with the job,
    the team it played and its records: one place that sees every evaluation
    of every search (`team_composition/evaluation_log.py`).
    """

    def __init__(self, setup: FightSetup, workers: int = 4, chunk_size: int = 4) -> None:
        if workers < 1:
            raise ValueError("workers must be positive")
        if chunk_size < 1:
            raise ValueError("chunk_size must be positive")
        self.setup = setup
        self.recorder: Callable[[EvaluationJob, FightSetup, list[dict[str, Any]]], None] | None = None
        self.chunk_size = chunk_size
        self.workers = [ExecutorWorker() for _ in range(workers)]
        self._threads = ThreadPoolExecutor(max_workers=workers)
        try:
            payload = setup.to_json()
            list(self._threads.map(lambda worker: worker.request("setup", setup=payload), self.workers))
        except Exception:
            self.close()
            raise
        self.battles_played = 0

    def evaluate(
        self, policy: Mapping[str, Any], seeds: Sequence[int], setup: FightSetup | None = None
    ) -> list[dict[str, Any]]:
        """Play `seeds` under `policy`; `setup` overrides the pool's team for this call only."""

        return self.evaluate_many([EvaluationJob(policy, seeds, setup)])[0]

    def evaluate_many(self, jobs: Sequence[EvaluationJob]) -> list[list[dict[str, Any]]]:
        """Run several evaluations through one queue; results come back per job, in seed order."""

        tasks: queue.SimpleQueue = queue.SimpleQueue()
        payloads = []
        for index, job in enumerate(jobs):
            extra = {"setup": job.setup.to_json()} if job.setup is not None else {}
            payloads.append((dict(job.policy), extra))
            seeds = list(job.seeds)
            for start in range(0, len(seeds), self.chunk_size):
                tasks.put((index, seeds[start:start + self.chunk_size]))
        collected: list[dict[int, dict[str, Any]]] = [{} for _ in jobs]

        def drain(worker: ExecutorWorker) -> None:
            while True:
                try:
                    index, chunk = tasks.get_nowait()
                except queue.Empty:
                    return
                policy, extra = payloads[index]
                for record in worker.request("evaluate", policy=policy, seeds=chunk, **extra)["results"]:
                    collected[index][record["seed"]] = record

        list(self._threads.map(drain, self.workers))
        results = [[found[seed] for seed in job.seeds] for found, job in zip(collected, jobs)]
        self.battles_played += sum(len(job.seeds) for job in jobs)
        if self.recorder is not None:
            for job, records in zip(jobs, results):
                self.recorder(job, job.setup or self.setup, records)
        return results

    def evaluate_streaming(
        self,
        policy: Mapping[str, Any],
        seeds: Sequence[int],
        on_record: Callable[[dict[str, Any]], None],
        setup: FightSetup | None = None,
    ) -> list[dict[str, Any]]:
        """Play `seeds` one battle per request, calling `on_record` as each battle ends.

        For battles that take minutes (the online engine): no worker waits for
        the slowest battle of a chunk, and each result can be saved the moment
        it exists. `on_record` runs on worker threads, one call at a time.
        Results come back in seed order.
        """

        tasks: queue.SimpleQueue = queue.SimpleQueue()
        for seed in seeds:
            tasks.put(seed)
        extra = {"setup": setup.to_json()} if setup is not None else {}
        lock = threading.Lock()
        collected: dict[int, dict[str, Any]] = {}

        def drain(worker: ExecutorWorker) -> None:
            while True:
                try:
                    seed = tasks.get_nowait()
                except queue.Empty:
                    return
                record = worker.request("evaluate", policy=dict(policy), seeds=[seed], **extra)["results"][0]
                with lock:
                    collected[seed] = record
                    on_record(record)

        list(self._threads.map(drain, self.workers))
        self.battles_played += len(seeds)
        results = [collected[seed] for seed in seeds]
        if self.recorder is not None:
            self.recorder(EvaluationJob(policy, seeds, setup), setup or self.setup, results)
        return results

    def request_many(self, command: str, payloads: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
        """Send one executor command per payload, spread over the workers; responses in order."""

        tasks: queue.SimpleQueue = queue.SimpleQueue()
        for index, payload in enumerate(payloads):
            tasks.put(index)
        responses: list[dict[str, Any] | None] = [None] * len(payloads)

        def drain(worker: ExecutorWorker) -> None:
            while True:
                try:
                    index = tasks.get_nowait()
                except queue.Empty:
                    return
                responses[index] = worker.request(command, **payloads[index])

        list(self._threads.map(drain, self.workers))
        return responses  # type: ignore[return-value]

    def load_model(self, model: Mapping[str, Any]) -> None:
        """Register a gap model in every worker; plans name it in `rules.model`."""

        payload = dict(model)
        list(self._threads.map(lambda worker: worker.request("model", model=payload), self.workers))

    def collect_gaps(
        self, policy: Mapping[str, Any], seeds: Sequence[int], sample: float, chunk: int = 2
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Battles under `policy` and the open decisions met in them (`collectGaps`), in seed order."""

        seeds = list(seeds)
        payloads = [
            {"policy": dict(policy), "seeds": seeds[start:start + chunk], "sample": sample}
            for start in range(0, len(seeds), chunk)
        ]
        responses = self.request_many("gaps", payloads)
        self.battles_played += len(seeds)
        records = [record for response in responses for record in response["results"]]
        situations = [situation for response in responses for situation in response["situations"]]
        return records, situations

    def label_situations(
        self,
        plan: FightPlan,
        situations: Sequence[Mapping[str, Any]],
        rollouts: int,
        seeds: Sequence[int],
        objective: Mapping[str, Any] | None = None,
        on_label: Callable[[int, list[dict[str, Any]]], None] | None = None,
    ) -> list[list[dict[str, Any]]]:
        """Rollout values of every option of each situation (`labelSituation`), one worker request each.

        Situation `i` draws its rollout seeds from stream `seeds[i]`. `on_label(i,
        options)` is called as each one finishes (on worker threads, one at a time).
        """

        tasks: queue.SimpleQueue = queue.SimpleQueue()
        for index in range(len(situations)):
            tasks.put(index)
        results: list[list[dict[str, Any]] | None] = [None] * len(situations)
        lock = threading.Lock()
        plan_json = plan.to_json()

        def drain(worker: ExecutorWorker) -> None:
            while True:
                try:
                    index = tasks.get_nowait()
                except queue.Empty:
                    return
                situation = situations[index]
                payload = {"state": situation["state"], "memory": situation["memory"], "choices": situation["choices"]}
                response = worker.request(
                    "label", plan=plan_json, situation=payload, rollouts=rollouts, seed=seeds[index],
                    **({"objective": dict(objective)} if objective else {}),
                )
                with lock:
                    results[index] = response["options"]
                    if on_label:
                        on_label(index, response["options"])

        list(self._threads.map(drain, self.workers))
        return results  # type: ignore[return-value]

    def trace(self, policy: Mapping[str, Any], seed: int, setup: FightSetup | None = None) -> dict[str, Any]:
        extra = {"setup": setup.to_json()} if setup is not None else {}
        return self.workers[0].request("trace", policy=dict(policy), seed=seed, **extra)["result"]

    def traces(self, policy: Mapping[str, Any], seeds: Sequence[int]) -> list[dict[str, Any]]:
        """`trace` for several seeds, spread over the workers; results in seed order."""

        responses = self.request_many("trace", [{"policy": dict(policy), "seed": seed} for seed in seeds])
        return [response["result"] for response in responses]

    def state_at(
        self, policy: Mapping[str, Any], seed: int, turn: int, forced: bool = False
    ) -> dict[str, Any]:
        """State and policy memory at our first decision on or after `turn` (state None if the battle ended)."""

        response = self.workers[0].request("stateAt", policy=dict(policy), seed=seed, turn=turn, forced=forced)
        return {"state": response.get("state"), "memory": response.get("memory"), "turn": response.get("turn")}

    def advise(
        self,
        state: Mapping[str, Any] | str,
        plan: FightPlan,
        memory: Mapping[str, Any] | None = None,
        online: OnlineConfig = OnlineConfig(),
        exact_risk: Mapping[str, Any] | bool | None = None,
        seed: int = 1,
    ) -> dict[str, Any]:
        """The online engine's recommendation for one decision state (one worker)."""

        payload: dict[str, Any] = {
            "state": state, "plan": plan.to_json(), "online": online.to_json(), "seed": seed,
        }
        if memory is not None:
            payload["memory"] = dict(memory)
        if exact_risk:
            payload["exactRisk"] = exact_risk if isinstance(exact_risk, Mapping) else True
        response = self.workers[0].request("advise", **payload)
        advice = response["advice"]
        advice["elapsed_ms"] = response.get("elapsedMs")
        return advice

    def set_setup(self, setup: FightSetup) -> None:
        """Make `setup` the team every later call plays (e.g. after a moveset change)."""

        payload = setup.to_json()
        list(self._threads.map(lambda worker: worker.request("setup", setup=payload), self.workers))
        self.setup = setup

    def close(self) -> None:
        self._threads.shutdown(wait=True)
        for worker in self.workers:
            worker.close()

    def __enter__(self) -> ExecutorPool:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()


# ---------------------------------------------------------------------------
# Scoring


def wilson_interval(successes: int, trials: int, z: float = 1.96) -> tuple[float, float]:
    if trials <= 0:
        return 0.0, 0.0
    phat = successes / trials
    denominator = 1.0 + z * z / trials
    centre = (phat + z * z / (2 * trials)) / denominator
    half = z * math.sqrt(phat * (1 - phat) / trials + z * z / (4 * trials * trials)) / denominator
    return max(0.0, centre - half), min(1.0, centre + half)


@dataclass(frozen=True)
class PlanScore:
    battles: int
    wins: int
    deathless_wins: int
    mean_removed: float
    mean_player_fainted: float
    errors: int
    death_histogram: Mapping[int, int]
    removed_histogram: Mapping[int, int]
    opponent_count: int
    # (opponents removed, own Pokemon fainted) -> battles, and deaths among wins.
    outcome_histogram: Mapping[tuple[int, int], int] = field(default_factory=dict)
    win_death_histogram: Mapping[int, int] = field(default_factory=dict)

    @property
    def win_rate(self) -> float:
        return self.wins / self.battles if self.battles else 0.0

    @property
    def deathless_win_rate(self) -> float:
        return self.deathless_wins / self.battles if self.battles else 0.0

    @property
    def removed_fraction(self) -> float:
        return self.mean_removed / self.opponent_count if self.opponent_count else 0.0

    def soft_win(self, base: float = 2.0) -> float:
        """E[base ** (removed - opponents)]: a win scores 1, one KO short 1/base, ...

        A win-focused score that still has signal while wins are rare: each
        additional knockout multiplies a battle's value by `base`, so deep runs
        dominate and general chip damage counts for little.
        """

        if not self.battles:
            return 0.0
        total = sum(
            count * base ** (removed - self.opponent_count)
            for removed, count in self.removed_histogram.items()
        )
        return total / self.battles

    def win_within(self, deaths: int) -> float:
        """P(win with at most `deaths` of our Pokemon fainted)."""

        if not self.battles:
            return 0.0
        return sum(count for k, count in self.win_death_histogram.items() if k <= deaths) / self.battles

    def nuzlocke_value(self, base: float = 2.0, death_factor: float = DEATH_FACTOR) -> float:
        """E[base ** (removed - opponents) * death_factor ** deaths].

        The soft-win score with every one of our deaths multiplying a battle's
        value by `death_factor`: a deathless win is worth 1, a win with three
        deaths 0.42 at the default 0.75. A loss has six deaths, so it is worth
        little, and keeping the battle won outweighs saving one Pokemon unless
        the win rate cost is large (a lost Nuzlocke battle ends the run).
        """

        if not self.battles:
            return 0.0
        total = sum(
            count * base ** (removed - self.opponent_count) * death_factor ** deaths
            for (removed, deaths), count in self.outcome_histogram.items()
        )
        return total / self.battles

    def objective(
        self, removed_weight: float = 0.2, mode: str = "soft-win", base: float = 2.0,
        death_factor: float = DEATH_FACTOR,
    ) -> float:
        if mode == "soft-win":
            return self.soft_win(base)
        if mode == "nuzlocke":
            return self.nuzlocke_value(base, death_factor)
        if mode == "win-plus-removed":
            return self.win_rate + removed_weight * self.removed_fraction
        raise ValueError(f"unknown objective {mode}")

    def to_dict(self) -> dict[str, Any]:
        low, high = wilson_interval(self.wins, self.battles)
        return {
            "battles": self.battles,
            "wins": self.wins,
            "win_rate": self.win_rate,
            "win_rate_95ci": [low, high],
            "deathless_wins": self.deathless_wins,
            "mean_removed": self.mean_removed,
            "soft_win": self.soft_win(),
            "removed_fraction": self.removed_fraction,
            "mean_player_fainted": self.mean_player_fainted,
            "errors": self.errors,
            "death_histogram": {str(key): value for key, value in sorted(self.death_histogram.items())},
            "removed_histogram": {str(key): value for key, value in sorted(self.removed_histogram.items())},
            "win_death_histogram": {str(key): value for key, value in sorted(self.win_death_histogram.items())},
            # Party size is at most six, so a win has 0-5 deaths.
            "win_within_deaths": {str(k): self.win_within(k) for k in range(6)},
            "nuzlocke_value": self.nuzlocke_value(),
        }


def summarize(results: Sequence[Mapping[str, Any]], opponent_count: int) -> PlanScore:
    deaths: dict[int, int] = {}
    removed: dict[int, int] = {}
    outcomes: dict[tuple[int, int], int] = {}
    win_deaths: dict[int, int] = {}
    wins = deathless = errors = 0
    removed_total = fainted_total = 0
    for record in results:
        fainted = len(record.get("playerFainted", ()))
        knocked = len(record.get("opponentFainted", ()))
        won = bool(record.get("won"))
        wins += won
        deathless += won and fainted == 0
        errors += bool(record.get("error"))
        removed_total += knocked
        fainted_total += fainted
        deaths[fainted] = deaths.get(fainted, 0) + 1
        removed[knocked] = removed.get(knocked, 0) + 1
        outcomes[(knocked, fainted)] = outcomes.get((knocked, fainted), 0) + 1
        if won:
            win_deaths[fainted] = win_deaths.get(fainted, 0) + 1
    battles = len(results)
    return PlanScore(
        battles=battles,
        wins=wins,
        deathless_wins=deathless,
        mean_removed=removed_total / battles if battles else 0.0,
        mean_player_fainted=fainted_total / battles if battles else 0.0,
        errors=errors,
        death_histogram=deaths,
        removed_histogram=removed,
        opponent_count=opponent_count,
        outcome_histogram=outcomes,
        win_death_histogram=win_deaths,
    )


def pair_frequencies(results: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """How often each own|opponent matchup asked us for a decision."""

    counts: dict[str, int] = {}
    for record in results:
        for pair, actions in (record.get("pairActions") or {}).items():
            counts[pair] = counts.get(pair, 0) + sum(actions.values())
    return dict(sorted(counts.items(), key=lambda item: -item[1]))


def death_pair_frequencies(results: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """How often each own|opponent matchup ended with our Pokemon fainting."""

    counts: dict[str, int] = {}
    for record in results:
        for pair in record.get("deathPairs") or ():
            counts[pair] = counts.get(pair, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: -item[1]))


def ko_credit(results: Iterable[Mapping[str, Any]], opponent_species: Sequence[str]) -> dict[str, float]:
    """Per opponent species: the share of battles in which it was knocked out."""

    counts = {species: 0 for species in opponent_species}
    battles = 0
    for record in results:
        battles += 1
        fainted = {to_id(name) for name in record.get("opponentFainted", ())}
        for species in opponent_species:
            counts[species] += to_id(species) in fainted
    return {species: count / battles if battles else 0.0 for species, count in counts.items()}


def rule_usage(results: Iterable[Mapping[str, Any]]) -> dict[str, int]:
    """Which plan rule produced each decision, summed over battles.

    Under the online engine, "online" counts the decisions where it overrode
    the plan; the plan rule that was overridden is still counted as well.
    """

    totals: dict[str, int] = {}
    for record in results:
        for rule, count in (record.get("rules") or {}).items():
            totals[rule] = totals.get(rule, 0) + count
    return dict(sorted(totals.items(), key=lambda item: -item[1]))


def online_usage(results: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """The online engine's work over battles: searched decisions, overrides, rollouts."""

    battles = searched = deviations = candidates = rollouts = 0
    events: list[dict[str, Any]] = []
    kinds: dict[str, int] = {}
    for record in results:
        battles += 1
        online = record.get("online") or {}
        searched += online.get("searched", 0)
        deviations += online.get("deviations", 0)
        candidates += online.get("candidates", 0)
        rollouts += online.get("rollouts", 0)
        for event in record.get("deviations") or ():
            events.append({"seed": record.get("seed"), **event})
            kind = f"{event.get('pair')}: {event.get('plan')} -> {event.get('chosen')}"
            kinds[kind] = kinds.get(kind, 0) + 1
    return {
        "battles": battles,
        "searched_decisions": searched,
        "deviations": deviations,
        "candidates": candidates,
        "candidates_not_confirmed": candidates - deviations,
        "rollouts": rollouts,
        "searched_per_battle": searched / battles if battles else 0.0,
        "deviations_per_battle": deviations / battles if battles else 0.0,
        "rollouts_per_decision": rollouts / searched if searched else 0.0,
        "deviation_kinds": dict(sorted(kinds.items(), key=lambda item: -item[1])),
        "events": events,
    }


def _sign_test(gained: int, lost: int) -> float:
    """Two-sided exact sign test on discordant pairs (McNemar's exact test)."""

    trials = gained + lost
    if not trials:
        return 1.0
    tail = sum(math.comb(trials, k) for k in range(min(gained, lost) + 1)) / 2 ** trials
    return min(1.0, 2 * tail)


def paired_comparison(
    baseline: Sequence[Mapping[str, Any]],
    treatment: Sequence[Mapping[str, Any]],
    opponent_count: int,
    soft_base: float = 2.0,
    death_factor: float = DEATH_FACTOR,
    within: int = 2,
) -> dict[str, Any]:
    """Two policies on the same seeds (e.g. plan alone vs plan + online engine), seed by seed.

    Reports the mean per-seed difference of the nuzlocke battle value with its
    standard error, and the discordant seeds for "won" and for "won with at
    most `within` deaths" with an exact sign test on each.
    """

    by_seed = {record["seed"]: record for record in baseline}
    pairs = [(by_seed[record["seed"]], record) for record in treatment if record["seed"] in by_seed]

    def value(record: Mapping[str, Any]) -> float:
        removed = len(record.get("opponentFainted", ()))
        deaths = len(record.get("playerFainted", ()))
        return soft_base ** (removed - opponent_count) * death_factor ** deaths

    def low_death_win(record: Mapping[str, Any]) -> bool:
        return bool(record.get("won")) and len(record.get("playerFainted", ())) <= within

    differences = [value(after) - value(before) for before, after in pairs]
    n = len(differences)
    mean = sum(differences) / n if n else 0.0
    variance = sum((item - mean) ** 2 for item in differences) / (n - 1) if n > 1 else 0.0
    wins_gained = sum(bool(after.get("won")) and not before.get("won") for before, after in pairs)
    wins_lost = sum(bool(before.get("won")) and not after.get("won") for before, after in pairs)
    low_gained = sum(low_death_win(after) and not low_death_win(before) for before, after in pairs)
    low_lost = sum(low_death_win(before) and not low_death_win(after) for before, after in pairs)
    deaths_difference = [
        len(after.get("playerFainted", ())) - len(before.get("playerFainted", ())) for before, after in pairs
    ]
    identical = sum(
        (before.get("won"), sorted(before.get("playerFainted", ())), sorted(before.get("opponentFainted", ())))
        == (after.get("won"), sorted(after.get("playerFainted", ())), sorted(after.get("opponentFainted", ())))
        for before, after in pairs
    )
    return {
        "seeds": n,
        "nuzlocke_value_difference": mean,
        "nuzlocke_value_difference_se": math.sqrt(variance / n) if n > 1 else None,
        "wins_gained": wins_gained,
        "wins_lost": wins_lost,
        "wins_sign_test_p": _sign_test(wins_gained, wins_lost),
        f"wins_within_{within}_gained": low_gained,
        f"wins_within_{within}_lost": low_lost,
        f"wins_within_{within}_sign_test_p": _sign_test(low_gained, low_lost),
        "mean_deaths_difference": sum(deaths_difference) / n if n else 0.0,
        "identical_outcomes": identical,
    }


# ---------------------------------------------------------------------------
# Search


@dataclass(frozen=True)
class SearchConfig:
    screen_battles: int = 96
    confirm_battles: int = 288
    finalists: int = 3
    rounds: int = 2
    top_pairs: int = 10
    removed_weight: float = 0.2
    objective: str = "soft-win"
    soft_base: float = 2.0
    # nuzlocke objective: per-death value factor, and how many of the
    # matchups where our Pokemon die are searched besides the most frequent.
    death_factor: float = DEATH_FACTOR
    death_pairs: int = 6
    # When > 0, the deadly matchups searched are instead the fewest that
    # together hold this share of our deaths (at most `death_mass_pairs`):
    # a fixed number of deadliest matchups misses many deaths in fights where the
    # deaths spread over 30+ matchups (Camper Gavi, Brawly). 0 = `death_pairs`.
    death_mass: float = 0.0
    death_mass_pairs: int = 14
    min_improvement: float = 0.003
    # A change is kept only if its paired gain over the current plan (same
    # seeds, per-battle differences) exceeds this many standard errors.
    accept_z: float = 1.0
    seed: int = 1
    # "base": the plan vocabulary used throughout; "conditions" also
    # searches condition rules per matchup and HP-gated answers.
    vocabulary: str = "base"
    # Stop starting new search steps once this many battles were played in
    # this search (0 = no limit), so vocabularies can share one budget.
    max_battles: int = 0
    # Condition-rule menu: HP fractions for theirHpBelow / ourHpBelow, and the
    # opponent statuses for theirStatus.
    condition_hp_levels: tuple[float, ...] = (0.25, 0.5)
    condition_statuses: tuple[str, ...] = ("slp",)
    # At most this many condition rules per matchup, searched on the first
    # this-many focus matchups of a round (the deadliest come first).
    max_condition_rules: int = 2
    condition_pairs: int = 8
    # HP gates (percent) tried on an opponent's first answer, each with a backup.
    answer_gates: tuple[int, ...] = (50,)
    # False keeps the start plan's lead (diverse starts by lead).
    search_lead: bool = True


@dataclass
class Candidate:
    label: str
    plan: FightPlan


@dataclass
class SearchStep:
    variable: str
    accepted: str | None
    current_objective: float
    best_objective: float
    candidates: int
    battles: int


@dataclass
class SearchReport:
    plan: FightPlan
    steps: list[SearchStep]
    battles_played: int


class PlanSearch:
    """Coordinate ascent over plan fields with screening + confirmation.

    For each plan field, every alternative value is screened against the
    current plan on the same `screen_battles` seeds (common random numbers);
    the best `finalists` are re-run with the current plan on
    `confirm_battles` fresh seeds and the best of those replaces the current
    plan only if it beats it on the pooled seeds by `min_improvement`.
    Seeds come from a counter, so no two stages reuse a seed.
    """

    def __init__(
        self,
        pool: ExecutorPool,
        config: SearchConfig = SearchConfig(),
        log: Callable[[str], None] | None = None,
        on_evaluation: Callable[[dict[str, Any]], None] | None = None,
    ) -> None:
        self.pool = pool
        self.config = config
        self.log = log or (lambda message: print(message, flush=True))
        self.on_evaluation = on_evaluation
        self._next_seed = config.seed * 1_000_003
        self.opponent_count = pool.setup.opponent_count

    def _seeds(self, count: int) -> list[int]:
        start = self._next_seed
        self._next_seed += count
        return list(range(start, start + count))

    def _run(self, plan: FightPlan, seeds: Sequence[int]) -> list[dict[str, Any]]:
        return self.pool.evaluate(policy_spec(plan), seeds)

    def _run_many(self, plans: Sequence[FightPlan], seeds: Sequence[int]) -> list[list[dict[str, Any]]]:
        """Every plan on the same seeds, through one shared queue when the pool has one."""

        evaluate_many = getattr(self.pool, "evaluate_many", None)
        if evaluate_many is None:
            return [self._run(plan, seeds) for plan in plans]
        return evaluate_many([EvaluationJob(policy_spec(plan), seeds) for plan in plans])

    def _score(self, results: Sequence[Mapping[str, Any]]) -> PlanScore:
        return summarize(results, self.opponent_count)

    def _objective(self, score: PlanScore) -> float:
        return score.objective(
            self.config.removed_weight, self.config.objective, self.config.soft_base, self.config.death_factor
        )

    def _battle_value(self, record: Mapping[str, Any]) -> float:
        """One battle's contribution to the objective (its mean is `_objective`)."""

        removed = len(record.get("opponentFainted", ()))
        if self.config.objective == "soft-win":
            return self.config.soft_base ** (removed - self.opponent_count)
        if self.config.objective == "nuzlocke":
            deaths = len(record.get("playerFainted", ()))
            return self.config.soft_base ** (removed - self.opponent_count) * self.config.death_factor ** deaths
        return float(bool(record.get("won"))) + self.config.removed_weight * removed / self.opponent_count

    def objective_of(self, results: Sequence[Mapping[str, Any]]) -> float:
        """This search's objective for a list of battle records."""

        return self._objective(self._score(results))

    def accepts(
        self, candidate: Sequence[Mapping[str, Any]], current: Sequence[Mapping[str, Any]]
    ) -> tuple[bool, float, float]:
        """The acceptance rule `choose` applies, for records on shared seeds.

        Returns (accepted, paired gain, its standard error).
        """

        gain, error = self._paired_gain(candidate, current)
        better = self.objective_of(candidate) > self.objective_of(current) + self.config.min_improvement
        return (
            better and gain > self.config.min_improvement and gain > self.config.accept_z * error,
            gain,
            error,
        )

    def _paired_gain(
        self, candidate: Sequence[Mapping[str, Any]], current: Sequence[Mapping[str, Any]]
    ) -> tuple[float, float]:
        """Mean and standard error of per-seed differences (both lists share seeds)."""

        differences = [self._battle_value(a) - self._battle_value(b) for a, b in zip(candidate, current)]
        n = len(differences)
        if n < 2:
            return (differences[0] if differences else 0.0), float("inf")
        mean = sum(differences) / n
        variance = sum((value - mean) ** 2 for value in differences) / (n - 1)
        return mean, math.sqrt(variance / n)

    def choose(self, variable: str, current: FightPlan, candidates: Sequence[Candidate]) -> FightPlan:
        cfg = self.config
        if not candidates:
            return current
        screen_seeds = self._seeds(cfg.screen_battles)
        baseline, *candidate_results = self._run_many([current, *(c.plan for c in candidates)], screen_seeds)
        screened = []
        for candidate, results in zip(candidates, candidate_results):
            score = self._score(results)
            screened.append((self._objective(score), candidate, results))
            if self.on_evaluation:
                self.on_evaluation({
                    "stage": "screen", "variable": variable, "label": candidate.label,
                    "plan": candidate.plan.to_json(), "score": score.to_dict(),
                })
        screened.sort(key=lambda item: -item[0])
        finalists = screened[: cfg.finalists]
        confirm_seeds = self._seeds(cfg.confirm_battles)
        current_confirm, *finalist_confirms = self._run_many(
            [current, *(candidate.plan for _, candidate, _ in finalists)], confirm_seeds
        )
        current_pooled = baseline + current_confirm
        current_objective = self._objective(self._score(current_pooled))
        best_plan, best_label, best_objective = current, None, current_objective
        for (_, candidate, screen_results), confirm_results in zip(finalists, finalist_confirms):
            pooled = screen_results + confirm_results
            score = self._score(pooled)
            objective = self._objective(score)
            gain, error = self._paired_gain(pooled, current_pooled)
            if self.on_evaluation:
                self.on_evaluation({
                    "stage": "confirm", "variable": variable, "label": candidate.label,
                    "plan": candidate.plan.to_json(), "score": score.to_dict(),
                    "paired_gain": gain, "paired_se": error,
                })
            if (
                objective > best_objective + cfg.min_improvement
                and gain > cfg.min_improvement
                and gain > cfg.accept_z * error
            ):
                best_plan, best_label, best_objective = candidate.plan, candidate.label, objective
        self.steps.append(SearchStep(
            variable=variable,
            accepted=best_label,
            current_objective=current_objective,
            best_objective=best_objective,
            candidates=len(candidates),
            battles=(len(candidates) + 1) * cfg.screen_battles + (len(finalists) + 1) * cfg.confirm_battles,
        ))
        self.log(
            f"  {variable}: {len(candidates)} options, current {current_objective:.3f} -> "
            + (f"accepted {best_label} ({best_objective:.3f})" if best_label else "kept")
        )
        return best_plan

    # Candidate generators -------------------------------------------------

    def lead_candidates(self, plan: FightPlan) -> list[Candidate]:
        return [
            Candidate(f"lead={species}", replace(plan, lead=species))
            for species in self.pool.setup.player_species
            if to_id(species) != to_id(plan.lead or self.pool.setup.player_species[0])
        ]

    def rule_candidates(self, plan: FightPlan) -> list[Candidate]:
        rules = dict(plan.rules)
        options = []
        defaults = {"koFirst": True, "assign": True, "escape": False, "fallback": "ai"}
        for name, value in (("koFirst", False), ("koFirst", True), ("assign", False), ("assign", True),
                            ("escape", True), ("escape", False), ("fallback", "damage"), ("fallback", "ai")):
            if rules.get(name, defaults[name]) != value:
                options.append(Candidate(f"{name}={value}", replace(plan, rules={**rules, name: value})))
        for margin in (0.85, 1.25):
            if rules.get("escapeMargin", 1.0) != margin:
                options.append(Candidate(
                    f"escapeMargin={margin}", replace(plan, rules={**rules, "escapeMargin": margin})
                ))
        return options

    def answer_candidates(self, plan: FightPlan, opponent: str) -> list[Candidate]:
        """A different first answer, no answer, or (once one exists) a backup."""

        key = to_id(opponent)
        current = tuple(plan.answers.get(key, ()))
        options = []
        if current:
            options.append(Candidate(f"answer[{opponent}]=none", plan.with_entry("answers", key, None)))
        for species in self.pool.setup.player_species:
            species_id = to_id(species)
            if current and species_id == current[0]:
                continue
            options.append(Candidate(
                f"answer[{opponent}]={species}", plan.with_entry("answers", key, (species_id,))
            ))
        if current:
            for species in self.pool.setup.player_species:
                species_id = to_id(species)
                if species_id in current[:1] or current[1:2] == (species_id,):
                    continue
                options.append(Candidate(
                    f"answer[{opponent}]={current[0]},{species}",
                    plan.with_entry("answers", key, (current[0], species_id)),
                ))
        return options

    def pair_candidates(self, plan: FightPlan, pair: str) -> list[Candidate]:
        own, _ = pair.split("|")
        moves = self.pool.setup.moves_of(own)
        options = []
        for table in ("moves", "openings"):
            current = getattr(plan, table).get(pair)
            if current is not None:
                options.append(Candidate(f"{table}[{pair}]=default", plan.with_entry(table, pair, None)))
            for move in moves:
                if move != current:
                    options.append(Candidate(f"{table}[{pair}]={move}", plan.with_entry(table, pair, move)))
        current_escape = plan.escapes.get(pair)
        if current_escape is not None:
            options.append(Candidate(f"escapes[{pair}]=none", plan.with_entry("escapes", pair, None)))
        if current_escape != "auto":
            options.append(Candidate(f"escapes[{pair}]=auto", plan.with_entry("escapes", pair, "auto")))
        opponent = pair.split("|")[1]
        triggers = set(to_id(move) for move in plan.rules.get("baitTriggers", BAIT_TRIGGERS))
        if triggers & set(self.pool.setup.opponent_moves_of(opponent)):
            current_bait = plan.baits.get(pair)
            if current_bait is not None:
                options.append(Candidate(f"baits[{pair}]=none", plan.with_entry("baits", pair, None)))
            for move in moves:
                if move != current_bait:
                    options.append(Candidate(f"baits[{pair}]={move}", plan.with_entry("baits", pair, move)))
        return options

    def focus_pairs(self, plan: FightPlan) -> list[str]:
        """Matchups to search: where our Pokemon die (nuzlocke), then the most frequent."""

        results = self._run(plan, self._seeds(self.config.screen_battles))
        deadly = []
        if self.config.objective == "nuzlocke":
            deadly = deadly_pairs(
                death_pair_frequencies(results), self.config.death_pairs,
                self.config.death_mass, self.config.death_mass_pairs,
            )
        frequent = [pair for pair in pair_frequencies(results) if pair not in deadly]
        return deadly + frequent[: self.config.top_pairs]

    def engine_candidates(self, plan: FightPlan, overrides: Mapping[str, Mapping[str, int]]) -> list[Candidate]:
        """Plan changes that would make the plan do what the online engine kept doing.

        `overrides` comes from `mined_overrides`. Each recurring override
        becomes the plan entries that express it (`override_candidates`); the
        usual screen-and-confirm step decides which, if any, the plan keeps.
        """

        return [
            Candidate(label, candidate)
            for label, candidate in override_candidates(plan, overrides, self.pool.setup)
        ]

    def condition_candidates(self, plan: FightPlan, pair: str) -> list[Candidate]:
        """Remove one of a matchup's condition rules, or add one from the menu
        (vocabulary "conditions"): a status or HP condition, then an escape or
        a switch to a named member."""

        own = pair.split("|")[0]
        current = tuple(plan.conditions.get(pair, ()))
        options = []
        for index in range(len(current)):
            kept = current[:index] + current[index + 1:]
            options.append(Candidate(
                f"conditions[{pair}]-{_rule_label(current[index])}", plan.with_entry("conditions", pair, kept or None)
            ))
        if len(current) >= self.config.max_condition_rules:
            return options
        whens = [{"theirStatus": status} for status in self.config.condition_statuses]
        whens += [{"theirHpBelow": level} for level in self.config.condition_hp_levels]
        whens += [{"ourHpBelow": level} for level in self.config.condition_hp_levels]
        actions = ["escape"] + [
            f"switch:{to_id(species)}" for species in self.pool.setup.player_species if to_id(species) != own
        ]
        for when in whens:
            for action in actions:
                rule = {"if": dict(when), "do": action}
                if rule in current:
                    continue
                options.append(Candidate(
                    f"conditions[{pair}]+{_rule_label(rule)}", plan.with_entry("conditions", pair, current + (rule,))
                ))
        return options

    def answer_gate_candidates(self, plan: FightPlan, opponent: str) -> list[Candidate]:
        """Gate an opponent's first answer by HP and name a backup (vocabulary "conditions")."""

        key = to_id(opponent)
        current = tuple(plan.answers.get(key, ()))
        if not current:
            return []
        first = current[0].split("@")[0]
        options = []
        if "@" in current[0]:
            options.append(Candidate(
                f"answer[{opponent}]={first},ungated", plan.with_entry("answers", key, (first,) + current[1:])
            ))
        for gate in self.config.answer_gates:
            for species in self.pool.setup.player_species:
                backup = to_id(species)
                value = (f"{first}@{gate}", backup)
                if backup == first or value == current:
                    continue
                options.append(Candidate(
                    f"answer[{opponent}]={first}@{gate},{backup}", plan.with_entry("answers", key, value)
                ))
        return options

    def run(self, initial: FightPlan | None = None) -> SearchReport:
        self.steps: list[SearchStep] = []
        plan = initial or FightPlan(lead=self.pool.setup.player_species[0])
        started = self.pool.battles_played
        conditions = self.config.vocabulary == "conditions"
        if self.config.vocabulary not in ("base", "conditions"):
            raise ValueError(f"unknown vocabulary {self.config.vocabulary}")

        def exhausted() -> bool:
            budget = self.config.max_battles
            return bool(budget) and self.pool.battles_played - started >= budget

        def step(variable: str, candidates: Callable[[], Sequence[Candidate]]) -> bool:
            nonlocal plan
            if exhausted():
                return False
            plan = self.choose(variable, plan, candidates())
            return True

        for round_index in range(1, self.config.rounds + 1):
            if exhausted():
                break
            self.log(f"round {round_index}")
            if self.config.search_lead and not step("lead", lambda: self.lead_candidates(plan)):
                break
            if not step("rules", lambda: self.rule_candidates(plan)):
                break
            for opponent in self.pool.setup.opponent_species:
                if not step(f"answer[{opponent}]", lambda: self.answer_candidates(plan, opponent)):
                    break
                if conditions and not step(f"gate[{opponent}]", lambda: self.answer_gate_candidates(plan, opponent)):
                    break
            if exhausted():
                break
            for rank, pair in enumerate(self.focus_pairs(plan)):
                if not step(f"pair[{pair}]", lambda: self.pair_candidates(plan, pair)):
                    break
                if (conditions and rank < self.config.condition_pairs
                        and not step(f"conditions[{pair}]", lambda: self.condition_candidates(plan, pair))):
                    break
        if exhausted():
            self.log(f"  battle budget reached ({self.pool.battles_played - started} battles)")
        return SearchReport(plan=plan, steps=self.steps, battles_played=self.pool.battles_played)


def _value_gain(
    before: Sequence[Mapping[str, Any]], after: Sequence[Mapping[str, Any]], opponents: int,
) -> tuple[float, float]:
    """Paired gain of the nuzlocke battle value (after - before, same seeds) and its standard error."""

    def value(record: Mapping[str, Any]) -> float:
        removed = len(record.get("opponentFainted", ()))
        return 2.0 ** (removed - opponents) * DEATH_FACTOR ** len(record.get("playerFainted", ()))

    differences = [value(b) - value(a) for a, b in zip(before, after)]
    n = len(differences)
    mean = sum(differences) / n
    variance = sum((d - mean) ** 2 for d in differences) / (n - 1) if n > 1 else 0.0
    return mean, (math.sqrt(variance / n) if n > 1 else math.inf)


def perturb_plan(
    plan: FightPlan, setup: FightSetup, rng: Any, answers: int = 2, drops: int = 2,
) -> tuple[FightPlan, dict[str, Any]]:
    """A kick for iterated local search: several connected plan parts changed at once.

    Coordinate ascent changes one part at a time and keeps a change only if it
    pays on its own, so it cannot cross to a plan that differs in several
    coupled parts (Brawly box 1's from-scratch plan differs from the
    incumbent in lead, answers and fallback). A kick changes the lead (half
    the time), the first answers to `answers` random opponents (a random
    member, or none), drops up to `drops` matchup entries, and flips the
    fallback and the global escape rule (30% each). Returns the plan and what
    was kicked.
    """

    data = plan.to_json()
    members = list(setup.player_species)
    kicked: dict[str, Any] = {"lead": False, "opponents": [], "dropped": [], "rules": []}
    if rng.random() < 0.5:
        others = [species for species in members if to_id(species) != to_id(plan.lead or members[0])]
        if others:
            data["lead"] = rng.choice(others)
            kicked["lead"] = True
    opponents = list(dict.fromkeys(setup.opponent_species))
    table = {key: list(value) for key, value in (data.get("answers") or {}).items()}
    for opponent in rng.sample(opponents, min(answers, len(opponents))):
        key = to_id(opponent)
        if table.get(key) and rng.random() < 0.3:
            table.pop(key)
        else:
            table[key] = [to_id(rng.choice(members))]
        kicked["opponents"].append(opponent)
    data["answers"] = table
    entries = [(name, key) for name in ("openings", "moves", "escapes", "baits", "conditions")
               for key in (data.get(name) or {})]
    for name, key in rng.sample(entries, min(drops, len(entries))):
        data[name].pop(key)
        kicked["dropped"].append(f"{name}[{key}]")
    rules = dict(data.get("rules") or {})
    if rng.random() < 0.3:
        rules["fallback"] = "ai" if rules.get("fallback", "ai") == "damage" else "damage"
        kicked["rules"].append(f"fallback={rules['fallback']}")
    if rng.random() < 0.3:
        rules["escape"] = not rules.get("escape", False)
        kicked["rules"].append(f"escape={rules['escape']}")
    data["rules"] = rules
    return FightPlan.from_json(data), kicked


def iterated_search(
    pool: ExecutorPool,
    config: SearchConfig,
    start: FightPlan,
    budget: int,
    seed: int,
    start_share: float = 0.4,
    repair_config: SearchConfig | None = None,
    repair_pairs: int = 2,
    compare_battles: int = 400,
    compare_seed_base: int = 1_730_000_000,
    log: Callable[[str], None] | None = None,
) -> tuple[FightPlan, list[dict[str, Any]]]:
    """Iterated local search over plans: climb, then kick and repair while the budget lasts.

    First an ordinary search from `start` on `start_share` of the budget. Then
    repeatedly: kick the best plan (`perturb_plan`), repair it with search
    steps on what the kick touched (the lead if it changed, the rules, the
    kicked opponents' answers, and the `repair_pairs` most important
    matchups; cheaper screening by default), and compare the repaired plan
    with the best on `compare_battles` fresh paired seeds; it replaces the
    best if its gain clears `config.accept_z` standard errors. Returns the
    best plan and one entry per kick.
    """

    import random

    say = log or (lambda message: None)
    started = pool.battles_played
    rng = random.Random(seed)
    first = replace(config, rounds=max(config.rounds, 6), max_battles=int(budget * start_share), seed=seed)
    best = PlanSearch(pool, first, log=say).run(start).plan
    say(f"  ils: start search done ({pool.battles_played - started:,} battles)")
    repairer_config = repair_config or replace(config, screen_battles=48, confirm_battles=144, finalists=2)
    history: list[dict[str, Any]] = []
    compare_seed = compare_seed_base + (seed % 1000) * 100_000
    opponents = pool.setup.opponent_count
    kick = 0
    while pool.battles_played - started < budget - 2 * compare_battles:
        kick += 1
        kicked, what = perturb_plan(best, pool.setup, rng)
        repairer = PlanSearch(pool, replace(repairer_config, seed=seed * 1000 + kick), log=say)
        repairer.steps = []
        plan = kicked
        if what["lead"]:
            plan = repairer.choose("lead", plan, repairer.lead_candidates(plan))
        plan = repairer.choose("rules", plan, repairer.rule_candidates(plan))
        for opponent in what["opponents"]:
            plan = repairer.choose(f"answer[{opponent}]", plan, repairer.answer_candidates(plan, opponent))
        for pair in repairer.focus_pairs(plan)[:repair_pairs]:
            plan = repairer.choose(f"pair[{pair}]", plan, repairer.pair_candidates(plan, pair))
        seeds = list(range(compare_seed, compare_seed + compare_battles))
        compare_seed += compare_battles
        before, after = pool.evaluate_many(
            [EvaluationJob(policy_spec(best), seeds), EvaluationJob(policy_spec(plan), seeds)]
        )
        gain, error = _value_gain(before, after, opponents)
        accepted = gain > config.min_improvement and gain > config.accept_z * error
        history.append({"kick": kick, "kicked": what, "gain": gain, "se": error, "accepted": accepted,
                        "battles": pool.battles_played - started, "plan": plan.to_json()})
        say(f"  ils kick {kick}: {what} -> gain {gain:+.4f} +/- {error:.4f}" + (" accepted" if accepted else ""))
        if accepted:
            best = plan
    return best, history


def successive_halving(
    pool: ExecutorPool,
    config: SearchConfig,
    starts: Sequence[FightPlan],
    budget: int,
    seed: int,
    stage_shares: Sequence[float] = (0.45, 0.3),
    keep: Sequence[int] = (2, 1),
    rank_battles: int = 300,
    rank_seed_base: int = 1_740_000_000,
    cheap_first_stage: bool = True,
    log: Callable[[str], None] | None = None,
) -> tuple[list[FightPlan], list[dict[str, Any]]]:
    """Many cheap searches from diverse starts, the worse ones dropped as they go.

    Stage 1 searches every start on `stage_shares[0]` of the budget split
    evenly (keeping each start's lead, and with cheaper screening when
    `cheap_first_stage`), ranks the results on `rank_battles` common fresh
    seeds and keeps the best `keep[0]`; each later stage continues the
    survivors on its share, ranks again and keeps `keep[stage]`; the last
    survivors get the rest of the budget. Returns the final plans (best
    first) followed by the last stage's runners-up, and the rankings.
    """

    say = log or (lambda message: None)
    started = pool.battles_played
    opponents = pool.setup.opponent_count
    rank_seed = rank_seed_base + (seed % 1000) * 100_000
    history: list[dict[str, Any]] = []

    def rank(plans: Sequence[FightPlan], stage: int) -> list[FightPlan]:
        nonlocal rank_seed
        seeds = list(range(rank_seed, rank_seed + rank_battles))
        rank_seed += rank_battles
        results = pool.evaluate_many([EvaluationJob(policy_spec(plan), seeds) for plan in plans])
        values = [
            sum(2.0 ** (len(r.get("opponentFainted", ())) - opponents) * DEATH_FACTOR ** len(r.get("playerFainted", ()))
                for r in records) / len(records)
            for records in results
        ]
        order = sorted(range(len(plans)), key=lambda index: -values[index])
        history.append({"stage": stage, "values": [values[i] for i in order],
                        "leads": [plans[i].lead for i in order], "battles": pool.battles_played - started})
        say(f"  halving stage {stage}: " + ", ".join(f"{plans[i].lead} {values[i]:.3f}" for i in order))
        return [plans[i] for i in order]

    stage_config = replace(config, rounds=max(config.rounds, 6))
    first_config = replace(stage_config, search_lead=False)
    if cheap_first_stage:
        first_config = replace(first_config, screen_battles=48, confirm_battles=144, finalists=2)
    share = int(budget * stage_shares[0] / max(1, len(starts)))
    plans = [
        PlanSearch(pool, replace(first_config, max_battles=share, seed=seed * 100 + index), log=say).run(start).plan
        for index, start in enumerate(starts)
    ]
    survivors = rank(plans, 1)[: keep[0]]
    runners_up: list[FightPlan] = []
    for stage, stage_share in enumerate(stage_shares[1:], start=2):
        # From what is actually left: a small search can overrun its share by a step.
        planned = budget * sum(stage_shares[:stage])
        share = max(0, int((planned - (pool.battles_played - started)) / max(1, len(survivors))))
        # max_battles=0 would mean no limit: a stage with nothing left keeps its plans.
        plans = [
            PlanSearch(pool, replace(stage_config, max_battles=share, seed=seed * 100 + 50 + stage * 10 + index),
                       log=say).run(plan).plan if share > 0 else plan
            for index, plan in enumerate(survivors)
        ]
        ranked = rank(plans, stage)
        survivors, runners_up = ranked[: keep[stage - 1]], ranked[keep[stage - 1]:]
    remaining = budget - (pool.battles_played - started)
    if remaining >= len(survivors):
        share = remaining // max(1, len(survivors))
        survivors = [
            PlanSearch(pool, replace(stage_config, max_battles=share, seed=seed * 100 + 90 + index),
                       log=say).run(plan).plan
            for index, plan in enumerate(survivors)
        ]
    return [*survivors, *runners_up], history


def deadly_pairs(
    frequencies: Mapping[str, int], count: int, mass: float = 0.0, max_pairs: int = 14,
) -> list[str]:
    """The deadly matchups to search, from death counts sorted deadliest first.

    `mass` = 0: the `count` deadliest. `mass` > 0: the fewest deadliest that
    together hold at least that share of all deaths, at most `max_pairs`.
    """

    ordered = list(frequencies)
    if mass <= 0:
        return ordered[:count]
    total = sum(frequencies.values())
    chosen: list[str] = []
    covered = 0
    for pair in ordered:
        if len(chosen) >= max_pairs or (total and covered >= mass * total):
            break
        chosen.append(pair)
        covered += frequencies[pair]
    return chosen


def mined_overrides(records: Iterable[Mapping[str, Any]], min_count: int = 2) -> dict[str, dict[str, int]]:
    """The online engine's recurring overrides, from its battle records.

    Returns {matchup: {chosen action: count}} for every (matchup, action) the
    engine chose over the plan in at least `min_count` decisions. A matchup is
    "own|opponent" (species ids), or "replace|opponent" for a replacement after
    one of our faints; an action is a move id or "switch:<species>".
    """

    counts: dict[tuple[str, str], int] = {}
    for record in records:
        for event in record.get("deviations") or ():
            pair = str(event.get("pair", ""))
            if event.get("replacement"):
                pair = "replace|" + pair.split("|")[1]
            key = (pair, str(event.get("chosen", "")))
            counts[key] = counts.get(key, 0) + 1
    result: dict[str, dict[str, int]] = {}
    for (pair, chosen), count in sorted(counts.items(), key=lambda item: -item[1]):
        if count >= min_count:
            result.setdefault(pair, {})[chosen] = count
    return result


def override_candidates(
    plan: FightPlan, overrides: Mapping[str, Mapping[str, int]], setup: FightSetup,
) -> list[tuple[str, FightPlan]]:
    """Plan entries expressing the engine's recurring overrides (`mined_overrides`).

    - a move in a matchup: that move as the matchup's default move, and as its
      opening;
    - a switch in a matchup: a condition rule switching to that member (always,
      or once our active is below 50% / 25% HP), and that member as the
      opponent's first answer;
    - a replacement against an opponent: that member as the opponent's first
      answer.
    Each candidate changes one thing; candidates the plan already has are left out.
    """

    members = {to_id(species) for species in setup.player_species}
    result: list[tuple[str, FightPlan]] = []
    seen: set[str] = set()

    def add(label: str, candidate: FightPlan) -> None:
        key = candidate.describe()
        if key != plan.describe() and key not in seen:
            seen.add(key)
            result.append((f"engine:{label}", candidate))

    def first_answer(opponent: str, own: str) -> None:
        current = tuple(plan.answers.get(opponent, ()))
        rest = tuple(entry for entry in current if entry.split("@")[0] != own)
        add(f"answer[{opponent}]={own}", plan.with_entry("answers", opponent, (own,) + rest))

    for pair, actions in overrides.items():
        own, opponent = pair.split("|")
        for action in actions:
            if action.startswith("switch:"):
                target = to_id(action[len("switch:"):])
                if target not in members:
                    continue
                if own == "replace":
                    first_answer(opponent, target)
                    continue
                current = tuple(plan.conditions.get(pair, ()))
                for when, tag in (({}, "always"), ({"ourHpBelow": 0.5}, "our<50%"), ({"ourHpBelow": 0.25}, "our<25%")):
                    rule = {"if": when, "do": f"switch:{target}"}
                    if rule not in current:
                        add(f"conditions[{pair}]+{tag}->switch:{target}",
                            plan.with_entry("conditions", pair, (rule,) + current))
                first_answer(opponent, target)
            elif own != "replace" and to_id(action) in setup.moves_of(own):
                move = to_id(action)
                add(f"moves[{pair}]={move}", plan.with_entry("moves", pair, move))
                add(f"openings[{pair}]={move}", plan.with_entry("openings", pair, move))
    return result


def _rule_label(rule: Mapping[str, Any]) -> str:
    """A condition rule in a few characters, e.g. "slp->switch:timburr" or "their<50%->escape"."""

    when = rule.get("if") or {}
    parts = []
    if "theirStatus" in when:
        parts.append(str(when["theirStatus"]))
    if "theirHpBelow" in when:
        parts.append(f"their<{round(100 * when['theirHpBelow'])}%")
    if "ourHpBelow" in when:
        parts.append(f"our<{round(100 * when['ourHpBelow'])}%")
    return f"{'&'.join(parts) or 'always'}->{rule.get('do')}"


def describe_plan(plan: FightPlan, setup: FightSetup) -> str:
    """The plan as the notes a player would write before the fight."""

    species = {to_id(name): name for name in setup.player_species + setup.opponent_species}
    move_names = {
        to_id(move): str(move)
        for member in tuple(setup.player_team) + setup.all_opponents
        for move in member.get("moves", ())
    }
    name = species.get
    move = lambda move_id: move_names.get(move_id, move_id)  # noqa: E731

    def pair_name(pair: str) -> str:
        own, opponent = pair.split("|")
        return f"{name(own, own)} vs {name(opponent, opponent)}"

    rules = {"koFirst": True, "assign": True, "escape": False, "fallback": "ai", **plan.rules}
    lines = [f"Lead: {name(to_id(plan.lead), plan.lead) if plan.lead else setup.player_species[0]}"]
    if plan.answers:
        lines.append(
            "Answers (switched in when that opponent enters, and sent in after a faint while it is out):"
            if rules["assign"] else
            "Answers (sent in after a faint while that opponent is out; no switch when it enters):"
        )
        def answer_name(item: str) -> str:
            member, _, gate = item.partition("@")
            return name(member, member) + (f" (while above {gate}% HP)" if gate else "")

        for opponent in setup.opponent_species:
            answer = plan.answers.get(to_id(opponent))
            if answer:
                lines.append(f"  {opponent} -> {', then '.join(answer_name(item) for item in answer)}")
    orders: dict[str, list[str]] = {}
    for pair, rules_list in plan.conditions.items():
        opponent = name(pair.split("|")[1], pair.split("|")[1])
        for rule in rules_list:
            when = rule.get("if") or {}
            parts = []
            if "theirStatus" in when:
                status = str(when["theirStatus"])
                status_text = {"slp": "asleep", "par": "paralysed", "brn": "burned", "psn": "poisoned",
                               "tox": "badly poisoned", "frz": "frozen", "any": "statused"}.get(status, status)
                parts.append(f"{opponent} is {status_text}")
            if "theirHpBelow" in when:
                parts.append(f"{opponent} is below {round(100 * when['theirHpBelow'])}% HP")
            if "ourHpBelow" in when:
                parts.append(f"we are below {round(100 * when['ourHpBelow'])}% HP")
            action = str(rule.get("do", ""))
            if action == "escape":
                action_text = "switch to the member that takes it best"
            elif action.startswith("switch:"):
                action_text = f"switch to {name(action[7:], action[7:])}"
            elif action.startswith("move:"):
                action_text = f"use {move(action[5:])}"
            else:
                action_text = action
            orders.setdefault(pair, []).append(f"when {' and '.join(parts) or 'always'}, {action_text}")
    for pair, value in plan.baits.items():
        orders.setdefault(pair, []).append(f"{move(value)} whenever it is predicted to Sucker Punch / Fake Out")
    for pair, value in plan.openings.items():
        orders.setdefault(pair, []).append(f"open with {move(value)}")
    for pair, value in plan.moves.items():
        verb = "then" if pair in plan.openings else "use"
        orders.setdefault(pair, []).append(f"{verb} {move(value)}")
    for pair, target in plan.escapes.items():
        where = "the member that takes it best" if target == "auto" else name(target, target)
        orders.setdefault(pair, []).append(f"switch to {where} when its next hit would KO")
    if orders:
        lines.append("Matchup orders:")
        for pair in sorted(orders):
            lines.append(f"  {pair_name(pair)}: " + "; ".join(orders[pair]))
    general = []
    if rules["koFirst"]:
        general.append("take a sure KO when moving first")
    if rules["escape"]:
        general.append(f"switch out of any predicted KO (margin {rules.get('escapeMargin', 1.0)})")
    fallback = (
        "click what the trainer AI would click for us" if rules["fallback"] == "ai"
        else "use the highest expected-damage move"
    )
    general.append(f"otherwise {fallback}" if general else fallback)
    lines.append("Everything else: " + "; ".join(general) + ".")
    return "\n".join(lines)


def _action_namer(setup: FightSetup | None) -> Callable[[str | None], str]:
    """Readable names for executor action labels ("aircutter", "switch:timburr")."""

    species: dict[str, str] = {}
    moves: dict[str, str] = {}
    if setup is not None:
        species = {to_id(name): name for name in setup.player_species + setup.opponent_species}
        moves = {
            to_id(move): str(move)
            for member in tuple(setup.player_team) + setup.all_opponents
            for move in member.get("moves", ())
        }

    def name(label: str | None) -> str:
        if not label:
            return "-"
        if label.startswith("switch:"):
            target = label.split(":", 1)[1]
            return f"switch to {species.get(target, target)}"
        return moves.get(label, label)

    return name


def describe_search(
    search: Mapping[str, Any],
    setup: FightSetup | None = None,
    heading: str | None = None,
    within: int = 2,
) -> str:
    """One decision of the online engine as a card: every option's rollout
    results against the plan's choice, the decision, and (when computed) the
    exact one-turn risk. Takes an `advise` response or a timeline entry's
    `search` field."""

    name = _action_namer(setup)
    species = {to_id(item): item for item in (setup.player_species + setup.opponent_species)} if setup else {}
    plan_label = search.get("planLabel", search.get("plan"))
    chosen = search.get("label", search.get("chosen"))
    lines = [heading] if heading else []
    rule = f" (plan rule: {search['planRule']})" if search.get("planRule") else ""
    if search.get("deviated"):
        confirm = search.get("confirm") or {}
        verdict = (
            f"override: {name(chosen)}, gain {search['candidate']['gain']:+.3f} "
            f"(confirmed {confirm.get('gain', 0.0):+.3f} +/- {confirm.get('se') or 0.0:.3f} on {confirm.get('n', 0)} fresh rollouts)"
        )
    elif search.get("candidate"):
        confirm = search.get("confirm") or {}
        verdict = (
            f"keep the plan; {name(search['candidate']['label'])} looked better "
            f"({search['candidate']['gain']:+.3f}) but did not confirm "
            f"({confirm.get('gain', 0.0):+.3f} +/- {confirm.get('se') or 0.0:.3f})"
        )
    else:
        verdict = "keep the plan"
    lines.append(f"Plan: {name(plan_label)}{rule}. Engine: {verdict}. [{search.get('rollouts', 0)} rollouts]")
    header = f"  {'option':<26} {'rollouts':>8} {'win':>7} {'<=' + str(within) + ' deaths':>10} {'deaths':>7}  {'gain vs plan':<22} faints this turn"
    lines.append(header)
    for option in search.get("options", ()):
        n = option.get("n") or 0
        win_deaths = option.get("winDeaths") or {}
        low = sum(count for deaths, count in win_deaths.items() if int(deaths) <= within) / n if n else 0.0
        if option.get("plan"):
            gain = "(plan's choice)"
        elif option.get("gain") is not None:
            se = option.get("se")
            gain = f"{option['gain']:+.3f} +/- {se:.3f}" if se is not None else f"{option['gain']:+.3f}"
            if option.get("dropped"):
                gain += " x"
        else:
            gain = "-"
        faints = ", ".join(
            f"{species.get(key, key)} {share:.0%}" for key, share in sorted((option.get("firstTurnDeaths") or {}).items())
        ) or "-"
        label = name(option.get("label"))
        lines.append(
            f"  {label:<26} {n:>8} {option.get('win') or 0.0:>7.1%} {low:>10.1%} "
            f"{option.get('meanDeaths') or 0.0:>7.2f}  {gain:<22} {faints}"
        )
    lines.append("  (x = dropped while racing: could not plausibly beat the plan's choice)")
    risk = search.get("exactRisk")
    if risk:
        ai = ", ".join(f"{name(entry['label'])} {entry['share']:.0%}" for entry in risk.get("aiDistribution", ()))
        lines.append(
            "Exact this-turn risk (accuracy, crits, rolls and effects enumerated exactly; "
            f"trainer AI's choice from {risk.get('aiSamples', 0)} draws: {ai or 'no choice this turn'}):"
        )
        for option in risk.get("options", ()):
            faints = "; ".join(
                f"{who} faints {share:.1%}" for who, share in sorted(option.get("faint", {}).items()) if share > 0
            ) or "nobody faints"
            slack = option.get("unexplored", 0.0)
            bound = f" (+ up to {slack:.1%} unexplored)" if slack > 1e-9 else ""
            lines.append(f"  {name(option.get('label')):<26} {faints}; knocks out the opponent {option.get('knockout', 0.0):.1%}{bound}")
    return "\n".join(lines)


def describe_advice(advice: Mapping[str, Any], setup: FightSetup | None = None, within: int = 2) -> str:
    """An `advise` response as the card the player reads before choosing."""

    def side(entry: Mapping[str, Any] | None) -> str:
        if not entry:
            return "-"
        status = f" ({entry['status']})" if entry.get("status") else ""
        return f"{entry['species']} {entry['hp']}/{entry['maxhp']}{status}"

    heading = f"Turn {advice.get('turn')}: {side(advice.get('active'))} vs {side(advice.get('opponent'))}"
    return describe_search(advice, setup, heading=heading, within=within)


def load_fight_setups(path: Path, max_turns: int = 100) -> list[tuple[int, FightSetup]]:
    """Read the teams file written by an export script (`teams`: the opponent team, the trainer, the format and the player's teams)."""

    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    setups = []
    for team in payload["teams"]:
        setups.append((int(team["index"]), FightSetup(
            player_team=tuple(team["showdown_team"]),
            opponent_team=tuple(payload["opponent_team"]),
            trainer=str(payload.get("trainer", "Trainer")),
            format_id=str(payload.get("format_id", "gen8runbun")),
            max_turns=max_turns,
        )))
    return setups
