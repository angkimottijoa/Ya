"""How the other three of 관통 move (tools/lancers.py). Blows fall on the ticks of WU; arcania/add/bp/scripts/boss2_defs_12.js keeps the same.

The general is one with his horse until he is not: a pose may say what the horse does (hs), and the saddle carries him."""
import math
import numpy as np
import heavymoves as HM, oathmoves as OM, piercemoves as PM
from bosskit import Clip
from heavymoves import P
from piercemoves import at
from flurrymoves import shake_
from taowumoves import gait
Z = (0, 0, 0)
# ---------------------------------------------------------------- 아크론
def step_(i, n, S, h, o, st=0.55): u = (i / n - o) % 1.0; return (S * (1 - 2 * u / st), 0, 0) if u < st else (S * (-1 + 2 * (u - st) / (1 - st)), h * math.sin(math.pi * (u - st) / (1 - st)), 40 * math.sin(math.pi * (u - st) / (1 - st)))
def legs_(i, n, S, h, ph): return {f: step_(i, n, S, h, o) for f, o in zip(("fr", "fl", "hr", "hl"), ph)}
def a_idle(B):
    c = HM.idle(B, 0.5)
    c.wave("p1_hneck", (2.5, 0, 0), 1, 0.2).wave("p1_hhead", (4, 3, 0), 2, 0.3).wave("p1_htail_0", (0, 0, 8), 1).wave("_hp", (0.4, 0, 0), 1); return c
def a_walk(B, L=1.2, S=8.0, h=5.0, ph=(0.25, 0.75, 0.0, 0.5), own=(6.0, 2.8), bob=1.0):
    n = 16; ks = []
    for i in range(n + 1): u = 4 * math.pi * i / n; q = {f"f{sd}": step_(i, n, own[0], own[1], o, 0.5) for sd, o in (("r", 0.0), ("l", 0.5))}; ks.append((L * i / n, P(**q, hs=dict(legs_(i, n, S, h, ph), p=(bob * math.sin(u), 0, bob * 1.4 * math.sin(u + 1)), nk=4 + 3 * math.sin(u), hd=3 * math.sin(u + 1))), "l"))
    c = B.seq(L, *ks, loop=True); c.wave("spine", (1.6, 5, 2), 1, (0.1, 0.25, 0)).wave("chest", (0, 4, 1.5), 1, (0, 0.3, 0.1)).wave("arm_r", (4, 0, 0), 2, 0.2); return c
HB = dict(p=(0, 4, -7), nk=-16, hd=18, jw=16, tl=-10, fr=(5, 9, 40), fl=(3, 0, 0), hr=(-2, 0, 0), hl=(3, 0, 0)); HF = dict(p=(-3, -6, 9), nk=14, hd=-8, jw=22, tl=-30, fr=(15, 0, 0), fl=(6, 0, 0), hr=(-8, 0, 0), hl=(-4, 0, 0))
def a_lance(B, H, side=1, L=None):
    """From the saddle, down: past the horse's ear, then through where you were."""
    a = at(P(bp=(0, 0, 2.0), sp=(-4, 30 * side, 0), ch=(-4, 20 * side, 0), nk=(4, -26 * side, 0), hd=(8, -26 * side, 0), ar=((-40, -46, 0), 110, (0, 0), 1.0), al=((-60, -10, 0), 80, (0, 0), 0.9), hs=HB), -24); b = at(P(bp=(0, -2.0, -3.4), sp=(26, -20 * side, 0), ch=(16, -14 * side, 0), nk=(-6, 18 * side, 0), hd=(-6, 18 * side, 0), jw=(20, 0, 0), ar=((-88, 4, 0), 2, (0, 0), 1.0), al=((-20, -30, 0), 70, (0, 0), 0.9), hs=HF), -37); return B.seq(H + 0.95, (0, P()), (H * 0.62, a, "o"), (H - 0.03, a), (H + 0.05, b, "i"), (H + 0.3, b), (H + 0.95, P()))
def a_mow(B, H):
    """All the way round behind him, and along the ground from the right hand to the left."""
    a = at(P(sp=(2, 44, -8), ch=(0, 34, 0), nk=(6, -34, 0), hd=(8, -30, 0), ar=((-40, -70, 0), 30, (0, 0), 1.0), al=((-60, 10, 0), 80, (0, 0), 0.9), hs=HB), -14); b = at(P(bp=(0, -1.6, -2), sp=(20, -40, 8), ch=(12, -34, 0), nk=(0, 32, 0), hd=(4, 30, 0), jw=(16, 0, 0), ar=((-74, 34, 0), 6, (0, 0), 1.0), al=((20, -40, 0), 50, (0, 0), 0.9), hs={**HF, "p": (-4, -3, 5)}), -34); m = at({**b, "sp": (22, 0, 0), "ch": (12, 0, 0)}, -36); return B.seq(H + 1.0, (0, P()), (H * 0.62, a, "o"), (H - 0.05, a), (H + 0.02, m, "i"), (H + 0.12, b, "o"), (H + 0.36, b), (H + 1.0, P()))
def a_rear(B, H):
    """The horse stands up. What comes down is both of them."""
    up = dict(p=(7, 9, -44), nk=-22, hd=34, jw=30, tl=30, fr=(14, 40, 70), fl=(9, 33, 60), hr=(-3, 0, 0), hl=(4, 0, 0)); dn = dict(p=(-7, -3, 12), nk=26, hd=-6, jw=10, tl=-40, fr=(10, 0, 0), fl=(7, 0, 0), hr=(-1, 0, 0), hl=(3, 0, 0)); a = at(P(sp=(24, 0, 0), ch=(12, 0, 0), nk=(4, 0, 0), hd=(4, 0, 0), ar=((-150, -20, 0), 30, (0, 0), 1.0), al=((-70, 0, 0), 60, (0, 0), 1.0), hs=up), 30); b = at(P(bp=(0, -2, 0), sp=(18, 0, 0), ch=(14, 0, 0), nk=(-10, 0, 0), hd=(-10, 0, 0), jw=(26, 0, 0), ar=((-60, -20, 0), 30, (0, 0), 1.0), al=((-60, 0, 0), 70, (0, 0), 1.0), hs=dn), -20); return B.seq(H + 1.1, (0, P()), (H * 0.62, a, "o"), (H - 0.12, {**a, "hs": {**up, "p": (8, 9, -48), "fr": (10, 44, 70), "fl": (13, 39, 60)}}), (H, b, "i"), (H + 0.35, b), (H + 1.1, P()))
