"""What 홍련 fights with, in our own 3D (docs/arcania/boss_redesign.md). None of it is a ring on the floor: each thing is seen coming and is itself what strikes.

  toll    the sound of the broken bell: rows of petals of red-hot bronze break out of the ground one behind the other, fold open, and wither
  log     the beam a temple bell is struck with, on its two ropes, out of the dark behind her and down the line
  paper   the papers that bound her: they flutter down, stand in the ground, and tear in two
  silk    the lining of her sleeve, let out to its whole length by the swing of it (r, l)
  bell    the great bell of the burnt temple, over her head; it tolls four times and falls open

    python3 tools/hongryeon_fx.py out_dir          pictures"""
import json, math, os, sys
import numpy as np
from PIL import Image
import bosskit as K, boss_hongryeon as HR
from bosskit import A, Rig, Clip
PAL = {**HR.PAL, "wood": ((104, 66, 46), "bone"), "woodL": ((146, 98, 64), "bone"), "iron": ((58, 56, 70), "trim")}
B = 16.0

def petal_art(a, b, half=False):
    return lambda f, w, h: HR.leaf(w, h, a, b) if f == 3 else (HR.leaf(w, h, a, b) * 0.90 + A(10, 12, 12) if f == 1 else None)
def petals(name, rows, tex=512):
    """rows: (radius, how many, how tall, when it breaks out)."""
    R = Rig(name, tex, PAL, 1); R.bone("facing", None, (0, 0, 0)); c = Clip(2.2); rnd = np.random.default_rng(8)
    for j, (r, n, H, t0) in enumerate(rows):
        for i in range(n):
            k = f"{j}_{i}"; yaw = 360 / n * (i + 0.5 * (j % 2)) + rnd.uniform(-5, 5); h = H * rnd.uniform(0.84, 1.16); w = h * 0.50; q = R.bone(f"y{k}", "facing", (0, 0, 0), (0, yaw, 0)); L = (0.40 * h, 0.36 * h, 0.30 * h); y = -1.0; par = q
            for s, (l, ww) in enumerate(zip(L, (w * 0.86, w, w * 0.62))):
                b = R.bone(f"p{k}_{s}", par, (0, y, -r)); par = b; u0, u1 = (y + 1) / (h * 1.06), (y + 1 + l) / (h * 1.06); art = petal_art(u0, u1)
                R.cube(b, (-ww * 0.30, y, -r - 0.8), (ww * 0.60, l + 0.8, 1.6), "petal", art=art)
                for e in (-1, 1): R.cube(b, (-ww * 0.14 + e * ww * 0.40, y + (0.10 if s < 2 else -0.10) * l, -r - 0.7), (ww * 0.28, l * (0.94 if s < 2 else 0.62), 1.4), "petal", rot=(0, 26 * e, 0), pivot=(e * ww * 0.28, y, -r), art=art)
                if s == 2: R.cube(b, (-ww * 0.15, y + l, -r - 0.6), (ww * 0.30, l * 0.42, 1.2), "gold")
                y += l
            t = t0 + rnd.uniform(0, 0.05); d = rnd.uniform(0.8, 1.25); fall = 1.25 + 0.25 * j / len(rows) + rnd.uniform(0, 0.2)
            c.key(f"p{k}_0.p", (0, (0, -h * 1.35, 0)), (t, (0, -h * 1.35, 0)), (t + 0.20, (0, 0, 0), "o"), (fall, (0, 0, 0)), (2.2, (0, -h * 0.55, 0), "i"))
            for s, (shut, over, open_, dead) in enumerate(((-6, 40, 32, 58), (-20, 30, 22, 34), (-26, 26, 20, 38))): c.key(f"p{k}_{s}", (0, (-shut, 0, 0)), (t, (-shut, 0, 0)), (t + 0.10, (-shut, 0, 0)), (t + 0.32, (over * d, 0, 0), "o"), (t + 0.55, (open_ * d, 0, 0)), (fall, (open_ * d, 0, 0)), (2.2, (dead * d, 0, 0), "i"))
    return R, c, (1.55, 2.15)
def toll(): return petals("hr_toll", ((44, 10, 19, 0.0), (84, 16, 22, 0.12), (124, 23, 25, 0.24)))
def burst(): return petals("hr_burst", ((26, 9, 34, 0.0), (52, 13, 30, 0.07)))

