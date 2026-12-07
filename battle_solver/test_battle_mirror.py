from __future__ import annotations

import json
from pathlib import Path
import random
import re
import tempfile
import unittest

from dataclasses import replace

from battle_solver.fight_planner import FightPlan
from battle_solver.bar_reader import (
    BAR_PIXELS, TEMPLATE, BarReader, bar_pixels, hp_for_pixels, script_constants, write_script,
)
from battle_solver.run_battle_mirror import (
    hit_source,
    MirrorProcess, MirrorSession, bar_reader_for, hp_after, hp_events, readable, visibly_different, weighted_median,
)
from battle_solver.run_settings import (
    Emulator, RunSettings, SettingsError, ensure_settings, from_json, load_settings,
)
from battle_solver.test_fight_planner import SETUP

PLAN = FightPlan(lead="Yanmega", rules={"fallback": "damage"})


def fight_folder(root: Path) -> Path:
    """A planned fight's folder as the mirror reads it, without planning anything."""

    folder = root / "fight"
    folder.mkdir()
    score = {"win_rate": 0.9, "mean_player_fainted": 0.5, "death_histogram": {"0": 6, "1": 4}}
    (folder / "results.json").write_text(json.dumps({
        "label": "Leader Brawly (test)", "final_setup": SETUP.to_json(), "final_deathless": 0.6,
        "reports": [{}, {"score": score}],
    }), encoding="utf-8")
    (folder / "plan.json").write_text(json.dumps(PLAN.to_json()), encoding="utf-8")
    return folder


class Player:
    """Scripted answers: the advised action, the trainer's action drawn from the mirror's own
    prediction, a random possible HP after each hit, the default everywhere else."""

    def __init__(self, seed: int = 3, stop_after: int | None = None) -> None:
        self.random = random.Random(seed)
        self.session: MirrorSession | None = None
        self.prediction: list[dict] = []
        self.prompts: list[str] = []
        self.stop_after = stop_after
        self.trainer_turns = 0
        self.answers: dict[str, list[str]] = {}

    def attach(self, session: MirrorSession) -> None:
        self.session = session
        request = session.mirror.request

        def wrapped(command, **payload):
            response = request(command, **payload)
            if command == "ai":
                self.prediction = response["distribution"]
            return response

        session.mirror.request = wrapped

    def __call__(self, prompt: str) -> str:
        self.prompts.append(prompt)
        for needle, queue in self.answers.items():
            if needle in prompt and queue:
                return queue.pop(0)
        if "Trainer played" in prompt:
            if self.stop_after is not None and self.trainer_turns >= self.stop_after:
                raise KeyboardInterrupt
            self.trainer_turns += 1
            label = self.random.choices(
                [entry["label"] for entry in self.prediction], weights=[entry["share"] for entry in self.prediction],
            )[0]
            return "s " + label.split(":")[1] if label.startswith("switch:") else label
        possible = re.search(r"\(possible: ([^)]*)\)", prompt)
        if possible and "Enter" not in prompt:
            return self.random.choice(possible.group(1).split(", "))
        if prompt.strip().startswith("number"):
            return "1"
        return ""


class TextTests(unittest.TestCase):
    LOG = [
        "|", "|t:|1794395698", "|move|p2a: Machop|Karate Chop|p1a: Mudkip (real-1)", "|-crit|p1a: Mudkip (real-1)",
        "|split|p1", "|-damage|p1a: Mudkip (real-1)|21/52", "|-damage|p1a: Mudkip (real-1)|41/100",
        "|move|p1a: Mudkip (real-1)|Water Gun|p2a: Machop", "|split|p2", "|-damage|p2a: Machop|0 fnt",
        "|-damage|p2a: Machop|0 fnt", "|faint|p2a: Machop", "|", "|upkeep",
    ]

    def test_a_turn_reads_as_sentences_with_exact_hp_once(self):
        self.assertEqual(readable(self.LOG), [
            "the foe's Machop used Karate Chop", "a critical hit", "Mudkip: 21/52 HP", "Mudkip used Water Gun",
            "the foe's Machop: fainted", "the foe's Machop fainted",
        ])

    def test_statuses_and_confusion_read_as_the_game_says_them(self):
        # no protocol names ("-start ... confusion", "now has brn", "4/21 brn HP (brn)").
        log = ["|move|p2a: Rookidee|Swagger|p1a: Finneon (real-2)", "|-start|p1a: Finneon (real-2)|confusion",
               "|-activate|p1a: Finneon (real-2)|confusion", "|split|p1",
               "|-damage|p1a: Finneon (real-2)|23/37|[from] confusion", "|-damage|p1a: Finneon (real-2)|63/100|[from] confusion",
               "|-status|p2a: Mudkip|brn", "|split|p2", "|-damage|p2a: Mudkip|4/21 brn|[from] brn",
               "|-damage|p2a: Mudkip|20/100 brn|[from] brn", "|cant|p2a: Mudkip|par", "|-end|p1a: Finneon (real-2)|confusion"]
        self.assertEqual(readable(log), [
            "the foe's Rookidee used Swagger", "Finneon became confused", "Finneon is confused",
            "Finneon hurt itself in its confusion (23/37 HP)", "the foe's Mudkip was burned",
            "the foe's Mudkip was hurt by its burn (4/21 HP)", "the foe's Mudkip is fully paralysed",
            "Finneon snapped out of its confusion",
        ])
        # The damage roll of a confusion self-hit has no move: its HP reading names the confusion.
        self.assertEqual(hit_source(log, "p1: Finneon (real-2)"), "its confusion")
        self.assertEqual(hit_source(log, "p2: Mudkip"), "its burn")

    def test_hp_after_the_next_hit_on_the_target(self):
        self.assertEqual(hp_after(self.LOG, "p1: Mudkip (real-1)"), 21)
        self.assertEqual(hp_after(self.LOG, "p2: Machop"), 0)
        self.assertIsNone(hp_after(self.LOG[:3], "p1: Mudkip (real-1)"))

    def test_outcomes_that_look_the_same_are_not_asked(self):
        # a burn chance rolled on a Pokemon the hit knocked out differs only in unseen lines.
        fainted = ["|move|p1a: Chimchar|Ember|p2a: Rookidee", "|split|p2", "|-damage|p2a: Rookidee|0 fnt",
                   "|-damage|p2a: Rookidee|0 fnt", "|faint|p2a: Rookidee"]
        self.assertFalse(visibly_different([fainted + ["|debug|burn rolled"], fainted]))
        burned = fainted[:2] + ["|-damage|p2a: Rookidee|8/22", "|-damage|p2a: Rookidee|37/100", "|-status|p2a: Rookidee|brn"]
        self.assertTrue(visibly_different([burned, burned[:-1]]))

    def test_weighted_median(self):
        self.assertEqual(weighted_median([(1, 1.0), (2, 1.0), (3, 2.0)]), 2)
        self.assertEqual(weighted_median([("a", 3.0), ("b", 1.0)]), "a")


