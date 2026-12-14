# Arcania RPG V12.370 — regular mobs & dungeon bosses (analysis)

Sources (read-only): `bp/scripts/mobs.js`, `mob_table.js`, `bosses.js` (shared telegraph/hit helpers, SK9 skill kit, boss AI loop), `dbosses.js`, `dboss_table.js`, `bp/entities/m_*.json`, `db_*.json`, `rp/entity`, `rp/animations/mob_*.json`, `rp/animation_controllers/mob_*.json`, `rp/models/entity/*.geo.json`.
Helper dumps in this folder: `ent_rows.tsv` (BP stats per mob), `geo.tsv` (RP geo/scale/bones per mob), `dboss_full.txt` (raw boss rows + BP/RP data), `mt.json`.

---------------------------------------------------------------------
## A. REGULAR MOBS (178 rows in MOB_TABLE; entity id `rpg:m_<key>`)

### A1. Vanilla behaviour (identical for all 178)
Every `m_*.json` has the same component set; only health / attack / collision box differ.
- `movement 0.26`, `knockback_resistance 0.3`, `jump.static`, fall damage off, `look_at_player` p8, loot empty (drops done by script).
- **Ground mobs (144)**: `movement.basic` + `navigation.walk` (avoid water, path over water).
- **Flying mobs (34 = all `flyer` + all `wisp` templates)**: `can_fly`, `navigation.hover`, `movement.hover`, `flying_speed 0.22`, `behavior.float`; calm group uses `random_hover` (hover height 1-2) instead of stroll. Spawner lifts them 1.5–3.5 blocks.
- Mood component groups (driven by script events `rpg:calm` / `rpg:angry` / `rpg:pacify`, property `rpg:mood`):
  - **calm** (default on spawn): `random_stroll` p7 speed 0.5 xz 3 every 200t; `nearest_attackable_target` p2 *must_see*, radius **3**; `hurt_by_target` p1; `melee_attack` p3 speed ×1.25 track_target; follow_range 16.
  - **angry**: follow_range 24, `nearest_attackable_target` radius 24 (no must_see, reselect), targets players and entities tagged `rpg_bait`; same `melee_attack` p3 ×1.25.
  - **pacify**: follow_range 1 (drops target) → script teleports it home, then calm after 10t.
- No vanilla ranged attack anywhere — **all ranged/AoE is script-driven**. Basic attack = vanilla melee using `minecraft:attack.damage` (= `mobDmg(lv)` baked in), plus a script that sets `rpg:atk` for 10 ticks on hit (plays the attack anim) and rescales damage by `rpg:dmgx` when a mob spawns at a level other than its table level.
- Aggro script (mobs.js): angry if a player comes within **3 blocks** (|dy|<3) or hits it; calms after **200 ticks (10 s)** with no fighting → teleports home (spawn point; 6-block idle leash). Always-angry exceptions: tags `q_*`, `exp_ev*`, `exp_guard`, `boss_add` (boss minions), `spx:*`, `rpg_hostile`.
- HP variants: component groups `rpg:hp_50/150/200/300` (×0.5/1.5/2/3) chosen by spawner settings or nearest step to `mobHp(newLv)/mobHp(tableLv)`.

### A2. Level → stats formulas (`mob_table.js`)
`c = _leg(lv)` piecewise-linear map new level → "legacy" level, knots NK=[1,10,18,29,37,46,54,63,77,87,100,120] → OK=[1,6,11,16,26,40,46,54,66,81,96,100] (above 120: 100+(lv-120)).
- `mobHp(lv) = round(60 + 25c + 1.2c²)`; `mobDmg(lv) = round(10 + 3.5c)`. Entity JSONs match to ±4 % (baked).
- Samples: Lv1 86/14 · Lv10 253/31 · Lv20 528/52 · Lv30 848/70 · Lv40 1955/117 · Lv50 3354/161 · Lv60 4505/190 · Lv70 5880/220 · Lv80 7787/257 · Lv90 10732/306 · Lv100 13519/346 · Lv120 14560/360.
- **Elite** (`elite:true` in table, 78 mobs) — de facto rule: **table lv ≥ 62 ⇒ elite**, the only exceptions being the two `sample:` rigs redstone_golem (63) and succubus (82); no mob below 62 is elite. Elite effect is **cosmetic + reward only**: name tag `★정예`, XP ×3 and gold ×3, elite artifact-key drop table (`artifact.js`: rusty 2 %, silver 1 %, gold 0.2 %). No extra HP/damage/AI.
- XP: `levels.js mobXp(lv)` × diffMul (±5 lv no change; above → +5 %/lv max ×1.5; below → −6 %/lv min ×0.1). Gold `round((2+1.6c)*3.5 + 0.08c²)`.

### A3. Skill runtime (mobs.js `SKILLS`, one skill max per mob)
Loop every **10 ticks** over rpg_mob within 18 blocks of a non-creative player. Mob must be *angry*, off cooldown, nearest player distance inside `RANGE[skill]`; then a **35 %** roll (fail → retry in 20 t). On cast: `rpg:sk` = true for `dur` ticks (plays template `skill` anim, 1.0 s), **cooldown = dur + rand(140..220) ticks** (≈ 8–12 s).
Damage: `base = mobDmg(lv) × 0.6`, then `hurt()` × `rpg:dmgx` (level-offset scaling, ≈1). Hit tests (from bosses.js): `inCircle` 2-D radius & |dy|<4; `inLine` along −0.5..L, half-width w/2+0.3; `inCone` R with **±45°** half angle. Targets = players (+ jujak decoys) within 64. Telegraphs are ground decals (`circle_<col>` outline + `fill_<col>` filling over cast) spawned as `rpg:fx` entities; on resolve a style hit-FX (dungeon style: brute/undead/water/nature/fox/dokkaebi/drought/knight from dungeon name regex).
`lock` = Slowness VII applied to the caster (roots it).

| skill | users | range (min–max) | telegraph & shape | cast → hit (ticks) | damage | extra | lock | dur |
|---|---|---|---|---|---|---|---|---|
| charge | 20 | 3–12 | red line from mob to target, length min(12, dist+3), width 2.4 | 14 → mob teleports along line in 5 steps (1 t each), hit at 17 | base×1.5 | kb 1.4, up 0.4 | none | 22 |
| leap | 10 | 3–10 | red circle r 2.6 on target's position (snapshot) | 16 → mob teleports onto centre, instant hit | base×1.4 | up 0.6, kb 0.8 from centre; green dust | none | 22 |
| poison | 12 | 0–6 | green cone R 6, ±45° in facing dir | 12 | base×0.7 | Poison II 80 t (4 s); poison beam/bubbles FX | 20 | 20 |
| shoot_arrow / shoot_spear / shoot_feather | 5 / 7 / 6 | 4–18 | red line 18 long, width 1.4 toward target | 12 → projectile FX (arrow3d / spear3d model / red feather shot), hit at 16 | base×1.2 | kb 0.5 | 18 | 18 |
| web | 6 | 2–12 | white circle r 2.6 on target | 12 | base×0.5 | Slowness IV 80 t; ink splat 60 t | 14 | 16 |
| explode | 4 | 0–3.5 | red circle r 3.6 on self, red sparks every 6 t | 26 | base×3.0 | kb 1.6 up 0.6; **mob kills itself** | 30 | 30 |
| heal | 6 | 0–16 | none (skill anim only) | 16 | — | +20 % max HP to every rpg_mob within 9 (incl. self) | 20 | 20 |
| slam | 31 | 0–4 | red circle r 4.2 on self | 18 | base×1.5 | up 0.7, kb 1 | 24 | 22 |
| fireball | 17 | 3–16 | red circle r 2.8 on target; fireball rain FX at t10 | 20 | base×1.6 | sets on fire 3 s | 20 | 22 |
| blink | 14 | 2–14 | dark smoke puff only (no decal) | teleport at 6 to 2.2 blocks *behind target's view*, claw hit at 10 | base×1.3 | single target only, must be <4 from landing | none | 14 |
| drain | 5 | 1–8 | none; void beam each pulse | pulses at 8/13/18/23 if target ≤9 | 4×base×0.4 | heals self the same each pulse | 30 | 30 |
| freeze | 11 | 2–14 | blue circle r 3 on target | 18 | base×1.2 | Slowness III 60 t; ice cluster | 20 | 22 |
| root | 3 | 2–14 | green circle r 2.6 on target | 16 | base×0.8 | Slowness 251 (full stop) 40 t; vine model | 18 | 20 |
| howl | 1 (drum_dokkaebi) | 0–16 | none; white nova + wolf howl at t10 | 10 | — | Speed II + Strength I 200 t to rpg_mob within 12 | 20 | 22 |
| sandstorm | 1 (sand_golem) | 0–5 | gold circle r 5 on self + sand tornado | 16 | base×1.0 | Blindness 60 t, kb 1.2 | 24 | 24 |
| (none) | 19 | — | melee only | — | — | — | — | — |

Avoid methods: circle skills → step out of decal before fill completes (12–20 t); line skills → sidestep (width 1.4–2.4); cone → get behind/out of 6; blink/drain/heal/howl have no dodge decal (blink is dodged only by moving >4 blocks during the 10 t window).

### A4. Templates (RP) — all 178 have their own geometry & texture, but share per-template animation + controller
Each mob: `geometry.rpg.m_<key>` (512×64 or 512×128 atlas, own texture `textures/entity/mobs/m_<key>`), `scripts.scale` per mob, animations from `animation.rpg.mob.<tmpl>.{idle,walk,attack,skill}`; controller `move` (idle↔walk on `q.modified_move_speed > 0.05`) and `act` (skill when `rpg:sk`, attack when `rpg:atk`). Plus HP-bar geometry. No death/hurt/special anims.

| template | n | canonical bones (all members) | size h×w (blocks) | scale | cubes | animations |
|---|---|---|---|---|---|---|
| bespoke:slime | 3 | root, body (+tentacles/orbit on chaos_blob) | 0.53–3.03 × 0.46–1.8 | 0.77–1.73 | 10–47 | idle squash-breathe; walk = hop (y bounce + squash); attack 0.5 s squash-lunge; skill 1.0 s spin 720° + swell ×1.3 |
| bespoke:quad | 30 | root, body, head, leg_fl/fr/bl/br, tail, wing_l/r (wings empty on most), jaw on 9 | 0.45–4.21 × 0.52–1.8 | 0.86–1.76 | 14–111 | idle head/tail sway; walk diagonal-gait legs ±30°; attack 0.5 s head-butt/bite; skill 1.0 s rear-up (body −28°, +3 y, front legs up) |
| bespoke:flyer | 19 | root, body, head, wing_l/r, leg_l/r, tail (+wing tips, arms on harpy) | 0.71–3.93 × 0.52–1.8 | 0.70–2.01 | 16–139 | idle/walk wings flap ±40–50° with body bob at +8 px; attack 0.5 s forward dive peck; skill 1.0 s wings spread 70° + rear back |
| bespoke:biped | 87 | root, body, head, arm_l/r, leg_l/r, wing_l/r, tail (+weapon 53, shield 10, fore/shin on some) | 0.79–4.21 × 0.51–1.8 | 0.74–1.62 | 12–154 | idle breathe; walk legs ±32°, arms ±28°; attack 0.55 s right-arm overhead swing (−130°) with body twist; skill 1.0 s both arms raised −160° and body +1 (generic "cast/roar") |
| bespoke:spider | 15 | root, body, head, leg_l1-4/r1-4, claw_l/r, tail | 0.42–2.4 × 0.46–1.8 | 0.61–1.68 | 24–116 | idle claw/tail sway; walk 8-leg ripple; attack 0.5 s claw pinch + tail sting; skill 1.0 s rear up + tail strike |
| bespoke:wisp | 15 | root, body (+rings/tentacles/arms on some) | 0.91–3.68 × 0.53–1.8 | 0.83–1.41 | 9–141 | idle float +4 px & spin 60°/s; walk tilt 15° spin 120°/s; attack 0.5 s pulse ×1.4; skill 1.0 s swell ×1.8 + spin 1080° |
| bespoke:serpent | 4 | root, seg_1-5, head (+jaw, hood) | 0.51–1.8 × 0.61–1.27 | 1.01–1.53 | 17–86 | idle/walk sine wave along segments; attack 0.5 s head strike; skill 1.0 s rear tail + head |
| sample:troll | 1 (moss_troll) | `geometry.rpg.s_troll`, 37-bone rig (club, jaw, ears, chains…) | 3.4 × 1.6 | 1.0 | — | hand-animated idle 3.6 s, walk 1.4 s, attack 2.0 s, skill 1.6 s |
| sample:skeleton | 1 (dead_traveler) | `s_skeleton` (sword, buckler, jaw) | 2 × 0.7 | 1.0 | — | idle 2.5, walk 1, attack 1.25, skill 0.67 s |
| sample:templar | 1 (fallen_templar) | `s_templar` (bipedHead/Arms/Legs) | 2 × 0.7 | 1.0 | — | simple procedural idle/walk, attack/skill 1.0 s arm swings |
| sample:golem | 1 (redstone_golem) | `s_golem` (fingers, core) | 3.2 × 1.8 | 1.0 | — | idle 5 s, walk 2.25, attack 1.0, skill 1.2 s |
| sample:succubus | 1 (succubus) | `s_succubus` (wings, tail chain, hair) | 2 × 0.7 | 1.0 | — | idle 6, walk 1, attack 1.0, skill 0.75 s |
Collision box = table `w × h` exactly. Also 3 non-table `m_ore_copper/iron/silver` (rpg_ore, no melee) exist.

### A5. Spawning & dungeon membership
- 50 `DUNGEONS` (key, level band, radius 24–25, max 10/11, regen 120–600 s, optional field boss). Each dungeon's default mob pool = table rows with that `dungeon` and no `rg` (exactly 3 per dungeon; the anchor `mobs` lists add the regional rows, so some anchors run 4–6 kinds).
- World uses **143 `WORLD_ANCHORS`** (map-placed spawners): radius 31–48, **max 14–22**, 6–8 sub-points `pts` (mobs spawn near point i%len), regen 96–600 s, optional `lvBand` (outpost/extra dungeons re-level mobs keeping their slot `s` 0–3 position in band), optional custom `mobs` list, optional `bossType` / `noBoss`. The 28 `rg` mobs (regional: desert, snow, east, island, north_farm, south_red, coast_mtn, worldtree) only appear through anchor lists.
- Spawner: weighted random pick (weights 1), one spawn/tick, ≤16/s globally; regional cap 70 mobs/96 blocks; slots scale +20 % per extra player in range (up to ×2.4 at 8 players, cap 30). Players beyond radius×1.7 → mobs despawned (slot state kept). Leash: mobs leaving range teleported back.
- Field/dungeon boss: when a player is inside the spawner radius, spawns `__rpgDungeonBoss.of(dungeon)` (db_ boss) else legacy `DUNGEONS.boss`/`bossType`; respawn `bossCd` (default 45 min) after death.
- Boss minions (summon) get tag `boss_add` (always angry) and level = boss lv − 2.

### A6. Full mob list (178)
Columns: `E` = elite; `home dungeon` = table dungeon (rg = regional, anchor-only); `also in` = WORLD_ANCHORS spawners that list it explicitly; `dboss link` = boss whose dungeon pool (dng) or summon list (sum) uses it; `h×w` = collision/visual size in blocks; `scale` = RP render scale; `cubes` = geometry cube count; `family` = proposed family (A7).

