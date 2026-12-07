"""Sample reproducible, checkpoint-legal Run & Bun player teams.

The sampler is deliberately independent from the value-learning loop.  It turns
one verified battle checkpoint into a legal roster realization by selecting one
equally weighted outcome per unlocked acquisition token, applying the project's
earliest-legal evolution policy, and constructing an initial four-move set from
the existing move-prior candidate pool.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, replace
import json
import math
from pathlib import Path
import random
import re
from typing import Any, Iterable, Mapping, Sequence

from value_estimator.evolution_resolver import (
    EvolutionState,
    load_catalogue as load_evolution_catalogue,
    resolve_earliest_legal_forms,
    to_id,
)
from value_estimator.moveset_candidate_pool import build_candidate_pool, candidate_priority


DEFAULT_PROGRESSION = Path(__file__).with_name("progression_to_brawly.json")
DEFAULT_ACCESS = Path(__file__).with_name("data") / "player_accessible_moves.json"
DEFAULT_COMPATIBILITY = Path(__file__).with_name("data") / "player_move_compatibility.json"
DEFAULT_RANKING = Path(__file__).with_name("data") / "move_strength_ranking.json"
DEFAULT_ABILITIES = Path(__file__).with_name("data") / "species_abilities.json"
DEFAULT_LEARNSETS = Path(__file__).with_name("data") / "species_learnsets.json"
HEART_SCALE = "Heart Scale"
RARE_CANDY = "Rare Candy"
STATS = ("hp", "atk", "def", "spa", "spd", "spe")
NATURES = (
    "Adamant", "Bashful", "Bold", "Brave", "Calm", "Careful", "Docile",
    "Gentle", "Hardy", "Hasty", "Impish", "Jolly", "Lax", "Lonely",
    "Mild", "Modest", "Naive", "Naughty", "Quiet", "Quirky", "Rash",
    "Relaxed", "Sassy", "Serious", "Timid",
)
# Attack and Defense in percent for the natures that change either (the rest leave both at 100).
# Tyrogue evolves by comparing the two at level 20.
NATURE_ATTACK_DEFENSE = {
    "Lonely": (110, 90), "Brave": (110, 100), "Adamant": (110, 100), "Naughty": (110, 100),
    "Bold": (90, 110), "Relaxed": (100, 110), "Impish": (100, 110), "Lax": (100, 110),
    "Timid": (90, 100), "Modest": (90, 100), "Calm": (90, 100),
    "Hasty": (100, 90), "Mild": (100, 90), "Gentle": (100, 90),
}
STAT_CONDITIONS = {
    "if Attack is greater than Defense": lambda attack, defense: attack > defense,
    "if Attack is lesser than Defense": lambda attack, defense: attack < defense,
    "if Attack is equal to Defense": lambda attack, defense: attack == defense,
}
DEFAULT_LEGAL_ABILITY_SLOTS = ("1", "2")
KNOWN_LEGAL_ABILITY_SLOTS = frozenset(DEFAULT_LEGAL_ABILITY_SLOTS)
PROTOTYPE_MOVE_PRIORITY_ADJUSTMENTS = {
    # These moves need information that the context-free prior does not yet use.
    # Keep them legal candidates, but stop them crowding out ordinary movesets.
    "hiddenpower": -50.0,  # Type is determined by this realization's IVs.
    "naturepower": -50.0,  # Called move depends on the battle environment.
    "secretpower": -60.0,  # Broad tutor access plus an environmental effect.
    "swagger": -50.0,  # High-variance and poor as a universal default move.
}
MOVE_EXPLORATION_RATE = 0.20
MOVE_SOFTMAX_TEMPERATURE = 18.0
MOVE_DIVERSITY_BONUS = 6.0
ITEM_EXPLORATION_RATE = 0.15
ITEM_SOFTMAX_TEMPERATURE = 6.0
MOVE_RESOURCE_EXPLORATION_RATE = 0.15
MOVE_RESOURCE_SOFTMAX_TEMPERATURE = 6.0
TYPE_BOOST_ITEMS = {
    "Silk Scarf": "Normal",
    "Never-Melt Ice": "Ice",
    "Soft Sand": "Ground",
    "Black Glasses": "Dark",
}
STATUS_BERRIES = {
    "Cheri Berry": "paralysis",
    "Pecha Berry": "poison",
    "Chesto Berry": "sleep",
}
HIDDEN_POWER_TYPES = (
    "Fighting", "Flying", "Poison", "Ground", "Rock", "Bug", "Ghost",
    "Steel", "Fire", "Water", "Grass", "Electric", "Psychic", "Ice",
    "Dragon", "Dark",
)


# The encounter audit uses Showdown names, while the player learnset document
# uses a few ROM-export-specific form names.  IDs not listed here match after
# punctuation-insensitive normalization.
DOCUMENT_SPECIES_ALIASES = {
    "deerlingautumn": "deerling",
    "deerlingsummer": "deerling",
    "farfetchdgalar": "farfetchdgalarian",
    "geodudealola": "geodudealolan",
    "sandshrewalola": "sandshrewalolan",
    "shelloseast": "shellos",
    "zigzagoongalar": "zigzagoongalarian",
}
EVOLUTION_SPECIES_ALIASES = {
    "deerlingautumn": "deerling",
    "deerlingsummer": "deerling",
    "shelloseast": "shellos",
}
REGIONAL_FORM_SUFFIX = re.compile(r"-(?:Alola|Galar|Hisui|Paldea)$", re.IGNORECASE)


@dataclass(frozen=True)
class CheckpointState:
    order: int
    checkpoint_id: str
    location: str
    trainer: str
    level_cap: int
    boss: bool
    optional: bool
    gauntlet_id: str | None
    acquisition_sources: tuple[Mapping[str, Any], ...]
    resources: tuple[Mapping[str, Any], ...]
    accessible_locations: frozenset[str]
    available_move_resources: frozenset[str]
    available_evolution_items: frozenset[str]
    available_held_items: frozenset[str]


@dataclass(frozen=True)
class SampledPokemon:
    acquisition_token: str
    met_location: str
    encountered_species: str
    species: str
    types: tuple[str, ...]
    level: int
    ability_slot: str
    ability: str
    nature: str
    ivs: Mapping[str, int]
    evs: Mapping[str, int]
    held_item: str | None
    legal_move_ids: tuple[str, ...]
    candidate_move_ids: tuple[str, ...]
    move_ids: tuple[str, ...]
    move_types: tuple[str, ...]
    moves: tuple[str, ...]
    evolution_path: tuple[Mapping[str, Any], ...]
    pending_evolution: str | None
    # Set by `sample_run_box`: the level it was caught at, and the
    # moves a Heart Scale would relearn on top of `legal_move_ids`.
    catch_level: int | None = None
    relearn_move_ids: tuple[str, ...] = ()

    def to_showdown_set(self) -> dict[str, Any]:
        result = {
            "name": f"{self.species} ({self.acquisition_token})",
            "species": self.species,
            "ability": self.ability,
            "moves": list(self.moves),
            "nature": self.nature,
            "level": self.level,
            "ivs": dict(self.ivs),
            "evs": dict(self.evs),
        }
        if self.held_item is not None:
            result["item"] = self.held_item
        return result

    def to_dict(self) -> dict[str, Any]:
        return asdict(self) | {"showdown_set": self.to_showdown_set()}


@dataclass(frozen=True)
class SampledTeam:
    checkpoint: CheckpointState
    seed: int
    roster: tuple[SampledPokemon, ...]
    party: tuple[SampledPokemon, ...]

    def showdown_team(self) -> list[dict[str, Any]]:
        return [member.to_showdown_set() for member in self.party]

    def to_dict(self) -> dict[str, Any]:
        return {
            "checkpoint": {
                "order": self.checkpoint.order,
                "id": self.checkpoint.checkpoint_id,
                "location": self.checkpoint.location,
                "trainer": self.checkpoint.trainer,
                "level_cap": self.checkpoint.level_cap,
            },
            "seed": self.seed,
            "roster": [member.to_dict() for member in self.roster],
            "party": [member.to_dict() for member in self.party],
            "showdown_team": self.showdown_team(),
        }


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _document_species_id(species: str) -> str:
    species_id = to_id(species)
    return DOCUMENT_SPECIES_ALIASES.get(species_id, species_id)


def _evolution_species_id(species: str) -> str:
    species_id = to_id(species)
    return EVOLUTION_SPECIES_ALIASES.get(species_id, species_id)


def _draw_identity(
    identity: random.Random, legal_slots: Sequence[str], forced_ability_slot: str | None,
) -> tuple[str, str, dict[str, int]]:
    """What a catch fixes, in its stream's order: ability slot (unless forced), nature, IVs."""

    slot = forced_ability_slot if forced_ability_slot is not None else identity.choice(sorted(legal_slots))
    nature = identity.choice(NATURES)
    ivs = {stat: identity.randint(0, 31) for stat in STATS}
    return slot, nature, ivs