def log():
    """1.0 s of drawing back, then the blow; the line it runs along is -z from the hub. (rope.p moves the whole of it.)"""
    R = Rig("hr_log", 512, PAL, 1); R.bone("facing", None, (0, 0, 0)); T_ = R.bone("beam", "facing", (0, 0, 0)); y = 20.0; L = 104.0
    for a in (0, 45): R.cube("beam", (-8, y - 8, -L / 2), (16, 16, L), "wood", rot=(0, 0, a), pivot=(0, y, 0))
    for z, w in ((-L / 2 - 1.5, 9.5), (-L / 2 + 12, 9.3), (-22, 9.2), (26, 9.2), (L / 2 - 6, 9.3)):
        for a in (0, 45): R.cube("beam", (-w, y - w, z), (2 * w, 2 * w, 5), "iron" if abs(z) > 30 else "rope", rot=(0, 0, a), pivot=(0, y, 0))
    R.cube("beam", (-6, y - 6, -L / 2 - 5), (12, 12, 5), "woodL"); R.cube("beam", (-6, y - 6, -L / 2 - 5), (12, 12, 5), "woodL", rot=(0, 0, 45), pivot=(0, y, 0))
    for i, z in enumerate((-19.5, 28.5)):
        par = "beam"
        for j in range(5): b = R.bone(f"rope{i}_{j}", par, (0, y + 9 + 34 * j, z)); par = b; R.cube(b, (-1.6, y + 8 + 34 * j, z - 1.6), (3.2, 36, 3.2), "rope")
        for s in (-1, 1): R.tail([f"tag{i}{s}_{j}" for j in range(3)], "beam", (6 * s, y - 7, z), (0.1 * s, -1, 0), (7, 7, 7), (7, 8), (0.6, 0.4), "paper")
    c = Clip(2.4); H = 1.1; c.key("beam.p", (0, (0, 74, 30)), (0.45, (0, 40, 44), "o"), (0.95, (0, 50, 74), "io"), (H, (0, 26, 30), "i"), (H + 0.10, (0, 2, -80), "l"), (H + 0.20, (0, 1, -180), "l"), (H + 0.34, (0, 14, -250), "o"), (H + 0.75, (0, 34, -280), "o"), (2.4, (0, 22, -240)))
    c.key("beam", (0, (0, 0, 5)), (0.45, (-3, 0, -3)), (0.95, (-9, 0, 2)), (H + 0.10, (0, 0, 0), "i"), (H + 0.34, (7, 0, -3), "o"), (H + 0.75, (13, 0, 4), "o"), (2.4, (8, 0, -2)))
    for i in (0, 1):
        c.key(f"rope{i}_0", (0, (0, 0, 0)), (0.95, (17, 0, 0)), (H + 0.10, (0, 0, 0)), (H + 0.34, (-24, 0, 0), "o"), (H + 0.75, (-32, 0, 0), "o"), (2.4, (-22, 0, 0)))
        for j in range(1, 5): c.key(f"rope{i}_{j}", (0, (0, 0, 0)), (0.95, (-3, 0, 0)), (H + 0.14, (7, 0, 0)), (H + 0.5, (4, 0, 0)), (2.4, (-2, 0, 0)))
    c.sway(R, [[f"tag{i}{s}_{j}" for j in range(3)] for i in (0, 1) for s in (-1, 1)], most=50); return R, c, (1.85, 2.35)

