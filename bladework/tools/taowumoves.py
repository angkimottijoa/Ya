"""How 도올 moves (tools/taowu.py). Blows fall on the ticks of WU; arcania/add/bp/scripts/boss2_defs_08.js keeps the same."""
import math
import numpy as np
def P(**k): return k
def gait(B, L, S, h, phases, loop=True, base={}, bob=(0.8, 2), pitch=(2, 1, 0), roll=3):
    """phases: fr fl hr hl, when each comes down."""
    n = 16; ks = []
    for i in range(n + 1):
        q = dict(base)
        for f, o in zip(("fr", "fl", "hr", "hl"), phases): u = (i / n - o) % 1.0; st = 0.55; q[f] = (S * (1 - 2 * u / st), 0, 0) if u < st else (S * (-1 + 2 * (u - st) / (1 - st)), h * math.sin(math.pi * (u - st) / (1 - st)), 26 * math.sin(math.pi * (u - st) / (1 - st)))
        ks.append((L * i / n, q, "l"))
    c = B.seq(L, *ks, loop=loop); c.wave("body.p", (0, bob[0], 0), bob[1], 0.05); c.wave("body", (pitch[0], 0, roll), pitch[1], (pitch[2], 0, 0.1)); c.wave("chest", (0, roll, 0), 1, 0.2); c.wave("loin", (0, -roll, 0), 1, 0.2); c.wave("neck", (2.4, 0, 0), bob[1], 0.2); c.wave("head", (2.4, 0, -roll), bob[1], 0.3); return c
def lashing(c, a=10, n=1):
    for j in range(9): c.wave(f"tail_{j}", (0.25 * a, a * (0.5 + 0.08 * j), 0), n, (0.3 + j * 0.05, j * 0.09, 0))
    return c
def idle(B): c = B.seq(3.6, (0, P(), "io"), loop=True); c.wave("body.p", (0, 0.5, 0), 1); c.wave("chest", (2.0, 0, 0), 1, 0.1); c.wave("neck", (2.4, 3, 0), 1, (0.2, 0.5, 0)); c.wave("head", (2.0, 3, 2), 1, (0.3, 0.6, 0.3)); c.wave("jaw", (4, 0, 0), 2, 0.2); return lashing(c, 9)
def walk(B): return lashing(gait(B, 1.5, 6.5, 3.4, (0.25, 0.75, 0.0, 0.5)), 9)
def trot(B): return lashing(gait(B, 0.7, 8.0, 4.0, (0.0, 0.5, 0.5, 0.0), bob=(1.4, 2)), 10)
def hook(B, H, s=1):
    """The head goes down on the one side and comes up on the other."""
    low = P(by=(4, -10 * s, 0), bp=(-1.6 * s, -5.0, 2.4), ch=(12, -14 * s, 0), nk=(20, -26 * s, 0), hd=(14, -26 * s, 20 * s), jw=(10, 0, 0), tl=(-10, 24 * s, 0), fr=(4, 0, 0), fl=(4, 0, 0), hr=(-4, 0, 0), hl=(-4, 0, 0)); up = P(by=(-6, 12 * s, 0), bp=(1.4 * s, -1.4, -5.0), ch=(-4, 14 * s, 0), nk=(-22, 24 * s, 0), hd=(-20, 26 * s, -26 * s), jw=(18, 0, 0), tl=(-24, -24 * s, 0), fr=(6, 0, 0), fl=(5, 0, 0), hr=(-7, 0, 0), hl=(-3, 0, 0)); return B.seq(H + 0.85, (0, P()), (H * 0.62, low, "o"), (H - 0.05, {**low, "bp": (-1.6 * s, -5.8, 3.0)}), (H + 0.07, up, "i"), (H + 0.32, up), (H + 0.85, P()))
