/**
 * Battle Stream
 * Pokemon Showdown - http://pokemonshowdown.com/
 *
 * Supports interacting with a PS battle in Stream format.
 *
 * This format is VERY NOT FINALIZED, please do not use it directly yet.
 *
 * @license MIT
 */

import { Streams, Utils } from '../lib';
import { Teams } from './teams';
import { Battle, extractChannelMessages } from './battle';
import {
	enumerateRNGReachability, runRepresentativeRNG, runRNGBranch,
	type RNGBranchRequest, type RNGReachabilityRequest, type RNGRepresentativeRequest,
} from './rng-branches';
import {
	enumerateRunBunAIProbabilities, enumerateRunBunAIReachability, getEstimatorTactics, runRunBunSinglesAI,
	type EstimatorTacticsRequest, type RunBunAIProbabilityRequest,
	type RunBunAIReachabilityRequest, type RunBunAIRequest,
} from './runbun-ai';
import { getSolverState, type SolverStateRequest } from './legal-actions';
import type { ChoiceRequest } from './side';

interface GauntletPokemonCarryover {
	species: string;
	hp: number;
	maxhp: number;
	status: string;
	item: string;
	moves: { id: string, pp: number }[];
}

interface GauntletCarryoverRequest {
	side: SideID;
	pokemon: GauntletPokemonCarryover[];
}

export class BattleStream extends Streams.ObjectReadWriteStream<string> {
	debug: boolean;
	noCatch: boolean;
	replay: boolean | 'spectator';
	keepAlive: boolean;
	battle: Battle | null;

	constructor(options: {
		debug?: boolean, noCatch?: boolean, keepAlive?: boolean, replay?: boolean | 'spectator',
	} = {}) {
		super();
		this.debug = !!options.debug;
		this.noCatch = !!options.noCatch;
		this.replay = options.replay || false;
		this.keepAlive = !!options.keepAlive;
		this.battle = null;
	}

	override _write(chunk: string) {
		if (this.noCatch) {
			this._writeLines(chunk);
		} else {
			try {
				this._writeLines(chunk);
			} catch (err: any) {
				this.pushError(err, true);
				return;
			}
		}
		if (this.battle) this.battle.sendUpdates();
	}

	_writeLines(chunk: string) {
		for (const line of chunk.split('\n')) {
			if (line.startsWith('>')) {
				const [type, message] = Utils.splitFirst(line.slice(1), ' ');
				this._writeLine(type, message);
			}
		}
	}

	pushMessage(type: string, data: string) {
		if (this.replay) {
			if (type === 'update') {
				if (this.replay === 'spectator') {
					const channelMessages = extractChannelMessages(data, [0]);
					this.push(channelMessages[0].join('\n'));
				} else {
					const channelMessages = extractChannelMessages(data, [-1]);
					this.push(channelMessages[-1].join('\n'));
				}
			}
			return;
		}
		this.push(`${type}\n${data}`);
	}

	private battleSend = (type: string, data: string | string[]) => {
		if (Array.isArray(data)) data = data.join("\n");
		this.pushMessage(type, data);
		if (type === 'end' && !this.keepAlive) this.pushEnd();
	};

