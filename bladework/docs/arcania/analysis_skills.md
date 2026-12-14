# Line Age / Arcania RPG V12.370 player skills: review and conversion to Bladework (Epic Fight style)

This is a read-only analysis. Sources:
- RPG: `.../scratchpad/arc/bp/scripts/*.js`, `bp/items`, `rp/animations/rpg_player.animation.json`
- Bladework: `/home/user/Ya/bladework` (`docs/combat_redesign.md` v4, `docs/blade_physics.md`, `BP/scripts/moves.js`, `config.js`, `attack.js`, `defense.js`, `main.js`, `hud.js`, `weapons.js`, `generated_weapons.js`)

Contents
- A. RPG inventory: basic combat (A0), then every player skill (A1 to A9)
- B. Bladework inventory (short)
- C. Conversion map, skill by skill, plus a list of skills that don't fit and a list of conflicts between the two systems

Notation
- Ticks: 1 tick = 0.05 s.
- "W/A/R": windup ticks, then the active hit tick(s), then recovery ticks after the last hit. These are proposals, sized to sit next to the existing `moves.js` entries.
- L1–L4: the Bladework hit levels (`combat_redesign.md` 1.3).
- Gauge ✦: the Bladework weapon gauge (0–100).
- RPG `mp` in the tables is the base value written in `jobs.js`. See A0.6 for what the player actually pays.

---

## A. RPG add-on inventory

### A0. Basic combat model

**A0.1 Stats** (`classes.js`, `player.js`, `combat.js`)
- There are four stats: STR (힘), DEX (민첩), INT (지능) and VIT (체력). Since V12.123 each one does a single job:
  - STR: melee physical power.
  - DEX: ranged physical power.
  - INT: magic power.
  - VIT: +40 max HP per point.
- Power curve for STR and INT: `powOf(x) = 1 + soft(x,200,300)/100`, where `soft(x,k,max) = max·x/(x+k)`. That gives +100% at 100 and +150% at 200, with no cap.
- DEX is slower: `powOfR(x) = 1 + soft(x,300,300)/100` (+75% at 100).
- Where a stat value comes from: allocated points + class base + `(combatLv-1)·grow` + the promotion-path bonus (`jobs.js PATHS[].bonus`) + Rex gear (`setStatExtra`).
- Points: 3 per combat level.
- Crit: a flat 5% for ×1.5. Dodge, defence, magic resist and CDR were all removed (they are always 0 now).

**A0.2 Levels**
- Max level is 150. Combat maths uses `combatLv = legacy(lv)`, where Lv.120 maps to 100 (`levels.js`).

**A0.3 HP and healing**
- Max HP = `100 + combatLv·50 + VIT·40`, times the rank bonus. It is applied through `player.json` HP-step events (`rpg:hp_<k>`), capped at 100 000.
- Out of combat (6 s without being hit), the player regenerates 2% of max HP per second.

**A0.4 Normal attacks** (`combat.js initCombat`, `afterEvents.entityHurt`)
- Vanilla melee lands first. If the cause is `entityAttack` and the held item has an `ITEM_ATK` entry, the base becomes `damage − 1 + ITEM_ATK[item]`.
  - Job tools: 20–240 after ×0.75.
  - Divine weapons: about 500.
  - Heukryong: 700.
  - Fiends: 260–300.
  - Rex: about 250.
- The script then removes HP directly by `extra = base·dealMul·crit − damage`, where `dealMul = (1 + meleeSoft(STR)/100) · buff · enhance(+4%/level, +8% from +11) · rank`.
- Skill damage is not boosted a second time. Skills mark the victim in `skillHit` (tick-exact) and `combat.js` skips those hits.
- There is no hit-stop, no combo and no stagger on player melee. It is the plain vanilla swing.
- Job tools are `hand_equipped` items with no bow component. Archers and mages therefore melee with their tool, and their only ranged option is skill ①.

**A0.5 Incoming damage**
- `damage × 1.1` (mobs) `× (1 − DEF/(DEF+K))`, with `K = 740 + 2·attacker combatLv` and a 75% cap (`defense_core.js`). Vanilla armour is neutralised first.
- PvP is toggled in `world_rules.js`. Party members are excluded.

**A0.6 Mana** (`player.js maxMp`, `combat.js` regen)
- Max MP = `200 + combatLv·10`. Regen = `4 + combatLv·0.1` per second.
- Job skills multiply the base mp ×4 when loaded (`tuneJob`), then by `mpMul(lv) = 0.55 + 0.75·t^1.5` (t = combatLv/100, capped at 1.3). That is about ×2.2 at Lv1 and about ×5.2 at Lv100 relative to the table value.
- Weapon skills multiply by `0.45 + 0.65·t`.
- Mana potions (`potion_mp_1..4`) restore about 50% of a level band's pool, with a 10 s shared cooldown.
- The mana display is in the RPG HUD (JSON-UI via title/subtitle), with errors such as `마나 부족` on the action bar.

**A0.7 Cooldowns** (`skills.js`)
- Cooldowns are stored per `player|skillId`. Job skill cooldowns are scaled by key: ②×1.25, ③×1.3, ④×1.4.
- Combo skills on ① use `setCd(8)`: after the last hit of the combo, ① is locked for 8 s.
- `combatStats().cdr` is 0, so nothing reduces cooldowns.
- Cooldowns appear in the HUD skill box (`currentSkillInfo`) and as action-bar text.

**A0.8 Skill inputs** (`skills.js initSkillTriggers` + `skillJumpTick`; you must hold the right tool or weapon)

| key | input | event |
|---|---|---|
| ① | use item (right-click; mobile: long-press) | `afterEvents.itemUse`, not sneaking |
| ② | sneak + use | `itemUse` while sneaking |
| ③ | sneak + new jump press | 1-tick poll of `isJumping && isSneaking` |
| ④ | sneak pressed twice within 16 ticks | poll; weapon skills, or tier-3 / hidden ultimates |

- Exceptions:
  - The Hyeonmu shield uses `itemStartUse`/`itemStopUse`: a press opens a parry window, and a tap of 5 ticks or less is ①/②.
  - Jujak ① step 3 is a separate aim mode: the next click fires.
- `skillLock` blocks every skill and the dash while an ultimate or aim state is running.

**A0.9 Skill damage formulas**
- Job skills (`skills.js power`):
  `0.75 · base{T0 40, T1 60, T2 95, T3 135} · s.pow · statMul(kind: melee=STR, ranged=DEX, magic=INT) · buff · (1+tier·0.1)·(1+combatLv·0.015) · JOB_K[id] · enh · rank`.
  - Each family module then multiplies per hit (the "×0.55" etc. figures below).
  - It also adds ×1.25 for tier-3 paths: sword_emperor, destroyer, archmage, stormlord, and all hidden jobs.
  - MagicSpells-port skills (`s.ms`) scale the original Java numbers by `power/25`.
  - `fx` skills use `M.pain(ctx, e, mul)`, which is `dmg·mul`.
- Weapon skills (`weaponDmg`):
  `rank · {divine 5/3 | heukryong 700/360 | 1} · 200 · mix(STR/DEX/INT by WEAPON_MIX) · buff · (1+combatLv·0.025) · enh · SKILL_K[id]`.
  - Rex weapons multiply by a further 0.72.
- Both the `JOB_K` and `SKILL_K` tables were fitted by simulation to a target "damage per use", which is a function of cooldown and mana.

**A0.10 Classes and progression** (`jobs.js`, `classlock.js`, `reaper.js`, `hidden_jobs.js`)
- The 1st-tier base lines are 전사 / 궁수 / 마법사 / 성직자.
- There are eight 2nd-tier "identities" (classlock).
  - A player chooses one with a 「기억의 조각」 (`CHOOSE_LV` = 1; auto-prompt at Lv15).
  - Only one player per server may hold each class.
  - Choosing one also grants the base line's 1st-tier skills.
- The 3rd-tier awakening is at Lv46 for 5000G.
- Hidden 3rd tiers need tier 2 and Lv46 to begin unlocking. Promotion is at Lv53 for 10000G. Unlock conditions:
  - Soul Reaper: 300 kills at night.
  - Chronomancer: 200 kills with a clock at dusk or dawn.
  - Abyss Knight: 150 kills below Y0 at ≤30% HP.
  - Spirit Shepherd: 200 kills with 5 or more tamed animals near.
- Each path has a dedicated tool `rpg:jt_<path>`, given once. Skills only fire while that tool is in hand.
- Tools are listed under A1–A6.

**A0.11 Dash** (`dash.js`)
- Unlocks at Lv `relv(10)`. While airborne for more than 3 ticks, a new jump press without sneaking dashes in the look direction.
- Knockback 3.4 h / 0.5 v, plus Resistance II for 30 ticks. It plays the `dash` animation with ring and puff particles.
- 80 s cooldown, no mana cost. It can be disabled in settings.

**A0.12 Legacy class skill** (`combat.js castSkill` + `classes.js skill`): dead code
- Nothing calls it. It defines:
  - 숨 고르기 (heal).
  - 대지 가르기: 4-block AoE, `6+STR·0.4`.
  - 관통 사격: 3 targets, `7+DEX·0.5`.
  - 화염구: radius 3, `8+INT·0.6`.
  - 치유의 빛 (party heal).
- It can be deleted in the overhaul.

**A0.13 Player animations** (`rp/animations/rpg_player.animation.json`, played with `p.playAnimation("animation.rpg.<name>")`)

| clip | length (s) |
|---|---|
| slash | 0.42 |
| slash_down | 0.5 |
| spin | 0.5 |
| thrust | 0.4 |
| smash | 0.6 |
| dash | 0.45 |
| shoot | 0.5 |
| shoot_up | 0.55 |
| cast | 0.55 |
| raise | 0.7 |
| iai_ready | 1.15 |
| iai_dash | 0.6 |
| bow_draw | 2.5 |
| reload | 3.0 |
| bow_hold | 1.1 |
| gear_* (15 ODM-gear clips) | 0.3–0.8 |
| w3d_bow_* | — |
| w3d_m_thrust | 0.45 |
| w3d_m_upslash | 0.45 |
| w3d_m_raise | 0.6 |

- There is one generic clip per skill. The actual "move" is almost entirely particles, plus `applyKnockback`/`teleport` on the player.
- There are no per-weapon combo clips. The only exception is an `animation.rpg_w3d.hit_swing` played on every vanilla hit for 3D weapons (`main.js w3dSwing`).
- `rp/entity/player.entity.json` adds 3D held-weapon controllers (`rpgw_ctrl_*`, `rpgw_fp_*`) per item.

**A0.14 Skill visuals**
- Each family has its own particle set: `rpg:wr_*`, `mn_*`, `bl_*`, `dr_*`, `sr_*`, `tm_*`, `ab_*`, `sp_*`, `hm_*`, `bh_*`, `jj_*`, `hr_*`, `rx_*`, `vfx_*`.
- Magic circles are drawn by `magic.js drawMagic`, with a server particle budget (`pbudget.js`).
- Hit detection is sphere or cone queries (`M.around`) at `system.runTimeout` offsets. There is no blade sweep.

