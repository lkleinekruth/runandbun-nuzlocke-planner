"""A real playthrough's box as the box planner's input.

The planner's sampled boxes describe a Pokemon by its catch (species, catch
level) and hand every fight the progression's whole inventory again: fine for collecting data over 1,000 boxes, wrong for one real run. A
real run differs in two ways, and this module models both:

- A Pokemon is what it is now: its species, level and four moves. Its free
  moves are the ones it knows, the ones it learns on the way to the fight's
  level cap (through an evolution on the way too), the tutors' moves, and the
  TMs still in the bag. Any other level-up move of its form comes back only
  through the move relearner, one Heart Scale each.
- Heart Scales, TMs and the Rare Candy are spent once. A fight uses none of
  them unless asked to (`spend`). What is in the bag comes from the campaign
  data (everything the progression makes obtainable before the fight) less
  what the fights already played used up (each played fight folder's
  `real.json` `spent`); a line in `resources.txt` overrides it, e.g.
  for something the run never picked up. What an optional fight unlocks counts
  only once the run has won it.

Nothing here is fixed to one campaign: the run's `run.json`
(`battle_solver/run_settings.py`) names the campaign data, the battle format and
any level caps of its own, and an optional fight can be put off past later
fights (Camper Gavi after the Museum): it is then planned with the level cap in
force at that time and everything obtainable by then (`fight_checkpoint`).

Everything else is the planner as it is: these candidates go through
`run_all_fights.plan_unit` (party screen, plan + move + item search, the hard
tier's party restarts) like a sampled box.

Box file: the "Showdown Export" buffer of the community exporter for mGBA
(github.com/luisvega23/pokemon-run-bun-exporter; it prints the party and the
first 120 PC slots, species without nicknames), or the same format typed by
hand, blocks separated by empty lines. "Nick (Species)" in a header is read
too. The exporter's "Encounter List" buffer (a CSV with the met location) has
no levels or items and is refused with a message saying so.

    Lombre @ Oran Berry
    Ability: Swift Swim
    Level: 17
    Bold Nature
    IVs: 31 HP / 5 Atk / 20 Def / 3 SpA / 9 SpD / 14 Spe
    - Water Gun
    - Mega Drain
    - Fake Out
    - Growl

Resources file (`Key: value` lines, every key optional, `#` starts a comment):

    Starter: Chimchar          # Turtwig, Chimchar or Piplup; May's fight-1 team follows it
    Heart Scales: 2            # in the bag now
    TMs: Rock Blast, Defog     # in the bag now ("none" when all are used)
    Rare Candy: yes            # in the bag now
    Items: Silk Scarf, Oran Berry   # held items owned (default: the progression's)
    Dead: Poochyena, Wingull   # box members that may not be used (species or nickname)
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, replace
import difflib
import json
import math
from pathlib import Path
import re
from typing import Any, Mapping, Sequence

from battle_solver.fight_planner import FightSetup, to_id
from battle_solver.run_settings import RunSettings, load_settings
from rollout.campaign import load_opponent_team
from rollout.import_trainers import DEFAULT_DATABASE
from team_composition.box_planner import BoxCandidate, candidate_label
from team_composition.run_all_fights import FORMAT, FightUnit, UnitContext, fight_fixture
from value_estimator.legal_team_sampler import (
    NATURES, STATS, LegalTeamSampler, _evolution_species_id, _has_stat_condition,
)

# What a fight may use up for good; `spend` is a subset.
SPENDABLE = ("heart-scales", "tms", "rare-candy")
# The real run's battles: every move at its base PP, as in the game. Showdown gives every move three PP Ups;
# the sampled boxes (chapter 7) were simulated that way and stay so. The rule lives in the engine's Run & Bun mod
# (data/mods/runbun/rulesets.ts); the format id stays "gen8runbun". It reaches every battle of the fight through
# `final_setup` (planning, the override search, the battle mirror). The default of `run.json`'s "format".
REAL_FORMAT = FORMAT + "@@@Run and Bun Base PP"
_STAT_LABELS = {"hp": "hp", "atk": "atk", "def": "def", "spa": "spa", "spd": "spd", "spe": "spe"}
_RESOURCE_KEYS = {"starter", "heartscales", "tms", "rarecandy", "items", "dead"}


class BoxError(ValueError):
    """The box or resources file says something the planner cannot use."""


@dataclass(frozen=True)
class RealPokemon:
    species: str
    level: int
    nature: str
    ability: str
    ivs: Mapping[str, int]
    moves: tuple[str, ...]
    item: str | None = None
    nickname: str | None = None
    # Its place in the box file (1-based): the member's token is "real-<number>".
    number: int = 0

    @property
    def token(self) -> str:
        return f"real-{self.number}"


@dataclass(frozen=True)
class Resources:
    """What the run holds. None = the file does not say."""

    starter: str | None = None
    heart_scales: int | None = None
    tms: tuple[str, ...] | None = None
    rare_candy: bool | None = None
    items: tuple[str, ...] | None = None
    dead: tuple[str, ...] = ()


# ---------------------------------------------------------------------------
# Reading the two files


def _header(line: str) -> tuple[str, str | None, str | None]:
    """'Nick (Species) (F) @ Item' -> (species, nickname, item)."""

    name, _, item = line.partition(" @ ")
    name = re.sub(r"\s*\((?:M|F)\)\s*$", "", name.strip())
    match = re.match(r"^(.*\S)\s*\(([^()]+)\)$", name)
    if match:
        return match.group(2).strip(), match.group(1).strip(), item.strip() or None
    return name, None, item.strip() or None


def _number(text: str, where: str) -> int:
    try:
        return int(text.strip())
    except ValueError:
        raise BoxError(f"{where}: {text.strip()!r} is not a number") from None


def parse_box(text: str) -> list[RealPokemon]:
    """The box file's Pokemon, in file order. A block misses nothing: level, nature, ability, all six
    IVs and at least one move, or it is an error naming the block."""

    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if first.lower().replace(" ", "").startswith("location,mon,"):
        raise BoxError(
            "the box file holds the exporter's 'Encounter List' (a CSV with the met location, but no levels and "
            "no items). Paste the 'Showdown Export' buffer instead: blocks of 'Species @ Item', 'Ability:', "
            "'Level:', '<Nature> Nature', 'IVs:' and '- Move' lines, with an empty line between Pokemon")
    blocks: list[tuple[int, list[str]]] = []
    current: list[str] = []
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            if current:
                blocks.append((number - len(current), current))
                current = []
            continue
        current.append(line)
    if current:
        blocks.append((len(text.splitlines()) - len(current) + 1, current))

    members = []
    for index, (start, lines) in enumerate(blocks, start=1):
        species, nickname, item = _header(lines[0])
        where = f"box file line {start} ({lines[0]})"
        level: int | None = None
        nature = ability = None
        ivs: dict[str, int] = {}
        moves: list[str] = []
        for line in lines[1:]:
            lowered = line.lower()
            if line.startswith("-"):
                moves.append(line[1:].strip())
            elif lowered.startswith("ability:"):
                ability = line.split(":", 1)[1].strip()
            elif lowered.startswith("level:"):
                level = _number(line.split(":", 1)[1], where)
            elif lowered.endswith(" nature"):
                nature = line[: -len(" nature")].strip().capitalize()
            elif lowered.startswith("ivs:"):
                for part in line.split(":", 1)[1].split("/"):
                    value, _, stat = part.strip().partition(" ")
                    if stat.strip().lower() not in _STAT_LABELS:
                        raise BoxError(f"{where}: cannot read the IV entry {part.strip()!r}")
                    ivs[_STAT_LABELS[stat.strip().lower()]] = _number(value, where)
            elif lowered.startswith(("evs:", "shiny:", "happiness:", "gender:")):
                continue
            else:
                raise BoxError(f"{where}: cannot read the line {line!r}")
        missing = [name for name, value in (("Level", level), ("Nature", nature), ("Ability", ability)) if not value]
        missing += [f"IV {stat}" for stat in STATS if stat not in ivs]
        if not moves:
            missing.append("moves")
        if missing:
            raise BoxError(f"{where}: missing {', '.join(missing)}")
        if nature not in NATURES:
            raise BoxError(f"{where}: unknown nature {nature!r}")
        if any(not 0 <= value <= 31 for value in ivs.values()) or not 1 <= len(moves) <= 4:
            raise BoxError(f"{where}: IVs must be 0-31 and there must be one to four moves")
        members.append(RealPokemon(
            species=species, level=int(level), nature=str(nature), ability=str(ability),
            ivs={stat: ivs[stat] for stat in STATS}, moves=tuple(moves), item=item, nickname=nickname, number=index,
        ))
    if not members:
        raise BoxError("the box file holds no Pokemon")
    return members


def _listed(value: str) -> tuple[str, ...]:
    if to_id(value) in {"", "none", "no"}:
        return ()
    return tuple(part.strip() for part in value.split(",") if part.strip())


def parse_resources(text: str) -> Resources:
    fields: dict[str, Any] = {}
    for number, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        key, separator, value = line.partition(":")
        name = to_id(key)
        if not separator or name not in _RESOURCE_KEYS:
            raise BoxError(f"resources file line {number}: cannot read {raw.strip()!r} "
                           "(keys: Starter, Heart Scales, TMs, Rare Candy, Items, Dead)")
        value = value.strip()
        if name == "starter":
            fields["starter"] = value or None
        elif name == "heartscales":
            fields["heart_scales"] = _number(value, f"resources file line {number}")
        elif name == "rarecandy":
            if to_id(value) not in {"yes", "no", "true", "false", "1", "0"}:
                raise BoxError(f"resources file line {number}: Rare Candy is yes or no, not {value!r}")
            fields["rare_candy"] = to_id(value) in {"yes", "true", "1"}
        elif name == "tms":
            fields["tms"] = _listed(value)
        elif name == "items":
            fields["items"] = _listed(value)
        else:
            fields["dead"] = _listed(value)
    return Resources(**fields)


_RESOURCE_LABELS = {"dead": "Dead", "heartscales": "Heart Scales", "tms": "TMs", "rarecandy": "Rare Candy"}


def update_resources(
    text: str, dead: Sequence[str] = (), spent: Mapping[str, Any] | None = None,
) -> tuple[str, list[str]]:
    """`resources.txt` after a fight: the Pokemon that died added to `Dead:`, and what the fight's plan
    used up (`real.json`'s `spent`: Heart Scales, TMs, the Rare Candy) taken out of the bag.

    Returns the new text and one line per change, or per thing it could not change (starting with
    "not changed"). Comments and every other line stay as they are; a `Dead:` line that is still
    commented out (the template) is switched on.
    """

    lines = text.splitlines()
    report: list[str] = []
    spent = spent or {}

    def parts(raw: str) -> tuple[bool, str, str, str]:
        """(commented out, key, value, trailing comment) of a `Key: value  # comment` line."""

        stripped = raw.strip()
        commented = stripped.startswith("#")
        body = stripped.lstrip("#").strip() if commented else stripped
        content, hash_, comment = body.partition("#")
        key, _, value = content.partition(":")
        return commented, key.strip(), value.strip(), (hash_ + comment) if hash_ else ""

    def find(name: str) -> tuple[int | None, int | None]:
        active = template = None
        for index, raw in enumerate(lines):
            commented, key, _, _ = parts(raw)
            if ":" in raw and to_id(key) == name:
                if not commented:
                    active = index
                elif template is None:
                    template = index
        return active, template

    def put(index: int | None, name: str, value: str) -> None:
        """Write `value` into line `index` (or a new line), keeping its trailing comment in its column."""

        if index is None:
            lines.append(f"{_RESOURCE_LABELS[name]}: {value}")
            return
        raw = lines[index]
        _, key, _, comment = parts(raw)
        new = f"{key or _RESOURCE_LABELS[name]}: {value}"
        if comment:
            column = raw.rfind(comment)
            new = new.ljust(column) if len(new) + 2 <= column else new + "  "
            new += comment
        lines[index] = new

    def value_of(index: int | None) -> str:
        return parts(lines[index])[2] if index is not None else ""

    if dead:
        active, template = find("dead")
        current = list(_listed(value_of(active)))
        have = {to_id(name) for name in current}
        added = []
        for name in dead:
            if to_id(name) not in have:
                have.add(to_id(name))
                added.append(name)
        if added:
            put(active if active is not None else template, "dead", ", ".join(current + added))
            report.append(f"Dead: + {', '.join(added)}")

    scales = int(spent.get("heart_scales") or 0)
    if scales:
        active, _ = find("heartscales")
        try:
            before = int(value_of(active)) if active is not None else None
        except ValueError:
            before = None
        if before is None:
            report.append(f"Heart Scales: {scales} used; no line in resources.txt, so the next plans count it "
                          "from this fight's folder")
        else:
            put(active, "heartscales", str(max(0, before - scales)))
            report.append(f"Heart Scales: {before} -> {max(0, before - scales)}")

    used = [re.sub(r"\s*\([^()]*\)\s*$", "", str(tm)).strip() for tm in spent.get("tms") or ()]
    if used:
        active, _ = find("tms")
        if active is None:
            report.append(f"TMs: {', '.join(used)} used; no line in resources.txt, so the next plans count them "
                          "from this fight's folder")
        else:
            bag = list(_listed(value_of(active)))
            taken = []
            for tm in used:
                match = next((index for index, name in enumerate(bag) if to_id(name) == to_id(tm)), None)
                if match is None:
                    report.append(f"not changed: TM {tm} is not on the 'TMs:' line")
                else:
                    taken.append(bag.pop(match))
            if taken:
                put(active, "tms", ", ".join(bag) or "none")
                report.append(f"TMs: - {', '.join(taken)}")

    if spent.get("rare_candy"):
        active, _ = find("rarecandy")
        if active is None:
            report.append("Rare Candy: used; no line in resources.txt, so the next plans count it from this "
                          "fight's folder")
        elif to_id(value_of(active)) not in {"yes", "true", "1"}:
            report.append("not changed: the plan used the Rare Candy, but the 'Rare Candy:' line does not say yes")
        else:
            put(active, "rarecandy", "no")
            report.append(f"Rare Candy: yes -> no (used on {spent['rare_candy']})")

    return ("\n".join(lines) + "\n") if lines else "", report


# ---------------------------------------------------------------------------
# From a real Pokemon to the planner's candidates


def canonical_species(sampler: LegalTeamSampler, name: str) -> str:
    profile = sampler.species_profiles.get(_evolution_species_id(name))
    if profile is None:
        known = [str(entry["species_name"]) for entry in sampler.species_profiles.values()]
        close = difflib.get_close_matches(name, known, n=3)
        raise BoxError(f"unknown species {name!r}" + (f" (did you mean {', '.join(close)}?)" if close else ""))
    return str(profile["species_name"])


def move_id(sampler: LegalTeamSampler, name: str) -> str:
    """The catalogue id of a move as the exporter writes it ("Hidden Power Dragon" is Hidden Power)."""

    identifier = to_id(name)
    if identifier.startswith("hiddenpower"):
        identifier = "hiddenpower"
    if identifier not in sampler.move_ranking:
        close = difflib.get_close_matches(name, [str(m["move_name"]) for m in sampler.move_ranking.values()], n=3)
        raise BoxError(f"unknown move {name!r}" + (f" (did you mean {', '.join(close)}?)" if close else ""))
    return identifier


# ---------------------------------------------------------------------------
# The run as it went: the fights played, where, and the campaign data as the run meets a fight


@dataclass(frozen=True)
class RunRecord:
    """What the run's fight folders say (each folder with `real.json`, old ones left out)."""

    # The fight numbers won (a gauntlet's every fight).
    won: frozenset[int]
    # (place in the run, folder, `spent`) of each folder played to its end (its `mirror-log.jsonl` has a
    # result): its preparation used those resources for good. The place is the fight number, or
    # `after + 0.5` for an optional fight played after fight `after`.
    played: tuple[tuple[float, str, dict[str, Any]], ...]
    # Fight number -> the fight it was played after (None: in its place in the campaign), for every fight
    # a folder played to its end, as its `real.json` recorded at planning.
    places: Mapping[int, int | None]


def read_run(run: Path | None) -> RunRecord:
    won: set[int] = set()
    played: list[tuple[float, str, dict[str, Any]]] = []
    places: dict[int, int | None] = {}
    if run is None or not Path(run).is_dir():
        return RunRecord(frozenset(), (), {})
    for folder in sorted(Path(run).iterdir()):
        real_file, log = folder / "real.json", folder / "mirror-log.jsonl"
        if not folder.is_dir() or "-old-" in folder.name or not real_file.exists() or not log.exists():
            continue
        real = json.loads(real_file.read_text(encoding="utf-8"))
        numbers = [int(number) for number in re.findall(r"\d+", str(real.get("unit") or folder.name))]
        records = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]
        results = [record for record in records if record.get("type") == "result"]
        if not numbers or not results:
            continue
        after = real.get("played_after")
        played.append((after + 0.5 if after is not None else min(numbers), folder.name, dict(real.get("spent") or {})))
        for number in numbers:
            places[number] = after
        if any(record.get("won") for record in results):
            won |= set(numbers)
    return RunRecord(frozenset(won), tuple(played), places)


