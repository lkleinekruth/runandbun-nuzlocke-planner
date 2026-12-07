'use strict';
/**
 * Fight-plan executor for the exact-team battle solver.
 *
 * Plays complete Run & Bun singles battles inside one Node process. The
 * trainer side is the Run & Bun AI (`sim/runbun-ai.ts`), with each of its
 * random checks sampled at its documented weight; the player side follows a
 * fight plan (see `planPolicy`) or a baseline policy. Nothing crosses the
 * Python boundary per turn, which is what makes scoring many candidate plans
 * over many seeds affordable (`fight_planner.py` drives this process).
 *
 * Protocol: one JSON request per stdin line, one JSON response per stdout line.
 *   {"id": 1, "cmd": "setup", "setup": {...}}            -> {"id": 1, "ok": true}
 *   {"id": 2, "cmd": "evaluate", "policy": {...}, "seeds": [..], "setup"?: {...}}
 *        -> {"id": 2, "ok": true, "results": [per-battle records]}
 *        (a request's own "setup", e.g. a candidate moveset, applies to that
 *        request only)
 *   {"id": 3, "cmd": "trace", "policy": {...}, "seed": 7}
 *        -> one record plus the protocol log and a per-decision timeline
 *   {"id": 4, "cmd": "advise", "state": {...}, "plan": {...}, "memory"?: {...},
 *    "online"?: {...}, "exactRisk"?: {...}, "seed"?: 1}
 *        -> the online engine's recommendation for one decision state
 *   {"id": 5, "cmd": "model", "model": {...}}  -> registers a gap model
 *   {"id": 6, "cmd": "gaps", "policy": {...}, "seeds": [..], "sample": 0.2}
 *        -> battle records plus the open decisions met (`collectGaps`)
 *   {"id": 7, "cmd": "label", "plan": {...}, "situation": {...}, "rollouts": 32,
 *    "seed": 1, "objective"?: {...}}  -> rollout values per option (`labelSituation`)
 *   {"id": 8, "cmd": "planChoice", "state": {...}, "plan": {...}, "memory"?: {...}}
 *        -> the plan's choice in that state and its memory after it
 *   {"id": 9, "cmd": "planStates", "plan": {...}, "seeds": [..], "epsilon": 0.2,
 *    "sample": 0.25}  -> decision states from randomly perturbed plan battles
 *   {"id": 10, "cmd": "planValues", "plan": {...}, "items": [{state, memory}],
 *    "rollouts": 16, "seed": 1, "objective"?: {...}}  -> the plan's value from each state
 * Policies: {"kind": "plan", "plan": {...}}, {"kind": "replan", "plan": {...},
 * "replan": {...}} (the plan plus replanning rollouts), {"kind": "online",
 * "plan": {...}, "online": {...}} (the online turn engine on top of the plan,
 * see `searchDecision`), {"kind": "ai"} (the trainer AI playing our side),
 * {"kind": "random"}.
 *
 * Seeds: `seed` drives the battle PRNG exactly like
 * `battle_runtime.process.showdown_seed`; the AI's and the policy's own random
 * draws come from separate streams derived from the same seed, so two plans
 * evaluated on the same seed list share their battle RNG (common random
 * numbers) as far as their different choices allow.
 *
 * Gauntlets: a setup's `next_battles` follow the first battle without
 * healing (the Slateport Museum grunts). Each later battle starts from what
 * our side carried out of the one before (`carryoverOf`) and has its own seed
 * (`stageSeed`); a record then covers the whole gauntlet, with one entry per
 * battle played in `stages`.
 */

const path = require('path');
const readline = require('readline');

const SIM = path.resolve(__dirname, '..', 'pokemon-showdown-runandbun', 'dist', 'sim');
const { Battle } = require(path.join(SIM, 'battle'));
const { BattleStream } = require(path.join(SIM, 'battle-stream'));
const { PRNG } = require(path.join(SIM, 'prng'));
const {
	runRunBunSinglesAI, enumerateRunBunAIProbabilities, getEstimatorTactics,
} = require(path.join(SIM, 'runbun-ai'));
const { runRNGBranch } = require(path.join(SIM, 'rng-branches'));

const MAX_AI_BRANCH_POINTS = 256;
const MIN_ROLL_FRACTION = 0.85;

function toID(text) {
	return String(text || '').toLowerCase().replace(/[^a-z0-9]+/g, '');
}

/** Same LCG as battle_runtime.process.showdown_seed. */
function showdownSeed(seed) {
	let state = seed >>> 0;
	const result = [];
	for (let i = 0; i < 4; i++) {
		state = (Math.imul(1664525, state) + 1013904223) >>> 0;
		result.push(state & 0xffff);
	}
	return result;
}

function mulberry32(seed) {
	let a = seed >>> 0;
	return function () {
		a = (a + 0x6D2B79F5) >>> 0;
		let t = a;
		t = Math.imul(t ^ (t >>> 15), t | 1);
		t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
		return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
	};
}

function sampleDecision(point, rand) {
	const { outcomes, totalWeight } = point.distribution;
	let remaining = rand() * totalWeight;
	for (const outcome of outcomes) {
		remaining -= outcome.weight;
		if (remaining < 0) return outcome.decision;
	}
	return outcomes[outcomes.length - 1].decision;
}

/** The battle state without its protocol log, which no AI or calc reads. */
function compactState(battle) {
	const state = battle.toJSON();
	state.log = [];
	state.inputLog = [];
	return state;
}

/*
 * Hidden lengths. Four effects draw how long they last when they
 * start, and the game shows the length only when the effect ends: sleep (not
 * Rest), confusion, partial trapping (Wrap, Fire Spin, ...) and locked moves
 * (Outrage, Thrash, ...). A copy of the state carries the drawn length along,
 * so every rollout from that copy would know when the effect ends, which a
 * player cannot. `redrawHiddenLengths` draws each running length anew from
 * what a player knows: the effect's range of lengths, and that it has already
 * lasted `elapsed` counter steps without ending.
 *
 * Sleep keeps its starting length (`startTime`); the other three do not, so
 * `recordHiddenStarts` stores it (`hiddenStart`) with the range of lengths
 * (`hiddenRange`) when the effect is added. Showdown freezes its condition
 * data, so this wraps `Pokemon.prototype.addVolatile` instead (once per
 * process; the argument is kept for the callers). Both fields are plain and
 * survive toJSON/fromJSON.
 */
const HIDDEN_SLEEP_RANGE = [2, 4]; // conditions.ts slp: startTime = random(2, 5)
const HIDDEN_VOLATILES = {
	// confusion: time = random(min, 6), min 3 after Axe Kick, else 2.
	confusion: { field: 'time', range: (source, effect) => [effect && effect.id === 'axekick' ? 3 : 2, 5] },
	// partiallytrapped: duration = random(5, 7), or a fixed 8 with Grip Claw.
	partiallytrapped: { field: 'duration', range: source => (source && source.hasItem('gripclaw') ? null : [5, 6]) },
	// lockedmove: trueDuration = random(2, 4).
	lockedmove: { field: 'trueDuration', range: () => [2, 3] },
};
let hiddenStartsRecorded = false;

function recordHiddenStarts() {
	if (hiddenStartsRecorded) return;
	hiddenStartsRecorded = true;
	const { Pokemon } = require(path.join(SIM, 'pokemon'));
	const addVolatile = Pokemon.prototype.addVolatile;
	Pokemon.prototype.addVolatile = function (status, source = null, sourceEffect = null, linkedStatus = null) {
		const id = toID(typeof status === 'string' ? status : status && status.id);
		const hidden = HIDDEN_VOLATILES[id];
		const isNew = hidden && !this.volatiles[id];
		const result = addVolatile.call(this, status, source, sourceEffect, linkedStatus);
		const state = this.volatiles[id];
		if (isNew && state) {
			state.hiddenStart = state[hidden.field];
			state.hiddenRange = hidden.range(source, sourceEffect);
		}
		return result;
	};
}
recordHiddenStarts();

/** Redraw every running hidden length in `battle`; returns how many were redrawn. */
function redrawHiddenLengths(battle, rand) {
	let redrawn = 0;
	// A length still running after `elapsed` steps is uniform over the range's
	// lengths above `elapsed` (every length in the range is equally likely).
	const draw = (range, elapsed) => {
		const low = Math.max(range[0], elapsed + 1);
		if (low > range[1]) return null;
		redrawn++;
		return low + Math.floor(rand() * (range[1] - low + 1));
	};
	for (const side of battle.sides) {
		for (const pokemon of side.pokemon) {
			if (pokemon.fainted) continue;
			const sleep = pokemon.statusState;
			// Rest puts its user to sleep for a fixed two turns: not hidden.
			if (pokemon.status === 'slp' && sleep.source !== pokemon && typeof sleep.startTime === 'number') {
				const elapsed = Math.max(0, sleep.startTime - sleep.time);
				const length = draw(HIDDEN_SLEEP_RANGE, elapsed);
				if (length !== null) {
					sleep.startTime = length;
					sleep.time = length - elapsed;
				}
			}
			for (const [id, field] of [['confusion', 'time'], ['partiallytrapped', 'duration'], ['lockedmove', 'trueDuration']]) {
				const state = pokemon.volatiles[id];
				if (!state || !state.hiddenRange || typeof state.hiddenStart !== 'number') continue;
				const elapsed = Math.max(0, state.hiddenStart - state[field]);
				const length = draw(state.hiddenRange, elapsed);
				if (length !== null) {
					state.hiddenStart = length;
					state[field] = length - elapsed;
				}
			}
		}
	}
	return redrawn;
}

function randomSeed(rand) {
	const parts = [];
	for (let i = 0; i < 4; i++) parts.push(Math.floor(rand() * 0x10000));
	return parts.join(',');
}

/**
 * One draw from the Run & Bun AI's choice distribution, in a single pass:
 * the AI runs on a restored copy whose PRNG is reseeded from `rand`, so every
 * random check it makes (damage-roll comparison, the 6-or-8 bonus, ties) is
 * sampled at its own weight and is independent of the battle's own RNG.
 * `enumerateRunBunAIProbabilities` deep-copies the state, so `state` is not
 * modified.
 */
function sampleAIChoice(state, sideID, rand, counters) {
	const result = enumerateRunBunAIProbabilities({
		state: { ...state, prng: randomSeed(rand) }, side: sideID, maxExecutions: 1,
	});
	counters.aiExecutions++;
	return result.choices[0].choice;
}

/**
 * The same draw via the scripted-branch path (`runRunBunSinglesAI`), sampling
 * each branch point at its weight. Slower; kept as the reference the
 * single-pass sampler is tested against.
 */
function sampleAIChoiceByBranches(state, sideID, rand, counters) {
	const stateString = JSON.stringify(state);
	const decisions = [];
	for (let guard = 0; guard <= MAX_AI_BRANCH_POINTS; guard++) {
		const result = runRunBunSinglesAI({ state: stateString, side: sideID, decisions, compact: true });
		counters.aiExecutions++;
		if (result.status === 'complete') return result.choice;
		decisions.push(sampleDecision(result.point, rand));
	}
	throw new Error(`Run & Bun AI did not resolve within ${MAX_AI_BRANCH_POINTS} branch points`);
}

function speciesID(pokemon) {
	return pokemon ? toID(pokemon.species.name) : '';
}

function alive(pokemon) {
	return !!pokemon && !pokemon.fainted && pokemon.hp > 0;
}

/** Legal choice strings for a side's current request, in request order. */
function legalChoices(side) {
	const request = side.activeRequest;
	if (!request || request.wait) return [];
	if (request.teamPreview) return ['default'];
	const choices = [];
	const active = request.active && request.active[0];
	if (!request.forceSwitch && active) {
		active.moves.forEach((move, index) => {
			if (!move.disabled && (move.pp === undefined || move.pp > 0)) choices.push(`move ${index + 1}`);
		});
	}
	const trapped = !request.forceSwitch && active && active.trapped;
	if (!trapped) {
		request.side.pokemon.forEach((pokemon, index) => {
			if (!pokemon.active && !String(pokemon.condition).endsWith(' fnt')) choices.push(`switch ${index + 1}`);
		});
	}
	if (!choices.length && !request.forceSwitch) choices.push('move 1');
	return choices;
}

