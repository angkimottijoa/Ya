"""What the arts of Rex's Masterworks do besides (렉스의 명작의 곁들임): things in the round that come before, with or after the great models of tools/rexfx3d.py.

  ice_berg     a mountain of ice that falls, stands cracked a moment, and bursts      ice_bloom   the flower of ice that opens where it stood
  star_dipper  the seven stars kindling one after another, line by line               star_meteor a star that falls slantwise, its tail after it
  night_claw   one hand up out of the ground, that shuts on whoever stands there       abyss_maw   a mouth in the ground: it gapes, and shuts
  drake_sigil  a sign in blood that draws itself, thorns of ruby standing up in it     drake_cleft the dragon's head, that is cut in two
  tide_crown, levi_crown   the ring of waves of tools/beastfx3d.py in the trident's inks and the Leviathan's
"""
import math
import numpy as np
from rexfx3d import *
from rexfx3d import _star, _skull, _neck, _tendril
from rexfx3d import V, lin, drop, show, ICE, ICELIT, ST, STL, NM, NML, LV, LVL, BL, BLL, X_, Y, Z_, UPR
import beastfx3d
from beastfx3d import rgb

@model("ice_berg", 2.0, ICE, lit=ICELIT)
def ice_berg():
    mo = {}; bone("root", None, (0, 0, 0)); t, e = 0.27, 0.80; r = np.random.default_rng(31); A = bone("all", "root", (0, 0, 0))
    mo[A] = {"position": [f"math.sin({T} * 5200) * 1.6 * {show(0.55, e)}", drop(300, 0, t), 0], "rotation": [0, f"-34 * (1 - {up(0, t)})", 0]}
    P = [(0, 0, 40, 122, 0.0)] + [(k * 60 + 20, 25, 30, (92, 70, 104)[k % 3], 0.16) for k in range(6)] + [(k * 45, 45, 23, (44, 60, 36, 52)[k % 4], 0.30) for k in range(8)]
    for i, (a, R, w, L, lean) in enumerate(P):
        u = circle(a); p = u * R; b = bone(f"berg{i}", A, p + [0, L * 0.4, 0]); sd = np.cross(u, Y); d = Y + u * lean * r.uniform(0.6, 1.4) + sd * r.uniform(-0.12, 0.12)
        crystal(b, p - [0, 8, 0], d, L, w, ("deep", "ice", "frost") if i % 2 else ("ice", "clear", "frost"), sd, 11 if i < 7 else 7)
        for q in range(3 if i < 7 else 1): h = L * (0.22 + 0.24 * q); s_ = 1 if (q + i) % 2 else -1; crystal(b, p + unit(d) * h + sd * s_ * w * 0.24, d * 0.9 + sd * s_ * 0.7 + u * 0.35, w * 1.15, w * 0.42, ("ink", "ice", "clear"), u, 5)      # (lesser ones grown out of it)
        crystal(b, p + unit(d) * L * 0.2, -Y + u * 0.2, L * 0.22 + 12, w * 0.8, ("ink", "deep", "ice"), sd, 4)
        z = lin(e + 0.012 * (i % 5), 1.75); o = r.uniform(60, 120) if i else 14; mo[b] = {"position": [f"{u[0] * o:.0f} * {z}", f"{r.uniform(150, 260):.0f} * {z} * (1 - 1.25 * {z})", f"{u[2] * o:.0f} * {z}"], "rotation": [f"{r.uniform(-150, 150):.0f} * {z}", f"{r.uniform(-120, 120):.0f} * {z}", f"{r.uniform(-150, 150):.0f} * {z}"]}
    shards(mo, 22, ("frost", "clear", "snow", "ice"), 34, 96, 56, t, 0.9, 7, (2.4, 6.0)); shards(mo, 30, ("frost", "core", "clear", "ice"), 24, 130, 70, e, 1.98, 8, (2.6, 7.0), y=54)
    return mo

