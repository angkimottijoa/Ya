"""Plain mobs made anew, the third lot: the desert, the ice canyon, the volcano, the wrecks (level 33 to 35)."""
import math
from bosskit import A
from fieldkit import Man, Beast, Body, face, hollow, eyeball, aim, blob, round_, spire
from field_a import goblin, rogue, straps, skirt, bird, spider, L_R, SKIN
from field_b import canine, tatter, ring
M = {}
def mob(f): M[f.__name__] = f; return f
def bow(R, hand=1, L=9.5, wood="wood", grip="strapD", tip="tooth"):
    x, y, z = R.hand(hand); w = "weapon"
    R.box(w, (x, y, z - 1.2), (1.2, 3.4, 1.3), grip)
    for s in L_R: R.curve(w, (x, y + 1.5 * s, z - 1.3), aim(0, s, -0.35), 4, L / 3.4, 1.2, 0.6, (34 * s if s > 0 else -34, 0, 0), wood); R.box(w, (x, y + (L * 0.86) * s, z + 1.0), (0.8, 1.2, 0.8), tip)
    R.box(w, (x, y, z + 1.4), (0.2, L * 1.72, 0.2), "cord")
def lizard(pal, y=4.0, len_=1.0, wide=1.0, eye="iris"):
    """Flat on the ground, elbows out."""
    R = Beast({"bel": ((196, 176, 136), "belly"), "gum": ((120, 62, 58), "flesh2"), **pal}, (0, y, 0), (4.4, y + 0.2, -5.0, 2.0), (4.4, y + 0.2, 5.0, 2.0), (0, y + 1.0, -7.0), (0, y, 7.0)); b, h = "body", "head"
    R.soft(b, (0, y + 0.4, -3.4), (7.6 * wide, 4.4, 7.2), "sk"); R.soft(b, (0, y + 0.3, 2.8), (8.2 * wide, 4.6, 7.6), "sk"); R.soft(b, (0, y + 2.3, -0.2), (5.0 * wide, 1.2, 12.6), "skD"); R.soft(b, (0, y - 1.7, 0), (6.0 * wide, 1.0, 11.6), "bel")
    R.soft(h, (0, y + 1.5, -8.0), (5.0, 3.8, 3.6), "sk"); R.soft(h, (0, y + 1.7, -11.0), (6.0, 3.2, 4.6), "sk"); R.soft(h, (0, y + 1.3, -14.0), (4.4, 2.3, 3.4), "sk", (6, 0, 0)); R.soft(h, (0, y - 0.1, -11.8), (4.8, 1.2, 6.4), "bel"); [R.box(h, (1.0 * s, y + 2.2, -15.5), (0.6, 0.5, 0.4), "gum") for s in L_R]
    for s in L_R:
        eyeball(R, h, (2.8 * s, y + 2.9, -11.4), 1.9, eye, "skD", s)
        for n, z0, k in (("f", -5.0, -1), ("b", 5.0, 1)):
            q = f"leg_{n}{'l' if s > 0 else 'r'}"; R.soft(q, (5.2 * s, y - 0.1, z0 + 0.4 * k), (4.0, 2.4, 2.8), "sk", (0, 0, -14 * s)); R.soft(q + "_jt", (6.6 * s, 1.7, z0 + 0.3 * k), (1.9, 3.4, 2.1), "skD"); R.box(q + "_jt", (6.9 * s, 0.5, z0 - 0.7), (2.9, 1.0, 3.0), "skD"); [R.box(q + "_jt", (6.9 * s + (i - 1) * 1.1, 0.4, z0 - 2.9), (0.7, 0.7, 1.9), "sk", (0, -18 * (i - 1), 0)) for i in range(3)]
    return R
