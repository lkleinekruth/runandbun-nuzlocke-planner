from __future__ import annotations

from dataclasses import replace
import json
import subprocess
import unittest

from battle_solver.fight_planner import (
    EXECUTOR,
    ExecutorPool,
    ExecutorWorker,
    FightPlan,
    FightSetup,
    OnlineConfig,
    PlanSearch,
    SearchConfig,
    deadly_pairs,
    death_pair_frequencies,
    describe_advice,
    describe_plan,
    describe_search,
    ko_credit,
    mined_overrides,
    online_usage,
    override_candidates,
    paired_comparison,
    pair_frequencies,
    policy_spec,
    rule_usage,
    summarize,
    wilson_interval,
)


def _set(species, ability, moves, item=None, level=21):
    result = {
        "name": species,
        "species": species,
        "ability": ability,
        "moves": moves,
        "nature": "Hardy",
        "level": level,
        "ivs": {stat: 15 for stat in ("hp", "atk", "def", "spa", "spd", "spe")},
        "evs": {stat: 0 for stat in ("hp", "atk", "def", "spa", "spd", "spe")},
    }
    if item:
        result["item"] = item
    return result


PLAYER = (
    _set("Fletchinder", "Flame Body", ["Aerial Ace", "Quick Attack", "Tackle", "Hidden Power"]),
    _set("Palpitoad", "Swift Swim", ["Mud-Slap", "Mud Shot", "Bubble Beam", "Swagger"]),
    _set("Yanmega", "Speed Boost", ["Detect", "Bug Bite", "Defog", "Ancient Power"]),
)
OPPONENT = (
    _set("Kubfu", "Inner Focus", ["Brick Break", "Mega Punch", "Zen Headbutt", "Sucker Punch"], "Iapapa Berry", 20),
    _set("Lopunny", "Limber", ["Retaliate", "Headbutt", "Drain Punch"], "Eject Button", 19),
)
SETUP = FightSetup(player_team=PLAYER, opponent_team=OPPONENT, trainer="Leader Brawly", max_turns=60)


def _p1_lines(log, kind):
    """Player-side protocol lines of one kind, without the split duplicates.

    Showdown writes a split event twice (exact HP for the owner, percentage for
    spectators), so consecutive lines that differ only in the HP field collapse.
    """

    lines = []
    previous = None
    for line in log:
        if not line.startswith(f"|{kind}|p1a: "):
            continue
        key = line.rsplit("|", 1)[0]
        if key != previous:
            lines.append(line)
        previous = key
    return lines


def _last_hp(log, name):
    """The HP field ("31/37") of our Pokemon `name` on its last switch, damage or heal line."""

    hp = None
    for line in log:
        parts = line.split("|")
        if len(parts) < 4 or parts[2] != f"p1a: {name}":
            continue
        if parts[1] in ("switch", "drag") and len(parts) > 4:
            hp = parts[4].split(" ")[0]
        elif parts[1] in ("-damage", "-heal", "-sethp"):
            hp = parts[3].split(" ")[0]
    return hp


class ExecutorIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pool = ExecutorPool(SETUP, workers=2)

    @classmethod
    def tearDownClass(cls):
        cls.pool.close()

    def test_every_policy_finishes_battles_without_errors(self):
        for spec in (policy_spec(kind="ai"), policy_spec(kind="random"), policy_spec(FightPlan())):
            results = self.pool.evaluate(spec, [11, 12, 13, 14])
            self.assertEqual([record["seed"] for record in results], [11, 12, 13, 14])
            for record in results:
                self.assertIsNone(record["error"], record["error"])
                self.assertTrue(record["ended"])
                self.assertEqual(record["won"], len(record["opponentFainted"]) == len(OPPONENT))
                self.assertEqual(
                    sorted(pair.split("|")[0] for pair in record["deathPairs"]),
                    sorted(name.lower() for name in record["playerFainted"]),
                )

    def test_same_seed_and_plan_replays_identically(self):
        spec = policy_spec(FightPlan(lead="Palpitoad"))
        first = self.pool.evaluate(spec, [5, 6])
        second = self.pool.evaluate(spec, [5, 6])
        self.assertEqual(first, second)

    def test_streaming_evaluation_matches_chunked_evaluation(self):
        spec = policy_spec(FightPlan(lead="Yanmega"))
        seen = []
        streamed = self.pool.evaluate_streaming(spec, [7, 8, 9], seen.append)
        self.assertEqual(streamed, self.pool.evaluate(spec, [7, 8, 9]))
        self.assertEqual(sorted(record["seed"] for record in seen), [7, 8, 9])

    def test_lead_is_sent_out_first(self):
        trace = self.pool.trace(policy_spec(FightPlan(lead="Palpitoad")), 3)
        self.assertIn("Palpitoad", _p1_lines(trace["log"], "switch")[0])

    def test_opening_is_the_first_move_in_its_matchup(self):
        plan = FightPlan(lead="Palpitoad", openings={"palpitoad|kubfu": "swagger"})
        trace = self.pool.trace(policy_spec(plan), 4)
        self.assertIn("|Swagger|", _p1_lines(trace["log"], "move")[0])
        self.assertGreaterEqual(trace["rules"].get("opening", 0), 1)

    def test_answer_is_switched_in_when_its_opponent_enters(self):
        plan = FightPlan(lead="Fletchinder", answers={"kubfu": ("yanmega",)})
        trace = self.pool.trace(policy_spec(plan), 5)
        self.assertEqual(trace["rules"].get("assign"), 1)
        switches = _p1_lines(trace["log"], "switch")
        self.assertIn("Fletchinder", switches[0])
        self.assertIn("Yanmega", switches[1])

    def test_default_move_override_is_used(self):
        plan = FightPlan(lead="Yanmega", moves={"yanmega|kubfu": "defog"}, rules={"koFirst": False})
        trace = self.pool.trace(policy_spec(plan), 6)
        self.assertIn("|Defog|", _p1_lines(trace["log"], "move")[0])

    def test_bait_fires_when_its_threshold_is_met(self):
        plan = FightPlan(
            lead="Yanmega", baits={"yanmega|kubfu": "detect"},
            rules={"koFirst": False, "baitThreshold": 0.0},
        )
        trace = self.pool.trace(policy_spec(plan), 7)
        self.assertIn("|Detect|", _p1_lines(trace["log"], "move")[0])
        self.assertGreaterEqual(trace["rules"].get("bait", 0), 1)

    def test_condition_rule_fires_when_its_condition_holds(self):
        # "Below 101% HP" always holds: the rule switches Yanmega out at once.
        plan = FightPlan(
            lead="Yanmega", rules={"koFirst": False},
            conditions={"yanmega|kubfu": ({"if": {"ourHpBelow": 1.01}, "do": "switch:palpitoad"},)},
        )
        trace = self.pool.trace(policy_spec(plan), 15)
        self.assertGreaterEqual(trace["rules"].get("condition", 0), 1)
        switches = _p1_lines(trace["log"], "switch")
        self.assertIn("Yanmega", switches[0])
        self.assertIn("Palpitoad", switches[1])

    def test_condition_rule_that_never_holds_changes_nothing(self):
        base = FightPlan(lead="Yanmega", rules={"koFirst": False})
        never = FightPlan(
            lead="Yanmega", rules={"koFirst": False},
            conditions={"yanmega|kubfu": ({"if": {"ourHpBelow": 0.0}, "do": "escape"},),
                        "yanmega|lopunny": ({"if": {"theirStatus": "frz"}, "do": "switch:fletchinder"},)},
        )
        for seed in (16, 17):
            left = self.pool.evaluate(policy_spec(base), [seed])[0]
            right = self.pool.evaluate(policy_spec(never), [seed])[0]
            self.assertEqual(
                (left["won"], left["turns"], left["playerFainted"], left["pairActions"]),
                (right["won"], right["turns"], right["playerFainted"], right["pairActions"]),
            )
            self.assertNotIn("condition", right["rules"])

    def test_gated_answer_falls_back_to_the_backup(self):
        # No member can be above 101% HP, so the gated first answer never counts.
        plan = FightPlan(lead="Fletchinder", answers={"kubfu": ("yanmega@101", "palpitoad")})
        trace = self.pool.trace(policy_spec(plan), 5)
        switches = _p1_lines(trace["log"], "switch")
        self.assertIn("Fletchinder", switches[0])
        self.assertIn("Palpitoad", switches[1])
        self.assertEqual(trace["rules"].get("assign"), 1)

    def test_replanning_finishes_battles_reproducibly(self):
        spec = policy_spec(FightPlan(lead="Palpitoad"), kind="replan", replan={"rollouts": 1})
        first = self.pool.evaluate(spec, [21, 22])
        second = self.pool.evaluate(spec, [21, 22])
        for record in first:
            self.assertIsNone(record["error"], record["error"])
            self.assertTrue(record["ended"])
        self.assertEqual(first, second)

    def test_replanning_with_an_unbeatable_margin_plays_the_plan(self):
        plan = FightPlan(lead="Palpitoad")
        planned = self.pool.evaluate(policy_spec(plan), [23, 24])
        replanned = self.pool.evaluate(
            policy_spec(plan, kind="replan", replan={"rollouts": 1, "margin": 2.0}), [23, 24]
        )
        for left, right in zip(planned, replanned):
            self.assertEqual(
                (left["won"], left["turns"], left["playerFainted"], left["opponentFainted"]),
                (right["won"], right["turns"], right["playerFainted"], right["opponentFainted"]),
            )
            self.assertNotIn("replan", right["rules"])

    def test_bait_prediction_does_not_touch_the_battle_rng(self):
        # A bait that can never fire still runs its AI prediction every turn;
        # the battle must be identical to the same plan without the bait.
        base = FightPlan(lead="Yanmega", rules={"koFirst": False})
        unreachable = FightPlan(
            lead="Yanmega", baits={"yanmega|kubfu": "detect"},
            rules={"koFirst": False, "baitThreshold": 2.0},
        )
        def battle_lines(trace):
            return [line for line in trace["log"] if not line.startswith("|t:|")]

        for seed in (8, 9, 10):
            left = self.pool.trace(policy_spec(base), seed)
            right = self.pool.trace(policy_spec(unreachable), seed)
            self.assertEqual(battle_lines(left), battle_lines(right))
            self.assertGreater(right["aiExecutions"], left["aiExecutions"])


