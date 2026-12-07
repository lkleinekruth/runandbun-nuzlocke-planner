"""Import the plain-text Run & Bun trainer export into SQLite."""

from __future__ import annotations

import argparse
from contextlib import closing
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sqlite3
from typing import Iterable


REPOSITORY = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = REPOSITORY.parent / "reference" / "Trainer Battles.txt"
DEFAULT_DATABASE = REPOSITORY / "rollout" / "data" / "trainers.sqlite3"

SECTION_RULE = "------"
POKEMON_PATTERN = re.compile(
    r"^(?P<species>.+?) Lv\.(?P<level>\d+)(?P<details>.*?) "
    r"\[(?P<nature>[^|]+)\|(?P<ability>[^\]]+)\]$"
)
TAG_PATTERN = re.compile(r"\[([^\]]+)\]")


@dataclass(frozen=True)
class TrainerPokemon:
    species: str
    level: int
    item: str | None
    moves: tuple[str, ...]
    nature: str
    ability: str


@dataclass(frozen=True)
class Trainer:
    location: str
    location_order: int
    name: str
    tags: tuple[str, ...]
    source_line: int
    pokemon: tuple[TrainerPokemon, ...]

    @property
    def is_boss(self) -> bool:
        return any(tag.casefold() == "boss" for tag in self.tags)

    @property
    def is_double(self) -> bool:
        return any("double" in tag.casefold() for tag in self.tags)


def parse_pokemon(line: str) -> TrainerPokemon | None:
    """Parse one exported trainer-Pokemon line."""

    match = POKEMON_PATTERN.match(line)
    if not match:
        return None

    details = match.group("details").strip()
    item: str | None = None
    moves_text = details
    if details.startswith("@"):
        item_text, separator, moves_text = details[1:].partition(":")
        item = item_text.strip() or None
        moves_text = moves_text.strip() if separator else ""

    moves = tuple(move.strip() for move in moves_text.split(",") if move.strip())
    return TrainerPokemon(
        species=match.group("species").strip(),
        level=int(match.group("level")),
        item=item,
        moves=moves,
        nature=match.group("nature").strip(),
        ability=match.group("ability").strip(),
    )


def parse_trainers(lines: Iterable[str]) -> list[Trainer]:
    """Parse every trainer section while retaining source order and variants."""

    source_lines = [line.rstrip("\r\n") for line in lines]
    trainers: list[Trainer] = []
    location = ""
    location_order = 0
    current_name: str | None = None
    current_tags: tuple[str, ...] = ()
    current_line = 0
    current_team: list[TrainerPokemon] = []

    def finish_trainer() -> None:
        nonlocal current_name, current_tags, current_line, current_team
        if current_name is not None:
            trainers.append(
                Trainer(
                    location=location,
                    location_order=location_order,
                    name=current_name,
                    tags=current_tags,
                    source_line=current_line,
                    pokemon=tuple(current_team),
                )
            )
        current_name = None
        current_tags = ()
        current_line = 0
        current_team = []

    index = 0
    while index < len(source_lines):
        stripped = source_lines[index].strip()
        if (
            stripped == SECTION_RULE
            and index + 2 < len(source_lines)
            and source_lines[index + 2].strip() == SECTION_RULE
        ):
            finish_trainer()
            location = source_lines[index + 1].strip()
            location_order += 1
            index += 3
            continue

        index += 1
        if not stripped or stripped == "~" or stripped.startswith("-"):
            continue

        pokemon = parse_pokemon(stripped)
        if pokemon is not None:
            if current_name is None:
                raise ValueError(
                    f"Pokemon appears before a trainer at source line {index}: {stripped}"
                )
            current_team.append(pokemon)
            continue

        finish_trainer()
        tags = tuple(TAG_PATTERN.findall(stripped))
        current_name = TAG_PATTERN.sub("", stripped).strip()
        current_tags = tags
        current_line = index

    finish_trainer()
    return trainers


SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE locations (
    id INTEGER PRIMARY KEY,
    source_order INTEGER NOT NULL UNIQUE,
    name TEXT NOT NULL
);

CREATE TABLE trainers (
    id INTEGER PRIMARY KEY,
    location_id INTEGER NOT NULL REFERENCES locations(id),
    source_line INTEGER NOT NULL,
    name TEXT NOT NULL,
    tags_json TEXT NOT NULL,
    is_boss INTEGER NOT NULL CHECK (is_boss IN (0, 1)),
    is_double INTEGER NOT NULL CHECK (is_double IN (0, 1))
);

CREATE INDEX trainer_lookup ON trainers(location_id, name, source_line);

CREATE TABLE trainer_pokemon (
    id INTEGER PRIMARY KEY,
    trainer_id INTEGER NOT NULL REFERENCES trainers(id) ON DELETE CASCADE,
    slot INTEGER NOT NULL,
    species TEXT NOT NULL,
    level INTEGER NOT NULL,
    item TEXT,
    moves_json TEXT NOT NULL,
    nature TEXT NOT NULL,
    ability TEXT NOT NULL,
    UNIQUE(trainer_id, slot)
);
"""


def import_trainers(source: Path, database: Path) -> tuple[int, int]:
    """Rebuild a SQLite database from the authoritative trainer text export."""

    trainers = parse_trainers(source.read_text(encoding="utf-8").splitlines())
    database.parent.mkdir(parents=True, exist_ok=True)
    database.unlink(missing_ok=True)

    with closing(sqlite3.connect(database)) as connection:
        connection.executescript(SCHEMA)
        connection.execute(
            "INSERT INTO metadata(key, value) VALUES (?, ?)",
            ("source", str(source.resolve())),
        )

        location_ids: dict[int, int] = {}
        for trainer in trainers:
            if trainer.location_order not in location_ids:
                cursor = connection.execute(
                    "INSERT INTO locations(source_order, name) VALUES (?, ?)",
                    (trainer.location_order, trainer.location),
                )
                location_ids[trainer.location_order] = int(cursor.lastrowid)

            cursor = connection.execute(
                """
                INSERT INTO trainers(
                    location_id, source_line, name, tags_json, is_boss, is_double
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    location_ids[trainer.location_order],
                    trainer.source_line,
                    trainer.name,
                    json.dumps(trainer.tags, ensure_ascii=False),
                    int(trainer.is_boss),
                    int(trainer.is_double),
                ),
            )
            trainer_id = int(cursor.lastrowid)
            connection.executemany(
                """
                INSERT INTO trainer_pokemon(
                    trainer_id, slot, species, level, item, moves_json, nature, ability
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        trainer_id,
                        slot,
                        pokemon.species,
                        pokemon.level,
                        pokemon.item,
                        json.dumps(pokemon.moves, ensure_ascii=False),
                        pokemon.nature,
                        pokemon.ability,
                    )
                    for slot, pokemon in enumerate(trainer.pokemon, start=1)
                ],
            )
        connection.commit()

    return len(trainers), sum(len(trainer.pokemon) for trainer in trainers)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--database", type=Path, default=DEFAULT_DATABASE)
    arguments = parser.parse_args()
    trainer_count, pokemon_count = import_trainers(arguments.source, arguments.database)
    print(
        f"Imported {trainer_count} trainers and {pokemon_count} Pokemon "
        f"into {arguments.database}"
    )


if __name__ == "__main__":
    main()
