"""How the first of 관통 move (tools/pierce.py). A thrust is told by its point: `at` sets the wrist so that whatever is held goes where it is told to. Blows fall on the ticks of WU; arcania/add/bp/scripts/boss2_defs_11.js keeps the same."""
import math
import numpy as np
from bosskit import A
import heavymoves as HM, flurrymoves as FM, oathmoves as OM
from heavymoves import P, UP, idle, walk, still_form
from flurrymoves import shake_
Z = (0, 0, 0)
def at(p, up=0.0, sd="r"):
    """The wrist that points it `up` degrees above level, whatever the back and the arm are doing."""
    k = "a" + sd; q = lambda n: p.get(n, Z)[0]; sh, el, wr, fi = p[k]; return {**p, k: (sh, el, (-up - (q("by") + q("sp") + q("ch") + sh[0] - el), wr[1]), fi)}
def thrust(B, H, L=None, deep=1.0, low=0.0, hold=0.28, both=True, lead="l"):
    """Drawn back past the hip, the eye along the shaft; then all of it out, and the back foot with it."""
    a = at(P(by=(0, 24, 0), bp=(0, -3.0, 4.0 * deep), sp=(8, 16, 0), ch=(4, 10, 0), nk=(-4, -22, 0), hd=(-6, -26, 0), ar=((34, -16, 0), 78, (0, 0), 1.0), al=((-72, 34, 0), 24, (0, 0), 1.0) if both else B.st["al"], fr=(-9, 0, 0), fl=(9, 0, 0)), 2); b = at(P(by=(0, -14, 0), bp=(0, -5.4 * min(1, deep), -7.0 * deep), sp=(22, -14, 0), ch=(12, -10, 0), nk=(-14, 16, 0), hd=(-16, 20, 0), jw=(18, 0, 0), ar=((-96, 14, 0), 2, (0, 0), 1.0), al=((30, -30, 0), 40, (0, 0), 1.0) if both else B.st["al"], fr=(-12, 0, 22), fl=(15, 0, 0)), low); return B.seq(L or H + 0.9, (0, P()), (H * 0.62, a, "o"), (H - 0.03, a), (H + 0.05, b, "i"), (H + hold, b), (L or H + 0.9, P()))
def plant(B, H, L=None):
    """The butt of it on the ground, once."""
    a = at(P(by=(0, 6, 0), bp=(0, 1.0, 0.6), sp=(-6, 0, 0), ch=(-8, 0, 0), nk=(-2, 0, 0), hd=(-6, 0, 0), ar=((-128, -10, 0), 36, (0, 0), 1.0), fr=(-5, 0, 0), fl=(5, 0, 0)), 88); b = at(P(bp=(0, -3.6, -0.6), sp=(10, 0, 0), ch=(8, 0, 0), nk=(-4, 0, 0), hd=(-14, 0, 0), jw=(30, 0, 0), ar=((-58, -8, 0), 40, (0, 0), 1.0), fr=(-6, 0, 0), fl=(7, 0, 0)), 88); return B.seq(L or H + 1.0, (0, P()), (H * 0.6, a, "o"), (H - 0.05, a), (H, b, "i"), (H + 0.5, b), (L or H + 1.0, P()))
def down(B):
    """As the heavy ones go down - but with the face up: he is getting his breath, and looking for you."""
    k = P(bp=(0, -8.4, 1.0), hp=(6, 0, 0), sp=(26, 0, 7), ch=(16, 0, 0), nk=(-12, 0, -5), hd=(-14, 6, -7), jw=(18, 0, 0), ar=((-44, 4, 0), 20, (30, 0), 0.6), al=((-46, 2, 0), 14, (-10, 0), 0.1), fr=(-9, 0, 46), fl=(8, 0, 0)); return B.seq(4.0, (0, P()), (0.16, P(bp=(0, -1, 4), sp=(-16, 0, 6), ch=(-10, 0, 0), hd=(-14, 0, 12), jw=(26, 0, 0), ar=((-30, -70, 0), 20, (0, 0), 0.4), al=((-30, -70, 0), 20, (0, 0), 0.1), fr=(-6, 0, 0)), "o"), (0.6, {**k, "bp": (0, -9.6, 1.0), "nk": (4, 0, -5), "hd": (8, 0, -7)}, "i"), (0.9, k, "io"), *[(0.8 + 0.8 * i, {**k, "sp": (29 if i % 2 else 26, 0, 7), "ch": (20 if i % 2 else 16, 0, 0), "hd": (-20 if i % 2 else -14, 6 - 5 * i, -7)}, "io") for i in range(1, 5)])
