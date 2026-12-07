"""The opponent's HP bar, read for the battle mirror by a script in the emulator.

In the game the opponent's HP is a bar of 48 pixels, no numbers. When the bar has stopped
moving it shows floor(HP x 48 / max HP) pixels, at least one while the Pokemon is alive
(pret/pokeemerald, src/battle_interface.c: CalcBarFilledPixels; green above 24 pixels, yellow
above 9, red below). With a max HP of 48 or less every HP point is at least one pixel, so the
bar shows the exact HP; above 48 one pixel covers one or two HP.

`runbun_battle_hp.lua` runs in mGBA next to the game. It reads the opponent's party from the
game's memory every frame and appends one JSON line to `battle-hp.jsonl` whenever an HP value
changes: the slot, the bar's pixels, and the exact HP and max HP. The mirror uses only the
pixels, which is what the player sees; the exact HP goes into the log for the sim-vs-reality
chapter (what the bar hides) and is never shown during the fight. Every second the script also
rewrites `battle-hp-alive.txt`, so a stale file is not taken for a running script.

`write_script(run_folder)` puts a copy of the script, with the run folder filled in, next to the
file it writes: `<run>/battle-hp.lua`, to be loaded in mGBA (Tools > Scripting > File > Load
script). The game's memory layout, the bar's width and the exporter's function names come from the
run's `run.json` (`run_settings.py`); the defaults are Run & Bun's, as above.

The same script exports the box on request: `request_export(run_folder)` writes
`export-request.txt` with a new token; the script (about once a second) calls the Run & Bun
exporter's functions, which must be loaded in mGBA too, writes `box.txt`, `encounters.txt` and
`hidden_powers.txt` (the previous `box.txt` kept as `box-previous.txt`), and answers in
`export-done.txt` with the token and "ok" or what went wrong.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import time
from typing import Any

from battle_solver.run_settings import Emulator, RunSettings, load_settings

# The default bar (Gen 3's); a run's own is `run.json`'s emulator.hp_bar_pixels.
BAR_PIXELS = Emulator().hp_bar_pixels
TEMPLATE = Path(__file__).with_name("runbun_battle_hp.lua")
READINGS = "battle-hp.jsonl"
ALIVE = "battle-hp-alive.txt"
SCRIPT = "battle-hp.lua"
# The script rewrites the alive file every 60 frames (one second at full speed).
ALIVE_SECONDS = 5.0
# When a battle starts, the game fills a party in steps (a Pokemon at 20/20 HP for a frame, then 21/21):
# the script logs that as an HP change and the next frame as a new party. An HP change this close before a
# party line of the same side is the setup's, not a hit.
SETUP_FRAMES = 10
EXPORT_REQUEST = "export-request.txt"
EXPORT_DONE = "export-done.txt"


def bar_pixels(hp: int, maxhp: int, bar: int = BAR_PIXELS) -> int:
    """The bar's filled pixels for this HP, as the game draws them (a bar of `bar` pixels)."""

    if hp <= 0 or maxhp <= 0:
        return 0
    return max(1, hp * bar // maxhp)


def hp_for_pixels(pixels: int, maxhp: int, bar: int = BAR_PIXELS) -> int:
    """A correction "the bar shows N pixels" as HP: the middle of the HP values that show N."""

    values = [hp for hp in range(0, maxhp + 1) if bar_pixels(hp, maxhp, bar) == pixels]
    if not values:
        raise ValueError(f"no HP shows {pixels} pixels on a bar of {maxhp} max HP")
    return values[(len(values) - 1) // 2]


def script_constants(emulator: Emulator) -> dict[str, str]:
    """The template's constants as Lua values, from the run's emulator settings."""

    return {
        "PLAYER_PARTY": f"0x{emulator.player_party:08X}", "OPPONENT_OFFSET": str(emulator.opponent_party_offset),
        "SLOT_SIZE": str(emulator.party_slot_size), "LEVEL_AT": str(emulator.level_offset),
        "HP_AT": str(emulator.hp_offset), "MAX_HP_AT": str(emulator.max_hp_offset), "BAR": str(emulator.hp_bar_pixels),
        "EXPORT_BOX": f'"{emulator.exporter("box")}"', "EXPORT_ENCOUNTERS": f'"{emulator.exporter("encounters")}"',
        "EXPORT_HIDDEN_POWERS": f'"{emulator.exporter("hidden_powers")}"',
    }


def script_text(run_folder: Path, settings: RunSettings | None = None) -> str:
    """The template with the run folder as its output folder and the settings' constants filled in
    (each `local NAME = value -- comment` line keeps its comment)."""

    settings = settings if settings is not None else load_settings(run_folder)
    placeholder = 'local OUT_DIR = "@OUT_DIR@"'
    template = TEMPLATE.read_text(encoding="utf-8")
    if template.count(placeholder) != 1:
        raise ValueError(f"{TEMPLATE} has no single line {placeholder}")
    text = template.replace(placeholder, f'local OUT_DIR = "{Path(run_folder).resolve().as_posix()}"')
    for name, value in script_constants(settings.emulator).items():
        line = re.compile(rf"^local {name} = [^\n]*?( -- [^\n]*)?$", re.MULTILINE)
        text, count = line.subn(lambda match: f"local {name} = {value}{match.group(1) or ''}", text)
        if count != 1:
            raise ValueError(f"{TEMPLATE} has no single line 'local {name} = ...'")
    return text


def write_script(run_folder: Path, settings: RunSettings | None = None) -> Path:
    """`<run>/battle-hp.lua`: the template with the run folder as its output folder and the run's
    settings (`run.json`, else the defaults) filled in."""

    run_folder = Path(run_folder).resolve()
    text = script_text(run_folder, settings)
    target = run_folder / SCRIPT
    if not target.exists() or target.read_text(encoding="utf-8") != text:
        target.write_text(text, encoding="utf-8")
    return target


def script_alive(run_folder: Path) -> bool:
    """Whether the mGBA script runs: it rewrites the alive file every second."""

    alive = Path(run_folder) / ALIVE
    return alive.exists() and time.time() - alive.stat().st_mtime < ALIVE_SECONDS


def request_export(run_folder: Path, timeout: float = 10.0) -> tuple[bool, str]:
    """Ask the mGBA script to export the box; (True, "ok") once it has, else (False, why not)."""

    run_folder = Path(run_folder)
    if not script_alive(run_folder):
        return False, f"the mGBA script is not running: load {run_folder / SCRIPT} in mGBA (and the exporter)"
    token = f"{time.time():.3f}"
    (run_folder / EXPORT_REQUEST).write_text(token + "\n", encoding="utf-8")
    deadline = time.time() + timeout
    done = run_folder / EXPORT_DONE
    while time.time() < deadline:
        if done.exists():
            lines = done.read_text(encoding="utf-8").splitlines()
            if lines and lines[0] == token:
                answer = lines[1] if len(lines) > 1 else ""
                return answer == "ok", answer
        time.sleep(0.2)
    return False, "the mGBA script did not answer in time (is the game paused?)"


class BarReader:
    """The script's readings. `mark()` is the number of readings so far; a turn's readings are the
    ones after the mark taken when the turn began."""

    # Up to 5 s for a reading: the player may enter the opponent's move as soon as the game names
    # it, and a two-turn move's animation (Bounce) or a slow hit can take that long to reach the HP.
    def __init__(self, run_folder: Path, wait: float = 5.0) -> None:
        self.folder = Path(run_folder)
        self.path = self.folder / READINGS
        self.wait = wait

    def alive(self) -> bool:
        return script_alive(self.folder)

    def readings(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        lines = self.path.read_text(encoding="utf-8").split("\n")
        # The last piece is either empty or a line the script is still writing.
        result = []
        for line in lines[:-1]:
            try:
                result.append(json.loads(line))
            except json.JSONDecodeError:
                result.append({"type": "unreadable", "text": line})
        return result

    def mark(self) -> int:
        return len(self.readings())

    def changes(self, since: int, slot: int, side: str = "opponent") -> list[dict[str, Any]]:
        """The HP changes of one slot of a party ("opponent" or "player") after the mark `since`.
        Lines without a side are the opponent's. A change within SETUP_FRAMES
        before a party line of the same side belongs to the game setting up the party and is left
        out; a level-up later in a battle comes long after the hit before it, so that hit stays."""

        entries = [entry for entry in self.readings()[since:] if entry.get("side", "opponent") == side]
        parties = [int(entry["frame"]) for entry in entries if entry.get("type") == "party" and "frame" in entry]

        def setup(entry: dict[str, Any]) -> bool:
            if "frame" not in entry:
                return False
            frame = int(entry["frame"])
            return any(0 <= party - frame <= SETUP_FRAMES for party in parties)

        return [entry for entry in entries
                if entry.get("type") == "hp" and entry.get("slot") == slot and not setup(entry)]

    def player_party(self) -> dict[int, dict[str, Any]]:
        """The player's party as the script last read it: slot -> level, max HP and the species (when
        the exporter was loaded to decode it)."""

        party: dict[int, dict[str, Any]] = {}
        for entry in self.readings():
            if entry.get("side") != "player":
                continue
            if entry.get("type") == "party":
                party = {int(member["slot"]): dict(member) for member in entry.get("slots", ()) if member.get("maxhp")}
            elif entry.get("type") == "hp" and int(entry["slot"]) in party:
                party[int(entry["slot"])].update({key: entry[key] for key in ("level", "maxhp", "species") if key in entry})
        return party

    def change(self, since: int, slot: int, index: int, side: str = "opponent") -> dict[str, Any] | None:
        """The slot's `index`-th HP change (0 = the first) after the mark, waiting up to `wait` seconds
        for it while the script runs (the game may be a moment behind the answers). None when it
        does not come."""

        deadline = time.time() + (self.wait if self.alive() else 0.0)
        while True:
            found = self.changes(since, slot, side)
            if len(found) > index:
                return found[index]
            if time.time() >= deadline:
                return None
            time.sleep(0.1)

    def latest(self, slot: int, side: str = "opponent") -> dict[str, Any] | None:
        """The slot's last reading: its last HP change, else its entry in the last party reading."""

        for entry in reversed(self.readings()):
            if entry.get("side", "opponent") != side:
                continue
            if entry.get("type") == "hp" and entry.get("slot") == slot:
                return entry
            if entry.get("type") == "party":
                for member in entry.get("slots", ()):
                    if member.get("slot") == slot:
                        return member
                return None
        return None
