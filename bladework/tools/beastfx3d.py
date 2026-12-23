"""What stands up about the great arts of the Azure Dragon, the White Tiger and the Vermilion Bird, in the round (부수 3D 효과):

  sea_crown    a ring of waves heaved up out of the ground, each going over outward in claws of foam
  sea_spout    a waterspout: three ropes of sea twined, foam torn off them, lightning wound the other way
  tiger_maw    fangs of ivory in two rows, breaking out of the rock and closing over whoever stands between
  tiger_gale   claws of wind, tier over tier, whirling about the middle
  ember_crown  a ring of tongues of flame that lash up and outward, a wreath of fire turning within

(Registered with the rest by spectacle3d; let go by BP/scripts/motes.js' callers through spawn3d; none of them dwindles: tools/burnaway.py.)
"""
import math
import numpy as np
import spectacle3d as S
from spectacle3d import T, bone, box, chain, circle, hoop, model, up, yaw, roll, pitch, D

SEA = {"abyss": ((8, 22, 72), (12, 32, 96), (18, 46, 126), (28, 66, 160), (46, 94, 196)), "deep": ((16, 52, 140), (24, 72, 172), (36, 96, 202), (58, 126, 224), (92, 160, 240)), "blue": ((40, 110, 206), (60, 140, 226), (92, 170, 240), (134, 200, 250), (178, 224, 254)),
       "pale": ((130, 190, 232), (164, 212, 242), (196, 230, 249), (222, 243, 253), (242, 251, 255)), "foam": ((206, 226, 240), (228, 241, 249), (244, 250, 253), (253, 254, 255), (255, 255, 255)), "bolt": ((255, 206, 96), (255, 224, 140), (255, 240, 190), (255, 250, 226), (255, 255, 250))}
UP = np.array([0.0, 1, 0])
def about(a): o = circle(a); return o, np.cross(UP, o)                   # (outward, and along the ring)

@model("sea_crown", 1.9, SEA, lit=("foam", "bolt", "pale"))
def sea_crown():
    mo = {}; rnd = np.random.default_rng(3); bone("root", None, (0, 0, 0)); N = 9
    for k in range(N):
        a = 360 * k / N + rnd.uniform(-7, 7); o, t = about(a); big = 1.0 if k % 2 else 0.74; big *= rnd.uniform(0.92, 1.1); R = 30; root = o * R + [0, -5, 0]; b = bone(f"wave{k}", "root", root); m = 7
        W = np.array([25, 24, 22, 19.5, 16.5, 13, 9.5]) * big; L = np.array([11, 11, 10.5, 9.5, 8.5, 7, 6]) * big; TH = np.array([9, 8, 7, 6, 4.8, 3.8, 2.8]) * big
        chain(b, root, UP * 1.0 - o * 0.22, t, W, TH, L, 0, -17, ("abyss", "deep", "deep", "blue", "blue", "pale", "foam"))
        for j in range(5): q = (j - 2) / 2.4; chain(b, root - o * TH[0] * 0.5 + t * q * W[0] * 0.5, UP * 1.0 - o * 0.22, t, W[:6] * 0.075, TH[:6] * 0.4, L[:6] * 1.03, -q * 2.2, -17, ("blue", "pale", "blue", "pale", "foam", "foam"))      # (the lines that run up the back of it)
        P = root.copy(); d = D.unit(UP - o * 0.22)                       # where its crest is: along the same bend
        for i in range(m):
            if i: ax = np.cross(d, t); e = math.radians(-17); d = D.unit(d * math.cos(e) + ax * math.sin(e))
            P = P + d * L[i] * 0.78
            if i >= 3:                                                  # claws of foam, off either edge and out of the crest
                for s in (1, -1): chain(b, P + t * s * W[i] * 0.42, d + t * s * 0.5, t, np.array([4.4, 3.8, 2.8, 1.4]) * big, np.array([3.4, 2.8, 2, 1.2]) * big, np.array([5, 4.6, 4, 3.4]) * big, 0, -24, ("pale", "foam", "foam", "foam"))
        for j in range(5): q = (j - 2) / 2; chain(b, P + t * q * W[-1] * 0.7, d + t * q * 0.4, t, np.array([4.6, 4, 3, 1.6]) * big, np.array([3.2, 2.8, 2, 1.2]) * big, np.array([5.4, 5, 4.4, 3.6]) * big, q * 6, -30, "foam")
        t0 = 0.035 * (k % 3); mo[b] = {"position": [0, f"-58 + 58 * {up(t0, t0 + 0.3, 0.14)}", 0], "rotation": [f"{-22 * t[0]:.2f} * {up(0.45, 1.7)}", f"{22 * t[1]:.2f}", f"{22 * t[2]:.2f} * {up(0.45, 1.7)}"]}
    return mo

