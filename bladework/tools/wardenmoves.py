"""How the first of 방어 move (tools/wardens.py). Blows fall on the ticks of WU; arcania/add/bp/scripts/boss2_defs_13.js keeps the same.

The bear sits, stands and leans: he is never in a hurry, and everything he does he does with all of his weight. The lion's plates say what he means: shut he waits, open he is coming."""
import math
import numpy as np
import lancermoves as LM
from bosskit import Clip
from taowumoves import gait, P
from flurrymoves import shake_
Z = (0, 0, 0)
STAND = dict(fr=(6, 34, 50), fl=(4, 31, 50), hr=(2, 0, 0), hl=(-2, 0, 0))
# ---------------------------------------------------------------- 흑죽
def sway(c, a=2.4, n=1): [c.wave(f"gv{i}", (a * 0.7, 0, a), n, (0.1 + 0.07 * i, 0, 0.3 + 0.06 * i)) for i in range(6)]; return c
def b_idle(B): c = B.seq(4.0, (0, P()), loop=True); c.wave("body.p", (0, 0.6, 0), 1); c.wave("chest", (2.0, 0, 0), 1, 0.1); c.wave("neck", (2.4, 5, 0), 1, (0.2, 0.5, 0)); c.wave("head", (2.0, 4, 3), 1, (0.3, 0.6, 0.3)); c.wave("jaw", (5, 0, 0), 2, 0.2); return sway(c)
def b_walk(B): return sway(gait(B, 1.6, 6.4, 3.4, (0.25, 0.75, 0.0, 0.5), base=P(nk=(8, 0, 0)), roll=6), 4)
def b_trot(B): return sway(gait(B, 0.74, 8.4, 4.4, (0.0, 0.5, 0.5, 0.0), base=P(nk=(10, 0, 0)), bob=(1.8, 2), roll=5), 5, 2)
def b_swipe(B, H, s=1):
    """Half up off the ground, and the whole arm round with it."""
    R_, L_ = ("fr", "fl") if s > 0 else ("fl", "fr"); a = P(by=(-30, 20 * s, -8 * s), bp=(2.0 * s, 4, 6), lo=(-6, 0, 0), ch=(-6, 18 * s, 0), nk=(16, -24 * s, 0), hd=(10, -12 * s, 0), jw=(30, 0, 0), gr=-0.15, **{R_: (0, 34, 70), L_: (2, 8, 20)}, hr=(4, 0, 0), hl=(1, 0, 0)); b = P(by=(8, -26 * s, 7 * s), bp=(-2 * s, -6, -7), ch=(10, -24 * s, 0), nk=(2, 28 * s, 0), hd=(-4, 18 * s, 0), jw=(46, 0, 0), gr=0.25, **{R_: (19, 1, 0), L_: (3, 0, 0)}, hr=(-6, 0, 0), hl=(-9, 0, 0)); return B.seq(H + 0.9, (0, P()), (H * 0.62, a, "o"), (H - 0.04, a), (H + 0.05, b, "i"), (H + 0.32, b), (H + 0.9, P()))
def upright(k=0, q=0, j=30): return P(by=(-66 + k, 0, q), bp=(0, 12, 12), lo=(-12, 0, 0), ch=(-4, 0, 0), nk=(30, 0, 0), hd=(30, 0, 0), jw=(j, 0, 0), gr=-0.25, fr=(6, 42, 60), fl=(4, 39, 60), hr=(2, 0, 0), hl=(-3, 0, 0))
DOWN = P(by=(12, 0, 0), bp=(0, -11, -5), ch=(14, 0, 0), nk=(6, 0, 0), hd=(-4, 0, 0), jw=(22, 0, 0), gr=0.4, fr=(15, 0, 0), fl=(12, 0, 0), hr=(-3, 0, 0), hl=(-6, 0, 0))
def b_slam(B, H): return sway(B.seq(H + 1.3, (0, P()), (H * 0.58, upright(), "o"), (H - 0.14, upright(-6, 3, 44)), (H, DOWN, "i"), (H + 0.42, DOWN), (H + 1.3, P())), 1.5, 2)
def b_stomp(B, H):
    a = P(by=(-26, 0, 0), bp=(0, 3, 6), lo=(-6, 0, 0), ch=(-6, 0, 0), nk=(20, 0, 0), hd=(14, 0, 0), jw=(16, 0, 0), gr=-0.2, fr=(4, 18, 40), fl=(3, 16, 40), hr=(3, 0, 0), hl=(0, 0, 0)); return B.seq(H + 1.0, (0, P()), (H * 0.6, a, "o"), (H - 0.08, a), (H, {**DOWN, "nk": (20, 0, 0), "hd": (10, 0, 0)}, "i"), (H + 0.4, {**DOWN, "nk": (24, 0, 0)}), (H + 1.0, P()))
