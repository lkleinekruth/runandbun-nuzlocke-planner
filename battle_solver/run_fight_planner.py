"""Search a fight plan for one or more exact teams and evaluate it.

For every requested team: evaluate the baselines (the trainer AI playing our
side, and the empty plan = take sure KOs, otherwise the trainer AI's choice),
optionally search a plan (`fight_planner.PlanSearch`), and evaluate everything
on the same held-out seeds, which the search never sees.

With `--restarts R`, R independent searches run per team (the first starts
from `--initial-plan(s)` when given, the others from scratch with the next
search seeds); each result is scored on separate validation seeds and only the
best one is evaluated on the held-out seeds.

Example (repository root):
    python -m battle_solver.run_fight_planner \\
        --teams outputs/fight27/teams.json --team-index 4 --search \\
        --output outputs/fight27/team4
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import time

from battle_solver.fight_planner import (
    ExecutorPool, FightPlan, PlanSearch, SearchConfig, death_pair_frequencies, describe_plan, ko_credit,
    load_fight_setups, pair_frequencies, policy_spec, rule_usage, summarize,
)

HELD_OUT_SEED_BASE = 1_500_000_000
VALIDATION_SEED_BASE = 1_400_000_000


def example_battles(pool, spec, results, wins=3, losses=2):
    """Decision timelines (and full protocol logs) of a few held-out wins and losses."""

    chosen = [record for record in results if record["won"]][:wins]
    chosen += [record for record in results if not record["won"]][:losses]
    examples = []
    for record in chosen:
        trace = pool.trace(spec, record["seed"])
        examples.append({
            "seed": record["seed"],
            "won": trace["won"],
            "player_fainted": trace["playerFainted"],
            "opponent_fainted": trace["opponentFainted"],
            "death_pairs": trace["deathPairs"],
            "timeline": trace["timeline"],
            "log": [line for line in trace["log"] if not line.startswith("|t:|")],
        })
    return examples


def evaluate_report(pool, label, spec, seeds, opponent_species, keep=None, config=None):
    started = time.time()
    results = pool.evaluate(spec, seeds)
    score = summarize(results, len(opponent_species))
    report = {
        "label": label,
        "policy": spec,
        "score": score.to_dict(),
        "ko_share": ko_credit(results, opponent_species),
        "death_pairs": dict(list(death_pair_frequencies(results).items())[:12]),
        "rules": rule_usage(results),
        "top_pairs": dict(list(pair_frequencies(results).items())[:12]),
        "mean_switches": sum(record["switches"] for record in results) / max(1, len(results)),
        "mean_turns": sum(record["turns"] for record in results) / max(1, len(results)),
        "seconds": round(time.time() - started, 1),
    }
    if config is not None:
        report["objective"] = {
            "mode": config.objective,
            "value": score.objective(config.removed_weight, config.objective, config.soft_base, config.death_factor),
        }
    if keep is not None:
        keep[label] = results
    low, high = score.to_dict()["win_rate_95ci"]
    within = " ".join(f"<={k}:{score.win_within(k):.1%}" for k in range(4))
    print(
        f"  {label:<14} win {score.win_rate:6.1%} [{low:.1%}, {high:.1%}]  wins with deaths {within}  "
        f"soft {score.soft_win():.3f}  nuzlocke {score.nuzlocke_value():.3f}  removed {score.removed_fraction:5.1%}  "
        f"deaths {score.mean_player_fainted:4.2f}  errors {score.errors}",
        flush=True,
    )
    return report


def load_plan(path):
    return FightPlan.from_json(json.loads(Path(path).read_text(encoding="utf-8")))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--teams", type=Path, required=True, help="teams JSON written by an export script")
    parser.add_argument("--team-index", default="all", help="comma-separated team indices in run order, or 'all'")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--held-out-battles", type=int, default=1000)
    parser.add_argument("--max-turns", type=int, default=100)
    parser.add_argument("--skip-baselines", action="store_true",
                        help="do not evaluate the trainer-AI and empty-plan baselines")
    parser.add_argument("--search", action="store_true", help="search a plan (otherwise baselines only)")
    parser.add_argument("--initial-plan", type=Path, help="JSON plan to start the (first) search from")
    parser.add_argument("--initial-plans",
                        help="per-team starting plans as a path pattern with {index}, e.g. plans/team{index}.json; "
                             "overrides --initial-plan for teams whose file exists")
    parser.add_argument("--restarts", type=int, default=1,
                        help="independent searches per team; the best on the validation seeds is kept")
    parser.add_argument("--validation-battles", type=int, default=500,
                        help="battles per restart on the validation seeds (only used with --restarts > 1)")
    parser.add_argument("--rounds", type=int, default=SearchConfig.rounds)
    parser.add_argument("--screen-battles", type=int, default=SearchConfig.screen_battles)
    parser.add_argument("--confirm-battles", type=int, default=SearchConfig.confirm_battles)
    parser.add_argument("--finalists", type=int, default=SearchConfig.finalists)
    parser.add_argument("--top-pairs", type=int, default=SearchConfig.top_pairs)
    parser.add_argument("--death-pairs", type=int, default=SearchConfig.death_pairs,
                        help="nuzlocke: how many of the matchups our Pokemon die in are searched as well")
    parser.add_argument("--removed-weight", type=float, default=SearchConfig.removed_weight,
                        help="weight of removed fraction under --objective win-plus-removed")
    parser.add_argument("--objective", choices=("soft-win", "nuzlocke", "win-plus-removed"),
                        default=SearchConfig.objective)
    parser.add_argument("--soft-base", type=float, default=SearchConfig.soft_base,
                        help="each knockout short of a win divides a battle's value by this")
    parser.add_argument("--death-factor", type=float, default=SearchConfig.death_factor,
                        help="nuzlocke: each of our deaths multiplies a battle's value by this")
    parser.add_argument("--accept-z", type=float, default=SearchConfig.accept_z,
                        help="keep a change only if its paired gain exceeds this many standard errors")
    parser.add_argument("--replan-battles", type=int, default=0,
                        help="also evaluate the plan with replanning rollouts on the first N held-out seeds")
    parser.add_argument("--replan-rollouts", type=int, default=6, help="rollouts per option per decision")
    parser.add_argument("--replan-margin", type=float, default=0.0,
                        help="replanning overrides the plan only if an option beats it by this much")
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    if arguments.restarts < 1:
        parser.error("--restarts must be at least 1")

    setups = load_fight_setups(arguments.teams, max_turns=arguments.max_turns)
    if arguments.team_index != "all":
        by_index = dict(setups)
        wanted = [int(value) for value in arguments.team_index.split(",") if value.strip()]
        setups = [(index, by_index[index]) for index in wanted if index in by_index]
    if not setups:
        parser.error("no team matches --team-index")
    arguments.output.mkdir(parents=True, exist_ok=True)
    held_out = [HELD_OUT_SEED_BASE + offset for offset in range(arguments.held_out_battles)]
    validation = [VALIDATION_SEED_BASE + offset for offset in range(arguments.validation_battles)]
    base_config = SearchConfig(
        screen_battles=arguments.screen_battles,
        confirm_battles=arguments.confirm_battles,
        finalists=arguments.finalists,
        rounds=arguments.rounds,
        top_pairs=arguments.top_pairs,
        removed_weight=arguments.removed_weight,
        objective=arguments.objective,
        soft_base=arguments.soft_base,
        death_factor=arguments.death_factor,
        death_pairs=arguments.death_pairs,
        accept_z=arguments.accept_z,
        seed=arguments.seed,
    )
    summary = []
    for index, setup in setups:
        print(f"team {index}: {', '.join(setup.player_species)}", flush=True)
        team_dir = arguments.output / f"team{index}"
        team_dir.mkdir(parents=True, exist_ok=True)
        held_out_results: dict = {}
        initial = None
        if arguments.initial_plans and Path(arguments.initial_plans.format(index=index)).exists():
            initial = load_plan(arguments.initial_plans.format(index=index))
        elif arguments.initial_plan:
            initial = load_plan(arguments.initial_plan)
        restarts = []
        plan = None
        with ExecutorPool(setup, workers=arguments.workers) as pool:
            reports = []
            if not arguments.skip_baselines:
                reports.append(evaluate_report(
                    pool, "trainer-ai", policy_spec(kind="ai"), held_out, setup.opponent_species,
                ))
                reports.append(evaluate_report(
                    pool, "empty-plan", policy_spec(FightPlan()), held_out, setup.opponent_species,
                ))
            if initial is not None:
                reports.append(evaluate_report(
                    pool, "initial-plan", policy_spec(initial), held_out, setup.opponent_species,
                    config=base_config,
                ))
            if arguments.search:
                for restart in range(arguments.restarts):
                    start = initial if restart == 0 else None
                    config = SearchConfig(**{**base_config.__dict__, "seed": arguments.seed + restart})
                    suffix = "" if arguments.restarts == 1 else f"-r{restart}"
                    print(f" search{suffix} (seed {config.seed}, {'warm' if start else 'cold'} start)", flush=True)
                    with (team_dir / f"search-log{suffix}.jsonl").open("w", encoding="utf-8") as log_file:
                        def record(entry):
                            entry["time"] = round(time.time(), 1)
                            log_file.write(json.dumps(entry) + "\n")
                            log_file.flush()
                        started = time.time()
                        result = PlanSearch(pool, config, on_evaluation=record).run(start)
                    candidate = result.plan
                    (team_dir / f"plan{suffix}.json").write_text(
                        json.dumps(candidate.to_json(), indent=1) + "\n", encoding="utf-8"
                    )
                    print(
                        f"  search{suffix}: {len(result.steps)} steps, {result.battles_played} battles so far, "
                        f"{time.time() - started:.0f}s",
                        flush=True,
                    )
                    entry = {
                        "restart": restart,
                        "seed": config.seed,
                        "start": "warm" if start else "cold",
                        "plan": candidate.to_json(),
                        "steps": [step.__dict__ for step in result.steps],
                    }
                    if arguments.restarts > 1:
                        validation_results = pool.evaluate(policy_spec(candidate), validation)
                        score = summarize(validation_results, len(setup.opponent_species))
                        entry["validation"] = score.to_dict()
                        entry["validation_objective"] = score.objective(
                            config.removed_weight, config.objective, config.soft_base, config.death_factor,
                        )
                        print(
                            f"  validation{suffix}: objective {entry['validation_objective']:.4f}  "
                            f"win {score.win_rate:.1%}  "
                            + " ".join(f"<={k}:{score.win_within(k):.1%}" for k in range(4)),
                            flush=True,
                        )
                    restarts.append(entry)
                best = max(restarts, key=lambda item: item.get("validation_objective", 0.0))
                plan = FightPlan.from_json(best["plan"])
                (team_dir / "plan.json").write_text(json.dumps(plan.to_json(), indent=1) + "\n", encoding="utf-8")
                card = describe_plan(plan, setup)
                (team_dir / "plan.txt").write_text(card + "\n", encoding="utf-8")
                print(f"  chosen: restart {best['restart']} ({best['start']} start)", flush=True)
                print("\n".join("    " + line for line in card.splitlines()), flush=True)
                reports.append(evaluate_report(
                    pool, "searched-plan", policy_spec(plan), held_out, setup.opponent_species, held_out_results,
                    config=base_config,
                ))
                examples = example_battles(pool, policy_spec(plan), held_out_results["searched-plan"])
                (team_dir / "examples.json").write_text(json.dumps(examples, indent=1) + "\n", encoding="utf-8")
            if arguments.replan_battles:
                base_plan = plan or initial or FightPlan()
                subset = held_out[: arguments.replan_battles]
                replan = {"rollouts": arguments.replan_rollouts, "margin": arguments.replan_margin}
                reports.append(evaluate_report(
                    pool, "plan-subset", policy_spec(base_plan), subset, setup.opponent_species
                ))
                reports.append(evaluate_report(
                    pool, "plan+replan", policy_spec(base_plan, kind="replan", replan=replan), subset,
                    setup.opponent_species,
                ))
        payload = {
            "team_index": index,
            "species": list(setup.player_species),
            "held_out_seeds": [held_out[0], held_out[-1]],
            "validation_seeds": [validation[0], validation[-1]] if arguments.restarts > 1 else None,
            "reports": reports,
            "search_config": base_config.__dict__ if arguments.search else None,
            "restarts": restarts,
            "plan": plan.to_json() if plan else None,
        }
        (team_dir / "results.json").write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
        summary.append(payload)
    (arguments.output / "summary.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
