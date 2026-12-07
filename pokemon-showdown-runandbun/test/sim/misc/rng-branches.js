'use strict';

const assert = require('./../../assert');
const common = require('./../../common');
const {
	RNGBranchError, ScriptedRNG, runRNGBranch,
} = require('../../../dist/sim/rng-branches');

const SEED = 'gen5,99176924e1c86af0';

describe('RNG branches', () => {
	it('should expose unresolved integer and chance outcomes', () => {
		const integerRNG = new ScriptedRNG(SEED);
		let integerError;
		try {
			integerRNG.random(2, 5);
		} catch (error) {
			integerError = error;
		}
		assert(integerError instanceof RNGBranchError);
		assert.equal(integerError.point.context.kind, 'unclassified');
		assert.equal(integerError.point.distribution.type, 'uniform-integer');
		assert.deepEqual(integerError.point.options, [2, 3, 4]);
		assert.deepEqual(integerError.point.distribution.outcomes, [
			{ decision: 2, value: 2, weight: 1 },
			{ decision: 3, value: 3, weight: 1 },
			{ decision: 4, value: 4, weight: 1 },
		]);

		const chanceRNG = new ScriptedRNG(SEED);
		let chanceError;
		try {
			chanceRNG.randomChance(1, 16);
		} catch (error) {
			chanceError = error;
		}
		assert(chanceError instanceof RNGBranchError);
		assert.equal(chanceError.point.distribution.type, 'bernoulli');
		assert.deepEqual(chanceError.point.distribution.outcomes, [
			{ decision: false, value: false, weight: 15 },
			{ decision: true, value: true, weight: 1 },
		]);
	});

	it('should consume and validate scripted decisions', () => {
		const chanceRNG = new ScriptedRNG(SEED, [true]);
		assert.equal(chanceRNG.randomChance(1, 16, { kind: 'critical-hit' }), true);
		assert.deepEqual(chanceRNG.events[0].probability, { numerator: 1, denominator: 16 });
		assert.equal(chanceRNG.events[0].context.kind, 'critical-hit');
		assert.equal(new ScriptedRNG(SEED, [3]).random(2, 5), 3);
		assert.throws(() => new ScriptedRNG(SEED, [5]).random(2, 5), /Invalid scripted RNG decision/);
	});

	it('should collapse duplicate sampled values', () => {
		const rng = new ScriptedRNG(SEED);
		let error;
		try {
			rng.sample([2, 2, 3, 3, 3, 4]);
		} catch (caught) {
			error = caught;
		}
		assert(error instanceof RNGBranchError);
		assert.equal(error.point.distribution.type, 'weighted-sample');
		assert.deepEqual(error.point.distribution.outcomes, [
			{ decision: 0, value: 2, weight: 2 },
			{ decision: 2, value: 3, weight: 3 },
			{ decision: 5, value: 4, weight: 1 },
		]);
		const selectedRNG = new ScriptedRNG(SEED, [2]);
		assert.equal(selectedRNG.sample([2, 2, 3, 3, 3, 4]), 3);
		assert.deepEqual(selectedRNG.events[0].probability, { numerator: 3, denominator: 6 });
	});

	it('should replay a joint action from a snapshot until it reaches a successor', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun', seed: SEED }, [[
			{ species: 'Chansey', ability: 'naturalcure', gender: 'F', moves: ['splash'] },
		], [
			{ species: 'Mew', ability: 'synchronize', gender: 'N', moves: ['swift'] },
		]]);
		const state = battle.toJSON();
		battle.destroy();
		const request = {
			state,
			choices: { p1: 'move splash', p2: 'move swift' },
		};

		const critical = runRNGBranch(request);
		assert.equal(critical.status, 'branch');
		assert.equal(critical.point.context.kind, 'critical-hit');
		assert.equal(critical.point.context.source, 'p2: Mew');
		assert.equal(critical.point.context.target, 'p1: Chansey');
		assert.deepEqual(critical.point.distribution.outcomes.map(outcome => outcome.weight), [15, 1]);

		const damage = runRNGBranch({ ...request, decisions: [false] });
		assert.equal(damage.status, 'branch');
		assert.equal(damage.point.context.kind, 'damage-roll');
		assert.deepEqual(damage.point.options, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15]);

		const successor = runRNGBranch({ ...request, decisions: [false, 0] });
		assert.equal(successor.status, 'complete');
		assert.equal(successor.requestState, 'move');
		assert.deepEqual(successor.decisions, [false, 0]);
		assert.deepEqual(successor.events.map(event => event.context.kind), ['critical-hit', 'damage-roll']);
		assert.deepEqual(successor.events[1].interpretation, { damagePercentage: 100 });
		assert(successor.state.sides[0].pokemon[0].hp < successor.state.sides[0].pokemon[0].maxhp);
	});

	it('should branch move secondary effects as booleans rather than 100 raw rolls', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun', seed: SEED }, [[
			{ species: 'Chansey', ability: 'naturalcure', gender: 'F', moves: ['splash'] },
		], [
			{ species: 'Mew', ability: 'synchronize', gender: 'N', moves: ['thunderbolt'] },
		]]);
		const state = battle.toJSON();
		battle.destroy();
		const result = runRNGBranch({
			state,
			choices: { p1: 'move splash', p2: 'move thunderbolt' },
			decisions: [false, 0],
		});

		assert.equal(result.status, 'branch');
		assert.equal(result.point.context.kind, 'secondary-effect');
		assert.equal(result.point.context.move, 'thunderbolt');
		assert.deepEqual(result.point.distribution.outcomes, [
			{ decision: false, value: false, weight: 90 },
			{ decision: true, value: true, weight: 10 },
		]);
	});
});
