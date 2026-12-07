/**
 * Controlled, explainable RNG execution for exhaustive battle-tree search.
 *
 * A normal PRNG chooses one outcome. ScriptedRNG consumes decisions supplied by
 * a caller and reports the next unresolved distribution. Every resolved call
 * is retained as a semantic, weighted event so grouping does not discard
 * probability or provenance.
 */

import { Battle } from './battle';
import { PRNG, type RNGEventContext, type PRNGSeed } from './prng';

export type RNGDecision = number | boolean;
export type RNGSerializableValue = string | number | boolean | null;

export interface RNGWeightedOutcome {
	/** Value supplied in a replay script. Samples use a representative array index. */
	decision: RNGDecision;
	/** Human-inspectable observable value produced by that decision. */
	value: RNGSerializableValue;
	/** Integer probability mass before normalization. */
	weight: number;
}

export interface RNGDistribution {
	type: 'bernoulli' | 'uniform-integer' | 'weighted-sample';
	outcomes: RNGWeightedOutcome[];
	totalWeight: number;
}

export interface RNGProbability {
	numerator: number;
	denominator: number;
}

export interface RNGTraceEvent {
	index: number;
	context: RNGEventContext;
	distribution: RNGDistribution;
	decision: RNGDecision;
	outcome: RNGSerializableValue;
	probability: RNGProbability;
	interpretation?: Record<string, string | number | boolean>;
}

export interface RNGBranchPoint {
	eventIndex: number;
	context: RNGEventContext;
	distribution: RNGDistribution;
	options: RNGDecision[];
}

export class RNGBranchError extends Error {
	readonly point: RNGBranchPoint;
	readonly decisions: RNGDecision[];
	readonly events: RNGTraceEvent[];

	constructor(point: RNGBranchPoint, decisions: RNGDecision[], events: RNGTraceEvent[]) {
		super(`RNG decision ${decisions.length} is required for ${point.context.kind}`);
		this.name = 'RNGBranchError';
		this.point = point;
		this.decisions = decisions;
		this.events = events;
	}
}

/** A PRNG whose observable results are supplied by a finite decision script. */
export class ScriptedRNG extends PRNG {
	static readonly MAX_BRANCH_OPTIONS = 1024;

	private readonly decisions: RNGDecision[];
	private decisionIndex = 0;
	readonly decisionTrace: RNGDecision[] = [];
	readonly events: RNGTraceEvent[] = [];

	constructor(seed: PRNGSeed, decisions: readonly RNGDecision[] = [], initialSeed?: PRNGSeed) {
		super(seed, initialSeed);
		this.decisions = decisions.slice();
	}

	get remainingDecisions() {
		return this.decisions.length - this.decisionIndex;
	}

	override clone(): ScriptedRNG {
		const clone = new ScriptedRNG(this.getSeed(), this.decisions, this.startingSeed);
		clone.decisionIndex = this.decisionIndex;
		clone.decisionTrace.push(...this.decisionTrace);
		clone.events.push(...this.events);
		return clone;
	}

	private context(context?: RNGEventContext): RNGEventContext {
		return context ? { ...context } : { kind: 'unclassified' };
	}

	private point(distribution: RNGDistribution, context?: RNGEventContext): RNGBranchPoint {
		return {
			eventIndex: this.events.length,
			context: this.context(context),
			distribution,
			options: distribution.outcomes.map(outcome => outcome.decision),
		};
	}

	private choose(point: RNGBranchPoint): RNGDecision {
		if (this.decisionIndex >= this.decisions.length) {
			throw new RNGBranchError(point, this.decisionTrace.slice(), this.events.slice());
		}

		const decision = this.decisions[this.decisionIndex++];
		if (!point.options.some(option => Object.is(option, decision))) {
			throw new RangeError(
				`Invalid scripted RNG decision ${JSON.stringify(decision)}; ` +
				`expected one of ${JSON.stringify(point.options)}`
			);
		}
		this.decisionTrace.push(decision);
		return decision;
	}

	private resolve(distribution: RNGDistribution, context?: RNGEventContext): RNGDecision {
		if (!distribution.outcomes.length || distribution.totalWeight <= 0) {
			throw new RangeError(`RNG distribution must contain positive probability mass`);
		}
		const point = this.point(distribution, context);
		const decision = distribution.outcomes.length === 1 ?
			distribution.outcomes[0].decision : this.choose(point);
		const selected = distribution.outcomes.find(outcome => Object.is(outcome.decision, decision))!;
		const event: RNGTraceEvent = {
			index: this.events.length,
			context: point.context,
			distribution,
			decision,
			outcome: selected.value,
			probability: { numerator: selected.weight, denominator: distribution.totalWeight },
		};
		if (point.context.kind.endsWith('damage-roll') && typeof selected.value === 'number') {
			event.interpretation = { damagePercentage: 100 - selected.value };
		}
		this.events.push(event);
		return decision;
	}