---

### A1. Warrior line (`warrior.js`, key `wr`)

Paths and tools:
- 전사 (T1): 전사의 검 (sword).
- 기사 swordmaster (T2): 차가운 달빛 클라우드 (greatsword shape).
- 검황 sword_emperor (T3): 황금의 장검.
- 광전사 berserker (T2): 핏빛칼날 블라디.
- 파괴자 destroyer (T3): 불마의 도끼.

Passive 「분노」 (berserker and destroyer tools):
- Being hit adds up to 15 (`damage·2.5`). Skill hits add 6 each, up to 30 per cast.
- It decays by 3 per second after 5 s out of combat.
- At 100 it becomes 「격노」: the next skill consumes it for bigger range, ×1.3–1.4 damage and one extra effect layer.

The "hit" column gives the per-hit multiplier of ctx.dmg (T3 paths ×1.25 on top).

| id | name | key | Lv | mp/cd | shape / hit | anim | notes |
|---|---|---|---|---|---|---|---|
| jw_warrior_1 | 강베기 | ① | 1 | 4 / 0.5 | 2-hit combo; cone r3.2 (cos 0.3); ×0.55 then ×0.65; hit at +2t | slash | 8 s lockout after hit 2 |
| jw_warrior_2 | 돌진 베기 | ② | 13 | 12 / 8 | knockback-dash 2.4 for 6 t; r1.8 ×0.8 along the path; end cone r3 ×0.5 | dash | — |
| jw_warrior_3 | 대지 강타 | ③ | 20 | 16 / 13 | hop 0.55 → slam −1.2; ground r3.5 ×0.9; knock-up 0.4 | raise→smash | — |
| jw_swordmaster_1 | 월광 연참 | ① | 32 | 6 / 0.5 | 3-hit; cone r3.4 ×0.5; hit 3 sends a crescent wave 9 blocks (moonWave) | slash / slash_down | 8 s lockout |
| jw_swordmaster_2 | 섬월 | ② | 40 | 20 / 10 | 10-block pierce dash (lane 1.8 wide); ×0.35 pass, ×0.8 at max 3 marks; X-cut bursts at +10 t | dash | — |
| jw_swordmaster_3 | 만월 회전 | ③ | 36 | 22 / 14 | spin r≈3.5 ×0.85, pulls in; ground glyph ×0.9 + knock-up | spin | — |
| jw_sword_emperor_1 | 만월 연참 | ① | 46 | 7 / 0.5 | 4-hit ×0.62; hit 4 = round wave 13 blocks | slash | 8 s lockout |
| jw_sword_emperor_2 | 월영 섬 | ② | 53 | 24 / 10 | 12-block pierce, max 5; X-cut + shadow clone extra cut ×0.5 | dash | — |
| jw_sword_emperor_3 | 월식 회전 | ③ | 53 | 26 / 14 | 2 spins ×0.7; eclipse glyph; red-rim ring | spin | — |
| jw_sword_emperor_4 | 월하 일섬 | ④ | 59 | 55 / 45 | iaido: `iai_ready` (≈20 t skillLock), dash 2.2; front sector 16.5 blocks (cos 0.45) ×2.2 + knock-up; afterglow ×0.5 at +30 t; sky darkens, giant moon | iai_ready→iai_dash | ultimate |
| jw_berserker_1 | 혈참 회전 | ① | 32 | 6 / 0.6 | 2-hit spin r3 then 3.5 (+1.2 when 격노); ×0.5 / ×0.6; 5% lifesteal | spin | 8 s lockout |
| jw_berserker_2 | 분노 폭주 | ② | 40 | 25 / 25 | buff: 6 s strength + speed, rage +25 (격노: 10 s, strength II) | raise | pure buff |
| jw_berserker_3 | 혈열 강타 | ③ | 36 | 20 / 13 | leap 0.6 → slam; 3 blood cracks (5 with 격노) ×0.85 lanes; centre ×1.3 r5–6 + knock-up | raise→smash | — |
| jw_destroyer_1 | 대지 가르기 | ① | 46 | 7 / 0.6 | 3-hit; ember arcs cone r3.3 ×0.55/0.6; hit 3 = 10-block lava crack (14 with 격노), r1.8 ×0.8 per segment | slash / slash_down | 8 s lockout |
| jw_destroyer_2 | 용린 폭주 | ② | 53 | 30 / 25 | buff 8 s (12 with 격노): strength II, speed, resistance; every melee hit makes a fire shock r2.2 ×0.3 | raise | buff + on-hit proc |
| jw_destroyer_3 | 낙룡 강하 | ③ | 53 | 30 / 16 | high leap 1.35, hang, slam −2; cracks in all directions ×0.85; centre ×1.3 | raise→smash | — |
| jw_destroyer_4 | 용멸 | ④ | 59 | 55 / 45 | charge (skillLock ≈20 t) → slam r3.5 ×0.8 → 3 cracks of 16 blocks with fire pillars ×1.0 (set on fire) → "dragon jaw" close r6 ×1.3 | raise→smash | ultimate |

### A2. Archer line (MagicSpells port `ms` + `spellbook.js fx`)

Paths and tools:
- 궁수 (T1): 궁수의 장궁.
- 설원 궁수 sniper (T2): 뇌격의 궁.
- 매의 눈 hawkeye (T3): 시련의 활.
- 현상금 사냥꾼 hunter (T2): 피의 곡궁 (spear shape).
- 야수왕 beastlord (T3): 짐승의 장궁 (greatsword shape).

The `ms` skills replay Java MagicSpells yml from `msdata.js` (1.3 MB) through `msrun.js`. Their shapes are fixed by the data. The table gives the description.

| id | name | key | Lv | mp/cd | behaviour | anim |
|---|---|---|---|---|---|---|
| j_archer_1 | 관통 사격 | ① | 1 | 10 / 5 | piercing projectile 32 blocks, speed 3, ×1.6 (pow), DEX | shoot |
| j_archer_2 | 화살비 | ② | 13 | 22 / 14 | ring in the sky at a look-point 32 blocks away; 3 waves r4 ×0.8 | shoot_up |
| j_archer_3 | 후방 도약 사격 | ③ | 20 | 14 / 9 | leap back 8, 0.8 s invulnerable; 3 piercing arrows (0, ±20°) 22 blocks ×1.4·0.8 | shoot |
| j_sniper_1 | 혹한의 연격 | ① | 32 | 15 / 8 | leap back, scatter ice-blade bolts (`네일링RCmulti`) | shoot |
| j_sniper_2 | 혹한의 폭풍 | ② | 40 | 45 / 40 | shadow-step, then an ice storm grinds the area | raise |
| j_sniper_3 | 빙결 질주 | ③ | 36 | 30 / 25 | 6 dashes leaving ice ellipses | dash |
| j_hawkeye_1 | 그림자 다섯 갈래 | ① | 46 | 20 / 8 | 5-way shadow bolts, vortex on impact | shoot |
| j_hawkeye_2 | 암흑 강림 | ② | 64 | 60 / 60 | dark orb pulls in and drains, then a big explosion | raise |
| j_hawkeye_3 | 그림자 나선 | ③ | 53 | 35 / 30 | spirals in all directions, silences | shoot_up |
| j_hunter_1 | 영혼 수확 돌격 | ① | 32 | 15 / 8 | 2 charges, 4-layer ellipse drain | thrust |
| j_hunter_2 | 영혼 낙인 | ② | 40 | 30 / 25 | lifts the front target, 20 rapid soul hits | thrust |
| j_hunter_3 | 영혼의 소용돌이 | ③ | 36 | 30 / 25 | big soul spiral sweeps repeatedly | raise |
| j_beastlord_1 | 도살 | ① | 46 | 20 / 10 | butcher's circular slash | spin |
| j_beastlord_2 | 살점 폭발 | ② | 64 | 45 / 30 | 3-colour spheres; weaken + silence AoE | smash |
| j_beastlord_3 | 학살 | ③ | 53 | 50 / 40 | grab the target, dozens of cuts, blood whirl finisher | slash |

Note: the hunter and beastlord skills are labelled `kind: "melee"` (STR), even though the line is "archer".

### A3. Mage line (`mage.js`, magic-circle caster, INT)

Paths and tools:
- 마법사 (T1): 견습 마법 지팡이.
- 화염 수도사 elementalist (T2): 크티아스의 마도서.
- 대마법사 archmage (T3): 그림자 (scepter).
- 뇌전 마도사 stormcaller (T2): 뇌전의 창 (spear).
- 폭풍의 군주 stormlord (T3): 폭풍의 삼지창 (trident).

| id | name | key | Lv | mp/cd | shape / hit | anim |
|---|---|---|---|---|---|---|
| jm_mage_1 | 마력탄 | ① | 1 | 4 / 0.5 | 3-shot; bolt to aim (≤26), hitR 1.3 ×0.5; shot 3 big + AoE | cast |
| jm_mage_2 | 비전 폭발 | ② | 13 | 16 / 10 | circle under self; +12 t blast r4 ×1.0, toss | raise |
| jm_mage_3 | 순간이동 | ③ | 20 | 12 / 7 | teleport 8 blocks in the look direction; arrival r2.5 ×0.35 | — |
| jm_elementalist_1 | 원소 연탄 | ① | 32 | 6 / 0.5 | fire bolt (burn) → ice bolt (slow) → 2 big elemental bolts with AoE | cast |
| jm_elementalist_2 | 원소 폭발진 | ② | 40 | 24 / 12 | at look-point, +14 t ring of fire pillars and ice spikes r4.5 ×1.1, slow, burn | raise |
| jm_elementalist_3 | 화염 운석 | ③ | 36 | 28 / 16 | sky seal; meteor lands at about +28 t, r4.5 ×1.4, burn | raise |
| jm_archmage_1 | 성좌 탄막 | ① | 46 | 7 / 0.5 | 4-hit star bolts from 3 floating circles; hit 4 fires all three | cast |
| jm_archmage_2 | 삼위 마법진 | ② | 53 | 30 / 14 | 3 sky circles, light beams at +14/+19/+24 t, r3.2/2.6 ×0.95 | raise |
| jm_archmage_3 | 시간 결계 | ③ | 53 | 32 / 18 | field: slow → freeze → burst at +72 t (×0.6, ×0.9) | raise |
| jm_archmage_4 | 천체 붕괴 | ④ | 59 | 60 / 45 | 10–14 star meteors (+22..+58 t) then a pillar at +72 t, r7 ×1.8 | raise |
| jm_stormcaller_1 | 뇌창 | ① | 32 | 6 / 0.5 | 3-shot lightning spear; shot 3 = 3-way | cast / shoot |
| jm_stormcaller_2 | 뇌전 결계 | ② | 40 | 26 / 14 | seal at look-point; strikes for 4 s, r1.9 ×0.45 every 6 t | raise |
| jm_stormcaller_3 | 연쇄 번개 | ③ | 36 | 22 / 10 | chain from the aimed target to up to 6 (hop 6 blocks) | shoot |
| jm_stormlord_1 | 천뢰창 | ① | 46 | 7 / 0.5 | 4-shot; shot 4 = 5-way | cast / shoot |
| jm_stormlord_2 | 폭풍 영역 | ② | 53 | 32 / 16 | 5 wandering seals, strikes for 4 s, ×0.42 | raise |
| jm_stormlord_3 | 뇌신포 | ③ | 53 | 34 / 16 | charge 14 t, then a 22-block beam | shoot |
| jm_stormlord_4 | 만뢰 | ④ | 59 | 60 / 45 | sky hexagram, lightning rain ×0.3, final bolt +72 t r6.5 ×1.8 | raise |