@model("sea_spout", 2.0, SEA, lit=("foam", "bolt", "pale"))
def sea_spout():
    mo = {}; rnd = np.random.default_rng(8); bone("root", None, (0, 0, 0)); H = 150; n = 26; rad = lambda u: 9 + 30 * u ** 1.9 + 17 * (1 - u) ** 5
    W = bone("whirl", "root", (0, 0, 0)); core = bone("core", "root", (0, 0, 0))
    for k in range(12): u = (k + 0.5) / 12; r = rad(u) * 0.76; [box(core, (0, H * u, 0), (2 * r, H / 12 * 1.05, 2 * r * 0.42), yaw(60 * j + 9 * k), "deep" if (k + j) % 3 else "abyss") for j in range(3)]
    for s in range(3):
        P = np.array([[rad(u) * math.cos(6.3 * u * 1.5 + s * 2.094), H * u, rad(u) * math.sin(6.3 * u * 1.5 + s * 2.094)] for u in np.linspace(0, 1, n + 1)])
        for i in range(n):
            u = i / n; d = P[i + 1] - P[i]; c = (P[i] + P[i + 1]) / 2; o = D.unit(c * [1, 0, 1]); F = D.frame_of(d, UP); w = 13 * (0.6 + 0.5 * math.sin(math.pi * min(1, u * 1.1 + 0.1))); ln = np.linalg.norm(d) * 1.2; box(W, c, (w, 5.6, ln), F, ("deep", "blue", "blue")[s]); box(W, c + o * 1.6, (w * 0.5, 4.6, ln), F, ("blue", "pale", "deep")[s]); box(W, c + o * 1.4 + np.array([0, w * 0.5, 0]), (2.4, 4.4, ln), F, "foam")
            if i % 3 == s: chain(W, c + o * 2 + [0, w * 0.4, 0], o * 0.8 + D.unit(d) * -0.7 + UP * 0.5, UP, (4.6, 3.8, 2.8, 1.4), (3.4, 2.8, 2, 1.2), (6, 5.4, 4.6, 3.6), -18, 0, ("pale", "foam", "foam", "foam"))
    Z_ = bone("bolt", "root", (0, 0, 0)); P = np.array([[(rad(u) + 9) * math.cos(-9.5 * u + 1) + rnd.uniform(-4, 4), H * u, (rad(u) + 9) * math.sin(-9.5 * u + 1) + rnd.uniform(-4, 4)] for u in np.linspace(0.02, 0.95, 21)])
    for i in range(20): d = P[i + 1] - P[i]; box(Z_, (P[i] + P[i + 1]) / 2, (1.9, 1.9, np.linalg.norm(d) * 1.04), D.frame_of(d, UP + 0.01), "bolt")
    g = f"math.max(0.001, {up(0, 0.34, 0.12)})"
    for b, sp in ((W, -420), (core, -260), (Z_, 300)): mo[b] = {"rotation": [0, f"{T} * {sp}", 0], "scale": [f"0.55 + 0.45 * {up(0.1, 0.6)}", g, f"0.55 + 0.45 * {up(0.1, 0.6)}"]}
    mo[Z_]["scale"] = [1, f"math.sin({T} * 2600) > -0.35 ? {g} : 0.001", 1]; return mo

