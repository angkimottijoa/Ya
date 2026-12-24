"""What the great arts of the four beasts are staged with, since v6.26 (사신수 새 연출). Registered with the rest by tools/spectacle3d.py.

  tiger_peak    the mountain the White Tiger comes up on (산군 강림), in the Tiger's own measure (tools/tigermove.py SUMMIT, RISE): a ledge that hangs out over the field; it bursts as the Tiger leaves it, and rains down
  red_sun       the Vermilion Bird's red sun (낙일), and ember_quill, its feathers that come down before it
  basalt_pen    the columns that shut the Black Tortoise's field in (석화의 눈), and fall in on it
  dragon_falls  the falls the Azure Dragon climbs (용문): they come down out of the sky, stand, and at the last bow over from the brink and break as one wave
"""
import math
import numpy as np
import spectacle3d as S
from spectacle3d import T, bone, box, chain, model, up, yaw, roll, pitch, D
from beastfx3d import SEA, TIGER, FIRE, about, UP
from colossus3d import V_, ease
HM = S.HM; X = V_(1, 0, 0); A = lambda *v: np.array(v, float)

FALLS_BREAK = 3.05; FALLS_LIFE = FALLS_BREAK + 1.75                       # (s: when the brink begins to go over: BP/scripts/descent.js)
@model("dragon_falls", FALLS_LIFE, SEA, lit=("foam", "bolt", "pale"))
def dragon_falls():
    """At size 4 it is 24 blocks across and 24 high; it looks along -z. A sheet of eleven columns, each jointed six times, hollow toward them; on it the lines of the water, running down without an end;
    at its foot what it beats up, at its brink the foam it comes out of. When it breaks each joint goes over a little further than the one under it: it is then a wave, and comes down before it."""
    mo = {}; r = np.random.default_rng(8); bone("root", None, (0, 0, 0)); N, J, w, h = 11, 6, 9.2, 16.0
    for k in range(N):
        f = (k - (N - 1) / 2) / ((N - 1) / 2); x = f * 46; z0 = -11 * f * f; turn = f * 26; Y = yaw(-turn); tall = 1 - 0.10 * abs(f) + r.uniform(-0.03, 0.03); par = "root"; t0 = 0.02 + 0.10 * abs(f) + r.uniform(0, 0.05); s = Y @ X; out = Y @ V_(0, 0, -1)
        col = bone(f"col{k}", "root", V_(x, 0, z0)); drop = f"math.clamp(({T} - {t0:.3f}) / 0.42, 0, 1)"; mo[col] = {"position": [0, f"{128:.0f} * (1 - {drop} * {drop})", 0]}; par = col
        n = 3 if k % 2 else 4; lines = sorted(r.uniform(-0.42, 0.42, n)); pat = [(q, r.uniform(0.07, 0.15), r.uniform(0, h), r.uniform(0.35, 0.7) * h, m) for q, m in zip(lines, r.permutation(["foam", "pale", "pale", "blue"]))]; sp = r.uniform(66, 84)
        for j in range(J):
            hh = h * tall; y0 = j * hh; c = V_(x, y0, z0); b = bone(f"c{k}_{j}", par, c); par = b; th = 6.4 - 0.62 * j; m = ("abyss", "deep") if k % 2 else ("deep", "blue")
            box(b, c + UP * hh / 2, (w * 1.10, hh * 1.03, th), Y, m[0]); box(b, c + UP * hh / 2 + out * (th / 2 - 0.2), (w * 0.66, hh * 1.04, 1.8), Y, m[1]); box(b, c + UP * hh / 2 + out * (th / 2 + 0.2) + s * w * (0.36 if k % 2 else -0.36), (w * 0.14, hh * 1.04, 2.2), Y, "ink")
            t1 = FALLS_BREAK + 0.05 * abs(f) * 2 + 0.05 * (J - j); g = (12, 14, 18, 24, 32, 38)[j]; mo[b] = {"rotation": [f"{g} * {ease(t1, t1 + 0.72)}", 0, 0]}
            run = bone(f"r{k}_{j}", b, c); mo[run] = {"position": [0, f"-math.mod({T} * {sp:.1f}, {hh:.2f})", 0]}                       # (the lines: the same again every joint's length, so that they run on from one into the next)
            for q, wd, ph, ln, mt in pat:
                yy = y0 + ph % hh + hh * 0.5; box(run, V_(x, yy, z0) + s * w * q + out * (th / 2 + 0.7), (w * wd, ln, 1.9), Y, mt); box(run, V_(x, yy - ln * 0.62, z0) + s * w * q + out * (th / 2 + 0.7), (w * wd * 0.55, ln * 0.34, 1.7), Y, mt)
        # the brink of it: claws of foam, that go over with it
        top = V_(x, J * h * tall, z0)
        box(par, top - UP * 1.0, (w * 1.10, 4.0, 5.6), Y, "blue"); box(par, top - UP * 1.4 + out * 2.0, (w * 0.8, 3.0, 4.0), Y, "pale")
        for q in range(6):                                           # (long and short, thin, each hooked its own way: no two alike)
            g = r.uniform(0.6, 1.25); u_ = (q - 2.5) / 2.5; lean = u_ * 0.45 + r.uniform(-0.2, 0.2); p = top + s * w * 0.46 * u_ - UP * r.uniform(-1.5, 4) + out * r.uniform(0, 3)
            chain(par, p, UP * r.uniform(0.3, 1.0) + out + s * lean, s, A(3.0, 3.2, 2.7, 2.0, 1.4, 0.7) * g, A(2.8, 2.8, 2.3, 1.7, 1.2, 0.6) * g, A(4.2, 4.6, 4.6, 4.4, 4.0, 3.4) * g, u_ * 7, r.uniform(17, 25), ("blue", "pale", "pale", "foam", "foam", "foam") if q % 2 else ("pale", "foam", "foam", "foam", "foam", "foam"))
        # its foot: what it beats up out of the pool, heaving
        for q in range(2):
            p = V_(x, 0, z0) + out * (6 + 6 * q) + s * r.uniform(-3, 3); g = r.uniform(0.8, 1.25); b = bone(f"f{k}_{q}", "root", p - UP * 4); ph = r.uniform(0, 360)
            for a in (-34, 0, 34): chain(b, p - UP * 5, UP + out * 0.5 + s * a / 60, s, A(7, 6.6, 5.2, 3.6, 1.9) * g, A(6, 5.6, 4.4, 3, 1.6) * g, A(4.6, 4.6, 4.4, 4, 3.4) * g, a * 0.35, 22, ("blue" if q else "deep", "pale", "foam", "foam", "foam"))
            mo[b] = {"scale": [f"math.max(0.001, {ease(t0 + 0.38, t0 + 0.55)} * (1 + 0.10 * math.sin({T} * 900 + {ph:.0f})))"] + [f"math.max(0.001, {ease(t0 + 0.38, t0 + 0.55)} * (0.95 + 0.30 * math.sin({T} * 760 + {ph + 70:.0f})))"] + [f"math.max(0.001, {ease(t0 + 0.38, t0 + 0.55)})"], "position": [f"{-out[0] * 34:.1f} * {ease(FALLS_BREAK + 0.45, FALLS_LIFE)}", 0, f"{out[2] * 34:.1f} * {ease(FALLS_BREAK + 0.45, FALLS_LIFE)}"]}
    for k in range(22):                                              # and what flies off it
        q = r.uniform(-1, 1); p = V_(q * 46, r.uniform(2, 10), -11 * q * q - 10); b = bone(f"d{k}", "root", p); e = r.uniform(0.9, 1.7); chain(b, p, V_(r.uniform(-0.6, 0.6), 1, -0.5), X, (e, e * 1.3, e * 0.9, e * 0.4), (e, e * 1.2, e * 0.8, e * 0.4), (e * 1.6, e * 1.8, e * 1.8, e * 1.5), 24, 14, "foam" if k % 3 else "pale"); per = r.uniform(0.9, 1.4); u = f"math.mod({T} + {r.uniform(0, 1.4):.2f}, {per:.2f})"
        mo[b] = {"position": [f"{r.uniform(-12, 12):.0f} * {u}", f"{r.uniform(48, 84):.0f} * {u} - 78 * {u} * {u}", f"{r.uniform(-30, -8):.0f} * {u}"], "scale": f"({T} > 0.55 && {T} < {FALLS_BREAK + 0.9:.2f} ? 1 : 0.001)"}
    return mo