### A4. Cleric line (`spellbook.js` / `elements.js fx` + MagicSpells port)

Paths and tools:
- 성직자 (T1): 성직자의 서 (mace shape).
- 무녀 priest (T2): 신성예찬의 서.
- 대주교 archbishop (T3): 물의 성홀.
- 수호기사 paladin (T2): 성 비에르의 검.
- 성전사 crusader (T3): 업화의 전쟁망치.

| id | name | key | Lv | mp/cd | behaviour | anim |
|---|---|---|---|---|---|---|
| j_cleric_1 | 치유의 빛 | ① | 1 | 25 / 15 | heals self and party within 8: `(6+INT·0.4+VIT·0.3)·(1+tier·0.15)` | raise |
| j_cleric_2 | 신성 강타 | ② | 13 | 15 / 8 | light beam at the looked target (8), +4 t r2.5 ×2.0, stun 1.5 s | slash_down |
| j_cleric_3 | 수호의 빛 | ③ | 20 | 20 / 25 | party within 8: Resistance II + Absorption II for 8 s | raise |
| j_priest_1 | 부채 바람 | ① | 32 | 15 / 10 | whirlwind around self (`도사_R_M`) | cast |
| j_priest_2 | 풍신 결계 | ② | 40 | 45 / 60 | big wind barrier, pushes out and damages over time | raise |
| j_priest_3 | 오방 표식 | ③ | 36 | 35 / 40 | 5 marks, chain of wind blasts | shoot_up |
| j_archbishop_1 | 수류 법진 | ① | 46 | 40 / 20 | water circle r4, 3 s: heals allies ×3, ×0.3 to foes | raise |
| j_archbishop_2 | 해일 법진 | ② | 64 | 55 / 30 | circle r7 at look-point; +26 t erupts ×1.6·pow 3.0, lifts foes, heals allies | raise |
| j_archbishop_3 | 와류 | ③ | 53 | 35 / 18 | vortex r5, 5 pulses ×0.3, pulls in | spin |
| j_paladin_1 | 총칼 사격 | ① | 32 | 20 / 12 | binds, fires flame shots, red ring dash (`총칼RCMulti2`) | shoot |
| j_paladin_2 | 악마 사냥 | ② | 40 | 40 / 40 | 「데런」 demon-hunter combo | raise |
| j_paladin_3 | 검풍 돌진 | ③ | 36 | 40 / 30 | 3 dash-cuts → whirl launcher → landing burst | dash |
| j_crusader_1 | 화염 선회 | ① | 46 | 30 / 8 | spin r3.6, +4 t ×2.0, burn 3 s | spin |
| j_crusader_2 | 작열 질주 | ② | 64 | 35 / 12 | leap-dash 22 for 10 t, r2.2 ×2.2 per foe, burn | dash |
| j_crusader_3 | 업화 강림 | ③ | 53 | 50 / 22 | leap (8, 9), slam r5 ×1.4·2.8, toss, burn 5 s | raise→smash |

### A5. Hidden jobs (`reaper.js`, `hidden_jobs.js`; ×1.25)

Tools:
- 영혼 수확자: 영혼의 낫 (scythe).
- 시간술사: 멈춘 시계의 홀 (scepter).
- 심연의 기사: 심연의 대검.
- 혼령 인도자: 혼령 인도자의 지팡이.

Resources and passives:
- Soul Reaper 「영혼」 (0–10): +1 and 3% heal whenever a foe dies within 10.
- Chronomancer 「시간 조각」 (0–6): from hits. Passive auto-rewind: below 25% HP it returns to its position and HP from 3 s earlier, once per 90 s.
- Abyss Knight 「침식」 (0–100):
  - Rises by `damage·3` when hit, falls 1/s.
  - Raises skill damage by up to +30%, and incoming damage by up to +15%.
- Spirit Shepherd 「유대」 (0–100). Passive spirit wolf bites the nearest foe within 6 every 2 s.

| id | name | key | Lv | mp/cd | behaviour | anim |
|---|---|---|---|---|---|---|
| jr_soul_reaper_1 | 사신의 낫질 | ① | 53 | 7 / 0.5 | 3-hit: cone r4 ×?; hit 3 = spin r4.6 ×0.85, pulls in, soul shards | slash / spin |
| jr_soul_reaper_2 | 영혼 사슬 | ② | 53 | 24 / 12 | chains up to 4 in a 14-block cone (cos 0.5); ×0.8, root 2 s, pull ×0.6; 「낙인」 ×1.5 for ④ | shoot |
| jr_soul_reaper_3 | 망령 행진 | ③ | 53 | 28 / 15 | wraith form; teleport-slash through foes within 9, 3 times (+1 per 3 souls, max 6 souls) ×0.7 | — |
| jr_soul_reaper_4 | 영혼 수확 | ④ | 59 | 60 / 45 | death circle; pulls souls from up to 12 foes, then a big spin; executes ≤15% HP (≤80 max HP, 3 max); souls scale damage and heal | raise→spin |
| jh_chrono_1 | 초침 베기 | ① | 53 | 6 / 0.5 | 3-hit clock-hand cone r3.4–3.6; hit 3 = clock-face burst r4 ×0.9; +time shards | slash / spin |
| jh_chrono_2 | 정지 구슬 | ② | 53 | 24 / 12 | orb burst r3.5 ×0.6; freeze 2 s; on release 40% of damage taken meanwhile | cast |
| jh_chrono_3 | 되감기 | ③ | 53 | 20 / 10 | teleport back to the 2 s-ago spot; afterimages along the path r2.6 ×0.75; 3 shards → heal 12% | spin |
| jh_chrono_4 | 시간 붕괴 | ④ | 59 | 60 / 45 | huge clock field: slow → stop → 12 bell blasts ×0.28 → centre ×1.6 (scaled by shards) | raise |
| jh_abyss_1 | 심연 베기 | ① | 53 | 6 / 0.5 | 3-hit cone r3.3–3.5; hit 3 = 5 tentacles r3.2 ×0.95, lift | slash / slash_down |
| jh_abyss_2 | 끌어당기는 손 | ② | 53 | 22 / 11 | 6 tentacles erupt forward ×0.6, slow, pull at +16 t | cast |
| jh_abyss_3 | 공허 돌진 | ③ | 53 | 22 / 9 | portal; teleport behind a foe within 12, slash r3 (×1.2 target, ×0.7 others) | — |
| jh_abyss_4 | 심연화 | ④ | 59 | 50 / 45 | 7 s transformation (12 at 침식 100): strength, speed, resistance, 2.5% melee lifesteal, +35% skills; ends in a black hole pull, then r? ×1.8 | raise |
| jh_spirit_1 | 혼령 지휘 | ① | 53 | 6 / 0.5 | 3-hit command: wolf bite ×0.6, ×0.65; bear charge ×0.9, lift (RANGED → DEX) | cast |
| jh_spirit_2 | 까마귀 떼 | ② | 53 | 22 / 11 | 12 crows in a fan 14 blocks, ×0.3 multi-tick, blind 2 s | shoot_up |
| jh_spirit_3 | 수호 사슴 | ③ | 53 | 26 / 16 | heals allies 15% + regen; antler charge 9 blocks ×0.8, toss | raise |
| jh_spirit_4 | 백귀 행렬 | ④ | 59 | 60 / 45 | 24 spirit beasts in 6 lanes sweep 24 blocks; ×(1+bond/100·0.5) | raise |

### A6. Unique weapon skills (class-free, server-unique hidden-quest weapons; `hidden_weapons.js` binds them)

- Inputs are ①–④ as in A0.8.
- The cd/mp below are the final values from `WEAPON_TUNE` in `skills.js`, which override the values written in the module files.
- Damage = `weaponDmg · SKILL_K` (A0.9).

**사신수 (divine, ×5/3)**

| id | weapon | name | key | cd / mp | behaviour (summary) |
|---|---|---|---|---|---|
| w_cr_1 | 청룡의 창 | 유수 | ① | 4 / 40 | slide forward, water-curve stroke around the body |
| w_cr_2 | 〃 | 와선창 | ② | 20 / 120 | whirl dash → left/right half-turns → aerial spin → slam (water pillars) → back off → lightning thrust |
| w_cr_3 | 〃 | 청룡 강림 | ③ | 120 / 320 | storm cloud; the Azure dragon circles, dives into the ground, binds the area, lightning rain (about 8.5 s; locks ③/④) |
| w_cr_4 | 〃 | 천룡추 | ④ | 90 / 260 | lightning dash → cuts → flying sword wave → rise, dragon head beside you → dive together (optional 3rd-person cam) |
| w_bh_1 | 백호의 도끼 | 할퀴기 | ① | 3 / 35 | X claw, then a pounce with a giant 5-line claw |
| w_bh_2 | 〃 | 질풍조 | ② | 16 / 100 | dash with rapid claws; X burst at the end |
| w_bh_3 | 〃 | 습격 | ③ | 75 / 200 | hop, slam, then teleport behind each nearby foe and claw |
| w_bh_4 | 〃 | 천붕 | ④ | 110 / 300 | launches self and nearby entities; giant tiger paw; falling axe slam, ground split |
| w_jj_1 | 주작의 활 | 화시 | ① | 0.35 / 15 | 3-stage: arrow → 3 proximity-fuse arrows → aim mode (ghost body, real body in the sky; timing gauge ×0.4/1/1.5; 5 s) big arrow. 6-arrow magazine |
| w_jj_2 | 〃 | 연사 | ② | 18 / 110 | step back, 6 phantom bows, 3 volleys, feather arrow rain |
| w_jj_3 | 〃 | 비상 | ③ | 80 / 210 | back-leap and hover, 3 wing flaps of fire rain, giant bow fires the Jujak |
| w_jj_4 | 〃 | 홍련군무 | ④ | 110 / 300 | possessed by a giant Jujak, soar, split into 3, 12 homing arrows |
| w_hm_1 | 현무의 방패 | 귀갑타 | ① (tap) | 0.35 / 12 | 3-hit: shield push → snake-tail swing (poison) → slam crack + launch; +15% per 현무 기운 |
| w_hm_2 | 〃 | 사신독굴 | ② (sneak tap) | 22 / 100 | snake orbits 2.5 s (bites, deflects projectiles), then burrows to 5 foes within 14 and bites; poison mist |
| w_hm_3 | 〃 | 붕지 | ③ | 90 / 240 | shield slam: 20-block ground eruption, launches all; obsidian pillars; 4 s 현무진 wall (consumes stacks) |
| w_hm_4 | 〃 | 천수진 | ④ | 120 / 320 | circle + halo shield + snakes; 3 push waves; 5 s dome protects allies, poison rain outside; dome bursts |