def b_rush(B, H, run=0.55):
    """He puts his head down. A thing that size does not turn."""
    low = P(by=(4, 0, 0), bp=(0, -7, 4), ch=(10, 0, 0), nk=(24, 0, 0), hd=(6, 0, 0), jw=(10, 0, 0), gr=0.5, fr=(4, 0, 0), fl=(2, 0, 0), hr=(4, 0, 0), hl=(1, 0, 0)); ks = [(0, P()), (H * 0.35, low, "io"), (H * 0.5, {**low, "fr": (7, 7, 30)}), (H * 0.62, {**low, "fr": (-3, 0, 0)}, "i"), (H * 0.76, {**low, "fr": (7, 7, 30)}), (H * 0.88, {**low, "fr": (-3, 0, 0)}, "i"), (H, low)]
    for i in range(1, 9): u = i / 8; k = i % 2; ks.append((H + run * u, P(by=(9 if k else -7, 0, 0), bp=(0, -3 if k else 2, -3), lo=(-8 if k else 8, 0, 0), ch=(8, 0, 0), nk=(18, 0, 0), hd=(0, 0, 0), jw=(26, 0, 0), gr=0.55, fr=(14 if k else -8, 0 if k else 5, 10), fl=(11 if k else -10, 0 if k else 4, 10), hr=(-8 if k else 13, 5 if k else 0, 10), hl=(-10 if k else 10, 4 if k else 0, 10)), "l"))
    e = H + run; return B.seq(e + 1.0, *ks, (e + 0.14, P(by=(-10, 0, 0), bp=(0, -6, 6), ch=(4, 0, 0), nk=(-4, 0, 0), jw=(30, 0, 0), gr=0.9, fr=(13, 0, 0), fl=(10, 0, 0), hr=(8, 0, 0), hl=(6, 0, 0)), "o"), (e + 0.42, P(gr=-0.2)), (e + 1.0, P()))
def b_toss(B, H):
    """He reaches round, takes hold of one with his teeth, and gives it to you."""
    a = P(by=(-12, 26, -6), bp=(3, 0, 5), ch=(-6, 34, 0), nk=(-34, 46, 0), hd=(-20, 30, 0), jw=(46, 0, 0), gr=0.5, fr=(6, 8, 20), fl=(2, 0, 0), hr=(3, 0, 0), hl=(0, 0, 0)); a2 = {**a, "jw": (4, 0, 0), "gr": 0.8}; b = P(by=(-6, -14, 4), bp=(-1, 1, -4), ch=(4, -18, 0), nk=(-16, -30, 0), hd=(-22, -20, 0), jw=(50, 0, 0), gr=-0.3, fr=(8, 0, 0), fl=(3, 0, 0), hr=(-4, 0, 0), hl=(-6, 0, 0)); return B.seq(H + 0.95, (0, P()), (H * 0.5, a, "o"), (H * 0.62, a2, "i"), (H - 0.1, {**a2, "gr": 0.2}), (H + 0.03, b, "i"), (H + 0.3, b), (H + 0.95, P()))
def b_whirl(B, H): c = LM.g_tail(B, H); return sway(c, 6, 1)
def b_pole(B, H):
    """With a whole stalk of it across his jaws: from one side of the world to the other."""
    a = P(by=(-8, 30, -6), bp=(2, 0, 4), ch=(0, 30, 0), nk=(-6, 44, 0), hd=(0, 26, 8), jw=(8, 0, 0), gr=-0.1, fr=(7, 6, 20), fl=(1, 0, 0), hr=(4, 0, 0), hl=(0, 0, 0)); b = P(by=(4, -30, 6), bp=(-2, -5, -5), ch=(6, -32, 0), nk=(8, -44, 0), hd=(4, -26, -8), jw=(8, 0, 0), gr=0.2, fr=(13, 0, 0), fl=(5, 0, 0), hr=(-5, 0, 0), hl=(-8, 0, 0)); return B.seq(H + 0.95, (0, P()), (H * 0.62, a, "o"), (H - 0.04, a), (H + 0.12, b, "io"), (H + 0.36, b), (H + 0.95, P()))
