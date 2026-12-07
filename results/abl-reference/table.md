# All fights: box planner results (updated 2026-11-03 05:51)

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
| fight01 | Pokemon Trainer May (Route 103) | 5 | trivial 5 | 100.0% / 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 | 100.0% | - |  | 0.1 |
| fight02 | Youngster Calvin (Route 102) | 5 | searched 4, trivial 1 | 100.0% / 98.4% | 100.0% | 98.7% | 100.0% | 100.0% | 0.01 | 98.2% | - | rookidee 61, lillipup 2 | 2.7 |
| fight03 | Bug Catcher Rick (Route 102) | 5 | searched 1, trivial 4 | 100.0% / 80.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 | 99.8% | - | grubbin 1, pineco 1 | 1.0 |
| fight04 | Youngster Allen (Route 102) | 5 | searched 2, trivial 3 | 100.0% / 93.7% | 100.0% | 99.8% | 100.0% | 100.0% | 0.00 | 99.2% | - | psyduck 9 | 1.3 |
| fight05 | Lass Tiana (Route 102) | 5 | searched 5 | 100.0% / 73.4% | 100.0% | 88.7% | 99.6% | 100.0% | 0.12 | 82.6% | - | spinda 558, swirlix 27 | 6.5 |
| fight06 | Triathlete Mikey (Route 104 (South)) | 5 | searched 4, trivial 1 | 100.0% / 42.6% | 99.9% | 98.5% | 99.9% | 99.9% | 0.02 | 96.3% | - | yanma 42, clobbopus 25, krabby 25 | 6.5 |
| fight07 | Fisherman Darian (Route 104 (South)) | 5 | searched 5 | 100.0% / 66.5% | 100.0% | 97.4% | 99.6% | 100.0% | 0.03 | 93.2% | - | magikarp 149 | 5.1 |
| fight08 | Lady Cindy (Route 104 (South)) | 5 | searched 5 | 99.7% / 6.6% | 99.9% | 93.4% | 98.8% | 99.5% | 0.09 | 88.0% | - | phanpy 266, jigglypuff 141, minccino 22 | 18.5 |
| fight09 | Team Aqua Grunt (Route 104 (South)) | 5 | hard 1, searched 2, trivial 2 | 89.1% / 40.2% | 98.2% | 86.9% | 95.4% | 97.2% | 0.26 | 49.0% | - | exeggcute 482, croagunk 442, carvanha 277 | 11.3 |
| fight10 | Fisherman Elliot (Route 106) | 5 | searched 3, trivial 2 | 100.0% / 77.8% | 100.0% | 99.0% | 99.9% | 100.0% | 0.01 | 97.9% | - | lombre 43, arrokuda 6, staryu 5 | 5.3 |
| fight11 | Ruin Maniac Georgie (Route 106) | 5 | searched 4, trivial 1 | 100.0% / 68.2% | 100.0% | 98.8% | 99.8% | 100.0% | 0.01 | 96.2% | - | mawile 27, sandygast 17, munchlax 15, dwebble 11 | 6.4 |
| fight12 | Tuber Chandler (Route 109) | 5 | searched 4, trivial 1 | 100.0% / 59.8% | 100.0% | 99.1% | 99.9% | 100.0% | 0.01 | 97.4% | - | magby 31, elekid 17, smoochum 8 | 7.2 |
| fight13 | Tuber Lola (Route 109) | 5 | searched 5 | 100.0% / 83.1% | 100.0% | 99.4% | 99.9% | 100.0% | 0.01 | 98.6% | - | herdier 39 | 6.6 |
| fight14 | Sailor Edmond (Route 109) | 5 | hard 1, searched 2, trivial 2 | 100.0% / 44.9% | 100.0% | 92.0% | 98.8% | 99.8% | 0.09 | 70.1% | - | buizel 330, palpitoad 92, wingull 47 | 8.8 |
| fight15 | Fisherman Bill (Route 109) | 5 | trivial 5 | 100.0% / 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0.00 | 100.0% | - |  | 0.3 |
| fight16 | Tuber Ricky (Route 109) | 5 | searched 5 | 99.9% / 19.5% | 100.0% | 98.5% | 99.7% | 99.9% | 0.02 | 96.6% | - | luxio 63, nidorino 36, aipom 6 | 16.6 |
| fight17 | Tuber Hailey (Route 109) | 5 | searched 5 | 100.0% / 39.3% | 100.0% | 96.0% | 99.4% | 99.8% | 0.05 | 91.3% | - | flaaffy 128, nidorina 102, mienfoo 13 | 14.0 |
| fight18 | Camper Gavi (Route 110 (South)) (optional) | 5 | hard 5 | 56.7% / 0.0% | 89.3% | 13.3% | 34.5% | 61.0% | 2.43 | 0.0% | - | eelektrik 4197, ponyta 2501, sunflora 2376, dustox 2268 | 43.6 |
| fight19-20 | Team Aqua Grunt 1 + Team Aqua Grunt 2 (Slateport Museum), gauntlet | 5 | hard 3, searched 2 | 96.0% / 0.0% | 99.1% | 49.3% | 81.2% | 93.9% | 0.80 | 16.2% | - | whirlipede 1611, skrelp 673, tirtouga 552, frillish 512 | 41.7 |
| fight21 | Battle Girl Laura (Dewford Gym) | 5 | searched 1, trivial 4 | 100.0% / 87.3% | 100.0% | 98.8% | 100.0% | 100.0% | 0.01 | 94.0% | - | stufful 55, mankey 8 | 3.5 |
| fight22 | Sailor Brenden (Dewford Gym) | 5 | searched 2, trivial 3 | 100.0% / 90.9% | 100.0% | 96.5% | 98.4% | 99.7% | 0.06 | 83.4% | - | heracross 279 | 1.7 |
| fight23 | Battle Girl Lilith (Dewford Gym) | 5 | searched 1, trivial 4 | 100.0% / 95.1% | 100.0% | 99.7% | 100.0% | 100.0% | 0.00 | 98.6% | - | mankey 14 | 2.9 |
| fight24 | Black Belt Cristian (Dewford Gym) | 5 | searched 5 | 100.0% / 44.0% | 100.0% | 95.8% | 99.9% | 100.0% | 0.04 | 88.9% | - | meditite 118, gurdurr 86, machoke 14 | 14.4 |
| fight25 | Black Belt Takao (Dewford Gym) | 5 | searched 3, trivial 2 | 100.0% / 53.7% | 100.0% | 99.2% | 100.0% | 100.0% | 0.01 | 97.6% | - | mienfoo 21, buneary 18 | 8.0 |
| fight26 | Battle Girl Jocelyn (Dewford Gym) | 5 | searched 5 | 100.0% / 32.0% | 100.0% | 93.3% | 99.0% | 99.9% | 0.08 | 85.8% | - | golett 113, hakamoo 108, kecleon 96, pignite 69 | 24.9 |
| fight27 | Leader Brawly (Dewford Gym) | 5 | hard 5 | 43.2% / 0.0% | 85.0% | 0.0% | 12.6% | 26.1% | 3.45 | 0.0% | - | hitmontop 4916, scraggy 3738, lopunny 2417, combusken 2417 | 66.8 |