Passives on the Hyeonmu shield:
- 등껍질: −20% damage from the front ±60°.
- Parry: a press opens a 6-tick window (with Resistance III for the window). A hit from the front inside it becomes damage 0, the attacker is stunned 1 s and knocked back, you counter ×0.6, gain +1 현무 기운 (max 3, 15 s), and a 3 s 현무진 wall appears.
- If the parry window whiffs, parry is locked for 16 ticks.
- Holding the press blocks 50% of front damage.
- 현무진 (wall or dome): negates damage from the front side, destroys projectiles.

**흑룡의 검 (×700/360)**

Passive 「용맥」 1–5: landing a different skill within 1.5 s of the last gives +6% per stage, and the dragon grows. Falls take no damage.

| id | name | key | cd / mp | behaviour |
|---|---|---|---|---|
| w_hr_1 | 용조 연참 | ① | 0.35 / 8 | 4-hit, each a big dash toward the look direction (vertical in the air), crescent wave projectile; hit 4: the dragon bursts out and drags you along. Becomes breath (in ②) or a spin-leap (in ③) |
| w_hr_2 | 흑룡 비행 | ② | 20 / 120 | ride the dragon for 4 s with look steering; click = breath ×3; sneak = dive |
| w_hr_3 | 천쇄 | ③ | 25 / 160 | chain grapple (ODM gear, 5 anchors via jump), wings, the dragon follows and dives on click |
| w_hr_4 | 결계 「용린옥」 | ④ | 120 / 300 | 14–18-radius scale dome for N s: you are faster, get an extra air jump, and homing bites; foes slowed; collapses onto foes |

**사흉수 (fiends, ×1, about 75% of divine)**

- "Re-press" means: press the same key again within a window, for no cd and no mp.
- Passive on 도철: 「허기」 fills over time. At 100 it drains 2% HP per tick-interval. Biting lowers it.

| id | weapon | name | key | cd / mp | behaviour |
|---|---|---|---|---|---|
| w_hd_1 | 혼돈의 낫 | 낫 회전 돌진 | ① | 2.5 / 25 | scythe orbit cut, then a dash that flings foes (re-press: leap / collide) |
| w_hd_2 | 〃 | 쇄박 | ② | 18 / 90 | smoke clots around the aimed foe (24), chains bind 3 s; re-press: pull |
| w_hd_4 | 〃 | 사신 강하 | ④ | 100 / 280 | plunge from above (or down along the look ray) spinning a giant scythe; ground burst |
| w_qq_1 | 궁기의 쌍발톱 | 쌍조 연참 | ① | 0.35 / 15 | 4-hit, a short dash each; hit 4 = rising cut with you; marks the foe |
| w_qq_2 | 〃 | 흑익 활공 | ② | 14 / 70 | glide 3 s; click = dive claw |
| w_qq_3 | 〃 | 표식 도약 | ③ | 60 / 140 | teleport behind the marked foe nearest the aim; re-press within 1.5 s for the next (max 4) |
| w_qq_4 | 〃 | 흉익 강림 | ④ | 110 / 300 | hover 3 s, feather barrage per click (6), final dive on all marked |
| w_tw_1 | 도올의 대망치 | 분쇄 | ① | 0.45 / 15 | 3-hit (swing, swing, ground slam; in the air a falling slam), scaled by built-up momentum |
| w_tw_2 | 〃 | 멈추지 않는 돌진 | ② | 15 / 75 | 1.5 s steerable charge pushing foes; wall impact = shockwave; re-press = uppercut |
| w_tw_3 | 〃 | 망치 투척 | ③ | 60 / 140 | thrown hammer sticks at the aim point; re-press within 3 s = pulled to it, landing slam |
| w_tw_4 | 〃 | 폭주 | ④ | 110 / 300 | high leap, earthquake; for 8 s every landing quakes |
| w_tt_1 | 도철의 아가리 | 탐식 | ① | 0.4 / 15 | 3-hit maw bites; hit 3 pulls in; lowers hunger |
| w_tt_2 | 〃 | 집어삼키기 | ② | 15 / 75 | maw flies 9 blocks; on a bite you are pulled to the foe, 3 bites drain HP |
| w_tt_3 | 〃 | 탐식 도약 | ③ | 60 / 140 | big leap to the aim point, bite on landing; landing on a foe resets the cooldown |
| w_tt_4 | 〃 | 현신 | ④ | 110 / 300 | sky mask, vortex pull; 3 s of click-mash chewing (≤12), then swallow; hunger 0 |

**렉스의 명작 (Rex masterpieces, ×0.72)**

- 3 keys only. The cd/mp below are as written in `rex_skills.js`; they are not in `WEAPON_TUNE`.
- Rex gear (armour, ring) adds stats, a set bonus and per-weapon on-hit passives (`rex.js` ⑥).

| id prefix | weapon | ① (cd 0.5–0.6, mp 12–14) | ② | ③ |
|---|---|---|---|---|
| w_rx_bal | 발뭉 | 피의 베기: blood crescent, 1% heal per foe | 용살 일격 16/90: leap, golden ghost sword slam, wither/weakness, bonus vs bosses/dragons | 피의 계약 70/180: pay 12% HP → 8 s Strength II, Resistance I; ① throws sword waves |
| w_rx_tri | 바다의 창 | 조류 찌르기: 7-block piercing jet | 조류 돌진 18/100: dash, spin tidal wave, 6 water pillars, push + slow | 바다뱀의 노래 60/160: sea serpent coils you then slams forward; Regen II, dolphin's grace, conduit power |
| w_rx_nm | 악몽 | 악몽 베기: blood cut, weakness, shadow echo cut | 공포의 그림자 18/100: 6 eye pairs close in, pull r7, fear (slowness IV, weakness, blind, darkness) | 악몽의 문 40/150: back off, open a rift, cross behind the looked-at foe, 3 cuts |
| w_rx_js | 심판의 지팡이 (magic) | 심판의 별: star projectile (extra vs undead) | 성스러운 사슬 14/90: step back, chain-bind 4 nearest foes within 10 | 별의 심판 50/170: rise, 7-star constellation, sealing glyph, light pillars + star rain |
| w_rx_lv | 레비아탄 | 독니 베기: twin fang cuts, poison | 바다뱀 물기 16/90: serpent pounce, jaw bite, strong poison | 레비아탄 강림 55/170: black water ring, leviathan rises and slams (poison, wither) |
| w_rx_jh | 심판의 망치 (60/40 phys/mag) | 심판의 일격: ground split ahead | 성광 진동 18/110: leap slam, 3 shock rings, slow foes, regen allies | 최후의 심판 70/200: storm cloud, giant light hammer, 5 lightning strikes; scales with masterpieces owned; Strength II 8 s |
| w_rx_ic | 얼음의 창 | 빙결 찌르기: 7-block ice needle, slow | 서리 폭발 18/100: spin, ice shards r6, root (slowness V) 2 s | 얼음 감옥 50/160: frost dragon spirals onto the look-point, ice spear rain, ice wall prison, stun 3 s, shatter |

### A7. Artifacts (`artifact.js`, `artifact_table.js`)

There are 3 slots (1 base; 영주 2; 백작 3). 24 artifacts. None is a combat skill in the Epic Fight sense.

Combat-relevant passives:

| artifact | effect |
|---|---|
| charm | heal 6% of damage taken |
| moss | 2% HP every 2 s after 8 s without being hit |
| boots | Speed I |
| ring | 4% lifesteal |
| frost | 10% slow II on hit |
| flame | 8% ignite on hit |
| cloak | sneak still 2 s → invisible |
| belt | Resistance I at ≤30% HP |
| thunder | 5% chance of +25% bonus damage |
| emblem | +6% vs bosses |
| crown | +4% damage and 4% damage-taken heal |

Actives (menu button, cooldown in ms):

| artifact | effect | cooldown |
|---|---|---|
| feather | recall to waystone | 10 min |
| compass | navigate | 30 s |
| horn | slow + weakness in 12 | 60 s |
| mask | push + slow in 8 | 90 s |
| hourglass | cleanse + Speed II + Resistance II 5 s | 3 min |

Utility: lantern, gloves, scale, down, owl, medal, balance, chalice.

### A8. Potions (`potions.js`)
- HP and MP potions, tiers 1–4, plus an elixir. They are food items with a 0.6 s drink.
- Each heals instantly, then adds 8 smaller ticks over 4 s.
- Shared cooldowns: HP 8 s, MP 10 s, elixir 30 s.

### A9. Counts
- 80 job skills:
  - warrior line 17
  - archer line 12
  - mage line 17
  - cleric line 12
  - paladin/priest MagicSpells ports 6
  - hidden 16
- 56 weapon skills: divine 16, heukryong 4, fiends 15, Rex 21.
- Plus: 1 dash, 9 passive resources/procs, 24 artifacts, potions, and 5 dead legacy class skills.

---

## B. Bladework inventory

**Inputs** (`combat_redesign.md` 1.1, `main.js`, `defense.js`)

| input | action |
|---|---|
| attack (`playerSwingStart`) | next combo hit |
| attack pressed late (7–13 t after the previous hit) | derived move A |
| stick pulled back + attack | derived move B |
| sprint + attack | dash attack |
| falling + attack | air attack |
| attack within 6 t after a dodge | dodge counter |
| hold sneak | guard; a 5 t window at guard start is a parry |
| sneak + attack with gauge ✦ ≥ cost | weapon skill (`cls.skill`); shield bash costs 40 |
| sneak twice within 16 t | art (`cls.art`), azure and ember only |
| jump twice within 8 t (or sneak twice, by setting) | dodge (roll, sidestep or backstep; 10 i-frames; cd 16) |
| attack on a stunned foe | chest-thrust execution + flurry |
| use (spear only) | attack at range on touch |

**Resources**
- Gauge ✦ 0–100. Each hit adds `cls.gain × min(targets, 3)` (5–16). A parry adds +25 and a just dodge about +15.
- Per-weapon rule resources (v4 design): ember seeds (implemented); sword momentum, greatsword beat, spear distance, axe endure count, longsword stance, saber flow, mace stagger ×2, fist air count (designed).
- Common stagger meter → stun → execution.
- Stamina fields exist in `CFG`/`state`, but nothing spends them. The README says "There is no stamina".
- There is no mana, and the only cooldowns are the dodge and the L4 cap (100 t). The boss ult has `ULT_COOLDOWN`.

