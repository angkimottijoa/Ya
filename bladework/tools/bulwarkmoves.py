"""How the second two of 방어 move (tools/bulwarks.py). Blows fall on the ticks of WU; arcania/add/bp/scripts/boss2_defs_14.js keeps the same.

The giant is a machine: it goes from one stop to the next, and stops dead at each; what is above its hips does not care which way its feet are. The crab is never still: eight feet, and all of them busy."""
import math
import numpy as np
import heavymoves as HM
from bosskit import Clip
from bigbody import mirror
Z = (0, 0, 0)
def P(**k): return k
# ---------------------------------------------------------------- 태엽 거상
def b_idle(B):
    """The key runs down a little at every tick of it."""
    c = B.seq(4.0, (0, P()), loop=True); c.wave("body.p", (0, 0.3, 0), 1); c.wave("head", (0, 7, 0), 1, (0, 0.4, 0)); c.wave("jaw.p", (0, -0.5, 0), 4)
    for i in range(8): c.key("key", (0, Z), (0.5 * i + 0.30, Z), (0.5 * i + 0.38, (0, 0, -45), "o"), (4.0, (0, 0, -45))) if i < 8 else None
    [c.wave(f"arm_{s}", (1.6, 0, 0), 1, p) for s, p in (("r", 0.15), ("l", 0.30))]; return c
def b_walk(B): return HM.walk(B, 1.5, 7.0, 3.2, 4, 12)
def b_glide(B): return HM.walk(B, 0.86, 8.0, 3.6, 4, 14)
def b_punch(B, H, s="r"):
    """Back to the stop; and the forearm comes out of itself."""
    a = P(by=(0, 10, 0), bp=(0, -3.0, 2.6), sp=(0, 0, 0), ch=(4, 12, 0), hd=(-6, -34, 0), tw=30, ar=((-52, -40, 0), 104, (0, 0), 1.0), al=((-58, 8, 0), 60, (0, 0), 1.0), fr=(-7, 0, 0), fl=(7, 0, 0), xr=-1.5); b = P(by=(0, -8, 0), bp=(0, -4.4, -3.6), sp=(12, 0, 0), ch=(10, -8, 0), nk=(-8, 0, 0), hd=(-12, 26, 0), tw=-26, ar=((-88, -2, 0), 4, (0, 0), 1.0), al=((-20, -36, 0), 70, (0, 0), 1.0), fr=(-6, 0, 0), fl=(9, 0, 0), xr=0)
    if s == "l": a, b = ({**mirror(q), "tw": -q["tw"], "xl": q["xr"], "xr": 0} for q in (a, b))
    x = "x" + s; return B.seq(H + 1.0, (0, P()), (H * 0.6, a, "o"), (H - 0.05, a), (H, {**b, x: 6}, "i"), (H + 0.07, {**b, x: 21}, "i"), (H + 0.30, {**b, x: 21}), (H + 0.55, {**b, x: 0}, "io"), (H + 1.0, P()))
def b_hammer(B, H): c = HM.slam(B, H, True); return c
def b_leap(B, H): return HM.leap(B, H, 0.5)
def b_turn(B, H):
    """The feet stay as they are. All of it above the hips goes round."""
    a = P(bp=(0, -3.4, 0), sp=(2, 0, 0), ch=(2, 0, 0), tw=46, hd=(-4, -50, 0), ar=((-40, -30, 0), 70, (0, 0), 1.0), al=((-40, -30, 0), 70, (0, 0), 1.0), fr=(-7, 0, 0), fl=(7, 0, 0)); o = {**a, "hd": (-4, 0, 0), "ar": ((-6, -86, 0), 4, (0, 0), 1.0), "al": ((-6, -86, 0), 4, (0, 0), 1.0), "xr": 12, "xl": 12}
    return B.seq(H + 1.3, (0, P()), (H * 0.7, a, "o"), (H - 0.04, a), (H + 0.08, {**o, "tw": -20}, "i"), (H + 0.30, {**o, "tw": -230}, "l"), (H + 0.60, {**o, "tw": -360}, "o"), (H + 0.80, {**o, "tw": -360, "xr": 0, "xl": 0}), (H + 1.3, P(tw=-360)))
