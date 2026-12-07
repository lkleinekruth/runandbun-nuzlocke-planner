#!/bin/bash
# Submit one planner run to SLURM: the task list, the array
# (one fight unit of one box per task), then the tables once every task has
# ended. Run on the HPC3 login node, from the bundle:
#
#   hpc/submit.sh <run name> <run_all_fights arguments>
#   e.g.  hpc/submit.sh smoke-1 --smoke --fights 1-27 --boxes 1
#         CPUS=16 hpc/submit.sh final-v1 --fights 1-27 --boxes 1-100
#
# Submitting the same run name with the same arguments again resumes the run:
# finished units are skipped. A different bundle or different arguments for an
# existing run are refused.
#
# Environment: CPUS (cores per task, 16), TIME (per task, 12:00:00),
# MAX_PARALLEL (tasks running at once; default: CPU_SHARE, 0.25, of the cores
# of PARTITION, or of the default partition, by sinfo), ARRAY_LIMIT (most tasks
# per array; default the cluster's MaxArraySize, else 1000; longer runs go in
# several arrays, each after the one before), PARTITION (optional; the jobs go
# to the default partition without it), and env.sh's PLANNER_CODE /
# PLANNER_RUNS / PLANNER_PYTHON / SHOWDOWN_NODE.
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export PLANNER_CODE=${PLANNER_CODE:-$(dirname "$here")}
source "$here/env.sh"

if [ $# -lt 1 ]; then
    sed -n '2,20p' "$0"
    exit 2
fi
name=$1
shift
case "$name" in
    ""|*/*|.*) echo "submit.sh: the run name must be a plain folder name" >&2; exit 2 ;;
esac
for argument in "$@"; do
    case "$argument" in
        --task|--task=*|--list-tasks|--phase|--phase=*|--output|--output=*|--workers|--workers=*)
            echo "submit.sh: $argument is set by the job scripts" >&2; exit 2 ;;
    esac
done
cpus=${CPUS:-16}
# Most tasks per array: the cluster's MaxArraySize (indices 0 to MaxArraySize - 1), so a run is one array
# where the cluster allows it; chained arrays would each wait for the slowest task of the one before.
limit=${ARRAY_LIMIT:-$( { scontrol show config 2>/dev/null || true; } | awk '$1 == "MaxArraySize" {print $3}')}
limit=${limit:-1000}
# Tasks at once: MAX_PARALLEL, or else CPU_SHARE (default a quarter) of the
# cores of the partition the jobs go to, so a run never holds the whole
# cluster: others use it too. Other partitions (GPU nodes, group nodes) do not
# count, since the jobs never run there.
if [ -n "${MAX_PARALLEL:-}" ]; then
    parallel=$MAX_PARALLEL
else
    # sinfo marks the default partition with a "*".
    target=${PARTITION:-$( { sinfo -h -o "%P" 2>/dev/null || true; } | sed -n 's/\*$//p' | head -n 1)}
    if [ -z "$target" ]; then
        echo "submit.sh: sinfo names no default partition; set PARTITION or MAX_PARALLEL" >&2
        exit 1
    fi
    total=$( { sinfo -h -N -p "$target" -o "%n %c" 2>/dev/null || true; } | sort -u \
        | awk '{s += $2} END {print s + 0}')
    if [ "${total:-0}" -lt 1 ]; then
        echo "submit.sh: sinfo reported no cores in partition $target; set MAX_PARALLEL" >&2
        exit 1
    fi
    parallel=$(awk -v t="$total" -v s="${CPU_SHARE:-0.25}" -v c="$cpus" 'BEGIN {p = int(t * s / c); print (p < 1 ? 1 : p)}')
    echo "submit.sh: $parallel tasks at once ($(( parallel * cpus )) of partition $target's $total cores," \
        "CPU_SHARE ${CPU_SHARE:-0.25})"
fi

run_dir="$PLANNER_RUNS/$name"
mkdir -p "$run_dir/logs"
# One run, one code version.
if [ -f "$run_dir/BUNDLE.json" ] && ! cmp -s "$PLANNER_CODE/BUNDLE.json" "$run_dir/BUNDLE.json"; then
    echo "submit.sh: $run_dir was started from another bundle (its BUNDLE.json); use a new run name" >&2
    exit 1
fi
cp "$PLANNER_CODE/BUNDLE.json" "$run_dir/BUNDLE.json"
# One submission at a time: a task still queued or running from an earlier one
# would plan the same unit, and the new one would wipe its half-done folder.
if [ -f "$run_dir/job_ids" ]; then
    active=$(squeue --me -h -o %F 2>/dev/null | sort -u | grep -Fxf "$run_dir/job_ids" || true)
    if [ -n "$active" ]; then
        echo "submit.sh: job(s) $(echo $active) of this run are still queued or running; resubmit once they" \
            "have ended (or scancel them)" >&2
        exit 1
    fi
fi

# The task list, written once before any task runs; a run resumed with other
# arguments stops here (its tasks.json differs). Seconds: it loads the
# sampler's data and plays no battle.
cd "$PLANNER_CODE"
count=$("$PLANNER_PYTHON" -m team_composition.run_all_fights --list-tasks --output "$run_dir" "$@" | wc -l)
if [ "$count" -lt 1 ]; then
    echo "submit.sh: these arguments give no tasks" >&2
    exit 1
fi

partition=()
if [ -n "${PARTITION:-}" ]; then
    partition=(--partition "$PARTITION")
fi
jobs=()
after=()
for (( offset = 0; offset < count; offset += limit )); do
    size=$(( count - offset < limit ? count - offset : limit ))
    job=$(sbatch --parsable ${partition[@]+"${partition[@]}"} ${after[@]+"${after[@]}"} \
        --cpus-per-task "$cpus" --time "${TIME:-12:00:00}" \
        --array "0-$(( size - 1 ))%$parallel" --export "ALL,TASK_OFFSET=$offset" \
        --output "$run_dir/logs/%A_%a.out" hpc/plan_array.sbatch "$run_dir" "$@")
    job=${job%%;*}
    jobs+=("$job")
    after=(--dependency "afterany:$job")
done
table=$(sbatch --parsable ${partition[@]+"${partition[@]}"} --dependency "afterany:$(IFS=:; echo "${jobs[*]}")" \
    --output "$run_dir/logs/table_%j.out" hpc/table.sbatch "$run_dir" "$@")
table=${table%%;*}
printf '%s\n' "${jobs[@]}" "$table" >> "$run_dir/job_ids"
echo "$(date '+%Y-%m-%d %H:%M:%S') arrays ${jobs[*]} ($count tasks, $cpus cores each, $parallel at once), table $table: $*" \
    | tee -a "$run_dir/jobs.txt"
