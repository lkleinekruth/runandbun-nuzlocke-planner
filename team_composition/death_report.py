"""Where and why our Pokémon die in a finished run: who knocks them out, in which matchups, with what.

Reads a finished run folder (the production run final-v1). Part 1 plays no battle; part 2 replays a sample.

Part 1, every held-out battle of the chosen units. Per unit, under the final team and plan and under the
plan-free default its search started from (the screened party, `start_policy`):
  - deaths per battle by the opponent on the field when ours fell. That is `deathPairs`
    (plan_executor.js): the opponent active at the start of the turn our Pokémon fainted in, so poison
    or a Leech Seed planted earlier counts against whoever is out when it ends us (part 2 separates them);
  - each opponent's share of all deaths, the share of boxes where it is the top killer, and its share of
    first deaths (the death that ends a deathless win);
  - final plan only: by our species (boxes fielding it, deaths per battle where fielded, its top killer);
    per box, the share of its deaths in its most common (ours, theirs) pair and how often that pair
    happens per battle ("the same matchups kill the same members"); for gauntlets, deaths by battle.
  Per-fight figures are means over boxes, each box one number from its held-out battles; +/- 2 SE
  clustered by box, as in the evaluation's reading rule.

Part 2, with --traces N: replays the first N held-out seeds of every box under its final team and plan
(`trace`; each replay is checked against its held-out record: same winner, same deaths) and reads the
cause of each of our faints from the battle log: the opponent's move that dealt the last hit (critical
and super-effective hits marked), or residual damage (poison, Leech Seed, recoil, a trap move, ...).

    python -m team_composition.death_report --run outputs/hpc/final-v1 --units fight27 fight18 fight19-20 \\
        --traces 10 --workers 10 --output outputs/hpc/death-report.md
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import dataclass, field
import json
import math
from pathlib import Path
import re
import statistics
import sys
import time
from typing import Any, Iterator, Mapping, Sequence

from battle_solver.fight_planner import to_id

# heldout.jsonl's labels for the two plan-free defaults, by the start_policy that names the better one.
PLAN_FREE = {"ai-fallback": "screened-ai", "damage-fallback": "screened-damage"}
# Boxes with fewer final-plan deaths than this are left out of the per-box concentration figures.
CONCENTRATION_MIN_DEATHS = 20
# The engine's debug lines that say why a fatal hit was stronger than usual (data/moves.ts).
NOTABLE_DEBUG = {
    "Pursuit damage boost": "hit as we switched out (double power)",
    "Boosted for a faint last turn": "doubled after a faint the turn before",
}


# ---------------------------------------------------------------------------
# Reading the run


def box_folders(unit_folder: Path) -> list[Path]:
    """The unit's box folders in box order (box1, box2, ...)."""

    folders = [path for path in unit_folder.iterdir() if path.is_dir() and re.fullmatch(r"box\d+", path.name)]
    return sorted(folders, key=lambda path: int(path.name[3:]))


def read_heldout(path: Path) -> dict[str, list[dict[str, Any]]]:
    by_policy: dict[str, list[dict[str, Any]]] = defaultdict(list)
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                record = json.loads(line)
                by_policy[record["policy"]].append(record)
    return by_policy


def mean_se(values: Sequence[float]) -> tuple[float, float]:
    """Mean over boxes and its standard error (each box one value: SE clustered by box)."""

    if not values:
        return math.nan, math.nan
    if len(values) == 1:
        return values[0], math.nan
    return statistics.fmean(values), statistics.stdev(values) / math.sqrt(len(values))


def species_of(name: str) -> str:
    """'Seadra (route-107-en' (a protocol nickname) -> 'Seadra'."""

    return name.split(" (")[0].strip()


# ---------------------------------------------------------------------------
# Part 1: deaths by opponent, by our species, by pair