def b_steam(B, H):
    """It leans back, and something in there begins to sing; and then its belly is at you."""
    a = P(bp=(0, -3.4, 3.4), sp=(-14, 0, 0), ch=(-8, 0, 0), nk=(6, 0, 0), hd=(10, 0, 0), ar=((10, -46, 0), 60, (0, 0), 1.0), al=((10, -46, 0), 60, (0, 0), 1.0), fr=(-7, 0, 0), fl=(-5, 0, 0)); b = P(bp=(0, -4.6, -3.4), sp=(-8, 0, 0), ch=(-14, 0, 0), nk=(-4, 0, 0), hd=(-10, 0, 0), jw=(0, 0, 0), ar=((34, -54, 0), 30, (0, 0), 1.0), al=((34, -54, 0), 30, (0, 0), 1.0), fr=(7, 0, 0), fl=(5, 0, 0)); c = B.seq(H + 1.7, (0, P()), (H * 0.6, a, "o"), (H - 0.06, a), (H + 0.04, b, "i"), (H + 0.9, b), (H + 1.7, P()))
    for s, q in (("r", -1), ("l", 1)): c.key(f"p1_door_{s}", (0, Z), (H - 0.2, Z), (H + 0.02, (0, 104 * q, 0), "o"), (H + 0.95, (0, 100 * q, 0)), (H + 1.15, Z, "i"), (H + 1.7, Z))
    r = np.random.default_rng(6); c.key("chest", (0, Z), (H * 0.5, Z), *[(H * 0.5 + 0.05 * i, tuple(r.uniform(-1.6, 1.6, 3)), "l") for i in range(int(H * 0.5 / 0.05))], (H, Z), *[(H + 0.05 * i, tuple(r.uniform(-1.2, 1.2, 3)), "l") for i in range(1, 17)], (H + 0.95, Z), (H + 1.7, Z)); return c
def b_gear(B, H):
    """A hand goes in at its own door, and comes out with a wheel."""
    a = P(bp=(0, -2.0, 1.0), sp=(10, 0, 0), ch=(10, 0, 0), hd=(10, 0, 0), ar=((-34, 44, 0), 92, (0, 0), 0.4), al=((-16, -34, 0), 30, (0, 0), 0.8)); w = P(by=(0, 18, 0), bp=(0, -4.6, 3.0), sp=(16, 0, 0), ch=(8, 16, 0), hd=(-14, -40, 0), tw=36, ar=((54, -30, 0), 12, (10, 0), 1.0), al=((-60, -10, 0), 40, (0, 0), 0.6), fr=(-8, 0, 0), fl=(8, 0, 0)); g = P(by=(0, -8, 0), bp=(0, -5.8, -3.6), sp=(28, 0, 0), ch=(14, -12, 0), nk=(-14, 0, 0), hd=(-16, 26, 0), tw=-30, ar=((-62, 0, 0), 4, (-10, 0), 0.0), al=((20, -46, 0), 34, (0, 0), 0.8), fr=(-7, 0, 0), fl=(10, 0, 0)); return B.seq(H + 1.0, (0, P()), (H * 0.38, a, "o"), (H * 0.5, {**a, "ar": ((-34, 48, 0), 100, (0, 0), 1.0)}), (H - 0.10, w, "io"), (H - 0.02, w), (H + 0.06, g, "i"), (H + 0.36, g), (H + 1.0, P()))
KNEEL = P(bp=(0, -8.6, 0), sp=(26, 0, 0), ch=(18, 0, 0), nk=(4, 0, 0), hd=(12, 0, 0), ar=((-40, -22, 0), 8, (20, 0), 1.0), al=((-40, -22, 0), 8, (20, 0), 1.0), fr=(-8, 0, 30), fl=(6, 0, 0))
def b_wind(B):
    """Down on one knee and both fists; and the key goes round by quarters, the other way (0.6 - 4.2)."""
    ks = [(0, P()), (0.5, KNEEL, "o")]; k = 0; d = 0
    for i in range(9): t = 0.6 + 0.4 * i; ks += [(t, {**KNEEL, "kx": k, "dl": d}), (t + 0.14, {**KNEEL, "kx": k + 90, "dl": d - 26, "ch": (12, 0, 0), "bp": (0, -8.0, 0)}, "o"), (t + 0.26, {**KNEEL, "kx": k + 90, "dl": d - 26}, "io")]; k += 90; d -= 26
    return B.seq(4.8, *ks, (4.3, {**KNEEL, "kx": k, "dl": d, "hd": (-20, 0, 0)}), (4.8, P(kx=k + 0, dl=d)))
