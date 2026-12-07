"""Run all ten early-game fixture battles with placeholder player decisions."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable
from typing import Any

from battle_runtime import (
    BattleProcess,
    decode_request,
    read_until_choice_or_end,
    winner_from_message,
)
from rng_branching import ShowdownRNGClient
from rollout.campaign import CampaignState, FightFixture, load_fixture, load_opponent_team
from rollout.gauntlet import GauntletCarryover, carryover_from_state
from rollout.import_trainers import DEFAULT_DATABASE, DEFAULT_SOURCE, import_trainers


@dataclass(frozen=True)
class BattleResult:
    fight_number: int
    trainer: str
    winner: str
    turns: int
    player_party: tuple[str, ...]
    carryover: GauntletCarryover | None = None


def player_choice(request: dict[str, Any]) -> str | None:
    """Use a minimal deterministic policy until the Python solver replaces it."""

    if request.get("wait"):
        return None
    if request.get("teamPreview"):
        pokemon = request.get("side", {}).get("pokemon", [])
        return "team " + "".join(str(index) for index in range(1, len(pokemon) + 1))
    if request.get("forceSwitch"):
        pokemon = request.get("side", {}).get("pokemon", [])
        for index, member in enumerate(pokemon, start=1):
            condition = str(member.get("condition", ""))
            if not member.get("active") and not condition.endswith(" fnt"):
                return f"switch {index}"
        return "pass"
    active = request.get("active", [])
    if active:
        for index, move in enumerate(active[0].get("moves", []), start=1):
            if not move.get("disabled") and int(move.get("pp", 1)) > 0:
                return f"move {index}"
    return "pass"


def representative_ai_choice(
    client: ShowdownRNGClient,
    state: dict[str, Any],
) -> str:
    """Follow the highest-weight AI path for a single reproducible rollout."""

    decisions: list[int | bool] = []
    for _ in range(10_000):
        result = client.run_ai(state, "p2", decisions)
        if result.get("status") == "complete":
            choice = result.get("choice")
            if not isinstance(choice, str):
                raise RuntimeError("Run & Bun AI completed without a choice")
            return choice
        if result.get("status") != "branch":
            raise RuntimeError(f"Unknown Run & Bun AI status: {result.get('status')!r}")

        point = result.get("point")
        if not isinstance(point, dict):
            raise RuntimeError("Run & Bun AI branch has no decision point")
        distribution = point.get("distribution")
        outcomes = distribution.get("outcomes", []) if isinstance(distribution, dict) else []
        weighted = [
            outcome
            for outcome in outcomes
            if isinstance(outcome, dict)
            and isinstance(outcome.get("weight"), int)
            and isinstance(outcome.get("decision"), (int, bool))
        ]
        if weighted:
            chosen = max(weighted, key=lambda outcome: outcome["weight"])["decision"]
        else:
            options = point.get("options")
            if not isinstance(options, list) or not options:
                raise RuntimeError("Run & Bun AI branch has no options")
            chosen = options[0]
        decisions.append(chosen)
    raise RuntimeError("Run & Bun AI exceeded the representative-path decision limit")


def run_battle(
    format_id: str,
    fight: FightFixture,
    player_team: list[dict[str, Any]],
    opponent_team: list[dict[str, Any]],
    *,
    seed: int,
    max_turns: int,
    carryover: GauntletCarryover | None = None,
    player_policy: Callable[[dict[str, Any]], str | None] = player_choice,
) -> BattleResult:
    battle = BattleProcess()
    turns = 0
    winner = "tie"
    try:
        seed_state = seed & 0xFFFFFFFF
        showdown_seed = []
        for _ in range(4):
            seed_state = (1_664_525 * seed_state + 1_013_904_223) & 0xFFFFFFFF
            showdown_seed.append(seed_state & 0xFFFF)
        battle.send_json("start", {"formatid": format_id, "seed": showdown_seed})
        battle.send_json("player p1", {"name": "Player", "team": player_team})
        if carryover is not None:
            battle.send_json("gauntletcarryover", carryover.to_payload())
        battle.send_json("player p2", {"name": fight.trainer, "team": opponent_team})
        client = ShowdownRNGClient(battle.process)

        while turns < max_turns:
            requests, finished = read_until_choice_or_end(battle)
            if finished is not None:
                winner = finished
                break

            state = client.request_state()
            p1_choice = player_policy(requests["p1"])
            p2_choice = None
            if not requests["p2"].get("wait"):
                p2_choice = representative_ai_choice(client, state)
            if p1_choice is not None:
                battle.send_choice("p1", p1_choice)
            if p2_choice is not None:
                battle.send_choice("p2", p2_choice)
            turns += 1
        else:
            winner = "turn-limit"
        terminal_carryover = carryover_from_state(client.request_state())
    finally:
        battle.close()

    return BattleResult(
        fight_number=fight.number,
        trainer=fight.trainer,
        winner=winner,
        turns=turns,
        player_party=tuple(member["species"] for member in player_team),
        carryover=terminal_carryover,
    )


def run_rollout(database: Path, *, max_turns: int = 200) -> list[BattleResult]:
    fixture = load_fixture()
    campaign = CampaignState(fixture)
    results: list[BattleResult] = []

    for fight in fixture.fights:
        added = campaign.unlock_for_fight(fight)
        _, opponent_team = load_opponent_team(database, fight)
        level_cap = fight.level_cap
        player_team = campaign.party_for_fight(fight, level_cap)
        catches = ", ".join(member["species"] for member in added) or "none"
        party = ", ".join(member["species"] for member in player_team)
        print(
            f"Fight {fight.number:02d}: {fight.location} / {fight.trainer} "
            f"(new catches: {catches}; party: {party}; level cap: {level_cap})"
        )
        result = run_battle(
            fixture.format_id,
            fight,
            player_team,
            opponent_team,
            seed=fixture.seed + fight.number,
            max_turns=max_turns,
        )
        results.append(result)
        print(f"  result: {result.winner} after {result.turns} choice rounds")

    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    parser.add_argument("--max-turns", type=int, default=200)
    parser.add_argument(
        "--reuse-database",
        action="store_true",
        help="Do not rebuild the trainer database before the rollout",
    )
    arguments = parser.parse_args()
    if not arguments.reuse_database or not arguments.database.exists():
        trainer_count, pokemon_count = import_trainers(arguments.source, arguments.database)
        print(f"Imported {trainer_count} trainers / {pokemon_count} Pokemon")

    results = run_rollout(arguments.database, max_turns=arguments.max_turns)
    completed = sum(result.winner != "turn-limit" for result in results)
    wins = sum(result.winner == "Player" for result in results)
    print(f"Completed {completed}/{len(results)} battles; placeholder policy won {wins}")


if __name__ == "__main__":
    main()