SIT = P(by=(-22, 0, 0), bp=(0, -8, 9), lo=(-12, 0, 0), ch=(16, 0, 0), nk=(34, 0, 0), hd=(16, 0, 0), jw=(2, 0, 0), gr=1.0, fr=(8, 0, 0), fl=(6, 0, 0), hr=(12, 0, 0), hl=(11, 0, 0))
def b_brace(B):
    """He sits down behind it, and pulls the grove over his head, and waits for you to be rude (0.6 - 3.8)."""
    c = B.seq(4.4, (0, P()), (0.35, P(by=(-20, 0, 0), bp=(0, 2, 6), nk=(-10, 0, 0), jw=(20, 0, 0), gr=-0.3), "o"), (0.6, SIT, "i"), (1.4, {**SIT, "nk": (30, 10, 0)}), (2.2, {**SIT, "nk": (36, -8, 0)}), (3.0, {**SIT, "nk": (28, 6, 0), "jw": (10, 0, 0)}), (3.8, SIT), (4.4, P())); return sway(c, 1.6, 4)
def b_split(B):
    """It goes along the grain, all of it at once, and he goes over on his rump with his feet in the air."""
    back = P(by=(-44, 0, 10), bp=(0, 2, 10), lo=(-10, 0, 0), nk=(-20, 0, 12), hd=(-26, 0, 14), jw=(50, 0, 0), gr=-0.8, fr=(12, 30, 60), fl=(8, 26, 60), hr=(-4, 6, 30), hl=(-6, 0, 0)); lie = lambda i: P(by=(-52, 0, 7 * (-1) ** i), bp=(0, -9, 11), lo=(-14, 4 * (-1) ** i, 0), ch=(10, 0, 0), nk=(22, 0, 12 * (-1) ** i), hd=(18, 0, 14 * (-1) ** i), jw=(26 + 6 * (i % 2), 0, 0), gr=-0.55 + 0.1 * (i % 2), fr=(14, 20 + 3 * (i % 2), 40), fl=(12, 22 - 3 * (i % 2), 40), hr=(-14, 9 + 2 * (i % 2), -30), hl=(-15, 10 - 2 * (i % 2), -30)); return sway(B.seq(4.0, (0, P()), (0.16, back, "oo"), (0.52, lie(0), "i"), *[(0.52 + 0.56 * i, lie(i)) for i in range(1, 6)], (4.0, P())), 3, 3)
def b_death(B): return LM.g_death(B)
def b_roar(B):
    """대숲 회오리. Up; down (1.0). Then he sits, and beats the ground with one hand and the other, and the whole wood goes round him (1.4 - 6.3); up again, and down (7.1)."""
    g = P(by=(-34, 0, 0), bp=(0, -4, 9), lo=(-12, 0, 0), ch=(4, 0, 0), nk=(8, 0, 0), hd=(4, 0, 0), jw=(36, 0, 0), gr=-0.1, hr=(12, 0, 0), hl=(11, 0, 0)); ks = [(0, P()), (0.55, upright(), "o"), (0.86, upright(-6, 3, 50)), (1.0, DOWN, "i"), (1.25, DOWN)]
    for i in range(11): t = 1.4 + 0.45 * i; s = (-1) ** i; ks += [(t, {**g, "by": (-34, 12 * s, 6 * s), "nk": (8, 10 * s, 0), "gr": -0.3, "fr": (8, 24 if s > 0 else 0, 40 if s > 0 else 0), "fl": (8, 0 if s > 0 else 24, 0 if s > 0 else 40)}, "o"), (t + 0.26, {**g, "bp": (0, -6, 8), "by": (-28, -4 * s, 0), "gr": 0.2, "fr": (11, 0, 0), "fl": (11, 0, 0)}, "i")]
    return sway(B.seq(8.2, *ks, (6.62, upright(), "o"), (6.96, upright(-8, -3, 54)), (7.1, DOWN, "i"), (7.5, DOWN), (8.2, P())), 5, 4)
