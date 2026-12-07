# Reproducing the results

This guide explains how to rerun the results of chapters 6 and 7 of the thesis: the production run of
the planner, the baseline grid and the ablation arms. Its last section covers the measurement of the
opponent AI's certainty in Section 4.3. The raw outputs of these runs (about 105 GB) are
not included. They are not needed, because every battle can be played again and comes out the same:

- the seeds are fixed in the code;
- the search budgets are counted in battles, not in time;
- the code gives the same numbers on any machine and any number of cores.

One name differs between the thesis and the code: the thesis calls the online engine of the code and
its logs the *override search* (Section 6.5).

## What the repository holds

| path | content |
|---|---|
| `results/<run>/` | each run's tables: `table.md` and `summary.json` |
| `results/ablation-report.*`, `results/death-report.*` | the two reports that chapter 7 cites |
| `results/ai-certainty/` | the measurement of the opponent AI's certainty (Section 4.3) and its inputs |
| `check_rerun.py` | compares rerun units with a published run |

| run | in the thesis | units |
|---|---|---:|
| `final-v1` | the production run: the planner on 1,000 boxes | 26,000 |
| `final-v1-extras` | the baseline grid (sub-question 1) | 26,000 |
| `final-v1-extras-fix` | three units of the grid played again on a PC (fight 5 of boxes 71, 118 and 753), where the cluster's replay check had stopped them because a simulator error's stack trace named the code's folder | 3 |
| `abl-reference` | the reference of the ablation arms | 130 (boxes 1-5) |
| `abl-<arm>` | the seven ablation arms (sub-question 2) | 2,600 each (boxes 1-100) |
| `abl-<arm>-ext` | the extension of three arms on fights 18, 19-20 and 27 | 600 each (boxes 101-300) |

A *unit* is one fight for one box. The Museum's two back-to-back battles (fights 19 and 20) are one
unit, chosen by `--fights 19`.

## What you need

- **Python 3.10 or newer**, standard library only.
- **Node.js** to build and run the engine (`README.md`, Setup).
- **What the runs used:** on the HPC3 cluster (Linux), Python 3.10.2 and Node.js 24.18.1.

## One switch for the production run

The production run's online engine let its rollouts keep the lengths already drawn for sleep,
confusion, partial trapping and locked moves. By default the code now redraws them in every rollout
from what a player knows. `--no-redraw-hidden` restores the production run's behaviour. It matters only
where the online engine plays; the ablation arms and the baseline grid play no online engine.

## Why a rerun gives the same numbers

All seeds are fixed in `team_composition/run_all_fights.py` (the constants at its top and `Budget`):

| what | seeds |
|---|---|
| a box: its catches, starter and genders | the box number (1-1,000) |
| the held-out battles that every result is measured on | 1,500,000,000 to 1,500,000,999, the same for every unit |
| validation (choosing between parties or plans) | 1,400,000,000 to 1,400,001,999 |
| the check after each search round | from 1,300,000,000 upward, 300 per check |
| ranking parties for the party restarts | 1,770,000,000 to 1,770,000,299 |
| the plan search | `--seed 1` |
| the online engine | the first 30 held-out seeds |
| the baseline grid | the same 1,000 held-out seeds; the first 100 are replayed against the run as a check |

This was checked:

- **Number of cores:** identical results on 4, 8, 16 and 32 cores, for a searched and a hard unit at
  full budget.
- **Windows against Linux:** one full box at the smoke budget, all 26 units, gave identical results in
  all 312 files.
- **Python 3.10 against 3.12 or newer:** some logged standard errors differ in their last digit, in the
  search logs and in `engine.json`, because Python 3.12 made `sum()` of floats compensated. No decision
  changed in that box's 17,887 search steps. For files that match to the last bit, use Python 3.10 or
  3.11.
- **This code against the published runs:** fights 2, 6 and 22 of box 1 (a trivial unit, a searched
  unit and a searched unit with the online engine), rerun on a Windows PC with `--no-redraw-hidden`,
  gave the same box, party, plan, 1,000 held-out battles and 30 online-engine battles as the production
  run on the cluster. The ablation arm `no-moves` on fight 6 of box 1 matched its published unit, and
  the baseline grid's extra battles of the three units matched theirs. The only differences are timings,
  the last-digit standard errors above, and the logged online-engine settings, which now name the
  switch.

## Rerunning one unit and checking it

On Linux or macOS, from the repository root after the setup in `README.md`:

```bash
python3 -m team_composition.run_all_fights --no-redraw-hidden --fights 6 --boxes 1 --workers 6 --output rerun
python3 check_rerun.py rerun results/final-v1/summary.json
```

On Windows (PowerShell), the same with `python`.

- **What the check compares:** each rerun unit's deathless win rate and mean deaths per battle over its
  1,000 held-out battles, which must equal the published run's `summary.json` exactly.
- **`--workers`:** the number of worker processes (default 10). It changes the time, not the results.
- **An ablation arm:** add `--ablation <arm>`, and check against `results/abl-<arm>/summary.json`. The
  arms are `reference`, `no-moves`, `no-items`, `no-plan`, `no-death-price`, `no-party-screen`,
  `budget-half` and `budget-double`.