def played_spending(run: Path) -> list[tuple[float, str, dict[str, Any]]]:
    """(place in the run, folder, `spent`) of each fight folder played to its end (`RunRecord.played`)."""

    return list(read_run(run).played)


def won_fights(run: Path) -> set[int]:
    """The fight numbers a fight folder of the run has won (its `mirror-log.jsonl` result)."""

    return set(read_run(run).won)


def optional_fights(sampler: LegalTeamSampler) -> dict[int, str]:
    """The campaign's optional fights: fight number -> trainer."""

    return {int(raw["order"]): str(raw.get("display_trainer") or raw["trainer"])
            for raw in sampler.progression["checkpoints"] if raw.get("optional")}


def played_after(sampler: LegalTeamSampler, order: int, settings: RunSettings | None = None,
                 record: RunRecord | None = None) -> int | None:
    """The fight an optional fight is played after, when it is put off past later fights of the campaign
    (Camper Gavi after the Museum); None when it is played in its place. From `run.json`'s
    `played_after` where it has an entry, else from the fight's own folder once played (`real.json`), else
    from the fights the run has won: an optional fight planned when a later fight is won comes after the
    latest of them."""

    checkpoints = sampler.progression["checkpoints"]
    settings = settings or RunSettings()
    if order in settings.played_after:
        after = int(settings.played_after[order])
        if not checkpoints[order - 1].get("optional"):
            raise BoxError(f"run.json played_after: fight {order} is not optional in the campaign data, so it is "
                           "played in its place")
        if not order < after <= len(checkpoints):
            raise BoxError(f"run.json played_after: fight {order} after fight {after}; the fight it is played after "
                           f"must come later, up to fight {len(checkpoints)}")
        return after
    if record is None:
        return None
    if order in record.places:
        return record.places[order]
    if not checkpoints[order - 1].get("optional"):
        return None
    later = [number for number in record.won if number > order]
    return max(later) if later else None