def a_ride(B, H, run=0.6):
    """He couches the lance; the horse scrapes the ground, once, twice. It is not hard to know what comes next. Then he has gone by, and the horse has to turn: that is the whole of the side of him."""
    low = lambda **h: at(P(bp=(0, -2, 1.0), sp=(20, 14, 0), ch=(12, 8, 0), nk=(-12, -14, 0), hd=(-10, -14, 0), ar=((-14, -8, 0), 78, (0, 0), 1.0), al=((-58, 24, 0), 86, (0, 0), 1.0), hs={**dict(p=(-3, 4, 4), nk=18, hd=10, jw=10, tl=-8, fr=(2, 0, 0), fl=(5, 0, 0), hr=(-4, 0, 0), hl=(2, 0, 0)), **h}), -19); ks = [(0, P()), (0.35, low(), "o")]
    for i in range(2): t = 0.42 + 0.30 * i; ks += [(t + 0.10, low(fr=(11, 9, 20)), "o"), (t + 0.24, low(fr=(-7, 0, 0)), "i")]
    ks += [(H - 0.06, low(p=(-6, 7, 6), hr=(3, 0, 0), hl=(5, 0, 0)), "o")]; n = max(2, round(run / 0.30))
    for i in range(n * 6 + 1): u = 2 * math.pi * i / 6; k = min(1, 0.4 + i / 5); g = legs_(i, 6, 17 * k, 11, (0.50, 0.62, 0.0, 0.12)); ks.append((H + 0.04 + (run - 0.04) * i / (n * 6), low(p=(2 + 3.4 * math.sin(u), -3, -7 * math.cos(u)), nk=20 + 9 * math.sin(u), hd=-10, jw=26, tl=-46, **g), "l"))
    s = low(p=(-5, 5, -9), nk=-20, hd=26, jw=36, tl=16, fr=(12, 0, -10), fl=(15, 0, -10), hr=(9, 0, 0), hl=(12, 0, 0)); E = H + run; c = B.seq(E + 1.5, *ks, (E + 0.16, s, "o"), (E + 0.7, {**s, "hs": {**s["hs"], "p": (-2, 2, -2), "nk": -6}}), (E + 1.5, P())); c.key("root", (0, Z), (E, Z), (E + 0.26, (0, 72, 7), "o"), (E + 0.8, (0, 80, 0)), (E + 1.5, Z)); return c
def a_down(B):
    c = PM.down(B); F = [(0, {}), (0.6, dict(p=(-12, 2, 9), nk=44, hd=12, jw=26, tl=20, fr=(-9, 0, 70), fl=(-4, 0, 70), hr=(4, 0, 0), hl=(8, 0, 0))), (4.0, dict(p=(-11, 2, 9), nk=40, hd=16, jw=30, tl=20, fr=(-9, 0, 70), fl=(-4, 0, 70), hr=(4, 0, 0), hl=(8, 0, 0)))]; return ride_(B, c, F)
def ride_(B, c, F):
    """What the horse does under a clip that was written for a man."""
    F = [(t, {**B.hst, **h}) for t, h in F]
    for f in ("fr", "fl", "hr", "hl", "p"): c.C["_h" + f] = c.C["_h" + f] * 0; c.key("_h" + f, *[(t, h[f], "io") for t, h in F])
    for n, b in (("nk", "p1_hneck"), ("hd", "p1_hhead"), ("jw", "p1_hjaw")): c.key(b, *[(t, (h[n], 0, 0), "io") for t, h in F])
    return c
def a_drag(B):
    """You had hold of him as he went by. Off he comes - as far as he can: they are one. The horse goes over on its knees and he hangs out of the side of it."""
    h0 = dict(p=(2, 0, -16), nk=-30, hd=30, jw=40, fr=(6, 12, 40), fl=(12, 6, 30), hr=(-4, 0, 0), hl=(6, 0, 0)); h1 = dict(p=(-13, 0, 10), nk=30, hd=20, jw=36, tl=24, fr=(-9, 0, 70), fl=(-3, 0, 70), hr=(6, 0, 0), hl=(10, 0, 0)); a = P(bp=(0, 2, 2), sp=(-20, 0, -30), ch=(-14, 0, -20), nk=(-10, 0, 0), hd=(-16, 0, 10), jw=(36, 0, 0), ar=((-60, -90, 0), 10, (0, 0), 1.0), al=((-60, -80, 0), 20, (0, 0), 0.1), hs=h0); k = lambda i: P(bp=(-4, -3, -1), sp=(24 + 4 * (i % 2), 10, -46), ch=(16, 8, -22), nk=(0, 0, 14), hd=(-8, -10 + 12 * (i % 2), 20), jw=(24, 0, 0), ar=((-50, -40, 0), 20, (20, 0), 0.8), al=((-90 - 14 * (i % 2), 20, 0), 60, (0, 0), 0.6), fr=(-8, 0, 40), fl=(8, 0, 0), hs={**h1, "nk": 30 - 12 * (i % 2), "p": (-13, 0, 10 - 3 * (i % 2))}); return B.seq(4.0, (0, P()), (0.16, a, "oo"), (0.45, k(0), "i"), *[(0.45 + 0.55 * i, k(i)) for i in range(1, 6)], (4.0, P()))
def a_roar(B):
    """전군, 돌격. He is on his own feet now. The lance goes up, and falls four times (1.0, 2.3, 3.6, 4.9), and each time something obeys. The fifth order he carries out himself."""
    up = at(P(bp=(0, 0.6, 0.6), sp=(-10, 0, 0), ch=(-10, 0, 0), nk=(-2, 0, 0), hd=(-8, 0, 0), jw=(34, 0, 0), ar=((-170, -8, 0), 8, (0, 0), 1.0), al=((-40, -40, 0), 60, (0, 0), 1.0), fr=(-6, 0, 0), fl=(6, 0, 0)), 72); ks = [(0, P()), (0.5, up, "io")]
    for i, h in enumerate((1.0, 2.3, 3.6, 4.9)): s = 1 if i % 2 else -1; b = at(P(by=(0, 16 * s, 0), bp=(0, -3.6, -3.0), sp=(20, 10 * s, 0), ch=(12, 8 * s, 0), nk=(-12, -12 * s, 0), hd=(-14, -16 * s, 0), jw=(42, 0, 0), ar=((-92, 6, 0), 4, (0, 0), 1.0), al=((-30, -50, 0), 50, (0, 0), 1.0), fr=(-9, 0, 10), fl=(10, 0, 0)), 0); ks += [(h - 0.12, up, "io"), (h, b, "i"), (h + 0.4, b), (h + 0.85, up, "io")]
    r = PM.ram(B, 1.0, 0.6); return B.seq(8.4, *ks[:-1], (5.8, at(P(by=(0, 20, 0), bp=(0, -5, 4), sp=(18, 16, 0), ch=(8, 8, 0), nk=(-12, -18, 0), hd=(-14, -20, 0), ar=((22, -14, 0), 70, (0, 0), 1.0), al=((-60, 36, 0), 40, (0, 0), 1.0), fr=(-10, 0, 0), fl=(8, 0, 0)), -2), "io"), (6.35, at(P(by=(0, 22, 0), bp=(0, -5.6, 5), sp=(20, 16, 0), ch=(8, 8, 0), nk=(-12, -18, 0), hd=(-14, -20, 0), ar=((26, -14, 0), 74, (0, 0), 1.0), al=((-60, 36, 0), 40, (0, 0), 1.0), fr=(-11, 0, 0), fl=(9, 0, 0)), -2)), *[(6.45 + 0.15 * i, at(P(by=(6, -6, 0), bp=(0, -5.6, -4.6), sp=(26, -8, 0), ch=(12, -8, 0), nk=(-18, 8, 0), hd=(-18, 10, 0), jw=(30, 0, 0), ar=((-70, 14, 0), 20, (0, 0), 1.0), al=((-70, 34, 0), 40, (0, 0), 1.0), fr=(-12, 2, 34) if i % 2 else (13, 0, 0), fl=(13, 0, 0) if i % 2 else (-12, 2, 34)), -4), "io") for i in range(5)], (7.6, P(bp=(0, -4, 0))), (8.4, P()))
