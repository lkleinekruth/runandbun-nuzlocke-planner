"""The real playthrough's fight app: the battle mirror in the browser, an overlay for the recording,
and the run's resources kept current after each fight.

It plays the same session as `battle_solver/run_battle_mirror.py`, with buttons in place of
typing: each turn the page shows the trainer AI's predicted action and the action to play (the plan's,
or the override search's), you click what was played on both sides and what the game showed after
each random check, then confirm or correct the state. Every button sends the text the terminal would
take, and the text field takes everything the terminal does (`undo`, `note ...`, `hp 31`, ...).

Before turn 1 the page shows the planned team with its moves and items and `prepare.txt`, and checks
the team against the run's `box.txt`: after doing what `prepare.txt` says, export the box again and
paste it there. Each planned member must have the plan's species, level, ability, held item and moves,
since the mirror plays the planned team; every difference is listed (and kept in `team-check.json`).
"Check again" re-reads the file. `--check` prints the same without the page.

After the fight (for a folder of `run_real_fight.py`) it offers to write into the run's
`resources.txt`: the Pokemon that died go onto `Dead:` (by nickname, else the species they fought
as), and what the plan used up comes out of the bag. The earlier file is kept in the fight folder as
`resources-before-record.txt`; `mirror-log.jsonl` gets a `recorded` record, so it is offered once.

The whole run from one page: `--run <run folder>` opens an overview of the run instead of
one fight. It exports the box from the game (the mGBA script `battle-hp.lua` calls the Run & Bun
exporter's functions and writes `box.txt`, `encounters.txt` and `hidden_powers.txt`), plans a fight
in the background (`run_real_fight.py`, its log on the page; it keeps running if the app is
closed), and opens a fight's page, which exports the box again for its team check. Spending follows
the run's rule: "Plan" plans the fight without spending; if its bag holds something and that
plan wins without a death in fewer than `run.json`'s `spend_threshold` (95%) of its battles, the app
then plans the may-spend variant (`<fight>-spend`) by itself, also after a restart (the step waits in
`planning.json`), and recommends it only if it beats the plan without spending by more than two
standard errors. A fight can be
stopped and continued later; after it the overview is one click away. The server and the overlay
stay the same for the whole run.

The run's `run.json` (`battle_solver/run_settings.py`) holds what is specific to one game,
ROM and campaign: the campaign data, the battle format, level caps of the run's own, optional fights
put off, the port, and the emulator's memory layout and exporter for `battle-hp.lua`. The app writes
it with the defaults (Run & Bun in mGBA, through Brawly) when the run folder has none, and reads it
when it starts: restart the app after editing it.

Pages (local only, 127.0.0.1):
    /          with --run: the run overview; with --fight-folder: the fight
    /fight     with --run: the fight that is open
    /overlay   a transparent card for OBS (browser source, about 460 x 720)
    /overlay/egg-left.png, /overlay/egg-right.png
               the strip's easter egg: overlay_egg/left.png and right.png next to this file, if there

A fight with a saved state continues where it stopped; `--restart` starts it over (the earlier log is
kept under a dated name). `--record` writes a finished fight's outcome without the page (e.g. after
playing it in the terminal).

Examples (repository root):
    python -m team_composition.real_run_app \\
        --run outputs/real-run
    python -m team_composition.real_run_app \\
        --fight-folder outputs/real-run/fight27
"""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time
import traceback
from types import SimpleNamespace
from typing import Any, Callable, Mapping, Sequence
from urllib.parse import parse_qs, urlparse
import webbrowser

from battle_solver.bar_reader import SCRIPT, request_export, script_alive, write_script
from battle_solver.fight_planner import to_id
from battle_solver.run_battle_mirror import MirrorSession, bar_reader_for, keep_old_logs
from battle_solver.run_settings import RunSettings, SettingsError, ensure_settings, run_folder_of
from team_composition.real_box import (
    TOKEN, BoxError, Resources, check_team, fight_checkpoint, locked_resources, optional_fights, parse_box,
    parse_resources, read_run, run_resources, update_resources,
)
from team_composition.run_all_fights import fight_units
from value_estimator.legal_team_sampler import LegalTeamSampler

PAGE = Path(__file__).with_name("real_run_page.html")
OVERLAY = Path(__file__).with_name("real_run_overlay.html")
HUB_PAGE = Path(__file__).with_name("real_run_hub.html")
# The between-fights card and the easter egg's drawing code it shares with the strip.
CARD_PAGE = Path(__file__).with_name("real_run_card.html")
EGG_SCRIPT = Path(__file__).with_name("real_run_egg.js")
NOTES = "notes.txt"
# The plan card on air: the card page in OBS says when it is in the program output; after this many
# seconds in a row the fight's plan counts as shown, recorded in the fight folder. Polls further apart than
# CARD_GAP start a new count.
CARD_SHOWN = "card-shown.json"
# The overview's reminders: where each resource is found (from the campaign's checkpoint audit, by
# build_resource_places.py) and what the player ticked off (in the run folder).
RESOURCE_PLACES = Path(__file__).with_name("resource_places.json")
CHECKLIST = "checklist.json"
CARD_SECONDS = 3.0
CARD_GAP = 5.0
# The overlay strip's easter egg: two sprites the player puts here, drawn as etched outlines next to the
# run progress (style from overlay_easter_egg_design.html). Not in the repository; without them the strip
# shows nothing extra.
EGG_FOLDER = Path(__file__).with_name("overlay_egg")
EGG_FILES = {"/overlay/egg-left.png": "left.png", "/overlay/egg-right.png": "right.png"}
REPOSITORY = Path(__file__).resolve().parents[1]
PLANNING = "planning.json"
# What `App.stop` puts in place of an answer: the fight stops at the open question.
STOP = "\x00stop"


class StopFight(Exception):
    """The player stopped the fight from the page; it continues from its last confirmed turn."""


# ---------------------------------------------------------------------------
# The fight folder


def log_records(folder: Path) -> list[dict[str, Any]]:
    log = folder / "mirror-log.jsonl"
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.strip()]


def fight_status(folder: Path) -> str:
    """"finished" (the log has a result), "resume" (a saved state), or "new"."""

    if any(record.get("type") == "result" for record in log_records(folder)):
        return "finished"
    return "resume" if (folder / "mirror-state.json").exists() else "new"


def box_members(folder: Path) -> dict[str, Any]:
    """The box the fight was planned from, by token ("real-3"); empty for a simulated fight's folder."""

    box_file = folder / "box.txt"
    if not box_file.exists():
        return {}
    try:
        return {member.token: member for member in parse_box(box_file.read_text(encoding="utf-8"))}
    except BoxError:
        return {}


def team_card(folder: Path) -> list[dict[str, Any]]:
    """The planned team, lead first, as the start screen lists it."""

    result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    lead = json.loads((folder / "plan.json").read_text(encoding="utf-8")).get("lead")
    members = box_members(folder)
    team = list(result["final_setup"]["player_team"])
    team.sort(key=lambda entry: 0 if lead and to_id(lead) in {to_id(entry["species"]), to_id(entry["name"])} else 1)
    card = []
    for entry in team:
        token = TOKEN.search(str(entry.get("name", "")))
        member = members.get(token.group(1)) if token else None
        card.append({
            "token": token.group(1) if token else None,
            "species": entry["species"], "nickname": member.nickname if member else None,
            "level": entry.get("level"), "ability": entry.get("ability"), "nature": entry.get("nature"),
            "item": entry.get("item"), "moves": list(entry.get("moves", ())),
        })
    return card


def team_check(folder: Path) -> dict[str, Any] | None:
    """The planned team against the run's `box.txt` as it is now (`real_box.check_team`), also written to
    the fight folder's `team-check.json`. None for a folder without the box it was planned from."""

    planned_file, run_file = folder / "box.txt", folder.parent / "box.txt"
    if not planned_file.exists():
        return None
    check: dict[str, Any] = {"file": str(run_file), "time": round(time.time(), 1), "rows": [], "notes": []}
    if not run_file.exists():
        check["notes"].append(f"There is no {run_file}: export the box after preparing and paste it there.")
    else:
        text = run_file.read_text(encoding="utf-8")
        check["exported"] = time.strftime("%d %b %H:%M", time.localtime(run_file.stat().st_mtime))
        try:
            planned_box = {member.token: member for member in parse_box(planned_file.read_text(encoding="utf-8"))}
            current = parse_box(text)
        except BoxError as error:
            check["notes"].append(f"{run_file} cannot be read: {error}")
        else:
            result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
            check["rows"] = check_team(result["final_setup"]["player_team"], planned_box, current)
            if text == planned_file.read_text(encoding="utf-8") and any(row["problems"] for row in check["rows"]):
                check["notes"].append(
                    "box.txt is still the box this fight was planned from: do the steps in prepare.txt, "
                    "export the box again into box.txt, then check again."
                )
    check["ok"] = bool(check["rows"]) and not check["notes"] and not any(row["problems"] for row in check["rows"])
    (folder / "team-check.json").write_text(json.dumps(check, indent=1) + "\n", encoding="utf-8")
    return check