def cap_after(sampler: LegalTeamSampler, after: int, settings: RunSettings | None = None) -> int:
    """The level cap in force once fight `after` is won: the next fight's cap (from `run.json`'s `level_caps`
    where it has one), or after the last fight its `ordinary_level_cap_after_victory`."""

    checkpoints = sampler.progression["checkpoints"]
    caps = (settings or RunSettings()).level_caps
    if after < len(checkpoints):
        return int(caps.get(after + 1, checkpoints[after]["ordinary_level_cap"]))
    raw = checkpoints[after - 1]
    return int(raw.get("ordinary_level_cap_after_victory") or caps.get(after, raw["ordinary_level_cap"]))


def with_resources(checkpoint: Any, resources: Sequence[Mapping[str, Any]]) -> Any:
    """The checkpoint with these resources, and the sets derived from them as `checkpoint_state` derives
    them."""

    return replace(
        checkpoint, resources=tuple(resources),
        available_move_resources=frozenset(to_id(str(r["name"])) for r in resources if r["category"] == "move_access"),
        available_evolution_items=frozenset(str(r["name"]) for r in resources if r["category"] == "evolution_item"),
        available_held_items=frozenset(str(r["name"]) for r in resources if r["category"] == "held_item"),
    )


def checkpoint_after(sampler: LegalTeamSampler, checkpoint: Any, after: int) -> Any:
    """Fight `checkpoint`'s trainer met once fight `after` is won: everything the campaign data makes
    obtainable by then (`available_after_fight <= after`), as `checkpoint_state(after + 1)` would have it."""

    progression = sampler.progression
    sources = tuple(source for source in progression["acquisition_sources"]
                    if any(int(outcome["available_after_fight"]) <= after for outcome in source["outcomes"]))
    locations = ({str(row["location"]) for row in progression["checkpoints"] if int(row["order"]) <= after}
                 | {checkpoint.location} | {str(source["location"]) for source in sources})
    resources = [resource for resource in progression["resources"] if int(resource["available_after_fight"]) <= after]
    return with_resources(replace(checkpoint, acquisition_sources=sources, accessible_locations=frozenset(locations)),
                          resources)