@dataclass
class BoxDeaths:
    """One box's held-out battles under one policy."""

    battles: int = 0
    deaths: int = 0
    errors: int = 0
    deathless_wins: int = 0
    killers: Counter = field(default_factory=Counter)
    first_killers: Counter = field(default_factory=Counter)
    victims: Counter = field(default_factory=Counter)
    pairs: Counter = field(default_factory=Counter)
    pair_battles: Counter = field(default_factory=Counter)
    stage_deaths: Counter = field(default_factory=Counter)

    def add(self, record: Mapping[str, Any]) -> None:
        self.battles += 1
        if record.get("error"):
            self.errors += 1
        pairs = list(record.get("deathPairs") or [])
        self.deaths += len(pairs)
        if record.get("won") and not pairs:
            self.deathless_wins += 1
        for index, pair in enumerate(pairs):
            ours, theirs = pair.split("|", 1)
            self.killers[theirs] += 1
            self.victims[ours] += 1
            self.pairs[pair] += 1
            if index == 0:
                self.first_killers[theirs] += 1
        for pair in set(pairs):
            self.pair_battles[pair] += 1
        stages = record.get("stages") or []
        before = 0
        for number, stage in enumerate(stages, start=1):
            fainted = len(stage.get("playerFainted") or [])
            self.stage_deaths[number] += fainted - before
            before = fainted


def tally(records: Sequence[Mapping[str, Any]]) -> BoxDeaths:
    box = BoxDeaths()
    for record in records:
        box.add(record)
    return box


@dataclass
class UnitData:
    unit: str
    label: str
    optional: bool
    boxes: list[int]
    opponents: list[dict[str, Any]]          # every battle's trainer Pokémon, with their trainer and battle
    final: list[BoxDeaths]
    plan_free: list[BoxDeaths]
    fielded: list[set[str]]                   # our final team's species ids per box
    tiers: Counter
    names: dict[str, str] = field(default_factory=dict)   # species id -> display name, our side


def load_unit(run: Path, unit: str) -> UnitData:
    folder = run / unit
    boxes, final, plan_free, fielded = [], [], [], []
    tiers: Counter = Counter()
    names: dict[str, str] = {}
    label, optional, opponents = unit, False, []
    for box_folder in box_folders(folder):
        results = json.loads((box_folder / "results.json").read_text(encoding="utf-8"))
        heldout = read_heldout(box_folder / "heldout.jsonl")
        if not opponents:
            label, optional = results.get("label", unit), bool(results.get("optional"))
            setup = results["final_setup"]
            battles = [(setup.get("trainer", ""), setup["opponent_team"])]
            battles += [(nxt.get("trainer", ""), nxt["opponent_team"]) for nxt in setup.get("next_battles") or []]
            opponents = [
                {**member, "trainer": trainer, "battle": number}
                for number, (trainer, team) in enumerate(battles, start=1) for member in team
            ]
        boxes.append(int(box_folder.name[3:]))
        final.append(tally(heldout["final"]))
        plan_free.append(tally(heldout[PLAN_FREE[results["start_policy"]]]))
        team = results["final_setup"]["player_team"]
        fielded.append({to_id(member["species"]) for member in team})
        names.update({to_id(member["species"]): member["species"] for member in team})
        tiers[results.get("tier", "?")] += 1
    return UnitData(unit, label, optional, boxes, opponents, final, plan_free, fielded, tiers, names)


def per_battle(boxes: Sequence[BoxDeaths], count: callable) -> tuple[float, float]:
    return mean_se([count(box) / box.battles for box in boxes if box.battles])


def killer_rows(boxes: Sequence[BoxDeaths], opponents: Sequence[str]) -> list[dict[str, Any]]:
    total = sum(box.deaths for box in boxes)
    first_total = sum(sum(box.first_killers.values()) for box in boxes)
    with_deaths = [box for box in boxes if box.deaths]
    rows = []
    names = list(opponents) + sorted({k for box in boxes for k in box.killers} - set(opponents))
    for name in names:
        mean, se = per_battle(boxes, lambda box, name=name: box.killers[name])
        killed = sum(box.killers[name] for box in boxes)
        top = sum(1 for box in with_deaths if box.killers.most_common(1)[0][0] == name)
        first = sum(box.first_killers[name] for box in boxes)
        rows.append({
            "opponent": name, "deaths_per_battle": mean, "se": se,
            "share": killed / total if total else math.nan,
            "top_in_boxes": top / len(with_deaths) if with_deaths else math.nan,
            "first_death_share": first / first_total if first_total else math.nan,
        })
    return rows