| # | key | 이름 | lv | tmpl | skill | E | home dungeon | also in (anchor spawners) | dboss link | h×w | scale | cubes | family |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | green_slime | 초록 슬라임 | 1 | slime | - |  | meadow |  | meadow(dng) meadow(sum) | 0.53×0.46 | 0.77 | 10 | F01 |
| 2 | horn_rabbit | 뿔토끼 | 3 | quad | leap |  | meadow |  | meadow(dng) | 0.89×0.52 | 0.86 | 21 | F02 |
| 3 | honey_bee | 꿀벌 | 6 | flyer | poison |  | meadow |  | meadow(dng) | 0.71×0.52 | 0.7 | 26 | F07 |
| 4 | shroom | 독버섯 정령 | 1 | biped | poison |  | shroom_cave |  | shroom_cave(dng) shroom_cave(sum) | 0.84×0.53 | 0.86 | 16 | F30 |
| 5 | spore_beetle | 포자 딱정벌레 | 3 | spider | poison |  | shroom_cave | x_cave_46 | shroom_cave(dng) shroom_cave(sum) | 0.53×0.46 | 0.77 | 30 | F07 |
| 6 | shroom_goblin | 버섯모자 고블린 | 6 | biped | - |  | shroom_cave |  | shroom_cave(dng) | 1.02×0.62 | 0.74 | 21 | F22 |
| 7 | river_crab | 개울 게 | 8 | spider | - |  | brook |  |  | 0.42×0.65 | 0.61 | 33 | F08 |
| 8 | moss_turtle | 이끼 거북 | 10 | quad | - |  | brook |  |  | 0.76×0.53 | 0.88 | 27 | F04 |
| 9 | brown_bear | 갈색 곰 | 13 | quad | slam |  | brook |  |  | 0.96×0.59 | 0.98 | 33 | F04 |
| 10 | bandit | 산적 | 8 | biped | - |  | bandit_camp |  |  | 1.62×0.54 | 0.88 | 18 | F22 |
| 11 | bandit_archer | 산적 궁수 | 10 | biped | shoot_arrow |  | bandit_camp | x_wood_38 rx_20 |  | 1.82×0.57 | 0.88 | 31 | F24 |
| 12 | bandit_mage | 떠돌이 주술사 | 13 | biped | fireball |  | bandit_camp | x_web_20 x_wood_38 mine_08 |  | 2.07×0.55 | 0.89 | 33 | F26 |
| 13 | rock_lizard | 바위 도마뱀 | 15 | quad | - |  | wolf_valley |  | wolf_valley(dng) | 0.45×0.54 | 0.9 | 36 | F05 |
| 14 | valley_eagle | 협곡 독수리 | 18 | flyer | leap |  | wolf_valley | x_nether_39 rx_20 | wolf_valley(dng) x_nether_39(dng) x_nether_39(sum) | 0.94×1.48 | 0.91 | 29 | F11 |
| 15 | moss_troll | 이끼 동굴 트롤 | 20 | sample:troll | slam |  | wolf_valley | mine_11 rx_20 | wolf_valley(dng) | 3.4×1.6 | 1.0 | 0 | F19 |
| 16 | mine_zombie | 광부 좀비 | 15 | biped | - |  | old_mine | x_ruin_32 x_ruin_41 x_cave_46 x_desert_53 x_ruin_60 mine_03 mine_08 mine_11 | old_mine(dng) out_coast(dng) out_coast(sum) | 1.71×0.55 | 0.9 | 17 | F23 |
| 17 | rock_crab | 바위 게 | 16 | spider | slam |  | old_mine | x_ruin_32 x_ruin_41 x_desert_53 x_ruin_54 mine_03 mine_08 mine_11 | old_mine(dng) out_coast(dng) | 0.79×0.57 | 0.81 | 27 | F08 |
| 18 | coal_golem | 석탄 골렘 | 18 | biped | slam |  | old_mine | x_nether_39 x_ruin_40 x_cave_46 x_ruin_54 x_ruin_60 mine_03 mine_08 mine_11 rx_20 | old_mine(dng) x_nether_39(dng) x_nether_39(sum) out_coast(dng) out_coast(sum) | 1.44×1.09 | 1.0 | 12 | F16 |
| 19 | goblin_grunt | 고블린 졸병 | 22 | biped | - |  | goblin_cave |  | goblin_cave(dng) goblin_cave(sum) | 0.87×0.51 | 0.78 | 30 | F22 |
| 20 | goblin_bomber | 고블린 폭탄병 | 27 | biped | explode |  | goblin_cave | x_nether_39 | goblin_cave(dng) goblin_cave(sum) x_nether_39(dng) x_nether_39(sum) | 0.79×0.52 | 0.79 | 28 | F15 |
| 21 | goblin_shaman | 고블린 주술사 | 29 | biped | heal |  | goblin_cave |  | goblin_cave(dng) goblin_cave(sum) | 0.97×0.55 | 0.84 | 39 | F28 |
| 22 | nest_spider | 둥지 거미 | 25 | spider | web |  | spider_nest | x_web_20 x_cave_34 |  | 0.7×0.77 | 0.93 | 30 | F09 |
| 23 | venom_spider | 독거미 | 27 | spider | poison |  | spider_nest | x_web_25 x_cave_65 mine_03 |  | 0.64×0.77 | 0.93 | 24 | F07 |
| 24 | web_weaver | 거미줄 직조자 | 29 | spider | web |  | spider_nest | x_web_20 x_web_25 |  | 1.12×1.18 | 1.08 | 44 | F09 |
| 25 | swamp_frog | 늪 두꺼비 | 30 | quad | leap |  | swamp | x_ruin_32 x_ruin_54 |  | 0.54×0.62 | 0.94 | 24 | F01 |
| 26 | bog_zombie | 늪 좀비 | 31 | biped | - |  | swamp |  |  | 1.8×0.58 | 0.95 | 20 | F23 |
| 27 | plague_mosquito | 역병 모기 | 32 | flyer | drain |  | swamp | x_web_25 x_ruin_27 |  | 0.71×1.08 | 0.77 | 25 | F07 |
| 28 | orc_warrior | 오크 전사 | 30 | biped | - |  | orc_outpost |  | orc_outpost(dng) orc_outpost(sum) | 2.02×0.86 | 0.99 | 27 | F22 |
| 29 | war_boar | 전투 멧돼지 | 31 | quad | charge |  | orc_outpost | x_wood_21 x_wood_38 | orc_outpost(dng) orc_outpost(sum) | 1.14×0.62 | 1.04 | 30 | F03 |
| 30 | orc_shaman | 오크 주술사 | 31 | biped | heal |  | orc_outpost |  | orc_outpost(dng) orc_outpost(sum) | 1.86×0.74 | 0.95 | 39 | F28 |
| 31 | plague_rat | 역병 쥐 | 33 | quad | poison |  | ruined_village | x_ruin_0 x_ruin_40 x_ruin_41 x_ruin_60 mine_05 | ruined_village(dng) ruined_village(sum) | 0.5×0.58 | 0.97 | 25 | F07 |
| 32 | scarecrow | 허수아비 | 34 | biped | fireball |  | ruined_village | x_ruin_0 x_ruin_27 x_desert_53 | ruined_village(dng) ruined_village(sum) | 1.95×1.19 | 0.97 | 31 | F26 |
| 33 | village_ghost | 마을 유령 | 35 | biped | blink |  | ruined_village | x_ruin_7 x_ruin_27 x_ruin_40 x_ruin_56 x_desert_64 rx_19 | ruined_village(dng) ruined_village(sum) | 1.75×0.59 | 0.98 | 15 | F29 |
| 34 | goblin_knight | 고블린 기사 | 33 | biped | - |  | goblin_fortress | x_cave_6 x_wood_19 x_stone_33 x_cave_34 x_cave_65 mine_05 rx_12 rx_13 |  | 1.05×0.57 | 0.87 | 24 | F22 |
| 35 | goblin_engineer | 고블린 공병 | 35 | biped | explode |  | goblin_fortress | x_wood_19 x_wood_21 mine_02 mine_04 mine_05 mine_10 |  | 0.94×0.58 | 0.88 | 29 | F15 |
| 36 | goblin_ogre | 고블린 오우거 | 35 | biped | slam |  | goblin_fortress | x_cave_6 x_stone_33 x_cave_34 x_cave_65 mine_02 mine_04 mine_05 mine_10 |  | 1.96×1.37 | 1.22 | 24 | F19 |
| 37 | dokkaebi_fire | 도깨비불 | 36 | wisp | explode |  | temple | x_holy_10 x_ruin_56 rx_12 | temple(dng) | 1.08×0.59 | 0.99 | 12 | F15 |
| 38 | maiden_ghost | 원귀 | 37 | biped | blink |  | temple | x_ruin_7 x_ruin_56 rx_12 rx_13 rx_19 | temple(dng) | 1.82×0.59 | 0.99 | 21 | F29 |
| 39 | lantern_golem | 석등 골렘 | 38 | biped | slam |  | temple | x_ruin_0 x_ruin_7 mine_04 mine_10 rx_10 rx_13 rx_19 | temple(dng) | 2.37×1.09 | 1.25 | 16 | F16 |
| 40 | gold_toad | 금두꺼비 | 36 | quad | - |  | dokkaebi_market | x_wood_19 |  | 0.63×0.59 | 0.99 | 18 | F01 |
| 41 | lantern_spirit | 청사초롱 정령 | 37 | wisp | fireball |  | dokkaebi_market | x_wood_21 rx_12 |  | 0.92×0.53 | 0.89 | 9 | F15 |
| 42 | drum_dokkaebi | 북치기 도깨비 | 38 | biped | howl |  | dokkaebi_market | x_wood_19 x_wood_21 x_wood_30 rx_13 rx_19 |  | 2.37×0.87 | 1.1 | 25 | F28 |
| 43 | red_fox | 붉은 여우 | 39 | quad | blink |  | bamboo | rx_08 | bamboo(dng) | 0.81×0.61 | 1.01 | 18 | F02 |
| 44 | bamboo_viper | 대숲 독사 | 40 | serpent | poison |  | bamboo | rx_08 | bamboo(dng) | 0.51×0.61 | 1.01 | 17 | F06 |
| 45 | bamboo_bear | 대숲 곰 | 40 | quad | slam |  | bamboo | rx_11 rx_18 | bamboo(dng) | 1.29×0.67 | 1.12 | 14 | F04 |
| 46 | paper_ghost | 부적 귀신 | 40 | biped | blink |  | fox_shrine | rx_08 |  | 1.97×0.62 | 1.01 | 21 | F29 |
| 47 | stone_fox | 석상 여우 | 40 | quad | slam |  | fox_shrine | x_holy_10 mine_04 mine_10 rx_08 rx_18 |  | 1.42×0.64 | 1.07 | 20 | F02 |
| 48 | fox_priestess | 여우 무녀 | 40 | biped | fireball |  | fox_shrine | x_holy_10 rx_11 rx_18 |  | 1.99×0.61 | 1.02 | 33 | F26 |
| 49 | mist_jelly | 물안개 해파리 | 42 | wisp | freeze |  | lake | rx_10 rx_11 | lake(dng) lake(sum) | 1.07×0.56 | 0.93 | 24 | F13 |
| 50 | kappa | 갓파 | 42 | biped | leap |  | lake | x_nether_31 rx_10 | lake(dng) lake(sum) | 1.48×0.61 | 0.99 | 27 | F30 |
| 51 | armor_crab | 갑옷 게 | 43 | spider | slam |  | lake | x_nether_31 | lake(dng) lake(sum) | 0.93×1.26 | 1.15 | 39 | F08 |
| 52 | reed_heron | 왜가리 | 42 | flyer | shoot_feather |  | reed_marsh | rx_10 rx_11 |  | 1.54×1.44 | 1.03 | 17 | F10 |
| 53 | marsh_croc | 늪 악어 | 43 | quad | charge |  | reed_marsh |  |  | 0.69×0.84 | 1.2 | 50 | F05 |
| 54 | mud_golem | 진흙 골렘 | 43 | biped | slam |  | reed_marsh |  |  | 2.14×1.38 | 1.26 | 25 | F16 |
| 55 | night_owl | 밤 부엉이 | 44 | flyer | shoot_feather |  | moon_forest | x_forest_2 sv_flooded rx_15 | moon_forest(dng) | 1.37×0.57 | 0.95 | 16 | F10 |
| 56 | moon_stag | 달빛 사슴 | 45 | quad | charge |  | moon_forest | x_forest_1 x_forest_2 sv_flooded | moon_forest(dng) | 2.4×0.76 | 1.16 | 36 | F03 |
| 57 | treant | 고목 정령 | 46 | biped | root |  | moon_forest | rx_09 | moon_forest(dng) | 3.65×1.63 | 1.55 | 36 | F30 |
| 58 | flower_spirit | 꽃 정령 | 45 | biped | heal |  | fairy_forest | x_forest_1 x_forest_2 sv_flooded rx_15 |  | 1.53×0.71 | 0.95 | 32 | F28 |
| 59 | elf_guard | 엘프 수비병 | 45 | biped | shoot_spear |  | fairy_forest | x_forest_1 sv_flooded rx_09 |  | 2.04×0.65 | 1.06 | 29 | F25 |
| 60 | elf_archer | 엘프 궁수 | 46 | biped | shoot_arrow |  | fairy_forest | x_forest_2 rx_09 rx_17 |  | 1.97×0.64 | 1.07 | 29 | F24 |
| 61 | skeleton_soldier | 해골 병사 | 47 | biped | - |  | crystal_tomb | x_cave_8 x_cave_11 x_web_49 x_desert_64 mine_01 mine_02 mine_07 rx_17 rx_18 | crystal_tomb(dng) spare_bonehound(sum) | 1.93×0.65 | 1.08 | 29 | F23 |
| 62 | crystal_spider | 수정 거미 | 49 | spider | web |  | crystal_tomb | x_cave_4 x_cave_8 x_cave_11 x_cave_12 x_cave_16 x_stone_33 x_cave_35 x_web_49 mine_07 mine_12 | crystal_tomb(dng) | 1.35×1.14 | 1.24 | 26 | F09 |
| 63 | crystal_golem | 수정 골렘 | 51 | biped | slam |  | crystal_tomb | x_cave_4 x_wood_14 x_cave_16 x_stone_33 x_cave_35 x_stone_44 x_ruin_47 mine_06 | crystal_tomb(dng) | 2.7×1.67 | 1.47 | 21 | F16 |
| 64 | dead_traveler | 죽은 여행자 | 49 | sample:skeleton | charge |  | catacomb | x_cave_4 x_cave_8 x_cave_12 x_cave_16 x_cave_35 x_ruin_47 mine_01 mine_02 mine_06 mine_07 mine_12 rx_15 |  | 2×0.7 | 1.0 | 0 | F20 |
| 65 | crypt_keeper | 묘지기 사제 | 49 | biped | heal |  | catacomb | x_cave_4 x_cave_11 x_cave_12 x_cave_16 x_ruin_47 x_desert_64 mine_06 mine_07 mine_12 rx_15 |  | 1.99×0.66 | 1.08 | 30 | F28 |
| 66 | coffin_mimic | 관 미믹 | 50 | biped | leap |  | catacomb | x_cave_6 x_cave_8 x_cave_11 x_cave_35 x_desert_64 mine_06 mine_12 rx_14 |  | 1.9×0.95 | 1.14 | 30 | F30 |
| 67 | zealot | 광신도 | 54 | biped | fireball |  | cathedral | sv_cavegate rx_09 | cathedral(dng) cathedral(sum) | 2.21×0.77 | 1.1 | 25 | F26 |
| 68 | gargoyle | 가고일 | 55 | flyer | slam |  | cathedral | x_ruin_47 sv_mesa | cathedral(dng) cathedral(sum) | 1.87×1.8 | 1.33 | 35 | F11 |
| 69 | cursed_armor | 저주받은 갑옷 | 56 | biped | charge |  | cathedral | rx_05 | cathedral(dng) cathedral(sum) | 2.58×1.01 | 1.28 | 32 | F20 |
| 70 | fallen_templar | 타락한 템플러 | 54 | sample:templar | charge |  | cursed_keep | sv_cavegate |  | 2×0.7 | 1.0 | 0 | F20 |
| 71 | banshee | 밴시 | 54 | biped | freeze |  | cursed_keep | sv_cavegate |  | 2.28×0.66 | 1.1 | 30 | F29 |
| 72 | dark_knight | 흑기사 | 56 | biped | charge |  | cursed_keep | sv_cavegate |  | 2.58×1.18 | 1.28 | 38 | F20 |
| 73 | vulture | 독수리 | 57 | flyer | leap |  | desert | x_nether_48 x_desert_50 rx_14 |  | 1.48×1.8 | 1.12 | 34 | F11 |
| 74 | sand_scorpion | 모래 전갈 | 59 | spider | poison |  | desert | x_desert_13 x_nether_48 sv_lavawell sv_niche rx_14 rx_16 | out_desert(sum) x_desert_13(dng) | 1.78×1.19 | 1.29 | 50 | F08 |
| 75 | sand_golem | 모래 골렘 | 61 | biped | sandstorm |  | desert | x_desert_13 x_desert_50 sv_lavawell sv_niche sv_mesa rx_16 | x_desert_13(dng) | 2.61×1.76 | 1.42 | 33 | F16 |
| 76 | scarab | 스카라베 | 57 | spider | - |  | pyramid | x_nether_48 sv_lavawell sv_niche rx_14 rx_16 | out_desert(sum) pyramid(dng) pyramid(sum) | 0.52×0.75 | 0.9 | 27 | F07 |
| 77 | mummy | 미라 | 59 | biped | drain |  | pyramid | x_desert_13 x_nether_48 x_desert_50 sv_lavawell sv_niche rx_16 | pyramid(dng) pyramid(sum) x_desert_13(dng) | 2.06×0.69 | 1.12 | 26 | F27 |
| 78 | anubis_guard | 아누비스 경비병 | 61 | biped | shoot_spear |  | pyramid | x_desert_13 x_desert_50 | pyramid(dng) pyramid(sum) x_desert_13(dng) | 3.01×1.03 | 1.31 | 34 | F25 |
| 79 | lava_slime | 용암 슬라임 | 62 | slime | fireball | E | volcano |  |  | 1.64×1 | 1.14 | 28 | F01 |
| 80 | fire_lizard | 화염 도마뱀 | 63 | quad | fireball | E | volcano | x_desert_42 x_stone_44 |  | 1.88×1.27 | 1.26 | 94 | F06 |
| 81 | magma_golem | 화염 골렘 | 65 | biped | fireball | E | volcano | x_desert_42 sv_mesa |  | 4.19×1.8 | 1.55 | 60 | F17 |
| 82 | redstone_golem | 적석 골렘 | 63 | sample:golem | slam |  | lava_cave | x_cave_12 mine_09 sv_mesa | spare_bronze(sum) | 3.2×1.8 | 1.0 | 0 | F17 |
| 83 | fire_salamander | 불도롱뇽 | 63 | serpent | fireball | E | lava_cave | x_desert_42 |  | 0.87×1.16 | 1.32 | 63 | F06 |
| 84 | magma_knight | 용암 기사 | 65 | biped | charge | E | lava_cave | x_desert_42 rx_05 |  | 3.98×1.57 | 1.33 | 59 | F20 |
| 85 | ice_imp | 얼음 임프 | 67 | biped | freeze | E | ice_canyon |  | x_ice_43(sum) | 1.94×1.3 | 0.99 | 61 | F26 |
| 86 | polar_bear | 북극곰 | 68 | quad | slam | E | ice_canyon |  |  | 2.16×1.15 | 1.34 | 68 | F04 |
| 87 | yeti | 예티 | 70 | biped | slam | E | ice_canyon | mine_09 |  | 3.65×1.8 | 1.53 | 93 | F19 |
| 88 | ice_wisp | 얼음 정령불 | 67 | wisp | freeze | E | frost_fort |  | x_ice_43(sum) | 1.82×1.04 | 0.99 | 38 | F13 |
| 89 | frost_mage | 서리 마법사 | 68 | biped | freeze | E | frost_fort |  |  | 2.89×1.23 | 1.17 | 68 | F26 |
| 90 | frost_knight | 서리 기사 | 70 | biped | freeze | E | frost_fort | mine_09 | x_ice_43(sum) | 3.75×1.67 | 1.36 | 66 | F21 |
| 91 | jellyfish | 해파리 | 71 | wisp | freeze | E | deep_cave | x_nether_31 x_desert_57 rx_07 | deep_cave(dng) spare_crab(sum) | 2.03×0.98 | 1.07 | 71 | F13 |
| 92 | deep_crab | 심해 게 | 72 | spider | slam | E | deep_cave | x_desert_57 rx_07 | deep_cave(dng) spare_crab(sum) | 1.66×1.8 | 1.31 | 73 | F08 |
| 93 | drowned_diver | 익사한 잠수부 | 75 | biped | shoot_spear | E | deep_cave | rx_01 rx_03 | deep_cave(dng) | 3.19×1.6 | 1.26 | 62 | F25 |
| 94 | pirate_parrot | 해적 앵무새 | 71 | flyer | shoot_feather | E | shipwreck | x_nether_31 x_desert_57 | out_island(sum) | 1.75×1.75 | 0.95 | 53 | F10 |
| 95 | skeleton_pirate | 해골 해적 | 72 | biped | - | E | shipwreck | x_desert_57 | out_island(sum) | 2.98×0.99 | 1.19 | 67 | F23 |
| 96 | barnacle_golem | 따개비 골렘 | 75 | biped | slam | E | shipwreck |  | spare_crab(sum) | 3.95×1.8 | 1.56 | 66 | F17 |
| 97 | poison_frog | 독개구리 | 76 | quad | poison | E | jungle |  |  | 1.11×1.16 | 1.21 | 47 | F01 |
| 98 | man_eater | 식인 식물 | 77 | biped | root | E | jungle | rx_06 |  | 3.28×1.58 | 1.39 | 92 | F30 |
| 99 | jungle_panther | 밀림 표범 | 78 | quad | blink | E | jungle | rx_04 rx_06 | spare_lion(sum) | 1.86×0.81 | 1.35 | 92 | F02 |
| 100 | relic_spirit | 유물 정령 | 76 | wisp | blink | E | ruins | mine_09 mine_13 rx_01 rx_03 | ruins(dng) ruins(sum) | 2.13×1.28 | 1.03 | 51 | F14 |
| 101 | ancient_snake | 고대 뱀 | 77 | serpent | poison | E | ruins | rx_01 rx_03 rx_06 | ruins(dng) ruins(sum) | 1.26×1.15 | 1.46 | 71 | F06 |
| 102 | stone_guardian | 석상 수호자 | 78 | biped | slam | E | ruins | mine_13 rx_01 rx_03 rx_04 rx_06 | ruins(dng) ruins(sum) | 4.2×1.8 | 1.28 | 80 | F17 |
| 103 | wailing_ghost | 통곡하는 유령 | 79 | biped | freeze | E | dead_plain | x_hi_east2 rx_04 | dead_plain(dng) dead_plain(sum) | 3.11×1.04 | 1.23 | 92 | F29 |
| 104 | skeleton_mage | 해골 마법사 | 80 | biped | fireball | E | dead_plain |  | dead_plain(dng) dead_plain(sum) | 3.39×1.08 | 1.23 | 136 | F27 |
| 105 | death_knight | 데스 나이트 | 81 | biped | charge | E | dead_plain |  | dead_plain(dng) dead_plain(sum) | 4.21×1.67 | 1.48 | 125 | F21 |
| 106 | skull_swarm | 해골 떼 | 79 | wisp | explode | E | bone_tower | rx_04 | spare_bonehound(sum) | 1.69×1.29 | 0.98 | 87 | F15 |
| 107 | bone_spider | 뼈 거미 | 80 | spider | web | E | bone_tower |  | spare_bonehound(sum) | 2.2×1.8 | 1.42 | 116 | F09 |
| 108 | bone_golem | 뼈 골렘 | 81 | biped | slam | E | bone_tower |  |  | 4.21×1.8 | 1.51 | 132 | F17 |
| 109 | imp | 임프 | 82 | biped | blink | E | rift | x_hi_web | rift(dng) rift(sum) spare_gatekeeper(sum) | 1.62×1.11 | 1.06 | 81 | F29 |
| 110 | succubus | 서큐버스 | 82 | sample:succubus | drain |  | rift | x_hi_web | rift(dng) rift(sum) | 2×0.7 | 1.0 | 0 | F27 |
| 111 | demon_bat | 악마 박쥐 | 84 | flyer | fireball | E | rift |  | rift(dng) rift(sum) | 2.97×1.8 | 1.52 | 87 | F12 |
| 112 | hell_priest | 지옥 사제 | 82 | biped | fireball | E | demon_castle |  | spare_gatekeeper(sum) | 3.67×1.31 | 1.25 | 103 | F27 |
| 113 | demon_guard | 악마 근위병 | 82 | biped | slam | E | demon_castle | x_hi_web | spare_gatekeeper(sum) | 4.19×1.8 | 1.4 | 125 | F19 |
| 114 | succ_gargoyle | 지옥 가고일 | 84 | flyer | slam | E | demon_castle | x_hi_east2 x_hi_web |  | 3.08×1.8 | 1.65 | 96 | F11 |
| 115 | wind_spirit | 바람 정령 | 84 | wisp | blink | E | storm_plateau | x_desert_29 | spare_storm(sum) | 1.59×1.76 | 1.15 | 82 | F14 |
| 116 | storm_eagle | 폭풍 독수리 | 85 | flyer | shoot_feather | E | storm_plateau | x_hi_east1 | spare_storm(sum) spare_thunderbird(sum) | 3.17×1.8 | 1.47 | 102 | F10 |
| 117 | storm_titanling | 폭풍 거인족 | 86 | biped | slam | E | storm_plateau |  |  | 4.19×1.8 | 1.04 | 95 | F18 |
| 118 | cloud_spirit | 구름 정령 | 84 | wisp | freeze | E | sky_isle |  |  | 2.07×1.8 | 1.21 | 102 | F13 |
| 119 | sky_serpent | 하늘 뱀 | 85 | serpent | blink | E | sky_isle | x_hi_east1 |  | 1.8×1.27 | 1.53 | 86 | F06 |
| 120 | sky_knight | 천공 기사 | 86 | biped | charge | E | sky_isle | x_hi_east1 |  | 3.83×1.8 | 1.48 | 103 | F21 |
| 121 | giant_eagle | 거대 독수리 | 87 | flyer | leap | E | giant_valley |  | giant_valley(dng) spare_thunderbird(sum) | 3.09×1.8 | 1.68 | 86 | F11 |
| 122 | giant_boar | 거대 멧돼지 | 88 | quad | charge | E | giant_valley |  | giant_valley(dng) spare_lion(sum) | 3.49×1.49 | 1.76 | 81 | F03 |
| 123 | hill_giant | 언덕 거인 | 90 | biped | slam | E | giant_valley |  | giant_valley(dng) | 4.21×1.8 | 1.2 | 89 | F18 |
| 124 | kobold | 코볼트 | 87 | biped | shoot_spear | E | dragon_nest | x_hi_east1 | dragon_nest(dng) dragon_nest(sum) | 2.34×0.91 | 1.1 | 114 | F25 |
| 125 | drake | 드레이크 | 88 | quad | fireball | E | dragon_nest |  | dragon_nest(dng) dragon_nest(sum) | 2.87×1.7 | 1.69 | 111 | F05 |
| 126 | green_wyvern | 초록 와이번 | 90 | flyer | poison | E | dragon_nest |  | dragon_nest(dng) dragon_nest(sum) | 3.93×1.8 | 1.9 | 139 | F12 |
| 127 | star_spirit | 별의 정령 | 90 | wisp | blink | E | star_temple | rx_02 |  | 2.67×1.8 | 1.19 | 82 | F14 |
| 128 | star_owl | 별자리 부엉이 | 91 | flyer | shoot_feather | E | star_temple |  |  | 3.34×1.8 | 1.32 | 87 | F10 |
| 129 | astral_knight | 성좌 기사 | 93 | biped | charge | E | star_temple | x_hi_tree1 |  | 4.21×1.8 | 1.38 | 102 | F21 |
| 130 | hourglass_spirit | 모래시계 정령 | 90 | wisp | freeze | E | time_hall | rx_02 |  | 2.81×1.8 | 1.19 | 141 | F13 |
| 131 | clockwork_soldier | 태엽 병정 | 91 | biped | shoot_spear | E | time_hall | x_hi_tree1 | spare_bronze(sum) | 4.19×1.32 | 1.26 | 118 | F25 |
| 132 | clock_golem | 시계탑 골렘 | 93 | biped | slam | E | time_hall | x_hi_tree1 sv_thousand |  | 4.21×1.8 | 1.2 | 85 | F17 |
| 133 | void_spirit | 공허 정령 | 94 | wisp | blink | E | abyss |  | abyss(dng) | 3.57×1.79 | 1.41 | 115 | F14 |
| 134 | void_spider | 공허 거미 | 95 | spider | web | E | abyss |  | abyss(dng) | 2.4×1.8 | 1.68 | 89 | F09 |
| 135 | abyss_knight | 심연 기사 | 97 | biped | charge | E | abyss | sv_thousand | abyss(dng) | 4.21×1.8 | 1.38 | 127 | F21 |
| 136 | shadow_panther | 그림자 표범 | 94 | quad | blink | E | shadow_castle | x_hi_east2 |  | 2.7×0.88 | 1.47 | 87 | F02 |
| 137 | shadow_bat2 | 그림자 군체 | 95 | flyer | drain | E | shadow_castle | sv_thousand |  | 2.37×1.8 | 1.21 | 98 | F12 |
| 138 | shadow_golem | 그림자 골렘 | 97 | biped | slam | E | shadow_castle | x_hi_east2 sv_thousand |  | 4.2×1.8 | 1.52 | 81 | F18 |
| 139 | sky_guardian_wisp | 천공의 빛 | 97 | wisp | blink | E | sky | x_hi_tree1 |  | 2.78×1.8 | 1.36 | 94 | F14 |
| 140 | gold_dragonkin | 황금 용인 | 98 | biped | shoot_spear | E | sky |  |  | 4.2×1.48 | 1.28 | 88 | F25 |
| 141 | scale_golem | 용린 골렘 | 100 | biped | slam | E | sky |  |  | 4.19×1.8 | 1.62 | 75 | F18 |
| 142 | light_spirit | 빛의 정령 | 97 | wisp | heal | E | god_garden | x_hi_tree2 |  | 3.68×1.8 | 1.23 | 101 | F14 |
| 143 | holy_unicorn | 성스러운 일각수 | 98 | quad | charge | E | god_garden |  |  | 4.21×1.8 | 1.37 | 63 | F03 |
| 144 | seraph_guard | 수호 천사 | 100 | biped | charge | E | god_garden |  |  | 4.21×1.8 | 1.2 | 154 | F21 |
| 145 | doom_wraith | 종말의 망령 | 105 | biped | drain | E | end_land |  |  | 4.19×1.42 | 1.35 | 79 | F27 |
| 146 | end_drakeling | 종말 비룡 | 110 | flyer | fireball | E | end_land |  |  | 3.81×1.8 | 2.01 | 82 | F12 |
| 147 | doom_knight | 파멸의 기사 | 120 | biped | charge | E | end_land |  |  | 4.2×1.8 | 1.52 | 96 | F21 |
| 148 | chaos_blob | 혼돈 덩어리 | 105 | slime | blink | E | chaos_throne |  | chaos_throne(dng) chaos_throne(sum) | 3.03×1.8 | 1.73 | 47 | F01 |
| 149 | void_titan | 공허 거신 | 110 | biped | slam | E | chaos_throne |  | chaos_throne(dng) chaos_throne(sum) | 4.19×1.8 | 1.3 | 64 | F18 |
| 150 | chaos_lord_spawn | 혼돈의 사도 | 120 | biped | fireball | E | chaos_throne |  | chaos_throne(dng) chaos_throne(sum) | 4.2×1.68 | 1.28 | 106 | F27 |
| 151 | desert_kobold | 모래 코볼트 약탈꾼 | 33 | biped | - |  | desert (rg:desert) | out_desert | out_desert(dng) | 1.16×0.52 | 0.87 | 27 | F22 |
| 152 | sand_lizard | 사막 독도마뱀 | 34 | quad | poison |  | desert (rg:desert) | out_desert | out_desert(dng) | 0.53×0.55 | 0.92 | 45 | F05 |
| 153 | caravan_raider | 대상 약탈 궁수 | 35 | biped | shoot_arrow |  | desert (rg:desert) | out_desert | out_desert(dng) | 1.97×0.6 | 0.98 | 27 | F24 |
| 154 | snow_wolf | 굶주린 눈늑대 | 33 | quad | leap |  | ice_canyon (rg:snow) | out_snow | out_snow(dng) | 1.03×0.58 | 0.97 | 35 | F02 |
| 155 | frost_sprite | 눈보라 요정불 | 34 | wisp | freeze |  | ice_canyon (rg:snow) | out_snow x_ice_43 | out_snow(dng) x_ice_43(dng) | 0.91×0.87 | 0.83 | 40 | F13 |
| 156 | yeti_cub | 어린 설인 | 35 | biped | slam |  | ice_canyon (rg:snow) | out_snow | out_snow(dng) | 1.63×0.86 | 0.98 | 38 | F19 |
| 157 | ember_newt | 잿불 도롱뇽 | 33 | quad | fireball |  | volcano (rg:east) | out_east | out_east(dng) | 0.53×0.55 | 0.92 | 42 | F06 |
| 158 | ash_bat | 화산재 박쥐 | 34 | flyer | - |  | volcano (rg:east) | out_east | out_east(dng) | 1.08×1.02 | 0.78 | 25 | F12 |
| 159 | ash_monk | 재에 물든 파계승 | 35 | biped | charge |  | volcano (rg:east) | out_east | out_east(dng) | 1.8×0.63 | 0.98 | 21 | F20 |
| 160 | pirate_deckhand | 해적 견습 갑판원 | 33 | biped | - |  | shipwreck (rg:island) | out_island | out_island(dng) | 1.81×0.72 | 0.97 | 23 | F23 |
| 161 | coral_crab | 산호 게 | 34 | spider | slam |  | shipwreck (rg:island) | out_island | out_island(dng) | 0.8×0.84 | 0.87 | 43 | F08 |
| 162 | pirate_gunner | 해적 화약 사수 | 35 | biped | shoot_arrow |  | shipwreck (rg:island) | out_island | out_island(dng) | 2×0.6 | 0.98 | 24 | F24 |
| 163 | frost_wolf | 서리 갈기 늑대 | 42 | quad | leap |  | frost_fort (rg:snow) | x_ice_43 x_web_49 | x_ice_43(dng) | 1.45×0.65 | 1.08 | 39 | F02 |
| 164 | frost_spider | 서리 거미 | 42 | spider | web |  | frost_fort (rg:snow) | x_ice_43 x_web_49 mine_01 | x_ice_43(dng) | 1.02×0.87 | 1.04 | 38 | F09 |
| 165 | ice_shard_golem | 얼음 파편 골렘 | 43 | biped | slam |  | frost_fort (rg:snow) | x_ice_43 mine_01 | x_ice_43(dng) | 2.21×1.31 | 1.2 | 25 | F16 |
| 166 | river_raider | 강 하구 약탈자 | 47 | biped | - |  | lake (rg:north_farm) | x_wood_30 rx_17 | lake(dng) | 2.14×0.84 | 1.13 | 25 | F23 |
| 167 | raider_crossbow | 약탈자 석궁병 | 49 | biped | shoot_arrow |  | lake (rg:north_farm) | x_wood_30 | lake(dng) | 2.14×1.04 | 1.08 | 23 | F24 |
| 168 | river_croc | 약탈자의 하구 악어 | 50 | quad | charge |  | lake (rg:north_farm) | x_wood_30 | lake(dng) | 0.72×0.84 | 1.25 | 72 | F05 |
| 169 | red_hyena | 붉은 고원 하이에나 | 47 | quad | leap |  | crystal_tomb (rg:south_red) | x_stone_44 rx_17 | crystal_tomb(dng) | 1.21×0.65 | 1.08 | 34 | F02 |
| 170 | plateau_ogre | 고원 투석 오우거 | 50 | biped | slam |  | crystal_tomb (rg:south_red) | x_stone_44 | crystal_tomb(dng) | 2.32×1.43 | 1.3 | 29 | F19 |
| 171 | ram_rider | 산양 기수 | 62 | quad | charge | E | storm_plateau (rg:east) | x_wood_14 |  | 2.86×0.85 | 1.26 | 65 | F03 |
| 172 | gale_harpy | 돌풍 하피 전사 | 64 | flyer | shoot_feather | E | storm_plateau (rg:east) | x_wood_14 rx_05 |  | 2.3×1.8 | 1.21 | 50 | F10 |
| 173 | canyon_wyvern | 붉은 협곡 와이번 | 71 | flyer | fireball | E | giant_valley (rg:coast_mtn) | x_desert_29 rx_05 rx_07 | giant_valley(dng) | 2×1.8 | 1.42 | 63 | F12 |
| 174 | mountain_hunter | 산맥 사냥꾼 | 72 | biped | shoot_spear | E | giant_valley (rg:coast_mtn) | x_wood_14 x_desert_29 mine_13 rx_07 | giant_valley(dng) | 2.8×0.93 | 1.25 | 39 | F24 |
| 175 | cliff_ram | 절벽 큰뿔 산양 | 74 | quad | charge | E | giant_valley (rg:coast_mtn) | x_desert_29 mine_13 | giant_valley(dng) | 2.43×1.5 | 1.44 | 70 | F03 |
| 176 | bramble_beast | 가시덩굴 짐승 | 90 | quad | poison | E | fairy_forest (rg:worldtree) | x_hi_tree2 rx_02 |  | 2.56×0.99 | 1.65 | 71 | F04 |
| 177 | ancient_treant | 고대 수목 파수꾼 | 91 | biped | root | E | fairy_forest (rg:worldtree) | x_hi_tree2 rx_02 |  | 4.19×1.8 | 1.35 | 66 | F30 |
| 178 | elf_druid | 세계수 드루이드 | 92 | biped | heal | E | fairy_forest (rg:worldtree) | x_hi_tree2 |  | 2.86×0.97 | 1.39 | 51 | F28 |
### A7. Proposed families (30 families, every mob exactly once; sizes 5–8, mostly 6)
Observations behind the grouping: vanilla AI is identical for every mob, so today the *only* behavioural difference is the one script skill + template animation set + flying vs walking. Grouping therefore keys on (template body plan) × (skill mechanic) × (level tier) so one movement/attack pattern fits each family.

