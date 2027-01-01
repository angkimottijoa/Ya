#!/usr/bin/env python3
"""Packages Bladework together with the Arcania RPG (Line Age) add-on: dist/Bladework_Arcania_<label>.mcaddon with four packs.

Run after tools/build.py (it reads the freshly built BP/ and RP/). The Line Age packs come unmodified from arcania/orig/*.mcpack;
this script applies the phase-0 bridge of docs/arcania_overhaul.md to a copy:
  BP: patches in PATCHES (each must match exactly the stated number of times, or the build stops), files from arcania/add/bp,
      a version bump (same UUIDs, so worlds keep the pack).
  RP: one merged entity/player.entity.json and ui/hud_screen.json (the Bladework copies are left out of its pack), the 3D weapon
      models re-parented onto Bladework's forearm bone, a version bump.
"""
import io, json, math, os, re, shutil, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BW_BP, BW_RP, DIST = (os.path.join(ROOT, d) for d in ("BP", "RP", "dist"))
ORIG = os.path.join(ROOT, "arcania", "orig")
ADD = os.path.join(ROOT, "arcania", "add")
LABEL = re.search(r'^LABEL = "([^"]+)"', open(os.path.join(ROOT, "tools", "build.py"), encoding="utf-8").read(), re.M).group(1)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import joints  # noqa: E402  (elbows and knees for Arcania monsters)
_v = [int(x) for x in re.findall(r"\d+", LABEL)]
ARC_VERSION = [4, 12, 1000 * _v[0] + _v[1]]      # v6.11 -> 4.12.6011: rises with every build, or the game keeps the copy it already has

