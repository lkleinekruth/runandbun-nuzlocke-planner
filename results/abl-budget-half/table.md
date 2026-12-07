# All fights: box planner results (updated 2026-11-05 05:06)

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
| fight01 | Pokemon Trainer May (Route 103) | 100 | searched 2, trivial 98 | 100.0% / 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 | 98.0% | - | torchic 37, mudkip 3 | 0.1 |
| fight02 | Youngster Calvin (Route 102) | 100 | searched 79, trivial 21 | 100.0% / 98.0% | 100.0% | 98.8% | 100.0% | 100.0% | 0.01 | 94.8% | - | rookidee 1159, lillipup 78, poochyena 5 | 1.2 |
| fight03 | Bug Catcher Rick (Route 102) | 100 | hard 1, searched 64, trivial 35 | 100.0% / 65.0% | 100.0% | 99.7% | 100.0% | 100.0% | 0.00 | 84.2% | - | pineco 207, sizzlipede 145, grubbin 29 | 1.3 |
| fight04 | Youngster Allen (Route 102) | 100 | searched 46, trivial 54 | 100.0% / 94.6% | 100.0% | 99.8% | 100.0% | 100.0% | 0.00 | 98.5% | - | psyduck 124, litleo 32, skiddo 10 | 0.8 |
| fight05 | Lass Tiana (Route 102) | 100 | hard 6, searched 94 | 100.0% / 69.4% | 100.0% | 90.1% | 99.6% | 100.0% | 0.10 | 77.9% | - | spinda 9790, swirlix 574 | 3.7 |
| fight06 | Triathlete Mikey (Route 104 (South)) | 100 | hard 3, searched 84, trivial 13 | 100.0% / 25.0% | 100.0% | 96.9% | 99.6% | 99.9% | 0.04 | 65.9% | - | yanma 1856, clobbopus 1554, krabby 363 | 4.3 |
| fight07 | Fisherman Darian (Route 104 (South)) | 100 | searched 93, trivial 7 | 100.0% / 62.3% | 100.0% | 98.7% | 99.9% | 100.0% | 0.01 | 95.2% | - | magikarp 1398 | 2.8 |
| fight08 | Lady Cindy (Route 104 (South)) | 100 | searched 100 | 99.8% / 3.6% | 99.9% | 93.5% | 98.5% | 99.4% | 0.09 | 77.6% | - | phanpy 5421, jigglypuff 2884, minccino 813 | 9.8 |
| fight09 | Team Aqua Grunt (Route 104 (South)) | 100 | hard 27, searched 64, trivial 9 | 96.2% / 21.7% | 99.0% | 86.9% | 95.4% | 97.7% | 0.24 | 0.8% | - | exeggcute 9049, croagunk 6910, carvanha 6544 | 7.1 |
| fight10 | Fisherman Elliot (Route 106) | 100 | searched 88, trivial 12 | 100.0% / 73.1% | 100.0% | 98.3% | 99.9% | 100.0% | 0.02 | 86.2% | - | lombre 1235, staryu 351, arrokuda 242 | 4.8 |
| fight11 | Ruin Maniac Georgie (Route 106) | 100 | hard 10, searched 81, trivial 9 | 100.0% / 50.2% | 100.0% | 92.7% | 98.8% | 99.7% | 0.09 | 24.6% | - | munchlax 6541, mawile 1343, sandygast 759, dwebble 207 | 6.8 |
| fight12 | Tuber Chandler (Route 109) | 100 | hard 1, searched 96, trivial 3 | 100.0% / 48.8% | 100.0% | 98.2% | 99.7% | 99.9% | 0.02 | 75.7% | - | magby 1238, elekid 1100, smoochum 92 | 4.7 |
| fight13 | Tuber Lola (Route 109) | 100 | searched 98, trivial 2 | 100.0% / 52.6% | 100.0% | 98.2% | 99.9% | 100.0% | 0.02 | 86.5% | - | herdier 1840, fletchinder 101 | 3.2 |
| fight14 | Sailor Edmond (Route 109) | 100 | hard 6, searched 88, trivial 6 | 100.0% / 48.5% | 100.0% | 94.2% | 99.2% | 99.9% | 0.07 | 34.5% | - | buizel 3993, palpitoad 2561, wingull 250 | 6.3 |
| fight15 | Fisherman Bill (Route 109) | 100 | hard 1, searched 13, trivial 86 | 100.0% / 95.4% | 100.0% | 99.2% | 99.9% | 100.0% | 0.01 | 48.5% | - | scatterbug 550, wurmple 230, weedle 85, blipbug 55 | 1.2 |
| fight16 | Tuber Ricky (Route 109) | 100 | hard 6, searched 94 | 100.0% / 10.8% | 99.9% | 93.9% | 98.7% | 99.7% | 0.08 | 54.3% | - | luxio 4994, nidorino 2532, aipom 427 | 10.2 |
| fight17 | Tuber Hailey (Route 109) | 100 | hard 7, searched 93 | 100.0% / 32.6% | 100.0% | 92.1% | 98.8% | 99.8% | 0.09 | 20.0% | - | nidorina 5058, flaaffy 3373, mienfoo 1010 | 8.6 |
| fight18 | Camper Gavi (Route 110 (South)) (optional) | 100 | hard 97, searched 3 | 53.1% / 0.0% | 88.6% | 13.6% | 34.7% | 58.0% | 2.44 | 0.0% | - | eelektrik 75434, dustox 53521, sunflora 51011, ponyta 27871 | 24.2 |
| fight19-20 | Team Aqua Grunt 1 + Team Aqua Grunt 2 (Slateport Museum), gauntlet | 100 | hard 73, searched 27 | 96.2% / 0.4% | 98.8% | 52.9% | 80.9% | 92.4% | 0.80 | 0.0% | - | whirlipede 39700, frillish 14695, skrelp 10354, mareanie 5308 | 23.1 |
| fight21 | Battle Girl Laura (Dewford Gym) | 100 | searched 46, trivial 54 | 100.0% / 80.2% | 100.0% | 99.4% | 100.0% | 100.0% | 0.01 | 91.2% | - | stufful 539, mankey 162, riolu 4 | 2.3 |
| fight22 | Sailor Brenden (Dewford Gym) | 100 | hard 3, searched 58, trivial 39 | 100.0% / 81.8% | 100.0% | 97.6% | 99.8% | 100.0% | 0.03 | 48.9% | - | heracross 2433, farfetchdgalar 185 | 2.3 |
| fight23 | Battle Girl Lilith (Dewford Gym) | 100 | searched 54, trivial 46 | 100.0% / 90.7% | 100.0% | 99.6% | 100.0% | 100.0% | 0.00 | 94.7% | - | ledian 305, mankey 123, makuhita 7 | 2.9 |
| fight24 | Black Belt Cristian (Dewford Gym) | 100 | hard 12, searched 84, trivial 4 | 100.0% / 37.0% | 100.0% | 91.7% | 99.0% | 99.8% | 0.10 | 38.6% | - | gurdurr 5413, machoke 2829, meditite 1315 | 9.2 |
| fight25 | Black Belt Takao (Dewford Gym) | 100 | searched 94, trivial 6 | 100.0% / 44.1% | 100.0% | 98.5% | 99.9% | 100.0% | 0.02 | 88.9% | - | mienfoo 991, buneary 473, breloom 267 | 6.3 |
| fight26 | Battle Girl Jocelyn (Dewford Gym) | 100 | hard 4, searched 96 | 100.0% / 36.0% | 99.9% | 92.7% | 98.8% | 99.7% | 0.09 | 67.9% | - | hakamoo 3278, pignite 2460, golett 1700, kecleon 1346 | 13.1 |
| fight27 | Leader Brawly (Dewford Gym) | 100 | hard 100 | 51.2% / 0.0% | 82.9% | 5.7% | 18.9% | 42.8% | 3.10 | 0.0% | - | hitmontop 87129, lopunny 68013, combusken 53026, scraggy 45019 | 35.7 |

