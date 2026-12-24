"""What the White Tiger's Axe and the Vermilion Bird's dagger call up when their wielder sneaks and jumps (v6.29). Registered with the rest by tools/spectacle3d.py.

  tiger_talons  천조파산: three claws of the Tiger, eleven blocks long, alone: they hang in the sky beyond the field, strike, and are dragged back through the ground to the wielder
  tiger_gorge     the three rents they leave, opening behind them as they come. (It is done twice, from the right and from the left: the two cross where the wielder comes down.)
  tiger_upheaval  the wielder is down: the ground flung up round the place
  ember_wings     염익낙화: the Vermilion Bird itself, up out of the earth behind the field, looking at the wielder: it beats its wings twice over the foes, rears, and shuts them on the field as the wielder stoops

The first three are drawn at size 4 (4 units to a block) and look along -z, the way the wielder does; the Bird at size 1.2, looking at the wielder. The times: BP/scripts/tiger.js TALON, BP/scripts/jujak.js WING.
"""
import math
import numpy as np
import spectacle3d as S
import phoenix3d as PH
from spectacle3d import T, bone, box, chain, model, up, yaw, roll, pitch, D
from beastfx3d import TIGER, UP
from colossus3d import V_, ease
X = V_(1, 0, 0); A = lambda *v: np.array(v, float)

def seq(*K):
    """A value that goes from key to key, (time, value), easing in and out of each."""
    s = f"{K[0][1]:g}"
    for (a, v), (b, w) in zip(K, K[1:]):
        if w != v: s += f" + ({w - v:g}) * {ease(a, b)}"
    return s

FAR, NEAR = -58.0, -13.0; STRIKE, DRAG0, DRAG1 = 0.50, 0.60, 1.25; SKEW = 38.0; LANES = ((-15.0, 5.0), (0.0, -4.0), (15.0, 1.0))      # (s, and units: each claw's own line, and how far it hangs back; SKEW: they come across the wielder's line, by so many degrees, that the hook of them is seen)
def reach(z):
    """When the claws, dragged from FAR to NEAR, pass z."""
    f = max(0.0, min(1.0, (z - FAR) / (NEAR - FAR))); lo, hi = 0.0, 1.0
    for _ in range(24): m = (lo + hi) / 2; lo, hi = (m, hi) if m * m * (3 - 2 * m) < f else (lo, m)
    return DRAG0 + (DRAG1 - DRAG0) * lo

