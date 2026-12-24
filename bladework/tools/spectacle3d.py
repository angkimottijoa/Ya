"""The great things a sword's skill calls up, as models that stand in the world: a black hole with its disc of fire, a
galaxy with planets going round it, a whale's flukes, a lotus opening, a clock and its gears - and the shockwaves of the
divine beasts, breakers rearing up, burning feathers, fangs driven out of the ground.

Built with the machinery of the water dragon (tools/dragon3d.py): cuboids in frames, swatch textures, shading baked in.
Every model's motion is written once, in Molang; the preview reads the same Molang, so what it shows is what the game plays.

    python3 tools/spectacle3d.py out.png [name ...]      # each model at six moments of its life
"""
import burnaway
import json, math, os, re, sys
import numpy as np
from PIL import Image
import dragon3d as D
import print3d
from dragon3d import chain, rod, bone, frame_of, pitch, yaw, roll, I3, BONES
from rig import _rot, _mat, flip

MODELS = {}
T = "query.life_time"

def _euler(F, _e=D.euler):
    """D.euler, for frames that stand straight up the pole of the angles too: turned a hair off it."""
    for k in range(6):
        try: return _e(F)
        except AssertionError: F = F @ yaw(0.4) @ pitch(0.3) @ roll(0.3)
    raise AssertionError("euler")

def model(name, life, mats, lit=(), pale=()):
    """Registers a model: `fn()` builds the bones and returns their motion; it lasts `life` seconds."""
    def reg(fn): MODELS[name] = dict(fn=fn, life=life, mats=mats, lit=lit, pale=pale); return fn
    return reg

def swatch(mat, rnd):
    c = [np.array(v, float) for v in D.MATS[mat]]; S = D.SW; img = np.zeros((S, S, 3)); img[:] = c[2]
    for _ in range(10):
        x, w, y, h = int(rnd.integers(0, S - 1)), int(rnd.integers(1, 3)), int(rnd.integers(0, S - 6)), int(rnd.integers(4, 15))
        img[y:y + h, x:x + w] = c[2] * 0.45 + c[3 if rnd.random() < 0.6 else 1] * 0.55
    return img.astype(np.uint8)

class using:
    """Lends the dragon module this model's materials for the length of a build."""
    def __init__(s, m): s.m = m
    def __enter__(s):
        s.keep = (D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch); D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch = s.m["mats"], list(s.m["mats"]), s.m["pale"], s.m["lit"], PH.swatch if s.m["mats"] is PH.MATS else swatch
        assert len(D.ORDER) <= 16
    def __exit__(s, *a): D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch = s.keep

# ---------------------------------------------------------------- shapes
def box(b, c, s, frame=I3, mat="mid"):
    F = np.array(frame, float)
    if np.linalg.det(F) < 0: F[:, 0] *= -1            # (a cuboid is its own mirror image; a frame must be a turn)
    D.box(b, c, s, F, mat)
def circle(a): a = math.radians(a); return np.array([math.cos(a), 0.0, math.sin(a)])
def disc(b, c, r, h, mat, n=6, F=I3):
    """A round slab: n boxes through its centre, each turned a little on from the last (a polygon of 2n sides)."""
    for k in range(n): box(b, c, (2 * r, h, 2 * r * math.tan(math.pi / (2 * n)) * 1.02), F @ yaw(180 * k / n), mat)
def ball(b, c, r, mats, n=6, lat=9, F=I3, squash=1.0):
    """A sphere: slabs from pole to pole; `mats` names each slab's material (a planet's bands), pole to pole."""
    for k in range(lat):
        y0, y1 = -1 + 2 * k / lat, -1 + 2 * (k + 1) / lat; ym = (y0 + y1) / 2; rr = math.sqrt(max(0.05, 1 - min(abs(y0), abs(y1)) ** 2 * 0.55 - ym * ym * 0.45))
        disc(b, np.asarray(c, float) + F @ np.array([0, ym * r * squash, 0]), rr * r, (y1 - y0) * r * squash * 1.0, mats if isinstance(mats, str) else mats[k % len(mats)], n if abs(ym) < 0.75 else max(3, n - 2), F)
def hoop(b, c, r, w, h, mat, n=20, a0=0, a1=360, F=I3, phase=0.0, taper=False):
    """A ring (or an arc of one) of boxes laid along it: w across, h thick; `taper`: drawn to a point at its end."""
    st = (a1 - a0) / n
    for k in range(n):
        a = a0 + (k + 0.5) * st + phase; u = circle(a); f = 1.0 if not taper else max(0.12, math.sin(math.pi * min(1, (k + 0.6) / n) ** 0.55))
        box(b, np.asarray(c, float) + F @ (u * r), (w * f, h * (0.5 + 0.5 * f), 2 * r * math.tan(math.radians(abs(st)) / 2) * 1.12), F @ np.stack([u, [0, 1, 0], np.cross(u, [0, 1, 0])], axis=1), mat if isinstance(mat, str) else mat[k % len(mat)])
def gem(b, c, r, mat, F=I3):
    """A star: three long thin boxes crossed, and a small bright heart."""
    for s in ((r * 2, r * 0.26, r * 0.26), (r * 0.26, r * 2, r * 0.26), (r * 0.26, r * 0.26, r * 2)): box(b, c, s, F, mat)
    box(b, c, (r * 0.62,) * 3, F, mat)
sm = lambda a, b, x: (lambda v: v * v * (3 - 2 * v))(min(1, max(0, (x - a) / (b - a))))

# ---------------------------------------------------------------- motion helpers (Molang)
def up(t0, t1, over=0.0):
    """0 to 1 between t0 and t1, easing out (with `over`, past 1 and back)."""
    p = f"math.clamp(({T} - {t0:.3f}) / {t1 - t0:.3f}, 0, 1)"
    e = f"(1 - (1 - {p}) * (1 - {p}) * (1 - {p}))"
    return e if not over else f"({e} + {over} * math.sin({p} * 180))"
def gone(t0, t1):
    """1 to 0 between t0 and t1, easing in."""
    if gone.burns and t1 > gone.at: return "1"                                               # (a model that burns away does not dwindle: tools/burnaway.py)
    p = f"math.clamp(({T} - {t0:.3f}) / {t1 - t0:.3f}, 0, 1)"; return f"(1 - {p} * {p})"
gone.burns = False; gone.at = -1.0                                      # (at: only what would dwindle after this second is left whole)
def hold(t0, t1, t2, t3, over=0.12): return f"math.max(0.001, {up(t0, t1, over)} * {gone(t2, t3)})"

# ---------------------------------------------------------------- the black hole
@model("black_hole", 2.6, {
    "void": ((0, 0, 0), (2, 0, 6), (3, 1, 9), (8, 3, 18), (14, 6, 30)), "rim": ((60, 20, 130), (96, 40, 190), (150, 80, 245), (196, 140, 255), (236, 214, 255)),
    "hot": ((255, 226, 170), (255, 240, 205), (255, 250, 232), (255, 255, 250), (255, 255, 255)), "gold": ((238, 130, 40), (250, 160, 60), (255, 190, 92), (255, 216, 138), (255, 238, 190)),
    "rose": ((190, 40, 110), (220, 62, 126), (246, 92, 146), (255, 134, 172), (255, 184, 204)), "plum": ((86, 22, 134), (112, 34, 166), (142, 52, 200), (174, 86, 228), (208, 138, 248)),
    "dusk": ((28, 12, 74), (40, 18, 100), (54, 28, 130), (76, 44, 164), (110, 76, 204)), "stone": ((22, 18, 36), (34, 28, 52), (50, 42, 72), (74, 64, 100), (104, 94, 134))},
    lit=("rim", "hot", "gold", "rose", "plum", "void"))
def black_hole():
    rnd = np.random.default_rng(4); C = np.array([0, 30.0, 0]); mo = {}
    bone("root", None, C); bone("lean", "root", C, (0, 0, 0)); ball(bone("heart", "root", C), C, 9.4, "void", 7, 11)
    # light bent round it: a thin bright ring standing up behind the shadow, over the top and under
    F = frame_of((0, 1, 0), (1, 0, 0)); L = bone("lens", "root", C); up_ = np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], axis=1)
    hoop(L, C, 11.0, 1.5, 3.4, "hot", 28, F=up_); hoop(L, C, 12.6, 1.5, 2.2, "gold", 28, F=up_, phase=6); hoop(L, C, 14.2, 1.2, 0.6, "rose", 26, 12, 168, F=up_); hoop(L, C, 14.0, 1.0, 0.5, "plum", 18, 200, 340, F=up_)
    FL = bone("flare", "root", C)
    for k, (a, w_) in enumerate(((8, 62), (96, 44), (170, 74), (276, 50))): hoop(FL, C, 15 + k % 2 * 4, 1.6, 1.4, ("hot", "gold")[k % 2], 9, a, a + w_, F=up_, taper=True)
    mo["flare"] = {"rotation": [0, 0, f"{T} * 340"], "scale": f"math.max(0.001, {up(2.0, 2.16)} * (1.5 * {gone(2.1, 2.56)}))"}
    # the disc: rings of fire, the inner ones white and quick, the outer dark and slow, each torn into streaks
    rings = [(12.6, 4.6, 1.3, "hot", 720, 1, 1.0), (16.0, 2.8, 1.2, "gold", 560, 1, 1.0), (18.4, 2.6, 1.1, ("gold", "rose"), 440, 3, 0.82), (21.6, 2.8, 0.9, "rose", 340, 4, 0.78), (25.2, 2.8, 0.8, ("rose", "plum"), 270, 4, 0.72), (29.2, 2.6, 0.7, "plum", 210, 5, 0.66), (33.4, 2.0, 0.6, ("plum", "dusk"), 165, 5, 0.55)]
    for i, (r, w, h, m, sp, parts, fill) in enumerate(rings):
        b = bone(f"disc{i}", "lean", C); st = 360 / parts
        for k in range(parts):
            a = k * st + i * 37; hoop(b, C + [0, 0.35 * math.sin(i * 2.1), 0], r + rnd.uniform(-0.5, 0.5), w, h, m, max(4, int(st * fill / 13)), a, a + st * fill, taper=i > 1)
        mo[f"disc{i}"] = {"rotation": [0, f"-{T} * {sp}", 0]}
    # what it is drawing in: three trailing arms winding inward, and broken stone tumbling after them
    for i in range(3):
        b = bone(f"arm{i}", "lean", C); pts = [C + circle(i * 120 + a) * (46 - 26 * a / 150) + [0, 2.2 * math.sin(a / 24), 0] for a in range(0, 151, 15)]
        rod(b, pts, 26, (0.3, 3.0), (0.4, 0.9), (0.01, 0, 1), ("dusk",) * 5 + ("plum",) * 7 + ("rose",) * 7 + ("gold",) * 5 + ("hot",) * 2, overlap=0.3)
        ph = f"math.mod({T} * 0.9 + {i / 3:.3f}, 1)"; mo[f"arm{i}"] = {"rotation": [0, f"-{T} * 230", 0], "scale": f"1.25 - 0.45 * {ph}"}
    for i in range(9):
        a = i * 40 + rnd.uniform(-9, 9); p = C + circle(a) * 40 + [0, rnd.uniform(-9, 9), 0]; o = bone(f"way{i}", "lean", C); b = bone(f"rock{i}", o, p); s = rnd.uniform(1.6, 3.6)
        box(b, p, (s * 1.3, s, s), yaw(a) @ pitch(30), "stone"); box(b, p + [0.4, 0.5, 0], (s * 0.8, s * 1.3, s * 0.8), roll(40), "stone"); box(b, p + [0, 0.2, 0.6], (s * 1.0, s * 0.4, s * 0.9), pitch(50), "rim")
        ph = f"math.mod({T} * 0.62 + {i * 0.37 % 1:.3f}, 1)"; mo[f"way{i}"] = {"rotation": [0, f"-{T} * 120 - {ph} * 160", 0], "scale": f"math.max(0.05, 1.15 - {ph} * {ph} * 0.95)"}; mo[f"rock{i}"] = {"rotation": [f"{T} * {180 + i * 20}", f"{T} * 140", 0]}
    # at the end it takes itself in: the disc winds down into it, the ring of light flares and snaps shut
    mo["lean"] = {"rotation": [f"16 + math.sin({T} * 70) * 3", f"-760 * (1 - {gone(1.35, 2.5)})", f"-11 + math.cos({T} * 60) * 3"], "scale": f"math.max(0.001, 0.25 + 0.75 * {gone(1.4, 2.3)}) * {gone(2.25, 2.5)} + 0.001"}
    mo["lens"] = {"rotation": [0, 0, f"{T} * 60"], "scale": f"math.max(0.001, (1 + 0.03 * math.sin({T} * 900) + 0.12 * {up(1.8, 1.98)}) * {gone(1.98, 2.2)})"}
    mo["heart"] = {"scale": f"math.max(0.001, (1 + 0.035 * math.sin({T} * 700)) * {gone(2.05, 2.42)})"}
    mo["root"] = {"scale": hold(0, 0.45, 2.55, 2.6, 0.22)}
    return mo

# ---------------------------------------------------------------- the galaxy: its arms underfoot, planets going round
@model("galaxy", 3.4, {
    "core": ((255, 224, 150), (255, 236, 184), (255, 246, 216), (255, 252, 238), (255, 255, 255)), "white": ((206, 220, 255), (224, 234, 255), (240, 246, 255), (252, 253, 255), (255, 255, 255)),
    "sky": ((70, 130, 240), (96, 160, 250), (130, 192, 255), (172, 216, 255), (214, 238, 255)), "blue": ((36, 54, 186), (50, 76, 214), (70, 104, 238), (102, 140, 252), (150, 182, 255)),
    "violet": ((74, 34, 168), (98, 50, 198), (128, 74, 226), (162, 110, 244), (200, 160, 255)), "pink": ((206, 62, 160), (228, 88, 180), (246, 122, 202), (255, 162, 220), (255, 206, 238)),
    "sand": ((168, 112, 74), (196, 138, 92), (222, 168, 118), (240, 198, 152), (252, 224, 188)), "clay": ((120, 62, 50), (146, 80, 60), (174, 102, 74), (200, 130, 98), (224, 164, 130)),
    "cream": ((212, 180, 148), (228, 200, 168), (244, 222, 194), (252, 238, 218), (255, 248, 236)), "sea": ((18, 66, 140), (26, 88, 172), (38, 116, 204), (66, 150, 228), (112, 188, 246)),
    "land": ((40, 124, 92), (56, 150, 108), (78, 178, 126), (112, 204, 150), (158, 228, 184)), "ring": ((150, 128, 190), (178, 156, 214), (206, 188, 236), (228, 214, 248), (246, 238, 255)),
    "rust": ((120, 34, 44), (150, 48, 52), (184, 68, 62), (212, 98, 82), (236, 140, 114))},
    lit=("core", "white", "sky", "blue", "violet", "pink"))
def galaxy():
    rnd = np.random.default_rng(9); mo = {}; bone("root", None, (0, 0, 0)); C = np.array([0, 2.4, 0])
    D0 = bone("disc", "root", C)
    # four arms: ribbons of light winding out, white where they leave the heart, blue then violet at their ends, stars strewn along them
    way = lambda a, off: circle(-(a * 235) + off) * (7 + 51 * a ** 0.92)
    for i in range(4):
        off = i * 90; big = i % 2 == 0; n = 26 if big else 20; end = 1.0 if big else 0.78
        for lane, (dr, w0, mats) in enumerate(((0, 5.4 if big else 3.6, ("white", "white", "sky", "sky", "blue", "blue", "violet", "violet")), (3.4 if big else 2.2, 2.0, ("core", "pink", "pink", "violet", "violet", "violet", "blue", "blue")))):
            if lane and not big: continue
            for k in range(n):
                a, b_ = end * k / n, end * (k + 1.25) / n; p, q = way(a, off - lane * 16), way(min(b_, 1.05), off - lane * 16); f = k / (n - 1); w = w0 * (0.55 + 0.75 * math.sin(math.pi * min(1, f * 1.05) ** 0.8)) * (0.85 + 0.3 * rnd.random())
                box(D0, C + (p + q) / 2 + [0, rnd.uniform(-0.25, 0.25) - lane * 0.3, 0], (w, 0.9 - 0.4 * f, np.linalg.norm(q - p) * 1.1), frame_of(q - p, np.cross([0, 1, 0], q - p)), mats[min(7, int(f * 8))])
    for k in range(46):
        a = rnd.random(); i = int(rnd.integers(0, 4)); p = way(a, i * 90 + rnd.normal(0, 11)); s = rnd.uniform(0.7, 1.7); box(D0, C + p + [0, rnd.uniform(-0.4, 2.4), 0], (s, s, s), yaw(45) @ pitch(45), ("white", "core", "sky", "pink")[int(rnd.integers(0, 4))])
    ball(bone("heart", "disc", C), C, 6.6, ("core", "white", "core"), 6, 7, squash=0.62); hoop("heart", C, 8.2, 1.6, 0.8, "core", 18); hoop("heart", C, 10.0, 1.2, 0.6, ("pink", "core"), 18)
    # the planets, on orbits of their own
    def orbit(n, r, y, lean, speed, ph): o = bone(f"orb{n}", "root", (0, y, 0)); mo[f"orb{n}"] = {"rotation": [lean[0], f"-({T} * {speed} + {ph})", lean[1]]}; p = np.array([r, y, 0.0]); return bone(f"planet{n}", o, p), p
    b, p = orbit(0, 44, 26, (0, 0), 118, 20); ball(b, p, 7.2, ("clay", "sand", "cream", "sand", "clay", "cream", "sand", "cream", "sand", "clay", "sand"), 7, 11)
    R = bone("saturn", b, p); Fr = roll(24) @ pitch(14)
    for r, w, m in ((10.4, 1.6, "ring"), (12.5, 1.8, "cream"), (14.6, 1.4, "ring"), (16.2, 0.9, "sand")): hoop(R, p, r, w, 0.5, m, 24, F=Fr)
    mo["planet0"] = {"rotation": [0, f"-{T} * 60", 12]}
    b, p = orbit(1, 34, 17, (0, 0), -165, 150); ball(b, p, 4.6, "sea", 7, 9)
    for k in range(11): d = D.unit(rnd.normal(size=3) * [1, 0.75, 1]); box(b, p + d * 4.15, (rnd.uniform(2, 4.2), rnd.uniform(1.8, 3.4), 1.5), frame_of(d, (0.3, 1, 0.2)), "land")
    for k in range(5): d = D.unit(circle(k * 72) + [0, rnd.uniform(-0.7, 0.7), 0]); box(b, p + d * 4.5, (rnd.uniform(2.4, 4.2), 0.9, 1.3), frame_of(d, np.cross(d, [0, 1, 0])), "white")
    mo["planet1"] = {"rotation": [0, f"-{T} * 140", -18]}; m0 = bone("moonway", b, p); q = p + [8.4, 0, 0]; ball(m0, q, 1.7, "ring", 4, 5); mo["moonway"] = {"rotation": [20, f"-{T} * 300", 0]}
    b, p = orbit(2, 52, 33, (0, 0), 84, 265); ball(b, p, 3.8, ("rust", "clay", "rust", "rust", "sand", "rust", "clay"), 6, 7)
    for k in range(7): d = D.unit(rnd.normal(size=3)); box(b, p + d * 3.45, (1.7, 1.7, 1.2), frame_of(d, (0.3, 1, 0.2)), "clay")
    mo["planet2"] = {"rotation": [0, f"-{T} * 100", 20]}
    # stars let go into the air: they rise, turning, and twinkle
    for k in range(18):
        a = k * 137.5; r = 14 + 38 * math.sqrt((k + 0.5) / 18); p = np.array([math.cos(a) * r, 5 + (k * 7) % 11, math.sin(a) * r]); b = bone(f"star{k}", "root", p); gem(b, p, 1.5 + (k * 5 % 4) * 0.55, ("white", "core", "sky", "pink")[k % 4])
        mo[f"star{k}"] = {"position": [0, f"{up(0.1 + k * 0.03, 3.2)} * {22 + (k * 11) % 26}", 0], "rotation": [0, f"{T} * {90 + k * 9}", 0], "scale": f"math.max(0.01, (0.75 + 0.45 * math.sin({T} * 500 + {k * 77})) * {up(0.1 + k * 0.03, 0.5 + k * 0.03)})"}
    # two shooting stars run round the rim
    for i in range(2):
        o = bone(f"comet{i}", "root", (0, 40, 0)); r = 60
        for k in range(8): a = -k * 5.0; box(o, np.array([0, 40, 0]) + circle(a) * r, (2.6 * (1 - k / 9), 2.6 * (1 - k / 9), 5.6), np.stack([circle(a), [0, 1, 0], np.cross(circle(a), [0, 1, 0])], axis=1), ("core", "white", "white", "sky", "sky", "blue", "violet", "violet")[k])
        mo[f"comet{i}"] = {"rotation": [18 if i else -14, f"-({T} * 210 + {i * 190})", 9 if i else -12]}
    mo["disc"] = {"rotation": [0, f"-{T} * 62", 0], "scale": f"math.max(0.01, {up(0, 0.6, 0.12)})"}; mo["heart"] = {"scale": f"1 + 0.08 * math.sin({T} * 400)"}
    for i in range(3): mo[f"planet{i}"]["scale"] = f"math.max(0.01, {up(0.15 + 0.12 * i, 0.65 + 0.12 * i, 0.25)})"
    mo["root"] = {"scale": hold(0, 0.3, 3.0, 3.35, 0)}
    return mo

# ---------------------------------------------------------------- the whale: its flukes lifted out of the water, and brought down
@model("whale", 2.4, {
    "back": ((8, 20, 46), (12, 30, 64), (18, 42, 86), (28, 60, 112), (46, 86, 144)), "side": ((14, 40, 80), (20, 54, 102), (30, 72, 128), (46, 98, 158), (76, 132, 188)),
    "pale": ((120, 160, 186), (152, 188, 208), (184, 212, 226), (212, 232, 240), (238, 248, 252)), "edge": ((4, 10, 26), (6, 14, 34), (10, 22, 48), (16, 34, 68), (28, 52, 94)),
    "water": ((14, 84, 160), (24, 112, 190), (42, 146, 218), (82, 182, 238), (142, 216, 250)), "deep": ((8, 48, 112), (12, 64, 138), (20, 84, 166), (36, 110, 194), (66, 146, 218)),
    "foam": ((170, 208, 236), (200, 226, 246), (228, 242, 252), (244, 250, 255), (255, 255, 255))}, lit=("water", "foam"), pale=("pale", "foam"))
