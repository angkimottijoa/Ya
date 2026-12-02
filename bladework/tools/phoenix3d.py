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
        "gold": ((240, 120, 12), (255, 160, 20), (255, 196, 40), (255, 224, 96), (255, 244, 170)),
        "amber": ((176, 40, 6), (214, 66, 8), (246, 100, 12), (255, 140, 30), (255, 184, 70)),
        "flame": ((128, 12, 8), (172, 22, 10), (216, 38, 12), (240, 70, 20), (255, 116, 40)),
        "crimson": ((76, 4, 10), (110, 8, 12), (150, 14, 16), (188, 28, 20), (224, 56, 30)),
        "ember": ((44, 6, 10), (62, 8, 12), (88, 12, 14), (118, 20, 18), (152, 36, 24)),
        "beak": ((206, 74, 10), (238, 112, 16), (255, 158, 30), (255, 200, 70), (255, 232, 140)),
        "dark": ((20, 6, 8), (30, 8, 10), (44, 12, 12), (64, 18, 16), (64, 18, 16)),
        "eye": ((255, 214, 90), (255, 236, 150), (255, 248, 205), (255, 255, 240), (255, 255, 255))}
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

def ribbon(b, path, n, wmax, mats, t=(1.0, 0.6), w0=2.2):
    """A tail plume: a ribbon of flame along a curve, narrow at the root, swelling to its widest two thirds of the way down, then drawn to a point."""
    P = D.spline(path, n + 1)
    for k in range(n):
        f = k / (n - 1); w = w0 + (wmax - w0) * math.sin(math.pi * min(1.0, f / 0.68) / 2) if f < 0.68 else wmax * max(0.16, 1 - ((f - 0.68) / 0.32) ** 1.4)
        d = P[k + 1] - P[k]; box(b, (P[k] + P[k + 1]) / 2, (w, t[0] + (t[1] - t[0]) * f, np.linalg.norm(d) * 1.2), frame_of(d, (1, 0, 0)), mats[min(k, len(mats) - 1)])
    return P