def check_lines(check: Mapping[str, Any]) -> list[str]:
    """The check as text, for the transcript and `--check`."""

    if check["ok"]:
        return [f"Team check: every planned member matches {check['file']}."]
    lines = [f"Team check against {check['file']}:"]
    for row in check["rows"]:
        lines.append(f"  {row['member']}: " + ("; ".join(row["problems"]) if row["problems"] else "matches"))
    lines += [f"  {note}" for note in check["notes"]]
    return lines


def death_names(folder: Path, deaths: Sequence[str]) -> tuple[list[str], list[str]]:
    """The names for the run's `Dead:` line: the box nickname, else the species it fought as (what the
    next export shows, since it no longer evolves). Second: what to check by hand."""

    result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    members = box_members(folder)
    tokens: dict[str, list[str]] = {}
    for entry in result["final_setup"]["player_team"]:
        token = TOKEN.search(str(entry.get("name", "")))
        if token:
            tokens.setdefault(to_id(entry["species"]), []).append(token.group(1))
    names, checks = [], []
    for species in deaths:
        found = tokens.get(to_id(species), [])
        member = members.get(found[0]) if len(found) == 1 else None
        names.append(member.nickname if member and member.nickname else species)
        if len(found) > 1:
            checks.append(f"two {species} in the team: check which one died")
    return names, checks


def record_fight(
    folder: Path, outcome: Mapping[str, Any], ask: Callable[[str], str], out: Callable[[str], None],
    offer: Callable[[dict[str, Any]], None] | None = None,
) -> bool:
    """Offer to write the fight's deaths and what its plan used up into the run's `resources.txt`.
    True if it was written (or there was nothing to write)."""

    if not (folder / "real.json").exists():
        out("This folder is not a fight of the real run (no real.json): nothing to record.")
        return False
    if any(record.get("type") == "recorded" for record in log_records(folder)):
        out("This fight's outcome is already in resources.txt.")
        return True
    real = json.loads((folder / "real.json").read_text(encoding="utf-8"))
    run_file = folder.parent / "resources.txt"
    before = run_file.read_text(encoding="utf-8") if run_file.exists() else ""
    dead, checks = death_names(folder, outcome.get("deaths", ()))
    after, changes = update_resources(before, dead=dead, spent=real.get("spent"))
    changes += [f"check: {check}" for check in checks]
    if not changes:
        out("Nothing to write into resources.txt: nobody died and the plan used nothing up.")
    else:
        out("")
        out(f"For {run_file}:")
        for line in changes:
            out(f"  {line}")
    if after == before:
        written = True
    else:
        if offer is not None:
            offer({"kind": "yesno", "default": "yes", "changes": changes, "file": str(run_file), "options": [
                {"send": "y", "label": "Write it", "default": True}, {"send": "n", "label": "Not now"},
            ]})
        answer = ask(f"Write this into {run_file}? [Y/n]: ").strip().lower()
        written = answer in {"", "y", "yes"}
        if not written:
            out("Not written. `--record` writes it later.")
            return False
        if before:
            (folder / "resources-before-record.txt").write_text(before, encoding="utf-8")
        temporary = run_file.with_suffix(".txt.tmp")
        temporary.write_text(after, encoding="utf-8")
        temporary.replace(run_file)
        out(f"Written. The earlier file is kept as {folder / 'resources-before-record.txt'}." if before else "Written.")
    with (folder / "mirror-log.jsonl").open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"type": "recorded", "file": str(run_file), "dead": dead, "changes": changes,
                                 "time": round(time.time(), 1)}) + "\n")
    return written


# ---------------------------------------------------------------------------
# The session behind the page


class App:
    """Runs one fight in a worker thread; the page reads `snapshot` and answers the open prompt."""

    def __init__(self, folder: Path, engine: str = "auto", exact_risk: bool = False, ai_samples: int = 200,
                 bars: str = "auto", exporter: Callable[[], tuple[bool, str]] | None = None,
                 hub: bool = False, session: int = 0) -> None:
        self.folder = folder
        self.options = {"engine": engine, "exact_risk": exact_risk, "ai_samples": ai_samples, "bars": bars}
        # With the run overview: exports the box from the game before each team check.
        self.exporter = exporter
        self.hub = hub
        self.session_id = session
        self.lock = threading.Lock()
        self.lines: list[str] = []
        self.prompt: dict[str, Any] | None = None
        self.prompt_id = 0
        self.spec: dict[str, Any] | None = None
        self.answers: queue.Queue[str] = queue.Queue()
        self.live: dict[str, Any] = {}
        self.phase = "starting"
        self.error: str | None = None
        self.session: MirrorSession | None = None

    # -- the session's front end (called from the worker thread) ---------------

    def out(self, text: str = "") -> None:
        with self.lock:
            self.lines.append(text)

    def offer(self, spec: dict[str, Any]) -> None:
        self.spec = spec

    def ask(self, prompt: str) -> str:
        with self.lock:
            self.prompt_id += 1
            self.prompt = {"kind": "text", **(self.spec or {}), "prompt": prompt.strip(), "id": self.prompt_id}
            self.spec = None
            self.phase = "waiting"
        answer = self.answers.get()
        if answer == STOP:
            raise StopFight()
        with self.lock:
            self.phase = "thinking"
        return answer

    def stop(self) -> None:
        """Stop the fight at its open question (from the page); a fight between questions stops at
        the next one."""

        with self.lock:
            self.prompt = None
        self.answers.put(STOP)

    def set_live(self, live: dict[str, Any]) -> None:
        with self.lock:
            self.live = live

    # -- the page's side (called from the server's threads) ---------------------

    def answer(self, prompt_id: int, text: str) -> bool:
        """Answer the open prompt; refused if `prompt_id` is not the open one (a double click)."""

        with self.lock:
            if self.prompt is None or self.prompt["id"] != prompt_id:
                return False
            self.prompt = None
        self.answers.put(text)
        return True

    def snapshot(self, since: int = 0) -> dict[str, Any]:
        with self.lock:
            return {"lines": self.lines[since:], "next": len(self.lines), "prompt": self.prompt,
                    "live": self.live, "phase": self.phase, "error": self.error, "folder": str(self.folder),
                    "hub": self.hub, "session": self.session_id}

    def live_snapshot(self) -> dict[str, Any]:
        with self.lock:
            return {"live": self.live, "phase": self.phase}

    # -- the fight ----------------------------------------------------------------

    def start_card(self, resume: bool, check: Mapping[str, Any] | None = None) -> dict[str, Any]:
        result = json.loads((self.folder / "results.json").read_text(encoding="utf-8"))
        real_file = self.folder / "real.json"
        real = json.loads(real_file.read_text(encoding="utf-8")) if real_file.exists() else {}
        prepare = real.get("preparation")
        if prepare is None and (self.folder / "prepare.txt").exists():
            prepare = (self.folder / "prepare.txt").read_text(encoding="utf-8").splitlines()
        turn = None
        if resume:
            turn = json.loads((self.folder / "mirror-state.json").read_text(encoding="utf-8")).get("decisions")
        options = [{"send": "", "label": "Continue the fight" if resume else (
            "Start anyway" if check is not None and not check["ok"] else "Start the fight"), "default": True}]
        if check is not None:
            # With the overview the box is exported from the game first, then checked.
            options.append({"send": "check", "label": "Reload box" if self.exporter is not None else "Check box.txt again"})
        return {
            "kind": "start", "fight": result.get("label", self.folder.name), "team": team_card(self.folder),
            "preparation": prepare or [], "notes": real.get("notes", []), "resume": resume, "decisions": turn,
            "check": dict(check) if check is not None else None, "options": options,
        }

    def play(self) -> None:
        try:
            status = fight_status(self.folder)
            if status == "finished":
                outcome = next(r for r in reversed(log_records(self.folder)) if r.get("type") == "result")
                again = "Restart on the run overview" if self.hub else "--restart"
                self.out(f"This fight is over: {'won' if outcome['won'] else 'LOST'}, deaths: "
                         f"{', '.join(outcome['deaths']) or 'none'} ({again} plays it again).")
                # The picture of a finished fight, as the overlay shows it during one: who, and the plan's
                # prediction next to the result (not the folder's name).
                result = json.loads((self.folder / "results.json").read_text(encoding="utf-8"))
                score = result["reports"][1]["score"]
                with self.lock:
                    self.live = {
                        "fight": result.get("label", self.folder.name),
                        "opponent": result.get("final_setup", {}).get("trainer"),
                        "predicted": {"win": score["win_rate"], "deathless": result.get("final_deathless"),
                                      "mean_deaths": score["mean_player_fainted"]},
                        "planning": {"battles": score.get("battles"), "seconds": result.get("seconds"),
                                     "workers": result.get("workers")},
                        "result": {key: outcome.get(key) for key in ("won", "deaths", "turns", "decisions")},
                    }
            else:
                resume = status == "resume"
                # Written now, so the script can be loaded in mGBA before the battle starts.
                bars, message = bar_reader_for(self.folder, self.options["bars"])
                self.out(message)
                while True:
                    if not resume and self.exporter is not None:
                        exported, message = self.exporter()
                        self.out("Box exported from the game into box.txt." if exported
                                 else f"Box not exported ({message}); checking the last box.txt.")
                    # A fight in progress is not checked again: its team is the one it started with.
                    check = None if resume else team_check(self.folder)
                    if check is not None:
                        for line in check_lines(check):
                            self.out(line)
                    self.offer(self.start_card(resume=resume, check=check))
                    if self.ask("Check the team in the game against the plan, then start: ").strip().lower() != "check":
                        break
                with MirrorSession(
                    self.folder, ask=self.ask, out=self.out, offer=self.offer, on_live=self.set_live,
                    engine=self.options["engine"], exact_risk=self.options["exact_risk"],
                    ai_samples=self.options["ai_samples"], resume=resume, bars=bars,
                ) as session:
                    self.session = session
                    outcome = session.run()
                self.session = None
            record_fight(self.folder, outcome, ask=self.ask, out=self.out, offer=self.offer)
            self.out("")
            self.out("Done: back to the run overview." if self.hub else "Done. Close the app with Ctrl+C in its terminal.")
        except StopFight:
            self.out("")
            self.out("Stopped. The fight continues from its last confirmed turn when you play it again.")
        except Exception:  # noqa: BLE001 - shown on the page; the saved state allows a restart
            with self.lock:
                self.error = traceback.format_exc()
            self.out("ERROR: " + self.error.strip().splitlines()[-1])
            self.out("The fight is saved up to the last confirmed turn: start the app again to continue.")
        finally:
            with self.lock:
                self.phase = "ended"
                self.prompt = None

    def close(self) -> None:
        if self.session is not None:
            self.session.close()