| family | members (lv, skill) | reason |
|---|---|---|
| F01 Bouncers (slimes & frogs) (6) | green_slime 초록 슬라임 L1 -; lava_slime 용암 슬라임 L62 fireball★; chaos_blob 혼돈 덩어리 L105 blink★; swamp_frog 늪 두꺼비 L30 leap; poison_frog 독개구리 L76 poison★; gold_toad 금두꺼비 L36 - | Squat hopping bodies (slime squash / quad frog); hop-in melee + one lob/leap; could share a 'hop-and-splash' pattern. |
| F02 Pouncers (canids, foxes, cats) (8) | horn_rabbit 뿔토끼 L3 leap; red_fox 붉은 여우 L39 blink; stone_fox 석상 여우 L40 slam; snow_wolf 굶주린 눈늑대 L33 leap; frost_wolf 서리 갈기 늑대 L42 leap; red_hyena 붉은 고원 하이에나 L47 leap; jungle_panther 밀림 표범 L78 blink★; shadow_panther 그림자 표범 L94 blink★ | Lean fast quads; leap/blink gap-closers — one 'circle, pounce, retreat' pattern. |
| F03 Chargers (hoofed / horned) (6) | war_boar 전투 멧돼지 L31 charge; giant_boar 거대 멧돼지 L88 charge★; moon_stag 달빛 사슴 L45 charge; holy_unicorn 성스러운 일각수 L98 charge★; ram_rider 산양 기수 L62 charge★; cliff_ram 절벽 큰뿔 산양 L74 charge★ | All quad + charge skill: line dash telegraph. |
| F04 Heavy beasts (5) | brown_bear 갈색 곰 L13 slam; bamboo_bear 대숲 곰 L40 slam; polar_bear 북극곰 L68 slam★; bramble_beast 가시덩굴 짐승 L90 poison★; moss_turtle 이끼 거북 L10 - | Bulky slow quads; slam/poison point-blank AoE — 'rear up + ground slam'. |
| F05 Low crawlers (lizards, crocs) (5) | rock_lizard 바위 도마뱀 L15 -; sand_lizard 사막 독도마뱀 L34 poison; marsh_croc 늪 악어 L43 charge; river_croc 약탈자의 하구 악어 L50 charge; drake 드레이크 L88 fireball★ | Long low quads; charge/poison/fireball — 'lunge bite + short dash'. |
| F06 Serpents & salamanders (6) | bamboo_viper 대숲 독사 L40 poison; ancient_snake 고대 뱀 L77 poison★; sky_serpent 하늘 뱀 L85 blink★; fire_salamander 불도롱뇽 L63 fireball★; ember_newt 잿불 도롱뇽 L33 fireball; fire_lizard 화염 도마뱀 L63 fireball★ | Slither bodies (serpent tmpl) + fire newts; spit cone / fire glob. |
| F07 Vermin swarm (6) | spore_beetle 포자 딱정벌레 L3 poison; venom_spider 독거미 L27 poison; scarab 스카라베 L57 -; plague_rat 역병 쥐 L33 poison; honey_bee 꿀벌 L6 poison; plague_mosquito 역병 모기 L32 drain | Tiny low-HP critters; poison/drain chip damage — swarm-and-sting. |
| F08 Crabs & scorpion (6) | river_crab 개울 게 L8 -; rock_crab 바위 게 L16 slam; armor_crab 갑옷 게 L43 slam; coral_crab 산호 게 L34 slam; deep_crab 심해 게 L72 slam★; sand_scorpion 모래 전갈 L59 poison | Spider tmpl with claws; slam/none tanky sideways walkers — 'pincer clamp'. |
| F09 Web spiders (6) | nest_spider 둥지 거미 L25 web; web_weaver 거미줄 직조자 L29 web; crystal_spider 수정 거미 L49 web; frost_spider 서리 거미 L42 web; bone_spider 뼈 거미 L80 web★; void_spider 공허 거미 L95 web★ | All spider tmpl + web skill (slow puddle) — kite-and-web. |
| F10 Feather shooters (birds) (6) | reed_heron 왜가리 L42 shoot_feather; night_owl 밤 부엉이 L44 shoot_feather; pirate_parrot 해적 앵무새 L71 shoot_feather★; storm_eagle 폭풍 독수리 L85 shoot_feather★; star_owl 별자리 부엉이 L91 shoot_feather★; gale_harpy 돌풍 하피 전사 L64 shoot_feather★ | All flyer + shoot_feather line shot — hover & strafe ranged. |
| F11 Divers (raptors, gargoyles) (5) | valley_eagle 협곡 독수리 L18 leap; vulture 독수리 L57 leap; giant_eagle 거대 독수리 L87 leap★; gargoyle 가고일 L55 slam; succ_gargoyle 지옥 가고일 L84 slam★ | Flyers with leap/slam — 'dive-bomb from height'. |
| F12 Wyverns & bats (6) | green_wyvern 초록 와이번 L90 poison★; canyon_wyvern 붉은 협곡 와이번 L71 fireball★; end_drakeling 종말 비룡 L110 fireball★; demon_bat 악마 박쥐 L84 fireball★; ash_bat 화산재 박쥐 L34 -; shadow_bat2 그림자 군체 L95 drain★ | Winged flyers with breath/drain — 'strafe + breath'. |
| F13 Frost floaters (6) | mist_jelly 물안개 해파리 L42 freeze; jellyfish 해파리 L71 freeze★; ice_wisp 얼음 정령불 L67 freeze★; cloud_spirit 구름 정령 L84 freeze★; hourglass_spirit 모래시계 정령 L90 freeze★; frost_sprite 눈보라 요정불 L34 freeze | Wisp tmpl, all freeze (blue target circle + slow). |
| F14 Blink wisps (6) | relic_spirit 유물 정령 L76 blink★; wind_spirit 바람 정령 L84 blink★; star_spirit 별의 정령 L90 blink★; void_spirit 공허 정령 L94 blink★; sky_guardian_wisp 천공의 빛 L97 blink★; light_spirit 빛의 정령 L97 heal★ | Wisp tmpl, blink-behind-player (5) + one healer orb. |
| F15 Kamikaze / bombers (5) | dokkaebi_fire 도깨비불 L36 explode; skull_swarm 해골 떼 L79 explode★; lantern_spirit 청사초롱 정령 L37 fireball; goblin_bomber 고블린 폭탄병 L27 explode; goblin_engineer 고블린 공병 L35 explode | Explode (self-destruct) or fire-lob; rush-in-and-blow-up. |
| F16 Golems I (stone, Lv18-61) (6) | coal_golem 석탄 골렘 L18 slam; lantern_golem 석등 골렘 L38 slam; mud_golem 진흙 골렘 L43 slam; ice_shard_golem 얼음 파편 골렘 L43 slam; crystal_golem 수정 골렘 L51 slam; sand_golem 모래 골렘 L61 sandstorm | Blocky biped constructs; slam/sandstorm self-centred AoE. |
| F17 Golems II (elite constructs) (6) | redstone_golem 적석 골렘 L63 slam; magma_golem 화염 골렘 L65 fireball★; barnacle_golem 따개비 골렘 L75 slam★; stone_guardian 석상 수호자 L78 slam★; bone_golem 뼈 골렘 L81 slam★; clock_golem 시계탑 골렘 L93 slam★ | Same as F16 at Lv63-93 (redstone = sample golem rig). |
| F18 Titans & giants (5) | hill_giant 언덕 거인 L90 slam★; storm_titanling 폭풍 거인족 L86 slam★; shadow_golem 그림자 골렘 L97 slam★; scale_golem 용린 골렘 L100 slam★; void_titan 공허 거신 L110 slam★ | Biggest bipeds (elite Lv86-110), slam — 'stomp & sweep'. |
| F19 Ogres & trolls (6) | goblin_ogre 고블린 오우거 L35 slam; moss_troll 이끼 동굴 트롤 L20 slam; plateau_ogre 고원 투석 오우거 L50 slam; yeti_cub 어린 설인 L35 slam; yeti 예티 L70 slam★; demon_guard 악마 근위병 L82 slam★ | Brutish club-wielders (troll sample rig), slam. |
| F20 Knights I (Lv35-65) (6) | ash_monk 재에 물든 파계승 L35 charge; dead_traveler 죽은 여행자 L49 charge; fallen_templar 타락한 템플러 L54 charge; cursed_armor 저주받은 갑옷 L56 charge; dark_knight 흑기사 L56 charge; magma_knight 용암 기사 L65 charge★ | Armoured melee bipeds with charge (skeleton/templar samples). |
| F21 Knights II (elite Lv70-120) (7) | frost_knight 서리 기사 L70 freeze★; death_knight 데스 나이트 L81 charge★; sky_knight 천공 기사 L86 charge★; astral_knight 성좌 기사 L93 charge★; abyss_knight 심연 기사 L97 charge★; seraph_guard 수호 천사 L100 charge★; doom_knight 파멸의 기사 L120 charge★ | Same charge knights at elite tier (frost_knight uses freeze). |
| F22 Goblinoid / bandit grunts (6) | shroom_goblin 버섯모자 고블린 L6 -; goblin_grunt 고블린 졸병 L22 -; goblin_knight 고블린 기사 L33 -; orc_warrior 오크 전사 L30 -; desert_kobold 모래 코볼트 약탈꾼 L33 -; bandit 산적 L8 - | Skill-less melee humanoids — basic swing + combo. |
| F23 Undead / raider grunts (6) | mine_zombie 광부 좀비 L15 -; bog_zombie 늪 좀비 L31 -; skeleton_soldier 해골 병사 L47 -; skeleton_pirate 해골 해적 L72 -★; pirate_deckhand 해적 견습 갑판원 L33 -; river_raider 강 하구 약탈자 L47 - | Skill-less melee humanoids (undead/pirate). |
| F24 Archers & gunners (6) | bandit_archer 산적 궁수 L10 shoot_arrow; elf_archer 엘프 궁수 L46 shoot_arrow; caravan_raider 대상 약탈 궁수 L35 shoot_arrow; pirate_gunner 해적 화약 사수 L35 shoot_arrow; raider_crossbow 약탈자 석궁병 L49 shoot_arrow; mountain_hunter 산맥 사냥꾼 L72 shoot_spear★ | shoot_arrow (+1 spear hunter): 18-block line shot, keep distance. |
| F25 Spear throwers (6) | elf_guard 엘프 수비병 L45 shoot_spear; anubis_guard 아누비스 경비병 L61 shoot_spear; drowned_diver 익사한 잠수부 L75 shoot_spear★; kobold 코볼트 L87 shoot_spear★; clockwork_soldier 태엽 병정 L91 shoot_spear★; gold_dragonkin 황금 용인 L98 shoot_spear★ | All shoot_spear: same line shot with a spear model. |
| F26 Elemental casters (6) | bandit_mage 떠돌이 주술사 L13 fireball; scarecrow 허수아비 L34 fireball; fox_priestess 여우 무녀 L40 fireball; zealot 광신도 L54 fireball; ice_imp 얼음 임프 L67 freeze★; frost_mage 서리 마법사 L68 freeze★ | Target-circle casters (fireball/freeze are mechanically identical). |
| F27 Dark casters & drainers (6) | skeleton_mage 해골 마법사 L80 fireball★; hell_priest 지옥 사제 L82 fireball★; chaos_lord_spawn 혼돈의 사도 L120 fireball★; mummy 미라 L59 drain; doom_wraith 종말의 망령 L105 drain★; succubus 서큐버스 L82 drain | Elite/late casters: fireball circle or 4-tick life-drain channel. |
| F28 Support (heal / buff) (6) | goblin_shaman 고블린 주술사 L29 heal; orc_shaman 오크 주술사 L31 heal; crypt_keeper 묘지기 사제 L49 heal; flower_spirit 꽃 정령 L45 heal; elf_druid 세계수 드루이드 L92 heal★; drum_dokkaebi 북치기 도깨비 L38 howl | heal (20% to mobs in 9) / howl (speed+strength) — stay behind allies. |
| F29 Ghosts (6) | village_ghost 마을 유령 L35 blink; maiden_ghost 원귀 L37 blink; paper_ghost 부적 귀신 L40 blink; imp 임프 L82 blink★; banshee 밴시 L54 freeze; wailing_ghost 통곡하는 유령 L79 freeze★ | Floaty humanoid spirits: blink-behind or freeze circle. |
| F30 Plants & ambushers (6) | treant 고목 정령 L46 root; ancient_treant 고대 수목 파수꾼 L91 root★; man_eater 식인 식물 L77 root★; shroom 독버섯 정령 L1 poison; coffin_mimic 관 미믹 L50 leap; kappa 갓파 L42 leap | Rooted/ambush bipeds: root snare, poison puff, leap-out. |
Quick near-duplicate notes:
- Mechanically identical skills: `fireball` ≈ `freeze` ≈ `root` ≈ `web` (target circle, only radius/effect differ); `slam` ≈ `sandstorm` (self circle); `shoot_arrow/spear/feather` are one skill with three projectile models.
- Same body + same skill clusters already in data: all 6 web spiders; all 6 feather birds; all 6 freeze wisps; 6 charge quads; 13 charge knights; 14 slam golems; 7 spear bipeds.
- Skill-less (19): green_slime, moss_turtle, rock_lizard, gold_toad, ash_bat, river_crab, scarab, shroom_goblin, bandit, mine_zombie, goblin_grunt, bog_zombie, orc_warrior, goblin_knight, skeleton_soldier, skeleton_pirate, desert_kobold, pirate_deckhand, river_raider.