def assemble():
    BONES.clear(); rnd = np.random.default_rng(8)
    bone("phoenix", None, (0, 0, 0)); B = bone("body", "phoenix", (0, 46, 0))
    ax = unit((0, 0.82, -0.57)); up = unit((0, 0.57, 0.82)); Fb = frame_of(ax, (1, 0, 0)); C = np.array([0.0, 46.0, 0.0])            # the body's axis runs up and forward: it is rising
    # the body: a raptor's teardrop - a deep keeled breast, broad at the shoulders, tapering to the vent - clad in rows of
    # small overlapping feathers, white-hot at the throat and cooling to red at the vent
    mass(B, C + ax * 4.5, (13.5, 14, 13), Fb, "gold"); mass(B, C - ax * 4.5, (11, 11, 12), Fb, "amber"); mass(B, C - ax * 12, (7, 7, 9), Fb, "flame")
    mass(B, C + ax * 6 - up * 4.2, (8, 7, 10), Fb, "gold")                                                                             # the keel of the breast
    for row in range(8):
        s = 9.5 - row * 3.0; rad = (6.6, 7.4, 7.6, 7.0, 6.2, 5.4, 4.4, 3.4)[row]; first = 0.2 + row * 0.5
        for j in range(-4, 5):
            a = j * 0.62 + (row % 2) * 0.31; out = unit(math.sin(a) * np.array([1.0, 0, 0]) - math.cos(a) * up)
            deep = 1.0 + 0.35 * max(0, math.cos(a))                                                                                    # (deeper in front: the keel)
            feather(B, C + ax * s + out * rad * deep * 0.92, unit(-ax * 0.86 + out * 0.5), np.cross(ax, out), 5.6, 3.2, first=first, n=3, t=0.7, last=first + 1.6, curl=0)
    # the neck: an S rising from the breast, tapering, clad in hackles; the head broader than the neck, with a brow, cheeks,
    # a long hooked beak, and a crest of flames swept back
    N = bone("neck", B, C + ax * 9); path = [C + ax * 8.5, (0, 59, -9.5), (0, 64.5, -11.5), (0, 69, -10.5), (0, 72, -8.5)]
    rod(N, path, 8, (7.6, 3.8), (7.6, 4.0), (1, 0, 0), ("gold", "gold", "gold", "core", "core", "gold", "gold", "gold"))
    PN = D.spline(path, 8)
    for k in range(1, 7):                                                                                                              # hackles all round the neck, longest behind
        p = PN[k]; d = unit(PN[k] - PN[k + 1]); r = 3.4 - k * 0.3
        for a in (-2.4, -1.5, -0.6, 0.6, 1.5, 2.4, 3.14):
            out = np.array([math.sin(a), 0, -math.cos(a)]); feather(N, p + out * r, unit(d + out * 0.42), np.cross(d, out), 5.2 if abs(a) > 2 else 4.0, 2.4, first=0.0 + k * 0.15, n=3, t=0.5, last=0.9 + k * 0.22, curl=0)
    H = bone("head", N, (0, 72, -8.5), (14, 0, 0)); hc = np.array([0.0, 73.5, -11.0])
    mass(H, hc, (6.6, 5.8, 7.4), I3, "gold"); box(H, hc + [0, -0.3, -3.9], (4.6, 4.4, 2.6), I3, "gold"); box(H, hc + [0, 0.0, -5.4], (3.2, 3.2, 1.8), I3, "gold"); box(H, hc + [0, 2.0, -0.8], (4.6, 2.0, 5.4), I3, "core")
    box(H, hc + [0, 0.5, -7.6], (2.0, 1.7, 5.2), pitch(-12), "beak"); box(H, hc + [0, 1.25, -7.0], (0.9, 0.6, 4.4), pitch(-12), "core")             # the upper beak: long, a pale ridge,
    box(H, hc + [0, -0.5, -10.4], (1.5, 1.5, 2.4), pitch(-46), "beak"); box(H, hc + [0, -1.75, -11.2], (0.9, 1.5, 0.9), pitch(-80), "crimson")      # hooked down to a red point
    box(H, hc + [0, -1.2, -7.0], (1.5, 0.8, 4.0), pitch(6), "beak"); box(H, hc + [0, 1.3, -5.8], (2.6, 0.6, 1.6), pitch(-12), "amber")              # the lower, thinner; the cere
    def face(sg, n):
        box(H, hc + [3.25, 0.6, -2.6], (0.4, 1.4, 2.0), I3, "eye", sg); box(H, hc + [3.35, 0.6, -2.9], (0.4, 0.8, 0.8), I3, "dark", sg)            # a glowing eye
        box(H, hc + [3.0, 1.7, -2.6], (1.2, 0.9, 3.8), pitch(-14), "gold", sg); box(H, hc + [3.3, 1.55, -2.4], (0.5, 0.6, 3.6), pitch(-14), "crimson", sg)      # under a brow ledge, lined in red
        box(H, hc + [3.3, -0.5, -1.2], (0.4, 0.5, 3.8), pitch(18), "flame", sg); box(H, hc + [2.6, -1.2, -1.6], (1.6, 2.6, 3.4), I3, "gold", sg)               # a streak behind it; the cheek
        for k in range(2): feather(H, hc + [2.6, -1.0 - k * 1.2, 2.0], (0.5, -0.3 - k * 0.3, 1), (0, 1, 0), 7.5 - k, 2.6, first=1.0, sg=sg, n=4, t=0.5, last=3.6)     # cheek plumes
    sides2(face)
    for k, (sx, L, rise, zz) in enumerate(((0, 19, 0.6, 0.6), (-1.5, 15, 0.42, 1.0), (1.5, 15.5, 0.4, 1.0), (-2.5, 11, 0.16, 1.8), (2.5, 11.5, 0.18, 1.8), (0, 12, 1.05, -0.6), (-1.0, 9, 0.85, -1.2), (1.0, 8, 0.8, -1.2))):   # the crest
        feather(H, hc + [sx, 2.5, zz], (sx * 0.16, rise, 1), (1, 0, 0), L, 2.4, first=0.3, n=6, t=0.6, curl=0, bend=-8, last=4.2)
    # the wings: raised high and cupped - the arm swept back from the shoulder, the hand reaching forward and up. Three tiers:
    # long primaries splayed from the hand, shorter secondaries along the arm, and two rows of coverts stepping forward over
    # the bones, so that from the side the wing is a curved surface with depth
    def wing(sg, n):
        S, E, Wr, T = np.array([5.5, 54.0, 1.0]), np.array([17.5, 62.0, 8.0]), np.array([29.0, 74.0, 6.0]), np.array([34.0, 86.0, -2.0])
        wa = bone(f"wing{n}", B, X(sg, S)); wb = bone(f"wingB{n}", wa, X(sg, E)); wc = bone(f"wingC{n}", wb, X(sg, Wr))
        rod(wa, [S, E], 3, (5.6, 4.6), (4.6, 3.8), (0, 0, 1), "gold", sg=sg); rod(wb, [E, Wr], 3, (4.6, 3.6), (3.8, 3.0), (0, 0, 1), "gold", sg=sg); rod(wc, [Wr, T], 3, (3.6, 2.0), (3.0, 1.6), (0, 0, 1), "gold", sg=sg)
        mass(B, S + [-0.5, -1.5, 0.5], (9, 9, 9), roll(-30), "gold", sg)                                                                 # the shoulder
        def at(u): return (S + (E - S) * u * 2) if u < 0.5 else (E + (Wr - E) * (u - 0.5) * 2) if u < 1 else Wr + (T - Wr) * (u - 1)
        NS, NP = 12, 10
        for i in range(NS + NP):
            prim = i >= NS; u = (i / NS) if not prim else 1 + (i - NS) / (NP - 1); b = wa if u < 0.5 else wb if u < 1 else wc
            th = math.radians((-84 + 86 * u ** 1.1) if not prim else (6 + 84 * (u - 1) ** 0.9)) + math.radians(float(rnd.uniform(-3, 3)))
            back = 0.55 - 0.3 * min(1.0, u)                                                                                               # how far the feather trails behind the wing's plane
            d = np.array([math.cos(th), math.sin(th), back]); wd = np.array([-math.sin(th), math.cos(th), 0.0]); p = at(u)
            L = ((15 + 7 * u) if not prim else (25 + 8 * math.sin((u - 1) * math.pi * 0.7))) * float(rnd.uniform(0.88, 1.08))
            feather(b, p + [0, 0, 1.6], d, wd, L, 3.6 if prim else 4.8, first=1.2, sg=sg, n=6, curl=-2.2, bend=-6, last=4.5)              # flight feathers (behind)
            feather(b, p + [0, 0, 0.0], d + [0, 0, -0.2], wd, L * (0.5 if prim else 0.6), 4.2, first=0.7, sg=sg, n=4, curl=-2, bend=-5, last=3.0)     # greater coverts
            feather(b, p + [0, 0, -1.6], d + [0, 0, -0.42], wd, L * 0.3, 3.8, first=0.0, sg=sg, n=3, curl=0, bend=-4, last=1.7)            # lesser coverts, white-hot
            ar = unit(at(min(2.0, u + 0.1)) - at(min(2.0, u + 0.1) - 0.1)); feather(b, p + [0, 0, -2.6], unit(ar * 0.5 + d * 0.5 + [0, 0, -0.35]), wd, 4.2, 2.6, first=0.0, sg=sg, n=2, t=0.6, last=0.8, curl=0)     # the leading edge
        for i in range(6):                                                                # loose flames trailing off the hind edge by the body
            th = math.radians(-94 - i * 6); feather(wa, S + [0.5 + i * 0.5, -3 - i * 0.5, 3.0 + i * 0.6], (math.cos(th), math.sin(th), 0.5), (-math.sin(th), math.cos(th), 0), 13 + i * 2.4, 3.6, first=1.5, sg=sg, n=5, curl=3, bend=-3)
    sides2(wing)
    # the legs: feathered thighs like trousers, short strong shanks, talons spread and reaching
    def leg(sg, n):
        Hp = np.array([3.6, 41.5, 3.0]); K = np.array([4.4, 35.0, -1.5]); A = np.array([4.6, 29.5, -0.5])
        l = bone(f"leg{n}", B, X(sg, Hp)); mass(l, (Hp + K) / 2, (6.0, 6.6, 9.5), frame_of(K - Hp, (1, 0, 0)), "amber", sg)
        dk = unit(K - Hp)
        for a in np.arange(0, 6.2, 0.9):
            out = np.array([math.cos(a), 0, math.sin(a)]); feather(l, (Hp + K) / 2 + out * 2.6 + dk * 0.5, unit(dk + out * 0.3), np.cross(dk, out), 7.0, 3.0, first=2.2, sg=sg, n=3, t=0.5, last=4.2, curl=0)
        s = bone(f"shank{n}", l, X(sg, K)); rod(s, [K, A], 3, (2.2, 1.9), (2.2, 1.9), (1, 0, 0), "beak", sg=sg)
        f = bone(f"foot{n}", s, X(sg, A)); box(f, A + [0, -0.4, 0], (2.8, 2.0, 2.8), I3, "beak", sg)
        for a_, ln in ((-30, 6.0), (0, 6.8), (30, 6.0), (180, 4.6)):
            dd = np.array([math.sin(math.radians(a_)), -0.5, -math.cos(math.radians(a_))])
            chain(f, A + [0, -0.6, 0], dd, (0, -1, 0), (1.5, 1.2, 0.9, 0.5), (1.5, 1.2, 0.9, 0.5), (ln * 0.36, ln * 0.3, ln * 0.26, ln * 0.26), 30, 0, ("beak", "beak", "crimson", "ember"), sg=sg)
    sides2(leg)
    # the tail: seven plumes of different lengths streaming down and behind in long S-curves, fanned in width and in depth; each a
    # ribbon of flame with a hot shaft, widening and then drawn to a point that flicks outward
    R = C - ax * 14
    for i, sx in enumerate((-3, -2, -1, 0, 1, 2, 3)):
        a = abs(sx); t_ = bone(f"plume{i}", B, R + [sx * 0.8, 0, 0]); Lk = (1.0, 0.86, 0.7, 0.52)[a]; sgn = (1 if sx >= 0 else -1) * (1 if i % 2 else -1); ph = float(rnd.uniform(0, 1.5))
        def pt(t):
            return np.array([sx * (0.8 + 7.5 * t ** 0.8) + sgn * 3.6 * math.sin(t * math.pi * 1.7 + ph) * t, R[1] - 58 * Lk * t + (9 * t ** 6 if a else 0), R[2] + 4 + (22 - a * 2.5) * t * (1.25 - 0.5 * t) + a * 3.0 * t])
        path = [pt(t) for t in np.linspace(0, 1, 7)]; path[-1] = path[-1] + [sx * 1.6 + sgn * 2.5, 3.5, 2.0]; n_ = 15
        mats = ("core", "gold", "gold", "amber", "amber", "amber", "flame", "flame", "flame", "flame", "crimson", "flame", "amber", "gold", "core")
        P = ribbon(t_, path, n_, 6.6 - a * 0.7, mats)
        rod(t_, path, n_, (1.2, 0.5), (1.6, 0.9), (1, 0, 0), ("core",) * 4 + ("gold",) * 5 + ("amber",) * 3 + ("gold",) * 3)             # the shaft, hotter than the vane
        for k in range(3, n_ - 2, 2):                                                                                                  # tongues of flame licking off its edges
            d = unit(P[k + 1] - P[k]); side = unit(np.cross(d, (0, 0, 1)) + [1e-6, 0, 0])
            for s2 in (1, -1): feather(t_, P[k] + side * s2 * 1.6, unit(d * 0.8 + side * s2 * 0.6), side * -s2, 7.5 - abs(k - 8) * 0.3, 2.6, first=1.4 + k * 0.2, n=3, t=0.5, curl=5, last=3.6)
    lo = min(float((q["c"][1] - np.abs(q["F"] @ (q["s"] / 2)).max())) for b in BONES.values() for q in b["cubes"]); lift = 3.0 - lo            # it hovers: its lowest plume just clear of the ground
    for b in BONES.values():
        if b["parent"]: b["pivot"] = b["pivot"] + [0, lift, 0]
        for q in b["cubes"]: q["c"] = q["c"] + [0, lift, 0]
    assemble.lift = lift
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
           "visible_bounds_width": 10, "visible_bounds_height": 12, "visible_bounds_offset": [0, 5, 0]}, "bones": bones}]}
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
    tex, _, _ = build(); lift = assemble.lift
    with _as_phoenix(): V, UV, Q = D.posed({})
    mid = np.array([0.0, 44.0 + lift * 0.45, 8.0]); bg = (14, 6, 8); k = 4.6
    a = D.render(V, UV, Q, tex, 150, 6, k, (1000, 800), mid); b = D.render(V, UV, Q, tex, 90, 2, k, (1000, 800), mid)
    c = D.render(V, UV, Q, tex, 180, 0, k, (1000, 800), mid); d = D.render(V, UV, Q, tex, 150, 8, 15, (1000, 800), np.array([0.0, 68.0 + lift, -6.0]))
    out = Image.new("RGB", (2000, 1600), bg)
    for im, xy in ((a, (0, 0)), (b, (1000, 0)), (c, (0, 800)), (d, (1000, 800))): out.paste(im, xy)
    out.save(path)

