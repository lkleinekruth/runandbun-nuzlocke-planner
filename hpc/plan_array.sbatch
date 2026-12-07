#!/bin/bash -l
# One fight unit of one box per array task: its planning, then
# its online-engine battles if the gate says so. Submitted by submit.sh, which
# sets --array, --output, --cpus-per-task and --time and passes
# <run folder> <run_all_fights arguments>. A task that hits its time limit or
# is requeued starts its unit over (or resumes its engine journal): units with
# results.json are skipped.
#SBATCH --job-name=planner
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem-per-cpu=1G
#SBATCH --time=12:00:00
#SBATCH --requeue
set -euo pipefail
source "${PLANNER_CODE:-$HOME/planner}/hpc/env.sh"
run_dir=$1
shift
# submit.sh splits runs longer than one array may be into several (TASK_OFFSET).
task=$(( ${TASK_OFFSET:-0} + SLURM_ARRAY_TASK_ID ))
echo "task $task (array ${SLURM_ARRAY_JOB_ID:-?}_${SLURM_ARRAY_TASK_ID}) on $(hostname), ${SLURM_CPUS_PER_TASK:-?} cores, $(date '+%Y-%m-%d %H:%M:%S')"
cd "$PLANNER_CODE"
# --workers defaults to $SLURM_CPUS_PER_TASK.
exec "$PLANNER_PYTHON" -m team_composition.run_all_fights --task "$task" --output "$run_dir" "$@"
