"""How the first lot of 연타 move (tools/flurry.py). Blows fall on the ticks of WU; arcania/add/bp/scripts/boss2_defs_09.js keeps the same.
A string is one breath: each blow starts from where the last one ended, on a beat you can clap; what ends it is slow, and leaves him somewhere he would rather not be."""
import math
import numpy as np
from bigbody import mirror
import heavymoves as HM
from heavymoves import P, UP, idle, walk
Z = (0, 0, 0)
def shake_(c, bone, a, t0, t1, L, seed=3):
    r = np.random.default_rng(seed); c.key(bone, (0, Z), (t0, Z), *[(t0 + 0.06 * i, tuple(r.uniform(-a, a, 3)), "l") for i in range(1, int((t1 - t0) / 0.06))], (t1, Z), (L, Z)); return c
def run(B, L=0.46, S=9.0, h=5.0, lean=20, arms=30, base={}):
    n = 12; ks = []
    for i in range(n + 1):
        p = i / n; q = {**base}
        for sd, o in (("r", 0.0), ("l", 0.5)): u = (p + o) % 1.0; q["f" + sd] = (S * (1 - 4 * u), 0, 0) if u < 0.5 else (-S + 4 * S * (u - 0.5), h * math.sin(2 * math.pi * (u - 0.5)), 34 * math.sin(2 * math.pi * (u - 0.5)))
        ks.append((L * p, q, "l"))
    c = B.seq(L, *ks, loop=True); c.wave("body.p", (0, 1.2, 0), 2, 0.05); c.wave("spine", (0, 9, 3), 1, (0, 0.25, 0)); c.wave("chest", (0, 7, 0), 1, (0, 0.3, 0)); [c.wave(f"arm_{s}", (arms, 0, 0), 1, p) for s, p in (("r", 0.25), ("l", 0.75))]; return c

# ---------------------------------------------------------------- 도적 두목: left-handed
def b_chop(B, H, side="r", quick=False):
    """From the ear to the other hip. The far axe is already going up."""
    wind = P(by=(0, 16, 0), bp=(-0.6, -2.4, 2.0), sp=(4, 26, 4), ch=(2, 18, 0), nk=(-4, -20, 0), hd=(-8, -22, 0), ar=((-128, -46, 0), 76, (10, 0), 1.0), al=((-40, -8, 0), 70, (10, 0), 1.0), fr=(-5, 0, 0), fl=(6, 0, 0)); cut = P(by=(0, -24, 0), bp=(0.8, -4.6, -4.0), sp=(24, -28, -5), ch=(14, -20, 0), nk=(-14, 22, 0), hd=(-18, 24, 0), jw=(14, 0, 0), ar=((-46, 34, 0), 16, (30, 0), 1.0), al=((-70, -40, 0), 84, (10, 0), 1.0), fr=(9, 0, 0), fl=(-4, 0, 0))
    if side == "l": wind, cut = mirror(wind), mirror(cut)
    return B.seq(H + 0.9, (0, P()), (H * 0.64, wind, "o"), (H - 0.04, wind), (H + 0.05, cut, "i"), (H + 0.24, {**cut, "bp": (0.8, -4.0, -4.0)}), (H + 0.9, P()))
def b_heavy(B, H, out=1.3):
    """딱, 딱... and the left one, right back over the shoulder. It goes in to the eye. It does not come out."""
    up = P(by=(0, 20, 0), bp=(0.6, 0.8, 2.4), sp=(-14, 24, -6), ch=(-12, 14, 0), nk=(4, -22, 0), hd=(6, -22, 0), jw=(14, 0, 0), al=((-176, -22, 0), 58, (-24, 0), 1.0), ar=((-70, -20, 0), 50, (10, 0), 1.0), fl=(-7, 0, 0), fr=(7, 0, 0)); hit = P(by=(0, -10, 0), bp=(0, -7.0, -5.4), sp=(44, -16, 0), ch=(24, -8, 0), nk=(-22, 12, 0), hd=(-26, 10, 0), jw=(24, 0, 0), al=((-62, 6, 0), 4, (6, 0), 1.0), ar=((26, -50, 0), 40, (0, 0), 1.0), fl=(11, 0, 0), fr=(-7, 0, 0)); return B.seq(H + out, (0, P()), (H * 0.55, up, "o"), (H - 0.12, {**up, "bp": (0.6, 1.4, 3.0), "sp": (-20, 26, -6)}), (H, hit, "i"), (H + 0.06, {**hit, "bp": (0, -6.2, -5.4)}, "o"), (H + out * 0.55, hit), (H + out, P()))
def b_stuck(B):
    """It is in the ground, and he only has the two hands. Three pulls; the third sits him down. (The arm is solved so that the axe head does not stir until it does.)"""
    hold = P(bp=(0, -7.4, -7.0), sp=(48, -10, 0), ch=(24, -4, 0), nk=(-16, 8, 0), hd=(-14, 6, 0), jw=(10, 0, 0), al=((-47.9, 12.1, 8.1), 32.5, (3.1, -9.3), 1.0), ar=((-62, 14, 0), 16, (30, 0), 0.8), fl=(8, 0, 0), fr=(-5, 0, 0)); pull = {**hold, "bp": (0, -10.5, -1.6), "sp": (37, -10, 0), "ch": (17, -4, 0), "hd": (-26, 6, 14), "jw": (30, 0, 0), "al": ((-82.7, 6.6, -3.4), 6.3, (31.1, 6.4), 1.0), "ar": ((-82, 14, 0), 8, (30, 0), 0.8)}; ks = [(0, hold)]
    for i in range(3): t = 0.35 + 0.68 * i; ks += [(t, hold, "io"), (t + 0.22, pull, "i"), (t + 0.40, {**pull, "bp": (0, -11, -1.2), "sp": (36, -10, 0), "ch": (16, -4, 0), "al": ((-88.4, 7.0, -3.8), 0.4, (28.1, 6.8), 1.0)})]
    off = P(by=(-16, 0, 0), bp=(0, -3.0, 7.0), sp=(-14, 0, 0), ch=(-10, 0, 0), hd=(-20, 0, 0), jw=(30, 0, 0), al=((-110, -40, 0), 40, (0, 0), 1.0), ar=((-70, -80, 0), 20, (0, 0), 0.4), fl=(7, 3, 30), fr=(-6, 0, 0)); return shake_(B.seq(3.0, *ks, (2.12, hold, "io"), (2.32, off, "oo"), (2.6, off), (3.0, P())), "chest", 1.6, 0.4, 2.0, 3.0)
