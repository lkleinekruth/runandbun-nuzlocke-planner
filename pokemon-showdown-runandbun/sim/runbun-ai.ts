/**
 * Explainable Run & Bun 1.07 trainer AI for singles battles.
 *
 * This is intentionally an orchestration layer over Battle rather than part of
 * turn resolution. AI damage estimates run on a disposable restored battle and
 * AI-only randomness is exposed through ScriptedRNG for exhaustive expansion.
 */

import { Battle } from './battle';
import type { Pokemon } from './pokemon';
import { PRNG, type RNGEventContext } from './prng';
import {
	RNGBranchError, ScriptedRNG, type RNGBranchPoint, type RNGDecision, type RNGTraceEvent,
} from './rng-branches';
import type { Side } from './side';

export type RunBunAIScoreSource = 'ai-document-1.07' | 'post-ko-workbook' | 'implementation';

export interface RunBunAIScoreComponent {
	rule: string;
	delta: number;
	source: RunBunAIScoreSource;
	note?: string;
}

export interface RunBunAIMoveScore {
	choice: string;
	slot: number;
	move: string;
	moveName: string;
	score: number;
	damage?: number;
	kills?: boolean;
	highestDamage?: boolean;
	components: RunBunAIScoreComponent[];
}

export interface RunBunAISwitchScore {
	choice: string;
	slot: number;
	pokemon: string;
	score: number;
	faster: boolean;
	dealtPercent: number;
	takenPercent: number;
	ohkos: boolean;
	isOhkoed: boolean;
	eligibleForHardSwitch?: boolean;
	rule: string;
}

export interface RunBunAIRequest {
	state: AnyObject;
	side?: SideID;
	decisions?: RNGDecision[];
	compact?: boolean;
}

export type RunBunAIResult = {
	status: 'branch',
	point: RNGBranchPoint,
	decisions: RNGDecision[],
	events?: RNGTraceEvent[],
} | {
	status: 'complete',
	choice: string,
	action?: 'move' | 'switch',
	moveScores?: RunBunAIMoveScore[],
	switchScores?: RunBunAISwitchScore[],
	decisions: RNGDecision[],
	events?: RNGTraceEvent[],
	assumptions?: string[],
};

export interface RunBunAIReachabilityRequest {
	state: AnyObject;
	side?: SideID;
	maxExecutions: number;
}

export interface RunBunAIProbabilityRequest {
	state: AnyObject;
	side?: SideID;
	maxExecutions: number;
}

export interface RunBunAIProbabilityChoice {
	choice: string;
	probability: { numerator: string, denominator: string };
}

export interface RunBunAIProbabilityResult {
	status: 'complete' | 'limit';
	choices: RunBunAIProbabilityChoice[];
	executions: number;
	branchPoints: number;
	method?: 'implemented-ai-sampling';
	reason?: string;
}

export interface EstimatorTacticsRequest {
	state: AnyObject;
}

export interface EstimatorTacticalMove {
	choice: string;
	move: string;
	damage: number;
	kills: boolean;
	typeMultiplier: number;
	priority: number;
}

export interface EstimatorSideTactics {
	requestState: string;
	activeSpeed: number;
	moves: EstimatorTacticalMove[];
	switches: RunBunAISwitchScore[];
}

export interface EstimatorTacticsResult {
	p1: EstimatorSideTactics;
	p2: EstimatorSideTactics;
}

export interface RunBunAIReachabilityResult {
	status: 'complete' | 'limit';
	choices: string[];
	executions: number;
	branchPoints: number;
	reason?: string;
}

interface DamageEstimate {
	damage: number;
	kills: boolean;
}

interface Evaluation {
	choice: string;
	action: 'move' | 'switch';
	moveScores: RunBunAIMoveScore[];
	switchScores: RunBunAISwitchScore[];
}

const ASSUMPTIONS = [
	'The public 1.07 AI document is explicitly non-exhaustive; unlisted status moves retain the documented default +6.',
	'Percentages marked approximate in the document use the nearest simple rational probability.',
	'Damage uses the Run & Bun Showdown mechanics; variable 2-5 hit moves use three hits for AI comparison.',
	'Post-KO damage comparisons use maximum rolls because the switch workbook does not specify a roll policy.',
	'Magnet Rise scoring (already-active veto; +8 if faster and the target has a damaging Ground-type ' +
		'move, else +5) is not in the 1.07 AI document; adopted from a cross-validated community source.',
];

const DAMAGE_COMPARISON_EXCLUSIONS = new Set<ID>([
	'explosion', 'selfdestruct', 'mistyexplosion', 'finalgambit', 'relicsong', 'rollout', 'meteorbeam',
	'futuresight', 'wrap', 'bind', 'firespin', 'whirlpool', 'sandtomb', 'magmastorm', 'infestation',
] as ID[]);

const TRAPPING_MOVES = new Set<ID>([
	'wrap', 'bind', 'clamp', 'firespin', 'whirlpool', 'sandtomb', 'magmastorm', 'infestation',
] as ID[]);
const SPEED_REDUCTION_MOVES = new Set<ID>([
	'icywind', 'electroweb', 'rocktomb', 'mudshot', 'lowsweep', 'bulldoze',
] as ID[]);
const ATTACK_REDUCTION_MOVES = new Set<ID>([
	'tropkick', 'lunge', 'skittersmack', 'spiritbreak', 'breakingswipe', 'snarl', 'mysticalfire',
] as ID[]);
const SPECIAL_SPLIT_ATTACK_REDUCTION_MOVES = new Set<ID>([
	'skittersmack', 'spiritbreak', 'snarl', 'mysticalfire',
] as ID[]);
const HAZARDS = new Set<ID>(['stealthrock', 'spikes', 'toxicspikes', 'stickyweb'] as ID[]);
const PROTECT_MOVES = new Set<ID>(['protect', 'detect', 'kingsshield'] as ID[]);
const PARALYSIS_MOVES = new Set<ID>([
	'thunderwave', 'stunspore', 'glare', 'nuzzle', 'zapcannon',
] as ID[]);
const SLEEP_MOVES = new Set<ID>([
	'spore', 'sleeppowder', 'hypnosis', 'lovelykiss', 'sing', 'grasswhistle', 'darkvoid', 'yawn',
] as ID[]);
const POISON_MOVES = new Set<ID>([
	'poisonpowder', 'poisongas', 'toxic', 'toxicthread', 'poisonfang', 'poisonsting',
] as ID[]);
const RECOVERY_MOVES = new Set<ID>([
	'recover', 'slackoff', 'healorder', 'softboiled', 'roost', 'strengthsap',
] as ID[]);
const SUN_RECOVERY_MOVES = new Set<ID>(['morningsun', 'synthesis', 'moonlight'] as ID[]);
const OFFENSIVE_SETUP = new Set<ID>([
	'dragondance', 'shiftgear', 'swordsdance', 'howl', 'sharpen', 'meditate', 'honeclaws',
	'poweruppunch', 'growth', 'curse',
] as ID[]);
const DEFENSIVE_SETUP = new Set<ID>([
	'acidarmor', 'barrier', 'cottonguard', 'harden', 'irondefense', 'stockpile', 'cosmicpower', 'stuffcheeks',
] as ID[]);
const SPECIAL_OFFENSIVE_SETUP = new Set<ID>(['tailglow', 'nastyplot', 'workup', 'chargebeam'] as ID[]);
const SPEED_SETUP = new Set<ID>(['agility', 'rockpolish', 'autotomize'] as ID[]);
const MIXED_SETUP = new Set<ID>(['coil', 'bulkup', 'calmmind', 'quiverdance', 'noretreat'] as ID[]);
const TERRAIN_MOVES = new Set<ID>([
	'electricterrain', 'psychicterrain', 'grassyterrain', 'mistyterrain',
] as ID[]);
const SCREEN_MOVES = new Set<ID>(['lightscreen', 'reflect'] as ID[]);
const BOOM_MOVES = new Set<ID>(['explosion', 'selfdestruct', 'mistyexplosion'] as ID[]);

