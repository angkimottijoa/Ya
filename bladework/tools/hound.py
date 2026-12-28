"""연타, the first lot (docs/arcania/boss_redesign.md): db_spare_bonehound 가름. A hound of bones that has kept its litter where its heart was.
At 60% the ribs open and they come out.
        To do: he sheds a bone where he lands. Kick it, and he has to go and fetch it - he is a dog - and there is his back.

    python3 tools/hound.py out_dir"""
import math, os, sys
import numpy as np
import bosskit as K, bigbody as BB
from bosskit import A, Rig
from bigbody import blob, round_
from taowu import Beast
import flurry as FL
PAL = {**FL.PAL, "bn": ((206, 196, 172), "tomb"), "bnD": ((156, 144, 124), "tomb"), "bnL": ((226, 218, 196), "bone"), "marrow": ((74, 56, 54), "soil"), "pelt": ((74, 70, 76), "fur"), "peltD": ((50, 47, 55), "fur"), "will": ((170, 208, 214), "glow")}
Z = (0, 0, 0); aim = FL.aim
class Hound(Beast):
    F = dict(x=5.6, y=27.0, z=-11.0, a=12.4, b=10.8, foot=3.8); H = dict(x=4.8, y=26.0, z=14.0, a=9.4, b=8.8, can=8.8, foot=2.6); tails, crest = 7, False
    st = {**Beast.st, "bp": (0, -2.8, 0), "lo": (-3, 0, 0), "ch": (4, 0, 0), "nk": (6, 0, 0), "hd": (2, 0, 0), "tl": (18, 0, 0), "rb": 0.0}
    def seq(s, L, *ks, loop=False):
        c = super().seq(L, *ks, loop=loop); [c.key(f"ribs_{sd}", *[(t, (0, 0, q * {**s.st, **p}["rb"]), *(e or ["io"])) for t, p, *e in ks], late=0.03) for sd, q in (("r", 1), ("l", -1))]; return c
def longbone(R, b, x, y0, y1, z, w, kind="bn"):
    """A shaft with a knuckle at either end."""
    round_(R, b, (x, (y0 + y1) / 2, z), w * 0.5, y0 - y1 - w, kind); [blob(R, b, (x, y, z), (w * 1.7, w * 1.3, w * 1.8), "bnD" if i else kind) for i, y in enumerate((y0 - w * 0.4, y1 + w * 0.4))]
def paw(R, b, x, z, w, y):
    blob(R, b, (x, y - 1.6, z - 1.2), (w, 3.0, w * 1.3), "bnD"); [(R.cube(b, (x + (q - 1) * w * 0.36 - w * 0.14, y - 3.8, z - w * 0.8 - 1.2), (w * 0.28, 2.4, 3.8), "bn"), R.cube(b, (x + (q - 1) * w * 0.36 - w * 0.09, y - 3.8, z - w * 0.8 - 3.8), (w * 0.18, 1.4, 3.0), "horn", rot=(12, 0, 0), pivot=(x, y - 3, z - w * 0.8 - 1.2))) for q in range(3)]