def toss(B, H):
    """Nose along the ground till it is under you, and then the whole neck."""
    low = P(by=(9, 0, 0), bp=(0, -7.6, 3.6), lo=(-10, 0, 0), ch=(14, 0, 0), nk=(26, 0, 0), hd=(2, 0, 0), jw=(6, 0, 0), tl=(16, 0, 0), fr=(7, 0, 0), fl=(5, 0, 0), hr=(-3, 0, 0), hl=(-6, 0, 0)); up = P(by=(-20, 0, 0), bp=(0, 1.4, -5.4), lo=(8, 0, 0), ch=(-14, 0, 0), nk=(-34, 0, 0), hd=(-34, 0, 0), jw=(30, 0, 0), tl=(-40, 0, 0), fr=(6, 6, 30), fl=(4, 5, 30), hr=(-4, 0, 0), hl=(-7, 0, 0)); on = P(bp=(0, -5.4, -4), ch=(14, 0, 0), nk=(14, 0, 0), hd=(4, 0, 0), jw=(14, 0, 0), fr=(8, 0, 0), fl=(6, 0, 0)); return B.seq(H + 1.5, (0, P()), (H * 0.6, low, "o"), (H - 0.08, {**low, "bp": (0, -8.4, 5.0)}), (H + 0.08, up, "i"), (H + 0.38, up), (H + 0.62, on, "i"), (H + 0.9, on), (H + 1.5, P()))
def charge(B, H, scrapes=2, run=1.0):
    """It tells you: a forefoot scrapes the ground. Then there is nothing but it."""
    low = P(by=(4, 0, 0), bp=(0, -5.4, 5.0), lo=(-6, 0, 0), ch=(12, 0, 0), nk=(20, 0, 0), hd=(20, 0, 0), jw=(6, 0, 0), tl=(-40, 0, 0), mn=1.0, fr=(6, 0, 0), fl=(4, 0, 0), hr=(-8, 0, 0), hl=(-4, 0, 0)); ks = [(0, P()), (0.24, low, "o")]; dt = (H - 0.40) / max(1, scrapes)
    for i in range(scrapes): t = 0.24 + dt * i; ks += [(t + dt * 0.40, {**low, "fr": (11, 4.5, 10)}, "io"), (t + dt * 0.80, {**low, "fr": (-5, 0.4, -14), "nk": (24, 0, 5)}, "i")]
    ks += [(H - 0.05, {**low, "bp": (0, -7.4, 7.0)}, "io")]; T = 0.34; n = int(run / T * 8)
    for i in range(1, n + 1):
        u = (i / 8) % 1.0; gather = math.cos(2 * math.pi * u); f = lambda o: (lambda v: (13 * (1 - 2 * v / 0.5), 0, 0) if v < 0.5 else (13 * (-1 + 4 * (v - 0.5)), 7 * math.sin(2 * math.pi * (v - 0.5)), 40 * math.sin(2 * math.pi * (v - 0.5))))((u - o) % 1.0)
        ks.append((H + T * i / 8, P(by=(6 - 7 * gather, 0, 0), bp=(0, -4.6 + 1.6 * math.sin(4 * math.pi * u), -4), lo=(8 * gather, 0, 0), ch=(10, 0, 0), nk=(18 + 4 * gather, 0, 0), hd=(20, 0, 0), jw=(12, 0, 0), tl=(-34, 0, 0), mn=1.0, fr=f(0.50), fl=f(0.62), hr=f(0.0), hl=f(0.10)), "l"))
    skid = P(by=(-9, 14, 0), bp=(0, -6.6, 3.0), lo=(-8, 10, 0), ch=(4, 0, 0), nk=(-4, 0, 0), hd=(-6, 0, 0), jw=(20, 0, 0), tl=(-20, -30, 0), fr=(9, 0, 0), fl=(12, 0, 0), hr=(8, 0, 0), hl=(5, 0, 0)); t = H + run; return B.seq(t + 1.0, *ks, (t + 0.14, skid, "o"), (t + 0.45, {**skid, "by": (-5, 18, 0)}), (t + 1.0, P()))