def b_left(B, H):
    """All the way round behind him first: his left is the long one. The big axe goes out flat to his right and there is nothing at all where it came from."""
    wind = P(by=(0, 34, 0), bp=(0.6, -4.4, 2.2), sp=(18, 40, 6), ch=(8, 28, 0), nk=(-8, -34, 0), hd=(-14, -34, 0), al=((36, -56, 0), 30, (30, 0), 1.0), ar=((-60, 10, 0), 80, (10, 0), 1.0), fl=(-8, 0, 0), fr=(6, 0, 0)); cut = P(by=(0, -20, 0), bp=(-0.6, -5.4, -3.6), sp=(26, -30, -4), ch=(12, -24, 0), nk=(-14, 24, 0), hd=(-18, 28, 0), jw=(22, 0, 0), al=((-72, 30, 0), 4, (54, 0), 1.0), ar=((14, -50, 0), 40, (0, 0), 1.0), fl=(10, 0, 0), fr=(-5, 0, 0)); past = {**cut, "by": (0, -30, 0), "sp": (22, -38, -4), "al": ((-60, 52, 0), 24, (40, 0), 1.0)}; return B.seq(H + 1.2, (0, P()), (H * 0.55, wind, "o"), (H - 0.06, {**wind, "bp": (0.6, -5.0, 2.8)}), (H + 0.06, cut, "i"), (H + 0.22, past, "o"), (H + 0.6, past), (H + 1.2, P()))
def b_ram(B, H):
    """The axes go behind him and the head comes first."""
    low = P(bp=(0, -5.4, 3.6), sp=(34, 0, 0), ch=(20, 0, 0), nk=(-6, 0, 0), hd=(6, 0, 0), ar=((40, -40, 0), 30, (20, 0), 1.0), al=((40, -40, 0), 30, (20, 0), 1.0), fr=(-8, 0, 0), fl=(5, 0, 0)); go = P(by=(8, 0, 0), bp=(0, -5.0, -5.0), sp=(48, 0, 0), ch=(24, 0, 0), nk=(0, 0, 0), hd=(8, 0, 0), jw=(16, 0, 0), ar=((56, -40, 0), 20, (20, 0), 1.0), al=((56, -40, 0), 20, (20, 0), 1.0), fr=(12, 0, 0), fl=(-10, 0, 20)); return B.seq(H + 1.0, (0, P()), (H * 0.5, low, "o"), (H * 0.7, {**low, "fr": (-3, 3, 0)}), (H - 0.05, {**low, "bp": (0, -6.4, 4.4)}), (H + 0.05, go, "i"), (H + 0.4, go), (H + 1.0, P()))
def b_leap(B, H, L=None):
    """On all fours, like the one whose skin it is. H is when he lands."""
    four = P(by=(30, 0, 0), bp=(0, -9.6, 3.0), sp=(24, 0, 0), ch=(10, 0, 0), nk=(-34, 0, 0), hd=(-32, 0, 0), jw=(16, 0, 0), ar=((-76, -18, 0), 22, (20, 0), 1.0), al=((-76, -18, 0), 22, (20, 0), 1.0), fr=(-9, 0, 30), fl=(-5, 0, 30)); air = P(by=(24, 0, 0), bp=(0, 5, 0), sp=(-8, 0, 0), ch=(-10, 0, 0), nk=(-20, 0, 0), hd=(-18, 0, 0), jw=(38, 0, 0), ar=((-172, -40, 0), 50, (-10, 0), 1.0), al=((-172, -40, 0), 50, (-10, 0), 1.0), fr=(-14, 5, 60), fl=(-10, 6, 60)); hit = P(by=(14, 0, 0), bp=(0, -8.6, -3.4), sp=(36, 0, 0), ch=(22, 0, 0), nk=(-26, 0, 0), hd=(-26, 0, 0), jw=(26, 0, 0), ar=((-60, 18, 0), 10, (14, 0), 1.0), al=((-60, 18, 0), 10, (14, 0), 1.0), fr=(9, 0, 0), fl=(-8, 0, 20)); return B.seq(L or H + 1.0, (0, P()), (H - 0.55, four, "o"), (H - 0.42, {**four, "bp": (0, -10.6, 4.4)}), (H - 0.28, air, "o"), (H - 0.07, air), (H, hit, "i"), (H + 0.3, hit), (L or H + 1.0, P()))
def b_claw(B, H, side="r"):
    """Low, bent double, the axe trailing and then not."""
    wind = P(by=(12, 26, 0), bp=(0, -7.0, 1.8), sp=(28, 26, 0), ch=(12, 18, 0), nk=(-26, -24, 0), hd=(-24, -26, 0), jw=(16, 0, 0), ar=((20, -70, 0), 50, (20, 0), 1.0), al=((-70, 0, 0), 60, (10, 0), 1.0), fr=(-8, 0, 20), fl=(8, 0, 0)); cut = P(by=(10, -26, 0), bp=(0, -7.4, -5.0), sp=(30, -26, 0), ch=(14, -20, 0), nk=(-28, 22, 0), hd=(-24, 24, 0), jw=(34, 0, 0), ar=((-84, 34, 0), 10, (30, 0), 1.0), al=((10, -60, 0), 60, (10, 0), 1.0), fr=(11, 0, 0), fl=(-9, 0, 20))
    if side == "l": wind, cut = mirror(wind), mirror(cut)
    return B.seq(H + 0.8, (0, P()), (H * 0.6, wind, "o"), (H - 0.02, wind), (H + 0.06, cut, "i"), (H + 0.22, cut), (H + 0.8, P()))