def a_enrage(B):
    """The horse is down first. He is up to the waist in it, and he puts both hands on its back and pushes (1.45 he is out)."""
    h1 = dict(p=(-13, 0, 10), nk=30, hd=20, jw=36, tl=24, fr=(-9, 0, 70), fl=(-3, 0, 70), hr=(6, 0, 0), hl=(10, 0, 0)); push = lambda y, k: P(bp=(0, y, 1), sp=(28 - 10 * k, 0, 5 * k), ch=(20 - 10 * k, 0, 0), nk=(4, 0, 0), hd=(6 - 20 * k, 0, 8 * k), jw=(20 + 20 * k, 0, 0), ar=((-24, -20, 0), 16, (20, 0), 0.8), al=((-24, -16, 0), 14, (30, 0), 0.4), hs=h1); o = at(P(bp=(0, 0.8, 0.4), sp=(-14, 0, 0), ch=(-14, 0, 0), nk=(-6, 0, 0), hd=(-18, 0, 0), jw=(44, 0, 0), ar=((-90, -60, 0), 14, (0, 0), 1.0), al=((-70, -76, 0), 16, (0, 0), 0.6), fr=(-7, 0, 0), fl=(7, 0, 0), hs={**h1, "p": (-16, 0, 6)}), 50); crouch = P(bp=(0, -8, 0), sp=(34, 0, 0), ch=(18, 0, 0), nk=(-6, 0, 0), hd=(-6, 0, 0), ar=((-40, -30, 0), 20, (20, 0), 1.0), al=((-60, -30, 0), 20, (0, 0), 0.3), fr=(-9, 0, 20), fl=(9, 0, 0), hs={**h1, "p": (-16, 0, 6), "free": True})
    return B.seq(3.6, (0, P()), (0.35, push(-2, 0), "i"), (0.65, push(2, 0.8), "o"), (0.85, push(-1, 0.1), "io"), (1.15, push(5, 1.2), "o"), (1.40, push(8, 1.4), "io"), (1.62, crouch, "i"), (2.0, crouch), (2.3, o, "o"), (3.0, o), (3.6, P()))
def a_changed(B): c = Clip(2.0, True); c.key("lift.p", (0, (0, -27.0, 0))); return c

# ---------------------------------------------------------------- 은월
SH = dict(nk=(62, 0, 0), hd=(6, 0, 0))                                                            # (antlers to you)
def s_idle(B): c = B.seq(4.0, (0, P()), loop=True); c.wave("body.p", (0, 0.4, 0), 1); c.wave("chest", (1.4, 0, 0), 1, 0.1); c.wave("neck", (2.0, 5, 0), 1, (0.2, 0.5, 0)); c.wave("head", (1.6, 4, 2), 1, (0.3, 0.6, 0.3)); [c.wave(f"tail_{j}", (4, 8, 0), 2, 0.1 * j) for j in range(3)]; return c
def s_walk(B): return gait(B, 1.3, 8.0, 5.0, (0.25, 0.75, 0.0, 0.5), roll=2)
def s_trot(B): return gait(B, 0.7, 10.0, 7.0, (0.0, 0.5, 0.5, 0.0), bob=(2.0, 2), roll=2, base=P(nk=(-4, 0, 0)))
def s_gore(B, H, s=1):
    """The head goes down on one side and comes up on the other. There is a tree on it."""
    a = P(by=(3, 8 * s, 0), bp=(-1.4 * s, -3.0, 4), ch=(6, 12 * s, 0), nk=(50, 30 * s, 0), hd=(10, 12 * s, 26 * s), fr=(3, 0, 0), fl=(5, 0, 0), hr=(5, 0, 0), hl=(2, 0, 0)); b = P(by=(-3, -10 * s, 0), bp=(1.2 * s, -2.0, -8), ch=(-2, -14 * s, 0), nk=(38, -36 * s, 0), hd=(-6, -14 * s, -30 * s), jw=(16, 0, 0), fr=(12, 0, 0), fl=(9, 0, 0), hr=(-8, 0, 0), hl=(-10, 0, 0)); return B.seq(H + 0.9, (0, P()), (H * 0.62, a, "o"), (H - 0.03, a), (H + 0.05, {**b, "nk": (62, -6 * s, 0)}, "i"), (H + 0.16, b, "o"), (H + 0.36, b), (H + 0.9, P()))
def s_toss(B, H):
    """Under you, and up."""
    a = P(by=(10, 0, 0), bp=(0, -7.0, 4), ch=(10, 0, 0), nk=(78, 0, 0), hd=(16, 0, 0), fr=(8, 0, 0), fl=(5, 0, 0), hr=(3, 0, 0), hl=(6, 0, 0)); b = P(by=(-20, 0, 0), bp=(0, 3.0, -7), ch=(-10, 0, 0), nk=(-18, 0, 0), hd=(-32, 0, 0), jw=(30, 0, 0), fr=(10, 9, 40), fl=(6, 5, 30), hr=(-5, 0, 0), hl=(-9, 0, 0)); return B.seq(H + 1.1, (0, P()), (H * 0.6, a, "o"), (H - 0.06, {**a, "bp": (0, -8, 5)}), (H + 0.02, {**a, "bp": (0, -5, -7), "nk": (60, 0, 0)}, "i"), (H + 0.14, b, "o"), (H + 0.34, b), (H + 0.62, P(bp=(0, -3, -2)), "i"), (H + 1.1, P()))
