# All fights: box planner results (updated 2026-11-04 17:09)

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
| fight02 | Youngster Calvin (Route 102) | 100 | searched 79, trivial 21 | 100.0% / 98.0% | 100.0% | 98.0% | 100.0% | 100.0% | 0.02 | 88.0% | - | rookidee 1921, lillipup 42 | 0.5 |
| fight03 | Bug Catcher Rick (Route 102) | 100 | hard 52, searched 13, trivial 35 | 100.0% / 65.0% | 100.0% | 65.7% | 96.4% | 100.0% | 0.38 | 0.0% | - | sizzlipede 37053, pineco 787, grubbin 123 | 0.9 |
| fight04 | Youngster Allen (Route 102) | 100 | hard 7, searched 39, trivial 54 | 100.0% / 94.6% | 100.0% | 94.8% | 99.8% | 100.0% | 0.05 | 0.1% | - | psyduck 4212, skiddo 777, litleo 414 | 0.8 |
| fight05 | Lass Tiana (Route 102) | 100 | hard 70, searched 30 | 100.0% / 69.4% | 100.0% | 69.6% | 98.9% | 100.0% | 0.31 | 18.8% | - | spinda 30742, swirlix 746 | 2.0 |
| fight06 | Triathlete Mikey (Route 104 (South)) | 100 | hard 79, searched 8, trivial 13 | 100.0% / 25.0% | 100.0% | 25.0% | 74.2% | 96.9% | 1.04 | 0.0% | - | yanma 66443, clobbopus 27629, krabby 10251 | 2.2 |
| fight07 | Fisherman Darian (Route 104 (South)) | 100 | hard 63, searched 30, trivial 7 | 100.0% / 62.3% | 100.0% | 62.3% | 96.3% | 99.6% | 0.42 | 1.2% | - | magikarp 41808 | 1.6 |
| fight08 | Lady Cindy (Route 104 (South)) | 100 | hard 100 | 99.8% / 3.6% | 99.9% | 8.3% | 53.1% | 89.6% | 1.51 | 0.0% | - | jigglypuff 67991, phanpy 65212, minccino 17490 | 5.2 |
| fight09 | Team Aqua Grunt (Route 104 (South)) | 100 | hard 80, searched 11, trivial 9 | 96.2% / 21.7% | 97.5% | 27.3% | 41.4% | 75.1% | 1.74 | 0.0% | - | croagunk 76519, exeggcute 66210, carvanha 29649 | 4.1 |
| fight10 | Fisherman Elliot (Route 106) | 100 | hard 40, searched 48, trivial 12 | 100.0% / 73.1% | 100.0% | 75.2% | 98.0% | 99.9% | 0.27 | 0.0% | - | lombre 13365, arrokuda 10939, staryu 2696 | 3.7 |
| fight11 | Ruin Maniac Georgie (Route 106) | 100 | hard 57, searched 34, trivial 9 | 100.0% / 50.2% | 100.0% | 51.4% | 84.8% | 97.5% | 0.67 | 0.0% | - | munchlax 25363, mawile 21509, sandygast 18839, dwebble 1104 | 4.8 |
| fight12 | Tuber Chandler (Route 109) | 100 | hard 56, searched 41, trivial 3 | 100.0% / 48.8% | 100.0% | 55.8% | 91.7% | 99.2% | 0.53 | 0.0% | - | magby 26689, elekid 24725, smoochum 2011 | 4.5 |
| fight13 | Tuber Lola (Route 109) | 100 | hard 58, searched 40, trivial 2 | 100.0% / 52.6% | 100.0% | 55.8% | 99.3% | 100.0% | 0.45 | 0.0% | - | herdier 44838, fletchinder 89 | 3.2 |
| fight14 | Sailor Edmond (Route 109) | 100 | hard 68, searched 26, trivial 6 | 100.0% / 48.5% | 100.0% | 51.9% | 91.9% | 99.4% | 0.57 | 0.0% | - | palpitoad 32301, buizel 23428, wingull 1015 | 5.3 |
| fight15 | Fisherman Bill (Route 109) | 100 | hard 7, searched 7, trivial 86 | 100.0% / 95.4% | 100.0% | 95.6% | 99.4% | 100.0% | 0.05 | 9.4% | - | scatterbug 1801, blipbug 1227, wurmple 1172, weedle 625 | 0.8 |
| fight16 | Tuber Ricky (Route 109) | 100 | hard 97, searched 3 | 100.0% / 10.8% | 100.0% | 14.7% | 74.3% | 95.6% | 1.16 | 0.0% | - | luxio 67449, nidorino 41596, aipom 7164 | 7.7 |
| fight17 | Tuber Hailey (Route 109) | 100 | hard 95, searched 5 | 100.0% / 32.6% | 100.0% | 41.3% | 79.1% | 97.0% | 0.83 | 0.0% | - | flaaffy 39908, nidorina 36988, mienfoo 6024 | 6.1 |
| fight18 | Camper Gavi (Route 110 (South)) (optional) | 100 | hard 100 | 53.1% / 0.0% | 65.8% | 0.0% | 0.1% | 2.4% | 4.65 | 0.0% | - | eelektrik 143195, ponyta 101280, dustox 84050, sunflora 70446 | 19.9 |
| fight19-20 | Team Aqua Grunt 1 + Team Aqua Grunt 2 (Slateport Museum), gauntlet | 100 | hard 100 | 96.2% / 0.4% | 97.5% | 0.4% | 6.6% | 45.3% | 2.77 | 0.0% | - | frillish 78807, tirtouga 63683, whirlipede 62553, skrelp 35344 | 16.5 |
| fight21 | Battle Girl Laura (Dewford Gym) | 100 | hard 13, searched 33, trivial 54 | 100.0% / 80.2% | 100.0% | 91.2% | 99.8% | 100.0% | 0.09 | 18.8% | - | stufful 5962, mankey 2974, riolu 32 | 2.8 |
| fight22 | Sailor Brenden (Dewford Gym) | 100 | hard 28, searched 33, trivial 39 | 100.0% / 81.8% | 100.0% | 82.8% | 99.4% | 100.0% | 0.18 | 5.7% | - | heracross 17375, farfetchdgalar 448 | 2.7 |
| fight23 | Battle Girl Lilith (Dewford Gym) | 100 | hard 11, searched 43, trivial 46 | 100.0% / 90.7% | 100.0% | 91.4% | 99.8% | 100.0% | 0.09 | 2.3% | - | ledian 7311, mankey 1311, makuhita 116 | 4.3 |
| fight24 | Black Belt Cristian (Dewford Gym) | 100 | hard 72, searched 24, trivial 4 | 100.0% / 37.0% | 100.0% | 38.8% | 94.8% | 99.6% | 0.67 | 0.0% | - | gurdurr 53127, machoke 11048, meditite 2706 | 8.2 |
| fight25 | Black Belt Takao (Dewford Gym) | 100 | hard 79, searched 15, trivial 6 | 100.0% / 44.1% | 100.0% | 49.0% | 95.7% | 99.7% | 0.56 | 0.0% | - | mienfoo 30642, buneary 24463, breloom 554 | 7.1 |
| fight26 | Battle Girl Jocelyn (Dewford Gym) | 100 | hard 71, searched 29 | 100.0% / 36.0% | 100.0% | 50.8% | 90.8% | 98.7% | 0.60 | 0.0% | - | golett 23294, pignite 19279, hakamoo 9911, kecleon 6638 | 11.1 |
| fight27 | Leader Brawly (Dewford Gym) | 100 | hard 100 | 51.2% / 0.0% | 59.0% | 0.0% | 0.1% | 1.1% | 4.99 | 0.0% | - | hitmontop 112866, lopunny 97723, combusken 78602, scraggy 73767 | 27.9 |