def ram(B, H, run=0.45):
    """The point down, the shoulder behind it, and he does not steer."""
    a = at(P(by=(0, 20, 0), bp=(0, -5.0, 4.0), sp=(18, 16, 0), ch=(8, 8, 0), nk=(-12, -18, 0), hd=(-14, -20, 0), ar=((22, -14, 0), 70, (0, 0), 1.0), al=((-60, 36, 0), 40, (0, 0), 1.0), fr=(-10, 0, 0), fl=(8, 0, 0)), -2); b = at(P(by=(6, -6, 0), bp=(0, -5.6, -4.6), sp=(26, -8, 0), ch=(12, -8, 0), nk=(-18, 8, 0), hd=(-18, 10, 0), jw=(30, 0, 0), ar=((-70, 14, 0), 20, (0, 0), 1.0), al=((-70, 34, 0), 40, (0, 0), 1.0), fr=(-12, 2, 34), fl=(13, 0, 0)), -4); c = {**b, "fr": (13, 0, 0), "fl": (-12, 2, 34), "by": (6, 4, 0)}; n = max(1, round(run / 0.18)); ks = [(H + 0.05 + run * i / n, b if i % 2 == 0 else c, "io") for i in range(n + 1)]; return B.seq(H + run + 0.95, (0, P()), (H * 0.55, a, "o"), (H - 0.03, a), *ks, (H + run + 0.3, ks[-1][1]), (H + run + 0.95, P()))
# ---------------------------------------------------------------- 갓파 대왕
def w_bow(B):
    """인사. Heels together, the spear out of the way, and down - not far: he is a king. Then he waits (0.7 - 2.6) to see whether you know how."""
    up = at(P(by=(0, 0, 0), bp=(0, 0.4, 0), sp=(-2, 0, 0), ch=(-2, 0, 0), nk=(0, 0, 0), hd=(0, 0, 0), ar=((-30, -34, 0), 40, (0, 0), 1.0), al=((-50, -20, 0), 90, (10, 0), 1.0), fr=(0, 0, 0), fl=(0, 0, 0)), 84); dn = at({**up, "sp": (15, 0, 0), "ch": (10, 0, 0), "nk": (4, 0, 0), "hd": (2, 0, 0)}, 84); return B.seq(3.0, (0, P()), (0.35, up, "io"), (0.7, dn, "io"), (2.55, {**dn, "hd": (-4, 6, 4)}), (3.0, P()))
def w_spill(B):
    """You bowed; so he bows, properly. Out it goes (0.55). Then he is on his knees, feeling about for it."""
    up = at(P(by=(0, 0, 0), bp=(0, 0.4, 0.4), sp=(-4, 0, 0), ch=(-2, 0, 0), hd=(0, 0, 0), ar=((-30, -34, 0), 40, (0, 0), 1.0), al=((-50, -20, 0), 90, (10, 0), 1.0), fr=(0, 0, 0), fl=(0, 0, 0)), 84); deep = at(P(by=(0, 0, 0), bp=(0, -2.0, 4.0), sp=(48, 0, 0), ch=(30, 0, 0), nk=(16, 0, 0), hd=(20, 0, 0), ar=((-30, -40, 0), 30, (0, 0), 1.0), al=((-30, -30, 0), 60, (0, 0), 1.0), fr=(0, 0, 0), fl=(0, 0, 0)), 60); k = dict(by=(0, 0, 0), sp=(30, 0, 0), ch=(20, 0, 0), nk=(4, 0, 0), hd=(6, 0, 0), jw=(26, 0, 0), fr=(-9, 0, 50), fl=(-6, 0, 50)); l = P(**k, bp=(0, -8.6, 0), ar=((-74, 20, 0), 10, (40, 0), 0.6), al=((-150, 30, 0), 80, (0, 0), 0.3)); r = P(**{**k, "ch": (24, 14, 0), "hd": (10, -16, 6)}, bp=(0, -8.8, 0), ar=((-60, -24, 0), 10, (40, 0), 0.6), al=((-80, -10, 0), 16, (40, 0), 0.2)); ks = [(1.0 + 0.45 * i, l if i % 2 else r, "io") for i in range(6)]; c = B.seq(4.0, (0, P()), (0.2, up, "io"), (0.5, deep, "i"), (0.8, deep), *ks, (4.0, P())); c.key("p1_water.p", (0, Z), (0.5, Z), (0.56, (0, -5, 0)), (3.7, (0, -5, 0)), (4.0, Z))
    for n in ("wchest", "whip", "wcrown", "warm_r", "warm_l", "wsh_r", "wsh_l"): c.key(f"p2_{n}.p", (0, Z), (0.5, Z), (0.95, (0, -64, 0), "i"), (3.6, (0, -64, 0)), (3.95, Z, "o"), (4.0, Z))                 # (what stood on him lets go too)
    return c
def w_roar(B):
    """호수 해일. The spear goes round over his head, and what is behind the horizon gets up: 1.2, 2.7, 4.2, 5.7 it is let go."""
    a = at(P(bp=(0, 0.4, 0.6), sp=(-8, 0, 0), ch=(-10, 0, 0), nk=(-4, 0, 0), hd=(-12, 0, 0), jw=(34, 0, 0), ar=((-166, -10, 0), 20, (0, 0), 1.0), al=((-120, -40, 0), 40, (0, 0), 1.0), fr=(-6, 0, 0), fl=(6, 0, 0)), 20); ks = [(0, P()), (0.7, a, "io")]
    for i, h in enumerate((1.2, 2.7, 4.2, 5.7)): s = 1 if i % 2 else -1; b = at(P(by=(0, 14 * s, 0), bp=(0, -4.0, -3.4), sp=(24, 8 * s, 0), ch=(12, 8 * s, 0), nk=(-12, -10 * s, 0), hd=(-16, -14 * s, 0), jw=(40, 0, 0), ar=((-90, 6, 0), 6, (0, 0), 1.0), al=((-70, -50, 0), 20, (0, 0), 1.0), fr=(-9, 0, 14), fl=(11, 0, 0)), -6); ks += [(h - 0.12, {**a, "by": (0, -16 * s, 0)}, "io"), (h, b, "i"), (h + 0.4, b), (h + 0.9, a, "io")]
    return B.seq(7.4, *ks, (7.4, P()))