class MaximumRollRNG extends PRNG {
	override random(from?: number, to?: number, context?: RNGEventContext): number {
		if (context?.kind === 'damage-roll') return 0;
		if (from === undefined) return 1 - Number.EPSILON;
		if (to !== undefined) return Math.max(from, to - 1);
		return Math.max(0, from - 1);
	}

	override randomChance(numerator: number, _denominator: number): boolean {
		return numerator > 0;
	}
}

class RunBunAIScriptedRNG extends ScriptedRNG {
	private aiContext(context?: RNGEventContext): RNGEventContext {
		if (!context) return { kind: 'ai-unclassified' };
		if (context.kind.startsWith('ai-')) return context;
		return { ...context, kind: `ai-${context.kind}` };
	}

	override random(from?: number, to?: number, context?: RNGEventContext): number {
		return super.random(from, to, this.aiContext(context));
	}

	override randomChance(numerator: number, denominator: number, context?: RNGEventContext): boolean {
		return super.randomChance(numerator, denominator, this.aiContext(context));
	}

	override sample<T>(items: readonly T[], context?: RNGEventContext): T {
		return super.sample(items, this.aiContext(context));
	}
}

function addScore(
	entry: RunBunAIMoveScore, delta: number, rule: string,
	source: RunBunAIScoreSource = 'ai-document-1.07', note?: string
) {
	entry.score += delta;
	entry.components.push({ rule, delta, source, ...(note ? { note } : {}) });
}

function setScore(
	entry: RunBunAIMoveScore, score: number, rule: string,
	source: RunBunAIScoreSource = 'ai-document-1.07', note?: string
) {
	addScore(entry, score - entry.score, rule, source, note);
}

function aiChance(
	battle: Battle, numerator: number, denominator: number, rule: string,
	details: Record<string, string | number | boolean> = {}
) {
	return battle.randomChance(numerator, denominator, {
		kind: 'ai-score-check', effect: rule, details,
	});
}

function usableMoves(pokemon: Pokemon) {
	return pokemon.moveSlots
		.filter(slot => slot.pp > 0 && !slot.disabled)
		.map(slot => pokemon.battle.dex.moves.get(slot.id));
}

/**
 * Switch-in-scoring quirks documented by the community (bug list / FAQ):
 * the AI's own Post-KO switch-in candidate is
 * always evaluated with 3 hits for a 2-5-hit move, ignoring its own Skill
 * Link, while the player's multi-hit threat against a candidate (and the
 * AI's own moves in every other context) correctly reflects the attacker's
 * Skill Link. Rollout is separately treated as a flat 480 base power move
 * specifically by the switch-in AI, not its real (escalating) damage.
 */
const ROLLOUT_SWITCH_IN_BASE_POWER = 480;

interface DamageEstimateOptions {
	ignoreAttackerSkillLink?: boolean;
	flatRolloutBasePower?: boolean;
}

function multihitMultiplier(move: Move, attacker?: Pokemon) {
	if (typeof move.multihit === 'number') return move.multihit;
	if (Array.isArray(move.multihit)) {
		if (move.multihit[0] === 2 && move.multihit[1] === 5) return attacker?.hasAbility('skilllink') ? 5 : 3;
		return move.multihit[0];
	}
	return 1;
}

function calculateDamage(
	battle: Battle, source: Pokemon, target: Pokemon, move: Move, maximum = false,
	options: DamageEstimateOptions = {}
): DamageEstimate {
	const activeMove = battle.dex.getActiveMove(move.id);
	activeMove.willCrit = false;
	activeMove.hit = 1;
	if (options.flatRolloutBasePower && move.id === 'rollout') activeMove.basePower = ROLLOUT_SWITCH_IN_BASE_POWER;
	const savedRNG = battle.prng;
	if (maximum) battle.prng = new MaximumRollRNG(savedRNG.getSeed(), savedRNG.startingSeed);
	try {
		const result = battle.actions.getDamage(source, target, activeMove, true);
		let damage = typeof result === 'number' ? result : 0;
		damage *= multihitMultiplier(move, options.ignoreAttackerSkillLink ? undefined : source);
		if (move.id === 'falseswipe') damage = Math.min(damage, Math.max(0, target.hp - 1));
		return { damage, kills: damage >= target.hp };
	} finally {
		battle.prng = savedRNG;
	}
}

function bestDamage(battle: Battle, source: Pokemon, target: Pokemon, options: DamageEstimateOptions = {}) {
	let best = 0;
	for (const move of usableMoves(source)) {
		if (move.category === 'Status') continue;
		best = Math.max(best, calculateDamage(battle, source, target, move, true, options).damage);
	}
	return best;
}

function fasterOrTied(ai: Pokemon, target: Pokemon) {
	return ai.getStat('spe') >= target.getStat('spe');
}

function strictlyFaster(ai: Pokemon, target: Pokemon) {
	return ai.getStat('spe') > target.getStat('spe');
}

function playerMoveCategories(player: Pokemon) {
	const moves = usableMoves(player);
	return {
		physical: moves.some(move => move.category === 'Physical'),
		special: moves.some(move => move.category === 'Special'),
		status: moves.some(move => move.category === 'Status'),
		sound: moves.some(move => !!move.flags['sound']),
	};
}

function hasAnyMove(pokemon: Pokemon, moves: readonly string[]) {
	return moves.some(move => !!pokemon.hasMove(move));
}

function isIncapacitated(pokemon: Pokemon) {
	return pokemon.status === 'slp' || pokemon.status === 'frz' ||
		!!pokemon.volatiles['mustrecharge'] ||
		(pokemon.hasAbility('truant') && !!pokemon.volatiles['truant']);
}

function aliveCount(side: Side) {
	return side.pokemon.filter(pokemon => !pokemon.fainted && pokemon.hp > 0).length;
}