def victim_rows(data: UnitData, limit: int) -> list[dict[str, Any]]:
    total = sum(box.deaths for box in data.final)
    species = sorted({s for team in data.fielded for s in team})
    rows = []
    for name in species:
        boxes = [box for box, team in zip(data.final, data.fielded) if name in team]
        died = sum(box.victims[name] for box in boxes)
        killers: Counter = Counter()
        for box in boxes:
            for pair, count in box.pairs.items():
                ours, theirs = pair.split("|", 1)
                if ours == name:
                    killers[theirs] += count
        mean, se = per_battle(boxes, lambda box, name=name: box.victims[name])
        top = killers.most_common(1)
        opponents = {to_id(member["species"]): member["species"] for member in data.opponents}
        rows.append({
            "species": data.names.get(name, name), "boxes": len(boxes), "deaths_where_fielded": mean, "se": se,
            "share": died / total if total else math.nan,
            "top_killer": opponents.get(top[0][0], top[0][0]) if top else "-",
            "top_killer_share": top[0][1] / died if died else math.nan,
        })
    rows.sort(key=lambda row: -row["share"])
    return rows[:limit]


def concentration(boxes: Sequence[BoxDeaths]) -> dict[str, Any]:
    """Per box with enough deaths: its most common pair's share of the box's deaths and its rate per battle."""

    shares, rates, killer_shares = [], [], []
    for box in boxes:
        if box.deaths < CONCENTRATION_MIN_DEATHS:
            continue
        pair, count = box.pairs.most_common(1)[0]
        shares.append(count / box.deaths)
        rates.append(box.pair_battles[pair] / box.battles)
        killer_shares.append(box.killers.most_common(1)[0][1] / box.deaths)
    if not shares:
        return {"boxes": 0}
    return {
        "boxes": len(shares),
        "top_pair_share_mean": statistics.fmean(shares), "top_pair_share_median": statistics.median(shares),
        "top_pair_rate_mean": statistics.fmean(rates), "top_pair_rate_median": statistics.median(rates),
        "top_killer_share_mean": statistics.fmean(killer_shares),
    }


def summary(boxes: Sequence[BoxDeaths]) -> dict[str, Any]:
    deaths = per_battle(boxes, lambda box: box.deaths)
    deathless = per_battle(boxes, lambda box: box.deathless_wins)
    return {
        "boxes": len(boxes), "battles": sum(box.battles for box in boxes),
        "errors": sum(box.errors for box in boxes),
        "deaths_per_battle": deaths[0], "deaths_se": deaths[1],
        "deathless": deathless[0], "deathless_se": deathless[1],
    }


def stage_rows(boxes: Sequence[BoxDeaths]) -> list[dict[str, Any]]:
    stages = sorted({stage for box in boxes for stage in box.stage_deaths})
    rows = []
    for stage in stages:
        mean, se = per_battle(boxes, lambda box, stage=stage: box.stage_deaths[stage])
        rows.append({"battle": stage, "deaths_per_battle": mean, "se": se})
    return rows


# ---------------------------------------------------------------------------
# Part 2: what dealt the last hit


