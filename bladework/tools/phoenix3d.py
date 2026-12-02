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

MATS = {"core": ((255, 168, 36), (255, 198, 62), (255, 222, 100), (255, 240, 156), (255, 250, 210)),
        "gold": ((240, 120, 12), (255, 160, 20), (255, 196, 40), (255, 224, 96), (255, 244, 170)),
        "amber": ((176, 40, 6), (214, 66, 8), (246, 100, 12), (255, 140, 30), (255, 184, 70)),
        "flame": ((128, 12, 8), (172, 22, 10), (216, 38, 12), (240, 70, 20), (255, 116, 40)),
        "crimson": ((76, 4, 10), (110, 8, 12), (150, 14, 16), (188, 28, 20), (224, 56, 30)),
        "ember": ((44, 6, 10), (62, 8, 12), (88, 12, 14), (118, 20, 18), (152, 36, 24)),
        "beak": ((206, 74, 10), (238, 112, 16), (255, 158, 30), (255, 200, 70), (255, 232, 140)),
        "dark": ((20, 6, 8), (30, 8, 10), (44, 12, 12), (64, 18, 16), (64, 18, 16)),
        "eye": ((255, 170, 30), (255, 196, 50), (255, 222, 90), (255, 236, 130), (255, 246, 170))}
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

def grow(root, k):
    """Makes a bone and everything that hangs from it k times as large, about that bone's pivot."""
    c = BONES[root]["pivot"].copy(); kids = {root}
    for _ in range(6): kids |= {n for n, b in BONES.items() if b["parent"] in kids}
    for n in kids:
        b = BONES[n]; b["pivot"] = c + (b["pivot"] - c) * k
        for q in b["cubes"]: q["c"] = c + (q["c"] - c) * k; q["s"] = q["s"] * k
def ribbon(b, path, n, wmax, mats, t=(1.6, 0.8), w0=2.6, tw=(0.0, 0.0)):
    """A tail plume: a ribbon of flame along a curve, narrow at the root, swelling to its widest two thirds of the way down, then drawn to a point."""
    P = D.spline(path, n + 1)
    for k in range(n):
        f = k / (n - 1); w = w0 + (wmax - w0) * math.sin(math.pi * min(1.0, f / 0.68) / 2) if f < 0.68 else wmax * max(0.16, 1 - ((f - 0.68) / 0.32) ** 1.4)
        d = P[k + 1] - P[k]; a = tw[0] + tw[1] * f; box(b, (P[k] + P[k + 1]) / 2, (w, t[0] + (t[1] - t[0]) * f, np.linalg.norm(d) * 1.2), frame_of(d, (math.cos(a), 0, math.sin(a))), mats[min(k, len(mats) - 1)])
    return P