# ================================================================ 사막
@mob
def desert_kobold():
    """Sand in every fold. The turban was a merchant's, and it is far too big."""
    sk = (164, 120, 78); R = Man({"sk": (sk, "scales"), "skD": ((122, 86, 60), "scales"), "bel": ((206, 178, 132), "belly"), "tur": ((178, 154, 112), "linen"), "turD": ((134, 74, 52), "linen"), "vest": ((92, 78, 88), "linen"), "trs": ((150, 130, 100), "linen"), "gem": ((84, 152, 146), "lit"), "iris": ((220, 168, 60), "lit"), "mth": ((70, 40, 36), "flesh2")}, hip=8.0, hx=1.9, sh=16.0, sx=4.5, arm=(4.2, 3.8), neck=15.8, nz=-1.4); b, h = "body", "head"
    R.legs("trs", "sk", 2.9, "skD", fw=2.9, toe=1.5, fh=1.4, bare=True, splay=12); R.torso("vest", (7.0, 4.8), (6.2, 4.6), "turD", "gold"); R.soft(b, (0, 12.2, -1.3), (3.4, 6.4, 3.2), "bel"); R.soft(b, (0, 9.6, -0.9), (4.8, 3.4, 4.2), "bel"); skirt(R, "turD", 8.4, 3.4, wd=(6.4, 4.8)); R.arms("sk", "sk", "skD", 2.4, hw=2.4, cuff="strap")
    R.soft(h, (0, 18.8, -1.6), (5.6, 4.6, 5.2), "sk"); R.soft(h, (0, 18.0, -5.2), (3.6, 2.6, 3.6), "sk", (5, 0, 0)); R.box(h, (0, 16.6, -4.8), (3.0, 0.9, 3.8), "bel"); [R.box(h, (0.8 * s, 18.7, -7.0), (0.5, 0.5, 0.4), "mth") for s in L_R]; R.box(h, (0.9, 17.0, -6.9), (0.6, 1.0, 0.5), "tooth")
    for s in L_R: eyeball(R, h, (2.5 * s, 19.5, -3.2), 1.8, lid="skD", out=s); R.box(h, (4.2 * s, 18.9, -0.6), (3.6, 2.4, 0.7), "sk", (0, -28 * s, -20 * s)); R.box(h, (5.6 * s, 18.3, 0.2), (1.8, 1.3, 0.6), "skD", (0, -28 * s, -20 * s))
    for i, (yy, w, t, a) in enumerate(((21.2, 7.6, 1.8, 3), (22.5, 7.9, 1.8, -4), (23.8, 6.4, 1.5, 5))): R.soft(h, (0.2 * (i - 1), yy, -1.2), (w, t, w * 0.94), "tur" if i != 1 else "turD", (-4, 0, a))
    R.box(h, (0, 22.3, -5.2), (1.5, 1.8, 0.7), "gold"); R.box(h, (0, 22.3, -5.5), (0.8, 1.0, 0.5), "gem"); R.lock(h, (1.6, 21.4, 2.4), (0.3, -1, 0.5), 8.0, 2.4, 1.7, "tur", (-5, 0, 0), 3, 0.5)
    R.bone("tail", b, (0, 9, 2)); [R.soft("tail", (0, 8.2 - 0.9 * i, 3.0 + 2.1 * i), (2.9 - 0.45 * i, 2.7 - 0.42 * i, 2.8), "sk" if i % 2 == 0 else "skD", (20, 0, 0)) for i in range(5)]
    x, yy, z = R.hand(-1); w = "weapon"; R.box(w, (x, yy, z), (0.9, 1.1, 3.6), "strapD"); R.box(w, (x, yy, z - 2.0), (1.1, 2.6, 0.7), "gold"); [R.box(w, (x, yy + dy, z - 3.8 - 2.3 * i), (0.5, hh, 2.7), "steel", (a, 0, 0)) for i, (dy, hh, a) in enumerate(((0.1, 1.7, 4), (-0.2, 2.1, 10), (0.2, 1.7, 26)))]; straps(R, "strap", 1.1, -2.6, 44, 12.4); R.soft(b, (-2.0, 12.0, 3.8), (5.0, 5.8, 3.0), "tur"); R.box(b, (-2.0, 15.0, 3.8), (3.0, 1.0, 2.0), "cord"); return R
@mob
def sand_lizard():
    """Fat in the tail, where it keeps the summer's water and the poison both."""
    R = lizard({"sk": ((190, 148, 92), "scales"), "skD": ((142, 98, 64), "scales"), "spot": ((74, 58, 54), "scales"), "iris": ((224, 170, 66), "lit"), "tg": ((92, 88, 130), "flesh2")}); b, h = "body", "head"
    for i, (x, z, w) in enumerate(((-2.2, -5.0, 1.9), (1.8, -3.4, 2.2), (-1.4, -1.0, 2.5), (2.4, 1.2, 1.9), (-2.4, 3.0, 2.2), (1.2, 4.8, 2.3))): R.box(b, (x, 6.6, z), (w, 0.7, w * 1.1), "spot", (0, 20 * i, 0))
    [R.lock(b, (3.9 * s, 4.6, -4.4 + 2.1 * i), (s, 0.15, 0.4), 1.7, 1.0, 0.35, "skD", n=1) for s in L_R for i in range(5)]; [R.lock(h, (2.5 * s, 5.6, -7.0 - 0.4 * i), (s, 0.5 - 0.5 * i, 0.9), 2.6, 1.2, 0.4, "skD", n=1) for s in L_R for i in range(3)]
    for i, w in enumerate((4.0, 4.8, 4.8, 4.0, 2.8, 1.6)): R.soft("tail", (0.5 * math.sin(i), 3.9 - 0.34 * i, 8.0 + 2.3 * i), (w, w * 0.8, 2.7), "skD" if i % 2 else "sk", (6, 9 * math.cos(i), 0))
    R.box(h, (0.3, 4.2, -16.6), (1.0, 0.3, 2.4), "tg", (8, -8, 0)); return R
