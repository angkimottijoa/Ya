"""How 가름 moves (tools/hound.py). Blows fall on the ticks of WU; arcania/add/bp/scripts/boss2_defs_09.js keeps the same. All of it in strings; the first bite says how long the string is: from his right, two; from his left, four."""
import math
import numpy as np
from taowumoves import P, gait, lashing
def lash(c, a, n=1):
    for j in range(7): c.wave(f"tail_{j}", (0.2 * a, a * (0.5 + 0.08 * j), 0), n, (0.3 + j * 0.05, j * 0.09, 0))
    return c
def idle(B): c = B.seq(2.4, (0, P(), "io"), loop=True); c.wave("body.p", (0, 0.6, 0), 1); c.wave("chest", (2.4, 0, 0), 1, 0.1); c.wave("neck", (3, 4, 0), 1, (0.2, 0.5, 0)); c.wave("head", (2, 4, 4), 1, (0.3, 0.6, 0.3)); c.wave("jaw", (5, 0, 0), 2, 0.2); [c.wave(f"ribs_{s}", (0, 0, 2.5 * q), 1, 0.1) for s, q in (("r", 1), ("l", -1))]; return lash(c, 8)
def walk(B): return lash(gait(B, 1.05, 7.0, 4.0, (0.25, 0.75, 0.0, 0.5), base=P(nk=(16, 0, 0), hd=(-6, 0, 0))), 9)
def prowl(B): return lash(gait(B, 0.56, 9.0, 4.6, (0.0, 0.5, 0.5, 0.0), base=P(bp=(0, -5.0, 0), nk=(20, 0, 0), hd=(-8, 0, 0), tl=(4, 0, 0)), bob=(1.2, 2)), 7)
def bite(B, H, s=1, last=False):
    """The head goes one way so that it can come the other. The last one hangs a moment."""
    a = P(by=(-6, -9 * s, 0), bp=(-1.4 * s, -4.4, 4.4), lo=(-6, 4 * s, 0), ch=(2, -14 * s, 0), nk=(-18, -28 * s, 0), hd=(8, -16 * s, 26 * s), jw=(14, 0, 0), tl=(10, 26 * s, 0), fr=(3, 0, 0), fl=(1, 0, 0), hr=(5, 0, 0), hl=(3, 0, 0)); wide = {**a, "jw": (52, 0, 0), "bp": (-1.4 * s, -5.6, 5.6), "nk": (-24, -30 * s, 0)}; b = P(by=(8, 8 * s, 0), bp=(1.2 * s, -5.6, -8.0), lo=(8, 0, 0), ch=(8, 12 * s, 0), nk=(14, 20 * s, 0), hd=(-14, 12 * s, -16 * s), jw=(2, 0, 0), tl=(-6, -26 * s, 0), fr=(9, 0, 0), fl=(12, 0, 0), hr=(-8, 0, 0), hl=(-11, 0, 0))
    if last: return B.seq(H + 1.1, (0, P()), (H * 0.4, a, "o"), (H - 0.14, wide), (H, b, "i"), (H + 0.10, {**b, "nk": (18, 4 * s, 0), "hd": (-14, 0, 22 * s)}), (H + 0.2, {**b, "nk": (12, 30 * s, 0), "hd": (-14, 10 * s, -24 * s)}), (H + 0.3, {**b, "nk": (18, 4 * s, 0), "hd": (-14, 0, 22 * s)}), (H + 0.45, b), (H + 1.1, P()))
    return B.seq(H + 0.75, (0, P()), (H * 0.6, a, "o"), (H - 0.05, wide), (H, b, "i"), (H + 0.2, b), (H + 0.75, P()))
def rake(B, H):
    """Up on the hind feet, and one forepaw after the other: H, and four ticks on."""
    up = P(by=(-34, 6, 0), bp=(0, 4.0, 5.0), lo=(-4, 0, 0), ch=(-6, 0, 0), nk=(8, 0, 0), hd=(18, 0, 0), jw=(34, 0, 0), tl=(-20, 0, 0), fr=(7, 26, 60), fl=(2, 18, 40), hr=(6, 0, 0), hl=(2, 0, 0)); one = {**up, "by": (-14, 14, 0), "bp": (0, 0, -1), "fr": (15, 2, 0), "fl": (6, 25, 60)}; two = P(by=(6, -12, 0), bp=(0, -6.4, -4), ch=(8, 0, 0), nk=(8, 0, 0), hd=(0, 0, 0), jw=(20, 0, 0), tl=(-10, 0, 0), fr=(9, 0, 0), fl=(15, 0, 0), hr=(-2, 0, 0), hl=(-6, 0, 0)); return B.seq(H + 1.2, (0, P()), (H * 0.7, up, "o"), (H - 0.06, {**up, "by": (-38, 8, 0)}), (H + 0.02, one, "i"), (H + 0.10, one), (H + 0.22, two, "i"), (H + 0.55, two), (H + 1.2, P()))