	_writeLine(type: string, message: string) {
		switch (type) {
		case 'start':
			const options = JSON.parse(message);
			options.send = this.battleSend;
			if (this.debug) options.debug = true;
			this.battle = new Battle(options);
			break;
		case 'player':
			const [slot, optionsText] = Utils.splitFirst(message, ' ');
			this.battle!.setPlayer(slot as SideID, JSON.parse(optionsText));
			break;
		case 'gauntletcarryover': {
			const request = JSON.parse(message) as GauntletCarryoverRequest;
			this.applyGauntletCarryover(request);
			this.battle!.inputLog.push(`>gauntletcarryover ${message}`);
			break;
		}
		case 'p1':
		case 'p2':
		case 'p3':
		case 'p4':
			if (message === 'undo') {
				this.battle!.undoChoice(type);
			} else {
				this.battle!.choose(type, message);
			}
			break;
		case 'forcewin':
		case 'forcetie':
			this.battle!.win(type === 'forcewin' ? message as SideID : null);
			if (message) {
				this.battle!.inputLog.push(`>forcewin ${message}`);
			} else {
				this.battle!.inputLog.push(`>forcetie`);
			}
			break;
		case 'forcelose':
			this.battle!.lose(message as SideID);
			this.battle!.inputLog.push(`>forcelose ${message}`);
			break;
		case 'reseed':
			this.battle!.resetRNG(message as PRNGSeed);
			// could go inside resetRNG, but this makes using it in `eval` slightly less buggy
			this.battle!.inputLog.push(`>reseed ${this.battle!.prng.getSeed()}`);
			break;
		case 'tiebreak':
			this.battle!.tiebreak();
			break;
		case 'chat-inputlogonly':
			this.battle!.inputLog.push(`>chat ${message}`);
			break;
		case 'chat':
			this.battle!.inputLog.push(`>chat ${message}`);
			this.battle!.add('chat', `${message}`);
			break;
		case 'eval':
			const battle = this.battle!;

			// n.b. this will usually but not always work - if you eval code that also affects the inputLog,
			// replaying the inputlog would double-play the change.
			battle.inputLog.push(`>${type} ${message}`);

			message = message.replace(/\f/g, '\n');
			battle.add('', '>>> ' + message.replace(/\n/g, '\n||'));
			try {
				/* eslint-disable no-eval, @typescript-eslint/no-unused-vars */
				const p1 = battle.sides[0];
				const p2 = battle.sides[1];
				const p3 = battle.sides[2];
				const p4 = battle.sides[3];
				const p1active = p1?.active[0];
				const p2active = p2?.active[0];
				const p3active = p3?.active[0];
				const p4active = p4?.active[0];
				const toID = battle.toID;
				const player = (input: string) => {
					input = toID(input);
					if (/^p[1-9]$/.test(input)) return battle.sides[parseInt(input.slice(1)) - 1];
					if (/^[1-9]$/.test(input)) return battle.sides[parseInt(input) - 1];
					for (const side of battle.sides) {
						if (toID(side.name) === input) return side;
					}
					return null;
				};
				const pokemon = (side: string | Side, input: string) => {
					if (typeof side === 'string') side = player(side)!;

					input = toID(input);
					if (/^[1-9]$/.test(input)) return side.pokemon[parseInt(input) - 1];
					return side.pokemon.find(p => p.baseSpecies.id === input || p.species.id === input);
				};
				let result = eval(message);
				/* eslint-enable no-eval, @typescript-eslint/no-unused-vars */

				if (result?.then) {
					result.then((unwrappedResult: any) => {
						unwrappedResult = Utils.visualize(unwrappedResult);
						battle.add('', 'Promise -> ' + unwrappedResult);
						battle.sendUpdates();
					}, (error: Error) => {
						battle.add('', '<<< error: ' + error.message);
						battle.sendUpdates();
					});
				} else {
					result = Utils.visualize(result);
					result = result.replace(/\n/g, '\n||');
					battle.add('', '<<< ' + result);
				}
			} catch (e: any) {
				battle.add('', '<<< error: ' + e.message);
			}
			break;
		case 'editbattle':
			try {
				this.editbattle(message);
				this.battle!.inputLog.push(`>editbattle ${message}`);
			} catch (e: any) {
				this.battle!.add('', '<<< error: ' + e.message);
			}
			break;
		case 'requestlog':
			this.push(`requesteddata\n${this.battle!.inputLog.join('\n')}`);
			break;
		case 'requestexport':
			this.push(`requesteddata\n${this.battle!.prngSeed}\n${this.battle!.inputLog.join('\n')}`);
			break;
		case 'requeststate':
			this.push(`requestedstate\n${JSON.stringify(this.battle!.toJSON())}`);
			break;
		case 'restorestate': {
			const restored = Battle.fromJSON(message);
			restored.restart(this.battleSend);
			this.battle?.destroy();
			this.battle = restored;
			this.push(`staterestored\n${JSON.stringify({
				turn: restored.turn, requestState: restored.requestState, ended: restored.ended,
			})}`);
			break;
		}
		case 'rngbranch': {
			const request = JSON.parse(message) as RNGBranchRequest;
			this.push(`rngbranch\n${JSON.stringify(runRNGBranch(request))}`);
			break;
		}
		case 'rngreachability': {
			const request = JSON.parse(message) as RNGReachabilityRequest;
			this.push(`rngreachability\n${JSON.stringify(enumerateRNGReachability(request))}`);
			break;
		}
		case 'rngrepresentative': {
			const request = JSON.parse(message) as RNGRepresentativeRequest;
			this.push(`rngrepresentative\n${JSON.stringify(runRepresentativeRNG(request))}`);
			break;
		}
		case 'runbunai': {
			const request = JSON.parse(message) as RunBunAIRequest;
			this.push(`runbunai\n${JSON.stringify(runRunBunSinglesAI(request))}`);
			break;
		}
		case 'estimatortactics': {
			const request = JSON.parse(message) as EstimatorTacticsRequest;
			this.push(`estimatortactics\n${JSON.stringify(getEstimatorTactics(request))}`);
			break;
		}
		case 'aireachability': {
			const request = JSON.parse(message) as RunBunAIReachabilityRequest;
			this.push(`aireachability\n${JSON.stringify(enumerateRunBunAIReachability(request))}`);
			break;
		}
		case 'aidistribution': {
			const request = JSON.parse(message) as RunBunAIProbabilityRequest;
			this.push(`aidistribution\n${JSON.stringify(enumerateRunBunAIProbabilities(request))}`);
			break;
		}
		case 'solverstate': {
			const request = JSON.parse(message) as SolverStateRequest;
			this.push(`solverstate\n${JSON.stringify(getSolverState(request))}`);
			break;
		}
		case 'requestteam':
			message = message.trim();
			const slotNum = parseInt(message.slice(1)) - 1;
			if (isNaN(slotNum) || slotNum < 0) {
				throw new Error(`Team requested for slot ${message}, but that slot does not exist.`);
			}
			const side = this.battle!.sides[slotNum];
			const team = Teams.pack(side.team);
			this.push(`requesteddata\n${team}`);
			break;
		case 'show-openteamsheets':
			this.battle!.showOpenTeamSheets();
			break;
		case 'version':
		case 'version-origin':
			break;
		default:
			throw new Error(`Unrecognized command ">${type} ${message}"`);
		}
	}