def b_roar(B):
    """밤사냥. He goes round you in leaps - 1.6, 2.4, 3.2 - and the last is the big axe, from the top of a jump (4.4)."""
    four = P(by=(30, 0, 0), bp=(0, -9.6, 3.0), sp=(24, 0, 0), ch=(10, 0, 0), nk=(-34, 0, 0), hd=(-32, 0, 0), jw=(16, 0, 0), ar=((-76, -18, 0), 22, (20, 0), 1.0), al=((-76, -18, 0), 22, (20, 0), 1.0), fr=(-9, 0, 30), fl=(-5, 0, 30)); air = P(by=(24, 0, 0), bp=(0, 4, 0), sp=(-8, 0, 0), ch=(-10, 0, 0), nk=(-20, 0, 0), hd=(-18, 0, 0), jw=(38, 0, 0), ar=((-172, -40, 0), 50, (-10, 0), 1.0), al=((-172, -40, 0), 50, (-10, 0), 1.0), fr=(-14, 5, 60), fl=(-10, 6, 60)); hit = P(by=(14, 0, 0), bp=(0, -8.6, -3.4), sp=(36, 0, 0), ch=(22, 0, 0), nk=(-26, 0, 0), hd=(-26, 0, 0), ar=((-60, 18, 0), 10, (14, 0), 1.0), al=((-60, 18, 0), 10, (14, 0), 1.0), fr=(9, 0, 0), fl=(-8, 0, 20)); howl = P(bp=(0, -3, 2), sp=(-20, 0, 0), ch=(-16, 0, 0), nk=(-16, 0, 0), hd=(-34, 0, 0), jw=(44, 0, 0), ar=((-20, -66, 0), 50, (0, 0), 1.0), al=((-20, -66, 0), 50, (0, 0), 1.0)); ks = [(0, P()), (0.35, howl, "o"), (0.9, howl), (1.15, four, "io")]
    for h in (1.6, 2.4, 3.2): ks += [(h - 0.24, air, "o"), (h - 0.07, air), (h, hit, "i"), (h + 0.16, hit), (h + 0.40, four, "io")]
    up = P(by=(0, 14, 0), bp=(0, 6, 1.0), sp=(-20, 16, 0), ch=(-14, 10, 0), hd=(0, -14, 0), jw=(40, 0, 0), al=((-178, -14, 0), 50, (-24, 0), 1.0), ar=((-60, -50, 0), 50, (0, 0), 1.0), fr=(4, 9, 40), fl=(-8, 7, 50)); end = P(by=(0, -10, 0), bp=(0, -8.0, -5.4), sp=(46, -14, 0), ch=(24, -8, 0), nk=(-22, 10, 0), hd=(-26, 10, 0), jw=(24, 0, 0), al=((-62, 6, 0), 4, (6, 0), 1.0), ar=((26, -50, 0), 40, (0, 0), 1.0), fl=(11, 0, 0), fr=(-7, 0, 0)); return B.seq(5.6, *ks, (3.9, {**four, "bp": (0, -10.6, 4.0)}), (4.1, up, "o"), (4.32, up), (4.4, end, "i"), (5.2, end), (5.6, P()))
def b_enrage(B):
    """He gets hold of the wolf by the scruff and pulls it down over his eyes. Whoever comes up again is not him."""
    reach = P(bp=(0, -1, 1), sp=(6, 0, 0), ch=(6, 0, 0), nk=(10, 0, 0), hd=(20, 0, 0), ar=((-150, 10, 0), 128, (0, 0), 1.0), al=((-150, 10, 0), 128, (0, 0), 1.0)); pull = P(bp=(0, -7, 1), sp=(44, 0, 0), ch=(24, 0, 0), nk=(14, 0, 0), hd=(24, 0, 0), ar=((-110, 14, 0), 110, (0, 0), 1.0), al=((-110, 14, 0), 110, (0, 0), 1.0)); howl = P(bp=(0, -2, 2), sp=(-22, 0, 0), ch=(-18, 0, 0), nk=(-16, 0, 0), hd=(-36, 0, 0), jw=(46, 0, 0), ar=((-10, -76, 0), 40, (0, 0), 1.0), al=((-10, -76, 0), 40, (0, 0), 1.0), fr=(-5, 0, 0), fl=(5, 0, 0)); return shake_(B.seq(3.4, (0, P()), (0.45, reach, "o"), (0.75, reach), (1.05, pull, "i"), (1.45, {**pull, "bp": (0, -8, 1)}), (1.72, howl, "oo"), (2.7, howl), (3.4, P())), "chest", 1.8, 1.0, 2.6, 3.4)

# ---------------------------------------------------------------- 니블
def n_idle(B): c = idle(B, 1.4); c.wave("body.p", (0, 0.5, 0), 4); c.wave("head", (0, 14, 5), 2, (0, 0.1, 0.2)); return c
def n_hop(B): c = run(B, 0.40, 6.5, 4.0, arms=24, base=P(sp=(24, 0, 0), ch=(14, 0, 0))); c.wave("body.p", (0, 1.6, 0), 2, 0.1); return c
def n_run(B):
    """All the arms in the air. He has your purse, and would like the whole street to know."""
    c = run(B, 0.34, 7.5, 5.0, arms=0, base=P(sp=(30, 0, 0), ch=(12, 0, 0), nk=(-20, 0, 0), hd=(-20, 0, 0), jw=(34, 0, 0), ar=((-160, -30, 0), 50, (0, 0), 1.0), al=((-150, -40, 0), 60, (0, 0), 1.0))); [c.wave(f"arm_{s}", (14, 0, 18), 2, p) for s, p in (("r", 0), ("l", 0.4))]; c.wave("head", (0, 26, 0), 1); return c
def n_stab(B, H, side="r", hop=False):
    wind = P(by=(0, -16, 0), bp=(0, -1.6, 2.6), sp=(12, -24, 0), ch=(6, -18, 0), nk=(-8, 22, 0), hd=(-10, 22, 6), ar=((34, -24, 0), 104, (20, 0), 1.0), al=((-70, 0, 0), 60, (10, 0), 1.0), fr=(-4, 0, 0), fl=(4, 0, 0)); go = P(by=(0, 18, 0), bp=(0, -2.6, -4.4), sp=(30, 24, 0), ch=(16, 20, 0), nk=(-18, -20, 0), hd=(-22, -20, 0), jw=(24, 0, 0), ar=((-88, 4, 0), 2, (0, 0), 1.0), al=((20, -50, 0), 70, (10, 0), 1.0), fr=(8, 0, 0), fl=(-5, 0, 20))
    if hop: wind = {**wind, "bp": (0, 3.0, 2.0), "fr": (-3, 4, 20), "fl": (3, 5, 20), "ar": ((-160, -20, 0), 80, (10, 0), 1.0), "al": ((-150, -20, 0), 80, (10, 0), 1.0)}; go = {**go, "ar": ((-66, 6, 0), 4, (16, 0), 1.0), "al": ((-66, 6, 0), 4, (16, 0), 1.0), "by": Z, "sp": (40, 0, 0), "ch": (22, 0, 0), "nk": (-24, 0, 0), "hd": (-24, 0, 0)}
    if side == "l": wind, go = mirror(wind), mirror(go)
    return B.seq(H + 0.7, (0, P()), *([(H * 0.35, P(bp=(0, -3.4, 1)), "o")] if hop else []), (H * 0.66, wind, "o"), (H - 0.03, wind), (H + 0.04, go, "i"), (H + 0.18, go), (H + 0.7, P()))