def pounce(B, H, far=1.0):
    """H is when he lands; and something of him goes on without him."""
    low = P(by=(-6, 0, 0), bp=(0, -11.0, 6.0), lo=(-8, 0, 0), ch=(10, 0, 0), nk=(16, 0, 0), hd=(-8, 0, 0), jw=(8, 0, 0), tl=(20, 0, 0), fr=(8, 0, 0), fl=(6, 0, 0), hr=(6, 0, 0), hl=(4, 0, 0)); wag = lambda s: {**low, "lo": (-8, 7 * s, 0), "tl": (24, 26 * s, 0)}; go = P(by=(-26, 0, 0), bp=(0, 6, -3), lo=(12, 0, 0), ch=(-8, 0, 0), nk=(4, 0, 0), hd=(4, 0, 0), jw=(46, 0, 0), tl=(-10, 0, 0), rb=10, fr=(17, 22, 40), fl=(14, 19, 40), hr=(-17, 4, 60), hl=(-19, 3, 60)); fall = P(by=(16, 0, 0), bp=(0, 4, -3), ch=(4, 0, 0), nk=(8, 0, 0), hd=(0, 0, 0), jw=(50, 0, 0), tl=(-40, 0, 0), fr=(15, 7, 20), fl=(12, 7, 20), hr=(-9, 14, 60), hl=(-11, 15, 60)); hit = P(by=(10, 0, 0), bp=(0, -12, -3), lo=(4, 0, 0), ch=(12, 0, 0), nk=(4, 0, 0), hd=(-4, 0, 0), jw=(6, 0, 0), tl=(-30, 0, 0), rb=16, fr=(8, 0, 0), fl=(6, 0, 0), hr=(6, 0, 0), hl=(4, 0, 0))
    return B.seq(H + 1.4, (0, P()), (H - 0.80, low, "o"), (H - 0.68, wag(1)), (H - 0.56, wag(-1)), (H - 0.45, {**low, "bp": (0, -12, 7)}), (H - 0.30, go, "o"), (H - 0.10, fall, "io"), (H, hit, "i"), (H + 0.30, hit), (H + 1.4, P()))
def kick(B, H):
    up = P(by=(8, 0, 0), bp=(0, -3.6, -2.6), ch=(10, 0, 0), nk=(4, 30, 0), hd=(0, 26, 0), tl=(-20, 0, 0), fr=(3, 0, 0), fl=(5, 0, 0), hr=(4, 5, 20), hl=(4, 5, 20)); out = P(by=(26, 0, 0), bp=(0, 1.0, -4.4), lo=(14, 0, 0), ch=(4, 0, 0), nk=(2, 34, 0), hd=(0, 26, 0), jw=(26, 0, 0), tl=(-30, 0, 0), fr=(2, 0, 0), fl=(4, 0, 0), hr=(-22, 14, 70), hl=(-20, 13, 70)); return B.seq(H + 0.8, (0, P()), (H * 0.6, up, "o"), (H, out, "i"), (H + 0.12, out), (H + 0.38, P(bp=(0, -6, 1)), "i"), (H + 0.8, P()))
def chew(B):
    """He has it. He lies down with it, his back to all of you, and there is nothing else in the world."""
    down = P(by=(0, 0, 0), bp=(0, -17.0, 2), lo=(-4, 0, 0), ch=(6, 0, 0), nk=(38, 0, 0), hd=(14, 0, 0), jw=(10, 0, 0), tl=(24, 0, 0), fr=(13, 0, 0), fl=(12, 0, 0), hr=(7, 0, 0), hl=(8, 0, 0)); ks = [(0, P()), (0.25, down, "io")]
    for i in range(6): s = 1 if i % 2 else -1; ks += [(0.42 + 0.34 * i, {**down, "jw": (26, 0, 0), "hd": (8, 8 * s, 22 * s), "tl": (26, 34 * s, 0)}, "io"), (0.56 + 0.34 * i, {**down, "jw": (3, 0, 0), "hd": (16, 6 * s, 14 * s), "tl": (26, -34 * s, 0)}, "i")]
    return B.seq(3.0, *ks, (2.55, down), (3.0, P()))
def reel(B):
    """Turned aside in the air. He comes down as so many bones, and has to think which is which."""
    back = P(by=(-24, 0, 14), bp=(0, 3, 8), ch=(-8, 0, 0), nk=(-24, 0, 10), hd=(-30, 0, 16), jw=(46, 0, 0), rb=24, fr=(5, 11, 40), fl=(2, 7, 30), hr=(-3, 0, 0), hl=(-6, 0, 0)); lie = lambda s: P(by=(2, 4 * s, 7 * s), bp=(1.2 * s, -15.0, 4), lo=(-10, 5 * s, 0), ch=(10, -5 * s, 0), nk=(30, 0, 12 * s), hd=(10, 0, 16 * s), jw=(24, 0, 0), tl=(2, 10 * s, 0), rb=14 + 4 * s, fr=(14, 0, 0), fl=(11, 0, 0), hr=(8, 0, 0), hl=(9, 0, 0)); return B.seq(4.0, (0, P()), (0.14, back, "oo"), (0.42, lie(1), "i"), *[(0.42 + 0.5 * i, lie(-1 if i % 2 else 1)) for i in range(1, 7)], (4.0, P()))
