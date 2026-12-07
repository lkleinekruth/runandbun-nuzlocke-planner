# Risk-Aware Battle-Planning in a Pokémon Nuzlocke Setting

This repository holds the code of the bachelor's thesis *Risk-Aware Battle-Planning in a Pokémon Nuzlocke
Setting* (Cognitive Science, Osnabrück University, 2026). It plans the trainer battles of a Nuzlocke run of
*Pokémon Run & Bun*, from the first fight up to the first gym leader, Brawly. For each fight it chooses the
party, its moves and items, and a short, readable plan for the battle, and it judges every choice by playing
the fight many times in a simulator of the game. It also holds the tools with which the planner advised a
real playthrough of the game.

## Contents

| folder | what it holds |
|---|---|
| `team_composition/` | the pipeline over all fights (`run_all_fights.py`): box, party, moves, items and plan of each fight; the reports of the evaluation; the tools of the real playthrough |
| `battle_solver/` | the fight planner (`fight_planner.py`), the plan executor in the simulator (`plan_executor.js`), the override search, the measurement of the opponent AI's certainty, and the battle mirror of the real playthrough |
| `value_estimator/` | the legal team sampler: which Pokémon, forms and moves a player can have at each fight, with its game data |
| `hpc/` | scripts to run the evaluation on a SLURM cluster |
| `pokemon-showdown-runandbun/` | the battle engine: a modified fork of [Pokémon Showdown](https://github.com/smogon/pokemon-showdown) with Run & Bun's mechanics, its opponent AI and the campaign's trainer data |
| `reference/` | two documents of Run & Bun from which the code reads the trainer teams and the learnsets (see `reference/README.md`) |
| `real-run/` | the logs of the real playthrough: every fight's plan, prediction and turn-by-turn log (see `real-run/README.md`) |
| `REPRODUCE.md`, `check_rerun.py` | how to reproduce the results of the thesis, and the check of a rerun |
| `FLAGS.md` | the command-line options of the main scripts |

## Requirements

- **Python 3.10 or newer.** The planner uses the standard library only.
- **Node.js 22 or newer** to build the engine. Running it needs Node.js 18 or newer, found on `PATH` or named
  by the environment variable `SHOWDOWN_NODE`.

## Setup

Build the engine and its trainer database once:

```bash
cd pokemon-showdown-runandbun
npm ci
node build
python rollout/import_trainers.py
cd ..
```

Then make both the repository and the engine folder importable. On Linux or macOS:

```bash
export PYTHONPATH="$PWD:$PWD/pokemon-showdown-runandbun"
```

On Windows (PowerShell):

```powershell
$env:PYTHONPATH = "$PWD;$PWD\pokemon-showdown-runandbun"
```

## Tests

```bash
python run_tests.py
```

It runs the unit tests of the three Python folders and of the engine's Python runtime.

## Planning fights

Plan fight 6 for box 1 (the sampled catches of one run) with six worker processes:

```bash
python -m team_composition.run_all_fights --fights 6 --boxes 1 --workers 6 --output runs/example
```

The unit folder `runs/example/fight06/box1/` then holds the box, the party, the plan and the results of
1,000 held-out battles. `--fights 1-27 --boxes 1-1000` is the whole evaluation of the thesis.
`REPRODUCE.md` explains the runs, their seeds and their cost, and `FLAGS.md` the options.

## The real playthrough

`team_composition/real_run_app.py --run <run folder>` is the local web app that planned each fight of the
real playthrough from the player's actual box and followed every battle in the simulator turn by turn.
It needs the [mGBA](https://mgba.io/) emulator (0.10 or later), your own copy of the game, the community
[Run & Bun exporter](https://github.com/luisvega23/pokemon-run-bun-exporter) (GPL-3.0, not included) for the
box, and the script `battle_solver/runbun_battle_hp.lua` in mGBA for the HP bars. No game files are
included. The logs of the playthrough are in `real-run/`, and the full recording (with each fight's plan
card) is on [YouTube](https://youtu.be/S3z5B-q8QUg).

## Licence and credits

- The code of this repository is under the MIT licence (`LICENSE`).
- The engine in `pokemon-showdown-runandbun/` is a modified fork of Pokémon Showdown, © Guangcong Luo and
  other contributors, under the MIT licence in its own `LICENSE`.
- *Pokémon Run & Bun* is a fan-made ROM hack of *Pokémon Emerald* by Dekzeh. The two documents in
  `reference/` are from its documentation and are included only so that the code can run.
- Pokémon and all related names are trademarks of Nintendo, Creatures and Game Freak. This project is not
  affiliated with them or with the authors of Run & Bun.

The computations of the thesis ran on the HPC3 cluster of Osnabrück University, funded by the Deutsche
Forschungsgemeinschaft (DFG), project number 456666331.