# (file, old, new, times)
PATCHES = [
    ("scripts/main.js", "§bLine Age 행동 팩 실행됨", f"§bLine Age 행동 팩 실행됨 §7— §fBladework {LABEL}", 1),
    ("scripts/mobs.js",
     "world.afterEvents.entityHitEntity.subscribe(({ damagingEntity: e }) => {\n  if (!isMob(e)) return;\n",
     "world.afterEvents.entityHitEntity.subscribe(({ damagingEntity: e }) => {\n  if (!isMob(e) || globalThis.__bwBridge) return; // Bladework: 몹 공격은 준비 · 휘두르기 동작으로 (bw_rpg_mobs)\n", 1),
    ("scripts/main.js",
     'import { world, system, ItemStack, ItemLockMode } from "@minecraft/server";\n',
     'import "./bw_bridge.js"; // Bladework 연결 (공격력 · 액션바 알림 · 스킬 입력 끔)\n'
     'import { world, system, ItemStack, ItemLockMode } from "@minecraft/server";\n', 1),
    ("scripts/main.js",
     "    dashTick(p);\n    skillJumpTick(p);\n",
     "    if (!globalThis.__bwBridge) { dashTick(p); skillJumpTick(p); } // Bladework: 대시 · ③④ 입력 대신 회피 · 고유기\n", 1),
    ("scripts/main.js",
     'function w3dSwing(p) {\n  if (p?.typeId !== "minecraft:player") return;',
     'function w3dSwing(p) {\n  if (p?.typeId !== "minecraft:player" || globalThis.__bwBridge) return; // Bladework 동작이 팔을 움직임', 1),
    ("scripts/skills.js",
     "export function castKey(p, key) {\n",
     "export function castKey(p, key) {\n  if (globalThis.__bwBridge) return false; // Bladework: 직업 · 무기 스킬은 무기 동작으로 옮겨짐 (arcania_overhaul.md 6장)\n", 1),
    ("scripts/hyeonmu.js",
     'if (source?.typeId === "minecraft:player" && itemStack?.typeId === SHIELD_ID) onPress(source);',
     'if (source?.typeId === "minecraft:player" && itemStack?.typeId === SHIELD_ID && !globalThis.__bwBridge) onPress(source);', 1),
    ("scripts/combat.js",
     "    lastHit.set(hurtEntity.id, { pid: atk.id, t: system.currentTick });\n",
     "    lastHit.set(hurtEntity.id, { pid: atk.id, t: system.currentTick });\n"
     "    try { if (hurtEntity.hasTag(\"bw_hit\")) return; } catch {} // Bladework 가 공격력 · 동작 배율 · 치명까지 넣은 최종 피해\n", 1),
    ("scripts/item_atk.js",
     'for (const k of Object.keys(ITEM_ATK)) if (k.startsWith("rpg:jt_")) ITEM_ATK[k] = r5(ITEM_ATK[k] * JOB_MUL);',
     'for (const k of Object.keys(ITEM_ATK)) if (k.startsWith("rpg:jt_")) ITEM_ATK[k] = r5(ITEM_ATK[k] * JOB_MUL);\n'
     '// Bladework 통합 (arcania_overhaul.md 7.2.2): 등급마다 하나의 ATK — 무기 사이 균형은 동작 배율이 맡음\n'
     'Object.assign(ITEM_ATK, {\n'
     '  "rpg:jt_warrior": 75, "rpg:jt_archer": 75, "rpg:jt_mage": 75, "rpg:jt_cleric": 75,\n'
     '  "rpg:jt_swordmaster": 115, "rpg:jt_berserker": 115, "rpg:jt_hunter": 115, "rpg:jt_sniper": 115,\n'
     '  "rpg:jt_elementalist": 115, "rpg:jt_stormcaller": 115, "rpg:jt_paladin": 115, "rpg:jt_priest": 115,\n'
     '  "rpg:jt_sword_emperor": 160, "rpg:jt_destroyer": 160, "rpg:jt_beastlord": 160, "rpg:jt_hawkeye": 160,\n'
     '  "rpg:jt_archmage": 160, "rpg:jt_stormlord": 160, "rpg:jt_archbishop": 160, "rpg:jt_crusader": 160,\n'
     '  "rpg:jt_soul_reaper": 180, "rpg:jt_chronomancer": 180, "rpg:jt_abyss_knight": 180, "rpg:jt_spirit_shepherd": 180,\n'
     '  "rpg:hundun_scythe": 210, "rpg:qiongqi_claws": 210, "rpg:taowu_hammer": 210, "rpg:taotie_maw": 210,\n'
     '  "rpg:baekho_axe": 240, "rpg:cheongryong_sword": 240, "rpg:hyeonmu_shield": 240, "rpg:jujak_bow": 240,\n'
     '  "rpg:heukryong_sword": 260,\n'
     '});', 1),
    # ── what bosses throw up, in our own pieces; none of them ever goes out of sight (bossfx.js) ──
    ("scripts/bosses.js", 'import { FX_SHAPES, FX_TEX } from "./fx_table.js";', 'import { FX_SHAPES, FX_TEX } from "./fx_table.js";\nimport { draw as piece } from "./bossfx.js";', 1),
    ("scripts/bosses.js", "  if (fxAlive >= (tele ? MAX_FX : MAX_FX - 35)) return null;", "  if (!tele) return piece(dim, shape, tex, at, opts);\n  if (fxAlive >= MAX_FX) return null;", 1),
    ("scripts/bosses.js", '      try { c.boss.addEffect("invisibility", 12, { showParticles: false }); } catch {}\n', "", 1),
    ("scripts/bosses.js", '      try { c.boss.addEffect("invisibility", 30, { showParticles: false }); } catch {}\n', "", 1),
    # ── boss engine v2 (add/bp/scripts/boss2.js) ──
    ("scripts/main.js", 'import "./bw_bridge.js"; // Bladework 연결 (공격력 · 액션바 알림 · 스킬 입력 끔)\n',
     'import "./bw_bridge.js"; // Bladework 연결 (공격력 · 액션바 알림 · 스킬 입력 끔)\n'
     'import "./boss2.js"; import "./boss2_defs.js"; import "./boss2_defs_02.js"; import "./boss2_defs_03.js"; import "./boss2_defs_04.js"; import "./boss2_defs_05.js"; import "./boss2_defs_06.js"; import "./boss2_defs_07.js"; import "./boss2_defs_08.js"; import "./boss2_defs_09.js"; import "./boss2_defs_10.js"; import "./boss2_defs_11.js"; import "./boss2_defs_12.js"; import "./boss2_defs_13.js"; import "./boss2_defs_14.js"; import "./boss2_defs_15.js"; import "./boss2_sky.js"; // 보스 엔진 v2: 자세 · 멈칫 · 페이즈 · 고정 연계\n', 1),
    # v2 bosses are driven by boss2's own 1-tick brain; old-table bosses stand still while groggy / flinching
    ("scripts/bosses.js", "        if (now < s.groggyUntil) continue;\n",
     "        if (globalThis.__boss2?.tick(c)) continue;\n        if (now < s.groggyUntil) continue;\n", 1),
    # phases at 60% / 30%; the ultimate comes back every 600 ticks below 30%
    ("scripts/bosses.js", "        if (!s.enraged && frac <= 0.5) { enrage(c); continue; }\n",
     "        if (!s.enraged && frac <= 0.6) { enrage(c); continue; }\n", 1),
    ("scripts/bosses.js", "        if (s.enraged && !s.ult && def.ult && frac <= 0.25) { ultimate(c); continue; }\n",
     "        if (s.enraged && def.ult && frac <= 0.3 && now >= (s.ultCd ?? 0)) { s.ultCd = now + def.ult.dur + 600; ultimate(c); continue; }\n", 1),
    # an ultimate is a red (unguardable) attack for its whole length
    ("scripts/bosses.js", "  const u = c.def.ult; c.st.ult = true;\n",
     "  const u = c.def.ult; c.st.ult = true;\n"
     "  try { c.boss.addTag(\"b2_ult\"); later(u.dur + 20, () => { try { c.boss.removeTag(\"b2_ult\"); } catch {} }); } catch {}\n", 1),
    # no cast bar: a flash and a sound announce the skill
    ("scripts/bosses.js", "  const id = (c.st.castId = (c.st.castId ?? 0) + 1);\n  if (ticks >= 14 && valid(c.boss) && !SIGIL_TIER.has(c.def.key))",
     "  const id = (c.st.castId = (c.st.castId ?? 0) + 1);\n  if (globalThis.__boss2) { try { globalThis.__boss2.tell(c, ticks, color); } catch {} name = null; }\n"
     "  if (ticks >= 14 && valid(c.boss) && !SIGIL_TIER.has(c.def.key))", 1),
    ("scripts/bosses.js", "    if (!valid(c.boss) || c.st.castId !== id) return;\n    const left = Math.max(0, ticks - t), n = 12,",
     "    if (!valid(c.boss) || c.st.castId !== id || name === null) return;\n    const left = Math.max(0, ticks - t), n = 12,", 1),
    # being hit: stance, flinch, phase hold and party sharing replace the old 15% stagger
    ("scripts/bosses.js", "  const now = system.currentTick, max = hurtEntity.getComponent(\"minecraft:health\")?.effectiveMax ?? 1000;\n",
     "  if (globalThis.__boss2) { try { globalThis.__boss2.hurt(c, damageSource, damage); } catch (e) { console.warn(`[boss2] hurt: ${e}`); } return; }\n"
     "  const now = system.currentTick, max = hurtEntity.getComponent(\"minecraft:health\")?.effectiveMax ?? 1000;\n", 1),
    # an old-table skill hit is an announced strike too (Bladework removes boss contact damage that is not)
    ("scripts/bosses.js", "  try { p.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: c.boss }); } catch { try { p.applyDamage(amount); } catch {} }\n",
     "  try { c.boss.addTag(\"b2_strike\"); if (c.boss.hasTag(\"b2_ult\")) c.boss.addTag(\"bw_red\"); } catch {}\n"
     "  try { p.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: c.boss }); } catch { try { p.applyDamage(amount); } catch {} }\n"
     "  try { c.boss.removeTag(\"b2_strike\"); c.boss.removeTag(\"bw_red\"); } catch {}\n", 1),
    ("scripts/prism_boss.js", "  try { p.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: boss }); } catch { try { p.applyDamage(amount); } catch {} }\n",
     "  try { boss.addTag(\"b2_strike\"); } catch {}\n"
     "  try { p.applyDamage(amount, { cause: EntityDamageCause.entityAttack, damagingEntity: boss }); } catch { try { p.applyDamage(amount); } catch {} }\n"
     "  try { boss.removeTag(\"b2_strike\"); } catch {}\n", 1),
    # the old-table bosses' blows: a share of the player's health by the table's own weights, whatever the level (docs/balance.md)
    ("scripts/bosses.js", "  const amount = Math.round(base * c.grade.dmg * lvMul * (c.st.enraged ? 1.2 : 1));\n",
     "  const amount = globalThis.__boss2?.old?.(c, p, base) ?? Math.round(base * c.grade.dmg * lvMul * (c.st.enraged ? 1.2 : 1));\n", 1),
    # a monster of another level than its kind's: its skill was raised for that three times over (base, grade, and once more when it lands)
    ("scripts/mobs.js", "grade: { dmg: dmgXOf(e) } };", "grade: { dmg: mobDmg(m.lv) / mobDmg(lvOf(e)) } };", 1),
    # what a boss's blow finally costs: the table's "% of max HP" for v2 moves, and never more than 45% in one hit (80% over one ultimate)
    ("scripts/combat.js", "      const want = dodged ? 0 : damage * mul",
     "      let want = dodged ? 0 : damage * mul", 1),
    ("scripts/combat.js", "      if (dodged) { try { hurtEntity.onScreenDisplay.setActionBar(\"§b§l회피!\"); } catch {} }\n",
     "      if (!dodged && !fromPlayer && damageSource.damagingEntity && globalThis.__boss2) { try { want = globalThis.__boss2.cap(damageSource.damagingEntity, hurtEntity, want, hp?.effectiveMax ?? 100); } catch {} }\n"
     "      if (dodged) { try { hurtEntity.onScreenDisplay.setActionBar(\"§b§l회피!\"); } catch {} }\n", 1),
    # ── lag: the boss helpers looked players (and Jujak decoys) up with an engine query on every call - several per boss
    #    per tick (every hit test, sound, title). Now one query per dimension per tick, filtered here by distance.
    ("scripts/bosses.js",
     'function players(dim, at, range) { try { return dim.getPlayers({ location: at, maxDistance: range }); } catch { return []; } }\n'
     'function combatants(dim, at, range) {\n'
     '  try { return [...dim.getPlayers({ location: at, maxDistance: range }), ...dim.getEntities({ type: "rpg:jj_decoy", location: at, maxDistance: range })]; }\n'
     '  catch { return []; }\n'
     '}\n',
     '// 렉: 주변 플레이어 찾기를 차원마다 틱당 한 번만 엔진에 묻고, 거리는 여기서 거름 (보스마다 · 판정마다 묻던 것)\n'
     'const NEAR = new Map();\n'
     'function nearOf(dim) {\n'
     '  let id; try { id = dim.id; } catch { return null; }\n'
     '  const t = system.currentTick; let n = NEAR.get(id);\n'
     '  if (!n || n.t !== t) { n = { t, ps: [], ds: null }; try { n.ps = dim.getPlayers(); } catch {} NEAR.set(id, n); }\n'
     '  return n;\n'
     '}\n'
     'function within(list, at, range, out = []) { for (const e of list) { try { const l = e.location; if ((l.x - at.x) ** 2 + (l.y - at.y) ** 2 + (l.z - at.z) ** 2 <= range * range) out.push(e); } catch {} } return out; }\n'
     'function players(dim, at, range) { const n = nearOf(dim); return n ? within(n.ps, at, range) : []; }\n'
     'function combatants(dim, at, range) {\n'
     '  const n = nearOf(dim); if (!n) return [];\n'
     '  if (!n.ds) { n.ds = []; try { n.ds = dim.getEntities({ type: "rpg:jj_decoy" }); } catch {} }\n'
     '  return within(n.ds, at, range, within(n.ps, at, range));\n'
     '}\n', 1),
    # ── lag: Bladework combos land a hit every few ticks; merge them into one floating number for 12 ticks (was 6)
    ("scripts/dmgfx.js", "const same = nums.find((n) => n.target === e.id && now - n.t0 < 6 && n.e.isValid);",
     "const same = nums.find((n) => n.target === e.id && now - n.t0 < 12 && n.e.isValid);   // (Bladework 연타: 12틱)", 1),
    # ── lag (v6.17, measured offline: tools/sim/load): the minimap's reading of the ground was 7 in 10 of all calls the add-on makes to the game,
    #    64 columns every tick for as long as one walks, however few walk. As many as those who are here can outrun - and next to none while the server falls behind.
    ("scripts/minimap/main.js", "const COLS_PER_TICK = 64, SCAN_MS = 2;\nlet colN = 0, scanGen = null;\nfunction stepScan() {\n    if (!scanGen) return;\n    colN = 0; const t0 = Date.now();\n",
     "let COLS_PER_TICK = 34;      // 렉: 사람 수에 맞춤 (아래 고리에서)\nconst SCAN_MS = 2;\nlet colN = 0, scanGen = null, mmLast = 0, mmGap = 50;\nfunction stepScan() {\n"
     "    const t0 = Date.now(), gap = t0 - mmLast; mmLast = t0; if (gap > 0 && gap < 1500) mmGap += (Math.min(gap, 250) - mmGap) * 0.08;\n"
     "    if (!scanGen) return;\n    if (mmGap > 60 && tick % 4 !== 0) return;   // 렉: 서버가 밀리는 동안은 지형 읽기를 4틱에 한 번만\n    colN = 0;\n", 1),
    # ...and while one walks only the chunks the map can show are read column by column; those past its edge keep their first rough reading until one stands still
    ("scripts/minimap/main.js", "    const r2 = state.scanRadius * state.scanRadius;\n    let oldest = null;\n",
     "    const r2 = state.scanRadius * state.scanRadius, near = state.scanRadius - 1;\n"
     "    const fine = !state.world && Math.hypot(state.speedX ?? 0, state.speedZ ?? 0) > 0.05 ? near * near + 1 : r2;   // 렉: 걷는 동안은 지도에 보이는 청크만 자세히\n    let oldest = null;\n", 1),
    ("scripts/minimap/main.js", "            if (!full) full = { layer, cx: tx, cz: tz };\n", "            if (!full && offset.d2 <= fine) full = { layer, cx: tx, cz: tz };\n", 1),
]
from lineage_light import LIGHT
from lineage_tick import TICK
from lineage_half import HALF, quiet, trail
from lineage_ui_js import UI
from minimap_paint import PAINT
from lineage_arts import tell
FIEF = [      # the seven new castles (fief.js) take over from the old sky islands, which stay where they are and can still be visited
    ("scripts/castle.js", 'import { lineOf } from "./classlock.js";\n', 'import { lineOf } from "./classlock.js";\nimport * as FIEF from "./fief.js";\n', 1),
    ("scripts/castle.js", 'export function onRank(p, rankTier) {', 'export function onRank(p, rankTier) {\n  return FIEF.onRank(p, rankTier);', 1),
    ("scripts/castle.js", 'export async function openGateList(p, fromCastle = null) {', 'export async function openGateList(p, fromCastle = null) {\n  return FIEF.openGateList(p, fromCastle);', 1),
    ("scripts/castle.js", 'export function goal(p) {', 'export function goal(p) {\n  return FIEF.goal(p);', 1),
    ("scripts/castle.js", 'export function preview(p, tier) {', 'export function preview(p, tier) {\n  return FIEF.preview(p, tier);', 1),
    ("scripts/castle.js", 'export function of(p) {', 'export function of(p) {\n  return FIEF.of(p);', 1),
    ("scripts/castle.js", 'export function goHome(p) {', 'export function goHome(p) {\n  return FIEF.goHome(p);', 1),
    ("scripts/castle.js", 'export async function openMenu(p) {', 'export async function openMenu(p) {\n  return FIEF.openMenu(p);', 1),
    ("scripts/castle.js", "export const tierOf = (p) => {", "export const tierOf = (p) => { return FIEF.tierOf(p);", 1),
    ("scripts/castle.js", "pos: W(k, CASTLE_SITES[k].ret) });\n  return out;", "pos: W(k, CASTLE_SITES[k].ret) });\n  out.push(...FIEF.rings());\n  return out;", 1),
    ("scripts/castle.js", "system.runInterval(step, STEP_TICKS);", "FIEF.setOld({ siteOfPlayer: (p) => { load(); return Object.keys(ST.sites).find((k) => ST.sites[k].owner === p.id) ?? null; }, rec, builtSites, goTo });\nsystem.runInterval(step, STEP_TICKS);", 1),
    ("scripts/admin_castle.js", "const C = () => globalThis.__rpgCastle;\n", 'import { openFiefAdmin } from "./admin_fief.js";\nconst C = () => globalThis.__rpgCastle;\n', 1),
    ("scripts/admin_castle.js", "globalThis.__rpgCastleAdmin = { open: openCastleAdmin,", "globalThis.__rpgCastleAdmin = { open: (p, back) => openFiefAdmin(p, back, () => openCastleAdmin(p, back)),", 1),
]
SIEGE = [      # fief_siege.js: two sides who may strike each other, and a garrison that fights only for one of them (tools/garrison.py)
    ("scripts/world_rules.js", "export const pvpSkillOn = () => !!all().pvpSkill || !!all().pvp;", "const warring = (p) => globalThis.__rpgSiege?.fights(p.id);\nexport const pvpSkillOn = () => !!all().pvpSkill || !!all().pvp;", 1),
    ("scripts/world_rules.js", "    if (src.id === target.id || !pvpSkillOn()) return false;", "    const war = globalThis.__rpgSiege?.side(src.id, target.id); if (war && src.id !== target.id) return war > 0;\n    if (src.id === target.id || !pvpSkillOn()) return false;", 1),
    ("scripts/world_rules.js", "export const pvpScan = () => pvpSkillOn() && contextOk && !!CUR;", "export const pvpScan = () => contextOk && !!CUR && (pvpSkillOn() || !!warring(CUR));", 1),
    ("scripts/mobs.js", "const MOB = Object.fromEntries(MOB_TABLE.map((m) => [m.key, m]));", "const MOB = Object.fromEntries(MOB_TABLE.map((m) => [m.key, m]));\nMOB.castle_guard = { ...MOB.cursed_armor, key: \"castle_guard\", name: \"성 수비병\", dungeon: null, elite: false }; MOB.castle_captain = { ...MOB.dark_knight, key: \"castle_captain\", name: \"수비대장\", dungeon: null, elite: true, skill: \"slam\" };", 1),
    ("scripts/mobs.js", "function setMood(e, ev) { try { e.triggerEvent(ev); } catch {} }", "function setMood(e, ev) { try { e.triggerEvent(ev !== \"rpg:angry\" && e.hasTag(\"siege_guard\") ? \"rpg:angry\" : ev); } catch {} }", 1),
    ("scripts/mobs.js", "world.afterEvents.entitySpawn.subscribe(({ entity }) => {\n  if (!isMob(entity)) return;", "globalThis.__rpgSetupMob = (e, lv) => { const m = MOB[keyOf(e)]; if (m) setupMob(e, m, { lv }); };\nworld.afterEvents.entitySpawn.subscribe(({ entity }) => {\n  if (!isMob(entity)) return;", 1),
    ("scripts/bosses.js", "if (test(p)) { hurt(c, p, base, opt); hit.push(p); }", "if (test(p) && !globalThis.__rpgSiege?.spares(c.boss, p)) { hurt(c, p, base, opt); hit.push(p); }", 1),
    ("scripts/dmgfx.js", '  if (e.typeId === "rpg:training_dummy") return; //', '  if (e.typeId === "rpg:training_dummy" || e.typeId === "rpg:castle_heart") return; //', 1),
    ("scripts/dmgfx.js", 'if (t === "minecraft:player" || t === "rpg:training_dummy" || isHelper(e)) return;', 'if (t === "minecraft:player" || t === "rpg:training_dummy" || t === "rpg:castle_heart" || isHelper(e)) return;', 1),
]
PATCHES += LIGHT + TICK + UI + PAINT + FIEF + SIEGE + HALF      # (what the add-on does itself, done with less: the dungeons; what runs every tick)


