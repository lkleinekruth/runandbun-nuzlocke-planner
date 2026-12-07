"""The settings of one real playthrough: `<run>/run.json`.

The real-run tools read what is specific to one game, ROM and campaign from here instead of their
code: the planner on the real box (`team_composition/run_real_fight.py`, `real_box.py`), the fight
app and its run overview (`team_composition/real_run_app.py`), the battle mirror
(`run_battle_mirror.py`) and the mGBA script (`runbun_battle_hp.lua`, filled in by
`bar_reader.write_script`). Every key is optional: a missing file or key takes the default, and the
defaults are this project's run (Pokemon Run & Bun in mGBA, the campaign data through Brawly). The
fight app writes the file with the defaults when the run folder has none; edit it there.

    {
      "campaign": "value_estimator/progression_to_brawly.json",
      "format": "gen8runbun@@@Run and Bun Base PP",
      "level_caps": {},
      "played_after": {},
      "spend_threshold": 0.95,
      "opponent_ivs": {"23": {"Mankey": {"hp": 0, "def": 0, "spa": 0, "spd": 0}}},
      "resource_after": {"R023": 10},
      "port": 8765,
      "emulator": {
        "player_party": "0x02023A98",
        "opponent_party_offset": 600,
        "party_slot_size": 100,
        "level_offset": 84,
        "hp_offset": 86,
        "max_hp_offset": 88,
        "hp_bar_pixels": 48,
        "exporter_functions": {"box": "printPartyStatus", "encounters": "getEncounters",
                               "hidden_powers": "getHiddens"}
      }
    }

- `campaign`: the progression file (fights in order, level caps, what becomes obtainable after which
  fight), relative to the repository or absolute. The game's other data (learnsets, abilities, the
  trainers' teams) is not a setting: it belongs to the game the simulator models.
- `format`: the Showdown format of the run's battles (the Run & Bun mod with base PP).
- `level_caps`: fight number -> level cap, where the run's caps differ from the campaign data's.
- `played_after`: optional fight -> the fight it is played after (`{"18": 20}`: Camper Gavi after
  the Museum). Without an entry it is read from the fights the run has won.
- `spend_threshold`: the spending rule of the run overview: a fight whose plan without spending
  wins without a death in fewer than this share of its battles, and whose bag holds something to spend,
  is planned again with spending allowed.
- `opponent_ivs`: fight number -> opponent Pokemon -> its IVs, where the game's differ from the 31 in
  every stat that the simulator gives every opponent (Run & Bun's damage calculator lists three up
  to Brawly). A Pokemon is named by its species, "Magikarp 2" for the second of two; a stat not named
  keeps 31. Applied when a fight is planned (`real_box.real_unit`), so the plan, its evaluation and the
  fight app all play the opponent with these IVs.
- `resource_after`: resource id -> `available_after_fight`, where the real game unlocks a campaign
  resource after a different fight than the frozen campaign data says (`R023`, the Route 106
  Heart Scale, is available after fight 10 rather than fight 9). Applied in `real_box.fight_checkpoint`,
  so the reminders card, the overview's bag and the planner all agree while the campaign file stays frozen.
- `port`: the fight app's local port (`--port` overrides it).
- `emulator`: where the game keeps the parties (Gen 3 party structures: level 1 byte, HP and max HP
  2 bytes each), how many pixels the opponent's HP bar has, and the names of the community
  exporter's global functions the script calls to export the box. Addresses may be numbers or
  "0x..." strings.

Only the standard library: the mirror (this package) and the planner's side both read it.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
import json
from pathlib import Path
import re
from typing import Any, Mapping

FILE = "run.json"
REPOSITORY = Path(__file__).resolve().parents[1]
DEFAULT_CAMPAIGN = "value_estimator/progression_to_brawly.json"
# The Run & Bun mod (`gen8runbun`) with its base-PP rule; `real_box.REAL_FORMAT` is the same.
DEFAULT_FORMAT = "gen8runbun@@@Run and Bun Base PP"
DEFAULT_PORT = 8765
# plan the may-spend variant below this share of battles won without a death (the engine gate's 95%).
DEFAULT_SPEND_THRESHOLD = 0.95
EXPORTER_KEYS = ("box", "encounters", "hidden_powers")
STATS = ("hp", "atk", "def", "spa", "spd", "spe")
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class SettingsError(ValueError):
    """`run.json` says something the tools cannot use."""


@dataclass(frozen=True)
class Emulator:
    """The game's memory as the mGBA script reads it, and the exporter it calls."""

    # The player's party: the address the Run & Bun exporter reads (github.com/luisvega23/pokemon-run-bun-exporter).
    player_party: int = 0x02023A98
    # The opponent's party follows the player's six Pokemon, as in Emerald (gEnemyParty after gPlayerParty).
    opponent_party_offset: int = 600
    party_slot_size: int = 100
    level_offset: int = 84
    hp_offset: int = 86
    max_hp_offset: int = 88
    # Gen 3's HP bar: 6 tiles of 8 pixels (pret/pokeemerald, src/battle_interface.c).
    hp_bar_pixels: int = 48
    exporter_functions: tuple[tuple[str, str], ...] = (
        ("box", "printPartyStatus"), ("encounters", "getEncounters"), ("hidden_powers", "getHiddens"),
    )

    @property
    def opponent_party(self) -> int:
        return self.player_party + self.opponent_party_offset

    def exporter(self, key: str) -> str:
        return dict(self.exporter_functions)[key]

    def to_json(self) -> dict[str, Any]:
        return {
            "player_party": f"0x{self.player_party:08X}", "opponent_party_offset": self.opponent_party_offset,
            "party_slot_size": self.party_slot_size, "level_offset": self.level_offset,
            "hp_offset": self.hp_offset, "max_hp_offset": self.max_hp_offset, "hp_bar_pixels": self.hp_bar_pixels,
            "exporter_functions": dict(self.exporter_functions),
        }


