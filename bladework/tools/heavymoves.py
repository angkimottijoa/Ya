"""How the three heavy ones move and fight (tools/heavies.py). Every blow falls on the tick WU says (arcania/add/bp/scripts/boss2_defs_06.js keeps the same): what comes before is there to be read.
A blow: gathered through the hips, held a moment longer than is comfortable, let go all at once, and a long way back out of it."""
import math
import numpy as np
from bigbody import mirror
UP = (-168, -8, 0)
def P(**k): return k

def idle(B, sway=1.0):
    c = B.seq(4.0, (0, P(), "io"), loop=True); c.wave("body.p", (0, 0.35, 0), 1); c.wave("spine", (1.8, 0, 1.0 * sway), 1, (0.05, 0, 0.3)); c.wave("chest", (2.2, 0, 0.8 * sway), 1, (0.12, 0, 0.35)); c.wave("head", (1.6, 5 * sway, 0), 1, (0.2, 0.5, 0)); c.wave("jaw", (2.0, 0, 0), 1, 0.15)
    for s, p in (("r", 0.15), ("l", 0.30)): c.wave(f"arm_{s}", (2.4, 0, 1.6), 1, p); c.wave(f"fore_{s}", (3.0, 0, 0), 1, p + 0.1)
    return c
def walk(B, L=1.3, S=7.0, h=3.2, roll=5.0, arm=16):
    """Weight goes over the foot it stands on; the feet do not slide."""
    n = 12; ks = []
    for i in range(n + 1):
        p = i / n; q = {}
        for sd, o in (("r", 0.0), ("l", 0.5)): u = (p + o) % 1.0; q["f" + sd] = (S * (1 - 4 * u), 0, 0) if u < 0.5 else (-S + 4 * S * (u - 0.5), h * math.sin(2 * math.pi * (u - 0.5)), 16 * math.sin(2 * math.pi * (u - 0.5)))
        ks.append((L * p, q, "l"))
    c = B.seq(L, *ks, loop=True); c.wave("body.p", (0, 0.7, 0), 2, 0.05); c.wave("body.p", (1.1, 0, 0), 1, 0.0); c.wave("spine", (1.5, 6, roll), 1, (0.1, 0.25, 0.0)); c.wave("chest", (0, 5, roll * 0.6), 1, (0, 0.3, 0.08)); c.wave("head", (0, -8, -roll), 1, (0, 0.28, 0.08))
    for s, p in (("r", 0.25), ("l", 0.75)): c.wave(f"arm_{s}", (arm, 0, 0), 1, p); c.wave(f"fore_{s}", (arm * 0.5, 0, 0), 1, p + 0.1)
    return c

def sweep(B, H, side="r", L=None, reach=1.0, low=0, both=False):
    """From behind the shoulder, round, and past: the whole trunk carries it."""
    st = B.st; hold = max(0.08, H * 0.22)
    wind = P(by=(0, 22, 0), bp=(0, -3.0, 2.5), sp=(4, 34, 5), ch=(2, 22, 0), nk=(-4, -26, 0), hd=(-10, -26, 0), ar=((-46, -62, 0), 58, (44, 0), 1.0), al=((-58, 14, 0), 62, (8, 0), 0.5), fr=(-6, 0, 0), fl=(6, 0, 0))
    cut = P(by=(0, -14, 0), bp=(0, -4.2 - low, -3.0), sp=(24 + low * 3, -18, -4), ch=(16, -14, 0), nk=(-14, 12, 0), hd=(-18, 14, 0), jw=(16, 0, 0), ar=((-72 * reach, -20, 0), 6, (62, 0), 1.0), al=((10, -44, 0), 40, (0, 0), 0.6), fr=(4, 0, 0), fl=(7, 0, 0))
    past = P(by=(0, -30, 0), bp=(0, -3.6 - low, -2.5), sp=(22, -40, -6), ch=(12, -26, 0), nk=(-10, 26, 0), hd=(-14, 26, 0), jw=(10, 0, 0), ar=((-60, 34, 0), 18, (40, 0), 1.0), al=((20, -40, 0), 40, (0, 0), 0.6), fr=(6, 0, 0), fl=(6, 0, 0))
    if side == "l": wind, cut, past = map(mirror, (wind, cut, past))
    L = L or H + 1.0; return B.seq(L, (0, P()), (H - hold, wind, "o"), (H - 0.05, {**wind, "bp": tuple(np.add(wind["bp"], (0, -0.6, 0.6)))}), (H + 0.05, cut, "i"), (H + 0.22, past, "o"), (H + 0.48, past), (L, P()))