/** First legal switch in party order: the documented double-KO fallback. */
function firstSwitch(choices) {
	return choices.find(choice => choice.startsWith('switch ')) || choices[0];
}

function moveAccuracy(battle, moveID) {
	const accuracy = battle.dex.moves.get(moveID).accuracy;
	return accuracy === true ? 1 : accuracy / 100;
}

/**
 * Whether a move fails in the current state for a reason the damage calc
 * ignores, so it must count neither as a sure KO nor as expected damage
 * (the calc and the trainer AI's own scoring rate a terrain-less Steel
 * Roller at full damage): Steel Roller without terrain, Fake Out and
 * First Impression after the user's first turn out, Dream Eater on an awake
 * target, Snore and Sleep Talk while awake, Belch before the user ate a berry.
 */
function moveFailsNow(battle, source, target, moveID) {
	switch (moveID) {
	case 'steelroller': return !battle.field.terrain;
	case 'fakeout': case 'firstimpression': return source.activeMoveActions > 0;
	case 'dreameater': return !(target.status === 'slp' || target.hasAbility('comatose'));
	case 'snore': case 'sleeptalk': return source.status !== 'slp';
	case 'belch': return !source.ateBerry;
	default: return false;
	}
}

/** Moves whose success depends on the opponent's choice this turn: never a sure KO. */
const UNSURE_MOVES = new Set(['suckerpunch', 'focuspunch']);

/**
 * Whether `target` survives one hit of `move` from `source` at 1 HP whatever
 * its damage: Sturdy (unless a Mold Breaker-type ability ignores it) or a
 * Focus Sash, both only at full HP, and neither against a multi-hit move,
 * whose later hits finish the job. The max-roll calc ignores both, so without
 * this check a full-HP Pineco, Magikarp @ Focus Sash or Mankey @ Focus Sash
 * (fights 3, 7, 23) would count as a sure KO. Brawly has neither.
 */
function enduresHit(source, target, move) {
	if (target.hp < target.maxhp || move.multihit) return false;
	const sturdy = target.hasAbility('sturdy') && !source.hasAbility(['moldbreaker', 'teravolt', 'turboblaze']);
	return sturdy || target.hasItem('focussash');
}

// ---------------------------------------------------------------------------
// Calc facts for the plan rules, computed on demand.

/** Same rolls as `MaximumRollRNG` in runbun-ai.ts: max damage, every chance succeeds. */
class MaximumRollRNG extends PRNG {
	random(from, to, context) {
		if (context && context.kind === 'damage-roll') return 0;
		if (from === undefined) return 1 - Number.EPSILON;
		if (to !== undefined) return Math.max(from, to - 1);
		return Math.max(0, from - 1);
	}

	randomChance(numerator) {
		return numerator > 0;
	}
}

const ROLLOUT_SWITCH_IN_BASE_POWER = 480;

function multihitMultiplier(move, attacker) {
	if (typeof move.multihit === 'number') return move.multihit;
	if (Array.isArray(move.multihit)) {
		if (move.multihit[0] === 2 && move.multihit[1] === 5) {
			return attacker && attacker.hasAbility('skilllink') ? 5 : 3;
		}
		return move.multihit[0];
	}
	return 1;
}

/**
 * The facts `getEstimatorTactics` reports (runbun-ai.ts: calculateDamage,
 * bestDamage, switchScore), but only the ones a rule asks for. The plan rules
 * usually need our active's moves only (~4 calcs) instead of the ~90 the full
 * report computes. Damage is computed on a disposable restored copy, since
 * damage calculation can trigger item and ability side effects.
 */
function lazyTactics(stateString) {
	let clone = null;
	const battle = () => {
		if (!clone) {
			clone = Battle.fromJSON(stateString);
			clone.restart(() => {});
		}
		return clone;
	};
	const damage = (source, target, move, options = {}) => {
		const b = battle();
		const activeMove = b.dex.getActiveMove(move.id);
		activeMove.willCrit = false;
		activeMove.hit = 1;
		if (options.flatRolloutBasePower && move.id === 'rollout') activeMove.basePower = ROLLOUT_SWITCH_IN_BASE_POWER;
		const saved = b.prng;
		b.prng = new MaximumRollRNG(saved.getSeed(), saved.startingSeed);
		try {
			const result = b.actions.getDamage(source, target, activeMove, true);
			let value = typeof result === 'number' ? result : 0;
			value *= multihitMultiplier(move, options.ignoreAttackerSkillLink ? undefined : source);
			if (move.id === 'falseswipe') value = Math.min(value, Math.max(0, target.hp - 1));
			return value;
		} finally {
			b.prng = saved;
		}
	};
	const usable = pokemon => pokemon.moveSlots
		.filter(slot => slot.pp > 0 && !slot.disabled)
		.map(slot => pokemon.battle.dex.moves.get(slot.id));
	const bestDamage = (source, target, options) => {
		let best = 0;
		for (const move of usable(source)) {
			if (move.category === 'Status') continue;
			best = Math.max(best, damage(source, target, move, options));
		}
		return best;
	};
	const cache = {};
	const once = (key, compute) => (key in cache ? cache[key] : (cache[key] = compute()));
	const sideFacts = index => ({
		get activeSpeed() {
			return once(`speed${index}`, () => battle().sides[index].active[0].getStat('spe'));
		},
		get moves() {
			return once(`moves${index}`, () => {
				const b = battle();
				const active = b.sides[index].active[0];
				const target = b.sides[1 - index].active[0];
				if (!alive(active) || !alive(target)) return [];
				const result = [];
				for (const [slot, request] of active.getMoveRequestData().moves.entries()) {
					if (request.disabled || request.pp === 0) continue;
					const move = b.dex.moves.get(request.id);
					const value = move.category === 'Status' ? 0 : damage(active, target, move);
					const endures = value >= target.hp && enduresHit(active, target, move);
					result.push({
						choice: `move ${slot + 1}`, move: move.id, damage: value, kills: value >= target.hp && !endures,
						endures, priority: move.priority,
					});
				}
				return result;
			});
		},
		get switches() {
			return once(`switches${index}`, () => {
				const b = battle();
				const side = b.sides[index];
				const target = b.sides[1 - index].active[0];
				if (!alive(target)) return [];
				const result = [];
				side.pokemon.forEach((candidate, slot) => {
					if (candidate.isActive || !alive(candidate)) return;
					const dealt = bestDamage(candidate, target, { ignoreAttackerSkillLink: true, flatRolloutBasePower: true });
					const taken = bestDamage(target, candidate, { flatRolloutBasePower: true });
					const sturdyOrSash = candidate.ability === 'sturdy' ||
						(candidate.item === 'focussash' && candidate.hp === candidate.maxhp);
					result.push({
						choice: `switch ${slot + 1}`,
						pokemon: candidate.species.name,
						faster: candidate.getStat('spe') > target.getStat('spe'),
						dealtPercent: 100 * dealt / target.maxhp,
						takenPercent: 100 * taken / candidate.maxhp,
						ohkos: dealt >= target.hp,
						isOhkoed: taken >= candidate.hp && !sturdyOrSash,
					});
				});
				return result;
			});
		},
	});
	return {
		p1: sideFacts(0),
		p2: sideFacts(1),
		/** Max-roll damage of any move (known or not) from one side's active to the other's. */
		damageOf(sideIndex, moveID) {
			const b = battle();
			const move = b.dex.moves.get(moveID);
			if (!move.exists || move.category === 'Status') return 0;
			const source = b.sides[sideIndex].active[0];
			const target = b.sides[1 - sideIndex].active[0];
			return alive(source) && alive(target) ? damage(source, target, move) : 0;
		},
		destroy() {
			if (clone) clone.destroy();
			clone = null;
		},
	};
}

/**
 * Before any battle is played: for one Pokemon set and a list of candidate
 * moves, the max-roll damage (% of the target's max HP) of each move against
 * each opposing Pokemon, the opponent's best max-roll hit on it (% of its HP),
 * and who is faster, all at full HP and level. Gives box members a starting
 * moveset from their legal pool (`team_composition/box_planner.py`).
 */
function moveScores(request) {
	const result = { moves: request.moves.map(() => []), incoming: [], faster: [], accuracy: [], priority: [] };
	let dex = null;
	for (const opponent of request.opponents) {
		const battle = new Battle({ formatid: request.format_id || 'gen8runbun', seed: showdownSeed(1) });
		battle.setPlayer('p1', { name: 'Player', team: [request.member] });
		battle.setPlayer('p2', { name: 'Trainer', team: [opponent] });
		const facts = lazyTactics(JSON.stringify(compactState(battle)));
		const [mine, theirs] = battle.sides.map(side => side.active[0]);
		request.moves.forEach((move, index) => {
			result.moves[index].push(100 * facts.damageOf(0, toID(move)) / theirs.maxhp);
		});
		result.incoming.push(Math.max(0, ...facts.p2.moves.map(entry => 100 * entry.damage / mine.maxhp)));
		result.faster.push(facts.p1.activeSpeed > facts.p2.activeSpeed);
		dex = battle.dex;
		facts.destroy();
		battle.destroy();
	}
	for (const move of request.moves) {
		const data = dex.moves.get(toID(move));
		result.accuracy.push(data.accuracy === true ? 1 : data.accuracy / 100);
		result.priority.push(data.priority || 0);
	}
	return result;
}

/**
 * Genders for caught Pokemon: `roll` (uniform in [0, 1)) against the caught
 * species' female ratio, unless the current species has a fixed gender ("" for
 * genderless). Showdown itself would draw 50/50 in every battle for a set
 * without a gender (`team_composition/box_planner.py` `assign_genders`).
 */
function genders(request) {
	const battle = new Battle({ formatid: request.format_id || 'gen8runbun', seed: showdownSeed(1) });
	const { dex } = battle;
	const result = request.members.map(member => {
		const current = dex.species.get(member.species);
		if (current.gender) return current.gender === 'N' ? '' : current.gender;
		const caught = dex.species.get(member.caught || member.species);
		const female = caught.gender ? (caught.gender === 'F' ? 1 : 0) : caught.genderRatio.F;
		return member.roll < female ? 'F' : 'M';
	});
	battle.destroy();
	return result;
}

// ---------------------------------------------------------------------------
// Player policies. Each returns a choice string from `ctx.choices`.

function aiPolicy() {
	return {
		lead: null,
		choose(ctx) {
			const foeActive = ctx.battle.sides[1].active[0];
			if (ctx.side.activeRequest.forceSwitch && !alive(foeActive)) return firstSwitch(ctx.choices);
			return sampleAIChoice(ctx.state(), 'p1', ctx.rand, ctx.counters);
		},
	};
}

function randomPolicy() {
	return {
		lead: null,
		choose(ctx) {
			return ctx.choices[Math.floor(ctx.rand() * ctx.choices.length)];
		},
	};
}

// ---------------------------------------------------------------------------
// Learned gap-filler: an action-value model for the decisions a plan
// leaves open (its fallback and replacements without a named answer).

/** Decisions the plan leaves to its default: what the gap model learns and fills. */
const GAP_RULES = new Set(['fallback-ai', 'fallback-damage', 'fallback-model', 'replace-ai', 'replace-model']);

