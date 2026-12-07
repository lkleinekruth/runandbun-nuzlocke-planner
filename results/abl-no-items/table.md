# All fights: box planner results (updated 2026-11-04 14:04)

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
| fight02 | Youngster Calvin (Route 102) | 100 | searched 79, trivial 21 | 100.0% / 98.0% | 100.0% | 98.9% | 100.0% | 100.0% | 0.01 | 96.2% | - | rookidee 1006, lillipup 62, poochyena 3 | 2.1 |
| fight03 | Bug Catcher Rick (Route 102) | 100 | hard 1, searched 64, trivial 35 | 100.0% / 65.0% | 100.0% | 99.5% | 99.9% | 100.0% | 0.01 | 73.1% | - | sizzlipede 434, pineco 89, grubbin 32 | 2.2 |
| fight04 | Youngster Allen (Route 102) | 100 | searched 46, trivial 54 | 100.0% / 94.6% | 100.0% | 99.8% | 100.0% | 100.0% | 0.00 | 98.9% | - | psyduck 121, litleo 38, skiddo 4 | 1.0 |
| fight05 | Lass Tiana (Route 102) | 100 | hard 7, searched 93 | 100.0% / 69.4% | 100.0% | 89.8% | 99.6% | 100.0% | 0.11 | 74.9% | - | spinda 10112, swirlix 481 | 6.2 |
| fight06 | Triathlete Mikey (Route 104 (South)) | 100 | searched 87, trivial 13 | 100.0% / 25.0% | 100.0% | 97.5% | 99.7% | 99.9% | 0.03 | 79.8% | - | yanma 1396, clobbopus 1204, krabby 332 | 7.0 |
| fight07 | Fisherman Darian (Route 104 (South)) | 100 | searched 93, trivial 7 | 100.0% / 62.3% | 100.0% | 98.8% | 99.9% | 100.0% | 0.01 | 93.2% | - | magikarp 1324 | 3.9 |
| fight08 | Lady Cindy (Route 104 (South)) | 100 | hard 3, searched 97 | 99.8% / 3.6% | 99.7% | 93.2% | 98.3% | 99.3% | 0.10 | 75.1% | - | phanpy 5990, jigglypuff 3265, minccino 975 | 16.1 |
| fight09 | Team Aqua Grunt (Route 104 (South)) | 100 | hard 27, searched 64, trivial 9 | 96.2% / 21.7% | 98.8% | 86.8% | 95.5% | 97.7% | 0.24 | 0.1% | - | exeggcute 10518, carvanha 6637, croagunk 5816 | 11.1 |
| fight10 | Fisherman Elliot (Route 106) | 100 | searched 88, trivial 12 | 100.0% / 73.1% | 100.0% | 98.3% | 99.9% | 100.0% | 0.02 | 90.9% | - | lombre 1289, staryu 274, arrokuda 208 | 7.3 |
| fight11 | Ruin Maniac Georgie (Route 106) | 100 | hard 8, searched 83, trivial 9 | 100.0% / 50.2% | 100.0% | 93.8% | 99.3% | 99.8% | 0.07 | 22.2% | - | munchlax 5296, sandygast 1030, mawile 802, dwebble 74 | 10.5 |
| fight12 | Tuber Chandler (Route 109) | 100 | hard 1, searched 96, trivial 3 | 100.0% / 48.8% | 99.9% | 97.4% | 99.4% | 99.9% | 0.03 | 20.0% | - | elekid 1763, magby 1175, smoochum 514 | 7.0 |
| fight13 | Tuber Lola (Route 109) | 100 | searched 98, trivial 2 | 100.0% / 52.6% | 100.0% | 98.4% | 99.9% | 100.0% | 0.02 | 90.0% | - | herdier 1556, fletchinder 136 | 4.6 |
| fight14 | Sailor Edmond (Route 109) | 100 | hard 6, searched 88, trivial 6 | 100.0% / 48.5% | 100.0% | 94.8% | 99.2% | 99.8% | 0.06 | 37.8% | - | buizel 3490, palpitoad 2407, wingull 308 | 9.2 |
| fight15 | Fisherman Bill (Route 109) | 100 | hard 1, searched 13, trivial 86 | 100.0% / 95.4% | 100.0% | 99.2% | 99.9% | 100.0% | 0.01 | 48.5% | - | scatterbug 490, wurmple 239, blipbug 103, weedle 84 | 1.7 |
| fight16 | Tuber Ricky (Route 109) | 100 | hard 6, searched 94 | 100.0% / 10.8% | 99.9% | 94.3% | 98.8% | 99.6% | 0.08 | 57.5% | - | luxio 4713, nidorino 2392, aipom 445 | 15.5 |
| fight17 | Tuber Hailey (Route 109) | 100 | hard 6, searched 94 | 100.0% / 32.6% | 100.0% | 91.9% | 98.6% | 99.6% | 0.10 | 21.1% | - | nidorina 4977, flaaffy 4142, mienfoo 876 | 13.4 |
| fight18 | Camper Gavi (Route 110 (South)) (optional) | 100 | hard 100 | 53.1% / 0.0% | 86.6% | 13.9% | 35.1% | 57.3% | 2.50 | 0.0% | - | eelektrik 75146, sunflora 59196, dustox 53760, ponyta 22986 | 39.4 |
| fight19-20 | Team Aqua Grunt 1 + Team Aqua Grunt 2 (Slateport Museum), gauntlet | 100 | hard 76, searched 24 | 96.2% / 0.4% | 98.7% | 52.2% | 80.8% | 93.2% | 0.80 | 0.0% | - | whirlipede 41293, frillish 12410, skrelp 9463, mareanie 7333 | 37.3 |
| fight21 | Battle Girl Laura (Dewford Gym) | 100 | searched 46, trivial 54 | 100.0% / 80.2% | 100.0% | 98.7% | 99.8% | 99.9% | 0.02 | 90.1% | - | stufful 1151, mankey 400, riolu 33 | 4.7 |
| fight22 | Sailor Brenden (Dewford Gym) | 100 | hard 2, searched 59, trivial 39 | 100.0% / 81.8% | 100.0% | 98.1% | 99.8% | 100.0% | 0.02 | 55.2% | - | heracross 2070, farfetchdgalar 107 | 3.3 |
| fight23 | Battle Girl Lilith (Dewford Gym) | 100 | searched 54, trivial 46 | 100.0% / 90.7% | 100.0% | 99.7% | 100.0% | 100.0% | 0.00 | 96.3% | - | ledian 288, mankey 60, makuhita 3 | 3.9 |
| fight24 | Black Belt Cristian (Dewford Gym) | 100 | hard 9, searched 87, trivial 4 | 100.0% / 37.0% | 100.0% | 92.5% | 99.0% | 99.8% | 0.09 | 55.7% | - | gurdurr 4582, machoke 2690, meditite 1495 | 14.3 |
| fight25 | Black Belt Takao (Dewford Gym) | 100 | searched 94, trivial 6 | 100.0% / 44.1% | 100.0% | 98.6% | 99.8% | 100.0% | 0.02 | 89.5% | - | mienfoo 981, buneary 359, breloom 277 | 9.6 |
| fight26 | Battle Girl Jocelyn (Dewford Gym) | 100 | hard 8, searched 92 | 100.0% / 36.0% | 99.8% | 91.2% | 98.4% | 99.5% | 0.12 | 48.7% | - | hakamoo 4080, golett 2370, pignite 2221, kecleon 2192 | 21.4 |
| fight27 | Leader Brawly (Dewford Gym) | 100 | hard 100 | 51.2% / 0.0% | 83.4% | 4.7% | 19.7% | 43.6% | 3.07 | 0.0% | - | hitmontop 85027, lopunny 65455, combusken 52476, scraggy 46798 | 56.9 |