def death(B):
    k = P(by=(10, 0, 4), bp=(0, -15, -1), ch=(8, 0, 0), nk=(20, 0, 0), hd=(8, 0, 6), jw=(16, 0, 0), fr=(12, 0, 0), fl=(11, 0, 0), hr=(6, 0, 0), hl=(8, 0, 0)); side = P(by=(0, 0, 82), bp=(-9, -19, 0), lo=(0, 6, 0), ch=(4, 8, 0), nk=(14, 14, 0), hd=(6, 10, 4), jw=(30, 0, 0), tl=(6, 20, 0), rb=34, fr=(9, 2, 20), fl=(11, 9, 20), hr=(-5, 2, 20), hl=(-3, 8, 20)); return B.seq(3.4, (0, P()), (0.5, k, "i"), (1.2, {**k, "nk": (-18, 0, 0), "hd": (-24, 0, 0), "jw": (40, 0, 0)}, "io"), (1.9, k), (2.3, side, "i"), (2.42, {**side, "bp": (-9, -18, 0)}, "o"), (2.6, side, "i"), (3.4, side))
def howl(B):
    """Sat down, nose to where a moon would be."""
    sit = P(by=(-26, 0, 0), bp=(0, -7.0, 5), lo=(-10, 0, 0), ch=(-4, 0, 0), nk=(-34, 0, 0), hd=(-34, 0, 0), jw=(30, 0, 0), tl=(-14, 0, 0), rb=16, fr=(6, 0, 0), fl=(4, 0, 0), hr=(7, 0, 0), hl=(8, 0, 0)); c = B.seq(3.2, (0, P()), (0.4, P(bp=(0, -6, 2), nk=(26, 0, 0)), "io"), (0.85, sit, "o"), (2.5, {**sit, "nk": (-40, 0, 0)}), (3.2, P())); r = np.random.default_rng(8); c.key("jaw", (0, (0, 0, 0)), (0.85, (0, 0, 0)), *[(0.9 + 0.07 * i, tuple(r.uniform(-4, 4, 3) * [1, 0, 0.4]), "l") for i in range(22)], (2.5, (0, 0, 0)), (3.2, (0, 0, 0))); return c
def enrage(B):
    """Something in there has woken up. It wants out."""
    g = P(by=(6, 0, 0), bp=(0, -8, 2), ch=(16, 0, 0), nk=(34, 0, 0), hd=(26, 0, 0), jw=(6, 0, 0), tl=(24, 0, 0), fr=(7, 0, 0), fl=(5, 0, 0), hr=(-2, 0, 0), hl=(-4, 0, 0)); up = P(by=(-18, 0, 0), bp=(0, 1.0, 2), ch=(-10, 0, 0), nk=(-30, 0, 0), hd=(-26, 0, 0), jw=(50, 0, 0), tl=(-30, 0, 0), rb=20, fr=(6, 0, 0), fl=(3, 0, 0), hr=(-4, 0, 0), hl=(-7, 0, 0)); c = B.seq(3.4, (0, P()), (0.4, g, "io"), (0.62, {**g, "rb": 9}, "oo"), (0.76, g), (0.98, {**g, "rb": 13}, "oo"), (1.12, g), (1.30, {**g, "bp": (0, -10, 2)}), (1.45, up, "oo"), (2.5, {**up, "rb": 6}), (3.4, P())); r = np.random.default_rng(5); c.key("chest", (0, (0, 0, 0)), (0.5, (0, 0, 0)), *[(0.55 + 0.06 * i, tuple(r.uniform(-1, 1, 3) * (1 + 0.25 * i)), "l") for i in range(14)], (1.5, (0, 0, 0)), (3.4, (0, 0, 0))); return c
def changed(B):
    from bosskit import Clip
    c = Clip(2.0, True); [c.key(f"ribs_{s}", (0, (0, 0, 27 * q))).wave(f"ribs_{s}", (0, 0, 4 * q), 1) for s, q in (("r", 1), ("l", -1))]; return c
HOLD = {"death", "enrage", "reel", "chew"}
WU = {"db_spare_bonehound": {"bite1": 11, "bite2": 8, "bite3": 16, "rake": 15, "pounce": 24, "kick": 8}}
_t = {n: t / 20 for n, t in WU["db_spare_bonehound"].items()}
MOVES = {
    "db_spare_bonehound": {"idle": idle, "walk": walk, "glide": prowl, "bite1": lambda B: bite(B, _t["bite1"]), "bite2": lambda B: bite(B, _t["bite2"], -1), "bite3": lambda B: bite(B, _t["bite3"], 1, True), "rake": lambda B: rake(B, _t["rake"]), "pounce": lambda B: pounce(B, _t["pounce"]), "kick": lambda B: kick(B, _t["kick"]), "chew": chew, "reel": reel, "death": death, "howl": howl, "enrage": enrage, "changed": changed}}