/** Situation features (our side's view), the same for every option. */
const GAP_STATE_FEATURES = [
	'forced', 'ownHp', 'foeHp', 'ownFaster', 'foeThreat', 'ownBest',
	'ownStatus', 'ownAsleep', 'foeStatus', 'foeAsleep',
	'ownAttackBoost', 'ownDefenceBoost', 'ownSpeedBoost', 'foeAttackBoost', 'foeDefenceBoost', 'foeSpeedBoost',
	'ownAlive', 'ownTeamHp', 'foeAlive', 'foeTeamHp', 'turn', 'pairTurns', 'settled', 'ownIsAnswer', 'foeHasAnswer',
];
/** Option features: one move or one switch. */
const GAP_ACTION_FEATURES = [
	'isMove', 'isSwitch',
	'moveDamage', 'moveKillsMin', 'moveAccuracy', 'movePriority', 'moveStatus', 'moveFails', 'moveSetup',
	'moveInflicts', 'moveRecoil', 'moveSelfDrop', 'moveHeals', 'moveProtect', 'moveBestDamage',
	'switchHp', 'switchTaken', 'switchOhkoed', 'switchDealt', 'switchOhkos', 'switchFaster',
	'switchAnswersCurrent', 'switchAnswersOther',
];
const GAP_FEATURE_NAMES = [...GAP_STATE_FEATURES, ...GAP_ACTION_FEATURES];

/** Registered gap models by id (`model` command); a plan names one in `rules.model`. */
const GAP_MODELS = new Map();

function registerGapModel(model) {
	if (!model || !model.id) throw new Error('gap model needs an id');
	if ((model.features || []).join(',') !== GAP_FEATURE_NAMES.join(',')) {
		throw new Error(`gap model ${model.id} was trained on other features than this executor computes`);
	}
	GAP_MODELS.set(model.id, model);
}

/** The model's score for one feature vector: a ReLU network on standardised inputs. */
function gapModelScore(model, features) {
	let values = features.map((value, index) => (value - model.mean[index]) / model.std[index]);
	model.layers.forEach((layer, depth) => {
		const last = depth === model.layers.length - 1;
		values = layer.b.map((bias, row) => {
			const weights = layer.w[row];
			let sum = bias;
			for (let column = 0; column < values.length; column++) sum += weights[column] * values[column];
			return last || sum > 0 ? sum : 0;
		});
	});
	return values[0];
}

/**
 * A fight plan, in the terms a Nuzlocke player writes one:
 *   lead        species to lead with
 *   answers     {opponent species: [own species, in order of preference]}:
 *               who should be on the field against that opponent. Used for
 *               replacements, and (rule `assign`) to switch in when that
 *               opponent enters, taking the hit the AI aimed at the old active.
 *               "species@NN" counts only while that member has >= NN% HP
 *   conditions  {"own|opponent": [{if: {...}, do: action}, ...]}: checked in
 *               order right after sure KOs; the first rule whose conditions
 *               all hold and whose action is possible decides. Conditions:
 *               theirStatus ("slp", "par", ..., or "any"), theirHpBelow,
 *               ourHpBelow (fractions of max HP). Actions: "move:<move>",
 *               "switch:<species>", "escape" (the bench member that takes the
 *               least from the opponent's best hit); a switch never goes to a
 *               member that hit would knock out
 *   openings    {"own|opponent": move}: first move in that matchup (baits,
 *               setup, Detect into Fake Out / Sucker Punch, ...)
 *   moves       {"own|opponent": move}: default move in that matchup
 *   escapes     {"own|opponent": own species | "auto"}: when the opponent's
 *               best hit would KO us, switch out to that member ("auto": the
 *               bench member that takes the least from it and survives it)
 *   baits       {"own|opponent": move}: use that move whenever the AI is
 *               predicted to pick a bait-able move (`rules.baitTriggers`,
 *               default Sucker Punch and Fake Out) with probability >=
 *               `rules.baitThreshold` (0.5). The prediction is
 *               `rules.baitSamples` (8) separate draws of the AI on the
 *               current state, independent of the draw the trainer then makes
 *   rules       koFirst: take a sure KO when we move first (default on)
 *               assign:  switch to the answer when a new opponent enters (on)
 *               escape:  escape everywhere as if every matchup said "auto"
 *                        (off: escaping is a per-matchup plan decision)
 *               escapeMargin: scales the opponent's max-roll threat (1.0)
 *               fallback: what unmentioned matchups do: "ai" (default) plays
 *                        the Run & Bun AI's own choice for our side, "damage"
 *                        the highest expected-damage move, "model" the option
 *                        the gap model `rules.model` scores highest (it
 *                        also picks replacements the answers leave open)
 *               failChecks: moves that fail right now (`moveFailsNow`) are no
 *                        sure KO and no expected damage, and Sucker Punch /
 *                        Focus Punch are never a sure KO (on by default)
 * Never escapes with a member that has not yet stayed in for a decision, so a
 * chain of switch-ins cannot each take a hit and leave again. Matchups the plan
 * does not mention fall back to `rules.fallback`, and replacements fall back to
 * the Run & Bun AI's own post-KO logic.
 */