def fight_checkpoint(sampler: LegalTeamSampler, order: int, settings: RunSettings | None = None,
                     record: RunRecord | None = None) -> tuple[Any, int | None]:
    """Fight `order`'s checkpoint as the run meets it, and the fight it is played after (None: in its
    place). An optional fight played later gets the level cap in force then and everything obtainable by
    then; `run.json`'s `level_caps` has the last word on the cap. Without settings and a record
    this is the campaign data's checkpoint."""

    settings = settings or RunSettings()
    checkpoint = sampler.checkpoint_state(order)
    after = played_after(sampler, order, settings, record)
    cap = checkpoint.level_cap
    if after is not None:
        checkpoint, cap = checkpoint_after(sampler, checkpoint, after), cap_after(sampler, after, settings)
    if settings.resource_after:
        known_ids = {str(resource["id"]) for resource in sampler.progression["resources"]}
        unknown = sorted(set(settings.resource_after) - known_ids)
        if unknown:
            raise BoxError(f"run.json resource_after: unknown resource id(s) {', '.join(unknown)}")
        reached = after if after is not None else order - 1
        resources = [
            ({**resource, "available_after_fight": int(settings.resource_after[str(resource["id"])])}
             if str(resource["id"]) in settings.resource_after else resource)
            for resource in sampler.progression["resources"]
        ]
        checkpoint = with_resources(
            checkpoint, [resource for resource in resources if int(resource["available_after_fight"]) <= reached]
        )
    return replace(checkpoint, level_cap=int(settings.level_caps.get(order, cap))), after


def locked_resources(sampler: LegalTeamSampler, checkpoint: Any, record: RunRecord | None,
                     ) -> list[tuple[Mapping[str, Any], int, str]]:
    """The checkpoint's resources that come after an optional fight the run has not won: (resource, fight,
    trainer). In the campaign data an optional fight's resources follow it, but the fight can be put off
    (or skipped), so in a real run they count only once it is won (the Rare Candy behind Camper Gavi, for example). Without a record (no run folder): none."""

    if record is None:
        return []
    gates = optional_fights(sampler)
    return [(resource, int(resource["available_after_fight"]), gates[int(resource["available_after_fight"])])
            for resource in checkpoint.resources
            if int(resource["available_after_fight"]) in gates and int(resource["available_after_fight"]) not in record.won]


def unlocked(checkpoint: Any, locked: Sequence[tuple[Mapping[str, Any], int, str]]) -> Any:
    """The checkpoint without the locked resources."""

    return with_resources(checkpoint, [resource for resource in checkpoint.resources
                                       if not any(resource is entry[0] for entry in locked)])


def spent_before(run: Path, order: float, played: Sequence[tuple[float, str, dict[str, Any]]] | None = None,
                 ) -> tuple[dict[str, Any], list[str]]:
    """What the fights played before place `order` in the run used up, and the folders that used anything."""

    total: dict[str, Any] = {"heart_scales": 0, "tms": [], "rare_candy": None}
    sources: list[str] = []
    for first, name, spent in (played_spending(run) if played is None else played):
        if first >= order:
            continue
        scales = int(spent.get("heart_scales") or 0)
        tms = [re.sub(r"\s*\([^()]*\)\s*$", "", str(tm)).strip() for tm in spent.get("tms") or ()]
        total["heart_scales"] += scales
        total["tms"] += tms
        if spent.get("rare_candy"):
            total["rare_candy"] = spent["rare_candy"]
        if scales or tms or spent.get("rare_candy"):
            sources.append(name)
    return total, sources


def _resource_label(resource: Mapping[str, Any]) -> str:
    name = str(resource["name"])
    if name == "Rare Candy":
        return "the Rare Candy"
    if resource.get("method") in {"tm", "hm"}:
        return f"{str(resource['method']).upper()} {name}"
    return f"a {name}" if name == "Heart Scale" else name