def s_stamp(B, H):
    up = P(by=(-46, 0, 0), bp=(0, 8, 9), lo=(-6, 0, 0), ch=(-4, 0, 0), nk=(16, 0, 0), hd=(20, 0, 0), jw=(12, 0, 0), fr=(12, 42, 70), fl=(6, 34, 60), hr=(3, 0, 0), hl=(-2, 0, 0)); dn = P(by=(10, 0, 0), bp=(0, -7, -4), ch=(8, 0, 0), nk=(20, 0, 0), hd=(0, 0, 0), jw=(20, 0, 0), fr=(10, 0, 0), fl=(7, 0, 0), hr=(-2, 0, 0), hl=(-5, 0, 0)); return B.seq(H + 1.0, (0, P()), (H * 0.62, up, "o"), (H - 0.12, {**up, "by": (-50, 0, 0), "fr": (8, 46, 70), "fl": (11, 40, 60)}), (H, dn, "i"), (H + 0.32, dn), (H + 1.0, P()))
def s_kick(B, H):
    up = P(by=(8, 0, 0), bp=(0, -3.6, -2.6), ch=(8, 0, 0), nk=(4, 30, 0), hd=(0, 26, 0), fr=(3, 0, 0), fl=(5, 0, 0), hr=(4, 8, 20), hl=(4, 8, 20)); out = P(by=(28, 0, 0), bp=(0, 2.0, -5), lo=(12, 0, 0), nk=(-10, 34, 0), hd=(0, 26, 0), jw=(20, 0, 0), fr=(2, 0, 0), fl=(4, 0, 0), hr=(-28, 24, 80), hl=(-25, 21, 80)); return B.seq(H + 0.8, (0, P()), (H * 0.6, up, "o"), (H, out, "i"), (H + 0.12, out), (H + 0.38, P(bp=(0, -6, 1)), "i"), (H + 0.8, P()))
def s_leap(B, H):
    """Not at you: over. H is when he lands."""
    low = P(by=(-6, 0, 0), bp=(0, -10, 6), nk=(10, 0, 0), hd=(-4, 0, 0), fr=(5, 0, 0), fl=(3, 0, 0), hr=(7, 0, 0), hl=(5, 0, 0)); go = P(by=(-28, 0, 0), bp=(0, 8, -3), lo=(10, 0, 0), nk=(20, 0, 0), hd=(6, 0, 0), fr=(16, 28, 70), fl=(12, 24, 70), hr=(-20, 4, 60), hl=(-23, 3, 60)); fall = P(by=(20, 0, 0), bp=(0, 6, -3), nk=(10, 0, 0), hd=(-6, 0, 0), fr=(17, 10, 10), fl=(13, 9, 10), hr=(-6, 20, 60), hl=(-9, 22, 60)); hit = P(by=(10, 0, 0), bp=(0, -11, -3), ch=(8, 0, 0), nk=(26, 0, 0), hd=(0, 0, 0), jw=(14, 0, 0), fr=(9, 0, 0), fl=(6, 0, 0), hr=(5, 0, 0), hl=(2, 0, 0)); return B.seq(H + 1.0, (0, P()), (H - 0.55, low, "o"), (H - 0.42, go, "o"), (H - 0.12, fall, "io"), (H, hit, "i"), (H + 0.26, hit), (H + 1.0, P()))
def s_dash(B, H, run=0.5):
    """Antlers down, and the length of the clearing."""
    base = P(ch=(8, 0, 0), jw=(10, 0, 0), **SH); ks = [(0, P()), (H * 0.4, P(by=(-4, 0, 0), bp=(0, -4, 5), **SH, fr=(4, 0, 0), fl=(4, 0, 0)), "o"), (H * 0.6, P(by=(-4, 0, 0), bp=(0, -4, 6), **SH, fr=(13, 12, 20), fl=(4, 0, 0)), "o"), (H * 0.78, P(by=(-4, 0, 0), bp=(0, -5, 7), **SH, fr=(-6, 0, 0), fl=(4, 0, 0)), "i"), (H - 0.03, P(by=(-6, 0, 0), bp=(0, -7, 8), **SH, hr=(6, 0, 0), hl=(8, 0, 0)))]; n = max(1, round(run / 0.28))
    for i in range(n * 6 + 1): u = 2 * math.pi * i / 6; ks.append((H + 0.04 + (run - 0.04) * i / (n * 6), {**base, "by": (-9 * math.cos(u), 0, 0), "bp": (0, 1 + 3.4 * math.sin(u), -4), **legs_(i, 6, 19, 12, (0.50, 0.62, 0.0, 0.12))}, "l"))
    return B.seq(H + run + 0.8, *ks, (H + run + 0.16, P(by=(-10, 0, 0), bp=(0, -6, 6), nk=(20, 0, 0), hd=(-10, 0, 0), fr=(12, 0, -8), fl=(14, 0, -8), hr=(8, 0, 0), hl=(10, 0, 0)), "o"), (H + run + 0.8, P()))
def s_moon(B, H):
    """It is full. He lowers it to you, slowly, as one shows a thing; draws it back over his shoulder; and lets it go."""
    show = P(by=(3, 0, 0), bp=(0, -3, 0), ch=(4, 0, 0), nk=(38, 0, 0), hd=(16, 0, 0), fr=(4, 0, 0), fl=(-2, 0, 0)); back = P(by=(-16, 0, 0), bp=(0, -4, 8), ch=(-8, 0, 0), nk=(-34, 0, 0), hd=(-16, 0, 0), jw=(16, 0, 0), fr=(4, 0, 0), fl=(-3, 0, 0), hr=(6, 0, 0), hl=(9, 0, 0)); go = P(by=(10, 0, 0), bp=(0, -5, -8), ch=(12, 0, 0), nk=(56, 0, 0), hd=(20, 0, 0), jw=(30, 0, 0), fr=(12, 0, 0), fl=(7, 0, 0), hr=(-7, 0, 0), hl=(-10, 0, 0)); c = B.seq(H + 1.4, (0, P()), (0.5, show, "io"), (0.95, show), (H - 0.22, back, "io"), (H - 0.05, {**back, "nk": (-40, 0, 0)}), (H + 0.05, go, "i"), (H + 0.55, go), (H + 1.4, P())); return c
def s_paw(B, H):
    a = P(by=(-4, 0, 0), bp=(0, -1, 3), nk=(-14, 0, 0), hd=(6, 0, 0), fr=(10, 20, 40), fl=(2, 0, 0)); b = P(by=(5, 0, 0), bp=(0, -5, -2), ch=(8, 0, 0), nk=(30, 0, 0), hd=(6, 0, 0), jw=(14, 0, 0), fr=(9, 0, 0), fl=(1, 0, 0)); return B.seq(H + 1.0, (0, P()), (H * 0.62, a, "o"), (H - 0.08, {**a, "fr": (12, 24, 50)}), (H, b, "i"), (H + 0.45, b), (H + 1.0, P()))
