"""Python client and weighted transition enumerator for Showdown RNG branches."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
import json
import random
import subprocess
from typing import Any, TextIO


RNGDecision = int | bool
RNGEvent = dict[str, Any]
BranchExecutor = Callable[
    [dict[str, Any], dict[str, str], list[RNGDecision]], dict[str, Any]
]
AIExecutor = Callable[
    [dict[str, Any], str, list[RNGDecision]], dict[str, Any]
]


@dataclass(frozen=True)
class ExactProbability:
    """A reduced rational probability suitable for storage and display."""

    numerator: int
    denominator: int

    @classmethod
    def from_fraction(cls, probability: Fraction) -> ExactProbability:
        return cls(probability.numerator, probability.denominator)

    def as_fraction(self) -> Fraction:
        return Fraction(self.numerator, self.denominator)


@dataclass(frozen=True)
class RNGPath:
    """One complete, replayable RNG explanation for a transition."""

    decisions: tuple[RNGDecision, ...]
    events: tuple[RNGEvent, ...]
    probability: ExactProbability


@dataclass(frozen=True)
class StateTransition:
    """A conditional graph edge between two mechanically distinct states."""

    source_state_key: str
    target_state_key: str
    choices: tuple[tuple[str, str], ...]
    rng_paths: tuple[RNGPath, ...]
    combined_probability: ExactProbability


@dataclass(frozen=True)
class RNGSuccessor:
    """A successor node paired with the transition that reaches it."""

    state: dict[str, Any]
    transition: StateTransition


@dataclass(frozen=True)
class RNGEnumeration:
    """The weighted graph expansion and basic cost counters for one joint action."""

    successors: tuple[RNGSuccessor, ...]
    executions: int
    branch_points: int

    @property
    def transitions(self) -> tuple[StateTransition, ...]:
        return tuple(successor.transition for successor in self.successors)

    @property
    def total_probability(self) -> ExactProbability:
        total = sum(
            (transition.combined_probability.as_fraction() for transition in self.transitions),
            start=Fraction(0, 1),
        )
        return ExactProbability.from_fraction(total)


@dataclass(frozen=True)
class RNGReachability:
    """Unique mechanics successors without probability or explanation paths."""

    states: tuple[dict[str, Any], ...]
    executions: int
    branch_points: int


@dataclass(frozen=True)
class AIChoicePath:
    """One complete AI scoring path that produces an opponent choice."""

    decisions: tuple[RNGDecision, ...]
    events: tuple[RNGEvent, ...]
    probability: ExactProbability
    action: str
    move_scores: tuple[dict[str, Any], ...]
    switch_scores: tuple[dict[str, Any], ...]
    assumptions: tuple[str, ...]


@dataclass(frozen=True)
class AIChoice:
    """One legal opponent choice with all weighted explanations that select it."""

    choice: str
    paths: tuple[AIChoicePath, ...]
    combined_probability: ExactProbability


@dataclass(frozen=True)
class AIEnumeration:
    """Every opponent choice reachable through documented AI randomness."""

    choices: tuple[AIChoice, ...]
    executions: int
    branch_points: int

    @property
    def total_probability(self) -> ExactProbability:
        total = sum(
            (choice.combined_probability.as_fraction() for choice in self.choices),
            start=Fraction(0, 1),
        )
        return ExactProbability.from_fraction(total)


@dataclass(frozen=True)
class AIReachability:
    """Unique reachable AI commands without probability or explanation paths."""

    choices: tuple[str, ...]
    executions: int
    branch_points: int


@dataclass(frozen=True)
class AIChoiceProbability:
    """One trainer command and a rational marginal probability estimate."""

    choice: str
    probability: ExactProbability


@dataclass(frozen=True)
class AIChoiceDistribution:
    """Compact weighted distribution over trainer commands."""

    choices: tuple[AIChoiceProbability, ...]
    executions: int
    branch_points: int
    method: str = "exact-enumeration"

    @property
    def total_probability(self) -> ExactProbability:
        total = sum(
            (choice.probability.as_fraction() for choice in self.choices),
            start=Fraction(0, 1),
        )
        return ExactProbability.from_fraction(total)


@dataclass(frozen=True)
class SampledAIChoice:
    """One trainer-AI choice sampled from its implemented distribution."""

    choice: str
    executions: int
    decisions: tuple[RNGDecision, ...]


@dataclass(frozen=True)
class SampledRNGSuccessor:
    """One mechanics successor sampled from its implemented distribution."""

    state: dict[str, Any]
    executions: int
    decisions: tuple[RNGDecision, ...]


@dataclass(frozen=True)
class RepresentativeRNGSuccessor:
    """The modal mechanics path for one fixed pair of simultaneous choices."""

    state: dict[str, Any]
    executions: int
    decisions: tuple[RNGDecision, ...]
    path_probability: ExactProbability
    request_state: str
    ended: bool


class ShowdownRNGClient:
    """Send snapshot and controlled-RNG commands to a Showdown subprocess."""

    def __init__(self, process: subprocess.Popen[str]):
        self.process = process
        if process.stdout is None or process.stdin is None:
            raise ValueError("Showdown must be started with piped stdin and stdout")
        self.stdout: TextIO = process.stdout

    def _send_json(self, command: str, value: dict[str, Any]) -> None:
        assert self.process.stdin is not None
        payload = json.dumps(value, separators=(",", ":"))
        self.process.stdin.write(f">{command} {payload}\n")
        self.process.stdin.flush()

    def _read_message(self) -> str:
        lines: list[str] = []
        while True:
            line = self.stdout.readline()
            if line == "":
                stderr = self.process.stderr.read() if self.process.stderr else ""
                raise RuntimeError(
                    "The Showdown subprocess ended unexpectedly.\n" + stderr.strip()
                )
            line = line.rstrip("\r\n")
            if not line:
                if lines:
                    return "\n".join(lines)
                continue
            lines.append(line)

    def _wait_for_json(self, message_type: str) -> dict[str, Any]:
        while True:
            message = self._read_message()
            first_line, separator, payload = message.partition("\n")
            if first_line != message_type:
                continue
            if not separator:
                raise RuntimeError(f"Showdown returned an empty {message_type} message")
            result = json.loads(payload)
            if not isinstance(result, dict):
                raise RuntimeError(f"Showdown returned invalid {message_type} JSON")
            return result

    def request_state(self) -> dict[str, Any]:
        self._send_json("requeststate", {})
        return self._wait_for_json("requestedstate")

    def restore_state(self, state: dict[str, Any]) -> dict[str, Any]:
        self._send_json("restorestate", state)
        return self._wait_for_json("staterestored")

    def run_branch(
        self,
        state: dict[str, Any],
        choices: dict[str, str],
        decisions: list[RNGDecision],
    ) -> dict[str, Any]:
        self._send_json(
            "rngbranch",
            {"state": state, "choices": choices, "decisions": decisions},
        )
        return self._wait_for_json("rngbranch")

    def run_branch_compact(
        self,
        state: dict[str, Any],
        choices: dict[str, str],
        decisions: list[RNGDecision],
    ) -> dict[str, Any]:
        """Run mechanics enumeration without proof-irrelevant RNG traces."""

        self._send_json(
            "rngbranch",
            {
                "state": state,
                "choices": choices,
                "decisions": decisions,
                "compact": True,
            },
        )
        return self._wait_for_json("rngbranch")

    def run_ai(
        self,
        state: dict[str, Any],
        side: str,
        decisions: list[RNGDecision],
    ) -> dict[str, Any]:
        self._send_json(
            "runbunai",
            {"state": state, "side": side, "decisions": decisions},
        )
        return self._wait_for_json("runbunai")

    def run_ai_compact(
        self,
        state: dict[str, Any],
        side: str,
        decisions: list[RNGDecision],
    ) -> dict[str, Any]:
        """Run AI enumeration without returning proof-irrelevant explanations."""

        self._send_json(
            "runbunai",
            {"state": state, "side": side, "decisions": decisions, "compact": True},
        )
        return self._wait_for_json("runbunai")

    def estimator_tactics(self, state: dict[str, Any]) -> dict[str, Any]:
        """Return deterministic damage, matchup, speed, and switch facts."""

        self._send_json("estimatortactics", {"state": state})
        return self._wait_for_json("estimatortactics")

    def solver_state(
        self,
        state: dict[str, Any],
        side: str = "p1",
    ) -> dict[str, Any]:
        """Return terminal information and authoritative legal singles actions."""

        self._send_json("solverstate", {"state": state, "side": side})
        return self._wait_for_json("solverstate")

    def enumerate_ai_reachability(
        self,
        state: dict[str, Any],
        side: str,
        max_executions: int,
    ) -> dict[str, Any]:
        self._send_json(
            "aireachability",
            {"state": state, "side": side, "maxExecutions": max_executions},
        )
        return self._wait_for_json("aireachability")

    def enumerate_ai_distribution(
        self,
        state: dict[str, Any],
        side: str,
        max_executions: int,
    ) -> dict[str, Any]:
        """Return bounded trainer-command probabilities in one request."""

        self._send_json(
            "aidistribution",
            {"state": state, "side": side, "maxExecutions": max_executions},
        )
        return self._wait_for_json("aidistribution")

    def enumerate_rng_reachability(
        self,
        state: dict[str, Any],
        choices: dict[str, str],
        max_executions: int,
    ) -> dict[str, Any]:
        self._send_json(
            "rngreachability",
            {
                "state": state,
                "choices": choices,
                "maxExecutions": max_executions,
            },
        )
        return self._wait_for_json("rngreachability")

    def representative_rng(
        self,
        state: dict[str, Any],
        choices: dict[str, str],
        max_executions: int,
    ) -> dict[str, Any]:
        """Follow a modal mechanics path entirely inside Showdown."""

        self._send_json(
            "rngrepresentative",
            {
                "state": state,
                "choices": choices,
                "maxExecutions": max_executions,
            },
        )
        return self._wait_for_json("rngrepresentative")


def _sample_branch_decision(point: Any, rng: random.Random) -> RNGDecision:
    if not isinstance(point, dict):
        raise RuntimeError("Showdown returned an invalid RNG branch point")
    distribution = point.get("distribution")
    outcomes = distribution.get("outcomes") if isinstance(distribution, dict) else None
    if not isinstance(outcomes, list) or not outcomes:
        raise RuntimeError("Showdown returned an RNG branch without weighted outcomes")

    decisions: list[RNGDecision] = []
    weights: list[int] = []
    for outcome in outcomes:
        if not isinstance(outcome, dict):
            raise RuntimeError("Showdown returned an invalid weighted RNG outcome")
        decision = outcome.get("decision")
        weight = outcome.get("weight")
        if not isinstance(decision, (int, bool)) or not isinstance(weight, int) or weight <= 0:
            raise RuntimeError("Showdown returned an invalid RNG decision weight")
        decisions.append(decision)
        weights.append(weight)
    return rng.choices(decisions, weights=weights, k=1)[0]


def _weighted_branch_outcomes(point: Any) -> tuple[tuple[RNGDecision, int, int], ...]:
    """Validate a branch point and return decision, weight, total-weight triples."""

    if not isinstance(point, dict):
        raise RuntimeError("Showdown returned an invalid RNG branch point")
    distribution = point.get("distribution")
    outcomes = distribution.get("outcomes") if isinstance(distribution, dict) else None
    total_weight = distribution.get("totalWeight") if isinstance(distribution, dict) else None
    if not isinstance(outcomes, list) or not outcomes:
        raise RuntimeError("Showdown returned an RNG branch without weighted outcomes")
    if not isinstance(total_weight, int) or total_weight <= 0:
        raise RuntimeError("Showdown returned an invalid RNG total weight")
    result: list[tuple[RNGDecision, int, int]] = []
    observed_weight = 0
    for outcome in outcomes:
        if not isinstance(outcome, dict):
            raise RuntimeError("Showdown returned an invalid weighted RNG outcome")
        decision = outcome.get("decision")
        weight = outcome.get("weight")
        if not isinstance(decision, (int, bool)) or not isinstance(weight, int) or weight <= 0:
            raise RuntimeError("Showdown returned an invalid RNG decision weight")
        observed_weight += weight
        result.append((decision, weight, total_weight))
    if observed_weight != total_weight:
        raise RuntimeError("Showdown RNG outcome weights do not sum to totalWeight")
    return tuple(result)


def enumerate_ai_choice_distribution(
    client: ShowdownRNGClient,
    state: dict[str, Any],
    *,
    side: str = "p2",
    max_executions: int = 1_000,
) -> AIChoiceDistribution:
    """Obtain trainer-command probabilities with compact simulator replies.

    Unlike :func:`enumerate_ai_with_showdown`, this estimator-oriented helper
    retains only marginal choice probabilities. Live Showdown clients use
    bounded repeated executions of the implemented AI; test/minimal clients
    fall back to exact compact branch expansion. Neither path substitutes
    maximum damage or an adversarial best response for trainer intent.
    """

    if max_executions <= 0:
        raise ValueError("max_executions must be positive")
    batched = getattr(client, "enumerate_ai_distribution", None)
    if callable(batched):
        result = batched(state, side, max_executions)
        if result.get("status") != "complete":
            raise RuntimeError(
                str(result.get("reason") or "Trainer action distribution expansion failed")
            )
        compact_choices: list[AIChoiceProbability] = []
        for entry in result.get("choices", ()):
            probability = entry.get("probability", {}) if isinstance(entry, dict) else {}
            try:
                fraction = Fraction(
                    int(probability.get("numerator")),
                    int(probability.get("denominator")),
                )
            except (TypeError, ValueError, ZeroDivisionError) as error:
                raise RuntimeError("Showdown returned an invalid AI probability") from error
            choice = entry.get("choice") if isinstance(entry, dict) else None
            if not isinstance(choice, str) or fraction < 0:
                raise RuntimeError("Showdown returned an invalid AI distribution entry")
            compact_choices.append(
                AIChoiceProbability(choice, ExactProbability.from_fraction(fraction))
            )
        distribution = AIChoiceDistribution(
            tuple(compact_choices),
            int(result.get("executions", 0)),
            int(result.get("branchPoints", 0)),
            str(result.get("method", "implemented-ai-sampling")),
        )
        if distribution.total_probability.as_fraction() != Fraction(1, 1):
            raise RuntimeError("Trainer action probabilities do not sum to one")
        return distribution

    pending: list[tuple[tuple[RNGDecision, ...], Fraction]] = [
        ((), Fraction(1, 1))
    ]
    probabilities: dict[str, Fraction] = {}
    executions = 0
    branch_points = 0
    while pending:
        decisions, path_probability = pending.pop()
        executions += 1
        if executions > max_executions:
            raise RuntimeError(
                f"AI expansion exceeded the {max_executions} execution limit"
            )
        result = client.run_ai_compact(state, side, list(decisions))
        returned_decisions = tuple(result.get("decisions", ()))
        if returned_decisions != decisions:
            raise RuntimeError(
                f"Showdown returned decisions {returned_decisions!r} "
                f"for AI script {decisions!r}"
            )
        status = result.get("status")
        if status == "branch":
            branch_points += 1
            for decision, weight, total_weight in reversed(
                _weighted_branch_outcomes(result.get("point"))
            ):
                pending.append((
                    (*decisions, decision),
                    path_probability * Fraction(weight, total_weight),
                ))
            continue
        if status == "complete":
            choice = result.get("choice")
            if not isinstance(choice, str):
                raise RuntimeError("Showdown completed AI expansion without a choice")
            probabilities[choice] = probabilities.get(choice, Fraction(0, 1)) + path_probability
            continue
        raise RuntimeError(f"Unknown AI sampling status: {status!r}")

    choices = tuple(
        AIChoiceProbability(choice, ExactProbability.from_fraction(probability))
        for choice, probability in sorted(probabilities.items())
    )
    distribution = AIChoiceDistribution(choices, executions, branch_points)
    if distribution.total_probability.as_fraction() != Fraction(1, 1):
        raise RuntimeError("Trainer action probabilities do not sum to one")
    return distribution


def sample_ai_with_showdown(
    client: ShowdownRNGClient,
    state: dict[str, Any],
    rng: random.Random,
    *,
    side: str = "p2",
    max_executions: int = 1_000,
) -> SampledAIChoice:
    """Sample one AI command without enumerating the complete AI frontier."""

    decisions: list[RNGDecision] = []
    for execution in range(1, max_executions + 1):
        result = client.run_ai_compact(state, side, decisions)
        status = result.get("status")
        if status == "branch":
            decisions.append(_sample_branch_decision(result.get("point"), rng))
            continue
        if status == "complete":
            choice = result.get("choice")
            if not isinstance(choice, str):
                raise RuntimeError("Showdown completed AI sampling without a choice")
            return SampledAIChoice(choice, execution, tuple(decisions))
        raise RuntimeError(f"Unknown AI sampling status: {status!r}")
    raise RuntimeError(f"AI sample exceeded the {max_executions} execution limit")


def sample_rng_with_showdown(
    client: ShowdownRNGClient,
    state: dict[str, Any],
    choices: dict[str, str],
    rng: random.Random,
    *,
    max_executions: int = 1_000,
) -> SampledRNGSuccessor:
    """Sample one mechanics successor without enumerating all RNG outcomes."""

    decisions: list[RNGDecision] = []
    for execution in range(1, max_executions + 1):
        result = client.run_branch_compact(state, choices, decisions)
        status = result.get("status")
        if status == "branch":
            decisions.append(_sample_branch_decision(result.get("point"), rng))
            continue
        if status == "complete":
            successor = result.get("state")
            if not isinstance(successor, dict):
                raise RuntimeError("Showdown completed RNG sampling without a state")
            return SampledRNGSuccessor(successor, execution, tuple(decisions))
        raise RuntimeError(f"Unknown RNG sampling status: {status!r}")
    raise RuntimeError(f"RNG sample exceeded the {max_executions} execution limit")


def representative_rng_successor(
    client: ShowdownRNGClient,
    state: dict[str, Any],
    choices: dict[str, str],
    *,
    max_executions: int = 1_000,
) -> RepresentativeRNGSuccessor:
    """Follow the highest-probability mechanics outcome for a joint action.

    This deliberately bounds estimator feature generation to one representative
    successor per joint command. Exact trainer-command probability is preserved;
    full mechanics distributions remain available through ``enumerate_with_showdown``.
    """

    if max_executions <= 0:
        raise ValueError("max_executions must be positive")
    batched = getattr(client, "representative_rng", None)
    if callable(batched):
        result = batched(state, choices, max_executions)
        if result.get("status") != "complete":
            raise RuntimeError(
                str(result.get("reason") or "Representative RNG expansion failed")
            )
        successor = result.get("state")
        probability = result.get("pathProbability", {})
        if not isinstance(successor, dict):
            raise RuntimeError("Showdown completed RNG expansion without a state")
        try:
            path_probability = Fraction(
                int(probability.get("numerator")),
                int(probability.get("denominator")),
            )
        except (TypeError, ValueError, ZeroDivisionError) as error:
            raise RuntimeError("Showdown returned an invalid mechanics probability") from error
        return RepresentativeRNGSuccessor(
            state=successor,
            executions=int(result.get("executions", 0)),
            decisions=tuple(result.get("decisions", ())),
            path_probability=ExactProbability.from_fraction(path_probability),
            request_state=str(result.get("requestState", "")),
            ended=bool(result.get("ended")),
        )
    decisions: list[RNGDecision] = []
    probability = Fraction(1, 1)
    for execution in range(1, max_executions + 1):
        result = client.run_branch(state, choices, decisions)
        status = result.get("status")
        if status == "branch":
            outcomes = _weighted_branch_outcomes(result.get("point"))
            # Stable ordering makes tied modal outcomes reproducible.
            decision, weight, total_weight = max(
                outcomes, key=lambda outcome: outcome[1]
            )
            decisions.append(decision)
            probability *= Fraction(weight, total_weight)
            continue
        if status == "complete":
            successor = result.get("state")
            if not isinstance(successor, dict):
                raise RuntimeError("Showdown completed RNG expansion without a state")
            returned_decisions = tuple(result.get("decisions", ()))
            if returned_decisions != tuple(decisions):
                raise RuntimeError(
                    f"Showdown returned decisions {returned_decisions!r} "
                    f"for mechanics script {tuple(decisions)!r}"
                )
            return RepresentativeRNGSuccessor(
                state=successor,
                executions=execution,
                decisions=tuple(decisions),
                path_probability=ExactProbability.from_fraction(probability),
                request_state=str(result.get("requestState", "")),
                ended=bool(result.get("ended")),
            )
        raise RuntimeError(f"Unknown RNG sampling status: {status!r}")
    raise RuntimeError(
        f"Representative RNG path exceeded the {max_executions} execution limit"
    )


def mechanical_state_key(state: dict[str, Any]) -> str:
    """Return an exact-state key with replay/output bookkeeping removed.

    This is deliberately conservative. A later solver can replace it with the
    project's canonical battle-state equivalence relation.
    """

    ignored = {
        "inputLog",
        "lastMoveLine",
        "log",
        "messageLog",
        "prng",
        "prngSeed",
        "sentEnd",
        "sentLogPos",
        "sentRequests",
    }
    mechanical = {key: value for key, value in state.items() if key not in ignored}
    return json.dumps(mechanical, sort_keys=True, separators=(",", ":"))


def _path_probability(events: list[RNGEvent]) -> ExactProbability:
    probability = Fraction(1, 1)
    for event in events:
        event_probability = event.get("probability")
        if not isinstance(event_probability, dict):
            raise RuntimeError("Showdown returned an RNG event without probability")
        numerator = event_probability.get("numerator")
        denominator = event_probability.get("denominator")
        if not isinstance(numerator, int) or not isinstance(denominator, int):
            raise RuntimeError("Showdown returned a non-integer RNG probability")
        if numerator < 0 or denominator <= 0 or numerator > denominator:
            raise RuntimeError("Showdown returned an invalid RNG probability")
        probability *= Fraction(numerator, denominator)
    return ExactProbability.from_fraction(probability)


def enumerate_rng_successors(
    execute: BranchExecutor,
    state: dict[str, Any],
    choices: dict[str, str],
    *,
    max_executions: int = 50_000,
) -> RNGEnumeration:
    """Enumerate weighted transitions for one joint player/opponent action."""

    if max_executions <= 0:
        raise ValueError("max_executions must be positive")

    pending: list[tuple[RNGDecision, ...]] = [()]
    grouped: dict[str, dict[str, Any]] = {}
    executions = 0
    branch_points = 0

    while pending:
        decisions = pending.pop()
        executions += 1
        if executions > max_executions:
            raise RuntimeError(
                f"RNG expansion exceeded the {max_executions} execution limit"
            )

        result = execute(state, choices, list(decisions))
        status = result.get("status")
        returned_decisions = tuple(result.get("decisions", ()))
        if returned_decisions != decisions:
            raise RuntimeError(
                f"Showdown returned decisions {returned_decisions!r} "
                f"for script {decisions!r}"
            )

        if status == "branch":
            branch_points += 1
            point = result.get("point")
            options = point.get("options") if isinstance(point, dict) else None
            if not isinstance(options, list) or not options:
                raise RuntimeError("Showdown returned an RNG branch without options")
            for option in reversed(options):
                if not isinstance(option, (int, bool)):
                    raise RuntimeError(f"Unsupported RNG option: {option!r}")
                pending.append((*decisions, option))
            continue

        if status == "complete":
            successor_state = result.get("state")
            events = result.get("events")
            if not isinstance(successor_state, dict):
                raise RuntimeError("Showdown returned a completed branch without state")
            if not isinstance(events, list) or not all(isinstance(event, dict) for event in events):
                raise RuntimeError("Showdown returned a completed branch without RNG events")

            target_key = mechanical_state_key(successor_state)
            path = RNGPath(decisions, tuple(events), _path_probability(events))
            group = grouped.setdefault(target_key, {"state": successor_state, "paths": []})
            group["paths"].append(path)
            continue

        raise RuntimeError(f"Unknown RNG branch status: {status!r}")

    source_key = mechanical_state_key(state)
    normalized_choices = tuple(sorted(choices.items()))
    successors: list[RNGSuccessor] = []
    for target_key, group in grouped.items():
        paths = tuple(group["paths"])
        combined = sum(
            (path.probability.as_fraction() for path in paths),
            start=Fraction(0, 1),
        )
        transition = StateTransition(
            source_state_key=source_key,
            target_state_key=target_key,
            choices=normalized_choices,
            rng_paths=paths,
            combined_probability=ExactProbability.from_fraction(combined),
        )
        successors.append(RNGSuccessor(group["state"], transition))

    return RNGEnumeration(tuple(successors), executions, branch_points)


def enumerate_with_showdown(
    client: ShowdownRNGClient,
    state: dict[str, Any],
    choices: dict[str, str],
    *,
    max_executions: int = 50_000,
) -> RNGEnumeration:
    """Convenience wrapper using a live Showdown subprocess."""

    return enumerate_rng_successors(
        client.run_branch,
        state,
        choices,
        max_executions=max_executions,
    )


def enumerate_rng_reachable_states(
    execute: BranchExecutor,
    state: dict[str, Any],
    choices: dict[str, str],
    *,
    max_executions: int = 50_000,
) -> RNGReachability:
    """Enumerate unique successor states needed by strict reachability proofs."""

    if max_executions <= 0:
        raise ValueError("max_executions must be positive")
    pending: list[tuple[RNGDecision, ...]] = [()]
    states: dict[str, dict[str, Any]] = {}
    executions = 0
    branch_points = 0
    while pending:
        decisions = pending.pop()
        executions += 1
        if executions > max_executions:
            raise RuntimeError(
                f"RNG expansion exceeded the {max_executions} execution limit"
            )
        result = execute(state, choices, list(decisions))
        returned_decisions = tuple(result.get("decisions", ()))
        if returned_decisions != decisions:
            raise RuntimeError(
                f"Showdown returned decisions {returned_decisions!r} "
                f"for script {decisions!r}"
            )
        status = result.get("status")
        if status == "branch":
            branch_points += 1
            point = result.get("point")
            options = point.get("options") if isinstance(point, dict) else None
            if not isinstance(options, list) or not options:
                raise RuntimeError("Showdown returned an RNG branch without options")
            for option in reversed(options):
                if not isinstance(option, (int, bool)):
                    raise RuntimeError(f"Unsupported RNG option: {option!r}")
                pending.append((*decisions, option))
            continue
        if status == "complete":
            successor = result.get("state")
            if not isinstance(successor, dict):
                raise RuntimeError("Showdown returned a completed branch without state")
            states.setdefault(mechanical_state_key(successor), successor)
            continue
        raise RuntimeError(f"Unknown RNG branch status: {status!r}")

    return RNGReachability(tuple(states.values()), executions, branch_points)


def enumerate_rng_reachability_with_showdown(
    client: ShowdownRNGClient,
    state: dict[str, Any],
    choices: dict[str, str],
    *,
    max_executions: int = 50_000,
) -> RNGReachability:
    return enumerate_rng_reachable_states(
        client.run_branch_compact,
        state,
        choices,
        max_executions=max_executions,
    )


def enumerate_ai_choices(
    execute: AIExecutor,
    state: dict[str, Any],
    *,
    side: str = "p2",
    max_executions: int = 50_000,
) -> AIEnumeration:
    """Enumerate and group every choice reachable through AI-only randomness."""

    if max_executions <= 0:
        raise ValueError("max_executions must be positive")

    pending: list[tuple[RNGDecision, ...]] = [()]
    grouped: dict[str, list[AIChoicePath]] = {}
    executions = 0
    branch_points = 0

    while pending:
        decisions = pending.pop()
        executions += 1
        if executions > max_executions:
            raise RuntimeError(
                f"AI expansion exceeded the {max_executions} execution limit"
            )

        result = execute(state, side, list(decisions))
        status = result.get("status")
        returned_decisions = tuple(result.get("decisions", ()))
        if returned_decisions != decisions:
            raise RuntimeError(
                f"Showdown returned decisions {returned_decisions!r} "
                f"for AI script {decisions!r}"
            )

        if status == "branch":
            branch_points += 1
            point = result.get("point")
            options = point.get("options") if isinstance(point, dict) else None
            if not isinstance(options, list) or not options:
                raise RuntimeError("Showdown returned an AI branch without options")
            for option in reversed(options):
                if not isinstance(option, (int, bool)):
                    raise RuntimeError(f"Unsupported AI option: {option!r}")
                pending.append((*decisions, option))
            continue

        if status == "complete":
            choice = result.get("choice")
            action = result.get("action")
            events = result.get("events")
            move_scores = result.get("moveScores")
            switch_scores = result.get("switchScores")
            assumptions = result.get("assumptions")
            if not isinstance(choice, str) or not isinstance(action, str):
                raise RuntimeError("Showdown returned a completed AI branch without a choice")
            if not isinstance(events, list) or not all(
                isinstance(event, dict) for event in events
            ):
                raise RuntimeError("Showdown returned a completed AI branch without events")
            if not isinstance(move_scores, list) or not all(
                isinstance(score, dict) for score in move_scores
            ):
                raise RuntimeError("Showdown returned invalid AI move scores")
            if not isinstance(switch_scores, list) or not all(
                isinstance(score, dict) for score in switch_scores
            ):
                raise RuntimeError("Showdown returned invalid AI switch scores")
            if not isinstance(assumptions, list) or not all(
                isinstance(assumption, str) for assumption in assumptions
            ):
                raise RuntimeError("Showdown returned invalid AI assumptions")

            path = AIChoicePath(
                decisions=decisions,
                events=tuple(events),
                probability=_path_probability(events),
                action=action,
                move_scores=tuple(move_scores),
                switch_scores=tuple(switch_scores),
                assumptions=tuple(assumptions),
            )
            grouped.setdefault(choice, []).append(path)
            continue

        raise RuntimeError(f"Unknown AI branch status: {status!r}")

    choices: list[AIChoice] = []
    for choice, paths_list in grouped.items():
        paths = tuple(paths_list)
        combined = sum(
            (path.probability.as_fraction() for path in paths),
            start=Fraction(0, 1),
        )
        choices.append(
            AIChoice(
                choice=choice,
                paths=paths,
                combined_probability=ExactProbability.from_fraction(combined),
            )
        )

    return AIEnumeration(tuple(choices), executions, branch_points)


def enumerate_ai_with_showdown(
    client: ShowdownRNGClient,
    state: dict[str, Any],
    *,
    side: str = "p2",
    max_executions: int = 50_000,
) -> AIEnumeration:
    """Convenience wrapper for opponent choice expansion through Showdown."""

    return enumerate_ai_choices(
        client.run_ai,
        state,
        side=side,
        max_executions=max_executions,
    )


def enumerate_ai_reachable_choices(
    execute: AIExecutor,
    state: dict[str, Any],
    *,
    side: str = "p2",
    max_executions: int = 50_000,
) -> AIReachability:
    """Enumerate only the unique AI commands needed by adversarial search."""

    if max_executions <= 0:
        raise ValueError("max_executions must be positive")

    pending: list[tuple[RNGDecision, ...]] = [()]
    choices: set[str] = set()
    executions = 0
    branch_points = 0
    while pending:
        decisions = pending.pop()
        executions += 1
        if executions > max_executions:
            raise RuntimeError(
                f"AI expansion exceeded the {max_executions} execution limit"
            )
        result = execute(state, side, list(decisions))
        returned_decisions = tuple(result.get("decisions", ()))
        if returned_decisions != decisions:
            raise RuntimeError(
                f"Showdown returned decisions {returned_decisions!r} "
                f"for AI script {decisions!r}"
            )
        status = result.get("status")
        if status == "branch":
            branch_points += 1
            point = result.get("point")
            options = point.get("options") if isinstance(point, dict) else None
            if not isinstance(options, list) or not options:
                raise RuntimeError("Showdown returned an AI branch without options")
            for option in reversed(options):
                if not isinstance(option, (int, bool)):
                    raise RuntimeError(f"Unsupported AI option: {option!r}")
                pending.append((*decisions, option))
            continue
        if status == "complete":
            choice = result.get("choice")
            if not isinstance(choice, str):
                raise RuntimeError("Showdown returned a completed AI branch without a choice")
            choices.add(choice)
            continue
        raise RuntimeError(f"Unknown AI branch status: {status!r}")

    return AIReachability(tuple(sorted(choices)), executions, branch_points)


def enumerate_ai_reachability_with_showdown(
    client: ShowdownRNGClient,
    state: dict[str, Any],
    *,
    side: str = "p2",
    max_executions: int = 50_000,
) -> AIReachability:
    return enumerate_ai_reachable_choices(
        client.run_ai_compact,
        state,
        side=side,
        max_executions=max_executions,
    )