@mob
def caravan_raider():
    """Wrapped to the eyes. Rides down on the last camel in the line."""
    R = rogue({"robe": ((176, 156, 122), "linen"), "robeD": ((132, 108, 84), "linen"), "ind": ((58, 74, 104), "linen"), "indD": ((42, 52, 78), "linen"), "trs": ((118, 104, 88), "linen"), "fl": ((196, 176, 140), "quill"), "flR": ((150, 62, 50), "quill")}, skin=(150, 106, 76)); b, h = "body", "head"
    R.legs("trs", "robeD", 3.5, "boot", cuff="cord"); R.torso("robe", (9.0, 5.4), (7.8, 5.0), "ind", "brass"); [R.box(b, (1.5 * s, 19.2, -2.9), (1.8, 7.0, 0.7), "robeD", (0, 0, 20 * s)) for s in L_R]; R.soft(b, (0, 13.2, 0), (8.5, 2.2, 5.9), "ind"); skirt(R, "robe", 12.4, 7.6, wd=(8.2, 5.2), t=0.8, spread=7); R.box(b, (2.6, 9.8, -3.8), (1.9, 6.4, 0.6), "ind", (-5, 0, 6), grad=(0, 1.1)); R.arms("robe", "robe", "skin", 3.0, cuff="strap")
    R.soft(b, (0, 23.0, -0.6), (9.6, 2.4, 6.4), "ind"); R.soft(b, (0.4, 21.8, -2.6), (6.6, 3.0, 2.6), "indD", (-10, 0, 0))
    c, F = R.skull(face((150, 106, 76), (176, 136, 74), (40, 30, 28), eye=0.42, wide=0.46), size=(6.8, 7.0, 6.6), nose=None, ears=False); y, z = c[1], c[2]; R.soft(h, (0, y - 1.9, z - 0.3), (7.5, 3.5, 7.5), "ind", (3, 0, 0)); R.box(h, (0, y - 1.0, F - 0.6), (2.0, 1.6, 0.9), "ind"); R.soft(h, (0, y + 2.9, z), (7.9, 2.6, 7.7), "robe", (-5, 0, 3)); R.soft(h, (0, y + 4.5, z + 0.3), (6.0, 1.3, 6.0), "robe"); R.box(h, (0, y + 2.0, z - 0.1), (8.2, 0.9, 7.9), "cord"); R.soft(h, (0, y + 0.2, z + 3.2), (7.4, 6.4, 1.6), "robe"); [R.box(h, (3.6 * s, y + 0.1, z + 0.9), (0.9, 5.4, 4.6), "robe") for s in L_R]; [R.lock(h, (1.6 * s, y - 2.6, z + 3.6), (0.2 * s, -1, 0.4), 6.0, 3.0, 2.2, "robe", n=2, t=0.7) for s in L_R]
    q = R.bone("quiver", b, (2, 20, 2.5)); r = (0, 0, -24); p = (0.5, 18, 4.0); R.soft(q, (0.5, 17.4, 4.3), (3.2, 10.4, 2.9), "strap", r, p); R.box(q, (0.5, 22.3, 4.3), (3.6, 1.0, 3.3), "indD", r, p); [R.box(q, (0.5 + dx, 24.3 + e, 4.3 + dz), (0.9, 3.6, 0.9), k, r, p) for dx, dz, e, k in ((-1, 0.5, 0, "fl"), (0.1, -0.6, 0.6, "flR"), (1.0, 0.4, 0.1, "fl"), (0, 0.9, 1.0, "fl"))]; straps(R, "strap", 1.2, -3.1, 36)
    x, yy, zz = R.hand(1); R.bone("weapon", "arm_l_jt", (x, yy, zz)); bow(R); return R
# ================================================================ 얼음 협곡
@mob
def snow_wolf():
    """Winter-thin under all that coat."""
    R = canine({"fur": ((176, 182, 190), "pelt"), "furD": ((118, 128, 146), "pelt"), "furL": ((206, 208, 208), "pelt"), "bel": ((214, 212, 206), "pelt"), "tip": ((206, 210, 214), "pelt"), "nose": ((44, 44, 54), "flesh2"), "ear": ((150, 132, 134), "flesh2"), "iris": ((120, 186, 214), "lit"), "ice": ((158, 196, 214), "lit")}, leg=9.0, girth=1.04, head=1.06, snout=5.0, ear=3.0, earw=2.0, tail=(3.2, 4.6, 2.4, 4.2, 4)); b, h = "body", "head"; y = 9.0
    for i in range(4): z = -5.2 + 2.9 * i; R.curve(b, (0.5 * (-1) ** i, y + 4.5 - 0.5 * i, z), aim(0.1 * (-1) ** i, 0.8, 1), 2, 2.0, 2.5, 1.1, (-14, 0, 0), "furD" if i % 2 else "furL", 1.8, 1.0)
    [R.lock(b, (x, y + 1.5, -7.6), (0.2 * x, -1, -0.2), 4.4, 2.0, 0.8, "furL", n=2, t=1.0) for x in (-2.4, -0.8, 0.8, 2.4)]; [R.lock(b, (2.3 * s, y - 1.6, -2.6 + 2.0 * i), (0.1 * s, -1, 0.1), 1.9 + 0.5 * (i % 2), 0.7, 0.25, "ice", n=1) for s in L_R for i in range(4)]; return R
@mob
def frost_sprite():
    """A snowflake that learned to be curious."""
    R = Body({"co": ((214, 232, 238), "lit"), "ic": ((136, 180, 208), "ice"), "icD": ((92, 134, 176), "ice"), "sn": ((206, 216, 224), "pelt"), "eye": ((38, 54, 88), "flesh2"), "gl": ((224, 240, 244), "lit")}); R.need = (); b = R.bone("body", "root", (0, 12, 0)); c = (0, 12.0, 0)
    R.soft(b, c, (7.0, 7.0, 6.4), "sn"); R.soft(b, c, (5.4, 8.0, 5.6), "sn"); R.soft(b, (0, 11.6, -2.6), (5.0, 4.4, 1.6), "co"); [(R.box(b, (1.35 * s, 12.2, -3.7), (1.1, 1.9, 0.5), "eye"), R.box(b, (1.35 * s + 0.2, 12.7, -3.95), (0.5, 0.5, 0.2), "gl")) for s in L_R]; R.box(b, (0, 10.7, -3.7), (0.9, 0.5, 0.4), "eye")
    for i in range(6):
        a = math.radians(30 + 60 * i); d = (math.cos(a), math.sin(a), 0.12); p = (3.0 * d[0], 12 + 3.0 * d[1], 1.4); R.spar(b, p, aim(*d), 6.2, 1.2, "ic"); m = (p[0] + 3.4 * d[0], p[1] + 3.4 * d[1], 1.8); [R.spar(b, m, aim(math.cos(a + 0.9 * k), math.sin(a + 0.9 * k), 0.1), 2.7, 0.9, "icD") for k in L_R]; R.box(b, (p[0] + 6.4 * d[0], p[1] + 6.4 * d[1], 2.1), (1.5, 1.5, 1.2), "co", (0, 0, math.degrees(a) + 45))
    [R.lock(b, (x, 8.6, 0.4), (0.15 * x, -1, 0.35), L, 1.5, 0.5, "icD" if i % 2 else "ic", n=2) for i, (x, L) in enumerate(((-2.0, 2.6), (-0.7, 4.0), (0.8, 3.2), (2.1, 2.2)))]; [R.lock(b, (x, 15.4, 0), (0.25 * x, 1, 0.3), 2.0, 1.7, 0.6, "sn", n=2) for x in (-1.6, 0, 1.6)]; return R
