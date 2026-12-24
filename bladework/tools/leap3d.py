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
import domain3d as DM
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

SUN = {"white": ((255, 226, 150), (255, 236, 176), (255, 244, 202), (255, 250, 224), (255, 254, 242)), "gold": ((236, 132, 22), (248, 158, 34), (255, 184, 52), (255, 206, 84), (255, 226, 128)), "orange": ((190, 62, 14), (214, 80, 16), (234, 98, 22), (246, 120, 34), (252, 146, 54)),
       "red": ((112, 20, 14), (134, 28, 16), (156, 36, 18), (176, 46, 20), (196, 60, 26)), "deep": ((50, 8, 14), (62, 11, 16), (74, 14, 18), (86, 18, 20), (100, 23, 22)), "soot": ((16, 5, 8), (26, 8, 9), (62, 16, 11), (72, 21, 14), (84, 28, 17))}
def lick(b, p, d, side, L, W, cols, r, n=9, curl=26.0, wave=16.0, thick=0.4, core=None, wisps=1, k=None):
    """One tongue of flame, as a brush would draw it: a long stroke from `p` along `d`, that swells a little, sways, bends over by `curl` degrees and runs out to a hair. Every piece of it is much longer than it is
    broad, so that no box is to be seen. `cols`: its colours from root to tip; `core`: those of the thinner, hotter stroke laid on it; `wisps`: how many hairs part from its edge."""
    d = D.unit(d); side = D.unit(side - d * float(side @ d)); face_ = np.cross(d, side); k = k or (1 if r.random() < 0.5 else -1); ph = r.uniform(0, 6.28); P = [np.array(p, float)]; ds = []
    for i in range(n):
        u = (i + 0.5) / n; a = math.radians(curl * u ** 1.4 * k + wave * math.sin(4.6 * u + ph) * u ** 0.5); q = d * math.cos(a) + side * math.sin(a); ds.append(q); P.append(P[-1] + q * L / n * (1.2 - 0.4 * u))
    wd = lambda u: W * (math.sin(math.pi * min(1, 0.02 + 0.80 * u)) ** 0.8) * (1 - u) ** 0.62 + 0.03 * W * (1 - u) + 0.12
    for i in range(n):
        u = (i + 0.5) / n; F = D.frame_of(ds[i], face_); c = (P[i] + P[i + 1]) / 2; l = float(np.linalg.norm(P[i + 1] - P[i])) * 1.3; w = wd(u); box(b, c, (w, w * thick + 0.25, l), F, cols[min(len(cols) - 1, int(u * len(cols)))])
        if core and u < 0.74: ww = wd(u / 0.74) * 0.42; box(b, c + face_ * 0.02 + F[:, 0] * w * 0.10 * k, (ww, w * thick + 0.75, l), F, core[min(len(core) - 1, int(u / 0.74 * len(core)))])
    for j in range(wisps):                                           # hairs of it, parting from its edge
        i = int(n * (0.3 + 0.32 * j)); sg = 1 if (j % 2 == 0) == (k > 0) else -1; p2 = P[i] + side * sg * wd(i / n) * 0.35; q = D.unit(ds[i] + side * sg * 0.55); m = 4; l = L * 0.38
        for t in range(m): f = (t + 0.5) / m; q2 = D.unit(q - side * sg * 0.5 * f + d * 0.25 * f); w = W * 0.30 * (1 - f) + 0.10; box(b, p2 + q2 * l / m / 2, (w, w * thick + 0.2, l / m * 1.3), D.frame_of(q2, face_), cols[min(len(cols) - 1, int((0.35 + 0.6 * f) * len(cols)))]); p2 = p2 + q2 * l / m

