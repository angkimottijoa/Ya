"""Plain mobs made anew, the first lot: the meadow, the mushroom cave, the brook, the bandits' camp, the wolf valley, the old mine, the goblin cave, the spiders' nest (level 1 to 29)."""
import math
import numpy as np
from bosskit import A
from fieldkit import Man, Beast, Bug, Body, face, eyeball, aim, blob, round_, spire
L_R = (1, -1)
M = {}
def mob(f): M[f.__name__] = f; return f

# ================================================================ 초원
@mob
def green_slime():
    """It has eaten a wolf, and not finished."""
    R = Body({"jel": ((104, 124, 74), "jelly"), "jelD": ((72, 92, 60), "jelly"), "jelL": ((142, 156, 98), "jelly"), "skul": ((196, 186, 156), "bone"), "hole": ((34, 40, 26), "flesh2"), "rust": ((112, 76, 56), "iron"), "root": ((92, 72, 48), "wood"), "turf": ((88, 112, 54), "turf")}); R.need = (); R.bone("body", "root", (0, 0, 0)); b = "body"
    R.soft(b, (0, 0.7, 0), (15.4, 1.4, 14.6), "jelD"); R.soft(b, (0, 3.0, 0.2), (13.8, 4.4, 12.8), "jel"); R.soft(b, (0, 6.6, 0.4), (12.0, 4.2, 11.2), "jel"); R.soft(b, (0.3, 9.4, 0.7), (9.2, 2.6, 8.4), "jel"); R.soft(b, (0.5, 11.0, 0.9), (5.4, 1.4, 5.0), "jelL")
    for x, z, w, h in ((-7.2, -4.2, 2.6, 1.6), (6.6, -5.6, 3.0, 1.3), (7.4, 3.6, 2.4, 1.8), (-5.0, -7.2, 2.2, 1.0)): R.box(b, (x, h / 2, z), (w, h, w), "jelD")
    r = (16, -12, 7); p = (0.4, 5.4, -5.4); q = lambda c, s, k: R.box(b, (p[0] + c[0], p[1] + c[1], p[2] + c[2]), s, k, r, p)          # the skull, half out of it
    q((0, 1.0, 0), (5.6, 4.2, 4.4), "skul"); q((0, 0.0, -3.0), (3.4, 2.5, 3.6), "skul"); q((0, 0.9, -4.5), (1.5, 1.1, 0.8), "hole"); q((0, 2.9, -1.8), (4.2, 0.9, 1.4), "skul")
    for s in L_R: q((1.75 * s, 1.1, -2.2), (1.7, 1.6, 0.6), "hole"); q((1.3 * s, -1.9, -4.1), (0.8, 1.9, 0.8), "tooth"); q((0.5 * s, -1.5, -4.5), (0.6, 0.9, 0.6), "tooth"); q((2.9 * s, 0.1, -0.8), (0.8, 1.2, 2.6), "skul")
    R.box(b, (-3.8, 11.4, 2.6), (1.0, 8.4, 0.5), "rust", (14, 20, 24)); R.box(b, (-5.6, 15.0, 1.7), (3.4, 0.9, 1.0), "rust", (14, 20, 24)); R.box(b, (-6.2, 16.6, 1.3), (0.9, 2.6, 0.9), "strapD", (14, 20, 24))
    R.lock(b, (3.6, 9.8, 2.6), (0.5, 1, 0.3), 5.4, 0.9, 0.4, "root", (10, 0, 14), 3); R.lock(b, (4.6, 8.4, -1.0), (1, 0.5, -0.3), 4.0, 0.8, 0.3, "root", (0, 0, -16), 2); R.soft(b, (1.2, 11.9, 2.0), (3.4, 1.0, 3.0), "turf")
    return R
@mob
def horn_rabbit():
    """A hare, long and lean; the horn is black and it is used."""
    R = Beast({"fur": ((134, 112, 84), "pelt"), "furD": ((94, 78, 62), "pelt"), "furL": ((188, 174, 146), "pelt"), "horn": ((62, 54, 56), "thorn"), "ear": ((150, 104, 92), "flesh2"), "iris": ((158, 74, 40), "lit"), "nose": ((72, 50, 48), "flesh2")}, (0, 6.5, 1), (1.7, 6.0, -3.2, 3.0), (2.7, 6.6, 4.2, 3.0), (0, 9.6, -4.4), (0, 8.4, 7.4)); b, h = "body", "head"
    R.soft(b, (0, 7.6, -2.4), (5.4, 5.6, 6.0), "fur"); R.soft(b, (0, 8.2, 2.2), (6.2, 6.8, 7.6), "fur", (-7, 0, 0)); R.soft(b, (0, 5.4, 0.2), (4.6, 2.2, 8.4), "furL"); R.soft(b, (0, 9.2, -4.6), (4.2, 4.0, 3.4), "furL", (-24, 0, 0)); R.soft(b, (0, 11.2, 2.4), (3.4, 1.4, 7.0), "furD", (-7, 0, 0))
    R.soft(h, (0, 11.4, -6.6), (4.6, 4.6, 5.0), "fur"); R.soft(h, (0, 10.6, -9.4), (3.2, 3.0, 2.8), "fur", (10, 0, 0)); R.box(h, (0, 9.5, -9.2), (2.6, 1.2, 2.6), "furL"); R.box(h, (0, 11.2, -10.9), (1.1, 0.8, 0.5), "nose"); [R.box(h, (0.4 * s, 9.3, -10.5), (0.6, 1.1, 0.4), "tooth") for s in L_R]
    for s in L_R:
        eyeball(R, h, (2.2 * s, 12.1, -7.8), 1.5, lid="furD", out=s); R.box(h, (1.5 * s, 15.8, -4.0), (1.7, 5.6, 0.9), "furD", (-32, 0, 10 * s), (1.5 * s, 13.2, -5.0)); R.box(h, (1.5 * s, 20.0, -4.4), (1.3, 3.4, 0.7), "furD", (-34, 0, 12 * s), (1.5 * s, 13.2, -5.0)); R.box(h, (1.5 * s, 15.9, -4.5), (0.9, 4.6, 0.3), "ear", (-32, 0, 10 * s), (1.5 * s, 13.2, -5.0)); R.soft(h, (1.9 * s, 9.9, -6.0), (1.6, 2.6, 2.8), "furL")
        [R.box(h, (2.2 * s, 10.3 - 0.4 * i, -10.0), (2.6, 0.14, 0.14), "furL", (0, 16 * s, (10 - 14 * i) * s)) for i in range(2)]
    R.curve(h, (0, 13.0, -8.2), aim(0, 0.72, -0.9), 5, 2.2, 1.6, 0.35, (-8, 0, 0), "horn"); R.box(h, (0, 13.2, -7.9), (2.4, 1.0, 2.2), "furD", (-30, 0, 0))
    R.leg("f", "fur", "furD", "furL", 1.7, 2.2, 3, 1.9, 1.0); R.leg("b", "fur", "furD", "furL", 1.9, 3.1, 3, 2.0, 1.1, out=0.1); [R.box(f"leg_b{n}_jt", (2.7 * s, 0.3, 3.0), (1.8, 1.1, 5.0), "furL", (6, 0, 0)) for n, s in (("l", 1), ("r", -1))]
    R.soft("tail", (0, 9.2, 8.2), (2.4, 2.8, 2.0), "furL", (-20, 0, 0)); return R
@mob
def honey_bee():
    """As long as a forearm, and armed."""
    R = Body({"fuzz": ((156, 112, 52), "pelt"), "fuzzD": ((74, 52, 34), "pelt"), "bandY": ((168, 120, 48), "chitin"), "bandB": ((46, 36, 32), "chitin"), "leg": ((48, 36, 30), "chitin"), "eye": ((58, 34, 32), "chitin"), "web": ((172, 176, 160), "gauze"), "vein": ((84, 66, 50), "wood"), "sting": ((60, 44, 38), "thorn"), "pol": ((186, 144, 66), "pelt")}); R.need = (); b, h = "body", "head"
    R.bone(b, "root", (0, 12, 0)); R.bone(h, b, (0, 12.5, -3)); R.soft(b, (0, 12.8, -0.8), (5.4, 5.2, 5.2), "fuzz"); R.soft(b, (0, 13.2, -3.0), (4.4, 4.0, 1.8), "fuzzD"); R.box(b, (0, 11.9, 2.2), (2.0, 2.0, 1.6), "bandB"); R.bone("tail", b, (0, 11.8, 2.8))
    for i, (z, y, w, k) in enumerate(((3.9, 11.8, 4.4, "bandY"), (5.5, 11.4, 5.2, "bandB"), (7.1, 10.7, 5.4, "bandY"), (8.6, 9.8, 4.8, "bandB"), (9.9, 8.7, 3.8, "bandY"), (10.9, 7.6, 2.6, "bandB"))): R.soft("tail", (0, y, z), (w, w * 0.94, 1.9), k, (-10 - 10 * i, 0, 0))
    R.curve("tail", (0, 7.0, 11.4), aim(0, -0.9, 0.3), 3, 1.5, 0.9, 0.25, (-12, 0, 0), "sting")
    R.soft(h, (0, 12.6, -4.6), (3.8, 3.8, 2.4), "fuzzD"); R.box(h, (0, 11.5, -5.9), (2.0, 2.4, 1.0), "bandY", (14, 0, 0)); [(R.soft(h, (1.75 * s, 13.0, -5.1), (1.5, 2.9, 2.5), "eye", (0, -18 * s, 10 * s)), R.lock(h, (0.8 * s, 14.3, -5.5), (0.5 * s, 0.6, -1), 3.8, 0.6, 0.5, "leg", (58, 0, 0), 2), R.curve(h, (0.7 * s, 10.5, -6.0), aim(0.3 * s, -1, -0.4), 2, 1.1, 0.7, 0.4, (0, 0, 40 * s), "sting")) for s in L_R]
    for sd, s in (("l", 1), ("r", -1)):
        w = R.bone(f"wing_{sd}", b, (1.8 * s, 15, -1)); R.box(w, (6.2 * s, 15.3, -0.3), (9.2, 0.12, 3.6), "web", (0, 9 * s, 6 * s), (1.8 * s, 15, -1)); R.box(w, (4.6 * s, 15.2, 2.6), (6.0, 0.12, 2.6), "web", (0, -16 * s, 6 * s), (1.8 * s, 15, -1)); R.box(w, (6.0 * s, 15.4, -2.1), (9.0, 0.4, 0.4), "vein", (0, 9 * s, 6 * s), (1.8 * s, 15, -1))
        g = R.bone(f"leg_{sd}", b, (1.5 * s, 10.4, 0)); [(R.lock(g, (1.5 * s, 10.8, -2 + 2 * i), (1, -0.4, -0.7 + 0.7 * i), 2.6, 0.8, 0.7, "leg", n=1), R.lock(g, (3.7 * s, 9.9, -3.5 + 3.5 * i), (0.25, -1, 0.3 * i), 3.4, 0.7, 0.35, "leg", (0, 0, 0), 2)) for i in range(3)]; R.soft(g, (3.9 * s, 8.6, 3.6), (1.3, 2.2, 1.5), "pol")
    return R

