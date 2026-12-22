"""Rex's Masterworks (렉스의 명작): the seven weapons, carved in the round. Line Age draws them as pictures given a little
thickness; here each is a model of its own - blades with a ridge and two bevels, round shafts, rings that go round - under the
names the pack already uses (geometry.rpg_w3d_rex_<name>), so its attachables, armour stands and swing clips go on working.

They are built standing up, in pixels of about 0.36 of a unit (the Azure Dragon Spear's are 0.4): y along the weapon with the grip at 0, x across its
broad side, z through it; `write` lays them into the hand.

    python3 tools/rex3d.py out.png [name ...]
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
import dragon3d as D
import spectacle3d as SP
from dragon3d import chain, rod, bone, frame_of, pitch, yaw, roll, I3, BONES, unit
from spectacle3d import box, disc, hoop, ball, circle, model, _euler

GRIP = np.array([-6.0, 12.5, -1.0]); LAY = np.array([[0, 0, -1.0], [1, 0, 0], [0, -1, 0]])       # (x -> up, y -> forward, z -> to the side)
WEAPONS = {}
Y = np.array([0, 1.0, 0]); X_ = np.array([1.0, 0, 0]); Z_ = np.array([0, 0, 1.0])
V = lambda *a: np.array(a, float)

def weapon(name, mats, lit=(), px=0.37):
    def reg(fn): WEAPONS[name] = dict(fn=fn, mats=mats, lit=lit, pale=(), px=px); return fn
    return reg
def ramp5(*c): return tuple(tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in c)

def swatch(mat, rnd):
    """A material as a pixel painter lays it down: broken streaks along the part, a lit pixel here and a pit there."""
    c = [np.array(v, float) for v in D.MATS[mat]]; S = D.SW; img = np.zeros((S, S, 3)); img[:] = c[2]
    for _ in range(26):
        x, w, y, h = int(rnd.integers(0, S)), int(rnd.integers(1, 3)), int(rnd.integers(0, S - 3)), int(rnd.integers(2, 11)); k = 3 if rnd.random() < 0.5 else 1; img[y:y + h, x:x + w] = c[2] * 0.3 + c[k] * 0.7
    for _ in range(14): x, y = int(rnd.integers(0, S)), int(rnd.integers(0, S - 2)); img[y:y + int(rnd.integers(1, 3)), x] = c[4] * 0.7 + c[3] * 0.3 if rnd.random() < 0.55 else c[0] * 0.55 + c[1] * 0.45
    return img.astype(np.uint8)
# ---------------------------------------------------------------- parts
def shaft(b, y0, y1, r, mats, n=None, r1=None):
    """A round shaft: eight-sided pieces, their materials taken in turn."""
    n = n or max(1, int((y1 - y0) / 9)); r1 = r if r1 is None else r1
    for k in range(n):
        a, c = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n; q = r + (r1 - r) * (k + 0.5) / n; m = mats if isinstance(mats, str) else mats[k % len(mats)]
        for t in (0, 45): box(b, (0, (a + c) / 2, 0), (2 * q, c - a + 0.05, 2 * q * math.tan(math.pi / 8) * 1.02), yaw(t), m); box(b, (0, (a + c) / 2, 0), (2 * q, c - a + 0.05, 2 * q * math.tan(math.pi / 8) * 1.02), yaw(t + 90), m)
def collar(b, y, r, h, mat, lip=None):
    disc(b, (0, y, 0), r, h, mat, 4)
    if lip: disc(b, (0, y + h * 0.5, 0), r * 0.82, h * 0.5, lip, 4); disc(b, (0, y - h * 0.5, 0), r * 0.82, h * 0.5, lip, 4)
def helix(b, y0, y1, r, turns, w, t, mat, a0=0.0, n=26, taper=True):
    """A band wound round the shaft."""
    P = [circle(a0 + 360 * turns * k / n) * r + V(0, y0 + (y1 - y0) * k / n, 0) for k in range(n + 1)]
    for k in range(n):
        d = P[k + 1] - P[k]; c = (P[k] + P[k + 1]) / 2; o = unit(c * [1, 0, 1]); f = 1 - (0.6 * abs(2 * (k + .5) / n - 1) ** 3 if taper else 0); box(b, c, (w * f, t, np.linalg.norm(d) * 1.2), frame_of(d, np.cross(d, o)), mat if isinstance(mat, str) else mat[k % len(mat)])
def blade(b, pts, ws, t, mats, n=16, z=0.0, wide=X_, skew=0.0):
    """A blade along a curve: `ws` its widths (even stations), `t` its thickness at the ridge; mats: edge, bevel, flat, ridge.
    Its cross-section steps down from ridge to edge, so light runs along it from either side."""
    P = D.spline([V(*p, z) if len(p) == 2 else V(*p) for p in pts], n + 1); u = np.linspace(0, 1, len(ws))
    for k in range(n):
        f = (k + 0.5) / n; d = P[k + 1] - P[k]; l = np.linalg.norm(d); w = float(np.interp(f, u, ws)); c = (P[k] + P[k + 1]) / 2; F = frame_of(d, wide); th = t * (0.45 + 0.55 * min(1, w / max(ws) * 1.4))
        for s, h, m in ((1.0, 0.24, mats[0]), (0.78, 0.5, mats[1]), (0.52, 0.76, mats[2]), (0.2, 1.0, mats[3])):
            if w * s > 0.5: box(b, c + F[:, 0] * w * skew * (1 - s) * 0.5, (w * s, max(0.5, th * h), l * 1.06), F, m)
def spike(b, root, d, L, w, mats, curl=0.0, bend=0.0, n=6, t=None, wide=X_, first=1.0):
    n = n + 3; f = [k / (n - 1) for k in range(n)]; ws = [max(0.45, w * (1 - q ** 1.25) * 1.02 + 0.3 * q) for q in f]; m = mats if isinstance(mats, str) else [mats[min(len(mats) - 1, int(q * len(mats)))] for q in f]
    chain(b, root, d, wide, ws, [max(0.45, q * (t or 0.7)) for q in ws], [L / n * 1.2 * (1.25 - 0.5 * q) for q in f], curl * (n - 3) / n, bend * (n - 3) / n, m, 0.16)
def jewel(b, c, r, mats, long=1.4):
    """A cut stone: an octagon girdle, narrower tables above and below along y."""
    c = V(*c); disc(b, c, r, r * 0.8, mats[0], 4); disc(b, c + Y * r * 0.62 * long, r * 0.7, r * 0.7, mats[1], 4); disc(b, c - Y * r * 0.62 * long, r * 0.7, r * 0.7, mats[0], 4); disc(b, c + Y * r * 1.15 * long, r * 0.36, r * 0.6, mats[1], 3); disc(b, c - Y * r * 1.15 * long, r * 0.36, r * 0.6, mats[0], 3)
def crystal(b, root, d, L, w, mats, wide=X_, n=5):
    """A shard of ice: six-sided, thickest a third of the way up, a pale spine down its faces, cut to a slanting point."""
    d = unit(d); p = V(*root); n += 2
    for k in range(n):
        f = (k + 0.5) / n; q = w * float(np.interp(f, [0, 0.3, 0.75, 1], [0.62, 1, 0.62, 0.1])); l = L / n; F = frame_of(d, wide); c = p + d * l / 2
        box(b, c, (q, q * 0.58, l * 1.08), F, mats[0] if k < n - 1 else mats[1]); box(b, c, (q * 0.92, q * 0.58, l * 1.06), F @ roll(60), mats[1] if k > n // 2 else mats[0]); box(b, c, (q * 0.92, q * 0.58, l * 1.06), F @ roll(-60), mats[0] if k < n // 2 else mats[1])
        for sg in (1, -1): box(b, c + F[:, 1] * sg * q * 0.32 * 0.98, (max(0.4, q * 0.16), 0.5, l * 1.1), F, mats[2])
        p = p + d * l
    

SILVER = ramp5("39404f", "5a6478", "8b97ab", "c0cad8", "f1f6fb"); GOLD = ramp5("6b3d10", "9c6418", "cf9428", "f0c352", "fff0a8")
# ---------------------------------------------------------------- 바다의 창
@weapon("trident", {"navy": ramp5("08142f", "0d2147", "143263", "1f4b86", "3372b0"), "steel": SILVER, "gold": GOLD, "sea": ramp5("0d5f8f", "1484b4", "24b0d4", "62d8ea", "b8f7fb"), "fin": ramp5("0f3f86", "165bb0", "2580d8", "4fb0f0", "a0e2ff"),
    "pearl": ramp5("9fc4d8", "c4e2ec", "e2f6f8", "f8ffff", "ffffff"), "edge": ramp5("a9bccf", "cfdde8", "eaf3f8", "ffffff", "ffffff")}, lit=("sea", "pearl"))
def trident(b):
    shaft(b, -34, 44, 2.3, ("navy", "navy", "navy"), 9); helix(b, -8, 10, 2.55, 3.5, 1.7, 0.7, "steel", taper=False, n=34)
    for y in (-9, 11): collar(b, y, 3.3, 1.6, "gold", "steel")
    helix(b, 13, 43, 2.7, 1.6, 2.0, 1.0, ("fin", "fin", "sea"), 0, 30); helix(b, 13, 43, 2.7, 1.6, 2.0, 1.0, ("fin", "fin", "sea"), 180, 30)            # (two currents climbing the shaft)
    collar(b, 28, 3.0, 1.3, "gold")
    # the throat: a cup of waves, a pearl set in it on either side
    collar(b, 44, 4.0, 2.4, "gold", "steel"); collar(b, 48, 3.4, 4, "navy"); collar(b, 52, 4.4, 2.0, "steel")
    for k in range(6): u = circle(k * 60 + 30); spike(b, V(0, 46, 0) + u * 3.0, u * 0.8 + Y, 11, 3.4, ("fin", "fin", "sea", "sea", "pearl"), curl=0, bend=13, n=5, wide=np.cross(u, Y))
    disc(b, (0, 57, 0), 5.0, 6.2, "steel", 4, pitch(90)); disc(b, (0, 57, 0), 4.0, 7.6, "gold", 4, pitch(90)); ball(b, (0, 57, 0), 3.9, ("sea", "pearl", "pearl", "pearl", "sea"), 5, 5, pitch(90), 1.18)
    # the tines: the middle one a long leaf, the outer two swept out like breakers and up
    blade(b, [(0, 60), (0, 78), (0, 100)], (4.6, 6.0, 9.4, 8.8, 5.6, 0.8), 3.4, ("edge", "steel", "steel", "sea"), 16)
    for sg in (1, -1): spike(b, (sg * 2.2, 72, 0), (sg * 0.8, -1, 0), 8, 2.8, ("steel", "steel", "edge"), curl=-sg * 0, bend=0, n=4)
    for sg in (1, -1):
        rod(b, [(sg * 3, 55, 0), (sg * 9.5, 55.5, 0), (sg * 14.5, 61, 0), (sg * 14, 69, 0)], 10, (4.6, 4.2), (4.4, 3.4), (0, 0, 1), ("steel",) * 10, 0.3)
        blade(b, [(sg * 14.2, 67), (sg * 12.4, 77), (sg * 13.6, 90)], (4.2, 6.6, 6.2, 4.0, 0.7), 2.8, ("edge", "steel", "steel", "sea"), 11)
        spike(b, (sg * 14.4, 71, 0), (sg * 1, -0.55, 0), 9, 3.2, ("steel", "steel", "edge"), n=4); spike(b, (sg * 13, 60, 0), (sg * 1, 0.15, 0), 9.5, 4.0, ("steel", "gold", "edge"), curl=sg * 9, n=5)
        for j in range(4): spike(b, (sg * (4.2 + 2.7 * j), 57.5 + 0.6 * j, 0), (sg * 0.12, 1, 0), 12 - 2.2 * j, 2.9, ("fin", "fin", "sea", "sea"), curl=-sg * 5, n=4, t=0.3)         # (a web of fin between the tines)
        for j in range(3): spike(b, (sg * (5 + 3.4 * j), 54 + 1.4 * j, 0), (sg * 0.5, -1, 0), 15 - 3 * j, 3.8, ("fin", "fin", "fin", "sea", "pearl"), curl=sg * 13, n=6, t=0.35)              # (and trailing under them, like a skate's)
        for j in (1, -1): spike(b, (sg * 1.5, 53, j * 3.4), (sg * 0.35, 0.7, j), 9, 3, ("steel", "fin", "sea"), n=5, wide=X_, bend=j * 12)
    # the butt: a whale's flukes
    collar(b, -34, 3.2, 2.0, "gold", "steel"); shaft(b, -39, -34, 1.7, "navy", 1); 
    for sg in (1, -1): spike(b, (sg * 0.5, -37.5, 0), (sg * 0.9, -0.75, 0), 15, 5.6, ("steel", "fin", "fin", "sea", "edge"), curl=sg * 12, n=7, t=0.42)
    spike(b, (0, -38, 0), (0, -1, 0), 9, 2.8, ("steel", "steel", "edge"), n=4)

# ---------------------------------------------------------------- 얼음의 창
ICE = {"ice": ramp5("1f6fc4", "3a94e0", "66bcf2", "9adcfb", "d8f7ff"), "clear": ramp5("6fc3ee", "98dcf8", "bfeefd", "e0faff", "ffffff"), "frost": ramp5("bfe6f6", "dcf4fb", "f0fbfe", "ffffff", "ffffff"), "deep": ramp5("0c2a66", "143c8a", "1e55b0", "3176d2", "59a2ec"), "steel": ramp5("3c4c6e", "5a6e96", "879dc2", "bccde4", "eef6ff")}
@weapon("ice_spear", ICE, lit=("frost", "clear"))
def ice_spear(b):
    shaft(b, -33, 46, 2.2, ("steel", "deep", "steel", "steel"), 9); helix(b, -8, 10, 2.5, 3.5, 1.7, 0.7, "deep", taper=False, n=34)
    for y in (-9.5, 11): collar(b, y, 3.2, 1.6, "ice", "frost")
    for k in range(9): a = k * 137.5; u = circle(a); crystal(b, u * 1.8 + V(0, 13 + 3.4 * k, 0), u * 0.75 + Y, 5 + (k * 5 % 4), 2.5, ("ice", "clear", "frost"), np.cross(u, Y), 3)                # (rime grown up the shaft)
    # a snowflake standing round the neck, square to the shaft
    collar(b, 46, 4.0, 2.4, "deep", "steel"); N_ = V(0, 50, 0); disc(b, N_, 3.8, 1.6, "clear", 3)
    for k in range(6):
        u = circle(k * 60); s = np.cross(u, Y); box(b, N_ + u * 6.6, (1.6, 1.3, 12.5), frame_of(u, s), "frost")
        for q, l in ((5.4, 4.6), (9.0, 3.4)):
            for sg in (1, -1): d = unit(u + s * sg * 1.2); box(b, N_ + u * q + d * l / 2, (1.1, 1.0, l), frame_of(d, Y), "clear")
        crystal(b, N_ + u * 11.6, u, 4.6, 2.4, ("ice", "clear", "frost"), s, 3)
    # the head: one great crystal with light down its heart, four lesser ones leaning out round its foot, and shards that hang about it
    crystal(b, (0, 49, 0), Y, 50, 12.5, ("ice", "clear", "frost"), X_, 11)
    for sg in (1, -1): box(b, (0, 70, sg * 3.75), (0.9, 34, 0.8), I3, "frost")
    for sg in (1, -1):
        blade(b, [(sg * 4.6, 54), (sg * 7.6, 64), (sg * 6.0, 79)], (3, 5.6, 4.6, 0.8), 2.4, ("frost", "clear", "ice", "frost"), 8)
        crystal(b, (sg * 4, 52, 0), (sg * 0.95, 1, 0), 21, 5.6, ("deep", "ice", "frost"), X_, 6); crystal(b, (sg * 3.6, 52, 0), (sg * 1, 0.12, 0), 12, 4.2, ("deep", "ice", "frost"), Y, 4); crystal(b, (sg * 1.2, 51, sg * 2.4), (sg * 0.2, 1, sg * 0.5), 19, 4.8, ("ice", "clear", "frost"), X_, 6); crystal(b, (-sg * 1.6, 51, sg * 2.0), (-sg * 0.45, 1, sg * 0.75), 13, 3.8, ("deep", "ice", "frost"), X_, 5)
    for k, (x, y, z, L, w) in enumerate(((13.5, 78, 1, 9, 3.2), (-12.5, 84, -1, 8, 2.8), (9.6, 90, -2, 6, 2.2), (-14.5, 70, 2, 6, 2.4), (-8.0, 95, 1, 5, 1.8), (16.5, 66, -1, 5, 2.0))): crystal(b, (x, y - L / 2, z), (0.12 * (-1) ** k, 1, 0), L, w, ("clear", "clear", "frost"), X_, 3)
    collar(b, -33, 3.2, 2, "ice", "frost"); crystal(b, (0, -33, 0), -Y, 19, 5.4, ("ice", "clear", "frost"), X_, 5)
    for k in range(4): u = circle(k * 90 + 45); crystal(b, u * 1.8 + V(0, -33, 0), u * 0.9 - Y, 8, 2.8, ("deep", "ice", "frost"), np.cross(u, Y), 3)

# ---------------------------------------------------------------- 심판의 지팡이
@weapon("judgment_staff", {"ivory": ramp5("8d7f8f", "b9adb8", "ded6da", "f6f1f0", "ffffff"), "gold": GOLD, "violet": ramp5("3a1b86", "5630b8", "7d50e6", "ab86ff", "dcc8ff"), "star": ramp5("b79cff", "d8c8ff", "f1eaff", "ffffff", "ffffff"), "night": ramp5("140d33", "1e1549", "2c2166", "43358c", "6455b8"),
    "sun": ramp5("ffc848", "ffdc78", "ffeca8", "fff8d8", "ffffff")}, lit=("violet", "star", "sun"))
def judgment_staff(b):
    shaft(b, -34, 48, 2.2, ("ivory", "ivory", "ivory"), 9); helix(b, -8, 10, 2.5, 3.5, 1.8, 0.7, "night", taper=False, n=34); helix(b, 14, 46, 2.5, 1.5, 1.4, 0.9, "gold", 0, 28); helix(b, 14, 46, 2.5, 1.5, 1.4, 0.9, "gold", 180, 28)
    for y in (-9.5, 11.5, 30, 47): collar(b, y, 3.4, 1.6, "gold", "ivory")
    for sg in (1, -1): jewel(b, (0, 30, sg * 3.2), 1.5, ("violet", "star"))
    # a lily of gold, two wings lifting from it
    for k in range(6): u = circle(k * 60 + 30); spike(b, V(0, 47, 0) + u * 2.0, u * 0.65 + Y, 11, 3.2, ("gold", "gold", "ivory", "sun"), bend=-9, n=5, wide=np.cross(u, Y), t=0.4)
    for sg in (1, -1):
        for j in range(5): d = V(sg * (1.0 - 0.13 * j), 0.05 + 0.3 * j, 0); spike(b, (sg * (2.6 + 0.3 * j), 50.5 + 1.8 * j, 0), d, 19 - 1.6 * j, 3.6, ("gold", "ivory", "ivory", "ivory", "star"), curl=sg * 7, n=7, t=0.36)      # (its feathers, the lowest longest)
        box(b, (sg * 5, 54.5, 0), (3.6, 2.6, 9), frame_of((sg * 0.6, 1, 0), X_), "gold")
    # the sphere: three rings, each set across the last, a star burning in the middle of them
    C = V(0, 76, 0)
    for R, F, m, w in ((15.0, pitch(90), "gold", 2.4), (12.6, pitch(90) @ roll(62), "ivory", 1.7), (12.0, pitch(24) @ roll(-20), "gold", 1.7)):
        hoop(b, C, R, w, 1.7, m, 22, 0, 360, F)
    for k in range(12): u = roll(k * 30)[:, 0]; box(b, C + u * 15.0, (1.6, 1.0, 2.6), frame_of(u, Z_), "violet" if k % 3 else "sun")
    for d, L, w in ((Y, 13.5, 3.8), (-Y, 10.5, 3.8), (X_, 8.2, 3.2), (-X_, 8.2, 3.2), (Z_, 8, 3.2), (-Z_, 8, 3.2)): spike(b, C, d, L, w, ("star", "star", "violet", "violet", "star"), n=5, wide=X_ if abs(d[0]) < 0.5 else Y, t=1.0)
    for a in (45, 135, 225, 315): spike(b, C, roll(a)[:, 0], 5.6, 2.4, ("star", "violet", "violet"), n=3, t=1.0)
    ball(b, C, 3.3, "star", 4, 5)
    box(b, (0, 60, 0), (3.0, 4, 3.0), yaw(45), "gold"); spike(b, (0, 90, 0), Y, 13, 3.8, ("gold", "gold", "ivory", "sun"), n=5); [spike(b, (sg * 4.5, 90, 0), (sg * 0.45, 1, 0), 8, 2.8, ("gold", "ivory", "sun"), n=4, curl=-sg * 9) for sg in (1, -1)]
    collar(b, -34, 3.2, 2, "gold", "ivory"); crystal(b, (0, -35, 0), -Y, 17, 4.8, ("violet", "violet", "star"), X_, 5); [spike(b, circle(k * 90) * 2 + V(0, -34, 0), circle(k * 90) * 0.55 - Y, 10, 2.6, ("gold", "gold", "ivory"), n=5, bend=16, wide=np.cross(circle(k * 90), Y)) for k in range(4)]

# ---------------------------------------------------------------- 심판의 망치
@weapon("judgment_hammer", {"ivory": ramp5("7f7468", "ab9f90", "d6cbba", "f2eadb", "fffdf4"), "gold": GOLD, "iron": ramp5("22252f", "343946", "4d5464", "717a8c", "a3adbd"), "sun": ramp5("ffb52e", "ffcf58", "ffe48c", "fff5c8", "ffffff"), "red": ramp5("4a0d12", "741820", "a32a2e", "cf4a42", "f08468"), "edge": ramp5("cfc7b8", "e8e2d6", "faf7f0", "ffffff", "ffffff")}, lit=("sun",), px=0.35)
def judgment_hammer(b):
    shaft(b, -32, 52, 2.7, ("iron", "iron", "iron"), 9); helix(b, -11, 12, 3.0, 4.0, 2.0, 0.8, "red", taper=False, n=38)
    for y in (-12.5, 13.5, 32): collar(b, y, 4.0, 2.0, "gold", "ivory")
    helix(b, 16, 31, 3.0, 1.0, 1.5, 0.9, "gold", 0, 18); helix(b, 16, 31, 3.0, 1.0, 1.5, 0.9, "gold", 180, 18)
    collar(b, 40, 4.4, 5, "ivory"); collar(b, 44, 5.0, 2, "gold")
    H = 58; block = lambda x, w, h, d, m: box(b, (x, H, 0), (w, h, d), I3, m)
    # the head: a block bound in gold, its striking face stepped out and studded; behind, a great curved axe-blade
    block(0, 15, 17, 14, "ivory"); block(0, 13, 19, 11, "ivory"); block(0, 10, 13, 16.5, "gold"); block(12.5, 12, 19, 16, "ivory"); block(12.5, 12, 21, 12, "ivory"); block(12.5, 12, 15, 18.6, "ivory")
    for x in (7.2, 18.2): block(x, 2.4, 22, 13.4, "gold"); block(x, 2.4, 19.2, 17.0, "gold"); block(x, 2.4, 15.4, 19.6, "gold")
    block(21.5, 5, 21, 17.4, "iron"); block(21.5, 5, 23, 13.4, "iron"); block(24.2, 1.6, 17, 14, "ivory"); block(25.2, 1.0, 10, 8, "gold"); [box(b, (25.2, H + p * 6.6, q * 5), (1.2, 2.2, 2.2), I3, "gold") for p in (1, -1) for q in (1, -1)]
    for sg in (1, -1):
        disc(b, (0, H, sg * 8.0), 5.6, 2.0, "gold", 4, pitch(90)); disc(b, (0, H, sg * 8.8), 4.0, 2.0, "iron", 4, pitch(90)); disc(b, (0, H, sg * 9.4), 2.8, 1.8, "sun", 4, pitch(90))
        for k in range(8): u = roll(k * 45 + 22.5)[:, 0]; box(b, V(0, H, sg * 8.9) + u * 5.4, (1.3, 1.2, 3.4), frame_of(u, Z_), "sun" if k % 2 else "gold")
        for (x0, y0), (x1, y1) in (((8.6, 5.5), (11.6, 1.2)), ((11.6, 1.2), (12.4, 3.4)), ((12.4, 3.4), (17.0, -4.6))): p, q = V(x0, H + y0, sg * 9.5), V(x1, H + y1, sg * 9.5); box(b, (p + q) / 2, (1.5, 0.8, np.linalg.norm(q - p) * 1.1), frame_of(q - p, np.cross(q - p, Z_)), "sun")      # (lightning let into its cheek)
    box(b, (-9.5, H, 0), (8, 11, 9), I3, "gold"); box(b, (-13, H, 0), (6, 13, 5.4), I3, "ivory")
    for j, (R, t, m) in enumerate(((13.6, 5.0, "ivory"), (17.4, 3.4, "ivory"), (20.8, 2.0, "edge"), (22.6, 0.9, "edge"))):
        sp = (34, 44, 52, 56)[j]; [box(b, V(-6 - R * math.cos(math.radians(a)), H + 1.12 * R * math.sin(math.radians(a)), 0), (4.6 if j < 3 else 2.2, t, 2 * R * math.tan(math.radians(sp / 18)) * 1.3), frame_of(V(R * math.sin(math.radians(a)), 1.12 * R * math.cos(math.radians(a)), 0), X_), m) for a in np.linspace(-sp, sp, 19)]
    for sg in (1, -1): spike(b, (-19.5, H + sg * 18, 0), (0.25, sg, 0), 10, 5.4, ("edge", "edge", "edge"), curl=-sg * 0 + sg * 8, n=5, t=0.25); box(b, (-15.0, H + sg * 6.5, 0), (9, 1.6, 6.2), roll(-sg * 34), "gold")
    # crowned
    collar(b, 68.5, 5.4, 2.6, "gold", "ivory"); blade(b, [(0, 69), (0, 78), (0, 90)], (5.5, 7.4, 5.4, 0.8), 4.0, ("edge", "ivory", "ivory", "sun"), 9)
    for k in range(4): u = circle(k * 90 + 45); spike(b, u * 4 + V(0, 68, 0), u * 0.6 + Y, 10, 3.2, ("gold", "gold", "ivory", "edge"), bend=-15, n=5, wide=np.cross(u, Y))
    collar(b, -32, 4.4, 2.6, "gold", "ivory"); jewel(b, (0, -38, 0), 3.2, ("red", "red")); [spike(b, circle(k * 90) * 3.2 + V(0, -33, 0), circle(k * 90) * 0.5 - Y, 11, 2.8, ("gold", "gold", "ivory"), bend=17, n=5, wide=np.cross(circle(k * 90), Y)) for k in range(4)]; spike(b, (0, -42, 0), -Y, 8, 2.8, ("gold", "ivory", "edge"), n=4)

# ---------------------------------------------------------------- 악몽
@weapon("nightmare", {"ink": ramp5("08050c", "110a18", "1c1226", "2c1d3a", "46325a"), "steel": ramp5("2c2332", "443850", "66566f", "948397", "cbbccb"), "blood": ramp5("7a0418", "ab0a22", "e01e36", "ff5560", "ffa8a2"), "bone": ramp5("7c6a6e", "a5928f", "cdbdb2", "ebe0d2", "fffaf0"), "edge": ramp5("a08c9c", "c6b4c0", "e4d6de", "fbf2f6", "ffffff"), "eye": ramp5("ffcf5a", "ffde86", "ffecb4", "fff8de", "ffffff"), "hide": ramp5("240a18", "381024", "521a32", "742a46", "9c4660")}, lit=("blood", "eye"), px=0.35)
def nightmare(b):
    shaft(b, -20, 6, 2.2, "ink", 3); helix(b, -19, 5, 2.5, 5, 1.7, 0.8, "hide", taper=False, n=44)
    # the pommel: a claw shut on a drop of blood
    collar(b, -20, 3.2, 1.8, "steel"); jewel(b, (0, -25.5, 0), 2.7, ("blood", "blood")); [spike(b, circle(k * 90 + 45) * 2.6 + V(0, -20.5, 0), circle(k * 90 + 45) * 0.6 - Y, 11, 2.4, ("steel", "ink", "bone"), bend=20, n=6, wide=np.cross(circle(k * 90 + 45), Y)) for k in range(4)]
    # the guard: an eye that is open, lidded in steel, and a bat's wing to either side with its fingers and web
    C = V(0, 11, 0); disc(b, C, 5.8, 5.6, "ink", 4, pitch(90)); disc(b, C, 4.9, 7.4, "steel", 4, pitch(90))
    for sg in (1, -1): disc(b, C + Z_ * sg * 3.6, 3.7, 1.6, "blood", 4, pitch(90)); disc(b, C + Z_ * sg * 4.2, 2.6, 1.4, "eye", 4, pitch(90)); box(b, C + Z_ * sg * 4.9, (0.9, 4.4, 0.9), I3, "ink"); [box(b, C + V(0, q * 3.6, sg * 4.2), (8.6, 1.9, 2.0), roll(q * 0), "steel") for q in (1, -1)]
    for sg in (1, -1):
        j0 = V(sg * 5, 11, 0); j1 = V(sg * 14, 17.5, 0); rod(b, [j0, (sg * 9.5, 15.5, 0), j1], 5, (3.6, 2.6), (3.6, 2.6), (0, 0, 1), "steel", 0.3); spike(b, j1, (sg * 0.35, 1, 0), 9, 2.6, ("steel", "bone", "bone"), curl=-sg * 8, n=5)
        for d, L in (((sg * 1, 0.1, 0), 13), ((sg * 0.8, -0.75, 0), 14), ((sg * 0.25, -1, 0), 12)): spike(b, j1, d, L, 2.2, ("steel", "steel", "steel", "bone"), curl=sg * 5, n=6)
        for q in range(9): f = q / 8; a = math.radians(-2 - 78 * f); L = (11 - 3.0 * math.sin(f * 3 * math.pi) ** 2) * (1 - 0.1 * f); d = V(sg * math.cos(a), math.sin(a), 0); box(b, j1 + d * L / 2, (3.0, 0.8, L), frame_of(d, X_ if abs(d[0]) < 0.7 else Y), "hide")       # (web, scalloped between the fingers)
        spike(b, (sg * 5, 7.5, 0), (sg * 0.8, -1, 0), 8, 2.6, ("steel", "ink", "bone"), curl=sg * 12, n=5)
    # the blade: black, its heart split open and burning, thorns down it one way and the other
    blade(b, [(0, 15), (0.5, 40), (-0.4, 65), (0.6, 92)], (8.6, 7.6, 8.8, 8.0, 7.0, 4.6, 0.8), 3.4, ("edge", "steel", "ink", "blood"), 26)
    for k, (y, L, sg) in enumerate(((20, 11, 1), (24, 10, -1), (36, 9, 1), (43, 10, -1), (55, 8, 1), (62, 7.5, -1), (72, 6, 1))): spike(b, (sg * 3.0, y, 0), (sg * 0.75, 1, 0), L, 3.6, ("ink", "steel", "steel", "edge"), curl=-sg * 9, n=5, t=0.45)
    for k in range(5): y = 22 + 12 * k; box(b, (0.3, y, 0), (3.6 - 0.3 * k, 1.0, 4.0 - 0.3 * k), roll(35 if k % 2 else -35), "blood")
    for sg in (1, -1): spike(b, (sg * 2.6, 15, 0), (sg * 0.25, 1, 0), 15, 3.6, ("hide", "blood", "blood", "bone"), curl=-sg * 3, n=6, t=0.9)

# ---------------------------------------------------------------- 레비아탄
@weapon("leviathan", {"scale": ramp5("06201f", "0b3230", "124a45", "1d6a60", "36947f"), "bone": ramp5("6f7461", "979c84", "c0c4a8", "e2e4cc", "fcfdf0"), "venom": ramp5("3f8f10", "62bf1c", "90e636", "c2fb74", "f0ffc4"), "belly": ramp5("5c6b4a", "7f9063", "a5b582", "c9d6a6", "e8f0cc"), "edge": ramp5("a9b6a4", "cbd6c4", "e6eee0", "fbfff8", "ffffff"), "ink": ramp5("050d0e", "0a1819", "122526", "1e3839", "335455"), "eye": ramp5("ffb020", "ffc648", "ffdc7c", "fff0b8", "ffffff"), "mouth": ramp5("4a0f2a", "6e1c3e", "983058", "c25078", "e4849c")}, lit=("venom", "eye"), px=0.32)
def leviathan(b):
    # the grip is its neck, scaled and wound, down to a tail that curls round on itself
    shaft(b, -18, 6, 2.6, ("scale", "ink", "scale", "scale"), 6); helix(b, -17, 5, 2.9, 4.5, 1.9, 0.8, "belly", taper=False, n=40)
    P = [V(0, -17, 0), V(0, -23, 0), V(4, -28, 0), V(9.5, -26, 0), V(9.5, -20, 0), V(5.5, -19, 0)]; rod(b, P, 14, (5.4, 1.2), (5.4, 1.2), (0, 0, 1), ("scale", "scale", "ink"), 0.35); [spike(b, p, d, 6, 2.6, ("scale", "venom", "venom"), n=4, t=0.4) for p, d in ((V(0.5, -24, 0), (-0.8, -0.8, 0)), (V(4.5, -28.5, 0), (0.0, -1, 0)), (V(9.8, -26.5, 0), (0.9, -0.6, 0)))]
    # the guard is its head, jaws wide, and the blade comes out between them like a tongue
    for x, y, w, h, d, m in ((0, 9, 12, 7, 10, "scale"), (0, 12.5, 14.5, 6, 11.6, "scale"), (0, 11, 10, 9, 13, "ink")): box(b, (x, y, 0), (w, h, d), I3, m)
    for q in (1, -1):                                             # (its brow, from either side: plates of scale round a stone of venom)
        for k in range(3): box(b, (0, 7.0 + 3.0 * k, q * (6.7 + 0.2 * k)), (11 - 2.2 * k, 2.2, 1.0), I3, "scale")
        for x in (-4.5, 4.5): box(b, (x, 12.8, q * 6.9), (2.4, 4.4, 1.2), roll(-18 if x > 0 else 18), "belly")
        jewel(b, (0, 11.5, q * 6.9), 1.9, ("venom", "venom"), 1.2); spike(b, (0, 15, q * 5.4), (0, 1, q * 0.25), 10, 4.0, ("scale", "belly", "bone"), n=5, t=0.4)
    for sg in (1, -1):
        rod(b, [(sg * 5, 11, 0), (sg * 9.6, 16, 0), (sg * 10.4, 25, 0), (sg * 7.6, 32, 0)], 8, (6.6, 3.4), (8.4, 4.6), (0, 0, 1) if 0 else (1, 0, 0), ("scale", "scale", "scale", "scale", "scale", "ink", "scale", "scale"), 0.3)          # (jaw above, jaw below)
        rod(b, [(sg * 4.4, 14, 0), (sg * 7.2, 18, 0), (sg * 7.8, 25, 0), (sg * 5.8, 30.5, 0)], 6, (2.6, 1.6), (5.4, 3), (1, 0, 0), "mouth", 0.3)
        for q in (1, -1):
            for k, L in enumerate((9.5, 6.5, 5, 4)): p = (V(sg * 6.6, 31, q * 1.9), V(sg * 8.0, 27, q * 2.6), V(sg * 8.2, 23.4, q * 3.0), V(sg * 7.6, 20, q * 3.0))[k]; spike(b, p, (-sg * 1, 0.55 if k == 0 else 0.25, 0), L, 2.2 if k else 2.8, "bone", curl=sg * 7, n=4)
            box(b, (sg * 9.6, 16.5, q * 4.4), (3.0, 4.4, 1.2), roll(-sg * 20), "ink"); box(b, (sg * 9.5, 16.8, q * 4.95), (1.9, 3.0, 0.8), roll(-sg * 20), "eye"); box(b, (sg * 9.5, 16.8, q * 5.3), (0.6, 2.6, 0.5), roll(-sg * 20), "ink")
            spike(b, (sg * 7, 11, q * 4), (sg * 0.9, -0.9, q * 0.35), 14, 3.4, ("scale", "scale", "bone", "bone"), curl=sg * 7, n=6)
        for k in range(4): spike(b, (sg * (6.6 + 1.0 * k), 8.6 + 3.4 * k, 0), (sg * 1, -0.35 + 0.1 * k, 0), 11 - 1.4 * k, 4.2, ("scale", "scale", "venom", "venom"), curl=-sg * 0, n=5, t=0.3)         # (frills of fin behind the jaws)
    # the blade: a fang, curved, venom running down its channel, the back of it ridged like a spine, teeth along the edge
    c_ = [(0, 13), (-1.6, 34), (-0.6, 58), (7.5, 84)]; blade(b, c_, (8.6, 9.6, 11, 10.4, 8.0, 4.6, 0.8), 3.8, ("edge", "bone", "bone", "venom"), 24); Q = D.spline([V(*p, 0) for p in c_], 25)
    for k in range(4, 21, 3): p = Q[k]; t_ = unit(Q[k + 1] - Q[k]); n_ = np.cross(t_, Z_); w = 5.4 * (1 - 0.35 * max(0, k - 12) / 12); spike(b, p + n_ * (w - 1.6), n_ * 0.9 - t_ * 0.45, 7.2 - 0.12 * k, 3.6, ("scale", "scale", "ink", "bone"), n=4, t=0.6); spike(b, p - n_ * (w - 1.6) + t_ * 3, -n_ * 0.9 + t_ * 0.75, 5.0, 3.2, ("bone", "edge", "edge"), n=3, t=0.35)
    for k in range(3, 20): p, q = Q[k], Q[k + 1]; t_ = unit(q - p); n_ = np.cross(t_, Z_); w = 11 * (0.36 - 0.007 * k); box(b, (p + q) / 2 + n_ * w * 0.75, (w * 0.62, 3.4, np.linalg.norm(q - p) * 1.1), frame_of(q - p, n_), "scale" if k % 3 else "ink")

# ---------------------------------------------------------------- 발뭉
@weapon("balmung", {"steel": ramp5("4c4a55", "74727e", "a5a4ae", "d4d3d8", "faf9fa"), "gold": GOLD, "blood": ramp5("5e0410", "8f0a1a", "c81c28", "f24a42", "ff9a80"), "dark": ramp5("1c1018", "2c1a24", "432a34", "644450", "8f6a72"), "edge": ramp5("d8d2c4", "ece8de", "fbf9f4", "ffffff", "ffffff"), "sun": ramp5("ffcf4c", "ffe07c", "ffefb0", "fffadc", "ffffff"), "leather": ramp5("30140e", "4a2016", "6b3222", "8f4a32", "b56c4a")}, lit=("blood", "sun"), px=0.34)
def balmung(b):
    shaft(b, -26, 6, 2.5, "leather", 4); helix(b, -25, 5, 2.8, 5.5, 1.3, 0.8, "gold", taper=False, n=48); collar(b, -10, 3.4, 1.8, "gold")
    collar(b, -26, 3.8, 2.2, "gold", "dark"); jewel(b, (0, -31.5, 0), 3.2, ("blood", "blood")); [spike(b, circle(k * 90) * 3 + V(0, -26.5, 0), circle(k * 90) * 0.6 - Y, 11.5, 2.8, ("gold", "gold", "gold", "sun"), bend=19, n=6, wide=np.cross(circle(k * 90), Y)) for k in range(4)]
    # the guard: a dragon's wings in gold, its head laid along the foot of the blade, a ruby where its heart was
    box(b, (0, 10, 0), (13, 8, 8.4), I3, "gold"); box(b, (0, 10, 0), (10, 11, 7), I3, "gold"); box(b, (0, 9, 0), (16, 4.4, 6), I3, "dark")
    for sg in (1, -1): disc(b, (0, 10, sg * 4.6), 3.8, 1.6, "dark", 4, pitch(90)); disc(b, (0, 10, sg * 5.3), 2.8, 1.8, "blood", 4, pitch(90)); box(b, (0.8, 10.9, sg * 6.2), (1.1, 1.1, 0.6), I3, "sun")
    for sg in (1, -1):
        rod(b, [(sg * 6, 10, 0), (sg * 14, 13.5, 0), (sg * 21, 12.5, 0), (sg * 25, 18, 0)], 9, (5.2, 2.6), (5.4, 2.6), (0, 0, 1), "gold", 0.3); spike(b, (sg * 24.6, 16.5, 0), (sg * 0.15, 1, 0), 9, 3.0, ("gold", "gold", "sun"), curl=-sg * 9, n=5)
        for j, (x, y, L, a) in enumerate(((22, 13, 13, 0.75), (17.5, 13, 15.5, 0.5), (13, 13, 14.5, 0.3), (9, 11.5, 11, 0.15))): spike(b, (sg * x, y, 0), (sg * a, -1, 0), L, 2.4, ("gold", "gold", "gold", "sun"), curl=sg * 6, n=6); [box(b, V(sg * (x - 2.2 - q * 0.25), y - 1.6 - 2.2 * q, 0) + V(sg * a * 2.0 * q, 0, 0), (3.6 - 0.35 * q, 2.6, 1.2), I3, "blood" if q else "dark") for q in range(4)] if j < 3 else None
        for q in (1, -1): spike(b, (sg * 3.4, 14, q * 2.4), (sg * 0.45, 1, q * 0.05), 15, 3.6, ("gold", "gold", "gold", "sun"), curl=-sg * 6, n=6, t=0.6)
    # the blade: broad, a red channel down it with bars of gold let in, its edge bitten where it met the dragon
    blade(b, [(0, 14), (0, 50), (0, 100)], (13, 12.4, 12.8, 13.4, 13.4, 12.6, 9.0, 0.9), 4.0, ("edge", "steel", "steel", "blood"), 26)
    box(b, (0, 47, 0), (3.6, 60, 4.1), I3, "dark"); box(b, (0, 47, 0), (2.0, 58, 4.6), I3, "blood")
    for sg in (1, -1): box(b, (sg * 2.3, 47, 0), (0.9, 62, 4.4), I3, "gold")
    for k in range(6): y = 23 + 9.6 * k; box(b, (0, y, 0), (4.6, 1.3, 5.0), roll((-1) ** k * 28), "sun"); box(b, (0, y + 3.2, 0), (1.2, 4.0, 5.0), roll((-1) ** k * -24), "sun")
    box(b, (0, 78.5, 0), (4.2, 4.2, 4.7), roll(45), "gold"); box(b, (0, 78.5, 0), (2.2, 2.2, 5.1), roll(45), "blood")
    for sg, y in ((1, 38), (-1, 57), (1, 70), (-1, 27)): spike(b, (sg * 5.6, y, 0), (sg * 0.85, 0.8, 0), 7, 4.2, ("steel", "steel", "edge"), curl=-sg * 10, n=4, t=0.35)

# ---------------------------------------------------------------- out
BONEUP = ("rightArm", "body", (-5, 22, 0)), ("rightItem", "rightArm", (-6, 15, 1)), ("rpg_w3d", "rightItem", tuple(GRIP)), ("rpg_w3d_tilt", "rpg_w3d", tuple(GRIP)), ("rpg_w3d_spin", "rpg_w3d_tilt", tuple(GRIP))
def build(name):
    m = WEAPONS[name]
    with SP.using(m):
        BONES.clear(); b = bone("rpg_w3d_spin", None, (0, 0, 0)); m["fn"](b); D.swatch = swatch; tex = D.texture(); cubes = []
        for n, q in enumerate(BONES[b]["cubes"], 1):
            q["faces"] = D.faces(q, I3, n); F = LAY @ q["F"]; c = GRIP + LAY @ q["c"] * m["px"]; s = q["s"] * m["px"]; r = _euler(F)
            e = {"origin": [round(float(v), 3) for v in c - s / 2], "size": [round(float(v), 3) for v in s], "uv": {f: {"uv": [u, v], "uv_size": [w, h]} for f, (u, v, w, h), _ in q["faces"]}}
            if any(abs(v) > 0.01 for v in r): e["pivot"] = [round(float(v), 3) for v in c]; e["rotation"] = r
            cubes.append(e)
        W, H = D.TEX_W, D.TEX_H
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]}, {"name": "body", "parent": "waist", "pivot": [0, 24, 0]}] + [{"name": n, "parent": p, "pivot": list(v)} for n, p, v in BONEUP]; bones[-1]["cubes"] = cubes
    return Image.fromarray(tex, "RGBA"), {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.rpg_w3d_rex_{name}", "texture_width": W, "texture_height": H, "visible_bounds_width": 8, "visible_bounds_height": 8, "visible_bounds_offset": [0, 1, 0]}, "bones": bones}]}

def icon(name, n=32, ss=6):
    """The weapon's picture for the bag: the model itself seen from its flat side, lying corner to corner, tip up and to the right, in a dark line."""
    m = WEAPONS[name]
    with SP.using(m):
        BONES.clear(); b = bone("rpg_w3d_spin", None, (0, 0, 0)); m["fn"](b); D.swatch = swatch; tex = D.texture(); polys = []; h = math.sqrt(0.5); eye = np.array([0.22, 0.30, 0.93]); eye /= np.linalg.norm(eye)
        for k, q in enumerate(BONES[b]["cubes"], 1):
            D.faces(q, I3, k) if False else None; F = q["F"]; c = q["c"]; hs = q["s"] / 2
            for ax in range(3):
                for sg in (1, -1):
                    nr = F[:, ax] * sg
                    if nr @ eye <= 0.05: continue
                    u_, v_ = F[:, (ax + 1) % 3] * hs[(ax + 1) % 3], F[:, (ax + 2) % 3] * hs[(ax + 2) % 3]; o = c + nr * hs[ax]; pts = [o + u_ + v_, o + u_ - v_, o - u_ - v_, o - u_ + v_]; polys.append((o @ eye, [(h * (x[0] + x[1]), h * (x[1] - x[0])) for x in pts], np.array(RAMP(m, q)[min(4, max(0, int(1.2 + 3.4 * (nr @ eye) * 0.8 + 0.8 * nr[1])))])))
    A = np.array([p for _, ps, _ in polys for p in ps]); lo, hi = A.min(0), A.max(0); N = n * ss; k = (N - 3 * ss) / max(hi - lo); mid = (lo + hi) / 2; im = Image.new("RGBA", (N, N)); dr = ImageDraw.Draw(im)
    for _, ps, col in sorted(polys, key=lambda t: t[0]): dr.polygon([(N / 2 + (x - mid[0]) * k, N / 2 - (y - mid[1]) * k) for x, y in ps], fill=(*[int(v) for v in col], 255))
    a = np.asarray(im).astype(float).reshape(n, ss, n, ss, 4).transpose(0, 2, 1, 3, 4).reshape(n, n, ss * ss, 4); cov = (a[..., 3] > 0).mean(2); rgb = a[..., :3].sum(2) / np.maximum((a[..., 3] > 0).sum(2), 1)[..., None]; on = cov > 0.34; o = np.zeros((n, n, 4), np.uint8); o[on, :3] = rgb[on]; o[on, 3] = 255
    pad = np.pad(on, 1); edge = (pad[:-2, 1:-1] | pad[2:, 1:-1] | pad[1:-1, :-2] | pad[1:-1, 2:]) & ~on; o[edge] = (18, 14, 26, 255); return Image.fromarray(o, "RGBA")
RAMP = lambda m, q: m["mats"][q["mat"]]

def write(arc_rp):
    """Puts the seven in the place of the ones Line Age came with."""
    for name in WEAPONS:
        im, geo = build(name); g = os.path.join(arc_rp, "models", "entity", f"rpg_w3d_rex_{name}.geo.json"); t = os.path.join(arc_rp, "textures", "models", f"rpg_w3d_rex_{name}.png"); assert os.path.exists(g) and os.path.exists(t), name
        json.dump(geo, open(g, "w"), separators=(",", ":")); im.save(t); i = os.path.join(arc_rp, "textures", "items", "rpg", "rex", f"rex_{name}.png"); assert os.path.exists(i), name; icon(name).save(i)

if __name__ == "__main__":
    d = sys.argv[1]; os.makedirs(d, exist_ok=True)
    for name in sys.argv[2:] or WEAPONS: im, geo = build(name); json.dump(geo, open(f"{d}/{name}.geo.json", "w")); im.save(f"{d}/{name}.png"); print(name, len(geo["minecraft:geometry"][0]["bones"][-1]["cubes"]), "cubes", im.size)