def faint_causes(log: Sequence[str]) -> list[dict[str, Any]]:
    """Our faints in a battle log (player side p1), in order, each with what dealt the fatal damage.

    kind "move": a move's hit (`by` its user, "ours" if our own move hurt us, `move`, `crit`, `super`,
    `notes`: NOTABLE_DEBUG's reasons the hit was stronger, e.g. Pursuit on our switch-out);
    kind "residual": damage marked `[from] X` (poison, Leech Seed, recoil, a trap move, an ability ...),
    `source` X and `by` the opponent named in `[of]`, if any; kind "other": no fatal damage line
    (a self-KO move of ours, Destiny Bond, ...), `move` the last move used and `by` its user.
    """

    causes: list[dict[str, Any]] = []
    last_move: tuple[str, str, str] | None = None     # (side, user species, move)
    crits: set[str] = set()
    supers: set[str] = set()
    notes: list[str] = []
    pending: dict[str, dict[str, Any]] = {}
    for line in log:
        parts = line.split("|")
        if len(parts) < 3:
            continue
        kind = parts[1]
        if kind == "move" and len(parts) >= 4:
            side, user = parts[2].split(": ", 1) if ": " in parts[2] else (parts[2], parts[2])
            last_move = (side[:2], species_of(user), parts[3])
            crits, supers, notes = set(), set(), []
        elif kind == "debug" and parts[2] in NOTABLE_DEBUG:
            notes.append(NOTABLE_DEBUG[parts[2]])
        elif kind in ("-crit", "-supereffective") and parts[2].startswith("p1"):
            (crits if kind == "-crit" else supers).add(parts[2].split(": ", 1)[-1])
        elif kind == "-damage" and parts[2].startswith("p1") and len(parts) >= 4 and parts[3].startswith("0"):
            name = parts[2].split(": ", 1)[-1]
            extra = parts[4:]
            source = next((p[len("[from] "):] for p in extra if p.startswith("[from] ")), None)
            of = next((species_of(p.split(": ", 1)[-1]) for p in extra if p.startswith("[of] p2")), None)
            if source is not None:
                pending[name] = {"kind": "residual", "source": source, "by": of}
            elif last_move is not None:
                side, user, move = last_move
                pending[name] = {
                    "kind": "move", "by": user if side == "p2" else "ours", "move": move,
                    "crit": name in crits, "super": name in supers, "notes": sorted(set(notes)),
                }
            else:
                pending[name] = {"kind": "other", "move": None, "by": None}
        elif kind == "faint" and parts[2].startswith("p1"):
            name = parts[2].split(": ", 1)[-1]
            cause = pending.pop(name, None)
            if cause is None:
                side, user, move = last_move if last_move else (None, None, None)
                cause = {"kind": "other", "move": move, "by": user if side == "p2" else ("ours" if side else None)}
            causes.append({"victim": to_id(species_of(name)), **cause})
    return causes


def cause_label(cause: Mapping[str, Any]) -> str:
    if cause["kind"] == "move":
        return f"{cause['by']}: {cause['move']}" if cause["by"] != "ours" else f"our own {cause['move']}"
    if cause["kind"] == "other" and cause.get("by") == "ours":
        return f"our own {cause['move']} (self-KO, no damage line)"
    if cause["kind"] == "other" and cause.get("by"):
        return f"{cause['by']}: {cause['move']} (no damage line)"
    if cause["kind"] == "residual":
        raw = cause["source"]
        source = re.sub(r"^(move|item|ability): ", "", raw)
        source = {"psn": "poison", "tox": "poison", "brn": "burn"}.get(source, source)
        if raw.startswith("move: "):
            source += " (trap or delayed damage)"
        return f"{source} ({cause['by']})" if cause.get("by") else source
    return f"no damage line (last move {cause.get('move')})"


@dataclass
class TraceTally:
    battles: int = 0
    mismatches: int = 0
    deaths: int = 0
    causes: Counter = field(default_factory=Counter)
    crits: Counter = field(default_factory=Counter)
    supers: Counter = field(default_factory=Counter)
    kinds: Counter = field(default_factory=Counter)
    notes: Counter = field(default_factory=Counter)         # (cause label, NOTABLE_DEBUG reason)
    mismatch_examples: list = field(default_factory=list)


