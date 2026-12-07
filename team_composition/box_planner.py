"""Choose a party from a Nuzlocke box for one fight, with the fight planner.

A box is what a run has caught by a checkpoint: one Pokemon per acquisition
source (`LegalTeamSampler.sample_roster`), under the dupes clause unless asked
otherwise (no evolutionary family twice). For one fight this module

1. lists candidates: every box member at its level, plus a Rare Candy variant
   (one level higher, with evolution and legal moves re-resolved; nature, IVs
   and ability slot kept, since the candy does not re-roll the caught Pokemon)
   wherever the candy changes the species or the legal moves; for a run's box
   (catch levels known) also the form an evolution reaches by spending
   Heart Scales (Yanma -> Yanmega relearning Ancient Power), and every
   member's moves split into free ones and Heart Scale relearns, within the
   fight's Heart Scale count;
2. gives every candidate a starting moveset from its legal pool, by max-roll
   damage against the trainer's team (`moveScores` in plan_executor.js), so no
   candidate is judged on whatever moves the sampler happened to draw;
3. screens parties of six by simulated battles under a plan-free policy (by
   default the trainer AI's choices for our side), with a local search over single member
   swaps on shared seeds and the plan search's paired acceptance test;
4. hands the best party to the plan + move + item search (`MovesetSearch`).
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import random
from typing import Any, Callable, Mapping, Sequence

from battle_solver.fight_planner import (
    EvaluationJob, ExecutorPool, FightPlan, FightSetup, PlanSearch, SearchConfig, death_pair_frequencies, ko_credit,
    policy_spec, summarize, to_id,
)
from team_composition.moveset_planner import MemberPool, MovesetSpace

PARTY_SEED_BASE = 600_000_000
STARTING_ITEM = "Oran Berry"
# Status moves worth a free slot once the damaging moves are chosen, best first.
STATUS_PREFERENCE = (
    "spore", "sleeppowder", "hypnosis", "thunderwave", "stunspore", "glare", "willowisp", "toxic",
    "swordsdance", "bulkup", "dragondance", "nastyplot", "calmmind", "workup", "quiverdance",
    "protect", "detect", "confuseray", "bide", "reflect", "lightscreen", "leechseed",
)


@dataclass(frozen=True)
class BoxCandidate:
    """One way to bring a box member: as caught, or after the Rare Candy."""

    key: str
    token: str
    species: str
    level: int
    candy: bool
    showdown: Mapping[str, Any]
    legal: tuple[str, ...]
    sampled_moves: tuple[str, ...]
    # The species as caught (its gender ratio decides the member's gender).
    caught: str = ""
    # moves only a Heart Scale relearns (one scale each, not in `legal`),
    # the scales this form's evolution itself needs, and the catch level.
    relearn: tuple[str, ...] = ()
    scales: int = 0
    catch_level: int | None = None
    # The evolution path from `caught` to `species` (resolver edges), for the
    # game's default moveset (`LegalTeamSampler.default_moves`).
    path: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True)
class CandidateProfile:
    """Calc facts against the trainer's team, at full HP (`moveScores`)."""

    damage: Mapping[str, tuple[float, ...]]
    accuracy: Mapping[str, float]
    priority: Mapping[str, int]
    incoming: tuple[float, ...]
    faster: tuple[bool, ...]


