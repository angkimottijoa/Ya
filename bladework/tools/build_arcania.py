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
    # hotbar slot 8 (index 7, off the screen since V12.370) is Bladework's parry button; an open world map still gets it first
    ("scripts/main.js", "    } else if (newSlotSelected === HIDDEN_SLOT) {\n",
     "    } else if (newSlotSelected === HIDDEN_SLOT) {\n      if (globalThis.__bwBridge) bwParry(p);\n", 1),
    ("scripts/main.js", "    } else if (current === HIDDEN_SLOT) {\n",
     "    } else if (current === HIDDEN_SLOT) {\n      if (globalThis.__bwBridge) bwParry(p);\n", 1),
    ("scripts/main.js", "const hotbarChangeSignal = world.afterEvents.playerHotbarSelectedSlotChange;\n",
     "function bwParry(p) { try { p.runCommand(\"scriptevent bw:parry\"); } catch {} } // Bladework: 8번 칸 = 패링 버튼\n"
     "const hotbarChangeSignal = world.afterEvents.playerHotbarSelectedSlotChange;\n", 1),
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
    # ── boss engine v2 (add/bp/scripts/boss2.js) ──
    ("scripts/main.js", 'import "./bw_bridge.js"; // Bladework 연결 (공격력 · 액션바 알림 · 스킬 입력 끔)\n',
     'import "./bw_bridge.js"; // Bladework 연결 (공격력 · 액션바 알림 · 스킬 입력 끔)\n'
     'import "./boss2.js"; import "./boss2_defs.js"; import "./boss2_defs_02.js"; import "./boss2_defs_03.js"; import "./boss2_defs_04.js"; // 보스 엔진 v2: 자세 · 멈칫 · 페이즈 · 고정 연계\n', 1),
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
]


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
    parry_button(arc, arc_rp)
    json.dump(arc, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)