def slam(B, H, both=False, L=None, wait=0.0, fake=False, stuck=0.45):
    """Straight up, and straight down. wait: how long it stands there with its arms up before it means it."""
    up = P(bp=(0, 1.4, 2.0), hp=(-4, 0, 0), sp=(-14, 6, 0), ch=(-14, 0, 0), nk=(4, 0, 0), hd=(8, 0, 0), jw=(12, 0, 0), ar=(UP, 38, (-8, 0), 1.0), al=(UP if both else (-64, -34, 0), 38 if both else 40, (-8, 0), 1.0 if both else 0.2), fr=(-5, 0, 0), fl=(6, 0, 0))
    high = {**up, "bp": (0, 2.2, 2.8), "sp": (-20, 6, 0)}; feint = {**up, "sp": (2, 2, 0), "ch": (0, 0, 0), "bp": (0, -1.2, 0.5), "ar": ((-138, -8, 0), 44, (-8, 0), 1.0), **({"al": ((-138, -8, 0), 44, (-8, 0), 1.0)} if both else {})}
    hit = P(bp=(0, -5.4, -4.0), hp=(6, 0, 0), sp=(40, -6, 0), ch=(24, 0, 0), nk=(-26, 0, 0), hd=(-28, 0, 0), jw=(20, 0, 0), ar=((-72, 6, 0), 6, (12, 0), 1.0), al=((-72, 6, 0), 6, (12, 0), 1.0) if both else ((-4, -46, 0), 30, (0, 0), 0.3), fr=(-7, 0, 0), fl=(10, 0, 0))
    ks = [(0, P()), (min(0.55, (H - wait) * 0.66), up, "o")]; ks += [(H - 0.55, high), (H - 0.42, feint, "io"), (H - 0.22, high, "io")] if fake and wait > 0.3 else []; ks += [(H - 0.10, high), (H, hit, "i"), (H + 0.10, {**hit, "bp": (0, -4.6, -4.0)}, "o"), (H + 0.10 + stuck, hit)]
    L = L or H + 1.1 + stuck; return B.seq(L, *ks, (L, P()))
def stomp(B, H, L=None):
    """The knee comes up; the foot goes through the ground."""
    up = P(by=(0, 8, 0), bp=(1.6, 0.4, 1.0), sp=(-2, 0, -9), ch=(4, 0, -4), hd=(0, 14, 0), ar=((-30, -56, 0), 40, (30, 0), 1.0), al=((-30, -62, 0), 40, (0, 0), 0.4), fr=(3, 8.5, -10), fl=(0, 0, 0)); hit = P(bp=(-1.0, -4.4, 0), sp=(22, 0, 6), ch=(14, 0, 0), nk=(-14, 0, 0), jw=(18, 0, 0), ar=((-8, -40, 0), 30, (20, 0), 1.0), al=((-8, -44, 0), 30, (0, 0), 0.4), fr=(3, 0, 0), fl=(-3, 0, 0))
    L = L or H + 1.0; return B.seq(L, (0, P()), (H - 0.16, up, "o"), (H - 0.06, up), (H, hit, "i"), (H + 0.35, hit), (L, P()))
def whirl(B, H, L=None):
    """All the way round, weapon out: for whoever stands behind."""
    coil = P(bp=(0, -4, 0), sp=(14, 44, 0), ch=(8, 26, 0), hd=(0, -50, 0), ar=((-50, -50, 0), 50, (44, 0), 1.0), al=((-52, 24, 0), 60, (0, 0), 0.6), fr=(-5, 0, 0), fl=(5, 0, 0)); out = P(bp=(0, -3.4, 0), sp=(12, -14, 0), ch=(6, -10, 0), hd=(0, 10, 0), jw=(18, 0, 0), ar=((-66, -52, 0), 6, (66, 0), 1.0), al=((-30, -70, 0), 20, (0, 0), 0.4))
    L = L or H + 1.25; c = B.seq(L, (0, P()), (H - 0.08, coil, "o"), (H + 0.12, out, "io"), (H + 0.55, out), (L, P())); c.C["body"] = c.C["body"] + 0; t = c.T; u = np.clip((t - H + 0.04) / 0.62, 0, 1); c.C["body"][:, 1] -= 360 * (1 - (1 - u) ** 2.2); return c
def charge(B, H, L=None, run=0.5):
    """Head down behind the shoulder; it scrapes the ground twice, and is on you."""
    low = P(bp=(0, -4.0, 3.5), sp=(26, 24, 0), ch=(16, 14, 0), nk=(-14, -14, 0), hd=(-22, -18, 0), ar=((34, -30, 0), 40, (30, 0), 1.0), al=((-52, 26, 6), 96, (0, 0), 1.0), fr=(-8, 0, 0), fl=(5, 0, 0)); go = P(by=(6, 0, 0), bp=(0, -3.4, -2.0), sp=(34, 34, 0), ch=(18, 18, 0), nk=(-24, -20, 0), hd=(-22, -20, 0), jw=(16, 0, 0), ar=((44, -34, 0), 30, (30, 0), 1.0), al=((-70, 34, 6), 100, (0, 0), 1.0))
    ks = [(0, P()), (0.35, low, "o"), (0.50, {**low, "fr": (-3, 3.4, 0)}), (0.62, {**low, "fr": (-9, 0, 0)}, "i")]; ks += [(H - 0.05, {**low, "bp": (0, -5.0, 4.4)})]
    for i in range(5): u = i / 4; s = 1 if i % 2 else -1; ks.append((H + 0.04 + run * u, {**go, "fr": (9 * s, 0 if s > 0 else 2.4, 0), "fl": (-9 * s, 0 if s < 0 else 2.4, 0)}, "io" if i else "i"))
    brake = P(by=(-4, 0, 0), bp=(0, -4.6, 2.0), sp=(10, 0, 0), ch=(10, 0, 0), hd=(-6, 0, 0), fr=(8, 0, 0), fl=(3, 0, 0)); L = L or H + run + 1.2; return B.seq(L, *ks, (H + run + 0.25, brake, "o"), (H + run + 0.5, brake), (L, P()))