def kick(B, H):
    """It does not look round."""
    up = P(by=(10, 0, 0), bp=(0, -3.0, -2.6), ch=(12, 0, 0), nk=(18, 14, 0), hd=(10, 16, 0), tl=(-50, 0, 0), fr=(3, 0, 0), fl=(5, 0, 0), hr=(4, 5, 20), hl=(4, 5, 20)); out = P(by=(26, 0, 0), bp=(0, 1.6, -4.4), lo=(14, 0, 0), ch=(4, 0, 0), nk=(10, 14, 0), hd=(6, 16, 0), jw=(20, 0, 0), tl=(-60, 0, 0), fr=(2, 0, 0), fl=(4, 0, 0), hr=(-21, 15, 70), hl=(-19, 14, 70)); return B.seq(H + 0.9, (0, P()), (H * 0.6, up, "o"), (H, out, "i"), (H + 0.14, out), (H + 0.42, P(bp=(0, -5.4, 1)), "i"), (H + 0.9, P()))
def whirl(B, H):
    """Round after its own tail, and the tail and all that hair a good way behind."""
    coil = P(bp=(0, -5, 0), lo=(0, 24, 0), ch=(4, -20, 0), nk=(4, -26, 0), hd=(0, -20, 0), jw=(20, 0, 0), tl=(-10, 60, 0), fr=(3, 0, 0), fl=(3, 0, 0)); go = P(bp=(0, -4.4, 0), lo=(0, -20, 0), ch=(4, 18, 0), nk=(4, 20, 0), hd=(0, 14, 0), jw=(24, 0, 0), tl=(-16, -70, 0), fr=(6, 2, 0), hl=(5, 2, 0)); c = B.seq(H + 1.2, (0, P()), (H - 0.08, coil, "o"), (H + 0.12, go, "io"), (H + 0.5, go), (H + 1.2, P())); u = np.clip((c.T - H + 0.04) / 0.60, 0, 1); c.key("root", (0, (0, 0, 0))); c.C["root"][:, 1] -= 360 * (1 - (1 - u) ** 2.0); return c
def shake(B, H):
    """Every spine it has goes up, and it shuts its eyes; then it shakes itself like a dog."""
    up = P(by=(0, 0, 0), bp=(0, -4.6, 1), ch=(14, 0, 0), nk=(16, 0, 0), hd=(20, 0, 0), jw=(2, 0, 0), tl=(-50, 0, 0), mn=1.35, fr=(4, 0, 0), fl=(4, 0, 0), hr=(-4, 0, 0), hl=(-4, 0, 0)); ks = [(0, P(mn=0.2)), (H * 0.6, up, "o"), (H - 0.05, {**up, "bp": (0, -6, 1)})]
    for i in range(8): s = 1 if i % 2 else -1; ks.append((H + 0.07 * i, {**up, "by": (0, 0, 15 * s), "ch": (6, 0, 10 * s), "nk": (4, 0, 20 * s), "hd": (4, 0, 24 * s), "lo": (0, 0, -12 * s), "mn": 1.0, "tl": (-40, 40 * s, 0)}, "io"))
    return B.seq(H + 1.4, *ks, (H + 0.85, P(mn=0.6)), (H + 1.4, P()))
def stomp(B, H):
    """Up on its hind legs, higher than you would think; and down."""
    low = P(by=(6, 0, 0), bp=(0, -6, 3), nk=(20, 0, 0), hd=(10, 0, 0), hr=(5, 0, 0), hl=(3, 0, 0)); up = P(by=(-46, 0, 0), bp=(0, 7.0, 5.0), lo=(-6, 0, 0), ch=(-8, 0, 0), nk=(-6, 0, 0), hd=(12, 0, 0), jw=(36, 0, 0), tl=(34, 0, 0), mn=1.0, fr=(8, 26, 50), fl=(4, 23, 50), hr=(5, 0, 0), hl=(2, 0, 0)); hit = P(by=(12, 0, 0), bp=(0, -8.0, -4), lo=(6, 0, 0), ch=(12, 0, 0), nk=(14, 0, 0), hd=(6, 0, 0), jw=(16, 0, 0), tl=(-40, 0, 0), fr=(4, 0, 0), fl=(2, 0, 0), hr=(-2, 0, 0), hl=(-5, 0, 0)); return B.seq(H + 1.6, (0, P()), (H * 0.28, low, "io"), (H * 0.66, up, "o"), (H - 0.13, {**up, "by": (-52, 0, 0)}), (H, hit, "i"), (H + 0.5, hit), (H + 1.6, P()))
