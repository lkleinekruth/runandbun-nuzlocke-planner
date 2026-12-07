'use strict';
/**
 * Battle mirror for a real playthrough: keeps one simulated battle in
 * step with a fight played in the ROM, so the plan and the online engine can
 * advise from the actual state.
 *
 * The simulator never rolls its own dice here. A turn is replayed with the two
 * actions that were played, and every random check it meets (accuracy,
 * critical hit, damage roll, secondary effect, speed tie, ...) is answered
 * from what happened in the game (`sim/rng-branches.ts`: `ScriptedRNG`).
 * `battle_solver/run_battle_mirror.py` asks the player and drives this
 * process; nothing here reads the keyboard.
 *
 * Protocol: one JSON request per stdin line, one JSON response per stdout
 * line, as in plan_executor.js.
 *   start    {setup, lead, stage?, carryover?}       -> {state, view}
 *   view     {state}                                 -> {view}
 *   step     {state, choices: {p1?, p2?}, decisions} -> {status: "branch", point, log}
 *                                                     | {status: "complete", state, view, log, events}
 *   probe    {state, choices, decisions, options}    -> {probes: [{decision, log, decisions}]}
 *            (each option played to the end of the turn, later checks taking their likeliest outcome)
 *   ai       {state, samples, seed}                  -> {distribution: [{choice, label, share}]}
 *   plan     {setup, state, plan, memory}            -> plan_executor's planChoice
 *   advise   {setup, state, plan, memory, online, exactRisk?} -> {advice}
 *   patch    {state, edits: [{side, hp?, status?, sleepTurns?, boosts?}]} -> {state, view}
 *   carryover {state}                                -> {carryover}
 */

const path = require('path');
const readline = require('readline');

const executor = require('./plan_executor');

const SIM = path.resolve(__dirname, '..', 'pokemon-showdown-runandbun', 'dist', 'sim');
const { Battle } = require(path.join(SIM, 'battle'));
const { ScriptedRNG, RNGBranchError } = require(path.join(SIM, 'rng-branches'));

const { legalChoices, compactState, choiceLabel, toID } = executor;

function restore(state) {
	const battle = Battle.fromJSON(typeof state === 'string' ? state : JSON.stringify(state));
	battle.restart(() => {});
	// Confusion, trapping and locks that start from here on record their start, so the
	// engine's rollouts can redraw their hidden lengths.
	executor.recordHiddenStarts(battle.dex);
	return battle;
}

/** A side's pending choices as the player reads them: the choice string and its label. */
function choicesOf(side) {
	if (side.isChoiceDone()) return [];
	return legalChoices(side).map(choice => ({ choice, label: choiceLabel(side, choice) }));
}

// The effects the game announces on a Pokemon that last beyond the turn, in words for the board.
const VISIBLE_VOLATILES = {
	confusion: 'confused', leechseed: 'seeded', substitute: 'substitute', attract: 'in love', taunt: 'taunted',
	encore: 'encore', curse: 'cursed', yawn: 'drowsy', partiallytrapped: 'trapped', focusenergy: 'pumped',
	disable: 'disabled', torment: 'tormented', nightmare: 'nightmare', perishsong: 'perish count', ingrain: 'rooted',
	aquaring: 'Aqua Ring', bide: 'Bide',
};

function describePokemon(pokemon) {
	return {
		species: pokemon.species.name,
		// The name the protocol log uses (the set's name, cut to 20 characters).
		name: pokemon.name,
		hp: pokemon.hp,
		maxhp: pokemon.maxhp,
		status: pokemon.status || null,
		fainted: !!pokemon.fainted || pokemon.hp <= 0,
		active: !!pokemon.isActive,
		item: pokemon.item || null,
		boosts: Object.fromEntries(Object.entries(pokemon.boosts).filter(([, stage]) => stage)),
		volatiles: Object.keys(pokemon.volatiles || {}).filter(id => id in VISIBLE_VOLATILES).map(id => VISIBLE_VOLATILES[id]),
		// Its place in the team as the battle started, which a switch does not change (Showdown keeps the
		// sets in that order): the game's party slot, also when two members share a species.
		slot: pokemon.side.team.indexOf(pokemon.set),
		moves: pokemon.moveSlots.map(slot => ({ id: slot.id, name: slot.move, pp: slot.pp, maxpp: slot.maxpp })),
	};
}

