from __future__ import annotations

from dataclasses import replace
from http.server import ThreadingHTTPServer
import json
import math
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest import mock
import urllib.error
import urllib.request

from battle_solver.fight_planner import FightPlan
from battle_solver.test_fight_planner import SETUP
from team_composition.real_box import RealPokemon, check_team, parse_resources, update_resources
from battle_solver.bar_reader import request_export
from battle_solver.run_settings import RunSettings, load_settings
from team_composition.real_run_app import (
    App, RunHub, check_lines, encounter_method, death_names, fight_status, make_handler, pid_alive, record_fight, spend_choice,
    team_card, team_check,
)

STATS = ("hp", "atk", "def", "spa", "spd", "spe")

TEMPLATE = """# What the real run holds right now. Every line is optional; remove the "#" to use one.
# The planner uses Heart Scales, TMs and the Rare Candy only with --spend, and then only what is listed here.

# Starter: Chimchar            # Turtwig, Chimchar or Piplup; fight 1 only (May's team follows it)
# Heart Scales: 0              # in the bag now
# TMs: none                    # in the bag now, e.g. "Rock Blast, Defog"
# Rare Candy: no               # in the bag now
# Items: Oran Berry            # held items you own (default: everything obtainable by the fight)
# Dead: none                   # box members that may not be used any more (species or nickname)
"""

BOX = "\n".join(
    f"{header}\nAbility: {ability}\nLevel: 21\nHardy Nature\n"
    "IVs: 15 HP / 15 Atk / 15 Def / 15 SpA / 15 SpD / 15 Spe\n- Tackle\n"
    for header, ability in (("Fletchinder", "Flame Body"), ("Toad (Palpitoad)", "Swift Swim"),
                            ("Buzz (Yanmega) (F)", "Speed Boost"))
)


def real_fight_folder(root: Path, spent: dict | None = None, unit: str = "fight12") -> Path:
    """A real run's folder with one planned fight in it, as `run_real_fight.py` leaves it: the team's
    names carry the box tokens, and box.txt gives two of them nicknames."""

    run = root / "real-run"
    folder = run / unit
    folder.mkdir(parents=True)
    team = tuple(dict(member, name=f"{member['species']} (real-{index})")
                 for index, member in enumerate(SETUP.player_team, start=1))
    setup = replace(SETUP, player_team=team)
    score = {"win_rate": 0.9, "mean_player_fainted": 0.5, "death_histogram": {"0": 6, "1": 4}}
    (folder / "results.json").write_text(json.dumps({
        "label": "Leader Brawly (test)", "final_setup": setup.to_json(), "final_deathless": 0.6,
        "reports": [{}, {"score": score}],
    }), encoding="utf-8")
    (folder / "plan.json").write_text(
        json.dumps(FightPlan(lead="Yanmega", rules={"fallback": "damage"}).to_json()), encoding="utf-8")
    (folder / "box.txt").write_text(BOX, encoding="utf-8")
    (folder / "real.json").write_text(json.dumps({
        "engine": False, "preparation": ["Buzz: nothing to change.", "Uses up: nothing."], "notes": [],
        "spent": spent or {"heart_scales": 0, "tms": [], "rare_candy": None},
    }), encoding="utf-8")
    (run / "resources.txt").write_text(TEMPLATE, encoding="utf-8")
    return folder


class ResourcesTests(unittest.TestCase):
    def test_the_template_dead_line_is_switched_on_and_keeps_its_comment(self):
        text, report = update_resources(TEMPLATE, dead=["Buzz", "Toad"])
        line = next(line for line in text.splitlines() if line.startswith("Dead:"))
        self.assertEqual(line.split("#")[0].strip(), "Dead: Buzz, Toad")
        self.assertIn("# box members that may not be used", line)
        self.assertEqual(line.index("#"), TEMPLATE.splitlines()[-1].rindex("#"))
        self.assertEqual(report, ["Dead: + Buzz, Toad"])
        self.assertEqual(parse_resources(text).dead, ("Buzz", "Toad"))

    def test_deaths_are_added_once_to_an_existing_line(self):
        text, report = update_resources("Dead: Wingull\n", dead=["wingull", "Buzz", "Buzz"])
        self.assertEqual(text, "Dead: Wingull, Buzz\n")
        self.assertEqual(report, ["Dead: + Buzz"])
        self.assertEqual(update_resources(text, dead=["Buzz"]), (text, []))

    def test_what_the_plan_used_comes_out_of_the_bag(self):
        before = "Heart Scales: 3   # in the bag\nTMs: Rock Blast, Defog, Rock Blast\nRare Candy: yes\n"
        spent = {"heart_scales": 2, "tms": ["Rock Blast (Grotle)", "Shock Wave (Yanmega)"], "rare_candy": "Yanmega"}
        text, report = update_resources(before, spent=spent)
        resources = parse_resources(text)
        self.assertEqual((resources.heart_scales, resources.tms, resources.rare_candy), (1, ("Defog", "Rock Blast"), False))
        self.assertTrue(text.startswith("Heart Scales: 1   # in the bag\n"))
        self.assertIn("not changed: TM Shock Wave is not on the 'TMs:' line", report)
        self.assertIn("Heart Scales: 3 -> 1", report)

    def test_spending_without_a_line_to_take_it_from_is_reported_not_invented(self):
        text, report = update_resources(TEMPLATE, spent={"heart_scales": 1, "tms": [], "rare_candy": "Grotle"})
        self.assertEqual(text, TEMPLATE)
        self.assertEqual(len(report), 2)
        # Without a line the next plans count the use from the fight's folder.
        self.assertTrue(all("no line in resources.txt" in line for line in report))

    def test_an_empty_file_gets_a_dead_line(self):
        self.assertEqual(update_resources("", dead=["Buzz"]), ("Dead: Buzz\n", ["Dead: + Buzz"]))
        self.assertEqual(update_resources(""), ("", []))


