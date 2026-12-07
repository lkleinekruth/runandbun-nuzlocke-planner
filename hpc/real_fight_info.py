"""Inspect a real run's fight metadata and spending verdict.

Standard-library only, so WSL `python3` and HPC3 Spack Python both run it with
`PYTHONPATH=<repo>:<repo>/pokemon-showdown-runandbun`. Used by `hpc/real_sync.sh`
to automate planning both no-spend and `--spend all` and printing the spending gain.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from battle_solver.run_settings import load_settings
from team_composition.real_box import (
    BoxError, Resources, fight_checkpoint, parse_resources, read_run, run_resources,
)
from team_composition.real_run_app import plan_score, spend_choice
from team_composition.run_all_fights import fight_units
from value_estimator.legal_team_sampler import LegalTeamSampler


def fight_info(run: Path, fight: int) -> dict[str, object]:
    settings = load_settings(run)
    sampler = LegalTeamSampler(progression_path=settings.campaign_path)
    units = [unit for unit in fight_units(sampler) if fight in unit.fights]
    if not units:
        raise SystemExit(f"fight {fight} is not in the progression (1-{len(sampler.progression['checkpoints'])})")
    unit = units[0]
    resources_file = run / "resources.txt"
    resources = parse_resources(resources_file.read_text(encoding="utf-8")) if resources_file.exists() else Resources()
    record = read_run(run)
    checkpoint, after = fight_checkpoint(sampler, unit.fights[0], settings, record)
    bag, notes = run_resources(sampler, checkpoint, resources, run, after=after, record=record)
    parts: list[str] = []
    if bag.heart_scales:
        parts.append(f"{bag.heart_scales} Heart Scale" + ("s" if bag.heart_scales != 1 else ""))
    if bag.tms:
        parts.append("TMs: " + ", ".join(bag.tms))
    if bag.rare_candy:
        parts.append("Rare Candy")
    return {
        "fight": fight,
        "key": unit.key,
        "label": unit.label,
        "cap": checkpoint.level_cap,
        "after": after,
        "spendable": bool(bag.heart_scales or bag.tms or bag.rare_candy),
        "bag": ", ".join(parts) if parts else "nothing to spend",
        "bag_note": notes[0] if notes else "",
        "threshold": settings.spend_threshold,
    }


def _folder_summary(folder: Path) -> str | None:
    result_file = folder / "results.json"
    if not result_file.exists():
        return None
    result = json.loads(result_file.read_text(encoding="utf-8"))
    score = result["reports"][1]["score"]
    seconds = result.get("seconds")
    timing = f", {seconds / 60:.1f} min" if isinstance(seconds, (int, float)) else ""
    line = (
        f"  {folder.name:<18s} tier {result.get('tier', '?'):<8s} "
        f"win {score['win_rate']:5.1%}  no-death {result['final_deathless']:5.1%}  "
        f"deaths/battle {score['mean_player_fainted']:.2f}{timing}"
    )
    engine_file = folder / "engine.json"
    if engine_file.exists():
        engine = json.loads(engine_file.read_text(encoding="utf-8"))
        line += (
            f"\n    + engine ({engine['seeds']} battles): "
            f"win {engine['engine']['win_rate']:.1%}, "
            f"no-death {engine['engine']['win_within_deaths']['0']:.1%} "
            f"(plan alone: {engine['plan']['win_within_deaths']['0']:.1%}), "
            f"deaths/battle {engine['engine']['mean_player_fainted']:.2f}"
        )
    elif (folder / "real.json").exists():
        real = json.loads((folder / "real.json").read_text(encoding="utf-8"))
        if real.get("engine"):
            line += "\n    + engine.json not finished yet"
    return line


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    for name in ("plan-info", "verdict"):
        p = sub.add_parser(name)
        p.add_argument("--run", type=Path, required=True)
        p.add_argument("--fight", type=int, required=True)
    args = parser.parse_args()
    try:
        info = fight_info(args.run, args.fight)
    except BoxError as error:
        raise SystemExit(f"error: {error}") from error

    if args.cmd == "plan-info":
        # Shell-friendly lines: key, spendable (1/0), threshold, bag, label
        print(f"KEY={info['key']}")
        print(f"SPENDABLE={1 if info['spendable'] else 0}")
        print(f"THRESHOLD={info['threshold']}")
        print(f"CAP={info['cap']}")
        print(f"BAG={info['bag']}")
        print(f"LABEL={info['label']}")
        return

    key = str(info["key"])
    threshold = float(info["threshold"])
    spendable = bool(info["spendable"])
    print(f"== {info['label']} ({key}, cap {info['cap']}, bag: {info['bag']}) ==")
    for folder in (args.run / key, args.run / f"{key}-spend"):
        summary = _folder_summary(folder)
        if summary:
            print(summary)
    choice = spend_choice(args.run, key, threshold, spendable)
    if choice is None:
        print("Recommendation: neither plan is finished locally yet.")
        return
    print(f"Recommendation: {choice['folder']} -- {choice['reason']}")
    plain = plan_score(args.run / key)
    spend = plan_score(args.run / f"{key}-spend")
    if plain is not None and spend is None and spendable:
        if plain[0] >= threshold:
            print("Note: no-spend is already safe (>= threshold); you do not need to wait for the spend job.")
        else:
            print("Note: no-spend is below threshold; wait for the spend job and run pull again.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