def paper():
    """0.70 s in the air; they stand; at 0.72 they tear. Size 1: a circle of 2.4 blocks."""
    R = Rig("hr_paper", 256, PAL, 1); R.bone("facing", None, (0, 0, 0)); c = Clip(1.9); rnd = np.random.default_rng(3); H = 0.70
    spots = [(0, 0)] + [(r * math.cos(a), r * math.sin(a)) for r, n, o in ((16, 3, 0.4), (31, 5, 0.1)) for a in (o + 2 * math.pi * i / n for i in range(n))]
    for k in range(14):                                                       # where they will fall: embers in the ground, there from the first
        a = 2 * math.pi * k / 14; b = R.bone(f"e{k}", "facing", (38 * math.cos(a), 0, 38 * math.sin(a)), (0, 25.7 * k + 14, 0)); R.cube(b, (38 * math.cos(a) - 3.2, -0.6, 38 * math.sin(a) - 0.9), (6.4, 1.8, 1.8), "hot" if k % 2 else "glow")
    for i, (x, z) in enumerate(spots):
        h = 27.0 if i == 0 else rnd.uniform(19, 25); w = h * 0.42; m = R.bone(f"m{i}", "facing", (x, 0, z)); r = R.bone(f"r{i}", m, (x, h / 2, z), (0, float(rnd.uniform(0, 360)), 0))
        for s in (-1, 1):
            lo = R.bone(f"h{i}{s}_0", r, (x, 0, z)); up = R.bone(f"h{i}{s}_1", lo, (x, h * 0.5, z)); X = x - w / 4 + s * w / 4
            for b, y0 in ((lo, 0), (up, h * 0.5)): R.cube(b, (X - w / 4, y0 - 1.5, z - 0.5), (w / 2, h * 0.5 + (1.5 if y0 == 0 else 0), 1.0), "paper")
            R.cube(up, (X - w / 4, h - 1.6, z - 0.8), (w / 2, 1.6, 1.6), "gold"); R.cube(lo, (x - 0.5 + 0.35 * s, 1, z - 0.7), (0.7, h * 0.48, 1.4), "hot"); R.cube(up, (x - 0.5 + 0.35 * s, h * 0.5, z - 0.7), (0.7, h * 0.42, 1.4), "hot")
        t0 = rnd.uniform(0, 0.08); sx, sz = rnd.uniform(-14, 14, 2); p = rnd.uniform(0, 6.28); T = np.linspace(0, 1, 9); ks = []
        for u in T: t = t0 + (H - t0) * u; y = 118 * (1 - u) ** 1.0 * (1 - 0.35 * u); ks.append((t, (sx * (1 - u) + 9 * math.sin(6.5 * u + p) * (1 - u), y, sz * (1 - u) + 7 * math.cos(5 * u + p) * (1 - u)), "l"))
        c.key(f"m{i}.p", *ks); lean = rnd.uniform(-13, 13, 2); c.key(f"r{i}", *[(t0 + (H - t0) * u, (70 * math.sin(7 * u + p) * (1 - u ** 3) + lean[0] * u, 200 * (1 - u) * (1 if i % 2 else -1), 46 * math.cos(6 * u + p) * (1 - u ** 3) + lean[1] * u), "l") for u in T], (1.9, (lean[0], 0, lean[1])))
        d = 0.74 + rnd.uniform(0, 0.05)
        for s in (-1, 1): c.key(f"h{i}{s}_0", (0, (0, 0, 0)), (d, (0, 0, 0)), (d + 0.14, (rnd.uniform(-14, 14), 0, 24 * s), "o"), (1.9, (rnd.uniform(-20, 20), 0, 46 * s), "io")); c.key(f"h{i}{s}_1", (0, (0, 0, 0)), (d, (0, 0, 0)), (d + 0.18, (rnd.uniform(-24, 24), 0, 30 * s), "o"), (1.9, (rnd.uniform(-20, 20), 0, 58 * s), "io"))
    return R, c, (1.15, 1.75)

def silk(side):
    """The red lining flying out of the sleeve: broad cloth in twelve lengths, white at the hem. It leads from the shoulder; the end comes last, and falls."""
    s = -1 if side == "r" else 1; R = Rig(f"hr_silk_{side}", 256, PAL, 1); R.bone("facing", None, (0, 0, 0)); R.bone("turn", "facing", (0, 0, 0)); par = "turn"; N = 11; l = 6.4; z = -11.0; c = Clip(1.2)
    for j in range(N):
        u = j / (N - 1); b = R.bone(f"s{j}", par, (0, 24, z)); par = b; w = 9 + 10 * math.sin(math.pi * min(1, 0.15 + 0.75 * u)); kind = "robe" if j < N - 3 else "ochre" if j == N - 3 else "cuff"
        R.cube(b, (-0.7, 24 - w * 0.55, z - l - 0.5), (1.4, w, l + 0.9), kind); R.cube(b, (-1.0, 24 + w * 0.45 - 1.4, z - l - 0.4), (2.0, 1.4, l + 0.8), "gold")
        if j == N - 1:
            for q in range(4): R.tail([f"f{q}_0", f"f{q}_1"], b, (0, 24 - w * 0.45 + w * 0.28 * q, z - l), (0, -0.25, -1), (4, 4), (0.8, 0.6), (0.8, 0.6), "rope")
        z -= l
    a = 88 * s; c.key("turn", (0, (0, -a, 0)), (0.06, (0, -a * 0.9, 0)), (0.24, (0, a * 0.72, 0), "io"), (0.5, (0, a * 0.98, 0), "o"), (1.2, (0, a * 1.05, 0)))
    for j in range(N):
        d = 0.012 * j; u = j / (N - 1); wave = 6 * math.sin(j * 0.9)
        c.key(f"s{j}", (0, (0, -s * 8, 0)), (0.04 + d, (0, -s * 8, 0)), (0.14 + d, (wave * 0.4, -s * 4, 0), "io"), (0.30 + d, (wave, s * 5, 0), "o"), (0.55 + d, (-3 - 2 * u, s * 7, 0)), (1.2, (-9 * (0.4 + u), s * 4, 0), "io"))
    return R, c, (0.62, 1.15)