def b_enrage(B):
    g = P(by=(8, 0, 0), bp=(0, -9, 2), ch=(14, 0, 0), nk=(30, 0, 0), hd=(20, 0, 0), jw=(6, 0, 0), gr=0.7, fr=(8, 0, 0), fl=(5, 0, 0), hr=(-1, 0, 0), hl=(-3, 0, 0)); c = B.seq(3.4, (0, P()), (0.5, g, "io"), (1.3, {**g, "bp": (0, -11, 3), "gr": 0.9}), (1.47, upright(0, 0, 56), "o"), (2.5, upright(4, 4, 50)), (3.4, P())); return shake_(shake_(c, "chest", 5.0, 0.6, 1.4, 3.4), "head", 4.0, 1.5, 2.5, 3.4)
def b_changed(B): c = Clip(2.0, True); [c.wave(f"gv{i}", (1.2, 0, 1.2), 2, 0.1 * i) for i in range(6)]; return c

# ---------------------------------------------------------------- 사자왕
def open_(B, c, *ks):
    """The plates on top of whatever else he is doing: (when, how far, ease)."""
    from wardens import RINGS
    for i, (n, *_) in enumerate(RINGS):
        for k in range(n): c.key(f"pl_{i}_{k}", *[(t, (-(72 - 12 * i) * a, 0, 0), *e) for t, a, *e in ks], late=0.02 * i)
    return c
def lash(c, a, n=1):
    for j in range(6): c.wave(f"tail_{j}", (0.25 * a, a * (0.5 + 0.09 * j), 0), n, (0.3 + j * 0.05, j * 0.09, 0))
    return c
def l_idle(B): c = B.seq(3.8, (0, P()), loop=True); c.wave("body.p", (0, 0.5, 0), 1); c.wave("chest", (1.8, 0, 0), 1, 0.1); c.wave("neck", (2.0, 5, 0), 1, (0.2, 0.5, 0)); c.wave("head", (2.0, 3, 1), 1, (0.3, 0.6, 0.3)); c.wave("jaw", (4, 0, 0), 2, 0.2); open_(B, c, (0, 0.05), (1.9, 0.16, "io"), (3.8, 0.05, "io")); return lash(c, 9)
def l_walk(B): return lash(gait(B, 1.4, 7.4, 3.4, (0.25, 0.75, 0.0, 0.5), base=P(nk=(-2, 0, 0)), roll=4), 9)
def l_trot(B): return lash(gait(B, 0.66, 9.4, 4.8, (0.0, 0.5, 0.5, 0.0), base=P(bp=(0, -3, 0), nk=(6, 0, 0), mo=0.2), bob=(1.4, 2)), 7)
def l_claw(B, H, s=1): return open_(B, LM.g_claw(B, H, s), (0, 0), (H * 0.6, 0.35, "o"), (H, 0.1, "i"), (H + 0.85, 0))
def l_maul(B, H): return open_(B, LM.g_maul(B, H), (0, 0), (H * 0.6, 0.9, "o"), (H - 0.08, 0.9), (H + 0.06, 0.1, "i"), (H + 1.2, 0))
def l_pounce(B, H): return open_(B, LM.g_pounce(B, H), (0, 0), (H - 0.5, 0.0), (H - 0.28, 0.9, "o"), (H, 0.7), (H + 0.3, 0.2), (H + 1.1, 0))
def l_tail(B, H): return LM.g_tail(B, H)
def l_rush(B, H): return open_(B, b_rush(B, H, 0.5), (0, 0), (H * 0.5, 1.15, "o"), (H + 0.6, 1.15), (H + 1.2, 0, "io"))
def l_throw(B, H):
    """Everything on his neck stands up; and he shakes himself, once, all the way through - and it is gone."""
    a = P(by=(10, 0, 0), bp=(0, -8, 3), ch=(12, 0, 0), nk=(30, 0, 0), hd=(10, 0, 0), jw=(12, 0, 0), tl=(0, 0, 0), fr=(8, 0, 0), fl=(5, 0, 0), hr=(3, 0, 0), hl=(0, 0, 0)); s = lambda k: P(by=(0, 0, 10 * k), bp=(0, -3, -3), ch=(0, 0, 14 * k), nk=(-8, 0, 26 * k), hd=(-10, 0, 20 * k), jw=(48, 0, 0), tl=(-10, 30 * k, 0), fr=(8, 0, 0), fl=(5, 0, 0), hr=(2, 0, 0), hl=(-1, 0, 0)); c = B.seq(H + 1.0, (0, P()), (H * 0.6, a, "o"), (H - 0.1, {**a, "bp": (0, -10, 4)}), (H, s(1), "i"), (H + 0.1, s(-1)), (H + 0.2, s(0.7)), (H + 0.32, P(nk=(-14, 0, 0), hd=(-12, 0, 0), jw=(40, 0, 0)), "o"), (H + 1.0, P())); return open_(B, c, (0, 0), (H * 0.6, 1.0, "o"), (H, 1.3, "i"), (H + 0.4, 0.4), (H + 1.0, 0))
