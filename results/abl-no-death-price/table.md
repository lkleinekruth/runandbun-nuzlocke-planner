# All fights: box planner results (updated 2026-11-05 06:45)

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
| fight02 | Youngster Calvin (Route 102) | 100 | hard 7, searched 73, trivial 20 | 100.0% / 95.0% | 100.0% | 95.0% | 100.0% | 100.0% | 0.05 | 55.6% | - | rookidee 4753, lillipup 267, poochyena 1 | 2.8 |
| fight03 | Bug Catcher Rick (Route 102) | 100 | hard 53, searched 14, trivial 33 | 100.0% / 64.4% | 100.0% | 64.4% | 96.3% | 99.9% | 0.39 | 0.0% | - | sizzlipede 37963, pineco 1110, grubbin 325 | 4.6 |
| fight04 | Youngster Allen (Route 102) | 100 | hard 34, searched 55, trivial 11 | 100.0% / 79.6% | 100.0% | 79.6% | 98.2% | 100.0% | 0.22 | 1.1% | - | psyduck 15007, litleo 5357, skiddo 1820 | 7.3 |
| fight05 | Lass Tiana (Route 102) | 100 | hard 90, searched 10 | 100.0% / 49.2% | 100.0% | 49.2% | 93.2% | 99.6% | 0.58 | 6.1% | - | spinda 50991, swirlix 7041 | 12.6 |
| fight06 | Triathlete Mikey (Route 104 (South)) | 100 | hard 81, searched 7, trivial 12 | 100.0% / 23.1% | 100.0% | 23.1% | 52.0% | 82.6% | 1.44 | 0.0% | - | yanma 70143, clobbopus 39432, krabby 34260 | 11.6 |
| fight07 | Fisherman Darian (Route 104 (South)) | 100 | hard 87, searched 8, trivial 5 | 100.0% / 46.5% | 100.0% | 46.5% | 86.4% | 98.1% | 0.69 | 0.2% | - | magikarp 69113 | 7.6 |
| fight08 | Lady Cindy (Route 104 (South)) | 100 | hard 99, searched 1 | 99.8% / 3.7% | 99.9% | 4.8% | 34.1% | 78.0% | 1.88 | 0.0% | - | jigglypuff 84474, phanpy 70637, minccino 32315 | 18.6 |
| fight09 | Team Aqua Grunt (Route 104 (South)) | 100 | hard 86, searched 5, trivial 9 | 96.6% / 17.9% | 99.7% | 17.3% | 43.3% | 75.4% | 1.70 | 0.0% | - | exeggcute 72158, croagunk 66331, carvanha 31118 | 13.4 |
| fight10 | Fisherman Elliot (Route 106) | 100 | hard 66, searched 24, trivial 10 | 100.0% / 55.1% | 100.0% | 55.1% | 92.2% | 98.8% | 0.54 | 0.0% | - | lombre 30572, arrokuda 16412, staryu 6916 | 11.5 |
| fight11 | Ruin Maniac Georgie (Route 106) | 100 | hard 79, searched 15, trivial 6 | 100.0% / 37.6% | 100.0% | 37.6% | 64.5% | 87.9% | 1.13 | 0.0% | - | munchlax 43656, mawile 31438, sandygast 30773, dwebble 6661 | 18.5 |
| fight12 | Tuber Chandler (Route 109) | 100 | hard 82, searched 15, trivial 3 | 100.0% / 27.3% | 100.0% | 27.3% | 72.5% | 95.4% | 1.05 | 0.0% | - | magby 46650, elekid 45045, smoochum 13402 | 13.5 |
| fight13 | Tuber Lola (Route 109) | 100 | hard 76, searched 24 | 100.0% / 34.8% | 100.0% | 34.8% | 86.8% | 98.9% | 0.80 | 0.0% | - | herdier 70179, fletchinder 9329 | 9.4 |
| fight14 | Sailor Edmond (Route 109) | 100 | hard 82, searched 18 | 100.0% / 32.4% | 100.0% | 32.4% | 78.7% | 96.8% | 0.92 | 0.0% | - | palpitoad 44754, buizel 42099, wingull 5522 | 15.5 |
| fight15 | Fisherman Bill (Route 109) | 100 | hard 12, searched 8, trivial 80 | 100.0% / 92.4% | 100.0% | 92.4% | 98.1% | 99.8% | 0.10 | 0.7% | - | scatterbug 3133, wurmple 3119, blipbug 1601, weedle 1479 | 3.1 |
| fight16 | Tuber Ricky (Route 109) | 100 | hard 100 | 100.0% / 7.2% | 100.0% | 7.5% | 50.2% | 87.0% | 1.57 | 0.0% | - | luxio 84329, nidorino 51514, aipom 20664 | 22.6 |
| fight17 | Tuber Hailey (Route 109) | 100 | hard 100 | 100.0% / 23.5% | 100.0% | 23.4% | 53.9% | 87.1% | 1.37 | 0.0% | - | flaaffy 60514, nidorina 51582, mienfoo 24973 | 18.0 |
| fight18 | Camper Gavi (Route 110 (South)) (optional) | 100 | hard 100 | 53.3% / 0.0% | 92.0% | 0.6% | 4.3% | 17.4% | 3.70 | 0.0% | - | eelektrik 130208, sunflora 74988, dustox 69226, ponyta 57178 | 42.4 |
| fight19-20 | Team Aqua Grunt 1 + Team Aqua Grunt 2 (Slateport Museum), gauntlet | 100 | hard 100 | 96.8% / 0.3% | 99.3% | 1.5% | 8.1% | 35.3% | 2.87 | 0.0% | - | whirlipede 78429, frillish 78022, skrelp 46017, tirtouga 43523 | 40.6 |
| fight21 | Battle Girl Laura (Dewford Gym) | 100 | hard 46, searched 7, trivial 47 | 100.0% / 73.3% | 100.0% | 73.3% | 94.0% | 99.6% | 0.33 | 0.0% | - | stufful 16232, mankey 12857, riolu 4097 | 8.0 |
| fight22 | Sailor Brenden (Dewford Gym) | 100 | hard 50, searched 20, trivial 30 | 100.0% / 73.7% | 100.0% | 73.7% | 97.8% | 99.7% | 0.29 | 0.0% | - | heracross 27199, farfetchdgalar 1587 | 5.1 |
| fight23 | Battle Girl Lilith (Dewford Gym) | 100 | hard 29, searched 27, trivial 44 | 100.0% / 79.6% | 100.0% | 79.6% | 97.8% | 99.8% | 0.23 | 0.0% | - | ledian 17457, mankey 5444, makuhita 89 | 10.8 |
| fight24 | Black Belt Cristian (Dewford Gym) | 100 | hard 74, searched 22, trivial 4 | 100.0% / 32.6% | 100.0% | 32.6% | 78.4% | 97.6% | 0.92 | 0.0% | - | gurdurr 59563, machoke 21180, meditite 10953 | 21.5 |
| fight25 | Black Belt Takao (Dewford Gym) | 100 | hard 90, searched 10 | 100.0% / 32.1% | 100.0% | 32.1% | 73.6% | 95.7% | 0.99 | 0.0% | - | mienfoo 55773, buneary 39186, breloom 4043 | 18.6 |
| fight26 | Battle Girl Jocelyn (Dewford Gym) | 100 | hard 76, searched 24 | 100.0% / 31.1% | 100.0% | 31.1% | 66.9% | 92.1% | 1.11 | 0.0% | - | pignite 39791, golett 32401, hakamoo 21247, kecleon 16422 | 26.8 |
| fight27 | Leader Brawly (Dewford Gym) | 100 | hard 100 | 52.8% / 0.0% | 86.5% | 0.0% | 0.5% | 5.0% | 4.14 | 0.0% | - | hitmontop 102668, lopunny 93375, scraggy 77176, combusken 70647 | 63.4 |

