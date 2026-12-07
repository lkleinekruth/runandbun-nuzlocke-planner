/**
 * Simulator
 * Pokemon Showdown - http://pokemonshowdown.com/
 *
 * Here's where all the simulator APIs get exported for general use.
 * `require('pokemon-showdown')` imports from here.
 *
 * @license MIT
 */

// battle simulation

export { Battle } from './battle';
export { BattleStream, getPlayerStreams } from './battle-stream';
export { Pokemon } from './pokemon';
export { PRNG } from './prng';
export { ScriptedRNG, RNGBranchError, enumerateRNGReachability, runRNGBranch } from './rng-branches';
export type {
	RNGBranchPoint, RNGBranchRequest, RNGBranchResult, RNGDecision, RNGDistribution,
	RNGProbability, RNGReachabilityRequest, RNGReachabilityResult, RNGTraceEvent, RNGWeightedOutcome,
} from './rng-branches';
export type { RNGEventContext } from './prng';
export { enumerateRunBunAIReachability, runRunBunSinglesAI } from './runbun-ai';
export type {
	RunBunAIReachabilityRequest, RunBunAIReachabilityResult,
	RunBunAIRequest, RunBunAIResult, RunBunAIMoveScore, RunBunAIScoreComponent,
	RunBunAIScoreSource, RunBunAISwitchScore,
} from './runbun-ai';
export { getSolverState } from './legal-actions';
export type { SolverActionKind, SolverLegalAction, SolverStateRequest, SolverStateResult } from './legal-actions';
export { Side } from './side';

// dex API

export { Dex, toID } from './dex';

// teams API

export { Teams } from './teams';
export { TeamValidator } from './team-validator';

// misc libraries

export * from '../lib';
