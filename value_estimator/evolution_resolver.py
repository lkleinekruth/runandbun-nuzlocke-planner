"""Resolve earliest-legal Run & Bun evolution outcomes at a progression state."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
from typing import Any, Mapping


DEFAULT_CATALOGUE = Path(__file__).with_name("data") / "evolution_paths.json"


def to_id(value: str) -> str:
    return "".join(character for character in value.casefold() if character.isalnum())


def location_id(value: str) -> str:
    normalized = value.strip()
    if normalized.casefold().startswith("the "):
        normalized = normalized[4:]
    return to_id(normalized)


@dataclass(frozen=True)
class EvolutionState:
    """Resources and constraints available immediately before one battle."""

    level_cap: int
    available_items: frozenset[str] = field(default_factory=frozenset)
    available_moves: frozenset[str] = field(default_factory=frozenset)
    accessible_locations: frozenset[str] = field(default_factory=frozenset)
    environments: frozenset[str] = field(default_factory=frozenset)
    branch_choices: Mapping[str, str] = field(default_factory=dict)
    attack: int | None = None
    defense: int | None = None

    def normalized(self) -> "EvolutionState":
        return EvolutionState(
            level_cap=self.level_cap,
            available_items=frozenset(to_id(value) for value in self.available_items),
            available_moves=frozenset(to_id(value) for value in self.available_moves),
            accessible_locations=frozenset(location_id(value) for value in self.accessible_locations),
            environments=frozenset(to_id(value) for value in self.environments),
            branch_choices={to_id(source): to_id(target) for source, target in self.branch_choices.items()},
            attack=self.attack,
            defense=self.defense,
        )


def load_catalogue(path: Path = DEFAULT_CATALOGUE) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def condition_matches(condition: str | None, state: EvolutionState) -> bool | None:
    """Return True/False when known, or None when a branch variable is unspecified."""

    if not condition or condition.casefold().startswith("regardless of"):
        return True
    if "personality value" in condition.casefold():
        return None
    comparison = re.search(
        r"Attack is (greater than|lesser than|equal to) Defense", condition, re.IGNORECASE
    )
    if comparison:
        if state.attack is None or state.defense is None:
            return None
        relation = comparison.group(1).casefold().split()[0]
        return {
            "greater": state.attack > state.defense,
            "lesser": state.attack < state.defense,
            "equal": state.attack == state.defense,
        }[relation]
    return None


def unmet_requirements(edge: Mapping[str, Any], state: EvolutionState) -> list[str]:
    requirements = edge["requirements"]
    failures: list[str] = []
    minimum_level = requirements.get("minimum_level")
    if minimum_level is not None and state.level_cap < int(minimum_level):
        failures.append(f"level {minimum_level}")
    item = requirements.get("item")
    if item and to_id(item) not in state.available_items:
        failures.append(f"item: {item}")
    move = requirements.get("known_move")
    if move and to_id(move) not in state.available_moves:
        failures.append(f"move: {move}")
    location = requirements.get("location")
    if location and location_id(location) not in state.accessible_locations:
        failures.append(f"location: {location}")
    environment = requirements.get("environment")
    if environment and to_id(environment) not in state.environments:
        failures.append(f"environment: {environment}")
    return failures


def resolve_earliest_legal_forms(
    starting_species: str,
    state: EvolutionState,
    catalogue: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Return every branch-consistent outcome under the earliest-evolution policy.

    If a branch target has been selected but is not available yet, the current
    form is returned with ``pending_target``. This prevents an earlier available
    sibling branch from incorrectly deleting a later branch history.
    """

    data = dict(catalogue or load_catalogue())
    normalized_state = state.normalized()
    outgoing: dict[str, list[dict[str, Any]]] = {}
    names: dict[str, str] = {}
    for edge in data["edges"]:
        outgoing.setdefault(edge["source_species_id"], []).append(edge)
        names[edge["source_species_id"]] = edge["source_species"]
        names[edge["target_species_id"]] = edge["target_species"]

    starting_id = to_id(starting_species)
    canonical_start = names.get(starting_id, starting_species)

    def walk(
        species_id: str,
        species_name: str,
        path: list[dict[str, Any]],
        visited: frozenset[str],
    ) -> list[dict[str, Any]]:
        if species_id in visited:
            raise ValueError(f"Evolution cycle detected at {species_name}")
        edges = outgoing.get(species_id, [])
        if not edges:
            return [{"species": species_name, "path": path, "pending_target": None, "unmet": []}]

        choice = normalized_state.branch_choices.get(species_id)
        if choice:
            selected = [edge for edge in edges if edge["target_species_id"] == choice]
            if not selected:
                targets = ", ".join(edge["target_species"] for edge in edges)
                raise ValueError(f"Invalid branch choice for {species_name}: expected one of {targets}")
            edges = selected

        outcomes: list[dict[str, Any]] = []
        for edge in edges:
            condition = condition_matches(edge["requirements"].get("condition"), normalized_state)
            if condition is False:
                continue
            failures = unmet_requirements(edge, normalized_state)
            if failures:
                outcomes.append(
                    {
                        "species": species_name,
                        "path": path,
                        "pending_target": edge["target_species"],
                        "unmet": failures,
                    }
                )
                continue
            event = {
                "edge_id": edge["edge_id"],
                "source_species": edge["source_species"],
                "target_species": edge["target_species"],
                "method": edge["method"],
                "requirements": edge["requirements"],
            }
            outcomes.extend(
                walk(
                    edge["target_species_id"],
                    edge["target_species"],
                    [*path, event],
                    visited | {species_id},
                )
            )

        if not outcomes:
            return [{"species": species_name, "path": path, "pending_target": None, "unmet": []}]
        return outcomes

    raw_outcomes = walk(starting_id, canonical_start, [], frozenset())
    unique: dict[str, dict[str, Any]] = {}
    for outcome in raw_outcomes:
        key = json.dumps(outcome, sort_keys=True)
        unique[key] = outcome
    return list(unique.values())


def parse_branch(value: str) -> tuple[str, str]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("branch choices must use SOURCE=TARGET")
    source, target = value.split("=", 1)
    return source.strip(), target.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("species")
    parser.add_argument("--level-cap", type=int, required=True)
    parser.add_argument("--item", action="append", default=[])
    parser.add_argument("--move", action="append", default=[])
    parser.add_argument("--location", action="append", default=[])
    parser.add_argument("--environment", action="append", default=[])
    parser.add_argument("--branch", action="append", default=[], type=parse_branch)
    parser.add_argument("--attack", type=int)
    parser.add_argument("--defense", type=int)
    parser.add_argument("--catalogue", type=Path, default=DEFAULT_CATALOGUE)
    arguments = parser.parse_args()
    state = EvolutionState(
        level_cap=arguments.level_cap,
        available_items=frozenset(arguments.item),
        available_moves=frozenset(arguments.move),
        accessible_locations=frozenset(arguments.location),
        environments=frozenset(arguments.environment),
        branch_choices=dict(arguments.branch),
        attack=arguments.attack,
        defense=arguments.defense,
    )
    result = resolve_earliest_legal_forms(
        arguments.species, state, load_catalogue(arguments.catalogue)
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
