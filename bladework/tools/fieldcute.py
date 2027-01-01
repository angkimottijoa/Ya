"""One small thing on every plain mob that makes you like it a little (귀여운 포인트): a chick asleep on a turtle, a plaster on a brigand's brow, somebody's biscuit.

It is put on after the model is made, on the model's own surface (`on` looks for it with a ray). TOUCH: mob -> [(thing, bone, from, towards, more)]: from and towards are in the bone's place, units of the game."""
import math
import numpy as np
import bosskit as K
from bosskit import A
from fieldkit import aim

PAL = {"Cpet": ((224, 214, 196), "flesh2"), "Cpink": ((206, 136, 138), "flesh2"), "Cyel": ((222, 178, 84), "flesh2"), "Cleaf": ((116, 148, 74), "turf"), "Cstem": ((92, 120, 62), "flesh2"), "Cchick": ((226, 190, 104), "plume"), "Cbeak": ((206, 124, 58), "flesh2"), "Cdot": ((34, 30, 34), "flesh2"),
       "Cplas": ((214, 182, 142), "linen"), "Cbell": ((196, 152, 72), "trim"), "Cred": ((168, 64, 56), "linen"), "Cblue": ((88, 116, 146), "linen"), "Cshell": ((166, 120, 84), "chitin"), "Cslug": ((196, 176, 140), "flesh2"), "Cbisc": ((188, 136, 82), "leather"), "Cchoc": ((84, 56, 44), "leather"), "Cmouse": ((142, 132, 126), "pelt"),
       "Cbug": ((178, 62, 50), "chitin"), "Cwing": ((176, 196, 206), "plume"), "Ccap": ((172, 74, 58), "flesh2"), "Cbone": ((212, 202, 178), "bone"), "Cfish": ((132, 156, 170), "scales"), "Cspark": ((240, 196, 110), "lit"), "Cstar": ((208, 130, 84), "bone"), "Ctung": ((196, 108, 108), "flesh2")}

def on(R, b, p, d):
    """Where a line from p along d first meets what hangs on bone b (as it stands)."""
    M = R.fk({})[b]; best = None; p, d = A(*p), A(*d) / np.linalg.norm(d)
    for c in R.bones[b]["cubes"]:
        m = np.linalg.inv(R.cube_mat(M, c)); f = K.TT.flip; q0 = (m @ np.append(f(p), 1))[:3]; v = (m @ np.append(f(p + d), 1))[:3] - q0
        lo, hi = f(A(*c["o"])), f(A(*c["o"]) + A(*c["s"])); lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
        with np.errstate(divide="ignore", invalid="ignore"): a, e = (lo - q0) / v, (hi - q0) / v
        t0, t1 = np.nanmax(np.minimum(a, e)), np.nanmin(np.maximum(a, e))
        if t0 <= t1 and t1 > 0 and (best is None or t0 < best): best = t0
    assert best is not None, (b, tuple(p), tuple(d)); return p + d * best

# ---- the things. p: the spot on the surface; s: size; r: turn about the upright
def chick(R, b, p, s=1.0, r=0, body="Cchick"):
    """Round, half asleep."""
    P = lambda x, y, z: (p[0] + x * s, p[1] + y * s, p[2] + z * s); q = (0, r, 0); B = lambda c, z, k: R.box(b, P(*c), tuple(v * s for v in z), k, q, tuple(p)); B((0, 1.2, 0.2), (2.8, 2.4, 3.0), body); B((0, 2.8, -0.5), (2.2, 2.0, 2.2), body); B((0, 2.5, -1.8), (0.8, 0.5, 0.7), "Cbeak"); B((0, 1.7, 1.9), (1.2, 0.7, 1.0), body)
    for x in (-1, 1): B((0.75 * x, 3.0, -1.62), (0.45, 0.45, 0.2), "Cdot"); B((1.5 * x, 1.4, 0.4), (0.4, 1.3, 1.9), body)
def flower(R, b, p, s=1.0, d=(0, 1, 0), pet="Cpet", stem=1.2):
    """Five petals and a stalk."""
    d = A(*d) / np.linalg.norm(d); top = A(*p) + d * stem * s; stem and R.spar(b, tuple(p), tuple(aim(*d)), stem * s, 0.45 * s, "Cstem"); u = np.cross(d, (0.3, 0.1, 1)); u /= np.linalg.norm(u); v = np.cross(d, u)
    for i in range(5): a = 2 * math.pi * i / 5; w = u * math.cos(a) + v * math.sin(a); R.spar(b, tuple(top + w * 0.3 * s), tuple(aim(*(w + d * 0.25))), 1.4 * s, 1.1 * s, pet, 0.45 * s)
    R.box(b, tuple(top + d * 0.25 * s), (0.9 * s,) * 3, "Cyel")
