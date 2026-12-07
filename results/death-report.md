# Where and why our Pokémon die

Run: `outputs/hpc/final-v1`. Built by `team_composition/death_report.py` (units fight27, fight18, fight19-20; 10 replayed seeds per box).

- *final* = the run's final team and plan on its 1,000 held-out battles per box (without the online engine, as in the main figures); *plan-free* = the screened party under the plan-free default its search started from, on the same seeds.
- A killer is the opponent on the field at the start of the turn our Pokémon fainted in, so residual damage counts against whoever is out; the replayed sample separates it.

## Leader Brawly (Dewford Gym) (fight27)

- 1000 boxes, 1,000,000 final-plan held-out battles (tiers: hard 997, searched 3); errored battles: 0 final, 0 plan-free.
- Deaths per battle: final plan **2.94 ± 0.07**, plan-free default 5.23 ± 0.04. Deathless: final 6.7%, plan-free 0.0%.

### Who knocks our Pokémon out

The opponent on the field at the start of the turn ours fainted in. Deaths per battle ± 2 SE (clustered by box); share of all deaths; share of boxes where it is the top killer; share of first deaths (the death that ends a deathless win).

| opponent | set | final: deaths/battle | share | top in boxes | first deaths | plan-free: deaths/battle | share |
|---|---|---:|---:|---:|---:|---:|---:|
| Hitmontop | Lv 20, Protective Pads, Technician; Mach Punch / Rock Slide / Fake Out / Pursuit | 0.87 ± 0.03 | 29.6% | 48.7% | 34.3% | 1.31 ± 0.02 | 25.1% |
| Lopunny | Lv 19, Eject Button, Limber; Retaliate / Headbutt / Drain Punch | 0.67 ± 0.03 | 22.9% | 20.1% | 14.3% | 1.16 ± 0.03 | 22.2% |
| Combusken | Lv 20, Lum Berry, Speed Boost; Double Kick / Incinerate / Thunder Punch / Work Up | 0.58 ± 0.03 | 19.8% | 14.1% | 35.6% | 0.91 ± 0.01 | 17.4% |
| Scraggy | Lv 21, Eviolite, Shed Skin; Feint Attack / Power Up Punch / Rock Tomb / Rest | 0.54 ± 0.03 | 18.5% | 15.0% | 5.9% | 0.81 ± 0.02 | 15.6% |
| Poliwhirl | Lv 19, Expert Belt, Water Absorb; Bubble Beam / Ice Beam / Hidden Power Grass / Superpower | 0.20 ± 0.01 | 6.9% | 1.9% | 3.5% | 0.83 ± 0.01 | 15.9% |
| Kubfu | Lv 20, Iapapa Berry, Inner Focus; Brick Break / Mega Punch / Zen Headbutt / Sucker Punch | 0.07 ± 0.01 | 2.3% | 0.2% | 6.5% | 0.21 ± 0.02 | 4.0% |

### Who dies (final plan)

Our species by share of all deaths; deaths per battle in the boxes that field it; its most common killer and that killer's share of its deaths.

| our species | boxes fielding it | deaths/battle where fielded | share of deaths | top killer |
|---|---:|---:|---:|---|
| Seadra | 521 | 0.58 ± 0.03 | 10.4% | Hitmontop (39%) |
| Prinplup | 262 | 0.59 ± 0.04 | 5.3% | Hitmontop (29%) |
| Lumineon | 230 | 0.65 ± 0.04 | 5.1% | Combusken (40%) |
| Masquerain | 227 | 0.64 ± 0.04 | 5.0% | Combusken (54%) |
| Monferno | 325 | 0.36 ± 0.02 | 4.0% | Scraggy (50%) |
| Eelektrik | 194 | 0.55 ± 0.05 | 3.6% | Hitmontop (37%) |
| Palpitoad | 182 | 0.52 ± 0.05 | 3.2% | Lopunny (36%) |
| Croagunk | 255 | 0.37 ± 0.03 | 3.2% | Scraggy (32%) |
| Grotle | 139 | 0.68 ± 0.05 | 3.2% | Hitmontop (56%) |
| Staravia | 172 | 0.46 ± 0.04 | 2.7% | Hitmontop (32%) |
| Fletchinder | 155 | 0.50 ± 0.05 | 2.6% | Combusken (40%) |
| Qwilfish | 194 | 0.39 ± 0.04 | 2.6% | Hitmontop (36%) |

### Are the deaths the same matchup every time? (final plan)