def s_down(B, first=None):
    """His own light in his face. He goes on his knees, forelegs first, and the empty antlers hang."""
    back = P(by=(-22, 0, 10), bp=(0, 3, 8), ch=(-8, 0, 0), nk=(-30, 0, 14), hd=(-30, 0, 16), jw=(40, 0, 0), fr=(6, 14, 40), fl=(2, 9, 30), hr=(-3, 0, 0), hl=(-6, 0, 0)); k = lambda i: P(by=(20, 0, 3), bp=(0, -13, -2), ch=(6, 0, 0), nk=(36 + 5 * (i % 2), 6 - 12 * (i % 2), 0), hd=(8, 0, 6 - 12 * (i % 2)), jw=(18, 0, 0), fr=(-7, 0, 80), fl=(-4, 0, 80), hr=(1, 0, 0), hl=(4, 0, 0)); return B.seq(4.0, (0, P()), (0.14, back, "oo"), (0.46, k(0), "i"), *[(0.46 + 0.6 * i, k(i)) for i in range(1, 6)], (4.0, P()))
def s_death(B):
    k = P(by=(16, 0, 3), bp=(0, -13, -1), ch=(6, 0, 0), nk=(20, 0, 0), hd=(6, 0, 0), jw=(12, 0, 0), fr=(-7, 0, 80), fl=(-4, 0, 80), hr=(1, 0, 0), hl=(4, 0, 0)); lie = P(by=(0, 0, 80), bp=(-10, -29, 0), lo=(0, 6, 0), ch=(2, 8, 0), nk=(20, 14, -30), hd=(10, 10, -40), jw=(16, 0, 0), fr=(20, 1, 20), fl=(24, 9, 20), hr=(-18, 1, 20), hl=(-13, 9, 20)); return B.seq(3.6, (0, P()), (0.5, k, "i"), (1.5, {**k, "nk": (-16, 0, 0), "hd": (-22, 0, 0)}, "io"), (2.1, k), (2.6, lie, "i"), (2.72, {**lie, "bp": (-10, -28, 0)}, "o"), (2.9, lie, "i"), (3.6, lie))
def s_roar(B):
    """만월. He calls it down out of the sky, three hoof-beats (0.9, 1.9, 2.9), and then it is his to throw (5.6, 7.0)."""
    call = P(by=(-14, 0, 0), bp=(0, 0, 4), ch=(-8, 0, 0), nk=(-30, 0, 0), hd=(-36, 0, 0), jw=(34, 0, 0), fr=(3, 0, 0), fl=(-2, 0, 0)); beat = P(by=(5, 0, 0), bp=(0, -5, -2), ch=(8, 0, 0), nk=(20, 0, 0), hd=(0, 0, 0), jw=(14, 0, 0), fr=(9, 0, 0), fl=(1, 0, 0)); ks = [(0, P()), (0.45, call, "io")]
    for h in (0.9, 1.9, 2.9): ks += [(h - 0.15, {**call, "fr": (11, 22, 50)}, "o"), (h, beat, "i"), (h + 0.3, beat), (h + 0.7, call, "io")]
    back = P(by=(-16, 0, 0), bp=(0, -4, 8), ch=(-8, 0, 0), nk=(-36, 0, 0), hd=(-16, 0, 0), jw=(16, 0, 0), fr=(4, 0, 0), fl=(-3, 0, 0), hr=(6, 0, 0), hl=(9, 0, 0)); go = P(by=(10, 0, 0), bp=(0, -5, -8), ch=(12, 0, 0), nk=(56, 0, 0), hd=(20, 0, 0), jw=(30, 0, 0), fr=(12, 0, 0), fl=(7, 0, 0), hr=(-7, 0, 0), hl=(-10, 0, 0))
    for h in (5.6, 7.0): ks += [(h - 0.5, back, "io"), (h - 0.05, back), (h + 0.05, go, "i"), (h + 0.4, go)]
    return B.seq(8.4, *ks, (8.4, P()))
def s_enrage(B):
    """달이 차오른다. The antlers grow (1.45)."""
    g = P(by=(8, 0, 0), bp=(0, -8, 2), ch=(10, 0, 0), nk=(56, 0, 0), hd=(20, 0, 0), jw=(6, 0, 0), fr=(6, 0, 0), fl=(3, 0, 0), hr=(-2, 0, 0), hl=(2, 0, 0)); up = P(by=(-30, 0, 0), bp=(0, 5, 6), ch=(-10, 0, 0), nk=(-26, 0, 0), hd=(-30, 0, 0), jw=(44, 0, 0), fr=(10, 24, 60), fl=(5, 16, 50), hr=(-1, 0, 0), hl=(-4, 0, 0)); return shake_(B.seq(3.4, (0, P()), (0.45, g, "io"), (1.32, {**g, "bp": (0, -10, 3)}), (1.48, up, "o"), (2.2, up), (2.5, P(bp=(0, -5, -1)), "i"), (3.4, P())), "head", 4.0, 0.5, 1.4, 3.4)

# ---------------------------------------------------------------- 궁기
def lash(c, a, n=1):
    for j in range(7): c.wave(f"tail_{j}", (0.2 * a, a * (0.5 + 0.08 * j), 0), n, (0.3 + j * 0.05, j * 0.09, 0))
    return c
def g_idle(B): c = B.seq(3.6, (0, P()), loop=True); c.wave("body.p", (0, 0.5, 0), 1); c.wave("chest", (2.0, 0, 0), 1, 0.1); c.wave("neck", (2.0, 4, 0), 1, (0.2, 0.5, 0)); c.wave("head", (2.0, 3, 2), 1, (0.3, 0.6, 0.3)); c.wave("jaw", (5, 0, 0), 2, 0.2); [c.wave(f"wa_{s}", (0, 0, 3 * q), 1, 0.1) for s, q in (("r", 1), ("l", -1))]; [c.wave(n, (-4, 0, 0), 1, 0.05 * i) for i, n in enumerate(("qn", "qc", "qb", "ql"))]; return lash(c, 9)
def g_walk(B): return lash(gait(B, 1.5, 7.0, 3.6, (0.25, 0.75, 0.0, 0.5), base=P(nk=(6, 0, 0)), roll=4), 9)
def g_prowl(B): return lash(gait(B, 0.66, 9.0, 4.4, (0.0, 0.5, 0.5, 0.0), base=P(bp=(0, -4, 0), nk=(12, 0, 0), hd=(-6, 0, 0), qu=0.3), bob=(1.2, 2)), 7)
def g_claw(B, H, s=1, L=None):
    """A forepaw as wide as a door, from outside in. (s 1: the right one.)"""
    R_, L_ = ("fr", "fl") if s > 0 else ("fl", "fr"); a = P(by=(-14, 16 * s, -6 * s), bp=(1.5 * s, 1.0, 4), ch=(-4, 14 * s, 0), nk=(4, -20 * s, 0), hd=(6, -14 * s, 0), jw=(30, 0, 0), tl=(4, 24 * s, 0), qu=0.3, **{R_: (6, 25, 50), L_: (1, 0, 0)}, hr=(4, 0, 0), hl=(1, 0, 0)); b = P(by=(6, -18 * s, 5 * s), bp=(-1.5 * s, -5, -7), ch=(8, -20 * s, 0), nk=(4, 22 * s, 0), hd=(-4, 18 * s, 0), jw=(44, 0, 0), tl=(0, -28 * s, 0), qu=0.1, **{R_: (17, 1, 0), L_: (4, 0, 0)}, hr=(-6, 0, 0), hl=(-9, 0, 0)); return B.seq(L or H + 0.85, (0, P()), (H * 0.62, a, "o"), (H - 0.04, a), (H + 0.05, b, "i"), (H + 0.3, b), (L or H + 0.85, P()))