	applyGauntletCarryover(request: GauntletCarryoverRequest) {
		const battle = this.battle;
		if (!battle) throw new Error(`A battle must exist before applying gauntlet carryover`);
		if (battle.started) throw new Error(`Gauntlet carryover must be applied before the battle starts`);
		const sideIndex = parseInt(request.side.slice(1)) - 1;
		const side = battle.sides[sideIndex];
		if (!side) throw new Error(`Player ${request.side} must join before gauntlet carryover is applied`);
		if (request.pokemon.length !== side.pokemon.length) {
			throw new Error(
				`Gauntlet carryover has ${request.pokemon.length} Pokemon, but ${request.side} has ${side.pokemon.length}`
			);
		}

		const persistentStatuses = new Set(['', 'brn', 'frz', 'par', 'psn', 'slp', 'tox']);
		for (const [index, saved] of request.pokemon.entries()) {
			const pokemon = side.pokemon[index];
			const expectedSpecies = battle.toID(pokemon.set.species || pokemon.name);
			if (battle.toID(saved.species) !== expectedSpecies) {
				throw new Error(
					`Gauntlet slot ${index + 1} is ${saved.species}, but the unchanged team has ${pokemon.set.species}`
				);
			}
			if (!Number.isInteger(saved.hp) || saved.hp < 0 || saved.hp > pokemon.maxhp) {
				throw new Error(`Invalid carried HP ${saved.hp} for ${pokemon.name}`);
			}
			if (saved.maxhp !== pokemon.maxhp) {
				throw new Error(
					`Carried max HP ${saved.maxhp} does not match ${pokemon.name}'s unchanged set (${pokemon.maxhp})`
				);
			}
			const status = battle.toID(saved.status);
			if (!persistentStatuses.has(status)) {
				throw new Error(`Invalid persistent status ${saved.status} for ${pokemon.name}`);
			}
			if (saved.moves.length !== pokemon.baseMoveSlots.length) {
				throw new Error(`Carried move count does not match ${pokemon.name}'s unchanged moveset`);
			}

			pokemon.hp = saved.hp;
			pokemon.fainted = saved.hp === 0;
			pokemon.faintQueued = false;
			pokemon.status = status;
			pokemon.statusState = battle.initEffectState({ id: status, target: pokemon });
			pokemon.item = battle.toID(saved.item);
			pokemon.itemState = battle.initEffectState({ id: pokemon.item, target: pokemon });
			pokemon.lastItem = '';
			pokemon.itemKnockedOff = false;
			pokemon.ateBerry = false;
			for (const [moveIndex, savedMove] of saved.moves.entries()) {
				const moveSlot = pokemon.baseMoveSlots[moveIndex];
				if (battle.toID(savedMove.id) !== moveSlot.id) {
					throw new Error(
						`Carried move ${savedMove.id} does not match ${pokemon.name}'s slot ${moveIndex + 1} (${moveSlot.id})`
					);
				}
				if (!Number.isInteger(savedMove.pp) || savedMove.pp < 0 || savedMove.pp > moveSlot.maxpp) {
					throw new Error(`Invalid carried PP ${savedMove.pp} for ${pokemon.name}'s ${moveSlot.move}`);
				}
				moveSlot.pp = savedMove.pp;
			}
		}
		side.pokemonLeft = side.pokemon.filter(pokemon => !pokemon.fainted).length;
		side.totalFainted = side.pokemon.length - side.pokemonLeft;
		side.gauntletCarryover = true;
		// Initial requests are assembled before the start action runs. Put the
		// first usable members into the active positions now so those requests do
		// not briefly advertise a carried fainted lead as active. `side.team`
		// retains the submitted order and State serialization records the swap.
		for (let position = 0; position < side.active.length; position++) {
			if (!side.pokemon[position].fainted) continue;
			const healthyIndex = side.pokemon.findIndex((pokemon, index) => {
				return index >= side.active.length && !pokemon.fainted;
			});
			if (healthyIndex < 0) break;
			const fainted = side.pokemon[position];
			const healthy = side.pokemon[healthyIndex];
			side.pokemon[position] = healthy;
			side.pokemon[healthyIndex] = fainted;
			healthy.position = position;
			fainted.position = healthyIndex;
		}
	}