@model("ice_bloom", 2.3, ICE, lit=ICELIT)
def ice_bloom():
    mo = {}; bone("root", None, (0, 0, 0)); r = np.random.default_rng(5)
    for j, (n, R, L, w, shut, open_, m) in enumerate(((11, 27, 66, 21, -16, 66, ("ink", "deep", "ice", "ice")), (9, 19, 62, 19, -16, 46, ("deep", "ice", "ice", "clear")), (7, 12, 54, 16, -14, 26, ("ice", "clear", "clear", "frost")), (5, 6, 42, 11, -8, 10, ("clear", "frost", "frost", "snow")))):
        for i in range(n):                                          # a petal: blades of ice laid side by side, a rib of light, cut to a point
            sp = bone(f"way{j}_{i}", "root", (0, 0, 0)); b = bone(f"petal{j}_{i}", sp, (R, 2, 0)); mo[sp] = {"rotation": [0, 360 * i / n + 17 * j, 0]}; N = 8; g = r.uniform(0.92, 1.08); o = V(R, 1, 0)
            f = [k / (N - 1) for k in range(N)]; W = [w * g * (0.42 + 0.72 * math.sin(math.pi * min(1, 0.12 + 0.80 * q)) ** 0.9) * (1 if q < 0.86 else 0.42) for q in f]; ms = [m[min(3, int(q * 4))] for q in f]
            chain(b, o, (0.1, 1, 0), Z_, W, [3.6 * (1 - 0.6 * q) for q in f], [L * g / N * 1.22] * N, 0, -5, ms); chain(b, o, (0.1, 1, 0), Z_, [x * 0.16 for x in W], [5.4 * (1 - 0.6 * q) for q in f], [L * g / N * 1.24] * N, 0, -5, "frost")
            for sg in (1, -1): chain(b, o + V(1, 6, sg * w * 0.30), (0.16, 1, sg * 0.10), Z_, [x * 0.34 for x in W[:6]], [2.4] * 6, [L * g / N * 1.1] * 6, 0, -5, m[1])
            s = 0.07 * (3 - j) + 0.012 * (i * 3 % n); q = up(s, s + 0.55, 0.16); mo[b] = {"rotation": [0, 0, f"{shut} + {open_ - shut} * {q}"], "scale": f"math.max(0.001, {up(s, s + 0.30, 0.05)})"}
    H = bone("heart", "root", (0, 10, 0)); [crystal(H, circle(k * 60) * 3 + [0, 2, 0], circle(k * 60) * 0.28 + Y, 34 + 7 * (k % 2), 5, ("clear", "core", "snow"), np.cross(circle(k * 60), Y), 5) for k in range(6)]; [gem(H, circle(k * 60) * (3 + 0.28 * 38) + [0, 41 + 6 * (k % 2), 0], 4.4, "core") for k in range(6)]; mo[H] = {"scale": f"math.max(0.001, {up(0.2, 0.55, 0.2)})", "rotation": [0, f"{T} * 40", 0]}
    for k in range(14): a = k * 137.5; p = circle(a) * (20 + 3.4 * k) + [0, 12, 0]; b = bone(f"snow{k}", "root", p); gem(b, p, 2.6 + k % 3, "snow" if k % 2 else "core"); ph = f"math.clamp(({T} - {0.35 + 0.03 * k:.2f}) / 1.5, 0, 1)"; mo[b] = {"position": [f"7 * math.sin({T} * 150 + {k * 40})", f"58 * {ph}", 0], "rotation": [0, f"{T} * 160", 0], "scale": f"math.max(0.001, math.sin(180 * {ph}))"}
    return mo