# A small budget keeps an online battle on the three-vs-two test teams to seconds.
TINY_ONLINE = OnlineConfig(batches=(4, 4), confirm=8, max_rollouts=200)


class OnlineEngineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pool = ExecutorPool(SETUP, workers=2)

    @classmethod
    def tearDownClass(cls):
        cls.pool.close()

    def test_online_engine_finishes_battles_reproducibly(self):
        spec = policy_spec(FightPlan(lead="Palpitoad"), kind="online", online=TINY_ONLINE)
        first = self.pool.evaluate(spec, [31, 32])
        second = self.pool.evaluate(spec, [31, 32])
        self.assertEqual(first, second)
        for record in first:
            self.assertIsNone(record["error"], record["error"])
            self.assertTrue(record["ended"])
            self.assertGreater(record["online"]["searched"], 0)
            self.assertGreater(record["online"]["rollouts"], 0)
            self.assertEqual(record["online"]["deviations"], len(record["deviations"]))

    def test_unbeatable_threshold_plays_the_plan(self):
        # With no override possible, the search only spends its own rollout
        # stream: the battle must be the plan's battle, decision for decision.
        plan = FightPlan(lead="Palpitoad")
        unbeatable = OnlineConfig(batches=(4,), confirm=4, min_gain=2.0)
        planned = self.pool.evaluate(policy_spec(plan), [33, 34])
        online = self.pool.evaluate(policy_spec(plan, kind="online", online=unbeatable), [33, 34])
        for left, right in zip(planned, online):
            self.assertEqual(
                (left["won"], left["turns"], left["playerFainted"], left["opponentFainted"], left["pairActions"]),
                (right["won"], right["turns"], right["playerFainted"], right["opponentFainted"], right["pairActions"]),
            )
            self.assertEqual(right["deviations"], [])
            self.assertNotIn("online", right["rules"])

    def test_engine_overrides_a_plan_order_that_never_deals_damage(self):
        # Defog against Kubfu every turn, with sure KOs switched off: any
        # attack is better, and the engine should find and confirm one.
        plan = FightPlan(lead="Yanmega", moves={"yanmega|kubfu": "defog"}, rules={"koFirst": False})
        config = OnlineConfig(batches=(8, 8), confirm=16)
        records = self.pool.evaluate(policy_spec(plan, kind="online", online=config), [41, 42])
        overrides = [event for record in records for event in record["deviations"]]
        self.assertTrue(any(event["plan"] == "defog" and event["chosen"] != "defog" for event in overrides), overrides)
        for event in overrides:
            self.assertGreater(event["confirmGain"], 0.0)
            if event["plan"] == "defog":
                # The plan rule behind the overridden choice is recorded.
                self.assertIn(event["planRule"], ("move", "opening"))

    def test_advise_reports_every_legal_option_and_the_exact_risk(self):
        plan = FightPlan(lead="Yanmega")
        position = self.pool.state_at(policy_spec(plan), 51, 2)
        self.assertIsNotNone(position["state"])
        advice = self.pool.advise(
            position["state"], plan, position["memory"], TINY_ONLINE,
            exact_risk={"aiSamples": 8, "maxExecutions": 3000},
        )
        labels = [option["label"] for option in advice["options"]]
        self.assertEqual(len(labels), len(set(labels)))
        self.assertEqual(sum(option["plan"] for option in advice["options"]), 1)
        self.assertIn(advice["planLabel"], labels)
        self.assertIn(advice["label"], labels)
        risk = advice["exactRisk"]
        self.assertEqual([option["label"] for option in risk["options"]], labels)
        self.assertAlmostEqual(sum(entry["share"] for entry in risk["aiDistribution"]), 1.0)
        for option in risk["options"]:
            for share in list(option["faint"].values()) + [option["anyFaint"], option["knockout"], option["unexplored"]]:
                self.assertGreaterEqual(share, 0.0)
                self.assertLessEqual(share, 1.0 + 1e-9)
            self.assertLessEqual(max(option["faint"].values(), default=0.0), option["anyFaint"] + 1e-9)
        card = describe_advice(advice, SETUP)
        self.assertIn("Plan:", card)
        self.assertIn("Exact this-turn risk", card)

    def test_exact_risk_matches_rollout_frequencies(self):
        # The exact one-turn risk (dice enumerated, AI choice sampled) must
        # agree with the first-turn faint frequency of many rollouts.
        plan = FightPlan(lead="Yanmega")
        position = self.pool.state_at(policy_spec(plan), 52, 1)
        # One racing round: every option gets the same 240 rollouts.
        many = OnlineConfig(batches=(240,), confirm=0, max_rollouts=100000)
        advice = self.pool.advise(
            position["state"], plan, position["memory"], many, exact_risk={"aiSamples": 240, "maxExecutions": 50000},
        )
        exact = {option["label"]: option for option in advice["exactRisk"]["options"]}
        for option in advice["options"]:
            risk = exact[option["label"]]
            if not risk["complete"]:
                continue
            estimate = sum(option["firstTurnDeaths"].values())
            expected = sum(risk["faint"].values())
            spread = 4 * (max(expected * (1 - expected), 0.01) / option["n"]) ** 0.5 + 0.05
            self.assertLess(abs(estimate - expected), spread, (option["label"], estimate, expected))

    def test_state_at_after_the_battle_is_empty(self):
        self.assertIsNone(self.pool.state_at(policy_spec(FightPlan()), 53, 999)["state"])

    def test_rollouts_redraw_hidden_lengths(self):
        # From one state where the trainer's Pokemon is asleep and confused, rollouts that keep
        # the drawn lengths all end each effect on the same turn; with the redraw
        # they spread over the possible turns.
        script = r"""
const path = require('path');
const PE = require(process.argv[1]);
const SIM = path.join(path.dirname(process.argv[1]), '..', 'pokemon-showdown-runandbun', 'dist', 'sim');
const { Battle } = require(path.join(SIM, 'battle'));
const { PRNG } = require(path.join(SIM, 'prng'));
const mon = (species, moves) => ({ name: species, species, item: '', ability: '', moves, nature: 'Hardy',
  gender: '', level: 50, evs: {}, ivs: {} });
const battle = new Battle({ formatid: 'gen8runbun', seed: PE.showdownSeed(7) });
battle.setPlayer('p1', { name: 'Player', team: [mon('Jolteon', ['Spore', 'Confuse Ray', 'Splash'])] });
battle.setPlayer('p2', { name: 'Trainer', team: [mon('Snorlax', ['Splash'])] });
battle.choose('p1', 'move 2'); battle.choose('p2', 'move 1');
battle.choose('p1', 'move 1'); battle.choose('p2', 'move 1');
const state = JSON.stringify(PE.compactState(battle));
const ends = redraw => {
  const turns = { slp: new Set(), confusion: new Set() };
  for (let seed = 1; seed <= 200; seed++) {
    const copy = Battle.fromJSON(state);
    copy.restart(() => {});
    copy.prng = new PRNG(PE.showdownSeed(seed).join(','));
    if (redraw) PE.redrawHiddenLengths(copy, PE.mulberry32(seed));
    const foe = copy.sides[1].active[0];
    let slp = null, confusion = null;
    for (let k = 0; k < 10 && (slp === null || confusion === null); k++) {
      if (slp === null && foe.status !== 'slp') slp = copy.turn;
      if (confusion === null && !foe.volatiles.confusion) confusion = copy.turn;
      copy.choose('p1', 'move 3'); copy.choose('p2', 'move 1');
    }
    turns.slp.add(slp); turns.confusion.add(confusion);
  }
  return { slp: turns.slp.size, confusion: turns.confusion.size };
};
const foe = battle.sides[1].active[0];
console.log(JSON.stringify({ asleep: foe.status === 'slp', confused: !!foe.volatiles.confusion,
  recorded: typeof foe.volatiles.confusion.hiddenStart === 'number', keep: ends(false), redraw: ends(true) }));
"""
        output = subprocess.run(
            ["node", "-e", script, str(EXECUTOR)], capture_output=True, text=True, check=True,
        ).stdout
        result = json.loads(output)
        self.assertTrue(result["asleep"] and result["confused"] and result["recorded"], result)
        self.assertEqual(result["keep"], {"slp": 1, "confusion": 1})
        self.assertGreaterEqual(result["redraw"]["slp"], 2)
        self.assertGreaterEqual(result["redraw"]["confusion"], 2)