Gauntlet fight19-20 (final plans, per box): battle reached / won / our mean deaths after it
- battle 1: 100.0% / 100.0% / 1.04; battle 2: 100.0% / 99.1% / 2.98
- battle 1: 100.0% / 100.0% / 0.91; battle 2: 100.0% / 100.0% / 2.49
- battle 1: 100.0% / 100.0% / 0.94; battle 2: 100.0% / 99.9% / 2.27
- battle 1: 100.0% / 100.0% / 1.06; battle 2: 100.0% / 99.5% / 2.85
- battle 1: 100.0% / 99.7% / 1.14; battle 2: 99.7% / 98.6% / 3.53
- battle 1: 100.0% / 99.9% / 0.83; battle 2: 99.9% / 96.6% / 2.76
- battle 1: 100.0% / 100.0% / 0.41; battle 2: 100.0% / 99.7% / 1.82
- battle 1: 100.0% / 100.0% / 1.07; battle 2: 100.0% / 99.5% / 3.83
- battle 1: 100.0% / 100.0% / 0.68; battle 2: 100.0% / 99.6% / 3.47
- battle 1: 100.0% / 100.0% / 1.97; battle 2: 100.0% / 100.0% / 3.10
- battle 1: 100.0% / 100.0% / 0.97; battle 2: 100.0% / 100.0% / 1.88
- battle 1: 100.0% / 100.0% / 0.95; battle 2: 100.0% / 99.6% / 3.46
- battle 1: 100.0% / 100.0% / 1.17; battle 2: 100.0% / 99.7% / 3.31
- battle 1: 100.0% / 99.8% / 0.10; battle 2: 99.8% / 99.8% / 1.84
- battle 1: 100.0% / 100.0% / 0.26; battle 2: 100.0% / 99.9% / 1.90
- battle 1: 100.0% / 100.0% / 1.67; battle 2: 100.0% / 99.8% / 2.93
- battle 1: 100.0% / 100.0% / 0.53; battle 2: 100.0% / 99.5% / 2.68
- battle 1: 100.0% / 100.0% / 0.48; battle 2: 100.0% / 99.4% / 2.94
- battle 1: 100.0% / 99.9% / 0.28; battle 2: 99.9% / 99.6% / 2.84
- battle 1: 100.0% / 100.0% / 0.05; battle 2: 100.0% / 100.0% / 1.05
- battle 1: 100.0% / 100.0% / 0.51; battle 2: 100.0% / 99.7% / 2.29
- battle 1: 100.0% / 100.0% / 1.13; battle 2: 100.0% / 99.8% / 2.96
- battle 1: 100.0% / 100.0% / 1.06; battle 2: 100.0% / 98.6% / 3.07
- battle 1: 100.0% / 100.0% / 1.13; battle 2: 100.0% / 97.6% / 3.39
- battle 1: 100.0% / 100.0% / 1.04; battle 2: 100.0% / 99.7% / 2.55
- battle 1: 100.0% / 100.0% / 1.01; battle 2: 100.0% / 99.7% / 3.04
- battle 1: 100.0% / 100.0% / 1.48; battle 2: 100.0% / 99.9% / 3.44
- battle 1: 100.0% / 100.0% / 1.08; battle 2: 100.0% / 99.8% / 3.08
- battle 1: 100.0% / 100.0% / 0.72; battle 2: 100.0% / 100.0% / 3.06
- battle 1: 100.0% / 100.0% / 1.16; battle 2: 100.0% / 99.3% / 3.46
- battle 1: 100.0% / 100.0% / 0.73; battle 2: 100.0% / 99.7% / 1.15
- battle 1: 100.0% / 100.0% / 1.40; battle 2: 100.0% / 99.9% / 2.60
- battle 1: 100.0% / 100.0% / 0.95; battle 2: 100.0% / 100.0% / 2.91
- battle 1: 100.0% / 100.0% / 0.48; battle 2: 100.0% / 99.5% / 3.06
- battle 1: 100.0% / 100.0% / 1.34; battle 2: 100.0% / 98.8% / 3.08
- battle 1: 100.0% / 100.0% / 0.81; battle 2: 100.0% / 99.9% / 2.83
- battle 1: 100.0% / 100.0% / 1.18; battle 2: 100.0% / 99.4% / 3.29
- battle 1: 100.0% / 100.0% / 0.85; battle 2: 100.0% / 99.8% / 3.10
- battle 1: 100.0% / 99.9% / 1.02; battle 2: 99.9% / 99.4% / 3.61
- battle 1: 100.0% / 100.0% / 1.05; battle 2: 100.0% / 99.7% / 2.90
- battle 1: 100.0% / 100.0% / 1.43; battle 2: 100.0% / 100.0% / 3.06
- battle 1: 100.0% / 100.0% / 1.42; battle 2: 100.0% / 100.0% / 3.47
- battle 1: 100.0% / 100.0% / 1.10; battle 2: 100.0% / 100.0% / 2.88
- battle 1: 100.0% / 100.0% / 0.20; battle 2: 100.0% / 100.0% / 1.94
- battle 1: 100.0% / 100.0% / 1.28; battle 2: 100.0% / 99.4% / 3.19
- battle 1: 100.0% / 100.0% / 1.30; battle 2: 100.0% / 99.8% / 2.39
- battle 1: 100.0% / 100.0% / 0.94; battle 2: 100.0% / 99.9% / 2.95
- battle 1: 100.0% / 100.0% / 1.01; battle 2: 100.0% / 99.6% / 3.02
- battle 1: 100.0% / 100.0% / 0.73; battle 2: 100.0% / 99.9% / 2.40
- battle 1: 100.0% / 99.0% / 0.64; battle 2: 99.0% / 93.5% / 2.76
- battle 1: 100.0% / 100.0% / 0.16; battle 2: 100.0% / 99.5% / 1.65
- battle 1: 100.0% / 100.0% / 1.10; battle 2: 100.0% / 99.6% / 2.99
- battle 1: 100.0% / 99.8% / 1.05; battle 2: 99.8% / 99.1% / 3.73
- battle 1: 100.0% / 100.0% / 1.60; battle 2: 100.0% / 98.9% / 2.49
- battle 1: 100.0% / 100.0% / 0.90; battle 2: 100.0% / 98.8% / 2.57
- battle 1: 100.0% / 100.0% / 0.33; battle 2: 100.0% / 99.9% / 2.16
- battle 1: 100.0% / 100.0% / 0.46; battle 2: 100.0% / 100.0% / 2.57
- battle 1: 100.0% / 100.0% / 0.78; battle 2: 100.0% / 99.3% / 2.78
- battle 1: 100.0% / 100.0% / 0.19; battle 2: 100.0% / 99.5% / 2.32
- battle 1: 100.0% / 100.0% / 0.46; battle 2: 100.0% / 100.0% / 2.58
- battle 1: 100.0% / 100.0% / 1.87; battle 2: 100.0% / 98.9% / 3.98
- battle 1: 100.0% / 100.0% / 0.88; battle 2: 100.0% / 99.2% / 2.77
- battle 1: 100.0% / 100.0% / 1.03; battle 2: 100.0% / 99.9% / 2.76
- battle 1: 100.0% / 99.9% / 2.02; battle 2: 99.9% / 96.0% / 4.21
- battle 1: 100.0% / 100.0% / 1.38; battle 2: 100.0% / 99.1% / 3.52
- battle 1: 100.0% / 100.0% / 1.08; battle 2: 100.0% / 98.0% / 3.20
- battle 1: 100.0% / 100.0% / 0.98; battle 2: 100.0% / 99.9% / 2.63
- battle 1: 100.0% / 100.0% / 1.06; battle 2: 100.0% / 100.0% / 2.94
- battle 1: 100.0% / 100.0% / 1.19; battle 2: 100.0% / 100.0% / 3.44
- battle 1: 100.0% / 100.0% / 0.91; battle 2: 100.0% / 100.0% / 3.29
- battle 1: 100.0% / 100.0% / 1.08; battle 2: 100.0% / 99.7% / 3.92
- battle 1: 100.0% / 100.0% / 0.79; battle 2: 100.0% / 99.9% / 2.30
- battle 1: 100.0% / 100.0% / 0.91; battle 2: 100.0% / 99.4% / 3.53
- battle 1: 100.0% / 100.0% / 0.16; battle 2: 100.0% / 99.6% / 2.17
- battle 1: 100.0% / 100.0% / 0.18; battle 2: 100.0% / 99.3% / 1.64
- battle 1: 100.0% / 99.9% / 1.06; battle 2: 99.9% / 98.1% / 3.11
- battle 1: 100.0% / 100.0% / 0.14; battle 2: 100.0% / 99.8% / 2.56
- battle 1: 100.0% / 100.0% / 0.42; battle 2: 100.0% / 99.8% / 2.16
- battle 1: 100.0% / 100.0% / 0.08; battle 2: 100.0% / 98.9% / 1.44
- battle 1: 100.0% / 99.9% / 1.80; battle 2: 99.9% / 97.0% / 3.76
- battle 1: 100.0% / 100.0% / 0.58; battle 2: 100.0% / 99.9% / 3.40
- battle 1: 100.0% / 100.0% / 1.91; battle 2: 100.0% / 98.1% / 4.08
- battle 1: 100.0% / 100.0% / 1.02; battle 2: 100.0% / 99.8% / 2.79
- battle 1: 100.0% / 100.0% / 1.21; battle 2: 100.0% / 98.5% / 3.38
- battle 1: 100.0% / 100.0% / 1.13; battle 2: 100.0% / 99.2% / 3.07
- battle 1: 100.0% / 99.9% / 1.05; battle 2: 99.9% / 96.7% / 3.63
- battle 1: 100.0% / 100.0% / 1.38; battle 2: 100.0% / 98.1% / 2.95
- battle 1: 100.0% / 100.0% / 1.02; battle 2: 100.0% / 100.0% / 2.96
- battle 1: 100.0% / 99.9% / 1.62; battle 2: 99.9% / 95.8% / 3.85
- battle 1: 100.0% / 100.0% / 0.76; battle 2: 100.0% / 100.0% / 2.22
- battle 1: 100.0% / 99.9% / 1.16; battle 2: 99.9% / 99.6% / 3.08
- battle 1: 100.0% / 100.0% / 1.55; battle 2: 100.0% / 99.8% / 3.46
- battle 1: 100.0% / 100.0% / 1.00; battle 2: 100.0% / 99.9% / 2.66
- battle 1: 100.0% / 100.0% / 0.96; battle 2: 100.0% / 100.0% / 2.69
- battle 1: 100.0% / 100.0% / 1.08; battle 2: 100.0% / 99.9% / 2.67
- battle 1: 100.0% / 100.0% / 1.35; battle 2: 100.0% / 99.2% / 2.97
- battle 1: 100.0% / 100.0% / 0.52; battle 2: 100.0% / 99.0% / 2.66
- battle 1: 100.0% / 100.0% / 1.02; battle 2: 100.0% / 99.7% / 3.10
- battle 1: 100.0% / 100.0% / 1.05; battle 2: 100.0% / 99.6% / 3.01
- battle 1: 100.0% / 100.0% / 0.61; battle 2: 100.0% / 99.8% / 2.44

