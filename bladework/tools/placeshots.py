"""Pictures of the stones' places for the window one goes by them from: taken in the world itself, block by block.
    python3 tools/placeshots.py <world folder> <resource pack: blocks.json, terrain_texture.json, textures/> <sheet.png> [id ...]      -> arcania/add/rp/textures/bwp/<id>.png (144 x 96)
The eye looks for its own place round each stone (much that was built in sight, some sky, nothing before the nose); tools/waystones.json may say otherwise: "eye": [dx, dy, dz], "look": [dx, dy, dz] from the stone, "sky": its light."""
import json, math, os, re, sys, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bedrockworld as BW
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, "arcania/add/rp/textures/bwp"); R = 112; TOP = 384; LIM = np.array((2 * R, TOP, 2 * R))
NONE = re.compile(r"^(air|trip_wire|tripwire.*|piston_arm.*|barrier|light_block.*|structure_void|lever|.*button|.*_banner|.*sign|.*frame|.*_head|.*skull|sculk_vein|redstone_wire|(un)?powered_(repeater|comparator)|.*(repeater|comparator)|movingblock|moving_block|end_gateway|cave_air|bubble_column|conduit|bell|info_update.*)$")
CROSS = re.compile(r"(sapling|propagule|_tulip|orchid|allium|bluet|daisy|poppy|dandelion|cornflower|lily_of|yellow_flower|red_flower|^wither_rose|short_grass|tall_grass|tallgrass|double_plant|large_fern|^fern|deadbush|dead_?bush|bush$|brown_mushroom$|red_mushroom$|_fungus|_roots$|sprouts|wheat|carrots|potatoes|beetroot|nether_wart$|reeds|web$|seagrass|kelp$|_coral$|coral_fan|sunflower|lilac|rose_bush|peony|twisting|weeping|cave_vines|sweet_berry|bamboo$|pointed_dripstone|amethyst_cluster|_bud$|^fire$|soul_fire|stem$|sea_pickle|hanging)")
GLOWS = re.compile(r"(lantern|glowstone|^lava|flowing_lava|torch|^fire|froglight|shroomlight|jack_o|lit_pumpkin|end_rod|beacon|magma|lit_redstone_lamp|campfire|crying|portal)")
BUILT = re.compile(r"(brick|plank|stairs|slab|terracotta|concrete|wool|quartz|prismarine|glass|lantern|polished|smooth|chiseled|cut_|fence|_wall|purpur|door|carpet|bookshelf|iron_block|gold_block|hay|lamp|obsidian|barrel|rail|ladder)")
BIG = re.compile(r"(stairs|slab|chest|farmland|path|soul_sand|_wall$|bed$|cactus|anvil|enchant)")
def boxes(n, s):
    side = {"north": (0, 0, 13, 16, 16, 16), "south": (0, 0, 0, 16, 16, 3), "west": (13, 0, 0, 16, 16, 16), "east": (0, 0, 0, 3, 16, 16)}; up = s.get("upside_down_bit") == "1"
    if "double" in n and "slab" in n: return None
    if n.endswith("slab"): return [(0, 8, 0, 16, 16, 16) if s.get("vertical_half") == "top" or s.get("top_slot_bit") == "1" else (0, 0, 0, 16, 8, 16)]
    if n.endswith("stairs"): a, b = (0, 8) if up else (8, 16); return [(0, 8, 0, 16, 16, 16) if up else (0, 0, 0, 16, 8, 16), {"0": (8, a, 0, 16, b, 16), "1": (0, a, 0, 8, b, 16), "2": (0, a, 8, 16, b, 16)}.get(s.get("weirdo_direction"), (0, a, 0, 16, b, 8))]
    ways = [w for w in ("north", "south", "west", "east") if s.get("connection_" + w) == "1" or s.get("wall_connection_type_" + w) in ("short", "tall")]
    def arms(a, b, y0, y1): return [{"north": (a, y0, 0, b, y1, a), "south": (a, y0, b, b, y1, 16), "west": (0, y0, a, a, y1, b), "east": (b, y0, a, 16, y1, b)}[w] for w in ways]
    if n.endswith("fence_gate"): x = s.get("cardinal_direction") in ("east", "west"); return [] if s.get("open_bit") == "1" else [(7, 5, 0, 9, 15, 16) if x else (0, 5, 7, 16, 15, 9)]
    if n.endswith("fence"): return [(6, 0, 6, 10, 16, 10)] + arms(7, 9, 12, 15) + arms(7, 9, 6, 9)
    if n.endswith("_wall"): return ([(4, 0, 4, 12, 16, 12)] if s.get("wall_post_bit") != "0" else []) + arms(5, 11, 0, 14)
    if "pane" in n or n.endswith("bars"): return [(7, 0, 7, 9, 16, 9)] + arms(7, 9, 0, 16)
    if n.endswith("trapdoor"): return [side[{"0": "east", "1": "west", "2": "south", "3": "north"}.get(s.get("direction"), "north")]] if s.get("open_bit") == "1" else [(0, 13, 0, 16, 16, 16) if up else (0, 0, 0, 16, 3, 16)]
    if n.endswith("door"): w = ["north", "east", "south", "west"]; d = s.get("cardinal_direction", "north"); return [side[w[(w.index(d) + (1 if s.get("open_bit") == "1" else 0)) % 4]]]
    if n == "ladder": return [{"2": (0, 0, 15, 16, 16, 16), "3": (0, 0, 0, 16, 16, 1), "4": (15, 0, 0, 16, 16, 16)}.get(s.get("facing_direction"), (0, 0, 0, 1, 16, 16))]
    if n in ("vine", "glow_lichen"): b = int(s.get("vine_direction_bits", s.get("multi_face_direction_bits", "0"))); return [q for k, q in ((1, (0, 0, 15, 16, 16, 16)), (2, (0, 0, 0, 1, 16, 16)), (4, (0, 0, 0, 16, 16, 1)), (8, (15, 0, 0, 16, 16, 16))) if b & k]
    if n.endswith("carpet") or n.endswith("rail") or n in ("waterlily", "pink_petals", "leaf_litter"): return [(0, 0, 0, 16, 1, 16)]
    if n == "snow_layer": return [(0, 0, 0, 16, 2 * int(s.get("height", 0)) + 2, 16)]
    if n.endswith("pressure_plate"): return [(1, 0, 1, 15, 1, 15)]
    if "torch" in n: return [(7, 0, 7, 9, 10, 9)]
    if n.endswith("lantern") and n not in ("sea_lantern", "jack_o_lantern"): return [(5, 0, 5, 11, 9, 11)]
    if n.endswith("chain") or n in ("end_rod", "lightning_rod"): return [(7, 0, 7, 9, 16, 9)]
    if n.endswith("chest"): return [(1, 0, 1, 15, 14, 15)]
    if n == "cactus": return [(1, 0, 1, 15, 16, 15)]
    if n == "bed" or n.endswith("_bed"): return [(0, 0, 0, 16, 9, 16)]
    if n in ("farmland", "grass_path", "dirt_path", "soul_sand"): return [(0, 0, 0, 16, 15, 16)]
    if n == "flower_pot" or n.startswith("potted"): return [(5, 0, 5, 11, 6, 11)]
    if n.endswith("anvil"): return [(2, 0, 2, 14, 4, 14), (5, 4, 4, 11, 10, 12), (3, 10, 0, 13, 16, 16)]
    if n == "enchanting_table": return [(0, 0, 0, 16, 12, 16)]
    if n in ("cake", "dragon_egg", "campfire", "brewing_stand"): return [(1, 0, 1, 15, 8, 15)]
    if n in ("water", "flowing_water", "lava", "flowing_lava"): d = int(s.get("liquid_depth", 0)); return None if d >= 8 else [(0, 0, 0, 16, 14 - min(d, 7) * 2 or 1, 16)]
    return None
