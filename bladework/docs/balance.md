# Balance (v6.55)
Reference player of a level: a job weapon, 80% of points in the attack stat, armour and enhancement of the level (`tools/balance_mobs.py` power / body).
- **Weapons** (`BP/scripts/balance.js`, fitted by `tools/fit_balance.py` with `tools/sim/dps.mjs`): each class does 2.1 attack powers a second x its place (reach costs, closeness pays: 0.93 - 1.15) at its best distance (70% one foe, 30% three foes / 2.5). An art used whenever the gauge is full is worth +18% (job), +18 / 26% (Rex), +22 / 32 / 36% (divine) over 30 s, held down where a crowd of three would take more than 45 (last art 80).
- **Quick strings**: the game drops a second blow within half a second; what was dropped is added up and dealt when the foe can be hurt again (`attack.js` owe).
- **Monsters**: 1 - 6 blows by level, elites about 10; a blow costs 4 - 4.6% of health, elites 5 - 6%.
- **Bosses**: three quarters of 60 s at level 10 to 165 s at 120 (striking 45% of the time), the four gods 175, the Yellow Dragon 200, the Black Dragon 300. Blows: what the tables say (old-table bosses 7 - 13% of health) x 0.8 (`boss2.js` EASE).
- **Standing above a boss**: for each level, its blows cost 2% less (down to a quarter) and the player's do 2% more (up to 2.5x): at 130 the level 68 terracotta giant hits for 1/4 and takes 2.2x (`softer`, `harder`).
- **Players**: one blow never takes more than 35% of a player's health (before armour).
Tests: `tools/sim/p14_owed_blows.mjs`, `tools/sim/balance_bosses.mjs`.
- **The Black Dragon's space** (`heukryong.js` REIGN, 17 s): blows reach every foe within and come 1.7x as fast; one foe takes about 3x the usual damage a second there while the wielder keeps striking (all of the art: 152 attack powers on one foe, 29 if they stand idle).