**Weapons** (`moves.js CLASSES`; items in `generated_weapons.js`; `ALL_WEAPONS=false`, so only `bw:*` items are live)

| class | item(s) | combo | rule (v4) | skill (sneak+atk, ✦100) | art |
|---|---|---|---|---|---|
| sword | bw:iron_blade (8) | 5 (planned 4) | momentum ×3 via parry/just dodge → 되갚기 L4 | Tempest Wheel (24 t, hits 6/15) | — |
| spear | bw:iron_spear (7) | 4 | distance thrusts 0–4 → pierce L4 | Skewer Rush (24 t, 4 hits) | — |
| dagger | bw:iron_dagger (4) | 4 | back ×1.6 | Hundred Fangs (22 t) | — |
| axe | (vanilla only) | 2 | endure hits ×3 → 쪼개기 L4 | Quake Cleaver (26 t, hit 13) | — |
| longsword | — (no item) | 4 | 2 stances → 연무 L4 | Rising Moon (24 t) | — |
| greatsword | — (frost uses it) | 2 (+frost 3) | beat 1–5 → slam L4 | Titan's Verdict (34 t, hits 7/13/22) | — |
| saber | — | 3 (cyclic) | flow 0–10 → flash dash L4 | Flash Step (22 t) | — |
| mace | vanilla mace | 2 | stagger ×2 → stunned slam L4 | Meteor Drop (26 t) | — |
| fist | empty hand | 3 (planned 4) | air hits → slam L4 | Iron Palm (18 t, ×6.0) | — |
| bow | vanilla bow | — | arrows fill ✦ and stagger | Arrow Storm (60 ✦) | — |
| shield (off-hand) | vanilla shield | — | wider guard, easier parry | Shield Bash (40 ✦) | — |
| tide (spear) | bw:tide_spear (8) | 4 | slow / douse on hit | Tidal Surge / Dragon Tide | — |
| azure (spear) | bw:azure_spear (9) | tide moves | lightning | Coiling Tide (`coil.js`, 190 t) | Azure Dragon (118 t, sneak ×2) |
| ember (dagger, v5) | bw:ember_dagger (5) "주작" | 4 + graze / back / counter | **seeds 0–5 → ignite L4** | (dagger) | Vermilion Bird (`jujak.js`, 10 s, sneak ×2) |
| storm (sword) | bw:storm_blade (9) | 5 | spark chain 35% | Thunder Wheel | — |
| frost (greatsword) | bw:frost_greatsword (10) | 3 | chill → freeze on hit 3 | Glacier Verdict | — |

Other systems:
- White Tiger claw (`tiger.js`, test only via `/scriptevent bw:claw`).
- Bosses with telegraphed strings: Blademaster, Ravener, Duelist, titans.
- Mob wind-up conversion of vanilla humanoid melee.
- L4 cameras, orbit camera presets, overlays (`hud_screen.json`).
- Action-bar HUD every 2 ticks.

---

## C. Conversion map

### C0. Conversion rules (proposal)

1. **Tools become weapons.**
   - Every RPG job tool `rpg:jt_<path>` and unique weapon becomes a Bladework weapon: an entry in `CUSTOM_WEAPONS` with `cls` (or `kind` + `el`).
   - The path is no longer something you "hold to unlock skills". The weapon is the moveset.
   - Job progression (T1 → T2 → T3) keeps the same weapon class and swaps in upgraded moves:
     - T2 adds derived moves.
     - T3 adds the L4 finisher and the art.
2. **Key slots.**

   | RPG key | Bladework slot |
   |---|---|
   | ① combo skills | the attack chain (free, no mana, no 8 s lockout) |
   | ② | derived A (late press) or derived B (pull back), whichever matches the motion; a dash-type ② becomes the dash attack |
   | ③ | weapon skill (sneak + attack, ✦100) |
   | ④ ultimates | art (sneak twice, ✦100) |

   - When ③ is a pure movement trick, it becomes derived B or the dodge counter instead.
   - A weapon with an art must use the double-jump dodge (same rule as azure and ember).
3. **Mana is removed from melee.**
   - Cost moves to ✦.
   - The "power" lives in the L3/L4 rule resource: rage → endure, souls → seeds-like, erosion, time shards, bond, 현무 기운, 용맥, hunger.
   - Each weapon keeps one rule only (v4 principle 1).
4. **Cooldowns are removed.** The ✦ cost, the L4 cap of 100 t and the 30 t camera gap replace them.
5. **Range is capped.**
   - Melee: 1.9–5.6 blocks, as in `moves.js`.
   - Lane/projectile moves: ≤ 7 blocks (ember back throw: 6).
   - Arts: ≤ 8 blocks on the main hit. Spectacle may draw further, but must not hit.
   - Anything that teleports, flies, steers or locks the player for more than 12 t of camera becomes an art with a hard cap, or is cut.
6. **Stat buffs become passives or rule effects.** Pure buffs (분노 폭주, 용린 폭주, 피의 계약, 수호의 빛) either become a weapon-rule effect ("armour during swing") or a ✦-spending stance toggle. Otherwise they are cut.
7. **Damage.** Use `moves.js` multipliers × the weapon `dmg`. The RPG `JOB_K`/`SKILL_K`/`WEAPON_TUNE` calibration is dropped. See conflict X3 for the scale problem.
8. **Ranged and caster lines** (archer, mage, priest, part of cleric, spirit shepherd) have no Epic Fight melee identity.
   - The proposal is two new classes, defined below: **staff** (melee-capable caster, the spear-like reach of the staff with sigil hits) and **bow** (Bladework bow extended).
   - Heals are flagged in C9.

Proposed new classes (each with exactly one rule):

| new class | rule (L3/L4 resource) | used by |
|---|---|---|
| **scythe** (kind greatsword-like reach 4.4, wide arcs) | souls 0–10 from kills/hits nearby; 5 souls → reap L4 | soul_reaper, 혼돈의 낫 |
| **staff** (kind spear, reach 3.6 + 1 short bolt lane 6) | charge glyphs: each hit draws one rune 0–4 on the ground; 4 → circle erupts L4 | mage, elementalist, archmage, judgment staff, archbishop, chronomancer (variant) |
| **claws** (kind dagger, dual) | marks on foes (reuse ember seeds code without fire) | 궁기, 백호 (axe-claw hybrid: see C6) |
| **greathammer** (kind mace) | momentum 0–5 from sprint/air/consecutive hits | 도올, crusader, judgment hammer |
| **shield-main** (main-hand shield, kind fist + guard) | 현무 기운 0–3 from parries → bash L4 | 현무의 방패, paladin (with sword) |

### C1. Warrior line → **longsword** (swordmaster/emperor) and **axe** (berserker/destroyer); T1 warrior → **sword**

Notes:
- swordmaster/sword_emperor → `longsword` class (bw has moves, no item). Rule: 2 stances. The moon theme is a recolour (new el "moon").
- berserker/destroyer → `axe`. Rule: endure. RPG 분노 *is* "hit while fighting → stronger next" = axe 받아냄. Merge: keep the bw rule, rename the HUD to 분노.
- warrior T1 → `sword` (Steel Blade moveset). Rule: momentum.

| RPG skill | BW slot / weapon | input | W/A/R | L | resource | cut / merge |
|---|---|---|---|---|---|---|
| 강베기 | sword combo 1–2 | attack | 4/1/9 ×2 (sword.c1/c2) | L1 | +✦ | mana and 8 s lockout removed; ×0.55/0.65 → ×1.0 bw |
| 돌진 베기 | sword dash attack | sprint+attack | 5/1/8 (lunge 1.9) | L2 | — | 6-block knockback dash → lunge ≤2; path-sweep hits dropped |
| 대지 강타 | sword skill (Tempest Wheel replaced, or kept as late A on hit 4) | sneak+attack ✦100 | 6/hop/13 hit, 26 total | L3 | ✦100 | knock-up 0.4 kept as `lift` |
| 월광 연참 | longsword combo upper stance (3 hits), hit 3 releases a 5-block crescent lane ×0.7 | attack | 4,4,5 / dur 10–12 | L1,L1,L2 | stance | 9-block wave → 5-block lane |
| 섬월 | longsword derived A "stance switch" as a dash cut through the target (ember graze code), X-burst delayed 6 t | late attack | 5/1/9, 14 t | L3 (switch hit) | stance count | 10-block pierce → target width + 1.5; max 3 targets → lane 2 |
| 만월 회전 | longsword skill (replaces Rising Moon) | sneak+attack ✦100 | 5 hit, 12 hit 2, 24 t | L2→L3 | ✦100 | pull-in kept as `kb −0.3` |
| 만월 연참 | T3: longsword lower stance 4th hit + 13-block wave → 6-block lane | attack | +1 hit 15 t | L2 | — | merged with 월광 연참 (same move, upgraded) |
| 월영 섬 | T3 upgrade of the switch: shadow clone repeats the cut at +8 t ×0.5 | late attack | as 섬월 | L3 | — | max 5 → lane |
| 월식 회전 | T3 upgrade of the skill (2 spins + ring) | sneak+attack | 34 t (hits 7/13/22) | L3 | ✦100 | merge with 만월 회전 |
| 월하 일섬 | **longsword L4 연무 replacement** (4 alternating stance switches → iaido) **and/or** art (sneak ×2) | auto at rule full, or sneak×2 ✦100 | 20 windup (iai_ready ≈23 t now → 14), hit 1, 12 rec | L4 | stance ×4 | 16.5-block sector → 6-block cone 70°; sky/moon spectacle kept; L4 camera ≤12 t |
| 혈참 회전 | axe combo (2 hits: spin, spin) | attack | 6/1/7, 7/1/8 | L2 | endure | 5% lifesteal → pass to the endure L3 hit only |
| 분노 폭주 | **cut as active.** Becomes the axe rule effect (swing armour already) + "격노" HUD | — | — | — | endure 3 | pure buff (strength/speed) dropped |
| 혈열 강타 | axe skill (Quake Cleaver re-skinned: blood cracks 3 lanes 4 blocks) | sneak+attack ✦100 | 13/1/13 | L3 | ✦100 | crack length 5→4; 5 lanes only at endure 3 |
| 대지 가르기 | T3 axe combo 3 hits; hit 3 lava crack 4-block lane | attack | 6,7,10 | L2 | endure | 10–14 blocks → 4–6 |
| 용린 폭주 | **cut / merge**: proc "fire shock on melee hit r2.2" → effect of endure L3 hits | — | — | — | — | buff cut |
| 낙룡 강하 | axe air attack upgrade (high slam) or derived B | falling+attack | 5/1/10 | L2 (L3 if endure ≥1) | — | hang time removed (no slow-falling) |
| 용멸 | **axe L4 쪼개기** (3 endured → slam + 3 cracks 6 blocks + jaw close) and art | auto / sneak×2 | 14/1 + 2 echoes/14 | L4 | endure 3 | 16-block cracks → 6; skillLock 20 t → windup 14 |