def leap(B, H, up=0.55, both=True, L=None):
    """H is when it lands. Down into the knees; gone; and down with everything."""
    t0 = H - up; low = P(bp=(0, -6.6, 1.5), sp=(34, 0, 0), ch=(16, 0, 0), nk=(-24, 0, 0), hd=(-24, 0, 0), ar=((34, -30, 0), 30, (20, 0), 1.0), al=((34, -30, 0), 30, (20, 0), 0.7)); air = P(bp=(0, 4, 0), sp=(-14, 0, 0), ch=(-14, 0, 0), jw=(24, 0, 0), ar=(UP, 40, (-8, 0), 1.0), al=(UP if both else (-120, -50, 0), 40, (-8, 0), 1.0), fr=(-6, 6, 30), fl=(2, 7, 30))
    hit = P(bp=(0, -7.0, -3.0), sp=(42, 0, 0), ch=(24, 0, 0), nk=(-28, 0, 0), hd=(-28, 0, 0), jw=(20, 0, 0), ar=((-72, 6, 0), 8, (12, 0), 1.0), al=((-72, 6, 0), 8, (12, 0), 1.0), fr=(-6, 0, 0), fl=(9, 0, 0)); L = L or H + 1.5; return B.seq(L, (0, P()), (t0 - 0.12, low, "o"), (t0 - 0.02, {**low, "bp": (0, -7.4, 1.5)}), (t0 + 0.14, air, "o"), (H - 0.08, air), (H, hit, "i"), (H + 0.55, hit), (L, P()))
def down(B):
    k = P(bp=(0, -7.0, 1.0), hp=(8, 0, 0), sp=(38, 0, 8), ch=(24, 0, 0), nk=(8, 0, -6), hd=(18, 0, -8), jw=(16, 0, 0), ar=((-62, 4, 0), 22, (40, 0), 0.6), al=((-66, 2, 0), 16, (-10, 0), 0.1), fr=(-9, 0, 40), fl=(6, 0, 0)); c = B.seq(4.0, (0, P()), (0.16, P(bp=(0, -1, 4), sp=(-16, 0, 6), ch=(-10, 0, 0), hd=(-24, 0, 12), jw=(26, 0, 0), ar=((-30, -70, 0), 20, (0, 0), 0.4), al=((-30, -70, 0), 20, (0, 0), 0.1), fr=(-6, 0, 0)), "o"), (0.6, {**k, "bp": (0, -8.2, 1.0)}, "i"), (0.8, k), *[(0.8 + 0.8 * i, {**k, "sp": (38 + (4 if i % 2 else 0), 0, 8), "ch": (24 + (5 if i % 2 else 0), 0, 0)}) for i in range(1, 5)]); return c
def death(B, back=False):
    kneel = P(bp=(0, -8.0, 0), sp=(16, 0, 4), ch=(10, 0, 0), nk=(-20, 0, 0), hd=(-22, 0, 0), jw=(14, 0, 0), ar=((-14, -20, 0), 12, (20, 0), 0.4), al=((-14, -20, 0), 12, (0, 0), 0.1), fr=(-7, 0, 50), fl=(-6, 0, 50)); fall = {**kneel, "by": (76, 0, 5), "bp": (0, -9.4 - B.hh * 0.22, -7), "sp": (8, 0, 2), "nk": (4, 22, 0), "hd": (0, 24, 0), "ar": ((-150, -30, 0), 20, (0, 0), 0.2), "al": ((-128, -46, 0), 30, (0, 0), 0.1)}
    return B.seq(3.2, (0, P()), (0.5, kneel, "i"), (1.5, {**kneel, "hd": (-26, 0, 6)}), (2.1, fall, "i"), (2.25, {**fall, "bp": tuple(np.add(fall["bp"], (0, 0.8, 0)))}, "o"), (2.45, fall, "i"), (3.2, fall))