PEAK_BURST = 0.90; PEAK_LIFE = 3.3
@model("tiger_peak", PEAK_LIFE, TIGER, lit=("glow", "white", "gold"))
def tiger_peak():
    mo = {}; r = np.random.default_rng(17); bone("root", None, (0, 0, 0)); TOP = 44.0; C = V_(0, 0, 62); u = f"math.clamp({T} / 0.34, 0, 1)"; peak = bone("peak", "root", C); mo[peak] = {"position": [0, f"-67 * (1 - {u}) * (1 - {u}) * (1 - {u})", 0]}
    def burst(b, p, k, far=1.0):
        """It flies when the Tiger's weight has left it: up a little, on over the field, and down."""
        o = p - V_(0, 16, 74); o /= np.linalg.norm(o) + 1e-6; t0 = PEAK_BURST + 0.12 * r.random() + 0.10 * (1 - p[1] / TOP); q = f"math.max(0, {T} - {t0:.3f})"; v = V_(o[0] * r.uniform(40, 80), r.uniform(50, 112) * (0.35 + 0.65 * p[1] / TOP), -r.uniform(4, 40) * far); fall = f"(-{p[1] + 18:.0f})"
        mo[b] = {"position": [f"{-v[0]:.0f} * math.min({q}, 1.5)", f"math.max({fall}, {v[1]:.0f} * {q} - 118 * {q} * {q})", f"{v[2]:.0f} * math.min({q}, 1.5)"], "rotation": [f"{r.uniform(-150, 260):.0f} * math.min({q}, 1.3)", f"{r.uniform(-120, 120):.0f} * math.min({q}, 1.3)", f"{r.uniform(-170, 170):.0f} * math.min({q}, 1.3)"]}
    def slab(p, d, w, W, H, L, m, tip=True):
        b = bone(f"s{slab.k}", "peak", p + D.unit(d) * L.sum() * 0.35); slab.k += 1
        chain(b, p, d, w, W, H, L, r.uniform(-1.5, 1.5), 0, m[0]); chain(b, p + UP * 0.6, d, w, W * 0.30, H + 2.2, L * 1.01, 0, 0, m[1]); n = np.cross(D.unit(d), D.unit(w)); chain(b, p + w * W[0] * 0.36, d, w, W * 0.13, H + 3.2, L * 1.02, 0, 0, m[2]); burst(b, p + D.unit(d) * L.sum() * 0.6, slab.k); return b
    slab.k = 0
    for j, (y, rx, rz, n) in enumerate(((0, 40, 48, 13), (9, 33, 40, 12), (18, 26, 33, 11), (27, 19, 27, 9))):       # three storeys of upright slabs, each leaning in upon the next: a crag, not a heap
        for k in range(n):
            a = math.radians(360 * k / n + 11 * j + r.uniform(-5, 5)); o = V_(math.sin(a), 0, math.cos(a)); p = C + V_(o[0] * rx, y - 7, o[2] * rz); g = r.uniform(0.66, 1.34) * (1.12 if j < 3 else 0.86); w = D.unit(V_(o[2], 0, -o[0]) + o * r.uniform(-0.45, 0.45)); d = UP - o * r.uniform(0.02, 0.42) + w * r.uniform(-0.20, 0.20)
            W = A(19, 18.4, 17.0, 13.4, 7.0) * (1 - 0.12 * j) * (0.6 + 0.4 * g); H = A(13, 12.4, 11, 8.4, 4.6) * (1 - 0.1 * j); L = A(6.8, 6.8, 6.4, 5.8, 4.8) * g
            slab(p, d, w, W, H, L, (("ink", "rock", "rock", "steel", "steel"), ("rock", "steel", "steel", "pale", "white"), ("steel", "steel", "pale", "white", "white") if (k + j) % 4 else ("gold", "gold", "glow", "white", "white")))
    core = bone("core", "peak", C + UP * 20); [box(core, C + V_(0, y, 0), (w, 13, l), yaw(q), "ink") for y, w, l, q in ((3, 58, 70, 8), (14, 46, 60, -9), (25, 34, 50, 6), (34, 26, 44, 0))]; mo[core] = {"scale": f"({T} < {PEAK_BURST + 0.12} ? 1 : 0.001)"}
    for k in range(9):                                               # the ledge: long plates laid one on another, out over the field, snow on them
        z = 92 - 7.6 * k; p = C + V_(r.uniform(-2.5, 2.5), TOP - 4.2 + 0.4 * (k % 3), z - 62); w = (25, 28, 30, 31, 30, 28, 25, 20, 13)[k]; b = bone(f"l{k}", "peak", p); F = yaw(r.uniform(-5, 5)) @ pitch(3); box(b, p, (w, 7.4, 10.4), F, "rock"); box(b, p - UP * 4.6 + V_(0, 0, 2), (w * 0.72, 6, 9), F, "ink"); box(b, p + UP * 3.6, (w * 0.93, 1.6, 9.6), F, "pale" if k % 3 else "white"); box(b, p + UP * 1.0, (w * 1.05, 1.5, 10.6), F, "gold" if k in (1, 4, 7) else "steel"); burst(b, p, k, 1.25)
        for sd in (1, -1):
            if k % 2: q = p + V_(sd * w * 0.5, -1, 0); chain(b, q, V_(sd * 0.75, -0.25 + 0.6 * (k % 4 == 1), -0.5), UP, A(6, 5, 3.4, 1.6), A(5, 4, 2.6, 1.2), A(5, 5, 4.6, 4), 0, 0, ("rock", "steel", "pale", "white"))
    for k in range(12):                                              # the ground broken open at its foot
        a = math.radians(30 * k + r.uniform(-8, 8)); o = V_(math.sin(a), 0, math.cos(a)); p = C + o * V_(46, 0, 54) - UP * 5; g = r.uniform(0.7, 1.25); b = bone(f"g{k}", "root", p); w = V_(o[2], 0, -o[0]); chain(b, p, o + UP * r.uniform(0.7, 1.3), w, A(17, 15, 11, 5) * g, A(7, 6, 4.4, 2.4) * g, A(7, 7, 6, 5) * g, r.uniform(-6, 6), 0, ("ink", "rock", "steel", "pale")); chain(b, p + UP, o + UP * 0.9, w, A(4, 3.6, 2.6, 1.2) * g, A(9, 8, 6, 3) * g, A(7, 7, 6, 5) * g, 0, 0, ("gold", "gold", "glow", "white")); t0 = 0.10 + r.uniform(0, 0.08)
        mo[b] = {"position": [0, f"-26 * (1 - {up(t0, t0 + 0.18, 0.12)})", 0]}
    for k in range(26):
        a = r.uniform(0, 6.283); o = V_(math.sin(a), 0, math.cos(a)); p = C + o * V_(38, 0, 46) + UP * 4; e = r.uniform(3, 7); b = bone(f"d{k}", "root", p); chain(b, p, o + UP, V_(o[2], 0, -o[0]), (e, e * 0.8, e * 0.35), (e * 0.7, e * 0.55, e * 0.3), (e, e * 0.9, e * 0.7), 9, 7, ("rock", "steel", "white")); q = f"math.max(0, {T} - {0.06 + 0.008 * k:.3f})"; v = o * r.uniform(24, 74)
        mo[b] = {"scale": f"({T} > {0.06 + 0.008 * k:.3f} ? 1 : 0.001)", "position": [f"{-v[0]:.0f} * {q}", f"math.max(-30, {r.uniform(70, 150):.0f} * {q} - 120 * {q} * {q})", f"{v[2]:.0f} * {q}"], "rotation": [f"{r.uniform(-300, 300):.0f} * {q}", 0, f"{r.uniform(-300, 300):.0f} * {q}"]}
    return mo