def w_enrage(B):
    """Somebody has cracked it. Both hands to his head; and it does not fall, it climbs down him (1.45)."""
    h = P(bp=(0, -5.0, 1), sp=(26, 0, 0), ch=(18, 0, 0), nk=(8, 0, 0), hd=(12, 0, 0), jw=(20, 0, 0), ar=((-150, 20, 0), 100, (0, 0), 1.0), al=((-150, 26, 0), 100, (0, 0), 0.3), fr=(-7, 0, 0), fl=(7, 0, 0)); o = at(P(bp=(0, 0.6, 0.6), sp=(-14, 0, 0), ch=(-14, 0, 0), nk=(-6, 0, 0), hd=(-18, 0, 0), jw=(44, 0, 0), ar=((-80, -70, 0), 14, (0, 0), 1.0), al=((-80, -70, 0), 14, (0, 0), 1.0), fr=(-7, 0, 0), fl=(7, 0, 0)), 30); return shake_(B.seq(3.4, (0, P()), (0.35, h, "io"), (1.38, h), (1.52, o, "i"), (2.6, o), (3.4, P())), "head", 4.0, 0.4, 1.4, 3.4)
# ---------------------------------------------------------------- 테라코타 거신 병사
def t_triple(B, H):
    """Three on one breath (H, +0.4, +0.8), and the last goes in to the hand."""
    a = thrust(B, H); r = at(P(by=(0, 18, 0), bp=(0, -3.4, 1.0), sp=(12, 10, 0), ch=(6, 8, 0), nk=(-6, -16, 0), hd=(-10, -18, 0), ar=((20, -14, 0), 72, (0, 0), 1.0), al=((-70, 34, 0), 30, (0, 0), 1.0), fr=(-9, 0, 0), fl=(12, 0, 0)), 0); b = at(P(by=(0, -14, 0), bp=(0, -5.0, -5.4), sp=(20, -14, 0), ch=(12, -10, 0), nk=(-14, 16, 0), hd=(-16, 20, 0), jw=(16, 0, 0), ar=((-96, 14, 0), 2, (0, 0), 1.0), al=((30, -30, 0), 40, (0, 0), 1.0), fr=(-11, 0, 16), fl=(14, 0, 0)), 0); c = at({**b, "bp": (0, -7.6, -8.4), "sp": (30, -16, 0), "fr": (-14, 0, 30), "fl": (16, 0, 0)}, -4); return B.seq(H + 1.8, (0, P()), (H * 0.6, {**r, "bp": (0, -3, 4)}, "o"), (H - 0.03, r), (H + 0.04, b, "i"), (H + 0.12, b), (H + 0.30, r, "io"), (H + 0.44, b, "i"), (H + 0.52, b), (H + 0.68, {**r, "bp": (0, -4, 3)}, "io"), (H + 0.84, c, "i"), (H + 1.25, c), (H + 1.8, P()))
def t_roar(B):
    """흙의 진법. He gives the time with the butt of the spear: a rank gets up for each (1.0 2.2 3.4 4.6), and marches. The fifth is his own (7.0)."""
    ks = [(0, P())]; up = at(P(by=(0, 6, 0), bp=(0, 1.0, 0.6), sp=(-6, 0, 0), ch=(-8, 0, 0), hd=(-8, 0, 0), jw=(6, 0, 0), ar=((-128, -10, 0), 36, (0, 0), 1.0), al=((-100, -30, 0), 60, (0, 0), 0.2), fr=(-5, 0, 0), fl=(5, 0, 0)), 88); dn = at(P(bp=(0, -3.6, -0.6), sp=(10, 0, 0), ch=(8, 0, 0), nk=(-4, 0, 0), hd=(-14, 0, 0), jw=(34, 0, 0), ar=((-58, -8, 0), 40, (0, 0), 1.0), al=((-80, -30, 0), 10, (0, 0), 0.0), fr=(-6, 0, 0), fl=(7, 0, 0)), 88)
    for h in (1.0, 2.2, 3.4, 4.6): ks += [(h - 0.35, up, "io"), (h, dn, "i"), (h + 0.5, dn)]
    hi = P(bp=(0, 2.0, 3.0), sp=(-18, 0, 0), ch=(-14, 0, 0), hd=(4, 0, 0), jw=(30, 0, 0), ar=((-170, 14, 0), 40, (-70, 0), 1.0), al=((-170, 26, 0), 50, (0, 0), 1.0), fr=(-7, 0, 0), fl=(7, 0, 0)); st = at(P(bp=(0, -9.4, -4.6), sp=(40, 0, 0), ch=(22, 0, 0), nk=(-18, 0, 0), hd=(-22, 0, 0), jw=(40, 0, 0), ar=((-70, 20, 0), 20, (0, 0), 1.0), al=((-70, 30, 0), 24, (0, 0), 1.0), fr=(-13, 0, 26), fl=(13, 0, 0)), -52); return B.seq(8.6, *ks, (6.1, hi, "io"), (6.9, hi), (7.0, st, "i"), (7.7, st), (8.6, P()))