def n_swing(B, H):
    """He turns his back on you. That is the wind-up: the sack comes round after him, and he goes round after the sack."""
    a = P(by=(0, -60, 0), bp=(0, -3.6, 0), sp=(24, -26, 0), ch=(14, -16, 0), hd=(-14, 40, 0), jw=(20, 0, 0), ar=((-120, 30, 0), 100, (0, 0), 1.0), al=((-120, 30, 0), 100, (0, 0), 1.0), fr=(-4, 0, 0), fl=(4, 0, 0)); b = P(by=(0, 40, 0), bp=(0, -2.4, 0), sp=(6, 30, -14), ch=(4, 20, -8), hd=(-6, -30, 12), jw=(40, 0, 0), ar=((-60, -60, 0), 40, (0, 0), 1.0), al=((-60, -60, 0), 40, (0, 0), 1.0), fr=(-5, 3, 20), fl=(4, 0, 0)); c = B.seq(H + 1.2, (0, P()), (H - 0.06, a, "o"), (H + 0.20, b, "io"), (H + 0.6, {**b, "by": (0, 26, -10)}), (H + 1.2, P())); u = np.clip((c.T - H + 0.10) / 0.5, 0, 1); c.C["body"][:, 1] += 360 * (1 - (1 - u) ** 2.0); return c
def n_loot(B, H, run_=0.5):
    """Knees up to his ears, on his toes, a hand out: nobody has seen him. Then past you, very fast."""
    tip = lambda s: P(bp=(0, 0.6, 1.0), sp=(20, 6 * s, 6 * s), ch=(10, 0, 0), nk=(-14, 0, 0), hd=(-16, -10 * s, 8 * s), jw=(16, 0, 0), ar=((-80, -20, 0), 100, (40, 0), 0.3), al=((-80, -20, 0), 100, (40, 0), 0.3), **{"fr" if s > 0 else "fl": (2, 7, 10)}); go = P(by=(20, -10, 0), bp=(0, -3.0, -3), sp=(30, -20, 0), ch=(12, -14, 0), nk=(-24, 18, 0), hd=(-22, 14, 0), jw=(44, 0, 0), ar=((-94, -10, 0), 4, (0, 0), 0.0), al=((50, -30, 0), 30, (0, 0), 1.0), fr=(10, 0, 0), fl=(-9, 2, 40)); snatch = {**go, "ar": ((-60, 40, 0), 90, (30, 0), 1.0), "by": (12, 10, 0), "fr": (-9, 2, 40), "fl": (10, 0, 0)}; return B.seq(H + run_ + 0.7, (0, P()), (H * 0.3, tip(1), "io"), (H * 0.6, tip(-1), "io"), (H - 0.06, P(bp=(0, -4.6, 3), sp=(30, 0, 0), ch=(14, 0, 0), hd=(-24, 0, 0), fr=(-5, 0, 0), fl=(4, 0, 0))), (H + 0.08, go, "i"), (H + 0.22, go), (H + 0.32, snatch, "o"), (H + run_, snatch), (H + run_ + 0.7, P()))
def n_trip(B):
    """Over his own feet, or the sack, or his own cleverness. Flat; then sitting, and everything goes round."""
    fly = P(by=(40, 0, 0), bp=(0, 3, -4), sp=(10, 0, 0), ch=(4, 0, 0), nk=(-20, 0, 0), hd=(-30, 0, 0), jw=(40, 0, 0), ar=((-150, -50, 0), 20, (0, 0), 0.0), al=((-150, -50, 0), 20, (0, 0), 0.0), fr=(-8, 5, 60), fl=(-6, 7, 60)); flat = P(by=(80, 0, 0), bp=(0, -5.2, -6), sp=(4, 0, 0), ch=(2, 0, 0), nk=(-30, 10, 0), hd=(-24, 14, 0), jw=(30, 0, 0), ar=((-150, -40, 0), 30, (0, 0), 0.1), al=((-140, -60, 0), 40, (0, 0), 0.1), fr=(-10, 1, 80), fl=(-11, 3, 80)); sit = lambda s: P(by=(-14, 4 * s, 5 * s), bp=(0, -5.8, 3), sp=(18, 0, 6 * s), ch=(10, 0, 5 * s), nk=(6, 0, 10 * s), hd=(4, 16 * s, 16 * s), jw=(26, 0, 0), ar=((-14, -40, 0), 20, (0, 0), 0.2), al=((-150, 10, 0), 130, (0, 0), 0.3), fr=(9, 0.5, -30), fl=(8, 0.5, -20)); return B.seq(4.2, (0, P()), (0.12, fly, "oo"), (0.36, flat, "i"), (0.46, {**flat, "bp": (0, -4, -6)}, "o"), (0.56, flat, "i"), (0.95, flat), (1.35, sit(1), "io"), *[(1.35 + 0.42 * i, sit(-1 if i % 2 else 1)) for i in range(1, 6)], (3.8, sit(-1)), (4.2, P()))
def n_fan(B, H):
    """Both hands across his chest, and open."""
    wind = P(by=(0, 0, 0), bp=(0, -3.0, 2.4), sp=(20, 0, 0), ch=(16, 0, 0), nk=(-16, 0, 0), hd=(-18, 0, 0), ar=((-84, 56, 0), 92, (0, 0), 1.0), al=((-76, 60, 0), 92, (0, 0), 1.0), fr=(-4, 0, 0), fl=(4, 0, 0)); go = P(bp=(0, -1.6, -3.0), sp=(-4, 0, 0), ch=(-8, 0, 0), nk=(-4, 0, 0), hd=(-10, 0, 0), jw=(40, 0, 0), ar=((-84, -46, 0), 4, (0, 0), 0.1), al=((-84, -46, 0), 4, (0, 0), 0.1), fr=(6, 0, 0), fl=(-4, 0, 0)); return B.seq(H + 0.8, (0, P()), (H * 0.6, wind, "o"), (H - 0.04, {**wind, "bp": (0, -3.8, 3.0)}), (H + 0.05, go, "i"), (H + 0.3, go), (H + 0.8, P()))
