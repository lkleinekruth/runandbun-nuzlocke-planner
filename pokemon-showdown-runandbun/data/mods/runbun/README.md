# Run & Bun battle mod

This directory contains the battle-engine rules of Run & Bun. The mod inherits Generation 8 mechanics and is exposed as
`gen8runbun`.

The format disables Dynamax. Run & Bun does not expose that Generation 8 battle
option, so it must not appear in simulator clients or solver action lists.

Implemented from Run & Bun's documentation (Mechanic Changes, Move Changes):

- move accuracy, base power, PP, type, and secondary-effect changes;
- changed behavior for Attract, Covet, Dark Void, Defend Order, Defog,
  Destiny Bond, Explosion, Misty Explosion, Self-Destruct, Thief, and
  Thunder Wave;
- 1/16 base critical-hit chance and the Generation 8 1.5x critical multiplier;
- quarter-speed paralysis and sleep-counter reset on switch-in;
- Run & Bun behavior for Disguise, Gale Wings, Magma Armor, and Moody;
- permanent weather and terrain when created by an ability;
- 1.5x Electric, Grass, and Psychic Terrain damage;
- 1.5x Gems, half-HP confusion berries, and the Run & Bun Soul Dew;
- the documented Marill, Azumarill, and Diggersby base-stat changes.

Opt-in rule (`rulesets.ts`): "Run and Bun Base PP" gives
every move its base PP, as in the game, where Showdown gives every move three
PP Ups. Use it as `gen8runbun@@@Run and Bun Base PP`; the format id stays
`gen8runbun`. It is off by default so that the evaluation's battles replay unchanged.

Campaign behavior does not belong in the battle engine. Party healing, the
bag restriction, level caps, consumed items persisting between battles,
overworld effects, encounter tables, trainer teams, and opponent AI should be
supplied by the orchestration layer that creates and advances battles.
