"""What stands up about the great arts of the Azure Dragon, the White Tiger and the Vermilion Bird, in the round (부수 3D 효과):

  sea_crown    a ring of waves heaved up out of the ground, each going over outward in claws of foam
  tiger_maw    claws of ivory in a ring, breaking out of the rock and shutting like a fist over whoever stands in it
  tiger_gale   claws of wind, tier over tier, whirling about the middle
  tiger_crag   the ground broken up by a blow, slab by slab
  ember_spire  a column of fire, wound out of four tongues
  ember_crown  a ring of tongues of flame that lash up and outward, a wreath of fire turning within

(Registered with the rest by spectacle3d; let go by BP/scripts/motes.js' callers through spawn3d; none of them dwindles: tools/burnaway.py.)
"""
import math
import numpy as np
import spectacle3d as S
from spectacle3d import T, bone, box, chain, circle, hoop, model, up, yaw, roll, pitch, D

# (the inks of the painted arts they stand among: tools/azureart.py, tools/tigerart.py, tools/elements.py)
rgb = lambda t: tuple(tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in t.split())
SEA = {"ink": rgb("090e20 0b1126 0d142c 101a38 142146"), "abyss": rgb("0d142c 11224c 142b5b 16346a 1b437e"), "deep": rgb("11224c 16346a 1b437e 205292 2f67a3"), "blue": rgb("205292 2f67a3 3e7cb4 5d97c1 84acc2"), "pale": rgb("5d97c1 84acc2 9dbfca bed8da dbe4da"), "foam": rgb("bed8da dbe4da ece9dc f6f0de fdf8ea"), "bolt": rgb("d0a850 e8cc80 f4e2ac f6f0de fffaec")}
TIGER = {"ink": rgb("0a0a10 0e0e14 14151e 1a1c28 222532"), "steel": rgb("3e4558 525a6e 667084 7f8a9b a4abb4"), "white": rgb("ccccc4 dedacc ece6d6 f7f2e2 fffaee"), "gold": rgb("8a5a20 b07a2c cc983e e0b45c f0d088"), "glow": rgb("e0b45c f0d088 f7e6b4 fbf2d4 fffaee"), "rock": rgb("222532 303444 3e4558 525a6e 667084"), "pale": rgb("667084 7f8a9b 9aa0a8 b4b6b4 ccccc4")}
UP = np.array([0.0, 1, 0])
def about(a): o = circle(a); return o, np.cross(UP, o)                   # (outward, and along the ring)

@model("sea_crown", 1.9, SEA, lit=("foam", "bolt", "pale"))
def sea_crown():
    mo = {}; rnd = np.random.default_rng(3); bone("root", None, (0, 0, 0)); N = 9
    for k in range(N):
        a = 360 * k / N + rnd.uniform(-7, 7); o, t = about(a); big = 1.0 if k % 2 else 0.74; big *= rnd.uniform(0.92, 1.1); R = 30; root = o * R + [0, -5, 0]; b = bone(f"wave{k}", "root", root); m = 7
        W = np.array([25, 24, 22, 19.5, 16.5, 13, 9.5]) * big; L = np.array([11, 11, 10.5, 9.5, 8.5, 7, 6]) * big; TH = np.array([9, 8, 7, 6, 4.8, 3.8, 2.8]) * big
        chain(b, root, UP * 1.0 - o * 0.22, t, W, TH, L, 0, -17, ("abyss", "deep", "deep", "blue", "blue", "pale", "foam"))
        for j in range(4): q = (j - 1.5) / 1.9; chain(b, root - o * TH[0] * 0.5 + t * q * W[0] * 0.5, UP * 1.0 - o * 0.22, t, W[:6] * 0.075, TH[:6] * 0.4, L[:6] * 1.03, -q * 2.2, -17, ("ink", "ink", "abyss", "ink", "abyss", "pale") if j % 2 == 0 else ("blue", "pale", "blue", "pale", "foam", "foam"))      # (the lines that run up the back of it)
        P = root.copy(); d = D.unit(UP - o * 0.22)                       # where its crest is: along the same bend
        for i in range(m):
            if i: ax = np.cross(d, t); e = math.radians(-17); d = D.unit(d * math.cos(e) + ax * math.sin(e))
            P = P + d * L[i] * 0.78
            if i >= 4:                                                  # claws of foam, off either edge and out of the crest
                for s in (1, -1): chain(b, P + t * s * W[i] * 0.42, d + t * s * 0.5, t, np.array([4.4, 3.8, 2.8, 1.4]) * big, np.array([3.4, 2.8, 2, 1.2]) * big, np.array([5, 4.6, 4, 3.4]) * big, 0, -24, ("pale", "foam", "foam", "foam"))
        for j in range(5): q = (j - 2) / 2; chain(b, P + t * q * W[-1] * 0.7, d + t * q * 0.4, t, np.array([4.6, 4, 3, 1.6]) * big, np.array([3.2, 2.8, 2, 1.2]) * big, np.array([5.4, 5, 4.4, 3.6]) * big, q * 6, -30, "foam")
        t0 = 0.035 * (k % 3); mo[b] = {"position": [0, f"-58 + 58 * {up(t0, t0 + 0.3, 0.14)}", 0], "rotation": [f"{-22 * t[0]:.2f} * {up(0.45, 1.7)}", f"{22 * t[1]:.2f}", f"{22 * t[2]:.2f} * {up(0.45, 1.7)}"]}
    return mo