def b_sprung(B):
    """The key goes, and everything it had been saving goes with it. Then there is nothing in it at all."""
    up = P(bp=(0, 0.6, 2), sp=(-12, 0, 0), ch=(-14, 0, 0), hd=(-20, 0, 0), ar=((-60, -92, 0), 10, (0, 0), 0.0), al=((-60, -92, 0), 10, (0, 0), 0.0)); lim = P(bp=(0, -7.6, 0.5), sp=(34, 0, 4), ch=(26, 0, 0), nk=(16, 0, 0), hd=(26, 0, 8), ar=((-46, -4, 0), 4, (0, 0), 0.1), al=((-50, -4, 0), 4, (0, 0), 0.1), fr=(-8, 0, 30), fl=(6, 0, 0), kx=-1440, dl=0)
    return B.seq(4.0, (0, P()), (0.12, {**up, "kx": -200, "tw": -40}, "oo"), (0.35, {**up, "kx": -600, "tw": 70, "xr": 14}, "l"), (0.6, {**up, "kx": -1000, "tw": -40, "xl": 14, "bp": (0, -2, -2)}, "l"), (0.9, {**up, "kx": -1300, "tw": 24, "sp": (8, 0, 0)}, "l"), (1.2, lim, "i"), (1.32, {**lim, "bp": (0, -7.0, 0.5)}, "o"), (1.44, lim, "i"), (2.2, {**lim, "tw": 6}), (2.9, {**lim, "tw": -5, "sp": (36, 0, 4)}), (3.7, lim), (4.0, lim))
def b_death(B): return HM.death(B)
ULT = (8, 20, 34, 51, 72, 99, 137)
def b_roar(B):
    """태엽 폭주. It lets go of the spring. The first round is the quickest; each after it is slower, and it stops at each (1.0 + ULT); and the last tick is a long time coming."""
    out = P(bp=(0, -2.8, 0), sp=(2, 0, 0), ch=(0, 0, 0), hd=(-8, 0, 0), ar=((-14, -84, 0), 6, (0, 0), 0.6), al=((-14, -84, 0), 6, (0, 0), 0.6), fr=(-6, 0, 0), fl=(6, 0, 0)); ks = [(0, P()), (0.45, {**KNEEL, "kx": 40}, "o"), (0.86, {**KNEEL, "kx": 60}), (1.0, {**out, "kx": 0}, "i")]; tw = 0; prev = 1.0
    for i, h in enumerate(ULT): t = 1.0 + h / 20; tw -= 360 if i < 6 else 180; ks += [(max(prev + 0.05, t - min(0.62, (t - prev) * 0.75)), {**out, "tw": tw + (360 if i < 6 else 180), "kx": -180 * i}), (t - 0.02, {**out, "tw": tw, "kx": -180 * (i + 1)}, "io"), (t + 0.10, {**out, "tw": tw - 7, "bp": (0, -4.4, 0), "kx": -180 * (i + 1)}, "o")]; prev = t + 0.10
    return B.seq(9.0, *ks, (8.5, {**out, "tw": tw, "sp": (20, 0, 0), "ch": (16, 0, 0)}, "io"), (9.0, P(tw=-360 * round(-tw / 360))))
