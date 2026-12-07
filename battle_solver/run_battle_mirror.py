"""Play a planned fight in the ROM with the simulator following along.

The battle mirror keeps one simulated battle in step with the fight on the
emulator, so the fight plan and the online engine advise from the state the
game is really in, and every turn is logged for the sim-vs-reality chapter.

Each turn:

1. it shows the trainer AI's predicted action (its distribution over many
   draws) and the action to play: the plan's, or the online engine's when it
   overrides the plan;
2. you play the turn in the game, then type what you played (Enter = the
   advised action; anything else is an override and asks for the reason) and
   what the trainer played (always typed: predicted and actual are compared;
   `unseen` when its Pokemon fainted before moving, so its choice never
   showed: the turn is replayed with the AI's likeliest move and the record
   is marked, so the prediction is not scored on it).
   `undo` or `note <text>` work at these prompts too;
3. it replays the turn and asks about each random event it meets, in the
   order they happen: did the move hit, was it a critical hit, how much HP is
   left after the hit (ours exact, the opponent's as its HP bar in pixels,
   48 in Gen 3, or the run's `run.json`), did the secondary effect happen. Enter takes the bracketed
   default. Events that cannot have been seen (a sleep counter) are taken
   silently and listed in the log. In a real run's folder the opponent's bar
   can be read by an mGBA script (`bar_reader.py`): then only the
   pixels are used, as the player sees them, and the exact HP goes into the
   log only;
4. it shows the state it arrived at. Enter confirms; otherwise correct it
   (`hp 31`, `foe hp 31px`, `foe hp 45%`, `foe status par`, `sleep 1`, ...)
   or `undo` the turn.

Typing `note <text>` at the confirmation records a remark (e.g. something the
game did that the simulator does not model).

A front end other than the terminal (`team_composition/real_run_app.py`, a
local page with buttons and an OBS overlay) passes `offer`, which receives
each prompt's options before it is asked, and `on_live`, which receives the
fight as a page shows it after every step. Its answers are the same text the
terminal takes, so both play the same session.

Files, in the fight's folder (written by `team_composition/run_real_fight.py`,
or any unit folder of `run_all_fights.py`):

- reads `results.json` (teams), `plan.json`, and `real.json` when present;
- writes `mirror-log.jsonl` (one record per decision: state, AI prediction,
  plan and engine advice, what was played, every random event, corrections;
  a last record with the outcome), `mirror-log.txt` (the session as shown),
  and `mirror-state.json` (for `--resume`).

Example (repository root):
    python -m battle_solver.run_battle_mirror \\
        --fight-folder outputs/real-run/fight27
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from typing import Any, Callable, Mapping, Sequence

from battle_solver.bar_reader import BarReader, bar_pixels, hp_for_pixels, write_script
from battle_solver.run_settings import SettingsError, load_settings, run_folder_of
from battle_solver.fight_planner import (
    ExecutorError, ExecutorWorker, FightPlan, FightSetup, OnlineConfig, _action_namer, describe_search, to_id,
)

MIRROR = Path(__file__).with_name("battle_mirror.js")
REPOSITORY = Path(__file__).resolve().parents[1]
DAMAGE_LINE = re.compile(r"^\|-damage\|(p[12])a: ([^|]+)\|(\d+)(?:/\d+)?(?: (\w+))?")
HP_LINE = re.compile(r"^\|-(?:damage|heal|sethp)\|(p[12])a: ([^|]+)\|(\d+)(?:/\d+)?(?: (\w+))?")


class MirrorProcess(ExecutorWorker):
    """One `battle_mirror.js` process, with the executor's newline-delimited JSON protocol."""

    def __init__(self) -> None:  # noqa: D401 - same pipes as ExecutorWorker, another script
        node = os.environ.get("SHOWDOWN_NODE") or shutil.which("node")
        if not node:
            raise ExecutorError("Node.js is not installed or is not on PATH")
        self.process = subprocess.Popen(
            [node, str(MIRROR)], cwd=REPOSITORY, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, encoding="utf-8", bufsize=1,
        )
        self._next_id = 0


# The trainer's answer when its Pokemon fainted before moving: its choice never showed.
UNSEEN = "unseen"
UNSEEN_ANSWERS = {"unseen", "not seen", "?", "-"}
# The trainer's answer when its Pokemon did not move at all: it flinched, was fully paralysed, hurt
# itself in its confusion, ...; its choice never showed either, and the checks that kept it from moving
# follow from it.
STILL = "still"
STILL_ANSWERS = {"still", "flinched", "flinch", "did not move", "no move", "cant", "can't move"}


def opponent_stopped(log: Sequence[str]) -> bool:
    """True when the trainer's active Pokemon was kept from moving (flinch, full paralysis, sleep,
    freeze, confusion self-hit, ...), rather than fainting to a hit before its turn."""
    return any(line.startswith("|cant|p2a:") or ("|[from] confusion" in line and "|p2a:" in line)
               for line in log)


class Undo(Exception):
    """The player takes the current turn back."""


def _who(ident: str) -> str:
    """"p2a: Machop" -> "Machop" (ours without the box token); the trainer's marked as such."""

    side, _, name = ident.partition(": ")
    name = name.split(" (real-")[0]
    return name if side.startswith("p1") else f"the foe's {name}"


# Statuses and effects in words: what the game says when one starts, and what keeps a Pokemon
# from moving. Anything not listed is still shown, by its name.
STATUS_STARTS = {"brn": "was burned", "par": "was paralysed", "psn": "was poisoned", "tox": "was badly poisoned",
                 "slp": "fell asleep", "frz": "was frozen solid"}
STATUS_NAMES = {"brn": "burned", "par": "paralysed", "psn": "poisoned", "tox": "badly poisoned", "slp": "asleep",
                "frz": "frozen"}
EFFECT_STARTS = {"confusion": "became confused", "leechseed": "was seeded", "substitute": "put up a substitute",
                 "attract": "fell in love", "taunt": "fell for the taunt", "encore": "got an encore",
                 "yawn": "grew drowsy", "focusenergy": "is getting pumped", "curse": "was cursed",
                 "torment": "was tormented", "disable": "had a move disabled", "bide": "is storing energy",
                 "ingrain": "planted its roots", "aquaring": "is surrounded by a veil of water"}
EFFECT_ENDS = {"confusion": "snapped out of its confusion", "substitute": "lost its substitute",
               "attract": "got over its infatuation", "taunt": "is no longer taunted", "encore": "ended its encore",
               "disable": "can use its disabled move again", "bide": "unleashed its energy"}
EFFECT_ACTIVE = {"confusion": "is confused", "attract": "is in love", "protect": "protected itself",
                 "detect": "protected itself", "substitute": "'s substitute took the hit", "bide": "is storing energy",
                 "endure": "endured the hit", "focussash": "hung on with its Focus Sash", "sturdy": "endured the hit (Sturdy)"}
CANT = {"par": "is fully paralysed", "slp": "is fast asleep", "frz": "is frozen solid", "flinch": "flinched",
        "attract": "is immobilised by love", "recharge": "must recharge", "truant": "is loafing around"}
# Damage from no move: who hurt whom, by its source ("[from] brn").
HURT = {"brn": "was hurt by its burn", "psn": "was hurt by poison", "tox": "was hurt by poison",
        "confusion": "hurt itself in its confusion", "recoil": "was hit by recoil", "leechseed": "had its health sapped",
        "sandstorm": "was buffeted by the sandstorm", "hail": "was pelted by hail", "curse": "was hurt by the curse",
        "nightmare": "is locked in a nightmare", "partiallytrapped": "was hurt by the trap"}


def _effect(text: str) -> str:
    """An effect as the protocol names it, without its kind: "move: Leech Seed" -> "Leech Seed"."""

    text = text.replace("[from] ", "")
    for prefix in ("move: ", "item: ", "ability: "):
        if text.startswith(prefix):
            return text[len(prefix):]
    return text