@model("tiger_maw", 1.6, TIGER, lit=("glow", "white", "gold"))
def tiger_maw():
    """A paw's worth of claws, more than any paw has: they come up out of the ground in a ring, leaning out, stand a moment, and shut like a fist over the middle, tip to tip."""
    mo = {}; rnd = np.random.default_rng(6); bone("root", None, (0, 0, 0)); N = 9
    for k in range(N):
        a = 360 * k / N; big = (1.12, 0.92, 1.02)[k % 3]; spoke = bone(f"spoke{k}", "root", (0, 0, 0)); J = bone(f"claw{k}", spoke, (31, -4, 0)); mo[spoke] = {"rotation": [0, a, 0]}
        W = np.array([15, 14, 12.2, 9.8, 7.2, 4.8, 2.8, 1.3]) * big; r = np.array([31, -7.0, 0]); L = np.array([9, 9, 9, 8.4, 7.6, 6.8, 5.8, 4.6]) * big
        chain(J, r, (0.3, 1, 0), (-1, 0, 0), W * 0.86, W * 0.72, L, 10.5, 0, ("rock", "pale", "pale", "white", "white", "white", "white", "white")); chain(J, r, (0.3, 1, 0), (-1, 0, 0), W * 0.2, W * 0.72 + 1.2, L[:6], 10.5, 0, ("ink", "ink", "gold", "gold", "gold", "glow")); [box(J, r + [0, 7 + 0.5 * j, 0], (W[0] * 1.05, 3.2, W[0] * 0.95), yaw(45 * j) @ roll(-14), "gold" if j else "ink") for j in range(2)]
        for j in range(3): box(J, (31 + rnd.uniform(-4, 9), rnd.uniform(-2, 5), rnd.uniform(-10, 10)), rnd.uniform(6, 11, 3), yaw(rnd.uniform(0, 90)) @ pitch(rnd.uniform(-30, 30)), "rock" if j else "pale")
        t0 = 0.018 * k; shut = f"math.clamp(({T} - {0.34 + 0.5 * t0:.3f}) / 0.13, 0, 1)"; mo[J] = {"position": [0, f"-66 * (1 - {up(t0, t0 + 0.17, 0.12)})", 0], "rotation": [0, 0, f"26 - 47 * {shut} * {shut} + 5 * math.sin(math.clamp(({T} - 0.5) / 0.25, 0, 1) * 180)"]}
    return mo

@model("tiger_gale", 1.5, TIGER, lit=("glow", "white", "gold", "steel"))
def tiger_gale():
    mo = {}; bone("root", None, (0, 0, 0))
    for i, (y, r, n, sp, lean) in enumerate(((7, 34, 4, 560, 0), (24, 27, 3, -680, 12), (42, 33, 4, 620, -14), (62, 25, 3, -740, 16))):
        tilt = bone(f"tilt{i}", "root", (0, y, 0)); b = bone(f"ring{i}", tilt, (0, y, 0)); mo[tilt] = {"rotation": [lean, 0, -lean * 0.6]}
        for k in range(n):
            a = 360 * k / n; span = 250 / n
            for dr, w, h, m, sh in ((0, 7.4, 9, "ink", 0), (3.2, 4.2, 6.6, "steel", 2), (5.6, 2.6, 4.2, "white", 5), (-3.4, 1.5, 6, "gold", 3)): hoop(b, (0, y, 0), r + dr, w, h, m, 7, a + sh, a + sh + span, taper=True)
        mo[b] = {"rotation": [0, f"{T} * {sp}", 0], "scale": [f"math.max(0.001, 0.35 + 0.65 * {up(0.04 * i, 0.3 + 0.04 * i, 0.1)} + 0.35 * math.clamp(({T} - 0.8) / 0.7, 0, 1))"] * 3}
    return mo