def t_enrage(B):
    """He beats on his own chest till it breaks (1.45)."""
    ks = [(0, P())]; f = lambda s: P(by=(0, 8 * s, 0), bp=(0, -3.0, 0), sp=(12, 8 * s, 0), ch=(8, 6 * s, 0), hd=(-4, -8 * s, 0), jw=(14, 0, 0), ar=((-60, 40 if s < 0 else -30, 0), 118, (0, 0), 1.0), al=((-60, 40 if s > 0 else -30, 0), 118, (0, 0), 1.0), fr=(-7, 0, 0), fl=(7, 0, 0)); ks += [(0.35 + 0.27 * i, f((-1) ** i), "i") for i in range(5)]; o = P(bp=(0, 0.4, 1), sp=(-16, 0, 0), ch=(-16, 0, 0), nk=(-6, 0, 0), hd=(-20, 0, 0), jw=(40, 0, 0), ar=((-60, -80, 0), 20, (0, 0), 1.0), al=((-60, -80, 0), 20, (0, 0), 0.2), fr=(-8, 0, 0), fl=(8, 0, 0)); return B.seq(3.4, *ks, (1.54, o, "i"), (2.6, o), (3.4, P()))
PARTS = ["hips", "spine", "chest", "neck", "head", "clav_r", "clav_l", "arm_r", "arm_l", "fore_r", "fore_l", "hand_r", "hand_l", "thigh_r", "thigh_l", "shin_r", "shin_l", "foot_r", "foot_l"]; NBITS = 12
def t_fist(B, H):
    """주먹 날리기. The left arm comes up level (H); what is below the elbow goes on without him - out by H + 0.6, a moment there, and home the way it went (H + 0.85 - H + 1.4)."""
    a = P(by=(0, 0, 0), bp=(0, -2.4, 3.0), sp=(0, 0, 0), ch=(0, 0, 0), nk=(0, 0, 0), hd=(-4, 0, 0), ar=((-20, -40, 0), 40, (60, 0), 1.0), al=((-78, 0, 0), 60, (0, 0), 1.0), fr=(-9, 0, 0), fl=(8, 0, 0)); b = {**a, "bp": (0, -4.6, -2.6), "al": ((-78, 0, 0), 0, (0, 0), 1.0), "jw": (24, 0, 0), "fl": (13, 0, 0)}; L = H + 2.0
    c = B.seq(L, (0, P()), (H * 0.6, a, "io"), (H - 0.06, a), (H, b, "i"), (H + 1.45, b), (H + 1.52, {**b, "bp": (0, -3.4, 2.0)}, "o"), (L, P())); c.key("fore_l.p", (0, Z), (H - 0.03, Z), (H + 0.6, (0, -196, 0), "o"), (H + 0.85, (0, -196, 0)), (H + 1.4, Z, "i"), (L, Z)); c.key("fore_l", (0, Z), (H, Z), (H + 0.6, (0, 720, 0), "o"), (H + 0.85, (0, 720, 0)), (H + 1.4, (0, 1440, 0), "i"), (L, (0, 1440, 0), "l")); return c
SCAT = dict(go=0.8, heap=2.3, up=2.8, back=3.3)                     # (he lets go; the pieces get up; they are over the place; he is whole again, and lands)
def t_scatter(B, H):
    """흩어지기. He lets go of himself (H). A heap of pots and a burning heart (to 2.3); then all of it gets up, goes round, and comes together somewhere else (3.3)."""
    a = P(bp=(0, 1.0, 0), sp=(-6, 0, 0), ch=(-10, 0, 0), hd=(-10, 0, 0), jw=(30, 0, 0), ar=((-60, -80, 0), 10, (0, 0), 1.0), al=((-60, -80, 0), 10, (0, 0), 0.2), fr=(-6, 0, 0), fl=(6, 0, 0)); hit = P(bp=(0, -4.6, 0), sp=(22, 0, 0), ch=(12, 0, 0), nk=(-12, 0, 0), hd=(-14, 0, 0), jw=(34, 0, 0), ar=((-30, -44, 0), 26, (20, 0), 1.0), al=((-30, -44, 0), 26, (0, 0), 0.6), fr=(-8, 0, 0), fl=(9, 0, 0)); return B.seq(4.3, (0, P()), (0.5, a, "io"), (H, a), (2.8, P()), (3.24, a), (3.3, hit, "i"), (3.6, hit), (4.3, P()))
