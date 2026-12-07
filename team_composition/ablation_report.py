"""The evaluation report: the baselines, the parts the final run measures itself, and the ablation arms.

Reads finished run folders (fetched with `hpc/sync_down.sh`) and plays no battle:

  --run      the frozen version's run (the production run final-v1): every unit's results.json, engine.json
  --extras   its extra battles (`run_all_fights.py --extras-of`): the baseline grid and, where the
             hard tier picked another party, the first party's searched team and plan
  --arm      NAME=FOLDER, once per ablation arm (`run_all_fights.py --ablation NAME`); the same NAME
             again for its extension's folder

Reading rule, fixed in advance. The box is the unit of analysis: per (fight unit, box) one
number per metric, from that unit's 1,000 held-out battles. A per-fight figure is the mean over boxes;
a pooled figure (all units, or one tier) is the mean over every (unit, box) in it. Standard errors are
clustered by box (a box's units share its Pokémon): for a per-fight figure that is the standard error
of the mean over boxes. A difference "counts" when mean +/- 2 SE excludes 0.

- Baselines (sub-question 1), over every box of the run: the eight plan-free cells (team: the run's
  screened party or the six highest base stat totals; moves: the screen's calc-picked ones or the
  game's default; policy: the trainer AI's clicks or the highest-damage move) and the final plan.
- The run's own parts, over every box: the online engine (its 30 seeds, paired with the plan; where a
  simulator error aborted battles, also without those seeds), the party restarts (final team and plan minus the first party's, same held-out seeds), the search rounds
  (each round's 300-battle check minus the one before, where the round ran), tiers and core-hours.
- Ablation arms, over the boxes each arm planned: arm minus reference per unit, where the reference is
  the run's first party's searched team and plan (the run's final one unless the hard tier picked
  another party). Pooled and per-tier figures use the boxes the arm planned every unit of (boxes
  1-100); per-fight figures every box the arm planned. Removing a part "hurts" when the pooled
  nuzlocke value difference counts below 0, "helps" when it counts above 0, else "no measurable
  effect". The budget arms give value against core-hours. Extension: on a fight that is hard in at
  least half of an arm's boxes and whose value difference's 2 SE is wider than 0.02, the arm also
  plans that fight in boxes 101-300 (a second folder under the same NAME).

Metrics: nuzlocke value (win soft-score x 0.75 per death, the planner's objective, at 0.75 for every
arm), deathless win rate, win rate with at most two deaths, win rate, our deaths per battle.

    python -m team_composition.ablation_report --run outputs/hpc/final-v1 --extras outputs/hpc/final-v1-extras \\
        --arm no-moves=outputs/hpc/abl-no-moves ... --output outputs/hpc/ablation-report.md
"""

from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
import sys
from typing import Any, Iterable, Mapping, Sequence

from battle_solver.fight_planner import summarize

METRICS = (
    ("value", "nuzlocke value"), ("deathless", "deathless wins"), ("within2", "wins with <= 2 deaths"),
    ("win", "wins"), ("deaths", "deaths per battle"),
)
CELLS = tuple(f"{team}-{moves}-{policy}" for team in ("naive", "screened") for moves in ("default", "calc")
              for policy in ("ai", "damage"))
TIERS = ("trivial", "searched", "hard")
EXTENSION_HALF_WIDTH = 0.02
UNIT_PATH = re.compile(r"^(fight[\d-]+)$")


def within(score: Mapping[str, Any], deaths: int) -> float:
    table = score["win_within_deaths"]
    # A party of k members has keys 0..k-1; past them every win counts.
    return float(table[str(deaths)]) if str(deaths) in table else float(score["win_rate"])


def metrics(score: Mapping[str, Any]) -> dict[str, float]:
    return {
        "value": float(score["nuzlocke_value"]), "deathless": within(score, 0), "within2": within(score, 2),
        "win": float(score["win_rate"]), "deaths": float(score["mean_player_fainted"]),
    }


def difference(after: Mapping[str, float], before: Mapping[str, float]) -> dict[str, float]:
    return {key: after[key] - before[key] for key in after}