DIP = [(-66, 60, 0), (-42, 74, 6), (-20, 70, -4), (2, 62, 4), (14, 34, -4), (50, 30, 6), (58, 62, 0)]
@model("star_dipper", 3.0, ST, lit=STL)
def star_dipper():
    mo = {}; bone("root", None, (0, 0, 0))
    for k, h in enumerate(DIP):
        p = V(*h); b = bone(f"star{k}", "root", p); big = 1.25 if k == 6 else 1; _star(b, p, 15 * big, ("star", "sun" if k % 2 else "violet"), UPR); _star(b, p, 9.5 * big, ("star", "pale"), I3); hoop(b, p, 8.6 * big, 1.3, 1.3, "gold", 16, F=UPR); s = 0.06 + 0.17 * k
        mo[b] = {"scale": f"math.max(0.001, {up(s, s + 0.16, 0.9)} * (1 + 0.10 * math.sin({T} * 420 + {k * 60}) + 0.7 * math.sin(180 * {lin(1.32, 1.62)})))", "rotation": [0, 0, f"{T} * {26 if k % 2 else -26}"]}
        for q in [k + 1] * (k < 6) + [3] * (k == 6):
            d = V(*DIP[q]) - p; L = np.linalg.norm(d); n = bone(f"line{k}", "root", p); [box(n, p + d * (0.5 if j == 0 else f), (2.0, 2.0, L) if j == 0 else (3.6, 3.6, 3.6), frame_of(d, X_) @ (I3 if j == 0 else roll(45)), "pale" if j == 0 else "sun") for j, f in enumerate((0.5, 0.33, 0.66))]; box(n, p + d * 0.5, (0.9, 4.2, L * 0.94), frame_of(d, X_), "violet"); s2 = s + (0.10 if k < 6 else 0.16); mo[n] = {"scale": f"math.max(0.001, {up(s2, s2 + 0.12)})"}
    for k in range(16): p = V(-74 + 9.6 * k, 40 + 23 * math.sin(k * 2.4), 8 * math.cos(k * 1.7)); b = bone(f"dust{k}", "root", p); gem(b, p, 2.0 + k % 3 * 0.8, ("star", "sun", "pale")[k % 3]); mo[b] = {"position": [0, f"4 * math.sin({T} * 130 + {k * 50})", 0], "scale": f"math.max(0.001, {up(0.05 * k, 0.05 * k + 0.3)} * (0.75 + 0.3 * math.sin({T} * 520 + {k * 77})))"}
    return mo

@model("star_meteor", 1.35, ST, lit=STL)
def star_meteor():
    mo = {}; bone("root", None, (0, 0, 0)); t = 0.36; d = unit(V(0.0, 1.0, 0.62)); M_ = bone("comet", "root", (0, 0, 0)); C = V(0, 8, 0); sd = X_; nn = np.cross(d, sd); F = np.stack([sd, d, nn], axis=1)
    b = bone("star", M_, C); _star(b, C, 27, ("star", "violet"), F @ pitch(90) if 0 else np.stack([sd, nn, d], axis=1)); _star(b, C, 24, ("sun", "gold"), np.stack([d, sd, nn], axis=1)); _star(b, C, 24, ("star", "sun"), np.stack([nn, d, sd], axis=1)); ball(b, C, 9, "star", 6, 7); mo[b] = {"rotation": [f"{T} * 500", 0, f"{T} * 260"], "scale": f"math.max(0.001, 1 - {lin(t, t + 0.10)})"}
    TL = bone("tail", M_, C)
    for k in range(9):                                              # the tail: blades of light drawn out behind it, the longest in the middle
        a = k * 40; q = sd * math.cos(math.radians(a)) + nn * math.sin(math.radians(a)); L = (150, 104, 128)[k % 3]; w = (13, 9, 11)[k % 3]; chain(TL, C + q * 8 - d * 4, d + q * 0.06, np.cross(q, d), [w * g for g in (1, 1, 0.8, 0.6, 0.38, 0.14)], [3.4, 3.2, 2.6, 2, 1.4, 0.7], [L / 6 * 1.2] * 6, 0, 1.0, (("star", "sun", "sun", "gold", "violet", "deep"), ("star", "pale", "violet", "violet", "deep", "deep"), ("star", "pale", "azure", "violet", "violet", "deep"))[k % 3])
    mo[TL] = {"scale": [f"math.max(0.001, 1 - {lin(t, t + 0.24)})", 1, 1]}; far = f"{260} * (1 - {lin(0, t)} * (0.55 + 0.45 * {lin(0, t)}))"; mo[M_] = {"position": [f"{far} * {d[0]:.3f}", f"{far} * {d[1]:.3f} - 6 * {lin(t, t + 0.24)}", f"{far} * {d[2]:.3f}"], "scale": show(0, t + 0.24)}
    H = bone("hit", "root", (0, 0, 0)); r = np.random.default_rng(3)
    for k in range(16): a = k * 22.5 + r.uniform(-6, 6); u = circle(a); L = r.uniform(34, 74); chain(H, u * 6 + [0, 1, 0], u + Y * (0.35 + 0.9 * (k % 3) / 2), np.cross(u, Y), (8, 7, 5, 1.6), (2.6, 2.2, 1.8, 0.8), [L * 0.3] * 4, 0, 0, (("star", "star", "sun", "gold"), ("star", "pale", "violet", "deep"))[k % 2])
    mo[H] = {"scale": [f"math.max(0.001, {up(t, t + 0.14, 0.2)})"] * 3}
    fissures(mo, "burn", 7, 46, 3.4, ("deep", "violet", "star"), t, 1.34, 5); shards(mo, 18, ("star", "violet", "sun", "gold"), 10, 74, 56, t, 1.25, 8, (2.2, 4.6)); return mo

