"""강타 — the three who strike once and heavily, made anew (docs/arcania/boss_redesign.md):

  db_wolf_valley  굴바    a troll bent under the hill he has slept beneath, a pine still growing on it; he fights with a tree. At 60% the hill comes down off his back, and the rock that was in it stays on him
  db_old_mine     골렘    a furnace that props up the mine it was left in: pit timbers for ribs and a yoke, coal for limbs, a pick for a hand. At 60% the furnace doors burst open
  db_orc_outpost  우르그  an orc who carries his own war drums on his shoulders and fights with the sticks. At 60% the skins tear, he throws the sticks away

    python3 tools/heavies.py out_dir [key]"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB
from bosskit import A, Rig, Clip
from bigbody import Body, blob, round_, grow
PAL = {"hide": ((112, 124, 98), "hide"), "hideD": ((82, 94, 78), "hide"), "belly": ((156, 154, 122), "hide"), "orc": ((148, 86, 64), "hide"), "orcD": ((108, 62, 54), "hide"), "orcL": ((180, 116, 82), "hide"), "nose": ((140, 112, 96), "hide"),
       "turf": ((92, 116, 62), "turf"), "soil": ((104, 78, 56), "soil"), "rock": ((122, 120, 118), "rock"), "rockD": ((92, 92, 98), "rock"), "moss": ((78, 100, 58), "soil"), "bark": ((98, 74, 54), "bark"), "barkL": ((140, 104, 68), "bark"), "root": ((120, 92, 66), "bark"), "pine": ((52, 82, 62), "fur"), "pineL": ((74, 104, 70), "fur"),
       "coal": ((56, 54, 62), "coal"), "coalD": ((40, 38, 46), "rock"), "iron": ((112, 106, 108), "iron"), "ironD": ((76, 74, 84), "iron"), "steel": ((164, 166, 172), "iron"), "glow": ((236, 110, 44), "glow"), "hot": ((255, 196, 104), "glow"), "ember": ((196, 58, 30), "glow"), "red": ((176, 40, 36), "glow"), "dark": ((24, 20, 24), "bone"),
       "bone": ((214, 204, 178), "bone"), "tusk": ((226, 214, 180), "bone"), "skin": ((206, 180, 138), "drumskin"), "leather": ((112, 72, 48), "soil"), "leatherD": ((74, 48, 36), "soil"), "fur": ((92, 72, 60), "fur"), "furL": ((156, 138, 112), "fur"), "rope": ((178, 150, 102), "rope"), "gold": ((186, 142, 68), "trim"), "hair": ((40, 34, 40), "hair"), "cloth": ((132, 44, 40), "silk"), "clothD": ((88, 32, 36), "silk"), "eye": ((250, 214, 96), "glow"), "pupil": ((30, 16, 14), "bone"), "paint": ((168, 48, 40), "drumskin"),
       "cry": ((132, 112, 160), "crystal"), "cryL": ((180, 162, 200), "crystal"), "cryD": ((88, 74, 116), "crystal"), "light": ((214, 196, 236), "glow"), "tomb": ((170, 160, 142), "tomb"), "tombD": ((124, 116, 108), "tomb"), "tombL": ((196, 186, 164), "tomb"), "brass": ((128, 118, 84), "bronze"),
       "snow": ((222, 228, 236), "snow"), "peak": ((104, 110, 124), "rock"), "peakD": ((76, 82, 98), "rock"), "ice": ((150, 184, 204), "crystal"), "frost": ((136, 146, 164), "hide"), "frostD": ((104, 114, 136), "hide"), "frostL": ((168, 176, 188), "hide"), "beard": ((206, 208, 210), "hair"), "pelt": ((98, 88, 84), "fur"), "peltL": ((160, 152, 142), "fur"), "eyeb": ((196, 232, 250), "glow"), "lampl": ((250, 200, 110), "glow"),
       "berg": ((118, 164, 194), "glacier"), "bergD": ((82, 124, 160), "glacier"), "bergL": ((168, 206, 224), "glacier"), "blue": ((104, 128, 156), "hide"), "blueD": ((74, 94, 124), "hide"), "blueL": ((140, 162, 182), "hide"),
       "crust": ((74, 62, 62), "coal"), "crustD": ((52, 46, 50), "rock"), "basalt": ((84, 78, 82), "rock"), "molten": ((255, 255, 255), "molten"), "moltenD": ((196, 176, 176), "molten"),
       "gob": ((118, 138, 72), "hide"), "gobD": ((84, 104, 60), "hide"), "gobL": ((156, 166, 98), "hide"), "oak": ((136, 98, 62), "gatewood"), "oakD": ((96, 68, 48), "gatewood"), "coin": ((214, 168, 72), "trim"), "sack": ((150, 122, 86), "soil"), "royal": ((112, 40, 58), "silk"),
       "boar": ((78, 62, 62), "fur"), "boarD": ((54, 43, 48), "fur"), "snout": ((74, 58, 58), "hide"), "mane": ((150, 50, 36), "hair"), "maneD": ((96, 30, 32), "hair"), "maneL": ((206, 122, 54), "hair"), "maneG": ((236, 176, 84), "hair"), "scar": ((255, 240, 230), "molten"), "bonec": ((206, 190, 156), "tomb"), "horn": ((70, 54, 54), "bone"), "hoof": ((46, 40, 42), "rock"), "eyeo": ((255, 176, 60), "glow")}

# ================================================================ 굴바
TROLL = Body(hh=15, lx=5.2, a=7.6, b=7.2, sy=36, sx=11.5, ua=13, fa=12.5, hand=4.5, cy=26, ny=36.5, nz=-5, hy=38, hz=-8.5, jy=35.5, jz=-10)
TROLL.st = dict(by=(0, 0, 0), bp=(0, -1.6, 1.5), hp=(6, 0, 0), sp=(20, 0, 0), ch=(16, 0, 0), nk=(-12, 0, 0), hd=(-20, 0, 0), jw=(3, 0, 0), ar=((-20, -18, 4), 34, (22, 0), 1.0), al=((-22, -18, 0), 30, (8, 0), 0.3), fr=(0, 0, 0), fl=(2, 0, 0))
def troll():
    R = Rig("gulba", 1024, PAL, 2); B = TROLL; B.bones(R); r = np.random.default_rng(5)
    blob(R, "hips", (0, 15.5, 0), (15, 9, 12), "hideD"); blob(R, "spine", (0, 20.5, -1.5), (18, 12, 16), "belly"); blob(R, "spine", (0, 21, 2.5), (17, 11, 12), "hide"); R.cube("spine", (-0.8, 18, -9.6), (1.6, 1.6, 0.8), "hideD")                   # a belly, a navel
    round_(R, "hips", (0, 16.6, 0), 8.2, 2.0, "rope"); [R.tail([f"loin{i}_{j}" for j in range(3)], "hips", (x, 16.4, -6.6), (0, -1, -0.1), (3.4, 3.4, 3.2), (4.2, 4.6), (0.8, 0.6), "fur") for i, x in enumerate((-3.8, 0, 3.8))]; [R.tail([f"loin{3 + i}_{j}" for j in range(3)], "hips", (x, 16.4, 6.2), (0, -1, 0.1), (3.2, 3.2, 3.0), (5.4, 6.0), (0.8, 0.6), "fur") for i, x in enumerate((-2.7, 2.7))]
    blob(R, "chest", (0, 31.5, -0.5), (24, 13, 15), "hide"); [blob(R, "chest", (5 * s, 31.5, -6), (9.5, 7.5, 5), "belly", rot=(0, 0, 6 * s)) for s in (-1, 1)]; [blob(R, "chest", (9.5 * s, 36, 0.5), (9, 8, 11), "hideD", rot=(0, 0, -14 * s)) for s in (-1, 1)]
    # the head: all nose and underjaw, set low before the shoulders
    blob(R, "neck", (0, 37, -5.5), (9, 7, 9), "hideD"); blob(R, "head", (0, 40, -12), (10, 8.4, 10), "hide"); R.cube("head", (-5.4, 41.0, -17.4), (10.8, 2.4, 3.0), "hideD", rot=(-8, 0, 0), pivot=(0, 42, -16)); blob(R, "head", (0, 38.4, -18.8), (3.8, 3.8, 5.4), "nose", rot=(16, 0, 0)); R.cube("head", (-1.3, 39.6, -18.2), (2.6, 2.6, 3), "nose", rot=(20, 0, 0), pivot=(0, 40, -17))
    for s in (-1, 1):
        R.cube("head", (3.0 * s - 1.4, 39.4, -17.2), (2.8, 1.9, 1), "dark"); R.cube("head", (2.9 * s - 0.75, 39.6, -17.5), (1.5, 1.3, 0.8), "eye"); R.cube("head", (2.7 * s - 0.3, 39.7, -17.75), (0.6, 0.9, 0.5), "pupil"); R.tail([f"ear{(s + 1) // 2}_{j}" for j in range(3)], "head", (4.6 * s, 41, -10.5), (s, -0.35, 0.35), (3.2, 3.2, 3.0), (3.4, 1.4), (1.3, 0.7), "hide")
    blob(R, "jaw", (0, 35.6, -14.4), (11, 4.0, 9.4), "belly"); R.cube("jaw", (-4.6, 37.3, -18.6), (9.2, 0.7, 7), "dark")
    for s in (-1, 1): R.curve("jaw", (3.7 * s, 36.8, -18.3), (-6, 0, -9 * s), 3, 1.9, 1.7, 0.7, (4, 0, 9 * s), "tusk")
    for x in (-2.0, 0.2, 1.9): R.cube("jaw", (x - 0.5, 37.3, -18.9), (1.0, 1.1 + 0.4 * (x > 0), 0.9), "tusk")
    for i, x in enumerate((-2.6, 0, 2.6)): R.tail([f"beard{i}_{j}" for j in range(3)], "jaw", (x, 34.2, -17.4), (0, -1, 0.1), (2.8, 2.6, 2.6), (2.2, 1.0), (1.4, 0.7), "moss")
    grow(R, 'head', 1.38, (0, 38, -8.5), (0, 1.5, -2.5))
    # the hill
    H = R.bone("p1_hill", "chest", (0, 34, 6)); blob(R, H, (0, 38.5, 9), (27, 13, 18), "soil"); blob(R, H, (-1, 45, 9), (21, 6, 15), "turf"); blob(R, H, (7.5, 42.5, 6.5), (12, 6, 11), "turf"); blob(R, H, (-9.5, 41.0, 8), (10, 6.5, 12), "turf"); blob(R, H, (0.5, 48.0, 10), (11, 4, 9), "turf"); blob(R, H, (0, 30, 11), (17, 10, 10), "soil"); blob(R, H, (9.5, 34, 13), (8, 8, 7), "rockD"); blob(R, H, (-9, 34.5, 14), (9, 7, 6), "rock", rot=(0, 20, 10)); blob(R, H, (5.6, 47, 5.2), (5, 4, 5), "rock", rot=(10, 25, 6))
    for i in range(7): x = -10.5 + 3.5 * i; R.tail([f"p1_root{i}_{j}" for j in range(4)], H, (x, 33.5 - 3 * (abs(i - 3) < 2), 15.5 - 0.22 * abs(x)), (0.12 * r.uniform(-1, 1), -1, 0.25), tuple(r.uniform(2.6, 4.2, 4)), (1.5, 0.6), (1.5, 0.6), "root")
    T = R.bone("p1_pine0", H, (-3.5, 49, 11), (6, 0, 7)); R.cube(T, (-4.6, 47, 9.9), (2.2, 6, 2.2), "bark"); par = T
    for j, (w, h) in enumerate(((12, 4), (9.6, 3.8), (7, 3.6), (4.4, 3.4))): y = 51.6 + 3.1 * j; b = R.bone(f"p1_pine{j + 1}", par, (-3.5, y, 11)); par = b; [R.cube(b, (-3.5 - w / 2, y, 11 - w / 2), (w, h, w), "pine" if (j + q) % 2 else "pineL", rot=(0, 45 * q + 11 * j, 0), pivot=(-3.5, y, 11)) for q in (0, 1)]
    R.cube(par, (-4.1, 63.5, 10.4), (1.2, 2.6, 1.2), "pineL")
    for x, z, h in ((4.5, 12, 2.2), (6.4, 9.6, 1.6), (-10, 5.5, 1.8)): R.cube(H, (x - 0.5, 44 if x < 0 else 46.5 if x < 5 else 45, z - 0.5), (1, h + 2, 1), "tusk"); R.cube(H, (x - 1.5, (44 if x < 0 else 46.5 if x < 5 else 45) + h + 1.6, z - 1.5), (3, 1.3, 3), "cloth")
    # what is left when it has come down: slabs of the rock of it
    Q = R.bone("p2_rock", "chest", (0, 34, 6))
    for x, y, z, w, h, d, rx, rz in ((0, 40, 8, 15, 9, 9, -24, 0), (-9.5, 39, 5, 9, 8, 11, -8, 24), (9.5, 39, 5, 9, 8, 11, -8, -24), (0, 33, 11.5, 16, 10, 6, 6, 0), (-5, 45, 9, 5, 9, 5, -30, 12), (5.5, 44, 9, 5, 8, 5, -34, -14), (0.5, 47, 11, 4.4, 9, 4.4, -46, 3)): blob(R, Q, (x, y, z), (w, h, d), "rock" if x else "rockD", rot=(rx, 0, rz))
    b = R.bone("p2_brow", "head", (0, 45, -17)); blob(R, b, (0, 46.6, -17), (13, 4.4, 12), "rockD", rot=(-6, 0, 0)); R.cube(b, (-6.8, 44.6, -24.6), (13.6, 2.6, 3), "rock", rot=(-10, 0, 0), pivot=(0, 45, -22))
    for sd, s in (("r", -1), ("l", 1)):
        X = 11.5 * s; blob(R, f"arm_{sd}", (X, 34.5, 0), (9.6, 9.6, 10), "hide"); blob(R, f"arm_{sd}", (X, 28, 0), (7.6, 11, 8), "hide"); blob(R, f"fore_{sd}", (X, 22.4, 0), (7.4, 6, 7.8), "hideD"); blob(R, f"fore_{sd}", (X, 16.6, 0), (9.2, 11.4, 9.4), "hide"); [R.cube(f"fore_{sd}", (X - 4.4, 11.6 + 2.2 * q, -4.6), (8.8, 0.9, 9.2), "rope") for q in (0, 1)]
        blob(R, f"hand_{sd}", (X, 8.6, -0.2), (6.4, 5.6, 8.4), "hide"); B.fingers(R, sd, "hide", 2.7, 3.2, "tusk"); b = R.bone(f"p2_arm_{sd}", f"arm_{sd}", (X, 34, 0)); blob(R, b, (X + 2.6 * s, 35, 0), (8, 9, 11), "rock", rot=(0, 0, -16 * s)); blob(R, b, (X + 3.0 * s, 40.5, 0.6), (4, 6, 4.4), "rockD", rot=(0, 0, -28 * s)); b = R.bone(f"p2_fore_{sd}", f"fore_{sd}", (X, 18, 0)); blob(R, b, (X + 1.8 * s, 17, 0.4), (8.4, 11, 11), "rock"); blob(R, b, (X + 4.2 * s, 19.8, 1.6), (4, 6, 4), "rockD", rot=(0, 0, -30 * s))
        x = 5.2 * s; blob(R, f"thigh_{sd}", (x, 12, 0), (8.6, 10, 9.6), "hide"); blob(R, f"shin_{sd}", (x, 5, 0), (7.6, 8.6, 8.2), "hide"); blob(R, f"shin_{sd}", (x, 7.4, -3.2), (4.6, 3.6, 3.0), "hideD"); R.cube(f"foot_{sd}", (x - 4.2, 0, -6.6), (8.4, 2.8, 11), "hide"); [R.cube(f"foot_{sd}", (x - 4.2 + 2.9 * q, 0, -8.6), (2.6, 2.2, 2.6), "hide") for q in range(3)]; [R.cube(f"foot_{sd}", (x - 3.7 + 2.9 * q, 0, -9.6), (1.6, 1.3, 1.4), "tusk") for q in range(3)]
    # the tree he fights with: root ball foremost
    W = R.bone("tree", "hand_r", (-11.5, 5.6, 0)); y = 4.6; round_(R, W, (-11.5, y, -9), 1.9, 34, "bark", "z"); round_(R, W, (-11.5, y, -20), 2.6, 14, "bark", "z"); blob(R, W, (-11.5, y, -28.5), (9.5, 9.5, 8), "soil"); R.cube(W, (-13, y - 1.5, 7.6), (3, 3, 2.2), "barkL")
    for i in range(9): a = 2 * math.pi * i / 9 + 0.3; d = A(math.cos(a), math.sin(a), -0.75 + 0.4 * (i % 3)); R.curve(W, (-11.5 + 3.2 * math.cos(a), y + 3.2 * math.sin(a), -28.5 - i % 3), tuple(BB.K.TT._aim(d)), 3, 3.0, 1.9, 0.7, (14 * math.cos(i), 9 * math.sin(i), 0), "root")
    for z, a in ((-12, 40), (-15, -120)): d = A(math.cos(math.radians(a)), math.sin(math.radians(a)), 0.5); R.curve(W, (-11.5 + 1.6 * d[0], y + 1.6 * d[1], z), tuple(BB.K.TT._aim(d)), 2, 2.6, 1.2, 0.7, (0, 0, 8), "bark")
    b = R.bone("rockhold", "hand_l", (11.5, 5, 0)); return R, [[f"loin{i}_{j}" for j in range(3)] for i in range(5)] + [[f"ear{i}_{j}" for j in range(3)] for i in (0, 1)] + [[f"beard{i}_{j}" for j in range(3)] for i in range(3)] + [[f"p1_root{i}_{j}" for j in range(4)] for i in range(7)] + [[f"p1_pine{j}" for j in range(5)]]

# ================================================================ 석탄 심장 골렘
GOLEM = Body(hh=14, lx=6.2, a=6.6, b=6.4, sy=36, sx=15.0, ua=12, fa=12, hand=3.6, cy=26, ny=37, nz=-6, hy=37.5, hz=-7, jy=35.4, jz=-8)
GOLEM.st = dict(by=(0, 0, 0), bp=(0, -1.0, 0.5), hp=(3, 0, 0), sp=(7, 0, 0), ch=(7, 0, 0), nk=(0, 0, 0), hd=(-8, 0, 0), jw=(0, 0, 0), ar=((-10, -12, 6), 30, (0, 0), 0.6), al=((-12, -14, 0), 34, (6, 0), 0.45), fr=(-1, 0, 0), fl=(2, 0, 0))
def golem():
    R = Rig("golem", 1024, PAL, 2); B = GOLEM; B.bones(R); r = np.random.default_rng(9)
    blob(R, "hips", (0, 14.6, 0), (15, 7, 12), "ironD"); round_(R, "hips", (0, 17.4, 0), 6.6, 2.2, "iron"); R.cube("hips", (-3, 9.4, -6.6), (6, 6, 1.4), "iron", rot=(-6, 0, 0), pivot=(0, 15, -6))
    # the furnace: an eight-sided iron drum, hooped, with a mouth in front
    round_(R, "spine", (0, 21.6, 0), 9.6, 6.4, "ironD"); round_(R, "chest", (0, 31, 0), 10.8, 13.4, "ironD"); [round_(R, "chest", (0, y, 0), 11.3, 1.5, "iron") for y in (25, 37.4)]; round_(R, "chest", (0, 38.8, 0), 8.6, 1.8, "iron"); round_(R, "spine", (0, 19.2, 0), 10.0, 1.3, "iron")
    R.cube("chest", (-6.4, 25.2, -11.5), (12.8, 11.4, 1.6), "iron"); R.cube("chest", (-4.9, 26.5, -11.9), (9.8, 8.8, 0.8), "dark"); Hh = R.bone("heart", "chest", (0, 31, -9)); blob(R, Hh, (0, 30.6, -11.2), (9.4, 8.2, 2.6), "glow"); blob(R, Hh, (0, 31.4, -12.2), (6.4, 5.6, 2.2), "hot")
    for x, y in ((-3.6, 26.9), (0.2, 26.7), (3.4, 27.0)): blob(R, "chest", (x, y, -12.2), (2.8, 2.2, 1.8), "coal")
    for s in (-1, 1):
        d = R.bone(f"door{(s + 1) // 2}", "chest", (5.6 * s, 31, -12.2)); x0 = 0.15 if s > 0 else -5.6; R.cube(d, (x0, 25.9, -13.3), (5.45, 10, 1.1), "iron"); [R.cube(d, (x0 + 0.9, 27.6 + 2.3 * q, -13.7), (3.6, 0.9, 0.6), "glow") for q in range(3)]; [R.cube(d, (x0 - 0.0, y, -13.75), (5.45, 1.0, 0.7), "ironD") for y in (26.5, 34.3)]; R.cube(d, (0.6 * s - 0.4 + 0.5 * s, 30.2, -14.4), (0.8, 2.4, 1.2), "gold"); [R.cube(d, (5.5 * s - 0.7, y, -13.6), (1.4, 1.8, 1.6), "ironD") for y in (26.6, 33.4)]
    # the mine it holds up: props down its sides for ribs, a lintel over the shoulders, a chimney
    for s in (-1, 1):
        for z in (-7.6, 7.6): R.cube("chest", (10.0 * s - 1.4, 20.5, z - 1.4), (2.8, 20, 2.8), "bark", rot=(4 * np.sign(z), 0, -5 * s), pivot=(10 * s, 38, z)); R.cube("chest", (10.0 * s - 1.7, 34.2, z - 1.7), (3.4, 1.0, 3.4), "iron", rot=(4 * np.sign(z), 0, -5 * s), pivot=(10 * s, 38, z))
        R.cube("chest", (10.4 * s - 1.1, 22.8, -8), (2.2, 2.2, 16), "bark")
    Y = R.bone("yoke", "chest", (0, 40, 0)); round_(R, Y, (0, 41.0, -6.6), 2.4, 43, "bark", "x"); round_(R, Y, (0, 41.0, 6.6), 2.2, 40, "bark", "x"); [R.cube(Y, (x - 1.7, 39.8, -9.6), (3.4, 2.6, 19), "barkL") for x in (-17, 17)]; [round_(R, Y, (x, 41, -6.6), 2.7, 1.4, "iron", "x") for x in (-20.6, -13, 13, 20.6)]
    for i in range(15): x, z = r.uniform(-13, 13), r.uniform(-3, 8); w = r.uniform(3.4, 6.4); blob(R, Y, (x, 41.4 + 0.24 * (13 - abs(x)), z), (w, w * 0.8, w), "coal" if i % 3 else "coalD", rot=(0, r.uniform(0, 90), r.uniform(-12, 12)))
    C = R.bone("stack", "chest", (5.5, 41, 7)); round_(R, C, (6, 46, 7.4), 2.6, 12, "ironD"); round_(R, C, (6, 52.2, 7.4), 3.2, 1.8, "iron"); round_(R, C, (6, 46.4, 7.4), 3.0, 1.2, "iron"); C2 = R.bone("stack2", C, (6, 53, 7.4)); round_(R, C2, (6, 54.4, 7.4), 2.0, 1.2, "glow"); 
    b = R.bone("p2_fire", C2, (6, 54, 7.4)); [R.tail([f"p2_tongue{i}_{j}" for j in range(3)], b, (6 + 1.2 * math.cos(i * 2.1), 54, 7.4 + 1.2 * math.sin(i * 2.1)), (0.1 * math.cos(i * 2.1), 1, 0.1 * math.sin(i * 2.1)), (3, 3, 2.6), (2.6, 0.8), (2.6, 0.8), "glow" if i else "hot") for i in range(3)]
    # the head: an iron hood sunk under the lintel, two slits of fire, and a pit lamp swinging from the beam
    blob(R, "head", (0, 37.4, -10.4), (9.4, 6.4, 7.0), "iron"); R.cube("head", (-5.1, 38.6, -14.6), (10.2, 1.8, 5.4), "ironD", rot=(-9, 0, 0), pivot=(0, 39, -12)); R.cube("head", (-4.0, 36.4, -14.1), (8.0, 2.0, 1.0), "dark"); [R.cube("head", (2.1 * s - 1.35, 36.7, -14.5), (2.7, 1.1, 0.8), "hot", rot=(0, 0, 9 * s), pivot=(2.1 * s, 37.2, -14)) for s in (-1, 1)]; R.cube("jaw", (-3.6, 33.6, -14.0), (7.2, 2.6, 5), "ironD"); [R.cube("jaw", (-2.9 + 1.7 * q, 34.0, -14.3), (0.8, 1.7, 0.6), "glow") for q in range(4)]
    R.tail(["lamp_0", "lamp_1"], Y, (-15.6, 38.8, -8.4), (0, -1, 0), (2.2, 2.2), (0.7, 0.7), (0.7, 0.7), "iron"); L = R.bone("lamp_2", "lamp_1", (-15.6, 34.4, -8.4)); R.cube(L, (-17.3, 29.6, -10.1), (3.4, 4.0, 3.4), "hot"); [R.cube(L, (-17.7, y, -10.5), (4.2, 0.9, 4.2), "ironD") for y in (28.9, 33.5)]; [R.cube(L, (x, 29.6, z), (0.6, 4, 0.6), "ironD") for x in (-17.6, -14.2) for z in (-10.4, -7.0)]
    R.tail([f"chain_{j}" for j in range(4)], Y, (15.8, 38.8, -8.2), (0, -1, 0), (2.6,) * 4, (1.4, 1.4), (0.8, 0.8), "iron")
    for sd, s in (("r", -1), ("l", 1)):
        X = 15.0 * s; blob(R, f"arm_{sd}", (X, 35, 0), (10, 9.6, 10.6), "coal"); blob(R, f"arm_{sd}", (X + 1.0 * s, 38.0, 1), (6.6, 5, 7), "coalD", rot=(0, 24, 10 * s)); blob(R, f"arm_{sd}", (X, 28.4, 0), (7.4, 8.4, 7.6), "coalD"); round_(R, f"arm_{sd}", (X, 26.4, 0), 4.5, 1.4, "iron"); blob(R, f"fore_{sd}", (X, 23.6, 0), (6.6, 5, 6.8), "ember"); blob(R, f"fore_{sd}", (X, 17.6, 0), (10.6, 11, 11), "coal", rot=(0, 18 * s, 0)); round_(R, f"fore_{sd}", (X, 13.6, 0), 5.7, 1.8, "iron"); round_(R, f"fore_{sd}", (X, 20.6, 0), 5.5, 1.4, "iron")
        blob(R, f"hand_{sd}", (X, 9.6, 0), (7.8, 6.6, 8.6), "coalD"); B.fingers(R, sd, "coalD", 2.9, 3.0)
        x = 6.2 * s; blob(R, f"thigh_{sd}", (x, 11.4, 0), (8.4, 8, 9), "coalD"); round_(R, f"thigh_{sd}", (x, 9.6, 0), 4.6, 1.3, "iron"); blob(R, f"shin_{sd}", (x, 5, 0), (9.8, 8, 10.4), "coal", rot=(0, 14 * s, 0)); R.cube(f"foot_{sd}", (x - 5, 0, -7.4), (10, 2.8, 13), "ironD"); R.cube(f"foot_{sd}", (x - 4.4, 2.4, -6.6), (8.8, 1.2, 6), "iron")
    P = R.bone("pick", "hand_r", (-15, 5.4, 0)); y = 5.4; round_(R, P, (-15, y, -7), 1.5, 30, "barkL", "z"); R.cube(P, (-17.2, y - 2.8, -23.4), (4.4, 5.6, 5.0), "iron"); [round_(R, P, (-15, y, z), 1.9, 1.2, "iron", "z") for z in (6, -14)]
    for s in (-1, 1): R.curve(P, (-15, y + 2.0 * s, -20.9), (6 if s > 0 else 174, 0, 0), 5, 3.4, 3.8, 1.0, ((8 if s > 0 else -8), 0, 0), "steel", 3.0, 0.9)
    return R, [["lamp_0", "lamp_1", "lamp_2"], [f"chain_{j}" for j in range(4)]] + [[f"p2_tongue{i}_{j}" for j in range(3)] for i in range(3)]

# ================================================================ 우르그
ORC = Body(hh=18, lx=5.6, a=8.6, b=8.2, sy=41, sx=12.5, ua=11.5, fa=11, hand=3.8, cy=30, ny=42.5, nz=-3.5, hy=44.5, hz=-5, jy=44.4, jz=-7)
ORC.st = dict(by=(0, 0, 0), bp=(0, -1.8, 0.5), hp=(2, 8, 0), sp=(7, 4, 0), ch=(6, 4, 0), nk=(-4, -8, 0), hd=(-6, -6, 0), jw=(2, 0, 0), ar=((-22, -16, 8), 58, (12, 0), 1.0), al=((-26, -18, 8), 62, (12, 0), 1.0), fr=(-4, 0, 0), fl=(4, 0, 0))
def orc():
    R = Rig("urg", 1024, PAL, 2); B = ORC; B.bones(R)
    blob(R, "hips", (0, 18.4, 0), (15.5, 8, 12), "leatherD"); blob(R, "spine", (0, 25, -1.8), (18.5, 13, 16), "orcL"); blob(R, "spine", (0, 25, 2.4), (18, 12, 11.5), "orc"); round_(R, "hips", (0, 20, 0), 8.6, 2.6, "leather"); R.cube("hips", (-3.2, 18.2, -9.8), (6.4, 4.8, 1.6), "gold"); R.cube("hips", (-1.6, 19.4, -10.4), (3.2, 2.4, 1), "leatherD")
    for i, x in enumerate((-4.4, 0, 4.4)): R.tail([f"loin{i}_{j}" for j in range(4)], "hips", (x, 19, -7.4), (0, -1, -0.12), (3.4, 3.2, 3.2, 3.0), (4.6, 5.0), (0.9, 0.6), "cloth" if i == 1 else "fur")
    for i, x in enumerate((-5.4, 0, 5.4)): R.tail([f"loin{3 + i}_{j}" for j in range(4)], "hips", (x, 19, 6.8), (0, -1, 0.12), (3.4, 3.2, 3.2, 3.0), (5.6, 6.2), (0.9, 0.6), "fur")
    blob(R, "chest", (0, 36.5, 0), (24, 13.5, 14), "orc"); [blob(R, "chest", (5.4 * s, 36.6, -5.6), (10.4, 8, 5.2), "orcL", rot=(0, 0, 5 * s)) for s in (-1, 1)]; blob(R, "chest", (0, 42, 1.4), (15, 5.4, 11), "orcD")
    [R.cube("chest", (-1.5, 27.8, -8.7), (3.0, 18, 1.1), "leather", rot=(0, 0, 38 * s), pivot=(0, 36, -8.2)) for s in (-1, 1)]; round_(R, "chest", (0, 36, -9.0), 2.6, 1.4, "gold", "z")
    # the drums, on a yoke behind the neck: their mouths out and up
    Yk = R.bone("yoke", "chest", (0, 43, 6)); round_(R, Yk, (0, 43.2, 7.4), 1.8, 24, "barkL", "x")
    for i, s in enumerate((-1, 1)):
        D = R.bone(f"drum{i}", Yk, (11 * s, 43, 9), (16, 0, -46 * s)); c = (12.5 * s, 47.5, 9); round_(R, D, c, 7.6, 10.4, "bark", "y", 3); [round_(R, D, (c[0], c[1] + q, c[2]), 8.1, 1.4, "gold" if q > 0 else "iron", "y", 3) for q in (4.6, -4.4)]
        for k in range(10): a = 2 * math.pi * k / 10; ca, sa = math.cos(a), math.sin(a); R.cube(D, (c[0] - 0.45, c[1] - 4.6, c[2] - 8.0), (0.9, 9.4, 0.8), "rope", rot=(0, math.degrees(a), 14 * (-1) ** k), pivot=c)
        b = R.bone(f"p1_skin{i}", D, (c[0], c[1] + 5.4, c[2])); round_(R, b, (c[0], c[1] + 5.5, c[2]), 7.2, 0.9, "skin", "y", 3); round_(R, b, (c[0], c[1] + 6.0, c[2]), 3.4, 0.4, "paint", "y", 2)
        b = R.bone(f"p2_skin{i}", D, (c[0], c[1] + 5.4, c[2])); round_(R, b, (c[0], c[1] + 4.9, c[2]), 6.9, 0.5, "dark", "y", 3)
        for k in range(6): a = 2 * math.pi * k / 6 + 0.3; R.tail([f"p2_rag{i}{k}_{j}" for j in range(2)], b, (c[0] + 6.6 * math.cos(a), c[1] + 5.4, c[2] + 6.6 * math.sin(a)), (-0.5 * math.cos(a), 0.55, -0.5 * math.sin(a)), (3.0, 2.6), (3.4, 1.4), (0.5, 0.4), "skin")
        R.tail([f"feather{i}_{j}" for j in range(3)], D, (c[0] + 5.5 * s, c[1] + 2, c[2] + 5), (0.5 * s, -0.8, 0.5), (3.4, 3.4, 3.2), (2.2, 1.2), (0.5, 0.3), "cloth")
    # the head
    blob(R, "neck", (0, 43.4, -3.6), (10, 6, 9), "orcD"); blob(R, "head", (0, 48.4, -6.6), (9.4, 8.6, 9.4), "orc"); R.cube("head", (-5.0, 48.8, -12.0), (10, 2.2, 3.0), "orcD", rot=(-10, 0, 0), pivot=(0, 49.6, -11)); blob(R, "head", (0, 46.7, -11.8), (3.4, 2.8, 2.8), "orcL")
    for s in (-1, 1): R.cube("head", (2.6 * s - 1.4, 47.3, -11.5), (2.8, 1.7, 0.9), "dark"); R.cube("head", (2.5 * s - 0.8, 47.5, -11.8), (1.6, 1.0, 0.7), "eye", rot=(0, 0, 8 * s), pivot=(2.5 * s, 48, -11.5)); R.tail([f"ear{(s + 1) // 2}_{j}" for j in range(2)], "head", (4.4 * s, 48.6, -5.4), (s, 0.25, 0.45), (2.6, 2.6), (2.8, 1.2), (1.1, 0.6), "orc"); R.cube("head", (4.6 * s - 0.4, 45.6, -5.4), (0.8, 2.2, 1.8), "gold"); R.cube("head", (2.9 * s - 1.1, 45.0, -11.6), (2.2, 1.0, 0.6), "bone", rot=(0, 0, -14 * s), pivot=(2.9 * s, 45.5, -11.4)); R.cube("head", (4.4 * s - 0.4, 49.0, -10), (0.9, 1.0, 5), "bone")
    R.cube("head", (-3.6, 44.9, -11.6), (7.2, 1.0, 4), "dark"); blob(R, "jaw", (0, 42.8, -9.0), (10, 4.4, 8.4), "orcL"); R.cube("jaw", (-3.8, 44.6, -12.5), (7.6, 0.6, 5), "dark"); [R.curve("jaw", (3.3 * s, 44.2, -12.6), (-4, 0, -6 * s), 3, 1.8, 1.7, 0.7, (2, 0, 7 * s), "tusk") for s in (-1, 1)]; [R.cube("jaw", (x - 0.5, 44.5, -12.9), (1.0, 1.1, 0.8), "tusk") for x in (-1.4, 0, 1.4)]; [round_(R, "jaw", (3.6 * s, 45.2, -12.5), 1.15, 0.8, "gold", "y") for s in (1,)]
    R.cube("head", (-2.4, 52.0, -8.6), (4.8, 1.6, 8), "hair"); round_(R, "head", (0, 53.6, -3.4), 1.7, 2.4, "gold", "y"); R.tail([f"knot{j}" for j in range(6)], "head", (0, 54.6, -3.2), (0, 0.5, 1), (3.2, 3.4, 3.4, 3.4, 3.2, 3.0), (3.4, 1.2), (2.6, 1.0), "hair", rest=[A(0, 1, 0.5), A(0, 0.2, 1), A(0, -0.6, 1), A(0, -1, 0.6), A(0, -1, 0.35), A(0, -1, 0.2)]); [R.tail([f"plait{i}_{j}" for j in range(3)], "jaw", (1.7 * s, 41, -11.2), (0, -1, -0.05), (2.4, 2.4, 2.2), (1.6, 1.0), (1.4, 0.9), "hair") for i, s in enumerate((-1, 1))]
    grow(R, 'neck', 1.16, (0, 42.5, -3.5), (0, 2.6, -3.4))
    for sd, s in (("r", -1), ("l", 1)):
        X = 12.5 * s; blob(R, f"arm_{sd}", (X, 40, 0), (10, 9.6, 10.4), "orc"); blob(R, f"arm_{sd}", (X, 33.6, 0), (7.6, 9.4, 8), "orc"); round_(R, f"arm_{sd}", (X, 36.4, 0), 4.7, 1.5, "leather"); b = R.bone(f"p2_paint_{sd}", f"arm_{sd}", (X, 40, 0)); [R.cube(b, (X - 5.1, 38.6 + 2.2 * q, -4), (10.2, 1.1, 8), "bone") for q in (0, 1)]; blob(R, f"fore_{sd}", (X, 28.4, 0), (7, 5, 7.2), "orcD"); blob(R, f"fore_{sd}", (X, 23.6, 0), (8.6, 9.4, 8.8), "orc"); round_(R, f"fore_{sd}", (X, 21.4, 0), 4.6, 5.0, "leather"); [round_(R, f"fore_{sd}", (X, y, 0), 4.95, 1.0, "gold") for y in (19.4, 23.4)]
        blob(R, f"hand_{sd}", (X, 16.8, 0), (6.0, 5.0, 7.6), "orc"); B.fingers(R, sd, "orc", 2.5, 2.8)
        x = 5.6 * s; blob(R, f"thigh_{sd}", (x, 14, 0), (8.6, 10.6, 9.4), "orcD"); blob(R, f"shin_{sd}", (x, 6, 0), (7.4, 9.6, 8), "orc"); round_(R, f"shin_{sd}", (x, 5, 0), 4.3, 5.4, "fur"); [round_(R, f"shin_{sd}", (x, y, 0), 4.6, 0.9, "rope") for y in (3.6, 6.4)]; R.cube(f"shin_{sd}", (x - 2.4, 7.4, -5.2), (4.8, 4.4, 2), "bone"); R.cube(f"foot_{sd}", (x - 3.8, 0, -7.2), (7.6, 3, 11.4), "leatherD"); R.cube(f"foot_{sd}", (x - 3.9, 0, -8.0), (7.8, 1.8, 2.4), "iron")
        b = R.bone(f"p1_stick_{sd}", f"hand_{sd}", (X, 13.4, 0)); y = 13.2; round_(R, b, (X, y, -8.5), 1.2, 27, "barkL", "z"); blob(R, b, (X, y, -23.5), (7.6, 7.6, 8.4), "leather"); [round_(R, b, (X, y, z), 3.6, 1.0, "rope", "z") for z in (-20.6, -26.2)]; R.tail([f"p1_tie{sd}_{j}" for j in range(3)], b, (X, y, 4.6), (0, -1, 0.3), (2.6, 2.6, 2.4), (1.8, 1.0), (0.4, 0.3), "cloth")
    return R, [[f"loin{i}_{j}" for j in range(4)] for i in range(6)] + [[f"knot{j}" for j in range(6)]] + [[f"plait{i}_{j}" for j in range(3)] for i in (0, 1)] + [[f"feather{i}_{j}" for j in range(3)] for i in (0, 1)] + [[f"p1_tie{s}_{j}" for j in range(3)] for s in "rl"] + [[f"ear{i}_{j}" for j in range(2)] for i in (0, 1)]

from heavymoves import MOVES, HOLD, WU                                     # noqa: E402
ALL = {"db_wolf_valley": (troll, TROLL, (2.1, 3.7)), "db_old_mine": (golem, GOLEM, (2.1, 3.5)), "db_orc_outpost": (orc, ORC, (2.0, 3.9))}
def clips(key, chains, R, only=None):
    B = ALL[key][1]; held = {"db_wolf_valley": {"r": (["tree"], -5), "l": ([], 0)}, "db_old_mine": {"r": (["pick"], -9), "l": ([], 0)}, "db_orc_outpost": {"r": (["p1_stick_r"], -2), "l": (["p1_stick_l"], -2)}}[key]; return {n: B.done(f(B), R, chains, held, n == "death") for n, f in MOVES[key].items() if only is None or n in only}
def write(rp, bp):
    o = {}
    for key, (make, B, box) in ALL.items():
        R, ch = make(); C = clips(key, ch, R); form = C.pop("changed"); o[key] = BB.write(rp, bp, key, R, C, HOLD, box, forms=form)
    return o
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; key = sys.argv[2]; os.makedirs(out, exist_ok=True); make, B, box = ALL[key]; R, ch = make(); png = f"{out}/{key}.png"; g = R.build("geometry.x", png, (15, 11))["minecraft:geometry"][0]; im = Image.open(png); print(key, len(R.bones), "bones", R.count, "cubes", round(R.used, 2)); C = clips(key, ch, R, ("idle", "changed"))
    def pic(p2, yaw, pitch=8, t=1.0):
        p = C["idle"].pose(t); pos = p.pop("pos", {}); hide = [b for b in R.bones if b.startswith("p1_" if p2 else "p2_")]
        if p2: q = C["changed"].pose(t); qp = q.pop("pos", {}); p = {k: tuple(np.add(p.get(k, (0, 0, 0)), q.get(k, (0, 0, 0)))) for k in {*p, *q}}; pos.update(qp)
        P, U, L = G.quads(g, p, pos, hide); return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(560, 600), scale=8.2, centre=(0, 27, 0), ss=1)
    G.cells([pic(0, 28), pic(0, 200, 14), pic(1, 28), pic(1, 330, 14)], 2).save(f"{out}/{key}_view.png")