def assemble():
    BONES.clear(); rnd = np.random.default_rng(8)
    bone("phoenix", None, (0, 0, 0)); B = bone("body", "phoenix", (0, 46, 0))
    ax = unit((0, 0.82, -0.57)); up = unit((0, 0.57, 0.82)); Fb = frame_of(ax, (1, 0, 0)); C = np.array([0.0, 46.0, 0.0])            # the body's axis runs up and forward: it is rising
    # the body: a raptor's teardrop - a deep keeled breast, broad at the shoulders, tapering to the vent - clad in rows of
    # small overlapping feathers, white-hot at the throat and cooling to red at the vent
    mass(B, C + ax * 4.5, (19, 21, 14), Fb, "amber"); mass(B, C - ax * 4.5, (14.5, 16, 13), Fb, "amber"); mass(B, C - ax * 12, (9, 8.5, 10), Fb, "flame")
    mass(B, C + ax * 6 - up * 7.4, (10, 8, 11), Fb, "core"); mass(B, C + ax * 2 + up * 6.5, (12, 7, 13), Fb, "amber")                                                                             # the keel of the breast
    for row in range(8):
        s = 10.5 - row * 3.1; rad = (8.4, 9.8, 10.2, 9.4, 8.2, 7.0, 5.6, 4.4)[row]; first = 0.5 + row * 0.7
        for j in range(-5, 6):
            a = j * 0.52 + (row % 2) * 0.26 + float(rnd.uniform(-0.08, 0.08)); out = unit(math.sin(a) * np.array([1.0, 0, 0]) - math.cos(a) * up)
            deep = 1.0 + 0.5 * max(0, math.cos(a)) + 0.2 * max(0, -math.cos(a))                                                                                    # (deeper in front: the keel)
            feather(B, C + ax * (s + float(rnd.uniform(-0.7, 0.7))) + out * rad * deep * 0.9, unit(-ax * 0.9 + out * 0.42), np.cross(ax, out), float(rnd.uniform(6.6, 8.6)), 3.6, first=first + (0.9 if abs(a) > 1.0 else 0), n=3, t=0.7, last=first + 1.7, curl=0)
    # the neck: an S rising from the breast, tapering, clad in hackles; the head broader than the neck, with a brow, cheeks,
    # a long hooked beak, and a crest of flames swept back
    N = bone("neck", B, C + ax * 9); path = [C + ax * 4.5, (0, 58, -8.5), (0, 64.5, -11.5), (0, 69, -10.5), (0, 72, -8.5)]
    rod(N, path, 8, (13.5, 6.4), (13.0, 6.4), (1, 0, 0), ("amber", "amber", "amber", "amber", "gold", "gold", "gold", "gold"))
    PN = D.spline(path, 8)
    for k in range(1, 7):                                                                                                              # hackles all round the neck, longest behind
        p = PN[k]; d = unit(PN[k] - PN[k + 1]); r = 6.2 - k * 0.52
        for a in (-2.6, -1.9, -1.2, -0.5, 0.2, 0.9, 1.6, 2.3, 3.0):
            out = np.array([math.sin(a), 0, -math.cos(a)]); feather(N, p + out * r, unit(d + out * 0.36), np.cross(d, out), (9.5 if abs(a) > 2 else 8.0) - k * 0.6, 3.8, first=1.9 - k * 0.14, n=3, t=0.7, last=2.9 - k * 0.2, curl=0)
    H = bone("head", N, (0, 72, -8.5), (8, 16, 0)); hc = np.array([0.0, 73.5, -11.0])
    mass(H, hc, (6.6, 5.8, 7.4), I3, "gold"); box(H, hc + [0, -0.3, -3.9], (4.6, 4.4, 2.6), I3, "gold"); box(H, hc + [0, 0.0, -5.2], (3.4, 3.4, 1.8), I3, "gold"); box(H, hc + [0, 2.0, -0.6], (4.8, 2.0, 5.8), I3, "amber"); box(H, hc + [0, 1.0, 3.2], (5.0, 4.2, 2.2), I3, "amber")
    box(H, hc + [0, 0.1, -6.6], (2.8, 2.7, 3.0), pitch(-8), "beak"); box(H, hc + [0, -0.25, -8.6], (2.3, 2.3, 2.4), pitch(-26), "beak")                 # the beak: short and deep, its top line stepping down
    box(H, hc + [0, -1.2, -9.9], (1.7, 1.9, 1.8), pitch(-58), "beak"); box(H, hc + [0, -2.35, -10.2], (1.1, 1.3, 1.1), pitch(-80), "flame")              # into a hook, dark at the tip;
    box(H, hc + [0, -1.75, -6.6], (1.9, 0.9, 3.4), pitch(4), "beak"); box(H, hc + [0, -1.2, -7.0], (2.5, 0.35, 3.6), pitch(-2), "ember"); box(H, hc + [0.8, 0.9, -7.4], (0.9, 0.4, 0.6), I3, "ember")   # a smaller lower mandible, the line of the mouth, a nostril
    def face(sg, n):
        box(H, hc + [3.2, 0.5, -2.4], (0.4, 2.3, 3.8), pitch(8), "crimson", sg); box(H, hc + [3.2, 1.3, 0.4], (0.4, 1.3, 3.6), pitch(22), "crimson", sg); box(H, hc + [3.2, 2.3, 2.6], (0.4, 0.8, 2.4), pitch(30), "flame", sg)      # a flame-shaped streak about the eye, sweeping back to the crest
        box(H, hc + [3.3, 0.6, -2.6], (0.4, 1.9, 2.8), I3, "eye", sg); box(H, hc + [3.4, 0.6, -2.9], (0.4, 0.9, 0.9), I3, "dark", sg); box(H, hc + [3.45, 1.1, -2.3], (0.3, 0.4, 0.4), I3, "core", sg)            # a glowing eye
        box(H, hc + [2.55, 1.95, -2.2], (1.7, 1.2, 4.2), pitch(-20), "amber", sg)                                                                 # under the ridge of the brow
        box(H, hc + [2.6, -1.2, -1.6], (1.6, 2.6, 3.4), I3, "gold", sg)                                                                        # the cheek
    sides2(face)
    for k, (sx, L, rise, zz) in enumerate(((0, 19, 0.6, 0.6), (-1.5, 15, 0.42, 1.0), (1.5, 15.5, 0.4, 1.0), (-2.5, 11, 0.16, 1.8), (2.5, 11.5, 0.18, 1.8), (0, 12, 1.05, -0.6), (-1.0, 9, 0.85, -1.2), (1.0, 8, 0.8, -1.2))):   # the crest
        feather(H, hc + [sx, 2.5, zz], (sx * 0.16, rise, 1), (1, 0, 0), L, 2.4, first=0.3, n=6, t=0.6, curl=0, bend=-8, last=4.2)
    grow("head", 2.0)
    # the wings: raised high and cupped - the arm swept back from the shoulder, the hand reaching forward and up. Three tiers:
    # long primaries splayed from the hand, shorter secondaries along the arm, and two rows of coverts stepping forward over
    # the bones, so that from the side the wing is a curved surface with depth
    def wing(sg, n):
        S, E, Wr, T = np.array([8.0, 55.0, 1.0]), np.array([20.0, 62.0, 6.0]), np.array([32.0, 73.0, 2.0]), np.array([40.0, 85.0, 12.0])
        wa = bone(f"wing{n}", B, X(sg, S)); wb = bone(f"wingB{n}", wa, X(sg, E)); wc = bone(f"wingC{n}", wb, X(sg, Wr))
        rod(wa, [S, E], 3, (6.6, 5.4), (6.0, 5.0), (0, 0, 1), "amber", sg=sg); rod(wb, [E, Wr], 3, (5.4, 4.2), (5.0, 4.0), (0, 0, 1), "amber", sg=sg); rod(wc, [Wr, T], 3, (4.2, 2.4), (4.0, 2.2), (0, 0, 1), "amber", sg=sg)
        mass(B, S + [-1.5, -2.0, 0.5], (12, 12, 12), roll(-30), "amber", sg)                                                                 # the shoulder
        def at(u): return (S + (E - S) * u * 2) if u < 0.5 else (E + (Wr - E) * (u - 0.5) * 2) if u < 1 else Wr + (T - Wr) * (u - 1)
        NS, NP = 12, 10
        for i in range(NS + NP):
            prim = i >= NS; u = (i / NS) if not prim else 1 + (i - NS) / (NP - 1); b = wa if u < 0.5 else wb if u < 1 else wc
            th = math.radians((-84 + 86 * u ** 1.1) if not prim else (6 + 84 * (u - 1) ** 0.9)) + math.radians(float(rnd.uniform(-3, 3)))
            back = 0.9 - 0.3 * min(1.0, u) + 0.4 * max(0.0, u - 1)                                                                                               # how far the feather trails behind the wing's plane
            d = np.array([math.cos(th), math.sin(th), back]); wd = np.array([-math.sin(th), math.cos(th), 0.0]); p = at(u)
            L = ((33 - 7 * u) * (1 + 0.16 * math.sin(i * 2.1)) if not prim else (31 + 10 * math.sin((u - 1) * math.pi * 0.7))) * float(rnd.uniform(0.88, 1.08))
            feather(b, p + [0, 0, 3.0], d, wd, L, 3.6 if prim else 4.8, first=1.8 + 0.3 * min(1.0, u), sg=sg, n=6, curl=-2.2, bend=-6, last=5.0)              # flight feathers (behind)
            feather(b, p + [0, 0, 0.0], d + [0, 0, -0.2], wd, L * (0.5 if prim else 0.6), float(rnd.uniform(3.6, 4.8)), first=1.5 + 0.6 * min(1.0, u) + float(rnd.uniform(0, 0.3)), sg=sg, n=4, curl=-2, bend=-5, last=3.4 + 0.4 * min(1.0, u))     # greater coverts
            feather(b, p + [0, 0, -3.0], d + [0, 0, -0.42], wd, L * float(rnd.uniform(0.24, 0.38)), float(rnd.uniform(3.2, 4.4)), first=1.0 + 0.8 * min(1.0, u), sg=sg, n=3, curl=0, bend=-4, last=2.6 + 0.6 * min(1.0, u))            # lesser coverts, white-hot
        for i in range(6):                                                                # loose flames trailing off the hind edge by the body
            th = math.radians(-94 - i * 6); feather(wa, S + [0.5 + i * 0.5, -3 - i * 0.5, 3.0 + i * 0.6], (math.cos(th), math.sin(th), 0.7), (-math.sin(th), math.cos(th), 0), (13, 20, 15, 24, 17, 27)[i], 3.8, first=1.8, sg=sg, n=5, curl=3, bend=-3)
    sides2(wing)
    # the legs: feathered thighs like trousers, short strong shanks, talons spread and reaching
    def leg(sg, n):
        Hp = np.array([5.5, 40.0, 0.0]); K = np.array([6.6, 33.0, -9.0]); A = np.array([6.8, 25.5, -10.5])
        l = bone(f"leg{n}", B, X(sg, Hp)); mass(l, (Hp + K) / 2, (8.0, 8.6, 12.5), frame_of(K - Hp, (1, 0, 0)), "amber", sg)
        dk = unit(K - Hp)
        for a in np.arange(0, 6.2, 0.9):
            out = np.array([math.cos(a), 0, math.sin(a)]); feather(l, (Hp + K) / 2 + out * 3.6 + dk * 0.5, unit(dk + out * 0.3), np.cross(dk, out), 9.0, 3.6, first=2.0, sg=sg, n=3, t=0.5, last=4.2, curl=0)
        s = bone(f"shank{n}", l, X(sg, K)); rod(s, [K, A], 3, (3.2, 2.7), (3.2, 2.7), (1, 0, 0), "beak", sg=sg)
        f = bone(f"foot{n}", s, X(sg, A)); box(f, A + [0, -0.4, 0], (4.0, 2.8, 4.0), I3, "beak", sg)
        for a_, ln in ((-32, 9.0), (0, 10.0), (32, 9.0), (180, 7.0)):
            dd = np.array([math.sin(math.radians(a_)), -0.5, -math.cos(math.radians(a_))])
            chain(f, A + [0, -0.6, 0], dd, (0, -1, 0), (2.2, 1.8, 1.3, 0.7), (2.2, 1.8, 1.3, 0.7), (ln * 0.36, ln * 0.3, ln * 0.26, ln * 0.26), 30, 0, ("beak", "flame", "crimson", "ember"), sg=sg)
    sides2(leg)
    # the tail: seven plumes of different lengths streaming down and behind in long S-curves, fanned in width and in depth; each a
    # ribbon of flame with a hot shaft, widening and then drawn to a point that flicks outward
    R = C - ax * 14
    for i, sx in enumerate((-3, -2, -1, 0, 1, 2, 3)):
        a = abs(sx); t_ = bone(f"plume{i}", B, R + [sx * 0.8, 0, 0]); Lk = (1.0, 0.92, 0.6, 0.4)[a] * (1.0 if sx <= 0 else 0.84); sgn = (1 if sx >= 0 else -1) * (1 if i % 2 else -1); ph = float(rnd.uniform(0, 1.5))
        def pt(t):
            return np.array([sx * (1.0 + 11 * t ** 0.8) + sgn * 5.0 * math.sin(t * math.pi * 1.6 + ph) * t, R[1] - 84 * Lk * t + (5 + sgn * 3) * t ** 4, R[2] + 3 + (52 - a * 4) * t * (1.3 - 0.55 * t) + ((i * 37) % 11 - 5) * 1.6 * t])
        path = [pt(t) for t in np.linspace(0, 1, 7)]; n_ = 16; wm = (13.0, 8.5, 9.5, 6.5)[a]
        grade = ("core", "gold", "gold", "amber", "amber", "amber", "flame", "flame", "flame", "flame", "crimson", "crimson", "crimson", "crimson", "ember", "ember")
        P = ribbon(t_, path, n_, wm, grade, t=(1.6, 0.9), w0=3.4, tw=(sx * 0.3, sgn * 1.0))
        ribbon(t_, path[:3], 5, wm * 0.3, ("core", "core", "core", "gold", "amber"), t=(2.4, 1.8), w0=1.6, tw=(sx * 0.3, sgn * 0.3))                      # (a hot quill at its root only)
        if a <= 1:                                                                                                                       # the longest end in an eye of fire
            k = 10; d = unit(P[k + 1] - P[k]); aa = sx * 0.3 + sgn * 1.0 * k / (n_ - 1); Fe = frame_of(d, (math.cos(aa), 0, math.sin(aa)))
            box(t_, P[k], (wm * 0.62, 2.2, 8.5), Fe, "amber"); box(t_, P[k], (wm * 0.4, 2.6, 5.6), Fe, "gold"); box(t_, P[k], (wm * 0.2, 3.0, 2.8), Fe, "core")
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

