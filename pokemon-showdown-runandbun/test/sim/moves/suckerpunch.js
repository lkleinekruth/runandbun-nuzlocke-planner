'use strict';

const assert = require('./../../assert');
const common = require('./../../common');

let battle;

describe('Sucker Punch', () => {
	afterEach(() => {
		battle.destroy();
	});

	it('should succeed against a damaging move', () => {
		battle = common.createBattle([[
			{ species: "Absol", ability: 'noability', moves: ['suckerpunch'] },
		], [
			{ species: "Wynaut", ability: 'noability', moves: ['tackle'] },
		]]);
		battle.makeChoices();
		assert.false.fullHP(battle.p2.active[0]);
	});

	it('should fail against Struggle', () => {
		battle = common.createBattle([[
			{ species: "Absol", ability: 'noability', moves: ['suckerpunch'] },
		], [
			{ species: "Wynaut", ability: 'noability', moves: ['splash'] },
		]]);
		battle.p2.active[0].moveSlots[0].pp = 0;
		battle.makeChoices();
		assert(battle.log.indexOf('|-fail|p1a: Absol') > 0, `Sucker Punch should have failed vs Struggle`);
	});
});