class Looks:                                              # what each kind of block looks like
    def __init__(s, rp):
        load = lambda f: json.loads(re.sub(r"(?m)^\s*//.*$", "", open(os.path.join(rp, f), encoding="utf-8").read())); s.rp = rp; s.B = load("blocks.json"); s.T = load("terrain_texture.json")["texture_data"]; s.pics = [np.zeros((16, 16, 4))]; s.at = {}
    def pic(s, key, state, green):
        t = s.T.get(key); t = t and t["textures"]
        if isinstance(t, list): t = t[0]
        if isinstance(t, dict): t = t.get("path") or t.get("variations", [{}])[0].get("path")
        if not t: return 0
        k = (t, green)
        if k not in s.at:
            f = next((f"{s.rp}/{t}{e}" for e in (".png", ".tga") if os.path.exists(f"{s.rp}/{t}{e}")), None)
            if not f: return 0
            a = np.asarray(Image.open(f).convert("RGBA").crop((0, 0) + (Image.open(f).size[0],) * 2).resize((16, 16), 0), float) / 255
            if green:
                g = np.array(green) / 255 * 1.12; grey = a[..., :3].std(2, keepdims=True) < .02
                if "grass_side" in t: a[..., :3] = np.where(a[..., 3:] > .5, a[..., :3] * g, a[..., :3]); a[..., 3] = 1      # (what is solid there is the grass)
                elif grey.mean() > .8: a[..., :3] *= g
            s.at[k] = len(s.pics); s.pics.append(a.clip(0, 1))
        return s.at[k]
    def kinds(s, names, cold=False, dry=False):
        n = len(names); face = np.zeros((n, 6), int); kind = np.zeros(n, "uint8"); mask = np.zeros(n, int); M = [np.ones((16, 16, 16), bool)]; glow = np.zeros(n, bool); built = np.zeros(n, bool); flat = np.zeros(n, bool); water = np.zeros(n, bool); seen = {}
        turf = (126, 158, 118) if cold else (168, 166, 88) if dry else (116, 160, 82)
        for full, i in names.items():
            b, _, st = full.partition("|"); st = dict(x.split("=", 1) for x in st.split(",")) if st else {}
            if NONE.match(b): continue
            e = s.B.get({"grass_block": "grass", "sea_lantern": "seaLantern", "dirt_path": "grass_path"}.get(b, b)); t = isinstance(e, dict) and e.get("textures")
            if not t: continue
            g = None
            if "grass" in b or b in ("fern", "large_fern", "double_plant") or "tallgrass" in b: g = turf
            elif "leaves" in b: g = (102, 140, 102) if "spruce" in b else (124, 156, 82) if "birch" in b else (90, 132, 62)
            elif b == "vine": g = (92, 134, 64)
            elif b == "waterlily": g = (60, 130, 60)
            elif "water" in b: g = (74, 128, 176); water[i] = True
            q = lambda *k: s.pic(t if isinstance(t, str) else next((t[x] for x in k if x in t), ""), st, g)
            f = [q("up", "side"), q("down", "side"), q("north", "side"), q("south", "side"), q("east", "side"), q("west", "side")]; ax = st.get("pillar_axis")
            if ax == "x": f = [f[2]] * 4 + [f[0], f[0]]
            elif ax == "z": f = [f[2], f[2], f[0], f[0], f[2], f[2]]
            if not any(f): continue
            face[i] = f; glow[i] = bool(GLOWS.search(b)); built[i] = bool(BUILT.search(b)); a = s.pics[f[2]][..., 3] > .3; key = None; cross = CROSS.search(b) and not b.endswith("block")
            if cross: key = ("x", f[2])
            else:
                bx = boxes(b, st)
                if bx is not None: key = ("b", tuple(bx), f[2] if not a.all() else 0)
                elif not a.all(): key = ("c", f[2])
            if key is None: kind[i] = 1; continue
            if key not in seen:
                m = np.zeros((16, 16, 16), bool); X, Y, Z = np.mgrid[0:16, 0:16, 0:16]
                if key[0] == "x": m = ((X == Z) | (X == 15 - Z)) & a[15 - Y, X]
                elif key[0] == "c": m = (((X == 0) | (X == 15)) & a[15 - Y, Z]) | (((Z == 0) | (Z == 15)) & a[15 - Y, X]) | (((Y == 0) | (Y == 15)) & a[Z, X])
                else:
                    for x0, y0, z0, x1, y1, z1 in key[1]: m[x0:x1, y0:y1, z0:z1] = True
                    if key[2]: thin = np.ptp([[q[0], q[3]] for q in key[1]], 1).min() if key[1] else 16; m &= a[Z, X] if key[1] and key[1][0][4] - key[1][0][1] <= 1 else (a[15 - Y, Z] if thin <= 3 else a[15 - Y, X])
                seen[key] = len(M); M.append(m)
            kind[i] = 2; mask[i] = seen[key]; flat[i] = bool(cross)
        s.face, s.kind, s.mask, s.M, s.glow, s.built, s.flat, s.water = face, kind, mask, np.stack(M), glow, built, flat, water; s.tex = np.stack(s.pics).astype("float32")
        s.occ = (kind == 1) | np.array([kind[i] == 2 and ("leaves" in k or bool(BIG.search(k.split("|")[0]))) for k, i in names.items()]) & (kind > 0); s.occ &= ~np.array(["glass" in k for k in names])