@model("tiger_talons", 1.95, TIGER, lit=("glow", "white", "gold"))
def tiger_talons():
    mo = {}; r = np.random.default_rng(5); bone("root", None, (0, 0, 0))
    for k, (x, dz) in enumerate(LANES):
        g = 1.0 if k == 1 else 0.86; p = V_(x, 0, dz); lane = bone(f"lane{k}", "root", p); b = bone(f"claw{k}", lane, p)
        # a hook: from its root, high up, out and down, and in again to a point that looks back at the wielder
        N = 17; ang = np.linspace(-46, 82, N); L = 4.5 * g; P = [V_(x, 0, 0)]
        for a in ang: d = V_(0, -math.cos(math.radians(a)), math.sin(math.radians(a))); P.append(P[-1] + d * L)
        P = np.array(P); P[:, 1] -= P[:, 1].min() + 6; P[:, 2] += dz - P[-1][2]
        for i in range(N):
            u = (i + 0.5) / N; d = D.unit(P[i + 1] - P[i]); c = (P[i] + P[i + 1]) / 2; q = math.sin(math.pi * min(1.0, max(0.0, 0.5 * u / 0.42 if u < 0.42 else 0.5 + 0.5 * (u - 0.42) / 0.58))) ** 0.75; h = g * (1.6 + 12.4 * q); w = g * (1.3 + 7.4 * q); F = D.frame_of(d, X); n = np.cross(d, X); n = n if n[2] < 0 else -n      # (a crescent, fine at both its ends; n: outward, over its back)
            m = ("rock", "steel", "pale", "pale", "white", "white")[min(5, int(u * 8))] if u < 0.75 else "white"
            box(b, c, (w, h * 0.8, L * 1.24), F, m); box(b, c + n * h * 0.24, (w * 0.7, h * 0.66, L * 1.26), F, "pale" if u < 0.2 else "white"); box(b, c - n * h * 0.40, (w * 0.62, h * 0.32, L * 1.25), F, "rock" if u < 0.12 else "steel" if u < 0.34 else "pale"); box(b, c - n * h * 0.52, (w * 0.16, h * 0.2, L * 1.26), F, "ink" if u < 0.12 else "gold" if u < 0.6 else "glow")
            for sd in (1, -1): box(b, c + X * sd * w * 0.44 + n * h * 0.05, (w * 0.16, h * 0.16, L * 1.26), F, "gold" if 0.12 < u < 0.8 else m)      # (a gilt groove down either flank)
        t0 = 0.03 * abs(k - 1)
        mo[lane] = {"position": [0, 0, seq((DRAG0, FAR - 0), (DRAG1, NEAR))]}
        fall = f"math.clamp(({T} - {0.40 + t0:.3f}) / {STRIKE - 0.40:.3f}, 0, 1)"
        mo[b] = {"position": [0, f"150 - 96 * {ease(0.0, 0.26 + t0)} - 54 * {fall} * {fall} + 46 * {ease(DRAG1 + 0.02, DRAG1 + 0.6)}", seq((DRAG1 + 0.02, 0), (DRAG1 + 0.6, -34))],
                 "rotation": [f"(-16) * {ease(0.12, 0.38)} + 26 * {fall} + (-12) * {ease(DRAG0, DRAG1)} + (-10) * {ease(DRAG1, DRAG1 + 0.5)}", 0, f"{(k - 1) * 4} * {fall}"]}
    for k in range(27):                                              # clods off each, as they come
        x, dz = LANES[k % 3]; z = FAR + (NEAR - FAR) * (k + 1) / 28; t0 = reach(z); p = V_(x + r.uniform(-3, 3), 2, z + dz); e = r.uniform(2.0, 4.4); b = bone(f"d{k}", "root", p); chain(b, p, V_(r.uniform(-1, 1), 1, 0.3), X, (e, e * 0.8, e * 0.35), (e * 0.7, e * 0.6, e * 0.3), (e, e * 0.9, e * 0.7), 8, 8, ("rock", "steel", "white")); q = f"math.max(0, {T} - {t0:.3f})"
        mo[b] = {"scale": f"({T} > {t0:.3f} ? 1 : 0.001)", "position": [f"{r.uniform(-26, 26):.0f} * {q}", f"math.max(-14, {r.uniform(56, 104):.0f} * {q} - 110 * {q} * {q})", f"{r.uniform(8, 34):.0f} * {q}"], "rotation": [f"{r.uniform(-360, 360):.0f} * {q}", 0, f"{r.uniform(-360, 360):.0f} * {q}"]}
    return mo

@model("tiger_gorge", 2.8, TIGER, lit=("glow", "white", "gold"))
def tiger_gorge():
    mo = {}; r = np.random.default_rng(11); bone("root", None, (0, 0, 0)); n = 0
    def rise(b, t0, deep, dt=0.13, over=0.16): mo[b] = {"position": [0, f"-{deep:.0f} * (1 - {up(t0, t0 + dt, over)})", 0]}
    for k, (x, dz) in enumerate(LANES):
        M = 13
        for i in range(M):
            f = i / (M - 1); z = FAR + (NEAR - 4 - FAR) * f + dz; t0 = reach(z - dz) + 0.01; big = (0.55 + 0.75 * math.sin(math.pi * min(1, f * 0.9 + 0.12))) * (1 if k == 1 else 0.86)
            for sd in (1, -1):                                       # the ground on either side stands up in slabs, leaning out from the cut, long and short
                g = big * r.uniform(0.62, 1.28); p = V_(x + sd * r.uniform(1.6, 2.6), -3, z + r.uniform(-1, 1)); d = V_(sd * r.uniform(0.34, 0.72), 1, r.uniform(-0.05, 0.34)); w = V_(0, 0.1, 1); b = bone(f"g{n}", "root", p); n += 1
                chain(b, p, d, w, A(5.6, 5.2, 4.2, 2.2) * (0.7 + 0.3 * g), A(3.4, 3.1, 2.5, 1.5) * (0.7 + 0.3 * g), A(4.6, 4.6, 4.2, 3.6) * g, r.uniform(-5, 5), 0, ("ink", "rock", "steel", "pale")); chain(b, p + V_(-sd * 0.9, 0.3, 0), d, w, A(4.6, 4.2, 3.2, 1.5) * (0.7 + 0.3 * g), A(2.6, 2.4, 2.0, 1.2), A(4.6, 4.6, 4.2, 3.6) * g, r.uniform(-5, 5), 0, ("gold", "gold", "rock", "steel") if (i + k) % 3 else ("glow", "gold", "gold", "pale")); rise(b, t0 + r.uniform(0, 0.03), 26 * g + 4)
            if i % 2: b = bone(f"h{n}", "root", V_(x, -2, z)); n += 1; e = r.uniform(0.7, 1.2); chain(b, V_(x, -3, z), UP + V_(r.uniform(-0.2, 0.2), 0, 0.25), X, A(2.6, 2.4, 1.6, 0.7) * e, A(2.6, 2.2, 1.5, 0.7) * e, A(3.2, 3.2, 3.0, 2.6) * e, 6, 6, ("gold", "glow", "glow", "white")); rise(b, t0 + 0.05, 16)      # (and gold light in it)
    return mo

