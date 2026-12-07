#!/bin/bash
# Fetch a run folder from HPC3 into outputs/hpc/<run name>/.
# Run from WSL (rsync, ssh); safe to repeat while the run is going.
#
#   HPC_HOST=<user>@hpc3.rz.uos.de hpc/sync_down.sh <run name> [--remove-remote]
#
# --remove-remote then deletes the run on the cluster (the course's "remove
# your files from the HPC"), only once a checksum comparison finds nothing
# left to copy. Use it after the run's table job has ended.
set -euo pipefail
: "${HPC_HOST:?set HPC_HOST=<user>@hpc3.rz.uos.de}"
remote_runs=${REMOTE_RUNS:-planner-runs}
name=${1:?usage: sync_down.sh <run name> [--remove-remote]}
case "$name" in
    ""|*/*|.*) echo "sync_down.sh: the run name must be a plain folder name" >&2; exit 2 ;;
esac
local_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/outputs/hpc/$name"
mkdir -p "$local_dir"
rsync -a --info=stats1 "$HPC_HOST:$remote_runs/$name/" "$local_dir/"
if [ "${2:-}" = "--remove-remote" ]; then
    # Content only: a file still to copy (">") or a folder still to create ("c"). Permissions and times do
    # not count, since a Windows drive under WSL (/mnt/c) cannot hold the cluster's permissions, and every
    # file would differ by them. A failed dry run (no connection) stops here.
    listing=$(rsync -r --checksum --dry-run --itemize-changes "$HPC_HOST:$remote_runs/$name/" "$local_dir/")
    left=$(printf '%s\n' "$listing" | grep -c '^[>c]' || true)
    if [ "$left" -ne 0 ]; then
        echo "sync_down.sh: $left file(s) still differ; not removing $HPC_HOST:$remote_runs/$name" >&2
        exit 1
    fi
    ssh "$HPC_HOST" "rm -rf -- '$remote_runs/$name'"
    echo "removed $HPC_HOST:$remote_runs/$name"
fi
