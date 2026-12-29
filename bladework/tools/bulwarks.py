"""방어, the second two (docs/arcania/boss_redesign.md).

  db_spare_bronze  청동 태엽 거상   a bronze giant that somebody wound up once. There is a room in its belly, and in the room wheels are going round; above the hips it turns like a turret, and its forearms are pistons. At 60% the doors go, and the spring comes out.     To do: when it runs down it winds itself. The key is in its back: three blows there, and it all runs off at once
  db_spare_crab    산호 대게왕      a crab with a wreck for a shell. At 60% the wreck breaks up; it keeps the anchor.     To do: it gets up on its hind legs to come down on you with all of it. Stay, and strike the belly: over it goes, onto its own ship

    python3 tools/bulwarks.py out_dir [key]"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB, lancers as LC, wardens as WD
from bosskit import A, Rig, Clip
from bigbody import Body, blob, round_
from flurry import aim
from rig import flip
Z = (0, 0, 0)
PAL = {**WD.PAL, "brz": ((158, 116, 68), "cast"), "brzD": ((106, 80, 56), "cast"), "room": ((190, 104, 48), "glow"), "stm": ((236, 233, 224), "mist"), "stmD": ((212, 211, 206), "mist"), "frt": ((236, 236, 222), "mist"), "frtD": ((172, 198, 200), "mist"), "brzL": ((190, 152, 90), "trim"), "cog": ((168, 130, 72), "trim"), "cogD": ((118, 92, 62), "trim"), "stl": ((132, 132, 138), "iron"), "hole": ((26, 22, 24), "soil"), "spr": ((176, 172, 166), "trim"), "dialc": ((176, 160, 122), "tomb"),
       "csh": ((62, 82, 98), "hide"), "cshD": ((42, 56, 74), "hide"), "cshL": ((104, 122, 126), "hide"), "claw": ((132, 76, 62), "hide"), "clawD": ((84, 50, 54), "hide"), "clawL": ((178, 128, 100), "hide"), "tip": ((52, 42, 48), "bone"), "cbel": ((206, 188, 152), "hide"), "cbelD": ((168, 146, 116), "hide"),
       "hul": ((112, 88, 68), "bark"), "hulD": ((76, 60, 52), "bark"), "hulL": ((146, 122, 94), "bark"), "sailc": ((196, 184, 154), "silk"), "sailD": ((150, 138, 118), "silk"), "cor": ((160, 84, 76), "soil"), "corL": ((202, 146, 122), "soil"), "corP": ((118, 76, 98), "soil"), "chn": ((92, 92, 100), "iron"), "chnD": ((66, 66, 76), "iron")}
@K.style
def cast(w, h, f, base, seed, g):
    """Cast bronze, handled for a thousand years: warm on the swell of it, brown below, and green only where rain has run or stood."""
    n = K.hsh(w, h, seed); y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None]; v = 1.10 - 0.24 * y - 0.12 * x ** 2 + 0.05 * n + 0.07 * BB.blotch(w, h, seed); c = np.asarray(base, float) * v[..., None]; run = np.array([K._hash(q, 2, seed) for q in range(w)])[None]; k = np.clip((run - 0.72) * 3.2, 0, 1) * np.clip(y * 1.5 - 0.35 * n, 0, 1); k = np.maximum(k, (y > 0.90) * 0.55 * (n > 0.35)); c = K.mix(c, (88, 124, 108), 0.72 * k * np.ones((h, w)))
    c[0] = c[0] * 1.20; c[-1] = c[-1] * 0.74; return c, None
@K.style
def mist(w, h, f, base, seed, g):
    """Steam, froth: thick in the middle of it, and full of holes where it thins."""
    y, x = np.mgrid[0:h, 0:w]; u, v = (x + 0.5) / w * 2 - 1, (y + 0.5) / h * 2 - 1; e = np.maximum(np.abs(u), np.abs(v)); n = K.hsh(w, h, seed); b = BB.blotch(w, h, seed); c = np.asarray(base, float) * (0.97 + 0.05 * b - 0.05 * (v > 0.2) + 0.03 * n)[..., None]; return c / K.FACE_LIT[f] * (0.80, 1.0, 0.92, 0.96, 1.06, 0.70)[f], np.where(np.hypot(u, v) + 0.45 * n > 1.18, 0, 255)
def cog(R, b, c, r, t, kind="cog", n=10, ax="z", hub="cogD", spokes=2, wide=0.2):
    """A wheel with teeth: rim, spokes, hub."""
    c = A(*c); i = "xyz".index(ax); o = [j for j in range(3) if j != i]; w = 2 * r * math.tan(math.pi / n) * 1.04
    def bx(rad, long_, wd, th, a, k):
        s = [0, 0, 0]; s[i] = th; s[o[0]] = wd; s[o[1]] = long_; p = c.copy(); p[o[1]] += rad; rt = [0, 0, 0]; rt[i] = a; R.cube(b, tuple(p - A(*s) / 2), tuple(s), k, rot=tuple(rt), pivot=tuple(c))
    for q in range(n): a = 360 / n * q; bx(r * (1 - wide / 2), r * wide, w, t, a, kind); bx(r + r * 0.07 + 0.3, r * 0.17 + 0.9, w * 0.5, t * 0.8, a, kind if q % 2 else hub)
    for q in range(spokes): bx(0, 2 * r * (1 - wide * 0.6), max(1.2, r * 0.22), t * 0.6, 180 / spokes * q, hub)
    round_(R, b, tuple(c), max(1.2, r * 0.24), t * 1.5, "brzL", ax)

# ================================================================ 태엽 거상
class Colossus(Body):
    """kx: how far the key has turned, dl: the hand of the dial, xr xl: how far the piston is out, tw: the turret; the wheels go by themselves."""
    def seq(s, L, *ks, loop=False, late=1.0):
        c = super().seq(L, *ks, loop=loop, late=late); full = [(t, {**s.st, **p}, *(e or ["io"])) for t, p, *e in ks]
        c.key("key", *[(t, (0, 0, p["kx"]), e) for t, p, e in full]); c.key("needle", *[(t, (0, 0, p["dl"]), e) for t, p, e in full])
        for sd in "rl": c.key(f"hand_{sd}.p", *[(t, (0, -p["x" + sd], 0), e) for t, p, e in full]); c.key(f"mid_{sd}.p", *[(t, (0, -max(0, p["x" + sd]) * 0.55, 0), e) for t, p, e in full])
        c.key("spine", *[(t, (0, p["tw"], 0), e) for t, p, e in full])
        n = max(1, round(L / 1.6)); g = 360 * n
        for k, q in (("cogA", 1), ("cogB", -2), ("cogC", -3), ("p2_sawr", 3), ("p2_sawl", -3)): ax = 0 if "saw" in k else 2; c.key(k, (0, Z, "l"), (L, tuple(g * q if j == ax else 0 for j in range(3)), "l"))
        return c
BRONZE = Colossus(hh=20, lx=7.4, a=9.6, b=9.2, sy=51, sx=20.5, ua=15, fa=15, hand=5, cy=42, ny=57.5, nz=-2, hy=59, hz=-3, jy=60, jz=-8)
BRONZE.st = dict(by=Z, bp=(0, -1.6, 0), hp=Z, sp=(5, 0, 0), ch=(5, 0, 0), nk=(0, 0, 0), hd=(-6, 0, 0), jw=Z, ar=((-14, -16, 6), 34, (4, 0), 0.8), al=((-14, -16, 6), 34, (4, 0), 0.8), fr=(-3, 0, 0), fl=(3, 0, 0), kx=0, dl=0, xr=0, xl=0, tw=0)
def colossus():
    R = Rig("taeyeop", 1024, PAL, 2); B = BRONZE; B.bones(R); b = R.bone; ch = []
    blob(R, "hips", (0, 18.6, 0), (19, 7.6, 14), "brzD"); round_(R, "hips", (0, 22.6, 0), 9.8, 2.6, "ironD", n=3); cog(R, "hips", (0, 24.6, 0), 10.4, 2.0, "cogD", 14, "y", "ironD", 0)
    for i, x in enumerate((-6.4, 0, 6.4)):
        for z, k in ((-7.6, "f"), (7.4, "b")): q = f"tasset{k}{i}"; ch.append([q + "_0", q + "_1"]); R.tail(ch[-1], "hips", (x, 21.6, z), (0.05 * x, -1, -0.12 if z < 0 else 0.12), (6.4, 5.8), (6.0, 6.8), (1.8, 1.4), ("brz", "brzD")[i % 2])
    # the room in its belly: hoops, uprights, a back wall, and nothing in front but the doors
    round_(R, "spine", (0, 27.2, 0), 11.6, 2.8, "brz", n=3); round_(R, "spine", (0, 42.4, 0), 12.4, 3.2, "brz", n=3); R.cube("spine", (-9.4, 28, 3.8), (18.8, 14, 5.2), "brzD"); R.cube("spine", (-9.6, 28, 2.6), (19.2, 14, 1.4), "hole"); R.cube("spine", (-7.6, 29.8, 2.2), (15.2, 10.6, 0.6), "room")
    for s in (-1, 1): R.cube("spine", (10.6 * s - 1.4, 28, -4.6), (2.8, 14, 10.4), "brz"); R.cube("spine", (9.6 * s - 1.2, 28, -7.4), (2.4, 14, 2.4), "brzL"); [R.cube("spine", (11.8 * s - 0.6, y, -3.4), (1.2, 1.6, 8), "brzL") for y in (30.6, 35, 39.4)]
    [round_(R, "spine", (x, 35, 9.6), 1.5, 15, "stl") for x in (-6, -2, 2, 6)]
    cog(R, b("cogA", "spine", (-2.8, 35.2, -4.2)), (-2.8, 35.2, -4.2), 6.6, 2.6, "brzL", 12, wide=0.26); cog(R, b("cogB", "spine", (5.8, 31.4, -6.0)), (5.8, 31.4, -6.0), 3.6, 2.0, "spr", 8, spokes=1); cog(R, b("cogC", "spine", (5.4, 38.8, -4.6)), (5.4, 38.8, -4.6), 3.0, 2.0, "cog", 8, spokes=1)
    for s, sd in ((-1, "r"), (1, "l")):                                                                  # (doors: shut, and then not)
        for form in ("p1", "p2"):
            d = b(f"{form}_door_{sd}", "spine", (9.4 * s, 35, -8.4), Z if form == "p1" else (8 * s, 112 * s, -16)); R.cube(d, (min(9.4 * s, 0.3 * s), 28.6, -9.6), (9.1, 1.8, 1.6), "brzL"); R.cube(d, (min(9.4 * s, 0.3 * s), 39.4, -9.6), (9.1, 1.8, 1.6), "brzL"); [R.cube(d, (x * s - 0.7, 29, -9.4), (1.4, 12, 1.3), "brz", rot=(0, 0, 0) if form == "p1" else (0, 0, 9 * s * (1 + k)), pivot=(x * s, 29, -9)) for k, x in enumerate((3.4, 7.0))]; R.cube(d, (8.0 * s - 0.9 + 0.6 * s, 28.4, -9.8), (1.8, 13, 2.0), "brzL"); form == "p1" and R.cube(d, (0.4 * s - 0.4, 33.6, -10.2), (1.6, 2.8, 1.0), "brzD")
    sp = b("p2_spring", "spine", (0, 34, -6))                                                           # (a spring with nothing left to hold it)
    for x, y, a0, bend, n, w in ((-4, 37, (-70, 16, 0), (-26, 3, 0), 15, 4.2), (4, 33, (-112, -14, 0), (27, -4, 0), 12, 3.6), (1, 41, (-40, -6, 0), (-33, -3, 0), 11, 3.0)): R.curve(sp, (x, y, -4), a0, n, 4.2, w, w * 0.7, bend, "spr", 0.9, 0.7)
    for x, y, z, r, rt in ((-10.5, 40, -8, 3.6, 24), (10.8, 30, -7, 4.2, -30)): q = b(f"p2_bit{int(x > 0)}", "spine", (x, y, z), (rt, rt, 0)); cog(R, q, (x, y, z), r, 1.6, "cog", 8, spokes=1)
    # the chest of an old hero, riveted; a dial where the heart would be
    blob(R, "chest", (0, 50, 0.6), (32, 15.6, 20), "brz"); blob(R, "chest", (0, 45.4, 0), (25, 6, 18), "brzD"); blob(R, "chest", (0, 57.2, 1), (21, 4.4, 15), "brzD"); round_(R, "chest", (0, 58.8, -1.6), 7.2, 2.6, "brzL", n=3)
    for s in (-1, 1):
        blob(R, "chest", (7.6 * s, 51.4, -8.4), (13.4, 9.6, 5.6), "brz", rot=(0, 0, 6 * s)); R.cube("chest", (7.8 * s - 6.6, 45.6, -10.6), (13.2, 1.5, 3), "brzL", rot=(0, 0, 9 * s), pivot=(7.8 * s, 46, -9)); [R.cube("chest", (s * (3.4 + 3.0 * q) - 0.6, 55.2 + 0.2 * q, -10.8), (1.2, 1.2, 0.9), "brzL") for q in range(4)]
    round_(R, "chest", (0, 50.4, -10.8), 4.9, 1.8, "brzL", "z", 3); round_(R, "chest", (0, 50.4, -11.6), 4.0, 0.7, "dialc", "z", 3); [R.cube("chest", (-0.3, 53.2, -12.2), (0.6, 0.9, 0.3), "tip", rot=(0, 0, a), pivot=(0, 50.4, -12)) for a in range(-120, 121, 40)]; n = b("needle", "chest", (0, 50.4, -12.2), (0, 0, 118)); R.cube(n, (-0.4, 49.6, -12.6), (0.8, 4.2, 0.5), "claw")
    for x, h, w in ((-9.5, 13, 2.6), (-4.6, 17, 2.9), (4.6, 15, 2.9), (9.5, 11, 2.6)): round_(R, "chest", (x, 57 + h / 2, 7.4), w, h, "brzD"); round_(R, "chest", (x, 57 + h, 7.4), w + 0.8, 1.8, "brzL"); round_(R, "chest", (x, 58.1 + h, 7.4), w * 0.6, 0.4, "hole")
    round_(R, "chest", (0, 49.6, 10.6), 6.6, 3.4, "brzD", "z", 3); round_(R, "chest", (0, 49.6, 12.4), 4.4, 1.6, "brzL", "z", 3)
    k = b("key", "chest", (0, 49.6, 12)); round_(R, k, (0, 49.6, 17.4), 1.9, 12, "brzL", "z"); round_(R, k, (0, 49.6, 22.4), 3.0, 3.0, "brzL", "z", 3); R.cube(k, (-4.4, 48.0, 20.8), (8.8, 3.2, 3.2), "brzL")
    for s in (-1, 1):
        for q in range(8): a = math.radians(45 * q); R.cube(k, (9.6 * s + 5.4 * math.sin(a) - 2.4, 49.6 + 6.6 * math.cos(a) - 1.4, 21.0), (4.8, 2.8, 2.8), ("brzL", "brz")[q % 2], rot=(0, 0, 45 * q), pivot=(9.6 * s + 5.4 * math.sin(a), 49.6 + 6.6 * math.cos(a), 22))
    # the head: a helm with a man's face cast in it, a wheel for a crest, pipes for a beard
    h = "head"; round_(R, "neck", (0, 59.6, -2.4), 4.8, 5, "brzD", n=3); blob(R, h, (0, 66.6, -3.2), (12.6, 13.4, 13.4), "brz"); R.cube(h, (-5.2, 61.6, -10.8), (10.4, 8.6, 2.6), "brzD"); R.cube(h, (-6.6, 69.2, -11.4), (13.2, 2.6, 4), "brzL", rot=(-8, 0, 0), pivot=(0, 70, -9)); R.cube(h, (-1.1, 63.4, -12.2), (2.2, 7, 2.4), "brzL", rot=(-6, 0, 0), pivot=(0, 69, -11))
    for s in (-1, 1): R.cube(h, (3.3 * s - 1.9, 66.6, -11.2), (3.8, 1.9, 0.9), "hole", rot=(0, 0, 7 * s), pivot=(3.3 * s, 67.4, -11)); R.cube(h, (3.2 * s - 1.1, 67.0, -11.5), (2.2, 0.9, 0.7), "eyeo", rot=(0, 0, 7 * s), pivot=(3.3 * s, 67.4, -11)); R.cube(h, (4.9 * s - 1.2, 60.8, -11.4), (2.4, 6.0, 3.0), "brz", rot=(0, 0, -6 * s), pivot=(4.9 * s, 64, -10)); cog(R, h, (6.7 * s, 66.6, -3.4), 3.6, 1.6, "brzL", 8, "x", spokes=1); R.cube(h, (6.4 * s - 0.8, 60.4, -9.4), (1.6, 8.6, 8), "brz", rot=(0, 8 * s, 0), pivot=(6.4 * s, 65, -6))
    for q in range(9): a = math.radians(-58 + 21 * q); y, z = 66 + 8.4 * math.cos(a), -2.6 + 9.4 * math.sin(a); R.cube(h, (-1.3, y - 1.6, z - 2.0), (2.6, 3.4, 4.0), "cog", rot=(-math.degrees(a), 0, 0), pivot=(0, y, z)); R.cube(h, (-1.0, y + 1.4, z - 1.1), (2.0, 3.6, 2.2), "cogD", rot=(-math.degrees(a), 0, 0), pivot=(0, y, z))
    R.cube("jaw", (-4.6, 58.6, -11.0), (9.2, 3.2, 3.0), "brz"); [round_(R, "jaw", (x, 57.4 + 0.45 * abs(x), -11.4 + 0.16 * abs(x)), 0.95, 8.4 - 0.9 * abs(x), "brzL" if i % 2 else "brzD") for i, x in enumerate((-4, -2, 0, 2, 4))]
    for sd, s in (("r", -1), ("l", 1)):
        X = 20.5 * s; ar, fo, ha = f"arm_{sd}", f"fore_{sd}", f"hand_{sd}"
        blob(R, ar, (X - 0.4 * s, 52.4, 0), (13, 12, 14), "brz"); round_(R, ar, (X + 0.4 * s, 47.4, 0), 6.4, 2.0, "brzL", n=3); cog(R, ar, (X + 6.4 * s, 52.0, 0), 4.4, 2.0, "cog", 9, "x", spokes=2); [R.cube(ar, (X + (2.4 + 1.2 * q) * s - 3.4, 57.6 - 1.2 * q, -5.0 + 0.5 * q), (6.8, 1.6, 10 - q), "brzL", rot=(0, 0, -24 * s), pivot=(X, 57, 0)) for q in range(2)]
        round_(R, ar, (X, 42.4, 0), 3.4, 10, "ironD"); [round_(R, ar, (X + x, 42, z), 1.2, 10, "stl") for x, z in ((3.4 * s, -2.4), (3.4 * s, 2.4), (-2.6 * s, -3))]; round_(R, fo, (X, 36, 0), 4.6, 9.4, "brzD", "x", 2)
        round_(R, fo, (X, 28.6, 0), 5.8, 13, "brz", n=3); [round_(R, fo, (X, y, 0), 6.6, 1.7, "brzL", n=3) for y in (34, 28.4, 22.8)]; [R.cube(fo, (X + 5.2 * s - 0.8, 23.4, z - 0.8), (2.0, 10, 1.6), "stl") for z in (-2.8, 2.8)]
        b(f"mid_{sd}", fo, (X, 28, 0)); round_(R, f"mid_{sd}", (X, 28, 0), 4.2, 13, "ironD"); round_(R, f"mid_{sd}", (X, 22.4, 0), 4.8, 1.8, "brzL"); round_(R, ha, (X, 27.6, 0), 3.2, 14, "stl"); [round_(R, ha, (X + 3.4 * math.sin(a), 27.4, 3.4 * math.cos(a)), 0.8, 13, "spr") for a in (0.8, 2.9, 5.0)]; round_(R, ha, (X, 20.8, 0), 5.0, 2.4, "brzL", n=3); blob(R, ha, (X, 17.4, 0), (8.6, 6.4, 10.4), "brz"); R.cube(ha, (X + 4.0 * s - 0.8, 14.8, -4.6), (1.8, 5, 9.2), "brzL"); B.fingers(R, sd, "brzD", 3.3, 3.5)
        q = b(f"p2_saw{sd}", fo, (X + 8.2 * s, 27.4, 0)); cog(R, q, (X + 8.2 * s, 27.4, 0), 9.4, 1.8, "stl", 14, "x", "ironD", 2, 0.24)
        x = 7.4 * s; blob(R, f"thigh_{sd}", (x + 0.4 * s, 15.6, 0), (9.6, 10, 11.4), "brz"); round_(R, f"shin_{sd}", (x, 10.6, 0), 3.8, 9.6, "ironD", "x", 2); cog(R, f"shin_{sd}", (x + 5.0 * s, 10.6, 0), 3.4, 1.6, "brzL", 8, "x", spokes=1); round_(R, f"shin_{sd}", (x, 6.0, 0), 5.0, 6.4, "brz", n=3); round_(R, f"shin_{sd}", (x, 3.4, 0), 6.0, 2.2, "brzL", n=3); R.cube(f"shin_{sd}", (x - 3.0, 4.4, -6.6), (6, 7.6, 2.4), "brzL", rot=(-6, 0, 0), pivot=(x, 8, -5))
        R.cube(f"foot_{sd}", (x - 5.6, 0, -9.6), (11.2, 3.0, 16.6), "brzD"); R.cube(f"foot_{sd}", (x - 4.8, 2.8, -7.8), (9.6, 1.8, 13), "brz"); [R.cube(f"foot_{sd}", (x + 3.7 * t - 1.6, 0, -11.6), (3.2, 2.4, 2.4), "brzL") for t in (-1, 0, 1)]
    return R, ch

# ================================================================ 대게왕
LEGZ = (-9.5, -3.2, 3.2, 9.6); FAN = (30, 9, -10, -31); REACH = (39, 45, 44, 38); C0, L1, L2, L3 = 4.0, 17.0, 13.0, 13.0; HIPX, HIPY = 15.0, 19.0
def feet(d=Z, **k):
    """Every foot moved by d; and those named (r0 .. l3) by as much again: (out to its left, up, ahead)."""
    return {f"{s}{i}": tuple(np.add(d, k.get(f"{s}{i}", Z))) for s in "rl" for i in range(4)}
class Crab:
    st = dict(by=Z, bp=(0, 0, 0), rt=Z, rp=Z, cr=(58, 10, 64, 12, 20), cl=(62, -4, 52, -4, 16), ey=Z, ab=0, sh=Z, an=(150, -60), **feet())
    def seq(s, L, *ks, loop=False):
        c = Clip(L, loop); full = [(t, {**s.st, **p}, *(e or ["io"])) for t, p, *e in ks]
        for q, n, d in (("rt", "root", 0), ("rp", "root.p", 0), ("by", "body", 0), ("bp", "body.p", 0), ("sh", "ship", 0.06)): c.key(n, *[(t, p[q], e) for t, p, e in full], late=d)
        for sd, q in (("r", -1), ("l", 1)):
            f = lambda n, g, late=0: c.key(f"{n}_{sd}", *[(t, g(*p["c" + sd]), e) for t, p, e in full], late=late); f("ca", lambda o, up, el, wr, op: (-up, -q * o, 0)); f("cb", lambda o, up, el, wr, op: (0, q * el, 0), 0.01); f("cc", lambda o, up, el, wr, op: (-wr, q * 8, q * 0.25 * o), 0.02); f("cd", lambda o, up, el, wr, op: (0, -q * op, 0), 0.02)
            c.key(f"eye_{sd}", *[(t, tuple(A(*p["ey"]) * [1, 1, 1]), e) for t, p, e in full], late=0.05)
        c.key("flap", *[(t, (p["ab"], 0, 0), e) for t, p, e in full]); c._anchor = [(t, p["an"], e) for t, p, e in full]
        for f_ in feet(): c.key("_" + f_, *[(t, p[f_], e) for t, p, e in full])
        return c
    def legs(s, c, R):
        """Eight feet where they were put; four joints between each and the shell."""
        keep = {n: R.bones[n] for n in ("root", "body")}; full = R.bones; n = len(c.T); F = {k: c.C.pop("_" + k) for k in feet()}; out = {}
        for i in range(n):
            R.bones = keep; q_ = R.fk(c.pose(c.T[min(i, n - 1)] if not c.loop or i < n - 1 else 0)); R.bones = full; W = np.linalg.inv(q_["body"]) @ q_["root"]
            for k, g in F.items():
                q = 1 if k[0] == "l" else -1; j = int(k[1]); a = math.radians(FAN[j]); dx, up, ahead = g[i]; goal = A(q * (HIPX + REACH[j] * math.cos(a)) + dx, 1.0 + up, LEGZ[j] - REACH[j] * math.sin(a) - ahead); f = c._free[i] if hasattr(c, "_free") else 0
                v = (W @ np.append(flip(goal), 1))[:3]
                if f: v = v * (1 - f) + f * flip(goal + A(-q * 12 + 5 * math.sin(c.T[i] * 9 + j * 1.7 + q), 14 + 11 * math.sin(c.T[i] * 11 + 2.1 * j + q), 0))       # (on its back they go on walking)
                v = v - flip(A(q * HIPX, HIPY, LEGZ[j])); r = math.hypot(v[0], v[2]); y = math.atan2(q * v[2] / r, -q * v[0] / r); y = max(-1.25, min(1.25, y)); th = math.radians(-74 if not f else -74 + 40 * f); X, Y = r - C0 - L3 * math.cos(th), v[1] - L3 * math.sin(th); d = min(max(math.hypot(X, Y), abs(L1 - L2) + 0.6), L1 + L2 - 0.05); e0 = math.atan2(Y, X); e1 = e0 + math.acos(max(-1, min(1, (L1 ** 2 + d * d - L2 ** 2) / (2 * L1 * d)))); kx, ky = L1 * math.cos(e1), L1 * math.sin(e1); e2 = math.atan2(d * math.sin(e0) - ky, d * math.cos(e0) - kx); D = math.degrees
                for nm, val in (("a", (0, -D(y), 0)), ("b", (0, 0, -q * D(e1))), ("c", (0, 0, -q * D(e2 - e1))), ("d", (0, 0, -q * D(th - e2)))): out.setdefault(f"lg{j}{nm}_{k[0]}", np.zeros((n, 3)))[i] = val
        c.C.update(out); return c
    def rest(s, c, R):
        """Upside down it lies on the wreck, not in the ground."""
        if not hasattr(c, "_free"): return c
        names = [n for n in R.bones if n.startswith(("p1_hull", "shellb", "p2_rib"))]; pts = {}
        for n in names: pts[n] = np.array([np.append(flip(A(*q["o"]) + A(*q["s"]) * [i, j, k]), 1) for q in R.bones[n]["cubes"] for i in (0, 1) for j in (0, 1) for k in (0, 1)]).T
        for i in range(len(c.T)):
            if c._free[i] <= 0: continue
            F = R.fk(c.pose(c.T[i])); lo = min((F[n] @ p)[1].min() for n, p in pts.items()); c.C["body.p"][i, 1] -= (lo + 5) * min(1, c._free[i] * 1.4)
        return c
    def done(s, c, R, chains):
        if not hasattr(c, "_anchor"): return c
        if hasattr(c, "_over"): t0, t1, t2, t3 = c._over; c._free = np.clip(np.minimum((c.T - t0) / (t1 - t0), (t3 - c.T) / max(1e-3, t3 - t2)), 0, 1); s.rest(c, R)
        s.legs(c, R); c.sway(R, chains); return BB.rope(R, c, CHAIN, c._anchor, getattr(c, "_lag", 0.035), 1.6)
CHAIN = [f"p2_chn{i}" for i in range(7)]
def leg(R, j, sd):
    q = 1 if sd == "l" else -1; z = LEGZ[j]; x = q * HIPX; n = [f"lg{j}{k}_{sd}" for k in "abcd"]; y = HIPY; big = 1.0 if j in (1, 2) else 0.92
    def seg(b, x0, L, w0, h0, w1, h1, kind, top):
        for k in range(3): u = (k + 0.5) / 3; w, h = w0 + (w1 - w0) * u, h0 + (h1 - h0) * u; R.cube(b, (x0 + (q * L * k / 3 if q > 0 else -L * (k + 1) / 3), y - h / 2, z - w / 2), (L / 3 + 0.2, h, w), kind if k else "clawD")
        R.cube(b, (x0 + (0.8 if q > 0 else -L + 0.8), y + h0 * 0.36, z - w0 * 0.22), (L - 1.6, h0 * 0.28, w0 * 0.44), top)
    R.bone(n[0], "body", (x, y, z)); blob(R, n[0], (x + q * 1.6, y, z), (6.4, 6.4, 6.4), "cshD"); x += q * C0; R.bone(n[1], n[0], (x, y, z)); seg(n[1], x, L1, 5.4 * big, 6.8 * big, 4.8 * big, 5.4 * big, "csh", "cshL"); [R.curve(n[1], (x + q * (4 + 5 * k), y + 3.0, z), aim(0.35 * q, 1, 0), 2, 1.9, 1.7, 0.6, Z, "tip") for k in range(3)]
    x += q * L1; R.bone(n[2], n[1], (x, y, z)); blob(R, n[2], (x, y, z), (5.4, 5.6, 5.2), "clawD"); seg(n[2], x, L2, 4.6 * big, 5.2 * big, 4.0 * big, 4.2 * big, "csh", "claw"); x += q * L2; R.bone(n[3], n[2], (x, y, z)); blob(R, n[3], (x, y, z), (4.4, 4.4, 4.2), "clawD"); R.cube(n[3], (min(x, x + q * 6), y - 1.9, z - 1.7), (6, 3.8, 3.4), "claw"); R.cube(n[3], (min(x + q * 5.6, x + q * 10), y - 1.3, z - 1.15), (4.4, 2.6, 2.3), "clawD"); R.cube(n[3], (min(x + q * 9.6, x + q * L3), y - 0.75, z - 0.7), (L3 - 9.6, 1.5, 1.4), "tip")
def pincer(R, sd, k):
    """k: how big. The right is for breaking, the left for cutting."""
    q = 1 if sd == "l" else -1; crush = sd == "r"; p = A(q * 13.0, 19.5, -11.0); a, b_, c_, d = (f"{n}_{sd}" for n in ("ca", "cb", "cc", "cd")); R.bone(a, "body", tuple(p)); blob(R, a, tuple(p), (7.6, 7.6, 7.6), "cshD"); blob(R, a, tuple(p + [0, 0, -7.4]), (7.4 * k, 8 * k, 13), "csh"); [R.curve(a, tuple(p + [2.6 * q * k, 2.6 * k, -5 - 4 * j]), aim(0.8 * q, 0.7, -0.3), 2, 2.2, 2.0, 0.7, Z, "tip") for j in range(2)]
    p = p + [0, 0, -14]; R.bone(b_, a, tuple(p)); blob(R, b_, tuple(p), (8 * k, 8 * k, 8 * k), "clawD"); blob(R, b_, tuple(p + [0, 0, -4.6]), (8.4 * k, 9 * k, 7.4), "claw"); R.curve(b_, tuple(p + [-2.6 * q * k, 2.4, -4]), aim(-0.9 * q, 0.5, -0.5), 2, 2.6, 2.2, 0.7, Z, "tip")
    p = p + [0, 0, -8.6]; R.bone(c_, b_, tuple(p)); w, h = (13.4, 17.0) if crush else (10.4, 13.6); L = 17 if crush else 18; blob(R, c_, tuple(p + [0, 0, -L * 0.36]), (w, h, L * 0.9), "claw"); blob(R, c_, tuple(p + [-q * 0.6, h * 0.30, -L * 0.40]), (w * 0.72, h * 0.52, L * 0.72), "clawL"); blob(R, c_, tuple(p + [q * 0.8, -h * 0.36, -L * 0.36]), (w * 0.7, h * 0.34, L * 0.7), "clawD")
    for j in range(4): R.curve(c_, tuple(p + [q * w * 0.36, h * (0.36 - 0.10 * j), -2.5 - 3.2 * j]), aim(0.8 * q, 0.55, -0.2), 2, 2.0, 2.1, 0.8, Z, ("clawL", "tip")[j % 2])
    # the fixed finger outside, the moving one inside; what they bite with between them
    o = p + [q * w * 0.24, -1.0, -L * 0.74]; n_ = 6; R.curve(c_, tuple(o), aim(0.10 * q, -0.10, -1), n_, 5.0 if crush else 5.6, 7.6 if crush else 5.8, 2.0, (0, -7 * q * -1, 0) if False else (3, 0, 0), "claw", 8.4 if crush else 6.4, 2.2); [R.cube(c_, tuple(o + [-q * (3.0 - 0.32 * j) - 1.1, -1.4, -3.6 - 3.6 * j]), (2.2, 2.8 - 0.3 * j, 2.6), "tusk") for j in range(5)]
    e = p + [-q * w * 0.30, 1.4, -L * 0.72]; R.bone(d, c_, tuple(e)); blob(R, d, tuple(e), (6.4, 8.4, 6), "clawD"); R.curve(d, tuple(e), aim(-0.10 * q, 0.14, -1), n_, 4.8 if crush else 5.4, 6.6 if crush else 5.0, 1.8, (-4, 0, 0), "claw", 7.6 if crush else 5.8, 2.0); [R.cube(d, tuple(e + [q * (2.5 - 0.3 * j) - 1.0, -0.6, -4.0 - 3.6 * j]), (2.0, 2.6 - 0.3 * j, 2.4), "tusk") for j in range(5)]
def coral(R, b, p, d, s, kind, r):
    """A bush of it: thin arms out of one foot, each with stubs on it."""
    d = A(*d) / np.linalg.norm(d); p = A(*p); k2 = {"cor": "corL", "corP": "corL", "corL": "sailc"}[kind]; blob(R, b, tuple(p), (4.4 * s, 3.0 * s, 4.4 * s), kind)
    for i in range(5):
        a = i * 2.4 + r.uniform(-0.3, 0.3); v = d + 0.75 * A(math.cos(a), 0.2 * math.sin(3 * a), math.sin(a)) * r.uniform(0.7, 1.2); v = v / np.linalg.norm(v); L = 3.1 * s * r.uniform(0.8, 1.25); e, _ = R.curve(b, tuple(p), aim(*v), 3, L, 1.7 * s, 0.8 * s, tuple(r.uniform(-9, 9, 3)), kind); w = np.cross(v, A(0.3, 0.5, 0.8)); w = w / np.linalg.norm(w); q = p + v * L * 1.35; R.curve(b, tuple(q), aim(*(v + 1.1 * w)), 2, 1.6 * s, 1.0 * s, 0.7 * s, (0, 0, 0), k2); R.curve(b, tuple(p + v * L * 1.9), aim(*(v - 1.2 * w)), 1, 1.8 * s, 0.8 * s, 0.7 * s, (0, 0, 0), k2)
def crab():
    R = Rig("daege", 1024, PAL, 2); b = R.bone; ch = []; r = np.random.default_rng(72); b("root", None, Z); b("body", "root", (0, 20, 0)); b("shellb", "body", (0, 20, 0)); S = "shellb"
    # the shell: broader than long, humped, spined along its edge
    blob(R, S, (0, 22, 0), (38, 14, 28), "csh"); blob(R, S, (0, 27.2, 1), (30, 7, 23), "cshD"); blob(R, S, (0, 21, -10.6), (28, 10, 10), "csh"); blob(R, S, (0, 15.4, 0), (29, 6.4, 23), "cbel"); blob(R, S, (0, 24.6, -9.4), (18, 6, 10), "cshL")
    for s in (-1, 1):
        for j in range(6): a = math.radians(-62 + 25 * j); R.curve(S, (s * 17.6 * math.cos(a * 0.8), 23.6, 12.4 * math.sin(a)), aim(s * math.cos(a), 0.32, math.sin(a)), 3, 3.0, 3.4, 0.9, (0, 0, -7 * s), ("claw", "clawD")[j % 2])
        [blob(R, S, (s * (5 + 5 * j), 29.4 - 0.9 * j, -7.4 + 2 * j), (4.4, 3, 4.4), ("cshL", "csh")[j % 2]) for j in range(3)]
    for j in range(4): R.cube(S, (-10.4 + 0.6 * j, 11.9 + 0.2 * j, -7.4 + 4.6 * j), (20.8 - 1.2 * j, 2.0, 4.3), ("cbel", "cbelD")[j % 2])
    f = b("flap", S, (0, 12.4, 11)); [R.cube(f, (-5.6 + 0.8 * j, 10.8 - 0.1 * j, 8.0 - 3.6 * j), (11.2 - 1.6 * j, 1.8, 3.5), ("cbelD", "cbel")[j % 2]) for j in range(5)]
    # the face: under a ledge of shell, two eyes on stalks, and all that goes on where a mouth is
    R.cube(S, (-11, 23.6, -17.0), (22, 2.6, 4.4), "claw"); [R.curve(S, (x, 24.6, -16.4), aim(0.05 * x, 0.55, -1), 2, 3.0 - 0.12 * abs(x), 2.4, 0.8, Z, "clawD") for x in (-9, -4.4, 0, 4.4, 9)]; R.cube(S, (-7.4, 15.4, -16.0), (14.8, 7.6, 2.4), "clawD")
    for s, sd in ((-1, "r"), (1, "l")):
        e = b(f"eye_{sd}", S, (6.4 * s, 22.6, -15)); R.curve(e, (6.4 * s, 22.4, -15.0), aim(0.45 * s, 1, -0.45), 4, 3.4, 2.4, 2.0, (0, 0, -4 * s), "clawL"); q = (10.6 * s, 32.4, -20.0); blob(R, e, q, (4.6, 4.6, 4.6), "tip"); R.cube(e, (q[0] - 0.5 + 0.6 * s, q[1] - 1.7, q[2] - 2.7), (1.0, 3.4, 0.7), "iris"); R.cube(e, (q[0] - 2.7, q[1] + 1.4, q[2] - 2.9), (5.4, 1.4, 5.2), "clawD", rot=(10, 0, 14 * s), pivot=q)
        for j in range(3): n = f"mp{j}_{sd}"; ch.append([n + "_0", n + "_1"]); R.tail(ch[-1], S, ((1.7 + 2.1 * j) * s, 21.4 - 0.5 * j, -16.6), (0.05 * s, -1, -0.12), (4.4, 3.8 - 0.4 * j), (2.0, 1.2), (1.5, 0.8), ("cbel", "clawL", "cbelD")[j])
        n = f"feel_{sd}"; ch.append([f"{n}_{j}" for j in range(5)]); R.tail(ch[-1], S, (3.2 * s, 25.2, -17.4), (0.5 * s, 0.5, -1), (5.4, 5.4, 5.2, 5.0, 4.8), (1.0, 0.5), (1.0, 0.5), "clawL")
        [leg(R, j, sd) for j in range(4)]; pincer(R, sd, 1.0 if sd == "r" else 0.9)
    [coral(R, S, (x, y, z), d, k, kd, r) for x, y, z, d, k, kd in ((-15.5, 25.6, 5, (-1, 0.8, 0.1), 1.2, "cor"), (14.6, 25.6, 6, (1, 0.8, 0.4), 1.2, "corP"))]
    # what it wears: a merchantman, down by the head, listing to its right
    G = b("ship", S, (0, 28, 2)); H = b("p1_hull", G, (0, 28, 2), (7, 0, 9)); n = 6; ST = lambda u: 13.4 * (1 - 0.9 * max(0, (0.34 - u) / 0.34) ** 2.0) * (1 - 0.16 * max(0, u - 0.6)); z0, LZ = -27.0, 58.0
    round_(R, H, (0, 29.0, 3), 1.7, 54, "hulD", "z"); R.curve(H, (0, 28.6, -23), aim(0, 0.75, -1), 5, 6.4, 3.4, 2.4, (-9, 0, 0), "hulD"); R.cube(H, (-6.4, 31, -13), (12.8, 11, 38), "hole")
    for j in range(5):
        y = 30.0 + 3.5 * j; f_ = (0.50, 0.74, 0.90, 1.0, 1.04)[j]
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n; x0, x1 = ST(u0) * f_, ST(u1) * f_; za, zb = z0 + LZ * u0, z0 + LZ * u1; rise = 3.2 * max(0, 0.30 - (u0 + u1) / 2) / 0.30 + 2.6 * max(0, (u0 + u1) / 2 - 0.6) / 0.4
            for s in (-1, 1):
                if (j, i, s) in ((2, 2, -1), (3, 2, -1), (1, 3, 1), (3, 4, 1), (2, 1, 1), (4, 1, -1), (4, 3, 1)): continue
                L = math.hypot(zb - za, x1 - x0) + 0.7; a = math.degrees(math.atan2(x1 - x0, zb - za)); c = A(s * (x0 + x1) / 2, y + rise, (za + zb) / 2); R.cube(H, tuple(c - [0.8, 1.75, L / 2]), (1.6, 3.6, L), ("hul", "hulD", "hulL", "hul", "hulL")[(j + i) % 5 if j < 4 else 2], rot=(0, a * s, (24 - 7 * j) * -s), pivot=tuple(c))
    for x, y, z in ((-12.8, 38, -2.5), (-13.2, 38, 13.5), (13.0, 38, 4.5), (12.6, 38, -9.5)): s = np.sign(x); R.cube(H, (x - 1.6, y - 1.8, z - 1.8), (3.2, 3.6, 3.6), "hole"); round_(R, H, (x + 2.4 * s, y - 0.2, z), 1.1, 6, "ironD", "x")
    [R.cube(H, (-ST((z + 27) / 58) * 0.98, 44.2, z - 1.6), (2 * ST((z + 27) / 58) * 0.98, 1.2, 3.0), ("hulL", "hul")[i % 2]) for i, z in enumerate(range(-15, 16, 4)) if i != 4]
    # the castle at the stern, its windows, its lantern
    R.cube(H, (-11.4, 44, 17), (22.8, 9, 13), "hul"); R.cube(H, (-12.2, 52.4, 15.6), (24.4, 1.6, 15.6), "hulL"); R.cube(H, (-10.6, 45.4, 30.0), (21.2, 6, 0.8), "hulD"); [R.cube(H, (x - 1.7, 46.2, 30.4), (3.4, 4.4, 0.8), "brassL" if i % 2 else "hole") for i, x in enumerate((-7.8, -3.9, 0, 3.9, 7.8))]; [R.cube(H, (x - 0.6, 53.8, z - 0.6), (1.2, 4.0, 1.2), "hulL") for x in (-11.2, 11.2) for z in (16.8, 23.4, 30)]; [R.cube(H, (x - 0.7, 57.2, 16), (1.4, 1.2, 15), "hulL") for x in (-11.2,)]; R.cube(H, (-9.4, 57.0, 29.4), (14, 1.2, 1.2), "hulL", rot=(0, 0, -6), pivot=(0, 57, 30))
    lm = b("p1_lamp", H, (6.4, 57, 30)); R.cube(lm, (5.8, 53.6, 29.8), (1.2, 7.4, 1.2), "brass"); R.cube(lm, (4.4, 60.6, 28.4), (4, 4.6, 4), "lampl"); [R.cube(lm, (x, 60.2, z), (0.9, 5.4, 0.9), "brass") for x in (4.0, 7.9) for z in (28, 31.9)]; R.cube(lm, (3.8, 65.4, 27.8), (5.2, 1.4, 5.2), "brass"); R.cube(lm, (5.6, 66.6, 29.6), (1.6, 1.6, 1.6), "brassL")
    m = b("p1_mast", H, (0, 44, 4), (-6, 0, 5)); round_(R, m, (0, 58, 4), 1.9, 36, "hulL"); [round_(R, m, (0, y, 4), 2.3, 1.4, "rope") for y in (47, 58, 70)]; round_(R, m, (0, 69, 2.2), 1.2, 36, "hulL", "x"); R.curve(m, (0, 75.4, 4), aim(0.25, 1, 0.1), 2, 3.0, 2.6, 0.7, Z, "hulL")
    for i, (x, w, L) in enumerate(((-12.4, 9.6, 5), (-3.6, 9.2, 4), (5.4, 8.8, 5), (13.6, 7.6, 3))): n_ = f"p1_sail{i}"; ch.append([f"{n_}_{j}" for j in range(L)]); R.tail(ch[-1], m, (x, 68.2, 1.6), (0, -1, -0.1), (5.2,) * L, (w, w * (0.9 - 0.1 * (i % 2))), (0.7, 0.5), ("sailc", "sailD")[i % 2])
    for i, (x, z) in enumerate(((-12, -6), (12.4, 8), (-12, 14), (12, -8))): n_ = f"p1_shr{i}"; ch.append([f"{n_}_{j}" for j in range(4)]); R.tail(ch[-1], H, (x, 45.6, z), (0.2 * np.sign(x), -1, 0), (5, 5, 4.6, 4.2), (1.6, 0.9), (1.4, 0.8), "rope")
    [coral(R, H, (x, y, z), d, k, kd, r) for x, y, z, d, k, kd in ((-12.6, 41, 7, (-1, 0.6, 0), 1.6, "cor"), (13, 42, -3, (1, 0.7, 0), 1.5, "corP"), (-9.4, 53.6, 24, (-0.4, 1, 0), 1.7, "corL"), (3, 45.6, -13, (0.1, 1, -0.3), 1.6, "cor"))]
    # and what is left of it: the keel, the ribs of her, one deck beam; the coral has the rest
    K2 = b("p2_rib", G, (0, 28, 2), (4, 0, 5)); round_(R, K2, (0, 29.6, 3), 1.9, 50, "hulD", "z")
    for i in range(7):
        z = -17 + 6.6 * i; w = 11.5 - 0.35 * abs(i - 3) ** 2; hh = (11, 17, 22, 24, 23, 19, 13)[i]
        for s in (-1, 1): hh2 = hh * (1 if (i + (s > 0)) % 3 else 0.62); R.curve(K2, (1.0 * s, 29.6, z), aim(s, 0.42, 0.05 * (i - 3)), 6, hh2 / 3.5, 3.1, 1.6, (0, 0, -13 * s), ("hul", "hulD", "hulL")[i % 3])
    for j, (z, s, y, L) in enumerate(((-6, -1, 36, 13), (3, 1, 34.6, 16), (9, -1, 40, 12), (-1, 1, 41, 11), (15, 1, 38, 10))): R.cube(K2, (s * 11.6 - 0.8, y, z - L / 2), (1.6, 3.4, L), ("hul", "hulL")[j % 2], rot=(6 * (-1) ** j, 5 * s, -14 * s), pivot=(s * 11.6, y, z))
    [coral(R, K2, (x, y, z), d, k, kd, r) for x, y, z, d, k, kd in ((0, 31, -8, (-0.2, 1, -0.4), 2.0, "cor"), (3, 31, 3, (0.3, 1, 0), 2.4, "corP"), (-3, 31, 12, (-0.3, 1, 0.3), 2.2, "corL"), (-11, 41, 0, (-0.6, 1, 0), 1.4, "cor"))]
    # the anchor, on what chain it kept, in the claw that cuts
    p = A(13.0, 19.0, -11 - 14 - 8.6 - 19); par = "cc_l"
    for i, nm in enumerate(CHAIN): b(nm, par, tuple(p)); L = 8.4; [R.cube(nm, tuple(p + [-(1.7 if k % 2 else 0.6), -(0.6 if k % 2 else 1.7), -4.4 * (k + 1) + 0.2]), (3.4 if k % 2 else 1.2, 1.2 if k % 2 else 3.4, 4.6), ("chn", "chnD")[k % 2]) for k in range(2)]; par = nm; p = p + [0, 0, -L]
    n = CHAIN[-1]; R.cube(n, tuple(p + [-1.5, -1.5, -19]), (3, 3, 21), "chn"); R.cube(n, tuple(p + [-7, -1.2, -1.6]), (14, 2.4, 2.4), "hulL"); round_(R, n, tuple(p + [0, 0, 1.6]), 2.6, 1.2, "chnD", "y")
    for s in (-1, 1): e, _ = R.curve(n, tuple(p + [0, 0, -18]), aim(s, 0, -0.35), 4, 4.6, 3.6, 2.6, (0, 0, 0) if False else (16, 0, 0), "chn"); R.cube(n, tuple(A(*e) - [2.6, 0.8, 2.6]), (5.2, 1.6, 5.2), "chnD", rot=(0, 45, 0), pivot=e)
    R.curve(n, tuple(p + [0, 0, -18]), aim(0, 0, -1), 2, 3.0, 3.2, 1.4, Z, "chn"); coral(R, n, tuple(p + [0, 1.4, -10]), (0.3, 1, 0), 0.9, "cor", r); return R, ch

ALL = {"db_spare_bronze": (colossus, BRONZE, (2.9, 5.2), 1.18), "db_spare_crab": (crab, Crab(), (4.2, 4.4), 1.22)}
sys.modules.setdefault("bulwarks", sys.modules[__name__])      # (run by itself, it is still one module: bulwarkmoves asks for feet)
from bulwarkmoves import MOVES, HOLD, WU                                                  # noqa: E402
def clips(key, chains, R, only=None):
    B = ALL[key][1]; o = {}
    for n, f in MOVES[key].items():
        if only is None or n in only: c = f(B); o[n] = c if n == "changed" else B.done(c, R, chains, {"r": ([], 0), "l": ([], 0)}, n == "death") if key == "db_spare_bronze" else B.done(c, R, chains)
    return o
def write(rp, bp):
    o = {}
    for key, (make, B, box, sc) in ALL.items(): R, ch = make(); C = clips(key, ch, R); form = C.pop("changed"); o[key] = BB.write(rp, bp, key, R, C, HOLD, box, forms=form, scale=sc)
    return o
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for key in sys.argv[2:] or ALL:
        make, B, box, sc = ALL[key]; R, ch = make(); png = f"{out}/{key}.png"; g = R.build("geometry.x", png, (15, 11))["minecraft:geometry"][0]; im = Image.open(png); print(key, len(R.bones), "bones", R.count, "cubes", round(R.used, 2)); C = clips(key, ch, R, ("idle", "changed"))
        H_ = {"db_spare_bronze": (37, 74, 0), "db_spare_crab": (34, 92, 0)}[key]
        def pic(p2, yaw, pitch=8, z=1.0, cy=None, cz=0):
            p = C["idle"].pose(0); pos = p.pop("pos", {}); P, U, L = G.quads(g, p, pos, [b for b in R.bones if b.startswith("p1_" if p2 else "p2_")]); return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(620, 560), scale=z * 500 / H_[1], centre=(0, cy or H_[0], cz), ss=1)
        fz = {"db_spare_bronze": (62, 0), "db_spare_crab": (22, -20)}[key]; G.cells([pic(0, 32), pic(0, 90), pic(0, 8), pic(0, 205, 14), pic(1, 32), pic(1, 325), pic(0, 20, 4, 2.2, *fz), pic(1, 200, 14)], 4).save(f"{out}/{key}_view.png")