@model("tiger_upheaval", 2.1, TIGER, lit=("glow", "white", "gold"))
def tiger_upheaval():
    """The ground flung up round the place in a half ring, away from the wielder, the tallest straight ahead."""
    mo = {}; r = np.random.default_rng(12); bone("root", None, (0, 0, 0)); SLAM = 0.0
    def rise(b, t0, deep, dt, over): mo[b] = {"position": [0, f"-{deep:.0f} * (1 - {up(t0, t0 + dt, over)})", 0]}
    for ring, (R, m, H) in enumerate(((13.0, 7, 0.55), (21.5, 9, 0.95), (32.0, 11, 1.35))):
        for k in range(m):
            f = (k - (m - 1) / 2) / ((m - 1) / 2); a = math.radians(96 * f + r.uniform(-7, 7)); o = V_(math.sin(a), 0, -math.cos(a)); g = H * (1.18 - 0.5 * abs(f)) * r.uniform(0.6, 1.3); p = o * (R + r.uniform(-1.2, 1.6)) - UP * 6; w = D.unit(V_(-o[2], 0, o[0]) + o * r.uniform(-0.3, 0.3)); d = UP + o * r.uniform(0.42, 0.95) + w * r.uniform(-0.34, 0.34); b = bone(f"c{ring}_{k}", "root", p)
            W = A(14.5, 14, 12.4, 9.0, 4.0) * (0.55 + 0.45 * g); Hh = A(6.6, 6.2, 5.4, 4.2, 2.2) * (0.55 + 0.45 * g); L = A(9.2, 9.0, 8.6, 7.8, 6.6) * g
            chain(b, p, d, w, W, Hh, L, 0, -2, ("ink", "rock", "rock", "steel", "steel")); nn = np.cross(D.unit(d), w); nn = nn if nn @ o < 0 else -nn; chain(b, p + nn * Hh[0] * 0.42, d, w, W * 0.6, Hh * 0.5, L * 1.01, 0, -2, ("ink", "rock", "steel", "steel", "pale")); chain(b, p + nn * Hh[0] * 0.5 + w * W[0] * 0.33, d, w, W * 0.12, Hh * 0.5, L * 1.02, 0, -2, ("gold", "gold", "gold", "glow", "white")); rise(b, SLAM + 0.05 * ring + 0.03 * abs(f), 52 * g + 6, 0.17, 0.2)
    for k in range(24):
        a = r.uniform(-1.9, 1.9); o = V_(math.sin(a), 0, -math.cos(a)); p = o * 11 + UP * 2; e = r.uniform(2.2, 5); b = bone(f"d{k}", "root", p); chain(b, p, o + UP, V_(o[2], 0, -o[0]), (e, e * 0.8, e * 0.35), (e * 0.7, e * 0.55, e * 0.3), (e, e * 0.9, e * 0.7), 9, 7, ("rock", "steel", "white") if k % 3 else ("gold", "gold", "glow")); q = f"math.max(0, {T} - {SLAM:.2f})"; v = o * r.uniform(24, 80)
        mo[b] = {"scale": f"({T} > {SLAM:.2f} ? 1 : 0.001)", "position": [f"{-v[0]:.0f} * {q}", f"math.max(-20, {r.uniform(70, 150):.0f} * {q} - 120 * {q} * {q})", f"{v[2]:.0f} * {q}"], "rotation": [f"{r.uniform(-300, 300):.0f} * {q}", 0, f"{r.uniform(-300, 300):.0f} * {q}"]}
    return mo

