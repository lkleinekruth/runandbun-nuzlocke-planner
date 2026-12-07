# Command-line options

The options of the main scripts, as their `--help` prints them. Run the Python modules from the
repository root with the `PYTHONPATH` of `README.md` (`python -m team_composition.run_all_fights ...`).

## Planning

### `python -m team_composition.run_all_fights`

The pipeline over all fights: per (fight unit, box) the party, moves, items and plan, then the held-out battles and the online engine. Also the ablation arms (`--ablation`), the baseline grid (`--extras-of`), one SLURM array task (`--task`) and the tables (`--phase table`).

```
usage: python.exe -m team_composition.run_all_fights [-h] [--fights FIGHTS] [--boxes BOXES]
                                                     [--phase {all,plan,engine,table}] [--workers WORKERS]
                                                     [--list-tasks] [--task TASK] [--smoke]
                                                     [--held-out-battles HELD_OUT_BATTLES]
                                                     [--max-turns MAX_TURNS]
                                                     [--trivial-deathless TRIVIAL_DEATHLESS]
                                                     [--stop-deathless STOP_DEATHLESS]
                                                     [--check-battles CHECK_BATTLES]
                                                     [--hard-below HARD_BELOW]
                                                     [--party-restarts PARTY_RESTARTS]
                                                     [--rank-battles RANK_BATTLES] [--restarts RESTARTS]
                                                     [--restart-rounds RESTART_ROUNDS]
                                                     [--restart-battles RESTART_BATTLES]
                                                     [--restart-battles-small RESTART_BATTLES_SMALL]
                                                     [--validation-battles VALIDATION_BATTLES]
                                                     [--engine-below ENGINE_BELOW]
                                                     [--engine-seeds ENGINE_SEEDS]
                                                     [--engine-max-rollouts ENGINE_MAX_ROLLOUTS]
                                                     [--rounds ROUNDS] [--plan-rounds PLAN_ROUNDS]
                                                     [--seed SEED]
                                                     [--ablation {none,reference,no-moves,no-items,no-plan,no-death-price,no-party-screen,budget-half,budget-double}]
                                                     [--extras-of EXTRAS_OF] [--no-redraw-hidden]
                                                     --output OUTPUT

Plan every fight of the progression from sampled Nuzlocke boxes.

For each fight unit and box seed (a "unit" is one fight, or a gauntlet of
fights played without healing: the Slateport Museum grunts, fights 19-20):

1. the run's box at the fight (`LegalTeamSampler.sample_run_box`: the same
   seed holds the same catches at every fight, each area's encounter taken
   as soon as the area is reached), with genders fixed per catch;
2. the opponent: fight 1's rival team follows the box's starter;
3. the box planner's party screen (plan-free battles), then the screened
   party's plan-free result on the held-out seeds;
4. a budget that follows difficulty (the frozen version for the final
   run): no search when the screened party already wins without a death in at
   least `--trivial-deathless` of the held-out battles ("trivial"); otherwise
   the plan + move + item search, up to `--rounds` rounds (3), stopped
   after a round once a check shows that deathless rate ("searched"); if the
   searched team still wins deathless in under `--hard-below` of the check
   battles ("hard"), the same pipeline on the party screen's next best
   parties (`--party-restarts` parties in all, ranked on `--rank-battles`
   common seeds under the screen's policy), the best of them and the screened
   party picked on `--validation-battles` fresh seeds (the
   plan-free screen cannot rank parties that end far apart once searched;
   ties keep the screened party). Plan searches from scratch on the
   searched team (`--restarts`) are available and off by default;
5. the final team and plan on the held-out seeds.

Once a box has every fight planned, the online turn engine runs on
its units whose final plan wins deathless in under `--engine-below` of the
held-out battles, on their first `--engine-seeds` held-out seeds, paired with
the plan alone on the same seeds. Then the next box starts, so a run stopped
early leaves complete runs across all fights.

Every evaluation (party screen, search, held-out, engine) is logged for the
team evaluator (`team_composition/evaluation_log.py`). The run is resumable:
a unit with `results.json` is skipped, an interrupted unit starts over, and
engine battles are journaled one by one. On one machine, `table.md` and
`summary.json` are rebuilt after every unit.

On a SLURM cluster (`hpc/`) every (fight unit, box) is one array
task: `--list-tasks` writes the task list, `--task $SLURM_ARRAY_TASK_ID`
plans one unit and plays its engine battles, touching only that unit's
folder, and one final `--phase table` job builds the tables. Same results as
the one-machine loop; only the order differs.

Example (repository root):
    python -m team_composition.run_all_fights \
        --fights 1-27 --boxes 1-6 --output outputs/all-fights

options:
  -h, --help            show this help message and exit
  --fights FIGHTS       fight numbers, e.g. 1-27 or 3,19 (a gauntlet fight selects the gauntlet)
  --boxes BOXES         box (run) seeds, e.g. 1-6
  --phase {all,plan,engine,table}
  --workers WORKERS     executor processes (default: $SLURM_CPUS_PER_TASK, else 10)
  --list-tasks          write tasks.json and command.txt, print one line per array task (index, unit, box);
                        plan nothing
  --task TASK           run only this array task (e.g. $SLURM_ARRAY_TASK_ID): its unit's planning, then the
                        engine if the gate says so; no tables (a final --phase table builds them)
  --smoke               tiny budgets through every path (search, party restarts, engine)
  --held-out-battles HELD_OUT_BATTLES
  --max-turns MAX_TURNS
  --trivial-deathless TRIVIAL_DEATHLESS
                        no search when the screened party wins deathless in at least this share of held-out
                        battles
  --stop-deathless STOP_DEATHLESS
                        stop the move/plan search after a round once a check wins deathless this often
  --check-battles CHECK_BATTLES
  --hard-below HARD_BELOW
                        hard tier when the searched team wins deathless in fewer check battles than this
  --party-restarts PARTY_RESTARTS
                        hard tier: parties searched in all, the screened one and the screen's next best (1 =
                        off)
  --rank-battles RANK_BATTLES
                        common seeds ranking the screen's confirmed parties for the party restarts
  --restarts RESTARTS   hard tier: plan searches from scratch on the searched team, alternating the damage
                        and AI fallbacks as starts (0 = off, the default)
  --restart-rounds RESTART_ROUNDS
                        at most this many rounds per search from scratch
  --restart-battles RESTART_BATTLES
                        battles per search from scratch, fights with >= 5 opponents
  --restart-battles-small RESTART_BATTLES_SMALL
                        battles per search from scratch, fights with <= 4 opponents
  --validation-battles VALIDATION_BATTLES
  --engine-below ENGINE_BELOW
                        online engine on units whose final plan wins deathless in fewer held-out battles
                        than this
  --engine-seeds ENGINE_SEEDS
  --engine-max-rollouts ENGINE_MAX_ROLLOUTS
  --rounds ROUNDS       move/item pass + plan pass repetitions
  --plan-rounds PLAN_ROUNDS
  --seed SEED
  --ablation {none,reference,no-moves,no-items,no-plan,no-death-price,no-party-screen,budget-half,budget-double}
                        ablation arm: one part left out, one party, no engine (none = the frozen version;
                        reference = one party, no engine, nothing left out)
  --extras-of EXTRAS_OF
                        play the extra battles (baseline grid, first-party reference) for this finished run
                        instead of planning: a run folder, or a run name next to --output
  --no-redraw-hidden    the online engine's rollouts keep the drawn lengths of sleep, confusion, partial
                        trapping and locked moves, as in the production run final-v1 (default: redraw them)
  --output OUTPUT
```

