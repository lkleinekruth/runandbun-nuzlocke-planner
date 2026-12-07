'use strict';
/**
 * How certain is the trainer AI's choice? (thesis Section 4.3)
 *
 * Plays held-out battles of one fight unit with each box's final plan from a
 * finished run (default: `outputs/hpc/final-v1`, Brawly) and, at every real
 * decision of the trainer AI, runs the AI `--samples` times from that exact
 * state, each run with a fresh PRNG seed, the way `sampleAIChoice` draws the
 * AI's real choice. The share of samples per choice estimates the AI's choice
 * distribution in that state.
 *
 * Why sampling and not exact enumeration: the AI rolls damage for its own
 * scoring, so one decision has four to seven nested 16-way damage-roll branch
 * points, more than 3,000 AI runs per decision before the enumeration ends
 * (as measured). A choice of probability q is missed by all N samples
 * with probability (1 - q)^N, about 0.004% for q = 1% and N = 1,000.
 *
 * Decisions counted: every call of the AI in `runLoop`, that is its move or
 * switch each turn ("move" requests) and its replacement after a knock-out
 * ("switch" requests). The double-knock-out fallback (first legal switch) is
 * not the AI and is not counted. The battles are played by the plan alone,
 * without the online engine, which costs about 4,000 core-seconds per Brawly
 * battle and overrides the plan in about 8% of its decisions there.
 *
 * Usage (the measurement of the thesis):
 *   node battle_solver/measure_ai_certainty.js --run results/ai-certainty/plans \
 *     --unit fight27 --boxes 1-300 --seeds-per-box 1 --samples 1000 --workers 10 \
 *     --out outputs/ai-certainty
 *
 * Options:
 *   --run            a finished run folder; it reads `<unit>/box<N>/plan.json` and the
 *                    `final_setup` of `<unit>/box<N>/results.json`. `results/ai-certainty/plans`
 *                    holds exactly these files of final-v1's fight 27, boxes 1-300.
 *                    Default `outputs/hpc/final-v1`.
 *   --unit           the fight unit (default fight27)
 *   --boxes          a box range, e.g. 1-300 (default)
 *   --seeds-per-box  held-out battles per box, from seed 1,500,000,000 (default 1)
 *   --samples        AI re-runs per decision (default 1000)
 *   --workers        worker processes (default 10); the results do not depend on it
 *   --out            output folder (default outputs/ai-certainty)
 * Writes `decisions.jsonl` (one line per AI decision, with every legal option) and
 * `summary.json` / `summary.md` to `--out`. `battle_solver/ai_certainty_figures.py`
 * prints the figures of Section 4.3 from `decisions.jsonl`.
 */

const path = require('path');
const fs = require('fs');
const { fork } = require('child_process');

const ROOT = path.resolve(__dirname, '..');
const PE = require(path.join(__dirname, 'plan_executor.js'));
const SIM = path.join(ROOT, 'pokemon-showdown-runandbun', 'dist', 'sim');
const { enumerateRunBunAIProbabilities } = require(path.join(SIM, 'runbun-ai'));

const HELDOUT_SEED = 1500000000;

function parseArgs(argv) {
	const args = {
		run: path.join(ROOT, 'outputs', 'hpc', 'final-v1'), unit: 'fight27', boxes: '1-300',
		seedsPerBox: 1, samples: 1000, workers: 10, out: path.join(ROOT, 'outputs', 'ai-certainty'),
	};
	for (let i = 0; i < argv.length; i++) {
		const key = argv[i];
		const value = argv[i + 1];
		if (key === '--worker') { args.worker = true; continue; }
		if (key === '--run') args.run = path.resolve(value);
		else if (key === '--unit') args.unit = value;
		else if (key === '--boxes') args.boxes = value;
		else if (key === '--seeds-per-box') args.seedsPerBox = Number(value);
		else if (key === '--samples') args.samples = Number(value);
		else if (key === '--workers') args.workers = Number(value);
		else if (key === '--out') args.out = path.resolve(value);
		else throw new Error(`Unknown argument ${key}`);
		i++;
	}
	return args;
}

function parseRange(text) {
	const result = [];
	for (const part of String(text).split(',')) {
		const [from, to] = part.split('-').map(Number);
		for (let value = from; value <= (to || from); value++) result.push(value);
	}
	return result;
}

/** Deterministic per-decision sample stream: same box, seed and decision index, same samples. */
function decisionRand(box, seed, index) {
	return PE.mulberry32((Math.imul(box, 0x9e3779b1) ^ Math.imul(seed, 0x85ebca6b) ^ Math.imul(index + 1, 0xc2b2ae35)) >>> 0);
}

function seedString(rand) {
	const parts = [];
	for (let i = 0; i < 4; i++) parts.push(Math.floor(rand() * 0x10000));
	return parts.join(',');
}

