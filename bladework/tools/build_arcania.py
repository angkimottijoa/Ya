#!/usr/bin/env python3
"""Packages Bladework together with the Arcania RPG (Line Age) add-on: dist/Bladework_Arcania_<label>.mcaddon with four packs.

Run after tools/build.py (it reads the freshly built BP/ and RP/). The Line Age packs come unmodified from arcania/orig/*.mcpack;
this script applies the phase-0 bridge of docs/arcania_overhaul.md to a copy:
  BP: patches in PATCHES (each must match exactly the stated number of times, or the build stops), files from arcania/add/bp,
      a version bump (same UUIDs, so worlds keep the pack).
  RP: one merged entity/player.entity.json and ui/hud_screen.json (the Bladework copies are left out of its pack), the 3D weapon
      models re-parented onto Bladework's forearm bone, a version bump.
"""
import io, json, os, re, shutil, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BW_BP, BW_RP, DIST = (os.path.join(ROOT, d) for d in ("BP", "RP", "dist"))
ORIG = os.path.join(ROOT, "arcania", "orig")
ADD = os.path.join(ROOT, "arcania", "add")
LABEL = re.search(r'^LABEL = "([^"]+)"', open(os.path.join(ROOT, "tools", "build.py"), encoding="utf-8").read(), re.M).group(1)
ARC_VERSION = [4, 12, 371]          # Line Age V12.370 -> +1 so the game replaces the installed copy

# (file, old, new, times)
PATCHES = [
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
    m["header"]["name"] = f"Line Age V12.370 + Bladework {LABEL} ({kind})"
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


def main():
    tmp = tempfile.mkdtemp(prefix="bw_arc_")
    try:
        bp, rp = os.path.join(tmp, "bp"), os.path.join(tmp, "rp")
        unpack(os.path.join(ORIG, "Arcania_V12.319_bp.mcpack"), bp)
        unpack(os.path.join(ORIG, "Arcania_V12.319_rp.mcpack"), rp)
        patch_bp(bp)
        bump(bp, "BP")
        merge_player(rp)
        merge_hud(rp)
        geos = patch_w3d(rp)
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
        print(f"{len(PATCHES)} patches, {geos} weapon models re-parented, {len(rpg_weapon_ids())} Arcania weapons -> {out}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
