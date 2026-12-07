# Trainer AI certainty, fight27

Measured 2026-11-19T18:17:17.814Z by `battle_solver/measure_ai_certainty.js`: 300 held-out battles
(boxes 1-300, 1 seed(s) per box from 1500000000), played by final plan of each box, without the online engine;
265 won, 0 errors. Each AI decision was re-run 1000 times
from its exact state with fresh seeds. "Certain" = all samples chose the same action. 3234 s.

| Decisions | Count | Certain | Mean top share, uncertain only | Mean top share, all | Top share >= 90% | Top share < 50% | Legal options |
|---|---:|---:|---:|---:|---:|---:|---:|
| All AI decisions | 8621 | 4564 (52.9%) | 65.2% | 83.6% | 62.7% | 8.8% | 5.5 |
| Turn actions (move requests) | 6865 | 2808 (40.9%) | 65.2% | 79.4% | 53.2% | 11.0% | 6.1 |
| Turn actions, 2+ legal options | 6865 | 2808 (40.9%) | 65.2% | 79.4% | 53.2% | 11.0% | 6.1 |
| Replacements after a KO | 1756 | 1756 (100.0%) | - | 100.0% | 100.0% | 0.0% | 3.1 |

Turn actions by the AI's active Pokémon:

| Pokémon | Count | Certain | Mean top share, uncertain only | Mean top share, all | Top share >= 90% | Top share < 50% | Legal options |
|---|---:|---:|---:|---:|---:|---:|---:|
| Scraggy | 1460 | 441 (30.2%) | 63.3% | 74.4% | 37.5% | 14.0% | 4.7 |
| Lopunny | 1442 | 409 (28.4%) | 50.2% | 64.3% | 30.4% | 16.3% | 5.1 |
| Hitmontop | 1433 | 735 (51.3%) | 90.1% | 95.2% | 84.2% | 1.2% | 6.7 |
| Poliwhirl | 969 | 454 (46.9%) | 72.8% | 85.6% | 61.8% | 11.4% | 5.9 |
| Combusken | 809 | 338 (41.8%) | 65.6% | 80.0% | 51.8% | 7.5% | 7.0 |
| Kubfu | 752 | 431 (57.3%) | 52.1% | 79.5% | 58.8% | 17.3% | 9.0 |