@model("night_claw", 1.7, NM, lit=NML)
def night_claw():
    """An arm of the dark thrust up beside someone; the hand opens over them, and shuts."""
    mo = {}; bone("root", None, (0, 0, 0)); r = np.random.default_rng(4); shut = 0.44; A = bone("arm", "root", (0, -4, 26)); g0 = lin(shut - 0.12, shut); g = f"({g0} * {g0})"
    rod(A, [(0, -12, 27), (0, 10, 30), (0, 30, 26), (0, 46, 15)], 9, (15, 9), (13, 8), X_, ("void", "ink", "smoke", "ink", "smoke", "ink"), 0.35); [rod(A, [(x, -8, 34), (x * 1.1, 11, 37), (x * 0.8, 31, 31), (x * 0.5, 46, 20)], 8, (1.8, 1.2), (2.4, 1.6), X_, "vein", 0.3) for x in (-4, 3)]; [spike(A, (0, 8 + 11 * k, 35 - 2 * k), (0, 0.8, 1), 14 - 2 * k, 5, ("ink", "steel", "bone"), n=5) for k in range(3)]
    H = bone("hand", A, (0, 47, 14)); box(H, (0, 50, 7), (20, 8.4, 17), pitch(12), "ink"); box(H, (0, 51.4, 7), (16, 8.4, 14), pitch(12), "smoke"); box(H, (0, 46, 6), (12, 2.4, 11), pitch(12), "vein"); mo[H] = {"rotation": [f"26 - 34 * {g}", 0, 0]}
    for k in range(5):
        th = k == 4; q = V((-8.4 + 5.6 * k) if not th else 10, 50, -1 if not th else 10); d = unit(V(0.13 * (k - 1.5), 0.1, -1)) if not th else unit(V(1, 0, -0.5)); par = H; L = (11, 13, 12.6, 10.4, 9)[k]; p = q
        for j in range(3):
            b = bone(f"f{k}{j}", par, p); l = L * (1, 0.9, 1.35)[j]; w = (5.0, 4.2, 3.6)[j]
            if j < 2: box(b, p + d * l / 2, (w, w, l * 1.1), frame_of(d, X_ if not th else Z_), "smoke" if j else "ink"); box(b, p, (w * 1.2,) * 3, frame_of(d, X_ if not th else Z_), "steel"); box(b, p + d * l / 2 + Y * w * 0.45, (1.1, 1.1, l * 0.9), frame_of(d, X_ if not th else Z_), "vein")
            else: spike(b, p - d, d, l, w * 1.15, ("steel", "steel", "bone", "bone", "blood"), n=5, wide=X_ if not th else Z_, t=0.8)
            o, s = ((-14, 40), (4, 46), (10, 40))[j]; mo[b] = {"rotation": [f"{o} + {s - o} * {g}", 0, 0] if not th else [0, 0, f"({o} + {s - o} * {g}) * 0.7"]}; par = b; p = p + d * l
    mo[A] = {"position": [0, f"-74 * (1 - {up(0, 0.26, 0.10)}) - 5 * {g}", 0], "rotation": [f"16 * (1 - {g}) - 5 + math.sin({T} * 1500) * 1.6 * {show(shut, 1.0)}", 0, 0]}
    for k in range(9): a = k * 40; u = circle(a); p = V(0, 0, 28) + u * r.uniform(11, 15); b = bone(f"clod{k}", "root", p); box(b, p, r.uniform(5, 10, 3), yaw(a) @ pitch(r.uniform(-30, 30)), ("ink", "smoke", "steel")[k % 3]); _tendril(b, p, u * 0.8 + Y, 13 + 4 * (k % 3), 3.2, wide=np.cross(u, Y)); mo[b] = {"scale": f"math.max(0.001, {up(0.01 * k, 0.14 + 0.01 * k, 0.2)})", "rotation": [f"8 * math.sin({T} * 260 + {k * 50})", 0, 0]}
    shards(mo, 10, ("blood", "ink", "smoke"), 9, 34, 24, shut, 1.1, 13, (1.8, 3.6), y=40); return mo