@model("tiger_maw", 1.6, S.AXE, lit=("glow", "white", "gold"))
def tiger_maw():
    mo = {}; rnd = np.random.default_rng(6); bone("root", None, (0, 0, 0))
    for s in (1, -1):
        J = bone("row" + ("L" if s > 0 else "R"), "root", (s * 30, -4, 0))
        for k in range(6):
            z = -34 + 68 * k / 5; big = (1.32, 0.86, 0.72, 0.72, 0.86, 1.32)[k]; x = s * (30 - 5 * abs(k - 2.5) ** 1.3 / 3); W = np.array([13, 12.4, 11, 9, 6.6, 4.2, 1.8]) * (0.55 + 0.45 * big); r = np.array([x, -6.0, z]); L = np.array([9.5, 9.5, 9, 8, 7, 6, 5]) * big
            chain(J, r, (s * 0.42, 1, 0), (-s, 0, 0), W, W * 0.84, L, 11, 0, ("rock", "pale", "pale", "white", "white", "white", "white")); chain(J, r, (s * 0.42, 1, 0), (-s, 0, 0), W * 0.24, W * 0.84 + 1.2, L[:5], 11, 0, ("ink", "ink", "gold", "gold", "glow")); [box(J, r + [0, 7 + 0.5 * j, 0], (W[0] * 1.24, 3.2, W[0] * 1.12), yaw(45 * j) @ roll(-s * 20), "gold" if j else "ink") for j in range(2)]
            for j in range(3): box(J, (x + s * rnd.uniform(-5, 9), rnd.uniform(-2, 6), z + rnd.uniform(-7, 7)), rnd.uniform(6, 12, 3), yaw(rnd.uniform(0, 90)) @ pitch(rnd.uniform(-30, 30)), "rock" if j else "pale")
        shut = f"math.clamp(({T} - 0.2) / 0.12, 0, 1)"; mo[J] = {"position": [0, f"-62 * (1 - {up(0, 0.16, 0.1)})", 0], "rotation": [0, 0, f"{s} * (30 - 62 * {shut} * {shut} + 7 * math.sin(math.clamp(({T} - 0.32) / 0.3, 0, 1) * 180))"]}
    return mo

@model("tiger_gale", 1.5, S.AXE, lit=("glow", "white", "gold", "steel"))
def tiger_gale():
    mo = {}; bone("root", None, (0, 0, 0))
    for i, (y, r, n, sp, lean) in enumerate(((7, 34, 4, 560, 0), (24, 27, 3, -680, 12), (42, 33, 4, 620, -14), (62, 25, 3, -740, 16))):
        tilt = bone(f"tilt{i}", "root", (0, y, 0)); b = bone(f"ring{i}", tilt, (0, y, 0)); mo[tilt] = {"rotation": [lean, 0, -lean * 0.6]}
        for k in range(n):
            a = 360 * k / n; span = 250 / n
            for dr, w, h, m, sh in ((0, 7.4, 9, "ink", 0), (3.2, 4.2, 6.6, "steel", 2), (5.6, 2.6, 4.2, "white", 5), (-3.4, 1.5, 6, "gold", 3)): hoop(b, (0, y, 0), r + dr, w, h, m, 7, a + sh, a + sh + span, taper=True)
        mo[b] = {"rotation": [0, f"{T} * {sp}", 0], "scale": [f"math.max(0.001, 0.35 + 0.65 * {up(0.04 * i, 0.3 + 0.04 * i, 0.1)} + 0.35 * math.clamp(({T} - 0.8) / 0.7, 0, 1))"] * 3}
    return mo

