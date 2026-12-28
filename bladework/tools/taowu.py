"""강타 — taowu 도올 (docs/arcania/boss_redesign.md): the beast that does not turn aside. Boar's tusks, a great cat's feet, hair to the ground, a tail as long as itself; round its neck what is left of the last collar, in its back what is left of the last hunt.
At 60% the hair stands up. At 30% the hide splits, and it is alight underneath.
        To do: it charges, and if you step out of the way it comes again, sooner. Stand, and turn the tusks: that is the only thing that stops it.

One skeleton on four legs; feet stay where they are put (Beast.legs); motion told in whole poses, as in tools/bigbody.py:
  by bp body, its place    lo loin    ch chest    nk neck    hd head    jw jaw    tl tail    mn how far the mane is up (0..1)    fr fl hr hl foot: (ahead, lift, tilt)

    python3 tools/taowu.py out_dir"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB
from bosskit import A, Rig, Clip
from bigbody import blob, round_
from heavies import PAL
from rig import flip, _rot
Z = (0, 0, 0)
LOINS, SHOULDERS, HIPS = (0, 25, 6), (0, 28, -4), {"r": -7.0, "l": 7.0}
F = dict(x=8.6, y=25.0, z=-11.0, a=11.0, b=9.6, foot=4.4); H = dict(x=7.0, y=24.0, z=15.0, a=11.0, b=9.4, can=8.6, foot=3.0)      # (shoulder and hip, and the lengths below them)

def beast():
    R = Rig("taowu", 1024, PAL, 2); r = np.random.default_rng(71); b = R.bone; ch = []
    b("root", None, Z); b("body", "root", (0, 26, 3)); b("loin", "body", LOINS); b("chest", "body", SHOULDERS); b("neck", "chest", (0, 31, -15)); b("head", "neck", (0, 29, -23)); b("jaw", "head", (0, 25, -25)); aim = lambda *v: tuple(K.TT._aim(A(*v)))
    # shoulders like a hill, and not much behind them
    blob(R, "chest", (0, 28, -7), (24, 22, 21), "boar"); blob(R, "chest", (0, 38, -6), (17, 10, 17), "boarD"); blob(R, "chest", (0, 20.5, -8), (16, 8, 15), "boarD"); [blob(R, "chest", (9.4 * s, 29, -9), (9, 15, 13), "boar", rot=(0, 0, -6 * s)) for s in (-1, 1)]; blob(R, "body", (0, 26.5, 4), (20, 17, 15), "boar"); blob(R, "loin", (0, 26, 13), (19, 15.5, 16), "boar"); blob(R, "loin", (0, 20, 9), (13, 6, 16), "boarD"); [blob(R, "loin", (6.6 * s, 25.6, 15.4), (8.6, 13, 11), "boar") for s in (-1, 1)]; blob(R, "neck", (0, 30.4, -18), (18, 17, 12), "boarD")
    # its own bones come through the hide: plates over the shoulder, a comb down the back
    for s in (-1, 1):
        for q in range(3): blob(R, "chest", ((10.6 + 1.3 * q) * s, 38.4 - 5.2 * q, -7.5 + 0.8 * q), (4.4, 6.4, 13 - 2 * q), "bonec", rot=(0, 0, (-34 + 10 * q) * s)); R.curve("chest", ((12.0 + 1.2 * q) * s, 38.6 - 5.0 * q, -9 + 1.5 * q), aim(1.0 * s, 0.55, 0.35), 4, 3.4 - 0.5 * q, 3.0, 0.8, (0, 0, 14 * s), "horn")
        for q in range(2): blob(R, "loin", (9.6 * s, 31 - 5.4 * q, 13 + q), (3.6, 6, 12 - 2 * q), "bonec", rot=(0, 0, (-24 + 12 * q) * s))
    for i, (par, y, z, h) in enumerate((("chest", 43.0, -8, 7.5), ("chest", 42.4, -3, 8.5), ("chest", 40.0, 2, 7.5), ("loin", 34.0, 8, 6), ("loin", 33.6, 13, 5.4), ("loin", 32.2, 18, 4.4))): R.curve(par, (0, y - 1.5, z), aim(0, 1, 0.75), 3, h / 2.5, 3.6, 0.9, (12, 0, 0), "horn")
    # the head: a wedge, and over it a mask that grew there
    blob(R, "head", (0, 29.6, -26.5), (15, 13, 12), "boar"); blob(R, "head", (0, 27.6, -34), (10.4, 9.4, 11), "boar", rot=(6, 0, 0)); blob(R, "head", (0, 27.0, -41), (9.6, 7.6, 3.6), "snout"); [R.cube("head", (2.5 * s - 0.9, 25.8, -43.1), (1.8, 1.6, 0.6), "dark", rot=(0, 0, 18 * s), pivot=(2.5 * s, 26.6, -43)) for s in (-1, 1)]
    R.cube("head", (-3.0, 32.4, -41.4), (6.0, 2.0, 12), "bonec", rot=(11, 0, 0), pivot=(0, 33, -30)); R.cube("head", (-1.0, 34.2, -40.4), (2.0, 1.2, 17), "tusk", rot=(11, 0, 0), pivot=(0, 33, -30)); blob(R, "head", (0, 35.8, -27.6), (13.6, 3.6, 8.4), "bonec", rot=(6, 0, 0)); R.cube("head", (-1.7, 35.6, -33.4), (3.4, 3.4, 1.4), "eyeo", rot=(0, 0, 45), pivot=(0, 37.3, -33)); [R.cube("head", (4.2 * s - 0.5, 29.4, -40), (1.0, 4.2, 11), "bonec", rot=(6, 9 * s, 12 * s), pivot=(4.2 * s, 31, -33)) for s in (-1, 1)]
    for s in (-1, 1):
        R.cube("head", (6.2 * s - 1.9, 30.8, -32.0), (3.8, 2.8, 3.4), "dark", rot=(0, 22 * s, -14 * s), pivot=(6 * s, 32, -30)); R.cube("head", (6.7 * s - 1.2, 31.4, -32.7), (2.4, 1.3, 2.4), "eyeo", rot=(0, 22 * s, -14 * s), pivot=(6 * s, 32, -30)); blob(R, "head", (5.6 * s, 34.6, -31.0), (7.2, 3.0, 6), "bonec", rot=(18, 0, -20 * s)); n = f"ear{(s + 1) // 2}"; ch.append([f"{n}_{j}" for j in range(3)]); R.tail(ch[-1], "head", (7.4 * s, 34.0, -22.6), (1.0 * s, 0.2, 0.8), (3.4, 3.2, 3.0), (4.6, 1.6), (1.6, 0.8), "boarD")
        R.curve("head", (5.0 * s, 37.0, -26.4), aim(0.75 * s, 0.55, 0.62), 6, 3.8, 4.4, 1.0, (9, 0, -13 * s), "horn"); R.curve("head", (2.2 * s, 37.6, -28.4), aim(0.22 * s, 0.85, 0.5), 4, 3.0, 2.6, 0.8, (10, 0, 4 * s), "horn")                 # (four horns: two back and round, two up)
        R.curve("head", (4.6 * s, 25.6, -37.6), aim(0.9 * s, 0.10, -0.55), 5, 3.5, 2.8, 0.8, (-15, 0, 19 * s), "tusk"); R.curve("head", (6.8 * s, 27.0, -31.6), aim(1.0 * s, -0.1, -0.35), 4, 3.0, 2.4, 0.8, (-14, 0, 20 * s), "tusk")
    blob(R, "jaw", (0, 23.4, -32), (9.4, 5, 13), "boarD"); R.cube("jaw", (-3.8, 25.2, -38), (7.6, 0.8, 11), "dark"); [R.cube("jaw", (x - 0.6, 25.4, z), (1.2, 1.8, 1.2), "tusk") for x in (-3.0, 3.0) for z in (-34.5, -31.5, -28.5)]; R.cube("jaw", (-1.4, 25.7, -36), (2.8, 0.8, 8), "red"); blob(R, "jaw", (0, 21.6, -33), (6, 2.6, 9), "bonec")
    for s in (-1, 1): R.curve("jaw", (4.2 * s, 24.0, -36.6), aim(1.0 * s, 0.05, -0.8), 8, 4.6, 5.0, 1.0, (-18, 0, 19 * s), "tusk"); [round_(R, "jaw", (6.4 * s + 2.6 * q * s, 24.2 + 0.2 * q, -39.0 - 1.4 * q), 3.0, 1.3, k, "x") for q, k in ((0, "gold"), (1, "gold"))]
    # four chains were not enough: the collar, and what it dragged out of the ground when it left
    round_(R, "neck", (0, 29.6, -17.5), 10.6, 3.6, "brass", "z", 3); [R.cube("neck", (9.8 * math.sin(a) - 1.2, 29.6 + 9.8 * math.cos(a) - 1.2, -20.2), (2.4, 2.4, 1.4), "gold", rot=(0, 0, math.degrees(-a)), pivot=(9.8 * math.sin(a), 29.6 + 9.8 * math.cos(a), -19.5)) for a in np.arange(8) * math.pi / 4]
    for i, (par, x, y, z, m) in enumerate((("neck", -8.0, 22.4, -18, 4), ("neck", 8.0, 22.4, -18, 5), ("loin", -9.4, 24, 10, 4), ("loin", 9.4, 24, 10, 3))): ch.append([f"link{i}_{j}" for j in range(m)]); R.tail(ch[-1], par, (x, y, z), (0.25 * np.sign(x), -1, 0.25), (3.2,) * m, (2.0, 2.0), (1.4, 1.4), "iron")
    [round_(R, "body", (0, 26.5, z), 11.2, 2.0, "brass", "z", 3) for z in (1.6,)]
    for i, (x, y, z, a, k, par) in enumerate(((5, 41, -2, 34, "bark", "chest"), (-6, 40, 1, 52, "bark", "chest"), (3, 32, 13, 64, "barkL", "loin"), (-4, 32, 9, 48, "bark", "loin"), (8, 38, -10, 22, "barkL", "chest"))): q = f"shaft{i}"; b(q, par, (x, y, z), (-a, 0, -x * 3)); round_(R, q, (x, y + 8, z), 0.9, 20, k); [R.cube(q, (x - 1.6 * (1 - f), y + 14.6, z - 1.6 * f), (3.2 * (1 - f) + 0.4 * f, 4, 3.2 * f + 0.4 * (1 - f)), "cloth") for f in (0, 1)] if i % 2 else (ch.append([f"flag{i}_{j}" for j in range(3)]), R.tail(ch[-1], q, (x, y + 17, z), (0, -0.25, 1), (4.4, 4.2, 4.0), (6.4, 5.0), (0.7, 0.5), "clothD"))
    # hair to the ground, in three layers: dark under, red over, gold where the sun has had it
    def lock(n, par, p, d, L, w, k, cnt=4, thick=1.5):
        ch.append([f"{n}_{j}" for j in range(cnt)]); R.tail(ch[-1], par, p, d, tuple(L * q for q in np.linspace(1.12, 0.88, cnt) / cnt), (w, w * 0.45), (thick, 0.7), k); t = R.bones[ch[-1][-1]]["cubes"][-1]; t["kind"] = {"maneD": "mane", "mane": "maneL", "maneL": "maneG"}.get(k, k) if "kind" in t else k
    i = 0
    for z, par, top, half in ((-19, "neck", 38.0, 6.4), (-13, "chest", 41.0, 8.2), (-6, "chest", 42.4, 8.0), (1, "chest", 40.0, 8.0), (7, "loin", 34.0, 7.4)):
        for s in (-1, 1):
            for q in range(3): x = half * s * (0.42 + 0.44 * q); lock(f"{'p1_' if q < 2 else ''}hair{i}", par, (x, top - 2.6 * q ** 1.4, z + r.uniform(-1, 1)), (0.62 * s, -0.55 - 0.3 * q, 0.42), (16, 21, 20)[q] * (1 if par != "loin" else 0.7) + r.uniform(0, 3), 6.6, ("maneL", "mane", "maneD")[q]); i += 1
    for s in (-1, 1): lock(f"beard{(s + 1) // 2}", "jaw", (3.2 * s, 21.0, -30), (0.1 * s, -0.62, 0.8), 7, 5, "mane", 3); lock(f"cheek{(s + 1) // 2}", "head", (7.4 * s, 28, -24), (0.8 * s, -0.7, 0.5), 13, 6, "mane", 3)
    for s in (-1, 1):
        for f, z in (("f", F["z"] + 1), ("h", H["z"] + 1)): x = (F if f == "f" else H)["x"] * s; par_ = ("fb_" if f == "f" else "hb_") + ("r" if s < 0 else "l"); R._later = getattr(R, "_later", []) + [(f"cuff{f}{(s + 1) // 2}", par_, (x + 2.6 * s, 13.5 if f == "f" else 11.5, z + 2.4), (0.8 * s, -0.12, 0.8) if f == "f" else (0.45 * s, -0.5, 0.9))]
    # the same hair, when it has had enough: a hedge of spines from brow to rump, gold at the tips, stood up by the bone 'crest'
    b("p2_crest", "chest", (0, 38, -6)); b("p2_crestn", "neck", (0, 36, -18)); b("p2_crestl", "loin", (0, 32, 12))
    for z, par, top, n, L in ((-23, "p2_crestn", 34.6, 4, 17), (-19, "p2_crestn", 36.5, 5, 22), (-14, "p2_crest", 39.5, 6, 27), (-9, "p2_crest", 41.6, 7, 31), (-3, "p2_crest", 41.5, 7, 30), (3, "p2_crest", 38.0, 6, 26), (9, "p2_crestl", 32.6, 6, 22), (15, "p2_crestl", 31.6, 5, 17)):
        for q in range(n):
            a = math.radians((q - (n - 1) / 2) * 25 + r.uniform(-5, 5)); x = 7.2 * math.sin(a); L_ = L * r.uniform(0.82, 1.18); d = A(math.sin(a) * 1.05, math.cos(a), 0.62); d = d / np.linalg.norm(d); p = A(x, top - 6.0 * (1 - math.cos(a)) - 2, z + r.uniform(-1, 1)); R.curve(par, tuple(p), aim(*d), 3, L_ / 2.64, 3.8, 1.6, (5, 0, 0), ("mane", "maneD", "mane")[(q + int(z)) % 3]); R.curve(par, tuple(p + d * L_ * 0.80), aim(*(d + A(0, -0.10, 0.12))), 2, L_ * 0.20, 1.7, 0.5, (6, 0, 0), "maneG")
    # and what has been under the hide all along, at the last: it splits, and is lit
    T = b("p3_chest", "chest", SHOULDERS); T2 = b("p3_loin", "loin", LOINS); T3 = b("p3_head", "head", (0, 29, -23)); T4 = b("p3_jaw", "jaw", (0, 25, -25))
    for s in (-1, 1):
        for x, y, z, w, h, a in ((13.4, 26, -12, 1.4, 13, 24), (13.8, 23, -5, 1.4, 11, -18), (12.6, 33, -3, 1.4, 9, 40)): R.cube(T, (x * s - w / 2, y - h / 2, z - 0.8), (w, h, 1.6), "scar", rot=(a, 0, 0), pivot=(x * s, y, z))
        for x, y, z, w, h, a in ((10.9, 27, 9, 1.4, 12, 28), (11.4, 24, 17, 1.4, 11, -24)): R.cube(T2, (x * s - w / 2, y - h / 2, z - 0.8), (w, h, 1.6), "scar", rot=(a, 0, 0), pivot=(x * s, y, z))
        R.cube(T3, (7.0 * s - 0.6, 27.0, -31.6), (1.2, 4.6, 1.2), "scar", rot=(20, 0, 0), pivot=(7 * s, 30, -31)); q = A(8.4 * s, 25.4, -42.8)
        R.curve(T4, (4.2 * s, 24.0, -36.6), aim(1.0 * s, 0.05, -0.8), 9, 5.4, 6.0, 1.0, (-16, 0, 17 * s), "tusk"); R.curve(T3, (4.4 * s, 38.0, -27), aim(0.95 * s, 0.75, 0.1), 7, 4.6, 4.8, 1.0, (4, 0, -15 * s), "horn"); R.curve(T3, (4.4 * s, 38.0, -26.4), aim(0.95 * s, 0.75, 0.1), 7, 4.6, 2.2, 0.6, (4, 0, -15 * s), "scar")
        for q in range(3): R.curve(T, (11.4 * s, 38 - 4 * q, -8 + 3 * q), aim(1.0 * s, 0.75 - 0.3 * q, 0.5), 5, 5.0, 4.0, 0.9, (6, 0, 13 * s), "horn")
    R.cube(T, (-0.9, 41.6, -13), (1.8, 2.0, 17), "scar"); R.cube(T2, (-0.8, 33.2, 6), (1.6, 1.6, 14), "scar")
    # legs: a cat's, too big for it
    for sd, s in (("r", -1), ("l", 1)):
        x, y, z = F["x"] * s, F["y"], F["z"]; b(f"fa_{sd}", "chest", (x, y, z)); b(f"fb_{sd}", f"fa_{sd}", (x, y - F["a"], z)); b(f"fc_{sd}", f"fb_{sd}", (x, y - F["a"] - F["b"], z)); blob(R, f"fa_{sd}", (x + s, y - 3, z + 0.5), (9, 14, 11), "boar"); blob(R, f"fa_{sd}", (x, y - 9.4, z), (7.4, 7, 8.4), "boar"); blob(R, f"fb_{sd}", (x, y - 15.4, z), (6.8, 11.6, 7.4), "boarD"); foot(R, f"fc_{sd}", x, z, 8.6, s)
        x, y, z = H["x"] * s, H["y"], H["z"]; b(f"ha_{sd}", "loin", (x, y, z)); b(f"hb_{sd}", f"ha_{sd}", (x, y - H["a"], z)); b(f"hc_{sd}", f"hb_{sd}", (x, y - H["a"] - H["b"], z)); b(f"hd_{sd}", f"hc_{sd}", (x, y - H["a"] - H["b"] - H["can"], z)); blob(R, f"ha_{sd}", (x + 0.8 * s, y - 4.4, z), (9.6, 15, 12.4), "boar"); blob(R, f"hb_{sd}", (x, y - H["a"] - 4, z), (6.8, 11, 7.6), "boar"); yy = y - H["a"] - H["b"]; blob(R, f"hc_{sd}", (x, yy - 4, z), (5.4, 11, 5.6), "boarD"); foot(R, f"hd_{sd}", x, z, 7.6, s, yy - H["can"])
    for n, par, p, d in R._later: lock(n, par, p, d, 7, 5, "mane", 3)
    ch.append([f"tail_{j}" for j in range(9)]); R.tail(ch[-1], "loin", (0, 28.5, 20), (0, -0.25, 1), (5.4, 5.4, 5.2, 5.2, 5, 5, 4.8, 4.6, 4.4), (4.6, 2.4), (4.4, 2.2), "boarD"); [lock(f"tuft{q}", "tail_8", (1.4 * (q - 2), 17, 63), (0.35 * (q - 2), -0.35 + 0.2 * (q % 2), 1), 16, 5.0, ("maneD", "mane", "maneL")[q % 3], 4) for q in range(5)]; [R.curve(f"tail_{j}", (0, 28.2 - 1.2 * j, 23 + 4.9 * j), aim(0, 1, 0.6), 2, 2.4 - 0.12 * j, 2.6, 0.8, (8, 0, 0), "horn") for j in range(8)]
    return R, [c for c in ch if c[0] != "tail_0"]
def foot(R, b, x, z, w, s, y=4.4):
    blob(R, b, (x, y - 2.4, z - 1.6), (w, 4.6, w * 1.25), "boarD"); [R.cube(b, (x + (q - 1) * w * 0.33 - w * 0.15, y - 4.4, z - w * 0.78 - 1.4), (w * 0.30, 3.0, 3.6), "boar") for q in range(3)]; [R.cube(b, (x + (q - 1) * w * 0.33 - w * 0.09, y - 4.4, z - w * 0.78 - 3.6), (w * 0.18, 1.6, 2.6), "tusk", rot=(14, 0, 0), pivot=(x, y - 3.4, z - w * 0.78 - 1.4)) for q in range(3)]

class Beast:
    F, H, tails, crest = F, H, 9, True                                      # (another beast: other lengths, another tail - tools/hound.py)
    st = dict(by=Z, bp=(0, -2.2, 0), lo=(-3, 0, 0), ch=(7, 0, 0), nk=(7, 0, 0), hd=(5, 0, 0), jw=(4, 0, 0), tl=(-2, 0, 0), mn=0.0, fr=(1, 0, 0), fl=(-2, 0, 0), hr=(-2, 0, 0), hl=(2, 0, 0))
    def seq(s, L, *ks, loop=False):
        c = Clip(L, loop); full = [(t, {**s.st, **p}, *(e or ["io"])) for t, p, *e in ks]
        for q, bone, d in (("by", "body", 0), ("bp", "body.p", 0), ("lo", "loin", 0.02), ("ch", "chest", 0), ("nk", "neck", 0.02), ("hd", "head", 0.035), ("jw", "jaw", 0.03)): c.key(bone, *[(t, p[q], e) for t, p, e in full], late=d)
        up = lambda b, a: c.key(b, *[(t, (a * (1 - p["mn"]), 0, 0), e) for t, p, e in full]); s.crest and (up("p2_crest", 34), up("p2_crestn", 30), up("p2_crestl", 38))
        for j in range(s.tails): c.key(f"tail_{j}", *[(t, tuple(A(*p["tl"]) * (1.0 if j == 0 else 0.16) * [-1, 1, 1]), e) for t, p, e in full], late=0.05 * j)
        for f in ("fr", "fl", "hr", "hl"): c.key("_" + f, *[(t, p[f], e) for t, p, e in full])
        return c
    def legs(s, c, R):
        """Every foot where it was put; the rest of the leg follows from that."""
        keep = {n: R.bones[n] for n in ("root", "body", "loin", "chest")}; full = R.bones; n = len(c.T); feet = {k: c.C.pop("_" + k) for k in ("fr", "fl", "hr", "hl")}; out = {}
        for i in range(n):
            p = c.pose(c.T[i]) if not c.loop else c.pose(c.T[i] % c.L if i < n - 1 else c.L - 1e-6); R.bones = keep; M = R.fk({k: v for k, v in p.items() if k in keep or k == "pos"}); R.bones = full
            for k, g in feet.items():
                front = k[0] == "f"; q = s.F if front else s.H; sd = k[1]; x = q["x"] * (-1 if sd == "r" else 1); W = M["chest" if front else "loin"]; ank = q["foot"]; ahead, lift, tilt = g[i]; goal = A(x, ank + lift, q["z"] - ahead)
                if front: aim = goal
                else: lean = math.radians(34 + 0.35 * tilt); aim = goal + A(0, q["can"] * math.cos(lean), q["can"] * math.sin(lean))
                loc = np.linalg.inv(W) @ np.append(flip(aim), 1); hip = flip(A(x, q["y"], q["z"])); v = loc[:3] - hip; d = np.clip(np.linalg.norm(v), abs(q["a"] - q["b"]) + 0.6, q["a"] + q["b"] - 0.03); side = math.degrees(math.atan2(v[0], -v[1])); rad = math.hypot(v[0], v[1]) * (1 if v[1] < 0 else -1); th = math.degrees(math.atan2(v[2], rad)); al = math.degrees(math.acos(np.clip((q["a"] ** 2 + d ** 2 - q["b"] ** 2) / (2 * q["a"] * d), -1, 1))); kn = 180 - math.degrees(math.acos(np.clip((q["a"] ** 2 + q["b"] ** 2 - d ** 2) / (2 * q["a"] * q["b"]), -1, 1)))
                # (the elbow points back, the knee ahead)
                u, f = (th + al, -kn) if front else (th - al, kn); par = -math.degrees(math.atan2(W[2, 1], W[1, 1])); par = math.degrees(math.asin(np.clip(-W[2, 1], -1, 1))); nm = ("fa", "fb", "fc") if front else ("ha", "hb", "hc", "hd"); a = [(u, 0, side), (f, 0, 0)]
                if front: a.append((-(u + f) - par + tilt, 0, -side))
                else: h3 = -math.degrees(lean) - (u + f) - par; a += [(h3, 0, 0), (math.degrees(lean) + tilt * 0.6, 0, -side)]
                for b_, v_ in zip(nm, a): out.setdefault(f"{b_}_{sd}", np.zeros((n, 3)))[i] = v_
        c.C.update(out); c._feet = feet; return c
    def clear(s, c, R):
        """Neither the tusks nor the tail go into the ground: the neck gives, the tail bends."""
        def part(names):
            keep = set()
            for n in names:
                while n: keep.add(n); n = R.bones[n]["parent"]
            return {n: b for n, b in R.bones.items() if n in keep}
        full = R.bones; pts = lambda n: np.array([flip(A(*u["o"]) + A(*u["s"]) * [i, j, k]) for u in full[n]["cubes"] for i in (0, 1) for j in (0, 1) for k in (0, 1)]); tail = [f"tail_{j}" for j in range(s.tails)]
        for j_, names, step, most, floor in (("neck", ["head", "jaw"], -4, 72, 0.8), ("tail_0", tail, 4, 80, 0.6)):
            bones = part(names); Q = {}
            for n in names:                                                                         # (each cube as it is drawn, turned about its own pivot)
                v = []
                for u in full[n]["cubes"]:
                    P = np.array([A(*u["o"]) + A(*u["s"]) * [i, j, k] for i in (0, 1) for j in (0, 1) for k in (0, 1)]); P = np.array([flip(x) for x in P])
                    if u.get("rot") is not None and u.get("pivot") is not None and not u.get("chain"): o = flip(A(*u["pivot"])); P = o + (P - o) @ _rot(*u["rot"]).T
                    elif u.get("chain"): P = P[:1]
                    v.append(P)
                Q[n] = np.concatenate([np.concatenate(v), np.ones((len(np.concatenate(v)), 1))], 1)
            if j_ == "neck":                                                                       # (the tusks are chains of cubes: take where they really are)
                import geoview as G, tempfile
                if not hasattr(s, "_tusk"):
                    with tempfile.TemporaryDirectory() as t: g = R.build("geometry.x", t + "/x.png")["minecraft:geometry"][0]
                    s._tusk = {n: np.concatenate([(lambda X: np.concatenate([X, np.ones((len(X), 1))], 1))(G.quads(g, {}, {}, [b for b in full if b != n])[0].reshape(-1, 3)[::3] * [1, 1, 1])]) for n in names}
                Q = s._tusk
            add = np.zeros(len(c.T))
            for i in range(len(c.T)):
                p = c.pose(c.T[i]) if not c.loop else c.pose(min(c.T[i], c.L - 1e-6)); p = {k: v for k, v in p.items() if k in bones or k == "pos"}; a = 0
                while abs(a) < most:
                    R.bones = bones; M = R.fk({**p, j_: tuple(A(*p[j_]) + [a, 0, 0])}); R.bones = full; low = min((M[n] @ Q[n].T)[1].min() for n in names)
                    if low >= floor: break
                    a += step
                add[i] = a
            k = np.ones(5) / 5; add = np.convolve(np.pad(add, 2, "edge" if not c.loop else "wrap"), k, "valid"); c.C[j_] = c.C[j_].copy(); c.C[j_][:, 0] += add
        return c
    def done(s, c, R, chains): s.legs(c, R); s.clear(c, R); return c.sway(R, chains)

from taowumoves import MOVES, HOLD, WU                                  # noqa: E402
SCALE = 2.1
ALL = {"taowu": (beast, Beast(), (4.0, 5.0), SCALE)}
def clips(key, chains, R, only=None): B = ALL[key][1]; return {n: (B.done(f(B), R, chains) if n != "changed" else f(B)) for n, f in MOVES[key].items() if only is None or n in only}
def write(rp, bp): R, ch = beast(); C = clips("taowu", ch, R); form = C.pop("changed"); return {"taowu": BB.write(rp, bp, "taowu", R, C, HOLD, ALL["taowu"][2], forms=form, scale=SCALE, third=1.0)}
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); R, ch = beast(); png = f"{out}/taowu.png"; g = R.build("geometry.x", png, (15, 11))["minecraft:geometry"][0]; im = Image.open(png); print(len(R.bones), "bones", R.count, "cubes", round(R.used, 2)); C = clips("taowu", ch, R, ("idle",))
    def pic(f, yaw, pitch=8): p = C["idle"].pose(1.0); pos = p.pop("pos", {}); P, U, L = G.quads(g, p, pos, [b for b in R.bones if b.startswith((("p2_", "p3_"), ("p1_", "p3_"), ("p1_",))[f])]); return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(660, 560), scale=6.4, centre=(0, 28, 0), ss=1)
    G.cells([pic(f, y, q) for f in (0, 1, 2) for y, q in ((35, 8), (90, 4), (8, 4))], 3).save(f"{out}/taowu_view.png")