@dataclass(frozen=True)
class Estimate:
    mean: float
    se: float
    boxes: int
    units: int

    def counts(self) -> bool:
        return math.isfinite(self.se) and abs(self.mean) > 2 * self.se

    def text(self, digits: int = 3, signed: bool = True) -> str:
        if not self.units:
            return "-"
        mean = f"{self.mean:+.{digits}f}" if signed else f"{self.mean:.{digits}f}"
        spread = f"{2 * self.se:.{digits}f}" if math.isfinite(self.se) else "?"
        return f"{mean} ± {spread}" + ("*" if signed and self.counts() else "")


def clustered(per_box: Mapping[int, Sequence[float]]) -> Estimate:
    """Mean over every value, SE clustered by box (the ratio estimator's linearisation)."""

    boxes = [box for box, values in per_box.items() if values]
    sums = [sum(per_box[box]) for box in boxes]
    counts = [len(per_box[box]) for box in boxes]
    total = sum(counts)
    if not total:
        return Estimate(0.0, math.inf, 0, 0)
    mean = sum(sums) / total
    n = len(boxes)
    if n < 2:
        return Estimate(mean, math.inf, n, total)
    spread = sum((s - mean * c) ** 2 for s, c in zip(sums, counts))
    return Estimate(mean, math.sqrt(n / (n - 1) * spread) / total, n, total)


def estimates(rows: Iterable[tuple[int, Mapping[str, float]]]) -> dict[str, Estimate]:
    """rows: (box, {metric: value}) -> {metric: Estimate}."""

    per_metric: dict[str, dict[int, list[float]]] = defaultdict(lambda: defaultdict(list))
    for box, values in rows:
        for key, value in values.items():
            per_metric[key][box].append(value)
    return {key: clustered(per_box) for key, per_box in per_metric.items()}


# ---------------------------------------------------------------------------
# Loading


def unit_folders(run: Path) -> dict[tuple[str, int], Path]:
    """(unit key, box) -> folder, for every unit folder of a run."""

    found = {}
    for unit_dir in sorted(run.iterdir()) if run.is_dir() else ():
        if not UNIT_PATH.match(unit_dir.name):
            continue
        for box_dir in unit_dir.iterdir():
            if box_dir.name.startswith("box") and box_dir.name[3:].isdigit():
                found[(unit_dir.name, int(box_dir.name[3:]))] = box_dir
    return found


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class UnitRun:
    """One (unit, box) of the frozen run, with what the report needs."""

    unit: str
    box: int
    label: str
    tier: str
    final: dict[str, float]
    screened: dict[str, dict[str, float]]
    reference: dict[str, float] | None
    restart_gain: float | None
    checks: list[dict[str, Any]]
    stop: float
    core_hours: float
    restart_core_hours: float
    engine: dict[str, Any] | None
    engine_core_hours: float
    extras: dict[str, Any] | None
    # Engine minus plan without the seeds a simulator error aborted; only for units that had one.
    engine_clean: dict[str, Any] | None = None


def core_hours(seconds: float, workers: int) -> float:
    return seconds * max(1, workers) / 3600


def aborted_battles(engine: Mapping[str, Any]) -> int:
    return int(engine["engine"].get("errors") or 0) + int(engine["plan"].get("errors") or 0)