OPEN, BEAT1, BEAT2, STOOP, LAND = 0.50, 0.86, 1.46, 1.96, 2.20                 # (s: spread; at the foot of each beat; it stoops over them; its wings are shut)
@model("ember_wings", 3.3, PH.MATS, lit=PH.LIT)
def ember_wings():
    keep = dict(D.BONES); PH.assemble(); new = dict(D.BONES); D.BONES.clear(); D.BONES.update(keep); D.BONES.update(new); mo = {}
    bob = seq((BEAT1 - 0.16, 0), (BEAT1, 14), (BEAT1 + 0.3, 0), (BEAT2 - 0.17, -4), (BEAT2, 18), (BEAT2 + 0.34, 4), (STOOP, 10), (LAND, -14), (LAND + 0.25, 6))
    mo["phoenix"] = {"position": [0, f"{seq((0.0, -270), (0.36, 0))} + {bob}", seq((STOOP, 0), (LAND, -26), (LAND + 0.3, -8))]}
    mo["body"] = {"rotation": [seq((0.1, 18), (OPEN, -8), (BEAT1 - 0.16, -12), (BEAT1, 12), (BEAT1 + 0.3, -8), (BEAT2 - 0.17, -14), (BEAT2, 14), (BEAT2 + 0.34, -14), (STOOP, -20), (LAND, 30), (LAND + 0.3, -6)), 0, 0]}
    mo["neck"] = {"rotation": [seq((0.1, 24), (OPEN, -10), (BEAT1, 10), (BEAT1 + 0.3, -8), (BEAT2, 12), (BEAT2 + 0.34, -16), (STOOP, -26), (LAND, 22), (LAND + 0.3, -8)), 0, 0]}
    mo["head"] = {"rotation": [seq((0.1, 10), (OPEN, 16), (BEAT1, 4), (BEAT1 + 0.3, 16), (BEAT2, 2), (BEAT2 + 0.34, 20), (STOOP, 26), (LAND, -8), (LAND + 0.3, 10)), 0, 0]}
    Z = [(0.1, 34), (OPEN, 6), (BEAT1 - 0.17, 16), (BEAT1, -72), (BEAT1 + 0.32, 14), (BEAT2 - 0.18, 24), (BEAT2, -80), (BEAT2 + 0.34, 20), (STOOP, 30), (LAND, -36), (LAND + 0.18, 4), (LAND + 0.9, 12)]
    ZB = [(0.12, 34), (OPEN + 0.04, -4), (BEAT1 - 0.12, -16), (BEAT1 + 0.02, 12), (BEAT1 + 0.22, -26), (BEAT2 - 0.12, -12), (BEAT2 + 0.02, 14), (BEAT2 + 0.24, -28), (STOOP, 4), (LAND + 0.02, 10), (LAND + 0.22, 0)]
    ZC = [(0.14, 30), (OPEN + 0.10, 0), (BEAT1 - 0.09, -16), (BEAT1 + 0.05, 18), (BEAT1 + 0.28, -26), (BEAT2 - 0.09, -14), (BEAT2 + 0.05, 20), (BEAT2 + 0.30, -28), (STOOP + 0.04, 6), (LAND + 0.04, 16), (LAND + 0.26, 0)]
    Y = [(BEAT1 - 0.17, -10), (BEAT1, 22), (BEAT1 + 0.3, -10), (BEAT2 - 0.18, -12), (BEAT2, 26), (BEAT2 + 0.34, -8), (STOOP, -14), (LAND, 66), (LAND + 0.18, -4)]      # (forward: +)
    for nm, sg in (("L", 1), ("R", -1)):
        for b, K in ((f"wing{nm}", Z), (f"wingB{nm}", ZB), (f"wingC{nm}", ZC)): mo[b] = {"rotation": [0, f"{sg} * ({seq(*Y)})" if b == f"wing{nm}" else 0, f"{-sg} * ({seq(*K)})"]}
    for i in range(5): mo[f"plume{i}"] = {"rotation": [f"math.sin({T} * 330 - {60 + i * 23}) * 9", f"math.sin({T} * 210 - {i * 51}) * 7", f"math.sin({T} * 260 - {i * 37}) * 6"]}
    return mo

NAMES = {"tiger_talons": ("Talons of Heaven", "하늘 발톱"), "tiger_gorge": ("The Raked Ground", "찢긴 땅"), "tiger_upheaval": ("The Broken Mountain", "솟구친 땅"), "ember_wings": ("The Vermilion Bird", "주작")}
VIEW = {"tiger_talons": (160, 14, 2.0, 24), "tiger_gorge": (160, 24, 2.2, 10), "tiger_upheaval": (160, 24, 2.2, 10), "ember_wings": (180, 4, 1.2, 70)}