MODELS.pop("abyss_maw", None)
@model("abyss_maw", 3.1, LV, lit=LVL)
def abyss_maw():
    """The mouth of the beast, gaping up out of the ground: lips of black hide, gums, two ranks of teeth and a gullet; it breathes in, and shuts."""
    mo = {}; bone("root", None, (0, 0, 0)); shut = 2.1; r = np.random.default_rng(15); N = 16; z = lin(shut - 0.18, shut); c = f"({z} * {z})"; br = f"math.sin({T} * 210)"
    for i in range(N):
        sp = bone(f"way{i}", "root", (0, 0, 0)); b = bone(f"lip{i}", sp, (76, -6, 0)); mo[sp] = {"rotation": [0, 360 * i / N, 0]}; big = i % 2 == 0; w = 34
        for x, y, sx, sy, lean, m in ((84, 2, 20, 16, -24, "scute"), (76, 9, 18, 14, -8, "ink"), (68, 11, 13, 12, 12, "scute"), (61, 7, 10, 13, 30, "mouth"), (54, 2, 10, 9, 44, "mouth")): box(b, (x, y, 0), (sx, sy, w * x / 80), roll(lean), m)
        for q in (-1, 1): box(b, (70, 17, q * 7), (9, 2.4, 4.4), roll(8) @ yaw(10 * q), "moss"); box(b, (58, 13, q * 6), (7, 2.0, 2.4), roll(30), "belly")
        L = 58 if big else 40; n = 9; W = [(17 if big else 12.5) * (1 - (k / n) ** 1.5) + 0.8 for k in range(n)]; o = V(66 if big else 58, 8, 0); d = V(0.34 if big else 0.16, 1, 0); chain(b, o, d, Z_, W, [x * 0.74 for x in W], [L / n * 1.3] * n, 0, -7, ("belly", "claw", "claw", "claw", "claw", "claw", "claw", "pale", "pale")); chain(b, o + V(0.8, 0, 0), d, Z_, [x * 0.16 for x in W[:6]], [x * 0.74 + 1.4 for x in W[:6]], [L / n * 1.3] * 6, 0, -7, "belly")
        [spike(b, (88 - 5 * q, 8 + 5 * q, 0), (1, 0.55 + 0.4 * q, 0), 26 - 5 * q, 7, ("ink", "scute", "jade", "pale"), n=6, wide=Z_) for q in range(2)]
        for sg in (1, -1): chain(b, (82, 9, sg * 13), (0.8, 0.8, sg * 0.35), Z_, (7, 5.6, 4, 1.4), (1.8, 1.4, 1, 0.6), (8, 7, 6, 5), 0, -8, ("scute", "moss", "jade", "pale"))
        s = 0.015 * (i * 5 % N); mo[b] = {"position": [f"22 * {c}", f"-80 * (1 - {up(s, s + 0.34, 0.08)})", 0], "rotation": [0, 0, f"7 + 5 * {br} - 58 * {c}"]}
    G = bone("gullet", "root", (0, 0, 0))
    for k, (R, y, m) in enumerate(((60, 1.2, "mouth"), (50, 1.8, "ink"), (41, 2.4, "mouth"), (31, 3.0, "ink"), (21, 3.6, "scute"), (12, 4.2, "ink"))): disc(G, (0, y * 0.5, 0), R, y, m, 9)
    for k in range(20): a = k * 18; u = circle(a); spike(G, u * (45 - 13 * (k % 2)), u * -0.5 + Y, 15 - 4 * (k % 2), 4.4, ("belly", "claw", "pale"), n=4, wide=np.cross(u, Y))
    mo[G] = {"scale": [f"math.max(0.001, {up(0.05, 0.4)} * (1 - 0.45 * {c}))", f"1 + 0.25 * {br}", f"math.max(0.001, {up(0.05, 0.4)} * (1 - 0.45 * {c}))"]}
    TN = bone("tongue", "root", (0, 2, 18)); chain(TN, (0, 2, 26), (0, 0.9, -0.7), X_, (15, 15, 14, 12, 9, 6), (6, 5.6, 5, 4.4, 3.4, 2.2), (11, 11, 10, 9, 8, 7), 0, 17, "mouth"); mo[TN] = {"scale": f"math.max(0.001, {up(0.3, 0.6)} * (1 - 0.8 * {c}))", "rotation": [f"12 * math.sin({T} * 330)", f"16 * math.sin({T} * 240)", 0]}
    shards(mo, 26, ("jade", "foam", "scute", "pale"), 30, 96, 66, shut, 3.0, 31, (2.6, 6.0), long=1.2, y=24); return mo