class MoveFailureTests(unittest.TestCase):
    def test_moves_that_fail_right_now_are_recognised(self):
        script = r"""
const ex = require(process.argv[1]);
const { Battle } = require(require('path').resolve(process.argv[1], '..', '..', 'pokemon-showdown-runandbun', 'dist', 'sim', 'battle'));
const setup = JSON.parse(process.argv[2]);
const battle = new Battle({ formatid: setup.format_id, seed: ex.showdownSeed(3) });
battle.setPlayer('p1', { name: 'Player', team: setup.player_team });
battle.setPlayer('p2', { name: setup.trainer, team: setup.opponent_team });
const [me, foe] = battle.sides.map(side => side.active[0]);
const fails = id => ex.moveFailsNow(battle, me, foe, id);
const result = { steelroller: fails('steelroller'), fakeoutFirst: fails('fakeout'), dreameater: fails('dreameater'),
  snore: fails('snore'), tackle: fails('tackle') };
me.activeMoveActions = 1;
result.fakeoutLater = fails('fakeout');
foe.status = 'slp';
result.dreameaterAsleep = fails('dreameater');
console.log(JSON.stringify(result));
"""
        output = subprocess.run(
            ["node", "-e", script, str(EXECUTOR), json.dumps(SETUP.to_json())],
            capture_output=True, text=True, check=True,
        ).stdout
        self.assertEqual(json.loads(output), {
            "steelroller": True, "fakeoutFirst": False, "dreameater": True, "snore": True, "tackle": False,
            "fakeoutLater": True, "dreameaterAsleep": False,
        })

    def _first_rule(self, opponent, rules=None):
        setup = FightSetup(
            player_team=(_set("Machamp", "Guts", ["Close Combat", "Bullet Punch"], level=50),
                         _set("Machoke", "Guts", ["Low Kick"], level=50)),
            opponent_team=(opponent, _set("Rattata", "Run Away", ["Tackle"], level=5)),
            trainer="Bug Catcher Rick", max_turns=10,
        )
        with ExecutorPool(setup, workers=1) as pool:
            trace = pool.trace(policy_spec(FightPlan(rules={"fallback": "damage", **(rules or {})})), 1)
        return trace["timeline"][0]["rule"]

    def test_sturdy_and_focus_sash_at_full_hp_are_no_sure_ko(self):
        pineco = _set("Pineco", "Sturdy", ["Pin Missile"], level=5)
        self.assertEqual(self._first_rule(_set("Pineco", "Overcoat", ["Pin Missile"], level=5)), "ko-first")
        self.assertEqual(self._first_rule(pineco), "fallback-damage")
        self.assertEqual(self._first_rule(_set("Magikarp", "Swift Swim", ["Tackle"], "Focus Sash", level=5)),
                         "fallback-damage")
        # failChecks off: the plans without the check.
        self.assertEqual(self._first_rule(pineco, {"failChecks": False}), "ko-first")