def n_flip(B, H):
    """Over your head. H is when his feet are down again, behind you."""
    low = P(bp=(0, -4.4, 1), sp=(34, 0, 0), ch=(16, 0, 0), hd=(-30, 0, 0), ar=((40, -30, 0), 30, (0, 0), 1.0), al=((40, -30, 0), 30, (0, 0), 1.0)); tuck = P(bp=(0, 8, 0), sp=(34, 0, 0), ch=(24, 0, 0), nk=(10, 0, 0), hd=(10, 0, 0), ar=((-70, 10, 0), 90, (0, 0), 1.0), al=((-70, 10, 0), 90, (0, 0), 1.0), fr=(3, 8, 10), fl=(3, 8, 10)); land = P(bp=(0, -4.6, 0), sp=(26, 0, 0), ch=(14, 0, 0), hd=(-26, 0, 0), jw=(20, 0, 0), ar=((-30, -70, 0), 50, (0, 0), 1.0), al=((-30, -70, 0), 50, (0, 0), 1.0), fr=(-4, 0, 0), fl=(5, 0, 0)); c = B.seq(H + 0.4, (0, P()), (0.10, low, "o"), (0.24, tuck, "o"), (H - 0.10, tuck), (H, land, "i"), (H + 0.15, land), (H + 0.4, P())); u = np.clip((c.T - 0.12) / (H - 0.16), 0, 1); c.C["body"][:, 0] += 360 * u; return c
def n_laugh(B):
    a = lambda s: P(by=(-10, 0, 0), bp=(0, -1.6 + 0.8 * s, 2), sp=(-10 + 6 * s, 0, 0), ch=(-8 + 5 * s, 0, 0), nk=(-10, 0, 0), hd=(-18 + 6 * s, 0, 6), jw=(34 + 8 * s, 0, 0), ar=((-60, 40, 0), 104, (0, 0), 0.4), al=((-90, -10, 0), 6, (0, 0), 0.6)); return B.seq(1.9, (0, P()), (0.25, a(-1), "o"), *[(0.25 + 0.16 * i, a(1 if i % 2 else -1)) for i in range(1, 9)], (1.9, P()))
def n_hide(B):
    """One of three. All of them lean a little when they are put down; one of them cannot keep still."""
    from bosskit import Clip
    c = Clip(3.0, True); c.key("bag", (0, Z, "l"), *[k for t in (0.5, 1.5, 2.5) for k in ((t, Z), (t + 0.07, (0, 0, 9), "o"), (t + 0.17, (0, 0, -8), "io"), (t + 0.27, (0, 0, 5), "io"), (t + 0.37, Z, "io"))], (3.0, Z)); c.key("bag.p", (0, Z), *[k for t in (0.5, 1.5, 2.5) for k in ((t, Z), (t + 0.1, (0, 2.4, 0), "o"), (t + 0.22, Z, "i"))], (3.0, Z)); return c
def n_enrage(B):
    """It will not hold any more. He looks at it; he looks at you; he lets it go, and it is six knives lighter than it was."""
    heave = P(bp=(0, -3.4, 1), sp=(38, 0, 0), ch=(24, 0, 0), nk=(-10, 0, 0), hd=(-14, 0, 0), jw=(20, 0, 0), ar=((-140, 20, 0), 120, (0, 0), 1.0), al=((-140, 20, 0), 120, (0, 0), 1.0)); look = P(bp=(0, -1, 0), sp=(10, 50, 0), ch=(6, 30, 0), nk=(0, 30, 0), hd=(0, 20, 14), ar=((-20, -40, 0), 20, (0, 0), 0.4), al=((-20, -40, 0), 20, (0, 0), 0.4)); out = P(bp=(0, 0, 2), sp=(-14, 0, 0), ch=(-12, 0, 0), hd=(-18, 0, 0), jw=(46, 0, 0), ar=((-50, -90, 0), 10, (0, 0), 1.0), al=((-50, -90, 0), 10, (0, 0), 1.0), fr=(-4, 0, 0), fl=(4, 0, 0)); return shake_(B.seq(3.4, (0, P()), (0.35, look, "io"), (0.7, look), (0.95, heave, "io"), (1.38, {**heave, "bp": (0, -4.4, 1)}), (1.52, out, "oo"), (2.5, out), (3.4, P())), "chest", 2.6, 0.95, 1.45, 3.4)

# ---------------------------------------------------------------- 바락
def c_cut(B, H, side=1):
    """A cutlass is all wrist and shoulder; the good leg goes out, the peg stays."""
    wind = P(by=(0, 18, 0), bp=(0, -1.4, 2.2), sp=(0, 28, 4), ch=(0, 20, 0), nk=(-2, -22, 0), hd=(-6, -24, 0), ar=((-130, -58, 0), 60, (20, 0), 1.0), al=((-14, -40, 0), 50, (0, 0), 1.0), fr=(-6, 0, 0), fl=(5, 0, 0)); cut = P(by=(0, -20, 0), bp=(0, -4.2, -4.4), sp=(20, -26, -4), ch=(12, -20, 0), nk=(-12, 20, 0), hd=(-16, 22, 0), jw=(16, 0, 0), ar=((-56, 30, 0), 8, (46, 0), 1.0), al=((10, -34, 0), 50, (0, 0), 1.0), fr=(-7, 0, 0), fl=(10, 0, 0))
    if side < 0: wind, cut = {**cut, "bp": (0, -2.6, 1.6), "jw": (4, 0, 0), "ar": ((-90, 46, 0), 70, (20, 0), 1.0), "fl": (5, 0, 0), "fr": (-6, 0, 0)}, {**wind, "bp": (0, -3.8, -4.4), "jw": (16, 0, 0), "ar": ((-78, -62, 0), 6, (44, 0), 1.0), "sp": (12, 26, 4), "fl": (10, 0, 0), "fr": (-7, 0, 0)}
    return B.seq(H + 0.95, (0, P()), (H * 0.62, wind, "o"), (H - 0.03, wind), (H + 0.07, cut, "io"), (H + 0.28, cut), (H + 0.95, P()))
