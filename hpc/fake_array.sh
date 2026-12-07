#!/bin/bash
# A local dry run of what submit.sh submits, without SLURM:
# the task list, every array task through plan_array.sbatch itself (run as a
# plain script with a fake SLURM_ARRAY_TASK_ID and SLURM_CPUS_PER_TASK), one
# after another, then table.sbatch. Logs go to <run folder>/logs/.
#
#   CPUS=4 hpc/fake_array.sh <run folder> <run_all_fights arguments>
#   e.g.  PLANNER_CODE=~/planner-dry CPUS=4 hpc/fake_array.sh ~/dry-run --smoke --fights 2-3 --boxes 1
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export PLANNER_CODE=${PLANNER_CODE:-$(dirname "$here")}
source "$here/env.sh"
run_dir=${1:?usage: fake_array.sh <run folder> <run_all_fights arguments>}
shift
mkdir -p "$run_dir/logs"
count=$(cd "$PLANNER_CODE" && "$PLANNER_PYTHON" -m team_composition.run_all_fights --list-tasks --output "$run_dir" "$@" | wc -l)
echo "$count tasks"
status=0
for (( task = 0; task < count; task++ )); do
    if SLURM_ARRAY_TASK_ID=$task SLURM_ARRAY_JOB_ID=fake SLURM_CPUS_PER_TASK=${CPUS:-4} TASK_OFFSET=0 \
            bash "$here/plan_array.sbatch" "$run_dir" "$@" > "$run_dir/logs/fake_$task.out" 2>&1; then
        echo "task $task: ok"
    else
        echo "task $task: FAILED (exit $?), see $run_dir/logs/fake_$task.out"
        status=1
    fi
done
bash "$here/table.sbatch" "$run_dir" "$@" > "$run_dir/logs/table_fake.out" 2>&1 \
    || { echo "table: FAILED, see $run_dir/logs/table_fake.out"; exit 1; }
echo "table: $run_dir/table.md"
exit $status