# ================================================================ 버섯굴
@mob
def shroom():
    """The cap sits low over its eyes; roots for feet."""
    R = Man({"stip": ((176, 160, 130), "pelt"), "stipD": ((124, 106, 84), "pelt"), "cap": ((122, 52, 44), "flesh2"), "capD": ((88, 38, 38), "flesh2"), "wart": ((206, 192, 162), "flesh2"), "gill": ((186, 158, 124), "quill"), "hole": ((34, 24, 26), "flesh2"), "iris": ((214, 160, 74), "lit"), "moss": ((88, 104, 56), "turf"), "shelf": ((142, 94, 58), "bark")}, hip=3.4, hx=1.7, sh=9.0, sx=3.5, arm=(2.8, 2.6), neck=10.4, nz=0); b, h = "body", "head"
    R.soft(b, (0, 4.4, 0), (6.8, 3.6, 6.2), "stipD"); R.soft(b, (0, 7.8, 0), (5.6, 5.6, 5.0), "stip"); R.soft(b, (0, 9.9, 0), (7.6, 0.9, 7.0), "wart", (4, 0, 3)); [R.lock(b, (3.1 * math.cos(a), 9.8, 2.9 * math.sin(a)), (math.cos(a), -2, math.sin(a)), 2.0, 1.5, 0.9, "wart", n=1, t=0.4) for a in np.linspace(0.4, 5.9, 7)]
    R.box(b, (2.9, 6.4, 1.6), (2.4, 0.9, 2.8), "shelf", (0, 20, -8)); R.box(b, (2.7, 4.7, 2.2), (1.8, 0.8, 2.2), "shelf", (0, 30, -8)); R.soft(b, (-1.2, 3.4, 2.6), (3.4, 1.4, 1.8), "moss")
    R.soft(h, (0, 11.8, 0), (4.8, 3.2, 4.4), "stip"); [(R.box(h, (1.2 * s, 11.7, -2.3), (1.5, 1.2, 0.5), "hole", (0, 0, -10 * s)), R.box(h, (1.2 * s, 11.7, -2.5), (0.7, 0.6, 0.4), "iris")) for s in L_R]; R.box(h, (0, 10.3, -2.35), (2.2, 0.5, 0.4), "hole")
    R.soft(h, (0, 13.3, 0), (11.6, 0.8, 11.2), "gill"); r = (7, 0, -5); p = (0, 13.6, 0); [R.soft(h, (x, y, z), (w, q, w * 0.97), k, r, p) for x, y, z, w, q, k in ((0, 14.3, 0, 14.6, 1.7, "cap"), (0, 15.8, 0.1, 12.6, 1.8, "cap"), (0.2, 17.2, 0.3, 9.2, 1.5, "cap"), (0.3, 18.2, 0.4, 5.0, 1.0, "capD"))]
    for x, y, z, w in ((-4.6, 15.9, -5.2, 2.2), (1.8, 16.8, -4.9, 1.7), (5.8, 15.6, -2.6, 1.9), (-5.9, 15.8, 1.6, 1.8), (-2.0, 18.0, -1.8, 2.0), (3.4, 17.8, 1.8, 1.7), (1.0, 15.7, 6.2, 2.2), (-3.6, 17.1, 3.6, 1.5)): R.box(h, (x, y, z), (w, 1.0, w), "wart", r, p)
    for s in L_R: R.lock(h, (5.9 * s, 13.2, -3.4 + s), (0.2 * s, -1, 0), 2.6, 1.0, 0.4, "capD", n=2, t=0.4)
    R.arms("stip", "stip", "stipD", 1.9)
    for sd, s in (("l", 1), ("r", -1)): g, j = f"leg_{sd}", f"leg_{sd}_jt"; R.soft(g, (1.7 * s, 2.9, 0), (2.8, 2.6, 2.9), "stipD"); R.soft(j, (1.7 * s, 1.0, -0.4), (3.0, 2.0, 3.8), "stipD"); [R.lock(j, (1.7 * s + 0.9 * i, 0.9, -2.0 + 0.2 * abs(i)), (0.5 * i, -0.2, -1), 1.9, 0.9, 0.4, "stipD", n=1) for i in (-1, 0, 1)]
    return R
@mob
def spore_beetle():
    """The shell has cracked, and something has taken root in the crack."""
    R = Bug({"sh": ((72, 54, 76), "chitin"), "shD": ((48, 38, 52), "chitin"), "under": ((96, 78, 70), "chitin"), "leg": ((52, 42, 50), "chitin"), "cap": ((150, 104, 128), "flesh2"), "capD": ((112, 74, 100), "flesh2"), "stalk": ((190, 176, 156), "flesh2"), "gl": ((206, 170, 196), "lit"), "iris": ((196, 150, 88), "lit"), "moss": ((96, 100, 62), "turf")}, (0, 4.5, 0), (0, 5, -4.6)); b, h = "body", "head"
    R.soft(b, (0, 4.2, 1.4), (7.6, 2.4, 10.6), "under"); R.soft(b, (0, 6.0, -3.2), (7.8, 3.6, 3.6), "shD", (8, 0, 0)); R.soft(b, (0, 7.5, -3.2), (4.8, 1.2, 2.6), "sh", (8, 0, 0))
    for s in L_R: R.soft(b, (2.25 * s, 6.2, 2.6), (4.4, 3.8, 9.4), "sh", (-3, 3 * s, -7 * s)); R.soft(b, (1.9 * s, 8.2, 2.2), (3.0, 1.1, 7.0), "sh", (-3, 3 * s, -9 * s)); R.box(b, (4.5 * s, 4.8, 2.4), (0.8, 1.5, 9.4), "shD", (-3, 3 * s, 10 * s))
    R.soft(b, (0, 8.4, 2.6), (1.8, 1.0, 7.4), "moss")
    for x, z, t, w, tx, tz in ((0.2, 0.6, 4.6, 4.2, -0.2, 0.1), (-1.2, 3.4, 3.2, 3.2, -0.5, 0.2), (1.5, 4.4, 2.4, 2.6, 0.6, 0.3), (1.7, -0.6, 1.6, 1.8, 0.6, -0.3), (-1.8, 6.0, 1.3, 1.6, -0.4, 0.6)):
        e = R.spar(b, (x, 8.0, z), aim(tx, 1, tz), t, w * 0.27, "stalk"); R.soft(b, (e[0], e[1] + 0.1, e[2]), (w, 0.9, w), "capD"); R.soft(b, (e[0], e[1] + 0.8, e[2]), (w * 0.72, 0.9, w * 0.72), "cap"); w > 3 and R.box(b, (e[0], e[1] - 0.5, e[2]), (w * 0.5, 0.4, w * 0.5), "gl")
    R.soft(h, (0, 5.2, -6.0), (4.8, 3.2, 3.2), "shD"); R.soft(h, (0, 6.5, -5.8), (3.2, 0.9, 2.4), "sh")
    for s in L_R: eyeball(R, h, (2.3 * s, 5.5, -6.6), 1.2, out=s); R.curve(h, (1.2 * s, 4.7, -7.3), aim(0.9 * s, 0.15, -1), 4, 1.9, 1.3, 0.5, (0, 0, -22 * s), "sh"); R.lock(h, (2.9 * s, 5.2, -8.9), (-0.8 * s, 0.1, -0.4), 1.2, 0.7, 0.3, "sh", n=1); R.lock(h, (1.6 * s, 6.2, -7.0), (0.9 * s, 0.9, -0.8), 3.2, 0.5, 0.6, "leg", (0, 0, 30 * s), 2)
    for i, z in enumerate((-2.8, 0.6, 4.0)): R.leg(i + 1, (3.0, 4.4, z), (6.4, 6.3, z - 1.4 + 1.6 * i), (7.8, 0, z - 2.4 + 2.6 * i), "leg", "leg", (1.5, 0.7), "shD", "shD")
    return R
def goblin(pal, skin="sk", iris=(206, 160, 52), hip=6.0, hx=1.9, sh=11.6, sx=4.0, arm=(3.9, 3.8), neck=11.4, nz=-1.6, size=(6.6, 5.6, 6.0), ear=6.2, nose=4.2, chest=(6.6, 4.8), waist=(6.2, 4.6), cloth="jer", leg="trs", w=2.3, foot=None, sleeve=None, fore=None, old=False, scar=False, belt="strap", tusk=False):
    """One of that people: bent, all nose and ears, hands nearly to the ground."""
    P = {"sk": ((104, 118, 62), "flesh2"), "skD": ((78, 92, 52), "flesh2"), "skE": ((138, 108, 84), "flesh2"), "jer": ((94, 70, 48), "leather"), "trs": ((72, 58, 46), "linen"), **pal}; R = Man(P, hip, hx, sh, sx, arm, neck, nz); b, h = "body", "head"
    R.legs(leg, "sk" if foot is None else leg, w, "sk" if foot is None else foot, fw=2.5, toe=1.3, fh=1.5, bare=foot is None, splay=14); R.torso(cloth, chest, waist, belt); R.soft(b, (0, sh - 0.6, 1.0), (chest[0] * 0.8, 3.0, 3.4), cloth, (20, 0, 0)); R.arms(sleeve or "sk", fore or "sk", "skD", w * 0.92, hw=2.3)
    c = P[skin][0]; f = face(c, iris, tuple(v * 0.52 for v in c), eye=0.40, wide=0.44, mouth=0.84, glow=True, old=old, scar=scar); mid, F = R.skull(f, "sk", size, nose=None, ears=False); y = mid[1]
    R.curve(h, (0, y + 0.3, F + 0.3), aim(0, -0.16, -1), 3, nose / 2.6, 1.7, 0.8, (-17, 0, 0), "sk"); R.box(h, (0, y + 1.0, F - 0.1), (1.5, 1.4, 1.0), "sk"); R.box(h, (0, neck + 0.9, F + 1.4), (size[0] * 0.66, 1.7, size[2] * 0.56), "sk"); R.box(h, (0, neck + 0.5, F + 0.2), (1.8, 1.2, 0.9), "skD")
    for s in L_R:
        R.box(h, (size[0] * 0.24 * s, y + 1.25, F - 0.2), (2.3, 0.9, 1.0), "skD", (0, 0, -15 * s)); p = (s * (size[0] / 2 - 0.3), y + 0.3, nz + 0.2); R.box(h, (p[0] + s * ear * 0.20, p[1] + ear * 0.04, p[2] + 0.3), (ear * 0.44, 2.9, 0.8), "sk", (0, -24 * s, -14 * s), p); R.box(h, (p[0] + s * ear * 0.56, p[1] + ear * 0.06, p[2] + 0.5), (ear * 0.42, 2.0, 0.7), "sk", (0, -24 * s, -14 * s), p); R.box(h, (p[0] + s * ear * 0.90, p[1] + ear * 0.10, p[2] + 0.7), (ear * 0.34, 1.0, 0.6), "skD", (0, -24 * s, -14 * s), p); R.box(h, (p[0] + s * ear * 0.36, p[1] + 0.2, p[2] - 0.16), (ear * 0.56, 1.3, 0.3), "skE", (0, -24 * s, -14 * s), p)
        R.box(h, (1.2 * s, neck + 1.9, F - 0.1), (0.6, 1.3, 0.5), "tooth", (0, 0, 8 * s))
    R.y, R.F, R.size_ = y, F, size; return R
@mob
def shroom_goblin():
    """He wears his house on his head."""
    R = goblin({"cap": ((126, 56, 46), "flesh2"), "capD": ((92, 42, 40), "flesh2"), "wart": ((204, 190, 158), "flesh2"), "gill": ((184, 158, 126), "quill"), "jer": ((100, 92, 62), "linen"), "trs": ((78, 62, 48), "linen"), "stalk": ((188, 174, 148), "flesh2"), "sk": ((112, 120, 74), "flesh2"), "moss": ((90, 106, 58), "turf")}); b, h, y = "body", "head", R.y; r = (-8, 0, 6); p = (0, y + 2, R.nz); z = R.nz + 0.4
    R.soft(h, (0, y + 2.6, z), (10.6, 0.7, 10.2), "gill", r, p); [R.soft(h, (0, y + q, z + 0.2), (w, t, w * 0.96), k, r, p) for q, w, t, k in ((3.5, 13.0, 1.6, "cap"), (4.9, 10.8, 1.6, "cap"), (6.2, 7.2, 1.4, "cap"), (7.2, 3.6, 1.0, "capD"))]; [R.box(h, (x, y + q, z + zz), (w, 0.9, w), "wart", r, p) for x, q, zz, w in ((-3.8, 4.9, -4.6, 1.9), (2.2, 5.9, -4.0, 1.5), (5.2, 4.5, -2.0, 1.7), (-5.1, 4.7, 1.6, 1.6), (0.6, 6.9, -1.6, 1.6), (3.4, 5.9, 2.8, 1.8), (-1.4, 4.9, 5.2, 1.8))]
    R.soft(b, (0, 11.9, 0.2), (7.4, 1.6, 6.0), "moss"); R.box(b, (-2.6, 5.4, -2.6), (2.2, 2.4, 1.2), "strapD"); [(R.box(b, (-3.1 + i, 7.0, -2.8), (0.5, 1.2, 0.5), "stalk"), R.box(b, (-3.1 + i, 7.8, -2.8), (1.1, 0.6, 1.1), "cap")) for i in (0, 1.1)]; R.soft(b, (0, 4.6, 0), (6.6, 2.4, 5.0), "jer")
    x, yy, zz = R.hand(-1); w = "weapon"; R.box(w, (x, yy, zz - 1.6), (1.0, 1.0, 8.0), "wood"); R.soft(w, (x, yy, zz - 6.6), (3.0, 3.0, 3.0), "wood", (0, 0, 20)); [R.lock(w, (x, yy, zz - 6.6), d, 2.7, 0.7, 0.25, "tooth", n=1) for d in ((1, 0.3, -0.3), (-1, 0.5, -0.2), (0.2, 1, -0.4), (0.1, -1, -0.5), (0, 0.1, -1))]; return R