def g_maul(B, H):
    """On its hind feet, wings out behind it: it is the height of a house. Then all of that comes down."""
    up = P(by=(-52, 0, 0), bp=(0, 9, 10), lo=(-8, 0, 0), ch=(-6, 0, 0), nk=(24, 0, 0), hd=(26, 0, 0), jw=(46, 0, 0), tl=(-14, 0, 0), wg=1.0, wb=0.9, qu=0.7, fr=(12, 36, 60), fl=(8, 31, 60), hr=(4, 0, 0), hl=(-1, 0, 0)); dn = P(by=(10, 0, 0), bp=(0, -9, -5), ch=(12, 0, 0), nk=(4, 0, 0), hd=(-4, 0, 0), jw=(20, 0, 0), tl=(-10, 0, 0), wg=0.8, wb=-0.8, fr=(15, 0, 0), fl=(12, 0, 0), hr=(-3, 0, 0), hl=(-6, 0, 0)); return B.seq(H + 1.2, (0, P()), (H * 0.6, up, "o"), (H - 0.12, {**up, "by": (-56, 0, 0)}), (H, dn, "i"), (H + 0.36, dn), (H + 1.2, P()))
def g_pounce(B, H):
    """H is when it lands. It does not fly; it does not need to."""
    low = P(by=(-6, 0, 0), bp=(0, -10, 7), lo=(-6, 0, 0), ch=(10, 0, 0), nk=(12, 0, 0), hd=(-8, 0, 0), jw=(8, 0, 0), tl=(20, 0, 0), qu=0.2, fr=(9, 0, 0), fl=(7, 0, 0), hr=(7, 0, 0), hl=(5, 0, 0)); wag = lambda s: {**low, "lo": (-6, 6 * s, 0), "tl": (22, 24 * s, 0)}; go = P(by=(-26, 0, 0), bp=(0, 8, -3), lo=(12, 0, 0), ch=(-8, 0, 0), nk=(6, 0, 0), hd=(6, 0, 0), jw=(50, 0, 0), tl=(-10, 0, 0), wg=1.0, wb=-0.8, qu=0.5, fr=(19, 22, 30), fl=(16, 19, 30), hr=(-18, 4, 60), hl=(-20, 3, 60)); fall = P(by=(18, 0, 0), bp=(0, 6, -3), nk=(8, 0, 0), hd=(0, 0, 0), jw=(54, 0, 0), tl=(-34, 0, 0), wg=1.0, wb=1.0, qu=0.8, fr=(18, 8, 10), fl=(15, 8, 10), hr=(-8, 14, 60), hl=(-10, 15, 60)); hit = P(by=(10, 0, 0), bp=(0, -11, -3), ch=(12, 0, 0), nk=(2, 0, 0), hd=(-4, 0, 0), jw=(14, 0, 0), tl=(-20, 0, 0), wg=0.9, wb=-0.6, fr=(11, 0, 0), fl=(8, 0, 0), hr=(5, 0, 0), hl=(3, 0, 0)); return B.seq(H + 1.1, (0, P()), (H - 0.80, low, "o"), (H - 0.70, wag(1)), (H - 0.60, wag(-1)), (H - 0.46, low), (H - 0.32, go, "o"), (H - 0.10, fall, "io"), (H, hit, "i"), (H + 0.30, hit), (H + 1.1, P()))
def g_volley(B, H):
    """Hunched, and every one of them up. It gives itself a shake, as a dog does."""
    a = P(by=(12, 0, 0), bp=(0, -8, 2), lo=(8, 0, 0), ch=(14, 0, 0), nk=(26, 0, 0), hd=(6, 0, 0), jw=(10, 0, 0), tl=(-30, 0, 0), qu=1.0, fr=(8, 0, 0), fl=(5, 0, 0), hr=(3, 0, 0), hl=(0, 0, 0)); s = lambda k: P(by=(16, 0, 9 * k), bp=(0, -8, -4), lo=(8, 0, -10 * k), ch=(16, 0, 12 * k), nk=(30, 0, -10 * k), hd=(8, 0, -14 * k), jw=(26, 0, 0), tl=(-20, 26 * k, 0), qu=0.7, fr=(8, 0, 0), fl=(5, 0, 0), hr=(3, 0, 0), hl=(0, 0, 0)); return B.seq(H + 1.1, (0, P()), (H * 0.55, a, "o"), (H - 0.06, {**a, "bp": (0, -10, 3)}), (H, s(1), "i"), (H + 0.09, s(-1)), (H + 0.18, s(0.8)), (H + 0.27, s(-0.6)), (H + 0.4, P(qu=0.2, bp=(0, -3, 0)), "o"), (H + 1.1, P()))
def g_gust(B, H):
    """Both wings, back as far as they will go; and then forward."""
    a = P(by=(-20, 0, 0), bp=(0, 0, 5), ch=(-8, 0, 0), nk=(4, 0, 0), hd=(14, 0, 0), jw=(30, 0, 0), tl=(6, 0, 0), wg=1.0, wb=1.3, qu=0.4, fr=(7, 0, 0), fl=(4, 0, 0), hr=(5, 0, 0), hl=(2, 0, 0)); b = P(by=(6, 0, 0), bp=(0, -5, -3), ch=(8, 0, 0), nk=(6, 0, 0), hd=(-4, 0, 0), jw=(46, 0, 0), tl=(-10, 0, 0), wg=1.0, wb=-1.4, qu=0.2, fr=(9, 0, 0), fl=(6, 0, 0), hr=(-2, 0, 0), hl=(-5, 0, 0)); return B.seq(H + 1.1, (0, P()), (H * 0.6, a, "o"), (H - 0.05, {**a, "wb": 1.5}), (H + 0.06, b, "i"), (H + 0.4, b), (H + 1.1, P()))
