"""Every evaluation of a planner run as JSON lines: the team evaluator's dataset.

A first model to learn from the planner would be a team evaluator,
(party, moves, items, fight) -> P(win), P(win with <= k deaths). Each label
needs simulated battles, and a planner run already plays them by the
thousand while it searches parties, moves, items and plans. `EvaluationLog`
is an `ExecutorPool.recorder`: it sees every evaluation (one policy on one
seed list with one team) and appends one line per evaluation.

Line kinds, all in one file per (fight, box):
- `team`: a team the first time it appears (`id`, the full Showdown sets);
- `policy`: a policy the first time it appears (`id`, the executor's policy);
- `evaluation`: the context (fight, box, stage), team and policy ids, the
  seeds (first seed and count when they are consecutive, else the list) and
  the outcome summary: battles, wins, the histogram of deaths in wins and in
  all battles, opponents removed, how often each of our members fainted, the
  most frequent death matchups, and errors.

Every battle is reproducible from (team, policy, seed), so the summary can
always be expanded back to per-battle records.
"""

from __future__ import annotations

from collections import Counter
import hashlib
import json
from pathlib import Path
import threading
import time
from typing import Any, Mapping, Sequence

from battle_solver.fight_planner import EvaluationJob, FightSetup


def _digest(payload: Any) -> str:
    text = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha1(text.encode("utf-8")).hexdigest()[:16]


def _seed_span(seeds: Sequence[int]) -> dict[str, Any]:
    seeds = list(seeds)
    if seeds and seeds == list(range(seeds[0], seeds[0] + len(seeds))):
        return {"first_seed": seeds[0], "seed_count": len(seeds)}
    return {"seeds": seeds}


def outcome_summary(records: Sequence[Mapping[str, Any]], top_pairs: int = 8) -> dict[str, Any]:
    """The per-evaluation label: outcome counts over its battles."""

    wins = errors = 0
    win_deaths: Counter[int] = Counter()
    deaths: Counter[int] = Counter()
    removed: Counter[int] = Counter()
    fainted: Counter[str] = Counter()
    pairs: Counter[str] = Counter()
    for record in records:
        lost = len(record.get("playerFainted", ()))
        won = bool(record.get("won"))
        wins += won
        errors += bool(record.get("error"))
        deaths[lost] += 1
        removed[len(record.get("opponentFainted", ()))] += 1
        if won:
            win_deaths[lost] += 1
        fainted.update(record.get("playerFainted", ()))
        pairs.update(record.get("deathPairs") or ())
    return {
        "battles": len(records),
        "wins": wins,
        "win_deaths": {str(k): v for k, v in sorted(win_deaths.items())},
        "deaths": {str(k): v for k, v in sorted(deaths.items())},
        "removed": {str(k): v for k, v in sorted(removed.items())},
        "fainted": dict(fainted.most_common()),
        "death_pairs": dict(pairs.most_common(top_pairs)),
        "errors": errors,
    }


def drop_partial_line(path: Path | str) -> None:
    """Cut an append-only JSON-lines file back to its last complete line.

    A job killed mid-write (a cluster time limit, preemption, a power cut)
    can leave a last line without its newline; the next append would run
    into it and leave a line no reader can parse.
    """

    path = Path(path)
    if not path.exists():
        return
    with path.open("rb+") as handle:
        data = handle.read()
        if data and not data.endswith(b"\n"):
            handle.truncate(data.rfind(b"\n") + 1)


class EvaluationLog:
    """An `ExecutorPool.recorder` writing one JSON line per evaluation.

    `context` (e.g. fight and box) goes on every evaluation line; `stage` is
    set by the caller as the run moves on (party screen, moveset search,
    held-out evaluation, ...). Teams and policies are written once, the first
    time they appear in this file, and referred to by id afterwards.
    """

    def __init__(self, path: Path | str, context: Mapping[str, Any]) -> None:
        self.path = Path(path)
        self.context = dict(context)
        self.stage = "start"
        self._seen: set[str] = set()
        drop_partial_line(self.path)
        if self.path.exists():
            # A resumed unit appends; ids already in the file stay defined.
            for line in self.path.read_text(encoding="utf-8").splitlines():
                entry = json.loads(line)
                if entry.get("kind") in ("team", "policy"):
                    self._seen.add(f"{entry['kind']}:{entry['id']}")
        self._file = self.path.open("a", encoding="utf-8")
        self._lock = threading.Lock()
        self.evaluations = 0

    def _define(self, kind: str, payload: Any) -> str:
        identifier = _digest(payload)
        key = f"{kind}:{identifier}"
        if key not in self._seen:
            self._seen.add(key)
            self._file.write(json.dumps({"kind": kind, "id": identifier, kind: payload}) + "\n")
        return identifier

    def __call__(self, job: EvaluationJob, setup: FightSetup, records: Sequence[Mapping[str, Any]]) -> None:
        with self._lock:
            team = self._define("team", [dict(member) for member in setup.player_team])
            policy = self._define("policy", dict(job.policy))
            line = {
                "kind": "evaluation", **self.context, "stage": self.stage, "team": team, "policy": policy,
                **_seed_span(job.seeds), **outcome_summary(records), "time": round(time.time(), 1),
            }
            self._file.write(json.dumps(line) + "\n")
            self._file.flush()
            self.evaluations += 1

    def close(self) -> None:
        self._file.close()


def read_evaluations(path: Path | str) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    """(teams by id, policies by id, evaluation lines) of one log file."""

    teams: dict[str, Any] = {}
    policies: dict[str, Any] = {}
    evaluations: list[dict[str, Any]] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        entry = json.loads(line)
        if entry["kind"] == "team":
            teams[entry["id"]] = entry["team"]
        elif entry["kind"] == "policy":
            policies[entry["id"]] = entry["policy"]
        else:
            evaluations.append(entry)
    return teams, policies, evaluations