def skull(R, h, j, c, k=1.0, eye="will"):
    """c: where the neck meets it. Long in the nose."""
    x, y, z = c; P = lambda a, b, d: (x + a * k, y + b * k, z + d * k); S = lambda *v: tuple(q * k for q in v)
    blob(R, h, P(0, 2.4, -4), S(9.4, 7.4, 9.4), "bn"); blob(R, h, P(0, 1.4, -13), S(5.8, 5.0, 12), "bn"); R.cube(h, P(-1.5, 3.4, -18.4), S(3.0, 1.6, 12), "bnL", rot=(5, 0, 0), pivot=P(0, 4, -8)); R.cube(h, P(-1.9, 0.6, -20.0), S(3.8, 3.0, 2.2), "dark"); R.cube(h, P(-0.5, 0.4, -20.3), S(1.0, 3.4, 2.4), "bnD"); R.cube(h, P(-0.8, 5.6, -7), S(1.6, 1.8, 9), "bnD")
    for s in (-1, 1):
        R.cube(h, P(3.2 * s - 1.7, 1.7, -9.4), S(3.4, 3.4, 3.2), "dark", rot=(0, 24 * s, 10 * s), pivot=P(3.2 * s, 3.4, -8)); R.cube(h, P(3.5 * s - 1.0, 2.3, -10.1), S(2.0, 2.0, 1.4), eye, rot=(0, 24 * s, 45), pivot=P(3.5 * s, 3.3, -9.4)); blob(R, h, P(3.6 * s, 5.4, -8.2), S(4.4, 1.6, 4.6), "bn", rot=(8, 0, -16 * s)); R.cube(h, P(4.4 * s - 0.6, -0.6, -8.4), S(1.2, 1.6, 8), "bnD", rot=(0, 10 * s, 0), pivot=P(4.4 * s, 0, -5))
        R.curve(h, P(2.4 * s, -0.6, -18.0), aim(0.10 * s, -1, -0.12), 2, 2.5 * k, 1.7 * k, 0.6 * k, (10, 0, 0), "tusk"); [R.cube(h, P(2.5 * s - 0.5, -2.4 + 0.2 * (q % 2), -15.6 + 2.1 * q), S(1.0, 1.9, 1.3), "tusk") for q in range(4)]
        [blob(R, j, P(2.3 * s, -2.8, -10.4), S(1.7, 2.2, 14), "bnD"), R.curve(j, P(2.1 * s, -2.2, -16.4), aim(0.1 * s, 1, -0.15), 2, 2.1 * k, 1.5 * k, 0.5 * k, (0, 0, 0), "tusk")]; [R.cube(j, P(2.3 * s - 0.45, -2.0, -14 + 2.1 * q), S(0.9, 1.5, 1.2), "tusk") for q in range(4)]
    blob(R, j, P(0, -3.0, -17), S(4.4, 2.0, 2.6), "bnD")
