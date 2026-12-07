'use strict';

const assert = require('./../../assert');
const common = require('./../../common');

let battle;

function createBattle(teams, options = {}) {
	battle = common.createBattle({ formatid: 'gen8runbun', ...options }, teams);
	return battle;
}

describe('Run & Bun mod', () => {
	afterEach(() => {
		battle?.destroy();
		battle = null;
	});

	it('should expose the custom format and data overrides', () => {
		const dex = common.mod('runbun').dex;
		const format = dex.formats.get('gen8runbun');

		assert.equal(format.mod, 'runbun');
		assert.equal(dex.moves.get('absorb').basePower, 40);
		assert.equal(dex.moves.get('covet').type, 'Fairy');
		assert.equal(dex.moves.get('return').basePower, 102);
		assert.equal(dex.moves.get('precipiceblades').accuracy, 100);
		assert.deepEqual(dex.species.get('marill').baseStats, {
			hp: 70, atk: 35, def: 50, spa: 35, spd: 50, spe: 40,
		});
		assert.deepEqual(dex.species.get('azumarill').baseStats, {
			hp: 100, atk: 65, def: 80, spa: 90, spd: 80, spe: 50,
		});
		assert.equal(dex.species.get('diggersby').baseStats.atk, 71);
	});

	it('should use a one-in-sixteen base critical-hit chance', () => {
		createBattle([
			[{ species: 'Mew', moves: ['splash'] }],
			[{ species: 'Mew', moves: ['splash'] }],
		]);

		assert.equal(battle.actions.getCriticalHitDenominator(1), 16);
	});

	it('should reduce Speed to one quarter while paralyzed', () => {
		createBattle([
			[{ species: 'Mew', moves: ['splash'] }],
			[{ species: 'Mew', moves: ['splash'] }],
		]);
		const pokemon = battle.p1.active[0];
		const speed = pokemon.getStat('spe');

		pokemon.setStatus('par');

		assert.equal(pokemon.getStat('spe'), Math.floor(speed * 0.25));
	});

	it('should make Thunder Wave infallible when used by an Electric type', () => {
		createBattle([
			[{ species: 'Pikachu', moves: ['thunderwave'] }],
			[{ species: 'Eevee', moves: ['splash'] }],
		], { forceRandomChance: false });

		battle.makeChoices('move thunderwave', 'move splash');

		assert.equal(battle.p2.active[0].status, 'par');
	});

	it('should let Disguise absorb a hit without damaging Mimikyu', () => {
		createBattle([
			[{ species: 'Mimikyu', ability: 'disguise', moves: ['splash'] }],
			[{ species: 'Eevee', moves: ['bite'] }],
		]);
		const mimikyu = battle.p1.active[0];

		battle.makeChoices('move splash', 'move bite');

		assert.fullHP(mimikyu);
		assert.species(mimikyu, 'Mimikyu-Busted');
	});

	it('should block critical hits with Magma Armor', () => {
		createBattle([
			[{ species: 'Camerupt', ability: 'magmaarmor', moves: ['splash'] }],
			[{ species: 'Glalie', moves: ['frostbreath'] }],
		]);

		battle.makeChoices('move splash', 'move frostbreath');

		assert.false(battle.log.some(line => line.startsWith('|-crit|')));
	});

	it('should activate Gale Wings regardless of current HP', () => {
		createBattle([
			[{ species: 'Talonflame', ability: 'galewings', moves: ['acrobatics'] }],
			[{ species: 'Deoxys-Speed', moves: ['taunt'] }],
		]);
		battle.p1.active[0].hp = 1;

		battle.makeChoices('move acrobatics', 'move taunt');
		const firstMove = battle.log.find(line => line.startsWith('|move|'));

		assert(firstMove.includes('Talonflame|Acrobatics'));
	});

	it('should keep ability-created weather and terrain permanent', () => {
		createBattle([
			[{ species: 'Pelipper', ability: 'drizzle', moves: ['splash'] }],
			[{ species: 'Rillaboom', ability: 'grassysurge', moves: ['splash'] }],
		]);

		assert.equal(battle.field.weather, 'raindance');
		assert.equal(battle.field.weatherState.duration, 0);
		assert.equal(battle.field.terrain, 'grassyterrain');
		assert.equal(battle.field.terrainState.duration, 0);
	});

	it('should not remove terrain with Defog', () => {
		createBattle([
			[{ species: 'Rillaboom', ability: 'grassysurge', moves: ['splash'] }],
			[{ species: 'Mandibuzz', moves: ['defog'] }],
		]);

		battle.makeChoices('move splash', 'move defog');

		assert.equal(battle.field.terrain, 'grassyterrain');
	});

	it('should let Attract affect Pokemon of the same gender', () => {
		createBattle([
			[{ species: 'Pikachu', gender: 'M', moves: ['attract'] }],
			[{ species: 'Eevee', gender: 'M', moves: ['splash'] }],
		]);

		battle.makeChoices('move attract', 'move splash');

		assert(battle.p2.active[0].volatiles['attract']);
	});

	it('should make Defend Order behave like Protect', () => {
		createBattle([
			[{ species: 'Vespiquen', moves: ['defendorder'] }],
			[{ species: 'Eevee', moves: ['bite'] }],
		]);
		const vespiquen = battle.p1.active[0];

		battle.makeChoices('move defendorder', 'move bite');

		assert.fullHP(vespiquen);
		assert.equal(vespiquen.boosts.def, 0);
		assert.equal(vespiquen.boosts.spd, 0);
	});

	it('should restore half of maximum HP with confusion pinch berries', () => {
		createBattle([
			[{ species: 'Blissey', item: 'figyberry', nature: 'Hardy', moves: ['splash'] }],
			[{ species: 'Eevee', moves: ['splash'] }],
		]);
		const blissey = battle.p1.active[0];
		blissey.hp = Math.floor(blissey.maxhp / 4);
		const hpBeforeEating = blissey.hp;

		assert(blissey.eatItem());
		assert.equal(blissey.hp - hpBeforeEating, Math.floor(blissey.baseMaxhp / 2));
	});

	it('should halve the target defensive stat for Explosion', () => {
		createBattle([
			[{ species: 'Metagross', nature: 'Adamant', moves: ['explosion'] }],
			[{ species: 'Hippowdon', nature: 'Impish', evs: { hp: 252, def: 252 }, moves: ['splash'] }],
		]);

		battle.makeChoices('move explosion', 'move splash');
		const hippowdon = battle.p2.active[0];
		const damage = hippowdon.maxhp - hippowdon.hp;

		assert.bounded(damage, [327, 385]);
	});

	it('should boost Latias and Latios Special Attack and Special Defense with Soul Dew', () => {
		createBattle([
			[{ species: 'Latios', item: 'souldew', moves: ['splash'] }],
			[{ species: 'Latios', moves: ['splash'] }],
		]);
		const boosted = battle.p1.active[0];
		const unboosted = battle.p2.active[0];

		assert.equal(boosted.getStat('spa'), battle.modify(unboosted.getStat('spa'), 1.5));
		assert.equal(boosted.getStat('spd'), battle.modify(unboosted.getStat('spd'), 1.5));
	});
});
