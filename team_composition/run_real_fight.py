"""Plan one fight of a real playthrough from the real box.

The run folder holds two files you keep current:

- `box.txt`: your Pokemon, as the mGBA exporter prints them ("Showdown
  Export": party and PC boxes), or typed in that format;
- `resources.txt` (optional): starter, Heart Scales, TMs and the Rare Candy in
  the bag, held items owned, dead Pokemon (`team_composition/real_box.py`).

This plans one fight with the frozen planner (`run_all_fights.plan_unit`:
party screen, plan + move + item search, the hard tier's party restarts), on
the Pokemon as they are now. Heart Scales, TMs and the Rare Candy are used
only with `--spend`. It writes into `<run>/<fight>/`:

- `box.txt`, `resources.txt`: what the planner saw;
- `prepare.txt`: what to do in the game before the fight (levels, evolutions,
  moves to teach and where from, held items) and what that uses up;
- `team.txt`, `plan.txt`: the team and plan cards; `plan.json`, `team.json`;
- `results.json`: the predicted outcome on 1,000 held-out battles;
- `engine.json`: the same prediction with the online engine, for fights the
  plan alone wins deathless in under 95% of them;
- `real.json`: the settings of this plan, read by the battle mirror
  (`battle_solver/run_battle_mirror.py`), with the level cap it was planned
  under and, for an optional fight put off, the fight it is played after.

The run's `run.json` (`battle_solver/run_settings.py`) names the campaign
data, the battle format and any level caps of the run's own; without it the
defaults (Run & Bun through Brawly) apply, and the file is written with them.
An optional fight planned after the run has won a later fight (Camper Gavi after
the Museum) is planned as played then: the level cap in force then, everything
obtainable by then (`real_box.fight_checkpoint`).

A fight already planned is not planned again: its summary is printed.
`--replan` keeps the old folder under a dated name and plans anew; `--tag`
plans next to it (e.g. to compare a plan that spends with one that does not).

Example (repository root):
    python -m team_composition.run_real_fight \\
        --run outputs/real-run --fight 27 --spend all
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
import time

from battle_solver.run_settings import SettingsError, ensure_settings
from team_composition.real_box import (
    SPENDABLE, BoxError, parse_box, parse_resources, preparation, real_unit,
)
from team_composition.run_all_fights import (
    Budget, default_workers, engine_unit, fight_units, needs_engine, plan_unit, smoke_budget, write_atomic,
)
from value_estimator.legal_team_sampler import LegalTeamSampler


def summary_lines(folder: Path) -> list[str]:
    """The fight's prediction and preparation, from its folder."""

    result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    real = json.loads((folder / "real.json").read_text(encoding="utf-8"))
    score = result["reports"][1]["score"]
    lines = [
        f"{result['label']}: tier {result['tier']}"
        + (f", level cap {real['level_cap']}" if real.get("level_cap") is not None else "")
        + (f", played after fight {real['played_after']}" if real.get("played_after") is not None else ""),
        f"  plan alone, {score['battles']} battles: win {score['win_rate']:.1%}, without a death "
        f"{result['final_deathless']:.1%}, deaths per battle {score['mean_player_fainted']:.2f}",
    ]
    engine_file = folder / "engine.json"
    if engine_file.exists():
        engine = json.loads(engine_file.read_text(encoding="utf-8"))
        lines.append(
            f"  with the online engine, {engine['seeds']} battles: win {engine['engine']['win_rate']:.1%}, without a "
            f"death {engine['engine']['win_within_deaths']['0']:.1%}, deaths per battle "
            f"{engine['engine']['mean_player_fainted']:.2f} (plan alone on the same battles: "
            f"{engine['plan']['win_within_deaths']['0']:.1%} without a death)"
        )
    elif real["engine"]:
        lines.append("  the online engine applies to this fight; its prediction was not computed (--no-engine)")
    lead = json.loads((folder / "plan.json").read_text(encoding="utf-8")).get("lead")
    lines += ["", "Before the fight:"] + [f"  {line}" for line in real["preparation"]]
    lines.append(f"  Lead: {lead or result['final_setup']['player_team'][0]['species']}.")
    lines.append("  Then export the box again into the run's box.txt: the fight app checks the team against it.")
    if real["notes"]:
        lines += ["", "Notes:"] + [f"  {note}" for note in real["notes"]]
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", type=Path, required=True, help="the run folder (box.txt, resources.txt)")
    parser.add_argument("--fight", type=int, required=True, help="fight number (a gauntlet fight selects the gauntlet)")
    parser.add_argument("--spend", default="",
                        help=f"what the plan may use up: 'all' or a comma list of {', '.join(SPENDABLE)} "
                             "(default: nothing)")
    parser.add_argument("--tag", default=None,
                        help="suffix of the fight's folder (default: 'spend' with --spend, else none)")
    parser.add_argument("--replan", action="store_true", help="plan again; the old folder is kept under a dated name")
    parser.add_argument("--no-engine", action="store_true", help="skip the online engine's predicted outcome")
    parser.add_argument("--workers", type=int, default=default_workers())
    parser.add_argument("--smoke", action="store_true", help="tiny budgets (a test of the path, not a plan to play)")
    arguments = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    spend = tuple(SPENDABLE) if arguments.spend.strip() == "all" else tuple(
        part.strip() for part in arguments.spend.split(",") if part.strip()
    )
    box_file, resources_file = arguments.run / "box.txt", arguments.run / "resources.txt"
    if not box_file.exists():
        parser.error(f"{box_file} does not exist: paste the exporter's Showdown text there")
    try:
        settings = ensure_settings(arguments.run)
    except SettingsError as error:
        raise SystemExit(f"error: {error}") from error
    sampler = LegalTeamSampler(progression_path=settings.campaign_path)
    units = [unit for unit in fight_units(sampler) if arguments.fight in unit.fights]
    if not units:
        parser.error(f"fight {arguments.fight} is not in the progression (1-{len(sampler.progression['checkpoints'])})")
    unit = units[0]
    tag = arguments.tag if arguments.tag is not None else ("spend" if spend else "")
    folder = arguments.run / (unit.key + (f"-{tag}" if tag else ""))
    budget = smoke_budget() if arguments.smoke else Budget()

    if (folder / "results.json").exists() and (folder / "real.json").exists() and not arguments.replan:
        print(f"{folder} is already planned (--replan plans it again, --tag plans next to it).\n")
    else:
        if folder.exists():
            kept = folder.with_name(f"{folder.name}-old-{time.strftime('%Y%m%d-%H%M%S')}")
            folder.rename(kept)
            print(f"kept the earlier folder as {kept}", flush=True)
        box_text = box_file.read_text(encoding="utf-8")
        resources_text = resources_file.read_text(encoding="utf-8") if resources_file.exists() else ""
        try:
            real = real_unit(sampler, unit, parse_box(box_text), parse_resources(resources_text), spend,
                             budget.max_turns, run=arguments.run, settings=settings)
        except BoxError as error:
            raise SystemExit(f"error: {error}") from error
        for note in real.notes:
            print(f"  note: {note}", flush=True)
        folder.mkdir(parents=True)
        (folder / "box.txt").write_text(box_text, encoding="utf-8")
        (folder / "resources.txt").write_text(resources_text, encoding="utf-8")
        result = plan_unit(sampler, unit, 0, budget, arguments.workers, folder, context=real.context)
        steps, spent = preparation(real, result)
        (folder / "prepare.txt").write_text("\n".join(steps) + "\n", encoding="utf-8")
        write_atomic(folder / "real.json", json.dumps({
            "fight": arguments.fight, "unit": unit.key, "spend": list(spend), "smoke": arguments.smoke,
            "engine": needs_engine(result, budget), "online": budget.online.to_json(),
            "notes": list(real.notes), "preparation": steps, "spent": spent,
            "level_cap": real.level_cap, "played_after": real.played_after,
            "campaign": settings.campaign, "format": settings.format,
        }, indent=1) + "\n")

    result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    if needs_engine(result, budget) and not (folder / "engine.json").exists() and not arguments.no_engine:
        engine_unit(result, budget, arguments.workers, folder)
    print("\n".join(summary_lines(folder)))
    # The interpreter that ran this one (the project's venv), not whatever "python" means in a new window;
    # relative to the current folder where it can be, and quoted only where a space needs it, so that a
    # copy that misses the first or last character still fails loudly rather than oddly.
    def shown(path: Path) -> str:
        try:
            text = str(path.resolve().relative_to(Path.cwd().resolve()))
        except ValueError:
            text = str(path)
        return f'"{text}"' if " " in text else text

    python = shown(Path(sys.executable))
    print(f"\nPlay it with:  {python} -m team_composition.real_run_app --fight-folder {shown(folder)}")
    print(f"(in the terminal: {python} -m battle_solver.run_battle_mirror --fight-folder {shown(folder)})")


if __name__ == "__main__":
    main()