class OpponentIvTests(unittest.TestCase):
    """`run.json`'s opponent_ivs: read, checked, and put on the right member."""

    def test_the_settings_read_and_check_them(self):
        settings = from_json({"opponent_ivs": {"23": {"Mankey": {"hp": 0, "def": 0, "spa": 0, "spd": 0}}}})
        self.assertEqual(settings.opponent_ivs, {23: {"Mankey": {"hp": 0, "def": 0, "spa": 0, "spd": 0}}})
        self.assertEqual(from_json(settings.to_json()).opponent_ivs, settings.opponent_ivs)
        for wrong in ({"23": {"Mankey": {"speed": 0}}}, {"23": {"Mankey": {"hp": 32}}}, {"23": []}, {"x": {}}):
            with self.assertRaises(SettingsError):
                from_json({"opponent_ivs": wrong})

    def test_the_named_member_gets_them_and_a_wrong_name_is_an_error(self):
        from team_composition.real_box import BoxError, with_opponent_ivs

        team = [{"species": "Magikarp", "moves": ["Bounce"]}, {"species": "Magikarp", "moves": ["Flail"]}]
        notes: list[str] = []
        out = with_opponent_ivs(team, {"Magikarp 2": {"hp": 0, "def": 0, "spd": 0}}, 7, notes)
        self.assertNotIn("ivs", out[0])
        self.assertEqual(out[1]["ivs"], {"hp": 0, "atk": 31, "def": 0, "spa": 31, "spd": 0, "spe": 31})
        self.assertIn("Magikarp 2", notes[0])
        self.assertNotIn("ivs", team[1])  # the team it was given stays as it was
        for wrong in ({"Magikarp": {"hp": 0}}, {"Magikarp 3": {"hp": 0}}, {"Mankey": {"hp": 0}}):
            with self.assertRaises(BoxError):
                with_opponent_ivs(team, wrong, 7, [])


class ResourceAfterTests(unittest.TestCase):
    """`run.json`'s resource_after: read, checked, and applied in fight_checkpoint."""

    def test_the_settings_read_and_check_it(self):
        settings = from_json({"resource_after": {"R023": 10}})
        self.assertEqual(settings.resource_after, {"R023": 10})
        self.assertEqual(from_json(settings.to_json()).resource_after, {"R023": 10})
        for wrong in (["R023"], {"": 10}, {"R023": -1}, {"R023": True}, {"R023": "ten"}):
            with self.assertRaises(SettingsError):
                from_json({"resource_after": wrong})

    def test_fight_checkpoint_moves_a_resource_to_a_later_fight(self):
        from team_composition.real_box import BoxError, Resources, fight_checkpoint, run_resources
        from value_estimator.legal_team_sampler import LegalTeamSampler

        sampler = LegalTeamSampler()
        settings = from_json({"resource_after": {"R023": 10}})
        f10, _ = fight_checkpoint(sampler, 10, settings)
        f11, _ = fight_checkpoint(sampler, 11, settings)
        self.assertNotIn("R023", {r["id"] for r in f10.resources})
        self.assertIn("R023", {r["id"] for r in f11.resources})
        bag10, _ = run_resources(sampler, f10, Resources(), None)
        bag11, _ = run_resources(sampler, f11, Resources(), None)
        self.assertEqual((bag10.heart_scales, bag11.heart_scales), (1, 2))
        with self.assertRaises(BoxError):
            fight_checkpoint(sampler, 10, from_json({"resource_after": {"R999": 10}}))