def sprout(R, b, p, s=1.0, r=0):
    """Two first leaves."""
    R.spar(b, tuple(p), aim(0, 1, 0), 2.0 * s, 0.5 * s, "Cstem"); t = A(*p) + A(0, 1.9 * s, 0); c, q = math.cos(math.radians(r)), math.sin(math.radians(r)); [R.spar(b, tuple(t), aim(k * c, 0.55, k * q), 2.2 * s, 1.5 * s, "Cleaf", 0.4 * s) for k in (1, -1)]
def plaster(R, b, p, s=1.0, n="z", tilt=35):
    """Two strips crossed over a knock."""
    size = {"z": (3.0, 0.9, 0.25), "x": (0.25, 0.9, 3.0), "y": (3.0, 0.25, 0.9)}[n]; ax = {"z": 2, "x": 0, "y": 1}[n]
    for k in (1, -1): r = [0, 0, 0]; r[ax] = tilt * k + 8; R.box(b, tuple(p), tuple(v * s for v in size), "Cplas", tuple(r))
def snail(R, b, p, s=1.0, r=0):
    q = (0, r, 0); B = lambda c, z, k, t=None: R.box(b, (p[0] + c[0] * s, p[1] + c[1] * s, p[2] + c[2] * s), tuple(v * s for v in z), k, t or q, tuple(p)); B((0, 0.3, 0), (1.1, 0.7, 3.6), "Cslug"); B((0, 1.0, -1.7), (1.0, 1.1, 0.9), "Cslug"); [B((0.35 * x, 1.9, -1.9), (0.25, 0.9, 0.25), "Cdot") for x in (1, -1)]; B((0, 1.6, 0.5), (1.3, 2.2, 2.2), "Cshell"); B((0, 1.6, 0.5), (1.6, 1.1, 1.1), "Cslug")
def bell(R, b, p, s=1.0, cord="Cred"):
    R.box(b, (p[0], p[1], p[2]), (1.9 * s, 0.7 * s, 0.8 * s), cord); R.soft(b, (p[0], p[1] - 1.1 * s, p[2] - 0.2 * s), (1.7 * s, 1.6 * s, 1.7 * s), "Cbell"); R.box(b, (p[0], p[1] - 1.6 * s, p[2] - 0.95 * s), (0.9 * s, 0.35 * s, 0.25 * s), "Cdot")
def bow(R, b, p, s=1.0, k="Cred", r=(0, 0, 0)):
    """A ribbon tied in a bow."""
    q = tuple(p); B = lambda c, z, t: R.box(b, (p[0] + c[0] * s, p[1] + c[1] * s, p[2] + c[2] * s), tuple(v * s for v in z), k, (r[0], r[1], r[2] + t), q)
    B((0, 0, 0), (1.0, 1.0, 1.0), 0)
    for x in (1, -1): B((1.5 * x, 0.25, 0.1), (2.2, 1.9, 0.6), 14 * x); B((0.7 * x, -1.5, 0.2), (0.8, 2.2, 0.35), 18 * x)
def biscuit(R, b, p, s=1.0, n="z", r=12):
    """Round, with a bite gone."""
    t = {"z": (0, 0, r), "x": (0, 90, r), "y": (90, 0, r)}[n]; q = tuple(p); B = lambda c, z, k: R.box(b, (p[0] + c[0] * s, p[1] + c[1] * s, p[2] + c[2] * s), tuple(v * s for v in z), k, t, q); B((0, 0, 0), (2.4, 3.2, 0.6), "Cbisc"); B((-0.3, 0, 0), (3.0, 2.2, 0.6), "Cbisc"); [B((x, y, -0.1), (0.5, 0.5, 0.7), "Cchoc") for x, y in ((-0.7, 0.7), (0.5, 0.2), (-0.5, -0.8), (0.4, -1.0))]
def mouse(R, b, p, s=1.0, r=0):
    """It looks out of wherever it lives."""
    q = (0, r, 0); B = lambda c, z, k: R.box(b, (p[0] + c[0] * s, p[1] + c[1] * s, p[2] + c[2] * s), tuple(v * s for v in z), k, q, tuple(p)); B((0, 0.9, 0), (2.0, 2.0, 2.2), "Cmouse"); B((0, 0.6, -1.3), (1.1, 1.0, 1.0), "Cmouse"); B((0, 0.8, -1.9), (0.5, 0.4, 0.3), "Cpink")
    for x in (1, -1): B((0.95 * x, 2.1, 0.2), (1.2, 1.3, 0.35), "Cmouse"); B((0.95 * x, 2.1, 0.0), (0.7, 0.8, 0.15), "Cpink"); B((0.55 * x, 1.3, -1.15), (0.35, 0.4, 0.2), "Cdot")