---------------------------------------------------------------------
## B. DUNGEON BOSSES (37 = 30 dungeon + 7 spare; entity `rpg:db_<key>`)

### B1. Runtime
- `dboss_table.js` rows → `dbosses.js` builds skill objects (`skillOf`) from **SK9** kit in bosses.js (cone, marks, charge, nova, summon) + `NEW` kit (leap, fan, pull, cross, wall, volley, heal, beam) and one ult from `ULT` (rain, rings, safe, spiral, meteor, pullnova), then `registerBosses()` into the shared boss AI loop of bosses.js (runs every 2 ticks for family `rpg_boss`).
- Body (BP `db_*.json`): health = `mobHp(lv) × hpx`, small vanilla melee (`attack` 13–98), movement 0.24–0.34, `navigation.walk`, KB resist 1.0, fire/fall/suffocation/drowning immune, `minecraft:boss` bar (56 range). Groups: `rpg:calm` (home radius 8, stroll, nearest target 12 must_see, melee ×1.2), `rpg:angry` (target 32, follow 40, melee ×1.2), `rpg:pacify` (walk home), `rpg:attack_lock` (movement 0 while a skill anim runs). Properties `rpg:attack_state` enum {idle, strike, cast, slam, roar, enrage}, `rpg:phase` 0/1 (shows `p2_*` bones in phase 2), `rpg:mood`.
- Aggro: sees player within 12 (line of sight) or 6 (no LOS) or is hit. Calms after 360 t (18 s) without fight / no player within 40 of home; regenerates 1 %/0.5 s when idle or targetless (full HP resets phase).
- Cadence: first skill 60 t after first sight; after each skill `next = now + skill.dur + 26` (`def.cd` 26; ×0.7 when enraged). `pickSkill`: weighted random (weights below) among skills off cooldown and within `min..max` distance of nearest target, avoiding the last-used id.
- **Phase 2 (enrage) at ≤ 50 % HP** (once): title + line, Speed I for 12 000 t (10 min), skill cooldowns ×0.75, cadence ×0.7, damage ×1.2, `rpg:phase=1`.
- **Ultimate at ≤ 25 % HP** once (only after enrage): title + cast bar `dur−10`, `roar` anim, ult pattern starts 18 t later, default `dur 100`, next skill after dur+30.
- **Stagger/groggy**: accumulate damage/maxHP (decays 0.0006 per 2 t); at 10 % warning, at **15 % → groggy 120 t** (6 s): no actions, movement locked, takes **+50 %** damage; 900 t (45 s) immunity after.
- Damage formula: `hurt = dmg × GRADES[grade].dmg × lvMul × (enraged ? 1.2 : 1)`; grade dmg elite 1.15 / rare 1.3 / heroic 1.5 / legendary 1.75; **dboss lvMul = max(1, lv/20)** (new lv, not legacy) → 1.0 at lv10 … 6.0 at lv120.
- Cast bar on action bar for every skill (name + tip + ▰ progress); style "tell" FX at cast start for casts ≥14 t; bosses with lvOld ≥ 40 get extra "flashy" sigils on every skill and big enrage/ult/intro effects.
- Rewards: XP = mobXp(lv) × rewardMul-derived (15 normal tier / 25 elite tier / 50 great tier), gold mobGold × rewardMul/3.
- Placement: spawner (anchor) with a dungeon assignment spawns it when a player enters radius; 45-min respawn; spare bosses are assigned via anchors `bossType` (mine_*, sv_*, rx_*) or admin `rpg:dbas` mapping.

### B2. Skill type reference (defaults in brackets; per-boss params override)
All hit tests are 2-D with |dy|<4 (circle/line/cone) or <5 (donut). Targets = players within 64 (+ decoys). "cast" = telegraph fill time before damage.

| type | count | shape & placement | cast (t) | default dmg / opt | dur / cd / weight / range | anim | how to avoid |
|---|---|---|---|---|---|---|---|
| cone (SK9) | 23 | cone in boss facing, radius R [8], ±45° | 12 | 60, kb 1 | dur 30, cd 60, w4, max R | strike | leave the 90° wedge / get behind |
| marks (SK9) | 18 | for each target (≤6 within 32): `n` [2] circles r [3]: 1st under feet, others 2–5 blocks away; each later one +5 t | 22 (+5/i) | 60 | dur 44, cd 100, w3 | cast | walk off your circle(s) |
| charge (SK9) | 12 | line boss→target, L = min(20, dist+4), width w [3.5]; boss lerps to end in 8 t after cast | 14 (+3 hit) | 75, kb 1.6 | dur 36, cd 90, w3, min 4 | slam | sidestep the lane |
| beam (=charge, beam:true) | 12 | same line but boss stays; fx travels down line | 14 (+3) | 75, kb 1.6 | dur 36, cd 90, w3, min 4 | slam | sidestep |
| nova (SK9) | 11 | circle r [8] on boss (or donut 0.42r–r if `donut`) | 20 | 80, kb 1.4 up .5 | dur 40, cd 110, w3, max r+2 | slam | run out of radius (donut: hug boss) |
| summon (summonLv) | 25 | spawns `n` [3] minus rpg_mobs already within 24, ring 3–6 blocks, one every 4 t starting at 20; minions lv = boss lv−2, tag boss_add | 20 (bar) | — | dur 40, cd 240, w2 | roar | kill adds / AoE |
| leap (NEW) | 9 | circle r [4.5] on target snapshot; boss arcs there (starts t12, 10 t, arc height [6]) | 22 | 75, kb 1.4 up .6 | dur 40, cd 100, w3, range 5–26 | slam | leave circle |
| fan (NEW) | 6 | 3 lines from boss toward target at angles [-28,0,28], L [16], w [2.4] | 16 | 60, kb 1 | dur 34, cd 80, w3 | strike | stand between lines / close in |
| pull (NEW) | 9 | knockback toward boss every 2 t for 14 t (range 18, power .55), then circle r [6] on boss | 26 | 80, kb 1.8 up .6 | dur 44, cd 140, w2 | cast | sprint away against the pull |
| cross (NEW) | 8 | 4 lines from boss at facing+0/90/180/270 (`x:true` → +45 diagonal), L [16], w [3] | 18 | 70, kb 1.2 | dur 40, cd 110, w3, max L−2 | slam | stand in diagonal gaps |
| wall (NEW) | 9 | `n` [7] circles r [2.2] stepping `step` [3] blocks from boss toward target, one every 3 t (rolling eruption) | 12 each (last lands ≈ t30) | 55, kb .8 up .8 | dur 46, cd 90, w3 | slam | step sideways off the line |
| volley (NEW) | 10 | `waves` [4] every 9 t: circle r [2.6] under each target (≤4 within 32) — chases | 14 each | 45 | dur 60, cd 120, w3 | cast | keep moving |
| heal (NEW) | 2 | heals `pct` [2 %] max HP at t10/20/30/40/50; aborts if boss lost > `breakAt` [6 %] max HP since last tick | 50 (bar) | — | dur 60, cd 420, w1 | cast | burst ≥6 % in 10 t to interrupt |
| **ULT rain** | 8 | `waves` [5] every 14 t: circle r [3.2] under each target (≤6 in 32) + 2 decoy circles within 12 (visual only) | 14 each | 60 | ult dur 100 | roar | keep moving |
| **ULT rings** | 8 | `waves` [3] every 22 t: donut at boss start position, outer r 8/13/18 (hit band 0.42r..r) | 18 each | 75, kb 1.4 | | roar | stand in the gap inside/between rings, timing |
| **ULT safe** | 6 | `n` [3] white safe circles 7–12 blocks out (hit-safe radius 2.6); after 60 t everyone within 40 NOT in one takes dmg | 60 | 140 | | roar | get into a white circle |
| **ULT spiral** | 5 | `waves` [4] every 18 t: 4-line cross L18 w3 from boss, rotated +22.5° each wave (world axes) | 16 each | 60, kb 1 | | roar | step to the next gap each wave |
| **ULT meteor** | 6 | `waves` [4] every 16 t: circle r [3.6] on each target (≤6 in 36) + 3 random circles within 14 (these also hit) | 22 each | 80, kb 1 | | roar | leave circles |
| **ULT pullnova** | 4 | pull every 3 t for 30 t (range 26, power .5) + circle r [12] on boss | 50 | 150, kb 2.4 up .8 | | roar | run out of 12 radius against pull |