function planPolicy(plan) {
	// An answer "own@NN" counts only while that member has at least NN% HP.
	const answers = {};
	for (const [opponent, own] of Object.entries(plan.answers || {})) {
		answers[toID(opponent)] = (Array.isArray(own) ? own : [own]).map(entry => {
			const [name, gate] = String(entry).split('@');
			return { id: toID(name), minHp: gate === undefined ? 0 : Number(gate) / 100 };
		});
	}
	const conditions = {};
	for (const [key, list] of Object.entries(plan.conditions || {})) {
		const [own, opponent] = key.split('|');
		conditions[`${toID(own)}|${toID(opponent)}`] = (Array.isArray(list) ? list : [list]).map(rule => ({
			when: rule.if || {}, action: String(rule.do || ''),
		}));
	}
	const pairMap = table => {
		const result = {};
		for (const [key, value] of Object.entries(table || {})) {
			const [own, opponent] = key.split('|');
			result[`${toID(own)}|${toID(opponent)}`] = toID(value);
		}
		return result;
	};
	const openings = pairMap(plan.openings);
	const moves = pairMap(plan.moves);
	const escapes = pairMap(plan.escapes);
	const baits = pairMap(plan.baits);
	const rules = {
		koFirst: true, assign: true, escape: false, escapeMargin: 1.0, fallback: 'ai', failChecks: true,
		baitTriggers: ['suckerpunch', 'fakeout'], baitThreshold: 0.5, baitSamples: 8, ...(plan.rules || {}),
	};
	const baitTriggers = new Set(rules.baitTriggers.map(toID));
	const gapModel = rules.fallback === 'model' ? GAP_MODELS.get(rules.model) : null;
	if (rules.fallback === 'model' && !gapModel) throw new Error(`gap model ${rules.model} is not loaded`);
	// The open decision being made, if any: {settled, pairTurns, features}.
	let lastGap = null;

	/**
	 * Features of every legal option at an open decision (`GAP_FEATURE_NAMES`
	 * order): {state: [...], actions: {choice: [...]}}. `gap.pairTurns` and
	 * `gap.settled` are the plan memory as `decide` saw it.
	 */
	function gapFeatures(ctx, gap) {
		const battle = ctx.battle;
		const tactics = ctx.tactics();
		const me = ctx.side.active[0];
		const foeSide = battle.sides[1];
		const target = foeSide.active[0];
		const forced = !!ctx.side.activeRequest.forceSwitch;
		const meAlive = !forced && alive(me);
		const targetAlive = alive(target);
		const both = meAlive && targetAlive;
		const clip = (value, high) => Math.max(0, Math.min(high, value));
		const fraction = pokemon => (alive(pokemon) ? pokemon.hp / pokemon.maxhp : 0);
		const boosts = pokemon => (pokemon ?
			[Math.max(pokemon.boosts.atk, pokemon.boosts.spa) / 6, (pokemon.boosts.def + pokemon.boosts.spd) / 12,
				pokemon.boosts.spe / 6] : [0, 0, 0]);
		const ownMoves = both ? tactics.p1.moves : [];
		const foeMoves = both ? tactics.p2.moves : [];
		const switches = targetAlive ? tactics.p1.switches : [];
		const fails = move => rules.failChecks && moveFailsNow(battle, me, target, move.move);
		const working = ownMoves.filter(move => !fails(move));
		let bestDamage = null;
		let bestValue = 0;
		for (const move of working) {
			const value = move.damage * moveAccuracy(battle, move.move);
			if (value > bestValue) {
				bestDamage = move.choice;
				bestValue = value;
			}
		}
		const targetID = speciesID(target);
		const answerIDs = new Set((answers[targetID] || []).map(entry => entry.id));
		const otherAnswerIDs = new Set();
		for (const pokemon of foeSide.pokemon) {
			if (pokemon === target || !alive(pokemon)) continue;
			for (const entry of answers[speciesID(pokemon)] || []) otherAnswerIDs.add(entry.id);
		}
		const teamHp = side => side.pokemon.reduce((sum, pokemon) => sum + fraction(pokemon), 0) / side.pokemon.length;
		const aliveShare = side => side.pokemon.filter(alive).length / side.pokemon.length;
		const state = [
			forced ? 1 : 0,
			meAlive ? fraction(me) : 0,
			targetAlive ? fraction(target) : 0,
			both && tactics.p1.activeSpeed > tactics.p2.activeSpeed ? 1 : 0,
			foeMoves.length ? clip(Math.max(...foeMoves.map(move => move.damage)) / me.hp, 3) : 0,
			working.length ? clip(Math.max(...working.map(move => move.damage)) / target.hp, 3) : 0,
			meAlive && me.status ? 1 : 0,
			meAlive && me.status === 'slp' ? 1 : 0,
			targetAlive && target.status ? 1 : 0,
			targetAlive && target.status === 'slp' ? 1 : 0,
			...boosts(meAlive ? me : null),
			...boosts(targetAlive ? target : null),
			aliveShare(ctx.side),
			teamHp(ctx.side),
			aliveShare(foeSide),
			teamHp(foeSide),
			clip(battle.turn / 30, 2),
			clip((gap.pairTurns || 0) / 5, 2),
			gap.settled ? 1 : 0,
			meAlive && answerIDs.has(speciesID(me)) ? 1 : 0,
			targetAlive && preferredAnswer(ctx, targetID) ? 1 : 0,
		];
		const actions = {};
		for (const choice of ctx.choices) {
			const features = new Array(GAP_ACTION_FEATURES.length).fill(0);
			if (choice.startsWith('move ')) {
				features[0] = 1;
				const move = ownMoves.find(entry => entry.choice === choice);
				if (move) {
					const data = battle.dex.moves.get(move.move);
					const selfBoosts = data.category === 'Status' && data.boosts && (data.target === 'self' || data.target === 'adjacentAllyOrSelf') ?
						Object.values(data.boosts).reduce((sum, stage) => sum + Math.max(0, stage), 0) : 0;
					features[2] = clip(move.damage / target.hp, 3);
					features[3] = move.damage * MIN_ROLL_FRACTION >= target.hp && !move.endures && !fails(move) ? 1 : 0;
					features[4] = moveAccuracy(battle, move.move);
					features[5] = move.priority > 0 ? 1 : 0;
					features[6] = data.category === 'Status' ? 1 : 0;
					features[7] = fails(move) ? 1 : 0;
					features[8] = clip(selfBoosts / 2, 1);
					features[9] = data.status || data.volatileStatus === 'confusion' ? 1 : 0;
					features[10] = data.recoil || data.hasCrashDamage || data.mindBlownRecoil ? 1 : 0;
					features[11] = data.self && data.self.boosts && Object.values(data.self.boosts).some(stage => stage < 0) ? 1 : 0;
					features[12] = data.heal || data.drain ? 1 : 0;
					features[13] = data.stallingMove ? 1 : 0;
					features[14] = choice === bestDamage ? 1 : 0;
				}
			} else if (choice.startsWith('switch ')) {
				features[1] = 1;
				const candidate = ctx.side.pokemon[Number(choice.slice(7)) - 1];
				features[15] = fraction(candidate);
				const entry = switches.find(option => option.choice === choice);
				if (entry) {
					features[16] = clip(entry.takenPercent / 100, 2);
					features[17] = entry.isOhkoed ? 1 : 0;
					features[18] = clip(entry.dealtPercent / 100, 3);
					features[19] = entry.ohkos ? 1 : 0;
					features[20] = entry.faster ? 1 : 0;
				}
				features[21] = answerIDs.has(speciesID(candidate)) ? 1 : 0;
				features[22] = otherAnswerIDs.has(speciesID(candidate)) ? 1 : 0;
			}
			actions[choice] = features;
		}
		return { state, actions };
	}

	/** The option the gap model scores highest at an open decision. */
	function gapModelChoice(ctx, gap) {
		const features = gap.features || (gap.features = gapFeatures(ctx, gap));
		let best = ctx.choices[0];
		let bestScore = -Infinity;
		for (const choice of ctx.choices) {
			const score = gapModelScore(gapModel, features.state.concat(features.actions[choice]));
			if (score > bestScore) {
				best = choice;
				bestScore = score;
			}
		}
		return best;
	}

	/** Share of independent AI draws that pick a bait-able move. */
	function baitProbability(ctx) {
		const foeActive = ctx.battle.sides[1].active[0];
		let hits = 0;
		for (let sample = 0; sample < rules.baitSamples; sample++) {
			const choice = sampleAIChoice(ctx.state(), 'p2', ctx.predictRand, ctx.counters);
			if (!choice.startsWith('move ')) continue;
			const slot = foeActive.moveSlots[Number(choice.slice(5)) - 1];
			if (slot && baitTriggers.has(slot.id)) hits++;
		}
		return hits / rules.baitSamples;
	}

	function moveChoice(ctx, moveID) {
		const active = ctx.side.activeRequest.active[0];
		const index = active.moves.findIndex(move => move.id === moveID);
		if (index < 0) return null;
		const choice = `move ${index + 1}`;
		return ctx.choices.includes(choice) ? choice : null;
	}

	function switchChoice(ctx, ownID) {
		const party = ctx.side.pokemon;
		for (let index = 0; index < party.length; index++) {
			if (speciesID(party[index]) === ownID && !party[index].isActive && alive(party[index])) {
				const choice = `switch ${index + 1}`;
				return ctx.choices.includes(choice) ? choice : null;
			}
		}
		return null;
	}

	function preferredAnswer(ctx, opponentID) {
		for (const { id, minHp } of answers[opponentID] || []) {
			if (ctx.side.pokemon.some(pokemon =>
				speciesID(pokemon) === id && alive(pokemon) && pokemon.hp >= minHp * pokemon.maxhp)) return id;
		}
		return null;
	}

	/** Every condition of a rule holds (theirStatus, theirHpBelow, ourHpBelow). */
	function conditionHolds(when, me, target) {
		if (when.theirStatus !== undefined) {
			const status = target.status || '';
			if (when.theirStatus === 'any' ? !status : status !== toID(when.theirStatus)) return false;
		}
		if (when.theirHpBelow !== undefined && !(target.hp < when.theirHpBelow * target.maxhp)) return false;
		if (when.ourHpBelow !== undefined && !(me.hp < when.ourHpBelow * me.maxhp)) return false;
		return true;
	}

	/**
	 * A switch out: to `ownID`, or ("auto") to the bench member that takes the
	 * least from the opponent's best hit and deals the most; never one that hit
	 * would knock out.
	 */
	function bestEscape(ctx, mine, ownID) {
		const options = mine.switches
			.filter(entry => ctx.choices.includes(entry.choice) && !entry.isOhkoed)
			.filter(entry => ownID === 'auto' || toID(entry.pokemon) === ownID)
			.sort((a, b) => a.takenPercent - b.takenPercent || b.dealtPercent - a.dealtPercent);
		return options.length ? options[0].choice : null;
	}

	function conditionAction(ctx, action, mine) {
		if (action === 'escape') return bestEscape(ctx, mine, 'auto');
		if (action.startsWith('switch:')) return bestEscape(ctx, mine, toID(action.slice(7)));
		if (action.startsWith('move:')) return moveChoice(ctx, toID(action.slice(5)));
		return null;
	}

	function replacement(ctx, target) {
		if (target) {
			const ownID = preferredAnswer(ctx, speciesID(target));
			const choice = ownID && switchChoice(ctx, ownID);
			if (choice) return ['replace-answer', choice];
			lastGap = { settled: false, pairTurns: 0 };
			if (gapModel) return ['replace-model', gapModelChoice(ctx, lastGap)];
			return ['replace-ai', sampleAIChoice(ctx.state(), 'p1', ctx.rand, ctx.counters)];
		}
		return ['replace-order', firstSwitch(ctx.choices)];
	}

	function decide(ctx) {
		const foe = ctx.battle.sides[1];
		const target = foe.active[0];
		if (ctx.side.activeRequest.forceSwitch) return replacement(ctx, alive(target) ? target : null);

		const me = ctx.side.active[0];
		const ownID = speciesID(me);
		const opponentID = speciesID(target);
		const pair = `${ownID}|${opponentID}`;
		// Identities are `fullname`s, not objects, so the memory stays valid for a
		// battle restored from a serialized state (replanning rollouts).
		const memory = ctx.memory;
		const newOpponent = memory.target !== target.fullname;
		const settled = memory.lastActive === me.fullname;
		if (memory.pair !== pair) {
			memory.pair = pair;
			memory.pairTurns = 0;
		}
		memory.target = target.fullname;
		memory.lastActive = me.fullname;
		const tactics = ctx.tactics();
		const mine = tactics.p1;
		const theirs = tactics.p2;
		const legalMoves = mine.moves.filter(move => ctx.choices.includes(move.choice));
		// Moves that fail right now (Steel Roller without terrain, ...) deal no damage.
		const working = rules.failChecks ?
			legalMoves.filter(move => !moveFailsNow(ctx.battle, me, target, move.move)) : legalMoves;
		const faster = mine.activeSpeed > theirs.activeSpeed;

		let sure = [];
		if (rules.koFirst) {
			sure = working.filter(move =>
				!(rules.failChecks && (UNSURE_MOVES.has(move.move) || move.endures)) &&
				move.damage * MIN_ROLL_FRACTION >= target.hp && (faster || move.priority > 0));
			if (sure.length) {
				sure.sort((a, b) =>
					moveAccuracy(ctx.battle, b.move) - moveAccuracy(ctx.battle, a.move) || b.priority - a.priority);
				return ['ko-first', sure[0].choice];
			}
		}

		for (const rule of conditions[pair] || []) {
			if (!conditionHolds(rule.when, me, target)) continue;
			const choice = conditionAction(ctx, rule.action, mine);
			if (choice) return ['condition', choice];
		}

		if (rules.assign && newOpponent) {
			const answer = preferredAnswer(ctx, opponentID);
			if (answer && answer !== ownID) {
				const score = mine.switches.find(entry => toID(entry.pokemon) === answer);
				const choice = switchChoice(ctx, answer);
				if (choice && score && !score.isOhkoed) return ['assign', choice];
			}
		}

		const escapeTo = escapes[pair] || (rules.escape ? 'auto' : null);
		if (escapeTo && settled && theirs.moves.length) {
			const threat = Math.max(...theirs.moves.map(move => move.damage));
			if (threat * rules.escapeMargin >= me.hp) {
				const choice = bestEscape(ctx, mine, escapeTo);
				if (choice) return ['escape', choice];
			}
		}

		if (baits[pair]) {
			const choice = moveChoice(ctx, baits[pair]);
			if (choice && baitProbability(ctx) >= rules.baitThreshold) return ['bait', choice];
		}
		if (memory.pairTurns === 0 && openings[pair]) {
			const choice = moveChoice(ctx, openings[pair]);
			if (choice) return ['opening', choice];
		}
		if (moves[pair]) {
			const choice = moveChoice(ctx, moves[pair]);
			if (choice) return ['move', choice];
		}
		lastGap = { settled, pairTurns: memory.pairTurns };
		if (gapModel) return ['fallback-model', gapModelChoice(ctx, lastGap)];
		if (rules.fallback === 'ai') return ['fallback-ai', sampleAIChoice(ctx.state(), 'p1', ctx.rand, ctx.counters)];
		let best = null;
		let bestValue = 0;
		for (const move of working) {
			const value = move.damage * moveAccuracy(ctx.battle, move.move);
			if (value > bestValue) {
				best = move;
				bestValue = value;
			}
		}
		if (best) return ['fallback-damage', best.choice];
		const anyMove = ctx.choices.find(choice => choice.startsWith('move '));
		return ['fallback-damage', anyMove || ctx.choices[0]];
	}

	return {
		lead: plan.lead || null,
		choose(ctx) {
			lastGap = null;
			const [rule, choice] = decide(ctx);
			ctx.counters.rules[rule] = (ctx.counters.rules[rule] || 0) + 1;
			ctx.memory.lastRule = rule;
			if (!ctx.side.activeRequest.forceSwitch) ctx.memory.pairTurns++;
			if (ctx.gapHook && lastGap && GAP_RULES.has(rule)) {
				const gap = lastGap;
				ctx.gapHook({ rule, choice, features: () => gap.features || (gap.features = gapFeatures(ctx, gap)) });
			}
			return choice;
		},
	};
}

// ---------------------------------------------------------------------------
// Battle loop

function orderedTeam(team, leadSpecies) {
	if (!leadSpecies) return team;
	const leadID = toID(leadSpecies);
	const index = team.findIndex(set => toID(set.species) === leadID);
	if (index <= 0) return team;
	return [team[index], ...team.slice(0, index), ...team.slice(index + 1)];
}

function streamsFor(seed) {
	return {
		aiRand: mulberry32(seed ^ 0x5bd1e995),
		policyRand: mulberry32(seed ^ 0x27d4eb2f),
		predictRand: mulberry32(seed ^ 0x165667b1),
		replanRand: mulberry32(seed ^ 0x2545f491),
	};
}

/** A choice string as a readable action: the move id, or "switch:<species>". */
function choiceLabel(side, choice) {
	if (!choice) return null;
	if (choice.startsWith('move ')) {
		// The request's own move list: a locked move (Bide, Outrage, ...) is
		// offered as its only entry, so move slots would mislabel it.
		const requested = side.activeRequest && side.activeRequest.active && side.activeRequest.active[0];
		const entry = requested && requested.moves[Number(choice.slice(5)) - 1];
		return (entry && entry.id) || side.active[0].moveSlots[Number(choice.slice(5)) - 1]?.id || choice;
	}
	if (choice.startsWith('switch ')) return `switch:${speciesID(side.pokemon[Number(choice.slice(7)) - 1])}`;
	return choice;
}

/**
 * Play `battle` (fresh or restored) to its end or `maxTurns`. `options.memory`
 * seeds the policy memory, `options.firstChoice` replaces the policy's first
 * player decision, `options.keepLog` records a decision timeline, and
 * `options.stopAt` ({turn, forced}) stops at our first decision on or after
 * that turn (a replacement only if `forced`), returning the state and the
 * policy memory there as `stopped`.
 */