# ---------------------------------------------------------------------------
# The run overview


def pid_alive(pid: int) -> bool:
    """Whether process `pid` still runs a Python (the planner); a reused number of another program is not."""

    if os.name != "nt":
        try:
            os.kill(pid, 0)
        except OSError:
            return False
        return True
    import ctypes
    from ctypes import wintypes

    kernel = ctypes.windll.kernel32
    handle = kernel.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        if not kernel.GetExitCodeProcess(handle, ctypes.byref(code)) or code.value != 259:  # STILL_ACTIVE
            return False
        size = wintypes.DWORD(1024)
        name = ctypes.create_unicode_buffer(1024)
        if kernel.QueryFullProcessImageNameW(handle, 0, name, ctypes.byref(size)):
            return "python" in Path(name.value).name.lower()
        return True
    finally:
        kernel.CloseHandle(handle)


def run_units(sampler: Any) -> list[dict[str, Any]]:
    """The campaign's fights in order (a gauntlet as one unit). Their level caps depend on the run (an
    optional fight put off, `run.json`'s caps): `RunHub.fights` adds them."""

    return [{"key": unit.key, "fights": list(unit.fights), "label": unit.label, "optional": unit.optional}
            for unit in fight_units(SimpleNamespace(progression=sampler.progression))]


def plan_score(folder: Path) -> tuple[float, int] | None:
    """A planned folder's share of held-out battles won without a death (`final_deathless`, the plan
    alone) and how many battles that share is of; None when the folder is not planned."""

    if not ((folder / "results.json").exists() and (folder / "real.json").exists()):
        return None
    result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    score = result["reports"][1]["score"]
    battles = int(score.get("battles") or sum(int(count) for count in (score.get("death_histogram") or {}).values()))
    return float(result["final_deathless"]), max(1, battles)


def spend_choice(run: Path, key: str, threshold: float, spendable: bool) -> dict[str, Any] | None:
    """The spending rule: spend only to fix a fight that is not safe without it.
    Of a fight's plan without spending (`<key>`) and its may-spend plan (`<key>-spend`), the may-spend one
    is recommended only if the plan without spending wins without a death in fewer than `threshold` of
    its battles and the may-spend plan's share beats it by more than two standard errors of the
    difference (unpaired: the two plans' held-out battles are counted apart). Returns the recommended
    folder with the reason, or None when neither is planned."""

    plain, spend = plan_score(run / key), plan_score(run / f"{key}-spend")
    if plain is None and spend is None:
        return None
    if plain is None:
        return {"folder": f"{key}-spend", "reason": "the only plan of this fight"}
    deathless, battles = plain
    if spend is None:
        if deathless >= threshold:
            reason = f"no death in {deathless:.1%} of battles without spending: nothing to fix"
        elif not spendable:
            reason = f"no death in {deathless:.1%} of battles; the bag holds nothing to spend"
        else:
            reason = f"no death in {deathless:.1%} of battles, below {threshold:.0%}: the may-spend plan is due"
        return {"folder": key, "reason": reason}
    other, other_battles = spend
    gain = other - deathless
    error = math.sqrt(deathless * (1 - deathless) / battles + other * (1 - other) / other_battles)
    numbers = {"deathless": deathless, "spend_deathless": other, "gain": gain, "se": error}
    if deathless >= threshold:
        return {"folder": key, **numbers,
                "reason": f"no death in {deathless:.1%} of battles without spending (at least {threshold:.0%}): "
                          "nothing to fix, the bag is kept"}
    if not spendable:
        return {"folder": key, **numbers, "reason": "the bag holds nothing to spend now"}
    if gain > 2 * error:
        return {"folder": f"{key}-spend", **numbers,
                "reason": f"spending lifts no death from {deathless:.1%} to {other:.1%} "
                          f"(+{100 * gain:.1f} points, more than 2 SE = {200 * error:.1f})"}
    return {"folder": key, **numbers,
            "reason": f"spending changes no death by {100 * gain:+.1f} points ({deathless:.1%} to {other:.1%}), "
                      f"not more than 2 SE = {200 * error:.1f}: the bag is kept"}


def tail(path: Path, lines: int = 30) -> list[str]:
    if not path.exists():
        return []
    text = path.read_text(encoding="utf-8", errors="replace").replace("\r", "\n")
    return [line for line in text.split("\n") if line.strip()][-lines:]


def encounter_places(path: Path) -> list[tuple[tuple[str, tuple[int, ...]], str, str]]:
    """The exporter's encounters.txt: ((nature, IVs), species, place) per Pokemon."""

    if not path.exists():
        return []
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines()[1:]:
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 10:
            continue
        try:
            ivs = tuple(int(value) for value in parts[4:10])
        except ValueError:
            continue
        rows.append(((to_id(parts[3]), ivs), parts[1], parts[0]))
    return rows


def place_of(places: Sequence[tuple[tuple[str, tuple[int, ...]], str, str]], identity: tuple, species: str) -> str | None:
    """Where a Pokemon was met, as the exporter names it ("ROUTE_103", "FATEFUL_ENCOUNTER")."""

    found = [(name, place) for key, name, place in places if key == identity]
    if len(found) > 1:
        found = [entry for entry in found if to_id(entry[0]) == to_id(species)] or found[:1]
    return found[0][1] if found else None


def shown_place(place: str | None) -> str | None:
    """The exporter's place as the card shows it: "Route 103"; the starter as "the starter"."""

    if not place:
        return None
    if place.upper() == "FATEFUL_ENCOUNTER":
        return "the starter"
    return " ".join(word.capitalize() if not word.isdigit() else word for word in place.replace("_", " ").split())


# How the game's methods read on the card. The Super Rod is Run & Bun's only rod before Brawly.
METHOD_NAMES = {"Land": "grass", "Fishing": "Super Rod", "Surf": "surfing", "Rock Smash": "Rock Smash"}
_METHODS: dict[str, Any] | None = None


def encounter_tables() -> dict[str, Any]:
    """`encounter_methods.json`'s places: id -> {name, methods: {method: [species]}}."""

    global _METHODS
    if _METHODS is None:
        file = Path(__file__).with_name("encounter_methods.json")
        _METHODS = json.loads(file.read_text(encoding="utf-8"))["places"] if file.exists() else {}
    return _METHODS