def loose(c, R, n):
    """Fired clay, and no string through it: every piece of him hangs a hand's breadth from the next, and each keeps its own time. In 흩어지기, and when he falls, they let go altogether."""
    from pierce import BITS
    T = c.T; L = c.L; add = lambda ch, v: c.C.__setitem__(ch, c.C.get(ch, np.zeros((len(T), 3))) + v)
    if n == "changed": return c
    if n == "death" or n == "down": k = np.interp(T, [0, 0.35, 0.6], [1, 1, 0.0])
    elif n == "scatter": k = np.interp(T, [0, 0.8, 0.9, 3.2, 3.3, 3.6], [1, 1.6, 0, 0, 0, 1])
    else: k = np.ones(len(T))
    bob = lambda amp, ph, times=1: np.sin(2 * np.pi * (T / L * times - ph))[:, None] * A(*amp); m = max(1, round(L / 4)) if c.loop else L / 4; K = k[:, None]
    for i, (b, off, amp) in enumerate((("clav_r", (-1.6, 0.6, 0), (0.5, 0.5, 0)), ("clav_l", (1.6, 0.6, 0), (0.5, 0.5, 0)), ("fore_r", (0, -2.2, 0), (0.3, 0.5, 0.3)), ("fore_l", (0, -2.8, 0), (0.4, 0.8, 0.4)), ("hand_r", (0, -1.2, 0), (0, 0.3, 0)), ("hand_l", (0, -1.8, 0), (0.3, 0.6, 0.3)), ("chest", (0, 1.6, 0), (0, 0.5, 0)), ("neck", (0, 1.4, 0), (0, 0.4, 0)), ("head", (0, 2.4, 0), (0.4, 0.8, 0.3)))): add(b + ".p", K * (A(*off) * 1.8 + bob(amp, 0.13 * i, m) * 1.4))
    for row in range(5): add(f"p1_m{row}f.p", K * (A(0, 0, -2.8) + bob((0, 0.3, 1.1), 0.1 * row, m))); add(f"p1_m{row}b.p", K * (A(0, 0, 1.8) + bob((0, 0.3, 1.0), 0.1 * row + 0.4, m)))
    for s, q in (("r", -1), ("l", 1)): add(f"p1_shoulder_{s}.p", K * (A(3.0 * q, 3.0, 0) + bob((0.6 * q, 0.9, 0), 0.3, m)))
    r = np.random.default_rng(5); hit = {"stomp": 0.8, "enrage": 1.45, "rank": 0.8, "charge": 1.0, "fist": 0.7}.get(n)
    for i in range(NBITS):
        x, y, z = BITS[i][:3]; p, q = i * 0.17, 1 + i % 2; v = K * bob((1.6, 3.0, 1.6), p, m); w = K * bob((16, 26, 12), p + 0.2, m)
        if hit: u = np.clip((T - hit) / 0.9, 0, 1); s = np.sin(np.pi * u) * (1 - u) * 2; v = v + s[:, None] * A(x, 12, z) * 0.7; w = w + (360 * (1 - (1 - u) ** 3))[:, None] * A(0, 1, 0) * (T[-1] > hit + 0.9)
        if n in ("death", "down"): f = np.clip((T - 0.3 - 0.03 * i) / 0.45, 0, 1) ** 2; by = c.C["body.p"][:, 1]; v = v + f[:, None] * A(0, 1, 0) * (3 - y - 0 * by)[:, None]; w = w + f[:, None] * A(70, 0, 40)
        add(f"bit{i}.p", v); add(f"bit{i}", w)
    return scatter_(c, R, r) if n == "scatter" else c