class BarTests(unittest.TestCase):
    """The opponent's HP bar: pixels as Emerald draws them, and the script's readings."""

    def test_pixels_follow_the_games_formula(self):
        # pret/pokeemerald CalcBarFilledPixels: floor(HP x 48 / max HP), at least 1 while alive.
        self.assertEqual([bar_pixels(hp, 100) for hp in (20, 21, 52, 53, 100)], [9, 10, 24, 25, 48])
        self.assertEqual((bar_pixels(1, 200), bar_pixels(0, 21)), (1, 0))
        # Up to 48 max HP every HP point is at least one pixel: the bar shows the exact HP.
        for maxhp in range(1, 49):
            self.assertEqual(len({bar_pixels(hp, maxhp) for hp in range(maxhp + 1)}), maxhp + 1)
        self.assertEqual(hp_for_pixels(9, 100), 19)  # 19 and 20 HP fill 9 pixels
        with self.assertRaises(ValueError):
            hp_for_pixels(49, 100)

    def test_hp_events_count_each_change_once(self):
        log = ["|move|p1a: Yanmega|Bug Bite|p2a: Kubfu", "|split|p2", "|-damage|p2a: Kubfu|40/57",
               "|-damage|p2a: Kubfu|71/100", "|-heal|p2a: Kubfu|47/57|[from] item: Oran Berry",
               "|split|p1", "|-damage|p1a: Yanmega|30/60", "|-damage|p1a: Yanmega|50/100",
               "|-damage|p2a: Kubfu|0 fnt"]
        self.assertEqual(hp_events(log, "p2: Kubfu"), [40, 47, 0])
        self.assertEqual(hp_events(log, "p1: Yanmega"), [30])

    def test_the_reader_takes_whole_lines_after_a_mark(self):
        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            reader = BarReader(run, wait=0.2)
            self.assertFalse(reader.alive())
            self.assertEqual((reader.mark(), reader.latest(0)), (0, None))
            lines = [
                {"type": "party", "frame": 1, "slots": [{"slot": 0, "level": 20, "hp": 57, "maxhp": 57, "px": 48},
                                                        {"slot": 1, "level": 19, "hp": 60, "maxhp": 60, "px": 48}]},
                {"type": "hp", "frame": 9, "slot": 0, "level": 20, "hp": 40, "maxhp": 57, "px": 33},
                {"type": "hp", "frame": 12, "slot": 0, "level": 20, "hp": 47, "maxhp": 57, "px": 39},
            ]
            (run / "battle-hp.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines)
                                                 + '{"type":"hp","fr', encoding="utf-8")
            (run / "battle-hp-alive.txt").write_text("60\n", encoding="utf-8")
            self.assertTrue(reader.alive())
            self.assertEqual(reader.mark(), 3)  # the line still being written is not counted
            self.assertEqual([entry["hp"] for entry in reader.changes(1, 0)], [40, 47])
            self.assertEqual(reader.change(1, 0, 1)["px"], 39)
            self.assertIsNone(reader.change(1, 0, 2))  # waits a moment, then gives up
            self.assertEqual((reader.latest(0)["hp"], reader.latest(1)["hp"]), (47, 60))

    def test_the_reader_keeps_the_two_parties_apart(self):
        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            lines = [
                {"type": "party", "side": "opponent", "slots": [{"slot": 0, "level": 5, "hp": 21, "maxhp": 21, "px": 48}]},
                {"type": "party", "side": "player", "slots": [
                    {"slot": 0, "level": 12, "hp": 32, "maxhp": 32, "px": 48},
                    {"slot": 1, "level": 12, "hp": 30, "maxhp": 30, "px": 48, "species": "Starly"}]},
                {"type": "hp", "side": "player", "slot": 0, "level": 12, "hp": 26, "maxhp": 32, "px": 39, "species": "Chimchar"},
                {"type": "hp", "slot": 0, "level": 5, "hp": 12, "maxhp": 21, "px": 27},  # no side: the opponent's
            ]
            (run / "battle-hp.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
            reader = BarReader(run, wait=0)
            self.assertEqual([e["hp"] for e in reader.changes(0, 0)], [12])
            self.assertEqual([e["hp"] for e in reader.changes(0, 0, "player")], [26])
            party = reader.player_party()
            self.assertEqual({slot: entry.get("species") for slot, entry in party.items()}, {0: "Chimchar", 1: "Starly"})
            self.assertEqual(reader.latest(0, "player")["hp"], 26)

    def test_a_battles_setup_is_not_taken_for_a_hit(self):
        # From the real run's fight 1: the turn's mark came before the battle started, and the game filled
        # May's Mudkip in as 20/20 for a frame before 21/21.
        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            lines = [
                {"type": "party", "side": "opponent", "frame": 34556, "slots": [{"slot": 0, "level": 5, "hp": 0, "maxhp": 20, "px": 0}]},
                {"type": "hp", "side": "opponent", "frame": 34557, "slot": 0, "level": 5, "hp": 20, "maxhp": 20, "px": 48},
                {"type": "party", "side": "opponent", "frame": 34558, "slots": [{"slot": 0, "level": 5, "hp": 21, "maxhp": 21, "px": 48}]},
                {"type": "hp", "side": "opponent", "frame": 35322, "slot": 0, "level": 5, "hp": 11, "maxhp": 21, "px": 25},
                # Our Pokemon hit, then levelling up after the knockout much later: the hit stays.
                {"type": "hp", "side": "player", "frame": 35550, "slot": 0, "level": 12, "hp": 28, "maxhp": 36, "px": 37},
                {"type": "party", "side": "player", "frame": 36400, "slots": [{"slot": 0, "level": 13, "hp": 29, "maxhp": 38, "px": 36}]},
            ]
            (run / "battle-hp.jsonl").write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
            reader = BarReader(run, wait=0)
            self.assertEqual([e["hp"] for e in reader.changes(0, 0)], [11])
            self.assertEqual([e["hp"] for e in reader.changes(0, 0, "player")], [28])

    def test_the_script_is_written_into_the_run_folder(self):
        with tempfile.TemporaryDirectory() as root:
            script = write_script(Path(root))
            text = script.read_text(encoding="utf-8")
            self.assertEqual(script.name, "battle-hp.lua")
            self.assertIn(f'local OUT_DIR = "{Path(root).resolve().as_posix()}"', text)
            # Only that line is filled in: the script's own "is this the template?" check stays as it was.
            self.assertNotIn('local OUT_DIR = "@OUT_DIR@"', text)
            self.assertIn('OUT_DIR:find("@OUT" .. "_DIR@", 1, true)', text)
            self.assertNotIn(Path(root).resolve().as_posix(), text.replace(
                f'local OUT_DIR = "{Path(root).resolve().as_posix()}"', ""))


class SettingsTests(unittest.TestCase):
    """The run's `run.json`: the defaults are today's run, every value can be the run's own."""

    def test_the_defaults_are_the_run_and_bun_run_and_written_once(self):
        settings = RunSettings()
        self.assertEqual((settings.campaign, settings.format, settings.port, dict(settings.level_caps),
                          dict(settings.played_after)),
                         ("value_estimator/progression_to_brawly.json", "gen8runbun@@@Run and Bun Base PP", 8765, {}, {}))
        self.assertEqual(settings.spend_threshold, 0.95)  # the spending rule
        emulator = settings.emulator
        self.assertEqual((emulator.player_party, emulator.opponent_party, emulator.party_slot_size, emulator.level_offset,
                          emulator.hp_offset, emulator.max_hp_offset, emulator.hp_bar_pixels),
                         (0x02023A98, 0x02023CF0, 100, 84, 86, 88, 48))
        self.assertEqual([emulator.exporter(key) for key in ("box", "encounters", "hidden_powers")],
                         ["printPartyStatus", "getEncounters", "getHiddens"])
        self.assertTrue(settings.campaign_path.exists())
        self.assertEqual(BAR_PIXELS, 48)
        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            self.assertEqual(load_settings(run), RunSettings())  # no file: the defaults
            written = ensure_settings(run)
            self.assertEqual(replace(written, source=None), RunSettings())
            self.assertEqual(json.loads((run / "run.json").read_text(encoding="utf-8"))["emulator"]["player_party"],
                             "0x02023A98")
            # A file the user edited is never overwritten.
            (run / "run.json").write_text('{"port": 9000}', encoding="utf-8")
            self.assertEqual(ensure_settings(run).port, 9000)
            self.assertEqual(load_settings(run).format, "gen8runbun@@@Run and Bun Base PP")

    def test_a_runs_own_values_are_read_and_wrong_ones_refused(self):
        settings = from_json({
            "campaign": "C:/campaigns/other.json", "format": "gen3customgame", "level_caps": {"12": 15},
            "played_after": {"18": "20"}, "port": 8800, "spend_threshold": 0.9,
            "emulator": {"player_party": "0x02024284", "opponent_party_offset": 600, "hp_bar_pixels": 64,
                         "exporter_functions": {"box": "exportParty"}},
        })
        self.assertEqual((dict(settings.level_caps), dict(settings.played_after), settings.port, settings.spend_threshold),
                         ({12: 15}, {18: 20}, 8800, 0.9))
        self.assertEqual(settings.campaign_path, Path("C:/campaigns/other.json"))
        self.assertEqual((settings.emulator.player_party, settings.emulator.hp_bar_pixels), (0x02024284, 64))
        self.assertEqual([settings.emulator.exporter(key) for key in ("box", "encounters")], ["exportParty", "getEncounters"])
        for wrong, message in (
            ({"campagin": "x"}, "unknown key"), ({"port": 70000}, "above 65535"), ({"level_caps": [21]}, "fight number"),
            ({"spend_threshold": 95}, "share between 0 and 1"), ({"spend_threshold": "high"}, "share between 0 and 1"),
            ({"emulator": {"hp_bar_pixels": "wide"}}, "not a whole number"),
            ({"emulator": {"exporter_functions": {"box": "print(1)"}}}, "not a Lua function name"),
            ({"emulator": {"party_slot_size": 80}}, "reach past party_slot_size"),
        ):
            with self.assertRaisesRegex(SettingsError, message):
                from_json(wrong)
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / "run.json").write_text("{port: 1}", encoding="utf-8")
            with self.assertRaisesRegex(SettingsError, "not valid JSON"):
                load_settings(Path(root))

    def test_the_default_script_keeps_the_templates_values(self):
        with tempfile.TemporaryDirectory() as root:
            template = TEMPLATE.read_text(encoding="utf-8")
            text = write_script(Path(root)).read_text(encoding="utf-8")
            folder = Path(root).resolve().as_posix()
            self.assertEqual(text.replace(f'local OUT_DIR = "{folder}"', 'local OUT_DIR = "@OUT_DIR@"'), template)
            # Every constant the settings fill in is declared once in the template, and used.
            for name in script_constants(Emulator()):
                self.assertEqual(len(re.findall(rf"^local {name} = ", template, re.MULTILINE)), 1, name)
                self.assertGreater(len(re.findall(rf"\b{name}\b", template)), 1, name)
            # The old literals are gone from the code: only the settings lines hold them.
            code = "\n".join(line for line in template.splitlines()
                             if not line.startswith("local ") and not line.lstrip().startswith("--"))
            for literal in ("0x02023A98", "+ 600", "+ 84", "+ 86", "+ 88", "/48", "printPartyStatus", "getHiddens"):
                self.assertNotIn(literal, code)

    def test_the_scripts_constants_come_from_run_json(self):
        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            (run / "run.json").write_text(json.dumps({"emulator": {
                "player_party": "0x02024284", "opponent_party_offset": 640, "party_slot_size": 104, "level_offset": 88,
                "hp_offset": 90, "max_hp_offset": 92, "hp_bar_pixels": 64,
                "exporter_functions": {"box": "exportParty", "encounters": "exportEncounters", "hidden_powers": "hp"},
            }}), encoding="utf-8")
            text = write_script(run).read_text(encoding="utf-8")
            for line in ("local PLAYER_PARTY = 0x02024284 -- the player's party in memory",
                         "local OPPONENT_OFFSET = 640 --", "local SLOT_SIZE = 104 --", "local LEVEL_AT = 88 --",
                         "local HP_AT = 90 --", "local MAX_HP_AT = 92 --", "local BAR = 64 --",
                         'local EXPORT_BOX = "exportParty" --', 'local EXPORT_ENCOUNTERS = "exportEncounters" --',
                         'local EXPORT_HIDDEN_POWERS = "hp" --'):
                self.assertIn(line, text)
            # The bar's formula on another width.
            self.assertEqual((bar_pixels(50, 100, 64), hp_for_pixels(32, 100, 64)), (32, 50))

    def test_a_real_runs_fight_reads_its_bar_width_and_a_simulated_one_keeps_48(self):
        with tempfile.TemporaryDirectory() as root:
            run = Path(root) / "run"
            run.mkdir()
            folder = fight_folder(run)
            with MirrorSession(folder, ask=lambda prompt: "", out=lambda text: None) as session:
                self.assertEqual(session.bar, 48)  # no real.json: not a real run's fight
            (folder / "real.json").write_text(json.dumps({"engine": False}), encoding="utf-8")
            (run / "run.json").write_text(json.dumps({"emulator": {"hp_bar_pixels": 64}}), encoding="utf-8")
            with MirrorSession(folder, ask=lambda prompt: "", out=lambda text: None) as session:
                self.assertEqual(session.bar, 64)
                maxhp = session.max_hp("p2: Kubfu")
                values = list(range(maxhp - 24, maxhp - 14))
                session.turn_mark = 0
                session.bars = FakeBars({(0, 0): {"type": "hp", "slot": 0, "hp": values[3], "maxhp": maxhp,
                                                  "px": bar_pixels(values[3], maxhp, 64)}})
                roll: dict = {}
                chosen = session.foe_damage("p2: Kubfu", "Kubfu", "Bug Bite", values, {v: 1.0 for v in values}, [], roll)
                self.assertEqual(bar_pixels(chosen, maxhp, 64), bar_pixels(values[3], maxhp, 64))
                self.assertEqual(roll["bar"]["read_by"], "script")
            # The script written for the run has the same width.
            reader, _ = bar_reader_for(folder)
            self.assertIsNotNone(reader)
            self.assertIn("local BAR = 64 --", (run / "battle-hp.lua").read_text(encoding="utf-8"))