@dataclass(frozen=True)
class RunSettings:
    campaign: str = DEFAULT_CAMPAIGN
    format: str = DEFAULT_FORMAT
    level_caps: Mapping[int, int] = field(default_factory=dict)
    played_after: Mapping[int, int] = field(default_factory=dict)
    spend_threshold: float = DEFAULT_SPEND_THRESHOLD
    # Fight number -> opponent ("Mankey", "Magikarp 2") -> stat -> IV.
    opponent_ivs: Mapping[int, Mapping[str, Mapping[str, int]]] = field(default_factory=dict)
    # Resource id -> available_after_fight override over the frozen campaign data.
    resource_after: Mapping[str, int] = field(default_factory=dict)
    port: int = DEFAULT_PORT
    emulator: Emulator = Emulator()
    # Where they were read from (None: the defaults, no file).
    source: Path | None = None

    @property
    def campaign_path(self) -> Path:
        path = Path(self.campaign)
        return path if path.is_absolute() else REPOSITORY / path

    def to_json(self) -> dict[str, Any]:
        return {
            "campaign": self.campaign, "format": self.format,
            "level_caps": {str(key): value for key, value in sorted(self.level_caps.items())},
            "played_after": {str(key): value for key, value in sorted(self.played_after.items())},
            "spend_threshold": self.spend_threshold,
            "opponent_ivs": {str(key): {name: dict(ivs) for name, ivs in value.items()}
                             for key, value in sorted(self.opponent_ivs.items())},
            "resource_after": {str(key): int(value) for key, value in sorted(self.resource_after.items())},
            "port": self.port, "emulator": self.emulator.to_json(),
        }