def build_box(
    sampler: Any, checkpoint: Any, seed: int, rare_candy: bool, dupes_clause: bool = True,
    consistent: bool = False,
) -> list[BoxCandidate]:
    """Sample one box and list its candidates (members, plus candy variants).

    `consistent` samples the run's box (`LegalTeamSampler.sample_run_box`):
    the same seed then holds the same catches at every checkpoint. Without
    it, the box is the one-stream draw of `sample_roster`.
    """

    if consistent:
        roster = sampler.sample_run_box(checkpoint, seed, dupes_clause=dupes_clause)
    else:
        roster = sampler.sample_roster(checkpoint, random.Random(seed), dupes_clause=dupes_clause)
    candidates = []
    for member in roster:
        if member.catch_level is not None:
            candidates.extend(_caught_candidates(sampler, member, checkpoint, rare_candy))
            continue
        outcome = sampler._outcome_from_member(member)
        legal = _legal_moves(sampler, member.encountered_species, outcome, checkpoint, member.level)
        base_set = _showdown_set(member.species, member.acquisition_token, member.ability, member)
        candidates.append(BoxCandidate(
            key=member.acquisition_token, token=member.acquisition_token, species=member.species,
            level=member.level, candy=False, showdown=base_set, legal=legal, sampled_moves=tuple(member.move_ids),
            caught=member.encountered_species,
        ))
        if not rare_candy:
            continue
        elevated = replace(checkpoint, level_cap=checkpoint.level_cap + 1)
        seen = set()
        for elevated_outcome in sampler._evolution_outcomes(member.encountered_species, elevated):
            species = str(elevated_outcome["species"])
            if species in seen:
                continue
            seen.add(species)
            candy_legal = _legal_moves(sampler, member.encountered_species, elevated_outcome, elevated, elevated.level_cap)
            if species == member.species and set(candy_legal) == set(legal):
                continue
            slots = sampler._ability_slots(species)
            slot = member.ability_slot if member.ability_slot in slots else ("1" if "1" in slots else sorted(slots)[0])
            candy_set = _showdown_set(species, member.acquisition_token, slots[slot], member, elevated.level_cap)
            candidates.append(BoxCandidate(
                key=f"{member.acquisition_token}:candy:{to_id(species)}", token=member.acquisition_token,
                species=species, level=elevated.level_cap, candy=True, showdown=candy_set, legal=candy_legal,
                sampled_moves=tuple(member.move_ids), caught=member.encountered_species,
            ))
    return candidates


def _caught_candidates(sampler: Any, member: Any, checkpoint: Any, rare_candy: bool) -> list[BoxCandidate]:
    """A run box member (catch level known) and its variants.

    The member as sampled (its free form), the form its own evolution branch
    reaches by spending Heart Scales, and with the Rare Candy every form one
    level higher, free or scaled; only variants within the fight's Heart
    Scales, and candy variants that change the species or the moves.
    """

    budget = sampler.heart_scales(checkpoint)
    caught, level = member.encountered_species, member.catch_level
    base = BoxCandidate(
        key=member.acquisition_token, token=member.acquisition_token, species=member.species,
        level=member.level, candy=False, showdown=_showdown_set(member.species, member.acquisition_token, member.ability, member),
        legal=tuple(member.legal_move_ids), sampled_moves=tuple(member.move_ids), caught=caught,
        relearn=tuple(member.relearn_move_ids), catch_level=level, path=tuple(member.evolution_path),
    )
    result = [base]
    seen = {(member.species, False, 0)}

    def variant(option: Mapping[str, Any], state: Any, candy: bool) -> None:
        outcome, scales = option["outcome"], int(option["scales"])
        species = str(outcome["species"])
        if scales > budget or (species, candy, scales) in seen:
            return
        legal, relearn = sampler.move_pools(caught, outcome, state, level)
        if candy and species == member.species and not scales and set(legal) == set(base.legal) \
                and set(relearn) == set(base.relearn):
            return
        seen.add((species, candy, scales))
        slots = sampler._ability_slots(species)
        slot = member.ability_slot if member.ability_slot in slots else ("1" if "1" in slots else sorted(slots)[0])
        key = member.acquisition_token + (":candy" if candy else "") + (":scale" if scales else "") + f":{to_id(species)}"
        result.append(BoxCandidate(
            key=key, token=member.acquisition_token, species=species, level=state.level_cap, candy=candy,
            showdown=_showdown_set(species, member.acquisition_token, slots[slot], member, state.level_cap),
            legal=tuple(sorted(legal)), sampled_moves=tuple(member.move_ids), caught=caught,
            relearn=tuple(sorted(relearn)), scales=scales, catch_level=level, path=tuple(outcome["path"]),
        ))

    own_path = [edge.get("edge_id") for edge in member.evolution_path]
    for outcome in sampler._evolution_outcomes(caught, checkpoint):
        options = sampler.evolution_options(caught, outcome, checkpoint, level)
        if len(options) > 1 and [edge.get("edge_id") for edge in options[0]["outcome"]["path"]] == own_path:
            variant(options[1], checkpoint, candy=False)
    if rare_candy:
        elevated = replace(checkpoint, level_cap=checkpoint.level_cap + 1)
        for outcome in sampler._evolution_outcomes(caught, elevated):
            for option in sampler.evolution_options(caught, outcome, elevated, level):
                # Only the member's own branch: an evolved Tyrogue's candy
                # variant stays the Hitmon it became, not any of the three.
                path = [edge.get("edge_id") for edge in option["outcome"]["path"]]
                if path[:len(own_path)] == own_path[:len(path)]:
                    variant(option, elevated, candy=True)
    return result