def whale():
    mo = {}; rnd = np.random.default_rng(3); bone("root", None, (0, 0, 0)); parent = bone("rise", "root", (0, 0, 0))
    # the tail stock: thick and tall-keeled below, drawn in to the narrow wrist the flukes spring from. Its bones bend one after another.
    H = [(-34, 24, 22), (-24, 23, 21), (-14, 21.5, 19.6), (-4, 19.4, 17.8), (6, 16.6, 15.4), (15, 13.6, 12.6), (23, 11.4, 10), (30, 11.6, 7.8), (37, 16.0, 6.0)]
    segs = []
    for i in range(0, len(H) - 1, 2):
        b = bone(f"stock{i // 2}", parent, (0, H[i][0], 0)); parent = b; segs.append(b)
        for y0, w0, d0, y1, w1, d1 in [(*H[k], *H[k + 1]) for k in (i, i + 1)]:
            for s in range(2):
                f = (s + 0.5) / 2; w, d, y, h = w0 + (w1 - w0) * f, d0 + (d1 - d0) * f, y0 + (y1 - y0) * f, (y1 - y0) / 2 * 1.12
                box(b, (0, y, 0), (w, h, d * 0.62), I3, "side"); box(b, (0, y, 0), (w * 0.74, h, d * 0.86), I3, "side"); box(b, (0, y, d * 0.12), (w * 0.44, h, d * 0.86), I3, "back"); box(b, (0, y, -d * 0.16), (w * 0.36, h, d * 0.72), I3, "pale")
                box(b, (0, y, d * 0.5), (w * 0.16, h, d * 0.24), I3, "edge")          # the keel along the back
    # the flukes: two broad blades swept back to fine tips, a notch between them, thick at the root and thin at the trailing edge
    fl = {}
    for sg, n in ((1, "L"), (-1, "R")):
        a = bone(f"fluke{n}", parent, (sg * 1.5, 35, 0)); c = bone(f"tip{n}", a, (sg * 24, 41, 0)); N = 18
        lead = D.spline([(0, 30.5), (7, 31.4), (15, 34.2), (24, 38.8), (32, 44.4), (38.5, 50.4), (43.5, 57.2)], N + 1)               # (out, up) the leading edge
        trail = D.spline([(0, 43), (3.5, 50), (9, 54.6), (17, 57), (25.5, 57.2), (34.5, 57), (44, 58.4)], N + 1)               # and the trailing edge, bellied, with the notch at the middle
        for k in range(N):
            p0, p1, q0, q1 = lead[k], lead[k + 1], trail[k], trail[k + 1]; f = k / (N - 1); b = a if k < N * 0.55 else c; th = 4.6 * (1 - f) ** 0.8 + 0.9; z = 4.2 * f * f
            m0, m1 = (p0 + p1) / 2, (q0 + q1) / 2; d = m1 - m0; L = np.linalg.norm(d); w = np.linalg.norm(p1 - p0) * 1.55 + 0.5; dv = np.array([sg * d[0], d[1], 0.0]) / max(L, 0.01); Fm = frame_of(dv, (1, 0, 0)); at = lambda u: np.array([sg * (m0[0] + d[0] * u), m0[1] + d[1] * u, z])
            zf = Fm[:, 1] * (1 if Fm[2, 1] > 0 else -1)                                  # (towards the back of the whale)
            for u, ln, t, m in ((0.03, 0.2, th * 0.72, "edge"), (0.3, 0.5, th, "side"), (0.62, 0.44, th * 0.72, "side"), (0.88, 0.3, th * 0.4, "back")): box(b, at(u), (w, t, L * ln + 0.8), Fm, m)
            box(b, at(0.4) + zf * th * 0.32, (w * 0.98, th * 0.5, L * 0.72), Fm, "back"); box(b, at(0.42) - zf * th * 0.36, (w * 0.98, th * 0.44, L * 0.6), Fm, "pale")
            box(b, at(1.0), (w * 0.9, 0.7, 1.5 + (k * 7 % 3) * 0.35), Fm, "edge")         # the ragged trailing edge
        for u, v, r_ in (((13, 44, 28), (16, 44.5, 34)) if sg > 0 else ((29, 51, -20),)): box(a if u < 23 else c, (sg * u, v, -2.9 + (u / 42) ** 2 * 4), (0.8, 5.5, 0.7), roll(r_), "side")
        for u, v in ((9, 42), (16, 46), (21, 50), (30, 50)): box(a if u < 23 else c, (sg * u, v, -2.6 + (u / 42) ** 2 * 4), (1.6, 1.2, 1.2), I3, "foam")     # barnacles
        # water running off them in sheets
        for k in range(4): u = 8 + k * 8.5; W_ = bone(f"run{n}{k}", a if k < 2 else c, (sg * u, 47 + k * 3, 0)); chain(W_, (sg * u, 47 + k * 3, -0.6), (0, -1, 0), (1, 0, 0), (2.6, 2.0, 1.2, 0.7), (0.9, 0.8, 0.7, 0.6), (5, 5, 4, 3), 0, 4, ("water", "water", "foam", "foam")); mo[W_] = {"scale": [1, f"math.max(0.001, 1.25 - math.mod({T} * 1.3, 1.25))", 1]}
        mo[a] = {"rotation": [f"-18 + 30 * {up(0.35, 0.85)} - 62 * {up(1.2, 1.5)} + 118 * {up(1.46, 1.8)}", 0, f"{-sg} * (26 * (1 - {up(0.1, 0.7)}) + 5 * math.sin({T} * 260))"]}; mo[c] = {"rotation": [f"-16 + 26 * {up(0.5, 1.0)} - 44 * {up(1.26, 1.52)} + 150 * {up(1.5, 1.85)}", 0, f"{-sg} * (16 * (1 - {up(0.25, 0.85)}) - 6)"]}
    for n in "LR":
        for q in ("a", "fluke"):
            if q + n in BONES: mo[q + n]["scale"] = [f"1 - 0.8 * {up(1.4, 1.62)}", 1, 1]      # (folded in as it goes down: all of it inside the ring)
    for i, b in enumerate(segs): mo[b] = {"rotation": [f"{-13 + 3 * i} * (1 - {up(0.1, 0.8)}) + {7 + i} * {up(0.4, 1.0)} - {17 + 5 * i} * {up(1.15, 1.5)} + {17 + 5 * i} * {up(1.5, 1.8)}", 0, 0]}
    mo["rise"] = {"position": [0, f"-64 + 64 * {up(0, 0.7)} - 150 * (1 - {gone(1.36, 1.8)})", 0], "scale": f"{T} < 1.78 ? 1 : 0.001"}
    # the sea it comes out of: a swell, a crown of water thrown up round the stock, and again where it falls
    S = bone("sea", "root", (0, 0, 0)); disc(S, (0, 0.6, 0), 15, 1.4, "deep", 8); hoop(S, (0, 1.4, 0), 15, 3.4, 1.8, "water", 26); hoop(S, (0, 2.0, 0), 17.6, 1.6, 1.6, "foam", 26, phase=5); hoop(S, (0, 1.6, 0), 11, 1.4, 1.0, "foam", 16, phase=9)
    K = bone("collar", "root", (0, 0, 0))                                               # the water breaking round it as long as it stands
    for k in range(22): u = circle(k * 16.4); h_ = 1.2 + (k * 7 % 5) * 0.55; box(K, u * (13 + k % 3 * 1.3) + [0, h_ * 0.4 + 0.8, 0], (3.2 + k % 4, h_, 2.6 + k % 2), frame_of(D.unit(u + [0, 0.7, 0]), (0, 1, 0)) @ roll(k * 40), "foam" if k % 3 else "water")
    mo[K] = {"scale": [f"math.max(0.001, {up(0.1, 0.5)} * {gone(1.5, 1.9)})", f"math.max(0.001, (1 + 0.5 * math.sin({T} * 900)) * {gone(1.5, 1.9)})", f"math.max(0.001, {up(0.1, 0.5)} * {gone(1.5, 1.9)})"], "rotation": [0, f"{T} * 50", 0]}
    mo["sea"] = {"scale": [f"math.max(0.001, {up(0, 0.5, 0.1)} * (1 + {T} * 0.25 + 0.75 * {up(1.4, 1.75)}) * {gone(1.9, 2.35)})", f"math.max(0.001, {gone(1.9, 2.35)})", f"math.max(0.001, {up(0, 0.5, 0.1)} * (1 + {T} * 0.25 + 0.75 * {up(1.4, 1.75)}) * {gone(1.9, 2.35)})"]}
    for j, (n, r, t0, L) in enumerate(((14, 13, 0.02, 1.0), (18, 28, 1.42, 1.5))):
        for k in range(n):
            a = 360 * k / n + j * 11; u = circle(a); s = L * rnd.uniform(0.75, 1.25); b = bone(f"crown{j}_{k}", "root", u * r); chain(b, u * r, u * 0.5 + [0, 1, 0], np.cross(u, [0, 1, 0]), (4.4, 3.8, 2.8, 1.8, 1.0), (1.7, 1.5, 1.3, 1.1, 0.9), (4.5 * s, 4.5 * s, 4 * s, 3.4 * s, 2.6 * s), 0, 13, ("deep", "water", "water", "foam", "foam"))
            box(b, u * (r + 12 * s) + [0, 13 * s, 0], (1.5, 1.5, 1.5), yaw(a), "foam"); box(b, u * (r + 9 * s) + [0, 18 * s, 0], (1.1, 1.1, 1.1), yaw(a + 30), "foam")
            mo[b] = {"scale": [f"math.max(0.001, {up(t0, t0 + 0.2)} * {gone(t0 + 0.3, t0 + 0.85)})", f"math.max(0.001, {up(t0, t0 + 0.32, 0.15)} * {gone(t0 + 0.4, t0 + 0.85)})", f"math.max(0.001, {up(t0, t0 + 0.2)} * {gone(t0 + 0.3, t0 + 0.85)})"]}
    return mo

# ---------------------------------------------------------------- the lotus: opening leaf by leaf
@model("lotus", 2.8, {
    "tip": ((214, 70, 136), (232, 96, 158), (246, 130, 182), (253, 168, 206), (255, 208, 228)), "petal": ((232, 142, 188), (242, 168, 204), (250, 196, 220), (255, 218, 234), (255, 238, 246)),
    "base": ((236, 208, 226), (244, 224, 236), (250, 238, 246), (255, 248, 252), (255, 255, 255)), "vein": ((196, 60, 124), (214, 82, 142), (230, 108, 164), (242, 144, 190), (250, 184, 214)),
    "gold": ((226, 150, 28), (242, 176, 44), (253, 202, 76), (255, 222, 124), (255, 240, 180)), "pod": ((112, 150, 52), (136, 174, 66), (162, 196, 86), (188, 214, 116), (214, 232, 158)),
    "leaf": ((24, 92, 78), (34, 116, 92), (48, 142, 108), (74, 170, 132), (116, 200, 164)), "dew": ((150, 214, 240), (180, 228, 248), (208, 240, 252), (232, 250, 255), (255, 255, 255))},
    lit=("dew", "gold"), pale=("base", "petal"))