FIRE = {"char": rgb("2a0504 3e0806 5a0c06 780f05 961604"), "red": rgb("961604 b41e08 cc280c e23410 f04c12"), "orange": rgb("e23410 f45a12 ff7014 ff8416 ffa42c"), "gold": rgb("ff8416 ffa42c ffc038 ffd450 ffe484"), "hot": rgb("ffd040 ffe27c fff0a4 fff4b0 fffae1")}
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

@model("ember_spire", 1.6, FIRE, lit=("hot", "gold", "orange"))
def ember_spire():
    """A column of fire going up: four tongues wound about one another, each ribbed and lipped with char, whipping apart at the top; scraps torn off it."""
    mo = {}; rnd = np.random.default_rng(21); bone("root", None, (0, 0, 0)); n = 15; H = 112
    for s in range(5):
        hot = s == 4; b = bone("heart" if hot else f"rope{s}", "root", (0, 0, 0)); h = H * (0.8 if hot else (1.0, 0.8, 0.92, 0.7)[s]); r = lambda u: 2.0 if hot else 8 + 12 * (1 - u) ** 3 + 5 * math.sin(6 * u)
        P = np.array([[r(u) * math.cos(5.2 * u + s * 1.571), h * u - 3, r(u) * math.sin(5.2 * u + s * 1.571)] for u in np.linspace(0, 1, n + 1)])
        for i in range(n):
            u = (i + 0.5) / n; d = P[i + 1] - P[i]; c = (P[i] + P[i + 1]) / 2; o = D.unit(c * [1, 0, 1] + [1e-3, 0, 0]); F = D.frame_of(d, np.cross(UP, o)); L = np.linalg.norm(d) * 1.3; w = (13 if hot else 17) * math.sin(math.pi * min(1, 0.3 + 0.7 * u)) ** 0.9 + 1.4
            if hot: box(b, c, (w, w, L), F, "hot" if u < 0.55 else "gold"); continue
            box(b, c, (w, w * 0.5, L), F, "red" if u < 0.7 else "char"); box(b, c + o * 1.2, (w * 0.66, w * 0.5, L), F, "orange"); u < 0.6 and box(b, c + o * 2.2, (w * 0.3, w * 0.5, L), F, "gold")
            if i % 3 == s % 3 and 0 < i < n - 1: z = 1.25 - 0.5 * u; chain(b, c + o * w * 0.12, UP * 1.0 + o * 0.62 - np.cross(UP, o) * 0.25, np.cross(UP, o), np.array((11, 11.5, 9.5, 6.4, 2.4)) * z, np.array((5, 4.6, 3.8, 2.8, 1.4)) * z, np.array((8, 8, 7.4, 6.6, 5.6)) * z, -13, 5, ("orange", "orange", "red", "red", "char")); chain(b, c + o * (w * 0.12 + 1.4), UP * 1.0 + o * 0.62 - np.cross(UP, o) * 0.25, np.cross(UP, o), np.array((5, 5, 3.4)) * z, np.array((5, 4.6, 3.8)) * z, np.array((8, 8, 7.4)) * z, -13, 5, ("gold", "gold", "orange"))
        mo[b] = {"rotation": [f"2.5 * math.sin({T} * 460 + {90 * s})", f"-{T} * {360 if hot else 250}", f"2.5 * math.cos({T} * 420 + {90 * s})"], "scale": [f"(0.6 + 0.4 * {up(0, 0.25)})", f"math.max(0.001, {up(0.02 * s, 0.24 + 0.02 * s, 0.18)} * (1 + 0.07 * math.sin({T} * 800 + {80 * s})))", f"(0.6 + 0.4 * {up(0, 0.25)})"]}
    return mo

