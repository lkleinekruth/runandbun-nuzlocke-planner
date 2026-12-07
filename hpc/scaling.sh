#!/bin/bash
# The scaling measurement, on the cluster rather than this
# PC, whose 6 hyperthreaded cores say little about a cluster core: the same
# fight units at full budget at several core counts, each core count its own
# run (scaling-c<cores>) through submit.sh. When they have ended,
# scaling_report.py gives wall time per phase, speedup, efficiency,
# core-hours and sacct's MaxRSS, and checks that every core count gave the
# same results. Run on the login node, from the bundle:
#
#   hpc/scaling.sh [cores ...]        default 4 8 16 32
#
# Units: SCALING_FIGHTS (default 26,27) of box SCALING_BOX (default 2): one
# heavy "searched" unit (fight 26, about 34 min on 10 workers) and
# one "hard" one (Brawly, 2-3.5 h with the frozen version's three parties).
# All core counts run at once: with the defaults 2 x (4 + 8 + 16 + 32) = 120
# cores for a few hours. TIME per task 24:00:00 (the 4-core Brawly run is the
# longest).
set -euo pipefail
here=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
fights=${SCALING_FIGHTS:-26,27}
box=${SCALING_BOX:-2}
cores=("$@")
if [ ${#cores[@]} -eq 0 ]; then
    cores=(4 8 16 32)
fi
for count in "${cores[@]}"; do
    CPUS=$count TIME=${TIME:-24:00:00} MAX_PARALLEL=${MAX_PARALLEL:-2} \
        "$here/submit.sh" "scaling-c$count" --fights "$fights" --boxes "$box"
done
echo "When they have ended: python3 hpc/scaling_report.py \$PLANNER_RUNS/scaling-c*"
