# Arcania RPG V12.370 — World / named bosses (analysis for redesign)

Source: `arc/bp` + `arc/rp` (read-only). Every number below comes from the code. Times are in **ticks** (20 t = 1 s) and distances in **blocks**.
"Base dmg" is the number passed to `hurt()`. The damage actually dealt is `base × grade.dmg × lvMul × (enraged ? 1.2 : 1)` (see §1.6).

---

## 0. TL;DR — what actually exists

**Correction to the brief:** `baekho.js`, `cheongryong.js`, `hyeonmu.js`, `jujak.js`, `heukryong.js` and `fiends.js` contain **no boss AI**. They are **player skill-weapon** scripts:
- 백호의 도끼 `rpg:baekho_axe`
- 청룡의 창 `rpg:cheongryong_sword`
- 현무의 방패 `rpg:hyeonmu_shield`
- 주작의 활 `rpg:jujak_bow`
- 흑룡의 검 `rpg:heukryong_sword`
- 사흉 weapons: 혼돈의 낫, 궁기의 쌍발톱, 도올의 대망치, 도철의 아가리

They are the *rewards* for the hidden boss quests. The other two scripts are not bosses either:
- `redkeep.js` is the Red Keep sea-fortress site script (waystone, boats, intro).
- `memory_stage.js` is the cutscene "memory stage" system.

Neither spawns a named boss. Red Keep and memory fights use regular `rpg:m_*` mobs.

**All named-boss AI lives in `bosses.js`.** The one exception is `prism_dragon`, which has its own standalone script, `prism_boss.js`.

`bosses.js` defines **27** bosses:
- the 18 listed in its header
- 9 more defined later in the file through `bossDef()`, all sharing the generic "SK9" skill templates: bandit_chief, spider_queen, swamp_witch, lava_lord, frost_giant, kraken, lich_king, demon_lord, storm_griffon

The 37 `db_*` dungeon bosses (`dbosses.js`) plug into the same engine through `registerBosses()`. They are out of scope here.

### Wiring status (who actually spawns them)

| Boss key (entity id) | 한글 | Spawned in normal play by | Status |
|---|---|---|---|
| bandit_chief | 도적 두목 | dungeon spawner `bandit_camp` (mobs.js `DG.boss`) + main_01_10 quest | **LIVE** |
| spider_queen | 거미 여왕 | dungeon `spider_nest` + main_11_25 | **LIVE** |
| swamp_witch | 늪의 마녀 | dungeon `swamp` + main_11_25 | **LIVE** |
| goblin_king | 고블린 왕 | dungeon `goblin_fortress`, field anchor `x_ruin_0`, quest_world/main_11_25 | **LIVE** |
| dokkaebi | 도깨비 대장 | dungeon `dokkaebi_market` (main_29) | **LIVE** |
| gumiho | 구미호 | dungeon `fox_shrine`, field `x_forest_1`/`x_holy_10`, quest_world fight | **LIVE** |
| imugi | 이무기 | dungeon `reed_marsh` | **LIVE** |
| elf_queen | 엘프 여왕 | dungeon `fairy_forest`, field `x_forest_2` | **LIVE** |
| skeleton_lord | 해골 군주 | dungeon `catacomb`, field `x_cave_4/8/12`, quests | **LIVE** |
| fallen_knight | 타락한 성기사 | dungeon `cursed_keep`, quest_world | **LIVE** |
| gangcheol | 강철이 | dungeon `desert` | **LIVE** |
| lava_lord | 용암 군주 | dungeon `lava_cave`, hidden-quest guardian | **LIVE** |
| frost_giant | 서리 거인 | dungeon `frost_fort`, hidden-quest guardian | **LIVE** |
| kraken | 크라켄 | dungeon `shipwreck`, hidden-quest guardian | **LIVE** |
| lich_king | 리치 왕 | dungeon `bone_tower`, field `x_hi_web`, main_66_100 | **LIVE** |
| demon_lord | 마왕 | dungeon `demon_castle`, main_66_100 | **LIVE** |
| storm_griffon | 폭풍 그리폰 | dungeon `sky_isle`, field `x_hi_east1`, main_66_100 | **LIVE** |
| baekho_boss | 백호 | hidden quest 「백호의 도끼」 solo fight at `seal_west` (quest_hidden.js → qengine `spawnTagged`) | **LIVE (hidden quest)** |
| cheongryong | 청룡 | hidden quest 「청룡의 창」 at `seal_east` | **LIVE (hidden quest)** |
| hyeonmu_boss | 현무 | hidden quest 「현무의 방패」 at `seal_north` | **LIVE (hidden quest)** |
| jujak_boss | 주작 | hidden quest 「주작의 활」 at `seal_south` | **LIVE (hidden quest)** |
| dochul / qiongqi / taowu / hundun | 도철 / 궁기 / 도올 / 혼돈 | hidden quests 「도철의 아가리」 etc. at `lair_*` (+ some main_46_65/ch7_10 references) | **LIVE (hidden quest)** |
| hwangryong | 황룡 | **No quest fight.** main_66_100 only plays a cutscene. Reachable only from the admin menu "지금 소환" (WORLD_BOSS_SPOTS `hwangryong`, off by default) or `/scriptevent rpg:boss summon hwangryong` | **effectively dead (admin/debug)** |
| heukryong | 흑룡 | **No spot, no quest fight**: cutscene only (`heukryong`, ending choice). Only `/scriptevent rpg:boss summon heukryong` | **dead (debug only)** |
| prism_dragon | 프리즘 드래곤 "LAST PRISM" | Only `/scriptevent rpg:prism_boss summon` (prism_boss.js). Not in `rpg_boss` family, not in BOSS_LV, HP 2400 (absurdly low vs. players with up to 100 000 HP) | **dead (legacy prototype)** |

Spawn plumbing:
- **Dungeons:** `mobs.js bossFor()` resolves the boss in this order: admin override → `dbosses` dungeon boss → `DG[dungeon].boss` / anchor `bossType`. None of the 37 db-bosses is assigned to the 17 dungeons above, so these bosses stay. Respawn timer is `bossCd`, default 2700 s.
- **Quest fights:** `qengine.spawnTagged` adds the tags `q_<pid>`, `q_<id>` and `rpg_hostile`, so the boss starts permanently angry.
- **World spots:** `mobs.summonWorldBoss` adds the tag `wbs:<key>`. Nothing calls it except admin.js (`qengine` supports `{worldBoss:key}`, but no quest uses it).

Helper entities:
- `rpg:goblin_minion` (HP 40, melee 5)
- `rpg:dokkaebi_clone` (HP 20; uses the dokkaebi model with idle/walk only)
- `rpg:seal_crystal` (HP 600; for heukryong, so also dead in practice)
- `rpg:baekho` is a 60 HP ambient mob, not the boss

---

## 1. Generic boss engine (`bosses.js`, "보스 엔진 V2 / V12.301+")

### 1.1 Tick loop & target
- **`system.runInterval(..., 2)`**: one pass every 2 ticks. It scans `families:["rpg_boss"]` in the overworld, nether and end. With no boss anywhere it backs off to one scan every 20 ticks (`bossIdle = 9`).
- **Mood system** (V12.340): `rpg:mood` property plus the component groups `rpg:calm`, `rpg:angry` and `rpg:pacify`.
  - **Calm:** the vanilla AI strolls within 8 blocks of home and has a 12-block `nearest_attackable_target` with `must_see`.
  - **Aggro:** the script checks every 10 ticks. It triggers on a player within 6 blocks, or within 12 blocks with an unblocked eye ray, or when a player hits the boss.
  - **Calm-down:** with 18 s of no combat (`BOSS_CALM_T = 360`), nobody within 40 blocks of home, or no target, the boss pacifies. It walks home, or teleports home after 10 s. Bosses tagged `q_*`, `spq`, `wbs:*` or `rpg_hostile` never calm down.
  - **Regeneration:** while calm, or angry with no target, the boss heals **1 % max HP every 10 ticks (2 %/s)**. Reaching full HP resets enrage, the ult flag and stagger.
- **Target:**
  - `nearest()` within 56 blocks, skipping creative/spectator players. Jujak-bow decoys (`rpg:jj_decoy`) count as combatants.
  - Taowu overrides this with `pickTarget` ("grudge": locks onto one player).
  - AoE skills use `targetsOf(c, range, n)`. That is simply the **first n** combatants returned by `getPlayers`, not the nearest.
- **The intro** (title + FX) plays on first aggro, not on spawn. The nameTag is set to `[등급] [Lv.x] 이름`.

### 1.2 Skill selection / rotation
- Each def has `cd` (global gap) and `skills[]`. Each skill has: `id, anim, dur, cd, weight, min, max, phase, need, run(c)`.
- **`pickSkill`** is a weighted random choice among skills that meet all of these:
  - not `locked`
  - `phase ≤ (enraged ? 2 : 1)`
  - personal cooldown ready
  - target distance between `min` and `max`
  - not the same as the last skill (this filter is dropped if it would empty the pool)
