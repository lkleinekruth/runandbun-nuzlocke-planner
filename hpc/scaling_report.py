"""Report of the scaling measurement (hpc/scaling.sh).

Per fight unit and core count (`workers` in its results.json): wall time per
phase (the unit's `timings`, then the engine), speedup and efficiency
against the smallest core count, core-hours (wall time x cores), and,
where `sacct` is available (on the cluster), each task's state, TotalCPU /
CPUTime (how busy its cores were) and MaxRSS. Then whether every core count
gave the same results (results.json and engine.json without wall-clock
times, workers and host): they should, since every battle's outcome depends
only on its seed.

The pick it prints: the largest core count whose efficiency is still at
least --efficiency (0.75) for every unit, i.e. the most cores a task gets
before a quarter of them go to waiting.

Usage (login node, or this PC after sync_down.sh):
    python3 hpc/scaling_report.py ~/planner-runs/scaling-c*
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
from typing import Any

# What two runs of the same unit may differ in.
RUN_KEYS = {"seconds", "timings", "seconds_this_session", "workers", "host"}


def strip(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: strip(item) for key, item in value.items() if key not in RUN_KEYS}
    if isinstance(value, list):
        return [strip(item) for item in value]
    return value


def read(path: Path) -> dict[str, Any] | None:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def sacct_rows(run: Path) -> dict[str, dict[str, str]]:
    """Task index -> sacct fields, for the run's array jobs (empty without sacct)."""

    ids = run / "job_ids"
    if not shutil.which("sacct") or not ids.exists():
        return {}
    fields = "JobID,State,Elapsed,AllocCPUS,TotalCPU,CPUTime,MaxRSS,NodeList"
    output = subprocess.run(
        ["sacct", "-n", "-P", "-j", ",".join(ids.read_text().split()), f"--format={fields}"],
        capture_output=True, text=True,
    ).stdout
    rows: dict[str, dict[str, str]] = {}
    for line in output.splitlines():
        entry = dict(zip(fields.split(","), line.split("|")))
        job = entry["JobID"]
        if "_" not in job:
            continue
        task, _, step = job.partition("_")[2].partition(".")
        row = rows.setdefault(task, {})
        if step in ("", "batch"):
            # The task's own line has the totals; its batch step has the memory.
            row.update({key: value for key, value in entry.items() if value and (step == "" or key == "MaxRSS")})
    return rows


def seconds(text: str) -> float:
    """sacct's [D-]HH:MM:SS(.fff) or MM:SS(.fff)."""

    days, _, clock = text.rpartition("-")
    parts = [float(part) for part in clock.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0.0)
    return (int(days) if days else 0) * 86400 + parts[0] * 3600 + parts[1] * 60 + parts[2]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path, help="run folders, one per core count")
    parser.add_argument("--efficiency", type=float, default=0.75)
    arguments = parser.parse_args()

    # unit -> workers -> (results, engine, sacct row)
    units: dict[str, dict[int, tuple[dict[str, Any], dict[str, Any] | None, dict[str, str]]]] = {}
    for run in arguments.runs:
        tasks = {entry["task"]: entry for entry in (read(run / "tasks.json") or [])}
        accounting = sacct_rows(run)
        for index, entry in sorted(tasks.items()):
            folder = run / entry["unit"] / f"box{entry['box']}"
            result = read(folder / "results.json")
            if result is None:
                print(f"{folder}: not finished" + (" (" + (folder / "error.txt").read_text()[-300:].strip() + ")"
                                                   if (folder / "error.txt").exists() else ""))
                continue
            key = f"{entry['unit']} box {entry['box']}"
            units.setdefault(key, {})[int(result["workers"])] = (
                result, read(folder / "engine.json"), accounting.get(str(index), {}),
            )

    good: list[set[int]] = []
    for key, by_workers in units.items():
        counts = sorted(by_workers)
        base = counts[0]
        base_total = by_workers[base][0]["seconds"] + ((by_workers[base][1] or {}).get("seconds_this_session") or 0)
        phases = list(dict.fromkeys(name for count in counts for name in by_workers[count][0]["timings"]))
        tier = by_workers[base][0]["tier"]
        print(f"\n## {key} (tier {tier}, {by_workers[base][0]['battles_played']:,} battles planned)\n")
        print("| cores | " + " | ".join(f"{name} min" for name in phases) + " | engine min | total min | speedup "
              "| efficiency | core-hours | busy (TotalCPU/CPUTime) | MaxRSS | state | host |")
        print("|---:|" + "---:|" * (len(phases) + 6) + "---|---|---|")
        efficient = set()
        for count in counts:
            result, engine, account = by_workers[count]
            engine_seconds = (engine or {}).get("seconds_this_session") or 0
            total = result["seconds"] + engine_seconds
            speedup = base_total / total if total else float("nan")
            efficiency = speedup * base / count
            if efficiency >= arguments.efficiency:
                efficient.add(count)
            busy = "-"
            if account.get("TotalCPU") and account.get("CPUTime") and seconds(account["CPUTime"]):
                busy = f"{seconds(account['TotalCPU']) / seconds(account['CPUTime']):.0%}"
            cells = [f"{result['timings'].get(name, 0) / 60:.1f}" for name in phases]
            print(f"| {count} | " + " | ".join(cells) + f" | {engine_seconds / 60:.1f} | {total / 60:.1f} "
                  f"| {speedup:.2f} | {efficiency:.0%} | {total * count / 3600:.1f} | {busy} "
                  f"| {account.get('MaxRSS', '-')} | {account.get('State', '-')} | {result.get('host', '-')} |")
        good.append(efficient)
        reference = (strip(by_workers[base][0]), strip(by_workers[base][1]))
        differing = [count for count in counts[1:]
                     if (strip(by_workers[count][0]), strip(by_workers[count][1])) != reference]
        print("\nResults across core counts: " + ("identical" if not differing else
                                                  f"DIFFERENT at {differing} cores (compare their results.json)"))

    if good:
        # The smallest core count is every unit's baseline (100%), so the intersection is never empty.
        print(f"\nLargest core count with efficiency >= {arguments.efficiency:.0%} on every unit: "
              f"{max(set.intersection(*good))}")


if __name__ == "__main__":
    main()