function viewOf(battle) {
	return {
		turn: battle.turn,
		ended: battle.ended,
		winner: battle.winner || null,
		weather: battle.field.weather || null,
		terrain: battle.field.terrain || null,
		sides: battle.sides.map(side => {
			const request = side.activeRequest;
			return {
				name: side.name,
				active: side.active[0] ? describePokemon(side.active[0]) : null,
				party: side.pokemon.map(describePokemon),
				request: !request || request.wait || side.isChoiceDone() ? null : (request.forceSwitch ? 'switch' : 'move'),
				choices: choicesOf(side),
			};
		}),
	};
}

/** Past the team preview, if the format has one: both sides keep their order. */
function skipPreview(battle) {
	for (let guard = 0; guard < 4; guard++) {
		const preview = battle.sides.filter(side => side.activeRequest && side.activeRequest.teamPreview && !side.isChoiceDone());
		if (!preview.length) return;
		for (const side of preview) battle.choose(side.id, 'default');
	}
}

function start(request) {
	const setup = executor.normalizeSetup(request.setup);
	const stages = executor.stagesOf(setup);
	const stage = request.stage || 0;
	// The seed only fills the battle's PRNG, which the mirror replaces on every step.
	const battle = executor.startBattle(
		setup, executor.orderedTeam(setup.playerTeam, request.lead), stages[stage], 1, request.carryover || null
	);
	try {
		skipPreview(battle);
		return { state: compactState(battle), view: viewOf(battle) };
	} finally {
		battle.destroy();
	}
}

/**
 * A ScriptedRNG that takes the likeliest outcome (the first of equally likely
 * ones) once its script runs out, instead of stopping at the branch point.
 */
class DefaultingRNG extends ScriptedRNG {
	choose(point) {
		if (this.remainingDecisions > 0) return super.choose(point);
		let best = point.distribution.outcomes[0];
		for (const outcome of point.distribution.outcomes) {
			if (outcome.weight > best.weight) best = outcome;
		}
		this.decisionTrace.push(best.decision);
		return best.decision;
	}
}

function submit(battle, choices) {
	for (const side of battle.sides) {
		const choice = choices[side.id];
		const pending = !side.isChoiceDone() && legalChoices(side).length > 0;
		if (!pending && choice) throw new Error(`${side.id} has no pending choice, but ${choice} was given`);
		if (pending && !choice) throw new Error(`Missing choice for ${side.id}`);
	}
	for (const side of battle.sides) {
		const choice = choices[side.id];
		if (choice && !battle.choose(side.id, choice)) throw new Error(`Invalid choice for ${side.id}: ${choice}`);
	}
}

/**
 * Replay one decision with `choices` and the scripted `decisions`. Stops at
 * the first random check the script does not answer and reports it, with the
 * protocol lines the turn has produced so far; a complete turn returns the new
 * state, every check with the outcome it took, and the turn's lines.
 */
function step(request) {
	const battle = restore(request.state);
	const rng = new ScriptedRNG(battle.prng.getSeed(), request.decisions || [], battle.prng.startingSeed);
	battle.prng = rng;
	try {
		submit(battle, request.choices || {});
		if (rng.remainingDecisions) throw new Error(`${rng.remainingDecisions} decision(s) were not consumed`);
		const log = battle.log.slice();
		return {
			status: 'complete', log, view: viewOf(battle), state: compactState(battle),
			events: rng.events.map(event => ({
				kind: event.context.kind, context: event.context, decision: event.decision, outcome: event.outcome,
				probability: event.probability, options: event.distribution.outcomes.length,
			})),
		};
	} catch (error) {
		if (!(error instanceof RNGBranchError)) throw error;
		return {
			status: 'branch',
			point: {
				kind: error.point.context.kind, context: error.point.context, type: error.point.distribution.type,
				outcomes: error.point.distribution.outcomes, totalWeight: error.point.distribution.totalWeight,
			},
			log: battle.log.slice(),
		};
	} finally {
		battle.destroy();
	}
}

/** Each option of the open check played to the end of the turn (later checks: their likeliest outcome). */
function probe(request) {
	return {
		probes: request.options.map(option => {
			const battle = restore(request.state);
			const rng = new DefaultingRNG(
				battle.prng.getSeed(), [...(request.decisions || []), option], battle.prng.startingSeed
			);
			battle.prng = rng;
			try {
				submit(battle, request.choices || {});
				return { decision: option, log: battle.log.slice(), decisions: rng.decisionTrace.slice() };
			} finally {
				battle.destroy();
			}
		}),
	};
}