def ladybird(R, b, p, s=1.0, r=0):
    q = (0, r, 0); B = lambda c, z, k: R.box(b, (p[0] + c[0] * s, p[1] + c[1] * s, p[2] + c[2] * s), tuple(v * s for v in z), k, q, tuple(p)); B((0, 0.6, 0.2), (1.9, 1.2, 2.1), "Cbug"); B((0, 0.5, -1.1), (1.2, 0.8, 0.7), "Cdot"); [B((0.5 * x, 1.25, 0.2 + 0.5 * x), (0.5, 0.15, 0.5), "Cdot") for x in (1, -1)]
def butterfly(R, b, p, s=1.0, k="Cwing", r=0):
    q = (0, r, 0); R.box(b, (p[0], p[1] + 0.5 * s, p[2]), (0.4 * s, 0.5 * s, 2.0 * s), "Cdot", q)
    for x in (1, -1): R.box(b, (p[0] + 1.0 * x * s, p[1] + 1.4 * s, p[2] - 0.4 * s), (2.0 * s, 0.2 * s, 1.7 * s), k, (0, r, 48 * x)); R.box(b, (p[0] + 0.8 * x * s, p[1] + 1.1 * s, p[2] + 0.9 * s), (1.4 * s, 0.2 * s, 1.1 * s), k, (0, r, 48 * x))
def shroom(R, b, p, s=1.0):
    """Two of them, one not yet open."""
    for x, h, w in ((0, 1.8, 2.2), (1.3, 1.0, 1.3)): R.box(b, (p[0] + x * s, p[1] + h * 0.4 * s, p[2] + x * 0.3 * s), (0.7 * s, h * s, 0.7 * s), "Cpet"); R.soft(b, (p[0] + x * s, p[1] + (h * 0.9 + 0.3) * s, p[2] + x * 0.3 * s), (w * s, 0.9 * s, w * s), "Ccap"); R.box(b, (p[0] + x * s + 0.3 * s, p[1] + (h * 0.9 + 0.8) * s, p[2] + x * 0.3 * s), (0.5 * s, 0.2 * s, 0.5 * s), "Cpet")
def fish(R, b, p, s=1.0, r=0):
    """Held crosswise; it has not given up."""
    q = (0, r, 8); B = lambda c, z, k: R.box(b, (p[0] + c[0] * s, p[1] + c[1] * s, p[2] + c[2] * s), tuple(v * s for v in z), k, q, tuple(p)); B((0, 0, 0), (4.4, 1.7, 1.0), "Cfish"); B((-2.5, 0, 0), (1.2, 1.1, 0.9), "Cfish"); B((3.0, 0.2, 0), (1.3, 2.3, 0.5), "Cfish"); B((-2.3, 0.3, -0.5), (0.4, 0.4, 0.2), "Cdot")
def bonebit(R, b, p, s=1.0, r=0):
    """A bone, and no intention of sharing it."""
    q = (0, r, -6); B = lambda c, z: R.box(b, (p[0] + c[0] * s, p[1] + c[1] * s, p[2] + c[2] * s), tuple(v * s for v in z), "Cbone", q, tuple(p)); B((0, 0, 0), (4.6, 0.9, 0.9)); [B((2.5 * x, 0.5 * y, 0), (1.1, 1.0, 1.1)) for x in (1, -1) for y in (1, -1)]
def starfish(R, b, p, s=1.0, n=(0, 1, 0)):
    d = A(*n) / np.linalg.norm(n); u = np.cross(d, (0.2, 0.3, 1)); u /= np.linalg.norm(u); v = np.cross(d, u); [R.spar(b, tuple(A(*p) + d * 0.3 * s), tuple(aim(*(u * math.cos(a) + v * math.sin(a)))), 1.8 * s, 0.9 * s, "Cstar", 0.6 * s) for a in [2 * math.pi * i / 5 for i in range(5)]]