def scatter_(c, R, r):
    """Each piece on its own way through the world, worked back into the bones: down in a heap round the heart, up, about, and home."""
    from coil3d import euler
    from titans import flip
    T = c.T; n = len(T); go, heap, up, back = (SCAT[k] for k in ("go", "heap", "up", "back")); names = PARTS + [f"bit{i}" for i in range(NBITS)] + ["spear", "heart"]; way = {}; size = {"chest": 9, "hips": 5, "spine": 5, "head": 7, "spear": 2.5, "clav_r": 5, "clav_l": 5}
    for i, b in enumerate(names):
        a = 2 * np.pi * (i * 0.618 % 1); d = r.uniform(12, 34); way[b] = (a, d, r.uniform(-1, 1, 3) * A(70, 160, 70), r.uniform(26, 40), r.uniform(14, 92), i * 0.012)
    way["heart"] = (0, 0, A(0, 0, 0), 0, 44, 0); way["chest"] = (0.4, 9, A(64, 30, 0), 20, 40, 0); way["head"] = (3.3, 20, A(-20, 40, 50), 24, 70, 0.0); way["spear"] = (1.9, 30, A(0, 60, 0), 34, 60, 0)
    poses = [c.pose(float(t)) for t in T]; F0 = [R.fk(p) for p in poses]; order = [b for b in R.bones if b in names]; out = {b: (np.zeros((n, 3)), np.zeros((n, 3))) for b in order}
    from titans import _rot
    for k, t in enumerate(T):
        if t <= go or t >= back: continue
        W = dict(); E = {}
        def world(b):
            if b in W: return W[b]
            bb = R.bones[b]; p = flip(bb["pivot"]); M0 = F0[k][b]
            if b in way:
                a, d, tw, rd, hy, late = way[b]; P0 = (M0 @ np.append(p, 1))[:3]; u = min(1, max(0, t - go - late) / 0.5); f = u * u; s = size.get(b, 3); heapP = A(math.cos(a) * d, s * 0.5 + (32 + 1.5 * math.sin(7 * t) if b == "heart" else 0), math.sin(a) * d); bounce = 5 * math.sin(math.pi * min(1, max(0, t - go - late - 0.5) / 0.25)) * (b != "heart")
                g = np.clip((t - heap - late) / (up - heap), 0, 1); g = g * g * (3 - 2 * g); h = np.clip((t - up - 0.1) / (back - up - 0.1), 0, 1) ** 2; th = a + 2 * np.pi * 1.0 * np.clip((t - heap) / (back - heap), 0, 1) ** 1.3; ring = A(math.cos(th) * rd, hy, math.sin(th) * rd)
                Pw = P0 + (heapP - P0) * A(1 - (1 - u) ** 2, f, 1 - (1 - u) ** 2) + A(0, bounce, 0); Pw = Pw + (ring - Pw) * g; Pw = Pw + (P0 - Pw) * h; q = tw * (f * (1 - h)); Rw = _mat3(_rot(*q)) @ M0[:3, :3]
                Mp = world(bb["parent"]); Ri = np.linalg.inv(Mp[:3, :3]); loc = Ri @ (Pw - Mp[:3, 3]) - p; ang = euler(Ri @ Rw @ np.eye(3), E.get(b)); E[b] = ang; out[b][0][k] = flip(loc) if True else loc; out[b][1][k] = ang; M = np.eye(4); M[:3, :3] = Rw; M[:3, 3] = Pw - Rw @ p; W[b] = M
            else:
                L = np.linalg.inv(F0[k][bb["parent"]]) @ M0 if bb["parent"] else M0; W[b] = (world(bb["parent"]) @ L) if bb["parent"] else M0
            return W[b]
        [world(b) for b in order]
    on = (T > go) & (T < back)
    for b in order:
        P, Q = out[b]; Q = np.degrees(np.unwrap(np.radians(Q), axis=0)); o = c.C.get(b + ".p", np.zeros((n, 3))).copy(); o[on] = P[on]; c.C[b + ".p"] = o; q = c.C.get(b, np.zeros((n, 3))).copy(); q[on] = Q[on]; c.C[b] = q
    return c
def _mat3(M): return np.asarray(M)[:3, :3]
LOOSE = {"db_x_desert_13": loose}
# ---------------------------------------------------------------- 엘프 여왕  (the two arms were worked out so: the bow upright at the end of one, the string at the cheek with the other)
BOWARM, NOCK, FULL = ((44.5, -120.7, 105.9), 0, (1.6, 0.4), 1.0), ((-47.6, -194.1, 82.1), 4, (83.7, -2.3), 1.0), ((-49.4, -143.7, 87.9), 109.8, (139.6, -11.4), 1.0)
STAND = dict(by=(0, 64, 0), bp=(0, -1.6, 0.6), sp=(2, 8, 0), ch=(0, 8, 0), nk=(0, -36, 0), hd=(-2, -40, 0), al=BOWARM, fr=(-8, 0, 0), fl=(9, 0, 0))
def string(c, *ks):
    """How far back the string is: (t, 0..1)."""
    for n, s in (("strd", 1), ("stru", -1)): c.key(n, *[(t, (-40 * s * k, 0, 0), *e) for t, k, *e in ks]); c.key(n + "2.p", *[(t, (0, 0, -9 * s * k), *e) for t, k, *e in ks])
    return c
def shot(B, H, draw=0.55, low=0, L=None):
    """draw: how long it takes her. She holds it no longer than it takes to know where you will be."""
    a = {**STAND, "ar": NOCK}; f = {**STAND, "ar": FULL, "bp": (0, -1.8, 1.4), "sp": (2 - low, 8, 0)}; g = {**f, "bp": (0, -1.6, 1.8), "ar": ((-49.4, -150, 87.9), 70, (110, -11), 0.2), "ch": (-3, 12, 0)}; t0 = max(0.12, H - draw); return string(B.seq(L or H + 0.8, (0, P()), (t0, a, "io"), (H - 0.06, f, "io"), (H + 0.05, g, "oo"), (H + 0.3, g), (L or H + 0.8, P())), (0, 0), (t0, 0), (H - 0.06, 1, "io"), (H, 1), (H + 0.04, -0.12, "i"), (H + 0.12, 0), (L or H + 0.8, 0))