- **Hwangryong is the exception** (`cycle: true`): it runs a fixed sequence 목→화→토→금→수. A phase-2 skill (`scales`) cuts in whenever its cooldown is ready.
- **`runSkill`**:
  - personal cd = `k.cd × (enraged ? 0.75 : 1)`
  - next action at `now + k.dur + def.cd × (enraged ? 0.7 : 1)`
  - sets `rpg:attack_state = k.anim`, which fires the entity event `rpg:lock_for_attack` (movement → 0)
  - calls `k.run(c)`
  - after `k.dur` ticks, sets state back to `idle` (unlock)
- **Concurrency:** **one skill at a time.** The boss stands still for the whole `dur`, except where a skill scripts movement by teleport (`lerpMove`/`moveTo`).
- **Cast time vs. displayed time:** the castBar length is passed separately and often differs from the real telegraph timers. Examples:
  - 백호 할퀴기: castBar 22 t; the real hits land at 12 t and 22 t.
  - 혼돈 「뒤집힌 파동」 deliberately shows a misleading tip.

### 1.3 Telegraphs — `rpg:fx` effect entity
- **One `rpg:fx` entity per visual.** Its integer properties are `rpg:shape`, `tex`, `size×10`, `len×10`, `dur`, `mode`, `pitch` and `spin`, and the RP geometry/texture is chosen from them.
  - Shapes come from `fx_table.js`: disc, line, cone, slash, pillar, spike, orb, ring_v, ring_vfb, flame, burst, beam, missile, cluster, ground_fb, shards, plus 3D props: paw, claw3d, boulder, meteor, hexwall, torus, dragonhead, wing3d, sword3d, spear3d, dome, pearl, vortex3d, bomb3d, club3d, arrow3d, bonespear3d, skull3d, shield3d, foxtail3d, vine3d, lotus3d, icicle3d, serpent3d, …
  - Modes: 0 static, 1 fill-up, 2 spread, 3 rise, 4 spin, 5 line fill, 6 missile forward, 7 fall from sky, 8/9 model / sigil spin.
- **Telegraph primitives.** Each draws an outline plus a filling decal that fills over `cast` ticks. At `cast` the hit test runs once, then the on-hit FX:
  - `teleCircle(at, r, cast)`: disc `circle_<c>` + `fill_<c>`.
  - `teleDonut(at, r, cast)`: `donut_<c>` + gold inner circle. The safe inner radius is `0.42 r` (the hit test is `inDonut`: `0.42r ≤ d ≤ r`).
  - `teleLine(from, dir, L, w, cast)`: `line_` + `linefill_` (mode 5).
  - `teleCone(from, dir, R, cast)`: `cone_` + `conefill_`. The hit test uses `inCone` with a default half-angle of **45°**; some skills pass 40/60/70.
- **Hit tests** (`inCircle`/`inLine`/`inCone`/`inDonut`) are 2-D XZ with a vertical tolerance of ±4 (±5 for the donut). `hitWhere` scans every combatant within 64 blocks of the boss.
  - **Position is snapshotted at resolve time.** Players dodge by being outside the shape on that exact tick. There are no i-frames and no line-of-sight checks, except Jujak's 「태양구」, which uses a block raycast (`blocked()`).
- **FX budget:**
  - `MAX_FX = 100` concurrent fx entities (lowered from 140 in V12.331).
  - Decorative FX may only use up to 65; the last 35 slots are reserved for ground telegraphs.
  - `FX_PER_TICK = 5` for decorative FX; overflow is delayed one tick at a time, up to 4 ticks, then dropped. Telegraphs are always spawned immediately.
  - Lifetime is `dur + 2` ticks, then the entity is removed. A reload cleanup removes all `rpg:fx` at tick 40.
  - **Fallback:** if the properties fail to register (`FX_BROKEN`), it switches to vanilla particles (flame / blue_flame / dragon_breath / happy_villager / totem / endrod outlines).
- **Per-boss decoration** (`deco()` wrappers): these add flavour FX on top of the same hit logic.
  - The SIGIL_TIER bosses (사신수, 사흉, 황룡, 흑룡) get magic circles:
    - a vertical `sigilV` behind the boss + ground `sigilG` on every cast ≥ 14 t
    - big burst/nova on circle hits
  - Other bosses use `STYLE` packs (brute / undead / knight / nature / fox / water / dokkaebi / drought), each with `tell` / `hit` / `big` FX.

### 1.4 Cast bar
`castBar(c, name, tip, ticks, color)` is an action-bar line to every player within 48 blocks, refreshed every 4 ticks:

`§l【 기술 이름 】 피하는 법` + `▰▰▰▱▱ 1.2s`

A `castId` lets a newer cast or a groggy interrupt the old bar. Long casts (≥ 14 t) also play the style "tell" FX or the sigils.

Titles are used for: intro, `— 2 페이즈 —`, `궁 극 기`, `무 력 화 !` and `토 벌 완 료`. Camera shake uses `camerashake add`. Sounds are vanilla (ravager, enderdragon, thunder, explode, …).

### 1.5 Phases, enrage, ultimate, stagger
- **Phase 2 / 각성** at **HP ≤ 50 %**, once:
  - `rpg:phase = 1` property; dungeon bosses use it to light their p2 glow
  - permanent Speed I (600 s)
  - title, FX, a 44-tick pause
  - unlocks `phase: 2` skills
  - **damage ×1.2**
  - skill cds ×0.75, global gap ×0.7
- **Ultimate** at **HP ≤ 25 %** (enraged only), **once per fight**:
  - title 「궁극기」 + tip, castBar `u.dur − 10`
  - `u.run` fires 18 t after the announcement
  - the boss is busy for `u.dur + 30`
- **Stagger / 무력화** (groggy):
  - **Build-up:** damage taken accumulates `stag += dmg / maxHP`, decaying 0.0006 per 2 ticks (≈1.8 % max HP per second). A hint appears at 10 %.
  - **Trigger:** when damage within that decay window reaches **15 % of max HP** → `groggy()`.
  - **Effect:** 120 t (6 s) with no AI (lock event) and **+50 % damage taken** (re-applied as `cause:none`). The current cast bar is cancelled, but already-placed telegraphs still resolve.
  - **Cooldown:** 900 t (45 s).
  - Breaking 황룡's barrier or 흑룡's seals forces a groggy.
- **Boss-specific hooks:** `onTick` (Jujak rebirth, Gangcheol scorch trail, Heukryong seals/arena), `onHurt` (shields, parry, back-attack, barrier), `pickTarget` (Taowu).

### 1.6 Damage model
- `hurt(c, p, base, opt)` calls `p.applyDamage(round(base × grade.dmg × lvMul × enr), {cause: entityAttack, damagingEntity: boss})`. Options: `fire` (setOnFire), `kb`/`up` (applyKnockback from the boss or another point), `effects` (vanilla status effects).
- **Grades** (`GRADES`):

| key | label | dmg× | loot× |
|---|---|---|---|
| normal | 일반 | 1.0 | 1 |
| elite | 정예 | 1.15 | 2 |
| rare | 희귀 | 1.3 | 3 |
| heroic | 영웅 | 1.5 | 4 |
| legendary | 전설 | 1.75 | 6 |
| divine | 신수 | 2.0 | 8 |
| calamity | 재앙 | 2.4 | 12 |

- `lvMul = max(1, legacy(lv) / 20)`. `lv` comes from `mob_table.BOSS_LV`, and `legacy()` maps new levels (cap 120) to the old 1–100 scale.
- **The vanilla melee is separate:** `minecraft:attack damage 24` (flat, unscaled) from `behavior.melee_attack`.
  - It has no telegraph, no animation tie-in and no scaling. The script never deals "basic attack" damage itself.
  - `attack_lock` only zeroes movement, so a melee swing can still land mid-cast if the player is in reach.
- Player HP scale for reference: `HP_STEPS` goes from 100 to 100 000.

### 1.7 Movement — vanilla vs. script
- **Ground bosses (all except the three dragons and Jujak):**
  - Components: `movement.basic`, `navigation.walk`, `movement` 0.2–0.38, `jump.static`, `knockback_resistance 1`, not pushable, `physics`, immune to fall/suffocation/lightning/fire, `despawn_from_distance:false`, `minecraft:boss` bar (hud_range 72, darken sky).
  - The `rpg:attack_lock` group sets movement to 0 during skills.
  - Chasing and melee are pure vanilla AI. Script motion exists only as teleport tweens (`lerpMove`, one teleport per tick) for pounces, charges and blinks. These are not physics: no collision, so they can clip through walls.
- **Flying bosses** (cheongryong, jujak_boss, hwangryong, heukryong):
  - `physics {has_gravity:false}`, `movement 0`, no navigation, no melee component.
  - Movement is **entirely scripted** by `flyStep`: teleport every 2 ticks toward an orbit point at `hover` height (12–15) and `orbit` radius (16–19) around the target. The orbit angle advances 0.035 rad per step; step length is `speed × 2` (≈1.2 blocks per 2 t).
  - `rpg:moving` drives the leg-tuck animation.
  - The boss only comes down during dive skills.
  - Calm flyers wander within 5 blocks of home.
- **Prism dragon:** walking entity with vanilla melee 28 and scale 0.78. Its own 10-tick script loop.

