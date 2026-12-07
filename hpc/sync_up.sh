#!/bin/bash
# Copy the runtime bundle to HPC3 (the cluster cannot reach
# GitHub). Run from WSL (rsync, ssh), after `python hpc/bundle.py` on Windows:
#
#   HPC_HOST=<user>@hpc3.rz.uos.de hpc/sync_up.sh
#
# REMOTE_CODE (default planner, relative to the remote home) is replaced by the
# bundle and nothing else lives there: runs go to PLANNER_RUNS (env.sh), so
# re-syncing a new bundle never touches results.
set -euo pipefail
: "${HPC_HOST:?set HPC_HOST=<user>@hpc3.rz.uos.de}"
remote=${REMOTE_CODE:-planner}
case "$remote" in
    ""|.|..|/|~|"~/") echo "sync_up.sh: REMOTE_CODE must name a folder of its own" >&2; exit 2 ;;
esac
bundle="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/hpc-bundle"
if [ ! -f "$bundle/BUNDLE.json" ]; then
    echo "sync_up.sh: no bundle at $bundle (run python hpc/bundle.py first)" >&2
    exit 1
fi
# --delete below: only into a folder that is missing or holds an earlier bundle.
ssh "$HPC_HOST" "test ! -e '$remote' || test -f '$remote/BUNDLE.json'" \
    || { echo "sync_up.sh: $HPC_HOST:$remote exists and is not a bundle; not replacing it" >&2; exit 1; }
rsync -a --delete --info=stats1 "$bundle/" "$HPC_HOST:$remote/"
ssh "$HPC_HOST" "cat '$remote/BUNDLE.json'" | head -12