@mob
def yeti_cub():
    """Not grown yet. He has not been told how strong he is."""
    sk = (112, 126, 150); R = Man({"fur": ((204, 208, 210), "pelt"), "furD": ((156, 166, 182), "pelt"), "furL": ((222, 220, 212), "pelt"), "sk": (sk, "flesh2"), "skD": ((80, 92, 118), "flesh2"), "horn": ((132, 122, 112), "thorn"), "iris": ((86, 150, 196), "lit"), "mth": ((74, 52, 66), "flesh2")}, hip=8.0, hx=3.0, sh=17.6, sx=7.2, arm=(6.2, 6.6), neck=17.6, nz=-1.4); b, h = "body", "head"
    R.legs("fur", "fur", 4.8, "sk", fw=4.6, toe=1.8, fh=1.9, bare=True, splay=12); R.soft(b, (0, 11.0, 0.2), (11.0, 8.0, 8.4), "fur"); R.soft(b, (0, 16.0, 0.4), (11.8, 6.6, 8.2), "fur"); R.soft(b, (0, 11.6, -2.2), (7.0, 7.6, 5.0), "furL"); tatter(R, b, [(x, 8.6, z) for x, z in ((-4.2, -3.0), (-1.4, -3.9), (1.4, -3.9), (4.2, -3.0), (-4.4, 3.0), (0, 4.0), (4.4, 3.0))], 3.0, "furD", 2.8, 1.2)
    R.arms("fur", "fur", "sk", 4.0, hw=4.2, puff=1.1); [tatter(R, f"arm_{q}_jt", [(7.2 * s + x, 8.6, z) for x, z in ((1.6, 0.4), (-1.4, 0.6), (0, 2.0), (0.2, -1.6))], 2.6, "furD", 2.2, 1.0) for q, s in (("l", 1), ("r", -1))]; [R.lock(b, (4.6 * s, 18.8, zz), (s, -0.55, 0), 3.6, 3.0, 1.4, "furD", n=2, t=1.6) for s in L_R for zz in (-1.8, 1.6)]
    R.soft(h, (0, 21.9, -1.6), (9.0, 8.0, 7.6), "fur"); R.soft(h, (0, 21.6, -4.2), (6.6, 5.6, 3.2), "sk"); R.soft(h, (0, 24.4, -5.1), (6.8, 1.5, 2.0), "fur", (10, 0, 0)); R.soft(h, (0, 20.9, -6.0), (2.4, 1.5, 1.0), "skD")
    R.bone("jaw", h, (0, 19.4, -4)); R.soft("jaw", (0, 18.9, -5.0), (5.4, 1.5, 2.6), "sk"); R.box(h, (0, 19.7, -6.0), (3.8, 0.5, 0.5), "mth"); [R.box("jaw", (1.5 * s, 19.9, -6.3), (0.7, 1.0, 0.5), "tooth") for s in L_R]
    for s in L_R: R.box(h, (1.75 * s, 22.6, -5.9), (1.7, 1.8, 0.4), "eyeD"); R.box(h, (1.7 * s, 22.5, -6.1), (1.0, 1.3, 0.3), "iris"); R.curve(h, (2.9 * s, 25.2, -1.8), aim(0.7 * s, 0.8, 0), 3, 1.5, 1.6, 0.6, (0, 0, 16 * s), "horn"); R.soft(h, (4.7 * s, 21.6, -1.0), (1.4, 2.6, 2.2), "sk")
    [R.lock(h, (x, 25.4, -2.2 + zz), (0.3 * x, 0.9, 0.5 + 0.4 * zz), 3.0, 2.4, 0.9, "furL" if i % 2 else "fur", (-20, 0, 0), 2, 1.3) for i, (x, zz) in enumerate(((-1.4, 0), (0, -1.0), (1.4, 0), (-2.6, 1.8), (0, 2.0), (2.6, 1.8)))]; [R.lock(h, (3.6 * s, 19.6, -3.0), (0.3 * s, -1, -0.2), 3.0, 2.2, 1.0, "furL", n=2, t=1.3) for s in L_R]; return R
# ================================================================ 화산
@mob
def ember_newt():
    """Black as the crust it walks on, and as hot underneath."""
    R = lizard({"sk": ((66, 56, 58), "coal"), "skD": ((46, 42, 48), "coal"), "bel": ((206, 104, 52), "lava"), "em": ((226, 130, 60), "lit"), "iris": ((236, 170, 78), "lit"), "gum": ((226, 130, 60), "lit")}, wide=0.94); b, h = "body", "head"
    for s in L_R: [R.box(b, (2.9 * s, 6.3, -4.6 + 2.6 * i), (1.2, 0.5, 1.5), "em", (0, 16 * s, -20 * s)) for i in range(4)]; R.box(h, (2.1 * s, 7.0, -9.2), (0.9, 0.5, 1.6), "em", (0, 20 * s, 0)); [R.curve(h, (2.6 * s, 5.6 - 0.6 * i, -7.0), aim(s, 0.7 - 0.6 * i, 0.5), 2, 1.7, 0.8, 0.9, (0, 0, 14 * s), "em" if i % 2 else "skD") for i in range(3)]
    [R.lock(b, (0, 6.9, -4.6 + 2.5 * i), (0, 0.8, 1), 2.2, 1.0, 0.4, "em" if i % 2 else "skD", n=1) for i in range(5)]
    for i, w in enumerate((4.2, 3.7, 3.1, 2.5, 1.9)): R.soft("tail", (0.7 * math.sin(i * 1.1), 3.8 + 0.2 * i ** 1.3, 8.0 + 2.3 * i), (w * 0.72, w * 1.05, 2.8), "skD" if i % 2 else "sk", (-8, 12 * math.cos(i * 1.1), 0)); R.box("tail", (0.7 * math.sin(i * 1.1), 3.8 + 0.2 * i ** 1.3 + w * 0.55, 8.0 + 2.3 * i), (0.6, 0.9, 2.2), "em", (-8, 0, 0))
    return R