class FakeBars:
    """The bar script's readings, given per (slot, change index) for the opponent and per
    ("player", slot, change index) for our party, whose slots `party` describes."""

    def __init__(self, readings: dict, party: dict | None = None) -> None:
        self.readings = readings
        self.party = party or {}
        self.calls: list[tuple[int, int]] = []

    def alive(self) -> bool:
        return True

    def mark(self) -> int:
        return 0

    def change(self, since: int, slot: int, index: int, side: str = "opponent"):
        if side == "player":
            return self.readings.get(("player", slot, index))
        self.calls.append((slot, index))
        return self.readings.get((slot, index))

    def latest(self, slot: int, side: str = "opponent"):
        return None

    def player_party(self) -> dict:
        return self.party


class FoeHpTests(unittest.TestCase):
    """The opponent's HP after a hit is taken from its bar in pixels: from the script, else asked."""

    def session(self, root: str, bars=None, answers=()):
        queue = list(answers)

        def ask(prompt: str) -> str:
            if not queue:
                raise AssertionError(f"unexpected question: {prompt}")
            return queue.pop(0)

        session = MirrorSession(fight_folder(Path(root)), ask=ask, out=lambda text: None, bars=bars)
        session.turn_mark = 0
        self.addCleanup(session.close)
        return session

    @staticmethod
    def middle(values, pixels, maxhp):
        return weighted_median([(value, 1.0) for value in values if bar_pixels(value, maxhp) == pixels])

    def test_the_scripts_pixels_pick_the_result_and_the_exact_hp_is_only_logged(self):
        with tempfile.TemporaryDirectory() as root:
            bars = FakeBars({})
            session = self.session(root, bars)
            maxhp = session.max_hp("p2: Kubfu")
            values = list(range(maxhp - 24, maxhp - 14))
            true_hp = values[4]
            bars.readings[(0, 1)] = {"type": "hp", "slot": 0, "hp": true_hp, "maxhp": maxhp,
                                     "px": bar_pixels(true_hp, maxhp)}
            # One earlier change of Kubfu's HP this turn: this hit is its second.
            before = ["|split|p2", "|-damage|p2a: Kubfu|50/57", "|-damage|p2a: Kubfu|88/100"]
            roll: dict = {}
            chosen = session.foe_damage("p2: Kubfu", "Kubfu", "Bug Bite", values, {v: 1.0 for v in values},
                                        before, roll)
            self.assertEqual(bars.calls, [(0, 1)])
            self.assertEqual(chosen, self.middle(values, bar_pixels(true_hp, maxhp), maxhp))
            self.assertEqual(roll["bar"], {"px": bar_pixels(true_hp, maxhp), "read_by": "script"})
            self.assertEqual(roll["true_hp"], true_hp)
            self.assertNotIn("mismatch", roll)

    def test_a_reading_the_simulator_cannot_reach_is_a_logged_mismatch(self):
        with tempfile.TemporaryDirectory() as root:
            bars = FakeBars({})
            session = self.session(root, bars)
            maxhp = session.max_hp("p2: Kubfu")
            values = list(range(maxhp - 24, maxhp - 14))
            bars.readings[(0, 0)] = {"type": "hp", "slot": 0, "hp": maxhp - 2, "maxhp": maxhp,
                                     "px": bar_pixels(maxhp - 2, maxhp)}
            roll: dict = {}
            chosen = session.foe_damage("p2: Kubfu", "Kubfu", "Bug Bite", values, {v: 1.0 for v in values}, [], roll)
            highest = bar_pixels(values[-1], maxhp)
            self.assertEqual(chosen, self.middle(values, highest, maxhp))
            self.assertIn("the bar showed", roll["mismatch"])

    def test_an_opponent_whose_max_hp_differs_is_read_by_its_pixels(self):
        # From the real run's fight 7: the game's second Magikarp had 26 max HP, the simulator's 30.
        # The bar's pixels are what the player sees either way: used, and the difference logged.
        with tempfile.TemporaryDirectory() as root:
            bars = FakeBars({})
            session = self.session(root, bars)
            maxhp = session.max_hp("p2: Kubfu")
            values = list(range(maxhp - 24, maxhp - 14))
            wanted = bar_pixels(values[2], maxhp)
            game_max = maxhp - 4
            game_hp = next(hp for hp in range(game_max + 1) if bar_pixels(hp, game_max) == wanted)
            bars.readings[(0, 0)] = {"type": "hp", "slot": 0, "hp": game_hp, "maxhp": game_max, "px": wanted}
            roll: dict = {}
            chosen = session.foe_damage("p2: Kubfu", "Kubfu", "Bug Bite", values, {v: 1.0 for v in values}, [], roll)
            self.assertEqual(chosen, self.middle(values, wanted, maxhp))
            self.assertEqual((roll["bar_maxhp"], roll["bar"]), (game_max, {"px": wanted, "read_by": "script"}))
            self.assertNotIn("bar_problem", roll)

    def test_without_a_fitting_reading_the_player_answers_in_pixels(self):
        with tempfile.TemporaryDirectory() as root:
            # No reading from the script: the player is asked.
            bars = FakeBars({})
            session = self.session(root, bars)
            maxhp = session.max_hp("p2: Kubfu")
            values = list(range(maxhp - 24, maxhp - 14))
            wanted = bar_pixels(values[2], maxhp)
            session.ask_raw = lambda prompt: f"{wanted}px"
            roll: dict = {}
            chosen = session.foe_damage("p2: Kubfu", "Kubfu", "Bug Bite", values, {v: 1.0 for v in values}, [], roll)
            self.assertEqual(chosen, self.middle(values, wanted, maxhp))
            self.assertEqual(roll["bar"]["read_by"], "player")
            self.assertIn("no reading", roll["bar_problem"])
        with tempfile.TemporaryDirectory() as root:
            # No script: percent and "fainted" still work, as pixels.
            session = self.session(root)
            values = [0, *range(maxhp - 24, maxhp - 14)]
            target = bar_pixels(values[5], maxhp)
            session.ask_raw = lambda prompt: f"{100 * target / 48:.1f}%"
            roll = {}
            chosen = session.foe_damage("p2: Kubfu", "Kubfu", "Bug Bite", values, {v: 1.0 for v in values}, [], roll)
            self.assertEqual(chosen, self.middle(values, target, maxhp))
            session.ask_raw = lambda prompt: "fainted"
            self.assertEqual(session.foe_damage("p2: Kubfu", "Kubfu", "Bug Bite", values, {v: 1.0 for v in values},
                                                [], {}), 0)

    def test_results_on_the_same_pixel_are_not_asked(self):
        with tempfile.TemporaryDirectory() as root:
            session = self.session(root)
            maxhp = session.max_hp("p2: Kubfu")
            low = next(hp for hp in range(1, maxhp) if bar_pixels(hp, maxhp) == bar_pixels(hp + 1, maxhp))
            roll: dict = {}
            chosen = session.foe_damage("p2: Kubfu", "Kubfu", "Tackle", [low, low + 1], {low: 1.0, low + 1: 3.0},
                                        [], roll)
            self.assertEqual(chosen, low + 1)
            self.assertIn("same pixels", roll["auto"])