def mon(species: str, number: int, nickname: str | None = None, level: int = 21, ability: str = "Speed Boost",
        item: str | None = None, moves: tuple[str, ...] = ("Detect", "Bug Bite"), ivs: int = 15) -> RealPokemon:
    return RealPokemon(species=species, level=level, nature="Hardy", ability=ability, ivs={s: ivs for s in STATS},
                       moves=moves, item=item, nickname=nickname, number=number)


def planned(species: str, token: str, **fields) -> dict:
    return {"name": f"{species} ({token})", "species": species, "level": 21, "ability": "Speed Boost",
            "moves": ["Detect", "Bug Bite"]} | fields


def export(team, nicknames: dict[str, str]) -> str:
    """The exporter's text for a team exactly as planned."""

    blocks = []
    for member in team:
        name = f"{nicknames[member['species']]} ({member['species']})" if member["species"] in nicknames else member["species"]
        item = f" @ {member['item']}" if member.get("item") else ""
        blocks.append(f"{name}{item}\nAbility: {member['ability']}\nLevel: {member['level']}\nHardy Nature\n"
                      "IVs: 15 HP / 15 Atk / 15 Def / 15 SpA / 15 SpD / 15 Spe\n"
                      + "".join(f"- {move}\n" for move in member["moves"]))
    return "\n".join(blocks)


class TeamCheckTests(unittest.TestCase):
    def test_a_member_is_found_by_nature_and_ivs_after_evolving_and_moving_in_the_box(self):
        before = {"real-1": mon("Yanma", 1, ivs=20)}
        now = [mon("Grotle", 1, ivs=3), mon("Yanmega", 2, ivs=20, moves=("Bug Bite", "Hidden Power Dragon"))]
        rows = check_team([planned("Yanmega", "real-1", moves=["Hidden Power", "Bug Bite"])], before, now)
        self.assertEqual(rows, [{"token": "real-1", "species": "Yanmega", "member": "Yanmega", "found": True,
                                 "matched_by": "nature and IVs", "problems": []}])

    def test_every_difference_from_the_plan_is_one_line(self):
        before = {"real-1": mon("Yanma", 1, nickname="Buzz")}
        now = [mon("Yanma", 4, nickname="Buzz", level=20, ability="Compound Eyes", item="Oran Berry",
                   moves=("Detect", "Quick Attack"))]
        rows = check_team([planned("Yanmega", "real-1", item="Wide Lens")], before, now)
        self.assertEqual(rows[0]["member"], "Buzz")
        self.assertEqual(rows[0]["problems"], [
            "is a Yanma; the plan has Yanmega", "level 20; the plan fights at 21",
            "ability Compound Eyes; the plan has Speed Boost", "holds Oran Berry; the plan has Wide Lens",
            "does not know Bug Bite", "knows Quick Attack, which the plan does not have",
        ])

    def test_other_ivs_fall_back_to_nickname_then_species_and_a_missing_member_is_named(self):
        # IVs typed by hand differ between two typings; a Wingull sharing Fletchinder's IVs is not it.
        before = {"real-1": mon("Yanmega", 1, nickname="Buzz"), "real-2": mon("Palpitoad", 2),
                  "real-3": mon("Fletchinder", 3)}
        now = [mon("Wingull", 1), mon("Palpitoad", 2, ivs=16), mon("Yanmega", 3, nickname="Buzz", ivs=14)]
        rows = check_team([planned("Fletchinder", "real-3"), planned("Yanmega", "real-1"),
                           planned("Palpitoad", "real-2")], before, now)
        self.assertEqual([(row["found"], row.get("matched_by")) for row in rows],
                         [(False, None), (True, "nickname"), (True, "species")])
        self.assertEqual(rows[0]["problems"], ["not found in the export"])

    def test_the_folder_check_reads_the_run_box_and_says_when_it_was_never_reexported(self):
        with tempfile.TemporaryDirectory() as root:
            folder = real_fight_folder(Path(root))
            run_box = folder.parent / "box.txt"
            missing = team_check(folder)
            self.assertFalse(missing["ok"])
            self.assertIn("There is no", missing["notes"][0])
            run_box.write_text(BOX, encoding="utf-8")
            stale = team_check(folder)
            self.assertFalse(stale["ok"])
            self.assertIn("still the box this fight was planned from", stale["notes"][0])
            self.assertTrue(all("does not know" in " ".join(row["problems"]) for row in stale["rows"]))
            team = json.loads((folder / "results.json").read_text(encoding="utf-8"))["final_setup"]["player_team"]
            run_box.write_text(export(team, {"Yanmega": "Buzz", "Palpitoad": "Toad"}), encoding="utf-8")
            fine = team_check(folder)
            self.assertTrue(fine["ok"], fine)
            self.assertEqual(json.loads((folder / "team-check.json").read_text(encoding="utf-8"))["ok"], True)
            self.assertEqual(check_lines(fine), [f"Team check: every planned member matches {run_box}."])