def tongue(R, b, p, s=1.0): R.box(b, (p[0], p[1] - 0.8 * s, p[2] - 0.15 * s), (1.5 * s, 1.9 * s, 0.5 * s), "Ctung", (-12, 0, 0)); R.box(b, (p[0], p[1] - 0.7 * s, p[2] - 0.45 * s), (0.25 * s, 1.5 * s, 0.1 * s), "Cpink", (-12, 0, 0))
def blush(R, b, p, s=1.0, n=None): R.box(b, tuple(p), (1.6 * s, 0.8 * s, 0.2), "Cpink")
def scarf(R, b, p, s=1.0, k="Cred", w=8.0, d=7.0):
    """Somebody knitted it."""
    R.soft(b, tuple(p), (w * s, 1.9 * s, d * s), k); R.lock(b, (p[0] + w * 0.28 * s, p[1] - 0.4 * s, p[2] - d * 0.5 * s), (0.1, -1, -0.2), 4.4 * s, 2.0 * s, 1.8 * s, k, n=2, t=0.6 * s)

def spot(R, b, side, u=0.0, v=0.0, sink=0.0):
    """A place on the bone's own boxes. side: top front back left right; u, v: how far from the middle, -1..1 (top: x, z; front: x, y; left: z, y)."""
    cs = R.bones[b]["cubes"]; lo = np.min([c["o"] for c in cs], 0); hi = np.max([A(*c["o"]) + A(*c["s"]) for c in cs], 0); m, e = (lo + hi) / 2, (hi - lo) / 2; m[1] -= R.dy; d = {"top": A(0, -1, 0), "front": A(0, 0, 1), "back": A(0, 0, -1), "left": A(-1, 0, 0), "right": A(1, 0, 0)}[side]
    for k in range(9):
        f = 0.8 ** k; q = {"top": A(u, 0, v), "front": A(u, v, 0), "back": A(u, v, 0), "left": A(0, v, u), "right": A(0, v, u)}[side] * e * f + m - d * 60
        try: return tuple(on(R, b, q, d) + d * sink)
        except AssertionError: pass
    raise ValueError((b, side, u, v))