# ---------------------------------------------------------------- 굴바
def g_grab(B, H=1.1):
    """The empty hand goes out, open, and comes shut; what is in it goes to the mouth."""
    reach = P(by=(0, -20, 0), bp=(0, -2.4, 2.0), sp=(16, -26, 0), ch=(8, -16, 0), hd=(-16, 26, 0), jw=(22, 0, 0), al=((-52, -70, 0), 18, (-24, 0), 0.0), ar=((10, -26, 0), 30, (40, 0), 1.0), fl=(-6, 0, 0), fr=(5, 0, 0)); hit = P(by=(0, 16, 0), bp=(0, -4.8, -4.0), sp=(34, 16, 0), ch=(18, 12, 0), nk=(-20, -14, 0), hd=(-20, -10, 0), jw=(26, 0, 0), al=((-78, 10, 0), 6, (10, 0), 0.7), ar=((26, -30, 0), 30, (30, 0), 1.0), fl=(9, 0, 0), fr=(-5, 0, 0))
    eat = P(bp=(0, -1.0, 1.5), sp=(4, 6, 0), ch=(4, 0, 0), nk=(-8, 0, 0), hd=(-14, 0, 0), jw=(34, 0, 0), al=((-96, 26, 20), 92, (20, 0), 0.9)); return B.seq(H + 1.9, (0, P()), (H * 0.6, reach, "o"), (H - 0.08, reach), (H + 0.06, hit, "i"), (H + 0.5, eat, "io"), (H + 0.80, {**eat, "jw": (4, 0, 0), "hd": (0, 0, 0)}, "i"), (H + 0.95, {**eat, "jw": (30, 0, 0)}, "o"), (H + 1.10, {**eat, "jw": (4, 0, 0), "hd": (0, 0, 0)}, "i"), (H + 1.4, P(al=((-70, -40, 0), 10, (0, 0), 0.0), jw=(20, 0, 0)), "o"), (H + 1.9, P()))
def g_throw(B, H=1.7, L=None):
    """Down for it with the one hand, up with it over the hill - it takes its time - and it goes."""
    dig = P(bp=(0, -7.4, -1.0), sp=(44, 14, 0), ch=(26, 10, 0), nk=(-22, 0, 0), hd=(-20, 0, 0), al=((-60, 0, 0), 6, (10, 0), 0.8), fr=(-6, 0, 0), fl=(7, 0, 0)); lift = P(bp=(0, 0.6, 2.0), sp=(-6, -16, 0), ch=(-10, -12, 0), hd=(-2, 16, 0), jw=(14, 0, 0), al=((-172, -6, 0), 16, (-30, 0), 0.2), ar=((-10, -30, 0), 30, (40, 0), 1.0), fl=(-6, 0, 0), fr=(6, 0, 0)); go = P(by=(0, 14, 0), bp=(0, -4.6, -4), sp=(36, 22, 0), ch=(20, 14, 0), nk=(-22, -14, 0), hd=(-20, -12, 0), al=((-70, 14, 0), 4, (20, 0), 0.0), ar=((20, -36, 0), 30, (30, 0), 1.0), fl=(9, 0, 0), fr=(-6, 0, 0))
    return B.seq(L or H + 1.1, (0, P()), (0.40, dig, "o"), (0.62, {**dig, "bp": (0, -7.9, -1)}), (1.05, lift, "io"), (H - 0.10, {**lift, "bp": (0, 1.2, 3.0), "sp": (-12, -20, 0)}), (H, go, "i"), (H + 0.4, go), (L or H + 1.1, P()))
def g_roar(B):
    """He tears a hill out of the ground with both hands, stands under it, and throws it. (Blows at 1.6 2.5 3.4, and the hill at 5.4 s.)"""
    dig = P(bp=(0, -7.4, -1.0), sp=(46, 0, 0), ch=(26, 0, 0), nk=(-22, 0, 0), hd=(-22, 0, 0), ar=((-60, 0, 0), 6, (10, 0), 1.0), al=((-60, 0, 0), 6, (10, 0), 0.8), fr=(-6, 0, 0), fl=(6, 0, 0)); up = P(bp=(0, 1.4, 1.5), sp=(-14, 0, 0), ch=(-14, 0, 0), hd=(2, 0, 0), jw=(30, 0, 0), ar=(UP, 26, (-8, 0), 1.0), al=(UP, 26, (-26, 0), 0.2)); hit = P(bp=(0, -6.0, -3.0), sp=(40, 0, 0), ch=(24, 0, 0), nk=(-26, 0, 0), hd=(-24, 0, 0), jw=(18, 0, 0), ar=((-70, 4, 0), 6, (12, 0), 1.0), al=((-70, 4, 0), 6, (0, 0), 0.8), fr=(-6, 0, 0), fl=(8, 0, 0)); ks = [(0, P())]
    for h in (1.6, 2.5, 3.4): ks += [(h - 0.45, up, "io"), (h - 0.12, {**up, "bp": (0, 2.2, 2.2)}), (h, hit, "i"), (h + 0.25, hit)]
    return B.seq(7.4, *ks, (4.0, dig), (4.25, {**dig, "bp": (0, -8.0, -1)}), (4.7, up, "io"), (5.28, {**up, "bp": (0, 2.4, 3.0), "sp": (-22, 0, 0)}), (5.4, hit, "i"), (6.2, {**hit, "hd": (0, 0, 0), "nk": (-4, 0, 0)}), (7.4, P()))