def pounce(B, H):
    """Not a boar at all: a cat. H is when it lands."""
    low = P(by=(-4, 0, 0), bp=(0, -9.0, 6.0), lo=(-8, 0, 0), ch=(10, 0, 0), nk=(4, 0, 0), hd=(4, 0, 0), jw=(6, 0, 0), tl=(-20, 0, 0), fr=(7, 0, 0), fl=(5, 0, 0), hr=(6, 0, 0), hl=(4, 0, 0)); go = P(by=(-34, 0, 0), bp=(0, 6, -2), lo=(12, 0, 0), ch=(-10, 0, 0), nk=(-8, 0, 0), hd=(4, 0, 0), jw=(40, 0, 0), tl=(10, 0, 0), mn=1.2, fr=(16, 22, 50), fl=(13, 19, 50), hr=(-15, 4, 60), hl=(-17, 3, 60)); fall = P(by=(16, 0, 0), bp=(0, 4, -3), ch=(4, 0, 0), nk=(0, 0, 0), hd=(8, 0, 0), jw=(44, 0, 0), tl=(-50, 0, 0), mn=1.2, fr=(14, 7, 20), fl=(11, 7, 20), hr=(-8, 13, 60), hl=(-10, 14, 60)); hit = P(by=(10, 0, 0), bp=(0, -9.6, -3), lo=(4, 0, 0), ch=(12, 0, 0), nk=(6, 0, 0), hd=(4, 0, 0), jw=(14, 0, 0), tl=(-44, 0, 0), fr=(7, 0, 0), fl=(5, 0, 0), hr=(5, 0, 0), hl=(3, 0, 0)); return B.seq(H + 1.7, (0, P()), (H - 0.78, low, "o"), (H - 0.66, {**low, "bp": (0, -10.4, 7)}), (H - 0.48, go, "o"), (H - 0.14, fall, "io"), (H, hit, "i"), (H + 0.5, hit), (H + 1.7, P()))
def reel(B):
    """It has been stopped. That is not something it knows how to be."""
    back = P(by=(-22, 0, 8), bp=(0, 2, 7), ch=(-8, 0, 0), nk=(-24, 0, 10), hd=(-30, 0, 16), jw=(34, 0, 0), fr=(5, 9, 40), fl=(2, 5, 30), hr=(-3, 0, 0), hl=(-6, 0, 0)); sit = lambda s: P(by=(-7, 4 * s, 3 * s), bp=(1.4 * s, -7.0, 5), lo=(-12, 0, 0), ch=(12, 5 * s, 0), nk=(16, 0, 9 * s), hd=(16, 0, 14 * s), jw=(20, 0, 0), tl=(10, 10 * s, 0), fr=(5, 0, 0), fl=(2, 0, 0), hr=(5, 0, 0), hl=(7, 0, 0)); return B.seq(3.4, (0, P()), (0.14, back, "oo"), (0.5, sit(1), "i"), *[(0.5 + 0.42 * i, sit(-1 if i % 2 else 1)) for i in range(1, 6)], (3.4, P()))
def death(B):
    k = P(by=(12, 0, 6), bp=(0, -12, -2), ch=(10, 0, 0), nk=(14, 0, 0), hd=(8, 0, 6), jw=(16, 0, 0), fr=(-6, 0, 50), fl=(-3, 0, 50), hr=(2, 0, 0), hl=(4, 0, 0)); side = P(by=(0, 0, 84), bp=(-6, -15.0, 0), lo=(0, 6, 0), ch=(4, 8, 0), nk=(10, 14, 0), hd=(6, 10, 4), jw=(24, 0, 0), tl=(6, 20, 0), mn=0.0, fr=(8, 3, 20), fl=(10, 17, 20), hr=(-6, 3, 20), hl=(-4, 15, 20)); return B.seq(3.4, (0, P()), (0.6, k, "i"), (1.2, {**k, "by": (4, 0, -4), "bp": (0, -7, 0), "nk": (-14, 0, 0), "hd": (-20, 0, 0), "jw": (34, 0, 0)}, "io"), (2.0, side, "i"), (2.12, {**side, "bp": (-6, -14.2, 0)}, "o"), (2.3, side, "i"), (3.4, side))