SUN_FALLS, SUN_BURST, SUN_LIFE = 1.55, 2.0, 3.2                          # (s: BP/scripts/jujak.js)
@model("red_sun", SUN_LIFE, dict(FIRE, disc=FIRE["red"]), lit=("hot", "gold", "orange", "red", "disc"))
def red_sun():
    """The sun of the old prints, great and red, with bars of cloud across it, that comes up behind the field (size 4: 14 blocks up and as far beyond), and falls on the middle of it, and flies to pieces."""
    mo = {}; r = np.random.default_rng(23); O = V_(0, 120, 0); bone("root", None, (0, 0, 0));                 # (the ball is built well above the fire, so that neither is shaded by the other)
    far, high = 58, 54; f = f"math.clamp(({T} - {SUN_FALLS}) / {SUN_BURST - SUN_FALLS:.2f}, 0, 1)"; f = f"({f} * {f})"; rise = ease(0.0, 0.62); gone_ = f"({T} < {SUN_BURST} ? 1 : 0.001)"
    sun = bone("sun", "root", O); mo[sun] = {"position": [0, f"-142 + {high + 22} * {rise} - {high - 14} * {f}", f"{far} * (1 - {f})"]}
    orb = bone("orb", "sun", O); mo[orb] = {"rotation": [0, 0, 0], "scale": gone_}; N = 17; R = 26.0
    for k in range(N):                                               # a ball laid of small plates, its colour drawn down it as a block is wiped: gold at the crown, then red, and near black at the foot
        v = math.pi * (k + 0.5) / N; y, q = R * math.cos(v), R * math.sin(v); n = max(5, round(2 * math.pi * q / 9.5)); h = math.pi * R / N * 1.12
        for a in range(n):
            w = 2 * math.pi * (a + 0.5 * (k % 2)) / n; o = V_(math.sin(v) * math.sin(w), math.cos(v), math.sin(v) * math.cos(w)); z = k / N + r.uniform(-0.05, 0.05); m = "gold" if z < 0.10 else "orange" if z < 0.27 else "red" if z < 0.86 else "char"
            t = V_(math.cos(w), 0, -math.sin(w)); box(orb, O + o * (R - 1.5), (2 * math.pi * q / n * 1.1, h, 3), np.stack([t, np.cross(o, t), o], 1), m)
    for g in range(3):                                               # the fire that stands off it, in long licks all going the one way
        ring = bone(f"cor{g}", "sun", O); mo[ring] = {"rotation": [0, 0, f"{T} * {(16, 23, 31)[g]}"], "scale": gone_}
        for k in range(g, 54, 3):
            a = math.radians(360 * k / 54); o = V_(math.cos(a), math.sin(a), 0); t = V_(-o[1], o[0], 0); e = r.uniform(0.7, 1.35); d = o * 0.75 + t * 0.9 + V_(0, 0, 0.35 - 0.3 * g)
            for m, q in ((("orange", "red", "red", "red", "char"), 1.0), (("gold", "gold", "orange", "orange", "red"), 0.55)): chain(ring, O + o * (R - 2), d, t, A(8.4, 7.6, 5.6, 3.4, 1.4) * e * q, A(5, 4.6, 3.6, 2.4, 1.2) * e * (1.25 if q < 1 else 1), A(4.4, 4.4, 4.2, 3.8, 3.2) * e * (0.9 if q < 1 else 1), 13, 0, m)
    for k in range(4):                                               # bars of cloud before it, as they are cut in the blocks: long, tapered, edged with gold
        y = (-17, -8, 5, 17)[k]; x = (8, -16, 17, -8)[k]; w = (58, 40, 42, 26)[k]; b = bone(f"bar{k}", "sun", O + V_(x, y, -R - 20)); mo[b] = {"position": [f"{(5, -6, 7, -5)[k]} * {T}", 0, 0], "scale": f"({T} < {SUN_FALLS + 0.05} ? {ease(0.15 + 0.06 * k, 0.7 + 0.06 * k)} : 0.001)"}
        for i in range(2): box(b, O + V_(x + i * w * 0.12, y + i * 1.7, -R - 20 - i), (w * (1, 0.62)[i], 1.7, 3.2 - 0.6 * i), np.eye(3), ("char", "red")[i])
        box(b, O + V_(x - w * 0.05, y - 1.3, -R - 20.6), (w * 0.8, 0.8, 2.4), np.eye(3), "gold")
    # it is down: its shell is flung out (the fire that stands up of it is BP/scripts/jujak.js sunfall's)
    q = f"math.max(0, {T} - {SUN_BURST})"
    for k in range(64):
        y = 1 - (k + 0.5) / 64 * 1.35; s_ = math.sqrt(max(0, 1 - y * y)); a = k * 2.39996; o = V_(s_ * math.cos(a), y, s_ * math.sin(a)); p = V_(0, 14, 0) + o * R * 0.8; b = bone(f"sh{k}", "root", p); w = r.uniform(2.4, 5.6)
        if o[2] < -0.3: continue                                     # (none of it in the wielder's face)
        F = D.frame_of(o, (0.2, 1, 0.1)); box(b, p, (w, w * 0.8, 2.2), F, "red"); box(b, p + o * 1.0, (w * 0.75, w * 1.05, 1.6), F, "orange"); box(b, p - o * 1.2, (w * 1.05, w * 0.9, 1.2), F, "gold"); g = r.uniform(46, 118)
        mo[b] = {"scale": f"({T} > {SUN_BURST} ? 1 : 0.001)", "position": [f"{-o[0] * g:.0f} * {q}", f"math.max(-{p[1] + 8:.0f}, {(o[1] * 0.7 + 0.5) * g:.0f} * {q} - 74 * {q} * {q})", f"{o[2] * g:.0f} * {q}"], "rotation": [f"{r.uniform(-420, 420):.0f} * {q}", f"{r.uniform(-300, 300):.0f} * {q}", 0]}
    return mo

