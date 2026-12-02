"""The phoenix: a Minecraft-style model of small cuboids - a firebird rising, wings raised and spread, every feather a
flame: white-gold at the quill, orange along the vane, red at the tip; long tail plumes streaming down behind it.
Built with the same machinery as the water dragon and the white tiger (tools/dragon3d.py): cuboids in frames, a pixel-art
texture of swatches at five brightnesses, shading baked in. Blockbench opens the geometry as it is.

    python3 tools/phoenix3d.py out.png      # a preview from four sides
"""
import json, math, os
import numpy as np
from PIL import Image
import dragon3d as D
from dragon3d import box, chain, rod, bone, frame_of, pitch, yaw, roll, I3, sides2, X, BONES

MATS = {"core": ((255, 196, 70), (255, 222, 110), (255, 240, 165), (255, 250, 215), (255, 255, 240)),
        "gold": ((232, 124, 22), (250, 168, 36), (255, 206, 62), (255, 232, 120), (255, 246, 180)),
        "amber": ((188, 58, 10), (224, 92, 14), (250, 132, 24), (255, 172, 52), (255, 210, 100)),
        "flame": ((146, 24, 10), (188, 38, 12), (228, 62, 18), (248, 100, 30), (255, 148, 58)),
        "crimson": ((88, 8, 10), (122, 14, 12), (164, 24, 16), (200, 44, 24), (234, 80, 40)),
        "ember": ((44, 6, 10), (62, 8, 12), (88, 12, 14), (118, 20, 18), (152, 36, 24)),
        "beak": ((112, 58, 12), (156, 88, 16), (198, 128, 30), (234, 174, 60), (255, 214, 110)),
        "dark": ((20, 6, 8), (30, 8, 10), (44, 12, 12), (64, 18, 16), (64, 18, 16)),
        "eye": ((120, 220, 255), (170, 235, 255), (215, 246, 255), (255, 255, 255), (255, 255, 255))}
PALE, LIT = (), ("eye", "core")
RAMP = ("core", "gold", "amber", "flame", "crimson", "ember")

def swatch(mat, rnd):
    """A feather's vane: the base colour with barbs - thin streaks a shade lighter or darker running along it."""
    c = [np.array(v) for v in MATS[mat]]; S = D.SW; img = np.zeros((S, S, 3), np.uint8); img[:] = c[2]
    if mat in ("eye", "dark"): return img
    for _ in range(9):
        x, w, y, h = int(rnd.integers(0, S - 1)), int(rnd.integers(1, 3)), int(rnd.integers(0, S - 8)), int(rnd.integers(6, 16))
        img[y:y + h, x:x + w] = (c[2] * 0.55 + c[3 if rnd.random() < 0.6 else 1] * 0.45).astype(np.uint8)
    return img

class _as_phoenix:
    """Lends the dragon module this model's materials for the length of a build."""
    def __enter__(s): s.keep = (D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch); D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch = MATS, list(MATS), PALE, LIT, swatch
    def __exit__(s, *a): D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch = s.keep

def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def mass(b, c, s, frame=I3, mat="gold", sg=1):
    """A rounded mass: five cuboids about one centre, stepping from broad-and-low to narrow-and-tall."""
    w, h, l = s
    for fw, fh, fl in ((1.0, 0.44, 1.0), (0.93, 0.68, 1.01), (0.8, 0.86, 1.02), (0.62, 0.96, 1.01), (0.42, 1.0, 1.0)): box(b, c, (w * fw, h * fh, l * fl), frame, mat, sg)
def ramp(first, n):
    """n materials running down the flame from `first` (0 = white-hot core) towards the dark ember."""
    return tuple(RAMP[min(len(RAMP) - 1, int(round(first + k * (len(RAMP) - 1 - first) / max(1, n - 0.2))))] for k in range(n))
def feather(b, root, d, wide, L, w, first=1, sg=1, curl=3.0, bend=0.0, t=0.7, n=5, last=4.4):
    """One feather, a tongue of flame: a thin vane of n cuboids, broadest a third of the way out and pointed at the tip,
    hot at the quill and cooling to red at the tip."""
    sh = np.array([0.8, 1.0, 0.92, 0.7, 0.42, 0.24][:n]); ln = np.array([0.24, 0.26, 0.24, 0.2, 0.16, 0.12][:n]); ln = ln / ln.sum() * L * 1.22
    mats = tuple(RAMP[min(len(RAMP) - 1, int(round(first + k * (last - first) / (n - 1))))] for k in range(n))
    chain(b, root, d, wide, sh * w, np.full(n, t), ln, curl, bend, mats, sg=sg)

