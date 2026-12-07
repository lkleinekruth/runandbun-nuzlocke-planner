"""Evaluate the online turn engine against its plan on the same held-out seeds.

For every case (a team and its searched plan): play the held-out seeds with
the plan alone and with the online engine on top of it
(`fight_planner.OnlineConfig`: at every decision, race all legal options on
shared rollouts and override the plan only when a gain is confirmed on fresh
seeds), then compare them seed by seed (`fight_planner.paired_comparison`).

An online battle costs minutes, because every decision runs a search, so
each online battle is appended to `online-battles.jsonl` the moment it ends
(workers take one seed at a time); a rerun with the same output and settings
skips the seeds already played.

Example (repository root):
    python -m battle_solver.run_online_engine \\
        --teams outputs/fight27/teams.json \\
        --case team4=outputs/fight27/movesets/team4 --battles 200 \\
        --output outputs/fight27/engine
"""

from __future__ import annotations

import argparse
from dataclasses import replace
import json
from pathlib import Path
import time

from battle_solver.fight_planner import (
    ExecutorPool, FightPlan, FightSetup, OnlineConfig, describe_plan, describe_search, online_usage,
    paired_comparison, policy_spec, summarize,
)
from battle_solver.run_fight_planner import HELD_OUT_SEED_BASE


def load_case(argument: str, teams_payload: dict, max_turns: int) -> tuple[str, FightSetup, FightPlan]:
    """`NAME=DIR`, where DIR holds the case's team.json and plan.json."""

    if "=" not in argument:
        raise ValueError(f"--case expects NAME=DIR, got {argument!r}")
    name, directory = argument.split("=", 1)
    folder = Path(directory)
    team = json.loads((folder / "team.json").read_text(encoding="utf-8"))
    plan = FightPlan.from_json(json.loads((folder / "plan.json").read_text(encoding="utf-8")))
    setup = FightSetup(
        player_team=tuple(team),
        opponent_team=tuple(teams_payload["opponent_team"]),
        trainer=str(teams_payload.get("trainer", "Trainer")),
        format_id=str(teams_payload.get("format_id", "gen8runbun")),
        max_turns=max_turns,
    )
    return name, setup, plan.prune(setup)


def score_line(label: str, score) -> str:
    within = " ".join(f"<={k}:{score.win_within(k):.1%}" for k in range(4))
    return (
        f"  {label:<8} win {score.win_rate:6.1%}  wins with deaths {within}  "
        f"nuzlocke {score.nuzlocke_value():.4f}  deaths {score.mean_player_fainted:.2f}  errors {score.errors}"
    )


def read_jsonl(path: Path) -> list[dict]:
    """The journal's records; a cut-off last line (a run killed mid-write) is skipped."""

    if not path.exists():
        return []
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    records = []
    for index, line in enumerate(lines):
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            if index != len(lines) - 1:
                raise
            print(f"  skipping a cut-off last line in {path}", flush=True)
    return records


def timeline_text(trace: dict) -> list[str]:
    lines = []
    for entry in trace.get("timeline", ()):
        if not entry.get("action"):
            continue
        marker = "  <== engine override" if entry.get("rule") == "online" else ""
        lines.append(
            f"    t{entry['turn']:>2} {entry['own']:<16} vs {entry['opponent']:<16} "
            f"{entry['action']:<22} ({entry.get('rule')}) trainer {entry.get('trainer')}{marker}"
        )
    return lines