`fx` names (P table) only change visuals (dust, rock, lava, fire, venom, spore, ice, bolt, storm, skull, soul, leaf, water, sand, holy, void, bone, web, feather, coin, petal, crystal, shadow, star, bell, gear, meteor, boulder, ink, slash). `opt` adds status effects / fire / kb per skill.

### B3. Boss overview
`dmg mult` = grade × lvMul applied to every skill `dmg` (×1.2 more in phase 2). `rp anim shared` = bosses whose animation files are byte-identical (same rig family). Every boss has its own geometry `geometry.rpg.db_<key>`, own texture `textures/entity/dboss/db_<key>.png`, own animation/controller files with the anim set **idle, walk, strike, cast, slam, roar, enrage, death, amb** (+ hpbar).

| key | name | lv(old) | grade | tier | hpx | entity HP | melee | dmg mult (grade×lvMul) | style/theme | body | scale | collision | cubes | rp anim shared |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| db_meadow | 젤리 왕 푸딩 | 10(6) | elite | normal | 6 | 1518 | 13 | 1.15×1.00=1.15 | nature/green | blob/single-body | 1.33 | 2.5×2.69 | 74 | - |
| db_shroom_cave | 포자 군주 미코스 | 10(6) | elite | normal | 6 | 1518 | 13 | 1.15×1.00=1.15 | nature/purple | humanoid | 1.28 | 2.5×2.7 | 69 | - |
| db_wolf_valley | 협곡 트롤 족장 굴바 | 25(14) | elite | elite | 8 | 5160 | 21 | 1.15×1.25=1.44 | brute/green | humanoid | 1.2 | 2.28×3.41 | 115 | A1 |
| db_old_mine | 석탄 심장 골렘 | 25(14) | elite | elite | 8 | 5160 | 21 | 1.15×1.25=1.44 | brute/red | humanoid | 1.18 | 1.55×3.42 | 99 | - |
| db_goblin_cave | 고블린 도둑 대장 니블 | 31(18) | rare | elite | 8 | 7192 | 24 | 1.3×1.55=2.02 | brute/green | humanoid | 1.5 | 1.88×3.42 | 121 | - |
| db_x_nether_39 | 잿불 주술사 아그니 | 31(18) | rare | elite | 8 | 7192 | 24 | 1.3×1.55=2.02 | drought/red | robed humanoid (skirt, no shin) | 1.17 | 1.49×3.42 | 97 | - |
| db_orc_outpost | 오크 전쟁 족장 우르그 | 34(22) | heroic | great | 10 | 11910 | 28 | 1.5×1.70=2.55 | brute/gold | humanoid | 1.19 | 2.2×3.95 | 126 | A1 |
| db_ruined_village | 역병 허수아비 왕 | 37(26) | rare | elite | 8 | 12168 | 31 | 1.3×1.85=2.41 | undead/green | robed humanoid (skirt, no shin) | 1.13 | 1.41×3.43 | 81 | - |
| db_out_desert | 모래 전갈 여왕 세라크 | 37(26) | rare | elite | 8 | 12168 | 31 | 1.3×1.85=2.41 | drought/gold | 8-leg arthropod (claws) | 1.35 | 2.5×3.43 | 112 | - |
| db_out_snow | 굶주린 백곰 흰이빨 | 37(26) | rare | elite | 8 | 12168 | 31 | 1.3×1.85=2.41 | water/blue | quadruped | 1.7 | 1.7×3.41 | 114 | A3 |
| db_out_east | 용암굴 불도마뱀 이그니스 | 37(26) | rare | elite | 8 | 12168 | 31 | 1.3×1.85=2.41 | drought/red | quadruped | 1.2 | 0.9×2.09 | 100 | - |
| db_out_island | 해적 선장 바락 | 37(26) | rare | elite | 8 | 12168 | 31 | 1.3×1.85=2.41 | water/blue | humanoid | 1.19 | 1.9×3.41 | 110 | - |
| db_out_coast | 갱도의 원혼 도칠 | 37(26) | rare | elite | 8 | 12168 | 31 | 1.3×1.85=2.41 | undead/purple | ghost humanoid (tentacle/tatter skirt) | 1.37 | 2.09×3.43 | 78 | - |
| db_temple | 깨진 종의 원귀 홍련 | 40(30) | heroic | great | 10 | 18900 | 35 | 1.5×2.00=3.00 | fox/red | ghost humanoid (tentacle/tatter skirt) | 1.44 | 2.18×3.97 | 76 | - |
| db_bamboo | 대숲의 왕 흑죽 | 42(34) | rare | elite | 8 | 18376 | 39 | 1.3×2.10=2.73 | nature/green | quadruped | 1.27 | 1.4×3.43 | 111 | A3 |
| db_lake | 안개 호수의 갓파 대왕 | 45(38) | heroic | elite | 8 | 21944 | 42 | 1.5×2.25=3.38 | water/blue | humanoid | 1.29 | 2.06×3.41 | 116 | - |
| db_moon_forest | 달빛 사슴왕 은월 | 49(42) | legendary | great | 10 | 32270 | 46 | 1.75×2.45=4.29 | nature/white | quadruped | 0.95 | 2.5×3.96 | 249 | - |
| db_x_ice_43 | 서리 선착장의 마녀 하일라 | 45(38) | heroic | elite | 8 | 21944 | 42 | 1.5×2.25=3.38 | water/blue | robed humanoid (skirt, no shin) | 1.09 | 1.36×3.43 | 113 | - |
| db_crystal_tomb | 수정 무덤 파수꾼 | 54(46) | legendary | great | 10 | 37490 | 49 | 1.75×2.70=4.73 | brute/purple | humanoid | 1.09 | 2.5×3.95 | 277 | - |
| db_cathedral | 타락한 대주교 베르마스 | 59(50) | legendary | great | 10 | 43100 | 53 | 1.75×2.95=5.16 | knight/purple | robed humanoid (skirt, no shin) | 0.93 | 2.5×3.95 | 252 | - |
| db_pyramid | 파라오 세트안크 | 63(54) | legendary | great | 10 | 49090 | 57 | 1.75×3.15=5.51 | drought/gold | robed humanoid (skirt, no shin) | 1.13 | 2.5×3.97 | 239 | A5 |
| db_x_desert_13 | 테라코타 거신 병사 | 68(58) | heroic | elite | 8 | 44376 | 60 | 1.5×3.40=5.10 | brute/red | humanoid | 0.72 | 2.5×3.4 | 298 | A4 |
| db_deep_cave | 심해 아귀왕 등불턱 | 77(66) | legendary | elite | 8 | 55496 | 67 | 1.75×3.85=6.74 | water/blue | serpent (seg_1-5) | 1.26 | 2.5×3.42 | 197 | - |
| db_ruins | 황금 깃털뱀 코아틀 | 80(70) | legendary | great | 10 | 76900 | 71 | 1.75×4.00=7.00 | nature/gold | serpent (seg_1-5) | 1.52 | 2.5×3.97 | 214 | - |
| db_dead_plain | 망자의 장군 아크론 | 82(74) | legendary | great | 10 | 84810 | 75 | 1.75×4.10=7.17 | undead/green | humanoid | 0.9 | 2.5×3.97 | 280 | - |
| db_rift | 균열의 여왕 릴리트 | 85(78) | legendary | great | 10 | 93110 | 78 | 1.75×4.25=7.44 | knight/purple | robed humanoid (skirt, no shin) | 1.08 | 2.5×3.95 | 247 | A5 |
| db_giant_valley | 거인왕 요툰 | 91(86) | legendary | great | 10 | 110850 | 85 | 1.75×4.55=7.96 | brute/white | humanoid | 0.9 | 2.5×3.98 | 380 | - |
| db_dragon_nest | 용족의 어미 아즈다하 | 91(86) | legendary | great | 10 | 110850 | 85 | 1.75×4.55=7.96 | water/green | winged biped-bird/wyvern (neck, 2 legs) | 1.08 | 2.5×3.59 | 251 | A2 |
| db_abyss | 공허 군주 닐 | 98(94) | legendary | great | 10 | 130130 | 93 | 1.75×4.90=8.58 | knight/purple | robed humanoid (skirt, no shin) | 1.02 | 2.32×3.96 | 272 | - |
| db_chaos_throne | 혼돈의 왕 카오스 | 120(100) | legendary | great | 10 | 145600 | 98 | 1.75×6.00=10.50 | knight/red | humanoid | 0.84 | 2.5×3.97 | 493 | - |
| db_spare_bonehound | 해골 사냥개 군주 가름 | 35(24) | rare | elite | 8 | 10808 | 30 | 1.3×1.75=2.27 | undead/green | quadruped | 1.43 | 1.0×2.63 | 101 | A3 |
| db_spare_lion | 흑철 갈기 사자왕 | 46(40) | heroic | elite | 8 | 23840 | 44 | 1.5×2.30=3.45 | brute/gold | quadruped | 1.2 | 2.5×3.0 | 271 | - |
| db_spare_bronze | 청동 태엽 거상 | 61(52) | heroic | elite | 8 | 36840 | 55 | 1.5×3.05=4.57 | brute/gold | humanoid | 0.99 | 2.5×3.42 | 243 | A4 |
| db_spare_crab | 산호 갑각 대게왕 | 72(62) | heroic | elite | 8 | 49784 | 64 | 1.5×3.60=5.40 | water/blue | 8-leg arthropod (claws) | 1.34 | 2.5×2.7 | 274 | - |
| db_spare_storm | 폭풍 원소 핵 볼테인 | 81(72) | legendary | elite | 8 | 64648 | 73 | 1.75×4.05=7.09 | knight/blue | humanoid | 0.87 | 2.48×3.43 | 253 | - |
| db_spare_thunderbird | 벼락새 왕 천뢰 | 90(84) | legendary | elite | 8 | 85016 | 84 | 1.75×4.50=7.88 | knight/gold | winged biped-bird/wyvern (neck, 2 legs) | 1.1 | 2.5×3.27 | 211 | A2 |
| db_spare_gatekeeper | 지옥문 수문장 바르골 | 98(94) | legendary | elite | 8 | 104104 | 93 | 1.75×4.90=8.58 | knight/red | humanoid | 0.79 | 2.5×3.42 | 443 | - |
### B4. Model sharing
- **No two bosses share a geometry file or texture** (all 37 geo md5 distinct). Re-use is at rig/animation level:
  - A1 `db_wolf_valley` (troll chief) = `db_orc_outpost` (orc warlord): identical animation JSON (big brute humanoid w/ weapon, jaw, pauldrons).
  - A2 `db_dragon_nest` (wyvern mother) = `db_spare_thunderbird` (thunder bird): identical anims; both 2-legged winged neck rig.
  - A3 `db_bamboo` (bear) = `db_out_snow` (white bear) = `db_spare_bonehound` (bone hound): **identical bone list** (root, body, leg_fl/fr/bl/br, head, jaw, tail, wing_l/r) and identical anims — one quadruped rig, three skins/shapes.
  - A4 `db_x_desert_13` (terracotta general) = `db_spare_bronze` (bronze colossus): identical anims (torso/shin humanoid).
  - A5 `db_pyramid` (pharaoh) = `db_rift` (Lilith): identical anims (robed skirt humanoid with orbit).
- Body-plan buckets: robed/skirt casters (x_nether_39, ruined_village, x_ice_43, cathedral, pyramid, rift, abyss), ghost/tentacle (out_coast, temple), humanoid brutes/knights (shroom_cave, wolf_valley, old_mine, goblin_cave, orc_outpost, out_island, lake, crystal_tomb, x_desert_13, dead_plain, giant_valley, chaos_throne, spare_bronze, spare_storm, spare_gatekeeper), quadrupeds (out_snow, out_east, bamboo, moon_forest, spare_bonehound, spare_lion), serpents (deep_cave, ruins), 8-leg (out_desert, spare_crab), bird/wyvern (dragon_nest, spare_thunderbird), blob (meadow).
- Bosses with `p2_aura / p2_crown / p2_wings` phase-2 bones: all lvOld ≥ 40 (moon_forest onward + spare_lion/bronze/crab/storm/thunderbird/gatekeeper).
- Shared themes/minions: db_old_mine and db_out_coast use the *same* minion trio (mine_zombie, rock_crab, coal_golem); db_x_desert_13 and db_pyramid both use anubis_guard + mummy.

### B5. Per-boss detail

#### db_meadow — 젤리 왕 푸딩 (초원 슬라임들의 뚱뚱한 임금님)
- dungeon: `meadow` (초원 들판 (북문 밖)) · lv 10 (old 6) · grade elite · tier normal · hpx 6 → HP 1518 · rewardMul 15 · style nature · theme green · move 0.24
- model: `rpg:db_meadow` → `geometry.rpg.db_meadow` (blob/single-body, 74 cubes, scale 1.33); bones: root, body, core, head, cape_0, cape_1, cape_2, cape_3, scepter, crown2, minions
- skill dmg multiplier: ×1.15 (×1.2 more when enraged)
- `leap` **몸통 박치기** {"r": 4, "dmg": 31} fx=venom col=green
- `marks` **끈적이 방울** {"n": 2, "r": 2.4, "dmg": 22, "opt": {"effects": [["slowness", 60, 1]]}} fx=venom col=green
- `nova` **출렁 파동** {"r": 6, "dmg": 25} fx=water col=green
- `summon` **분열** {"n": 4, "mobs": ["green_slime"]} fx=dust col=red
- **ULT** `rain` **젤리 소나기** {"dmg": 25, "waves": 4} fx=venom col=green
- dungeon mobs: green_slime, horn_rabbit, honey_bee · loot: [['minecraft:slime_ball', 12], ['minecraft:emerald', 2]]
- lines: spawn「뿌잉! 내 초원에서 뭘 하는 거냐!」 enrage「화났다! 쪼개져 주마!」 death「뿌… 뿌잉…」

#### db_shroom_cave — 포자 군주 미코스 (버섯 동굴 깊은 곳의 늙은 균사)
- dungeon: `shroom_cave` (버섯 동굴 (초원 아래)) · lv 10 (old 6) · grade elite · tier normal · hpx 6 → HP 1518 · rewardMul 15 · style nature · theme purple · move 0.24
- model: `rpg:db_shroom_cave` → `geometry.rpg.db_shroom_cave` (humanoid, 69 cubes, scale 1.28); bones: root, body, head, arm_l, arm_r, cape_0, cape_1, cape_2, weapon, orbit
- skill dmg multiplier: ×1.15 (×1.2 more when enraged)
- `cone` **포자 내뿜기** {"R": 6, "dmg": 22, "opt": {"effects": [["poison", 60, 0]]}} fx=spore col=purple
- `marks` **버섯 터뜨리기** {"n": 2, "r": 2.6, "dmg": 23} fx=spore col=purple
- `pull` **깊은 들숨** {"r": 5, "dmg": 28} fx=spore col=purple
- `summon` **새싹 깨우기** {"n": 3, "mobs": ["shroom", "spore_beetle"]} fx=dust col=red
- **ULT** `rings` **포자 폭풍** {"dmg": 28} fx=spore col=purple
- dungeon mobs: shroom, spore_beetle, shroom_goblin · loot: [['minecraft:red_mushroom', 8], ['minecraft:brown_mushroom', 8], ['minecraft:emerald', 2]]
- lines: spawn「흐음… 따뜻한 피가 들어왔구나. 포자가 되어라.」 enrage「쿨럭… 숨이 막히느냐?」 death「다시… 자라나리라…」

#### db_wolf_valley — 협곡 트롤 족장 굴바 (바위를 씹어 먹는 이끼 트롤)
- dungeon: `wolf_valley` (트롤 골짜기 (왕도 남쪽 고원 협곡)) · lv 25 (old 14) · grade elite · tier elite · hpx 8 → HP 5160 · rewardMul 25 · style brute · theme green · move 0.28
- model: `rpg:db_wolf_valley` → `geometry.rpg.db_wolf_valley` (humanoid, 115 cubes, scale 1.2); bones: root, body, arm_l, fore_l, leg_l, shin_l, arm_r, fore_r, leg_r, shin_r, head, jaw, weapon, boulder, sapling, wing_l, wing_r, tail
- skill dmg multiplier: ×1.44 (×1.2 more when enraged)
- `cone` **곤봉 휘두르기** {"R": 7, "dmg": 50} fx=dust col=red
- `marks` **바위 던지기** {"n": 1, "r": 3.4, "dmg": 55} fx=boulder col=red
- `wall` **땅 가르기** {"n": 7, "r": 2.4, "dmg": 46} fx=rock col=red
- `heal` **트롤 재생** {"pct": 0.025} fx=dust col=red
- **ULT** `meteor` **산사태** {"dmg": 59, "waves": 3} fx=boulder col=red
- dungeon mobs: rock_lizard, valley_eagle, moss_troll · loot: [['minecraft:iron_ingot', 8], ['minecraft:mossy_cobblestone', 16], ['minecraft:emerald', 4]]
- lines: spawn「굴바 배고파. 작은 거 먹는다!」 enrage「굴바 화났다! 산을 던진다!」 death「굴바… 졸려…」