def assemble():
    BONES.clear(); rnd = np.random.default_rng(8)
    bone("phoenix", None, (0, 0, 0)); B = bone("body", "phoenix", (0, 46, 0))
    ax = unit((0, 0.82, -0.57)); up = unit((0, 0.57, 0.82)); Fb = frame_of(ax, (1, 0, 0)); C = np.array([0.0, 46.0, 0.0])            # the body's axis runs up and forward: it is rising
    # the body: a deep breast, tapering to the rump; scale-like feathers lying down it, hot at the breast
    mass(B, C + ax * 4, (10.5, 10, 13), Fb, "gold"); mass(B, C - ax * 5, (8.6, 8.4, 12), Fb, "amber"); mass(B, C - ax * 12, (6, 6, 8), Fb, "flame")
    box(B, C + ax * 5 - up * 4.6, (7, 2.4, 9), Fb, "core")                                                                               # the breast glows
    for row in range(6):                                                                                                                # rows of small feathers down the breast and flanks
        s = 7 - row * 3.4; k = 4 - abs(row - 1.5) * 0.3
        for j in range(-2, 3):
            a = j * 0.5; out = unit(np.array([math.sin(a), 0, 0]) - up * math.cos(a)); root = C + ax * s + out * (4.6 - row * 0.25) + np.array([0, 0, 0])
            feather(B, root, unit(-ax * 0.9 + out * 0.35), np.cross(ax, out), 5.2, 2.6, first=0.6 + row * 0.45, n=3, t=0.6, last=2.2 + row * 0.5)
    for row in range(4):                                                                                                                # and down the back
        s = 6 - row * 4.2
        for j in (-1, 0, 1): out = unit(np.array([j * 0.5, 0, 0]) + up); feather(B, C + ax * s + out * 4.4, unit(-ax + out * 0.3), (1, 0, 0), 6, 3.0, first=1.2 + row * 0.5, n=3, t=0.6, last=3 + row * 0.4)
    # the neck: an S rising from the breast; the head turned a little down, hooked beak, a crest of flames swept back
    N = bone("neck", B, C + ax * 9); path = [C + ax * 8, (0, 58.5, -8.5), (0, 63.5, -10.5), (0, 68, -9.5), (0, 71, -7.5)]
    rod(N, path, 7, (7.0, 4.4), (7.0, 4.6), (1, 0, 0), ("gold", "gold", "gold", "core", "gold", "gold", "gold"))
    for k, p in enumerate(D.spline(path, 6)[1:5]):                                                                                    # hackles down the back of the neck
        for sx in (-1, 0, 1): feather(N, p + np.array([sx * 1.4, 0.4, 2.2]), (sx * 0.25, -0.5, 0.85), (1, 0, 0), 5.5 - k * 0.3, 2.2, first=1.4, n=3, t=0.5, last=3.4)
    H = bone("head", N, (0, 71, -7.5), (12, 0, 0)); hc = np.array([0.0, 72.5, -10.0])
    mass(H, hc, (5.8, 5.6, 7.2), I3, "gold"); box(H, hc + [0, -0.4, -3.6], (4.2, 4.2, 2.4), I3, "gold"); box(H, hc + [0, 1.9, -1.0], (4.4, 2.0, 5.0), I3, "core")
    box(H, hc + [0, 0.3, -6.0], (2.2, 1.8, 4.4), pitch(-12), "beak"); box(H, hc + [0, 0.6, -5.4], (1.2, 1.6, 3.6), pitch(-12), "gold"); box(H, hc + [0, -0.5, -8.7], (1.5, 1.5, 2.6), pitch(-44), "beak"); box(H, hc + [0, -1.9, -9.6], (0.9, 1.5, 0.9), pitch(-78), "dark")       # the upper beak, hooked
    box(H, hc + [0, -1.5, -5.8], (1.9, 1.0, 3.6), pitch(8), "beak"); box(H, hc + [0, 1.2, -4.9], (2.6, 0.5, 1.6), pitch(-10), "amber")                                                                      # the lower; the cere
    def face(sg, n):
        box(H, hc + [2.95, 0.7, -2.4], (0.4, 1.5, 2.2), I3, "eye", sg); box(H, hc + [3.05, 0.7, -2.7], (0.4, 0.9, 0.9), I3, "dark", sg)           # a bright eye,
        box(H, hc + [2.95, 1.75, -2.2], (0.5, 0.6, 3.4), pitch(-12), "crimson", sg); box(H, hc + [3.0, -0.3, -1.2], (0.4, 0.5, 3.6), pitch(16), "flame", sg)       # under a fierce red brow; a streak behind it
        feather(H, hc + [2.2, -1.0, 2.2], (0.45, -0.35, 1), (0, 1, 0), 7.5, 2.6, first=1.2, sg=sg, n=4, t=0.5)                                      # cheek plumes
    sides2(face)
    for k, (sx, L, rise) in enumerate(((0, 17, 0.62), (-1.4, 14, 0.42), (1.4, 14, 0.42), (-2.4, 10.5, 0.2), (2.4, 10.5, 0.2), (0, 11, 0.95))):     # the crest
        feather(H, hc + [sx, 2.4, 0.6 + abs(sx) * 0.4], (sx * 0.14, rise, 1), (1, 0, 0), L, 2.6, first=0.4, n=5, t=0.6, curl=0, bend=-7 if k else -9)
    # the wings: raised high and spread. Along the arm, layer on layer: long flight feathers fanning from straight down at the
    # shoulder to straight up at the tip, coverts half their length over them, and small hot feathers over the bones
    def wing(sg, n):
        S, E, Wr, T = np.array([4.0, 53.0, -1.0]), np.array([17.0, 61.0, -5.0]), np.array([29.0, 73.0, -8.5]), np.array([33.5, 84.0, -6.0])
        wa = bone(f"wing{n}", B, X(sg, S)); wb = bone(f"wingB{n}", wa, X(sg, E)); wc = bone(f"wingC{n}", wb, X(sg, Wr))
        rod(wa, [S, E], 3, (5.6, 4.6), (4.6, 3.8), (0, 0, 1), "gold", sg=sg); rod(wb, [E, Wr], 3, (4.6, 3.6), (3.8, 3.0), (0, 0, 1), "gold", sg=sg); rod(wc, [Wr, T], 3, (3.6, 2.0), (3.0, 1.6), (0, 0, 1), "amber", sg=sg)
        box(wa, S + [0.5, -1, 0], (7, 7, 5), roll(-30), "gold", sg)                                                                     # the shoulder
        def at(u):                                                                        # a point along the arm, 0 at the shoulder, 1 at the wrist, 2 at the tip
            return (S + (E - S) * u * 2) if u < 0.5 else (E + (Wr - E) * (u - 0.5) * 2) if u < 1 else Wr + (T - Wr) * (u - 1)
        NF = 19
        for i in range(NF):
            u = 2.0 * i / (NF - 1); th = math.radians(-82 + 170 * (u / 2) ** 0.9 + float(rnd.uniform(-3, 3))); b = wa if u < 0.5 else wb if u < 1 else wc
            d = np.array([math.cos(th), math.sin(th), 0.34]); wd = np.array([-math.sin(th), math.cos(th), 0.0]); p = at(u)
            L = (17 + 13 * math.sin(min(1.0, u / 1.5) * math.pi / 2) - 6 * max(0, u - 1.5)) * float(rnd.uniform(0.92, 1.06))
            feather(b, p + [0, 0, 1.3 + 0.05 * i], d, wd, L, 4.6, first=1.3, sg=sg, n=6, curl=-2.2, bend=-5.5, last=4.6)                              # flight feathers (behind)
            feather(b, p + [0, 0, 0.1], d + [0, 0, -0.1], wd, L * 0.56, 4.2, first=0.8, sg=sg, n=4, curl=-2, bend=-4, last=3.0)                    # coverts
            if i % 2 == 0: feather(b, p + [0, 0, -1.2], d + [0, 0, -0.22], wd, L * 0.3, 3.6, first=0.0, sg=sg, n=3, curl=0, last=1.6)     # small coverts, white-hot
        for i in range(5):                                                                # a few loose flames trailing off the hind edge by the body
            th = math.radians(-96 - i * 7); feather(wa, S + [1.0 + i * 0.6, -2 - i * 0.4, 2.2], (math.cos(th), math.sin(th), 0.3), (-math.sin(th), math.cos(th), 0), 13 + i * 2.2, 3.4, first=1.6, sg=sg, n=5, curl=3)
    sides2(wing)
    # the legs: feathered thighs, golden shanks, talons curled
    def leg(sg, n):
        Hp = np.array([3.0, 41.0, 4.0]); K = np.array([3.6, 34.5, 2.0]); A = np.array([3.6, 28.0, 4.6])
        l = bone(f"leg{n}", B, X(sg, Hp)); mass(l, (Hp + K) / 2, (4.6, 5.2, 8.6), frame_of(K - Hp, (1, 0, 0)), "amber", sg)
        for j in range(3): feather(l, K + [(j - 1) * 1.2, 1.6, 0.6], ((j - 1) * 0.15, -1, 0.35), (1, 0, 0), 5, 2.2, first=2, sg=sg, n=3, t=0.5)
        s = bone(f"shank{n}", l, X(sg, K)); rod(s, [K, A], 3, (1.7, 1.5), (1.7, 1.5), (1, 0, 0), "beak", sg=sg)
        f = bone(f"foot{n}", s, X(sg, A)); box(f, A + [0, -0.4, 0], (2.2, 1.6, 2.2), I3, "beak", sg)
        for a_, ln in ((-28, 4.6), (0, 5.2), (28, 4.6), (180, 3.4)):
            dd = np.array([math.sin(math.radians(a_)), -0.55, -math.cos(math.radians(a_))])
            chain(f, A + [0, -0.6, 0], dd, (0, -1, 0), (1.1, 0.9, 0.6), (1.1, 0.9, 0.6), (ln * 0.45, ln * 0.35, ln * 0.4), 34, 0, ("beak", "beak", "dark"), sg=sg)
    sides2(leg)
    # the tail: long plumes streaming down and behind, each a ribbon of flame; the middle ones longest, ending in an eye of fire
    R = C - ax * 14
    for i, sx in enumerate((-3, -2, -1, 0, 1, 2, 3)):
        a = abs(sx); t = bone(f"plume{i}", B, R + [sx * 0.9, 0, 0]); Lh = 1 - a * 0.1; sw = float(rnd.uniform(-2.5, 2.5))
        path = [R + [sx * 0.9, 0, 0], R + [sx * 2.6, -9 * Lh, 6], (sx * 5.4 + sw, 21 - 2 * a, 15 + a), (sx * 7.6 - sw, 11.5 + a, 20.5 - a * 0.5), (sx * 9.2 + sw * 2, 4.5 + a * 1.6, 17 - a), (sx * 9.8 + sw * 3, 6.5 + a * 2.4, 9.5 - a)]
        n_ = 12; mats = tuple(RAMP[min(5, int(round(1 + k * 3.4 / (n_ - 1))))] for k in range(n_))
        P = rod(t, path, n_, (5.4 - a * 0.4, 2.2), (1.0, 0.6), (1, 0, 0), mats)
        rod(t, path, n_, (1.1, 0.5), (1.5, 0.9), (1, 0, 0), tuple(RAMP[min(5, int(round(k * 2.6 / (n_ - 1))))] for k in range(n_)))        # the shaft, hotter than the vane
        for k in range(2, n_ - 1, 2):                                                                                                  # barbs licking off it to either side
            d = unit(P[k + 1] - P[k]); side = unit(np.cross(d, (0, 0, 1)) + [1e-6, 0, 0])
            for s2 in (1, -1): feather(t, P[k], unit(d * 0.75 + side * s2 * 0.66), side * -s2, 8.0 - k * 0.2, 2.6, first=1.6 + k * 0.22, n=3, t=0.5, curl=4, last=4.6)
        if a <= 1:
            e = P[-1]; d = unit(P[-1] - P[-2]); Fe = frame_of(d, (1, 0, 0))
            box(t, e + d * 1.5, (5.6, 0.9, 6.4), Fe, "flame"); box(t, e + d * 1.6, (3.8, 1.1, 4.4), Fe, "gold"); box(t, e + d * 1.7, (2.0, 1.3, 2.4), Fe, "core"); box(t, e + d * 5.2, (2.4, 0.8, 3.0), Fe, "crimson")
    return BONES