def b_enrage(B):
    """The doors bulge; and it is out."""
    g = P(bp=(0, -4.0, 1), sp=(20, 0, 0), ch=(16, 0, 0), hd=(14, 0, 0), ar=((-50, 30, 0), 96, (0, 0), 0.6), al=((-50, 30, 0), 96, (0, 0), 0.6)); o = P(bp=(0, -1.0, 1), sp=(-12, 0, 0), ch=(-14, 0, 0), hd=(-16, 0, 0), ar=((-20, -84, 0), 20, (0, 0), 1.0), al=((-20, -84, 0), 20, (0, 0), 1.0), fr=(-5, 0, 0), fl=(5, 0, 0)); c = B.seq(3.4, (0, P()), (0.45, g, "o"), (1.36, {**g, "bp": (0, -5.2, 1), "kx": 300}), (1.48, {**o, "kx": 0}, "o"), (2.0, {**o, "tw": 180, "xr": 14, "xl": 14}, "io"), (2.6, {**o, "tw": 360}, "io"), (3.4, P(tw=360))); r = np.random.default_rng(8)
    c.key("spine.p", (0, Z), (0.45, Z), *[(0.5 + 0.06 * i, tuple(r.uniform(-1, 1, 3) * (0.3 + 0.09 * i)), "l") for i in range(14)], (1.42, Z), (3.4, Z)); [c.key(f"p1_door_{s}", (0, Z), *[(0.62 + 0.24 * i + d, (0, q * v, 0), "l") for i in range(3) for d, v in ((0, 0), (0.05, 14 + 8 * i), (0.16, 0))], (1.36, Z), (1.46, (0, 100 * q, 0), "i"), (3.4, (0, 100 * q, 0))) for s, q in (("r", -1), ("l", 1))]; return c

# ---------------------------------------------------------------- 대게왕
def feet(d=Z, **k):
    from bulwarks import feet as f
    return f(d, **k)
GRP = {"r0": 0.0, "l1": 0.0, "r2": 0.0, "l3": 0.0, "l0": 0.5, "r1": 0.5, "l2": 0.5, "r3": 0.5}
def trot(t, L, S, h, way=(0, 1), lag=0.05):
    """Where the feet are at t: four down while four go over. way: (to its left, ahead)."""
    o = {}
    for k, g in GRP.items(): u = (t / L + g + lag * int(k[1])) % 1.0; s, y = (S * (1 - 4 * u), 0) if u < 0.5 else (S * (-1 + 4 * (u - 0.5)), h * math.sin(2 * math.pi * (u - 0.5))); o[k] = (s * way[0], y, s * way[1])
    return o
def alive(c, n=1, a=1.0):
    """The mouth, the eyes: they never stop."""
    for s, q in (("r", 0), ("l", 0.35)):
        c.wave(f"eye_{s}", (5 * a, 0, 7 * a), n, (q, 0, q + 0.2)); [c.wave(f"mp{j}_{s}_0", (9 * a, 0, 6 * a), 4 * n, (0.2 * j + q, 0, 0.1 * j)) for j in range(3)]; [c.wave(f"feel_{s}_{j}", (4, 6, 0), n, (0.12 * j + q, 0.1 * j, 0)) for j in range(5)]
    return c
def c_idle(B): c = B.seq(4.0, (0, P()), (2.0, P(cr=(60, 16, 60, 10, 30), cl=(60, 0, 54, -4, 6)), "io"), (4.0, P()), loop=True); c.wave("body.p", (0, 0.9, 0), 1); c.wave("body", (1.2, 0, 1.2), 1, (0.2, 0, 0)); c.wave("ship", (0.8, 0, 1.6), 1, (0.3, 0, 0.2)); return alive(c)
def going(B, L, S, h, way, base={}): n = 16; c = B.seq(L, *[(L * i / n, {**base, **trot(L * i / n, L, S, h, way)}, "l") for i in range(n + 1)], loop=True); c.wave("body.p", (0, 0.8, 0), 2, 0.1); c.wave("body", (1.0, 0, 2.2), 1, (0, 0, 0.1)); c.wave("ship", (1.0, 0, 2.6), 1, (0.2, 0, 0.3)); return alive(c)
def c_walk(B): return going(B, 1.0, 6.5, 6.5, (0, 1))
def c_glide(B): return going(B, 0.56, 9.0, 7.5, (-1, 0), P(bp=(0, -1.5, 0), by=(0, 0, 3)))
def brace(a=0): return feet(Z, r0=(-2, 0, 3 + a), l0=(2, 0, 3 + a))
def c_snap(B, H, s="r"):
    """Out from the shoulder, open; and shut on whatever is there."""
    q = 1 if s == "r" else -1; o = "l" if s == "r" else "r"; w = P(by=(2, 13 * q, -4 * q), bp=(2.2 * q, 0.4, 4.0), **{"c" + s: (82, 22, 96, 16, 46), "c" + o: (54, 6, 66, 6, 12)}, ey=(14, 0, 0), **brace()); b = P(by=(5, -17 * q, 4 * q), bp=(-1.5 * q, -2.0, -7.0), **{"c" + s: (6, 0, 6, 0, 44), "c" + o: (80, 10, 60, 0, 12)}, ey=(24, 0, 0), **brace(3)); return alive(B.seq(H + 0.85, (0, P()), (H * 0.62, w, "o"), (H - 0.06, w), (H + 0.02, b, "i"), (H + 0.08, {**b, "c" + s: (6, 4, 6, 2, -4)}, "i"), (H + 0.34, {**b, "c" + s: (8, 4, 8, 2, -2)}), (H + 0.85, P())))