# mob: (thing, bone, (side, u, v[, sink]), more)
TOUCH = {
    "green_slime": (sprout, "body", ("top", 0.1, 0), dict(s=1.5, r=20)), "horn_rabbit": (flower, "head", ("top", 0.45, 0.1), dict(s=1.0, d=(0.6, 1, 0))), "honey_bee": (flower, "head", ("top", -0.3, 0.2), dict(s=0.9, d=(-0.5, 1, 0), pet="Cpink")), "shroom": (chick, "head", ("top", 0.0, -0.1, 0.2), dict(s=1.3, r=20)),
    "spore_beetle": (snail, "body", ("top", -0.2, 0.3), dict(s=1.1, r=-30)), "shroom_goblin": (snail, "head", ("top", -0.2, 0.1), dict(s=1.0, r=60)), "river_crab": (flower, "body", ("top", 0.5, 0.1), dict(s=1.2, d=(0.4, 1, 0))), "moss_turtle": (chick, "body", ("top", 0.0, 0.1, 0.2), dict(s=1.2, r=15)),
    "brown_bear": (fish, "head", ("front", 0, -0.55, 0.4), dict(s=1.25)), "bandit": (plaster, "head", ("front", -0.45, -0.1), dict(s=0.8)), "bandit_archer": (chick, "head", ("top", 0.1, 0.1, 0.3), dict(s=0.95, r=-20)), "bandit_mage": (mouse, "arm_l", ("top", 0, 0, 0.1), dict(s=0.95, r=-15)),
    "rock_lizard": (butterfly, "head", ("top", 0, -0.55), dict(s=1.3, r=20)), "valley_eagle": (flower, "head", ("top", 0.3, 0.3), dict(s=0.9, d=(0.4, 1, 0.5))), "mine_zombie": (mouse, "head", ("top", -0.1, 0.1, 0.2), dict(s=1.0, r=10)), "rock_crab": (shroom, "body", ("top", -0.45, 0.1), dict(s=1.4)),
    "coal_golem": (chick, "arm_l", ("top", 0, 0, 0.2), dict(s=1.2, r=-10)), "goblin_grunt": (flower, "head", ("top", -0.35, 0.1, 0.3), dict(s=1.2, d=(-0.4, 1, 0), stem=1.8)), "goblin_bomber": (plaster, "head", ("front", -0.42, -0.25), dict(s=0.8)), "goblin_shaman": (butterfly, "head", ("top", 0, 0.45), dict(s=1.0, r=20)),
    "nest_spider": (flower, "body", ("top", 0.1, 0.55), dict(s=1.4, d=(0.2, 1, 0.2))), "venom_spider": (bow, "body", ("top", 0, 0.45, -0.4), dict(s=1.1)), "web_weaver": (bow, "head", ("top", 0.0, 0.3, -0.3), dict(s=0.8, k="Cblue")),
    "swamp_frog": (flower, "head", ("top", -0.05, 0.3), dict(s=1.5, pet="Cpink", stem=0.4)), "bog_zombie": (snail, "head", ("top", 0, 0, 0.1), dict(s=1.0, r=35)), "plague_mosquito": (bow, "body", ("top", 0, -0.3, -0.5), dict(s=1.1)), "orc_warrior": (flower, "head", ("left", -0.1, 0.35), dict(s=1.2, d=(1, 0.5, -0.3), stem=0.6)),
    "orc_shaman": (chick, "arm_l", ("top", 0, 0, 0.2), dict(s=1.1, r=-12)), "war_boar": (flower, "head", ("top", 0.35, 0.6), dict(s=1.2, d=(0.5, 1, 0))), "plague_rat": (biscuit, "jaw", ("front", 0, 0.2, -0.2), dict(s=0.9)), "scarecrow": (mouse, "body", ("front", -0.3, 0.45, 0.9), dict(s=1.0)),
    "village_ghost": (butterfly, "head", ("top", -0.25, 0.0), dict(s=1.2, r=-25)), "goblin_knight": (ladybird, "head", ("top", 0.3, -0.3), dict(s=1.0, r=30)), "goblin_engineer": (biscuit, "body", ("front", -0.45, -0.35, 0.1), dict(s=0.7)), "goblin_ogre": (chick, "head", ("top", -0.35, 0.1, 0.2), dict(s=1.2, r=20)),
    "dokkaebi_fire": (flower, "body", ("front", -0.13, -0.02, 0.2), dict(s=0.9, d=(-0.3, 0.8, -0.8), stem=0.4, pet="Cpink")), "maiden_ghost": (flower, "head", ("left", -0.3, 0.45), dict(s=1.3, d=(1, 0.5, -0.5), stem=0.3, pet="Cpink")), "lantern_golem": (chick, "head", ("top", 0, 0, 0.2), dict(s=1.1, r=20)), "gold_toad": (ladybird, "head", ("top", 0, -0.75), dict(s=1.1, r=15)),
    "lantern_spirit": (butterfly, "body", ("top", 0.15, 0), dict(s=1.3, r=30)), "drum_dokkaebi": (plaster, "body", ("front", 0.1, -0.25), dict(s=1.3)), "red_fox": (sprout, "head", ("top", 0, 0.1), dict(s=1.0, r=15)), "bamboo_viper": (butterfly, "head", ("top", 0, 0.0), dict(s=1.2, r=-15)),
    "bamboo_bear": (ladybird, "head", ("top", 0.1, -0.1), dict(s=1.2, r=-30)), "paper_ghost": (chick, "head", ("top", 0, 0, 0.2), dict(s=1.0, r=-15, body="Cpet")), "stone_fox": (chick, "head", ("top", 0, 0.25, 0.3), dict(s=1.1, r=10)), "fox_priestess": (bell, "body", ("front", 0.0, 0.55), dict(s=0.9)),
    "desert_kobold": (mouse, "head", ("top", -0.1, 0.1, 0.3), dict(s=1.0, r=12)), "sand_lizard": (flower, "head", ("top", 0.15, 0.5), dict(s=1.5, pet="Cpink", stem=0.4)), "caravan_raider": (bell, "body", ("front", -0.35, -0.3), dict(s=1.0)), "snow_wolf": (bonebit, "head", ("front", 0, -0.72, 1.2), dict(s=1.0)),
    "frost_sprite": (bow, "body", ("top", -0.12, 0, -0.5), dict(s=1.0)), "yeti_cub": (flower, "head", ("top", 0.5, 0.0, 0.5), dict(s=1.5, d=(0.4, 1, -0.2), stem=1.6)), "ember_newt": (snail, "body", ("top", 0, 0.3, 0.1), dict(s=1.1, r=15)), "ash_bat": (bow, "head", ("top", 0.05, -0.1, -0.5), dict(s=0.9)),
    "ash_monk": (chick, "head", ("top", 0, 0, 0.1), dict(s=1.15, r=-15)), "pirate_deckhand": (fish, "bucket", ("top", 0, 0, 0.2), dict(s=0.9, r=60)), "coral_crab": (starfish, "body", ("front", -0.5, 0.2, -0.2), dict(s=1.3, n=(0, 0.5, -1))), "pirate_gunner": (chick, "arm_l", ("top", 0, 0, 0.2), dict(s=1.25, r=-10, body="Cred")),
    # the other hundred and twenty (v6.67)
    "frost_spider": (bow, "body", ("top", 0, 0.4, -0.4), dict(s=1.1, k="Cblue")), "frost_wolf": (flower, "head", ("top", 0.35, 0.2), dict(s=1.2, d=(0.5, 1, 0))), "ice_shard_golem": (fish, "head", ("top", 0, 0.0, 0.2), dict(s=1.5, r=20)), "kappa": (ladybird, "head", ("top", 0.3, 0.4), dict(s=1.0, r=40)),
    "mist_jelly": (flower, "body", ("top", 0.05, 0), dict(s=1.4, stem=0.5)), "reed_heron": (bow, "body", ("front", 0, 0.3, 0.1), dict(s=1.0)), "armor_crab": (chick, "body", ("top", 0, 0.1, 0.2), dict(s=1.1, r=20)), "marsh_croc": (chick, "body", ("top", 0, 0.0, 0.3), dict(s=1.3, r=25)),
    "river_croc": (snail, "body", ("top", 0, 0.1, 0.1), dict(s=1.3, r=30)), "mud_golem": (sprout, "head", ("top", 0, 0), dict(s=1.9, r=20)), "night_owl": (bow, "body", ("front", 0, 0.5, 0.1), dict(s=0.9)), "elf_guard": (butterfly, "arm_r", ("top", 0, 0), dict(s=1.0, r=20)),
    "elf_archer": (chick, "head", ("top", 0, 0.1, 0.3), dict(s=0.95, r=-15)), "flower_spirit": (snail, "arm_r", ("top", 0, 0), dict(s=0.9, r=20)), "moon_stag": (butterfly, "body", ("top", 0, 0.2), dict(s=1.5, r=20)), "treant": (chick, "head", ("top", -0.35, -0.2, 0.3), dict(s=1.5, r=15)),
    "red_hyena": (bonebit, "jaw", ("front", 0, 0.1, 0.4), dict(s=1.1)), "river_raider": (plaster, "head", ("front", -0.35, 0.1), dict(s=0.7)), "raider_crossbow": (biscuit, "body", ("front", 0.4, -0.3, 0.1), dict(s=0.7)), "skeleton_soldier": (flower, "head", ("top", 0.2, 0.0, 0.2), dict(s=1.3, d=(0.3, 1, 0), stem=1.8)),
    "crypt_keeper": (mouse, "head", ("top", 0, 0.1, 0.2), dict(s=1.1, r=10)), "coffin_mimic": (flower, "body", ("top", 0.3, 0), dict(s=1.3, d=(0.3, 1, -0.2))), "crystal_spider": (bow, "head", ("top", 0, 0.2, -0.3), dict(s=0.9)), "crystal_golem": (butterfly, "arm_l", ("top", 0, 0), dict(s=1.6, r=20)),
    "plateau_ogre": (chick, "arm_l", ("top", 0, 0, 0.2), dict(s=1.5, r=-12)), "banshee": (butterfly, "head", ("top", 0, 0), dict(s=1.2, r=20)), "zealot": (mouse, "arm_l", ("top", 0, 0, 0.1), dict(s=0.95, r=-10)), "gargoyle": (chick, "head", ("top", 0, 0.1, 0.3), dict(s=1.2, r=15, body="Cmouse")),
    "cursed_armor": (snail, "arm_l", ("top", 0, 0), dict(s=1.0, r=-20)), "dark_knight": (flower, "body", ("front", 0.45, 0.55), dict(s=1.0, d=(0.3, 0.5, -1), stem=0.5)), "castle_guard": (chick, "arm_l", ("top", 0, 0, 0.2), dict(s=1.1, r=-12)), "castle_captain": (flower, "body", ("front", 0.5, 0.55), dict(s=1.0, d=(0.3, 0.5, -1), stem=0.5)),
    "scarab": (flower, "body", ("top", 0.2, 0.3), dict(s=1.2, d=(0.3, 1, 0.2))), "vulture": (flower, "head", ("top", 0.2, 0.0, 0.1), dict(s=1.0, d=(0.4, 1, 0))), "mummy": (butterfly, "head", ("top", -0.2, 0.2), dict(s=1.2, r=25)), "sand_scorpion": (flower, "tail", ("top", 0, 0), dict(s=1.5, pet="Cpink", stem=0.6)),
    "anubis_guard": (bell, "body", ("front", 0, 0.5), dict(s=0.9)), "sand_golem": (chick, "head", ("top", 0, 0, 0.2), dict(s=1.4, r=15)), "lava_slime": (sprout, "body", ("top", 0.1, 0.1), dict(s=1.9, r=20)), "fire_lizard": (biscuit, "jaw", ("front", 0, 0.1, 0.1), dict(s=0.9)),
    "fire_salamander": (flower, "head", ("top", 0.3, 0.1), dict(s=1.4, d=(0.3, 1, 0))), "magma_golem": (snail, "arm_l", ("top", 0, 0, 0.1), dict(s=1.5, r=-20)), "magma_knight": (snail, "arm_l", ("top", 0, 0, 0.1), dict(s=1.1, r=-20)), "ram_rider": (bell, "head", ("front", 0, -0.7, 2.0), dict(s=1.1)),
    "gale_harpy": (flower, "head", ("left", -0.2, 0.3), dict(s=1.2, d=(1, 0.5, -0.5), stem=0.3)), "ice_imp": (bow, "tail", ("top", 0, 0.5, -0.2), dict(s=1.0)), "ice_wisp": (ladybird, "body", ("front", 0.1, -0.05, 0), dict(s=1.0)), "frost_mage": (chick, "arm_l", ("top", 0, 0, 0.2), dict(s=1.0, r=-12, body="Cpet")),
    "polar_bear": (fish, "jaw", ("front", 0, 0.3, 0.5), dict(s=1.2)), "frost_knight": (mouse, "arm_r", ("top", 0, 0, 0.3), dict(s=1.1, r=15)), "yeti": (flower, "head", ("left", -0.4, 0.2, 0.4), dict(s=1.9, d=(1, 0.5, -0.6), stem=0.6)), "canyon_wyvern": (ladybird, "head", ("top", 0.0, 0.0), dict(s=1.3, r=30)),
    "jellyfish": (fish, "body", ("top", 0, 0, -0.9), dict(s=1.3, r=25)), "pirate_parrot": (biscuit, "body", ("front", 0, -0.1, 0), dict(s=0.9)), "deep_crab": (starfish, "body", ("top", -0.3, 0.3), dict(s=1.5)), "mountain_hunter": (mouse, "arm_l", ("top", 0, 0, 0.1), dict(s=1.0, r=-12)),
    "cliff_ram": (chick, "body", ("top", 0, 0.0, 0.3), dict(s=1.5, r=20)), "barnacle_golem": (starfish, "arm_l", ("front", 0, 0.3), dict(s=1.9, n=(0, 0.1, -1))), "drowned_diver": (fish, "head", ("top", 0.1, 0, 0.1), dict(s=1.0, r=20)), "skeleton_pirate": (chick, "arm_l", ("top", 0, 0, 0.2), dict(s=1.15, r=-12, body="Cred")),
    "poison_frog": (butterfly, "head", ("top", 0, 0.4), dict(s=1.3, r=20)), "relic_spirit": (flower, "body", ("top", 0.12, 0), dict(s=1.4, d=(0.3, 1, 0))), "ancient_snake": (butterfly, "head", ("top", 0, -0.5), dict(s=1.5, r=15)), "man_eater": (ladybird, "head", ("top", 0.2, 0), dict(s=1.5, r=30)),
    "jungle_panther": (butterfly, "tail", ("top", 0, 0.9), dict(s=1.3, r=20)), "stone_guardian": (chick, "arm_l", ("top", 0, 0, 0.2), dict(s=1.35, r=-12)), "skull_swarm": (flower, "body", ("front", -0.15, 0.2, 0.3), dict(s=1.4, d=(-0.3, 0.7, -0.7), stem=0.5)), "wailing_ghost": (flower, "head", ("top", 0.3, -0.3), dict(s=1.3, d=(0.4, 1, -0.3), stem=0.5)),
    "bone_spider": (bow, "head", ("top", 0, 0, -0.4), dict(s=1.0)), "skeleton_mage": (mouse, "arm_l", ("top", 0, 0, 0.1), dict(s=1.0, r=-12)), "bone_golem": (flower, "head", ("top", 0, 0), dict(s=1.9, pet="Cpink")), "death_knight": (butterfly, "head", ("top", 0, 0), dict(s=1.3, k="Cstar", r=20)),
    "imp": (biscuit, "body", ("front", -0.3, -0.3, 0.2), dict(s=0.85)), "demon_guard": (mouse, "arm_r", ("top", 0, 0, 0.3), dict(s=1.1, r=15)), "hell_priest": (chick, "head", ("top", 0, 0, 0.2), dict(s=1.0, r=15, body="Cdot")), "demon_bat": (bow, "body", ("front", 0, 0.35, 0.1), dict(s=1.0, k="Cblue")),
    "succ_gargoyle": (snail, "head", ("top", 0, 0.1, 0.2), dict(s=1.1, r=20)), "sky_serpent": (flower, "head", ("top", 0.2, 0.3), dict(s=1.4, pet="Cpink")), "storm_eagle": (bow, "body", ("front", 0, 0.1, 0.1), dict(s=1.0)), "giant_eagle": (fish, "leg_l", ("front", 0, -0.9, 0.2), dict(s=1.0)),
    "sky_knight": (butterfly, "arm_l", ("top", 0, 0), dict(s=1.2, r=20)), "storm_titanling": (chick, "body", ("top", 0.0, 0.1, 0.3), dict(s=1.6, r=15)), "drake": (flower, "head", ("top", 0.35, 0.0), dict(s=1.5, d=(0.4, 1, 0))), "green_wyvern": (snail, "head", ("top", 0, 0.1, 0.1), dict(s=1.1, r=20)),
    "hill_giant": (flower, "head", ("left", -0.3, 0.3), dict(s=1.5, d=(1, 0.4, -0.6), stem=0.4)), "giant_boar": (mouse, "body", ("top", -0.1, -0.5, 0.2), dict(s=1.3, r=15)), "bramble_beast": (snail, "body", ("top", 0.1, 0.0, 0.1), dict(s=1.6, r=25)),
    "kobold": (flower, "head", ("top", 0.0, 0), dict(s=1.4, d=(0.3, 1, -0.2))), "hourglass_spirit": (mouse, "body", ("top", 0.3, -0.5, 0.1), dict(s=1.2, r=10)), "clockwork_soldier": (ladybird, "arm_l", ("top", 0, 0), dict(s=1.1, r=-20)), "clock_golem": (chick, "body", ("front", -0.35, 0.95, 0.8), dict(s=1.3)),
    "star_owl": (scarf, "body", ("top", 0, -0.7, 2.2), dict(s=0.9, w=7.5, d=6.0)), "astral_knight": (mouse, "arm_l", ("top", 0, 0.4, 0.3), dict(s=1.1, r=-15)), "ancient_treant": (mouse, "head", ("top", -0.35, -0.3, 0.3), dict(s=1.9, r=15)), "elf_druid": (butterfly, "head", ("top", -0.35, 0.0), dict(s=1.1, r=20)),
    "shadow_panther": (bell, "head", ("front", 0, -0.75, 2.0), dict(s=1.0)), "void_spirit": (butterfly, "body", ("front", 0.3, 0.55), dict(s=1.3, k="Cstar")), "shadow_bat2": (flower, "head", ("top", 0, 0.1), dict(s=1.3, pet="Cpink")), "void_spider": (bow, "head", ("top", 0, 0, -0.3), dict(s=0.9, k="Cblue")),
    "abyss_knight": (flower, "body", ("front", 0.5, 0.5), dict(s=1.0, d=(0.3, 0.5, -1), stem=0.5)), "shadow_golem": (chick, "head", ("top", 0, 0, 0.3), dict(s=1.4, r=15, body="Cpet")), "void_titan": (ladybird, "head", ("front", -0.45, 0.25), dict(s=1.5)), "light_spirit": (chick, "body", ("top", 0, 0, 0.2), dict(s=0.9, r=12)),
    "sky_guardian_wisp": (butterfly, "body", ("top", 0.05, 0), dict(s=1.3, r=20)), "holy_unicorn": (flower, "head", ("top", 0.3, 0.1), dict(s=1.3, d=(0.5, 1, 0), pet="Cpink")), "seraph_guard": (butterfly, "arm_l", ("top", 0, 0), dict(s=1.3, r=-12)), "gold_dragonkin": (ladybird, "head", ("front", 0, -0.1), dict(s=1.1)),
    "scale_golem": (snail, "head", ("top", 0, 0, 0.1), dict(s=1.6, r=25)), "chaos_blob": (bow, "body", ("top", 0.05, 0, -0.4), dict(s=1.5)), "doom_wraith": (flower, "body", ("front", 0.4, 0.6), dict(s=1.1, d=(0.3, 0.6, -1), stem=0.5)), "end_drakeling": (ladybird, "head", ("top", 0, -0.3), dict(s=1.3, r=20)),
    "chaos_lord_spawn": (biscuit, "arm_l_jt", ("front", 0, -0.7, 0.1), dict(s=1.1)), "doom_knight": (chick, "arm_r", ("top", -0.2, 0.0, 0.4), dict(s=1.5, r=12)),
}
def touch(key, R):
    t = TOUCH.get(key)
    if t: [R.pal.setdefault(k, v) for k, v in PAL.items()]; f, b, w, kw = t; p = spot(R, b, *w); f(R, "body" if b in ("arm_l", "arm_r") and "body" in R.bones and f in (chick, mouse, snail, butterfly, ladybird) else b, p, **kw)      # what sits on a shoulder stays upright when the arm goes up
    return R