# ================================================================ 개울
@mob
def river_crab():
    """Flat, wet and quick; river weed on his back, and one claw much the greater."""
    R = Bug({"sh": ((84, 98, 104), "chitin"), "shD": ((58, 70, 78), "chitin"), "bel": ((172, 148, 118), "chitin"), "cl": ((140, 84, 58), "chitin"), "clD": ((98, 58, 46), "chitin"), "leg": ((116, 78, 60), "chitin"), "weed": ((78, 98, 60), "hair"), "stone": ((116, 114, 106), "rock"), "iris": ((26, 22, 24), "chitin")}, (0, 5, 0), (0, 6, -4.6)); b, h = "body", "head"
    R.soft(b, (0, 4.6, 0.4), (11.2, 2.4, 8.4), "bel"); R.soft(b, (0, 6.2, 0.2), (13.6, 2.2, 9.6), "sh"); R.soft(b, (0, 7.7, 0.6), (10.4, 1.4, 7.4), "sh"); R.soft(b, (0, 8.6, 0.9), (6.0, 0.8, 4.6), "shD")
    for s in L_R: [R.lock(b, (s * (6.2 + 0.2 * i), 6.3, -2.8 + 2.4 * i), (s, 0.25, -0.5 + 0.2 * i), 1.8, 1.2, 0.4, "shD", n=1) for i in range(3)]; [R.lock(b, (1.6 * s + 1.6 * s * i, 6.3, -4.4), (0.2 * s, 0.1, -1), 1.3, 1.2, 0.5, "sh", n=1) for i in range(2)]; R.soft(b, (3.4 * s, 8.3, -1.6), (2.0, 0.9, 1.8), "sh")
    R.soft(b, (-2.6, 9.0, 2.0), (3.6, 1.7, 3.0), "stone", (0, 24, 6)); [R.lock(b, (-2.8 + 1.4 * i, 9.0, 3.4), (0.2 * i - 0.2, -0.1, 1), 4.6, 1.5, 0.6, "weed", (22, 0, 0), 3, 0.3) for i in range(4)]
    R.soft(h, (0, 5.2, -4.6), (4.6, 2.0, 1.4), "bel"); [(R.lock(h, (1.3 * s, 6.5, -4.4), (0.2 * s, 1, -0.3), 2.2, 0.8, 0.8, "shD", n=1), R.box(h, (1.8 * s, 9.0, -5.1), (1.3, 1.4, 1.3), "iris"), R.box(h, (0.9 * s, 4.1, -5.2), (1.4, 1.5, 0.8), "clD", (20, 0, 10 * s)), R.lock(h, (0.5 * s, 6.0, -5.2), (0.6 * s, 0.4, -1), 2.4, 0.35, 0.2, "cl", n=1)) for s in L_R]
    for sd, s, k in (("l", 1, 0.74), ("r", -1, 1.2)):
        c = R.bone(f"claw_{sd}", b, (5.2 * s, 5, -3)); e = R.spar(c, (5.2 * s, 5, -3), aim(0.9 * s, 0.1, -0.6), 3.8 * (0.5 + k / 2), 2.0 * k, "cl"); m = (e[0] - 0.3 * s, e[1] + 0.2, e[2] - 2.2 * k); R.soft(c, m, (4.0 * k, 3.8 * k, 5.2 * k), "cl", (0, -16 * s, 0)); R.soft(c, (m[0], m[1] + 1.6 * k, m[2]), (2.6 * k, 1.2 * k, 3.6 * k), "clD", (0, -16 * s, 0))
        R.curve(c, (m[0] + 0.9 * k * s, m[1] + 0.6 * k, m[2] - 2.0 * k), aim(0.1 * s, 0.28, -1), 3, 1.9 * k, 1.9 * k, 0.7 * k, (0, 0, 9 * s), "clD"); R.curve(c, (m[0] - 1.1 * k * s, m[1] - 0.7 * k, m[2] - 2.0 * k), aim(-0.1 * s, -0.1, -1), 3, 1.6 * k, 1.5 * k, 0.6 * k, (0, 0, -6 * s), "cl"); [R.box(c, (m[0], m[1] + 0.1, m[2] - (2.9 + 1.0 * i) * k), (0.6 * k, 0.9 * k, 0.5 * k), "tooth") for i in range(2)]
    for i in range(4): z = -1.8 + 2.0 * i; R.leg(i + 1, (5.6, 5.2, z), (9.6 - 0.4 * abs(i - 1), 8.2, z - 1.0 + 1.1 * i), (12.4 - 0.6 * abs(i - 1), 0, z - 1.8 + 1.9 * i), "leg", "leg", (1.5, 0.6), "clD")
    return R
@mob
def moss_turtle():
    """An islet that gets up: moss, a flat stone, a young pine bent by the wind."""
    R = Beast({"sk": ((98, 104, 76), "scales"), "skD": ((72, 78, 60), "scales"), "sh": ((92, 74, 52), "scute"), "shD": ((66, 54, 42), "scute"), "bel": ((166, 148, 104), "belly"), "moss": ((90, 108, 54), "turf"), "stone": ((124, 122, 114), "rock"), "bark": ((92, 70, 52), "bark"), "pine": ((62, 84, 58), "pelt"), "pineL": ((88, 108, 66), "pelt"), "beak": ((120, 102, 70), "bone"), "iris": ((190, 140, 56), "lit")}, (0, 4.6, 0), (4.6, 4.6, -4.8, 2.4), (4.4, 4.6, 4.8, 2.4), (0, 5.4, -7.0), (0, 4, 6.8)); b, h = "body", "head"
    R.soft(b, (0, 3.6, 0), (9.6, 1.8, 12.6), "bel"); R.soft(b, (0, 5.3, 0), (13.4, 1.9, 15.2), "shD"); R.soft(b, (0, 7.3, 0.1), (11.8, 2.6, 13.2), "sh"); R.soft(b, (0, 9.4, 0.3), (9.0, 2.0, 10.0), "sh"); R.soft(b, (0, 10.8, 0.5), (5.6, 1.2, 6.6), "moss")
    for s in L_R: [R.box(b, (5.9 * s, 6.5, -4.6 + 3.1 * i), (1.5, 1.9, 2.6), "sh", (0, 0, 24 * s)) for i in range(4)]; R.soft(b, (4.3 * s, 8.9, -2.2 + 2.6 * s), (3.6, 1.0, 4.4), "moss", (0, 0, -20 * s))
    for i, z in enumerate((-4.6, -1.5, 4.8)): R.box(b, (0, 9.6 + 0.6 * (i == 1) * 2, z), (2.4, 1.8, 2.2), "shD", (10 * (i - 1), 0, 0))
    R.soft(b, (-2.3, 11.4, 2.4), (3.6, 2.0, 3.0), "stone", (0, 20, 8)); R.soft(b, (-3.3, 10.8, -0.4), (1.9, 1.4, 1.8), "stone", (0, -14, 0))
    p, r = R.curve(b, (1.2, 10.8, 1.0), aim(0.25, 1, 0.1), 4, 2.0, 1.4, 0.7, (0, 0, 15), "bark"); [R.soft(b, c, (w, 1.1, w * 0.84), k, (0, 0, t)) for c, w, k, t in (((4.2, 16.2, 1.0), 5.4, "pine", -6), ((4.4, 17.0, 1.0), 3.4, "pineL", -6), ((1.4, 14.8, 2.4), 3.6, "pine", 6), ((1.3, 15.5, 2.4), 2.2, "pineL", 6), ((3.6, 14.2, -1.0), 3.0, "pine", -4))]
    R.soft(h, (0, 6.0, -8.2), (3.8, 3.6, 4.0), "skD", (-14, 0, 0)); R.soft(h, (0, 7.0, -11.4), (4.8, 4.2, 4.8), "sk"); R.soft(h, (0, 6.6, -14.0), (3.2, 2.9, 2.0), "sk"); R.box(h, (0, 6.9, -15.1), (2.4, 2.0, 0.9), "beak", (10, 0, 0)); R.box(h, (0, 5.6, -15.0), (1.2, 1.2, 0.8), "beak", (20, 0, 0)); R.box(h, (0, 4.9, -12.0), (3.4, 0.9, 4.6), "bel"); [(eyeball(R, h, (2.2 * s, 7.9, -12.7), 1.3, lid="skD", out=s), R.soft(h, (1.6 * s, 9.2, -11.4), (1.6, 0.8, 3.0), "skD")) for s in L_R]
    R.leg("f", "sk", "skD", "skD", 2.9, 3.4, 4, 3.3, 1.2, out=0.4); R.leg("b", "sk", "skD", "skD", 2.9, 3.4, 4, 3.2, 1.2, out=0.4); R.curve("tail", (0, 4.2, 6.6), aim(0, -0.25, 1), 3, 1.6, 1.6, 0.5, (8, 0, 0), "skD"); return R