LEFT = ((-50, -40, 40), 0, (0, 0), 1.0)                                           # (the big one is his forearm: it points where the arm does)
def c_shot(B, H, side="r", quick=False):
    """Sideways on, one eye down the barrel. You can see him decide."""
    aimed = P(by=(0, -30, 0), bp=(0, -1.4, 1.0), sp=(-2, -14, 0), ch=(0, -10, 0), nk=(0, 24, 0), hd=(0, 26, 8), ar=((-60, -40, 40), 4, (100, 0), 1.0), al=((-20, -30, 0), 70, (0, 0), 1.0), fr=(6, 0, 0), fl=(-6, 0, 0)); kick = {**aimed, "bp": (0, -1.8, 3.0), "sp": (-12, -16, 0), "ch": (-8, -10, 0), "jw": (16, 0, 0), "ar": ((-88, -40, 40), 22, (84, 0), 1.0)}
    if side == "l": aimed, kick = [{**mirror({**p, "ar": a}), "ar": ((-20, -30, 0), 70, (0, 0), 1.0)} for p, a in ((aimed, LEFT), (kick, ((-80, -40, 40), 22, (0, 0), 1.0)))]
    return B.seq(H + 0.9, (0, P()), (H * 0.5, aimed, "o"), (H - 0.02, {**aimed, "bp": (0, -1.8, 1.0)}), (H + 0.05, kick, "i"), (H + 0.26, {**aimed, "bp": (0, -1.4, 1.6)}, "io"), (H + 0.9, P()))
def c_swing(B, H):
    """The arm that is an anchor. It takes the rest of him with it."""
    wind = P(by=(0, -30, 0), bp=(0, -3.6, 1.6), sp=(16, -38, -8), ch=(6, -24, 0), nk=(-8, 34, 0), hd=(-12, 34, 0), al=((46, -40, 0), 8, (0, 0), 1.0), ar=((-60, 10, 0), 60, (10, 0), 1.0), fl=(-7, 0, 0), fr=(5, 0, 0)); go = P(by=(0, 16, 0), bp=(0, -4.6, -3.6), sp=(20, 26, 4), ch=(10, 24, 0), nk=(-12, -22, 0), hd=(-16, -24, 0), jw=(26, 0, 0), al=((-70, 4, 0), 2, (0, 0), 1.0), ar=((30, -50, 0), 50, (10, 0), 1.0), fl=(10, 0, 0), fr=(-6, 0, 0)); past = {**go, "by": (0, 44, 0), "sp": (16, 42, 6), "al": ((-64, 44, 0), 10, (0, 0), 1.0), "hd": (-10, -34, 0)}; return B.seq(H + 1.3, (0, P()), (H * 0.6, wind, "o"), (H - 0.08, {**wind, "bp": (0, -4.4, 2.2)}), (H + 0.05, go, "i"), (H + 0.24, past, "o"), (H + 0.6, past), (H + 1.3, P()))
OUT = 104.0                                                                       # how far the anchor goes: the forearm's own length away, over and over
def links(c, *ks):
    """The anchor, and the chain behind it."""
    v = lambda k: (0, -OUT * k, 0); c.key("p1_anchor.p", *[(t, v(k), *e) for t, k, *e in ks]); [c.key(f"p1_link{i}.p", *[(t, v(k * (i + 0.5) / 14), *e) for t, k, *e in ks]) for i in range(14)]; return c
def pin(c, R, B, at, t0, t1, ta=None):
    """While it is in the ground the anchor stays where it is, whatever he does at the other end: the arm points at it and the chain pays out. From ta it is on its way there."""
    from coil3d import euler
    import bosskit as K
    F = K.TT.flip; keep = {}; q = "clav_l"
    while q: keep[q] = R.bones[q]; q = R.bones[q]["parent"]
    full = R.bones; S = np.append(F(full["arm_l"]["pivot"]), 1); T = np.append(F(at), 1); near = None; ta = t0 if ta is None else ta; c.C["arm_l"] = c.C["arm_l"].copy(); c.C["fore_l"] = c.C["fore_l"].copy(); L = [("p1_anchor.p", 1.0)] + [(f"p1_link{i}.p", (i + 0.5) / 14) for i in range(14)]
    for n, _ in L: c.C[n] = c.C[n].copy()
    for i, t in enumerate(c.T):
        if not ta <= t <= t1: continue
        w = min(1, (t - ta) / 0.08, (t1 - t) / 0.10 if t1 < c.L else 1); near = c.C["arm_l"][i] if near is None else near; R.bones = keep; M = R.fk(c.pose(t))["clav_l"]; R.bones = full; v = (np.linalg.inv(M) @ T)[:3] - S[:3]; d = np.linalg.norm(v); u = v / d; e0 = np.array([0, -1.0, 0]); ax = np.cross(e0, u); s_, c_ = np.linalg.norm(ax), float(e0 @ u); ax = ax / max(s_, 1e-6); X = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); near = np.array(euler(np.eye(3) + s_ * X + (1 - c_) * X @ X, near)); c.C["arm_l"][i] += (near - c.C["arm_l"][i]) * w; c.C["fore_l"][i] *= 1 - w
        w = max(0, min(w, (t - t0) / 0.10))
        for n, k in L: c.C[n][i, 1] += (-(d - 33) * k - c.C[n][i, 1]) * w
    return c