- **The baseline grid:**
  - Play its extra battles with `--extras-of <folder>`, where `<folder>` is a rerun of the same units of
    `final-v1`.
  - The rerun replays the first 100 held-out battles and stops if they differ from the run.
  - Its tables give means per fight only. To compare a single unit's grid results, rerun every box of
    that fight.
- **Cost:** a unit's cost depends on its tier. These are means over `final-v1`, in core-hours on HPC3:

  | tier | units | core-hours per unit |
  |---|---:|---:|
  | trivial | 19.9% | 0.06 |
  | searched | 66.6% | 3.0 |
  | hard | 13.6% | 35.3 |

  The online engine adds about 11.6 core-hours when it plays. It plays on 29% of the units. On a
  6-core PC, fight 2 of box 1 takes seconds, fight 6 about 6 minutes, and fight 22 about 10 minutes with
  its online engine.

## Rerunning a whole run

| run | arguments |
|---|---|
| `final-v1` | `--no-redraw-hidden --fights 1-27 --boxes 1-1000` |
| `final-v1-extras` | `--extras-of final-v1 --fights 1-27 --boxes 1-1000` |
| `abl-reference` | `--ablation reference --fights 1-27 --boxes 1-5` |
| `abl-<arm>` | `--ablation <arm> --fights 1-27 --boxes 1-100` |
| `abl-<arm>-ext` | `--ablation <arm> --fights 18,19,27 --boxes 101-300` (`no-plan`, `no-death-price`, `no-party-screen`) |

- **Tables:** `--phase table` with the same arguments builds `table.md` and `summary.json` from a run's
  unit folders.
- **On a SLURM cluster:** `hpc/README.md` describes the setup: bundle, copy, a job array with one task
  per unit, then the tables.
- **The cost on HPC3:**
  - `final-v1`: 263,867 core-hours, about 264 per box.
  - The arms: 63,823 core-hours.
  - The extension: 18,744 core-hours.
  - The grid (`final-v1-extras`): 5,454 core-hours.

## Rebuilding the reports

With the run folders in `outputs/hpc/`, where `hpc/sync_down.sh` puts them:

```bash
python3 -m team_composition.ablation_report --run outputs/hpc/final-v1 \
    --extras outputs/hpc/final-v1-extras --extras outputs/hpc/final-v1-extras-fix \
    --arm reference=outputs/hpc/abl-reference \
    --arm no-moves=outputs/hpc/abl-no-moves --arm no-items=outputs/hpc/abl-no-items \
    --arm no-plan=outputs/hpc/abl-no-plan --arm no-plan=outputs/hpc/abl-no-plan-ext \
    --arm no-death-price=outputs/hpc/abl-no-death-price --arm no-death-price=outputs/hpc/abl-no-death-price-ext \
    --arm no-party-screen=outputs/hpc/abl-no-party-screen --arm no-party-screen=outputs/hpc/abl-no-party-screen-ext \
    --arm budget-half=outputs/hpc/abl-budget-half --arm budget-double=outputs/hpc/abl-budget-double \
    --output ablation-report.md

python3 -m team_composition.death_report --run outputs/hpc/final-v1 --units fight27 fight18 fight19-20 \
    --traces 10 --workers 10 --output death-report.md
```

- **Arms named twice:** an extended arm appears twice, once with its first folder and once with its
  `-ext` folder.
- **The death report replays** its sampled battles and checks each replay against the battle's record:
  the same winner and the same deaths.

## The opponent AI's certainty (Section 4.3)

The measurement plays one held-out battle against Brawly (seed 1,500,000,000) for each of boxes 1-300 of
`final-v1`, with each box's final plan and without the override search. At every decision of the
opponent AI it runs the AI 1,000 times more from the same state, with fresh seeds. It needs only each
box's plan and setup from the run, and `results/ai-certainty/plans/` holds exactly these: per box the
`plan.json` and the `final_setup` of `results.json`. So it reruns without the raw outputs:

```bash
node battle_solver/measure_ai_certainty.js --run results/ai-certainty/plans --unit fight27 \
    --boxes 1-300 --seeds-per-box 1 --samples 1000 --workers 10 --out outputs/ai-certainty
python3 battle_solver/ai_certainty_figures.py outputs/ai-certainty/decisions.jsonl
```

- **Cost:** about 9 core-hours; with 10 workers it took 54 minutes.
- **What to compare:** `decisions.jsonl` must equal `results/ai-certainty/decisions.jsonl` line for line,
  apart from the order of the lines. The second command prints the section's figures: the 8,621
  decisions, the certain share of the turn actions (40.9 ± 1.6%), the mean probability of the most
  likely action (79.4 ± 0.7%), and the options the AI ever picks.
- **Checked:** boxes 1-5 rerun from `results/ai-certainty/plans/` gave all 131 decisions of the published
  file unchanged.

## Not covered here

- **The raw outputs:** each unit's held-out battle records, search logs, evaluations and engine
  journals. Rerunning a unit writes them again.
- **The real playthrough (chapter 8):** it played the actual game once, whose random numbers no seed
  controls, so it cannot be rerun. Its logs are in `real-run/`, and `README.md` describes the tools it
  used.