function runLoop(battle, setup, policy, streams, options = {}) {
	const counters = { aiExecutions: 0, decisions: 0, switches: 0, rules: {} };
	// "fainted species|opponent active when the turn started", one per player
	// faint, and the turn each happened in; the same turns for opponent KOs.
	const deathPairs = [];
	const deathTurns = [];
	const koEvents = [];
	const memory = options.memory || {};
	const [p1, p2] = battle.sides;
	const pairActions = {};
	const timeline = options.keepLog ? [] : null;
	const maxTurns = options.maxTurns || setup.maxTurns;
	let firstChoice = options.firstChoice || null;
	let error = null;
	let stopped = null;
	const actionLabel = choiceLabel;
	const hpText = pokemon => (pokemon ? `${pokemon.species.name} ${Math.round(100 * pokemon.hp / pokemon.maxhp)}%` : '-');

	try {
		while (!battle.ended && battle.turn <= maxTurns) {
			const p1Choices = p1.isChoiceDone() ? [] : legalChoices(p1);
			const p2Choices = p2.isChoiceDone() ? [] : legalChoices(p2);
			if (!p1Choices.length && !p2Choices.length) throw new Error('No side has a pending choice');
			let stateCache = null;
			const state = () => stateCache || (stateCache = compactState(battle));
			let tacticsCache = null;
			const tactics = () => tacticsCache || (tacticsCache = lazyTactics(JSON.stringify(state())));

			if (options.stopAt && p1Choices.length > 1 && battle.turn >= options.stopAt.turn &&
				(options.stopAt.forced || !p1.activeRequest.forceSwitch)) {
				stopped = { state: state(), memory: JSON.parse(JSON.stringify(memory)), turn: battle.turn };
				break;
			}
			let p1Choice = null;
			if (p1Choices.length) {
				if (firstChoice && p1Choices.includes(firstChoice)) {
					p1Choice = firstChoice;
					memory.lastRule = 'forced';
				} else {
					const ctx = {
						battle, side: p1, choices: p1Choices, state, tactics, rand: streams.policyRand,
						predictRand: streams.predictRand, replanRand: streams.replanRand, counters, memory, setup,
					};
					if (options.gapHook) ctx.gapHook = info => options.gapHook(info, ctx);
					p1Choice = policy.choose(ctx);
				}
				firstChoice = null;
				if (!p1Choices.includes(p1Choice)) throw new Error(`Policy chose illegal ${p1Choice}`);
				counters.decisions++;
				if (p1Choice.startsWith('switch ') && !p1.activeRequest.forceSwitch) counters.switches++;
				const pair = `${speciesID(p1.active[0])}|${speciesID(p2.active[0])}`;
				const actions = pairActions[pair] || (pairActions[pair] = {});
				const label = actionLabel(p1, p1Choice);
				actions[label] = (actions[label] || 0) + 1;
			}
			let p2Choice = null;
			if (p2Choices.length) {
				if (p2.activeRequest.forceSwitch && !alive(p1.active[0])) {
					p2Choice = firstSwitch(p2Choices);
				} else {
					// Read-only observer of the AI's real decisions (measure_ai_certainty.js).
					if (options.aiHook) options.aiHook({ state, battle, choices: p2Choices });
					p2Choice = sampleAIChoice(state(), 'p2', streams.aiRand, counters);
				}
			}
			if (timeline) {
				const entry = {
					turn: battle.turn,
					own: hpText(p1.active[0]),
					opponent: hpText(p2.active[0]),
					action: actionLabel(p1, p1Choice),
					rule: p1Choice ? memory.lastRule || null : null,
					trainer: actionLabel(p2, p2Choice),
				};
				if (counters.lastSearch) entry.search = counters.lastSearch;
				timeline.push(entry);
				memory.lastRule = null;
			}
			counters.lastSearch = null;
			if (tacticsCache) tacticsCache.destroy();
			const aliveBefore = p1.pokemon.map(pokemon => (alive(pokemon) ? pokemon : null));
			const opponentAliveBefore = p2.pokemon.map(pokemon => (alive(pokemon) ? pokemon : null));
			const opponentBefore = speciesID(p2.active[0]);
			const turnBefore = battle.turn;
			if (p1Choice && !battle.choose('p1', p1Choice)) throw new Error(`Rejected p1 choice ${p1Choice}`);
			if (p2Choice && !battle.choose('p2', p2Choice)) throw new Error(`Rejected p2 choice ${p2Choice}`);
			for (const pokemon of aliveBefore) {
				if (pokemon && !alive(pokemon)) {
					deathPairs.push(`${speciesID(pokemon)}|${opponentBefore}`);
					deathTurns.push(turnBefore);
				}
			}
			for (const pokemon of opponentAliveBefore) {
				if (pokemon && !alive(pokemon)) koEvents.push({ species: speciesID(pokemon), turn: turnBefore });
			}
		}
	} catch (caught) {
		error = String(caught && caught.stack || caught);
	}
	return { counters, pairActions, deathPairs, deathTurns, koEvents, timeline, error, stopped };
}

function fainted(side) {
	return side.pokemon.filter(pokemon => !alive(pokemon)).map(pokemon => pokemon.species.name);
}

// ---------------------------------------------------------------------------
// Gauntlets: battles that follow one another without healing

/** The fight's battles in order: its trainer, then any gauntlet battles after it. */
function stagesOf(setup) {
	return [{ trainer: setup.trainer, opponentTeam: setup.opponentTeam }, ...(setup.nextBattles || [])];
}

/** Battle seed of a gauntlet's later battle; the first battle keeps the fight's seed. */
function stageSeed(seed, stage) {
	return stage ? (seed + Math.imul(stage, 0x9e3779b1)) >>> 0 : seed;
}

/**
 * What our side carries into the next battle of a gauntlet, exactly as
 * `rollout/gauntlet.py` `carryover_from_state` extracts it: HP, major status
 * and base-move PP in the team's original order, the held item unless a berry
 * was eaten. Battle-only effects (boosts, a knocked-off item) end with the battle.
 */
function carryoverOf(battle) {
	const side = battle.toJSON().sides[0];
	const encoded = String(side.team);
	const tokens = encoded.includes(',') ? encoded.split(',') : encoded.split('');
	return {
		side: 'p1',
		pokemon: tokens.map(token => side.pokemon[Number(token) - 1]).map(pokemon => ({
			species: pokemon.set.species,
			hp: pokemon.hp,
			maxhp: pokemon.maxhp,
			status: toID(pokemon.status),
			item: pokemon.ateBerry && !pokemon.item ? '' : toID(pokemon.set.item),
			moves: (pokemon.baseMoveSlots || pokemon.moveSlots).map(slot => ({ id: toID(slot.id), pp: slot.pp })),
		})),
	};
}

/** A fresh battle of one stage; a later stage starts from `carryover` (the engine's own `gauntletcarryover`). */
function startBattle(setup, team, stage, seed, carryover = null) {
	const battle = new Battle({ formatid: setup.formatId, seed: showdownSeed(seed) });
	recordHiddenStarts(battle.dex);
	battle.setPlayer('p1', { name: 'Player', team });
	if (carryover) BattleStream.prototype.applyGauntletCarryover.call({ battle }, carryover);
	battle.setPlayer('p2', { name: stage.trainer, team: stage.opponentTeam });
	return battle;
}

function playBattle(setup, policySpec, seed, keepLog = false, hooks = {}) {
	const policy = hooks.policy || makePolicy(policySpec);
	const team = orderedTeam(setup.playerTeam, policy.lead);
	const stages = stagesOf(setup);
	const gauntlet = stages.length > 1;
	const record = {
		seed, won: false, ended: false, turns: 0, playerFainted: [], opponentFainted: [], playerHP: 0,
		decisions: 0, switches: 0, aiExecutions: 0, pairActions: {}, deathPairs: [], rules: {},
		// Online engine only: search counts, and every decision it overrode.
		online: null, deviations: [], error: null,
	};
	if (gauntlet) record.stages = [];
	if (keepLog) {
		record.log = [];
		record.timeline = [];
	}
	let carryover = null;
	for (let index = 0; index < stages.length; index++) {
		const battleSeed = stageSeed(seed, index);
		const battle = startBattle(setup, team, stages[index], battleSeed, carryover);
		const [p1, p2] = battle.sides;
		const loop = runLoop(battle, setup, policy, streamsFor(battleSeed), {
			keepLog, memory: gauntlet ? { stage: index } : undefined, gapHook: hooks.gapHook, aiHook: hooks.aiHook,
		});
		const { counters } = loop;
		record.won = battle.winner === 'Player';
		record.ended = battle.ended;
		record.turns += battle.turn;
		// Carried-over faints stay fainted, so the last battle lists every death.
		record.playerFainted = fainted(p1);
		record.opponentFainted.push(...fainted(p2));
		record.playerHP = p1.pokemon.reduce((sum, pokemon) => sum + pokemon.hp / pokemon.maxhp, 0) / p1.pokemon.length;
		record.decisions += counters.decisions;
		record.switches += counters.switches;
		record.aiExecutions += counters.aiExecutions;
		for (const [pair, actions] of Object.entries(loop.pairActions)) {
			const merged = record.pairActions[pair] || (record.pairActions[pair] = {});
			for (const [label, count] of Object.entries(actions)) merged[label] = (merged[label] || 0) + count;
		}
		record.deathPairs.push(...loop.deathPairs);
		for (const [rule, count] of Object.entries(counters.rules)) record.rules[rule] = (record.rules[rule] || 0) + count;
		if (counters.online) {
			const online = record.online || (record.online = { searched: 0, deviations: 0, candidates: 0, rollouts: 0 });
			for (const key of Object.keys(online)) online[key] += counters.online[key] || 0;
		}
		for (const deviation of counters.deviations || []) {
			record.deviations.push(gauntlet ? { stage: index + 1, ...deviation } : deviation);
		}
		record.error = loop.error;
		if (gauntlet) {
			record.stages.push({
				trainer: stages[index].trainer, won: record.won, turns: battle.turn,
				playerFainted: fainted(p1), opponentFainted: fainted(p2),
			});
		}
		if (keepLog) {
			if (index) record.log.push(`|stage|${index + 1}|${stages[index].trainer}`);
			record.log.push(...battle.log);
			record.timeline.push(...(gauntlet ? loop.timeline.map(entry => ({ stage: index + 1, ...entry })) : loop.timeline));
		}
		const next = record.won && !loop.error && index + 1 < stages.length;
		if (next) carryover = carryoverOf(battle);
		battle.destroy();
		if (!next) break;
	}
	return record;
}

// ---------------------------------------------------------------------------
// Replanning

/**
 * One rollout from a saved state: `firstChoice` now, the plan afterwards, the
 * trainer AI throughout. The rollout gets its own battle PRNG and AI stream
 * from `seed`, so it never sees the real battle's future rolls. Returns the
 * outcome the objectives need, plus who fainted during the turn of the first
 * choice (species ids). In a gauntlet (`memory.stage` says which battle the
 * state is in), a won battle is followed by the gauntlet's later battles under
 * the plan, so the outcome covers the whole gauntlet.
 */
function rolloutRecord(setup, plan, stateString, firstChoice, memory, seed, maxTurns, redrawHidden = false) {
	let battle = Battle.fromJSON(stateString);
	battle.restart(() => {});
	recordHiddenStarts(battle.dex);
	battle.prng = new PRNG(showdownSeed(seed).join(','));
	// The same seed redraws the same lengths for every option, so the options stay paired.
	if (redrawHidden) redrawHiddenLengths(battle, mulberry32((seed ^ 0x5bd1e995) >>> 0));
	const startTurn = battle.turn;
	const policy = planPolicy(plan);
	const loop = runLoop(battle, setup, policy, streamsFor(seed), {
		memory: JSON.parse(JSON.stringify(memory)), firstChoice, maxTurns,
	});
	const stages = stagesOf(setup);
	const stage = (memory && memory.stage) || 0;
	const earlier = stages.slice(0, stage).reduce((sum, entry) => sum + entry.opponentTeam.length, 0);
	const record = {
		won: battle.winner === 'Player',
		removed: earlier + fainted(battle.sides[1]).length,
		opponents: stages.reduce((sum, entry) => sum + entry.opponentTeam.length, 0),
		deaths: fainted(battle.sides[0]).length,
		firstTurnDeaths: loop.deathPairs
			.filter((_, index) => loop.deathTurns[index] === startTurn)
			.map(pair => pair.split('|')[0]),
		firstTurnKOs: loop.koEvents.filter(event => event.turn === startTurn).map(event => event.species),
	};
	let error = loop.error;
	for (let index = stage + 1; record.won && !error && index < stages.length; index++) {
		const carryover = carryoverOf(battle);
		battle.destroy();
		battle = startBattle(setup, orderedTeam(setup.playerTeam, policy.lead), stages[index], stageSeed(seed, index), carryover);
		error = runLoop(battle, setup, policy, streamsFor(stageSeed(seed, index)), { memory: { stage: index } }).error;
		record.won = battle.winner === 'Player';
		record.removed += fainted(battle.sides[1]).length;
		record.deaths = fainted(battle.sides[0]).length;
	}
	battle.destroy();
	if (error) throw new Error(`rollout failed: ${error}`);
	return record;
}