Gauntlet fight19-20 (final plans, per box): battle reached / won / our mean deaths after it
- battle 1: 100.0% / 100.0% / 0.58; battle 2: 100.0% / 99.5% / 1.26
- battle 1: 100.0% / 99.9% / 0.07; battle 2: 99.9% / 99.9% / 0.17
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 99.8% / 0.40
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 98.8% / 0.94
- battle 1: 100.0% / 100.0% / 0.44; battle 2: 100.0% / 99.4% / 1.25
- battle 1: 100.0% / 99.6% / 0.27; battle 2: 99.6% / 99.1% / 1.25
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 99.9% / 0.12
- battle 1: 100.0% / 100.0% / 0.17; battle 2: 100.0% / 99.8% / 0.45
- battle 1: 100.0% / 100.0% / 0.05; battle 2: 100.0% / 99.6% / 0.94
- battle 1: 100.0% / 100.0% / 0.05; battle 2: 100.0% / 100.0% / 0.23
- battle 1: 100.0% / 100.0% / 0.00; battle 2: 100.0% / 100.0% / 0.17
- battle 1: 100.0% / 99.9% / 0.09; battle 2: 99.9% / 99.9% / 0.31
- battle 1: 100.0% / 99.9% / 0.20; battle 2: 99.9% / 99.0% / 1.17
- battle 1: 100.0% / 99.9% / 0.05; battle 2: 99.9% / 99.7% / 0.60
- battle 1: 100.0% / 100.0% / 0.12; battle 2: 100.0% / 99.9% / 0.70
- battle 1: 100.0% / 99.7% / 0.24; battle 2: 99.7% / 99.4% / 0.64
- battle 1: 100.0% / 100.0% / 0.15; battle 2: 100.0% / 97.6% / 1.25
- battle 1: 100.0% / 100.0% / 0.15; battle 2: 100.0% / 98.6% / 0.67
- battle 1: 100.0% / 100.0% / 0.00; battle 2: 100.0% / 100.0% / 0.01
- battle 1: 100.0% / 99.9% / 0.06; battle 2: 99.9% / 99.8% / 0.37
- battle 1: 100.0% / 100.0% / 0.12; battle 2: 100.0% / 99.7% / 0.73
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 100.0% / 0.11
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 98.6% / 1.00
- battle 1: 100.0% / 99.7% / 0.33; battle 2: 99.7% / 90.7% / 1.51
- battle 1: 100.0% / 99.4% / 0.28; battle 2: 99.4% / 98.2% / 0.75
- battle 1: 100.0% / 99.9% / 0.16; battle 2: 99.9% / 99.7% / 1.12
- battle 1: 100.0% / 99.9% / 0.30; battle 2: 99.9% / 99.2% / 0.69
- battle 1: 100.0% / 99.5% / 0.05; battle 2: 99.5% / 98.9% / 0.64
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 100.0% / 0.08
- battle 1: 100.0% / 99.7% / 0.23; battle 2: 99.7% / 98.8% / 1.18
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 99.9% / 0.05
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 99.7% / 0.12
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 100.0% / 0.07
- battle 1: 100.0% / 100.0% / 0.23; battle 2: 100.0% / 97.4% / 1.35
- battle 1: 100.0% / 100.0% / 0.15; battle 2: 100.0% / 98.6% / 1.15
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 100.0% / 0.08
- battle 1: 100.0% / 99.6% / 0.38; battle 2: 99.6% / 97.6% / 1.26
- battle 1: 100.0% / 99.7% / 0.09; battle 2: 99.7% / 98.4% / 0.76
- battle 1: 100.0% / 99.8% / 0.07; battle 2: 99.8% / 98.4% / 0.57
- battle 1: 100.0% / 100.0% / 0.17; battle 2: 100.0% / 98.0% / 0.49
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 99.8% / 0.20
- battle 1: 100.0% / 100.0% / 0.01; battle 2: 100.0% / 100.0% / 0.04
- battle 1: 100.0% / 99.9% / 0.02; battle 2: 99.9% / 99.2% / 0.22
- battle 1: 100.0% / 99.9% / 0.05; battle 2: 99.9% / 99.7% / 0.50
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 99.9% / 0.20
- battle 1: 100.0% / 100.0% / 0.05; battle 2: 100.0% / 100.0% / 0.12
- battle 1: 100.0% / 100.0% / 0.17; battle 2: 100.0% / 98.1% / 0.98
- battle 1: 100.0% / 100.0% / 0.20; battle 2: 100.0% / 99.8% / 0.44
- battle 1: 100.0% / 99.9% / 0.15; battle 2: 99.9% / 98.9% / 0.25
- battle 1: 100.0% / 99.1% / 0.15; battle 2: 99.1% / 95.6% / 1.70
- battle 1: 100.0% / 100.0% / 0.01; battle 2: 100.0% / 99.7% / 1.14
- battle 1: 100.0% / 100.0% / 0.01; battle 2: 100.0% / 100.0% / 0.10
- battle 1: 100.0% / 99.5% / 0.35; battle 2: 99.5% / 87.7% / 2.04
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 99.9% / 0.35
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 100.0% / 0.09
- battle 1: 100.0% / 99.9% / 0.08; battle 2: 99.9% / 99.7% / 0.16
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 100.0% / 0.17
- battle 1: 100.0% / 100.0% / 0.14; battle 2: 100.0% / 97.6% / 1.68
- battle 1: 100.0% / 99.8% / 0.13; battle 2: 99.8% / 99.5% / 0.79
- battle 1: 100.0% / 99.9% / 0.07; battle 2: 99.9% / 99.2% / 0.34
- battle 1: 100.0% / 100.0% / 1.05; battle 2: 100.0% / 94.6% / 2.85
- battle 1: 100.0% / 99.4% / 0.18; battle 2: 99.4% / 95.4% / 1.31
- battle 1: 100.0% / 99.9% / 0.07; battle 2: 99.9% / 99.4% / 0.38
- battle 1: 100.0% / 100.0% / 0.16; battle 2: 100.0% / 96.6% / 1.68
- battle 1: 100.0% / 99.3% / 0.49; battle 2: 99.3% / 95.6% / 1.53
- battle 1: 100.0% / 100.0% / 0.19; battle 2: 100.0% / 98.9% / 0.47
- battle 1: 100.0% / 100.0% / 0.03; battle 2: 100.0% / 99.8% / 0.30
- battle 1: 100.0% / 100.0% / 0.14; battle 2: 100.0% / 99.2% / 1.51
- battle 1: 100.0% / 100.0% / 0.02; battle 2: 100.0% / 99.9% / 0.11
- battle 1: 100.0% / 99.8% / 0.05; battle 2: 99.8% / 99.1% / 0.31
- battle 1: 100.0% / 100.0% / 0.10; battle 2: 100.0% / 98.8% / 0.92
- battle 1: 100.0% / 100.0% / 0.01; battle 2: 100.0% / 100.0% / 0.08
- battle 1: 100.0% / 100.0% / 1.01; battle 2: 100.0% / 98.1% / 2.18
- battle 1: 100.0% / 100.0% / 0.11; battle 2: 100.0% / 99.2% / 0.56
- battle 1: 100.0% / 100.0% / 0.35; battle 2: 100.0% / 98.7% / 1.34
- battle 1: 100.0% / 100.0% / 0.31; battle 2: 100.0% / 98.3% / 1.27
- battle 1: 100.0% / 99.9% / 0.15; battle 2: 99.9% / 98.0% / 1.19
- battle 1: 100.0% / 99.3% / 0.36; battle 2: 99.3% / 98.0% / 1.10
- battle 1: 100.0% / 100.0% / 0.10; battle 2: 100.0% / 99.6% / 0.46
- battle 1: 100.0% / 100.0% / 0.10; battle 2: 100.0% / 96.5% / 1.20
- battle 1: 100.0% / 99.9% / 0.16; battle 2: 99.9% / 99.7% / 1.43
- battle 1: 100.0% / 99.7% / 0.89; battle 2: 99.7% / 94.2% / 2.70
- battle 1: 100.0% / 99.9% / 0.12; battle 2: 99.9% / 99.3% / 1.07
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 98.7% / 0.45
- battle 1: 100.0% / 99.8% / 0.09; battle 2: 99.8% / 99.6% / 0.27
- battle 1: 100.0% / 99.9% / 0.97; battle 2: 99.9% / 93.5% / 2.38
- battle 1: 100.0% / 100.0% / 0.13; battle 2: 100.0% / 93.9% / 1.22
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 98.3% / 1.14
- battle 1: 100.0% / 99.9% / 0.64; battle 2: 99.9% / 96.9% / 0.92
- battle 1: 100.0% / 100.0% / 0.00; battle 2: 100.0% / 100.0% / 0.01
- battle 1: 100.0% / 99.9% / 0.08; battle 2: 99.9% / 99.6% / 0.94
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 99.9% / 0.77
- battle 1: 100.0% / 99.9% / 0.12; battle 2: 99.9% / 99.6% / 0.95
- battle 1: 100.0% / 100.0% / 0.06; battle 2: 100.0% / 99.8% / 0.56
- battle 1: 100.0% / 100.0% / 0.18; battle 2: 100.0% / 99.0% / 1.65
- battle 1: 100.0% / 100.0% / 0.18; battle 2: 100.0% / 99.4% / 0.87
- battle 1: 100.0% / 100.0% / 0.07; battle 2: 100.0% / 99.7% / 0.65
- battle 1: 100.0% / 100.0% / 0.04; battle 2: 100.0% / 100.0% / 0.32
- battle 1: 100.0% / 100.0% / 0.18; battle 2: 100.0% / 99.5% / 1.93
- battle 1: 100.0% / 99.9% / 0.06; battle 2: 99.9% / 99.4% / 0.61