@mob
def brown_bear():
    """The hump, the long claws, the small eyes; old cuts about the muzzle."""
    R = Beast({"fur": ((108, 78, 54), "pelt"), "furD": ((74, 54, 42), "pelt"), "furL": ((142, 108, 74), "pelt"), "muz": ((150, 118, 84), "pelt"), "nose": ((40, 32, 32), "flesh2"), "iris": ((176, 116, 44), "lit"), "gum": ((110, 52, 48), "flesh2"), "scar": ((158, 112, 96), "flesh2"), "claw": ((58, 50, 46), "thorn")}, (0, 10, 0), (4.2, 10.0, -6.2, 4.8), (4.0, 9.6, 6.6, 4.8), (0, 12.6, -10.0), (0, 13, 10.4)); b, h = "body", "head"
    R.soft(b, (0, 11.6, -4.8), (12.6, 10.6, 9.0), "fur"); R.soft(b, (0, 16.8, -4.0), (8.0, 3.4, 7.0), "furL", (-6, 0, 0)); R.soft(b, (0, 11.2, 2.4), (11.8, 9.6, 8.4), "fur"); R.soft(b, (0, 11.4, 7.2), (11.4, 9.4, 7.0), "fur"); R.soft(b, (0, 7.4, 0), (8.4, 2.6, 13.0), "furD"); R.soft(b, (0, 12.6, -9.6), (8.8, 8.4, 4.4), "furD", (10, 0, 0)); R.soft(b, (0, 15.8, 4.6), (6.4, 1.8, 9.4), "furD", (4, 0, 0))
    [R.lock(b, (x, 7.6, -9.8), (0.1 * x, -1, -0.3), 2.8, 2.4, 1.2, "furD", n=2, t=1.2) for x in (-2.6, 0, 2.6)]
    R.soft(h, (0, 13.4, -12.6), (8.0, 7.2, 6.4), "fur"); R.soft(h, (0, 12.0, -16.6), (4.6, 3.8, 4.8), "muz"); R.box(h, (0, 14.0, -16.0), (3.0, 1.8, 4.8), "furL", (12, 0, 0)); R.box(h, (0, 13.0, -19.0), (2.5, 1.7, 1.2), "nose"); R.box(h, (0, 10.1, -16.0), (3.4, 1.1, 4.4), "muz", (6, 0, 0)); R.box(h, (0, 10.6, -18.0), (2.6, 0.6, 1.4), "gum")
    for s in L_R: eyeball(R, h, (2.5 * s, 14.3, -15.5), 1.3, lid="furD", out=s); R.box(h, (2.2 * s, 15.6, -15.2), (2.8, 1.1, 1.4), "furL", (0, 0, -12 * s)); R.soft(h, (3.4 * s, 17.4, -11.4), (2.9, 2.9, 1.6), "furD", (0, 0, -12 * s)); R.box(h, (3.4 * s, 17.3, -12.2), (1.5, 1.6, 0.4), "muz", (0, 0, -12 * s)); R.soft(h, (4.0 * s, 11.4, -11.6), (2.2, 5.0, 4.4), "furL", (0, 0, -8 * s)); R.box(h, (1.5 * s, 10.7, -18.2), (0.8, 1.6, 0.8), "tooth", (0, 0, 4 * s)); R.soft(b, (5.2 * s, 13.6, -5.8), (4.0, 6.0, 6.0), "furL", (0, 0, 8 * s))
    [R.box(h, (1.2 + 0.9 * i, 13.6 - 0.3 * i, -18.2 + 0.9 * i), (0.35, 2.4, 0.5), "scar", (12, 0, -24)) for i in range(2)]
    R.leg("f", "fur", "furD", "furD", 4.2, 5.4, 5, 5.0, 1.9, out=0.5); R.leg("b", "fur", "furD", "furD", 4.2, 5.8, 5, 4.6, 1.8, out=0.4); [R.lock(f"leg_f{n}_jt", (4.2 * s + 0.9 * i, 0.9, -9.6), (0, -0.25, -1), 2.0, 0.8, 0.35, "claw", n=1) for n, s in (("l", 1), ("r", -1)) for i in (-2, -1, 0, 1, 2)]; R.soft("tail", (0, 13.0, 11.0), (2.8, 2.6, 2.0), "furD"); return R

# ================================================================ 산적
SKIN = (168, 124, 94)
def rogue(pal, skin=SKIN, **k):
    R = Man({"skin": (skin, "flesh2"), "skinD": (tuple(v * 0.78 for v in skin), "flesh2"), **pal}, hip=12.4, hx=2.2, sh=22.2, sx=5.9, arm=(5.6, 5.2), neck=23.2, nz=-0.7); return R
def straps(R, k="strap", w=1.5, z=-2.95, tilt=40, y=17.8): R.box("body", (0, y, z), (w, 11.6, 0.6), k, (0, 0, tilt)); R.box("body", (0, y, -z), (w, 11.6, 0.6), k, (0, 0, -tilt))
def skirt(R, kind, y, L, w=3.0, wd=(8.2, 5.0), t=0.7, spread=8, gaps=()):
    """Short tails of a coat about the hips, each leaning out a little."""
    W, Dp = wd
    for i, (x, z, ax) in enumerate([(W * 0.26 * s, -Dp / 2, "f") for s in L_R] + [(W * 0.26 * s, Dp / 2, "k") for s in L_R] + [(W / 2 * s, 0, "s") for s in L_R]):
        if i in gaps: continue
        sgn = 1 if x > 0 else -1; r = {"f": (spread, 0, 4 * sgn), "k": (-spread, 0, 4 * sgn), "s": (0, 0, spread * sgn)}[ax]; q = (W * 0.50, L, t) if ax != "s" else (t, L, Dp * 0.94); R.box("body", (x, y - L / 2, z), q, kind, r, (x, y, z), grad=(0, 1.1))
@mob
def bandit():
    """A big man gone to seed: quilted coat, wolf skin on one shoulder, a cleaver that was a farm tool."""
    R = rogue({"coat": ((112, 62, 48), "linen"), "coatD": ((78, 48, 42), "linen"), "trs": ((78, 70, 62), "linen"), "wrap": ((156, 138, 108), "rope"), "fur": ((116, 100, 82), "pelt"), "furD": ((82, 70, 60), "pelt"), "hair": ((52, 40, 34), "hair"), "band": ((132, 48, 42), "linen")}); b, h = "body", "head"
    R.legs("trs", "wrap", 4.1, "boot", cuff="strapD"); R.torso("coat", (9.8, 6.0), (8.6, 5.6), "band", None); R.box(b, (0, 18.8, -3.0), (2.6, 7.0, 0.8), "skin"); [R.box(b, (1.9 * s, 18.4, -3.1), (1.7, 8.0, 0.9), "coatD", (0, 0, 8 * s)) for s in L_R]; skirt(R, "coat", 12.8, 5.6, wd=(8.8, 5.8)); R.box(b, (2.4, 10.6, -3.5), (1.7, 4.6, 0.6), "band", (-4, 0, 8), grad=(0, 1.1)); R.arms("coat", "skin", "skin", 3.3, cuff="wrap", puff=1.12)
    R.soft(b, (4.9, 22.8, -0.2), (6.0, 3.0, 6.8), "fur", (0, 0, -18)); [R.lock(b, (2.6 + 1.6 * i, 21.9 - 0.5 * i, -3.3), (0.25, -1, -0.2), 3.4, 2.0, 0.9, "furD" if i % 2 else "fur", n=2, t=0.9) for i in range(4)]; straps(R, tilt=-40); R.box(b, (-3.6, 11.0, -3.1), (2.6, 2.8, 1.6), "strapD"); R.box(b, (-3.6, 12.0, -3.5), (2.8, 1.0, 1.4), "strap")
    c, F = R.skull(face(SKIN, (58, 42, 30), (44, 32, 26), stubble=(74, 58, 50), scar=True, mouth=0.72), brow="hair", jaw="skin"); y = c[1]; R.soft(h, (0, y + 2.5, c[2] + 0.1), (7.9, 2.0, 7.7), "band", (-4, 0, 0)); R.box(h, (3.2, y + 1.8, c[2] + 4.2), (1.5, 1.5, 1.2), "band"); [R.lock(h, (3.2 + 0.5 * i, y + 1.4, c[2] + 4.6), (0.2 + 0.3 * i, -1, 0.35), 4.0, 1.3, 1.0, "band", n=2, t=0.35) for i in range(2)]
    R.soft(h, (0, y + 4.0, c[2] + 0.4), (7.8, 2.0, 7.4), "hair"); R.soft(h, (0.6, y + 5.1, c[2] + 0.9), (5.4, 1.0, 5.4), "hair"); R.soft(h, (0, y + 0.3, c[2] + 3.0), (7.4, 4.6, 1.8), "hair"); [R.box(h, (3.5 * s, y + 0.4, c[2] + 0.2), (0.8, 3.0, 1.6), "hair") for s in L_R]; [R.lock(h, (x, y - 2.7, F - 0.2), (0.12 * x, -1, -0.25), 3.0, 1.7, 0.7, "hair", n=2, t=0.9) for x in (-1.9, -0.6, 0.7, 1.9)]; R.box(h, (0, y - 1.3, F - 0.35), (3.4, 0.8, 0.7), "hair")
    x, yy, z = R.hand(-1); w = "weapon"; R.box(w, (x, yy, z + 0.4), (1.1, 1.3, 7.0), "wood"); R.box(w, (x, yy, z + 4.2), (1.4, 1.6, 1.0), "iron"); R.box(w, (x, yy + 0.2, z - 3.4), (1.4, 2.4, 1.0), "iron"); R.box(w, (x, yy - 0.7, z - 8.0), (0.7, 4.0, 8.6), "steel"); R.box(w, (x, yy + 0.6, z - 13.0), (0.7, 2.0, 1.8), "steel", (-26, 0, 0)); R.box(w, (x, yy - 2.9, z - 8.2), (0.45, 0.8, 8.2), "blade"); return R
@mob
def bandit_archer():
    """Lean, hooded, a longbow on his left and a cloth over his mouth."""
    sk = (158, 118, 90); R = rogue({"coat": ((84, 88, 62), "linen"), "coatD": ((58, 62, 50), "linen"), "trs": ((88, 72, 56), "linen"), "hood": ((66, 72, 52), "linen"), "hoodD": ((44, 48, 40), "linen"), "mask": ((116, 84, 62), "linen"), "fl": ((176, 168, 146), "quill"), "fl2": ((134, 60, 48), "quill"), "hair": ((70, 50, 36), "hair")}, sk); b, h = "body", "head"
    R.legs("trs", "strap", 3.6, "boot", cuff="strapD"); R.torso("coat", (8.4, 5.0), (7.0, 4.6)); skirt(R, "coat", 13.0, 6.6, wd=(7.4, 4.9)); R.arms("coat", "skin", "strapD", 2.8, cuff="strap"); straps(R, "strapD", 1.3, -2.6, -42); R.box(b, (0, 18.2, -2.55), (4.6, 7.4, 0.8), "strap"); [R.box(b, (0, 15.8 + 2.0 * i, -3.0), (3.0, 0.5, 0.4), "cord") for i in range(3)]
    R.soft(b, (0, 23.0, -0.2), (10.4, 2.6, 6.6), "hood"); [R.box(b, (x, 20.6, z), (4.0, 3.6, 0.7), "hood", (6 * s, 0, 0), (x, 22.4, z), grad=(0, 1.1)) for x in (-3.0, 3.0) for z, s in ((-3.0, 1), (3.2, -1))]
    c, F = R.skull(face(sk, (76, 92, 58), (64, 46, 34), eye=0.44), nose=(1.2, 1.8, 1.0), ears=False, jaw="mask"); y, z = c[1], c[2]; R.box(h, (0, y - 1.9, F + 1.0), (6.6, 3.2, 3.4), "mask"); R.box(h, (0, y - 1.0, F - 0.8), (2.0, 1.6, 0.9), "mask")
    R.box(h, (0, y + 3.9, z + 0.3), (8.2, 1.4, 7.6), "hood"); R.box(h, (0, y + 4.8, z + 0.9), (5.4, 1.0, 5.6), "hood"); R.box(h, (0, y + 0.2, z + 3.8), (7.6, 7.8, 1.3), "hood"); R.box(h, (0, y + 2.6, z + 5.0), (4.6, 3.8, 1.8), "hoodD", (-26, 0, 0)); [(R.box(h, (4.0 * s, y - 0.3, z + 0.5), (1.1, 8.2, 6.8), "hood"), R.box(h, (3.6 * s, y + 0.1, F - 0.2), (1.0, 7.4, 1.4), "hoodD", (0, 0, -3 * s))) for s in L_R]; R.box(h, (0, y + 3.5, F - 0.7), (7.4, 1.4, 1.6), "hoodD", (16, 0, 0)); [R.lock(h, (1.0 + 1.1 * i, y + 2.6, F - 0.4), (0.4, -1, -0.1), 1.9, 0.9, 0.5, "hair", n=1) for i in range(2)]
    R.box(b, (-2.6, 18.4, 4.0), (2.9, 9.4, 2.5), "strap", (0, 0, 20)); R.box(b, (-4.0, 22.4, 4.0), (3.3, 1.2, 2.9), "strapD", (0, 0, 20)); [(R.spar(b, (-4.6 + 0.8 * i, 22.6, 3.4 + 0.9 * (i % 2)), aim(-0.36, 1, 0), 3.6, 0.35, "wood"), R.spar(b, (-5.4 + 0.8 * i, 24.9, 3.4 + 0.9 * (i % 2)), aim(-0.36, 1, 0), 2.0, 1.0, "fl2" if i == 1 else "fl", 0.35)) for i in range(4)]
    x, yy, zz = R.hand(1); s_ = "shield"; zb = zz - 1.4; R.box(s_, (x, yy, zb), (1.3, 3.6, 1.4), "strapD"); [(R.curve(s_, (x, yy + 1.5 * q, zb), aim(0, q, -0.28 if q > 0 else -0.28), 5, 3.0, 1.1, 0.5, (13 * q, 0, 0), "wood")) for q in L_R]; R.box(s_, (x, yy, zz + 2.0), (0.18, 23.4, 0.18), "cord"); return R