def march(v, L, O, D, far, rough=False):                  # -> block met, face (0 up 1 down 2 north 3 south 4 east 5 west), how far, within the block where
    n = len(D); D = np.where(np.abs(D) < 1e-7, 1e-7, D); c = np.floor(O).astype(int); st = np.sign(D).astype(int); dt = np.abs(1 / D); t = ((c + (st > 0)) - O) / D; hit = np.zeros(n, int); ax = np.ones(n, int); dist = np.full(n, 1e9); live = np.arange(n); K = L.occ.astype("uint8") if rough else L.kind
    for _ in range(int(far * 1.9)):
        r = np.arange(len(live)); a = t[live].argmin(1); d = t[live, a]; c[live, a] += st[live, a]; t[live, a] += dt[live, a]; q = c[live]; ok = ((q >= 0) & (q < LIM)).all(1) & (d < far); b = np.zeros(len(live), int); b[ok] = v[q[ok, 0], q[ok, 1], q[ok, 2]]; k = K[b]; m = k == 1; w = live[m]; hit[w] = b[m]; ax[w] = a[m]; dist[w] = d[m]
        sp = np.nonzero(k == 2)[0]
        if len(sp):
            w = live[sp]; d0, d1 = d[sp], t[w].min(1); f = (np.arange(18) + .5) / 18; p = O[w][:, None] + D[w][:, None] * (d0[:, None] + (d1 - d0)[:, None] * f)[..., None]; g = ((p - c[w][:, None]) * 16).astype(int).clip(0, 15); h = L.M[L.mask[b[sp]][:, None], g[..., 0], g[..., 1], g[..., 2]]; j = h.argmax(1); y = h.any(1); s_ = sp[y]; w = w[y]; j = j[y]; rr = np.arange(len(w)); hit[w] = b[s_]; dist[w] = d0[y] + (d1 - d0)[y] * f[j]; now, was = g[y][rr, j], g[y][rr, np.maximum(j - 1, 0)]; diff = np.abs(now - was); ax[w] = np.where((j == 0) | (diff.sum(1) == 0), a[s_], diff.argmax(1)); m = m.copy(); m[s_] = True
        live = live[ok & ~m] if rough is not None else live
        if not len(live): break
    return hit, ax, dist, st