@model("tiger_crag", 1.6, TIGER, lit=("glow", "gold"))
def tiger_crag():
    """The ground broken by a blow: slabs of it heaved up in two rings and tipped outward, rough and none alike, gold fire in the cracks between; loose blocks thrown off."""
    mo = {}; rnd = np.random.default_rng(17); bone("root", None, (0, 0, 0))
    for r0, N, big, t0, lean in ((15, 7, 1.0, 0.0, 34), (33, 10, 0.8, 0.07, 52)):
        for k in range(N):
            a = 360 * k / N + rnd.uniform(-11, 11); o, t = about(a); q = o * r0 * rnd.uniform(0.9, 1.12); z = big * rnd.uniform(0.7, 1.3); b = bone(f"slab{r0}_{k}", "root", q); le = math.radians(lean + rnd.uniform(-9, 9)); n_ = D.unit(UP * math.cos(le) - o * math.sin(le)); al = D.unit(o * math.cos(le) + UP * math.sin(le)); F = np.stack([np.cross(n_, al), n_, al], 1) @ yaw(rnd.uniform(-16, 16)); at = lambda x, y, zz: q + F @ np.array([x, y, zz]) * z
            box(b, at(0, 0, 5), np.array((19, 7, 17)) * z, F, "rock"); box(b, at(rnd.uniform(-4, 4), -0.4, 14), np.array((12, 6, 9)) * z, F @ yaw(rnd.uniform(-20, 20)), "rock"); box(b, at(-0.6, 3.2, 5.4), np.array((17, 2.4, 15)) * z, F, "pale"); box(b, at(2, 4.0, 3), np.array((9, 1.8, 8)) * z, F @ yaw(14), "white")
            box(b, at(-4.5, 4.2, 6), np.array((1.1, 1.4, 13)) * z, F @ yaw(24), "ink"); box(b, at(4.5, 4.3, 8), np.array((1.0, 1.4, 9)) * z, F @ yaw(-31), "ink"); box(b, at(0, -4.4, 4), np.array((13, 2.2, 13)) * z, F, "gold")
            mo[b] = {"position": [0, f"-26 + 26 * {up(t0, t0 + 0.13, 0.35)}", 0], "rotation": [f"{-16 * t[0]:.2f} * (1 - {up(t0, t0 + 0.24, 0.3)})", 0, f"{-16 * t[2]:.2f} * (1 - {up(t0, t0 + 0.24, 0.3)})"]}
    for k in range(9):                                                                        # the cracks, running out from the middle
        c = bone(f"crack{k}", "root", (0, 0, 0)); a = 40 * k + rnd.uniform(-8, 8); p = np.array([0, 0.4, 0.0])
        for i in range(6): o, _ = about(a + rnd.uniform(-26, 26)); d = o * 8.6; w = 4.6 - 0.65 * i; F = D.frame_of(d, UP); box(c, p + d / 2, (w * 1.7, 0.7, 10), F, "ink"); box(c, p + d / 2 + [0, 0.3, 0], (w * 0.6, 0.8, 9.6), F, "glow" if i < 3 else "gold"); p = p + d
        mo[c] = {"scale": [f"math.max(0.001, {up(0, 0.14)})", 1, f"math.max(0.001, {up(0, 0.14)})"]}
    for k in range(12):                                                                       # what flies off
        a = 30 * k + rnd.uniform(-9, 9); o, _ = about(a); b = bone(f"chip{k}", "root", o * 14 + [0, 4, 0]); z = rnd.uniform(4, 8); box(b, o * 14 + [0, 4, 0], (z, z * 0.7, z * 1.2), yaw(a) @ pitch(24), "rock"); box(b, o * 14 + [0, 4 + z * 0.3, 0], (z * 0.8, z * 0.4, z), yaw(a) @ pitch(24), "pale"); v = rnd.uniform(40, 66); h = rnd.uniform(120, 190)
        mo[b] = {"position": [f"{o[0] * v:.1f} * {T}", f"math.max(-6, {h:.0f} * {T} - 190 * {T} * {T})", f"{o[2] * v:.1f} * {T}"], "rotation": [f"{T} * {rnd.uniform(200, 460):.0f}", f"{T} * 190", 0]}
    return mo