def _integer(value: Any, where: str, minimum: int = 0) -> int:
    if isinstance(value, str) and re.fullmatch(r"\s*0[xX][0-9A-Fa-f]+\s*", value):
        number = int(value, 16)
    elif isinstance(value, int) and not isinstance(value, bool):
        number = value
    elif isinstance(value, str) and value.strip().isdigit():
        number = int(value)
    else:
        raise SettingsError(f"{where}: {value!r} is not a whole number (or a \"0x...\" address)")
    if number < minimum:
        raise SettingsError(f"{where}: {number} is below {minimum}")
    return number


def _fights(value: Any, where: str) -> dict[int, int]:
    if not isinstance(value, Mapping):
        raise SettingsError(f"{where}: expected an object of fight number -> number, e.g. {{\"18\": 21}}")
    return {_integer(key, f"{where} key", 1): _integer(number, f"{where}[{key}]", 1) for key, number in value.items()}


def _opponent_ivs(value: Any, where: str) -> dict[int, dict[str, dict[str, int]]]:
    example = '{"23": {"Mankey": {"hp": 0, "def": 0, "spa": 0, "spd": 0}}}'
    if not isinstance(value, Mapping):
        raise SettingsError(f"{where}: expected fight number -> Pokemon -> IVs, e.g. {example}")
    result: dict[int, dict[str, dict[str, int]]] = {}
    for fight, members in value.items():
        number = _integer(fight, f"{where} key", 1)
        if not isinstance(members, Mapping) or not members:
            raise SettingsError(f"{where}[{fight}]: expected Pokemon -> IVs, e.g. {example}")
        result[number] = {}
        for name, ivs in members.items():
            if not isinstance(name, str) or not name.strip():
                raise SettingsError(f"{where}[{fight}]: {name!r} is not a Pokemon's name")
            if not isinstance(ivs, Mapping) or not ivs:
                raise SettingsError(f"{where}[{fight}][{name}]: expected stat -> IV, e.g. {{\"hp\": 0}}")
            unknown = sorted(set(ivs) - set(STATS))
            if unknown:
                raise SettingsError(f"{where}[{fight}][{name}]: unknown stat(s) {', '.join(unknown)} "
                                    f"(the stats: {', '.join(STATS)})")
            checked = {stat: _integer(iv, f"{where}[{fight}][{name}].{stat}") for stat, iv in ivs.items()}
            if any(iv > 31 for iv in checked.values()):
                raise SettingsError(f"{where}[{fight}][{name}]: an IV is at most 31")
            result[number][name.strip()] = checked
    return result


def _resource_after(value: Any, where: str) -> dict[str, int]:
    if not isinstance(value, Mapping):
        raise SettingsError(f'{where}: expected an object of resource id -> fight number, e.g. {{"R023": 10}}')
    result: dict[str, int] = {}
    for key, fight in value.items():
        if not isinstance(key, str) or not key.strip():
            raise SettingsError(f"{where}: {key!r} is not a resource id")
        result[key.strip()] = _integer(fight, f"{where}[{key}]", 0)
    return result