def engine_without_aborted(folder: Path, opponents: int) -> dict[str, Any] | None:
    """Engine minus plan on a gated unit's engine seeds where neither battle aborted with a simulator error.

    In fight 5, Metronome calling Imprison disables our moves hidden, the executor's choice is
    rejected and the battle aborts; it then counts as a loss with no deaths, and one rollout that hits the
    case aborts the whole engine battle. The engine's battles are in `engine/journal.jsonl`, the plan's on
    the same seeds in `heldout.jsonl` (policy "final"). None when no seed is left."""

    journal = {}
    for line in (folder / "engine" / "journal.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            journal[record["seed"]] = record
    plan = {}
    with (folder / "heldout.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                record = json.loads(line)
                if record.get("policy") == "final" and record["seed"] in journal:
                    plan[record["seed"]] = record
    seeds = [seed for seed in sorted(journal)
             if seed in plan and not journal[seed].get("error") and not plan[seed].get("error")]
    if not seeds:
        return None
    engine = metrics(summarize([journal[seed] for seed in seeds], opponents).to_dict())
    planned = metrics(summarize([plan[seed] for seed in seeds], opponents).to_dict())
    return {**difference(engine, planned), "seeds": len(seeds)}


def load_run(run: Path, extras: Path | Sequence[Path] | None) -> dict[tuple[str, int], UnitRun]:
    units = {}
    # Several extras folders (a rerun of failed units beside the cluster's run): a unit's extras.json comes
    # from whichever folder has one.
    extra_folders: dict[tuple[str, int], Path] = {}
    for folder in ([extras] if isinstance(extras, Path) else list(extras or ())):
        for key, unit_folder in unit_folders(folder).items():
            if (unit_folder / "extras.json").exists() or key not in extra_folders:
                extra_folders[key] = unit_folder
    for key, folder in unit_folders(run).items():
        path = folder / "results.json"
        if not path.exists():
            continue
        result = read_json(path)
        restarts = result.get("party_restarts") or []
        chosen = restarts[-1]["chosen"] if restarts else 0
        extra = None
        if key in extra_folders and (extra_folders[key] / "extras.json").exists():
            extra = read_json(extra_folders[key] / "extras.json")
        final = metrics(result["reports"][1]["score"])
        reference: dict[str, float] | None = final
        restart_gain: float | None = 0.0 if result["tier"] == "hard" else None
        if chosen:
            if extra is None or extra["reference"]["party"] != "first":
                reference, restart_gain = None, None
            else:
                reference = metrics(extra["reference"]["score"])
                restart_gain = extra["reference"]["final_minus_cell"]["nuzlocke_value_difference"]
        engine = read_json(folder / "engine.json") if (folder / "engine.json").exists() else None
        engine_clean = None
        if engine and aborted_battles(engine):
            score = result["reports"][1]["score"]
            # The plan's 1,000 held-out battles remove someone, so this gives the fight's opponent count.
            opponents = round(score["mean_removed"] / score["removed_fraction"])
            engine_clean = engine_without_aborted(folder, opponents)
        workers = int(result.get("workers") or 1)
        units[key] = UnitRun(
            unit=key[0], box=key[1], label=result["label"], tier=result["tier"], final=final,
            screened={policy: metrics(score) for policy, score in result["screened_policies"].items()},
            reference=reference, restart_gain=restart_gain, checks=list(result.get("checks") or []),
            stop=float(result["budget"]["stop_deathless"]),
            core_hours=core_hours(result["seconds"], workers),
            restart_core_hours=core_hours(result.get("timings", {}).get("party_restarts", 0.0), workers),
            engine=engine,
            engine_core_hours=core_hours(engine["seconds_this_session"], int(engine.get("workers") or workers))
            if engine else 0.0,
            extras=extra,
            engine_clean=engine_clean,
        )
    return units


def load_arm(folder: Path) -> dict[tuple[str, int], dict[str, Any]]:
    arm = {}
    for key, unit_folder in unit_folders(folder).items():
        path = unit_folder / "results.json"
        if path.exists():
            result = read_json(path)
            arm[key] = {"final": metrics(result["reports"][1]["score"]), "tier": result["tier"],
                        "core_hours": core_hours(result["seconds"], int(result.get("workers") or 1)),
                        "ablation": result["budget"].get("ablation", "none")}
    return arm


# ---------------------------------------------------------------------------
# Sections


def unit_order(units: Iterable[str]) -> list[str]:
    return sorted(set(units), key=lambda key: int(re.findall(r"\d+", key)[0]))


def column_metrics(entry: UnitRun, column: str) -> dict[str, float] | None:
    """A baseline column's metrics for one unit: a grid cell, or "final"; None when not played (yet)."""

    if column == "final":
        return entry.final
    if column.startswith("screened-calc-"):
        return entry.screened["ai-fallback" if column.endswith("-ai") else "damage-fallback"]
    if entry.extras and column in entry.extras["cells"]:
        return metrics(entry.extras["cells"][column]["score"])
    return None


def baseline_section(run: Mapping[tuple[str, int], UnitRun]) -> tuple[list[str], dict[str, Any]]:
    lines = ["## Baselines (sub-question 1)", "",
             "Per fight, mean over boxes. Cells: team-moves-policy (naive = six highest base stat totals,",
             "screened = the run's party screen; default = the game's moves, calc = the screen's; ai = the trainer",
             "AI's clicks for our side, damage = highest-damage move), then the planner's final team and plan.", ""]
    data: dict[str, Any] = {}
    columns = list(CELLS) + ["final"]
    for metric, title in METRICS[1:]:
        lines += [f"### {title}", "", "| fight | boxes | " + " | ".join(columns) + " |",
                  "|---|---:|" + "---:|" * len(columns)]
        for unit in unit_order(key[0] for key in run):
            rows = [entry for key, entry in run.items() if key[0] == unit]
            values = {}
            for column in columns:
                picked = [(entry.box, {metric: found[metric]}) for entry in rows
                          if (found := column_metrics(entry, column)) is not None]
                values[column] = estimates(picked).get(metric, Estimate(0, math.inf, 0, 0))
            data.setdefault(metric, {})[unit] = {column: values[column].__dict__ for column in columns}
            percent = metric != "deaths"
            lines.append(f"| {unit} | {len(rows)} | " + " | ".join(
                (f"{100 * values[c].mean:.1f}%" if percent else f"{values[c].mean:.2f}") if values[c].units else "-"
                for c in columns) + " |")
        lines.append("")
    # A box's deaths per battle summed over its fights (fights are independent), per column, over the boxes
    # where every unit has the column.
    lines += ["### Deaths per battle summed over a box's fights", "", "| column | boxes | mean ± 2 SE |", "|---|---:|---:|"]
    by_box: dict[int, list[UnitRun]] = defaultdict(list)
    for entry in run.values():
        by_box[entry.box].append(entry)
    for column in columns:
        totals = {}
        for box, entries in by_box.items():
            found = [column_metrics(entry, column) for entry in entries]
            if all(item is not None for item in found):
                totals[box] = [sum(item["deaths"] for item in found if item is not None)]
        total = clustered(totals)
        lines.append(f"| {column} | {total.boxes} | {total.text(2, signed=False)} |")
        data.setdefault("box_deaths", {})[column] = total.__dict__
    lines.append("")
    return lines, data


def round_checks(checks: Sequence[Mapping[str, Any]], stop: float) -> list[float]:
    """Deathless rate after each search round that ran (its 300 fresh check battles). The search stops
    after round r once that round's check reaches `stop`; otherwise the last round's check is "searched"."""

    by_label = {check["label"]: float(check["deathless"]) for check in checks}
    rounds: list[float] = []
    number = 1
    while f"after round {number}" in by_label:
        rounds.append(by_label[f"after round {number}"])
        if rounds[-1] >= stop:
            return rounds
        number += 1
    if "searched" in by_label:
        rounds.append(by_label["searched"])
    return rounds


def run_parts_section(run: Mapping[tuple[str, int], UnitRun]) -> tuple[list[str], dict[str, Any]]:
    lines = ["## Parts the run measures itself (all boxes)", ""]
    data: dict[str, Any] = {}
    # Engine: 30 seeds per gated unit, paired with the plan.
    engine_rows = defaultdict(list)
    # The same without the seeds a simulator error aborted: units with such a seed use their clean
    # seeds, a unit with none left drops out.
    clean_rows = defaultdict(list)
    aborted: dict[str, int] = defaultdict(int)
    emptied: dict[str, int] = defaultdict(int)
    for entry in run.values():
        if entry.engine:
            paired = entry.engine["paired"]
            row = {
                "value": paired["nuzlocke_value_difference"],
                "deathless": within(entry.engine["engine"], 0) - within(entry.engine["plan"], 0),
                "deaths": paired["mean_deaths_difference"],
            }
            engine_rows[entry.unit].append((entry.box, row))
            if not aborted_battles(entry.engine):
                clean_rows[entry.unit].append((entry.box, row))
                continue
            aborted[entry.unit] += aborted_battles(entry.engine)
            if entry.engine_clean is None:
                emptied[entry.unit] += 1
            else:
                clean_rows[entry.unit].append((entry.box, {key: entry.engine_clean[key] for key in row}))
    lines += ["### Online engine (engine minus plan, its first 30 held-out seeds, gated units)", "",
              "| fight | units | value | deathless | deaths/battle | core-h |", "|---|---:|---:|---:|---:|---:|"]
    pooled = [row for rows in engine_rows.values() for row in rows]
    for unit in unit_order(engine_rows) + ["all"]:
        rows = pooled if unit == "all" else engine_rows[unit]
        found = estimates(rows)
        hours = sum(e.engine_core_hours for e in run.values() if e.engine and (unit == "all" or e.unit == unit))
        lines.append(f"| {unit} | {len(rows)} | {found['value'].text()} | {found['deathless'].text()} | "
                     f"{found['deaths'].text(2)} | {hours:,.0f} |")
        data.setdefault("engine", {})[unit] = {key: value.__dict__ for key, value in found.items()}
    if aborted:
        lines += ["", "Without the seeds where a simulator error aborted the engine's or the plan's battle:", "",
                  "| fight | units | value | deathless | deaths/battle | aborted battles | units with no seed left |",
                  "|---|---:|---:|---:|---:|---:|---:|"]
        pooled = [row for rows in clean_rows.values() for row in rows]
        for unit in unit_order(aborted) + ["all"]:
            rows = pooled if unit == "all" else clean_rows[unit]
            found = estimates(rows)
            count = sum(aborted.values()) if unit == "all" else aborted[unit]
            empty = sum(emptied.values()) if unit == "all" else emptied[unit]
            lines.append(f"| {unit} | {len(rows)} | {found['value'].text()} | {found['deathless'].text()} | "
                         f"{found['deaths'].text(2)} | {count} | {empty} |")
            data.setdefault("engine_without_aborted", {})[unit] = {key: value.__dict__ for key, value in found.items()}
    # Party restarts on the hard units.
    restart_rows = defaultdict(list)
    missing = 0
    for entry in run.values():
        if entry.tier == "hard":
            if entry.restart_gain is None:
                missing += 1
            else:
                restart_rows[entry.unit].append((entry.box, {"value": entry.restart_gain}))
    lines += ["", "### Party restarts (hard units: final minus the first party's searched team and plan)", "",
              "| fight | units | value | core-h |", "|---|---:|---:|---:|"]
    pooled = [row for rows in restart_rows.values() for row in rows]
    for unit in unit_order(restart_rows) + ["all"]:
        rows = pooled if unit == "all" else restart_rows[unit]
        found = estimates(rows)
        hours = sum(e.restart_core_hours for e in run.values() if e.tier == "hard" and (unit == "all" or e.unit == unit))
        lines.append(f"| {unit} | {len(rows)} | {found['value'].text() if rows else '-'} | {hours:,.0f} |")
        if rows:
            data.setdefault("party_restarts", {})[unit] = found["value"].__dict__
    if missing:
        lines.append(f"\n{missing} hard units picked another party but have no extra battles yet: left out.")
    # Rounds: each round's check minus the one before, where the round ran.
    lines += ["", "### Search rounds (deathless on each round's 300 fresh check battles, minus the round before)", "",
              "| tier | round 2 | round 3 | units: round 1 / 2 / 3 |", "|---|---:|---:|---|"]
    for tier in ("searched", "hard", "all"):
        gains: dict[int, list[tuple[int, dict[str, float]]]] = {2: [], 3: []}
        ran = [0, 0, 0]
        for entry in run.values():
            if (tier != "all" and entry.tier != tier) or entry.tier == "trivial" or not entry.checks:
                continue
            rounds = round_checks(entry.checks, entry.stop)
            for index in range(min(3, len(rounds))):
                ran[index] += 1
            for round_number in (2, 3):
                if len(rounds) >= round_number:
                    gains[round_number].append((entry.box, {"deathless": rounds[round_number - 1] - rounds[round_number - 2]}))
        found = {r: estimates(rows).get("deathless", Estimate(0, math.inf, 0, 0)) for r, rows in gains.items()}
        lines.append(f"| {tier} | {found[2].text()} | {found[3].text()} | {ran[0]} / {ran[1]} / {ran[2]} |")
        data.setdefault("rounds", {})[tier] = {str(r): e.__dict__ for r, e in found.items()}
    # Tiers and cost.
    lines += ["", "### Tiers and cost", "", "| tier | units | share | core-h | core-h per unit |", "|---|---:|---:|---:|---:|"]
    total_units = len(run)
    for tier in TIERS:
        rows = [e for e in run.values() if e.tier == tier]
        hours = sum(e.core_hours for e in rows)
        lines.append(f"| {tier} | {len(rows)} | {100 * len(rows) / max(1, total_units):.1f}% | {hours:,.0f} | "
                     f"{hours / max(1, len(rows)):.2f} |")
    engine_hours = sum(e.engine_core_hours for e in run.values())
    planning_hours = sum(e.core_hours for e in run.values())
    lines += [f"| engine | {sum(1 for e in run.values() if e.engine)} | | {engine_hours:,.0f} | |",
              f"| **all** | {total_units} | | {planning_hours + engine_hours:,.0f} | |", ""]
    data["cost"] = {"planning_core_hours": planning_hours, "engine_core_hours": engine_hours}
    return lines, data


def arm_section(
    run: Mapping[tuple[str, int], UnitRun], arms: Mapping[str, Mapping[tuple[str, int], Mapping[str, Any]]],
) -> tuple[list[str], dict[str, Any]]:
    lines = ["## Ablation arms (arm minus reference; * = ± 2 SE excludes 0)", ""]
    data: dict[str, Any] = {}
    summary = ["| arm | boxes | units | value (all) | deathless (all) | deaths/battle (all) | value (hard) "
               "| core-h arm / reference | reading | extend |",
               "|---|---:|---:|---:|---:|---:|---:|---:|---|---|"]
    details: list[str] = []
    run_units: dict[int, set[str]] = defaultdict(set)
    for unit, box in run:
        run_units[box].add(unit)
    for name, arm in arms.items():
        everything = [(key, entry, arm[key]) for key, entry in run.items() if key in arm and entry.reference is not None]
        skipped = sum(1 for key, entry in run.items() if key in arm and entry.reference is None)
        if not everything:
            summary.append(f"| {name} | 0 | 0 | - | - | - | - | - | no units | |")
            continue
        # Pooled and per-tier figures over the boxes the arm planned every unit of (boxes 1-100);
        # an extension's fights (boxes 101-300) only sharpen their per-fight figures.
        planned_units: dict[int, set[str]] = defaultdict(set)
        for key, _, _ in everything:
            planned_units[key[1]].add(key[0])
        complete = {box for box, units in planned_units.items() if units == run_units[box]}
        paired = [item for item in everything if item[0][1] in complete]
        boxes = sorted(complete)
        rows = [(key[1], difference(planned["final"], entry.reference)) for key, entry, planned in paired]
        pooled = estimates(rows)
        hard = estimates((key[1], difference(planned["final"], entry.reference))
                         for key, entry, planned in paired if entry.tier == "hard")
        arm_hours = sum(planned["core_hours"] for _, _, planned in paired)
        reference_hours = sum(entry.core_hours - entry.restart_core_hours for _, entry, _ in paired)
        value = pooled["value"]
        reading = ("removing it hurts" if value.counts() and value.mean < 0 else
                   "removing it helps" if value.counts() else "no measurable effect")
        per_fight: dict[str, dict[str, Estimate]] = {}
        for unit in unit_order(key[0] for key, _, _ in everything):
            per_fight[unit] = estimates((key[1], difference(planned["final"], entry.reference))
                                        for key, entry, planned in everything if key[0] == unit)
        hard_fights = [
            unit for unit in per_fight
            if sum(entry.tier == "hard" for key, entry, _ in everything if key[0] == unit)
            >= 0.5 * sum(1 for key, _, _ in everything if key[0] == unit)
        ]
        wide = [unit for unit in hard_fights
                if not math.isfinite(per_fight[unit]["value"].se)
                or 2 * per_fight[unit]["value"].se > EXTENSION_HALF_WIDTH]
        summary.append(
            f"| {name} | {len(boxes)} | {len(paired)} | {value.text()} | {pooled['deathless'].text()} | "
            f"{pooled['deaths'].text(2)} | {hard['value'].text() if 'value' in hard else '-'} | "
            f"{arm_hours:,.0f} / {reference_hours:,.0f} | {reading} | {', '.join(wide) or '-'} |"
        )
        details += [f"### {name}", "", f"Pooled: {len(paired)} units in {len(boxes)} complete boxes; per fight: "
                    f"{len(everything)} units" + (f"; {skipped} left out (no reference yet)" if skipped else "")
                    + ".", "",
                    "| fight | boxes | value | deathless | ≤ 2 deaths | wins | deaths/battle |",
                    "|---|---:|---:|---:|---:|---:|---:|"]
        for unit, found in per_fight.items():
            details.append(f"| {unit} | {found['value'].boxes} | {found['value'].text()} | {found['deathless'].text()} "
                           f"| {found['within2'].text()} | {found['win'].text()} | {found['deaths'].text(2)} |")
        for tier in TIERS:
            found = estimates((key[1], difference(planned["final"], entry.reference))
                              for key, entry, planned in paired if entry.tier == tier)
            if found:
                details.append(f"| *{tier}* | {found['value'].boxes} | {found['value'].text()} | "
                               f"{found['deathless'].text()} | {found['within2'].text()} | {found['win'].text()} | "
                               f"{found['deaths'].text(2)} |")
        details.append("")
        data[name] = {
            "boxes": boxes, "units": len(paired), "skipped": skipped, "reading": reading, "extend": wide,
            "core_hours": {"arm": arm_hours, "reference": reference_hours},
            "pooled": {key: value.__dict__ for key, value in pooled.items()},
            "hard": {key: value.__dict__ for key, value in hard.items()},
            "per_fight": {unit: {key: value.__dict__ for key, value in found.items()} for unit, found in per_fight.items()},
        }
    return lines + summary + [""] + details, data


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--extras", type=Path, action="append", default=[],
                        help="its --extras-of run; repeatable (a rerun of failed units beside it)")
    parser.add_argument("--arm", action="append", default=[], help="NAME=FOLDER, once per ablation arm")
    parser.add_argument("--output", type=Path, required=True, help="markdown report; the numbers go next to it as .json")
    arguments = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    run = load_run(arguments.run, arguments.extras)
    if not run:
        parser.error(f"{arguments.run}: no planned unit")
    arms: dict[str, dict[tuple[str, int], dict[str, Any]]] = {}
    for spec in arguments.arm:
        name, _, folder = spec.partition("=")
        if not folder:
            parser.error(f"--arm {spec}: expected NAME=FOLDER")
        # The same name twice: an arm and its extension (other boxes), one arm.
        arms.setdefault(name, {}).update(load_arm(Path(folder)))
    boxes = sorted({key[1] for key in run})
    lines = [f"# Ablation and baseline report", "",
             f"Run {arguments.run}: {len(run)} units in {len(boxes)} boxes"
             + (f"; extra battles {', '.join(map(str, arguments.extras))}" if arguments.extras else "") + ".", ""]
    data: dict[str, Any] = {"run": str(arguments.run), "units": len(run), "boxes": len(boxes)}
    for section in (baseline_section, run_parts_section):
        section_lines, section_data = section(run)
        lines += section_lines
        data[section.__name__.removesuffix("_section")] = section_data
    if arms:
        section_lines, data["arms"] = arm_section(run, arms)
        lines += section_lines
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    arguments.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    arguments.output.with_suffix(".json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