	editbattle(target: string) {
		const battle = this.battle!;
		const toID = battle.toID;
		const getPlayer = (originalInput: string) => {
			const input = toID(originalInput);
			if (/^p[1-9]$/.test(input)) return battle.sides[parseInt(input.slice(1)) - 1];
			if (/^[1-9]$/.test(input)) return battle.sides[parseInt(input) - 1];
			for (const side of battle.sides) {
				if (toID(side.name) === input) return side;
			}
			throw new Error(`Player "${originalInput}" not found`);
		};
		const getPokemon = (side: string | Side, input: string) => {
			if (typeof side === 'string') side = getPlayer(side)!;

			input = toID(input);
			let out = null;
			if (/^[1-9]$/.test(input)) out = side.pokemon[parseInt(input) - 1];
			else out = side.pokemon.find(p => p.baseSpecies.id === input || p.species.id === input);
			if (!out) throw new Error(`Pokemon "${side.name} ${input}" not found`);
			return out;
		};
		const requireInt = (input: string) => {
			const num = Number(input);
			if (!Number.isInteger(num)) throw new Error(`"${input}" is not an integer`);
			return num;
		};

		let user = null;
		if (target.startsWith('user:')) {
			[user, target] = Utils.splitFirst(target.slice(5), ',');
			target = target.trim();
		}
		battle.add('html', Utils.html`<div class="message-warning">${user ? `[${user}] ` : ''}<strong>/editbattle</strong> ${target}</div>`);

		let cmd;
		[cmd, target] = Utils.splitFirst(target, ' ');
		if (cmd.endsWith(',')) cmd = cmd.slice(0, -1);
		const targets = target.split(',');
		if (targets.length === 1 && targets[0] === '') targets.pop();
		switch (cmd) {
		case 'hp':
		case 'h': {
			if (targets.length !== 3) {
				battle.add("||<<< Error: Format should be: hp PLAYER, POKEMON, HP");
				return;
			}
			const [player, pokemon, hp] = targets;
			const p = getPokemon(toID(player), toID(pokemon));
			p.sethp(requireInt(hp));
			if (p.isActive) battle.add('-damage', p, p.getHealth);
			break;
		}
		case 'status':
		case 's': {
			if (targets.length !== 3) {
				battle.add("||<<< Error: Format should be: status PLAYER, POKEMON, STATUS");
				return;
			}
			const [player, pokemon, status] = targets.map(toID);
			const pl = getPlayer(player);
			const p = getPokemon(player, pokemon);
			p.setStatus(toID(status));
			if (!p.isActive) {
				battle.add('', 'please ignore the above');
				battle.add('-status', pl.active[0], pl.active[0].status, '[silent]');
			}
			break;
		}
		case 'pp': {
			if (targets.length !== 4) {
				battle.add("||<<< Error: Format should be: pp PLAYER, POKEMON, MOVE, PP");
				return;
			}
			const [player, pokemon, move, pp] = targets;
			const p = getPokemon(player, pokemon);
			const moveData = p.getMoveData(toID(move)) || p.moveSlots[parseInt(move) - 1];
			if (!moveData) {
				battle.add(`||<<< Error: Move "${move}" not found for Pokemon "${player} ${pokemon}"`);
				return;
			}
			moveData.pp = requireInt(pp);
			break;
		}
		case 'boost':
		case 'b': {
			if (targets.length !== 4) {
				battle.add("||<<< Error: Format should be: boost PLAYER, POKEMON, STAT, VALUE");
				return;
			}
			const [player, pokemon, stat, boostLevel] = targets;
			const p = getPokemon(player, pokemon);
			const statID = toID(stat) as BoostID;
			if (!['atk', 'def', 'spa', 'spd', 'spe', 'accuracy', 'evasion'].includes(statID)) {
				battle.add(`||<<< Error: Invalid boost "${stat}:${boostLevel}"`);
				return;
			}
			battle.boost({ [statID]: requireInt(boostLevel) }, p);
			break;
		}
		case 'volatile':
		case 'v': {
			if (targets.length !== 3) {
				battle.add("||<<< Error: Format should be: volatile PLAYER, POKEMON, VOLATILE");
				return;
			}
			const [player, pokemon, volatile] = targets;
			const p = getPokemon(player, pokemon);
			p.addVolatile(toID(volatile));
			break;
		}
		case 'sidecondition':
		case 'sc': {
			if (targets.length !== 2) {
				battle.add("||<<< Error: Format should be: sidecondition PLAYER, SIDECONDITION");
				return;
			}
			const [player, sideCondition] = targets;
			const side = getPlayer(player);
			side.addSideCondition(toID(sideCondition), 'debug');
			break;
		}
		case 'fieldcondition': case 'pseudoweather':
		case 'fc': {
			if (targets.length !== 1) {
				battle.add("||<<< Error: Format should be: fieldcondition FIELD, PSEUDOWEATHER");
				return;
			}
			const [pseudoWeather] = targets;
			battle.field.addPseudoWeather(toID(pseudoWeather), 'debug');
			break;
		}
		case 'weather':
		case 'w': {
			if (targets.length !== 1) {
				battle.add("||<<< Error: Format should be: weather FIELD, WEATHER");
				return;
			}
			const [weather] = targets;
			battle.field.setWeather(toID(weather), 'debug');
			break;
		}
		case 'terrain':
		case 't': {
			if (targets.length !== 1) {
				battle.add("||<<< Error: Format should be: terrain FIELD, TERRAIN");
				return;
			}
			const [terrain] = targets;
			battle.field.setTerrain(toID(terrain), 'debug');
			break;
		}
		case 'reseed': {
			battle.resetRNG(target as PRNGSeed);
			if (targets.length) battle.add(`||Reseeded to ${targets.join(',')}`);
			break;
		}
		default:
			throw new Error(`Unknown editbattle command: ${cmd}`);
		}
	}