def parry_button(arc, arc_rp):
    """A HUD button for hotbar slot 8, made as Line Age's menu button (slot 9) is: left of it, clear of the jump button."""
    def image(tex, size, layer, **kw):
        return {"type": "image", "texture": f"textures/ui/{tex}", "size": [size, size], "layer": layer, **kw}
    arc["bw_parry_item"] = {"type": "panel", "size": [48, 48], "controls": [
        {"bg": image("rpg/hud/diamond_button_idle", 44, 1)},
        {"glyph": image("bw_parry_glyph", 26, 2)},
        {"hotbar_slot_button@hud.gui_hotbar_slot_button_prototype": {
            "$hotbar_select": "button.slot_8", "$item_collection_name": "$hotbar_collection_name", "$hotbar_collection_name": "$hotbar_collection_name",
            "size": [48, 48], "anchor_from": "center", "anchor_to": "center", "prevent_touch_input": True}}]}
    arc["bw_parry_collection"] = {"type": "stack_panel", "size": [48, 48], "$hotbar_collection_name|default": "hotbar_items",
                                  "collection_name": "$hotbar_collection_name", "controls": [{"slot_8@hud.bw_parry_item": {"collection_index": 7}}]}
    arc["bw_parry_panel"] = {"type": "panel", "anchor_from": "right_middle", "anchor_to": "right_middle", "offset": [-52, "27%"], "size": [48, 48],
                             "layer": 500, "controls": [{"c@hud.bw_parry_collection": {}}],
                             "bindings": [{"binding_name": "#hud_visible", "binding_type": "global"},
                                          {"binding_name": "#hotbar_visible", "binding_name_override": "#visible"}]}
    path = os.path.join(arc_rp, "ui", "rpg_hud.json")
    hud, n = json.load(open(path, encoding="utf-8")), 0

    def walk(o):
        nonlocal n
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for i, v in enumerate(list(o)):
                if isinstance(v, dict) and "menu_slot@hud.rpg_menu_slot_panel" in v:
                    o.insert(i + 1, {"bw_parry@hud.bw_parry_panel": {}})
                    n += 1
                else:
                    walk(v)
    walk(hud)
    assert n == 1, n
    json.dump(hud, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    parry_glyph(os.path.join(arc_rp, "textures", "ui", "bw_parry_glyph.png"))


def parry_glyph(path):
    """A line-drawn shield with a blade across it, in the manner of Line Age's bag and menu glyphs."""
    from PIL import Image, ImageDraw
    K, N = 4, 176
    im = Image.new("RGBA", (N * K, N * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cream, clear, mint = (250, 246, 226, 255), (0, 0, 0, 0), (150, 235, 215, 255)

    def pt(x, y):
        return (x * K, y * K)

    def shield(k):                                       # half outline: flat shoulders, sides that close to a point
        half = [(0, -56), (18, -47), (46, -44)] + [(46 * math.cos(u / 12 * math.pi / 2) ** 0.75, -8 + 72 * math.sin(u / 12 * math.pi / 2)) for u in range(12)] + [(0, 64)]
        return [pt(88 + x * k, 86 + y * k) for x, y in half] + [pt(88 - x * k, 86 + y * k) for x, y in reversed(half)]
    d.polygon(shield(1.0), fill=cream)
    d.polygon(shield(0.86), fill=clear)
    ux, uy = math.sqrt(0.5), -math.sqrt(0.5)             # the blade, up to the right

    def along(a, b):
        return pt(88 + ux * a - uy * b, 88 + uy * a + ux * b)
    d.polygon([along(-62, -11), along(66, -11), along(88, 0), along(66, 11), along(-62, 11)], fill=clear)
    d.polygon([along(-34, -5), along(64, -5), along(80, 0), along(64, 5), along(-34, 5)], fill=cream)
    d.polygon([along(-30, -0.8), along(64, -0.8), along(64, 0.8), along(-30, 0.8)], fill=mint)
    d.polygon([along(-40, -19), along(-33, -19), along(-33, 19), along(-40, 19)], fill=cream)
    d.polygon([along(-62, -3.5), along(-40, -3.5), along(-40, 3.5), along(-62, 3.5)], fill=cream)
    im.resize((N, N), Image.LANCZOS).save(path)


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


def boss_hp(lv):
    """Dungeon boss health (docs 7.2.4): what a level-appropriate player deals per second x the fight's target length x 0.45 uptime."""
    c = legacy(lv)
    atk = 75 if lv < 32 else 115 if lv < 46 else 160
    stat = 5 + 3.4 * (c - 1)
    dps = atk * (1 + 3 * stat / (stat + 200)) * 1.8
    secs = 60 if lv <= 10 else 75 if lv < 32 else 90 if lv < 40 else 150
    return int(round(dps * secs * 0.45 / 10) * 10)


def rescale_v2(bp):
    """Bosses with a v2 definition fight on the new tempo, so their health follows the new formula (never below the original)."""
    sdir = os.path.join(ADD, "bp", "scripts")
    defs = "".join(open(os.path.join(sdir, f), encoding="utf-8").read() for f in sorted(os.listdir(sdir)) if f.startswith("boss2_defs"))
    keys = re.findall(r'defineBoss2\("([a-z0-9_]+)"', defs)
    table = open(os.path.join(bp, "scripts", "dboss_table.js"), encoding="utf-8").read()
    rows = {r["key"]: r for r in json.loads(table[table.index("["):table.rindex("]") + 1])}
    out = []
    for key in keys:
        r = rows.get(key)
        if not r:
            continue
        path = os.path.join(bp, "entities", r["id"].split(":")[1] + ".json")
        j = json.load(open(path, encoding="utf-8"))
        h = j["minecraft:entity"]["components"]["minecraft:health"]
        new = max(h["max"], boss_hp(r["lv"]))
        out.append(f"{key} {h['max']}->{new}")
        h["value"] = h["max"] = new
        json.dump(j, open(path, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    return out


def main():
    tmp = tempfile.mkdtemp(prefix="bw_arc_")
    try:
        bp, rp = os.path.join(tmp, "bp"), os.path.join(tmp, "rp")
        unpack(os.path.join(ORIG, "Arcania_V12.319_bp.mcpack"), bp)
        unpack(os.path.join(ORIG, "Arcania_V12.319_rp.mcpack"), rp)
        patch_bp(bp)
        hp = rescale_v2(bp)
        bump(bp, "BP")
        merge_player(rp)
        merge_hud(rp)
        geos = patch_w3d(rp)
        jt = joints.patch_rp(rp)
        bump(rp, "RP")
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
        print("v2 bosses:", ", ".join(hp))
        print("joints:", jt)
        print(f"{len(PATCHES)} patches, {geos} weapon models re-parented, {len(rpg_weapon_ids())} Arcania weapons -> {out}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
