# Running the planner on a SLURM cluster

The planner over all fights (`team_composition/run_all_fights.py`) runs as a SLURM job array: one array
task per (fight unit, box), then one job that builds the tables. The thesis's runs used the HPC3 cluster
of Osnabrück University with these scripts.

| file | runs on | what it does |
|---|---|---|
| `bundle.py` | your machine | builds `hpc-bundle/`: the runtime files of the planner and of the engine (Python runtime, the built `dist/` parts a battle loads, two npm packages), nothing else; refuses uncommitted changes and a stale `dist/`; `BUNDLE.json` records the commit |
| `sync_up.sh` | Linux or WSL | copies `hpc-bundle/` to `~/planner` on the cluster with rsync |
| `env.sh` | cluster | sourced by the scripts below: Spack's Python and Node.js (or `~/opt/node`), `PYTHONPATH`; fails loudly if either is missing or too old |
| `submit.sh` | cluster login node | writes the run's task list, submits the array(s) and the table job |
| `plan_array.sbatch` | compute node | one task: `run_all_fights --task $SLURM_ARRAY_TASK_ID` (its unit's planning, then its online-engine battles) |
| `table.sbatch` | compute node | `run_all_fights --phase table` once every task has ended |
| `scaling.sh` / `scaling_report.py` | cluster login node | the same units at 4, 8, 16 and 32 cores, then wall time per phase, speedup, efficiency, core-hours, memory, and whether the results are identical |
| `sync_down.sh` | Linux or WSL | copies a run folder back into `outputs/hpc/<run>/`; `--remove-remote` then deletes it on the cluster |
| `fake_array.sh` | your machine | a local dry run without SLURM: the same sbatch scripts, one task after another |
| `real_fight.sbatch`, `real_sync.sh`, `real_fight_info.py` | cluster / Linux or WSL | plan one fight of a real playthrough on the cluster (see below) |

## Steps

1. **Build the engine** (`npm ci` and `node build` in `pokemon-showdown-runandbun/`, then
   `python rollout/import_trainers.py`), **commit**, and build the bundle from the repository root:

   ```
   python hpc/bundle.py
   ```

   About 64 MB. `--allow-dirty` builds a test bundle of the working tree; `BUNDLE.json` then lists the
   uncommitted files.

2. **Copy the bundle** to the cluster:

   ```
   HPC_HOST=<user>@<cluster> hpc/sync_up.sh
   ```

3. **Python and Node.js on the cluster.** `env.sh` loads Python 3.10 or newer from Spack
   (`PLANNER_SPACK_PYTHON`, default `python@3.10:`) and uses `node` from `PATH`, else `~/opt/node/bin`. If
   the cluster has no Node.js, unpack the official Linux x64 build from nodejs.org into `~/opt/node`.
   Nothing else is installed: no venv, no pip, no npm.

4. **A smoke run** (26 tasks, minutes each):

   ```
   cd ~/planner && hpc/submit.sh smoke-1 --smoke --fights 1-27 --boxes 1
   ```

   Watch it with `squeue --me`. Logs go to `~/planner-runs/smoke-1/logs/`. Afterwards,
   `sacct -j <array id> --format=JobID,State,Elapsed,CPUTime,MaxRSS` shows the time and memory per task.

5. **The number of cores per task.** `hpc/scaling.sh` runs fight 26 (a heavy searched unit) and Brawly
   (a hard one) of box 2 at full budget, once per core count, all at once.
   `python3 hpc/scaling_report.py ~/planner-runs/scaling-c*` then prints the largest core count that keeps
   at least 75% efficiency on both units, and checks that every core count gave identical results. On
   HPC3 this was 16.

6. **One full box** checks the time limit and the memory, and gives the core-hours per box:

   ```
   CPUS=16 TIME=24:00:00 hpc/submit.sh box-1 --fights 1-27 --boxes 1
   ```

7. **The production run:**

   ```
   CPUS=16 TIME=24:00:00 hpc/submit.sh final-v1 --no-redraw-hidden --fights 1-27 --boxes 1-1000
   ```

   Without `MAX_PARALLEL`, a run holds at most a quarter of the default partition's cores at once
   (`CPU_SHARE=0.25`), and the rest of its tasks wait in the queue. Runs longer than `ARRAY_LIMIT` are
   split into several arrays, each starting after the one before.

8. **The ablation arms and the baseline grid**, once `final-v1` and its table job have ended (the grid
   reads `final-v1`). `MAX_PARALLEL` splits one quarter of the cluster in proportion to each run's work:

   ```
   export CPUS=16 TIME=24:00:00
   MAX_PARALLEL=4  hpc/submit.sh abl-reference --ablation reference --fights 1-27 --boxes 1-5
   MAX_PARALLEL=14 hpc/submit.sh final-v1-extras --extras-of final-v1 --fights 1-27 --boxes 1-1000
   for arm in no-moves no-items no-death-price no-party-screen; do
       MAX_PARALLEL=12 hpc/submit.sh abl-$arm --ablation $arm --fights 1-27 --boxes 1-100
   done
   MAX_PARALLEL=6  hpc/submit.sh abl-no-plan --ablation no-plan --fights 1-27 --boxes 1-100
   MAX_PARALLEL=6  hpc/submit.sh abl-budget-half --ablation budget-half --fights 1-27 --boxes 1-100
   MAX_PARALLEL=24 hpc/submit.sh abl-budget-double --ablation budget-double --fights 1-27 --boxes 1-100
   ```

   The extension of three arms on fights 18, 19-20 and 27:

   ```
   MAX_PARALLEL=18 hpc/submit.sh abl-no-plan-ext --ablation no-plan --fights 18,19,27 --boxes 101-300
   MAX_PARALLEL=43 hpc/submit.sh abl-no-death-price-ext --ablation no-death-price --fights 18,19,27 --boxes 101-300
   MAX_PARALLEL=41 hpc/submit.sh abl-no-party-screen-ext --ablation no-party-screen --fights 18,19,27 --boxes 101-300
   ```

9. **Fetch the results** (safe to repeat while a run is going):

   ```
   HPC_HOST=<user>@<cluster> hpc/sync_down.sh final-v1
   ```

   Once the table job has ended, `--remove-remote` deletes the run on the cluster, but only after a
   checksum comparison finds nothing left to copy. `REPRODUCE.md` shows how to build the reports from
   the fetched runs.

Settings for `submit.sh`: `CPUS` (cores per task, default 16; also the number of worker processes),
`TIME` (per task, default 12:00:00), `MAX_PARALLEL` (tasks at once; default `CPU_SHARE`, 0.25, of the
cores of `PARTITION`, or else of the default partition), `ARRAY_LIMIT` (default the cluster's
`MaxArraySize`, else 1,000), `PARTITION`. For `env.sh`: `PLANNER_SPACK_PYTHON`, `PLANNER_RUNS` (default
`~/planner-runs`), `PLANNER_PYTHON`, `SHOWDOWN_NODE`. `REMOTE_CODE` names the bundle's folder on the
cluster for `sync_up.sh` (default `planner`).

## Failures and resuming

- A task writes only its own unit folder (`<run>/fightNN/boxS/`). `results.json` and `engine.json` are
  written atomically, and they mark finished work.
- A unit that fails writes `error.txt` (or `engine-error.txt`), and its task exits 1, so `sacct` shows
  it as FAILED.
- A task killed by its time limit, by preemption or by a node failure (`--requeue`) leaves its unit
  unfinished. A JSONL line cut short is dropped on resume.
- **Resubmitting the same run name with the same arguments resumes it:** finished units are skipped, an
  unfinished unit starts over, and engine battles continue from their journal.
- `submit.sh` refuses to resubmit while an earlier submission of that run is still queued or running. It
  also refuses other `--fights` or `--boxes` for an existing run (`tasks.json`), and a run started from
  another bundle.
- Results do not depend on the task order or the number of workers.
  `test_run_all_fights.ArrayTaskTests` checks that one unit through `--task` on 2 workers and through the
  one-machine loop on 3 gives an identical `results.json`, timings aside.

## Local dry run

```
PLANNER_CODE=<bundle> PLANNER_PYTHON=<python> CPUS=4 hpc/fake_array.sh <run folder> --smoke --fights 2-3 --boxes 1
```

## Fights of a real playthrough

The heavy fights of a real playthrough can be planned on the cluster from a bundle of their own, so the
evaluation's bundle stays untouched:

1. Build the bundle and copy it once:

   ```
   python hpc/bundle.py
   HPC_HOST=<user>@<cluster> REMOTE_CODE=planner-real hpc/sync_up.sh
   ```

2. Before planning a fight (after exporting the latest box in the fight app), submit it. This copies the
   run's inputs, checks the bag, and submits the plan without spending and, where anything can be spent,
   the may-spend plan (`--spend all`) at the same time:

   ```
   HPC_HOST=<user>@<cluster> hpc/real_sync.sh plan 9
   ```

3. Check the jobs and fetch the finished plans into the run folder, which also prints the spending
   rule's verdict:

   ```
   HPC_HOST=<user>@<cluster> hpc/real_sync.sh status
   HPC_HOST=<user>@<cluster> hpc/real_sync.sh pull 9
   ```

The fight app (`team_composition/real_run_app.py`) picks up the fetched folders on its next poll.
