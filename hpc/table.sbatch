#!/bin/bash -l
# The run's tables (table.md, summary.json), once every array task has ended
# (submit.sh: --dependency=afterany). Reads results only; starts no battle.
# Arguments: <run folder> <run_all_fights arguments>.
#SBATCH --job-name=planner-table
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=00:30:00
set -euo pipefail
source "${PLANNER_CODE:-$HOME/planner}/hpc/env.sh"
run_dir=$1
shift
cd "$PLANNER_CODE"
exec "$PLANNER_PYTHON" -m team_composition.run_all_fights --phase table --output "$run_dir" "$@"
