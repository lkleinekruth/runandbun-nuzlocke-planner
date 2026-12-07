export const Conditions: import('../../../sim/dex-conditions').ModdedConditionDataTable = {
	gem: {
		inherit: true,
		onBasePower(basePower, user, target, move) {
			this.debug('Gem Boost');
			return this.chainModify(1.5);
		},
	},
	hail: {
		inherit: true,
		durationCallback(target, source, effect) {
			if (effect?.effectType === 'Ability') return 0;
			if (source?.hasItem('icyrock')) return 8;
			return 5;
		},
	},
	par: {
		inherit: true,
		onModifySpe(spe, pokemon) {
			spe = this.finalModify(spe);
			if (!pokemon.hasAbility('quickfeet')) {
				spe = Math.floor(spe * 25 / 100);
			}
			return spe;
		},
	},
	raindance: {
		inherit: true,
		durationCallback(target, source, effect) {
			if (effect?.effectType === 'Ability') return 0;
			if (source?.hasItem('damprock')) return 8;
			return 5;
		},
	},
	sandstorm: {
		inherit: true,
		durationCallback(target, source, effect) {
			if (effect?.effectType === 'Ability') return 0;
			if (source?.hasItem('smoothrock')) return 8;
			return 5;
		},
	},
	slp: {
		inherit: true,
		onSwitchIn() {
			this.effectState.time = this.effectState.startTime;
		},
	},
	sunnyday: {
		inherit: true,
		durationCallback(target, source, effect) {
			if (effect?.effectType === 'Ability') return 0;
			if (source?.hasItem('heatrock')) return 8;
			return 5;
		},
	},
};