def c_crush(B, H):
    """The great one, straight up; and down like a gate."""
    w = P(by=(-17, 6, -5), bp=(1.5, 5.0, 4.0), cr=(24, 74, 16, 22, 4), cl=(76, -8, 50, -6, 20), ey=(-10, 0, 0), **feet(Z, r0=(-2, 3, 5), l0=(2, 0, 2))); b = P(by=(12, -4, 3), bp=(-1, -5.6, -6.0), cr=(4, -2, 4, 4, -4), cl=(84, 4, 50, -2, 20), ey=(24, 0, 0), sh=(6, 0, 0), **brace(5)); return alive(B.seq(H + 1.15, (0, P()), (H * 0.6, w, "o"), (H - 0.10, {**w, "by": (-20, 7, -5)}), (H, b, "i"), (H + 0.08, {**b, "bp": (-1, -4.8, -6.0)}, "o"), (H + 0.42, b), (H + 1.15, P())))
def c_rush(B, H, run=0.6):
    """It turns its side to you. That is how it runs."""
    low = P(rt=(0, 90, 0), by=(0, 0, 7), bp=(2, -3.5, 0), cr=(70, 0, 70, 0, 6), cl=(20, 10, 90, 10, 20), ey=(0, 0, 14)); L = 0.30; ks = [(0, P()), (0.40, {**low, "rt": (0, 90, 0), **feet((0, 0, 0), r0=(0, 5, 0), l1=(0, 5, 0))}, "io")]
    for i in range(4): t = 0.40 + (H - 0.45) * (i + 1) / 4; ks.append((t, {**low, "by": (0, 0, 7 + 3 * (i % 2)), **feet(Z, **({"l0": (3, 4, 0), "l2": (3, 4, 0), "r1": (3, 4, 0)} if i % 2 == 0 else {}))}, "io"))
    n = int(run / L * 8)
    for i in range(1, n + 1): t = L * i / 8; ks.append((H + t, {**low, "by": (0, 0, -6), "bp": (0, -1.5 + 1.2 * math.sin(4 * math.pi * t / L), 0), **trot(t, L, 14, 9, (1, 0))}, "l"))
    e = H + run; return alive(B.seq(e + 1.0, *ks, (e + 0.16, {**low, "by": (0, 0, 13), "bp": (-3, -5, 0), "sh": (0, 0, -8), **feet((6, 0, 0))}, "o"), (e + 0.45, {**low, "rt": (0, 45, 0), **feet(Z, r0=(0, 5, 0), l1=(0, 5, 0), r2=(0, 5, 0))}), (e + 1.0, P())))