Gauntlet fight19-20 (final plans, per box): battle reached / won / our mean deaths after it
- battle 1: 100.0% / 100.0% / 1.92; battle 2: 100.0% / 98.2% / 3.53
- battle 1: 100.0% / 100.0% / 0.91; battle 2: 100.0% / 100.0% / 2.04
- battle 1: 100.0% / 100.0% / 0.93; battle 2: 100.0% / 100.0% / 1.24
- battle 1: 100.0% / 100.0% / 1.35; battle 2: 100.0% / 96.8% / 3.04
- battle 1: 100.0% / 100.0% / 1.87; battle 2: 100.0% / 86.1% / 4.00
- battle 1: 100.0% / 100.0% / 1.62; battle 2: 100.0% / 98.4% / 3.66
- battle 1: 100.0% / 100.0% / 0.41; battle 2: 100.0% / 99.7% / 1.76
- battle 1: 100.0% / 100.0% / 1.40; battle 2: 100.0% / 95.1% / 3.00
- battle 1: 100.0% / 100.0% / 1.02; battle 2: 100.0% / 98.4% / 2.73
- battle 1: 100.0% / 100.0% / 0.94; battle 2: 100.0% / 99.9% / 2.12
- battle 1: 100.0% / 100.0% / 2.02; battle 2: 100.0% / 98.6% / 3.51
- battle 1: 100.0% / 100.0% / 0.98; battle 2: 100.0% / 100.0% / 2.63
- battle 1: 100.0% / 100.0% / 1.45; battle 2: 100.0% / 95.0% / 3.34
- battle 1: 100.0% / 100.0% / 0.98; battle 2: 100.0% / 99.6% / 2.37
- battle 1: 100.0% / 100.0% / 1.01; battle 2: 100.0% / 97.3% / 3.15
- battle 1: 100.0% / 100.0% / 1.61; battle 2: 100.0% / 95.8% / 3.36
- battle 1: 100.0% / 100.0% / 1.15; battle 2: 100.0% / 95.3% / 2.79
- battle 1: 100.0% / 100.0% / 1.25; battle 2: 100.0% / 95.4% / 3.24
- battle 1: 100.0% / 100.0% / 2.09; battle 2: 100.0% / 97.5% / 3.29
- battle 1: 100.0% / 100.0% / 1.00; battle 2: 100.0% / 99.8% / 2.20
- battle 1: 100.0% / 100.0% / 0.51; battle 2: 100.0% / 99.8% / 2.04
- battle 1: 100.0% / 100.0% / 1.33; battle 2: 100.0% / 94.5% / 3.29
- battle 1: 100.0% / 100.0% / 0.92; battle 2: 100.0% / 99.1% / 3.00
- battle 1: 100.0% / 100.0% / 1.06; battle 2: 100.0% / 89.7% / 3.52
- battle 1: 100.0% / 100.0% / 1.04; battle 2: 100.0% / 98.9% / 3.03
- battle 1: 100.0% / 100.0% / 0.97; battle 2: 100.0% / 98.8% / 3.10
- battle 1: 100.0% / 100.0% / 1.55; battle 2: 100.0% / 99.4% / 2.50
- battle 1: 100.0% / 100.0% / 0.60; battle 2: 100.0% / 97.2% / 2.48
- battle 1: 100.0% / 100.0% / 1.03; battle 2: 100.0% / 99.6% / 2.50
- battle 1: 100.0% / 100.0% / 0.89; battle 2: 100.0% / 97.5% / 3.17
- battle 1: 100.0% / 100.0% / 0.60; battle 2: 100.0% / 98.6% / 2.07
- battle 1: 100.0% / 100.0% / 1.23; battle 2: 100.0% / 99.9% / 2.53
- battle 1: 100.0% / 100.0% / 0.95; battle 2: 100.0% / 99.9% / 2.30
- battle 1: 100.0% / 100.0% / 1.35; battle 2: 100.0% / 91.6% / 3.37
- battle 1: 100.0% / 100.0% / 0.96; battle 2: 100.0% / 98.3% / 3.00
- battle 1: 100.0% / 100.0% / 0.69; battle 2: 100.0% / 99.7% / 2.77
- battle 1: 100.0% / 100.0% / 1.21; battle 2: 100.0% / 97.6% / 3.12
- battle 1: 100.0% / 100.0% / 0.87; battle 2: 100.0% / 98.2% / 2.21
- battle 1: 100.0% / 99.9% / 1.03; battle 2: 99.9% / 99.9% / 2.41
- battle 1: 100.0% / 100.0% / 1.04; battle 2: 100.0% / 98.5% / 2.38
- battle 1: 100.0% / 100.0% / 1.10; battle 2: 100.0% / 99.8% / 2.14
- battle 1: 100.0% / 100.0% / 0.94; battle 2: 100.0% / 98.3% / 2.38
- battle 1: 100.0% / 100.0% / 0.82; battle 2: 100.0% / 100.0% / 2.12
- battle 1: 100.0% / 100.0% / 0.31; battle 2: 100.0% / 100.0% / 1.67
- battle 1: 100.0% / 99.9% / 1.39; battle 2: 99.9% / 98.3% / 3.46
- battle 1: 100.0% / 100.0% / 0.76; battle 2: 100.0% / 99.2% / 2.61
- battle 1: 100.0% / 100.0% / 0.96; battle 2: 100.0% / 100.0% / 2.44
- battle 1: 100.0% / 100.0% / 0.96; battle 2: 100.0% / 99.9% / 1.83
- battle 1: 100.0% / 100.0% / 0.99; battle 2: 100.0% / 99.9% / 1.78
- battle 1: 100.0% / 100.0% / 1.77; battle 2: 100.0% / 77.4% / 4.11
- battle 1: 100.0% / 100.0% / 0.94; battle 2: 100.0% / 99.6% / 2.44
- battle 1: 100.0% / 100.0% / 0.81; battle 2: 100.0% / 99.8% / 2.52
- battle 1: 100.0% / 100.0% / 1.09; battle 2: 100.0% / 97.9% / 3.02
- battle 1: 100.0% / 100.0% / 1.11; battle 2: 100.0% / 98.6% / 1.59
- battle 1: 100.0% / 100.0% / 0.52; battle 2: 100.0% / 99.9% / 2.16
- battle 1: 100.0% / 100.0% / 0.56; battle 2: 100.0% / 100.0% / 2.10
- battle 1: 100.0% / 100.0% / 0.52; battle 2: 100.0% / 99.8% / 2.63
- battle 1: 100.0% / 100.0% / 1.01; battle 2: 100.0% / 98.8% / 2.95
- battle 1: 100.0% / 100.0% / 0.98; battle 2: 100.0% / 97.1% / 2.56
- battle 1: 100.0% / 100.0% / 0.98; battle 2: 100.0% / 99.4% / 2.58
- battle 1: 100.0% / 100.0% / 1.13; battle 2: 100.0% / 98.8% / 3.11
- battle 1: 100.0% / 100.0% / 1.10; battle 2: 100.0% / 93.5% / 3.25
- battle 1: 100.0% / 100.0% / 0.98; battle 2: 100.0% / 99.8% / 2.27
- battle 1: 100.0% / 100.0% / 2.02; battle 2: 100.0% / 71.5% / 4.48
- battle 1: 100.0% / 100.0% / 1.63; battle 2: 100.0% / 90.0% / 3.47
- battle 1: 100.0% / 100.0% / 1.14; battle 2: 100.0% / 98.0% / 3.45
- battle 1: 100.0% / 100.0% / 0.98; battle 2: 100.0% / 99.4% / 3.09
- battle 1: 100.0% / 100.0% / 0.73; battle 2: 100.0% / 99.7% / 2.42
- battle 1: 100.0% / 100.0% / 1.33; battle 2: 100.0% / 99.9% / 3.24
- battle 1: 100.0% / 100.0% / 0.98; battle 2: 100.0% / 99.0% / 2.74
- battle 1: 100.0% / 100.0% / 1.77; battle 2: 100.0% / 97.7% / 3.68
- battle 1: 100.0% / 100.0% / 0.82; battle 2: 100.0% / 100.0% / 1.98
- battle 1: 100.0% / 100.0% / 0.92; battle 2: 100.0% / 96.2% / 2.25
- battle 1: 100.0% / 100.0% / 0.58; battle 2: 100.0% / 100.0% / 2.16
- battle 1: 100.0% / 100.0% / 0.63; battle 2: 100.0% / 94.3% / 2.96
- battle 1: 100.0% / 100.0% / 1.50; battle 2: 100.0% / 92.7% / 3.54
- battle 1: 100.0% / 100.0% / 1.47; battle 2: 100.0% / 96.1% / 3.47
- battle 1: 100.0% / 100.0% / 0.91; battle 2: 100.0% / 98.8% / 2.06
- battle 1: 100.0% / 100.0% / 1.15; battle 2: 100.0% / 98.7% / 2.57
- battle 1: 100.0% / 100.0% / 1.36; battle 2: 100.0% / 98.6% / 2.95
- battle 1: 100.0% / 100.0% / 1.10; battle 2: 100.0% / 99.4% / 2.75
- battle 1: 100.0% / 100.0% / 1.94; battle 2: 100.0% / 93.7% / 3.76
- battle 1: 100.0% / 100.0% / 0.94; battle 2: 100.0% / 99.6% / 2.82
- battle 1: 100.0% / 100.0% / 1.11; battle 2: 100.0% / 95.8% / 3.14
- battle 1: 100.0% / 100.0% / 1.02; battle 2: 100.0% / 99.9% / 2.36
- battle 1: 100.0% / 100.0% / 1.13; battle 2: 100.0% / 95.1% / 3.51
- battle 1: 100.0% / 100.0% / 1.92; battle 2: 100.0% / 99.9% / 3.96
- battle 1: 100.0% / 100.0% / 1.03; battle 2: 100.0% / 99.7% / 2.86
- battle 1: 100.0% / 100.0% / 1.52; battle 2: 100.0% / 89.6% / 3.17
- battle 1: 100.0% / 100.0% / 0.85; battle 2: 100.0% / 100.0% / 1.94
- battle 1: 100.0% / 100.0% / 1.81; battle 2: 100.0% / 95.2% / 3.60
- battle 1: 100.0% / 100.0% / 1.26; battle 2: 100.0% / 99.4% / 2.97
- battle 1: 100.0% / 100.0% / 0.88; battle 2: 100.0% / 100.0% / 2.45
- battle 1: 100.0% / 100.0% / 0.97; battle 2: 100.0% / 99.8% / 2.35
- battle 1: 100.0% / 100.0% / 1.11; battle 2: 100.0% / 99.3% / 2.54
- battle 1: 100.0% / 100.0% / 1.08; battle 2: 100.0% / 98.8% / 2.87
- battle 1: 100.0% / 100.0% / 1.22; battle 2: 100.0% / 96.8% / 2.55
- battle 1: 100.0% / 100.0% / 1.02; battle 2: 100.0% / 99.1% / 2.59
- battle 1: 100.0% / 100.0% / 1.00; battle 2: 100.0% / 98.7% / 2.86
- battle 1: 100.0% / 100.0% / 0.69; battle 2: 100.0% / 99.8% / 2.24

