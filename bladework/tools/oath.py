"""연타, the last two (docs/arcania/boss_redesign.md), and the greatest of them.

  fallen_knight     타락한 성기사   a saint carved for a church door, who got down. Both wings are broken. At 60% he pulls the bones of them out of his own back.     To do: when he stands at his vow, do not strike the front of him; go round
  db_chaos_throne   혼돈의 왕 카오스   a suit of armour as high as a gate, with nobody in it and three faces to turn about: one laughs, one weeps, one is wroth, and each has its own way of killing. At 60% the plates let go of each other and there are six arms; at 30% he is wearing the country.     To do: strike while he changes faces. The one he had on breaks, and what it could do is gone

    python3 tools/oath.py out_dir [key]"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB, flurry as FL
from bosskit import A, Rig
from bigbody import Body, blob, round_
from flurry import aim, strips
PAL = {**FL.PAL, "mar": ((198, 192, 184), "tomb"), "marD": ((150, 144, 144), "tomb"), "marL": ((226, 220, 208), "tomb"), "gilt": ((196, 158, 84), "trim"), "giltD": ((138, 104, 60), "trim"), "lumen": ((255, 226, 150), "glow"), "sootS": ((70, 64, 74), "tomb"), "shroud": ((146, 138, 142), "silk"), "shroudD": ((94, 86, 100), "silk"), "wing": ((214, 206, 188), "bone"), "wingD": ((164, 152, 136), "bone"), "void": ((24, 20, 30), "soil"), "blade": ((206, 206, 204), "iron"),
    "hull": ((66, 74, 98), "iron"), "hullD": ((42, 46, 64), "iron"), "hullL": ((104, 112, 132), "iron"), "ochre": ((180, 142, 78), "trim"), "ochreD": ((122, 92, 50), "trim"), "cord": ((132, 54, 46), "silk"), "mJoy": ((224, 200, 150), "tomb"), "mJoyD": ((178, 148, 98), "tomb"), "mSad": ((156, 176, 188), "tomb"), "mSadD": ((92, 112, 134), "tomb"), "mIre": ((148, 58, 48), "tomb"), "mIreD": ((92, 36, 36), "tomb"), "wall": ((196, 180, 150), "tomb"), "roof": ((110, 58, 50), "gatewood"), "sky": ((120, 156, 182), "tomb")}

# ================================================================ 타락한 성기사
KN = Body(hh=22.5, lx=4.5, a=10.8, b=10.2, sy=46, sx=10.6, ua=11.0, fa=10.2, hand=3.4, cy=33.5, ny=48.6, nz=-1.4, hy=50.8, hz=-2.0, jy=52.0, jz=-3.4)
KN.st = dict(by=(0, 18, 0), bp=(0, -1.4, 0.4), hp=(0, 0, 0), sp=(3, -4, 0), ch=(2, -6, 0), nk=(0, -4, 0), hd=(-2, -4, 0), jw=(0, 0, 0), ar=((-26, -18, 0), 34, (44, 0), 1.0), al=((-34, -10, 0), 62, (10, 0), 0.7), fr=(-5.5, 0, 0), fl=(6, 0, 0))
def seam(R, b, x, y, z, r, L=6.0, d=0.7, w=0.55):
    """A crack with light in it: three short runs, each turning on the last."""
    a = math.radians(r); p = A(x, y) - A(-math.sin(a), math.cos(a)) * L * 0.5
    for i, (k, t) in enumerate(((0.36, 28), (0.38, -34), (0.32, 20))): u = math.radians(r + t); v = A(-math.sin(u), math.cos(u)) * L * k; c = p + v / 2; R.cube(b, (c[0] - w * (0.5 + 0.2 * (i == 1)), c[1] - L * k * 0.56, z - d / 2), (w * (1 + 0.4 * (i == 1)), L * k * 1.12, d), "lumen", rot=(0, 0, r + t), pivot=(c[0], c[1], z)); p = p + v
def longsword(R, b, X, y):
    """What he was carved with. The stone is off the edge of it."""
    round_(R, b, (X, y, 1.4), 1.0, 11, "shroudD", "z"); round_(R, b, (X, y, 7.6), 1.8, 2.4, "gilt", "z"); blob(R, b, (X, y, -4.8), (3.0, 4.0, 3.0), "gilt"); [R.curve(b, (X, y + 1.0 * s, -4.8), aim(0, s, -0.25), 3, 3.0, 2.6, 1.6, (-12 * s, 0, 0), "gilt") for s in (-1, 1)]
    R.cube(b, (X - 0.9, y - 2.5, -31), (1.8, 5.0, 26), "marL"); R.cube(b, (X - 0.45, y - 3.3, -33), (0.9, 6.6, 27), "blade"); R.cube(b, (X - 1.15, y - 0.6, -26), (2.3, 1.2, 20), "gilt"); [R.cube(b, (X - 0.45, y - 3.3 + q * 0.8, -33 - 1.5 * (q + 1)), (0.9, 6.6 - 1.6 * q, 1.7), "blade") for q in range(4)]; [R.cube(b, (X - 1.25, y + a, z), (2.5, 0.6, 3.2), "lumen", rot=(r, 0, 0), pivot=(X, y, z)) for a, z, r in ((1.2, -14, 34), (-1.8, -20, -28), (0.6, -27, 40))]
def wingsword(R, b, X, y, s):
    """A bone as long as he is tall, sharp where it snapped."""
    round_(R, b, (X, y, 1.0), 1.3, 9, "wing", "z"); blob(R, b, (X, y, 6.0), (4.0, 4.6, 3.6), "wingD"); [round_(R, b, (X, y, z), 1.6, 1.0, "shroudD", "z") for z in (-2.0, 0.4, 2.8)]; R.curve(b, (X, y, -3.0), aim(0, 0.05, -1), 7, 5.0, 3.4, 1.2, (-3.2, 0, 0), "wing", 2.0, 0.8); R.curve(b, (X, y - 1.6, -5.0), aim(0, 0.03, -1), 7, 4.7, 1.0, 0.6, (-3.2, 0, 0), "marL", 2.6, 1.2); [R.cube(b, (X - 1.4, y - 0.4 + 0.12 * q * q * 0.6, -8.0 - 6.2 * q), (2.8, 0.7, 2.6), "lumen", rot=(38 * (-1) ** q, 0, 0), pivot=(X, y, -8 - 6.2 * q)) for q in range(4)]
def wing(R, s, n, whole, ch):
    """Nothing is left on it but the bones. s: which side; whole: how much there is of it."""
    a = R.bone(f"wg{n}_0", "chest", (4.4 * s, 43.5, 5.0)); d0 = A(0.62 * s, 0.86, 0.52); d0 /= np.linalg.norm(d0); L0 = 19 if whole else 13; p = A(4.4 * s, 43.5, 5.0); R.curve(a, tuple(p), aim(*d0), 3, L0 / 2.64, 5.0, 3.4, (0, 0, 0), "wing"); blob(R, a, tuple(p), (6.4, 6.4, 5.6), "mar"); q = p + d0 * L0
    if not whole: [R.curve(a, tuple(q + A(0.8 * i, 0, 0.6 * i)), aim(0.5 * s + 0.35 * i, 1, 0.35), 2, 2.8, 2.6, 0.5, (0, 0, 0), "wingD") for i in (-1, 0, 1)]; R.cube(a, tuple(q - 1.2), (2.4, 2.4, 2.4), "lumen", rot=(30, 40, 0), pivot=tuple(q)); ch.append([a]); spots = [(0.40, 13), (0.72, 10)]
    else:
        b = R.bone(f"wg{n}_1", a, tuple(q)); d1 = A(0.80 * s, -0.10, 0.62); d1 /= np.linalg.norm(d1); blob(R, b, tuple(q), (5.2, 5.2, 5.2), "wingD"); R.curve(b, tuple(q), aim(*d1), 3, 6.8, 3.6, 2.2, (0, 0, -7 * s), "wing"); ch.append([a, b]); spots = [(0.35, 16), (0.68, 21), (1.10, 27), (1.42, 25), (1.75, 21)]
    for i, (u, l) in enumerate(spots):
        at, par = (p + d0 * L0 * u, a) if u <= 1 else (q + d1 * 18 * (u - 1), f"wg{n}_1"); drop = f"p1_f{n}_{i}" if whole and i in (2, 3) else f"f{n}_{i}"; ch.append([f"{drop}_{j}" for j in range(3)]); R.tail(ch[-1], par, tuple(at), (0.24 * s, -1, 0.30), (l * 0.4, l * 0.34, l * 0.26), (4.4, 1.6), (1.6, 0.7), ("wing", "wingD")[i % 2])
def knight():
    R = Rig("oathknight", 1024, PAL, 2); B = KN; B.bones(R); ch = []; H = "head"
    # a statue: robes and plate cut out of one stone, and the cracks have light in them
    blob(R, "hips", (0, 23.4, 0), (12.6, 7.0, 9.0), "marD"); blob(R, "spine", (0, 29.4, 0), (11.2, 10.4, 8.4), "sootS"); [round_(R, "spine", (0, 26.4 + 3.0 * q, 0), 6.0 - 0.2 * q, 2.4, ("mar", "marD")[q % 2]) for q in range(3)]; blob(R, "chest", (0, 40.8, 0), (18.4, 13.6, 11.0), "mar"); [blob(R, "chest", (4.2 * s, 42.4, -4.6), (8.2, 8.0, 3.8), "marL", rot=(0, 8 * s, 5 * s)) for s in (-1, 1)]; R.cube("chest", (-1.1, 35.6, -7.2), (2.2, 11.4, 1.8), "gilt")
    round_(R, "hips", (0, 25.2, 0), 6.7, 2.2, "gilt"); R.cube("hips", (-2.4, 23.6, -7.6), (4.8, 4.8, 1.4), "giltD"); R.cube("hips", (-1.2, 24.8, -8.0), (2.4, 2.4, 0.8), "lumen", rot=(0, 0, 45), pivot=(0, 26, -7.6)); blob(R, "chest", (0, 47.4, 0.6), (13.4, 4.4, 9.0), "marD"); round_(R, "chest", (0, 48.8, -0.8), 5.2, 1.6, "gilt")
    for b, pts in (("chest", ((-6.8, 45.6, 20), (-5.0, 42.8, -34), (-6.2, 39.8, 26), (-4.2, 37.0, -30), (3.2, 46.0, -40), (5.6, 44.0, 30))), ("spine", ((3.0, 31.0, 30), (1.4, 28.2, -36)))):
        for x, y, r in pts: seam(R, b, x, y, -6.45 if b == "chest" and y > 39 else -5.6 if b == "chest" else -5.3, r, 6.4)
    [seam(R, "chest", x, y, 5.6, r, 7.4, 0.8, 0.8) for x, y, r in ((0, 45, 12), (1.4, 41.4, -38), (-0.8, 38.2, 30), (3.0, 38.4, -70), (-3.4, 42.8, 70), (0.6, 35, -14))]
    [R.cube("hips", (5.9 * s - 3.0, 16.6, -4.4), (6.0, 7.6, 8.8), "mar", rot=(0, 0, 14 * s), pivot=(5.9 * s, 24, 0)) for s in (-1, 1)]; [R.cube("hips", (6.9 * s - 2.6, 13.2, -3.8), (5.2, 4.6, 7.6), "marD", rot=(0, 0, 18 * s), pivot=(5.9 * s, 24, 0)) for s in (-1, 1)]
    ch.append([f"tab_{j}" for j in range(4)]); R.tail(ch[-1], "hips", (0, 23.6, -6.2), (0, -1, -0.06), (4.8, 4.6, 4.2, 3.6), (7.6, 5.8), (1.1, 0.7), "shroud"); R.cube("tab_1", (-1.4, 15.6, -7.6), (2.8, 5.0, 0.6), "gilt"); R.cube("tab_1", (-2.8, 17.6, -7.6), (5.6, 1.6, 0.6), "gilt")
    for i, x in enumerate((-6.2, -2.2, 2.2, 6.2)): n = 6; ch.append([f"cape{i}_{j}" for j in range(n)]); R.tail(ch[-1], "chest", (x, 46.6, 5.4), (0.02 * x, -1, 0.10), (6.4, 6.4, 6.2, 6.0, 5.4 - (i % 2), 4.6 - 1.6 * (i % 2)), (5.4, 4.0), (1.4, 0.7), ("shroud", "shroudD")[i % 2])
    for i, (x, z) in enumerate(((-5.4, 3.8), (0, 5.2), (5.4, 3.8))): ch.append([f"robe{i}_{j}" for j in range(4)]); R.tail(ch[-1], "hips", (x, 23, z), (0.04 * x, -1, 0.08), (5.0, 4.8, 4.4, 3.8), (5.6, 4.4), (1.1, 0.7), ("shroudD", "shroud")[i % 2])
    # the helm: one half of the crown of it gone, and what looks out is not a face
    blob(R, "neck", (0, 49.6, -1.6), (6.0, 5.4, 6.4), "sootS"); blob(R, H, (0, 55.6, -2.6), (9.2, 9.6, 10.0), "mar"); blob(R, H, (0, 60.2, -2.2), (7.6, 2.6, 8.4), "marL"); R.cube(H, (-4.2, 51.6, -8.05), (8.4, 6.0, 1.4), "void"); R.cube(H, (-0.8, 51.2, -9.2), (1.6, 10.2, 1.6), "gilt"); R.cube(H, (-4.8, 57.0, -8.9), (9.6, 1.8, 2.4), "marL", rot=(-6, 0, 0), pivot=(0, 57, -7))
    for s in (-1, 1): R.cube(H, (2.6 * s - 1.5, 55.2, -8.35), (3.0, 1.0, 0.6), "lumen", rot=(0, 0, -10 * s), pivot=(2.6 * s, 56, -8)); R.cube(H, (4.2 * s - 0.9, 50.6, -8.6), (1.8, 7.0, 7.0), "marD", rot=(0, 9 * s, 0), pivot=(4.2 * s, 54, -5)); R.cube(H, (5.0 * s - 0.7, 54.6, -4.0), (1.4, 3.6, 3.6), "gilt")
    J = "jaw"; [R.cube(J, (1.75 * i - 0.6, 50.0, -8.7), (1.2, 4.0, 1.2), "marL") for i in (-2, -1, 1, 2)]; R.cube(J, (-4.4, 49.2, -8.0), (8.8, 1.8, 5.4), "marD")
    for s, k in ((1, 4), (-1, 2)):                                                                     # (a little stone wing over either ear; the right one is broken too)
        for j in range(k): R.curve(H, (5.4 * s, 56.0 + 1.1 * j, -2.6 + 1.0 * j), aim(0.34 * s, 0.86, 0.75 - 0.12 * j), 3, 2.6 + 0.5 * j, 2.2, 0.8, (6, 0, 0), "marL", 1.0, 0.6)
    for i in range(12):                                                                                # (what was a halo: seven pieces of it, on two iron pins)
        if i in (1, 2, 6, 7, 8): continue
        t = math.radians(30 * i); c = A(9.6 * math.sin(t), 58.6 + 9.6 * math.cos(t), 4.4); R.cube(H, tuple(c - A(2.4, 0.9, 0.9)), (4.8, 1.8, 1.8), "gilt", rot=(0, 0, -30 * i), pivot=tuple(c)); q = c * A(1.17, 1, 1) + A(0, 1.8 * math.cos(t), 0); i % 2 or R.cube(H, tuple(q - A(0.8, 1.8, 0.7)), (1.6, 3.6, 1.4), "giltD", rot=(0, 0, -30 * i), pivot=tuple(q))
    [round_(R, H, (4.0 * s, 57.6, 3.0), 0.6, 4, "ironD", "z") for s in (-1, 1)]
    wing(R, 1, 0, True, ch); wing(R, -1, 1, False, ch)
    P2 = R.bone("p2_torn", "chest", (0, 42, 5)); [seam(R, P2, x, y, 5.9, r, 9, 1.4, 1.5) for x, y, r in ((4.2, 42.6, 24), (-4.0, 42.0, -20), (2.2, 38.0, -30), (-2.4, 37.2, 34))]; [BB.spire(R, P2, (x, y, 6.0), (0.3 * x / 5, 0.2, 1), 6, 2.4, "marL", 2, twin=False) for x, y in ((5.6, 45, ), (-5.4, 44.6), (1.0, 40.6), (-1.6, 45.4))]
    for sd, s in (("r", -1), ("l", 1)):
        X, x = B.sx * s, B.lx * s; y = B.sy; blob(R, f"arm_{sd}", (X, y - 5.6, 0), (6.0, 11.4, 6.4), "marD"); a = f"clav_{sd}"
        for q in range(3): blob(R, f"arm_{sd}" if q else a, (X + s * (1.6 - 0.3 * q), y + 1.8 - 3.6 * q, 0), (10.2 - 1.2 * q, 4.6, 11.0 - 1.2 * q), ("marL", "mar", "marD")[q], rot=(0, 0, -16 * s)); R.cube(f"arm_{sd}" if q else a, (X + s * 1.6 - 4.6 + 0.5 * q, y - 0.6 - 3.6 * q, -5.4 + 0.5 * q), (9.2 - q, 0.9, 10.8 - q), "gilt", rot=(0, 0, -16 * s), pivot=(X + s * 1.6, y + 1.8 - 3.6 * q, 0))
        y -= B.ua; blob(R, f"fore_{sd}", (X, y - 4.8, 0), (6.4, 10.0, 6.8), "mar"); round_(R, f"fore_{sd}", (X, y - 1.0, 0), 3.9, 1.6, "gilt"); round_(R, f"fore_{sd}", (X, y - 8.6, 0), 3.7, 1.2, "giltD"); seam(R, f"fore_{sd}", X, y - 5, -3.4, 20 * s, 5.4); BB.spire(R, f"fore_{sd}", (X, y, 2.6), (0.1 * s, 0.7, 0.9), 6, 3.4, "marL", 2, twin=False); blob(R, f"hand_{sd}", (X, y - B.fa - 1.6, 0), (4.6, 4.2, 5.4), "marD"); B.fingers(R, sd, "mar", 1.9, 2.1)
        blob(R, f"thigh_{sd}", (x, B.hh - 5.2, 0), (6.6, 12, 7.2), "sootS"); R.cube(f"thigh_{sd}", (x - 3.0, B.hh - 9.8, -4.6), (6.0, 8.6, 3.0), "mar"); y = B.hh - B.a; blob(R, f"shin_{sd}", (x, y - 4.6, 0), (6.4, 10.4, 7.0), "mar"); blob(R, f"shin_{sd}", (x, y + 0.6, -2.6), (5.6, 5.0, 4.4), "marL"); BB.spire(R, f"shin_{sd}", (x, y + 1.6, -3.6), (0, 0.9, -0.5), 5, 2.6, "marL", 2, twin=False); round_(R, f"shin_{sd}", (x, y - 3.2, 0), 3.9, 1.0, "gilt"); seam(R, f"shin_{sd}", x, y - 6.2, -3.5, -20 * s, 5.4)
        f = f"foot_{sd}"; R.cube(f, (x - 2.9, 0, -6.6), (5.8, 3.2, 10.4), "marD"); [R.cube(f, (x - 2.7 + 0.35 * q, 0, -6.6 - 1.7 * (q + 1)), (5.4 - 0.7 * q, 2.6 - 0.7 * q, 2.0), "mar") for q in range(3)]
    X = B.sx; y = B.sy - B.ua - B.fa - B.hand - 0.4; longsword(R, R.bone("p1_sword", "hand_r", (-X, y, 0)), -X, y); wingsword(R, R.bone("p2_blade_r", "hand_r", (-X, y, 0)), -X, y, -1); wingsword(R, R.bone("p2_blade_l", "hand_l", (X, y, 0)), X, y, 1); return R, ch

# ================================================================ 혼돈의 왕 카오스
CH = Body(hh=26.5, lx=6.0, a=12.8, b=12.0, sy=55, sx=14.5, ua=13.6, fa=12.6, hand=4.2, cy=40, ny=58.6, nz=-2.0, hy=61.0, hz=-3.0, jy=62.5, jz=-5)
CH.st = dict(by=(0, 14, 0), bp=(0, -1.6, 0.4), hp=(0, 0, 0), sp=(5, -4, 0), ch=(4, -4, 0), nk=(-2, -4, 0), hd=(-5, -4, 0), jw=(0, 0, 0), ar=((-22, -26, 0), 34, (44, 0), 1.0), al=((-26, -28, 0), 44, (10, 0), 0.35), fr=(-6.5, 0, 0), fl=(7, 0, 0))
def scene(R, b, at, kind, s=1.0, tilt=(0, 0, 0)):
    """A piece of the country, torn off with the ground under it."""
    x, y, z = at; q = lambda c, m, k, **o: R.cube(b, (x + (c[0] - m[0] / 2) * s, y + c[1] * s, z + (c[2] - m[2] / 2) * s), tuple(v * s for v in m), k, rot=tilt, pivot=at)
    q((0, -3, 0), (15, 3.4, 13), "turf"); q((0.6, -6, 0), (12, 3.4, 10), "soil"); q((-0.6, -10, 0.4), (8, 4.4, 7), "rock"); q((0.4, -13.6, 0), (4, 4, 4), "rockD")
    if kind == "tower": q((0, 0, 0), (7, 17, 7), "wall"); q((0, 16.6, 0), (9, 2, 9), "tombD"); [q((3.4 * i, 18.4, 3.4 * j), (2, 2.4, 2), "wall") for i in (-1, 1) for j in (-1, 1)]; q((0, 18.4, 0), (5.6, 4, 5.6), "roof"); q((0, 22.4, 0), (3, 3.4, 3), "roof"); q((0, 8, -3.6), (2, 4, 0.8), "void"); q((-5.4, 0, 1), (3.4, 6, 9), "wall")
    if kind == "peak": q((0, 0, 0), (12, 6, 10), "rock"); q((0.8, 5.6, 0.4), (8.6, 6, 7), "rockD"); q((0.2, 11, 0.6), (5.4, 6, 4.8), "peak"); q((0, 16.4, 0.4), (2.6, 4, 2.6), "peak"); q((-4, 5, -2.4), (3.4, 3, 3.4), "peak")
    if kind == "wood":
        for i, (u, w, h) in enumerate(((-4, -2, 13), (3.6, -3, 16), (0, 3.6, 12))): q((u, 0, w), (1.6, 5, 1.6), "bark"); [q((u, 3.6 + (h - 4) * k / 3, w), (6.4 - 1.8 * k, h / 3.2, 6.4 - 1.8 * k), ("pine", "pineL")[(k + i) % 2]) for k in range(3)]
    if kind == "house": q((0, 0, 0), (9, 6, 7), "wall"); [q((0, 6 + 1.6 * k, 0), (11 - 2.6 * k, 1.8, 8.6), "roof") for k in range(4)]; q((-1.6, 0, -3.7), (2.4, 4.2, 0.8), "oakD"); q((2.6, 2.4, -3.7), (1.8, 1.8, 0.8), "void")
def mask(R, i):
    """i: which way about the head it looks. They are carved to be known from across a field."""
    cx, cy, cz = 0, 66.4, -3.0; yaw = -120 * i; b = R.bone(f"fa{i}_m", "mask", (cx, cy, cz), (0, yaw, 0)); M, D = (("mJoy", "mJoyD"), ("mSad", "mSadD"), ("mIre", "mIreD"))[i]; F = cz - 8.0; q = lambda x, y, z, w, h, d, k, r=0: R.cube(b, (x - w / 2, y - h / 2, F + z - d / 2), (w, h, d), k, **(dict(rot=(0, 0, -r), pivot=(x, y, F + z)) if r else {}))
    q(0, 67, 1.6, 12.4, 13.6, 3.2, M); q(0, 59.4, 1.8, 8.6, 3.2, 3.0, D); [q(6.3 * s, 66.6, 2.8, 2.2, 11, 3.4, D) for s in (-1, 1)]; q(0, 66.4, -0.6, 2.2, 5.4, 2.4, M)
    if i == 0:                                                                                         # (it laughs: the eyes are shut with it, the mouth goes from ear to ear)
        [q(3.4 * s, 69.4 + 0.5 * k, -0.2, 2.6 - 0.2 * k, 1.1, 1.0, "void", (24 - 48 * k) * s) for s in (-1, 1) for k in (0,)]; [q((3.4 + 1.5) * s, 69.0, -0.2, 2.2, 1.0, 1.0, "void", -30 * s) for s in (-1, 1)]; q(0, 61.6, -0.2, 6.4, 2.6, 1.2, "void"); [q(4.2 * s, 62.8, -0.2, 3.2, 2.0, 1.2, "void", 36 * s) for s in (-1, 1)]; q(0, 62.4, -0.7, 5.8, 0.9, 0.8, "blade"); [q(4.0 * s, 65.2, -0.2, 3.0, 2.0, 1.2, D, 14 * s) for s in (-1, 1)]; [q(3.6 * s, 72.4, -0.1, 4.0, 1.2, 1.0, D, 16 * s) for s in (-1, 1)]
        for s in (-1, 1): R.curve(b, (5.4 * s, 73, F + 2.4), aim(0.8 * s, 0.7, 0.3), 5, 3.2, 3.0, 1.2, (0, 0, 14 * s), "ochre")
    if i == 1:                                                                                         # (it weeps: and has done so for so long that the tears have worn it)
        [q(3.3 * s, 67.6, -0.2, 3.6, 1.8, 1.2, "void", -22 * s) for s in (-1, 1)]; [q(3.4 * s, 70.6, -0.2, 4.2, 1.1, 1.2, D, -30 * s) for s in (-1, 1)]; q(0, 61.4, -0.2, 3.4, 1.4, 1.2, "void"); [q(2.2 * s, 60.7, -0.2, 2.0, 1.2, 1.2, "void", -34 * s) for s in (-1, 1)]
        for s in (-1, 1): [q((2.4 + 1.7 * k) * s, 63.4 - 2.6 * k * 0.5, -0.5, 0.9, 7.4 + 3.0 * k, 1.0, ("sky", "mSadD")[k]) for k in (0, 1)]; R.curve(b, (6.4 * s, 71, F + 3), aim(0.5 * s, -1, 0.1), 5, 4.0, 2.6, 1.0, (0, 0, 4 * s), "mSadD")
        q(0, 74.6, 1.4, 8.4, 2.4, 3.0, D)
    if i == 2:                                                                                         # (it is wroth)
        [q(3.4 * s, 68.4, -0.2, 3.6, 1.7, 1.2, "lumen", 20 * s) for s in (-1, 1)]; [q(3.0 * s, 70.9, -0.9, 5.8, 1.9, 2.2, D, 26 * s) for s in (-1, 1)]; q(0, 61.8, -0.3, 8.0, 3.4, 1.4, "void"); [q(1.7 * k, 62.9, -0.8, 1.2, 1.4, 0.9, "tusk") for k in (-1, 0, 1)]; [q(3.0 * s, 62.0, -1.1, 1.4, 4.4, 1.2, "tusk") for s in (-1, 1)]; [q(4.4 * s, 65.6, -0.3, 2.6, 1.0, 1.0, D, -24 * s) for s in (-1, 1)]
        for s in (-1, 1): R.curve(b, (4.6 * s, 73, F + 2.4), aim(0.7 * s, 0.9, -0.5), 6, 3.4, 3.4, 0.8, (14, 0, 10 * s), "horn")
def gauntlet(R, bs, at, s, claw=True, big=1.0):
    """One of the four that come loose: three pieces of an arm, with air between them. bs: its three bones."""
    X, y, z = at; a, f, h = bs; L = 13.0 * big; q = lambda b, c, m, k, **o: blob(R, b, c, tuple(v * big for v in m), k, **o)
    q(a, (X + 1.0 * s, y + 1, z), (9.4, 5, 9.6), "hullL", rot=(0, 0, -14 * s)); R.cube(a, (X + s - 4.4, y - 2.2, z - 4.6), (8.8, 0.9, 9.2), "ochre", rot=(0, 0, -14 * s), pivot=(X + s, y + 1, z)); q(a, (X, y - 6.4, z), (5.6, 8.4, 6.0), "hullD")
    y -= L; q(f, (X, y - 5.8, z), (6.6, 9.6, 7.2), "hull"); round_(R, f, (X, y - 1.4, z), 3.9 * big, 1.3, "ochre"); round_(R, f, (X, y - 10.0, z), 3.6 * big, 1.1, "ochreD"); BB.spire(R, f, (X, y - 1, z + 3), (0.1 * s, 0.8, 0.8), 7, 2.8, "hullL", 2, twin=False)
    y -= L; q(h, (X, y - 2.6, z), (5.4, 4.6, 6.0), "hullD")
    if claw: [R.curve(h, (X + 1.4 * s, y - 4.6, z + 2.1 * i), aim(0.10 * s, -1, -0.16), 3, 2.7, 1.8, 0.6, (12, 0, 0), "hullL") for i in (-1, 0, 1)]; R.curve(h, (X - 2.0 * s, y - 3.0, z - 2.4), aim(-0.2 * s, -0.9, -0.5), 3, 2.2, 1.7, 0.6, (0, 0, -8 * s), "hullL")
def king():
    R = Rig("chaos", 1024, PAL, 2); B = CH; B.bones(R); ch = []; H = "head"
    # nobody inside: every plate stands off the next, and what is between is dark
    blob(R, "hips", (0, 27.4, 0), (11, 7, 8.4), "void"); blob(R, "spine", (0, 35, 0), (9.6, 13, 7.4), "void"); blob(R, "chest", (0, 47, 0), (17, 17, 9.6), "void")
    [round_(R, "spine", (0, 31.4 + 3.6 * q, 0), 7.2 - 0.3 * q, 2.3, ("hull", "hullD")[q % 2]) for q in range(3)]; round_(R, "hips", (0, 29.6, 0), 8.0, 2.2, "ochre"); R.cube("hips", (-3.2, 27.2, -9.2), (6.4, 6.2, 1.6), "ochreD"); R.cube("hips", (-1.7, 28.7, -9.9), (3.4, 3.4, 1.0), "mIre", rot=(0, 0, 45), pivot=(0, 30.4, -9.4))
    for s in (-1, 1):                                                                                  # (the breast of it is two doors, not quite shut)
        R.cube("chest", (min(1.1 * s, 11.6 * s), 42.6, -8.2), (10.5, 12.6, 4.2), "hull", rot=(0, 9 * s, 0), pivot=(1.1 * s, 48, -6)); R.cube("chest", (min(1.7 * s, 10.4 * s), 44.2, -9.2), (8.7, 9.2, 1.6), "hullL", rot=(0, 9 * s, 0), pivot=(1.1 * s, 48, -6)); R.cube("chest", (min(1.1 * s, 2.5 * s), 41.8, -9.2), (1.4, 14.2, 5.0), "ochre"); [R.cube("chest", (6 * s - 3.2, 44.6 + 3.2 * q, -10.1), (6.4, 0.9, 0.9), "ochre", rot=(0, 9 * s, (-16 + 16 * q) * s), pivot=(6 * s, 45 + 3.2 * q, -9)) for q in range(3)]; R.cube("chest", (min(1.6 * s, 10.6 * s), 38.4, -7.2), (9, 3.6, 3.4), "hullD", rot=(0, 9 * s, 0), pivot=(1.1 * s, 40, -6)); R.cube("chest", (min(8.4 * s, 11.6 * s), 40, -5), (3.2, 14, 10), "hullD"); blob(R, "chest", (6 * s, 47.6, 5.8), (10, 13, 3.6), "hull"); R.cube("chest", (6 * s - 4, 49.6, 7.2), (8, 1.0, 1.0), "ochre", rot=(0, 0, 12 * s), pivot=(6 * s, 50, 7.4))
        R.cube("chest", (min(3.0 * s, 9.0 * s), 55.4, -6.6), (6.0, 5.6, 13), "hullL", rot=(0, 0, -20 * s), pivot=(4 * s, 56, 0)); R.cube("chest", (min(7.6 * s, 8.8 * s), 56.6, -6.9), (1.2, 5.8, 13.6), "ochre", rot=(0, 0, -20 * s), pivot=(4 * s, 56, 0))
        for q in range(3): R.cube("hips", (8.4 * s - 4.2, 23.4 - 4.0 * q, -5.6 + 0.4 * q), (8.4 - 0.4 * q, 5.0, 11 - 0.8 * q), ("hullL", "hull", "hullD")[q], rot=(0, 0, (12 + 5 * q) * s), pivot=(7 * s, 28, 0)); R.cube("hips", (8.4 * s - 4.4, 23.0 - 4.0 * q, -5.9 + 0.4 * q), (8.8 - 0.4 * q, 0.9, 11.6 - 0.8 * q), "ochre", rot=(0, 0, (12 + 5 * q) * s), pivot=(7 * s, 28, 0))
    for i, x in enumerate((-9, -4.5, 0, 4.5, 9)): n = 6; ch.append([f"cape{i}_{j}" for j in range(n)]); R.tail(ch[-1], "chest", (x, 56, 8.2), (0.03 * x, -1, 0.14), (8.0, 8.0, 7.8, 7.4, 6.6 - (i % 2), 5.4 - 1.8 * (i % 2)), (6.2, 4.6), (1.5, 0.7), ("cord", "shroudD")[i % 2])
    ch.append([f"tab_{j}" for j in range(4)]); R.tail(ch[-1], "hips", (0, 27, -8), (0, -1, -0.06), (5.4, 5.2, 4.8, 4.0), (8, 5.6), (1.2, 0.7), "cord"); R.cube("tab_1", (-1.6, 17.6, -10), (3.2, 3.2, 0.7), "ochre", rot=(0, 0, 45), pivot=(0, 19.2, -9.6))
    # three faces about nothing at all, and over them what was a crown
    blob(R, "neck", (0, 60, -2.4), (7, 5, 7), "void"); blob(R, H, (0, 67, -3), (9.6, 13, 9.6), "void"); R.bone("mask", H, (0, 66.4, -3)); [mask(R, i) for i in range(3)]; round_(R, H, (0, 76.2, -3), 8.4, 3.0, "ochre", "y", 3); round_(R, H, (0, 74.6, -3), 8.0, 1.2, "ochreD", "y", 3); round_(R, H, (0, 58.8, -3), 6.2, 2.4, "hullL")
    for i in range(9):
        t = 2 * math.pi * i / 9; h = (15, 6, 11, 4, 13, 8, 3, 12, 7)[i]; R.curve(H, (7.8 * math.sin(t), 77, -3 - 7.8 * math.cos(t)), aim(0.22 * math.sin(t), 1, -0.22 * math.cos(t)), 3, h / 2.7, 3.4, 1.4 if h > 7 else 2.6, (0, 0, (6, -8)[i % 2]), ("ochre", "ochreD", "hullL")[i % 3])
    [R.cube(H, (-0.9 + 3 * i, 75.0, -12.2), (1.8, 1.8, 1.4), ("mIre", "mSad", "mJoy")[i + 1], rot=(0, 0, 45), pivot=(3 * i, 75.9, -11.6)) for i in (-1, 0, 1)]
    for sd, s in (("r", -1), ("l", 1)):
        X, x = B.sx * s, B.lx * s; y = B.sy; a = f"clav_{sd}"; blob(R, f"arm_{sd}", (X, y - 7, 0), (6.0, 12, 6.4), "void")
        for q in range(4): b = f"arm_{sd}" if q else a; blob(R, b, (X + s * (2.0 - 0.4 * q), y + 3.2 - 3.8 * q, 0), (13.4 - 1.5 * q, 4.6, 14 - 1.5 * q), ("hullL", "hull", "hullD", "hull")[q], rot=(0, 0, -18 * s)); R.cube(b, (X + s * (2.0 - 0.4 * q) - 6.4 + 0.75 * q, y + 0.6 - 3.8 * q, -6.9 + 0.75 * q), (12.8 - 1.5 * q, 1.0, 13.8 - 1.5 * q), "ochre", rot=(0, 0, -18 * s), pivot=(X + s * 2, y + 3.2 - 3.8 * q, 0))
        [BB.spire(R, a, (X + s * 3 + 3.2 * k * s, y + 5.0 - 1.2 * k, 1.5 * k), (0.5 * s, 1, 0.15 * k), 12 - 2.4 * k, 3.6, "hullL", 3, twin=False) for k in (0, 1)]; R.curve(a, (X + s * 6.4, y + 2, -4), aim(0.8 * s, 0.7, -0.3), 5, 3.4, 3.2, 0.8, (0, 0, 12 * s), "ochre")
        y -= B.ua; blob(R, f"fore_{sd}", (X, y - 6, 0), (7.8, 10.6, 8.4), "hull"); round_(R, f"fore_{sd}", (X, y - 1.2, 0), 4.8, 1.7, "ochre"); round_(R, f"fore_{sd}", (X, y - 10.8, 0), 4.5, 1.4, "ochreD"); [BB.spire(R, f"fore_{sd}", (X + 0.4 * s, y - 1 - 3.6 * k, 3.4), (0.1 * s, 0.8, 0.8), 8 - 2 * k, 3.4, "hullL", 2, twin=False) for k in (0, 1)]; R.cube(f"fore_{sd}", (X + s * 3.6 - 0.6, y - 9, -2.2), (1.2, 6.4, 4.4), "hullL"); blob(R, f"hand_{sd}", (X, y - B.fa - 1.8, 0), (5.8, 4.8, 6.8), "hullD"); B.fingers(R, sd, "hullL", 2.4, 2.9, "ochre")
        blob(R, f"thigh_{sd}", (x, B.hh - 6.2, 0), (5.6, 13, 6.2), "void"); R.cube(f"thigh_{sd}", (x - 3.9, B.hh - 11.6, -5.4), (7.8, 8.6, 4.0), "hull"); R.cube(f"thigh_{sd}", (x - 3.4, B.hh - 11.4, 1.4), (6.8, 8.4, 3.4), "hullD"); y = B.hh - B.a; f = f"shin_{sd}"; blob(R, f, (x, y - 5.6, 0), (7.6, 10.6, 8.4), "hull"); blob(R, f, (x, y + 0.4, -3.0), (6.6, 6.0, 5.4), "hullL"); R.cube(f, (x - 1.6, y - 1.2, -6.4), (3.2, 3.2, 1.0), "ochre", rot=(0, 0, 45), pivot=(x, y + 0.4, -6)); BB.spire(R, f, (x, y + 2.4, -4.6), (0, 0.9, -0.5), 7, 3.2, "hullL", 2, twin=False); [round_(R, f, (x, y - 4 - 4.6 * q, 0), 4.7 - 0.2 * q, 1.1, "ochre") for q in (0, 1)]
        for q in range(4): R.curve(f, (x + 4.0 * (q % 2 * 2 - 1), 0.6, -2.6 + 1.8 * q), aim(-0.2 * (q % 2 * 2 - 1), 1, 0.2 * (q - 1.5)), 3, 3.0, 1.6, 0.8, (0, 0, 8 * (q % 2 * 2 - 1)), "root")      # (he sat on it so long that it took him for ground)
        f = f"foot_{sd}"; R.cube(f, (x - 3.6, 0, -8), (7.2, 3.8, 12.4), "hullD"); [R.cube(f, (x - 3.3 + 0.5 * q, 0, -8 - 2.2 * (q + 1)), (6.6 - q, 3.2 - 0.9 * q, 2.6), ("hull", "hullL")[q % 2]) for q in range(3)]
    # one sword out of three: a broad one, a crooked one and the half of another, and none of them his
    X = -B.sx; y = B.sy - B.ua - B.fa - B.hand - 0.4; b = R.bone("blade", "hand_r", (X, y, 0)); round_(R, b, (X, y, 2.4), 1.2, 16, "cord", "z"); round_(R, b, (X, y, 11), 2.4, 3, "ochre", "z"); blob(R, b, (X, y, -6), (4, 6, 4), "ochre"); [R.curve(b, (X, y + 2 * s, -6), aim(0, s, -0.4 * s), 4, 3.4, 3.0, 1.0, (-14 * s, 0, 0), "ochreD") for s in (-1, 1)]
    R.cube(b, (X - 1.1, y - 3.6, -34), (2.2, 7.2, 28), "hullL"); R.cube(b, (X - 0.6, y - 4.6, -33), (1.2, 9.2, 26), "blade"); [R.cube(b, (X - 1.2, y - 3.2 + 1.2 * q, -34 - 3.4 * (q + 1)), (2.4, 6.4 - 1.2 * q, 3.8), "blade") for q in range(4)]; R.curve(b, (X + 0.4, y - 4.6, -12), aim(0.05, -0.5, -1), 6, 4.2, 3.4, 1.0, (7, 0, 0), "tombL", 1.6, 0.8); R.curve(b, (X - 0.4, y + 4.4, -10), aim(0, 0.6, -1), 3, 4.4, 4.0, 3.2, (-4, 0, 0), "bronze" if "bronze" in PAL else "ochreD", 1.6, 1.2); [R.cube(b, (X - 1.6, y - 1.0, -13 - 6.4 * q), (3.2, 2.0, 1.6), "ochre") for q in range(3)]
    # 60%: four more, that were in there all the while
    for i, (nm, X0, y0, z0, s) in enumerate((("ur", -20, 66, 7, -1), ("ul", 20, 66, 7, 1), ("dr", -18, 44, 6, -1), ("dl", 18, 44, 6, 1))):
        bs = [f"p2_a{nm}", f"p2_f{nm}", f"p2_h{nm}"]; R.bone(bs[0], "chest", (X0, y0, z0)); R.bone(bs[1], bs[0], (X0, y0 - 13, z0)); R.bone(bs[2], bs[1], (X0, y0 - 26, z0)); gauntlet(R, bs, (X0, y0, z0), s, nm not in ("ur", "ul")); yh = y0 - 30.2; b = bs[2]
        if nm == "ur": round_(R, b, (X0, yh, z0 - 6), 1.2, 44, "bark", "z"); [R.curve(b, (X0, yh, z0 - 27 + 4 * k), aim((-1) ** k * 0.9, 0.5, -0.7), 2, 3.2, 1.6, 0.6, (0, 0, 0), "root") for k in range(3)]; [R.cube(b, (X0 - 3.0 + 0.7 * k, yh - 3.0 + 0.7 * k, z0 - 31 - 3.6 * k), (6 - 1.4 * k, 6 - 1.4 * k, 4), ("pine", "pineL")[k % 2]) for k in range(4)]
        if nm == "ul": round_(R, b, (X0, yh, z0 - 4), 1.3, 34, "oakD", "z"); blob(R, b, (X0, yh, z0 - 20), (5, 6, 7), "wall"); [R.cube(b, (X0 - 1.3, yh - 7 - 2.6 * k, z0 - 24.5 - 0.9 * k), (2.6, 5.4, 9 + 1.8 * k), ("hullL", "tombD", "blade")[k]) for k in range(3)]; R.cube(b, (X0 - 2.2, yh + 2.6, z0 - 22.4), (4.4, 5, 4.8), "wall"); R.cube(b, (X0 - 1.4, yh + 7.4, z0 - 21.4), (2.8, 3, 2.8), "roof")
    # 30%: and the country he took to be his
    for i, (at, k, sc, tilt) in enumerate((((17, 71, 13), "tower", 1.05, (-14, 12, -22)), ((-18, 69, 13), "peak", 1.15, (-14, -10, 24)), ((3, 76, 17), "wood", 1.0, (-20, 0, -4)), ((-9, 52, 19), "house", 0.85, (-34, -14, 16)), ((12, 48, 19), "wood", 0.7, (-40, 20, -16)))): b = R.bone(f"p3_s{i}", "chest", at); scene(R, b, at, k, sc, tilt)
    return R, ch
def six(c, u, d):
    """The four that are loose do what the two do, after them. u, d: how long after."""
    for nm, sd, lag, da, df in (("ur", "r", u, (-16, 0, -14), -4), ("ul", "l", u, (-16, 0, 14), -4), ("dr", "r", d, (14, 0, -6), 6), ("dl", "l", d, (14, 0, 6), 6)):
        w = np.clip(c.T - lag, 0, None) if not c.loop else (c.T - lag) % c.L; f = lambda k: np.stack([np.interp(w, c.T, c.C[k][:, j]) for j in range(3)], 1); a = f(f"arm_{sd}") * [0.9, 0.8, 0.8]; c.C[f"p2_a{nm}"] = a + A(*da); c.C[f"p2_f{nm}"] = f(f"fore_{sd}") * 0.8 + A(df, 0, 0); c.C[f"p2_h{nm}"] = f(f"hand_{sd}"); p = 2 * np.pi * c.T / (c.L if c.loop else 3.2) * (1 if c.L > 1.6 or not c.loop else 1) + "udrl".index(nm[0]) * 2 + (sd == "l"); c.C[f"p2_a{nm}.p"] = np.stack([0 * p, 1.1 * np.sin(p), 0.7 * np.cos(p)], 1)
    return c

ALL = {"fallen_knight": (knight, KN, (1.9, 4.6), 1.22), "db_chaos_throne": (king, CH, (2.8, 6.4), 1.36)}
HIDE = ()
P2ONLY = {"db_chaos_throne": ("cut3", "spin", "six", "smash", "ram", "roar"), "fallen_knight": ("cut3", "cross", "cast", "spin", "roar")}
def held(key, n): return {"db_chaos_throne": {"r": (["blade"], -5), "l": ([], 0)}, "fallen_knight": {"r": (["p1_sword"], -4) if n not in ("vow", "counter") else ([], 0), "l": (["p2_blade_l"], -4) if n not in ("vow", "over") else ([], 0)}}[key]
from oathmoves import MOVES, HOLD, WU                                                  # noqa: E402
def plant(c, R, t0, t1, out):
    """The sword stands on its point in front of him, whatever the fist about it does."""
    from coil3d import euler
    keep = {}; q = "p1_sword"; full = R.bones
    while q: keep[q] = full[q]; q = full[q]["parent"]
    e = np.zeros((len(c.T), 3)); near = None
    for i, u in enumerate(c.T):
        w = min(1, max(0, (u - t0 + 0.2) / 0.2)) * min(1, max(0, (out - u) / (out - t1))); R.bones = keep; M = R.fk({k: v for k, v in c.pose(u).items() if k != "p1_sword"})["p1_sword"][:3, :3]; R.bones = full; D = A(1, 0, 0, 0, 0, 1, 0, -1, 0).reshape(3, 3); near = euler(M.T @ D, near); e[i] = A(*near) * w
    c.C["p1_sword"] = e; return c
def clips(key, chains, R, only=None):
    B = ALL[key][1]; C = {n: B.done(f(B), R, chains, held(key, n), n in ("death",)) for n, f in MOVES[key].items() if only is None or n in only}
    if "vow" in C: plant(C["vow"], R, 0.5, 3.2, 3.5)
    if key == "db_chaos_throne":
        for n, c in C.items():
            if n not in ("changed", "death"): six(c, *((0.6, 1.2) if n == "six" else (0.10, 0.20)))
        if "enrage" in C:                                                                                # (out of the middle of him)
            c = C["enrage"]; k = np.clip((c.T - 1.45) / 0.45, 0, 1); k = 1 - (1 - k) ** 3
            for nm, X, y in (("ur", -20, 66), ("ul", 20, 66), ("dr", -18, 44), ("dl", 18, 44)): c.C[f"p2_a{nm}.p"] = c.C[f"p2_a{nm}.p"] + (1 - k)[:, None] * A(-X * 0.8, 46 - y * 0.8, 0)
    if "counter" in C: plant(C["counter"], R, 0.0, 0.02, 0.16)
    return C
def faces(rp, bp, key):
    """rpg:face is the one he has on, rpg:gone the ones that are broken (1, 2, 4). The head of him turns to it by itself."""
    import json
    def edit(f, *p):
        q = os.path.join(*p); d = json.load(open(q, encoding="utf-8")); f(d); json.dump(d, open(q, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    def ent(d): e = d["minecraft:client_entity"]["description"]; s = e["scripts"]; q = "query.property('rpg:face') * 120"; s["initialize"] += [f"variable.look = {q};"]; s["pre_animation"] += [f"variable.look = variable.look + ({q} - variable.look) * math.min(1, query.delta_time * 9);"]; e["animations"]["look"] = f"animation.rpg.{key}.look"; s["animate"].insert(1, "look")
    edit(ent, rp, "entity", key + ".entity.json"); edit(lambda d: d["animations"].update({f"animation.rpg.{key}.look": {"loop": True, "bones": {"mask": {"rotation": [0, "variable.look", 0]}}}}), rp, "animations", key + ".animation.json")
    gone = lambda i: f"math.mod(math.floor(query.property('rpg:gone') / {2 ** i}), 2) < 0.5"; edit(lambda d: d["render_controllers"][f"controller.render.rpg.{key}"]["part_visibility"].extend({f"fa{i}_*": gone(i)} for i in range(3)), rp, "render_controllers", key + ".render_controllers.json")
    edit(lambda d: d["minecraft:entity"]["description"]["properties"].update({"rpg:face": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True}, "rpg:gone": {"type": "int", "range": [0, 7], "default": 0, "client_sync": True}}), bp, "entities", key + ".json")
def write(rp, bp):
    o = {}
    for key, (make, B, box, sc) in ALL.items():
        R, ch = make(); C = clips(key, ch, R); form = C.pop("changed"); o[key] = BB.write(rp, bp, key, R, C, HOLD, box, forms=form, scale=sc, third=1.0 if key == "db_chaos_throne" else None)
        if key == "db_chaos_throne": faces(rp, bp, key)
    return o
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for key in sys.argv[2:] or ALL:
        make, B, box, sc = ALL[key]; R, ch = make(); png = f"{out}/{key}.png"; g = R.build("geometry.x", png, (15, 11))["minecraft:geometry"][0]; im = Image.open(png); print(key, len(R.bones), "bones", R.count, "cubes", round(R.used, 2)); c = B.done(B.seq(1.0, (0, {})), R, ch, held(key, "idle"))
        if key == "db_chaos_throne": six(c, 0.1, 0.2)
        def pic(p2, yaw, pitch=6, z=1.0, cy=None, turn=0): p = c.pose(0); pos = p.pop("pos", {}); p["mask"] = (0, turn, 0); P, U, L = G.quads(g, p, pos, [b for b in R.bones if b.startswith((("p2_", "p3_"), ("p1_", "p3_"), ("p1_",))[p2])]); h = {"fallen_knight": 38, "db_chaos_throne": 50}[key]; return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(520, 560), scale=z * 270 / h * (0.8 if p2 == 2 else 1), centre=(0, cy or h * 0.98, 0), ss=1)
        G.cells([pic(0, 28), pic(0, 0), pic(0, 205, 12), pic(1, 28), pic(1, 330, 6), pic(1, 12, 4, 2.4, B.hy + 4)] + ([pic(2, 28), pic(2, 200, 10)] + [pic(0, 14, 4, 2.6, 66, 120 * i) for i in range(3)] if key == "db_chaos_throne" else []), 4).save(f"{out}/{key}_view.png")