UPRIGHT = P(by=(-60, 0, 0), bp=(0, 13, 9), cr=(74, 34, 30, 20, 46), cl=(74, 34, 30, 20, 46), ey=(-20, 0, 0), ab=0, sh=(-5, 0, 0), **feet(Z, r0=(4, 34, 16), l0=(-4, 34, 16), r1=(0, 15, 10), l1=(0, 15, 10), r2=(0, 0, -7), l2=(0, 0, -7), r3=(0, 0, -9), l3=(0, 0, -9)))
def c_rear(B, H):
    """Up, and up, and there it stands with all its belly to you, taking its time; and then all of it."""
    b = P(by=(7, 0, 0), bp=(0, -9.0, -5), cr=(76, 6, 34, 4, 30), cl=(76, 6, 34, 4, 30), ey=(20, 0, 0), sh=(7, 0, 0), **feet((0, 0, 0), r1=(-4, 0, 0), l1=(4, 0, 0))); u = lambda i: {**UPRIGHT, "by": (-60 - 3 * (i % 2), 0, 4 * (-1) ** i), "r0": (4 - 9 * (i % 2), 34 + 6 * (i % 2), -10), "l0": (-4 + 9 * (i % 2), 40 - 6 * (i % 2), -10)}; ks = [(0, P()), (0.26, P(by=(6, 0, 0), bp=(0, -4, 0)), "o"), (0.75, u(0), "io")]; m = max(1, int((H - 1.0) / 0.26)); ks += [(0.75 + (H - 0.95) * (i + 1) / m, u(i + 1)) for i in range(m)]; return alive(B.seq(H + 1.3, *ks, (H, b, "i"), (H + 0.10, {**b, "bp": (0, -7.4, -5)}, "o"), (H + 0.22, b, "i"), (H + 0.5, b), (H + 1.3, P())))
def c_spin(B, H):
    a = P(rt=(0, 24, 0), bp=(0, -4, 0), cr=(50, 0, 90, 0, 6), cl=(50, 0, 90, 0, 6), **feet(Z)); ks = [(0, P()), (H - 0.08, a, "o")]; n = 14
    for i in range(1, n + 1): u = i / n; ks.append((H + 0.62 * u, P(rt=(0, 24 - 384 * (1 - (1 - u) ** 1.8), 0), bp=(0, -3 + 2 * (i % 2), 0), cr=(94, 4, 6, 0, 30), cl=(94, 4, 6, 0, 30), sh=(0, 0, -9), **trot(i, 4, 5, 6, (1, 0))), "l"))
    return alive(B.seq(H + 1.2, *ks, (H + 0.8, P(rt=(0, -360, 0), bp=(0, -4, 0), sh=(0, 0, 6)), "o"), (H + 1.2, P(rt=(0, -360, 0)))))
def c_foam(B, H):
    """Its mouth works, and works; and it is let go in three heaves."""
    a = P(by=(-10, 0, 0), bp=(0, 3, 3), cr=(74, 6, 40, 0, 10), cl=(74, 6, 40, 0, 10), ey=(-14, 0, 0), **brace()); b = P(by=(9, 0, 0), bp=(0, -2.5, -5), cr=(82, 0, 30, 0, 20), cl=(82, 0, 30, 0, 20), ey=(18, 0, 0), sh=(4, 0, 0), **brace(3)); ks = [(0, P()), (H * 0.7, a, "io")]
    for i in range(3): h = H + 0.28 * i; ks += [(h - 0.10, a), (h, {**b, "by": (9, 16 - 16 * i, 0)}, "i"), (h + 0.08, {**b, "by": (9, 16 - 16 * i, 0)})]
    c = B.seq(H + 1.4, *ks, (H + 0.9, b), (H + 1.4, P())); [c.wave(f"mp{j}_{s}_0", (16, 0, 14 * q), 9, 0.2 * j) for j in range(3) for s, q in (("r", 1), ("l", -1))]; return alive(c)
def c_swing(B, H):
    """All the chain it has, over its head and round. There is no harm in it close by."""
    a = P(by=(-4, -16, 4), bp=(-2, 2.5, 2), cl=(86, 38, 10, 10, -4), cr=(76, -4, 56, -6, 10), an=(120, 16), **brace()); s = lambda y, o: P(by=(-4, 12, -3), bp=(1, 3.0, 0), cl=(o, 42, 6, 8, -4), cr=(80, -6, 50, -6, 10), an=(y, 6), **brace()); c = alive(B.seq(H + 1.4, (0, P()), (H * 0.6, a, "o"), (H - 0.1, {**a, "an": (110, 20)}), (H + 0.08, s(60, 40), "l"), (H + 0.30, s(-90, 10), "l"), (H + 0.54, s(-240, 80), "l"), (H + 0.72, s(-300, 80), "o"), (H + 1.0, P(cl=(76, 10, 40, 0, -4), an=(-240, -30)), "io"), (H + 1.4, P(an=(-210, -60))))); c._lag = 0.02; return c
