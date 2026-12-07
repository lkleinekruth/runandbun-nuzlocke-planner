# The real playthrough's logs

These are the logs of the real playthrough of chapter 8 of the thesis: one run of *Pokémon Run & Bun*
with Chimchar as the starter, through the 27 fights up to Brawly, planned and followed with the tools
described in the main `README.md`. All 27 fights were won. Two Pokémon died, Seadra in fight 24 and
Croagunk in fight 27.

The run cannot be rerun, because the game's random numbers are not controlled by any seed. The logs
record what was planned, what the player saw and played, and what happened.

## The run folder

| file | content |
|---|---|
| `run.json` | the run's settings (`battle_solver/run_settings.py`): campaign data, battle format, spend threshold, the opponent IVs checked in the game, the emulator's memory layout |
| `box.txt`, `encounters.txt`, `hidden_powers.txt` | the last export from the game: the player's Pokémon, each catch with its place, nature and IVs, and their Hidden Power types |
| `resources.txt` | the starter, what is left in the bag, and the Pokémon that died |
| `checklist.json` | the places and items the player ticked off in the run overview, with the time |
| `battle-hp.jsonl` | both parties' HP as read from the game's memory by `battle_solver/runbun_battle_hp.lua`; the opponent's exact HP is only logged, since a player sees just the HP bar |
| `plan-fightNN.log` | the console output of planning fights 1 to 8 on a PC; fights 9 to 27 were planned on the HPC3 cluster |

## A fight folder

Each fight has a folder `fightNN` (the Museum's two battles share `fight19-20`) with the plan that spends
nothing. A folder `fightNN-spend` holds the plan that may use Heart Scales, TMs or the Rare Candy:

- **Fights 1 to 8** were planned on a PC, one plan at a time. There the spending plan was made only
  where the plan that spends nothing lost a Pokémon in more than 5% of its battles (`spend_threshold` in
  `run.json`) and the bag held something to spend. That was fight 8.
- **From fight 9 on**, the cluster planned both at once wherever the bag held something
  (`hpc/real_sync.sh`), so these fights have a `-spend` folder even where the plan that spends nothing
  already won every battle without a death, as in fights 13 and 15.

Only the folder with a `mirror-log.jsonl` was played. The run played a spending plan only in fight 24.

Planned by `team_composition/run_real_fight.py`:

| file | content |
|---|---|
| `box.txt`, `resources.txt` | the box and resources the fight was planned from |
| `prepare.txt` | what to do in the game before the fight: levels, evolutions, moves to teach, held items |
| `team.txt`, `team.json`, `plan.txt`, `plan.json` | the party and the plan |
| `results.json` | the predicted outcome on 1,000 held-out battles |
| `heldout.jsonl` | those battles, one line each |
| `engine.json`, `engine/` | the same prediction with the override search (the online engine) and its journal, for fights where it plays |
| `search-log.jsonl`, `evaluations.jsonl`, `examples.json` | the planner's search steps, its evaluations and sample battles |
| `real.json` | the settings the battle mirror reads: the level cap, the override search's settings, the preparation and what the fight uses up |

Played with `team_composition/real_run_app.py` (the battle mirror):

| file | content |
|---|---|
| `team-check.json` | the check of the party in the game against the planned party |
| `mirror-log.jsonl`, `mirror-log.txt` | every turn: the opponent AI's predicted action, the action to play, what was played on both sides, and the result |
| `mirror-state.json` | the mirror's last state |
| `card-shown.json` | when the plan card was shown in the recording |
| `resources-before-record.txt` | `resources.txt` before the fight's outcome was written into it |

Three folders hold plans that were not played:

- `fight07-old-…` is an earlier plan of fight 7, kept when the fight was planned again.
- `fight18-cap17` and `fight18-cap17-spend` plan fight 18 at level cap 17. The run played it after the
  Museum instead, at level cap 21 (`fight18`).

The assembled playthrough recording is on [YouTube](https://youtu.be/S3z5B-q8QUg). Fight 7 has no video;
`fight07/missing-recording-card.png` shows its turns from the mirror's log.