Gauntlet fight19-20 (final plans, per box): battle reached / won / our mean deaths after it
- battle 1: 100.0% / 99.9% / 0.23; battle 2: 99.9% / 98.5% / 1.14
- battle 1: 100.0% / 99.9% / 0.03; battle 2: 99.9% / 99.9% / 0.11
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.9% / 0.31
- battle 1: 100.0% / 100.0% / 0.13; battle 2: 100.0% / 98.8% / 1.06
- battle 1: 100.0% / 99.9% / 0.89; battle 2: 99.9% / 98.8% / 1.59
- battle 1: 100.0% / 99.7% / 0.36; battle 2: 99.7% / 98.0% / 1.23
- battle 1: 100.0% / 100.0% / 0.14; battle 2: 100.0% / 100.0% / 0.20
- battle 1: 100.0% / 100.0% / 0.07; battle 2: 100.0% / 99.5% / 0.16
- battle 1: 100.0% / 100.0% / 0.05; battle 2: 100.0% / 99.6% / 1.00
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 100.0% / 0.24
- battle 1: 100.0% / 100.0% / 0.00; battle 2: 100.0% / 100.0% / 0.10
- battle 1: 100.0% / 99.9% / 0.08; battle 2: 99.9% / 99.8% / 0.31
- battle 1: 100.0% / 100.0% / 0.19; battle 2: 100.0% / 98.8% / 1.29
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 100.0% / 0.53
- battle 1: 100.0% / 100.0% / 0.11; battle 2: 100.0% / 99.4% / 0.73
- battle 1: 100.0% / 99.7% / 0.28; battle 2: 99.7% / 98.5% / 0.62
- battle 1: 100.0% / 100.0% / 0.07; battle 2: 100.0% / 99.7% / 0.79
- battle 1: 100.0% / 100.0% / 0.15; battle 2: 100.0% / 95.6% / 0.92
- battle 1: 100.0% / 100.0% / 0.00; battle 2: 100.0% / 100.0% / 0.01
- battle 1: 100.0% / 99.9% / 0.06; battle 2: 99.9% / 99.8% / 0.36
- battle 1: 100.0% / 100.0% / 0.14; battle 2: 100.0% / 99.7% / 0.80
- battle 1: 100.0% / 99.9% / 0.07; battle 2: 99.9% / 98.9% / 0.40
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.0% / 1.02
- battle 1: 100.0% / 100.0% / 0.24; battle 2: 100.0% / 96.6% / 1.03
- battle 1: 100.0% / 99.8% / 0.14; battle 2: 99.8% / 97.1% / 0.74
- battle 1: 100.0% / 99.8% / 0.10; battle 2: 99.8% / 97.4% / 1.05
- battle 1: 100.0% / 100.0% / 0.10; battle 2: 100.0% / 98.6% / 0.67
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 99.6% / 0.94
- battle 1: 100.0% / 99.9% / 0.03; battle 2: 99.9% / 99.7% / 0.10
- battle 1: 100.0% / 99.5% / 0.20; battle 2: 99.5% / 97.8% / 0.96
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 100.0% / 0.07
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 99.8% / 0.27
- battle 1: 100.0% / 100.0% / 0.10; battle 2: 100.0% / 100.0% / 0.11
- battle 1: 100.0% / 100.0% / 0.12; battle 2: 100.0% / 96.0% / 1.07
- battle 1: 100.0% / 100.0% / 0.10; battle 2: 100.0% / 98.2% / 1.57
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 99.9% / 0.04
- battle 1: 100.0% / 99.8% / 0.29; battle 2: 99.8% / 97.9% / 0.80
- battle 1: 100.0% / 99.8% / 0.08; battle 2: 99.8% / 98.5% / 0.83
- battle 1: 100.0% / 99.9% / 0.06; battle 2: 99.9% / 98.4% / 0.43
- battle 1: 100.0% / 100.0% / 0.17; battle 2: 100.0% / 98.1% / 0.54
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.8% / 0.19
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 99.7% / 0.12
- battle 1: 100.0% / 99.8% / 0.10; battle 2: 99.8% / 99.7% / 0.22
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 99.8% / 0.42
- battle 1: 100.0% / 99.7% / 0.13; battle 2: 99.7% / 99.2% / 0.17
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 100.0% / 0.07
- battle 1: 100.0% / 99.7% / 0.12; battle 2: 99.7% / 97.8% / 0.85
- battle 1: 100.0% / 100.0% / 0.18; battle 2: 100.0% / 99.6% / 0.43
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 100.0% / 0.07
- battle 1: 100.0% / 98.4% / 0.44; battle 2: 98.4% / 93.8% / 1.55
- battle 1: 100.0% / 99.8% / 0.06; battle 2: 99.8% / 98.6% / 1.09
- battle 1: 100.0% / 99.9% / 0.01; battle 2: 99.9% / 99.9% / 0.07
- battle 1: 100.0% / 100.0% / 1.29; battle 2: 100.0% / 98.1% / 2.59
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 99.8% / 0.35
- battle 1: 100.0% / 100.0% / 0.01; battle 2: 100.0% / 99.9% / 0.04
- battle 1: 100.0% / 100.0% / 0.07; battle 2: 100.0% / 100.0% / 0.23
- battle 1: 100.0% / 99.8% / 0.04; battle 2: 99.8% / 99.8% / 0.13
- battle 1: 100.0% / 100.0% / 0.14; battle 2: 100.0% / 98.3% / 1.50
- battle 1: 100.0% / 100.0% / 0.07; battle 2: 100.0% / 99.9% / 0.90
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 99.1% / 0.35
- battle 1: 100.0% / 100.0% / 1.14; battle 2: 100.0% / 95.5% / 2.97
- battle 1: 100.0% / 99.8% / 0.23; battle 2: 99.8% / 96.7% / 0.93
- battle 1: 100.0% / 99.7% / 0.11; battle 2: 99.7% / 99.4% / 0.43
- battle 1: 100.0% / 99.9% / 0.23; battle 2: 99.9% / 94.0% / 1.53
- battle 1: 100.0% / 98.7% / 0.33; battle 2: 98.7% / 96.0% / 1.18
- battle 1: 100.0% / 100.0% / 0.19; battle 2: 100.0% / 99.2% / 0.40
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.9% / 0.22
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 97.8% / 1.18
- battle 1: 100.0% / 100.0% / 0.01; battle 2: 100.0% / 100.0% / 0.06
- battle 1: 100.0% / 99.9% / 0.04; battle 2: 99.9% / 99.7% / 0.14
- battle 1: 100.0% / 100.0% / 0.32; battle 2: 100.0% / 98.0% / 1.16
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 100.0% / 0.11
- battle 1: 100.0% / 100.0% / 1.00; battle 2: 100.0% / 98.5% / 2.16
- battle 1: 100.0% / 99.9% / 0.07; battle 2: 99.9% / 99.5% / 0.35
- battle 1: 100.0% / 100.0% / 0.15; battle 2: 100.0% / 97.9% / 1.60
- battle 1: 100.0% / 100.0% / 0.40; battle 2: 100.0% / 98.1% / 1.36
- battle 1: 100.0% / 100.0% / 0.16; battle 2: 100.0% / 98.1% / 1.06
- battle 1: 100.0% / 99.6% / 0.25; battle 2: 99.6% / 95.6% / 1.22
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 99.1% / 0.47
- battle 1: 100.0% / 100.0% / 0.10; battle 2: 100.0% / 99.8% / 1.33
- battle 1: 100.0% / 100.0% / 0.17; battle 2: 100.0% / 99.0% / 1.46
- battle 1: 100.0% / 99.6% / 0.89; battle 2: 99.6% / 93.4% / 2.64
- battle 1: 100.0% / 99.9% / 0.10; battle 2: 99.9% / 99.4% / 0.97
- battle 1: 100.0% / 99.9% / 0.10; battle 2: 99.9% / 99.4% / 0.34
- battle 1: 100.0% / 100.0% / 0.59; battle 2: 100.0% / 99.5% / 1.19
- battle 1: 100.0% / 100.0% / 0.50; battle 2: 100.0% / 96.6% / 1.86
- battle 1: 100.0% / 100.0% / 0.14; battle 2: 100.0% / 98.8% / 0.92
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 99.3% / 0.99
- battle 1: 100.0% / 100.0% / 1.24; battle 2: 100.0% / 98.4% / 2.68
- battle 1: 100.0% / 100.0% / 0.00; battle 2: 100.0% / 100.0% / 0.01
- battle 1: 100.0% / 100.0% / 0.11; battle 2: 100.0% / 99.5% / 0.89
- battle 1: 100.0% / 100.0% / 0.10; battle 2: 100.0% / 99.9% / 0.54
- battle 1: 100.0% / 99.7% / 0.03; battle 2: 99.7% / 99.5% / 0.67
- battle 1: 100.0% / 100.0% / 0.11; battle 2: 100.0% / 100.0% / 0.29
- battle 1: 100.0% / 100.0% / 0.18; battle 2: 100.0% / 98.3% / 1.73
- battle 1: 100.0% / 100.0% / 0.20; battle 2: 100.0% / 99.0% / 0.97
- battle 1: 100.0% / 100.0% / 0.07; battle 2: 100.0% / 99.7% / 0.57
- battle 1: 100.0% / 99.9% / 0.08; battle 2: 99.9% / 98.8% / 0.44
- battle 1: 100.0% / 100.0% / 0.36; battle 2: 100.0% / 98.5% / 2.40
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 99.4% / 0.83