def _legal_moves(sampler: Any, encountered: str, outcome: Mapping[str, Any], checkpoint: Any, level: int) -> tuple[str, ...]:
    legal = set(sampler._legal_level_move_ids(encountered, outcome, level))
    legal.update(sampler._legal_machine_tutor_move_ids(encountered, outcome, checkpoint))
    return tuple(sorted(legal))


def _showdown_set(species: str, token: str, ability: str, member: Any, level: int | None = None) -> dict[str, Any]:
    return {
        "name": f"{species} ({token})",
        "species": species,
        "ability": ability,
        "nature": member.nature,
        "level": level or member.level,
        "ivs": dict(member.ivs),
        "evs": dict(member.evs),
    }


def assign_genders(pool: ExecutorPool, candidates: Sequence[BoxCandidate], seed: int) -> list[BoxCandidate]:
    """Fix every caught Pokemon's gender, as the game does at the catch.

    Without a set gender, Showdown draws 50/50 in every battle, so a member's
    gender (Attract, Cute Charm, Rivalry) changed from battle to battle. The
    gender comes from the caught species' ratio (Showdown's dex, `genders`
    command) and one draw per (run seed, token), so a member and its candy
    variant, and the same catch at every later fight, share it; species with a
    fixed gender keep theirs.
    """

    members = [
        {
            "caught": candidate.caught or candidate.species,
            "species": candidate.species,
            "roll": random.Random(f"{seed}:{candidate.token}:gender").random(),
        }
        for candidate in candidates
    ]
    genders = pool.workers[0].request("genders", members=members)["genders"]
    return [
        replace(candidate, showdown={**candidate.showdown, "gender": gender} if gender else dict(candidate.showdown))
        for candidate, gender in zip(candidates, genders)
    ]


def profile_candidates(
    pool: ExecutorPool, candidates: Sequence[BoxCandidate], opponent_team: Sequence[Mapping[str, Any]],
    names: Mapping[str, str], format_id: str,
) -> dict[str, CandidateProfile]:
    """`moveScores` for every candidate's whole legal pool, spread over the pool's workers."""

    payloads = []
    for candidate in candidates:
        member = dict(candidate.showdown) | {"moves": [names.get(m, m) for m in candidate.legal[:4]]}
        payloads.append({
            "member": member, "moves": [names.get(m, m) for m in candidate.legal + candidate.relearn],
            "opponents": list(opponent_team), "format_id": format_id,
        })
    profiles = {}
    for candidate, result in zip(candidates, pool.request_many("moveScores", payloads)):
        moves = list(candidate.legal + candidate.relearn)
        profiles[candidate.key] = CandidateProfile(
            damage={move: tuple(row) for move, row in zip(moves, result["moves"])},
            accuracy=dict(zip(moves, result["accuracy"])),
            priority=dict(zip(moves, result["priority"])),
            incoming=tuple(result["incoming"]),
            faster=tuple(result["faster"]),
        )
    return profiles


