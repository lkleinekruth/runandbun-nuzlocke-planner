"""Data model for the deliberately small first-ten-fight rollout."""

from __future__ import annotations

from dataclasses import dataclass, field
from contextlib import closing
from functools import lru_cache
import json
from pathlib import Path
import random
import re
import sqlite3
from typing import Any


FIXTURE_PATH = Path(__file__).with_name("first_ten.json")
LEARNSET_PATH = Path(__file__).resolve().parents[2] / "reference" / "Learnset, Evolution Methods and Abilities.txt"
STATS = ("hp", "atk", "def", "spa", "spd", "spe")
LEVEL_UP_PATTERN = re.compile(r"^Lv\.\s+(?P<level>\d+)\s+(?P<move>.+?)\s*$")


@dataclass(frozen=True)
class FightFixture:
    number: int
    location: str
    trainer: str
    lead_species: str | None
    unlocks: tuple[str, ...]
    level_cap: int


@dataclass(frozen=True)
class RolloutFixture:
    format_id: str
    seed: int
    starter: dict[str, Any]
    catches: dict[str, dict[str, Any]]
    fights: tuple[FightFixture, ...]


@dataclass
class CampaignState:
    fixture: RolloutFixture
    roster: list[dict[str, Any]] = field(default_factory=list)
    caught_locations: set[str] = field(default_factory=set)

    def __post_init__(self) -> None:
        starter = dict(self.fixture.starter)
        location = str(starter.pop("location"))
        self.roster.append({"location": location, **starter})
        self.caught_locations.add(location)

    def unlock_for_fight(self, fight: FightFixture) -> list[dict[str, Any]]:
        """Add the fixture's one legal catch per newly available location."""

        added: list[dict[str, Any]] = []
        for location in fight.unlocks:
            if location in self.caught_locations:
                continue
            caught = {"location": location, **self.fixture.catches[location]}
            self.roster.append(caught)
            self.caught_locations.add(location)
            added.append(caught)
        return added

    def party_for_fight(self, fight: FightFixture, level: int) -> list[dict[str, Any]]:
        """Choose a reproducible random party from every currently caught Pokemon."""

        party_size = min(6, len(self.roster))
        randomizer = random.Random(self.fixture.seed + fight.number)
        selected = randomizer.sample(self.roster, k=party_size)
        return [player_set(member, level) for member in selected]


def load_fixture(path: Path = FIXTURE_PATH) -> RolloutFixture:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return RolloutFixture(
        format_id=str(raw["format"]),
        seed=int(raw["seed"]),
        starter=dict(raw["starter"]),
        catches={key: dict(value) for key, value in raw["catches"].items()},
        fights=tuple(
            FightFixture(
                number=int(fight["number"]),
                location=str(fight["location"]),
                trainer=str(fight["trainer"]),
                lead_species=fight.get("lead_species"),
                unlocks=tuple(fight["unlocks"]),
                level_cap=int(fight["level_cap"]),
            )
            for fight in raw["fights"]
        ),
    )


@lru_cache(maxsize=1)
def load_level_up_learnsets(path: Path = LEARNSET_PATH) -> dict[str, tuple[tuple[int, str], ...]]:
    """Parse Run & Bun's exported level-up learnsets once per process."""

    lines = path.read_text(encoding="utf-8").splitlines()
    result: dict[str, tuple[tuple[int, str], ...]] = {}
    index = 0
    while index < len(lines) - 1:
        species = lines[index].strip()
        if not species or LEVEL_UP_PATTERN.match(species):
            index += 1
            continue
        if not LEVEL_UP_PATTERN.match(lines[index + 1].strip()):
            index += 1
            continue

        moves: list[tuple[int, str]] = []
        index += 1
        while index < len(lines):
            match = LEVEL_UP_PATTERN.match(lines[index].strip())
            if not match:
                break
            moves.append((int(match.group("level")), match.group("move")))
            index += 1
        result[species] = tuple(moves)
    return result


def level_up_moves(species: str, level: int) -> tuple[str, ...]:
    """Return the four most recently learned moves available at ``level``."""

    learnset = load_level_up_learnsets().get(species)
    if learnset is None:
        raise LookupError(f"No Run & Bun level-up learnset found for {species}")
    available = [move for learned_at, move in learnset if learned_at <= level]
    if not available:
        raise LookupError(f"{species} has no level-up move at or below level {level}")
    return tuple(available[-4:])


def player_set(caught: dict[str, Any], level: int) -> dict[str, Any]:
    """Create the perfect-IV, zero-EV test set requested for the rollout."""

    return {
        "name": f"{caught['species']} ({caught['location']})",
        "species": caught["species"],
        "ability": caught["ability"],
        "moves": list(level_up_moves(str(caught["species"]), level)),
        "nature": "Serious",
        "level": level,
        "ivs": {stat: 31 for stat in STATS},
        "evs": {stat: 0 for stat in STATS},
    }


def showdown_species(source_name: str) -> str:
    """Normalize the export's common underscore form notation for Showdown."""

    aliases = {
        "Farfetchd_Galarian": "Farfetch'd-Galar",
        "Linoone_Galarian": "Linoone-Galar",
        "Meowth_Galarian": "Meowth-Galar",
        "Mr_Mime_Galarian": "Mr. Mime-Galar",
        "Slowbro_Galarian": "Slowbro-Galar",
        "Slowking_Galarian": "Slowking-Galar",
        "Zigzagoon_Galarian": "Zigzagoon-Galar",
        "Zygarde_10": "Zygarde-10%",
    }
    return aliases.get(source_name, source_name.replace("_", "-"))


def load_opponent_team(
    database: Path,
    fight: FightFixture,
) -> tuple[int, list[dict[str, Any]]]:
    """Load one unambiguous fixture-selected trainer team from SQLite."""

    with closing(sqlite3.connect(database)) as connection:
        connection.row_factory = sqlite3.Row
        query = """
            SELECT t.id
            FROM trainers AS t
            JOIN locations AS l ON l.id = t.location_id
            WHERE l.name = ? AND t.name = ?
        """
        parameters: list[Any] = [fight.location, fight.trainer]
        if fight.lead_species:
            query += """
                AND EXISTS (
                    SELECT 1 FROM trainer_pokemon AS lead
                    WHERE lead.trainer_id = t.id
                      AND lead.slot = 1
                      AND lead.species = ?
                )
            """
            parameters.append(fight.lead_species)
        query += " ORDER BY t.source_line"
        matches = connection.execute(query, parameters).fetchall()
        if len(matches) != 1:
            raise LookupError(
                f"Expected one match for fight {fight.number} "
                f"({fight.location}: {fight.trainer}), found {len(matches)}"
            )

        trainer_id = int(matches[0]["id"])
        rows = connection.execute(
            """
            SELECT slot, species, level, item, moves_json, nature, ability
            FROM trainer_pokemon
            WHERE trainer_id = ?
            ORDER BY slot
            """,
            (trainer_id,),
        ).fetchall()

    team: list[dict[str, Any]] = []
    for row in rows:
        moves = tuple(json.loads(row["moves_json"]))
        if not moves:
            moves = level_up_moves(str(row["species"]), int(row["level"]))
        pokemon = {
            "species": showdown_species(row["species"]),
            "level": int(row["level"]),
            "moves": list(moves),
            "nature": row["nature"],
            "ability": row["ability"],
        }
        if row["item"]:
            pokemon["item"] = row["item"]
        team.append(pokemon)
    return trainer_id, team