### C2. Archer line → **bow** (sniper/hawkeye, T1 archer) and **spear** (hunter) / **greatsword** (beastlord)

Notes:
- The bow is the weakest fit. Bladework bow = no melee, `noStance`. In Epic Fight, bows have only draw/release.
- Proposal: make the bow keep vanilla charge-and-release + Bladework stagger/✦, and move skills to "sneak + full draw" (like Arrow Storm) and dodge-counter shots. Each needs a draw ≥ 10 t (`itemReleaseUse`).
- All MagicSpells-port shapes are replaced; only the theme is kept.

| RPG skill | BW slot | input | W/A/R | L | resource | cut / merge |
|---|---|---|---|---|---|---|
| 관통 사격 | bow: full-draw shot pierces 2 (passive of a full draw) | release ≥20 t draw | draw/1/6 | L2 | +✦ | 32 → 20 block pierce |
| 화살비 | bow skill "Arrow Storm" variant: 3 waves at the impact point r3 | sneak + full draw, 60 ✦ | 20/3 waves ×9 t | L2 | ✦60 | look-point 32 → impact of the arrow |
| 후방 도약 사격 | bow dodge counter: backstep dodge + 3-arrow fan within 6 t | dodge(back) → release | 3/1/8 | L2 | — | i-frames from the dodge (not 0.8 s) |
| 혹한의 연격 | bow (frost el): just-dodge counter shot scatters ice shards 5 blocks | dodge → release | 3/1/8 | L2 | — | MagicSpells data dropped |
| 혹한의 폭풍 | bow skill (frost): arrow becomes an ice storm r3 for 2 s | sneak + full draw ✦100 | — | L3 | ✦100 | shadow-step teleport cut |
| 빙결 질주 | **cut** (6 repeated dashes) → becomes the bow's dodge (leaves ice ellipse, slows) | jump×2 | dodge | — | — | flag: movement spam |
| 그림자 다섯 갈래 | bow full-draw 5-way at T3 (hawkeye) | release | — | L2 | — | — |
| 암흑 강림 | bow art (sneak×2 ✦100): dark orb at the impact point, pull r4, explode L4 | sneak×2 | 20/…/ | L4 | ✦100 | drain cut, radius ↓ |
| 그림자 나선 | **cut** (silence has no BW meaning) or a hawkeye passive "full-draw hits silence 1 s = cannot start attack" | — | — | — | — | silence → `MOB_HIT_LOCK` |
| 영혼 수확 돌격 | spear dash attack (2 charges = dash + derived A dash) | sprint+attack | 5/1/10 | L2 | distance | ellipse drain cut |
| 영혼 낙인 | spear L4 pierce re-skinned "brand": lift + 6 rapid soul hits | auto at distance 4 | 16 t | L4 | distance | 20 hits → 6 |
| 영혼의 소용돌이 | spear skill (Skewer Rush → whirl) | sneak+attack ✦100 | 24 t | L3 | ✦100 | repeated sweeps → 2 |
| 도살 | greatsword combo hit 1 (wide spin) | attack | 8/1/8 | L1 | beat | — |
| 살점 폭발 | greatsword derived B (shove + weaken burst r3) | pull back+attack | 6/1/10 | L2 | — | silence cut |
| 학살 | greatsword L4 (beat 5) "grab + flurry": reuse the execution flurry on a non-stunned grabbed foe 20 t | auto beat 5 | 6 + 5×3 + 10 | L4 | beat 5 | "dozens of hits" → 5 |

### C3. Mage line → **staff** (new) and **storm spear** (stormcaller/stormlord = spear kind + storm el)

Flag: Epic Fight style has no hotbar casting. The staff only works if spells are attached to swings: each combo hit = staff strike + a short bolt lane (≤6) or a ground rune.
- Meteors, sky circles and look-point fields at 22–32 blocks don't fit. They are capped to the impact of a lane or to around the wielder.

| RPG skill | BW slot | input | W/A/R | L | resource | cut / merge |
|---|---|---|---|---|---|---|
| 마력탄 | staff combo (3): strike + bolt lane 6, hit 3 bursts r2 | attack | 5/1/8 ×3 | L1,L1,L2 | runes | 26 → 6 range; no lockout |
| 비전 폭발 | staff derived A: ground slam rune burst r3 (delay 8 t) | late attack | 8/1+8/10 | L2 | rune +1 | — |
| 순간이동 | staff dodge variant (blink 4 instead of roll, same i-frames) | jump×2 | dodge | — | — | 8 → 4 blocks; safety via BW 1.8 move-safety function |
| 원소 연탄 | staff (ember/frost el) combo: fire hit ignites, ice hit slows, hit 3 double bolt | attack | as 마력탄 | L1/L2 | runes | merged with 마력탄 |
| 원소 폭발진 | staff skill: rune ring around self, pillars r4 | sneak+attack ✦100 | 14/1/12 | L3 | ✦100 | look-point → self |
| 화염 운석 | staff L4 (4 runes): meteor onto the current target (soft lock-on, ≤5 blocks) | auto at 4 runes | 16 + 12 fall /1/10 | L4 | runes 4 | sky seal kept as visual; camera ≤12 t |
| 성좌 탄막 | T3 staff combo 4th hit: 3 floating circles fire | attack | — | L2 | — | — |
| 삼위 마법진 | T3 staff skill upgrade (3 beams in a line ahead, ≤6) | sneak+attack | 14/5/5/10 | L3 | ✦100 | — |
| 시간 결계 | **flag**: 72 t field freeze. Convert to derived B "slowing rune" (slowness 2 s r3) | pull back+attack | 6/1/10 | L1 | — | freeze → BW stun respects 1.7 table |
| 천체 붕괴 | staff art (sneak×2 ✦100) | sneak×2 | 22 + 10 meteors… → cap 40 t, main hit r5 | L4 | ✦100 | 14 meteors / r7 → 6 meteors / r5 |
| 뇌창 | storm-spear combo (spear 4 hits, thrusts throw a lightning lane 5.4) | attack | spear.c1–c4 | L1–L2 | distance | merge with BW spear + storm el sparks |
| 뇌전 결계 | storm-spear skill: planted spear field r3, 3 strikes | sneak+attack ✦100 | 12/3×8/10 | L3 | ✦100 | 4 s → 1.5 s |
| 연쇄 번개 | storm el passive: distance-hit L3 chains to 2 foes (= Storm Blade spark) | — | — | L3 | — | 6 → 2 jumps |
| 천뢰창 | T3 spear combo 4th = 5-way lightning | attack | — | L2 | — | — |
| 폭풍 영역 | **cut** (5 wandering autonomous seals) or merged into 뇌전 결계 upgrade | — | — | — | — | autonomous AoE has no animated move |
| 뇌신포 | **storm spear L4 pierce** (distance 4 → 22-block beam capped to 6) | auto | 14 charge → 8 (BW pierce 16 t) | L4 | distance | beam visual can extend; hit ≤6 |
| 만뢰 | storm spear art (sneak×2) | sneak×2 | ≤40 t; final bolt r5 | L4 | ✦100 | rain ×0.3 drops |

### C4. Cleric line → **mace** (cleric T1, crusader → greathammer), **shield-main + sword** (paladin), **staff** (priest/archbishop)

| RPG skill | BW slot | input | W/A/R | L | resource | cut / merge |
|---|---|---|---|---|---|---|
| 치유의 빛 | **flag (heal)**: mace art "치유" r6 party heal on cast + regen, or move to a consumable | sneak×2 ✦100 | 12/—/12 | — | ✦100 | no hit; heal formula from INT/VIT must be re-based |
| 신성 강타 | mace skill (Meteor Drop → light beam): stun 1.5 s = BW stagger +55 | sneak+attack ✦100 | 13/1/13 | L3 | ✦100 | — |
| 수호의 빛 | **flag (buff)**: party Resistance/Absorption. → mace parry reward (successful parry grants nearby allies absorption) | parry | — | — | — | active cut |
| 부채 바람 | staff (wind el) combo hit 3: whirlwind r3 | attack | — | L2 | — | MagicSpells dropped |
| 풍신 결계 | staff skill (push barrier r4, 1 s) | sneak+attack | 8/3×6/10 | L2 | ✦100 | 60 s cd gone |
| 오방 표식 | staff L4 (runes 4 = 5 marks around the target burst) | auto | — | L4 | runes | — |
| 수류 법진 | **flag (heal)**: archbishop art (water circle heal 3 pulses, ally-only) | sneak×2 | — | — | ✦100 | — |
| 해일 법진 | staff (tide el) L4: geyser on the target, lift, small ally heal | auto | 26 → 12 delay | L4 | runes | r7 → r4 |
| 와류 | staff (tide) skill: vortex r4 pull | sneak+attack | 4/5×6/8 | L2 | ✦100 | — |
| 총칼 사격 | **cut** (gunblade shots, bind, ring dash from 「데런」 data) → paladin = sword + off-hand shield; becomes the shield bash with fire | sneak+attack 40 ✦ | 14 t (SHIELD_BASH) | L2 | ✦40 | MagicSpells theme removed |
| 악마 사냥 | **cut** (no description beyond "데런의 기술") → paladin sword skill re-skinned holy | sneak+attack ✦100 | sword.skill | L3 | ✦100 | — |
| 검풍 돌진 | paladin sword dash attack (dash-cut → launcher) + air followup | sprint+attack | 5/1/9 | L2 | — | 3 dash-cuts → 1 |
| 화염 선회 | greathammer combo hit 2 (spin r3.6, burn) | attack | 7/1/9 | L2 | momentum | — |
| 작열 질주 | greathammer dash attack (22-knockback leap → lunge 2.5) | sprint+attack | 7/1/10 | L2 | momentum +2 | distance cut |
| 업화 강림 | greathammer L4 (momentum 5 leap slam r4, burn) | auto | 13/1/13 | L4 | momentum | r5 → r4 |

### C5. Hidden jobs