@mob
def bandit_mage():
    """A wandering conjuror: bones, charms and bottles; there is a fire kept in the cage on his staff."""
    sk = (150, 116, 94); R = rogue({"robe": ((72, 62, 84), "linen"), "robeD": ((50, 44, 62), "linen"), "in": ((132, 104, 72), "linen"), "hat": ((60, 52, 66), "linen"), "hatD": ((42, 36, 46), "linen"), "beard": ((158, 150, 140), "hair"), "fire": ((232, 142, 58), "lit"), "bone": ((196, 184, 152), "bone"), "glass": ((96, 134, 108), "chitin"), "glass2": ((154, 72, 58), "chitin"), "shawl": ((116, 84, 62), "pelt")}, sk); b, h = "body", "head"
    R.legs("robeD", "robeD", 3.5, "boot"); R.torso("robe", (8.2, 5.0), (7.2, 4.8), "cord", None); R.box(b, (0, 17.4, -2.6), (2.6, 9.0, 0.7), "in"); skirt(R, "robe", 13.0, 10.6, wd=(7.8, 5.4), t=0.9, spread=7); skirt(R, "robeD", 13.0, 7.0, wd=(8.6, 6.4), t=0.7, spread=13, gaps=(0, 1))
    R.arms("robe", "robe", "skin", 3.0); [R.soft(f"arm_{sd}_jt", (R.sx * s, 13.9, 0.2), (4.4, 3.4, 4.8), "robeD") for sd, s in (("l", 1), ("r", -1))]; R.soft(b, (0, 22.6, 0), (11.0, 2.4, 7.0), "shawl"); [R.lock(b, (x, 21.8, -3.4), (0.06 * x, -1, -0.15), 3.2, 2.0, 1.0, "shawl", n=2, t=0.8) for x in (-4.2, -2.2, 2.2, 4.2)]
    [R.box(b, (-3.4 + 1.7 * i, 21.0 - 1.4 * (1 - abs(i - 2) / 2), -3.9), (0.9, 1.5, 0.7), ("bone", "brass", "bone", "brass", "bone")[i], (0, 0, 14 * (i - 2))) for i in range(5)]; [(R.box(b, (x, 11.4, -3.3), (1.5, 2.2, 1.4), k), R.box(b, (x, 12.8, -3.3), (0.7, 0.8, 0.7), "wood")) for x, k in ((-3.2, "glass"), (-1.4, "glass2"), (3.0, "glass"))]
    c, F = R.skull(face(sk, (186, 132, 54), (140, 132, 122), old=True, mouth=0.86), nose=(1.4, 2.6, 1.7)); y, z = c[1], c[2]; [R.box(h, (1.7 * s, y + 0.9, F - 0.4), (2.5, 0.8, 0.9), "beard", (0, 0, -6 * s)) for s in L_R]; [R.lock(h, (x, y - 2.0, F - 0.1), (0.05 * x, -1, -0.16), L, 1.9, 0.7, "beard", (-4, 0, 0), 3, 1.0) for x, L in ((-2.3, 5.0), (-0.9, 7.6), (0.7, 8.6), (2.2, 5.6))]; [R.lock(h, (0.6 * s, y - 1.2, F - 0.6), (s, -0.7, -0.1), 2.6, 1.0, 0.5, "beard", n=2) for s in L_R]; [R.lock(h, (3.4 * s, y + 1.4, z + 2.0), (0.15 * s, -1, 0.3), 6.0, 2.0, 1.0, "beard", n=3, t=1.0) for s in L_R]
    r = (-7, 0, 5); p = (0, y + 2.4, z); R.soft(h, (0, y + 2.6, z), (13.4, 0.8, 13.0), "hat", r, p); R.soft(h, (0, y + 3.7, z), (8.2, 1.8, 7.9), "hatD", r, p); R.soft(h, (0, y + 5.4, z + 0.3), (7.0, 2.4, 6.6), "hat", r, p); R.soft(h, (0.3, y + 7.4, z + 1.0), (5.0, 2.4, 4.8), "hat", (-16, 0, -4), p); R.curve(h, (0.2, y + 8.2, z + 2.0), aim(-0.2, 0.8, 0.8), 3, 2.0, 3.0, 1.2, (-26, 0, 6), "hat"); R.box(h, (2.6, y + 4.0, z - 4.2), (1.3, 1.6, 0.7), "bone"); R.lock(h, (3.8, y + 4.0, z - 2.6), (0.5, 1, 0.5), 4.4, 1.0, 0.5, "beard", n=2, t=0.3)
    x, yy, zz = R.hand(-1); w = "weapon"; R.spar(w, (x, yy + 0.2, zz + 9.0), aim(0, 0.02, -1), 21.0, 1.1, "wood"); q = zz - 13.4; [R.box(w, (x + a, yy + d, q), (0.5, 0.5, 4.0), "iron") for a in (-1.5, 1.5) for d in (-1.2, 1.8)]; [R.box(w, (x, yy + 0.3, q + e), (3.7, 3.7, 0.6), "iron") for e in (-2, 2)]; R.box(w, (x, yy + 0.3, q), (1.9, 1.9, 2.5), "fire", (0, 0, 20)); R.lock(w, (x, yy + 0.3, q - 2), (0, 0, -1), 1.8, 1.2, 0.4, "iron", n=1); [R.lock(w, (x + 0.7, yy - 0.4, zz - 9 + 1.3 * i), (0.2, -1, 0), 2.4, 0.5, 0.9, "bone" if i else "cord", n=2) for i in range(2)]; return R

# ================================================================ 늑대 골짜기
@mob
def rock_lizard():
    """Slate grown along his back; lying still, he is a ledge."""
    R = Beast({"sk": ((118, 104, 86), "scales"), "skD": ((82, 74, 66), "scales"), "bel": ((166, 142, 106), "belly"), "slab": ((112, 114, 116), "rock"), "slabD": ((82, 84, 90), "rock"), "moss": ((94, 104, 62), "turf"), "fr": ((150, 78, 54), "flesh2"), "iris": ((204, 156, 56), "lit")}, (0, 4.2, 0), (3.6, 4.4, -4.2, 2.4), (3.6, 4.4, 4.6, 2.4), (0, 5.0, -7.0), (0, 4.6, 7.0)); b, h, t = "body", "head", "tail"
    R.soft(b, (0, 4.6, -3.2), (7.0, 4.4, 7.0), "sk"); R.soft(b, (0, 4.8, 3.0), (7.4, 4.8, 8.0), "sk"); R.soft(b, (0, 2.9, 0), (5.6, 1.4, 12.6), "bel")
    for i in range(6): z = -5.6 + 2.5 * i; k = 1 - abs(i - 2.6) * 0.15; [R.box(b, (1.5 * s * k, 7.4 + 0.3 * (i % 2), z), (3.0 * k, 1.5, 3.2), "slab" if (i + (s > 0)) % 2 else "slabD", (-24, 0, -24 * s)) for s in L_R]; R.lock(b, (0, 7.6, z + 0.4), (0, 1, 0.9), 2.4 * k + 0.6, 1.7 * k, 0.7, "slabD", n=2, t=1.0)
    R.soft(b, (1.8, 8.0, 3.2), (2.6, 0.8, 3.0), "moss", (0, 0, -20))
    R.soft(h, (0, 5.5, -8.0), (5.0, 3.6, 3.6), "sk"); R.soft(h, (0, 5.6, -11.0), (5.4, 3.2, 4.4), "sk"); R.soft(h, (0, 5.0, -14.0), (3.8, 2.2, 3.4), "sk"); R.box(h, (0, 3.7, -12.4), (4.2, 1.0, 6.0), "bel", (5, 0, 0)); R.box(h, (0, 7.4, -10.6), (3.8, 1.0, 3.8), "slab", (6, 0, 0)); R.box(h, (0, 6.3, -14.0), (2.2, 0.8, 2.4), "slabD", (10, 0, 0)); [R.box(h, (1.7 * s, 4.1, -13.0 - 0.9 * i), (0.4, 0.8, 0.5), "tooth") for s in L_R for i in range(3)]
    for s in L_R: eyeball(R, h, (2.5 * s, 6.5, -12.0), 1.3, lid="slabD", out=s); [R.lock(h, (2.2 * s, 5.4 + 1.0 * (i - 1), -7.4), (s, 0.35 * (i - 1), 0.7), 3.0 - 0.4 * abs(i - 1), 1.4, 0.6, "fr", n=2, t=0.5) for i in range(3)]; R.lock(h, (1.6 * s, 7.4, -8.8), (0.6 * s, 0.6, 1), 2.4, 1.1, 0.4, "slab", n=2)
    p = A(0, 4.8, 6.6)
    for i in range(6): w = 4.6 - 0.66 * i; R.soft(t, (0.25 * i * (i - 2) * 0.35, 4.8 - 0.42 * i, 7.6 + 2.4 * i), (w, w * 0.8, 2.9), "sk" if i % 2 == 0 else "skD", (6, 5 * (i - 1.5), 0)); i < 5 and R.lock(t, (0.25 * i * (i - 2) * 0.35, 6.3 - 0.62 * i, 7.8 + 2.4 * i), (0, 1, 1), 1.7 - 0.2 * i, 1.3 - 0.16 * i, 0.5, "slab", n=1)
    R.leg("f", "sk", "skD", "skD", 2.2, 2.9, 4, 2.9, 1.0, out=1.0); R.leg("b", "sk", "skD", "skD", 2.3, 3.2, 4, 3.0, 1.0, out=0.9); return R
def bird(R, c, body, back, belly, under, mid, tip, span, head=None, tail=None, legs=None, n=(4, 5), wy=0.0):
    """Body, and wings made feather by feather."""
    b = "body"; x0, y0, z0 = c
    for sd, s in (("l", 1), ("r", -1)):
        w = R.bone(f"wing_{sd}", b, (x0 * s, y0, z0)); a, e = span; R.box(w, (s * (x0 + a * 0.5), y0 + 0.2, z0 - 0.4), (a + 0.6, 1.5, 2.2), back, (0, 0, 5 * s), (x0 * s, y0, z0)); R.box(w, (s * (x0 + a * 0.52), y0 + 0.15, z0 + 1.7), (a, 0.7, 3.0), under, (0, 0, 5 * s), (x0 * s, y0, z0)); p = (s * (x0 + a), y0 + a * 0.087, z0); R.box(w, (p[0] + s * e * 0.24, p[1] + 0.1, z0 - 0.1), (e * 0.52, 1.2, 1.9), back, (0, -14 * s, -3 * s), p)
        for i in range(n[0]): X = s * (x0 + 0.9 + a * (i + 0.5) / n[0]); R.box(w, (X, y0 + abs(X) * 0.05 - 0.15, z0 + 4.2), (a / n[0] + 0.4, 0.4, 4.6 + 0.3 * i), mid if i % 2 else under, (4, (4 + 3 * i) * s, 5 * s))
        for i in range(n[1]): f = i / (n[1] - 1); L = e * (0.62 + 0.42 * math.sin(f * 2.4 + 0.3)); R.spar(w, (p[0] + s * e * 0.36 * f, p[1] - 0.05 * i, z0 + 0.5 - 0.3 * f), aim(s * (0.35 + 0.95 * f), 0.04 + 0.06 * f, 1.0 - 0.95 * f), L, 1.5, tip if i % 2 == 0 else mid, 0.4)