### 1.8 Loot / death
`LOOT[key]` items × `ceil(n × grade.loot / 4)`, plus experience bottles `4 × loot×`, then the title 「토벌 완료」 and a gold pillar. XP is boosted in mobs.js: ×50 normal bosses, ×80 for the 사신수/사흉/황룡, ×150 for 흑룡.

### 1.9 Debug
- `/scriptevent rpg:boss summon <key>` spawns the boss 12 blocks in front of the player (flyers +8 y).
- `/scriptevent rpg:fx test` runs an FX self-test.

---

## 2. Stat sheet (all named bosses)

- **HP** and **box** come from BP `minecraft:health` / `collision_box`.
- **Scale** is the RP `scripts.scale`. **Geo** gives bones / cubes.
- **mv** is the vanilla `movement` value (0 = scripted flyer).
- **Final dmg ×** = `grade.dmg × lvMul` (×1.2 more when enraged).
- **g.cd** is the def's global gap between skills.

| key | 한글 / 별칭 | Lv | grade | HP | box w×h | scale | geometry (bones/cubes) | mv | final dmg× | g.cd |
|---|---|---|---|---|---|---|---|---|---|---|
| bandit_chief | 도적 두목 「도적 야영지의 주인」 | 13 | elite | 3 370 | 1.4×3.6 | 1.8 | bandit_chief (13/107) generic biped | 0.30 | 1.15 | 26 |
| spider_queen | 거미 여왕 「둥지의 어머니」 | 29 | rare | 7 670 | 3.0×2.0 | 2.4 | spider_queen (14/79) | 0.30 | 1.30 | 26 |
| swamp_witch | 늪의 마녀 「독기와 저주를 엮는 자」 | 32 | rare | 10 400 | 1.2×3.6 | 1.8 | swamp_witch (12/130) | 0.28 | 1.30 | 26 |
| goblin_king | 고블린 왕 「금화 더미의 폭군」 | 35 | elite | 13 510 | 2.2×3.6 | 1.5 | goblin_king (16/292) | 0.30 | 1.35 | 26 |
| dokkaebi | 도깨비 대장 「폐사찰의 장난꾼 우두머리」 | 38 | elite | 17 010 | 1.6×4.4 | 1.4 | dokkaebi (19/417) | 0.30 | 1.58 | 26 |
| gumiho | 구미호 「천 년 묵은 여우」 | 41 | rare | 20 890 | 1.6×2.6 | 1.6 | gumiho (32/291) 9 tails | 0.38 | 2.09 | 24 |
| imugi | 이무기 「승천하지 못한 뱀」 | 43 | rare | 25 150 | 3.0×3.0 | 1.5 | imugi (21/187) 18 segments | 0.22 | 2.30 | 26 |
| elf_queen | 엘프 여왕 「달빛 사수 실바렌」 | 46 | legendary | 29 800 | 1.0×3.8 | 1.5 | elf_queen (18/123) | 0.34 | 3.50 | 24 |
| skeleton_lord | 해골 군주 「수정에 묶인 왕」 | 51 | heroic | 34 830 | 1.6×6.0 | 1.2 | skeleton_lord (88/284) detailed | 0.26 | 3.28 | 30 |
| fallen_knight | 타락한 성기사 「검은 서약의 검」 | 56 | legendary | 40 250 | 1.4×4.2 | 1.5 | fallen_knight (16/152) | 0.30 | 4.18 | 26 |
| gangcheol | 강철이 「…가뭄의 용」 | 61 | legendary | 46 050 | 3.0×4.0 | 1.4 | gangcheol (31/568) | 0.28 | 4.57 | 24 |
| lava_lord | 용암 군주 「용암 동굴의 왕좌」 | 65 | heroic | 52 230 | 2.4×4.4 | 2.2 | lava_lord (12/104) | 0.24 | 4.18 | 26 |
| frost_giant | 서리 거인 「설원 요새의 주인」 | 70 | heroic | 58 800 | 2.2×5.0 | 2.3 | frost_giant (13/154) | 0.26 | 4.50 | 26 |
| kraken | 크라켄 「침몰선을 삼킨 바다 괴물」 | 75 | heroic | 65 750 | 3.4×3.0 | 2.6 | kraken (**3 bones**/84) | 0.20 | 4.82 | 26 |
| lich_king | 리치 왕 「뼈의 탑의 불사왕」 | 81 | legendary | 80 810 | 1.3×3.8 | 1.9 | lich_king (14/144) | 0.28 | 6.30 | 26 |
| demon_lord | 마왕 「악마 성의 지배자」 | 84 | legendary | 88 910 | 1.8×4.6 | 2.2 | demon_lord (14/156) | 0.30 | 6.69 | 26 |
| storm_griffon | 폭풍 그리폰 「하늘 섬의 수호자」 | 86 | legendary | 97 400 | 2.8×3.0 | 2.2 | storm_griffon (11/134) — **walks, does not fly** | 0.34 | 6.96 | 26 |
| qiongqi | 궁기 (사흉) | 85 | calamity | 93 110 | 3.0×4.2 | 1.4 | qiongqi (33/493) winged tiger | 0.32 | 9.36 | 22 |
| taowu | 도올 (사흉) | 85 | calamity | 93 110 | 3.0×4.0 | 1.4 | taowu (30/496) | 0.30 | 9.36 | 24 |
| hundun | 혼돈 (사흉) | 86 | calamity | 97 400 | 2.2×3.8 | 1.4 | hundun (43/335) 6 streamers | 0.30 | 9.54 | 24 |
| dochul | 도철 (사흉) | 86 | calamity | 97 400 | 3.0×5.2 | 1.4 | dochul (22/446) | 0.27 | 9.54 | 30 |
| baekho_boss | 백호 「서천의 칼바람」 | 99 | divine | 132 650 | 4.4×6.0 | 2.0 | baekho_boss (32/391) 12-seg tail | 0.34 | 9.48 | 30 |
| hyeonmu_boss | 현무 「북명의 수호자」 | 99 | divine | 132 650 | 6.5×5.5 | 2.1 | hyeonmu_boss (17/384) turtle + snake | 0.20 | 9.48 | 34 |
| cheongryong | 청룡 「창천뇌룡」 | 99 | divine | 132 650 | 7.0×5.0 | 1.6 | cheongryong (91/408, 2048² tex) flyer | 0 (script) | 9.48 | 28 |
| jujak_boss | 주작 「남명의 불새」 | 99 | divine | 132 650 | 5.5×5.0 | 2.2 | jujak_boss (29/426) flyer | 0 (script) | 9.48 | 26 |
| hwangryong | 황룡 「중앙의 황제 · 오행을 다스리는 자」 | 120 | divine | 145 600 | 7.5×5.5 | 1.9 | **same rig as cheongryong** + `_ex` overlay layer | 0 | 10.0 | 24 |
| heukryong | 흑룡 「사신수를 삼킨 종말의 용」 | 120 | calamity | 291 200 | 9.0×6.5 | 2.3 | same dragon rig + `_ex` + `seals` anim | 0 | 12.0 | 22 |
| prism_dragon | 프리즘 드래곤 "LAST PRISM" | — | — | 2 400 | 5.6×6.0 | (BP scale 0.78) | prism_dragon (56/932) | 0.28 | raw | own |

**Animations:**
- **Ground bosses** use `default` (idle/walk by `q.modified_move_speed`) + one state per skill anim, all driven by `q.property('rpg:attack_state')` (blend 0.2/0.15).
- **Flyers** use `fly` + `legs` (lerp on `rpg:moving`).
- **The 9 SK9 bosses** share 5 generic clips: `strike` 0.5–0.55 s, `cast` 1.6 s, `slam` 1.2 s, `roar` 2.0 s, `enrage` 2.0 s. Idle/walk have no length (procedural loops). Their models are simple 11–14-bone "sample" bipeds. **Kraken is 3 bones (body, orbs).**

---

## 3. Per-boss skills

Column legend:
- **T** = telegraph shape (○ circle, ◎ donut with safe centre, ━ line, ◣ cone, ∅ none)
- **Cast** = ticks from skill start until the hit resolves
- **Dmg** = base dmg
- **cd** = personal cooldown, in ticks
- **w** = weight
- **Range** = target distance gate (min–max)
- **P2** = only after enrage

### 3.1 백호 Baekho (`rpg:baekho_boss`, divine Lv99) — ground big cat

- **Model / anims:** baekho_boss.geo (quadruped, 12-segment tail). Anims: idle 3.0 s, walk 1.2 s, claw_combo 1.4 s, pounce 1.8 s, roar 2.2 s, shadow_step 1.2 s, sky_paw 2.4 s, blade_storm 2.5 s, golden_paw 2.8 s, enrage 2.0 s.
- **Theme:** white / gold "metal" sigil 7.
- **Hook:** none.
- **Loot:** diamond 6, iron block 4.