#### db_old_mine — 석탄 심장 골렘 (버려진 광산의 꺼지지 않는 화로)
- dungeon: `old_mine` (버려진 광산 (북동)) · lv 25 (old 14) · grade elite · tier elite · hpx 8 → HP 5160 · rewardMul 25 · style brute · theme red · move 0.24
- model: `rpg:db_old_mine` → `geometry.rpg.db_old_mine` (humanoid, 99 cubes, scale 1.18); bones: root, body, core, arm_l, fore_l, leg_l, arm_r, fore_r, leg_r, head, frags, pick, wheel, wing_l, wing_r, tail
- skill dmg multiplier: ×1.44 (×1.2 more when enraged)
- `cone` **곡괭이 팔** {"R": 6, "dmg": 50} fx=rock col=red
- `charge` **광차 돌진** {"dmg": 55, "w": 3.5} fx=dust col=red
- `marks` **숯불 낙하** {"n": 2, "r": 2.6, "dmg": 38, "opt": {"fire": 3}} fx=lava col=red
- `nova` **화로 분출** {"r": 7, "dmg": 50, "opt": {"fire": 3, "kb": 1.2}} fx=fire col=red
- **ULT** `safe` **갱도 붕괴** {"dmg": 101} fx=rock col=red
- dungeon mobs: mine_zombie, rock_crab, coal_golem · loot: [['minecraft:coal_block', 8], ['minecraft:iron_ingot', 10], ['minecraft:diamond', 1]]
- lines: spawn「…광…맥…침입자…발견…」 enrage「화로…과열…」 death「불이…꺼진다…」

#### db_goblin_cave — 고블린 도둑 대장 니블 (기억의 조각을 훔쳐 간 손버릇 나쁜 대장)
- dungeon: `goblin_cave` (고블린 굴 (개척 마을 서쪽)) · lv 31 (old 18) · grade rare · tier elite · hpx 8 → HP 7192 · rewardMul 25 · style brute · theme green · move 0.3
- model: `rpg:db_goblin_cave` → `geometry.rpg.db_goblin_cave` (humanoid, 121 cubes, scale 1.5); bones: root, body, arm_l, fore_l, leg_l, shin_l, arm_r, fore_r, leg_r, shin_r, head, cape_0, cape_1, cape_2, pauld_l, pauld_r, jaw, weapon, weapon_l, sack, wing_l, wing_r, tail
- skill dmg multiplier: ×2.02 (×1.2 more when enraged)
- `fan` **단검 세 자루** {"dmg": 43, "w": 2} fx=slash col=red
- `leap` **뒤통수 치기** {"r": 3.5, "dmg": 52, "arc": 4} fx=dust col=red
- `marks` **훔친 폭탄** {"n": 2, "r": 3, "dmg": 48} fx=lava col=red
- `summon` **졸개 부르기** {"n": 4, "mobs": ["goblin_grunt", "goblin_bomber", "goblin_shaman"]} fx=dust col=red
- **ULT** `rain` **보물 폭탄 잔치** {"dmg": 48, "waves": 5} fx=coin col=red
- dungeon mobs: goblin_grunt, goblin_bomber, goblin_shaman · loot: [['minecraft:gold_ingot', 10], ['minecraft:emerald', 6]]
- lines: spawn「킥킥! 반짝이는 건 다 니블 거야!」 enrage「얘들아! 다 덤벼!」 death「내… 내 보물…」

#### db_x_nether_39 — 잿불 주술사 아그니 (영혼 모래를 태워 트롤까지 불러낸 고블린 대주술사)
- dungeon: `x_nether_39` (잿불 제단) · lv 31 (old 18) · grade rare · tier elite · hpx 8 → HP 7192 · rewardMul 25 · style drought · theme red · move 0.27
- model: `rpg:db_x_nether_39` → `geometry.rpg.db_x_nether_39` (robed humanoid (skirt, no shin), 97 cubes, scale 1.17); bones: root, body, skirt_0, skirt_1, skirt_2, skirt_3, skirt_4, skirt_5, skirt_6, skirt_7, leg_l, leg_r, arm_l, fore_l, arm_r, fore_r, head, orbit, weapon, brazier, wing_l, wing_r, tail
- skill dmg multiplier: ×2.02 (×1.2 more when enraged)
- `beam` **화염 줄기** {"w": 2.6, "dmg": 52, "opt": {"fire": 4}} fx=fire col=red
- `marks` **낙인** {"n": 2, "r": 2.6, "dmg": 43, "opt": {"fire": 3}} fx=lava col=red
- `cross` **제단의 십자** {"L": 14, "w": 2.6, "dmg": 52} fx=fire col=red
- `summon` **불씨 졸개 부르기** {"n": 3, "mobs": ["coal_golem", "goblin_bomber", "valley_eagle"]} fx=dust col=red
- **ULT** `rings` **잿불 의식** {"dmg": 57, "opt": {"fire": 4}} fx=fire col=red
- dungeon mobs: coal_golem, goblin_bomber, valley_eagle · loot: [['minecraft:blaze_powder', 8], ['minecraft:magma_block', 8], ['minecraft:emerald', 5]]
- lines: spawn「키히히! 제단의 불이 네 냄새를 맡았다!」 enrage「재가 되어라! 불의 정령이여!」 death「불이… 꺼진다… 키…」

#### db_orc_outpost — 오크 전쟁 족장 우르그 (천둥 북을 메고 다니는 정착지의 주인)
- dungeon: `orc_outpost` (오크 전초기지 (표지판 '오크정착지')) · lv 34 (old 22) · grade heroic · tier great · hpx 10 → HP 11910 · rewardMul 50 · style brute · theme gold · move 0.3
- model: `rpg:db_orc_outpost` → `geometry.rpg.db_orc_outpost` (humanoid, 126 cubes, scale 1.19); bones: root, body, arm_l, fore_l, leg_l, shin_l, arm_r, fore_r, leg_r, shin_r, head, pauld_l, pauld_r, jaw, weapon, drum, wing_l, wing_r, tail
- skill dmg multiplier: ×2.55 (×1.2 more when enraged)
- `cone` **천둥 망치** {"R": 8, "dmg": 70} fx=bolt col=gold
- `charge` **멧돼지 돌격** {"dmg": 70} fx=dust col=red
- `volley` **전쟁 북 낙뢰** {"r": 2.8, "dmg": 50, "waves": 4} fx=storm col=blue
- `summon` **무리 소집** {"n": 4, "mobs": ["orc_warrior", "war_boar", "orc_shaman"]} fx=dust col=red
- **ULT** `spiral` **천둥 북 난타** {"dmg": 70} fx=bolt col=gold
- dungeon mobs: orc_warrior, war_boar, orc_shaman · loot: [['minecraft:iron_block', 2], ['minecraft:leather', 16], ['minecraft:emerald', 6]]
- lines: spawn「북을 울려라! 사냥감이 제 발로 왔다!」 enrage「와아아아! 천둥이다!」 death「북소리가… 멈췄군…」

#### db_ruined_village — 역병 허수아비 왕 (이끼 마을을 지키다 썩어 버린 수호자)
- dungeon: `ruined_village` (이끼 덮인 폐허 마을 (하이브즈 남동)) · lv 37 (old 26) · grade rare · tier elite · hpx 8 → HP 12168 · rewardMul 25 · style undead · theme green · move 0.27
- model: `rpg:db_ruined_village` → `geometry.rpg.db_ruined_village` (robed humanoid (skirt, no shin), 81 cubes, scale 1.13); bones: root, body, skirt_0, skirt_1, skirt_2, skirt_3, skirt_4, skirt_5, skirt_6, skirt_7, arm_l, fore_l, arm_r, fore_r, head, crow_l, crow_r, weapon, leg_l, leg_r, wing_l, wing_r, tail
- skill dmg multiplier: ×2.41 (×1.2 more when enraged)
- `cone` **낫 휘두르기** {"R": 8, "dmg": 65} fx=slash col=green
- `volley` **까마귀 떼** {"r": 2.6, "dmg": 45} fx=feather col=purple
- `marks` **역병 웅덩이** {"n": 2, "r": 3, "dmg": 45, "opt": {"effects": [["poison", 80, 1]]}} fx=venom col=green
- `summon` **추수** {"n": 4, "mobs": ["plague_rat", "scarecrow", "village_ghost"]} fx=dust col=red
- **ULT** `rain` **까마귀 폭풍** {"dmg": 55, "waves": 6} fx=feather col=purple
- dungeon mobs: plague_rat, scarecrow, village_ghost · loot: [['minecraft:hay_block', 8], ['minecraft:pumpkin', 4], ['minecraft:emerald', 6]]
- lines: spawn「까악… 까악… 밭을 밟지 마라…」 enrage「역병이 다시 돈다…」 death「이제야… 쉬는구나…」

#### db_out_desert — 모래 전갈 여왕 세라크 (대상을 통째로 삼킨 모래 굴의 어미)
- dungeon: `out_desert` (모래 전갈 굴 (성곽 남쪽)) · lv 37 (old 26) · grade rare · tier elite · hpx 8 → HP 12168 · rewardMul 25 · style drought · theme gold · move 0.32
- model: `rpg:db_out_desert` → `geometry.rpg.db_out_desert` (8-leg arthropod (claws), 112 cubes, scale 1.35); bones: root, body, head, crown, leg_l1, leg_l2, leg_l3, leg_l4, leg_r1, leg_r2, leg_r3, leg_r4, claw_l, claw_r, tail, eggs
- skill dmg multiplier: ×2.41 (×1.2 more when enraged)
- `cone` **집게 협공** {"R": 6, "dmg": 60} fx=sand col=red
- `charge` **독침 찌르기** {"dmg": 65, "w": 2.4, "opt": {"effects": [["poison", 80, 1]]}} fx=venom col=green
- `wall` **땅속 돌진** {"n": 8, "r": 2.2, "dmg": 50} fx=sand col=red
- `summon` **새끼 부르기** {"n": 4, "mobs": ["sand_scorpion", "scarab"]} fx=dust col=red
- **ULT** `safe` **모래 폭풍** {"dmg": 110} fx=sand col=gold
- dungeon mobs: desert_kobold, sand_lizard, caravan_raider · loot: [['minecraft:gold_ingot', 8], ['minecraft:sand', 32], ['minecraft:emerald', 6]]
- lines: spawn「쉬이이… 대상 하나로는 모자랐지.」 enrage「내 새끼들아! 먹이다!」 death「모래가… 식는다…」

#### db_out_snow — 굶주린 백곰 흰이빨 (겨울마다 마을을 노리는 설원의 폭군)
- dungeon: `out_snow` (굶주린 설원 협곡) · lv 37 (old 26) · grade rare · tier elite · hpx 8 → HP 12168 · rewardMul 25 · style water · theme blue · move 0.34
- model: `rpg:db_out_snow` → `geometry.rpg.db_out_snow` (quadruped, 114 cubes, scale 1.7); bones: root, body, leg_fl, leg_fr, leg_bl, leg_br, head, jaw, tail, wing_l, wing_r
- skill dmg multiplier: ×2.41 (×1.2 more when enraged)
- `cone` **앞발 할퀴기** {"R": 7, "dmg": 65} fx=ice col=white
- `leap` **덮치기** {"r": 4.5, "dmg": 70} fx=ice col=blue
- `nova` **얼음 포효** {"r": 9, "dmg": 45, "opt": {"effects": [["slowness", 80, 2]], "kb": 1.4}} fx=ice col=blue
- `marks` **고드름 낙하** {"n": 2, "r": 2.4, "dmg": 45} fx=ice col=blue
- **ULT** `rings` **눈사태** {"dmg": 65} fx=ice col=blue
- dungeon mobs: snow_wolf, frost_sprite, yeti_cub · loot: [['minecraft:packed_ice', 16], ['minecraft:leather', 12], ['minecraft:emerald', 6]]
- lines: spawn「(낮게 으르렁거린다)」 enrage「(분노한 포효가 협곡을 울린다)」 death「(눈 위로 천천히 쓰러진다)」

#### db_out_east — 용암굴 불도마뱀 이그니스 (깨어나는 화산의 숨구멍을 지키는 도마뱀)
- dungeon: `out_east` (화산 수도원 용암굴) · lv 37 (old 26) · grade rare · tier elite · hpx 8 → HP 12168 · rewardMul 25 · style drought · theme red · move 0.34
- model: `rpg:db_out_east` → `geometry.rpg.db_out_east` (quadruped, 100 cubes, scale 1.2); bones: root, body, leg_fl, leg_fr, leg_bl, leg_br, head, jaw, tail, sail, tailflame, wing_l, wing_r
- skill dmg multiplier: ×2.41 (×1.2 more when enraged)
- `beam` **용암 숨결** {"w": 3, "dmg": 60, "opt": {"fire": 4}} fx=lava col=red
- `charge` **꼬리 휩쓸기** {"dmg": 60} fx=fire col=red
- `marks` **마그마 뱉기** {"n": 2, "r": 2.8, "dmg": 50, "opt": {"fire": 3}} fx=meteor col=red
- `nova` **분화** {"r": 7, "dmg": 60, "opt": {"fire": 4, "kb": 1.2}} fx=lava col=red
- **ULT** `meteor` **화산탄** {"dmg": 65} fx=meteor col=red
- dungeon mobs: ember_newt, ash_bat, ash_monk · loot: [['minecraft:magma_block', 12], ['minecraft:blaze_rod', 4], ['minecraft:emerald', 6]]
- lines: spawn「(용암 거품이 끓어오른다)」 enrage「(등의 가시가 붉게 달아오른다)」 death「(불꽃이 사그라든다)」

#### db_out_island — 해적 선장 바락 (섬 동쪽 해식 동굴을 차지한 해적선단의 우두머리)
- dungeon: `out_island` (해적선단 소굴 (섬 동쪽 해식 동굴)) · lv 37 (old 26) · grade rare · tier elite · hpx 8 → HP 12168 · rewardMul 25 · style water · theme blue · move 0.3
- model: `rpg:db_out_island` → `geometry.rpg.db_out_island` (humanoid, 110 cubes, scale 1.19); bones: root, body, arm_l, fore_l, leg_l, shin_l, arm_r, fore_r, leg_r, shin_r, head, cape_0, cape_1, cape_2, cape_3, cape_4, pauld_l, pauld_r, weapon, parrot, wing_l, wing_r, tail
- skill dmg multiplier: ×2.41 (×1.2 more when enraged)
- `cone` **커틀러스 베기** {"R": 6, "dmg": 60} fx=slash col=red
- `fan` **권총 세 발** {"dmg": 45, "w": 1.8, "L": 18} fx=dust col=red
- `marks` **함포 사격** {"n": 1, "r": 3.6, "dmg": 70} fx=meteor col=red
- `summon` **선원 소집** {"n": 4, "mobs": ["skeleton_pirate", "pirate_parrot"]} fx=dust col=red
- **ULT** `rain` **일제 포격** {"dmg": 55, "waves": 5} fx=meteor col=red
- dungeon mobs: pirate_deckhand, coral_crab, pirate_gunner · loot: [['minecraft:gold_ingot', 10], ['minecraft:gunpowder', 12], ['minecraft:emerald', 6]]
- lines: spawn「흐하하! 이 섬은 바락 선장 거다!」 enrage「대포 장전! 전부 쓸어버려!」 death「바다가… 날 부르는군…」

#### db_out_coast — 갱도의 원혼 도칠 (무너진 갱도에 갇힌 광부장의 넋)
- dungeon: `out_coast` (무너지는 깊은 갱도) · lv 37 (old 26) · grade rare · tier elite · hpx 8 → HP 12168 · rewardMul 25 · style undead · theme purple · move 0.28
- model: `rpg:db_out_coast` → `geometry.rpg.db_out_coast` (ghost humanoid (tentacle/tatter skirt), 78 cubes, scale 1.37); bones: root, body, tent_0, tent_1, tent_2, tent_3, tent_4, tent_5, tent_6, tent_7, tent_8, tent_9, chain_0, chain_1, chain_2, chain_3, arm_l, fore_l, arm_r, fore_r, head, lantern, pick, leg_l, leg_r, wing_l, wing_r, tail
- skill dmg multiplier: ×2.41 (×1.2 more when enraged)
- `cone` **원혼의 곡괭이** {"R": 6, "dmg": 60} fx=soul col=purple
- `wall` **갱도 붕락** {"n": 7, "r": 2.4, "dmg": 55} fx=rock col=red
- `pull` **사슬 끌기** {"r": 5, "dmg": 60} fx=soul col=purple
- `summon` **광부들의 원혼** {"n": 3, "mobs": ["mine_zombie", "coal_golem"]} fx=dust col=red
- **ULT** `safe` **생매장** {"dmg": 110} fx=rock col=purple
- dungeon mobs: mine_zombie, rock_crab, coal_golem · loot: [['minecraft:iron_ingot', 12], ['minecraft:lantern', 2], ['minecraft:emerald', 6]]
- lines: spawn「…누가… 갱도에 불을 켰나…」 enrage「나를 두고 간 놈들… 전부…!」 death「이제… 밖으로… 나가는구나…」

#### db_temple — 깨진 종의 원귀 홍련 (폐사찰 붉은 탑에 묶인 혼례복의 귀신)
- dungeon: `temple` (폐사찰 (하이브즈 남서 바위산 석굴 절터)) · lv 40 (old 30) · grade heroic · tier great · hpx 10 → HP 18900 · rewardMul 50 · style fox · theme red · move 0.28
- model: `rpg:db_temple` → `geometry.rpg.db_temple` (ghost humanoid (tentacle/tatter skirt), 76 cubes, scale 1.44); bones: root, body, tent_0, tent_1, tent_2, tent_3, tent_4, tent_5, tent_6, tent_7, tent_8, tent_9, arm_l, fore_l, arm_r, fore_r, head, hair, bell, talismans, leg_l, leg_r, wing_l, wing_r, tail
- skill dmg multiplier: ×3.00 (×1.2 more when enraged)
- `nova` **깨진 종소리** {"r": 9, "dmg": 55, "opt": {"effects": [["nausea", 80, 0]], "kb": 1.2}} fx=bell col=gold
- `volley` **부적 비** {"r": 2.4, "dmg": 45} fx=petal col=red
- `charge` **머리카락 채찍** {"beam": true, "w": 2.4, "dmg": 60} fx=shadow col=purple
- `pull` **원한의 손길** {"r": 5.5, "dmg": 65} fx=soul col=red
- **ULT** `rings` **백팔 번뇌** {"dmg": 70, "waves": 4} fx=bell col=gold
- dungeon mobs: dokkaebi_fire, maiden_ghost, lantern_golem · loot: [['minecraft:bell', 1], ['minecraft:red_dye', 8], ['minecraft:diamond', 1], ['minecraft:emerald', 6]]
- lines: spawn「…종을… 깨뜨린 게… 너였니…?」 enrage「왜 아무도… 나를 찾지 않았어!」 death「종소리가… 들려…」