def g_enrage(B):
    """It hurts him more than he can bear, and the hill goes."""
    r = np.random.default_rng(3); hug = P(bp=(0, -6.0, 0), sp=(46, 0, 0), ch=(28, 0, 0), nk=(6, 0, 0), hd=(8, 0, 0), ar=((-88, 30, 0), 106, (20, 0), 1.0), al=((-88, 30, 0), 106, (0, 0), 0.8)); roar = P(bp=(0, 0.8, 2.0), sp=(-14, 0, 0), ch=(-16, 0, 0), nk=(-14, 0, 0), hd=(-22, 0, 0), jw=(40, 0, 0), ar=((-30, -82, 0), 30, (20, 0), 1.0), al=((-30, -82, 0), 30, (-10, 0), 0.0), fr=(-3, 0, 0), fl=(4, 0, 0))
    c = B.seq(3.4, (0, P()), (0.45, hug, "o"), (1.38, {**hug, "bp": (0, -6.8, 0)}), (1.6, roar, "o"), (2.7, roar), (3.4, P())); c.key("chest", (0, (0, 0, 0), "l"), *[(0.4 + 0.08 * i, tuple(r.uniform(-4, 4, 3)), "l") for i in range(13)], (1.5, (0, 0, 0)), *[(1.7 + 0.07 * i, tuple(r.uniform(-2, 2, 3)), "l") for i in range(13)], (2.8, (0, 0, 0)), (3.4, (0, 0, 0))); return c
def still_form(B, extra=None):
    from bosskit import Clip
    c = Clip(2.0, True); c.key("root", (0, (0, 0, 0))); return extra(c) if extra else c

# ---------------------------------------------------------------- 골렘
def m_cast(B, H=1.0):
    """The left hand goes in at its own furnace door and comes out full. Three handfuls."""
    take = P(sp=(12, -6, 0), ch=(8, 0, 0), hd=(8, 0, 0), al=((-54, 40, 16), 108, (30, 0), 0.6)); back = P(bp=(0, -1, 2.0), sp=(-6, -24, 0), ch=(-6, -14, 0), hd=(0, 20, 0), al=((-120, -52, 0), 74, (-20, 0), 0.8), fl=(-4, 0, 0), fr=(4, 0, 0)); go = P(bp=(0, -3.2, -2), sp=(24, 18, 0), ch=(14, 12, 0), hd=(-12, -10, 0), al=((-76, 8, 0), 8, (16, 0), 0.0), fl=(5, 0, 0), fr=(-3, 0, 0)); ks = [(0, P())]
    for k in range(3): h = H + 0.7 * k; ks += [(h - 0.46, take, "io"), (h - 0.14, back, "o"), (h, go, "i"), (h + 0.14, go)]
    return B.seq(H + 2.6, *ks, (H + 2.6, P()))
def m_breath(B, H=1.3):
    """It plants its feet and leans back; the doors glow; it opens its whole front at you, and turns."""
    back = P(bp=(0, -3.0, 3.0), sp=(-18, 0, 0), ch=(-12, 0, 0), hd=(6, 0, 0), ar=((-16, -64, 0), 60, (0, 0), 1.0), al=((-16, -64, 0), 60, (0, 0), 1.0), fr=(-6, 0, 0), fl=(-5, 0, 0)); go = P(bp=(0, -4.4, -2.0), sp=(20, 22, 0), ch=(8, 10, 0), nk=(-14, 0, 0), hd=(-10, 0, 0), jw=(20, 0, 0), ar=((20, -58, 0), 30, (0, 0), 1.0), al=((20, -58, 0), 30, (0, 0), 1.0), fr=(6, 0, 0), fl=(5, 0, 0)); c = B.seq(H + 2.9, (0, P()), (0.6, back, "o"), (H - 0.1, {**back, "sp": (-24, 0, 0)}), (H + 0.05, go, "i"), (H + 1.7, {**go, "sp": (20, -22, 0), "ch": (8, -10, 0)}), (H + 2.9, P()))
    for i, s in enumerate((-1, 1)): c.key(f"door{i}", (0, (0, 0, 0)), (H - 0.35, (0, 0, 0)), (H + 0.05, (0, -118 * s, 0), "o"), (H + 1.9, (0, -110 * s, 0)), (H + 2.2, (0, 0, 0), "i"), (H + 2.9, (0, 0, 0)))
    return c