class FolderTests(unittest.TestCase):
    def test_the_dead_are_named_by_nickname_else_by_the_species_they_fought_as(self):
        with tempfile.TemporaryDirectory() as root:
            folder = real_fight_folder(Path(root))
            self.assertEqual(death_names(folder, ["Yanmega", "Fletchinder"]), (["Buzz", "Fletchinder"], []))

    def test_the_team_card_puts_the_lead_first_with_nicknames(self):
        with tempfile.TemporaryDirectory() as root:
            card = team_card(real_fight_folder(Path(root)))
            self.assertEqual([(m["species"], m["nickname"]) for m in card],
                             [("Yanmega", "Buzz"), ("Fletchinder", None), ("Palpitoad", "Toad")])
            self.assertEqual(card[0]["moves"], ["Detect", "Bug Bite", "Defog", "Ancient Power"])

    def test_recording_writes_once_and_keeps_the_earlier_file(self):
        with tempfile.TemporaryDirectory() as root:
            folder = real_fight_folder(Path(root), spent={"heart_scales": 1, "tms": [], "rare_candy": None})
            run_file = folder.parent / "resources.txt"
            run_file.write_text("Heart Scales: 2\n", encoding="utf-8")
            lines: list[str] = []
            outcome = {"won": True, "deaths": ["Palpitoad"]}
            self.assertTrue(record_fight(folder, outcome, ask=lambda prompt: "", out=lines.append))
            self.assertEqual(run_file.read_text(encoding="utf-8"), "Heart Scales: 1\nDead: Toad\n")
            self.assertEqual((folder / "resources-before-record.txt").read_text(encoding="utf-8"), "Heart Scales: 2\n")
            records = [json.loads(line) for line in (folder / "mirror-log.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual((records[-1]["type"], records[-1]["dead"]), ("recorded", ["Toad"]))
            # Offered once: a second call changes nothing.
            self.assertTrue(record_fight(folder, outcome, ask=lambda prompt: self.fail("asked again"), out=lines.append))
            self.assertEqual(run_file.read_text(encoding="utf-8"), "Heart Scales: 1\nDead: Toad\n")

    def test_declining_writes_nothing_and_offers_it_again_later(self):
        with tempfile.TemporaryDirectory() as root:
            folder = real_fight_folder(Path(root))
            self.assertFalse(record_fight(folder, {"deaths": ["Yanmega"]}, ask=lambda prompt: "n", out=lambda text: None))
            self.assertEqual((folder.parent / "resources.txt").read_text(encoding="utf-8"), TEMPLATE)
            self.assertFalse((folder / "mirror-log.jsonl").exists())


class PageTests(unittest.TestCase):
    """A whole fight played through the page's HTTP interface, as the browser does it."""

    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.folder = real_fight_folder(Path(self.root.name))
        self.app = App(self.folder, ai_samples=20)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.app))
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        threading.Thread(target=self.app.play, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.app.close()
        self.root.cleanup()

    def get(self, path: str) -> tuple[int, bytes]:
        with urllib.request.urlopen(self.base + path, timeout=30) as response:
            return response.status, response.read()

    def post(self, payload: dict, content_type: str = "application/json") -> int:
        request = urllib.request.Request(self.base + "/api/answer", data=json.dumps(payload).encode(),
                                         headers={"Content-Type": content_type}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status
        except urllib.error.HTTPError as error:
            return error.code

    def next_prompt(self) -> dict | None:
        deadline = time.time() + 120
        while time.time() < deadline:
            state = json.loads(self.get("/api/state")[1])
            if state["prompt"]:
                return state
            if state["phase"] == "ended":
                return None
            time.sleep(0.02)
        self.fail("no prompt within two minutes")

    @staticmethod
    def answer_for(prompt: dict) -> str:
        """What a player clicks: the advice, the opponent's likeliest action, the middle HP, defaults."""

        options = prompt.get("options") or []
        if prompt["kind"] == "action" and prompt.get("side") == "foe":
            # The last buttons are "Did not move" and "Not seen", without a predicted share.
            assert [o["send"] for o in options[-2:]] == ["still", "unseen"]
            return max(options[:-2], key=lambda o: float(o["detail"].rstrip("%")))["send"]
        if prompt["kind"] == "hp" and prompt.get("side") == "own":
            return options[len(options) // 2]["send"]
        if prompt["kind"] == "pick":
            return options[0]["send"]
        if prompt["kind"] == "text":
            return "testing"
        return ""

    def test_the_strips_easter_egg_sprites_are_served_only_when_they_are_there(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("team_composition.real_run_app.EGG_FOLDER", Path(folder)):
            with self.assertRaises(urllib.error.HTTPError) as missing:
                self.get("/overlay/egg-left.png")
            self.assertEqual(missing.exception.code, 404)
            missing.exception.close()
            png = b"\x89PNG\r\n\x1a\nnot a real image"
            (Path(folder) / "left.png").write_bytes(png)
            self.assertEqual(self.get("/overlay/egg-left.png"), (200, png))
            # Only the two names: no other file of the folder is reachable.
            (Path(folder) / "other.png").write_bytes(png)
            with self.assertRaises(urllib.error.HTTPError) as other:
                self.get("/overlay/other.png")
            other.exception.close()
        # The drawing code is shared with the between-fights card: the overlay loads it.
        self.assertIn(b'src="/overlay/egg.js"', self.get("/overlay")[1])
        self.assertIn(b"/overlay/egg-right.png", self.get("/overlay/egg.js")[1])

    def test_the_pages_are_served_and_stray_answers_are_refused(self):
        self.assertIn(b"<title>Fight</title>", self.get("/")[1])
        self.assertIn(b"OBS browser source", self.get("/overlay")[1])
        state = self.next_prompt()
        self.assertEqual(state["prompt"]["kind"], "start")
        # No box export in the run folder yet: the check says so, and the start button says "anyway".
        self.assertFalse(state["prompt"]["check"]["ok"])
        self.assertEqual([o["label"] for o in state["prompt"]["options"]], ["Start anyway", "Check box.txt again"])
        team = json.loads((self.folder / "results.json").read_text(encoding="utf-8"))["final_setup"]["player_team"]
        (self.folder.parent / "box.txt").write_text(export(team, {"Yanmega": "Buzz", "Palpitoad": "Toad"}), encoding="utf-8")
        self.assertEqual(self.post({"id": state["prompt"]["id"], "text": "check"}), 200)
        rechecked = self.next_prompt()
        self.assertEqual(rechecked["prompt"]["kind"], "start")
        self.assertTrue(rechecked["prompt"]["check"]["ok"])
        self.assertEqual(rechecked["prompt"]["options"][0]["label"], "Start the fight")
        state = rechecked
        self.assertEqual(self.post({"id": state["prompt"]["id"] + 1, "text": ""}), 409)
        self.assertEqual(self.post({"id": state["prompt"]["id"], "text": ""}, content_type="text/plain"), 404)
        with self.assertRaises(urllib.error.HTTPError):
            self.get("/nothing")

    def test_a_fight_is_played_from_the_page_and_its_deaths_are_recorded(self):
        kinds: list[str] = []
        live_seen = False
        while (state := self.next_prompt()) is not None:
            prompt = state["prompt"]
            kinds.append(prompt["kind"])
            if prompt["kind"] == "start":
                self.assertEqual(prompt["team"][0]["nickname"], "Buzz")
                self.assertEqual(prompt["preparation"][0], "Buzz: nothing to change.")
            if prompt["kind"] in {"action", "hp", "yesno", "pick", "confirm"}:
                self.assertTrue(prompt["options"], prompt)
            if prompt["kind"] == "action" and prompt.get("side") == "own":
                live = state["live"]
                # The advice is on the page when the player is asked, and it is the marked button.
                self.assertEqual(live["advice"]["action"], next(o["label"] for o in prompt["options"] if o["default"]))
                self.assertEqual(len(live["board"]["sides"][0]["party"]), 3)
                live_seen = True
            self.assertEqual(self.post({"id": prompt["id"], "text": self.answer_for(prompt)}), 200)
        state = json.loads(self.get("/api/state")[1])
        self.assertIsNone(state["error"], state["error"])
        self.assertTrue(live_seen)
        self.assertTrue({"start", "action", "confirm"} <= set(kinds))
        records = [json.loads(line) for line in (self.folder / "mirror-log.jsonl").read_text(encoding="utf-8").splitlines()]
        result = next(record for record in records if record["type"] == "result")
        self.assertEqual(json.loads(self.get("/api/live")[1])["live"]["result"]["deaths"], result["deaths"])
        self.assertEqual(fight_status(self.folder), "finished")
        dead = parse_resources((self.folder.parent / "resources.txt").read_text(encoding="utf-8")).dead
        names = {"Yanmega": "Buzz", "Palpitoad": "Toad", "Fletchinder": "Fletchinder"}
        self.assertEqual(set(dead), {names[species] for species in result["deaths"]})
        if result["deaths"]:
            self.assertEqual(records[-1]["type"], "recorded")


if __name__ == "__main__":
    unittest.main()


class HubTests(unittest.TestCase):
    """The run overview: the box, the fights, the export through the mGBA script, and one
    fight after another on the same server."""

    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.folder = real_fight_folder(Path(self.root.name))
        self.run = self.folder.parent
        (self.run / "box.txt").write_text(BOX, encoding="utf-8")
        self.hub = RunHub(self.run, ai_samples=20)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.hub))
        threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.hub.close()
        self.root.cleanup()

    def get(self, path: str):
        with urllib.request.urlopen(self.base + path, timeout=30) as response:
            body = response.read()
            return json.loads(body) if path.startswith("/api/") else body.decode("utf-8")

    def act(self, payload: dict) -> tuple[int, dict]:
        request = urllib.request.Request(self.base + "/api/hub", data=json.dumps(payload).encode(),
                                         headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def wait(self, test, what: str, seconds: float = 60):
        deadline = time.time() + seconds
        while time.time() < deadline:
            value = test()
            if value:
                return value
            time.sleep(0.05)
        self.fail(f"no {what} within {seconds} s")

    def test_the_overview_lists_the_box_and_every_fight(self):
        self.assertIn("Real run", self.get("/"))
        self.assertIn("Stop the fight", self.get("/fight"))
        state = self.get("/api/hub")
        self.assertEqual([unit["key"] for unit in state["fights"]][:2], ["fight01", "fight02"])
        card = next(unit for unit in state["fights"] if unit["key"] == "fight12")
        variant = card["variants"][0]
        self.assertEqual((variant["folder"], variant["planned"], variant["status"]), ("fight12", True, "new"))
        self.assertEqual(variant["predicted"], {"win": 0.9, "deathless": 0.6})
        # The bag from the campaign data: nothing to spend before fight 8, Heart Scales and TMs by fight 12.
        self.assertFalse(state["fights"][0]["bag"]["spendable"])
        self.assertEqual((card["bag"]["heart_scales"], card["bag"]["tms"]), (2, ["Defog", "Flash", "Rock Blast"]))
        self.assertEqual([m["nickname"] or m["species"] for m in state["box"]["members"]], ["Fletchinder", "Toad", "Buzz"])
        self.assertFalse(state["script"])
        self.assertIsNone(state["active"])
        self.assertTrue((self.run / "battle-hp.lua").exists())
        # With no fight open the fight routes answer that, and the overlay shows nothing.
        self.assertEqual(self.get("/api/state")["phase"], "none")
        self.assertEqual(self.get("/api/live")["live"], {})

    def test_the_overview_writes_run_json_and_follows_an_optional_fight_put_off(self):
        # Written with today's values on the first start; the script copy has them filled in.
        self.assertEqual(replace(load_settings(self.run), source=None), RunSettings())
        script = (self.run / "battle-hp.lua").read_text(encoding="utf-8")
        self.assertIn("local PLAYER_PARTY = 0x02023A98 --", script)
        state = self.get("/api/hub")
        self.assertEqual(state["settings"]["exporter"], ["printPartyStatus", "getEncounters", "getHiddens"])
        self.assertTrue(state["settings"]["default_emulator"])
        gavi = next(unit for unit in state["fights"] if unit["key"] == "fight18")
        self.assertEqual((gavi["cap"], gavi["after"], gavi["optional"]), (17, None, True))
        # A Gavi plan made in his place, then the Museum won: Gavi is now fought after it, under cap 21,
        # and his plan says it was made under 17.
        planned = real_fight_folder(Path(self.root.name) / "other", unit="fight18")
        planned.rename(self.run / "fight18")
        real = json.loads((self.run / "fight18" / "real.json").read_text(encoding="utf-8"))
        (self.run / "fight18" / "real.json").write_text(json.dumps(real | {"level_cap": 17, "played_after": None}),
                                                         encoding="utf-8")
        museum = self.run / "fight19-20"
        museum.mkdir()
        (museum / "real.json").write_text(json.dumps({"unit": "fight19-20", "spent": {}}), encoding="utf-8")
        (museum / "mirror-log.jsonl").write_text('{"type": "result", "won": true, "deaths": []}\n', encoding="utf-8")
        state = self.get("/api/hub")
        gavi = next(unit for unit in state["fights"] if unit["key"] == "fight18")
        self.assertEqual((gavi["cap"], gavi["after"]), (21, 20))
        self.assertEqual(gavi["variants"][0]["cap"], 17)
        self.assertIn("the Rare Candy only once Camper Gavi (fight 18) is beaten", gavi["bag"]["note"])
        self.assertEqual(next(unit for unit in state["fights"] if unit["key"] == "fight21")["cap"], 21)
        # A run.json entry that does not fit is shown on the fight's row, not a broken page.
        hub = RunHub(self.run, ai_samples=20, bars="off", settings=RunSettings(played_after={19: 21}))
        museum_row = next(unit for unit in hub.state()["fights"] if unit["key"] == "fight19-20")
        self.assertIn("not optional", museum_row["error"])

    def test_an_export_is_asked_of_the_script_and_answered(self):
        self.assertEqual(request_export(self.run, timeout=1)[0], False)
        (self.run / "battle-hp-alive.txt").write_text("60\n", encoding="utf-8")

        def script() -> None:  # what battle-hp.lua does once a second
            request = self.run / "export-request.txt"
            self.wait(request.exists, "request", 10)
            token = request.read_text(encoding="utf-8").splitlines()[0]
            (self.run / "box.txt").write_text(BOX.replace("Level: 21", "Level: 22"), encoding="utf-8")
            (self.run / "export-done.txt").write_text(f"{token}\nok\n", encoding="utf-8")
            request.unlink()

        threading.Thread(target=script, daemon=True).start()
        status, answer = self.act({"action": "export"})
        self.assertEqual((status, answer["ok"]), (200, True))
        state = self.wait(lambda: (lambda s: s if s["export"]["state"] != "working" else None)(self.get("/api/hub")),
                          "export answer", 15)
        self.assertEqual(state["export"]["state"], "ok")
        self.assertEqual({m["level"] for m in state["box"]["members"]}, {22})

    def test_a_fight_is_opened_stopped_and_opened_again(self):
        self.assertEqual(self.act({"action": "play", "folder": "fight99"})[0], 409)
        self.assertEqual(self.act({"action": "play", "folder": "fight12"})[0], 200)
        state = self.wait(lambda: (lambda s: s if s["prompt"] else None)(self.get("/api/state")), "start card")
        self.assertEqual((state["hub"], state["session"], state["prompt"]["kind"]), (True, 1, "start"))
        # The script is not running: the box is not exported, the last box.txt is checked.
        self.assertTrue(any(line.startswith("Box not exported") for line in state["lines"]))
        self.assertEqual(self.act({"action": "play", "folder": "fight12"})[0], 409)  # one fight at a time
        self.assertEqual(self.act({"action": "stop"})[0], 200)
        state = self.wait(lambda: (lambda s: s if s["phase"] == "ended" else None)(self.get("/api/state")), "stop")
        self.assertTrue(any(line.startswith("Stopped.") for line in state["lines"]))
        self.assertEqual(self.get("/api/hub")["active"], {"folder": "fight12", "phase": "ended"})
        self.assertEqual(self.act({"action": "play", "folder": "fight12"})[0], 200)
        self.assertEqual(self.get("/api/state")["session"], 2)

    def test_the_open_fights_questions_are_answered_through_the_overview(self):
        # The fight page posts its answers to /api/answer; with the overview the open fight takes them.
        def answer(text: str) -> int:
            prompt = self.get("/api/state")["prompt"]
            request = urllib.request.Request(self.base + "/api/answer", data=json.dumps({"id": prompt["id"], "text": text}).encode(),
                                             headers={"Content-Type": "application/json"}, method="POST")
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    return response.status
            except urllib.error.HTTPError as error:
                return error.code

        self.assertEqual(self.act({"action": "play", "folder": "fight12"})[0], 200)
        first = self.wait(lambda: (lambda s: s if s["prompt"] else None)(self.get("/api/state")), "start card")
        exported = sum(line.startswith("Box not exported") for line in first["lines"])
        self.assertEqual([o["label"] for o in first["prompt"]["options"]][-1], "Reload box")
        self.assertEqual(answer("check"), 200)  # "Reload box": exports and checks once more
        again = self.wait(lambda: (lambda s: s if s["prompt"] and s["prompt"]["id"] != first["prompt"]["id"] else None)(
            self.get("/api/state")), "the start card again")
        self.assertEqual(sum(line.startswith("Box not exported") for line in again["lines"]), exported + 1)
        self.assertEqual(again["prompt"]["kind"], "start")
        self.assertEqual(answer(""), 200)  # start the fight
        turn = self.wait(lambda: (lambda s: s if s["prompt"] and s["prompt"]["kind"] != "start" else None)(
            self.get("/api/state")), "the first question of the fight")
        self.assertEqual(turn["prompt"]["kind"], "action")
        self.assertEqual(self.act({"action": "stop"})[0], 200)

    def test_the_overlays_follow_the_page_in_front(self):
        # Between fights, for the overlays, is the overview in front in the browser.
        self.assertEqual(self.get("/api/live")["view"], "overview")
        self.get("/api/state?since=0&page=fight")
        self.assertEqual(self.get("/api/live")["view"], "fight")
        self.assertEqual(self.get("/api/state")["view"], "fight")
        self.get("/api/hub")  # an overview in a hidden tab says nothing
        self.assertEqual(self.get("/api/live")["view"], "fight")
        self.get("/api/hub?page=overview")
        self.assertEqual(self.get("/api/state")["view"], "overview")
        self.get("/api/hub?page=elsewhere")
        self.assertEqual(self.get("/api/live")["view"], "overview")

    def test_the_run_so_far_for_the_strip(self):
        summary = self.get("/api/run")
        self.assertEqual((summary["units"], summary["open"], summary["done"], summary["deaths"]), (26, None, 0, 0))
        # Between fights: the fight planned last and not yet played is the one the run is heading for.
        self.assertEqual((summary["next"]["index"], summary["next"]["planned"], summary["next"]["predicted"]),
                         (12, True, {"win": 0.9, "deathless": 0.6}))
        # Fight 12 played to its end, one death; its plan expected 0.5 deaths per battle (the fixture's score).
        (self.folder / "mirror-log.jsonl").write_text(
            json.dumps({"type": "result", "won": True, "deaths": ["Yanmega"]}) + "\n", encoding="utf-8")
        summary = self.get("/api/run")
        self.assertEqual((summary["done"], summary["deaths"], summary["expected"]), (1, 1, 0.5))
        # Fight 12 played, nothing else planned: the first fight not yet played that is not optional.
        self.assertEqual((summary["next"]["key"], summary["next"]["planned"]), ("fight01", False))
        self.assertEqual(self.act({"action": "play", "folder": "fight12"})[0], 200)
        summary = self.get("/api/run")
        self.assertEqual(summary["open"], {"index": 12, "key": "fight12", "cap": 17})
        self.assertIn("simulated battles", self.get("/overlay?layout=strip"))

    def test_the_between_fights_card_is_read_from_the_run_folder(self):
        # one page for every fight; the catches and their places, the preparation, the plan, notes.
        (self.run / "encounters.txt").write_text(
            "location, mon, ability, nature, HP, Atk, Def, SpA, SpD, Spe, Move1, Move2, Move3, Move4\n"
            "ROUTE_104, Fletchinder, Flame Body, Hardy, 15, 15, 15, 15, 15, 15, Tackle, , , \n"
            "LITTLEROOT_TOWN, Palpitoad, Swift Swim, Hardy, 15, 15, 15, 15, 15, 15, Tackle, , , \n"
            "FATEFUL_ENCOUNTER, Yanmega, Speed Boost, Hardy, 15, 15, 15, 15, 15, 15, Tackle, , , \n", encoding="utf-8")
        card = self.get("/api/card?fight=fight12")
        self.assertEqual((card["fight"]["index"], card["fight"]["units"], card["fight"]["cap"]), (12, 26, 17))
        self.assertNotIn("previous", card)  # no fight played before it in this run
        self.assertEqual([(m["nickname"] or m["species"], m["place"]) for m in card["caught"]],
                         [("Fletchinder", "Route 104"), ("Toad", "Littleroot Town"), ("Buzz", "the starter")])
        # the method where the encounter tables allow only one (an evolved catch: not in the table).
        self.assertEqual([m["method"] for m in card["caught"]], [None, None, None])
        self.assertEqual((encounter_method("ROUTE_103", "Seedot"), encounter_method("LITTLEROOT_TOWN", "Surskit")),
                         ("grass", "Super Rod"))
        self.assertIsNone(encounter_method("ROUTE_103", "Lotad"))  # in the grass and in the water there
        self.assertEqual(encounter_method("ROUTE_101", "Zigzagoon-Galar"), "grass")  # the table's Zigzagoon-G
        self.assertIsNone(encounter_method("FATEFUL_ENCOUNTER", "Chimchar"))
        self.assertEqual(card["preparation"], [{"name": "Buzz", "steps": [], "moves": []}])
        self.assertEqual((card["uses"], card["team"][0]["nickname"]), ("nothing", "Buzz"))
        self.assertEqual(card["predicted"], {"win": 0.9, "deathless": 0.6})
        self.assertEqual(self.act({"action": "notes", "folder": "fight12", "text": "Route 104 by Super Rod"})[0], 200)
        self.assertEqual(self.get("/api/card?fight=fight12")["notes"], "Route 104 by Super Rod")
        self.assertEqual(self.act({"action": "notes", "folder": "../elsewhere", "text": "x"})[0], 409)
        # Without a fight named and none open: the fight the run is heading for, here the planned one.
        first = self.get("/api/card")
        self.assertEqual((first["fight"]["key"], first["planned"]), ("fight12", True))
        self.assertIn("Between fights", self.get("/card"))
        self.assertIn("RunEgg", self.get("/overlay/egg.js"))

    def test_the_reminders_list_what_the_game_has_made_available(self):
        # before the fight the run is heading for (here the planned fight 12), every place and resource
        # the planner counts for it, with where to find it; a place with a catch is done, a ticked item too.
        (self.run / "encounters.txt").write_text(
            "location, mon, ability, nature, HP, Atk, Def, SpA, SpD, Spe, Move1, Move2, Move3, Move4\n"
            "ROUTE_104, Ekans, Intimidate, Hardy, 15, 15, 15, 15, 15, 15, Wrap, , , \n"
            "FATEFUL_ENCOUNTER, Chimchar, Blaze, Hardy, 15, 15, 15, 15, 15, 15, Scratch, , , \n", encoding="utf-8")
        collect = self.get("/api/hub")["collect"]
        self.assertEqual(collect["fight"]["key"], "fight12")
        places = {entry["place"]: entry for entry in collect["encounters"]}
        self.assertEqual((places["Route 104 (South)"]["caught"], places["Route 104 (South)"]["methods"]),
                         ("Ekans", ["grass", "Super Rod"]))
        self.assertIsNone(places["Route 102"]["caught"])
        self.assertEqual(places["Granite Cave"]["methods"], ["in the cave"])
        self.assertNotIn("Slateport City", places)  # only after fight 17
        items = {item["id"]: item for item in collect["items"]}
        self.assertEqual((items["R041a"]["name"], items["R041a"]["place"], items["R041a"]["how"]),
                         ("Oran Berry tree", "Route 102", "Harvest the tree"))
        self.assertEqual(items["R025"]["name"], "TM45 Rock Blast")
        self.assertNotIn("R032", items)  # the Slateport tutor, after fight 17
        self.assertTrue(all(item["new"] for item in items.values()))  # no fight played yet in this run
        self.assertEqual(self.act({"action": "collect", "id": "R041a"})[0], 200)
        self.assertIsNotNone({i["id"]: i for i in self.get("/api/hub")["collect"]["items"]}["R041a"]["ticked"])
        self.assertEqual(self.act({"action": "collect", "id": "R041a", "done": False})[0], 200)
        self.assertIsNone({i["id"]: i for i in self.get("/api/hub")["collect"]["items"]}["R041a"]["ticked"])
        self.assertEqual(self.act({"action": "collect", "id": "nothing-like-it"})[0], 409)

    def test_the_card_shows_the_plan_and_records_when_it_was_on_air(self):
        # the plan as chapter 6's plan card shows it, from the planner's plan.txt.
        import os
        from unittest import mock

        plan_file = self.folder / "plan.txt"
        plan_file.write_text(
            "Lead: Corvisquire\n"
            "Answers (switched in when that opponent enters, and sent in after a faint while it is out):\n"
            "  Lopunny -> Drednaw, then Prinplup\n"
            "Matchup orders:\n"
            "  Drednaw vs Lopunny: open with Head Smash; then Rock Blast\n"
            "Everything else: take a sure KO when moving first; otherwise use the highest expected-damage move.\n",
            encoding="utf-8")
        card = self.get("/api/card?fight=fight12")
        self.assertEqual(card["plan"]["lead"], "Corvisquire")
        self.assertEqual(card["plan"]["answers"], [["Lopunny", "Drednaw, then Prinplup"]])
        self.assertTrue(card["plan"]["answers_note"].startswith("switched in when"))
        self.assertEqual(card["plan"]["orders"], [["Drednaw vs Lopunny", "open with Head Smash; then Rock Blast"]])
        self.assertTrue(card["plan"]["rest"].startswith("take a sure KO"))
        self.assertEqual((card["plan"]["other"], card["override"]), ([], False))
        variant = lambda: self.get("/api/hub")["fights"][11]["variants"][0]  # noqa: E731
        # Shown in an ordinary browser: nothing is recorded, and Play will ask.
        self.get("/api/card")
        self.assertIsNone(variant()["card_shown"])
        # On air in OBS for long enough in a row: recorded in the fight folder, with the plan it showed.
        with mock.patch("team_composition.real_run_app.CARD_SECONDS", 0.2):
            self.get("/api/card?onair=1")
            self.assertFalse((self.folder / "card-shown.json").exists())  # not yet long enough
            time.sleep(0.3)
            self.get("/api/card?onair=1")
        self.assertGreaterEqual(variant()["card_shown"], 0.2)
        # A new plan needs showing again.
        stamp = plan_file.stat().st_mtime + 5
        os.utime(plan_file, (stamp, stamp))
        self.assertIsNone(variant()["card_shown"])

    def test_a_planning_is_followed_by_its_process_and_log(self):
        import os

        self.assertTrue(pid_alive(os.getpid()))
        self.assertFalse(pid_alive(2 ** 22 + 1))
        (self.run / "plan-fight02.log").write_text("[fight02 real box] Youngster Calvin\nround 1: moves\n", encoding="utf-8")
        (self.run / "planning.json").write_text(json.dumps({
            "pid": os.getpid(), "key": "fight02", "fight": 2, "spend": "", "log": "plan-fight02.log",
            "started": time.time(),
        }), encoding="utf-8")
        planning = self.get("/api/hub")["planning"]
        self.assertEqual((planning["running"], planning["key"]), (True, "fight02"))
        self.assertEqual(planning["log"][-1], "round 1: moves")
        status, answer = self.act({"action": "plan", "fight": 3})
        self.assertEqual((status, answer["message"]), (409, "another fight is being planned"))


DEAD_PID = 2 ** 22 + 1  # a process id that does not run


def planned_folder(folder: Path, deathless: float, battles: int = 1000) -> None:
    """A fight folder as `run_real_fight.py` leaves it, as far as the spending rule reads it."""

    folder.mkdir(parents=True, exist_ok=True)
    (folder / "results.json").write_text(json.dumps({
        "final_deathless": deathless, "reports": [{}, {"score": {"battles": battles, "win_rate": 1.0}}],
    }), encoding="utf-8")
    (folder / "real.json").write_text(json.dumps({"spent": {}, "spend": ["heart-scales", "tms", "rare-candy"]
                                                  if folder.name.endswith("-spend") else []}), encoding="utf-8")


class SpendRuleTests(unittest.TestCase):
    """spend only to fix a fight that is not safe without it."""

    def choice(self, plain: float | None, spend: float | None, spendable: bool = True, threshold: float = 0.95):
        with tempfile.TemporaryDirectory() as root:
            run = Path(root)
            if plain is not None:
                planned_folder(run / "fight12", plain)
            if spend is not None:
                planned_folder(run / "fight12-spend", spend)
            return spend_choice(run, "fight12", threshold, spendable)

    def test_the_may_spend_plan_only_fixes_an_unsafe_fight_by_more_than_two_standard_errors(self):
        self.assertIsNone(self.choice(None, None))
        fixed = self.choice(0.90, 0.97)
        self.assertEqual(fixed["folder"], "fight12-spend")
        self.assertAlmostEqual(fixed["se"], math.sqrt(0.9 * 0.1 / 1000 + 0.97 * 0.03 / 1000))
        self.assertIn("spending lifts no death from 90.0% to 97.0%", fixed["reason"])
        # Within two standard errors (+1 point, 2 SE = 2.7 points): the bag is kept.
        close = self.choice(0.90, 0.91)
        self.assertEqual(close["folder"], "fight12")
        self.assertIn("not more than 2 SE", close["reason"])
        # Safe without spending: nothing to fix, whatever spending would add.
        self.assertEqual(self.choice(0.96, 1.0)["folder"], "fight12")
        self.assertEqual(self.choice(0.96, 1.0, threshold=0.99)["folder"], "fight12-spend")
        self.assertEqual(self.choice(0.90, 0.97, spendable=False)["folder"], "fight12")
        # One plan so far: it is the one to play, and the reason says what comes next.
        self.assertIn("the may-spend plan is due", self.choice(0.90, None)["reason"])
        self.assertIn("nothing to spend", self.choice(0.90, None, spendable=False)["reason"])
        self.assertEqual(self.choice(None, 0.9)["folder"], "fight12-spend")


class RecordingHub(RunHub):
    """The run overview with a stand-in for `run_real_fight.py`: each launch writes the fight's folder with
    the given share of battles won without a death and returns a process id that does not run."""

    def __init__(self, run: Path, outcomes: dict[str, float], **options) -> None:
        self.outcomes, self.launched = outcomes, []
        super().__init__(run, ai_samples=20, bars="off", **options)

    def launch(self, command, log):
        self.launched.append(list(command))
        key = next(unit["key"] for unit in self.units if int(command[command.index("--fight") + 1]) in unit["fights"])
        folder = key + ("-spend" if "--spend" in command else "")
        if folder in self.outcomes:
            planned_folder(self.run / folder, self.outcomes[folder])
        log.write_text("planned\n", encoding="utf-8")
        return DEAD_PID


class SpendChainTests(unittest.TestCase):
    """the overview's Plan plans without spending, then the may-spend variant where the rule says so,
    also when the app was closed in between."""

    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.run = Path(self.root.name) / "real-run"
        self.run.mkdir()
        (self.run / "box.txt").write_text(BOX, encoding="utf-8")
        (self.run / "resources.txt").write_text(TEMPLATE, encoding="utf-8")

    def tearDown(self):
        self.root.cleanup()

    def planning(self) -> dict:
        return json.loads((self.run / "planning.json").read_text(encoding="utf-8"))

    def test_an_unsafe_fight_with_a_bag_gets_its_may_spend_plan_and_the_better_one_is_recommended(self):
        hub = RecordingHub(self.run, {"fight12": 0.80, "fight12-spend": 0.95})
        self.assertEqual(hub.act({"action": "plan", "fight": 12}), (True, "planning fight12"))
        self.assertEqual(self.planning()["chain"], {"state": "waiting", "threshold": 0.95})
        self.assertNotIn("--spend", hub.launched[0])
        state = hub.state()  # the first plan has ended: the rule's second step starts
        self.assertEqual(hub.launched[1][-2:], ["--spend", "all"])
        self.assertEqual((self.planning()["spend"], self.planning()["chain"]["state"]), ("all", "second"))
        self.assertIn("below 95%", self.planning()["chain"]["reason"])
        card = next(unit for unit in hub.state()["fights"] if unit["key"] == "fight12")
        self.assertEqual(card["recommendation"]["folder"], "fight12-spend")
        self.assertEqual([variant["folder"] for variant in card["variants"]], ["fight12", "fight12-spend"])
        self.assertEqual(len(hub.launched), 2)  # nothing more is due
        self.assertNotIn("Plan (may spend)", (Path(__file__).with_name("real_run_hub.html")).read_text(encoding="utf-8"))
        self.assertTrue(state["planning"]["chain"])

    def test_a_safe_fight_or_an_empty_bag_stops_after_the_first_plan(self):
        hub = RecordingHub(self.run, {"fight12": 0.97, "fight02": 0.50})
        hub.act({"action": "plan", "fight": 12})
        hub.state()
        self.assertEqual(len(hub.launched), 1)
        self.assertEqual(self.planning()["chain"]["state"], "done")
        self.assertIn("no spending needed", self.planning()["chain"]["reason"])
        hub.act({"action": "plan", "fight": 2})  # nothing to spend before fight 8
        hub.state()
        self.assertEqual(len(hub.launched), 2)
        self.assertIn("holds nothing to spend", self.planning()["chain"]["reason"])
        # A first plan that did not finish starts nothing.
        hub.act({"action": "plan", "fight": 13})
        hub.state()
        self.assertEqual((len(hub.launched), self.planning()["chain"]["state"]), (3, "stopped"))

    def test_the_second_step_survives_a_restart_and_follows_run_json(self):
        # The app was closed while the first plan ran; the old may-spend folder is planned again.
        planned_folder(self.run / "fight12", 0.80)
        planned_folder(self.run / "fight12-spend", 0.85)
        (self.run / "planning.json").write_text(json.dumps({
            "pid": DEAD_PID, "key": "fight12", "fight": 12, "spend": "", "log": "plan-fight12.log",
            "started": time.time(), "command": [], "chain": {"state": "waiting", "threshold": 0.95},
        }), encoding="utf-8")
        hub = RecordingHub(self.run, {"fight12-spend": 0.99})
        hub.state()
        self.assertEqual(hub.launched[0][-3:], ["--spend", "all", "--replan"])
        # run.json's threshold: at 75% the same plan is safe enough.
        (self.run / "run.json").write_text(json.dumps({"spend_threshold": 0.75}), encoding="utf-8")
        hub = RecordingHub(self.run, {"fight12": 0.80})
        hub.act({"action": "plan", "fight": 12, "replan": True})
        hub.state()
        self.assertEqual((len(hub.launched), self.planning()["chain"]["state"]), (1, "done"))
        self.assertEqual(self.planning()["chain"]["threshold"], 0.75)
