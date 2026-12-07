export const Scripts: ModdedBattleScriptsData = {
	gen: 8,
	inherit: 'gen8',
	actions: {
		inherit: true,
		getCriticalHitDenominator(critRatio) {
			return [0, 16, 8, 2, 1][critRatio];
		},
	},
};