function moveWouldBeUseless(battle: Battle, ai: Pokemon, target: Pokemon, move: Move, entry: RunBunAIMoveScore) {
	if (move.category !== 'Status' && entry.damage === 0) return 'damaging move has no effect';
	if (move.category === 'Status' && move.target !== 'self') {
		if (move.ignoreImmunity === false && !target.runImmunity(move.type, false)) return 'target is type-immune';
		if (move.status && !target.runStatusImmunity(move.status)) return 'target is status-immune';
	}
	if (PARALYSIS_MOVES.has(move.id) && target.status) return 'target already has a major status';
	if (SLEEP_MOVES.has(move.id) && target.status) return 'target already has a major status';
	if (POISON_MOVES.has(move.id) && move.category === 'Status' && target.status) {
		return 'target already has a major status';
	}
	if (move.id === 'willowisp' && target.status) return 'target already has a major status';
	if (move.id === 'attract') {
		// Run & Bun: infatuation is not limited by gender (Mechanic Changes.txt; this mod's Attract), and
		// the ROM's AI sees Attract as working against either gender (checked in the ROM on Lady Cindy's
		// Minccino). Only an already infatuated target makes it useless.
		if (target.volatiles['attract']) return 'target is already infatuated';
	}
	if (
		['confuseray', 'supersonic', 'swagger', 'flatter', 'teeterdance'].includes(move.id) &&
		target.volatiles['confusion']
	) {
		return 'target is already confused';
	}
	if (move.id === 'leechseed' && (target.volatiles['leechseed'] || target.hasType('Grass'))) {
		return 'Leech Seed cannot affect the target';
	}
	if (move.id === 'substitute' && (ai.volatiles['substitute'] || ai.hp <= Math.floor(ai.maxhp / 4))) {
		return 'Substitute cannot be created';
	}
	if (HAZARDS.has(move.id)) {
		const state = target.side.sideConditions[move.id];
		const maximumLayers = move.id === 'spikes' ? 3 : move.id === 'toxicspikes' ? 2 : 1;
		if (state && (state.layers || 1) >= maximumLayers) return 'hazard is already at maximum layers';
	}
	if (SCREEN_MOVES.has(move.id) && ai.side.sideConditions[move.id]) return 'screen is already active';
	if (move.id === 'tailwind' && ai.side.sideConditions['tailwind']) return 'Tailwind is already active';
	if (move.id === 'trickroom' && battle.field.pseudoWeather['trickroom']) return 'Trick Room is already active';
	if (move.id === 'magnetrise' && ai.volatiles['magnetrise']) return 'Magnet Rise is already active';
	if (TERRAIN_MOVES.has(move.id) && battle.field.terrain) return 'a terrain is already active';
	const weatherByMove: Record<string, string> = {
		raindance: 'raindance', sunnyday: 'sunnyday', sandstorm: 'sandstorm', snowscape: 'snowscape', hail: 'hail',
	};
	if (weatherByMove[move.id] && battle.field.weather === weatherByMove[move.id]) return 'weather is already active';
	if (move.id === 'taunt' && target.volatiles['taunt']) return 'target is already Taunted';
	if (move.id === 'encore' && (target.volatiles['encore'] || !target.lastMoveUsed)) return 'Encore has no valid move';
	if (move.id === 'imprison' && ai.volatiles['imprison']) return 'Imprison is already active';
	if (move.id === 'fakeout' && ai.activeTurns > 1) return 'Fake Out only works on the first active turn';
	if ((RECOVERY_MOVES.has(move.id) || SUN_RECOVERY_MOVES.has(move.id)) && ai.hp === ai.maxhp) return 'user is at full HP';
	if (move.id === 'rest' && ai.hp === ai.maxhp && !ai.status) return 'Rest has nothing to heal';
	if (move.id === 'bellydrum' && (ai.hp <= Math.floor(ai.maxhp / 2) || ai.boosts.atk >= 6)) {
		return 'Belly Drum cannot usefully execute';
	}

	const moveData = move as AnyObject;
	const boostTarget = move.target === 'self' ? ai : target;
	const boosts = moveData.boosts as Partial<Record<BoostID, number>> | undefined;
	if (boosts && !move.status && !move.volatileStatus) {
		const changes = Object.entries(boosts) as [BoostID, number][];
		if (changes.length && changes.every(([stat, amount]) =>
			amount > 0 ? boostTarget.boosts[stat] >= 6 : boostTarget.boosts[stat] <= -6
		)) {
			return 'all direct stat changes are capped';
		}
	}
	const selfBoosts = moveData.self?.boosts as Partial<Record<BoostID, number>> | undefined;
	if (selfBoosts) {
		const changes = Object.entries(selfBoosts) as [BoostID, number][];
		if (changes.length && changes.every(([stat, amount]) => amount > 0 ? ai.boosts[stat] >= 6 : ai.boosts[stat] <= -6)) {
			return 'all self stat changes are capped';
		}
	}
	return null;
}

function applyDocumentedBase(entry: RunBunAIMoveScore, move: Move, value: number, rule: string) {
	if (move.category === 'Status') {
		setScore(entry, value, rule);
	} else {
		addScore(entry, value, rule, 'ai-document-1.07', 'Damaging-move special AI stacks with general damage scoring.');
	}
}

function randomSixOrEight(battle: Battle, entry: RunBunAIMoveScore, rule: string) {
	const high = aiChance(battle, 1, 5, rule, { documentedHighPercent: 20, approximate: true });
	addScore(entry, high ? 8 : 6, rule);
}

function incomingDamage(battle: Battle, ai: Pokemon, target: Pokemon) {
	return bestDamage(battle, target, ai);
}

function shouldRecover(battle: Battle, ai: Pokemon, target: Pokemon, recoveryFraction: number) {
	if (ai.status === 'tox') return false;
	const damage = incomingDamage(battle, ai, target);
	const healing = Math.floor(ai.maxhp * recoveryFraction);
	if (damage >= healing) return false;
	const faster = fasterOrTied(ai, target);
	if (faster) {
		if (damage >= ai.hp && damage < Math.min(ai.maxhp, ai.hp + healing)) return true;
		if (damage < ai.hp) {
			const hp = ai.hp / ai.maxhp;
			if (hp <= 0.4) return true;
			if (hp < 0.66) return aiChance(battle, 1, 2, 'recover-fast-mid-hp', { documentedPercent: 50 });
		}
		return false;
	}
	const hp = ai.hp / ai.maxhp;
	if (hp < 0.5) return true;
	if (hp < 0.7) return aiChance(battle, 3, 4, 'recover-slow-below-70', { documentedPercent: 75 });
	return false;
}

function scoreGeneralDamage(
	battle: Battle, ai: Pokemon, target: Pokemon, entries: RunBunAIMoveScore[], moves: Move[]
) {
	let highestDamage = 0;
	for (let index = 0; index < entries.length; index++) {
		const entry = entries[index];
		const move = moves[index];
		if (move.category === 'Status') continue;
		const estimate = calculateDamage(battle, ai, target, move, DAMAGE_COMPARISON_EXCLUSIONS.has(move.id));
		entry.damage = estimate.damage;
		entry.kills = estimate.kills;
		if (!DAMAGE_COMPARISON_EXCLUSIONS.has(move.id)) highestDamage = Math.max(highestDamage, estimate.damage);
	}

	const aiIsFaster = fasterOrTied(ai, target);
	const threatened = incomingDamage(battle, ai, target) >= ai.hp;
	for (let index = 0; index < entries.length; index++) {
		const entry = entries[index];
		const move = moves[index];
		if (move.category === 'Status') continue;
		entry.highestDamage = !DAMAGE_COMPARISON_EXCLUSIONS.has(move.id) &&
			(entry.kills || (entry.damage === highestDamage && highestDamage > 0));
		if (entry.highestDamage) randomSixOrEight(battle, entry, 'highest-damaging-move');
		if (entry.kills && !['explosion', 'selfdestruct', 'mistyexplosion', 'finalgambit', 'rollout'].includes(move.id)) {
			const fastKill = aiIsFaster || (!aiIsFaster && move.priority > 0);
			addScore(entry, fastKill ? 6 : 3, fastKill ? 'fast-kill' : 'slow-kill');
			if (ai.hasAbility(['moxie', 'beastboost', 'chillingneigh', 'grimneigh'])) addScore(entry, 1, 'snowball-ability-kill');
		}
		if (!aiIsFaster && threatened && move.priority > 0) addScore(entry, 11, 'last-chance-priority');
		if (move.critRatio && target.runEffectiveness(battle.dex.getActiveMove(move.id)) > 0 &&
			aiChance(battle, 1, 2, 'high-crit-super-effective', { documentedPercent: 50 })) {
			addScore(entry, 1, 'high-crit-super-effective');
		}
	}
}