def same_place(one: str, other: str) -> bool:
    """Whether two names mean the same place: the exporter's "ROUTE_104" and the campaign's "Route 104
    (South)", "GRANITE_CAVE_1F" and "Granite Cave" (one name begins with the other)."""

    one, other = to_id(one), to_id(other)
    return bool(one and other) and (one.startswith(other) or other.startswith(one))


def place_methods(location: str, species: Sequence[str]) -> list[str]:
    """The ways these species are met at this place, as the card names them ("grass", "Super Rod"): the
    methods the campaign's audit counts there (`resource_places.json`), else the encounter tables'."""

    base = lambda name: to_id(str(name).split("-")[0])  # noqa: E731
    wanted = {base(name) for name in species}
    audited = [(row["location"], row["method"], row["species"]) for row in places_file().get("encounters", [])]
    rows = [row for row in audited if same_place(row[0], location)] or [
        (entry["name"], method, listed) for key, entry in encounter_tables().items() if same_place(key, location)
        for method, listed in entry["methods"].items()]
    found: list[str] = []
    for place, method, listed in rows:
        if method in METHOD_NAMES and any(base(name) in wanted for name in listed):
            name = "in the cave" if method == "Land" and "cave" in place.lower() else METHOD_NAMES[method]
            if name not in found:
                found.append(name)
    return found


def places_file() -> dict[str, Any]:
    return json.loads(RESOURCE_PLACES.read_text(encoding="utf-8")) if RESOURCE_PLACES.exists() else {}


def resource_places() -> dict[str, dict[str, str]]:
    return places_file().get("resources", {})


def resource_name(resource: Mapping[str, Any]) -> str:
    """A resource as the campaign data names it, when the audit has no name for it."""

    if resource.get("category") == "move_access":
        return f"{resource['identifier']} {resource['name']}" if resource.get("identifier") else f"{resource['name']} ({resource.get('method')})"
    return str(resource["name"])


def encounter_method(place: str | None, species: str) -> str | None:
    """How a Pokemon was met, when the encounter tables allow only one way at that place
    (`encounter_methods.json`, built by `build_encounter_methods.py`); else None (the player's notes
    say it). Forms match their species ("Zigzagoon-Galar" is the table's "Zigzagoon-G")."""

    global _METHODS
    if not place:
        return None
    entry = encounter_tables().get("".join(ch for ch in place.lower() if ch.isalnum()))
    if entry is None:
        return None
    base = lambda name: to_id(str(name).split("-")[0])
    found = [method for method, listed in entry["methods"].items()
             if any(to_id(name) == to_id(species) or base(name) == base(species) for name in listed)]
    if len(found) != 1 or found[0] not in METHOD_NAMES:
        return None
    if found[0] == "Land" and "cave" in entry["name"].lower():
        return "in the cave"
    return METHOD_NAMES[found[0]]


def plan_sections(text: str) -> dict[str, Any]:
    """The plan card (`plan.txt`, the planner's own `describe_plan`) in its parts, for the between-fights card
   : the lead, the answers with the line that says how they are used, the matchup orders and the line
    for everything else. A line it does not know is kept under "other", so nothing is dropped."""

    plan: dict[str, Any] = {"lead": None, "answers_note": "", "answers": [], "orders": [], "rest": "", "other": []}
    section = None
    for line in text.splitlines():
        if not line.strip():
            continue
        if line.startswith("Lead: "):
            plan["lead"], section = line[len("Lead: "):].strip(), None
        elif line.startswith("Answers"):
            plan["answers_note"] = line[line.find("(") + 1:line.rfind(")")] if "(" in line else ""
            section = "answers"
        elif line.startswith("Matchup orders:"):
            section = "orders"
        elif line.startswith("Everything else: "):
            plan["rest"], section = line[len("Everything else: "):].strip(), None
        elif line.startswith("  ") and section == "answers" and " -> " in line:
            plan["answers"].append(list(line.strip().partition(" -> ")[::2]))
        elif line.startswith("  ") and section == "orders" and ": " in line:
            plan["orders"].append(list(line.strip().partition(": ")[::2]))
        else:
            plan["other"].append(line.strip())
    return plan


def preparation_entry(line: str) -> dict[str, Any]:
    """One prepare.txt line, "Name: step; step.  [Move / Move]", as the card shows it."""

    name, _, rest = line.partition(": ")
    moves: list[str] = []
    if "  [" in rest and rest.endswith("]"):
        rest, _, listed = rest.rpartition("  [")
        moves = [move.strip() for move in listed[:-1].split(" / ") if move.strip()]
    rest = rest.strip().rstrip(".")
    steps = [] if rest == "nothing to change" else [step.strip() for step in rest.split("; ") if step.strip()]
    return {"name": name, "steps": steps, "moves": moves}


