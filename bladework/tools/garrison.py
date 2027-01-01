"""The garrison of a player's castle (fief_siege.js): a guard and a captain in real plate, drawn over two knights of the field so they keep every joint and move of theirs,
and the vein of the heart: a cut crystal that is struck in its stead.

    python3 tools/garrison.py OUT_DIR            writes the three into a bare pack, for looking at"""
import colorsys, copy, json, math, os, sys
import numpy as np
from PIL import Image
MEN = {"castle_guard": ("cursed_armor", 1, "guard"), "castle_captain": ("dark_knight", 3.2, "captain")}
STEEL = {"guard": [(28, 30, 38), (62, 67, 79), (104, 111, 124), (146, 153, 163), (192, 197, 203), (226, 228, 228)], "captain": [(30, 29, 36), (72, 74, 86), (124, 129, 141), (170, 174, 181), (212, 213, 214), (240, 238, 230)]}
CLOTH = {"guard": [(62, 16, 22), (112, 28, 33), (158, 44, 42), (196, 74, 56)], "captain": [(70, 14, 22), (126, 26, 32), (176, 42, 40), (212, 78, 56)]}
GOLD = [(74, 50, 20), (128, 90, 34), (182, 136, 56), (222, 182, 92)]

def ramp(r, t):
    t = np.clip(t, 0, 1) * (len(r) - 1); i = np.minimum(t.astype(int), len(r) - 2); f = (t - i)[..., None]; r = np.array(r, float); return r[i] * (1 - f) + r[i + 1] * f
def dye(im, kind):
    a = np.array(im.convert("RGBA")).astype(float); rgb = a[..., :3] / 255; mx, mn = rgb.max(-1), rgb.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-3); hue = np.array([[colorsys.rgb_to_hsv(*p)[0] for p in row] for row in rgb]); on = a[..., 3] > 8
    warm = on & (sat > .45) & (hue > .06) & (hue < .18); red = on & (sat > .5) & (mx > .2) & ((hue < .04) | (hue > .93)); violet = on & (sat > .35) & (mx > .2) & (hue > .68) & (hue < .9); cloth = red | violet; plate = on & ~warm & ~cloth
    def lay(m, r, lo=0., hi=1.):
        if not m.any(): return
        v = mx[m]; order = np.argsort(np.argsort(v, kind="stable")) / max(1, len(v) - 1); t = .55 * order + .45 * (v - v.min()) / max(1e-3, v.max() - v.min()); a[m, :3] = ramp(r, lo + t * (hi - lo))
    lay(plate, STEEL[kind], .06, .92); lay(cloth, CLOTH[kind]); lay(warm, GOLD); return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
def load(*p): return json.load(open(os.path.join(*p), encoding="utf-8"))
def put(d, *p): q = os.path.join(*p); os.makedirs(os.path.dirname(q), exist_ok=True); json.dump(d, open(q, "w", encoding="utf-8"), ensure_ascii=False)

def bp(pack):
    foe = lambda r: {"priority": 2, "must_see": False, "within_radius": r, "reselect_targets": True, "entity_types": [{"filters": {"all_of": [{"test": "is_family", "subject": "other", "value": "player"}, {"test": "has_tag", "subject": "other", "value": "siege_att"}]}, "max_dist": r}]}
    for key, (src, k, _) in MEN.items():
        d = load(pack, "entities", f"m_{src}.json"); e = d["minecraft:entity"]; e["description"] |= {"identifier": f"rpg:m_{key}", "is_spawnable": False}; C, G = e["components"], e["component_groups"]
        for c in [C, *G.values()]:
            if "minecraft:health" in c: v = int(c["minecraft:health"]["max"] * k); c["minecraft:health"] = {"value": v, "max": v}
        fam = C["minecraft:type_family"]["family"]; fam.append("castle_garrison"); C["minecraft:persistent"] = {}; C["minecraft:knockback_resistance"] = {"value": .5 if k == 1 else .9}
        for g in ("rpg:calm", "rpg:angry"): G[g].pop("minecraft:behavior.hurt_by_target", None); G[g]["minecraft:behavior.nearest_attackable_target"] = foe(28); G[g]["minecraft:follow_range"] = {"value": 30, "max": 30}
        put(d, pack, "entities", f"m_{key}.json")
    put({"format_version": "1.21.40", "minecraft:entity": {"description": {"identifier": "rpg:castle_heart", "is_spawnable": False, "is_summonable": True, "properties": {"rpg:main": {"type": "bool", "default": False, "client_sync": True}, "rpg:still": {"type": "bool", "default": False, "client_sync": True}}}, "components": {
        "minecraft:type_family": {"family": ["castle_heart", "mob"]}, "minecraft:health": {"value": 1000000, "max": 1000000}, "minecraft:collision_box": {"width": 1.3, "height": 2.4}, "minecraft:physics": {"has_gravity": False, "has_collision": False}, "minecraft:movement": {"value": 0},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False}, "minecraft:knockback_resistance": {"value": 1}, "minecraft:attack": {"damage": 1}, "minecraft:fire_immune": {}, "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "suffocate_time": -1},
        "minecraft:damage_sensor": {"triggers": [{"on_damage": {"filters": {"test": "is_family", "subject": "other", "operator": "!=", "value": "player"}}, "deals_damage": "no"}]}, "minecraft:nameable": {"always_show": False, "allow_name_tag_renaming": False}, "minecraft:persistent": {}, "minecraft:loot": {"table": "loot_tables/empty.json"}}}}, pack, "entities", "castle_heart.json")