def m_roar(B):
    """It lets go of the mine. The pick into the roof, four times (1.5 2.4 3.3 4.2); then it opens (5.6)."""
    up = P(bp=(0, 2.0, 1.0), sp=(-12, 0, 0), ch=(-10, 0, 0), hd=(6, 0, 0), ar=((-150, -10, 0), 60, (-20, 0), 1.0), al=((-150, -10, 0), 60, (0, 0), 1.0)); hit = P(bp=(0, 3.4, 0), sp=(-20, 0, 0), ch=(-14, 0, 0), hd=(0, 0, 0), jw=(14, 0, 0), ar=((-176, -4, 0), 4, (30, 0), 1.0), al=((-176, -4, 0), 4, (0, 0), 1.0)); ks = [(0, P())]
    for h in (1.5, 2.4, 3.3, 4.2): ks += [(h - 0.4, up, "io"), (h - 0.1, {**up, "bp": (0, 0.4, 1)}), (h, hit, "i"), (h + 0.25, hit)]
    back = P(bp=(0, -4.0, 2.0), sp=(24, 0, 0), ch=(16, 0, 0), hd=(10, 0, 0), ar=((-60, 30, 0), 100, (0, 0), 1.0), al=((-60, 30, 0), 100, (0, 0), 1.0)); burst = P(bp=(0, 0.6, 0), sp=(-20, 0, 0), ch=(-14, 0, 0), hd=(-14, 0, 0), jw=(24, 0, 0), ar=((-20, -96, 0), 14, (0, 0), 0.2), al=((-20, -96, 0), 14, (0, 0), 0.1)); limp = P(bp=(0, -4.4, 0), sp=(34, 0, 0), ch=(18, 0, 0), hd=(14, 0, 0), ar=((-50, -6, 0), 6, (30, 0), 0.7), al=((-50, -6, 0), 6, (0, 0), 0.2)); return B.seq(8.2, *ks, (4.9, back), (5.5, {**back, "bp": (0, -5.2, 2)}), (5.62, burst, "o"), (6.2, burst), (6.7, limp, "i"), (7.4, limp), (8.2, P()))
def m_enrage(B):
    r = np.random.default_rng(6); shut = P(bp=(0, -3.4, 1.0), sp=(26, 0, 0), ch=(16, 0, 0), hd=(14, 0, 0), ar=((-74, 40, 10), 104, (0, 0), 1.0), al=((-74, 40, 10), 104, (0, 0), 0.9)); wide = P(bp=(0, 0.6, 1.0), sp=(-18, 0, 0), ch=(-14, 0, 0), hd=(-14, 0, 0), jw=(24, 0, 0), ar=((-24, -88, 0), 24, (0, 0), 1.0), al=((-24, -88, 0), 24, (0, 0), 0.1)); c = B.seq(3.4, (0, P()), (0.5, shut, "o"), (1.40, {**shut, "bp": (0, -4.2, 1)}), (1.58, wide, "o"), (2.7, wide), (3.4, P())); c.key("chest", (0, (0, 0, 0), "l"), *[(0.4 + 0.07 * i, tuple(r.uniform(-1, 1, 3) * (0.8 + i * 0.25)), "l") for i in range(15)], (1.5, (0, 0, 0)), (3.4, (0, 0, 0))); return c
def m_form(c):
    for i, s in enumerate((-1, 1)): c.key(f"door{i}", (0, (0, -124 * s, 0))); c.wave(f"door{i}", (0, 3, 0), 2, i * 0.3)
    c.wave("heart.p", (0, 0, 0.7), 2); [c.wave(f"p2_tongue{i}_{j}", (9, 0, 9), 2, (i * 0.3 + j * 0.18, 0, i * 0.2 + 0.25 + j * 0.18)) for i in range(3) for j in range(3)]; return c

# ---------------------------------------------------------------- 우르그
def u_drum(B, H=0.9):
    """Both sticks back over the shoulders onto his own drums: the ground jumps."""
    up = P(bp=(0, 1.0, 0), sp=(10, 0, 0), ch=(6, 0, 0), hd=(6, 0, 0), ar=((-140, -34, 0), 20, (20, 0), 1.0), al=((-140, -34, 0), 20, (20, 0), 1.0)); hit = P(bp=(0, -3.2, 1.0), sp=(-14, 0, 0), ch=(-12, 0, 0), nk=(-10, 0, 0), hd=(-18, 0, 0), jw=(34, 0, 0), ar=((-150, -40, 0), 104, (-10, 0), 1.0), al=((-150, -40, 0), 104, (-10, 0), 1.0)); return B.seq(H + 1.2, (0, P()), (H - 0.3, up, "o"), (H - 0.1, {**up, "bp": (0, 1.6, 0)}), (H, hit, "i"), (H + 0.14, {**hit, "bp": (0, -2, 1)}, "o"), (H + 0.4, hit), (H + 1.2, P()))