def flight(path, frames=12, size=(640, 720)):
    """The phoenix in flight, as a looping picture: on the left it rises out of a bed of fire, beating its wings; on the right it
    flies, seen from the side. Around it the fire the game adds with particles, in the model's own square pixels: a banded
    aura and hard rays behind, tongues of flame trailing off wings, crest and tail, embers of every size."""
    tex, _, _ = build(); lift = assemble.lift; W, H = size; BG = np.array((10, 16, 36)); G = 4; rnd = np.random.default_rng(3); out = []
    def pose(ph, glide):
        s_ = lambda a: math.sin(ph + math.radians(a)); P = {"neck": (s_(120) * 4, 0, 0), "head": (s_(170) * 5, 0, 0)}; amp = 26 if not glide else 30
        for n, sg in (("L", 1), ("R", -1)):
            P[f"wing{n}"] = (0, sg * s_(-40) * 6, -sg * (s_(0) * amp - (6 if not glide else (-40 if sg > 0 else 4)))); P[f"wingB{n}"] = (0, 0, -sg * s_(-55) * 16); P[f"wingC{n}"] = (0, 0, -sg * s_(-110) * 14)
            P[f"leg{n}"] = (s_(30) * 6 + (58 if glide else 0), 0, 0)
        for i in range(7): P[f"plume{i}"] = (s_(-60 - i * 23) * 7 + (4 if glide else 0), s_(-i * 51) * 6, s_(-i * 37) * 4)
        if glide: P["body"] = (50, 0, 0); P["neck"] = (-22 + s_(120) * 4, 0, 0); P["head"] = (-16 + s_(170) * 4, 0, 0)
        return P
    views = ((False, 155, 8, 3.3, np.array([0.0, 52 + lift * 0.42, 12.0]), np.array([0.25, 1.0])), (True, 128, 12, 3.8, np.array([0.0, 58 + lift, 30.0]), np.array([1.0, 0.1])))    # (… and which way the fire trails)
    def heat(v):                                                                        # a flame's colour along its length: white-gold, gold, orange, red, crimson
        stops = ((0.0, (255, 244, 170)), (0.16, (255, 200, 50)), (0.4, (255, 104, 14)), (0.68, (206, 26, 10)), (1.0, (84, 4, 12)))
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if v <= b: f = (v - a) / (b - a); return np.array(ca) * (1 - f) + np.array(cb) * f
        return np.array(stops[-1][1], float)
    def blk(img, x, y, z, col, add=False):
        x, y, z = int(x) // G * G, int(y) // G * G, max(G, int(z) // G * G)
        if x + z <= 0 or y + z <= 0 or x >= W or y >= H: return
        sl = (slice(max(0, y), y + z), slice(max(0, x), x + z)); img[sl] = (img[sl] + col) if add else col
    tongues = [[dict(u=rnd.random(), ph=rnd.random() * 6.28, L=rnd.uniform(90, 250), wd=rnd.uniform(36, 64), sw=rnd.uniform(-1, 1), sp=int(rnd.integers(1, 3))) for _ in range(12)] for _ in views]
    embers = [[dict(x=rnd.normal(0, 0.22), y=rnd.normal(0.12, 0.26), ph=rnd.random(), sp=int(rnd.integers(1, 3)), z=int(rnd.choice([4, 4, 4, 8])), front=rnd.random() < 0.25) for _ in range(120)] for _ in views]
    bedt = [[dict(x=rnd.random(), h=rnd.uniform(0.3, 1.0), w=rnd.uniform(26, 70), lean=rnd.uniform(-0.5, 0.5), ph=rnd.random() * 6.28, sp=int(rnd.integers(1, 3)), far=q < 14, mid=q >= 26) for q in range(31)] for _ in views]
    for k in range(frames):
        ph = 2 * math.pi * k / frames; frame = np.zeros((H, W * 2 + 12, 3), np.uint8)
        for vi, (glide, yw, pt, sc, mid, trail) in enumerate(views):
            with _as_phoenix(): V, UV, Q = D.posed(pose(ph, glide))
            im = np.asarray(D.render(V, UV, Q, tex, yw, pt, sc, (W, H), mid).convert("RGB")).astype(float); mask = np.abs(im - BG).sum(-1) > 12
            ys, xs = np.nonzero(mask); cx, cy = xs.mean(), ys.mean(); span = max(np.ptp(xs), np.ptp(ys))
            C8 = 8; m8 = mask[::C8, ::C8].copy(); dist = np.full(m8.shape, 99.0); dist[m8] = 0; cur = m8                                    # the aura hugs the bird: three bands of fire about its outline, their edges licking
            for it in range(1, 20):
                nx = cur | np.roll(cur, 1, 0) | np.roll(cur, -1, 0) | np.roll(cur, 1, 1) | np.roll(cur, -1, 1); dist[nx & ~cur] = it; cur = nx
            gy, gx = np.mgrid[0:m8.shape[0], 0:m8.shape[1]]; dist = dist + 1.6 * np.sin(gx * 0.9 + gy * 0.5 + ph) + 1.2 * np.sin(gy * 1.1 - gx * 0.3 - 2 * ph) - trail[0] * 0.0
            tx, ty = trail / max(abs(trail[0]), abs(trail[1])); base = dist.copy()
            for st in range(1, 9):                                                                                                      # … drawn out behind its motion into tips of flame
                sh = np.roll(base, (int(round(ty * st)), int(round(tx * st))), (0, 1)); pen = st * (0.42 + 0.3 * np.sin((gx * ty - gy * tx) * 1.3 + ph + st * 0.4) ** 2)
                dist = np.minimum(dist, sh + pen)
            band = np.where(base < 1.1, 4, np.where(dist < 2.6, 3, np.where(dist < 4.8, 2, np.where(dist < 7.4, 1, 0))))
            pal = np.array([(12, 2, 9), (40, 4, 12), (92, 8, 10), (160, 26, 8), (255, 150, 24)], float)
            back = np.kron(pal[band], np.ones((C8, C8, 1)))[:H, :W]
            back = back * np.clip(1.2 - np.hypot((np.arange(W)[None, :] - W / 2) / W, (np.arange(H)[:, None] - H / 2) / H) * 0.8, 0.5, 1)[..., None]
            for bt in ([] if glide else sorted(bedt[vi], key=lambda b_: not b_["far"])):                                                                 # the fire below: tongues of every height, leaning, in two depths
                hh = bt["h"] * (0.34 if not glide else 0.1) * H * (0.8 + 0.2 * math.sin(ph * bt["sp"] + bt["ph"])) * (1.0 if bt["far"] else 0.62); x0 = bt["x"] * W if not bt.get("mid") else cx + bt["x"] * 120 - 60
                if not glide: hh *= 1.5 - 1.1 * abs(x0 - cx) / W
                for q in range(int(hh) // 8 + 1):
                    f = q * 8 / max(8.0, hh); hw = bt["w"] * (1 - f) ** 1.25 * 0.5; xc = x0 + bt["lean"] * hh * f + 10 * math.sin(f * 5 + ph * bt["sp"] + bt["ph"]) * f
                    for o in np.arange(-hw, hw + 1, 8):
                        v = min(1.0, f * 0.8 + abs(o) / max(8.0, bt["w"] * 0.5) * 0.55 + 0.12); blk(back, xc + o, H - (q + 1) * 8, 8, heat(min(1.0, v + 0.38)) * 0.8 if bt["far"] else heat(v))
            for tg in tongues[vi]:                                                                                                      # tongues of flame trailing off the feathers: broad at the root, stepped down to a point
                i0 = int(tg["u"] * (len(xs) - 1)); x, y = float(xs[i0]), float(ys[i0])
                while 0 <= int(y) < H and 0 <= int(x) < W and mask[int(y), int(x)]: x += trail[0] * 3; y += trail[1] * 3
                x -= trail[0] * 14; y -= trail[1] * 14; Lt = tg["L"] * (0.82 + 0.18 * math.sin(ph * tg["sp"] + tg["ph"])) * (0.6 if not glide else 1.0); nq = int(min(Lt, (W - 40 - x) / max(0.3, trail[0])) // 8) if glide else int(Lt // 8)
                for q in range(nq):
                    f = q / max(1, nq - 1); hw = tg["wd"] * (1 - f) ** 0.9 * 0.5; side = math.sin(f * 4.0 - ph * tg["sp"] * 2 + tg["ph"]) * 34 * f * (0.5 + 0.5 * tg["sw"])
                    px = x + trail[0] * q * 8 - trail[1] * side; py = y + trail[1] * q * 8 + trail[0] * side
                    for o in np.arange(-hw, hw + 1, 8):
                        if f > 0.8 and (q + int(o)) % 3 == 0: continue                                                                  # (the tip breaks up)
                        blk(back, px - trail[1] * o, py + trail[0] * o, 8, heat(min(1.0, f * 0.85 + abs(o) / max(8.0, tg["wd"] * 0.5) * 0.4)))
            comp = np.clip(back, 0, 255); comp[mask] = im[mask]
            rim = mask & ~np.roll(mask, 2, 0); comp[rim] = np.clip(comp[rim] * 1.1 + 20, 0, 255)                                         # lit from within: its upper edges burn bright
            for e in embers[vi]:                                                                                                         # embers, large and small, thick about it and thinning away, each with a short tail
                life = (k / frames * e["sp"] + e["ph"]) % 1.0; ex = cx + e["x"] * W + trail[0] * 300 * (life - 0.3) + 14 * math.sin(life * 7 + e["ph"] * 9); ey = cy + e["y"] * H - (1 - trail[0]) * 330 * (life - 0.4) + trail[1] * 120 * life
                if not e["front"] and 0 <= int(ey) < H and 0 <= int(ex) < W and mask[int(ey), int(ex)]: continue
                c = heat(0.05 + life * 0.6) * (1 - life) ** 0.6
                for q in range(3): blk(comp, ex - trail[0] * q * e["z"] * 1.1, ey + ((1 - trail[0]) * q * e["z"] * 1.1 if not glide else -trail[1] * q * e["z"]), e["z"] * (1 - q * 0.3), c * (1 - q * 0.36), add=True)
            frame[:, vi * (W + 12):vi * (W + 12) + W] = np.clip(comp, 0, 255).astype(np.uint8)
        out.append(Image.fromarray(frame))
    out[0].save(path, save_all=True, append_images=out[1:], duration=75, loop=0, optimize=False)
    out[2].save(os.path.splitext(path)[0] + "_still.png")

if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "phoenix_preview.png"); print(build.cubes, "cubes,", len(BONES), "bones")
    if len(sys.argv) > 2: flight(sys.argv[2])
