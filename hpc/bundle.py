"""Build the runtime bundle a cluster job runs from.

HPC3 has no internet, so everything a planner job needs is copied over:
this repository's three packages and `hpc/`, and from the engine repository
the Python runtime (`rollout/` with its trainer database, `battle_runtime/`,
`rng_branching.py`), the parts of the TypeScript build (`dist/`, made here
with `node build`) that a battle loads, and the two npm packages they need.
No PyTorch, no venv, no `npm install`: the planner's Python side is standard
library only, so a Spack Python and a Node.js binary are
all the cluster needs.

Every cluster run should map to a commit of each repository, so the bundle
refuses uncommitted changes to anything it ships (or to the engine sources
`dist/` is built from) and a `dist/` older than its sources. `BUNDLE.json`
records both commits; `--allow-dirty` builds a test bundle anyway and lists
the uncommitted files there.

Usage (repository root, any Python >= 3.10):
    python hpc/bundle.py                 # -> hpc-bundle/
    python hpc/bundle.py --allow-dirty   # a test bundle of the working tree
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "pokemon-showdown-runandbun"
DEFAULT_OUTPUT = ROOT / "hpc-bundle"

# This repository: every tracked (or new, not ignored) file of these folders.
OUTER_PATHS = ("battle_solver", "team_composition", "value_estimator", "hpc")
# And these files from outside them, read at runtime: the level-up learnsets that give trainer Pokémon
# listed without moves their moves (`rollout/campaign.py` LEARNSET_PATH; fight 1's rival).
OUTER_FILES = ("reference/Learnset, Evolution Methods and Abilities.txt",)
# The engine repository's Python runtime, the same way.
ENGINE_PATHS = ("rollout", "battle_runtime", "rng_branching.py")
# Generated and gitignored, so copied by name: the trainer database (rebuilt from
# `reference/Trainer Battles.txt` by `rollout/import_trainers.py`).
ENGINE_GENERATED = ("rollout/data/trainers.sqlite3",)
# What a battle loads of the TypeScript build: the simulator, its libraries and
# formats, the top-level data files, their text (`Dex.loadTextData`) and the
# mods. A battle reads only the mods the Run & Bun format inherits
# (runbun -> gen8 -> base), but loading the format list checks that every
# format's mod exists (`dex-formats.js`), so all of them go. Source maps are left
# out.
DIST_TREES = ("dist/sim", "dist/lib", "dist/config", "dist/data/mods", "dist/data/text")
DIST_FLAT = ("dist/data",)
NODE_PACKAGES = ("node_modules/ts-chacha20", "node_modules/sql-template-strings")
# The engine sources those dist folders are built from (checked for uncommitted changes and staleness).
ENGINE_SOURCES = ("sim", "lib", "config", "data")
# Sources of types only, which build to no JavaScript.
TYPE_ONLY = ("sim/global-types.ts",)
# Run on Linux: always written with LF, whatever the checkout has.
LF_SUFFIXES = (".sh", ".sbatch")


def git(repository: Path, *arguments: str) -> str:
    return subprocess.run(["git", *arguments], cwd=repository, check=True, capture_output=True, text=True,
                          encoding="utf-8").stdout


def listed_files(repository: Path, paths: tuple[str, ...]) -> list[str]:
    """Tracked files and new files git does not ignore, as they are in the working tree."""

    output = git(repository, "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", *paths)
    return sorted({name for name in output.split("\0") if name and (repository / name).is_file()})


def uncommitted(repository: Path, paths: tuple[str, ...]) -> list[str]:
    return [line for line in git(repository, "status", "--porcelain", "--", *paths).splitlines() if line]


def dist_source(source: str) -> str | None:
    """`sim/battle.ts` -> `dist/sim/battle.js`, for the sources of the dist folders the bundle ships."""

    if not source.endswith(".ts") or source.endswith(".d.ts") or source in TYPE_ONLY:
        return None
    folder = source.rsplit("/", 1)[0]
    shipped = folder == "data" or source.startswith(("sim/", "lib/", "config/", "data/mods/", "data/text/"))
    return "dist/" + source[: -len(".ts")] + ".js" if shipped else None


def stale_dist() -> tuple[int, list[str]]:
    """(sources checked, problems): a shipped dist file missing or older than its TypeScript source."""

    checked, problems = 0, []
    for source in listed_files(ENGINE, ENGINE_SOURCES):
        target = dist_source(source)
        if target is None:
            continue
        checked += 1
        built = ENGINE / target
        if not built.exists():
            problems.append(f"{target} missing (from {source})")
        elif built.stat().st_mtime < (ENGINE / source).stat().st_mtime:
            problems.append(f"{target} older than {source}")
    return checked, problems


def dist_files() -> list[str]:
    files = []
    for tree in DIST_TREES:
        files += [path.relative_to(ENGINE).as_posix() for path in (ENGINE / tree).rglob("*") if path.is_file()]
    for flat in DIST_FLAT:
        files += [path.relative_to(ENGINE).as_posix() for path in (ENGINE / flat).iterdir() if path.is_file()]
    return sorted(name for name in set(files) if not name.endswith(".map"))


def node_files() -> list[str]:
    files = []
    for package in NODE_PACKAGES:
        root = ENGINE / package
        if not (root / "package.json").exists():
            raise SystemExit(f"{root} missing: run npm install in the engine repository")
        files += [path.relative_to(ENGINE).as_posix() for path in root.rglob("*") if path.is_file()]
    return sorted(files)


def copy(source: Path, target: Path) -> int:
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.suffix in LF_SUFFIXES:
        data = source.read_bytes().replace(b"\r\n", b"\n")
        target.write_bytes(data)
        return len(data)
    shutil.copyfile(source, target)
    return source.stat().st_size


def sha1(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--allow-dirty", action="store_true",
                        help="bundle uncommitted changes too (a test bundle; BUNDLE.json lists them)")
    arguments = parser.parse_args()
    output = arguments.output.resolve()

    dirty = {
        "outer": uncommitted(ROOT, OUTER_PATHS + OUTER_FILES),
        "engine": uncommitted(ENGINE, ENGINE_PATHS + ENGINE_SOURCES),
    }
    if any(dirty.values()) and not arguments.allow_dirty:
        lines = [f"  {repository}: {line}" for repository, entries in dirty.items() for line in entries]
        raise SystemExit("uncommitted changes in what the bundle ships (commit them, or --allow-dirty for a test "
                         "bundle):\n" + "\n".join(lines))
    checked, stale = stale_dist()
    if stale:
        raise SystemExit("the engine's dist/ is not built from its current sources (run `node build` in "
                         "pokemon-showdown-runandbun):\n" + "\n".join(f"  {line}" for line in stale[:20])
                         + (f"\n  ... {len(stale) - 20} more" if len(stale) > 20 else ""))
    for name in ENGINE_GENERATED:
        if not (ENGINE / name).exists():
            raise SystemExit(f"{ENGINE / name} missing (rollout/import_trainers.py builds it)")

    if output.exists():
        # Only ever replace an earlier bundle, never some other folder.
        if any(output.iterdir()) and not (output / "BUNDLE.json").exists():
            raise SystemExit(f"{output} exists and is not a bundle (no BUNDLE.json); not replacing it")
        shutil.rmtree(output)
    output.mkdir(parents=True)

    outer_names = listed_files(ROOT, OUTER_PATHS + OUTER_FILES)
    for name in OUTER_FILES:
        if name not in outer_names:
            raise SystemExit(f"{ROOT / name} missing or not tracked")
    sources: list[tuple[Path, str]] = [(ROOT / name, name) for name in outer_names]
    engine_names = listed_files(ENGINE, ENGINE_PATHS) + list(ENGINE_GENERATED) + dist_files() + node_files()
    sources += [(ENGINE / name, f"{ENGINE.name}/{name}") for name in engine_names]
    total = sum(copy(source, output / name) for source, name in sources)

    manifest = {
        "built": time.strftime("%Y-%m-%d %H:%M:%S"),
        "outer": {"commit": git(ROOT, "rev-parse", "HEAD").strip(), "uncommitted": dirty["outer"]},
        "engine": {"commit": git(ENGINE, "rev-parse", "HEAD").strip(), "uncommitted": dirty["engine"]},
        "dist_sources_checked": checked,
        "trainer_database_sha1": sha1(ENGINE / ENGINE_GENERATED[0]),
        "files": len(sources),
        "bytes": total,
        "needs": {"python": ">= 3.10, standard library only", "node": ">= 18"},
    }
    (output / "BUNDLE.json").write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    print(f"{output}: {len(sources)} files, {total / 1e6:.1f} MB; outer {manifest['outer']['commit'][:7]}, "
          f"engine {manifest['engine']['commit'][:7]}; dist checked against {checked} sources", flush=True)
    if any(dirty.values()):
        print(f"TEST BUNDLE: {sum(map(len, dirty.values()))} uncommitted change(s), listed in BUNDLE.json",
              file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