/** The trainer AI's choice in this state, drawn `samples` times. */
function aiDistribution(request) {
	const state = typeof request.state === 'string' ? JSON.parse(request.state) : request.state;
	const battle = restore(state);
	try {
		const p2 = battle.sides[1];
		if (p2.isChoiceDone() || !legalChoices(p2).length) return { distribution: [], samples: 0 };
		const ours = battle.sides[0].active[0];
		if (p2.activeRequest.forceSwitch && !(ours && !ours.fainted && ours.hp > 0)) {
			// After a double knockout the game sends the first Pokemon in party order (plan_executor's runLoop).
			const choices = legalChoices(p2);
			const choice = choices.find(option => option.startsWith('switch ')) || choices[0];
			return { distribution: [{ choice, label: choiceLabel(p2, choice), share: 1 }], samples: 0 };
		}
		const rand = executor.mulberry32((request.seed || 1) ^ 0x3c6ef372);
		const counters = { aiExecutions: 0 };
		const counts = new Map();
		const samples = request.samples || 200;
		for (let k = 0; k < samples; k++) {
			const choice = executor.sampleAIChoice(state, 'p2', rand, counters);
			counts.set(choice, (counts.get(choice) || 0) + 1);
		}
		const distribution = [...counts.entries()]
			.map(([choice, count]) => ({ choice, label: choiceLabel(p2, choice), share: count / samples }))
			.sort((a, b) => b.share - a.share);
		return { distribution, samples };
	} finally {
		battle.destroy();
	}
}

const STATUSES = new Set(['', 'slp', 'psn', 'tox', 'brn', 'par', 'frz']);

/**
 * Set what the game shows where the simulator differs: the active Pokemon's HP
 * (above zero: a knockout is a different turn, replay it), its status, the
 * turns a sleeper still sleeps, its stat stages.
 */
function patch(request) {
	const battle = restore(request.state);
	try {
		for (const edit of request.edits || []) {
			const side = battle.sides[edit.side === 'p2' ? 1 : 0];
			const pokemon = side.active[0];
			if (!pokemon) throw new Error(`${edit.side} has no active Pokemon`);
			if (edit.hp !== undefined) {
				const hp = Math.round(Number(edit.hp));
				if (!(hp >= 1 && hp <= pokemon.maxhp)) {
					throw new Error(`HP must be 1..${pokemon.maxhp} (a knockout is replayed, not patched)`);
				}
				pokemon.sethp(hp);
			}
			if (edit.status !== undefined) {
				const status = toID(edit.status) === 'none' ? '' : toID(edit.status);
				if (!STATUSES.has(status)) throw new Error(`Unknown status ${edit.status}`);
				if (status) {
					pokemon.setStatus(status, null, null, true);
				} else {
					pokemon.cureStatus(true);
				}
			}
			if (edit.sleepTurns !== undefined) {
				if (pokemon.status !== 'slp') throw new Error(`${pokemon.species.name} is not asleep`);
				// Keep the turns already slept: the total becomes slept + left, so the
				// engine's redraw (plan_executor.js) still knows how long it has slept.
				const sleep = pokemon.statusState;
				const slept = typeof sleep.startTime === 'number' ? Math.max(0, sleep.startTime - sleep.time) : 0;
				sleep.time = Math.max(1, Math.round(Number(edit.sleepTurns)));
				sleep.startTime = slept + sleep.time;
			}
			if (edit.boosts) {
				for (const [stat, stage] of Object.entries(edit.boosts)) {
					if (!(stat in pokemon.boosts)) throw new Error(`Unknown stat ${stat}`);
					pokemon.boosts[stat] = Math.max(-6, Math.min(6, Math.round(Number(stage))));
				}
			}
		}
		return { state: compactState(battle), view: viewOf(battle) };
	} finally {
		battle.destroy();
	}
}

function handle(request) {
	switch (request.cmd) {
	case 'ping':
		return { pong: true };
	case 'start':
		return start(request);
	case 'view': {
		const battle = restore(request.state);
		try {
			return { view: viewOf(battle) };
		} finally {
			battle.destroy();
		}
	}
	case 'step':
		return step(request);
	case 'probe':
		return probe(request);
	case 'ai':
		return aiDistribution(request);
	case 'plan':
		return executor.planChoice(executor.normalizeSetup(request.setup), request);
	case 'advise': {
		const started = Date.now();
		return { advice: executor.advise(executor.normalizeSetup(request.setup), request), elapsedMs: Date.now() - started };
	}
	case 'patch':
		return patch(request);
	case 'carryover': {
		const battle = restore(request.state);
		try {
			return { carryover: executor.carryoverOf(battle) };
		} finally {
			battle.destroy();
		}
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

module.exports = { start, step, probe, aiDistribution, patch, viewOf, handle };