def trace_unit(run: Path, unit: str, per_box: int, workers: int, batch_boxes: int = 50) -> TraceTally:
    """Replays the first `per_box` final-plan held-out seeds of each box and tallies the fatal hits."""

    from battle_solver.fight_planner import ExecutorPool, FightPlan, FightSetup, policy_spec

    folders = box_folders(run / unit)
    tally_ = TraceTally()
    first = json.loads((folders[0] / "results.json").read_text(encoding="utf-8"))
    started = time.time()
    with ExecutorPool(FightSetup.from_json(first["final_setup"]), workers=workers, chunk_size=1) as pool:
        for start in range(0, len(folders), batch_boxes):
            payloads, expected = [], []
            for folder in folders[start:start + batch_boxes]:
                results = json.loads((folder / "results.json").read_text(encoding="utf-8"))
                setup = FightSetup.from_json(results["final_setup"]).to_json()
                plan = FightPlan.from_json(json.loads((folder / "plan.json").read_text(encoding="utf-8")))
                policy = policy_spec(plan)
                records = read_heldout(folder / "heldout.jsonl")["final"][:per_box]
                for record in records:
                    payloads.append({"policy": policy, "seed": record["seed"], "setup": setup})
                    expected.append((folder.name, record))
            responses = pool.request_many("trace", payloads)
            for (box, record), response in zip(expected, responses):
                result = response["result"]
                tally_.battles += 1
                same = (bool(result.get("won")) == bool(record.get("won"))
                        and list(result.get("deathPairs") or []) == list(record.get("deathPairs") or []))
                if not same:
                    tally_.mismatches += 1
                    if len(tally_.mismatch_examples) < 5:
                        tally_.mismatch_examples.append({"box": box, "seed": record["seed"]})
                    continue
                for cause in faint_causes(result.get("log") or []):
                    label = cause_label(cause)
                    tally_.deaths += 1
                    tally_.causes[label] += 1
                    tally_.kinds[cause["kind"]] += 1
                    if cause.get("crit"):
                        tally_.crits[label] += 1
                    if cause.get("super"):
                        tally_.supers[label] += 1
                    for note in cause.get("notes") or []:
                        tally_.notes[(label, note)] += 1
            done = min(start + batch_boxes, len(folders))
            print(f"  {unit}: traced {done}/{len(folders)} boxes, {tally_.battles} battles, "
                  f"{tally_.mismatches} mismatches, {time.time() - started:.0f} s", flush=True)
    return tally_


# ---------------------------------------------------------------------------
# Report


def pct(value: float, digits: int = 1) -> str:
    return "-" if value is None or (isinstance(value, float) and math.isnan(value)) else f"{100 * value:.{digits}f}%"


def num(value: float, se: float | None = None, digits: int = 2) -> str:
    if value is None or math.isnan(value):
        return "-"
    if se is None or math.isnan(se):
        return f"{value:.{digits}f}"
    return f"{value:.{digits}f} ± {2 * se:.{digits}f}"


def set_text(member: Mapping[str, Any]) -> str:
    moves = " / ".join(member.get("moves") or [])
    return f"Lv {member.get('level')}, {member.get('item') or 'no item'}, {member.get('ability')}; {moves}"


