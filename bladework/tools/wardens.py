"""방어, the first two (docs/arcania/boss_redesign.md).

  db_bamboo       대숲의 왕 흑죽       an old black bear who has sat so long that a grove has grown on him. At 60% it splits, and every stalk is a spear.     To do: behind his wall of bamboo a light blow comes back at you - one heavy one splits it along the grain
  db_spare_lion   흑철 갈기 사자왕     a lion whose mane is rows of iron plates. At 60% it opens.     To do: he throws the plates; while they are in the air his neck is bare. Four blows there, and when they come home they have nowhere to go but in

    python3 tools/wardens.py out_dir [key]"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB, lancers as LC
from bosskit import A, Rig
from bigbody import blob, round_
from flurry import aim
from taowu import Beast
Z = (0, 0, 0)
PAL = {**LC.PAL, "bear": ((58, 60, 70), "fur"), "bearD": ((38, 40, 50), "fur"), "bearL": ((98, 98, 104), "fur"), "muzz": ((158, 138, 114), "fur"), "cres": ((222, 212, 184), "fur"), "pad": ((34, 30, 34), "skin"),
       "bam": ((122, 144, 86), "stalk"), "bamD": ((82, 108, 70), "stalk"), "bamO": ((168, 158, 98), "stalk"), "bamN": ((186, 184, 138), "stalk"), "bamI": ((228, 216, 170), "bark"), "blf": ((92, 128, 74), "bark"), "blfD": ((58, 92, 66), "bark"), "cord": ((130, 60, 48), "rope"),
       "sand": ((192, 154, 104), "fur"), "sandD": ((146, 108, 74), "fur"), "sandL": ((222, 198, 156), "fur"), "mane": ((78, 52, 46), "hair"), "maneD2": ((50, 36, 38), "hair"), "blk": ((62, 66, 78), "iron"), "blkD": ((40, 43, 54), "iron"), "blkL": ((112, 116, 124), "iron"), "gild": ((178, 140, 74), "iron"), "manR": ((122, 54, 46), "hair")}
_k = {v[1] for v in LC.PAL.values()}
PAL = {k: (v[0], v[1] if v[1] in _k or v[1] == "stalk" else "bark") for k, v in PAL.items()}
@K.style
def stalk(w, h, f, base, seed, g):
    """Smooth, and lit down one side; a few long streaks; a pale bloom under each joint."""
    n = np.array([[K._hash(x, y // 5, seed) for x in range(w)] for y in range(h)]); u = (np.arange(w) + 0.5) / max(1, w); v = 0.86 + 0.24 * np.sin(np.clip(u * 1.1, 0, 1) * math.pi)[None, :] + 0.07 * (n > 0.8) - 0.08 * (n < 0.14); y = np.arange(h)[:, None] / max(1, h); v = v + 0.10 * (y < 0.10) - 0.08 * (y > 0.93); return np.clip(np.asarray(base, float) * v[..., None], 0, 255), None
def cane(R, b, p, rot, h, w, kind="bam", cut=False, seg=9.0, leaves=0, r=None, kinds=None):
    """A stalk of bamboo standing on p, leaning by rot. cut: struck through on the slant, the pale inside of it showing."""
    x, y, z = p; n = max(2, round(h / seg)); s = h / n; q = lambda o, d, k: R.cube(b, o, d, k, rot=rot, pivot=tuple(p))
    for i in range(n):
        g = w * (1 - 0.05 * i); k = kind if kinds is None else kinds[i % len(kinds)]; q((x - g / 2, y + s * i, z - g * 0.36), (g, s - 0.3, g * 0.72), k); q((x - g * 0.36, y + s * i, z - g / 2), (g * 0.72, s - 0.3, g), k); q((x - g * 0.56, y + s * (i + 1) - 0.7, z - g * 0.56), (g * 1.12, 0.9, g * 1.12), "bamN")
    if cut:
        g = w * (1 - 0.05 * n); [q((x - g / 2 + g * 0.24 * j, y + h, z - g * (0.5 - 0.06 * j)), (g * (1 - 0.24 * j) if j < 3 else g * 0.28, g * 0.75 * (j + 1), g * (1 - 0.12 * j)), ("bamI", kind, "bamI", kind)[j]) for j in range(4)]
    for j in range(leaves):
        a = 2.4 * j + (r.uniform(0, 1) if r is not None else 0); f = 0.62 + 0.38 * j / max(1, leaves - 1); rx, rz = math.radians(rot[0]), math.radians(rot[2]); e = A(x, y, z) + A(math.sin(rz) * h * f, math.cos(rx) * math.cos(rz) * h * f, -math.sin(rx) * h * f); R.curve(b, tuple(e), aim(math.sin(a), 0.25, math.cos(a)), 3, 4.4, 2.6, 0.7, (17, 0, 0), ("blf", "blfD")[j % 2])
def foot(R, b, x, z, w, y, kind, toe, claw, n=4, long=1.2, cl=3.4):
    blob(R, b, (x, y - 2.3, z - 1.8), (w, 4.6, w * long), kind); front = z - 1.8 - w * long / 2
    for q in range(n): u = x + (q - (n - 1) / 2) * w * 0.94 / n; R.cube(b, (u - w * 0.44 / n, y - 4.6, front - 1.6), (w * 0.88 / n, 3.2, 3.6), toe); R.cube(b, (u - 0.6, y - 4.2, front - 1.4 - cl), (1.2, 1.6, cl), claw, rot=(12, 0, 0), pivot=(u, y - 3.2, front - 1.4))
def legs(R, F, H, up, low, dark, w1, w2, footF, footH):
    b = R.bone
    for s, sd in ((-1, "r"), (1, "l")):
        x, y, z = F["x"] * s, F["y"], F["z"]; b(f"fa_{sd}", "chest", (x, y, z)); b(f"fb_{sd}", f"fa_{sd}", (x, y - F["a"], z)); b(f"fc_{sd}", f"fb_{sd}", (x, y - F["a"] - F["b"], z)); blob(R, f"fa_{sd}", (x + 0.6 * s, y - 4.6, z), (w1, 17, w1 * 1.2), up); blob(R, f"fb_{sd}", (x, y - F["a"] - F["b"] * 0.42, z), (w1 * 0.82, F["b"] + 3, w1 * 0.9), low); footF(f"fc_{sd}", x, z)
        x, y, z = H["x"] * s, H["y"], H["z"]; b(f"ha_{sd}", "loin", (x, y, z)); b(f"hb_{sd}", f"ha_{sd}", (x, y - H["a"], z)); b(f"hc_{sd}", f"hb_{sd}", (x, y - H["a"] - H["b"], z)); b(f"hd_{sd}", f"hc_{sd}", (x, y - H["a"] - H["b"] - H["can"], z)); blob(R, f"ha_{sd}", (x + 0.7 * s, y - 4.6, z), (w2, 16, w2 * 1.35), up); blob(R, f"hb_{sd}", (x, y - H["a"] - 4, z), (w2 * 0.74, H["b"] + 2.4, w2 * 0.84), low); yy = y - H["a"] - H["b"]; blob(R, f"hc_{sd}", (x, yy - H["can"] * 0.45, z), (w2 * 0.6, H["can"] + 2.4, w2 * 0.62), dark); footH(f"hd_{sd}", x, z, yy - H["can"])

# ================================================================ 흑죽
class Bear(Beast):
    F = dict(x=10.0, y=30.0, z=-12.0, a=13.0, b=12.4, foot=4.6); H = dict(x=8.6, y=28.0, z=17.0, a=11.6, b=10.6, can=4.4, foot=3.8); tails, crest = 1, False
    st = {**Beast.st, "bp": (0, -1.6, 0), "lo": (-2, 0, 0), "ch": (5, 0, 0), "nk": (6, 0, 0), "hd": (6, 0, 0), "tl": (0, 0, 0), "gr": 0.0}
    def seq(s, L, *ks, loop=False):
        """gr: the grove, leaning forward over his head (1), or shaken back (-)."""
        c = super().seq(L, *ks, loop=loop); full = [(t, {**s.st, **p}, *(e or ["io"])) for t, p, *e in ks]
        for i in range(6): c.key(f"gv{i}", *[(t, ((70 + 6 * (i % 2)) * p["gr"], 0, 0), e) for t, p, e in full], late=0.04 + 0.025 * i)
        return c
GROVE = (("chest", -13, ((-6.5, 34, 5.2), (0.5, 42, 5.8), (7, 30, 5.0))), ("chest", -5, ((-9, 30, 4.8), (-2.5, 50, 6.2), (5, 44, 5.4))), ("body", 2, ((-6, 46, 5.6), (1.5, 56, 6.4), (8.5, 32, 5.0))), ("body", 8.5, ((-8, 36, 5.0), (0, 50, 5.8), (6, 40, 5.2))), ("loin", 14, ((-5, 40, 5.2), (3, 44, 5.4))), ("loin", 20, ((-2, 30, 4.8), (5, 26, 4.4))))
def bear():
    R = Rig("heukjuk", 1024, PAL, 2); b = R.bone; ch = []; r = np.random.default_rng(42); F, H = Bear.F, Bear.H; h = "head"
    b("root", None, Z); b("body", "root", (0, 31, 3)); b("loin", "body", (0, 31, 9)); b("chest", "body", (0, 32, -4)); b("neck", "chest", (0, 33, -16)); b("head", "neck", (0, 33, -25)); b("jaw", "head", (0, 29, -28)); b("tail_0", "loin", (0, 33, 27))
    blob(R, "chest", (0, 31.6, -8), (25, 23, 21), "bear"); blob(R, "chest", (0, 41.4, -7), (17, 8, 17), "bearD"); blob(R, "chest", (0, 23.6, -9), (16, 8, 16), "bearD"); blob(R, "body", (0, 31, 5), (23, 21, 18), "bear"); blob(R, "body", (0, 22.6, 5), (17, 6, 17), "bearD"); blob(R, "loin", (0, 30.4, 18), (22, 20, 18), "bear"); blob(R, "loin", (0, 38, 16), (14, 6, 15), "bearD"); blob(R, "neck", (0, 34, -20), (17, 17, 13), "bear"); blob(R, "neck", (0, 41, -19), (12, 5, 11), "bearD"); blob(R, "tail_0", (0, 32, 28.6), (5, 5, 5), "bearD")
    for s in (-1, 1):                                                                                # (the moon on his chest, as they have in these hills; and the coat hanging long)
        for j in range(4): R.cube("chest", (s * (1.2 + 2.7 * j) - 1.7, 23.4 + 1.5 * j + 0.35 * j * j, -19.6 + 0.35 * j * j), (3.4, 3.4 - 0.3 * j, 1.6), "cres", rot=(0, 0, 22 * s + 7 * j * s), pivot=(s * (1.2 + 2.7 * j), 25, -19))
        for j, (par, z) in enumerate((("chest", -14), ("chest", -6), ("body", 1), ("body", 8), ("loin", 14), ("loin", 21))):
            for q in range(2): n = f"hang{j}{q}{(s + 1) // 2}"; ch.append([f"{n}_{k}" for k in range(2)]); R.tail(ch[-1], par, ((10.4 - 2.4 * q) * s, 25.5 - 2.6 * q, z + 2.6 * q), (0.14 * s, -1, 0.10), (5.0, 4.4), (4.8, 2.0), (2.2, 1.0), ("bearD", "bear", "bearL")[(j + q) % 3])
    # the head: broad, low, grey with age about the brow; the muzzle short and square
    blob(R, h, (0, 34.6, -30), (18, 16, 14), "bear"); blob(R, h, (0, 31.6, -39), (10.6, 9, 10), "muzz"); blob(R, h, (0, 35.4, -38), (7.4, 4.4, 10), "bearL", rot=(8, 0, 0)); R.cube(h, (-2.7, 33.4, -45), (5.4, 3.4, 2.4), "pad"); R.cube(h, (-0.4, 29.4, -44.2), (0.8, 4.4, 0.8), "pad")
    for s in (-1, 1):
        R.cube(h, (5.1 * s - 1.5, 35.4, -37.4), (3.0, 2.4, 1.6), "bearD", rot=(0, 18 * s, -10 * s), pivot=(5 * s, 36, -37)); R.cube(h, (5.2 * s - 0.9, 35.8, -37.9), (1.8, 1.6, 1.0), "iris", rot=(0, 18 * s, -10 * s), pivot=(5 * s, 36, -37)); blob(R, h, (5.4 * s, 38.6, -36.2), (6.4, 2.8, 4), "bearL", rot=(12, 0, -14 * s)); [R.curve(h, (s * (4.0 + 1.6 * q), 38.8, -37.4), aim(0.6 * s, 0.05 - 0.2 * q, -0.4), 2, 3.4, 1.4, 0.5, (16, 0, 0), "cres") for q in range(3)]
        blob(R, h, (7.6 * s, 42.2, -27), (6.4, 6.4, 3.6), "bearD", rot=(-8, 0, -14 * s)); R.cube(h, (7.6 * s - 1.7, 40.8, -29.2), (3.4, 3.4, 0.8), "muzz", rot=(-8, 0, -14 * s), pivot=(7.6 * s, 42, -27)); R.curve(h, (3.4 * s, 28.4, -43), aim(0.05 * s, -1, -0.12), 2, 2.6, 1.8, 0.6, (6, 0, 0), "tusk")
        for q in range(4): n = f"ruff{q}{(s + 1) // 2}"; ch.append([f"{n}_{j}" for j in range(3)]); R.tail(ch[-1], h, (8.4 * s, 39 - 3.8 * q, -26 + 0.6 * q), (0.8 * s, -0.7, 0.6), (4.6, 4.2, 3.6), (4.8, 2.0), (2.2, 0.9), ("bear", "bearL", "bearD", "bear")[q])
    blob(R, "jaw", (0, 27, -37), (8.6, 4.2, 11), "muzz"); R.cube("jaw", (-3, 28.6, -42), (6, 0.8, 9), "gum" if "gum" in PAL else "pad"); [R.cube("jaw", (x - 0.5, 28.8, -42.2), (1, 1.6, 1), "tusk") for x in (-2.8, -1, 1, 2.8)]
    for q in range(3): n = f"beard{q}"; ch.append([f"{n}_{j}" for j in range(3)]); R.tail(ch[-1], "jaw", (3 * (q - 1), 25.4, -38 + abs(q - 1)), (0.1 * (q - 1), -1, 0.1), (3.8, 3.4, 3.0), (3.0, 1.4), (1.8, 0.8), ("bearL", "cres", "bearL")[q])
    legs(R, F, H, "bear", "bearD", "bearD", 11.5, 12.5, lambda n, x, z: foot(R, n, x, z, 11.6, 4.6, "bearD", "bear", "horn", 5, 1.15, 5.2), lambda n, x, z, y: foot(R, n, x, z - 1.5, 10.4, y, "bearD", "bear", "horn", 5, 1.35, 3.4))
    # what they once put on him, and what he has outgrown: split bamboo laced with cord
    for s, sd in ((-1, "r"), (1, "l")):
        x, y, z = F["x"] * s, F["y"], F["z"]
        for j in range(4): R.cube(f"fa_{sd}", (x + 5.6 * s - 1.3, y + 3.2 - 4.4 * j, z - 7.4 + 0.5 * j), (2.6, 4.8, 14.8 - j), ("bamO", "bam", "bamO", "bamD")[j], rot=(0, 0, (13 - 5 * j) * s), pivot=(x + 5.6 * s, y + 5 - 4.4 * j, z)); R.cube(f"fa_{sd}", (x + 6.5 * s - 1.0, y + 4.4 - 4.4 * j, z - 7.0), (2.0, 1.1, 14), "bamN", rot=(0, 0, (13 - 5 * j) * s), pivot=(x + 5.6 * s, y + 5 - 4.4 * j, z))
        [R.cube(f"fa_{sd}", (x + 7.0 * s - 0.6, y - 12, z + q), (1.4, 18, 1.4), "cord", rot=(0, 0, 4 * s), pivot=(x, y, z)) for q in (-4.4, 3.2)]
        for form in ("p1", "p2"):
            n = b(f"{form}_bra_{sd}", f"fb_{sd}", (x, y - F["a"], z))
            for j in range(6): a = math.radians(-100 + 40 * j); X, D = x + 5.6 * math.sin(a), z - 5.6 * math.cos(a); L = 11 if form == "p1" else 14 + 2 * (j % 2); R.cube(n, (X - 1.5, y - F["a"] - 11.4, D - 1.5), (3.0, L, 3.0), ("bam", "bamO", "bamD")[j % 3], rot=((0, -math.degrees(a), 0) if form == "p1" else (-22 * math.cos(a), -math.degrees(a), 22 * math.sin(a))), pivot=(X, y - F["a"] - 11, D)); form == "p2" and R.cube(n, (X - 0.8, y - F["a"] - 11.4 + L, D - 0.8), (1.6, 3.6, 1.6), "bamI", rot=(-22 * math.cos(a), -math.degrees(a), 22 * math.sin(a)), pivot=(X, y - F["a"] - 11, D))
            [R.cube(n, (x - 6.0, y - F["a"] - q, z - 6.0), (12, 1.2, 12), "cord") for q in (3.4, 8.6)]
    # the grove
    for i, (par, z, row) in enumerate(GROVE):
        top = {"chest": 44.6, "body": 40.6, "loin": 40.0}[par] - (1.6 if i == 5 else 0); g = b(f"gv{i}", par, (0, top - 3, z)); blob(R, par, (0, top - 1.2, z), (15 - abs(i - 2), 4.4, 8), "moss")
        for s in (-1, 1): R.curve(par, (6.4 * s, top - 0.6, z), aim(0.9 * s, -0.7, 0.1 * (-1) ** i), 3, 4.6, 3.0, 1.0, (0, 0, 8 * s), "moss")
        for j, (x, hh, w) in enumerate(row):
            lean = (r.uniform(-7, 5) - 2, 0, 1.0 * x + r.uniform(-3, 3)); kinds = (("bam", "bam", "bamD"), ("bamO", "bam", "bam"), ("bamD", "bam", "bamD"))[(i + j) % 3]; cane(R, b(f"p1_g{i}{j}", g, (x, top - 3, z)), (x, top - 4, z), lean, hh, w, cut=(i + j) % 4 == 3, leaves=0 if (i + j) % 4 == 3 else 6, r=r, kinds=kinds)
            sp = (lean[0] * 1.5 + (z - 3) * -1.5, 0, lean[2] * 2.7 + 2 * (x > 0)); cane(R, b(f"p2_g{i}{j}", g, (x, top - 3, z)), (x, top - 4, z), sp, hh * 0.72, w, cut=True, seg=13.0, leaves=2 if j == 1 else 0, r=r, kinds=kinds)
    n = b("p2_pole", h, (0, 29.6, -41)); round_(R, n, (0, 29.6, -41), 3.0, 62, "bam", "x"); [R.cube(n, (x - 0.6, 26.2, -44.4), (1.2, 6.8, 6.8), "bamN") for x in (-24, -12, 12, 24)]
    for s in (-1, 1): [R.cube(n, (s * (31 + 2.6 * j) - 1.6, 27.2 + 0.9 * j, -43.2), (3.2, 5.2 - 1.2 * j, 4.6 - 0.9 * j), ("bamI", "bam", "bamI", "bamI")[j]) for j in range(4)]; [R.curve(n, (s * (20 + 5 * j), 31, -41), aim(0.8 * s, 0.7, 0.5 * (-1) ** j), 3, 4.6, 2.6, 0.7, (14, 0, 0), ("blf", "blfD")[j % 2]) for j in range(3)]
    return R, ch

# ================================================================ 사자왕
class Lion(Beast):
    F = dict(x=8.4, y=28.0, z=-11.0, a=12.0, b=11.6, foot=4.4); H = dict(x=7.0, y=28.0, z=18.0, a=11.0, b=10.0, can=8.4, foot=3.4); tails, crest = 6, False
    st = {**Beast.st, "bp": (0, -1.6, 0), "lo": (-2, 0, 0), "ch": (3, 0, 0), "nk": (-6, 0, 0), "hd": (6, 0, 0), "tl": (24, 0, 0), "mo": 0.0}
    def seq(s, L, *ks, loop=False):
        """mo: how far the plates stand open (0 shut, 1 a wheel about his head)."""
        c = super().seq(L, *ks, loop=loop); full = [(t, {**s.st, **p}, *(e or ["io"])) for t, p, *e in ks]
        for i, (n, *_) in enumerate(RINGS):
            for k in range(n): c.key(f"pl_{i}_{k}", *[(t, (-(72 - 12 * i) * p["mo"], 0, 0), e) for t, p, e in full], late=0.03 * i + 0.008 * (k % 3))
        return c
RINGS = ((13, -13.0, 11.6, 17.0, 6.8), (12, -18.5, 10.2, 14.0, 6.2), (11, -23.5, 8.6, 11.0, 5.4))                                                       # (how many, where along the neck, how far out, how long, how wide)
def lion():
    R = Rig("heukcheol", 1024, PAL, 2); b = R.bone; ch = []; r = np.random.default_rng(46); F, H = Lion.F, Lion.H; h = "head"
    b("root", None, Z); b("body", "root", (0, 29, 3)); b("loin", "body", (0, 30, 9)); b("chest", "body", (0, 30, -4)); b("neck", "chest", (0, 33, -14)); b("head", "neck", (0, 38, -23)); b("jaw", "head", (0, 34, -25))
    blob(R, "chest", (0, 28.8, -8), (20, 21, 20), "sand"); blob(R, "chest", (0, 37.6, -7), (13, 6, 15), "sandD"); blob(R, "chest", (0, 20.6, -9), (12, 6, 14), "sandL"); blob(R, "body", (0, 29, 5), (16, 15, 19), "sand"); blob(R, "body", (0, 22.6, 5), (10, 4, 17), "sandL"); blob(R, "loin", (0, 29.4, 18), (16.6, 15, 17), "sand"); blob(R, "loin", (0, 35.8, 16), (10, 4, 14), "sandD"); blob(R, "neck", (0, 36, -18), (14.6, 16, 14), "maneD2")
    for i in range(5): z = -8 + 7 * i; par = "chest" if i < 1 else "body" if i < 3 else "loin"; y = (40.4, 37.6, 36.6, 37.8, 37.2)[i]; R.cube(par, (-4.6 + 0.3 * i, y, z - 4.4), (9.2 - 0.6 * i, 1.8, 8.4), "blk", rot=(9, 0, 0), pivot=(0, y, z)); R.cube(par, (-4.9 + 0.3 * i, y - 0.4, z + 2.6), (9.8 - 0.6 * i, 1.6, 1.6), "gild", rot=(9, 0, 0), pivot=(0, y, z)); BB.spire(R, par, (0, y + 1, z), (0, 0.8, 0.7), 8 - i, 3.2, "blkL", 2, twin=False)
    # the mane he was born with, dark and matted; and over it, the one he had made
    for i, (z, rad, n) in enumerate(((-13, 7.4, 11), (-20, 6.8, 9))):
        for k in range(n): a = 2 * math.pi * (k + 0.5 * i) / n; s_, c_ = math.sin(a), math.cos(a); m = f"hair{i}{k}"; ch.append([f"{m}_{j}" for j in range(3)]); R.tail(ch[-1], "neck", (rad * s_, 36 + rad * c_, z), (0.75 * s_, 0.75 * c_ - 0.2, 0.9), (5.0, 4.6, 4.2), (4.6, 2.0), (2.4, 1.0), ("mane", "maneD2", "mane", "maneD2")[k % 4])
    for i, (n, z, rad, L, w) in enumerate(RINGS):
        for k in range(n):
            a = 360 / n * (k + 0.5 * (i % 2)); g = b(f"pl_{i}_{k}b", "neck", (0, 36, z), (0, 0, a)); p = b(f"pl_{i}_{k}", g, (0, 36 + rad, z)); y = 36 + rad; q = lambda o, d, kind: R.cube(p, o, d, kind, rot=(56, 0, 0), pivot=(0, y, z)); big = 1.0 - 0.10 * math.cos(math.radians(a)) * (i == 0); l = L * big
            q((-w / 2, y - 1, z - 0.8), (w, l * 0.72, 1.6), ("blk", "blkD")[(k + i) % 2]); q((-w * 0.36, y - 1 + l * 0.72, z - 0.7), (w * 0.72, l * 0.17, 1.4), "blk"); q((-w * 0.18, y - 1 + l * 0.89, z - 0.6), (w * 0.36, l * 0.12, 1.2), "blkL"); q((-0.8, y - 0.6, z - 1.7), (1.6, l * 0.84, 1.2), "gild" if k % 3 == 0 else "blkL"); [q((x - 0.35, y, z - 1.0), (0.7, l * 0.68, 2.0), "blkL") for x in (-w / 2, w / 2)]; q((-0.9, y + l * 0.12, z - 2.1), (1.8, 1.8, 0.8), "gild")
    # the head: long in the muzzle, broad across the nose, the eyes small under all that brow
    blob(R, h, (0, 39.2, -28), (14, 13, 13), "sand"); blob(R, h, (0, 36.6, -37.4), (9.4, 8.6, 12), "sandL"); blob(R, h, (0, 40.2, -36), (6.6, 4.8, 13), "sand", rot=(9, 0, 0)); R.cube(h, (-2.8, 38.4, -44.2), (5.6, 3.2, 2.2), "nose"); R.cube(h, (-0.45, 33.6, -43.8), (0.9, 5, 0.8), "strp"); blob(R, h, (0, 44.4, -30), (11.6, 3.8, 9), "sandD", rot=(10, 0, 0))
    for s in (-1, 1):
        R.cube(h, (5.0 * s - 1.7, 40.8, -35.0), (3.4, 2.4, 1.8), "dark", rot=(0, 20 * s, -14 * s), pivot=(4.5 * s, 41.6, -34)); R.cube(h, (5.0 * s - 1.15, 41.1, -35.5), (2.3, 1.7, 1.0), "iris", rot=(0, 20 * s, -14 * s), pivot=(4.5 * s, 41.6, -34)); R.cube(h, (5.0 * s - 0.35, 41.1, -35.8), (0.8, 1.7, 0.6), "dark", rot=(0, 20 * s, -14 * s), pivot=(4.5 * s, 41.6, -34)); blob(R, h, (4.7 * s, 43.6, -34.0), (6.2, 2.6, 5.4), "sandD", rot=(12, 0, -16 * s)); blob(R, h, (2.9 * s, 35.0, -41.4), (5.0, 6.0, 4.8), "sandL"); [R.cube(h, (3.0 * s + 1.2 * q * s - 0.3, 35.4 + 0.9 * (q % 2), -44.0), (0.6, 0.6, 0.5), "strp") for q in range(3)]
        blob(R, h, (6.4 * s, 45.2, -24.6), (4.4, 4.4, 3), "sandD", rot=(-14, 0, -24 * s)); R.curve(h, (3.2 * s, 33.6, -42), aim(0.08 * s, -1, -0.08), 4, 2.5, 2.4, 0.6, (6, 0, 0), "tusk"); R.curve("jaw", (2.6 * s, 31.6, -40.6), aim(0.1 * s, 1, -0.1), 3, 1.6, 1.7, 0.6, (0, 0, 0), "tusk"); [R.cube(h, (3.5 * s - 0.5, 31.6, -39 + 2.0 * q), (1.0, 1.7, 1.3), "tusk") for q in range(3)]
        for q in range(3): R.cube(h, (6.2 * s - 0.9, 36.4 + 3.6 * q, -31 + 0.9 * q), (1.8, 4.2, 8.4 - q), ("blkD", "blk", "blk")[q], rot=(0, 0, (8 - 7 * q) * s), pivot=(6.2 * s, 38, -28))
    for k, (y, w, L) in enumerate(((46.6, 5.0, 9.6), (46.2, 3.8, 7.6), (46.2, 3.8, 7.6))): x = (0, 4.2, -4.2)[k]; R.cube(h, (x - w / 2, y, -34 + abs(x) * 0.5), (w, 1.6, 9), "blk", rot=(12, 0, -2.4 * x), pivot=(x, y, -30)); BB.spire(R, h, (x, y + 0.8, -31 + abs(x) * 0.5), (0.05 * x, 1, 0.35), L, w * 0.8, "gild" if k == 0 else "blkL", 2, twin=False)
    [R.cube(h, (x - 0.5, 32.6, -43.0), (1.0, 1.4, 1.0), "tusk") for x in (-1.4, -0.45, 0.45, 1.4)]; blob(R, "jaw", (0, 31.4, -35.4), (7.6, 4.0, 13), "sandL"); R.cube("jaw", (-2.4, 33.0, -40), (4.8, 0.8, 11), "gum" if "gum" in PAL else "crimson")
    for q in range(3): n = f"beard{q}"; ch.append([f"{n}_{j}" for j in range(3)]); R.tail(ch[-1], "jaw", (2.4 * (q - 1), 30, -38 + abs(q - 1)), (0.1 * (q - 1), -1, 0.15), (4.4, 4.0, 3.4), (3.2, 1.4), (2.0, 0.9), ("mane", "maneD2", "mane")[q])
    legs(R, F, H, "sand", "sand", "sandD", 9.4, 9.6, lambda n, x, z: foot(R, n, x, z, 9.4, 4.4, "sand", "sandL", "horn"), lambda n, x, z, y: foot(R, n, x, z, 8.2, y, "sand", "sandL", "horn", cl=2.4))
    for s, sd in ((-1, "r"), (1, "l")):
        x, y, z = F["x"] * s, F["y"], F["z"]
        for j in range(3): R.cube(f"fa_{sd}", (x + 4.8 * s - 0.9, y + 2.4 - 5 * j, z - 6 + 0.6 * j), (1.8, 5.8, 12 - 1.2 * j), ("blk", "blkD", "blk")[j], rot=(0, 0, (14 - 6 * j) * s), pivot=(x + 4.8 * s, y + 5 - 5 * j, z)); R.cube(f"fa_{sd}", (x + 5.2 * s - 0.9, y + 1.8 - 5 * j, z - 6.4 + 0.6 * j), (1.8, 1.2, 12.8 - 1.2 * j), "gild", rot=(0, 0, (14 - 6 * j) * s), pivot=(x + 4.8 * s, y + 5 - 5 * j, z))
        yy = y - F["a"]; [R.cube(f"fb_{sd}", (x - 4.4 + 0.3 * j, yy - 4.6 - 3.8 * j, z - 5.2), (8.8 - 0.6 * j, 4.4, 4.0), ("blk", "blkD", "blk")[j], rot=(7, 0, 0), pivot=(x, yy, z - 4)) for j in range(3)]; BB.spire(R, f"fb_{sd}", (x, yy - 1, z - 4), (0, 0.7, -0.8), 5.6, 2.8, "blkL", 2, twin=False); b(f"p2_pad_{sd}", f"fa_{sd}", (x, y, z)); [BB.spire(R, f"p2_pad_{sd}", (x + 5.6 * s, y + 3 - 5 * j, z - 3 + 3 * j), (1.0 * s, 0.7, 0.35), 8.5 - 1.5 * j, 3.4, "blkL", 2, twin=False) for j in range(3)]
    R.tail([f"tail_{j}" for j in range(6)], "loin", (0, 32.6, 26), (0, -0.1, 1), (6.6, 6.6, 6.4, 6.2, 6.0, 5.6), (4.2, 2.8), (4.2, 2.8), "sand"); [R.curve("tail_5", (0, 28.6, 62), aim(0.7 * math.sin(k), 0.7 * math.cos(k), 1), 3, 4.6, 2.8, 0.7, (0, 0, 0), ("mane", "blkL")[i % 2]) for i, k in enumerate(np.arange(6) * math.pi / 3)]
    n = b("p2_nape", "neck", (0, 36, -16)); [R.curve(n, (9.6 * math.sin(k), 36 + 9.6 * math.cos(k), -16), aim(math.sin(k), math.cos(k), 0.55), 3, 5.4, 3.2, 0.9, (0, 0, 0), "manR") for k in np.arange(14) * math.pi / 7]; return R, ch

ALL = {"db_bamboo": (bear, Bear(), (3.0, 4.6), 1.36), "db_spare_lion": (lion, Lion(), (3.0, 4.6), 1.42)}
P2ONLY = {"db_bamboo": ("pole", "roar"), "db_spare_lion": ("roar",)}
from wardenmoves import MOVES, HOLD, WU                                                  # noqa: E402
def clips(key, chains, R, only=None): B = ALL[key][1]; return {n: f(B) if n == "changed" else B.done(f(B), R, chains) for n, f in MOVES[key].items() if only is None or n in only}
def mane(rp, bp, key):
    """rpg:mane: 1 while the plates are on him."""
    import json
    def edit(f, *p):
        q = os.path.join(*p); d = json.load(open(q, encoding="utf-8")); f(d); json.dump(d, open(q, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    edit(lambda d: d["render_controllers"][f"controller.render.rpg.{key}"]["part_visibility"].append({"pl_*": "query.property('rpg:mane') > 0"}), rp, "render_controllers", key + ".render_controllers.json"); edit(lambda d: d["minecraft:entity"]["description"]["properties"].update({"rpg:mane": {"type": "int", "range": [0, 1], "default": 1, "client_sync": True}}), bp, "entities", key + ".json")
def write(rp, bp):
    o = {}
    for key, (make, B, box, sc) in ALL.items():
        R, ch = make(); C = clips(key, ch, R); form = C.pop("changed"); o[key] = BB.write(rp, bp, key, R, C, HOLD, box, forms=form, scale=sc)
        if key == "db_spare_lion": mane(rp, bp, key)
    return o
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for key in sys.argv[2:] or ALL:
        make, B, box, sc = ALL[key]; R, ch = make(); png = f"{out}/{key}.png"; g = R.build("geometry.x", png, (15, 11))["minecraft:geometry"][0]; im = Image.open(png); print(key, len(R.bones), "bones", R.count, "cubes", round(R.used, 2)); C = clips(key, ch, R, ("idle", "changed"))
        def pic(p2, yaw, pitch=6, z=1.0, cy=None, cz=0, hide=()):
            p = C["idle"].pose(0); pos = p.pop("pos", {})
            if p2: q = C["changed"].pose(0); u = q.pop("pos", {}); p = {k: tuple(np.add(p.get(k, Z), q.get(k, Z))) for k in {*p, *q}}; pos = {k: tuple(np.add(pos.get(k, Z), u.get(k, Z))) for k in {*pos, *u}}
            P, U, L = G.quads(g, p, pos, [b for b in R.bones if b.startswith(("p1_" if p2 else "p2_",) + tuple(hide))]); h = {"db_bamboo": 46, "db_spare_lion": 36}[key]; return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(560, 520), scale=z * 230 / h, centre=(0, cy or h * 0.95, cz), ss=1)
        fz = {"db_bamboo": (33, -30), "db_spare_lion": (38, -26)}[key]; G.cells([pic(0, 35), pic(0, 90), pic(0, 8), pic(1, 35), pic(1, 90), pic(0, 200), pic(0, 20, 4, 2.4, *fz), pic(0, 35, hide=("pl_",)) if key == "db_spare_lion" else pic(1, 8)], 4).save(f"{out}/{key}_view.png")