function scoreHazard(battle: Battle, ai: Pokemon, target: Pokemon, move: Move, entry: RunBunAIMoveScore) {
	const firstTurn = ai.activeTurns <= 1;
	const high = aiChance(battle, 3, 4, `${move.id}-score`, { documentedHighPercent: 75 });
	let score: number;
	if (move.id === 'stickyweb') {
		score = firstTurn ? (high ? 12 : 9) : (high ? 9 : 6);
	} else {
		score = firstTurn ? (high ? 9 : 8) : (high ? 7 : 6);
	}
	if (target.side.sideConditions[move.id]) score--;
	setScore(entry, score, `${move.id}-specific-score`);
}

function burnedOrPoisoned(pokemon: Pokemon) {
	return pokemon.status === 'brn' || pokemon.status === 'psn' || pokemon.status === 'tox';
}

function scoreProtect(battle: Battle, ai: Pokemon, target: Pokemon, entry: RunBunAIMoveScore) {
	setScore(entry, 6, 'protect-base');
	if (burnedOrPoisoned(ai)) addScore(entry, -2, 'protect-user-afflicted');
	if (burnedOrPoisoned(target)) addScore(entry, 1, 'protect-target-afflicted');
	if (ai.activeTurns <= 1) addScore(entry, -1, 'protect-first-turn-singles');
	const stallCounter = ai.volatiles['stall']?.counter || 0;
	if (stallCounter >= 9) {
		setScore(entry, -20, 'protect-used-last-two-turns');
	} else if (stallCounter >= 3 && aiChance(battle, 1, 2, 'protect-repeat-rejection', { documentedPercent: 50 })) {
		setScore(entry, -20, 'protect-used-last-turn');
	}
	const simpleResidual = ai.status === 'brn' ? Math.floor(ai.maxhp / 16) :
		ai.status === 'psn' ? Math.floor(ai.maxhp / 8) : 0;
	if (simpleResidual >= ai.hp) setScore(entry, -20, 'protect-secondary-damage-ko');
}

function scoreScreen(battle: Battle, ai: Pokemon, target: Pokemon, move: Move, entry: RunBunAIMoveScore) {
	setScore(entry, 6, `${move.id}-base`);
	const categories = playerMoveCategories(target);
	const relevant = move.id === 'reflect' ? categories.physical : categories.special;
	if (!relevant) return;
	if (ai.hasItem('lightclay')) addScore(entry, 1, `${move.id}-light-clay`);
	if (aiChance(battle, 1, 2, `${move.id}-random-bonus`, { documentedPercent: 50 })) {
		addScore(entry, 1, `${move.id}-random-bonus`);
	}
}

function scoreSetup(battle: Battle, ai: Pokemon, target: Pokemon, move: Move, entry: RunBunAIMoveScore) {
	const damage = incomingDamage(battle, ai, target);
	const threatened = damage >= ai.hp && !(ai.hasAbility('sturdy') || (ai.hasItem('focussash') && ai.hp === ai.maxhp));
	if (threatened || (target.hasAbility('unaware') && !['poweruppunch', 'swordsdance', 'howl'].includes(move.id))) {
		setScore(entry, -20, threatened ? 'setup-threatened-by-ko' : 'setup-vs-unaware');
		return;
	}

	let group: 'offensive' | 'defensive' | 'special' | 'speed' | null = null;
	if (OFFENSIVE_SETUP.has(move.id)) group = 'offensive';
	if (DEFENSIVE_SETUP.has(move.id)) group = 'defensive';
	if (SPECIAL_OFFENSIVE_SETUP.has(move.id)) group = 'special';
	if (SPEED_SETUP.has(move.id)) group = 'speed';
	if (MIXED_SETUP.has(move.id)) {
		const categories = playerMoveCategories(target);
		const physicalBoost = ['coil', 'bulkup', 'noretreat'].includes(move.id);
		group = physicalBoost ?
			(categories.physical && !categories.special ? 'defensive' : 'offensive') :
			(categories.special && !categories.physical ? 'defensive' : 'offensive');
	}

	if (group === 'speed') {
		setScore(
			entry, fasterOrTied(ai, target) ? -20 : 7,
			fasterOrTied(ai, target) ? 'speed-setup-already-fast' : 'speed-setup-slower'
		);
		return;
	}
	setScore(entry, 6, `${group || 'general'}-setup-base`);
	if (group === 'offensive') {
		if (isIncapacitated(target)) addScore(entry, 3, 'offensive-setup-target-incapacitated');
		if (!fasterOrTied(ai, target) && damage * 2 >= ai.hp) addScore(entry, -5, 'offensive-setup-slow-two-hit-ko');
		return;
	}
	if (group === 'defensive') {
		if (!fasterOrTied(ai, target) && damage * 2 >= ai.hp) addScore(entry, -5, 'defensive-setup-slow-two-hit-ko');
		if (aiChance(battle, 19, 20, 'defensive-setup-extra-checks', { documentedPercent: 95, approximate: true })) {
			if (isIncapacitated(target)) addScore(entry, 2, 'defensive-setup-target-incapacitated');
			const moveData = move as AnyObject;
			const boosts = moveData.boosts || moveData.self?.boosts || {};
			if (boosts.def && boosts.spd && (ai.boosts.def < 2 || ai.boosts.spd < 2)) {
				addScore(entry, 2, 'dual-defense-below-plus-two');
			}
		}
		return;
	}
	if (group === 'special') {
		if (isIncapacitated(target)) {
			addScore(entry, 3, 'special-setup-target-incapacitated');
		}
		if (!fasterOrTied(ai, target) && damage * 2 >= ai.hp) addScore(entry, -5, 'special-setup-slow-two-hit-ko');
	}
}