@mob
def ash_bat():
    """Sleeps in the chimney of the mountain; the wings are singed through."""
    R = Body({"fur": ((88, 78, 78), "pelt"), "furD": ((58, 52, 56), "pelt"), "furL": ((136, 122, 114), "pelt"), "skin": ((112, 74, 70), "flesh2"), "web": ((96, 60, 58), "leather"), "webD": ((72, 46, 48), "leather"), "em": ((228, 128, 62), "lit"), "iris": ((236, 168, 74), "lit"), "nose": ((150, 98, 90), "flesh2"), "mth": ((70, 34, 36), "flesh2")}); R.bone("body", "root", (0, 12, 0)); R.bone("head", "body", (0, 16, -1)); b, h = "body", "head"
    R.soft(b, (0, 12.6, 0), (5.2, 6.4, 4.8), "fur"); R.soft(b, (0, 14.6, -0.4), (5.8, 3.4, 5.0), "furL"); R.soft(b, (0, 12.2, -1.6), (3.4, 4.8, 2.4), "furL"); [R.lock(b, (x, 13.2, -2.6), (0.2 * x, -1, -0.3), 2.4, 1.4, 0.6, "furL", n=1) for x in (-1.2, 0, 1.2)]; R.lock(b, (0, 9.8, 1.2), (0, -1, 0.8), 3.4, 1.6, 0.6, "skin", n=2)
    R.soft(h, (0, 18.2, -1.6), (5.6, 5.0, 5.0), "fur"); R.soft(h, (0, 17.2, -4.0), (3.2, 2.4, 2.0), "furL"); R.box(h, (0, 17.9, -5.1), (1.6, 1.3, 0.8), "nose"); R.box(h, (0, 18.9, -4.9), (0.9, 1.2, 0.6), "nose", (-16, 0, 0)); R.box(h, (0, 16.4, -4.7), (2.2, 0.6, 0.8), "mth"); [(R.box(h, (0.7 * s, 16.2, -5.1), (0.45, 1.0, 0.4), "tooth"), eyeball(R, h, (2.3 * s, 18.9, -3.6), 1.6, lid="furD", out=s)) for s in L_R]
    for sd, s in (("l", 1), ("r", -1)):
        R.box(h, (2.5 * s, 22.2, -1.0), (2.8, 4.8, 0.9), "fur", (-6, -14 * s, -16 * s)); R.box(h, (2.5 * s, 21.9, -1.5), (1.6, 3.4, 0.4), "nose", (-6, -14 * s, -16 * s)); R.box(h, (3.3 * s, 24.7, -0.9), (1.5, 1.6, 0.7), "furD", (-6, -14 * s, -16 * s))
        w = R.bone(f"wing_{sd}", b, (2.5 * s, 15, 0)); E = A(8.4 * s, 18.6, 0.4); P = A(2.5 * s, 15, 0); R.spar(w, tuple(P), aim(*(E - P)), 7.0, 1.3, "fur"); [R.spar(w, tuple(E), aim(*d), L, 0.7, "skin") for d, L in (((s, 0.25, 0.1), 10.0), ((0.9 * s, -0.55, 0.25), 9.4), ((0.35 * s, -1, 0.35), 8.4))]; R.lock(w, tuple(E), (0.1 * s, 1, -0.3), 1.9, 0.7, 0.3, "claw", n=1)
        for x, y, ww, hh, a, k in ((5.0, 13.6, 5.6, 6.4, 8, "web"), (9.6, 14.0, 4.6, 7.8, 2, "webD"), (13.4, 15.6, 4.4, 6.6, -12, "web"), (16.6, 18.0, 3.0, 4.4, -26, "webD")): R.box(w, (x * s, y, 1.4), (ww, hh, 0.35), k, (-10, 0, -a * s), grad=(0, 1.1))
        [R.box(w, (x * s, y, 1.2), (1.1, 1.0, 0.6), "em", (0, 0, 30)) for x, y in ((6.6, 10.9), (11.2, 10.9), (15.4, 13.4))]
        l = R.bone(f"leg_{sd}", b, (1.2 * s, 10, 0)); R.soft(l, (1.3 * s, 8.8, 0), (1.3, 3.0, 1.4), "furD"); [R.lock(l, (1.3 * s + 0.5 * (i - 1), 7.4, 0), (0.3 * (i - 1), -1, -0.4), 1.6, 0.5, 0.25, "claw", n=1) for i in range(3)]
    return R