def g_tail(B, H):
    """It turns its back on you, all in one go, and there is something at the end of that."""
    a = P(by=(4, -16, 0), bp=(0, -4, 0), nk=(4, -40, 0), hd=(0, -30, 0), jw=(16, 0, 0), tl=(-10, 60, 0), qu=0.6, fr=(6, 0, 0), fl=(3, 0, 0), hr=(2, 0, 0), hl=(-1, 0, 0)); b = P(by=(4, 0, 0), bp=(0, -5, 0), nk=(4, 30, 0), hd=(0, 20, 0), jw=(30, 0, 0), tl=(-8, -70, 0), qu=0.3, fr=(8, 0, 0), fl=(4, 0, 0), hr=(3, 0, 0), hl=(-3, 0, 0)); c = B.seq(H + 0.95, (0, P()), (H * 0.62, a, "o"), (H - 0.04, a), (H + 0.10, b, "io"), (H + 0.4, P(bp=(0, -3, 0))), (H + 0.95, P())); c.key("root", (0, Z), (H * 0.62, (0, -50, 0), "o"), (H - 0.06, (0, -56, 0)), (H + 0.22, (0, 360, 0), "o"), (H + 0.95, (0, 360, 0))); return c
def g_stare(B):
    """It sits. It looks at you. Whoever looks back is honest, and it eats those (2.5)."""
    s0 = P(by=(-34, 0, 0), bp=(0, -3.0, 7), lo=(-10, 0, 0), ch=(-2, 0, 0), nk=(20, 0, 0), hd=(20, 0, 0), jw=(2, 0, 0), tl=(24, 30, 0), qu=0.2, fr=(4, 0, 0), fl=(1, 0, 0), hr=(8, 0, 0), hl=(9, 0, 0)); s = lambda q, h=0, j=2: {**s0, "qu": q, "hd": (20 + 3 * q, 0, h), "jw": (j, 0, 0), "nk": (20 + 14 * q, 0, 0)}; c = B.seq(3.4, (0, P()), (0.5, s(0.2), "io"), (0.9, s(0.4, 10)), (1.5, s(0.7, -12, 8)), (2.1, s(1.0, 0, 18)), (2.45, s(1.1, 0, 44)), (2.9, s(1.1, 0, 44)), (3.4, P())); c.key("tail_3", (0, Z), (0.8, Z), *[(0.8 + 0.2 * i, (0, 16 * (-1) ** i, 0)) for i in range(8)], (2.6, Z), (3.4, Z)); return c
def g_bite(B, H):
    a = P(by=(-10, 0, 0), bp=(0, -7, 6), nk=(-10, 0, 0), hd=(-6, 0, 0), jw=(56, 0, 0), qu=1.0, tl=(10, 0, 0), wg=0.5, wb=0.8, fr=(6, 0, 0), fl=(4, 0, 0), hr=(7, 0, 0), hl=(5, 0, 0)); b = P(by=(10, 0, 0), bp=(0, -5, -9), ch=(8, 0, 0), nk=(16, 0, 0), hd=(-10, 0, 0), jw=(0, 0, 0), qu=0.6, tl=(-16, 0, 0), wg=0.6, wb=-0.8, fr=(13, 0, 0), fl=(10, 0, 0), hr=(-9, 0, 0), hl=(-12, 0, 0)); return B.seq(H + 1.0, (0, P()), (H * 0.6, a, "o"), (H - 0.04, a), (H, b, "i"), (H + 0.12, {**b, "hd": (-10, 0, 24)}), (H + 0.24, {**b, "hd": (-10, 0, -24)}), (H + 0.36, b), (H + 1.0, P()))
def g_duped(B):
    """Nobody is looking. Then nobody here is honest - these are friends. It lies down, rolls over, and shows you where it is soft (0.8 - 3.6)."""
    lie = P(bp=(0, -17, 2), nk=(10, 0, 0), hd=(0, 0, 0), jw=(8, 0, 0), tl=(16, 20, 0), fr=(10, 0, 0), fl=(9, 0, 0), hr=(8, 0, 0), hl=(9, 0, 0)); up = lambda i: P(by=(0, 0, 150 + 8 * (-1) ** i), bp=(0, -11.5, 0), lo=(0, 10 * (-1) ** i, 0), ch=(0, -10 * (-1) ** i, 0), nk=(-20, 14 * (-1) ** i, 0), hd=(-16, 0, 10 * (-1) ** i), jw=(34 + 10 * (i % 2), 0, 0), tl=(10, 30 * (-1) ** i, 0), qu=0.0, wg=0.0, fr=(4 + 3 * (i % 2), 30, 40), fl=(4 - 3 * (i % 2), 32, 40), hr=(-3 * (i % 2), 28, 40), hl=(3, 29, 40)); return B.seq(4.0, (0, P()), (0.35, lie, "io"), (0.8, up(0), "io"), *[(0.8 + 0.45 * i, up(i)) for i in range(1, 7)], (3.8, lie, "io"), (4.0, P()))
def g_down(B):
    back = P(by=(-20, 0, 12), bp=(0, 2, 7), nk=(-20, 0, 10), hd=(-24, 0, 14), jw=(46, 0, 0), wg=0.8, wb=0.8, qu=0.9, fr=(5, 10, 40), fl=(2, 6, 30), hr=(-3, 0, 0), hl=(-6, 0, 0)); lie = lambda i: P(by=(4, 0, 5 * (-1) ** i), bp=(0, -15, 1), ch=(8, 0, 0), nk=(20, 0, 6 * (-1) ** i), hd=(6, 0, 10 * (-1) ** i), jw=(24, 0, 0), tl=(8, 10 * (-1) ** i, 0), wg=0.6, wb=-0.5, qu=0.0, fr=(14, 0, 0), fl=(11, 0, 0), hr=(7, 0, 0), hl=(8, 0, 0)); return B.seq(4.0, (0, P()), (0.14, back, "oo"), (0.5, lie(0), "i"), *[(0.5 + 0.55 * i, lie(i)) for i in range(1, 6)], (4.0, P()))
def g_death(B):
    k = P(by=(8, 0, 3), bp=(0, -13, -1), nk=(14, 0, 0), hd=(6, 0, 6), jw=(16, 0, 0), wg=0.7, wb=-0.4, fr=(12, 0, 0), fl=(11, 0, 0), hr=(6, 0, 0), hl=(8, 0, 0)); side = P(by=(0, 0, 76), bp=(-8, -15.5, 0), lo=(0, 6, 0), ch=(4, 8, 0), nk=(10, 12, 0), hd=(6, 8, 4), jw=(30, 0, 0), tl=(6, 20, 0), wg=0.5, wb=-0.5, fr=(9, 2, 20), fl=(11, 9, 20), hr=(-5, 2, 20), hl=(-3, 8, 20)); return B.seq(3.6, (0, P()), (0.5, k, "i"), (1.3, {**k, "nk": (-18, 0, 0), "hd": (-24, 0, 0), "jw": (48, 0, 0), "qu": 1.0, "wg": 1.0, "wb": 0.9}, "io"), (2.0, k), (2.5, side, "i"), (2.62, {**side, "bp": (-8, -14.6, 0)}, "o"), (2.8, side, "i"), (3.6, side))