def animation():
    T = "query.life_time"; bones = {"body": {"position": [0, f"math.sin({T} * 150) * 1.6", 0], "rotation": [f"math.sin({T} * 150 + 60) * 3", 0, 0]},
             "neck": {"rotation": [f"math.sin({T} * 150 + 120) * 4", f"math.sin({T} * 70) * 6", 0]}, "head": {"rotation": [f"12 + math.sin({T} * 150 + 170) * 5", f"math.sin({T} * 70 + 40) * 8", 0]}}
    for n, s in (("L", 1), ("R", -1)):
        bones[f"wing{n}"] = {"rotation": [0, f"{s} * math.sin({T} * 150 - 40) * 6", f"{-s} * (math.sin({T} * 150) * 22 - 6)"]}
        bones[f"wingB{n}"] = {"rotation": [0, 0, f"{-s} * (math.sin({T} * 150 - 55) * 16)"]}
        bones[f"wingC{n}"] = {"rotation": [0, 0, f"{-s} * (math.sin({T} * 150 - 110) * 14)"]}
        bones[f"leg{n}"] = {"rotation": [f"math.sin({T} * 150 + 30) * 6", 0, 0]}
    for i in range(7): bones[f"plume{i}"] = {"rotation": [f"math.sin({T} * 150 - {60 + i * 23}) * 7", f"math.sin({T} * 95 - {i * 51}) * 6", f"math.sin({T} * 120 - {i * 37}) * 4"]}
    return {"format_version": "1.8.0", "animations": {"animation.bw.phoenix.fly": {"loop": True, "bones": bones}}}