### Tools for one fixed team

The next three tools plan, replay or choose moves for one given team against one opponent, outside the
pipeline. No result of the thesis needs them: `run_all_fights` builds every team itself and calls the
same planner and online engine directly. They read their team from a **teams file**, which no script in
this repository writes. A unit folder's `results.json` holds everything it needs in `final_setup`, for
example one of the 300 Brawly setups in `results/ai-certainty/plans/`:

```python
import json
setup = json.load(open("results/ai-certainty/plans/fight27/box1/results.json"))["final_setup"]
teams = {key: setup[key] for key in ("format_id", "trainer", "opponent_team")}
teams["teams"] = [{"index": 1, "showdown_team": setup["player_team"]}]
json.dump(teams, open("teams.json", "w"), indent=1)
```

`teams` may list several teams; `--team-index` picks one by its `index`. `run_moveset_planner` also reads a
**moveset-space file**, the move pools to choose from:

```json
{
  "single_use": {"rocktomb": 1},
  "items": {"Oran Berry": null, "Soft Sand": 1},
  "names": {"rocktomb": "Rock Tomb"},
  "teams": [{"index": 1, "members": [
    {"species": "Geodude", "level": 21, "item": "Soft Sand",
     "moves": ["tackle", "rocktomb", "defensecurl", "rockthrow"],
     "legal": ["tackle", "rocktomb", "defensecurl", "rockthrow", "magnitude"]}
  ]}]
}
```