#### db_bamboo — 대숲의 왕 흑죽 (대나무 갑옷을 두른 늙은 곰)
- dungeon: `bamboo` (대나무숲) · lv 42 (old 34) · grade rare · tier elite · hpx 8 → HP 18376 · rewardMul 25 · style nature · theme green · move 0.34
- model: `rpg:db_bamboo` → `geometry.rpg.db_bamboo` (quadruped, 111 cubes, scale 1.27); bones: root, body, leg_fl, leg_fr, leg_bl, leg_br, head, jaw, tail, wing_l, wing_r
- skill dmg multiplier: ×2.73 (×1.2 more when enraged)
- `cone` **곰발 휩쓸기** {"R": 7, "dmg": 70} fx=leaf col=red
- `leap` **몸통 내려찍기** {"r": 5, "dmg": 75} fx=dust col=red
- `wall` **죽창 솟기** {"n": 8, "r": 2.2, "dmg": 55} fx=leaf col=green
- `marks` **대나무 투척** {"n": 2, "r": 2.6, "dmg": 50} fx=leaf col=green
- **ULT** `spiral` **대숲 회오리** {"dmg": 65} fx=leaf col=green
- dungeon mobs: red_fox, bamboo_viper, bamboo_bear · loot: [['minecraft:bamboo', 32], ['minecraft:honey_bottle', 4], ['minecraft:emerald', 8]]
- lines: spawn「(대숲이 크게 흔들린다)」 enrage「(대나무를 뿌리째 뽑아 든다)」 death「(대숲에 바람만 남는다)」

#### db_lake — 안개 호수의 갓파 대왕 (머리 접시의 물로 호수를 다스리는 물의 왕)
- dungeon: `lake` (안개 호수 (하이브즈 북쪽)) · lv 45 (old 38) · grade heroic · tier elite · hpx 8 → HP 21944 · rewardMul 25 · style water · theme blue · move 0.3
- model: `rpg:db_lake` → `geometry.rpg.db_lake` (humanoid, 116 cubes, scale 1.29); bones: root, body, arm_l, fore_l, leg_l, shin_l, arm_r, fore_r, leg_r, shin_r, head, pauld_l, pauld_r, weapon, shell, crown, wing_l, wing_r, tail
- skill dmg multiplier: ×3.38 (×1.2 more when enraged)
- `cone` **삼지창 찌르기** {"R": 7, "dmg": 70} fx=water col=blue
- `beam` **물대포** {"w": 3, "dmg": 65, "opt": {"kb": 2}} fx=water col=blue
- `marks` **물기둥** {"n": 2, "r": 2.8, "dmg": 55} fx=water col=blue
- `summon` **호수 신하** {"n": 3, "mobs": ["kappa", "armor_crab", "mist_jelly"]} fx=dust col=red
- **ULT** `rings` **호수 해일** {"dmg": 70} fx=water col=blue
- dungeon mobs: mist_jelly, kappa, armor_crab, river_raider, raider_crossbow, river_croc · loot: [['minecraft:prismarine_shard', 12], ['minecraft:kelp', 16], ['minecraft:emerald', 8]]
- lines: spawn「꾸르륵… 호수에 돌을 던진 게 누구냐.」 enrage「접시의 물이… 넘친다!」 death「물이… 말라… 간다…」

#### db_moon_forest — 달빛 사슴왕 은월 (흰 범의 발톱 자국을 지켜 온 숲의 왕)
- dungeon: `moon_forest` (달빛 숲) · lv 49 (old 42) · grade legendary · tier great · hpx 10 → HP 32270 · rewardMul 50 · style nature · theme white · move 0.34
- model: `rpg:db_moon_forest` → `geometry.rpg.db_moon_forest` (quadruped, 249 cubes, scale 0.95); bones: root, body, leg_fl, leg_fr, leg_bl, leg_br, head, ear_l, ear_r, jaw, halo, tail, wing_l, wing_r, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×4.29 (×1.2 more when enraged)
- `charge` **뿔 돌진** {"dmg": 75} fx=star col=white
- `volley` **월광 낙하** {"r": 2.8, "dmg": 55} fx=star col=white
- `fan` **초승달 베기** {"dmg": 60, "angles": [-35, -12, 12, 35]} fx=slash col=blue
- `heal` **달빛 치유** {"pct": 0.025} fx=dust col=red
- **ULT** `pullnova` **만월** {"dmg": 140, "r": 11} fx=star col=white
- dungeon mobs: night_owl, moon_stag, treant · loot: [['minecraft:amethyst_shard', 12], ['minecraft:glowstone', 8], ['minecraft:diamond', 2]]
- lines: spawn「흰 범의 흔적을 좇는 자여, 그 자격을 보여라.」 enrage「달이 차오른다…」 death「자격이… 있구나. 서쪽으로 가라.」

#### db_x_ice_43 — 서리 선착장의 마녀 하일라 (얼어붙은 배를 지키는 겨울 마녀)
- dungeon: `x_ice_43` (서쪽 끝 얼음 선착장) · lv 45 (old 38) · grade heroic · tier elite · hpx 8 → HP 21944 · rewardMul 25 · style water · theme blue · move 0.27
- model: `rpg:db_x_ice_43` → `geometry.rpg.db_x_ice_43` (robed humanoid (skirt, no shin), 113 cubes, scale 1.09); bones: root, body, skirt_0, skirt_1, skirt_2, skirt_3, skirt_4, skirt_5, skirt_6, skirt_7, arm_l, fore_l, arm_r, fore_r, head, orbit, weapon, crown, frostcape, leg_l, leg_r, wing_l, wing_r, tail
- skill dmg multiplier: ×3.38 (×1.2 more when enraged)
- `beam` **서리 광선** {"w": 2.4, "dmg": 60, "opt": {"effects": [["slowness", 60, 2]]}} fx=ice col=blue
- `marks` **얼음 결정** {"n": 3, "r": 2.4, "dmg": 45} fx=ice col=blue
- `cross` **빙하 십자** {"L": 15, "w": 3, "dmg": 60} fx=ice col=blue
- `summon` **서리 정령** {"n": 3, "mobs": ["ice_wisp", "ice_imp", "frost_knight"]} fx=dust col=red
- **ULT** `safe` **절대 영도** {"dmg": 130, "opt": {"effects": [["slowness", 100, 3]]}} fx=ice col=blue
- dungeon mobs: frost_wolf, ice_shard_golem, frost_spider, frost_sprite · loot: [['minecraft:blue_ice', 12], ['minecraft:diamond', 2], ['minecraft:emerald', 6]]
- lines: spawn「배는 떠나지 않아. 너도 마찬가지야.」 enrage「영원히 얼어붙어라!」 death「봄이… 오는구나…」

#### db_crystal_tomb — 수정 무덤 파수꾼 (순서를 어긴 자를 벌하는 수정 거상)
- dungeon: `crystal_tomb` (수정 무덤) · lv 54 (old 46) · grade legendary · tier great · hpx 10 → HP 37490 · rewardMul 50 · style brute · theme purple · move 0.24
- model: `rpg:db_crystal_tomb` → `geometry.rpg.db_crystal_tomb` (humanoid, 277 cubes, scale 1.09); bones: root, body, torso, arm_l, fore_l, arm_r, fore_r, leg_l, shin_l, leg_r, shin_r, head, jaw, sigils, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×4.73 (×1.2 more when enraged)
- `cone` **수정 주먹** {"R": 7, "dmg": 75} fx=crystal col=purple
- `wall` **수정 첨탑** {"n": 8, "r": 2.4, "dmg": 60} fx=crystal col=purple
- `cross` **프리즘 광선** {"L": 18, "w": 2.6, "dmg": 65, "x": true} fx=crystal col=pink
- `nova` **공명** {"r": 9, "dmg": 60} fx=crystal col=purple
- **ULT** `safe` **수정 판결** {"dmg": 150, "n": 4} fx=crystal col=purple
- dungeon mobs: skeleton_soldier, crystal_spider, crystal_golem, red_hyena, plateau_ogre · loot: [['minecraft:amethyst_block', 6], ['minecraft:diamond', 3]]
- lines: spawn「순서를… 어겼다. 판결을… 내린다.」 enrage「수정이… 노래한다.」 death「순서가… 바로잡혔다…」

#### db_cathedral — 타락한 대주교 베르마스 (스테인드글라스 뒤에서 금지된 기도를 올린 자)
- dungeon: `cathedral` (무너진 성당) · lv 59 (old 50) · grade legendary · tier great · hpx 10 → HP 43100 · rewardMul 50 · style knight · theme purple · move 0.27
- model: `rpg:db_cathedral` → `geometry.rpg.db_cathedral` (robed humanoid (skirt, no shin), 252 cubes, scale 0.93); bones: root, body, skirt_0, skirt_1, skirt_2, skirt_3, skirt_4, skirt_5, skirt_6, skirt_7, leg_l, leg_r, arm_l, fore_l, arm_r, fore_r, head, jaw, wing_l, wing_r, glass, weapon, book, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×5.16 (×1.2 more when enraged)
- `beam` **타락한 성광** {"w": 2.8, "dmg": 70} fx=void col=purple
- `volley` **깨진 유리비** {"r": 2.6, "dmg": 55} fx=crystal col=pink
- `pull` **고해의 사슬** {"r": 6, "dmg": 75} fx=soul col=purple
- `summon` **타락한 성가대** {"n": 3, "mobs": ["zealot", "gargoyle", "cursed_armor"]} fx=dust col=red
- **ULT** `pullnova` **최후의 미사** {"dmg": 160} fx=void col=purple
- dungeon mobs: zealot, gargoyle, cursed_armor · loot: [['minecraft:purple_stained_glass', 16], ['minecraft:diamond', 3]]
- lines: spawn「고해하라. 그리고 사라져라.」 enrage「신은 침묵했다. 그러니 내가 말하노라!」 death「빛이… 이렇게… 따뜻했던가…」

#### db_pyramid — 파라오 세트안크 (왕의 무덤에서 깨어난 저주받은 군주)
- dungeon: `pyramid` (피라미드) · lv 63 (old 54) · grade legendary · tier great · hpx 10 → HP 49090 · rewardMul 50 · style drought · theme gold · move 0.27
- model: `rpg:db_pyramid` → `geometry.rpg.db_pyramid` (robed humanoid (skirt, no shin), 239 cubes, scale 1.13); bones: root, body, skirt_0, skirt_1, skirt_2, skirt_3, skirt_4, skirt_5, skirt_6, skirt_7, leg_l, leg_r, arm_l, fore_l, arm_r, fore_r, head, weapon, flail, orbit, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×5.51 (×1.2 more when enraged)
- `beam` **태양의 눈** {"w": 3, "dmg": 70} fx=sand col=gold
- `marks` **저주의 상형** {"n": 2, "r": 3, "dmg": 60, "opt": {"effects": [["weakness", 100, 0]]}} fx=sand col=gold
- `cross` **생명의 열쇠** {"L": 16, "w": 3, "dmg": 65} fx=holy col=gold
- `summon` **무덤의 시종** {"n": 4, "mobs": ["mummy", "scarab", "anubis_guard"]} fx=dust col=red
- **ULT** `safe` **모래 무덤** {"dmg": 150} fx=sand col=gold
- dungeon mobs: scarab, mummy, anubis_guard · loot: [['minecraft:gold_block', 3], ['minecraft:diamond', 3]]
- lines: spawn「누가 감히 왕의 잠을 깨웠느냐.」 enrage「모래의 신이여, 저주를 내리소서!」 death「영원한… 잠으로…」

#### db_x_desert_13 — 테라코타 거신 병사 (주황 신전을 지키던 흙의 장군)
- dungeon: `x_desert_13` (주황 테라코타 신전) · lv 68 (old 58) · grade heroic · tier elite · hpx 8 → HP 44376 · rewardMul 25 · style brute · theme red · move 0.24
- model: `rpg:db_x_desert_13` → `geometry.rpg.db_x_desert_13` (humanoid, 298 cubes, scale 0.72); bones: root, body, torso, arm_r, fore_r, arm_l, fore_l, leg_l, shin_l, leg_r, shin_r, pauld_l, pauld_r, head, jaw, weapon, shieldT, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×5.10 (×1.2 more when enraged)
- `charge` **창 돌격** {"dmg": 75, "w": 2.6} fx=dust col=red
- `cone` **창대 휩쓸기** {"R": 8, "dmg": 70} fx=rock col=red
- `wall` **진군** {"n": 8, "r": 2.4, "dmg": 60} fx=rock col=red
- `nova` **흙의 진동** {"r": 9, "dmg": 65} fx=dust col=red
- **ULT** `spiral` **흙의 진법** {"dmg": 70} fx=rock col=red
- dungeon mobs: anubis_guard, mummy, sand_golem, sand_scorpion · loot: [['minecraft:terracotta', 24], ['minecraft:diamond', 3]]
- lines: spawn「…성역… 수호…」 enrage「…균열… 분노…」 death「…흙으로…」

#### db_deep_cave — 심해 아귀왕 등불턱 (빛 없는 해저 유적에서 미끼를 흔드는 포식자)
- dungeon: `deep_cave` (침수된 해안 유적 (심해 동굴)) · lv 77 (old 66) · grade legendary · tier elite · hpx 8 → HP 55496 · rewardMul 25 · style water · theme blue · move 0.26
- model: `rpg:db_deep_cave` → `geometry.rpg.db_deep_cave` (serpent (seg_1-5), 197 cubes, scale 1.26); bones: root, body, seg_1, seg_2, seg_3, seg_4, seg_5, tail, head, jaw, lure, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×6.74 (×1.2 more when enraged)
- `cone` **통째로 삼키기** {"R": 7, "dmg": 85} fx=water col=blue
- `pull` **미끼 빛** {"r": 6, "dmg": 80} fx=water col=blue
- `charge` **물살 돌진** {"dmg": 80} fx=water col=blue
- `marks` **먹물** {"n": 2, "r": 3, "dmg": 55, "opt": {"effects": [["blindness", 60, 0]]}} fx=ink col=purple
- **ULT** `rings` **심해 수압** {"dmg": 80} fx=water col=blue
- dungeon mobs: jellyfish, deep_crab, drowned_diver · loot: [['minecraft:heart_of_the_sea', 1], ['minecraft:prismarine_crystals', 16], ['minecraft:diamond', 3]]
- lines: spawn「(어둠 속에서 등불 하나가 흔들린다)」 enrage「(등불이 붉게 변한다)」 death「(등불이 꺼진다)」

#### db_ruins — 황금 깃털뱀 코아틀 (덩굴에 묻힌 황금 유적의 옛 신)
- dungeon: `ruins` (고대 유적) · lv 80 (old 70) · grade legendary · tier great · hpx 10 → HP 76900 · rewardMul 50 · style nature · theme gold · move 0.26
- model: `rpg:db_ruins` → `geometry.rpg.db_ruins` (serpent (seg_1-5), 214 cubes, scale 1.52); bones: root, body, seg_1, seg_2, seg_3, seg_4, seg_5, tail, head, jaw, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×7.00 (×1.2 more when enraged)
- `beam` **태양 숨결** {"w": 3, "dmg": 80} fx=holy col=gold
- `fan` **깃털 투척** {"dmg": 65, "angles": [-30, -10, 10, 30]} fx=feather col=gold
- `wall` **똬리 진동** {"n": 8, "r": 2.6, "dmg": 70} fx=leaf col=green
- `summon` **유물 깨우기** {"n": 3, "mobs": ["relic_spirit", "ancient_snake", "stone_guardian"]} fx=dust col=red
- **ULT** `meteor` **태양 낙하** {"dmg": 90} fx=holy col=gold
- dungeon mobs: relic_spirit, ancient_snake, stone_guardian · loot: [['minecraft:gold_block', 4], ['minecraft:diamond', 4]]
- lines: spawn「황금을 탐하는 자, 깃털 아래 쓰러지리라.」 enrage「태양이 내 깃털에 머문다!」 death「다시… 잠들 시간이로군…」

#### db_dead_plain — 망자의 장군 아크론 (해저 신전 터에 군대를 세운 망령 장군)
- dungeon: `dead_plain` (망자의 평원 (모래에 묻힌 해저 신전 터)) · lv 82 (old 74) · grade legendary · tier great · hpx 10 → HP 84810 · rewardMul 50 · style undead · theme green · move 0.3
- model: `rpg:db_dead_plain` → `geometry.rpg.db_dead_plain` (humanoid, 280 cubes, scale 0.9); bones: root, body, torso, pauld_l, arm_l, fore_l, leg_l, shin_l, pauld_r, arm_r, fore_r, leg_r, shin_r, head, jaw, weapon, cape_0, cape_1, cape_2, cape_3, cape_4, cape_5, standard, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×7.17 (×1.2 more when enraged)
- `cone` **망령 미늘창** {"R": 9, "dmg": 90} fx=skull col=green
- `charge` **망령 기마 돌격** {"dmg": 90, "w": 4} fx=soul col=green
- `volley` **망령 화살비** {"r": 2.6, "dmg": 60} fx=bone col=green
- `summon` **망자 군단** {"n": 4, "mobs": ["wailing_ghost", "skeleton_mage", "death_knight"]} fx=dust col=red
- **ULT** `spiral` **망자의 진형** {"dmg": 85} fx=skull col=green
- dungeon mobs: wailing_ghost, skeleton_mage, death_knight · loot: [['minecraft:wither_skeleton_skull', 1], ['minecraft:netherite_scrap', 2], ['minecraft:diamond', 4]]
- lines: spawn「열을 맞춰라. 산 자가 왔다.」 enrage「전군, 돌격!」 death「드디어… 퇴각… 명령이…」

#### db_rift — 균열의 여왕 릴리트 (거미줄 숲의 검은 틈을 열어젖힌 마녀)
- dungeon: `rift` (마계 균열 (거미줄 숲의 검은 틈)) · lv 85 (old 78) · grade legendary · tier great · hpx 10 → HP 93110 · rewardMul 50 · style knight · theme purple · move 0.27
- model: `rpg:db_rift` → `geometry.rpg.db_rift` (robed humanoid (skirt, no shin), 247 cubes, scale 1.08); bones: root, body, skirt_0, skirt_1, skirt_2, skirt_3, skirt_4, skirt_5, skirt_6, skirt_7, arm_l, fore_l, arm_r, fore_r, head, jaw, wing_l, wing_r, weapon, orbit, leg_l, leg_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×7.44 (×1.2 more when enraged)
- `beam` **공허 광선** {"w": 3, "dmg": 85} fx=void col=purple
- `pull` **심연의 손** {"r": 6, "dmg": 90} fx=void col=purple
- `fan` **가시 채찍** {"dmg": 75} fx=shadow col=pink
- `summon` **균열 소환** {"n": 4, "mobs": ["imp", "succubus", "demon_bat"]} fx=dust col=red
- **ULT** `pullnova` **차원 붕괴** {"dmg": 170, "r": 13} fx=void col=purple
- dungeon mobs: imp, succubus, demon_bat · loot: [['minecraft:crying_obsidian', 8], ['minecraft:netherite_scrap', 2], ['minecraft:diamond', 4]]
- lines: spawn「어서 와. 틈 너머가 궁금했지?」 enrage「이 세계도 금방 찢어질 거야!」 death「틈이… 닫혀…」