function scoreSpecialMove(
	battle: Battle, ai: Pokemon, target: Pokemon, move: Move, entry: RunBunAIMoveScore
) {
	const aiIsFaster = fasterOrTied(ai, target);
	const damage = incomingDamage(battle, ai, target);
	const threatened = damage >= ai.hp;

	if (TRAPPING_MOVES.has(move.id)) randomSixOrEight(battle, entry, 'damaging-trapping-move');
	if (SPEED_REDUCTION_MOVES.has(move.id) && !entry.highestDamage) {
		const canDrop = !target.hasAbility(['contrary', 'clearbody', 'whitesmoke']);
		addScore(entry, !aiIsFaster && canDrop ? 6 : 5, 'damaging-speed-reduction');
	}
	if (ATTACK_REDUCTION_MOVES.has(move.id) && !entry.highestDamage) {
		const categories = playerMoveCategories(target);
		const relevant = SPECIAL_SPLIT_ATTACK_REDUCTION_MOVES.has(move.id) ? categories.special : categories.physical;
		const canDrop = !target.hasAbility(['contrary', 'clearbody', 'whitesmoke']);
		addScore(entry, relevant && canDrop ? 6 : 5, 'guaranteed-attack-reduction');
	}
	if (move.id === 'acidspray') addScore(entry, 6, 'acid-spray-special-defense-drop');
	if (move.id === 'futuresight') applyDocumentedBase(entry, move, aiIsFaster && threatened ? 8 : 6, 'future-sight');
	if (move.id === 'relicsong') {
		if (ai.species.id === 'meloettapirouette') setScore(entry, -20, 'relic-song-pirouette-form');
		else applyDocumentedBase(entry, move, 10, 'relic-song-base-form');
	}
	if (move.id === 'suckerpunch' && ai.lastMoveUsed?.id === 'suckerpunch' &&
		aiChance(battle, 1, 2, 'sucker-punch-repeat-rejection', { documentedPercent: 50 })) {
		addScore(entry, -20, 'sucker-punch-used-last-turn');
	}
	if (move.id === 'pursuit') {
		if (entry.kills || target.hp / target.maxhp < 0.2) {
			addScore(entry, 10, 'pursuit-low-hp-or-ko');
		} else if (target.hp / target.maxhp < 0.4 && aiChance(battle, 1, 2, 'pursuit-below-40', { documentedPercent: 50 })) {
			addScore(entry, 8, 'pursuit-below-40');
		}
		if (aiIsFaster) addScore(entry, 3, 'pursuit-faster');
	}
	if (move.id === 'fellstinger' && entry.kills && ai.boosts.atk < 6) {
		const highRoll = entry.components.some(component =>
			component.rule === 'highest-damaging-move' && component.delta === 8);
		setScore(entry, aiIsFaster ? (highRoll ? 23 : 21) : (highRoll ? 17 : 15), 'fell-stinger-ko-total');
	}
	if (move.id === 'rollout') setScore(entry, 7, 'rollout-fixed-score');
	if (HAZARDS.has(move.id)) scoreHazard(battle, ai, target, move, entry);
	if (PROTECT_MOVES.has(move.id)) scoreProtect(battle, ai, target, entry);
	if (move.id === 'imprison') {
		const targetMoves = new Set(target.moveSlots.map(slot => slot.id));
		setScore(entry, ai.moveSlots.some(slot => targetMoves.has(slot.id)) ? 9 : -20, 'imprison-shared-move');
	}
	if (move.id === 'batonpass') {
		const hasBench = aliveCount(ai.side) > 1;
		if (!hasBench) setScore(entry, -20, 'baton-pass-last-pokemon');
		else if (ai.volatiles['substitute'] || Object.values(ai.boosts).some(boost => boost > 0)) {
			setScore(entry, 14, 'baton-pass-with-advantage');
		} else setScore(entry, 0, 'baton-pass-without-advantage');
	}
	if (move.id === 'tailwind') setScore(entry, aiIsFaster ? 5 : 9, 'tailwind-speed-check');
	if (move.id === 'trickroom') setScore(entry, aiIsFaster ? 5 : 10, 'trick-room-speed-check');
	if (move.id === 'fakeout') {
		const canFlinch = ai.activeTurns <= 1 && !target.hasAbility(['shielddust', 'innerfocus']);
		if (canFlinch) addScore(entry, 9, 'fake-out-first-turn');
		else setScore(entry, -20, 'fake-out-cannot-flinch');
	}
	if (move.id === 'finalgambit') {
		applyDocumentedBase(
			entry, move, aiIsFaster && ai.hp > target.hp ? 8 : aiIsFaster && threatened ? 7 : 6,
			'final-gambit'
		);
	}
	if (TERRAIN_MOVES.has(move.id)) setScore(entry, ai.hasItem('terrainextender') ? 9 : 8, `${move.id}-score`);
	if (SCREEN_MOVES.has(move.id)) scoreScreen(battle, ai, target, move, entry);
	if (move.id === 'substitute') {
		setScore(entry, 6, 'substitute-base');
		if (target.status === 'slp') addScore(entry, 2, 'substitute-target-asleep');
		if (target.volatiles['leechseed'] && aiIsFaster) addScore(entry, 2, 'substitute-target-seeded-and-slower');
		if (aiChance(battle, 1, 2, 'substitute-random-penalty', { documentedPercent: 50 })) {
			addScore(entry, -1, 'substitute-random-penalty');
		}
		if (playerMoveCategories(target).sound) addScore(entry, -8, 'substitute-target-has-sound-move');
		if (ai.hp * 2 <= ai.maxhp || target.hasAbility('infiltrator')) setScore(entry, -20, 'substitute-low-hp-or-infiltrator');
	}
	if (BOOM_MOVES.has(move.id)) {
		const hp = ai.hp / ai.maxhp;
		let bonus = 0;
		if (hp < 0.1) bonus = 10;
		else if (hp < 0.33) {
			bonus = aiChance(
				battle, 7, 10, 'boom-below-33', { documentedHighPercent: 70, approximate: true }
			) ? 8 : 0;
		} else if (hp < 0.66) {
			bonus = aiChance(battle, 1, 2, 'boom-below-66', { documentedHighPercent: 50 }) ? 7 : 0;
		} else {
			bonus = aiChance(
				battle, 1, 20, 'boom-high-hp', { documentedHighPercent: 5, approximate: true }
			) ? 7 : 0;
		}
		addScore(entry, bonus, 'boom-hp-score');
		if (
			!target.runImmunity(move.type, false) ||
			(aliveCount(ai.side) === 1 && aliveCount(target.side) > 1)
		) {
			setScore(entry, -20, 'boom-invalid-endgame');
		}
		if (aliveCount(ai.side) === 1 && aliveCount(target.side) === 1) addScore(entry, -1, 'boom-last-pokemon-each');
	}
	if (move.id === 'memento') {
		const hp = ai.hp / ai.maxhp;
		let score = 6;
		if (hp < 0.1) score = 16;
		else if (hp < 0.33) {
			score = aiChance(
				battle, 7, 10, 'memento-below-33', { documentedHighPercent: 70, approximate: true }
			) ? 14 : 6;
		} else if (hp < 0.66) {
			score = aiChance(battle, 1, 2, 'memento-below-66', { documentedHighPercent: 50 }) ? 13 : 6;
		} else {
			score = aiChance(
				battle, 1, 20, 'memento-high-hp', { documentedHighPercent: 5, approximate: true }
			) ? 13 : 6;
		}
		setScore(entry, aliveCount(ai.side) === 1 ? -20 : score, 'memento-hp-score');
	}

	if (PARALYSIS_MOVES.has(move.id)) {
		const quarterSpeedUseful = target.getStat('spe') > ai.getStat('spe') &&
			Math.floor(target.getStat('spe') / 4) < ai.getStat('spe');
		const synergy = ai.hasMove('hex') || usableMoves(ai).some(candidate =>
			candidate.secondaries?.some(secondary => secondary.volatileStatus === 'flinch')) ||
			!!target.volatiles['attract'] || !!target.volatiles['confusion'];
		applyDocumentedBase(entry, move, quarterSpeedUseful || synergy ? 8 : 7, 'paralysis-move');
		if (aiChance(battle, 1, 2, 'paralysis-random-penalty', { documentedPercent: 50 })) {
			addScore(entry, -1, 'paralysis-random-penalty');
		}
	}
	if (move.id === 'willowisp') {
		setScore(entry, 6, 'will-o-wisp-base');
		if (aiChance(battle, 3, 8, 'will-o-wisp-extra-checks', { documentedPercent: 37, approximate: true })) {
			if (playerMoveCategories(target).physical) addScore(entry, 1, 'will-o-wisp-physical-target');
			if (ai.hasMove('hex')) addScore(entry, 1, 'will-o-wisp-hex');
		}
	}
	if (move.id === 'trick' || move.id === 'switcheroo') {
		if (ai.hasItem(['toxicorb', 'flameorb', 'blacksludge'])) {
			setScore(entry, aiChance(battle, 1, 2, 'trick-harmful-orb', { documentedPercent: 50 }) ? 7 : 6, 'trick-harmful-orb');
		} else if (ai.hasItem(['ironball', 'laggingtail', 'stickybarb'])) {
			setScore(entry, 7, 'trick-harmful-item');
		} else {
			setScore(entry, 5, 'trick-default');
		}
	}
	if (SLEEP_MOVES.has(move.id)) {
		setScore(entry, 6, 'sleep-move-base');
		if (aiChance(battle, 1, 4, 'sleep-extra-checks', { documentedPercent: 25 }) && !target.status) {
			addScore(entry, 1, 'sleep-target-can-sleep');
			if ((ai.hasMove('dreameater') || ai.hasMove('nightmare')) && !target.hasMove('snore') && !target.hasMove('sleeptalk')) {
				addScore(entry, 1, 'sleep-dream-eater-or-nightmare');
			}
			if (ai.hasMove('hex')) addScore(entry, 1, 'sleep-hex');
		}
	}
	if (POISON_MOVES.has(move.id) && move.category === 'Status') {
		setScore(entry, 6, 'poison-move-base');
		if (aiChance(battle, 3, 8, 'poison-extra-checks', { documentedPercent: 38, approximate: true }) &&
			!entry.kills && !target.status && target.hp / target.maxhp > 0.2 &&
			(hasAnyMove(ai, ['hex', 'venomdrench', 'venoshock']) || ai.hasAbility('merciless')) &&
			!usableMoves(target).some(candidate => candidate.category !== 'Status')) {
			addScore(entry, 2, 'poison-synergy-vs-passive-target');
		}
	}
	if (
		ai.hasAbility('contrary') && ['overheat', 'leafstorm', 'superpower'].includes(move.id) &&
		!entry.highestDamage && !entry.kills
	) {
		setScore(entry, 6, 'contrary-damaging-move-as-setup');
		if (move.id === 'superpower') {
			const categories = playerMoveCategories(target);
			if (categories.physical && !categories.special) {
				if (aiChance(battle, 19, 20, 'contrary-defensive-setup-checks', {
					documentedPercent: 95, approximate: true,
				}) && isIncapacitated(target)) {
					addScore(entry, 2, 'contrary-defensive-setup-target-incapacitated');
				}
			} else if (isIncapacitated(target)) {
				addScore(entry, 3, 'contrary-offensive-setup-target-incapacitated');
			}
		} else if (isIncapacitated(target)) {
			addScore(entry, 3, 'contrary-special-setup-target-incapacitated');
		}
	}

	if (OFFENSIVE_SETUP.has(move.id) || DEFENSIVE_SETUP.has(move.id) || SPECIAL_OFFENSIVE_SETUP.has(move.id) ||
		SPEED_SETUP.has(move.id) || MIXED_SETUP.has(move.id)) {
		scoreSetup(battle, ai, target, move, entry);
	}
	if (move.id === 'shellsmash') {
		setScore(entry, 6, 'shell-smash-base');
		if (isIncapacitated(target)) addScore(entry, 3, 'shell-smash-target-incapacitated');
		addScore(entry, threatened ? -2 : 2, threatened ? 'shell-smash-koed-after-use' : 'shell-smash-survives');
		if (ai.boosts.atk >= 1 || ai.boosts.spa >= 6) setScore(entry, -20, 'shell-smash-already-boosted');
	}
	if (move.id === 'bellydrum') setScore(entry, isIncapacitated(target) ? 9 : threatened ? 4 : 8, 'belly-drum-survival');
	if (move.id === 'focusenergy' || move.id === 'laserfocus') {
		const critSynergy = ai.hasAbility(['superluck', 'sniper']) || ai.hasItem('scopelens') ||
			usableMoves(ai).some(candidate => !!candidate.critRatio);
		const alreadyActive = !!ai.volatiles[move.id];
		setScore(
			entry,
			alreadyActive || target.hasAbility(['shellarmor', 'battlearmor']) || threatened ?
				-20 : critSynergy ? 7 : 6,
			'focus-energy-or-laser-focus'
		);
	}
	if (move.id === 'meteorbeam') {
		if (ai.hasItem('powerherb')) applyDocumentedBase(entry, move, 9, 'meteor-beam-power-herb');
		else setScore(entry, -20, 'meteor-beam-without-power-herb');
	}
	if (move.id === 'destinybond') {
		setScore(entry, aiIsFaster && threatened ?
			(aiChance(battle, 13, 16, 'destiny-bond-fast', { documentedHighPercent: 81, approximate: true }) ? 7 : 6) :
			!aiIsFaster ? (aiChance(battle, 1, 2, 'destiny-bond-slow', { documentedPercent: 50 }) ? 6 : 5) : 6,
		'destiny-bond');
	}
	if (RECOVERY_MOVES.has(move.id) || SUN_RECOVERY_MOVES.has(move.id)) {
		const sun = battle.field.isWeather(['sunnyday', 'desolateland']);
		const fraction = SUN_RECOVERY_MOVES.has(move.id) && sun ? 2 / 3 : 1 / 2;
		setScore(entry, shouldRecover(battle, ai, target, fraction) ? 7 : 5, 'recovery-decision');
		if (ai.hp / ai.maxhp >= 0.85) setScore(entry, -6, 'recovery-at-or-above-85-percent');
	}
	if (move.id === 'rest') {
		const recover = shouldRecover(battle, ai, target, 1);
		const sleepPlan = ai.hasItem(['lumberry', 'chestoberry']) || hasAnyMove(ai, ['sleeptalk', 'snore']) ||
			ai.hasAbility(['shedskin', 'earlybird']) ||
			(ai.hasAbility('hydration') && battle.field.isWeather(['raindance', 'primordialsea']));
		setScore(entry, recover ? (sleepPlan ? 8 : 7) : 5, 'rest-decision');
	}
	if (move.id === 'taunt') {
		const trickRoomIncentive = target.hasMove('trickroom') && !battle.field.pseudoWeather['trickroom'];
		const auroraVeilIncentive = target.hasMove('defog') &&
			!!ai.side.sideConditions['auroraveil'] && aiIsFaster;
		setScore(entry, trickRoomIncentive || auroraVeilIncentive ? 9 : 5, 'taunt');
	}
	if (move.id === 'encore') {
		const encouraged = !!target.lastMoveUsed && target.lastMoveUsed.category === 'Status';
		setScore(entry, aiIsFaster && encouraged ? 7 : !aiIsFaster ?
			(aiChance(battle, 1, 2, 'encore-slower', { documentedPercent: 50 }) ? 6 : 5) : 5, 'encore');
	}
	if (move.id === 'magnetrise') {
		const groundedByDamagingMove = usableMoves(target).some(candidate =>
			candidate.type === 'Ground' && candidate.category !== 'Status');
		setScore(entry, aiIsFaster && groundedByDamagingMove ? 8 : 5, 'magnet-rise');
	}
	if (move.id === 'counter' || move.id === 'mirrorcoat') {
		setScore(entry, 6, `${move.id}-base`);
		const sturdy = ai.hp === ai.maxhp && (ai.hasAbility('sturdy') || ai.hasItem('focussash'));
		if (threatened && !sturdy) addScore(entry, -20, `${move.id}-koed`);
		const categories = playerMoveCategories(target);
		const relevantCategoryAbsent = move.id === 'counter' ? !categories.physical : !categories.special;
		if (relevantCategoryAbsent) setScore(entry, -20, `${move.id}-no-relevant-moves`);
		const correctOnly = move.id === 'counter' ?
			categories.physical && !categories.special : categories.special && !categories.physical;
		if (correctOnly && threatened && sturdy) addScore(entry, 2, `${move.id}-sturdy-or-sash`);
		else if (
			correctOnly && !threatened &&
			aiChance(battle, 4, 5, `${move.id}-split-bonus`, { documentedPercent: 80 })
		) {
			addScore(entry, 2, `${move.id}-split-bonus`);
		}
		if (aiIsFaster && aiChance(
			battle, 1, 4, `${move.id}-faster-penalty`, { documentedPercent: 25 }
		)) {
			addScore(entry, -1, `${move.id}-faster-penalty`);
		}
		if (categories.status && aiChance(
			battle, 1, 4, `${move.id}-status-penalty`, { documentedPercent: 25 }
		)) {
			addScore(entry, -1, `${move.id}-status-penalty`);
		}
	}
}