def e_draw(B, H):
    """To the ear, and past it. The whole bow creaks; she is looking at nothing else in the world (0.6 - H)."""
    c = shot(B, H, H - 0.3, L=H + 1.3); f = {**STAND, "ar": FULL, "bp": (0, -3.4, 2.4), "sp": (4, 8, 0), "fr": (-11, 0, 0), "fl": (12, 0, 0)}; g = {**f, "bp": (0, -1.0, 3.6), "ar": ((-49.4, -160, 87.9), 50, (100, -11), 0.2), "ch": (-8, 16, 0)}; c = B.seq(H + 1.3, (0, P()), (0.3, {**STAND, "ar": NOCK}, "io"), (0.75, f, "io"), (H - 0.03, {**f, "bp": (0, -3.8, 2.8)}), (H + 0.05, g, "oo"), (H + 0.6, g), (H + 1.3, P())); string(c, (0, 0), (0.3, 0), (0.75, 1, "io"), (H, 1.06), (H + 0.04, -0.2, "i"), (H + 0.14, 0), (H + 1.3, 0)); return shake_(c, "bow", 1.6, 0.8, H - 0.02, H + 1.3)
def e_fan(B, H):
    """Three at once; it takes her a little longer to nock."""
    return shot(B, H, 0.6)
def e_snap(B):
    """The string goes, in her face; and the arm the bow grew out of goes with it."""
    a = P(by=(0, 30, 0), bp=(0, -2.6, 5.0), sp=(-22, 0, 0), ch=(-18, 10, 0), nk=(-8, 0, 0), hd=(-24, 20, 10), jw=(20, 0, 0), ar=((-120, 20, 0), 120, (0, 0), 0.2), al=((40, -70, 0), 30, (0, 0), 0.6), fr=(-14, 0, 0), fl=(4, 0, 0)); k = P(by=(0, 16, 0), bp=(0, -13.6, 1), sp=(24, 0, 0), ch=(20, 0, 0), nk=(10, 0, 0), hd=(14, 0, 0), ar=((-60, 40, 0), 90, (0, 0), 0.4), al=((-20, -14, 0), 30, (0, 0), 0.3), fr=(-13, 0, 50), fl=(9, 0, 0)); c = B.seq(4.0, (0, P()), (0.12, a, "oo"), (0.35, a), (0.75, k, "io"), (3.4, {**k, "bp": (0, -13.0, 1), "ch": (24, 0, 0)}), (4.0, P())); c.key("strd", (0, Z), (0.05, (-60, 0, 30), "i"), (0.3, (-100, 0, 20)), (3.6, (-96, 0, 24)), (4.0, Z)); c.key("stru", (0, Z), (0.05, (70, 0, -30), "i"), (0.3, (110, 0, -10)), (3.6, (104, 0, -14)), (4.0, Z)); return c
def e_whip(B, H):
    """Come too near and it is a branch again."""
    return OM.k_cut(B, H, "l")
def e_plant(B, H):
    """She shoots at her own feet, and it comes up at yours."""
    d = {**STAND, "by": (0, 30, 0), "nk": (6, -14, 0), "hd": (10, -16, 0), "sp": (24, 6, 0), "ch": (14, 6, 0), "bp": (0, -4.0, 1), "ar": FULL}; c = B.seq(H + 0.9, (0, P()), (H * 0.35, {**STAND, "ar": NOCK}, "io"), (H - 0.1, d, "io"), (H + 0.04, {**d, "ar": ((-49.4, -160, 87.9), 50, (100, -11), 0.2)}, "oo"), (H + 0.4, d | {"ar": ((-49.4, -160, 87.9), 50, (100, -11), 0.2)}), (H + 0.9, P())); return string(c, (0, 0), (H * 0.35, 0), (H - 0.1, 1, "io"), (H, 1), (H + 0.04, -0.12, "i"), (H + 0.12, 0), (H + 0.9, 0))
def e_roar(B):
    """마지막 계절. Four arrows straight up (1.0 1.8 2.6 3.4), and she lets the bow hang and waits for them. The last is for you (6.2 - 7.6)."""
    u = {**STAND, "sp": (-26, 8, 0), "ch": (-22, 8, 0), "nk": (-14, -30, 0), "hd": (-20, -30, 0), "ar": FULL}; ks = [(0, P()), (0.45, {**u, "ar": NOCK}, "io")]; ss = [(0, 0), (0.45, 0)]
    for h in (1.0, 1.8, 2.6, 3.4): ks += [(h - 0.08, u, "io"), (h + 0.04, {**u, "ar": ((-49.4, -155, 87.9), 60, (100, -11), 0.2)}, "oo"), (h + 0.34, {**u, "ar": NOCK}, "io")]; ss += [(h - 0.08, 1, "io"), (h, 1), (h + 0.04, -0.12, "i"), (h + 0.12, 0), (h + 0.34, 0)]
    f = {**STAND, "ar": FULL, "bp": (0, -4.0, 2.8), "sp": (4, 8, 0), "fr": (-12, 0, 0), "fl": (13, 0, 0)}; ks += [(4.2, P(hd=(-30, 0, 0), nk=(-10, 0, 0)), "io"), (5.6, P(hd=(-26, 6, 0), nk=(-10, 0, 0))), (5.9, {**STAND, "ar": NOCK}, "io"), (6.3, f, "io"), (7.57, f), (7.65, {**f, "ch": (-8, 16, 0), "ar": ((-49.4, -160, 87.9), 50, (100, -11), 0.2)}, "oo"), (8.2, {**f, "ch": (-8, 16, 0), "ar": ((-49.4, -160, 87.9), 50, (100, -11), 0.2)}), (9.0, P())]; ss += [(5.9, 0), (6.3, 1, "io"), (7.6, 1.06), (7.64, -0.2, "i"), (7.75, 0), (9.0, 0)]; return string(B.seq(9.0, *ks), *ss)