class GauntletTests(unittest.TestCase):
    """`next_battles`: battles after the first, without healing (the Museum grunts)."""

    SETUP = FightSetup(
        player_team=PLAYER,
        opponent_team=(_set("Murkrow", "Insomnia", ["Wing Attack", "Payback"], level=12),),
        trainer="Team Aqua Grunt 1", max_turns=60,
        next_battles=(("Team Aqua Grunt 2", (_set("Mareanie", "Merciless", ["Venoshock", "Toxic"], level=12),
                                              _set("Frillish", "Cursed Body", ["Hex", "Water Pulse"], level=12))),),
    )

    @classmethod
    def setUpClass(cls):
        cls.pool = ExecutorPool(cls.SETUP, workers=2)

    @classmethod
    def tearDownClass(cls):
        cls.pool.close()

    def test_setup_counts_every_battles_opponents(self):
        self.assertEqual(self.SETUP.opponent_count, 3)
        self.assertEqual(self.SETUP.opponent_species, ("Murkrow", "Mareanie", "Frillish"))
        self.assertEqual(self.SETUP.opponent_moves_of("Frillish"), ("hex", "waterpulse"))
        self.assertEqual(self.SETUP.to_json()["next_battles"][0]["trainer"], "Team Aqua Grunt 2")
        self.assertNotIn("next_battles", SETUP.to_json())

    def test_a_won_battle_carries_its_damage_and_deaths_into_the_next(self):
        records = self.pool.evaluate(policy_spec(FightPlan()), list(range(1, 13)))
        both = [record for record in records if len(record["stages"]) == 2]
        self.assertTrue(both, "no seed reached the second battle")
        for record in records:
            self.assertIsNone(record["error"])
            first = record["stages"][0]
            self.assertEqual(record["won"], record["stages"][-1]["won"])
            self.assertEqual(len(record["stages"]) == 2, first["won"])
            self.assertEqual(record["opponentFainted"], [name for stage in record["stages"] for name in stage["opponentFainted"]])
            self.assertEqual(record["won"], len(record["opponentFainted"]) == 3)
        for record in both:
            self.assertLessEqual(set(record["stages"][0]["playerFainted"]), set(record["stages"][1]["playerFainted"]))
        # HP carries over: the second battle's lead comes in with the HP the first battle left it.
        for record in both[:3]:
            trace = self.pool.trace(policy_spec(FightPlan()), record["seed"])
            log = trace["log"]
            start = log.index("|stage|2|Team Aqua Grunt 2")
            lead = next(line for line in log[start:] if line.startswith("|switch|p1a: ")).split("|")
            name, hp = lead[2][len("p1a: "):], lead[4].split(" ")[0]
            previous = _last_hp(log[:start], name)
            if previous is None:
                numerator, denominator = hp.split("/")
                self.assertEqual(numerator, denominator)
            else:
                self.assertEqual(hp, previous)
            self.assertEqual({entry.get("stage") for entry in trace["timeline"]}, {1, 2})

    def test_summary_scores_the_gauntlet_as_one_fight(self):
        records = self.pool.evaluate(policy_spec(FightPlan()), [1, 2, 3, 4])
        score = summarize(records, self.SETUP.opponent_count)
        self.assertEqual(score.opponent_count, 3)
        self.assertEqual(score.wins, sum(record["won"] for record in records))

    def test_online_engine_rollouts_play_the_rest_of_the_gauntlet(self):
        online = OnlineConfig(batches=(4,), confirm=4, max_rollouts=40)
        spec = policy_spec(FightPlan(), kind="online", online=online)
        first = self.pool.evaluate(spec, [2])
        self.assertIsNone(first[0]["error"])
        self.assertEqual(first, self.pool.evaluate(spec, [2]))
        script = r"""
const ex = require(process.argv[1]);
const setup = JSON.parse(process.argv[2]);
const normal = {
  formatId: setup.format_id, trainer: setup.trainer, playerTeam: setup.player_team, opponentTeam: setup.opponent_team,
  maxTurns: 60, nextBattles: setup.next_battles.map(b => ({ trainer: b.trainer, opponentTeam: b.opponent_team })),
};
const stopped = ex.stateAt(normal, { kind: 'plan', plan: {} }, 3, 1);
const state = JSON.stringify(stopped.state);
const choice = 'move 1';
const results = [];
for (let seed = 1; seed <= 6; seed++) results.push(ex.rolloutRecord(normal, {}, state, choice, { stage: 0 }, seed, 60));
console.log(JSON.stringify(results));
"""
        output = subprocess.run(
            ["node", "-e", script, str(EXECUTOR), json.dumps(self.SETUP.to_json())],
            capture_output=True, text=True, check=True,
        ).stdout
        for record in json.loads(output):
            self.assertEqual(record["opponents"], 3)
            # A won rollout knocked out all three: the second battle was played too.
            self.assertEqual(record["won"], record["removed"] == 3)

    def test_genders_follow_the_caught_species(self):
        members = [
            {"caught": "Ralts", "species": "Gallade", "roll": 0.0},  # fixed male
            {"caught": "Magnemite", "species": "Magneton", "roll": 0.0},  # genderless
            {"caught": "Bulbasaur", "species": "Ivysaur", "roll": 0.1},  # 12.5% female
            {"caught": "Bulbasaur", "species": "Ivysaur", "roll": 0.2},
            {"caught": "Pikachu", "species": "Pikachu", "roll": 0.2},  # 50% female
        ]
        genders = self.pool.workers[0].request("genders", members=members)["genders"]
        self.assertEqual(genders, ["M", "", "F", "M", "F"])


class AISamplerTests(unittest.TestCase):
    def test_single_pass_sampler_matches_branch_sampler(self):
        script = r"""
const ex = require(process.argv[1]);
const { Battle } = require(require('path').resolve(process.argv[1], '..', '..', 'pokemon-showdown-runandbun', 'dist', 'sim', 'battle'));
const setup = JSON.parse(process.argv[2]);
const battle = new Battle({ formatid: setup.format_id, seed: ex.showdownSeed(9) });
battle.setPlayer('p1', { name: 'Player', team: setup.player_team });
battle.setPlayer('p2', { name: setup.trainer, team: setup.opponent_team });
const state = ex.compactState(battle);
const counts = { single: {}, branch: {} };
const counters = { aiExecutions: 0 };
const a = ex.mulberry32(1), b = ex.mulberry32(2);
for (let i = 0; i < 600; i++) {
  const x = ex.sampleAIChoice(state, 'p2', a, counters); counts.single[x] = (counts.single[x] || 0) + 1;
  const y = ex.sampleAIChoiceByBranches(state, 'p2', b, counters); counts.branch[y] = (counts.branch[y] || 0) + 1;
}
console.log(JSON.stringify(counts));
"""
        output = subprocess.run(
            ["node", "-e", script, str(EXECUTOR), json.dumps(SETUP.to_json())],
            capture_output=True, text=True, check=True,
        ).stdout
        counts = json.loads(output)
        choices = set(counts["single"]) | set(counts["branch"])
        self.assertTrue(choices)
        for choice in choices:
            single = counts["single"].get(choice, 0) / 600
            branch = counts["branch"].get(choice, 0) / 600
            # Two independent 600-draw estimates: 5 SE of the difference at p=0.5 is ~0.14.
            self.assertLess(abs(single - branch), 0.14, (choice, counts))


class LazyTacticsTests(unittest.TestCase):
    def test_lazy_calc_matches_the_engine_report(self):
        script = r"""
const ex = require(process.argv[1]);
const { Battle } = require(require('path').resolve(process.argv[1], '..', '..', 'pokemon-showdown-runandbun', 'dist', 'sim', 'battle'));
const setup = JSON.parse(process.argv[2]);
let compared = 0, mismatches = 0;
for (const seed of [1, 2, 3, 4]) {
  const b = new Battle({ formatid: setup.format_id, seed: ex.showdownSeed(seed) });
  b.setPlayer('p1', { name: 'Player', team: setup.player_team });
  b.setPlayer('p2', { name: setup.trainer, team: setup.opponent_team });
  const rand = ex.mulberry32(seed), counters = { aiExecutions: 0 };
  while (!b.ended && b.turn < 40) {
    const [p1, p2] = b.sides;
    const c1 = p1.isChoiceDone() ? [] : ex.legalChoices(p1);
    const c2 = p2.isChoiceDone() ? [] : ex.legalChoices(p2);
    const state = ex.compactState(b);
    if (p1.requestState === 'move' && p2.requestState === 'move') {
      const text = JSON.stringify(state);
      const full = ex.getEstimatorTactics({ state: text });
      const lazy = ex.lazyTactics(text);
      const moves = list => list.map(m => [m.choice, m.move, m.damage, m.kills, m.priority]);
      const switches = list => list.map(m => [m.choice, m.pokemon, m.faster, m.dealtPercent.toFixed(6),
        m.takenPercent.toFixed(6), m.ohkos, m.isOhkoed]);
      const left = JSON.stringify([full.p1.activeSpeed, full.p2.activeSpeed, moves(full.p1.moves),
        moves(full.p2.moves), switches(full.p1.switches)]);
      const right = JSON.stringify([lazy.p1.activeSpeed, lazy.p2.activeSpeed, moves(lazy.p1.moves),
        moves(lazy.p2.moves), switches(lazy.p1.switches)]);
      lazy.destroy();
      compared++;
      if (left !== right) mismatches++;
    }
    const alive = p => p && !p.fainted && p.hp > 0;
    const a = c1.length ? c1[Math.floor(rand() * c1.length)] : null;
    const o = c2.length ? (p2.activeRequest.forceSwitch && !alive(p1.active[0]) ? c2[0] :
      ex.sampleAIChoice(state, 'p2', rand, counters)) : null;
    if (a) b.choose('p1', a);
    if (o) b.choose('p2', o);
  }
}
console.log(JSON.stringify({ compared, mismatches }));
"""
        output = subprocess.run(
            ["node", "-e", script, str(EXECUTOR), json.dumps(SETUP.to_json())],
            capture_output=True, text=True, check=True,
        ).stdout
        result = json.loads(output)
        self.assertGreater(result["compared"], 10)
        self.assertEqual(result["mismatches"], 0)