function switchScore(
	battle: Battle, candidate: Pokemon, target: Pokemon, slot: number
): RunBunAISwitchScore {
	const dealt = bestDamage(battle, candidate, target, { ignoreAttackerSkillLink: true, flatRolloutBasePower: true });
	const taken = bestDamage(battle, target, candidate, { flatRolloutBasePower: true });
	const faster = strictlyFaster(candidate, target);
	const dealtPercent = 100 * dealt / target.maxhp;
	const takenPercent = 100 * taken / candidate.maxhp;
	const ohkos = dealt >= target.hp;
	// A benched switch candidate is never "active", so hasAbility()/hasItem()
	// (gen >= 5: ignoringAbility()/ignoringItem() both short-circuit true for
	// !isActive) would always report false here regardless of its real
	// ability/item -- compare the raw fields directly instead.
	const candidateSturdyOrSash = candidate.ability === 'sturdy' ||
		(candidate.item === 'focussash' && candidate.hp === candidate.maxhp);
	const isOhkoed = taken >= candidate.hp && !candidateSturdyOrSash;
	let score = 0;
	let rule = 'default';

	if (candidate.species.id === 'ditto') {
		score = 2;
		rule = 'ditto-special-case';
	} else if (candidate.species.id === 'wynaut' || candidate.species.id === 'wobbuffet') {
		if (!faster && isOhkoed) {
			score = -1;
			rule = 'slower-and-ohkoed';
		} else {
			score = 2;
			rule = 'wynaut-wobbuffet-special-case';
		}
	} else if (faster && ohkos) {
		score = 5;
		rule = 'faster-and-ohkos';
	} else if (!faster && ohkos && !isOhkoed) {
		score = 4;
		rule = 'slower-ohkos-and-survives';
	} else if (faster && dealtPercent > takenPercent) {
		score = 3;
		rule = 'faster-and-wins-percent-damage';
	} else if (!faster && dealtPercent > takenPercent) {
		score = 2;
		rule = 'slower-and-wins-percent-damage';
	} else if (faster) {
		score = 1;
		rule = 'faster';
	} else if (isOhkoed) {
		score = -1;
		rule = 'slower-and-ohkoed';
	}

	return {
		choice: `switch ${slot + 1}`,
		slot: slot + 1,
		pokemon: candidate.species.name,
		score,
		faster,
		dealtPercent,
		takenPercent,
		ohkos,
		isOhkoed,
		rule,
	};
}

