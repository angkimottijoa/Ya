"""관통, the other three (docs/arcania/boss_redesign.md).

  db_dead_plain    망자의 장군 아크론    drowned with his army, and grown into his horse. At 60% it tears free of him, and he walks.     To do: when he comes at you with the lance, step aside and strike him as he goes by
  db_moon_forest   달빛 사슴왕 은월      a stag with the moon hung between his antlers. It fills as he fights.     To do: full, he lets it go in one line - turn that back
  qiongqi          궁기               the winged tiger that bites the honest. Quills down its back.     To do: when it sits and stares, turn your back on it

    python3 tools/lancers.py out_dir [key]"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB, hound as HD, pierce as PI
from bosskit import A, Rig
from bigbody import Body, blob, round_
from flurry import aim
from taowu import Beast
Z = (0, 0, 0)
PAL = {**HD.PAL, **PI.PAL, "verd": ((74, 108, 98), "iron"), "verdD": ((46, 70, 70), "iron"), "verdL": ((124, 152, 132), "iron"), "drown": ((132, 142, 132), "skin"), "drownD": ((86, 98, 96), "skin"), "nag": ((66, 70, 78), "fur"), "nagD": ((42, 46, 56), "fur"), "sea": ((52, 76, 92), "silk"), "seaD": ((34, 50, 68), "silk"), "coral": ((158, 92, 82), "rock"), "barn2": ((190, 184, 166), "rock"),
       "stag": ((206, 208, 210), "fur"), "stagD": ((148, 156, 172), "fur"), "stagL": ((230, 230, 226), "fur"), "antler": ((178, 164, 142), "bark"), "antlerD": ((128, 114, 102), "bark"), "indigo": ((62, 78, 116), "hair"), "indigoD": ((40, 50, 82), "hair"), "moon": ((244, 236, 208), "lunar"), "moonD": ((208, 204, 190), "lunar"), "nightR": ((74, 84, 112), "rock"), "nightD": ((50, 58, 84), "rock"), "ring": ((216, 226, 236), "lunar"), "halo": ((176, 196, 220), "glow"),
       "tig": ((176, 108, 66), "fur"), "tigD": ((128, 72, 50), "fur"), "tigL": ((212, 190, 156), "fur"), "strp": ((42, 34, 38), "fur"), "quill": ((58, 48, 50), "horn"), "quillL": ((214, 196, 160), "tusk"), "fth": ((74, 56, 58), "bark"), "fthD": ((46, 36, 42), "bark"), "fthR": ((134, 56, 46), "bark"), "iris": ((250, 196, 82), "glow")}
PAL = {k: (v[0], {"horn": PI.PAL["horn"][1], "tusk": PI.PAL["tusk"][1]}.get(v[1], v[1])) for k, v in PAL.items()}
@K.style
def lunar(w, h, f, base, seed, g):
    """It has a light of its own: hardly a shadow on it, and here and there a sea."""
    n = np.array([[K._hash(x // 2, y // 2, seed) for x in range(w)] for y in range(h)]); v = 1.04 - 0.09 * (n > 0.72) - 0.05 * (n < 0.2); return np.minimum(255, np.asarray(base, float) * v[..., None]), None
SEAS = [(A(0.5, 0.62, 0.6), 0.50), (A(-0.62, 0.1, 0.78), 0.42), (A(0.3, -0.7, 0.65), 0.34), (A(-0.4, 0.75, -0.53), 0.46), (A(0.75, -0.2, -0.63), 0.44), (A(-0.5, -0.65, -0.57), 0.40), (A(-0.98, -0.1, -0.2), 0.3), (A(0.98, 0.15, 0.1), 0.36)]
def globe(R, b, c, rr, n, only=None):
    """A round thing out of small blocks, n across, and the seas lie where they lie whichever way it turns. only: one slice of it, across."""
    v = 2 * rr / n; at = lambda i: (i - (n - 1) / 2) * v; inside = lambda i, j, k: at(i) ** 2 + at(j) ** 2 + at(k) ** 2 <= (rr * 0.99) ** 2
    for i in range(n) if only is None else [only]:
        for j in range(n):
            ks = [k for k in range(n) if inside(i, j, k)]
            if not ks: continue
            R.cube(b, tuple(c + A(-at(i) - v / 2, at(j) - v / 2, at(ks[0]) - v / 2)), (v, v, v * len(ks)), "moon")
            for k in ks:
                if all(inside(i + p, j + q, k + r) for p, q, r in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))): continue
                p = A(-at(i), at(j), at(k)); u = p / np.linalg.norm(p)
                if any(np.linalg.norm(u - d / np.linalg.norm(d)) < w for d, w in SEAS): e = v * 1.04; R.cube(b, tuple(c + p - e / 2), (e, e, e), "moonD")
def ball(R, b, c, r, kind): [R.cube(b, (c[0] - r * x, c[1] - r * y, c[2] - r * z), (2 * r * x, 2 * r * y, 2 * r * z), kind) for x, y, z in ((0.62, 1.0, 0.62), (1.0, 0.62, 0.62), (0.62, 0.62, 1.0), (0.84, 0.84, 0.84))]

# ================================================================ 아크론
LIFT = 27.0
class Rider(Body):
    """He, and what he rides. hs: how the horse is - y z pitch, its neck, head, jaw, tail and four feet (ahead, lift, tilt)."""
    F = dict(x=5.4, y=33.0, z=-9.0, a=13.6, b=13.0, foot=6.0); H = dict(x=5.4, y=35.0, z=25.0, a=13.4, b=12.6, can=11.0, foot=5.0); PV = (36.0, 9.0)
    hst = dict(p=(0, 0, 0), nk=0, hd=0, jw=4, tl=0, fr=(0, 0, 0), fl=(2, 0, 0), hr=(-2, 0, 0), hl=(1, 0, 0), lf=(0, 0, 0), lr=(0, 0, 0))
    def seq(s, L, *ks, loop=False, late=1.0):
        c = super().seq(L, *ks, loop=loop, late=late); full = [(t, {**s.hst, **p.get("hs", {})}, *(e or ["io"])) for t, p, *e in ks]
        for f in ("fr", "fl", "hr", "hl", "p"): c.key("_h" + f, *[(t, p[f], e) for t, p, e in full])
        for n, b in (("nk", "p1_hneck"), ("hd", "p1_hhead"), ("jw", "p1_hjaw")): c.key(b, *[(t, (p[n], 0, 0), e) for t, p, e in full], late=0.04)
        for j in range(5): c.key(f"p1_htail_{j}", *[(t, (p["tl"] * (1 if j == 0 else 0.2), 0, 0), e) for t, p, e in full], late=0.05 * j)
        c.key("lift.p", *[(t, tuple(A(*p["lf"]) + [0, LIFT, 0] + (0 if p.get("free") else s.seat(p["p"]))), e) for t, p, e in full]); c.key("lift", *[(t, p["lr"], e) for t, p, e in full]); return c
    def seat(s, p):
        """Where the saddle has gone, when the horse has gone (up, back, pitch)."""
        a = math.radians(p[2]); y, z = 45 - s.PV[0], 0 - s.PV[1]; return A(0, p[0] + y * math.cos(a) + z * math.sin(a) - y, p[1] - y * math.sin(a) + z * math.cos(a) - z)
    def horse(s, c):
        """Hooves where they were put; the rest of each leg follows."""
        C = c.C; Q = C.pop("_hp"); th = np.radians(Q[:, 2]); C["p1_hb.p"] = np.stack([0 * th, Q[:, 0], Q[:, 1]], 1); C["p1_hb"] = np.stack([Q[:, 2], 0 * th, 0 * th], 1); co, si = np.cos(th), np.sin(th); o = 0 * th
        for f in ("fr", "fl", "hr", "hl"):
            g = C.pop("_h" + f); q = s.F if f[0] == "f" else s.H; y, z = q["y"] - s.PV[0], q["z"] - s.PV[1]; hy = s.PV[0] + Q[:, 0] + y * co + z * si; hz = s.PV[1] + Q[:, 1] - y * si + z * co; gy, gz = q["foot"] + g[:, 1], q["z"] - g[:, 0]
            if f[0] == "h": lean = np.radians(26 + 0.4 * g[:, 2]); gy = gy + q["can"] * np.cos(lean); gz = gz + q["can"] * np.sin(lean)
            dy, dz = hy - gy, gz - hz; d = np.clip(np.hypot(dy, dz), abs(q["a"] - q["b"]) + 0.5, q["a"] + q["b"] - 0.02); t = np.degrees(np.arctan2(dz, dy)) - np.degrees(np.arccos(np.clip((q["a"] ** 2 + d ** 2 - q["b"] ** 2) / (2 * q["a"] * d), -1, 1))); k = 180 - np.degrees(np.arccos(np.clip((q["a"] ** 2 + q["b"] ** 2 - d ** 2) / (2 * q["a"] * q["b"]), -1, 1))); n = "p1_" + f; S = lambda v: np.stack([v, o, o], 1); C[n + "a"] = S(t - Q[:, 2]); C[n + "b"] = S(k)
            if f[0] == "f": C[n + "c"] = S(g[:, 2] - t - k)
            else: L = -np.degrees(lean); C[n + "c"] = S(L - t - k); C[n + "d"] = S(0.6 * g[:, 2] - L)
        return c
    def done(s, c, R, chains, held=None, lie=False):
        if not hasattr(c, "_legs"): return c
        lp, lr = c.C.pop("lift.p"), c.C.pop("lift"); s.horse(c); c = super().done(c, R, chains, held, lie); c.C["lift.p"], c.C["lift"] = lp, lr; return c
AK = Rider(hh=19, lx=4.8, a=9.8, b=8.4, sy=43, sx=10.6, ua=10.6, fa=10.2, hand=3.6, cy=32, ny=45.6, nz=-1.4, hy=48.6, hz=-1.8, jy=50.6, jz=-3.0)
AK.st = dict(by=(0, 10, 0), bp=(0, -1.2, 0.2), hp=(0, 0, 0), sp=(4, -4, 0), ch=(2, -4, 0), nk=(2, -2, 0), hd=(2, 0, 0), jw=(2, 0, 0), ar=((-30, -14, 0), 46, (70, 0), 1.0), al=((-40, -6, 0), 70, (0, 0), 0.9), fr=(-4, 0, 0), fl=(5, 0, 0))
def akron():
    R = Rig("akron", 1024, PAL, 2); B = AK; B.bones(R); R.bone("lift", "root", (0, 0, 0)); R.bones["body"]["parent"] = "lift"; ch = []; H = "head"; r = np.random.default_rng(82); b = R.bone
    # a general: scales of green bronze, and the sea in every seam of them
    blob(R, "hips", (0, 20.4, 0), (13, 7, 9.6), "verdD"); blob(R, "spine", (0, 27, -0.2), (11.6, 10, 8.4), "drownD"); blob(R, "chest", (0, 37.6, -0.4), (17, 13, 11), "verd"); [R.cube("chest", (x - 1.9, y, -7.0), (3.8, 3.6, 1.6), ("verd", "verdL", "verdD")[(i + j) % 3]) for j, y in enumerate((31.6, 34.8, 38.0)) for i, x in enumerate((-6, -2, 2, 6))]; [R.cube("chest", (x - 1.9, y, 4.8), (3.8, 3.6, 1.6), ("verdD", "verd")[(i + j) % 2]) for j, y in enumerate((31.6, 34.8, 38.0)) for i, x in enumerate((-6, -2, 2, 6))]
    [R.cube("spine", (-5.4 + 0.3 * q, 22.6 + 2.8 * q, -5.2), (10.8 - 0.6 * q, 2.0, 1.6), "bn") for q in range(3)]; round_(R, "hips", (0, 23.0, 0), 6.8, 2.2, "brass"); R.cube("hips", (-2.2, 21.4, -8.0), (4.4, 4.4, 1.8), "brassL"); R.cube("chest", (-1.8, 38.4, -8.0), (3.6, 3.6, 1.4), "will", rot=(0, 0, 45), pivot=(0, 40.2, -7.4))
    for i, x in enumerate((-6.0, -2.0, 2.0, 6.0)): ch.append([f"cape{i}_{j}" for j in range(5)]); R.tail(ch[-1], "chest", (x, 43.6, 5.6), (0.10 * x, -1, 0.30), (8.4, 8.2, 7.8, 7.2, 6.0 + i % 2), (4.8, 5.8), (1.0, 0.6), ("sea", "seaD")[i % 2])
    for i, (x, z) in enumerate(((-7, -2), (-3.4, -5.6), (3.4, -5.6), (7, -2), (7, 3), (-7, 3))): ch.append([f"ptr{i}_{j}" for j in range(3)]); R.tail(ch[-1], "hips", (x, 21.4, z), (0.08 * x, -1, 0.05 * z), (4.8, 4.6, 4.2), (4.0, 3.4), (1.4, 1.0), ("verd", "leatherD", "verdD")[i % 3])
    for x, y, z, w, k in ((5, 41, -7, 2.6, "coral"), (-7.6, 34, -5.6, 2.2, "barn2"), (7.4, 33, 4, 2.4, "barn2"), (-5, 42.4, 4.6, 3, "coral")): ball(R, "chest", (x, y, z), w / 2 + 0.5, k)
    # a closed helmet with a drowned face behind the bars, and a crest that has turned to weed
    blob(R, "neck", (0, 47, -1.4), (6, 5, 6), "drownD"); blob(R, H, (0, 53.6, -2), (10.4, 11, 10.8), "verd"); R.cube(H, (-3.6, 48.8, -7.8), (7.2, 6.6, 1.4), "dark"); [R.cube(H, (x - 0.6, 48.4, -8.6), (1.2, 7.2, 1.2), "verdL") for x in (-3.4, 0, 3.4)]; R.cube(H, (-5.2, 55.0, -8.6), (10.4, 1.9, 3), "brass"); [R.cube(H, (1.7 * s - 0.8, 52.8, -7.9), (1.6, 1.3, 0.5), "will") for s in (-1, 1)]; R.cube("jaw", (-3.2, 47.6, -7.2), (6.4, 2.6, 5), "drown"); [R.cube(H, (5.0 * s - 0.8, 47.6, -6.4), (1.6, 7.6, 6), "verdD", rot=(0, 0, 6 * s), pivot=(5 * s, 54, -3)) for s in (-1, 1)]
    for i in range(7): t = i / 6; q = A(0, 59.4 + 2.2 * math.sin(math.pi * t), -7 + 12 * t); R.cube(H, tuple(q - [0.9, 1.4, 1.2]), (1.8, 4.0, 2.4), "brass"); ch.append([f"crest{i}_{j}" for j in range(3)]); R.tail(ch[-1], H, tuple(q + [0, 2.4, 0]), (0.2 * (-1) ** i, 0.9 - 1.3 * t, 0.7 + 0.5 * t), (4.6, 4.6, 4.4), (2.8, 1.6), (2.0, 0.8), ("coral", "crimson")[i % 2])
    for sd, s in (("r", -1), ("l", 1)):
        X, x = B.sx * s, B.lx * s; y = B.sy; ball(R, f"clav_{sd}", (X, y + 0.6, 0), 5.6, "verd"); [R.cube(f"clav_{sd}", (X - 4.4 + s * 0.9 * q, y - 1.0 - 2.6 * q, -4.6), (8.8, 2.8, 9.2), ("verdL", "verdD")[q % 2], rot=(0, 0, -12 * s * (q + 1)), pivot=(X, y, 0)) for q in range(2)]; R.curve(f"clav_{sd}", (X + 1.5 * s, y + 5, 0), aim(0.7 * s, 1, 0.2), 3, 2.6, 2.4, 0.8, (0, 0, -10 * s), "coral"); blob(R, f"arm_{sd}", (X, y - 5.4, 0), (5.2, 11.4, 5.6), "drownD"); y -= B.ua; blob(R, f"fore_{sd}", (X, y - 5.0, 0), (5.6, 10.8, 6.0), "verdD"); [R.cube(f"fore_{sd}", (X - 3.3, y - 3.2 - 3.4 * q, -3.6), (6.6, 1.6, 7.2), "brass") for q in range(2)]; y -= B.fa; blob(R, f"hand_{sd}", (X, y - 1.8, 0), (4.8, 4.4, 5.4), "drown"); B.fingers(R, sd, "drown", 1.7, 2.4)
        # (two pairs of legs: grown into the flanks; and his own, once he has them back)
        g = b(f"p1_leg_{sd}", "hips", (x, 19, 0)); R.curve(g, (x * 0.9, 20, 0), aim(0.95 * s, -0.55, -0.35), 4, 4.4, 6.4, 4.8, (0, 0, 22 * s), "verdD"); [R.curve(g, (x * 1.1 + 2 * s, 17 - q, 2 + 2.4 * q), aim(0.6 * s, -1, 0.2 * q), 4, 3.6, 2.4, 0.8, (0, 0, 14 * s), "drownD") for q in range(3)]
        t = b(f"p2_th_{sd}", f"thigh_{sd}", (x, 19, 0)); blob(R, t, (x, 19 - 4.8, 0), (6.4, 11, 7.2), "drownD"); R.cube(t, (x - 3.4, 11.4, -4.4), (6.8, 8, 2.2), "verd"); y = 19 - B.a; t = b(f"p2_sh_{sd}", f"shin_{sd}", (x, y, 0)); blob(R, t, (x, y - 4.2, 0), (5.4, 9.8, 6), "verdD"); R.cube(t, (x - 2.4, y - 8, -4.2), (4.8, 9.6, 1.6), "verdL"); t = b(f"p2_ft_{sd}", f"foot_{sd}", (x, y - B.b, 0)); R.cube(t, (x - 2.7, 0, -5.6), (5.4, 3.2, 9.6), "verdD"); [R.cube(t, (x - 2.4 + 1.7 * q, 0, -7.0), (1.4, 2, 2), "drown") for q in range(3)]
    for i in range(9): a = 2 * math.pi * i / 9; q = f"p2_torn{i}"; ch.append([f"{q}_{j}" for j in range(3)]); R.tail(ch[-1], "hips", (6.0 * math.sin(a), 19.4, 4.6 * math.cos(a)), (0.3 * math.sin(a), -1, 0.3 * math.cos(a)), (4.6, 4.2, 3.6), (2.6, 1.0), (1.6, 0.7), ("nag", "drownD", "crimson")[i % 3])
    # the lance: a mast's length of it, and a pennon
    X = -B.sx; y = B.sy - B.ua - B.fa - B.hand + 0.6; g = b("lance", "hand_r", (X, y, 0)); PI.shaft(R, g, X, y, -44, 26, "oakD", 1.15); [round_(R, g, (X, y, z), rr, w, k, "z") for z, rr, w, k in ((26, 2.0, 3, "brass"), (-8, 2.6, 2, "verd"), (-10.4, 3.8, 1.6, "verdL"), (-12, 2.6, 1.6, "verd"), (-43, 2.2, 3, "brass"))]; BB.spire(R, g, (X, y, -44), (0, 0, -1), 17, 4.4, "steel", 3, twin=False); [R.curve(g, (X, y, -45), aim(0.8 * s, 0, 0.5), 2, 2.6, 2.0, 0.7, (0, 14 * s, 0), "steel") for s in (-1, 1)]; ch.append([f"pen_{j}" for j in range(5)]); R.tail(ch[-1], g, (X, y - 0.6, -39), (0, -0.5, 1), (4.6, 4.4, 4.2, 3.8, 3.2), (0.6, 0.5), (6.4, 2.4), "crimson")
    blob(R, "fore_l", (B.sx + 4.4, B.sy - B.ua - 5.4, 0), (2.4, 17, 15), "verdD"); blob(R, "fore_l", (B.sx + 5.8, B.sy - B.ua - 5.4, 0), (1.8, 12, 10.4), "verd"); ball(R, "fore_l", (B.sx + 6.6, B.sy - B.ua - 5.4, 0), 2.4, "brassL")
    # the horse: what is under the bronze is mostly ribs
    F, Hh = B.F, B.H; hb = b("p1_hb", "root", (0, *B.PV)); blob(R, hb, (0, 35.6, -6.6), (14.6, 17, 15), "nag"); blob(R, hb, (0, 37.6, 8), (13.6, 9.6, 20), "nag"); blob(R, hb, (0, 36.6, 23), (15, 15, 15), "nag"); [R.curve(hb, (5.6 * s, 36.4, z), aim(0.5 * s, -1, 0.1), 4, 3.0, 2.0, 1.2, (0, 0, -20 * s), "bn") for s in (-1, 1) for z in (2.4, 6.2, 10.0, 13.8)]; blob(R, hb, (0, 30.6, 8), (7.4, 4.6, 17), "marrow"); round_(R, hb, (0, 41.6, 1), 7.6, 3.4, "leatherD"); blob(R, hb, (0, 43.4, -5.8), (8, 5, 5), "verdD"); blob(R, hb, (0, 43.6, 8.6), (9, 6, 4), "verdD")
    for s in (-1, 1):
        for i, (z, k) in enumerate(((-12, "sea"), (-6.4, "seaD"), (15.6, "sea"), (21.4, "seaD"), (27, "sea"))): q = f"p1_cap{i}_{(s + 1) // 2}"; ch.append([f"{q}_{j}" for j in range(4)]); R.tail(ch[-1], hb, (7.2 * s, 41.4, z), (0.26 * s, -1, 0), (6.0, 5.8, 5.6, 5.0 + i % 2), (5.6, 4.8), (1.0, 0.6), k, wide=(0, 0, 1))
        [R.cube(hb, (7.4 * s - 0.9, 31 + 4.6 * q, -13.6), (1.8, 4.2, 13), ("verdD", "verd")[q % 2], rot=(0, 0, 5 * s), pivot=(7 * s, 40, -6)) for q in range(3)]
    n = b("p1_hneck", hb, (0, 40, -12)); [blob(R, n, tuple(A(0, 41, -13) + A(0, 0.80, -0.60) * 4.6 * q), (9.6 - 0.8 * q, 9 - 0.3 * q, 11.6 - 1.2 * q), "nag", rot=(-36, 0, 0)) for q in range(5)]; [R.cube(n, tuple(A(0, 43.6, -17.4) + A(0, 0.80, -0.60) * 4.4 * q - [4.6 - 0.3 * q, 2.0, 1.2]), (9.2 - 0.6 * q, 4.2, 2.4), ("verd", "verdD")[q % 2], rot=(-36, 0, 0), pivot=tuple(A(0, 43.6, -17.4) + A(0, 0.80, -0.60) * 4.4 * q)) for q in range(4)]
    for i in range(7): p = A(0, 44.6, -9.4) + A(0, 0.80, -0.60) * 3.5 * i; q = f"p1_mane{i}"; ch.append([f"{q}_{j}" for j in range(4)]); R.tail(ch[-1], n, tuple(p), (0.5 * (-1) ** i, 0.15, 1), (4.0, 4.0, 3.8, 3.4), (3.6, 1.8), (1.8, 0.8), ("nagD", "indigoD")[i % 2])
    h = b("p1_hhead", n, (0, 58, -25)); j = b("p1_hjaw", h, (0, 55, -28)); blob(R, h, (0, 58, -28), (8.4, 9.4, 9), "bn"); blob(R, h, (0, 53.4, -34.4), (6.2, 6.6, 12), "bn", rot=(34, 0, 0)); blob(R, h, (0, 48.2, -40.0), (5.8, 5.6, 5), "bnD", rot=(34, 0, 0)); R.cube(h, (-2.6, 56.0, -38), (5.2, 2.0, 14), "verd", rot=(34, 0, 0), pivot=(0, 57, -31)); R.curve(h, (0, 60.6, -32), aim(0, 0.6, -1), 4, 4.0, 2.8, 0.8, (3, 0, 0), "steel"); blob(R, j, (0, 50.6, -32.6), (4.6, 3.4, 12), "bnD", rot=(34, 0, 0))
    for s in (-1, 1): R.cube(h, (3.6 * s - 1.2, 56.8, -31.4), (2.4, 2.8, 3.2), "dark", rot=(20, 0, 0), pivot=(3.6 * s, 58, -30)); R.cube(h, (4.2 * s - 0.7, 57.6, -31.0), (1.4, 1.4, 1.6), "will"); R.curve(h, (2.8 * s, 62.4, -26), aim(0.4 * s, 1, 0.1), 2, 2.6, 2.4, 0.8, (0, 0, 0), "nag"); R.cube(h, (1.9 * s - 0.6, 48.6, -43.4), (1.2, 1.6, 1.4), "dark"); [R.cube(h, (2.0 * s - 0.5, 48.6 - 0.9 * q, -38.6 - 1.2 * q), (1.0, 1.8, 1.2), "tusk", rot=(34, 0, 0), pivot=(2 * s, 49, -39)) for q in range(3)]
    ch.append([f"p1_htail_{q}" for q in range(5)]); tl = ch.pop(); R.tail(tl, hb, (0, 41, 30), (0, -0.4, 1), (6, 6, 6, 5.6, 5), (4.4, 2.6), (3.4, 1.4), "nagD"); [(ch.append([f"p1_ht{q}_{k}" for k in range(4)]), R.tail(ch[-1], f"p1_htail_{q}", tuple(A(1.4 * (-1) ** q, 40 - 2.6 * q, 33 + 5.4 * q)), (0.3 * (-1) ** q, -1, 0.4), (5, 5, 4.6, 4), (3.6, 1.6), (1.6, 0.7), ("indigoD", "nagD")[q % 2])) for q in range(4)]
    for f, q in (("f", F), ("h", Hh)):
        for sd, s in (("r", -1), ("l", 1)):
            x, y, z = q["x"] * s, q["y"], q["z"]; n = f"p1_{f}{sd}"; b(n + "a", hb, (x, y, z)); b(n + "b", n + "a", (x, y - q["a"], z)); b(n + "c", n + "b", (x, y - q["a"] - q["b"], z)); blob(R, n + "a", (x, y - 4, z), (7, 14, 9.6 if f == "f" else 11.6), "nag"); R.cube(n + "a", (x + (3.0 if s > 0 else -4.6), y - 9, z - 4), (1.6, 11, 8), "verdD"); blob(R, n + "a", (x, y - q["a"] + 0.6, z), (5.2, 4.4, 6), "bnD")
            if f == "f": round_(R, n + "b", (x, y - q["a"] - 6, z), 2.0, 12, "nagD"); hoof, hy = n + "c", q["foot"]
            else: blob(R, n + "b", (x, y - q["a"] - 5, z), (5.2, 13, 6.6), "nag"); b(n + "d", n + "c", (x, y - q["a"] - q["b"] - q["can"], z)); round_(R, n + "c", (x, y - q["a"] - q["b"] - 5, z), 1.9, 11, "nagD"); hoof, hy = n + "d", y - q["a"] - q["b"] - q["can"]
            R.cube(hoof, (x - 2.9, hy - 5.0, z - 4.2), (5.8, 3.6, 7), "hoof"); R.cube(hoof, (x - 2.4, hy - 2.2, z - 3.4), (4.8, 3.2, 5.6), "nagD")
            for k in range(3): a = 2.1 * k + 0.5; q_ = f"p1_fl{f}{sd}{k}"; ch.append([f"{q_}_{i}" for i in range(2)]); R.tail(ch[-1], n + ("b" if f == "f" else "c"), (x + 2 * math.sin(a), hy + 3.4, z + 2 * math.cos(a)), (0.7 * math.sin(a), -1, 0.7 * math.cos(a)), (3.0, 2.6), (2.6, 1.4), (1.2, 0.6), ("indigoD", "nagD")[k % 2])
    return R, ch

# ================================================================ 은월
class Stag(Beast):
    F = dict(x=4.6, y=38.0, z=-11.0, a=17.0, b=15.0, foot=6.4); H = dict(x=4.8, y=37.0, z=15.0, a=13.6, b=13.4, can=14.0, foot=5.4); tails, crest = 3, False
    st = {**Beast.st, "bp": (0, -0.4, 0), "lo": (0, 0, 0), "ch": (0, 0, 0), "nk": (0, 0, 0), "hd": (0, 0, 0), "jw": (0, 0, 0), "tl": (0, 0, 0)}
def stag():
    R = Rig("eunwol", 1024, PAL, 2); b = R.bone; ch = []; r = np.random.default_rng(49); F, H = Stag.F, Stag.H; h = "head"
    b("root", None, Z); b("body", "root", (0, 38, 2)); b("loin", "body", (0, 39, 7)); b("chest", "body", (0, 39, -4)); b("neck", "chest", (0, 43, -13)); b("head", "neck", (0, 60, -22)); b("jaw", "head", (0, 58, -24))
    blob(R, "chest", (0, 38.6, -8), (13.6, 17, 16), "stag"); blob(R, "body", (0, 39.6, 3), (12, 13, 16), "stag"); blob(R, "loin", (0, 40, 14), (12.6, 13.4, 15), "stag"); blob(R, "loin", (0, 43.4, 18), (9.6, 7, 8), "stagD"); blob(R, "body", (0, 34.6, 2), (9, 5, 18), "stagL"); blob(R, "chest", (0, 32.6, -10), (9.6, 7, 11), "stagL")
    for q in range(5): blob(R, "neck", tuple(A(0, 43.4, -14) + A(0, 0.88, -0.47) * 4.6 * q), (10.4 - 0.9 * q, 8, 12.6 - 1.3 * q), "stag", rot=(-28, 0, 0))
    # a mane of night down his throat and over the withers
    i = 0
    for q in range(6):
        c = A(0, 41.0, -18.6) + A(0, 0.88, -0.40) * 3.9 * q
        for s in (-1, 0, 1): ch.append([f"mane{i}_{j}" for j in range(4)]); R.tail(ch[-1], "neck" if q else "chest", tuple(c + A(3.4 * s, 0, 1.4 * abs(s))), (0.30 * s, -1, -0.20 + 0.25 * abs(s)), tuple(np.linspace(1.15, 0.85, 4) * (4.6 - 0.3 * q)), (4.4, 1.6), (1.8, 0.7), ("indigo", "indigoD", "stagL")[(i + q) % 3]); i += 1
    for q in range(6): c = A(0, 46.6 + 3.2 * min(q, 4), -6.4 - 2.3 * q); ch.append([f"nape{q}_{j}" for j in range(3)]); R.tail(ch[-1], "neck" if q > 1 else "chest", tuple(c), (0.5 * (-1) ** q, -0.25, 1), (4.4, 4.2, 3.6), (3.8, 1.6), (1.6, 0.7), ("indigoD", "indigo")[q % 2])
    # the head: long, calm; the eyes have no pupils
    blob(R, h, (0, 62.4, -24), (8.4, 9, 9), "stag"); blob(R, h, (0, 59.6, -30.6), (5.8, 6.4, 11), "stag", rot=(20, 0, 0)); blob(R, h, (0, 57.4, -36.2), (5.0, 4.8, 4), "stagL", rot=(20, 0, 0)); R.cube(h, (-1.5, 57.6, -38.8), (3.0, 2.0, 1.4), "nagD"); blob(R, "jaw", (0, 56.4, -31), (4.2, 2.8, 10), "stagL", rot=(20, 0, 0))
    for s in (-1, 1): R.cube(h, (3.3 * s - 1.0, 61.6, -29.6), (2.0, 1.8, 3.0), "indigoD", rot=(14, 0, 0), pivot=(3.3 * s, 62.5, -28)); R.cube(h, (3.9 * s - 0.6, 61.9, -29.0), (1.2, 1.2, 2.0), "halo"); R.curve(h, (3.8 * s, 65.4, -21.4), aim(1.0 * s, 0.35, 0.35), 3, 2.8, 3.6, 1.0, (0, 0, -8 * s), "stagD", 1.0, 0.5)
    # antlers: two trees that lean together over an empty place, and what hangs in it
    for s in (-1, 1):
        p = A(2.6 * s, 66, -23.4); dirs = [A(0.85 * s, 0.8, 0.10), A(0.95 * s, 0.85, 0.12), A(0.55 * s, 1.1, 0.05), A(0.12 * s, 1.2, 0), A(-0.30 * s, 1.1, -0.05), A(-0.55 * s, 0.85, -0.05)]
        for k, d in enumerate(dirs):
            d = d / np.linalg.norm(d); L = 6.0 - 0.45 * k; w = 3.6 - 0.45 * k; R.curve(h, tuple(p), aim(*d), 2, L / 1.8, w, w - 0.4, (0, 0, 0), "antler" if k % 2 else "antlerD"); e = p + d * L
            if k in (0, 1, 2, 3): o = A((1.0 - 0.15 * k) * s, 0.55 + 0.1 * k, (-0.75, 0.6, -0.5, 0.4)[k]); R.curve(h, tuple(e), aim(*o), 3, 3.4 - 0.3 * k, 2.2 - 0.2 * k, 0.6, (4, 0, 8 * s), "antler"); g = b(f"p2_ti{k}_{(s + 1) // 2}", h, tuple(e)); o2 = o / np.linalg.norm(o); q = e + o2 * 6.4; R.curve(g, tuple(q), aim(o2[0] * 0.6, 1, o2[2]), 3, 3.6, 1.8, 0.5, (0, 0, -8 * s), "antler"); R.curve(g, tuple(e), aim(0.5 * s, 1, -(-0.75, 0.6, -0.5, 0.4)[k]), 3, 3.4, 1.6, 0.5, (0, 0, 6 * s), "antler"); ch.append([f"p2_dr{k}{(s + 1) // 2}_{j}" for j in range(3)]); R.tail(ch[-1], g, tuple(q + [0, 2, 0]), (0, -1, 0.05), (3.6, 3.4, 3.0), (0.8, 1.4), (0.8, 1.4), "halo")
            p = e
    M = b("moon", h, (0, 84, -23.6)); c = A(0, 84, -23.6); rr = 7.4; cols = np.linspace(-6, 6, 7)
    for k, x in enumerate(cols): n = f"mq{min(3, k * 4 // 7) + 1}_{k}"; b(n, "moon", tuple(c)); globe(R, n, c, rr, 7, k)
    n = b("mq4_halo", "moon", tuple(c))
    for k in range(18): a = 2 * math.pi * k / 18; q = c + A(9.4 * math.sin(a), 9.4 * math.cos(a), 0); R.cube(n, tuple(q - A(1.75, 0.35, 0.4)), (3.5, 0.7, 0.8), "ring", rot=(0, 0, -math.degrees(a)), pivot=tuple(q))
    g = b("p2_back", "loin", (0, 46, 10)); [R.curve(g, (3.2 * s, 45.4, 4 + 5 * k), aim(0.7 * s, 1, 0.5), 3, 3.4 - 0.4 * k, 1.8, 0.5, (0, 0, -8 * s), "antler") for s in (-1, 1) for k in range(3)]
    for sd, s in (("r", -1), ("l", 1)):
        x, y, z = F["x"] * s, F["y"], F["z"]; b(f"fa_{sd}", "chest", (x, y, z)); b(f"fb_{sd}", f"fa_{sd}", (x, y - F["a"], z)); b(f"fc_{sd}", f"fb_{sd}", (x, y - F["a"] - F["b"], z)); blob(R, f"fa_{sd}", (x, y - 3, z), (6.4, 15, 9), "stag"); blob(R, f"fa_{sd}", (x, y - 12.4, z), (4.6, 10.6, 5.6), "stag"); round_(R, f"fb_{sd}", (x, y - F["a"] - 7, z), 1.7, 15, "stagD"); blob(R, f"fb_{sd}", (x, y - F["a"], z), (4.2, 4, 4.6), "stagD"); hoof(R, f"fc_{sd}", x, z, F["foot"])
        x, y, z = H["x"] * s, H["y"], H["z"]; b(f"ha_{sd}", "loin", (x, y, z)); b(f"hb_{sd}", f"ha_{sd}", (x, y - H["a"], z)); b(f"hc_{sd}", f"hb_{sd}", (x, y - H["a"] - H["b"], z)); b(f"hd_{sd}", f"hc_{sd}", (x, y - H["a"] - H["b"] - H["can"], z)); blob(R, f"ha_{sd}", (x, y - 4.4, z), (7.4, 17, 11.6), "stag"); blob(R, f"hb_{sd}", (x, y - H["a"] - 5, z), (4.8, 13.4, 6.4), "stag"); yy = y - H["a"] - H["b"]; round_(R, f"hc_{sd}", (x, yy - 6, z), 1.6, 14, "stagD"); blob(R, f"hc_{sd}", (x, yy, z + 0.4), (4.0, 4.4, 4.6), "stagD"); hoof(R, f"hd_{sd}", x, z, yy - H["can"])
        for n, y_, z_ in ((f"fb_{sd}", F["foot"] + 3, F["z"]), (f"hc_{sd}", yy - H["can"] + 3, H["z"])): q = f"ft{n}"; ch.append([f"{q}_{j}" for j in range(2)]); R.tail(ch[-1], n, (F["x"] * s, y_, z_ + 1.4), (0.2 * s, -0.7, 0.8), (3.4, 2.8), (3.6, 1.6), (1.4, 0.7), "indigo")
    R.tail([f"tail_{j}" for j in range(3)], "loin", (0, 45, 21), (0, -0.3, 1), (4.0, 4.0, 3.6), (5.0, 2.4), (3.0, 1.2), "stagL"); return R, ch
def hoof(R, b, x, z, y): R.cube(b, (x - 2.2, y - 5.4, z - 4.0), (2.0, 4.4, 5.6), "hoof"); R.cube(b, (x + 0.2, y - 5.4, z - 4.0), (2.0, 4.4, 5.6), "hoof"); blob(R, b, (x, y - 0.6, z - 0.4), (4.0, 3.0, 4.4), "stagD")

# ================================================================ 궁기
class Gung(Beast):
    F = dict(x=8.6, y=27.0, z=-11.0, a=11.6, b=11.0, foot=4.4); H = dict(x=7.0, y=27.0, z=17.0, a=10.4, b=9.6, can=8.0, foot=3.6); tails, crest = 7, False
    st = {**Beast.st, "bp": (0, -1.6, 0), "lo": (-2, 0, 0), "ch": (4, 0, 0), "nk": (0, 0, 0), "hd": (4, 0, 0), "tl": (10, 0, 0), "qu": 0.0, "wg": 0.0, "wb": 0.0}
    def seq(s, L, *ks, loop=False):
        """qu: how far the quills stand (0 - 1); wg: how far the wings are open; wb: where in the beat they are (-1 down, 1 up)."""
        c = super().seq(L, *ks, loop=loop); full = [(t, {**s.st, **p}, *(e or ["io"])) for t, p, *e in ks]
        for n in ("qn", "qc", "qb", "ql"): c.key(n, *[(t, (-46 * p["qu"], 0, 0), e) for t, p, e in full], late=dict(qn=0, qc=0.03, qb=0.06, ql=0.09)[n])
        for sd, q in (("r", -1), ("l", 1)):
            c.key(f"wa_{sd}", *[(t, (0, -q * 64 * (1 - p["wg"]), q * (20 * (1 - p["wg"]) * -1 - 44 * p["wb"] * p["wg"])), e) for t, p, e in full]); c.key(f"wb_{sd}", *[(t, (0, -q * 40 * (1 - p["wg"]), -q * 26 * p["wb"] * p["wg"]), e) for t, p, e in full], late=0.05); c.key(f"wc_{sd}", *[(t, (0, q * 34 * (1 - p["wg"]), -q * 22 * p["wb"] * p["wg"]), e) for t, p, e in full], late=0.10)
        return c
def qiong():
    R = Rig("gunggi", 1024, PAL, 2); b = R.bone; ch = []; r = np.random.default_rng(85); F, H = Gung.F, Gung.H; h = "head"
    b("root", None, Z); b("body", "root", (0, 28, 3)); b("loin", "body", (0, 29, 8)); b("chest", "body", (0, 29, -4)); b("neck", "chest", (0, 33, -14)); b("head", "neck", (0, 35, -22)); b("jaw", "head", (0, 31, -24))
    blob(R, "chest", (0, 28.6, -8), (20, 19, 19), "tig"); blob(R, "chest", (0, 37, -8), (13, 7, 14), "tigD"); blob(R, "chest", (0, 21.4, -8), (13, 6, 15), "tigL"); blob(R, "body", (0, 28.4, 4), (16.6, 15, 18), "tig"); blob(R, "body", (0, 21.8, 4), (11, 4, 16), "tigL"); blob(R, "loin", (0, 28.6, 16), (16, 15, 16), "tig"); blob(R, "loin", (0, 35, 14), (10, 5, 14), "tigD"); blob(R, "neck", (0, 34, -18), (15, 15, 11), "tig"); blob(R, "neck", (0, 28.4, -19), (12, 7, 9), "tigL")
    # stripes, laid on with a full brush: broad above, drawn out below
    for par, z, w, X in (("chest", -14, 2.6, 10.2), ("chest", -8.6, 3.2, 10.4), ("chest", -3.2, 2.6, 10.2), ("body", 2.4, 2.8, 8.6), ("body", 7.6, 2.4, 8.6), ("loin", 13.0, 2.8, 8.3), ("loin", 18.2, 2.4, 8.3)):
        for s in (-1, 1): R.cube(par, (X * s - 0.4, 30.4, z - w / 2), (0.8, 7.0, w), "strp", rot=(0, 0, 0), pivot=(0, 30, z)); R.cube(par, (X * s - 0.35, 23.0, z - w * 0.3), (0.7, 7.8, w * 0.6), "strp", rot=(8, 0, 0), pivot=(X * s, 31, z))
        R.cube(par, (-6, 38.6 if par == "chest" else 36.2, z - w / 2), (12, 1.4 if par == "chest" else 0.8, w), "strp")
    # the head is a tiger's, and it is heavy: a square muzzle, a brow like a shelf, no neck to speak of
    blob(R, h, (0, 36.4, -26), (16.4, 14, 13), "tig"); blob(R, h, (0, 33.6, -34), (11.4, 8.0, 9), "tigL"); blob(R, h, (0, 36.8, -33.4), (8.0, 5.0, 11), "tig", rot=(8, 0, 0)); blob(R, h, (0, 41.6, -29.6), (13.4, 4.2, 8), "tigD", rot=(10, 0, 0)); R.cube(h, (-2.6, 35.6, -39.4), (5.2, 2.8, 1.8), "nose"); R.cube(h, (-0.5, 31.6, -39.0), (1.0, 4, 0.8), "strp"); [R.cube(h, (x - 0.9, 43.4, -31 + 0.5 * abs(x)), (1.8, 1.0, 9), "strp", rot=(10, 0.0, 0), pivot=(0, 42, -29)) for x in (-4.6, 0, 4.6)]
    for s in (-1, 1):
        R.cube(h, (4.9 * s - 2.0, 37.6, -33.0), (4.0, 2.6, 2.4), "dark", rot=(0, 16 * s, -16 * s), pivot=(4.9 * s, 39, -32)); R.cube(h, (5.0 * s - 1.2, 38.0, -33.7), (2.4, 1.7, 1.2), "iris", rot=(0, 16 * s, -16 * s), pivot=(4.9 * s, 39, -32)); R.cube(h, (4.8 * s - 0.4, 38.0, -34.0), (0.8, 1.7, 0.6), "dark", rot=(0, 16 * s, -16 * s), pivot=(4.9 * s, 39, -32)); blob(R, h, (5.2 * s, 41.2, -32.6), (7.0, 2.8, 4.6), "tigD", rot=(14, 0, -18 * s)); blob(R, h, (3.4 * s, 32.4, -37.2), (6.0, 6.2, 4.6), "tigL"); [R.cube(h, (3.6 * s + 1.4 * q * s - 0.3, 32.6 + 0.9 * (q % 2), -39.7), (0.7, 0.7, 0.5), "strp") for q in range(3)]
        [R.cube(h, (8.0 * s - 0.5, 32.0 + 3.6 * q, -29 + q), (1.0, 1.7, 8 - q), "strp", rot=(0, 0, 10 * s), pivot=(8 * s, 34, -26)) for q in range(3)]; blob(R, h, (7.2 * s, 43.6, -21.4), (4.6, 4.4, 3), "tigD", rot=(-14, 0, -16 * s)); R.cube(h, (7.2 * s - 1.3, 42.4, -23.4), (2.6, 2.6, 0.6), "strp", rot=(-14, 0, -16 * s), pivot=(7.2 * s, 43.6, -21.4))
        R.curve(h, (3.8 * s, 31.0, -38), aim(0.12 * s, -1, -0.1), 4, 2.6, 2.6, 0.6, (7, 0, 0), "tusk"); [R.cube(h, (3.9 * s - 0.5, 28.8, -35.4 + 2.0 * q), (1.0, 1.7, 1.3), "tusk") for q in range(3)]; R.curve("jaw", (3.0 * s, 28.8, -37), aim(0.1 * s, 1, -0.1), 3, 1.8, 1.9, 0.6, (0, 0, 0), "tusk")
        for q in range(4): n = f"ruff{q}{(s + 1) // 2}"; ch.append([f"{n}_{j}" for j in range(3)]); R.tail(ch[-1], h, (7.6 * s, 40 - 4.0 * q, -23 + 0.4 * q), (0.8 * s, -0.55, 0.7), (4.2, 4.0, 3.6), (4.4, 1.8), (1.8, 0.8), ("tigL", "strp", "tigL", "tigD")[q])
    [R.cube(h, (x - 0.5, 29.2, -38.6), (1.0, 1.4, 1.0), "tusk") for x in (-1.6, -0.5, 0.6, 1.7)]; blob(R, "jaw", (0, 28.0, -32), (9.0, 4.0, 12), "tigL"); R.cube("jaw", (-3.4, 29.6, -37), (6.8, 0.8, 10), "dark"); R.cube("jaw", (-1.7, 30.0, -36.4), (3.4, 0.8, 8), "red"); [(ch.append([f"chin{q}_{j}" for j in range(3)]), R.tail(ch[-1], "jaw", (2.4 * (q - 1), 26.4, -34), (0.1 * (q - 1), -1, 0.4), (3.0, 2.8, 2.4), (2.8, 1.2), (1.4, 0.7), "tigL")) for q in range(3)]
    # quills: they lie back like thatch until something annoys it
    for n, par, y, z0, z1, k, L in (("qn", "neck", 39.6, -22, -15, 3, 15), ("qc", "chest", 38.4, -13, 0, 4, 20), ("qb", "body", 34.6, 3, 9, 3, 18), ("ql", "loin", 35.4, 11, 21, 4, 15)):
        b(n, par, (0, y - 2, (z0 + z1) / 2))
        for i, z in enumerate(np.linspace(z0, z1, k)):
            for q in range(7):
                a = math.radians((q - 3) * 23 + (11 if i % 2 else 0)); x = 6.6 * math.sin(a); l = L * r.uniform(0.85, 1.12) * (1 - 0.12 * abs(q - 3)); d = A(0.75 * math.sin(a), 0.30 + 0.18 * math.cos(a), 1.0); d /= np.linalg.norm(d); p = A(x, y - 5.0 * (1 - math.cos(a)) - 1.4, z); R.curve(n, tuple(p), aim(*d), 2, l * 0.35, 1.8, 1.5, (2, 0, 0), "quill"); R.curve(n, tuple(p + d * l * 0.62), aim(*d), 1, l * 0.18, 1.5, 1.4, (0, 0, 0), "quillL"); R.curve(n, tuple(p + d * l * 0.78), aim(*d), 2, l * 0.13, 1.4, 0.4, (2, 0, 0), "quill" if (i + q) % 3 else "quillL")
    # (what stands up later is longer, and red at the root)
    for n, par in (("p2_qa", "qc"), ("p2_qd", "qn"), ("p2_qe", "ql")):
        y, z0, k = {"qc": (38.6, -10, 6), "qn": (40, -19, 4), "ql": (35.6, 14, 4)}[par]; b(n, par, (0, y, z0))
        for i in range(k): s = (-1) ** i; a = math.radians(s * (14 + 9 * (i // 2))); d = A(math.sin(a), 0.62, 1.0); d /= np.linalg.norm(d); p = A(5 * math.sin(a), y - 1, z0 + 2.6 * (i // 2)); R.curve(n, tuple(p), aim(*d), 3, 8.4, 2.8, 1.8, (3, 0, 0), "fthR"); R.curve(n, tuple(p + d * 22), aim(*d), 2, 4.0, 1.8, 0.4, (3, 0, 0), "quillL")
    # the wings: a vulture's, bare at the wrist. They fold along the flank
    for sd, s in (("r", -1), ("l", 1)):
        p0, p1, p2 = A(7.0 * s, 37.4, -6), A(25 * s, 43, -9), A(44 * s, 41, -5); b(f"wa_{sd}", "chest", tuple(p0)); b(f"wb_{sd}", f"wa_{sd}", tuple(p1)); b(f"wc_{sd}", f"wb_{sd}", tuple(p2))
        for n, u, v, w in ((f"wa_{sd}", p0, p1, 5.4), (f"wb_{sd}", p1, p2, 4.2), (f"wc_{sd}", p2, p2 + A(13 * s, -3, 5), 3.2)): d = v - u; R.curve(n, tuple(u), aim(*(d / np.linalg.norm(d))), 3, np.linalg.norm(d) / 2.8, w, w * 0.8, (0, 0, 0), "tigD"); blob(R, n, tuple(u), (w * 1.3,) * 3, "tigD")
        for n, u, v, k, L0, L1 in ((f"wa_{sd}", p0 + A(4 * s, 0, 1), p1, 4, 17, 22), (f"wb_{sd}", p1, p2, 5, 23, 28), (f"wc_{sd}", p2, p2 + A(13 * s, -3, 5), 5, 29, 24)):
            for i in range(k): f = (i + 0.5) / k; p = u + (v - u) * f; L = L0 + (L1 - L0) * f; a = {f"wa_{sd}": 0.10 + 0.1 * f, f"wb_{sd}": 0.2 + 0.25 * f, f"wc_{sd}": 0.5 + 0.9 * f}[n]; d = A(a * s, -0.16, 1.0); d /= np.linalg.norm(d); R.curve(n, tuple(p), aim(*d), 4, L / 3.7, 4.6, 3.2, (-2, 0, 0), ("fth", "fthD")[i % 2], 1.0, 0.22); R.curve(n, tuple(p + A(0, 1.0, 0)), aim(*(d + A(0.05 * s, 0.02, 0))), 3, L * 0.17, 4.4, 3.0, (-2, 0, 0), ("fthR", "fth", "tigD")[i % 3], 1.0, 0.26)
        R.curve(f"wb_{sd}", tuple(p1), aim(0.3 * s, 0.6, -1), 3, 2.6, 2.6, 0.7, (12, 0, 0), "horn")
    for sd, s in (("r", -1), ("l", 1)):
        x, y, z = F["x"] * s, F["y"], F["z"]; b(f"fa_{sd}", "chest", (x, y, z)); b(f"fb_{sd}", f"fa_{sd}", (x, y - F["a"], z)); b(f"fc_{sd}", f"fb_{sd}", (x, y - F["a"] - F["b"], z)); blob(R, f"fa_{sd}", (x, y - 3, z + 0.5), (9, 15, 12), "tig"); blob(R, f"fa_{sd}", (x, y - 9.4, z), (7.6, 7, 8.6), "tig"); blob(R, f"fb_{sd}", (x, y - 16.4, z), (7.0, 12.4, 7.6), "tig"); [R.cube(q_, (x + 3.6 * s - 0.5, y_, z - 3.4), (1.2, 1.7, 6.8), "strp", rot=(0, 0, 0), pivot=(x, y_, z)) for q_, y_ in ((f"fa_{sd}", y - 5), (f"fa_{sd}", y - 9), (f"fb_{sd}", y - 13.6), (f"fb_{sd}", y - 17.4))]; paw(R, f"fc_{sd}", x, z, 9.0)
        x, y, z = H["x"] * s, H["y"], H["z"]; b(f"ha_{sd}", "loin", (x, y, z)); b(f"hb_{sd}", f"ha_{sd}", (x, y - H["a"], z)); b(f"hc_{sd}", f"hb_{sd}", (x, y - H["a"] - H["b"], z)); b(f"hd_{sd}", f"hc_{sd}", (x, y - H["a"] - H["b"] - H["can"], z)); blob(R, f"ha_{sd}", (x + 0.6 * s, y - 4.4, z), (9, 15, 13), "tig"); [R.cube(f"ha_{sd}", (x + 4.8 * s - 0.4, y - 3 - 3.6 * q, z - 5 + q), (1.0, 1.8, 10 - 2 * q), "strp") for q in range(3)]; blob(R, f"hb_{sd}", (x, y - H["a"] - 4, z), (6.6, 11, 7.6), "tig"); yy = y - H["a"] - H["b"]; blob(R, f"hc_{sd}", (x, yy - 3.4, z), (5.2, 9.6, 5.4), "tigD"); paw(R, f"hd_{sd}", x, z, 7.8, yy - H["can"])
    R.tail([f"tail_{j}" for j in range(7)], "loin", (0, 32, 23), (0, -0.1, 1), (6.4, 6.4, 6.2, 6, 5.8, 5.4, 5), (4.6, 3.4), (4.6, 3.4), "tig"); [R.cube(f"tail_{j}", (-2.6, 28.6 - 0.6 * j, 25.4 + 6.1 * j), (5.2, 5.2, 2.0), "strp") for j in range(1, 7)]; [R.curve("tail_6", (0, 28.4, 63), aim(0.6 * math.sin(k), 0.6 * math.cos(k), 1), 3, 4.4, 2.0, 0.5, (0, 0, 0), ("quill", "quillL")[i % 2]) for i, k in enumerate(np.arange(6) * math.pi / 3)]; return R, ch
def paw(R, b, x, z, w, y=4.4):
    blob(R, b, (x, y - 2.2, z - 1.8), (w, 4.4, w * 1.2), "tig"); [R.cube(b, (x + (q - 1.5) * w * 0.25 - w * 0.12, y - 4.4, z - w * 0.76 - 1.6), (w * 0.24, 3.0, 3.6), "tigL") for q in range(4)]; [R.cube(b, (x + (q - 1.5) * w * 0.25 - w * 0.06, y - 4.4, z - w * 0.76 - 3.8), (w * 0.12, 1.5, 2.6), "horn", rot=(14, 0, 0), pivot=(x, y - 3.4, z - w * 0.76 - 1.6)) for q in range(4)]

ALL = {"db_dead_plain": (akron, AK, (2.6, 5.4), 1.28), "db_moon_forest": (stag, Stag(), (2.2, 4.8), 1.06), "qiongqi": (qiong, Gung(), (3.8, 5.0), 1.95)}
P2ONLY = {"db_dead_plain": ("stab1", "triple", "sweep", "forest", "ram", "roar", "death", "changed"), "db_moon_forest": ("roar",), "qiongqi": ("roar",)}
P1ONLY = ("lance1", "lance2", "mow", "rear", "ride", "drag")
def held(key, n): return {"r": (["lance"], -3), "l": ([], 0)} if key == "db_dead_plain" and n not in P1ONLY else None
from lancermoves import MOVES, HOLD, WU                                                 # noqa: E402
def clips(key, chains, R, only=None):
    B = ALL[key][1]; return {n: (f(B) if n == "changed" else B.done(f(B), R, chains, held(key, n), n == "death") if key == "db_dead_plain" else B.done(f(B), R, chains)) for n, f in MOVES[key].items() if only is None or n in only}
def moon(rp, bp, key):
    """rpg:moon: how full it is, 0 (nothing hangs there) to 4 (all of it)."""
    import json
    def edit(f, *p):
        q = os.path.join(*p); d = json.load(open(q, encoding="utf-8")); f(d); json.dump(d, open(q, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    edit(lambda d: d["render_controllers"][f"controller.render.rpg.{key}"]["part_visibility"].extend({f"mq{i}_*": f"query.property('rpg:moon') >= {i}"} for i in (1, 2, 3, 4)), rp, "render_controllers", key + ".render_controllers.json"); edit(lambda d: d["minecraft:entity"]["description"]["properties"].update({"rpg:moon": {"type": "int", "range": [0, 4], "default": 1, "client_sync": True}}), bp, "entities", key + ".json")
def write(rp, bp):
    o = {}
    for key, (make, B, box, sc) in ALL.items():
        R, ch = make(); C = clips(key, ch, R); form = C.pop("changed"); o[key] = BB.write(rp, bp, key, R, C, HOLD, box, forms=form, scale=sc)
        if key == "db_moon_forest": moon(rp, bp, key)
    return o
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for key in sys.argv[2:] or ALL:
        make, B, box, sc = ALL[key]; R, ch = make(); png = f"{out}/{key}.png"; g = R.build("geometry.x", png, (15, 11))["minecraft:geometry"][0]; im = Image.open(png); print(key, len(R.bones), "bones", R.count, "cubes", round(R.used, 2)); C = clips(key, ch, R, ("idle", "changed"))
        def pic(p2, yaw, pitch=6, z=1.0, cy=None, cz=0):
            p = C["idle"].pose(0); pos = p.pop("pos", {})
            if p2: q = C["changed"].pose(0); u = q.pop("pos", {}); p = {k: tuple(np.add(p.get(k, Z), q.get(k, Z))) for k in {*p, *q}}; pos = {k: tuple(np.add(pos.get(k, Z), u.get(k, Z))) for k in {*pos, *u}}
            P, U, L = G.quads(g, p, pos, [b for b in R.bones if b.startswith("p1_" if p2 else "p2_")]); h = {"db_dead_plain": 50, "db_moon_forest": 54, "qiongqi": 34}[key]; return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(560, 520), scale=z * 230 / h, centre=(0, cy or h * 0.95, cz), ss=1)
        fz = {"db_dead_plain": (80, 0), "db_moon_forest": (66, -24), "qiongqi": (37, -28)}[key]; G.cells([pic(0, 35), pic(0, 90), pic(0, 8), pic(1, 35), pic(1, 90), pic(0, 200), pic(0, 20, 4, 2.6, *fz), pic(1, 8)], 4).save(f"{out}/{key}_view.png")