def starting_moves(
    profile: CandidateProfile, legal: Sequence[str], excluded: frozenset[str] = frozenset(), size: int = 4,
    relearn: Sequence[str] = (), relearn_budget: int = 0,
) -> tuple[str, ...]:
    """Greedy damage coverage of the trainer's team, then the most useful status moves.

    A set's value is the sum over opponents of its best expected damage
    (capped at 100% of the target's HP); a damaging priority move adds a
    little. `excluded` removes moves a teammate already holds the only TM of.
    At most `relearn_budget` moves come from `relearn` (one Heart Scale each).
    """

    costly = frozenset(relearn)
    pool = [move for move in (*legal, *relearn) if move not in excluded]

    def affordable(chosen: Sequence[str], move: str) -> bool:
        return move not in costly or sum(m in costly for m in chosen) < relearn_budget

    def value(moves: Sequence[str]) -> float:
        total = 0.0
        for opponent in range(len(profile.incoming)):
            best = max((profile.damage[m][opponent] * profile.accuracy[m] for m in moves), default=0.0)
            total += min(100.0, best)
        if any(profile.priority.get(m, 0) > 0 and max(profile.damage[m]) > 0 for m in moves):
            total += 10.0
        return total

    chosen: list[str] = []
    while len(chosen) < size:
        options = [
            move for move in pool
            if move not in chosen and max(profile.damage[move]) > 0 and affordable(chosen, move)
        ]
        if not options:
            break
        best = max(options, key=lambda move: (value(chosen + [move]), sum(profile.damage[move]), move))
        if value(chosen + [best]) <= value(chosen):
            break
        chosen.append(best)
    rank = {move: index for index, move in enumerate(STATUS_PREFERENCE)}
    fillers = sorted(
        (move for move in pool if move not in chosen),
        key=lambda move: (rank.get(move, len(rank)), -max(profile.damage[move]), move),
    )
    for move in fillers:
        if len(chosen) >= size:
            break
        if affordable(chosen, move):
            chosen.append(move)
    return tuple(chosen)


def solo_score(profile: CandidateProfile, moves: Sequence[str]) -> float:
    """Quick single-Pokemon value: damage coverage, bulk against the team, speed."""

    offense = sum(
        min(1.0, max((profile.damage[m][opponent] * profile.accuracy[m] for m in moves), default=0.0) / 100)
        for opponent in range(len(profile.incoming))
    )
    defense = sum(1.0 - min(1.0, hit / 100) for hit in profile.incoming)
    return offense + 0.5 * defense + 0.25 * sum(profile.faster)


@dataclass(frozen=True)
class PartyConfig:
    screen_battles: int = 32
    confirm_battles: int = 96
    finalists: int = 3
    iterations: int = 6
    neighbours: int = 12


@dataclass
class PartyStep:
    accepted: str | None
    current_objective: float
    best_objective: float
    candidates: int