## Per box (run)

Deaths per battle of each fight's final plan, summed over the planned fights. Each fight starts from the
run's full box (fights are independent; deaths do not carry over), so the sum is how many Pokémon the
run would lose in expectation if every fight were played from a full box.

| box | starter | fights planned | sum of deaths/battle | lowest final win | fights below 99% deathless |
|---:|---|---:|---:|---:|---|
| 1 | Turtwig | 26 | 25.80 | 44.4% | fight05 76.8%, fight06 17.4%, fight07 93.6%, fight08 2.0%, fight09 1.2%, fight10 42.3%, fight11 37.5%, fight12 3.3%, fight13 82.1%, fight14 19.6%, fight16 6.7%, fight17 70.9%, fight18 0.0%, fight19-20 0.0%, fight22 71.8%, fight24 20.7%, fight25 50.8%, fight26 88.3%, fight27 0.0% |
| 2 | Piplup | 26 | 14.80 | 55.6% | fight05 69.8%, fight06 95.6%, fight07 52.0%, fight08 31.1%, fight12 96.8%, fight13 94.9%, fight16 27.7%, fight17 75.2%, fight18 0.0%, fight19-20 0.0%, fight24 95.9%, fight26 28.0%, fight27 0.0% |
| 3 | Turtwig | 26 | 15.48 | 60.6% | fight02 97.4%, fight03 0.0%, fight04 70.5%, fight05 75.5%, fight07 75.0%, fight08 50.2%, fight13 95.0%, fight16 33.1%, fight17 35.5%, fight18 0.0%, fight19-20 0.0%, fight26 27.3%, fight27 0.0% |
| 4 | Piplup | 26 | 28.15 | 8.6% | fight02 98.0%, fight05 81.0%, fight06 0.0%, fight07 22.0%, fight08 1.8%, fight09 0.0%, fight10 70.4%, fight12 10.4%, fight13 60.5%, fight14 15.0%, fight16 26.1%, fight17 70.8%, fight18 0.0%, fight19-20 0.0%, fight21 64.1%, fight23 75.4%, fight24 1.9%, fight25 0.8%, fight26 54.8%, fight27 0.0% |
| 5 | Chimchar | 26 | 29.73 | 63.1% | fight02 98.0%, fight04 97.8%, fight05 63.9%, fight06 0.0%, fight07 89.8%, fight08 0.5%, fight09 0.0%, fight10 76.5%, fight11 6.7%, fight12 97.4%, fight14 0.0%, fight16 4.9%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight22 83.4%, fight24 2.3%, fight25 44.0%, fight26 57.8%, fight27 0.0% |
| 6 | Piplup | 26 | 30.08 | 56.6% | fight02 98.5%, fight03 0.0%, fight04 98.6%, fight05 52.6%, fight06 10.4%, fight07 67.1%, fight08 0.2%, fight09 0.0%, fight10 88.5%, fight11 80.7%, fight12 0.2%, fight13 36.6%, fight14 37.2%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight25 98.0%, fight26 3.4%, fight27 0.0% |
| 7 | Piplup | 26 | 18.12 | 74.7% | fight02 98.5%, fight05 41.5%, fight07 85.9%, fight08 11.3%, fight09 68.8%, fight10 97.5%, fight11 90.2%, fight13 70.1%, fight14 96.3%, fight16 74.7%, fight17 24.2%, fight18 0.1%, fight19-20 4.5%, fight22 97.7%, fight23 90.5%, fight24 9.8%, fight25 0.3%, fight26 25.5%, fight27 0.0% |
| 8 | Turtwig | 26 | 26.90 | 25.7% | fight01 98.0%, fight02 97.8%, fight03 65.0%, fight04 95.5%, fight05 74.6%, fight06 16.3%, fight07 67.6%, fight08 0.0%, fight09 0.0%, fight10 77.5%, fight11 0.0%, fight12 83.4%, fight13 92.9%, fight14 43.1%, fight16 0.9%, fight17 53.1%, fight18 0.0%, fight19-20 0.0%, fight21 93.1%, fight22 96.3%, fight23 98.0%, fight24 39.3%, fight25 1.0%, fight26 42.1%, fight27 0.0% |
| 9 | Turtwig | 26 | 24.25 | 49.2% | fight05 84.0%, fight06 88.3%, fight08 26.7%, fight09 0.0%, fight10 70.4%, fight11 63.7%, fight12 73.6%, fight13 18.5%, fight14 96.2%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 93.1%, fight23 94.7%, fight24 3.4%, fight25 0.7%, fight26 50.5%, fight27 0.0% |
| 10 | Turtwig | 26 | 28.06 | 31.4% | fight02 98.6%, fight05 52.4%, fight06 2.4%, fight07 81.8%, fight08 0.0%, fight09 0.0%, fight10 55.6%, fight11 68.3%, fight12 91.8%, fight13 9.9%, fight14 82.1%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 82.4%, fight24 16.2%, fight25 92.4%, fight26 28.8%, fight27 0.0% |
| 11 | Piplup | 26 | 21.11 | 77.3% | fight02 98.6%, fight05 83.6%, fight06 0.3%, fight07 47.6%, fight08 5.3%, fight09 0.0%, fight11 97.6%, fight12 31.3%, fight13 96.1%, fight14 98.7%, fight16 48.2%, fight17 57.3%, fight18 0.0%, fight19-20 0.0%, fight24 17.2%, fight25 68.8%, fight26 92.9%, fight27 0.0% |
| 12 | Piplup | 26 | 22.29 | 51.3% | fight02 97.3%, fight04 72.8%, fight05 46.5%, fight06 1.1%, fight07 8.1%, fight08 4.3%, fight10 98.7%, fight11 89.8%, fight12 1.7%, fight13 85.6%, fight14 98.4%, fight15 97.1%, fight16 57.4%, fight17 68.0%, fight18 0.0%, fight19-20 0.0%, fight21 94.7%, fight23 76.3%, fight24 4.3%, fight25 25.6%, fight26 72.8%, fight27 0.0% |
| 13 | Chimchar | 26 | 21.87 | 84.2% | fight03 72.5%, fight05 61.7%, fight06 0.0%, fight07 58.8%, fight08 0.0%, fight09 0.0%, fight10 92.3%, fight11 65.9%, fight12 98.7%, fight13 97.0%, fight14 95.6%, fight16 29.4%, fight17 77.8%, fight18 0.0%, fight19-20 0.0%, fight22 76.2%, fight24 13.7%, fight25 94.0%, fight26 90.3%, fight27 0.0% |
| 14 | Piplup | 26 | 27.83 | 48.9% | fight02 97.6%, fight05 44.7%, fight06 0.8%, fight07 3.8%, fight08 0.0%, fight09 20.9%, fight10 96.6%, fight11 98.7%, fight12 33.2%, fight13 91.5%, fight14 79.8%, fight16 1.7%, fight17 63.4%, fight18 0.0%, fight19-20 0.0%, fight21 92.9%, fight22 29.5%, fight23 98.1%, fight24 18.7%, fight25 0.7%, fight26 20.7%, fight27 0.0% |
| 15 | Turtwig | 26 | 35.08 | 6.4% | fight02 98.7%, fight03 23.6%, fight04 92.9%, fight05 54.9%, fight06 9.5%, fight07 74.2%, fight08 0.0%, fight09 0.2%, fight10 91.1%, fight11 1.7%, fight12 0.0%, fight13 0.1%, fight14 84.9%, fight15 55.5%, fight16 0.0%, fight17 0.2%, fight18 0.0%, fight19-20 0.0%, fight23 84.2%, fight24 5.0%, fight25 0.8%, fight26 75.0%, fight27 0.0% |
| 16 | Chimchar | 26 | 25.07 | 28.6% | fight02 98.0%, fight03 27.9%, fight04 96.0%, fight05 76.2%, fight07 82.9%, fight08 9.4%, fight09 58.4%, fight10 91.7%, fight11 33.7%, fight12 95.5%, fight13 14.4%, fight14 60.9%, fight16 1.4%, fight17 0.4%, fight18 0.0%, fight19-20 0.0%, fight22 41.1%, fight23 95.5%, fight24 4.0%, fight25 17.2%, fight26 8.2%, fight27 0.0% |
| 17 | Turtwig | 26 | 30.37 | 9.2% | fight02 98.8%, fight03 0.0%, fight05 74.9%, fight06 0.0%, fight07 92.5%, fight08 0.3%, fight09 0.0%, fight10 75.9%, fight11 38.9%, fight12 44.7%, fight13 6.7%, fight14 82.9%, fight16 4.6%, fight17 0.3%, fight18 0.0%, fight19-20 0.0%, fight22 68.7%, fight24 14.6%, fight25 27.7%, fight26 84.9%, fight27 0.0% |
| 18 | Piplup | 26 | 25.56 | 13.3% | fight02 98.7%, fight05 80.8%, fight06 8.6%, fight07 72.3%, fight08 0.4%, fight09 17.3%, fight10 51.9%, fight11 78.5%, fight12 1.2%, fight13 16.1%, fight14 0.1%, fight16 14.8%, fight17 62.1%, fight18 0.0%, fight19-20 0.0%, fight24 97.1%, fight25 62.0%, fight26 91.3%, fight27 0.0% |
| 19 | Turtwig | 26 | 23.07 | 27.2% | fight05 76.3%, fight06 3.1%, fight07 88.0%, fight08 0.3%, fight09 0.1%, fight11 6.0%, fight12 32.4%, fight16 5.8%, fight17 0.0%, fight18 0.0%, fight19-20 2.1%, fight21 94.6%, fight23 94.3%, fight24 16.8%, fight25 93.4%, fight26 38.1%, fight27 0.0% |
| 20 | Chimchar | 26 | 17.66 | 81.3% | fight02 90.3%, fight03 50.8%, fight05 75.0%, fight07 53.0%, fight08 1.0%, fight09 90.6%, fight10 94.0%, fight11 0.3%, fight12 98.9%, fight13 0.1%, fight14 97.7%, fight16 0.5%, fight17 26.4%, fight18 0.0%, fight19-20 0.0%, fight24 91.8%, fight25 80.9%, fight26 6.9%, fight27 0.0% |
| 21 | Piplup | 26 | 23.83 | 32.8% | fight02 98.2%, fight04 89.0%, fight05 44.3%, fight07 89.1%, fight08 9.7%, fight09 74.5%, fight10 92.3%, fight11 91.9%, fight12 1.2%, fight13 13.4%, fight14 8.4%, fight16 1.5%, fight17 22.7%, fight18 0.0%, fight19-20 0.7%, fight23 90.1%, fight24 4.6%, fight25 10.7%, fight26 25.0%, fight27 0.0% |
| 22 | Turtwig | 26 | 30.52 | 37.6% | fight03 0.7%, fight05 84.1%, fight06 20.5%, fight07 82.9%, fight08 2.6%, fight09 0.0%, fight10 97.4%, fight11 5.0%, fight12 0.1%, fight13 57.6%, fight14 84.5%, fight15 39.7%, fight16 4.6%, fight17 0.1%, fight18 0.0%, fight19-20 0.0%, fight21 97.9%, fight22 98.6%, fight23 87.3%, fight24 54.4%, fight25 0.0%, fight26 0.0%, fight27 0.0% |
| 23 | Chimchar | 26 | 25.05 | 84.2% | fight03 32.2%, fight05 72.7%, fight06 17.9%, fight07 85.4%, fight08 0.8%, fight09 0.0%, fight10 15.9%, fight11 11.8%, fight12 96.9%, fight13 15.4%, fight14 35.0%, fight16 0.6%, fight17 2.7%, fight18 0.0%, fight19-20 0.0%, fight21 92.9%, fight22 81.7%, fight23 95.2%, fight24 11.4%, fight25 0.5%, fight26 20.5%, fight27 0.0% |
| 24 | Chimchar | 26 | 24.60 | 56.1% | fight05 89.6%, fight06 33.1%, fight08 6.9%, fight09 3.3%, fight10 88.1%, fight11 20.0%, fight13 97.0%, fight14 0.1%, fight16 5.3%, fight17 3.1%, fight18 0.0%, fight19-20 0.0%, fight21 77.5%, fight22 85.6%, fight23 76.5%, fight24 39.2%, fight25 79.1%, fight26 3.7%, fight27 0.0% |
| 25 | Piplup | 26 | 24.68 | 39.3% | fight02 98.8%, fight05 61.3%, fight06 8.5%, fight07 91.2%, fight08 0.5%, fight09 0.7%, fight10 6.7%, fight12 0.2%, fight13 9.5%, fight14 0.9%, fight16 17.6%, fight17 65.9%, fight18 0.0%, fight19-20 0.0%, fight22 89.5%, fight25 59.6%, fight26 92.4%, fight27 0.0% |
| 26 | Chimchar | 26 | 29.72 | 62.1% | fight03 0.0%, fight05 64.2%, fight06 0.0%, fight07 21.7%, fight08 0.0%, fight09 0.0%, fight10 96.0%, fight11 51.7%, fight12 98.9%, fight13 23.1%, fight14 84.9%, fight16 3.5%, fight17 3.2%, fight18 0.0%, fight19-20 0.0%, fight21 81.1%, fight22 82.1%, fight23 94.6%, fight24 8.8%, fight25 0.0%, fight26 17.4%, fight27 0.0% |
| 27 | Piplup | 26 | 18.92 | 79.8% | fight02 98.4%, fight04 98.9%, fight05 40.7%, fight06 1.4%, fight07 29.3%, fight08 14.0%, fight09 93.9%, fight10 98.8%, fight12 21.7%, fight13 62.0%, fight14 65.8%, fight16 13.2%, fight17 75.5%, fight18 0.0%, fight19-20 0.0%, fight24 15.6%, fight25 71.1%, fight26 92.1%, fight27 0.0% |
| 28 | Turtwig | 26 | 27.35 | 46.5% | fight02 97.7%, fight03 0.0%, fight04 65.7%, fight05 72.1%, fight06 0.6%, fight07 94.0%, fight08 0.5%, fight09 0.0%, fight10 88.2%, fight11 3.3%, fight12 32.6%, fight14 18.0%, fight15 98.0%, fight16 9.0%, fight17 61.8%, fight18 0.0%, fight19-20 0.1%, fight21 93.0%, fight22 65.0%, fight23 95.2%, fight24 14.0%, fight25 36.7%, fight26 11.2%, fight27 0.0% |
| 29 | Turtwig | 26 | 25.69 | 19.8% | fight04 96.7%, fight05 76.8%, fight06 2.9%, fight07 93.6%, fight08 0.5%, fight09 0.0%, fight10 71.2%, fight11 0.2%, fight12 45.9%, fight13 0.0%, fight14 91.7%, fight16 17.3%, fight17 64.8%, fight18 0.0%, fight19-20 0.0%, fight24 93.2%, fight25 53.8%, fight26 1.6%, fight27 0.0% |
| 30 | Piplup | 26 | 33.90 | 12.7% | fight02 97.2%, fight03 75.1%, fight04 87.2%, fight05 69.8%, fight06 0.0%, fight07 7.4%, fight08 3.2%, fight09 0.0%, fight10 0.0%, fight11 96.9%, fight12 36.1%, fight13 35.7%, fight14 15.1%, fight15 9.4%, fight16 0.3%, fight17 0.4%, fight18 0.0%, fight19-20 0.1%, fight21 93.7%, fight22 80.4%, fight23 79.4%, fight24 19.8%, fight25 6.4%, fight26 75.0%, fight27 0.0% |
| 31 | Chimchar | 26 | 13.15 | 66.0% | fight04 72.5%, fight05 85.9%, fight08 74.9%, fight12 98.1%, fight13 93.9%, fight14 98.4%, fight16 32.5%, fight17 87.7%, fight18 0.0%, fight19-20 7.0%, fight24 95.4%, fight26 72.8%, fight27 0.2% |
| 32 | Turtwig | 26 | 23.14 | 87.5% | fight03 42.7%, fight05 59.0%, fight06 0.4%, fight07 89.7%, fight08 0.5%, fight09 72.8%, fight10 95.0%, fight11 8.3%, fight12 24.2%, fight13 1.5%, fight14 9.2%, fight16 24.7%, fight17 33.6%, fight18 0.0%, fight19-20 0.0%, fight22 79.0%, fight24 15.1%, fight25 71.9%, fight26 91.9%, fight27 0.0% |
| 33 | Piplup | 26 | 22.75 | 29.8% | fight05 83.0%, fight06 1.1%, fight07 23.0%, fight08 5.4%, fight09 0.0%, fight10 65.3%, fight12 2.5%, fight13 98.6%, fight14 27.8%, fight16 7.5%, fight17 62.8%, fight18 0.0%, fight19-20 0.0%, fight23 94.9%, fight24 98.5%, fight25 24.6%, fight26 0.5%, fight27 0.0% |
| 34 | Turtwig | 26 | 29.67 | 33.5% | fight02 98.7%, fight04 82.7%, fight05 33.8%, fight06 0.6%, fight07 89.0%, fight08 0.3%, fight09 0.0%, fight10 94.2%, fight11 27.2%, fight12 51.2%, fight13 9.5%, fight14 18.4%, fight16 0.0%, fight17 0.3%, fight18 0.0%, fight19-20 0.0%, fight24 16.4%, fight25 71.7%, fight26 88.8%, fight27 0.0% |
| 35 | Chimchar | 26 | 29.56 | 20.4% | fight03 47.1%, fight05 86.7%, fight06 1.2%, fight07 56.6%, fight08 0.0%, fight09 2.2%, fight10 7.9%, fight11 12.6%, fight12 96.6%, fight13 66.4%, fight14 0.0%, fight16 0.3%, fight17 74.4%, fight18 0.0%, fight19-20 0.0%, fight21 61.0%, fight22 89.1%, fight23 18.5%, fight24 12.5%, fight25 0.0%, fight26 40.8%, fight27 0.0% |
| 36 | Chimchar | 26 | 27.49 | 43.1% | fight02 98.7%, fight03 53.6%, fight04 89.7%, fight05 63.9%, fight06 1.6%, fight07 76.6%, fight08 0.3%, fight09 0.0%, fight10 94.6%, fight11 1.3%, fight12 97.3%, fight13 23.8%, fight14 82.8%, fight16 0.1%, fight17 71.4%, fight18 0.0%, fight19-20 0.7%, fight21 79.3%, fight22 90.3%, fight23 85.1%, fight24 2.4%, fight25 0.1%, fight26 20.5%, fight27 0.0% |
| 37 | Chimchar | 26 | 24.61 | 83.3% | fight02 98.4%, fight03 59.3%, fight05 80.4%, fight06 0.0%, fight07 71.5%, fight08 1.4%, fight09 0.0%, fight10 85.0%, fight11 8.3%, fight12 98.7%, fight13 83.1%, fight14 27.3%, fight16 1.1%, fight17 58.8%, fight18 0.0%, fight19-20 0.0%, fight23 77.3%, fight24 24.8%, fight25 74.5%, fight26 56.3%, fight27 0.0% |
| 38 | Piplup | 26 | 32.89 | 29.4% | fight03 57.4%, fight05 49.7%, fight06 0.6%, fight07 20.8%, fight08 0.0%, fight09 0.0%, fight10 1.3%, fight11 84.3%, fight12 0.0%, fight13 25.2%, fight14 0.0%, fight16 0.0%, fight17 1.3%, fight18 0.0%, fight19-20 0.0%, fight21 88.5%, fight23 92.1%, fight24 2.8%, fight25 67.1%, fight26 26.8%, fight27 0.0% |
| 39 | Piplup | 26 | 25.27 | 39.7% | fight03 23.3%, fight05 83.5%, fight06 17.0%, fight07 76.9%, fight08 1.3%, fight09 97.8%, fight10 85.8%, fight12 82.0%, fight13 47.2%, fight14 59.4%, fight16 0.4%, fight17 26.6%, fight18 0.0%, fight19-20 0.0%, fight21 89.8%, fight22 13.4%, fight23 92.8%, fight24 4.2%, fight25 3.0%, fight26 3.2%, fight27 0.0% |
| 40 | Chimchar | 26 | 19.01 | 93.6% | fight02 90.7%, fight03 0.0%, fight04 0.1%, fight05 55.0%, fight07 85.8%, fight08 9.8%, fight09 68.8%, fight10 98.0%, fight11 11.3%, fight12 97.5%, fight13 81.5%, fight14 44.5%, fight16 0.8%, fight17 92.8%, fight18 0.0%, fight19-20 0.0%, fight24 53.1%, fight25 65.0%, fight26 94.0%, fight27 0.0% |
| 41 | Turtwig | 26 | 28.66 | 4.2% | fight02 97.4%, fight03 91.5%, fight04 96.4%, fight05 73.4%, fight06 0.0%, fight07 93.5%, fight08 0.2%, fight09 0.0%, fight10 87.8%, fight11 7.1%, fight12 36.1%, fight13 6.0%, fight14 86.0%, fight15 48.5%, fight16 1.5%, fight17 71.6%, fight18 0.0%, fight19-20 0.0%, fight21 91.9%, fight22 48.1%, fight23 96.5%, fight24 4.2%, fight25 6.7%, fight26 61.5%, fight27 0.0% |
| 42 | Piplup | 26 | 27.40 | 27.4% | fight02 98.0%, fight03 62.4%, fight05 76.9%, fight06 0.0%, fight07 23.4%, fight08 0.7%, fight09 0.0%, fight10 15.0%, fight11 90.9%, fight12 64.6%, fight13 21.4%, fight14 0.8%, fight16 0.3%, fight17 58.3%, fight18 0.0%, fight19-20 0.0%, fight21 78.0%, fight22 92.0%, fight23 92.5%, fight24 8.0%, fight25 62.7%, fight26 26.7%, fight27 0.0% |
| 43 | Turtwig | 26 | 21.84 | 83.4% | fight02 97.7%, fight03 58.9%, fight04 97.2%, fight05 80.3%, fight06 17.5%, fight07 79.8%, fight08 4.2%, fight09 89.3%, fight10 80.1%, fight11 10.6%, fight12 96.1%, fight13 1.1%, fight14 12.5%, fight16 8.7%, fight17 89.4%, fight18 0.0%, fight19-20 0.0%, fight23 96.8%, fight24 51.6%, fight25 53.7%, fight26 7.7%, fight27 0.0% |
| 44 | Chimchar | 26 | 27.32 | 54.8% | fight02 97.8%, fight03 65.0%, fight04 97.4%, fight05 90.7%, fight06 0.7%, fight07 68.6%, fight08 1.4%, fight09 2.9%, fight10 96.9%, fight11 0.0%, fight12 83.4%, fight13 97.1%, fight14 89.5%, fight16 1.2%, fight17 0.0%, fight18 0.0%, fight19-20 0.3%, fight21 82.5%, fight22 96.3%, fight23 98.0%, fight24 0.0%, fight25 25.7%, fight26 50.7%, fight27 0.0% |
| 45 | Piplup | 26 | 24.69 | 82.4% | fight02 96.9%, fight03 92.5%, fight04 96.4%, fight05 71.8%, fight06 0.0%, fight07 68.8%, fight08 0.0%, fight09 0.0%, fight10 79.8%, fight12 21.3%, fight13 97.4%, fight14 92.8%, fight15 89.2%, fight16 3.7%, fight17 7.8%, fight18 0.0%, fight19-20 0.0%, fight22 86.4%, fight24 21.7%, fight25 88.5%, fight26 93.9%, fight27 0.0% |
| 46 | Chimchar | 26 | 13.56 | 94.2% | fight03 52.7%, fight05 41.3%, fight07 70.4%, fight08 74.9%, fight13 93.9%, fight14 95.1%, fight16 26.6%, fight17 67.2%, fight18 0.0%, fight19-20 7.3%, fight24 95.1%, fight26 64.0%, fight27 0.0% |
| 47 | Turtwig | 26 | 20.50 | 88.8% | fight05 87.1%, fight06 0.7%, fight07 55.7%, fight08 0.0%, fight09 1.9%, fight10 77.6%, fight11 9.7%, fight12 93.5%, fight14 24.1%, fight16 95.9%, fight17 72.1%, fight18 0.0%, fight19-20 0.0%, fight21 79.4%, fight23 96.0%, fight24 1.3%, fight25 65.5%, fight26 72.8%, fight27 0.0% |
| 48 | Piplup | 26 | 12.99 | 86.4% | fight03 60.5%, fight05 58.0%, fight07 80.9%, fight08 55.0%, fight13 95.1%, fight16 46.2%, fight17 64.4%, fight18 0.0%, fight19-20 0.0%, fight25 97.7%, fight26 72.6%, fight27 0.1% |
| 49 | Piplup | 26 | 15.46 | 53.4% | fight02 88.8%, fight03 91.9%, fight04 98.1%, fight05 48.7%, fight06 95.3%, fight07 52.4%, fight08 28.3%, fight12 98.8%, fight13 92.5%, fight14 98.2%, fight16 25.1%, fight17 57.5%, fight18 0.0%, fight19-20 0.0%, fight24 92.3%, fight25 98.8%, fight26 43.1%, fight27 0.0% |
| 50 | Chimchar | 26 | 28.33 | 34.1% | fight02 95.8%, fight05 80.9%, fight06 0.8%, fight07 29.9%, fight08 0.4%, fight09 0.0%, fight10 95.8%, fight11 12.6%, fight12 94.1%, fight13 0.4%, fight14 5.9%, fight16 0.1%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight22 98.2%, fight24 21.4%, fight25 62.8%, fight26 92.8%, fight27 0.0% |
| 51 | Chimchar | 26 | 25.02 | 73.7% | fight03 0.0%, fight05 73.5%, fight06 11.0%, fight07 86.9%, fight08 3.0%, fight09 0.2%, fight10 75.3%, fight11 4.2%, fight12 97.5%, fight13 67.7%, fight14 77.4%, fight16 1.7%, fight17 2.5%, fight18 0.0%, fight19-20 0.0%, fight21 83.5%, fight22 95.5%, fight23 85.3%, fight24 15.5%, fight25 40.9%, fight26 61.7%, fight27 0.0% |
| 52 | Turtwig | 26 | 15.14 | 71.4% | fight02 95.8%, fight03 92.7%, fight05 78.4%, fight07 62.4%, fight08 77.4%, fight12 17.3%, fight13 94.9%, fight14 93.0%, fight16 56.1%, fight17 70.1%, fight18 0.0%, fight19-20 4.7%, fight25 67.0%, fight26 48.1%, fight27 0.0% |
| 53 | Chimchar | 26 | 21.70 | 75.1% | fight02 98.8%, fight04 91.6%, fight05 74.5%, fight06 0.4%, fight07 62.0%, fight08 0.0%, fight09 0.0%, fight10 34.8%, fight11 11.8%, fight13 98.5%, fight14 84.7%, fight16 25.4%, fight17 74.9%, fight18 0.0%, fight19-20 0.0%, fight24 43.6%, fight25 71.0%, fight26 89.5%, fight27 0.0% |
| 54 | Piplup | 26 | 21.62 | 26.4% | fight02 94.0%, fight03 60.4%, fight05 86.5%, fight06 2.9%, fight07 71.8%, fight08 1.6%, fight09 98.2%, fight11 82.9%, fight12 31.5%, fight13 20.1%, fight14 94.0%, fight16 2.9%, fight17 33.6%, fight18 0.0%, fight19-20 0.0%, fight22 67.0%, fight24 8.7%, fight25 53.1%, fight26 75.2%, fight27 0.0% |
| 55 | Turtwig | 26 | 23.03 | 34.6% | fight02 98.6%, fight03 63.4%, fight05 82.6%, fight06 0.0%, fight07 85.4%, fight08 1.1%, fight09 0.0%, fight10 48.7%, fight11 5.7%, fight12 76.8%, fight13 85.3%, fight14 16.9%, fight16 94.9%, fight17 72.9%, fight18 0.0%, fight19-20 5.3%, fight22 97.7%, fight23 92.3%, fight24 94.9%, fight25 44.3%, fight26 48.2%, fight27 0.0% |
| 56 | Piplup | 26 | 24.34 | 28.3% | fight03 7.3%, fight05 86.4%, fight06 17.5%, fight07 81.9%, fight08 10.1%, fight09 0.1%, fight10 95.1%, fight12 45.4%, fight13 98.1%, fight14 97.5%, fight16 17.6%, fight17 56.1%, fight18 0.0%, fight19-20 0.6%, fight21 47.7%, fight22 17.6%, fight23 75.8%, fight24 45.5%, fight25 0.0%, fight26 61.5%, fight27 0.0% |
| 57 | Chimchar | 26 | 21.09 | 52.9% | fight03 63.9%, fight05 80.1%, fight06 5.8%, fight08 11.8%, fight09 75.1%, fight10 92.2%, fight11 70.6%, fight12 97.0%, fight13 24.7%, fight14 72.9%, fight16 10.4%, fight17 52.9%, fight18 0.0%, fight19-20 0.4%, fight22 98.5%, fight23 98.8%, fight24 58.5%, fight25 59.3%, fight26 2.0%, fight27 0.0% |
| 58 | Piplup | 26 | 26.04 | 53.3% | fight03 32.3%, fight05 87.1%, fight06 0.1%, fight07 62.4%, fight08 7.6%, fight09 0.6%, fight10 14.0%, fight12 32.5%, fight13 96.6%, fight14 12.6%, fight16 4.9%, fight17 66.0%, fight18 0.0%, fight19-20 0.0%, fight21 91.9%, fight22 96.1%, fight23 96.5%, fight24 9.1%, fight25 42.6%, fight26 35.7%, fight27 0.0% |
| 59 | Piplup | 26 | 18.79 | 32.9% | fight02 98.9%, fight05 72.0%, fight07 47.7%, fight08 12.8%, fight09 93.7%, fight10 97.2%, fight13 65.6%, fight14 11.4%, fight16 95.9%, fight17 62.6%, fight18 0.1%, fight19-20 0.0%, fight22 88.7%, fight23 83.7%, fight24 7.9%, fight25 0.8%, fight26 11.6%, fight27 0.0% |
| 60 | Turtwig | 26 | 33.27 | 0.5% | fight02 97.8%, fight03 6.1%, fight05 68.6%, fight06 0.0%, fight07 86.7%, fight08 0.2%, fight09 1.5%, fight10 98.7%, fight11 1.3%, fight12 0.0%, fight13 2.7%, fight14 94.5%, fight15 24.1%, fight16 18.6%, fight17 72.3%, fight18 0.0%, fight19-20 0.0%, fight21 55.0%, fight22 12.7%, fight23 48.1%, fight24 0.2%, fight25 33.3%, fight26 65.2%, fight27 0.0% |
| 61 | Chimchar | 26 | 23.92 | 63.9% | fight02 96.8%, fight04 90.4%, fight05 48.2%, fight06 0.8%, fight07 10.0%, fight08 0.0%, fight09 48.9%, fight10 95.0%, fight11 5.3%, fight12 98.0%, fight13 31.2%, fight14 84.3%, fight16 3.8%, fight17 67.9%, fight18 0.0%, fight19-20 0.0%, fight22 86.8%, fight24 21.7%, fight25 88.5%, fight26 94.6%, fight27 0.0% |
| 62 | Piplup | 26 | 26.58 | 70.2% | fight03 0.0%, fight04 96.7%, fight05 72.0%, fight06 0.0%, fight07 41.5%, fight08 0.0%, fight09 0.0%, fight10 20.3%, fight12 18.3%, fight13 58.7%, fight14 3.5%, fight16 2.0%, fight17 58.7%, fight18 0.0%, fight19-20 0.0%, fight22 5.7%, fight23 91.8%, fight24 91.7%, fight25 96.5%, fight26 40.3%, fight27 0.0% |
| 63 | Piplup | 26 | 24.88 | 63.8% | fight02 98.2%, fight04 81.6%, fight05 28.1%, fight06 1.2%, fight07 32.9%, fight08 0.3%, fight09 0.2%, fight10 78.8%, fight11 97.5%, fight12 10.2%, fight13 97.7%, fight14 0.5%, fight16 27.8%, fight17 75.4%, fight18 0.0%, fight19-20 0.0%, fight21 93.1%, fight22 80.8%, fight23 86.8%, fight24 8.8%, fight25 33.9%, fight26 34.2%, fight27 0.0% |
| 64 | Chimchar | 26 | 26.45 | 71.5% | fight02 98.3%, fight03 52.6%, fight04 92.9%, fight05 91.4%, fight06 0.8%, fight07 2.1%, fight08 0.0%, fight09 0.7%, fight10 8.6%, fight11 18.8%, fight12 84.7%, fight13 23.5%, fight14 1.9%, fight16 0.8%, fight17 0.6%, fight18 0.0%, fight19-20 0.0%, fight22 95.8%, fight24 66.1%, fight25 90.0%, fight26 93.0%, fight27 0.1% |
| 65 | Piplup | 26 | 30.27 | 9.3% | fight05 69.5%, fight06 0.0%, fight07 77.6%, fight08 0.6%, fight09 2.2%, fight10 91.1%, fight12 1.6%, fight13 66.7%, fight14 2.8%, fight16 0.4%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 84.5%, fight22 86.9%, fight23 95.4%, fight24 20.6%, fight25 81.3%, fight26 9.2%, fight27 0.0% |
| 66 | Piplup | 26 | 24.48 | 74.8% | fight03 53.8%, fight05 81.8%, fight06 0.0%, fight07 19.9%, fight08 1.1%, fight09 0.0%, fight10 85.0%, fight12 35.7%, fight13 58.0%, fight14 80.6%, fight16 0.5%, fight17 7.9%, fight18 0.0%, fight19-20 0.0%, fight22 61.4%, fight24 13.8%, fight25 40.0%, fight26 81.0%, fight27 0.0% |
| 67 | Piplup | 26 | 27.56 | 11.2% | fight03 7.1%, fight04 90.5%, fight05 89.3%, fight06 0.1%, fight07 72.2%, fight08 0.2%, fight09 0.0%, fight10 95.6%, fight11 43.8%, fight12 26.8%, fight13 97.0%, fight14 93.8%, fight16 33.1%, fight17 72.7%, fight18 0.0%, fight19-20 0.0%, fight21 35.7%, fight22 94.7%, fight23 95.6%, fight24 5.3%, fight25 73.8%, fight26 4.3%, fight27 0.0% |
| 68 | Chimchar | 26 | 19.98 | 91.9% | fight03 42.7%, fight05 92.6%, fight07 66.1%, fight08 11.0%, fight09 73.2%, fight10 97.4%, fight11 9.9%, fight13 5.5%, fight14 25.9%, fight16 0.5%, fight17 33.6%, fight18 0.0%, fight19-20 0.1%, fight24 87.3%, fight25 1.3%, fight26 30.7%, fight27 0.0% |
| 69 | Turtwig | 26 | 24.55 | 25.7% | fight02 98.4%, fight04 90.1%, fight05 56.6%, fight06 3.6%, fight07 92.5%, fight08 2.3%, fight09 0.0%, fight10 95.2%, fight11 43.0%, fight12 73.5%, fight13 97.4%, fight14 82.4%, fight16 4.2%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight24 15.6%, fight25 77.3%, fight26 92.7%, fight27 0.0% |
| 70 | Turtwig | 26 | 25.60 | 29.4% | fight04 49.8%, fight05 80.0%, fight06 65.7%, fight08 34.3%, fight09 2.2%, fight10 61.6%, fight11 91.8%, fight12 72.9%, fight13 64.7%, fight14 9.9%, fight16 33.3%, fight17 76.8%, fight18 0.0%, fight19-20 0.0%, fight21 62.2%, fight22 16.7%, fight23 88.7%, fight24 3.2%, fight25 46.7%, fight26 0.0%, fight27 0.0% |
| 71 | Turtwig | 26 | 32.48 | 19.1% | fight02 96.6%, fight03 41.2%, fight04 96.1%, fight05 54.2%, fight06 0.2%, fight07 91.7%, fight08 0.2%, fight09 0.0%, fight10 67.7%, fight11 1.2%, fight12 4.8%, fight13 7.8%, fight14 8.9%, fight16 9.2%, fight17 61.5%, fight18 0.0%, fight19-20 0.0%, fight21 93.0%, fight22 51.9%, fight23 96.1%, fight24 8.7%, fight25 0.9%, fight26 0.2%, fight27 0.0% |
| 72 | Turtwig | 26 | 13.75 | 76.5% | fight02 96.2%, fight05 71.1%, fight07 70.7%, fight08 51.1%, fight13 93.8%, fight16 21.5%, fight17 69.5%, fight18 0.0%, fight19-20 1.2%, fight24 93.7%, fight26 38.3%, fight27 0.0% |
| 73 | Chimchar | 26 | 28.88 | 25.5% | fight02 98.8%, fight03 16.0%, fight05 76.4%, fight06 3.6%, fight07 21.0%, fight08 1.0%, fight09 0.1%, fight10 14.0%, fight11 13.2%, fight14 1.3%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight22 80.3%, fight24 89.1%, fight25 43.6%, fight26 63.4%, fight27 0.0% |
| 74 | Turtwig | 26 | 27.91 | 68.2% | fight02 96.9%, fight04 98.3%, fight05 60.1%, fight06 0.2%, fight07 92.5%, fight08 1.2%, fight09 0.0%, fight10 57.8%, fight11 32.3%, fight12 86.0%, fight13 0.4%, fight14 8.8%, fight16 0.8%, fight17 0.0%, fight18 0.0%, fight19-20 0.3%, fight21 92.7%, fight23 97.5%, fight24 11.4%, fight25 8.7%, fight26 38.7%, fight27 0.0% |
| 75 | Chimchar | 26 | 31.36 | 76.5% | fight02 97.6%, fight03 60.5%, fight04 78.8%, fight05 60.7%, fight06 0.0%, fight07 21.5%, fight08 0.2%, fight09 0.0%, fight10 47.5%, fight11 12.2%, fight12 65.5%, fight13 16.5%, fight14 0.0%, fight16 0.0%, fight17 0.3%, fight18 0.0%, fight19-20 0.5%, fight21 92.9%, fight22 65.5%, fight23 98.2%, fight24 41.9%, fight25 1.1%, fight26 20.9%, fight27 0.0% |
| 76 | Turtwig | 26 | 34.06 | 1.7% | fight01 98.2%, fight03 50.0%, fight05 61.5%, fight06 9.2%, fight07 78.7%, fight08 0.6%, fight09 0.3%, fight10 90.1%, fight11 4.1%, fight12 0.0%, fight13 3.0%, fight14 82.3%, fight16 1.9%, fight17 12.0%, fight18 0.0%, fight19-20 0.0%, fight21 59.2%, fight22 13.1%, fight23 15.0%, fight24 0.0%, fight25 0.0%, fight26 53.8%, fight27 0.0% |
| 77 | Turtwig | 26 | 23.63 | 27.5% | fight03 42.7%, fight05 65.7%, fight06 36.8%, fight07 84.1%, fight08 4.4%, fight09 0.2%, fight10 98.4%, fight11 1.3%, fight12 12.5%, fight13 54.1%, fight14 93.2%, fight16 42.3%, fight17 67.0%, fight18 0.0%, fight19-20 0.0%, fight22 79.9%, fight25 56.8%, fight26 87.2%, fight27 0.0% |
| 78 | Chimchar | 26 | 16.20 | 47.9% | fight02 98.5%, fight03 62.5%, fight04 91.6%, fight05 47.2%, fight06 95.6%, fight07 34.0%, fight08 29.2%, fight09 98.8%, fight12 95.3%, fight13 92.6%, fight16 29.0%, fight17 64.0%, fight18 0.0%, fight19-20 0.0%, fight24 97.8%, fight25 82.8%, fight26 50.4%, fight27 0.1% |
| 79 | Turtwig | 26 | 24.66 | 69.5% | fight02 98.6%, fight03 3.7%, fight05 67.6%, fight06 0.0%, fight07 89.6%, fight08 0.7%, fight09 0.0%, fight10 73.9%, fight11 35.5%, fight12 36.7%, fight13 83.1%, fight14 4.2%, fight15 71.9%, fight16 25.9%, fight17 77.3%, fight18 0.0%, fight19-20 0.0%, fight22 90.2%, fight24 34.1%, fight25 65.0%, fight26 91.0%, fight27 0.0% |
| 80 | Chimchar | 26 | 23.92 | 48.3% | fight04 91.0%, fight05 92.3%, fight06 9.3%, fight07 78.2%, fight08 1.1%, fight09 0.0%, fight10 95.4%, fight11 20.1%, fight12 98.5%, fight13 9.5%, fight14 6.3%, fight16 0.0%, fight17 69.7%, fight18 0.0%, fight19-20 0.0%, fight24 13.6%, fight25 58.3%, fight26 84.3%, fight27 0.0% |
| 81 | Piplup | 26 | 25.04 | 73.1% | fight02 97.9%, fight05 75.4%, fight06 0.0%, fight07 21.3%, fight08 1.0%, fight09 0.0%, fight10 98.1%, fight11 98.8%, fight12 1.1%, fight13 60.7%, fight14 98.2%, fight16 0.3%, fight17 5.3%, fight18 0.0%, fight19-20 0.0%, fight22 80.1%, fight24 14.2%, fight25 61.1%, fight26 92.7%, fight27 0.0% |
| 82 | Chimchar | 26 | 25.06 | 87.8% | fight04 91.0%, fight05 81.9%, fight06 0.1%, fight07 1.2%, fight08 0.0%, fight09 0.4%, fight10 92.1%, fight11 17.2%, fight12 95.7%, fight13 81.1%, fight14 0.3%, fight16 1.5%, fight17 1.2%, fight18 0.0%, fight19-20 0.0%, fight24 13.9%, fight25 19.7%, fight26 88.7%, fight27 0.0% |
| 83 | Turtwig | 26 | 30.74 | 30.4% | fight03 7.3%, fight05 85.0%, fight06 0.0%, fight07 85.4%, fight08 2.0%, fight09 28.1%, fight10 91.3%, fight11 10.9%, fight12 0.0%, fight13 2.0%, fight14 82.9%, fight16 0.0%, fight17 1.1%, fight18 0.0%, fight19-20 0.0%, fight21 93.5%, fight22 52.8%, fight23 97.6%, fight24 11.2%, fight25 0.7%, fight26 22.6%, fight27 0.0% |
| 84 | Turtwig | 26 | 28.97 | 6.9% | fight02 98.9%, fight03 22.8%, fight05 85.7%, fight06 0.1%, fight07 84.6%, fight08 1.6%, fight09 0.0%, fight10 55.1%, fight11 4.1%, fight12 31.6%, fight13 98.3%, fight14 17.0%, fight16 1.9%, fight17 0.3%, fight18 0.0%, fight19-20 0.0%, fight21 82.4%, fight22 65.2%, fight23 93.2%, fight24 8.6%, fight25 58.4%, fight26 63.0%, fight27 0.0% |
| 85 | Piplup | 26 | 31.12 | 11.8% | fight05 85.6%, fight06 0.8%, fight07 15.9%, fight08 4.7%, fight09 1.3%, fight10 12.8%, fight11 96.6%, fight12 26.9%, fight13 58.5%, fight14 0.0%, fight16 0.3%, fight17 0.9%, fight18 0.0%, fight19-20 0.0%, fight21 77.1%, fight23 91.4%, fight24 6.6%, fight25 42.8%, fight26 2.4%, fight27 0.0% |
| 86 | Piplup | 26 | 33.19 | 11.7% | fight02 88.5%, fight03 87.2%, fight05 52.1%, fight06 0.0%, fight07 9.2%, fight08 0.4%, fight09 0.0%, fight10 1.3%, fight12 30.4%, fight13 70.9%, fight14 34.6%, fight16 0.2%, fight17 7.3%, fight18 0.0%, fight19-20 0.0%, fight21 88.0%, fight22 58.4%, fight23 75.6%, fight24 2.1%, fight25 71.0%, fight26 23.7%, fight27 0.0% |
| 87 | Piplup | 26 | 27.04 | 20.1% | fight02 90.9%, fight03 88.9%, fight05 76.3%, fight06 0.0%, fight07 20.4%, fight08 0.9%, fight09 0.0%, fight10 83.5%, fight11 82.3%, fight12 0.0%, fight13 45.7%, fight14 94.3%, fight16 4.1%, fight17 1.0%, fight18 0.0%, fight19-20 0.0%, fight22 90.3%, fight24 33.3%, fight25 58.3%, fight26 90.3%, fight27 0.0% |
| 88 | Turtwig | 26 | 22.28 | 48.5% | fight04 97.3%, fight05 84.7%, fight06 94.1%, fight08 16.0%, fight09 0.0%, fight10 76.4%, fight11 91.7%, fight12 13.9%, fight13 35.9%, fight14 13.7%, fight16 70.5%, fight17 56.4%, fight18 0.0%, fight19-20 0.0%, fight22 85.3%, fight25 84.5%, fight26 93.1%, fight27 0.0% |
| 89 | Chimchar | 26 | 17.66 | 89.6% | fight05 43.1%, fight08 11.7%, fight09 77.1%, fight11 7.3%, fight12 98.9%, fight13 22.4%, fight14 51.7%, fight16 0.9%, fight17 58.2%, fight18 0.0%, fight19-20 0.0%, fight24 98.8%, fight25 84.6%, fight26 89.8%, fight27 0.0% |
| 90 | Piplup | 26 | 12.77 | 85.9% | fight02 97.6%, fight03 81.0%, fight05 65.2%, fight07 75.0%, fight08 53.8%, fight13 94.2%, fight16 47.9%, fight17 73.3%, fight18 0.0%, fight19-20 3.1%, fight24 95.9%, fight26 92.4%, fight27 0.0% |
| 91 | Chimchar | 26 | 23.73 | 64.5% | fight03 50.7%, fight05 72.1%, fight06 21.5%, fight07 87.0%, fight08 1.1%, fight09 0.0%, fight10 98.8%, fight11 6.5%, fight12 98.6%, fight13 95.0%, fight14 80.9%, fight16 3.9%, fight17 5.1%, fight18 0.0%, fight19-20 0.0%, fight21 30.9%, fight23 94.1%, fight24 34.9%, fight25 95.9%, fight26 51.3%, fight27 0.0% |
| 92 | Chimchar | 26 | 22.95 | 68.4% | fight03 52.3%, fight05 87.3%, fight06 0.0%, fight07 31.6%, fight08 2.6%, fight09 17.3%, fight10 55.8%, fight11 27.5%, fight13 7.9%, fight14 0.0%, fight16 24.6%, fight17 75.7%, fight18 0.0%, fight19-20 0.0%, fight22 81.9%, fight24 13.3%, fight25 72.2%, fight26 91.3%, fight27 0.0% |
| 93 | Chimchar | 26 | 28.00 | 15.5% | fight02 88.0%, fight04 89.2%, fight05 60.6%, fight06 0.2%, fight07 28.6%, fight08 0.5%, fight09 0.7%, fight10 67.3%, fight11 12.0%, fight12 98.6%, fight13 32.3%, fight14 73.1%, fight16 2.8%, fight17 2.0%, fight18 0.0%, fight19-20 0.0%, fight21 98.7%, fight23 95.3%, fight24 90.7%, fight25 16.1%, fight26 43.1%, fight27 0.0% |
| 94 | Turtwig | 26 | 26.48 | 21.3% | fight02 95.0%, fight03 10.8%, fight05 69.3%, fight06 0.8%, fight07 27.6%, fight08 3.3%, fight09 89.8%, fight10 80.6%, fight11 5.4%, fight12 46.2%, fight13 97.6%, fight14 4.0%, fight15 98.3%, fight16 32.0%, fight17 80.5%, fight18 0.0%, fight19-20 0.0%, fight21 18.8%, fight22 10.7%, fight23 94.2%, fight24 5.3%, fight25 42.9%, fight26 0.0%, fight27 0.0% |
| 95 | Piplup | 26 | 22.17 | 90.5% | fight04 87.0%, fight05 18.8%, fight06 0.0%, fight07 31.8%, fight08 5.1%, fight09 78.5%, fight10 97.3%, fight12 2.8%, fight13 39.5%, fight14 78.2%, fight16 14.1%, fight17 74.0%, fight18 0.0%, fight19-20 0.0%, fight21 50.4%, fight22 69.3%, fight23 86.2%, fight24 9.7%, fight25 38.3%, fight26 75.2%, fight27 0.0% |
| 96 | Piplup | 26 | 18.32 | 76.2% | fight03 42.7%, fight05 92.4%, fight07 76.6%, fight08 12.5%, fight09 83.2%, fight11 95.8%, fight12 8.3%, fight13 94.6%, fight14 67.1%, fight16 2.8%, fight17 29.6%, fight18 0.0%, fight19-20 0.0%, fight22 98.9%, fight24 84.5%, fight25 16.5%, fight26 87.8%, fight27 0.0% |
| 97 | Turtwig | 26 | 30.07 | 40.4% | fight02 98.0%, fight03 32.3%, fight04 98.4%, fight05 54.4%, fight06 8.1%, fight07 90.0%, fight08 0.0%, fight09 0.0%, fight10 38.9%, fight11 61.3%, fight12 0.0%, fight13 3.2%, fight14 26.6%, fight16 0.2%, fight17 63.3%, fight18 0.0%, fight19-20 0.0%, fight22 65.0%, fight23 2.3%, fight24 90.2%, fight25 8.4%, fight26 4.1%, fight27 0.0% |
| 98 | Piplup | 26 | 27.83 | 24.1% | fight02 97.5%, fight03 77.5%, fight04 92.5%, fight05 61.0%, fight06 30.2%, fight07 50.3%, fight08 0.7%, fight09 0.0%, fight10 58.7%, fight11 82.6%, fight12 9.1%, fight13 93.2%, fight14 36.5%, fight15 29.0%, fight16 0.8%, fight17 90.2%, fight18 0.0%, fight19-20 0.0%, fight22 6.5%, fight23 6.6%, fight24 95.4%, fight25 22.2%, fight26 0.7%, fight27 0.0% |
| 99 | Chimchar | 26 | 22.02 | 93.1% | fight02 98.5%, fight03 50.8%, fight04 97.5%, fight05 62.0%, fight06 8.2%, fight07 13.9%, fight08 1.7%, fight09 0.0%, fight10 0.9%, fight11 6.6%, fight12 37.1%, fight13 92.2%, fight14 43.6%, fight16 3.9%, fight17 72.8%, fight18 0.0%, fight19-20 0.0%, fight22 96.1%, fight24 94.1%, fight25 82.6%, fight26 92.9%, fight27 0.0% |
| 100 | Chimchar | 26 | 19.24 | 61.6% | fight02 98.6%, fight05 80.6%, fight06 0.4%, fight07 29.9%, fight08 1.6%, fight09 92.3%, fight10 96.0%, fight11 18.9%, fight13 21.8%, fight14 78.5%, fight16 4.8%, fight17 65.8%, fight18 0.0%, fight19-20 0.7%, fight21 94.6%, fight23 95.0%, fight24 12.9%, fight25 50.7%, fight26 61.4%, fight27 0.0% |