Gauntlet fight19-20 (final plans, per box): battle reached / won / our mean deaths after it
- battle 1: 100.0% / 100.0% / 0.58; battle 2: 100.0% / 99.6% / 1.13
- battle 1: 100.0% / 100.0% / 0.07; battle 2: 100.0% / 99.9% / 0.14
- battle 1: 100.0% / 100.0% / 0.05; battle 2: 100.0% / 100.0% / 0.14
- battle 1: 100.0% / 100.0% / 0.09; battle 2: 100.0% / 99.1% / 1.02
- battle 1: 100.0% / 99.7% / 0.95; battle 2: 99.7% / 96.8% / 1.54

## Per box (run)

Deaths per battle of each fight's final plan, summed over the planned fights. Each fight starts from the
run's full box (fights are independent; deaths do not carry over), so the sum is how many Pokémon the
run would lose in expectation if every fight were played from a full box.

| box | starter | fights planned | sum of deaths/battle | lowest final win | fights below 99% deathless |
|---:|---|---:|---:|---:|---|
| 1 | Turtwig | 26 | 6.22 | 89.4% | fight05 95.2%, fight07 98.5%, fight08 94.8%, fight09 98.1%, fight10 98.9%, fight18 24.5%, fight19-20 25.9%, fight22 83.4%, fight24 97.4%, fight25 98.5%, fight26 95.5%, fight27 0.2% |
| 2 | Piplup | 26 | 5.49 | 89.1% | fight02 98.8%, fight05 94.6%, fight07 93.2%, fight08 93.0%, fight17 98.0%, fight18 38.2%, fight19-20 88.2%, fight26 85.8%, fight27 0.0% |
| 3 | Turtwig | 26 | 6.79 | 77.4% | fight02 98.9%, fight05 82.6%, fight07 97.4%, fight08 96.4%, fight16 98.2%, fight18 0.0%, fight19-20 87.4%, fight27 0.0% |
| 4 | Piplup | 26 | 9.20 | 56.2% | fight02 98.2%, fight05 87.5%, fight06 96.3%, fight07 98.3%, fight08 94.9%, fight09 87.9%, fight10 98.2%, fight12 97.4%, fight13 98.6%, fight14 90.8%, fight16 98.7%, fight17 91.9%, fight18 4.0%, fight19-20 29.0%, fight21 94.0%, fight23 98.6%, fight24 88.9%, fight25 97.6%, fight26 95.2%, fight27 0.0% |
| 5 | Chimchar | 26 | 10.35 | 86.2% | fight02 98.3%, fight05 83.8%, fight06 96.8%, fight08 88.0%, fight09 49.0%, fight10 97.9%, fight11 96.2%, fight12 98.8%, fight14 70.1%, fight16 96.6%, fight17 91.3%, fight18 0.0%, fight19-20 16.2%, fight24 92.5%, fight26 91.2%, fight27 0.0% |