@mob
def ash_monk():
    """He counted ashes instead of prayers, and lost count."""
    sk = (134, 118, 110); R = Man({"skin": (sk, "flesh2"), "skinD": ((96, 84, 82), "flesh2"), "robe": ((112, 84, 66), "linen"), "robeD": ((74, 60, 58), "linen"), "ash": ((150, 142, 136), "linen"), "bead": ((70, 48, 42), "wood"), "em": ((230, 124, 58), "lit"), "iris": ((232, 148, 64), "lit")}, hip=12.2, hx=2.1, sh=22.6, sx=5.8, arm=(5.8, 5.2), neck=23.6, nz=-1.0); b, h = "body", "head"
    R.legs("robeD", "ash", 3.7, "skin", fw=3.4, toe=1.5, fh=1.5, bare=True, cuff="cord"); R.torso("robe", (9.8, 5.8), (8.2, 5.4), "cord", None); R.soft(b, (-2.6, 20.6, -1.6), (4.4, 5.0, 3.6), "skin"); R.box(b, (1.6, 18.0, -3.3), (3.0, 12.4, 0.8), "ash", (0, 0, 32)); R.box(b, (1.6, 18.0, 3.1), (3.0, 12.4, 0.8), "ash", (0, 0, -32)); R.soft(b, (4.2, 22.4, -0.2), (5.0, 2.4, 6.6), "ash", (0, 0, -14)); skirt(R, "robe", 12.8, 8.6, wd=(8.4, 5.4), t=0.9, spread=8); skirt(R, "robeD", 12.8, 5.4, wd=(9.0, 6.0), t=0.7, spread=15, gaps=(0, 2))
    R.arms("skin", "ash", "skin", 3.3, hw=3.4); [R.box(f"arm_{q}_jt", (5.8 * s, 12.4, -2.0), (1.0, 1.4, 0.4), "em", (0, 0, 20 * s)) for q, s in (("l", 1), ("r", -1))]
    for i in range(13): a = math.pi * (0.06 + 0.88 * i / 12); R.box(b, (4.2 * math.cos(a), 22.0 - 5.6 * math.sin(a), -2.6 - 1.2 * math.sin(a)), (1.5, 1.5, 1.5), "bead" if i != 6 else "em", (0, 0, 20 * i))
    c, F = R.skull(face(sk, (232, 148, 64), (70, 58, 54), eye=0.46, mouth=0.78, glow=True, old=True), brow="skinD", size=(6.8, 7.4, 6.8), jaw="skin"); y, z = c[1], c[2]; [R.box(h, (x, y + 3.2, F - 0.05), (0.7, 0.7, 0.3), "em") for x in (-1.3, 0, 1.3)]; [R.box(h, (x, y + 2.2, F - 0.05), (0.5, 0.5, 0.3), "em") for x in (-0.65, 0.65)]; [R.lock(h, (x, y - 2.9, F + 0.1), (0.1 * x, -1, -0.15), L, 1.6, 0.7, "ash", n=2, t=0.8) for x, L in ((-1.5, 4.0), (0, 5.4), (1.5, 4.0))]; [R.box(b, p, (1.2, 0.35, 2.6), "em", (0, 30, 12)) for p in ((-3.0, 23.3, -0.6),)]
    return R
# ================================================================ 난파선
@mob
def pirate_deckhand():
    """His first voyage. They gave him the mop, and he means to board someone with it."""
    R = rogue({"shirt": ((196, 184, 160), "linen"), "strp": ((92, 106, 130), "linen"), "trs": ((96, 88, 82), "linen"), "red": ((156, 62, 52), "linen"), "redD": ((112, 44, 42), "linen"), "hair": ((132, 84, 50), "hair"), "mop": ((188, 180, 160), "hair"), "mopD": ((140, 140, 130), "hair"), "water": ((96, 142, 158), "ice")}, skin=(188, 142, 108)); b, h = "body", "head"
    R.legs("trs", "skin", 3.7, "skin", fw=3.2, toe=1.5, fh=1.4, bare=False, cuff="trs"); R.torso("shirt", (8.8, 5.2), (7.6, 4.8), "red", None); [R.soft(b, (0, 14.8 + 2.6 * i, -0.1), (8.0 + 0.45 * i, 1.0, 5.1 + 0.2 * i), "strp") for i in range(4)]; R.arms("shirt", "skin", "skin", 3.0); [[R.soft(f"arm_{q}", (5.9 * s, 18.4 + 2.2 * i, -0.3), (3.3, 0.9, 3.4), "strp") for i in range(2)] for q, s in (("l", 1), ("r", -1))]; R.box(b, (3.2, 10.6, -2.9), (1.8, 4.4, 0.6), "red", (-4, 0, 8), grad=(0, 1.1)); R.lock(b, (0, 22.0, -2.4), (0.2, -1, -0.4), 3.2, 2.2, 1.4, "red", n=2, t=0.8); R.soft(b, (0, 22.6, -0.4), (6.4, 1.6, 5.4), "red")
    c, F = R.skull(face((188, 142, 108), (70, 96, 120), (112, 70, 42), eye=0.48, mouth=0.78, size=2), size=(7.0, 7.0, 6.8), nose=(1.4, 1.3, 1.0)); y, z = c[1], c[2]; R.soft(h, (0, y + 3.0, z), (7.8, 2.6, 7.6), "red", (-7, 0, 0)); R.soft(h, (0, y + 4.4, z + 0.3), (6.0, 1.2, 6.0), "red"); R.box(h, (0, y + 2.0, z), (7.9, 0.9, 7.7), "redD", (-7, 0, 0)); [R.lock(h, (0.9 * s, y + 1.6, z + 3.8), (0.5 * s, -1, 0.6), 3.8, 1.9, 1.3, "red", n=2, t=0.5) for s in L_R]; [R.lock(h, (x, y + 1.9, F), (0.1 * x, -1, -0.25), 1.9, 1.5, 0.7, "hair", n=1, t=0.7) for x in (-2.2, 2.0)]; R.soft(h, (0, y - 0.1, z + 3.0), (7.3, 3.4, 1.4), "hair"); [R.box(h, (x, y - 0.5, F - 0.02), (0.45, 0.45, 0.2), "redD") for x in (-2.3, -1.7, 1.7, 2.3)]
    x, yy, zz = R.hand(-1); w = "weapon"; R.spar(w, (x, yy, zz + 6.0), aim(0, 0.02, -1), 17.0, 1.1, "wood"); q = zz - 11.4; R.soft(w, (x, yy + 0.3, q), (3.0, 2.0, 1.8), "strapD"); [R.lock(w, (x + a * 0.7, yy + d * 0.6, q - 0.6), (0.55 * a, 0.5 * d - 0.35, -1), 4.0 + 0.5 * ((i * 7) % 3), 1.6, 1.0, "mop" if i % 2 else "mopD", (-14, 0, 0), 2, 1.1) for i, (a, d) in enumerate(((-1.5, 0), (-0.7, 1), (0.2, 1.2), (1, 0.8), (1.6, 0), (0.8, -0.8), (-0.3, -1), (-1.1, -0.7)))]
    x, yy, zz = R.hand(1); k = R.bone("bucket", "arm_l_jt", (x, yy, zz)); round_(R, k, (x, yy - 5.2, zz), 2.5, 4.6, "wood", "y"); [round_(R, k, (x, yy - 5.2 + d, zz), 2.7, 0.7, "iron", "y") for d in (-1.3, 1.5)]; round_(R, k, (x, yy - 2.9, zz), 2.0, 0.4, "water", "y"); [R.spar(k, (x + 2.5 * s, yy - 3.0, zz), aim(-0.85 * s, 1, 0), 3.8, 0.45, "iron") for s in L_R]; return R
