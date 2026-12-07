"""Search movesets together with the fight plan, per team, and evaluate the result.

For every requested team: evaluate the starting plan with the team's original
movesets on the held-out seeds, run `MovesetSearch` (moveset passes alternating
with plan passes), and evaluate the final plan with the final movesets on the
same held-out seeds.

Example (repository root):
    python -m team_composition.run_moveset_planner \\
        --teams outputs/fight27/teams.json \\
        --moveset-space outputs/fight27/moveset-space.json --team-index 2 \\
        --output outputs/fight27/movesets
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import time

from battle_solver.fight_planner import (
    ExecutorPool, FightPlan, SearchConfig, death_pair_frequencies, describe_plan, ko_credit, load_fight_setups,
    policy_spec, rule_usage, summarize,
)
from team_composition.moveset_planner import MovesetConfig, MovesetSearch, MovesetSpace, describe_team

HELD_OUT_SEED_BASE = 1_500_000_000


def evaluate_report(pool, label, plan, setup, seeds, config):
    started = time.time()
    results = pool.evaluate(policy_spec(plan), seeds, setup=setup)
    score = summarize(results, setup.opponent_count)
    report = {
        "label": label,
        "plan": plan.to_json(),
        "moves": [list(member["moves"]) for member in setup.player_team],
        "score": score.to_dict(),
        "objective": score.objective(config.removed_weight, config.objective, config.soft_base, config.death_factor),
        "ko_share": ko_credit(results, setup.opponent_species),
        "death_pairs": dict(list(death_pair_frequencies(results).items())[:12]),
        "rules": rule_usage(results),
        "seconds": round(time.time() - started, 1),
    }
    low, high = score.to_dict()["win_rate_95ci"]
    within = " ".join(f"<={k}:{score.win_within(k):.1%}" for k in range(4))
    print(
        f"  {label:<14} win {score.win_rate:6.1%} [{low:.1%}, {high:.1%}]  wins with deaths {within}  "
        f"objective {report['objective']:.3f}  removed {score.removed_fraction:5.1%}  "
        f"deaths {score.mean_player_fainted:4.2f}  errors {score.errors}",
        flush=True,
    )
    return report, results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--teams", type=Path, required=True)
    parser.add_argument("--moveset-space", type=Path, required=True,
                        help="legal move pools per member (export_moveset_space.py)")
    parser.add_argument("--team-index", default="all", help="comma-separated team indices in run order, or 'all'")
    parser.add_argument("--initial-plans", help="per-team starting plans, a path pattern with {index}")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--held-out-battles", type=int, default=1000)
    parser.add_argument("--max-turns", type=int, default=100)
    parser.add_argument("--rounds", type=int, default=MovesetConfig.rounds,
                        help="moveset pass + plan pass repetitions")
    parser.add_argument("--plan-rounds", type=int, default=MovesetConfig.plan_rounds,
                        help="plan search rounds inside each plan pass")
    parser.add_argument("--moveset-screen-battles", type=int, default=MovesetConfig.screen_battles)
    parser.add_argument("--moveset-confirm-battles", type=int, default=MovesetConfig.confirm_battles)
    parser.add_argument("--no-items", action="store_true", help="keep held items fixed (moves and plan only)")
    parser.add_argument("--objective", choices=("soft-win", "nuzlocke", "win-plus-removed"), default="nuzlocke")
    parser.add_argument("--death-factor", type=float, default=SearchConfig.death_factor)
    parser.add_argument("--top-pairs", type=int, default=8)
    parser.add_argument("--death-pairs", type=int, default=6)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()

    setups = load_fight_setups(arguments.teams, max_turns=arguments.max_turns)
    if arguments.team_index != "all":
        by_index = dict(setups)
        wanted = [int(value) for value in arguments.team_index.split(",") if value.strip()]
        setups = [(index, by_index[index]) for index in wanted if index in by_index]
    if not setups:
        parser.error("no team matches --team-index")
    arguments.output.mkdir(parents=True, exist_ok=True)
    held_out = [HELD_OUT_SEED_BASE + offset for offset in range(arguments.held_out_battles)]
    plan_config = SearchConfig(
        objective=arguments.objective, death_factor=arguments.death_factor,
        top_pairs=arguments.top_pairs, death_pairs=arguments.death_pairs, seed=arguments.seed,
    )
    config = MovesetConfig(
        rounds=arguments.rounds, plan_rounds=arguments.plan_rounds,
        screen_battles=arguments.moveset_screen_battles, confirm_battles=arguments.moveset_confirm_battles,
        search_items=not arguments.no_items,
    )
    summary = []
    for index, setup in setups:
        print(f"team {index}: {', '.join(setup.player_species)}", flush=True)
        team_dir = arguments.output / f"team{index}"
        team_dir.mkdir(parents=True, exist_ok=True)
        space = MovesetSpace.load(arguments.moveset_space, index)
        initial = FightPlan()
        if arguments.initial_plans and Path(arguments.initial_plans.format(index=index)).exists():
            initial = FightPlan.from_json(json.loads(
                Path(arguments.initial_plans.format(index=index)).read_text(encoding="utf-8")
            ))
        with ExecutorPool(setup, workers=arguments.workers) as pool:
            start_report, _ = evaluate_report(pool, "start", initial, setup, held_out, plan_config)
            with (team_dir / "search-log.jsonl").open("w", encoding="utf-8") as log_file:
                def record(entry):
                    entry["time"] = round(time.time(), 1)
                    log_file.write(json.dumps(entry) + "\n")
                    log_file.flush()
                started = time.time()
                report = MovesetSearch(pool, space, plan_config, config, on_evaluation=record).run(initial)
            print(f"  search: {len(report.steps)} steps, {time.time() - started:.0f}s", flush=True)
            problems = space.violations(report.choice)
            if problems:
                raise RuntimeError("the search produced an illegal team: " + "; ".join(problems))
            final_report, final_results = evaluate_report(
                pool, "final", report.plan, report.setup, held_out, plan_config
            )
            examples = []
            chosen = [r for r in final_results if r["won"]]
            chosen = sorted(chosen, key=lambda r: len(r["playerFainted"]))[:3]
            for record_ in chosen:
                trace = pool.trace(policy_spec(report.plan), record_["seed"], setup=report.setup)
                examples.append({
                    "seed": record_["seed"], "won": trace["won"], "player_fainted": trace["playerFainted"],
                    "death_pairs": trace["deathPairs"], "timeline": trace["timeline"],
                    "log": [line for line in trace["log"] if not line.startswith("|t:|")],
                })
        # Orders naming moves the search later dropped never fire; drop them from the outputs.
        final_plan = report.plan.prune(report.setup)
        team_card = describe_team(report.setup, space.start(), space)
        plan_card = describe_plan(final_plan, report.setup)
        print("\n".join("    " + line for line in (team_card + "\n" + plan_card).splitlines()), flush=True)
        (team_dir / "team.txt").write_text(team_card + "\n", encoding="utf-8")
        (team_dir / "plan.txt").write_text(plan_card + "\n", encoding="utf-8")
        (team_dir / "plan.json").write_text(json.dumps(final_plan.to_json(), indent=1) + "\n", encoding="utf-8")
        (team_dir / "team.json").write_text(
            json.dumps([dict(member) for member in report.setup.player_team], indent=1) + "\n", encoding="utf-8"
        )
        (team_dir / "examples.json").write_text(json.dumps(examples, indent=1) + "\n", encoding="utf-8")
        payload = {
            "team_index": index,
            "species": list(setup.player_species),
            "held_out_seeds": [held_out[0], held_out[-1]],
            "reports": [start_report, final_report],
            "movesets": {
                "start": [list(moves) for moves in space.start().movesets],
                "final": [list(moves) for moves in report.choice.movesets],
            },
            "items": {"start": list(space.start().items), "final": list(report.choice.items)},
            "steps": [step.__dict__ for step in report.steps],
            "config": {"plan": plan_config.__dict__, "moveset": config.__dict__},
        }
        (team_dir / "results.json").write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
        summary.append(payload)
    (arguments.output / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