@model("ember_dawn", 3.3, SUN, lit=("white", "gold", "orange"))
def ember_dawn():
    """The sun that comes down out of the sky behind the Vermilion Bird, at size 5 forty blocks across, so near that it is most of what there is to see: dark crimson, that the Bird may stand out against
    it, white hot on its underside, broken all over by molten cracks that run up out of that, and a crown of fire about it. It falls fast, hangs low over the ground and goes on sinking, and as the wings shut it is down. It swells at each beat of the wings; as they shut it splits along the cracks,
    and the white heart of it is seen."""
    mo = {}; r = np.random.default_rng(31); R = 66.0; fl = A(1, 1, 0.42); O = V_(0, 74, 12 + R * 0.42); bone("root", None, (0, 0, 0)); beat = lambda k: seq((BEAT1 - 0.1, 1), (BEAT1 + 0.04, 1 + k), (BEAT1 + 0.36, 1), (BEAT2 - 0.1, 1), (BEAT2 + 0.04, 1 + k * 1.2), (BEAT2 + 0.4, 1), (STOOP, 1), (LAND, 1 + k * 1.5), (LAND + 0.7, 1 + k * 5))
    sun = bone("sun", "root", O); mo[sun] = {"position": [0, f"176 * (1 - math.clamp({T} / 0.8, 0, 1)) * (1 - math.clamp({T} / 0.8, 0, 1)) + {seq((0.0, 22), (BEAT2, 9), (STOOP, 5), (LAND, -22), (LAND + 1.0, -30))}", 0], "scale": beat(0.03)}
    at = lambda a, b: V_(math.sin(b) * math.cos(a), math.sin(a), -math.cos(b) * math.cos(a))                 # (a: up from its middle, b: aside; b = 0 looks at the wielder. It is flattened, `fl`, front to back)
    on = lambda o, h=0.0: O + o * R * fl + D.unit(o / fl) * h
    FOOT = at(math.asin(-0.80), 0)                                                                          # (its underside, seen from the field)
    def heat(o): d = o - FOOT; return math.sqrt((d[0] * 0.72) ** 2 + (d[1] * 1.15) ** 2)
    # the crust, in fourteen great pieces, each a bone: they part as it splits
    seeds = [at(a, b) for a, b in ((-1.0, 0), (-0.62, -0.95), (-0.45, 0.2), (-0.58, 1.05), (-0.1, -1.3), (-0.08, -0.62), (0.05, 0.42), (0.02, 1.2), (0.45, -1.1), (0.5, -0.12), (0.55, 0.85), (1.0, -0.8), (0.98, 0.75), (1.4, 0))]
    for k, s in enumerate(seeds):
        b = bone(f"c{k}", "sun", on(s)); g = r.uniform(12, 24); q = seq((BEAT1 - 0.03, 0), (BEAT1 + 0.05, 0.16), (BEAT1 + 0.4, 0), (BEAT2 - 0.03, 0), (BEAT2 + 0.05, 0.22), (BEAT2 + 0.42, 0.04), (LAND - 0.04, 0.04)) + f" + 7 * math.max(0, {T} - {LAND - 0.02:.2f})"; mo[b] = {"position": [f"{-s[0] * g:.1f} * ({q})", f"{s[1] * g:.1f} * ({q})", f"{s[2] * g * 0.6:.1f} * ({q})"], "rotation": [f"{r.uniform(-7, 7):.1f} * ({q})", f"{r.uniform(-7, 7):.1f} * ({q})", 0]}
    whose = lambda o: max(range(14), key=lambda k: float(seeds[k] @ o))
    N = 27; dv = math.pi / N; wob = r.uniform(0, 6.28, 6)
    for i in range(N):
        v = -math.pi / 2 + dv * (i + 0.5); n = max(3, round(math.pi * math.cos(v) / dv)); da = math.pi / n
        for j in range(n):
            a = -math.pi / 2 + da * (j + 0.5); o = at(v, a); t = V_(math.cos(a), 0, math.sin(a)) * math.cos(v) * da * R * fl; u = np.cross(o, V_(math.cos(a), 0, math.sin(a))) * dv * R * fl; F = np.stack([D.unit(t), D.unit(np.cross(D.unit(o / fl), D.unit(t))), D.unit(o / fl)], 1)
            z = heat(o) + 0.045 * math.sin(7 * o[0] + wob[0]) + 0.04 * math.sin(9 * o[1] + 4 * o[0] + wob[1]) + 0.05 * math.sin(15 * o[0] - 6 * o[1] + wob[2]); edge = abs(o[2]); m = "white" if z < 0.17 else "gold" if z < 0.31 else "orange" if z < 0.47 else "red" if z < 0.66 else "deep"
            box(f"c{whose(o)}", on(o, -2), (float(np.linalg.norm(t)) * 1.06, float(np.linalg.norm(u)) * 1.06, 4), F, m)
    # the fire that crawls over its face: long strokes, laid close, all running up and out from its underside, as grain runs in wood; so that it is no smooth ball
    for k in range(290):
        o = at(math.asin(r.uniform(-0.93, 0.98)), r.uniform(-1.42, 1.42)); z = heat(o); d = o - FOOT + V_(0.25 * math.sin(5 * o[1] + 3 * o[0]), 0, 0); d = D.unit(d - o * float(d @ o)); n_ = 4; e = r.uniform(4.6, 9.6); w = r.uniform(1.0, 2.9) * (1.2 if z < 0.7 else 1); b = f"c{whose(o)}"
        m = "white" if z < 0.22 else "gold" if z < 0.40 else "orange" if z < 0.66 else ("orange" if r.random() < 0.16 else "red" if r.random() < 0.66 else "soot") if z < 1.05 else ("red" if r.random() < 0.42 else "soot"); a = r.uniform(-9, 9)
        for i in range(n_):
            u = (i + 0.5) / n_; o2 = D.unit(o + d * e / R); p, q = on(o), on(o2); nn = D.unit((o + o2) / fl); dd = D.unit(q - p); F = np.stack([np.cross(dd, nn), dd, nn], 1); box(b, (p + q) / 2 + nn * 0.25, (max(0.25, w * math.sin(math.pi * (0.08 + 0.84 * u)) ** 0.8), float(np.linalg.norm(q - p)) * 1.25, 0.9 + 0.02 * (k % 9)), F, m); o = o2; t_ = np.cross(o, d); d = D.unit(d - o * float(d @ o) + t_ * math.sin(math.radians(a)))
            if o[2] > -0.12: break
    # the cracks, molten, that run up out of its foot, and fork, ever finer
    def crack(o, d, ln, wide, home, fork):
        for s in range(ln):
            d = D.unit(d - o * float(d @ o)); side = np.cross(o, d); e = r.uniform(3.5, 8.5); o2 = D.unit(o + D.unit(d + side * r.normal(0, 0.55)) * e / R)
            if o2[2] > -0.12: return
            c = D.unit(o + o2); p, q = on(o), on(o2); L = float(np.linalg.norm(q - p)); dd = D.unit(q - p); nn = D.unit(c / fl); F = np.stack([np.cross(dd, nn), dd, nn], 1); u = s / ln; w = wide * (1 - 0.8 * u) + 0.12; k = whose(c); mid = (p + q) / 2
            box(f"c{k}", mid + nn * 0.75, (w * 2.3, L * 1.12, 1.0), F, "orange" if u < 0.5 else "red"); box(f"c{k}", mid + nn * 1.15, (w, L * 1.14, 1.0), F, "white" if u < 0.3 else "gold" if u < 0.7 else "orange")
            if fork and s % 5 == 3: crack(o2, home + side * (0.9 if s % 2 else -0.9), max(3, (ln - s) * 2 // 3), w * 0.62, home + side * (0.5 if s % 2 else -0.5), fork - 1)
            o = o2; d = D.unit(d * 0.45 + home)
    for a, ln in ((-84, 9), (-60, 14), (-37, 19), (-14, 21), (12, 21), (35, 19), (58, 14), (82, 9)):
        a = math.radians(a + r.uniform(-5, 5)); h = V_(math.sin(a), math.cos(a), 0); o = D.unit(FOOT + h * 0.10); crack(o, h, ln, r.uniform(0.9, 1.6), h, 2)
    # its heart, seen between them once it has split
    h = bone("heart", "sun", O)
    for i in range(9):
        v = -math.pi / 2 + math.pi * (i + 0.5) / 9; n = max(3, round(9 * math.cos(v)))
        for j in range(n): a = -math.pi / 2 + math.pi * (j + 0.5) / n; o = at(v, a); t = V_(math.cos(a), 0, math.sin(a)); box(h, O + o * R * fl * 0.70, (R * 0.27, R * 0.27, 2), np.stack([t, np.cross(o, t), o], 1), "white" if o[2] < -0.45 else "gold")
    # its crown of fire: three wreaths, one behind another, of long licks that all lean with the same slow wind; and behind them rays, fine as needles, as about a sun gone dark
    for g in range(3):
        ring = bone(f"cor{g}", "sun", O); mo[ring] = {"rotation": [0, 0, f"{(3, -4, 5)[g]} * math.sin({T} * {(150, 120, 95)[g]} + {g * 80})"], "scale": beat(0.06 + 0.03 * g)}; M = (38, 30, 24)[g]
        for k in range(M):
            a = math.radians(360 * (k + 0.33 * g) / M + r.uniform(-3, 3)); o = V_(math.cos(a), math.sin(a), 0); t = V_(-o[1], o[0], 0); e = (20, 32, 48)[g] * (1 + 0.40 * math.sin(a * 5 + 2 * g)) * r.uniform(0.75, 1.25); lean = 0.9 * math.sin(a * 3 + 1.7 * g)
            lick(ring, O + o * (R - 5) + V_(0, 0, 1.5 + 4 * g), o + t * lean, t, e, (4.4, 5.4, 6.2)[g] * r.uniform(0.7, 1.2), (("gold", "orange", "orange", "red"), ("orange", "orange", "red", "red", "deep"), ("orange", "red", "red", "deep", "deep"))[g], r, n=(6, 7, 8)[g], curl=38, wave=20, core=(("white", "gold", "gold"), ("gold", "gold", "orange"), ("gold", "orange", "red"))[g], wisps=1 if k % 3 == 0 else 0)
    rays = bone("rays", "sun", O); mo[rays] = {"rotation": [0, 0, f"{T} * 2.5"], "scale": beat(0.05)}
    for k in range(64):
        a = 2 * math.pi * k / 64; o = V_(math.cos(a), math.sin(a), 0); L = (74, 26, 44, 26)[k % 4] * r.uniform(0.92, 1.08); p = O + o * (R + 2) + V_(0, 0, 13)
        for i in range(4): u = (i + 0.5) / 4; box(rays, p + o * L * u, ((1.5 if k % 4 == 0 else 0.9) * (1 - u) + 0.12, 0.6, L / 4 * 1.05), D.frame_of(o, V_(0, 0, 1)), ("gold", "gold", "orange", "red")[i])
    # waves of fire that run up over the face of it from its underside, and on past its crown into the sky: as it halts, at each beat, and as it comes down
    for g, t0 in enumerate((0.62, BEAT1, BEAT2, LAND)):
        w = bone(f"wave{g}", "sun", O); u = f"math.clamp(({T} - {t0:.2f}) / 0.62, 0, 1.6)"; h = f"math.min(0.72, -0.97 + 1.9 * {u})"
        mo[w] = {"scale": [f"({T} > {t0:.2f} && {T} < {t0 + 0.98:.2f} ? 1.05 * math.sqrt(1 - {h} * {h}) : 0.001)", f"({T} > {t0:.2f} && {T} < {t0 + 0.98:.2f} ? 1 : 0.001)", f"({T} > {t0:.2f} && {T} < {t0 + 0.98:.2f} ? 1.05 * math.sqrt(1 - {h} * {h}) : 0.001)"], "position": [0, f"{R:.0f} * (-0.97 + 1.9 * {u} * (1 + 0.9 * math.max(0, {u} - 0.8)))", 0]}
        for k in range(26):
            a = math.radians(-96 + 192 * k / 25 + r.uniform(-3, 3)); o = V_(math.sin(a), 0, -math.cos(a)); t = V_(math.cos(a), 0, math.sin(a)); p = O + o * (R + 1.5) * fl
            lick(w, p - V_(0, r.uniform(1, 6), 0), V_(o[0] * 0.2 + t[0] * 0.6 * math.sin(k * 0.7 + g), 1, -0.14), t, r.uniform(13, 30), r.uniform(3.2, 5.4), ("red", "orange", "gold", "orange", "red", "red"), r, n=5, curl=40, wave=18, core=("orange", "gold", "white", "gold"), wisps=1 if k % 3 == 0 else 0)
    # bolts of its fire that leap from it, now here and now there, each there only for an instant, and again
    for k in range(18):
        a = math.radians((-150 + 300 * ((k * 0.381966) % 1.0)) + 90); o = V_(math.cos(a), math.sin(a), 0); b = bone(f"bolt{k}", "sun", O + o * R); t = V_(-o[1], o[0], 0); p = O + o * R * r.uniform(0.72, 0.98) + V_(0, 0, -R * 0.2); d = D.unit(o + t * r.uniform(-0.7, 0.7) + V_(0, 0, -0.25)); n = int(r.integers(7, 12))
        t0 = (0.55, BEAT1 + 0.02, BEAT2 + 0.02, LAND + 0.02, 1.15, 1.8)[k % 6] + r.uniform(0, 0.1); on_ = " || ".join(f"({T} > {x:.2f} && {T} < {x + y:.2f})" for x, y in ((t0, 0.09), (t0 + 0.15, 0.12))); mo[b] = {"scale": f"(({on_}) ? 1 : 0.001)"}
        def bolt(p, d, n, w, fork):
            for s_ in range(n):
                z = D.unit(d + t * (1 if s_ % 2 else -1) * r.uniform(0.3, 1.0) + o * r.uniform(-0.2, 0.3)); L = r.uniform(5, 10); F = D.frame_of(z, V_(0, 0, 1)); c = p + z * L / 2; g_ = w * (1 - 0.7 * s_ / n); box(b, c, (g_ * 2.2, g_ * 1.4, L * 1.12), F, "gold"); box(b, c - V_(0, 0, 0.7), (g_ * 1.1, g_ * 1.4, L * 1.14), F, "white"); p = p + z * L
                if fork and s_ in (2, 4): bolt(p, D.unit(d + t * (1.1 if s_ == 2 else -1.1)), n // 2, w * 0.65, False)
        bolt(p, d, n, r.uniform(0.5, 0.95), k % 2 == 0)
    # fire that comes down with it out of the sky, in long streaks, before it and to either side, and into the ground
    for k in range(30):
        x = (1 if k % 2 else -1) * r.uniform(14, 104); z = r.uniform(-14, 26); p = V_(x, 0, z); b = bone(f"f{k}", "root", p); t0 = 0.12 + 2.3 * k / 30; v = r.uniform(330, 470); e = r.uniform(0.7, 1.5); d = V_(-0.16 * np.sign(x), 1, 0)
        lick(b, p, d, X, 58 * e, 2.6 * e, ("gold", "orange", "orange", "red", "deep"), r, n=6, curl=5, wave=5, core=("white", "white", "gold"), wisps=0)
        q = f"math.clamp({T} - {t0:.2f}, 0, 0.9)"; mo[b] = {"scale": f"({T} > {t0:.2f} ? 1 : 0.001)", "position": [f"{-0.16 * np.sign(x) * -1 * v:.0f} * ({260 / v:.2f} - {q}) * -1", f"math.max(-80, 260 - {v:.0f} * {q})", 0]}
    # black rock torn up out of the ground by it, against the light: it hangs, and is drawn up toward it, turning; and when it is down, flung away
    for k in range(36):
        x = (1 if k % 2 else -1) * r.uniform(12, 92); z = r.uniform(-4, 12); e = r.uniform(2.4, 8.5) * (0.55 + 0.6 * abs(x) / 92); p = V_(x, r.uniform(-7, 0), z); b = bone(f"r{k}", "root", p); d = V_(r.uniform(-0.8, 0.8), 1, r.uniform(-0.3, 0.3)); t0 = r.uniform(0.35, 1.0); rise = r.uniform(12, 74); q = f"math.max(0, {T} - {LAND:.2f})"; g = r.uniform(50, 120)
        e *= 0.62; sd = D.unit(V_(1, r.uniform(-0.5, 0.5), 0)); chain(b, p, d, sd, A(0.35, 0.95, 1.15, 0.85, 0.5, 0.18) * e, A(0.3, 0.5, 0.55, 0.45, 0.3, 0.15) * e, A(0.7, 0.8, 1.0, 1.1, 1.1, 1.0) * e, r.uniform(-7, 7), 5, ("soot",) * 6); chain(b, p + V_(0, 0, e * 0.3), d, sd, A(0.1, 0.18, 0.16, 0.12, 0.08) * e, A(0.2, 0.2, 0.2, 0.2, 0.2) * e, A(0.9, 1.0, 1.1, 1.1, 1.0) * e, 6, 0, ("gold", "orange", "orange", "red", "red"))
        mo[b] = {"position": [f"{x * 0.22:.1f} * {seq((t0, 0), (LAND, 1))} - {np.sign(x) * g:.0f} * {q}", f"{seq((t0, -28), (t0 + 0.2, 0))} + {rise:.0f} * {seq((t0 + 0.05, 0), (LAND, 1))} + {r.uniform(30, 90):.0f} * {q} - 110 * {q} * {q}", f"{-r.uniform(5, 30):.0f} * {q}"], "rotation": [f"{r.uniform(-70, 70):.0f} * math.max(0, {T} - {t0:.2f}) + {r.uniform(-260, 260):.0f} * {q}", f"{r.uniform(-60, 60):.0f} * math.max(0, {T} - {t0:.2f})", f"{r.uniform(-60, 60):.0f} * math.max(0, {T} - {t0:.2f}) + {r.uniform(-260, 260):.0f} * {q}"]}
    return mo

@model("ember_galaxy", 5.2, SUN, lit=("white", "gold", "orange", "red"))
def ember_galaxy():
    """What the sun leaves when it bursts, at size 5 forty blocks across: all its fire flung out level from the one place, and caught there, wheeling, into a galaxy of flame that tilts up over the field: a heart
    of white heat, two great arms of fire and two less, dark lanes of soot between, embers by the hundred. The inner of it goes round faster than the outer. It opens out as it goes, and burns away from the heart."""
    mo = {}; r = np.random.default_rng(77); O = V_(0, 50, 48); R = 62.0; bone("root", None, (0, 0, 0)); disc = bone("disc", "root", O)
    mo[disc] = {"rotation": [seq((0.0, 6), (0.95, 50), (5.2, 56)), 0, seq((0.0, 0), (1.0, -13), (5.2, -9))], "position": [0, seq((0.0, -34), (0.9, 0), (5.2, 5)), 0]}
    edges = (0, 9, 19, 30, 42, 80); spin = (74, 58, 47, 39, 33)
    for k in range(5):                                               # (flung out, the outer part of it last and farthest; and it never quite stops opening)
        b = bone(f"w{k}", "disc", O); t0 = 0.0 + 0.05 * k; g = f"{seq((t0, 0.04), (t0 + 0.34, 0.96), (t0 + 0.6, 0.92), (5.2, 1.04))}"; mo[b] = {"rotation": [0, f"-{spin[k]} * {T} - 150 * (1 - math.exp(-3 * {T}))", 0], "scale": [g, seq((t0, 0.3), (t0 + 0.3, 1.5), (t0 + 0.9, 1.0)), g]}
    ring = lambda q: f"w{next(k for k in range(5) if q < edges[k + 1])}"
    shade = lambda q: "white" if q < 11 else "gold" if q < 29 else "orange" if q < 47 else "red" if q < 61 else "deep"
    dim_ = {"white": "gold", "gold": "orange", "orange": "red", "red": "deep", "deep": "deep"}; bright = {"white": "white", "gold": "white", "orange": "gold", "red": "orange", "deep": "red"}
    pos = lambda q, a, y=0.0: O + V_(math.sin(a) * q, y, math.cos(a) * q); turn = lambda q: 1.62 * math.log(max(q, 5) / 5)
    # its heart: strokes of white heat, wound close about one another and drawn out into the arms, with no edge to it anywhere; and thin flames that stand off it above and below
    for k in range(120):
        v = math.asin(max(-0.97, min(0.97, -1 + 2 * (k + 0.5) / 120))); a = k * 2.39996; o = V_(math.cos(v) * math.sin(a), math.sin(v), math.cos(v) * math.cos(a)); t = V_(math.cos(a), 0, -math.sin(a)); h = r.uniform(0.72, 1.0)
        for i in range(4):                                           # (round it, and a little outward and down to the level of the arms as it goes)
            u = i / 4; a1, a2 = a + 0.95 * u, a + 0.95 * (u + 0.27); v1, v2 = v * (1 - 0.35 * u), v * (1 - 0.35 * (u + 0.27)); g1, g2 = h * (1 + 0.42 * u * u), h * (1 + 0.42 * (u + 0.27) ** 2); at_ = lambda a, v, g: O + V_(math.cos(v) * math.sin(a), math.sin(v) * 0.58, math.cos(v) * math.cos(a)) * 8.6 * g
            p, q_ = at_(a1, v1, g1), at_(a2, v2, g2); d = q_ - p; box("w0", (p + q_) / 2, ((2.6, 2.4, 1.7, 0.7)[i] * (0.7 + 0.5 * h), 1.1, float(np.linalg.norm(d)) * 1.1), D.frame_of(D.unit(d), o), ("white", "white", "gold", "orange")[i] if k % 4 else ("gold", "white", "white", "gold")[i])
    for k in range(26):
        a = k * 2.4; sg = 1 if k % 2 else -1; o = V_(math.sin(a), 0, math.cos(a)); lick("w0", O + o * 4.5 + UP * sg * 2.5, o * 0.75 + V_(o[2], 0, -o[0]) * 0.8 + UP * sg * r.uniform(0.35, 0.8), V_(o[2], 0, -o[0]), r.uniform(9, 17), r.uniform(1.4, 2.4), ("white", "gold", "orange", "red"), r, n=6, curl=34, wave=10, core=("white", "white", "gold"), wisps=0, k=1)
    # its arms: each of many strands, that run side by side, part and close again, bright to the inner side of the bend
    for arm, (a0, wide, last, N_) in enumerate(((0.0, 1.0, 64, 11), (math.pi, 1.0, 64, 11), (math.pi / 2 + 0.25, 0.55, 50, 6), (3 * math.pi / 2 + 0.1, 0.55, 54, 6))):
        for k in range(N_):
            side = (k + 0.5) / N_ * 2 - 1; q = 6.5 + r.uniform(0, 5) + 5 * max(0, side); end = last * r.uniform(0.72, 1.0); y = r.uniform(-1.1, 1.1); ph = r.uniform(0, 6.28); w0 = r.uniform(0.8, 1.9) * (1.15 if abs(side) < 0.5 else 0.8); hue = side * 9 + r.uniform(-4, 4); dark = side > 0.55 and k % 2 == 0
            off = lambda q: side * wide * (2.2 + 7.5 * math.sin(math.pi * min(1, 0.12 + 0.80 * q / last))) + 1.2 * math.sin(q * 0.16 + ph)
            while q < end:
                q2 = q + (1.5 + q * 0.030); p, p2 = pos(q + off(q), a0 + turn(q), y), pos(q2 + off(q2), a0 + turn(q2), y); d = p2 - p; u = (q - 6) / (end - 6); w = w0 * (0.55 + 1.1 * math.sin(math.pi * min(1, 0.15 + 0.85 * u))) * (1.0 if u < 0.8 else max(0.15, (1 - u) / 0.2)); m = "soot" if dark else shade(max(1, q + hue))
                box(ring(q), (p + p2) / 2, (w, w * 0.55 + 0.4, float(np.linalg.norm(d)) * 1.3), D.frame_of(D.unit(d), UP), m); q = q2
        for k in range(int(20 * wide) + 5):                          # and tongues of flame that stream off the outer side of it, behind it as it turns
            q = last * (0.2 + 0.78 * (k + r.random()) / (20 * wide + 5)); a = a0 + turn(q); p = pos(q + 1.5 + 5 * wide, a, r.uniform(-1, 1)); d = D.unit(pos(q + 1, a0 + turn(q + 1)) - pos(q, a)); o = D.unit(p - O); m = shade(q)
            lick(ring(q), p, d + o * r.uniform(0.15, 0.5) + UP * r.uniform(-0.05, 0.12), D.unit(np.cross(UP, d)), r.uniform(12, 26) * (0.6 + 0.5 * q / last), r.uniform(1.6, 3.0), (m, m, dim_[m], "deep"), r, n=6, curl=24, wave=12, core=(bright[m], m), wisps=1)
    # embers: thick in the arms, thin between, and a few well above and under it
    for k in range(560):
        arm = int(r.integers(0, 4)); q = 9 + 57 * r.random() ** 0.75; a = (0, math.pi, math.pi / 2 + 0.25, 3 * math.pi / 2 + 0.1)[arm] + turn(q) + r.normal(0, 0.30); y = r.normal(0, 1.8 + 0.03 * q); e = r.choice((0.45, 0.65, 0.95, 1.3), p=(0.4, 0.33, 0.2, 0.07)); m = shade(q + r.uniform(-9, 5)); d = pos(q + 1, a + 1.62 / q, y) - pos(q, a, y); box(ring(q), pos(q, a, y), (e * 0.6, e * 0.5, e * r.uniform(5, 11)), D.frame_of(D.unit(d), UP), bright[m] if e < 1.2 else "white")
    # the blow of it: flames torn out of the place level with the ground, each its own way and as fast as it will, that sink into the ground as they spend themselves
    for k in range(74):
        a = 2 * math.pi * k / 74 + r.uniform(-0.05, 0.05); o = V_(math.sin(a), 0, math.cos(a))
        if o[2] < -0.72: continue                                    # (none of it in the wielder's face)
        p = V_(0, r.uniform(-2, 3), 48) + o * 12; b = bone(f"o{k}", "root", p); v = r.uniform(130, 250) * (0.55 if o[2] < 0 else 1); lick(b, p, o + UP * r.uniform(0.08, 0.7), V_(o[2], 0, -o[0]) if k % 3 else UP, r.uniform(20, 46), r.uniform(2.6, 5.2), ("white", "gold", "orange", "orange", "red"), r, n=7, curl=30, wave=16, core=("white", "white", "gold"), wisps=1)
        mo[b] = {"scale": f"({T} < 0.95 ? 1 : 0.001)", "position": [f"{-o[0] * v:.0f} * {T} * (1 - 0.35 * {T})", f"{r.uniform(10, 34):.0f} * {T} - {r.uniform(75, 120):.0f} * {T} * {T}", f"{o[2] * v:.0f} * {T} * (1 - 0.35 * {T})"]}
    return mo

# ---- the Black Dragon's: the sword that is drawn over the field before space is parted (heukryong.js blackCollapse)
BD0, BD1 = 0.62, 1.10; BLADE = 104.0                                     # (s: it begins to come over; it is down. Units, at size 5: thirty-two blocks)
@model("black_heaven", 2.1, DM.BK, lit=DM.LIT)
def black_heaven():
    """A sword of qi from the wielder's hands to the sky, at size 5: a line of white, thin as a hair for its height, a clean dark edge on the one side of it, and off the other its qi streams away in great torn sheets
    of violet. It runs up out of their hands; leans back, and out to the right; and comes over and down, along the ground before them, straight as a rule. Where it has gone by, its qi hangs in the air."""
    mo = {}; r = np.random.default_rng(303); H = BLADE; O = V_(0, 6, -3); bone("root", None, (0, 0, 0)); g = f"math.clamp(({T} - {BD0}) / {BD1 - BD0:.2f}, 0, 1)"
    back = ease(0.12, 0.55); fall = f"{g} * {g} * {g}"; side = bone("side", "root", O); blade = bone("blade", "side", O)      # (it goes faster and faster)
    mo[side] = {"rotation": [0, 0, f"6 + 24 * {back} - 30 * {fall}"]}; mo[blade] = {"rotation": [f"-4 - 14 * {back} + 107 * {fall}", 0, 0]}
    def aim(t):
        """Which way it points at `t`."""
        k = max(0.0, min(1.0, (t - BD0) / (BD1 - BD0))) ** 3; b = max(0.0, min(1.0, (t - 0.12) / 0.43)); b = b * b * (3 - 2 * b); f = math.radians(-(4 + 14 * b) + 107 * k); s = math.radians(6 + 24 * b - 30 * k); return V_(math.sin(s) * math.cos(f), math.cos(s) * math.cos(f), -math.sin(f))
    N = 26; grow = lambda y: 0.03 + 0.34 * (y / H) ** 0.8; G = []; wide = lambda u: (0.22 + 1.0 * math.sin(math.pi * min(1, 0.12 + 0.72 * u)) ** 1.6) * min(1, (1 - u) * 3.2) + 0.03
    whip = f"({ease(0.70, 0.98)} * (1 - {ease(1.00, 1.10)}))"; heave = f"({ease(0.10, 0.34)} * (1 - {ease(0.34, 0.66)}))"; par = "blade"; FL = []      # it is no pole: it is slow to follow the hands, bows back as it comes over, the point last, and is straight again as it strikes
    for i in range(13):
        y = H * i / 13; j_ = bone(f"j{i}", par, O + V_(0, y, 0)); par = j_; e = 0.55 + 0.75 * i / 12; live_ = f"(1 - {ease(1.0, 1.10)})"
        mo[j_] = {"rotation": [f"{-2.5 * e:.2f} * {whip} + {1.5 * e:.2f} * {heave}", 0, f"({0.9 * e:.2f} * math.sin({T} * 430 - {i * 34}) + {0.8 * e:.2f} * {whip}) * {live_}"]}
        b = bone(f"s{i}", j_, O + V_(0, y, 0)); mo[b] = {"scale": [f"({T} > {grow(y):.2f} ? 1 : 0.001)", ease(grow(y), grow(y) + 0.07), f"({T} > {grow(y):.2f} ? 1 : 0.001)"]}; G.append(b)
        h = bone(f"f{i}", b, O + V_(0, y + H / 26, 0)); FL.append(h); mo[h] = {"rotation": [0, f"{-34 * e:.1f} * {whip} + {7 + 5 * (i % 3)} * math.sin({T} * {250 + 23 * (i % 4)} - {i * 41})", f"{4 + 2 * (i % 2)} * math.sin({T} * {310 - 17 * (i % 3)} - {i * 47}) + {13 * e:.1f} * {whip}"]}      # (and its qi streams on that, as cloth does in a wind: each length of it a little after the one below)
    for i in range(N):                                               # the blade: from the edge (its left) to its back, dark, violet, white, violet; each a long thin plate, that they are one line
        u = (i + 0.5) / N; y = H * u; w = wide(u); l = H / N * 1.12; b = G[min(12, i // 2)]; c = O + V_(-2.2 * u * u, y, 0); F = roll(math.degrees(math.atan2(4.4 * u, H)))
        for x, ww, d, m in ((-1.25, 1.5, 0.7, "ink"), (-0.6, 1.0, 1.1, "violet"), (0.55, 1.0, 1.1, "glow"), (1.5, 1.6, 0.8, "violet"), (2.6, 1.4, 0.6, "dye"), (0, 0.75, 1.9, "white")): box(b, c + V_(x * w, 0, 0), (ww * w + 0.1, l, d), F, m)
    for g_, (y0, y1, dy, L0, n_, tone) in enumerate(((0.05, 0.19, -0.95, 24, 13, 1), (0.17, 0.34, -0.62, 40, 18, 0), (0.33, 0.47, -0.72, 33, 14, 2), (0.45, 0.63, -0.34, 54, 20, 0), (0.62, 0.75, -0.46, 40, 14, 1), (0.74, 0.88, -0.12, 46, 15, 0), (0.86, 0.985, -0.30, 28, 11, 2))):      # its qi: great sheets of it, torn off its back, each of many strokes that run together, long in the midst of the sheet and short at its borders, and all of a sheet bending one way
        for k in range(n_):
            v = (k + 0.5) / n_; u = y0 + (y1 - y0) * v + r.uniform(-0.006, 0.006); y = H * u; b = FL[min(12, int(u * 13))]; c = O + V_(-2.2 * u * u + 1.2 * wide(u), y, r.uniform(-1.2, 1.2)); L = L0 * (0.42 + 0.72 * math.sin(math.pi * min(1, 0.12 + 0.80 * v))) * r.uniform(0.72, 1.15); t_ = (k + tone) % 5
            lick(b, c, V_(1, dy - 0.45 + 0.42 * (0.5 - v) + r.uniform(-0.05, 0.05), 0.35 + 0.35 * math.sin(g_ * 1.9 + 2.2 * v)), V_(0, 1, 0), L, r.uniform(2.0, 4.4), (("glow", "violet", "violet", "dye", "jet"), ("violet", "dye", "dye", "jet", "ink"), ("dye", "dye", "jet", "ink", "ink"), ("violet", "violet", "dye", "dye", "jet"), ("jet", "jet", "ink", "ink", "ink"))[t_], r, n=8, curl=38 + 10 * (g_ % 3), wave=9, thick=0.16, core=(("white", "white", "glow", "violet"), ("glow", "violet"), ("violet", "dye"), ("glow", "glow", "violet"), ("dye", "jet"))[t_], wisps=1 if k % 2 else 0, k=1)
    for k in range(64):                                              # and what runs down along the blade itself, close, hot where it is nearest; so that there is no telling where the blade ends and the sheets begin
        u = 0.10 + 0.89 * (k + r.random()) / 64; y = H * u; x = r.uniform(0.3, 1.0) ** 1.5; m = ("white", "glow", "violet") if x < 0.45 else ("glow", "violet", "dye") if x < 0.75 else ("violet", "dye", "jet")
        for sg in (1,): lick(G[min(12, int(u * 13))], O + V_(-2.2 * u * u + sg * (0.6 + 5.5 * x) * wide(u), y, r.uniform(-1.3, 1.3)), V_(sg * r.uniform(0.10, 0.42) * (1 if sg > 0 else 0.5), -1, r.uniform(0, 0.12)), V_(1, 0, 0), r.uniform(16, 34) * min(1, u * 2.2), r.uniform(1.6, 3.4) * (0.6 if sg < 0 else 1), m, r, n=7, curl=14, wave=12, thick=0.3, wisps=1, k=1 if sg > 0 else -1)
    M = 9; edge = [BD0 + (BD1 - BD0) * (0.62 + 0.38 * i / M) for i in range(M + 1)]                                        # what hangs in the air where it went by: brush strokes, each along the way that part of it took
    for i in range(M): b = bone(f"w{i}", "root", O); mo[b] = {"scale": f"({T} > {edge[i + 1] + 0.012:.3f} ? 1 : 0.001)"}
    for k in range(74):
        q = H * (0.36 + 0.61 * ((k * 0.618034) % 1.0)); a = r.uniform(0.0, 0.5); z = min(1.0, a + r.uniform(0.25, 0.6)); n = 11; w = r.uniform(0.5, 1.7); off = V_(r.uniform(0, 12), 0, 0); m = ("violet", "dye", "jet", "glow", "dye", "ink", "violet", "white")[k % 8]; w *= 0.45 if m in ("white", "glow") else 1; pt = lambda v: O + aim(edge[0] + (edge[-1] - edge[0]) * v) * q + off * (1 - v)
        for i in range(n):
            u = (i + 0.5) / n; v0, v1 = a + (z - a) * i / n, a + (z - a) * (i + 1) / n; p0, p1 = pt(v0), pt(v1); d = p1 - p0; l = float(np.linalg.norm(d))
            box(f"w{min(M - 1, int((v0 + v1) / 2 * M))}", (p0 + p1) / 2, (0.35 + 0.35 * w, w * math.sin(math.pi * (0.04 + 0.92 * u)) ** 0.8 + 0.12, l * 1.2), D.frame_of(D.unit(d), aim(edge[0] + (edge[-1] - edge[0]) * v0)), m)
    for k in range(52):                                              # it is down: the ground opens along it, and the dark is thrown up to either side, the further the later
        q = 6 + (H - 10) * (k + r.random()) / 52; sg = 1 if k % 2 else -1; b = bone(f"g{k}", "root", (0, 0, -q)); t0 = BD1 - 0.01 + 0.14 * q / H; e = 0.7 + 0.6 * math.sin(math.pi * q / H); mo[b] = {"scale": [f"({T} > {t0:.2f} ? 1 : 0.001)", ease(t0, t0 + 0.12), f"({T} > {t0:.2f} ? 1 : 0.001)"]}
        lick(b, V_(sg * r.uniform(0, 1.5), 0, -q), V_(sg * r.uniform(0.35, 1.5), 1, -0.35 + r.uniform(-0.3, 0.3)), V_(sg, 0, 0), r.uniform(13, 32) * e, r.uniform(2.4, 4.6) * e, (("white", "glow", "violet", "dye", "jet"), ("violet", "dye", "dye", "jet", "ink"), ("dye", "jet", "jet", "ink", "ink"))[k % 3], r, n=6, curl=44, wave=14, thick=0.3, core=(("white", "white", "glow"), ("glow", "violet"), ("violet", "dye"))[k % 3], wisps=1)
    for k in range(34):                                              # and about the wielder's feet, while it is held up, the dust and the dark are driven round and out
        a = 2 * math.pi * k / 34; o = V_(math.sin(a), 0, -math.cos(a)); t = V_(math.cos(a), 0, math.sin(a)); q = r.uniform(7, 13); b = bone(f"d{k}", "root", o * q); t0 = 0.10 + 0.016 * ((k * 13) % 34); z = f"math.clamp(({T} - {t0:.2f}) / 0.5, 0, 1)"; v = r.uniform(18, 40)
        lick(b, o * q + V_(0, r.uniform(0.6, 2.0), 0), t + o * 0.5 + UP * r.uniform(0.02, 0.35), o, r.uniform(9, 20), r.uniform(1.4, 2.6), ("violet", "dye", "jet", "ink") if k % 3 else ("white", "glow", "violet", "dye"), r, n=5, curl=36, wave=10, thick=0.35, wisps=1)
        mo[b] = {"scale": f"({T} > {t0:.2f} && {T} < {t0 + 0.5:.2f} ? 1 : 0.001)", "position": [f"{-(t + o)[0] * v:.0f} * {z}", f"{r.uniform(2, 9):.0f} * {z}", f"{(t + o)[2] * v:.0f} * {z}"]}
    return mo

NAMES = {"black_heaven": ("The Sword that Parts the Sky", "하늘을 가르는 검"), "ember_galaxy": ("The Galaxy of Fire", "불의 은하"), "ember_dawn": ("The Sun behind the Bird", "주작의 태양"), "tiger_talons": ("Talons of Heaven", "하늘 발톱"), "tiger_gorge": ("The Raked Ground", "찢긴 땅"), "tiger_upheaval": ("The Broken Mountain", "솟구친 땅"), "ember_wings": ("The Vermilion Bird", "주작")}
VIEW = {"black_heaven": (180, 4, 5, 110), "ember_galaxy": (180, 4, 5, 110), "ember_dawn": (180, 4, 5, 110), "tiger_talons": (160, 14, 2.0, 24), "tiger_gorge": (160, 24, 2.2, 10), "tiger_upheaval": (160, 24, 2.2, 10), "ember_wings": (180, 4, 1.2, 70)}