def lotus():
    mo = {}; C = np.array([0, 2.2, 0]); bone("root", None, (0, 0, 0)); F0 = bone("flower", "root", C)
    # the pod and its ring of golden threads
    P = bone("pod", F0, C)
    for y, r in ((1.2, 4.0), (2.6, 5.0), (4.0, 6.0), (5.4, 6.8), (6.5, 7.0)): disc(P, C + [0, y, 0], r, 1.5, "gold" if y > 6 else "pod", 6)
    bed = bone("bed", F0, C); disc(bed, C + [0, 1.3, 0], 11.6, 2.6, "tip", 7); mo[bed] = {"scale": f"math.max(0.01, {up(0.2, 0.7)} * {gone(2.25, 2.72)})"}
    mo["pod"] = {"scale": f"math.max(0.01, {gone(1.8, 2.2)})"}
    for k in range(7): u = circle(k * 60) * (4.2 if k < 6 else 0); box(P, C + u + [0, 7.4, 0], (1.5, 0.9, 1.5), yaw(k * 60), "pod")
    for j, (n, r, lean, h) in enumerate(((18, 7.2, 0.35, 8.0), (22, 7.8, 0.75, 8.6))):
        S = bone(f"threads{j}", F0, C)
        for k in range(n): u = circle(k * 360 / n + j * 9); a = C + u * r + [0, 1.4, 0]; d = D.unit(u * lean + [0, 1, 0]); box(S, a + d * h / 2, (0.55, 0.55, h), frame_of(d, np.cross(u, [0, 1, 0])), "gold"); box(S, a + d * h, (1.1, 1.0, 1.5), frame_of(d, np.cross(u, [0, 1, 0])), "gold")
        mo[f"threads{j}"] = {"scale": f"math.max(0.01, {up(0.45 + j * 0.1, 0.95 + j * 0.1, 0.2)} * {gone(1.75, 2.1)})", "rotation": [0, f"math.sin({T} * 200 + {j * 90}) * 5", 0]}
    # the petals: cupped spoons, broadest past the middle and pointed, pale at the claw and rose at the tip, a vein down each
    def petal(b, u, L, W, r0, tone, j_):
        """One petal: a spoon of nine stations, each a narrow keel with two leaves folded up from it, drawn to a point."""
        side = np.cross([0, 1, 0], u); N = 11; p = C + u * r0; d = D.unit(u + [0, 0.06, 0]); wp = [0.36, 0.64, 0.86, 0.98, 1.0, 0.93, 0.82, 0.66, 0.5, 0.34, 0.17]; bend = [0, 2, 4, 6, 7, 7, 5, 1, -3, -3, -3]
        for k in range(N):
            a = math.radians(bend[k]); d = D.unit(d * math.cos(a) + np.array([0, 1, 0]) * math.sin(a)); l = L / N * (1.12 if k < 8 else 0.68); nn = np.cross(d, side); nn = nn if nn[1] > 0 else -nn; w = W * wp[k] / 2; c = p + d * l / 2; m = tone[min(len(tone) - 1, k * len(tone) // N)]
            box(b, c, (w * 0.62, 0.8, l * 1.12), frame_of(d, side), m)
            if k < 7: box(b, c - nn * 0.45, (0.7, 0.7, l * 1.1), frame_of(d, side), "vein")
            for sg in (1, -1) if (k < 10 and j_ > 0) else ():
                ca, sa = math.cos(math.radians(24)), math.sin(math.radians(24)); s2 = side * sg * ca + nn * sa; box(b, c + side * sg * w * 0.28 + s2 * w * 0.36, (w * 0.76, 0.7, l * 1.12), frame_of(d, s2), m)
                if 0 < k < 10 and j_ > 0: e = math.degrees(math.atan2((wp[k + 1] - wp[k]) * W / 2, l)); d2 = D.unit(d * math.cos(math.radians(e)) + s2 * math.sin(math.radians(e))); box(b, c + side * sg * w * 0.28 + s2 * w * 0.74 + d * l * 0.3, (0.5, 0.75, l * 1.2), frame_of(d2, s2), "base")      # (a pale hem running along its edge: each petal stands clear of the next)
            p = p + d * l
    rings = [(6, 16, 11.0, 5.6, 46, 0.42, ("base", "petal", "petal", "petal", "tip")), (7, 24, 14.0, 5.2, 27, 0.24, ("base", "petal", "petal", "tip", "tip")), (8, 30, 15.0, 5.0, 6, 0.08, ("petal", "petal", "tip", "tip", "vein"))]
    for j, (n, L, W, r0, rest, t0, tone) in enumerate(rings):
        for k in range(n):
            a = k * 360 / n + (j * 23); Y = bone(f"turn{j}_{k}", F0, C); b = bone(f"petal{j}_{k}", Y, C + circle(0) * r0); petal(b, circle(0), L, W, r0, tone, j)
            mo[Y] = {"rotation": [0, a, 0]}; mo[b] = {"rotation": [0, 0, f"-({84 - 0} - {84 - rest} * {up(t0 + k * 0.012, t0 + 0.75 + k * 0.012, 0.06)} + math.sin({T} * 150 + {k * 50}) * 1.6 + {14 - rest - 10 * (k % 3)} * (1 - {gone(2.0 + 0.04 * (k * 3 % 5), 2.6)}))"], "position": [0, f"{6 + 5 * (k % 4)} * (1 - {gone(2.05 + 0.04 * (k * 3 % 5), 2.75)})", 0], "scale": f"math.max(0.01, {up(t0 * 0.5, t0 * 0.5 + 0.4)} * {gone(2.1 + 0.05 * (k * 3 % 5), 2.72)})"}
    # leaves on the water under it, and drops of dew that lift off
    for k in range(5):
        a = k * 72 + 20; r = 7.4 - (k % 2) * 1.4; c = circle(a) * 32 + [0, 0.8, 0]; b = bone(f"pad{k}", "root", c); hoop(b, c, r * 0.5, r, 0.8, "leaf", 13, a + 16, a + 344); hoop(b, c, r * 0.97, 0.7, 1.1, "pod", 13, a + 16, a + 344)
        for q in range(1, 7): v = circle(q * 51 + a); box(b, c + v * r * 0.45 + [0, 0.45, 0], (0.45, 0.35, r * 0.8), frame_of(v, np.cross(v, [0, 1, 0])), "pod")
        mo[b] = {"scale": f"math.max(0.01, {up(0.1 + k * 0.05, 0.6 + k * 0.05, 0.12)} * {gone(2.3, 2.75)})", "rotation": [0, f"math.sin({T} * 90 + {k * 70}) * 6", 0]}
    for j in range(2):
        W_ = bone(f"ripple{j}", "root", (0, 0, 0)); [hoop(W_, (0, 0.5, 0), 22 + 9 * j + g % 2, 1.3 - 0.3 * j, 0.5, "dew", 9, g * 90 + 31 * j, g * 90 + 31 * j + 58 + 9 * (g % 2), taper=True) for g in range(4)]; ph = f"math.mod({T} * 0.7 + {j * 0.5}, 1)"; mo[W_] = {"scale": [f"0.6 + {ph} * 0.8", f"math.max(0.01, 1 - {ph})", f"0.6 + {ph} * 0.8"]}
    for k in range(12):
        a = k * 137.5; r = 10 + k * 2; p = np.array([math.cos(a) * r, 8, math.sin(a) * r]); b = bone(f"dew{k}", "root", p); gem(b, p, 1.1 + (k % 3) * 0.4, "dew" if k % 3 else "gold"); mo[b] = {"position": [0, f"{up(0.5 + k * 0.05, 2.7)} * {18 + k * 2}", 0], "rotation": [0, f"{T} * 160", 0], "scale": f"math.max(0.01, {up(0.5 + k * 0.05, 0.8 + k * 0.05)} * (0.8 + 0.3 * math.sin({T} * 600 + {k * 60})))"}
    mo["flower"] = {"rotation": [0, f"-{T} * 26", 0]}; mo["root"] = {"scale": hold(0, 0.35, 2.4, 2.75, 0.05)}
    return mo

# ---------------------------------------------------------------- the clock: a dial of brass, its hands and the wheels behind it
@model("clock", 2.6, {
    "brass": ((132, 84, 26), (164, 110, 38), (200, 142, 56), (228, 176, 86), (250, 212, 134)), "gold": ((190, 128, 34), (216, 154, 50), (240, 184, 76), (252, 210, 116), (255, 234, 170)),
    "dark": ((40, 28, 22), (56, 40, 30), (74, 54, 40), (96, 72, 54), (126, 98, 74)), "steel": ((74, 84, 98), (98, 110, 126), (128, 142, 158), (166, 180, 194), (208, 220, 230)),
    "cream": ((206, 196, 172), (224, 216, 194), (242, 236, 218), (250, 246, 234), (255, 255, 250)), "bronze": ((78, 48, 24), (98, 62, 32), (120, 78, 42), (146, 100, 58), (180, 130, 82)), "face": ((22, 30, 48), (28, 38, 60), (36, 48, 74), (48, 62, 92), (66, 84, 118)), "light": ((120, 214, 226), (154, 230, 238), (190, 244, 248), (222, 252, 254), (255, 255, 255)),
    "ruby": ((150, 22, 44), (182, 34, 58), (214, 54, 78), (238, 92, 112), (252, 146, 160))}, lit=("light", "ruby"))
def clock():
    mo = {}; C = np.array([0, 41.0, 0]); S = np.stack([[1, 0, 0], [0, 0, 1], [0, -1, 0]], axis=1)         # (S: a disc's plane stood upright, its face towards -z)
    at = lambda x, y, z: C + np.array([x, y, z], float); bone("root", None, C); dial = bone("dial", "root", C)
    disc(dial, C, 23.5, 1.6, "face", 10, S); hoop(dial, at(0, 0, 0), 25.6, 3.4, 4.6, "brass", 36, F=S); hoop(dial, at(0, 0, -1.6), 24.2, 1.1, 2.6, "gold", 36, F=S); hoop(dial, at(0, 0, -1.0), 27.4, 1.0, 3.2, "dark", 36, F=S); hoop(dial, at(0, 0, -1.0), 13.0, 0.9, 1.0, "gold", 24, F=S); hoop(dial, at(0, 0, -0.9), 20.4, 0.5, 0.8, "light", 36, F=S)
    for k in range(60):
        a = math.radians(k * 6); u = np.array([math.cos(a), math.sin(a), 0]); big = k % 5 == 0
        if big: box(dial, C + u * 18.4 + [0, 0, -1.3], (1.9 if k % 15 == 0 else 1.2, 1.4, 4.6 if k % 15 == 0 else 3.2), frame_of(u, np.cross(u, [0, 0, 1])), "gold"); box(dial, C + u * 27.0 + [0, 0, -1.4], (2.2, 2.2, 2.2), frame_of(u, np.cross(u, [0, 0, 1])) @ yaw(45), "ruby" if k % 15 == 0 else "gold")
        else: box(dial, C + u * 21.8 + [0, 0, -1.2], (0.5, 0.8, 1.2), frame_of(u, np.cross(u, [0, 0, 1])), "brass")
    def gear(name, c, r, n, mat, spokes=5, th=2.2, hub="dark"):
        b = bone(name, "root", c); hoop(b, c, r - 1.4, 2.8, th, mat, max(12, n), F=S)
        for k in range(n): a = math.radians(360 * k / n); u = np.array([math.cos(a), math.sin(a), 0]); box(b, c + u * (r + 0.9), (math.pi * 2 * r / n * 0.48, th * 0.92, 2.6), frame_of(u, np.cross(u, [0, 0, 1])), mat)
        for k in range(spokes): a = math.radians(360 * k / spokes); u = np.array([math.cos(a), math.sin(a), 0]); box(b, c + u * (r - 1.4) / 2, (1.5 + r * 0.05, th * 0.66, r - 2), frame_of(u, np.cross(u, [0, 0, 1])), mat)
        disc(b, c, r * 0.24 + 0.8, th * 1.3, hub, 4, S); disc(b, c, r * 0.1 + 0.5, th * 1.6, "ruby", 3, S); return b
    # a train of wheels: each turns against the next, as fast as its teeth ask
    train = [("wheelA", (-27, -17, 4.5), 13, 20, "brass", 1), ("wheelB", (27, 15, 4.5), 15.6, 24, "gold", 1), ("wheelC", (24.2, -17.2, 7.5), 9.2, 14, "steel", -1), ("wheelD", (-24, 18, 7.5), 10.4, 16, "steel", -1), ("wheelE", (0, 31, 6), 7.8, 12, "brass", -1), ("wheelF", (2, -31, 6), 7.8, 12, "gold", 1)]
    for n, c, r, k, m, s in train:                                                      # (at the end the train flies apart: each wheel off along its own way from the dial)
        arm = bone(n + "Way", "root", C, (0, 0, 0)); a_ = math.degrees(math.atan2(-c[0], c[1])); tilt = bone(n + "Fly", arm, C); mo[arm] = {"rotation": [0, 0, f"{-a_:.1f}"]}; mo[tilt] = {"position": [0, f"(1 - {gone(1.75, 2.5)}) * 26", 0]}
        b = gear(n, at(*c), r, k, m, 6 if r > 12 else 4); BONES[n]["parent"] = back = bone(n + "Back", tilt, C); mo[back] = {"rotation": [0, 0, f"{a_:.1f}"]}; mo[b] = {"rotation": [0, 0, f"{s * 2600 / k:.1f} * {T}"], "scale": f"math.max(0.01, {up(0.1 + 0.05 * (r % 3), 0.55, 0.2)} * {gone(1.9, 2.5)})"}
    b = gear("inner", at(0, 0, -1.8), 9.6, 18, "bronze", 6, 1.2); mo[b] = {"rotation": [0, 0, f"-90 * {T}"]}
    def hand(name, L, w, z, mat):
        b = bone(name, "root", C); box(b, at(0, L * 0.4, z + 0.5), (w + 1.1, L * 0.95, 0.7), I3, "dark"); box(b, at(0, L * 0.8, z + 0.5), (w * 2.2 + 1.1, w * 2.2 + 1.1, 0.7), roll(45), "dark"); box(b, at(0, L * 0.36, z), (w, L * 0.78, 0.9), I3, mat); box(b, at(0, L * 0.8, z), (w * 2.2, w * 2.2, 0.9), roll(45), mat); box(b, at(0, L * 0.95, z), (w * 0.8, L * 0.22, 0.8), I3, mat); box(b, at(0, -L * 0.2, z), (w * 1.5, L * 0.18, 0.9), I3, mat); disc(b, at(0, 0, z), w * 1.6, 1.1, mat, 4, S); return b
    mo[hand("hour", 13, 2.2, -3.8, "cream")] = {"rotation": [0, 0, f"-60 * {T} - 40"]}
    # the second hand goes by ticks: it leaps, and stops
    mo[hand("minute", 20, 1.7, -5.0, "cream")] = {"rotation": [0, 0, f"-({T} * 340 + 26 * math.sin({T} * 1440))"]}; mo[hand("second", 23, 0.8, -6.0, "ruby")] = {"rotation": [0, 0, f"-(math.floor({T} * 12) * 30)"]}
    # time running back: three broken arcs of light turning round it
    for i, (r, n, a1, sp) in enumerate(((47, 26, 120, 160), (50.5, 22, 80, -110))):
        b = bone(f"ray{i}", "root", C)
        for q in (0, 180): hoop(b, at(0, 0, 0), r, 1.6 - i * 0.4, 1.0, "light", n, q, q + a1, F=S, taper=True)
        mo[b] = {"rotation": [0, 0, f"{sp} * {T}"], "scale": f"math.max(0.01, {up(0.2 + 0.1 * i, 0.8 + 0.1 * i)})"}
    mo["dial"] = {"scale": f"1 + 0.02 * math.sin({T} * 720)", "rotation": [0, 0, f"-420 * (1 - {gone(1.85, 2.58)})"]}; mo["root"] = {"rotation": [f"70 * (1 - {up(0, 0.55)})", f"-150 * (1 - {up(0, 0.7)})", 0], "scale": hold(0, 0.4, 1.95, 2.58, 0.15)}
    return mo

# ---------------------------------------------------------------- the divine beasts' shockwaves
AZ = {k: D.MATS[k] for k in ("dark", "deep", "mid", "light", "band", "belly", "foam", "ice", "wet", "glow")}
@model("azure_wave", 1.6, AZ, lit=("glow", "band"), pale=("foam", "ice", "belly"))
def azure_wave():
    mo = {}; rnd = np.random.default_rng(5); bone("root", None, (0, 0, 0)); n = 9
    GR = ("deep", "deep", "dark", "dark", "mid", "mid", "light", "band", "wet", "ice", "foam", "foam")
    for i in range(n):
        a = i * 360 / n; Y = bone(f"turn{i}", "root", (0, 0, 0)); mo[Y] = {"rotation": [0, a, 0], "scale": f"0.72 + 0.85 * {up(0.05, 1.35)}"}; s = 1.0 + 0.26 * ((i * 5) % 3 - 1); b = bone(f"wave{i}", Y, (14, -2, 0)); lip = bone(f"lip{i}", b, (24 + 2 * s, 17 * s, 0))
        # a breaker: it leans back as it climbs, then its head throws forward and over; its colour runs from the deep up to the light at the lip, and only the lip is white
        prof_ = D.spline([(12, -3), (15.5, 5 * s), (18, 12 * s), (22, 18 * s), (28, 21 * s), (33.5, 19.4 * s), (37, 15.5 * s), (37.6, 11.5 * s)], 13)
        for k in range(12):
            p, q = prof_[k], prof_[k + 1]; f = k / 11; d = np.array([q[0] - p[0], q[1] - p[1], 0]); half = (14.5 - 7.0 * f ** 1.6) * s; c = np.array([(p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 0]); w = b if k < 7 else lip; t = 4.6 - 3.0 * f; l = np.linalg.norm(d) * 1.25; up_ = D.unit(np.array([-d[1], d[0], 0]))
            for z in range(-3, 4):
                e = abs(z) / 3; zz = z * half * 0.29; back = 6.0 * e * e * s; drop = 4.2 * e * e * s * f; m = "ice" if k == 10 and z % 2 else "foam" if k >= 10 else GR[max(0, min(11, k + (1 if e == 1 and k > 6 else 0) + (((z * 11 + i * 7) % 5) // 2 - 1 if k > 5 else 0)))]; torn = 1 + (0.9 * ((z * 11 + i * 7) % 5) / 4 if k == 11 else 0)
                box(w, c + [-back, -drop, zz], (half * 0.33, t * (1 - 0.3 * e), l * torn), frame_of(d, (0, 0, 1)), m)
                if z % 2 == 0 and 1 < k < 10: box(w, c + [-back, -drop, zz + half * 0.1] + up_ * (t * 0.5 * (1 - 0.3 * e) + 0.05), (0.7, 0.5, l * 1.15), frame_of(d, (0, 0, 1)), GR[min(9, k + 3)]); box(w, c + [-back, -drop, zz] - up_ * (t * 0.5 * (1 - 0.3 * e) + 0.05), (0.7, 0.5, l * 1.15), frame_of(d, (0, 0, 1)), GR[min(9, k + 3)])      # (the way the water runs up it)
        for z in range(-3, 4):                                                          # the lip torn into claws of foam, long and short, each curling in under itself
            e = abs(z) / 3; r0 = np.array([37.0 - 6.5 * e * e * s, (13.5 - 3.6 * e * e) * s, z * 2.15 * s]); 
            for h_ in (-0.5, 0.5): L = rnd.uniform(4.5, 16.5) * (1 - 0.35 * e) * s; chain(lip, r0 + [1.0 * h_, 1.2, h_ * 1.1 * s], (0.35, -0.9, 0.2 * z), (0, 0, 1), (1.9, 1.6, 1.1, 0.5), (1.2, 1.0, 0.8, 0.5), (L * 0.3, L * 0.3, L * 0.24, L * 0.18), 0, 34, ("ice", "foam", "foam", "foam"))
        for z in range(5): r_ = rnd.uniform(0.7, 1.7); box(lip, (rnd.uniform(28, 45), rnd.uniform(17, 29) * s, rnd.uniform(-9, 9)), (r_,) * 3, yaw(30) @ pitch(40), "foam" if z % 3 else "glow")
        t0 = 0.085 * (i * 4 % 5); g_ = gone(0.62 + 0.09 * (i * 3 % 5), 1.2 + 0.06 * (i * 3 % 5)); mo[b] = {"rotation": [0, 0, f"34 * (1 - {up(t0, t0 + 0.45)}) + 24 * (1 - {g_})"], "scale": [f"math.max(0.001, {up(t0, t0 + 0.25)} * ({g_} > 0.12 ? 1 : 0))", f"math.max(0.01, {up(t0, t0 + 0.45, 0.16)} * {g_})", f"math.max(0.001, {up(t0, t0 + 0.3)} * ({g_} > 0.12 ? 1 : 0))"]}
        mo[lip] = {"rotation": [0, 0, f"46 * (1 - {up(t0 + 0.12, t0 + 0.7)}) + 20 * (1 - {gone(0.7, 1.35)})"]}
        F_ = bone(f"froth{i}", Y, (0, 0, 0))                                            # what is left as it falls: patches of foam sliding out ahead of it
        for q in range(5): a_ = rnd.uniform(-19, 13); r_ = 35 + q * 3.4; hoop(F_, (0, 0.5, 0), r_, rnd.uniform(0.8, 1.7), 0.6, "foam" if q % 3 else "ice", 4, a_, a_ + rnd.uniform(8, 17), taper=True)
        mo[F_] = {"scale": [f"math.max(0.01, {up(0.35, 1.0)})", f"math.max(0.01, {up(0.35, 0.6)} * {gone(1.0, 1.55)})", f"math.max(0.01, {up(0.35, 1.0)})"]}
    G = bone("sheet", "root", (0, 0, 0))                                                 # the water it runs out over: one sheet, dark within, breaking into arcs of foam at its edge
    I_ = bone("pool", "root", (0, 0, 0)); [hoop(I_, (0, 0.3 + 0.12 * q, 0), 3.0 + 4.0 * q, 6.4, 0.6, "mid", 24 + 4 * q) for q in range(5)]; hoop(G, (0, 0.55, 0), 21.0, 6, 0.8, "light", 34, phase=6); hoop(G, (0, 0.6, 0), 24, 2.0, 0.9, "wet", 28)
    for k in range(9): a = k * 40; hoop(G, (0, 0.8, 0), 25.6 + (k % 3) * 0.7, 2.6, 0.9, "foam", 6, a, a + 28 + (k * 5 % 3) * 4, taper=True); hoop(G, (0, 0.9, 0), 21.6 + (k % 2) * 1.2, 1.3, 0.8, "ice", 4, a + 14, a + 34, taper=True)
    mo[G] = {"scale": [f"math.max(0.01, {up(0, 1.1)} * 1.75)", f"math.max(0.01, {gone(0.6, 1.15)})", f"math.max(0.01, {up(0, 1.1)} * 1.75)"], "rotation": [0, f"-{T} * 40", 0]}; z = f"math.max(0.01, {up(0, 1.1)} * 1.75 * {gone(0.5, 0.86)})"; mo[I_] = {"scale": [z, z, z], "rotation": mo[G]["rotation"]}
    return mo

import phoenix3d as PH
def _fire_feather(b, root, d, wide, L, w, first=1.6, last=5.0, curl=0.0, bend=-4.0, layers=3):
    """One of the Vermilion Bird's own flight feathers (tools/phoenix3d.py): three tongues lying one on another - the vane, a shorter covert on it, a short hot one at the quill."""
    d, wide = D.unit(d), D.unit(wide); n_ = np.cross(d, wide)
    PH.feather(b, root, d, wide, L, w, first=first, last=last, n=8, curl=curl, bend=bend, t=1.0)
    PH.chain(b, np.asarray(root, float), d, wide, [w * k for k in (0.2, 0.17, 0.13, 0.08)], (2.6, 2.4, 2.1, 1.8), (L * 0.2, L * 0.2, L * 0.18, L * 0.15), curl * 2, bend * 2, ("core", "core", "gold", "gold"))      # (the quill, yellow with heat)
    if layers > 1: PH.feather(b, np.asarray(root, float) - n_ * 1.1 + wide * w * 0.12, d + wide * 0.05, wide, L * 0.62, w * 0.84, first=max(1.0, first - 0.3), last=last - 0.5, n=6, curl=curl - 2, bend=bend, t=1.0)
    if layers > 2: PH.feather(b, np.asarray(root, float) - n_ * 2.1 - wide * w * 0.1, d - wide * 0.05, wide, L * 0.34, w * 0.7, first=0.2, last=2.4, n=5, curl=curl + 2, bend=bend, t=1.0)
def _embers(mo, n, r0, dr, rise, t0=0.02, t1=1.5, seed=0):
    """Embers leaving the flames: small square sparks, in the bird's amber and flame."""
    for k in range(n):
        a = k * 137.5 + seed; r = r0 + k * dr; p = np.array([math.cos(math.radians(a)) * r, 4, math.sin(math.radians(a)) * r]); b = bone(f"ember{k}", "root", p); s_ = 1.0 + k % 3 * 0.55; box(b, p, (s_,) * 3, yaw(45) @ pitch(45), ("core", "gold", "amber")[k % 3])
        mo[b] = {"position": [f"math.sin({T} * 300 + {k * 60}) * 3", f"{up(t0 * k, t1)} * {rise + (k * 13) % 30}", f"math.cos({T} * 260 + {k * 40}) * 3"], "scale": f"math.max(0.001, {up(t0 * k, t0 * k + 0.2)} * {gone(t1 - 0.5, t1)})"}

def _wing(b_of, shoulder, elbow, hand, back, n, L, w, rnd, first=1.3):
    """A wing of the Vermilion Bird: its bone from shoulder to hand, and `n` flight feathers off it, trailing along `back` by the
    shoulder and turning, one by one, to run on past the hand; every feather clear of the next, longest two thirds of the way
    along. b_of(u): the bone (of the model) that carries it at u."""
    P = D.spline([shoulder, elbow, hand], 15); back = D.unit(back)
    for k in range(14):
        d = P[k + 1] - P[k]; q = 6.4 - 3.6 * k / 13; up_ = np.cross(D.unit(d), back); F = frame_of(d, back)
        box(b_of(k / 13), (P[k] + P[k + 1]) / 2, (q, q * 0.8, np.linalg.norm(d) * 1.25), F, "amber" if k < 9 else "flame"); box(b_of(k / 13), (P[k] + P[k + 1]) / 2, (q * 0.34, q * 0.95, np.linalg.norm(d) * 1.2), F, "gold" if k < 10 else "amber")
    for i in range(n):
        u = i / (n - 1); p_ = P[min(14, int(round(u * 14)))]; out = D.unit(P[min(14, int(u * 14) + 1)] - P[max(0, int(u * 14) - 1)]); z = u ** 1.7
        d = D.unit(back * (1 - z) + out * (0.12 + 1.15 * z)); wide = out - (out @ d) * d if z < 0.8 else -back - (-back @ d) * d; l = L * (0.6 + 0.62 * math.sin(math.pi * min(1, 0.12 + 0.68 * u))) * float(rnd.uniform(0.94, 1.06))
        _fire_feather(b_of(u), p_, d, wide, l, w * (1 - 0.2 * u), first=first + 0.35 * u, curl=2.2, bend=3.2)
    for i in range(5): u = 0.1 + 0.2 * i; p_ = P[int(u * 14)]; PH.feather(b_of(u), p_, np.array([0, 1.0, 0]) - back * -0.5, D.unit(P[-1] - P[0]), float(rnd.uniform(9, 14)), 3.2, first=1.0, last=4.6, n=5, curl=float(rnd.uniform(-8, 8)), bend=float(rnd.uniform(-8, 8)), t=0.9)

@model("ember_plumes", 1.6, PH.MATS, lit=PH.LIT)
def ember_plumes():
    """Two great wings of the Vermilion Bird open out of the ground, wide apart, as of the bird itself rising, and beat once; there is
    air between them all, and nothing in the middle but a low bright turn of feathers and a few embers."""
    mo = {}; rnd = np.random.default_rng(6); bone("root", None, (0, 0, 0)); N = 4
    for i in range(N):
        a = (210, 330, 160, 20)[i]; Y = bone(f"turn{i}", "root", (0, 0, 0)); mo[Y] = {"rotation": [0, f"{a - 14} + 18 * {up(0, 0.9)}", 0], "scale": f"0.8 + 0.4 * {up(0.1, 1.4)}"}; t0 = 0.1 * i
        z_ = 1.0 if i < 2 else 0.62; A_, E_, H_ = np.array([9.0, 1.0, 0.0]), np.array([9 + 16 * z_, 30.0 * z_, -6.0]), np.array([9 + 41 * z_, 52.0 * z_, 2.0]); s_ = bone(f"wing{i}", Y, A_); h_ = bone(f"hand{i}", s_, E_)
        _wing(lambda u: s_ if u < 0.5 else h_, A_, E_, H_, (0.62, -0.52, 0.5), 17 if i < 2 else 11, 37 * z_, 8.2 * z_ ** 0.5, rnd)
        op = up(t0, t0 + 0.42); mo[s_] = {"rotation": [f"-20 * (1 - {op}) + 9 * math.sin({T} * 330 - 40)", f"-30 * (1 - {op})", f"-(34 * (1 - {op}) + (7 - 8 * math.sin(math.clamp(({T} - {0.34 + 0.13 * i:.2f}) / 0.8, 0, 1) * 180)))"], "scale": f"math.max(0.001, {up(t0, t0 + 0.34, 0.1)} * {gone(1.05, 1.52)})"}
        mo[h_] = {"rotation": [f"8 * math.sin({T} * 330 - 90)", f"-18 * (1 - {up(t0 + 0.1, t0 + 0.55)})", f"13 * math.sin(math.clamp(({T} - 0.42) / 0.8, 0, 1) * 360)"]}
    G = bone("wheel", "root", (0, 0, 0))
    for k in range(18): u = circle(k * 20); t_ = np.cross(u, [0, 1, 0]); _fire_feather(G, u * 9 + [0, 1.0, 0], u * 0.62 + t_ * 0.8, t_, 30 if k % 2 else 36, 6.2, first=1.0, curl=-7, bend=0, layers=2)
    z = f"math.max(0.01, {up(0, 0.3)} * (0.95 + 1.15 * math.clamp(({T} - 0.1) / 1.2, 0, 1)) * {gone(1.0, 1.5)})"; mo[G] = {"rotation": [0, f"-{T} * 210", 0], "scale": [z, 1, z]}
    _embers(mo, 16, 12, 2.4, 40)
    return mo

@model("tiger_fangs", 1.5, {
    "root": ((116, 104, 122), (142, 130, 146), (170, 158, 170), (196, 186, 192), (222, 214, 214)), "ivory": ((184, 176, 168), (208, 201, 190), (232, 227, 214), (246, 243, 232), (255, 254, 246)),
    "tip": ((214, 218, 226), (232, 235, 240), (248, 250, 252), (255, 255, 255), (255, 255, 255)), "glow": ((120, 200, 255), (160, 220, 255), (200, 238, 255), (232, 250, 255), (255, 255, 255)),
    "gum": ((26, 20, 32), (38, 30, 46), (54, 44, 62), (76, 64, 86), (104, 90, 114)), "rock": ((44, 46, 58), (60, 62, 76), (80, 82, 98), (104, 106, 122), (134, 136, 152))}, lit=("glow",), pale=("ivory", "tip"))
def tiger_fangs():
    """Two jaws closing on the ground: great curved fangs driven up all round, that lean in and bite, and go down again."""
    mo = {}; rnd = np.random.default_rng(8); bone("root", None, (0, 0, 0))
    def fang(b, root, L, w):
        N = 12; d = D.unit([0.66, 1, 0.16]); p = np.array(root, float)
        for k in range(N):
            f = k / (N - 1); d = D.unit(d + np.array([-0.135 * (0.45 + 0.9 * min(f, 0.52)), 0, -0.012])); l = L / N * (1.2 - 0.4 * f); ww = w * max(0.05, 1 - ((k + 0.35) / (N - 0.1)) ** 1.35) * (1 - 0.1 * f); c = p + d * l / 2; Fm = frame_of(d, (0, 0, 1)); m = "root" if k < 2 else "ivory" if k < 10 else "tip"
            for fw, fh in ((1.0, 0.56), (0.86, 0.84), (0.6, 1.02)): box(b, c, (ww * fw, ww * 1.14 * fh, l * (1.36 if k < N - 3 else 1.15)), Fm, m)      # (eight-sided, each length well into the next: nothing shows between them)
            out = Fm[:, 1] * (1 if Fm[0, 1] > 0 else -1)
            if 1 < k < 11: box(b, c + out * ww * 0.56, (max(0.35, ww * 0.16), 0.6, l * 1.36), Fm, "tip"); box(b, c - out * ww * 0.55, (max(0.3, ww * 0.12), 0.6, l * 1.36), Fm, "glow")      # one bright ridge down its back, a cold line down the inner edge
            if 0 < k < 9: [box(b, c + np.array([0, 0, z_ * ww * 0.5]) + out * ww * 0.12, (ww * 0.1, 0.5, l * 1.36), Fm @ roll(90), "root") for z_ in (-1, 1)]
            p = p + d * l
    def heap(b, root, w):
        for q in range(7): a = q * 51 + rnd.uniform(-9, 9); u = circle(a); r_ = rnd.uniform(0.75, 1.2); box(b, np.array(root) + u * w * 0.82 + [0, 2.2, 0], (3.8 * r_, 3.2 * r_, 3.4 * r_), frame_of(D.unit(u + [0, 0.9, 0]), (0, 1, 0.3)), "rock")
        hoop(b, np.array(root) + [0, 3.4, 0], w * 0.6, 2.0, 2.4, "gum", 10)
    for j, (n, r, L, w, t0) in enumerate(((7, 31, 40, 9.6, 0.05), (5, 15, 23, 6.4, 0.0))):
        for i in range(n):
            a = 360 * i / n + j * 26; Y = bone(f"turn{j}_{i}", "root", (0, 0, 0)); mo[Y] = {"rotation": [0, a, 0]}; s = 1 + 0.12 * ((i * 5) % 3 - 1); h = bone(f"heap{j}_{i}", Y, (r, -1, 0)); heap(h, (r, -2, 0), w); sink = bone(f"rise{j}_{i}", Y, (r, -2, 0)); b = bone(f"fang{j}_{i}", sink, (r, -2, 0)); fang(b, (r, -4, 0), L * s, w * s); t = t0 + 0.02 * i; g_ = gone(0.9 + 0.012 * i, 1.2 + 0.012 * i)
            mo[sink] = {"position": [0, f"-{L * s + 8:.1f} * (1 - {up(t, t + 0.2, 0.12)} * {g_})", 0], "scale": f"math.max(0.001, {up(t, t + 0.04)} * ({T} > {1.19 + 0.012 * i:.2f} ? 0 : 1))"}
            # thrown out wide as it comes, drawn back a little, then the bite: all of them in together, and a shudder
            mo[b] = {"rotation": [0, 0, f"-16 * {up(t, t + 0.24)} * (1 - {up(0.62, 0.78)}) + 15 * {up(0.62, 0.78, 0.35)} + math.sin({T} * 2600) * 1.5 * {gone(0.72, 0.98)} * {up(0.7, 0.74)}"]}
            mo[h] = {"scale": [f"math.max(0.01, {up(t, t + 0.12, 0.3)} * {gone(1.15, 1.48)})", f"math.max(0.01, {up(t, t + 0.16, 0.5)} * {gone(1.05, 1.48)})", f"math.max(0.01, {up(t, t + 0.12, 0.3)} * {gone(1.15, 1.48)})"]}
    G = bone("gouge", "root", (0, 0, 0))                                                 # the ground raked, three and three
    for i in range(5):
        for q in (-1, 0, 1):
            a = i * 72 + 30; u, s_ = circle(a), circle(a + 90); L = 34 - 6 * abs(q)
            for k in range(7): f = k / 6; w_ = math.sin(math.pi * (0.14 + 0.82 * f)); c = u * (6 + L * (k + 0.5) / 7) + s_ * (q * 4.4 + 2.6 * math.sin(f * 2.2)); box(G, c + [0, 0.45, 0], (2.8 * w_, 0.7, L / 7 * 1.3), frame_of(u, s_), "gum"); box(G, c + [0, 0.75, 0], (1.0 * w_, 0.7, L / 7 * 1.3), frame_of(u, s_), "glow")
    mo[G] = {"scale": [f"math.max(0.01, {up(0, 0.22)})", f"math.max(0.01, {gone(0.7, 1.4)})", f"math.max(0.01, {up(0, 0.22)})"]}
    return mo

# ---------------------------------------------------------------- how the beasts come: the tiger's rift, the phoenix's whirl of fire
CLAW = {"ink": ((4, 6, 14), (8, 10, 20), (14, 18, 32), (24, 30, 50), (40, 48, 76)), "void": ((2, 3, 10), (4, 6, 18), (7, 11, 30), (12, 20, 48), (20, 34, 74)), "deep": ((14, 28, 84), (22, 44, 118), (34, 66, 156), (54, 98, 196), (92, 144, 230)),
        "steel": ((92, 112, 146), (124, 146, 180), (164, 184, 212), (204, 218, 236), (240, 246, 255)), "ice": ((92, 176, 246), (126, 200, 252), (164, 222, 255), (204, 238, 255), (236, 250, 255)), "white": ((214, 232, 255), (234, 244, 255), (248, 252, 255), (255, 255, 255), (255, 255, 255))}
@model("tiger_rift", 1.7, CLAW, lit=("ice", "white", "deep", "void"))
def tiger_rift():
    """Three wounds torn in the air by a paw the size of a house. The night inside them is deep; their lips stand out towards you, burning white."""
    mo = {}; rnd = np.random.default_rng(12); C = np.array([0, 40.0, 0]); bone("root", None, C)
    for i, (x, L, off, W, t0) in enumerate(((-34, 78, -4, 12, 0.07), (0, 100, 3, 15, 0.0), (46, 74, -5, 11, 0.14))):
        b = bone(f"gash{i}", "root", C + [x, L * 0.44, 0], (0, 0, -20)); N = 25; jg = [0.55 + 0.9 * rnd.random() for _ in range(2 * N + 2)]; bow = lambda f: 17.0 * math.sin(math.pi * f) * W / 15; half = lambda f: W / 2 * max(0.0, math.sin(math.pi * f ** 0.86)) ** 1.35; P = lambda f, sg, z: C + [x + bow(f) + sg * half(f), off + (0.5 - f) * L, z]
        for k in range(N):
            f0, f1 = k / N, (k + 1) / N; f = (f0 + f1) / 2; h = L / N * 1.15; w = half(f) * 2; c = P(f, 0, 0)
            if w > 0.8: 
                [box(b, c + [(1.5 - q_) * 0.03 * w, 0, 3.6 + 2.0 * q_], (w * (0.9 - 0.17 * q_), h * 1.02, 2.9), I3, ("deep", "void", "void", "ink")[q_] if q_ else "void") for q_ in range(4)]; box(b, c + [-0.34 * w, 0, 1.9], (w * 0.17, h, 0.7), I3, "deep"); box(b, c + [-0.2 * w, 0, 2.05], (w * 0.12, h, 0.5), I3, "ink"); box(b, c + [0.38 * w, 0, 3.4], (w * 0.12, h, 0.7), I3, "deep")
                if k % 3 == 1: box(b, c + [w * rnd.uniform(-0.25, 0.25), 0, 3.0], (0.7, rnd.uniform(1.0, 5.5), 0.6), roll(-14), "ice" if k % 2 else "white")
            for sg in (1, -1):
                a0, a1 = P(f0, sg, 0), P(f1, sg, 0); d = a1 - a0; ln = np.linalg.norm(d) * 1.2; m = (a0 + a1) / 2; g = min(1.0, w / 6 + 0.12); Fm = frame_of(d, (1, 0, 0)); jag = jg[2 * k + (sg > 0)]; m = m + [sg * (jag - 1) * 1.5 * g, 0, -(jag - 1) * 1.6]
                box(b, m + [0, 0, 2.6], (1.6 * g, 5.0, ln), Fm, "deep")                         # the wall going in
                box(b, m + [sg * 0.5 * g, 0, 0.2], (2.4 * g * jag, 3.4, ln), Fm, "ice"); box(b, m + [sg * 0.2 * g, 0, -1.7], (1.3 * g, 1.8, ln), Fm, "white"); box(b, m + [sg * 1.7 * g, 0, 1.6], (1.5 * g * jag, 2.2, ln), Fm, "ink")
        for q in range(6):                                                              # flaps of the torn lip, broad at the root, bent out at you
            f = 0.16 + 0.125 * q + 0.02 * i; sg = 1 if q % 2 else -1; r0 = P(f, sg, 0.5); chain(b, r0, (sg * 0.75, -0.45, -0.75), D.unit(P(f + 0.05, sg, 0) - P(f, sg, 0)), (6.5, 4.8, 2.8, 1.0), (1.5, 1.3, 1.0, 0.7), (2.8, 2.6, 2.4, 2.2), -14 * sg, 0, ("ice", "ice", "white", "white"))
        for q in range(4):                                                              # slivers peeling off the lip, lying almost along it, long and needle-thin
            f = 0.24 + 0.15 * q + 0.03 * i; sg = 1 if (q + i) % 2 else -1; r0 = P(f, sg, -1.0); t_ = D.unit(P(f + 0.05, sg, 0) - P(f, sg, 0)); l2 = L * rnd.uniform(0.16, 0.26); chain(b, r0 - t_ * 2, t_ + np.array([sg * 0.2, 0, -0.22]), (0, 0, 1), (2.0, 1.7, 1.1, 0.5), (1.2, 1.0, 0.8, 0.5), (l2 * 0.3, l2 * 0.3, l2 * 0.25, l2 * 0.2), 0, 0, ("ice", "white", "white", "white"))
        # ripped from the top down; it stands a hair's breadth open, then is burst wide; at the end it zips shut from both sides
        mo[b] = {"scale": [f"math.max(0.01, (0.16 + 0.84 * {up(0.3 + t0 * 0.5, 0.46 + t0 * 0.5, 0.5)} + 0.11 * math.sin({T} * 480 + {i * 90})) * {gone(1.2 + t0, 1.5)})", f"math.max(0.01, {up(t0, t0 + 0.13)} * (0.8 + 0.2 * {gone(1.22, 1.6)}))", f"0.4 + 0.6 * {up(0.3, 0.45)}"]}
    for k in range(26):                                                                 # splinters blown out at you as it bursts
        a = k * 137.5; w_ = bone(f"way{k}", "root", C); mo[w_] = {"rotation": [0, 0, f"{a % 360:.1f}"]}; r = 6 + k * 0.9; p = C + [0, r, -2]; b = bone(f"shard{k}", w_, p); s_ = rnd.uniform(2.0, 4.6); chain(b, p, (0, 1, 0), (1, 0, 0), (s_ * 0.55, s_ * 0.42, s_ * 0.2), (0.9, 0.8, 0.6), (s_ * 0.8, s_ * 0.8, s_ * 0.7), 0, 0, ("steel", "steel", "white") if k % 3 else ("deep", "ice", "white"))
        go = up(0.33, 1.25); mo[b] = {"position": [0, f"{rnd.uniform(16, 48):.1f} * {go}", f"-{rnd.uniform(14, 52):.1f} * {go}"], "rotation": [f"{T} * {200 + k * 27}", f"{T} * {120 + k * 13}", 0], "scale": f"math.max(0.001, {up(0.32, 0.4)} * {gone(0.75, 1.45)})"}
    return mo

@model("tiger_swipe", 0.95, CLAW, lit=("ice", "white", "deep"))
def tiger_swipe():
    """One swipe of the paw, wrapped round whoever makes it: three gashes hung in the air at three heights, each a blade of
    light with a back of black steel, thick in the middle and running out to a needle, a talon tearing each one open."""
    mo = {}; rnd = np.random.default_rng(21); bone("root", None, (0, 0, 0)); A0, A1, SEG, PER = 168.0, 12.0, 11, 3          # (from their left, round the front, to their right; 90 is straight ahead: -z)
    pt = lambda a, r, y: np.array([math.cos(math.radians(a)) * r * -1, y, -math.sin(math.radians(a)) * r])
    for i, (y0, r, a0, a1, W, t0) in enumerate(((12.5, 41, A0 - 12, A1 + 16, 6.4, 0.03), (0.0, 46, A0, A1, 8.6, 0.0), (-12.5, 41, A0 - 10, A1 + 20, 6.2, 0.055))):
        way = lambda f: a0 + (a1 - a0) * f; yy = lambda f: y0 * (1.12 - 0.42 * f) + 2.4 * math.sin(math.pi * f); wide = lambda f: W * math.sin(math.pi * min(1, max(0, f)) ** 0.8) ** 1.1 + 0.15; Nn = SEG * PER
        for g in range(SEG):
            fm = (g + 0.5) / SEG; pv = pt(way(fm), r, yy(fm)); b = bone(f"g{i}_{g}", "root", pv)
            for k in range(g * PER, (g + 1) * PER):
                f0, f1 = k / Nn, (k + 1) / Nn; f = (f0 + f1) / 2; p, q = pt(way(f0), r, yy(f0)), pt(way(f1), r, yy(f1)); d = q - p; c = (p + q) / 2; ln = np.linalg.norm(d) * 1.22; out = D.unit(c * [1, 0, 1]); Fm = frame_of(d, (0, 1, 0)); w = wide(f); jag = 0.8 + 0.4 * rnd.random()
                box(b, c + out * w * 0.42, (w * 0.66, w * 0.5, ln), Fm, "ink"); box(b, c + out * w * 0.16, (w * 0.82, w * 0.46, ln), Fm, "deep"); box(b, c - out * w * 0.08, (w * 0.6, w * 0.44, ln), Fm, "ice"); box(b, c - out * w * 0.3, (w * 0.3, w * 0.42, ln), Fm, "white")
                box(b, c + out * w * 0.6, (w * 0.3, w * 0.3, ln), Fm, "steel")                                                        # (its back: a ridge of steel)
                if (k * (i + 3) + i * 2) % 8 == 3 and 0.12 < f < 0.8:                                          # hairline tears running alongside it, almost in line with it
                    sg = 1 if k % 2 else -1; l2 = rnd.uniform(5, 15); chain(b, c + np.array([0, sg * w * 0.42, 0]) + out * w * 0.1, -D.unit(d) + np.array([0, sg * 0.2, 0]) + out * 0.16, (0, 1, 0), (1.1, 0.9, 0.4), (0.8, 0.7, 0.4), (l2 * 0.4, l2 * 0.35, l2 * 0.25), 0, 0, ("ice", "white", "white"))
            # torn open one length after another as the talon passes; at the end it comes apart from where it began, each piece dropping away outward
            t = t0 + 0.13 * fm; e = 0.27 + 0.34 * fm + t0; ox, oz = (pv * [1, 0, 1] / r * 9)[[0, 2]]; slide = f"math.clamp(({T} - {t:.3f}) / 0.6, 0, 1)"; mo[b] = {"scale": [f"math.max(0.001, {up(t, t + 0.05)} * {gone(e, e + 0.24)})", f"math.max(0.001, (0.3 + 0.7 * {up(t, t + 0.11, 0.6)}) * {up(t, t + 0.03)} * {gone(e, e + 0.2)})", f"math.max(0.001, {up(t, t + 0.05)} * {gone(e, e + 0.24)})"], "position": [f"{slide} * {ox:.2f}", f"-(1 - {gone(e, e + 0.3)}) * {5 + (g * 7 % 5) * 2}", f"{slide} * {oz:.2f}"], "rotation": [0, 0, f"(1 - {gone(e, e + 0.3)}) * {(-1) ** g * (18 + g * 3)}"]}
        o = bone(f"talon{i}", "root", (0, 0, 0)); T_ = pt(90, r, yy(0.5)); cw = wide(0.5)                             # the point of the claw: a needle of white light running ahead of the tear
        chain(o, T_ + [13, 0, 1.6], (-1, 0, 0.0), (0, 1, 0), (cw * 0.5, cw * 0.42, cw * 0.3, cw * 0.16, 0.4), (cw * 0.5, cw * 0.42, cw * 0.3, cw * 0.16, 0.4), (4, 4, 4, 4, 4), 0, -4, ("ice", "white", "white", "white", "white"))
        go = f"math.clamp(({T} - {t0:.3f}) / 0.15, 0, 1)"; mo[o] = {"rotation": [0, f"{90 - a0:.1f} + {go} * {a0 - a1:.1f}", 0], "scale": f"math.max(0.001, {up(t0, t0 + 0.03)} * {gone(t0 + 0.12, t0 + 0.17)})"}
    return mo

# ---- what the White Tiger's axe does to the ground it comes down on (tiger.js; the axe itself: tools/tigeraxe.py)
AXE = {"ink": ((8, 9, 18), (14, 16, 28), (22, 25, 40), (34, 38, 58), (50, 56, 80)), "steel": ((96, 108, 138), (126, 140, 170), (162, 176, 202), (198, 210, 228), (232, 240, 250)), "white": ((206, 214, 230), (226, 232, 242), (242, 245, 250), (252, 253, 255), (255, 255, 255)),
       "gold": ((156, 96, 24), (190, 124, 34), (222, 158, 52), (244, 194, 88), (255, 228, 150)), "glow": ((255, 196, 84), (255, 214, 116), (255, 230, 156), (255, 243, 200), (255, 252, 236)), "wood": ((44, 32, 34), (60, 44, 44), (80, 58, 54), (102, 76, 66), (128, 98, 82)),
       "rock": ((40, 44, 62), (58, 63, 84), (80, 86, 110), (106, 112, 138), (140, 146, 172)), "pale": ((104, 110, 136), (132, 139, 164), (162, 169, 192), (190, 196, 214), (218, 222, 234))}
@model("tiger_fissure", 2.3, AXE, lit=("glow", "white", "gold"))
def tiger_fissure():
    """The ground split along the way the axe fell: a black rent with gold fire in it running out from the blade, slabs heaved up and tilted off either lip, and out of it, two by two, the tiger's fangs in stone."""
    mo = {}; rnd = np.random.default_rng(31); bone("root", None, (0, 0, 0)); N = 20; zig = lambda k: 3.4 * math.sin(k * 2.4) + 1.6 * math.sin(k * 5.1); P = lambda k: np.array([zig(k), 0.0, 14 - 7.4 * k])
    for k in range(N):
        f = k / (N - 1); a, b_ = P(k), P(k + 1); d = b_ - a; c = (a + b_) / 2; ln = np.linalg.norm(d) * 1.16; Fz = frame_of(d, (1, 0, 0)); w = 9.0 * math.sin(math.pi * (0.18 + 0.8 * f)) ** 0.8 + 1.0; t = 0.018 * k; b = bone(f"rent{k}", "root", c)
        box(b, c + [0, 0.35, 0], (w, 0.7, ln), Fz, "ink"); box(b, c + [0, 0.6, 0], (w * 0.46, 0.8, ln), Fz, "gold"); box(b, c + [0, 0.8, 0], (w * 0.2, 0.9, ln), Fz, "glow"); mo[b] = {"scale": [f"math.max(0.001, {up(t, t + 0.16, 0.4)})", 1, f"math.max(0.001, {up(t, t + 0.08)})"]}
        for sg in (1, -1):                                                                   # the slabs, heaved up
            h = (10 + 9 * math.sin(math.pi * min(1, f * 1.1))) * rnd.uniform(0.6, 1.25); q = c + np.array([sg * (w * 0.5 + 3.5), 0, rnd.uniform(-2, 2)]); s_ = bone(f"slab{k}{'L' if sg > 0 else 'R'}", "root", q + [sg * 4, 0, 0]); R = yaw(rnd.uniform(-24, 24)) @ roll(-sg * rnd.uniform(24, 46)) @ pitch(rnd.uniform(-12, 12))
            box(s_, q + [0, h * 0.28, 0], (4.4, h, 8.4), R, "rock"); box(s_, q + R @ np.array([-sg * 0.7, h * 0.5 + 0.2, 0]) + [0, h * 0.28, 0], (4.0, 1.4, 7.8), R, "pale"); box(s_, q + R @ np.array([-sg * 2.3, 0, 0]) + [0, h * 0.28, 0], (0.6, h * 0.8, 1.2), R, "gold"); (k % 2) and box(s_, q + [sg * 7, 1.6, 3], (4.6, 4.2, 4.6), yaw(30 * k) @ pitch(24), "rock")
            z = f"math.clamp(({T} - {t:.3f}) / 0.3, 0, 1)"; mo[s_] = {"position": [0, f"-18 + 18 * {up(t, t + 0.16, 0.5)}", 0], "rotation": [0, 0, f"{sg * 26} * (1 - {up(t, t + 0.2, 0.3)})"]}
        if k % 3 == 1 and k > 2:                                                             # the fangs
            for sg in (1, -1):
                ln_ = (26 + 26 * math.sin(math.pi * f) ** 1.2) * rnd.uniform(0.9, 1.1); q = c + np.array([sg * (w * 0.5 + 5), -4, 0]); g = bone(f"fang{k}{'L' if sg > 0 else 'R'}", "root", q); W = np.array([10.5, 9.4, 7.8, 5.8, 3.8, 1.6]) * ln_ / 48
                chain(g, q, (sg * 0.5, 1, -0.22), (-sg, 0, 0), W, W * 0.86, np.array([0.24, 0.22, 0.2, 0.17, 0.14, 0.1]) * ln_ * 1.1, 11, 0, ("rock", "rock", "pale", "steel", "white", "glow")); chain(g, q + [0, ln_ * 0.05, 0.0], (sg * 0.5, 1, -0.22), (-sg, 0, 0), W * 0.3, W * 0.98, np.array([0.24, 0.22, 0.2, 0.14]) * ln_, 11, 0, ("gold", "gold", "glow", "glow"))
                mo[g] = {"position": [0, f"-{ln_ * 1.1:.1f} * (1 - {up(t + 0.05, t + 0.2, 0.22)})", 0]}
    return mo

@model("ember_vortex", 1.9, PH.MATS, lit=PH.LIT)
def ember_vortex():
    """Two wings of the Vermilion Bird climbing round one another, wide enough apart to stand in: each three quarters of a turn from the
    ground to its open hand, its feathers streaming out behind and down, clear of the other wing; two tail plumes
    wind up between them, thin, and a low wheel of feathers turns at the foot."""
    mo = {}; rnd = np.random.default_rng(13); bone("root", None, (0, 0, 0)); HT = 92.0; ST = 6
    Rf = lambda f: 25 - 6 * math.sin(math.pi * min(1, f / 0.7)) + 13 * f ** 2
    par = "root"; st = []
    for k in range(ST): par = bone(f"storey{k}", par, (0, HT * k / ST, 0)); st.append(par); mo[par] = {"rotation": [f"math.sin({T} * 250 - {k * 50}) * {0.8 + k * 0.6}", 0, f"math.cos({T} * 220 - {k * 45}) * {0.8 + k * 0.6}"]}
    W = [bone(f"whirl{k}", st[k], (0, HT * k / ST, 0)) for k in range(ST)]; C = [bone(f"heart{k}", st[k], (0, HT * k / ST, 0)) for k in range(ST)]; at = lambda B, y: B[max(0, min(ST - 1, int(y / HT * ST)))]
    for i in range(2):
        NP = 30; P = [circle(180 * i + (255 if i else 215) * k / NP) * Rf(k / NP) * (1.1 + 0.25 * (k / NP)) + [0, 3 + HT * (0.76 if i else 0.88) * (k / NP) ** 1.15, 0] for k in range(NP + 1)]
        for k in range(NP):
            f = k / (NP - 1); d = P[k + 1] - P[k]; c = (P[k] + P[k + 1]) / 2; b = at(W, c[1]); t_ = D.unit(d); out = D.unit(c * [1, 0, 1]); w = 6.6 - 3.0 * f; F = frame_of(d, out)
            box(b, c, (w, w * 0.75, np.linalg.norm(d) * 1.25), F, "amber" if f < 0.75 else "flame"); box(b, c, (w * 0.4, w * 0.95, np.linalg.norm(d) * 1.2), F, "gold" if f < 0.8 else "amber")
            if k % 2 == 1 or k > 20:                                          # the vane: feather by feather, all lying one way - back, out, and down off the bone - so that it is one wing, and the other half a turn off, clear of it
                dd = -t_ * (0.95 - 0.5 * f ** 2) + out * (0.5 + 0.35 * f) + np.array([0, -0.5 + 0.95 * f ** 1.6, 0]); up_ = np.array([0, 1.0, 0]); _fire_feather(b, c, dd, up_ - (up_ @ D.unit(dd)) * D.unit(dd), (20 + 24 * f ** 0.8) * float(rnd.uniform(0.95, 1.06)), 7.6, first=1.1 + 0.7 * f, curl=-2, bend=5)
        tip = P[-1]; tb = at(W, tip[1]); t_ = D.unit(P[-1] - P[-2]); out = D.unit(tip * [1, 0, 1])
        for j_ in range(6): q = j_ / 5; th = math.radians(-24 + 112 * q); dd = t_ * math.cos(th) + np.array([0, 0.9, 0]) * math.sin(th) + out * 0.45; _fire_feather(tb, tip - t_ * 14 * q, dd, np.cross(dd, out), (30, 46, 56, 44, 34, 22)[j_], 7.0, first=1.5, curl=2, bend=-4)
    for i in range(2):
        path = [circle(180 * i + 90 + 270 * f) * (6 + 4 * f) + [0, 3 + HT * 0.4 * f, 0] for f in np.linspace(0, 1, 23)]
        for k in range(22):
            f = k / 21; d = path[k + 1] - path[k]; c = (path[k] + path[k + 1]) / 2; w = 5.2 * math.sin(math.pi * min(1, 0.2 + 0.78 * f)) + 0.8; o = D.unit(c * [1, 0, 1]); F = frame_of(d, np.cross(o, d)); m = min(5, int(0.4 + 4.8 * f)); box(at(C, c[1]), c, (w, 1.2, np.linalg.norm(d) * 1.24), F, PH.RAMP[m]); box(at(C, c[1]), c, (w * 0.34, 1.9, np.linalg.norm(d) * 1.2), F, PH.RAMP[max(0, m - 1)])
    G = bone("hearth", "root", (0, 0, 0))
    for k in range(10): u = circle(k * 36); t_ = np.cross(u, [0, 1, 0]); _fire_feather(G, u * 14 + [0, 1.0, 0], u * 0.55 + t_ * 0.85, t_, 28 if k % 2 else 22, 6.0, first=1.0, curl=-8, bend=0, layers=2)
    mo[G] = {"rotation": [0, f"-{T} * 240", 0], "scale": f"math.max(0.001, {up(0, 0.3, 0.2)} * {gone(1.0, 1.4)})"}
    for k in range(ST):
        t1 = 1.5; z_ = gone(t1, t1 + 0.3); th = f"math.max(0.001, {up(0.06 * k, 0.06 * k + 0.35, 0.12)} * {z_})"
        for b, sp in ((W[k], 300), (C[k], 520)): mo[b] = {}; th = f"math.max(0.001, {up(0.03 * k, 0.03 * k + 0.35, 0.12)} * {gone(1.0 if sp > 400 else t1, 1.35 if sp > 400 else t1 + 0.3)})"; mo[b] = {"rotation": [0, f"-({T} * {sp})", 0], "scale": [th, f"math.max(0.001, {up(0.03 * k, 0.03 * k + 0.3)} * (1 + 0.5 * (1 - {z_})) * ({z_ if sp < 400 else gone(1.0, 1.35)} > 0.12 ? 1 : 0))", th]}
    _embers(mo, 16, 14, 1.6, 60, 0.03, 1.7)
    return mo

def _tongue(b, root, d, wide, L, w, first=0.0, last=5.0, curl=0.0, bend=0.0, n=8, t=1.2, heart=True):
    """A tongue of flame drawn like a brush stroke: swelling a third of the way out, then to a hair's point, its bend tightening
    toward the tip; a paler, narrower heart lies on both its faces, two steps hotter than the flame round it."""
    d, wide = D.unit(d), np.asarray(wide, float); u = np.linspace(0, 1, n); sh = np.interp(u, [0, 0.3, 0.6, 0.85, 1], [0.62, 1.0, 0.72, 0.34, 0.1]); ln = np.interp(u, [0, 0.5, 1], [1.15, 1.0, 0.8]); ln = ln / ln.sum() * L * 1.24
    pick = lambda q, hot: PH.RAMP[max(0, min(5, int(round(first + (last - first) * q - hot))))]
    chain(b, root, d, wide, sh * w, np.linspace(t, t * 0.6, n), ln, curl / n, bend / n, tuple(pick(q, 0) for q in u))
    if heart: chain(b, root, d, wide, np.maximum(0.35, sh * w * 0.42), np.linspace(t, t * 0.6, n) + 0.55, ln, curl / n, bend / n, tuple(pick(q, 1.6) for q in u[:n - 1]) + (pick(1, 1.0),))

def _petal(b, root, d, wide, L, w, first=0.0, last=4.0, bend=-40.0, n=11):
    """A petal of flame: broad, cupped along its length in five strips (the middle one hot, the rims dark), falling outward faster toward its tip, which closes to a point."""
    d = D.unit(np.asarray(d, float)); wide = D.unit(np.asarray(wide, float) - (np.asarray(wide, float) @ d) * d); p = np.asarray(root, float); l = L / n
    for k in range(n):
        f = (k + 0.5) / n; a = math.radians(bend) * (f ** 1.8) * 2.8 / n; o = np.cross(d, wide); d = D.unit(d * math.cos(a) + o * math.sin(a)); o = np.cross(d, wide); c = p + d * l / 2; p = p + d * l; ww = w * float(np.interp(f, [0, 0.25, 0.5, 0.72, 0.9, 1], [0.34, 0.74, 1.0, 0.82, 0.4, 0.12])); m = first + (last - first) * f
        for j in (-2, -1, 0, 1, 2):
            if f > 0.88 and abs(j) == 2: continue
            tilt = math.radians(17 * j); w2 = wide * math.cos(tilt) + o * math.sin(tilt); q = c + wide * j * ww * 0.2 + o * (abs(j) ** 1.6) * ww * 0.045 - d * abs(j) * l * 0.22; box(b, q, (ww * 0.23, 1.5, l * 1.26), frame_of(d, w2), PH.RAMP[int(max(0, min(4, round(m + abs(j) * 0.75 - 0.4))))])

# ---- what the Vermilion Bird's own art is staged with (jujak.js): the wheel under it, the fire it goes up in
@model("ember_seal", 3.4, PH.MATS, lit=PH.LIT)
def ember_seal():
    """The wheel of the Vermilion Bird, laid on the ground: three rings of its plumes, each turning against the last, opening like a flower; the outermost are tongues of flame, long and short, swept over like a sun wheel's."""
    mo = {}; bone("root", None, (0, 0, 0))
    for q, (n, r, L, w, y, sp, lean) in enumerate(((14, 7, 27, 6.4, 2.6, 150, 0.55), (18, 24, 34, 9.0, 1.6, -80, 0.4), (22, 44, 54, 13.5, 0.7, 34, 0.3))):
        G = bone(f"ring{q}", "root", (0, 0, 0)); t = 0.14 * q; z = f"math.max(0.01, {up(t, t + 0.5, 0.12)} * (1 + 0.12 * (1 - {gone(2.6, 3.3)})))"; mo[G] = {"rotation": [0, f"{T} * {sp} + {60 if sp > 0 else -60} * {up(t, t + 0.7)}", 0], "scale": [z, f"math.max(0.01, {gone(2.7 - 0.15 * q, 3.3 - 0.1 * q)})", z]}
        for k in range(n):
            u = circle(360 * k / n); t_ = np.cross(u, [0, 1, 0]); p = u * r + [0, y, 0]; d = u + t_ * lean + [0, 0.05, 0]
            if q == 2:
                big = k % 2; _tongue(G, p, d, t_, L * (1.06 if big else 0.7), w * (1.0 if big else 0.74), first=0.8, last=4.6, curl=0, bend=-34 if big else -46, n=9, t=1.5)
                if big: _tongue(G, p + d * L * 0.3 + t_ * w * 0.3, d + t_ * 0.45, t_ - u * 0.4, L * 0.42, w * 0.34, first=1.8, last=5, bend=-30, n=6, t=1.2, heart=False); _tongue(G, p + d * L * 0.16 - t_ * w * 0.3, d - t_ * 0.1, t_, L * 0.34, w * 0.3, first=1.8, last=5, bend=-40, n=6, t=1.2, heart=False)      # (two lesser licks parting from it)
            else: _fire_feather(G, p, d, t_, L, w, first=0.4 + q * 0.7, curl=-6, bend=0.6, layers=2)
        hoop(G, (0, y + 0.5, 0), r, 2.2, 1.6, ("gold", "core", "amber"), 30)
    I_ = bone("coal", "root", (0, 0, 0)); disc(I_, (0, 0.9, 0), 6.5, 1.8, "core", 5); hoop(I_, (0, 1.2, 0), 8.6, 1.4, 1.6, "gold", 18); mo[I_] = {"scale": hold(0, 0.25, 2.5, 3.2)}
    _embers(mo, 26, 14, 2.4, 60, 0.05, 2.9)
    return mo

@model("ember_bloom", 2.6, PH.MATS, lit=PH.LIT)
def ember_bloom():
    """The fire it goes up in: a flower of flame thrown up ten blocks - ring within ring of great tongues, the inmost first and straight up, each ring after it lower and
    wider open - about a stem of three cords wound together, white-hot."""
    mo = {}; rnd = np.random.default_rng(23); bone("root", None, (0, 0, 0))
    for q, (n, r, L, w, lean, t0) in enumerate(((5, 7, 150, 40, 0.1, 0.0), (7, 14, 122, 42, 0.34, 0.06), (9, 21, 94, 38, 0.7, 0.12), (11, 28, 70, 31, 1.2, 0.18), (13, 34, 54, 25, 2.4, 0.24))):
        G = bone(f"whorl{q}", "root", (0, 0, 0)); mo[G] = {"rotation": [0, f"{(70, -46, 34, -26, 20)[q]} * {T}", 0]}
        for i in range(n):
            a = 360 * i / n + q * 17; u = circle(a); t_ = np.cross(u, [0, 1, 0]); root = u * r + [0, -5, 0]; b = bone(f"petal{q}_{i}", G, root); z = float(rnd.uniform(0.88, 1.1)); d = D.unit(u * lean + [0, 1, 0]); o = D.unit(u - (u @ d) * d)
            _petal(b, root, d, t_, L * z, w, first=-0.6 + 0.3 * q, last=3.4, bend=58 - 6 * q, n=11)
            for sg in (1, -1): _tongue(b, root + d * L * 0.24 * z + t_ * sg * w * 0.3, d + t_ * sg * 0.3, t_ - d * sg * 0.3, L * 0.42 * z, w * 0.2, first=1.0 + 0.3 * q, last=3.4, curl=sg * 26, bend=30, n=5, t=1.4, heart=False)      # (a lesser tongue lying off either side)
            t = t0 + 0.012 * (i * 5 % n); e1 = gone(1.45 - 0.06 * q, 2.35 - 0.08 * q); ax = np.cross(u, [0, 1, 0]); open_ = f"(-{26 if q else 6} * (1 - {up(t, t + 0.5, 0.1)}) + {10 + 5 * q} * {up(0.5, 2.3)} + 3 * math.sin({T} * 420 + {i * 70}))"
            mo[b] = {"rotation": [f"{-ax[0]:.3f} * {open_}", 0, f"{ax[2]:.3f} * {open_}"], "position": [0, f"{40 - 6 * q} * (1 - {e1})", 0], "scale": [f"math.max(0.001, {up(t, t + 0.3)} * {e1})", f"math.max(0.001, {up(t, t + 0.34, 0.16)} * (1 + 0.25 * (1 - {e1})))", f"math.max(0.001, {up(t, t + 0.3)} * {e1})"]}
    S_ = bone("stem", "root", (0, 0, 0)); mo[S_] = {"rotation": [0, f"-{T} * 540", 0], "scale": [f"math.max(0.001, {up(0, 0.2)} * {gone(0.9, 1.6)})", f"math.max(0.001, {up(0, 0.35, 0.1)})", f"math.max(0.001, {up(0, 0.2)} * {gone(0.9, 1.6)})"]}
    for i in range(3):
        P = [circle(120 * i + 400 * f) * (13 - 9 * f) + [0, 130 * f, 0] for f in np.linspace(0, 1, 23)]
        for k in range(22): d = P[k + 1] - P[k]; c = (P[k] + P[k + 1]) / 2; o = D.unit(c * [1, 0, 1]); ww = 8 - 5 * k / 21; box(S_, c, (ww, 2.4, np.linalg.norm(d) * 1.2), frame_of(d, np.cross(o, d)), PH.RAMP[min(3, k // 7)])
    _embers(mo, 30, 10, 1.6, 120, 0.02, 2.3)
    return mo

# The second style of the Vermilion Bird's fire (CFG.EMBER_STYLE "flame"): not wings but flame itself, white-gold at the heart.
@model("flame_plumes", 1.6, PH.MATS, lit=PH.LIT)
def flame_plumes():
    """Feathers of flame thrown up in two rings, a burning quill down each and barbs that lie close and even along it; between
    them thin tongues, and round the foot a wheel of fire turning."""
    mo = {}; rnd = np.random.default_rng(6); bone("root", None, (0, 0, 0))
    def plume(b, root, u, L, W, lean, big, hot=0.0):
        side = np.cross([0, 1, 0], u); d = D.unit(u * lean + [0, 1, 0]); p = np.array(root, float); N = 11; P = [p]; Ds = []
        for k in range(N): f = k / (N - 1); a = math.radians(2.6 + 13 * f ** 3); d = D.unit(d * math.cos(a) + u * math.sin(a)); Ds.append(d); P.append(P[-1] + d * L / N)
        if big: _tongue(b, P[4], Ds[4] * 0.93 + side * 0.34, side, L * 0.4, W * 0.26, first=1.6, last=5, curl=-14, bend=0, n=6, t=1.0, heart=False); _tongue(b, P[6], Ds[6] * 0.93 - side * 0.34, side, L * 0.3, W * 0.24, first=2.0, last=5, curl=14, bend=0, n=6, t=1.0, heart=False)      # (two tongues lying along it, parting toward the tip)
        for k in range(N):
            f = k / (N - 1); d = Ds[k]; c = (P[k] + P[k + 1]) / 2; l = L / N; n_ = D.unit(np.cross(d, side)); w = W * np.interp(f, [0, 0.12, 0.42, 0.7, 0.9, 1], [0.3, 0.7, 1.0, 0.8, 0.42, 0.14]); h = f * 4.3; h = max(0, h - hot); m = PH.RAMP[min(5, int(h + 0.5))]
            box(b, c, (w * 0.46, 0.9, l * 1.25), frame_of(d, side), m); q = max(0.45, 1.5 * (1 - 0.85 * f)); box(b, c, (q, 2.3 - f, l * 1.15), frame_of(d, side), "core" if f < 0.72 else "gold")
            for sg in (1, -1):
                for z in ((0.25, 0.75) if big else (0.5,)):                                          # the barbs: two to a side to each piece, all at one slant, hot at the root, dark at the end
                    q = P[k] + (P[k + 1] - P[k]) * z + side * sg * w * 0.12; sl = 0.62 - 0.22 * f; bd = D.unit(d * (1 - sl * 0.4) + side * sg * sl - n_ * 0.1); L2 = w * (0.74 + 0.12 * ((k * 2 + int(z * 2)) % 3))
                    if L2 > 1.2: chain(b, q, bd, d, (l * (0.52 if big else 0.95), l * (0.46 if big else 0.8), l * (0.26 if big else 0.42)), (0.8, 0.7, 0.6), (L2 * 0.42, L2 * 0.38, L2 * 0.36), 11 * 1, 0, (m, PH.RAMP[min(5, int(h + 1.3))], PH.RAMP[min(5, int(h + 2.2))]))
    for j, (n, r, L, W, lean, t0) in enumerate(((5, 9, 54, 14, 0.16, 0.0), (8, 23, 38, 11.5, 0.62, 0.1))):
        for i in range(n):
            a = 360 * i / n + j * 24; Y = bone(f"turn{j}_{i}", "root", (0, 0, 0)); z_ = f"{0.7 if j else 0.76} + {1.05 if j else 0.62} * {up(0.1, 1.1)}"; mo[Y] = {"rotation": [0, f"{a} - {30 if j else -24} * {up(0, 1.5)}", 0], "scale": [z_, "1", z_]}; b = bone(f"plume{j}_{i}", Y, (r, -1, 0)); s_ = rnd.uniform(0.84, 1.16); plume(b, (r, -6, 0), np.array([1.0, 0, 0]), L * s_, W * s_, lean, j == 0, 0.0 if j else 0.4 + 0.9 * (i % 2)); t = t0 + 0.02 * (i * 3 % 5)
            mo[b] = {"rotation": [f"math.sin({T} * 380 + {i * 75}) * 4", 0, f"-(-32 * (1 - {up(t, t + 0.38, 0.1)}) + 24 * {up(t + 0.25, 1.5)} + math.sin({T} * 420 + {i * 60}) * 3.5)"], "position": [0, f"{up(t + 0.4, 1.6)} * 6 + 22 * (1 - {gone(1.0, 1.55)})", 0],
                     "scale": [f"math.max(0.001, {up(t + 0.03, t + 0.36)} * {gone(1.0, 1.55)})", f"math.max(0.001, {up(t, t + 0.32, 0.18)} * {gone(0.95, 1.55)})", f"math.max(0.01, {up(t, t + 0.25)} * {gone(1.0, 1.55)})"]}
    for i in range(10):                                                          # thin tongues between them, up and away
        a = 36 * i + 10; u = circle(a); b = bone(f"lick{i}", "root", u * 14); _tongue(b, u * 14 + [0, -2, 0], u * 0.45 + [0, 1, 0], np.cross(u, [0, 1, 0]), (30, 22, 36, 24, 32)[i % 5], 4.6, first=0.4, last=5, curl=(-1) ** i * 55, bend=20, n=7, t=1.0); t = 0.05 + 0.02 * (i * 3 % 7)
        mo[b] = {"rotation": [0, f"math.sin({T} * 500 + {i * 70}) * 14", 0], "scale": [f"math.max(0.001, {up(t, t + 0.25)} * {gone(0.7, 1.3)})", f"math.max(0.001, {up(t, t + 0.3, 0.3)} * (0.9 + 0.12 * math.sin({T} * 900 + {i * 50})) * {gone(0.8, 1.35)})", f"math.max(0.001, {up(t, t + 0.25)} * {gone(0.7, 1.3)})"]}
    for q, (n, r, L, sp) in enumerate(((14, 9, 30, -260), (11, 6, 20, -420))):     # the wheel: two of them, the inner white-hot and faster
        G = bone(f"wheel{q}", "root", (0, 0, 0))
        for k in range(n): u = circle(k * 360 / n); t_ = np.cross(u, [0, 1, 0]); _tongue(G, u * r + [0, 0.9 + q * 0.9, 0], u * 0.75 + t_ * 0.7, t_, L * (1.0 if k % 2 else 0.78), 5.6, first=0.3 - q, last=5 - 2.4 * q, curl=-62, n=7, t=0.9)
        z = f"math.max(0.01, {up(0, 0.9 - 0.3 * q)} * 1.95 * {gone(1.0, 1.5)})"; mo[G] = {"rotation": [0, f"{T} * {sp}", 0], "scale": [z, 1, z]}
    _embers(mo, 20, 8, 1.5, 36)
    return mo

@model("flame_vortex", 1.9, PH.MATS, lit=PH.LIT)
def flame_vortex():
    """A whirl of fire: two broad ribbons and a narrower third wind up round a column of white gold, each darkening from its hot lower
    edge to its upper, where tongues leave it all along, longer the higher; at the top the ribbons let go in long curling flames."""
    mo = {}; rnd = np.random.default_rng(13); bone("root", None, (0, 0, 0)); HT = 88.0; ST = 6
    Rf = lambda f: 18 - 10.5 * math.sin(math.pi * min(1, f / 0.6)) + 22 * max(0, (f - 0.28) / 0.72) ** 1.35
    par = "root"; st = []
    for k in range(ST): par = bone(f"storey{k}", par, (0, HT * k / ST, 0)); st.append(par); mo[par] = {"rotation": [f"math.sin({T} * 250 - {k * 48}) * {1.2 + k}", 0, f"math.cos({T} * 220 - {k * 44}) * {1.2 + k}"]}
    whirl = {}
    for k in range(ST):
        for lay, sp in (("rib", 420), ("core", 680)): b = bone(f"{lay}{k}", st[k], (0, HT * k / ST, 0)); whirl[lay, k] = b; mo[b] = {"rotation": [0, f"-({T} * {sp})", 0]}
    def rib(lay, a0, turns, kR, h, w, N, first, last, tongues=1.0):
        P = [circle(a0 + 360 * turns * k / N) * Rf(k / N * h / HT) * kR + [0, 1 + h * (k / N) ** 0.94, 0] for k in range(N + 1)]; T0 = None
        for k in range(N):
            f = k / (N - 1); d = P[k + 1] - P[k]; c = (P[k] + P[k + 1]) / 2; b = whirl[lay, min(ST - 1, int(c[1] / HT * ST))]; out = D.unit(c * [1, 0, 1] + [1e-3, 0, 0]); wd = w * np.interp(f, [0, 0.12, 0.55, 0.85, 1], [0.35, 0.85, 1.1, 0.8, 0.3]); l = np.linalg.norm(d) * 1.22; h_ = first + (last - first) * f; m = lambda z: PH.RAMP[max(0, min(5, int(round(h_ + z))))]
            tilt = D.unit(np.array([0, 1.0, 0]) + out * (0.15 + 0.5 * f)); F = frame_of(d, tilt); wv = F[:, 0] * (1 if F[1, 0] > 0 else -1)          # (the band leans open like a cup)
            for z, ww, hh, th in ((-0.34, 0.36, -1.3, 1.7), (-0.05, 0.4, -0.2, 1.4), (0.3, 0.42, 0.9, 1.1)): box(b, c + wv * wd * z - out * 0.25 * hh, (wd * ww, th, l), F, m(hh))
            if f > 0.4: box(b, c + wv * wd * 0.5, (wd * 0.1 + 0.5, 1.5, l), F, "amber" if f < 0.8 else "flame")   # hot below, dark above
            if tongues and k > 2 and (k % (2 if turns > 1.2 else 4) == 1 if f < 0.5 else k % 6 == 1):
                t = D.unit(d); L2 = (5 + 13 * f) * tongues * float(rnd.uniform(0.7, 1.35)); _tongue(b, c + wv * wd * 0.35, -t * (0.9 - 0.2 * f) + tilt * 0.9 + out * 0.25 * f, wv, L2, l * 0.62, first=min(4, max(0.6, h_ + 0.4)), last=5, curl=float(rnd.uniform(-70, -20)), bend=float(rnd.uniform(-20, 20)), n=5, t=1.0, heart=L2 > 9)
            T0 = (b, P[k + 1], D.unit(d), out, tilt)
        if tongues:
            b, p, t, out, tilt = T0
            for q in range(4 if tongues == 1.0 else 3): _tongue(b, p - t * 5 * q, t * (0.9 - 0.25 * q) + tilt * (0.5 + 0.25 * q) + out * 0.35, tilt, (40, 48, 34, 26)[q] * kR, 7.5, first=1.4, last=5, curl=(66, 50, 74, 40)[q], bend=(-1) ** q * 14, n=8, t=1.4)
    for i in range(2): rib("rib", i * 180, 1.75 - 0.2 * i, 1.0, HT * (0.92 - 0.1 * i), 9.4, 40, 0.5, 4.2, 1.0 if i == 0 else 0.99)
    rib("rib", 95, 1.0, 1.06, HT * 0.56, 5.4, 22, 0.8, 3.6, 0.8)
    for i in range(3): rib("core", i * 120 + 40, 2.0, 0.42, HT * 0.7, 4.6, 26, -1.6, 2.6, 0)
    for q, (n, r, L, sp) in enumerate(((14, 9, 28, -300), (11, 6, 18, -470))):
        G = bone(f"hearth{q}", "root", (0, 0, 0))
        for k in range(n): u = circle(k * 360 / n); t_ = np.cross(u, [0, 1, 0]); _tongue(G, u * r + [0, 0.9 + q * 0.9, 0], u * 0.62 + t_ * 0.85, t_, L * (1.0 if k % 2 else 0.76), 5.4, first=0.2 - q, last=4.8 - 2.4 * q, curl=-72, n=7, t=0.9)
        mo[G] = {"rotation": [0, f"{T} * {sp}", 0], "scale": f"math.max(0.001, {up(0, 0.3, 0.2)} * {gone(1.32, 1.66)})"}
    for k in range(ST):
        t1 = 1.42; z_ = gone(t1, t1 + 0.32); th = f"math.max(0.001, {up(0.06 * k, 0.06 * k + 0.35, 0.12)} * {z_})"
        for lay in ("rib", "core"): mo[whirl[lay, k]]["scale"] = [th if lay == "rib" else th.replace(z_, gone(t1 - 0.25, t1)), f"math.max(0.001, {up(0.06 * k, 0.06 * k + 0.25)} * (1 + 0.6 * (1 - {z_})) * ({z_} > 0.12 ? 1 : 0))", th]
    _embers(mo, 20, 10, 1.2, 64, 0.03, 1.7)
    return mo

@model("phoenix_chick", 14.0, PH.MATS, lit=PH.LIT)
def phoenix_chick():
    """The small birds that fly with it: the Vermilion Bird over again at a sixth of its size and a tenth of its cuboids -
    the same feathers, the same brow and hooked beak, the crest, the streaming tail; stockier, bigger in the head."""
    mo = {}; rnd = np.random.default_rng(21); W_ = "math.sin(" + T + " * 620{})"; ph = lambda q: W_.format(f" - {q}")
    bone("root", None, (0, 0, 0)); B = bone("body", "root", (0, 0, 0)); ax = D.unit((0, 0.16, -1)); upv = D.unit((0, 1, 0.16)); Fb = frame_of(ax, (1, 0, 0))
    PH.mass(B, ax * 1.0, (5.7, 6.0, 10.5), Fb, "amber"); PH.mass(B, ax * -4.6, (4.0, 4.0, 9), Fb, "amber")
    for row in range(5):
        for j in range(-3, 4):
            a = j * 0.82 + (row % 2) * 0.4; out = D.unit(math.sin(a) * np.array([1.0, 0, 0]) - math.cos(a) * upv); PH.feather(B, ax * (4.6 - row * 2.6) + out * (2.6, 2.9, 2.6, 2.2, 1.7)[row], -ax * 0.92 + out * 0.34, np.cross(ax, out), float(rnd.uniform(5, 8)), 2.7, first=0.4 if abs(a) < 0.9 and row < 3 else 1.4 + 0.2 * row, last=4.4, n=4, curl=float(rnd.uniform(-5, 5)), bend=0, t=0.6)
    for k in range(5): PH.feather(B, ax * (3 - k * 2.0) + upv * 2.4, upv * 0.7 - ax * 0.85, (1, 0, 0), float(rnd.uniform(5, 9)), 2.0, first=2.2, last=5.0, n=5, curl=float(rnd.uniform(-8, 8)), bend=-6, t=0.6)
    N = bone("neck", B, ax * 4.4); nk = ax * 4.6 + upv * 1.2; hc = nk + np.array([0, 7.0, -5.0]); D.rod(N, [ax * 3.0, nk + [0, 1.6, -1.6], hc], 4, (5.0, 3.6), (5.0, 3.6), (1, 0, 0), "amber")
    for k in range(3):
        c = ax * 3.0 + (hc - ax * 3.0) * (0.25 + 0.25 * k); d = D.unit(ax * 3.0 - hc)
        for a in (-2.4, -1.4, -0.5, 0.5, 1.4, 2.4): out = np.array([math.sin(a), 0.1, -math.cos(a)]); PH.feather(N, c + out * 2.4, d + out * 0.35, np.cross(d, out), float(rnd.uniform(4.5, 7.5)), 2.3, first=1.5, last=3.4, n=4, curl=float(rnd.uniform(-6, 6)), bend=0, t=0.6)
    H = bone("head", N, nk + [0, 3.0, -2.4]); PH.mass(H, hc, (5.4, 4.8, 6.6), I3, "amber"); box(H, hc + [0, 1.8, -0.4], (4.0, 1.4, 5.4), pitch(-5), "flame")
    box(H, hc + [0, 0.1, -4.6], (2.3, 2.1, 3.4), pitch(-8), "beak"); box(H, hc + [0, -0.5, -6.7], (1.8, 1.8, 2.2), pitch(-30), "beak"); box(H, hc + [0, -1.6, -7.5], (1.2, 1.5, 1.3), pitch(-66), "beak"); box(H, hc + [0, -1.4, -4.2], (1.4, 0.7, 2.2), pitch(3), "flame"); box(H, hc + [0, -1.0, -4.6], (2.05, 0.3, 2.6), pitch(-4), "ember")
    for sg in (1, -1):
        box(H, hc + [2.6 * sg, 0.45, -1.6], (0.5, 2.0, 3.4), pitch(10), "ember"); box(H, hc + [2.78 * sg, 0.5, -1.8], (0.4, 0.75, 2.1), pitch(-14), "eye"); box(H, hc + [2.2 * sg, 1.5, -1.4], (1.5, 1.1, 3.4), pitch(-20), "flame")
        for k in range(2): PH.feather(H, hc + [2.4 * sg, 0.6 - k * 1.2, 0.8], (0.3 * sg, 0.25 - k * 0.3, 1), (0, 1, 0), 7 - k * 1.5, 1.7, first=2.2, last=5.0, n=4, curl=0, bend=0, t=0.6)
    for sx, L, ris in ((0, 13, 0.62), (-1.3, 9.5, 0.4), (1.3, 9.5, 0.4)): PH.feather(H, hc + [sx, 1.9, 0.6], (sx * 0.16, ris, 1), (1, 0, 0), L, 2.3, first=1.7, last=5.0, n=7, curl=0, bend=-8, t=0.8)
    for sg, n in ((1, "L"), (-1, "R")):
        X_ = lambda v: np.asarray(v, float) * [sg, 1, 1]; S_, E, Wr = np.array([2.6, 1.9, -2.4]), np.array([11.5, 4.6, -4.4]), np.array([21.0, 6.0, -0.6]); wa = bone(f"wing{n}", B, X_(S_)); wb = bone(f"tip{n}", wa, X_(E))
        D.rod(wa, [S_, E], 4, (4.4, 3.4), (3.8, 3.0), (0, 1, 0), "amber", sg=sg); D.rod(wb, [E, Wr], 4, (3.4, 1.8), (3.0, 1.6), (0, 1, 0), "amber", sg=sg)
        for q in range(6): u = q / 5; c = S_ + (E - S_) * u; box(wa, X_(c + [0, 1.4, -1.2]), (1.5, 1.2, 3.2), frame_of(X_(E - S_), (0, 1, 0)), "gold"); c = E + (Wr - E) * u; box(wb, X_(c + [0, 1.0, -0.9 + 0.4 * u]), (1.3 - 0.5 * u, 1.0, 3.0), frame_of(X_(Wr - E), (0, 1, 0)), "gold" if q < 4 else "amber")      # (the leading edge, bright with heat)
        for i in range(6):                                                      # by the body: broad feathers close together
            u = i / 5; p = S_ + (E - S_) * (0.1 + 0.95 * u); th = math.radians(88 - 14 * u); d = np.array([math.cos(th), 0.02, math.sin(th)]); wide = np.array([-math.sin(th), 0, math.cos(th)])
            PH.feather(wa, p + [0, -0.4, 0.4], d, wide, 13 + 4 * u + (i % 2) * 1.6, 3.6, first=1.5, last=5.0, n=6, curl=-1.5, bend=3, t=0.7, sg=sg); PH.feather(wa, p + [0, 0.4, 0.2], d + [0, 0.12, 0], wide, 8, 3.2, first=0.8, last=3.4, n=4, curl=0, bend=2, t=0.7, sg=sg)
        for i in range(8):                                                      # the hand: eight long primaries, each by itself, daylight between them, dark at the ends
            u = i / 7; p = E + (Wr - E) * (0.12 + 0.88 * u); th = math.radians(76 - 78 * u); d = np.array([math.cos(th), 0.04 + 0.16 * u, math.sin(th)]); wide = np.array([-math.sin(th), 0, math.cos(th)]); L = (23, 27, 31, 34, 35, 34, 30, 24)[i]
            PH.feather(wb, p + [0, -0.3, 0.3], d, wide, L, 2.6, first=1.5 + 0.3 * u, last=5.0, n=8, curl=-2, bend=2, t=0.8, sg=sg); PH.feather(wb, p + [0, 0.35, 0.2], d, wide, L * 0.6, 1.3, first=0.3, last=2.8, n=5, curl=-2, bend=2, t=0.8, sg=sg)
            if i < 6: PH.feather(wb, p + [0, 0.9, 0.0], d + [0, 0.2, 0], wide, L * 0.24, 2.8, first=1.2, last=3.4, n=4, curl=0, bend=2, t=0.7, sg=sg)
        f = -sg                                                                     # (about the way it faces: the beat, the hand of the wing a moment behind the arm)
        mo[wa] = {"rotation": [0, f"{sg} * {ph(90)} * 8", f"{f} * (12 + {ph(0)} * 38)"]}; mo[wb] = {"rotation": [0, f"{sg} * {ph(150)} * 10", f"{f} * ({ph(70)} * 34 - 4)"]}
    for i, sx in enumerate((-1.5, -0.7, 0, 0.7, 1.5)):
        b = bone(f"plume{i}", B, ax * -7.0); L = (28, 36, 44, 36, 28)[i]; path = [ax * -7.0 + np.array([sx * (0.6 + 5.4 * f) + 1.6 * math.sin(f * 6 + i * 2) * f, -15 * f + 1.4 * math.sin(f * 5 + i), L * f]) for f in np.linspace(0, 1, 6)]
        PH.ribbon(b, path, 9, 3.6 if sx == 0 else 2.7, ("amber", "amber", "flame", "flame", "flame", "crimson", "crimson", "ember", "ember"), t=(1.1, 0.6), w0=2.0, tw=(sx * 0.4, 0.7)); [_tongue(b, path[-1], D.unit(path[-1] - path[-2]) + np.array([q * 0.24, 0.0, 0]), (1, 0, 0), 6.5, 1.5, first=2.2, last=5, curl=q * 8, n=4, t=0.7, heart=False) for q in (-1, 1)]; PH.ribbon(b, path, 9, 1.2, ("gold", "gold", "amber", "amber", "amber", "flame", "flame", "crimson", "crimson"), t=(1.6, 0.9), w0=0.9, tw=(sx * 0.4, 0.7))
        mo[b] = {"rotation": [f"{ph(120 + i * 25)} * 9", f"math.sin({T} * 330 - {i * 70}) * 9", 0]}
    mo[B] = {"position": [0, f"0 - {ph(20)} * 1.6", 0], "rotation": [f"{ph(60)} * 4", 0, 0]}; mo[N] = {"rotation": [f"0 - {ph(80)} * 5", f"math.sin({T} * 140) * 10", 0]}; mo[H] = {"rotation": [f"4 + {ph(110)} * 4", f"math.sin({T} * 140 - 30) * 10", 0]}
    PH.part(0.05)
    return mo

@model("storm_cloud", 7.6, {
    "soot": ((18, 24, 40), (26, 34, 54), (38, 48, 72), (54, 66, 94), (76, 90, 122)), "slate": ((34, 46, 72), (46, 60, 90), (64, 80, 114), (86, 104, 140), (116, 136, 172)), "grey": ((66, 82, 112), (86, 104, 136), (112, 132, 164), (142, 162, 192), (180, 198, 222)),
    "pale": ((120, 146, 184), (146, 172, 206), (176, 200, 228), (206, 226, 244), (234, 246, 255)), "flash": ((150, 200, 255), (180, 220, 255), (212, 238, 255), (238, 250, 255), (255, 255, 255)), "blue": ((22, 66, 160), (31, 95, 208), (40, 118, 222), (63, 192, 240), (191, 244, 255))}, lit=("flash", "blue"))
def storm_cloud():
    """A thunderhead that turns about an eye: heaped banks of cloud, dark below and pale on top, light going off inside them."""
    mo = {}; rnd = np.random.default_rng(31); bone("root", None, (0, 0, 0)); bone("bank0", "root", (0, 0, 0)); mo["bank0"] = {"rotation": [0, f"-{T} * 40", 0]}
    def puff(b, c, s_, k, low=True):
        F = yaw(k * 47 % 90)
        for dx, dy, dz, w, h, m in ((0, -0.24, 0, 1.2, 0.34, "soot"), (0.05, 0.0, 0.06, 1.08, 0.5, "slate"), (-0.3, 0.2, 0.2, 0.66, 0.5, "slate"), (0.28, 0.24, -0.14, 0.66, 0.56, "grey"), (-0.05, 0.46, 0.05, 0.6, 0.46, "grey"), (0.12, 0.7, 0.02, 0.4, 0.3, "pale")):
            if dy < -0.1 and not low: continue
            for t_ in (0, 45): box(b, c + F @ (np.array([dx, dy, dz]) * s_), (s_ * w, s_ * h * (1 if t_ else 0.9), s_ * w), F @ yaw(t_), m)      # (each heap eight-sided: round, not a crate)
    # four great lobes of different sizes, none of them the same way out, each stacked up in tiers toward the middle; they gather from all sides, and at the end drift apart
    for j, (a, r, S0, up_n) in enumerate(((20, 30, 23, 3), (112, 40, 17, 2), (196, 33, 26, 3), (290, 45, 19, 2))):
        u = circle(a); b = bone(f"lobe{j}", "root", (0, 0, 0)); go = f"(1 - {up(0.0 + 0.1 * j, 0.95 + 0.1 * j, 0.1)}) + (1 - {gone(6.3 + 0.1 * j, 7.55)})"
        mo[b] = {"rotation": [0, f"-{T} * {17 + 3 * j} + ({go}) * 40", 0], "position": [f"({go}) * {u[0] * 46:.1f}", 0, f"({go}) * {u[2] * 46:.1f}"], "scale": f"math.max(0.001, {up(0.05 + 0.08 * j, 0.8 + 0.08 * j, 0.1)} * {gone(6.6 + 0.08 * j, 7.55)})"}
        for tier in range(up_n):
            n = (7, 4, 2)[tier]
            for k in range(n): q = circle(a + (k * 137.5)) * (S0 * (0.95 - 0.27 * tier) * (0.45 + 0.55 * ((k * 5 % 7) / 7))); puff(b, u * r * (1 - 0.16 * tier) + q + [0, 1 + tier * S0 * 0.62, 0], S0 * (0.86 - 0.13 * tier) * rnd.uniform(0.8, 1.15), k + 3 * j, tier == 0)
        for k in range(3): puff(b, circle(a + (-34, 4, 37)[k]) * (r + S0 * 1.75 + 6 * (k % 2)) + [0, rnd.uniform(-3, 5), 0], S0 * rnd.uniform(0.2, 0.36), k)      # torn-off wisps
    for k in range(7): puff("bank0", circle(k * 51 + 10) * 23 + [0, 3 + (k % 3) * 5, 0], 15 + k % 3 * 3, k)      # and the wall about the eye
    for k in range(6):                                                                  # its underside: arms of paler cloud wound in to the eye, and the eye itself, a lit well in the dark
        for lay, (m, y, w) in enumerate((("slate", -5.6, 11), ("grey", -7.4, 6.5), ("pale", -8.8, 2.6))):
            pts = [circle(k * 60 + g * 13 - 2.5 * lay) * (13 + g * (4.4 - 0.5 * lay)) + [0, y + 0.12 * g + rnd.uniform(-0.5, 0.5), 0] for g in range(12 - 2 * lay)]
            for g in range(len(pts) - 1): f = g / (len(pts) - 2); d = pts[g + 1] - pts[g]; box("bank0", (pts[g] + pts[g + 1]) / 2, (w * (0.3 + 0.9 * math.sin(math.pi * (0.12 + 0.8 * f))) * rnd.uniform(0.85, 1.2), 3.0, np.linalg.norm(d) * 1.3), frame_of(d, (0, 1, 0)) @ roll(90), m)
    E = bone("eye", "bank0", (0, -6, 0)); hoop(E, (0, -8.6, 0), 14.5, 3.2, 2.4, "blue", 22); hoop(E, (0, -9.4, 0), 12.6, 1.5, 2.2, "flash", 20); disc(E, (0, -4, 0), 13, 1.5, "soot", 7); disc(E, (0, -4.9, 0), 7.5, 0.8, "slate", 6); disc(E, (0, -5.4, 0), 3.4, 0.8, "blue", 5)      # the eye: a dark well, its rim burning blue
    mo[E] = {"scale": [f"math.max(0.001, {up(0.7, 1.3, 0.2)} * (1 + 0.05 * math.sin({T} * 900)) * {gone(5.6, 6.4)})", 1, f"math.max(0.001, {up(0.7, 1.3, 0.2)} * (1 + 0.05 * math.sin({T} * 900)) * {gone(5.6, 6.4)})"]}
    for k in range(9):                                                                  # lightning running over its underside, branching out from the eye, the cloud beside it lit
        a = k * 137.5; u = circle(a); p = u * 14 + [0, -10.5, 0]; b = bone(f"light{k}", "root", (0, 0, 0)); pts = [p]
        for q in range(6): pts.append(pts[-1] + u * rnd.uniform(5, 9) + circle(a + 90) * rnd.uniform(-6, 6))
        for q in range(6): d = pts[q + 1] - pts[q]; w_ = 2.0 - 0.24 * q; box(b, (pts[q] + pts[q + 1]) / 2, (w_, w_, np.linalg.norm(d) + 0.8), frame_of(d, (0, 1, 0)), "flash"); box(b, (pts[q] + pts[q + 1]) / 2 + [0, 0.8, 0], (w_ * 2.6, 0.8, np.linalg.norm(d)), frame_of(d, (0, 1, 0)), "blue")
        for q in (2, 4): e = pts[q] + circle(a + (55 if q == 2 else -50)) * 14; d = e - pts[q]; box(b, (pts[q] + e) / 2, (1.1, 1.1, 14), frame_of(d, (0, 1, 0)), "flash")
        mo[b] = {"scale": f"{T} > 0.6 && {T} < 6.6 && math.sin({T} * {410 + k * 37} + {k * 71}) + math.sin({T} * {1130 + k * 53}) > {1.2 - 0.08 * (k % 3)} ? 1 : 0.001"}
    mo["bank0"]["scale"] = f"math.max(0.001, {up(0.35, 1.1, 0.1)} * {gone(6.2, 7.3)})"
    return mo

@model("sky_bolt", 0.7, {
    "white": ((236, 248, 255), (246, 252, 255), (255, 255, 255), (255, 255, 255), (255, 255, 255)), "cyan": ((84, 190, 255), (112, 208, 255), (150, 226, 255), (192, 242, 255), (230, 252, 255)), "blue": ((24, 88, 224), (34, 110, 240), (52, 138, 252), (90, 172, 255), (140, 206, 255)),
    "violet": ((70, 64, 220), (90, 86, 238), (118, 116, 250), (150, 150, 255), (190, 192, 255)), "char": ((10, 12, 20), (16, 18, 28), (24, 28, 42), (40, 46, 64), (60, 68, 90))}, lit=("white", "cyan", "blue", "violet"))
def sky_bolt():
    """A bolt of lightning: a leader feels its way down, the stroke leaps up it blinding white, it dies and strikes twice more down the same road; branches fork off it, and the ground bursts."""
    mo = {}; bone("root", None, (0, 0, 0)); H = 232
    def road(seed, top, bottom, n, wob):
        r = np.random.default_rng(seed); P = [np.asarray(top, float)]
        for k in range(1, n): f = k / n; P.append(np.asarray(top) + (np.asarray(bottom, float) - top) * (f + r.uniform(-0.3, 0.3) / n) + r.normal(0, 1, 3) * [wob, 0, wob] * math.sin(math.pi * min(1, f * 0.9 + 0.1)))
        return P + [np.asarray(bottom, float)]
    def draw(b, P, w0, w1, glow=True):
        for k in range(len(P) - 1):
            f = k / max(1, len(P) - 2); w = w0 + (w1 - w0) * f; d = P[k + 1] - P[k]; c = (P[k] + P[k + 1]) / 2; l = np.linalg.norm(d) + w * 0.7; F = frame_of(d, (0.6, 0, 0.8))
            box(b, c, (w, w, l), F, "white"); box(b, c, (w * 0.8, w * 1.24, l * 0.98), F, "white"); box(b, c, (w * 1.24, w * 0.8, l * 0.98), F, "white"); box(b, c, (w * 0.62, w * 1.62, l * 0.96), F, "cyan"); box(b, c, (w * 1.62, w * 0.62, l * 0.96), F, "cyan")
            if glow: box(b, c, (w * 0.4, w * 1.95, l * 0.92), F, "blue"); box(b, c, (w * 1.95, w * 0.4, l * 0.92), F, "blue")
    flick = lambda *on: " + ".join(f"({T} > {a:.3f} && {T} < {b:.3f} ? {k} : 0)" for a, b, k in on)
    # the leader: thin, violet, stepping down
    L = road(3, (6, H, -4), (0, 0, 0), 15, 9.0); b = bone("leader", "root", (0, H, 0))
    for k_, off_ in ((10, (9, 0, 3)), (11, (-7, 0, -5)), (12, (8, 0, -3)), (13, (-6, 0, 4)), (14, (3, 0, 1))): L[k_] = L[k_] * [0.5, 1, 0.5] + off_      # (sharp to the very ground)
    for k in range(15): d = L[k + 1] - L[k]; q = bone(f"step{k}", b, L[k]); box(q, (L[k] + L[k + 1]) / 2, (1.3, 1.3, np.linalg.norm(d) + 0.8), frame_of(d, (0.6, 0, 0.8)), "violet"); mo[q] = {"scale": f"{T} > {k * 0.006:.3f} && {T} < 0.115 ? 1 : 0.001"}
    m = bone("stroke", "root", (0, 0, 0)); draw(m, L, 3.4, 5.2)
    rr = np.random.default_rng(6)
    for i in range(6):
        k = 2 + i * 2; p = L[k]; a = rr.uniform(0, 360); u = circle(a); ln = rr.uniform(26, 56) * (1.1 - i * 0.09); e = p + u * ln + [0, -ln * rr.uniform(0.7, 1.2), 0]; Q = road(20 + i, p, e, 6, 3.4); draw(m, Q, 2.1, 0.5); j_ = Q[3]; u2 = circle(a + 50); draw(m, road(40 + i, j_, j_ + u2 * ln * 0.36 + [0, -ln * 0.3, 0], 4, 1.8), 1.1, 0.4, False)
    # it strikes again: a second road beside the first
    L2 = [q + (np.random.default_rng(60 + k).normal(0, 1, 3) * [6.5, 0, 6.5] if 0 < k < 15 else 0) for k, q in enumerate(L)]; m2 = bone("again", "root", (0, 0, 0)); draw(m2, L2, 2.2, 3.4)
    for i in range(3): k = 3 + i * 4; p = L2[k]; a = 70 + i * 120; ln = 34 - i * 5; draw(m2, road(80 + i, p, p + circle(a) * ln + [0, -ln * 0.8, 0], 5, 3), 1.4, 0.4, False)
    mo[m] = {"scale": [f"math.max(0.001, {flick((0.09, 0.2, 1), (0.29, 0.345, 0.8))})", f"{T} > 0.09 && {T} < 0.345 ? 1 : 0.001", f"math.max(0.001, {flick((0.09, 0.2, 1), (0.29, 0.345, 0.8))})"]}
    mo[m2] = {"scale": [f"math.max(0.001, {flick((0.2, 0.235, 0.6), (0.255, 0.29, 1), (0.39, 0.44, 0.85), (0.44, 0.47, 0.35))})", f"{T} > 0.2 && {T} < 0.47 ? 1 : 0.001", f"math.max(0.001, {flick((0.2, 0.235, 0.6), (0.255, 0.29, 1), (0.39, 0.44, 0.85), (0.44, 0.47, 0.35))})"]}
    # where it lands: a star of light on the ground, arcs crawling out over it, the earth thrown up in splinters, a scorch left behind
    S = bone("star", "root", (0, 0, 0))
    for k in range(10): a = k * 36; u = circle(a); ln = 27 + (k * 7 % 4) * 9; chain(S, u * 2 + [0, 1.4, 0], u + np.array([0, 0.12 + 0.12 * (k % 3), 0]), np.cross(u, [0, 1, 0]), (4.2, 3.0, 1.8, 0.7), (1.6, 1.3, 1.0, 0.6), (ln * 0.3, ln * 0.3, ln * 0.28, ln * 0.24), 0, 0, ("white", "white", "cyan", "blue"))
    ball(S, (0, 3, 0), 6.5, "white", 5, 6)
    for k in range(7): a = k * 51; chain(S, circle(a) * 3 + [0, 2, 0], circle(a) * 0.3 + [0, 1, 0], circle(a + 90), (3.4, 2.2, 1.0), (2.2, 1.6, 0.8), (10 + k % 3 * 5, 8, 6), 0, 0, ("white", "cyan", "blue"))
    mo[S] = {"scale": f"math.max(0.001, {up(0.085, 0.15, 0.4)} * {gone(0.16, 0.42)})"}
    for k in range(6):
        a = k * 60 + 20; u = circle(a); b = bone(f"crawl{k}", "root", (0, 0, 0)); Q = road(90 + k, u * 6 + [0, 1.4, 0], u * (34 + 9 * (k % 3)) + [0, 1.2, 0], 8, 3.2); draw(b, [np.array([q[0], 1.3, q[2]]) for q in Q], 1.5, 0.4, False); mo[b] = {"scale": [f"math.max(0.001, {up(0.1, 0.22)} * {gone(0.32 + 0.03 * k, 0.6)})", 1, f"math.max(0.001, {up(0.1, 0.22)} * {gone(0.32 + 0.03 * k, 0.6)})"], "rotation": [0, f"math.sin({T} * 2300 + {k * 80}) * 7", 0]}
    X_ = bone("scorch", "root", (0, 0, 0)); disc(X_, (0, 0.3, 0), 9, 0.4, "char", 6)
    for k in range(11): u = circle(k * 32.7); ln = 10 + k * 5 % 9; chain(X_, u * 8 + [0, 0.3, 0], u, np.cross(u, [0, 1, 0]), (3.4, 2.2, 1.0), (0.5, 0.45, 0.4), (ln * 0.45, ln * 0.4, ln * 0.35), 6 * (-1) ** k, 0, "char")
    mo[X_] = {"scale": [f"math.max(0.001, {up(0.09, 0.16)})", f"math.max(0.001, {gone(0.62, 0.7)})", f"math.max(0.001, {up(0.09, 0.16)})"]}
    for k in range(12):
        w_ = bone(f"way{k}", "root", (0, 0, 0)); mo[w_] = {"rotation": [0, k * 30 + (k % 3) * 9, 0]}; p = np.array([0, 2, -5.0]); b = bone(f"clod{k}", w_, p); s_ = 1.6 + k % 4 * 0.7; box(b, p, (s_, s_ * 1.3, s_), yaw(20) @ pitch(30), "char" if k % 3 else "cyan"); t = f"math.clamp(({T} - 0.09) / 0.58, 0, 1)"
        mo[b] = {"position": [0, f"{t} * {70 + k * 5} - {t} * {t} * {80 + k * 5}", f"-{t} * {24 + (k * 11) % 26}"], "rotation": [f"{T} * {600 + k * 60}", 0, 0], "scale": f"{T} > 0.09 ? math.max(0.001, {gone(0.35, 0.68)}) : 0.001"}
    return mo

# ---------------------------------------------------------------- building, and the preview
def build(name):
    m = MODELS[name]; gone.burns = name in burnaway.WHEN; gone.at = burnaway.WHEN[name][0] if name in burnaway.REX else -1.0
    with using(m):
        BONES.clear(); bone("facing", None, (0, 0, 0)); bone("stage", "facing", (0, 0, 0)); mo = m["fn"](); [b.update(parent="stage") for n_, b in BONES.items() if b["parent"] is None and n_ != "facing"]; mo["facing"] = {"rotation": [0, "query.property('bw:yaw') - query.body_y_rotation", 0]}; mo["stage"] = {"rotation": ["query.property('bw:pitch')", 0, "query.property('bw:roll')"]}; rest = D._rest(); bones = []; n = 0; tex = print3d.paint([(q, rest[nm]) for nm, b in BONES.items() for q in b["cubes"]], m["mats"], m["lit"], m["pale"], light=(lambda n: 0.6 + 0.24 * n[:, 1] - 0.08 * n[:, 0]) if m["mats"] is PH.MATS else None, calm=1.0 if name in ("phoenix_chick", "ember_wings", "ember_dawn", "ember_galaxy") or name in AN.NAMES else 0.0)
        for nm, b in BONES.items():
            d = {"name": nm, "pivot": [round(float(v), 3) for v in b["pivot"]]}
            if b["parent"]: d["parent"] = b["parent"]
            if any(b["rot"]): d["rotation"] = list(b["rot"])
            cubes = []
            for q in b["cubes"]:
                n += 1; r = _euler(q["F"])
                e = {"origin": [round(float(v), 2) for v in q["c"] - q["s"] / 2], "size": [round(float(v), 2) for v in q["s"]], "uv": {print3d.GAME.get(f, f): {"uv": [u, v], "uv_size": [fw, fh]} for f, (u, v, fw, fh), _ in q["faces"]}}
                if any(abs(v) > 0.01 for v in r): e["pivot"] = [round(float(v), 2) for v in q["c"]]; e["rotation"] = r
                cubes.append(e)
            if cubes: d["cubes"] = cubes
            bones.append(d)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.bw.{name}", "texture_width": D.TEX_W, "texture_height": D.TEX_H,
           "visible_bounds_width": 420 if name == "great_wave" else 160 if name in CO.COLOSSI else 18, "visible_bounds_height": 120 if name in CO.COLOSSI else 36, "visible_bounds_offset": [0, 6, 0]}, "bones": bones}]}
    anim = {"format_version": "1.8.0", "animations": {f"animation.bw.{name}.live": {"loop": True, "bones": mo}}}
    build.cubes = n; build.motion = mo
    return Image.fromarray(tex, "RGBA"), geo, anim

class _M:
    sin = staticmethod(lambda a: math.sin(math.radians(a))); cos = staticmethod(lambda a: math.cos(math.radians(a))); floor = math.floor; exp = math.exp; sqrt = staticmethod(lambda v: math.sqrt(max(0.0, v))); min = min; max = max; abs = abs
    clamp = staticmethod(lambda v, a, b: max(a, min(b, v))); mod = staticmethod(lambda a, b: math.fmod(a, b))
PROPS = {"emerge": 99}
def _py(e):
    """Molang to Python: properties read as 0, && as and, `a ? b : c` within each bracket."""
    e = re.sub(r"query\.property\('(bw:)?(\w+)'\)", lambda m: str(PROPS.get(m[2], 7 if m[2][0] == 'k' else 1.2 if m[2][0] == 'q' else 0)), e).replace("query.body_y_rotation", "0").replace("&&", " and ").replace("||", " or ")
    def level(x):
        out, i, d, q, c, k = "", 0, 0, -1, -1, 0
        while i < len(x):                                                               # (the inner brackets first)
            if x[i] == "(":
                k, d = i + 1, 1
                while d: d += {"(": 1, ")": -1}.get(x[k], 0); k += 1
                out += "(" + level(x[i + 1:k - 1]) + ")"; i = k
            else:
                if x[i] == "?" and q < 0: q = len(out)
                if x[i] == ":" and c < 0: c = len(out)
                out += x[i]; i += 1
        return f"({out[q + 1:c]}) if ({out[:q]}) else ({out[c + 1:]})" if q >= 0 else out
    return level(e).strip()
_CODE = {}
def value(e, t):
    if not isinstance(e, str): return float(e)
    if e not in _CODE: _CODE[e] = compile(_py(e).replace(T, "t_"), "molang", "eval")
    return float(eval(_CODE[e], {"math": _M, "t_": t, "__builtins__": {}}))
def posed(mo, t):
    """Every face of the model at second t of its life (positions, texture coordinates, quads)."""
    out = {}
    def tri(v, d): return [value(x, t) for x in v] if isinstance(v, (list, tuple)) else [value(v, t)] * 3 if v is not None else [d] * 3
    def w(n):
        if n in out: return out[n]
        b = BONES[n]; m = mo.get(n, {}); p = flip(b["pivot"]); r = [a + c for a, c in zip(b["rot"], tri(m.get("rotation"), 0))]; o = tri(m.get("position"), 0); s = tri(m.get("scale"), 1)
        M = _mat(np.eye(3), p + np.array([o[0], o[1], o[2]])) @ _mat(_rot(*r) @ np.diag(s), np.zeros(3)) @ _mat(np.eye(3), -p); out[n] = (w(b["parent"]) @ M) if b["parent"] else M
        return out[n]
    V, UV, Q = [], [], []
    for n, b in BONES.items():
        M = w(n)
        for q in b["cubes"]:
            for nm, (u, v, fw, fh), _ in q["faces"]:
                p = q["c"] + (np.array(D.CORN[nm], float) * q["s"] / 2) @ q["F"].T; h = np.concatenate([p * [-1, 1, 1], np.ones((4, 1))], axis=1); i0 = len(V) * 4
                V.append((M @ h.T).T[:, :3]); UV.append(np.array([[u, v], [u + fw, v], [u + fw, v + fh], [u, v + fh]]) + [[0.01, 0.01], [-0.01, 0.01], [-0.01, -0.01], [0.01, -0.01]]); Q.append([i0, i0 + 1, i0 + 2, i0 + 3])
    V, UV, Q = np.concatenate(V), np.concatenate(UV), np.array(Q); keep = V[Q][:, :, 1].max(1) > -0.5; air = "link0" in BONES or "bank0" in BONES or "talon0" in BONES or "tipL" in BONES or posed.air
    if not air: V[:, 1] = np.maximum(V[:, 1], -0.5); Q = Q[keep]
    return V, UV, Q       # (the ground hides the rest)

# ---------------------------------------------------------------- the Black Tortoise: obsidian, deep green and jade
HM = {"ink": ((6, 9, 12), (11, 16, 19), (17, 24, 27), (26, 36, 38), (40, 54, 54)), "scute": ((9, 26, 24), (14, 37, 33), (21, 50, 44), (32, 68, 58), (50, 92, 78)), "moss": ((18, 56, 44), (26, 74, 56), (36, 94, 70), (52, 118, 88), (80, 148, 112)),
      "jade": ((26, 142, 100), (40, 172, 122), (62, 202, 146), (104, 226, 174), (160, 244, 208)), "pale": ((132, 226, 186), (164, 238, 206), (196, 247, 225), (222, 253, 240), (246, 255, 251)), "gold": ((150, 112, 40), (182, 140, 54), (212, 170, 76), (234, 200, 112), (250, 228, 160)),
      "skin": ((26, 38, 36), (36, 52, 48), (50, 70, 62), (68, 92, 80), (92, 120, 104)), "belly": ((92, 104, 74), (116, 128, 90), (142, 154, 110), (170, 180, 136), (198, 206, 166)), "rock": ((20, 24, 27), (30, 36, 39), (43, 51, 54), (60, 70, 72), (84, 96, 96)),
      "claw": ((150, 146, 126), (178, 174, 152), (204, 200, 178), (226, 223, 204), (244, 242, 228)), "eye": ((255, 176, 40), (255, 196, 66), (255, 216, 104), (255, 234, 150), (255, 248, 206)), "mouth": ((96, 20, 36), (126, 30, 46), (158, 44, 60), (188, 70, 82), (214, 110, 116))}
HMLIT = ("jade", "pale", "eye")
def _hexplate(b, c, F, r, t=2.0, lift=1.0, core=True, rnd=None):
    """A scute: a six-sided plate standing along F's middle axis, its growth rings stepping up to the middle, a jade seam round it."""
    F = np.asarray(F, float); n = F[:, 1]; c = np.asarray(c, float); disc(b, c, r, t, "ink", 3, F); disc(b, c + n * t * 0.35, r * 0.86, t, "scute", 3, F); disc(b, c + n * t * 0.7, r * 0.62, t, "moss", 3, F); disc(b, c + n * t * 1.0 * lift, r * 0.36, t, "scute", 3, F)
    for k in range(6):
        a = math.radians(60 * k); u = F @ np.array([math.cos(a), 0, math.sin(a)]); w = np.cross(u, n); box(b, c + u * r * 0.93 + n * t * 0.5, (r * 0.09 + 0.35, t * 0.8, r * 1.1), np.stack([u, n, w], axis=1), "jade")
    for k in range(6):                                                                  # (each side's own growth lines, and a rib from every corner to the middle)
        a = math.radians(60 * k + 30); u = F @ np.array([math.cos(a), 0, math.sin(a)]); w = np.cross(u, n); box(b, c + u * r * 0.55 + n * t * 0.98, (r * 0.62, t * 0.34, r * 0.07 + 0.2), np.stack([u, n, w], axis=1), "ink")
        if r > 6: a = math.radians(60 * k); u = F @ np.array([math.cos(a), 0, math.sin(a)]); w = np.cross(u, n); box(b, c + u * r * 0.74 + n * t * 0.9, (r * 0.05 + 0.25, t * 0.3, r * 0.74), np.stack([u, n, w], axis=1), "jade" if k % 2 else "moss")
    if core: disc(b, c + n * t * 1.45 * lift, r * 0.13, t * 0.6, "pale", 3, F)
def _snakehead(b, hc, F, k, jaw=None):
    """The serpent's head at `hc`, looking along F's -z: a broad wedge, brows, slit eyes, fangs, a forked tongue; the lower jaw on its own bone."""
    J = jaw or b; q = lambda x, y, z: np.asarray(hc, float) + F @ (np.array([x, y, z]) * k); B = lambda bb, x, y, z, s, m, R=I3: box(bb, q(x, y, z), np.array(s) * k, F @ R, m)
    B(b, 0, 0.5, 1, (6.4, 4.6, 6), "scute"); B(b, 0, 0.9, -3, (7.6, 4.0, 5.4), "scute", pitch(-5)); B(b, 0, 0.7, -6.6, (6.0, 3.3, 4.6), "scute", pitch(-9)); B(b, 0, 0.2, -9.4, (4.2, 2.6, 3.0), "moss", pitch(-14)); B(b, 0, 2.7, -3.4, (3.2, 1.2, 7.2), "moss", pitch(-7)); B(b, 0, 3.5, -2.6, (0.8, 0.7, 7.6), "jade", pitch(-7))
    for sg in (1, -1):
        B(b, 3.3 * sg, 2.3, -4.4, (1.7, 1.3, 4.8), "ink", yaw(-9 * sg) @ pitch(-14)); B(b, 3.72 * sg, 1.2, -4.9, (0.5, 1.2, 2.0), "eye", pitch(-12)); B(b, 3.95 * sg, 1.2, -4.9, (0.3, 1.1, 0.4), "ink", pitch(-12)); B(b, 3.3 * sg, 0.2, -2.6, (1.4, 1.0, 6.0), "jade", yaw(5 * sg)); B(b, 1.4 * sg, 0.9, -10.7, (0.5, 0.4, 0.5), "ink")
        B(b, 2.0 * sg, -2.2, -8.6, (0.8, 3.6, 0.9), "claw", pitch(16)); B(b, 2.0 * sg, -4.2, -8.0, (0.45, 1.6, 0.5), "claw", pitch(24)); B(J, 1.6 * sg, -2.4, -7.6, (0.55, 1.7, 0.6), "claw"); B(b, 2.6 * sg, -0.9, -5.6, (0.5, 0.6, 7.6), "belly", yaw(6 * sg))
        for h_ in range(2): D.chain(b, q((1.6 + 1.6 * h_) * sg, 2.4 - 0.7 * h_, 0.6), F @ np.array([0.35 * sg, 0.55 - 0.3 * h_, 1.0]), F @ np.array([1.0, 0, 0]), [k * v for v in (1.6, 1.2, 0.8, 0.3)], [k * v for v in (1.5, 1.1, 0.7, 0.3)], [k * v for v in (3, 2.8, 2.2, 1.6)], 0, 9, ("ink", "scute", "jade", "pale"))
    B(b, 0, -1.4, -5.4, (4.6, 0.6, 7.6), "mouth"); B(J, 0, -2.6, -3.6, (5.6, 1.4, 8.0), "belly", pitch(3)); B(J, 0, -2.3, -8.4, (3.8, 1.2, 3.0), "belly", pitch(-4)); B(J, 0, -1.8, -5.0, (3.4, 0.5, 6.6), "mouth", pitch(2)); B(J, 0, -1.5, -10.4, (0.7, 0.3, 4.0), "mouth")
    for sg in (1, -1): B(J, 0.7 * sg, -1.5, -13.0, (0.4, 0.3, 2.2), "mouth", yaw(-22 * sg))

LINKS, LINK = 36, 8.0
@model("black_serpent", 12.0, HM, lit=HMLIT, pale=("belly",))
def black_serpent():
    """The Black Tortoise's serpent, jointed from end to end. It has no path of its own: at every moment the game bends it along the way
    its head has really gone (bw:k0..k6 sideways, bw:q0..q6 up and down; flow.js Stream)."""
    mo = {}; par = None; PR = "query.property('bw:{}')".format
    for i in range(LINKS):
        z = i * LINK; f = i / (LINKS - 1); b = bone(f"link{i}", par, (0, 0, z)); x = f * 6; j = min(5, int(x)); w = x - j
        if i: mo[b] = {"rotation": [f"{PR(f'q{j}')} * {1 - w:.3f} + {PR(f'q{j + 1}')} * {w:.3f}", f"{PR(f'k{j}')} * {1 - w:.3f} + {PR(f'k{j + 1}')} * {w:.3f}", 0]}
        k = bone(f"skin{i}", b, (0, 0, z)); g = float(np.interp(f, [0, 0.06, 0.3, 0.6, 1], [0.62, 0.72, 1.0, 0.8, 0.12])); W = 8.4 * g; c = np.array([0.0, 0, z + LINK / 2]); l = LINK * 1.34
        box(k, c, (W * 1.0, W * 0.62, l), I3, "scute"); box(k, c + [0, 0.06 * W, 0], (W * 0.72, W * 0.9, l), I3, "scute"); box(k, c + [0, -0.36 * W, 0], (W * 0.66, W * 0.32, l), I3, "belly")
        for q in (-0.36, -0.03, 0.3):                                                    # the scales: two rows to a link, lapped, each edge caught by the light
            zz = q * LINK; m = ("ink", "moss", "scute")[(i + int(q * 10 + 4) // 3) % 3]
            for sg in (1, -1): box(k, c + [sg * 0.46 * W, 0.1 * W, zz], (W * 0.14, W * 0.42, LINK * 0.4), yaw(-12 * sg), m); box(k, c + [sg * 0.27 * W, 0.41 * W, zz], (W * 0.4, W * 0.13, LINK * 0.4), roll(-32 * sg) @ pitch(8), m)
        box(k, c + [0, 0.53 * W, 0], (W * 0.2, W * 0.16, l * 0.8), pitch(6), "jade")
        for sg in (1, -1): box(k, c + [sg * 0.49 * W, -0.16 * W, 0], (W * 0.07 + 0.2, W * 0.07 + 0.2, l), I3, "jade")                       # (a jade line down each flank)
        if i % 2 == 0 and g > 0.3: D.chain(k, c + [0, 0.5 * W, 0], (0, 1, 0.9), (1, 0, 0), (W * 0.24, W * 0.18, W * 0.07), (W * 0.2, W * 0.15, W * 0.06), (W * 0.26, W * 0.26, W * 0.24), 0, 14, ("ink", "jade", "pale"))
        vis = f"math.max(0.001, math.clamp({PR('emerge')} - {i}, 0, 1))"; mo[k] = {"scale": vis, "rotation": [0, 0, f"math.sin({T} * 200 - {i * 24}) * 7"]}; par = b
    h = bone("head", "skin0", (0, 0, 2)); jw = bone("jaw", h, (0, -1.6, 1)); _snakehead(h, np.array([0, 0.4, -1.0]), I3, 1.12, jw); mo[jw] = {"rotation": [f"{PR('gape')} * 38", 0, 0]}; mo[h] = {"rotation": [f"-{PR('gape')} * 16", 0, 0]}
    return mo

@model("black_tortoise", 3.0, HM, lit=HMLIT, pale=("belly", "claw"))
def black_tortoise():
    """The Black Tortoise: a mountain of a beast heaving up out of the ground, the serpent wound about its shell. It rears, and brings its forefeet down."""
    mo = {}; rnd = np.random.default_rng(31); bone("root", None, (0, 0, 0)); H = bone("heave", "root", (0, 0, 22)); B = bone("body", H, (0, 20, 0)); C = np.array([0.0, 21.0, 0.0]); A = np.array([25.0, 18.0, 30.0])
    at = lambda th, ph: C + A * [math.cos(ph) * math.sin(th), math.sin(ph), -math.cos(ph) * math.cos(th)]                      # th: round from the front, ph: up from the rim
    def frame(p):
        n = D.unit((p - C) / A ** 2); z = np.array([0, 0, 1.0]); z = D.unit(z - (z @ n) * n); return np.stack([np.cross(n, z), n, z], axis=1)
    for k, r in enumerate((0.98, 0.95, 0.86, 0.7, 0.48)):                              # the mass of the shell under its plates
        y = (0.1, 0.3, 0.5, 0.7, 0.86)[k]; [box(B, C + [0, A[1] * y, 0], (2 * A[0] * r * math.cos(math.radians(a)), 4.4, 2 * A[2] * r * math.sin(math.radians(a))), I3, "ink") for a in (22, 38, 52, 68)]
    for z, r in ((-22, 7.4), (-11.5, 8.6), (0, 9.2), (11.5, 8.6), (22, 7.2)): y = A[1] * math.sqrt(max(0.05, 1 - (z / A[2]) ** 2)); p = C + [0, y + 0.4, z]; _hexplate(B, p, frame(p), r, 2.8, 1.25)
    for sg in (1, -1):
        for z, r in ((-17.5, 7.4), (-6, 8.4), (6, 8.4), (17.5, 7.4)): p = at(0, 0); q = math.sqrt(max(0.05, 1 - (z / A[2]) ** 2)); a = math.radians(38); p = C + [sg * A[0] * q * math.cos(a), A[1] * q * math.sin(a) + 0.6, z]; _hexplate(B, p, frame(p), r, 2.6, 1.15)
    for k in range(24):                                                                 # its rim: a skirt of plates, each with a jade lip, a spine to every third
        a = math.radians(k * 15); u = np.array([math.sin(a), 0, -math.cos(a)]); p = C + u * A * 1.03 + [0, 1.5, 0]; n = D.unit(u / A); F = frame_of(D.unit(np.cross([0, 1, 0], n)), n); box(B, p, (6.6, 4.4, 8.4), F, "scute" if k % 2 else "moss"); box(B, p + n * 3.0 - [0, 1.2, 0], (1.6, 1.5, 8.2), F, "jade")
        if k % 3 == 0: D.chain(B, p + n * 2.0, n + np.array([0, 0.25, 0]), np.cross(n, [0, 1, 0]), (4.4, 3.2, 1.8, 0.7), (3.2, 2.4, 1.4, 0.6), (3.2, 3, 2.8, 2.4), 0, 0, ("rock", "rock", "claw", "claw"))
    box(B, C + [0, -4.0, 0], (40, 5, 48), I3, "belly"); box(B, C + [0, -2.0, 0], (44, 4, 40), I3, "skin")
    for k in range(9): a = rnd.uniform(0, 6.28); ph = rnd.uniform(0.5, 1.2); p = at(a, ph); F = frame(p); [box(B, p + F @ np.array([rnd.uniform(-3, 3), 3.0, rnd.uniform(-3, 3)]), (rnd.uniform(1.4, 3.2), rnd.uniform(1, 2.6), rnd.uniform(1.4, 3.2)), F @ yaw(q * 40), ("moss", "rock", "moss")[q]) for q in range(3)]      # moss and stone grown on it
    for sx in (1, -1):                                                                  # four pillars of legs
        for sz in (-1, 1):
            r0 = np.array([sx * 18.5, 18, sz * 19 - 1.0]); L = bone(f"leg{'L' if sx > 0 else 'R'}{'F' if sz < 0 else 'B'}", B if sz < 0 else H, r0); path = [r0 + [0, 2, 0], r0 + [sx * 4.5, -6, sz * 2.5], r0 + [sx * 6, -15.5, sz * 2 - 1.5]]; D.rod(L, path, 5, (12.5, 11), (12.5, 11.5), (1, 0, 0), ("skin", "skin", "scute", "scute", "skin")); ft = path[-1]
            for q in range(3): box(L, path[1] + [sx * (3.4 - q * 0.2), 2.5 - q * 3.6, -2.0 * 1], (6.4, 3.2, 9.4), roll(-16 * sx), ("moss", "scute", "moss")[q])
            for q in range(6):                                                              # (hide of lapped scales down the front and the outside)
                f = q / 5; c = np.array(path[0]) * (1 - f) + np.array(path[2]) * f + [sx * 1.6 * math.sin(3.14 * f), 0, 0]
                for w_ in (-1, 0, 1): box(L, c + [w_ * 3.7, 0, -6.2 + 0.4 * abs(w_)], (3.9, 3.6, 1.5), pitch(-14) @ roll(6 * w_), ("moss", "scute", "ink")[(q + w_) % 3]); box(L, c + [sx * 6.3, -1.2, w_ * 3.6], (1.4, 3.4, 3.8), roll(-12 * sx), ("scute", "moss", "ink")[(q + w_) % 3])
            box(L, ft + [0, -1.0, -1.2], (13, 3.4, 14.5), I3, "skin")
            for q in (-1, 0, 1): D.chain(L, ft + [q * 4.0, -0.6, -7.4], (q * 0.16, -0.18, -1), (1, 0, 0), (3.2, 2.4, 1.0), (2.8, 2.0, 0.9), (2.6, 2.4, 2.0), 0, 0, ("claw",) * 3)
            if sz < 0: mo[L] = {"rotation": [f"-46 * {up(0.4, 0.72)} * (1 - {up(0.8, 0.9)})", 0, f"{-sx} * 10 * {up(0.4, 0.72)} * (1 - {up(0.8, 0.9)})"]}
    N = bone("neck", B, (0, 20, -26)); hc = np.array([0, 30.0, -47.0]); D.rod(N, [(0, 19, -22), (0, 21, -33), hc + [0, -2, 5]], 6, (15, 9.5), (13, 9), (1, 0, 0), ("skin", "scute", "skin", "scute", "skin", "skin"))
    for k in range(4): box(N, (0, 27.0 + 1.6 * k, -27.5 - 4.4 * k), (4.2 - 0.5 * k, 3.4, 3.6), pitch(35), "jade" if k % 2 else "moss")
    for k in range(6):
        for sg in (1, -1): f = k / 5; c = np.array([0, 20.0, -24.0]) * (1 - f) + (hc + [0, -1, 6]) * f; [box(N, c + [sg * (6.9 - 2.0 * f), 1.8 - 3.2 * q, 0], (1.4, 3.2, 3.9), yaw(-12 * sg) @ pitch(26), ("moss", "ink", "scute")[(k + q) % 3]) for q in range(3)]
    Hd = bone("head", N, hc + [0, 0, 5]); q = lambda x, y, z: hc + np.array([x, y, z], float); jw = bone("tjaw", Hd, q(0, -3, 2))
    box(Hd, q(0, 0.6, 0.6), (12.0, 9.4, 11), I3, "skin"); box(Hd, q(0, 1.0, -6.0), (9.4, 7.4, 6.6), pitch(-10), "skin"); box(Hd, q(0, 0.7, -9.6), (7.2, 5.8, 5.0), pitch(-14), "skin"); box(Hd, q(0, 5.4, -1.2), (9.6, 3.0, 12), pitch(-6), "scute"); box(Hd, q(0, 0.6, -12.2), (5.4, 4.4, 2.4), pitch(-20), "skin"); box(Hd, q(0, -2.0, -13.7), (3.0, 3.6, 1.8), pitch(-14), "claw"); box(Hd, q(0, -4.1, -13.6), (1.5, 2.2, 1.2), pitch(12), "claw"); [box(Hd, q(1.3 * z, 2.7, -12.2), (0.8, 0.6, 0.9), I3, "ink") for z in (1, -1)]
    box(jw, q(0, -5.2, -3.4), (8.8, 2.8, 12), pitch(3), "belly"); box(jw, q(0, -4.0, -10.0), (5.4, 2.0, 4.4), pitch(-6), "skin"); box(jw, q(0, -3.5, -11.9), (3.6, 1.6, 1.6), pitch(-10), "claw"); box(jw, q(0, -3.6, -4.0), (7, 0.8, 10), I3, "mouth"); mo[jw] = {"rotation": [f"{up(0.35, 0.6)} * 22 * (1 - {up(0.86, 1.0)}) + {up(1.05, 1.25)} * 22 * {gone(1.9, 2.2)}", 0, 0]}
    for sg in (1, -1):
        box(Hd, q(5.6 * sg, 4.0, -5.4), (2.4, 1.3, 7.0), yaw(-10 * sg) @ pitch(-8), "scute"); box(Hd, q(5.5 * sg, 1.9, -6.6), (0.8, 2.3, 3.6), pitch(-10), "eye"); box(Hd, q(5.85 * sg, 1.9, -6.8), (0.5, 2.1, 0.7), pitch(-10), "ink")
        D.chain(Hd, q(3.6 * sg, 6.2, 2.0), (0.5 * sg, 0.65, 1.0), (1, 0, 0), (3.6, 3.0, 2.2, 1.4, 0.6), (3.4, 2.8, 2.0, 1.3, 0.6), (4.2, 4.2, 4, 3.6, 3), 0, -9, ("rock", "rock", "jade", "jade", "pale"))      # (horns, bending up)
        for k in range(3): D.chain(jw, q((1.4 + 1.7 * k) * sg, -6.4, -6.0 + 2.6 * k), (0.12 * sg, -1, 0.25), (1, 0, 0), (1.7, 1.4, 0.9, 0.4), (1.2, 1, 0.8, 0.4), (3.0 - 0.3 * k,) * 4, 0, 14, ("moss", "moss", "jade", "pale"))      # (a beard of moss)
    Tl = bone("tail", H, (0, 17, 28)); D.rod(Tl, [(0, 17, 26), (0, 13, 38), (3, 8, 48)], 6, (8, 1.5), (7, 1.4), (1, 0, 0), ("skin", "scute", "skin", "scute", "moss", "jade")); mo[Tl] = {"rotation": [0, f"math.sin({T} * 300) * 14", 0]}
    # the serpent: twice about the shell, up over its shoulder, its head reared beside the tortoise's own
    S1 = bone("coil", B, C); path = [C + A * [m_ * math.cos(ph) * math.sin(th), 0.0, -m_ * math.cos(ph) * math.cos(th)] + [0, A[1] * 1.1 * math.sin(ph) + 3.2 + 3.4 * math.sin(f * 17) * (1 - f), 0] for f, th, ph, m_ in ((f, math.radians(200 + 400 * f), 0.10 + 1.05 * math.sin(math.pi * 0.5 * f) ** 1.6 * (1 - 0.35 * f), 1.13 + 0.05 * math.sin(f * 23)) for f in np.linspace(0, 1, 24))]
    e0 = path[0]; path = [e0 + [13, 5, 13], e0 + [9, 0, 10], e0 + [4, -1, 5], *path[1:]]                                # (its tail's end, loose, curling up off the rim)
    D.rod(S1, path, 52, (0.8, 6.8), (0.8, 6.2), (0, 1, 0), tuple("ink" if k % 4 == 3 else "moss" if k % 4 == 1 else "scute" for k in range(52)), overlap=0.35)
    P_ = D.spline(path, 53)
    for k in range(3, 52):
        d = P_[k + 1] - P_[k]; o = D.unit((P_[k] - C) / A ** 2); w_ = 0.8 + 5.8 * k / 52; c = (P_[k] + P_[k + 1]) / 2; F = frame_of(d, np.cross(o, d)); box(S1, c + o * w_ * 0.3 - [0, w_ * 0.42, 0], (w_ * 0.6, w_ * 0.34, np.linalg.norm(d) * 1.12), F, "belly")
        if k % 2: u = D.unit(o + [0, 0.7, 0]); D.chain(S1, c + u * w_ * 0.5, u - D.unit(d) * 0.7, d, (w_ * 0.42, w_ * 0.26, 0.4), (w_ * 0.2, w_ * 0.16, 0.3), (w_ * 0.22,) * 3, 0, 0, ("moss", "jade", "pale"))      # (belly pale below, a saw of fins along its back)
    Sn = bone("rear", S1, path[-1]); e = path[-1]; hs = e + np.array([13.0, 17.0, -15.0]); D.rod(Sn, [e, e + [9, 7, 2], e + [15, 14, -3], hs], 9, (7.2, 6.0), (6.6, 5.6), (1, 0, 0), tuple("ink" if k % 4 == 3 else "moss" if k % 4 == 1 else "scute" for k in range(9))); Sh = bone("shead", Sn, hs); sj = bone("sjaw", Sh, hs + [0, -2, 0]); _snakehead(Sh, hs + [0, 0.5, -1], yaw(-10) @ pitch(-6), 1.25, sj)
    mo[Sn] = {"rotation": [f"math.sin({T} * 260) * 7", f"math.sin({T} * 210) * 9", 0]}; mo[Sh] = {"rotation": [f"math.sin({T} * 260 - 50) * 8", f"math.sin({T} * 210 - 60) * 12", 0]}; mo[sj] = {"rotation": [f"18 + math.sin({T} * 500) * 14", 0, 0]}
    # up out of the ground, back on its haunches, and down: the ground jumps under it
    rear = f"({up(0.36, 0.72)} * (1 - {up(0.8, 0.9)}))"
    mo["root"] = {"position": [0, f"-72 * (1 - {up(0, 0.4, 0.1)}) - 76 * (1 - {gone(2.4, 2.95)})", 0], "scale": f"math.max(0.001, {up(0, 0.06)} * {gone(2.9, 2.98)})"}
    mo[H] = {"rotation": [f"-27 * {rear} + 5 * math.sin(math.clamp(({T} - 0.88) / 0.4, 0, 1) * 180)", 0, f"math.sin({T} * 1900) * 1.2 * {up(0.88, 0.9)} * {gone(0.9, 1.3)}"]}; mo[N] = {"rotation": [f"12 * {rear} - 20 * {up(1.0, 1.25)} * {gone(1.8, 2.3)}", f"math.sin({T} * 130) * 6", 0]}; mo[Hd] = {"rotation": [f"-10 * {rear} + 6 * math.sin({T} * 180)", 0, 0]}
    for k in range(18):                                                                 # the ground it comes up through
        a = k * 20 + rnd.uniform(-7, 7); u = circle(a) * [38, 0, 44]; b = bone(f"clod{k}", "root", u); r_ = rnd.uniform(4, 8); bb = bone(f"slab{k}", None, u); box(bb, u + [0, 1.0, 0], (r_ * 1.3, r_ * 0.7, r_), yaw(-a) @ roll(rnd.uniform(18, 44)), "rock"); box(bb, u + [0, 2.4, 0], (r_ * 0.8, r_ * 0.3, r_ * 0.7), yaw(-a) @ roll(rnd.uniform(18, 44)), "moss" if k % 3 else "jade"); mo[bb] = {"scale": f"math.max(0.001, {up(0.02 + 0.008 * k, 0.2 + 0.008 * k, 0.4)} * {gone(2.4, 2.9)})", "position": [0, f"{6 + k % 5 * 3} * math.sin(math.clamp(({T} - {0.88 + 0.004 * k:.3f}) / 0.45, 0, 1) * 180)", 0]}
    return mo

@model("jade_spires", 1.9, HM, lit=HMLIT)
def jade_spires():
    """Spires of obsidian driven up out of the ground, leaning the way the blow went, veined and tipped with jade."""
    mo = {}; rnd = np.random.default_rng(14); bone("root", None, (0, 0, 0))
    for i, (x, z, L, w, lx, lz) in enumerate(((0, 0, 62, 13, 0.05, -0.16), (-13, 5, 44, 10.5, -0.36, -0.1), (13, 3, 48, 11, 0.34, -0.14), (-6, -13, 34, 9, -0.18, -0.55), (8, -14, 30, 8.5, 0.25, -0.6), (-19, -5, 22, 7, -0.7, -0.25), (20, -7, 24, 7.4, 0.7, -0.3), (3, 14, 32, 8.6, 0.1, 0.34))):
        r0 = np.array([x, -4.0, z]); sink = bone(f"sink{i}", "root", r0); b = bone(f"spire{i}", sink, r0); d = D.unit([lx, 1, lz]); wide = D.unit(np.cross(d, [0.3, 0, 1.0])); N = 9; p = r0.copy(); tw = rnd.uniform(0, 50)
        for k in range(N):                                                             # a crystal: nine storeys, each a square and one turned in it, drawing in evenly, jade showing through more the higher
            f = k / (N - 1); l = L / N; ww = w * float(np.interp(f, [0, 0.4, 0.75, 1], [1, 0.88, 0.62, 0.34])); c = p + d * l / 2; F = frame_of(d, wide) @ roll(tw)
            box(b, c, (ww, ww, l * 1.1), F, "rock" if k == 0 else "ink" if k < 3 else "scute"); box(b, c, (ww * 0.98, ww * 0.98, l * 1.08), F @ roll(45), "rock" if k == 0 else "scute" if k < 3 else "moss")
            if k: box(b, c + F[:, 0] * ww * 0.44, (ww * 0.22, ww * 0.62, l * 1.12), F, "moss" if k < 6 else "jade"); box(b, c - F[:, 1] * ww * 0.44, (ww * 0.62, ww * 0.22, l * 1.12), F, "moss" if k < 7 else "jade")      # (two faces that catch the light)
            for q in range(4): e_ = F @ roll(90 * q + 22.5); box(b, c + e_[:, 0] * ww * 0.63, (0.4 + ww * 0.05, 0.5 + ww * 0.04, l * 1.12), e_, "jade" if q else "pale")
            p = p + d * l
        F = frame_of(d, wide) @ roll(tw); ww = w * 0.34; box(b, p + d * ww * 0.1, (ww * 0.96, ww * 0.9, ww * 1.5), F @ pitch(38), "jade"); box(b, p + d * ww * 0.55 + F[:, 1] * ww * 0.12, (ww * 0.55, ww * 0.3, ww * 1.5), F @ pitch(38), "pale")      # (its end broken off slantwise)
        t = 0.03 * i
        for q in range(4): a = rnd.uniform(0, 360); u = circle(a); s_ = rnd.uniform(3, 6); box(sink, r0 + u * w * 0.8 + [0, 4.6, 0], (s_, s_ * 0.7, s_), yaw(a) @ roll(30), "rock" if q else "moss")
        mo[sink] = {"position": [0, f"-{L + 8:.0f} * (1 - {up(t, t + 0.16, 0.16)}) - {L + 8:.0f} * (1 - {gone(1.35 + 0.02 * i, 1.85)})", 0], "scale": f"math.max(0.001, {up(t, t + 0.03)} * {gone(1.84, 1.88)})"}; mo[b] = {"rotation": [f"math.sin({T} * 2200) * 1.4 * {gone(0.16 + t, 0.5)}", 0, 0]}
        for q in range(5):                                                               # lesser crystals crowding its foot, leaning away from it
            u = circle(72 * q + 31 * i); h_ = w * float(rnd.uniform(0.9, 1.9)); d2 = D.unit(u * float(rnd.uniform(0.35, 0.8)) + [0, 1, 0]); p2 = r0 + u * w * 0.72 + [0, 2.5, 0]; F2 = frame_of(d2, np.cross(d2, [0.2, 0, 1]))
            for z, (ww2, m, m2) in enumerate(((0.34, "ink", "scute"), (0.27, "scute", "moss"), (0.17, "jade", "jade"))): c = p2 + d2 * h_ * (0.17 + 0.33 * z); box(sink, c, (w * ww2, w * ww2, h_ * 0.4), F2, m); box(sink, c, (w * ww2, w * ww2, h_ * 0.39), F2 @ roll(45), m2)
            box(sink, p2 + d2 * h_ * 1.04, (w * 0.08, w * 0.08, h_ * 0.2), F2 @ roll(20), "pale")
    for k in range(16):
        a = k * 137.5; r = 8 + k; p = np.array([math.cos(a) * r, 6, math.sin(a) * r]); b = bone(f"chip{k}", "root", p); s_ = rnd.uniform(1.4, 3.2); box(b, p, (s_, s_ * 1.6, s_), roll(30) @ pitch(40), ("rock", "jade", "ink", "pale")[k % 4]); h_ = rnd.uniform(26, 58); q = f"math.clamp(({T} - 0.04) / 0.95, 0, 1)"; mo[b] = {"position": [f"{math.cos(a) * 26:.1f} * {q}", f"{h_:.0f} * 4 * {q} * (1 - {q})", f"{math.sin(a) * 26:.1f} * {q}"], "rotation": [f"{T} * {300 + 30 * k}", f"{T} * 200", 0], "scale": f"math.max(0.001, {up(0.03, 0.08)} * {gone(0.7, 1.0)})"}
    return mo

@model("shell_dome", 5.6, HM, lit=HMLIT)
def shell_dome():
    """The Tortoise's shell raised over whoever stands in it: six-sided cells of jade seams, each seam shared by the two cells it parts,
    nothing in them, so that one sees out. It closes from the ground up; a light runs down it from the crown every second or so; at the
    end it opens from the crown, cell by cell, and is flung away."""
    mo = {}; bone("root", None, (0, 0, 0)); R = 56.0; g = (1 + 5 ** 0.5) / 2; turn = bone("turn", "root", (0, 0, 0)); mo[turn] = {"rotation": [0, f"{T} * 9", 0]}
    # the cells: an icosahedron's corners and the middles of its edges, a corner at the crown; a seam runs between two that touch
    top = D.unit(np.array([0, 1, g])); X = D.unit(np.cross(top, [1.0, 0, 0])); B_ = np.stack([np.cross(top, X), top, X])
    V = [B_ @ D.unit(np.array(v, float)) for a in (1, -1) for b_ in (g, -g) for v in ((0, a, b_), (a, b_, 0), (b_, 0, a))]
    tri = [(a, b_, c) for a in range(12) for b_ in range(a + 1, 12) for c in range(b_ + 1, 12) if min(V[a] @ V[b_], V[b_] @ V[c], V[a] @ V[c]) > 0.4]
    cells, faces = [*V], []; mid = {}
    def m_(a, b_):
        k = (min(a, b_), max(a, b_))
        if k not in mid: mid[k] = len(cells); cells.append(D.unit(V[a] + V[b_]))
        return mid[k]
    for a, b_, c in tri: x, y, z = m_(a, b_), m_(b_, c), m_(a, c); faces += [(a, x, z), (b_, x, y), (c, y, z), (x, y, z)]
    ctr = [D.unit(sum(cells[i] for i in f)) * R for f in faces]; seams = {}
    for n_, f in enumerate(faces):
        for a, b_ in ((0, 1), (1, 2), (0, 2)): seams.setdefault(tuple(sorted((f[a], f[b_]))), []).append(n_)
    made = {}; rays = {}
    def cell(i):
        if i not in made:
            u = cells[i]; f = max(0.0, u[1]); b = made[i] = bone(f"cell{i}", turn, u * R); t = 0.06 + 0.42 * f + 0.02 * (i % 4); q = up(t, t + 0.32, 0.14); t2 = 4.72 + 0.42 * (1 - f) + 0.015 * (i % 5); z = f"math.clamp(({T} - {t2:.3f}) / 0.5, 0, 1)"
            mo[b] = {"position": [f"{u[0] * 44:.1f} * {z} * {z} - {u[0] * 10:.1f} * (1 - {q})", f"{u[1] * 40 + 8:.1f} * {z} * {z} - 16 * (1 - {q})", f"{u[2] * 44:.1f} * {z} * {z} - {u[2] * 10:.1f} * (1 - {q})"],
                     "rotation": [f"{u[2] * 95:.1f} * {z} * {z}", 0, f"{u[0] * 95:.1f} * {z} * {z}"], "scale": f"math.max(0.001, {q} * (1 - {z} * {z} * {z}))"}
        return made[i]
    nodes = set()
    for (a, b_), (f0, f1) in seams.items():
        P, Q = ctr[f0], ctr[f1]
        if P[1] < Q[1]: P, Q = Q, P
        if P[1] <= 0.5: continue
        if Q[1] < 0: Q = P + (Q - P) * (P[1] / (P[1] - Q[1]))
        own = a if cells[a][1] >= cells[b_][1] else b_; b = cell(own); d = Q - P; l = np.linalg.norm(d); c = (P + Q) / 2; u = D.unit(c); F = frame_of(d, np.cross(u, d))
        box(b, c * 0.985, (9.0, 0.9, l * 0.92), F, "scute"); box(b, c * 0.993, (6.0, 1.0, l * 0.96), F, "moss"); box(b, c * 1.0, (2.3, 1.7, l * 1.02), F, "jade")
        j = min(5, int((1 - max(0.0, u[1])) * 6)); ray = rays.setdefault(j, bone(f"ray{j}", turn, (0, 0, 0))); box(ray, c * 1.004, (1.5, 1.9, l * 1.03), F, "pale")
        for e, n_ in ((P, f0 if ctr[f0] is P else f1), (Q, None)):
            if n_ is not None and n_ not in nodes: nodes.add(n_); n1 = D.unit(e); z_ = D.unit(np.cross(n1, [0.3, 0.1, 1.0])); disc(b, e * 1.004, 2.3, 1.9, "jade", 3, np.stack([np.cross(n1, z_), n1, z_], axis=1))
    for j, ray in rays.items(): mo[ray] = {"scale": f"math.max(0.001, ({T} > 0.9 && {T} < 4.7 ? 0.972 + 0.036 * math.clamp(math.sin({T} * 300 - {j * 32}) * 2.2 - 0.9, 0, 1) : 0.001))"}      # (sunk in the seam but where the light is passing)
    G = bone("ground", "root", (0, 0, 0)); hoop(G, (0, 0.6, 0), 56.5, 2.6, 1.4, "jade", 36); hoop(G, (0, 0.5, 0), 59.5, 2.4, 1.0, "scute", 36, phase=5); hoop(G, (0, 0.5, 0), 52.6, 0.9, 0.8, "pale", 36)
    for k in range(12): u = circle(k * 30); box(G, u * 63.5 + [0, 0.45, 0], (6.5, 0.8, 2.0), frame_of(np.cross(u, [0, 1, 0]), u), "jade" if k % 2 else "pale")
    W_ = bone("scutes", "root", (0, 0, 0)); [_hexplate(W_, circle(k * 20) * 73 + [0, 0.8, 0], yaw(-k * 20), 9.6 if k % 2 else 7.6, 1.5, 1.2, True) for k in range(18)]; mo[W_] = {"rotation": [0, f"{T} * 7", 0], "scale": [f"math.max(0.01, {up(0.1, 0.55, 0.06)} * (1 + 0.25 * (1 - {gone(5.0, 5.5)})))", f"math.max(0.01, {gone(5.0, 5.5)})", f"math.max(0.01, {up(0.1, 0.55, 0.06)} * (1 + 0.25 * (1 - {gone(5.0, 5.5)})))"]}      # (scutes lying round it on the ground)
    mo[G] = {"rotation": [0, f"-{T} * 14", 0], "scale": [f"math.max(0.01, {up(0, 0.35)} * (1 + 0.25 * (1 - {gone(5.0, 5.5)})))", f"math.max(0.01, {gone(5.0, 5.5)})", f"math.max(0.01, {up(0, 0.35)} * (1 + 0.25 * (1 - {gone(5.0, 5.5)})))"]}
    return mo

@model("shell_shock", 1.4, HM, lit=HMLIT)
def shell_shock():
    """The ground turned to a tortoise's back: six-sided plates heaving up ring after ring, a wave running out under them, and settling again."""
    mo = {}; rnd = np.random.default_rng(19); bone("root", None, (0, 0, 0)); r = 9.2; step = r * 2.04
    cells = [(q, w) for q in range(-3, 4) for w in range(-3, 4) if abs(q + w) <= 3]
    for i, (q, w) in enumerate(cells):
        ring_ = max(abs(q), abs(w), abs(q + w)); x, z = step * (q + w / 2), step * w * math.sqrt(3) / 2; d_ = math.hypot(x, z); u = np.array([x, 0, z]) / (d_ or 1)
        c = np.array([x, 0.0, z]); b = bone(f"plate{i}", "root", c); _hexplate(b, c, yaw(0), r, 2.4, 1.2, ring_ < 3); disc(b, c - [0, 4.6, 0], r * 0.84, 8.0, "rock", 3)
        t = 0.02 + ring_ * 0.13; hgt = (20, 31, 26, 16)[ring_] * (1.0 + 0.06 * (i % 3 - 1)); p_ = f"math.clamp(({T} - {t:.3f}) / 0.5, 0, 1)"; hop = f"math.sin(180 * {p_} * (2 - {p_}))"; tl = 27 * hgt / 26
        mo[b] = {"position": [0, f"{hgt:.1f} * {hop} - 8 * (1 - {up(t, t + 0.1)}) - 9 * (1 - {gone(0.92 + 0.05 * ring_, 1.2 + 0.05 * ring_)})", 0], "rotation": [f"{u[2] * tl:.1f} * {hop}", 0, f"{u[0] * tl:.1f} * {hop}"], "scale": f"math.max(0.001, {up(t, t + 0.08)} * {gone(0.94 + 0.05 * ring_, 1.27)})"}
    for k in range(20):
        a = k * 137.5; r_ = 12 + k * 1.6; p = np.array([math.cos(a) * r_, 5, math.sin(a) * r_]); b = bone(f"chip{k}", "root", p); s_ = rnd.uniform(1.3, 3.0); box(b, p, (s_, s_, s_ * 1.4), roll(30) @ pitch(40), ("jade", "rock", "pale")[k % 3]); t = 0.05 + r_ / 130; q = f"math.clamp(({T} - {t:.3f}) / 0.7, 0, 1)"; mo[b] = {"position": [f"{math.cos(a) * 16:.1f} * {q}", f"{rnd.uniform(90, 170):.0f} * {q} * (1 - {q})", f"{math.sin(a) * 16:.1f} * {q}"], "rotation": [f"{T} * {250 + 30 * k}", 0, f"{T} * 220"], "scale": f"math.max(0.001, {up(t, t + 0.05)} * {gone(t + 0.4, t + 0.7)})"}
    return mo

VIEW = {"tiger_crag": (150, 26, 2.2, 14), "ember_spire": (150, 6, 2.0, 56), "sea_crown": (150, 18, 2.4, 22), "tiger_maw": (150, 24, 2.2, 26), "tiger_gale": (150, 18, 2.8, 30), "ember_crown": (150, 18, 2.4, 32), "tiger_axe": (158, 6, 2.0, 74), "tiger_fissure": (150, 24, 2.4, 10), "ember_seal": (150, 34, 2.0, 0), "ember_bloom": (150, 14, 1.7, 72), "black_serpent": (120, 20, 1.5, 0), "black_tortoise": (150, 16, 4.2, 26), "jade_spires": (150, 16, 4.6, 26), "shell_dome": (150, 18, 2.9, 24), "shell_shock": (150, 32, 3.2, 6), "flame_vortex": (150, 14, 2.6, 52), "flame_plumes": (150, 26, 2.4, 22), "phoenix_chick": (145, 24, 4.4, 4), "tiger_swipe": (0, 16, 4.2, 0), "storm_cloud": (150, -24, 2.1, 0), "water_stream": (120, 20, 1.5, 0), "sky_bolt": (150, 6, 1.6, 110), "tiger_rift": (155, 6, 3.0, 40), "ember_vortex": (150, 14, 2.4, 54), "black_hole": (150, 14, 5.0, 30), "galaxy": (150, 28, 3.3, 20), "whale": (150, 10, 4.4, 30), "lotus": (150, 30, 5.6, 10), "clock": (155, 8, 3.9, 41), "azure_wave": (150, 24, 4.0, 10), "ember_plumes": (172, 24, 2.4, 20), "tiger_fangs": (150, 24, 4.6, 10)}
def _sky(im):
    a = np.asarray(im).copy(); bg = (np.abs(a.astype(int) - (10, 16, 36)).sum(-1) < 4); g = np.linspace(0, 1, a.shape[0])[:, None, None]; sky = np.broadcast_to(np.array((104, 134, 172)) * (1 - g) + np.array((66, 78, 88)) * g, a.shape); a[bg] = sky[bg]; return Image.fromarray(a)
def _strip(name):
    tex, _, _ = build(name); mo = build.motion; y, p, k, cy = VIEW[name]; posed.air = name in RX.AIR; L = MODELS[name]["life"]; W, H = 440, 400; out = Image.new("RGB", (W * 6, H)); n = build.cubes
    for i, f in enumerate(((0.03, 0.12, 0.2, 0.35, 0.6, 0.78) if name == "tiger_swipe" else (0.07, 0.16, 0.3, 0.4, 0.6, 0.8) if name == "sky_bolt" else (0.1, 0.22, 0.36, 0.52, 0.7, 0.88))):
        V, UV, Q = posed(mo, L * f); im = D.render(V, UV, Q, tex, y, p, k, (W, H), np.array([0.0, cy, 0.0])); out.paste(im, (i * W, 0))
    big = Image.new("RGB", (1320, 700))
    for i, (yy, pp, kk) in enumerate(((y, p, 1.65), (y - 60, 4, 1.65))): V, UV, Q = posed(mo, L * 0.5); big.paste(D.render(V, UV, Q, tex, yy, pp, k * kk, (660, 700), np.array([0.0, cy, 0.0])), (i * 660, 0))
    return name, _sky(out), _sky(big), n, len(BONES)
def preview(path, names):
    from multiprocessing import Pool
    with Pool(min(8, len(names))) as p: rows = p.map(_strip, names)
    out = Image.new("RGB", (440 * 6, 400 * len(rows)))
    for i, (n, a, b, c, k) in enumerate(rows): out.paste(a, (0, 400 * i)); b.save(path.replace(".png", f"_{n}.png")); print(n, c, "cubes", k, "bones")
    out.save(path)

posed.air = False
if __name__ != "__main__": sys.modules.setdefault("spectacle3d", sys.modules[__name__])
else: sys.modules["spectacle3d"] = sys.modules["__main__"]
import tigeraxe, beastfx3d
import colossus3d as CO
import rexfx3d as RX, rexmore3d as RM                                                    # (what Rex's Masterworks call up: registered with the rest)

RM._again("tide_crown", {"ink": beastfx3d.rgb("061430 0a1c3c 0c264e 0d3260 0f3f74"), "abyss": beastfx3d.rgb("0a1c3c 0b2a58 0b3a72 0d4c8c 146ca8"), "deep": beastfx3d.rgb("0b3a72 0d4c8c 146ca8 1d82b8 2a9cc8"), "blue": beastfx3d.rgb("146ca8 2a9cc8 48b4d2 6cccdc 98dce2"), "pale": beastfx3d.rgb("48b4d2 6cccdc 98dce2 cdeee6 e2f2e6"), "foam": beastfx3d.rgb("cdeee6 e2f2e6 f0f3e4 f8f4e2 fffbee"), "bolt": beastfx3d.rgb("d8b45c ecd088 f6e6b4 f8f4e2 fffbee")})
RM._again("levi_crown", {"ink": beastfx3d.rgb("030f0d 06201c 082a25 0a342e 0c4038"), "abyss": beastfx3d.rgb("06201c 0a342e 0c4038 105844 147058"), "deep": beastfx3d.rgb("0c4038 105844 147058 268864 3aa070"), "blue": beastfx3d.rgb("147058 3aa070 62b45c 8ccc48 b0de6c"), "pale": beastfx3d.rgb("62b45c 8ccc48 b0de6c d2ee8c e6f4b4"), "foam": beastfx3d.rgb("d2ee8c e6f4b4 f0f6c8 f8f8dc fffff0"), "bolt": beastfx3d.rgb("ff9c10 ffb838 ffd468 ffeca4 ffffff")})

import domain3d as DM                                                                     # (the Black Dragon's)
import blow3d as BL, gods3d as GD, leap3d as LP, anew3d as AN
RX.NAMES.update(GD.NAMES); VIEW.update(GD.VIEW); RX.NAMES.update(LP.NAMES); VIEW.update(LP.VIEW); RX.NAMES.update(AN.NAMES); VIEW.update(AN.VIEW); CO.COLOSSI = CO.COLOSSI + tuple(LP.NAMES) + tuple(AN.NAMES)
RX.NAMES.update(BL.BLOWS); VIEW.update(BL.VIEW); RX.NAMES.update(CO.NAMES); RX.NAMES.update(DM.NAMES); CO.COLOSSI = CO.COLOSSI + DM.COLOSSI; VIEW.update(DM.VIEW); RX.AIR = tuple(RX.AIR) + ("ember_sun", "black_cut")
VIEW.update({"great_wave": (125, 8, 1.35, 52), "storm_bolt": (150, 4, 1.7, 88), "hex_field": (150, 24, 1.7, 14), "stone_eye": (155, 6, 3.0, 0), "stone_patch": (150, 26, 6.0, 2), "stone_crust": (150, 10, 7.0, 18), "crust_burst": (150, 10, 3.6, 20), "tiger_ridge": (140, 16, 1.25, 40), "ember_sun": (150, 8, 2.2, 0)})
SHELVED = ("drake_skull", "drake_cleft")                                  # (made, and kept for later: the red dragon goes into no pack yet)
def write(rp, blockbench=None):
    for sub in ("models/entity", "textures/entity", "animations"): os.makedirs(os.path.join(rp, sub), exist_ok=True)
    for name in MODELS:
        if name in SHELVED: continue
        tex, geo, anim = build(name); tex.save(os.path.join(rp, "textures", "entity", f"bw_{name}.png"))
        if name in burnaway.WHEN or name in burnaway.CALLED: posed.air = name in burnaway.BIRDS or name in RX.AIR; [im.save(os.path.join(rp, "textures", "entity", f"bw_{name}_b{i + 1}.png")) for i, im in enumerate(burnaway.stages(name, tex, *posed(build.motion, (burnaway.WHEN.get(name) or (0.6,))[0])))]; posed.air = False
        json.dump(geo, open(os.path.join(rp, "models", "entity", f"bw_{name}.geo.json"), "w"), separators=(",", ":")); json.dump(anim, open(os.path.join(rp, "animations", f"bw_{name}.animation.json"), "w"), indent=1)
        if blockbench: tex.save(os.path.join(blockbench, f"{name}.png")); json.dump(geo, open(os.path.join(blockbench, f"{name}.geo.json"), "w"), separators=(",", ":")); json.dump(anim, open(os.path.join(blockbench, f"{name}.animation.json"), "w"), indent=1)

if __name__ == "__main__":
    preview(sys.argv[1] if len(sys.argv) > 1 else "spectacle3d.png", sys.argv[2:] or list(MODELS))