def stat_value(base: int, iv: int, level: int, nature_percent: int = 100) -> int:
    """A non-HP stat with no EVs (Run & Bun has none): (2 base + IV) x level / 100 + 5, then the nature,
    with the games' integer arithmetic."""

    return ((2 * base + iv) * level // 100 + 5) * nature_percent // 100


def _stat_condition(edge: Mapping[str, Any]) -> str | None:
    condition = (edge.get("requirements") or {}).get("condition")
    if condition and "Attack" in condition and "Defense" in condition:
        return str(condition)
    return None


def _has_stat_condition(outcomes: Sequence[Mapping[str, Any]]) -> bool:
    return any(_stat_condition(edge) for outcome in outcomes for edge in outcome["path"])


def hidden_power_type(ivs: Mapping[str, int]) -> str:
    """Return the Gen 3+ Hidden Power type determined by the six IV parities."""

    bits = (
        (ivs["hp"] & 1)
        + 2 * (ivs["atk"] & 1)
        + 4 * (ivs["def"] & 1)
        + 8 * (ivs["spe"] & 1)
        + 16 * (ivs["spa"] & 1)
        + 32 * (ivs["spd"] & 1)
    )
    return HIDDEN_POWER_TYPES[(bits * 15) // 63]


def _softmax_choice(
    values: Sequence[Any],
    scores: Sequence[float],
    rng: random.Random,
    temperature: float,
) -> Any:
    maximum = max(scores)
    weights = [math.exp((score - maximum) / temperature) for score in scores]
    return rng.choices(list(values), weights=weights, k=1)[0]


class LegalTeamSampler:
    """Build seeded legal roster and party samples for verified checkpoints."""

    def __init__(
        self,
        progression_path: Path = DEFAULT_PROGRESSION,
        access_path: Path = DEFAULT_ACCESS,
        compatibility_path: Path = DEFAULT_COMPATIBILITY,
        ranking_path: Path = DEFAULT_RANKING,
        abilities_path: Path = DEFAULT_ABILITIES,
        learnsets_path: Path = DEFAULT_LEARNSETS,
    ):
        self.progression = _load_json(progression_path)
        self.evolution_catalogue = load_evolution_catalogue()
        self.move_ranking = {
            str(move["move_id"]): move for move in _load_json(ranking_path)["moves"]
        }
        self.level_moves = self._index_level_moves(_load_json(access_path))
        # The same level-up moves in the learnset's own order (catch moves).
        self.ordered_learnsets = {
            str(species_id): [(int(level), str(move_id)) for level, move_id in moves]
            for species_id, moves in _load_json(learnsets_path)["species"].items()
        }
        self.compatibility = self._index_compatibility(_load_json(compatibility_path))
        generated_abilities = _load_json(abilities_path)
        self.species_profiles = {
            str(species["species_id"]): dict(species)
            for species in generated_abilities["species"]
        }
        self.abilities = {
            species_id: dict(profile["abilities"])
            for species_id, profile in self.species_profiles.items()
        }
        self.evolution_edges = self._index_evolution_edges(self.evolution_catalogue)
        self._families = self._index_families(self.evolution_catalogue)
        self._checkpoints_by_id = {
            str(checkpoint["id"]): checkpoint
            for checkpoint in self.progression["checkpoints"]
        }
        self._checkpoints_by_order = {
            int(checkpoint["order"]): checkpoint
            for checkpoint in self.progression["checkpoints"]
        }
        self._validate()

    @staticmethod
    def _index_level_moves(data: Mapping[str, Any]) -> dict[str, list[tuple[int, str]]]:
        result: dict[str, list[tuple[int, str]]] = {}
        for move in data["moves"]:
            move_id = str(move["move_id"])
            for access in move.get("level_up_access", []):
                species_id = to_id(str(access["species"]))
                for level in access["levels"]:
                    result.setdefault(species_id, []).append((int(level), move_id))
        for moves in result.values():
            moves.sort(key=lambda item: (item[0], item[1]))
        return result

    @staticmethod
    def _index_compatibility(data: Mapping[str, Any]) -> dict[str, dict[str, set[str]]]:
        result: dict[str, dict[str, set[str]]] = {}
        for species in data["species"]:
            methods: dict[str, set[str]] = {}
            for method in ("tm", "hm", "tutor"):
                methods[method] = {
                    str(move["move_id"]) for move in species.get(method, [])
                }
            result[str(species["species_id"])] = methods
        return result

    @staticmethod
    def _index_evolution_edges(data: Mapping[str, Any]) -> dict[str, list[Mapping[str, Any]]]:
        result: dict[str, list[Mapping[str, Any]]] = {}
        for edge in data["edges"]:
            result.setdefault(str(edge["source_species_id"]), []).append(edge)
        return result

    def _family_node(self, species: str) -> str:
        """Collapse forms onto their base species (Zigzagoon-Galar -> zigzagoon).

        Regional suffixes always go. Another suffix after the first hyphen is a
        form only when the part before it is itself a documented species, so
        Nidoran-F, Ho-Oh and Jangmo-o stay whole.
        """

        name = REGIONAL_FORM_SUFFIX.sub("", str(species))
        base, separator, _ = name.partition("-")
        if separator and to_id(base) in self.species_profiles:
            return _evolution_species_id(base)
        return _evolution_species_id(name)

    def _index_families(self, data: Mapping[str, Any]) -> dict[str, str]:
        parent: dict[str, str] = {}

        def find(node: str) -> str:
            parent.setdefault(node, node)
            while parent[node] != node:
                parent[node] = parent[parent[node]]
                node = parent[node]
            return node

        for edge in data["edges"]:
            left = find(self._family_node(str(edge["source_species"])))
            right = find(self._family_node(str(edge["target_species"])))
            if left != right:
                parent[max(left, right)] = min(left, right)
        return {node: find(node) for node in list(parent)}

    def evolution_family(self, species: str) -> str:
        """Identify the evolutionary family the dupes clause compares.

        Families are the connected parts of the documented evolution graph,
        with regional and other forms merged into their base species. The id is
        the family's alphabetically first member.
        """

        node = self._family_node(species)
        return self._families.get(node, node)

    def _validate(self) -> None:
        checkpoints = self.progression["checkpoints"]
        orders = [int(checkpoint["order"]) for checkpoint in checkpoints]
        if orders != list(range(1, 28)):
            raise ValueError("verified progression must contain ordered fights 1 through 27")
        source_ids: set[str] = set()
        for source in self.progression["acquisition_sources"]:
            source_id = str(source["id"])
            if source_id in source_ids:
                raise ValueError(f"duplicate acquisition token: {source_id}")
            source_ids.add(source_id)
            outcomes = source.get("outcomes", [])
            if not outcomes:
                raise ValueError(f"acquisition token has no outcomes: {source_id}")
            legal_ability_slots = tuple(
                str(slot)
                for slot in source.get("legal_ability_slots", DEFAULT_LEGAL_ABILITY_SLOTS)
            )
            unknown_slots = set(legal_ability_slots) - KNOWN_LEGAL_ABILITY_SLOTS
            if not legal_ability_slots or unknown_slots:
                raise ValueError(
                    f"invalid legal ability slots for {source_id}: "
                    f"{', '.join(sorted(unknown_slots)) or 'none'}"
                )
            distinct = {to_id(str(outcome["species"])) for outcome in outcomes}
            if len(distinct) != len(outcomes):
                raise ValueError(f"acquisition token repeats a species outcome: {source_id}")
            for outcome in outcomes:
                species = str(outcome["species"])
                ability_id = _evolution_species_id(species)
                documented_id = _document_species_id(species)
                if ability_id not in self.abilities:
                    raise ValueError(f"no documented abilities for encounter outcome {species}")
                if not self.species_profiles[ability_id].get("types"):
                    raise ValueError(f"no documented types for encounter outcome {species}")
                if not any(
                    slot in self.abilities[ability_id] for slot in legal_ability_slots
                ):
                    raise ValueError(
                        f"no legal ability slot for encounter outcome {species} in {source_id}"
                    )
                if documented_id not in self.level_moves:
                    raise ValueError(f"no documented level-up moves for encounter outcome {species}")
                catch_levels = outcome.get("catch_levels")
                if catch_levels is not None and (
                    not catch_levels or any(int(level) < 1 for level in catch_levels)
                ):
                    raise ValueError(f"invalid catch levels for {species} in {source_id}")

    def checkpoint_state(self, checkpoint: int | str) -> CheckpointState:
        if isinstance(checkpoint, int):
            raw = self._checkpoints_by_order.get(checkpoint)
        else:
            raw = self._checkpoints_by_id.get(checkpoint)
        if raw is None:
            raise KeyError(f"unknown checkpoint: {checkpoint}")

        order = int(raw["order"])
        sources = tuple(
            source
            for source in self.progression["acquisition_sources"]
            if any(int(outcome["available_after_fight"]) < order for outcome in source["outcomes"])
        )
        resources = tuple(
            resource
            for resource in self.progression["resources"]
            if int(resource["available_after_fight"]) < order
        )
        previous_locations = {
            str(checkpoint_row["location"])
            for checkpoint_row in self.progression["checkpoints"]
            if int(checkpoint_row["order"]) <= order
        }
        source_locations = {str(source["location"]) for source in sources}
        available_move_resources = frozenset(
            to_id(str(resource["name"]))
            for resource in resources
            if resource["category"] == "move_access"
        )
        return CheckpointState(
            order=order,
            checkpoint_id=str(raw["id"]),
            location=str(raw["location"]),
            trainer=str(raw["trainer"]),
            level_cap=int(raw["ordinary_level_cap"]),
            boss=bool(raw["boss"]),
            optional=bool(raw["optional"]),
            gauntlet_id=raw.get("gauntlet_id"),
            acquisition_sources=sources,
            resources=resources,
            accessible_locations=frozenset(previous_locations | source_locations),
            available_move_resources=available_move_resources,
            available_evolution_items=frozenset(
                str(resource["name"])
                for resource in resources
                if resource["category"] == "evolution_item"
            ),
            available_held_items=frozenset(
                str(resource["name"])
                for resource in resources
                if resource["category"] == "held_item"
            ),
        )

    def legal_outcomes(
        self,
        source: Mapping[str, Any],
        checkpoint: CheckpointState,
    ) -> tuple[str, ...]:
        return tuple(
            str(outcome["species"])
            for outcome in source["outcomes"]
            if int(outcome["available_after_fight"]) < checkpoint.order
        )

    def _lineage_species_ids(self, starting_species: str) -> set[str]:
        start = _evolution_species_id(starting_species)
        result: set[str] = set()
        pending = [start]
        while pending:
            species_id = pending.pop()
            if species_id in result:
                continue
            result.add(species_id)
            pending.extend(
                str(edge["target_species_id"])
                for edge in self.evolution_edges.get(species_id, [])
            )
        return result

    def _resolver_moves(self, starting_species: str, checkpoint: CheckpointState) -> frozenset[str]:
        lineage = self._lineage_species_ids(starting_species)
        moves = {
            move_id
            for species_id in lineage
            for level, move_id in self.level_moves.get(species_id, [])
            if level <= checkpoint.level_cap
        }
        for species_id in lineage:
            methods = self.compatibility.get(species_id, {})
            compatible = set().union(*methods.values()) if methods else set()
            moves.update(compatible & checkpoint.available_move_resources)
        return frozenset(moves)

    def _evolution_outcomes(
        self,
        starting_species: str,
        checkpoint: CheckpointState,
    ) -> list[dict[str, Any]]:
        resolver_start = starting_species
        aliased_id = _evolution_species_id(starting_species)
        if aliased_id != to_id(starting_species):
            resolver_start = aliased_id
        outcomes = resolve_earliest_legal_forms(
            resolver_start,
            EvolutionState(
                level_cap=checkpoint.level_cap,
                available_items=checkpoint.available_evolution_items,
                available_moves=self._resolver_moves(starting_species, checkpoint),
                accessible_locations=checkpoint.accessible_locations,
            ),
            self.evolution_catalogue,
        )
        if aliased_id != to_id(starting_species):
            for outcome in outcomes:
                if not outcome["path"]:
                    outcome["species"] = starting_species
        return outcomes

    def _stat_branches(
        self, outcomes: Sequence[dict[str, Any]], nature: str, ivs: Mapping[str, int],
    ) -> list[dict[str, Any]]:
        """The outcomes whose stat-conditional evolutions this catch's stats allow (Tyrogue: Hitmonlee
        if Attack > Defense at level 20, Hitmonchan if lower, Hitmontop if equal); outcomes without
        such an evolution are kept. An unknown stat condition is an error, not a guess."""

        attack_percent, defense_percent = NATURE_ATTACK_DEFENSE.get(nature, (100, 100))
        kept = []
        for outcome in outcomes:
            allowed = True
            for edge in outcome["path"]:
                condition = _stat_condition(edge)
                if condition is None:
                    continue
                if condition not in STAT_CONDITIONS:
                    raise ValueError(f"unknown stat condition {condition!r} on {edge.get('edge_id')}")
                base = self.species_profiles[_evolution_species_id(str(edge["source_species"]))]["base_stats"]
                level = int(edge["requirements"]["minimum_level"])
                attack = stat_value(int(base["atk"]), ivs["atk"], level, attack_percent)
                defense = stat_value(int(base["def"]), ivs["def"], level, defense_percent)
                allowed = allowed and STAT_CONDITIONS[condition](attack, defense)
            if allowed:
                kept.append(outcome)
        if not kept:
            raise LookupError("no evolution outcome fits the catch's stats")
        return kept

    @staticmethod
    def _choose_current_form(
        outcomes: Sequence[dict[str, Any]],
        rng: random.Random,
    ) -> dict[str, Any]:
        # Several branch histories can lead to the same current battle form.
        # Give current forms equal weight first, then histories within a form.
        grouped: dict[str, list[dict[str, Any]]] = {}
        for outcome in outcomes:
            grouped.setdefault(to_id(str(outcome["species"])), []).append(outcome)
        species_id = rng.choice(sorted(grouped))
        return rng.choice(grouped[species_id])

    def _ability_slots(self, species: str) -> Mapping[str, str]:
        species_id = _evolution_species_id(species)
        try:
            return self.abilities[species_id]
        except KeyError as error:
            raise LookupError(f"no documented ability profile for {species}") from error

    def _species_types(self, species: str) -> tuple[str, ...]:
        species_id = _evolution_species_id(species)
        try:
            return tuple(str(value) for value in self.species_profiles[species_id]["types"])
        except KeyError as error:
            raise LookupError(f"no documented type profile for {species}") from error

    def _level_moves_for(self, species: str) -> list[tuple[int, str]]:
        return self.level_moves.get(_document_species_id(species), [])

    @staticmethod
    def _evolution_boundary(edge: Mapping[str, Any], source_moves: Sequence[tuple[int, str]]) -> int:
        requirements = edge["requirements"]
        minimum = requirements.get("minimum_level")
        if minimum is not None:
            return int(minimum)
        known_move = requirements.get("known_move")
        if known_move:
            known_id = to_id(str(known_move))
            levels = [level for level, move_id in source_moves if move_id == known_id]
            if levels:
                return min(levels)
        # Item/location/environment evolutions occur immediately under the
        # accepted baseline. Level-1 moves remain retained below.
        return 1

    def _legal_level_move_ids(
        self,
        starting_species: str,
        outcome: Mapping[str, Any],
        level_cap: int,
    ) -> set[str]:
        path = list(outcome["path"])
        if not path:
            return {
                move_id
                for level, move_id in self._level_moves_for(starting_species)
                if level <= level_cap
            }

        result: set[str] = set()
        entry_level = 0
        for edge in path:
            source = str(edge["source_species"])
            source_moves = self._level_moves_for(source)
            exit_level = min(level_cap, self._evolution_boundary(edge, source_moves))
            result.update(
                move_id
                for level, move_id in source_moves
                if level == 1 or entry_level < level <= exit_level
            )
            entry_level = exit_level
        final_species = str(outcome["species"])
        result.update(
            move_id
            for level, move_id in self._level_moves_for(final_species)
            if entry_level < level <= level_cap
        )
        return result

    # -- Catch levels and Heart Scales ------------------------------
    #
    # A caught Pokemon knows the moves of its catch level and learns every
    # level-up move from there on (keeping any four). A move it never had, or
    # forgot, comes back only through the move relearner, one Heart Scale per
    # move (a relearner at every Pokemon Center). Each fight is planned on its
    # own, so every fight may spend the Heart Scales picked up by then
    # again: on relearned moves, or on a move an evolution needs (Yanma caught
    # at level 5 no longer knows Ancient Power).

    def catch_levels(self, source: Mapping[str, Any], species: str) -> tuple[int, ...]:
        """The levels `species` is met at in this acquisition source (the audit's encounter tables)."""

        for outcome in source["outcomes"]:
            if to_id(str(outcome["species"])) == to_id(species):
                levels = outcome.get("catch_levels")
                if not levels:
                    raise LookupError(f"no catch levels for {species} in {source['id']}")
                return tuple(int(level) for level in levels)
        raise LookupError(f"{species} is not an outcome of {source['id']}")

    def catch_moves(self, species: str, catch_level: int) -> tuple[str, ...]:
        """The moves a Pokemon met at `catch_level` knows, as the game fills a new moveset.

        Every level-up move up to that level in learnset order; a known move is
        skipped and a fifth pushes out the oldest, so the last four remain.
        """

        known: list[str] = []
        for level, move_id in self.ordered_learnsets.get(_document_species_id(species), []):
            if level > catch_level:
                break
            if move_id in known:
                continue
            if len(known) == 4:
                known.pop(0)
            known.append(move_id)
        return tuple(known)

    @staticmethod
    def heart_scales(checkpoint: CheckpointState) -> int:
        """Heart Scales picked up before this fight (each relearns one move)."""

        return sum(1 for resource in checkpoint.resources if str(resource["name"]) == HEART_SCALE)

    @staticmethod
    def rare_candy_available(checkpoint: CheckpointState) -> bool:
        """Whether the single pre-Brawly Rare Candy (Route 110, behind the
        optional Camper Gavi fight) has been unlocked at this checkpoint. It is
        `category: "excluded"` in progression_to_brawly.json, not "consumable",
        since the sampler does not model it (`"rare_candy_overleveling": false`).

        Here rather than in `team_composition_search` (where it started) so the
        fight planner's drivers need no PyTorch."""

        return any(str(resource["name"]) == RARE_CANDY for resource in checkpoint.resources)

    def _evolution_schedule(
        self,
        starting_species: str,
        outcome: Mapping[str, Any],
        level: int,
        catch_level: int,
        machine_moves: frozenset[str],
        known_moves: Sequence[str] | None = None,
    ) -> tuple[list[tuple[Mapping[str, Any], int, int]], bool]:
        """When each evolution on the path happens, and the Heart Scales it needs.

        Returns ((edge, evolution level, scales), ...) for the walkable start of
        the path and whether the whole path is walkable by `level`. A level
        evolution happens at its level, or at the first level-up after the
        catch; a move evolution at the level-up after the move is known: from
        the catch, a TM, its own level-up, or a Heart Scale (relearned right
        after the catch, one scale); other evolutions at once.

        `known_moves` replaces the moves the game gives at `catch_level`: a real
        Pokemon's current moves at its current level (`team_composition.real_box`).
        """

        caught_with = self.catch_moves(starting_species, catch_level) if known_moves is None else known_moves
        known = set(caught_with) | set(machine_moves)
        entry, inclusive = catch_level, False
        schedule: list[tuple[Mapping[str, Any], int, int]] = []

        def learns(moves: Sequence[tuple[int, str]], low: int, high: int, first: bool) -> set[str]:
            return {move_id for lv, move_id in moves if (low < lv or (first and lv == low)) and lv <= high}

        for edge in outcome["path"]:
            source_moves = self._level_moves_for(str(edge["source_species"]))
            requirements = edge["requirements"]
            minimum = requirements.get("minimum_level")
            required_move = requirements.get("known_move")
            scales = 0
            if required_move:
                move_id = to_id(str(required_move))
                learned = [
                    lv for lv, candidate in source_moves
                    if candidate == move_id and (entry < lv or (inclusive and lv == entry)) and lv <= level
                ]
                if move_id in known:
                    when = entry + 1
                elif learned:
                    when = max(min(learned), entry + 1)
                elif any(candidate == move_id and lv <= entry for lv, candidate in source_moves):
                    when, scales = entry + 1, 1
                else:
                    return schedule, False
                if minimum is not None:
                    when = max(when, int(minimum))
            elif minimum is not None:
                when = max(int(minimum), entry + 1)
            else:
                when = entry
            if when > level:
                return schedule, False
            known |= learns(source_moves, entry, when, inclusive)
            if scales:
                known.add(to_id(str(required_move)))
            schedule.append((edge, when, scales))
            entry, inclusive = when, True
        return schedule, True

    def evolution_options(
        self,
        starting_species: str,
        outcome: Mapping[str, Any],
        checkpoint: CheckpointState,
        catch_level: int,
        known_moves: Sequence[str] | None = None,
    ) -> list[dict[str, Any]]:
        """The forms a resolver outcome allows for a Pokemon caught at `catch_level`.

        First the form it reaches for free (the path cut before the first
        evolution that needs a Heart Scale or cannot happen), then, when the
        whole path needs scales, the full outcome: {"outcome", "scales"}.
        """

        machine = frozenset(self._legal_machine_tutor_move_ids(starting_species, outcome, checkpoint))
        schedule, complete = self._evolution_schedule(
            starting_species, outcome, checkpoint.level_cap, catch_level, machine, known_moves
        )
        path = list(outcome["path"])
        free = next((index for index, (_, _, scales) in enumerate(schedule) if scales), len(schedule))
        if free == len(path):
            return [{"outcome": dict(outcome), "scales": 0}]
        cut = path[free]
        options = [{
            "outcome": {
                "species": str(cut["source_species"]) if free else str(starting_species),
                "path": path[:free],
                "pending_target": str(cut["target_species"]),
                "unmet": ["Heart Scale" if free < len(schedule) else "cannot evolve by this level"],
            },
            "scales": 0,
        }]
        if complete:
            options.append({"outcome": dict(outcome), "scales": sum(scales for _, _, scales in schedule)})
        return options

    def move_pools(
        self,
        starting_species: str,
        outcome: Mapping[str, Any],
        checkpoint: CheckpointState,
        catch_level: int,
        known_moves: Sequence[str] | None = None,
    ) -> tuple[frozenset[str], frozenset[str]]:
        """(legal, relearn) for a Pokemon caught at `catch_level`, at the checkpoint's level.

        `legal`: its catch moves, every level-up move from the catch on along
        the evolution path (an evolved form learns its moves at the evolution
        level too; Kadabra's Confusion at 16), a move an evolution needed, and
        the compatible TMs/HMs/tutors available by then. `relearn`: the further
        moves of its current form's learnset up to its level, one Heart Scale
        each. The outcome must be walkable (`evolution_options`). `known_moves`
        as in `_evolution_schedule`: the moves known at `catch_level` in place
        of the game's catch moves.
        """

        level = checkpoint.level_cap
        machine = frozenset(self._legal_machine_tutor_move_ids(starting_species, outcome, checkpoint))
        schedule, complete = self._evolution_schedule(
            starting_species, outcome, level, catch_level, machine, known_moves
        )
        if not complete:
            raise ValueError(f"{outcome['species']} is not reachable from {starting_species} "
                             f"caught at {catch_level} by level {level}")
        legal = set(self.catch_moves(starting_species, catch_level) if known_moves is None else known_moves)
        entry, inclusive = catch_level, False
        for edge, when, scales in schedule:
            legal.update(
                move_id for lv, move_id in self._level_moves_for(str(edge["source_species"]))
                if (entry < lv or (inclusive and lv == entry)) and lv <= when
            )
            if scales:
                legal.add(to_id(str(edge["requirements"]["known_move"])))
            entry, inclusive = when, True
        final_moves = self._level_moves_for(str(outcome["species"]))
        legal.update(
            move_id for lv, move_id in final_moves
            if (entry < lv or (inclusive and lv == entry)) and lv <= level
        )
        legal |= machine
        relearn = {move_id for lv, move_id in final_moves if lv <= level} - legal
        return frozenset(legal), frozenset(relearn)

    def default_moves(
        self,
        starting_species: str,
        outcome: Mapping[str, Any],
        checkpoint: CheckpointState,
        catch_level: int,
    ) -> tuple[str, ...]:
        """The four moves a Pokemon caught at `catch_level` knows at the checkpoint's level when the player
        never manages its moves (the baseline): its catch moves, then every level-up move along its
        evolution path in learnset order, a fifth pushing out the oldest, as `catch_moves` fills a moveset.
        A move an evolution needs is learned right before that evolution (a TM or a Heart Scale); no other
        TM or relearned move. Same evolution timing as `move_pools`."""

        level = checkpoint.level_cap
        machine = frozenset(self._legal_machine_tutor_move_ids(starting_species, outcome, checkpoint))
        schedule, complete = self._evolution_schedule(starting_species, outcome, level, catch_level, machine)
        if not complete:
            raise ValueError(f"{outcome['species']} is not reachable from {starting_species} "
                             f"caught at {catch_level} by level {level}")
        known = list(self.catch_moves(starting_species, catch_level))

        def learn(move_id: str) -> None:
            if move_id in known:
                return
            if len(known) == 4:
                known.pop(0)
            known.append(move_id)

        def ordered(species: str) -> list[tuple[int, str]]:
            return self.ordered_learnsets.get(_document_species_id(species), [])

        entry, inclusive = catch_level, False
        for edge, when, _ in schedule:
            for lv, move_id in ordered(str(edge["source_species"])):
                if (entry < lv or (inclusive and lv == entry)) and lv <= when:
                    learn(move_id)
            required = edge["requirements"].get("known_move")
            if required:
                learn(to_id(str(required)))
            entry, inclusive = when, True
        for lv, move_id in ordered(str(outcome["species"])):
            if (entry < lv or (inclusive and lv == entry)) and lv <= level:
                learn(move_id)
        return tuple(known)

    def base_stat_total(self, species: str) -> int:
        """The species' base stat total (the documented base stats)."""

        return sum(int(value) for value in self.species_profiles[_evolution_species_id(species)]["base_stats"].values())

    def _legal_machine_tutor_move_ids(
        self,
        starting_species: str,
        outcome: Mapping[str, Any],
        checkpoint: CheckpointState,
    ) -> set[str]:
        history = [starting_species]
        history.extend(str(edge["target_species"]) for edge in outcome["path"])
        legal: set[str] = set()
        for species in history:
            methods = self.compatibility.get(_evolution_species_id(species), {})
            for method_moves in methods.values():
                legal.update(method_moves & checkpoint.available_move_resources)
        return legal

    @staticmethod
    def _prototype_move_score(
        move: Mapping[str, Any],
        move_type: str,
        species_types: Sequence[str],
        chosen_attack_types: set[str],
    ) -> float:
        score = candidate_priority(move)
        if move.get("category") in {"Physical", "Special"}:
            if move_type in species_types:
                score += 0.5 * float(move.get("immediate_safe") or 0)
            if move_type not in chosen_attack_types:
                score += MOVE_DIVERSITY_BONUS
        return score

    def _moves_for(
        self,
        starting_species: str,
        outcome: Mapping[str, Any],
        checkpoint: CheckpointState,
        species_types: Sequence[str],
        ivs: Mapping[str, int],
        rng: random.Random,
        excluded_move_ids: frozenset[str] = frozenset(),
        catch_level: int | None = None,
    ) -> tuple[
        tuple[str, ...],
        tuple[str, ...],
        tuple[str, ...],
        tuple[str, ...],
        tuple[str, ...],
    ]:
        if catch_level is not None:
            legal_ids = set(self.move_pools(starting_species, outcome, checkpoint, catch_level)[0])
        else:
            legal_ids = self._legal_level_move_ids(starting_species, outcome, checkpoint.level_cap)
            legal_ids.update(
                self._legal_machine_tutor_move_ids(starting_species, outcome, checkpoint)
            )
        # A single-use TM/HM already claimed by another party member during
        # reconciliation is no longer a legal candidate for this member.
        legal_ids -= excluded_move_ids
        missing = sorted(move_id for move_id in legal_ids if move_id not in self.move_ranking)
        if missing:
            raise LookupError(f"legal moves missing from ranking: {', '.join(missing)}")
        legal_records = []
        for move_id in sorted(legal_ids):
            move = self.move_ranking[move_id]
            adjustment = PROTOTYPE_MOVE_PRIORITY_ADJUSTMENTS.get(move_id)
            if adjustment is not None:
                move = dict(move) | {"search_priority_adjustment": adjustment}
            legal_records.append(move)
        candidates = build_candidate_pool(legal_records)
        candidate_ids = [str(move["move_id"]) for move in candidates]
        if len(candidate_ids) < 4:
            remaining = sorted(
                legal_records,
                key=lambda move: (-float(move.get("general_score") or 0), str(move["move_id"])),
            )
            for move in remaining:
                move_id = str(move["move_id"])
                if move_id not in candidate_ids:
                    candidate_ids.append(move_id)
                    candidates.append(move)

        available = list(candidates)
        chosen: list[Mapping[str, Any]] = []
        chosen_attack_types: set[str] = set()
        while available and len(chosen) < 4:
            scores: list[float] = []
            for move in available:
                move_id = str(move["move_id"])
                move_type = (
                    hidden_power_type(ivs)
                    if move_id == "hiddenpower"
                    else str(move.get("type") or "Normal")
                )
                scores.append(
                    self._prototype_move_score(
                        move,
                        move_type,
                        species_types,
                        chosen_attack_types,
                    )
                )
            if rng.random() < MOVE_EXPLORATION_RATE:
                selected = rng.choice(available)
            else:
                selected = _softmax_choice(
                    available,
                    scores,
                    rng,
                    MOVE_SOFTMAX_TEMPERATURE,
                )
            chosen.append(selected)
            selected_id = str(selected["move_id"])
            if selected.get("category") in {"Physical", "Special"}:
                chosen_attack_types.add(
                    hidden_power_type(ivs)
                    if selected_id == "hiddenpower"
                    else str(selected.get("type") or "Normal")
                )
            available.remove(selected)

        chosen_ids = tuple(str(move["move_id"]) for move in chosen)
        chosen_names = tuple(str(self.move_ranking[move_id]["move_name"]) for move_id in chosen_ids)
        chosen_types = tuple(
            hidden_power_type(ivs)
            if move_id == "hiddenpower"
            else str(self.move_ranking[move_id].get("type") or "Normal")
            for move_id in chosen_ids
        )
        return (
            tuple(sorted(legal_ids)),
            tuple(candidate_ids),
            chosen_ids,
            chosen_types,
            chosen_names,
        )

    def _build_member(
        self,
        source: Mapping[str, Any],
        encountered_species: str,
        checkpoint: CheckpointState,
        rng: random.Random,
        forced_ability_slot: str | None = None,
        identity_rng: random.Random | None = None,
        catch_level: int | None = None,
    ) -> SampledPokemon:
        """One caught Pokemon at the checkpoint. `identity_rng`, when given,
        draws what the catch fixes (ability slot, nature, IVs) apart from the
        level-dependent draws (current form, moves) that `rng` makes, so the
        same catch keeps them at every later checkpoint (`sample_run_box`).

        With `catch_level` the moves follow the catch (`move_pools`) and the
        form is the one reached without a Heart Scale (`evolution_options`;
        the box planner offers the scaled form as a variant)."""

        identity = identity_rng or rng
        start_slots = self._ability_slots(encountered_species)
        legal_slots = tuple(
            str(slot)
            for slot in source.get("legal_ability_slots", DEFAULT_LEGAL_ABILITY_SLOTS)
            if str(slot) in start_slots
        )
        if not legal_slots:
            raise LookupError(
                f"no legal ability slot for {encountered_species} from {source['id']}"
            )
        if forced_ability_slot is not None and forced_ability_slot not in legal_slots:
            raise ValueError(
                f"{forced_ability_slot!r} is not a legal ability slot for "
                f"{encountered_species} from {source['id']}"
            )
        outcomes = self._evolution_outcomes(encountered_species, checkpoint)
        if identity_rng is not None and _has_stat_condition(outcomes):
            # A run box's catch evolves by its own stats (Tyrogue: Attack against Defense at
            # level 20). Read the nature and IVs its identity stream is about to draw
            # from a copy, so every draw stays where it was.
            peek = random.Random()
            peek.setstate(identity_rng.getstate())
            _, peek_nature, peek_ivs = _draw_identity(peek, legal_slots, forced_ability_slot)
            outcomes = self._stat_branches(outcomes, peek_nature, peek_ivs)
        outcome = self._choose_current_form(outcomes, rng)
        if catch_level is not None:
            outcome = self.evolution_options(encountered_species, outcome, checkpoint, catch_level)[0]["outcome"]
        acquired_slot, nature, ivs = _draw_identity(identity, legal_slots, forced_ability_slot)
        final_slots = self._ability_slots(str(outcome["species"]))
        if acquired_slot in final_slots:
            ability_slot = acquired_slot
        elif "1" in final_slots:
            ability_slot = "1"
        else:
            ability_slot = sorted(final_slots)[0]
        ability = final_slots[ability_slot]
        species = str(outcome["species"])
        species_types = self._species_types(species)
        legal_moves, candidate_moves, move_ids, move_types, moves = self._moves_for(
            encountered_species,
            outcome,
            checkpoint,
            species_types,
            ivs,
            rng,
            catch_level=catch_level,
        )
        if not moves:
            raise LookupError(f"no legal moves for {outcome['species']} at fight {checkpoint.order}")
        relearn: tuple[str, ...] = ()
        if catch_level is not None:
            relearn = tuple(sorted(self.move_pools(encountered_species, outcome, checkpoint, catch_level)[1]))
        return SampledPokemon(
            acquisition_token=str(source["id"]),
            met_location=str(source["location"]),
            encountered_species=encountered_species,
            species=species,
            types=species_types,
            level=checkpoint.level_cap,
            ability_slot=ability_slot,
            ability=ability,
            nature=nature,
            ivs=ivs,
            evs={stat: 0 for stat in STATS},
            held_item=None,
            legal_move_ids=legal_moves,
            candidate_move_ids=candidate_moves,
            move_ids=move_ids,
            move_types=move_types,
            moves=moves,
            evolution_path=tuple(outcome["path"]),
            pending_evolution=outcome.get("pending_target"),
            catch_level=catch_level,
            relearn_move_ids=relearn,
        )

    def sample_roster(
        self,
        checkpoint: int | str | CheckpointState,
        rng: random.Random,
        forced_outcomes: Mapping[str, str] | None = None,
        forced_ability_slots: Mapping[str, str] | None = None,
        *,
        dupes_clause: bool = False,
    ) -> tuple[SampledPokemon, ...]:
        """Sample one Pokemon per acquisition token, in progression order.

        With `dupes_clause`, an encounter never repeats an evolutionary family
        already caught (`evolution_family`). A draw that would is redrawn among
        the token's outcomes from new families, which is the same as drawing
        uniformly among those outcomes; a token whose outcomes are all dupes
        yields no Pokemon. Forced outcomes claim their families first. A box
        that draws no dupe is the box the same seed gives without the clause.
        """

        state = checkpoint if isinstance(checkpoint, CheckpointState) else self.checkpoint_state(checkpoint)
        forced = dict(forced_outcomes or {})
        forced_slots = dict(forced_ability_slots or {})
        available_ids = {str(source["id"]) for source in state.acquisition_sources}
        unknown = set(forced) - available_ids
        if unknown:
            raise ValueError(f"forced acquisition tokens are unavailable: {', '.join(sorted(unknown))}")
        unknown_slots = set(forced_slots) - available_ids
        if unknown_slots:
            raise ValueError(
                f"forced ability slot tokens are unavailable: {', '.join(sorted(unknown_slots))}"
            )
        caught: set[str] = set()
        if dupes_clause:
            claimed: dict[str, str] = {}
            for token, requested in forced.items():
                family = self.evolution_family(requested)
                if family in claimed:
                    raise ValueError(
                        f"forced outcomes {claimed[family]} and {token} repeat the "
                        f"{family} family under the dupes clause"
                    )
                claimed[family] = token
            caught.update(claimed)

        roster: list[SampledPokemon] = []
        for source in state.acquisition_sources:
            token = str(source["id"])
            outcomes = self.legal_outcomes(source, state)
            requested = forced.get(token)
            if requested is None:
                species = rng.choice(outcomes)
                if dupes_clause and self.evolution_family(species) in caught:
                    fresh = tuple(
                        outcome for outcome in outcomes
                        if self.evolution_family(outcome) not in caught
                    )
                    if not fresh:
                        continue
                    species = rng.choice(fresh)
            else:
                matches = [species for species in outcomes if to_id(species) == to_id(requested)]
                if not matches:
                    raise ValueError(
                        f"{requested} is not a legal outcome of {token} at fight {state.order}"
                    )
                species = matches[0]
            if dupes_clause:
                caught.add(self.evolution_family(species))
            roster.append(
                self._build_member(source, species, state, rng, forced_slots.get(token))
            )
        return tuple(roster)

    @staticmethod
    def first_outcomes(source: Mapping[str, Any]) -> tuple[str, ...]:
        """The outcomes of an acquisition token when it first becomes available.

        An area's encounter is taken as soon as the area is reached (the run's
        catch rule), so outcomes the audit sheet unlocks later (a
        rod, a new part of the route) never apply to that token's catch.
        """

        first = min(int(outcome["available_after_fight"]) for outcome in source["outcomes"])
        return tuple(
            str(outcome["species"])
            for outcome in source["outcomes"]
            if int(outcome["available_after_fight"]) == first
        )

    def sample_run_box(
        self,
        checkpoint: int | str | CheckpointState,
        run_seed: int,
        *,
        dupes_clause: bool = True,
    ) -> tuple[SampledPokemon, ...]:
        """The box one run holds at a checkpoint: the same catches at every fight.

        `sample_roster` draws all tokens from one random stream, so a box at
        fight 13 and the same seed's box at fight 19 differ in members that
        both could hold (the stream shifts with every level-dependent draw).
        Here each token has its own streams derived from (run_seed, token):
        one for the species, one for what the catch fixes (ability slot,
        nature, IVs), and one for the level-dependent draws (its evolution
        branch first, then the sampled moves). Tokens are taken in progression
        order and each draws among its first outcomes (`first_outcomes`), so
        the box at fight K is exactly the first tokens of the box at any later
        fight, with the same species, nature, IVs and ability slot, evolved
        and moved to the later level. The dupes clause works as in
        `sample_roster`: a dupe is redrawn among the token's new families, and
        a token with none yields nothing.

        The catch level is drawn uniformly among the levels the species is met
        at there (`catch_levels`, its own stream, so the other draws stay
        the same), and decides the member's moves and free form.
        """

        state = checkpoint if isinstance(checkpoint, CheckpointState) else self.checkpoint_state(checkpoint)
        caught: set[str] = set()
        roster: list[SampledPokemon] = []
        for source in state.acquisition_sources:
            token = str(source["id"])
            outcomes = self.first_outcomes(source)
            species_rng = random.Random(f"{run_seed}:{token}:species")
            species = species_rng.choice(outcomes)
            if dupes_clause and self.evolution_family(species) in caught:
                fresh = tuple(
                    outcome for outcome in outcomes
                    if self.evolution_family(outcome) not in caught
                )
                if not fresh:
                    continue
                species = species_rng.choice(fresh)
            if dupes_clause:
                caught.add(self.evolution_family(species))
            # The branch is drawn before any move, so it never depends on the
            # checkpoint's move pool.
            catch_level = random.Random(f"{run_seed}:{token}:catch-level").choice(
                self.catch_levels(source, species)
            )
            roster.append(self._build_member(
                source, species, state,
                random.Random(f"{run_seed}:{token}:level"),
                identity_rng=random.Random(f"{run_seed}:{token}:identity"),
                catch_level=catch_level,
            ))
        return tuple(roster)

    @staticmethod
    def _item_inventory(checkpoint: CheckpointState) -> Counter[str]:
        inventory: Counter[str] = Counter()
        for resource in checkpoint.resources:
            if resource["category"] not in {"held_item", "consumable"}:
                continue
            name = str(resource["name"])
            if resource["category"] == "consumable":
                # Run & Bun berry bushes supply at least 50 berries. That is
                # effectively unlimited for a six-Pokemon battle party.
                inventory[name] = math.inf
            else:
                inventory[name] += int(resource.get("quantity", 1))
        return inventory

    @staticmethod
    def _single_use_move_inventory(checkpoint: CheckpointState) -> Counter[str]:
        """Count checkpoint-legal TM/HM moves, each consumed by one use.

        Move Tutor moves are excluded: Run & Bun tutors are unlimited-use
        (paid, not consumed), unlike TMs/HMs which are single physical items
        (`reference/Mechanic Changes.txt`: "TMs are consumed on use.").
        """

        inventory: Counter[str] = Counter()
        for resource in checkpoint.resources:
            if resource["category"] != "move_access":
                continue
            if resource.get("method") not in {"tm", "hm"}:
                continue
            inventory[to_id(str(resource["name"]))] += 1
        return inventory

    @staticmethod
    def _outcome_from_member(member: SampledPokemon) -> dict[str, Any]:
        return {
            "species": member.species,
            "path": list(member.evolution_path),
            "pending_target": member.pending_evolution,
        }

    def _rebuild_moves(
        self,
        member: SampledPokemon,
        checkpoint: CheckpointState,
        excluded_move_ids: frozenset[str],
        rng: random.Random,
    ) -> SampledPokemon:
        legal_moves, candidate_moves, move_ids, move_types, moves = self._moves_for(
            member.encountered_species,
            self._outcome_from_member(member),
            checkpoint,
            member.types,
            member.ivs,
            rng,
            excluded_move_ids=excluded_move_ids,
            catch_level=member.catch_level,
        )
        if not moves:
            raise LookupError(
                f"no legal moves remain for {member.species} at fight {checkpoint.order} "
                f"after single-use resources already claimed by teammates were excluded: "
                f"{', '.join(sorted(excluded_move_ids))}"
            )
        return replace(
            member,
            legal_move_ids=legal_moves,
            candidate_move_ids=candidate_moves,
            move_ids=move_ids,
            move_types=move_types,
            moves=moves,
        )

    def reconcile_single_use_moves(
        self,
        team: SampledTeam,
        *,
        seed: int | None = None,
    ) -> SampledTeam:
        """Resolve single-use TM/HM moves independently sampled onto >1 party member.

        Movesets are sampled per member with no cross-party bookkeeping, so
        e.g. two party members can each independently "know" Swagger even
        though only one TM37 exists pre-Brawly and it is consumed on use.
        This runs a softmax auction (mirroring `apply_items`'s allocation of
        genuinely scarce held items) to award each single-use move to the one
        member it fits best, and regenerates a replacement moveset for anyone
        who loses the auction. Must run before `apply_items`, since held-item
        suitability (e.g. Silk Scarf) reads the final move_ids/move_types.
        """

        inventory = self._single_use_move_inventory(team.checkpoint)
        if not inventory:
            return team
        rng = random.Random(team.seed + 80_000_000 if seed is None else seed)
        party = list(team.party)
        excluded: dict[int, set[str]] = {index: set() for index in range(len(party))}
        for _ in range(len(inventory) + 1):
            changed = False
            for move_id in sorted(inventory):
                holders = [
                    index for index, member in enumerate(party)
                    if move_id in member.move_ids
                ]
                if len(holders) <= 1:
                    continue
                move_type = (
                    hidden_power_type(party[holders[0]].ivs)
                    if move_id == "hiddenpower"
                    else str(self.move_ranking[move_id].get("type") or "Normal")
                )
                scores = [
                    self._prototype_move_score(
                        self.move_ranking[move_id],
                        move_type,
                        party[index].types,
                        set(),
                    )
                    for index in holders
                ]
                if rng.random() < MOVE_RESOURCE_EXPLORATION_RATE:
                    winner = rng.choice(holders)
                else:
                    winner = _softmax_choice(
                        holders, scores, rng, MOVE_RESOURCE_SOFTMAX_TEMPERATURE
                    )
                for index in holders:
                    if index == winner:
                        continue
                    excluded[index].add(move_id)
                    party[index] = self._rebuild_moves(
                        party[index], team.checkpoint, frozenset(excluded[index]), rng
                    )
                    changed = True
            if not changed:
                break
        return replace(team, party=tuple(party))

    def _opponent_status_threats(
        self,
        opponent_team: Sequence[Mapping[str, Any]],
    ) -> Counter[str]:
        threats: Counter[str] = Counter()
        for opponent in opponent_team:
            for move_name in opponent.get("moves", []):
                move_id = to_id(str(move_name))
                move = self.move_ranking.get(move_id)
                if move is None or move.get("target") in {"self", "allySide", "allies"}:
                    continue
                description = str(move.get("short_description") or "").casefold()
                if "paraly" in description:
                    threats["paralysis"] += 1
                if "poison" in description:
                    threats["poison"] += 1
                if "sleep" in description and move_id != "rest":
                    threats["sleep"] += 1
        return threats

    def _item_suitability(
        self,
        item: str,
        member: SampledPokemon,
        threats: Mapping[str, int],
    ) -> float:
        boosted_type = TYPE_BOOST_ITEMS.get(item)
        if boosted_type is not None:
            matching_damage = [
                float(self.move_ranking[move_id].get("immediate_safe") or 0)
                for move_id, move_type in zip(member.move_ids, member.move_types)
                if move_type == boosted_type
                and self.move_ranking[move_id].get("category") in {"Physical", "Special"}
            ]
            return 0.2 * max(matching_damage, default=0.0)
        status = STATUS_BERRIES.get(item)
        if status is not None:
            score = 12.0 * int(threats.get(status, 0))
            if item == "Chesto Berry" and "rest" in member.move_ids:
                score += 30.0
            return score
        if item == "Oran Berry":
            return 10.0
        return 0.0

    def apply_items(
        self,
        team: SampledTeam,
        opponent_team: Sequence[Mapping[str, Any]] = (),
        *,
        seed: int | None = None,
        suitability_multipliers: Mapping[str, float] | None = None,
    ) -> SampledTeam:
        """Stochastically allocate unique items and unlocked unlimited berries.

        `suitability_multipliers` is an explicit experiment-level preference,
        not a global item-policy change.  A value above one makes an item more
        likely while preserving scarcity, legality, and exploratory choices.
        """

        inventory = self._item_inventory(team.checkpoint)
        threats = self._opponent_status_threats(opponent_team)
        multipliers = dict(suitability_multipliers or {})
        if any(value < 0 for value in multipliers.values()):
            raise ValueError("item suitability multipliers must be non-negative")
        rng = random.Random(team.seed + 70_000_000 if seed is None else seed)
        unassigned = set(range(len(team.party)))
        assignments: dict[int, str] = {}
        while unassigned:
            pairs: list[tuple[int, str]] = []
            scores: list[float] = []
            for item in sorted(inventory):
                if inventory[item] <= 0:
                    continue
                for index in sorted(unassigned):
                    score = self._item_suitability(
                        item,
                        team.party[index],
                        threats,
                    ) * float(multipliers.get(item, 1.0))
                    if score > 0:
                        pairs.append((index, item))
                        scores.append(score)
            if not pairs:
                break
            if rng.random() < ITEM_EXPLORATION_RATE:
                index, item = rng.choice(pairs)
            else:
                index, item = _softmax_choice(
                    pairs,
                    scores,
                    rng,
                    ITEM_SOFTMAX_TEMPERATURE,
                )
            assignments[index] = item
            unassigned.remove(index)
            inventory[item] -= 1

        party = tuple(
            replace(member, held_item=assignments.get(index))
            for index, member in enumerate(team.party)
        )
        return replace(team, party=party)

    def sample_team(
        self,
        checkpoint: int | str,
        *,
        seed: int,
        party_size: int | None = None,
        forced_outcomes: Mapping[str, str] | None = None,
        forced_ability_slots: Mapping[str, str] | None = None,
    ) -> SampledTeam:
        state = self.checkpoint_state(checkpoint)
        maximum = int(self.progression["estimator_rules"]["team_size_limit"])
        requested_size = maximum if party_size is None else party_size
        if requested_size <= 0 or requested_size > maximum:
            raise ValueError(f"party_size must be between 1 and {maximum}")
        rng = random.Random(seed)
        roster = self.sample_roster(state, rng, forced_outcomes, forced_ability_slots)
        size = min(requested_size, len(roster))
        forced_tokens = set((forced_outcomes or {}).keys())
        required = [member for member in roster if member.acquisition_token in forced_tokens]
        if len(required) > size:
            raise ValueError("party_size is smaller than the number of forced acquisition tokens")
        remaining = [member for member in roster if member.acquisition_token not in forced_tokens]
        party = required + rng.sample(remaining, size - len(required))
        rng.shuffle(party)
        return SampledTeam(
            checkpoint=state,
            seed=seed,
            roster=roster,
            party=tuple(party),
        )


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fight", type=int, required=True)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--party-size", type=int)
    parser.add_argument(
        "--force",
        action="append",
        default=[],
        metavar="TOKEN=SPECIES",
        help="Condition a token on one legal species outcome",
    )
    arguments = parser.parse_args()
    forced: dict[str, str] = {}
    for value in arguments.force:
        if "=" not in value:
            parser.error("--force must use TOKEN=SPECIES")
        token, species = value.split("=", 1)
        forced[token.strip()] = species.strip()
    team = LegalTeamSampler().sample_team(
        arguments.fight,
        seed=arguments.seed,
        party_size=arguments.party_size,
        forced_outcomes=forced,
    )
    print(json.dumps(team.to_dict(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