/**
 * A battle's value under an objective: "win" (1 or 0), "soft-win"
 * (base ^ (removed - opponents), a win is worth 1) or "nuzlocke" (soft-win
 * times deathFactor ^ our deaths, as in `fight_planner.PlanScore`).
 */
function battleValue(record, objective) {
	if (objective.kind === 'win') return record.won ? 1 : 0;
	const value = objective.base ** (record.removed - record.opponents);
	if (objective.kind === 'nuzlocke') return value * objective.deathFactor ** record.deaths;
	return value;
}

/** Value of playing `firstChoice` now and the plan afterwards, from a saved state. */
function rolloutValue(setup, plan, stateString, firstChoice, memory, seed, objective, redrawHidden = false) {
	return battleValue(
		rolloutRecord(setup, plan, stateString, firstChoice, memory, seed, objective.maxTurns, redrawHidden), objective
	);
}

/**
 * Receding-horizon replanning on top of a plan. At each move decision, every
 * legal option is played out `rollouts` times (that option now, the plan
 * afterwards, the trainer AI throughout) from a copy of the current state,
 * with the same rollout seeds for every option, and the best mean is taken.
 * The plan's own choice is kept unless another option beats it by `margin`.
 * Replacements after a faint stay with the plan.
 */
function replanPolicy(plan, options = {}) {
	const base = planPolicy(plan);
	const config = { rollouts: 6, margin: 0.0, objective: 'soft-win', base: 2, horizon: 0, redrawHidden: true, ...options };
	return {
		lead: base.lead,
		choose(ctx) {
			const planChoice = base.choose(ctx);
			if (ctx.side.activeRequest.forceSwitch || ctx.choices.length < 2) return planChoice;
			const stateString = JSON.stringify(ctx.state());
			const memory = JSON.parse(JSON.stringify(ctx.memory));
			const seeds = [];
			for (let k = 0; k < config.rollouts; k++) seeds.push(Math.floor(ctx.replanRand() * 0x7fffffff));
			const objective = {
				kind: config.objective, base: config.base,
				maxTurns: config.horizon ? ctx.battle.turn + config.horizon : ctx.setup.maxTurns,
			};
			let best = planChoice;
			let bestValue = -Infinity;
			let planValue = -Infinity;
			for (const choice of ctx.choices) {
				let total = 0;
				for (const seed of seeds) {
					total += rolloutValue(ctx.setup, plan, stateString, choice, memory, seed, objective, config.redrawHidden);
				}
				const value = total / seeds.length;
				if (choice === planChoice) planValue = value;
				if (value > bestValue) {
					best = choice;
					bestValue = value;
				}
			}
			ctx.counters.rollouts = (ctx.counters.rollouts || 0) + seeds.length * ctx.choices.length;
			if (best !== planChoice && bestValue > planValue + config.margin) {
				ctx.memory.lastRule = 'replan';
				ctx.counters.rules.replan = (ctx.counters.rules.replan || 0) + 1;
				return best;
			}
			return planChoice;
		},
	};
}

// ---------------------------------------------------------------------------
// Online turn engine

const ONLINE_DEFAULTS = {
	// Battle value being maximised (see `battleValue`).
	objective: 'nuzlocke', base: 2, deathFactor: 0.75,
	// Rollout turns (0 = play every rollout to the end of the battle).
	horizon: 0,
	// Racing: rollouts per option added each round (cumulative 16 ... 256).
	batches: [16, 16, 32, 64, 128],
	// Drop an option once its paired gain over the plan's choice cannot
	// plausibly exceed minGain: mean + zDrop * SE <= minGain.
	zDrop: 2.0,
	// After racing, the best surviving option is a candidate if its gain
	// clears zSelect standard errors ...
	zSelect: 2.0,
	// ... and replaces the plan's choice only if its gain is confirmed on this
	// many fresh paired rollouts by zConfirm standard errors (0: no confirmation).
	confirm: 128,
	zConfirm: 2.0,
	minGain: 0.0,
	// Rollouts per decision, all options together: no new racing round starts
	// beyond this (the first round always runs, and confirmation comes on top).
	maxRollouts: 1500,
	// Also search the replacement after one of our Pokemon faints.
	replacements: true,
	// Traces only: exact one-turn risk at every searched decision (see `exactTurnRisk`).
	exactRisk: null,
	// Redraw the running hidden lengths (sleep, confusion, partial trapping, locked
	// moves) in every rollout, so the search does not know when they end
	// (false = the behaviour of the production run final-v1).
	redrawHidden: true,
};

function onlineConfig(options) {
	return { ...ONLINE_DEFAULTS, ...(options || {}) };
}

function meanAndError(values) {
	const n = values.length;
	if (!n) return { mean: 0, se: Infinity, n };
	const mean = values.reduce((sum, value) => sum + value, 0) / n;
	if (n < 2) return { mean, se: Infinity, n };
	const variance = values.reduce((sum, value) => sum + (value - mean) ** 2, 0) / (n - 1);
	return { mean, se: Math.sqrt(variance / n), n };
}

/**
 * The online engine's choice at one decision state.
 *
 * Every legal option is played out on shared rollout seeds (that option now,
 * the plan afterwards, the trainer AI throughout) and raced against the
 * plan's own choice. After each round, an option whose paired gain over the
 * plan's choice cannot plausibly exceed `minGain` is dropped. The best
 * survivor becomes a candidate if its gain clears `zSelect` standard errors,
 * and the plan is overridden only if that gain is confirmed on `confirm`
 * fresh seeds. Taking the best of several noisy means can make
 * replanning worse than the plan; confirmation on fresh seeds keeps that
 * selection from causing a deviation by itself. With exact values this is
 * the rollout algorithm: one step of lookahead on top of a fixed plan, which
 * can only improve on the plan.
 *
 * Returns the choice, the plan's choice, the per-option statistics (paired
 * gain and its standard error, win rate, deaths, who fainted in the first
 * turn), the candidate and its confirmation, and the rollouts spent.
 */
function searchDecision({ setup, plan, stateString, memory, choices, planChoice, config, nextSeed, labels, turn }) {
	const objective = {
		kind: config.objective, base: config.base, deathFactor: config.deathFactor,
		maxTurns: config.horizon ? turn + config.horizon : setup.maxTurns,
	};
	const tallies = new Map(choices.map(choice => [choice, {
		values: [], wins: 0, winDeaths: {}, deaths: 0, firstTurnDeaths: {}, firstTurnKOs: 0,
	}]));
	let rollouts = 0;
	const play = (choice, seed, tally) => {
		const record = rolloutRecord(setup, plan, stateString, choice, memory, seed, objective.maxTurns, config.redrawHidden);
		rollouts++;
		const value = battleValue(record, objective);
		if (tally) {
			tally.values.push(value);
			if (record.won) {
				tally.wins++;
				tally.winDeaths[record.deaths] = (tally.winDeaths[record.deaths] || 0) + 1;
			}
			tally.deaths += record.deaths;
			for (const species of record.firstTurnDeaths) {
				tally.firstTurnDeaths[species] = (tally.firstTurnDeaths[species] || 0) + 1;
			}
			if (record.firstTurnKOs.length) tally.firstTurnKOs++;
		}
		return value;
	};
	const planTally = tallies.get(planChoice);
	// Every option still racing has been played on every seed so far, so its
	// values line up with the plan choice's by index.
	const gainOf = choice => meanAndError(
		tallies.get(choice).values.map((value, index) => value - planTally.values[index])
	);
	let active = choices.filter(choice => choice !== planChoice);
	let rounds = 0;
	for (const batch of config.batches) {
		if (!active.length) break;
		if (rounds > 0 && rollouts + batch * (active.length + 1) > config.maxRollouts) break;
		for (let k = 0; k < batch; k++) {
			const seed = nextSeed();
			play(planChoice, seed, planTally);
			for (const choice of active) play(choice, seed, tallies.get(choice));
		}
		rounds++;
		active = active.filter(choice => {
			const { mean, se } = gainOf(choice);
			return mean + config.zDrop * se > config.minGain;
		});
		if (active.length > 1) {
			// A clear winner ends the race early.
			const ranked = active.map(choice => gainOf(choice)).sort((a, b) => b.mean - a.mean);
			const floor = ranked[0].mean - config.zSelect * ranked[0].se;
			if (floor > config.minGain && ranked.slice(1).every(other => other.mean + config.zDrop * other.se < floor)) break;
		}
	}
	let candidate = null;
	for (const choice of active) {
		const gain = gainOf(choice);
		if (gain.mean - config.zSelect * gain.se > config.minGain && (!candidate || gain.mean > candidate.gain)) {
			candidate = { choice, label: labels[choice], gain: gain.mean, se: gain.se, n: gain.n };
		}
	}
	let confirm = null;
	let choice = planChoice;
	if (candidate) {
		if (config.confirm > 0) {
			const differences = [];
			for (let k = 0; k < config.confirm; k++) {
				const seed = nextSeed();
				const planValue = play(planChoice, seed, null);
				differences.push(play(candidate.choice, seed, null) - planValue);
			}
			confirm = meanAndError(differences);
			if (confirm.mean > config.minGain && confirm.mean > config.zConfirm * confirm.se) choice = candidate.choice;
		} else {
			choice = candidate.choice;
		}
	}
	const options = choices.map(option => {
		const tally = tallies.get(option);
		const n = tally.values.length;
		const entry = {
			choice: option,
			label: labels[option],
			plan: option === planChoice,
			n,
			value: n ? tally.values.reduce((sum, value) => sum + value, 0) / n : null,
			win: n ? tally.wins / n : null,
			winDeaths: tally.winDeaths,
			meanDeaths: n ? tally.deaths / n : null,
			firstTurnDeaths: Object.fromEntries(
				Object.entries(tally.firstTurnDeaths).map(([species, count]) => [species, count / n])
			),
			firstTurnKO: n ? tally.firstTurnKOs / n : null,
		};
		if (option !== planChoice) {
			const gain = gainOf(option);
			entry.gain = gain.mean;
			entry.se = Number.isFinite(gain.se) ? gain.se : null;
			entry.dropped = !active.includes(option);
		}
		return entry;
	});
	return {
		choice, planChoice, deviated: choice !== planChoice, rollouts, rounds, options, candidate,
		confirm: confirm && { gain: confirm.mean, se: Number.isFinite(confirm.se) ? confirm.se : null, n: confirm.n },
	};
}

/**
 * Exact one-turn risk of every option at a decision state: the probability
 * that each of our Pokemon faints during this turn, that any does, and that
 * the opposing active is knocked out.
 *
 * Every accuracy, critical-hit, damage-roll and secondary-effect outcome of
 * the turn is enumerated with its exact weight (`sim/rng-branches.ts`). The
 * trainer AI's choice is not: its own random checks make exact enumeration
 * intractable (20,000 executions did not finish on a Brawly state), so
 * its distribution comes from `aiSamples` independent draws. When a joint
 * action needs more than `maxExecutions` simulator runs, enumeration stops
 * and the unexplored probability is reported (`unexplored`), so each risk is
 * known to lie between the reported value and that value plus `unexplored`.
 */
