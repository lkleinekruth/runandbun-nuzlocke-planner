'use strict';

const assert = require('./../../assert');
const common = require('./../../common');
const { getSolverState } = require('../../../dist/sim/legal-actions');

describe('Solver legal actions', () => {
	it('should enumerate moves and healthy voluntary switches in singles', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun' }, [[
			{ species: 'Mew', ability: 'synchronize', moves: ['tackle', 'splash'] },
			{ species: 'Ditto', ability: 'limber', moves: ['transform'] },
		], [
			{ species: 'Chansey', ability: 'naturalcure', moves: ['splash'] },
		]]);
		const result = getSolverState({ state: battle.toJSON() });
		battle.destroy();

		assert.equal(result.ended, false);
		assert.equal(result.requestState, 'move');
		assert.deepEqual(result.actions.map(action => action.choice), [
			'move 1', 'move 2', 'switch 2',
		]);
		assert(result.actions[0].heuristic > result.actions[1].heuristic);
		assert.equal(result.actions[1].heuristic, 0);
	});

	it('should expose only valid forced switches after a knockout', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun' }, [[
			{ species: 'Caterpie', level: 1, ability: 'shielddust', moves: ['splash'] },
			{ species: 'Ditto', ability: 'limber', moves: ['transform'] },
			{ species: 'Mew', ability: 'synchronize', moves: ['splash'] },
		], [
			{ species: 'Mew', level: 100, ability: 'synchronize', moves: ['seismictoss'] },
		]]);
		battle.makeChoices('move splash', 'move seismictoss');
		const result = getSolverState({ state: battle.toJSON() });
		battle.destroy();

		assert.equal(result.requestState, 'switch');
		assert.equal(result.playerFainted, 1);
		assert.deepEqual(result.actions.map(action => action.choice), ['switch 2', 'switch 3']);
	});

	it('should not expose a voluntary switch while the active Pokemon is trapped', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun' }, [[
			{ species: 'Mew', ability: 'synchronize', moves: ['splash'] },
			{ species: 'Ditto', ability: 'limber', moves: ['transform'] },
		], [
			{ species: 'Chansey', ability: 'naturalcure', moves: ['splash'] },
		]]);
		battle.p1.active[0].trapped = true;
		battle.makeRequest('move');
		const result = getSolverState({ state: battle.toJSON() });
		battle.destroy();

		assert.deepEqual(result.actions.map(action => action.choice), ['move 1']);
	});

	it('should return terminal winner and no actions after the battle ends', () => {
		const battle = common.createBattle({ formatid: 'gen8runbun' }, [[
			{ species: 'Mew', level: 100, ability: 'synchronize', moves: ['seismictoss'] },
		], [
			{ species: 'Caterpie', level: 1, ability: 'shielddust', moves: ['splash'] },
		]]);
		battle.makeChoices('move seismictoss', 'move splash');
		const result = getSolverState({ state: battle.toJSON() });
		battle.destroy();

		assert.equal(result.ended, true);
		assert.equal(result.winner, 'Player 1');
		assert.equal(result.opponentRemaining, 0);
		assert.deepEqual(result.actions, []);
	});
});