def c_cast(B, H):
    """Over the top of it, straight at you; and it takes in the chain."""
    a = P(by=(-10, -10, 0), bp=(-1, 3, 5), cl=(30, 66, 20, 20, -4), cr=(76, -4, 56, -6, 10), an=(180, 34), **brace()); g = P(by=(8, 10, 0), bp=(1, -3, -6), cl=(4, 8, 4, 0, -4), cr=(80, -6, 50, -6, 10), ey=(20, 0, 0), an=(2, -4), **brace(4)); c = alive(B.seq(H + 1.5, (0, P()), (H * 0.6, a, "o"), (H - 0.08, {**a, "an": (180, 44)}), (H + 0.06, {**g, "an": (4, 26)}, "i"), (H + 0.16, g, "o"), (H + 0.42, g), (H + 0.72, P(by=(-6, -20, 0), bp=(-2, 1, 5), cl=(80, 10, 80, 0, -4), an=(40, -20), **brace()), "io"), (H + 1.5, P()))); c._lag = 0.016; return c
def c_over(B):
    """It goes past the point where it can come back."""
    k = P(cr=(84, 20, 20, 10, 46), cl=(84, 20, 20, 10, 46), ab=0, ey=(-10, 0, 0)); u = lambda r, y=0: {**k, "by": (-172, 0, r), "bp": (0, 4 + y, 6), "ab": 26, "cr": (84, 30 + 2 * r, 30, 10, 20 + 3 * abs(r)), "cl": (84, 30 - 2 * r, 30, 10, 40 - 3 * abs(r))}; c = B.seq(4.0, (0, {**UPRIGHT}), (0.16, {**k, "by": (-92, 0, 5), "bp": (0, 22, 12)}, "o"), (0.42, u(-7), "i"), (0.52, u(4, 3), "o"), (0.64, u(0), "i"), *[(1.1 + 0.42 * i, u(7 * (-1) ** i)) for i in range(5)], (3.1, u(-14)), (3.32, {**k, "by": (-90, 0, 0), "bp": (0, 20, 8)}, "io"), (3.55, P(by=(8, 0, 0), bp=(0, -6, 0)), "i"), (4.0, P())); c._over = (0.12, 0.36, 3.18, 3.5); return alive(c, 2)
def c_death(B):
    k = P(cr=(84, 20, 20, 10, 46), cl=(84, 20, 20, 10, 46)); c = B.seq(3.6, (0, P()), (0.4, UPRIGHT, "o"), (0.95, {**UPRIGHT, "by": (-70, 0, 6)}), (1.2, {**k, "by": (-110, 0, 5), "bp": (0, 20, 10)}, "i"), (1.5, {**k, "by": (-172, 0, -6), "bp": (0, 4, 6), "ab": 20}, "i"), (1.62, {**k, "by": (-172, 0, 3), "bp": (0, 7, 6), "ab": 20}, "o"), (1.75, {**k, "by": (-172, 0, 0), "bp": (0, 4, 6), "ab": 20}, "i"), (3.6, {**k, "by": (-172, 0, 0), "bp": (0, 4, 6), "ab": 40, "cr": (70, 60, 60, 30, 4), "cl": (70, 60, 60, 30, 4)})); c._over = (0.95, 1.4, 99, 100); return c