def from_json(data: Mapping[str, Any], where: str = FILE) -> RunSettings:
    """The settings in `data` over the defaults; an unknown key or a wrong value is an error naming it."""

    if not isinstance(data, Mapping):
        raise SettingsError(f"{where}: expected a JSON object")
    known = {"campaign", "format", "level_caps", "played_after", "spend_threshold", "opponent_ivs",
             "resource_after", "port", "emulator", "about"}
    unknown = sorted(set(data) - known)
    if unknown:
        raise SettingsError(f"{where}: unknown key(s) {', '.join(unknown)} (known: {', '.join(sorted(known))})")
    fields: dict[str, Any] = {}
    for key in ("campaign", "format"):
        if key in data:
            if not isinstance(data[key], str) or not data[key].strip():
                raise SettingsError(f"{where}: {key} must be a non-empty string")
            fields[key] = data[key].strip()
    for key in ("level_caps", "played_after"):
        if key in data:
            fields[key] = _fights(data[key], f"{where}: {key}")
    if "spend_threshold" in data:
        value = data["spend_threshold"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
            raise SettingsError(f"{where}: spend_threshold must be a share between 0 and 1, not {value!r}")
        fields["spend_threshold"] = float(value)
    if "opponent_ivs" in data:
        fields["opponent_ivs"] = _opponent_ivs(data["opponent_ivs"], f"{where}: opponent_ivs")
    if "resource_after" in data:
        fields["resource_after"] = _resource_after(data["resource_after"], f"{where}: resource_after")
    if "port" in data:
        fields["port"] = _integer(data["port"], f"{where}: port", 1)
        if fields["port"] > 65535:
            raise SettingsError(f"{where}: port {fields['port']} is above 65535")
    if "emulator" in data:
        fields["emulator"] = _emulator(data["emulator"], f"{where}: emulator")
    return RunSettings(**fields)


def _emulator(data: Any, where: str) -> Emulator:
    if not isinstance(data, Mapping):
        raise SettingsError(f"{where}: expected a JSON object")
    numbers = ("player_party", "opponent_party_offset", "party_slot_size", "level_offset", "hp_offset",
               "max_hp_offset", "hp_bar_pixels")
    unknown = sorted(set(data) - set(numbers) - {"exporter_functions"})
    if unknown:
        raise SettingsError(f"{where}: unknown key(s) {', '.join(unknown)}")
    fields: dict[str, Any] = {key: _integer(data[key], f"{where}.{key}") for key in numbers if key in data}
    if fields.get("party_slot_size", 1) < 1 or fields.get("hp_bar_pixels", 1) < 1:
        raise SettingsError(f"{where}: party_slot_size and hp_bar_pixels must be at least 1")
    if "exporter_functions" in data:
        functions = data["exporter_functions"]
        if not isinstance(functions, Mapping):
            raise SettingsError(f"{where}.exporter_functions: expected an object with {', '.join(EXPORTER_KEYS)}")
        extra = sorted(set(functions) - set(EXPORTER_KEYS))
        if extra:
            raise SettingsError(f"{where}.exporter_functions: unknown key(s) {', '.join(extra)}")
        merged = dict(Emulator().exporter_functions) | dict(functions)
        for key, name in merged.items():
            if not isinstance(name, str) or not _NAME.match(name):
                raise SettingsError(f"{where}.exporter_functions.{key}: {name!r} is not a Lua function name")
        fields["exporter_functions"] = tuple((key, merged[key]) for key in EXPORTER_KEYS)
    emulator = Emulator(**fields)
    widest = max(emulator.level_offset + 1, emulator.hp_offset + 2, emulator.max_hp_offset + 2)
    if widest > emulator.party_slot_size:
        raise SettingsError(f"{where}: the level and HP offsets reach past party_slot_size ({emulator.party_slot_size})")
    return emulator


def load_settings(run: Path | None) -> RunSettings:
    """`<run>/run.json` over the defaults; the defaults when there is no run folder or no file."""

    if run is None:
        return RunSettings()
    path = Path(run) / FILE
    if not path.exists():
        return RunSettings()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SettingsError(f"{path} is not valid JSON: {error}") from None
    return replace(from_json(data, str(path)), source=path)


ABOUT = ("Settings of this real run; battle_solver/run_settings.py says what each key does. A missing key takes "
         "its default (Pokemon Run & Bun in mGBA, the campaign data through Brawly).")


def ensure_settings(run: Path) -> RunSettings:
    """The run's settings, writing `<run>/run.json` with the defaults first if it has none."""

    path = Path(run) / FILE
    if not path.exists():
        path.write_text(json.dumps({"about": ABOUT, **RunSettings().to_json()}, indent=1) + "\n", encoding="utf-8")
    return load_settings(run)


def run_folder_of(fight_folder: Path) -> Path | None:
    """The run folder of a real run's fight folder (one with `real.json`): its parent; None otherwise."""

    folder = Path(fight_folder)
    return folder.parent if (folder / "real.json").exists() else None