function switchCandidates(battle: Battle, side: Side, target: Pokemon) {
	const scores: RunBunAISwitchScore[] = [];
	for (let slot = 0; slot < side.pokemon.length; slot++) {
		const candidate = side.pokemon[slot];
		if (candidate.isActive || candidate.fainted || candidate.hp <= 0) continue;
		scores.push(switchScore(battle, candidate, target, slot));
	}
	return scores;
}

function estimatorSideTactics(battle: Battle, side: Side): EstimatorSideTactics {
	const active = side.active[0];
	const target = side.foe.active[0];
	if (!active || active.fainted || !target || target.fainted) {
		return { requestState: side.requestState, activeSpeed: 0, moves: [], switches: [] };
	}
	const moves: EstimatorTacticalMove[] = [];
	if (side.requestState === 'move') {
		for (const [index, request] of active.getMoveRequestData().moves.entries()) {
			if (request.disabled || request.pp === 0) continue;
			const move = battle.dex.moves.get(request.id);
			const estimate = move.category === 'Status' ? { damage: 0, kills: false } :
				calculateDamage(battle, active, target, move, true);
			const typeMultiplier = battle.dex.getImmunity(move.type, target) ?
				2 ** battle.dex.getEffectiveness(move, target) : 0;
			moves.push({
				choice: `move ${index + 1}`,
				move: move.id,
				damage: estimate.damage,
				kills: estimate.kills,
				typeMultiplier,
				priority: move.priority,
			});
		}
	}
	return {
		requestState: side.requestState,
		activeSpeed: active.getStat('spe'),
		moves,
		// Match the authoritative request: a definitely trapped active cannot
		// contribute switch candidates to estimator joint-action evaluation.
		switches: active.trapped ? [] : switchCandidates(battle, side, target),
	};
}

/** Deterministic, read-only combat facts for estimator state-action features. */
export function getEstimatorTactics(request: EstimatorTacticsRequest): EstimatorTacticsResult {
	const battle = Battle.fromJSON(request.state);
	battle.restart(() => {});
	try {
		if (battle.gameType !== 'singles') throw new Error(`Estimator tactics only supports singles battles`);
		return {
			p1: estimatorSideTactics(battle, battle.getSide('p1')),
			p2: estimatorSideTactics(battle, battle.getSide('p2')),
		};
	} finally {
		battle.destroy();
	}
}

function hardSwitchEligibility(battle: Battle, side: Side, target: Pokemon, scores: RunBunAISwitchScore[]) {
	let hasSeenFasterCandidate = false;
	for (const score of scores) {
		const candidate = side.pokemon[score.slot - 1];
		if (strictlyFaster(candidate, target)) hasSeenFasterCandidate = true;
		const damage = bestDamage(battle, target, candidate);
		// This deliberately reproduces the documented bug: after one faster
		// candidate, all later candidates are evaluated as if they were faster.
		score.eligibleForHardSwitch = hasSeenFasterCandidate ? damage < candidate.hp : damage * 2 < candidate.hp;
	}
}

function bestSwitch(scores: RunBunAISwitchScore[]) {
	let best: RunBunAISwitchScore | null = null;
	for (const score of scores) {
		if (!best || score.score > best.score) best = score;
	}
	return best;
}

function scoreMoves(battle: Battle, ai: Pokemon, target: Pokemon) {
	const requested = ai.getMoveRequestData().moves;
	const moves: Move[] = [];
	const scores: RunBunAIMoveScore[] = [];
	for (let slot = 0; slot < requested.length; slot++) {
		const request = requested[slot];
		if (request.disabled || request.pp === 0) continue;
		const move = battle.dex.moves.get(request.id);
		moves.push(move);
		scores.push({
			choice: `move ${slot + 1}`,
			slot: slot + 1,
			move: move.id,
			moveName: move.name,
			score: move.category === 'Status' ? 6 : 0,
			components: move.category === 'Status' ? [{
				rule: 'default-non-attacking-move', delta: 6, source: 'ai-document-1.07',
			}] : [],
		});
	}
	if (!scores.length) throw new Error(`${ai.fullname} has no usable move choice`);

	scoreGeneralDamage(battle, ai, target, scores, moves);
	for (let index = 0; index < scores.length; index++) {
		const entry = scores[index];
		const move = moves[index];
		const useless = moveWouldBeUseless(battle, ai, target, move, entry);
		if (useless) {
			setScore(entry, -20, 'useless-move-check', 'ai-document-1.07', useless);
			continue;
		}
		scoreSpecialMove(battle, ai, target, move, entry);
	}
	return scores;
}