def build():
    with _as_phoenix():
        assemble(); tex = D.texture(); rest = D._rest(); bones = []; n = 0
        for name, b in BONES.items():
            d = {"name": name, "pivot": [round(float(v), 3) for v in b["pivot"]]}
            if b["parent"]: d["parent"] = b["parent"]
            if any(b["rot"]): d["rotation"] = list(b["rot"])
            cubes = []
            for q in b["cubes"]:
                n += 1; q["faces"] = D.faces(q, rest[name], n); r = D.euler(q["F"])
                e = {"origin": [round(float(v), 3) for v in q["c"] - q["s"] / 2], "size": [round(float(v), 3) for v in q["s"]], "uv": {nm: {"uv": [u, v], "uv_size": [fw, fh]} for nm, (u, v, fw, fh), _ in q["faces"]}}
                if any(abs(v) > 0.01 for v in r): e["pivot"] = [round(float(v), 3) for v in q["c"]]; e["rotation"] = r
                cubes.append(e)
            if cubes: d["cubes"] = cubes
            bones.append(d)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.bw.phoenix", "texture_width": D.TEX_W, "texture_height": D.TEX_H,
           "visible_bounds_width": 9, "visible_bounds_height": 8, "visible_bounds_offset": [0, 3, 0]}, "bones": bones}]}
    build.cubes = n
    return Image.fromarray(tex, "RGBA"), geo, animation()