SKY = {"day": ((92, 148, 222), (190, 216, 238), (1.0, .97, .90), (.56, .62, .74), .008), "dusk": ((104, 100, 156), (246, 186, 128), (1.0, .84, .64), (.50, .48, .60), .010), "night": ((20, 26, 58), (62, 76, 122), (.52, .60, .84), (.32, .36, .52), .010), "snow": ((150, 172, 200), (222, 230, 240), (.94, .96, 1.0), (.62, .68, .80), .014), "fire": ((66, 40, 50), (198, 116, 84), (1.0, .80, .64), (.52, .42, .46), .010), "mist": ((126, 148, 158), (196, 210, 208), (.90, .94, .90), (.56, .62, .64), .018), "gold": ((112, 160, 214), (248, 224, 172), (1.0, .92, .74), (.58, .58, .62), .010), "void": ((40, 26, 66), (120, 84, 160), (.86, .78, 1.0), (.44, .38, .58), .012)}
SUN = np.array((-.52, .66, -.54)); SUN /= np.linalg.norm(SUN)
def rays(eye, look, W, H, fov=66):
    f = np.array(look, float) - eye; f /= np.linalg.norm(f); rt = np.cross(f, (0, 1, 0)); rt /= np.linalg.norm(rt); up = np.cross(rt, f); k = math.tan(math.radians(fov) / 2); px, py = np.meshgrid((np.arange(W) + .5) / W * 2 - 1, 1 - (np.arange(H) + .5) / H * 2); D = f + rt * (px * k)[..., None] + up * (py * k * H / W)[..., None]; return (D / np.linalg.norm(D, axis=-1, keepdims=True)).reshape(-1, 3), px, py