	private integerDistribution(from: number, to: number): RNGDistribution {
		const size = to - from;
		if (size <= 0) throw new RangeError(`Invalid scripted RNG range [${from}, ${to})`);
		if (size > ScriptedRNG.MAX_BRANCH_OPTIONS) {
			throw new RangeError(
				`Scripted RNG range [${from}, ${to}) has ${size} outcomes; ` +
				`the limit is ${ScriptedRNG.MAX_BRANCH_OPTIONS}`
			);
		}
		return {
			type: 'uniform-integer',
			outcomes: Array.from({ length: size }, (_, index) => ({
				decision: from + index, value: from + index, weight: 1,
			})),
			totalWeight: size,
		};
	}

	override random(from?: number, to?: number, context?: RNGEventContext): number {
		// Completed snapshots retain the same underlying PRNG frame count as an
		// ordinary Showdown simulation, even though its value is overridden.
		super.random(from, to, context);

		if (from === undefined) {
			throw new RangeError(`Scripted RNG cannot exhaustively enumerate random() over 2^32 values`);
		}

		from = Math.floor(from);
		let lower = 0;
		let upper = from;
		if (to) {
			lower = from;
			upper = Math.floor(to);
		}
		return this.resolve(this.integerDistribution(lower, upper), context) as number;
	}

	override randomChance(
		numerator: number, denominator: number, context?: RNGEventContext
	): boolean {
		if (!Number.isInteger(numerator) || numerator < 0) {
			throw new RangeError(`numerator must be a non-negative integer`);
		}
		if (!Number.isInteger(denominator) || denominator <= 0) {
			throw new RangeError(`denominator must be a positive integer`);
		}

		// Match PRNG#randomChance's one-frame advance without routing through
		// ScriptedRNG#random, because only the observable booleans are branches.
		super.random(denominator, undefined, context);
		const outcomes: RNGWeightedOutcome[] = [];
		if (numerator < denominator) {
			outcomes.push({ decision: false, value: false, weight: denominator - numerator });
		}
		if (numerator > 0) {
			outcomes.push({ decision: true, value: true, weight: Math.min(numerator, denominator) });
		}
		return this.resolve({ type: 'bernoulli', outcomes, totalWeight: denominator }, context) as boolean;
	}

	private sampleValue(value: unknown, index: number): RNGSerializableValue {
		if (value === null || ['string', 'number', 'boolean'].includes(typeof value)) {
			return value as RNGSerializableValue;
		}
		if (typeof value === 'object') {
			const object = value as AnyObject;
			for (const key of ['fullname', 'id', 'name']) {
				if (typeof object[key] === 'string' && object[key]) return object[key];
			}
		}
		return `sample-index:${index}`;
	}

	override sample<T>(items: readonly T[], context?: RNGEventContext): T {
		if (!items.length) throw new RangeError(`Cannot sample an empty array`);

		// A normal sample consumes one frame. Repeated values are grouped into a
		// weighted outcome instead of being discarded as duplicate branches.
		super.random(items.length, undefined, context);
		const groups: { index: number, weight: number }[] = [];
		for (let index = 0; index < items.length; index++) {
			if (!Object.prototype.hasOwnProperty.call(items, index)) {
				throw new RangeError(`Cannot sample a sparse array`);
			}
			const group = groups.find(existing => Object.is(items[existing.index], items[index]));
			if (group) {
				group.weight++;
			} else {
				groups.push({ index, weight: 1 });
			}
		}
		const distribution: RNGDistribution = {
			type: 'weighted-sample',
			outcomes: groups.map(group => ({
				decision: group.index,
				value: this.sampleValue(items[group.index], group.index),
				weight: group.weight,
			})),
			totalWeight: items.length,
		};
		const index = this.resolve(distribution, context) as number;
		return items[index];
	}
}

export interface RNGBranchRequest {
	state: AnyObject;
	choices: Partial<Record<SideID, string>>;
	decisions?: RNGDecision[];
	compact?: boolean;
}

export type RNGBranchResult = {
	status: 'branch',
	point: RNGBranchPoint,
	decisions: RNGDecision[],
	events?: RNGTraceEvent[],
} | {
	status: 'complete',
	state: AnyObject,
	decisions: RNGDecision[],
	events?: RNGTraceEvent[],
	requestState: string,
	ended: boolean,
};

export interface RNGReachabilityRequest {
	state: AnyObject;
	choices: Partial<Record<SideID, string>>;
	maxExecutions: number;
}

export interface RNGReachabilityResult {
	status: 'complete' | 'limit';
	states: AnyObject[];
	executions: number;
	branchPoints: number;
	reason?: string;
}

export interface RNGRepresentativeRequest {
	state: AnyObject;
	choices: Partial<Record<SideID, string>>;
	maxExecutions: number;
}

export interface RNGRepresentativeResult {
	status: 'complete' | 'limit';
	state?: AnyObject;
	decisions: RNGDecision[];
	executions: number;
	requestState?: string;
	ended?: boolean;
	pathProbability?: { numerator: string, denominator: string };
	reason?: string;
}