def roar(B): up = P(by=(-14, 0, 0), bp=(0, 0.6, 2.6), ch=(-10, 0, 0), nk=(-26, 0, 0), hd=(-22, 0, 0), jw=(44, 0, 0), tl=(-50, 0, 0), mn=1.3, fr=(5, 0, 0), fl=(2, 0, 0), hr=(-4, 0, 0), hl=(-7, 0, 0)); g = P(by=(6, 0, 0), bp=(0, -6.4, 2), nk=(24, 0, 0), hd=(12, 0, 0), mn=0.6); c = B.seq(2.6, (0, P()), (0.45, g, "io"), (0.75, up, "o"), (1.7, up), (2.6, P())); r = np.random.default_rng(4); c.key("jaw", (0, (0, 0, 0)), (0.75, (0, 0, 0)), *[(0.8 + 0.06 * i, tuple(r.uniform(-5, 5, 3) * [1, 0, 0.4]), "l") for i in range(15)], (1.75, (0, 0, 0)), (2.6, (0, 0, 0))); return c
def enrage(B):
    g = P(by=(8, 0, 0), bp=(0, -8.4, 2), lo=(-6, 0, 0), ch=(16, 0, 0), nk=(28, 0, 0), hd=(24, 0, 0), jw=(2, 0, 0), tl=(10, 0, 0), mn=-0.2, fr=(5, 0, 0), fl=(3, 0, 0), hr=(-2, 0, 0), hl=(-5, 0, 0)); up = P(by=(-16, 0, 0), bp=(0, 1.0, 2), ch=(-10, 0, 0), nk=(-24, 0, 0), hd=(-22, 0, 0), jw=(46, 0, 0), tl=(-54, 0, 0), mn=1.4, fr=(6, 0, 0), fl=(2, 0, 0), hr=(-4, 0, 0), hl=(-7, 0, 0)); c = B.seq(3.4, (0, P()), (0.55, g, "io"), (1.36, {**g, "bp": (0, -9.4, 2)}), (1.62, up, "oo"), (2.7, up), (3.4, P(mn=0.4))); r = np.random.default_rng(5); c.key("chest", (0, (0, 0, 0)), (0.5, (0, 0, 0)), *[(0.55 + 0.06 * i, tuple(r.uniform(-1, 1, 3) * (0.6 + 0.2 * i)), "l") for i in range(14)], (1.5, (0, 0, 0)), (3.4, (0, 0, 0))); return c
def changed(B):
    from bosskit import Clip
    c = Clip(2.0, True); c.key("root", (0, (0, 0, 0))); return c
HOLD = {"death", "enrage", "reel"}
WU = {"taowu": {"hook": 13, "hook2": 9, "toss": 20, "charge": 28, "charge2": 15, "charge3": 15, "kick": 9, "whirl": 15, "shake": 22, "stomp": 26, "pounce": 30}}
_t = {n: t / 20 for n, t in WU["taowu"].items()}
MOVES = {
    "taowu": {"idle": idle, "walk": walk, "glide": trot, "hook": lambda B: hook(B, _t["hook"]), "hook2": lambda B: hook(B, _t["hook2"], -1), "toss": lambda B: toss(B, _t["toss"]), "charge": lambda B: charge(B, _t["charge"]), "charge2": lambda B: charge(B, _t["charge2"], 1), "charge3": lambda B: charge(B, _t["charge3"], 1), "kick": lambda B: kick(B, _t["kick"]), "whirl": lambda B: whirl(B, _t["whirl"]), "shake": lambda B: shake(B, _t["shake"]), "stomp": lambda B: stomp(B, _t["stomp"]), "pounce": lambda B: pounce(B, _t["pounce"]), "reel": reel, "death": death, "roar": roar, "enrage": enrage, "changed": changed}}