def shoot(v, L, eye, look, sky, W=432, H=288):
    D, px, py = rays(eye, look, W, H); O = np.repeat(np.array(eye, float)[None], len(D), 0); hit, a, dist, st = march(v, L, O, D, 170); hi, lo, sun, shade, thick = [np.array(q, float) for q in SKY[sky]]; hi, lo = hi / 255, lo / 255; e = np.clip(D[:, 1:2] * 2.2, 0, 1) ** .8; out = lo + (hi - lo) * e; m = D[:, 1] > .05
    if sky in ("night", "void"): g = (D * 70).astype(int); out += ((((g[:, 0] * 73 + g[:, 1] * 151 + g[:, 2] * 283) % 211) == 0) & m)[:, None] * .6
    elif sky != "fire": u = ((D[m, 0] / D[m, 1] * 5 + 200).astype(int) // 2, (D[m, 2] / D[m, 1] * 5 + 200).astype(int) // 3); r = np.random.default_rng(7).random((400, 400)); cl = np.zeros(len(D)); cl[m] = (r[u[0] % 400, u[1] % 400] > .82) * np.clip((D[m, 1] - .05) * 8, 0, 1); out += (np.array(sun) - out) * cl[:, None] * .5
    w = np.nonzero(hit)[0]
    if len(w):
        P = O[w] + D[w] * dist[w, None]; b = hit[w]; ax = a[w]; s = st[w][np.arange(len(w)), ax]; fr = P - np.floor(P); flat = L.flat[b]; ax = np.where(flat, 2, ax); u = np.where(ax == 0, fr[:, 2], fr[:, 0]); t = np.where(ax == 1, fr[:, 2], 1 - fr[:, 1]); fc = np.where(ax == 1, np.where(s < 0, 0, 1), np.where(ax == 2, np.where(s > 0, 2, 3), np.where(s < 0, 4, 5))); T = L.tex[L.face[b, fc], (t * 16).astype(int).clip(0, 15), (u * 16).astype(int).clip(0, 15)]; col = T[:, :3].astype(float)
        N = np.zeros((len(w), 3)); N[np.arange(len(w)), ax] = -s; N[flat] = (0, 1, 0); lam = np.clip(N @ SUN, 0, 1); go = lam > 0; sh = np.zeros(len(w), int); sh[go] = march(v, L, P[go] + N[go] * .02 + SUN * .02, np.repeat(SUN[None], go.sum(), 0), 90, True)[0]; lit = lam * (sh == 0)
        rng = np.random.default_rng(3); ao = np.zeros(len(w))
        for k in range(5): q = rng.normal(0, 1, (len(w), 3)); q /= np.linalg.norm(q, axis=1, keepdims=True); q = q + N * 1.02; q /= np.linalg.norm(q, axis=1, keepdims=True); h, _, dd, _ = march(v, L, P + N * .03, q, 14, True); ao += np.where(h > 0, np.clip(dd / 14, 0, 1) ** .7, 1) / 5
        light = np.array(shade) * (.90 + .10 * N[:, 1:2]) * (.34 + .72 * ao)[:, None] + np.array(sun) * lit[:, None] * .80; light[L.glow[b]] = 1.15; c = col * light; wat = L.water[b]; gz = np.clip(1 - np.abs(D[w][:, 1]), 0, 1)[wat, None] ** 2; c[wat] = c[wat] * (1 - gz * .5) + lo * gz * .5
        fog = (1 - np.exp(-(dist[w] / 95) ** 2 * thick * 60))[:, None].clip(0, .8); out[w] = c * (1 - fog) + lo * .95 * fog
    im = out.reshape(H, W, 3); l = im.mean(2, keepdims=True); im = l + (im - l) * 1.10; im = (im - .5) * 1.10 + .53; q = np.hypot(px, py * .9)[..., None]; im = im * (1.03 - .12 * q ** 2.4); return Image.fromarray((im.clip(0, 1) * 255).astype("uint8"))
def seek(v, L, y0, many=1):                                       # where to stand
    best = []; cen = np.array((R + .5, y0 + 3.0, R + .5)); occ = L.occ[v]
    for d in (0, 14, 24, 36, 50, 66):
        for h in (3, 8, 14, 22, 32):
            if d == 0 and h > 14: continue
            for a in np.arange(16) * math.pi / 8:
                way = np.array((math.sin(a), 0, math.cos(a))); eye = cen - way * d + (0, h, 0); look = cen + way * (30 if d == 0 else 6) + (0, 5 if d == 0 else 3, 0); i = eye.astype(int)
                if i[1] > TOP - 6 or occ[i[0] - 1:i[0] + 2, i[1] - 1:i[1] + 2, i[2] - 1:i[2] + 2].any(): continue
                D, _, _ = rays(eye, look, 30, 20); hit, ax, dist, _ = march(v, L, np.repeat(eye[None], 600, 0), D, 110, True); k = hit > 0; sky = 1 - k.mean(); near = (dist < 7).mean() * 1.3 + (dist < 17).mean() * .7; built = L.built[hit].mean()
                n = len(np.unique(hit)) / 30; deep = np.log(dist[k] + 1).std() if k.any() else 0; up = ((ax != 1) & k & (dist > 9)).reshape(20, 30)[3:14].mean(); s = 1.5 * min(built, .55) + .45 * min(n, 1) + .5 * min(deep, .8) + .9 * min(up, .7) - 1.6 * near - 2.2 * max(0, abs(sky - .27) - .13) - .005 * h
                far = np.linalg.norm(cen - eye)
                if d: D2, _, _ = rays(eye, cen, 1, 1); h1, _, d1, _ = march(v, L, eye[None], D2, far, True); s -= .35 if h1[0] and d1[0] < far - 3 else 0
                best.append((s, eye, look))
    best.sort(key=lambda q: -q[0]); out = []
    for q in best:                                        # the best, and others that differ
        if all(np.linalg.norm(q[1] - p[1]) + 24 * np.linalg.norm((q[2] - q[1]) / np.linalg.norm(q[2] - q[1]) - (p[2] - p[1]) / np.linalg.norm(p[2] - p[1])) > 26 for p in out): out.append(q)
        if len(out) >= many: break
    return out
LIGHT = {"설원 마을": "snow", "서쪽 설원": "snow", "사막 성곽": "gold", "북부 사막": "gold", "사막 협곡": "gold", "북쪽 농장": "gold", "동쪽 산악 도시": "dusk", "붉은 고원": "dusk", "저주 섬": "night", "별빛 분화구": "night", "달빛 섬": "night", "진홍 요새": "fire", "북서 해안": "mist", "분화구 호수": "dusk"}
def one(args):
    w, world, rp = args
    try:
        x, y, z = w["pos"]; names, o = BW.crop(world, [(x, z)], R, 1); v = o[x, z]; L = Looks(rp); L.kinds(names, "설원" in w["region"] or "해안" in w["region"], "사막" in w["region"] or "고원" in w["region"]); y0 = y + 64; c = np.array((R + .5, y0, R + .5))
        if "eye" in w: s, eye, look = 0, c + w["eye"], c + w["look"]
        else: s, eye, look = seek(v, L, y0)[0]
        im = shoot(v, L, eye, look, w.get("sky") or LIGHT.get(w["region"], "day")).resize((144, 96), Image.LANCZOS); im.quantize(128, method=Image.MEDIANCUT, dither=Image.NONE).save(os.path.join(OUT, w["id"] + ".png"), optimize=True); return w["id"], round(float(s), 2), (np.array(eye) - c).round().astype(int).tolist(), (np.array(look) - c).round().astype(int).tolist()
    except Exception: import traceback; return w["id"], traceback.format_exc()[-700:]
if __name__ == "__main__":
    world, rp, sheet, *ids = sys.argv[1:]; W = json.load(open(os.path.join(HERE, "tools/waystones.json"), encoding="utf-8")); os.makedirs(OUT, exist_ok=True); W = [w for w in W if not ids or w["id"] in ids]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one, [(w, world, rp) for w in W]): print(*r, flush=True)
    n = 7; o = Image.new("RGB", (n * 148, math.ceil(len(W) / n) * 100)); [o.paste(Image.open(os.path.join(OUT, w["id"] + ".png")).convert("RGB"), (i % n * 148 + 2, i // n * 100 + 2)) for i, w in enumerate(W) if os.path.exists(os.path.join(OUT, w["id"] + ".png"))]; o.save(sheet)
