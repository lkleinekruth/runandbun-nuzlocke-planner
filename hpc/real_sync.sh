#!/bin/bash
# Sync and automate real-playthrough planning on HPC3. Run from WSL:
#
#   HPC_HOST=<user>@hpc3.rz.uos.de hpc/real_sync.sh plan 9 [--replan]
#   HPC_HOST=<user>@hpc3.rz.uos.de hpc/real_sync.sh status
#   HPC_HOST=<user>@hpc3.rz.uos.de hpc/real_sync.sh pull 9
#
# `plan <N>` pushes the latest run inputs, checks the fight's bag with the run's
# rules, and submits no-spend + `--spend all` in parallel (32 cores each) when
# anything is spendable. `pull <N>` fetches the finished folder(s) into
# outputs/<run>/ (without touching local play/app logs) and prints the
# spend-gain recommendation (the local fight app shows the same automatically).
#
# Low-level forms still work: `push`, `pull fight09 fight09-spend`.
#
# Overrides:
#   RUN_NAME     local and remote run folder name (default: real-run)
#   REMOTE_CODE  bundle folder on HPC3 (default: planner-real)
#   REMOTE_RUNS  parent folder on HPC3 (default: planner-runs)
#   CPUS         cores per job (default: 32)
#   TIME         SLURM wall-time limit per job (default: 12:00:00)
set -euo pipefail
: "${HPC_HOST:?set HPC_HOST=<user>@hpc3.rz.uos.de}"
run_name=${RUN_NAME:-real-run}
remote_code=${REMOTE_CODE:-planner-real}
remote_runs=${REMOTE_RUNS:-planner-runs}
cpus=${CPUS:-32}
walltime=${TIME:-12:00:00}
case "$run_name" in
    ""|*/*|.*) echo "real_sync.sh: RUN_NAME must be a plain folder name" >&2; exit 2 ;;
esac
repo_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
local_dir="$repo_dir/outputs/$run_name"
remote_dir="$remote_runs/$run_name"

usage() {
    cat >&2 <<'EOF'
usage: HPC_HOST=<user>@hpc3.rz.uos.de hpc/real_sync.sh <command>
  plan <fight_number> [--replan ...]   push inputs + submit no-spend (and --spend all if spendable)
  status                               show squeue --me and remote fight folders
  pull <fight_number|folder>...        pull finished plan(s) and print the spend verdict
  push                                 push box.txt, resources.txt, run.json, and played logs only
EOF
    exit 2
}

py_cmd() {
    local py="${REAL_PYTHON:-$(command -v python3 || command -v python || true)}"
    if [ -z "$py" ]; then
        echo "real_sync.sh: python3 not found in WSL PATH (set REAL_PYTHON)" >&2
        exit 1
    fi
    PYTHONPATH="$repo_dir:$repo_dir/pokemon-showdown-runandbun${PYTHONPATH:+:$PYTHONPATH}" "$py" "$@"
}

do_push() {
    if [ ! -f "$local_dir/box.txt" ]; then
        echo "real_sync.sh: $local_dir/box.txt not found" >&2
        exit 1
    fi
    ssh "$HPC_HOST" "mkdir -p '$remote_dir'"
    # Only what run_real_fight.py reads: box.txt, resources.txt, run.json, and
    # each non-old fight folder's real.json and mirror-log.jsonl (for won fights
    # and spent resources). Never --delete, so cluster plans stay intact.
    rsync -am --info=stats1 \
        --exclude='*-old-*' \
        --include='/box.txt' \
        --include='/resources.txt' \
        --include='/run.json' \
        --include='/fight*/' \
        --include='/fight*/real.json' \
        --include='/fight*/mirror-log.jsonl' \
        --exclude='*' \
        "$local_dir/" "$HPC_HOST:$remote_dir/"
    echo "pushed $run_name inputs to $HPC_HOST:$remote_dir"
}