def write(rp, blockbench=None):
    tex, geo, anim = build()
    for sub in ("models/entity", "textures/entity", "animations"): os.makedirs(os.path.join(rp, sub), exist_ok=True)
    tex.save(os.path.join(rp, "textures", "entity", "bw_phoenix.png")); json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_phoenix.geo.json"), "w"), separators=(",", ":"))
    json.dump(anim, open(os.path.join(rp, "animations", "bw_phoenix.animation.json"), "w"), indent=1)
    if blockbench:
        os.makedirs(blockbench, exist_ok=True); tex.save(os.path.join(blockbench, "phoenix.png"))
        json.dump(geo, open(os.path.join(blockbench, "phoenix.geo.json"), "w"), indent=1); json.dump(anim, open(os.path.join(blockbench, "phoenix.animation.json"), "w"), indent=1)
    return build.cubes

def preview(path):
    tex, _, _ = build()
    with _as_phoenix(): V, UV, Q = D.posed({})
    mid = np.array([0.0, 46.0, 6.0]); bg = (14, 6, 8)
    a = D.render(V, UV, Q, tex, 150, 6, 6.6, (1000, 760), mid); b = D.render(V, UV, Q, tex, 90, 2, 6.6, (1000, 760), mid)
    c = D.render(V, UV, Q, tex, 180, 0, 6.6, (1000, 760), mid); d = D.render(V, UV, Q, tex, 160, 8, 17, (1000, 760), np.array([0.0, 68.0, -6.0]))
    out = Image.new("RGB", (2000, 1520), bg)
    for im, xy in ((a, (0, 0)), (b, (1000, 0)), (c, (0, 760)), (d, (1000, 760))): out.paste(im, xy)
    out.save(path)

if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "phoenix_preview.png"); print(build.cubes, "cubes,", len(BONES), "bones")