def flight(path, frames=12, size=(600, 700)):
    """The phoenix in flight, as a looping picture: on the left it rises, beating its wings; on the right it flies, seen from the
    side. Around it the fire the game adds with particles: an aura behind, flames streaming off wings and tail, embers."""
    tex, _, _ = build(); lift = assemble.lift; W, H = size; BG = np.array((10, 16, 36)); night = np.array((9, 4, 8), float)
    rnd = np.random.default_rng(3); out = []
    def pose(ph, glide):
        s_ = lambda a: math.sin(ph + math.radians(a)); P = {"neck": (s_(120) * 4, 0, 0), "head": (s_(170) * 5, 0, 0)}
        amp = 26 if not glide else 34
        for n, sg in (("L", 1), ("R", -1)):
            P[f"wing{n}"] = (0, sg * s_(-40) * 6, -sg * (s_(0) * amp - (6 if not glide else -34))); P[f"wingB{n}"] = (0, 0, -sg * s_(-55) * 16); P[f"wingC{n}"] = (0, 0, -sg * s_(-110) * 14); P[f"leg{n}"] = (s_(30) * 6, 0, 0)
        for i in range(7): P[f"plume{i}"] = (s_(-60 - i * 23) * 7 + (-8 if glide else 0), s_(-i * 51) * 6, s_(-i * 37) * 4)
        if glide: P["body"] = (46, 0, 0); P["neck"] = (-34 + s_(120) * 4, 0, 0)
        return P
    views = ((False, 155, 8, 3.9, np.array([0.0, 46 + lift * 0.42, 8.0])), (True, 100, 6, 3.9, np.array([0.0, 44 + lift, 22.0])))
    seeds = [dict(u=rnd.random(), ph=rnd.random(), sp=int(rnd.integers(1, 3)), dx=rnd.uniform(-1, 1), sz=rnd.uniform(0.6, 1.5)) for _ in range(260)]
    embers = [dict(x=rnd.random(), ph=rnd.random(), sp=int(rnd.integers(1, 3)), w=rnd.uniform(-1, 1), sz=int(rnd.integers(2, 5))) for _ in range(90)]
    def heat(v):                                                                        # a flame's colour through its life: white-gold, orange, red, gone
        stops = ((0.0, (255, 246, 190)), (0.2, (255, 200, 60)), (0.45, (255, 110, 20)), (0.75, (200, 30, 12)), (1.0, (60, 6, 8)))
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if v <= b: f = (v - a) / (b - a); return np.array(ca) * (1 - f) + np.array(cb) * f
        return np.array(stops[-1][1])
    for k in range(frames):
        ph = 2 * math.pi * k / frames; frame = np.zeros((H, W * 2, 3), float)
        for vi, (glide, yw, pt, sc, mid) in enumerate(views):
            with _as_phoenix(): V, UV, Q = D.posed(pose(ph, glide))
            im = np.asarray(D.render(V, UV, Q, tex, yw, pt, sc, (W, H), mid).convert("RGB")).astype(float); mask = np.abs(im - BG).sum(-1) > 12
            yy, xx = np.mgrid[0:H, 0:W]; ys, xs = np.nonzero(mask); cx, cy = xs.mean(), ys.mean()
            back = np.zeros((H, W, 3), float) + night
            r = np.hypot((xx - cx) / (W * 0.62), (yy - cy) / (H * 0.6)); glow = np.clip(1 - r, 0, 1) ** 2.2                             # the aura: a great glow behind it,
            back += glow[..., None] * np.array((150, 46, 8)) * (0.85 + 0.15 * math.sin(ph))
            for j in range(14):                                                                                                         # rays of light breaking from it,
                a = j * math.tau / 14 + 0.2 * math.sin(ph + j); d = np.abs(np.cos(a) * (yy - cy) - np.sin(a) * (xx - cx)); along = np.cos(a) * (xx - cx) + np.sin(a) * (yy - cy)
                back += (np.clip(1 - d / (5 + along.clip(0) * 0.035), 0, 1) * (along > 30) * np.clip(1 - along / (W * 0.62), 0, 1))[..., None] * np.array((120, 60, 12)) * 0.5
            front = np.zeros((H, W, 3), float); order = np.argsort(ys * 0 + rnd.random(len(ys))) if False else None
            for sd in seeds:                                                                                                            # flames streaming up and back off every feather,
                idx = int(sd["u"] * (len(xs) - 1)); life = (k / frames * sd["sp"] + sd["ph"]) % 1.0
                x0, y0 = xs[idx], ys[idx]; x = x0 + sd["dx"] * 26 * life + (55 * life if glide else 0) + 6 * math.sin(life * 9 + sd["ph"] * 20); y = y0 - (150 if not glide else 70) * life ** 1.1
                sz = int(max(2, 15 * sd["sz"] * (1 - life) ** 0.8)) // 3 * 3 + 3; col = heat(life) * (1 - life) ** 0.5
                x1, y1 = int(x) // 3 * 3, int(y) // 3 * 3
                tgt = back if sd["u"] < 0.8 else front
                if tgt is front: sz = max(3, sz // 2)
                tgt[max(0, y1):max(0, y1 + sz), max(0, x1):max(0, x1 + sz)] += col * (0.6 if tgt is back else 0.22)
            for e in embers:                                                                                                            # and embers rising all about
                life = (k / frames * e["sp"] + e["ph"]) % 1.0; x = int((e["x"] * W + e["w"] * 40 * life + (60 * life if glide else 0)) % W); y = int(H * (1.05 - life * 1.1)); z = e["sz"]
                front[max(0, y):max(0, y + z), max(0, x):max(0, x + z)] += heat(0.15 + life * 0.5) * (1 - life) * 1.2
            comp = np.clip(back, 0, 255); comp[mask] = im[mask] * 0.92 + np.clip(back, 0, 255)[mask] * 0.08
            rim = mask & ~np.roll(mask, 2, 0)                                                                                            # (lit from within: its upper edges burn bright)
            comp[rim] = np.clip(comp[rim] * 1.12 + 22, 0, 255); comp = np.clip(comp + front, 0, 255)
            frame[:, vi * W:(vi + 1) * W] = comp
        out.append(Image.fromarray(frame.astype(np.uint8)))
    out[0].save(path, save_all=True, append_images=out[1:], duration=70, loop=0, optimize=False)
    out[2].save(os.path.splitext(path)[0] + "_still.png")

if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "phoenix_preview.png"); print(build.cubes, "cubes,", len(BONES), "bones")
    if len(sys.argv) > 2: flight(sys.argv[2])
