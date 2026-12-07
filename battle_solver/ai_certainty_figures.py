"""The figures of thesis Section 4.3 from a trainer-AI certainty measurement.

Reads the `decisions.jsonl` that `battle_solver/measure_ai_certainty.js` writes (one line per AI
decision, with the counts of its re-runs and every legal option) and prints the counts, the share of
certain turn actions, the mean probability of the most likely action, and how many of the legal
options the AI ever picks. Intervals are +- 2 standard errors, clustered by box.

    python battle_solver/ai_certainty_figures.py results/ai-certainty/decisions.jsonl
"""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path


def clustered_ratio(pairs: dict[int, list[float]]) -> tuple[float, float]:
    """Ratio sum(a) / sum(b) over clusters (a, b), with its standard error clustered by cluster."""

    total_a = sum(a for a, _ in pairs.values())
    total_b = sum(b for _, b in pairs.values())
    ratio = total_a / total_b
    clusters = len(pairs)
    mean_b = total_b / clusters
    variance = sum((a - ratio * b) ** 2 for a, b in pairs.values()) / (mean_b ** 2 * clusters * (clusters - 1))
    return ratio, math.sqrt(variance)


def figures(rows: list[dict]) -> dict[str, object]:
    turns = [row for row in rows if row["request"] == "move"]
    replacements = [row for row in rows if row["request"] == "switch"]
    certain = defaultdict(lambda: [0.0, 0.0])
    top = defaultdict(lambda: [0.0, 0.0])
    never = defaultdict(lambda: [0.0, 0.0])
    legal_moves = legal_switches = picked_moves = picked_switches = 0
    for row in turns:
        box = row["box"]
        counts = row["counts"]
        certain[box][0] += len(counts) == 1
        certain[box][1] += 1
        top[box][0] += max(counts.values()) / row["samples"]
        top[box][1] += 1
        moves = sorted({label for label in row["legal"] if not label.startswith("switch:")})
        switches = [label for label in row["legal"] if label.startswith("switch:")]
        unpicked = [label for label in moves if label not in counts]
        never[box][0] += len(unpicked)
        never[box][1] += len(moves)
        legal_moves += len(moves)
        legal_switches += len(switches)
        picked_moves += len(moves) - len(unpicked)
        picked_switches += sum(label in counts for label in switches)
    certain_share, certain_se = clustered_ratio(certain)
    top_share, top_se = clustered_ratio(top)
    never_share, never_se = clustered_ratio(never)
    return {
        "battles": len({(row["box"], row["seed"]) for row in rows}),
        "decisions": len(rows),
        "turn_actions": len(turns),
        "replacements": len(replacements),
        "replacements_certain": sum(len(row["counts"]) == 1 for row in replacements),
        "turn_actions_certain": (certain_share, certain_se),
        "mean_top_probability": (top_share, top_se),
        "legal_moves_per_turn": legal_moves / len(turns),
        "legal_switches_per_turn": legal_switches / len(turns),
        "moves_picked_per_turn": picked_moves / len(turns),
        "switches_picked": picked_switches,
        "legal_moves_never_picked": (never_share, never_se),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("decisions", type=Path, help="decisions.jsonl of measure_ai_certainty.js")
    arguments = parser.parse_args()
    rows = [json.loads(line) for line in arguments.decisions.read_text(encoding="utf-8").splitlines() if line.strip()]
    result = figures(rows)
    pct = lambda pair: f"{100 * pair[0]:.1f}% +- {200 * pair[1]:.1f}"
    print(f"battles: {result['battles']}; AI decisions: {result['decisions']}")
    print(f"replacements after a knock-out: {result['replacements']}, certain: {result['replacements_certain']}")
    print(f"turn actions: {result['turn_actions']}")
    print(f"  certain (all re-runs chose the same action): {pct(result['turn_actions_certain'])}")
    print(f"  mean probability of the most likely action: {pct(result['mean_top_probability'])}")
    print(f"  usable moves per turn: {result['legal_moves_per_turn']:.1f}; "
          f"Pokemon to switch to: {result['legal_switches_per_turn']:.1f}")
    print(f"  moves the AI ever picks per turn: {result['moves_picked_per_turn']:.1f}; "
          f"switches it ever picks: {result['switches_picked']}")
    print(f"  usable moves never picked in any re-run: {pct(result['legal_moves_never_picked'])}")


if __name__ == "__main__":
    main()