def u_butt(B, H=0.8):
    """Two hands take hold of you; the head comes down."""
    wide = P(bp=(0, -1.6, 2.0), sp=(-8, 0, 0), ch=(-6, 0, 0), hd=(-4, 0, 0), jw=(16, 0, 0), ar=((-62, -62, 0), 30, (10, 0), 0.6), al=((-62, -62, 0), 30, (10, 0), 0.6), fr=(-6, 0, 0), fl=(5, 0, 0)); take = P(bp=(0, -3.6, -3.0), sp=(24, 0, 0), ch=(10, 0, 0), nk=(-20, 0, 0), hd=(-26, 0, 0), ar=((-76, 22, 0), 50, (10, 0), 1.0), al=((-76, 22, 0), 50, (10, 0), 1.0), fr=(-6, 0, 0), fl=(8, 0, 0)); rear = {**take, "sp": (-10, 0, 0), "nk": (-26, 0, 0), "hd": (-34, 0, 0), "bp": (0, -1, 0)}; butt = {**take, "sp": (38, 0, 0), "nk": (24, 0, 0), "hd": (28, 0, 0), "bp": (0, -5, -4)}
    return B.seq(H + 2.1, (0, P()), (H * 0.6, wide, "o"), (H - 0.06, wide), (H + 0.06, take, "i"), (H + 0.7, rear, "io"), (H + 0.95, rear), (H + 1.05, butt, "i"), (H + 1.4, butt), (H + 2.1, P()))
def u_roar(B):
    """The great beating: four, each one further round (1.4 2.1 2.8 3.5); a breath; and he is in the air with both (5.0)."""
    ks = [(0, P())]
    for i, h in enumerate((1.4, 2.1, 2.8, 3.5)): s = 1 if i % 2 else -1; up = P(bp=(0, 1.4, 0), sp=(-8, 10 * s, 0), ch=(-10, 6 * s, 0), hd=(-6, 0, 10 * s), jw=(26, 0, 0), ar=(UP, 40, (-8, 0), 1.0), al=(UP, 40, (-8, 0), 1.0), fr=(-3, 3.5 if s > 0 else 0, 0), fl=(3, 3.5 if s < 0 else 0, 0)); hit = P(bp=(0, -4.8, -2), sp=(34, 8 * s, 0), ch=(20, 0, 0), nk=(-22, 0, 0), hd=(-22, 0, 0), jw=(12, 0, 0), ar=((-70, 4, 0), 8, (12, 0), 1.0), al=((-70, 4, 0), 8, (12, 0), 1.0)); ks += [(h - 0.34, up, "io"), (h - 0.08, up), (h, hit, "i"), (h + 0.14, hit)]
    low = P(bp=(0, -7.4, 1.5), sp=(36, 0, 0), ch=(18, 0, 0), nk=(-24, 0, 0), hd=(-24, 0, 0), ar=((36, -30, 0), 30, (20, 0), 1.0), al=((36, -30, 0), 30, (20, 0), 1.0)); air = P(bp=(0, 5, 0), sp=(-18, 0, 0), ch=(-14, 0, 0), jw=(34, 0, 0), ar=(UP, 40, (-8, 0), 1.0), al=(UP, 40, (-8, 0), 1.0), fr=(-6, 6, 30), fl=(2, 7, 30)); hit = P(bp=(0, -7.4, -3), sp=(44, 0, 0), ch=(26, 0, 0), nk=(-20, 0, 0), hd=(-14, 0, 0), ar=((-72, 6, 0), 8, (12, 0), 1.0), al=((-72, 6, 0), 8, (12, 0), 1.0), fr=(-6, 0, 0), fl=(9, 0, 0)); return B.seq(7.2, *ks, (4.05, low, "o"), (4.38, {**low, "bp": (0, -8, 1.5)}), (4.55, air, "o"), (4.92, air), (5.0, hit, "i"), (6.3, hit), (7.2, P()))
def u_enrage(B):
    """Faster and faster on his own drums till they tear; he looks at the sticks, and breaks them."""
    up = P(bp=(0, 0.6, 0), sp=(8, 0, 0), ar=((-140, -34, 0), 20, (20, 0), 1.0), al=((-140, -34, 0), 20, (20, 0), 1.0)); hit = P(bp=(0, -2.4, 0), sp=(-12, 0, 0), ch=(-10, 0, 0), hd=(-14, 0, 0), jw=(30, 0, 0), ar=((-150, -40, 0), 104, (-10, 0), 1.0), al=((-150, -40, 0), 104, (-10, 0), 1.0)); R_, L_ = ("ar", "al"); ks = [(0, P()), (0.25, up, "o")]
    for i, h in enumerate((0.40, 0.66, 0.88, 1.08, 1.25)): a, b = (R_, L_) if i % 2 else (L_, R_); ks.append((h, {**hit, a: hit[a], b: up[b]}, "i"))
    roar = P(bp=(0, 1.0, 1.0), sp=(-18, 0, 0), ch=(-16, 0, 0), nk=(-12, 0, 0), hd=(-22, 0, 0), jw=(38, 0, 0), ar=((-34, -78, 0), 74, (0, 0), 1.0), al=((-34, -78, 0), 74, (0, 0), 1.0)); return B.seq(3.4, *ks, (1.45, hit, "i"), (1.75, roar, "o"), (2.7, roar), (3.4, P()))

HOLD = {"down", "death", "roar", "enrage", "reach"}
# state of the body: the tick its blow falls on
WU = {"db_wolf_valley": {"strike": 19, "strike2": 13, "slam": 24, "slam2": 42, "reach": 22, "throw": 34, "leap": 28, "spin": 13},
      "db_old_mine": {"strike": 18, "strike2": 12, "slam": 23, "slam2": 40, "push": 11, "ram": 24, "cast": 20, "breath": 26, "spin": 13},
      "db_orc_outpost": {"strike": 14, "strike2": 10, "slam": 20, "slam2": 36, "drum": 18, "leap": 24, "reach": 16, "ram": 20, "spin": 11}}