def e_enrage(B):
    """The leaves go first. She looks at her hand, where it is turning; then she stops minding (1.45)."""
    a = P(by=(0, 0, 0), bp=(0, -3.0, 0.6), sp=(12, 0, 0), ch=(10, 0, 0), nk=(12, 0, 0), hd=(16, 10, 0), ar=((-70, 20, 0), 90, (0, 0), 0.3), al=((-60, 20, 0), 80, (0, 0), 1.0), fr=(-3, 0, 0), fl=(3, 0, 0)); o = P(by=(0, 0, 0), bp=(0, 1.0, 0.4), sp=(-14, 0, 0), ch=(-14, 0, 0), nk=(-8, 0, 0), hd=(-20, 0, 0), jw=(16, 0, 0), ar=((-30, -84, 0), 10, (0, 0), 0.0), al=((-30, -84, 0), 10, (0, 0), 1.0), fr=(-3, 0, 0), fl=(3, 0, 0)); return B.seq(3.4, (0, P()), (0.5, a, "io"), (1.36, {**a, "bp": (0, -4.0, 0.6)}), (1.6, o, "o"), (2.7, o), (3.4, P()))

HOLD = {"death", "enrage", "down"}
WU = {"db_lake": {"stab1": 13, "stab2": 8, "stab3": 16, "sweep": 14, "jet": 20, "geyser": 16, "leap": 20},
      "db_x_desert_13": {"stab1": 14, "stab2": 9, "sweep": 15, "triple": 15, "charge": 20, "rank": 16, "stomp": 16, "fist": 14, "scatter": 16},
      "elf_queen": {"shot1": 14, "shot2": 9, "draw": 38, "fan": 16, "whip": 12, "rootshot": 16}}
def t(k, n): return WU[k][n] / 20
K_, T_, E_ = "db_lake", "db_x_desert_13", "elf_queen"
MOVES = {
    "db_lake": {"idle": lambda B: idle(B, 1.0), "walk": lambda B: walk(B, 1.1, 5.4, 2.4, 6.0, 12), "glide": lambda B: walk(B, 0.62, 7.0, 3.0, 5.0, 12), "stab1": lambda B: thrust(B, t(K_, "stab1"), both=False), "stab2": lambda B: thrust(B, t(K_, "stab2"), both=False, deep=0.8), "stab3": lambda B: thrust(B, t(K_, "stab3"), deep=1.2, hold=0.4), "sweep": lambda B: OM.k_cut(B, t(K_, "sweep"), "l"), "jet": lambda B: thrust(B, t(K_, "jet"), deep=1.0, hold=0.7, L=2.4), "geyser": lambda B: plant(B, t(K_, "geyser")), "leap": lambda B: HM.leap(B, t(K_, "leap")), "bow": w_bow, "spill": w_spill, "down": down, "death": HM.death, "roar": w_roar, "enrage": w_enrage, "changed": still_form},
    "db_x_desert_13": {"idle": lambda B: idle(B, 0.5), "walk": lambda B: walk(B, 1.2, 8.0, 3.2, 1.6, 10), "glide": lambda B: walk(B, 0.72, 9.6, 3.6, 1.6, 10), "stab1": lambda B: thrust(B, t(T_, "stab1")), "stab2": lambda B: thrust(B, t(T_, "stab2"), deep=0.9), "sweep": lambda B: OM.k_cut(B, t(T_, "sweep")), "triple": lambda B: t_triple(B, t(T_, "triple")), "charge": lambda B: ram(B, t(T_, "charge"), 0.5), "rank": lambda B: plant(B, t(T_, "rank")), "stomp": lambda B: HM.stomp(B, t(T_, "stomp")), "fist": lambda B: t_fist(B, t(T_, "fist")), "scatter": lambda B: t_scatter(B, t(T_, "scatter")), "down": down, "death": HM.death, "roar": t_roar, "enrage": t_enrage, "changed": still_form},
    "elf_queen": {"idle": lambda B: idle(B, 0.6), "walk": lambda B: walk(B, 1.1, 7.0, 2.2, 1.4, 6), "glide": lambda B: walk(B, 0.6, 9.0, 2.6, 1.4, 6), "shot1": lambda B: shot(B, t(E_, "shot1")), "shot2": lambda B: shot(B, t(E_, "shot2"), 0.36), "draw": lambda B: e_draw(B, t(E_, "draw")), "fan": lambda B: e_fan(B, t(E_, "fan")), "whip": lambda B: e_whip(B, t(E_, "whip")), "rootshot": lambda B: e_plant(B, t(E_, "rootshot")), "snap": e_snap, "down": down, "death": HM.death, "roar": e_roar, "enrage": e_enrage, "changed": still_form},
}