class InferenceTests(unittest.TestCase):
    """Checks the turn already shows: our HP from the script, a critical hit from the HP it
    leaves, and "not seen" as a knockout before the opponent moved."""

    def session(self, root: str, bars=None):
        def ask(prompt: str) -> str:
            raise AssertionError(f"unexpected question: {prompt}")

        session = MirrorSession(fight_folder(Path(root)), ask=ask, out=lambda text: None, bars=bars)
        session.turn_mark = 0
        self.addCleanup(session.close)
        return session

    @staticmethod
    def first_check(session, kind: str, side: str):
        """The turn's first random check of this kind on this side's Pokemon, with both sides attacking."""

        ours, theirs = session.view["sides"]
        moves = lambda entries: [e["choice"] for e in entries if not e["label"].startswith("switch:")]
        # Our moves in turn (a status move has no critical hit), against the opponent's first move.
        for own in moves(ours["choices"]):
            choices = {"p1": own, "p2": moves(theirs["choices"])[0]}
            decisions = []
            while True:
                step = session.mirror.request("step", state=session.state, choices=choices, decisions=decisions)
                if step["status"] == "complete":
                    break
                point = step["point"]
                if point["kind"] == kind and str(point["context"].get("target", "")).startswith(side):
                    return step, choices, decisions
                decisions.append(max(point["outcomes"], key=lambda o: o["weight"])["decision"])
        return None

    def test_our_hp_after_a_hit_is_read_not_asked(self):
        with tempfile.TemporaryDirectory() as root:
            bars = FakeBars({}, party={0: {"slot": 0, "species": "Yanmega", "maxhp": 0, "level": 21}})
            session = self.session(root, bars)
            yanmega = next(m for m in session.view["sides"][0]["party"] if m["species"] == "Yanmega")
            bars.party[0]["maxhp"] = yanmega["maxhp"]
            target = f"p1: {yanmega['name']}"
            values = [yanmega["maxhp"] - 12, yanmega["maxhp"] - 10, yanmega["maxhp"] - 8]
            bars.readings[("player", 0, 0)] = {"slot": 0, "side": "player", "hp": values[1], "maxhp": yanmega["maxhp"]}
            roll: dict = {}
            self.assertEqual(session.player_slot(target), 0)
            self.assertEqual(session.own_reading(target, "Yanmega", "Brick Break", values, [], roll), values[1])
            self.assertEqual(roll["bar"], {"hp": values[1], "read_by": "script"})
            # A value the simulator cannot reach: the nearest, logged.
            bars.readings[("player", 0, 0)]["hp"] = values[2] + 3
            roll = {}
            self.assertEqual(session.own_reading(target, "Yanmega", "Brick Break", values, [], roll), values[2])
            self.assertIn("the game showed", roll["mismatch"])

    def test_a_critical_hit_is_told_from_the_hp_it_leaves(self):
        with tempfile.TemporaryDirectory() as root:
            bars = FakeBars({})
            session = self.session(root, bars)
            found = self.first_check(session, "critical-hit", "p2")
            self.assertIsNotNone(found)
            step, choices, decisions = found
            point = step["point"]
            target = str(point["context"]["target"])
            maxhp = session.max_hp(target)
            seen = len(step["log"])
            crit = {bar_pixels(v, maxhp) for v in session.hp_outcomes(choices, decisions + [True], target, seen)}
            plain = {bar_pixels(v, maxhp) for v in session.hp_outcomes(choices, decisions + [False], target, seen)}
            only_crit = sorted(crit - plain)
            self.assertTrue(only_crit, (crit, plain))
            hp = next(v for v in range(maxhp + 1) if bar_pixels(v, maxhp) == only_crit[0])
            slot = session.opponent_slot(target.partition(": ")[2])
            bars.readings[(slot, len(hp_events(step["log"], target)))] = {"hp": hp, "maxhp": maxhp, "px": only_crit[0]}
            inferred = session.infer_check(step, choices, decisions, "critical-hit", point["context"], point["outcomes"])
            self.assertEqual(inferred, (True, "its HP bar, read by the script"))
            only_plain = sorted(plain - crit)
            if only_plain:
                bars.readings[(slot, len(hp_events(step["log"], target)))]["px"] = only_plain[0]
                bars.readings[(slot, len(hp_events(step["log"], target)))]["hp"] = next(
                    v for v in range(maxhp + 1) if bar_pixels(v, maxhp) == only_plain[0])
                self.assertEqual(
                    session.infer_check(step, choices, decisions, "critical-hit", point["context"], point["outcomes"])[0],
                    False)
            # No reading and no "not seen": the player is asked.
            bars.readings.clear()
            self.assertIsNone(session.infer_check(step, choices, decisions, "critical-hit", point["context"],
                                                  point["outcomes"]))

    def test_an_opponents_ivs_from_run_json_reach_the_battle(self):
        # Fisherman Darian's second Magikarp with the calculator's IVs has the game's 26 max HP.
        from battle_solver.fight_planner import FightSetup
        from battle_solver.test_fight_planner import _set

        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "fight"
            folder.mkdir()
            low = dict(_set("Magikarp", "Rattled", ["Hydro Pump"], level=12),
                       ivs={"hp": 0, "atk": 31, "def": 0, "spa": 31, "spd": 0, "spe": 31})
            setup = FightSetup(player_team=(_set("Finneon", "Water Veil", ["Gust"], level=12),),
                               opponent_team=(dict(_set("Magikarp", "Rattled", ["Bounce"], level=12), ivs=None), low),
                               trainer="Fisherman Darian", max_turns=60)
            score = {"win_rate": 1.0, "mean_player_fainted": 0.0, "death_histogram": {"0": 10}}
            (folder / "results.json").write_text(json.dumps({
                "label": "Fisherman Darian (test)", "final_setup": setup.to_json(), "final_deathless": 1.0,
                "reports": [{}, {"score": score}],
            }), encoding="utf-8")
            (folder / "plan.json").write_text(json.dumps(FightPlan(lead="Finneon").to_json()), encoding="utf-8")
            session = MirrorSession(folder, ask=lambda prompt: "", out=lambda text: None)
            self.addCleanup(session.close)
            self.assertEqual([member["maxhp"] for member in session.view["sides"][1]["party"]], [30, 26])

    def test_two_of_a_species_are_told_apart_by_the_one_out(self):
        # From the real run's fight 7: Fisherman Darian's two Magikarp share a name, so the script's
        # slot is the one out now, by the team place the simulator keeps.
        from battle_solver.fight_planner import FightSetup
        from battle_solver.test_fight_planner import _set

        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "fight"
            folder.mkdir()
            setup = FightSetup(player_team=(_set("Finneon", "Water Veil", ["Gust"], level=12),),
                               opponent_team=(_set("Magikarp", "Swift Swim", ["Bounce"], level=11),
                                              _set("Magikarp", "Swift Swim", ["Hydro Pump"], level=11)),
                               trainer="Fisherman Darian", max_turns=60)
            score = {"win_rate": 1.0, "mean_player_fainted": 0.0, "death_histogram": {"0": 10}}
            (folder / "results.json").write_text(json.dumps({
                "label": "Fisherman Darian (test)", "final_setup": setup.to_json(), "final_deathless": 1.0,
                "reports": [{}, {"score": score}],
            }), encoding="utf-8")
            (folder / "plan.json").write_text(json.dumps(FightPlan(lead="Finneon").to_json()), encoding="utf-8")
            session = MirrorSession(folder, ask=lambda prompt: "", out=lambda text: None, bars=FakeBars({}))
            self.addCleanup(session.close)
            party = session.view["sides"][1]["party"]
            self.assertEqual([member["slot"] for member in party], [0, 1])
            self.assertEqual(session.opponent_slot("Magikarp"), 0)
            party[0]["active"], party[1]["active"] = False, True
            self.assertEqual(session.opponent_slot("Magikarp"), 1)

    def test_not_seen_means_this_hit_knocked_it_out(self):
        with tempfile.TemporaryDirectory() as root:
            session = self.session(root)
            maxhp = session.max_hp("p2: Kubfu")
            session.unseen_target = "p2: Kubfu"
            roll: dict = {}
            chosen = session.foe_damage("p2: Kubfu", "Kubfu", "Bug Bite", [0, 3, 5], {0: 1.0, 3: 1.0, 5: 1.0}, [], roll)
            self.assertEqual(chosen, 0)
            self.assertIn("fainted before it moved", roll["inferred"])
            # Another target, or no knockout among the results: as before.
            session.unseen_target = "p2: Lopunny"
            self.assertNotEqual(session.foe_damage("p2: Kubfu", "Kubfu", "Bug Bite", [maxhp - 3, maxhp - 3],
                                                   {maxhp - 3: 1.0}, [], {}), 0)


class MirrorProcessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mirror = MirrorProcess()
        started = cls.mirror.request("start", setup=SETUP.to_json(), lead="Yanmega")
        cls.state, cls.view = started["state"], started["view"]

    @classmethod
    def tearDownClass(cls):
        cls.mirror.close()

    def test_the_battle_starts_with_the_lead_and_both_sides_to_move(self):
        ours, theirs = self.view["sides"]
        self.assertEqual((ours["active"]["species"], theirs["active"]["species"]), ("Yanmega", "Kubfu"))
        self.assertEqual((ours["request"], theirs["request"]), ("move", "move"))
        self.assertIn("switch:palpitoad", [entry["label"] for entry in ours["choices"]])

    def test_the_ai_prediction_is_a_distribution_over_its_legal_actions(self):
        prediction = self.mirror.request("ai", state=self.state, samples=50)
        self.assertEqual(prediction["samples"], 50)
        self.assertAlmostEqual(sum(entry["share"] for entry in prediction["distribution"]), 1.0)
        legal = {entry["label"] for entry in self.view["sides"][1]["choices"]}
        self.assertTrue({entry["label"] for entry in prediction["distribution"]} <= legal)

    def test_the_base_pp_rule_takes_the_pp_ups_off_and_keeps_carried_pp(self):
        # Showdown gives every move three PP Ups (max PP = base x 8/5); in Run & Bun no Pokemon has any.
        ruled = SETUP.to_json() | {"format_id": SETUP.format_id + "@@@Run and Bun Base PP"}
        party = self.view["sides"][0]["party"]
        based = self.mirror.request("start", setup=ruled, lead="Yanmega")["view"]["sides"][0]["party"]
        for plain, member in zip(party, based):
            self.assertEqual([(move["pp"], move["maxpp"]) for move in member["moves"]],
                             [(move["maxpp"] * 5 // 8, move["maxpp"] * 5 // 8) for move in plain["moves"]])
        # A gauntlet's later battle keeps what the battle before left (here 1 PP each), under the base maximum.
        carryover = {"side": "p1", "pokemon": [
            {"species": member["species"], "hp": member["maxhp"], "maxhp": member["maxhp"], "status": "", "item": "",
             "moves": [{"id": move["id"], "pp": 1} for move in member["moves"]]} for member in party]}
        carried = self.mirror.request("start", setup=ruled, lead="Yanmega", carryover=carryover)
        for plain, member in zip(party, carried["view"]["sides"][0]["party"]):
            self.assertEqual([(move["pp"], move["maxpp"]) for move in member["moves"]],
                             [(1, move["maxpp"] * 5 // 8) for move in plain["moves"]])

    def test_a_turn_stops_at_each_random_check_and_takes_the_scripted_outcomes(self):
        choices = {"p1": "move 2", "p2": "move 1"}  # Bug Bite against Brick Break
        decisions: list = []
        kinds = []
        for _ in range(40):
            step = self.mirror.request("step", state=self.state, choices=choices, decisions=decisions)
            if step["status"] == "complete":
                break
            point = step["point"]
            kinds.append(point["kind"])
            probes = self.mirror.request("probe", state=self.state, choices=choices, decisions=decisions,
                                         options=[outcome["decision"] for outcome in point["outcomes"]])["probes"]
            self.assertEqual(len(probes), len(point["outcomes"]))
            # Every probe replays what the turn has shown so far.
            for probe in probes:
                self.assertEqual(probe["log"][: len(step["log"])], step["log"])
            if point["kind"] == "damage-roll":
                # The lowest roll (the last outcome) leaves the target the most HP.
                target = point["context"]["target"]
                left = [hp_after(probe["log"][len(step["log"]):], target) for probe in probes]
                self.assertEqual(left, sorted(left))
                decisions.append(point["outcomes"][-1]["decision"])
            else:
                decisions.append(False if point["type"] == "bernoulli" else point["outcomes"][0]["decision"])
        self.assertEqual(step["status"], "complete")
        self.assertIn("critical-hit", kinds)
        self.assertIn("damage-roll", kinds)
        self.assertEqual([event["decision"] for event in step["events"] if event["options"] > 1], decisions)
        self.assertEqual(step["view"]["turn"], 2)
        # No crit and the lowest rolls: nothing of the turn's log says "crit".
        self.assertFalse(any("-crit" in line for line in step["log"]))

    def test_a_missing_or_unexpected_choice_is_an_error(self):
        from battle_solver.fight_planner import ExecutorError
        with self.assertRaises(ExecutorError):
            self.mirror.request("step", state=self.state, choices={"p1": "move 1"}, decisions=[])

    def test_patch_sets_what_the_game_shows(self):
        patched = self.mirror.request("patch", state=self.state, edits=[
            {"side": "p1", "hp": 20}, {"side": "p2", "status": "par"},
        ])
        ours, theirs = patched["view"]["sides"]
        self.assertEqual((ours["active"]["hp"], theirs["active"]["status"]), (20, "par"))
        cured = self.mirror.request("patch", state=patched["state"], edits=[{"side": "p2", "status": "none"}])
        self.assertIsNone(cured["view"]["sides"][1]["active"]["status"])
        from battle_solver.fight_planner import ExecutorError
        with self.assertRaises(ExecutorError):
            self.mirror.request("patch", state=self.state, edits=[{"side": "p1", "hp": 0}])

    def test_a_sleep_correction_keeps_the_turns_already_slept(self):
        # The engine's redraw of hidden lengths reads the turns slept as startTime - time.
        def sleep_states(state):
            data = json.loads(state) if isinstance(state, str) else state
            found = []

            def walk(node):
                if isinstance(node, dict):
                    if node.get("status") == "slp" and isinstance(node.get("statusState"), dict):
                        found.append(node["statusState"])
                    for value in node.values():
                        walk(value)
                elif isinstance(node, list):
                    for value in node:
                        walk(value)

            walk(data)
            return data, found

        asleep = self.mirror.request("patch", state=self.state, edits=[{"side": "p2", "status": "slp"}])
        data, found = sleep_states(asleep["state"])
        self.assertEqual(len(found), 1)
        found[0]["startTime"], found[0]["time"] = 4, 3  # slept one step, three left
        state = json.dumps(data) if isinstance(asleep["state"], str) else data
        corrected = self.mirror.request("patch", state=state, edits=[{"side": "p2", "sleepTurns": 2}])
        _, found = sleep_states(corrected["state"])
        self.assertEqual((found[0]["startTime"], found[0]["time"]), (3, 2))


class SessionTests(unittest.TestCase):
    def play(self, folder: Path, player: Player, **options):
        with MirrorSession(folder, ask=player, out=lambda text: None, **options) as session:
            player.attach(session)
            return session.run()

    def records(self, folder: Path) -> list[dict]:
        return [json.loads(line) for line in (folder / "mirror-log.jsonl").read_text(encoding="utf-8").splitlines()]

    def test_a_fight_is_played_to_its_end_and_every_decision_is_logged(self):
        with tempfile.TemporaryDirectory() as root:
            folder = fight_folder(Path(root))
            outcome = self.play(folder, Player(), ai_samples=40)
            records = self.records(folder)
            decisions, last = records[:-1], records[-1]
            self.assertEqual(last["type"], "result")
            self.assertEqual((last["won"], last["deaths"]), (outcome["won"], outcome["deaths"]))
            self.assertEqual(last["predicted"]["win_rate"], 0.9)
            self.assertEqual([record["index"] for record in decisions], list(range(len(decisions))))
            moves = [record for record in decisions if record["own_request"] == "move"]
            self.assertTrue(moves)
            for record in moves:
                # The scripted player follows the advice, and the trainer's action is one the mirror predicted.
                self.assertEqual((record["played"], record["override"]), (record["advised"], False))
                self.assertEqual(record["plan"]["label"], record["advised"])
                self.assertGreater(record["trainer_predicted_share"], 0.0)
                self.assertAlmostEqual(sum(entry["share"] for entry in record["ai_prediction"]), 1.0)
            asked = [roll for record in decisions for roll in record["rolls"] if "auto" not in roll]
            self.assertTrue(any(roll["kind"] == "damage-roll" and "hp_after" in roll for roll in asked))
            self.assertTrue((folder / "mirror-log.txt").read_text(encoding="utf-8").startswith("Leader Brawly (test)"))

    def test_an_override_asks_for_its_reason_and_a_correction_is_recorded(self):
        with tempfile.TemporaryDirectory() as root:
            folder = fight_folder(Path(root))
            player = Player(stop_after=1)
            player.answers = {
                "You played": ["detect"], "Reason": ["testing the override"],
                "Same as the game": ["note the bar looked lower", "foe hp 50%", "hp 31", ""],
            }
            with self.assertRaises(KeyboardInterrupt):
                self.play(folder, player, ai_samples=20)
            first = self.records(folder)[0]
            self.assertEqual((first["played"], first["override"]), ("detect", True))
            self.assertEqual(first["override_reason"], "testing the override")
            self.assertEqual(first["notes"], ["the bar looked lower"])
            foe_max = int(first["opponent"].split("/")[1])
            self.assertEqual([c["edit"] for c in first["corrections"]],
                             [{"side": "p2", "hp": round(foe_max / 2)}, {"side": "p1", "hp": 31}])
            self.assertTrue(first["result"]["own"].startswith("Yanmega 31/"))

    def test_an_unseen_trainer_action_is_replayed_with_the_likeliest_move_and_marked(self):
        with tempfile.TemporaryDirectory() as root:
            folder = fight_folder(Path(root))
            player = Player(stop_after=1)
            player.answers = {"Trainer played": ["unseen"]}
            with self.assertRaises(KeyboardInterrupt):
                self.play(folder, player, ai_samples=40)
            first = self.records(folder)[0]
            moves = [e for e in first["ai_prediction"] if not e["label"].startswith("switch:")]
            self.assertTrue(first["trainer_unseen"])
            self.assertIsNone(first["trainer_played"])
            self.assertIsNone(first["trainer_predicted_share"])
            self.assertEqual(first["trainer_assumed"], max(moves, key=lambda e: e["share"])["label"])
            # Here the trainer's Pokemon did not faint before moving: the replay says so, for an undo.
            self.assertIn("in the simulator the trainer's Pokemon", first["unseen_conflict"])

    def still_fight(self, root: Path, lead: dict, foe: dict) -> Path:
        from battle_solver.fight_planner import FightSetup

        folder = root / "fight"
        folder.mkdir()
        setup = FightSetup(player_team=(lead,), opponent_team=(foe,), trainer="Lass Tiana", max_turns=60)
        score = {"win_rate": 1.0, "mean_player_fainted": 0.0, "death_histogram": {"0": 10}}
        (folder / "results.json").write_text(json.dumps({
            "label": "Lass Tiana (test)", "final_setup": setup.to_json(), "final_deathless": 1.0,
            "reports": [{}, {"score": score}],
        }), encoding="utf-8")
        plan = FightPlan(lead=lead["species"], rules={"fallback": "damage"})
        (folder / "plan.json").write_text(json.dumps(plan.to_json()), encoding="utf-8")
        return folder

    def test_did_not_move_settles_the_check_that_stopped_it_without_a_question(self):
        # From the real run's fight 5: Bite made the slower opponent flinch, so its move never showed;
        # "did not move" settles the flinch. Full paralysis (after Nuzzle) goes the same way.
        from battle_solver.test_fight_planner import _set

        foe = _set("Spinda", "Own Tempo", ["Tackle"], level=30)
        cases = [
            ("flinch", _set("Houndour", "Early Bird", ["Bite"], level=30), ["flinched"], 0),
            ("full paralysis", _set("Pikachu", "Static", ["Nuzzle"], level=30), ["1", "did not move"], 1),
        ]
        for name, lead, answers, turn in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                folder = self.still_fight(Path(root), lead, foe)
                player = Player(stop_after=1)
                player.answers = {"Trainer played": list(answers)}
                with self.assertRaises(KeyboardInterrupt):
                    self.play(folder, player, ai_samples=20)
                record = self.records(folder)[turn]
                self.assertEqual(record.get("trainer_unseen_reason"), "did not move")
                inferred = [roll for roll in record["rolls"] if roll.get("inferred") == "the opponent did not move"]
                self.assertEqual([roll["decision"] for roll in inferred], [True])
                self.assertNotIn("unseen_conflict", record)
                # No question about what was seen: the turn's prompts up to its confirmation.
                confirms = [i for i, prompt in enumerate(player.prompts) if "Same as the game" in prompt]
                turn_prompts = player.prompts[(confirms[turn - 1] + 1) if turn else 0:confirms[turn]]
                self.assertFalse(any("Did this happen" in prompt for prompt in turn_prompts), turn_prompts)

    def test_did_not_move_does_not_infer_a_critical_hit_ko(self):
        # From the real run's Museum Grunts Battle 2 Turn 1: Togedemaru's Spark would KO Mareanie
        # on a critical hit, or leave it alive and paralyse it into full paralysis. "did not move" must
        # not infer the critical-hit KO (that is "fainted before moving"), and must still infer full para.
        from battle_solver.test_fight_planner import _set

        lead = {**_set("Togedemaru", "Iron Barbs", ["Spark"], level=17), "nature": "Careful",
                "ivs": {"hp": 27, "atk": 7, "def": 16, "spa": 20, "spd": 13, "spe": 16}}
        foe = {**_set("Mareanie", "Merciless", ["Soak"], level=16, item="Black Sludge"), "nature": "Calm",
               "ivs": {stat: 31 for stat in ("hp", "atk", "def", "spa", "spd", "spe")}}
        with tempfile.TemporaryDirectory() as root:
            folder = self.still_fight(Path(root), lead, foe)
            player = Player(stop_after=0)
            player.answers = {
                "Trainer played": ["did not move"],
                "Critical hit": ["no"],
                "was paralysed": ["yes"],
            }
            with self.assertRaises(KeyboardInterrupt):
                self.play(folder, player, ai_samples=20)
            record = self.records(folder)[0]
            crit = next(roll for roll in record["rolls"] if roll["kind"] == "critical-hit")
            self.assertFalse(crit["decision"])
            self.assertNotIn("inferred", crit)
            self.assertEqual(record["result"]["opponent_fainted"], [])
            inferred = [roll for roll in record["rolls"] if roll.get("inferred") == "the opponent did not move"]
            self.assertEqual([roll["decision"] for roll in inferred], [True])
            self.assertNotIn("unseen_conflict", record)
            self.assertTrue(any("Critical hit" in prompt for prompt in player.prompts), player.prompts)
        # If the player enters a critical-hit KO anyway under "did not move", check_unseen flags it.
        with tempfile.TemporaryDirectory() as root:
            folder = self.still_fight(Path(root), lead, foe)
            player = Player(stop_after=0)
            player.answers = {"Trainer played": ["did not move"], "Critical hit": ["yes"]}
            self.play(folder, player, ai_samples=20)
            record = self.records(folder)[0]
            self.assertIn("fainted before moving", record.get("unseen_conflict", ""))

    def test_undo_works_from_any_question_of_the_turn(self):
        # a wrong "yes" to "did it hit?" could leave no HP that fits; "undo" there takes the turn back.
        with tempfile.TemporaryDirectory() as root:
            folder = fight_folder(Path(root))
            player = Player(stop_after=2)
            player.answers = {"Critical hit": ["undo"]}
            with self.assertRaises(KeyboardInterrupt):
                self.play(folder, player, ai_samples=20)
            asked = [prompt for prompt in player.prompts if "Critical hit" in prompt]
            self.assertGreaterEqual(len(asked), 2, player.prompts)  # asked again after the undo
            self.assertEqual(len(self.records(folder)), 1)
            self.assertIn("(turn taken back)", (folder / "mirror-log.txt").read_text(encoding="utf-8"))

    def test_undo_takes_the_turn_back_and_resume_continues_the_fight(self):
        with tempfile.TemporaryDirectory() as root:
            folder = fight_folder(Path(root))
            player = Player(stop_after=3)
            player.answers = {"Same as the game": ["undo"]}
            with self.assertRaises(KeyboardInterrupt):
                self.play(folder, player, ai_samples=20)
            stopped = self.records(folder)
            # The undone turn left no record: the first record is the replayed first turn.
            self.assertEqual(stopped[0]["index"], 0)
            self.assertEqual(stopped[0]["turn"], 1)
            self.assertFalse(any(record["type"] == "result" for record in stopped))
            outcome = self.play(folder, Player(seed=5), ai_samples=20, resume=True)
            records = self.records(folder)
            self.assertEqual(records[-1]["type"], "result")
            self.assertEqual(records[-1]["won"], outcome["won"])
            indices = [record["index"] for record in records[:-1]]
            self.assertEqual(indices, list(range(len(indices))))

    def test_a_gauntlet_goes_on_into_its_next_battle_without_healing(self):
        from dataclasses import replace
        with tempfile.TemporaryDirectory() as root:
            folder = fight_folder(Path(root))
            gauntlet = replace(SETUP, opponent_team=SETUP.opponent_team[1:],
                               next_battles=(("Second Grunt", SETUP.opponent_team[1:]),))
            result = json.loads((folder / "results.json").read_text(encoding="utf-8"))
            result["final_setup"] = gauntlet.to_json()
            (folder / "results.json").write_text(json.dumps(result), encoding="utf-8")
            outcome = self.play(folder, Player(seed=11), ai_samples=20)
            decisions = self.records(folder)[:-1]
            stages = [record["stage"] for record in decisions]
            if outcome["won"]:
                self.assertEqual(sorted(set(stages)), [1, 2])
                first_of_second = next(record for record in decisions if record["stage"] == 2)
                last_of_first = [record for record in decisions if record["stage"] == 1][-1]
                # Whoever fainted in the first battle is still down in the second.
                self.assertTrue(set(last_of_first["result"]["own_fainted"])
                                <= set(first_of_second["result"]["own_fainted"]) | {None})
                self.assertEqual(first_of_second["turn"], 1)
            else:
                self.assertTrue(set(stages) <= {1, 2})

    def test_the_online_engine_advises_when_switched_on(self):
        with tempfile.TemporaryDirectory() as root:
            folder = fight_folder(Path(root))
            player = Player(stop_after=1)
            with self.assertRaises(KeyboardInterrupt):
                self.play(folder, player, ai_samples=20, engine="on", exact_risk=True,
                          online={"batches": [4, 4], "confirm": 8, "maxRollouts": 80})
            first = self.records(folder)[0]
            self.assertEqual(first["engine"]["label"], first["advised"])
            self.assertGreater(first["engine"]["rollouts"], 0)
            self.assertIn("aiDistribution", first["exact_risk"])


if __name__ == "__main__":
    unittest.main()
