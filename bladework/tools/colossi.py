"""강타, the second two (docs/arcania/boss_redesign.md): those who are more a place than a person.

  db_crystal_tomb  파수꾼  a king's stone coffin that got up. Nobody is in it. What grew in the dark of it is its arms and legs; it carries the block it was cut from as a hammer, and it judges in order.
                           At 60% it takes its own lid off and holds it before it, and the inside of it can be seen
  db_giant_valley  요툰    so old that a range of mountains has settled on his shoulders: snow, pines, and one hut with a light on. The crown is peaks. At 60% he pulls the highest one out and fights with it

    python3 tools/colossi.py out_dir [key]"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB
from bosskit import A, Rig, Clip
from bigbody import Body, blob, round_, grow, spire
from heavies import PAL
def cluster(R, b, c, d, n, L, w, r, spread=0.5, kinds=("cry", "cryL", "cryD")):
    """n crystals out of one root c, about the way d."""
    d = A(*d) / np.linalg.norm(d)
    for i in range(n):
        a = i * 2.399; q = A(math.cos(a), math.sin(a * 1.3) * 0.5, math.sin(a)) * spread * (0 if i == 0 else 1); k = 1 if i == 0 else r.uniform(0.45, 0.8); spire(R, b, tuple(A(*c) + q * w * 1.1), tuple(d + q), L * k, w * (0.55 + 0.45 * k), kinds[i % len(kinds)], twin=i < 2)

# ================================================================ 파수꾼
GUARD = Body(hh=16, lx=6.4, a=7.8, b=7.2, sy=43, sx=17.0, ua=13, fa=13, hand=4.2, cy=29, ny=48, nz=-1, hy=50, hz=-1, jy=49, jz=-6)
GUARD.st = dict(by=(0, 0, 0), bp=(0, -1.2, 0), hp=(1, 6, 0), sp=(4, 3, 0), ch=(3, 3, 0), nk=(0, -6, 0), hd=(-4, -5, 0), jw=(0, 0, 0), ar=((-18, -14, 8), 40, (6, 0), 1.0), al=((-8, -18, 0), 30, (6, 0), 0.45), fr=(-4, 0, 0), fl=(4, 0, 0))
def guard():
    R = Rig("guard", 1024, PAL, 2); B = GUARD; B.bones(R); r = np.random.default_rng(12)
    # the coffin: narrow at the foot, wide at the shoulder, bound in brass; dark inside
    blob(R, "hips", (0, 15.6, 0), (15, 6, 12), "tombD"); round_(R, "hips", (0, 18.4, 0), 6.8, 1.6, "brass")
    R.cube("spine", (-9, 18.6, -5), (18, 13.4, 13.4), "tomb"); R.cube("spine", (-9.8, 18.2, -6.0), (19.6, 2.6, 15.2), "tombD"); R.cube("spine", (-7, 20.8, -5.6), (14, 11, 1), "dark")
    R.cube("chest", (-12, 29.5, -5), (24, 20, 13.4), "tomb"); R.cube("chest", (-9.6, 30, -5.6), (19.2, 17.6, 1), "dark"); [R.cube("chest", (-12.6, y, -5.6), (25.2, 2.0, 14.6), "tombD") for y in (28.8, 47.6)]; [R.cube("chest", (-12.4, y, 7.0), (24.8, 1.6, 1.9), "brass") for y in (33, 43)]
    for s in (-1, 1): R.cube("chest", (12.0 * s - 1.4, 29.6, -6.2), (2.8, 19, 2.6), "tombL"); R.cube("spine", (9.0 * s - 1.4, 19.6, -6.2), (2.8, 12.6, 2.6), "tombL"); [R.cube("chest", (11.7 * s - 1.2, y, -6.6), (2.4, 2.4, 0.9), "brass") for y in (31.5, 45)]
    # inside: a hollow lined with crystals and one light
    Hh = R.bone("p2_heart", "chest", (0, 38, -5)); blob(R, Hh, (0, 38, -5.4), (7, 9, 2.6), "light")
    for i in range(16):
        a = i * 0.3927; x, y = 8.2 * math.cos(a), 38 + 7.6 * math.sin(a); spire(R, Hh, (x, y, -5.0), (-0.75 * math.cos(a), -0.75 * math.sin(a), -0.9), r.uniform(5, 8.5), r.uniform(2.2, 3.2), ("cry", "cryL", "cryD")[i % 3], twin=False)
    b = R.bone("p2_low", "spine", (0, 26, -5)); [spire(R, b, (x, 21.6 + 2.6 * (i % 3), -5.0), (-0.09 * x, 0.35, -0.8), r.uniform(4, 6.5), 2.3, ("cry", "cryD")[i % 2], twin=False) for i, x in enumerate((-5.5, -2.8, 0, 2.8, 5.5))]
    # the lid with its king, arms crossed
    def lid(L, x0, y0, z, k, ang=None):
        f = lambda x, y, w, h, dz, d, kind, rot=0: R.cube(L, (x0 + x * k - w * k / 2, y0 + y * k, z - dz), (w * k, h * k, d), kind, **({"rot": (0, 0, rot), "pivot": (x0 + x * k, y0 + (y + h / 2) * k, z)} if rot else {}))
        f(0, 0, 14.4, 12, 0, 1.8, "tomb"); f(0, 11.6, 20.4, 18.4, 0, 1.8, "tomb"); f(0, 27.2, 13, 3, 0.7, 2.4, "tombL"); f(0, 2.0, 8.6, 11, 1.0, 1.4, "tombL"); [f(q * 2.6, 2.4, 1.0, 10, 1.6, 0.9, "tombD") for q in (-1, 0, 1)]; f(0, 0.4, 9.6, 2.2, 1.7, 2.0, "tombL")
        f(0, 12.4, 12.4, 9.6, 1.2, 1.6, "tombL"); f(0, 20.0, 9.4, 9.6, 2.1, 2.8, "tombL"); f(0, 27.8, 10.8, 2.2, 3.0, 3.0, "brass"); [f(4.2 * q, 29.6, 1.9, 3.0 + 1.2 * (q == 0), 2.8, 2.2, "brass") for q in (-1, 0, 1)]
        [(f(2.3 * q, 24.7, 3.0, 1.5, 2.4, 0.6, "dark"), f(2.2 * q, 25.0, 1.8, 0.8, 2.6, 0.6, "light"), f(2.4 * q, 26.4, 3.8, 0.9, 3.0, 1.2, "tombL", -8 * q)) for q in (-1, 1)]; f(0, 23.2, 1.6, 3.6, 3.4, 1.6, "tombL"); f(0, 21.8, 4.0, 0.7, 2.4, 0.6, "dark"); f(0, 17.6, 2.6, 3.6, 3.0, 1.6, "brass"); [f(5.4 * q, 18.6, 2.0, 9.4, 1.7, 1.8, "tomb") for q in (-1, 1)]
        [f(0.6 * q, 15.4, 11.4, 2.5, 2.5 + 0.7 * (q > 0), 1.5, "tomb", 33 * q) for q in (-1, 1)]; f(0, 12.0, 13, 1.3, 2.0, 1.2, "brass"); [f(6.9 * q, 13, 1.4, 14, 0.5, 1.2, "tombD") for q in (-1, 1)]
    L1 = R.bone("p1_lid", "chest", (-10.4, 34, -7.0)); lid(L1, 0, 18.4, -7.4, 1.0)
    blob(R, "chest", (0, 50.4, 1), (17, 5.4, 11), "tombD")
    # it has no head: the gable of the coffin, and what grew through it. The king on the lid is all the face there is
    for q, (w, h) in enumerate(((21, 2.6), (15, 2.4), (9, 2.2))): R.cube("neck" if q == 0 else "head", (-w / 2, 50.8 + 2.3 * q, -5.4 + 0.5 * q), (w, h, 12.4 - 1.0 * q), "tomb" if q % 2 else "tombL")
    R.cube("head", (-1.6, 53.0, -6.4), (3.2, 3.2, 1.4), "brass", rot=(0, 0, 45), pivot=(0, 54.6, -6)); R.cube("head", (-0.9, 53.7, -6.9), (1.8, 1.8, 0.8), "light", rot=(0, 0, 45), pivot=(0, 54.6, -6))
    cluster(R, "head", (0, 55.8, 1), (0, 1, 0.12), 9, 19, 5.0, r, 0.62); cluster(R, "chest", (8, 48.5, 5), (0.5, 1, 0.4), 6, 17, 4.6, r, 0.5); cluster(R, "chest", (-8.5, 48.5, 5), (-0.55, 1, 0.4), 5, 13, 4.2, r, 0.5); cluster(R, "chest", (0, 40, 8), (0.1, 0.55, 1), 5, 9, 3.6, r, 0.8)
    for sd, s in (("r", -1), ("l", 1)):
        X = 17.0 * s; blob(R, f"arm_{sd}", (X - 0.6 * s, 43.4, 0), (10, 9.4, 11), "tombD"); round_(R, f"arm_{sd}", (X, 39.6, 0), 4.6, 1.6, "brass"); cluster(R, f"arm_{sd}", (X + 1.5 * s, 46.6, 0), (0.8 * s, 1, 0), 4, 11, 4.0, r, 0.6); spire(R, f"arm_{sd}", (X, 41, 0), (0, -1, 0), 14, 7.0, "cry", 2); spire(R, f"arm_{sd}", (X + 1.6 * s, 40.5, 1.6), (0.1 * s, -1, 0.1), 10, 4.4, "cryD", 2, twin=False)
        blob(R, f"fore_{sd}", (X, 28.8, 0), (6.4, 5.6, 6.8), "cryD"); R.cube(f"fore_{sd}", (X - 5, 17.6, -5), (10, 9.6, 10), "tomb"); [round_(R, f"fore_{sd}", (X, y, 0), 5.6, 1.5, "brass") for y in (18.6, 26.4)]; [spire(R, f"fore_{sd}", (X + 4.2 * s, 19.6 + 2.7 * q, 2.4 - 2.2 * q), (1.0 * s, 0.75, 0.3 - 0.3 * q), 8.5 - 1.6 * q, 3.0, ("cryL", "cry", "cryD")[q], twin=False) for q in range(3)]
        blob(R, f"hand_{sd}", (X, 14.8, 0), (7, 5.4, 8), "tombD"); B.fingers(R, sd, "tomb", 2.8, 3.0)
        x = 6.4 * s; blob(R, f"thigh_{sd}", (x, 13.2, 0), (8.6, 7, 9.4), "cryD"); [spire(R, f"thigh_{sd}", (x + a, 10.4, z), (0.1 * s, 1, 0.45 * z / 3), 7.5, 3.2, k, 2, twin=False) for a, z, k in ((3 * s, -3.4, "cry"), (3.4 * s, 3, "cryL"))]; spire(R, f"shin_{sd}", (x, 1.6, 0), (0, 1, 0), 10, 8.0, "cry", 2); [spire(R, f"shin_{sd}", (x + a, 2.4, z), (0.16 * a, 1, 0.16 * z), 7, 3.4, k, 2, twin=False) for a, z, k in ((-3, -3, "cryL"), (3, -3.2, "cryD"), (3.2, 3, "cryL"), (-3, 3, "cryD"))]
        R.cube(f"foot_{sd}", (x - 5.4, 0, -7.4), (10.8, 3.2, 13.4), "tomb"); R.cube(f"foot_{sd}", (x - 4.6, 3.0, -6.2), (9.2, 1.4, 11), "tombL"); R.cube(f"foot_{sd}", (x - 5.6, 1.0, -7.7), (11.2, 1.0, 0.8), "brass")
    # the hammer: the block it was cut from
    W = R.bone("maul", "hand_r", (-17, 10.8, 0)); y = 10.4; round_(R, W, (-17, y, -7), 1.5, 32, "brass", "z"); R.cube(W, (-22.5, y - 8.5, -29.5), (11, 17, 10.4), "tomb"); [R.cube(W, (-23, q, -30), (12, 2.0, 11.4), "tombD") for q in (y - 5.4, y + 3.4)]; [round_(R, W, (-17, y, z), 2.2, 1.6, "tombL", "z") for z in (8.6, -18)]
    cluster(R, W, (-17, y + 8, -24.4), (0, 1, -0.1), 4, 9, 4.0, r, 0.5); cluster(R, W, (-17, y - 8, -24.4), (0, -1, -0.1), 4, 7, 3.8, r, 0.5)
    # the lid, taken in hand
    S = R.bone("p2_lid", "fore_l", (22.6, 20, 0), (0, -90, 0)); lid(S, 22.6, 6, -1.0, 0.86)
    return R, []

# ================================================================ 요툰
JOTUN = Body(hh=17, lx=6.6, a=8.2, b=7.8, sy=41, sx=15.5, ua=14, fa=13.5, hand=4.2, cy=29, ny=43.5, nz=-5, hy=45, hz=-8, jy=43.6, jz=-9.5)
JOTUN.st = dict(by=(0, 0, 0), bp=(0, -1.6, 1.0), hp=(3, 0, 0), sp=(12, 0, 0), ch=(10, 0, 0), nk=(-8, 0, 0), hd=(-12, 0, 0), jw=(2, 0, 0), ar=((-16, -20, 6), 26, (8, 0), 0.7), al=((-18, -20, 0), 28, (8, 0), 0.6), fr=(-3, 0, 0), fl=(3, 0, 0))
def pine(R, b, x, y, z, h, w):
    R.cube(b, (x - 0.4, y - 0.6, z - 0.4), (0.8, h * 0.24 + 0.6, 0.8), "bark"); [R.cube(b, (x - w * k / 2, y + h * (0.16 + 0.19 * j), z - w * k / 2), (w * k, h * 0.21, w * k), "pine" if j < 3 else "snow", rot=(0, 45 * (j % 2), 0), pivot=(x, y, z)) for j, k in enumerate((1.0, 0.74, 0.50, 0.24))]
def mount(R, b, c, w, h, d, lean=(0, 0), snow=0.45, rot=0, kinds=("peak", "peakD")):
    """A mountain: seven storeys, each set back from the last, and the snow lying from halfway up."""
    x, y, z = c; n = 7
    for j in range(n): u = j / n; k = (1 - u) ** 0.9 * 0.94 + 0.06; y0 = y + h * u * 0.98; q = (x + lean[0] * u, y0, z + lean[1] * u); R.cube(b, (q[0] - w * k / 2, y0, q[2] - d * k / 2), (w * k, h / n * 1.25, d * k), "snow" if u >= 1 - snow else kinds[j % 2], rot=(0, rot + (9 if j % 2 else -7), 0), pivot=q)
def jotun():
    R = Rig("jotun", 1024, PAL, 2); B = JOTUN; B.bones(R); r = np.random.default_rng(21)
    blob(R, "hips", (0, 17.6, 0), (16.5, 9, 13), "frostD"); blob(R, "spine", (0, 23.6, -1.6), (19, 13, 16), "frostL"); blob(R, "spine", (0, 24, 2.4), (18.5, 12, 12.5), "frost"); round_(R, "hips", (0, 19.2, 0), 8.8, 3.0, "pelt"); R.cube("hips", (-3.4, 17.0, -10.2), (6.8, 5.2, 1.6), "iron"); R.cube("hips", (-1.8, 18.4, -10.8), (3.6, 2.4, 1), "brass")
    for i, x in enumerate((-5.4, 0, 5.4)): R.tail([f"kilt{i}_{j}" for j in range(4)], "hips", (x, 18.2, -7.8), (0.04 * x, -1, -0.12), (3.6, 3.4, 3.2, 3.0), (5.4, 6.0), (1.0, 0.7), "peltL" if i == 1 else "pelt"); R.tail([f"kilt{3 + i}_{j}" for j in range(4)], "hips", (x, 18.2, 7.2), (0.04 * x, -1, 0.12), (3.6, 3.4, 3.2, 3.0), (6.0, 6.6), (1.0, 0.7), "pelt")
    blob(R, "chest", (0, 36, 0), (27, 14.5, 15.5), "frost"); [blob(R, "chest", (6 * s, 36, -6.4), (11.5, 8.5, 5.2), "frostL", rot=(0, 0, 5 * s)) for s in (-1, 1)]; [R.cube("chest", (x, y, -9.3), (w, 0.9, 0.7), "frostD", rot=(0, 0, a), pivot=(x, y, -9)) for x, y, w, a in ((4, 34, 7, 30), (5, 32, 6, 34))]
    # the range over his shoulders
    M = R.bone("range", "chest", (0, 41, 3)); blob(R, M, (0, 41.5, 6), (34, 9, 15), "peakD"); blob(R, M, (0, 34, 9.4), (24, 12, 8), "peak"); blob(R, M, (0, 45.2, 6), (28, 3.4, 12), "snow")
    for x, z, w, h, d, lx, a in ((-15.5, 4.5, 14, 24, 14, -4, 10), (15.5, 5.5, 14, 20, 13, 4, -14), (-7.5, 10.5, 16, 31, 13, -2, 30), (8.0, 11, 16, 27, 12, 2, 12), (0, 13, 13, 21, 9, 0, 40), (-21, 1.5, 8, 14, 9, -3, 5), (21.5, 1.5, 8, 12, 9, 3, 25)): mount(R, M, (x, 41.5 - abs(x) * 0.12, z), w, h, d, (lx, 1), 0.5, a)
    for x, y, z, h in ((-11.8, 45.6, -3.4, 9.5), (-15.8, 45.2, -4.6, 8), (18.6, 44.4, -4.4, 8.5)): pine(R, M, x, y, z, h, h * 0.42)
    H = R.bone("hut", M, (12.6, 45, -1.6)); R.cube(H, (10.4, 44.6, -4.0), (4.4, 3.2, 4.0), "barkL"); [R.cube(H, (12.6 - 2.9 * (s > 0) + (0.0 if s > 0 else 0.0), 47.2, -4.6), (2.9, 0.9, 5.2), "snow", rot=(0, 0, 32 * s), pivot=(12.6, 49.2, -2)) for s in (1,)]; R.cube(H, (12.6, 47.2, -4.6), (2.9, 0.9, 5.2), "snow", rot=(0, 0, -32), pivot=(12.6, 49.2, -2)); R.cube(H, (11.8, 45.4, -4.4), (1.6, 1.5, 0.7), "lampl"); R.cube(H, (13.8, 48, -0.8), (0.9, 2.4, 0.9), "rockD")
    grow(R, "hut", 1.35, (12.6, 45, -2), (0.4, 1.0, -4.0))
    for i in range(7): x = -15 + 5 * i; R.tail([f"icicle{i}_0", f"icicle{i}_1"], M, (x, 38.6 - 0.05 * abs(x), 12.6 - 0.2 * abs(x)), (0, -1, 0.1), (r.uniform(3, 5), 3), (1.8, 1.0), (1.8, 1.0), "ice")
    # the head: brow, beard, and the crown of peaks
    blob(R, "neck", (0, 43.4, -5), (11, 7, 10), "frostD"); blob(R, "head", (0, 48.6, -10), (11, 10, 10.6), "frost"); R.cube("head", (-5.8, 49.4, -16.2), (11.6, 2.6, 3.2), "frostD", rot=(-8, 0, 0), pivot=(0, 50.4, -15)); blob(R, "head", (0, 47.0, -16.0), (3.4, 4.0, 3.6), "frostL")
    for s in (-1, 1): R.cube("head", (3.0 * s - 1.5, 47.5, -15.6), (3.2, 2.2, 0.9), "dark"); R.cube("head", (2.8 * s - 0.9, 47.8, -15.9), (1.8, 1.4, 0.7), "eyeb"); R.cube("head", (3.1 * s - 2.0, 49.2, -16.8), (4.0, 1.3, 1.2), "beard", rot=(0, 0, 10 * s), pivot=(3 * s, 49.6, -16)); [R.tail([f"lock{(s + 1) // 2}{q}_{j}" for j in range(4)], "head", (5.4 * s, 50.4, -8.5 + 3.4 * q), (0.25 * s, -1, 0.1 * q), (4.0, 4.0, 3.8, 3.6), (3.4, 1.8), (1.6, 0.8), "beard") for q in range(2)]
    R.cube("head", (-3.4, 44.4, -15.4), (6.8, 1.0, 4), "dark"); blob(R, "jaw", (0, 42.6, -12.2), (11, 4.6, 8.6), "beard")
    for i, x in enumerate((-3.9, -1.4, 1.4, 3.9)): R.tail([f"beard{i}_{j}" for j in range(5)], "jaw", (x, 43.0, -15.4 + 0.25 * abs(x)), (0.05 * x, -1, -0.06), (4.0, 4.0, 3.8, 3.6, 3.2) if abs(x) < 2 else (3.2, 3.2, 3.0, 2.8, 2.4), (4.2, 2.0), (2.2, 1.0), "beard")
    [R.cube("head", (2.0 * s - 2.1, 45.0, -16.4), (4.2, 1.7, 1.8), "beard", rot=(0, 0, -14 * s), pivot=(2 * s, 45.8, -15.4)) for s in (-1, 1)]; round_(R, "beard1_3", (-1.45, 29.7, -16.3), 2.0, 1.5, "brass"); round_(R, "beard2_3", (1.45, 29.7, -16.3), 2.0, 1.5, "brass")
    C = R.bone("crown", "head", (0, 53, -9)); round_(R, C, (0, 53.6, -9.4), 6.6, 2.8, "peakD"); round_(R, C, (0, 55.0, -9.4), 6.9, 0.9, "snow")
    for i in range(9):
        if i == 0: continue
        a = 2 * math.pi * i / 9; mount(R, C, (6.0 * math.sin(a), 53.6, -9.4 - 6.0 * math.cos(a)), 4.8, 6.4 + 2.4 * (i in (1, 8)) - 1.0 * (i % 2), 4.6, (0.7 * math.sin(a), -0.7 * math.cos(a)), 0.4, 40 * i)
    b = R.bone("p1_peak", C, (0, 54, -15)); mount(R, b, (0, 53.6, -14.6), 6.6, 17, 6.0, (0, -1.0), 0.55, 10); b = R.bone("p2_stub", C, (0, 54, -15)); blob(R, b, (0, 54.6, -15), (5.6, 2.6, 5), "peakD", rot=(8, 20, 0))
    grow(R, "neck", 1.12, (0, 43, -5), (0, 1.0, -2.6))
    for sd, s in (("r", -1), ("l", 1)):
        X = 15.5 * s; blob(R, f"arm_{sd}", (X, 40, 0), (11.4, 11, 12), "frost"); blob(R, f"arm_{sd}", (X, 32.6, 0), (9.0, 12, 9.6), "frost"); round_(R, f"arm_{sd}", (X, 35, 0), 5.2, 1.6, "pelt"); blob(R, f"fore_{sd}", (X, 26.4, 0), (8.2, 6, 8.6), "frostD"); blob(R, f"fore_{sd}", (X, 20.6, 0), (10.4, 11.6, 10.6), "frost"); round_(R, f"fore_{sd}", (X, 18.6, 0), 5.5, 6.2, "pelt"); [round_(R, f"fore_{sd}", (X, y, 0), 5.8, 1.1, "iron") for y in (16.4, 21.2)]; [blob(R, f"fore_{sd}", (X + 4.6 * s, 23.6 + 1.6 * q, -2 + 3 * q), (3.6, 3.2, 3.8), "snow" if q else "ice", rot=(0, 20, 16 * s)) for q in (0, 1)]
        blob(R, f"hand_{sd}", (X, 12.0, 0), (7.6, 6.0, 9.2), "frost"); B.fingers(R, sd, "frost", 3.0, 3.4, "frostD")
        x = 6.6 * s; blob(R, f"thigh_{sd}", (x, 13, 0), (10, 10, 10.6), "frostD"); blob(R, f"shin_{sd}", (x, 5.4, 0), (8.6, 9.4, 9.2), "frost"); round_(R, f"shin_{sd}", (x, 5.2, 0), 5.1, 6.0, "pelt"); [round_(R, f"shin_{sd}", (x, y, 0), 5.4, 0.9, "rope") for y in (3.8, 6.8)]; R.cube(f"foot_{sd}", (x - 4.6, 0, -8.0), (9.2, 3.4, 13), "pelt"); R.cube(f"foot_{sd}", (x - 4.8, 0, -8.6), (9.6, 1.7, 3), "iron"); R.cube(f"foot_{sd}", (x - 4.2, 3.0, -6.4), (8.4, 1.1, 6), "snow")
    # the peak, in his hand: a mountain held by its root
    W = R.bone("p2_blade", "hand_r", (-15.5, 8.6, 0)); y = 8.4; blob(R, W, (-15.5, y, 2.5), (5, 5, 9), "peakD"); blob(R, W, (-15.5, y, -7), (11, 9, 9), "peakD", rot=(0, 0, 20))
    for j, (w, h, d) in enumerate(((13, 7.4, 9), (11.4, 6.6, 9), (9.4, 5.6, 9), (7.0, 4.4, 8.4), (4.2, 3.0, 8))): z = -11 - 7.0 * j; R.cube(W, (-15.5 - h / 2, y - w / 2 + 0.5 * j, z - d), (h, w, d), "snow" if j >= 3 else ("peak", "peakD")[j % 2], rot=(4 * (-1) ** j, 0, 8 * (-1) ** j), pivot=(-15.5, y, z)); (R.cube(W, (-15.5 - h * 0.36, y + w / 2 - 1.4 + 0.5 * j, z - d * 0.9), (h * 0.72, 2.4, d * 0.8), "snow") if j < 3 else None)
    return R, [[f"kilt{i}_{j}" for j in range(4)] for i in range(6)] + [[f"beard{i}_{j}" for j in range(5)] for i in range(4)] + [[f"lock{a}{q}_{j}" for j in range(4)] for a in (0, 1) for q in (0, 1)] + [[f"icicle{i}_0", f"icicle{i}_1"] for i in range(7)]

from colossimoves import MOVES, HOLD, WU                                   # noqa: E402
ALL = {"db_crystal_tomb": (guard, GUARD, (2.5, 4.6), 1.28), "db_giant_valley": (jotun, JOTUN, (2.9, 5.4), 1.5)}
FISTS = {"strike", "strike2", "slam", "slam2", "stomp", "clap", "idle"}                                # (what he does before he has the peak in his hand)
def held(key, n): return {"r": (["maul"], -5) if key == "db_crystal_tomb" else ([], 0) if n in FISTS else (["p2_blade"], -6), "l": ([], 0)}
def clips(key, chains, R, only=None): B = ALL[key][1]; return {n: B.done(f(B), R, chains, held(key, n), n == "death") for n, f in MOVES[key].items() if only is None or n in only}
def write(rp, bp):
    o = {}
    for key, (make, B, box, scale) in ALL.items(): R, ch = make(); C = clips(key, ch, R); form = C.pop("changed"); o[key] = BB.write(rp, bp, key, R, C, HOLD, box, forms=form, scale=scale)
    return o
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for key in sys.argv[2:] or ALL:
        make, B = ALL[key][:2]; R, ch = make(); png = f"{out}/{key}.png"; g = R.build("geometry.x", png, (15, 11))["minecraft:geometry"][0]; im = Image.open(png); print(key, len(R.bones), "bones", R.count, "cubes", round(R.used, 2)); C = clips(key, ch, R, ("idle", "changed"))
        def pic(p2, yaw, pitch=8, t=1.0):
            p = C["idle"].pose(t); pos = p.pop("pos", {}); hide = [b for b in R.bones if b.startswith("p1_" if p2 else "p2_")]; P, U, L = G.quads(g, p, pos, hide); return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(560, 600), scale=7.4, centre=(0, 33, 0), ss=1)
        G.cells([pic(0, 28), pic(0, 205, 14), pic(1, 28), pic(1, 330, 14)], 4).save(f"{out}/{key}_view.png")