	override _writeEnd() {
		// if battle already ended, we don't need to pushEnd.
		if (!this.atEOF) this.pushEnd();
		this._destroy();
	}

	override _destroy() {
		if (this.battle) this.battle.destroy();
	}
}

/**
 * Splits a BattleStream into omniscient, spectator, p1, p2, p3 and p4
 * streams, for ease of consumption.
 */
export function getPlayerStreams(stream: BattleStream) {
	const streams = {
		omniscient: new Streams.ObjectReadWriteStream({
			write(data: string) {
				void stream.write(data);
			},
			writeEnd() {
				return stream.writeEnd();
			},
		}),
		spectator: new Streams.ObjectReadStream<string>({
			read() {},
		}),
		p1: new Streams.ObjectReadWriteStream({
			write(data: string) {
				void stream.write(data.replace(/(^|\n)/g, `$1>p1 `));
			},
		}),
		p2: new Streams.ObjectReadWriteStream({
			write(data: string) {
				void stream.write(data.replace(/(^|\n)/g, `$1>p2 `));
			},
		}),
		p3: new Streams.ObjectReadWriteStream({
			write(data: string) {
				void stream.write(data.replace(/(^|\n)/g, `$1>p3 `));
			},
		}),
		p4: new Streams.ObjectReadWriteStream({
			write(data: string) {
				void stream.write(data.replace(/(^|\n)/g, `$1>p4 `));
			},
		}),
	};
	(async () => {
		for await (const chunk of stream) {
			const [type, data] = Utils.splitFirst(chunk, `\n`);
			switch (type) {
			case 'update':
				const channelMessages = extractChannelMessages(data, [-1, 0, 1, 2, 3, 4]);
				streams.omniscient.push(channelMessages[-1].join('\n'));
				streams.spectator.push(channelMessages[0].join('\n'));
				streams.p1.push(channelMessages[1].join('\n'));
				streams.p2.push(channelMessages[2].join('\n'));
				streams.p3.push(channelMessages[3].join('\n'));
				streams.p4.push(channelMessages[4].join('\n'));
				break;
			case 'sideupdate':
				const [side, sideData] = Utils.splitFirst(data, `\n`);
				streams[side as SideID].push(sideData);
				break;
			case 'end':
				// ignore
				break;
			}
		}
		for (const s of Object.values(streams)) {
			s.pushEnd();
		}
	})().catch(err => {
		for (const s of Object.values(streams)) {
			s.pushError(err, true);
		}
	});
	return streams;
}