@model("drake_sigil", 2.7, BL, lit=BLL)
def drake_sigil():
    """A sign in blood: two rings that run round to meet themselves, strokes between, and where they cross thorns of ruby."""
    mo = {}; bone("root", None, (0, 0, 0)); r = np.random.default_rng(8)
    for j, (R, w, h, m, n, t0, t1) in enumerate(((58, 5.6, 3.0, ("blood", "ruby"), 24, 0.0, 0.5), (50, 2.0, 2.2, ("clot", "amber"), 24, 0.08, 0.55), (28, 3.6, 2.8, ("ruby", "blood"), 16, 0.3, 0.75))):
        for k in range(n):
            a = 360 * k / n; b = bone(f"arc{j}_{k}", "root", circle(a) * R); hoop(b, (0, h * 0.5, 0), R + r.uniform(-0.8, 0.8), w * r.uniform(0.75, 1.25), h, m[k % 2], 2, a, a + 360 / n * 1.06); s = t0 + (t1 - t0) * (k / n if j % 2 == 0 else 1 - k / n); mo[b] = {"scale": f"math.max(0.001, {up(s, s + 0.10, 0.3)})"}
    for k in range(7):
        a, e = k * 360 / 7, (k + 3) * 360 / 7; p, q = circle(a) * 50, circle(e) * 50; d = q - p; L = np.linalg.norm(d); b = bone(f"cut{k}", "root", p); chain(b, p + [0, 1.4, 0], d, np.cross(d, Y), (4.6, 4.2, 3.6, 3.0, 2.4, 1.2), (2.4,) * 6, [L / 6 * 1.18] * 6, 0, 0, ("clot", "blood", "ruby", "ruby", "blood", "clot")); s = 0.28 + 0.05 * k; mo[b] = {"scale": f"math.max(0.001, {up(s, s + 0.16)})"}
        u = circle(a); b = bone(f"thorn{k}", "root", u * 56); [crystal(b, u * 56 + np.cross(u, Y) * x - [0, 5, 0], u * (0.45 + 0.2 * abs(x) / 6) + Y + np.cross(u, Y) * x * 0.05, 40 * z, 9 * z, ("clot", "blood", "ruby") if x else ("blood", "ruby", "white"), np.cross(u, Y), 6) for x, z in ((0, 1.0), (6, 0.6), (-6, 0.7))]; s = 0.55 + 0.03 * (k * 3 % 7); mo[b] = {"position": [0, f"-46 * (1 - {up(s, s + 0.16, 0.2)})", 0], "scale": show(s, 9)}
    for k in range(18): a = k * 137.5; p = circle(a) * (12 + 2.6 * k) + [0, 3, 0]; b = bone(f"rise{k}", "root", p); box(b, p, (2.0, 7 + 2 * (k % 3), 2.0), yaw(45), ("ruby", "amber", "blood")[k % 3]); ph = f"math.clamp(({T} - {0.45 + 0.05 * k:.2f}) / 0.9, 0, 1)"; mo[b] = {"position": [0, f"{60 + 9 * (k % 4)} * {ph} * {ph}", 0], "scale": f"math.max(0.001, math.sin(180 * {ph}))"}
    return mo