CRY = P(by=(-18, 0, 0), bp=(0, 2, 4), ch=(-8, 0, 0), nk=(-22, 0, 0), hd=(-20, 0, 0), jw=(58, 0, 0), tl=(-16, 0, 0), fr=(5, 0, 0), fl=(2, 0, 0), hr=(-1, 0, 0), hl=(-4, 0, 0))
def l_call(B, H):
    """Head back. They hear him, wherever they are; he stands and takes them (H + 0.55)."""
    a = P(by=(6, 0, 0), bp=(0, -5, 2), ch=(8, 0, 0), nk=(18, 0, 0), hd=(12, 0, 0), jw=(6, 0, 0)); jolt = P(by=(-4, 0, 0), bp=(0, -5, 6), ch=(4, 0, 0), nk=(2, 0, 0), hd=(8, 0, 0), jw=(8, 0, 0), fr=(8, 0, 0), fl=(5, 0, 0), hr=(5, 0, 0), hl=(3, 0, 0)); return open_(B, shake_(B.seq(H + 1.3, (0, P()), (H * 0.45, a, "io"), (H, CRY, "o"), (H + 0.5, CRY), (H + 0.62, jolt, "o"), (H + 1.3, P())), "head", 3.0, H, H + 0.5, H + 1.3), (0, 0.9), (H + 0.55, 0.9), (H + 0.72, 0, "i"), (H + 1.3, 0))
def l_bellow(B, H):
    """Not at you: through you."""
    a = P(by=(-14, 0, 0), bp=(0, 0, 6), ch=(-6, 0, 0), nk=(-24, 0, 0), hd=(-10, 0, 0), jw=(16, 0, 0), fr=(4, 0, 0), fl=(1, 0, 0), hr=(5, 0, 0), hl=(2, 0, 0)); b = P(by=(6, 0, 0), bp=(0, -5, -4), ch=(8, 0, 0), nk=(4, 0, 0), hd=(-6, 0, 0), jw=(60, 0, 0), tl=(-10, 0, 0), fr=(12, 0, 0), fl=(9, 0, 0), hr=(-3, 0, 0), hl=(-6, 0, 0)); return open_(B, shake_(B.seq(H + 1.2, (0, P()), (H * 0.7, a, "o"), (H - 0.06, a), (H + 0.04, b, "i"), (H + 0.6, b), (H + 1.2, P())), "head", 4.0, H, H + 0.6, H + 1.2), (0, 0), (H * 0.7, 0.2, "io"), (H + 0.04, 1.2, "i"), (H + 0.6, 1.2), (H + 1.2, 0))
def l_down(B):
    """What came home went in. He goes down on his chest, and the plates hang."""
    return open_(B, LM.g_down(B), (0, 0), (0.14, 1.1, "oo"), (0.5, 0.2, "i"), (3.6, 0.2), (4.0, 0))