@mob
def coral_crab():
    """Carries a reef about, and is vain of it."""
    R = spider({"sh": ((186, 96, 78), "chitin"), "shD": ((138, 62, 60), "chitin"), "bel": ((214, 178, 140), "chitin"), "leg": ((172, 86, 72), "chitin"), "legD": ((128, 58, 58), "chitin"), "band": ((212, 150, 116), "chitin"), "c1": ((206, 120, 112), "bone"), "c2": ((214, 172, 92), "bone"), "c3": ((122, 156, 160), "bone"), "weed": ((92, 120, 86), "turf"), "iris": ((44, 40, 52), "flesh2"), "wh": ((214, 206, 190), "flesh2")}, ab=(0.4, 0.4, 0.4), th=(0.4, 0.4, 0.4), rise=7.2, reach=11.0, w=(1.9, 1.0), y=5.0, eyes=0, hair=False, fang=0.4)
    for bn in ("body", "head"): R.bones[bn]["cubes"].clear()
    b, h = "body", "head"; R.soft(b, (0, 6.0, 0.4), (13.0, 4.2, 9.4), "sh"); R.soft(b, (0, 7.9, 0.6), (10.0, 1.9, 7.4), "sh"); R.soft(b, (0, 3.8, 0.2), (10.6, 1.8, 7.8), "bel"); [R.lock(b, (6.0 * s, 6.3, -3.0 + 2.2 * i), (s, 0.15, -0.3 + 0.3 * i), 1.8, 1.4, 0.5, "shD", n=1) for s in L_R for i in range(4)]; R.soft(h, (0, 5.9, -4.8), (6.8, 3.2, 1.8), "sh"); R.box(h, (0, 4.5, -5.7), (3.0, 1.6, 0.8), "bel"); [R.box(h, (0.8 * s, 4.1, -6.0), (0.9, 1.7, 0.5), "shD", (0, 0, 10 * s)) for s in L_R]
    for s in L_R: R.box(h, (1.7 * s, 8.2, -4.9), (0.9, 2.6, 0.9), "sh", (-8, 0, -6 * s)); R.soft(h, (1.9 * s, 10.0, -5.1), (1.9, 1.9, 1.9), "wh"); R.box(h, (1.9 * s, 10.0, -6.1), (1.0, 1.2, 0.4), "iris")
    for k, (x, z, kind, n, L) in enumerate(((-3.4, 1.6, "c1", 3, 2.6), (2.6, 2.8, "c2", 3, 2.1), (0.2, 0.2, "c3", 2, 1.7))):
        R.curve(b, (x, 8.4, z), aim(0.06 * x, 1, 0.1), n, L, 1.8, 1.1, (0, 0, 4), kind); [R.curve(b, (x, 8.9 + L * 0.9 * i, z), aim(d[0], 0.9, d[1]), 2, L * 0.72, 1.2, 0.8, (0, 0, -16 * d[0]), kind) for i, d in enumerate(((1, 0.3), (-1, -0.2), (0.3, -0.9))[:n])]
    R.soft(b, (-0.8, 8.9, 3.4), (3.0, 1.0, 2.2), "weed")
    for sd, s in (("l", 1), ("r", -1)):
        g = 1.0 if s > 0 else 0.72; c = R.bone(f"claw_{sd}", b, (5 * s, 6, -4)); R.spar(c, (5.0 * s, 5.6, -3.6), aim(0.9 * s, 0.1, -0.7), 3.6, 1.9, "leg"); p = (7.6 * s, 6.2, -7.4); R.soft(c, p, (3.9 * g, 4.4 * g, 4.6 * g), "sh", (0, 14 * s, 0)); R.curve(c, (p[0] - 0.2 * s, p[1] + 1.2 * g, p[2] - 1.9 * g), aim(-0.10 * s, 0.25, -1), 3, 1.7 * g, 2.0 * g, 0.7, (17, 0, 0), "shD"); R.curve(c, (p[0] - 0.2 * s, p[1] - 1.1 * g, p[2] - 1.9 * g), aim(-0.10 * s, -0.2, -1), 2, 1.9 * g, 1.5 * g, 0.6, (-16, 0, 0), "bel")
    return R