@model("drake_cleft", 2.7, BL, lit=BLL)
def drake_cleft():
    """The dragon's head reared over the field; the sword comes down through it, and the two halves of it fall away."""
    mo = {}; bone("root", None, (0, 0, 0)); s, cut = 2.7, 0.98; C = V(0, 66, 18); A = bone("rear", "root", (0, 0, 40)); H, J = bone("skull", A, C), bone("jaw", A, C); _skull(H, J, s, C)
    _neck(H, [C + V(0, 1, 16), (0, 62, 48), (0, 44, 56), (0, 24, 54), (0, -10, 48)], 9, 26)
    for nm, src in (("s", H), ("j", J)):                            # each bone's cubes sorted to one side or the other; those across the middle are halved
        L, R = [], []
        for q in BONES[src]["cubes"]:
            F = q["F"]; x = abs(F[0]) * q["s"]; reach = x.sum() / 2
            if q["c"][0] > reach * 0.6 or q["c"][0] < -reach * 0.6: (L if q["c"][0] > 0 else R).append(q); continue
            i = int(np.argmax(abs(F[0]) * q["s"])); i = 0 if abs(F[0, 0]) > 0.8 else i
            for sg, O in ((1, L), (-1, R)): n_ = dict(q); n_["s"] = q["s"].copy(); n_["s"][i] /= 2; n_["c"] = q["c"] + F[:, i] * n_["s"][i] / 2 * sg * (1 if F[0, i] >= 0 else -1); O.append(n_)
        BONES[src]["cubes"] = []
        for sg, O, sd in ((1, L, "L"), (-1, R, "R")):
            if nm == "s": b = bone(f"half{sd}", A, (sg * 8, 0, 34)); z = lin(cut, cut + 0.75); mo[b] = {"position": [f"{sg * 20} * {up(cut, cut + 0.3)} + {sg * 16} * {z}", f"-10 * {z} * {z}", 0], "rotation": [f"-8 * {z}", f"{sg * 20} * {z}", f"{-sg} * (5 * {up(cut, cut + 0.12)} + 74 * {z} * {z})"]}; BONES[b]["cubes"] = O; [box(b, (sg * 0.5, 66 + 3 * k, 18 + 11 * k), (1.4, 9, 11), I3, ("amber", "white")[k % 2]) for k in range(-4, 3)]; [box(b, (sg * 0.5, 50 - 9 * k, 42), (1.4, 8, 9), I3, ("white", "amber")[k % 2]) for k in range(5)]
            else: b = bone(f"jaw{sd}", f"half{sd}", C + V(0, -4 * s * 0.4, 6)); BONES[b]["cubes"] = O; mo[b] = {"rotation": [f"8 + 30 * {up(0.3, 0.5, 0.15)}", 0, 0]}
    [BONES.pop(n) for n in ("skull", "jaw")]
    mo[A] = {"position": [0, f"-128 * (1 - {up(0, 0.42, 0.08)})", 0], "rotation": [f"-20 * {up(0.05, 0.34)} * (1 - {lin(0.42, 0.62)}) + math.sin({T} * 2300) * 1.4 * {show(0.4, 0.9)}", 0, 0]}
    B = bone("gash", "root", (0, 60, 10)); [box(B, (0, 60, 10 + 4 * k), (2.6 - 0.5 * abs(k), 150 - 22 * abs(k), 5), I3, "white" if abs(k) < 2 else "amber") for k in range(-3, 4)]; mo[B] = {"scale": [f"math.max(0.001, {show(cut - 0.02, cut + 0.28)} * (1 - {lin(cut, cut + 0.28)}) * 2)", f"{show(cut - 0.02, cut + 0.28)} + 0.001", f"{show(cut - 0.02, cut + 0.28)} + 0.001"]}
    shards(mo, 34, ("ruby", "bone", "amber", "blood"), 12, 92, 46, cut, 2.3, 41, (2.6, 6.4), y=70); return mo

def _again(name, mats):
    import spectacle3d as S; S.MODELS[name] = dict(S.MODELS["sea_crown"], mats={k: mats[k] for k in S.MODELS["sea_crown"]["mats"]})
NAMES.update({"ice_berg": ("Iceberg", "빙산"), "ice_bloom": ("Bloom of Ice", "얼음 꽃"), "star_dipper": ("The Seven Stars", "북두칠성"), "star_meteor": ("Falling Star", "별똥별"), "night_claw": ("Hand of Night", "악몽의 손아귀"), "abyss_maw": ("Maw of the Abyss", "심연의 아가리"), "drake_sigil": ("Sign in Blood", "피의 문양"), "drake_cleft": ("The Dragon Cloven", "갈라지는 용"), "tide_crown": ("Crown of the Tide", "해신의 파도관"), "levi_crown": ("Crown of Venom", "심연의 파도관")})
import spectacle3d as S
S.VIEW.update({"ice_berg": (150, 16, 1.9, 60), "ice_bloom": (150, 26, 2.3, 26), "star_dipper": (180, 4, 2.4, 52), "star_meteor": (120, 14, 1.8, 56), "night_claw": (205, 12, 4.0, 28), "abyss_maw": (150, 28, 1.75, 20), "drake_sigil": (150, 34, 2.6, 14), "drake_cleft": (205, 6, 1.9, 58), "tide_crown": (150, 18, 2.4, 22), "levi_crown": (150, 18, 2.4, 22)})