def run_resources(
    sampler: LegalTeamSampler, checkpoint: Any, resources: Resources, run: Path | None,
    played: Sequence[tuple[float, str, dict[str, Any]]] | None = None, after: int | None = None,
    record: RunRecord | None = None,
) -> tuple[Resources, list[str]]:
    """The bag before this fight: for Heart Scales, TMs and the Rare Candy, what `resources.txt`
    says where it has a line, else everything the campaign data makes obtainable by now less what the
    fights played before used up, and less what an optional fight the run has not won unlocks.
    `after`: the fight it is played after, for an optional fight put off (`fight_checkpoint`). Returns the
    resources with the bag filled in, and a note."""

    if run is not None and record is None:
        record = read_run(run)
    locked = locked_resources(sampler, checkpoint, record) if run is not None else []
    usable = unlocked(checkpoint, locked)
    obtainable = sampler._single_use_move_inventory(usable)
    tms: Counter[str] = Counter({str(sampler.move_ranking[move]["move_name"]): count for move, count in obtainable.items()})
    scales = sampler.heart_scales(usable)
    candy = sampler.rare_candy_available(checkpoint)
    sources: list[str] = []
    gates: list[str] = []
    if run is not None:
        spent, sources = spent_before(run, after + 0.5 if after is not None else checkpoint.order,
                                      record.played if played is None and record is not None else played)
        scales = max(0, scales - spent["heart_scales"])
        for name in spent["tms"]:
            match = next((tm for tm in tms if to_id(tm) == to_id(name) and tms[tm] > 0), None)
            if match is not None:
                tms[match] -= 1
        candy = candy and not spent["rare_candy"]
        by_gate: dict[tuple[int, str], list[str]] = {}
        for resource, fight, trainer in locked:
            if str(resource["name"]) == "Rare Candy":
                # Said only where it would have counted (not when a played fight already used it).
                if not candy:
                    continue
                candy = False
            elif resource["category"] not in {"move_support", "move_access"} or (
                    resource["category"] == "move_access" and resource.get("method") not in {"tm", "hm"}):
                continue
            by_gate.setdefault((fight, trainer), []).append(_resource_label(resource))
        for (fight, trainer), labels in sorted(by_gate.items()):
            what = ", ".join(labels[:-1]) + " and " + labels[-1] if len(labels) > 1 else labels[0]
            gates.append(f"{what} only once {trainer} (fight {fight}) is beaten")
    filled = replace(
        resources,
        heart_scales=resources.heart_scales if resources.heart_scales is not None else scales,
        tms=resources.tms if resources.tms is not None else tuple(sorted(tms.elements())),
        rare_candy=resources.rare_candy if resources.rare_candy is not None else candy,
    )
    parts = [f"{filled.heart_scales} Heart Scale" + ("" if filled.heart_scales == 1 else "s"),
             "TMs " + (", ".join(filled.tms) if filled.tms else "none"),
             "the Rare Candy" if filled.rare_candy else "no Rare Candy"]
    stated = [name for name, value in (("Heart Scales", resources.heart_scales), ("TMs", resources.tms),
                                       ("Rare Candy", resources.rare_candy)) if value is not None]
    origin = ("the campaign data" + (f" less what {', '.join(sources)} used" if sources else "")
              + "".join(f"; {gate}" for gate in gates))
    if stated:
        origin += f"; {', '.join(stated)} from resources.txt"
    return filled, [f"Bag before this fight: {', '.join(parts)} ({origin})."]


@dataclass(frozen=True)
class Bag:
    """What a fight may spend, after `resources.txt` and `spend`, and what it leaves alone."""

    heart_scales: int
    tms: Mapping[str, int]
    rare_candy: bool
    tutors: frozenset[str]
    # One line per resource the plan does not touch although the run may hold it.
    withheld: tuple[str, ...]


def bag_for(
    sampler: LegalTeamSampler, checkpoint: Any, resources: Resources, spend: Sequence[str],
    locked: Sequence[Mapping[str, Any]] = (),
) -> Bag:
    """The spendable resources of this fight. Spending one needs `resources.txt` to say what is in
    the bag: the progression only knows what a run could have picked up, not what it already used.
    `locked`: resources behind an optional fight the run has not won (`locked_resources`); a tutor among
    them is not free yet."""

    unknown = set(spend) - set(SPENDABLE)
    if unknown:
        raise BoxError(f"cannot spend {', '.join(sorted(unknown))}; choose from {', '.join(SPENDABLE)}")
    obtainable = sampler._single_use_move_inventory(checkpoint)
    tutors = frozenset(
        to_id(str(resource["name"])) for resource in checkpoint.resources
        if resource["category"] == "move_access" and resource.get("method") not in {"tm", "hm"}
        and not any(resource is entry for entry in locked)
    )
    withheld = []

    def stated(name: str, key: str, value: Any) -> Any:
        if value is None:
            raise BoxError(f"--spend {name} needs a '{key}:' line in the resources file (what is in the bag now)")
        return value

    scales = 0
    if "heart-scales" in spend:
        scales = int(stated("heart-scales", "Heart Scales", resources.heart_scales))
        if scales > sampler.heart_scales(checkpoint):
            raise BoxError(f"{scales} Heart Scales, but only {sampler.heart_scales(checkpoint)} can be found "
                           f"before fight {checkpoint.order}")
    elif resources.heart_scales or (resources.heart_scales is None and sampler.heart_scales(checkpoint)):
        withheld.append("Heart Scales")
    tms: Counter[str] = Counter()
    if "tms" in spend:
        for name in stated("tms", "TMs", resources.tms):
            identifier = move_id(sampler, name)
            if identifier not in obtainable:
                names = ", ".join(str(sampler.move_ranking[m]["move_name"]) for m in sorted(obtainable)) or "none"
                raise BoxError(f"TM {name} cannot be found before fight {checkpoint.order} (TMs by then: {names})")
            tms[identifier] += 1
    elif resources.tms or (resources.tms is None and obtainable):
        withheld.append("TMs")
    candy = False
    if "rare-candy" in spend:
        candy = bool(stated("rare-candy", "Rare Candy", resources.rare_candy))
        if candy and not sampler.rare_candy_available(checkpoint):
            raise BoxError(f"the Rare Candy cannot be found before fight {checkpoint.order}")
    elif resources.rare_candy or (resources.rare_candy is None and sampler.rare_candy_available(checkpoint)):
        withheld.append("the Rare Candy")
    return Bag(heart_scales=scales, tms=dict(tms), rare_candy=candy, tutors=tutors, withheld=tuple(withheld))