def c_roar(B):
    """가라앉은 함대. It digs itself in until there is only wreck; then not that (1.7). It is a long while under. Then all of it comes up at once (1.0 + 121 ticks) and falls (+ 6)."""
    ks = [(0, P()), (0.4, P(by=(-8, 0, 0), bp=(0, 4, 0), cr=(70, 50, 30, 20, 40), cl=(70, 50, 30, 20, 40)), "o"), (0.7, P(by=(6, 0, 0), bp=(0, -8, 0)), "i")]
    for i in range(6): ks.append((0.8 + 0.15 * i, P(by=(3, 0, 8 * (-1) ** i), rp=(0, -4 - 13 * i, 0), cr=(80, -10, 40, 0, 10), cl=(80, -10, 40, 0, 10), **trot(i, 2, 5, 8, (1, 0))), "l"))
    H = 1.0 + 121 / 20; dn = P(rp=(0, -118, 0)); air = P(by=(-22, 0, 0), rp=(0, 34, 0), bp=(0, 4, 0), cr=(84, 50, 14, 20, 46), cl=(84, 50, 14, 20, 46), **feet((0, 4, 0), r0=(10, 0, 0), l0=(-10, 0, 0))); hit = P(by=(6, 0, 0), bp=(0, -9.5, 0), cr=(84, 4, 30, 4, 30), cl=(84, 4, 30, 4, 30), sh=(8, 0, 0)); return alive(B.seq(8.6, *ks, (1.95, dn, "i"), (H - 0.05, dn), (H + 0.10, air, "o"), (H + 0.16, air), (H + 0.30, hit, "i"), (H + 0.42, {**hit, "bp": (0, -7.5, 0)}, "o"), (H + 0.9, hit), (8.6, P())), 3)
def c_enrage(B):
    """It shakes itself, as you would with somebody on your back; and she goes to pieces."""
    r = np.random.default_rng(5); g = P(bp=(0, -8, 0), by=(6, 0, 0), cr=(40, -6, 90, 0, 4), cl=(40, -6, 90, 0, 4), ey=(20, 0, 0)); up = P(by=(-16, 0, 0), bp=(0, 6, 0), cr=(84, 46, 16, 20, 46), cl=(84, 46, 16, 20, 46), ey=(-20, 0, 0)); ks = [(0, P()), (0.4, g, "o")] + [(0.5 + 0.11 * i, {**g, "by": (6, 5 * (-1) ** i, (5 + i) * (-1) ** i), "sh": (0, 0, -(6 + 1.5 * i) * (-1) ** i)}, "io") for i in range(8)]; return alive(B.seq(3.4, *ks, (1.40, {**g, "bp": (0, -10, 0)}, "io"), (1.52, up, "o"), (2.6, {**up, "by": (-13, 0, 3)}), (3.4, P())), 2)
def still(B): c = Clip(2.0, True); c.key("root", (0, Z)); return c

HOLD = {"death", "enrage", "sprung", "wind", "over"}
WU = {"db_spare_bronze": {"punch1": 15, "punch2": 11, "hammer": 21, "turn": 14, "steam": 20, "gear": 19, "leap": 24},
      "db_spare_crab": {"snap1": 13, "snap2": 10, "crush": 18, "rush": 18, "rear": 36, "spin": 13, "foam": 18, "swing": 18, "cast": 17}}
def t(k, n): return WU[k][n] / 20
B_, C_ = "db_spare_bronze", "db_spare_crab"
MOVES = {
    B_: {"idle": b_idle, "walk": b_walk, "glide": b_glide, "punch1": lambda B: b_punch(B, t(B_, "punch1")), "punch2": lambda B: b_punch(B, t(B_, "punch2"), "l"), "hammer": lambda B: b_hammer(B, t(B_, "hammer")), "turn": lambda B: b_turn(B, t(B_, "turn")), "steam": lambda B: b_steam(B, t(B_, "steam")), "gear": lambda B: b_gear(B, t(B_, "gear")), "leap": lambda B: b_leap(B, t(B_, "leap")), "wind": b_wind, "sprung": b_sprung, "death": b_death, "roar": b_roar, "enrage": b_enrage, "changed": still},
    C_: {"idle": c_idle, "walk": c_walk, "glide": c_glide, "snap1": lambda B: c_snap(B, t(C_, "snap1")), "snap2": lambda B: c_snap(B, t(C_, "snap2"), "l"), "crush": lambda B: c_crush(B, t(C_, "crush")), "rush": lambda B: c_rush(B, t(C_, "rush")), "rear": lambda B: c_rear(B, t(C_, "rear")), "spin": lambda B: c_spin(B, t(C_, "spin")), "foam": lambda B: c_foam(B, t(C_, "foam")), "swing": lambda B: c_swing(B, t(C_, "swing")), "cast": lambda B: c_cast(B, t(C_, "cast")), "over": c_over, "death": c_death, "roar": c_roar, "enrage": c_enrage, "changed": still}}
