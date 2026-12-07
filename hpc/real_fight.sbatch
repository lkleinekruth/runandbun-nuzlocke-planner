#!/bin/bash -l
# Plan one fight of a real playthrough on HPC3.
# Wraps `python -m team_composition.run_real_fight` using a separate code bundle
# (default ~/planner-real) so ~/planner (ae29e4d) and ~/planner-ablation
# (e7b435f) stay untouched until hand-in.
#
# Usage on the HPC3 login node (after `hpc/real_sync.sh push` from WSL):
#   sbatch ~/planner-real/hpc/real_fight.sbatch <run_dir> --fight N [run_real_fight flags...]
#
# Examples (no-spend and --spend all in parallel, 32 cores each):
#   sbatch ~/planner-real/hpc/real_fight.sbatch ~/planner-runs/real-run --fight 19
#   sbatch ~/planner-real/hpc/real_fight.sbatch ~/planner-runs/real-run --fight 19 --spend all
#SBATCH --job-name=real-fight
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem-per-cpu=1G
#SBATCH --time=12:00:00
#SBATCH --requeue
set -euo pipefail
export PLANNER_CODE="${PLANNER_CODE:-$HOME/planner-real}"
source "$PLANNER_CODE/hpc/env.sh"
run_dir=${1:?usage: real_fight.sbatch <run_dir> --fight N [run_real_fight flags...]}
shift
mkdir -p "$run_dir"
echo "real_fight ($*) on $(hostname), ${SLURM_CPUS_PER_TASK:-?} cores, $(date '+%Y-%m-%d %H:%M:%S')"
cd "$PLANNER_CODE"
exec "$PLANNER_PYTHON" -m team_composition.run_real_fight --run "$run_dir" --workers "${SLURM_CPUS_PER_TASK:-32}" "$@"