function exactTurnRisk(stateString, choices, labels, options = {}) {
	const { aiSamples = 64, maxExecutions = 20000, seed = 1 } = options || {};
	const state = JSON.parse(stateString);
	const keyOf = pokemon => (pokemon.set && (pokemon.set.name || pokemon.set.species)) || pokemon.details;
	const speciesOf = pokemon => (pokemon.set && pokemon.set.species) || keyOf(pokemon);
	const isDown = pokemon => pokemon.fainted || pokemon.hp <= 0;
	const ourAlive = new Map(state.sides[0].pokemon.filter(pokemon => !isDown(pokemon))
		.map(pokemon => [keyOf(pokemon), speciesOf(pokemon)]));
	const theirActive = state.sides[1].pokemon.find(pokemon => pokemon.isActive && !isDown(pokemon));
	const theirKey = theirActive ? keyOf(theirActive) : null;

	const restored = Battle.fromJSON(stateString);
	restored.restart(() => {});
	const p2 = restored.sides[1];
	const p2Pending = !p2.isChoiceDone() && legalChoices(p2).length > 0;
	const aiCounts = new Map();
	const counters = { aiExecutions: 0 };
	if (p2Pending) {
		const rand = mulberry32(seed ^ 0x3c6ef372);
		for (let k = 0; k < aiSamples; k++) {
			const aiChoice = sampleAIChoice(state, 'p2', rand, counters);
			aiCounts.set(aiChoice, (aiCounts.get(aiChoice) || 0) + 1);
		}
	} else {
		aiCounts.set(null, 1);
	}
	const aiTotal = [...aiCounts.values()].reduce((sum, count) => sum + count, 0);
	const aiDistribution = [...aiCounts.entries()].filter(([aiChoice]) => aiChoice).map(([aiChoice, count]) => ({
		choice: aiChoice, label: choiceLabel(p2, aiChoice), share: count / aiTotal,
	})).sort((a, b) => b.share - a.share);
	restored.destroy();

	const enumerate = joint => {
		const stack = [[[], 1]];
		const faint = {};
		let executions = 0;
		let explored = 0;
		let anyFaint = 0;
		let knockout = 0;
		while (stack.length && executions < maxExecutions) {
			const [decisions, probability] = stack.pop();
			executions++;
			const result = runRNGBranch({ state: JSON.parse(stateString), choices: joint, decisions, compact: true });
			if (result.status === 'branch') {
				const { outcomes, totalWeight } = result.point.distribution;
				for (let index = outcomes.length - 1; index >= 0; index--) {
					stack.push([[...decisions, outcomes[index].decision], probability * outcomes[index].weight / totalWeight]);
				}
				continue;
			}
			explored += probability;
			let down = false;
			for (const pokemon of result.state.sides[0].pokemon) {
				const key = keyOf(pokemon);
				if (ourAlive.has(key) && isDown(pokemon)) {
					faint[key] = (faint[key] || 0) + probability;
					down = true;
				}
			}
			if (down) anyFaint += probability;
			if (theirKey && result.state.sides[1].pokemon.some(pokemon => keyOf(pokemon) === theirKey && isDown(pokemon))) {
				knockout += probability;
			}
		}
		return { faint, anyFaint, knockout, explored, executions, complete: !stack.length };
	};

	const perOption = choices.map(choice => {
		const faint = {};
		let anyFaint = 0;
		let knockout = 0;
		let unexplored = 0;
		let executions = 0;
		let complete = true;
		for (const [aiChoice, count] of aiCounts) {
			const weight = count / aiTotal;
			const result = enumerate(aiChoice ? { p1: choice, p2: aiChoice } : { p1: choice });
			for (const [key, probability] of Object.entries(result.faint)) {
				faint[ourAlive.get(key)] = (faint[ourAlive.get(key)] || 0) + weight * probability;
			}
			anyFaint += weight * result.anyFaint;
			knockout += weight * result.knockout;
			unexplored += weight * Math.max(0, 1 - result.explored);
			executions += result.executions;
			complete = complete && result.complete;
		}
		return { choice, label: labels[choice], faint, anyFaint, knockout, unexplored, complete, executions };
	});
	return { aiSamples: p2Pending ? aiSamples : 0, aiDistribution, options: perOption };
}

/** The search result as a timeline entry keeps it (traces only). */
function searchSummary(result, exactRisk) {
	const summary = {
		plan: result.options.find(option => option.plan)?.label || null,
		chosen: result.options.find(option => option.choice === result.choice)?.label || null,
		deviated: result.deviated,
		rollouts: result.rollouts,
		candidate: result.candidate && { label: result.candidate.label, gain: result.candidate.gain, se: result.candidate.se },
		confirm: result.confirm,
		options: result.options.map(option => {
			const { choice, ...rest } = option;
			return rest;
		}),
	};
	if (exactRisk) summary.exactRisk = exactRisk;
	return summary;
}

/**
 * The online turn engine as a battle policy: the plan's choice at every
 * decision, unless `searchDecision` confirms a better option. Rollouts use the
 * plain plan, never the engine itself.
 */
function onlinePolicy(plan, options = {}) {
	const base = planPolicy(plan);
	const config = onlineConfig(options);
	return {
		lead: base.lead,
		choose(ctx) {
			const planChoice = base.choose(ctx);
			// The plan rule that made the plan's choice (e.g. "ko-first"), before an override
			// replaces it: overrides of sure KOs point at calc blind spots.
			const planRule = ctx.memory.lastRule || null;
			if (ctx.choices.length < 2) return planChoice;
			if (ctx.side.activeRequest.forceSwitch && !config.replacements) return planChoice;
			const labels = Object.fromEntries(ctx.choices.map(choice => [choice, choiceLabel(ctx.side, choice)]));
			const stateString = JSON.stringify(ctx.state());
			const result = searchDecision({
				setup: ctx.setup, plan, stateString, memory: ctx.memory, choices: ctx.choices, planChoice, config,
				nextSeed: () => Math.floor(ctx.replanRand() * 0x7fffffff), labels, turn: ctx.battle.turn,
			});
			const online = ctx.counters.online || (ctx.counters.online = {
				searched: 0, deviations: 0, candidates: 0, rollouts: 0,
			});
			online.searched++;
			online.rollouts += result.rollouts;
			if (result.candidate) online.candidates++;
			if (result.deviated) {
				online.deviations++;
				ctx.memory.lastRule = 'online';
				ctx.counters.rules.online = (ctx.counters.rules.online || 0) + 1;
				(ctx.counters.deviations || (ctx.counters.deviations = [])).push({
					turn: ctx.battle.turn,
					pair: `${speciesID(ctx.side.active[0])}|${speciesID(ctx.battle.sides[1].active[0])}`,
					replacement: !!ctx.side.activeRequest.forceSwitch,
					plan: labels[planChoice],
					planRule,
					chosen: labels[result.choice],
					gain: result.candidate.gain,
					se: result.candidate.se,
					confirmGain: result.confirm ? result.confirm.gain : null,
					confirmSe: result.confirm ? result.confirm.se : null,
				});
			}
			const exactRisk = config.exactRisk ?
				exactTurnRisk(stateString, ctx.choices, labels, { seed: ctx.battle.turn, ...config.exactRisk }) : null;
			ctx.counters.lastSearch = searchSummary(result, exactRisk);
			return result.choice;
		},
	};
}

/**
 * The online engine's recommendation for one decision state (`advise`): the
 * plan's choice and rule, the search result, and optionally the exact
 * one-turn risk. `request.memory` is the plan's memory before this decision
 * (what the plan has seen of the current matchup); without it the plan treats
 * the matchup as new.
 */
function advise(setup, request) {
	const stateString = typeof request.state === 'string' ? request.state : JSON.stringify(request.state);
	const battle = Battle.fromJSON(stateString);
	battle.restart(() => {});
	let tacticsCache = null;
	try {
		const [p1, p2] = battle.sides;
		const choices = p1.isChoiceDone() ? [] : legalChoices(p1);
		if (!choices.length) throw new Error('advise: the player has no pending choice in this state');
		const plan = request.plan || {};
		const config = onlineConfig(request.online);
		const streams = streamsFor(request.seed || 1);
		const counters = { aiExecutions: 0, decisions: 0, switches: 0, rules: {} };
		const memory = request.memory ? JSON.parse(JSON.stringify(request.memory)) : {};
		let stateCache = null;
		const state = () => stateCache || (stateCache = compactState(battle));
		const tactics = () => tacticsCache || (tacticsCache = lazyTactics(JSON.stringify(state())));
		const planChoice = planPolicy(plan).choose({
			battle, side: p1, choices, state, tactics, rand: streams.policyRand, predictRand: streams.predictRand,
			replanRand: streams.replanRand, counters, memory, setup,
		});
		const planRule = memory.lastRule || null;
		const labels = Object.fromEntries(choices.map(choice => [choice, choiceLabel(p1, choice)]));
		const compact = JSON.stringify(state());
		const result = choices.length < 2 ?
			{ choice: planChoice, planChoice, deviated: false, rollouts: 0, rounds: 0, options: [], candidate: null, confirm: null } :
			searchDecision({
				setup, plan, stateString: compact, memory, choices, planChoice, config,
				nextSeed: () => Math.floor(streams.replanRand() * 0x7fffffff), labels, turn: battle.turn,
			});
		const describe = pokemon => pokemon && {
			species: pokemon.species.name, hp: pokemon.hp, maxhp: pokemon.maxhp, status: pokemon.status || null,
		};
		const response = {
			turn: battle.turn,
			active: describe(p1.active[0]),
			opponent: describe(p2.active[0]),
			planChoice,
			planLabel: labels[planChoice],
			planRule,
			choice: result.choice,
			label: labels[result.choice],
			deviated: result.deviated,
			rollouts: result.rollouts,
			rounds: result.rounds,
			candidate: result.candidate,
			confirm: result.confirm,
			options: result.options,
			memory,
		};
		if (request.exactRisk) {
			response.exactRisk = exactTurnRisk(
				compact, choices, labels, request.exactRisk === true ? {} : request.exactRisk
			);
		}
		return response;
	} finally {
		if (tacticsCache) tacticsCache.destroy();
		battle.destroy();
	}
}

/**
 * Our first decision on or after `turn` of the battle `policySpec` plays on
 * `seed`: the state there and the policy's memory before it decides, i.e.
 * what `advise` needs (a replacement only if `forced`). The state is null if
 * the battle ends first.
 */
function stateAt(setup, policySpec, seed, turn, forced = false) {
	const policy = makePolicy(policySpec);
	const battle = new Battle({ formatid: setup.formatId, seed: showdownSeed(seed) });
	recordHiddenStarts(battle.dex);
	battle.setPlayer('p1', { name: 'Player', team: orderedTeam(setup.playerTeam, policy.lead) });
	battle.setPlayer('p2', { name: setup.trainer, team: setup.opponentTeam });
	const { stopped, error } = runLoop(battle, setup, policy, streamsFor(seed), { stopAt: { turn, forced } });
	battle.destroy();
	if (error) throw new Error(error);
	return stopped || { state: null, memory: null, turn: null };
}

/**
 * Open decisions of one battle under a plan: each decision the plan
 * leaves to its default (`GAP_RULES`) is kept with probability `sample`
 * (its own stream from the seed, so the same seeds give the same situations),
 * with the state before the choice, the plan memory after it (what a
 * rollout's continuation needs, as in the online engine), every legal option
 * and its features, and the default's own choice.
 */