Over the 1000 boxes with at least 20 deaths in their held-out battles: the box's most common (ours, theirs) pair holds on average 27.1% of its deaths (median 25.2%) and happens in 73.8% of its battles (median 82.6%); its top killer holds 39.6% of its deaths.

### What dealt the last hit (final plan, replayed sample)

- 10,000 replayed battles (the first held-out seeds of each box), 0 not identical to their held-out record (left out), 29,310 deaths.
- By kind: a move's hit 99.1%, residual damage 0.6%, other 0.3%. A critical hit dealt 11.6% of the fatal hits.

| cause | share of deaths | of them critical | of them super effective |
|---|---:|---:|---:|
| Hitmontop: Pursuit | 14.9% | 7% | 7% |
| Lopunny: Retaliate | 12.2% | 16% | 0% |
| Combusken: Thunder Punch | 9.9% | 10% | 87% |
| Scraggy: Feint Attack | 9.9% | 7% | 3% |
| Hitmontop: Mach Punch | 9.7% | 17% | 10% |
| Scraggy: Rock Tomb | 7.8% | 9% | 39% |
| Lopunny: Headbutt | 6.1% | 12% | 0% |
| Combusken: Double Kick | 5.1% | 17% | 25% |
| Combusken: Incinerate | 4.9% | 6% | 48% |
| Hitmontop: Rock Slide | 4.6% | 13% | 85% |
| Lopunny: Drain Punch | 3.9% | 10% | 39% |
| Poliwhirl: Superpower | 2.3% | 25% | 21% |
| Poliwhirl: Ice Beam | 1.7% | 13% | 67% |
| Poliwhirl: Bubble Beam | 1.5% | 9% | 34% |
| Poliwhirl: Hidden Power | 1.3% | 8% | 72% |
| all other causes | 4.1% | | |

Fatal hits stronger than usual, by the engine's own debug line:

- Lopunny: Retaliate: doubled after a faint the turn before in 71.7% of its kills (8.7% of all deaths).
- Hitmontop: Pursuit: hit as we switched out (double power) in 24.0% of its kills (3.6% of all deaths).

## Camper Gavi (Route 110 (South)) (fight18, optional)

- 1000 boxes, 1,000,000 final-plan held-out battles (tiers: hard 984, searched 16); errored battles: 0 final, 0 plan-free.
- Deaths per battle: final plan **1.98 ± 0.07**, plan-free default 4.99 ± 0.05. Deathless: final 20.9%, plan-free 0.0%.

### Who knocks our Pokémon out

The opponent on the field at the start of the turn ours fainted in. Deaths per battle ± 2 SE (clustered by box); share of all deaths; share of boxes where it is the top killer; share of first deaths (the death that ends a deathless win).

| opponent | set | final: deaths/battle | share | top in boxes | first deaths | plan-free: deaths/battle | share |
|---|---|---:|---:|---:|---:|---:|---:|
| Eelektrik | Lv 17, Sitrus Berry, Levitate; Shock Wave / Mega Drain / Super Fang / Toxic | 0.61 ± 0.03 | 30.7% | 34.9% | 34.7% | 1.62 ± 0.03 | 32.4% |
| Sunflora | Lv 16, Lum Berry, Chlorophyll; Energy Ball / Sludge Bomb / Leech Seed / Grass Whistle | 0.49 ± 0.02 | 24.9% | 23.8% | 16.0% | 0.86 ± 0.02 | 17.3% |
| Dustox | Lv 17, Black Sludge, Shield Dust; Venoshock / Infestation / Roost / Toxic | 0.49 ± 0.03 | 24.7% | 30.0% | 13.8% | 0.95 ± 0.03 | 19.1% |
| Ponyta | Lv 17, Sitrus Berry, Flame Body; Flame Wheel / Play Rough / Double Kick | 0.22 ± 0.02 | 11.3% | 5.9% | 16.4% | 1.05 ± 0.01 | 21.1% |
| Bibarel | Lv 16, Lum Berry, Unaware; Headbutt / Aqua Jet / Pluck / Super Fang | 0.17 ± 0.02 | 8.4% | 5.4% | 19.2% | 0.50 ± 0.03 | 10.1% |

### Who dies (final plan)

Our species by share of all deaths; deaths per battle in the boxes that field it; its most common killer and that killer's share of its deaths.