def g_roar(B):
    """천 개의 바늘. Up on four legs and wings; three times it shakes them into the sky (1.0, 2.4, 3.8). Then it sits down, and looks (4.9 - 7.0)."""
    a = P(by=(-22, 0, 0), bp=(0, 3, 4), ch=(-8, 0, 0), nk=(-20, 0, 0), hd=(-24, 0, 0), jw=(56, 0, 0), tl=(-20, 0, 0), wg=1.0, wb=1.0, qu=1.1, fr=(6, 0, 0), fl=(3, 0, 0), hr=(-1, 0, 0), hl=(-4, 0, 0)); b = P(by=(8, 0, 0), bp=(0, -8, 0), ch=(12, 0, 0), nk=(20, 0, 0), hd=(6, 0, 0), jw=(30, 0, 0), wg=1.0, wb=-1.2, qu=0.5, fr=(8, 0, 0), fl=(5, 0, 0), hr=(2, 0, 0), hl=(-1, 0, 0)); ks = [(0, P()), (0.5, a, "o")]
    for h in (1.0, 2.4, 3.8): ks += [(h - 0.08, a, "io"), (h, b, "i"), (h + 0.12, {**b, "ch": (12, 0, 10)}), (h + 0.24, {**b, "ch": (12, 0, -10)}), (h + 0.4, b), (h + 0.8, a, "io")]
    s = lambda q, h=0, j=2: P(by=(-34, 0, 0), bp=(0, -3.0, 7), lo=(-10, 0, 0), ch=(-2, 0, 0), nk=(20 + 14 * q, 0, 0), hd=(20 + 3 * q, 0, h), jw=(j, 0, 0), tl=(24, 30, 0), qu=q, fr=(4, 0, 0), fl=(1, 0, 0), hr=(8, 0, 0), hl=(9, 0, 0)); return B.seq(7.8, *ks[:-1], (4.9, s(0.3), "io"), (5.5, s(0.5, 10)), (6.2, s(0.8, -12, 10)), (6.9, s(1.1, 0, 40)), (7.3, s(1.1, 0, 44)), (7.8, P()))
def g_enrage(B):
    g = P(by=(8, 0, 0), bp=(0, -8, 2), ch=(14, 0, 0), nk=(28, 0, 0), hd=(20, 0, 0), jw=(8, 0, 0), tl=(24, 0, 0), qu=0.3, fr=(8, 0, 0), fl=(5, 0, 0), hr=(-1, 0, 0), hl=(-3, 0, 0)); up = P(by=(-24, 0, 0), bp=(0, 3, 4), ch=(-10, 0, 0), nk=(-24, 0, 0), hd=(-24, 0, 0), jw=(56, 0, 0), tl=(-26, 0, 0), wg=1.0, wb=0.9, qu=1.1, fr=(7, 0, 0), fl=(3, 0, 0), hr=(-3, 0, 0), hl=(-6, 0, 0)); c = B.seq(3.4, (0, P()), (0.5, g, "io"), (1.3, {**g, "bp": (0, -10, 3), "qu": 0.6}), (1.47, up, "o"), (2.6, {**up, "wb": 0.5}), (3.4, P())); return shake_(shake_(c, "chest", 5.0, 0.6, 1.4, 3.4), "head", 4.0, 1.5, 2.6, 3.4)
def g_changed(B): c = Clip(2.0, True); [c.key(n, (0, (-9, 0, 0))).wave(n, (-3, 0, 0), 1, 0.06 * i) for i, n in enumerate(("qn", "qc", "qb", "ql"))]; return c

HOLD = {"death", "enrage", "down", "drag", "duped"}
WU = {"db_dead_plain": {"lance1": 14, "lance2": 10, "mow": 16, "rear": 18, "ride": 24, "stab1": 13, "triple": 15, "sweep": 14, "forest": 16, "ram": 20},
      "db_moon_forest": {"gore1": 13, "gore2": 9, "toss": 16, "stamp": 17, "kick": 8, "leap": 18, "dash": 18, "moonshot": 34, "paw": 14},
      "qiongqi": {"claw1": 13, "claw2": 9, "maul": 18, "pounce": 22, "volley": 18, "gust": 18, "tail": 13, "bite": 9}}
def t(k, n): return WU[k][n] / 20
A_, S_, G_ = "db_dead_plain", "db_moon_forest", "qiongqi"
MOVES = {
    A_: {"idle": a_idle, "walk": a_walk, "glide": lambda B: a_walk(B, 0.62, 12.0, 8.0, (0.50, 0.70, 0.0, 0.2), (8.0, 3.4), 2.0), "lance1": lambda B: a_lance(B, t(A_, "lance1")), "lance2": lambda B: a_lance(B, t(A_, "lance2"), -0.8), "mow": lambda B: a_mow(B, t(A_, "mow")), "rear": lambda B: a_rear(B, t(A_, "rear")), "ride": lambda B: a_ride(B, t(A_, "ride")), "drag": a_drag,
         "stab1": lambda B: PM.thrust(B, t(A_, "stab1")), "triple": lambda B: PM.t_triple(B, t(A_, "triple")), "sweep": lambda B: OM.k_cut(B, t(A_, "sweep")), "forest": lambda B: PM.plant(B, t(A_, "forest")), "ram": lambda B: PM.ram(B, t(A_, "ram"), 0.55), "down": a_down, "death": HM.death, "roar": a_roar, "enrage": a_enrage, "changed": a_changed},
    S_: {"idle": s_idle, "walk": s_walk, "glide": s_trot, "gore1": lambda B: s_gore(B, t(S_, "gore1")), "gore2": lambda B: s_gore(B, t(S_, "gore2"), -1), "toss": lambda B: s_toss(B, t(S_, "toss")), "stamp": lambda B: s_stamp(B, t(S_, "stamp")), "kick": lambda B: s_kick(B, t(S_, "kick")), "leap": lambda B: s_leap(B, t(S_, "leap")), "dash": lambda B: s_dash(B, t(S_, "dash")), "moonshot": lambda B: s_moon(B, t(S_, "moonshot")), "paw": lambda B: s_paw(B, t(S_, "paw")), "down": s_down, "death": s_death, "roar": s_roar, "enrage": s_enrage, "changed": HM.still_form},
    G_: {"idle": g_idle, "walk": g_walk, "glide": g_prowl, "claw1": lambda B: g_claw(B, t(G_, "claw1")), "claw2": lambda B: g_claw(B, t(G_, "claw2"), -1), "maul": lambda B: g_maul(B, t(G_, "maul")), "pounce": lambda B: g_pounce(B, t(G_, "pounce")), "volley": lambda B: g_volley(B, t(G_, "volley")), "gust": lambda B: g_gust(B, t(G_, "gust")), "tail": lambda B: g_tail(B, t(G_, "tail")), "stare": g_stare, "bite": lambda B: g_bite(B, t(G_, "bite")), "duped": g_duped, "down": g_down, "death": g_death, "roar": g_roar, "enrage": g_enrage, "changed": g_changed}}