#### db_giant_valley — 거인왕 요툰 (해안 산맥 꼭대기에서 왕을 자처하는 거인)
- dungeon: `giant_valley` (거인의 설산 (해안 산맥 정상)) · lv 91 (old 86) · grade legendary · tier great · hpx 10 → HP 110850 · rewardMul 50 · style brute · theme white · move 0.28
- model: `rpg:db_giant_valley` → `geometry.rpg.db_giant_valley` (humanoid, 380 cubes, scale 0.9); bones: root, body, torso, arm_r, fore_r, arm_l, fore_l, leg_l, shin_l, leg_r, shin_r, cape_0, cape_1, cape_2, cape_3, cape_4, cape_5, cape_6, cape_7, cape_8, pauld_l, pauld_r, head, jaw, crown, weapon, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×7.96 (×1.2 more when enraged)
- `cone` **거목 곤봉** {"R": 10, "dmg": 100} fx=dust col=red
- `marks` **바위 투척** {"n": 1, "r": 4, "dmg": 95} fx=boulder col=red
- `wall` **대지 가르기** {"n": 9, "r": 2.8, "dmg": 85} fx=rock col=red
- `leap` **거인의 도약** {"r": 6, "dmg": 100, "arc": 10} fx=rock col=red
- **ULT** `meteor` **산맥 붕괴** {"dmg": 100, "r": 4.2} fx=boulder col=red
- dungeon mobs: giant_eagle, giant_boar, hill_giant, canyon_wyvern, mountain_hunter, cliff_ram · loot: [['minecraft:iron_block', 6], ['minecraft:netherite_scrap', 3], ['minecraft:diamond', 5]]
- lines: spawn「작은 왕이로군. 거인의 왕좌 앞에 무릎 꿇어라.」 enrage「산이 곧 나의 칼이다!」 death「왕관은… 가져가라…」

#### db_dragon_nest — 용족의 어미 아즈다하 (협곡 목조 요새에서 알을 품은 늙은 와이번)
- dungeon: `dragon_nest` (용의 둥지 (동쪽 협곡 목조 요새)) · lv 91 (old 86) · grade legendary · tier great · hpx 10 → HP 110850 · rewardMul 50 · style water · theme green · move 0.3
- model: `rpg:db_dragon_nest` → `geometry.rpg.db_dragon_nest` (winged biped-bird/wyvern (neck, 2 legs), 251 cubes, scale 1.08); bones: root, body, neck, head, jaw, wing_l, wing_r, leg_l, leg_r, tail, eggs, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×7.96 (×1.2 more when enraged)
- `beam` **독룡 숨결** {"w": 3.4, "dmg": 95, "opt": {"effects": [["poison", 100, 1]]}} fx=venom col=green
- `cone` **발톱 할퀴기** {"R": 8, "dmg": 95} fx=slash col=green
- `leap` **급강하** {"r": 5.5, "dmg": 100, "arc": 12} fx=feather col=green
- `summon` **용족 호위** {"n": 3, "mobs": ["kobold", "drake", "green_wyvern"]} fx=dust col=red
- **ULT** `rain` **독룡의 비** {"dmg": 80, "waves": 6} fx=venom col=green
- dungeon mobs: kobold, drake, green_wyvern · loot: [['minecraft:dragon_breath', 4], ['minecraft:netherite_scrap', 3], ['minecraft:diamond', 5]]
- lines: spawn「(알을 감싸며 낮게 으르렁거린다)」 enrage「(날개를 펼치며 하늘을 가린다)」 death「(마지막으로 알을 바라본다)」

#### db_abyss — 공허 군주 닐 (얼음 성채 아래 빛을 삼키는 심연의 주인)
- dungeon: `abyss` (공허 심연 (서쪽 끝 얼음 성채)) · lv 98 (old 94) · grade legendary · tier great · hpx 10 → HP 130130 · rewardMul 50 · style knight · theme purple · move 0.27
- model: `rpg:db_abyss` → `geometry.rpg.db_abyss` (robed humanoid (skirt, no shin), 272 cubes, scale 1.02); bones: root, body, skirt_0, skirt_1, skirt_2, skirt_3, skirt_4, skirt_5, skirt_6, skirt_7, arm_l, fore_l, arm_r, fore_r, head, jaw, crown, xarm_l, xarm_r, void, leg_l, leg_r, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×8.58 (×1.2 more when enraged)
- `beam` **무(無)의 광선** {"w": 3.2, "dmg": 110} fx=void col=purple
- `pull` **공허 중력** {"r": 7, "dmg": 115} fx=void col=purple
- `cross` **차원 절단** {"L": 18, "w": 3, "dmg": 100, "x": true} fx=void col=purple
- `volley` **꺼진 별** {"r": 2.8, "dmg": 80} fx=star col=white
- **ULT** `pullnova` **사건의 지평선** {"dmg": 200, "r": 14} fx=void col=purple
- dungeon mobs: void_spirit, void_spider, abyss_knight · loot: [['minecraft:echo_shard', 6], ['minecraft:netherite_ingot', 1], ['minecraft:diamond', 6]]
- lines: spawn「빛은 손님일 뿐이다. 이곳의 주인은 어둠이지.」 enrage「보아라, 아무것도 없는 것을!」 death「공허도… 끝이… 있었나…」

#### db_chaos_throne — 혼돈의 왕 카오스 (세계수 밑동, 혼돈의 왕좌에 앉은 자)
- dungeon: `chaos_throne` (혼돈 왕좌 (세계수 밑동)) · lv 120 (old 100) · grade legendary · tier great · hpx 10 → HP 145600 · rewardMul 50 · style knight · theme red · move 0.3
- model: `rpg:db_chaos_throne` → `geometry.rpg.db_chaos_throne` (humanoid, 493 cubes, scale 0.84); bones: root, body, torso, pauld_l, pauld_r, arm_r, fore_r, arm_l, fore_l, leg_l, shin_l, leg_r, shin_r, head, jaw, crown, weapon, wing_l, wing_r, cape_0, cape_1, cape_2, cape_3, cape_4, cape_5, fire, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×10.50 (×1.2 more when enraged)
- `cone` **혼돈의 대검** {"R": 10, "dmg": 120} fx=void col=red
- `cross` **세계 가르기** {"L": 20, "w": 3.4, "dmg": 115} fx=lava col=red
- `pull` **혼돈의 아가리** {"r": 7, "dmg": 120} fx=void col=purple
- `volley` **멸망의 비** {"r": 3, "dmg": 90, "waves": 5} fx=meteor col=red
- `summon` **사도 소환** {"n": 3, "mobs": ["chaos_blob", "void_titan", "chaos_lord_spawn"]} fx=dust col=red
- **ULT** `meteor` **세계의 끝** {"dmg": 130, "waves": 5} fx=meteor col=red
- dungeon mobs: chaos_blob, void_titan, chaos_lord_spawn · loot: [['minecraft:nether_star', 1], ['minecraft:netherite_ingot', 2], ['minecraft:diamond', 8]]
- lines: spawn「여기까지 왔구나, 군주여. 봉인할 테냐, 지배할 테냐?」 enrage「세계는 원래 혼돈이었다!」 death「선택은… 너의 몫이다…」

#### db_spare_bonehound — 해골 사냥개 군주 가름 (묘지를 떠도는 뼈의 사냥개 무리 우두머리)
- dungeon: `None` (None) · lv 35 (old 24) · grade rare · tier elite · hpx 8 → HP 10808 · rewardMul 25 · style undead · theme green · move 0.34
- model: `rpg:db_spare_bonehound` → `geometry.rpg.db_spare_bonehound` (quadruped, 101 cubes, scale 1.43); bones: root, body, leg_fl, leg_fr, leg_bl, leg_br, head, jaw, tail, wing_l, wing_r
- skill dmg multiplier: ×2.27 (×1.2 more when enraged)
- `cone` **물어뜯기** {"R": 6, "dmg": 60} fx=bone col=green
- `leap` **덮치기** {"r": 4, "dmg": 65} fx=skull col=green
- `charge` **사냥 돌진** {"dmg": 60} fx=bone col=green
- `summon` **무리 부르기** {"n": 3, "mobs": ["bone_spider", "skull_swarm", "skeleton_soldier"]} fx=dust col=red
- **ULT** `rain` **뼈 사냥** {"dmg": 55, "waves": 5} fx=bone col=green
- dungeon mobs: — · loot: [['minecraft:bone_block', 8], ['minecraft:emerald', 6]]
- lines: spawn「(뼈 부딪히는 소리가 사방에서 울린다)」 enrage「(눈구멍의 불이 커진다)」 death「(뼈가 우수수 무너진다)」

#### db_spare_lion — 흑철 갈기 사자왕 (철갑 갈기를 두른 초원의 폭군)
- dungeon: `None` (None) · lv 46 (old 40) · grade heroic · tier elite · hpx 8 → HP 23840 · rewardMul 25 · style brute · theme gold · move 0.34
- model: `rpg:db_spare_lion` → `geometry.rpg.db_spare_lion` (quadruped, 271 cubes, scale 1.2); bones: root, body, leg_fl, leg_fr, leg_bl, leg_br, head, ear_l, ear_r, jaw, crown, tail, wing_l, wing_r, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×3.45 (×1.2 more when enraged)
- `cone` **철갑 앞발** {"R": 7, "dmg": 75} fx=slash col=gold
- `leap` **왕의 도약** {"r": 5, "dmg": 80} fx=dust col=gold
- `nova` **왕의 포효** {"r": 10, "dmg": 55, "opt": {"effects": [["weakness", 100, 0]], "kb": 1.6}} fx=dust col=gold
- `charge` **갈기 돌진** {"dmg": 75} fx=dust col=red
- `summon` **무리 부르기** {"n": 3, "mobs": ["jungle_panther", "giant_boar"]} fx=dust col=red
- **ULT** `rings` **초원의 왕** {"dmg": 70} fx=dust col=gold
- dungeon mobs: — · loot: [['minecraft:iron_block', 3], ['minecraft:leather', 16], ['minecraft:diamond', 2]]
- lines: spawn「(땅이 울리는 포효)」 enrage「(갈기의 철판이 곤두선다)」 death「(왕관 같은 갈기가 내려앉는다)」

#### db_spare_bronze — 청동 태엽 거상 (멈춘 공방에서 홀로 깨어난 전쟁 기계)
- dungeon: `None` (None) · lv 61 (old 52) · grade heroic · tier elite · hpx 8 → HP 36840 · rewardMul 25 · style brute · theme gold · move 0.24
- model: `rpg:db_spare_bronze` → `geometry.rpg.db_spare_bronze` (humanoid, 243 cubes, scale 0.99); bones: root, body, torso, arm_l, fore_l, arm_r, fore_r, leg_l, shin_l, leg_r, shin_r, head, jaw, gear, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×4.57 (×1.2 more when enraged)
- `cone` **증기 주먹** {"R": 7, "dmg": 75} fx=gear col=gold
- `beam` **증기 포** {"w": 3, "dmg": 75} fx=dust col=white
- `cross` **톱니 십자** {"L": 15, "w": 2.6, "dmg": 65, "x": true} fx=gear col=gold
- `marks` **리벳 낙하** {"n": 3, "r": 2.4, "dmg": 50} fx=gear col=gold
- `summon` **태엽 병정** {"n": 3, "mobs": ["clockwork_soldier", "redstone_golem"]} fx=dust col=red
- **ULT** `spiral` **태엽 폭주** {"dmg": 70} fx=gear col=gold
- dungeon mobs: — · loot: [['minecraft:copper_block', 6], ['minecraft:redstone_block', 3], ['minecraft:diamond', 2]]
- lines: spawn「…태엽… 감김… 교전 개시…」 enrage「…과부하… 출력 최대…」 death「…태엽… 풀림…」

#### db_spare_crab — 산호 갑각 대게왕 (침몰한 함대 위에 산호 왕좌를 쌓은 바다의 왕)
- dungeon: `None` (None) · lv 72 (old 62) · grade heroic · tier elite · hpx 8 → HP 49784 · rewardMul 25 · style water · theme blue · move 0.32
- model: `rpg:db_spare_crab` → `geometry.rpg.db_spare_crab` (8-leg arthropod (claws), 274 cubes, scale 1.34); bones: root, body, head, jaw, claw_l, claw_r, leg_l1, leg_l2, leg_l3, leg_l4, leg_r1, leg_r2, leg_r3, leg_r4, crown, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×5.40 (×1.2 more when enraged)
- `cone` **집게 협공** {"R": 7, "dmg": 80} fx=water col=blue
- `charge` **옆걸음 돌진** {"dmg": 75, "w": 4} fx=water col=blue
- `marks` **거품 포탄** {"n": 2, "r": 3, "dmg": 55} fx=water col=blue
- `nova` **등딱지 회전** {"r": 8, "dmg": 70} fx=water col=blue
- `summon` **바다 신하** {"n": 3, "mobs": ["deep_crab", "barnacle_golem", "jellyfish"]} fx=dust col=red
- **ULT** `rings` **밀물** {"dmg": 75} fx=water col=blue
- dungeon mobs: — · loot: [['minecraft:nautilus_shell', 3], ['minecraft:prismarine_crystals', 16], ['minecraft:diamond', 3]]
- lines: spawn「(집게가 탁, 탁 부딪힌다)」 enrage「(등딱지의 산호가 빛난다)」 death「(거품을 뿜으며 가라앉는다)」

#### db_spare_storm — 폭풍 원소 핵 볼테인 (번개 구름이 뭉쳐 생긴 살아 있는 폭풍)
- dungeon: `None` (None) · lv 81 (old 72) · grade legendary · tier elite · hpx 8 → HP 64648 · rewardMul 25 · style knight · theme blue · move 0.28
- model: `rpg:db_spare_storm` → `geometry.rpg.db_spare_storm` (humanoid, 253 cubes, scale 0.87); bones: root, body, torso, arm_l, fore_l, arm_r, fore_r, head, jaw, orbit, leg_l, leg_r, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×7.09 (×1.2 more when enraged)
- `volley` **낙뢰** {"r": 2.8, "dmg": 70} fx=storm col=blue
- `beam` **번개 줄기** {"w": 2.6, "dmg": 80} fx=bolt col=blue
- `cross` **정전기 십자** {"L": 16, "w": 2.6, "dmg": 70} fx=bolt col=gold
- `nova` **천둥** {"r": 9, "dmg": 70} fx=storm col=blue
- `summon` **바람 정령** {"n": 3, "mobs": ["wind_spirit", "storm_eagle"]} fx=dust col=red
- **ULT** `rain` **뇌우** {"dmg": 65, "waves": 7} fx=storm col=blue
- dungeon mobs: — · loot: [['minecraft:lightning_rod', 4], ['minecraft:glowstone', 12], ['minecraft:diamond', 3]]
- lines: spawn「(공기가 찌릿찌릿 떨린다)」 enrage「(핵이 눈부시게 번쩍인다)」 death「(구름이 흩어진다)」

#### db_spare_thunderbird — 벼락새 왕 천뢰 (구름 위 둥지에서 내려온 번개의 새)
- dungeon: `None` (None) · lv 90 (old 84) · grade legendary · tier elite · hpx 8 → HP 85016 · rewardMul 25 · style knight · theme gold · move 0.3
- model: `rpg:db_spare_thunderbird` → `geometry.rpg.db_spare_thunderbird` (winged biped-bird/wyvern (neck, 2 legs), 211 cubes, scale 1.1); bones: root, body, leg_l, leg_r, neck, head, jaw, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×7.88 (×1.2 more when enraged)
- `leap` **벼락 급강하** {"r": 5.5, "dmg": 100, "arc": 12} fx=bolt col=gold
- `fan` **번개 깃털** {"dmg": 80, "angles": [-36, -12, 12, 36]} fx=feather col=gold
- `volley` **뇌전 낙하** {"r": 2.8, "dmg": 75} fx=storm col=blue
- `nova` **폭풍 날갯짓** {"r": 10, "dmg": 70, "opt": {"kb": 2.6, "up": 0.8}} fx=feather col=white
- `summon` **폭풍 새 떼** {"n": 3, "mobs": ["storm_eagle", "giant_eagle"]} fx=dust col=red
- **ULT** `rain` **천뢰** {"dmg": 80, "waves": 6} fx=bolt col=gold
- dungeon mobs: — · loot: [['minecraft:phantom_membrane', 12], ['minecraft:netherite_scrap', 2], ['minecraft:diamond', 5]]
- lines: spawn「(하늘이 갈라지는 울음소리)」 enrage「(깃털마다 번개가 튄다)」 death「(마지막 천둥이 멀어진다)」

#### db_spare_gatekeeper — 지옥문 수문장 바르골 (쇠사슬로 지옥문을 묶어 둔 거대한 악마)
- dungeon: `None` (None) · lv 98 (old 94) · grade legendary · tier elite · hpx 8 → HP 104104 · rewardMul 25 · style knight · theme red · move 0.3
- model: `rpg:db_spare_gatekeeper` → `geometry.rpg.db_spare_gatekeeper` (humanoid, 443 cubes, scale 0.79); bones: root, body, torso, arm_r, fore_r, arm_l, fore_l, leg_l, shin_l, leg_r, shin_r, pauld_l, pauld_r, head, jaw, key, weapon, chain_r, chain_l, gate, wing_l, wing_r, tail, p2_aura, p2_crown, p2_wings
- skill dmg multiplier: ×8.58 (×1.2 more when enraged)
- `cone` **지옥 대검** {"R": 10, "dmg": 115} fx=lava col=red
- `pull` **지옥 사슬** {"r": 6, "dmg": 110} fx=fire col=red
- `wall` **지옥불 길** {"n": 9, "r": 2.6, "dmg": 95, "opt": {"fire": 5}} fx=fire col=red
- `summon` **문지기 사냥개** {"n": 3, "mobs": ["demon_guard", "hell_priest", "imp"]} fx=dust col=red
- **ULT** `meteor` **지옥문 개방** {"dmg": 110, "waves": 5} fx=meteor col=red
- dungeon mobs: — · loot: [['minecraft:netherite_ingot', 1], ['minecraft:blaze_rod', 16], ['minecraft:diamond', 6]]
- lines: spawn「문을 지나려면 나를 지나야 한다.」 enrage「사슬을 풀겠다! 지옥이 넘친다!」 death「문이… 열린다… 조심해라…」