PIN = {"cast": (1.35, 9.0, 1.17), "stuck": (0.0, 2.2)}
CAST = P(by=(0, 14, 0), bp=(0, -4.6, -4.4), sp=(22, 20, 0), ch=(10, 16, 0), nk=(-14, -16, 0), hd=(-16, -18, 0), jw=(30, 0, 0), al=((-108, 6, 0), 0, (0, 0), 1.0), ar=((26, -46, 0), 50, (10, 0), 1.0), fl=(10, 0, 0), fr=(-7, 0, 0))
def c_cast(B, H, out=0.9):
    """Round his head on a yard of chain, twice; and let go."""
    r0 = P(bp=(0, -2.0, 0), sp=(2, -14, 0), ch=(0, -10, 0), nk=(-4, 16, 0), hd=(-8, 16, 0), jw=(16, 0, 0), al=((-164, -16, 0), 24, (0, 0), 1.0), ar=((-50, -10, 0), 60, (10, 0), 1.0), fl=(-6, 0, 0), fr=(6, 0, 0)); c = B.seq(H + out, (0, P()), (H * 0.35, r0, "o"), (H - 0.10, {**r0, "bp": (0, -1.2, 2.6), "sp": (-10, -22, 0)}), (H, CAST, "i"), (H + out, CAST)); m = (c.T > H * 0.3) & (c.T < H - 0.12); u = np.clip((c.T - H * 0.3) / (H * 0.7 - 0.12), 0, 1); k = np.sin(u * math.pi) ** 0.5 * m; c.C["arm_l"] = c.C["arm_l"].copy(); c.C["arm_l"][:, 0] += 24 * k * np.cos(u * 4 * math.pi); c.C["arm_l"][:, 2] += 26 * k * np.sin(u * 4 * math.pi); return links(c, (0, 0.0), (H * 0.3, 0.0), (H * 0.5, 0.10), (H - 0.06, 0.10), (H + 0.16, 1.0, "o"), (H + out, 1.0))
def c_stuck(B):
    """Fast in the ground, a long way off, at the other end of his own arm."""
    pull = lambda k: {**CAST, "by": (-4, 14, 0), "bp": (0, -6.4, -1.0 + 5 * k), "sp": (14 - 24 * k, 16, 0), "ch": (6 - 10 * k, 12, 0), "hd": (-10, -14, 8 * k), "jw": (14 + 20 * k, 0, 0), "al": ((-78, 6, 0), 0, (0, 0), 1.0), "ar": ((-70, 40, 0), 30, (0, 0), 0.8), "fl": (11, 0, 0), "fr": (-3, 0, 0)}; ks = [(0, pull(0))]
    for i in range(3): t = 0.3 + 0.62 * i; ks += [(t, pull(0), "io"), (t + 0.2, pull(1), "i"), (t + 0.38, pull(0.9))]
    c = B.seq(3.0, *ks, (2.1, pull(0), "io"), (2.3, {**pull(1), "bp": (0, -2.4, 7), "by": (-16, 14, 0)}, "oo"), (3.0, P())); return links(shake_(c, "chest", 1.6, 0.4, 2.0, 3.0), (0, 1.0), (2.18, 1.0), (2.46, 0.0, "i"), (3.0, 0.0))
def c_peg(B, H):
    """The wooden one. It has been kicking people for longer than you have been about."""
    up = P(by=(-6, 0, 0), bp=(1.6, 0.2, 2.4), sp=(-8, 0, -6), ch=(-4, 0, 0), hd=(0, 0, 4), ar=((-40, -60, 0), 50, (10, 0), 1.0), al=((-30, -60, 0), 30, (0, 0), 1.0), fr=(4, 12, -20), fl=(0, 0, 0)); out = P(by=(-14, 0, 0), bp=(1.0, -1.4, -4.4), sp=(-4, 0, -6), ch=(4, 0, 0), jw=(20, 0, 0), ar=((10, -70, 0), 30, (10, 0), 1.0), al=((10, -70, 0), 20, (0, 0), 1.0), fr=(19, 12, -70), fl=(-2, 0, 0)); return B.seq(H + 0.8, (0, P()), (H * 0.6, up, "o"), (H, out, "i"), (H + 0.2, out), (H + 0.4, P(bp=(0, -3, -1), fr=(6, 0, 0))), (H + 0.8, P()))
def c_rush(B, H, run_=0.4):
    """The point first, and all of him behind it."""
    low = P(by=(0, 26, 0), bp=(0, -5.0, 3.6), sp=(20, 26, 0), ch=(8, 18, 0), nk=(-10, -26, 0), hd=(-14, -28, 0), ar=((30, -30, 0), 96, (0, 0), 1.0), al=((-80, 6, 0), 10, (0, 0), 1.0), fr=(-9, 0, 0), fl=(7, 0, 0)); go = P(by=(10, -16, 0), bp=(0, -5.4, -4.4), sp=(30, -20, 0), ch=(14, -16, 0), nk=(-22, 18, 0), hd=(-20, 20, 0), jw=(28, 0, 0), ar=((-70, 40, 0), 2, (0, 0), 1.0), al=((40, -40, 0), 30, (0, 0), 1.0), fr=(-11, 1, 30), fl=(13, 0, 0)); return B.seq(H + run_ + 0.9, (0, P()), (H * 0.6, low, "o"), (H - 0.06, {**low, "bp": (0, -6.0, 4.6)}), (H + 0.06, go, "i"), (H + run_, go), (H + run_ + 0.9, P()))
def c_roar(B):
    """일제 사격. The blade goes up, and out there somebody touches off a broadside: 1.0 2.6 4.2 5.8. While it is still coming down he takes his own shots: 3.4 5.0. Then the last ball he has (7.6)."""
    call = P(bp=(0, 0.4, 1), sp=(-10, 0, 0), ch=(-10, 0, 0), nk=(-6, 0, 0), hd=(-14, 0, 0), jw=(44, 0, 0), ar=((-174, -4, 0), 6, (0, 0), 1.0), al=((-20, -50, 0), 50, (0, 0), 1.0)); drop = P(bp=(0, -3.0, -2), sp=(18, 0, 0), ch=(10, 0, 0), hd=(-18, 0, 0), jw=(20, 0, 0), ar=((-88, 0, 0), 4, (0, 0), 1.0), al=((-10, -40, 0), 40, (0, 0), 1.0), fl=(7, 0, 0), fr=(-5, 0, 0)); gun = {**mirror(P(by=(0, -30, 0), bp=(0, -1.4, 1.0), sp=(-2, -14, 0), ch=(0, -10, 0), nk=(0, 24, 0), hd=(0, 26, 8), ar=LEFT, al=((-20, -30, 0), 70, (0, 0), 1.0), fr=(6, 0, 0), fl=(-6, 0, 0)))}; kick = {**gun, "bp": (0, -1.8, 3.0), "sp": (-12, 16, 0), "al": mirror({"ar": ((-80, -40, 40), 22, (0, 0), 1.0)})["al"]}; ks = [(0, P())]
    for i, h in enumerate((1.0, 2.6, 4.2, 5.8)):
        ks += [(h - 0.5, call, "io"), (h - 0.1, call), (h, drop, "i"), (h + 0.2, drop)]
        if i in (1, 2): ks += [(h + 0.5, gun, "io"), (h + 0.78, gun), (h + 0.85, kick, "i"), (h + 1.0, gun, "io")]
    return B.seq(9.0, *ks, (6.6, gun, "io"), (7.56, {**gun, "bp": (0, -2.4, 1)}), (7.65, kick, "i"), (7.9, gun), (9.0, P()))