@mob
def valley_eagle():
    """Golden at the nape, feathered to the toes."""
    R = Body({"br": ((104, 78, 54), "plume"), "brD": ((72, 54, 42), "plume"), "gold": ((184, 146, 92), "plume"), "pale": ((178, 160, 130), "plume"), "q1": ((84, 64, 48), "quill"), "q2": ((122, 94, 66), "quill"), "tip": ((52, 42, 38), "quill"), "beak": ((74, 68, 66), "thorn"), "cere": ((190, 144, 58), "flesh2"), "foot": ((182, 138, 58), "scales"), "iris": ((218, 154, 48), "lit"), "claw": ((40, 36, 38), "thorn")}); b, h = "body", "head"; R.bone(b, "root", (0, 12, 0)); R.bone(h, b, (0, 14, -3.4)); R.bone("tail", b, (0, 11.6, 5))
    R.soft(b, (0, 12.2, -1.0), (6.0, 6.0, 7.0), "br", (14, 0, 0)); R.soft(b, (0, 11.6, 3.2), (4.8, 4.4, 4.8), "brD", (10, 0, 0)); R.soft(b, (0, 10.6, -1.2), (4.8, 3.9, 6.6), "pale", (14, 0, 0)); R.soft(b, (0, 14.0, -3.0), (4.6, 4.2, 3.2), "gold", (24, 0, 0))
    R.soft(h, (0, 16.2, -5.0), (4.0, 3.8, 4.4), "gold"); R.soft(h, (0, 17.4, -4.8), (3.0, 1.0, 3.8), "gold"); R.box(h, (0, 16.1, -7.5), (1.7, 1.7, 1.2), "cere"); R.curve(h, (0, 16.3, -7.8), aim(0, 0.05, -1), 3, 1.2, 1.6, 0.6, (34, 0, 0), "beak"); R.box(h, (0, 15.0, -7.5), (1.1, 0.6, 1.5), "beak"); [(eyeball(R, h, (1.75 * s, 16.7, -6.3), 1.2, lid="brD", out=s), R.lock(h, (1.0 * s, 17.2, -3.0), (0.3 * s, 0.1, 1), 2.6, 1.4, 0.7, "gold", (14, 0, 0), 2, 0.6)) for s in L_R]
    bird(R, (2.6, 14.2, -1.6), None, "br", None, "q2", "q1", "tip", (7.4, 10.6), n=(4, 6))
    for i in range(5): R.spar("tail", (0.8 * (i - 2), 11.8 - 0.08 * abs(i - 2), 4.6), aim(0.16 * (i - 2), -0.12, 1), 7.4 - 0.5 * abs(i - 2), 1.7, ("q1", "q2")[i % 2], 0.4)
    R.soft("tail", (0, 11.9, 6.0), (4.0, 1.3, 3.4), "brD")
    for sd, s in (("l", 1), ("r", -1)): g = R.bone(f"leg_{sd}", b, (1.7 * s, 9.6, 1)); R.soft(g, (1.7 * s, 8.8, 0.8), (2.2, 3.4, 2.8), "brD", (-10, 0, 0)); R.box(g, (1.7 * s, 6.9, 0.2), (1.0, 1.8, 1.1), "foot"); [R.lock(g, (1.7 * s + 0.4 * i, 6.3, -0.2), (0.5 * i, -0.4, -1), 1.5, 0.7, 0.6, "foot", n=1) for i in (-1, 0, 1)]; [R.lock(g, (1.7 * s + 0.95 * i, 5.8, -1.5), (0.2 * i, -1, -0.5), 1.2, 0.5, 0.25, "claw", n=1) for i in (-1, 0, 1)]; R.lock(g, (1.7 * s, 6.3, 0.6), (0, -0.6, 1), 1.6, 0.6, 0.3, "claw", n=1)
    return R

# ================================================================ 폐광
@mob
def mine_zombie():
    """Went down with his lamp and his pick and did not come up; ore has begun to grow in him."""
    sk = (122, 126, 104); R = Man({"skin": (sk, "flesh2"), "skinD": ((92, 96, 82), "flesh2"), "shirt": ((134, 116, 90), "linen"), "bib": ((74, 80, 92), "linen"), "bibD": ((54, 58, 70), "linen"), "helm": ((138, 110, 60), "iron"), "lamp": ((234, 178, 88), "lit"), "ore": ((168, 104, 66), "crystal"), "hair": ((66, 62, 56), "hair"), "dust": ((104, 100, 96), "rock"), "rib": ((186, 176, 146), "bone"), "gore": ((84, 46, 44), "flesh2")}, hip=12.0, hx=2.2, sh=21.4, sx=5.6, arm=(5.8, 5.4), neck=22.0, nz=-2.0); b, h = "body", "head"
    R.legs("bib", "bibD", 3.9, "boot", cuff="dust"); R.torso("shirt", (8.8, 5.4), (7.4, 4.8), "strapD"); R.soft(b, (0, 20.4, 1.4), (7.4, 4.0, 3.6), "shirt", (18, 0, 0)); R.box(b, (0.3, 16.0, -2.9), (5.6, 5.4, 0.8), "bib", (4, 0, 0)); R.box(b, (-2.7, 20.0, -2.9), (1.2, 4.4, 0.6), "bibD", (4, 0, 6)); R.box(b, (3.2, 18.0, -3.4), (1.2, 4.0, 0.5), "bibD", (-16, 0, 16)); skirt(R, "bib", 12.6, 3.6, wd=(7.6, 4.8))
    R.box(b, (-3.7, 15.2, -1.0), (1.4, 4.2, 3.0), "gore"); [R.box(b, (-4.2, 13.8 + 1.4 * i, -1.2), (1.2, 0.6, 3.4), "rib", (0, 8, 0)) for i in range(3)]
    R.arms("shirt", "skin", "skinD", 2.9, puff=1.08); spire(R, "arm_l", (5.9, 20.6, 0.4), (0.9, 0.8, 0.2), 4.0, 1.9, "ore"); spire(R, "arm_l", (6.3, 18.6, 1.0), (1, 0.1, 0.4), 2.6, 1.4, "ore"); spire(R, b, (2.6, 21.6, 2.4), (0.3, 1, 0.5), 3.4, 1.7, "ore")
    c, F = R.skull(face(sk, (222, 196, 120), (74, 74, 62), glow=True, mouth=0.78, old=True), nose=(1.2, 1.5, 0.8), jaw="skinD"); y, z = c[1], c[2]; [R.box(h, (-1.4 + 0.9 * i, y - 2.5, F - 0.15), (0.6, 0.7, 0.4), "rib") for i in range(4)]; R.box(h, (2.6, y - 1.0, F + 1.0), (1.5, 1.9, 2.4), "gore"); [R.lock(h, (x, y + 1.2, z + 3.4), (0.1 * x, -1, 0.1), 4.6, 1.7, 0.8, "hair", n=2, t=0.8) for x in (-2.4, -0.4, 1.8)]
    R.soft(h, (0, y + 2.9, z), (9.4, 1.0, 9.6), "helm", (4, 0, 0)); R.soft(h, (0, y + 4.1, z + 0.2), (7.9, 2.0, 7.8), "helm", (4, 0, 0)); R.soft(h, (0, y + 5.3, z + 0.3), (5.2, 0.9, 5.4), "helm", (4, 0, 0)); R.box(h, (0, y + 4.4, F - 0.5), (2.7, 2.7, 1.3), "iron"); R.box(h, (0, y + 4.4, F - 1.2), (1.7, 1.7, 0.6), "lamp")
    x, yy, zz = R.hand(-1); w = "weapon"; R.box(w, (x, yy, zz - 3.2), (1.1, 1.2, 14.4), "wood"); R.box(w, (x, yy, zz - 9.6), (1.7, 1.9, 1.9), "iron"); [R.curve(w, (x, yy + 0.7 * q, zz - 9.6), aim(0, q, 0.14), 3, 2.2, 1.6, 0.6, (8 * q, 0, 0), "iron") for q in L_R]; R.box("shield", tuple(A(*R.hand(1)) + A(0, -1.9, -0.6)), (2.2, 2.8, 2.2), "iron"); R.box("shield", tuple(A(*R.hand(1)) + A(0, -1.9, -0.6)), (1.5, 1.7, 2.5), "lamp"); return R
@mob
def rock_crab():
    """Carries the vein he was born in; what looks at you is under it."""
    R = Bug({"rock": ((96, 90, 88), "rock"), "rockD": ((70, 66, 68), "rock"), "am": ((118, 84, 150), "crystal"), "am2": ((158, 124, 180), "crystal"), "sh": ((128, 76, 58), "chitin"), "shD": ((90, 52, 46), "chitin"), "bel": ((158, 128, 100), "chitin"), "iris": ((26, 20, 24), "chitin"), "ore": ((166, 124, 70), "crystal")}, (0, 4.6, 0), (0, 5, -4.2)); b, h = "body", "head"
    R.soft(b, (0, 3.9, 0.2), (9.6, 2.6, 8.8), "sh"); R.soft(b, (0, 2.8, 0), (7.0, 1.2, 7.0), "bel"); R.soft(b, (0, 6.0, 1.0), (11.6, 3.0, 10.4), "rockD", (0, 6, 0)); R.soft(b, (0.3, 8.8, 1.2), (9.8, 3.6, 8.8), "rock", (-4, -8, 3)); R.soft(b, (-0.4, 11.6, 1.8), (6.6, 2.8, 6.0), "rock", (3, 14, -6)); R.soft(b, (3.8, 7.8, -2.6), (3.6, 2.8, 3.4), "rockD", (0, 20, 12)); R.soft(b, (-4.4, 7.4, 3.6), (3.6, 3.4, 4.0), "rockD", (0, -16, -10))
    for p, d, L, w, k in (((0.6, 12.0, 1.4), (0.15, 1, -0.15), 7.6, 2.5, "am"), ((-1.8, 11.4, 2.8), (-0.55, 1, 0.3), 5.4, 2.0, "am"), ((2.6, 10.6, 2.4), (0.8, 1, 0.2), 4.8, 1.9, "am"), ((-1.2, 11.4, -0.6), (-0.3, 1, -0.7), 3.8, 1.5, "am2"), ((4.4, 8.2, -2.6), (0.8, 0.7, -0.6), 3.0, 1.3, "am2"), ((-5.2, 7.8, 3.8), (-1, 0.5, 0.2), 3.2, 1.4, "am2")): spire(R, b, p, d, L, w, k)
    R.box(b, (2.2, 8.2, -3.2), (1.7, 1.2, 0.8), "ore", (0, -8, 20)); R.box(b, (-2.6, 9.4, -2.8), (1.3, 1.5, 0.8), "ore", (0, -8, -14))
    R.soft(h, (0, 4.5, -4.6), (5.0, 2.2, 1.8), "sh"); [(R.lock(h, (1.3 * s, 5.2, -5.0), (0.25 * s, 0.35, -1), 2.0, 0.8, 0.7, "shD", n=1), R.box(h, (1.8 * s, 6.0, -7.0), (1.2, 1.2, 1.2), "iris"), R.box(h, (0.8 * s, 3.6, -5.5), (1.2, 1.3, 0.8), "shD", (16, 0, 8 * s))) for s in L_R]
    for sd, s, k in (("l", 1, 1.25), ("r", -1, 0.95)):
        c = R.bone(f"claw_{sd}", b, (4.4 * s, 4.2, -3)); e = R.spar(c, (4.4 * s, 4.2, -3), aim(0.9 * s, 0, -0.7), 4.0, 2.1 * k, "sh"); m = (e[0] - 0.4 * s, e[1] + 0.3, e[2] - 1.8 * k); R.soft(c, m, (4.0 * k, 4.0 * k, 4.8 * k), "sh", (0, -14 * s, 0)); R.soft(c, (m[0] + 0.4 * s, m[1] + 1.8 * k, m[2] + 0.2), (3.0 * k, 1.5 * k, 3.4 * k), "rock", (0, -14 * s, 8 * s)); R.curve(c, (m[0] + 0.7 * k * s, m[1] + 0.7 * k, m[2] - 1.8 * k), aim(-0.05 * s, 0.2, -1), 2, 2.2 * k, 2.2 * k, 1.0 * k, (14, 0, 0), "shD"); R.curve(c, (m[0] - 0.5 * k * s, m[1] - 0.9 * k, m[2] - 1.8 * k), aim(-0.1 * s, -0.15, -1), 2, 2.0 * k, 1.8 * k, 0.8 * k, (-10, 0, 0), "shD")
    for i in range(3): z = -1.2 + 2.4 * i; R.leg(i + 1, (4.2, 3.8, z), (8.4, 5.6, z - 1.0 + 1.3 * i), (10.2, 0, z - 1.8 + 2.2 * i), "sh", "shD", (1.7, 0.7), "shD", "shD")
    return R