def table(k, own, form, runs):
    w = {n: t / 20 for n, t in WU[k].items()}; base = {"idle": idle, "walk": lambda B: walk(B, *runs[0]), "glide": lambda B: walk(B, *runs[1]), "strike": lambda B: sweep(B, w["strike"]), "strike2": lambda B: sweep(B, w["strike2"], "r2"), "slam": lambda B: slam(B, w["slam"]), "slam2": lambda B: slam(B, w["slam2"], wait=0.8, fake=True), "spin": lambda B: whirl(B, w["spin"]), "down": down, "death": death}; return {**base, **own(w), "changed": lambda B: still_form(B, form)}
def back_sweep(B, H):
    """The same hand, back the way it came."""
    wind = P(by=(0, -26, 0), bp=(0, -3.4, 1.5), sp=(12, -40, -4), ch=(8, -26, 0), nk=(-6, 28, 0), hd=(-12, 28, 0), ar=((-66, 44, 0), 62, (30, 0), 1.0), al=((4, -40, 0), 40, (0, 0), 0.6), fr=(6, 0, 0), fl=(-5, 0, 0)); cut = P(by=(0, 10, 0), bp=(0, -4.0, -3.0), sp=(22, 16, 4), ch=(14, 14, 0), nk=(-14, -12, 0), hd=(-18, -14, 0), jw=(16, 0, 0), ar=((-72, -16, 0), 6, (62, 0), 1.0), al=((-6, -46, 0), 40, (0, 0), 0.6), fr=(8, 0, 0), fl=(-3, 0, 0)); past = P(by=(0, 26, 0), bp=(0, -3.4, -2.0), sp=(16, 36, 5), ch=(8, 24, 0), nk=(-8, -26, 0), hd=(-12, -26, 0), jw=(8, 0, 0), ar=((-52, -58, 0), 14, (50, 0), 1.0), al=((10, -42, 0), 40, (0, 0), 0.6), fr=(8, 0, 0), fl=(-3, 0, 0)); L = H + 1.0; return B.seq(L, (0, P()), (H - 0.14, wind, "o"), (H - 0.05, wind), (H + 0.05, cut, "i"), (H + 0.22, past, "o"), (H + 0.48, past), (L, P()))
def shove(B, H):
    """The flat of the left arm, short and at once."""
    a = P(by=(0, -16, 0), bp=(0, -2, 2), sp=(6, -24, 0), ch=(4, -12, 0), hd=(-6, 20, 0), al=((-60, -14, 0), 104, (0, 0), 1.0), fl=(-4, 0, 0)); b = P(by=(0, 16, 0), bp=(0, -3.4, -4), sp=(18, 26, 0), ch=(12, 16, 0), hd=(-14, -20, 0), al=((-88, 4, 0), 4, (-20, 0), 1.0), fl=(9, 0, 0), fr=(-5, 0, 0)); return B.seq(H + 0.9, (0, P()), (H - 0.12, a, "o"), (H, b, "i"), (H + 0.3, b), (H + 0.9, P()))
MOVES = {
    "db_wolf_valley": table("db_wolf_valley", lambda w: {"strike2": lambda B: back_sweep(B, w["strike2"]), "reach": lambda B: g_grab(B, w["reach"]), "throw": lambda B: g_throw(B, w["throw"]), "leap": lambda B: leap(B, w["leap"], 0.6), "roar": g_roar, "enrage": g_enrage}, None, ((1.5, 6.5, 3.4, 8), (0.8, 8, 4, 7))),
    "db_old_mine": table("db_old_mine", lambda w: {"strike2": lambda B: back_sweep(B, w["strike2"]), "push": lambda B: shove(B, w["push"]), "ram": lambda B: charge(B, w["ram"]), "cast": lambda B: m_cast(B, w["cast"]), "breath": lambda B: m_breath(B, w["breath"]), "roar": m_roar, "enrage": m_enrage}, m_form, ((1.4, 5.5, 2.6, 7, 10), (0.8, 7, 3, 6, 12))),
    "db_orc_outpost": table("db_orc_outpost", lambda w: {"strike2": lambda B: sweep(B, w["strike2"], "l"), "slam": lambda B: slam(B, w["slam"], True), "slam2": lambda B: slam(B, w["slam2"], True, wait=0.8, fake=True), "drum": lambda B: u_drum(B, w["drum"]), "leap": lambda B: leap(B, w["leap"], 0.55), "reach": lambda B: u_butt(B, w["reach"]), "ram": lambda B: charge(B, w["ram"], run=0.45), "roar": u_roar, "enrage": u_enrage}, None, ((1.2, 7.5, 3.4, 5), (0.7, 9, 4.4, 5)))}