Per member, `moves` are the moves it starts from and `legal` every move it may know by then (Showdown
ids). Optional: `relearn`, the part of `legal` that costs a Heart Scale per move, and `scales`, the Heart
Scales its evolution already spent. `single_use` gives how many copies of a TM the bag holds (shared by
the team), `items` the held items in the bag (`null` = unlimited, an empty `items` leaves items out of the
search), and `names` the moves' display names. `heart_scales` (optional) caps the Heart Scales the team
may spend.

### `python -m battle_solver.run_fight_planner`

The fight planner on one given team: plan search and evaluation.

```
usage: python.exe -m battle_solver.run_fight_planner [-h] --teams TEAMS [--team-index TEAM_INDEX]
                                                     [--workers WORKERS]
                                                     [--held-out-battles HELD_OUT_BATTLES]
                                                     [--max-turns MAX_TURNS] [--skip-baselines] [--search]
                                                     [--initial-plan INITIAL_PLAN]
                                                     [--initial-plans INITIAL_PLANS] [--restarts RESTARTS]
                                                     [--validation-battles VALIDATION_BATTLES]
                                                     [--rounds ROUNDS] [--screen-battles SCREEN_BATTLES]
                                                     [--confirm-battles CONFIRM_BATTLES]
                                                     [--finalists FINALISTS] [--top-pairs TOP_PAIRS]
                                                     [--death-pairs DEATH_PAIRS]
                                                     [--removed-weight REMOVED_WEIGHT]
                                                     [--objective {soft-win,nuzlocke,win-plus-removed}]
                                                     [--soft-base SOFT_BASE] [--death-factor DEATH_FACTOR]
                                                     [--accept-z ACCEPT_Z] [--replan-battles REPLAN_BATTLES]
                                                     [--replan-rollouts REPLAN_ROLLOUTS]
                                                     [--replan-margin REPLAN_MARGIN] [--seed SEED]
                                                     --output OUTPUT

Search a fight plan for one or more exact teams and evaluate it.

For every requested team: evaluate the baselines (the trainer AI playing our
side, and the empty plan = take sure KOs, otherwise the trainer AI's choice),
optionally search a plan (`fight_planner.PlanSearch`), and evaluate everything
on the same held-out seeds, which the search never sees.

With `--restarts R`, R independent searches run per team (the first starts
from `--initial-plan(s)` when given, the others from scratch with the next
search seeds); each result is scored on separate validation seeds and only the
best one is evaluated on the held-out seeds.

Example (repository root):
    python -m battle_solver.run_fight_planner \
        --teams outputs/fight27/teams.json --team-index 4 --search \
        --output outputs/fight27/team4

options:
  -h, --help            show this help message and exit
  --teams TEAMS         teams JSON written by an export script
  --team-index TEAM_INDEX
                        comma-separated team indices in run order, or 'all'
  --workers WORKERS
  --held-out-battles HELD_OUT_BATTLES
  --max-turns MAX_TURNS
  --skip-baselines      do not evaluate the trainer-AI and empty-plan baselines
  --search              search a plan (otherwise baselines only)
  --initial-plan INITIAL_PLAN
                        JSON plan to start the (first) search from
  --initial-plans INITIAL_PLANS
                        per-team starting plans as a path pattern with {index}, e.g. plans/team{index}.json;
                        overrides --initial-plan for teams whose file exists
  --restarts RESTARTS   independent searches per team; the best on the validation seeds is kept
  --validation-battles VALIDATION_BATTLES
                        battles per restart on the validation seeds (only used with --restarts > 1)
  --rounds ROUNDS
  --screen-battles SCREEN_BATTLES
  --confirm-battles CONFIRM_BATTLES
  --finalists FINALISTS
  --top-pairs TOP_PAIRS
  --death-pairs DEATH_PAIRS
                        nuzlocke: how many of the matchups our Pokemon die in are searched as well
  --removed-weight REMOVED_WEIGHT
                        weight of removed fraction under --objective win-plus-removed
  --objective {soft-win,nuzlocke,win-plus-removed}
  --soft-base SOFT_BASE
                        each knockout short of a win divides a battle's value by this
  --death-factor DEATH_FACTOR
                        nuzlocke: each of our deaths multiplies a battle's value by this
  --accept-z ACCEPT_Z   keep a change only if its paired gain exceeds this many standard errors
  --replan-battles REPLAN_BATTLES
                        also evaluate the plan with replanning rollouts on the first N held-out seeds
  --replan-rollouts REPLAN_ROLLOUTS
                        rollouts per option per decision
  --replan-margin REPLAN_MARGIN
                        replanning overrides the plan only if an option beats it by this much
  --seed SEED
  --output OUTPUT
```