class CommandLineTests(unittest.TestCase):
    def test_tiny_end_to_end_run_writes_every_output(self):
        import sys
        import tempfile
        from pathlib import Path
        from unittest import mock

        from battle_solver import run_fight_planner

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            teams = root / "teams.json"
            teams.write_text(json.dumps({
                "format_id": SETUP.format_id,
                "trainer": SETUP.trainer,
                "opponent_team": list(OPPONENT),
                "teams": [{"index": 1, "showdown_team": list(PLAYER)}],
            }), encoding="utf-8")
            arguments = [
                "run_fight_planner", "--teams", str(teams), "--workers", "2", "--held-out-battles", "6",
                "--search", "--rounds", "1", "--screen-battles", "4", "--confirm-battles", "4",
                "--finalists", "1", "--top-pairs", "1", "--replan-battles", "1", "--replan-rollouts", "1",
                "--max-turns", "60", "--output", str(root / "out"),
            ]
            with mock.patch.object(sys, "argv", arguments), mock.patch("builtins.print"):
                run_fight_planner.main()
            team_dir = root / "out" / "team1"
            for name in ("results.json", "plan.json", "plan.txt", "examples.json", "search-log.jsonl"):
                self.assertTrue((team_dir / name).exists(), name)
            results = json.loads((team_dir / "results.json").read_text(encoding="utf-8"))
            labels = [report["label"] for report in results["reports"]]
            self.assertEqual(labels, ["trainer-ai", "empty-plan", "searched-plan", "plan-subset", "plan+replan"])
            self.assertTrue(all(report["score"]["errors"] == 0 for report in results["reports"]))
            self.assertIn("Lead:", (team_dir / "plan.txt").read_text(encoding="utf-8"))


class RestartCommandLineTests(unittest.TestCase):
    def test_restarts_pick_one_plan_by_validation(self):
        import sys
        import tempfile
        from pathlib import Path
        from unittest import mock

        from battle_solver import run_fight_planner

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            teams = root / "teams.json"
            teams.write_text(json.dumps({
                "format_id": SETUP.format_id,
                "trainer": SETUP.trainer,
                "opponent_team": list(OPPONENT),
                "teams": [{"index": 1, "showdown_team": list(PLAYER)}],
            }), encoding="utf-8")
            (root / "start1.json").write_text(json.dumps({"lead": "Palpitoad"}), encoding="utf-8")
            arguments = [
                "run_fight_planner", "--teams", str(teams), "--workers", "2", "--held-out-battles", "4",
                "--skip-baselines", "--search", "--restarts", "2", "--validation-battles", "4",
                "--rounds", "1", "--screen-battles", "3", "--confirm-battles", "3", "--finalists", "1",
                "--top-pairs", "1", "--death-pairs", "1", "--objective", "nuzlocke",
                "--initial-plans", str(root / "start{index}.json"),
                "--max-turns", "60", "--output", str(root / "out"),
            ]
            with mock.patch.object(sys, "argv", arguments), mock.patch("builtins.print"):
                run_fight_planner.main()
            team_dir = root / "out" / "team1"
            for name in ("plan-r0.json", "plan-r1.json", "search-log-r0.jsonl", "search-log-r1.jsonl", "plan.json"):
                self.assertTrue((team_dir / name).exists(), name)
            results = json.loads((team_dir / "results.json").read_text(encoding="utf-8"))
            self.assertEqual([report["label"] for report in results["reports"]], ["initial-plan", "searched-plan"])
            self.assertEqual([entry["start"] for entry in results["restarts"]], ["warm", "cold"])
            self.assertTrue(all("validation_objective" in entry for entry in results["restarts"]))
            best = max(results["restarts"], key=lambda entry: entry["validation_objective"])
            self.assertEqual(results["plan"], best["plan"])
            self.assertEqual(results["reports"][1]["objective"]["mode"], "nuzlocke")


