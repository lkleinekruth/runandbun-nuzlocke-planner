# Sourced by submit.sh and the job scripts: Python, Node.js and PYTHONPATH for
# the fight planner. Fails loudly when either is
# missing or too old.
#
# Overrides (environment):
#   PLANNER_CODE          the bundle (default ~/planner)
#   PLANNER_RUNS          where run folders go (default ~/planner-runs; a scratch
#                         or work filesystem once the admins name one)
#   PLANNER_PYTHON        the Python (default python3)
#   PLANNER_SPACK_PYTHON  Spack spec to load for it (default python@3.10:, any 3.10 or newer;
#                         plain "python" fails where Spack has several, as on HPC3)
#   PLANNER_SPACK_NODE    Spack spec for Node.js (default node-js)
#   SHOWDOWN_NODE         a node binary (default: node on PATH, then ~/opt/node/bin/node,
#                         the official Linux x64 tarball unpacked there)

PLANNER_CODE=${PLANNER_CODE:-$HOME/planner}
PLANNER_RUNS=${PLANNER_RUNS:-$HOME/planner-runs}
PLANNER_PYTHON=${PLANNER_PYTHON:-python3}
export PLANNER_CODE PLANNER_RUNS PLANNER_PYTHON

if command -v spack >/dev/null 2>&1; then
    # Spack's shell functions are not written for `set -u`.
    case $- in *u*) planner_nounset=1; set +u ;; *) planner_nounset= ;; esac
    spack load "${PLANNER_SPACK_PYTHON:-python@3.10:}" >/dev/null 2>&1 \
        || echo "env.sh: spack load ${PLANNER_SPACK_PYTHON:-python@3.10:} failed; trying $PLANNER_PYTHON from PATH" >&2
    if [ -z "${SHOWDOWN_NODE:-}" ]; then
        spack load "${PLANNER_SPACK_NODE:-node-js}" >/dev/null 2>&1 || true
    fi
    [ -n "$planner_nounset" ] && set -u
    unset planner_nounset
fi

if [ -z "${SHOWDOWN_NODE:-}" ] && ! command -v node >/dev/null 2>&1 && [ -x "$HOME/opt/node/bin/node" ]; then
    export PATH="$HOME/opt/node/bin:$PATH"
fi

if ! "$PLANNER_PYTHON" -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null; then
    echo "env.sh: need Python >= 3.10 as $PLANNER_PYTHON (set PLANNER_PYTHON or PLANNER_SPACK_PYTHON)" >&2
    return 1 2>/dev/null || exit 1
fi
planner_node=${SHOWDOWN_NODE:-$(command -v node || true)}
if [ -z "$planner_node" ] || ! "$planner_node" -e 'process.exit(Number(process.versions.node.split(".")[0]) < 18 ? 1 : 0)'; then
    echo "env.sh: need Node.js >= 18 (Spack's ${PLANNER_SPACK_NODE:-node-js}, ~/opt/node, or SHOWDOWN_NODE)" >&2
    return 1 2>/dev/null || exit 1
fi
unset planner_node

# The bundle's two roots replace the Windows venv's thesis_repo_layout.pth.
export PYTHONPATH="$PLANNER_CODE:$PLANNER_CODE/pokemon-showdown-runandbun${PYTHONPATH:+:$PYTHONPATH}"
export PYTHONUNBUFFERED=1