def unit_section(data: UnitData, traced: TraceTally | None, victims: int) -> tuple[str, dict[str, Any]]:
    final, free = summary(data.final), summary(data.plan_free)
    ids = [to_id(member["species"]) for member in data.opponents]
    final_rows = {row["opponent"]: row for row in killer_rows(data.final, ids)}
    free_rows = {row["opponent"]: row for row in killer_rows(data.plan_free, ids)}
    lines = [
        f"## {data.label} ({data.unit}{', optional' if data.optional else ''})",
        "",
        f"- {final['boxes']} boxes, {final['battles']:,} final-plan held-out battles "
        f"(tiers: {', '.join(f'{k} {v}' for k, v in sorted(data.tiers.items()))}); errored battles: "
        f"{final['errors']} final, {free['errors']} plan-free.",
        f"- Deaths per battle: final plan **{num(final['deaths_per_battle'], final['deaths_se'])}**, plan-free "
        f"default {num(free['deaths_per_battle'], free['deaths_se'])}. Deathless: final {pct(final['deathless'])}, "
        f"plan-free {pct(free['deathless'])}.",
        "",
        "### Who knocks our Pokémon out",
        "",
        "The opponent on the field at the start of the turn ours fainted in. Deaths per battle ± 2 SE "
        "(clustered by box); share of all deaths; share of boxes where it is the top killer; share of first "
        "deaths (the death that ends a deathless win).",
        "",
        "| opponent | set | final: deaths/battle | share | top in boxes | first deaths | plan-free: deaths/battle | share |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    order = sorted(final_rows, key=lambda name: -final_rows[name]["deaths_per_battle"])
    sets = {to_id(member["species"]): member for member in data.opponents}
    multi = len({member["battle"] for member in data.opponents}) > 1
    for name in order:
        row, other = final_rows[name], free_rows.get(name, {})
        member = sets.get(name)
        species = member["species"] if member else name
        if member and multi:
            species += f" (battle {member['battle']})"
        lines.append(
            f"| {species} | {set_text(member) if member else '-'} | {num(row['deaths_per_battle'], row['se'])} | "
            f"{pct(row['share'])} | {pct(row['top_in_boxes'])} | {pct(row['first_death_share'])} | "
            f"{num(other.get('deaths_per_battle', math.nan), other.get('se'))} | {pct(other.get('share', math.nan))} |"
        )
    stages = stage_rows(data.final)
    if len(stages) > 1:
        free_stages = {row["battle"]: row for row in stage_rows(data.plan_free)}
        lines += ["", "### Deaths by battle of the gauntlet", "",
                  "| battle | final: deaths/battle | plan-free: deaths/battle |", "|---|---:|---:|"]
        for row in stages:
            other = free_stages.get(row["battle"], {})
            lines.append(f"| {row['battle']} | {num(row['deaths_per_battle'], row['se'])} | "
                         f"{num(other.get('deaths_per_battle', math.nan), other.get('se'))} |")
    victim_table = victim_rows(data, victims)
    lines += [
        "", "### Who dies (final plan)", "",
        "Our species by share of all deaths; deaths per battle in the boxes that field it; its most common killer "
        "and that killer's share of its deaths.", "",
        "| our species | boxes fielding it | deaths/battle where fielded | share of deaths | top killer |",
        "|---|---:|---:|---:|---|",
    ]
    for row in victim_table:
        lines.append(f"| {row['species']} | {row['boxes']} | {num(row['deaths_where_fielded'], row['se'])} | "
                     f"{pct(row['share'])} | {row['top_killer']} ({pct(row['top_killer_share'], 0)}) |")
    conc = concentration(data.final)
    if conc["boxes"]:
        lines += [
            "", "### Are the deaths the same matchup every time? (final plan)", "",
            f"Over the {conc['boxes']} boxes with at least {CONCENTRATION_MIN_DEATHS} deaths in their held-out "
            f"battles: the box's most common (ours, theirs) pair holds on average {pct(conc['top_pair_share_mean'])} "
            f"of its deaths (median {pct(conc['top_pair_share_median'])}) and happens in "
            f"{pct(conc['top_pair_rate_mean'])} of its battles (median {pct(conc['top_pair_rate_median'])}); "
            f"its top killer holds {pct(conc['top_killer_share_mean'])} of its deaths.",
        ]
    payload: dict[str, Any] = {
        "unit": data.unit, "label": data.label, "final": final, "plan_free": free,
        "killers_final": [final_rows[name] for name in order],
        "killers_plan_free": [free_rows[name] for name in order if name in free_rows],
        "stages_final": stages, "victims_final": victim_table, "concentration_final": conc,
    }
    if traced is not None:
        lines += trace_lines(traced)
        payload["traces"] = {
            "battles": traced.battles, "mismatches": traced.mismatches, "deaths": traced.deaths,
            "causes": dict(traced.causes.most_common()), "crits": dict(traced.crits), "super": dict(traced.supers),
            "kinds": dict(traced.kinds), "mismatch_examples": traced.mismatch_examples,
            "notes": [{"cause": label, "note": note, "deaths": count}
                      for (label, note), count in traced.notes.most_common()],
        }
    return "\n".join(lines), payload


def trace_lines(traced: TraceTally, limit: int = 15) -> list[str]:
    deaths = traced.deaths or 1
    crit = sum(traced.crits.values())
    lines = [
        "", "### What dealt the last hit (final plan, replayed sample)", "",
        f"- {traced.battles:,} replayed battles (the first held-out seeds of each box), {traced.mismatches} not "
        f"identical to their held-out record (left out), {traced.deaths:,} deaths.",
        f"- By kind: a move's hit {pct(traced.kinds['move'] / deaths)}, residual damage "
        f"{pct(traced.kinds['residual'] / deaths)}, other {pct(traced.kinds['other'] / deaths)}. "
        f"A critical hit dealt {pct(crit / deaths)} of the fatal hits.",
        "",
        "| cause | share of deaths | of them critical | of them super effective |",
        "|---|---:|---:|---:|",
    ]
    for label, count in traced.causes.most_common(limit):
        lines.append(f"| {label} | {pct(count / deaths)} | {pct(traced.crits[label] / count, 0)} | "
                     f"{pct(traced.supers[label] / count, 0)} |")
    rest = traced.deaths - sum(count for _, count in traced.causes.most_common(limit))
    if rest:
        lines.append(f"| all other causes | {pct(rest / deaths)} | | |")
    if traced.notes:
        lines += ["", "Fatal hits stronger than usual, by the engine's own debug line:", ""]
        for (label, note), count in traced.notes.most_common():
            lines.append(f"- {label}: {note} in {pct(count / traced.causes[label])} of its kills "
                         f"({pct(count / deaths)} of all deaths).")
    return lines


def build_report(run: Path, units: Sequence[str], traces: int, workers: int,
                 victims: int = 12) -> tuple[str, dict[str, Any]]:
    sections, payloads = [], []
    for unit in units:
        print(f"{unit}: reading held-out battles", flush=True)
        data = load_unit(run, unit)
        traced = trace_unit(run, unit, traces, workers) if traces else None
        section, payload = unit_section(data, traced, victims)
        sections.append(section)
        payloads.append(payload)
    header = [
        "# Where and why our Pokémon die",
        "",
        f"Run: `{run.as_posix()}`. Built by `team_composition/death_report.py` "
        f"(units {', '.join(units)}; {traces} replayed seeds per box).",
        "",
        "- *final* = the run's final team and plan on its 1,000 held-out battles per box (without the online "
        "engine, as in the main figures); *plan-free* = the screened party under the plan-free default its "
        "search started from, on the same seeds.",
        "- A killer is the opponent on the field at the start of the turn our Pokémon fainted in, so residual "
        "damage counts against whoever is out; the replayed sample separates it.",
    ]
    return "\n".join(header) + "\n\n" + "\n\n".join(sections) + "\n", {"run": run.as_posix(), "units": payloads}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", type=Path, required=True, help="finished run folder (e.g. outputs/hpc/final-v1)")
    parser.add_argument("--units", nargs="+", required=True, help="unit folders, e.g. fight27 fight19-20")
    parser.add_argument("--traces", type=int, default=0,
                        help="replay this many final-plan held-out seeds per box to read the fatal hits (0 = off)")
    parser.add_argument("--workers", type=int, default=4, help="executor processes for --traces")
    parser.add_argument("--victims", type=int, default=12, help="rows of the our-species table")
    parser.add_argument("--output", type=Path, required=True, help="markdown report; a .json beside it")
    args = parser.parse_args(argv)
    report, payload = build_report(args.run, args.units, args.traces, args.workers, args.victims)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(report, encoding="utf-8")
    args.output.with_suffix(".json").write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
    print(f"wrote {args.output}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