| RPG skill | BW slot | input | W/A/R | L | resource | cut / merge |
|---|---|---|---|---|---|---|
| 사신의 낫질 | **scythe** combo 3 (wide arc, reverse, spin pull) | attack | 6/1/8, 6/1/8, 8/1/10 | L1,L1,L2 | souls | — |
| 영혼 사슬 | scythe derived B: hook-pull 1 foe ≤6 (chain), brand | pull back+attack | 6/1/10 | L2 | brand = +1 soul on that foe | 4 targets 14 → 1 target 6; root 2 s → BW stun table |
| 망령 행진 | scythe dodge counter: pass through the dodged attacker (graze) | dodge→attack | 3/1/8 | L3 | souls 3 → +1 pass | 3–6 teleports → 1 |
| 영혼 수확 | **scythe L4** at 5 souls (and art at ✦100); execute ≤15% non-boss → execution camera | auto / sneak×2 | 14/1/14 | L4 | souls 5 | 12 victims → cone 4.6 |
| 초침 베기 | **saber** (chrono el) combo: flow rule = 시간 조각 | attack | saber.c1–c3 | L1–L2 | flow | — |
| 정지 구슬 | saber skill: clock burst r3, stun 40 t; delayed 40% = BW "stunned foe takes …" | sneak+attack ✦100 | 5/1/14 | L3 | ✦100 | freeze → stun (respects 1.7 boss table) |
| 되감기 | saber derived B: step back to the position of 20 t ago + afterimage cut | pull back+attack | 2/1/10 | L2 | flow ≥3 → heal 8% | 2 s rewind → 1 s, safety check |
| 시간 붕괴 | **saber L4** (flow 10) clock field r4, 12 ticks of bells cut to 4 | auto | 14 t | L4 | flow 10 | r? → 4 |
| (passive) auto-rewind | **cut or keep as a hidden-job passive** — conflicts with BW death/stun flow | — | — | — | — | flag |
| 심연 베기 | **greatsword** (abyss el) combo; tentacle hit 3 lift | attack | gs.c1, c2 + new c3 | L1–L2 | beat | — |
| 끌어당기는 손 | greatsword derived B: tentacle pull 4 blocks | pull back+attack | 8/1/10 | L2 | — | 6 tentacles → 3 |
| 공허 돌진 | greatsword dodge counter (portal behind attacker) | dodge→attack | 4/1/10 | L3 | — | 12-block teleport → attacker only |
| 심연화 | greatsword art (sneak×2): 7 s armour (no flinch) + lifesteal, ends in a black hole L4 | sneak×2 | cast 12 t, end burst 14 t | L4 at end | ✦100 + 침식 | +35% skills / strength cut; 침식 = beat counterpart? → keep 침식 as gauge gain modifier only |
| 혼령 지휘 | **flag**: summoner. Map to **fist** with spirit-wolf follow-up hits (each jab sends the wolf for ×0.3) | attack | fist.c1–c3 | L1–L2 | air count | DEX scaling dropped |
| 까마귀 떼 | fist derived B: crow fan 5 blocks, blind (= cannot attack 20 t) | pull back+attack | 5/1/10 | L1 | — | 14 → 5 |
| 수호 사슴 | **flag (heal)**: fist skill = deer charge 5 blocks + party heal 10% | sneak+attack ✦100 | 6/1/12 | L3 | ✦100 | — |
| 백귀 행렬 | fist art (sneak×2) | sneak×2 | 40 t, lanes 8 | L4 | ✦100 | 24 beasts × 24 blocks → 8 blocks |
| (passive) spirit wolf | keep as a cosmetic + light hit tied to combo, not a timer | — | — | — | — | timed bite cut |

### C6. Divine weapons

**청룡의 창 (rpg:cheongryong_sword) → BW `azure`.** This is a direct twin; Bladework already has the Azure Dragon Spear.

| RPG skill | BW slot | input | W/A/R | L | resource | notes |
|---|---|---|---|---|---|---|
| 유수 | azure combo hit 1 (tide.c1 low sweep + water curve) | attack | 4/1/9 | L1 | distance | — |
| 와선창 | azure derived A (late after a thrust: spin-sweep → lightning thrust) | late attack | 5,9/…/8 | L2/L3 | — | 6 phases → 2 |
| 청룡 강림 | = BW art Azure Dragon (sneak×2, 118 t) | sneak×2 | existing | L4 | ✦100 | merge; RPG version (8.5 s, sky dragon, binding) dropped in favour of BW model |
| 천룡추 | = BW skill Coiling Tide (`coil.js`) or azure L4 pierce re-skin | sneak+attack | 190 t (already > 12 t camera — flag) | L4 | ✦100 | merge |

**백호의 도끼 (rpg:baekho_axe) → `axe` kind + claw el** (BW `tiger.js` claw already exists).

| RPG skill | BW slot | input | W/A/R | L | resource | notes |
|---|---|---|---|---|---|---|
| 할퀴기 | axe combo (X claw, pounce claw); BW tiger claw marks on hit 2 | attack | 6/1/7, 7/1/8 | L2 | endure | — |
| 질풍조 | axe dash attack + claw lane 4 | sprint+attack | 7/1/9 | L2 | — | rapid claws → 2 hits |
| 습격 | axe dodge counter (behind the attacker) | dodge→attack | 4/1/10 | L3 | — | teleport to every foe → attacker only |
| 천붕 | axe L4 (endure 3) or art: lift r4, paw, falling axe slam | auto / sneak×2 | 30 t | L4 | — | lifting players/mobs high → lift 0.55 |

**주작의 활 (rpg:jujak_bow) → bow + ember el.** NAME CONFLICT: BW "주작" is the ember dagger. See X10.

| RPG skill | BW slot | input | notes |
|---|---|---|---|
| 화시 | bow: chained full draws (hit → next draw adds 3-arrow fan → third full draw = big arrow). The timing gauge ×0.4/1/1.5 maps to draw time | release | aim mode (ghost body, real body in sky) **cut** — conflicts with BW camera/state |
| 연사 | bow skill (sneak + full draw ✦60): 6 phantom bows, 1 volley | sneak + draw | 3 volleys → 1 |
| 비상 | bow dodge counter (backstep hover 6 t + fire rain r3) | dodge→release | hover → no slow-fall |
| 홍련군무 | bow art (sneak×2 ✦100): 6 homing arrows ≤10 | sneak×2 | possession/flight cut |

**현무의 방패 (rpg:hyeonmu_shield) → shield-main.** It duplicates BW guard/parry. See X5.

| RPG skill / passive | BW slot | notes |
|---|---|---|
| 등껍질 −20% front | keep as a class passive | — |
| parry window 6 t / guard 50% / whiff lock 16 t | **replace with BW guard** (PARRY_WINDOW 5 + shield +3, PARRY_SPAM 12, guard 80%) | single implementation; 현무 기운 = gauge-like stack from BW `applyVerdict` |
| 귀갑타 | shield-main combo (push, tail swing, slam lift); +15%/stack | — |
| 사신독굴 | derived B (snake guard 20 t: deflect projectiles) | 2.5 s orbit + burrow to 5 foes → 1 s orbit |
| 붕지 | skill (sneak+attack ✦100): ground eruption lane 6, wall 2 s | 20 blocks → 6 |
| 천수진 | art (sneak×2): dome 3 s r4 (ally-protect) | 5 s / poison rain cut; **must use double-jump dodge** |

**흑룡의 검 (rpg:heukryong_sword) → `saber`** (flow ≈ 용맥 chaining).

| RPG skill | BW slot | notes |
|---|---|---|
| 용조 연참 | saber combo (each hit a lunge 1.4), hit 4 dragon bite L3 | big dashes capped by the 1.8 move-safety function |
| 흑룡 비행 | **cut** (4 s steerable flight) → saber dash attack rides the dragon 1 lunge | flag: flight |
| 천쇄 | **cut** (ODM grapple, 5 anchors) → air attack variant | flag: free-movement system unrelated to Epic Fight; `gear_*` animations orphaned |
| 결계 「용린옥」 | saber art (sneak×2): dome r6 for 5 s: flow decays slower, air jump | radius 14–18, 120 s → art |
| 용맥 passive | = saber flow (merge) | — |

### C7. Fiends

| RPG skill | BW slot | weapon | notes |
|---|---|---|---|
| 혼돈 낫 회전 돌진 | scythe dash attack (orbit cut + dash) | scythe | re-press follow-ups → late press |
| 쇄박 | scythe derived B (chain bind 1 foe ≤6) | scythe | 24 → 6 |
| 사신 강하 | scythe air attack (plunge spin) L3 / art | scythe | — |
| 쌍조 연참 | **claws** combo 4, marks | claws | — |
| 흑익 활공 | **cut** (3 s glide) → air attack dive | claws | flag: glide |
| 표식 도약 | claws derived A (to the marked foe behind = ember graze) | claws | 4 hops → 1 |
| 흉익 강림 | claws L4 (marks 5) dive on all marked ≤5 | claws | hover + click barrage cut |
| 분쇄 | **greathammer** combo 3 (air = falling slam) | greathammer | momentum = rule |
| 멈추지 않는 돌진 | greathammer dash attack (charge 1 s, uppercut on late press) | greathammer | steerable 1.5 s → straight 1 s |
| 망치 투척 | greathammer derived B (throw 7, returns; late = pull to it) | greathammer | = BW axe planned "도끼 던지기" |
| 폭주 | greathammer art (8 s quake-on-landing stance) | greathammer | — |
| 탐식 | **fist** (maw) combo 3, hit 3 pull | fist | hunger passive → **cut** (punishing timer) or keep as the rule |
| 집어삼키기 | fist derived B (maw lane 5, pull self to the foe) | fist | 9 → 5 |
| 탐식 도약 | fist air attack (leap to the target ≤5, reset on landing on a foe) | fist | cooldown reset → combo continues |
| 현신 | fist art (mash-to-chew 3 s = flurry on a grabbed foe) | fist | reuses the BW flurry |

### C8. Rex masterpieces (attach to the nearest BW class; ① combo / ② skill / ③ art)

| weapon | BW class | ① → combo | ② → skill (sneak+attack ✦100) | ③ → art (sneak×2 ✦100) | cut |
|---|---|---|---|---|---|
| 발뭉 | greatsword (blood/gold el) | blood crescent hits, 1% heal on L3 hits | 용살 일격 leap slam | 피의 계약 → **cut as an active**; becomes "pay 12% HP to fill ✦ to 100" (one-time) | Strength/Resistance buff |
| 바다의 창 | tide | spear combo + jet lane 5.4 | 조류 돌진 = Tidal Surge (merge) | 바다뱀의 노래 = Dragon Tide (merge) | Regen II / dolphin's grace / conduit power buff |
| 악몽 | saber (nightmare el) | echo cut +6 t ×0.5 | 공포의 그림자 pull r4, fear = cannot-attack lock | 악몽의 문 → dodge counter behind the foe (not an art) | darkness/blind |
| 심판의 지팡이 | staff | star bolt lane 6 | 성스러운 사슬 bind 2 | 별의 심판 art r5 | — |
| 레비아탄 | dagger (poison el; seeds = poison stacks) | twin fangs | 바다뱀 물기 = graze + poison | 레비아탄 강림 art | — |
| 심판의 망치 | greathammer / mace | ground split | 성광 진동 (ally regen → cut) | 최후의 심판 art (5 bolts) | Strength II; "masterpieces owned" scaling |
| 얼음의 창 | spear + frost el | ice needle lane | 서리 폭발 root r4 → freeze (BW frost "chill → freeze") | 얼음 감옥 art (stun 3 s → boss table) | — |

### C9. Skills that don't fit Epic Fight style