def hound():
    R = Rig("garm", 1024, PAL, 2); r = np.random.default_rng(35); b = R.bone; ch = []; F, H = Hound.F, Hound.H
    b("root", None, Z); b("body", "root", (0, 27, 2)); b("loin", "body", (0, 28, 6)); b("chest", "body", (0, 29, -4)); b("neck", "chest", (0, 31.5, -14)); b("head", "neck", (0, 35.5, -25)); b("jaw", "head", (0, 34, -27))
    # the string of it: every knuckle with its spine
    def vert(par, y, z, k, h): blob(R, par, (0, y, z), (4.4 * k, 4.0 * k, 3.0 * k), "bn"); R.cube(par, (-0.7 * k, y + 1.4 * k, z - 0.6), (1.4 * k, h, 2.0 * k), "bnD", rot=(24, 0, 0), pivot=(0, y, z)); [R.cube(par, (s * 2.0 * k - (2.4 * k if s < 0 else 0), y - 0.6, z - 0.7), (2.4 * k, 1.2, 1.5), "bnD", rot=(0, 0, -14 * s), pivot=(0, y, z)) for s in (-1, 1)]
    [vert("chest", 32.6 - 0.02 * i * i, -13 + 3.5 * i, 1.12, 5.0 - 0.4 * i) for i in range(5)]; [vert("body", 32.0 - 0.1 * i, 4.4 + 3.4 * i, 1.0, 2.8) for i in range(1)]; [vert("loin", 31.8 - 0.3 * i, 7.8 + 3.3 * i, 1.0, 2.6) for i in range(4)]; [vert("neck", 32.4 + 1.15 * i, -15.4 - 3.0 * i, 0.92, 3.4) for i in range(4)]
    # the cage. It is hinged on the back
    for sd, s in (("r", -1), ("l", 1)):
        g = b(f"ribs_{sd}", "chest", (1.4 * s, 32, -5))
        for i in range(7): z = -13.4 + 3.1 * i; k = (0.86, 0.98, 1.06, 1.08, 1.04, 0.94, 0.80)[i]; R.curve(g, (1.6 * s, 32.0, z), aim(1.0 * s, 0.10, 0.16), 6, 4.1 * k, 1.9, 1.1, (0, 0, 29 * s), "bn" if i % 2 else "bnL")
        blob(R, f"chest", (7.2 * s, 30.4, -11.6), (2.4, 11, 7), "bn", rot=(-14, 0, -12 * s)); R.cube("chest", (8.0 * s - 0.5, 26.6, -11.4), (1.0, 8.4, 1.4), "bnD", rot=(-14, 0, -12 * s), pivot=(7.4 * s, 30, -11.6)); blob(R, "loin", (4.4 * s, 28.8, 14.4), (3.4, 9, 9), "bn", rot=(18, 0, -14 * s)); blob(R, "loin", (3.6 * s, 25.4, 18), (2.6, 3.4, 5), "bnD")
    R.cube("chest", (-1.0, 17.6, -14.5), (2.0, 1.8, 14), "bnD", rot=(-4, 0, 0), pivot=(0, 18, -8))
    # what he keeps in there: three of them, asleep one on the other
    P1 = b("p1_litter", "chest", (0, 26, -4)); round_(R, P1, (0, 21.6, -4), 5.2, 3.2, "marrow")
    for i, (x, y, z, a) in enumerate(((-2.6, 24.0, -8.0, 28), (2.8, 24.6, -4.0, -40), (-0.6, 27.4, -0.8, 12))): n = b(f"p1_pup{i}", P1, (x, y, z), (6, a, 0)); m = b(f"p1_pupj{i}", n, (x, y - 0.4, z - 0.6)); skull(R, n, m, (x, y, z + 1.0), 0.44, "lampl"); blob(R, n, (x, y - 0.4, z + 3.4), (3.6, 3.2, 4.4), "bnD")
    # what there is left of his coat, along the back; a collar, and four links of what used to hold him
    def rag(n, par, p, d, L, w, k, m=3): ch.append([f"{n}_{j}" for j in range(m)]); R.tail(ch[-1], par, p, d, tuple(L * q / m for q in np.linspace(1.1, 0.9, m)), (w, w * 0.5), (1.1, 0.5), k)
    i = 0
    for z, par, y, L in ((-22, "neck", 38.4, 9), (-17, "neck", 36.4, 11), (-12, "chest", 36.0, 13), (-7, "chest", 35.8, 12), (-2, "chest", 35.0, 10), (8, "loin", 33.6, 8), (14, "loin", 32.6, 8)):
        blob(R, par, (0, y - 1.0, z + 1), (5.4, 2.0, 5.4), "pelt")
        for s in (-1, 1): rag(f"rag{i}", par, (2.2 * s, y - 0.6, z + r.uniform(-1, 1)), (0.75 * s, -0.75, 0.5), L + r.uniform(-1, 2), 5.2, ("pelt", "peltD")[i % 2]); i += 1
    for s in (-1, 1): rag(f"ear{(s + 1) // 2}", "head", (3.8 * s, 40.4, -26.4), (0.9 * s, 0.35, 0.7), 8, 4.4, "peltD"); rag(f"hock{(s + 1) // 2}", "loin", (4.6 * s, 31, 17), (0.4 * s, -1, 0.4), 11, 5, "pelt")
    round_(R, "neck", (0, 34.6, -20.0), 4.6, 2.6, "leatherD", "z", 3); [R.cube("neck", (4.4 * math.sin(a) - 0.7, 34.6 + 4.4 * math.cos(a) - 0.7, -21.8), (1.4, 1.4, 1.4), "iron", rot=(0, 0, math.degrees(-a)), pivot=(4.4 * math.sin(a), 34.6 + 4.4 * math.cos(a), -21)) for a in np.arange(8) * math.pi / 4]; ch.append([f"link_{j}" for j in range(5)]); R.tail(ch[-1], "neck", (0, 30.0, -19.6), (0, -1, 0.1), (2.6,) * 5, (1.7, 1.7), (1.1, 1.1), "iron")
    skull(R, "head", "jaw", (0, 35.6, -25.0), 1.02)
    for sd, s in (("r", -1), ("l", 1)):
        x, y, z = F["x"] * s, F["y"], F["z"]; b(f"fa_{sd}", "chest", (x, y, z)); b(f"fb_{sd}", f"fa_{sd}", (x, y - F["a"], z)); b(f"fc_{sd}", f"fb_{sd}", (x, y - F["a"] - F["b"], z)); longbone(R, f"fa_{sd}", x, y + 1, y - F["a"], z, 3.0); longbone(R, f"fb_{sd}", x, y - F["a"], y - F["a"] - F["b"], z, 2.6); round_(R, f"fb_{sd}", (x, y - F["a"] - 5, z + 1.7), 0.6, 8, "bnD"); paw(R, f"fc_{sd}", x, z, 5.4, F["foot"]); rag(f"cuff{sd}", f"fa_{sd}", (x + 1.2 * s, y - 1, z + 1.4), (0.4 * s, -1, 0.4), 10, 5, "peltD")
        x, y, z = H["x"] * s, H["y"], H["z"]; b(f"ha_{sd}", "loin", (x, y, z)); b(f"hb_{sd}", f"ha_{sd}", (x, y - H["a"], z)); b(f"hc_{sd}", f"hb_{sd}", (x, y - H["a"] - H["b"], z)); b(f"hd_{sd}", f"hc_{sd}", (x, y - H["a"] - H["b"] - H["can"], z)); longbone(R, f"ha_{sd}", x, y + 1, y - H["a"], z, 3.4); longbone(R, f"hb_{sd}", x, y - H["a"], y - H["a"] - H["b"], z, 2.8); yy = y - H["a"] - H["b"]; longbone(R, f"hc_{sd}", x, yy, yy - H["can"], z, 2.2); q = yy - H["can"]; paw(R, f"hd_{sd}", x, z, 4.8, q)
        if s > 0: round_(R, f"ha_{sd}", (x, y - 6, z), 2.2, 3.4, "rope"); R.cube(f"ha_{sd}", (x + 1.4, y - 11.5, z - 0.8), (1.0, 11, 1.6), "barkL")               # (somebody set that leg once)
    R.tail([f"tail_{j}" for j in range(7)], "loin", (0, 30.4, 20), (0, 0.1, 1), (4.0, 4.0, 3.8, 3.6, 3.4, 3.2, 3.0), (3.0, 1.3), (3.0, 1.3), "bn"); [R.cube(f"tail_{j}", (-0.5, 31.4 + 0.3 * j, 21 + 3.7 * j), (1.0, 1.8, 1.4), "bnD") for j in range(6)]; rag("tuft0", "tail_6", (0, 32, 45), (0.2, -0.5, 1), 9, 4, "pelt"); rag("tuft1", "tail_5", (0, 31.4, 41), (-0.2, -0.8, 1), 9, 4, "peltD"); return R, ch