class PartySearch:
    """Local search over parties of six from a box, scored by plan-free battles."""

    def __init__(
        self,
        pool: ExecutorPool,
        box: Sequence[BoxCandidate],
        profiles: Mapping[str, CandidateProfile],
        opponent_team: Sequence[Mapping[str, Any]],
        single_use: Mapping[str, int],
        names: Mapping[str, str],
        plan_config: SearchConfig = SearchConfig(objective="nuzlocke"),
        config: PartyConfig = PartyConfig(),
        trainer: str = "Trainer",
        format_id: str = "gen8runbun",
        max_turns: int = 100,
        log: Callable[[str], None] | None = None,
        on_evaluation: Callable[[dict[str, Any]], None] | None = None,
        next_battles: Sequence[tuple[str, Sequence[Mapping[str, Any]]]] = (),
        starting_item: str | None = STARTING_ITEM,
        heart_scales: int | None = None,
        screen_plan: FightPlan | None = None,
    ) -> None:
        """`next_battles`: a gauntlet's later battles (`FightSetup.next_battles`).
        `starting_item`: what every member holds before the item search (None
        before the checkpoint has any item, fights 1-3). `heart_scales`: the
        Heart Scales this fight may spend on relearned moves and evolutions
        across the party (None: no limit, boxes without catch levels).
        `screen_plan`: the plan-free policy parties are screened under (default
        `FightPlan()`, the trainer AI's choices for our side; a caller may also screen
        with the highest-damage fallback)."""

        self.pool = pool
        self.box = {candidate.key: candidate for candidate in box}
        self.profiles = profiles
        self.opponent_team = tuple(opponent_team)
        self.next_battles = tuple((trainer, tuple(team)) for trainer, team in next_battles)
        self.starting_item = starting_item
        self.single_use = dict(single_use)
        self.names = dict(names)
        self.config = config
        self.trainer = trainer
        self.format_id = format_id
        self.max_turns = max_turns
        self.log = log or (lambda message: print(message, flush=True))
        self.on_evaluation = on_evaluation
        self.heart_scales = heart_scales
        self.screen_plan = screen_plan or FightPlan()
        self.scorer = PlanSearch(pool, plan_config, log=lambda _: None)
        self._next_seed = PARTY_SEED_BASE + 10_000_000 * plan_config.seed
        self.solo = {
            key: solo_score(profiles[key], starting_moves(
                profiles[key], candidate.legal, relearn=candidate.relearn,
                relearn_budget=max(0, (heart_scales or 0) - candidate.scales),
            ))
            for key, candidate in self.box.items()
        }

    def _seeds(self, count: int) -> list[int]:
        start = self._next_seed
        self._next_seed += count
        return list(range(start, start + count))

    def legal(self, party: Sequence[str]) -> bool:
        tokens = [self.box[key].token for key in party]
        scales_ok = self.heart_scales is None or sum(self.box[key].scales for key in party) <= self.heart_scales
        return len(set(tokens)) == len(tokens) and sum(self.box[key].candy for key in party) <= 1 and scales_ok

    def ordered(self, party: Sequence[str]) -> tuple[str, ...]:
        """Party order = lead first: by solo score, best first."""

        return tuple(sorted(party, key=lambda key: (-self.solo[key], key)))

    def movesets(self, party: Sequence[str]) -> list[tuple[str, ...]]:
        """Starting movesets for a party, giving each single-use TM to one member only
        and the Heart Scales left after the party's evolutions to members in party order."""

        taken: set[str] = set()
        scales = (self.heart_scales or 0) - sum(self.box[key].scales for key in party)
        result = []
        for key in party:
            candidate = self.box[key]
            excluded = frozenset(move for move in taken if move in self.single_use)
            moves = starting_moves(
                self.profiles[key], candidate.legal, excluded, relearn=candidate.relearn, relearn_budget=max(0, scales),
            )
            scales -= len(set(moves) & set(candidate.relearn))
            taken.update(moves)
            result.append(moves)
        return result

    def setup(self, party: Sequence[str]) -> FightSetup:
        team = []
        for key, moves in zip(party, self.movesets(party)):
            entry = dict(self.box[key].showdown)
            entry["moves"] = [self.names.get(move, move) for move in moves]
            if self.starting_item:
                entry["item"] = self.starting_item
            team.append(entry)
        return FightSetup(
            player_team=tuple(team), opponent_team=self.opponent_team, trainer=self.trainer,
            format_id=self.format_id, max_turns=self.max_turns, next_battles=self.next_battles,
        )

    def _evaluate(self, parties: Sequence[Sequence[str]], seeds: Sequence[int]):
        jobs = [EvaluationJob(policy_spec(self.screen_plan), seeds, self.setup(party)) for party in parties]
        return self.pool.evaluate_many(jobs)

    def initial(self) -> tuple[str, ...]:
        party: list[str] = []
        for key in sorted(self.box, key=lambda key: (-self.solo[key], key)):
            if len(party) < 6 and self.legal(party + [key]):
                party.append(key)
        return self.ordered(party)

    def neighbours(self, party: Sequence[str]) -> list[tuple[str, tuple[str, ...]]]:
        outside = [key for key in self.box if key not in party]
        outside.sort(key=lambda key: (-self.solo[key], key))
        result = []
        for out_key in party:
            kept = [key for key in party if key != out_key]
            added = 0
            for in_key in outside:
                trial = kept + [in_key]
                if self.legal(trial):
                    result.append((f"{self.box[out_key].species}->{candidate_label(self.box[in_key])}",
                                   self.ordered(trial)))
                    added += 1
                    if added >= self.config.neighbours:
                        break
        return result

    def run(self, start: Sequence[str] | None = None) -> tuple[tuple[str, ...], list[PartyStep]]:
        cfg = self.config
        party = self.ordered(start) if start else self.initial()
        steps: list[PartyStep] = []
        for iteration in range(1, cfg.iterations + 1):
            candidates = self.neighbours(party)
            if not candidates:
                break
            screen = self._seeds(cfg.screen_battles)
            baseline, *results = self._evaluate([party, *(trial for _, trial in candidates)], screen)
            ranked = sorted(
                ((self.scorer.objective_of(res), label, trial, res) for (label, trial), res in zip(candidates, results)),
                key=lambda item: -item[0],
            )
            finalists = ranked[: cfg.finalists]
            confirm = self._seeds(cfg.confirm_battles)
            current_confirm, *finalist_confirms = self._evaluate([party, *(trial for _, _, trial, _ in finalists)], confirm)
            current_pooled = baseline + current_confirm
            current_objective = self.scorer.objective_of(current_pooled)
            best, best_label, best_objective = party, None, current_objective
            for (_, label, trial, screen_results), confirm_results in zip(finalists, finalist_confirms):
                pooled = screen_results + confirm_results
                accepted, gain, error = self.scorer.accepts(pooled, current_pooled)
                objective = self.scorer.objective_of(pooled)
                if self.on_evaluation:
                    self.on_evaluation({
                        "stage": "party-confirm", "iteration": iteration, "change": label,
                        "party": list(trial), "objective": objective, "paired_gain": gain, "paired_se": error,
                        "accepted": accepted,
                    })
                if accepted and objective > best_objective:
                    best, best_label, best_objective = trial, label, objective
            steps.append(PartyStep(best_label, current_objective, best_objective, len(candidates)))
            self.log(
                f"  party {iteration}: {len(candidates)} swaps, current {current_objective:.3f} -> "
                + (f"accepted {best_label} ({best_objective:.3f})" if best_label else "kept")
            )
            if best_label is None:
                break
            party = best
        return party, steps

    def moveset_space(self, party: Sequence[str], items: Mapping[str, int | None]) -> MovesetSpace:
        """The chosen party as a `MovesetSpace` for the plan + move + item search."""

        members = tuple(
            MemberPool(
                self.box[key].species, moves, self.box[key].legal + self.box[key].relearn, self.starting_item,
                relearn=self.box[key].relearn, scales=self.box[key].scales,
            )
            for key, moves in zip(party, self.movesets(party))
        )
        return MovesetSpace(
            members=members, single_use=self.single_use, names=self.names, items=dict(items),
            heart_scales=self.heart_scales,
        )


