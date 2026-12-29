"""Three knights who fight as another player would (docs/rivals.md). A head and more taller than a player, in full plate; their bones bear the names of the player's own, so that
every clip a player has is theirs, and what they hold is part of the body.

  serion     세리온  월광 기사   silver over navy, a drawn-out visor, a white plume, the moon on the cloak. A long sword
  mirelle 미렐  호접 기사   black violet and gold, narrow, a mantle in four wings. Two short blades
  garrod     가로드  화산 기사   black iron with the fire still in it, horns, a torn cloak. A greatsword

    python3 tools/rivals.py out_dir [key]        (four views of each)"""
import math, os, sys
import numpy as np
from PIL import Image
import bosskit as K, bigbody as BB
from bosskit import A, Rig, STYLES, hsh, mix
from bigbody import blob, round_
import titans as TT

def _plate(w, h, f, base, seed, g, dents=0.0, flutes=0, wear=0.10, dark=0.62):
    """Polished plate: the sky along the top of it, a dark horizon, the light thrown back from the ground; turned like a drum from side to side; a line cut along the rim, rivets, old scratches."""
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None]; n = hsh(w, h, seed); r = np.random.default_rng(seed)
    v = np.interp(y, (0, 0.10, 0.42, 0.56, 0.68, 0.86, 1), (1.06, 1.20, 1.04, dark + 0.20, 0.90, 1.02, 0.80)) if h >= 5 else 1.08 - 0.22 * y
    v = v * (0.93 + 0.30 * np.exp(-((x + 0.38) / 0.22) ** 2) - 0.10 * np.clip(x, 0, 1) ** 2) + 0.05 * (n - 0.5)
    if flutes and w >= 7 and h >= 7 and f < 4: k = np.arange(w) % flutes; v = v * np.where(k == 0, 0.76, np.where(k == 1, 1.18, 1.0))[None]
    if dents: q = np.array([[_h(x_ // 3, y_ // 3, seed) for x_ in range(w)] for y_ in range(h)]); v = v + dents * (q - 0.5)
    c = np.asarray(base, float) * v[..., None]; c = c + A(-6, -2, 10) * (1 - v).clip(0)[..., None] * 1.6 + A(10, 8, 2) * (v - 1.05).clip(0)[..., None] * 4      # (cold in the dark, warm in the light)
    if min(w, h) >= 7 and f < 4:
        c[1, 1:-1] *= 0.70; c[-2, 1:-1] *= 0.62; c[2, 1:-1] = c[2, 1:-1] * 1.10 + 8
        if w >= 12 and h >= 8:
            for X in (2, w - 3): c[h // 2 - 1, X] = c[h // 2 - 1, X] * 1.4 + 26; c[h // 2, X] *= 0.5
        for _ in range(max(1, w * h // 90)): X, Y, L = r.integers(0, w), r.integers(0, h), r.integers(2, 6); [c.__setitem__((min(h - 1, Y + j), min(w - 1, X + j // 2)), c[min(h - 1, Y + j), min(w - 1, X + j // 2)] * 1.16 + 6) for j in range(L)]
    if h >= 3 and f < 4: c[0] = c[0] * (1.12 + wear) + 60 * wear + 8 * (n[0][:, None] > 0.6); c[-1] = c[-1] * 0.60
    if w >= 4 and f < 4: c[:, 0] = c[:, 0] * 1.12 + 6; c[:, -1] = c[:, -1] * 0.76
    return c, None
_h = TT._hash
def steelp(w, h, f, base, seed, g): return _plate(w, h, f, base, seed, g)
def fluted(w, h, f, base, seed, g): return _plate(w, h, f, base, seed, g, flutes=4)
def forged(w, h, f, base, seed, g): return _plate(w, h, f, base, seed, g, dents=0.16, wear=0.34, dark=0.66)
def gilt(w, h, f, base, seed, g):
    """Gilding: beaded where there is room for it."""
    x = np.arange(w)[None]; y = np.linspace(0, 1, h)[:, None]; v = np.interp(y, (0, 0.2, 0.6, 1), (1.22, 1.10, 0.84, 0.70)) * (1.0 + (0.14 * np.where(x % 3 == 1, 1, -0.6) if f < 4 else 0)) + 0.05 * (hsh(w, h, seed) - 0.5); return np.asarray(base, float) * (v * np.ones((h, w)))[..., None] + A(14, 8, 0) * (v * np.ones((h, w)) > 1.15)[..., None], None
def mail(w, h, f, base, seed, g):
    x, y = np.meshgrid(np.arange(w), np.arange(h)); v = np.where((x + y) % 2 == 0, 1.18, 0.74) * (0.94 + 0.12 * hsh(w, h, seed)); return np.asarray(base, float) * v[..., None], None
def edge(w, h, f, base, seed, g):
    """A blade: dark down the middle of its flat, bright at both edges."""
    y = np.abs(np.linspace(-1, 1, h))[:, None]; v = (0.78 + 0.42 * y ** 1.5) * (0.97 + 0.06 * hsh(w, h, seed)); return np.asarray(base, float) * v[..., None], None
def lava(w, h, f, base, seed, g):
    n = hsh(w, h, seed); c = mix(np.asarray(base, float) * np.ones((h, w, 1)), (255, 214, 120), (n > 0.62) * 0.8); return mix(c, (196, 58, 18), (n < 0.22) * 0.8), None
for f_ in (steelp, fluted, forged, gilt, mail, edge, lava): STYLES[f_.__name__] = f_

PAL = {
    "sv": ((168, 178, 200), "steelp"), "svL": ((206, 214, 230), "steelp"), "svF": ((178, 188, 210), "fluted"), "vlF": ((86, 70, 116), "fluted"), "svD": ((112, 122, 148), "steelp"), "nv": ((46, 58, 98), "steelp"), "nvD": ((30, 38, 68), "steelp"), "nvC": ((38, 50, 92), "silk"), "nvCD": ((26, 34, 64), "silk"), "gd": ((214, 178, 104), "gilt"), "gdD": ((156, 122, 66), "gilt"), "moon": ((236, 240, 255), "gilt"), "white": ((226, 228, 236), "hair"),
    "vl": ((74, 60, 100), "steelp"), "vlL": ((112, 94, 146), "steelp"), "vlD": ((38, 30, 54), "steelp"), "wingC": ((84, 54, 132), "silk"), "wingD": ((34, 24, 52), "silk"), "hairV": ((74, 52, 98), "hair"),
    "bk": ((76, 73, 80), "forged"), "bkL": ((110, 107, 115), "forged"), "bkD": ((42, 40, 47), "forged"), "rd": ((124, 40, 28), "silk"), "rdD": ((78, 26, 22), "silk"), "br": ((168, 112, 58), "gilt"), "brD": ((112, 72, 40), "gilt"), "fur": ((70, 54, 44), "fur"), "furD": ((46, 36, 32), "fur"), "horn": ((186, 172, 148), "bone"), "hornD": ((92, 80, 72), "bone"), "hot": ((255, 132, 40), "lava"),
    "mail": ((74, 78, 92), "mail"), "mailD": ((44, 42, 54), "mail"), "dark": ((16, 16, 24), "cloth"), "hide": ((62, 46, 40), "hide"),
    "eyeB": ((170, 226, 255), "glow"), "eyeV": ((236, 170, 255), "glow"), "eyeR": ((255, 150, 50), "glow"), "bladeM": ((206, 220, 244), "edge"), "bladeE": ((148, 190, 246), "glow"), "bladeV": ((190, 172, 226), "edge"), "slab": ((58, 52, 56), "forged"),
}
HIP, KNEE, NECK, SH, EL, HAND = 15.0, 7.7, 28.0, 25.6, 20.4, 16.2      # (up: hips, knees, neck, shoulders, elbows, the hand's pivot)

def frame(R, ax=6.4, lx=2.5):
    b = R.bone; b("bw_fp", None, (0, NECK, 0)); b("root", "bw_fp", (0, 0, 0)); b("waist", "root", (0, HIP, 0)); b("body", "waist", (0, NECK, 0)); b("head", "body", (0, NECK, 0))
    for s, sd in ((-1, "right"), (1, "left")):
        b(sd + "Arm", "body", ((ax - 1) * s, SH, 0)); b(sd + "Forearm", sd + "Arm", (ax * s, EL, 0)); b(sd + "Item", sd + "Forearm", (ax * s, HAND, 1)); b(sd + "Leg", "root", (lx * s, HIP, 0)); b(sd + "Shin", sd + "Leg", (lx * s, KNEE, 0))
import rig as PR
def _dirs(): 
    v = PR._rot(0, 90, 0) @ PR.flip((0, 0, -1)); return 1 if -v[0] > 0 else -1                    # (which way a turn of +90 takes what faces ahead: to +x or to -x)
YS = _dirs()
def leaf(R, b, c, at, size, phi, th, k):
    """One plate. Before it is turned it faces ahead (-z) at `at` from c; it is then tipped by phi (its foot goes out) and swung round c to look toward th (0 ahead, 90 to +x)."""
    c = A(*c); p = A(*at); q = PR.flip(PR._rot(phi, 0, 0).T @ PR.flip(p)); o = c + q - A(*size) / 2; R.cube(b, tuple(o), tuple(size), k, rot=(phi, YS * th, 0), pivot=tuple(c))
T8 = 2 * math.tan(math.pi / 8)
def ring(R, b, c, r, h, k, dirs=range(0, 360, 45), t=0.7, phi=0.0, rim=None, top=None, over=0.12):
    """Plates standing in an eighth-turn ring round c. rim, top: a gilt edge below, above."""
    e = math.sin(math.radians(phi)) * h / 2
    for th in dirs:
        leaf(R, b, c, (0, 0, -(r - t / 2)), (T8 * r + over, h, t), phi, th, k)
        if rim: leaf(R, b, c, (0, -h / 2 + 0.1, -(r - t / 2 + e + 0.06)), (T8 * (r + abs(e)) + over + 0.08, 0.42, t + 0.24), phi, th, rim)
        if top: leaf(R, b, c, (0, h / 2 - 0.1, -(r - t / 2 - e + 0.06)), (T8 * (r + abs(e)) + over + 0.08, 0.36, t + 0.2), phi, th, top)
def oval(R, b, c, dx, r, h, k, dirs=(0, 45, 90, 135, 180), **kw):
    """The same, drawn out sideways: two half rings, dx to either side."""
    for s in (-1, 1): ring(R, b, (c[0] + dx * s, c[1], c[2]), r, h, k, [d * s for d in dirs], **kw)
def dome(R, b, c, r, k, ks=None, dirs=range(0, 360, 45), t=0.7, tiers=(30, 62), sq=1.0, cap=True):
    """A bowl turned down: a cap and rows of plates leaning on it."""
    da = tiers[1] - tiers[0] if len(tiers) > 1 else 34; hh = 2 * r * math.tan(math.radians(da / 2)) + 0.25; c = A(*c)
    if cap: w = 2 * r * math.sin(math.radians(tiers[0] - da / 2 + 6)); R.cube(b, tuple(c + A(-w / 2, r * sq - t, -w / 2)), (w, t, w), k); R.cube(b, tuple(c + A(-w / 2, r * sq - t + 0.02, -w / 2)), (w, t, w), k, rot=(0, 45, 0), pivot=tuple(c))
    for i, a in enumerate(tiers):
        rr = math.radians(a); y, z = (r - t / 2) * math.cos(rr) * sq, (r - t / 2) * math.sin(rr); w = T8 * r * math.sin(min(math.pi / 2, rr + math.radians(da * 0.42))) + 0.2
        for th in dirs: leaf(R, b, c, (0, y, -z), (w, hh, t), (90 - a) * PS, th, (ks or k) if i else k)
_v = PR._rot(30, 0, 0) @ PR.flip((0, -1, 0)); PS = 1 if _v[2] < 0 else -1                          # (the sign by which a plate's foot goes out ahead)
def suit(R, m, ax=6.4, lx=2.5, w=1.0, lames=3, spike=0.0):
    """The harness itself. m: stuffs (A plate, B its darker, L its lighter, T trim, M mail, C cloth, F the great plates); w: how broad; lames: how many plates below the shoulder's dome."""
    A_, B_, L_, T, M, C, F_ = m; q = R.cube; P = PS
    # the trunk: mail; a breast that swells and is drawn in to the waist, with a ridge; the back; the gorget
    q("body", (-3.0 * w, 15.0, -1.9), (6.0 * w, 12.4, 3.8), M); dx, r = 1.75 * w, 2.75 * w; z0 = 0.05
    oval(R, "body", (0, 25.9, z0), dx, r - 0.10, 2.9, F_, phi=11 * P); oval(R, "body", (0, 23.3, z0), dx, r + 0.22, 3.0, F_, phi=-2 * P); oval(R, "body", (0, 20.9, z0), dx - 0.25, r - 0.10, 2.7, A_, phi=-14 * P); oval(R, "body", (0, 19.2, z0), dx - 0.5, r - 0.42, 1.3, B_, phi=8 * P, rim=T)
    for s in (-1, 1): q("body", (0.0 if s > 0 else -2.7 * w, 21.4, -r - 0.95), (2.7 * w, 5.0, 1.0), L_, rot=(-3 * P, YS * 15 * s, 0), pivot=(0, 24, -r - 0.9)); q("body", (0.0 if s > 0 else -2.2 * w, 19.6, -r - 0.62), (2.2 * w, 2.5, 0.9), A_, rot=(-13 * P, YS * 15 * s, 0), pivot=(0, 21.6, -r - 0.8)); q("body", (0.05 if s > 0 else -3.4 * w, 26.5, -r - 0.35), (3.35 * w, 0.55, 0.9), T, rot=(0, YS * 13 * s, 6 * s), pivot=(0, 26.8, -r - 0.3))
    q("body", (-0.28, 19.8, -r - 1.12), (0.56, 6.9, 0.7), T, rot=(-3 * P, 0, 0), pivot=(0, 24, -r)); q("body", (-0.5, 19.4, r - 0.1), (1.0, 7.4, 0.6), B_)
    ring(R, "body", (0, 27.9, 0), 3.0, 1.3, B_, phi=28 * P, rim=T); ring(R, "body", (0, 28.8, 0), 2.45, 1.5, A_, phi=4 * P, top=T)
    # belt; and below it the faulds, hoop under hoop, each wider
    oval(R, "body", (0, 17.7, z0), dx - 0.45, r - 0.40, 1.2, "hide"); q("body", (-1.05, 16.9, -r - 0.45), (2.1, 1.9, 0.8), T); q("body", (-0.6, 17.3, -r - 0.6), (1.2, 1.1, 0.5), B_)
    for j in range(3): oval(R, "body", (0, 16.4 - 1.25 * j, z0), dx - 0.35 + 0.12 * j, r - 0.10 + 0.24 * j, 1.55, (A_, B_, A_)[j], phi=13 * P, rim=T if j == 2 else None)
    oval(R, "body", (0, 12.3, z0), dx - 0.2, r - 0.15, 2.0, M, t=0.4, phi=6 * P)
    for s, sd in ((-1, "right"), (1, "left")):
        x = ax * s; a, f, l, n = sd + "Arm", sd + "Forearm", sd + "Leg", sd + "Shin"; X = lx * s; half = [d * s for d in (0, 45, 90, 135, 180)]
        # the shoulder: a dome with its rim, set leaning; plates below it, one inside another, about the arm
        q(a, (x - 1.55, EL, -1.55), (3.1, 5.6, 3.1), M); d = R.bone(f"pau_{sd[0]}", a, (x, SH - 0.6, 0), (0, 0, -15 * s)); D = 3.35 * w; cx = x + 0.35 * s; yc = SH - 0.9
        dome(R, d, (cx, yc, 0), D, L_, F_, t=0.75); ring(R, d, (cx, yc - 0.35, 0), D + 0.12, 1.5, A_, t=0.8, phi=6 * P, rim=T)
        for th in (0, 90, 180): [leaf(R, d, (cx, yc, 0), (0, (D + 0.12) * math.cos(math.radians(e)), -(D + 0.12) * math.sin(math.radians(e))), (0.5, D * 0.62, 0.5), (90 - e) * P, th * s, T) for e in (30, 62)]
        for j in range(lames): ring(R, a, (x + 0.2 * s, SH - 2.6 - 1.15 * j, 0), (2.75 - 0.20 * j) * w, 1.5, (B_, A_, B_)[j], [*half, -45 * s], t=0.6, phi=9 * P, rim=T if j == lames - 1 else None)
        if spike:      # the raised plate that guards the neck
            [leaf(R, d, (cx, yc + D * 0.62, 0), (0, 1.1 * spike, -D * 0.62), (T8 * D * 0.72, 2.6 * spike, 0.6), 0, th * s, A_) for th in (-45, -90, -135)]; [leaf(R, d, (cx, yc + D * 0.62, 0), (0, 2.45 * spike, -D * 0.62), (T8 * D * 0.74, 0.4, 0.8), 0, th * s, T) for th in (-45, -90, -135)]
        round_(R, "body", (4.3 * w * s, 25.4, -r - 0.35), 1.0 * w, 0.6, L_, "z"); round_(R, "body", (4.3 * w * s, 25.4, -r - 0.6), 0.45 * w, 0.5, T, "z")
        # elbow: a cup and the wing of it; vambrace; a gauntlet with a long flared cuff; the fingers in plates
        q(f, (x - 1.45, HAND - 0.4, -1.45), (2.9, 5.2, 2.9), M); dome(R, f, (x, EL - 0.3, 0.2), 2.15 * w, L_, A_, t=0.5, tiers=(45, 85)); leaf(R, f, (x, EL - 0.2, 0.2), (0, 0, -2.35 * w), (3.0, 2.6, 0.45), 0, 90 * s, A_); leaf(R, f, (x, EL - 0.2, 0.2), (0, 0, -2.6 * w), (1.3, 3.2, 0.4), 0, 90 * s, T)
        ring(R, f, (x, EL - 2.6, 0), 2.05 * w, 2.4, F_, t=0.55, phi=-5 * P); ring(R, f, (x, HAND + 0.6, 0), 2.10 * w, 2.3, A_, t=0.55, phi=16 * P, top=T); ring(R, f, (x, HAND - 0.75, 0), 1.95 * w, 0.8, B_, t=0.6)
        q(f, (x - 1.45, HAND - 3.2, -1.6), (2.9, 2.6, 3.2), "hide"); [q(f, (x + 0.75 * s - 0.95, HAND - 1.9 - 0.02 * i, -1.75 + 0.88 * i), (1.9, 1.5, 0.8), A_, rot=(0, 0, -10 * s), pivot=(x, HAND - 1, 0)) for i in range(4)]; [q(f, (x + 0.55 * s - 1.15, HAND - 3.45 + 0.03 * (i % 2), -1.75 + 0.88 * i), (2.3, 1.7, 0.78), (L_, A_)[i % 2]) for i in range(4)]; q(f, (x + 1.35 * s - 0.4, HAND - 2.1, -1.8), (0.8, 0.45, 3.6), T)
        # the leg: cuisse in plates round the front and the outside, the knee's cup and wing, a greave that swells at the calf, the long foot in lames
        q(l, (X - 1.65, KNEE, -1.65), (3.3, 7.3, 3.3), M); fr = [*half[:4], -45 * s]; ring(R, l, (X, KNEE + 4.5, 0), 2.20 * w, 4.0, F_, fr, t=0.6, phi=-5 * P, top=T); ring(R, l, (X, KNEE + 1.9, 0), 2.08 * w, 1.7, B_, fr, t=0.6)
        c = X + 0.45 * s; t = R.bone(f"tas_{sd[0]}", "body", (c, 13.4, -r + 0.2)); zz = -r - 0.35
        for e, tw, x0 in ((0, 2.0, 0), (1, 1.7, 1.55)): q(t, (c + x0 * s - tw / 2 * w - (0.0 if e else 0.5 * s), 9.4, zz - 0.35), (tw * w, 4.0, 0.6), (F_, A_)[e], rot=(-6 * P, YS * 38 * s * e, 0), pivot=(c + 0.8 * s, 13.4, zz)); q(t, (c + x0 * s - tw / 2 * w - (0.0 if e else 0.5 * s), 8.1, zz - 0.35), (tw * w * 0.92, 1.6, 0.5), B_, rot=(-6 * P, YS * 38 * s * e, 0), pivot=(c + 0.8 * s, 13.4, zz)); q(t, (c + x0 * s - tw / 2 * w - 0.06 - (0.0 if e else 0.5 * s), 7.9, zz - 0.45), (tw * w * 0.92 + 0.12, 0.4, 0.75), T, rot=(-6 * P, YS * 38 * s * e, 0), pivot=(c + 0.8 * s, 13.4, zz))
        leaf(R, l, (X, 13.0, 0), (0, -1.2, -2.75 * w), (3.6, 4.6, 0.55), 6 * P, 90 * s, F_); leaf(R, l, (X, 13.0, 0), (0, -3.5, -2.98 * w), (3.7, 0.4, 0.75), 6 * P, 90 * s, T)
        q(n, (X - 1.6, 0.9, -1.6), (3.2, 7.2, 3.2), M); dome(R, n, (X, KNEE - 0.2, -0.35), 2.35 * w, L_, L_, dirs=fr, t=0.55, tiers=(40, 76)); ring(R, n, (X, KNEE - 0.9, -0.35), 2.30 * w, 1.0, A_, fr, t=0.55, phi=-14 * P, rim=T); leaf(R, n, (X, KNEE, 0), (0, 0, -2.5 * w), (2.4, 2.6, 0.4), 0, 90 * s, A_); leaf(R, n, (X, KNEE, 0), (0, 0, -2.72 * w), (0.9, 3.2, 0.4), 0, 90 * s, T)
        ring(R, n, (X, 4.9, 0.15), 2.18 * w, 2.9, F_, t=0.55, phi=-5 * P); ring(R, n, (X, 2.5, 0.05), 1.95 * w, 2.3, A_, t=0.55, phi=-3 * P); q(n, (X - 0.28, 1.6, -2.35 * w), (0.56, 5.0, 0.6), T); ring(R, n, (X, 1.35, 0), 2.0 * w, 0.7, B_, t=0.6, phi=10 * P)
        for j in range(4): e = (1.72 - 0.26 * j) * w; q(n, (X - e, 0, -2.2 - 1.15 * j), (2 * e, 1.9 - 0.34 * j, 1.45), (A_, B_)[j % 2], rot=(-4, 0, 0), pivot=(X, 0, -2)); 
        q(n, (X - 1.5 * w, 0, -1.6), (3.0 * w, 1.5, 3.9), B_); q(n, (X - 0.25, 1.0, -5.6), (0.5, 0.9, 3.4), T, rot=(16, 0, 0), pivot=(X, 1.4, -3))
def cape(R, ch, cols, w, lens, kinds, hem=None, z=3.5, y=27.2, t=0.55, name="cape", out=0.12, parent="body", spread=0.0):
    """A cloak in columns, each a chain: they part a little when it swings."""
    n = len(cols)
    for i, x in enumerate(cols):
        ns = [f"{name}{i}_{j}" for j in range(len(lens))]; ch.append(ns); d = A(spread * (x / max(1e-6, max(map(abs, cols)))) if max(map(abs, cols)) else 0, -1, out); d = d / np.linalg.norm(d); p = A(x, y, z + 0.12 * (i % 2)); par = parent; r = TT._aim(tuple(d)); tot = sum(lens); L = 0
        for j, (b, l) in enumerate(zip(ns, lens)):
            R.bone(b, par, tuple(p)); ww = w[0] + (w[1] - w[0]) * j / max(1, len(lens) - 1); tilt = math.degrees(math.atan2(out, 1)); roll = -math.degrees(math.atan2(d[0], 1)); k = kinds[(i + j) % len(kinds)] if len(kinds) > 1 else kinds[0]
            R.cube(b, tuple(p + A(-ww / 2, -l - 0.15, -t / 2)), (ww, l + 0.35, t), k, rot=(-tilt, 0, roll), pivot=tuple(p), grad=(L / tot, (L + l) / tot))
            if hem and j == len(lens) - 1: R.cube(b, tuple(p + A(-ww / 2 - 0.08, -l - 0.3, -t / 2 - 0.1)), (ww + 0.16, 0.8, t + 0.2), hem, rot=(-tilt, 0, roll), pivot=tuple(p))
            p = p + d * l; L += l; par = b
def horn(R, b, p, d, n, l, w0, w1, bend, k): R.curve(b, p, TT._aim(A(*d)), n, l, w0, w1, bend, k)

# ================================================================ 세리온: the moon
def crest(f, w, h):
    if f != 1: return None
    y, x = np.mgrid[0:h, 0:w]; u, v = (x + 0.5) / w - 0.5, (y + 0.5) / h - 0.5; c = np.zeros((h, w, 3)); c[:] = (38, 50, 92); m = (np.hypot(u, v) < 0.40) & (np.hypot(u - 0.02, v + 0.19) > 0.35); c[m] = (232, 236, 250); return c
def serion():
    R = Rig("serion", 1024, PAL, 4); ch = []; frame(R); suit(R, ("sv", "svD", "svL", "gd", "mail", "nvC", "svF"), spike=1.0); q = R.cube; H = "head"
    # over the plate, navy: a sash across, a long tabard before and behind, the cloak in three
    cape(R, ch, (0,), (3.6, 4.2), (4.0, 3.8, 3.4), ("nvC",), "gd", z=-3.35, y=14.6, t=0.45, name="tab", out=-0.06); q("tab0_1", (-1.6, 7.6, -4.05), (3.2, 3.2, 0.3), "nvC", art=crest, den=5)
    cape(R, ch, (-3.3, 0, 3.3), (4.0, 5.7), (5.4, 5.2, 5.0, 4.8, 4.2), ("nvC",), "gd", spread=0.14); pv = R.bones["cape1_1"]["pivot"]; q("cape1_1", (-2.0, pv[1] - 4.6, pv[2] + 0.32), (4.0, 4.0, 0.25), "nvC", rot=(-7, 0, 0), pivot=tuple(pv), art=lambda f, w, h: crest(1, w, h) if f == 3 else None, den=5); q("body", (-5.2, 26.4, 2.4), (10.4, 1.7, 1.9), "nvCD"); [round_(R, "body", (4.2 * s, 26.0, -3.6), 0.95, 0.8, "gd", "z") for s in (-1, 1)]
    # the helm: a round skull with a comb, a visor drawn out to a beak, one slit with a cold light behind it; the plume falls behind
    q(H, (-2.2, 28.6, -2.2), (4.4, 5.0, 4.4), "dark"); dome(R, H, (0, 32.2, 0), 3.45, "sv", "svF", t=0.6); ring(R, H, (0, 31.0, 0.1), 3.38, 3.4, "sv", (90, 135, 180, 225, 270), t=0.6); ring(R, H, (0, 29.2, 0.1), 3.30, 1.7, "svD", (90, 135, 180, 225, 270), t=0.6, phi=12 * PS, rim="gd"); ring(R, H, (0, 32.7, 0), 3.55, 0.55, "gd", t=0.5)
    for s in (-1, 1): q(H, (0.0 if s > 0 else -3.9, 30.7, -4.75), (3.9, 1.7, 0.7), "sv", rot=(0, YS * 36 * s, 0), pivot=(0, 31.6, -4.65)); q(H, (0.35 if s > 0 else -3.45, 31.5, -4.82), (3.1, 0.24, 0.3), "dark", rot=(0, YS * 36 * s, 0), pivot=(0, 31.6, -4.65))
    for s in (-1, 1):
        q(H, (0.0 if s > 0 else -3.6, 31.9, -4.35), (3.6, 1.3, 0.7), "svL", rot=(16 * PS, YS * 30 * s, 0), pivot=(0, 32.4, -4.2)); q(H, (0.0 if s > 0 else -4.2, 29.5, -5.5), (4.2, 1.9, 0.7), "svL", rot=(20 * PS, YS * 41 * s, 0), pivot=(0, 30.4, -5.4)); q(H, (0.0 if s > 0 else -4.0, 27.9, -5.2), (4.0, 1.9, 0.7), "sv", rot=(-17 * PS, YS * 40 * s, 0), pivot=(0, 29.2, -5.2))
        [q(H, (((0.9 + 0.62 * i) if s > 0 else -(0.9 + 0.62 * i) - 0.24), 28.5, -5.35), (0.24, 1.0, 0.7), "dark", rot=(-17 * PS, YS * 40 * s, 0), pivot=(0, 29.2, -5.2)) for i in range(4)]; round_(R, H, (3.45 * s, 31.7, -0.6), 0.95, 0.6, "gd", "x"); round_(R, H, (3.7 * s, 31.7, -0.6), 0.45, 0.4, "svL", "x")
    q(H, (-0.24, 27.8, -5.75), (0.48, 3.4, 0.6), "gd"); [leaf(R, H, (0, 32.2, 0), (0, 3.5 * math.cos(math.radians(e)), -3.5 * math.sin(math.radians(e))), (0.6, 1.75, 0.9), (90 - e) * PS, 0 if e > 0 else 180, "gd") if e >= 0 else leaf(R, H, (0, 32.2, 0), (0, 3.5 * math.cos(math.radians(-e)), -3.5 * math.sin(math.radians(-e))), (0.6, 1.75, 0.9), (90 + e) * PS, 180, "gd") for e in (62, 34, 8, -20)]
    ch.append([f"plume{j}" for j in range(6)]); R.tail(ch[-1], H, (0, 35.6, 2.4), (0, 0.4, 1), (2.6, 2.6, 2.8, 2.8, 2.8, 2.8), (2.3, 1.3), (2.6, 1.0), "white", rest=[(0, 0.15, 1), (0, -0.5, 1), (0, -0.9, 0.5), (0, -1, 0.3), (0, -1, 0.2), (0, -1, 0.15)]); q(H, (-0.9, 34.6, 2.6), (1.8, 1.8, 1.6), "gd")
    # the sword: long and pale, a crescent for a guard, a line of light along the edge
    I = "rightItem"; x, y = -6.4, HAND - 2; q(I, (x - 0.5, y - 0.6, -2.6), (1.0, 1.2, 8.2), "nvD"); q(I, (x - 0.75, y - 0.85, 5.2), (1.5, 1.7, 1.5), "gd"); q(I, (x - 0.8, y - 1.0, -3.9), (1.6, 2.0, 1.5), "gd")
    for s in (-1, 1): horn(R, I, (x, y + 0.4 * s, -3.2), (0, 0.9 * s, -0.12), 4, 1.25, 1.2, 0.45, (20 * s, 0, 0), "gd")
    q(I, (x - 0.32, y - 1.15, -26.5), (0.64, 2.3, 22.8), "bladeM"); q(I, (x - 0.4, y - 0.3, -22), (0.8, 0.6, 18.4), "svD"); q(I, (x - 0.16, y - 1.45, -26.3), (0.32, 0.35, 22), "bladeE"); q(I, (x - 0.3, y - 0.85, -28.6), (0.6, 1.7, 2.3), "bladeM"); q(I, (x - 0.26, y - 0.45, -30.2), (0.52, 0.9, 1.8), "bladeM")
    r = (26, 0, 6); pv = (5.4, 15.8, -1.6); q("body", (5.1, 14.9, -4.6), (0.9, 2.0, 21), "nvD", rot=r, pivot=pv); [q("body", (4.95, 14.75, z), (1.2, 2.3, 1.1), "gd", rot=r, pivot=pv) for z in (-4.8, 3.4, 15.4)]; return R, ch

# ================================================================ 미렐: the butterfly
def wing(f, w, h):
    if f not in (1, 3): return None
    y, x = np.mgrid[0:h, 0:w]; u, v = (x + 0.5) / w, (y + 0.5) / h; c = np.zeros((h, w, 3)); c[:] = (84, 54, 132); c *= (0.65 + 0.65 * v)[..., None]; r = np.hypot((u - 0.5) * 1.1, (v - 0.55) * 1.6); c[np.abs(np.sin((u - 0.5) * 8 / (0.45 + v))) < 0.15] = (30, 20, 46); c[r < 0.27] = (206, 166, 92); c[r < 0.19] = (40, 24, 58); c[r < 0.08] = (240, 190, 255); c[(u < 0.08) | (u > 0.92)] = (24, 16, 36); return c
def mirelle():
    R = Rig("mirelle", 1024, PAL, 4); ch = []; frame(R, 5.7, 2.2); suit(R, ("vl", "vlD", "vlL", "gd", "mailD", "wingC", "vlF"), 5.7, 2.2, 0.86, 2); q = R.cube; H = "head"
    # a mantle in four wings, two long, two short, spread as it hangs
    for i, (x, sp, ls, ws, y0, z0) in enumerate(((-2.4, -0.42, (6.0, 6.4, 5.4), (3.4, 6.0), 26.8, 3.5), (2.4, 0.42, (6.0, 6.4, 5.4), (3.4, 6.0), 26.8, 3.5), (-1.6, -0.16, (5.6, 6.2, 5.8, 4.4), (3.2, 5.2), 25.6, 3.0), (1.6, 0.16, (5.6, 6.2, 5.8, 4.4), (3.2, 5.2), 25.6, 3.0))):
        ns = [f"wing{i}_{j}" for j in range(len(ls))]; ch.append(ns); d = A(sp, -1, 0.14); d /= np.linalg.norm(d); p = A(x, y0, z0); par = "body"; roll = -math.degrees(math.atan2(sp, 1))
        for j, (b, l) in enumerate(zip(ns, ls)):
            R.bone(b, par, tuple(p)); ww = ws[0] + (ws[1] - ws[0]) * j / (len(ls) - 1); last = j == len(ls) - 1; mid = j == len(ls) - 2; kw = dict(rot=(-8, 0, roll), pivot=tuple(p)); q(b, tuple(p + A(-ww / 2, -l, -0.25)), (ww, l + 0.4, 0.5), "wingC", art=wing if mid else None, den=4 if mid else None, grad=(0.2 * j, 0.2 * j + 0.2), **kw)
            [q(b, tuple(p + A(s * ww / 2 - 0.25, -l, -0.35)), (0.5, l + 0.4, 0.7), "wingD", **kw) for s in (-1, 1)]
            if last: q(b, tuple(p + A(-ww / 2 + 0.5, -l - 1.0, -0.2)), (ww - 1.0, 1.2, 0.45), "wingD", **kw); q(b, tuple(p + A(-ww / 4, -l - 1.9, -0.18)), (ww / 2, 1.1, 0.4), "gd", **kw)
            p = p + d * l; par = b
    q("body", (-4.4, 26.2, 2.2), (8.8, 1.7, 1.8), "wingD"); q("body", (-1.2, 25.6, 3.2), (2.4, 2.4, 1.2), "gd")
    # the helm: close and round, a mask to a point with two slanting lights; gilded wings at the temples; a long tail of hair out of the crown
    q(H, (-2.0, 28.6, -2.0), (4.0, 4.6, 4.0), "dark"); dome(R, H, (0, 32.0, 0), 3.15, "vl", "vlF", t=0.55); ring(R, H, (0, 30.6, 0.1), 3.08, 3.8, "vl", (90, 135, 180, 225, 270), t=0.55); ring(R, H, (0, 28.8, 0.1), 3.0, 1.4, "vlD", (90, 135, 180, 225, 270), t=0.55, phi=12 * PS, rim="gd"); q(H, (-0.2, 28.0, -4.75), (0.4, 5.6, 0.5), "gd")
    for s in (-1, 1):
        q(H, (0.0 if s > 0 else -3.4, 28.9, -4.6), (3.4, 2.4, 0.6), "vlL", rot=(4 * PS, YS * 36 * s, 0), pivot=(0, 30, -4.5)); q(H, (0.0 if s > 0 else -2.9, 27.3, -4.3), (2.9, 1.9, 0.6), "vl", rot=(-22 * PS, YS * 38 * s, 0), pivot=(0, 28.8, -4.4)); q(H, (0.0 if s > 0 else -3.5, 32.2, -4.2), (3.5, 1.6, 0.6), "vlL", rot=(14 * PS, YS * 32 * s, 9 * s), pivot=(0, 32.6, -4.0)); q(H, (0.0 if s > 0 else -3.4, 30.8, -4.45), (3.4, 1.9, 0.6), "vl", rot=(0, YS * 34 * s, 0), pivot=(0, 31.4, -4.35)); q(H, (0.4 if s > 0 else -2.9, 31.55, -4.52), (2.5, 0.24, 0.3), "dark", rot=(0, YS * 34 * s, 9 * s), pivot=(0, 31.4, -4.35)); q(H, (0.1 if s > 0 else -3.5, 33.6, -4.0), (3.4, 0.35, 0.7), "gd", rot=(14 * PS, YS * 32 * s, 9 * s), pivot=(0, 32.6, -4.0))
        for i, (d, l, ww) in enumerate((((0.20, 0.50, 1.0), 7.6, 2.8), ((0.24, 0.06, 1.0), 5.6, 2.2))):      # (gilt wings laid back along the head)
            e = TT._aim(A(d[0] * s, d[1], d[2])); R.spar(H, (3.1 * s, 32.8 - 1.4 * i, -1.6), e, l, 0.55, "vlL", ww); R.spar(H, (3.35 * s, 33.0 - 1.4 * i, -1.6), e, l + 0.7, 0.5, "gd", ww * 0.32)
    ch.append([f"hair{j}" for j in range(6)]); R.tail(ch[-1], H, (0, 35.0, 1.6), (0, 0.3, 1), (2.8, 3.2, 3.4, 3.4, 3.4, 3.0), (2.4, 1.1), (2.0, 0.8), "hairV", rest=[(0, 0.5, 1), (0, -0.6, 0.9), (0, -1, 0.35), (0, -1, 0.2), (0, -1, 0.15), (0, -1, 0.1)]); q(H, (-1.4, 34.4, 1.0), (2.8, 1.6, 2.0), "gd")
    # two short blades, wide in the belly; the left is held turned back along the arm
    for I, x, k in (("rightItem", -5.7, 1), ("leftItem", 5.7, 1)):
        y = HAND - 2; q(I, (x - 0.45, y - 0.55, -2.2), (0.9, 1.1, 5.4), "wingD"); q(I, (x - 0.65, y - 0.75, 3.0), (1.3, 1.5, 1.1), "gd"); q(I, (x - 0.7, y - 1.0, -3.3), (1.4, 2.0, 1.2), "gd")
        for s in (-1, 1): R.spar(I, (x, y + 0.6 * s, -2.8), TT._aim(A(0, 1.0 * s, -0.7)), 2.9, 0.5, "gd", 1.2); R.spar(I, (x, y + 0.6 * s, -2.8), TT._aim(A(0, 0.8 * s, 0.6)), 1.9, 0.45, "gdD", 0.9)
        q(I, (x - 0.28, y - 1.0, -9.0), (0.56, 2.0, 5.8), "bladeV"); q(I, (x - 0.32, y - 1.35, -14.6), (0.64, 2.6, 5.8), "bladeV"); q(I, (x - 0.26, y - 0.9, -16.8), (0.52, 1.7, 2.3), "bladeV"); q(I, (x - 0.22, y - 0.5, -18.2), (0.44, 0.9, 1.5), "bladeV"); q(I, (x - 0.38, y - 0.25, -14), (0.76, 0.5, 10.4), "eyeV")
    return R, ch

# ================================================================ 가로드: the mountain
def garrod():
    R = Rig("garrod", 1024, PAL, 4); ch = []; frame(R, 7.4, 2.9); suit(R, ("bk", "bkD", "bkL", "br", "mailD", "rd", "bk"), 7.4, 2.9, 1.22, 3); q = R.cube; H = "head"
    # the fire in the breast and in the right arm; fur on the shoulders; a cloak that has been burnt
    q("body", (-2.3, 21.6, -4.85), (4.6, 4.0, 0.9), "bkD"); [q("body", (-1.9, 22.1 + 1.1 * j, -4.95), (3.8, 0.55, 0.5), "hot") for j in range(3)]; [q("body", (x - 0.25, 21.5, -5.1), (0.5, 4.2, 0.5), "bk") for x in (-2.3, 0, 2.3)]; q("body", (-2.6, 25.4, -5.0), (5.2, 0.6, 1.0), "br"); q("body", (-2.6, 21.2, -5.0), (5.2, 0.6, 1.0), "br")
    for x, y, z, w, h, d, r in ((0, 27.6, 3.0, 12.4, 3.4, 4.2, 0), (-6.6, 28.6, 0.6, 5.2, 2.6, 7.0, 16), (6.6, 28.6, 0.6, 5.2, 2.6, 7.0, -16)): q("body", (x - w / 2, y - h / 2, z - d / 2), (w, h, d), "fur", rot=(0, 0, r), pivot=(x, y, z))
    [BB.spire(R, "body", (x, 26.6 - 0.10 * abs(x), 5.0 + 0.2 * (i % 2)), (0.06 * x, -1, 0.3), 3.8 + (i % 3) * 0.7, 2.6, ("fur", "furD")[i % 2], 2, twin=False) for i, x in enumerate((-6.2, -4.1, -2.0, 0, 2.0, 4.1, 6.2))]
    cape(R, ch, (-4.1, 0, 4.1), (4.7, 6.2), (5.4, 5.4, 5.2, 4.6), ("rd",), z=4.6, y=25.6, t=0.65, spread=0.10)
    for i, x in enumerate((-4.1, 0, 4.1)):
        b = f"cape{i}_3"; pv = R.bones[b]["pivot"]; [q(b, (pv[0] + u - 0.65, pv[1] - 4.6 - l, pv[2] + 0.25), (1.3, l + 0.4, 0.5), "rdD") for u, l in ((-1.7, 1.0 + i % 2), (0.0, 2.4), (1.6, 1.3 + (i + 1) % 2))]
    F = "rightForearm"; [q(F, (-7.4 - 2.55, y, z), (5.1, 0.5, 1.6), "hot") for y, z in ((17.4, -2.3), (18.4, 0.4))]; [q(F, (-7.4 + u, y, -2.6), (0.55, h, 5.2), "hot") for u, y, h in ((-1.3, 17.0, 1.9), (0.9, 17.6, 1.8))]
    for s, a in ((-1, "rightArm"), (1, "leftArm")): [horn(R, a, (9.6 * s, SH + 2.2 - 0.6 * i, z), (0.8 * s, 0.75, 0), 3, 1.7 - 0.2 * i, 1.7, 0.4, (0, 0, 14 * s), "hornD") for i, z in enumerate((-2.2, 0.6, 3.0))]
    # the helm: a great helm of iron, a gilt cross on the face of it, the fire behind; two great horns
    q(H, (-2.6, 28.4, -2.6), (5.2, 5.0, 5.2), "dark"); ring(R, H, (0, 33.9, 0), 3.72, 2.0, "bk", t=0.8, phi=9 * PS); dome(R, H, (0, 32.6, 0), 3.6, "bkL", "bk", t=0.6, tiers=(36, 60)); ring(R, H, (0, 32.0, 0), 3.95, 1.0, "bkD", (90, 135, 180, 225, 270), t=0.8); ring(R, H, (0, 29.9, 0), 3.95, 3.4, "bk", t=0.8, phi=-3 * PS); ring(R, H, (0, 28.2, 0), 4.05, 1.0, "bkD", t=0.8, phi=16 * PS, rim="br"); ring(R, H, (0, 32.9, 0), 4.10, 0.6, "br", t=0.7)
    q(H, (-0.42, 27.8, -4.5), (0.84, 6.6, 0.8), "br"); ring(R, H, (0, 32.0, 0), 3.98, 1.6, "bkL", (-45, 0, 45), t=0.8); [leaf(R, H, (0, 32.0, 0), (0, 0, -4.05), (2.9 if e else 3.3, 0.26, 0.35), 0, e, "dark") for e in (-45, 0, 45)]
    for s in (-1, 1): [q(H, ((0.75 + 0.62 * i) * s - 0.15, 28.9, -4.05), (0.3, 1.9, 0.35), "dark") for i in range(2)]; [leaf(R, H, (0, 30, 0), (0.75 * u, -0.1, -4.0), (0.3, 1.6, 0.35), 0, 45 * s, "dark") for u in (-1, 0, 1)]; round_(R, H, (4.0 * s, 32.4, -0.2), 1.6, 1.2, "br", "x"); horn(R, H, (4.3 * s, 32.4, -0.2), (1.0 * s, 0.05, -0.12), 8, 1.7, 2.4, 0.45, (6, 0, -14 * s), "horn")
    # the greatsword: a slab with a crack of fire down the whole of it
    I = "rightItem"; x, y = -7.4, HAND - 2; q(I, (x - 0.6, y - 0.7, -3.0), (1.2, 1.4, 11.0), "hide"); q(I, (x - 1.0, y - 1.1, 7.6), (2.0, 2.2, 2.0), "br"); q(I, (x - 1.2, y - 3.6, -5.0), (2.4, 7.2, 2.2), "bkL"); [horn(R, I, (x, y + 3.2 * s, -4.0), (0, 0.8 * s, -0.6), 3, 1.6, 1.8, 0.6, (16 * s, 0, 0), "br") for s in (-1, 1)]
    q(I, (x - 0.6, y - 2.4, -14), (1.2, 4.8, 9.2), "slab"); q(I, (x - 0.55, y - 2.9, -24), (1.1, 5.8, 10.2), "slab"); q(I, (x - 0.5, y - 2.3, -31), (1.0, 5.0, 7.2), "slab"); q(I, (x - 0.45, y - 1.2, -34.2), (0.9, 3.4, 3.4), "slab"); q(I, (x - 0.4, y - 0.2, -36.4), (0.8, 1.8, 2.4), "slab")
    for i, (z, dy, l) in enumerate(((-9.6, 0, 4.4), (-14, 0.5, 4.8), (-18.4, -0.2, 4.8), (-23, 0.4, 5.0), (-27.4, 0.0, 4.8), (-31.4, 0.5, 4.2))): q(I, (x - 0.72, y - 0.4 + dy, z), (1.44, 0.8, l), "hot")
    [q(I, (x - 0.68, y + e, z), (1.36, 1.9, 0.6), "hot", rot=(24 if e > 0 else -24, 0, 0), pivot=(x, y, z)) for e, z in ((0.6, -13), (-2.2, -17.6), (0.6, -22), (-2.2, -26.6))]; return R, ch

ALL = {"serion": serion, "mirelle": mirelle, "garrod": garrod}
SCALE = {"serion": 1.18, "mirelle": 1.10, "garrod": 1.30}
STAND = {"serion": "onehand", "mirelle": "dagger", "garrod": "heavy"}
RP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "RP")

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import rivalview as V
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for key in sys.argv[2:] or ALL: V.views(key, out)