function collectGaps(setup, policySpec, seed, sample) {
	const rand = mulberry32(seed ^ 0x3c6ef372);
	const situations = [];
	const hook = (info, ctx) => {
		if (rand() >= sample) return;
		const features = info.features();
		situations.push({
			seed,
			turn: ctx.battle.turn,
			rule: info.rule,
			choice: info.choice,
			choices: ctx.choices.slice(),
			labels: ctx.choices.map(choice => choiceLabel(ctx.side, choice)),
			pair: `${speciesID(ctx.side.active[0])}|${speciesID(ctx.battle.sides[1].active[0])}`,
			features: ctx.choices.map(choice => features.state.concat(features.actions[choice])),
			state: JSON.stringify(ctx.state()),
			memory: JSON.parse(JSON.stringify(ctx.memory)),
		});
	};
	const record = playBattle(setup, policySpec, seed, false, { gapHook: hook });
	return { record, situations };
}

/**
 * Rollout labels for one open decision: every option played now, then the
 * plan (with its own default) to the end of the fight, on `rollouts` seeds
 * shared by all options. Returns per option the battle values (`objective`,
 * as in `battleValue`), wins and deaths.
 */
function labelSituation(setup, plan, situation, options = {}) {
	const objective = {
		kind: 'nuzlocke', base: 2, deathFactor: 0.75, ...(options.objective || {}), maxTurns: setup.maxTurns,
	};
	const rand = mulberry32((options.seed || 1) >>> 0);
	const seeds = [];
	for (let k = 0; k < (options.rollouts || 32); k++) seeds.push(Math.floor(rand() * 0x7fffffff));
	return situation.choices.map(choice => {
		const values = [];
		let wins = 0;
		let deaths = 0;
		for (const seed of seeds) {
			const record = rolloutRecord(setup, plan, situation.state, choice, situation.memory, seed, objective.maxTurns);
			values.push(battleValue(record, objective));
			if (record.won) wins++;
			deaths += record.deaths;
		}
		return { choice, values, wins: wins / seeds.length, deaths: deaths / seeds.length };
	});
}

// ---------------------------------------------------------------------------
// The plan as a teacher for another learner (the value estimator's RL
// loop learns from it). Three read-only queries: the plan's choice in a given
// state, decision states from battles where the plan is randomly perturbed,
// and the plan's value from a state.

/**
 * The plan's choice in one decision state (any battle state with a pending
 * player choice, e.g. `battle.toJSON()` from another process). `memory` is the
 * plan's memory from its earlier decisions in the same battle (empty for a
 * state it never played); the response carries the memory after the choice,
 * which the caller passes back with the next state of that battle.
 */
function planChoice(setup, request) {
	const stateString = typeof request.state === 'string' ? request.state : JSON.stringify(request.state);
	const battle = Battle.fromJSON(stateString);
	battle.restart(() => {});
	let tacticsCache = null;
	try {
		const p1 = battle.sides[0];
		const choices = p1.isChoiceDone() ? [] : legalChoices(p1);
		if (!choices.length) throw new Error('planChoice: the player has no pending choice in this state');
		const memory = request.memory ? JSON.parse(JSON.stringify(request.memory)) : {};
		memory.lastRule = null;
		const streams = streamsFor(request.seed || 1);
		const counters = { aiExecutions: 0, decisions: 0, switches: 0, rules: {} };
		let stateCache = null;
		const state = () => stateCache || (stateCache = compactState(battle));
		const tactics = () => tacticsCache || (tacticsCache = lazyTactics(JSON.stringify(state())));
		const choice = planPolicy(request.plan || {}).choose({
			battle, side: p1, choices, state, tactics, rand: streams.policyRand, predictRand: streams.predictRand,
			replanRand: streams.replanRand, counters, memory, setup,
		});
		return { choice, label: choiceLabel(p1, choice), rule: memory.lastRule || null, choices, memory };
	} finally {
		if (tacticsCache) tacticsCache.destroy();
		battle.destroy();
	}
}

/**
 * Decision states from battles played by the plan with each open decision
 * replaced by a uniformly random legal option with probability `epsilon`, so
 * the states also cover positions the plan itself never reaches. Each open
 * decision is kept with probability `sample`, with the state before the choice
 * and the plan's memory before it (what `planValues` needs). Perturbation and
 * sampling draw from their own stream of the battle seed, so the same seeds
 * give the same states.
 */
function planStates(setup, plan, seeds, epsilon, sample) {
	const records = [];
	const states = [];
	for (const seed of seeds) {
		const base = planPolicy(plan);
		const rand = mulberry32((seed ^ 0x7f4a7c15) >>> 0);
		const policy = {
			lead: base.lead,
			choose(ctx) {
				const before = JSON.parse(JSON.stringify(ctx.memory));
				const planned = base.choose(ctx);
				if (ctx.choices.length < 2) return planned;
				if (rand() < sample) {
					states.push({
						seed, turn: ctx.battle.turn, forced: !!ctx.side.activeRequest.forceSwitch, epsilon,
						planChoice: planned, state: JSON.stringify(ctx.state()), memory: before,
					});
				}
				return rand() < epsilon ? ctx.choices[Math.floor(rand() * ctx.choices.length)] : planned;
			},
		};
		records.push(playBattle(setup, null, seed, false, { policy }));
	}
	return { records, states };
}

/**
 * The plan's value from each given state: `rollouts` battles from the state,
 * the plan deciding from there on (from `memory`) and the trainer AI
 * throughout, each with its own battle PRNG and AI stream. Returns per state
 * the battle values (`objective`, as in `battleValue`; default nuzlocke),
 * their mean, and the mean wins, deaths and opponents removed.
 */
function planValues(setup, plan, items, options = {}) {
	const objective = {
		kind: 'nuzlocke', base: 2, deathFactor: 0.75, ...(options.objective || {}), maxTurns: setup.maxTurns,
	};
	const rollouts = options.rollouts || 16;
	return items.map((item, index) => {
		const rand = mulberry32(((options.seed || 1) + Math.imul(index + 1, 0x9e3779b1)) >>> 0);
		const stateString = typeof item.state === 'string' ? item.state : JSON.stringify(item.state);
		const values = [];
		let wins = 0;
		let deaths = 0;
		let removed = 0;
		for (let k = 0; k < rollouts; k++) {
			const record = rolloutRecord(
				setup, plan, stateString, null, item.memory || {}, Math.floor(rand() * 0x7fffffff), objective.maxTurns
			);
			values.push(battleValue(record, objective));
			if (record.won) wins++;
			deaths += record.deaths;
			removed += record.removed;
		}
		return {
			values, mean: values.reduce((sum, value) => sum + value, 0) / rollouts,
			wins: wins / rollouts, deaths: deaths / rollouts, removed: removed / rollouts,
		};
	});
}

function makePolicy(spec) {
	if (!spec || spec.kind === 'plan') return planPolicy((spec && spec.plan) || {});
	if (spec.kind === 'replan') return replanPolicy((spec && spec.plan) || {}, spec.replan || {});
	if (spec.kind === 'online') return onlinePolicy((spec && spec.plan) || {}, spec.online || {});
	if (spec.kind === 'ai') return aiPolicy();
	if (spec.kind === 'random') return randomPolicy();
	throw new Error(`Unknown policy kind ${spec.kind}`);
}

// ---------------------------------------------------------------------------
// Server

let currentSetup = null;

function normalizeSetup(setup) {
	return {
		formatId: setup.format_id || 'gen8runbun',
		trainer: setup.trainer || 'Trainer',
		playerTeam: setup.player_team,
		opponentTeam: setup.opponent_team,
		maxTurns: setup.max_turns || 100,
		nextBattles: (setup.next_battles || []).map(entry => ({
			trainer: entry.trainer || 'Trainer', opponentTeam: entry.opponent_team,
		})),
	};
}

function handle(request) {
	switch (request.cmd) {
	case 'ping':
		return { pong: true };
	case 'setup': {
		currentSetup = normalizeSetup(request.setup);
		return {};
	}
	case 'evaluate': {
		// A request may carry its own setup (e.g. a candidate moveset) without
		// replacing the stored one.
		const setup = request.setup ? normalizeSetup(request.setup) : currentSetup;
		if (!setup) throw new Error('evaluate before setup');
		const started = Date.now();
		const results = request.seeds.map(seed => playBattle(setup, request.policy, seed));
		return { results, elapsedMs: Date.now() - started };
	}
	case 'moveScores':
		return moveScores(request);
	case 'genders':
		return { genders: genders(request) };
	case 'trace': {
		const setup = request.setup ? normalizeSetup(request.setup) : currentSetup;
		if (!setup) throw new Error('trace before setup');
		return { result: playBattle(setup, request.policy, request.seed, true) };
	}
	case 'advise': {
		const setup = request.setup ? normalizeSetup(request.setup) : currentSetup;
		if (!setup) throw new Error('advise before setup');
		const started = Date.now();
		return { advice: advise(setup, request), elapsedMs: Date.now() - started };
	}
	case 'model':
		registerGapModel(request.model);
		return { features: GAP_FEATURE_NAMES };
	case 'gapFeatureNames':
		return { features: GAP_FEATURE_NAMES };
	case 'gaps': {
		const setup = request.setup ? normalizeSetup(request.setup) : currentSetup;
		if (!setup) throw new Error('gaps before setup');
		const records = [];
		const situations = [];
		for (const seed of request.seeds) {
			const result = collectGaps(setup, request.policy, seed, request.sample === undefined ? 1 : request.sample);
			records.push(result.record);
			situations.push(...result.situations);
		}
		return { results: records, situations };
	}
	case 'label': {
		const setup = request.setup ? normalizeSetup(request.setup) : currentSetup;
		if (!setup) throw new Error('label before setup');
		const started = Date.now();
		const options = labelSituation(setup, request.plan, request.situation, request);
		return { options, elapsedMs: Date.now() - started };
	}
	case 'stateAt': {
		const setup = request.setup ? normalizeSetup(request.setup) : currentSetup;
		if (!setup) throw new Error('stateAt before setup');
		return stateAt(setup, request.policy, request.seed, request.turn || 1, !!request.forced);
	}
	case 'planChoice': {
		const setup = request.setup ? normalizeSetup(request.setup) : currentSetup;
		if (!setup) throw new Error('planChoice before setup');
		return planChoice(setup, request);
	}
	case 'planStates': {
		const setup = request.setup ? normalizeSetup(request.setup) : currentSetup;
		if (!setup) throw new Error('planStates before setup');
		return planStates(
			setup, request.plan || {}, request.seeds, request.epsilon || 0,
			request.sample === undefined ? 1 : request.sample
		);
	}
	case 'planValues': {
		const setup = request.setup ? normalizeSetup(request.setup) : currentSetup;
		if (!setup) throw new Error('planValues before setup');
		const started = Date.now();
		return { values: planValues(setup, request.plan || {}, request.items, request), elapsedMs: Date.now() - started };
	}
	default:
		throw new Error(`Unknown command ${request.cmd}`);
	}
}

function serve() {
	const input = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
	input.on('line', line => {
		if (!line.trim()) return;
		let request = null;
		let response;
		try {
			request = JSON.parse(line);
			response = { id: request.id, ok: true, ...handle(request) };
		} catch (caught) {
			response = { id: request && request.id, ok: false, error: String(caught && caught.stack || caught) };
		}
		process.stdout.write(JSON.stringify(response) + '\n');
	});
}

if (require.main === module) serve();

module.exports = {
	playBattle, planPolicy, replanPolicy, onlinePolicy, rolloutValue, rolloutRecord, battleValue, searchDecision,
	exactTurnRisk, advise, stateAt, moveFailsNow, enduresHit, carryoverOf, stagesOf, stageSeed, legalChoices, showdownSeed, toID, compactState, sampleAIChoice, sampleAIChoiceByBranches,
	mulberry32, lazyTactics, getEstimatorTactics, ONLINE_DEFAULTS,
	collectGaps, labelSituation, registerGapModel, gapModelScore, GAP_FEATURE_NAMES, GAP_RULES,
	planChoice, planStates, planValues,
	// Hidden lengths.
	recordHiddenStarts, redrawHiddenLengths,
	// For battle_mirror.js.
	startBattle, orderedTeam, choiceLabel, normalizeSetup,
};
