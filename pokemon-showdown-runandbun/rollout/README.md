# Campaign data and rollouts

The Python side of the engine's Run & Bun campaign.

- `import_trainers.py` builds the trainer database `rollout/data/trainers.sqlite3` (locations, trainers,
  party members) from `reference/Trainer Battles.txt` at the repository root. The database is generated
  and can be rebuilt at any time:

  ```
  python rollout/import_trainers.py
  ```

- `campaign.py` reads the trainer teams and gives trainer Pokémon listed without moves their level-up
  moves from `reference/Learnset, Evolution Methods and Abilities.txt`.
- `gauntlet.py` plays linked fights back to back: a later fight keeps the party order, sets, HP,
  status, PP, fainted members and consumed berries of the one before, without healing in between (the
  Museum's two battles).
- `run_first_ten.py` and `first_ten.json` are a small integration check: the first ten mandatory fights,
  each with a fixed test catch per location, played with a simple placeholder policy against the Run &
  Bun AI. Every random draw is seeded.

  ```
  python -m rollout.run_first_ten
  ```