function evaluateSingles(battle: Battle, side: Side): Evaluation {
	if (battle.gameType !== 'singles') throw new Error(`Run & Bun AI currently supports singles only`);
	const target = side.foe.active[0];
	if (!target || target.fainted) throw new Error(`The opposing active Pokemon is unavailable`);

	if (side.requestState === 'switch') {
		const switchScores = switchCandidates(battle, side, target);
		const selected = bestSwitch(switchScores);
		if (!selected) throw new Error(`${side.id} has no valid switch-in`);
		return { choice: selected.choice, action: 'switch', moveScores: [], switchScores };
	}
	if (side.requestState !== 'move') {
		throw new Error(`Run & Bun AI cannot answer request state ${side.requestState || '(none)'}`);
	}

	const ai = side.active[0];
	if (!ai || ai.fainted) throw new Error(`${side.id} has no active Pokemon able to move`);
	const moveScores = scoreMoves(battle, ai, target);
	const switchScores = switchCandidates(battle, side, target);
	if (
		moveScores.every(score => score.score <= -5) && ai.hp * 2 >= ai.maxhp &&
		!ai.trapped && !ai.maybeTrapped
	) {
		hardSwitchEligibility(battle, side, target, switchScores);
		const eligible = switchScores.filter(score => score.eligibleForHardSwitch);
		if (eligible.length && aiChance(battle, 1, 2, 'hard-switch', { documentedPercent: 50 })) {
			const selected = bestSwitch(eligible)!;
			return { choice: selected.choice, action: 'switch', moveScores, switchScores };
		}
	}

	const highest = Math.max(...moveScores.map(score => score.score));
	const choices = moveScores.filter(score => score.score === highest);
	const choice = choices.length === 1 ? choices[0].choice : battle.sample(
		choices.map(score => score.choice),
		{ kind: 'ai-score-tie', source: ai.fullname, target: target.fullname, candidates: choices.map(score => score.move) }
	);
	return { choice, action: 'move', moveScores, switchScores };
}

/** Evaluate one AI replay script against a serialized battle state. */
export function runRunBunSinglesAI(request: RunBunAIRequest): RunBunAIResult {
	const battle = Battle.fromJSON(request.state);
	battle.restart();
	const scriptedRNG = new RunBunAIScriptedRNG(
		battle.prng.getSeed(), request.decisions || [], battle.prng.startingSeed
	);
	battle.prng = scriptedRNG;
	try {
		const sideID = request.side || 'p2';
		const side = battle.sides.find(candidate => candidate.id === sideID);
		if (!side) throw new Error(`Battle has no side ${sideID}`);
		const evaluation = evaluateSingles(battle, side);
		if (scriptedRNG.remainingDecisions) {
			throw new Error(`${scriptedRNG.remainingDecisions} scripted AI decision(s) were not consumed`);
		}
		return {
			status: 'complete',
			choice: evaluation.choice,
			...(request.compact ? {} : evaluation),
			decisions: scriptedRNG.decisionTrace.slice(),
			...(request.compact ? {} : {
				events: scriptedRNG.events.slice(), assumptions: ASSUMPTIONS.slice(),
			}),
		};
	} catch (error) {
		if (error instanceof RNGBranchError) {
			return {
				status: 'branch', point: error.point, decisions: error.decisions,
				...(request.compact ? {} : { events: error.events }),
			};
		}
		throw error;
	} finally {
		battle.destroy();
	}
}

/** Enumerate every reachable trainer command in one simulator call. */
export function enumerateRunBunAIReachability(
	request: RunBunAIReachabilityRequest
): RunBunAIReachabilityResult {
	if (!Number.isInteger(request.maxExecutions) || request.maxExecutions <= 0) {
		throw new RangeError(`maxExecutions must be a positive integer`);
	}
	const pending: RNGDecision[][] = [[]];
	const choices = new Set<string>();
	let executions = 0;
	let branchPoints = 0;
	while (pending.length) {
		const decisions = pending.pop()!;
		executions++;
		if (executions > request.maxExecutions) {
			return {
				status: 'limit', choices: [], executions, branchPoints,
				reason: `AI expansion exceeded the ${request.maxExecutions} execution limit`,
			};
		}
		const result = runRunBunSinglesAI({
			state: JSON.parse(JSON.stringify(request.state)),
			side: request.side, decisions, compact: true,
		});
		if (result.status === 'branch') {
			branchPoints++;
			for (let index = result.point.options.length - 1; index >= 0; index--) {
				pending.push([...decisions, result.point.options[index]]);
			}
			continue;
		}
		choices.add(result.choice);
	}
	return {
		status: 'complete', choices: [...choices].sort(), executions, branchPoints,
	};
}

function gcd(left: bigint, right: bigint) {
	left = left < 0n ? -left : left;
	right = right < 0n ? -right : right;
	while (right) [left, right] = [right, left % right];
	return left || 1n;
}

function reduced(numerator: bigint, denominator: bigint) {
	const divisor = gcd(numerator, denominator);
	return { numerator: numerator / divisor, denominator: denominator / divisor };
}

/** Estimate trainer-command probabilities by repeatedly running the implemented AI. */
export function enumerateRunBunAIProbabilities(
	request: RunBunAIProbabilityRequest
): RunBunAIProbabilityResult {
	if (!Number.isInteger(request.maxExecutions) || request.maxExecutions <= 0) {
		throw new RangeError(`maxExecutions must be a positive integer`);
	}
	const counts = new Map<string, number>();
	for (let sample = 0; sample < request.maxExecutions; sample++) {
		const analysisState = JSON.parse(JSON.stringify(request.state));
		// AI scoring is read-only but some mechanics callbacks emit diagnostic
		// log lines. Treat the existing snapshot log as already sent so a long
		// real battle cannot trip Showdown's per-update loop guard during analysis.
		analysisState.sentLogPos = Array.isArray(analysisState.log) ? analysisState.log.length : 0;
		const battle = Battle.fromJSON(analysisState);
		battle.restart();
		try {
			const sideID = request.side || 'p2';
			const side = battle.sides.find(candidate => candidate.id === sideID);
			if (!side) throw new Error(`Battle has no side ${sideID}`);
			// Every clone starts from the same serialized PRNG state. Advancing it
			// by a deterministic sample offset produces reproducible independent
			// scoring paths without allowing one evaluation to contaminate another.
			for (let offset = 0; offset < sample; offset++) battle.prng.random(0x10000);
			const evaluation = evaluateSingles(battle, side);
			counts.set(evaluation.choice, (counts.get(evaluation.choice) || 0) + 1);
		} finally {
			battle.destroy();
		}
	}
	return {
		status: 'complete',
		choices: [...counts.entries()].sort(([left], [right]) => left.localeCompare(right)).map(
			([choice, count]) => {
				const probability = reduced(BigInt(count), BigInt(request.maxExecutions));
				return {
					choice,
					probability: {
						numerator: probability.numerator.toString(),
						denominator: probability.denominator.toString(),
					},
				};
			}
		),
		executions: request.maxExecutions,
		branchPoints: 0,
		method: 'implemented-ai-sampling',
	};
}