def real_candidates(
    sampler: LegalTeamSampler, checkpoint: Any, member: RealPokemon, bag: Bag, notes: list[str] | None = None,
) -> list[BoxCandidate]:
    """The ways to bring one real Pokemon to this fight.

    First the form it has at the fight's level cap without spending anything
    (itself, or what it evolves into on the way: evolutions happen as early as
    they can, as in the sampled boxes), then the form a Heart Scale evolution
    reaches, then with the Rare Candy every form one level higher, where that
    changes the species or the moves. `legal` and `relearn` follow its real
    moves (`LegalTeamSampler.move_pools(known_moves=...)`).
    """

    notes = notes if notes is not None else []
    species = canonical_species(sampler, member.species)
    known = tuple(move_id(sampler, move) for move in member.moves)
    cap = int(checkpoint.level_cap)
    if member.level > cap + 1:
        later = (" (an optional fight played after later ones: win those first in the run, or set run.json's "
                 "\"played_after\")") if checkpoint.optional else ""
        raise BoxError(f"{species} is level {member.level}; fight {checkpoint.order}'s level cap is {cap}{later}")
    # A member one level over the cap has had the Rare Candy and keeps its level.
    state = replace(
        checkpoint, level_cap=max(cap, member.level),
        available_move_resources=frozenset(bag.tutors | set(bag.tms)),
    )
    slots = sampler._ability_slots(species)
    slot = next((key for key, name in slots.items() if to_id(name) == to_id(member.ability)), None)
    if slot is None:
        notes.append(
            f"WARNING: {species}'s ability {member.ability} is not one the documentation lists for it "
            f"({', '.join(slots.values())}); it is used as written, and an evolved form takes its first ability"
        )

    def ability_of(form: str) -> str:
        if slot is None and to_id(form) == to_id(species):
            return member.ability
        form_slots = sampler._ability_slots(form)
        key = slot if slot in form_slots else ("1" if "1" in form_slots else sorted(form_slots)[0])
        return str(form_slots[key])

    def outcomes_at(at: Any) -> list[dict[str, Any]]:
        outcomes = sampler._evolution_outcomes(species, at)
        if _has_stat_condition(outcomes):
            outcomes = sampler._stat_branches(outcomes, member.nature, member.ivs)
        return outcomes

    result: list[BoxCandidate] = []
    pools: dict[tuple[str, int], tuple[frozenset[str], frozenset[str]]] = {}

    def add(option: Mapping[str, Any], at: Any, candy: bool) -> None:
        outcome, scales = option["outcome"], int(option["scales"])
        form = str(outcome["species"])
        if scales > bag.heart_scales or any(
            (c.species, c.candy, c.scales) == (form, candy, scales) for c in result
        ):
            return
        legal, relearn = sampler.move_pools(species, outcome, at, member.level, known_moves=known)
        if candy and pools.get((form, scales)) == (legal, relearn):
            return
        if not candy:
            pools[(form, scales)] = (legal, relearn)
        key = member.token if not result else (
            member.token + (":candy" if candy else "") + (":scale" if scales else "") + f":{to_id(form)}"
        )
        result.append(BoxCandidate(
            key=key, token=member.token, species=form, level=int(at.level_cap), candy=candy,
            showdown={
                "name": f"{form} ({member.token})", "species": form, "ability": ability_of(form),
                "nature": member.nature, "level": int(at.level_cap), "ivs": dict(member.ivs),
                "evs": {stat: 0 for stat in STATS},
            },
            legal=tuple(sorted(legal)), sampled_moves=known, caught=species, relearn=tuple(sorted(relearn)),
            scales=scales, catch_level=member.level, path=tuple(outcome["path"]),
        ))

    for outcome in outcomes_at(state):
        for option in sampler.evolution_options(species, outcome, state, member.level, known_moves=known):
            add(option, state, candy=False)
    if bag.rare_candy and member.level <= cap:
        elevated = replace(state, level_cap=cap + 1)
        for outcome in outcomes_at(elevated):
            for option in sampler.evolution_options(species, outcome, elevated, member.level, known_moves=known):
                add(option, elevated, candy=True)
    return result


@dataclass(frozen=True)
class RealUnit:
    """A real box prepared for one fight: the planner's context, the members it may use, the bag, and
    what a reader must know (assumptions, warnings)."""

    context: UnitContext
    members: tuple[RealPokemon, ...]
    bag: Bag
    notes: tuple[str, ...]
    # The level cap it is planned under, and the fight it is played after (an optional fight put off).
    level_cap: int | None = None
    played_after: int | None = None


def with_opponent_ivs(team: Sequence[Mapping[str, Any]], ivs: Mapping[str, Mapping[str, int]], fight: int,
                      notes: list[str]) -> tuple[dict[str, Any], ...]:
    """The opponent's team with the IVs `run.json` gives single members; every other member and
    stat keeps the simulator's 31. A name is a species, "Magikarp 2" the second of two; a name that does
    not fit the team is an error, not ignored."""

    members = [dict(member) for member in team]
    for key, values in ivs.items():
        species, _, number = key.rpartition(" ")
        if not (species and number.isdigit()):
            species, number = key, ""
        matches = [index for index, member in enumerate(members) if to_id(member["species"]) == to_id(species)]
        listing = ", ".join(str(member["species"]) for member in members)
        if not matches:
            raise BoxError(f"run.json: opponent_ivs names {key} for fight {fight}, which has no {species} ({listing})")
        if not number and len(matches) > 1:
            raise BoxError(f"run.json: fight {fight} has {len(matches)} {species}: name them "
                           f"\"{species} 1\" ... \"{species} {len(matches)}\" in opponent_ivs")
        if number and not 1 <= int(number) <= len(matches):
            raise BoxError(f"run.json: opponent_ivs names {key} for fight {fight}, which has {len(matches)} {species}")
        member = members[matches[int(number) - 1 if number else 0]]
        member["ivs"] = {stat: int(values.get(stat, 31)) for stat in ("hp", "atk", "def", "spa", "spd", "spe")}
        shown = " / ".join(f"{member['ivs'][stat]} {stat}" for stat in ("hp", "atk", "def", "spa", "spd", "spe"))
        notes.append(f"Opponent IVs from run.json: {key} ({shown}); the others have 31.")
    return tuple(members)