@mob
def coal_golem():
    """A seam of coal that stood up, propped with the timbers of the gallery it brought down; the fire is inside."""
    R = Man({"coal": ((62, 60, 66), "coal"), "coalD": ((44, 42, 48), "coal"), "rock": ((84, 80, 82), "rock"), "fire": ((226, 118, 52), "lit"), "fireD": ((156, 62, 38), "lit"), "prop": ((112, 84, 56), "wood"), "propD": ((84, 62, 44), "wood")}, hip=9.0, hx=3.6, sh=20.0, sx=8.6, arm=(7.4, 7.6), neck=19.6, nz=-3.4); b, h = "body", "head"
    for sd, s in (("l", 1), ("r", -1)):
        g, j = f"leg_{sd}", f"leg_{sd}_jt"; R.soft(g, (3.6 * s, 7.0, 0), (5.4, 5.4, 5.8), "coal"); R.soft(j, (3.7 * s, 2.5, -0.3), (6.2, 5.0, 6.8), "coalD"); R.box(j, (3.7 * s, 4.6, -0.3), (5.0, 0.7, 5.4), "fireD"); R.box(j, (3.7 * s, 1.0, -3.6), (4.6, 2.0, 1.8), "rock", (8, 0, 0))
        a, f = f"arm_{sd}", f"arm_{sd}_jt"; x = 8.6 * s; R.soft(a, (x + 0.6 * s, 20.0, -1.4), (6.8, 6.2, 7.0), "coal", (0, 0, -10 * s)); R.soft(a, (x + 0.8 * s, 23.0, -1.0), (4.6, 2.2, 4.8), "rock", (0, 12, -14 * s)); R.soft(a, (x + 0.6 * s, 15.0, -1.6), (4.4, 5.0, 4.6), "coalD"); R.soft(f, (x + 0.8 * s, 9.0, -1.8), (6.0, 7.0, 6.2), "coal"); R.soft(f, (x + 0.8 * s, 4.6, -2.0), (6.6, 4.0, 6.8), "rock"); R.box(f, (x + 0.8 * s, 12.5, -1.8), (4.0, 0.9, 4.2), "fireD"); [R.box(f, (x + 0.8 * s + 1.9 * i, 2.8, -4.6), (1.7, 2.6, 2.2), "coalD", (12, 0, 0)) for i in (-1, 0, 1)]; [R.box(f, (x + 0.8 * s, y_, -1.8), (6.6, 0.9, 6.8), "iron") for y_ in (7.4,)]
    R.soft(b, (0, 10.6, 0), (9.6, 5.0, 7.4), "coalD"); R.soft(b, (0, 16.8, -0.4), (14.0, 9.4, 10.0), "coal"); R.soft(b, (0, 21.8, 1.0), (11.4, 4.2, 8.0), "coal", (10, 0, 0)); R.soft(b, (-3.6, 23.8, 2.6), (5.0, 3.4, 4.4), "rock", (8, 20, 12)); R.soft(b, (3.0, 23.6, 3.0), (4.2, 2.8, 4.2), "coalD", (0, -16, -10))
    R.box(b, (0, 16.0, -5.1), (5.0, 5.2, 1.2), "coalD"); R.box(b, (0, 16.0, -5.5), (3.8, 4.0, 0.9), "fire"); [R.box(b, (1.3 * i, 16.0, -6.1), (0.6, 4.8, 0.6), "iron") for i in (-1, 0, 1)]; R.box(b, (0, 18.5, -6.0), (5.2, 0.8, 0.9), "iron"); R.box(b, (0, 13.5, -6.0), (5.2, 0.8, 0.9), "iron")
    R.box(b, (-1.0, 20.0, 6.4), (2.4, 17.0, 2.4), "prop", (0, 0, 28)); R.box(b, (2.0, 21.4, 7.2), (2.2, 16.0, 2.2), "propD", (4, 0, -34)); R.box(b, (-5.4, 17.0, -5.4), (1.8, 11.0, 1.8), "prop", (4, 0, -16)); [R.box(b, (-5.4 + 0.3 * k, 17 + k, -5.5), (2.2, 0.9, 2.2), "iron", (4, 0, -16)) for k in (-3, 3.2)]
    for x, y, z, w in ((-3.4, 26.0, 3.0, 2.0), (4.0, 25.4, 2.2, 1.6), (0.6, 24.2, 4.4, 2.2)): R.box(b, (x, y, z), (w, 2.0, w), "coalD", (0, 30, 0)); R.box(b, (x, y + 0.8, z), (w * 0.55, 0.8, w * 0.55), "fire", (0, 30, 0))
    R.soft(h, (0, 21.6, -6.2), (6.8, 5.4, 5.6), "coal"); R.box(h, (0, 23.8, -7.2), (7.4, 1.8, 4.6), "rock", (10, 0, 0)); R.box(h, (0, 19.5, -8.0), (5.6, 2.0, 3.0), "coalD"); R.box(h, (0, 20.7, -9.0), (4.4, 0.7, 0.8), "fire"); [(R.box(h, (1.7 * s, 22.2, -8.9), (1.7, 0.9, 0.8), "fire", (0, 0, -12 * s)), R.lock(h, (2.8 * s, 24.2, -5.6), (0.7 * s, 1, 0.3), 3.2, 1.8, 0.8, "coalD", n=2)) for s in L_R]; return R

# ================================================================ 고블린 굴
@mob
def goblin_grunt():
    """A cooking pot for a helmet, a barrel lid for a shield, and a chair leg with the nails left in."""
    R = goblin({"pot": ((88, 88, 94), "iron")}, scar=True); b, h, y = "body", "head", R.y; z = R.nz; r = (7, 0, -8)
    R.soft(h, (0, y + 3.0, z), (8.0, 0.9, 7.6), "pot", r); R.soft(h, (0.2, y + 4.3, z + 0.1), (7.2, 2.4, 6.8), "pot", r); R.soft(h, (0.4, y + 5.7, z + 0.2), (5.4, 0.8, 5.0), "pot", r); R.box(h, (4.4, y + 4.4, z - 0.4), (2.6, 0.7, 1.9), "iron", r); straps(R, "strapD", 1.1, -2.75, 48, 9.0); skirt(R, "strap", 6.4, 3.0, wd=(6.4, 4.8)); R.soft("arm_r", (-4.5, 12.2, -0.6), (3.8, 2.4, 4.0), "iron", (0, 0, 14)); R.lock("arm_r", (-4.9, 13.0, -0.6), (-0.6, 1, 0), 2.0, 1.1, 0.3, "iron", n=1); [R.box(f"arm_{q}_jt", (4.0 * s, 5.4, -0.8), (2.5, 1.7, 2.6), "cord") for q, s in (("l", 1), ("r", -1))]
    x, yy, zz = R.hand(1); q = "shield"; X = x + 1.9; [R.box(q, (X, yy + 0.6, zz - 0.9 + 1.9 * i), (1.0, (8.6, 9.6, 8.6)[i + 1], 1.8), ("wood", "woodD", "wood")[i + 1]) for i in (-1, 0, 1)]; [R.box(q, (X, yy + 0.6, zz - 0.9 + 3.5 * i), (1.0, 5.6, 1.5), "woodD") for i in L_R]; R.box(q, (X + 0.55, yy + 0.6, zz - 0.9), (0.5, 1.2, 8.6), "iron"); R.box(q, (X + 0.9, yy + 0.6, zz - 0.9), (1.1, 2.4, 2.4), "iron", (45, 0, 0))
    x, yy, zz = R.hand(-1); w = "weapon"; R.box(w, (x, yy, zz - 1.8), (1.1, 1.1, 7.0), "wood"); R.soft(w, (x, yy, zz - 7.0), (1.9, 1.9, 4.6), "wood"); [R.lock(w, (x, yy, zz - 5.8 - 1.5 * i), d, 2.1, 0.5, 0.25, "steel", n=1) for i, d in enumerate(((1, 0.5, 0), (-1, 0.4, -0.2), (0.3, 1, 0), (-0.2, -1, -0.2), (0.9, -0.6, 0)))  if i < 3] and None; return R
@mob
def goblin_bomber():
    """Singed on one side. The pack is full and the fuse is always lit."""
    R = goblin({"sk": ((112, 114, 62), "flesh2"), "jer": ((78, 60, 48), "leather"), "bomb": ((62, 62, 70), "iron"), "fuse": ((240, 168, 84), "lit"), "lens": ((150, 118, 62), "chitin"), "soot": ((58, 54, 46), "flesh2"), "sack": ((126, 104, 74), "linen")}, fore="strapD"); b, h, y = "body", "head", R.y; z, F = R.nz, R.F
    R.soft(h, (0, y + 2.9, z + 0.2), (7.2, 1.8, 6.8), "strap"); R.soft(h, (0, y + 3.9, z + 0.6), (5.4, 0.9, 5.2), "strap"); [(R.soft(h, (1.55 * s, y + 2.5, F - 0.4), (2.7, 2.7, 1.5), "brass"), R.box(h, (1.55 * s, y + 2.5, F - 1.1), (1.7, 1.7, 0.5), "lens"), R.box(h, (3.3 * s, y + 0.4, z + 0.2), (0.7, 4.2, 2.2), "strapD")) for s in L_R]
    def bomb(bn, c, r, lit=False): R.soft(bn, c, (r * 2, r * 1.5, r * 2), "bomb"); R.soft(bn, c, (r * 1.4, r * 2, r * 1.4), "bomb"); R.box(bn, (c[0], c[1] + r * 1.1, c[2]), (r * 0.7, r * 0.5, r * 0.7), "brass"); R.lock(bn, (c[0], c[1] + r * 1.2, c[2]), (0.3, 1, 0.2), 1.6, 0.5, 0.4, "cord", (0, 0, 24), 2); lit and R.box(bn, (c[0] + 0.9, c[1] + r * 1.2 + 1.5, c[2] + 0.3), (0.9, 0.9, 0.9), "fuse", (30, 30, 0))
    R.soft(b, (0, 9.8, 4.2), (6.6, 6.6, 4.2), "sack"); R.box(b, (0, 13.0, 4.2), (5.0, 0.8, 3.6), "strapD"); bomb(b, (-1.5, 13.6, 4.0), 1.5, True); bomb(b, (1.6, 13.3, 4.6), 1.3); straps(R, "strapD", 1.3, -2.7, 44, 9.0); [bomb(b, (-1.9 + 1.9 * i, 8.0 + 1.5 * i, -3.5), 0.9) for i in range(3)]; skirt(R, "sack", 6.4, 3.0, wd=(6.4, 4.8)); [R.box(f"arm_{q}_jt", (4.0 * s, 4.9, -0.8), (2.7, 2.9, 2.8), "strapD") for q, s in (("l", 1), ("r", -1))]
    x, yy, zz = R.hand(-1); bomb("weapon", (x, yy - 0.3, zz - 2.9), 2.0, True); return R