| Skill (한글) | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 할퀴기 claw | claw_combo | ◣×2 (facing) | 12, then 2nd cone re-aims at 12+10 = 22 | R7 then R8, 45° | 45 / 55 | kb 0.8 / 1.2 | sidestep twice | 50 / 4 / ≤8 |
| 덮치기 pounce | pounce | ○ at target's position | 24 | r4.5 | 80 | kb 1.4, up 0.6 | leave the red circle; boss arcs in (lerp 9 t, height 6) | 90 / 3 / 6–22 |
| 포효 roar | roar | ○ on self | 20 | r12 | 20 | slowness III 4 s, weakness 5 s, kb 1.6 | get out of 12 blocks | 220 / 2 / any |
| 그림자 습격 shadow | shadow_step | ∅ (magic mark under target only) | 10 → TP behind target's view + 3 t | cone R5, 60° | 70 | kb 1.0, boss invisible 12 t | "등 뒤를 조심" — move after the teleport (nearly unreadable) | 130 / 3 / ≥6 |
| 천붕 skypaw (P2) | sky_paw | ━×3 parallel (±3.2) | 34 | L22 w2.2 | 115 | kb 1.2 up 0.8 | stand in the gaps between lines | 260 / 3 / ≤24 |
| 질풍 삼연격 gale | pounce | ━ ×3, re-aimed each 18 t | 12 each | L16 w3 | 55 ×3 | boss dashes along the line | keep strafing | 200 / 3 / ≥5 |
| 금풍난도 blade_storm | blade_storm | ━ ×8 star, then 8 more offset 22.5° | 22 and 34 | L18 w2.2 | 60 | kb 1.2 | stand in the wedge gaps, then shift | 180 / 3 |
| 금강천장 golden_paw (P2) | golden_paw | ○ on up to 4 players | 34 | r5 | 110 | up 1, kb 1.2 | move out | 240 / 3 |
| **ULT 백호 난무** (110 t) | sky_paw | 6 × ○ r3.2 on players (every 10 t, cast 16) with the boss teleporting to each, then ○ r10 on the centre (cast 30, at t = 70) | — | — | 70 ×6, 140 final | kb 2, up 0.8 | dodge marks, then leave the centre | once at ≤25 % |

### 3.2 청룡 Cheongryong (`rpg:cheongryong`, divine Lv99) — scripted flyer

- **Movement:** hover 13, orbit 17, speed 0.6.
- **Model / anims:** dragon rig (91 bones, 2048² texture). Anims: fly 1.5 s, thunder_call 2.4 s, tidal_breath 2.6 s, dive_strike 2.2 s, storm_coil 2.6 s, pearl_shield 2.0 s, dragon_cannon 3.0 s, enrage, legs.
- **Theme:** blue sigil 9.

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w |
|---|---|---|---|---|---|---|---|---|
| 낙뢰 thunder | thunder_call | ○ ×2 per player (one exact, one ±4) | 26 / 32 | r2.6 | 70 | kb 0.5 | step out | 100 / 4 |
| 해일 숨결 breath | tidal_breath | ━ from boss ground point to target | 22, then 4 ticks of damage every 4 t | L26 w4 | 30 ×4 | slowness II 2 s | sidestep | 120 / 3, ≤30 |
| 급강하 dive | dive_strike | ○ on target | 30 (boss climbs +10, then dives at t22) | r5 | 105 | kb 1.8 up 0.7 | leave the shadow | 140 / 3 |
| 폭풍 휘감기 coil | storm_coil | ◎ on target (safe inner 4.6) | 44 (boss orbits r9) | r11 | 95 | kb 1 | go into the gold centre | 220 / 2 |
| 여의주 방패 pearl (P2) | pearl_shield | ∅ | 20 | — | reflect `min(60, 0.4 × dmg)` as lightning to the attacker for 80 t; resistance III | — | stop attacking 4 s | 360 / 2 |
| 연쇄 낙뢰 chain | thunder_call | 7 ○ marching along a line toward the target, each spawned 4 t apart | 16 each | r2.4, step 3.6 | 60 | — | step sideways off the path | 160 / 3 |
| 창룡포 dragon_cannon | dragon_cannon | ━ | 34, then 4 ticks every 4 t | L30 w5 | 40 ×4 | kb 0.8 | sidestep | 200 / 3 |
| 여의뇌주 pearl_storm (P2) | pearl_shield | 3 homing pearls × 6 steps of ○ (8 t each, move ≤5 per step) | 8 | r2.6 | 45 | — | keep moving | 260 / 3 |
| **ULT 창천노도** (90 t) | storm_coil | boss TPs 10 above target; + cross of 4 ━, then × cross (offset 45°) 34 t later | 30 each | L24 w3.4 | 110 | kb 1.2 | stand on the diagonals, then on the axes | — |

### 3.3 현무 Hyeonmu (`rpg:hyeonmu_boss`, divine Lv99) — ground turtle + snake head