def real_unit(
    sampler: LegalTeamSampler, unit: FightUnit, members: Sequence[RealPokemon], resources: Resources,
    spend: Sequence[str] = (), max_turns: int = 100, run: Path | None = None, settings: RunSettings | None = None,
) -> RealUnit:
    """`run_all_fights.prepare_unit` for a real box. With `run` (the run folder) the bag comes from the
    campaign data less the played fights' spending where `resources.txt` says nothing, and the
    fight is met as the run meets it (`fight_checkpoint`: an optional fight put off gets the cap and the
    bag of its time). `settings`: the run's `run.json` (default: read from `run`, else the
    defaults), for the battle format and the level caps."""

    settings = settings if settings is not None else (load_settings(run) if run is not None else RunSettings())
    record = read_run(run) if run is not None else None
    checkpoint, after = fight_checkpoint(sampler, unit.fights[0], settings, record)
    notes: list[str] = []
    if after is not None:
        notes.append(f"Played after fight {after} (optional, put off): level cap {checkpoint.level_cap}, and "
                     f"everything obtainable by then.")
    elif checkpoint.level_cap != sampler.checkpoint_state(unit.fights[0]).level_cap:
        notes.append(f"Level cap {checkpoint.level_cap} from run.json (the campaign data says "
                     f"{sampler.checkpoint_state(unit.fights[0]).level_cap}).")
    locked = locked_resources(sampler, checkpoint, record)
    usable = unlocked(checkpoint, locked)
    if run is not None:
        resources, bag_notes = run_resources(sampler, checkpoint, resources, run, after=after, record=record)
        notes += bag_notes
    bag = bag_for(sampler, checkpoint, resources, spend, locked=[entry[0] for entry in locked])
    if bag.withheld:
        notes.append(f"Not used in this plan: {', '.join(bag.withheld)} (--spend allows them).")

    dead = {to_id(name) for name in resources.dead}
    matched: set[str] = set()
    alive = []
    for member in members:
        hits = dead & {to_id(member.species), to_id(member.nickname or "")}
        matched |= hits
        if not hits:
            alive.append(member)
    for name in resources.dead:
        if to_id(name) not in matched:
            notes.append(f"Dead: {name} is not in the box file (nothing to leave out).")
    box = [candidate for member in alive for candidate in real_candidates(sampler, usable, member, bag, notes)]
    if not box:
        raise BoxError("no living Pokemon in the box")

    obtainable = sampler._single_use_move_inventory(checkpoint)
    known_tms = Counter(
        identifier for member in alive for identifier in {move_id(sampler, move) for move in member.moves}
        if identifier in obtainable
    )
    # A TM move may sit on the members that already know it, plus one more per copy in the bag.
    single_use = {move: int(bag.tms.get(move, 0)) + known_tms[move] for move in obtainable}

    inventory = {
        name: (None if count == math.inf else int(count))
        for name, count in sampler._item_inventory(checkpoint).items()
    }
    if resources.items is not None:
        by_id = {to_id(name): name for name in inventory}
        items: dict[str, int | None] = {}
        for name in resources.items:
            if to_id(name) not in by_id:
                raise BoxError(f"item {name} cannot be found before fight {checkpoint.order} "
                               f"(items by then: {', '.join(sorted(inventory)) or 'none'})")
            items[by_id[to_id(name)]] = inventory[by_id[to_id(name)]]
    else:
        # Without a line: everything obtainable by the fight, not what an optional fight not won yet unlocks.
        items = {name: (None if count == math.inf else int(count))
                 for name, count in sampler._item_inventory(usable).items()}
        if items:
            notes.append(f"Held items assumed owned (no 'Items:' line): {', '.join(sorted(items))}.")
    starting_item = "Oran Berry" if "Oran Berry" in items else None

    try:
        fixtures = [fight_fixture(sampler, order, resources.starter) for order in unit.fights]
    except LookupError as error:
        starters = [
            str(variant["when_player_starter"])
            for order in unit.fights
            for variant in sampler.progression["checkpoints"][order - 1].get("trainer_variants") or ()
        ]
        choices = ", ".join(starters[:-1]) + " or " + starters[-1] if len(starters) > 1 else "".join(starters)
        if resources.starter:
            raise BoxError(f"{error}: 'Starter:' is the Pokemon you chose, {choices}; the rival's team follows it "
                           "(fix the 'Starter:' line in the resources file)") from error
        raise BoxError(f"{error}: add 'Starter: <species>' to the resources file ({choices}; the rival's "
                       "team follows it)") from error
    teams = [with_opponent_ivs(load_opponent_team(DEFAULT_DATABASE, fixture)[1], settings.opponent_ivs.get(order, {}),
                               order, notes)
             for order, fixture in zip(unit.fights, fixtures)]
    names = {
        move: str(sampler.move_ranking[move]["move_name"])
        for candidate in box for move in candidate.legal + candidate.relearn
    }
    first_forms: dict[str, BoxCandidate] = {}
    for candidate in box:
        if not candidate.candy and not candidate.scales:
            first_forms.setdefault(candidate.token, candidate)
    placeholder = FightSetup(
        player_team=tuple(
            dict(candidate.showdown) | {"moves": [names[m] for m in candidate.legal[:4]]}
            for candidate in list(first_forms.values())[:6]
        ),
        opponent_team=teams[0], trainer=fixtures[0].trainer, format_id=settings.format, max_turns=max_turns,
        next_battles=tuple((fixture.trainer, team) for fixture, team in zip(fixtures[1:], teams[1:])),
    )
    print(f"[{unit.key} real box] {unit.label}; box: " + ", ".join(candidate_label(c) for c in box), flush=True)
    context = UnitContext(
        unit=unit, box_seed=0, box=box, starter=resources.starter, fixtures=fixtures, opponent_team=teams[0],
        next_battles=placeholder.next_battles, all_opponents=[member for team in teams for member in team],
        names=names, single_use=single_use, items=items, starting_item=starting_item,
        heart_scales=bag.heart_scales, placeholder=placeholder,
    )
    return RealUnit(context=context, members=tuple(alive), bag=bag, notes=tuple(notes),
                    level_cap=int(checkpoint.level_cap), played_after=after)


# ---------------------------------------------------------------------------
# What to do in the game before the fight