function measureBox(args, box) {
	const dir = path.join(args.run, args.unit, `box${box}`);
	const results = JSON.parse(fs.readFileSync(path.join(dir, 'results.json'), 'utf8'));
	const plan = JSON.parse(fs.readFileSync(path.join(dir, 'plan.json'), 'utf8'));
	const setup = PE.normalizeSetup(results.final_setup);
	const decisions = [];
	const battles = [];
	for (let k = 0; k < args.seedsPerBox; k++) {
		const seed = HELDOUT_SEED + k;
		let index = 0;
		const record = PE.playBattle(setup, { kind: 'plan', plan }, seed, false, {
			aiHook: ({ state, battle, choices }) => {
				const [p1, p2] = battle.sides;
				const snapshot = state();
				const rand = decisionRand(box, seed, index);
				const counts = {};
				for (let sample = 0; sample < args.samples; sample++) {
					const result = enumerateRunBunAIProbabilities({
						state: { ...snapshot, prng: seedString(rand) }, side: 'p2', maxExecutions: 1,
					});
					const label = PE.choiceLabel(p2, result.choices[0].choice);
					counts[label] = (counts[label] || 0) + 1;
				}
				decisions.push({
					box, seed, index, turn: battle.turn, request: p2.requestState,
					trainer: p2.name, ai: p2.active[0] ? p2.active[0].species.name : null,
					player: p1.active[0] ? p1.active[0].species.name : null,
					options: choices.length, samples: args.samples, counts,
					// Every legal option, so that options the AI never picks can be counted.
					legal: choices.map(choice => PE.choiceLabel(p2, choice)),
				});
				index++;
			},
		});
		battles.push({ box, seed, won: record.won, turns: record.turns, deaths: record.playerFainted.length, error: record.error });
	}
	return { decisions, battles };
}

// ---------------------------------------------------------------------------
// Summary

function topShare(decision) {
	return Math.max(...Object.values(decision.counts)) / decision.samples;
}

function describe(decisions) {
	const n = decisions.length;
	if (!n) return { decisions: 0 };
	const tops = decisions.map(topShare);
	const certain = tops.filter(share => share === 1).length;
	const uncertainTops = tops.filter(share => share < 1);
	const distinct = decisions.map(decision => Object.keys(decision.counts).length);
	const mean = values => values.reduce((sum, value) => sum + value, 0) / (values.length || 1);
	const atLeast = threshold => tops.filter(share => share >= threshold).length / n;
	const sortedUncertain = uncertainTops.slice().sort((a, b) => a - b);
	return {
		decisions: n,
		certain,
		certain_share: certain / n,
		mean_top_share_all: mean(tops),
		mean_top_share_uncertain: uncertainTops.length ? mean(uncertainTops) : null,
		min_top_share: Math.min(...tops),
		median_top_share_uncertain: sortedUncertain.length ? sortedUncertain[Math.floor(sortedUncertain.length / 2)] : null,
		share_top_at_least_0_9: atLeast(0.9),
		share_top_at_least_0_75: atLeast(0.75),
		share_top_below_0_5: tops.filter(share => share < 0.5).length / n,
		mean_distinct_choices: mean(distinct),
		max_distinct_choices: Math.max(...distinct),
		mean_legal_options: mean(decisions.map(decision => decision.options)),
		single_option: decisions.filter(decision => decision.options === 1).length,
	};
}

function summarize(args, decisions, battles, seconds) {
	const moves = decisions.filter(decision => decision.request === 'move');
	const switches = decisions.filter(decision => decision.request === 'switch');
	const bySpecies = {};
	for (const decision of moves) (bySpecies[decision.ai] = bySpecies[decision.ai] || []).push(decision);
	const summary = {
		measured: new Date().toISOString(),
		run: path.relative(ROOT, args.run).replace(/\\/g, '/'),
		unit: args.unit,
		boxes: args.boxes,
		seeds_per_box: args.seedsPerBox,
		first_seed: HELDOUT_SEED,
		samples_per_decision: args.samples,
		policy: 'final plan of each box, without the online engine',
		battles: battles.length,
		battles_won: battles.filter(battle => battle.won).length,
		battle_errors: battles.filter(battle => battle.error).length,
		seconds,
		all: describe(decisions),
		turn_actions: describe(moves),
		turn_actions_with_two_or_more_options: describe(moves.filter(decision => decision.options >= 2)),
		replacements: describe(switches),
		turn_actions_by_ai_species: Object.fromEntries(Object.entries(bySpecies).map(([species, list]) => [species, describe(list)])),
	};
	return summary;
}

function pct(value) {
	return value === null || value === undefined ? '-' : `${(100 * value).toFixed(1)}%`;
}