- **Model / anims:** anims idle 4 s, walk 1.8 s, shell_slam 2.2 s, snake_strike 1.6 s, water_prison 2.4 s, shell_spin 3.0 s, hex_barrier 2.6 s, glacier 3.3 s.
- **Theme:** cyan sigil 8.
- **Hook (onHurt, front shell):** damage from the front ±60° (dot > 0.5) **heals the boss 50 % of that damage**, with the action-bar hint "뒤나 옆을 노리세요". This is the only positional (flanking) mechanic in the roster.

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 등껍질 내리찍기 slam | shell_slam | 8 ━ star | 26 | L15 w2 | 85 | kb 0.8 up 0.9 | stand between the spokes | 110 / 4 / ≤14 |
| 흑사 물기 bite | snake_strike | ○ on target | 15 | r2.4 | 55 | poison II 4 s | step out | 60 / 4 / ≤14 |
| 물감옥 prison | water_prison | ∅ — pillar on the target | — | — | 12 every 12 t for 60 t | **slowness 250 (rooted)** | "갇힌 동료를 구하세요", but **no rescue mechanic is implemented** | 200 / 2 |
| 회전 돌진 spin | shell_spin | 3 ━ dashes to successive players | 10 each (17 t apart) | L ≤18 w4.5 | 45 | kb 1.6; boss resistance IV 3 s | sidestep | 220 / 2 |
| 육각 결계 hex (P2) | hex_barrier | ∅ green magic r9 | — | — | boss heals 0.4 % every 5 t for 100 t while inside r9 (~8 %) | — | "끌어내세요" (vanilla KB won't move it: kb-res 1) | 380 / 2 |
| 지진파 quake | shell_slam | ○ r5.5 → ◎ r13 → ○ r5.5 | 22, 22+24, 46+22 | — | 70 / 70 / 80 | up 0.8–0.9 | out, in, out | 240 / 3 |
| 북명빙하 glacier | glacier | 3 expanding rings (◎ visuals; hit test is a band r0…r0+5, r0 = 4/10/16) | 24, 36, 48 | — | 70 | slowness III | outrun the waves (no safe spot inside, contrary to the tip) | 200 / 3 |
| 흑수파 black_tide (P2) | snake_strike | 3 ━ fan (±35°) | 20 | L22 w3.6 | 80 | kb 1.4 poison II | gaps | 220 / 3 |
| **ULT 현무진** (80 t) | hex_barrier | ○ r20 with safe gold circle r4.5 next to the boss | 54 | — | 150 | kb 1.4 | **hug the boss** | — |

### 3.4 주작 Jujak (`rpg:jujak_boss`, divine Lv99) — scripted flyer

- **Movement:** hover 12, orbit 16, speed 0.65.
- **Anims:** fly 1.38 s, feather_rain 2.0 s, fire_dive 2.2 s, wing_gust 1.6 s, sun_orb 3.6 s, **rebirth 6.0 s**, phoenix_wings 2.8 s.
- **Theme:** red sigil 9.

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 깃털 화우 rain | feather_rain | 3 ○ per player (up to 5) | 18 / 22 / 26 | r2.2 | 50 | fire 4 s | step out | 90 / 4 |
| 화염 급강하 dive | fire_dive | ━ boss → target +10 | 20 | L ≤30 w4 | 70 | fire 5, kb 1 | sidestep | 130 / 3 |
| 날개 돌풍 gust | wing_gust | ◣ facing | 13 | R15 45° | 38 | kb 2.2, fire 3 | flank | 80 / 3 / ≤16 |
| 태양구 sun (P2) | sun_orb | ∅ — growing orb 6 above the boss | 58 | radius 40 | 150 | fire 6 | **line-of-sight check: hide behind blocks** (`blocked()` ray) | 340 / 2 |
| 불꽃 고리 ring | wing_gust | ◎ r9 on target, then ○ r3.6 at the same spot | 26, then 26+36 | — | 70 / 90 | fire | inside, then outside | 200 / 3 |
| 봉황익 phoenix_wings | phoenix_wings | ◣ toward target | 24, then 3 waves 5 t apart | R20 45° | 32 ×3 | fire | flank | 180 / 3 |
| 유성화우 meteor (P2) | sun_orb | 3 waves × (players + 3 scatter) ○ | 26 | r3.6 | 80 | fire 5 up 0.6 | step out | 260 / 3 |
| **ULT 봉황염천** (100 t) | sun_orb | 6 waves × ○ r2.8 on each player, every 13 t | 14 | — | 60 | fire 5 | keep running | — |

- **Special — 열반 Rebirth:** in `onTick`, the first time HP ≤ 12 % while the boss is idle:
  - state `rebirth`, resistance II, castBar 120 t
  - players must deal **≥15 % max HP within 6 s** (counted via onHurt)
  - otherwise **HP is reset to 50 %** (「주작 부활」)
  - Runs once.

### 3.5 고블린 왕 Goblin King (`rpg:goblin_king`, elite Lv35) — style brute

- **Anims:** idle 2.4, walk 1.125, club_slam 1.8, bomb_toss 1.6, goblin_call 2.2, spin_whirl 3.0, enrage.

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 철퇴 내려치기 slam | club_slam | ○ 3.5 in front | 18 | r3.4 | 40 | kb 1.2 up 0.6 | sidestep | 60 / 4 / ≤8 |
| 폭탄 던지기 bomb | bomb_toss | ○ near ≤4 players (gold) | 30 | r2.8 | 34 | fire 2, kb | step out | 100 / 3 |
| 졸개 소환 call | goblin_call | ∅ | 20 + 4·i | — | spawns up to 3 `rpg:goblin_minion` (cap 6 alive) | — | kill adds | 280 / 2 |
| 회전 휘두르기 spin (P2) | spin_whirl | ∅ — moving disc FX only | hits every 6 t for 54 t | r3.6 around the boss, boss steps 1.2 toward the nearest player | 14 ×9 | kb 0.9 | **kite**: the only "chasing" attack | 220 / 3 |
| 철퇴 삼연타 triple | club_slam | 3 ◣ (−40°, 0°, +40°) | 10 each, 14 t apart | R8 | 34 | kb 1 | strafe | 140 / 3 / ≤9 |
| **ULT 황금 폭탄비** (100 t) | goblin_call | 18 random ○ in a ±12 box, one every 4 t | 20 | r2.4 | 45 | fire 2 | find empty ground | — |

### 3.6 해골 군주 Skeleton Lord (`rpg:skeleton_lord`, heroic Lv51) — style undead

- **Model:** 88-bone (beard, chains, crystal pauldrons).

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 수정 창 spear | bone_spear | ━ to target | 15 | L24 w2.4 | 55 | slowness II | sidestep | 70 / 4 / 4–26 |
| 망자 소환 dead | summon_dead | ∅ — purple magic marks | 24 | — | up to 3 vanilla `minecraft:skeleton` (wither_skeleton if enraged), cap 6 | — | kill | 300 / 2 |
| 수정 감옥 prison | crystal_prison | ○ under ≤5 players | 22 | r2.3 | 60 | up 0.6, slowness IV | step out | 140 / 3 |
| 마력 폭발 push | spell_knockback | ○ on self | 12 | r7 | 30 | kb 2.4 | get out (12 t is very short) | 110 / 3 / ≤7 |
| 영혼 폭풍 storm (P2) | soul_storm | ∅ — magic r8 | hits every 6 t, t10–66 | r8 | 12 per tick | boss heals 0.6 % per player hit | stay outside 8 | 340 / 3 |
| 수정 십자 cross | crystal_prison | + cross of 4 ━, then × 26 t later | 24 each | L18 w2.6 | 65 | kb 0.8 | diagonals, then axes | 200 / 3 |
| **ULT 망자의 심판** (100 t) | summon_dead | 3 waves ○ r3.2 on players (every 24 t, cast 22), then ◎ r14 on the boss at t72 (cast 26) | — | — | 70 (wither) / 120 | — | keep moving, then hug the boss | — |

### 3.7 도철 Dochul / Taotie (`rpg:dochul`, calamity Lv86) — style sigil green

- **Theme:** gluttony / heal.

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 탐식 devour | devour | pull (r16, 0.5 every 3 t from t4–46), then ◣ R6 60° at t38 | 38 + 12 | — | 95 | heals 3 % if it hits | run against the pull | 180 / 3 / ≤16 |
| 포식 gorge | gorge | ∅ | 40 | r18 | — | **eats dropped items / arrows / xp orbs**, heals 1 % + 1 % per item (max 15 %) over 30 t | don't litter (an anti-ranged mechanic) | 240 / 2 |
| 토해내기 vomit | regurgitate | ◣ facing | 16, then 4 ticks every 4 t | R13 45° | 22 ×4 | poison II, nausea 5 s | flank | 110 / 3 / ≤14 |
| 뿔 돌진 charge | horn_charge | ━ | 12 (+4 hit delay; boss lerps 12 t) | L ≤22 w4.5 | 80 | kb 2.2 up 0.7 | sidestep | 130 / 3 / 6–26 |
| 대지 강타 pound (P2) | ground_pound | ○5 → ◎11 → ◎17 | 24, 36, 54 | — | 75 / 70 / 70 | up 0.9 | out → in → further in (timing chase) | 260 / 3 |
| 탐욕의 아귀 maw | devour | ◎ r13 on self | 34 | — | 90 | kb 1.4 | hug the boss | 200 / 3 |
| **ULT 만물탐식** (110 t) | devour | ○ r20 minus a **back cone R13 45° (green, safe)**; pull 0.35 every 4 t | 64 | — | 180, heals 5 % | kb 1.4 | **get behind it** | — |

### 3.8 타락한 성기사 Fallen Knight (`rpg:fallen_knight`, legendary Lv56) — style knight

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 대검 횡베기 sweep | sweep | ◣ facing, 60° | 16 | R8 | 60 | kb 1.4 | step back | 60 / 4 / ≤9 |
| 일도양단 cleave | overhead | ━ | 19 | L16 w3 | 85 | up 0.8 | sidestep | 90 / 3 / ≤16 |
| 돌격 찌르기 charge | lunge | ━ dash (lerp 6) | 14 | L ≤20 w2.4 | 75 | kb 2 | sidestep | 110 / 3 / 6–26 |
| 반격 자세 parry | parry | ∅ (gold magic + shield prop) | window 54 | — | hitting during the window → instant ◣ R9 70° counter for 110 + title 「반 격 !」 | kb 2.2 | **don't attack** | 260 / 2 |
| 단죄의 빛 judgement (P2) | judgement | ○ on ≤6 players | 34 | r3 | 95 | weakness II | step out | 260 / 3 |
| 삼연 검무 triple (P2) | sweep | 3 ◣ at −55°, +55°, 0° (last one R11) | 12 each, 16 apart | R8 / R11 | 55 | kb 1.2 | rhythm dodge | 180 / 3 / ≤10 |
| **ULT 검은 성전** (110 t) | judgement | 8 ━ star, then a second star offset 22.5° 30 t later (cast 26), then ○ r9 on the boss (cast 30, at t62) | — | L20 w2.2 | 90 / 150 | — | gaps, then far away | — |

### 3.9 엘프 여왕 Elf Queen 실바렌 (`rpg:elf_queen`, legendary Lv46) — style nature, archer

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 관통 화살 pierce | aim_shot | ━ | 18 | L32 w1.8 | 75 | kb 1 | sidestep | 60 / 4 / ≥4 |
| 화살비 rain | sky_volley | 4 ○ per player | 22 / 25 / 28 / 31 | r2 | 42 | — | step out | 110 / 4 |
| 공중제비 삼연사 flip | backflip | boss leaps 8 back (lerp 10, arc 3), then 3 ━ fan ±22° | 14 + 12 | L22 w1.6 | 50 | — | gaps | 150 / 3 / ≤8 |
| 가시 덩굴 roots | root_bind | ○ under ≤5 players | 22 | r2.4 | 40 | **slowness 250 for 2.5 s (rooted)**, poison | step out ("동료가 풀어줄 때까지" — no rescue mechanic) | 160 / 3 |
| 달빛 의식 moon (P2) | moon_rite | 3 gold safe circles r2 placed 8–12 from the boss; everyone outside them is hit | 50 | arena 40 | 120 | — | stand in a safe circle | 300 / 3 |
| **ULT 별빛 폭우** (110 t) | sky_volley | 3 waves (every 26 t) × (14 random ○ in ±14 + 1 per player) | 22 | r2.2 | 55 | — | keep moving | — |

### 3.10 구미호 Gumiho (`rpg:gumiho`, rare Lv41) — style fox

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 여우불 foxfire | foxfire | 3 ○ per player | 20 / 24 / 28 | r2.2 | 40 | fire 3 | step out | 90 / 4 |
| 도약 물기 bite | fox_bite | ━ leap (lerp 5, arc 2) | 10 | L ≤12 w2.6 | 45 | kb 1 | sidestep | 60 / 4 / ≤12 |
| 구미 휩쓸기 lash | tail_lash | ○ on self | 16 | r9 | 40 | kb 1.8 | leave 9 | 110 / 3 / ≤9 |
| 환영 분신 blink | blink | boss teleports to 3 random points 3 from the target; ○ at each | 12 each (12 t apart) | r3 | 50 | — | step out repeatedly | 180 / 3 |
| 여우구슬 orb (P2) | orb_drain | ∅ — pull r12 0.3 + hit r10 every 6 t | t8–54 | — | 10 per tick, heals 0.6 % per player hit | — | stay out of 10 | 280 / 3 |
| **ULT 구미호 강림** (90 t) | foxfire | 9 ━ star (40° apart), second star offset 20° 30 t later, then ○ r6 on the boss at t62 | 26 / 20 | L18 w2 | 65 / 90 | kb 1.6 | gaps, then out | — |

### 3.11 이무기 Imugi (`rpg:imugi`, rare Lv43) — style water, 18-segment serpent

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 머리 찍기 strike | strike | ○ on target | 14 | r3 | 55 | kb 1 up 0.5 | step out | 60 / 4 / ≤16 |
| 물기둥 spout | water_spout | 2 ○ per player | 22 / 28 | r2.6 | 50 | up 1.2 | step out | 100 / 4 |
| 꼬리 내려치기 slam | tail_slam | ━ starting 6 behind the boss | 18 | L26 w4 | 70 | kb 1.2 | sidestep | 120 / 3 |
| 독무 venom | venom | ◣ facing | 16, then 4 ticks every 4 t | R14 | 18 ×4 | poison II | flank | 110 / 3 / ≤16 |
| 땅속 기습 burrow (P2) | burrow | ○ on target; boss invisible 30 t and TPs there | 34 | r5 | 95 | up 1.3 | step out | 200 / 3 |
| **ULT 승천의 몸부림** (100 t) | water_spout | 3 waves × 10 random ○ (±14), then ◎ r16 on the boss at t64 (cast 28) | 18 / 28 | r2.6 / 16 | 55 / 110 | kb 1.8 | dodge, then hug | — |

### 3.12 혼돈 Hundun (`rpg:hundun`, calamity Lv86) — sigil purple, "chaos/random"

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 무질서 폭발 void_burst | pulse | 10 ○ (9 scattered within r15 + target), shuffled, 3 t apart | 16–26 (random) | r3 | 60 | nausea | read the fill timing | 70 / 4 |
| 뒤집힌 파동 chaos_wave | pulse | 50 %: ○ r9 on self, or ◎ r17 | 26 | — | 95 | kb | **the tip text lies** ("바깥이 안전 — 아니, 정말일까?"); read the shape | 110 / 3 |
| 연기 촉수 tendril | tendril | 5 ━ (7 if enraged), random angles | 18 | L20 w2.6 | 70 | slowness II | gaps | 90 / 3 / ≤22 |
| 공간 뒤틀기 warp | warp | **swaps all players' positions** (solo: TP 9 from the boss), then ○ under each | 20 + 4 + 18 | r3.2 | 65 | — | move after the swap | 160 / 3 |
| 태초의 안개 smoke (P2) | smoke | blindness 5 s to everyone within 30, then 3 waves ○ r2.6 on players, cast 12 | — | — | 45 | — | "소리로 피하세요" (warden sonic sound cue) | 240 / 3 |
| **ULT 태초의 혼돈** (120 t) | devour_void | pull r26 0.32 every 5 t for 70 t + 4 waves × 6 scattered ○ r2.8 (cast 14), then ○ r11 at t74 (cast 24) | — | — | 50 / 160 | kb 2.2 | run outward | — |

### 3.13 궁기 Qiongqi (`rpg:qiongqi`, calamity Lv85) — sigil red, winged tiger (walks; no flight)

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 쌍조 할퀴기 claw | claw_combo | ◣ 60°, then ◣ 60° re-aimed | 10, then 12+8 | R7 / R8 | 55 / 60 | wither | strafe | 50 / 4 / ≤8 |
| 약자 사냥 hunt | pounce | ○ on the **lowest-HP** combatant (name shown) | 24 (+6 lerp) | r4.5 | 95 | kb 1.4 | targeted player moves | 110 / 4 / ≥4 |
| 가시털 사격 quill | quill_volley | ◣ toward target | 16 | R20 45° | 65 | poison | flank | 100 / 3 / 5–26 |
| 흉풍 gust | wing_gust | ○ on self | 20 | r10 | 50 | **kb 3** up 0.9 | leave 10 | 130 / 3 / ≤14 |
| 날개 강하 ×3 dive (P2) | pounce | 3 ━ dashes (3rd one at the lowest-HP player) | 12 each, 14 apart | L ≤22 w4 | 70 | kb 1.5 | sidestep | 200 / 3 |
| **ULT 흉풍난무** (110 t) | roar | 5 waves (every 14 t) × (○ r3 on each player + 4 decoy ○); at t80, ○ r5 on the lowest-HP player + boss pounce | 14 / 18 | — | 55 / 140 | kb 2 | keep moving | — |

### 3.14 도올 Taowu (`rpg:taowu`, calamity Lv85) — sigil cyan, "grudge"

- **pickTarget:** locks onto the first nearest player (title 「고 집」) until that player leaves 64 blocks.

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 엄니 돌진 charge | tusk_charge | ━ (lerp 10) | 14 (+4) | L ≤24 w4.5 | 85 | kb 2.2 | sidestep | 70 / 4 / ≥4 |
| 대지 뒤엎기 upheaval | upheaval | 3 ━ fan ±30° | 20 | L22 w3 | 75 | up 1.1 | gaps | 120 / 3 / ≤26 |
| 갈기 휘두르기 hair_whip | hair_whip | ○ on self | 16 | r9 | 70 | kb 2 | leave | 110 / 3 / ≤12 |
| 물어뜯기 bite | bite | ◣ 40° | **8** | R6 | 80 | slowness III | basically undodgeable at 8 t | 60 / 3 / ≤7 |
| 분노의 발구르기 rage_stomp (P2) | roar | ○8 → ◎18 (safe < 7.6) → ○8 | 18, 30, 44 | — | 70 / 70 / 90 | — | out, in, out | 200 / 3 |
| **ULT 만겁의 돌진** (120 t) | tusk_charge | 5 ━ charges at the grudge target, 18 t apart | 12 | L26 w5 | 90 | kb 2.4 | sidestep ×5 | — |

### 3.15 도깨비 대장 Dokkaebi chief (`rpg:dokkaebi`, elite Lv38) — style dokkaebi

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 방망이 내려찍기 slam | club_slam | ○ 4 in front (cast 18) + ━ forward (cast 24) | 18 / 24 | r4.5 / L14 w2.4 | 85 / 55 | up | sidestep | 70 / 4 / ≤10 |
| 금 나와라 뚝딱 gold | gold_tap | ○ under each player + 5 scattered, gold-orb "bait" | 32 | r3.2 | 70 | up 0.6 | don't approach the gold | 140 / 3 |
| 씨름 한 판 grab | grab | ○ on target | 14 | r2.6 | 40, then 50 (throw kb 2.4 up 1.5) | — | step out | 110 / 3 / ≤7 |
| 도깨비불 foxfire | foxfire | 3 waves ○ on players, 12 t apart | 14 | r2.6 | 40 | slowness II | keep moving | 120 / 3 |
| 분신술 clone (P2) | clone | boss TPs to one of 4 spots; 3 `rpg:dokkaebi_clone` (HP 20, live 400 t). The real one has a purple "shadow" disc. **Hitting a clone → 3.5 explosion, 50 dmg + nausea** | 20 | — | — | — | find the shadowed one | 260 / 4 |
| **ULT 도깨비 난장** (120 t) | club_slam | 4 leaps onto successive players: ○ r5, cast 18 | — | — | 90 | up 1 kb 1.4 | step out ×4 | — |

### 3.16 강철이 Gangcheol (`rpg:gangcheol`, legendary Lv61) — style drought

- **Persistent ground hazard `scorch(at, r, ticks)`:** a red fill disc that every 20 t deals 4 dmg + wither + hunger III. The tip says "no regen on cracked ground"; mechanically it is wither, not a heal block.
- **onTick:** every 40 t while idle, scorch r3 for 120 t under the boss (a trail).

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid | cd / w / range |
|---|---|---|---|---|---|---|---|---|
| 열풍 breath | heat_breath | ◣ facing, 5 ticks every 4 t + scorch r4.5 (160 t) | 16 | R15 | 26 ×5 | fire 4 | flank | 100 / 4 / ≤18 |
| 모래 회오리 sand | sand_storm | 3 homing tornadoes (one per player, 2.2 per step, 8 steps every 6 t); **no ground telegraph** — pillar FX only | 18+ | r2.4 | 22 per step | up 0.9, blindness | outrun | 140 / 3 |
| 대지 말리기 drought | drought | ○ r7 on self + 4 scorch r4 (200 t) | 20 | — | 75 | up 0.8 | leave | 150 / 3 |
| 꼬리 휩쓸기 tail | tail_sweep | ○ on self | 14 | r10 | 65 | kb 2 fire 2 | leave | 90 / 3 / ≤12 |
| 불길 돌진 charge (P2) | charge | ━ + scorch along the path | 14 | L ≤24 w4 | 80 | kb 2 fire 4 | sidestep | 110 / 3 / ≥6 |
| **ULT 대가뭄** (110 t) | roar | 3 white safe circles (r2.5 hit test, drawn r2.5) 8–13 from the boss; everyone else hit at t60; then 6 scorches | 60 | arena 40 | 140 | fire 6 | stand in a white circle | — |

### 3.17 황룡 Hwangryong (`rpg:hwangryong`, divine Lv120) — flyer, **fixed cycle** 목→화→토→금→수

- **Movement:** hover 14, orbit 18. Sigil 10, gold.
- **Anims:** dragon rig + `ex` overlay; thunder_call, tidal_breath, sky_roar, tail_whip, storm_coil, pearl_shield, dragon_cannon (unused), dive_strike (unused).
- **Pre-cast:** each element skill shows the title 「五行 · X」 first.

| Skill | anim | T | Cast | Size | Dmg | Effects | Avoid |
|---|---|---|---|---|---|---|---|
| 목(木) 뇌우 | thunder_call | 3 ○ per player | 24 / 29 / 34 | r2.8 | 70 | — | step out |
| 화(火) 숨결 | tidal_breath | ◣ toward target, 5 ticks every 4 t | 22 | R20 | 26 ×5 | fire 4 | flank |
| 토(土) 황토진 | sky_roar | + cross of 4 ━ centred on the target | 28 | L22 w4 | 90 | up 1.1 | diagonal |
| 금(金) 검우 | tail_whip | ○ under ≤6 players + 6 scattered | 26 | r2.6 | 80 | — | step out |
| 수(水) 해일 | storm_coil | ◎ r16, then ◎ r20 16 t later (both cast 30) | 30 / 46 | — | 85 | kb 1.6 | stand in the inner ring |
| 황금 비늘 결계 scales (P2, cd 900) | pearl_shield | barrier = **10 % max HP**; damage to it is healed back. Breaking it → **groggy** | 30 | — | — | — | burst DPS check |
| **ULT 오행합일** (130 t) | sky_roar | 5 times, 22 t apart: one coloured safe circle (r3) 5–12 from the boss; everyone outside within 40 takes 70 | 20 each | — | 70 ×5 | — | find the colour circle |

### 3.18 흑룡 Heukryong (`rpg:heukryong`, calamity Lv120) — flyer, final raid boss (not reachable in play)

- **Movement:** hover 15, orbit 19. Sigil 12, purple.
- **Seal mechanic (onTick init):**
  - At t40, spawns 4 `rpg:seal_crystal` (HP 600, kinds: 청룡 ice, 백호 topaz, 현무 emerald, 주작 ruby) 14 blocks out on the diagonals.
  - **While n seals remain, every hit heals the boss `n × 22 %` of the damage** (88 % mitigation with all 4 up).
  - Breaking a seal → title + forced groggy, and **permanently disables that beast's skill** (`need`).
- **Arena shrink:** once all seals are broken *or* HP ≤ 35 %, a purple donut wall at radius 32 shrinks 0.25 every 10 t, down to 12. Outside the wall: 10 dmg + wither II every 10 t.

| Skill | anim | T | Cast | Size | Dmg | Effects | cd / w |
|---|---|---|---|---|---|---|---|
| 공허 숨결 void_breath | tidal_breath | ━ | 22, then 5 ticks every 4 t | L32 w6 | 34 ×5, wither II | — | 90 / 4 |
| 봉마쇄 chains | sky_roar | ∅ — sigil on ≤4 players, then a beam tether: pulls toward the boss 0.6 every 10 t for 60 t | 24 | — | 8 ×6 | slowness IV | 150 / 3 |
| 용린옥 결계 jade_barrier (P2) | pearl_shield | ◎ r24 (safe < 10) | 36 | — | 120 | kb 1.5 | 260 / 2 |
| 타락·흑뇌 seal_thunder (need 청룡) | thunder_call | 2 ○ per player | 22 / 28 | r3 | 75 | — | 120 / 3 |
| 타락·흑풍참 seal_blades (need 백호) | tail_whip | 10 ━ star | 20 | L22 w2.4 | 70 | — | 140 / 3 |
| 타락·흑빙 seal_ice (need 현무) | storm_coil | ○ r12 on self | 24 | — | 90 | slowness III | 150 / 3 |
| 타락·흑염성 seal_meteor (need 주작) | sky_roar | ○ on players + 4 scattered | 26 | r3.6 | 85 | fire 4 | 170 / 3 |
| **ULT 천멸** (140 t) | sky_roar | 6 waves ○ r3.4 on players (cast 14, every 15 t), then ◎ r30 around the boss at t100 (cast 34; safe < 12.6) | — | — | 60 / **200** | kb 2 | — |

### 3.19 SK9 template bosses (all in `bosses.js` via `bossDef`)

**Templates:**

| Template | anim | dur | Cast | Telegraph | Defaults | Gates |
|---|---|---|---|---|---|---|
| `cone` | strike | 30 | 12 | ◣ facing (45°) | R8, dmg 60, kb 1 | cd 60, w4, max R |
| `marks` | cast | 44 | 22, 27, 32… | `n` ○ per player (2 default; extra ones random 2–5 away) | r3, dmg 60 | cd 100, w3 |
| `charge` | slam | 36 | 14 | ━ to target | L ≤20, w3.5, dmg 75, kb 1.6 | cd 90, min 4 |

- **`charge` with `beam:true`:** the boss does **not** move (a ranged beam). Otherwise it lerps 8 t along the line.
- **`nova`** (anim slam, dur 40, cast 20): ○ on self, or ◎ when `donut:true`. Defaults r8, dmg 80. cd 110, max r+2.
- **`summon`** (anim roar, dur 40, castBar 20): spawns `rpg:m_<mob>` tagged `boss_add` up to `n` (default 3) minus the count of `rpg_mob`s within 24. cd 240, w2.
- **The ult** is bespoke per boss.
- **No onHurt/onTick hooks, no unique mechanic.** No phase-2 skills either: **enrage only adds speed, ×1.2 damage and faster cooldowns**.

| Boss | Skills (template: name — params) | Ult |
|---|---|---|
| **도적 두목 bandit_chief** (style brute) | cone 도끼 휘두르기 R7/50 · charge 돌격 /60 · marks 단검 투척 n2 r2.4/40 · summon 부하 호출 (bandit, bandit_archer, bandit_thug) | **약탈의 밤** 90 t: 4 waves ○ r3.2 on players, cast 16, 55 dmg |
| **거미 여왕 spider_queen** (undead) | cone 독니 R6/55 poison II 5 s · marks 거미줄 폭격 n2 r3/30 slowness IV 5 s · charge 덮치기 /65 · summon 새끼 부르기 n5 (spiderling, nest_spider, venom_spider) | **독안개 둥지** 100 t: 3 expanding ◎ r8/13/18 (22 t apart, cast 18), 60 + poison |
| **늪의 마녀 swamp_witch** (nature) | marks 저주 거품 n2 r3/50 poison+weakness · charge(beam) 저주 광선 w2.4/55 · nova 두꺼비 비 r9/45 · summon 늪 소환 (swamp_frog, bog_zombie, leech) | **역병의 가마솥** 100 t: 5 waves × 6 scattered ○ r3 (cast 14), 50 + poison |
| **용암 군주 lava_lord** (drought) | nova 분출 r8/85 fire · marks 마그마 낙하 n2 r3.2/65 fire · charge(beam) 용암 줄기 w3/70 fire · cone 흑요석 주먹 R7/80 | **화산 폭발** 110 t: 3 white safe circles; everyone else 150 + fire at t60 |
| **서리 거인 frost_giant** (water) | cone 얼음 대검 R9/85 slowness · nova 서리 발구르기 r9/80 slowness III · marks 우박 n3 r2.6/50 · summon 서리 병사 (frost_knight, ice_archer, frost_wolf) | **영원한 겨울** 100 t: ○ r20 with safe gold r3.5 next to the giant, cast 60, 140 + slowness IV |
| **크라켄 kraken** (water) | marks 촉수 내려치기 n2 r3/70 · nova 소용돌이 r10/60 · charge(beam) 먹물 분사 w4/45 blindness · summon 유령 선원 (skeleton_pirate, ghost_pirate, cursed_shark) | **해일** 100 t: 3 ◎ r14/17/20 (24 t apart, cast 22), 90, kb 2 — hug |
| **리치 왕 lich_king** (undead) | charge(beam) 영혼 광선 w2.6/80 · marks 뼈창 비 n3 r2.6/60 · nova(donut) 죽음의 파동 r14/85 · summon 망자 일으키기 n4 (necro_hound, bone_spider, skull_swarm) | **죽음의 군주** 110 t: 6 waves ○ r3 on players, cast 12, 55 |
| **마왕 demon_lord** (knight) | cone 지옥 검격 R9/95 · marks 지옥불 n2 r3.2/70 fire · charge 마왕 돌진 /90 · summon 악마 군단 n4 (demon_guard, hell_priest, flame_hound) | **멸망의 의식** 110 t: 4 waves × (players + 3 scatter) ○ r3.6, cast 22, 85 + fire |
| **폭풍 그리폰 storm_griffon** (knight) | cone 발톱 할퀴기 R7/80 · marks 낙뢰 n2 r2.8/75 · charge 급강하 /90 · nova 폭풍 날갯짓 r10/60, kb 2.6 | **뇌우의 왕** 100 t: 7 waves ○ r3 on players every 11 t, cast 11, 60 |

- **Dead summon mob ids:** these have **no BP entity** (checked against `bp/entities`): `rpg:m_bandit_thug`, `m_spiderling`, `m_leech`, `m_ice_archer`, `m_ghost_pirate`, `m_cursed_shark`, `m_necro_hound`, `m_flame_hound`.
  - The template picks ids by `i % mobs.length` and fails silently (`try {}`).
  - So for each of bandit_chief, spider_queen, swamp_witch, frost_giant, lich_king and demon_lord, one of the three ids is dead and that rotation slot spawns nothing.
  - Kraken loses two of three (only skeleton_pirate is valid).
- **Storm griffon** uses walking navigation and no flight, despite "급강하 / 하늘 섬". Its 급강하 is a ground lerp dash.

### 3.20 프리즘 드래곤 Prism Dragon (`rpg:prism_dragon`, `prism_boss.js`) — dead / legacy

**Entity:**
- HP 2 400, box 5.6×6, BP scale 0.78
- vanilla walk + melee 28
- **not** in `rpg_boss` (no stagger/phase engine)
- model: 56 bones / 932 cubes, with proper windup → hit → recover clips per attack: breath_charge 0.8 s, breath_fire 0.9 s, slam_windup 0.9, slam_hit 0.25, slam_recover 0.55, nova_windup 1.1, nova_burst 0.45, tail_windup 0.7, tail_sweep 0.45, tail_recover 0.5, enrage 1.4, death 2.2

**Loop:** every 10 ticks. Fixed rotation by `attack++ % 4` (0 breath, 1 slam, 2 nova, 3 tail); the tail only fires if the target is within 11, and the breath also fires if the target is beyond 24. Gap 88 t (68 enraged).

| Attack | Telegraph | Cast | Size | Dmg (enraged) | Avoid |
|---|---|---|---|---|---|
| 브레스 breath | flame particles at the mouth (no ground marker) | 16, then 5 pulses every 3 t | 3-D ray 13 long, 1.65 radius, aimed at the target's chest at cast start | 58 (92), fire 3 | leave the "빛나는 방향" |
| 강타 slam | vanilla crit-particle ring | 18 | r5.5 at the target | 88 (135), kb 1.45 | out of the ring |
| 프리즘 폭발 nova | 3 particle rings (triangle around the target) | 22 | r2.5 each | 70 (105) | out of the marks |
| 꼬리 휩쓸기 tail | particle arc **behind** the boss (r3–9, ±66°) | 14 | rear arc r2.2–9.6, dot ≥ 0.34 | 74 (112), kb 1.65 | not behind |

**Enrage at 50 %:** Strength II + Speed I for 8 min, enrage pose.

**Why it matters for the redesign:** this is the only boss in the pack with **body-animation-driven readable windups** (separate windup / hit / recover poses) and a **rear-attack tail sweep**. It is a better template for "melee readability" than the main engine, but it uses vanilla particles and has no scaling, so it is dead in practice.

---

## 4. Design weaknesses (current state)

1. **Everything is a ground decal + a cast bar.**
   - Every attack is a pre-drawn floor shape that fills, then resolves on one tick. The answer is always "leave the coloured shape before the fill completes".
   - Players read the floor and the action bar, not the monster. The `deco` FX (claws, sigils, 3D swords) are cosmetic and appear *after* or alongside the decal.
   - Body animations are not synced to the hit frame. The anim plays from skill start for its own length (e.g., claw_combo 1.4 s vs. hits at 0.6 s and 1.1 s; SK9 `strike` is 0.55 s but the cone resolves at 0.6 s), so they are decorative too.
2. **The boss is a turret during casts.** `rpg:attack_lock` sets movement to 0 for the whole `dur` (30–74 t). Movement during a skill is teleport-lerp only: no tracking, no turning mid-swing. Cones aim at `facing(boss)` at cast start.
3. **Melee has no readability:**
   - The basic attack is vanilla `melee_attack`: flat 24 dmg, unscaled, untelegraphed.
   - It can still land while the boss is "casting".
   - There is no combo, block, dodge-window or hit-reaction design in the boss itself (only Fallen Knight's parry window and Hyeonmu's front shell).
   - Damage is applied by `applyDamage` to whoever is inside the shape on the resolve tick: no hitboxes, no i-frames, no projectile travel (missiles/meteors are purely visual).
4. **Flying bosses are unreachable for melee.** Cheongryong, Jujak and Hwangryong orbit 12–15 blocks up, 16–19 blocks out, via teleports every 2 t (jittery, ignores collision). Only 청룡 급강하 and 주작 화염 급강하 bring them briefly low, and nothing creates a planned melee window except the generic groggy.
5. **The rotation is random and there is no real phase identity:**
   - Weighted random with a no-repeat rule. Only Hwangryong has a scripted sequence.
   - Phase 2 is one HP threshold (50 %) that adds 1–2 skills + 20 % damage + speed. The ult is one-shot at 25 %.
   - There is no third phase, no arena change (except Heukryong, unreachable), and no mechanics that escalate over time (no hard enrage timer).
6. **Stagger is a pure DPS threshold.** Deal 15 % max HP within a short decay window → 6 s groggy, 45 s cooldown. It is not tied to weak points, counters or parries (except the forced groggies from Hwangryong's barrier and Heukryong's seals).
7. **Many tips promise mechanics that don't exist.**
   - 현무 물감옥 ("갇힌 동료를 구하세요") and 엘프 가시 덩굴 ("동료가 풀어줄 때까지") have no rescue interaction: they are just a slowness-250 root.
   - 현무 육각 결계 says "끌어내세요", but the boss has knockback resistance 1 and is not pushable.
   - 강철이 "회복이 안 됩니다" is actually wither + hunger.
8. **The cast-bar UX conflicts and the targeting is unfair:**
   - The castBar is broadcast to everyone within 48 blocks and overwrites other action-bar UI (HUD, warnings).
   - The displayed time often differs from the real resolve time.
   - Multi-hit skills show a single bar.
   - `targetsOf` takes the *first n players returned*, not the nearest or a threat ranking. "On every player" circles scale with player count, but the boss doesn't.
9. **The SK9 bosses (9 of them, Lv13–86) are palette swaps.** They share 4 skill templates and the same 5 animation clips, on cheap 11–14-bone models (kraken: 3 bones). There are no unique mechanics, no phase-2 skills, and 8 summon mob ids do not exist. 폭풍 그리폰 does not fly.
10. **Positional play is almost absent:**
    - Only Hyeonmu (front shell heals the boss), Dochul's ult (back cone safe), Jujak's sun (LOS cover), Hundun's warp (swap) and Dokkaebi's clones (shadow tell) have positional or readable twists.
    - Nothing rewards hitting a weak spot, interrupting a cast, or punishing a recovery window.
11. **Self-heal everywhere.** Regen is 2 %/s whenever there is no target. Heal mechanics include: Dochul devour/gorge/ult, Skeleton storm, Gumiho orb, Hyeonmu hex + front shell, Jujak rebirth to 50 %, Hwangryong barrier, Heukryong seal heal. Combined with leash/calm-down after 18 s, kiting and resetting are both punishing and exploitable.
12. **Content gaps:**
    - The endgame bosses Hwangryong and Heukryong (the most elaborate designs: element cycle, barrier, seals, shrinking arena) are **not reachable in normal play** — cutscenes only.
    - Prism Dragon, the one boss with proper windup/recover animation states, is likewise orphaned.
13. **Performance-driven limits:**
    - The `MAX_FX = 100` cap and the 5-per-tick throttle mean dense ults (e.g., 황룡/흑룡 sigils + per-player circles in a party) can starve decorative FX. Telegraphs are always reserved, but the visual clarity of hits degrades.
    - The boss loop runs every 2 ticks across all three dimensions.
    - Many `later()` timeouts per skill (tens of `system.runTimeout`s per cast) and per-tick teleports for lerp moves.

---

## 5. Useful reuse points for a redesign

- **The engine API is exported:**
  - from `bosses.js`: `fx, FX, FX4, teleCircle/Line/Cone/Donut, hitWhere, in*`, geometry helpers, `castBar`, `SK9`, `lerpMove`, `pull`, `healPct`, `hurt`, `styleOf`, `BOSS_GRADES`
  - `registerBosses(list)` lets new bosses plug in with `{key,id,name,epithet,grade,color,lv,skills,ult,style,lines,loot}`
  - hooks: `onTick`, `onHurt`, `onEnrage`, `onUlt`, `pickTarget`, `cycle`
- **Entity contract:** the `rpg:attack_state` enum property drives the RP animation controller, `rpg:lock_for_attack` / `unlock_after_attack` events toggle movement 0, the mood groups are `calm/angry/pacify`, and `rpg:phase` is optional. Any new skill anim must be added to the BP enum **and** the RP controller.
- **Spawning** goes through `mobs.js` dungeon/field spawners (`DG.boss`, anchor `bossType`, admin `rpg:dgov bossId`, `__rpgDungeonBoss.assign`) and quest `fight` steps (`qengine.spawnTagged`). `WORLD_BOSS_SPOTS` + `__rpgWorldBoss.summon` exist for world bosses but are unused by quests.