def write_examples(pool, plan_spec, online_spec, seeds, plan_by_seed, online_by_seed, setup, folder: Path) -> None:
    """Both policies' battles on seeds where their outcomes differ, with the engine's override cards."""

    if not seeds:
        (folder / "examples.txt").write_text("No seed with different outcomes.\n", encoding="utf-8")
        return
    plan_traces = pool.traces(plan_spec, seeds)
    online_traces = pool.traces(online_spec, seeds)
    text = []
    payload = []
    for seed, plan_trace, online_trace in zip(seeds, plan_traces, online_traces):
        def outcome(record):
            return f"{'won' if record['won'] else 'lost'}, our deaths {record['playerFainted'] or 'none'}"

        text.append(f"=== seed {seed}: plan {outcome(plan_by_seed[seed])}; online {outcome(online_by_seed[seed])}")
        text.append("  plan alone:")
        text.extend(timeline_text(plan_trace))
        text.append("  plan + online engine:")
        text.extend(timeline_text(online_trace))
        for entry in online_trace.get("timeline", ()):
            search = entry.get("search")
            if search and search.get("deviated"):
                heading = f"  -- override on turn {entry['turn']}: {entry['own']} vs {entry['opponent']}"
                text.append(describe_search(search, setup, heading=heading))
        text.append("")
        payload.append({"seed": seed, "plan": plan_trace, "online": online_trace})
    (folder / "examples.txt").write_text("\n".join(text) + "\n", encoding="utf-8")
    (folder / "examples.json").write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--teams", type=Path, required=True,
                        help="teams JSON (opponent team, trainer, format), e.g. outputs/fight27/teams.json")
    parser.add_argument("--case", action="append", required=True,
                        help="NAME=DIR with DIR/team.json and DIR/plan.json; repeat for several cases")
    parser.add_argument("--battles", type=int, default=100, help="held-out seeds per case")
    parser.add_argument("--seed-base", type=int, default=HELD_OUT_SEED_BASE)
    parser.add_argument("--max-turns", type=int, default=100)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--block", type=int, default=0,
                        help="print a progress line every this many online battles (default: the worker count)")
    defaults = OnlineConfig()
    parser.add_argument("--objective", choices=("nuzlocke", "soft-win", "win"), default=defaults.objective)
    parser.add_argument("--death-factor", type=float, default=defaults.death_factor)
    parser.add_argument("--batches", default=",".join(str(value) for value in defaults.batches),
                        help="rollouts per option added in each racing round")
    parser.add_argument("--z-drop", type=float, default=defaults.z_drop)
    parser.add_argument("--z-select", type=float, default=defaults.z_select)
    parser.add_argument("--confirm", type=int, default=defaults.confirm,
                        help="fresh paired rollouts confirming a candidate (0: none)")
    parser.add_argument("--z-confirm", type=float, default=defaults.z_confirm)
    parser.add_argument("--min-gain", type=float, default=defaults.min_gain)
    parser.add_argument("--max-rollouts", type=int, default=defaults.max_rollouts)
    parser.add_argument("--horizon", type=int, default=defaults.horizon, help="rollout turns (0 = to the end)")
    parser.add_argument("--no-replacements", action="store_true",
                        help="leave replacements after a faint to the plan")
    parser.add_argument("--no-redraw-hidden", action="store_true",
                        help="let rollouts keep the drawn lengths of sleep, confusion, partial trapping and locked "
                             "moves (as in the production run final-v1)")
    parser.add_argument("--reuse-plan-battles", action="store_true",
                        help="take the plan-alone battles from an earlier run's plan-battles.json when it has every "
                             "seed (e.g. to summarise a stopped run after the executor changed)")
    parser.add_argument("--examples", type=int, default=4, help="traced seeds with different outcomes per case")
    parser.add_argument("--advice-demo", type=int, default=None, metavar="SEED",
                        help="also write per-decision advice cards with exact one-turn risk for this seed")
    parser.add_argument("--ai-samples", type=int, default=64, help="advice demo: trainer-AI draws per decision")
    parser.add_argument("--max-executions", type=int, default=20000,
                        help="advice demo: simulator runs per joint action for the exact risk")
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()

    teams_payload = json.loads(arguments.teams.read_text(encoding="utf-8"))
    cases = [load_case(argument, teams_payload, arguments.max_turns) for argument in arguments.case]
    config = OnlineConfig(
        objective=arguments.objective,
        death_factor=arguments.death_factor,
        batches=tuple(int(value) for value in arguments.batches.split(",") if value.strip()),
        z_drop=arguments.z_drop,
        z_select=arguments.z_select,
        confirm=arguments.confirm,
        z_confirm=arguments.z_confirm,
        min_gain=arguments.min_gain,
        max_rollouts=arguments.max_rollouts,
        horizon=arguments.horizon,
        replacements=not arguments.no_replacements,
        redraw_hidden=not arguments.no_redraw_hidden,
    )
    seeds = [arguments.seed_base + offset for offset in range(arguments.battles)]
    block = arguments.block or arguments.workers
    arguments.output.mkdir(parents=True, exist_ok=True)
    summary = []
    for name, setup, plan in cases:
        folder = arguments.output / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "plan.txt").write_text(describe_plan(plan, setup) + "\n", encoding="utf-8")
        opponents = setup.opponent_count
        plan_spec = policy_spec(plan)
        online_spec = policy_spec(plan, kind="online", online=config)
        print(f"case {name}: {', '.join(setup.player_species)}", flush=True)
        with ExecutorPool(setup, workers=arguments.workers, chunk_size=1) as pool:
            started = time.time()
            saved_plan = folder / "plan-battles.json"
            reused = None
            if arguments.reuse_plan_battles and saved_plan.exists():
                by_seed = {record["seed"]: record for record in json.loads(saved_plan.read_text(encoding="utf-8"))}
                if all(seed in by_seed for seed in seeds):
                    reused = [by_seed[seed] for seed in seeds]
                    print(f"  plan battles reused from {saved_plan}", flush=True)
            if reused is not None:
                plan_results = reused
            else:
                plan_results = pool.evaluate(plan_spec, seeds)
                saved_plan.write_text(json.dumps(plan_results) + "\n", encoding="utf-8")
            plan_seconds = time.time() - started
            plan_score = summarize(plan_results, opponents)
            print(score_line("plan", plan_score) + f"  ({plan_seconds:.0f}s)", flush=True)

            journal = folder / "online-battles.jsonl"
            config_file = folder / "online-config.json"
            settings = {"online": config.to_json(), "plan": plan.to_json(), "team": [dict(m) for m in setup.player_team]}
            if journal.exists() and config_file.exists():
                previous = json.loads(config_file.read_text(encoding="utf-8"))
                if previous != settings:
                    raise SystemExit(
                        f"{journal} was played with other settings ({config_file}); use a new --output"
                    )
            config_file.write_text(json.dumps(settings, indent=1) + "\n", encoding="utf-8")
            wanted = set(seeds)
            done = {record["seed"]: record for record in read_jsonl(journal) if record["seed"] in wanted}
            remaining = [seed for seed in seeds if seed not in done]
            if done:
                print(f"  resuming: {len(done)} online battles already played", flush=True)
            online_started = time.time()
            played = 0

            def save(record: dict) -> None:
                # Called once per finished battle, one call at a time.
                nonlocal played
                record["finishedSeconds"] = round(time.time() - online_started, 1)
                with journal.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record) + "\n")
                done[record["seed"]] = record
                played += 1
                if played % block and played != len(remaining):
                    return
                elapsed = time.time() - online_started
                so_far = [done[seed] for seed in seeds if seed in done]
                comparison = paired_comparison(plan_results, so_far, opponents, death_factor=config.death_factor)
                print(
                    f"  online {len(so_far)}/{len(seeds)}  {elapsed / played:.0f}s wall time per battle, "
                    f"ETA {(len(remaining) - played) * elapsed / played / 60:.0f} min  |  "
                    f"wins +{comparison['wins_gained']}/-{comparison['wins_lost']}  "
                    f"<=2 deaths +{comparison['wins_within_2_gained']}/-{comparison['wins_within_2_lost']}  "
                    f"value {comparison['nuzlocke_value_difference']:+.4f}",
                    flush=True,
                )

            if remaining:
                pool.evaluate_streaming(online_spec, remaining, save)
            online_results = [done[seed] for seed in seeds]
            online_score = summarize(online_results, opponents)
            comparison = paired_comparison(plan_results, online_results, opponents, death_factor=config.death_factor)
            usage = online_usage(online_results)
            print(score_line("plan", plan_score), flush=True)
            print(score_line("online", online_score), flush=True)
            se = comparison["nuzlocke_value_difference_se"]
            print(
                f"  paired: value {comparison['nuzlocke_value_difference']:+.4f} +/- {se or 0.0:.4f}  "
                f"wins +{comparison['wins_gained']}/-{comparison['wins_lost']} (p {comparison['wins_sign_test_p']:.3f})  "
                f"<=2-death wins +{comparison['wins_within_2_gained']}/-{comparison['wins_within_2_lost']} "
                f"(p {comparison['wins_within_2_sign_test_p']:.3f})  identical {comparison['identical_outcomes']}/{comparison['seeds']}",
                flush=True,
            )
            print(
                f"  engine: {usage['searched_per_battle']:.1f} searched decisions and "
                f"{usage['deviations_per_battle']:.2f} overrides per battle, "
                f"{usage['candidates_not_confirmed']} candidates not confirmed, "
                f"{usage['rollouts_per_decision']:.0f} rollouts per decision",
                flush=True,
            )
            plan_by_seed = {record["seed"]: record for record in plan_results}
            online_by_seed = {record["seed"]: record for record in online_results}

            def outcome_key(record):
                return (record["won"], -len(record["playerFainted"]))

            better = [seed for seed in seeds if outcome_key(online_by_seed[seed]) > outcome_key(plan_by_seed[seed])]
            worse = [seed for seed in seeds if outcome_key(online_by_seed[seed]) < outcome_key(plan_by_seed[seed])]
            half = max(1, arguments.examples // 2) if arguments.examples else 0
            example_seeds = (better[:half] + worse[:half])[: arguments.examples]
            if arguments.examples:
                write_examples(pool, plan_spec, online_spec, example_seeds, plan_by_seed, online_by_seed, setup, folder)
            if arguments.advice_demo is not None:
                demo_config = replace(config, exact_risk={
                    "aiSamples": arguments.ai_samples, "maxExecutions": arguments.max_executions,
                })
                trace = pool.trace(policy_spec(plan, kind="online", online=demo_config), arguments.advice_demo)
                cards = [
                    f"Advice demo, seed {arguments.advice_demo}: "
                    f"{'won' if trace['won'] else 'lost'}, our deaths {trace['playerFainted'] or 'none'}",
                    "",
                ]
                for entry in trace.get("timeline", ()):
                    if entry.get("search"):
                        heading = f"Turn {entry['turn']}: {entry['own']} vs {entry['opponent']}"
                        cards.append(describe_search(entry["search"], setup, heading=heading))
                        cards.append(f"  -> played: {entry['action']}; trainer: {entry.get('trainer')}")
                        cards.append("")
                (folder / "advice-demo.txt").write_text("\n".join(cards) + "\n", encoding="utf-8")
                (folder / "advice-demo.json").write_text(json.dumps(trace, indent=1) + "\n", encoding="utf-8")
        payload = {
            "case": name,
            "species": list(setup.player_species),
            "seeds": [seeds[0], seeds[-1]],
            "online_config": config.to_json(),
            "plan": plan.to_json(),
            "plan_score": plan_score.to_dict(),
            "online_score": online_score.to_dict(),
            "paired": comparison,
            "online_usage": {key: value for key, value in usage.items() if key != "events"},
            "deviations": usage["events"],
            "seeds_online_better": better,
            "seeds_online_worse": worse,
            "plan_seconds": round(plan_seconds, 1),
            "online_seconds_this_run": round(time.time() - online_started, 1),
        }
        (folder / "results.json").write_text(json.dumps(payload, indent=1) + "\n", encoding="utf-8")
        summary.append(payload)
    # Several invocations may share one output (e.g. different --battles per
    # case): keep the other cases already summarised there.
    summary_file = arguments.output / "summary.json"
    names = {entry["case"] for entry in summary}
    previous = json.loads(summary_file.read_text(encoding="utf-8")) if summary_file.exists() else []
    merged = [entry for entry in previous if entry.get("case") not in names] + summary
    summary_file.write_text(json.dumps(merged, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