class RunHub:
    """The run overview: the box, the fights with their plans and outcomes, planning in the background,
    and the one fight that is open (an `App`)."""

    def __init__(self, run: Path, engine: str = "auto", exact_risk: bool = False, ai_samples: int = 200,
                 bars: str = "auto", python: str = sys.executable, settings: RunSettings | None = None) -> None:
        self.run = Path(run).absolute()
        self.options = {"engine": engine, "exact_risk": exact_risk, "ai_samples": ai_samples, "bars": bars}
        self.python = python
        self.lock = threading.Lock()
        # One planning decision at a time: a click and the spending rule's second step.
        self.chain_lock = threading.Lock()
        # The run's run.json, written with the defaults if the folder has none.
        self.settings = settings if settings is not None else ensure_settings(self.run)
        self.sampler = LegalTeamSampler(progression_path=self.settings.campaign_path)
        self.units = run_units(self.sampler)
        self.app: App | None = None
        # The page in front in the browser, the overview or the fight: the overlays show a fight only
        # while its page is in front, so going back to the overview is the cut to between fights.
        self.view = "overview"
        # The card page on air, per fight folder: when its count began and its last poll.
        self.card_air: dict[str, tuple[float, float]] = {}
        self.session = 0
        self.export_state: dict[str, Any] = {"state": "idle"}
        self.process: subprocess.Popen | None = None
        if bars != "off":
            write_script(self.run, self.settings)

    # -- what the page shows ----------------------------------------------------

    def box_state(self) -> dict[str, Any]:
        box_file = self.run / "box.txt"
        state: dict[str, Any] = {"exists": box_file.exists()}
        resources_file = self.run / "resources.txt"
        dead: set[str] = set()
        if resources_file.exists():
            text = resources_file.read_text(encoding="utf-8")
            state["resources"] = [line.split("#", 1)[0].strip() for line in text.splitlines()
                                  if line.split("#", 1)[0].strip()]
            try:
                dead = {to_id(name) for name in parse_resources(text).dead}
            except BoxError as error:
                state["resources_error"] = str(error)
        if not box_file.exists():
            return state
        state["exported"] = time.strftime("%d %b %H:%M:%S", time.localtime(box_file.stat().st_mtime))
        try:
            members = parse_box(box_file.read_text(encoding="utf-8"))
        except BoxError as error:
            state["error"] = str(error)
            return state
        state["members"] = [{
            "token": member.token, "species": member.species, "nickname": member.nickname, "level": member.level,
            "nature": member.nature, "ability": member.ability, "item": member.item, "moves": list(member.moves),
            "dead": bool(dead & {to_id(member.species), to_id(member.nickname or "")}),
        } for member in members]
        return state

    def variant(self, folder: Path) -> dict[str, Any]:
        notes = folder / NOTES
        card: dict[str, Any] = {"folder": folder.name, "planned": False,
                                "notes": notes.read_text(encoding="utf-8").strip() if notes.exists() else ""}
        if not ((folder / "results.json").exists() and (folder / "real.json").exists()):
            return card
        result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
        real = json.loads((folder / "real.json").read_text(encoding="utf-8"))
        score = result["reports"][1]["score"]
        card.update(planned=True, tier=result.get("tier"), spend=real.get("spend") or [], smoke=real.get("smoke"),
                    predicted={"win": score["win_rate"], "deathless": result.get("final_deathless")},
                    seconds=result.get("seconds"), battles=score.get("battles"),
                    preparation=real.get("preparation") or [], status=fight_status(folder),
                    # A folder may not record its cap.
                    cap=real.get("level_cap"), played_after=real.get("played_after"))
        engine_file = folder / "engine.json"
        if engine_file.exists():
            engine = json.loads(engine_file.read_text(encoding="utf-8"))["engine"]
            card["predicted_engine"] = {"win": engine["win_rate"], "deathless": engine["win_within_deaths"]["0"]}
        records = log_records(folder)
        outcome = next((r for r in reversed(records) if r.get("type") == "result"), None)
        if outcome is not None:
            card["result"] = {"won": outcome["won"], "deaths": outcome["deaths"]}
        card["recorded"] = any(r.get("type") == "recorded" for r in records)
        card["card_shown"] = self.card_shown(folder)
        return card

    @staticmethod
    def card_shown(folder: Path) -> float | None:
        """How many seconds the plan card of this fight folder was on air, if it showed the plan the
        folder has now (a new plan needs showing again); None if it was not."""

        record_file = folder / CARD_SHOWN
        if not record_file.exists():
            return None
        try:
            record = json.loads(record_file.read_text(encoding="utf-8"))
        except ValueError:
            return None
        plan_file = folder / "plan.txt"
        if record.get("plan_time") != (plan_file.stat().st_mtime if plan_file.exists() else None):
            return None
        return record.get("seconds")

    def card_on_air(self, card: Mapping[str, Any]) -> None:
        """The card page says it is on air in OBS. Once it has shown a planned fight for CARD_SECONDS in
        a row, the fight folder records it: when, for how long, and which plan (the plan file's time)."""

        fight = card.get("fight") or {}
        if not card.get("planned") or not fight.get("folder"):
            return
        folder = self.run / fight["folder"]
        now = time.time()
        with self.lock:
            first, last = self.card_air.get(folder.name, (now, now))
            if now - last > CARD_GAP:
                first = now
            self.card_air[folder.name] = (first, now)
        if now - first < CARD_SECONDS:
            return
        plan_file = folder / "plan.txt"
        record = {"shown": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(first)), "seconds": round(now - first, 1),
                  "plan_time": plan_file.stat().st_mtime if plan_file.exists() else None}
        (folder / CARD_SHOWN).write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")

    def bags(self) -> dict[str, dict[str, Any]]:
        """Each fight as the run meets it now: its level cap, the fight it is played after (an optional
        fight put off), and its bag: the campaign data less what the played fights used,
        `resources.txt` where it has a line; `spendable` when it holds anything a plan could use up."""

        resources_file = self.run / "resources.txt"
        try:
            resources = parse_resources(resources_file.read_text(encoding="utf-8")) if resources_file.exists() else Resources()
        except BoxError:
            resources = Resources()
        record = read_run(self.run)
        return {unit["key"]: self.unit_bag(unit, resources, record) for unit in self.units}

    def unit_bag(self, unit: Mapping[str, Any], resources: Resources, record: Any) -> dict[str, Any]:
        try:
            checkpoint, after = fight_checkpoint(self.sampler, unit["fights"][0], self.settings, record)
        except BoxError as error:  # a played_after entry in run.json that does not fit
            return {"cap": None, "after": None, "heart_scales": 0, "tms": [], "rare_candy": False,
                    "spendable": False, "note": str(error), "error": str(error)}
        bag, notes = run_resources(self.sampler, checkpoint, resources, self.run, after=after, record=record)
        return {
            "cap": checkpoint.level_cap, "after": after,
            "heart_scales": bag.heart_scales, "tms": list(bag.tms or ()), "rare_candy": bool(bag.rare_candy),
            "spendable": bool(bag.heart_scales or bag.tms or bag.rare_candy), "note": notes[0],
        }

    def fights(self) -> list[dict[str, Any]]:
        cards = []
        bags = self.bags()
        for unit in self.units:
            folders = [self.run / unit["key"]] + sorted(
                path for path in self.run.glob(unit["key"] + "-*") if path.is_dir() and "-old-" not in path.name
            )
            variants = [self.variant(folder) for folder in folders if folder.exists()]
            bag = bags[unit["key"]]
            choice = spend_choice(self.run, unit["key"], self.settings.spend_threshold, bag["spendable"])
            cards.append({**unit, "cap": bag.pop("cap"), "after": bag.pop("after"), "error": bag.pop("error", None),
                          "variants": variants, "bag": bag, "recommendation": choice})
        return cards

    def planning_state(self) -> dict[str, Any]:
        info_file = self.run / PLANNING
        if not info_file.exists():
            return {"running": False}
        info = json.loads(info_file.read_text(encoding="utf-8"))
        if self.process is not None and self.process.pid == info["pid"]:
            code = self.process.poll()
            running = code is None
        else:
            code, running = None, pid_alive(int(info["pid"]))
        return {"running": running, "key": info["key"], "fight": info["fight"], "spend": info.get("spend"),
                "started": time.strftime("%H:%M:%S", time.localtime(info["started"])), "exit": code,
                "log": tail(self.run / info["log"]), "chain": info.get("chain")}

    def advance_chain(self) -> str | None:
        """The spending rule's second step: once the plan without spending has finished, plan the
        may-spend variant if the fight's bag holds something and that plan wins without a death in fewer
        than `spend_threshold` of its battles. The step waits in `planning.json` (`chain`), so it also
        happens when the app was closed meanwhile: on the next start's first look at the run. Returns what
        it did, or None when nothing was due."""

        with self.chain_lock:
            info_file = self.run / PLANNING
            if not info_file.exists():
                return None
            info = json.loads(info_file.read_text(encoding="utf-8"))
            chain = info.get("chain")
            if not chain or chain.get("state") != "waiting" or self.planning_state()["running"]:
                return None
            folder = self.run / info["key"]
            unit = next(u for u in self.units if u["key"] == info["key"])
            threshold = float(chain.get("threshold", self.settings.spend_threshold))
            if not ((folder / "results.json").exists() and (folder / "real.json").exists()):
                chain.update(state="stopped", reason="the plan without spending did not finish (see its log)")
            else:
                deathless = float(json.loads((folder / "results.json").read_text(encoding="utf-8"))["final_deathless"])
                resources_file = self.run / "resources.txt"
                try:
                    resources = (parse_resources(resources_file.read_text(encoding="utf-8"))
                                 if resources_file.exists() else Resources())
                except BoxError:
                    resources = Resources()
                spendable = self.unit_bag(unit, resources, read_run(self.run))["spendable"]
                if deathless >= threshold:
                    chain.update(state="done", reason=f"no death in {deathless:.1%} of battles without spending "
                                                      f"(at least {threshold:.0%}): no spending needed")
                elif not spendable:
                    chain.update(state="done", reason=f"no death in {deathless:.1%} of battles, but the bag holds "
                                                      "nothing to spend")
                else:
                    reason = (f"no death in {deathless:.1%} of battles without spending (below {threshold:.0%}) "
                              "and the bag holds something: planning the may-spend variant")
                    spend_folder = self.run / f"{info['key']}-spend"
                    started, message = self.plan(info["fight"], spend="all", replan=spend_folder.exists(),
                                                 chain={"state": "second", "reason": reason}, locked=True)
                    if started:
                        return message
                    chain.update(state="stopped", reason=f"the may-spend plan did not start: {message}")
            info["chain"] = chain
            info_file.write_text(json.dumps(info, indent=1) + "\n", encoding="utf-8")
            return chain["reason"]

    def state(self) -> dict[str, Any]:
        self.advance_chain()
        with self.lock:
            app, export = self.app, dict(self.export_state)
        active = None
        if app is not None:
            active = {"folder": app.folder.name, "phase": app.phase}
        emulator = self.settings.emulator
        cards = self.fights()
        return {
            "run": str(self.run), "script": script_alive(self.run), "script_file": str(self.run / SCRIPT),
            "box": self.box_state(), "export": export, "planning": self.planning_state(),
            "fights": cards, "active": active, "collect": self.collect(cards),
            "settings": {
                "file": str(self.run / "run.json"), "campaign": self.settings.campaign, "format": self.settings.format,
                "level_caps": {str(k): v for k, v in sorted(self.settings.level_caps.items())},
                "played_after": {str(k): v for k, v in sorted(self.settings.played_after.items())},
                # the opponents whose IVs differ from the simulator's 31, by fight.
                "opponent_ivs": {str(k): sorted(v) for k, v in sorted(self.settings.opponent_ivs.items())},
                # campaign resource unlock overrides (resource id -> available_after_fight).
                "resource_after": {str(k): int(v) for k, v in sorted(self.settings.resource_after.items())},
                "spend_threshold": self.settings.spend_threshold,
                "exporter": [emulator.exporter(key) for key in ("box", "encounters", "hidden_powers")],
                "default_emulator": emulator == RunSettings().emulator,
            },
        }

    # -- what the page does ---------------------------------------------------------

    def export(self) -> tuple[bool, str]:
        with self.lock:
            if self.export_state.get("state") == "working":
                return False, "an export is under way"
            self.export_state = {"state": "working", "time": time.strftime("%H:%M:%S")}

        def work() -> None:
            exported, message = request_export(self.run)
            with self.lock:
                self.export_state = {"state": "ok" if exported else "error", "message": message,
                                     "time": time.strftime("%H:%M:%S")}

        threading.Thread(target=work, name="export", daemon=True).start()
        return True, "export requested"

    def plan(self, fight: int, spend: str = "", replan: bool = False, chain: Mapping[str, Any] | None = None,
             locked: bool = False) -> tuple[bool, str]:
        """Plan a fight with `run_real_fight.py` in its own process (it keeps running if the app is closed);
        its output goes to `<run>/plan-<fight>.log`. A plan without spending waits in `planning.json` for
        the spending rule's second step (`advance_chain`); `chain` replaces that record."""

        if not locked:
            with self.chain_lock:
                return self.plan(fight, spend, replan, chain, locked=True)
        if self.planning_state()["running"]:
            return False, "another fight is being planned"
        unit = next((u for u in self.units if fight in u["fights"]), None)
        if unit is None:
            return False, f"fight {fight} is not in the progression"
        spend = spend.strip()
        log = self.run / f"plan-{unit['key']}{'-spend' if spend else ''}.log"
        command = [self.python, "-u", "-m", "team_composition.run_real_fight", "--run", str(self.run),
                   "--fight", str(fight)]
        if spend:
            command += ["--spend", spend]
        if replan:
            command.append("--replan")
        if chain is None and not spend:
            chain = {"state": "waiting", "threshold": self.settings.spend_threshold}
        pid = self.launch(command, log)
        (self.run / PLANNING).write_text(json.dumps({
            "pid": pid, "key": unit["key"], "fight": fight, "spend": spend, "log": log.name,
            "started": time.time(), "command": command, "chain": chain,
        }, indent=1) + "\n", encoding="utf-8")
        return True, f"planning {unit['key']}" + (" (may spend)" if spend else "")

    def launch(self, command: Sequence[str], log: Path) -> int:
        """Start a planning process, detached, its output into `log`; its process id."""

        flags = 0
        if os.name == "nt":
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        with log.open("w", encoding="utf-8") as handle:
            self.process = subprocess.Popen(list(command), cwd=REPOSITORY, stdout=handle, stderr=subprocess.STDOUT,
                                            stdin=subprocess.DEVNULL, creationflags=flags)
        return self.process.pid

    def play(self, folder_name: str, restart: bool = False) -> tuple[bool, str]:
        folder = self.run / folder_name
        if folder.parent != self.run or not (folder / "results.json").exists() or not (folder / "real.json").exists():
            return False, f"{folder_name} is not a planned fight of this run"
        with self.lock:
            if self.app is not None and self.app.phase != "ended":
                return False, "a fight is open: finish or stop it first"
            if restart and fight_status(folder) != "new":
                keep_old_logs(folder)
            self.session += 1
            app = App(folder, **self.options, exporter=lambda: request_export(self.run), hub=True,
                      session=self.session)
            self.app = app
        threading.Thread(target=app.play, name="fight", daemon=True).start()
        return True, f"playing {folder_name}"

    def stop(self) -> tuple[bool, str]:
        with self.lock:
            app = self.app
        if app is None or app.phase == "ended":
            return False, "no fight is open"
        app.stop()
        return True, "stopping"

    def act(self, body: Mapping[str, Any]) -> tuple[bool, str]:
        action = str(body.get("action", ""))
        if action == "export":
            return self.export()
        if action == "plan":
            return self.plan(int(body["fight"]), str(body.get("spend", "")), bool(body.get("replan")))
        if action == "play":
            return self.play(str(body["folder"]), bool(body.get("restart")))
        if action == "stop":
            return self.stop()
        if action == "notes":
            return self.save_notes(str(body["folder"]), str(body.get("text", "")))
        if action == "collect":
            return self.tick(str(body["id"]), bool(body.get("done", True)))
        return False, f"unknown action {action!r}"

    # -- the reminders: what the game has made available ---------------------------

    def checklist(self) -> dict[str, str]:
        """What the player ticked off on the overview: id -> when."""

        file = self.run / CHECKLIST
        try:
            return dict(json.loads(file.read_text(encoding="utf-8")).get("done", {})) if file.exists() else {}
        except ValueError:
            return {}

    def tick(self, key: str, done: bool) -> tuple[bool, str]:
        progression = self.sampler.progression
        known = {str(r["id"]) for r in progression["resources"]} | {str(s["id"]) for s in progression["acquisition_sources"]}
        if key not in known:
            return False, f"{key} is not in the campaign data"
        with self.lock:
            checklist = self.checklist()
            if done:
                checklist[key] = time.strftime("%Y-%m-%d %H:%M")
            else:
                checklist.pop(key, None)
            (self.run / CHECKLIST).write_text(json.dumps({"done": checklist}, indent=1) + "\n", encoding="utf-8")
        return True, "ticked" if done else "unticked"

    def collect(self, cards: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
        """The reminders before the fight the run is heading for: every wild-encounter place and
        every resource (item, TM, HM, tutor, berry tree) the campaign data makes obtainable for it, as the
        planner counts them for that fight (`fight_checkpoint`, so an optional fight put off counts too),
        each with where to find it (`resource_places.json`). New: obtainable since the last fight played.
        Done: a place with a catch in the exporter's encounters.txt, or anything the player ticked off. A
        resource behind an optional fight not yet won is listed as locked."""

        heading = self.next_fight(cards)
        if heading is None:
            return {"fight": None}
        index, card, _ = heading
        fight = int(card["fights"][0])
        record = read_run(self.run)
        result: dict[str, Any] = {"fight": {"index": index, "key": card["key"], "label": card["label"]},
                                  "encounters": [], "items": []}
        try:
            checkpoint, after = fight_checkpoint(self.sampler, fight, self.settings, record)
        except BoxError as error:
            result["error"] = str(error)
            return result
        reached = after if after is not None else fight - 1
        # Everything obtainable before the last fight played was there to collect then already.
        seen = max((int(place) if place != int(place) else int(place) - 1 for place, _, _ in record.played), default=-1)
        ticked = self.checklist()
        caught = [(name, place) for _, name, place in encounter_places(self.run / "encounters.txt")
                  if place.upper() != "FATEFUL_ENCOUNTER"]
        gates = optional_fights(self.sampler)
        for source in checkpoint.acquisition_sources:
            if source.get("kind") != "wild_encounter":
                continue  # the starter: chosen at the start
            outcomes = source["outcomes"]
            unlocked_outcomes = [
                o for o in outcomes
                if int(o["available_after_fight"]) <= reached
                and not (int(o["available_after_fight"]) in gates and int(o["available_after_fight"]) not in record.won)
            ]
            here = next((name for name, place in caught if same_place(place, source["location"])), None)
            if not unlocked_outcomes and here is None:
                continue  # behind an optional fight not yet won (e.g. Route 110 behind Camper Gavi)
            now = [str(o["species"]) for o in unlocked_outcomes]
            later: dict[int, list[str]] = {}
            for outcome in outcomes:
                if int(outcome["available_after_fight"]) > reached:
                    later.setdefault(int(outcome["available_after_fight"]), []).append(str(outcome["species"]))
            first = min(int(o["available_after_fight"]) for o in outcomes)
            result["encounters"].append({
                "id": source["id"], "place": source["location"], "methods": place_methods(source["location"], now),
                "later": [{"after": when, "species": names, "methods": place_methods(source["location"], names)}
                          for when, names in sorted(later.items())],
                "caught": here, "ticked": ticked.get(source["id"]), "new": seen < first <= reached,
            })
        places = resource_places()
        locked = locked_resources(self.sampler, checkpoint, record)
        for resource in checkpoint.resources:
            where = places.get(str(resource["id"]), {})
            gate = next((entry for entry in locked if entry[0] is resource), None)
            available = int(resource["available_after_fight"])
            result["items"].append({
                "id": resource["id"], "name": where.get("resource") or resource_name(resource),
                "category": resource.get("category"), "place": where.get("location", ""),
                "how": where.get("trigger", "").split(";")[0].strip(), "ticked": ticked.get(str(resource["id"])),
                "new": seen < available <= reached, "locked": gate[2] if gate else None,
            })
        return result

    def answer(self, prompt_id: int, text: str) -> bool:
        """The page's answer to the open fight's question (the fight page posts to /api/answer)."""

        with self.lock:
            app = self.app
        return app.answer(prompt_id, text) if app is not None else False

    def seen(self, page: str) -> None:
        """A page in front in the browser says so with its poll: "overview" or "fight"."""

        if page in {"overview", "fight"}:
            with self.lock:
                self.view = page

    def snapshot(self, since: int = 0) -> dict[str, Any]:
        with self.lock:
            app, view = self.app, self.view
        if app is None:
            return {"lines": [], "next": 0, "prompt": None, "live": {}, "phase": "none", "error": None,
                    "folder": None, "hub": True, "session": 0, "view": view}
        return {**app.snapshot(since), "view": view}

    def live_snapshot(self) -> dict[str, Any]:
        with self.lock:
            app, view = self.app, self.view
        return {**(app.live_snapshot() if app is not None else {"live": {}, "phase": "none"}), "view": view}

    @staticmethod
    def expected_deaths(folder: Path) -> float:
        """What a played fight's plan expected: deaths per battle, the online engine's where it played."""

        result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
        real = json.loads((folder / "real.json").read_text(encoding="utf-8"))
        engine_file = folder / "engine.json"
        if real.get("engine") and engine_file.exists():
            return float(json.loads(engine_file.read_text(encoding="utf-8"))["engine"]["mean_player_fainted"])
        return float(result["reports"][1]["score"]["mean_player_fainted"])

    def card(self, wanted: str | None = None) -> dict[str, Any]:
        """The between-fights card, read from the run folder for any fight, so nothing is made per
        fight: `wanted` is a fight folder or unit key; without it the open fight, else the first fight not
        yet played. Since the fight played before it: its outcome, the Pokemon caught (in this fight's
        box but not that one's, by nature and IVs, which never change; the place from the exporter's
        encounters.txt) and who died; then this fight's preparation and plan, and the player's notes."""

        cards = self.fights()
        with self.lock:
            app = self.app
        folder: Path | None = None
        unit = None
        if wanted:
            for index, entry in enumerate(cards, start=1):
                if wanted == entry["key"] or wanted.startswith(entry["key"] + "-"):
                    unit = (index, entry)
            folder = self.run / wanted if (self.run / wanted).is_dir() else None
        elif app is not None:
            folder = app.folder
            unit = next(((i, e) for i, e in enumerate(cards, start=1)
                         if folder.name == e["key"] or folder.name.startswith(e["key"] + "-")), None)
        else:
            heading = self.next_fight(cards)
            unit = (heading[0], heading[1]) if heading else None
        if unit is not None and folder is None:
            planned = [v for v in unit[1]["variants"] if v.get("planned")]
            recommended = (unit[1].get("recommendation") or {}).get("folder")
            chosen = next((v for v in planned if v["folder"] == recommended), planned[0] if planned else None)
            folder = self.run / chosen["folder"] if chosen else None
        if unit is None:
            return {"fight": None}
        index, entry = unit
        result: dict[str, Any] = {
            "fight": {"index": index, "units": len(cards), "key": entry["key"], "label": entry["label"],
                      "cap": entry["cap"], "folder": folder.name if folder else None},
            "planned": bool(folder and (folder / "results.json").exists() and (folder / "real.json").exists()),
        }
        # The fight played before this one: the latest result written before this fight's own result (or now).
        log = folder / "mirror-log.jsonl" if folder else None
        own_time = log.stat().st_mtime if log and log.exists() and any(
            r.get("type") == "result" for r in log_records(folder)) else time.time()
        before = []
        for i, other in enumerate(cards, start=1):
            for variant in other["variants"]:
                path = self.run / variant["folder"] / "mirror-log.jsonl"
                if variant.get("result") and variant["folder"] != (folder.name if folder else None) and path.exists():
                    if path.stat().st_mtime < own_time:
                        before.append((path.stat().st_mtime, i, other, variant))
        previous = max(before, key=lambda item: item[0]) if before else None
        if previous is not None:
            _, i, other, variant = previous
            result["previous"] = {"index": i, "label": other["label"], "won": variant["result"]["won"],
                                  "deaths": variant["result"]["deaths"], "folder": variant["folder"]}
        # The catches since then, with the place each was met.
        box_file = (folder / "box.txt") if folder and (folder / "box.txt").exists() else self.run / "box.txt"
        try:
            box = parse_box(box_file.read_text(encoding="utf-8")) if box_file.exists() else []
            old_file = self.run / previous[3]["folder"] / "box.txt" if previous else None
            old = parse_box(old_file.read_text(encoding="utf-8")) if old_file and old_file.exists() else []
        except BoxError:
            box, old = [], []
        identity = lambda member: (to_id(member.nature), tuple(int(member.ivs[stat]) for stat in ("hp", "atk", "def", "spa", "spd", "spe")))
        known = {identity(member) for member in old}
        places = encounter_places(self.run / "encounters.txt")
        result["caught"] = []
        for member in box:
            if identity(member) in known:
                continue
            place = place_of(places, identity(member), member.species)
            result["caught"].append({
                "species": member.species, "nickname": member.nickname, "level": member.level,
                "place": shown_place(place), "method": encounter_method(place, member.species),
            })
        resources_file = self.run / "resources.txt"
        try:
            dead = parse_resources(resources_file.read_text(encoding="utf-8")).dead if resources_file.exists() else ()
        except BoxError:
            dead = ()
        result["dead"] = list(dead)
        # This fight's preparation and plan.
        if result["planned"]:
            real = json.loads((folder / "real.json").read_text(encoding="utf-8"))
            lines = list(real.get("preparation") or [])
            result["preparation"] = [preparation_entry(line) for line in lines if not line.startswith("Uses up:")]
            result["uses"] = next((line[len("Uses up:"):].strip().rstrip(".") for line in lines if line.startswith("Uses up:")), "")
            result["team"] = team_card(folder)
            variant = self.variant(folder)
            result["predicted"] = variant.get("predicted")
            result["predicted_engine"] = variant.get("predicted_engine")
            result["basis"] = {"battles": variant.get("battles"), "seconds": variant.get("seconds")}
            # The plan itself, as chapter 6's plan card shows it, and whether the override search plays
            # on top of it; a trivial fight's plan has no entries, since no search ran.
            plan_file = folder / "plan.txt"
            result["plan"] = plan_sections(plan_file.read_text(encoding="utf-8")) if plan_file.exists() else None
            result["tier"] = variant.get("tier")
            result["override"] = bool(real.get("engine"))
        notes_file = folder / NOTES if folder else None
        result["notes"] = notes_file.read_text(encoding="utf-8").strip() if notes_file and notes_file.exists() else ""
        return result

    def save_notes(self, folder_name: str, text: str) -> tuple[bool, str]:
        """The player's notes for a fight's card (what the data cannot show: how a place was met, an
        encounter that got away), as `<fight>/notes.txt`."""

        folder = self.run / folder_name
        if folder.parent != self.run or not folder.is_dir():
            return False, f"{folder_name} is not a fight folder of this run"
        (folder / NOTES).write_text(text.strip() + "\n" if text.strip() else "", encoding="utf-8")
        return True, "notes saved"

    def run_summary(self) -> dict[str, Any]:
        """The run so far, for the overlay's strip: which fight of how many is open and its cap, and
        over the fights played to their end, the deaths next to what their plans expected."""

        with self.lock:
            app = self.app
        cards = self.fights()
        done, deaths, expected = 0, 0, 0.0
        for card in cards:
            played = [v for v in card["variants"] if v.get("result")]
            if not played:
                continue
            latest = max(played, key=lambda v: (self.run / v["folder"] / "mirror-log.jsonl").stat().st_mtime)
            done += 1
            deaths += len(latest["result"]["deaths"])
            expected += self.expected_deaths(self.run / latest["folder"])
        current = None
        if app is not None:
            name = app.folder.name
            for index, card in enumerate(cards, start=1):
                if name == card["key"] or name.startswith(card["key"] + "-"):
                    current = {"index": index, "key": card["key"], "cap": card["cap"]}
        coming = None
        heading = self.next_fight(cards)
        if heading is not None:
            index, card, variant = heading
            coming = {"index": index, "key": card["key"], "label": card["label"], "cap": card["cap"],
                      "planned": variant is not None}
            if variant is not None:
                coming.update(predicted=variant.get("predicted"), predicted_engine=variant.get("predicted_engine"),
                              basis={"battles": variant.get("battles"), "seconds": variant.get("seconds")})
        return {"units": len(cards), "open": current, "next": coming, "done": done, "deaths": deaths,
                "expected": round(expected, 4)}

    def next_fight(self, cards: Sequence[Mapping[str, Any]]) -> tuple[int, Mapping[str, Any], Mapping[str, Any] | None] | None:
        """The fight the run is heading for, for the strip between fights and the card: the fight
        planned last and not yet played (with its planned folder: the spending rule's pick, else the
        first), else the first fight in order not yet played that is not optional (an optional fight
        such as Camper Gavi can be put off)."""

        played = lambda card: any(v.get("result") for v in card["variants"])
        planned = []
        for index, card in enumerate(cards, start=1):
            if played(card):
                continue
            for variant in card["variants"]:
                if variant.get("planned"):
                    planned.append(((self.run / variant["folder"] / "results.json").stat().st_mtime, index, card))
        if planned:
            _, index, card = max(planned, key=lambda item: item[0])
            options = [v for v in card["variants"] if v.get("planned")]
            recommended = (card.get("recommendation") or {}).get("folder")
            return index, card, next((v for v in options if v["folder"] == recommended), options[0])
        for index, card in enumerate(cards, start=1):
            if not played(card) and not card.get("optional"):
                return index, card, None
        return None

    def close(self) -> None:
        with self.lock:
            app = self.app
        if app is not None:
            app.close()


def make_handler(app: App | RunHub) -> type[BaseHTTPRequestHandler]:
    """The local server's requests: one fight (an `App`), or the run overview (a `RunHub`) with the
    open fight under /fight."""

    hub = app if isinstance(app, RunHub) else None

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_: Any) -> None:  # quiet terminal
            return

        def send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def send_json(self, data: Any, status: int = 200) -> None:
            self.send(status, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self) -> None:  # noqa: N802 - http.server's name
            url = urlparse(self.path)
            # The overview and the fight page say when they are in front.
            page = parse_qs(url.query).get("page", [None])[0]
            if hub and page and url.path in {"/api/hub", "/api/state"}:
                hub.seen(page)
            if url.path in {"/", "/index.html"}:
                self.send(200, (HUB_PAGE if hub else PAGE).read_bytes(), "text/html; charset=utf-8")
            elif url.path == "/fight" and hub:
                self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif url.path == "/api/hub" and hub:
                self.send_json(hub.state())
            elif url.path == "/api/run" and hub:
                self.send_json(hub.run_summary())
            elif url.path == "/card" and hub:
                self.send(200, CARD_PAGE.read_bytes(), "text/html; charset=utf-8")
            elif url.path == "/api/card" and hub:
                query = parse_qs(url.query)
                card = hub.card(query.get("fight", [None])[0])
                # The card page on air in OBS says so: the plan card counts as shown.
                if query.get("onair") == ["1"]:
                    hub.card_on_air(card)
                self.send_json(card)
            elif url.path == "/overlay/egg.js":
                self.send(200, EGG_SCRIPT.read_bytes(), "text/javascript; charset=utf-8")
            elif url.path == "/overlay":
                self.send(200, OVERLAY.read_bytes(), "text/html; charset=utf-8")
            elif url.path in EGG_FILES:
                sprite = EGG_FOLDER / EGG_FILES[url.path]
                if sprite.is_file():
                    self.send(200, sprite.read_bytes(), "image/png")
                else:
                    self.send_json({"error": "not found"}, 404)
            elif url.path == "/api/state":
                since = parse_qs(url.query).get("since", ["0"])[0]
                self.send_json(app.snapshot(int(since) if since.isdigit() else 0))
            elif url.path == "/api/live":
                self.send_json(app.live_snapshot())
            else:
                self.send_json({"error": "not found"}, 404)

        def do_POST(self) -> None:  # noqa: N802
            url = urlparse(self.path)
            # JSON only: a form on another site cannot post here without the browser asking first.
            if not self.headers.get("Content-Type", "").startswith("application/json"):
                self.send_json({"error": "not found"}, 404)
                return
            if url.path == "/api/hub" and hub:
                try:
                    body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
                    done, message = hub.act(body)
                except (ValueError, KeyError, TypeError) as error:
                    self.send_json({"ok": False, "message": str(error)}, 400)
                    return
                self.send_json({"ok": done, "message": message}, 200 if done else 409)
                return
            if url.path != "/api/answer":
                self.send_json({"error": "not found"}, 404)
                return
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
                accepted = app.answer(int(body["id"]), str(body.get("text", "")))
            except (ValueError, KeyError, TypeError):
                self.send_json({"error": "bad request"}, 400)
                return
            self.send_json({"ok": accepted}, 200 if accepted else 409)

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--run", type=Path,
                       help="the run folder (box.txt, resources.txt, the fights): the run overview")
    where.add_argument("--fight-folder", type=Path,
                       help="one planned fight: results.json, plan.json (and real.json)")
    parser.add_argument("--engine", choices=("auto", "on", "off"), default="auto",
                        help="the online engine on top of the plan (auto: as the planner's gate decided for this fight)")
    parser.add_argument("--exact-risk", action="store_true",
                        help="with the engine: also the exact chance that each of our Pokemon faints this turn")
    parser.add_argument("--ai-samples", type=int, default=200, help="draws of the trainer AI's choice per decision")
    parser.add_argument("--restart", action="store_true",
                        help="start the fight over; the earlier log is kept under a dated name")
    parser.add_argument("--record", action="store_true",
                        help="only write a finished fight's deaths and spending into resources.txt (no page)")
    parser.add_argument("--check", action="store_true",
                        help="only check the planned team against the run's box.txt (no page)")
    parser.add_argument("--bars", choices=("auto", "off"), default="auto",
                        help="read the opponent's HP bar with the mGBA script battle-hp.lua (written into the run "
                             "folder); off: you read the bar")
    parser.add_argument("--port", type=int, default=None,
                        help="the local port (default: run.json's port, 8765 unless changed)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the page")
    arguments = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if arguments.run is not None:
        if arguments.record or arguments.check or arguments.restart:
            parser.error("--record, --check and --restart go with --fight-folder (the overview has buttons for them)")
        if not arguments.run.is_dir():
            parser.error(f"{arguments.run} is not a folder")
        try:
            settings = ensure_settings(arguments.run)
        except SettingsError as error:
            parser.error(str(error))
        hub = RunHub(arguments.run, engine=arguments.engine, exact_risk=arguments.exact_risk,
                     ai_samples=arguments.ai_samples, bars=arguments.bars, settings=settings)
        exporter = ", ".join(settings.emulator.exporter(key) for key in ("box", "encounters", "hidden_powers"))
        serve(hub, arguments.port or settings.port, arguments.no_browser, parser,
              "Run overview: {url}\nOBS overlay:  {url}overlay?layout=rail (480 x 1080) and {url}overlay?layout=strip (1440 x 120), or {url}overlay (a column, about 460 x 720)\n"
              f"Settings: {arguments.run / 'run.json'} (campaign {settings.campaign}, format {settings.format}).\n"
              f"In mGBA load the exporter (its functions {exporter}) and {arguments.run / SCRIPT}.\n"
              "Ctrl+C stops the app; a fight continues from its last confirmed turn, a planning keeps running.")
        return
    folder = arguments.fight_folder
    for name in ("results.json", "plan.json"):
        if not (folder / name).exists():
            parser.error(f"{folder / name} does not exist: plan the fight first (team_composition.run_real_fight)")

    if arguments.check:
        check = team_check(folder)
        if check is None:
            parser.error(f"{folder} has no box.txt: it is not a fight of the real run")
        print("\n".join(check_lines(check)))
        return
    if arguments.record:
        outcome = next((r for r in reversed(log_records(folder)) if r.get("type") == "result"), None)
        if outcome is None:
            parser.error(f"{folder} has no finished fight in mirror-log.jsonl")
        record_fight(folder, outcome, ask=input, out=print)
        return

    if arguments.restart and fight_status(folder) != "new":
        keep_old_logs(folder)
    run = run_folder_of(folder)
    try:
        settings = ensure_settings(run) if run is not None else RunSettings()
    except SettingsError as error:
        parser.error(str(error))
    app = App(folder, engine=arguments.engine, exact_risk=arguments.exact_risk, ai_samples=arguments.ai_samples,
              bars=arguments.bars)
    threading.Thread(target=app.play, name="fight", daemon=True).start()
    serve(app, arguments.port or settings.port, arguments.no_browser, parser,
          "Fight page:   {url}\nOBS overlay:  {url}overlay?layout=rail (480 x 1080) and {url}overlay?layout=strip (1440 x 120), or {url}overlay (a column, about 460 x 720)\n"
          "Ctrl+C stops the app; the fight continues from the last confirmed turn when started again.")


def serve(app: "App | RunHub", port: int, no_browser: bool, parser: argparse.ArgumentParser, message: str) -> None:
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(app))
    except OSError as error:
        parser.error(f"port {port} is busy ({error}): pass another --port")
    url = f"http://127.0.0.1:{port}/"
    print(message.replace("{url}", url), flush=True)
    if not no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        server.server_close()
        app.close()


if __name__ == "__main__":
    main()