## Per box (run)

Deaths per battle of each fight's final plan, summed over the planned fights. Each fight starts from the
run's full box (fights are independent; deaths do not carry over), so the sum is how many Pokémon the
run would lose in expectation if every fight were played from a full box.

| box | starter | fights planned | sum of deaths/battle | lowest final win | fights below 99% deathless |
|---:|---|---:|---:|---:|---|
| 1 | Turtwig | 26 | 7.33 | 81.5% | fight05 95.2%, fight07 98.5%, fight08 87.9%, fight09 92.0%, fight10 98.9%, fight12 98.3%, fight13 95.1%, fight18 18.5%, fight19-20 22.4%, fight22 83.4%, fight24 97.4%, fight26 95.5%, fight27 0.5% |
| 2 | Piplup | 26 | 5.99 | 57.1% | fight02 98.8%, fight05 94.6%, fight07 93.2%, fight08 98.1%, fight17 98.0%, fight18 17.2%, fight19-20 85.0%, fight26 85.5%, fight27 0.0% |
| 3 | Turtwig | 26 | 7.45 | 60.8% | fight02 98.9%, fight05 82.6%, fight07 97.4%, fight08 94.7%, fight18 0.0%, fight19-20 72.7%, fight26 97.6%, fight27 1.5% |
| 4 | Piplup | 26 | 8.02 | 81.8% | fight02 98.2%, fight05 87.5%, fight06 96.3%, fight07 96.8%, fight08 95.6%, fight09 89.2%, fight10 98.2%, fight12 94.9%, fight14 93.4%, fight16 96.6%, fight17 95.9%, fight18 0.6%, fight19-20 39.1%, fight21 92.5%, fight23 98.6%, fight24 87.0%, fight25 98.4%, fight26 97.3%, fight27 0.8% |
| 5 | Chimchar | 26 | 11.17 | 85.4% | fight02 98.3%, fight05 83.8%, fight06 96.8%, fight08 84.7%, fight09 0.1%, fight10 98.2%, fight11 92.7%, fight12 98.8%, fight14 70.1%, fight16 96.7%, fight17 83.1%, fight18 0.0%, fight19-20 22.0%, fight24 92.5%, fight25 98.1%, fight26 87.8%, fight27 0.0% |
| 6 | Piplup | 26 | 9.18 | 82.2% | fight05 89.7%, fight06 97.4%, fight08 85.3%, fight09 89.1%, fight10 97.0%, fight11 85.1%, fight13 97.8%, fight14 92.6%, fight16 57.5%, fight17 49.9%, fight18 17.9%, fight19-20 21.0%, fight25 98.7%, fight26 97.1%, fight27 0.0% |
| 7 | Piplup | 26 | 4.83 | 93.2% | fight05 76.9%, fight07 98.8%, fight08 95.1%, fight10 98.3%, fight13 98.9%, fight16 97.9%, fight17 89.0%, fight18 40.1%, fight19-20 91.9%, fight26 88.2%, fight27 0.0% |
| 8 | Turtwig | 26 | 8.14 | 68.3% | fight01 98.0%, fight05 95.8%, fight06 96.9%, fight08 95.6%, fight09 84.9%, fight10 98.7%, fight11 55.2%, fight13 97.2%, fight17 94.4%, fight18 52.8%, fight19-20 67.5%, fight21 96.2%, fight24 91.9%, fight26 48.7%, fight27 0.0% |
| 9 | Turtwig | 26 | 7.67 | 76.7% | fight05 92.3%, fight08 90.6%, fight11 91.5%, fight12 98.8%, fight16 98.5%, fight17 95.5%, fight18 1.4%, fight19-20 29.0%, fight21 98.5%, fight24 93.5%, fight26 89.8%, fight27 0.0% |
| 10 | Turtwig | 26 | 7.59 | 92.3% | fight02 98.6%, fight05 83.4%, fight06 86.4%, fight08 75.1%, fight09 65.9%, fight10 98.7%, fight11 86.8%, fight12 98.6%, fight13 94.2%, fight14 98.9%, fight16 92.7%, fight17 86.9%, fight18 0.0%, fight19-20 80.9%, fight21 97.4%, fight24 70.1%, fight26 92.3%, fight27 0.0% |
| 11 | Piplup | 26 | 2.58 | 97.3% | fight02 98.6%, fight05 93.8%, fight07 96.3%, fight08 93.2%, fight09 72.0%, fight11 97.6%, fight12 98.6%, fight17 97.9%, fight18 49.3%, fight19-20 83.1%, fight24 96.2%, fight26 97.7%, fight27 57.5% |
| 12 | Piplup | 26 | 8.21 | 72.0% | fight02 97.9%, fight05 87.5%, fight06 93.4%, fight07 98.1%, fight08 94.7%, fight10 98.2%, fight11 94.8%, fight12 97.1%, fight13 98.0%, fight15 97.1%, fight16 98.0%, fight17 97.1%, fight18 0.2%, fight19-20 76.7%, fight21 98.5%, fight24 55.7%, fight25 98.4%, fight26 92.7%, fight27 0.3% |
| 13 | Chimchar | 26 | 7.07 | 93.2% | fight03 96.9%, fight05 85.2%, fight06 80.4%, fight07 98.0%, fight08 89.3%, fight09 93.9%, fight10 98.6%, fight11 94.3%, fight12 98.7%, fight13 98.7%, fight16 92.9%, fight17 96.8%, fight18 0.0%, fight19-20 15.0%, fight24 90.9%, fight26 96.0%, fight27 7.0% |
| 14 | Piplup | 26 | 11.44 | 73.8% | fight02 97.6%, fight05 83.1%, fight06 95.6%, fight07 98.6%, fight08 90.1%, fight09 47.5%, fight10 97.9%, fight14 97.9%, fight16 98.6%, fight17 91.6%, fight18 0.0%, fight19-20 57.9%, fight21 98.6%, fight22 98.0%, fight23 98.9%, fight26 90.2%, fight27 0.0% |
| 15 | Turtwig | 26 | 12.14 | 44.0% | fight02 98.7%, fight05 86.6%, fight06 92.0%, fight07 98.1%, fight08 94.0%, fight09 75.1%, fight11 22.2%, fight12 95.9%, fight13 90.0%, fight14 97.3%, fight15 93.0%, fight16 88.5%, fight17 21.1%, fight18 2.9%, fight19-20 47.2%, fight24 96.7%, fight25 98.6%, fight26 84.9%, fight27 0.0% |
| 16 | Chimchar | 26 | 6.74 | 87.8% | fight02 98.8%, fight05 88.9%, fight07 98.7%, fight08 93.9%, fight09 98.2%, fight10 97.4%, fight11 84.5%, fight13 92.7%, fight14 95.8%, fight16 83.4%, fight17 91.0%, fight18 0.8%, fight19-20 52.7%, fight26 80.4%, fight27 0.0% |
| 17 | Turtwig | 26 | 8.25 | 90.9% | fight02 98.8%, fight05 83.5%, fight06 83.9%, fight08 94.7%, fight09 31.7%, fight10 98.2%, fight11 93.2%, fight12 92.9%, fight13 95.3%, fight14 98.2%, fight17 78.1%, fight18 32.2%, fight19-20 20.1%, fight24 94.0%, fight26 96.9%, fight27 0.0% |
| 18 | Piplup | 26 | 7.26 | 66.9% | fight02 98.5%, fight05 86.8%, fight06 97.4%, fight07 98.9%, fight08 95.5%, fight10 97.5%, fight14 77.8%, fight16 97.8%, fight17 98.5%, fight18 0.0%, fight19-20 60.6%, fight26 93.0%, fight27 6.8% |
| 19 | Turtwig | 26 | 6.03 | 71.9% | fight05 95.9%, fight08 93.7%, fight09 96.2%, fight11 98.3%, fight16 93.9%, fight17 98.3%, fight18 40.3%, fight19-20 98.9%, fight21 98.8%, fight24 93.0%, fight26 81.6%, fight27 0.0% |
| 20 | Chimchar | 26 | 6.68 | 87.8% | fight02 97.6%, fight05 93.2%, fight07 97.4%, fight08 96.0%, fight10 96.2%, fight11 96.5%, fight12 98.9%, fight16 83.0%, fight17 87.9%, fight18 8.4%, fight19-20 75.7%, fight24 94.0%, fight25 92.4%, fight26 87.2%, fight27 0.1% |
| 21 | Piplup | 26 | 7.86 | 75.5% | fight02 98.7%, fight05 85.5%, fight08 95.0%, fight10 97.0%, fight11 98.7%, fight12 82.7%, fight13 98.4%, fight14 95.1%, fight16 97.6%, fight17 96.5%, fight18 12.9%, fight19-20 49.7%, fight24 93.3%, fight26 88.3%, fight27 0.0% |
| 22 | Turtwig | 26 | 7.48 | 69.0% | fight03 98.7%, fight05 95.8%, fight08 94.2%, fight09 97.2%, fight11 94.4%, fight12 96.4%, fight13 97.9%, fight14 97.1%, fight17 98.4%, fight18 0.0%, fight19-20 90.6%, fight24 97.5%, fight25 95.0%, fight26 85.0%, fight27 0.0% |
| 23 | Chimchar | 26 | 7.07 | 86.8% | fight05 93.5%, fight08 97.7%, fight09 92.3%, fight10 93.7%, fight11 91.0%, fight13 97.9%, fight16 67.2%, fight17 88.4%, fight18 0.0%, fight19-20 31.0%, fight21 97.1%, fight22 97.1%, fight24 97.6%, fight26 97.6%, fight27 3.4% |
| 24 | Chimchar | 26 | 6.95 | 90.7% | fight05 95.8%, fight08 97.8%, fight09 88.1%, fight10 98.1%, fight11 68.4%, fight14 75.7%, fight17 90.7%, fight18 25.4%, fight19-20 36.4%, fight21 94.7%, fight24 97.4%, fight26 92.6%, fight27 0.0% |
| 25 | Piplup | 26 | 8.94 | 83.0% | fight02 98.8%, fight05 92.7%, fight06 97.6%, fight08 95.2%, fight09 90.0%, fight10 96.6%, fight13 96.3%, fight14 87.9%, fight17 98.0%, fight18 0.0%, fight19-20 53.9%, fight22 97.6%, fight26 96.4%, fight27 0.1% |
| 26 | Chimchar | 26 | 7.75 | 88.6% | fight05 77.7%, fight06 83.7%, fight07 98.6%, fight08 92.7%, fight09 52.2%, fight10 98.7%, fight11 89.9%, fight12 98.9%, fight14 98.0%, fight16 92.9%, fight17 93.3%, fight18 29.2%, fight19-20 18.7%, fight21 97.8%, fight22 97.6%, fight26 98.1%, fight27 0.0% |
| 27 | Piplup | 26 | 4.09 | 91.4% | fight02 98.7%, fight04 98.9%, fight05 81.8%, fight06 96.3%, fight07 98.9%, fight08 92.5%, fight09 94.8%, fight10 98.8%, fight12 98.9%, fight13 98.2%, fight14 97.7%, fight17 98.0%, fight18 0.1%, fight19-20 57.8%, fight24 91.6%, fight26 97.8%, fight27 46.7% |
| 28 | Turtwig | 26 | 8.03 | 91.7% | fight02 97.9%, fight03 73.1%, fight05 89.2%, fight06 91.7%, fight07 98.4%, fight08 92.4%, fight09 84.4%, fight10 98.6%, fight11 71.1%, fight13 98.8%, fight14 91.3%, fight16 97.5%, fight17 98.3%, fight18 0.0%, fight19-20 57.8%, fight24 98.9%, fight25 98.6%, fight26 96.1%, fight27 0.0% |
| 29 | Turtwig | 26 | 9.02 | 46.5% | fight05 89.0%, fight08 94.7%, fight09 76.2%, fight13 98.0%, fight17 96.9%, fight18 1.3%, fight19-20 93.3%, fight24 96.8%, fight26 97.0%, fight27 0.0% |
| 30 | Piplup | 26 | 14.57 | 7.0% | fight05 95.1%, fight08 95.7%, fight09 69.2%, fight10 95.9%, fight13 98.8%, fight14 81.3%, fight15 93.6%, fight16 64.5%, fight17 82.5%, fight18 0.0%, fight19-20 29.8%, fight21 97.9%, fight22 98.8%, fight24 96.8%, fight26 79.4%, fight27 0.0% |
| 31 | Chimchar | 26 | 6.16 | 90.0% | fight05 88.8%, fight08 96.8%, fight13 93.9%, fight18 0.0%, fight19-20 96.3%, fight26 98.6%, fight27 2.9% |
| 32 | Turtwig | 26 | 4.50 | 82.4% | fight05 93.1%, fight08 95.6%, fight09 96.8%, fight10 98.8%, fight11 97.3%, fight16 97.0%, fight17 93.5%, fight18 41.0%, fight19-20 91.0%, fight24 88.2%, fight26 96.5%, fight27 0.0% |
| 33 | Piplup | 26 | 6.47 | 87.6% | fight02 98.8%, fight05 87.0%, fight06 79.8%, fight07 97.5%, fight08 94.3%, fight09 72.7%, fight12 97.0%, fight14 97.2%, fight16 98.9%, fight17 98.2%, fight18 0.0%, fight19-20 94.9%, fight24 98.5%, fight26 90.6%, fight27 2.4% |
| 34 | Turtwig | 26 | 8.07 | 89.6% | fight02 98.7%, fight05 82.1%, fight07 98.7%, fight08 93.5%, fight09 82.7%, fight10 98.5%, fight11 84.2%, fight12 93.1%, fight13 98.2%, fight16 93.3%, fight17 79.0%, fight18 2.6%, fight19-20 21.9%, fight24 87.9%, fight25 98.4%, fight26 97.3%, fight27 1.6% |
| 35 | Chimchar | 26 | 11.28 | 44.3% | fight05 91.2%, fight07 97.8%, fight08 92.1%, fight09 86.8%, fight10 95.6%, fight11 94.1%, fight12 98.7%, fight13 97.4%, fight14 37.8%, fight16 98.2%, fight17 95.1%, fight18 0.0%, fight19-20 31.9%, fight21 98.6%, fight22 98.1%, fight23 98.8%, fight24 78.9%, fight25 97.7%, fight26 97.5%, fight27 0.0% |
| 36 | Chimchar | 26 | 7.35 | 89.4% | fight02 98.7%, fight05 87.5%, fight06 97.4%, fight08 90.5%, fight09 74.8%, fight11 98.8%, fight14 97.7%, fight16 98.0%, fight17 94.7%, fight18 2.5%, fight19-20 93.1%, fight21 95.9%, fight24 94.1%, fight25 97.3%, fight26 87.0%, fight27 0.0% |
| 37 | Chimchar | 26 | 7.27 | 94.4% | fight02 98.4%, fight05 94.6%, fight07 98.0%, fight08 96.7%, fight09 91.6%, fight10 98.6%, fight12 98.7%, fight14 96.1%, fight17 97.6%, fight18 0.1%, fight19-20 26.1%, fight24 91.4%, fight25 98.0%, fight26 90.3%, fight27 0.0% |
| 38 | Piplup | 26 | 10.13 | 64.1% | fight05 89.5%, fight06 96.3%, fight07 97.3%, fight08 93.3%, fight09 54.6%, fight10 97.9%, fight11 86.2%, fight13 97.2%, fight14 78.2%, fight16 81.9%, fight17 96.8%, fight18 0.4%, fight19-20 48.9%, fight21 98.5%, fight24 91.3%, fight25 96.0%, fight26 92.5%, fight27 0.0% |
| 39 | Piplup | 26 | 7.97 | 61.2% | fight05 92.2%, fight08 96.3%, fight10 95.9%, fight12 94.6%, fight13 98.1%, fight16 91.8%, fight17 94.7%, fight18 27.6%, fight19-20 62.5%, fight21 98.3%, fight25 97.6%, fight26 95.4%, fight27 0.0% |
| 40 | Chimchar | 26 | 3.00 | 96.9% | fight02 97.2%, fight05 90.5%, fight08 98.1%, fight11 98.4%, fight12 98.6%, fight13 98.9%, fight14 98.3%, fight16 96.2%, fight17 98.0%, fight18 60.6%, fight19-20 72.6%, fight26 98.7%, fight27 28.7% |
| 41 | Turtwig | 26 | 10.70 | 51.3% | fight02 98.8%, fight05 91.5%, fight06 97.7%, fight08 85.0%, fight09 78.4%, fight11 88.4%, fight12 97.7%, fight13 93.7%, fight14 98.5%, fight15 48.5%, fight17 97.5%, fight18 0.0%, fight19-20 83.9%, fight21 96.6%, fight24 90.7%, fight26 91.2%, fight27 2.4% |
| 42 | Piplup | 26 | 9.27 | 36.3% | fight02 98.6%, fight05 94.6%, fight08 94.5%, fight09 96.3%, fight10 97.4%, fight11 92.1%, fight16 97.4%, fight17 97.8%, fight18 0.2%, fight19-20 96.7%, fight21 94.2%, fight22 95.9%, fight24 89.1%, fight25 95.4%, fight26 88.5%, fight27 0.0% |
| 43 | Turtwig | 26 | 5.51 | 87.2% | fight02 98.9%, fight05 96.7%, fight06 97.2%, fight07 98.8%, fight08 97.0%, fight10 98.7%, fight11 97.2%, fight13 98.3%, fight14 95.9%, fight16 97.2%, fight17 97.9%, fight18 27.8%, fight19-20 85.7%, fight26 92.5%, fight27 0.0% |
| 44 | Chimchar | 26 | 6.88 | 92.9% | fight02 97.8%, fight05 90.5%, fight06 98.0%, fight08 88.1%, fight09 63.1%, fight11 98.3%, fight12 98.9%, fight16 97.6%, fight17 86.0%, fight18 35.1%, fight19-20 61.8%, fight25 96.3%, fight26 89.1%, fight27 0.0% |
| 45 | Piplup | 26 | 5.66 | 93.6% | fight02 98.9%, fight05 84.2%, fight06 95.9%, fight07 98.7%, fight08 81.0%, fight09 98.4%, fight15 97.8%, fight16 83.8%, fight17 81.1%, fight18 1.2%, fight19-20 85.6%, fight24 81.3%, fight25 98.8%, fight26 97.5%, fight27 18.1% |
| 46 | Chimchar | 26 | 3.82 | 98.3% | fight05 90.0%, fight07 97.0%, fight08 96.8%, fight13 93.9%, fight18 47.3%, fight19-20 88.5%, fight24 97.7%, fight27 0.0% |
| 47 | Turtwig | 26 | 3.93 | 96.6% | fight05 90.8%, fight06 97.3%, fight07 98.9%, fight08 94.5%, fight09 97.7%, fight14 92.1%, fight16 98.5%, fight17 93.6%, fight18 23.7%, fight19-20 40.1%, fight26 94.4%, fight27 43.5% |
| 48 | Piplup | 26 | 6.52 | 90.2% | fight05 93.0%, fight07 98.9%, fight08 94.3%, fight13 95.1%, fight16 98.4%, fight17 98.4%, fight18 0.1%, fight19-20 67.1%, fight25 97.7%, fight27 0.0% |
| 49 | Piplup | 26 | 4.39 | 88.6% | fight02 96.2%, fight05 79.8%, fight06 96.3%, fight07 98.9%, fight08 96.3%, fight16 81.8%, fight17 95.2%, fight18 42.6%, fight19-20 81.6%, fight24 95.5%, fight25 98.6%, fight26 88.3%, fight27 1.3% |
| 50 | Chimchar | 26 | 7.10 | 93.0% | fight05 85.2%, fight08 94.6%, fight09 72.6%, fight11 97.5%, fight14 97.4%, fight16 89.3%, fight17 89.9%, fight18 7.1%, fight19-20 11.5%, fight24 97.7%, fight26 96.8%, fight27 0.1% |
| 51 | Chimchar | 26 | 8.06 | 91.0% | fight05 90.4%, fight06 94.8%, fight08 93.5%, fight09 68.7%, fight10 97.7%, fight11 98.4%, fight12 98.2%, fight14 96.3%, fight16 95.8%, fight17 93.1%, fight18 0.5%, fight19-20 14.4%, fight21 94.6%, fight22 96.7%, fight25 98.1%, fight26 93.1%, fight27 0.0% |
| 52 | Turtwig | 26 | 4.74 | 84.5% | fight02 98.8%, fight05 97.3%, fight13 94.9%, fight18 15.6%, fight19-20 92.3%, fight25 98.9%, fight26 97.9%, fight27 0.0% |
| 53 | Chimchar | 26 | 6.77 | 87.7% | fight02 98.3%, fight05 87.7%, fight06 98.6%, fight07 98.7%, fight08 83.1%, fight09 82.5%, fight10 97.5%, fight14 96.9%, fight17 96.1%, fight18 20.3%, fight19-20 19.4%, fight24 95.1%, fight26 96.8%, fight27 5.0% |
| 54 | Piplup | 26 | 6.72 | 62.9% | fight02 97.0%, fight05 96.1%, fight07 98.5%, fight08 97.4%, fight11 84.2%, fight12 97.9%, fight16 96.2%, fight17 88.7%, fight18 57.2%, fight19-20 69.1%, fight22 88.8%, fight24 87.9%, fight26 90.4%, fight27 0.0% |
| 55 | Turtwig | 26 | 4.04 | 78.3% | fight02 98.6%, fight05 93.8%, fight07 98.6%, fight08 93.4%, fight09 95.2%, fight10 98.7%, fight12 98.2%, fight14 96.6%, fight18 70.2%, fight19-20 93.7%, fight22 97.1%, fight24 94.9%, fight25 98.7%, fight26 96.7%, fight27 2.0% |
| 56 | Piplup | 26 | 5.55 | 90.2% | fight05 97.0%, fight07 97.3%, fight08 92.8%, fight09 97.0%, fight14 98.8%, fight16 97.7%, fight17 98.7%, fight18 8.7%, fight19-20 87.0%, fight21 96.9%, fight24 92.0%, fight25 97.3%, fight26 80.5%, fight27 1.2% |
| 57 | Chimchar | 26 | 4.42 | 90.8% | fight05 96.7%, fight08 96.5%, fight09 95.1%, fight10 98.1%, fight14 96.2%, fight16 98.1%, fight17 93.0%, fight18 73.7%, fight19-20 85.5%, fight22 98.5%, fight24 58.5%, fight26 76.9%, fight27 0.1% |
| 58 | Piplup | 26 | 9.83 | 79.6% | fight05 91.6%, fight06 98.4%, fight07 98.4%, fight08 89.9%, fight09 92.5%, fight10 93.4%, fight12 97.2%, fight14 97.6%, fight16 96.9%, fight17 97.4%, fight18 3.0%, fight19-20 0.2%, fight21 98.6%, fight24 89.4%, fight26 86.3%, fight27 0.0% |
| 59 | Piplup | 26 | 6.70 | 69.3% | fight02 98.9%, fight05 82.3%, fight07 97.0%, fight08 94.7%, fight10 97.8%, fight13 98.5%, fight16 98.3%, fight18 32.6%, fight19-20 49.4%, fight23 98.5%, fight24 84.3%, fight25 89.5%, fight26 92.4%, fight27 0.0% |
| 60 | Turtwig | 26 | 10.04 | 45.4% | fight02 97.8%, fight05 83.8%, fight06 90.1%, fight07 98.9%, fight08 81.9%, fight09 97.4%, fight12 93.0%, fight13 98.5%, fight14 98.8%, fight15 98.2%, fight16 97.1%, fight17 97.7%, fight18 0.4%, fight19-20 77.9%, fight21 92.8%, fight22 89.9%, fight24 86.8%, fight25 95.8%, fight26 98.0%, fight27 0.0% |
| 61 | Chimchar | 26 | 8.43 | 92.8% | fight02 97.6%, fight05 80.1%, fight06 94.2%, fight08 90.3%, fight09 79.2%, fight10 97.6%, fight12 98.6%, fight17 98.1%, fight18 1.3%, fight19-20 0.4%, fight24 91.3%, fight25 94.5%, fight26 96.1%, fight27 18.9% |
| 62 | Piplup | 26 | 7.29 | 85.2% | fight05 84.8%, fight06 97.8%, fight08 97.1%, fight09 84.0%, fight10 94.6%, fight12 98.8%, fight14 89.5%, fight18 17.0%, fight19-20 30.8%, fight24 94.4%, fight25 96.5%, fight26 92.1%, fight27 7.2% |
| 63 | Piplup | 26 | 5.04 | 98.4% | fight02 98.5%, fight05 84.9%, fight07 98.4%, fight08 97.1%, fight09 77.5%, fight10 96.8%, fight11 98.9%, fight14 87.8%, fight16 98.8%, fight17 97.1%, fight18 6.7%, fight19-20 67.7%, fight21 98.8%, fight24 96.8%, fight25 94.3%, fight27 10.6% |
| 64 | Chimchar | 26 | 8.55 | 90.9% | fight02 98.0%, fight05 93.8%, fight08 88.2%, fight09 72.1%, fight10 90.9%, fight11 98.6%, fight12 98.3%, fight14 85.6%, fight16 82.1%, fight17 74.8%, fight18 1.7%, fight19-20 10.6%, fight24 97.9%, fight26 97.7%, fight27 6.5% |
| 65 | Piplup | 26 | 12.04 | 59.6% | fight05 83.9%, fight06 98.4%, fight07 98.9%, fight08 92.7%, fight09 68.3%, fight10 97.2%, fight12 20.0%, fight14 95.1%, fight16 83.9%, fight17 78.3%, fight18 2.4%, fight19-20 11.3%, fight22 97.7%, fight24 98.1%, fight25 98.9%, fight26 88.2%, fight27 0.0% |
| 66 | Piplup | 26 | 6.06 | 93.3% | fight05 96.0%, fight07 98.1%, fight08 95.6%, fight09 85.3%, fight10 98.9%, fight13 96.6%, fight14 96.6%, fight16 97.9%, fight17 93.4%, fight18 0.4%, fight19-20 68.3%, fight22 95.4%, fight24 85.9%, fight26 92.0%, fight27 18.7% |
| 67 | Piplup | 26 | 8.86 | 53.8% | fight05 93.4%, fight07 98.7%, fight08 91.9%, fight09 76.5%, fight11 98.7%, fight13 98.7%, fight16 98.8%, fight17 97.6%, fight18 2.9%, fight19-20 76.4%, fight21 90.1%, fight22 97.4%, fight24 84.4%, fight25 98.4%, fight26 91.9%, fight27 0.0% |
| 68 | Chimchar | 26 | 6.42 | 96.6% | fight05 94.6%, fight08 89.2%, fight11 96.7%, fight14 97.4%, fight16 91.0%, fight17 89.2%, fight18 0.0%, fight19-20 1.1%, fight26 89.9%, fight27 0.7% |
| 69 | Turtwig | 26 | 8.06 | 83.3% | fight05 89.7%, fight08 86.0%, fight09 72.0%, fight11 93.7%, fight12 95.6%, fight17 86.6%, fight18 0.0%, fight19-20 92.0%, fight24 63.5%, fight26 97.7%, fight27 0.5% |
| 70 | Turtwig | 26 | 9.13 | 57.8% | fight05 93.8%, fight08 95.3%, fight09 98.3%, fight10 98.6%, fight13 96.9%, fight14 92.8%, fight16 98.7%, fight17 96.0%, fight18 0.0%, fight19-20 77.3%, fight21 94.2%, fight22 98.9%, fight24 88.2%, fight26 75.1%, fight27 0.0% |
| 71 | Turtwig | 26 | 9.33 | 76.0% | fight02 98.9%, fight05 84.7%, fight08 88.5%, fight09 71.4%, fight10 98.4%, fight11 96.7%, fight12 98.5%, fight13 97.9%, fight16 98.3%, fight17 93.4%, fight18 0.0%, fight19-20 38.2%, fight21 94.3%, fight23 98.5%, fight24 97.1%, fight26 88.4%, fight27 0.0% |
| 72 | Turtwig | 26 | 4.72 | 93.6% | fight05 91.6%, fight07 96.4%, fight08 93.6%, fight11 98.9%, fight18 10.8%, fight19-20 93.2%, fight24 97.0%, fight26 97.4%, fight27 0.0% |
| 73 | Chimchar | 26 | 11.64 | 72.9% | fight02 98.3%, fight05 87.5%, fight06 93.2%, fight07 98.8%, fight08 94.3%, fight09 89.0%, fight10 96.1%, fight11 92.1%, fight14 61.8%, fight16 96.0%, fight17 68.9%, fight18 0.0%, fight19-20 0.0%, fight26 88.3%, fight27 0.1% |
| 74 | Turtwig | 26 | 9.30 | 73.0% | fight02 98.4%, fight05 84.1%, fight08 96.4%, fight09 93.0%, fight11 94.0%, fight12 88.4%, fight13 98.1%, fight14 96.8%, fight17 85.5%, fight18 0.0%, fight19-20 66.7%, fight21 98.8%, fight24 74.7%, fight26 87.3%, fight27 0.0% |
| 75 | Chimchar | 26 | 9.68 | 91.6% | fight02 97.9%, fight05 91.9%, fight06 91.1%, fight07 98.9%, fight08 94.0%, fight09 84.2%, fight10 98.3%, fight11 63.6%, fight14 88.9%, fight16 81.6%, fight17 88.7%, fight18 0.0%, fight19-20 20.4%, fight22 92.3%, fight24 93.1%, fight25 90.7%, fight26 92.0%, fight27 6.1% |
| 76 | Turtwig | 26 | 13.63 | 37.8% | fight01 98.2%, fight05 92.3%, fight08 92.9%, fight11 87.1%, fight12 98.4%, fight14 97.1%, fight16 86.6%, fight17 89.1%, fight18 0.0%, fight19-20 27.1%, fight21 93.5%, fight22 82.6%, fight23 98.4%, fight24 95.0%, fight26 61.8%, fight27 0.0% |
| 77 | Turtwig | 26 | 7.45 | 61.8% | fight05 92.8%, fight09 97.1%, fight10 98.4%, fight12 94.8%, fight13 97.2%, fight16 90.7%, fight17 97.8%, fight18 0.5%, fight19-20 41.2%, fight22 85.9%, fight25 98.3%, fight26 95.2%, fight27 16.6% |
| 78 | Chimchar | 26 | 7.62 | 83.5% | fight02 96.9%, fight05 91.2%, fight08 97.3%, fight09 98.8%, fight16 95.9%, fight17 81.2%, fight18 0.0%, fight19-20 36.2%, fight25 95.7%, fight27 0.0% |
| 79 | Turtwig | 26 | 6.05 | 85.6% | fight02 98.6%, fight05 85.9%, fight06 97.3%, fight07 98.9%, fight08 92.6%, fight09 84.8%, fight11 92.9%, fight13 96.6%, fight15 96.7%, fight16 95.0%, fight17 97.2%, fight18 0.4%, fight19-20 67.8%, fight24 96.7%, fight26 96.4%, fight27 6.3% |
| 80 | Chimchar | 26 | 8.43 | 70.0% | fight05 92.8%, fight08 91.2%, fight09 85.8%, fight10 98.6%, fight12 98.5%, fight14 92.3%, fight16 98.8%, fight17 94.5%, fight18 0.0%, fight19-20 34.7%, fight24 80.6%, fight26 96.5%, fight27 0.5% |
| 81 | Piplup | 26 | 9.14 | 78.1% | fight02 98.5%, fight05 94.0%, fight06 97.6%, fight08 94.7%, fight09 88.5%, fight10 98.1%, fight11 98.8%, fight13 96.5%, fight16 92.2%, fight17 84.7%, fight18 0.0%, fight19-20 2.3%, fight24 91.2%, fight25 96.9%, fight26 95.9%, fight27 15.9% |
| 82 | Chimchar | 26 | 5.52 | 94.2% | fight05 95.3%, fight08 91.9%, fight09 98.1%, fight11 69.8%, fight14 89.1%, fight16 96.6%, fight17 90.1%, fight18 32.3%, fight19-20 0.8%, fight24 88.7%, fight26 95.7%, fight27 54.8% |
| 83 | Turtwig | 26 | 9.47 | 58.6% | fight05 96.4%, fight06 98.4%, fight07 98.3%, fight08 86.2%, fight10 96.6%, fight11 86.3%, fight12 98.0%, fight14 96.7%, fight17 91.3%, fight18 0.0%, fight19-20 22.6%, fight21 96.9%, fight24 93.4%, fight25 97.5%, fight26 94.8%, fight27 0.0% |
| 84 | Turtwig | 26 | 10.67 | 30.2% | fight02 98.9%, fight05 92.9%, fight06 98.9%, fight08 91.7%, fight09 94.7%, fight11 81.7%, fight14 94.2%, fight16 98.6%, fight17 83.4%, fight18 0.0%, fight19-20 67.5%, fight21 96.6%, fight22 89.5%, fight24 79.7%, fight25 98.3%, fight26 88.6%, fight27 0.0% |
| 85 | Piplup | 26 | 11.25 | 43.4% | fight05 88.0%, fight06 93.7%, fight08 95.5%, fight09 70.1%, fight12 93.2%, fight14 88.2%, fight16 84.2%, fight17 87.7%, fight18 5.0%, fight19-20 78.7%, fight21 97.3%, fight24 67.5%, fight25 98.9%, fight26 88.8%, fight27 0.0% |
| 86 | Piplup | 26 | 10.67 | 57.9% | fight05 74.9%, fight06 96.8%, fight07 98.7%, fight08 94.7%, fight09 88.7%, fight12 90.7%, fight13 96.6%, fight16 79.4%, fight17 82.1%, fight18 32.4%, fight19-20 0.3%, fight24 98.8%, fight26 53.4%, fight27 0.0% |
| 87 | Piplup | 26 | 9.57 | 59.1% | fight02 98.8%, fight05 95.3%, fight08 97.4%, fight09 52.2%, fight11 83.4%, fight12 97.6%, fight13 95.8%, fight14 98.3%, fight16 90.4%, fight17 93.6%, fight18 0.0%, fight19-20 43.8%, fight24 91.9%, fight26 95.7%, fight27 4.5% |
| 88 | Turtwig | 26 | 7.22 | 62.4% | fight05 90.1%, fight08 98.3%, fight09 95.2%, fight10 97.7%, fight11 98.7%, fight17 96.5%, fight18 1.8%, fight19-20 34.4%, fight26 95.3%, fight27 20.2% |
| 89 | Chimchar | 26 | 6.60 | 92.2% | fight05 94.6%, fight08 97.7%, fight11 94.2%, fight12 98.9%, fight13 98.9%, fight14 98.2%, fight16 92.4%, fight17 97.8%, fight18 0.0%, fight19-20 55.0%, fight26 95.9%, fight27 0.0% |
| 90 | Piplup | 26 | 3.74 | 94.1% | fight02 98.8%, fight05 87.9%, fight08 98.6%, fight17 95.5%, fight18 37.8%, fight24 98.1%, fight26 98.3%, fight27 0.3% |
| 91 | Chimchar | 26 | 6.61 | 83.3% | fight05 94.3%, fight08 89.8%, fight09 77.6%, fight12 98.6%, fight14 96.7%, fight16 86.7%, fight17 81.5%, fight18 62.6%, fight19-20 29.1%, fight21 93.1%, fight24 98.7%, fight26 72.2%, fight27 0.0% |
| 92 | Chimchar | 26 | 4.29 | 95.4% | fight05 95.9%, fight07 94.8%, fight08 96.7%, fight10 96.8%, fight14 90.1%, fight16 96.8%, fight17 92.0%, fight18 14.0%, fight19-20 40.6%, fight24 86.0%, fight26 96.0%, fight27 46.7% |
| 93 | Chimchar | 26 | 8.52 | 92.1% | fight02 98.9%, fight05 85.4%, fight07 97.9%, fight08 75.4%, fight09 63.0%, fight11 95.6%, fight12 98.6%, fight14 89.1%, fight16 95.7%, fight17 87.0%, fight18 0.0%, fight19-20 19.7%, fight26 97.6%, fight27 0.0% |
| 94 | Turtwig | 26 | 7.81 | 91.3% | fight05 82.6%, fight06 94.8%, fight07 98.1%, fight08 95.8%, fight09 95.1%, fight10 98.5%, fight11 81.2%, fight12 98.7%, fight14 97.0%, fight16 98.0%, fight17 98.1%, fight18 0.0%, fight19-20 58.8%, fight21 92.1%, fight22 93.2%, fight24 77.6%, fight26 81.0%, fight27 0.0% |
| 95 | Piplup | 26 | 5.52 | 96.7% | fight05 85.0%, fight08 95.1%, fight09 95.4%, fight10 96.0%, fight13 98.8%, fight14 95.0%, fight17 98.8%, fight18 45.4%, fight19-20 11.0%, fight21 97.5%, fight22 97.8%, fight23 97.5%, fight24 80.4%, fight25 93.5%, fight26 94.0%, fight27 0.5% |
| 96 | Piplup | 26 | 5.58 | 94.1% | fight05 94.2%, fight08 96.1%, fight12 97.7%, fight14 98.0%, fight16 80.8%, fight17 96.6%, fight18 42.0%, fight19-20 36.1%, fight22 98.9%, fight26 95.0%, fight27 0.0% |
| 97 | Turtwig | 26 | 6.08 | 79.7% | fight05 95.9%, fight07 98.4%, fight08 96.1%, fight09 89.2%, fight11 94.9%, fight13 98.6%, fight14 93.4%, fight16 90.4%, fight17 98.7%, fight18 9.9%, fight19-20 51.0%, fight24 98.4%, fight26 92.1%, fight27 0.0% |
| 98 | Piplup | 26 | 7.53 | 72.7% | fight02 97.9%, fight05 92.0%, fight07 98.2%, fight08 95.0%, fight09 98.2%, fight10 96.2%, fight11 84.7%, fight12 97.9%, fight14 93.3%, fight16 97.9%, fight18 18.6%, fight19-20 77.9%, fight22 55.2%, fight23 96.3%, fight24 95.4%, fight26 78.6%, fight27 0.1% |
| 99 | Chimchar | 26 | 7.63 | 89.3% | fight02 98.5%, fight05 93.3%, fight08 97.1%, fight09 98.7%, fight11 94.0%, fight12 98.7%, fight14 87.5%, fight17 96.2%, fight18 15.7%, fight19-20 0.2%, fight22 97.3%, fight27 0.0% |
| 100 | Chimchar | 26 | 3.97 | 94.1% | fight05 90.0%, fight07 98.7%, fight08 93.7%, fight09 93.7%, fight10 98.9%, fight14 98.5%, fight16 98.1%, fight17 96.6%, fight18 75.7%, fight19-20 59.8%, fight24 84.6%, fight25 97.4%, fight26 92.1%, fight27 3.9% |
