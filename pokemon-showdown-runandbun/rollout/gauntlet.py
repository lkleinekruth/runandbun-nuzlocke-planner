"""Persistent player state for consecutive no-healing trainer battles."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import TYPE_CHECKING, Any

from rollout.campaign import FightFixture, load_opponent_team
from rollout.import_trainers import DEFAULT_DATABASE


MUSEUM_GAUNTLET_ID = "museum-aqua-1-2"
PROGRESSION_PATH = (
    Path(__file__).resolve().parents[2]
    / "value_estimator"
    / "progression_to_brawly.json"
)

if TYPE_CHECKING:
    from rollout.run_first_ten import BattleResult


def _to_id(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(value).casefold())


@dataclass(frozen=True)
class MoveCarryover:
    id: str
    pp: int

    def to_payload(self) -> dict[str, Any]:
        return {"id": self.id, "pp": self.pp}


@dataclass(frozen=True)
class PokemonCarryover:
    species: str
    hp: int
    maxhp: int
    status: str
    item: str
    moves: tuple[MoveCarryover, ...]

    def to_payload(self) -> dict[str, Any]:
        return {
            "species": self.species,
            "hp": self.hp,
            "maxhp": self.maxhp,
            "status": self.status,
            "item": self.item,
            "moves": [move.to_payload() for move in self.moves],
        }


@dataclass(frozen=True)
class GauntletCarryover:
    """Battle-persistent state listed in the team's original party order."""

    side: str
    pokemon: tuple[PokemonCarryover, ...]

    @property
    def usable_pokemon(self) -> int:
        return sum(member.hp > 0 for member in self.pokemon)

    def to_payload(self) -> dict[str, Any]:
        return {
            "side": self.side,
            "pokemon": [member.to_payload() for member in self.pokemon],
        }


def _original_team_order(side_state: dict[str, Any]) -> list[dict[str, Any]]:
    current_order = side_state.get("pokemon")
    if not isinstance(current_order, list):
        raise ValueError("Showdown state has no serialized Pokemon list")
    encoded = side_state.get("team")
    if not isinstance(encoded, str):
        raise ValueError("Showdown state has no original-team ordering")
    tokens = encoded.split(",") if "," in encoded else list(encoded)
    try:
        indices = [int(token) - 1 for token in tokens]
    except ValueError as error:
        raise ValueError(f"Invalid Showdown team ordering: {encoded!r}") from error
    if sorted(indices) != list(range(len(current_order))):
        raise ValueError(f"Showdown team ordering is not a permutation: {encoded!r}")
    return [current_order[index] for index in indices]


def carryover_from_state(
    state: dict[str, Any],
    side: str = "p1",
) -> GauntletCarryover:
    """Extract only the state that persists into the next trainer battle.

    Temporary battle effects are discarded. The originally equipped item is
    restored after Knock Off/Trick-style effects, while an eaten berry remains
    consumed. HP, major status, and base-move PP carry over exactly.
    """

    if not re.fullmatch(r"p[1-4]", side):
        raise ValueError(f"Invalid Showdown side: {side!r}")
    sides = state.get("sides")
    side_index = int(side[1]) - 1
    if not isinstance(sides, list) or side_index >= len(sides):
        raise ValueError(f"Showdown state has no {side}")
    side_state = sides[side_index]
    if not isinstance(side_state, dict):
        raise ValueError(f"Showdown state has invalid {side} data")

    result: list[PokemonCarryover] = []
    for pokemon in _original_team_order(side_state):
        pokemon_set = pokemon.get("set")
        if not isinstance(pokemon_set, dict) or not pokemon_set.get("species"):
            raise ValueError("Serialized Pokemon is missing its original set")
        base_moves = pokemon.get("baseMoveSlots", pokemon.get("moveSlots"))
        if not isinstance(base_moves, list):
            raise ValueError("Serialized Pokemon is missing its base move slots")

        # Battle-only item displacement ends between trainers. Consumption does not.
        assigned_item = _to_id(pokemon_set.get("item", ""))
        item = "" if pokemon.get("ateBerry") and not pokemon.get("item") else assigned_item
        result.append(
            PokemonCarryover(
                species=str(pokemon_set["species"]),
                hp=int(pokemon["hp"]),
                maxhp=int(pokemon["maxhp"]),
                status=_to_id(pokemon.get("status", "")),
                item=item,
                moves=tuple(
                    MoveCarryover(id=_to_id(move["id"]), pp=int(move["pp"]))
                    for move in base_moves
                ),
            )
        )
    return GauntletCarryover(side=side, pokemon=tuple(result))