def candidate_label(candidate: BoxCandidate) -> str:
    """Species, marked when it needs the Rare Candy or Heart Scales to be that form."""

    marks = (["candy"] if candidate.candy else []) + (
        [f"{candidate.scales} Heart Scale" + ("s" if candidate.scales > 1 else "")] if candidate.scales else []
    )
    return candidate.species + (f" ({', '.join(marks)})" if marks else "")


def party_names(box: Mapping[str, BoxCandidate], party: Sequence[str]) -> list[str]:
    return [candidate_label(box[key]) for key in party]


def evaluate(pool, label, plan, setup, seeds, config):
    """`plan` with `setup` on `seeds`: a printed line and a report (score, objective, KO share, death
    pairs), then the battle records."""

    results = pool.evaluate(policy_spec(plan), seeds, setup=setup)
    score = summarize(results, setup.opponent_count)
    low, high = score.to_dict()["win_rate_95ci"]
    within = " ".join(f"<={k}:{score.win_within(k):.1%}" for k in range(4))
    print(
        f"  {label:<15} win {score.win_rate:6.1%} [{low:.1%}, {high:.1%}]  wins with deaths {within}  "
        f"removed {score.removed_fraction:5.1%}  deaths {score.mean_player_fainted:4.2f}  errors {score.errors}",
        flush=True,
    )
    return {
        "label": label,
        "plan": plan.to_json(),
        "team": [dict(member) for member in setup.player_team],
        "score": score.to_dict(),
        "objective": score.objective(config.removed_weight, config.objective, config.soft_base, config.death_factor),
        "ko_share": ko_credit(results, setup.opponent_species),
        "death_pairs": dict(list(death_pair_frequencies(results).items())[:12]),
    }, results