@mob
def pirate_gunner():
    """Two pistols' worth of powder in the one he kept."""
    R = rogue({"coat": ((74, 62, 84), "linen"), "coatD": ((52, 44, 62), "linen"), "shirt": ((192, 180, 156), "linen"), "trs": ((92, 80, 70), "linen"), "hair": ((52, 42, 40), "hair"), "hat": ((58, 48, 46), "leather"), "trim": ((178, 138, 74), "trim"), "patch": ((34, 30, 34), "leather"), "fl": ((176, 72, 58), "quill"), "fuse": ((238, 160, 78), "lit")}, skin=(172, 124, 94)); b, h = "body", "head"
    R.legs("trs", "boot", 3.8, "boot", cuff="strap"); R.torso("shirt", (9.2, 5.4), (8.0, 5.2), "strap", "brass"); [R.box(b, (3.5 * s, 17.8, -2.8), (2.9, 10.4, 1.0), "coat", (0, 0, 3 * s)) for s in L_R]; R.soft(b, (0, 18.0, 1.6), (9.6, 10.2, 3.4), "coat"); [R.box(b, (2.3 * s, 15.0 + 2.5 * i, -3.5), (0.8, 0.8, 0.4), "trim") for s in L_R for i in range(3)]; skirt(R, "coat", 12.8, 8.6, wd=(9.2, 5.8), t=0.9, spread=10, gaps=(0, 1)); [R.box(b, (2.5 * s, 22.6, -2.0), (3.4, 2.2, 1.6), "coatD", (0, 0, -18 * s)) for s in L_R]; R.soft(b, (0, 22.0, -2.9), (2.6, 3.0, 1.2), "shirt"); R.arms("coat", "coat", "skin", 3.3, cuff="trim"); straps(R, "strapD", 1.7, -3.5, 38); [R.soft(b, (-2.6 + 1.7 * i, 20.4 - 2.1 * i, -4.1), (1.2, 2.2, 1.2), "wood", (0, 0, 38)) for i in range(4)]
    c, F = R.skull(face((172, 124, 94), (70, 54, 40), (44, 34, 32), stubble=(70, 56, 52), mouth=0.76, scar=True), jaw="skin", brow="hair"); y, z = c[1], c[2]; R.box(h, (1.65 * s_ if (s_ := 1) else 0, y + 0.4, F - 0.25), (2.1, 1.9, 0.6), "patch"); R.box(h, (0, y + 1.5, F - 0.1), (7.2, 0.5, 0.4), "patch", (0, 0, -9)); [R.lock(h, (x, y - 2.7, F - 0.2), (0.15 * x, -1, -0.3), 3.0, 1.5, 0.7, "hair", n=2, t=0.9) for x in (-1.6, 0, 1.6)]
    R.soft(h, (0, y + 3.3, z), (8.0, 1.6, 7.8), "hat", (-4, 0, 0)); R.soft(h, (0, y + 4.9, z + 0.4), (6.4, 2.6, 6.2), "hat", (-4, 0, 0)); [R.box(h, (2.9 * s, y + 4.8, z - 2.9), (7.2, 3.2, 0.9), "hat", (-12, -38 * s, 9 * s)) for s in L_R]; R.box(h, (0, y + 5.0, z + 4.3), (8.6, 3.4, 0.9), "hat", (14, 0, 0)); [R.box(h, (2.9 * s, y + 6.4, z - 3.0), (7.3, 0.7, 1.1), "trim", (-12, -38 * s, 9 * s)) for s in L_R]; R.curve(h, (-3.2, y + 5.4, z + 0.8), aim(-0.5, 0.9, 0.7), 4, 2.0, 1.4, 1.9, (26, 0, 0), "fl", 0.6, 0.6); R.soft(h, (0, y - 0.4, z + 3.2), (7.0, 5.0, 1.8), "hair"); R.lock(h, (0, y - 2.4, z + 3.8), (0, -1, 0.5), 4.6, 2.2, 1.0, "hair", n=2, t=1.4); R.box(h, (0, y - 3.0, z + 4.4), (2.4, 0.9, 1.9), "trim"); R.box(h, (3.9, y - 2.2, z + 0.4), (0.5, 1.3, 1.1), "brass")
    x, yy, zz = R.hand(-1); w = "weapon"; R.soft(w, (x, yy - 0.3, zz + 0.9), (1.6, 3.0, 1.9), "wood", (24, 0, 0)); R.soft(w, (x, yy + 1.0, zz - 3.0), (1.9, 1.9, 7.6), "wood"); R.soft(w, (x, yy + 1.8, zz - 5.8), (1.7, 1.7, 9.0), "iron"); R.soft(w, (x, yy + 1.8, zz - 10.4), (2.6, 2.6, 1.8), "brass"); R.soft(w, (x, yy + 1.8, zz - 11.4), (3.2, 3.2, 0.9), "brass"); R.box(w, (x, yy + 1.8, zz - 11.9), (1.6, 1.6, 0.3), "patch"); R.box(w, (x, yy + 3.1, zz - 0.8), (0.7, 1.6, 1.3), "brass", (-24, 0, 0)); R.box(w, (x, yy + 4.0, zz - 0.3), (0.7, 0.7, 0.7), "fuse"); return R