## Per box (run)

Deaths per battle of each fight's final plan, summed over the planned fights. Each fight starts from the
run's full box (fights are independent; deaths do not carry over), so the sum is how many Pokémon the
run would lose in expectation if every fight were played from a full box.

| box | starter | fights planned | sum of deaths/battle | lowest final win | fights below 99% deathless |
|---:|---|---:|---:|---:|---|
| 1 | Turtwig | 26 | 7.55 | 72.2% | fight05 95.7%, fight08 94.4%, fight09 81.9%, fight12 98.8%, fight13 97.1%, fight14 98.9%, fight16 97.9%, fight17 98.7%, fight18 10.7%, fight19-20 31.1%, fight22 71.8%, fight26 95.9%, fight27 0.7% |
| 2 | Piplup | 26 | 6.09 | 39.7% | fight02 97.6%, fight05 95.4%, fight07 96.2%, fight08 98.1%, fight13 97.4%, fight16 98.3%, fight17 98.4%, fight18 34.8%, fight19-20 91.0%, fight26 86.3%, fight27 3.8% |
| 3 | Turtwig | 26 | 7.05 | 78.0% | fight02 96.9%, fight05 81.7%, fight07 97.1%, fight08 98.3%, fight13 95.0%, fight18 0.0%, fight19-20 76.6%, fight26 98.0%, fight27 0.1% |
| 4 | Piplup | 26 | 8.29 | 79.4% | fight02 98.1%, fight05 86.5%, fight06 96.7%, fight07 98.8%, fight08 91.7%, fight09 89.3%, fight10 94.1%, fight12 97.6%, fight14 94.4%, fight17 92.1%, fight18 2.2%, fight19-20 29.8%, fight21 94.1%, fight23 98.8%, fight24 83.8%, fight25 93.3%, fight26 96.1%, fight27 0.5% |
| 5 | Chimchar | 26 | 10.48 | 84.1% | fight02 97.8%, fight05 85.1%, fight06 90.7%, fight08 88.3%, fight09 0.8%, fight10 97.7%, fight11 96.2%, fight14 58.9%, fight16 94.1%, fight17 92.8%, fight18 0.0%, fight19-20 16.0%, fight24 89.8%, fight26 89.5%, fight27 0.4% |
| 6 | Piplup | 26 | 9.23 | 78.5% | fight05 87.7%, fight06 97.0%, fight08 88.9%, fight09 89.0%, fight10 98.6%, fight11 85.1%, fight12 98.5%, fight13 98.4%, fight14 93.9%, fight16 54.3%, fight17 52.9%, fight18 14.1%, fight19-20 27.7%, fight25 98.7%, fight26 91.6%, fight27 0.0% |
| 7 | Piplup | 26 | 4.20 | 93.5% | fight02 98.3%, fight05 80.2%, fight07 98.0%, fight08 92.9%, fight10 97.0%, fight13 98.8%, fight14 98.3%, fight16 97.4%, fight17 93.3%, fight18 77.0%, fight19-20 85.1%, fight24 90.4%, fight25 97.9%, fight26 85.6%, fight27 0.0% |
| 8 | Turtwig | 26 | 8.16 | 67.0% | fight01 98.0%, fight05 95.5%, fight06 92.9%, fight08 94.1%, fight09 89.2%, fight11 63.7%, fight12 98.4%, fight17 97.7%, fight18 35.2%, fight19-20 87.8%, fight24 97.6%, fight26 67.9%, fight27 0.0% |
| 9 | Turtwig | 26 | 7.26 | 87.5% | fight05 95.8%, fight08 91.6%, fight09 95.7%, fight11 92.3%, fight17 95.4%, fight18 3.4%, fight19-20 25.1%, fight23 98.5%, fight24 91.0%, fight26 82.5%, fight27 0.0% |
| 10 | Turtwig | 26 | 8.28 | 88.0% | fight02 98.6%, fight05 81.6%, fight06 82.3%, fight07 98.7%, fight08 92.6%, fight09 77.5%, fight10 98.5%, fight11 86.3%, fight12 97.6%, fight13 90.1%, fight14 93.0%, fight16 91.5%, fight17 85.5%, fight18 0.0%, fight19-20 81.8%, fight21 98.8%, fight24 38.6%, fight26 94.7%, fight27 0.0% |
| 11 | Piplup | 26 | 2.58 | 96.5% | fight02 98.6%, fight05 93.5%, fight07 95.6%, fight08 95.2%, fight09 71.2%, fight11 98.8%, fight17 96.2%, fight18 51.0%, fight19-20 92.1%, fight24 95.2%, fight26 95.7%, fight27 61.1% |
| 12 | Piplup | 26 | 9.65 | 73.7% | fight05 78.0%, fight06 95.7%, fight07 95.2%, fight08 97.3%, fight10 98.7%, fight11 94.9%, fight12 97.5%, fight13 98.5%, fight14 98.4%, fight15 97.1%, fight16 97.9%, fight17 94.6%, fight18 0.0%, fight19-20 76.8%, fight21 92.6%, fight24 57.6%, fight25 98.4%, fight26 91.0%, fight27 0.0% |
| 13 | Chimchar | 26 | 7.00 | 92.5% | fight05 86.5%, fight06 78.1%, fight07 97.0%, fight08 91.7%, fight09 71.5%, fight10 98.8%, fight11 94.8%, fight12 98.7%, fight16 93.5%, fight17 94.9%, fight18 0.0%, fight19-20 10.1%, fight24 85.6%, fight26 95.3%, fight27 52.6% |
| 14 | Piplup | 26 | 11.65 | 65.9% | fight02 97.8%, fight05 83.2%, fight06 95.6%, fight08 86.9%, fight09 47.2%, fight11 98.7%, fight14 97.9%, fight16 98.6%, fight17 97.3%, fight18 0.0%, fight19-20 59.3%, fight24 98.6%, fight26 95.4%, fight27 0.0% |
| 15 | Turtwig | 26 | 13.01 | 42.3% | fight02 98.7%, fight05 86.0%, fight06 65.9%, fight07 98.1%, fight08 91.5%, fight09 78.4%, fight11 24.6%, fight12 95.6%, fight13 86.5%, fight14 96.3%, fight15 94.2%, fight16 86.2%, fight17 20.0%, fight18 0.0%, fight19-20 45.3%, fight24 95.6%, fight25 98.5%, fight26 84.5%, fight27 0.0% |
| 16 | Chimchar | 26 | 6.99 | 86.8% | fight05 92.5%, fight08 95.2%, fight09 98.2%, fight11 82.4%, fight13 88.5%, fight14 95.3%, fight16 84.1%, fight17 84.2%, fight18 0.5%, fight19-20 61.2%, fight26 93.4%, fight27 0.0% |
| 17 | Turtwig | 26 | 8.18 | 90.1% | fight02 98.6%, fight05 82.1%, fight06 79.2%, fight08 87.7%, fight09 31.7%, fight10 98.8%, fight11 94.1%, fight12 96.7%, fight13 94.6%, fight14 98.2%, fight16 97.8%, fight17 79.0%, fight18 7.3%, fight19-20 40.4%, fight24 94.6%, fight26 95.9%, fight27 0.0% |
| 18 | Piplup | 26 | 7.46 | 83.2% | fight02 98.1%, fight05 86.5%, fight06 98.3%, fight07 96.4%, fight08 96.1%, fight10 97.8%, fight14 77.4%, fight17 97.5%, fight18 0.0%, fight19-20 54.7%, fight26 95.0%, fight27 19.3% |
| 19 | Turtwig | 26 | 5.80 | 73.8% | fight05 95.9%, fight07 98.6%, fight08 96.7%, fight11 96.7%, fight12 98.7%, fight16 93.5%, fight17 98.8%, fight18 43.0%, fight19-20 98.7%, fight24 93.5%, fight26 92.0%, fight27 0.0% |
| 20 | Chimchar | 26 | 5.68 | 81.4% | fight02 98.9%, fight05 93.2%, fight07 98.7%, fight08 96.6%, fight10 94.5%, fight11 98.1%, fight12 98.9%, fight16 81.4%, fight17 89.3%, fight18 28.7%, fight19-20 76.0%, fight24 95.2%, fight25 92.4%, fight26 84.7%, fight27 0.1% |
| 21 | Piplup | 26 | 7.63 | 82.4% | fight02 98.3%, fight05 86.8%, fight08 94.7%, fight12 89.6%, fight13 98.6%, fight14 96.0%, fight16 94.8%, fight17 95.4%, fight18 10.4%, fight19-20 45.4%, fight24 91.1%, fight26 89.6%, fight27 0.0% |
| 22 | Turtwig | 26 | 8.37 | 69.1% | fight03 84.2%, fight05 96.1%, fight06 98.9%, fight07 98.6%, fight08 96.7%, fight09 90.8%, fight10 98.5%, fight11 93.4%, fight12 93.6%, fight13 97.8%, fight14 96.8%, fight17 98.0%, fight18 0.0%, fight19-20 81.0%, fight24 95.9%, fight25 95.0%, fight26 74.8%, fight27 0.0% |
| 23 | Chimchar | 26 | 6.75 | 95.8% | fight05 92.2%, fight07 98.9%, fight08 96.9%, fight09 84.1%, fight10 93.8%, fight11 88.3%, fight12 98.0%, fight13 97.9%, fight16 74.1%, fight17 86.3%, fight18 0.7%, fight19-20 20.0%, fight22 97.1%, fight24 98.5%, fight26 95.2%, fight27 0.0% |
| 24 | Chimchar | 26 | 6.99 | 96.6% | fight05 94.6%, fight08 97.2%, fight09 82.8%, fight10 98.1%, fight11 69.9%, fight14 68.8%, fight16 98.3%, fight17 95.5%, fight18 8.3%, fight19-20 45.8%, fight22 98.9%, fight24 95.5%, fight26 92.3%, fight27 0.0% |
| 25 | Piplup | 26 | 9.28 | 85.1% | fight02 98.8%, fight05 92.0%, fight06 93.2%, fight08 88.0%, fight09 87.9%, fight10 95.8%, fight12 98.5%, fight13 95.6%, fight14 76.7%, fight16 98.1%, fight17 97.6%, fight18 0.0%, fight19-20 64.4%, fight22 97.6%, fight26 96.3%, fight27 0.0% |
| 26 | Chimchar | 26 | 8.09 | 88.4% | fight05 77.9%, fight06 84.5%, fight07 98.6%, fight08 88.9%, fight09 62.6%, fight11 97.5%, fight12 98.9%, fight13 98.5%, fight14 96.3%, fight16 96.4%, fight17 95.5%, fight18 17.1%, fight19-20 37.7%, fight21 96.5%, fight22 98.3%, fight23 98.7%, fight24 97.8%, fight26 92.9%, fight27 0.0% |
| 27 | Piplup | 26 | 3.78 | 96.6% | fight02 98.4%, fight04 98.9%, fight05 84.7%, fight06 95.2%, fight08 93.0%, fight09 95.0%, fight10 98.8%, fight12 98.8%, fight13 98.2%, fight14 97.7%, fight16 98.5%, fight17 95.7%, fight18 20.3%, fight19-20 58.8%, fight24 92.5%, fight25 95.9%, fight26 96.7%, fight27 35.8% |
| 28 | Turtwig | 26 | 7.83 | 89.5% | fight02 97.7%, fight03 98.7%, fight05 91.2%, fight06 91.7%, fight07 98.2%, fight08 88.0%, fight09 86.0%, fight10 98.9%, fight11 71.0%, fight14 90.2%, fight17 98.5%, fight18 0.0%, fight19-20 20.8%, fight26 96.1%, fight27 1.3% |
| 29 | Turtwig | 26 | 7.90 | 75.8% | fight05 92.9%, fight08 93.5%, fight09 72.1%, fight13 96.1%, fight14 98.4%, fight17 98.3%, fight18 5.2%, fight19-20 94.3%, fight24 93.9%, fight26 96.7%, fight27 0.0% |
| 30 | Piplup | 26 | 14.30 | 15.9% | fight04 98.9%, fight05 94.0%, fight07 98.8%, fight08 93.5%, fight09 65.7%, fight10 96.9%, fight12 98.0%, fight13 97.6%, fight14 79.2%, fight16 67.7%, fight17 75.6%, fight18 0.0%, fight19-20 39.4%, fight23 98.6%, fight24 96.1%, fight26 88.0%, fight27 0.0% |
| 31 | Chimchar | 26 | 5.55 | 92.9% | fight05 90.9%, fight13 93.9%, fight16 96.1%, fight18 0.0%, fight19-20 94.0%, fight27 2.9% |
| 32 | Turtwig | 26 | 5.14 | 82.1% | fight05 93.9%, fight08 95.4%, fight09 96.7%, fight10 98.8%, fight12 97.0%, fight17 93.5%, fight18 26.9%, fight19-20 81.8%, fight24 84.8%, fight26 96.9%, fight27 0.0% |
| 33 | Piplup | 26 | 6.12 | 85.3% | fight05 87.0%, fight06 81.1%, fight07 98.9%, fight08 89.4%, fight09 70.5%, fight12 96.3%, fight14 97.2%, fight16 98.2%, fight17 98.0%, fight18 4.1%, fight19-20 89.9%, fight24 98.5%, fight26 97.4%, fight27 2.8% |
| 34 | Turtwig | 26 | 8.42 | 90.1% | fight02 97.7%, fight05 81.2%, fight08 91.1%, fight09 82.7%, fight11 84.2%, fight12 98.0%, fight13 95.8%, fight16 90.7%, fight17 85.3%, fight18 0.9%, fight19-20 36.8%, fight24 94.4%, fight25 97.8%, fight26 93.9%, fight27 0.2% |
| 35 | Chimchar | 26 | 11.97 | 47.4% | fight05 96.1%, fight07 97.0%, fight08 92.4%, fight09 80.8%, fight10 93.8%, fight11 93.2%, fight13 98.5%, fight14 34.5%, fight16 95.0%, fight17 94.0%, fight18 0.0%, fight19-20 14.8%, fight21 98.7%, fight22 97.7%, fight23 98.8%, fight24 78.3%, fight25 97.6%, fight26 98.0%, fight27 0.0% |
| 36 | Chimchar | 26 | 7.88 | 89.4% | fight02 98.3%, fight05 87.5%, fight06 98.8%, fight08 94.0%, fight09 80.7%, fight11 96.4%, fight14 97.9%, fight16 97.1%, fight17 97.4%, fight18 0.0%, fight19-20 96.4%, fight21 98.6%, fight22 98.1%, fight24 94.7%, fight25 97.4%, fight26 95.6%, fight27 0.0% |
| 37 | Chimchar | 26 | 7.32 | 91.1% | fight02 96.8%, fight05 94.9%, fight07 98.1%, fight08 97.3%, fight09 94.6%, fight10 98.6%, fight12 98.7%, fight14 95.5%, fight16 97.8%, fight17 97.9%, fight18 0.1%, fight19-20 58.7%, fight24 85.8%, fight26 86.4%, fight27 0.0% |
| 38 | Piplup | 26 | 9.78 | 84.7% | fight05 89.5%, fight06 96.2%, fight07 97.4%, fight08 88.2%, fight09 60.8%, fight10 97.3%, fight11 86.8%, fight13 97.7%, fight14 69.5%, fight16 75.3%, fight17 97.1%, fight18 0.0%, fight19-20 41.9%, fight21 96.9%, fight24 92.0%, fight25 94.8%, fight26 94.8%, fight27 0.0% |
| 39 | Piplup | 26 | 7.38 | 67.7% | fight05 91.7%, fight06 98.9%, fight08 94.2%, fight10 97.5%, fight13 98.1%, fight16 87.1%, fight17 93.2%, fight18 30.8%, fight19-20 76.8%, fight24 97.9%, fight25 94.8%, fight26 91.1%, fight27 0.0% |
| 40 | Chimchar | 26 | 3.24 | 98.1% | fight02 96.3%, fight03 98.7%, fight05 88.1%, fight08 97.7%, fight09 98.6%, fight10 98.6%, fight11 93.4%, fight12 98.6%, fight13 97.1%, fight14 97.8%, fight16 97.5%, fight18 59.6%, fight19-20 70.2%, fight26 96.8%, fight27 3.5% |
| 41 | Turtwig | 26 | 10.71 | 56.8% | fight02 97.8%, fight04 98.7%, fight05 87.4%, fight06 97.6%, fight07 98.4%, fight08 87.4%, fight09 83.3%, fight11 88.6%, fight12 97.8%, fight13 94.1%, fight14 98.4%, fight15 48.5%, fight16 98.8%, fight17 97.6%, fight18 0.0%, fight19-20 87.2%, fight24 77.8%, fight26 95.1%, fight27 5.0% |
| 42 | Piplup | 26 | 8.59 | 43.1% | fight02 97.9%, fight05 95.1%, fight08 96.5%, fight09 96.9%, fight10 96.0%, fight11 94.5%, fight14 98.2%, fight16 96.6%, fight17 96.5%, fight18 0.2%, fight19-20 92.8%, fight21 98.2%, fight22 92.0%, fight24 85.5%, fight25 93.7%, fight26 87.4%, fight27 8.0% |
| 43 | Turtwig | 26 | 5.59 | 91.1% | fight02 98.9%, fight05 96.5%, fight06 98.5%, fight07 98.7%, fight08 93.9%, fight10 97.3%, fight11 97.2%, fight12 98.3%, fight13 96.1%, fight14 97.0%, fight16 97.7%, fight18 25.3%, fight19-20 83.1%, fight26 93.6%, fight27 0.0% |
| 44 | Chimchar | 26 | 6.83 | 86.0% | fight02 97.7%, fight05 91.7%, fight06 97.4%, fight08 91.7%, fight09 70.7%, fight14 98.9%, fight16 97.0%, fight17 88.6%, fight18 0.0%, fight19-20 65.2%, fight25 97.4%, fight26 98.7%, fight27 0.0% |
| 45 | Piplup | 26 | 5.65 | 92.1% | fight02 98.7%, fight05 89.2%, fight06 95.7%, fight07 98.7%, fight08 91.4%, fight10 97.6%, fight12 98.6%, fight14 98.8%, fight15 89.6%, fight16 78.3%, fight17 83.7%, fight18 0.0%, fight19-20 88.0%, fight24 82.4%, fight25 95.0%, fight26 96.8%, fight27 4.1% |
| 46 | Chimchar | 26 | 3.62 | 97.9% | fight05 89.9%, fight07 96.5%, fight08 96.9%, fight13 93.9%, fight18 21.0%, fight19-20 93.5%, fight24 97.6%, fight26 98.8%, fight27 19.2% |
| 47 | Turtwig | 26 | 4.65 | 96.7% | fight05 89.6%, fight06 97.2%, fight07 98.9%, fight08 96.2%, fight09 97.2%, fight10 98.3%, fight14 94.0%, fight16 98.5%, fight17 93.0%, fight18 0.0%, fight19-20 46.6%, fight24 97.0%, fight25 98.9%, fight26 97.6%, fight27 43.6% |
| 48 | Piplup | 26 | 6.32 | 91.9% | fight02 95.1%, fight05 93.0%, fight07 98.9%, fight08 95.5%, fight13 95.1%, fight16 97.2%, fight18 0.0%, fight19-20 68.3%, fight25 97.6%, fight26 94.5%, fight27 0.0% |
| 49 | Piplup | 26 | 4.12 | 86.5% | fight02 97.5%, fight05 80.5%, fight06 96.0%, fight07 98.1%, fight08 96.9%, fight16 85.1%, fight17 95.4%, fight18 42.5%, fight19-20 93.3%, fight24 94.8%, fight25 98.6%, fight26 84.3%, fight27 1.0% |
| 50 | Chimchar | 26 | 7.64 | 86.9% | fight05 85.2%, fight08 94.0%, fight09 84.8%, fight11 96.4%, fight14 97.6%, fight16 89.2%, fight17 87.1%, fight18 4.4%, fight19-20 2.8%, fight26 97.8%, fight27 0.0% |
| 51 | Chimchar | 26 | 8.10 | 85.8% | fight05 90.6%, fight06 96.7%, fight08 90.9%, fight09 71.0%, fight10 98.2%, fight12 98.3%, fight14 96.5%, fight16 97.9%, fight17 90.5%, fight18 0.8%, fight19-20 26.6%, fight22 96.8%, fight25 97.9%, fight26 92.2%, fight27 0.0% |
| 52 | Turtwig | 26 | 5.65 | 86.6% | fight05 89.1%, fight08 98.5%, fight13 94.9%, fight18 1.5%, fight19-20 95.1%, fight25 98.9%, fight26 97.8%, fight27 0.0% |
| 53 | Chimchar | 26 | 7.41 | 95.2% | fight02 98.1%, fight05 89.0%, fight06 98.6%, fight07 98.7%, fight08 86.7%, fight09 83.7%, fight14 96.7%, fight17 96.7%, fight18 0.5%, fight19-20 0.0%, fight24 95.1%, fight26 97.2%, fight27 3.3% |
| 54 | Piplup | 26 | 6.74 | 51.4% | fight02 98.1%, fight05 96.5%, fight07 98.4%, fight08 96.8%, fight11 85.0%, fight12 98.3%, fight16 89.9%, fight17 89.1%, fight18 64.5%, fight19-20 69.1%, fight24 87.2%, fight26 91.4%, fight27 0.0% |
| 55 | Turtwig | 26 | 5.17 | 58.0% | fight02 98.5%, fight03 98.4%, fight05 93.4%, fight06 98.2%, fight08 92.3%, fight09 93.3%, fight11 96.5%, fight12 95.7%, fight14 93.9%, fight18 81.2%, fight19-20 97.6%, fight22 97.7%, fight24 94.9%, fight26 94.3%, fight27 0.1% |
| 56 | Piplup | 26 | 5.13 | 89.5% | fight05 96.2%, fight07 97.3%, fight08 95.5%, fight09 98.3%, fight10 98.5%, fight14 98.8%, fight17 96.6%, fight18 8.2%, fight19-20 82.4%, fight21 98.4%, fight24 92.1%, fight25 96.0%, fight26 94.7%, fight27 5.0% |
| 57 | Chimchar | 26 | 4.51 | 93.3% | fight05 96.3%, fight08 95.7%, fight09 96.2%, fight10 98.8%, fight14 96.2%, fight16 95.8%, fight17 87.3%, fight18 65.0%, fight19-20 89.4%, fight22 98.5%, fight24 58.5%, fight26 79.1%, fight27 0.1% |
| 58 | Piplup | 26 | 9.93 | 73.8% | fight05 89.4%, fight06 87.8%, fight08 96.9%, fight09 97.7%, fight12 98.5%, fight14 96.4%, fight16 96.8%, fight17 95.7%, fight18 0.0%, fight19-20 1.5%, fight24 91.1%, fight25 91.0%, fight26 91.2%, fight27 0.0% |
| 59 | Piplup | 26 | 5.62 | 73.4% | fight02 98.9%, fight05 83.6%, fight08 95.8%, fight13 96.0%, fight14 98.9%, fight18 91.4%, fight19-20 33.3%, fight24 92.5%, fight25 92.2%, fight26 98.0%, fight27 0.0% |
| 60 | Turtwig | 26 | 9.84 | 69.0% | fight05 88.6%, fight06 89.5%, fight07 98.0%, fight08 82.7%, fight09 72.4%, fight10 98.4%, fight12 96.3%, fight13 98.8%, fight15 96.5%, fight16 96.8%, fight17 94.5%, fight18 0.0%, fight19-20 78.0%, fight21 95.5%, fight22 89.5%, fight24 68.6%, fight25 98.4%, fight26 96.0%, fight27 0.0% |
| 61 | Chimchar | 26 | 10.01 | 91.3% | fight02 97.3%, fight05 79.9%, fight06 97.4%, fight07 98.3%, fight08 80.4%, fight09 84.9%, fight10 98.7%, fight12 98.6%, fight14 97.1%, fight17 97.8%, fight18 0.0%, fight19-20 0.0%, fight24 91.5%, fight26 97.1%, fight27 0.0% |
| 62 | Piplup | 26 | 6.26 | 87.0% | fight05 88.8%, fight08 92.9%, fight09 87.2%, fight10 96.9%, fight12 98.8%, fight14 85.7%, fight18 18.9%, fight19-20 49.0%, fight22 98.5%, fight24 94.3%, fight25 96.5%, fight26 96.9%, fight27 4.5% |
| 63 | Piplup | 26 | 4.93 | 95.4% | fight02 98.1%, fight05 84.5%, fight06 93.3%, fight07 98.4%, fight08 97.1%, fight09 84.6%, fight10 98.5%, fight11 98.9%, fight14 88.1%, fight16 98.2%, fight17 97.9%, fight18 38.6%, fight19-20 65.1%, fight24 92.3%, fight25 91.0%, fight27 0.0% |
| 64 | Chimchar | 26 | 6.89 | 92.1% | fight02 97.9%, fight05 93.8%, fight08 95.4%, fight09 66.0%, fight10 86.2%, fight12 98.3%, fight14 83.6%, fight16 81.6%, fight17 73.3%, fight18 0.0%, fight19-20 26.4%, fight24 97.1%, fight26 98.9%, fight27 59.1% |
| 65 | Piplup | 26 | 9.42 | 80.6% | fight05 95.5%, fight06 98.4%, fight07 98.7%, fight08 93.2%, fight09 68.6%, fight10 95.2%, fight12 75.7%, fight14 95.1%, fight16 84.6%, fight17 91.1%, fight18 0.0%, fight19-20 20.3%, fight25 98.8%, fight26 90.8%, fight27 0.0% |
| 66 | Piplup | 26 | 5.84 | 94.4% | fight02 98.5%, fight05 92.2%, fight06 98.6%, fight07 98.1%, fight08 93.1%, fight09 74.4%, fight10 98.7%, fight13 97.7%, fight14 97.5%, fight16 97.7%, fight17 91.2%, fight18 0.0%, fight19-20 72.2%, fight22 95.2%, fight24 89.0%, fight26 96.4%, fight27 32.4% |
| 67 | Piplup | 26 | 8.50 | 52.6% | fight02 98.9%, fight05 93.2%, fight08 93.3%, fight09 79.0%, fight10 98.6%, fight11 98.3%, fight13 97.1%, fight14 98.2%, fight17 97.5%, fight18 0.0%, fight19-20 81.7%, fight21 97.4%, fight22 96.4%, fight24 83.0%, fight25 97.9%, fight26 89.0%, fight27 0.1% |
| 68 | Chimchar | 26 | 5.54 | 97.8% | fight05 93.5%, fight08 94.6%, fight11 98.9%, fight14 97.4%, fight16 89.3%, fight17 93.9%, fight18 0.0%, fight19-20 27.4%, fight26 96.1%, fight27 0.1% |
| 69 | Turtwig | 26 | 6.53 | 98.1% | fight05 89.8%, fight07 98.7%, fight08 95.3%, fight09 67.2%, fight11 95.7%, fight12 96.5%, fight14 98.1%, fight17 92.8%, fight18 0.0%, fight19-20 94.9%, fight24 66.2%, fight26 96.2%, fight27 0.1% |
| 70 | Turtwig | 26 | 8.91 | 38.5% | fight05 91.8%, fight08 94.7%, fight09 96.8%, fight10 98.6%, fight13 98.8%, fight14 93.5%, fight16 98.3%, fight17 94.7%, fight18 0.0%, fight19-20 90.4%, fight21 97.1%, fight22 98.8%, fight24 77.4%, fight26 84.6%, fight27 0.0% |
| 71 | Turtwig | 26 | 8.42 | 70.3% | fight02 98.6%, fight05 86.1%, fight08 92.8%, fight09 95.0%, fight10 95.1%, fight11 81.6%, fight13 93.9%, fight16 98.9%, fight17 97.6%, fight18 0.0%, fight19-20 28.3%, fight24 97.1%, fight26 86.6%, fight27 0.1% |
| 72 | Turtwig | 26 | 5.91 | 84.9% | fight02 98.4%, fight05 93.7%, fight07 96.3%, fight08 95.9%, fight16 98.5%, fight17 98.5%, fight18 0.0%, fight19-20 91.0%, fight24 96.9%, fight26 93.8%, fight27 0.0% |
| 73 | Chimchar | 26 | 11.11 | 71.3% | fight02 98.8%, fight05 93.2%, fight06 92.0%, fight07 98.7%, fight08 94.4%, fight09 90.3%, fight10 95.8%, fight11 83.6%, fight14 62.9%, fight16 92.3%, fight17 68.2%, fight18 0.0%, fight19-20 0.0%, fight24 98.2%, fight26 86.9%, fight27 0.2% |
| 74 | Turtwig | 26 | 8.50 | 79.0% | fight02 98.2%, fight05 91.3%, fight07 98.5%, fight08 96.0%, fight09 97.3%, fight10 98.0%, fight11 95.6%, fight12 97.6%, fight13 98.4%, fight14 95.4%, fight16 95.0%, fight17 63.4%, fight18 0.0%, fight19-20 73.0%, fight21 98.9%, fight23 98.3%, fight24 78.2%, fight26 89.6%, fight27 0.1% |
| 75 | Chimchar | 26 | 9.26 | 89.1% | fight02 94.8%, fight05 88.8%, fight06 88.1%, fight08 92.6%, fight09 84.3%, fight10 96.4%, fight11 63.4%, fight14 88.2%, fight16 86.6%, fight17 89.0%, fight18 0.0%, fight19-20 1.0%, fight22 97.1%, fight24 79.7%, fight25 88.9%, fight26 92.2%, fight27 36.0% |
| 76 | Turtwig | 26 | 13.81 | 17.7% | fight01 98.3%, fight05 91.0%, fight08 91.9%, fight10 96.1%, fight11 88.3%, fight12 96.6%, fight14 96.4%, fight16 90.8%, fight17 92.1%, fight18 0.0%, fight19-20 21.8%, fight21 91.2%, fight22 56.6%, fight24 96.0%, fight26 89.3%, fight27 0.0% |
| 77 | Turtwig | 26 | 6.78 | 72.8% | fight05 92.5%, fight07 98.3%, fight09 98.4%, fight10 98.4%, fight12 97.3%, fight13 97.8%, fight16 98.0%, fight17 96.8%, fight18 0.4%, fight19-20 41.5%, fight22 85.9%, fight25 98.0%, fight26 95.1%, fight27 26.8% |
| 78 | Chimchar | 26 | 7.67 | 89.9% | fight02 98.5%, fight04 98.5%, fight05 91.0%, fight07 98.5%, fight08 97.4%, fight09 98.8%, fight16 94.8%, fight17 92.8%, fight18 0.0%, fight19-20 39.5%, fight25 96.3%, fight26 95.4%, fight27 0.0% |
| 79 | Turtwig | 26 | 4.03 | 95.4% | fight02 98.8%, fight05 86.0%, fight06 96.6%, fight07 97.8%, fight08 94.7%, fight09 88.2%, fight11 90.1%, fight13 96.9%, fight15 98.3%, fight16 96.8%, fight17 98.4%, fight18 19.5%, fight19-20 72.9%, fight24 98.6%, fight26 96.1%, fight27 31.8% |
| 80 | Chimchar | 26 | 8.16 | 87.9% | fight05 93.8%, fight08 86.8%, fight09 82.9%, fight11 72.6%, fight12 98.5%, fight14 91.5%, fight16 98.7%, fight17 94.8%, fight18 7.4%, fight19-20 0.0%, fight26 96.5%, fight27 0.0% |
| 81 | Piplup | 26 | 9.29 | 76.7% | fight02 98.2%, fight05 93.8%, fight06 97.6%, fight08 88.6%, fight09 93.4%, fight11 98.8%, fight13 97.4%, fight14 98.7%, fight16 86.7%, fight17 87.6%, fight18 0.0%, fight19-20 16.5%, fight24 84.0%, fight25 98.7%, fight26 97.1%, fight27 0.0% |
| 82 | Chimchar | 26 | 6.02 | 93.4% | fight05 94.2%, fight06 98.6%, fight08 95.8%, fight09 92.2%, fight10 98.7%, fight11 72.7%, fight14 91.7%, fight16 98.0%, fight17 93.3%, fight18 19.8%, fight19-20 0.0%, fight24 83.9%, fight26 96.2%, fight27 40.2% |
| 83 | Turtwig | 26 | 9.62 | 55.4% | fight05 96.1%, fight06 98.4%, fight07 98.3%, fight08 95.7%, fight10 98.3%, fight11 85.0%, fight12 98.0%, fight14 96.9%, fight17 93.5%, fight18 0.1%, fight19-20 21.6%, fight22 98.0%, fight24 91.9%, fight25 97.4%, fight26 93.6%, fight27 0.0% |
| 84 | Turtwig | 26 | 10.02 | 39.1% | fight05 92.9%, fight06 96.6%, fight08 93.4%, fight09 95.9%, fight11 81.8%, fight14 97.0%, fight16 94.0%, fight17 83.8%, fight18 0.0%, fight19-20 74.8%, fight22 86.5%, fight24 84.9%, fight26 96.4%, fight27 0.0% |
| 85 | Piplup | 26 | 11.60 | 62.3% | fight05 90.9%, fight06 91.0%, fight08 94.9%, fight09 57.4%, fight12 95.2%, fight14 82.3%, fight16 85.2%, fight17 89.2%, fight18 0.0%, fight19-20 29.5%, fight21 98.7%, fight24 68.4%, fight25 98.9%, fight26 94.0%, fight27 0.0% |
| 86 | Piplup | 26 | 11.05 | 44.8% | fight05 88.1%, fight06 96.0%, fight07 98.7%, fight08 88.6%, fight09 91.3%, fight12 86.5%, fight13 96.2%, fight16 78.4%, fight17 86.5%, fight18 27.8%, fight19-20 7.5%, fight23 98.5%, fight24 98.8%, fight26 73.1%, fight27 0.0% |
| 87 | Piplup | 26 | 9.56 | 68.0% | fight02 98.8%, fight05 81.7%, fight08 95.2%, fight09 51.1%, fight11 84.1%, fight12 95.1%, fight13 97.1%, fight16 90.0%, fight17 84.2%, fight18 0.0%, fight19-20 45.9%, fight24 97.3%, fight26 95.7%, fight27 0.0% |
| 88 | Turtwig | 26 | 7.39 | 73.9% | fight05 90.1%, fight08 98.6%, fight09 95.3%, fight10 98.4%, fight11 98.8%, fight17 97.9%, fight18 0.0%, fight19-20 33.8%, fight26 96.6%, fight27 21.6% |
| 89 | Chimchar | 26 | 7.18 | 96.9% | fight05 94.5%, fight08 97.5%, fight11 78.0%, fight12 98.9%, fight13 98.9%, fight14 98.2%, fight16 85.9%, fight17 97.0%, fight18 1.4%, fight19-20 0.0%, fight26 96.9%, fight27 13.5% |
| 90 | Piplup | 26 | 3.58 | 90.6% | fight02 97.8%, fight05 89.0%, fight08 97.0%, fight17 93.6%, fight18 46.2%, fight24 96.2%, fight26 98.2%, fight27 0.4% |
| 91 | Chimchar | 26 | 7.53 | 68.1% | fight05 91.3%, fight08 97.3%, fight09 78.3%, fight10 97.7%, fight12 98.6%, fight16 93.5%, fight17 83.7%, fight18 54.6%, fight19-20 33.9%, fight21 97.0%, fight23 98.2%, fight24 98.7%, fight26 86.6%, fight27 0.0% |
| 92 | Chimchar | 26 | 4.32 | 95.7% | fight05 95.4%, fight07 97.3%, fight08 89.8%, fight09 98.8%, fight10 94.9%, fight14 93.4%, fight16 96.8%, fight17 95.5%, fight18 10.7%, fight19-20 58.6%, fight24 88.0%, fight26 97.0%, fight27 31.0% |
| 93 | Chimchar | 26 | 7.78 | 86.5% | fight02 97.8%, fight05 85.9%, fight07 96.6%, fight08 77.6%, fight09 73.4%, fight10 98.6%, fight11 52.5%, fight12 98.6%, fight14 89.9%, fight16 95.6%, fight17 85.1%, fight18 0.0%, fight19-20 37.9%, fight23 98.5%, fight27 1.3% |
| 94 | Turtwig | 26 | 8.25 | 66.6% | fight02 98.7%, fight05 88.5%, fight07 97.5%, fight08 93.9%, fight09 95.1%, fight10 97.9%, fight11 55.2%, fight12 97.9%, fight14 97.1%, fight16 98.4%, fight17 95.4%, fight18 0.0%, fight19-20 75.0%, fight21 97.7%, fight22 91.5%, fight24 77.7%, fight26 79.2%, fight27 0.0% |
| 95 | Piplup | 26 | 6.12 | 90.9% | fight02 98.4%, fight05 88.8%, fight07 98.8%, fight08 93.8%, fight09 94.2%, fight12 98.7%, fight13 98.8%, fight14 96.9%, fight17 96.3%, fight18 41.8%, fight19-20 11.0%, fight22 97.0%, fight23 97.5%, fight24 89.3%, fight26 83.2%, fight27 0.5% |
| 96 | Piplup | 26 | 5.71 | 94.7% | fight02 98.7%, fight05 93.4%, fight08 96.7%, fight12 96.5%, fight14 95.6%, fight16 69.7%, fight17 96.5%, fight18 47.7%, fight19-20 34.5%, fight22 98.9%, fight26 95.2%, fight27 0.0% |
| 97 | Turtwig | 26 | 6.57 | 79.6% | fight05 93.2%, fight08 95.0%, fight09 85.1%, fight11 94.0%, fight14 93.4%, fight16 92.6%, fight17 98.4%, fight18 8.8%, fight19-20 54.0%, fight23 98.7%, fight26 93.0%, fight27 0.0% |
| 98 | Piplup | 26 | 7.85 | 70.1% | fight02 97.7%, fight05 91.8%, fight06 98.3%, fight07 97.2%, fight08 89.6%, fight10 94.6%, fight11 84.7%, fight14 92.9%, fight15 96.9%, fight16 98.9%, fight18 19.1%, fight19-20 75.8%, fight22 48.9%, fight23 94.7%, fight24 95.4%, fight26 77.6%, fight27 0.0% |
| 99 | Chimchar | 26 | 7.73 | 89.8% | fight02 98.6%, fight05 93.4%, fight08 91.9%, fight11 96.5%, fight14 90.7%, fight16 97.7%, fight17 96.5%, fight18 22.3%, fight19-20 0.0%, fight22 94.7%, fight27 0.0% |
| 100 | Chimchar | 26 | 5.13 | 86.6% | fight05 85.7%, fight07 98.1%, fight08 96.9%, fight09 93.7%, fight10 96.9%, fight14 98.5%, fight17 97.1%, fight18 78.9%, fight19-20 57.5%, fight24 83.1%, fight25 97.4%, fight26 93.3%, fight27 0.0% |