## Per box (run)

Deaths per battle of each fight's final plan, summed over the planned fights. Each fight starts from the
run's full box (fights are independent; deaths do not carry over), so the sum is how many Pokémon the
run would lose in expectation if every fight were played from a full box.

| box | starter | fights planned | sum of deaths/battle | lowest final win | fights below 99% deathless |
|---:|---|---:|---:|---:|---|
| 1 | Turtwig | 26 | 25.52 | 89.4% | fight05 75.0%, fight06 17.4%, fight07 64.7%, fight08 0.7%, fight09 0.0%, fight10 26.1%, fight11 33.5%, fight12 1.9%, fight13 33.5%, fight14 7.9%, fight16 3.6%, fight17 18.7%, fight18 0.0%, fight19-20 0.0%, fight22 71.8%, fight24 20.7%, fight25 50.8%, fight26 88.0%, fight27 0.0% |
| 2 | Piplup | 26 | 16.91 | 93.6% | fight04 86.8%, fight05 29.9%, fight06 95.6%, fight07 17.5%, fight08 10.4%, fight12 96.8%, fight13 94.5%, fight14 86.0%, fight16 23.9%, fight17 8.2%, fight18 0.0%, fight19-20 0.0%, fight24 92.6%, fight25 0.0%, fight26 0.0%, fight27 0.0% |
| 3 | Turtwig | 26 | 17.13 | 82.4% | fight02 97.4%, fight03 0.0%, fight04 58.9%, fight05 74.7%, fight07 32.4%, fight08 21.6%, fight13 94.6%, fight14 96.5%, fight16 26.5%, fight17 29.0%, fight18 0.0%, fight19-20 0.0%, fight24 97.0%, fight25 96.5%, fight26 1.4%, fight27 0.0% |
| 4 | Piplup | 26 | 32.11 | 82.3% | fight02 94.9%, fight04 95.8%, fight05 50.8%, fight06 0.0%, fight07 17.4%, fight08 0.4%, fight09 0.6%, fight10 70.4%, fight11 5.4%, fight12 1.9%, fight13 60.3%, fight14 5.4%, fight16 26.1%, fight17 62.5%, fight18 0.0%, fight19-20 0.0%, fight21 25.6%, fight23 75.4%, fight24 1.9%, fight25 0.5%, fight26 14.5%, fight27 0.1% |
| 5 | Chimchar | 26 | 36.35 | 81.7% | fight02 97.1%, fight04 92.7%, fight05 54.2%, fight06 0.1%, fight07 86.2%, fight08 0.5%, fight09 0.0%, fight10 0.0%, fight11 0.0%, fight12 97.4%, fight13 0.0%, fight14 0.0%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 55.3%, fight22 83.4%, fight24 2.3%, fight25 17.2%, fight26 45.1%, fight27 0.0% |
| 6 | Piplup | 26 | 30.33 | 60.4% | fight02 89.6%, fight03 0.0%, fight04 53.8%, fight05 32.4%, fight06 2.5%, fight07 66.5%, fight08 0.0%, fight09 5.2%, fight10 88.6%, fight11 72.9%, fight12 0.4%, fight13 14.1%, fight14 37.8%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 1.3%, fight25 92.4%, fight26 0.5%, fight27 0.0% |
| 7 | Piplup | 26 | 29.06 | 91.1% | fight02 97.4%, fight04 56.6%, fight05 15.4%, fight07 73.3%, fight08 0.0%, fight09 0.0%, fight10 78.2%, fight11 30.5%, fight12 3.0%, fight13 3.0%, fight14 0.0%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 2.6%, fight22 97.7%, fight23 31.6%, fight24 17.2%, fight25 0.2%, fight26 0.4%, fight27 0.0% |
| 8 | Turtwig | 26 | 29.96 | 44.7% | fight01 98.0%, fight02 96.2%, fight03 65.0%, fight04 86.4%, fight05 35.9%, fight06 5.7%, fight07 65.5%, fight08 0.0%, fight09 0.0%, fight10 12.5%, fight11 12.5%, fight12 4.4%, fight13 81.2%, fight14 43.1%, fight16 0.2%, fight17 54.0%, fight18 0.0%, fight19-20 0.0%, fight21 66.0%, fight22 96.3%, fight23 98.0%, fight24 10.4%, fight25 0.6%, fight26 15.2%, fight27 0.0% |
| 9 | Turtwig | 26 | 32.62 | 83.1% | fight04 95.3%, fight05 53.5%, fight06 43.8%, fight08 26.7%, fight09 0.0%, fight10 70.4%, fight11 31.5%, fight12 1.3%, fight13 6.9%, fight14 24.7%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 68.6%, fight23 3.0%, fight24 0.8%, fight25 0.0%, fight26 18.3%, fight27 0.0% |
| 10 | Turtwig | 26 | 35.01 | 93.8% | fight02 97.9%, fight04 61.6%, fight05 24.6%, fight06 0.4%, fight07 65.4%, fight08 0.0%, fight09 0.0%, fight10 0.0%, fight11 51.7%, fight12 91.8%, fight13 0.0%, fight14 0.0%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 50.3%, fight23 22.5%, fight24 0.0%, fight25 0.0%, fight26 10.7%, fight27 0.0% |
| 11 | Piplup | 26 | 18.70 | 99.0% | fight02 98.6%, fight05 83.3%, fight06 0.2%, fight07 38.5%, fight08 0.1%, fight09 0.1%, fight11 31.9%, fight12 6.8%, fight13 19.2%, fight14 93.1%, fight16 2.1%, fight17 46.6%, fight18 26.1%, fight19-20 0.0%, fight22 82.3%, fight24 17.2%, fight25 68.8%, fight26 93.3%, fight27 0.0% |
| 12 | Piplup | 26 | 34.26 | 74.2% | fight02 96.0%, fight04 50.8%, fight05 18.5%, fight06 0.1%, fight07 7.4%, fight08 0.0%, fight09 0.0%, fight10 78.4%, fight11 34.5%, fight12 3.4%, fight13 35.7%, fight14 95.0%, fight15 76.8%, fight16 0.0%, fight17 14.9%, fight18 0.0%, fight19-20 0.1%, fight21 62.2%, fight23 63.6%, fight24 4.3%, fight25 0.3%, fight26 29.0%, fight27 0.0% |
| 13 | Chimchar | 26 | 28.80 | 95.9% | fight03 65.9%, fight04 97.1%, fight05 45.8%, fight06 0.0%, fight07 58.8%, fight08 0.0%, fight09 0.0%, fight10 93.1%, fight11 5.5%, fight12 98.7%, fight13 2.1%, fight14 93.8%, fight16 0.3%, fight17 66.6%, fight18 0.0%, fight19-20 0.0%, fight22 71.1%, fight24 13.7%, fight25 0.1%, fight26 24.0%, fight27 0.0% |
| 14 | Piplup | 26 | 28.20 | 78.5% | fight02 96.9%, fight03 98.5%, fight04 92.8%, fight05 23.9%, fight06 0.0%, fight07 7.3%, fight08 84.8%, fight09 0.4%, fight10 96.6%, fight11 98.7%, fight12 24.7%, fight13 32.2%, fight14 77.0%, fight16 16.2%, fight17 58.9%, fight18 0.0%, fight19-20 10.5%, fight21 67.6%, fight22 6.2%, fight23 97.6%, fight24 0.3%, fight25 0.6%, fight26 1.8%, fight27 0.0% |
| 15 | Turtwig | 26 | 36.67 | 72.9% | fight02 89.7%, fight03 23.6%, fight04 39.0%, fight05 54.9%, fight06 9.5%, fight07 69.8%, fight08 29.8%, fight09 0.0%, fight10 52.1%, fight11 0.0%, fight12 0.6%, fight13 0.0%, fight14 5.7%, fight15 49.1%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 52.3%, fight23 84.4%, fight24 3.7%, fight25 0.1%, fight26 27.3%, fight27 0.0% |
| 16 | Chimchar | 26 | 31.60 | 82.0% | fight02 96.3%, fight03 27.9%, fight04 93.6%, fight05 71.2%, fight07 76.8%, fight08 1.9%, fight09 0.0%, fight10 42.9%, fight11 0.9%, fight12 5.6%, fight13 14.4%, fight14 3.5%, fight16 1.4%, fight17 3.7%, fight18 0.0%, fight19-20 0.0%, fight21 92.0%, fight22 6.8%, fight23 72.8%, fight24 3.3%, fight25 7.0%, fight26 0.6%, fight27 0.0% |
| 17 | Turtwig | 26 | 31.48 | 93.8% | fight02 95.7%, fight03 0.0%, fight04 91.3%, fight05 37.6%, fight06 0.0%, fight07 13.9%, fight08 0.0%, fight09 0.0%, fight10 12.0%, fight11 27.4%, fight12 1.0%, fight13 6.7%, fight14 2.3%, fight16 4.6%, fight17 0.3%, fight18 0.3%, fight19-20 0.0%, fight22 66.0%, fight24 14.6%, fight25 27.7%, fight26 83.3%, fight27 0.0% |
| 18 | Piplup | 26 | 24.22 | 88.4% | fight02 88.0%, fight04 95.7%, fight05 47.8%, fight06 8.6%, fight07 68.9%, fight08 0.2%, fight09 0.0%, fight10 51.7%, fight11 59.5%, fight12 1.5%, fight13 6.5%, fight14 0.1%, fight16 14.8%, fight17 59.2%, fight18 0.0%, fight19-20 0.0%, fight22 73.6%, fight24 95.6%, fight25 62.0%, fight26 91.3%, fight27 0.0% |
| 19 | Turtwig | 26 | 25.67 | 86.1% | fight02 98.5%, fight05 76.3%, fight06 0.6%, fight07 34.7%, fight08 0.0%, fight09 0.1%, fight11 6.0%, fight12 7.3%, fight14 95.7%, fight16 4.1%, fight17 0.0%, fight18 1.0%, fight19-20 0.0%, fight21 59.5%, fight23 94.3%, fight24 16.8%, fight25 0.0%, fight26 0.0%, fight27 0.0% |
| 20 | Chimchar | 26 | 21.15 | 96.2% | fight02 72.4%, fight03 50.8%, fight04 93.6%, fight05 38.8%, fight07 16.3%, fight08 0.0%, fight09 85.2%, fight10 53.8%, fight11 4.2%, fight12 63.7%, fight13 1.3%, fight14 4.7%, fight16 0.4%, fight17 9.9%, fight18 14.8%, fight19-20 22.2%, fight22 71.6%, fight24 91.9%, fight25 80.9%, fight26 0.2%, fight27 0.1% |
| 21 | Piplup | 26 | 26.71 | 69.0% | fight02 97.1%, fight04 28.8%, fight05 16.6%, fight07 75.5%, fight08 2.1%, fight09 50.1%, fight10 50.0%, fight11 91.9%, fight12 4.3%, fight13 8.9%, fight14 3.7%, fight16 1.5%, fight17 8.4%, fight18 0.0%, fight19-20 0.0%, fight21 96.9%, fight23 90.1%, fight24 0.4%, fight25 10.5%, fight26 0.3%, fight27 0.0% |
| 22 | Turtwig | 26 | 35.28 | 72.4% | fight03 0.7%, fight04 97.7%, fight05 83.9%, fight06 20.5%, fight07 76.8%, fight08 0.0%, fight09 0.1%, fight10 13.8%, fight11 5.0%, fight12 0.0%, fight13 55.8%, fight14 25.6%, fight15 26.9%, fight16 4.6%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 94.5%, fight22 98.7%, fight23 2.2%, fight24 0.0%, fight25 0.0%, fight26 0.2%, fight27 0.0% |
| 23 | Chimchar | 26 | 32.89 | 96.8% | fight03 32.2%, fight04 92.8%, fight05 37.0%, fight06 17.9%, fight07 79.1%, fight08 0.0%, fight09 0.0%, fight10 15.9%, fight11 14.2%, fight12 5.4%, fight13 2.1%, fight14 35.0%, fight16 0.6%, fight17 2.7%, fight18 0.0%, fight19-20 0.0%, fight21 52.7%, fight22 81.7%, fight23 95.2%, fight24 0.0%, fight25 0.0%, fight26 0.3%, fight27 0.0% |
| 24 | Chimchar | 26 | 28.30 | 97.6% | fight03 98.5%, fight05 85.8%, fight06 22.1%, fight08 6.9%, fight09 0.0%, fight10 42.9%, fight11 14.8%, fight13 9.9%, fight14 0.5%, fight16 5.3%, fight17 3.2%, fight18 0.0%, fight19-20 0.0%, fight21 43.5%, fight22 82.8%, fight23 37.5%, fight24 0.0%, fight25 0.0%, fight26 0.0%, fight27 0.0% |
| 25 | Piplup | 26 | 30.52 | 83.9% | fight02 95.6%, fight03 98.7%, fight04 91.3%, fight05 25.0%, fight06 3.6%, fight07 6.0%, fight08 0.1%, fight09 0.0%, fight10 0.0%, fight11 41.9%, fight12 0.3%, fight13 5.6%, fight14 0.0%, fight15 86.3%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight22 71.8%, fight25 59.6%, fight26 91.4%, fight27 0.0% |
| 26 | Chimchar | 26 | 32.52 | 87.8% | fight03 0.0%, fight04 95.4%, fight05 33.2%, fight06 0.0%, fight07 9.5%, fight08 0.0%, fight09 46.4%, fight10 95.8%, fight11 41.1%, fight12 98.9%, fight13 6.3%, fight14 82.3%, fight16 3.2%, fight17 3.4%, fight18 0.0%, fight19-20 0.1%, fight21 47.5%, fight22 14.2%, fight23 94.6%, fight24 8.8%, fight25 0.0%, fight26 7.9%, fight27 0.0% |
| 27 | Piplup | 26 | 24.23 | 99.3% | fight02 96.7%, fight04 55.7%, fight05 18.7%, fight06 1.4%, fight07 29.3%, fight08 0.0%, fight09 3.9%, fight10 86.3%, fight12 11.7%, fight13 61.6%, fight14 26.4%, fight16 13.2%, fight17 62.2%, fight18 0.0%, fight19-20 0.0%, fight24 15.6%, fight25 68.3%, fight26 53.3%, fight27 0.0% |
| 28 | Turtwig | 26 | 32.02 | 89.3% | fight02 97.7%, fight03 0.0%, fight04 51.5%, fight05 72.0%, fight06 0.0%, fight07 81.8%, fight08 0.2%, fight09 0.0%, fight10 11.9%, fight11 0.0%, fight12 18.1%, fight14 5.9%, fight15 97.2%, fight16 0.0%, fight17 14.5%, fight18 0.0%, fight19-20 0.0%, fight21 64.7%, fight22 52.4%, fight23 95.2%, fight24 14.0%, fight25 6.0%, fight26 0.8%, fight27 0.0% |
| 29 | Turtwig | 26 | 30.45 | 78.2% | fight02 97.9%, fight04 93.7%, fight05 76.8%, fight06 1.7%, fight07 84.4%, fight08 0.0%, fight09 0.0%, fight10 20.3%, fight11 4.9%, fight12 8.9%, fight13 1.3%, fight14 14.9%, fight16 17.3%, fight17 62.2%, fight18 0.0%, fight19-20 0.0%, fight24 91.9%, fight25 47.4%, fight26 0.0%, fight27 0.0% |
| 30 | Piplup | 26 | 39.75 | 15.8% | fight02 92.3%, fight03 50.5%, fight04 77.0%, fight05 69.8%, fight06 0.0%, fight07 9.7%, fight08 0.8%, fight09 0.0%, fight10 0.1%, fight11 8.0%, fight12 35.9%, fight13 4.1%, fight14 0.5%, fight15 9.1%, fight16 0.0%, fight17 0.3%, fight18 0.0%, fight19-20 0.1%, fight21 68.8%, fight22 77.9%, fight23 79.5%, fight24 7.2%, fight25 5.3%, fight26 28.2%, fight27 0.0% |
| 31 | Chimchar | 26 | 13.96 | 95.4% | fight04 45.5%, fight05 68.7%, fight08 34.3%, fight11 72.8%, fight12 33.5%, fight13 93.9%, fight14 84.3%, fight16 27.4%, fight17 53.0%, fight18 0.0%, fight19-20 19.8%, fight24 92.2%, fight25 93.7%, fight26 48.8%, fight27 0.0% |
| 32 | Turtwig | 26 | 30.04 | 94.4% | fight03 42.7%, fight05 20.8%, fight06 0.0%, fight07 28.5%, fight08 0.0%, fight09 0.0%, fight10 88.4%, fight11 8.1%, fight12 0.0%, fight13 3.7%, fight14 8.2%, fight16 0.5%, fight17 18.2%, fight18 0.0%, fight19-20 0.0%, fight22 79.0%, fight24 15.1%, fight25 71.9%, fight26 92.0%, fight27 0.0% |
| 33 | Piplup | 26 | 27.15 | 87.9% | fight02 98.6%, fight04 69.5%, fight05 51.1%, fight06 6.3%, fight07 18.0%, fight08 0.9%, fight09 0.0%, fight10 41.0%, fight11 98.9%, fight12 0.0%, fight13 98.6%, fight14 14.2%, fight16 1.5%, fight17 10.0%, fight18 0.0%, fight19-20 0.0%, fight23 94.9%, fight24 98.5%, fight25 16.6%, fight26 0.2%, fight27 4.0% |
| 34 | Turtwig | 26 | 31.45 | 98.6% | fight02 97.7%, fight04 25.5%, fight05 12.4%, fight06 0.3%, fight07 36.5%, fight08 0.0%, fight09 5.9%, fight10 93.1%, fight11 23.7%, fight12 2.6%, fight13 5.8%, fight14 18.8%, fight16 0.0%, fight17 0.2%, fight18 0.0%, fight19-20 0.2%, fight24 16.4%, fight25 43.4%, fight26 13.6%, fight27 0.0% |
| 35 | Chimchar | 26 | 36.81 | 48.2% | fight03 47.1%, fight05 82.5%, fight06 0.2%, fight07 57.3%, fight08 1.7%, fight09 4.6%, fight10 7.7%, fight11 14.5%, fight12 0.0%, fight13 1.2%, fight14 0.0%, fight16 0.3%, fight17 65.1%, fight18 0.0%, fight19-20 0.0%, fight21 21.1%, fight22 14.8%, fight23 5.0%, fight24 0.2%, fight25 15.1%, fight26 15.7%, fight27 0.0% |
| 36 | Chimchar | 26 | 30.88 | 93.1% | fight02 93.1%, fight03 53.6%, fight04 46.5%, fight05 63.9%, fight06 8.3%, fight07 72.0%, fight08 0.6%, fight09 0.0%, fight10 94.3%, fight11 0.9%, fight12 29.8%, fight13 8.7%, fight14 79.9%, fight16 0.1%, fight17 64.9%, fight18 0.0%, fight19-20 0.4%, fight21 49.6%, fight22 19.8%, fight23 84.6%, fight24 1.9%, fight25 0.0%, fight26 13.7%, fight27 0.0% |
| 37 | Chimchar | 26 | 28.53 | 88.2% | fight02 96.9%, fight03 59.3%, fight04 95.2%, fight05 48.3%, fight06 0.0%, fight07 52.5%, fight08 0.3%, fight09 7.4%, fight10 84.8%, fight11 4.9%, fight12 6.3%, fight13 83.6%, fight14 27.3%, fight16 0.6%, fight17 57.6%, fight18 0.0%, fight19-20 0.0%, fight21 83.7%, fight23 74.7%, fight24 0.4%, fight25 32.8%, fight26 37.6%, fight27 0.0% |
| 38 | Piplup | 26 | 34.54 | 76.6% | fight03 57.4%, fight04 90.9%, fight05 21.4%, fight06 0.0%, fight07 20.8%, fight08 0.0%, fight09 3.6%, fight10 2.8%, fight11 77.1%, fight12 0.0%, fight13 25.2%, fight14 0.0%, fight16 0.0%, fight17 0.5%, fight18 0.0%, fight19-20 0.0%, fight21 48.9%, fight23 73.4%, fight24 2.0%, fight25 67.1%, fight26 0.2%, fight27 0.0% |
| 39 | Piplup | 26 | 32.45 | 81.2% | fight03 0.0%, fight04 94.6%, fight05 82.7%, fight06 17.0%, fight07 73.5%, fight08 1.7%, fight09 2.9%, fight10 70.8%, fight11 98.4%, fight12 0.7%, fight13 20.1%, fight14 17.4%, fight16 0.0%, fight17 11.6%, fight18 0.0%, fight19-20 0.0%, fight21 52.8%, fight22 9.2%, fight23 91.5%, fight24 4.2%, fight25 0.8%, fight26 0.9%, fight27 0.0% |
| 40 | Chimchar | 26 | 22.26 | 99.6% | fight02 56.5%, fight03 0.0%, fight04 1.1%, fight05 40.6%, fight07 73.2%, fight08 2.1%, fight09 96.0%, fight10 79.0%, fight11 3.6%, fight12 2.3%, fight13 81.1%, fight14 19.0%, fight16 0.8%, fight17 35.3%, fight18 0.0%, fight19-20 0.0%, fight22 76.9%, fight24 53.1%, fight25 65.7%, fight26 93.0%, fight27 0.0% |
| 41 | Turtwig | 26 | 33.30 | 73.8% | fight02 94.9%, fight03 91.5%, fight04 93.9%, fight05 73.4%, fight06 0.0%, fight07 79.4%, fight08 0.0%, fight09 0.0%, fight10 47.5%, fight11 4.9%, fight12 0.0%, fight13 4.0%, fight14 15.3%, fight15 4.6%, fight16 0.7%, fight17 58.2%, fight18 0.0%, fight19-20 0.0%, fight21 54.9%, fight22 37.2%, fight23 12.0%, fight24 0.0%, fight25 4.4%, fight26 17.9%, fight27 0.0% |
| 42 | Piplup | 26 | 31.66 | 79.6% | fight02 95.6%, fight03 62.4%, fight04 91.9%, fight05 39.5%, fight06 0.0%, fight07 17.5%, fight08 0.0%, fight09 0.0%, fight10 14.7%, fight11 89.6%, fight12 41.2%, fight13 7.5%, fight14 0.4%, fight16 0.1%, fight17 0.5%, fight18 0.0%, fight19-20 0.0%, fight21 44.3%, fight22 79.9%, fight23 92.5%, fight24 7.5%, fight25 64.9%, fight26 0.9%, fight27 0.0% |
| 43 | Turtwig | 26 | 25.64 | 94.4% | fight02 96.0%, fight03 58.9%, fight04 71.1%, fight05 78.6%, fight06 17.5%, fight07 74.9%, fight08 1.4%, fight09 0.0%, fight10 80.8%, fight11 10.6%, fight12 84.4%, fight13 0.8%, fight14 13.5%, fight16 0.7%, fight17 33.6%, fight18 0.8%, fight19-20 0.0%, fight21 50.0%, fight23 96.5%, fight24 51.6%, fight25 9.3%, fight26 1.8%, fight27 0.0% |
| 44 | Chimchar | 26 | 35.72 | 87.0% | fight02 96.2%, fight03 65.0%, fight04 71.4%, fight05 77.5%, fight06 0.1%, fight07 53.6%, fight08 0.0%, fight09 0.0%, fight10 0.0%, fight11 0.0%, fight12 62.7%, fight13 0.0%, fight14 0.0%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 1.8%, fight21 45.0%, fight22 51.0%, fight23 23.5%, fight24 0.0%, fight25 0.0%, fight26 0.1%, fight27 0.0% |
| 45 | Piplup | 26 | 26.63 | 96.6% | fight02 94.7%, fight03 90.5%, fight04 80.6%, fight05 70.7%, fight06 0.1%, fight07 4.5%, fight08 0.1%, fight09 22.0%, fight10 0.0%, fight11 96.0%, fight12 3.5%, fight13 90.2%, fight14 90.6%, fight15 53.5%, fight16 3.5%, fight17 0.9%, fight18 0.0%, fight19-20 0.0%, fight22 82.7%, fight24 21.7%, fight25 86.1%, fight26 93.9%, fight27 0.0% |
| 46 | Chimchar | 26 | 15.20 | 99.6% | fight03 52.7%, fight04 92.8%, fight05 16.6%, fight07 70.3%, fight08 34.3%, fight11 72.8%, fight12 31.2%, fight13 93.9%, fight14 80.9%, fight16 24.2%, fight17 64.1%, fight18 0.0%, fight19-20 0.0%, fight24 91.9%, fight25 93.5%, fight26 16.6%, fight27 0.0% |
| 47 | Turtwig | 26 | 29.04 | 98.8% | fight05 81.8%, fight06 1.0%, fight07 55.9%, fight08 2.1%, fight09 1.9%, fight10 57.9%, fight11 8.6%, fight12 0.0%, fight13 1.4%, fight14 0.0%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 44.9%, fight23 96.0%, fight24 1.2%, fight25 1.3%, fight26 54.6%, fight27 0.0% |
| 48 | Piplup | 26 | 15.81 | 98.8% | fight02 97.8%, fight03 60.5%, fight04 78.7%, fight05 30.0%, fight07 48.7%, fight08 22.9%, fight11 27.3%, fight13 94.8%, fight14 88.6%, fight16 39.8%, fight17 62.3%, fight18 0.0%, fight19-20 0.0%, fight25 85.5%, fight26 25.8%, fight27 0.0% |
| 49 | Piplup | 26 | 19.37 | 88.3% | fight02 66.6%, fight03 89.9%, fight04 90.5%, fight05 27.5%, fight06 95.3%, fight07 49.1%, fight08 9.0%, fight12 98.8%, fight13 92.1%, fight14 81.8%, fight16 21.8%, fight17 9.0%, fight18 0.0%, fight19-20 0.0%, fight24 89.4%, fight25 92.8%, fight26 6.9%, fight27 0.0% |
| 50 | Chimchar | 26 | 29.04 | 93.5% | fight02 91.7%, fight04 96.4%, fight05 43.9%, fight06 0.8%, fight07 20.7%, fight08 0.4%, fight09 0.0%, fight10 66.1%, fight11 1.3%, fight12 0.2%, fight13 0.0%, fight14 5.9%, fight16 0.0%, fight17 0.2%, fight18 0.4%, fight19-20 0.0%, fight22 81.6%, fight24 17.2%, fight25 62.8%, fight26 92.8%, fight27 0.0% |
| 51 | Chimchar | 26 | 26.96 | 98.8% | fight03 0.0%, fight04 76.5%, fight05 70.5%, fight06 12.2%, fight07 80.5%, fight08 0.0%, fight09 0.0%, fight10 73.4%, fight11 20.8%, fight12 10.7%, fight13 62.0%, fight14 68.8%, fight16 2.4%, fight17 2.5%, fight18 0.0%, fight19-20 10.8%, fight21 52.6%, fight22 95.5%, fight23 64.9%, fight24 2.3%, fight25 40.9%, fight26 28.3%, fight27 0.0% |
| 52 | Turtwig | 26 | 15.94 | 86.0% | fight02 94.0%, fight03 85.9%, fight04 93.0%, fight05 41.8%, fight07 62.4%, fight08 37.4%, fight11 75.7%, fight12 4.7%, fight13 94.5%, fight14 81.5%, fight16 48.4%, fight17 41.6%, fight18 0.3%, fight19-20 1.9%, fight24 97.5%, fight25 67.0%, fight26 11.2%, fight27 0.0% |
| 53 | Chimchar | 26 | 25.56 | 95.2% | fight02 98.2%, fight04 55.7%, fight05 71.9%, fight06 0.5%, fight07 60.1%, fight08 0.1%, fight09 0.0%, fight10 34.8%, fight11 5.3%, fight13 98.5%, fight14 77.5%, fight16 2.8%, fight17 63.2%, fight18 0.0%, fight19-20 0.0%, fight22 79.9%, fight24 34.1%, fight25 71.0%, fight26 89.6%, fight27 0.0% |
| 54 | Piplup | 26 | 25.00 | 66.6% | fight02 94.0%, fight03 60.4%, fight05 86.5%, fight06 2.9%, fight07 68.9%, fight08 0.4%, fight09 4.4%, fight10 95.6%, fight11 75.4%, fight12 0.5%, fight13 19.1%, fight14 89.6%, fight16 3.9%, fight17 16.6%, fight18 0.0%, fight19-20 0.0%, fight22 67.0%, fight24 8.7%, fight25 9.1%, fight26 37.6%, fight27 0.0% |
| 55 | Turtwig | 26 | 28.48 | 90.0% | fight02 97.7%, fight03 63.4%, fight04 98.8%, fight05 51.5%, fight06 0.0%, fight07 17.7%, fight08 0.3%, fight09 0.0%, fight10 17.8%, fight11 0.2%, fight12 0.0%, fight13 2.9%, fight14 0.0%, fight15 0.7%, fight16 0.0%, fight17 0.0%, fight18 11.1%, fight19-20 2.2%, fight22 97.7%, fight23 16.6%, fight24 94.9%, fight25 0.0%, fight26 13.7%, fight27 0.0% |
| 56 | Piplup | 26 | 26.81 | 86.2% | fight03 0.0%, fight04 97.9%, fight05 57.1%, fight06 17.5%, fight07 76.1%, fight08 2.2%, fight09 0.0%, fight10 55.9%, fight11 98.2%, fight12 10.0%, fight13 97.1%, fight14 96.5%, fight15 95.8%, fight16 15.0%, fight17 55.1%, fight18 0.0%, fight19-20 0.6%, fight21 5.4%, fight22 17.6%, fight23 75.4%, fight24 0.4%, fight25 0.2%, fight26 30.0%, fight27 0.0% |
| 57 | Chimchar | 26 | 25.47 | 92.1% | fight03 63.9%, fight04 92.5%, fight05 44.3%, fight06 5.7%, fight07 98.6%, fight08 10.5%, fight09 0.0%, fight10 85.7%, fight11 35.3%, fight12 88.0%, fight13 8.5%, fight14 2.2%, fight16 0.2%, fight17 11.4%, fight18 0.0%, fight19-20 0.4%, fight22 98.5%, fight23 98.8%, fight24 58.5%, fight25 7.0%, fight26 0.9%, fight27 0.0% |
| 58 | Piplup | 26 | 29.59 | 70.6% | fight03 32.3%, fight05 80.5%, fight06 0.0%, fight07 63.4%, fight08 1.6%, fight09 0.0%, fight10 0.0%, fight12 4.6%, fight13 96.6%, fight14 14.1%, fight15 94.6%, fight16 20.7%, fight17 60.4%, fight18 0.0%, fight19-20 0.3%, fight21 55.6%, fight22 50.9%, fight23 95.7%, fight24 6.3%, fight25 41.1%, fight26 13.1%, fight27 0.0% |
| 59 | Piplup | 26 | 27.40 | 69.8% | fight02 96.1%, fight03 98.7%, fight04 92.3%, fight05 36.0%, fight07 14.8%, fight08 4.3%, fight09 90.9%, fight10 59.8%, fight12 15.1%, fight13 1.9%, fight14 0.0%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 98.3%, fight22 9.1%, fight23 66.8%, fight24 7.9%, fight25 8.7%, fight26 11.3%, fight27 0.0% |
| 60 | Turtwig | 26 | 36.15 | 56.8% | fight02 79.5%, fight03 6.1%, fight04 84.5%, fight05 50.9%, fight06 0.0%, fight07 32.2%, fight08 0.3%, fight09 1.1%, fight10 98.6%, fight11 1.4%, fight12 0.4%, fight13 4.7%, fight14 13.1%, fight15 24.9%, fight16 52.9%, fight17 49.3%, fight18 0.0%, fight19-20 0.0%, fight21 2.9%, fight22 10.8%, fight23 1.2%, fight24 0.0%, fight25 20.2%, fight26 15.5%, fight27 0.0% |
| 61 | Chimchar | 26 | 27.51 | 92.5% | fight02 94.5%, fight04 22.9%, fight05 27.5%, fight06 0.0%, fight07 6.8%, fight08 0.0%, fight09 48.9%, fight10 94.9%, fight11 2.0%, fight12 10.1%, fight13 29.9%, fight14 81.8%, fight16 2.9%, fight17 64.4%, fight18 0.0%, fight19-20 0.0%, fight22 83.6%, fight24 21.7%, fight25 86.1%, fight26 94.6%, fight27 0.0% |
| 62 | Piplup | 26 | 31.31 | 94.4% | fight02 98.4%, fight03 0.0%, fight04 96.7%, fight05 70.3%, fight06 0.0%, fight07 8.4%, fight08 0.0%, fight09 0.1%, fight10 8.5%, fight12 8.6%, fight13 56.9%, fight14 1.6%, fight16 1.1%, fight17 14.7%, fight18 0.0%, fight19-20 0.0%, fight22 0.0%, fight23 18.2%, fight24 91.7%, fight25 0.1%, fight26 17.4%, fight27 0.0% |
| 63 | Piplup | 26 | 31.83 | 99.1% | fight02 97.1%, fight04 22.0%, fight05 9.1%, fight06 0.1%, fight07 0.2%, fight08 0.1%, fight09 0.0%, fight10 38.5%, fight11 15.9%, fight12 9.3%, fight13 4.2%, fight14 1.4%, fight15 98.5%, fight16 27.8%, fight17 68.7%, fight18 0.0%, fight19-20 0.0%, fight21 58.6%, fight22 80.8%, fight23 86.8%, fight24 0.0%, fight25 33.9%, fight26 0.4%, fight27 0.0% |
| 64 | Chimchar | 26 | 32.43 | 96.0% | fight02 96.4%, fight03 52.6%, fight04 67.4%, fight05 76.4%, fight06 0.3%, fight07 1.5%, fight08 0.0%, fight09 0.0%, fight10 0.0%, fight11 0.0%, fight12 68.4%, fight13 5.6%, fight14 1.9%, fight16 0.0%, fight17 0.8%, fight18 0.0%, fight19-20 0.0%, fight21 0.0%, fight22 82.4%, fight24 66.1%, fight25 85.6%, fight26 93.0%, fight27 0.0% |
| 65 | Piplup | 26 | 36.86 | 28.9% | fight02 98.2%, fight04 95.6%, fight05 30.7%, fight06 0.0%, fight07 8.8%, fight08 0.3%, fight09 0.0%, fight10 48.2%, fight12 1.3%, fight13 66.1%, fight14 2.8%, fight16 0.4%, fight17 1.5%, fight18 0.0%, fight19-20 0.0%, fight21 0.0%, fight22 86.9%, fight23 95.4%, fight24 0.0%, fight25 0.0%, fight26 0.0%, fight27 0.0% |
| 66 | Piplup | 26 | 27.42 | 95.9% | fight02 98.1%, fight03 53.8%, fight04 95.0%, fight05 49.9%, fight06 0.0%, fight07 13.8%, fight08 0.3%, fight09 0.0%, fight10 84.8%, fight12 2.3%, fight13 57.3%, fight14 77.7%, fight16 0.1%, fight17 0.4%, fight18 0.0%, fight19-20 0.0%, fight22 56.9%, fight24 13.8%, fight25 40.0%, fight26 17.2%, fight27 0.0% |
| 67 | Piplup | 26 | 29.79 | 63.2% | fight03 0.0%, fight04 87.4%, fight05 88.6%, fight06 0.0%, fight07 35.7%, fight08 0.1%, fight09 0.0%, fight10 95.6%, fight11 43.8%, fight12 12.4%, fight13 14.0%, fight14 92.5%, fight16 33.1%, fight17 67.1%, fight18 0.0%, fight19-20 0.0%, fight21 35.3%, fight22 94.7%, fight23 74.2%, fight24 0.0%, fight25 75.6%, fight26 4.3%, fight27 0.0% |
| 68 | Chimchar | 26 | 27.88 | 97.7% | fight03 42.7%, fight05 87.2%, fight07 62.9%, fight08 0.0%, fight09 73.2%, fight10 77.2%, fight11 0.0%, fight12 3.1%, fight13 0.0%, fight14 12.1%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 96.9%, fight24 88.2%, fight25 1.2%, fight26 15.0%, fight27 0.0% |
| 69 | Turtwig | 26 | 30.06 | 97.5% | fight02 98.4%, fight04 46.3%, fight05 22.4%, fight06 1.4%, fight07 77.6%, fight08 0.0%, fight09 0.0%, fight10 94.8%, fight11 31.2%, fight12 73.1%, fight13 25.9%, fight14 7.6%, fight16 0.0%, fight17 0.2%, fight18 0.0%, fight19-20 0.0%, fight22 80.4%, fight24 15.6%, fight25 77.3%, fight26 92.5%, fight27 0.0% |
| 70 | Turtwig | 26 | 32.97 | 62.2% | fight04 26.5%, fight05 63.4%, fight06 37.9%, fight07 98.2%, fight08 34.3%, fight09 0.0%, fight10 4.2%, fight11 9.4%, fight12 17.7%, fight13 1.8%, fight14 4.4%, fight15 92.9%, fight16 23.9%, fight17 69.5%, fight18 0.0%, fight19-20 0.0%, fight21 26.7%, fight22 13.7%, fight23 88.7%, fight24 0.0%, fight25 29.6%, fight26 0.0%, fight27 0.0% |
| 71 | Turtwig | 26 | 34.39 | 74.2% | fight02 94.3%, fight03 41.2%, fight04 92.3%, fight05 54.2%, fight06 0.1%, fight07 59.5%, fight08 0.0%, fight09 0.0%, fight10 48.2%, fight11 0.1%, fight12 4.8%, fight13 1.1%, fight14 8.9%, fight16 0.6%, fight17 56.7%, fight18 0.0%, fight19-20 0.0%, fight21 55.4%, fight22 48.8%, fight23 95.9%, fight24 7.6%, fight25 0.8%, fight26 0.5%, fight27 0.0% |
| 72 | Turtwig | 26 | 17.53 | 96.5% | fight02 93.0%, fight04 92.5%, fight05 35.7%, fight07 70.4%, fight08 19.0%, fight11 66.8%, fight13 93.7%, fight14 95.0%, fight16 17.4%, fight17 41.2%, fight18 0.0%, fight19-20 1.2%, fight23 42.2%, fight24 90.4%, fight25 0.0%, fight26 7.6%, fight27 0.0% |
| 73 | Chimchar | 26 | 35.95 | 91.6% | fight02 96.1%, fight03 16.0%, fight04 92.6%, fight05 40.0%, fight06 1.2%, fight07 15.3%, fight08 0.3%, fight09 0.0%, fight10 13.6%, fight11 1.4%, fight12 9.4%, fight14 0.0%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight22 80.3%, fight24 87.2%, fight25 42.5%, fight26 0.0%, fight27 0.0% |
| 74 | Turtwig | 26 | 32.62 | 83.7% | fight02 94.7%, fight04 95.7%, fight05 27.0%, fight06 0.1%, fight07 79.7%, fight08 0.2%, fight09 0.0%, fight10 39.4%, fight11 27.4%, fight12 4.7%, fight13 3.3%, fight14 8.8%, fight16 0.8%, fight17 0.7%, fight18 0.0%, fight19-20 2.1%, fight21 57.3%, fight23 97.3%, fight24 7.9%, fight25 8.8%, fight26 0.7%, fight27 0.0% |
| 75 | Chimchar | 26 | 39.49 | 96.3% | fight02 94.1%, fight03 60.5%, fight04 38.5%, fight05 27.5%, fight06 0.0%, fight07 4.5%, fight08 0.0%, fight09 0.0%, fight10 0.0%, fight11 14.8%, fight12 46.4%, fight13 0.0%, fight14 1.2%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 43.4%, fight21 67.8%, fight22 65.5%, fight23 66.1%, fight24 10.2%, fight25 4.4%, fight26 2.5%, fight27 0.0% |
| 76 | Turtwig | 26 | 40.21 | 1.2% | fight01 98.2%, fight03 50.0%, fight04 88.5%, fight05 25.7%, fight06 9.2%, fight07 74.1%, fight08 0.0%, fight09 0.0%, fight10 5.1%, fight11 0.0%, fight12 0.0%, fight13 3.7%, fight14 13.5%, fight16 1.9%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 2.8%, fight22 11.3%, fight23 0.0%, fight24 0.8%, fight25 0.0%, fight26 27.3%, fight27 0.0% |
| 77 | Turtwig | 26 | 26.69 | 81.7% | fight03 42.7%, fight05 29.8%, fight06 36.8%, fight07 13.6%, fight08 0.2%, fight09 0.0%, fight10 98.3%, fight11 0.3%, fight12 3.1%, fight13 4.4%, fight14 93.2%, fight16 39.9%, fight17 50.1%, fight18 0.0%, fight19-20 0.0%, fight22 67.6%, fight25 56.8%, fight26 87.1%, fight27 0.0% |
| 78 | Chimchar | 26 | 18.81 | 94.4% | fight02 96.4%, fight03 62.5%, fight04 33.7%, fight05 19.8%, fight06 95.6%, fight07 33.4%, fight08 9.3%, fight09 98.8%, fight12 95.3%, fight13 92.1%, fight14 91.7%, fight16 24.1%, fight17 9.6%, fight18 0.0%, fight19-20 0.0%, fight24 96.9%, fight25 82.8%, fight26 14.9%, fight27 0.0% |
| 79 | Turtwig | 26 | 27.42 | 88.0% | fight02 95.5%, fight03 3.7%, fight04 91.6%, fight05 30.0%, fight06 0.0%, fight07 41.3%, fight08 0.0%, fight09 3.1%, fight10 73.8%, fight11 10.5%, fight12 20.2%, fight13 34.7%, fight14 4.2%, fight15 72.7%, fight16 20.9%, fight17 64.6%, fight18 0.0%, fight19-20 28.2%, fight22 76.6%, fight24 25.2%, fight25 65.7%, fight26 91.0%, fight27 0.2% |
| 80 | Chimchar | 26 | 28.17 | 75.6% | fight04 71.4%, fight05 87.5%, fight06 2.9%, fight07 73.8%, fight08 1.2%, fight09 0.0%, fight10 55.7%, fight11 18.4%, fight12 16.3%, fight13 5.5%, fight14 6.3%, fight16 0.2%, fight17 3.4%, fight18 0.0%, fight19-20 0.0%, fight24 13.6%, fight25 16.4%, fight26 82.7%, fight27 0.1% |
| 81 | Piplup | 26 | 31.16 | 90.7% | fight02 96.6%, fight04 93.1%, fight05 40.3%, fight06 0.0%, fight07 13.8%, fight08 0.4%, fight09 0.0%, fight10 41.7%, fight11 97.3%, fight12 2.0%, fight13 3.0%, fight14 98.2%, fight15 71.4%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight22 75.0%, fight24 14.2%, fight25 61.1%, fight26 92.1%, fight27 0.0% |
| 82 | Chimchar | 26 | 30.68 | 98.1% | fight04 44.3%, fight05 70.2%, fight06 0.1%, fight07 6.8%, fight08 1.6%, fight09 0.1%, fight10 56.0%, fight11 4.8%, fight12 95.5%, fight13 33.0%, fight14 0.0%, fight16 0.9%, fight17 1.3%, fight18 0.1%, fight19-20 0.0%, fight22 70.0%, fight24 13.9%, fight25 19.7%, fight26 20.9%, fight27 0.0% |
| 83 | Turtwig | 26 | 35.73 | 51.2% | fight03 0.0%, fight04 98.7%, fight05 54.4%, fight06 0.1%, fight07 22.4%, fight08 0.1%, fight09 0.0%, fight10 47.5%, fight11 2.8%, fight12 1.6%, fight13 0.4%, fight14 17.4%, fight16 0.0%, fight17 0.6%, fight18 0.0%, fight19-20 0.0%, fight21 0.0%, fight22 20.9%, fight23 97.4%, fight24 0.0%, fight25 0.9%, fight26 0.0%, fight27 0.0% |
| 84 | Turtwig | 26 | 32.85 | 73.5% | fight02 98.9%, fight03 0.0%, fight04 95.6%, fight05 55.8%, fight06 0.0%, fight07 20.5%, fight08 0.4%, fight09 0.0%, fight10 54.9%, fight11 4.1%, fight12 6.8%, fight13 98.3%, fight14 17.0%, fight16 1.9%, fight17 0.5%, fight18 0.0%, fight19-20 0.0%, fight21 50.9%, fight22 65.8%, fight23 93.2%, fight24 7.9%, fight25 0.4%, fight26 25.0%, fight27 0.0% |
| 85 | Piplup | 26 | 36.12 | 68.8% | fight04 97.9%, fight05 78.5%, fight06 0.0%, fight07 8.1%, fight08 1.9%, fight09 0.0%, fight10 12.8%, fight11 18.4%, fight12 5.5%, fight13 30.1%, fight14 1.0%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 41.2%, fight22 78.5%, fight23 91.4%, fight24 6.6%, fight25 41.7%, fight26 1.1%, fight27 0.0% |
| 86 | Piplup | 26 | 36.29 | 64.6% | fight02 57.1%, fight03 81.4%, fight04 95.6%, fight05 28.8%, fight06 0.0%, fight07 6.0%, fight08 0.1%, fight09 0.0%, fight10 0.1%, fight11 97.6%, fight12 6.0%, fight13 70.8%, fight14 6.3%, fight16 0.1%, fight17 6.5%, fight18 0.0%, fight19-20 0.0%, fight21 57.2%, fight22 55.9%, fight23 2.2%, fight24 0.0%, fight25 0.0%, fight26 0.2%, fight27 0.0% |
| 87 | Piplup | 26 | 28.16 | 60.4% | fight02 73.9%, fight03 86.3%, fight04 91.9%, fight05 38.7%, fight06 0.0%, fight07 13.9%, fight08 0.1%, fight09 0.0%, fight10 14.6%, fight11 73.6%, fight12 3.0%, fight13 45.4%, fight14 93.4%, fight16 4.1%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight21 57.7%, fight22 72.4%, fight24 21.8%, fight25 58.3%, fight26 90.3%, fight27 0.0% |
| 88 | Turtwig | 26 | 24.07 | 99.3% | fight04 95.7%, fight05 67.7%, fight06 51.7%, fight08 16.0%, fight09 0.0%, fight10 57.0%, fight11 65.7%, fight12 2.2%, fight13 15.3%, fight14 13.7%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.0%, fight22 81.6%, fight25 84.5%, fight26 93.1%, fight27 0.0% |
| 89 | Chimchar | 26 | 21.76 | 93.0% | fight04 60.6%, fight05 15.7%, fight08 5.1%, fight09 77.1%, fight10 94.6%, fight11 0.1%, fight12 52.5%, fight13 9.9%, fight14 22.7%, fight16 0.7%, fight17 17.7%, fight18 0.0%, fight19-20 0.0%, fight22 85.9%, fight24 98.8%, fight25 79.4%, fight26 89.4%, fight27 0.0% |
| 90 | Piplup | 26 | 15.56 | 94.9% | fight02 96.7%, fight03 76.5%, fight05 65.2%, fight07 74.4%, fight08 22.6%, fight11 69.5%, fight13 94.0%, fight14 95.6%, fight16 41.3%, fight17 58.5%, fight18 0.0%, fight19-20 1.6%, fight24 37.7%, fight25 60.3%, fight26 92.4%, fight27 0.0% |
| 91 | Chimchar | 26 | 29.56 | 74.3% | fight03 50.7%, fight04 97.9%, fight05 65.3%, fight06 21.5%, fight07 79.8%, fight08 0.9%, fight09 0.0%, fight10 98.8%, fight11 2.9%, fight12 62.2%, fight13 84.6%, fight14 78.6%, fight16 3.4%, fight17 5.1%, fight18 0.0%, fight19-20 0.0%, fight21 2.2%, fight23 12.6%, fight24 0.0%, fight25 0.1%, fight26 11.3%, fight27 0.0% |
| 92 | Chimchar | 26 | 26.32 | 98.2% | fight03 52.3%, fight04 97.3%, fight05 58.0%, fight06 0.0%, fight07 22.4%, fight08 0.7%, fight09 0.0%, fight10 55.5%, fight11 12.1%, fight12 15.5%, fight13 5.0%, fight14 1.0%, fight16 13.6%, fight17 57.0%, fight18 0.0%, fight19-20 0.0%, fight22 77.1%, fight24 13.3%, fight25 71.9%, fight26 91.3%, fight27 0.0% |
| 93 | Chimchar | 26 | 35.98 | 66.5% | fight02 55.6%, fight04 36.8%, fight05 46.5%, fight06 0.1%, fight07 4.5%, fight08 0.0%, fight09 0.0%, fight10 0.0%, fight11 0.0%, fight12 98.6%, fight13 0.0%, fight14 1.3%, fight16 0.0%, fight17 0.0%, fight18 0.0%, fight19-20 0.2%, fight21 54.2%, fight23 92.9%, fight24 90.7%, fight25 16.0%, fight26 25.1%, fight27 0.0% |
| 94 | Turtwig | 26 | 33.32 | 84.5% | fight02 94.0%, fight03 10.8%, fight04 90.3%, fight05 32.7%, fight06 0.1%, fight07 27.6%, fight08 0.3%, fight09 0.0%, fight10 80.6%, fight11 0.0%, fight12 21.9%, fight13 77.4%, fight14 4.0%, fight15 96.5%, fight16 32.0%, fight17 68.8%, fight18 0.0%, fight19-20 0.0%, fight21 10.2%, fight22 10.7%, fight23 92.3%, fight24 1.5%, fight25 11.3%, fight26 0.0%, fight27 0.0% |
| 95 | Piplup | 26 | 30.43 | 96.9% | fight02 97.6%, fight04 24.7%, fight05 6.1%, fight06 0.0%, fight07 31.8%, fight08 0.0%, fight09 0.2%, fight10 85.3%, fight11 96.9%, fight12 3.6%, fight13 39.3%, fight14 21.6%, fight15 70.7%, fight16 14.1%, fight17 61.6%, fight18 0.0%, fight19-20 0.0%, fight21 18.0%, fight22 69.3%, fight23 8.7%, fight24 0.0%, fight25 0.6%, fight26 28.0%, fight27 0.0% |
| 96 | Piplup | 26 | 20.52 | 91.8% | fight03 42.7%, fight05 86.5%, fight07 71.8%, fight08 3.7%, fight10 87.9%, fight11 95.8%, fight12 8.3%, fight13 94.6%, fight14 67.2%, fight16 2.8%, fight17 10.1%, fight18 0.0%, fight19-20 0.0%, fight22 70.0%, fight24 13.7%, fight25 16.5%, fight26 86.3%, fight27 0.0% |
| 97 | Turtwig | 26 | 34.33 | 87.7% | fight02 96.9%, fight03 32.3%, fight04 95.4%, fight05 24.2%, fight06 0.0%, fight07 79.1%, fight08 0.0%, fight09 0.0%, fight10 22.6%, fight11 41.6%, fight12 1.3%, fight13 2.7%, fight14 10.7%, fight15 94.1%, fight16 0.5%, fight17 10.3%, fight18 0.0%, fight19-20 0.0%, fight22 61.1%, fight23 2.3%, fight24 90.2%, fight25 8.4%, fight26 0.2%, fight27 0.0% |
| 98 | Piplup | 26 | 31.46 | 70.6% | fight02 95.9%, fight03 77.5%, fight04 71.8%, fight05 24.0%, fight06 13.6%, fight07 50.3%, fight08 0.0%, fight09 0.0%, fight10 37.5%, fight11 75.3%, fight12 7.6%, fight13 16.1%, fight14 15.9%, fight15 29.0%, fight16 1.0%, fight17 27.8%, fight18 0.0%, fight19-20 0.0%, fight22 6.5%, fight23 6.6%, fight24 95.4%, fight25 16.0%, fight26 0.7%, fight27 0.0% |
| 99 | Chimchar | 26 | 29.19 | 85.8% | fight02 96.9%, fight03 50.8%, fight04 70.0%, fight05 32.0%, fight06 3.5%, fight07 1.6%, fight08 0.3%, fight09 0.2%, fight10 0.7%, fight11 5.4%, fight12 3.8%, fight13 4.6%, fight14 9.4%, fight16 0.1%, fight17 61.1%, fight18 0.0%, fight19-20 0.0%, fight22 79.1%, fight24 92.0%, fight25 80.7%, fight26 92.9%, fight27 0.0% |
| 100 | Chimchar | 26 | 31.09 | 89.1% | fight02 97.8%, fight04 97.4%, fight05 43.7%, fight06 0.2%, fight07 20.7%, fight08 0.0%, fight09 0.0%, fight10 72.9%, fight11 0.0%, fight13 0.0%, fight14 0.0%, fight16 1.5%, fight17 0.0%, fight18 0.1%, fight19-20 0.7%, fight21 59.1%, fight23 95.0%, fight24 12.7%, fight25 0.0%, fight26 17.0%, fight27 0.0% |