# ------------------------------------------------------------------------------------------------ the vein: a long cut gem in a broken iron hoop, four splinters about it
TONE = {"wall": [(66, 30, 20), (112, 52, 22), (160, 84, 32), (198, 124, 52), (226, 172, 96), (246, 224, 178)], "main": [(48, 10, 24), (88, 16, 32), (130, 26, 40), (170, 48, 52), (208, 102, 90), (240, 196, 176)], "still": [(38, 42, 52), (66, 72, 84), (98, 105, 117), (136, 143, 152), (178, 183, 188), (222, 224, 224)]}
ROWS = [(2, 3), (4, 3), (6, 3), (8, 4), (10, 5), (8, 7), (6, 5), (4, 3), (2, 2)]
def heart_model():
    cubes, y, rects, u = [], 6, [], 0
    for w, h in ROWS: cubes.append({"origin": [-w / 2, y, -w / 2], "size": [w, h, w], "uv": [0, 0]}); rects.append((w, h)); y += h
    y = 0; at = []
    for c, (w, h) in zip(cubes, rects): c["uv"] = [0, y]; at.append((y, w, h)); y += w + h
    def shard(n, a, yy, s, h, tip):
        o = {"pivot": [11, yy, 0], "rotation": [0, 45, tip]}; return {"name": n, "parent": "ring", "pivot": [0, yy, 0], "rotation": [0, a, 0], "cubes": [{"origin": [10, yy - h / 2, -1], "size": [2, h, 2], "uv": [44, s]} | o, {"origin": [10.5, yy + h / 2, -.5], "size": [1, 2, 1], "uv": [54, s]} | o, {"origin": [10.5, yy - h / 2 - 2, -.5], "size": [1, 2, 1], "uv": [54, s + 4]} | o]}
    hoop = []
    for i in range(12):
        if i in (2, 7): continue
        hoop.append({"origin": [-2.3, 21, -8.8], "size": [4.6, 2, 1.2], "uv": [44, 48 + 4 * (i % 3)], "pivot": [0, 22, 0], "rotation": [0, i * 30, 0]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.rpg.castle_heart", "texture_width": 64, "texture_height": 128, "visible_bounds_width": 3, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.5, 0]}, "bones": [{"name": "root", "pivot": [0, 0, 0]}, {"name": "gem", "parent": "root", "pivot": [0, 23, 0], "rotation": [0, 45, 0], "cubes": cubes}, {"name": "hoop", "parent": "root", "pivot": [0, 22, 0], "rotation": [12, 0, 7], "cubes": hoop}, {"name": "ring", "parent": "root", "pivot": [0, 22, 0]}, *[shard(f"shard{i}", 72 * i + 10 * (i % 2), (15, 30, 21, 34, 25)[i], 12 * (i % 4), (7, 5, 4, 4, 6)[i], (8, -10, 12, -6, 9)[i]) for i in range(5)]]}]}, at
def heart_skin(tone, at):
    im = np.zeros((128, 64, 4), np.uint8); T = np.array(TONE[tone]); rng = np.random.default_rng(7); n = len(at)
    def px(x, y, i, glow): im[y, x, :3] = T[int(np.clip(i, 0, 5))]; im[y, x, 3] = 255 - glow
    tot = sum(h for _, _, h in at); up = 0
    for y0, w, h in at:
        for f, (x0, lit) in enumerate(((w, 1.0), (0, -.6), (3 * w, .1), (2 * w, -1.1))):          # north, east ... four faces, each in its own light
            for v in range(h):
                hgt = (up + h - 1 - v) / tot
                for x in range(w):
                    c = abs(x - (w - 1) / 2) / max(1, w / 2); i = 2.1 + lit + 1.5 * hgt - .9 * c + (.9 if x == 0 and w > 2 else 0) + (.5 if (x + v + f) % 7 == 0 else 0)
                    px(x0 + x, y0 + w + v, round(i), 150 if i > 3 else 90)
        for x in range(2 * w): [px(w + x, y0 + v, 4 if x < w else 1, 110) for v in range(w)]
        up += h
    for i in range(4):
        for y in range(12 * i, 12 * i + 11):
            for x in range(44, 64): px(x, y, (4, 3, 3, 2, 1, 1, 2, 3)[(x - 44) % 8] + (1 if y % 12 < 4 else 0), 110)
    for j in range(3):
        for y in range(48 + 4 * j, 52 + 4 * j):
            for x in range(44, 58): im[y, x] = (*((46, 48, 58), (74, 78, 90), (112, 116, 126), (150, 120, 62))[3 if (x + j) % 6 == 0 else (x * 3 + y) % 3], 255)
    return Image.fromarray(im, "RGBA")
def rp(pack):
    ents = {}
    for f in os.listdir(os.path.join(pack, "entity")):
        for src in {v[0] for v in MEN.values()}:
            if f == f"m_{src}.entity.json": ents[src] = load(pack, "entity", f)
    for key, (src, k, kind) in MEN.items():
        d = copy.deepcopy(ents[src]); e = d["minecraft:client_entity"]["description"]; old = e["textures"]["default"]; e["identifier"] = f"rpg:m_{key}"; e.pop("spawn_egg", None); new = f"textures/entity/mobs/m_{key}"
        for n, v in list(e["textures"].items()):
            if v == old: e["textures"][n] = new
        dye(Image.open(os.path.join(pack, old + ".png")), kind).save(os.path.join(pack, new + ".png")); put(d, pack, "entity", f"m_{key}.entity.json")
    geo, at = heart_model(); put(geo, pack, "models", "entity", "castle_heart.geo.json")
    for t in TONE: q = os.path.join(pack, "textures/entity", f"castle_heart_{t}.png"); os.makedirs(os.path.dirname(q), exist_ok=True); heart_skin(t, at).save(q)
    put({"format_version": "1.10.0", "minecraft:client_entity": {"description": {"identifier": "rpg:castle_heart", "materials": {"default": "entity_emissive"}, "textures": {t: f"textures/entity/castle_heart_{t}" for t in TONE}, "geometry": {"default": "geometry.rpg.castle_heart"}, "animations": {"beat": "animation.rpg.castle_heart.beat", "still": "animation.rpg.castle_heart.still"}, "scripts": {"animate": [{"beat": "!query.property('rpg:still')"}, {"still": "query.property('rpg:still')"}]}, "render_controllers": ["controller.render.rpg_castle_heart"], "enable_attachables": False}}}, pack, "entity", "castle_heart.entity.json")
    put({"format_version": "1.8.0", "render_controllers": {"controller.render.rpg_castle_heart": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["query.property('rpg:still') ? Texture.still : (query.property('rpg:main') ? Texture.main : Texture.wall)"]}}}, pack, "render_controllers", "castle_heart.render_controllers.json")
    b = "math.pow(math.max(0, math.sin(query.life_time * 400)), 4)"
    put({"format_version": "1.8.0", "animations": {"animation.rpg.castle_heart.beat": {"loop": True, "bones": {"gem": {"rotation": [0, "query.life_time * 40", 0], "position": [0, "math.sin(query.life_time * 100) * 1.2", 0], "scale": f"1 + 0.14 * {b}"}, "ring": {"rotation": [0, "query.life_time * -70", 0], "scale": f"1 + 0.22 * {b}"}, "hoop": {"rotation": ["math.sin(query.life_time * 60) * 8", "query.life_time * 25", 0]}}}, "animation.rpg.castle_heart.still": {"loop": True, "bones": {"gem": {"rotation": ["math.sin(query.life_time * 1400) * 2", 0, 9], "position": [0, -2, 0]}, "ring": {"rotation": [0, 0, 20], "position": [0, -6, 0], "scale": 0.8}, "hoop": {"rotation": [18, 0, -14], "position": [0, -4, 0]}}}}}, pack, "animations", "castle_heart.animation.json")
    return len(MEN) + 1

if __name__ == "__main__":
    import shutil, geoview as V
    out = sys.argv[1]; rel = "/home/user/Ya/bladework/.arcania_build/rp"; shutil.rmtree(out, ignore_errors=True)
    for src, *_ in MEN.values():
        for p in (f"entity/m_{src}.entity.json", f"textures/entity/mobs/m_{src}.png"): q = os.path.join(out, p); os.makedirs(os.path.dirname(q), exist_ok=True); shutil.copy(os.path.join(rel, p), q)
    rp(out); G, E = V.pack(rel); g2, e2 = V.pack(out); G |= g2; E |= e2; ims = []
    for i in ("rpg:m_castle_guard", "rpg:m_castle_captain"):
        for yaw in (30, 205): ims.append(V.of(out, G, E[i], size=(360, 420), yaw=yaw))
    geo = g2["geometry.rpg.castle_heart"] if "geometry.rpg.castle_heart" in g2 else heart_model()[0]["minecraft:geometry"][0]
    for t in TONE: P, U, L = V.quads(geo); ims.append(V.shot(P, U, L, Image.open(f"{out}/textures/entity/castle_heart_{t}.png"), (64, 128), yaw=25, size=(360, 420), lit=False))
    V.cells(ims, 4).save(os.path.join(out, "look.png"))