pull_folder() {
    local folder=$1
    case "$folder" in
        ""|*/*|.*|*-old-*)
            echo "real_sync.sh: '$folder' must be a plain fight folder name (e.g. fight09)" >&2
            exit 2
            ;;
    esac
    if ! ssh "$HPC_HOST" "test -f '$remote_dir/$folder/results.json'"; then
        return 1
    fi
    mkdir -p "$local_dir/$folder"
    # Never overwrite local play/app state if the fight was already touched locally.
    rsync -a --info=stats1 \
        --exclude='mirror-log.*' \
        --exclude='mirror-state.json' \
        --exclude='card-shown.json' \
        --exclude='notes.txt' \
        --exclude='team-check.json' \
        --exclude='resources-before-record.txt' \
        "$HPC_HOST:$remote_dir/$folder/" "$local_dir/$folder/"
    if [ -f "$local_dir/$folder/real.json" ] && grep -q '"engine":[[:space:]]*true' "$local_dir/$folder/real.json" \
       && [ ! -f "$local_dir/$folder/engine.json" ]; then
        echo "warning: $folder needs engine.json, which was not finished yet on the cluster" >&2
    else
        echo "pulled $folder into $local_dir/$folder"
    fi
    return 0
}

read_plan_info() {
    local fight=$1
    local out
    out=$(py_cmd "$repo_dir/hpc/real_fight_info.py" plan-info --run "$local_dir" --fight "$fight")
    KEY=$(printf '%s\n' "$out" | sed -n 's/^KEY=//p')
    SPENDABLE=$(printf '%s\n' "$out" | sed -n 's/^SPENDABLE=//p')
    THRESHOLD=$(printf '%s\n' "$out" | sed -n 's/^THRESHOLD=//p')
    CAP=$(printf '%s\n' "$out" | sed -n 's/^CAP=//p')
    BAG=$(printf '%s\n' "$out" | sed -n 's/^BAG=//p')
    LABEL=$(printf '%s\n' "$out" | sed -n 's/^LABEL=//p')
}

cmd=${1:-}
[ -n "$cmd" ] || usage
shift

case "$cmd" in
    push)
        do_push
        ;;
    plan)
        [ "$#" -ge 1 ] || usage
        fight=$1
        shift
        case "$fight" in
            *[!0-9]*|"") echo "real_sync.sh: fight must be a number (e.g. 9)" >&2; exit 2 ;;
        esac
        read_plan_info "$fight"
        echo "Planning $LABEL ($KEY, cap $CAP, bag: $BAG)"
        do_push
        if ! ssh "$HPC_HOST" "test -f '$remote_code/hpc/real_fight.sbatch'"; then
            echo "real_sync.sh: $HPC_HOST:~/$remote_code/hpc/real_fight.sbatch is missing." >&2
            echo "Sync the bundle first: HPC_HOST=$HPC_HOST REMOTE_CODE=$remote_code hpc/sync_up.sh" >&2
            exit 1
        fi
        extra_args=""
        for arg in "$@"; do
            extra_args="$extra_args $(printf '%q' "$arg")"
        done
        echo "Submitting no-spend job ($KEY, $cpus cores, time $walltime)..."
        ssh "$HPC_HOST" "PLANNER_CODE=\$HOME/$remote_code sbatch --job-name=f${fight}-plain --cpus-per-task=$cpus --time=$walltime \$HOME/$remote_code/hpc/real_fight.sbatch \$HOME/$remote_dir --fight $fight$extra_args"
        if [ "$SPENDABLE" = "1" ]; then
            echo "Submitting may-spend job (${KEY}-spend, $cpus cores, time $walltime) in parallel..."
            ssh "$HPC_HOST" "PLANNER_CODE=\$HOME/$remote_code sbatch --job-name=f${fight}-spend --cpus-per-task=$cpus --time=$walltime \$HOME/$remote_code/hpc/real_fight.sbatch \$HOME/$remote_dir --fight $fight --spend all$extra_args"
        else
            echo "Bag holds nothing spendable for $KEY; only the no-spend job was submitted."
        fi
        echo ""
        echo "Check progress:  HPC_HOST=$HPC_HOST hpc/real_sync.sh status"
        echo "Pull & compare:  HPC_HOST=$HPC_HOST hpc/real_sync.sh pull $fight"
        ;;
    status)
        ssh "$HPC_HOST" "
            echo '== Queue =='
            squeue --me
            echo '== Planned folders in ~/$remote_dir =='
            if [ -d '$remote_dir' ]; then
                for d in '$remote_dir'/fight*/; do
                    [ -d \"\$d\" ] || continue
                    name=\$(basename \"\$d\")
                    r=no; [ -f \"\$d/results.json\" ] && r=yes
                    e=no; [ -f \"\$d/engine.json\" ] && e=yes
                    m=; [ -f \"\$d/mirror-log.jsonl\" ] && m=played
                    printf '  %-24s results=%-3s engine=%-3s %s\n' \"\$name\" \"\$r\" \"\$e\" \"\$m\"
                done
            else
                echo '  (folder not created yet)'
            fi
        "
        ;;
    pull)
        [ "$#" -ge 1 ] || usage
        for target in "$@"; do
            if printf '%s' "$target" | grep -Eq '^[0-9]+$'; then
                read_plan_info "$target"
                pulled_any=0
                if pull_folder "$KEY"; then
                    pulled_any=1
                else
                    echo "real_sync.sh: $KEY/results.json is not ready on $HPC_HOST yet (still running)."
                fi
                if [ "$SPENDABLE" = "1" ]; then
                    if pull_folder "${KEY}-spend"; then
                        pulled_any=1
                    else
                        echo "real_sync.sh: ${KEY}-spend/results.json is not ready on $HPC_HOST yet."
                    fi
                fi
                if [ "$pulled_any" = "1" ]; then
                    echo ""
                    py_cmd "$repo_dir/hpc/real_fight_info.py" verdict --run "$local_dir" --fight "$target"
                else
                    ssh "$HPC_HOST" "squeue --me"
                    exit 1
                fi
            else
                if ! pull_folder "$target"; then
                    echo "real_sync.sh: $HPC_HOST:$remote_dir/$target/results.json is missing (still running, or wrong name?)" >&2
                    exit 1
                fi
            fi
        done
        ;;
    *)
        usage
        ;;
esac