def unpack(mcpack, dest):
    with zipfile.ZipFile(mcpack) as z:
        z.extractall(dest)


def patch_bp(bp):
    for rel, old, new, times in PATCHES:
        path = os.path.join(bp, rel)
        s = open(path, encoding="utf-8").read()
        n = s.count(old)
        if n != times:
            sys.exit(f"patch failed: {rel} expected {times} match(es) of {old[:60]!r}, found {n}")
        open(path, "w", encoding="utf-8").write(s.replace(old, new))
    tell(os.path.join(bp, "scripts"))
    for d, _, files in os.walk(os.path.join(ADD, "bp")):
        for f in files:
            src = os.path.join(d, f)
            dst = os.path.join(bp, os.path.relpath(src, os.path.join(ADD, "bp")))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)


def bump(pack, kind):
    path = os.path.join(pack, "manifest.json")
    m = json.load(open(path, encoding="utf-8"))
    m["header"]["version"] = ARC_VERSION
    m["header"]["name"] = f"Arcania {LABEL} ({kind}) · Line Age V12.370"      # (the label first: long names are cut off in the pack list)
    for mod in m["modules"]:
        mod["version"] = ARC_VERSION
    for dep in m.get("dependencies", []):
        if "uuid" in dep:
            dep["version"] = ARC_VERSION
    json.dump(m, open(path, "w", encoding="utf-8"), indent=2, ensure_ascii=False)