export abstract class BattlePlayer {
	readonly stream: Streams.ObjectReadWriteStream<string>;
	readonly log: string[];
	readonly debug: boolean;

	constructor(playerStream: Streams.ObjectReadWriteStream<string>, debug = false) {
		this.stream = playerStream;
		this.log = [];
		this.debug = debug;
	}

	async start() {
		for await (const chunk of this.stream) {
			this.receive(chunk);
		}
	}

	receive(chunk: string) {
		for (const line of chunk.split('\n')) {
			this.receiveLine(line);
		}
	}

	receiveLine(line: string) {
		if (this.debug) console.log(line);
		if (!line.startsWith('|')) return;
		const [cmd, rest] = Utils.splitFirst(line.slice(1), '|');
		if (cmd === 'request') return this.receiveRequest(JSON.parse(rest));
		if (cmd === 'error') return this.receiveError(new Error(rest));
		this.log.push(line);
	}

	abstract receiveRequest(request: ChoiceRequest): void;

	receiveError(error: Error) {
		throw error;
	}

	choose(choice: string) {
		void this.stream.write(choice);
	}
}

export class BattleTextStream extends Streams.ReadWriteStream {
	readonly battleStream: BattleStream;
	currentMessage: string;

	constructor(options: {
		debug?: boolean, noCatch?: boolean, keepAlive?: boolean, replay?: boolean | 'spectator',
	}) {
		super();
		this.battleStream = new BattleStream(options);
		this.currentMessage = '';
		void this._listen();
	}

	async _listen() {
		for await (let message of this.battleStream) {
			if (!message.endsWith('\n')) message += '\n';
			this.push(message + '\n');
		}
		this.pushEnd();
	}

	override _write(message: string | Buffer) {
		this.currentMessage += `${message}`;
		const index = this.currentMessage.lastIndexOf('\n');
		if (index >= 0) {
			void this.battleStream.write(this.currentMessage.slice(0, index));
			this.currentMessage = this.currentMessage.slice(index + 1);
		}
	}

	override _writeEnd() {
		return this.battleStream.writeEnd();
	}
}