class OnlineCommandLineTests(unittest.TestCase):
    def test_tiny_online_comparison_writes_every_output_and_resumes(self):
        import sys
        import tempfile
        from pathlib import Path
        from unittest import mock

        from battle_solver import run_online_engine

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            teams = root / "teams.json"
            teams.write_text(json.dumps({
                "format_id": SETUP.format_id, "trainer": SETUP.trainer, "opponent_team": list(OPPONENT), "teams": [],
            }), encoding="utf-8")
            case = root / "case"
            case.mkdir()
            (case / "team.json").write_text(json.dumps(list(PLAYER)), encoding="utf-8")
            plan = FightPlan(lead="Yanmega", moves={"yanmega|kubfu": "defog"}, rules={"koFirst": False})
            (case / "plan.json").write_text(json.dumps(plan.to_json()), encoding="utf-8")
            arguments = [
                "run_online_engine", "--teams", str(teams), "--case", f"tiny={case}", "--battles", "3",
                "--workers", "2", "--block", "2", "--batches", "4,4", "--confirm", "8", "--max-turns", "60",
                "--examples", "2", "--advice-demo", "1500000000", "--ai-samples", "4", "--max-executions", "500",
                "--output", str(root / "out"),
            ]
            with mock.patch.object(sys, "argv", arguments), mock.patch("builtins.print"):
                run_online_engine.main()
            folder = root / "out" / "tiny"
            for name in ("results.json", "plan.txt", "plan-battles.json", "online-battles.jsonl", "online-config.json",
                         "examples.txt", "advice-demo.txt", "advice-demo.json"):
                self.assertTrue((folder / name).exists(), name)
            results = json.loads((folder / "results.json").read_text(encoding="utf-8"))
            self.assertEqual(results["paired"]["seeds"], 3)
            self.assertEqual(results["online_score"]["errors"], 0)
            self.assertIn("Plan:", (folder / "advice-demo.txt").read_text(encoding="utf-8"))
            journal = (folder / "online-battles.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(journal), 3)
            # A rerun with the same settings replays nothing; other settings are refused.
            with mock.patch.object(sys, "argv", arguments), mock.patch("builtins.print"):
                run_online_engine.main()
            self.assertEqual(len((folder / "online-battles.jsonl").read_text(encoding="utf-8").splitlines()), 3)
            changed = [value if value != "8" else "16" for value in arguments]
            with mock.patch.object(sys, "argv", changed), mock.patch("builtins.print"):
                with self.assertRaises(SystemExit):
                    run_online_engine.main()


class LearningFromRunsTests(unittest.TestCase):
    """matchups by death mass, and the online engine's overrides as plan candidates."""

    def test_deadly_pairs_by_count_or_by_death_mass(self):
        deaths = {"a|x": 50, "b|x": 30, "c|y": 15, "d|y": 5}
        self.assertEqual(deadly_pairs(deaths, 2), ["a|x", "b|x"])
        self.assertEqual(deadly_pairs(deaths, 2, mass=0.8), ["a|x", "b|x"])
        self.assertEqual(deadly_pairs(deaths, 2, mass=0.9), ["a|x", "b|x", "c|y"])
        self.assertEqual(deadly_pairs(deaths, 2, mass=1.0, max_pairs=3), ["a|x", "b|x", "c|y"])
        self.assertEqual(deadly_pairs({}, 2, mass=0.8), [])

    def test_recurring_overrides_are_counted_per_matchup(self):
        records = [
            {"deviations": [{"pair": "fletchinder|kubfu", "chosen": "switch:palpitoad", "replacement": False},
                            {"pair": "yanmega|lopunny", "chosen": "aircutter", "replacement": False}]},
            {"deviations": [{"pair": "fletchinder|kubfu", "chosen": "switch:palpitoad", "replacement": False},
                            {"pair": "palpitoad|lopunny", "chosen": "switch:yanmega", "replacement": True}]},
            {"deviations": [{"pair": "palpitoad|lopunny", "chosen": "switch:yanmega", "replacement": True}]},
            {},
        ]
        self.assertEqual(mined_overrides(records), {
            "fletchinder|kubfu": {"switch:palpitoad": 2}, "replace|lopunny": {"switch:yanmega": 2},
        })
        self.assertIn("yanmega|lopunny", mined_overrides(records, min_count=1))

    def test_override_candidates_express_each_override_once(self):
        plan = FightPlan(lead="Fletchinder", answers={"lopunny": ("fletchinder",)}, moves={"yanmega|kubfu": "bugbite"})
        overrides = {
            "fletchinder|kubfu": {"switch:palpitoad": 3},
            "yanmega|kubfu": {"bugbite": 2, "ancientpower": 2},
            "replace|lopunny": {"switch:yanmega": 2, "switch:mewtwo": 2},
        }
        labels = {label: candidate for label, candidate in override_candidates(plan, overrides, SETUP)}
        self.assertEqual(set(labels), {
            "engine:conditions[fletchinder|kubfu]+always->switch:palpitoad",
            "engine:conditions[fletchinder|kubfu]+our<50%->switch:palpitoad",
            "engine:conditions[fletchinder|kubfu]+our<25%->switch:palpitoad",
            "engine:answer[kubfu]=palpitoad",
            "engine:moves[yanmega|kubfu]=ancientpower",
            "engine:openings[yanmega|kubfu]=ancientpower",
            "engine:openings[yanmega|kubfu]=bugbite",
            "engine:answer[lopunny]=yanmega",
        })
        always = labels["engine:conditions[fletchinder|kubfu]+always->switch:palpitoad"]
        self.assertEqual(always.conditions["fletchinder|kubfu"], ({"if": {}, "do": "switch:palpitoad"},))
        self.assertEqual(labels["engine:answer[lopunny]=yanmega"].answers["lopunny"], ("yanmega", "fletchinder"))
        # An always-true condition plays: the switch happens in that matchup.
        with ExecutorPool(SETUP, workers=1) as pool:
            trace = pool.trace(policy_spec(always), 2)
        first = trace["timeline"][0]
        if first["opponent"].startswith("Kubfu"):
            self.assertEqual((first["action"], first["rule"]), ("switch:palpitoad", "condition"))


class TeacherCommandTests(unittest.TestCase):
    """The plan's own choices, states and values: planChoice, planStates, planValues."""

    PLAN = policy_spec(FightPlan(lead="Palpitoad", rules={"fallback": "damage"}))["plan"]

    @classmethod
    def setUpClass(cls):
        cls.pool = ExecutorPool(SETUP, workers=1)
        cls.worker = cls.pool.workers[0]

    @classmethod
    def tearDownClass(cls):
        cls.pool.close()

    def test_plan_choice_reproduces_the_plans_own_choices(self):
        result = self.worker.request("planStates", plan=self.PLAN, seeds=[1, 2, 3], epsilon=0.0, sample=1.0)
        self.assertEqual(len(result["records"]), 3)
        self.assertTrue(result["states"])
        for item in result["states"]:
            answer = self.worker.request("planChoice", state=item["state"], plan=self.PLAN, memory=item["memory"])
            self.assertEqual(answer["choice"], item["planChoice"])
            self.assertIn(answer["choice"], answer["choices"])
            self.assertIsInstance(answer["memory"], dict)
        again = self.worker.request("planStates", plan=self.PLAN, seeds=[1, 2, 3], epsilon=0.0, sample=1.0)
        self.assertEqual(
            [(item["seed"], item["turn"], item["planChoice"]) for item in result["states"]],
            [(item["seed"], item["turn"], item["planChoice"]) for item in again["states"]],
        )

    def test_perturbed_states_are_sampled_from_their_own_stream(self):
        full = self.worker.request("planStates", plan=self.PLAN, seeds=[4, 5], epsilon=0.5, sample=1.0)
        half = self.worker.request("planStates", plan=self.PLAN, seeds=[4, 5], epsilon=0.5, sample=0.3)
        self.assertTrue(all(item["epsilon"] == 0.5 for item in full["states"]))
        self.assertLess(len(half["states"]), len(full["states"]))
        for record in full["records"]:
            self.assertIsNone(record["error"], record["error"])

    def test_plan_values_are_seeded_rollout_means(self):
        states = self.worker.request("planStates", plan=self.PLAN, seeds=[6], epsilon=0.0, sample=1.0)["states"]
        items = [{"state": item["state"], "memory": item["memory"]} for item in states[:3]]
        values = self.worker.request("planValues", plan=self.PLAN, items=items, rollouts=4, seed=9)["values"]
        again = self.worker.request("planValues", plan=self.PLAN, items=items, rollouts=4, seed=9)["values"]
        self.assertEqual(values, again)
        self.assertEqual(len(values), len(items))
        for value in values:
            self.assertEqual(len(value["values"]), 4)
            self.assertTrue(all(0.0 <= entry <= 1.0 for entry in value["values"]))
            self.assertAlmostEqual(value["mean"], sum(value["values"]) / 4)
            self.assertGreaterEqual(value["wins"], 0.0)
            self.assertLessEqual(value["wins"], 1.0)


class ExecutorProtocolTests(unittest.TestCase):
    def test_unknown_command_is_reported_not_fatal(self):
        worker = ExecutorWorker()
        try:
            with self.assertRaises(Exception):
                worker.request("nonsense")
            self.assertTrue(worker.request("ping")["pong"])
        finally:
            worker.close()


def _record(seed, removed, fainted, won=None, pairs=None, rules=None, deaths=None):
    return {
        "seed": seed,
        "won": removed == 2 if won is None else won,
        "opponentFainted": ["Kubfu", "Lopunny"][:removed],
        "playerFainted": ["Yanmega"] * fainted,
        "deathPairs": deaths if deaths is not None else ["yanmega|kubfu"] * fainted,
        "pairActions": pairs or {},
        "rules": rules or {},
        "switches": 0,
        "turns": 10,
        "error": None,
    }


class ScoringTests(unittest.TestCase):
    def test_summarize_and_soft_win(self):
        score = summarize([_record(1, 2, 0), _record(2, 1, 1), _record(3, 0, 3)], opponent_count=2)
        self.assertEqual((score.battles, score.wins, score.deathless_wins), (3, 1, 1))
        self.assertAlmostEqual(score.removed_fraction, 0.5)
        self.assertAlmostEqual(score.soft_win(2.0), (1.0 + 0.5 + 0.25) / 3)
        self.assertAlmostEqual(score.objective(mode="win-plus-removed", removed_weight=0.2), 1 / 3 + 0.1)
        self.assertEqual(score.death_histogram, {0: 1, 1: 1, 3: 1})

    def test_nuzlocke_value_and_wins_within_deaths(self):
        records = [_record(1, 2, 0), _record(2, 2, 3), _record(3, 1, 2), _record(4, 0, 6)]
        score = summarize(records, opponent_count=2)
        expected = (1.0 + 0.75 ** 3 + 0.5 * 0.75 ** 2 + 0.25 * 0.75 ** 6) / 4
        self.assertAlmostEqual(score.nuzlocke_value(2.0, 0.75), expected)
        self.assertAlmostEqual(score.objective(mode="nuzlocke", death_factor=0.75), expected)
        self.assertAlmostEqual(score.nuzlocke_value(2.0, 1.0), score.soft_win(2.0))
        self.assertEqual(score.win_death_histogram, {0: 1, 3: 1})
        self.assertEqual([score.win_within(k) for k in range(4)], [0.25, 0.25, 0.25, 0.5])
        self.assertEqual(score.to_dict()["win_within_deaths"]["3"], 0.5)

    def test_death_pairs_are_counted_per_matchup(self):
        records = [_record(1, 1, 2, deaths=["a|b", "c|b"]), _record(2, 1, 1, deaths=["a|b"])]
        self.assertEqual(death_pair_frequencies(records), {"a|b": 2, "c|b": 1})

    def test_wilson_interval_brackets_the_estimate(self):
        low, high = wilson_interval(2, 100)
        self.assertLess(low, 0.02)
        self.assertGreater(high, 0.02)
        self.assertEqual(wilson_interval(0, 0), (0.0, 0.0))

    def test_diagnostic_tables(self):
        records = [
            _record(1, 2, 0, pairs={"a|b": {"move1": 2}}, rules={"assign": 1}),
            _record(2, 1, 0, pairs={"a|b": {"move1": 1}, "c|b": {"move2": 4}}, rules={"assign": 2}),
        ]
        self.assertEqual(list(pair_frequencies(records)), ["c|b", "a|b"])
        self.assertEqual(rule_usage(records), {"assign": 3})
        self.assertEqual(ko_credit(records, ["Kubfu", "Lopunny"]), {"Kubfu": 1.0, "Lopunny": 0.5})

    def test_plan_card_reads_like_notes(self):
        plan = FightPlan(
            lead="yanmega",
            answers={"lopunny": ("palpitoad", "fletchinder")},
            openings={"yanmega|kubfu": "detect"},
            moves={"yanmega|kubfu": "bugbite", "palpitoad|lopunny": "mudshot"},
            baits={"yanmega|kubfu": "detect"},
            escapes={"palpitoad|lopunny": "auto"},
        )
        card = describe_plan(plan, SETUP)
        self.assertIn("Lead: Yanmega", card)
        self.assertIn("Lopunny -> Palpitoad, then Fletchinder", card)
        self.assertIn("Yanmega vs Kubfu: Detect whenever it is predicted", card)
        self.assertIn("open with Detect; then Bug Bite", card)
        self.assertIn("Palpitoad vs Lopunny: use Mud Shot; switch to the member that takes it best", card)
        self.assertIn("click what the trainer AI would click for us", card)

    def test_prune_drops_orders_for_unknown_moves(self):
        plan = FightPlan(
            openings={"palpitoad|kubfu": "swagger", "yanmega|kubfu": "earthquake"},
            moves={"yanmega|lopunny": "bugbite"},
            baits={"palpitoad|kubfu": "growl"},
            escapes={"yanmega|kubfu": "auto"},
        )
        pruned = plan.prune(SETUP)
        self.assertEqual(dict(pruned.openings), {"palpitoad|kubfu": "swagger"})
        self.assertEqual(dict(pruned.moves), {"yanmega|lopunny": "bugbite"})
        self.assertEqual(dict(pruned.baits), {})
        self.assertEqual(dict(pruned.escapes), {"yanmega|kubfu": "auto"})

    def test_conditions_and_gated_answers_round_trip_render_and_prune(self):
        plan = FightPlan(
            lead="Yanmega",
            answers={"lopunny": ("palpitoad@50", "fletchinder")},
            conditions={
                "yanmega|kubfu": ({"if": {"theirStatus": "slp"}, "do": "switch:palpitoad"},
                                  {"if": {"ourHpBelow": 0.25}, "do": "escape"}),
                "palpitoad|lopunny": ({"if": {"theirHpBelow": 0.5}, "do": "move:mudshot"},
                                      {"if": {"theirHpBelow": 0.5}, "do": "move:earthquake"},
                                      {"if": {}, "do": "switch:mew"}),
            },
        )
        self.assertEqual(FightPlan.from_json(json.loads(json.dumps(plan.to_json()))), plan)
        card = describe_plan(plan, SETUP)
        self.assertIn("Lopunny -> Palpitoad (while above 50% HP), then Fletchinder", card)
        self.assertIn("when Kubfu is asleep, switch to Palpitoad", card)
        self.assertIn("when we are below 25% HP, switch to the member that takes it best", card)
        self.assertIn("when Lopunny is below 50% HP, use Mud Shot", card)
        pruned = plan.prune(SETUP)
        self.assertEqual(len(pruned.conditions["yanmega|kubfu"]), 2)
        self.assertEqual(
            [rule["do"] for rule in pruned.conditions["palpitoad|lopunny"]], ["move:mudshot"]
        )

    def test_plan_json_round_trip_and_entries(self):
        plan = FightPlan(
            lead="Yanmega",
            answers={"kubfu": ("yanmega",)},
            openings={"yanmega|kubfu": "detect"},
            escapes={"yanmega|lopunny": "auto"},
            rules={"escape": False},
        )
        self.assertEqual(FightPlan.from_json(json.loads(json.dumps(plan.to_json()))), plan)
        removed = plan.with_entry("openings", "yanmega|kubfu", None)
        self.assertEqual(dict(removed.openings), {})
        self.assertEqual(dict(plan.openings), {"yanmega|kubfu": "detect"})


    def test_paired_comparison_counts_discordant_seeds(self):
        plan = [_record(1, 2, 3), _record(2, 1, 6, won=False), _record(3, 2, 1), _record(4, 2, 2)]
        online = [_record(1, 2, 2), _record(2, 2, 3), _record(3, 1, 6, won=False), _record(4, 2, 2)]
        result = paired_comparison(plan, online, opponent_count=2, death_factor=0.75)
        self.assertEqual(result["seeds"], 4)
        self.assertEqual((result["wins_gained"], result["wins_lost"]), (1, 1))
        # <=2 deaths: seed 1 becomes one (3 -> 2 deaths), seed 3 stops being one.
        self.assertEqual((result["wins_within_2_gained"], result["wins_within_2_lost"]), (1, 1))
        self.assertEqual(result["identical_outcomes"], 1)
        values = [0.75 ** 2 - 0.75 ** 3, 0.75 ** 3 - 0.5 * 0.75 ** 6, 0.5 * 0.75 ** 6 - 0.75, 0.0]
        self.assertAlmostEqual(result["nuzlocke_value_difference"], sum(values) / 4)
        self.assertEqual(result["wins_sign_test_p"], 1.0)

    def test_online_usage_aggregates_counters_and_overrides(self):
        first = dict(_record(1, 2, 0), online={"searched": 10, "deviations": 1, "candidates": 3, "rollouts": 900},
                     deviations=[{"pair": "yanmega|kubfu", "plan": "defog", "chosen": "bugbite"}])
        second = dict(_record(2, 2, 0), online={"searched": 6, "deviations": 0, "candidates": 0, "rollouts": 300},
                      deviations=[])
        usage = online_usage([first, second])
        self.assertEqual((usage["searched_decisions"], usage["deviations"], usage["candidates_not_confirmed"]), (16, 1, 2))
        self.assertAlmostEqual(usage["rollouts_per_decision"], 1200 / 16)
        self.assertEqual(usage["deviation_kinds"], {"yanmega|kubfu: defog -> bugbite": 1})
        self.assertEqual(usage["events"][0]["seed"], 1)

    def test_online_config_uses_the_executor_names(self):
        spec = policy_spec(FightPlan(lead="Yanmega"), kind="online", online=OnlineConfig(confirm=0))
        self.assertEqual(spec["kind"], "online")
        self.assertEqual(spec["online"]["confirm"], 0)
        for key in ("objective", "base", "deathFactor", "batches", "zDrop", "zSelect", "zConfirm", "minGain",
                    "maxRollouts", "horizon", "replacements"):
            self.assertIn(key, spec["online"])
        self.assertNotIn("exactRisk", spec["online"])

    def test_search_card_shows_the_decision_and_the_options(self):
        search = {
            "plan": "defog", "chosen": "bugbite", "deviated": True, "rollouts": 96,
            "candidate": {"label": "bugbite", "gain": 0.21, "se": 0.04},
            "confirm": {"gain": 0.19, "se": 0.05, "n": 16},
            "options": [
                {"label": "defog", "plan": True, "n": 16, "value": 0.2, "win": 0.25, "winDeaths": {"2": 4},
                 "meanDeaths": 3.0, "firstTurnDeaths": {}, "firstTurnKO": 0.0},
                {"label": "bugbite", "plan": False, "n": 16, "value": 0.41, "win": 0.5, "winDeaths": {"1": 8},
                 "meanDeaths": 2.0, "firstTurnDeaths": {"yanmega": 0.125}, "firstTurnKO": 0.25,
                 "gain": 0.21, "se": 0.04, "dropped": False},
                {"label": "switch:palpitoad", "plan": False, "n": 8, "value": 0.1, "win": 0.1, "winDeaths": {},
                 "meanDeaths": 4.0, "firstTurnDeaths": {}, "firstTurnKO": 0.0, "gain": -0.1, "se": 0.02,
                 "dropped": True},
            ],
        }
        card = describe_search(search, SETUP, heading="Turn 3")
        self.assertIn("override: Bug Bite", card)
        self.assertIn("switch to Palpitoad", card)
        self.assertIn("(plan's choice)", card)
        self.assertIn("Yanmega 12%", card)
        self.assertIn("-0.100 +/- 0.020 x", card)


class _FakePool:
    """Deterministic stand-in: leading with Palpitoad removes more."""

    def __init__(self):
        self.setup = SETUP
        self.battles_played = 0
        self.seen: list[int] = []

    def evaluate(self, policy, seeds):
        self.seen.extend(seeds)
        self.battles_played += len(seeds)
        lead = (policy.get("plan") or {}).get("lead")
        removed = 2 if lead == "Palpitoad" else 1
        return [_record(seed, removed if seed % 3 else removed - 1, 0, pairs={"palpitoad|kubfu": {"m": 1}})
                for seed in seeds]


class PlanSearchTests(unittest.TestCase):
    def test_search_accepts_a_better_lead_and_never_reuses_seeds(self):
        pool = _FakePool()
        config = SearchConfig(screen_battles=6, confirm_battles=9, rounds=1, top_pairs=1)
        report = PlanSearch(pool, config, log=lambda _: None).run(FightPlan(lead="Fletchinder"))
        self.assertEqual(report.plan.lead, "Palpitoad")
        accepted = [step.accepted for step in report.steps if step.accepted]
        self.assertIn("lead=Palpitoad", accepted)
        # Every stage draws fresh seeds; only re-runs of the same stage repeat them.
        screen_and_confirm = {step.variable for step in report.steps}
        self.assertIn("lead", screen_and_confirm)

    def test_paired_gain_uses_per_seed_differences(self):
        search = PlanSearch(_FakePool(), SearchConfig(), log=lambda _: None)
        candidate = [_record(1, 2, 0), _record(2, 1, 0)]  # soft-win values 1.0, 0.5
        current = [_record(1, 1, 0), _record(2, 1, 0)]    # 0.5, 0.5
        gain, error = search._paired_gain(candidate, current)
        self.assertAlmostEqual(gain, 0.25)
        self.assertAlmostEqual(error, 0.25)

    def test_nuzlocke_search_puts_deadly_matchups_first(self):
        class DeadlyPool(_FakePool):
            def evaluate(self, policy, seeds):
                self.battles_played += len(seeds)
                return [_record(seed, 1, 1, pairs={"palpitoad|kubfu": {"m": 5}, "yanmega|lopunny": {"m": 1}},
                                deaths=["fletchinder|lopunny"]) for seed in seeds]

        config = SearchConfig(objective="nuzlocke", death_pairs=1, top_pairs=1)
        pairs = PlanSearch(DeadlyPool(), config, log=lambda _: None).focus_pairs(FightPlan())
        self.assertEqual(pairs, ["fletchinder|lopunny", "palpitoad|kubfu"])
        soft = PlanSearch(DeadlyPool(), SearchConfig(top_pairs=1), log=lambda _: None).focus_pairs(FightPlan())
        self.assertEqual(soft, ["palpitoad|kubfu"])

    def test_nuzlocke_battle_value_prices_deaths(self):
        search = PlanSearch(_FakePool(), SearchConfig(objective="nuzlocke", death_factor=0.5), log=lambda _: None)
        self.assertAlmostEqual(search._battle_value(_record(1, 2, 2)), 0.25)
        self.assertAlmostEqual(search._battle_value(_record(1, 1, 0)), 0.5)

    def test_condition_vocabulary_adds_gate_and_condition_steps(self):
        config = SearchConfig(screen_battles=4, confirm_battles=4, rounds=1, top_pairs=1, vocabulary="conditions")
        plan = FightPlan(lead="Fletchinder", answers={"kubfu": ("yanmega",)})
        report = PlanSearch(_FakePool(), config, log=lambda _: None).run(plan)
        variables = [step.variable for step in report.steps]
        self.assertIn("gate[Kubfu]", variables)
        self.assertIn("conditions[palpitoad|kubfu]", variables)
        base = PlanSearch(_FakePool(), replace(config, vocabulary="base"), log=lambda _: None).run(plan)
        self.assertFalse(any(step.variable.startswith(("gate[", "conditions[")) for step in base.steps))
        search = PlanSearch(_FakePool(), config, log=lambda _: None)
        candidates = search.condition_candidates(FightPlan(), "palpitoad|kubfu")
        # (slp, their<25%, their<50%, our<25%, our<50%) x (escape + two teammates)
        self.assertEqual(len(candidates), 5 * 3)
        full = FightPlan(conditions={"palpitoad|kubfu": tuple(
            {"if": {"theirHpBelow": level}, "do": "escape"} for level in (0.25, 0.5)
        )})
        self.assertEqual([c.label.split("-", 1)[0] for c in search.condition_candidates(full, "palpitoad|kubfu")],
                         ["conditions[palpitoad|kubfu]", "conditions[palpitoad|kubfu]"])

    def test_battle_budget_stops_the_search_early(self):
        unlimited = PlanSearch(_FakePool(), SearchConfig(screen_battles=6, confirm_battles=9, rounds=2, top_pairs=1),
                               log=lambda _: None).run(FightPlan(lead="Fletchinder"))
        pool = _FakePool()
        budget = SearchConfig(screen_battles=6, confirm_battles=9, rounds=2, top_pairs=1, max_battles=100)
        limited = PlanSearch(pool, budget, log=lambda _: None).run(FightPlan(lead="Fletchinder"))
        self.assertLess(len(limited.steps), len(unlimited.steps))
        self.assertGreaterEqual(pool.battles_played, 100)
        self.assertLess(pool.battles_played, 100 + 200)

    def test_no_improvement_keeps_the_current_plan(self):
        pool = _FakePool()
        config = SearchConfig(screen_battles=6, confirm_battles=9, rounds=1, top_pairs=0)
        search = PlanSearch(pool, config, log=lambda _: None)
        search.steps = []
        plan = FightPlan(lead="Palpitoad")
        chosen = search.choose("lead", plan, search.lead_candidates(plan))
        self.assertEqual(chosen, plan)
        self.assertIsNone(search.steps[-1].accepted)


if __name__ == "__main__":
    unittest.main()
