"""관통: long and straight (docs/arcania/boss_redesign.md). The first three.

  db_lake          안개 호수의 갓파 대왕   a king of the water, whose strength is in the dish on his head, and whose manners are older than his temper.     To do: he bows. Bow (crouch). His own bow empties the dish
  db_x_desert_13   테라코타 거신 병사     a general of fired clay, hollow, and there are soldiers in him. He raises them in ranks.     To do: stand so that a rank is between you and his charge
  elf_queen        엘프 여왕            the bow is a branch of her own arm. The third arrow she draws to the ear.     To do: strike her while the string is back

    python3 tools/pierce.py out_dir [key]"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB, oath as OA
from bosskit import A, Rig
from bigbody import Body, blob, round_
from flurry import aim
PAL = {**OA.PAL, "kap": ((92, 122, 84), "skin"), "kapD": ((58, 84, 66), "skin"), "kapL": ((190, 188, 136), "skin"), "beak": ((196, 150, 74), "horn2"), "shell": ((94, 78, 54), "rock"), "shellD": ((62, 54, 44), "rock"), "lotus": ((78, 118, 70), "turf2"), "lotusL": ((122, 152, 88), "turf2"), "dish": ((206, 204, 190), "tomb"), "wat": ((58, 104, 140), "tomb"), "watD": ((36, 66, 104), "tomb"), "watL": ((132, 176, 190), "tomb"), "foam": ((232, 232, 218), "tomb"),
       "glowc": ((244, 150, 62), "tomb"), "glowh": ((255, 226, 150), "tomb"), "clay": ((186, 108, 68), "tomb"), "clayD": ((138, 74, 50), "tomb"), "clayL": ((212, 146, 100), "tomb"), "pigB": ((84, 112, 122), "tomb"), "pigG": ((112, 124, 88), "tomb"), "pigR": ((142, 52, 42), "tomb"), "core": ((92, 44, 34), "tomb"),
       "elf": ((214, 190, 164), "skin"), "wood": ((112, 86, 62), "bark"), "woodD": ((76, 58, 46), "bark"), "leaf": ((86, 118, 62), "pine2"), "leafL": ((134, 156, 80), "pine2"), "leafA": ((188, 132, 60), "pine2"), "gown": ((74, 98, 72), "silk"), "gownL": ((172, 178, 140), "silk"), "hairE": ((206, 184, 128), "hair"), "grey": ((142, 136, 130), "bark"), "greyD": ((98, 94, 94), "bark"), "rime": ((222, 230, 234), "tomb")}
PAL = {k: (v[0], {"horn2": PAL["horn"][1], "turf2": "hide", "pine2": PAL["pine"][1]}.get(v[1], v[1])) for k, v in PAL.items()}
def shaft(R, b, X, y, z0, z1, kind="oakD", w=1.1): round_(R, b, (X, y, (z0 + z1) / 2), w, abs(z1 - z0), kind, "z")

# ================================================================ 갓파 대왕
KA = Body(hh=16.5, lx=6.6, a=8.4, b=7.8, sy=37, sx=12.0, ua=10.4, fa=10.2, hand=3.8, cy=28, ny=38.6, nz=-3.4, hy=41.0, hz=-5.4, jy=42.6, jz=-8.0)
KA.st = dict(by=(0, 14, 0), bp=(0, -1.6, 0.4), hp=(0, 0, 0), sp=(10, -4, 0), ch=(6, -4, 0), nk=(-8, -4, 0), hd=(-8, -2, 0), jw=(2, 0, 0), ar=((-34, -16, 0), 44, (62, 0), 1.0), al=((-62, -14, 0), 74, (10, 0), 1.0), fr=(-5, 0, 0), fl=(6, 0, 0))
def kappa():
    R = Rig("kappaking", 1024, PAL, 2); B = KA; B.bones(R); ch = []; H = "head"; r = np.random.default_rng(3)
    blob(R, "hips", (0, 17.4, 0), (15, 9, 12), "kapD"); blob(R, "spine", (0, 23.6, -1.0), (17, 13, 12), "kap"); blob(R, "chest", (0, 32, -0.4), (20, 12.6, 12), "kap"); [R.cube("spine", (-6.4 + 0.5 * q, 17.6 + 3.4 * q, -8.2 - 0.2 * q), (12.8 - q, 3.2, 3.4), "kapL") for q in range(3)]; [R.cube("chest", (-6.0 + 0.6 * q, 27.8 + 3.3 * q, -8.0 + 0.4 * q), (12 - 1.2 * q, 3.1, 3.2), "kapL") for q in range(3)]
    # the shell: thirteen plates, and what has grown on it
    blob(R, "chest", (0, 30, 8.4), (23, 23, 6.6), "shellD"); blob(R, "chest", (0, 30, 11.4), (18, 18, 5), "shell")
    for x, y, w, h in ((0, 38.0, 7.4, 5.4), (0, 31.4, 8.4, 6.6), (0, 24.4, 7.4, 6.0), (-7.6, 35.0, 5.6, 7), (7.6, 35.0, 5.6, 7), (-7.6, 27.0, 5.6, 7), (7.6, 27.0, 5.6, 7)): R.cube("chest", (x - w / 2, y - h / 2, 12.6 - 0.14 * abs(x)), (w, h, 2.8), "shell"); R.cube("chest", (x - w * 0.3, y - h * 0.3, 14.8 - 0.14 * abs(x)), (w * 0.6, h * 0.6, 1.4), "shellD")
    for i in range(14): t = 2 * math.pi * i / 14; x, y = 11.4 * math.sin(t), 30 + 11.4 * math.cos(t); R.cube("chest", (x - 2.4, y - 1.6, 6.2), (4.8, 3.2, 6.0), ("shell", "shellD")[i % 2], rot=(0, 0, -math.degrees(t)), pivot=(x, y, 8))
    [R.cube("chest", (x - w / 2, y, 11 + z), (w, 1.4, 4), "moss") for x, y, z, w in ((-4, 41, -2, 7), (5, 40, -1, 5), (-9, 38, -2, 4), (2, 34.4, 3, 4))]
    for i, x in enumerate((-9.5, -5, 0, 5, 9.5)): ch.append([f"weed{i}_{j}" for j in range(4)]); R.tail(ch[-1], "chest", (x, 19.6, 8.4), (0.05 * x, -1, 0.1), (4.4, 4.0, 3.6, 3.0 + i % 2), (3.4, 1.8), (1.0, 0.6), ("lotus", "kapD")[i % 2])
    round_(R, "hips", (0, 20.4, 0), 8.6, 2.6, "rope"); R.cube("hips", (-2.6, 18.6, -10), (5.2, 4.4, 2), "rope"); ch.append([f"apr_{j}" for j in range(3)]); R.tail(ch[-1], "hips", (0, 19, -9), (0, -1, -0.05), (4.2, 4.0, 3.6), (9, 7), (1.1, 0.7), "gown"); R.cube("apr_0", (-2.2, 15.6, -10.2), (4.4, 2.4, 0.6), "beak")
    # broad, beaked, whiskered; and the dish, with a lake in it
    blob(R, "neck", (0, 39.4, -4), (10, 6, 9), "kap"); blob(R, H, (0, 45.6, -7), (15, 11, 13), "kap"); blob(R, H, (0, 43.0, -10.6), (13, 6, 8), "kap"); [blob(R, H, (5.6 * s, 42.8, -10.4), (5, 5, 6), "kapL") for s in (-1, 1)]
    R.cube(H, (-4.6, 42.4, -17.4), (9.2, 3.0, 6), "beak"); R.cube(H, (-3.4, 42.0, -19.4), (6.8, 2.6, 3), "beak"); R.cube(H, (-1.8, 41.0, -20.4), (3.6, 2.8, 2), "beak"); [R.cube(H, (1.6 * s - 0.5, 44.8, -17.8), (1.0, 0.8, 1.6), "dark") for s in (-1, 1)]; R.cube("jaw", (-3.8, 39.8, -17.4), (7.6, 2.4, 9), "beak"); R.cube("jaw", (-3.0, 41.6, -16), (6, 0.8, 7), "dark"); blob(R, "jaw", (0, 39.6, -11), (11, 4, 6), "kapL")
    for s in (-1, 1): R.cube(H, (4.8 * s - 1.9, 46.4, -14.4), (3.8, 3.2, 2.4), "dark", rot=(0, 0, 12 * s), pivot=(4.8 * s, 48, -13)); R.cube(H, (4.6 * s - 1.1, 47.0, -14.9), (2.2, 1.8, 1.2), "eyeo", rot=(0, 0, 12 * s), pivot=(4.8 * s, 48, -13)); blob(R, H, (4.9 * s, 50.0, -12.6), (6, 2.6, 5), "kapD", rot=(10, 0, 16 * s)); R.curve(H, (6.8 * s, 44, -11), aim(1.0 * s, 0.15, 0.4), 3, 3.4, 4.6, 1.0, (0, 0, 14 * s), "kapD", 1.0, 0.5)
    for i in range(16):
        t = 2 * math.pi * (i + 0.5) / 16; x, z = 7.0 * math.sin(t), -7 - 6.4 * math.cos(t); front = math.cos(t) > 0.55; ch.append([f"hair{i}_{j}" for j in range(2 if front else 4)]); R.tail(ch[-1], H, (x, 51.0, z), (0.7 * math.sin(t), -1, -0.7 * math.cos(t)), (3.0, 2.4) if front else (4.2, 4.0, 3.6, 3.0), (3.2, 1.8), (1.4, 0.7), ("hairB", "kapD")[i % 3 == 0])
    round_(R, H, (0, 52.2, -7), 6.8, 1.8, "dish", "y", 3); P1 = R.bone("p1_dish", H, (0, 52, -7))
    for i in range(10): t = 2 * math.pi * i / 10; x, z = 7.6 * math.sin(t), -7 - 7.6 * math.cos(t); R.cube(P1, (x - 2.7, 52.6, z - 0.9), (5.4, 3.0, 1.8), "dish", rot=(0, -math.degrees(t), 0), pivot=(x, 53, z))
    W = R.bone("p1_water", P1, (0, 54, -7)); round_(R, W, (0, 54.2, -7), 7.0, 1.6, "wat", "y", 3); round_(R, W, (0, 55.0, -7), 4.8, 0.7, "watL", "y", 3); R.cube(W, (-1.6, 55.2, -9), (3.2, 1.0, 2.6), "leafL"); R.cube(W, (-0.9, 56, -8.6), (1.8, 1.8, 1.8), "foam")
    P2 = R.bone("p2_dish", H, (0, 52, -7))
    for i in (0, 1, 3, 6, 8): t = 2 * math.pi * i / 10; x, z = 7.6 * math.sin(t), -7 - 7.6 * math.cos(t); R.cube(P2, (x - 2.4, 52.4, z - 0.9), (4.8, 1.4 + 1.6 * (i % 2), 1.8), "dish", rot=(0, -math.degrees(t), 14 * (-1) ** i), pivot=(x, 53, z))
    # what was in it, and will not leave him: water, standing on him in plates
    def plate(b, c, s, r=0, k="wat"): R.cube(b, (c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2), s, k, rot=(0, 0, r), pivot=c); R.cube(b, (c[0] - s[0] * 0.42, c[1] + s[1] * 0.34, c[2] - s[2] * 0.56), (s[0] * 0.84, s[1] * 0.26, s[2] * 1.12), "foam", rot=(0, 0, r), pivot=c)
    C2 = R.bone("p2_wchest", "chest", (0, 30, 0)); S2 = R.bone("p2_whip", "hips", (0, 18, 0)); [plate(C2, (5.4 * s, 34, -9.6), (9, 7, 2.6), -10 * s) for s in (-1, 1)]; [plate(C2, (4.8 * s, 27.6, -10.2), (8, 6, 2.4), 8 * s, "watD") for s in (-1, 1)]; [plate(S2, (8.6 * s, 14.6, 0), (4, 9, 11), 14 * s, "watD") for s in (-1, 1)]; W2 = R.bone("p2_wcrown", H, (0, 54, -7))
    for i in range(9): t = 2 * math.pi * i / 9; h = (12, 7, 9, 5, 10, 6, 11, 5, 8)[i]; R.curve(W2, (5.6 * math.sin(t), 53, -7 - 5.6 * math.cos(t)), aim(0.36 * math.sin(t), 1, -0.36 * math.cos(t) + 0.35), 3, h / 2.6, 4.2, 2.2, (12, 0, 0), ("wat", "watD", "watL")[i % 3]); q = A(5.6 * math.sin(t) * 1.7, 53 + h * 0.84, -7 - 5.6 * math.cos(t) * 1.7 + h * 0.4); i % 2 or R.cube(W2, tuple(q - 1.4), (2.8, 2.8, 2.8), "foam", rot=(20, 30, 0), pivot=tuple(q))
    for sd, s in (("r", -1), ("l", 1)):
        X, x = B.sx * s, B.lx * s; y = B.sy; blob(R, f"arm_{sd}", (X, y - 4.6, 0), (7.4, 12, 7.8), "kap"); blob(R, f"clav_{sd}", (X * 0.95, y + 0.4, 0), (9, 6, 9), "kapD"); [R.cube(f"clav_{sd}", (X * 0.95 - 3 + 2.4 * q, y + 2.6, -3 + 2 * q), (2.6, 1.8, 2.8), "shell") for q in range(3)]; y -= B.ua; blob(R, f"fore_{sd}", (X, y - 4.4, 0), (6.6, 10.4, 7.2), "kap"); [R.curve(f"fore_{sd}", (X + 1.4 * s, y - 2 - 3 * q, 3), aim(0.4 * s, 0.3, 1), 2, 2.4, 3.4, 1.0, (10, 0, 0), "kapD", 1.0, 0.6) for q in range(3)]; round_(R, f"fore_{sd}", (X, y - 8.6, 0), 4.0, 1.8, "rope"); blob(R, f"hand_{sd}", (X, y - B.fa - 1.6, 0), (6, 4.4, 7), "kapD"); B.fingers(R, sd, "kapD", 2.4, 2.6, "beak")
        a2 = R.bone(f"p2_warm_{sd}", f"fore_{sd}", (X, y, 0)); round_(R, a2, (X, y - 3.4, 0), 5.2, 5.6, "wat"); round_(R, a2, (X, y - 0.6, 0), 5.6, 1.4, "foam"); BB.spire(R, a2, (X, y - 1, 3.4), (0.2 * s, 0.7, 0.8), 8, 3.4, "watL", 2, twin=False); s2 = R.bone(f"p2_wsh_{sd}", f"clav_{sd}", (X, B.sy, 0)); plate(s2, (X + 1.5 * s, B.sy + 3.6, 0), (13, 5, 13), -18 * s); plate(s2, (X + 3 * s, B.sy + 0.2, 0), (12, 4.4, 12), -26 * s, "watD")
        blob(R, f"thigh_{sd}", (x, B.hh - 4, 0), (9, 10, 10), "kap"); y = B.hh - B.a; blob(R, f"shin_{sd}", (x, y - 3.4, 0), (7, 8.6, 7.6), "kap"); R.curve(f"shin_{sd}", (x, y - 1, 3), aim(0.2 * s, 0.4, 1), 2, 2.6, 3.4, 1.0, (10, 0, 0), "kapD", 1.0, 0.6); f = f"foot_{sd}"; R.cube(f, (x - 3.4, 0, -5), (6.8, 2.8, 8.6), "kapD"); [R.cube(f, (x - 1.1 + 3.2 * q, 0, -10.4 + 1.0 * abs(q)), (2.2, 1.8, 6.4), "kapD", rot=(0, -14 * q, 0), pivot=(x + 3.2 * q, 1, -5)) for q in (-1, 0, 1)]; R.cube(f, (x - 4.4, 0.2, -9), (8.8, 0.8, 5.4), "kapL")
    # a three-pointed spear, and a leaf to keep the sun off the water
    X = -B.sx; y = B.sy - B.ua - B.fa - B.hand - 0.2; b = R.bone("spear", "hand_r", (X, y, 0)); shaft(R, b, X, y, 20, -26, "oakD", 1.2); [round_(R, b, (X, y, z), 1.6, 1.2, "rope", "z") for z in (-4, 4, -20)]; blob(R, b, (X, y, -27), (4, 4, 4), "brass"); R.curve(b, (X, y, -28), aim(0, 0, -1), 4, 4.4, 2.6, 0.8, (0, 0, 0), "steel")
    for s in (-1, 1): R.curve(b, (X, y, -27.6), aim(0, 0.95 * s, -0.5), 5, 3.2, 2.4, 0.8, (-13 * s, 0, 0), "steel"); R.cube(b, (X - 0.5, y + 4.6 * s - 1, -38), (1, 2, 3), "steel")
    X = B.sx; b = R.bone("leafb", "hand_l", (X, y, 0)); R.curve(b, (X, y, 6), aim(0, 0.05, -1), 8, 4.6, 1.8, 1.4, (2.4, 0, 0), "lotus"); L = R.bone("leaf", b, (X, y + 4.6, -30))                       # (the stalk goes up when the arm is out: the leaf sits on the end of it)
    for i in range(12):
        t = 2 * math.pi * i / 12; dx, dy = math.sin(t), math.cos(t); d = aim(dx, dy, 0.24 + 0.08 * (i % 2)); R.curve(L, (X + 0.5 * dx, y + 5 + 0.5 * dy, -31), d, 4, 4.0, 5.0, 7.4 if i % 5 else 4.6, (0, 0, 0), ("lotus", "lotusL")[i % 2], 1.2, 0.8)
    round_(R, L, (X, y + 5, -31.6), 2.4, 1.2, "lotusL", "z"); return R, ch

# ================================================================ 테라코타 거신 병사
TC = Body(hh=24.5, lx=6.2, a=11.8, b=11.0, sy=51, sx=14.0, ua=12.4, fa=11.6, hand=4.0, cy=38, ny=54.4, nz=-1.6, hy=56.4, hz=-2.4, jy=57.6, jz=-4.4)
TC.st = dict(by=(0, 16, 0), bp=(0, -1.6, 0.4), hp=(0, 0, 0), sp=(4, -6, 0), ch=(3, -6, 0), nk=(0, -4, 0), hd=(-3, -4, 0), jw=(0, 0, 0), ar=((-34, -18, 0), 50, (74, 0), 1.0), al=((-40, -12, 0), 62, (10, 0), 1.0), fr=(-6.5, 0, 0), fl=(7, 0, 0))
def soldier(R, b, x, y, z, s=1.0, k=0, rot=None, legs=True, spear=True):
    """One of his: as high as a child, and there are a great many."""
    piv = (x, y, z); q = lambda c, m, kind: R.cube(b, (x + (c[0] - m[0] / 2) * s, y + c[1] * s, z + (c[2] - m[2] / 2) * s), tuple(v * s for v in m), kind, **(dict(rot=rot, pivot=piv) if rot else {})); base = ("clay", "clayL", "clayD")[k % 3]
    if legs: [q((1.9 * u, 0, 0), (3.0, 6.4, 3.4), "clayD") for u in (-1, 1)]; q((0, 5.6, 0), (8.0, 3.0, 5.4), base)
    q((0, 8, 0), (7.4, 8, 4.8), base); [q((0, 8.6 + 2.2 * j, -2.5), (6.4, 1.1, 0.7), ("pigB", "pigR", "pigG")[k % 3]) for j in range(3)]; [q((4.9 * u, 9 if u < 0 else 11, -1.4 if u < 0 else 0), (2.6, 7, 2.8), base) for u in (-1, 1)]; q((0, 16, 0), (4.6, 5, 4.6), "clayL"); q((0, 20.4, 0.4), (5.0, 1.6, 5.0), "clayD"); q((0.8, 21.6, 1.0), (2.2, 2.6, 2.2), "clayD"); [q((1.2 * u, 18.2, -2.4), (0.9, 0.7, 0.5), "dark") for u in (-1, 1)]; q((0, 16.8, -2.4), (2.0, 0.5, 0.5), "clayD")
    if spear: q((-5.0, 9.6, -7), (0.9, 0.9, 22), "oakD"); q((-5.0, 9.2, -19.6), (1.6, 1.6, 4), "brass")
BITS = [(-25, 66, 6, 7, 6, ""), (24, 70, 8, 6, 7, ""), (-31, 42, 10, 8, 6, ""), (31, 36, 9, 7, 8, ""), (-20, 80, 9, 5, 5, ""), (18, 84, 4, 5, 4, ""), (0, 62, 19, 9, 8, ""), (-13, 48, 19, 6, 6, ""), (14, 40, 19, 6, 7, ""), (-27, 22, 8, 6, 5, ""), (28, 19, 6, 5, 5, ""), (0, 26, 20, 7, 6, "")]
def general():
    R = Rig("terracotta", 1024, PAL, 2); B = TC; B.bones(R); ch = []; H = "head"
    blob(R, "hips", (0, 25.6, 0), (12.4, 7.4, 9), "core"); blob(R, "spine", (0, 32.4, 0), (11.4, 12, 8), "core"); blob(R, "chest", (0, 44.4, 0), (18.4, 15.4, 10.4), "core"); round_(R, "spine", (0, 30, 0), 7.4, 2.4, "clayD"); round_(R, "hips", (0, 27.4, 0), 7.8, 2.2, "pigR"); R.cube("hips", (-2.6, 25.4, -9.2), (5.2, 4.8, 1.8), "clayL")
    M1 = R.bone("p1_mail", "chest", (0, 44, 0)); S1 = R.bone("p1_belly", "spine", (0, 32, 0)); C1 = M1; [R.bone(f"p1_m{row}{f}", M1, (0, 50.6 - 3.1 * row, z)) for row in range(5) for f, z in (("f", -6), ("b", 6))]         # (scale upon scale, and every scale laced; it was painted once)
    for row in range(5):
        n = 6; y = 50.6 - 3.1 * row
        for i in range(n):
            x = (i - (n - 1) / 2) * 3.3
            for z, q in ((-6.6, 1), (5.0, -1)): C1 = f"p1_m{row}" + ("f" if q > 0 else "b"); R.cube(C1, (x - 1.5, y - 3.0, z + 0.25 * row * -q), (3.0, 3.6, 1.6), ("clay", "clayL", "clay", "clayD")[(i * 3 + row * 5 + (q > 0)) % 4]); (i + row) % 2 or R.cube(C1, (x - 0.5, y - 1.0, z + 0.25 * row * -q - (0.4 if q > 0 else -1.2)), (1.0, 1.0, 0.8), "pigR")
    C1 = M1; [R.cube(C1, (9.2 * s - 1.2, 37, -5.6), (2.4, 14, 11), "clayD") for s in (-1, 1)]
    for row in range(3): [R.cube(S1, ((i - 2) * 2.9 - 1.35, 34.6 - 3.0 * row, -5.6), (2.7, 3.4, 1.6), ("clayL", "clay", "clayD")[(i + row) % 3]) for i in range(5)]
    blob(R, "chest", (0, 52.4, 0.6), (13.6, 4.6, 9.4), "pigB"); round_(R, "chest", (0, 54, -0.8), 5.4, 2.4, "pigR"); [R.cube("chest", (2.4 * s - 1, 45, -8.4), (2, 7, 1), "pigR", rot=(0, 0, 12 * s), pivot=(2.4 * s, 50, -8)) for s in (-1, 1)]; R.cube("chest", (-1.8, 49.0, -9.0), (3.6, 3.0, 1.6), "clayL")
    for i, x in enumerate((-7.4, -2.5, 2.5, 7.4)): ch.append([f"coat{i}_{j}" for j in range(3)]); R.tail(ch[-1], "hips", (x, 25.4, 4.4), (0.04 * x, -1, 0.08), (5.6, 5.4, 5.0), (5.6, 5.0), (1.6, 1.2), ("clayD", "clay")[i % 2])
    for i, x in enumerate((-5.4, 0, 5.4)): ch.append([f"skirt{i}_{j}" for j in range(3)]); R.tail(ch[-1], "hips", (x, 25.6, -5.4), (0.05 * x, -1, -0.08), (5.0, 4.8, 4.4), (5.8, 5.2), (1.6, 1.2), ("clay", "clayL")[i % 2]); [R.cube(f"skirt{i}_{j}", (x + 0.04 * x * 5 * j - 2.2, 22.4 - 4.9 * j, -7.2 - 0.4 * j), (4.4, 0.9, 0.7), "pigB") for j in range(3)]
    # the face is a portrait, the moustache has been mended, and the knot of hair leans to the right
    blob(R, "neck", (0, 55, -1.8), (6.4, 5, 6.4), "clayD"); blob(R, H, (0, 62, -2.6), (10.6, 11, 10.6), "clayL"); R.cube(H, (-4.8, 57.4, -8.2), (9.6, 5.4, 1.4), "clayL"); R.cube(H, (-0.9, 60, -9.4), (1.8, 4.0, 1.8), "clayL"); blob(R, H, (0, 66.8, -2.2), (11.6, 4.2, 11.6), "clayD"); [R.cube(H, (-5.2 + 2.6 * i, 65.8, -8.4), (1.0, 3.4, 0.9), "core") for i in range(5)]
    for s in (-1, 1): R.cube(H, (2.6 * s - 1.5, 62.4, -8.5), (3.0, 1.0, 0.8), "dark", rot=(0, 0, -8 * s), pivot=(2.6 * s, 63, -8)); R.cube(H, (2.7 * s - 1.7, 64.2, -8.8), (3.4, 0.9, 1.0), "core", rot=(0, 0, -14 * s), pivot=(2.7 * s, 64.6, -8)); R.curve(H, (0.8 * s, 59.4, -8.6), aim(1.0 * s, 0.05, -0.1), 3, 1.9, 1.3, 0.7, (0, 0, 16 * s), "core"); R.cube(H, (5.2 * s - 0.8, 59.6, -4.6), (1.6, 4.6, 3), "clay")
    R.cube(H, (-1.8, 58.0, -8.7), (3.6, 0.7, 0.8), "pigR"); R.cube("jaw", (-3.6, 55.6, -7.8), (7.2, 2.6, 6), "clayL"); R.cube("jaw", (-1.0, 53.6, -8.0), (2, 3, 1.6), "core"); blob(R, H, (2.6, 71.4, -0.4), (5.4, 6.4, 5.4), "clayD", rot=(0, 0, -14)); round_(R, H, (2.0, 68.8, -0.6), 3.0, 1.2, "pigR"); R.cube(H, (-3.0, 71.2, -0.8), (11, 1.0, 1.0), "brass", rot=(0, 0, -14), pivot=(2.6, 71.4, 0)); [R.curve(H, (2.6, 68.4, 3), aim(0.2 * s, 0.1, 1), 3, 3.0, 2.0, 1.6, (-16, 0, 0), "pigR", 1.0, 0.6) for s in (-1, 1)]
    for sd, s in (("r", -1), ("l", 1)):
        X, x = B.sx * s, B.lx * s; y = B.sy; blob(R, f"arm_{sd}", (X, y - 6.4, 0), (7.2, 13, 7.6), "clayD"); sh = R.bone(f"p1_shoulder_{sd}", f"clav_{sd}", (X, y, 0))
        for q in range(4):
            for i in range(3): R.cube(sh if q < 2 else f"arm_{sd}", (X + s * (1.6 + 0.3 * q) - 5.4 + 3.7 * i, y + 2.4 - 3.0 * q, -5.6), (3.5, 3.6, 11.2), ("clay", "clayL", "clayD")[(i + q) % 3], rot=(0, 0, -(20 - 4 * q) * s), pivot=(X + s, y + 2, 0))
            q < 3 and R.cube(sh if q < 2 else f"arm_{sd}", (X + s * 1.6 - 5.6, y + 1.6 - 3.0 * q, -6.0), (11.2, 0.9, 12), "pigR", rot=(0, 0, -(20 - 4 * q) * s), pivot=(X + s, y + 2, 0))
        y -= B.ua; blob(R, f"fore_{sd}", (X, y - 5.4, 0), (7.4, 11, 8), "clay"); [round_(R, f"fore_{sd}", (X, y - 1.0 - 4 * q, 0), 4.5 - 0.15 * q, 1.4, ("pigB", "clayD", "pigB")[q]) for q in range(3)]; blob(R, f"hand_{sd}", (X, y - B.fa - 1.6, 0), (5.6, 4.6, 6.4), "clayL"); B.fingers(R, sd, "clayL", 2.3, 2.6)
        blob(R, f"thigh_{sd}", (x, B.hh - 5.6, 0), (7.6, 13, 8.4), "clayD"); y = B.hh - B.a; blob(R, f"shin_{sd}", (x, y - 5, 0), (7.2, 11, 7.8), "clay"); [R.cube(f"shin_{sd}", (x - 3.2, y - 2.6 - 3.4 * q, -5.0), (6.4, 2.8, 1.4), ("clayL", "pigB", "clayL")[q]) for q in range(3)]; f = f"foot_{sd}"; R.cube(f, (x - 3.6, 0, -7.4), (7.2, 3.6, 12), "clayD"); R.cube(f, (x - 3.2, 0.4, -10), (6.4, 4.2, 3), "clay", rot=(-14, 0, 0), pivot=(x, 1, -8)); R.cube(f, (x - 3.8, 0, -7.8), (7.6, 1.0, 12.8), "core")
    X = -B.sx; y = B.sy - B.ua - B.fa - B.hand - 0.2; b = R.bone("spear", "hand_r", (X, y, 0)); shaft(R, b, X, y, 24, -34, "pigR", 1.3); [round_(R, b, (X, y, z), 1.8, 1.4, "brass", "z") for z in (-32, -6, 5, 22)]; R.cube(b, (X - 1.0, y - 2.6, -45), (2, 5.2, 11), "brass"); [R.cube(b, (X - 0.7, y - 1.9 + 0.6 * q, -45 - 2.4 * (q + 1)), (1.4, 3.8 - 1.2 * q, 2.6), "gold") for q in range(3)]; R.curve(b, (X, y + 1, -36), aim(0, 1, -0.35), 4, 2.9, 3.4, 0.8, (-14, 0, 0), "brass", 1.2, 0.6); R.cube(b, (X - 0.7, y - 8, -38.4), (1.4, 6.6, 2.6), "brass"); [R.curve(b, (X, y - 1.4, -31), aim(0.3 * s, -1, 0.3), 3, 3.0, 1.8, 1.0, (8, 0, 0), "pigR", 1.0, 0.5) for s in (-1, 1)]
    # the shell of him off: he is hollow, and they are looking out
    P = R.bone("p2_hollow", "chest", (0, 44, 0)); [R.cube(P, (x - w / 2, y - h / 2, -7.0), (w, h, 3.4), "clayD") for x, y, w, h in ((-8.4, 45, 3, 13), (8.4, 45, 3, 13), (0, 51, 15, 2.4), (0, 37.6, 15, 2.4))]; R.cube(P, (-7.2, 38.4, -5.9), (14.4, 12, 1.2), "void"); [R.cube(P, (x - 0.5, y - 2, -7.6), (1, 4, 0.8), "molten", rot=(0, 0, r), pivot=(x, y, -7)) for x, y, r in ((-8.6, 48, 20), (8.6, 44, -26), (-8.2, 41, -30), (5, 51.4, 80), (-3, 37.4, 70))]
    soldier(R, P, -3.8, 37.2, -5.6, 0.62, 0, (14, 10, 6), False, False); soldier(R, P, 3.8, 35.4, -5.4, 0.66, 1, (18, -8, -5), False, False); soldier(R, P, 0.4, 42.6, -5.0, 0.5, 2, (24, 0, 10), False, False)
    for i, (sd, X0, y0, z0, k, rt) in enumerate((("r", -14.6, 51, 0, 0.72, (-6, 10, 12)), ("l", 14.6, 50.4, 1, 0.78, (-8, -12, -14)))): q = R.bone(f"p2_crew{i}", f"clav_{sd}", (X0, y0, z0)); R.cube(q, (X0 - 5.4, y0 - 4, -5), (10.8, 5, 10), "clayD"); R.cube(q, (X0 - 4, y0 + 0.8, -3.8), (8, 0.6, 7.6), "void"); soldier(R, q, X0, y0 - 4.6, z0, k, i + 1, rt, False)
    q = R.bone("p2_back", "chest", (0, 46, 6)); [soldier(R, q, x, y, 6.0, 0.66, i, (-26, 180 + 14 * x / 4, 0), False, i == 1) for i, (x, y) in enumerate(((-5, 41), (0.5, 45), (5.4, 40)))]; q = R.bone("p2_crack", H, (0, 62, -3)); [R.cube(q, (x - 0.4, y - 1.8, -9.0), (0.9, 3.6, 0.8), "molten", rot=(0, 0, r), pivot=(x, y, -8.6)) for x, y, r in ((-3.4, 66, 24), (-2.2, 63, -30), (-3.0, 59.6, 18), (3.6, 60.4, -34))]
    # and nothing of him is joined to anything: what comes loose hangs about him in the air
    hb = R.bone("heart", "chest", (0, 44, 0)); blob(R, hb, (0, 44, 0), (8, 8, 8), "glowc"); blob(R, hb, (0, 44, 0), (9.4, 4, 4), "pigR"); blob(R, hb, (0, 44, 0), (4, 9.4, 4), "pigR"); blob(R, hb, (0, 44, 0), (4, 4, 9.4), "glowh"); r = np.random.default_rng(13)
    for i, (x, y, z, w, h, k) in enumerate(BITS):
        w, h = w * 1.3, h * 1.3
        b = R.bone(f"bit{i}", "body", (x, y, z)); e = (float(r.uniform(-25, 25)), float(math.degrees(math.atan2(-x, -z))), float(r.uniform(-30, 30)))
        if k == "head": soldier(R, b, x, y - 11, z, 0.62, i, (e[0], e[1], 0), False, False); continue
        R.cube(b, (x - w / 2, y - h / 2, z - 0.9), (w, h, 1.8), ("clay", "clayL", "clayD")[i % 3], rot=e, pivot=(x, y, z)); R.cube(b, (x - w * 0.3, y + h * 0.2, z - 0.8), (w * 0.9, h * 0.55, 1.6), ("clayD", "clay", "clayL")[i % 3], rot=e, pivot=(x, y, z)); R.cube(b, (x - w * 0.36, y - h * 0.12, z - 1.5), (w * 0.72, 1.1, 1.0), ("pigB", "pigR", "pigG")[i % 3], rot=e, pivot=(x, y, z)); R.cube(b, (x - w * 0.36, y - h * 0.34, z - 1.4), (w * 0.72, 0.7, 0.8), "core", rot=e, pivot=(x, y, z))
    return R, ch

# ================================================================ 엘프 여왕
EQ = Body(hh=26.5, lx=3.6, a=12.8, b=12.0, sy=47.6, sx=7.6, ua=10.6, fa=10.2, hand=3.0, cy=36.5, ny=50, nz=-0.8, hy=52.2, hz=-1.2, jy=53.4, jz=-2.4)
EQ.st = dict(by=(0, 26, 0), bp=(0, -0.8, 0.2), hp=(0, 0, 0), sp=(0, -8, 0), ch=(0, -6, 0), nk=(0, -6, 0), hd=(-2, -6, 0), jw=(0, 0, 0), ar=((-14, -12, 0), 40, (20, 0), 1.0), al=((-30, -16, 0), 26, (0, 0), 1.0), fr=(-4, 0, 0), fl=(5, 0, 0))
def queen():
    R = Rig("elfqueen", 1024, PAL, 2); B = EQ; B.bones(R); ch = []; H = "head"
    blob(R, "hips", (0, 27, 0), (9.6, 6.4, 7), "gown"); blob(R, "spine", (0, 32.6, 0), (7.6, 9, 5.8), "gown"); blob(R, "chest", (0, 41.4, -0.2), (11, 11, 7.2), "gown"); R.cube("chest", (-4.4, 38.4, -4.4), (8.8, 7.0, 2.4), "gownL"); [R.cube("chest", (2.4 * s - 0.5, 36.4, -5.0), (1.0, 10, 0.9), "wood", rot=(0, 0, -14 * s), pivot=(0, 36, -4.6)) for s in (-1, 1)]; round_(R, "spine", (0, 29.6, 0), 4.6, 1.8, "wood"); [R.curve("spine", (3.4 * s, 29.4, -3), aim(-0.5 * s, 1, -0.1), 3, 3.2, 1.6, 1.0, (0, 0, 10 * s), "wood") for s in (-1, 1)]; blob(R, "chest", (0, 47, 0.2), (8.6, 3, 5.6), "elf"); round_(R, "chest", (0, 48.4, -0.4), 3.2, 1.2, "wood")
    # her gown is what the forest had on: leaves down to the ground
    for i in range(12):
        t = 2 * math.pi * (i + 0.5) / 12; dx, dz = math.sin(t), -math.cos(t); ch.append([f"gown{i}_{j}" for j in range(4)]); R.tail(ch[-1], "hips", (4.0 * dx, 27.4, 3.2 * dz), (0.30 * dx, -1, 0.30 * dz), (6.8, 6.6, 6.2, 5.6), (4.4, 5.4), (1.1, 0.8), ("gown", "gownL", "gown")[i % 3])
        for j, k in ((2, "leaf"), (3, "leafL")): p1 = f"p1_lf{i}_{j}"; R.bone(p1, f"gown{i}_{j}", (4 * dx, 27.4 - 6.7 * j, 3.2 * dz)); c = A(4.0 * dx + 0.30 * dx * 6.6 * j + dx * 1.2, 27.4 - 6.5 * j - 3.4, 3.2 * dz + 0.30 * dz * 6.6 * j + dz * 1.2); [R.cube(p1, tuple(c + A((q - 0.5) * 2.8 * math.cos(t) - 1.4, -2.0 * q - 1.6, (q - 0.5) * 2.8 * math.sin(t) - 0.8)), (2.8, 3.4, 1.6), ("leafA" if (i + j + q) % 4 == 0 else k), rot=(0, -math.degrees(t), 24 * (q * 2 - 1)), pivot=tuple(c)) for q in (0, 1)]
    for i, x in enumerate((-4.2, 0, 4.2)): ch.append([f"mantle{i}_{j}" for j in range(5)]); R.tail(ch[-1], "chest", (x, 47, 3.6), (0.05 * x, -1, 0.2), (7, 7, 6.8, 6.4, 5.4), (4.6, 5.6), (1.0, 0.7), ("gownL", "gown")[i % 2])
    # a young face, and not young; the crown is alive
    blob(R, "neck", (0, 50.6, -1), (3.6, 4.6, 3.8), "elf"); blob(R, H, (0, 56.4, -1.4), (7.4, 8.4, 7.4), "elf"); R.cube(H, (-3.0, 52.8, -5.2), (6, 3.2, 1.6), "elf"); R.cube("jaw", (-2.0, 51.6, -5.0), (4, 1.6, 3.4), "elf"); R.cube(H, (-0.5, 54.6, -5.9), (1.0, 2.0, 1.0), "elf"); R.cube(H, (-1.1, 53.3, -5.5), (2.2, 0.6, 0.5), "pigR")
    for s in (-1, 1): R.cube(H, (1.9 * s - 1.1, 56.2, -5.5), (2.2, 1.1, 0.6), "dark", rot=(0, 0, 8 * s), pivot=(1.9 * s, 56.7, -5)); R.cube(H, (1.8 * s - 0.55, 56.2, -5.75), (1.1, 1.1, 0.6), "leafL"); R.cube(H, (1.9 * s - 1.3, 57.9, -5.5), (2.6, 0.6, 0.6), "hairE", rot=(0, 0, 8 * s), pivot=(1.9 * s, 58, -5)); R.curve(H, (3.8 * s, 55.6, -1.6), aim(1.0 * s, 0.45, 0.55), 3, 2.6, 2.0, 0.6, (0, 0, 8 * s), "elf", 1.0, 0.6)
    blob(R, H, (0, 60, -0.6), (8.6, 4.4, 8.6), "hairE"); [R.cube(H, (x - 1.2, 57.4, -5.4), (2.4, 4.6, 1.2), "hairE", rot=(0, 0, r), pivot=(x, 61, -5)) for x, r in ((-3.0, 16), (3.0, -16))]
    for i in range(7): t = math.radians(-105 + 35 * i); x, z = 3.9 * math.sin(t), -0.6 + 3.9 * math.cos(t); ch.append([f"lock{i}_{j}" for j in range(5)]); R.tail(ch[-1], H, (x, 59, z), (0.16 * math.sin(t), -1, 0.24 * max(0.1, math.cos(t))), (6, 6, 6, 5.4, 4.6), (3.6, 1.8), (1.6, 0.8), "hairE")
    round_(R, H, (0, 60.4, -0.8), 4.9, 1.4, "wood", "y", 3)
    for i in range(9):
        t = 2 * math.pi * i / 9; back = 1 + 0.7 * max(0, -math.cos(t)); L = (5.4, 3.4, 4.6)[i % 3] * back; p = A(4.6 * math.sin(t), 60.8, -0.8 - 4.6 * math.cos(t)); d = A(0.55 * math.sin(t), 1, -0.4 * math.cos(t)); R.curve(H, tuple(p), aim(*d), 3, L / 1.6, 1.7, 0.7, (0, 0, 10 * (-1) ** i), "wood"); tip = p + d / np.linalg.norm(d) * L * 1.55; q = f"p1_cr{i}"; R.bone(q, H, tuple(p)); [R.cube(q, tuple(tip + A(1.8 * math.sin(2.1 * j) - 1.4, 0.6 * j - 1.8, 1.8 * math.cos(2.1 * j) - 1.0)), (2.9, 1.5, 2.4), ("leaf", "leafL", "leafA")[(i + j) % 3], rot=(20 * j, 40 * j, 20), pivot=tuple(tip)) for j in range(5)]; w = f"p2_cr{i}"; R.bone(w, H, tuple(p)); R.curve(w, tuple(p + d * L * 0.5), aim(*(d + A(0.5 * (-1) ** i, 0, 0.4))), 4, L / 1.5, 1.6, 0.5, (0, 0, 9 * (-1) ** i), "grey"); R.cube(w, tuple(tip - A(1, 0, 1)), (2.0, 1.2, 2.0), "rime")
    for sd, s in (("r", -1), ("l", 1)):
        X, x = B.sx * s, B.lx * s; y = B.sy; blob(R, f"clav_{sd}", (X * 0.86, y + 0.2, 0), (6, 4, 6), "gown"); [R.cube(f"clav_{sd}", (X - 2.6 + 0.7 * q * s, y + 1.0 - 1.5 * q, -3.4), (5.2, 1.6, 6.8), ("leaf", "leafL", "leafA")[q], rot=(0, 0, -(16 + 12 * q) * s), pivot=(X, y, 0)) for q in range(3)]; blob(R, f"arm_{sd}", (X, y - 5, 0), (3.8, 11, 4.2), "elf" if s < 0 else "gownL"); y -= B.ua; blob(R, f"fore_{sd}", (X, y - 4.8, 0), (3.6, 10, 4.0), "gownL"); round_(R, f"fore_{sd}", (X, y - 8.4, 0), 2.4, 1.2, "wood"); round_(R, f"fore_{sd}", (X, y - 1, 0), 2.5, 1.2, "wood"); blob(R, f"hand_{sd}", (X, y - B.fa - 1.0, 0), (3.0, 3.0, 3.6), "elf"); B.fingers(R, sd, "elf", 1.2, 1.7)
        blob(R, f"thigh_{sd}", (x, B.hh - 6, 0), (5, 13, 5.6), "gownL"); y = B.hh - B.a; blob(R, f"shin_{sd}", (x, y - 5.6, 0), (4.2, 12, 4.6), "gownL"); f = f"foot_{sd}"; R.cube(f, (x - 1.9, 0, -5), (3.8, 2.6, 7.4), "wood"); R.cube(f, (x - 1.4, 0, -6.6), (2.8, 1.8, 2), "wood")
    # the bow: it came out of her wrist when she was crowned, and it flowers in spring
    X = B.sx; y = B.sy - B.ua - B.fa - B.hand - 0.6; b = R.bone("bow", "hand_l", (X, y, 0)); round_(R, b, (X, y, 0), 1.2, 9, "wood", "z"); [R.curve(f"fore_l", (X + 1.6 * q, y + 11, 1.4), aim(-0.12 * q, -1, -0.1), 4, 3.2, 1.6, 1.4, (0, 0, 5 * q), "wood") for q in (-1, 1)]
    for s in (-1, 1): R.curve(b, (X, y, 3.6 * s), aim(0, -0.42, s), 7, 4.4, 2.8, 1.1, (-9.6 * s, 0, 0), "wood"); R.curve(b, (X, y - 3.0, 9.0 * s), aim(0.5, -0.6, 0.7 * s), 3, 2.4, 1.2, 0.5, (0, 0, 8), "wood"); R.curve(b, (X, y - 3.4, 17 * s), aim(-0.5, -0.7, 0.4 * s), 3, 2.2, 1.0, 0.5, (0, 0, -8), "wood")
    for i, z in enumerate((-20, -14, -9, 10, 15, 21)): q = f"p1_bl{i}"; R.bone(q, b, (X, y - 3, z)); [R.cube(q, (X - 1.4 + 1.5 * (j - 1), y - 5.4 + 1.2 * (j % 2), z - 1.2), (2.6, 2.4, 2.2), ("leaf", "leafL", "leafA")[(i + j) % 3], rot=(20 * j, 30 * j, 0), pivot=(X, y - 4, z)) for j in range(3)]; q = f"p2_bl{i}"; R.bone(q, b, (X, y - 3, z)); R.cube(q, (X - 1.1, y - 4.2, z - 2.0), (2.2, 1.4, 4.0), "rime"); R.curve(q, (X, y - 3.6, z), aim(0.3 * (-1) ** i, -1, 0.2), 3, 2.0, 1.2, 0.4, (0, 0, 0), "grey")
    # string: from either end to the middle; it is pulled up the arm, that is +y here
    ty, tz = y + 5.6, 25.0
    for s, n in ((1, "strd"), (-1, "stru")): R.bone(n, b, (X, ty, tz * s)); R.cube(n, (X - 0.3, ty - 0.3, min(0, tz * s)), (0.6, 0.6, tz), "foam"); R.bone(n + "2", n, (X, ty, 0)); R.cube(n + "2", (X - 0.25, ty - 0.25, 0 if s > 0 else -10), (0.5, 0.5, 10), "foam")
    X = -B.sx; a = R.bone("arrow", "hand_r", (X, y + 0.6, 0)); shaft(R, a, X, y + 0.6, 1, -30, "wood", 0.55); BB.spire(R, a, (X, y + 0.6, -29), (0, 0, -1), 6, 2.2, "leafL", 2, twin=False); [R.cube(a, (X - 0.3 - 1.0 * (q % 2), y + 0.6 - 0.3 - 1.0 * ((q + 1) % 2), -2.4), (0.6 + 2.0 * (q % 2), 0.6 + 2.0 * ((q + 1) % 2), 5), "gownL") for q in range(2)]
    # when the year is out of her: roots under the gown, bare wood out of the shoulders, rime on all of it
    Q = R.bone("p2_roots", "hips", (0, 26, 0)); [R.curve(Q, (3.4 * math.sin(t), 25, 3.4 * math.cos(t)), aim(0.5 * math.sin(t), -1, 0.5 * math.cos(t)), 6, 4.4, 2.8, 1.0, (0, 0, 7 * (-1) ** i), ("grey", "greyD")[i % 2]) for i, t in enumerate(np.arange(8) * math.pi / 4 + 0.3)]; Q = R.bone("p2_boughs", "chest", (0, 44, 3))
    for s in (-1, 1):
        for q, (dx, dy, dz, n, l) in enumerate(((0.9, 1.0, 0.4, 7, 4.6), (1.0, 0.35, 0.6, 6, 4.0), (0.45, 1.0, 0.75, 6, 4.4))): R.curve(Q, (3.4 * s, 45 - 2 * q, 3), aim(dx * s, dy, dz), n, l, 3.0, 0.8, (0, 0, (2, -2, 1.5)[q] * s), ("grey", "greyD", "grey")[q]); [R.curve(Q, (3.4 * s + dx * s * u, 45 - 2 * q + dy * u, 3 + dz * u), aim((dx + 0.7 * (-1) ** j) * s, dy + 0.5, dz), 3, 3.0, 1.4, 0.5, (0, 0, 0), "greyD") for j, u in enumerate((9, 15))]; [R.cube(Q, ((3.4 + dx * u) * s - 1.6, 46.4 - 2 * q + dy * u, 2 + dz * u), (3.2, 1.2, 2.6), "rime") for u in (6, 12)]
    return R, ch

ALL = {"db_lake": (kappa, KA, (2.4, 4.4), 1.22), "db_x_desert_13": (general, TC, (2.4, 5.6), 1.24), "elf_queen": (queen, EQ, (1.2, 4.6), 1.16)}
MID = {"db_lake": 30, "db_x_desert_13": 38, "elf_queen": 34}
P2ONLY = {"db_lake": ("geyser", "roar"), "db_x_desert_13": ("triple", "roar"), "elf_queen": ("rootshot", "roar")}
def held(key, n): return {"db_lake": {"r": (["spear"], -3), "l": (["leafb"], -2)}, "db_x_desert_13": {"r": (["spear"], -3), "l": ([], 0)}, "elf_queen": {}}[key]
from piercemoves import MOVES, HOLD, WU, LOOSE                                                  # noqa: E402
def clips(key, chains, R, only=None): B = ALL[key][1]; return {n: LOOSE.get(key, lambda c, *_: c)(B.done(f(B), R, chains, held(key, n), n in ("death",)), R, n) for n, f in MOVES[key].items() if only is None or n in only}
def write(rp, bp):
    o = {}
    for key, (make, B, box, sc) in ALL.items(): R, ch = make(); C = clips(key, ch, R); form = C.pop("changed"); o[key] = BB.write(rp, bp, key, R, C, HOLD, box, forms=form, scale=sc)
    return o
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for key in sys.argv[2:] or ALL:
        make, B, box, sc = ALL[key]; R, ch = make(); png = f"{out}/{key}.png"; g = R.build("geometry.x", png, (15, 11))["minecraft:geometry"][0]; im = Image.open(png); print(key, len(R.bones), "bones", R.count, "cubes", round(R.used, 2)); c = B.done(B.seq(1.0, (0, {})), R, ch, held(key, "idle"))
        def pic(p2, yaw, pitch=6, z=1.0, cy=None): p = c.pose(0); pos = p.pop("pos", {}); P, U, L = G.quads(g, p, pos, [b for b in R.bones if b.startswith("p1_" if p2 else "p2_")]); h = MID[key]; return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(520, 560), scale=z * 270 / h * (0.8 if key != "db_x_desert_13" else 0.9), centre=(0, cy or h * 0.98, 0), ss=1)
        G.cells([pic(0, 28), pic(0, 0), pic(0, 205, 12), pic(1, 28), pic(1, 330, 6), pic(1, 205, 12), pic(0, 12, 4, 2.6, B.hy + 4), pic(1, 12, 4, 2.6, B.hy + 4)], 4).save(f"{out}/{key}_view.png")