def preparation(real: RealUnit, result: Mapping[str, Any]) -> tuple[list[str], dict[str, Any]]:
    """The planned team as steps in the game, and what the plan uses up.

    One line per party member, lead first: level and evolution, every move to
    teach with where it comes from (level-up, tutor, TM, Heart Scale), the
    moves to forget, the held item. Then the resources spent for good.
    """

    # Match planned entries against the chosen party keys (or (name, level)), not box-wide showdown["name"]
    # alone: a same-species Rare Candy variant shares showdown["name"] with its base candidate.
    by_key = {candidate.key: candidate for candidate in real.context.box}
    party = [by_key[key] for key in result.get("party_keys", ()) if key in by_key]
    pool = party if len(party) == len(result["final_setup"]["player_team"]) else real.context.box
    by_name_level = {(str(candidate.showdown["name"]), int(candidate.level)): candidate for candidate in pool}
    candidates = {str(candidate.showdown["name"]): candidate for candidate in pool}
    by_token = {member.token: member for member in real.members}
    names = real.context.names
    lines: list[str] = []
    spent = {"heart_scales": 0, "tms": [], "rare_candy": None}
    for entry in result["final_setup"]["player_team"]:
        candidate = (by_name_level.get((str(entry["name"]), int(entry["level"])))
                     or candidates[str(entry["name"])])
        member = by_token[candidate.token]
        known = set(candidate.sampled_moves)
        steps = []
        # A move an evolution needs and only a Heart Scale brings back comes first: it evolves on the
        # level-up after it knows the move.
        needed = [
            to_id(str(edge["requirements"]["known_move"])) for edge in candidate.path
            if edge["requirements"].get("known_move")
        ] if candidate.scales else []
        needed = [move for move in needed if move not in known]
        for move in needed:
            steps.append(f"relearn {names.get(move, move)} (Heart Scale) before levelling up")
        if candidate.level != member.level:
            steps.append(f"level {member.level} -> {candidate.level}" + (" (Rare Candy)" if candidate.candy else ""))
        if to_id(candidate.species) != to_id(candidate.caught):
            steps.append(f"evolve into {candidate.species}")
        if candidate.candy:
            spent["rare_candy"] = candidate.species
        spent["heart_scales"] += candidate.scales
        final = [to_id(move) for move in entry.get("moves", ())]
        final = ["hiddenpower" if move.startswith("hiddenpower") else move for move in final]
        for move in final:
            if move in known or move in needed:
                continue
            name = names.get(move, move)
            if move not in candidate.legal and move not in candidate.relearn:
                raise RuntimeError(f"{candidate.species} cannot have {name}: not in its move pools")
            if move in candidate.relearn:
                steps.append(f"relearn {name} (Heart Scale)")
                spent["heart_scales"] += 1
            elif move in real.bag.tms:
                steps.append(f"teach {name} (TM)")
                spent["tms"].append(f"{name} ({candidate.species})")
            elif move in real.bag.tutors:
                steps.append(f"teach {name} (tutor)")
            else:
                steps.append(f"learn {name} (level-up)")
        forgotten = [names.get(move, move) for move in candidate.sampled_moves if move not in final]
        if forgotten:
            steps.append(f"forget {', '.join(forgotten)}")
        item = entry.get("item")
        if to_id(item) != to_id(member.item):
            steps.append(f"hold {item}" if item else "hold nothing")
        moves = " / ".join(str(move) for move in entry.get("moves", ()))
        label = member.nickname or member.species
        lines.append(f"{label}: {'; '.join(steps) or 'nothing to change'}.  [{moves}]")
    used = []
    if spent["heart_scales"]:
        used.append(f"{spent['heart_scales']} Heart Scale" + ("s" if spent["heart_scales"] > 1 else ""))
    used += [f"TM {tm}" for tm in spent["tms"]]
    if spent["rare_candy"]:
        used.append(f"the Rare Candy ({spent['rare_candy']})")
    lines.append("Uses up: " + (", ".join(used) if used else "nothing") + ".")
    return lines, spent


# A planned member's name carries its place in the box file: "Yanmega (real-3)".
TOKEN = re.compile(r"\((real-\d+)\)\s*$")


def _move_key(name: str) -> str:
    identifier = to_id(name)
    return "hiddenpower" if identifier.startswith("hiddenpower") else identifier


def check_team(
    planned: Sequence[Mapping[str, Any]], planned_box: Mapping[str, RealPokemon], current: Sequence[RealPokemon],
) -> list[dict[str, Any]]:
    """Each planned member against the box as the game shows it now (an export after preparing).

    `planned` is the fight's `final_setup.player_team` (names carry the box token), `planned_box` the box
    the fight was planned from, by token. A member is found in `current` by its nature and IVs, which
    never change (with a species it can have: the planned form or its form at planning), else by
    nickname, else by species. Then its species, level, ability, held item and
    moves must be the plan's; every difference is one line of `problems`. The simulator plays the plan's
    team, so each difference is a way for the mirror to drift from the game.
    """

    used: set[int] = set()
    rows = []
    for entry in planned:
        token = TOKEN.search(str(entry.get("name", "")))
        before = planned_box.get(token.group(1)) if token else None
        species = str(entry["species"])
        row: dict[str, Any] = {
            "token": token.group(1) if token else None, "species": species,
            "member": before.nickname if before and before.nickname else species,
        }
        free = [member for member in current if member.number not in used]
        # The forms it can have now: the one it was planned from and the one the plan evolves it into.
        forms = {to_id(species)} | ({to_id(before.species)} if before else set())
        match, how = None, None
        if before is not None:
            same = [m for m in free if m.nature == before.nature and dict(m.ivs) == dict(before.ivs)
                    and to_id(m.species) in forms]
            if len(same) > 1 and before.nickname:
                same = [m for m in same if to_id(m.nickname or "") == to_id(before.nickname)]
            if len(same) == 1:
                match, how = same[0], "nature and IVs"
            elif before.nickname:
                named = [m for m in free if to_id(m.nickname or "") == to_id(before.nickname)]
                if len(named) == 1:
                    match, how = named[0], "nickname"
        if match is None:
            # IVs typed by hand (estimated from the stats) may differ between two typings.
            same = [m for m in free if to_id(m.species) in forms]
            if len(same) == 1:
                match, how = same[0], "species"
        if match is None:
            rows.append(row | {"found": False, "problems": ["not found in the export"]})
            continue
        used.add(match.number)
        problems = []
        if to_id(match.species) != to_id(species):
            problems.append(f"is a {match.species}; the plan has {species}")
        if entry.get("level") is not None and match.level != int(entry["level"]):
            problems.append(f"level {match.level}; the plan fights at {entry['level']}")
        if entry.get("ability") and to_id(match.ability) != to_id(entry["ability"]):
            problems.append(f"ability {match.ability}; the plan has {entry['ability']}")
        item, planned_item = match.item or None, entry.get("item") or None
        if to_id(item or "") != to_id(planned_item or ""):
            problems.append(f"holds {item or 'nothing'}; the plan has {planned_item or 'nothing'}")
        want = {_move_key(str(move)): str(move) for move in entry.get("moves", ())}
        have = {_move_key(move): move for move in match.moves}
        missing = [name for key, name in want.items() if key not in have]
        extra = [name for key, name in have.items() if key not in want]
        if missing:
            problems.append(f"does not know {', '.join(missing)}")
        if extra:
            problems.append(f"knows {', '.join(extra)}, which the plan does not have")
        rows.append(row | {"found": True, "matched_by": how, "problems": problems})
    return rows