function markdown(summary) {
	const row = (label, d) => `| ${label} | ${d.decisions} | ${d.certain ?? '-'} (${pct(d.certain_share)}) | ${pct(d.mean_top_share_uncertain)} | ${pct(d.mean_top_share_all)} | ${pct(d.share_top_at_least_0_9)} | ${pct(d.share_top_below_0_5)} | ${d.mean_legal_options ? d.mean_legal_options.toFixed(1) : '-'} |`;
	const lines = [
		`# Trainer AI certainty, ${summary.unit}`,
		'',
		`Measured ${summary.measured} by \`battle_solver/measure_ai_certainty.js\`: ${summary.battles} held-out battles`,
		`(boxes ${summary.boxes}, ${summary.seeds_per_box} seed(s) per box from ${summary.first_seed}), played by ${summary.policy};`,
		`${summary.battles_won} won, ${summary.battle_errors} errors. Each AI decision was re-run ${summary.samples_per_decision} times`,
		`from its exact state with fresh seeds. "Certain" = all samples chose the same action. ${Math.round(summary.seconds)} s.`,
		'',
		'| Decisions | Count | Certain | Mean top share, uncertain only | Mean top share, all | Top share >= 90% | Top share < 50% | Legal options |',
		'|---|---:|---:|---:|---:|---:|---:|---:|',
		row('All AI decisions', summary.all),
		row('Turn actions (move requests)', summary.turn_actions),
		row('Turn actions, 2+ legal options', summary.turn_actions_with_two_or_more_options),
		row('Replacements after a KO', summary.replacements),
		'',
		'Turn actions by the AI\'s active Pokémon:',
		'',
		'| Pokémon | Count | Certain | Mean top share, uncertain only | Mean top share, all | Top share >= 90% | Top share < 50% | Legal options |',
		'|---|---:|---:|---:|---:|---:|---:|---:|',
		...Object.entries(summary.turn_actions_by_ai_species).sort(([, a], [, b]) => b.decisions - a.decisions).map(([species, d]) => row(species, d)),
		'',
	];
	return lines.join('\n');
}

// ---------------------------------------------------------------------------
// Main / worker

function runWorker() {
	const args = parseArgs(process.argv.slice(2));
	process.on('message', message => {
		if (message.cmd === 'box') {
			try {
				process.send({ cmd: 'result', box: message.box, ...measureBox(args, message.box) });
			} catch (error) {
				process.send({ cmd: 'error', box: message.box, error: String(error && error.stack || error) });
			}
		} else if (message.cmd === 'exit') {
			process.exit(0);
		}
	});
	process.send({ cmd: 'ready' });
}

function runMain() {
	const args = parseArgs(process.argv.slice(2));
	const boxes = parseRange(args.boxes);
	fs.mkdirSync(args.out, { recursive: true });
	const jsonl = fs.createWriteStream(path.join(args.out, 'decisions.jsonl'));
	const decisions = [];
	const battles = [];
	const failed = [];
	const started = Date.now();
	let next = 0;
	let done = 0;
	let live = Math.min(args.workers, boxes.length);
	const workerArgs = process.argv.slice(2).concat(['--worker']);
	for (let w = 0; w < live; w++) {
		const child = fork(__filename, workerArgs);
		const feed = () => {
			if (next < boxes.length) child.send({ cmd: 'box', box: boxes[next++] });
			else child.send({ cmd: 'exit' });
		};
		child.on('message', message => {
			if (message.cmd === 'ready') return feed();
			if (message.cmd === 'result') {
				for (const decision of message.decisions) {
					decisions.push(decision);
					jsonl.write(`${JSON.stringify(decision)}\n`);
				}
				battles.push(...message.battles);
			} else if (message.cmd === 'error') {
				failed.push({ box: message.box, error: message.error });
				console.error(`box ${message.box} failed: ${message.error.split('\n')[0]}`);
			}
			done++;
			if (done % 10 === 0 || done === boxes.length) {
				console.log(`${done}/${boxes.length} boxes, ${decisions.length} AI decisions, ${Math.round((Date.now() - started) / 1000)} s`);
			}
			feed();
		});
		child.on('exit', () => {
			live--;
			if (live) return;
			jsonl.end();
			const summary = summarize(args, decisions, battles, (Date.now() - started) / 1000);
			summary.failed_boxes = failed;
			fs.writeFileSync(path.join(args.out, 'summary.json'), `${JSON.stringify(summary, null, 1)}\n`);
			fs.writeFileSync(path.join(args.out, 'summary.md'), markdown(summary));
			console.log(markdown(summary));
		});
	}
}

if (require.main === module) {
	if (process.argv.includes('--worker')) runWorker();
	else runMain();
}

module.exports = { describe, summarize, parseRange };