def bell():
    """It comes down (0 to 1.3 s), swings, is struck at 1.8, 2.9, 4.0 and 5.1 s, falls open over her at 5.5 and is gone by 7. Its lip hangs at the hub."""
    R = HR.model(); R.pal = PAL; keep = lambda n: n[:2] == "st" or n in ("root", "body", "bell", "floor") or n.startswith("p1_"); R.bones = {("f_" + n[3:] if n.startswith("p1_") else n): b for n, b in R.bones.items() if keep(n) and n not in ("p1_face", "p1_chin")}
    for b in R.bones.values(): b["parent"] = "f_" + b["parent"][3:] if (b["parent"] or "").startswith("p1_") else b["parent"]
    R.bones["root"]["parent"] = "facing"; R.bones = {"facing": dict(parent=None, pivot=(0.0, 0.0, 0.0), bind=(0.0, 0.0, 0.0), cubes=[]), **R.bones}; R.bones["floor"]["cubes"] = []; par = "bell"
    R.dy = 0
    for j in range(7): b = R.bone(f"chain{j}", par, (0, 25 + 5 * j, 0)); par = b; R.cube(b, (-0.9, 24.5 + 5 * j, -0.45), (1.8, 5.6, 0.9), "iron", rot=(0, 90 * (j % 2), 0), pivot=(0, 25, 0))
    c = Clip(7.0); D = 1.3; c.key("body.p", (0, (0, 46, 0)), (D, (0, 0, 0), "i"), (D + 0.12, (0, -1.1, 0), "o"), (D + 0.35, (0, 0.5, 0)), (D + 0.5, (0, 0, 0)), (7.0, (0, 0, 0)))
    hits = (1.8, 2.9, 4.0, 5.1); ks = [(0, (0, 0, 0), "l"), (D, (0, 0, 0), "l")]
    for n, h in enumerate(hits):
        g = 1 if n % 2 else -1; ks += [(h - 0.16, (0, 0, 3 * g), "io"), (h, (0, 0, -2 * g), "i")] + [(h + 0.11 * (m + 1), (0.8 * g * (-1) ** m, 0, 11 * g * (-1) ** m * 0.68 ** m), "io") for m in range(6)]
    c.key("bell", *ks, (5.45, (0, 0, 0), "io"), (7.0, (0, 0, 0)))
    for k in range(HR.N):
        e = k % 2; d = 0.05 * ((k * 5) % 12) / 4
        for pn, w in (("a", 96 if e else 76), ("b", 22 if e else 24), ("c", -10 if e else -14)): c.key(f"st{k}{pn}", (0, (0, 0, 0)), (5.35 + d, (0, 0, 0)), (6.0 + d, (w * 1.1, 0, 0), "o"), (6.5, (w, 0, 0)), (7.0, (w * 1.12, 0, 0), "i"))
    c.key("chain0.p", (0, (0, 0, 0)), (5.35, (0, 0, 0)), (6.6, (0, 34, 0), "i"), (7.0, (0, 40, 0)))
    c.sway(R, [[f"f_tag{k}", f"f_tag{k}_2"] for k in range(HR.N)], most=46); return R, c, (6.2, 6.95)
MODELS = {"hr_toll": toll, "hr_burst": burst, "hr_log": log, "hr_paper": paper, "hr_silk_r": lambda: silk("r"), "hr_silk_l": lambda: silk("l"), "hr_bell": bell}

