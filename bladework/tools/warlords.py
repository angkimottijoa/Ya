"""강타, the third lot (docs/arcania/boss_redesign.md): out of doors, on two legs. Each is a different thing to do.

  frost_giant  서리 거인  frozen into a glacier so long ago that he walks about in it; one fist is an iceberg. At 60% it breaks off him, and he is thin, quick and has two icicles.     To do: let him slide into the pillars he raised
  lava_lord    용암 군주  basalt gone cold over something that has not; one arm runs out into a lash of it. At 60% the crust comes off.                                                To do: in under the lash, out before the ground goes; strike when he has cooled
  goblin_king  고블린 왕  he stole a castle gate and wears it. A key as long as a man on a chain. At 60% the gate comes off his neck: a shield, and a sled.                             To do: get round the gate, or be there when the wicket opens

    python3 tools/warlords.py out_dir [key]"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB
from bosskit import A, Rig, Clip
from bigbody import Body, blob, round_, grow, spire
from heavies import PAL
def chunk(R, b, c, s, r, kinds, rot=18): blob(R, b, c, s, kinds[int(r.integers(len(kinds)))], rot=tuple(r.uniform(-rot, rot, 3)))

# ================================================================ 서리 거인
FROST = Body(hh=22, lx=5.0, a=11, b=10, sy=46, sx=11.5, ua=14, fa=14, hand=4.4, cy=33, ny=48, nz=-3, hy=50, hz=-4.5, jy=49, jz=-6)
FROST.st = dict(by=(0, 0, 0), bp=(0, -2.4, 1.0), hp=(4, 0, 0), sp=(12, 0, 0), ch=(10, 0, 0), nk=(-10, 0, 0), hd=(-10, 0, 0), jw=(3, 0, 0), ar=((-18, -16, 6), 30, (10, 0), 1.0), al=((-10, -26, 0), 22, (0, 0), 1.0), fr=(-4, 0, 0), fl=(4, 0, 0))
def frost():
    R = Rig("frost", 1024, PAL, 2); B = FROST; B.bones(R); r = np.random.default_rng(31); ICE = ("berg", "bergD", "berg", "bergL")
    # the man: tall, starved, blue; bound in iron before the ice had him
    blob(R, "hips", (0, 22, 0), (11, 7, 8.4), "blueD"); blob(R, "spine", (0, 28.4, 0.4), (9.4, 11, 7.4), "blue"); [R.cube("spine", (-3.8, 26.0 + 2.4 * q, -4.0), (7.6, 0.8, 0.8), "blueD") for q in range(3)]; blob(R, "chest", (0, 40, 0), (19, 14, 11), "blue"); [blob(R, "chest", (4.4 * s, 42, -4.6), (7.8, 6, 3.6), "blueL", rot=(0, 0, 6 * s)) for s in (-1, 1)]
    for q in range(4): [R.cube("chest", (4.6 * s - 3.6, 34.4 + 2.1 * q, -5.8), (7.2, 0.9, 1.2), "blueL", rot=(0, 0, 14 * s), pivot=(4.6 * s, 35 + 2.1 * q, -5)) for s in (-1, 1)]
    round_(R, "hips", (0, 23.4, 0), 6.2, 2.4, "leather"); R.cube("hips", (-2, 22.0, -7.2), (4, 3.6, 1.2), "iron")
    for i, x in enumerate((-3.6, 0, 3.6)): [R.tail([f"rag{i + 3 * q}_{j}" for j in range(4)], "hips", (x, 22.2, z), (0.03 * x, -1, 0.1 * (1 if z > 0 else -1)), (4.0, 3.8, 3.6, 3.4), (4.2, 3.4), (0.9, 0.5), "pelt" if (i + q) % 2 else "peltL") for q, z in enumerate((-5.4, 5.0))]
    blob(R, "neck", (0, 47.6, -3), (6.4, 7, 6.4), "blueD"); round_(R, "neck", (0, 47.0, -2.6), 5.0, 2.6, "iron"); [R.tail([f"chain{(s + 1) // 2}_{j}" for j in range(5)], "neck", (4.2 * s, 46.4, -4.4), (0.4 * s, -1, -0.2), (2.6,) * 5, (1.5, 1.5), (1.0, 1.0), "ironD") for s in (-1, 1)]
    blob(R, "head", (0, 53.4, -6.4), (8.4, 9.4, 9.0), "blue"); R.cube("head", (-4.4, 54.6, -11.6), (8.8, 1.9, 2.6), "blueD", rot=(-10, 0, 0), pivot=(0, 55, -10)); R.cube("head", (-1.0, 51.4, -12.0), (2.0, 4.0, 2.2), "blueL"); R.cube("head", (-3.0, 49.6, -10.6), (6, 0.9, 1), "dark"); blob(R, "jaw", (0, 47.8, -7.8), (7.4, 3.6, 7), "blueD")
    for s in (-1, 1): R.cube("head", (2.3 * s - 1.3, 52.8, -11.1), (2.6, 1.7, 0.8), "dark"); R.cube("head", (2.2 * s - 0.7, 53.0, -11.4), (1.4, 1.1, 0.7), "eyeb"); [R.tail([f"hair{(s + 1) // 2}{q}_{j}" for j in range(4)], "head", (3.9 * s, 55.6, -7 + 3.4 * q), (0.22 * s, -1, 0.14 * q), (4.6, 4.4, 4.0, 3.6), (3.2, 1.2), (1.4, 0.6), "beard") for q in range(3)]
    for i, x in enumerate((-2.2, 0, 2.2)): R.tail([f"beard{i}_{j}" for j in range(4)], "jaw", (x, 47.0, -10.6), (0.04 * x, -1, -0.05), (3.6, 3.4, 3.2, 2.8), (3.0, 1.2), (1.6, 0.7), "beard")
    R.tail([f"top_{j}" for j in range(4)], "head", (0, 57.4, -4.6), (0, -0.2, 1), (3.4, 3.4, 3.2, 3), (6.4, 3), (1.6, 0.8), "beard")
    for sd, s in (("r", -1), ("l", 1)):
        X = 11.5 * s; blob(R, f"arm_{sd}", (X, 45, 0), (7.4, 8, 8), "blue"); blob(R, f"arm_{sd}", (X, 38.4, 0), (5.4, 12, 5.8), "blue"); blob(R, f"fore_{sd}", (X, 31.6, 0), (5.2, 4.6, 5.6), "blueD"); blob(R, f"fore_{sd}", (X, 25.4, 0), (6.0, 12, 6.2), "blue"); [round_(R, f"fore_{sd}", (X, y, 0), 3.5, 1.4, "iron") for y in (20.4, 27.6)]; blob(R, f"hand_{sd}", (X, 15.8, 0), (5.2, 5.0, 6.6), "blueL"); B.fingers(R, sd, "blueL", 2.1, 3.0, "bergL")
        x = 5.0 * s; blob(R, f"thigh_{sd}", (x, 17, 0), (7.2, 12, 7.8), "blue"); blob(R, f"shin_{sd}", (x, 10.6, -0.6), (5.6, 4.4, 6), "blueD"); blob(R, f"shin_{sd}", (x, 5.6, 0), (5.6, 10, 6), "blue"); round_(R, f"shin_{sd}", (x, 3.6, 0), 3.5, 4.0, "pelt"); R.cube(f"foot_{sd}", (x - 3.4, 0, -6.6), (6.8, 2.6, 10.6), "blueD"); [R.cube(f"foot_{sd}", (x - 3.3 + 2.3 * q, 0, -8.2), (2.0, 1.8, 2), "blueL") for q in range(3)]
        # what he fights with, after
        w = R.bone(f"p2_blade_{sd}", f"hand_{sd}", (X, 12.6, 0)); round_(R, w, (X, 12.4, 0), 1.3, 8, "bergD", "z"); R.curve(w, (X, 12.4, -3), (90, 0, 0) if False else tuple(K.TT._aim(A(0, 0, -1))), 6, 6.4, 4.6, 1.0, (1.5, 0, 0), "bergL", 2.6, 0.8); R.curve(w, (X, 11.2, -4), tuple(K.TT._aim(A(0, -0.35, -1))), 3, 4.4, 2.8, 0.8, (0, 0, 0), "berg", 2.0, 0.8)
        q = R.bone(f"p2_shard_{sd}", f"arm_{sd}", (X, 46, 0)); [spire(R, q, (X + s * i, 47 + i, 2 - 2 * i), (0.7 * s, 1, 0.4 - 0.4 * i), 8 - 1.5 * i, 2.8, "bergL", 2, twin=False) for i in range(3)]
    # the glacier
    G_ = R.bone("p1_ice", "chest", (0, 40, 0)); blob(R, G_, (0, 38.6, 5.4), (27, 21, 12), "berg"); blob(R, G_, (0, 50.6, 5.6), (22, 5, 11), "snow"); [chunk(R, G_, c, z, r, ICE) for c, z in (((-11.4, 48.6, 1.5), (13, 12, 14)), ((12.4, 49.4, 1.5), (15, 13, 15)), ((-7, 34.6, -5.4), (10, 12, 7)), ((7.6, 36, -5.8), (11, 14, 7)), ((0, 31.8, 7), (18, 12, 10)), ((-10, 39, 8), (10, 14, 9)), ((11, 38, 8), (10, 15, 9)))]
    for x, z, L, dx in ((-9, 7, 17, -0.35), (-3, 9, 22, -0.1), (4, 9, 19, 0.12), (10, 6, 21, 0.4), (14.5, 2, 13, 0.7), (-14, 2, 12, -0.7)): spire(R, G_, (x, 48, z), (dx, 1, 0.35), L, 6.4, ICE[int(abs(x)) % 4], 3)
    blob(R, G_, (-11.5, 55.0, 1.5), (10, 3, 11), "snow"); blob(R, G_, (12.5, 56.2, 1.5), (12, 3, 12), "snow")
    q = R.bone("p1_skirt", "hips", (0, 22, 0)); [chunk(R, q, c, z, r, ICE, 10) for c, z in (((-6.5, 20, 3.5), (9, 13, 11)), ((6.5, 19, 3.5), (10, 14, 11)), ((0, 21.6, 6.4), (14, 11, 8)))]
    for sd, s in (("r", -1), ("l", 1)):
        x = 5.0 * s; q = R.bone(f"p1_leg_{sd}", f"shin_{sd}", (x, 6, 0)); chunk(R, q, (x + s, 5.4, 0.6), (11, 11, 11.6), r, ("berg", "bergD"), 6); chunk(R, q, (x + 2.4 * s, 9.6, -1), (6, 7, 7), r, ("bergL",))
        q = R.bone(f"p1_thigh_{sd}", f"thigh_{sd}", (x, 17, 0)); chunk(R, q, (x + 1.6 * s, 16.6, -0.8), (9, 10, 10), r, ("berg", "bergL"), 10)
    F = R.bone("p1_fist", "hand_l", (11.5, 15, 0)); blob(R, F, (11.5, 11, 0), (17, 17, 18), "berg"); blob(R, F, (11.5, 20.5, 0), (12.5, 9, 13), "bergD"); [chunk(R, F, c, z, r, ("bergL", "berg", "bergD"), 24) for c, z in (((5.6, 8, -5), (8, 9, 8)), ((17, 8.5, -4), (8, 10, 9)), ((12, 5, 6), (10, 7, 8)), ((17.5, 14, 5), (7, 8, 8)))]; [spire(R, F, (11.5 + 5 * math.sin(a), 8.5, -5 * math.cos(a)), (0.9 * math.sin(a), -0.35, -0.9 * math.cos(a)), 9, 4.4, "bergL", 2, twin=False) for a in (-0.9, 0.0, 0.9, 1.9)]
    q = R.bone("p1_arm", "arm_r", (-11.5, 40, 0)); chunk(R, q, (-12.6, 39.6, 0.6), (8.6, 9, 9), r, ("berg",), 10)
    return R, [[f"rag{i}_{j}" for j in range(4)] for i in range(6)] + [[f"chain{i}_{j}" for j in range(5)] for i in (0, 1)] + [[f"hair{a}{q}_{j}" for j in range(4)] for a in (0, 1) for q in range(3)] + [[f"beard{i}_{j}" for j in range(4)] for i in range(3)] + [[f"top_{j}" for j in range(4)]]

# ================================================================ 용암 군주
LAVA = Body(hh=15, lx=6.4, a=7.4, b=6.8, sy=38, sx=15.0, ua=12.5, fa=12.0, hand=4.0, cy=26, ny=41, nz=-4, hy=42, hz=-6, jy=41, jz=-7)
LAVA.st = dict(by=(0, 0, 0), bp=(0, -1.6, 0.5), hp=(2, 0, 0), sp=(9, 4, 0), ch=(8, 4, 0), nk=(-4, -6, 0), hd=(-10, -4, 0), jw=(3, 0, 0), ar=((-14, -34, 0), 34, (0, 0), 0.4), al=((-14, -18, 0), 32, (6, 0), 0.6), fr=(4, 0, 0), fl=(-4, 0, 0))
LASH = [f"lash{j}" for j in range(8)]
def lava():
    R = Rig("lava", 1024, PAL, 2); B = LAVA; B.bones(R); r = np.random.default_rng(41); CR = ("crust", "crustD", "crust", "basalt")
    def core(b, c, s, k=0.9): blob(R, b, c, tuple(v * k for v in s), "molten")
    def plates(b, c, s, n, t=2.4, name=None):
        """Cooled skin over it, in pieces that do not quite meet."""
        b = R.bone(name, b, c) if name else b; w, h, d = (v / 2 for v in s)
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n; y = (-0.28, 0.30)[i % 2] * 2 * h; cx = (w * math.sin(a), d * -math.cos(a)); R.cube(b, (c[0] + cx[0] - s[0] * 0.30, c[1] + y - h * 0.50, c[2] + cx[1] - t / 2), (s[0] * 0.60, h * 1.0, t), CR[int(r.integers(4))], rot=(r.uniform(-7, 7), math.degrees(-a) * -1 if False else -math.degrees(a), r.uniform(-9, 9)), pivot=(c[0] + cx[0], c[1] + y, c[2] + cx[1]))
    core("hips", (0, 15.6, 0), (16, 9, 12)); core("spine", (0, 21.4, -0.6), (18, 12, 13)); core("chest", (0, 33, 0), (27, 15, 15)); blob(R, "hips", (0, 13.6, 0), (14, 5, 12), "crustD"); round_(R, "hips", (0, 17.4, 0), 8.4, 2.6, "basalt")
    for i, x in enumerate((-5.6, 0, 5.6)): [R.tail([f"tab{i + 3 * q}_{j}" for j in range(3)], "hips", (x, 16.4, z), (0.05 * x, -1, 0.12 * (1 if z > 0 else -1)), (4.0, 3.8, 3.4), (4.8, 4.2), (1.5, 1.2), "crustD" if (i + q) % 2 else "basalt") for q, z in enumerate((-7.0, 6.6))]
    plates("spine", (0, 21.6, -0.6), (17, 12, 13), 8); [R.cube("chest", (x - 1.2, y, -8.2), (2.4, 5.2, 1.6), "crustD", rot=(0, 0, a), pivot=(x, y + 2.6, -8)) for x, y, a in ((-9.5, 28, 24), (9.5, 28, -24), (-11, 34, 8), (11, 34, -8))]
    C1 = R.bone("p1_shell", "chest", (0, 33, 0)); blob(R, C1, (0, 32.6, 1.6), (25.4, 14.4, 14.4), "crust"); plates(C1, (0, 33, 0), (27, 15, 16), 10, 3); [blob(R, C1, (6 * s, 34.6, -7.0), (11.4, 9.4, 4.0), "crust", rot=(0, 0, 7 * s)) for s in (-1, 1)]; [R.cube(C1, (6.0 * s - 4.0, 29.0, -9.2), (8, 0.9, 0.9), "molten", rot=(0, 0, 12 * s), pivot=(6 * s, 29.4, -9)) for s in (-1, 1)]; R.cube(C1, (-0.5, 28.4, -9.2), (1.0, 11, 1.0), "molten")
    # organ pipes of basalt: on his shoulders and up behind his head
    for i in range(11): a = -1.35 + 0.27 * i; x, z = 15.5 * math.sin(a), 6.4 - 1.5 * abs(a); h = 13 + 9 * math.cos(a * 1.25) + (2.4, -1.5, 0.8)[i % 3]; round_(R, "chest", (x, 37 + h / 2, z), 2.3, h, ("basalt", "crustD")[i % 2]); R.cube("chest", (x - 1.5, 36.8 + h, z - 1.5), (3.0, 0.7, 3.0), "molten")
    blob(R, "chest", (0, 40, 4), (28, 7, 9), "crustD")
    # a head like a cracked crucible
    blob(R, "neck", (0, 40.6, -4), (9, 6, 8), "molten"); blob(R, "head", (0, 45.6, -8), (11.4, 9.6, 10.4), "crust"); R.cube("head", (-6.2, 47.4, -14.6), (12.4, 3.0, 3.4), "crustD", rot=(-8, 0, 0), pivot=(0, 48, -13)); [R.cube("head", (2.9 * s - 1.7, 45.2, -14.0), (3.4, 1.7, 1.0), "hot", rot=(0, 0, -14 * s), pivot=(2.9 * s, 46, -13.6)) for s in (-1, 1)]; R.cube("head", (-4.6, 41.6, -13.2), (9.2, 2.6, 5), "molten"); [R.cube("head", (x - 0.7, 41.0, -13.8), (1.4, 3.2, 1.2), "crustD") for x in (-3.4, -1.1, 1.2, 3.5)]
    blob(R, "jaw", (0, 39.4, -9.6), (12, 4.6, 9.4), "crustD"); [R.cube("jaw", (x - 0.8, 40.6, -14.4), (1.6, 2.2, 1.4), "basalt") for x in (-4.4, -1.6, 1.6, 4.4)]; [R.tail([f"drool{i}_{j}" for j in range(3)], "jaw", (x, 38.2, -13.4), (0, -1, 0), (2.0, 2.2, 2.0), (1.5, 0.7), (1.3, 0.6), "molten") for i, x in enumerate((-3.6, 0.6, 3.4))]
    for i, (x, h) in enumerate(((-4.2, 5), (-1.6, 7.5), (1.4, 6.4), (4.2, 8.4))): round_(R, "head", (x, 50 + h / 2, -7 + 0.6 * i), 1.6, h, "basalt"); R.cube("head", (x - 1, 50 + h - 0.2, -8 + 0.6 * i), (2, 0.7, 2), "molten")
    for sd, s in (("r", -1), ("l", 1)):
        X = 15.0 * s; core(f"arm_{sd}", (X, 37.6, 0), (12, 11, 12)); core(f"arm_{sd}", (X, 31.4, 0), (8.4, 9, 8.8), 1); blob(R, f"arm_{sd}", (X + 1.4 * s, 39.4, 0), (12, 9.4, 13), "crust", rot=(0, 0, -10 * s)); plates(f"arm_{sd}", (X, 32, 0), (9, 9, 9.4), 6, 2, f"p1_arm_{sd}"); core(f"fore_{sd}", (X, 21, 0), (10, 13, 10))
        x = 6.4 * s; core(f"thigh_{sd}", (x, 11.6, 0), (9.4, 10, 10)); plates(f"thigh_{sd}", (x, 11.6, 0), (9.6, 9, 10), 6, 2); core(f"shin_{sd}", (x, 5.2, 0), (9, 9.4, 9)); plates(f"shin_{sd}", (x, 5.4, 0), (9.6, 9, 9.6), 6, 2.2); blob(R, f"foot_{sd}", (x, 1.8, -1.6), (10.6, 4.0, 13), "crustD"); R.cube(f"foot_{sd}", (x - 4.4, 0.2, -8.6), (8.8, 1.0, 1.0), "molten")
    X = 15.0; plates("fore_l", (X, 21, 0), (12, 13, 12), 8, 3); blob(R, "hand_l", (X, 11.6, 0), (12, 9.4, 12), "crust"); [R.cube("hand_l", (X - 5.6 + 3.7 * q, 7.6, -7.2), (3.4, 4.6, 3.2), "basalt") for q in range(3)]; [round_(R, "fore_l", (X + 5.6, 17 + 5 * q, 0), 1.6, 5, "basalt", "x") for q in (0, 1)]
    X = -15.0; blob(R, "fore_r", (X, 24.6, 0), (11, 5, 11), "crust"); plates("fore_r", (X, 18.6, 0), (10, 6, 10), 5, 2, "p1_cuff"); blob(R, "hand_r", (X, 12.4, 0), (8, 7, 8), "molten")
    p = A(X, 9.4, 0); par = "hand_r"
    for j, nm in enumerate(LASH):
        l = 6.4; w = 5.8 - 0.42 * j; b = R.bone(nm, par, tuple(p)); R.cube(b, (p[0] - w / 2, p[1] - l - 0.6, p[2] - w / 2), (w, l + 1.2, w), "molten"); q = w * 1.28; R.cube(b, (p[0] - q / 2, p[1] - l * 0.72, p[2] - q / 2), (q, l * 0.42, q), CR[j % 4], rot=(0, 20 * j, 0), pivot=tuple(p)); p = p - [0, l, 0]; par = b
    [spire(R, par, (X, p[1] + 1.5, 0), d, 7.0, 4.2, "basalt", 2, twin=False) for d in ((0, -1, 0), (0.9, -0.7, 0), (-0.9, -0.7, 0), (0, -0.7, 0.9), (0, -0.7, -0.9))]
    q = R.bone("p2_run", "chest", (0, 33, -7)); [R.cube(q, (x - w / 2, y, -8.4), (w, h, 1.6), "molten") for x, y, w, h in ((-7.5, 28, 3, 9), (-2.4, 26, 3.4, 12), (3.2, 27, 2.6, 11), (8, 29, 3, 8))]; blob(R, q, (0, 33.6, -7.2), (13, 9, 3), "hot")
    return R, [[f"tab{i}_{j}" for j in range(3)] for i in range(6)] + [[f"drool{i}_{j}" for j in range(3)] for i in range(3)]

# ================================================================ 고블린 왕
GOB = Body(hh=10.5, lx=5.4, a=5.4, b=4.6, sy=27, sx=12.0, ua=10, fa=9.5, hand=3.4, cy=18, ny=30, nz=-3.5, hy=31, hz=-5, jy=31, jz=-6)
GOB.st = dict(by=(0, 0, 0), bp=(0, -0.8, 1), hp=(2, 0, 0), sp=(6, -6, 0), ch=(6, -4, 0), nk=(0, 4, 0), hd=(-6, 6, 4), jw=(6, 0, 0), ar=((-24, -26, 0), 46, (10, 0), 1.0), al=((-10, -30, 0), 40, (0, 0), 0.5), fr=(2, 0, 0), fl=(-2, 0, 0))
KEY = [f"key{j}" for j in range(5)]
def gate(R, b, x0, y0, z, w, h, f=-1):
    """A castle door, whole or nearly: planks, bands, studs, a ring. f: which way it looks (-1 ahead)."""
    q = lambda x, y, a, c, dz, t, kind: R.cube(b, (x0 + x - a / 2, y0 + y, z + (f * dz - t / 2)), (a, c, t), kind)
    q(-w * 0.335, 0, w * 0.33, h, 0, 2.6, "oak"); q(w * 0.335, 0, w * 0.33, h, 0, 2.6, "oak"); q(0, h * 0.60, w * 0.36, h * 0.40, 0, 2.6, "oak"); q(0, 0, w * 0.36, h * 0.14, 0, 2.6, "oak"); q(0, h, w * 0.80, 2.4, 0, 2.6, "oakD"); q(0, h + 2.2, w * 0.50, 1.8, 0, 2.6, "oakD")
    for y in (h * 0.10, h * 0.62, h * 0.88): q(-w * 0.335, y, w * 0.34, 2.0, 1.4, 1.0, "iron"); q(w * 0.335, y, w * 0.34, 2.0, 1.4, 1.0, "iron"); q(0, y, w * 0.36, 2.0, 1.4, 1.0, "iron") if y > h * 0.5 else None; [q(x * w, y + 0.4, 1.2, 1.2, 2.1, 0.8, "steel") for x in (-0.44, -0.26, 0.26, 0.44)]
    [q(s * (w / 2 - 0.6), 0, 1.6, h + 0.6, 0.2, 3.2, "ironD") for s in (-1, 1)]
def goblin():
    R = Rig("gobking", 1024, PAL, 2); B = GOB; B.bones(R); r = np.random.default_rng(51)
    blob(R, "hips", (0, 10.6, 0), (15, 7, 12), "gobD"); blob(R, "spine", (0, 16.4, -1.6), (19, 13, 16.4), "gobL"); blob(R, "spine", (0, 16.8, 2.4), (18.4, 12, 12), "gob"); blob(R, "chest", (0, 24.6, 0), (21, 10, 13), "gob"); round_(R, "hips", (0, 11.6, 0), 8.6, 2.2, "leather"); [R.tail([f"hem{i}_{j}" for j in range(2)], "hips", (x, 11, z), (0.04 * x, -1, 0), (3.2, 3.0), (4.6, 4.8), (0.8, 0.6), "royal") for i, (x, z) in enumerate(((-5, -6.4), (0, -7), (5, -6.4), (-5, 6), (0, 6.6), (5, 6)))]
    # his cloak, somebody's; and all that would not fit in his pockets
    blob(R, "chest", (0, 28.4, 3.4), (22, 4.6, 10), "furL"); [R.tail([f"cloak{i}_{j}" for j in range(4)], "chest", (x, 28.0, 8.0), (0.05 * x, -1, 0.10), (5.4, 5.4, 5.2, 4.8), (5.8, 6.8), (1.0, 0.7), "royal") for i, x in enumerate((-7.8, -2.6, 2.6, 7.8))]
    S_ = R.bone("sack", "chest", (4, 24, 8)); blob(R, S_, (3.6, 22, 13), (15, 15, 11), "sack"); blob(R, S_, (3.6, 30.4, 12.4), (7, 4.4, 6), "sack"); round_(R, S_, (3.6, 29.0, 12.4), 3.2, 1.4, "rope"); [R.cube(S_, (x - 1.6, y, z - 0.4), (3.2, 3.2, 0.9), "coin", rot=(r.uniform(-30, 30), 0, r.uniform(-60, 60)), pivot=(x, y + 1.6, z)) for x, y, z in ((0.6, 31.6, 11), (4.6, 32.6, 12), (7.4, 31.0, 13), (2.6, 33.2, 13.6))]; round_(R, S_, (8.8, 33, 12), 0.7, 11, "brass"); [round_(R, S_, (8.8 + x, 38 + y, 12), 0.6, 3.4, "brass") for x, y in ((-2.6, 0), (2.6, 0), (0, 1.8))]; R.cube(S_, (6.2, 36.2, 11.5), (5.2, 1.0, 1.0), "brass"); round_(R, S_, (-3.0, 32, 13), 0.6, 13, "bark"); R.cube(S_, (-2.6, 33, 12.6), (7.0, 5.0, 0.7), "cloth", rot=(0, 0, 8), pivot=(-3, 36, 13))
    # head: ears, nose, somebody's crown
    blob(R, "neck", (0, 29.6, -3), (10, 5, 8), "gobD"); blob(R, "head", (0, 34.6, -7.4), (14.4, 10.4, 11.4), "gob"); R.cube("head", (-6.4, 36.8, -13.8), (12.8, 2.0, 2.6), "gobD", rot=(-8, 0, 0), pivot=(0, 37, -12)); R.curve("head", (0, 35.6, -12.6), tuple(K.TT._aim(A(0, -0.25, -1))), 4, 2.9, 4.0, 1.8, (-10, 0, 0), "gobL")
    for s in (-1, 1):
        R.cube("head", (3.7 * s - 1.8, 34.6, -13.4), (3.6, 2.5, 0.9), "dark"); R.cube("head", (3.5 * s - 1.1, 34.9, -13.7), (2.2, 1.9, 0.8), "eye"); R.cube("head", (3.1 * s - 0.4, 35.1, -13.95), (0.8, 1.2, 0.5), "pupil"); [R.tail([f"ear{(s + 1) // 2}_{j}" for j in range(4)], "head", (6.6 * s, 35.4, -6.4), (s, 0.22, 0.38), (4.0, 3.8, 3.6, 3.2), (5.4, 1.4), (1.5, 0.7), "gob")]; round_(R, f"ear{(s + 1) // 2}_1", (12.0 * s, 33.0, -4.4), 1.3, 0.8, "coin", "x")
    blob(R, "jaw", (0, 30.2, -8.8), (13.4, 4.2, 9.4), "gobL"); R.cube("jaw", (-5.4, 31.9, -13.0), (10.8, 0.9, 6), "dark"); [R.cube("jaw", (x - 0.7, 31.8, -13.4), (1.4, h, 1.2), k) for x, h, k in ((-4.4, 2.8, "tusk"), (-1.8, 1.7, "coin"), (0.6, 1.9, "tusk"), (2.4, 1.6, "coin"), (4.6, 3.2, "tusk"))]
    Q = R.bone("crown", "head", (0, 39.4, -7), (0, 0, -9)); round_(R, Q, (0, 40.8, -7), 5.6, 2.8, "coin"); [(R.cube(Q, (5.4 * math.sin(a) - 1.0, 41.8, -7 - 5.4 * math.cos(a) - 1.0), (2, 3.8 + (i % 2) * 1.4, 2), "coin"), R.cube(Q, (5.4 * math.sin(a) - 0.6, 45.6 + (i % 2) * 1.4, -7 - 5.4 * math.cos(a) - 0.6), (1.2, 1.2, 1.2), "red" if i % 2 else "eyeb")) for i, a in enumerate(np.arange(8) * math.pi / 4)]
    for sd, s in (("r", -1), ("l", 1)):
        X = 12.0 * s; blob(R, f"arm_{sd}", (X, 26.4, 0), (8.4, 8, 8.6), "gob"); blob(R, f"arm_{sd}", (X, 21.4, 0), (6.4, 9, 6.8), "gob"); blob(R, f"fore_{sd}", (X, 12.6, 0), (7.6, 10, 8), "gob"); [round_(R, f"fore_{sd}", (X, y, 0), 4.2, 1.2, k) for y, k in ((9.4, "coin"), (11.2, "leather"), (13.4, "coin"))]; blob(R, f"hand_{sd}", (X, 5.8, 0), (6.0, 4.8, 7.6), "gob"); B.fingers(R, sd, "gob", 2.3, 2.5, "tusk")
        x = 5.4 * s; blob(R, f"thigh_{sd}", (x, 8.4, 0), (8, 7, 9), "gob"); blob(R, f"shin_{sd}", (x, 4.0, 0), (6.6, 6.4, 7.2), "gob"); R.cube(f"foot_{sd}", (x - 3.6, 0, -7.0), (7.2, 2.8, 11), "leatherD"); R.curve(f"foot_{sd}", (x, 1.4, -6.6), tuple(K.TT._aim(A(0, 0.15, -1))), 3, 2.4, 3.4, 1.2, (-28, 0, 0), "leatherD")
    # the gate round his neck, and its wicket
    G1 = R.bone("p1_gate", "chest", (0, 27, -9), (-12, 0, 0)); gate(R, G1, 0, 3.6, -11.4, 27, 25.6); [R.tail([f"p1_hang{(s + 1) // 2}_{j}" for j in range(2)], "chest", (8.6 * s, 29.4, -4.6), (0.08 * s, -0.16, -1), (3.4, 3.4), (1.6, 1.6), (1.4, 1.4), "ironD") for s in (-1, 1)]; w = R.bone("p1_wicket", G1, (-4.6, 7.2, -11.4)); R.cube(w, (-4.6, 7.4, -12.4), (9.2, 11.4, 2.0), "oakD"); R.cube(w, (-2.6, 13.4, -12.8), (5.2, 3.6, 0.9), "dark"); [R.cube(w, (x - 0.3, 13.4, -13.1), (0.6, 3.6, 0.7), "steel") for x in (-1.5, 0, 1.5)]; [R.cube(w, (-4.6, y, -12.9), (9.2, 1.2, 0.8), "iron") for y in (8.6, 17.6)]; round_(R, w, (3.0, 11.2, -13.0), 1.2, 0.8, "brass", "z")
    G2 = R.bone("p2_gate", "fore_l", (17.2, 13, 0), (0, -90, 0)); gate(R, G2, 17.2, 0.6, -1.0, 22, 23); [R.cube(G2, (17.2 - 4, y, -2.0), (8, 6.6, 2.2), "oakD", rot=(0, 0, a), pivot=(17.2, y + 3, -1)) for y, a in ((4.4, 8), (10, -6))]
    # the key
    p = A(-12.0, 3.4, 0); par = "hand_r"; round_(R, "hand_r", (-12, 3.6, 0), 1.2, 11, "leather", "z")
    for j, nm in enumerate(KEY[:-1]): b = R.bone(nm, par, tuple(p)); w = (1.4, 3.0) if j % 2 else (3.0, 1.4); [R.cube(b, (p[0] - w[0] / 2, p[1] - 4.4, p[2] + q * w[1] / 2 - 0.5), (w[0], 5.0, 1.0), "iron") for q in (-1, 1)]; p = p - [0, 4.0, 0]; par = b
    b = R.bone(KEY[-1], par, tuple(p)); y = p[1]; [round_(R, b, (-12 + 3.4 * math.cos(a), y - 4 + 3.4 * math.sin(a), 0), 1.2, 3.4, "coin", "z") for a in np.arange(8) * math.pi / 4]; round_(R, b, (-12, y - 15.4, 0), 1.7, 16, "coin"); round_(R, b, (-12, y - 8.6, 0), 2.4, 1.6, "brass"); [R.cube(b, (-12 + 1.2, y - 23 + 3.6 * q, -1.2), (6.4 - 1.4 * (q % 2), 2.4, 2.4), "coin") for q in range(3)]
    return R, [[f"hem{i}_{j}" for j in range(2)] for i in range(6)] + [[f"cloak{i}_{j}" for j in range(4)] for i in range(4)] + [[f"ear{i}_{j}" for j in range(4)] for i in (0, 1)]

from warlordmoves import MOVES, HOLD, WU, ROPES                       # noqa: E402
ALL = {"frost_giant": (frost, FROST, (2.2, 4.8), 1.3), "lava_lord": (lava, LAVA, (2.6, 4.6), 1.32), "goblin_king": (goblin, GOB, (2.4, 3.6), 1.3)}
LINE = {"lava_lord": (LASH, 0.030, 2.4), "goblin_king": (KEY, 0.022, 1.6)}                        # (what hangs from the right hand, how late each link is, how far off the ground)
def held(key, n):
    if key == "frost_giant": return {"r": (["p2_blade_r"], -5) if n in ("cut1", "cut2", "cut3", "spin") else ([], 0), "l": (["p2_blade_l"], -5) if n in ("cut1", "cut2", "cut3", "spin") else (["p1_fist"], -7)}
    return {"r": ([], 0), "l": ([], 0)}
def clips(key, chains, R, only=None):
    B = ALL[key][1]; out = {}
    for n, f in MOVES[key].items():
        if only is not None and n not in only: continue
        c = B.done(f(B), R, chains, held(key, n), n == "death")
        if key in LINE and n != "changed": names, late, fl = LINE[key]; BB.rope(R, c, names, ROPES[key](n, c.L), late, fl)
        out[n] = c
    return out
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
            p = C["idle"].pose(t); pos = p.pop("pos", {}); hide = [b for b in R.bones if b.startswith("p1_" if p2 else "p2_")]; P, U, L = G.quads(g, p, pos, hide); return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(560, 520), scale=7.4 if key != "goblin_king" else 9.5, centre=(0, 32 if key != "goblin_king" else 21, 0), ss=1)
        G.cells([pic(0, 28), pic(0, 205, 14), pic(1, 28), pic(1, 330, 14)], 4).save(f"{out}/{key}_view.png")