| our species | boxes fielding it | deaths/battle where fielded | share of deaths | top killer |
|---|---:|---:|---:|---|
| Monferno | 323 | 0.30 ± 0.03 | 5.0% | Eelektrik (31%) |
| Qwilfish | 303 | 0.29 ± 0.03 | 4.5% | Eelektrik (31%) |
| Litleo | 186 | 0.41 ± 0.04 | 3.9% | Eelektrik (40%) |
| Sizzlipede | 176 | 0.44 ± 0.04 | 3.9% | Eelektrik (46%) |
| Buizel | 191 | 0.40 ± 0.05 | 3.8% | Dustox (36%) |
| Prinplup | 266 | 0.27 ± 0.03 | 3.7% | Dustox (34%) |
| Staravia | 178 | 0.38 ± 0.04 | 3.4% | Eelektrik (25%) |
| Salandit | 227 | 0.27 ± 0.03 | 3.1% | Sunflora (48%) |
| Tentacool | 132 | 0.46 ± 0.06 | 3.1% | Dustox (32%) |
| Houndour | 131 | 0.42 ± 0.05 | 2.8% | Sunflora (45%) |
| Croagunk | 124 | 0.44 ± 0.05 | 2.7% | Sunflora (42%) |
| Staryu | 135 | 0.39 ± 0.05 | 2.7% | Eelektrik (34%) |

### Are the deaths the same matchup every time? (final plan)

Over the 999 boxes with at least 20 deaths in their held-out battles: the box's most common (ours, theirs) pair holds on average 30.8% of its deaths (median 28.1%) and happens in 56.6% of its battles (median 52.2%); its top killer holds 46.4% of its deaths.

### What dealt the last hit (final plan, replayed sample)

- 10,000 replayed battles (the first held-out seeds of each box), 0 not identical to their held-out record (left out), 19,533 deaths.
- By kind: a move's hit 85.2%, residual damage 12.7%, other 2.0%. A critical hit dealt 11.8% of the fatal hits.

| cause | share of deaths | of them critical | of them super effective |
|---|---:|---:|---:|
| Eelektrik: Shock Wave | 19.1% | 17% | 37% |
| Dustox: Venoshock | 16.5% | 8% | 5% |
| Sunflora: Sludge Bomb | 12.3% | 13% | 5% |
| Sunflora: Energy Ball | 10.5% | 9% | 32% |
| poison | 7.7% | 0% | 0% |
| Ponyta: Play Rough | 5.5% | 29% | 4% |
| Eelektrik: Mega Drain | 4.6% | 7% | 35% |
| Dustox: Infestation | 3.7% | 7% | 31% |
| Infestation (trap or delayed damage) | 3.1% | 0% | 0% |
| Bibarel: Aqua Jet | 2.9% | 24% | 58% |
| Ponyta: Flame Wheel | 2.9% | 25% | 24% |
| Bibarel: Headbutt | 2.7% | 16% | 0% |
| Ponyta: Double Kick | 2.4% | 14% | 35% |
| our own Explosion (self-KO, no damage line) | 2.0% | 0% | 0% |
| Bibarel: Pluck | 1.8% | 24% | 76% |
| all other causes | 2.3% | | |

## Team Aqua Grunt 1 + Team Aqua Grunt 2 (Slateport Museum), gauntlet (fight19-20)

- 1000 boxes, 1,000,000 final-plan held-out battles (tiers: hard 773, searched 227); errored battles: 0 final, 0 plan-free.
- Deaths per battle: final plan **0.58 ± 0.03**, plan-free default 2.97 ± 0.04. Deathless: final 63.0%, plan-free 0.3%.

### Who knocks our Pokémon out

The opponent on the field at the start of the turn ours fainted in. Deaths per battle ± 2 SE (clustered by box); share of all deaths; share of boxes where it is the top killer; share of first deaths (the death that ends a deathless win).

| opponent | set | final: deaths/battle | share | top in boxes | first deaths | plan-free: deaths/battle | share |
|---|---|---:|---:|---:|---:|---:|---:|
| Whirlipede (battle 2) | Lv 16, Rocky Helmet, Speed Boost; Venoshock / Poison Tail / Pin Missile / Rollout | 0.33 ± 0.02 | 56.7% | 75.1% | 54.3% | 0.74 ± 0.02 | 25.0% |
| Frillish (battle 2) | Lv 15, Lum Berry, Cursed Body; Hex / Water Pulse / Shock Wave / Recover | 0.09 ± 0.01 | 16.2% | 11.0% | 11.7% | 0.85 ± 0.01 | 28.5% |
| Skrelp (battle 1) | Lv 16, Black Sludge, Poison Point; Water Pulse / Acid / Protect / Toxic | 0.06 ± 0.00 | 10.8% | 8.3% | 15.6% | 0.36 ± 0.02 | 12.1% |
| Tirtouga (battle 1) | Lv 16, Rindo Berry, Solid Rock; Ancient Power / Brine / Aqua Jet / Mud Shot | 0.04 ± 0.01 | 7.4% | 2.5% | 7.5% | 0.66 ± 0.02 | 22.1% |
| Mareanie (battle 2) | Lv 16, Black Sludge, Merciless; Venoshock / Baneful Bunker / Soak / Toxic | 0.04 ± 0.00 | 7.0% | 2.6% | 8.0% | 0.28 ± 0.01 | 9.4% |
| Murkrow (battle 1) | Lv 15, Lum Berry, Insomnia; Wing Attack / Payback / Night Shade | 0.01 ± 0.00 | 1.9% | 0.5% | 2.9% | 0.08 ± 0.01 | 2.8% |