def rpg_weapon_ids():
    src = open(os.path.join(BW_BP, "scripts", "rpg.js"), encoding="utf-8").read()
    body = src[src.index("export const RPG_WEAPONS"):]
    body = body[:body.index("};")]
    return re.findall(r'"(rpg:[a-z0-9_]+)"', body)


def merge_player(arc_rp):
    """Bladework's player client entity (its body, forearms and clips) + Line Age's 3D weapon models and other additions."""
    bw = json.load(open(os.path.join(BW_RP, "entity", "player.entity.json"), encoding="utf-8"))
    arc_path = os.path.join(arc_rp, "entity", "player.entity.json")
    arc = json.load(open(arc_path, encoding="utf-8"))
    d, a = bw["minecraft:client_entity"]["description"], arc["minecraft:client_entity"]["description"]
    for k in ("textures", "geometry"):
        for name, v in a[k].items():
            if name.startswith("rpg_w3d"):
                d[k][name] = v
    for rc in a["render_controllers"]:
        key = next(iter(rc)) if isinstance(rc, dict) else rc
        if key.startswith("controller.render.rpg_w3d"):
            d["render_controllers"].append(rc)
    # Line Age animations other than its own 3D-weapon stance/swing controllers (rpgw_*), which fight Bladework's poses
    for name, v in a["animations"].items():
        if name not in d["animations"] and not name.startswith("rpgw_"):
            d["animations"][name] = v
    for x in a["scripts"]["animate"]:
        name = next(iter(x)) if isinstance(x, dict) else x
        if name not in [next(iter(y)) if isinstance(y, dict) else y for y in d["scripts"]["animate"]] and not name.startswith("rpgw_"):
            d["scripts"]["animate"].append(x)
    # holding an Arcania weapon shows Bladework's body (forearm bones), like a Bladework weapon
    pre = d["scripts"]["pre_animation"]
    i = next(i for i, s in enumerate(pre) if s.startswith("variable.bw_plain = "))
    ids = ", ".join(f"'{x}'" for x in rpg_weapon_ids())
    pre[i] = pre[i].replace(");", f", {ids});", 1)
    assert pre[i].count("'rpg:") == len(rpg_weapon_ids()), pre[i]
    json.dump(bw, open(arc_path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def merge_hud(arc_rp):
    bw = json.load(open(os.path.join(BW_RP, "ui", "hud_screen.json"), encoding="utf-8"))
    path = os.path.join(arc_rp, "ui", "hud_screen.json")
    arc = json.load(open(path, encoding="utf-8"))
    for k, v in bw.items():
        if k in ("namespace", "hud_title_text", "root_panel"):
            continue
        assert k not in arc, k
        arc[k] = v
    arc["root_panel"]["modifications"] += bw["root_panel"]["modifications"]
    # Bladework sends data titles (bwfx: focus lines, bwst: stun veil): never show them as titles
    n = 0
    for m in arc["hud_title_text"]["modifications"]:
        b = m.get("value", {})
        if b.get("binding_type") == "view" and b.get("target_property_name") == "#visible":
            b["source_property_name"] = ("(((#rpg_title_raw - 'quest:') = #rpg_title_raw) and ((#rpg_title_raw - 'bwfx:') = #rpg_title_raw)"
                                         " and ((#rpg_title_raw - 'bwst:') = #rpg_title_raw))")
            n += 1
    assert n == 1, n
    json.dump(arc, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def patch_w3d(arc_rp):
    """Line Age's 3D weapons hang from rightArm > rightItem. Bladework bends the elbow (rightForearm) and moves the first-person view
    with bw_fp, so the same bones are added here: the weapon then follows Bladework's arm in both views."""
    bw_geo = json.load(open(os.path.join(BW_RP, "models", "entity", "bw_player.geo.json"), encoding="utf-8"))
    bones = {b["name"]: b for b in bw_geo["minecraft:geometry"][0]["bones"]}
    fp = {k: bones["bw_fp"][k] for k in ("name", "pivot")}
    fore = {k: v for k, v in bones["rightForearm"].items() if k in ("name", "parent", "pivot")}
    n = 0
    for d, _, files in os.walk(os.path.join(arc_rp, "models")):
        for f in files:
            if not (f.startswith("rpg_w3d_") and f.endswith(".geo.json")) or f == "rpg_w3d_empty.geo.json":
                continue
            path = os.path.join(d, f)
            j = json.load(open(path, encoding="utf-8"))
            for g in j["minecraft:geometry"]:
                bl = g["bones"]
                names = [b["name"] for b in bl]
                if "rightItem" not in names or "bw_fp" in names:
                    continue
                for b in bl:
                    if b["name"] == "root": b["parent"] = "bw_fp"
                    if b["name"] == "rightItem": b["parent"] = "rightForearm"
                bl.insert(0, dict(fp))
                bl.insert(names.index("rightItem") + 1, dict(fore))
                n += 1
            json.dump(j, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return n


def zip_dir(z, src, name, skip=()):
    for d, _, files in sorted(os.walk(src)):
        for f in sorted(files):
            full = os.path.join(d, f)
            rel = os.path.relpath(full, src).replace(os.sep, "/")
            if rel in skip:
                continue
            z.write(full, f"{name}/{rel}")


OLD_KNOTS = [1, 6, 11, 16, 26, 40, 46, 54, 66, 81, 96, 100]
NEW_KNOTS = [1, 10, 18, 29, 37, 46, 54, 63, 77, 87, 100, 120]


def legacy(lv):
    """New level -> the old curve's level (levels.js)."""
    if lv >= 120:
        return 100 + (lv - 120)
    for k in range(len(NEW_KNOTS) - 1):
        a, b = NEW_KNOTS[k], NEW_KNOTS[k + 1]
        if lv <= b:
            return OLD_KNOTS[k] + (OLD_KNOTS[k + 1] - OLD_KNOTS[k]) * (lv - a) / (b - a)
    return 100


def no_boss_bar(bp):
    """The purple bar at the top of the screen (minecraft:boss) goes: each of them has its own over its head."""
    n = 0
    for f in os.listdir(os.path.join(bp, "entities")):
        q = os.path.join(bp, "entities", f)
        if '"minecraft:boss"' not in open(q, encoding="utf-8").read(): continue
        d = json.load(open(q, encoding="utf-8")); e = d["minecraft:entity"]
        for g in [e.get("components", {}), *e.get("component_groups", {}).values()]: g.pop("minecraft:boss", None)
        json.dump(d, open(q, "w", encoding="utf-8"), ensure_ascii=False); n += 1
    return n
def main():
    tmp = tempfile.mkdtemp(prefix="bw_arc_")
    try:
        bp, rp = os.path.join(tmp, "bp"), os.path.join(tmp, "rp")
        unpack(os.path.join(ORIG, "Arcania_V12.319_bp.mcpack"), bp)
        unpack(os.path.join(ORIG, "Arcania_V12.319_rp.mcpack"), rp)
        patch_bp(bp)
        import balance_mobs; hp = balance_mobs.apply(bp)      # (health and blows of monsters and bosses: tools/balance_mobs.py)
        bump(bp, "BP")
        quiet(bp); import garrison; garrison.bp(bp)            # (the knights and the hearts of the castles: tools/garrison.py)
        merge_player(rp)
        merge_hud(rp)
        import rexdot; rexdot.write(rp)             # (Rex's Masterworks, their own pictures given a body: tools/rexdot.py)
        import inkmotes; print("mob particles redrawn:", inkmotes.write(rp))      # (their skills' puffs, in our own hand: tools/inkmotes.py)
        import lineage_ui; lineage_ui.build(rp)      # (every window of theirs, laid out anew: tools/lineage_ui.py)
        geos = patch_w3d(rp)
        jt = joints.patch_rp(rp)
        import boss_hongryeon, hongryeon_fx; print("the bride in the bell:", boss_hongryeon.write(rp, bp), hongryeon_fx.write(rp, bp, BW_RP, BW_BP))      # (bosses made anew: docs/arcania/boss_redesign.md)
        import heavies, colossi, heavy_fx; print("the coffin and the mountain king:", colossi.write(rp, bp)); print("the heavy three:", heavies.write(rp, bp), heavy_fx.write(rp, bp, BW_RP, BW_BP))
        import warlords, taowu, flurry, hound, oath, pierce, lancers, wardens, bulwarks; print("the four out of doors:", warlords.write(rp, bp), taowu.write(rp, bp), flurry.write(rp, bp), hound.write(rp, bp), oath.write(rp, bp), pierce.write(rp, bp), lancers.write(rp, bp), wardens.write(rp, bp), bulwarks.write(rp, bp))
        garrison.rp(rp); trail(rp)
        import fieldmobs; print("the plain mobs, made anew:", fieldmobs.write(rp))      # (tools/fieldkit.py, field_*.py)
        import telegraph_art; print("marks on the ground:", telegraph_art.run(rp))      # (where a blow is about to fall: tools/telegraph_art.py)
        print("bars at the top taken away:", no_boss_bar(bp))
        bump(rp, "RP")
        import optimize; print("lightened:", optimize.light(rp, pictures=False))      # (lag: tools/optimize.py)
        os.makedirs(DIST, exist_ok=True)
        out = os.path.join(DIST, f"Bladework_Arcania_{LABEL}.mcaddon")
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            zip_dir(z, BW_BP, "Bladework_BP")
            zip_dir(z, BW_RP, "Bladework_RP", skip={"entity/player.entity.json", "ui/hud_screen.json"})
            zip_dir(z, bp, "LineAge_BP")
            zip_dir(z, rp, "LineAge_RP")
        if "--keep" in sys.argv:
            keep = os.path.join(ROOT, ".arcania_build")
            shutil.rmtree(keep, ignore_errors=True)
            shutil.copytree(tmp, keep)
        print("balanced: %d monsters, %d bosses" % tuple(hp))
        print("joints:", jt)
        print(f"{len(PATCHES)} patches, {geos} weapon models re-parented, {len(rpg_weapon_ids())} Arcania weapons -> {out}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