SCALE = 1.55; ALL = {"db_spare_bonehound": (hound, Hound(), (2.2, 3.4), SCALE)}
from houndmoves import MOVES, HOLD, WU                                       # noqa: E402
def clips(key, chains, R, only=None): B = ALL[key][1]; return {n: (B.done(f(B), R, chains) if n != "changed" else f(B)) for n, f in MOVES[key].items() if only is None or n in only}
def write(rp, bp): key = "db_spare_bonehound"; R, ch = hound(); C = clips(key, ch, R); form = C.pop("changed"); return {key: BB.write(rp, bp, key, R, C, HOLD, ALL[key][2], forms=form, scale=SCALE)}
if __name__ == "__main__":
    import geoview as G
    from PIL import Image
    out = sys.argv[1]; key = "db_spare_bonehound"; os.makedirs(out, exist_ok=True); R, ch = hound(); png = f"{out}/{key}.png"; g = R.build("geometry.x", png, (15, 11))["minecraft:geometry"][0]; im = Image.open(png); print(len(R.bones), "bones", R.count, "cubes", round(R.used, 2)); C = clips(key, ch, R, ("idle", "changed"))
    def pic(f, yaw, pitch=8):
        p = C["idle"].pose(1.0); pos = p.pop("pos", {})
        if f: q = C["changed"].pose(1.0); q.pop("pos", {}); p = {k: tuple(np.add(p.get(k, Z), q.get(k, Z))) for k in {*p, *q}}
        P, U, L = G.quads(g, p, pos, [b for b in R.bones if b.startswith("p1_" if f else "p2_")]); return G.shot(P, U, L, im, im.size, yaw=yaw, pitch=pitch, size=(620, 500), scale=8, centre=(0, 25, 0), ss=1)
    G.cells([pic(f, y, q) for f in (0, 1) for y, q in ((35, 8), (90, 4), (8, 4))], 3).save(f"{out}/{key}_view.png")