### Deaths by battle of the gauntlet

| battle | final: deaths/battle | plan-free: deaths/battle |
|---|---:|---:|
| 1 | 0.12 ± 0.01 | 1.10 ± 0.03 |
| 2 | 0.46 ± 0.03 | 1.87 ± 0.03 |

### Who dies (final plan)

Our species by share of all deaths; deaths per battle in the boxes that field it; its most common killer and that killer's share of its deaths.

| our species | boxes fielding it | deaths/battle where fielded | share of deaths | top killer |
|---|---:|---:|---:|---|
| Palpitoad | 358 | 0.12 ± 0.01 | 7.5% | Whirlipede (57%) |
| Remoraid | 400 | 0.09 ± 0.01 | 6.5% | Whirlipede (44%) |
| Luxio | 200 | 0.18 ± 0.03 | 6.2% | Whirlipede (81%) |
| Flaaffy | 205 | 0.13 ± 0.02 | 4.6% | Whirlipede (61%) |
| Lombre | 343 | 0.08 ± 0.01 | 4.5% | Whirlipede (82%) |
| Tynamo | 164 | 0.12 ± 0.02 | 3.5% | Whirlipede (42%) |
| Grotle | 267 | 0.08 ± 0.01 | 3.5% | Whirlipede (70%) |
| Carvanha | 189 | 0.10 ± 0.02 | 3.3% | Whirlipede (43%) |
| Deerling | 129 | 0.15 ± 0.03 | 3.2% | Whirlipede (81%) |
| Prinplup | 221 | 0.08 ± 0.01 | 3.0% | Skrelp (31%) |
| Deerling-Autumn | 80 | 0.17 ± 0.05 | 2.4% | Whirlipede (87%) |
| Chewtle | 155 | 0.09 ± 0.02 | 2.3% | Frillish (37%) |

### Are the deaths the same matchup every time? (final plan)

Over the 991 boxes with at least 20 deaths in their held-out battles: the box's most common (ours, theirs) pair holds on average 37.5% of its deaths (median 34.0%) and happens in 21.2% of its battles (median 14.7%); its top killer holds 59.3% of its deaths.

### What dealt the last hit (final plan, replayed sample)

- 10,000 replayed battles (the first held-out seeds of each box), 0 not identical to their held-out record (left out), 6,328 deaths.
- By kind: a move's hit 87.5%, residual damage 12.3%, other 0.2%. A critical hit dealt 17.1% of the fatal hits.

| cause | share of deaths | of them critical | of them super effective |
|---|---:|---:|---:|
| Whirlipede: Pin Missile | 21.2% | 16% | 51% |
| Whirlipede: Rollout | 17.1% | 11% | 17% |
| Whirlipede: Venoshock | 8.6% | 8% | 35% |
| poison | 7.9% | 0% | 0% |
| Mareanie: Venoshock | 7.2% | 60% | 1% |
| Frillish: Hex | 5.5% | 26% | 1% |
| Frillish: Water Pulse | 5.1% | 11% | 39% |
| Whirlipede: Poison Tail | 5.1% | 13% | 44% |
| Frillish: Shock Wave | 4.4% | 20% | 87% |
| Rocky Helmet (Whirlipede) | 3.6% | 0% | 0% |
| Skrelp: Water Pulse | 3.3% | 26% | 3% |
| Tirtouga: Aqua Jet | 2.5% | 12% | 5% |
| Skrelp: Acid | 2.3% | 34% | 14% |
| Tirtouga: Ancient Power | 1.5% | 24% | 22% |
| Tirtouga: Brine | 1.2% | 14% | 12% |
| all other causes | 3.5% | | |