def c_enrage(B):
    """The coat has caught. He looks down at it, shrugs it off, and there was a gun in there all the time."""
    look = P(bp=(0, -1, 0), sp=(10, 0, 0), ch=(12, 0, 0), nk=(16, 0, 0), hd=(22, 14, 0), ar=((-40, -50, 0), 70, (0, 0), 1.0), al=((-40, -50, 0), 60, (0, 0), 1.0)); beat = lambda s: P(bp=(0.8 * s, -2, 0), sp=(16, 24 * s, 0), ch=(12, 16 * s, 0), nk=(8, 0, 0), hd=(14, -10 * s, 8 * s), jw=(24, 0, 0), ar=((-70, 30 if s > 0 else -30, 0), 80, (0, 0), 1.0), al=((-70, -30 if s > 0 else 30, 0), 60, (0, 0), 1.0)); out = P(bp=(0, 0.4, 2), sp=(-20, 0, 0), ch=(-16, 0, 0), nk=(-8, 0, 0), hd=(-18, 0, 0), jw=(46, 0, 0), ar=((-60, -86, 0), 6, (0, 0), 1.0), al=((-60, -86, 0), 6, (0, 0), 1.0), fr=(-5, 0, 0), fl=(5, 0, 0)); return B.seq(3.4, (0, P()), (0.3, look, "o"), (0.55, look), (0.75, beat(1), "io"), (0.95, beat(-1), "io"), (1.15, beat(1), "io"), (1.36, P(bp=(0, -5, 0), sp=(36, 0, 0), ch=(20, 0, 0), ar=((-80, 40, 0), 100, (0, 0), 1.0), al=((-80, 40, 0), 90, (0, 0), 1.0)), "io"), (1.50, out, "oo"), (2.6, out), (3.4, P()))
from heavymoves import still_form                                             # noqa: E402
HOLD = {"death", "enrage", "down", "stuck", "trip", "cast"}
WU = {"bandit_chief": {"chop1": 13, "chop2": 10, "heavy": 22, "left": 19, "spin": 11, "ram": 14, "leap": 18, "claw1": 9, "claw2": 7},
      "db_goblin_cave": {"stab1": 9, "stab2": 6, "stab3": 13, "swing": 18, "loot": 20, "fan": 12, "flip": 11},
      "db_out_island": {"cut1": 13, "cut2": 9, "shot": 15, "swing": 19, "cast": 25, "peg": 10, "shot2": 9, "rush": 16, "spin": 12}}
def t(k, n): return WU[k][n] / 20
MOVES = {
    "bandit_chief": {"idle": lambda B: idle(B, 0.8), "walk": lambda B: walk(B, 1.05, 6.0, 3.0, 5, 14), "glide": lambda B: run(B, 0.5, 7.0, 3.6, arms=16), "chop1": lambda B: b_chop(B, t("bandit_chief", "chop1")), "chop2": lambda B: b_chop(B, t("bandit_chief", "chop2"), "l"), "heavy": lambda B: b_heavy(B, t("bandit_chief", "heavy")), "stuck": b_stuck, "left": lambda B: b_left(B, t("bandit_chief", "left")), "spin": lambda B: HM.whirl(B, t("bandit_chief", "spin")), "ram": lambda B: b_ram(B, t("bandit_chief", "ram")), "leap": lambda B: b_leap(B, t("bandit_chief", "leap")), "claw1": lambda B: b_claw(B, t("bandit_chief", "claw1")), "claw2": lambda B: b_claw(B, t("bandit_chief", "claw2"), "l"), "down": HM.down, "death": HM.death, "roar": b_roar, "enrage": b_enrage, "changed": still_form},
    "db_goblin_cave": {"idle": n_idle, "walk": lambda B: walk(B, 0.7, 4.6, 2.8, 8, 18), "glide": n_hop, "stab1": lambda B: n_stab(B, t("db_goblin_cave", "stab1")), "stab2": lambda B: n_stab(B, t("db_goblin_cave", "stab2"), "l"), "stab3": lambda B: n_stab(B, t("db_goblin_cave", "stab3"), "r", True), "swing": lambda B: n_swing(B, t("db_goblin_cave", "swing")), "loot": lambda B: n_loot(B, t("db_goblin_cave", "loot")), "run": n_run, "trip": n_trip, "fan": lambda B: n_fan(B, t("db_goblin_cave", "fan")), "flip": lambda B: n_flip(B, t("db_goblin_cave", "flip")), "laugh": n_laugh, "hide": n_hide, "death": HM.death, "enrage": n_enrage, "changed": still_form},
    "db_out_island": {"idle": idle, "walk": lambda B: walk(B, 1.2, 6.4, 2.8, 8, 12), "glide": lambda B: walk(B, 0.7, 8.4, 3.6, 7, 14), "cut1": lambda B: c_cut(B, t("db_out_island", "cut1")), "cut2": lambda B: c_cut(B, t("db_out_island", "cut2"), -1), "shot": lambda B: c_shot(B, t("db_out_island", "shot")), "shot2": lambda B: c_shot(B, t("db_out_island", "shot2"), "l"), "swing": lambda B: c_swing(B, t("db_out_island", "swing")), "cast": lambda B: c_cast(B, t("db_out_island", "cast")), "stuck": c_stuck, "peg": lambda B: c_peg(B, t("db_out_island", "peg")), "spin": lambda B: HM.whirl(B, t("db_out_island", "spin")), "rush": lambda B: c_rush(B, t("db_out_island", "rush")), "down": HM.down, "death": HM.death, "roar": c_roar, "enrage": c_enrage, "changed": still_form}}