@model("ember_quill", 1.25, FIRE, lit=("hot", "gold", "orange", "red"))
def ember_quill():
    """One feather of the Vermilion Bird, five blocks long at size 1, come down point first like a blade: it stands in the ground a moment, trembling, and goes up in fire from the vane."""
    mo = {}; r = np.random.default_rng(6); b = bone("root", None, (0, 0, 0)); q = bone("quill", "root", (0, 0, 0)); d = V_(0.10, 1, 0.16); w = X
    chain(q, V_(0, -7, 0) - 0 * d, d, w, A(1.0, 1.8, 2.2, 2.2, 2.0, 1.7, 1.3, 0.8), A(1.4, 2.2, 2.4, 2.2, 2.0, 1.7, 1.3, 0.8), A(12, 13, 13, 13, 13, 12, 11, 9), 0, 2, ("hot", "hot", "gold", "gold", "gold", "orange", "orange", "red"))
    for sd in (1, -1):
        for k in range(11):                                          # barbs, close laid, longest a third of the way up, all swept back to the tail of it
            f = k / 10; p = V_(0, 2, 0) + D.unit(d) * (8 + 62 * f) * 0.98; g = (0.35, 0.62, 0.85, 1.0, 1.08, 1.06, 1.0, 0.9, 0.78, 0.62, 0.45)[k] * r.uniform(0.9, 1.08); dd = w * sd + UP * (0.75 + 0.35 * f) + V_(0, 0, 0.06 * sd)
            chain(q, p, dd, UP, A(5.0, 5.2, 4.4, 3.0, 1.4) * g, A(1.8, 1.7, 1.4, 1.1, 0.7), A(3.6, 3.8, 3.8, 3.6, 3.4) * g, 9, 0, ("gold", "orange", "red", "red", "char") if k % 2 else ("orange", "orange", "red", "orange", "gold"))
    mo[q] = {"position": [f"26 * (1 - {ease(0, 0.16)})", f"190 * (1 - math.clamp({T} / 0.16, 0, 1))", f"40 * (1 - math.clamp({T} / 0.16, 0, 1))"], "rotation": [f"7 * math.sin(({T} - 0.16) * 2600) * math.clamp(1 - ({T} - 0.16) / 0.35, 0, 1) * ({T} > 0.16 ? 1 : 0)", 0, 0]}
    for k in range(9):
        a = math.radians(40 * k); o = V_(math.cos(a), 0, math.sin(a)); s = bone(f"s{k}", "root", o * 3); e = r.uniform(0.8, 1.3); chain(s, o * 3 - UP * 2, o + UP * 0.9, UP, A(4.4, 4, 2.8, 1.3) * e, A(3, 2.6, 1.8, 0.9) * e, A(5, 5, 4.6, 4) * e, 14, 0, ("red", "orange", "gold", "hot")); mo[s] = {"scale": f"math.max(0.001, {up(0.15, 0.27, 0.3)})", "position": [f"{-o[0] * 9:.1f} * {ease(0.16, 0.7)}", 0, f"{o[2] * 9:.1f} * {ease(0.16, 0.7)}"]}
    return mo

