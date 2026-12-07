'use strict';

const assert = require('./../../assert');
const common = require('./../../common');
const { getEstimatorTactics, runRunBunSinglesAI } = require('../../../dist/sim/runbun-ai');

const SEED = 'gen5,99176924e1c86af0';

function snapshot(teams) {
	const battle = common.createBattle({ formatid: 'gen8runbun', seed: SEED }, teams);
	const state = battle.toJSON();
	battle.destroy();
	return state;
}

describe('Run & Bun singles AI', () => {
	it('should expose deterministic estimator damage and switch-risk facts', () => {
		const state = snapshot([[
			{ species: 'Squirtle', level: 20, ability: 'torrent', moves: ['watergun', 'tailwhip'] },
			{ species: 'Bulbasaur', level: 20, ability: 'overgrow', moves: ['vinewhip'] },
		], [
			{ species: 'Charmander', level: 20, ability: 'blaze', moves: ['ember'] },
		]]);
		const first = getEstimatorTactics({ state });
		const second = getEstimatorTactics({ state });

		assert.deepEqual(first, second);
		assert.equal(first.p1.moves[0].choice, 'move 1');
		assert(first.p1.moves[0].damage > 0);
		assert.equal(first.p1.moves[0].typeMultiplier, 2);
		assert.equal(first.p1.moves[1].damage, 0);
		assert(first.p1.switches[0].takenPercent > 0);
	});

	it('should expose internal damage and score rolls before choosing the best move', () => {
		const state = snapshot([[
			{ species: 'Chansey', ability: 'naturalcure', moves: ['splash'] },
		], [
			{ species: 'Mew', ability: 'synchronize', moves: ['swift', 'splash'] },
		]]);

		const damageRoll = runRunBunSinglesAI({ state });
		assert.equal(damageRoll.status, 'branch');
		assert.equal(damageRoll.point.context.kind, 'ai-damage-roll');
		assert.deepEqual(damageRoll.point.options, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]);

		const scoreRoll = runRunBunSinglesAI({ state, decisions: [0] });
		assert.equal(scoreRoll.status, 'branch');
		assert.equal(scoreRoll.point.context.kind, 'ai-score-check');
		assert.equal(scoreRoll.point.context.effect, 'highest-damaging-move');
		assert.deepEqual(scoreRoll.point.distribution.outcomes.map(outcome => outcome.weight), [4, 1]);

		const selected = runRunBunSinglesAI({ state, decisions: [0, true] });
		assert.equal(selected.status, 'complete');
		assert.equal(selected.choice, 'move 1');
		assert.equal(selected.moveScores.find(score => score.move === 'swift').score, 8);
		assert.equal(selected.events[0].context.kind, 'ai-damage-roll');
	});

	it('should treat a speed tie as fast for documented kill scoring', () => {
		const state = snapshot([[
			{ species: 'Mew', level: 5, ability: 'synchronize', moves: ['splash'] },
		], [
			{ species: 'Mew', level: 5, ability: 'synchronize', moves: ['dragonrage'] },
		]]);
		const result = runRunBunSinglesAI({ state, decisions: [false] });

		assert.equal(result.status, 'complete');
		assert.equal(result.choice, 'move 1');
		assert.equal(result.moveScores[0].kills, true);
		assert.equal(result.moveScores[0].score, 12);
		assert(result.moveScores[0].components.some(component => component.rule === 'fast-kill'));
	});

	it('should score early-game paralysis logic and retain an explanation', () => {
		const state = snapshot([[
			{ species: 'Mew', level: 50, ability: 'synchronize', moves: ['splash'] },
		], [
			{ species: 'Bulbasaur', level: 50, ability: 'overgrow', moves: ['thunderwave'] },
		]]);
		const result = runRunBunSinglesAI({ state, decisions: [false] });

		assert.equal(result.status, 'complete');
		assert.equal(result.moveScores[0].score, 8);
		assert(result.moveScores[0].components.some(component => component.rule === 'paralysis-move'));
	});

	it('should use deterministic party-order tie breaking after a KO', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun', seed: SEED }, [[
			{ species: 'Mew', level: 100, ability: 'synchronize', moves: ['seismictoss'] },
		], [
			{ species: 'Caterpie', level: 1, ability: 'shielddust', moves: ['splash'] },
			{ species: 'Ditto', ability: 'limber', moves: ['transform'] },
			{ species: 'Ditto', ability: 'limber', moves: ['transform'] },
		]]);
		battle.makeChoices('move seismictoss', 'move splash');
		assert.equal(battle.p2.requestState, 'switch');
		const state = battle.toJSON();
		battle.destroy();

		const result = runRunBunSinglesAI({ state });
		assert.equal(result.status, 'complete');
		assert.equal(result.choice, 'switch 2');
		assert.deepEqual(result.switchScores.map(score => score.score), [2, 2]);
	});

	it('should branch the rare singles hard switch without consuming battle RNG', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun', seed: SEED }, [[
			{ species: 'Mew', ability: 'synchronize', moves: ['splash'] },
		], [
			{ species: 'Bulbasaur', ability: 'overgrow', moves: ['thunderwave'] },
			{ species: 'Deoxys-Speed', ability: 'pressure', moves: ['psychic'] },
		]]);
		battle.makeChoices('move splash', 'move thunderwave');
		const state = battle.toJSON();
		battle.destroy();

		const branch = runRunBunSinglesAI({ state });
		assert.equal(branch.status, 'branch');
		assert.equal(branch.point.context.effect, 'hard-switch');
		assert.deepEqual(branch.point.distribution.outcomes.map(outcome => outcome.weight), [1, 1]);

		const stay = runRunBunSinglesAI({ state, decisions: [false] });
		assert.equal(stay.status, 'complete');
		assert.equal(stay.choice, 'move 1');
		assert.equal(stay.moveScores[0].score, -20);

		const switchOut = runRunBunSinglesAI({ state, decisions: [true] });
		assert.equal(switchOut.status, 'complete');
		assert.equal(switchOut.choice, 'switch 2');
	});

	it('should not treat a Sturdy switch-in candidate as OHKO-able', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun', seed: SEED }, [[
			{ species: 'Mew', level: 100, ability: 'synchronize', moves: ['seismictoss'] },
		], [
			{ species: 'Caterpie', level: 1, ability: 'shielddust', moves: ['splash'] },
			{ species: 'Aron', level: 1, ability: 'sturdy', moves: ['splash'] },
			{ species: 'Weedle', level: 1, ability: 'shielddust', moves: ['splash'] },
		]]);
		battle.makeChoices('move seismictoss', 'move splash');
		assert.equal(battle.p2.requestState, 'switch');
		const state = battle.toJSON();
		battle.destroy();

		const result = runRunBunSinglesAI({ state });
		assert.equal(result.status, 'complete');
		const aron = result.switchScores.find(score => score.pokemon === 'Aron');
		const weedle = result.switchScores.find(score => score.pokemon === 'Weedle');
		// Seismic Toss's fixed 100 damage would exceed both Pokemon's max HP,
		// but Aron's Sturdy should keep it from ever counting as OHKO-able.
		assert.equal(weedle.isOhkoed, true);
		assert.equal(weedle.score, -1);
		assert.equal(aron.isOhkoed, false);
		assert.equal(aron.score, 0);
		assert.equal(result.choice, 'switch 2');
	});

	it('should score Rollout at a flat 480 base power for switch-in candidates', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun', seed: SEED }, [[
			{ species: 'Mew', level: 100, ability: 'synchronize', moves: ['seismictoss'] },
		], [
			{ species: 'Caterpie', level: 1, ability: 'shielddust', moves: ['splash'] },
			{ species: 'Aggron', level: 100, ability: 'sturdy', moves: ['rollout'] },
		]]);
		battle.makeChoices('move seismictoss', 'move splash');
		assert.equal(battle.p2.requestState, 'switch');
		const state = battle.toJSON();
		battle.destroy();

		const result = runRunBunSinglesAI({ state });
		assert.equal(result.status, 'complete');
		const aggron = result.switchScores.find(score => score.pokemon === 'Aggron');
		// A single real Rollout use (30 base power) could not plausibly OHKO
		// a full-HP level 100 Mew; only the documented flat-480-power
		// switch-in assumption can.
		assert.equal(aggron.ohkos, true);
	});

	it("should ignore a switch-in candidate's own Skill Link for its multi-hit damage estimate", () => {
		const battle = common.createBattle({ formatid: 'gen8runbun', seed: SEED }, [[
			{ species: 'Mew', level: 100, ability: 'synchronize', moves: ['seismictoss'] },
		], [
			{ species: 'Caterpie', level: 1, ability: 'shielddust', moves: ['splash'] },
			{ species: 'Cloyster', level: 100, ability: 'skilllink', moves: ['iciclespear'] },
			{ species: 'Cloyster', level: 100, ability: 'shellarmor', moves: ['iciclespear'] },
		]]);
		battle.makeChoices('move seismictoss', 'move splash');
		assert.equal(battle.p2.requestState, 'switch');
		const state = battle.toJSON();
		battle.destroy();

		const result = runRunBunSinglesAI({ state });
		assert.equal(result.status, 'complete');
		const skillLinkCloyster = result.switchScores[0];
		const plainCloyster = result.switchScores[1];
		// Post-KO switch-in scoring always assumes 3 hits for its own
		// candidate's multi-hit move, even with Skill Link -- these two
		// Cloyster differ only in ability, so their dealt-damage-derived
		// fields must match.
		assert.equal(skillLinkCloyster.dealtPercent, plainCloyster.dealtPercent);
		assert.equal(skillLinkCloyster.ohkos, plainCloyster.ohkos);
	});
});