def l_death(B): return open_(B, LM.g_death(B), (0, 0), (1.3, 1.1, "io"), (2.0, 0.3), (2.5, 0.9, "i"), (3.6, 0.9))
def l_roar(B):
    """왕의 갈기. Three times he lets them go, all the way round, and three times they come back to him (1.0, 2.9, 4.8)."""
    ks = [(0, P())]; o = [(0, 0)]; s = lambda k: P(by=(-4, 0, 9 * k), bp=(0, -3, 0), ch=(0, 0, 12 * k), nk=(-14, 0, 22 * k), hd=(-12, 0, 16 * k), jw=(54, 0, 0), tl=(-10, 24 * k, 0), fr=(7, 0, 0), fl=(4, 0, 0), hr=(1, 0, 0), hl=(-2, 0, 0)); a = P(by=(10, 0, 0), bp=(0, -9, 3), ch=(12, 0, 0), nk=(30, 0, 0), hd=(12, 0, 0), jw=(8, 0, 0), fr=(8, 0, 0), fl=(5, 0, 0), hr=(3, 0, 0), hl=(0, 0, 0))
    for h in (1.0, 2.9, 4.8): ks += [(h - 0.45, a, "io"), (h - 0.06, a), (h, s(1), "i"), (h + 0.1, s(-1)), (h + 0.2, s(0.6)), (h + 0.4, CRY, "o"), (h + 1.1, CRY)]; o += [(h - 0.45, 0.3), (h, 1.3, "i"), (h + 0.3, 1.0), (h + 1.3, 1.0), (h + 1.42, 0, "i")]
    return open_(B, B.seq(7.6, *ks, (6.6, P(bp=(0, -6, 0), nk=(20, 0, 0), hd=(12, 0, 0), jw=(20, 0, 0)), "io"), (7.6, P())), *o, (7.6, 0))
def l_enrage(B):
    g = P(by=(8, 0, 0), bp=(0, -8, 2), ch=(14, 0, 0), nk=(28, 0, 0), hd=(20, 0, 0), jw=(8, 0, 0), tl=(24, 0, 0), fr=(8, 0, 0), fl=(5, 0, 0), hr=(-1, 0, 0), hl=(-3, 0, 0)); c = B.seq(3.4, (0, P()), (0.5, g, "io"), (1.3, {**g, "bp": (0, -10, 3)}), (1.47, CRY, "o"), (2.6, CRY), (3.4, P())); return open_(B, shake_(shake_(c, "chest", 5.0, 0.6, 1.4, 3.4), "head", 4.0, 1.5, 2.6, 3.4), (0, 0), (1.3, 0.0), (1.47, 1.3, "o"), (2.6, 1.1), (3.4, 0))
def l_changed(B):
    from wardens import RINGS
    c = Clip(2.0, True); [c.key(f"pl_{i}_{k}", (0, (-(72 - 12 * i) * 0.45, 0, 0))) for i, (n, *_) in enumerate(RINGS) for k in range(n)]; return c

HOLD = {"death", "enrage", "down", "split", "brace"}
WU = {"db_bamboo": {"swipe1": 14, "swipe2": 10, "slam": 20, "stomp": 16, "rush": 20, "toss": 16, "whirl": 14, "pole": 15},
      "db_spare_lion": {"claw1": 12, "claw2": 9, "maul": 17, "pounce": 20, "rush": 18, "tail": 12, "throw": 20, "call": 18, "bellow": 22}}
def t(k, n): return WU[k][n] / 20
B_, L_ = "db_bamboo", "db_spare_lion"
MOVES = {
    B_: {"idle": b_idle, "walk": b_walk, "glide": b_trot, "swipe1": lambda B: b_swipe(B, t(B_, "swipe1")), "swipe2": lambda B: b_swipe(B, t(B_, "swipe2"), -1), "slam": lambda B: b_slam(B, t(B_, "slam")), "stomp": lambda B: b_stomp(B, t(B_, "stomp")), "rush": lambda B: b_rush(B, t(B_, "rush")), "toss": lambda B: b_toss(B, t(B_, "toss")), "whirl": lambda B: b_whirl(B, t(B_, "whirl")), "pole": lambda B: b_pole(B, t(B_, "pole")), "brace": b_brace, "split": b_split, "death": b_death, "roar": b_roar, "enrage": b_enrage, "changed": b_changed},
    L_: {"idle": l_idle, "walk": l_walk, "glide": l_trot, "claw1": lambda B: l_claw(B, t(L_, "claw1")), "claw2": lambda B: l_claw(B, t(L_, "claw2"), -1), "maul": lambda B: l_maul(B, t(L_, "maul")), "pounce": lambda B: l_pounce(B, t(L_, "pounce")), "rush": lambda B: l_rush(B, t(L_, "rush")), "tail": lambda B: l_tail(B, t(L_, "tail")), "throw": lambda B: l_throw(B, t(L_, "throw")), "call": lambda B: l_call(B, t(L_, "call")), "bellow": lambda B: l_bellow(B, t(L_, "bellow")), "down": l_down, "death": l_death, "roar": l_roar, "enrage": l_enrage, "changed": l_changed}}