/** Execute one set of player choices from a snapshot under a scripted RNG. */
export function runRNGBranch(request: RNGBranchRequest): RNGBranchResult {
	const battle = Battle.fromJSON(request.state);
	// commitChoices() auto-flushes the log past 500 entries via sendUpdates(),
	// which calls this.send(...) -- restart() with no argument leaves send
	// undefined (unlike the constructor's safe no-op default), crashing any
	// branch replay whose log grows past that threshold. Explicit no-op
	// matches legal-actions.ts/runbun-ai.ts's equivalent detached-battle calls.
	battle.restart(() => {});
	const scriptedRNG = new ScriptedRNG(
		battle.prng.getSeed(), request.decisions || [], battle.prng.startingSeed
	);
	battle.prng = scriptedRNG;

	try {
		for (const side of battle.sides) {
			if (side.requestState && !request.choices[side.id]) {
				throw new Error(`Missing choice for ${side.id}`);
			}
		}
		for (const side of battle.sides) {
			const choice = request.choices[side.id];
			if (choice && !battle.choose(side.id, choice)) {
				throw new Error(`Invalid choice for ${side.id}: ${choice}`);
			}
		}
		if (scriptedRNG.remainingDecisions) {
			throw new Error(`${scriptedRNG.remainingDecisions} scripted RNG decision(s) were not consumed`);
		}

		return {
			status: 'complete',
			state: battle.toJSON(),
			decisions: scriptedRNG.decisionTrace.slice(),
			...(request.compact ? {} : { events: scriptedRNG.events.slice() }),
			requestState: battle.requestState,
			ended: battle.ended,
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

function representativeGCD(left: bigint, right: bigint) {
	while (right) [left, right] = [right, left % right];
	return left || 1n;
}

/** Follow the modal mechanics path for one joint command in one request. */
export function runRepresentativeRNG(request: RNGRepresentativeRequest): RNGRepresentativeResult {
	if (!Number.isInteger(request.maxExecutions) || request.maxExecutions <= 0) {
		throw new RangeError(`maxExecutions must be a positive integer`);
	}
	const decisions: RNGDecision[] = [];
	let numerator = 1n;
	let denominator = 1n;
	for (let execution = 1; execution <= request.maxExecutions; execution++) {
		const result = runRNGBranch({
			state: request.state, choices: request.choices, decisions, compact: true,
		});
		if (result.status === 'branch') {
			let selected = result.point.distribution.outcomes[0];
			for (const outcome of result.point.distribution.outcomes.slice(1)) {
				if (outcome.weight > selected.weight) selected = outcome;
			}
			decisions.push(selected.decision);
			numerator *= BigInt(selected.weight);
			denominator *= BigInt(result.point.distribution.totalWeight);
			const divisor = representativeGCD(numerator, denominator);
			numerator /= divisor;
			denominator /= divisor;
			continue;
		}
		return {
			status: 'complete',
			state: result.state,
			decisions: result.decisions,
			executions: execution,
			requestState: result.requestState,
			ended: result.ended,
			pathProbability: {
				numerator: numerator.toString(), denominator: denominator.toString(),
			},
		};
	}
	return {
		status: 'limit', decisions, executions: request.maxExecutions,
		reason: `Representative RNG path exceeded the ${request.maxExecutions} execution limit`,
	};
}

/** Enumerate a complete unweighted mechanics frontier in one simulator call. */
export function enumerateRNGReachability(request: RNGReachabilityRequest): RNGReachabilityResult {
	if (!Number.isInteger(request.maxExecutions) || request.maxExecutions <= 0) {
		throw new RangeError(`maxExecutions must be a positive integer`);
	}
	const pending: RNGDecision[][] = [[]];
	const states = new Map<string, AnyObject>();
	let executions = 0;
	let branchPoints = 0;
	const ignored = new Set([
		'inputLog', 'lastMoveLine', 'log', 'messageLog', 'prng', 'prngSeed',
		'sentEnd', 'sentLogPos', 'sentRequests',
	]);
	while (pending.length) {
		const decisions = pending.pop()!;
		executions++;
		if (executions > request.maxExecutions) {
			return {
				status: 'limit', states: [], executions, branchPoints,
				reason: `RNG expansion exceeded the ${request.maxExecutions} execution limit`,
			};
		}
		const result = runRNGBranch({
			state: JSON.parse(JSON.stringify(request.state)),
			choices: request.choices, decisions, compact: true,
		});
		if (result.status === 'branch') {
			branchPoints++;
			for (let index = result.point.options.length - 1; index >= 0; index--) {
				pending.push([...decisions, result.point.options[index]]);
			}
			continue;
		}
		const mechanical: AnyObject = {};
		for (const key of Object.keys(result.state).sort()) {
			if (!ignored.has(key)) mechanical[key] = result.state[key];
		}
		const stateKey = JSON.stringify(mechanical);
		if (!states.has(stateKey)) states.set(stateKey, result.state);
	}
	return {
		status: 'complete', states: [...states.values()], executions, branchPoints,
	};
}
