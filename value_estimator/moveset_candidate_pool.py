"""Role- and type-aware move candidate generation.

This module deliberately does not declare the highest-prior four moves to be
the best moveset. It preserves useful alternatives for later battle-specific
simulation, including lower-scoring status moves and attacks that add a new
coverage type.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Iterable, Mapping


Move = Mapping[str, object]


def effective_score(move: Move) -> float:
    manual = move.get("manual_score")
    if manual is not None and manual != "":
        return float(manual)
    automatic = move.get("automatic_score")
    if automatic is not None and automatic != "":
        return float(automatic)
    return float(move.get("general_score") or 0)


def _tags(move: Move) -> list[str]:
    raw = str(move.get("role_tags") or "utility")
    return [tag for tag in raw.split("|") if tag]


def candidate_priority(
    move: Move,
    newly_learned_move_ids: set[str] | frozenset[str] = frozenset(),
    newly_learned_bonus: float = 7.5,
) -> float:
    """Search priority only; the temporary recency bonus is not move value."""

    bonus = newly_learned_bonus if str(move.get("move_id")) in newly_learned_move_ids else 0.0
    adjustment = float(move.get("search_priority_adjustment") or 0)
    return effective_score(move) + bonus + adjustment


def build_candidate_pool(
    moves: Iterable[Move],
    *,
    attacks_per_type_and_category: int = 2,
    status_moves_per_role: int = 2,
    global_attacks: int = 6,
    newly_learned_move_ids: Iterable[str] = (),
    newly_learned_bonus: float = 7.5,
) -> list[Move]:
    """Keep strong alternatives without discarding coverage, roles, or new level-up moves.

    The caller should pass only moves newly reached through the current level-up
    window. Their modest temporary bonus affects candidate retention and ordering,
    not the move's stored value or the later battle-specific evaluation.
    """

    moves = list(moves)
    newly_learned = frozenset(str(move_id) for move_id in newly_learned_move_ids)
    damaging = [move for move in moves if move.get("category") in {"Physical", "Special"}]
    status = [move for move in moves if move.get("category") == "Status"]
    selected: dict[str, Move] = {}

    def keep(group: Iterable[Move], count: int) -> None:
        ordered = sorted(
            group,
            key=lambda move: (
                -candidate_priority(move, newly_learned, newly_learned_bonus),
                -effective_score(move),
                str(move.get("move_id")),
            ),
        )
        for move in ordered[:count]:
            selected[str(move["move_id"])] = move

    attack_groups: dict[tuple[object, object], list[Move]] = defaultdict(list)
    for move in damaging:
        attack_groups[(move.get("type"), move.get("category"))].append(move)
    for group in attack_groups.values():
        keep(group, attacks_per_type_and_category)
    keep(damaging, global_attacks)

    role_groups: dict[str, list[Move]] = defaultdict(list)
    for move in status:
        for tag in _tags(move):
            role_groups[tag].append(move)
    for group in role_groups.values():
        keep(group, status_moves_per_role)

    return sorted(
        selected.values(),
        key=lambda move: (
            -candidate_priority(move, newly_learned, newly_learned_bonus),
            -effective_score(move),
            str(move.get("move_id")),
        ),
    )


def coverage_summary(moves: Iterable[Move]) -> dict[str, object]:
    damaging = [move for move in moves if move.get("category") in {"Physical", "Special"}]
    attack_types = sorted({str(move.get("type")) for move in damaging})
    covered_by: dict[str, set[str]] = defaultdict(set)
    for move in damaging:
        move_id = str(move.get("move_id"))
        for defending_type in str(move.get("coverage_super_effective_types") or "").split("|"):
            if defending_type:
                covered_by[defending_type].add(move_id)
    unique_contributions = {
        move_id: sorted(defending_type for defending_type, sources in covered_by.items() if sources == {move_id})
        for move_id in {str(move.get("move_id")) for move in damaging}
    }
    return {
        "distinct_attacking_types": attack_types,
        "super_effective_monotypes": sorted(covered_by),
        "unique_coverage_contributions": unique_contributions,
    }


def marginal_super_effective_coverage(move: Move, selected_moves: Iterable[Move]) -> int:
    existing = set(coverage_summary(selected_moves)["super_effective_monotypes"])
    move_coverage = {
        value for value in str(move.get("coverage_super_effective_types") or "").split("|") if value
    }
    return len(move_coverage - existing)
