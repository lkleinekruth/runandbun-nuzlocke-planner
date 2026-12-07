# All fights: box planner results (updated 2026-11-04 10:10)

Per fight, means over the planned boxes. Screened = the screened party under the better of the two
plan-free defaults (the trainer AI's clicks for our side, or the highest-damage move); final = the
searched team and plan (the screened ones for trivial fights). Tiers: trivial = no search needed,
searched = plan + move + item search, hard = still below the hard-tier deathless rate after that
search: the same search on the party screen's next best parties, the best party picked on validation
seeds (plus plan searches from scratch when --restarts is set). Win rates
and deaths on the held-out seeds. Killers = opponent species out when our Pokémon fainted (final, all
boxes). Engine = the online turn engine on its first held-out seeds, on units below the engine gate.

| fight | trainer | boxes | tiers | screened win / deathless | final win | ≤0 | ≤1 | ≤2 deaths | deaths/battle | worst box ≤0 | engine ≤0 plan→engine (boxes) | killers | min/box |
|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---|---|---:|
| fight01 | Pokemon Trainer May (Route 103) | 100 | searched 2, trivial 98 | 100.0% / 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 | 98.0% | - | torchic 38, mudkip 3 | 0.1 |
| fight02 | Youngster Calvin (Route 102) | 100 | searched 79, trivial 21 | 100.0% / 98.0% | 100.0% | 98.9% | 100.0% | 100.0% | 0.01 | 96.2% | - | rookidee 1009, lillipup 68, poochyena 3 | 1.9 |
| fight03 | Bug Catcher Rick (Route 102) | 100 | searched 65, trivial 35 | 100.0% / 65.0% | 100.0% | 99.8% | 100.0% | 100.0% | 0.00 | 96.9% | - | sizzlipede 127, pineco 66, grubbin 32 | 1.9 |
| fight04 | Youngster Allen (Route 102) | 100 | searched 46, trivial 54 | 100.0% / 94.6% | 100.0% | 99.8% | 100.0% | 100.0% | 0.00 | 98.9% | - | psyduck 128, litleo 41, skiddo 4 | 1.1 |
| fight05 | Lass Tiana (Route 102) | 100 | hard 7, searched 93 | 100.0% / 69.4% | 100.0% | 89.8% | 99.6% | 100.0% | 0.11 | 74.9% | - | spinda 10053, swirlix 487 | 6.4 |
| fight06 | Triathlete Mikey (Route 104 (South)) | 100 | hard 1, searched 86, trivial 13 | 100.0% / 25.0% | 100.0% | 97.5% | 99.7% | 99.9% | 0.03 | 79.1% | - | yanma 1465, clobbopus 1118, krabby 404 | 7.4 |
| fight07 | Fisherman Darian (Route 104 (South)) | 100 | searched 93, trivial 7 | 100.0% / 62.3% | 100.0% | 98.8% | 99.9% | 100.0% | 0.01 | 93.2% | - | magikarp 1346 | 4.1 |
| fight08 | Lady Cindy (Route 104 (South)) | 100 | searched 100 | 99.8% / 3.6% | 99.9% | 94.4% | 98.8% | 99.5% | 0.08 | 81.3% | - | phanpy 4470, jigglypuff 2542, minccino 703 | 16.8 |
| fight09 | Team Aqua Grunt (Route 104 (South)) | 100 | hard 27, searched 64, trivial 9 | 96.2% / 21.7% | 99.0% | 87.9% | 95.9% | 98.0% | 0.22 | 31.7% | - | exeggcute 8799, croagunk 6397, carvanha 5454 | 12.0 |
| fight10 | Fisherman Elliot (Route 106) | 100 | searched 88, trivial 12 | 100.0% / 73.1% | 100.0% | 98.3% | 99.9% | 100.0% | 0.02 | 90.9% | - | lombre 1302, staryu 274, arrokuda 205 | 7.1 |
| fight11 | Ruin Maniac Georgie (Route 106) | 100 | hard 9, searched 82, trivial 9 | 100.0% / 50.2% | 100.0% | 93.3% | 99.2% | 99.8% | 0.08 | 23.6% | - | munchlax 5993, mawile 971, sandygast 644, dwebble 134 | 10.1 |
| fight12 | Tuber Chandler (Route 109) | 100 | hard 1, searched 96, trivial 3 | 100.0% / 48.8% | 99.9% | 98.1% | 99.7% | 99.9% | 0.03 | 73.3% | - | elekid 1285, magby 1113, smoochum 108 | 6.7 |
| fight13 | Tuber Lola (Route 109) | 100 | searched 98, trivial 2 | 100.0% / 52.6% | 100.0% | 98.3% | 99.9% | 100.0% | 0.02 | 88.6% | - | herdier 1649, fletchinder 139 | 4.6 |
| fight14 | Sailor Edmond (Route 109) | 100 | hard 5, searched 89, trivial 6 | 100.0% / 48.5% | 100.0% | 94.3% | 99.2% | 99.8% | 0.07 | 39.9% | - | buizel 3547, palpitoad 2900, wingull 254 | 9.3 |
| fight15 | Fisherman Bill (Route 109) | 100 | hard 1, searched 13, trivial 86 | 100.0% / 95.4% | 100.0% | 99.3% | 99.9% | 100.0% | 0.01 | 48.5% | - | scatterbug 463, wurmple 231, blipbug 81, weedle 66 | 1.6 |
| fight16 | Tuber Ricky (Route 109) | 100 | hard 9, searched 91 | 100.0% / 10.8% | 100.0% | 94.6% | 98.9% | 99.7% | 0.07 | 57.9% | - | luxio 4460, nidorino 2053, aipom 404 | 15.5 |
| fight17 | Tuber Hailey (Route 109) | 100 | hard 5, searched 95 | 100.0% / 32.6% | 100.0% | 92.7% | 98.8% | 99.7% | 0.09 | 20.4% | - | nidorina 4697, flaaffy 3268, mienfoo 817 | 12.4 |
| fight18 | Camper Gavi (Route 110 (South)) (optional) | 100 | hard 100 | 53.1% / 0.0% | 86.8% | 11.4% | 34.6% | 57.3% | 2.52 | 0.0% | - | eelektrik 81596, dustox 53000, sunflora 51879, bibarel 24521 | 33.8 |
| fight19-20 | Team Aqua Grunt 1 + Team Aqua Grunt 2 (Slateport Museum), gauntlet | 100 | hard 75, searched 25 | 96.2% / 0.4% | 98.4% | 53.7% | 81.8% | 92.9% | 0.79 | 0.0% | - | whirlipede 41272, frillish 12442, skrelp 8384, mareanie 5464 | 33.1 |
| fight21 | Battle Girl Laura (Dewford Gym) | 100 | searched 46, trivial 54 | 100.0% / 80.2% | 100.0% | 99.4% | 100.0% | 100.0% | 0.01 | 94.1% | - | stufful 426, mankey 169, riolu 6 | 2.6 |
| fight22 | Sailor Brenden (Dewford Gym) | 100 | hard 2, searched 59, trivial 39 | 100.0% / 81.8% | 100.0% | 97.8% | 99.8% | 99.9% | 0.02 | 54.7% | - | heracross 2334, farfetchdgalar 104 | 2.7 |
| fight23 | Battle Girl Lilith (Dewford Gym) | 100 | searched 54, trivial 46 | 100.0% / 90.7% | 100.0% | 99.6% | 100.0% | 100.0% | 0.00 | 95.7% | - | ledian 331, mankey 76, makuhita 3 | 3.3 |
| fight24 | Black Belt Cristian (Dewford Gym) | 100 | hard 11, searched 85, trivial 4 | 100.0% / 37.0% | 100.0% | 92.4% | 99.0% | 99.8% | 0.09 | 58.5% | - | gurdurr 4641, machoke 2842, meditite 1303 | 12.1 |
| fight25 | Black Belt Takao (Dewford Gym) | 100 | searched 94, trivial 6 | 100.0% / 44.1% | 100.0% | 98.5% | 99.9% | 100.0% | 0.02 | 86.1% | - | mienfoo 1045, buneary 544, breloom 152 | 8.2 |
| fight26 | Battle Girl Jocelyn (Dewford Gym) | 100 | hard 8, searched 92 | 100.0% / 36.0% | 100.0% | 92.7% | 99.1% | 99.8% | 0.09 | 45.9% | - | hakamoo 3049, pignite 2512, golett 1600, kecleon 1234 | 17.0 |
| fight27 | Leader Brawly (Dewford Gym) | 100 | hard 100 | 51.2% / 0.0% | 83.2% | 5.0% | 20.1% | 42.1% | 3.11 | 0.0% | - | hitmontop 84660, lopunny 63630, combusken 52155, scraggy 50138 | 49.4 |

Gauntlet fight19-20 (final plans, per box): battle reached / won / our mean deaths after it
- battle 1: 100.0% / 100.0% / 0.30; battle 2: 100.0% / 99.0% / 0.92
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 100.0% / 0.19
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 100.0% / 0.39
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 99.3% / 1.00
- battle 1: 100.0% / 99.6% / 0.51; battle 2: 99.6% / 95.3% / 1.80
- battle 1: 100.0% / 100.0% / 0.72; battle 2: 100.0% / 98.6% / 2.09
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 99.9% / 0.23
- battle 1: 100.0% / 100.0% / 0.11; battle 2: 100.0% / 99.6% / 0.29
- battle 1: 100.0% / 99.9% / 0.09; battle 2: 99.9% / 99.3% / 0.91
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.9% / 0.46
- battle 1: 100.0% / 100.0% / 0.00; battle 2: 100.0% / 99.9% / 0.12
- battle 1: 100.0% / 99.9% / 0.13; battle 2: 99.9% / 99.5% / 0.41
- battle 1: 100.0% / 100.0% / 0.12; battle 2: 100.0% / 97.6% / 1.41
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 100.0% / 0.53
- battle 1: 100.0% / 100.0% / 0.11; battle 2: 100.0% / 100.0% / 0.61
- battle 1: 100.0% / 99.8% / 0.27; battle 2: 99.8% / 98.7% / 0.85
- battle 1: 100.0% / 100.0% / 0.15; battle 2: 100.0% / 99.4% / 0.99
- battle 1: 100.0% / 100.0% / 0.10; battle 2: 100.0% / 99.1% / 0.93
- battle 1: 100.0% / 100.0% / 0.00; battle 2: 100.0% / 100.0% / 0.01
- battle 1: 100.0% / 99.9% / 0.06; battle 2: 99.9% / 99.6% / 0.42
- battle 1: 100.0% / 100.0% / 0.07; battle 2: 100.0% / 99.8% / 0.68
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.8% / 0.38
- battle 1: 100.0% / 99.8% / 0.04; battle 2: 99.8% / 99.7% / 0.95
- battle 1: 100.0% / 99.8% / 0.33; battle 2: 99.8% / 90.4% / 1.55
- battle 1: 100.0% / 99.5% / 0.28; battle 2: 99.5% / 98.3% / 0.63
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 99.6% / 0.78
- battle 1: 100.0% / 100.0% / 0.18; battle 2: 100.0% / 95.7% / 1.53
- battle 1: 100.0% / 100.0% / 0.05; battle 2: 100.0% / 99.0% / 0.47
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 99.3% / 0.14
- battle 1: 100.0% / 99.7% / 0.20; battle 2: 99.7% / 98.6% / 0.96
- battle 1: 100.0% / 100.0% / 0.01; battle 2: 100.0% / 99.9% / 0.02
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 99.7% / 0.23
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 99.7% / 0.07
- battle 1: 100.0% / 99.9% / 0.12; battle 2: 99.9% / 93.5% / 1.45
- battle 1: 100.0% / 100.0% / 0.25; battle 2: 100.0% / 98.8% / 1.16
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.9% / 0.10
- battle 1: 100.0% / 99.9% / 0.62; battle 2: 99.9% / 95.2% / 1.38
- battle 1: 100.0% / 100.0% / 0.21; battle 2: 100.0% / 98.7% / 0.78
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 98.0% / 0.51
- battle 1: 100.0% / 99.8% / 0.14; battle 2: 99.8% / 97.5% / 0.50
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 100.0% / 0.15
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.9% / 0.07
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 99.8% / 0.17
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 99.8% / 0.46
- battle 1: 100.0% / 100.0% / 0.12; battle 2: 100.0% / 99.6% / 0.17
- battle 1: 100.0% / 99.9% / 0.01; battle 2: 99.9% / 99.9% / 0.05
- battle 1: 100.0% / 99.9% / 0.11; battle 2: 99.9% / 99.4% / 0.62
- battle 1: 100.0% / 100.0% / 0.12; battle 2: 100.0% / 99.7% / 0.31
- battle 1: 100.0% / 99.9% / 0.08; battle 2: 99.9% / 99.4% / 0.13
- battle 1: 100.0% / 98.4% / 0.43; battle 2: 98.4% / 87.3% / 1.74
- battle 1: 100.0% / 99.9% / 0.06; battle 2: 99.9% / 98.3% / 1.35
- battle 1: 100.0% / 100.0% / 0.01; battle 2: 100.0% / 100.0% / 0.05
- battle 1: 100.0% / 100.0% / 0.34; battle 2: 100.0% / 89.8% / 1.85
- battle 1: 100.0% / 100.0% / 0.28; battle 2: 100.0% / 99.9% / 0.53
- battle 1: 100.0% / 100.0% / 0.01; battle 2: 100.0% / 100.0% / 0.09
- battle 1: 100.0% / 99.9% / 0.04; battle 2: 99.9% / 99.9% / 0.14
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 100.0% / 0.11
- battle 1: 100.0% / 100.0% / 0.13; battle 2: 100.0% / 99.4% / 1.48
- battle 1: 100.0% / 100.0% / 0.17; battle 2: 100.0% / 100.0% / 0.35
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 99.6% / 0.29
- battle 1: 100.0% / 100.0% / 0.15; battle 2: 100.0% / 99.3% / 2.21
- battle 1: 100.0% / 100.0% / 0.12; battle 2: 100.0% / 98.2% / 0.92
- battle 1: 100.0% / 99.9% / 0.11; battle 2: 99.9% / 99.5% / 0.61
- battle 1: 100.0% / 99.9% / 0.66; battle 2: 99.9% / 89.0% / 1.74
- battle 1: 100.0% / 99.1% / 0.36; battle 2: 99.1% / 95.7% / 1.41
- battle 1: 100.0% / 100.0% / 0.18; battle 2: 100.0% / 98.1% / 0.70
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 99.9% / 0.23
- battle 1: 100.0% / 100.0% / 0.11; battle 2: 100.0% / 98.8% / 1.39
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 100.0% / 0.06
- battle 1: 100.0% / 99.7% / 0.04; battle 2: 99.7% / 99.4% / 0.25
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 99.0% / 0.88
- battle 1: 100.0% / 99.9% / 0.03; battle 2: 99.9% / 99.9% / 0.07
- battle 1: 100.0% / 100.0% / 1.01; battle 2: 100.0% / 97.8% / 2.13
- battle 1: 100.0% / 100.0% / 0.07; battle 2: 100.0% / 99.4% / 0.56
- battle 1: 100.0% / 100.0% / 0.37; battle 2: 100.0% / 98.3% / 1.42
- battle 1: 100.0% / 99.9% / 0.13; battle 2: 99.9% / 96.8% / 1.59
- battle 1: 100.0% / 99.9% / 0.19; battle 2: 99.9% / 97.0% / 1.15
- battle 1: 100.0% / 99.2% / 0.36; battle 2: 99.2% / 97.1% / 0.90
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.9% / 0.43
- battle 1: 100.0% / 100.0% / 0.12; battle 2: 100.0% / 97.8% / 1.13
- battle 1: 100.0% / 99.8% / 0.17; battle 2: 99.8% / 99.1% / 1.46
- battle 1: 100.0% / 99.7% / 0.70; battle 2: 99.7% / 86.8% / 2.82
- battle 1: 100.0% / 99.9% / 0.05; battle 2: 99.9% / 98.9% / 0.89
- battle 1: 100.0% / 99.9% / 0.16; battle 2: 99.9% / 99.5% / 0.38
- battle 1: 100.0% / 100.0% / 0.17; battle 2: 100.0% / 99.8% / 0.40
- battle 1: 100.0% / 100.0% / 0.81; battle 2: 100.0% / 95.4% / 2.16
- battle 1: 100.0% / 100.0% / 0.15; battle 2: 100.0% / 96.3% / 0.98
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.9% / 0.91
- battle 1: 100.0% / 100.0% / 1.11; battle 2: 100.0% / 96.6% / 1.51
- battle 1: 100.0% / 100.0% / 0.00; battle 2: 100.0% / 100.0% / 0.02
- battle 1: 100.0% / 99.9% / 0.12; battle 2: 99.9% / 99.3% / 0.76
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 99.9% / 0.52
- battle 1: 100.0% / 99.9% / 0.08; battle 2: 99.9% / 99.6% / 0.96
- battle 1: 100.0% / 100.0% / 0.14; battle 2: 100.0% / 99.8% / 0.43
- battle 1: 100.0% / 100.0% / 0.18; battle 2: 100.0% / 99.0% / 1.65
- battle 1: 100.0% / 99.4% / 0.21; battle 2: 99.4% / 95.1% / 0.94
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 98.6% / 0.58
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 99.5% / 0.23
- battle 1: 100.0% / 99.8% / 0.21; battle 2: 99.8% / 98.9% / 1.74
- battle 1: 100.0% / 99.9% / 0.11; battle 2: 99.9% / 99.5% / 0.54

## Per box (run)

Deaths per battle of each fight's final plan, summed over the planned fights. Each fight starts from the
run's full box (fights are independent; deaths do not carry over), so the sum is how many Pokémon the
run would lose in expectation if every fight were played from a full box.

| box | starter | fights planned | sum of deaths/battle | lowest final win | fights below 99% deathless |
|---:|---|---:|---:|---:|---|
| 1 | Turtwig | 26 | 6.90 | 71.9% | fight05 95.2%, fight07 98.5%, fight08 95.9%, fight09 97.8%, fight10 98.9%, fight12 96.8%, fight13 95.6%, fight18 15.1%, fight19-20 50.5%, fight22 83.4%, fight24 97.4%, fight26 95.5%, fight27 0.7% |
| 2 | Piplup | 26 | 5.37 | 90.9% | fight02 98.8%, fight05 94.6%, fight07 93.2%, fight08 94.7%, fight17 97.1%, fight18 44.2%, fight19-20 83.9%, fight26 90.6%, fight27 0.0% |
| 3 | Turtwig | 26 | 7.05 | 76.4% | fight02 98.9%, fight05 82.6%, fight07 97.4%, fight08 94.9%, fight16 98.2%, fight18 0.0%, fight19-20 72.5%, fight26 97.9%, fight27 0.1% |
| 4 | Piplup | 26 | 8.81 | 81.7% | fight02 98.2%, fight05 87.5%, fight06 96.7%, fight07 96.8%, fight08 96.5%, fight09 88.1%, fight10 98.2%, fight12 97.3%, fight13 98.1%, fight14 92.6%, fight16 98.7%, fight17 91.9%, fight18 0.0%, fight19-20 27.4%, fight21 94.6%, fight23 98.6%, fight24 87.0%, fight25 98.6%, fight26 98.4%, fight27 0.5% |
| 5 | Chimchar | 26 | 11.17 | 87.4% | fight02 98.3%, fight05 83.8%, fight06 96.8%, fight08 88.8%, fight09 49.0%, fight10 98.2%, fight11 98.4%, fight12 98.8%, fight14 39.9%, fight16 92.2%, fight17 92.9%, fight18 0.0%, fight19-20 12.3%, fight24 92.2%, fight26 87.8%, fight27 0.0% |
| 6 | Piplup | 26 | 9.71 | 75.0% | fight05 89.7%, fight06 97.4%, fight08 90.6%, fight09 90.1%, fight10 97.0%, fight11 85.1%, fight13 96.8%, fight14 94.0%, fight16 57.9%, fight17 48.3%, fight18 14.9%, fight19-20 4.0%, fight25 98.7%, fight26 93.0%, fight27 0.2% |
| 7 | Piplup | 26 | 7.51 | 83.5% | fight05 76.9%, fight07 98.8%, fight08 97.4%, fight10 98.3%, fight14 97.9%, fight16 98.0%, fight17 93.0%, fight18 0.0%, fight19-20 83.6%, fight24 91.7%, fight26 91.0%, fight27 0.0% |
| 8 | Turtwig | 26 | 7.50 | 67.8% | fight01 98.0%, fight05 95.8%, fight06 96.9%, fight08 96.7%, fight09 90.4%, fight10 98.7%, fight11 74.2%, fight13 97.2%, fight17 95.1%, fight18 16.5%, fight19-20 81.1%, fight24 92.6%, fight26 45.9%, fight27 0.0% |
| 9 | Turtwig | 26 | 7.35 | 73.1% | fight05 92.3%, fight08 91.8%, fight09 98.1%, fight11 91.5%, fight12 98.7%, fight17 95.7%, fight18 3.7%, fight19-20 40.2%, fight24 93.5%, fight25 98.9%, fight26 77.4%, fight27 0.0% |
| 10 | Turtwig | 26 | 7.72 | 94.7% | fight02 98.6%, fight05 83.4%, fight06 83.1%, fight08 88.8%, fight09 77.8%, fight10 98.6%, fight11 86.3%, fight13 95.8%, fight14 98.9%, fight16 94.6%, fight17 83.6%, fight18 0.0%, fight19-20 67.6%, fight21 98.0%, fight24 68.7%, fight26 94.7%, fight27 0.0% |
| 11 | Piplup | 26 | 3.03 | 97.5% | fight02 98.6%, fight05 93.8%, fight07 96.3%, fight08 93.0%, fight09 73.7%, fight11 97.6%, fight17 96.2%, fight18 53.8%, fight19-20 91.2%, fight24 96.2%, fight26 97.5%, fight27 37.8% |
| 12 | Piplup | 26 | 8.51 | 73.3% | fight02 97.9%, fight05 87.5%, fight06 93.4%, fight07 98.1%, fight08 97.9%, fight09 98.0%, fight10 96.1%, fight11 94.8%, fight12 97.6%, fight13 98.3%, fight15 98.7%, fight16 97.3%, fight17 93.4%, fight18 0.0%, fight19-20 71.4%, fight21 95.1%, fight24 60.3%, fight25 98.5%, fight26 94.3%, fight27 0.0% |
| 13 | Chimchar | 26 | 7.35 | 96.5% | fight03 96.9%, fight05 85.2%, fight06 79.1%, fight07 97.4%, fight08 84.2%, fight09 91.4%, fight10 98.6%, fight11 95.6%, fight12 98.7%, fight16 93.7%, fight17 94.4%, fight18 0.0%, fight19-20 15.9%, fight24 86.2%, fight26 96.0%, fight27 27.7% |
| 14 | Piplup | 26 | 11.64 | 70.3% | fight02 97.6%, fight05 83.1%, fight06 95.6%, fight07 98.6%, fight08 91.9%, fight09 46.5%, fight10 97.9%, fight14 98.7%, fight16 97.9%, fight17 93.6%, fight18 0.0%, fight19-20 59.4%, fight22 98.0%, fight23 98.9%, fight24 98.6%, fight26 94.0%, fight27 0.0% |
| 15 | Turtwig | 26 | 11.40 | 44.0% | fight02 98.7%, fight05 86.6%, fight06 92.0%, fight07 98.1%, fight08 92.9%, fight09 75.3%, fight11 23.6%, fight12 95.9%, fight13 88.6%, fight14 95.5%, fight15 94.2%, fight16 86.9%, fight17 20.4%, fight18 1.0%, fight19-20 52.0%, fight24 96.8%, fight25 98.6%, fight26 82.7%, fight27 0.0% |
| 16 | Chimchar | 26 | 7.81 | 80.3% | fight02 98.8%, fight05 88.9%, fight07 98.7%, fight08 97.6%, fight09 98.2%, fight10 97.4%, fight11 82.4%, fight13 93.1%, fight14 90.3%, fight16 85.5%, fight17 86.2%, fight18 0.9%, fight19-20 51.7%, fight26 96.2%, fight27 0.0% |
| 17 | Turtwig | 26 | 7.91 | 91.1% | fight02 98.8%, fight05 83.5%, fight06 83.3%, fight08 92.3%, fight09 31.7%, fight10 98.2%, fight11 93.0%, fight12 96.8%, fight13 94.9%, fight14 98.2%, fight17 82.5%, fight18 3.7%, fight19-20 30.2%, fight24 94.2%, fight26 96.9%, fight27 0.0% |
| 18 | Piplup | 26 | 7.11 | 70.0% | fight02 98.5%, fight05 86.8%, fight06 97.4%, fight07 98.9%, fight08 95.8%, fight10 96.9%, fight14 82.9%, fight16 98.1%, fight17 98.6%, fight18 0.0%, fight19-20 33.5%, fight26 93.0%, fight27 0.0% |
| 19 | Turtwig | 26 | 4.58 | 84.8% | fight05 95.9%, fight08 93.7%, fight09 98.6%, fight11 98.1%, fight16 96.5%, fight17 98.2%, fight18 44.4%, fight19-20 98.9%, fight24 93.0%, fight25 97.0%, fight26 87.1%, fight27 0.3% |
| 20 | Chimchar | 26 | 4.75 | 94.5% | fight02 97.6%, fight05 93.2%, fight07 97.4%, fight08 94.7%, fight10 96.2%, fight11 98.0%, fight12 98.9%, fight16 80.4%, fight17 91.2%, fight18 33.3%, fight19-20 68.5%, fight24 91.8%, fight25 92.4%, fight26 87.5%, fight27 5.0% |
| 21 | Piplup | 26 | 8.26 | 40.1% | fight02 98.7%, fight05 85.5%, fight08 95.4%, fight10 97.0%, fight11 98.7%, fight12 84.3%, fight13 98.6%, fight14 90.9%, fight16 96.4%, fight17 94.7%, fight18 26.8%, fight19-20 52.8%, fight24 93.3%, fight26 93.3%, fight27 0.0% |
| 22 | Turtwig | 26 | 7.69 | 63.1% | fight03 98.7%, fight05 95.8%, fight06 96.3%, fight08 97.2%, fight11 95.6%, fight12 96.3%, fight13 97.9%, fight14 97.9%, fight17 96.5%, fight18 0.0%, fight19-20 70.6%, fight24 97.7%, fight25 95.6%, fight26 84.2%, fight27 0.0% |
| 23 | Chimchar | 26 | 6.45 | 93.0% | fight05 93.5%, fight08 94.0%, fight09 91.4%, fight10 93.9%, fight13 97.9%, fight16 67.9%, fight17 92.1%, fight18 0.0%, fight19-20 21.0%, fight22 96.8%, fight24 97.6%, fight26 87.5%, fight27 2.6% |
| 24 | Chimchar | 26 | 6.29 | 90.4% | fight05 95.8%, fight08 97.1%, fight09 90.2%, fight10 98.1%, fight11 69.9%, fight14 61.0%, fight17 94.8%, fight18 28.6%, fight19-20 35.6%, fight24 97.4%, fight26 97.1%, fight27 0.0% |
| 25 | Piplup | 26 | 9.26 | 69.0% | fight02 98.8%, fight05 92.7%, fight06 97.6%, fight08 97.0%, fight09 88.2%, fight10 96.6%, fight13 96.7%, fight14 90.8%, fight17 98.0%, fight18 0.0%, fight19-20 59.6%, fight22 97.6%, fight26 96.4%, fight27 0.1% |
| 26 | Chimchar | 26 | 7.76 | 81.7% | fight05 77.7%, fight06 83.7%, fight07 98.6%, fight08 91.2%, fight09 65.6%, fight10 98.7%, fight11 97.1%, fight12 98.9%, fight13 98.5%, fight14 96.9%, fight16 96.6%, fight17 92.9%, fight18 27.5%, fight19-20 41.0%, fight22 97.6%, fight26 96.2%, fight27 0.0% |
| 27 | Piplup | 26 | 4.76 | 90.8% | fight02 98.7%, fight04 98.9%, fight05 81.8%, fight06 97.4%, fight07 98.9%, fight08 94.4%, fight09 95.2%, fight12 98.7%, fight13 98.8%, fight14 96.0%, fight17 98.9%, fight18 32.3%, fight19-20 32.7%, fight24 91.1%, fight26 97.7%, fight27 37.4% |
| 28 | Turtwig | 26 | 6.92 | 87.1% | fight02 98.1%, fight05 89.2%, fight06 91.7%, fight07 98.4%, fight08 88.9%, fight09 86.9%, fight10 98.6%, fight11 76.5%, fight12 98.6%, fight13 98.8%, fight14 91.3%, fight18 4.5%, fight19-20 66.4%, fight24 98.9%, fight25 98.6%, fight26 98.5%, fight27 1.4% |
| 29 | Turtwig | 26 | 8.48 | 66.2% | fight05 89.0%, fight06 96.7%, fight08 97.2%, fight09 76.9%, fight13 96.0%, fight17 97.6%, fight18 0.1%, fight19-20 91.7%, fight24 94.0%, fight26 96.9%, fight27 0.0% |
| 30 | Piplup | 26 | 14.19 | 15.5% | fight05 95.1%, fight08 97.1%, fight09 66.7%, fight10 96.5%, fight12 98.2%, fight13 98.8%, fight14 81.2%, fight15 94.6%, fight16 75.7%, fight17 82.8%, fight18 0.0%, fight19-20 38.8%, fight22 98.8%, fight24 98.1%, fight26 82.6%, fight27 0.0% |
| 31 | Chimchar | 26 | 5.89 | 89.3% | fight05 88.8%, fight13 93.9%, fight16 98.2%, fight18 0.0%, fight19-20 98.1%, fight26 97.5%, fight27 5.9% |
| 32 | Turtwig | 26 | 4.65 | 81.5% | fight05 93.1%, fight08 97.2%, fight09 98.9%, fight11 97.3%, fight12 97.0%, fight16 98.6%, fight17 94.6%, fight18 45.7%, fight19-20 84.4%, fight24 82.5%, fight26 96.5%, fight27 0.0% |
| 33 | Piplup | 26 | 5.63 | 82.4% | fight02 98.8%, fight05 87.0%, fight06 92.4%, fight07 97.5%, fight08 93.0%, fight09 81.2%, fight12 96.1%, fight14 97.2%, fight16 98.5%, fight17 98.0%, fight18 4.0%, fight19-20 95.4%, fight24 98.5%, fight26 98.4%, fight27 1.7% |
| 34 | Turtwig | 26 | 7.56 | 86.5% | fight02 98.7%, fight05 82.1%, fight07 98.7%, fight08 94.9%, fight09 81.0%, fight10 98.5%, fight11 84.2%, fight12 97.7%, fight13 98.2%, fight16 93.3%, fight17 89.2%, fight18 15.9%, fight19-20 31.9%, fight24 87.9%, fight25 98.4%, fight26 97.3%, fight27 0.1% |
| 35 | Chimchar | 26 | 11.14 | 47.6% | fight05 91.2%, fight07 97.8%, fight08 92.4%, fight09 86.8%, fight10 95.6%, fight11 95.3%, fight12 98.7%, fight13 98.5%, fight14 41.1%, fight16 95.7%, fight17 97.4%, fight18 0.0%, fight19-20 31.9%, fight21 98.7%, fight22 98.1%, fight23 98.8%, fight24 78.9%, fight25 97.2%, fight27 0.0% |
| 36 | Chimchar | 26 | 7.05 | 91.0% | fight02 98.7%, fight05 87.5%, fight06 97.4%, fight08 85.5%, fight09 80.9%, fight14 95.0%, fight16 97.1%, fight17 98.3%, fight18 2.3%, fight19-20 91.7%, fight24 94.7%, fight26 96.6%, fight27 0.0% |
| 37 | Chimchar | 26 | 7.20 | 92.5% | fight02 98.4%, fight05 94.6%, fight06 98.0%, fight07 98.0%, fight08 97.9%, fight09 94.9%, fight10 98.6%, fight11 98.4%, fight12 98.7%, fight14 96.9%, fight17 97.4%, fight18 4.4%, fight19-20 33.5%, fight24 90.0%, fight25 96.6%, fight26 93.1%, fight27 0.0% |
| 38 | Piplup | 26 | 9.57 | 84.0% | fight05 89.5%, fight06 96.4%, fight07 97.3%, fight08 91.4%, fight09 63.8%, fight10 97.9%, fight11 86.5%, fight13 97.3%, fight14 67.9%, fight16 85.0%, fight17 95.2%, fight18 0.0%, fight19-20 53.0%, fight21 98.1%, fight24 91.3%, fight25 96.0%, fight26 88.6%, fight27 0.0% |
| 39 | Piplup | 26 | 7.54 | 63.8% | fight05 92.2%, fight08 97.0%, fight10 97.3%, fight12 98.4%, fight13 98.1%, fight14 98.3%, fight16 93.2%, fight17 94.7%, fight18 26.8%, fight19-20 73.1%, fight24 96.7%, fight25 96.0%, fight26 96.4%, fight27 0.0% |
| 40 | Chimchar | 26 | 3.19 | 97.3% | fight02 97.2%, fight05 90.5%, fight08 96.9%, fight11 93.3%, fight12 98.6%, fight13 97.1%, fight14 98.3%, fight18 60.1%, fight19-20 76.0%, fight26 98.7%, fight27 28.3% |
| 41 | Turtwig | 26 | 10.03 | 59.8% | fight02 98.8%, fight05 91.5%, fight06 97.7%, fight08 92.3%, fight09 77.5%, fight11 88.4%, fight12 98.7%, fight13 94.1%, fight15 48.5%, fight17 97.6%, fight18 0.0%, fight19-20 87.9%, fight24 90.8%, fight26 95.4%, fight27 4.4% |
| 42 | Piplup | 26 | 9.80 | 27.7% | fight02 98.6%, fight05 94.6%, fight08 97.2%, fight09 97.7%, fight10 97.4%, fight11 94.1%, fight14 95.0%, fight16 97.6%, fight17 98.3%, fight18 0.0%, fight19-20 94.3%, fight21 98.3%, fight22 95.9%, fight24 84.5%, fight25 96.3%, fight26 86.6%, fight27 0.0% |
| 43 | Turtwig | 26 | 5.88 | 92.4% | fight02 98.9%, fight05 96.3%, fight06 98.1%, fight07 98.8%, fight08 96.4%, fight09 96.8%, fight10 98.5%, fight11 48.9%, fight13 98.3%, fight14 97.6%, fight16 96.7%, fight18 2.0%, fight19-20 88.2%, fight26 93.1%, fight27 0.0% |
| 44 | Chimchar | 26 | 7.55 | 84.5% | fight02 97.8%, fight05 90.5%, fight06 98.0%, fight08 94.7%, fight09 67.1%, fight11 98.5%, fight12 98.9%, fight16 97.0%, fight17 83.8%, fight18 0.0%, fight19-20 63.7%, fight27 0.0% |
| 45 | Piplup | 26 | 6.35 | 92.3% | fight02 98.9%, fight05 84.2%, fight06 95.9%, fight07 98.7%, fight08 91.4%, fight14 98.0%, fight15 97.8%, fight16 78.0%, fight17 85.2%, fight18 0.4%, fight19-20 87.2%, fight24 81.3%, fight25 87.2%, fight26 97.3%, fight27 4.2% |
| 46 | Chimchar | 26 | 3.55 | 97.3% | fight05 90.0%, fight07 98.2%, fight08 95.8%, fight13 93.9%, fight18 27.0%, fight19-20 95.5%, fight24 97.7%, fight27 17.9% |
| 47 | Turtwig | 26 | 4.77 | 95.1% | fight05 90.8%, fight06 97.3%, fight07 98.9%, fight08 94.5%, fight09 94.7%, fight14 96.3%, fight16 98.6%, fight17 97.8%, fight18 0.0%, fight19-20 54.9%, fight26 96.7%, fight27 36.7% |
| 48 | Piplup | 26 | 6.46 | 84.2% | fight05 93.0%, fight07 98.9%, fight08 97.8%, fight13 95.1%, fight16 98.4%, fight17 98.1%, fight18 0.0%, fight19-20 74.6%, fight25 97.3%, fight26 97.3%, fight27 0.0% |
| 49 | Piplup | 26 | 4.14 | 86.0% | fight02 96.2%, fight05 79.8%, fight06 96.3%, fight07 98.9%, fight08 98.3%, fight16 80.3%, fight17 94.5%, fight18 48.9%, fight19-20 91.3%, fight24 95.5%, fight25 98.6%, fight26 92.8%, fight27 1.2% |
| 50 | Chimchar | 26 | 7.49 | 87.3% | fight05 85.2%, fight08 94.1%, fight09 74.2%, fight10 98.8%, fight11 94.9%, fight14 97.4%, fight16 90.1%, fight17 83.0%, fight18 1.8%, fight19-20 21.4%, fight24 98.3%, fight26 96.8%, fight27 0.1% |
| 51 | Chimchar | 26 | 7.96 | 84.7% | fight05 90.4%, fight06 94.8%, fight07 98.8%, fight08 95.0%, fight09 72.0%, fight10 97.9%, fight12 98.2%, fight14 94.1%, fight16 98.1%, fight17 93.6%, fight18 0.7%, fight19-20 11.2%, fight22 96.7%, fight24 96.4%, fight25 98.1%, fight26 95.1%, fight27 0.8% |
| 52 | Turtwig | 26 | 5.41 | 84.1% | fight02 98.8%, fight05 97.3%, fight13 94.9%, fight18 0.6%, fight19-20 96.6%, fight25 98.9%, fight26 97.0%, fight27 0.2% |
| 53 | Chimchar | 26 | 6.80 | 89.8% | fight02 98.3%, fight05 86.5%, fight06 98.6%, fight07 98.7%, fight08 93.1%, fight09 84.5%, fight10 97.5%, fight14 97.7%, fight17 97.5%, fight18 17.0%, fight19-20 20.7%, fight24 94.4%, fight26 96.8%, fight27 0.3% |
| 54 | Piplup | 26 | 6.40 | 72.7% | fight02 97.0%, fight05 96.1%, fight07 98.5%, fight09 98.7%, fight11 84.2%, fight12 97.9%, fight16 95.3%, fight17 95.8%, fight18 64.6%, fight19-20 59.2%, fight22 88.8%, fight24 88.9%, fight26 90.8%, fight27 0.0% |
| 55 | Turtwig | 26 | 3.51 | 83.3% | fight02 98.6%, fight05 93.8%, fight07 98.6%, fight08 97.2%, fight09 92.4%, fight10 98.5%, fight12 98.1%, fight14 96.6%, fight18 68.9%, fight19-20 92.4%, fight22 97.1%, fight24 94.9%, fight26 97.1%, fight27 10.3% |
| 56 | Piplup | 26 | 5.30 | 86.7% | fight05 97.0%, fight07 97.3%, fight08 98.0%, fight16 97.7%, fight17 98.9%, fight18 4.1%, fight19-20 90.2%, fight21 96.0%, fight22 97.6%, fight24 92.0%, fight25 97.3%, fight26 86.2%, fight27 0.0% |
| 57 | Chimchar | 26 | 4.50 | 88.6% | fight05 96.7%, fight08 98.8%, fight09 96.6%, fight10 98.1%, fight11 84.9%, fight14 98.0%, fight16 98.1%, fight17 96.9%, fight18 76.3%, fight19-20 90.3%, fight22 98.5%, fight24 58.5%, fight26 73.2%, fight27 0.0% |
| 58 | Piplup | 26 | 10.04 | 66.5% | fight05 91.6%, fight06 98.4%, fight07 98.4%, fight08 96.4%, fight09 97.8%, fight10 92.6%, fight14 95.1%, fight16 93.9%, fight17 97.4%, fight18 0.6%, fight19-20 1.1%, fight24 91.7%, fight25 98.3%, fight26 92.6%, fight27 0.0% |
| 59 | Piplup | 26 | 6.84 | 59.4% | fight02 98.9%, fight05 85.5%, fight07 97.0%, fight08 95.6%, fight10 97.8%, fight13 96.1%, fight18 12.3%, fight19-20 70.2%, fight22 98.4%, fight23 98.5%, fight24 82.6%, fight26 97.6%, fight27 0.0% |
| 60 | Turtwig | 26 | 10.93 | 34.4% | fight02 97.8%, fight05 83.8%, fight06 90.1%, fight07 98.9%, fight08 81.3%, fight09 98.0%, fight12 96.1%, fight13 98.5%, fight14 98.8%, fight15 97.9%, fight16 95.3%, fight17 93.5%, fight18 0.0%, fight19-20 80.1%, fight21 95.4%, fight22 97.8%, fight24 84.0%, fight25 98.1%, fight27 0.0% |
| 61 | Chimchar | 26 | 8.78 | 78.3% | fight02 97.6%, fight05 80.1%, fight06 94.2%, fight08 91.0%, fight09 78.1%, fight10 97.7%, fight11 98.8%, fight12 98.6%, fight14 98.3%, fight17 97.9%, fight18 0.0%, fight19-20 0.0%, fight24 93.1%, fight25 86.1%, fight26 96.1%, fight27 18.9% |
| 62 | Piplup | 26 | 5.65 | 85.4% | fight05 84.6%, fight06 98.0%, fight08 95.6%, fight09 90.1%, fight10 94.6%, fight12 98.0%, fight14 89.5%, fight17 93.4%, fight18 0.0%, fight19-20 44.5%, fight24 94.4%, fight25 96.5%, fight26 96.9%, fight27 13.1% |
| 63 | Piplup | 26 | 5.17 | 98.5% | fight02 98.5%, fight05 84.9%, fight07 98.4%, fight08 97.3%, fight09 87.0%, fight10 96.8%, fight11 98.9%, fight14 86.6%, fight17 98.7%, fight18 0.3%, fight19-20 55.9%, fight24 96.0%, fight25 94.1%, fight26 97.6%, fight27 9.0% |
| 64 | Chimchar | 26 | 7.40 | 85.7% | fight02 98.0%, fight05 93.8%, fight08 97.5%, fight09 74.9%, fight10 90.9%, fight11 98.6%, fight12 98.3%, fight14 91.9%, fight16 81.3%, fight17 71.2%, fight18 1.8%, fight19-20 36.8%, fight24 97.9%, fight26 97.7%, fight27 16.1% |
| 65 | Piplup | 26 | 10.89 | 69.8% | fight05 83.9%, fight06 98.4%, fight07 98.9%, fight08 95.7%, fight09 52.7%, fight10 97.2%, fight12 73.3%, fight14 95.1%, fight16 83.9%, fight17 89.5%, fight18 0.0%, fight19-20 14.7%, fight22 97.7%, fight25 98.9%, fight26 92.7%, fight27 0.0% |
| 66 | Piplup | 26 | 7.34 | 89.5% | fight05 96.0%, fight07 98.1%, fight08 96.8%, fight09 86.1%, fight10 98.9%, fight13 96.4%, fight14 97.6%, fight16 98.4%, fight17 93.4%, fight18 0.0%, fight19-20 57.9%, fight22 95.0%, fight24 86.9%, fight26 93.9%, fight27 0.1% |
| 67 | Piplup | 26 | 8.60 | 63.9% | fight05 93.4%, fight07 98.7%, fight08 93.0%, fight09 81.0%, fight16 98.5%, fight17 97.1%, fight18 0.0%, fight19-20 81.9%, fight21 97.1%, fight22 97.4%, fight24 84.4%, fight25 98.7%, fight26 96.1%, fight27 0.0% |
| 68 | Chimchar | 26 | 5.99 | 97.1% | fight05 94.6%, fight08 93.9%, fight14 97.4%, fight16 94.3%, fight17 93.7%, fight18 0.0%, fight19-20 1.3%, fight26 96.4%, fight27 0.0% |
| 69 | Turtwig | 26 | 8.26 | 84.4% | fight05 91.1%, fight08 88.0%, fight09 38.0%, fight11 93.7%, fight12 96.2%, fight14 98.8%, fight17 93.4%, fight18 0.0%, fight19-20 94.4%, fight24 64.9%, fight26 97.7%, fight27 0.7% |
| 70 | Turtwig | 26 | 8.89 | 54.6% | fight05 93.8%, fight08 95.3%, fight10 98.6%, fight13 98.8%, fight14 87.5%, fight17 95.0%, fight18 0.0%, fight19-20 79.8%, fight21 97.3%, fight22 97.9%, fight23 98.6%, fight24 89.7%, fight26 75.8%, fight27 0.0% |
| 71 | Turtwig | 26 | 8.91 | 74.1% | fight02 98.9%, fight05 84.7%, fight08 92.6%, fight09 82.0%, fight10 98.4%, fight11 98.7%, fight12 98.6%, fight13 94.5%, fight16 98.3%, fight17 97.6%, fight18 7.9%, fight19-20 39.9%, fight24 97.1%, fight26 85.4%, fight27 0.0% |
| 72 | Turtwig | 26 | 5.83 | 86.1% | fight05 91.6%, fight07 96.4%, fight08 98.6%, fight11 98.5%, fight18 0.0%, fight19-20 93.8%, fight24 97.0%, fight26 96.4%, fight27 0.0% |
| 73 | Chimchar | 26 | 11.83 | 66.7% | fight02 98.3%, fight05 87.5%, fight06 93.2%, fight07 98.8%, fight08 93.9%, fight09 88.5%, fight10 96.1%, fight11 80.9%, fight14 61.8%, fight16 96.0%, fight17 80.1%, fight18 0.0%, fight19-20 0.0%, fight26 91.7%, fight27 0.0% |
| 74 | Turtwig | 26 | 9.25 | 72.9% | fight02 98.4%, fight05 84.1%, fight08 91.7%, fight09 93.1%, fight11 94.0%, fight12 88.4%, fight13 98.1%, fight14 97.2%, fight16 97.8%, fight17 68.8%, fight18 0.0%, fight19-20 66.3%, fight24 80.5%, fight26 93.9%, fight27 0.0% |
| 75 | Chimchar | 26 | 9.29 | 91.5% | fight02 97.9%, fight05 91.9%, fight06 91.1%, fight07 98.9%, fight08 94.3%, fight09 84.3%, fight10 98.8%, fight11 63.6%, fight14 89.3%, fight16 88.7%, fight17 92.1%, fight18 0.0%, fight19-20 20.0%, fight24 87.9%, fight25 89.7%, fight26 96.5%, fight27 12.1% |
| 76 | Turtwig | 26 | 14.50 | 32.3% | fight01 98.2%, fight05 92.3%, fight08 95.1%, fight11 91.0%, fight12 98.6%, fight14 96.4%, fight16 91.1%, fight17 88.6%, fight18 0.0%, fight19-20 6.2%, fight21 94.1%, fight22 54.7%, fight23 98.4%, fight24 89.1%, fight25 92.6%, fight26 63.4%, fight27 0.0% |
| 77 | Turtwig | 26 | 7.66 | 49.8% | fight05 92.8%, fight07 98.7%, fight09 97.5%, fight10 98.4%, fight12 98.9%, fight13 97.2%, fight16 96.1%, fight17 94.8%, fight18 0.0%, fight19-20 42.8%, fight22 85.9%, fight25 98.3%, fight26 95.2%, fight27 17.5% |
| 78 | Chimchar | 26 | 5.92 | 85.9% | fight02 96.9%, fight05 91.2%, fight08 97.4%, fight09 98.8%, fight16 96.6%, fight17 93.3%, fight18 2.0%, fight19-20 48.9%, fight25 95.7%, fight27 26.9% |
| 79 | Turtwig | 26 | 3.86 | 97.1% | fight02 98.6%, fight05 85.9%, fight06 97.3%, fight07 98.9%, fight08 92.6%, fight09 85.5%, fight11 92.9%, fight12 98.6%, fight13 95.9%, fight15 98.1%, fight18 5.8%, fight19-20 71.3%, fight26 96.4%, fight27 30.1% |
| 80 | Chimchar | 26 | 7.51 | 72.1% | fight05 92.8%, fight08 90.4%, fight09 87.8%, fight10 98.6%, fight12 98.5%, fight14 92.8%, fight16 98.1%, fight17 97.4%, fight18 3.5%, fight19-20 31.2%, fight24 80.6%, fight26 96.5%, fight27 0.0% |
| 81 | Piplup | 26 | 8.90 | 84.7% | fight02 98.5%, fight05 94.0%, fight06 97.6%, fight08 87.2%, fight09 93.6%, fight10 98.1%, fight11 98.8%, fight12 98.7%, fight13 96.5%, fight16 87.9%, fight17 86.0%, fight18 0.0%, fight19-20 3.1%, fight24 89.0%, fight25 96.9%, fight26 96.0%, fight27 0.0% |
| 82 | Chimchar | 26 | 6.67 | 86.8% | fight05 95.3%, fight08 90.6%, fight09 90.2%, fight11 69.8%, fight14 89.1%, fight16 97.3%, fight17 94.8%, fight18 13.2%, fight19-20 3.1%, fight24 90.2%, fight26 95.7%, fight27 43.8% |
| 83 | Turtwig | 26 | 10.50 | 67.3% | fight05 96.4%, fight06 98.4%, fight07 98.3%, fight08 94.7%, fight09 98.6%, fight10 96.6%, fight11 80.1%, fight12 98.6%, fight14 96.9%, fight17 88.9%, fight18 0.0%, fight19-20 28.5%, fight22 98.7%, fight24 93.2%, fight25 95.7%, fight26 94.6%, fight27 0.0% |
| 84 | Turtwig | 26 | 9.45 | 66.3% | fight02 98.9%, fight05 92.9%, fight06 98.9%, fight08 96.4%, fight09 96.1%, fight11 81.7%, fight14 94.2%, fight16 96.7%, fight17 86.9%, fight18 0.0%, fight19-20 69.5%, fight22 88.1%, fight24 85.1%, fight25 98.3%, fight26 95.1%, fight27 0.0% |
| 85 | Piplup | 26 | 11.89 | 48.3% | fight05 88.0%, fight06 93.7%, fight08 93.1%, fight09 70.0%, fight10 98.5%, fight12 93.2%, fight14 87.6%, fight16 81.9%, fight17 89.3%, fight18 0.1%, fight19-20 69.8%, fight21 98.0%, fight24 67.0%, fight25 98.9%, fight26 95.5%, fight27 0.0% |
| 86 | Piplup | 26 | 10.49 | 73.6% | fight05 74.9%, fight06 96.2%, fight07 98.6%, fight08 88.6%, fight09 90.1%, fight12 93.2%, fight13 97.0%, fight14 98.5%, fight16 74.4%, fight17 88.8%, fight18 31.4%, fight19-20 1.9%, fight23 95.7%, fight24 97.3%, fight26 70.2%, fight27 0.0% |
| 87 | Piplup | 26 | 8.78 | 67.4% | fight02 98.8%, fight05 95.3%, fight08 96.4%, fight09 58.2%, fight11 83.4%, fight12 97.6%, fight13 95.8%, fight14 98.3%, fight16 92.8%, fight17 93.2%, fight18 0.0%, fight19-20 49.9%, fight26 95.7%, fight27 0.4% |
| 88 | Turtwig | 26 | 7.24 | 86.1% | fight05 90.1%, fight08 95.7%, fight09 97.4%, fight10 98.0%, fight11 90.5%, fight13 98.5%, fight14 98.9%, fight17 97.2%, fight18 0.0%, fight19-20 36.6%, fight25 97.4%, fight26 96.3%, fight27 17.4% |
| 89 | Chimchar | 26 | 6.73 | 94.0% | fight05 94.6%, fight08 97.6%, fight11 94.1%, fight12 98.9%, fight13 98.9%, fight14 98.2%, fight16 89.7%, fight17 95.9%, fight18 10.1%, fight19-20 10.0%, fight24 98.8%, fight26 96.8%, fight27 0.0% |
| 90 | Piplup | 26 | 3.80 | 91.7% | fight02 98.8%, fight05 87.9%, fight17 98.0%, fight18 19.7%, fight19-20 98.3%, fight24 98.1%, fight26 98.3%, fight27 0.6% |
| 91 | Chimchar | 26 | 6.76 | 80.1% | fight05 97.2%, fight06 96.3%, fight08 93.2%, fight09 59.1%, fight12 98.6%, fight16 94.2%, fight17 86.3%, fight18 54.0%, fight19-20 44.3%, fight21 96.5%, fight24 98.7%, fight26 82.4%, fight27 0.2% |
| 92 | Chimchar | 26 | 4.10 | 94.7% | fight05 95.9%, fight07 94.8%, fight08 98.9%, fight10 96.8%, fight13 98.0%, fight14 90.1%, fight16 98.3%, fight17 95.6%, fight18 0.3%, fight19-20 57.8%, fight24 87.0%, fight26 96.0%, fight27 59.9% |
| 93 | Chimchar | 26 | 9.01 | 88.7% | fight02 98.9%, fight05 85.4%, fight07 97.9%, fight08 85.9%, fight09 74.0%, fight10 98.9%, fight11 96.6%, fight12 98.6%, fight14 90.7%, fight16 95.0%, fight17 83.7%, fight18 0.0%, fight19-20 21.2%, fight27 1.5% |
| 94 | Turtwig | 26 | 7.60 | 82.0% | fight05 82.6%, fight06 92.9%, fight07 98.1%, fight08 95.0%, fight09 97.7%, fight10 98.5%, fight11 61.5%, fight12 97.9%, fight14 98.1%, fight17 98.3%, fight18 0.0%, fight19-20 67.0%, fight21 97.7%, fight22 93.2%, fight24 78.3%, fight26 81.1%, fight27 0.0% |
| 95 | Piplup | 26 | 5.80 | 89.8% | fight05 85.0%, fight08 95.6%, fight09 93.5%, fight10 97.5%, fight13 98.8%, fight14 96.1%, fight17 96.3%, fight18 54.4%, fight19-20 11.0%, fight21 98.8%, fight22 97.8%, fight23 97.5%, fight24 82.1%, fight26 96.7%, fight27 0.5% |
| 96 | Piplup | 26 | 5.37 | 95.1% | fight05 94.2%, fight08 94.0%, fight12 97.7%, fight14 98.0%, fight16 80.8%, fight17 95.7%, fight18 61.5%, fight19-20 55.0%, fight22 98.9%, fight26 96.2%, fight27 0.0% |
| 97 | Turtwig | 26 | 7.15 | 68.0% | fight05 95.0%, fight07 98.4%, fight08 94.1%, fight09 82.4%, fight11 93.1%, fight13 98.6%, fight14 93.4%, fight16 90.4%, fight18 12.5%, fight19-20 62.5%, fight23 98.6%, fight26 91.3%, fight27 0.0% |
| 98 | Piplup | 26 | 7.70 | 61.3% | fight02 97.9%, fight05 92.0%, fight07 98.2%, fight08 95.2%, fight09 98.2%, fight10 96.2%, fight11 84.7%, fight13 98.9%, fight14 93.3%, fight16 97.9%, fight18 3.4%, fight19-20 85.9%, fight22 55.2%, fight23 96.4%, fight24 95.4%, fight26 75.7%, fight27 0.1% |
| 99 | Chimchar | 26 | 7.07 | 90.0% | fight02 98.5%, fight05 93.3%, fight08 94.4%, fight12 98.7%, fight14 96.3%, fight17 96.7%, fight18 23.4%, fight19-20 1.2%, fight22 96.1%, fight27 0.0% |
| 100 | Chimchar | 26 | 4.81 | 93.5% | fight05 90.0%, fight07 98.7%, fight08 91.0%, fight09 94.4%, fight10 98.5%, fight16 98.1%, fight17 97.0%, fight18 1.0%, fight19-20 62.2%, fight23 98.7%, fight24 91.4%, fight25 97.4%, fight26 90.8%, fight27 3.1% |