1. **Heals and party buffs.** These are 치유의 빛, 수호의 빛, 수류 법진, 해일 법진's ally heal, 수호 사슴, 성광 진동's ally regen, 분노 폭주, 용린 폭주, 피의 계약 and 바다뱀의 노래 buffs.
   - Epic Fight has no support kit.
   - Options:
     - Arts with no damage (wasting ✦).
     - Parry/kill rewards.
     - Potions and artifacts.
   - Recommendation: move party heals into consumables plus an L4 side-effect; cut the pure stat buffs.
2. **Look-point / long-range casts** (22–32 blocks). These are 화살비, 원소 폭발진, 화염 운석, 삼위, 뇌전 결계, 해일 법진 and 쇄박 (24).
   - Bladework hits are relative to the body, with soft lock-on at 3.5 blocks.
   - They must be anchored to the self, the target, or a lane of 7 blocks or less.
3. **Free flight, steering, grapple, hover and aim modes.** These are 흑룡 비행, 천쇄 (ODM), 흑익 활공, 흉익 강림, 비상, 홍련군무, Jujak stage-3 ghost aim, 멈추지 않는 돌진 steering and 빙결 질주 6× dash.
   - They break the BW 1.8 move-safety rule, the 12-tick camera limit, and the state machine (`busyUntil`, dodge cancel).
   - Cut, or reduce to one lunge.
4. **Multi-teleport skills.** These are 망령 행진, 습격, 표식 도약 ×4 and 공허 돌진 at 12 blocks. Allow at most one pass-through (ember graze precedent).
5. **Autonomous timed AoE / summons.** These are 폭풍 영역, the spirit wolf passive, 백귀 행렬, 시간 결계 at 72 t, and 심연화 7–12 s. They have no animated move; keep them only as arts with caps.
6. **Control effects without a BW equivalent.** These are silence, fear, blind, slowness IV/V and root.
   - Map them to BW: stun (with boss conversion to stagger +40), `MOB_HIT_LOCK` (cannot start an attack), or slowness 255 hit-stop.
   - Drop the rest.
7. **MagicSpells-port skills** (18 of them: sniper, hawkeye, hunter, beastlord, priest, paladin).
   - Their shapes are opaque data in `msdata.js`, ported from third-party Java MagicSpells configs (names 데런/총칼, 네일링, 쉐도어, 바이던트, 도살자, 도사, plus unused 발뭉/응룡/섀도우 sets).
   - They can't be reasoned about as moves. Rebuild from the description only.
   - **Provenance flag:** the source content may not be licensed for redistribution.
8. **The Hyeonmu shield's own guard/parry, and the chronomancer auto-rewind.** These are a second defence system; merge them into the BW `defense.js` (X5).
9. **Execute <15% HP (영혼 수확).** This must route through the BW execution/stagger rules, otherwise it trivialises the stun → execution loop.
10. **Cooldown-reset tricks** (탐식 도약 landing reset; re-press chains). Without cooldowns these become ordinary combo branches.

### C10. Conflicts between the two systems (must resolve before the overhaul)

| # | conflict | where | resolution |
|---|---|---|---|
| X1 | **Damage pipeline double-processing.** BW cancels vanilla melee in `beforeEvents.entityHurt` and deals timed hits via `applyDamage(…, {cause: entityAttack, damagingEntity: player})`. RPG `combat.js afterEvents.entityHurt` treats any player `entityAttack` as a normal attack and adds `damage·(dealMul·crit − 1)` straight to HP (STR, enhance, rank, crit). Also `artifact.onHit`, `rex.js` on-hit passives, `drops.js`, `mobs.js`, `dmgfx.js` and `bosses.js` all listen. | combat.js:116, attack.js:31 | One owner of the damage formula. Either BW applies `dealMul` itself and marks `skillHit` (exported `M.skillHit` / `combat.skillHit`) so RPG skips it, or RPG drops its bonus path and BW reads RPG stats. Keep artifact and rex procs as post-hit hooks called once. |
| X2 | **Player hurt handling ×3.** RPG rewrites HP after the fact (defence, incoming ×1.1, `finish()`); BW `beforeEvents` cancels for guard/parry/dodge, then `system.run` applies the verdict; Hyeonmu adds `healBack` on top; abyss adds extra damage; chronomancer teleports. | combat.js, defense.js (BW), hyeonmu.js:183, hidden_jobs.js:151/246 | Order: BW verdict (cancel), then RPG defence on what lands. Delete the Hyeonmu/abyss HP hacks or move them into BW `applyVerdict`. |
| X3 | **Number scale.** RPG items are 20–700 ATK, player HP 100–7500, custom mob HP scaled likewise. BW weapons are 4–10 `dmg` × move mult 0.6–6, and stagger is computed as a share of health. | item_atk.js, generated_weapons.js | Make BW `dmg` = RPG `ITEM_ATK` (or a scale factor). Re-tune stagger, `MOB_HIT_LOCK` and boss tables against RPG HP. Re-run the BW 20 s dummy sim at RPG scale. |
| X4 | **Inputs.** RPG ③ = sneak + jump vs BW guard = hold sneak (jumping while guarding fires ③). RPG ④ = double sneak vs BW art (azure/ember) and dodge setting 2. RPG dash = second jump in the air vs BW dodge = double-tap jump within 8 t (one press triggers both). RPG ①/② = `itemUse` vs BW spear far-attack/`lightKick` on `itemUse`. | skills.js:463–480, dash.js, defense.js:77, main.js:100–146 | Remove the RPG key system and dash entirely (dash → BW dodge). Keep `itemUse` only for the codex/menu. |
| X5 | **Two guard/parry implementations.** Hyeonmu (6 t window, Resistance III during it, whiff lock 16) vs BW (5 t + shield 3, `PARRY_SPAM`, `GUARD_RESIST`). Both run on the same hit. | hyeonmu.js, BW defense.js | Hyeonmu becomes a BW class; delete its handler. |
| X6 | **Action bar.** RPG `notify()` writes every message to the action bar (skill names, mana errors, rage/soul lines); BW `drawHud` rewrites the action bar every 2 ticks (✦, seeds, combo). They overwrite each other. | player.js notify, BW hud.js | Route RPG notices through `title`/JSON-UI (already used for HUD data), or give BW a JSON-UI slot. Delete the per-job resource lines (rage/soul/bond/shield) in favour of the BW rule HUD. |
| X7 | **Mana HUD and cooldown UI** (RPG HUD skill box `currentSkillInfo`, menu skill pages, `mpCost`, mana potions) become meaningless once skills are gauge-based. | skills.js, menu.js, hud.js, potions.js | Replace with a ✦ gauge + rule meter. Repurpose MP potions as "✦ +50" or remove them. `maxMp`/regen can be deleted. |
| X8 | **RP overrides.** Both packs ship `rp/entity/player.entity.json` (RPG: 193 animations + per-item 3D weapon controllers `rpgw_ctrl_*`; BW: 73 animations, `bw_fp_body`, `animation.bw.*` ~391 clips) and both ship `rp/ui/hud_screen.json`. Only one wins in the pack stack. | rp/entity, rp/ui | Merge by hand into one player client entity and one hud_screen. Decide whether the RPG 3D held-weapon pose controllers stay (they will fight BW stance/idle clips). |
| X9 | **Animation channel.** RPG `playAnimation("animation.rpg.*")` per skill plus `w3dSwing` on every `entityHitEntity`; BW plays `animation.bw.*` move clips and stance/living clips (`living.js`). Simultaneous calls cancel each other. | skills.js anim, main.js:427, BW living.js | Remove `w3dSwing` and the RPG skill animations for converted weapons. |
| X10 | **Name/theme collision.** BW "주작" = Ember Dagger (`jujak.js`, Vermilion Bird art) vs RPG 주작의 활 (bow). BW Azure Dragon Spear vs RPG 청룡의 창. BW `tiger.js` (White Tiger claw) vs RPG 백호의 도끼. Both have `jujak.js`, `elements.js`, `mobs.js`, `defense.js`, `hud.js`, `main.js` file names (different namespaces, but merge friction). | — | Decide canonical versions: BW azure = 청룡 weapon; RPG jujak bow → rename or move the 주작 identity to the bow and rename the BW dagger. |
| X11 | **Global state hacks.** `skillLock` (RPG) and BW `busyUntil`/`stunUntil`/`hitLockUntil` both gate actions. RPG `combo` maps in each skill module duplicate BW `combo`/`COMBO_WINDOW`. | skill_lock.js, BW state.js | Single state (BW). |
| X12 | **Mob AI.** BW intercepts vanilla humanoid melee into wind-ups (`interceptMobHit`) and adds hit-lock/stagger; RPG `mobs.js`/`bosses.js` have their own telegraphs, cast bars, phases and stagger for `rpg:*` mobs. | BW mobs.js, RPG mobs.js/bosses.js | Exclude `rpg:*` bosses from the BW interception, or port the RPG boss telegraphs to the BW `startMobMove`. Stagger from BW L3/L4 must map onto RPG boss stagger. |
| X13 | **Server-unique ownership.** RPG classes are one-per-server, and the divine/fiend/Rex weapons are bound to a single owner (`hidden_weapons.js`, `rex.js`). BW gives every player the elemental weapons on join (`giveElemental`). | classlock.js, BW main.js | Turn off BW `giveElemental` in the RPG build; elemental weapons become RPG items under RPG ownership. |
| X14 | **Event budget.** RPG polls every tick for jump/sneak (`skillJumpTick`) and dash, plus several `runInterval`s; BW runs a 1-tick loop over all players. | main.js (both) | Merge into one tick loop. |
| X15 | **Camera.** The RPG 천룡추 option sets a 3rd-person camera (`crCam3p`), and Jujak aim moves the real body to the sky. BW cameras: execution 38 t, L4 ≤12 t, orbit presets. `coil.js` (190 t) is already over the 12 t rule. | skill_opts.js, BW cinema/feel/coil | Only BW cameras survive; audit coil. |
| X16 | **Fall/teleport safety.** Many RPG moves `teleport` or `applyKnockback` with no path checks (blink 8, wraith, void dash, rewind). BW requires every forced move to go through one safety function (1.8). | — | Every converted mobility move uses the BW mover. |

### C11. Suggested order
1. Resolve X1, X3, X4, X6 and X8 (shared plumbing) before converting any skill.
2. Convert the lines that already have a Bladework twin:
   - warrior T1 → sword
   - swordmaster/emperor → longsword
   - berserker/destroyer → axe
   - 청룡 → azure
   - stormcaller/stormlord → spear + storm
   - crusader → greathammer (mace kind)
3. Add the new classes: scythe (soul_reaper + 혼돈), shield-main (현무 + paladin), claws (궁기), greathammer (도올), fist variants (도철, shepherd).
4. Last, and as a design decision for the user: archer → bow and mage/priest/archbishop → staff, since these are the furthest from Epic Fight. Decide on heals (C9.1).