def burnt(im, n=5):
    """The same picture eaten by fire, more and more of it: holes with a glowing edge and a charred one round that."""
    t = np.asarray(im.convert("RGBA")).copy(); h, w = t.shape[:2]; r = np.random.default_rng(6); g = np.zeros((h, w))
    for s, a in ((8, 0.5), (4, 0.3), (2, 0.2)): q = r.random((h // s + 1, w // s + 1)); g += a * np.kron(q, np.ones((s, s)))[:h, :w]
    g = np.argsort(np.argsort(g, axis=None)).reshape(h, w) / g.size; o = []
    for k in range(n): v = (k + 0.7) / n; p = t.copy(); on = t[..., 3] > 0; p[on & (g < v + 0.16), :3] = (p[on & (g < v + 0.16), :3] * 0.4).astype(np.uint8); p[on & (g < v + 0.07), :3] = (236, 92, 40); p[on & (g < v + 0.03), :3] = (255, 190, 104); p[g < v, 3] = 0; o.append(Image.fromarray(p))
    return o

def write(rp, bp, bw_rp, bw_bp):
    """Into the Line Age packs, after the pattern of Bladework's own effect entities (oneblow3d.store)."""
    tight = dict(separators=(",", ":"), ensure_ascii=False); load = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8")); n = {}
    def save(o, *p): f = os.path.join(*p); os.makedirs(os.path.dirname(f), exist_ok=True); json.dump(o, open(f, "w", encoding="utf-8"), **tight)
    for name, make in MODELS.items():
        R, c, (w0, w1) = make(); png = os.path.join(rp, "textures", "entity", f"bw_{name}.png"); geo = R.build(f"geometry.bw.{name}", png, (60, 40)); im = Image.open(png); [q.save(png[:-4] + f"_t{k + 1}.png", optimize=True) for k, q in enumerate(burnt(im))]
        an = c.json(1.0); an["loop"] = "hold_on_last_frame"; an["bones"]["facing"] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}; save(geo, rp, "models", "entity", f"bw_{name}.geo.json"); save({"format_version": "1.8.0", "animations": {f"animation.bw.{name}.live": an}}, rp, "animations", f"bw_{name}.animation.json")
        e = json.loads(json.dumps(load(bw_rp, "entity", "bw_flow_river.entity.json")).replace("flow_river", name)); d = e["minecraft:client_entity"]["description"]; d["scripts"]["pre_animation"] = [x for x in d["scripts"]["pre_animation"] if "variable.skin" not in x] + [f"variable.skin = math.clamp(math.ceil((query.life_time - {w0}) / {(w1 - w0) / 5:.3f}), 0, 5);"]; save(e, rp, "entity", f"bw_{name}.entity.json")
        save({"format_version": "1.8.0", "render_controllers": {f"controller.render.bw.{name}": {"arrays": {"textures": {"Array.skin": ["Texture.default"] + [f"Texture.t{k}" for k in range(1, 6)]}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Array.skin[variable.skin]"], "ignore_lighting": True}}}, rp, "render_controllers", f"bw_{name}.render_controllers.json")
        b = json.loads(json.dumps(load(bw_bp, "entities", "flow_river.json")).replace("flow_river", name)); b["minecraft:entity"]["components"]["minecraft:timer"]["time"] = round(c.L + 0.15, 2); save(b, bp, "entities", f"bw_{name}.json"); n[name] = (len(R.bones), R.count)
    return n

if __name__ == "__main__":
    import geoview as G
    out = sys.argv[1]; want = sys.argv[2:] or list(MODELS); os.makedirs(out, exist_ok=True)
    LOOK = {"hr_toll": ((0.12, 0.3, 0.6, 1.2, 1.8, 2.05), 28, 24, 1.15, (0, 10, 0)), "hr_burst": ((0.06, 0.15, 0.3, 0.6, 1.8, 2.05), 28, 20, 2.6, (0, 14, 0)), "hr_log": ((0.4, 0.95, 1.12, 1.2, 1.4, 2.1), 62, 10, 0.95, (0, 50, -80)), "hr_paper": ((0.15, 0.4, 0.66, 0.85, 1.1, 1.6), 25, 14, 2.6, (0, 40, 0)), "hr_silk_r": ((0.05, 0.12, 0.18, 0.24, 0.4, 0.8), 20, 34, 2.4, (0, 24, -10)), "hr_silk_l": ((0.05, 0.12, 0.18, 0.24, 0.4, 0.8), 20, 34, 2.4, (0, 24, -10)), "hr_bell": ((1.0, 1.5, 1.95, 5.6, 5.95, 6.6), 25, -12, 6.5, (0, 14, 0))}
    for nm in want:
        R, c, (w0, w1) = MODELS[nm](); g = R.build("geometry.x", f"{out}/{nm}.png", (60, 40))["minecraft:geometry"][0]; im = Image.open(f"{out}/{nm}.png"); sk = [im] + burnt(im); wh = (g["description"]["texture_width"], g["description"]["texture_height"]); ts, yaw, pitch, sc, ce = LOOK[nm]; print(nm, len(R.bones), "bones", R.count, "cubes", round(R.used, 2), "of", im.size, len(json.dumps(c.json(1.0))) // 1000, "KB")
        def pic(t): p = c.pose(t); pos = p.pop("pos", {}); P, U, L = G.quads(g, p, pos); return G.shot(P, U, L, sk[int(np.clip(math.ceil((t - w0) / ((w1 - w0) / 5)), 0, 5))], wh, yaw=yaw, pitch=pitch, size=(520, 420), scale=sc, centre=ce, ss=1)
        G.cells([pic(t) for t in ts], 3).save(f"{out}/{nm}_view.png")
