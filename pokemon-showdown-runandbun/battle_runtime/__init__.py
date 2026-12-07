"""Neutral Showdown battle-process infrastructure shared by project systems.

This package contains simulator plumbing only. It owns neither the sampled-team
Pokemon value estimator nor the exact-team battle solver.
"""

from battle_runtime.process import (
    BattleProcess,
    decode_request,
    initial_battle_state,
    read_until_choice_or_end,
    showdown_seed,
    winner_from_message,
)

__all__ = [
    "BattleProcess",
    "decode_request",
    "initial_battle_state",
    "read_until_choice_or_end",
    "showdown_seed",
    "winner_from_message",
]
