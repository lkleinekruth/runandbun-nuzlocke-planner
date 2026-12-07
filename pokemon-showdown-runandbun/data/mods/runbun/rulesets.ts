export const Rulesets: import('../../../sim/dex-formats').ModdedFormatDataTable = {
	runandbunbasepp: {
		effectType: 'Rule',
		name: 'Run and Bun Base PP',
		desc: "Every move has its base PP, as in the game: no PP Ups on either side.",
		// Showdown gives every move three PP Ups (sim/pokemon.ts: max PP, the competitive default). In Run & Bun
		// neither the player's nor the opponent's Pokemon have any. Opt-in, "gen8runbun@@@Run and
		// Bun Base PP", so that the evaluation's battles (all PP Ups) replay unchanged. A move's PP is lowered to the base
		// value, never raised: a gauntlet stage after the first keeps the PP carried over from the stage before.
		onBegin() {
			for (const pokemon of this.getAllPokemon()) {
				for (const [index, slot] of pokemon.baseMoveSlots.entries()) {
					const move = this.dex.moves.get(slot.id);
					const basePP = this.calculatePP(move, 0);
					slot.maxpp = basePP;
					slot.pp = Math.min(slot.pp, basePP);
					pokemon.ppUps[index] = 0;
				}
				for (const slot of pokemon.moveSlots) {
					if (pokemon.baseMoveSlots.includes(slot)) continue;
					const move = this.dex.moves.get(slot.id);
					const basePP = this.calculatePP(move, 0);
					slot.maxpp = basePP;
					slot.pp = Math.min(slot.pp, basePP);
				}
			}
		},
	},
};