PEN_FALL, PEN_DOWN, PEN_LIFE = 4.35, 4.90, 6.2                           # (s: BP/scripts/hyeonmu.js)
@model("basalt_pen", PEN_LIFE, HM, lit=("jade", "pale", "gold"))
def basalt_pen():
    """Six-sided columns, as basalt breaks, standing close about the field in stairs, taller the farther off, open toward the wielder (size 4: ten blocks to them, up to fourteen high). They come up one after another
    from either side of the gap to the back of it, and stand; then they go over, inward, all upon the middle, and break there."""
    mo = {}; r = np.random.default_rng(29); bone("root", None, (0, 0, 0)); N = 13
    def hexa(b, c, y0, h, w, m):                                     # (one stave: three slabs through one another)
        for q in (0, 60, 120): box(b, c + UP * (y0 + h / 2), (w, h, w * 0.5774), yaw(q), m)
    for k in range(N):
        g = (k + 0.5) / N; a = math.radians(-116 + 232 * g); o = V_(math.sin(a), 0, math.cos(a)); back = max(0.0, (math.cos(a) + 0.44) / 1.44); p = o * (42 + r.uniform(-1.5, 2.5)); H0 = 7 + 46 * back ** 0.75
        c = bone(f"c{k}", "root", p, (0, -math.degrees(a), 0)); f = bone(f"f{k}", c, p); up_ = 0.04 + 0.34 * back + r.uniform(0, 0.05); t0 = PEN_FALL + 0.10 * (1 - back) + r.uniform(0, 0.08)
        q = f"math.clamp(({T} - {t0:.3f}) / {PEN_DOWN - PEN_FALL - 0.06:.3f}, 0, 1)"; mo[c] = {"position": [0, f"-{H0 + 16:.0f} * (1 - {up(up_, up_ + 0.24, 0.06)})", 0]}; mo[f] = {"rotation": [f"{84 + r.uniform(-3, 3):.0f} * {q} * {q} * {q}", 0, f"{r.uniform(-7, 7):.1f} * {q}"]}
        for j, (dx, dz, hh, w) in enumerate(((-6.4, 1.5, 0.80, 8.6), (3.4, -2.2, 0.62, 8.0), (3.0, 6.2, 1.0, 9.4), (-3.4, -5.6, 0.40, 7.2), (11.0, 2.0, 0.50, 7.6))):
            h = H0 * hh * r.uniform(0.9, 1.1); e = p + V_(dx, 0, dz); n = max(2, int(round(h / 11))); ys = np.linspace(-8, h, n + 1)
            for i in range(n):
                ww = w * r.uniform(0.95, 1.05); hexa(f, e + V_(r.uniform(-0.35, 0.35), 0, r.uniform(-0.35, 0.35)), ys[i], ys[i + 1] - ys[i] - 0.7, ww, ("ink", "rock", "scute", "rock")[(i + j) % 4] if i < n - 1 else ("scute", "rock", "moss")[(k + j) % 3])
                if i and (i + j + k) % 2 == 0: hexa(f, e, ys[i] - 0.9, 1.1, w * 0.97, "jade")      # (the old light in its joints)
            hexa(f, e, h - 0.9, 1.1, w * 0.86, "moss" if (k + j) % 3 else "pale")
    for k in range(22):                                              # what is thrown up as they come, and as they come down
        a = math.radians(-112 + 224 * k / 21); o = V_(math.sin(a), 0, math.cos(a)); p = o * 34; e = r.uniform(2.6, 5.4); b = bone(f"d{k}", "root", p); hexa(b, p, 0, e * 1.6, e, ("rock", "scute", "ink")[k % 3]); g = (1 + math.cos(a)) / 2; s0 = 0.08 + 0.34 * g; t1 = round(PEN_DOWN - 0.02, 2); q = f"({T} < {t1} ? math.max(0, {T} - {s0:.2f}) : {T} - {t1})"; v = r.uniform(16, 44); u = r.uniform(60, 120)
        mo[b] = {"scale": f"math.max(0.001, ({T} > {s0:.2f} ? 1 : 0) * ({T} < {s0 + 1.3:.2f} ? 1 : 0) + ({T} > {t1:.2f} ? 1 : 0))", "position": [f"{-o[0]:.2f} * {v:.0f} * {q} * ({T} < {t1} ? -0.5 : 1)", f"math.max(-14, {u:.0f} * {q} - 118 * {q} * {q})", f"{o[2]:.2f} * {v:.0f} * {q} * ({T} < {t1} ? -0.5 : 1)"], "rotation": [f"{r.uniform(-320, 320):.0f} * {q}", 0, f"{r.uniform(-320, 320):.0f} * {q}"]}
    return mo

NAMES = {"dragon_falls": ("Dragon Gate Falls", "용문의 폭포"), "tiger_peak": ("The Lord's Peak", "산군의 봉우리"), "red_sun": ("The Red Sun", "붉은 해"), "ember_quill": ("Vermilion Quill", "주작의 깃칼"), "basalt_pen": ("The Black Columns", "현무의 주상절리")}
VIEW = {"dragon_falls": (160, 4, 1.7, 46), "tiger_peak": (120, 8, 2.2, 30), "red_sun": (160, 4, 1.7, 46), "ember_quill": (150, 6, 3.4, 34), "basalt_pen": (160, 14, 1.9, 24)}