### `python -m battle_solver.run_online_engine`

The online engine (the thesis's override search) on a planned team: re-decides every turn from the actual state and overrides the plan where rollouts confirm a gain.

```
usage: python.exe -m battle_solver.run_online_engine [-h] --teams TEAMS --case CASE [--battles BATTLES]
                                                     [--seed-base SEED_BASE] [--max-turns MAX_TURNS]
                                                     [--workers WORKERS] [--block BLOCK]
                                                     [--objective {nuzlocke,soft-win,win}]
                                                     [--death-factor DEATH_FACTOR] [--batches BATCHES]
                                                     [--z-drop Z_DROP] [--z-select Z_SELECT]
                                                     [--confirm CONFIRM] [--z-confirm Z_CONFIRM]
                                                     [--min-gain MIN_GAIN] [--max-rollouts MAX_ROLLOUTS]
                                                     [--horizon HORIZON] [--no-replacements]
                                                     [--no-redraw-hidden] [--reuse-plan-battles]
                                                     [--examples EXAMPLES] [--advice-demo SEED]
                                                     [--ai-samples AI_SAMPLES]
                                                     [--max-executions MAX_EXECUTIONS] --output OUTPUT

Evaluate the online turn engine against its plan on the same held-out seeds.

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
    python -m battle_solver.run_online_engine \
        --teams outputs/fight27/teams.json \
        --case team4=outputs/fight27/movesets/team4 --battles 200 \
        --output outputs/fight27/engine

options:
  -h, --help            show this help message and exit
  --teams TEAMS         teams JSON (opponent team, trainer, format), e.g. outputs/fight27/teams.json
  --case CASE           NAME=DIR with DIR/team.json and DIR/plan.json; repeat for several cases
  --battles BATTLES     held-out seeds per case
  --seed-base SEED_BASE
  --max-turns MAX_TURNS
  --workers WORKERS
  --block BLOCK         print a progress line every this many online battles (default: the worker count)
  --objective {nuzlocke,soft-win,win}
  --death-factor DEATH_FACTOR
  --batches BATCHES     rollouts per option added in each racing round
  --z-drop Z_DROP
  --z-select Z_SELECT
  --confirm CONFIRM     fresh paired rollouts confirming a candidate (0: none)
  --z-confirm Z_CONFIRM
  --min-gain MIN_GAIN
  --max-rollouts MAX_ROLLOUTS
  --horizon HORIZON     rollout turns (0 = to the end)
  --no-replacements     leave replacements after a faint to the plan
  --no-redraw-hidden    let rollouts keep the drawn lengths of sleep, confusion, partial trapping and locked
                        moves (as in the production run final-v1)
  --reuse-plan-battles  take the plan-alone battles from an earlier run's plan-battles.json when it has
                        every seed (e.g. to summarise a stopped run after the executor changed)
  --examples EXAMPLES   traced seeds with different outcomes per case
  --advice-demo SEED    also write per-decision advice cards with exact one-turn risk for this seed
  --ai-samples AI_SAMPLES
                        advice demo: trainer-AI draws per decision
  --max-executions MAX_EXECUTIONS
                        advice demo: simulator runs per joint action for the exact risk
  --output OUTPUT
```

### `python -m team_composition.run_moveset_planner`

The move and item search on given teams.

```
usage: python.exe -m team_composition.run_moveset_planner [-h] --teams TEAMS --moveset-space MOVESET_SPACE
                                                          [--team-index TEAM_INDEX]
                                                          [--initial-plans INITIAL_PLANS]
                                                          [--workers WORKERS]
                                                          [--held-out-battles HELD_OUT_BATTLES]
                                                          [--max-turns MAX_TURNS] [--rounds ROUNDS]
                                                          [--plan-rounds PLAN_ROUNDS]
                                                          [--moveset-screen-battles MOVESET_SCREEN_BATTLES]
                                                          [--moveset-confirm-battles MOVESET_CONFIRM_BATTLES]
                                                          [--no-items]
                                                          [--objective {soft-win,nuzlocke,win-plus-removed}]
                                                          [--death-factor DEATH_FACTOR]
                                                          [--top-pairs TOP_PAIRS]
                                                          [--death-pairs DEATH_PAIRS] [--seed SEED]
                                                          --output OUTPUT

Search movesets together with the fight plan, per team, and evaluate the result.

For every requested team: evaluate the starting plan with the team's original
movesets on the held-out seeds, run `MovesetSearch` (moveset passes alternating
with plan passes), and evaluate the final plan with the final movesets on the
same held-out seeds.

Example (repository root):
    python -m team_composition.run_moveset_planner \
        --teams outputs/fight27/teams.json \
        --moveset-space outputs/fight27/moveset-space.json --team-index 2 \
        --output outputs/fight27/movesets

options:
  -h, --help            show this help message and exit
  --teams TEAMS
  --moveset-space MOVESET_SPACE
                        legal move pools per member (export_moveset_space.py)
  --team-index TEAM_INDEX
                        comma-separated team indices in run order, or 'all'
  --initial-plans INITIAL_PLANS
                        per-team starting plans, a path pattern with {index}
  --workers WORKERS
  --held-out-battles HELD_OUT_BATTLES
  --max-turns MAX_TURNS
  --rounds ROUNDS       moveset pass + plan pass repetitions
  --plan-rounds PLAN_ROUNDS
                        plan search rounds inside each plan pass
  --moveset-screen-battles MOVESET_SCREEN_BATTLES
  --moveset-confirm-battles MOVESET_CONFIRM_BATTLES
  --no-items            keep held items fixed (moves and plan only)
  --objective {soft-win,nuzlocke,win-plus-removed}
  --death-factor DEATH_FACTOR
  --top-pairs TOP_PAIRS
  --death-pairs DEATH_PAIRS
  --seed SEED
  --output OUTPUT
```

## Reports

### `python -m team_composition.ablation_report`

The evaluation report: the baselines, the parts the production run measures itself, and the ablation arms.

```
usage: python.exe -m team_composition.ablation_report [-h] --run RUN [--extras EXTRAS] [--arm ARM]
                                                      --output OUTPUT

The evaluation report: the baselines, the parts the final run measures itself, and the ablation arms.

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

    python -m team_composition.ablation_report --run outputs/hpc/final-v1 --extras outputs/hpc/final-v1-extras \
        --arm no-moves=outputs/hpc/abl-no-moves ... --output outputs/hpc/ablation-report.md

options:
  -h, --help       show this help message and exit
  --run RUN
  --extras EXTRAS  its --extras-of run; repeatable (a rerun of failed units beside it)
  --arm ARM        NAME=FOLDER, once per ablation arm
  --output OUTPUT  markdown report; the numbers go next to it as .json
```

### `python -m team_composition.death_report`

Where the deaths of a finished run come from, by opponent.

```
usage: python.exe -m team_composition.death_report [-h] --run RUN --units UNITS [UNITS ...]
                                                   [--traces TRACES] [--workers WORKERS] [--victims VICTIMS]
                                                   --output OUTPUT

Where and why our Pokémon die in a finished run: who knocks them out, in which matchups, with what.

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

    python -m team_composition.death_report --run outputs/hpc/final-v1 --units fight27 fight18 fight19-20 \
        --traces 10 --workers 10 --output outputs/hpc/death-report.md

options:
  -h, --help            show this help message and exit
  --run RUN             finished run folder (e.g. outputs/hpc/final-v1)
  --units UNITS [UNITS ...]
                        unit folders, e.g. fight27 fight19-20
  --traces TRACES       replay this many final-plan held-out seeds per box to read the fatal hits (0 = off)
  --workers WORKERS     executor processes for --traces
  --victims VICTIMS     rows of the our-species table
  --output OUTPUT       markdown report; a .json beside it
```

## The real playthrough

### `python -m team_composition.real_run_app`

The fight app: a local web app that plans each fight from the real box and follows the battle in the simulator.

```
usage: python.exe -m team_composition.real_run_app [-h] (--run RUN | --fight-folder FIGHT_FOLDER)
                                                   [--engine {auto,on,off}] [--exact-risk]
                                                   [--ai-samples AI_SAMPLES] [--restart] [--record]
                                                   [--check] [--bars {auto,off}] [--port PORT]
                                                   [--no-browser]

The real playthrough's fight app: the battle mirror in the browser, an overlay for the recording,
and the run's resources kept current after each fight.

It plays the same session as `battle_solver/run_battle_mirror.py`, with buttons in place of
typing: each turn the page shows the trainer AI's predicted action and the action to play (the plan's,
or the override search's), you click what was played on both sides and what the game showed after
each random check, then confirm or correct the state. Every button sends the text the terminal would
take, and the text field takes everything the terminal does (`undo`, `note ...`, `hp 31`, ...).

Before turn 1 the page shows the planned team with its moves and items and `prepare.txt`, and checks
the team against the run's `box.txt`: after doing what `prepare.txt` says, export the box again and
paste it there. Each planned member must have the plan's species, level, ability, held item and moves,
since the mirror plays the planned team; every difference is listed (and kept in `team-check.json`).
"Check again" re-reads the file. `--check` prints the same without the page.

After the fight (for a folder of `run_real_fight.py`) it offers to write into the run's
`resources.txt`: the Pokemon that died go onto `Dead:` (by nickname, else the species they fought
as), and what the plan used up comes out of the bag. The earlier file is kept in the fight folder as
`resources-before-record.txt`; `mirror-log.jsonl` gets a `recorded` record, so it is offered once.

The whole run from one page: `--run <run folder>` opens an overview of the run instead of
one fight. It exports the box from the game (the mGBA script `battle-hp.lua` calls the Run & Bun
exporter's functions and writes `box.txt`, `encounters.txt` and `hidden_powers.txt`), plans a fight
in the background (`run_real_fight.py`, its log on the page; it keeps running if the app is
closed), and opens a fight's page, which exports the box again for its team check. Spending follows
the run's rule: "Plan" plans the fight without spending; if its bag holds something and that
plan wins without a death in fewer than `run.json`'s `spend_threshold` (95%) of its battles, the app
then plans the may-spend variant (`<fight>-spend`) by itself, also after a restart (the step waits in
`planning.json`), and recommends it only if it beats the plan without spending by more than two
standard errors. A fight can be
stopped and continued later; after it the overview is one click away. The server and the overlay
stay the same for the whole run.

The run's `run.json` (`battle_solver/run_settings.py`) holds what is specific to one game,
ROM and campaign: the campaign data, the battle format, level caps of the run's own, optional fights
put off, the port, and the emulator's memory layout and exporter for `battle-hp.lua`. The app writes
it with the defaults (Run & Bun in mGBA, through Brawly) when the run folder has none, and reads it
when it starts: restart the app after editing it.

Pages (local only, 127.0.0.1):
    /          with --run: the run overview; with --fight-folder: the fight
    /fight     with --run: the fight that is open
    /overlay   a transparent card for OBS (browser source, about 460 x 720)
    /overlay/egg-left.png, /overlay/egg-right.png
               the strip's easter egg: overlay_egg/left.png and right.png next to this file, if there

A fight with a saved state continues where it stopped; `--restart` starts it over (the earlier log is
kept under a dated name). `--record` writes a finished fight's outcome without the page (e.g. after
playing it in the terminal).

Examples (repository root):
    python -m team_composition.real_run_app \
        --run outputs/real-run
    python -m team_composition.real_run_app \
        --fight-folder outputs/real-run/fight27

options:
  -h, --help            show this help message and exit
  --run RUN             the run folder (box.txt, resources.txt, the fights): the run overview
  --fight-folder FIGHT_FOLDER
                        one planned fight: results.json, plan.json (and real.json)
  --engine {auto,on,off}
                        the online engine on top of the plan (auto: as the planner's gate decided for this
                        fight)
  --exact-risk          with the engine: also the exact chance that each of our Pokemon faints this turn
  --ai-samples AI_SAMPLES
                        draws of the trainer AI's choice per decision
  --restart             start the fight over; the earlier log is kept under a dated name
  --record              only write a finished fight's deaths and spending into resources.txt (no page)
  --check               only check the planned team against the run's box.txt (no page)
  --bars {auto,off}     read the opponent's HP bar with the mGBA script battle-hp.lua (written into the run
                        folder); off: you read the bar
  --port PORT           the local port (default: run.json's port, 8765 unless changed)
  --no-browser          do not open the page
```

### `python -m team_composition.run_real_fight`

Plans one fight of a real playthrough from its run folder.

```
usage: python.exe -m team_composition.run_real_fight [-h] --run RUN --fight FIGHT [--spend SPEND]
                                                     [--tag TAG] [--replan] [--no-engine]
                                                     [--workers WORKERS] [--smoke]

Plan one fight of a real playthrough from the real box.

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
    python -m team_composition.run_real_fight \
        --run outputs/real-run --fight 27 --spend all

options:
  -h, --help         show this help message and exit
  --run RUN          the run folder (box.txt, resources.txt)
  --fight FIGHT      fight number (a gauntlet fight selects the gauntlet)
  --spend SPEND      what the plan may use up: 'all' or a comma list of heart-scales, tms, rare-candy
                     (default: nothing)
  --tag TAG          suffix of the fight's folder (default: 'spend' with --spend, else none)
  --replan           plan again; the old folder is kept under a dated name
  --no-engine        skip the online engine's predicted outcome
  --workers WORKERS
  --smoke            tiny budgets (a test of the path, not a plan to play)
```

### `python -m battle_solver.run_battle_mirror`

The battle mirror on the command line: plays a planned fight in the game with the simulator following along.

```
usage: python.exe -m battle_solver.run_battle_mirror [-h] --fight-folder FIGHT_FOLDER
                                                     [--engine {auto,on,off}] [--exact-risk]
                                                     [--ai-samples AI_SAMPLES] [--resume] [--restart]
                                                     [--bars {auto,off}]

Play a planned fight in the ROM with the simulator following along.

The battle mirror keeps one simulated battle in step with the fight on the
emulator, so the fight plan and the online engine advise from the state the
game is really in, and every turn is logged for the sim-vs-reality chapter.

Each turn:

1. it shows the trainer AI's predicted action (its distribution over many
   draws) and the action to play: the plan's, or the online engine's when it
   overrides the plan;
2. you play the turn in the game, then type what you played (Enter = the
   advised action; anything else is an override and asks for the reason) and
   what the trainer played (always typed: predicted and actual are compared;
   `unseen` when its Pokemon fainted before moving, so its choice never
   showed: the turn is replayed with the AI's likeliest move and the record
   is marked, so the prediction is not scored on it).
   `undo` or `note <text>` work at these prompts too;
3. it replays the turn and asks about each random event it meets, in the
   order they happen: did the move hit, was it a critical hit, how much HP is
   left after the hit (ours exact, the opponent's as its HP bar in pixels,
   48 in Gen 3, or the run's `run.json`), did the secondary effect happen. Enter takes the bracketed
   default. Events that cannot have been seen (a sleep counter) are taken
   silently and listed in the log. In a real run's folder the opponent's bar
   can be read by an mGBA script (`bar_reader.py`): then only the
   pixels are used, as the player sees them, and the exact HP goes into the
   log only;
4. it shows the state it arrived at. Enter confirms; otherwise correct it
   (`hp 31`, `foe hp 31px`, `foe hp 45%`, `foe status par`, `sleep 1`, ...)
   or `undo` the turn.

Typing `note <text>` at the confirmation records a remark (e.g. something the
game did that the simulator does not model).

A front end other than the terminal (`team_composition/real_run_app.py`, a
local page with buttons and an OBS overlay) passes `offer`, which receives
each prompt's options before it is asked, and `on_live`, which receives the
fight as a page shows it after every step. Its answers are the same text the
terminal takes, so both play the same session.

Files, in the fight's folder (written by `team_composition/run_real_fight.py`,
or any unit folder of `run_all_fights.py`):

- reads `results.json` (teams), `plan.json`, and `real.json` when present;
- writes `mirror-log.jsonl` (one record per decision: state, AI prediction,
  plan and engine advice, what was played, every random event, corrections;
  a last record with the outcome), `mirror-log.txt` (the session as shown),
  and `mirror-state.json` (for `--resume`).

Example (repository root):
    python -m battle_solver.run_battle_mirror \
        --fight-folder outputs/real-run/fight27

options:
  -h, --help            show this help message and exit
  --fight-folder FIGHT_FOLDER
                        a planned fight: results.json, plan.json (and real.json)
  --engine {auto,on,off}
                        the online engine on top of the plan (auto: as the planner's gate decided for this
                        fight)
  --exact-risk          with the engine: also the exact chance that each of our Pokemon faints this turn
  --ai-samples AI_SAMPLES
                        draws of the trainer AI's choice per decision
  --resume              continue the fight from mirror-state.json
  --restart             start the fight over; the earlier log is kept under a dated name
  --bars {auto,off}     read the opponent's HP bar with the mGBA script (auto: in a real run's folder)
```

## Cluster

### `hpc/bundle.py`

Builds the runtime bundle for the cluster (`hpc/README.md`).

```
usage: bundle.py [-h] [--output OUTPUT] [--allow-dirty]

Build the runtime bundle a cluster job runs from.

HPC3 has no internet, so everything a planner job needs is copied over:
this repository's three packages and `hpc/`, and from the engine repository
the Python runtime (`rollout/` with its trainer database, `battle_runtime/`,
`rng_branching.py`), the parts of the TypeScript build (`dist/`, made here
with `node build`) that a battle loads, and the two npm packages they need.
No PyTorch, no venv, no `npm install`: the planner's Python side is standard
library only, so a Spack Python and a Node.js binary are
all the cluster needs.

Every cluster run should map to a commit of each repository, so the bundle
refuses uncommitted changes to anything it ships (or to the engine sources
`dist/` is built from) and a `dist/` older than its sources. `BUNDLE.json`
records both commits; `--allow-dirty` builds a test bundle anyway and lists
the uncommitted files there.

Usage (repository root, any Python >= 3.10):
    python hpc/bundle.py                 # -> hpc-bundle/
    python hpc/bundle.py --allow-dirty   # a test bundle of the working tree

options:
  -h, --help       show this help message and exit
  --output OUTPUT
  --allow-dirty    bundle uncommitted changes too (a test bundle; BUNDLE.json lists them)
```

### `hpc/scaling_report.py`

The report of the scaling measurement.

```
usage: scaling_report.py [-h] [--efficiency EFFICIENCY] runs [runs ...]

Report of the scaling measurement (hpc/scaling.sh).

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

positional arguments:
  runs                  run folders, one per core count

options:
  -h, --help            show this help message and exit
  --efficiency EFFICIENCY
```

### `hpc/real_fight_info.py`

A real playthrough's fight folders and the spending rule's verdict.

```
usage: real_fight_info.py [-h] {plan-info,verdict} ...

Inspect a real run's fight metadata and spending verdict. Standard-library only, so WSL `python3` and HPC3
Spack Python both run it with `PYTHONPATH=<repo>:<repo>/pokemon-showdown-runandbun`. Used by
`hpc/real_sync.sh` to automate planning both no-spend and `--spend all` and printing the spending gain.

positional arguments:
  {plan-info,verdict}

options:
  -h, --help           show this help message and exit
```

## The opponent AI's certainty

`battle_solver/measure_ai_certainty.js` measures how often the opponent AI's choice is certain in the
production run's battles (Section 4.3). Its options are in the comment at the top of the file, and
`REPRODUCE.md` gives the thesis's command. `battle_solver/ai_certainty_figures.py <decisions.jsonl>`
prints the section's figures from its output.
