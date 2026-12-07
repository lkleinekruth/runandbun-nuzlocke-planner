/** Authoritative singles action enumeration for a serialized battle state. */

import { Battle } from './battle';
import type { MoveRequest, Side, SwitchRequest, TeamPreviewRequest } from './side';

export type SolverActionKind = 'move' | 'switch' | 'team';

export interface SolverLegalAction {
	choice: string;
	kind: SolverActionKind;
	slot: number;
	label: string;
	heuristic: number;
}

export interface SolverStateRequest {
	state: AnyObject;
	side?: SideID;
}

export interface SolverStateResult {
	ended: boolean;
	winner: string;
	requestState: string;
	opponentRequestState: string;
	playerFainted: number;
	playerRemaining: number;
	opponentRemaining: number;
	playerHpFraction: number;
	opponentHpFraction: number;
	playerActive: string;
	opponentActive: string;
	actions: SolverLegalAction[];
}

function teamHpFraction(side: Side): number {
	const maximum = side.pokemon.reduce((total, pokemon) => total + pokemon.maxhp, 0);
	if (!maximum) return 0;
	return side.pokemon.reduce((total, pokemon) => total + Math.max(0, pokemon.hp), 0) / maximum;
}

function candidateIsLegal(state: AnyObject, sideID: SideID, choice: string): boolean {
	const battle = Battle.fromJSON(state);
	battle.restart(() => {});
	try {
		const side = battle.getSide(sideID);
		try {
			return !!side.choose(choice) && side.isChoiceDone();
		} catch (error) {
			if (error instanceof Error && /\[(?:Invalid|Unavailable) choice\]/.test(error.message)) return false;
			throw error;
		}
	} finally {
		battle.destroy();
	}
}

function offensiveHeuristic(side: Side, moveID: ID, sourceTypes: string[]): number {
	const move = side.battle.dex.moves.get(moveID);
	if (move.category === 'Status') return 0;
	const target = side.foe.active[0];
	if (!target || !side.battle.dex.getImmunity(move.type, target)) return 0;
	let score = move.basePower || 1;
	if (sourceTypes.includes(move.type)) score *= 1.5;
	score *= 2 ** side.battle.dex.getEffectiveness(move, target);
	return score;
}

function moveCandidates(side: Side): SolverLegalAction[] {
	const request = side.activeRequest as MoveRequest;
	const active = request.active[0];
	if (!active) return [];
	const candidates: SolverLegalAction[] = [];
	for (const [index, move] of active.moves.entries()) {
		if (move.disabled) continue;
		const slot = index + 1;
		const heuristic = offensiveHeuristic(side, move.id, side.active[0].getTypes());
		const base = { kind: 'move' as const, slot, label: move.move, heuristic };
		candidates.push({ ...base, choice: `move ${slot}` });
		if (active.canMegaEvo) candidates.push({ ...base, choice: `move ${slot} mega`, label: `${move.move} + Mega` });
		if (active.canMegaEvoX) candidates.push({ ...base, choice: `move ${slot} megax`, label: `${move.move} + Mega X` });
		if (active.canMegaEvoY) candidates.push({ ...base, choice: `move ${slot} megay`, label: `${move.move} + Mega Y` });
		if (active.canUltraBurst) candidates.push({ ...base, choice: `move ${slot} ultra`, label: `${move.move} + Ultra` });
		if (active.canZMove?.[index] && !active.canZMove[index].disabled) {
			candidates.push({ ...base, choice: `move ${slot} zmove`, label: `${move.move} + Z-Move` });
		}
		if (active.canDynamax && active.maxMoves?.maxMoves[index] && !active.maxMoves.maxMoves[index].disabled) {
			candidates.push({ ...base, choice: `move ${slot} dynamax`, label: `${move.move} + Dynamax` });
		}
		if (active.canTerastallize) {
			candidates.push({ ...base, choice: `move ${slot} terastallize`, label: `${move.move} + Terastallize` });
		}
	}
	return candidates;
}

function switchCandidates(side: Side): SolverLegalAction[] {
	const request = side.activeRequest as MoveRequest | SwitchRequest;
	return request.side.pokemon.flatMap((pokemon, index) => {
		const slot = index + 1;
		if (pokemon.active || pokemon.condition.endsWith(' fnt')) return [];
		const target = side.pokemon[index];
		const heuristic = Math.max(
			0,
			...target.moveSlots.map(move => offensiveHeuristic(side, move.id, target.getTypes())),
		);
		return [{
			choice: `switch ${slot}`,
			kind: 'switch' as const,
			slot,
			label: pokemon.ident || pokemon.details,
			heuristic,
		}];
	});
}

function teamCandidates(side: Side): SolverLegalAction[] {
	const request = side.activeRequest as TeamPreviewRequest;
	return request.side.pokemon.map((pokemon, index) => ({
		choice: `team ${index + 1}`,
		kind: 'team' as const,
		slot: index + 1,
		label: `Lead ${pokemon.ident || pokemon.details}`,
		heuristic: 0,
	}));
}

/**
 * Return complete state/terminal information and every legal singles choice.
 * Candidate choices are validated through Side#choose on independent restored
 * states so trapping, forced-switch, disabled-move, and PP rules stay in Showdown.
 */
export function getSolverState(request: SolverStateRequest): SolverStateResult {
	const sideID = request.side || 'p1';
	const battle = Battle.fromJSON(request.state);
	battle.restart(() => {});
	try {
		if (battle.gameType !== 'singles') {
			throw new Error(`Solver action enumeration only supports singles battles`);
		}
		const side = battle.getSide(sideID);
		const foe = side.foe;
		const summary = {
			ended: battle.ended,
			winner: battle.winner || '',
			requestState: side.requestState,
			opponentRequestState: foe.requestState,
			playerFainted: side.pokemon.filter(pokemon => pokemon.fainted).length,
			playerRemaining: side.pokemon.filter(pokemon => !pokemon.fainted).length,
			opponentRemaining: foe.pokemon.filter(pokemon => !pokemon.fainted).length,
			playerHpFraction: teamHpFraction(side),
			opponentHpFraction: teamHpFraction(foe),
			playerActive: side.active[0]?.species.name || '',
			opponentActive: foe.active[0]?.species.name || '',
		};
		if (battle.ended || !side.requestState) return { ...summary, actions: [] };

		let candidates: SolverLegalAction[];
		switch (side.requestState) {
		case 'move':
			candidates = [...moveCandidates(side), ...switchCandidates(side)];
			break;
		case 'switch':
			candidates = switchCandidates(side);
			break;
		case 'teampreview':
			candidates = teamCandidates(side);
			break;
		default:
			throw new Error(`Unsupported singles request state ${side.requestState}`);
		}

		const actions = candidates.filter(candidate => candidateIsLegal(request.state, sideID, candidate.choice));
		return { ...summary, actions };
	} finally {
		battle.destroy();
	}
}