@mob
def goblin_shaman():
    """Oldest of them, and the only one anybody is afraid of: a stag's skull over his face."""
    R = goblin({"sk": ((110, 122, 84), "flesh2"), "jer": ((98, 76, 62), "linen"), "robe": ((104, 82, 60), "linen"), "robeD": ((74, 58, 50), "linen"), "bone": ((196, 184, 154), "bone"), "hole": ((34, 28, 28), "flesh2"), "iris": ((126, 196, 138), "lit"), "ant": ((134, 108, 78), "bone"), "fe1": ((72, 104, 92), "quill"), "fe2": ((140, 66, 48), "quill"), "fur": ((118, 100, 78), "pelt")}, belt="cord", ear=5.4, sleeve="robe"); b, h, y = "body", "head", R.y; z, F = R.nz, R.F
    skirt(R, "robe", 7.6, 5.8, wd=(7.0, 5.4), t=0.8, spread=9); skirt(R, "robeD", 7.6, 3.8, wd=(7.8, 6.2), t=0.7, spread=16); R.soft(b, (0, 11.6, 0.6), (9.0, 2.6, 7.0), "fur"); [R.lock(b, (x, 11.0, -2.9), (0.08 * x, -1, -0.15), 3.2, 1.9, 0.9, "fur", n=2, t=0.8) for x in (-3.4, -1.4, 1.4, 3.4)]; [R.box(b, (-2.4 + 1.2 * i, 10.2 - 0.9 * (1 - abs(i - 2) / 2), -3.9), (0.6, 1.2, 0.5), "bone", (0, 0, 12 * (i - 2))) for i in range(5)]
    r = (6, 0, 0); q = (0, y + 1.4, F); R.soft(h, (0, y + 1.8, F - 0.5), (6.2, 3.8, 3.2), "bone", r, q); R.soft(h, (0, y + 0.3, F - 2.6), (3.6, 2.7, 3.8), "bone", r, q); R.box(h, (0, y - 0.1, F - 4.7), (2.2, 1.9, 1.4), "bone", r, q); R.box(h, (0, y + 0.6, F - 5.1), (1.3, 0.9, 0.8), "hole", r, q); [(R.box(h, (1.8 * s, y + 1.7, F - 2.0), (1.8, 1.5, 0.7), "hole", r, q), R.box(h, (1.8 * s, y + 1.6, F - 2.25), (0.8, 0.7, 0.5), "iris", r, q), [R.box(h, (1.1 * s, y - 1.2, F - 1.8 - 0.9 * i), (0.5, 0.8, 0.6), "tooth", r, q) for i in range(3)]) for s in L_R]
    for s in L_R:
        p = (2.0 * s, y + 3.4, F + 0.6); R.curve(h, p, aim(0.9 * s, 0.9, 0.4), 4, 2.3, 1.3, 0.6, (0, 0, -14 * s), "ant"); R.lock(h, (p[0] + 1.5 * s, p[1] + 1.5, p[2] + 0.5), (0.1 * s, 1, -0.9), 2.6, 0.9, 0.4, "ant", n=2); R.lock(h, (p[0] + 3.0 * s, p[1] + 3.3, p[2] + 1.0), (0.8 * s, 0.6, -0.4), 2.4, 0.8, 0.35, "ant", n=2); [R.spar(h, (3.0 * s, y + 2.6 - 0.9 * i, z + 2.0), aim(0.5 * s, 0.1 - 0.5 * i, 1), 4.6 - 0.6 * i, 1.3, ("fe1", "fe2")[i % 2], 0.35) for i in range(3)]
    x, yy, zz = R.hand(-1); w = "weapon"; R.spar(w, (x, yy, zz + 5.6), aim(0, 0.03, -1), 16.0, 1.0, "wood"); q = zz - 10.4; R.soft(w, (x, yy + 0.5, q), (2.5, 2.5, 2.8), "bone"); R.box(w, (x, yy + 0.3, q - 1.7), (1.6, 1.6, 1.0), "bone"); [R.box(w, (x + 0.8 * s, yy + 0.9, q - 1.2), (0.6, 0.7, 0.8), "iris") for s in L_R]; [R.lock(w, (x, yy - 0.3, q + 2 + 0.7 * i), (0.4 * (i - 1), -1, 0.2), 3.6, 1.1, 0.7, ("fe1", "fe2", "fe1")[i], n=2, t=0.3) for i in range(3)]; [R.curve(w, (x + 0.7 * s, yy + 0.9, q + 0.3), aim(0.7 * s, 0.5, -0.4), 2, 1.4, 0.7, 0.3, (-16, 0, 0), "ant") for s in L_R]; return R

# ================================================================ 거미굴
def spider(pal, ab=(8.6, 7.4, 9.6), th=(5.6, 3.8, 5.6), rise=9.4, reach=12.4, w=(1.7, 0.7), y=5.0, eyes=8, hair=True, fang=2.4):
    """Head and chest in one, the belly behind and higher, eight legs bent over the back."""
    R = Bug({"ab": ((78, 62, 52), "pelt"), "abD": ((54, 44, 40), "pelt"), "th": ((70, 56, 48), "pelt"), "leg": ((66, 52, 46), "pelt"), "legD": ((46, 38, 36), "chitin"), "band": ((112, 90, 68), "pelt"), "fang": ((46, 34, 34), "thorn"), "iris": ((180, 64, 44), "lit"), **pal}, (0, y, 0), (0, y, -3.4)); b, h = "body", "head"
    R.soft(b, (0, y + 0.2, -1.4), th, "th"); R.soft(b, (0, y + 1.9, -1.2), (th[0] * 0.6, 1.2, th[2] * 0.7), "abD"); R.soft(b, (0, y + 0.5, 2.0), (2.2, 2.2, 2.6), "abD"); c = (0, y + 1.6 + ab[1] * 0.12, 2.6 + ab[2] * 0.5); R.soft(b, c, ab, "ab", (-10, 0, 0)); R.soft(b, (0, c[1] + ab[1] * 0.10, c[2] + 0.2), (ab[0] * 0.80, ab[1] * 1.14, ab[2] * 0.78), "ab", (-10, 0, 0)); R.soft(b, (0, c[1] - ab[1] * 0.14, c[2] + ab[2] * 0.5), (ab[0] * 0.42, ab[1] * 0.42, 1.8), "abD"); [R.lock(b, (0.7 * s, c[1] - ab[1] * 0.2, c[2] + ab[2] * 0.55), (0.3 * s, -0.5, 1), 1.5, 0.9, 0.5, "legD", n=1) for s in L_R]
    R.soft(h, (0, y + 0.2, -4.8), (th[0] * 0.78, th[1] * 0.92, 2.6), "th"); R.box(h, (0, y + th[1] * 0.48, -4.6), (th[0] * 0.5, 0.9, 2.2), "abD"); E = ((0.66, 0.35, 0.95), (1.80, 0.65, 0.70), (0.62, 1.55, 0.55), (1.55, 1.75, 0.55))
    for x, yy, q in E[:eyes // 2]: [(R.box(h, (x * s, y + yy, -6.05 + 0.18 * x), (q + 0.34, q + 0.34, 0.4), "eyeD"), R.box(h, (x * s, y + yy, -6.2 + 0.18 * x), (q, q, 0.4), "iris")) for s in L_R]
    for s in L_R: R.soft(h, (1.0 * s, y - 1.2, -6.0), (1.7, 2.6, 1.8), "abD", (-8, 0, 0)); R.curve(h, (1.0 * s, y - 2.1, -6.4), aim(0.05 * s, -1, -0.25), 3, fang / 2.6, 0.9, 0.3, (-16, 0, 0), "fang"); R.lock(h, (2.0 * s, y - 0.6, -5.6), (0.5 * s, 0.1, -1), 2.6, 1.1, 0.8, "leg", n=1); R.lock(h, (3.0 * s, y - 0.3, -7.6), (0.1 * s, -1, -0.5), 2.6, 0.9, 0.5, "leg", n=1)
    for i in range(4):
        a = (-0.95, -0.32, 0.34, 1.0)[i]; k = (1.0, 0.86, 0.88, 1.06)[i]; X = reach * math.cos(a * 0.9) * k; Z = reach * math.sin(a * 0.9) * k * 1.05; z0 = -3.0 + 1.5 * i; R.leg(i + 1, (th[0] * 0.40, y, z0), (X * 0.52 + 0.6, rise * (1 if i in (0, 3) else 0.92), z0 + Z * 0.44), (X, 0, z0 + Z), "leg", "legD", w, "band", "legD" if hair else None)
    R.c, R.ab, R.yy = c, ab, y; return R
@mob
def nest_spider():
    """Brown as the cave floor; leaves and a beetle's wing-case still caught on her."""
    R = spider({"mark": ((176, 124, 72), "pelt"), "leaf": ((122, 84, 50), "leather")}); b = "body"; x, y, z = R.c; [R.box(b, (1.5 * s * k, y + 4.0 - 0.15 * i, z - 2.4 + 2.0 * i), (2.0 * k, 0.8, 1.5), "mark", (-10, 24 * s, -12 * s)) for s in L_R for i, k in enumerate((1.0, 1.25, 0.8))]; [R.lock(b, (3.0 * s, y + 3.0 - 0.6 * i, z - 2 + 2.2 * i), (s, 0.9, 0.5), 1.9, 0.5, 0.25, "abD", n=1) for s in L_R for i in range(3)]; R.box(b, (-2.4, y + 4.4, z + 1.8), (2.6, 0.3, 1.9), "leaf", (-16, 30, 14)); return R
@mob
def venom_spider():
    """Thin in the leg and swollen behind; what is in her shows through."""
    R = spider({"ab": ((82, 96, 58), "chitin"), "abD": ((54, 62, 46), "chitin"), "th": ((64, 72, 52), "chitin"), "leg": ((70, 80, 54), "chitin"), "legD": ((42, 48, 38), "chitin"), "band": ((168, 152, 74), "chitin"), "iris": ((206, 190, 96), "lit"), "sac": ((170, 186, 92), "jelly"), "fang": ((146, 158, 84), "thorn")}, ab=(7.4, 8.6, 9.4), th=(4.8, 3.2, 5.2), rise=11.2, reach=13.6, w=(1.3, 0.55), y=5.6, hair=False, fang=3.4); b = "body"; x, y, z = R.c
    [R.box(b, (0, y + 4.4 - 0.4 * abs(i - 1), z - 2.8 + 2.6 * i), (3.4 - 0.5 * abs(i - 1), 0.8, 1.0), "band", (-10, 0, 0)) for i in range(3)]; [R.soft(b, (3.4 * s, y + 0.3 + 0.5 * (i % 2), z - 2.2 + 2.4 * i), (1.6, 2.6 - 0.4 * abs(i - 1), 2.0), "sac", (-10, 0, 0)) for s in L_R for i in range(3)]; [R.box("head", (1.1 * s, 1.1, -6.6), (0.6, 0.9, 0.6), "sac") for s in L_R]; return R
@mob
def web_weaver():
    """She is never without her work: thread wound on her, and what was wrapped last."""
    R = spider({"ab": ((84, 72, 92), "pelt"), "abD": ((56, 48, 64), "pelt"), "th": ((70, 60, 76), "pelt"), "leg": ((64, 56, 70), "pelt"), "legD": ((44, 38, 50), "chitin"), "band": ((178, 168, 172), "pelt"), "iris": ((188, 132, 178), "lit"), "silk": ((200, 196, 186), "rope"), "silkD": ((164, 160, 156), "rope"), "mark": ((188, 178, 184), "pelt")}, ab=(8.8, 8.0, 9.4), rise=9.8); b = "body"; x, y, z = R.c
    R.box(b, (0, y + 4.9, z - 0.6), (1.2, 0.7, 6.0), "mark", (-10, 0, 0)); [R.box(b, (1.6 * s, y + 4.5, z - 2.2 + 2.6 * i), (2.6, 0.7, 0.9), "mark", (-10, 30 * s, -12 * s)) for s in L_R for i in range(2)]
    R.soft(b, (-2.8, y + 6.2, z + 2.0), (3.2, 3.2, 6.0), "silk", (-4, 24, 8)); [R.box(b, (-2.8 + 0.45 * q, y + 6.2, z + 2.0 + 1.5 * q), (3.5, 3.5, 0.6), "silkD", (-4, 24, 8 + 10 * q)) for q in (-1, 0, 1)]; R.soft(b, (2.6, y + 5.4, z + 2.8), (2.4, 2.4, 3.4), "silk", (0, -30, -10)); [R.spar(b, (1.4 * i, y - 1.6, z + 5.0), aim(0.25 * i, -0.45, 1), 5.0, 0.25, "silkD") for i in (-1, 0, 1)]; return R