FIRE = {"char": ((58, 8, 12), (84, 12, 14), (112, 18, 16), (142, 28, 18), (176, 42, 20)), "red": ((150, 22, 14), (184, 34, 16), (216, 52, 20), (238, 78, 26), (250, 110, 38)), "orange": ((226, 78, 18), (244, 104, 24), (255, 132, 34), (255, 160, 52), (255, 188, 80)),
        "gold": ((250, 160, 40), (255, 184, 62), (255, 206, 92), (255, 224, 130), (255, 240, 178)), "hot": ((255, 226, 140), (255, 238, 178), (255, 247, 210), (255, 252, 234), (255, 255, 250))}
@model("ember_crown", 1.9, FIRE, lit=("hot", "gold", "orange"))
def ember_crown():
    mo = {}; rnd = np.random.default_rng(14); bone("root", None, (0, 0, 0)); N = 11
    for k in range(N):
        o, t = about(360 * k / N + rnd.uniform(-6, 6)); big = (1.25 if k % 2 else 0.85) * rnd.uniform(0.92, 1.12); root = o * 31 + [0, -4, 0]; b = bone(f"tongue{k}", "root", root); s = 1 if k % 3 else -1
        P = np.array([root + UP * big * 74 * u + o * big * (17 * u ** 1.8 + 5 * math.sin(6 * u)) + t * s * big * 9 * math.sin(5.4 * u + 0.4) * u ** 0.7 for u in np.linspace(0, 1, 10)]); wd = lambda u: 20 * big * math.sin(math.pi * min(1, 0.24 + 0.78 * u)) ** 1.1 + 2.2
        for i in range(9):
            u = (i + 0.5) / 9; d = P[i + 1] - P[i]; F = D.frame_of(d, t); c = (P[i] + P[i + 1]) / 2; L = np.linalg.norm(d) * 1.25; w = wd(u); box(b, c, (w, w * 0.42, L), F, "red" if u < 0.72 else "char"); u < 0.86 and box(b, c - o * 0.4, (w * 0.68, w * 0.52, L), F, "orange"); u < 0.5 and box(b, c - o * 0.6, (w * 0.36 * (1.2 - u), w * 0.62, L), F, "gold"); u < 0.24 and box(b, c - o * 0.8, (w * 0.2, w * 0.72, L), F, "hot")
        for q, i in ((1, 3), (-1, 5)): chain(b, P[i] + t * q * wd(i / 9) * 0.35, UP + t * q * 0.8 + o * 0.2, t, np.array([6, 5.4, 4, 1.8]) * big, np.array([4, 3.4, 2.6, 1.4]) * big, np.array([6.4, 6, 5.4, 4.6]) * big, -q * 15, 0, ("orange", "red", "red", "char"))
        t0 = 0.03 * (k % 4); mo[b] = {"scale": [f"math.max(0.001, {up(t0, t0 + 0.24)})", f"math.max(0.001, {up(t0, t0 + 0.3, 0.2)} * (1 + 0.09 * math.sin({T} * 900 + {47 * k})))", f"math.max(0.001, {up(t0, t0 + 0.24)})"], "rotation": [f"{-9 * t[0]:.2f} * math.sin({T} * 520 + {61 * k})", 0, f"{9 * t[2]:.2f} * math.sin({T} * 520 + {61 * k})"]}
    w = bone("wreath", "root", (0, 0, 0))
    for k in range(9): o, t = about(40 * k); chain(w, o * 19 + [0, 3, 0], t + UP * 0.32 + o * 0.12, UP, (8, 8.6, 7.4, 5.4, 2.4), (4.4, 4.2, 3.6, 2.8, 1.4), (7, 7, 6.6, 6, 5), 9, -13, ("hot", "gold", "orange", "red", "char"))
    mo[w] = {"rotation": [0, f"-{T} * 330", 0], "scale": [f"math.max(0.001, {up(0, 0.3, 0.15)} * (1 + 0.55 * math.clamp({T} / 1.8, 0, 1)))"] * 3}; return mo