PlayerPolicy = Callable[[dict[str, Any]], str | None]


def run_gauntlet(
    format_id: str,
    fights: Sequence[tuple[FightFixture, list[dict[str, Any]]]],
    player_team: list[dict[str, Any]],
    *,
    seed: int,
    max_turns: int = 200,
    player_policy: PlayerPolicy | None = None,
) -> tuple[BattleResult, ...]:
    """Run linked fights with one unchanged team and sequential carryover."""

    # Local import avoids a module cycle: the single-battle runner uses the
    # carryover dataclasses above.
    from rollout.run_first_ten import player_choice, run_battle

    policy = player_choice if player_policy is None else player_policy
    carryover: GauntletCarryover | None = None
    results: list[BattleResult] = []
    for offset, (fight, opponent_team) in enumerate(fights):
        result = run_battle(
            format_id,
            fight,
            player_team,
            opponent_team,
            seed=seed + offset,
            max_turns=max_turns,
            carryover=carryover,
            player_policy=policy,
        )
        results.append(result)
        if result.winner != "Player" or result.carryover is None:
            break
        carryover = result.carryover
    return tuple(results)


def load_museum_gauntlet(
    database: Path = DEFAULT_DATABASE,
) -> tuple[tuple[FightFixture, list[dict[str, Any]]], ...]:
    """Load the two Museum grunts in verified story order."""

    progression = json.loads(PROGRESSION_PATH.read_text(encoding="utf-8"))
    checkpoints = [
        checkpoint
        for checkpoint in progression["checkpoints"]
        if checkpoint.get("gauntlet_id") == MUSEUM_GAUNTLET_ID
    ]
    checkpoints.sort(key=lambda checkpoint: int(checkpoint["order"]))
    if len(checkpoints) != 2:
        raise ValueError(
            f"Expected two checkpoints for {MUSEUM_GAUNTLET_ID}, found {len(checkpoints)}"
        )

    fights: list[tuple[FightFixture, list[dict[str, Any]]]] = []
    for checkpoint in checkpoints:
        fight = FightFixture(
            number=int(checkpoint["order"]),
            location=str(checkpoint["location"]),
            trainer=str(checkpoint["trainer"]),
            lead_species=checkpoint.get("lead_species"),
            unlocks=(),
            level_cap=int(checkpoint["ordinary_level_cap"]),
        )
        _, opponent = load_opponent_team(database, fight)
        fights.append((fight, opponent))
    return tuple(fights)


def run_museum_gauntlet(
    player_team: list[dict[str, Any]],
    *,
    database: Path = DEFAULT_DATABASE,
    format_id: str = "gen8runbun",
    seed: int,
    max_turns: int = 200,
    player_policy: PlayerPolicy | None = None,
) -> tuple[BattleResult, ...]:
    """Simulate the Museum as one linked no-healing two-trainer gauntlet.

    ``player_team`` is submitted unchanged to both battles. Only battle-persistent
    state from fight 19 is overlaid before fight 20 starts.
    """

    return run_gauntlet(
        format_id,
        load_museum_gauntlet(database),
        player_team,
        seed=seed,
        max_turns=max_turns,
        player_policy=player_policy,
    )