def _effect_id(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", _effect(text).lower())


def _side(ident: str) -> str:
    return "our side" if ident.startswith("p1") else "the foe's side"


def _sentence(parts: Sequence[str]) -> str:
    """One protocol line in words; lines without a wording here are shown as they are."""

    kind, rest = parts[0], [part for part in parts[1:] if part]
    origin = next((part for part in rest if part.startswith("[from]")), "")
    source = f" ({_effect(origin)})" if origin else ""
    try:
        if kind == "move":
            return f"{_who(rest[0])} used {rest[1]}"
        if kind in {"-damage", "-heal", "-sethp"}:
            # "4/21 brn": the status after the HP is on the board, not in the sentence.
            hp = "fainted" if rest[1].endswith("fnt") else rest[1].split(" ")[0] + " HP"
            if kind == "-damage" and _effect_id(origin) in HURT:
                return f"{_who(rest[0])} {HURT[_effect_id(origin)]} ({hp})"
            return f"{_who(rest[0])}: {hp}{source}"
        if kind == "faint":
            return f"{_who(rest[0])} fainted"
        if kind in {"switch", "drag"}:
            return f"{_who(rest[0])} came in ({rest[2] if len(rest) > 2 else ''} HP)"
        if kind == "-status":
            return f"{_who(rest[0])} {STATUS_STARTS.get(rest[1], 'now has ' + rest[1])}{source}"
        if kind == "-curestatus":
            if rest[1] in {"slp", "frz"}:
                return f"{_who(rest[0])} {'woke up' if rest[1] == 'slp' else 'thawed out'}"
            return f"{_who(rest[0])} is no longer {STATUS_NAMES.get(rest[1], rest[1])}{source}"
        if kind in {"-start", "-end", "-activate", "-singleturn"}:
            effect = _effect_id(rest[1])
            words = (EFFECT_STARTS if kind == "-start" else EFFECT_ENDS if kind == "-end" else EFFECT_ACTIVE).get(effect)
            if kind == "-start" and effect == "confusion" and "[fatigue]" in rest:
                words = "became confused from fatigue"
            if words:
                return f"{_who(rest[0])}{'' if words.startswith(chr(39)) else ' '}{words}"
            ending = {"-start": "started", "-end": "ended"}.get(kind, "")
            return f"{_who(rest[0])}: {_effect(rest[1])}{' ' + ending if ending else ''}"
        if kind in {"-sidestart", "-sideend"}:
            return f"{_effect(rest[1])} {'went up on' if kind == '-sidestart' else 'wore off on'} {_side(rest[0])}"
        if kind in {"-boost", "-unboost"}:
            return f"{_who(rest[0])}: {rest[1]} {'+' if kind == '-boost' else '-'}{rest[2]}"
        if kind == "-crit":
            return "a critical hit"
        if kind == "-miss":
            return f"{_who(rest[0])} missed"
        if kind in {"-supereffective", "-resisted"}:
            return "super effective" if kind == "-supereffective" else "not very effective"
        if kind == "-immune":
            return f"{_who(rest[0])} is not affected"
        if kind == "-fail":
            return "but it failed"
        if kind == "-nothing":
            return "but nothing happened"
        if kind == "-prepare":
            return f"{_who(rest[0])} is preparing {rest[1]}"
        if kind == "-hitcount":
            return f"hit {rest[1]} time{'' if rest[1] == '1' else 's'}"
        if kind == "cant":
            reason = _effect_id(rest[1])
            return f"{_who(rest[0])} {CANT[reason]}" if reason in CANT else f"{_who(rest[0])} cannot move ({_effect(rest[1])})"
        if kind == "-enditem":
            return f"{_who(rest[0])} used up its {rest[1]}"
        if kind == "-ability":
            return f"{_who(rest[0])}'s {rest[1]}"
        if kind == "-weather":
            return "the weather cleared" if rest[0] == "none" else f"weather: {rest[0]}"
        if kind == "win":
            return "the battle is won" if rest[0] == "Player" else "the battle is lost"
    except IndexError:
        pass
    return " ".join([kind, *rest])


def readable(log: Sequence[str]) -> list[str]:
    """A turn's protocol lines as the player reads them: no timestamps or debug lines, and of a
    private/public pair of lines only the private one (exact HP)."""

    lines = []
    skip_public = False
    after_split = False
    for line in log:
        parts = line.split("|")[1:]
        if not parts or not parts[0] or parts[0] in {"t:", "debug", "upkeep", "turn"}:
            continue
        if parts[0] == "split":
            after_split = True
            continue
        if skip_public:
            skip_public = False
            continue
        if after_split:
            after_split, skip_public = False, True
        lines.append(_sentence(parts))
    return lines


def _actor(ident: Any) -> str:
    """A random check's source or target ("p2a: Machop") in words; "" when there is none."""

    text = str(ident or "")
    return _who(text) if ": " in text else text.split(" (")[0]


def roll_text(roll: Mapping[str, Any], name: Callable[[str | None], str]) -> str:
    """One answered random check in words, for the page: what happened, not the question."""

    context = roll.get("context") or {}
    source, target = _actor(context.get("source")), _actor(context.get("target"))
    move = name(str(context["move"])) if context.get("move") else ""
    kind, decision = str(roll.get("kind", "")), roll.get("decision")
    if kind == "accuracy-check":
        return f"{source}'s {move} {'hit' if decision else 'missed'}"
    if kind == "critical-hit":
        return f"{source}'s {move}: {'a critical hit' if decision else 'no critical hit'}"
    if kind.endswith("damage-roll") and "hp_after" in roll:
        left = roll["hp_after"]
        return f"{move} left {target} {'fainted' if left == 0 else f'at {left} HP'}"
    what = kind.replace("-", " ") + (f" ({move})" if move else "")
    if isinstance(decision, bool):
        return f"{what}: {'yes' if decision else 'no'}"
    return f"{what}: {roll.get('outcome')}"


def keep_old_logs(folder: Path) -> None:
    """Start a fight over: the earlier log, text and state stay under a dated name."""

    stamp = time.strftime("%Y%m%d-%H%M%S")
    for name in ("mirror-log.jsonl", "mirror-log.txt", "mirror-state.json"):
        if (folder / name).exists():
            (folder / name).rename(folder / f"{Path(name).stem}-old-{stamp}{Path(name).suffix}")


def hit_source(tail: Sequence[str], target: str) -> str:
    """What the next HP loss of the target in `tail` came from, for a damage roll without a move:
    "its confusion", "its burn", or "the hit"."""

    side, _, name = target.partition(": ")
    for line in tail:
        match = DAMAGE_LINE.match(line)
        if match and match.group(1) == side and match.group(2) == name:
            origin = next((part for part in line.split("|") if part.startswith("[from]")), "")
            return {"confusion": "its confusion", "brn": "its burn", "psn": "the poison", "tox": "the poison",
                    "recoil": "the recoil"}.get(_effect_id(origin), "the hit")
    return "the hit"


def hp_after(tail: Sequence[str], target: str) -> int | None:
    """The target's HP right after the next hit on it in `tail` (0 when it faints); None if no damage
    line follows. `target` is the engine's full name, e.g. "p2: Machop"."""

    side, _, name = target.partition(": ")
    for line in tail:
        match = DAMAGE_LINE.match(line)
        if match and match.group(1) == side and match.group(2) == name:
            return 0 if match.group(4) == "fnt" else int(match.group(3))
    return None


def visibly_different(tails: Sequence[Sequence[str]]) -> bool:
    """Whether the outcomes of a random check leave the turn looking different to the player: their
    protocol lines as the player reads them (`readable`), not the raw lines, which can differ in
    what the game never shows (a burn chance rolled on a Pokemon that fainted from the hit)."""

    return len({tuple(readable(tail)) for tail in tails}) > 1


def hp_events(log: Sequence[str], target: str) -> list[int]:
    """The target's HP after each change of it in `log` (damage, healing), the exact (private) line
    of each split pair only. `target` is the engine's full name, e.g. "p2: Machop". In the game each
    of these is one change of the HP in memory, which is how the bar script's readings line up."""

    side, _, name = target.partition(": ")
    values: list[int] = []
    after_split = skip_public = False
    for line in log:
        if line.startswith("|split|"):
            after_split = True
            continue
        if skip_public:
            skip_public = False
            continue
        if after_split:
            after_split, skip_public = False, True
        match = HP_LINE.match(line)
        if match and match.group(1) == side and match.group(2) == name:
            values.append(0 if match.group(4) == "fnt" else int(match.group(3)))
    return values


def weighted_median(groups: Sequence[tuple[Any, float]]) -> Any:
    """The key at which the cumulative weight first reaches half (groups in order)."""

    total = sum(weight for _, weight in groups)
    running = 0.0
    for key, weight in groups:
        running += weight
        if running * 2 >= total:
            return key
    return groups[-1][0]


class MirrorSession:
    """One fight. `ask(prompt) -> str` reads the player's answer and `out(text)` shows a line, so a
    test can play a fight from a script of answers."""

    def __init__(
        self, folder: Path, ask: Callable[[str], str] = input, out: Callable[[str], None] = print,
        engine: str = "auto", exact_risk: bool = False, ai_samples: int = 200, resume: bool = False,
        online: Mapping[str, Any] | None = None, offer: Callable[[dict[str, Any]], None] | None = None,
        on_live: Callable[[dict[str, Any]], None] | None = None, bars: BarReader | None = None,
        bar: int | None = None,
    ) -> None:
        self.folder = Path(folder)
        self.ask_raw, self.out_raw = ask, out
        self.offer, self.on_live = offer, on_live
        # The opponent's HP bar read in the emulator (bar_reader.py); None: the player reads it.
        self.bars = bars
        # The bar's width in pixels: a real run's `run.json`, else Gen 3's 48.
        self.bar = bar if bar is not None else load_settings(run_folder_of(self.folder)).emulator.hp_bar_pixels
        self.marks: dict[tuple[int, int], int] = {}
        self.turn_mark: int | None = None
        self.unseen_target: str | None = None
        self.still_target: str | None = None
        self.in_turn = False
        self.bar_problems: set[str] = set()
        result = json.loads((self.folder / "results.json").read_text(encoding="utf-8"))
        self.result = result
        self.setup = FightSetup.from_json(result["final_setup"])
        self.setup_json = result["final_setup"]
        self.plan = FightPlan.from_json(json.loads((self.folder / "plan.json").read_text(encoding="utf-8")))
        real_file = self.folder / "real.json"
        real = json.loads(real_file.read_text(encoding="utf-8")) if real_file.exists() else {}
        self.engine = real.get("engine", False) if engine == "auto" else engine == "on"
        self.online = dict(online or real.get("online") or OnlineConfig().to_json())
        self.exact_risk = exact_risk
        self.ai_samples = ai_samples
        self.name = _action_namer(self.setup)
        self.stages = 1 + len(self.setup.next_battles)
        self.log_file = self.folder / "mirror-log.jsonl"
        self.text_file = self.folder / "mirror-log.txt"
        self.state_file = self.folder / "mirror-state.json"
        self.mirror = MirrorProcess()
        self.decisions = 0
        if resume:
            saved = json.loads(self.state_file.read_text(encoding="utf-8"))
            self.stage, self.state, self.memory, self.decisions = (
                saved["stage"], saved["state"], saved["memory"], saved["decisions"]
            )
            self.view = self.mirror.request("view", state=self.state)["view"]
            self.out(f"--- resumed at turn {self.view['turn']} ---")
        else:
            self.stage = 0
            self.memory: dict[str, Any] = {"stage": 0} if self.stages > 1 else {}
            started = self.mirror.request("start", setup=self.setup_json, lead=self.plan.lead, stage=0)
            self.state, self.view = started["state"], started["view"]
        self.live = self.first_live(result)
        self.publish()

    # -- the fight as a page shows it -----------------------------------------

    def first_live(self, result: Mapping[str, Any]) -> dict[str, Any]:
        score = result["reports"][1]["score"]
        live: dict[str, Any] = {
            "fight": result.get("label", self.folder.name), "lead": self.plan.lead, "engine": self.engine,
            "predicted": {"win": score["win_rate"], "deathless": result.get("final_deathless"),
                          "mean_deaths": score["mean_player_fainted"]},
            "ai": None, "advice": None, "last": None, "result": None,
            "followed": 0, "overridden": 0, "engine_overrides": 0,
            # How the plan came about: simulated battles of its final evaluation, planning time.
            "planning": {"battles": score.get("battles"), "seconds": result.get("seconds"),
                         "workers": result.get("workers")},
        }
        engine_file = self.folder / "engine.json"
        if engine_file.exists():
            engine = json.loads(engine_file.read_text(encoding="utf-8"))["engine"]
            live["predicted_engine"] = {"win": engine["win_rate"], "deathless": engine["win_within_deaths"]["0"],
                                        "mean_deaths": engine["mean_player_fainted"]}
        if self.log_file.exists():
            # A resumed fight keeps counting from its log.
            for line in self.log_file.read_text(encoding="utf-8").splitlines():
                record = json.loads(line)
                if record.get("type") == "decision" and "played" in record:
                    live["overridden" if record["override"] else "followed"] += 1
                    live["engine_overrides"] += bool((record.get("engine") or {}).get("deviated"))
        return live

    def opponent_name(self) -> str:
        return self.setup.trainer if self.stage == 0 else self.setup.next_battles[self.stage - 1][0]

    def board(self) -> dict[str, Any]:
        """Both sides: every party member's HP, status and boosts, and our moves with their PP."""

        sides = []
        for index, side in enumerate(self.view["sides"]):
            party = []
            for member in side["party"]:
                entry = {key: member[key] for key in ("species", "hp", "maxhp", "status", "fainted", "active", "boosts")}
                if index == 0:
                    entry["moves"] = [{"name": move["name"], "pp": move["pp"], "maxpp": move["maxpp"]}
                                      for move in member["moves"]]
                party.append(entry)
            sides.append({"name": side["name"], "party": party})
        return {"turn": self.view["turn"], "weather": self.view.get("weather"), "sides": sides}

    def publish(self, **changes: Any) -> None:
        """Hand the live picture to the front end (no-op in the terminal)."""

        self.live.update(changes)
        if self.on_live is None:
            return
        self.live.update(board=self.board(), stage=self.stage + 1, stages=self.stages, opponent=self.opponent_name(),
                         bars=None if self.bars is None else ("on" if self.bars.alive() else "no signal"))
        self.on_live(json.loads(json.dumps(self.live)))

    # -- input and output ----------------------------------------------------

    def out(self, text: str = "") -> None:
        self.out_raw(text)
        with self.text_file.open("a", encoding="utf-8") as handle:
            handle.write(text + "\n")

    def ask(self, prompt: str, spec: Mapping[str, Any] | None = None) -> str:
        """The player's answer to `prompt`. `spec` describes the possible answers for a front end
        with buttons (kind, options with the text each one sends, the default); the terminal only
        sees the prompt."""

        if self.offer is not None:
            self.offer({"kind": "text", **(spec or {}), "prompt": prompt.strip()})
        answer = self.ask_raw(prompt).strip()
        with self.text_file.open("a", encoding="utf-8") as handle:
            handle.write(f"{prompt}{answer}\n")
        # "undo" takes the turn back from any of its questions, not only from the actions and the
        # confirmation: a wrong answer to "did it hit?" could otherwise leave no answer that fits.
        if self.in_turn and answer.lower() == "undo":
            raise Undo()
        return answer

    def close(self) -> None:
        self.mirror.close()

    def __enter__(self) -> MirrorSession:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    # -- reading an action ----------------------------------------------------

    def ask_action(
        self, prompt: str, choices: Sequence[Mapping[str, str]], default: str | None, side: str = "own",
        shares: Mapping[str, float] | None = None, unseen: bool = False,
    ) -> str:
        """One of `choices` ({choice, label}): by its number in the list, or by the start of the move
        or Pokemon name ("s <name>" or "switch <name>" for a switch). Enter takes `default` if there is one.
        `shares` (label -> predicted share) only labels the page's buttons. With `unseen`, "unseen" (or
        "?") answers that the action never showed because the Pokemon fainted first, and UNSEEN is
        returned; "flinched" (or "did not move") that it never moved at all, and STILL is returned."""

        listing = "   ".join(f"{index}) {self.name(entry['label'])}" for index, entry in enumerate(choices, start=1))
        if unseen:
            listing += "   unseen) fainted before moving   flinched) did not move"
        self.out(f"    options: {listing}")
        default_label = next((self.name(e["label"]) for e in choices if e["choice"] == default), None)
        suffix = f" [Enter = {default_label}]" if default_label else ""
        spec = {"kind": "action", "side": side, "default": default_label, "options": [
            {"send": str(index), "label": self.name(entry["label"]), "default": entry["choice"] == default,
             **({"detail": f"{shares.get(entry['label'], 0.0):.0%}"} if shares is not None else {})}
            for index, entry in enumerate(choices, start=1)
        ]}
        if unseen:
            spec["options"].append({"send": STILL, "label": "Did not move", "detail": "flinched, fully paralysed, ..."})
            spec["options"].append({"send": UNSEEN, "label": "Not seen", "detail": "fainted before moving"})
        while True:
            answer = self.ask(f"  {prompt}{suffix}: ", spec)
            if not answer:
                if default:
                    return default
                continue
            if unseen and answer.lower() in UNSEEN_ANSWERS:
                return UNSEEN
            if unseen and answer.lower() in STILL_ANSWERS:
                return STILL
            if answer.lower() == "undo":
                raise Undo()
            if answer.lower().startswith("note "):
                self.notes.append(answer[5:].strip())
                continue
            if answer.isdigit() and 1 <= int(answer) <= len(choices):
                return choices[int(answer) - 1]["choice"]
            text = answer.lower()
            switch = False
            for prefix in ("switch to ", "switch ", "s "):
                if text.startswith(prefix):
                    text, switch = text[len(prefix):], True
                    break
            wanted = to_id(text)
            hits = []
            for entry in choices:
                is_switch = entry["label"].startswith("switch:")
                key = entry["label"].split(":", 1)[1] if is_switch else entry["label"]
                names = {key, to_id(self.name(entry["label"]).replace("switch to ", ""))}
                if (not switch or is_switch) and wanted and any(name.startswith(wanted) for name in names):
                    hits.append(entry)
            exact = [e for e in hits if wanted in {e["label"], e["label"].split(":", 1)[-1]}]
            if len(exact) == 1 or len(hits) == 1:
                return (exact or hits)[0]["choice"]
            self.out("    " + ("that fits several options" if hits else "that is none of the options"))

    # -- advice -----------------------------------------------------------------

    def advice(self, record: dict[str, Any]) -> str:
        """The action to play in the current state; fills the record's plan and engine fields and
        moves the plan's memory past this decision."""

        choices = self.view["sides"][0]["choices"]
        if self.engine and len(choices) >= 2:
            self.out("  (online engine searching, up to about a minute ...)")
            extra = {"exactRisk": True} if self.exact_risk else {}
            started = time.time()
            advice = self.mirror.request(
                "advise", setup=self.setup_json, state=self.state, plan=self.plan.to_json(), memory=self.memory,
                online=self.online, seed=1 + self.decisions, **extra,
            )["advice"]
            self.memory = advice["memory"]
            for line in describe_search(advice, self.setup).splitlines():
                self.out("  " + line)
            record["plan"] = {"label": advice["planLabel"], "rule": advice.get("planRule")}
            record["engine"] = {
                "label": advice["label"], "deviated": advice["deviated"], "rollouts": advice["rollouts"],
                "candidate": advice.get("candidate"), "confirm": advice.get("confirm"),
                "options": [{k: v for k, v in option.items() if k != "choice"} for option in advice["options"]],
                "seconds": round(time.time() - started, 1),
            }
            if advice.get("exactRisk"):
                record["exact_risk"] = advice["exactRisk"]
            options = []
            for option in advice["options"]:
                n = option.get("n") or 0
                options.append({
                    "action": self.name(option.get("label")), "rollouts": n, "win": option.get("win"),
                    "deathless": (option.get("winDeaths") or {}).get("0", 0) / n if n else None,
                    "deaths": option.get("meanDeaths"), "gain": option.get("gain"), "se": option.get("se"),
                    "plan": bool(option.get("plan")), "chosen": option.get("label") == advice["label"],
                    "dropped": bool(option.get("dropped")),
                })
            self.publish(advice={
                "action": self.name(advice["label"]), "plan": self.name(advice["planLabel"]),
                "rule": advice.get("planRule"), "deviated": bool(advice["deviated"]),
                "gain": (advice.get("confirm") or {}).get("gain") if advice["deviated"] else None,
                "rollouts": advice["rollouts"], "options": options,
            })
            return advice["choice"]
        planned = self.mirror.request(
            "plan", setup=self.setup_json, state=self.state, plan=self.plan.to_json(), memory=self.memory,
            seed=1 + self.decisions,
        )
        self.memory = planned["memory"]
        rule = f" (plan rule: {planned['rule']})" if planned.get("rule") else ""
        self.out(f"  Plan: {self.name(planned['label'])}{rule}.")
        record["plan"] = {"label": planned["label"], "rule": planned.get("rule")}
        record["engine"] = None
        self.publish(advice={
            "action": self.name(planned["label"]), "plan": self.name(planned["label"]), "rule": planned.get("rule"),
            "deviated": False, "gain": None, "rollouts": 0, "options": None,
        })
        return planned["choice"]

    # -- random events ------------------------------------------------------------

    def yes_no(self, question: str, default: bool) -> bool:
        spec = {"kind": "yesno", "default": "yes" if default else "no", "options": [
            {"send": "y", "label": "Yes", "default": default}, {"send": "n", "label": "No", "default": not default},
        ]}
        while True:
            answer = self.ask(f"    {question} [{'Y/n' if default else 'y/N'}]: ", spec).lower()
            if not answer:
                return default
            if answer in {"y", "yes", "n", "no"}:
                return answer.startswith("y")

    def damage(self, point: Mapping[str, Any], tails: Sequence[Sequence[str]], roll: dict[str, Any],
               before: Sequence[str] = ()) -> Any:
        """The damage roll that leaves the HP the game shows; None if the outcomes are not told apart by HP.
        `before` is the turn's log up to this roll (which of the target's HP changes this hit is)."""

        context = point["context"]
        target = str(context.get("target", ""))
        remaining = [hp_after(tail, target) for tail in tails]
        if any(value is None for value in remaining):
            return None
        groups: dict[int, list[Mapping[str, Any]]] = {}
        for outcome, value in zip(point["outcomes"], remaining):
            groups.setdefault(int(value), []).append(outcome)
        ordered = sorted(groups)
        weights = [(value, float(sum(o["weight"] for o in groups[value]))) for value in ordered]
        side, _, name = target.partition(": ")
        name = name.split(" (")[0]
        move = self.name(str(context.get("move", ""))) if context.get("move") else ""
        if not move or move == "-":
            move = hit_source(tails[0], target)
        chosen: int
        if len(ordered) == 1:
            chosen = ordered[0]
            roll["auto"] = "every roll leaves the same HP"
        elif side == "p1" and (own := self.own_reading(target, name, move, ordered, before, roll)) is not None:
            chosen = own
        elif side == "p1":
            listing = ", ".join(str(value) for value in ordered)
            spec = {"kind": "hp", "side": "own", "free": "the HP the game shows", "options": [
                {"send": str(value), "label": "fainted" if value == 0 else f"{value} HP"} for value in ordered
            ]}
            while True:
                answer = self.ask(f"    {name}'s HP after {move}? (possible: {listing}): ", spec)
                if answer.isdigit() and int(answer) in groups:
                    chosen = int(answer)
                    break
                if answer.isdigit():
                    nearest = min(ordered, key=lambda value: abs(value - int(answer)))
                    if self.yes_no(f"the simulator cannot leave {answer} here; take {nearest} and record the "
                                   "difference?", True):
                        chosen = nearest
                        roll["mismatch"] = f"game showed {answer} HP, simulator allows {listing}"
                        break
        else:
            chosen = self.foe_damage(target, name, move, ordered, dict(weights), before, roll)
        roll["hp_after"] = chosen
        roll["possible_hp"] = ordered
        return weighted_median([(o["decision"], float(o["weight"])) for o in groups[chosen]])

    def foe_damage(
        self, target: str, name: str, move: str, ordered: Sequence[int], weights: Mapping[int, float],
        before: Sequence[str], roll: dict[str, Any],
    ) -> int:
        """The opponent's HP after a hit, from its HP bar: `self.bar` pixels, no numbers (bar_reader.py).
        Results that fill the same number of pixels look the same in the game; of those the middle
        one (by chance) is taken. The pixels come from the bar script when it runs, else from the
        player. The exact HP the script reads is logged (`true_hp`), never used or shown."""

        maximum = self.max_hp(target)
        by_pixels: dict[int, list[int]] = {}
        for value in ordered:
            by_pixels.setdefault(bar_pixels(value, maximum, self.bar), []).append(value)

        def middle(pixels: int) -> int:
            return weighted_median([(value, weights[value]) for value in by_pixels[pixels]])

        if self.unseen_target == target and 0 in by_pixels:
            # "Not seen": it fainted before it moved, so this hit knocked it out.
            roll["inferred"] = "the opponent fainted before it moved (its action was not seen)"
            return 0
        reading = self.bar_reading(target, len(hp_events(before, target)), maximum, roll)
        if reading is not None:
            roll["true_hp"] = int(reading["hp"])
        if len(by_pixels) == 1:
            roll["auto"] = "every possible result fills the same pixels of the HP bar"
            return middle(next(iter(by_pixels)))
        listing = ", ".join("fainted" if pixels == 0 else f"{pixels} px" for pixels in by_pixels)
        if reading is not None:
            pixels = int(reading["px"])
            roll["bar"] = {"px": pixels, "read_by": "script"}
            self.out(f"    {name}'s HP bar after {move}: {'fainted' if pixels == 0 else f'{pixels}/{self.bar} px'}"
                     " (read by the script)")
            if pixels in by_pixels:
                return middle(pixels)
            nearest = min(by_pixels, key=lambda option: (abs(option - pixels), option == 0))
            roll["mismatch"] = f"the bar showed {pixels} px, the simulator allows {listing}"
            self.out(f"    the simulator cannot leave {pixels} px here; it takes {nearest} px (logged)")
            return middle(nearest)
        default = bar_pixels(weighted_median([(value, weights[value]) for value in ordered]), maximum, self.bar)
        spec = {"kind": "hp", "side": "foe", "free": f"the bar in pixels (of {self.bar}), e.g. 31px (or 65%)",
                "default": f"{default}px", "options": [
                    {"send": f"{pixels}px", "label": "fainted" if pixels == 0 else f"{pixels} px",
                     "detail": f"{100 * pixels / self.bar:.0f}%", "default": pixels == default}
                    for pixels in by_pixels
                ]}
        while True:
            answer = self.ask(f"    {name}'s HP bar after {move}? (possible: {listing}) "
                              f"[Enter = {default} px]: ", spec).lower().replace(" ", "")
            if not answer:
                roll["bar"] = {"px": default, "read_by": "default"}
                return middle(default)
            if answer in {"fainted", "fnt", "ko"}:
                answer = "0px"
            if answer.endswith("%"):
                number = answer[:-1]
                if number.replace(".", "", 1).isdigit():
                    pixels = round(float(number) * self.bar / 100)
                else:
                    continue
            elif answer.endswith("hp"):
                if not answer[:-2].isdigit():
                    continue
                pixels = bar_pixels(int(answer[:-2]), maximum, self.bar)
            else:
                number = answer[:-2] if answer.endswith("px") else answer
                if not number.isdigit():
                    continue
                pixels = int(number)
            roll["bar"] = {"px": pixels, "read_by": "player"}
            if pixels in by_pixels:
                return middle(pixels)
            # A faint is never the nearest guess for a visible bar, and the other way round.
            pool = [option for option in by_pixels if (option == 0) == (pixels == 0)] or list(by_pixels)
            nearest = min(pool, key=lambda option: abs(option - pixels))
            if self.yes_no(f"the simulator cannot leave {pixels} px here; take {nearest} px and record the "
                           "difference?", True):
                roll["mismatch"] = f"the bar showed {pixels} px, the simulator allows {listing}"
                return middle(nearest)

    def opponent_slot(self, name: str) -> int | None:
        """The opponent's party slot of this Pokemon (the trainer's team order, as in the game's memory).
        When two members share the name (Fisherman Darian's two Magikarp), the one out now, by the
        team place the simulator keeps; None when that cannot be told."""

        team = self.setup.opponent_team if self.stage == 0 else self.setup.next_battles[self.stage - 1][1]
        slots = [index for index, member in enumerate(team)
                 if to_id(str(member.get("name") or member["species"])) == to_id(name)]
        if len(slots) == 1:
            return slots[0]
        out = [member.get("slot") for member in self.view["sides"][1]["party"]
               if member.get("active") and to_id(str(member.get("name") or member["species"])) == to_id(name)]
        return out[0] if len(out) == 1 and out[0] in slots else None

    def bar_reading(self, target: str, index: int, maximum: int, roll: dict[str, Any]) -> dict[str, Any] | None:
        """The bar script's reading for the target's `index`-th HP change this turn (0 = the first);
        None without a script, without the reading, or when it does not fit this Pokemon (logged as
        `bar_problem`, and said once: the player answers instead)."""

        if self.bars is None or self.turn_mark is None:
            return None
        name = target.partition(": ")[2].split(" (")[0]
        own = target.startswith("p1")
        slot = self.player_slot(target) if own else self.opponent_slot(name)
        problem = None
        reading = None
        if slot is None:
            problem = f"{name} is not one slot of {'your' if own else 'the opponent' + chr(39) + 's'} party in the script's reading"
        else:
            reading = self.bars.change(self.turn_mark, slot, index, "player" if own else "opponent")
            if reading is None:
                problem = "no reading from the script" if self.bars.alive() else "the bar script is not running"
            elif int(reading["maxhp"]) != maximum and not own:
                # The game's max HP differs from the simulator's (Fisherman Darian's second Magikarp:
                # 26 in the game, 30 with the simulator's IVs of 31): a sim-vs-real finding, logged. The bar's
                # pixels are what the player sees either way, so they are used.
                roll["bar_maxhp"] = int(reading["maxhp"])
                note = f"the game's {name} has {reading['maxhp']} max HP, the simulator's {maximum}"
                if note not in self.bar_problems:
                    self.bar_problems.add(note)
                    self.out(f"    ({note}: its bar's pixels are used, the difference is logged)")
            elif int(reading["maxhp"]) != maximum:
                # Our max HP differs from the simulator's: a sim-vs-real finding (or a wrong address).
                problem = f"the script's reading does not fit {name} (max HP differs)"
                roll["bar_maxhp"] = int(reading["maxhp"])
                reading = None
        if problem:
            roll["bar_problem"] = problem
            if problem not in self.bar_problems:
                self.bar_problems.add(problem)
                self.out(f"    ({problem}: answer {'it' if own else 'from the bar'} yourself)")
        return reading

    def player_slot(self, target: str) -> int | None:
        """Our Pokemon's slot in the game's party, from the script's reading of it: by species (the
        script decodes it with the exporter; the dupes clause keeps species unique), else by max HP
        when only one member has it. None when it cannot be told."""

        side, _, name = target.partition(": ")
        member = next((m for m in self.view["sides"][0]["party"] if m["name"] == name or m["species"] == name), None)
        if member is None or self.bars is None:
            return None
        party = self.bars.player_party()
        by_species = [slot for slot, entry in party.items()
                      if entry.get("species") and to_id(str(entry["species"])) == to_id(member["species"])]
        if len(by_species) == 1:
            return by_species[0]
        by_max = [slot for slot, entry in party.items() if int(entry.get("maxhp") or 0) == int(member["maxhp"])]
        return by_max[0] if len(by_max) == 1 else None

    def own_reading(self, target: str, name: str, move: str, ordered: Sequence[int], before: Sequence[str],
                    roll: dict[str, Any]) -> int | None:
        """Our Pokemon's HP after a hit, read by the script: the game shows it as numbers, so the
        exact value is what the player sees. None without a fitting reading (the player is asked)."""

        maximum = self.max_hp(target)
        reading = self.bar_reading(target, len(hp_events(before, target)), maximum, roll)
        if reading is None:
            return None
        value = int(reading["hp"])
        roll["bar"] = {"hp": value, "read_by": "script"}
        if value in ordered:
            self.out(f"    {name}'s HP after {move}: {'fainted' if value == 0 else f'{value}/{maximum}'} (read by the script)")
            return value
        nearest = min(ordered, key=lambda option: (abs(option - value), option == 0))
        roll["mismatch"] = f"the game showed {value} HP, the simulator allows {', '.join(str(v) for v in ordered)}"
        self.out(f"    the simulator cannot leave {value} HP here; it takes {nearest} (logged)")
        return nearest

    def hp_outcomes(self, choices: Mapping[str, str], decisions: Sequence[Any], target: str, seen: int,
                    depth: int = 0) -> set[int | None]:
        """Every HP the target can have after its next HP change this turn, given the decisions so far:
        the turn is stepped on to its next random check, and a critical hit or damage roll on the same
        target is followed through all its outcomes. None: no change of its HP."""

        step = self.mirror.request("step", state=self.state, choices=dict(choices), decisions=list(decisions))
        if step["status"] == "complete":
            return {hp_after(step["log"][seen:], target)}
        point = step["point"]
        same = str(point["context"].get("target", "")) == target
        options = [outcome["decision"] for outcome in point["outcomes"]]
        if same and point["kind"].endswith("damage-roll"):
            probes = self.mirror.request("probe", state=self.state, choices=dict(choices), decisions=list(decisions),
                                         options=options)["probes"]
            return {hp_after(probe["log"][seen:], target) for probe in probes}
        if same and point["kind"] == "critical-hit" and depth < 2:
            values: set[int | None] = set()
            for option in options:
                values |= self.hp_outcomes(choices, list(decisions) + [option], target, seen, depth + 1)
            return values
        current = hp_after(step["log"][seen:], target)
        if current is not None:
            return {current}
        likeliest = max(point["outcomes"], key=lambda outcome: outcome["weight"])["decision"]
        probe = self.mirror.request("probe", state=self.state, choices=dict(choices), decisions=list(decisions),
                                    options=[likeliest])["probes"][0]
        return {hp_after(probe["log"][seen:], target)}

    def infer_check(self, branch: Mapping[str, Any], choices: Mapping[str, str], decisions: Sequence[Any],
                    kind: str, context: Mapping[str, Any], outcomes: Sequence[Mapping[str, Any]]) -> tuple[Any, str] | None:
        """A hit or critical-hit check answered from what the turn showed: the target's HP after
        it (ours exact, the opponent's as its bar's pixels, both read by the script), or a knockout before
        it moved ("not seen"). An outcome counts when some outcome of the checks after it (the critical hit,
        the damage roll) leaves exactly that; if only one does, it is the answer. None: the player is asked."""

        target = str(context.get("target", ""))
        if kind not in {"accuracy-check", "critical-hit"} or not target.startswith(("p1", "p2")):
            return None
        foe = target.startswith("p2")
        seen = len(branch["log"])
        try:
            maximum = self.max_hp(target)
        except LookupError:
            return None

        def shown(value: int | None) -> int | None:
            if value is None:
                return None
            return bar_pixels(value, maximum, self.bar) if foe else value

        if foe and self.unseen_target == target:
            observed, how = 0, "the opponent fainted before it moved"
        else:
            reading = self.bar_reading(target, len(hp_events(branch["log"], target)), maximum, {})
            if reading is None:
                return None
            observed = int(reading["px"]) if foe else int(reading["hp"])
            how = "its HP bar, read by the script" if foe else "your HP, read by the script"
        fits = [outcome["decision"] for outcome in outcomes
                if observed in {shown(value) for value in
                                self.hp_outcomes(choices, list(decisions) + [outcome["decision"]], target, seen)}]
        if len(fits) == 1:
            return fits[0], how
        return None

    def max_hp(self, target: str) -> int:
        side, _, name = target.partition(": ")
        party = self.view["sides"][0 if side == "p1" else 1]["party"]
        for member in party:
            if member["name"] == name or member["species"] == name:
                return int(member["maxhp"])
        raise LookupError(f"no {target} in the battle")

    def resolve(self, branch: Mapping[str, Any], choices: Mapping[str, str], decisions: Sequence[Any]) -> tuple[Any, dict]:
        """The outcome of one random check, from the player's answer (or silently, when the turn looks
        the same whatever it is). Returns the decision and its log entry."""

        point = branch["point"]
        kind, context, outcomes = point["kind"], point["context"], point["outcomes"]
        total = float(point["totalWeight"])
        probes = self.mirror.request(
            "probe", state=self.state, choices=dict(choices), decisions=list(decisions),
            options=[outcome["decision"] for outcome in outcomes],
        )["probes"]
        seen = len(branch["log"])
        tails = [tuple(probe["log"][seen:]) for probe in probes]
        roll: dict[str, Any] = {"kind": kind, "context": context}
        likeliest = max(outcomes, key=lambda outcome: outcome["weight"])

        def finish(decision: Any) -> tuple[Any, dict]:
            outcome = next(o for o in outcomes if o["decision"] == decision)
            roll.update(decision=decision, outcome=outcome["value"], probability=outcome["weight"] / total)
            return decision, roll

        if not visibly_different(tails):
            # Nothing in this turn shows which outcome it was (a sleep counter, a roll that changes nothing,
            # a secondary effect on a Pokemon that fainted from the hit): the player is not asked.
            roll["auto"] = "not visible this turn"
            if point["type"] == "uniform-integer":
                return finish(weighted_median([(o["decision"], float(o["weight"])) for o in outcomes]))
            return finish(likeliest["decision"])
        if self.still_target is not None and not kind.endswith("damage-roll"):
            # "Did not move": of the outcomes, those after which the opponent's Pokemon still moves
            # did not happen (a flinch that did not come, no full paralysis, ...). An outcome that knocks
            # the opponent out before its turn (e.g. a critical-hit KO) is "fainted before moving",
            # not "did not move", and must not be inferred here.
            quiet = [(outcome, tail) for outcome, tail in zip(outcomes, tails)
                     if not any(line.startswith("|move|p2a:") for line in tail)
                     and (not any(line.startswith("|faint|p2a:") for line in tail) or opponent_stopped(tail))]
            if quiet and len(quiet) < len(outcomes):
                decision = weighted_median([(o["decision"], float(o["weight"])) for o, _ in quiet])
                chosen = next(tail for o, tail in quiet if o["decision"] == decision)
                others = {line for tail in tails if tail != chosen for line in readable(tail)}
                what = next((line for line in readable(chosen) if line not in others), kind.replace("-", " "))
                roll["inferred"] = "the opponent did not move"
                self.out(f"    {what} (from: it did not move)")
                return finish(decision)
        if kind.endswith("damage-roll"):
            decision = self.damage(point, tails, roll, branch["log"])
            if decision is not None:
                return finish(decision)
        source = str(context.get("source", "")).split(": ")[-1].split(" (")[0]
        target = str(context.get("target", "")).split(": ")[-1].split(" (")[0]
        move = self.name(str(context.get("move", ""))) if context.get("move") else ""
        if point["type"] == "bernoulli" and len(outcomes) == 2:
            chance = next(o["weight"] for o in outcomes if o["decision"] is True) / total
            inferred = self.infer_check(branch, choices, decisions, kind, context, outcomes)
            if inferred is not None:
                decision, how = inferred
                roll["inferred"] = how
                what = ("hit" if decision else "missed") if kind == "accuracy-check" else (
                    "a critical hit" if decision else "no critical hit")
                self.out(f"    {source}'s {move}: {what} (from {how})")
                return finish(decision)
            if kind == "critical-hit":
                question = f"Critical hit ({source}'s {move} on {target})?"
            elif kind == "accuracy-check":
                question = f"Did {source}'s {move} hit?"
            else:
                yes = tails[[o["decision"] for o in outcomes].index(True)]
                no = tails[[o["decision"] for o in outcomes].index(False)]
                only_yes = [line for line in readable(yes) if line not in readable(no)]
                only_no = [line for line in readable(no) if line not in readable(yes)]
                what = "; ".join(only_yes[:3]) or ("not: " + "; ".join(only_no[:3]))
                # A secondary effect is told by its first line ("was burned"); what follows is its consequence.
                if kind == "secondary-effect" and only_yes:
                    what = only_yes[0]
                label = kind.replace("-", " ") + (f", {move}" if move else "")
                selfhit = next((line for line in only_yes[:1] if " hurt itself in its confusion" in line), None)
                if selfhit is not None:
                    # The engine does not name the confusion check: ask it as the game shows it.
                    question = f"Did {selfhit.split(' hurt itself')[0]} hurt itself in its confusion ({chance:.0%})?"
                else:
                    question = f"Did this happen ({label}, {chance:.0%}): {what}?"
            return finish(self.yes_no(question, bool(likeliest["decision"])))
        # Any other check: the outcomes grouped by what the rest of the turn shows.
        groups: dict[tuple[str, ...], list[Mapping[str, Any]]] = {}
        for outcome, tail in zip(outcomes, tails):
            groups.setdefault(tuple(tail), []).append(outcome)
        common = set.intersection(*(set(readable(tail)) for tail in groups))
        if kind == "multihit-count":
            question = f"How many times did {source}'s {move} hit?"
        else:
            question = f"Which of these happened ({kind.replace('-', ' ')}{', ' + move if move else ''})?"
        self.out(f"    {question}")
        keys = list(groups)
        spec: dict[str, Any] = {"kind": "pick", "question": question, "options": []}
        for index, tail in enumerate(keys, start=1):
            lines = [line for line in readable(tail) if line not in common][:3]
            values = ", ".join(str(o["value"]) for o in groups[tail])
            share = sum(o["weight"] for o in groups[tail]) / total
            self.out(f"      {index}) {'; '.join(lines) or 'nothing else'}   [{values}; {share:.0%}]")
            spec["options"].append({"send": str(index), "label": "; ".join(lines) or "nothing else",
                                    "detail": f"{values}; {share:.0%}"})
        while True:
            answer = self.ask("    number: ", spec)
            if answer.isdigit() and 1 <= int(answer) <= len(keys):
                members = groups[keys[int(answer) - 1]]
                return finish(weighted_median([(o["decision"], float(o["weight"])) for o in members]))

    # -- one decision -------------------------------------------------------------

    @staticmethod
    def side_text(side: Mapping[str, Any], exact: bool) -> str:
        active = side["active"]
        if not active:
            return "-"
        hp = f"{active['hp']}/{active['maxhp']}" if exact else f"{100 * active['hp'] / active['maxhp']:.0f}%"
        if active["fainted"]:
            hp = "fainted"
        extras = [active["status"]] if active["status"] and not active["fainted"] else []
        extras += list(active.get("volatiles") or ()) if not active["fainted"] else []
        extras += [f"{stat} {stage:+d}" for stat, stage in active["boosts"].items()]
        return f"{active['species']} {hp}" + (f" ({', '.join(extras)})" if extras else "")

    def state_text(self) -> str:
        ours, theirs = self.view["sides"]
        return f"{self.side_text(ours, True)}  vs  {self.side_text(theirs, False)}"

    def decision(self) -> None:
        ours, theirs = self.view["sides"]
        snapshot = (self.state, self.view, json.loads(json.dumps(self.memory)))
        if self.bars is not None:
            self.turn_mark = self.marks.setdefault((self.stage, self.decisions), self.bars.mark())
        # The opponent's Pokemon the player saw faint before it moved ("not seen"), or not move at all
        # ("did not move"), this decision only.
        self.unseen_target: str | None = None
        self.still_target: str | None = None
        record: dict[str, Any] = {
            "type": "decision", "index": self.decisions, "stage": self.stage + 1, "turn": self.view["turn"],
            "own": self.side_text(ours, True), "opponent": self.side_text(theirs, True),
            "own_request": ours["request"], "opponent_request": theirs["request"], "time": round(time.time(), 1),
        }
        self.out("")
        what = ""
        if not ours["choices"]:
            what = "   (the trainer sends in the next Pokemon)"
        elif ours["request"] == "switch":
            what = "   (your Pokemon is down: who comes in?)"
        self.out(f"=== Turn {self.view['turn']}: {self.state_text()}{what}")
        choices: dict[str, str] = {}
        self.notes: list[str] = []
        self.publish(ai=None, advice=None)
        self.in_turn = True
        try:
            if theirs["choices"]:
                prediction = self.mirror.request("ai", state=self.state, samples=self.ai_samples, seed=1 + self.decisions)
                record["ai_prediction"] = [
                    {"label": entry["label"], "share": entry["share"]} for entry in prediction["distribution"]
                ]
                record["ai_samples"] = prediction["samples"]
                shares = ", ".join(f"{self.name(e['label'])} {e['share']:.0%}" for e in prediction["distribution"])
                basis = f"{prediction['samples']} draws" if prediction["samples"] else "the game's rule after a double knockout"
                self.out(f"  Trainer AI predicted ({basis}): {shares}")
                self.publish(ai={"samples": prediction["samples"], "actions": [
                    {"action": self.name(entry["label"]), "share": entry["share"]} for entry in prediction["distribution"]
                ]})
            if ours["choices"]:
                advised = self.advice(record)
                played = self.ask_action("You played", ours["choices"], advised)
                labels = {entry["choice"]: entry["label"] for entry in ours["choices"]}
                record.update(advised=labels[advised], played=labels[played], override=played != advised)
                if played != advised:
                    record["override_reason"] = self.ask(
                        "    Reason for not following the advice: ",
                        {"kind": "text", "free": "why you played something else (for the log)"},
                    )
                choices["p1"] = played
            if theirs["choices"]:
                trainer = self.ask_action(
                    "Trainer played", theirs["choices"], None, side="foe",
                    shares={entry["label"]: entry["share"] for entry in record["ai_prediction"]}, unseen=True,
                )
                labels = {entry["choice"]: entry["label"] for entry in theirs["choices"]}
                if trainer in {UNSEEN, STILL}:
                    # It fainted before moving, or did not move at all: which move it chose never showed and
                    # changes nothing this turn. The turn is replayed with the AI's likeliest move; the record
                    # says it was not seen, so the prediction is not scored on it.
                    still = trainer == STILL
                    trainer = self.assumed_action(theirs["choices"], record["ai_prediction"])
                    active = theirs["active"] or {}
                    target = f"p2: {active.get('name') or active.get('species')}"
                    if still:
                        self.still_target = target
                    else:
                        self.unseen_target = target
                    record.update(trainer_played=None, trainer_unseen=True, trainer_assumed=labels[trainer],
                                  trainer_predicted_share=None)
                    if still:
                        record["trainer_unseen_reason"] = "did not move"
                    self.out(f"    ({'did not move' if still else 'not seen'}; the turn is replayed with {self.name(labels[trainer])})")
                else:
                    record["trainer_played"] = labels[trainer]
                    record["trainer_predicted_share"] = next(
                        (e["share"] for e in record["ai_prediction"] if e["label"] == labels[trainer]), 0.0
                    )
                choices["p2"] = trainer
            decisions: list[Any] = []
            rolls: list[dict[str, Any]] = []
            while True:
                step = self.mirror.request("step", state=self.state, choices=choices, decisions=decisions)
                if step["status"] == "complete":
                    break
                decision, roll = self.resolve(step, choices, decisions)
                decisions.append(decision)
                rolls.append(roll)
            record["rolls"] = rolls
            if record.get("trainer_unseen"):
                self.check_unseen(record, step["log"])
            self.state, self.view = step["state"], step["view"]
            for line in readable(step["log"]):
                self.out(f"      {line}")
            record["corrections"], record["notes"] = [], self.notes
            self.publish(last=self.last_turn(record, step["log"]))
            self.confirm(record)
        except Undo:
            self.state, self.view, self.memory = snapshot
            self.out("  (turn taken back)")
            self.publish(last=None)
            return
        finally:
            self.in_turn = False
        ours, theirs = self.view["sides"]
        record["result"] = {
            "own": self.side_text(ours, True), "opponent": self.side_text(theirs, True),
            "own_fainted": [m["species"] for m in ours["party"] if m["fainted"]],
            "opponent_fainted": [m["species"] for m in theirs["party"] if m["fainted"]],
        }
        self.decisions += 1
        self.write(record)
        if "played" in record:
            self.live["overridden" if record["override"] else "followed"] += 1
            self.live["engine_overrides"] += bool((record.get("engine") or {}).get("deviated"))
        self.publish(last=self.last_turn(record, step["log"]))

    def assumed_action(self, choices: Sequence[Mapping[str, str]], prediction: Sequence[Mapping[str, Any]]) -> str:
        """For a trainer action that never showed: the likeliest predicted move (a switch would have
        been seen), else the first move it has."""

        by_label = {entry["label"]: entry["choice"] for entry in choices}
        for entry in sorted(prediction, key=lambda item: -item["share"]):
            if entry["label"] in by_label and not entry["label"].startswith("switch:"):
                return by_label[entry["label"]]
        moves = [entry["choice"] for entry in choices if not entry["label"].startswith("switch:")]
        return (moves or [choices[0]["choice"]])[0]

    def check_unseen(self, record: dict[str, Any], log: Sequence[str]) -> None:
        """"Not seen" means the trainer's Pokemon fainted before it moved, "did not move" that it did not
        move at all. Says so when the replayed turn disagrees (it moved, or did not faint), so the
        player can undo the turn."""

        moved = any(line.startswith("|move|p2a:") for line in log)
        fainted = any(line.startswith("|faint|p2a:") for line in log)
        if record.get("trainer_unseen_reason") == "did not move":
            if moved or (fainted and not opponent_stopped(log)):
                problem = ("in the simulator the trainer's Pokemon moved this turn" if moved
                           else "in the simulator the trainer's Pokemon fainted before moving")
                record["unseen_conflict"] = problem
                self.out(f"    ({problem}: if the game showed otherwise, undo the turn and enter what happened)")
            return
        if moved or not fainted:
            problem = ("in the simulator the trainer's Pokemon moved this turn" if moved
                       else "in the simulator the trainer's Pokemon did not faint")
            record["unseen_conflict"] = problem
            self.out(f"    ({problem}: if the game showed otherwise, undo the turn and enter what happened)")

    def last_turn(self, record: Mapping[str, Any], log: Sequence[str]) -> dict[str, Any]:
        """The turn just played, for the page: both actions, every random check with its chance, the
        corrections."""

        return {
            "turn": record["turn"],
            "played": self.name(record["played"]) if "played" in record else None,
            "advised": self.name(record["advised"]) if "advised" in record else None,
            "override": record.get("override", False), "reason": record.get("override_reason"),
            "trainer": (("did not move" if record.get("trainer_unseen_reason") == "did not move"
                         else "not seen (fainted before moving)") if record.get("trainer_unseen")
                        else self.name(record["trainer_played"])) if "trainer_played" in record else None,
            "trainer_share": record.get("trainer_predicted_share"),
            "events": [
                {"text": roll_text(roll, self.name), "probability": roll.get("probability"),
                 "seen": "auto" not in roll, "damage": str(roll.get("kind", "")).endswith("damage-roll")}
                for roll in record.get("rolls", ())
            ],
            "lines": readable(log),
            "corrections": len(record.get("corrections", ())),
        }

    def bar_check(self, record: dict[str, Any]) -> None:
        """After the turn: the opponent's bar as the script reads it next to the mirror's, logged as
        `bar_check` (with the exact HP, for the log only). A different pixel count is said, in pixels."""

        if self.bars is None or not self.bars.alive():
            return
        active = self.view["sides"][1]["active"]
        if not active:
            return
        slot = self.opponent_slot(active["species"])
        reading = self.bars.latest(slot) if slot is not None else None
        if reading is None or int(reading["maxhp"]) != int(active["maxhp"]):
            return
        mirror_px = 0 if active["fainted"] else bar_pixels(int(active["hp"]), int(active["maxhp"]), self.bar)
        record["bar_check"] = {
            "slot": slot, "species": active["species"], "game_px": int(reading["px"]), "mirror_px": mirror_px,
            "true_hp": int(reading["hp"]), "mirror_hp": 0 if active["fainted"] else int(active["hp"]),
            "maxhp": int(active["maxhp"]),
        }
        if int(reading["px"]) != mirror_px:
            self.out(f"    the bar shows {reading['px']}/{self.bar} px, the mirror has {mirror_px} px: "
                     f"correct it with 'foe hp {reading['px']}px' if the game agrees")

    def confirm(self, record: dict[str, Any]) -> None:
        """Show the state reached; the player confirms it or corrects it to what the game shows."""

        self.bar_check(record)
        while True:
            self.out(f"  -> {self.state_text()}")
            answer = self.ask("  Same as the game? [Enter = yes | undo | ? = how to correct it]: ", {
                "kind": "confirm", "state": self.state_text(), "free": "a correction, e.g. hp 31 / foe hp 31px / foe status par",
                "options": [{"send": "", "label": "Same as the game", "default": True}, {"send": "undo", "label": "Undo the turn"}],
            })
            if not answer:
                return
            if answer == "?":
                self.out("    hp 31 / foe hp 31px / foe hp 45%  the active Pokemon's HP; the foe's as its bar in pixels "
                         f"(of {self.bar}) or percent (not zero: undo and replay a knockout)")
                self.out("    status par / foe status none     its status: slp psn tox brn par frz none")
                self.out("    sleep 1 / foe sleep 2            turns the sleeper still sleeps (1 = wakes on its next move)")
                self.out("    note <text>                      a remark for the log, e.g. something the simulator does not model")
                continue
            words = answer.split()
            if words[0].lower() == "undo":
                raise Undo()
            if words[0].lower() == "note":
                record["notes"].append(answer[len(words[0]):].strip())
                continue
            side = "p1"
            if words[0].lower() in {"foe", "opp", "opponent"}:
                side, words = "p2", words[1:]
            if len(words) != 2:
                self.out("    not understood")
                continue
            field, value = words[0].lower(), words[1]
            edit: dict[str, Any] = {"side": side}
            if field == "hp":
                pixels = value.lower().endswith("px")
                number = value[:-2] if pixels else value.rstrip("%")
                if not number.replace(".", "", 1).isdigit():
                    self.out("    not a number")
                    continue
                active = self.view["sides"][0 if side == "p1" else 1]["active"]
                if pixels:
                    edit["hp"] = hp_for_pixels(min(int(float(number)), self.bar), int(active["maxhp"]), self.bar)
                elif value.endswith("%"):
                    edit["hp"] = round(float(number) * active["maxhp"] / 100)
                else:
                    edit["hp"] = int(float(number))
            elif field == "status":
                edit["status"] = value
            elif field == "sleep" and value.isdigit():
                edit["sleepTurns"] = int(value)
            else:
                self.out("    not understood")
                continue
            before = self.state_text()
            try:
                patched = self.mirror.request("patch", state=self.state, edits=[edit])
            except ExecutorError as error:
                self.out("    " + str(error).splitlines()[0])
                continue
            self.state, self.view = patched["state"], patched["view"]
            record["corrections"].append({"edit": edit, "simulator": before, "game": self.state_text()})
            self.publish()

    def write(self, record: Mapping[str, Any]) -> None:
        with self.log_file.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
        self.state_file.write_text(json.dumps({
            "stage": self.stage, "state": self.state, "memory": self.memory, "decisions": self.decisions,
        }), encoding="utf-8")

    # -- the fight ----------------------------------------------------------------

    def run(self) -> dict[str, Any]:
        self.out(f"{self.result.get('label', self.folder.name)}: lead {self.plan.lead or self.setup.player_species[0]}; "
                 f"online engine {'on' if self.engine else 'off'}")
        while True:
            if self.view["ended"]:
                won = self.view["winner"] == "Player"
                if won and self.stage + 1 < self.stages:
                    carryover = self.mirror.request("carryover", state=self.state)["carryover"]
                    self.stage += 1
                    self.memory = {"stage": self.stage}
                    started = self.mirror.request(
                        "start", setup=self.setup_json, lead=self.plan.lead, stage=self.stage, carryover=carryover,
                    )
                    self.state, self.view = started["state"], started["view"]
                    self.out(f"\n--- next battle of the gauntlet: {self.setup.next_battles[self.stage - 1][0]} ---")
                    self.publish(ai=None, advice=None, last=None)
                    continue
                break
            self.decision()
        ours = self.view["sides"][0]
        deaths = [member["species"] for member in ours["party"] if member["fainted"]]
        outcome = {
            "type": "result", "won": self.view["winner"] == "Player", "deaths": deaths, "turns": self.view["turn"],
            "decisions": self.decisions, "time": round(time.time(), 1),
        }
        score = self.result["reports"][1]["score"]
        outcome["predicted"] = {
            "win_rate": score["win_rate"], "deathless": self.result.get("final_deathless"),
            "mean_deaths": score["mean_player_fainted"], "death_histogram": score["death_histogram"],
        }
        self.write(outcome)
        self.publish(ai=None, advice=None, result={key: outcome[key] for key in ("won", "deaths", "turns", "decisions")})
        self.out("")
        self.out(f"Result: {'won' if outcome['won'] else 'LOST'}, deaths: {', '.join(deaths) or 'none'}.")
        self.out(f"Predicted by the plan alone: win {score['win_rate']:.1%}, no death "
                 f"{(self.result.get('final_deathless') or 0.0):.1%}, deaths per battle {score['mean_player_fainted']:.2f}.")
        return outcome


def bar_reader_for(folder: Path, mode: str = "auto") -> tuple[BarReader | None, str]:
    """The bar reader for a fight folder of a real run (`real.json`; the run folder is its parent),
    with the Lua script written into the run folder (with the run's `run.json` settings), and
    a line saying how to start it. `mode` "off", or a folder that is not a real run's: None."""

    folder = Path(folder)
    if mode == "off":
        return None, "Bar reader: off (you read the opponent's HP bar)."
    run = run_folder_of(folder)
    if run is None:
        return None, "Bar reader: off (not a real run's fight folder)."
    script = write_script(run, load_settings(run))
    reader = BarReader(run)
    state = "running" if reader.alive() else "not running yet"
    return reader, (f"Bar reader: load {script} in mGBA (Tools > Scripting > File > Load script) to have the "
                    f"opponent's HP bar read for you; it is {state}. Without it you read the bar yourself.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fight-folder", type=Path, required=True,
                        help="a planned fight: results.json, plan.json (and real.json)")
    parser.add_argument("--engine", choices=("auto", "on", "off"), default="auto",
                        help="the online engine on top of the plan (auto: as the planner's gate decided for this fight)")
    parser.add_argument("--exact-risk", action="store_true",
                        help="with the engine: also the exact chance that each of our Pokemon faints this turn")
    parser.add_argument("--ai-samples", type=int, default=200, help="draws of the trainer AI's choice per decision")
    parser.add_argument("--resume", action="store_true", help="continue the fight from mirror-state.json")
    parser.add_argument("--restart", action="store_true",
                        help="start the fight over; the earlier log is kept under a dated name")
    parser.add_argument("--bars", choices=("auto", "off"), default="auto",
                        help="read the opponent's HP bar with the mGBA script (auto: in a real run's folder)")
    arguments = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    folder = arguments.fight_folder
    log = folder / "mirror-log.jsonl"
    if log.exists() and not arguments.resume:
        if not arguments.restart:
            parser.error(f"{log} exists: --resume continues that fight, --restart starts over (the log is kept)")
        keep_old_logs(folder)
    if arguments.resume and not (folder / "mirror-state.json").exists():
        parser.error(f"{folder / 'mirror-state.json'} does not exist: nothing to resume")
    try:
        bars, message = bar_reader_for(folder, arguments.bars)
        load_settings(run_folder_of(folder))
    except SettingsError as error:
        parser.error(str(error))
    print(message)
    with MirrorSession(folder, engine=arguments.engine, exact_risk=arguments.exact_risk,
                       ai_samples=arguments.ai_samples, resume=arguments.resume, bars=bars) as session:
        try:
            session.run()
        except (KeyboardInterrupt, EOFError):
            print("\nstopped; --resume continues from the last confirmed turn")


if __name__ == "__main__":
    main()
