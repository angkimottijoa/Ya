"""The Ravener: a four-armed beast. Its model, texture and animations are all made here, from code.
Bone layout: root > waist > body > head > jaw, two pairs of arms on the body (the big upper pair `rightArm`/`leftArm`,
the smaller lower pair `rightArm2`/`leftArm2`, each with a forearm), legs under root, a two-piece tail on the waist.
The model's rest pose is already the hunched stance (bind rotations), and animations are written as offsets from it,
so they look the same whether the game adds them to the idle animation or replaces it."""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from rig import _rot, _mat, flip

HIDE, BELLY, BONE, DARK, GLOW = "hide", "belly", "bone", "dark", "glow"
def claws(x0, y, z, n, w, h, step):
    return [((x0 + i * step, y, z), (w, h, w + 0.5), BONE) for i in range(n)]

# name: (parent, pivot, cubes [(origin, size, kind)], bind rotation)
BONES = {
    "root": (None, (0, 0, 0), [], (0, 0, 0)),
    "waist": ("root", (0, 20, 0), [((-5, 17, -3), (10, 5, 6), DARK)], (6, 0, 0)),
    "body": ("waist", (0, 22, 0), [((-6, 22, -3.5), (12, 7, 7), BELLY), ((-9, 29, -5), (18, 10, 10), HIDE),
                                   ((-1, 39, 1), (2, 3, 2), BONE), ((-1, 35, 5), (2, 2, 3), BONE), ((-1, 30, 5), (2, 2, 2), BONE)], (16, 0, 0)),
    "head": ("body", (0, 38, -3), [((-4, 37, -10), (8, 8, 8), HIDE),
                                   ((-6, 44, -6), (2, 2, 3), BONE), ((-7, 46, -8), (2, 4, 2), BONE),
                                   ((4, 44, -6), (2, 2, 3), BONE), ((5, 46, -8), (2, 4, 2), BONE)], (-18, 0, 0)),
    "jaw": ("head", (0, 38, -4), [((-3.5, 35.5, -10.5), (7, 2, 6), DARK), ((-3, 37, -10.5), (1, 1.5, 1), BONE), ((2, 37, -10.5), (1, 1.5, 1), BONE)], (0, 0, 0)),
    "rightArm": ("body", (-10, 36, 0), [((-15, 25, -3), (6, 12, 6), HIDE), ((-15.5, 35, -3.5), (7, 4, 7), DARK)], (-6, 0, 26)),
    "rightForearm": ("rightArm", (-12, 25, 0), [((-15.5, 12, -3.5), (7, 13, 7), HIDE), ((-16, 14, -4), (8, 3, 8), GLOW)] + claws(-15.5, 8, -3.5, 3, 1.5, 4, 2.75), (-30, 0, -6)),
    "leftArm": ("body", (10, 36, 0), [((9, 25, -3), (6, 12, 6), HIDE), ((8.5, 35, -3.5), (7, 4, 7), DARK)], (-6, 0, -26)),
    "leftForearm": ("leftArm", (12, 25, 0), [((8.5, 12, -3.5), (7, 13, 7), HIDE), ((8, 14, -4), (8, 3, 8), GLOW)] + claws(8.5, 8, -3.5, 3, 1.5, 4, 2.75), (-30, 0, 6)),
    "rightArm2": ("body", (-7, 27, -1), [((-10.5, 18, -3), (4, 9, 4), HIDE)], (-40, 0, 12)),
    "rightForearm2": ("rightArm2", (-8.5, 18, -1), [((-10.5, 9, -3), (4, 9, 4), BELLY)] + claws(-10.5, 6.5, -3, 3, 1, 2.5, 1.5), (-55, 0, 0)),
    "leftArm2": ("body", (7, 27, -1), [((6.5, 18, -3), (4, 9, 4), HIDE)], (-40, 0, -12)),
    "leftForearm2": ("leftArm2", (8.5, 18, -1), [((6.5, 9, -3), (4, 9, 4), BELLY)] + claws(6.5, 6.5, -3, 3, 1, 2.5, 1.5), (-55, 0, 0)),
    "rightLeg": ("root", (-4, 19, 0), [((-7.5, 9, -3.5), (7, 11, 7), HIDE)], (-34, 0, 5)),
    "rightShin": ("rightLeg", (-4, 9.5, 0), [((-6.5, 0, -2.5), (5, 10, 5), DARK)], (62, 0, 0)),
    "rightFoot": ("rightShin", (-4, 1, 0), [((-7, -1, -6), (6, 2, 8), HIDE)] + claws(-7, -1, -7.5, 3, 1.5, 1.5, 2.25), (-28, 0, 0)),
    "leftLeg": ("root", (4, 19, 0), [((0.5, 9, -3.5), (7, 11, 7), HIDE)], (-34, 0, -5)),
    "leftShin": ("leftLeg", (4, 9.5, 0), [((1.5, 0, -2.5), (5, 10, 5), DARK)], (62, 0, 0)),
    "leftFoot": ("leftShin", (4, 1, 0), [((1, -1, -6), (6, 2, 8), HIDE)] + claws(1, -1, -7.5, 3, 1.5, 1.5, 2.25), (-28, 0, 0)),
    "tail": ("waist", (0, 19, 3), [((-2, 17, 3), (4, 4, 8), HIDE)], (-24, 0, 0)),
    "tail2": ("tail", (0, 19, 11), [((-1.5, 17.5, 11), (3, 3, 8), DARK), ((-1, 18, 19), (2, 2, 3), BONE)], (14, 0, 0)),
}
BIND = {n: list(b[3]) for n, b in BONES.items()}

# ---------------------------------------------------------------- forward kinematics (same conventions as rig.py)
def fk(pose):
    out = {}
    def world(name):
        if name in out: return out[name]
        parent, pivot, _, _ = BONES[name]
        p = flip(pivot)
        pos = flip(pose.get("root_pos", (0, 0, 0))) if name == "root" else np.zeros(3)
        M = _mat(np.eye(3), p + pos) @ _mat(_rot(*pose.get(name, BIND[name])), np.zeros(3)) @ _mat(np.eye(3), -p)
        out[name] = (world(parent) @ M) if parent else M
        return out[name]
    for n in BONES: world(n)
    return out
def lowest(pose):
    q = dict(pose); q["root_pos"] = (0, 0, 0); m = fk(q); low = 1e9
    for b in ("rightFoot", "leftFoot", "rightShin", "leftShin"):
        for o, s, _ in BONES[b][2]:
            for i in (0, 1):
                for j in (0, 1):
                    for k in (0, 1):
                        c = flip(np.array(o, float) + np.array(s, float) * (i, j, k))
                        low = min(low, (m[b] @ np.append(c, 1))[1])
    return low
LIFT = -lowest({})              # the whole model is raised by this much so the rest pose stands on the ground

# ---------------------------------------------------------------- geometry + texture
TEX = 128
def build_model(identifier, texture_path):
    rnd = random.Random(7)
    img = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    PAL = {HIDE: (58, 40, 78), BELLY: (96, 70, 104), BONE: (226, 214, 186), DARK: (30, 22, 44), GLOW: (214, 60, 255)}
    cx = cy = shelf = 0
    bones = []
    for name, (parent, pivot, cubes, bind) in BONES.items():
        b = {"name": name, "pivot": [pivot[0], pivot[1] + LIFT, pivot[2]]}
        if parent: b["parent"] = parent
        if any(bind): b["rotation"] = list(bind)
        out = []
        for o, s, kind in cubes:
            sx, sy, sz = (math.ceil(v) for v in s)
            w, h = 2 * (sx + sz), sz + sy
            if cx + w > TEX: cx, cy, shelf = 0, cy + shelf, 0
            assert cy + h <= TEX, "texture too small for the beast"
            base = PAL[kind]
            for y in range(cy, cy + h):
                for x in range(cx, cx + w):
                    if kind == GLOW: v = 0.8 + 0.2 * ((x + y) % 2)
                    elif kind == BONE: v = 0.86 + 0.14 * rnd.random()
                    else: v = 0.72 + 0.28 * rnd.random() - 0.12 * ((x * 3 + y) % 5 == 0)
                    img.putpixel((x, y), tuple(min(255, int(k * v)) for k in base) + (255,))
            if name == "head" and s == (8, 8, 8):          # the face (front = north face): four eyes and a brow
                fx, fy = cx + sz, cy + sz
                for ex, ey in ((1, 2), (5, 2), (2, 4), (4, 4)):
                    for dx in (0, 1): img.putpixel((fx + ex + dx, fy + ey), (255, 70, 235, 255))
                for x in range(8): img.putpixel((fx + x, fy), PAL[DARK] + (255,))
            if name == "body" and s == (18, 10, 10):       # a glowing scar across the chest
                fx, fy = cx + sz, cy + sz
                for i in range(12): img.putpixel((fx + 3 + i, fy + 2 + i // 2), PAL[GLOW] + (255,))
            out.append({"origin": [o[0], o[1] + LIFT, o[2]], "size": list(s), "uv": [cx, cy]})
            cx += w; shelf = max(shelf, h)
        if out: b["cubes"] = out
        bones.append(b)
    img.save(texture_path)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": identifier, "texture_width": TEX, "texture_height": TEX,
                        "visible_bounds_width": 7, "visible_bounds_height": 6, "visible_bounds_offset": [0, 2, 0]},
        "bones": bones}]}

# ---------------------------------------------------------------- poses
SHORT = dict(w="waist", b="body", h="head", j="jaw", ra="rightArm", rf="rightForearm", la="leftArm", lf="leftForearm",
             rb="rightArm2", rg="rightForearm2", lb="leftArm2", lg="leftForearm2", rl="rightLeg", rs="rightShin",
             ll="leftLeg", ls="leftShin", t="tail", t2="tail2")
def Q(base=None, **kw):
    """A full pose: absolute bone rotations (a bare number is the x rotation), plus `rp`, an extra root offset."""
    p = dict(base) if base else {k: list(BIND[v]) for k, v in SHORT.items()} | {"rp": [0, 0, 0]}
    for k, v in kw.items(): p[k] = [float(v), 0.0, 0.0] if isinstance(v, (int, float)) else list(v)
    return p
B = Q()
def to_rig(p):
    q = {SHORT[k]: p[k] for k in SHORT}
    q["root_pos"] = (p["rp"][0], -lowest(q) - LIFT + p["rp"][1], p["rp"][2])
    return q
def crouch(a):      # deeper bend of both legs, 0..1
    return dict(rl=[-34 - 26 * a, 0, 5], rs=62 + 44 * a, ll=[-34 - 26 * a, 0, -5], ls=62 + 44 * a)
def stride(a):      # right foot forward
    return dict(rl=[-34 - 24 * a, 0, 5], rs=62 + 10 * a, ll=[-34 + 30 * a, 0, -5], ls=62 + 8 * a)

ANIMS = {}
def anim(name, keys, loop=False):
    ANIMS[name] = dict(length=keys[-1][0], keys=keys, loop=loop)

HANG = dict(ra=[-6, 0, 26], rf=[-30, 0, -6], la=[-6, 0, -26], lf=[-30, 0, 6])
LOW = dict(rb=[-40, 0, 12], rg=-55, lb=[-40, 0, -12], lg=-55)

# four claws, one after another: upper right, upper left, lower right, lower left
r1w = Q(B, ra=[-160, 0, 55], rf=-75, b=[6, 34, 0], h=[-14, -20, 0], j=18, **stride(0.3))
r1 = Q(r1w, ra=[-62, 0, -18], rf=-12, la=[-160, 0, -55], lf=-75, b=[26, -28, 0], h=[-22, 20, 0], **stride(0.8))
r2 = Q(r1, la=[-62, 0, 18], lf=-12, ra=[-10, 0, 40], rf=-50, rb=[-130, 0, 45], rg=-85, b=[26, 28, 0], h=[-22, -20, 0], **stride(0.5))
r3 = Q(r2, rb=[-58, 0, -22], rg=-8, lb=[-130, 0, -45], lg=-85, la=[-10, 0, -40], lf=-50, b=[30, -26, 0], h=[-24, 18, 0], **stride(0.9))
r4 = Q(r3, lb=[-58, 0, 22], lg=-8, rb=[-30, 0, 20], rg=-60, b=[32, 26, 0], h=[-24, -18, 0], j=30, **stride(0.6))
anim("rv.rend", [(0, B), (0.18, r1w), (0.30, r1), (0.50, r2), (0.70, r3), (0.90, r4), (1.08, r4), (1.4, B)])

# the upper pair crosses in an X, then the lower pair rakes upward through it
xw = Q(B, w=-6, b=[-8, 0, 0], h=-34, j=24, ra=[-105, 0, 100], rf=-45, la=[-105, 0, -100], lf=-45, rb=[24, 0, 24], rg=-95, lb=[24, 0, -24], lg=-95, **crouch(0.3))
x1 = Q(xw, w=10, b=[32, 0, 0], h=-30, ra=[-84, 0, -46], rf=-18, la=[-84, 0, 46], lf=-18, **stride(0.7))
x2 = Q(x1, b=[20, 0, 0], h=-20, rb=[-118, 0, -28], rg=-18, lb=[-118, 0, 28], lg=-18, j=34)
anim("rv.cross", [(0, B), (0.30, xw), (0.36, xw), (0.45, x1), (0.60, x2), (0.80, x2), (1.0, B)])

# it rears up on all its height and brings four fists down
s0 = Q(B, b=36, h=-30, **crouch(0.7))
up = Q(B, w=-16, b=[-24, 0, 0], h=-44, j=36, ra=[-188, 0, 22], rf=-34, la=[-188, 0, -22], lf=-34, rb=[-165, 0, 16], rg=-44, lb=[-165, 0, -16], lg=-44,
       rl=[-14, 0, 5], rs=30, ll=[-14, 0, -5], ls=30, t=[-50, 0, 0], rp=[0, 2, 0])
dn = Q(B, w=22, b=[46, 0, 0], h=-52, j=10, ra=[-52, 0, 12], rf=-6, la=[-52, 0, -12], lf=-6, rb=[-48, 0, 8], rg=-8, lb=[-48, 0, -8], lg=-8, t=[10, 0, 0], **crouch(0.9))
anim("rv.slam", [(0, B), (0.25, s0), (0.55, up), (0.68, Q(up, b=[-28, 0, 0])), (0.75, dn), (1.12, dn), (1.5, B)])

# the pounce: coiled, airborne with every claw forward, then down on the prey
p0 = Q(B, w=14, b=40, h=-40, ra=[52, 0, 32], rf=-40, la=[52, 0, -32], lf=-40, rb=[36, 0, 20], rg=-70, lb=[36, 0, -20], lg=-70, **crouch(1.0))
p1 = Q(B, w=-4, b=[-8, 0, 0], h=-30, j=34, ra=[-165, 0, 28], rf=-52, la=[-165, 0, -28], lf=-52, rb=[-140, 0, 18], rg=-60, lb=[-140, 0, -18], lg=-60,
       rl=[-78, 0, 5], rs=110, ll=[-70, 0, -5], ls=104, t=[-46, 0, 0], rp=[0, 9, -2])
p2 = Q(B, w=18, b=[40, 0, 0], h=-48, ra=[-56, 0, -6], rf=-10, la=[-56, 0, 6], lf=-10, rb=[-52, 0, -4], rg=-12, lb=[-52, 0, 4], lg=-12, **crouch(0.8), rp=[0, 0, -3])
anim("rv.pounce", [(0, B), (0.22, p0), (0.30, p0), (0.44, p1), (0.58, p1), (0.65, p2), (0.92, p2), (1.2, B)])

# the rift: all four claws drawn back high on one side, raked through the ground, and the tear runs ahead
f0 = Q(B, b=[-2, 38, 0], h=[-20, -30, 0], j=20, ra=[-172, 0, 34], rf=-40, la=[-140, 0, 44], lf=-56, rb=[-134, 0, 34], rg=-50, lb=[-112, 0, 34], lg=-60, **stride(0.2))
f1 = Q(B, w=18, b=[44, -22, 0], h=[-46, 16, 0], ra=[-42, 0, -12], rf=-6, la=[-42, 0, 12], lf=-6, rb=[-38, 0, -8], rg=-8, lb=[-38, 0, 8], lg=-8, **crouch(0.8))
f2 = Q(B, w=6, b=[18, -8, 0], h=-26, j=34, ra=[-100, 0, 12], rf=-14, la=[-100, 0, -12], lf=-14, rb=[-92, 0, 8], rg=-20, lb=[-92, 0, -8], lg=-20, **stride(0.6))
anim("rv.rift", [(0, B), (0.35, f0), (0.50, f0), (0.60, f1), (0.72, f2), (1.10, f2), (1.5, B)])

# the roar that opens its second phase
o0 = Q(B, b=34, h=-20, **crouch(0.6))
o1 = Q(B, w=-12, b=[-28, 0, 0], h=-50, j=42, ra=[-24, 0, 84], rf=-56, la=[-24, 0, -84], lf=-56, rb=[-34, 0, 62], rg=-66, lb=[-34, 0, -62], lg=-66, t=[-56, 0, 0], **crouch(0.2))
o2 = Q(o1, b=[-24, 5, 0], h=[-46, -6, 0], j=36, ra=[-28, 0, 88], la=[-20, 0, -80])
o3 = Q(o1, b=[-26, -5, 0], h=[-48, 6, 0], j=44, ra=[-20, 0, 80], la=[-28, 0, -88])
anim("rv.roar", [(0, B), (0.30, o0), (0.52, o1), (0.70, o2), (0.88, o3), (1.06, o2), (1.24, o1), (1.6, B)])

# the short preparation before every move: it sinks and bares its claws
rd = Q(B, w=10, b=26, h=-30, j=18, ra=[8, 0, 38], rf=-44, la=[8, 0, -38], lf=-44, rb=[-30, 0, 22], rg=-70, lb=[-30, 0, -22], lg=-70, **crouch(0.5))
anim("rv.ready", [(0, B), (0.16, rd), (0.6, rd)])
# the ultimate's charge: a deep crouch, four claws gathered at the chest, shaking with the strain, then rising
h0 = Q(B, w=16, b=34, h=-16, j=8, ra=[-72, 0, -22], rf=-86, la=[-72, 0, 22], lf=-86, rb=[-62, 0, -16], rg=-96, lb=[-62, 0, 16], lg=-96, t=[-40, 0, 0], **crouch(0.95))
h1 = Q(h0, b=[32, 4, 0], h=[-18, -5, 0], ra=[-76, 0, -18], la=[-68, 0, 26])
h2 = Q(h0, b=[36, -4, 0], h=[-14, 5, 0], ra=[-68, 0, -26], la=[-76, 0, 18])
h3 = Q(h0, w=2, b=[10, 0, 0], h=-40, j=40, ra=[-110, 0, 60], rf=-60, la=[-110, 0, -60], lf=-60, rb=[-90, 0, 40], rg=-70, lb=[-90, 0, -40], lg=-70, **crouch(0.4))
anim("rv.charge", [(0, B), (0.35, h0), (0.6, h1), (0.85, h2), (1.1, h1), (1.35, h2), (1.6, h0), (1.8, h3)])

# defending: a blow swatted aside on crossed forearms, and a spring backwards
anim("rv.parry", [(0, B), (0.08, Q(B, w=-4, b=[6, 0, 0], h=-26, j=20, ra=[-96, 0, -44], rf=-72, la=[-96, 0, 44], lf=-72, rb=[-70, 0, -20], rg=-80, lb=[-70, 0, 20], lg=-80, **crouch(0.4))),
                  (0.22, Q(B, w=-8, b=[2, 0, 0], h=-30, j=26, ra=[-80, 0, 30], rf=-50, la=[-80, 0, -30], lf=-50, **crouch(0.3))), (0.45, B)])
anim("rv.hop", [(0, B), (0.08, Q(B, w=12, b=30, **crouch(0.9))),
                (0.2, Q(B, w=-8, b=[4, 0, 0], h=-30, ra=[-40, 0, 50], la=[-40, 0, -50], rl=[-60, 0, 5], rs=80, ll=[-50, 0, -5], ls=76, t=[-50, 0, 0], rp=[0, 5, 2])),
                (0.34, Q(B, w=10, b=26, **crouch(0.7))), (0.42, B)])

# reactions
anim("rv.hit", [(0, B), (0.08, Q(B, w=-6, b=[4, 6, 0], h=[-34, 8, 0], j=20, ra=[-14, 0, 40], la=[-14, 0, -40])), (0.3, B)])
g = Q(B, w=-18, b=[-10, 10, 0], h=[-40, 10, 0], j=30, ra=[-70, 0, 70], rf=-50, la=[-40, 0, -80], lf=-40, rb=[-70, 0, 40], lb=[-60, 0, -44], **stride(-0.5), rp=[0, 0, 3])
anim("rv.stagger", [(0, B), (0.14, g), (0.50, Q(g, w=-12, b=[-4, 4, 0])), (0.9, B)])
n = Q(B, w=26, b=42, h=18, j=14, ra=[4, 0, 10], rf=-6, la=[4, 0, -10], lf=-6, rb=[-10, 0, 6], rg=-14, lb=[-10, 0, -6], lg=-14, t=[8, 0, 0], **crouch(0.6))
anim("rv.stun", [(0, n), (1.0, Q(n, w=[24, 0, 4], b=[40, 6, 0], h=[22, 0, 6])), (2.0, n)], loop=True)
k0 = Q(B, w=22, b=48, h=-50, ra=[-54, 0, 8], rf=-4, la=[-54, 0, -8], lf=-4, **crouch(0.9))
k1 = Q(k0, b=38, h=-38, j=26, ra=[-62, 0, 8], rf=-20, la=[-62, 0, -8], lf=-20, **crouch(0.7))
k2 = Q(B, w=-14, b=[-14, 0, 0], h=-40, j=34, ra=[-150, 0, 40], rf=-40, la=[-150, 0, -40], lf=-40, rp=[0, 0, 2])
anim("rv.stuck", [(0, B), (0.10, k0), (0.42, k0), (0.54, k1), (0.68, k0), (0.86, k1), (1.0, k0), (1.18, k2), (1.32, k2), (1.6, B)])

num = lambda v: round(float(v), 2)
def emit():
    """Bedrock animations. Rotations are offsets from the bind pose; `root` only moves (the game turns the mob)."""
    out = {}
    for name, a in ANIMS.items():
        bones = {b: {"rotation": {}} for b in SHORT.values()}
        pos = {}
        for t, pose in a["keys"]:
            k = str(round(float(t), 3)); r = to_rig(pose)
            for b in SHORT.values(): bones[b]["rotation"][k] = [num(r[b][i] - BIND[b][i]) for i in range(3)]
            pos[k] = [num(v) for v in r["root_pos"]]
        bones["root"] = {"position": pos}
        out[f"animation.bw.{name}"] = {"loop": True, "animation_length": a["length"], "override_previous_animation": True, "bones": bones}
    # always running on the client: breath, gait and gaze, all as small offsets
    out["animation.bw.rv.idle"] = {"loop": True, "bones": {
        "body": {"rotation": ["math.sin(query.life_time * 110) * 2.2", 0, 0]},
        "jaw": {"rotation": ["6 + math.sin(query.life_time * 110) * 5", 0, 0]},
        "rightArm": {"rotation": [0, 0, "math.sin(query.life_time * 110) * 3"]}, "leftArm": {"rotation": [0, 0, "-math.sin(query.life_time * 110) * 3"]},
        "rightForearm2": {"rotation": ["math.sin(query.life_time * 170) * 6", 0, 0]}, "leftForearm2": {"rotation": ["math.cos(query.life_time * 170) * 6", 0, 0]},
        "tail": {"rotation": [0, "math.sin(query.life_time * 80) * 16", 0]}, "tail2": {"rotation": [0, "math.sin(query.life_time * 80 - 50) * 20", 0]}}}
    out["animation.bw.rv.walk"] = {"loop": True, "bones": {
        "rightLeg": {"rotation": ["variable.bw_walk * 0.9", 0, 0]}, "leftLeg": {"rotation": ["-variable.bw_walk * 0.9", 0, 0]},
        "rightShin": {"rotation": ["math.max(0, -variable.bw_walk) * 0.6", 0, 0]}, "leftShin": {"rotation": ["math.max(0, variable.bw_walk) * 0.6", 0, 0]},
        "rightArm": {"rotation": ["-variable.bw_walk * 0.6", 0, 0]}, "leftArm": {"rotation": ["variable.bw_walk * 0.6", 0, 0]},
        "rightArm2": {"rotation": ["variable.bw_walk * 0.4", 0, 0]}, "leftArm2": {"rotation": ["-variable.bw_walk * 0.4", 0, 0]},
        "body": {"rotation": ["math.abs(variable.bw_walk) * 0.12", "variable.bw_walk * 0.12", 0]}}}
    out["animation.bw.rv.look"] = {"loop": True, "bones": {"head": {"rotation": ["query.target_x_rotation * 0.7", "query.target_y_rotation * 0.7", 0]}}}
    return out

# ---------------------------------------------------------------- offline preview
COL = {HIDE: (88, 62, 118), BELLY: (128, 98, 138), BONE: (230, 220, 195), DARK: (50, 38, 70), GLOW: (225, 80, 255)}
FACES = [((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)),
         ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))]
def draw(d, pose, ox, oy, cam, scale):
    m = fk(pose); c = np.array(cam, float); c /= np.linalg.norm(c); fwd = -c
    right = np.cross(fwd, (0, 1, 0)); right /= np.linalg.norm(right); upv = np.cross(right, fwd)
    polys = []
    for name, (_, _, cubes, _) in BONES.items():
        for o, s, kind in cubes:
            o2 = np.array(o, float) + (0, LIFT, 0); s2 = np.array(s, float)
            M = m[name] @ _mat(np.eye(3), (0, 0, 0))
            cs = [(M @ np.append(flip(o2 - (0, LIFT, 0) + s2 * (i, j, k)), 1))[:3] + (0, LIFT, 0) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
            for idx, nrm in FACES:
                wn = m[name][:3, :3] @ flip(nrm)
                if np.dot(wn, fwd) >= 0: continue
                pts = [cs[i] for i in idx]
                shade = 0.55 + 0.45 * max(0, np.dot(wn, np.array([0.3, 0.8, -0.5]) / 0.99))
                polys.append((np.mean([np.dot(p, fwd) for p in pts]), [(ox + np.dot(p, right) * scale, oy - np.dot(p, upv) * scale) for p in pts],
                              tuple(int(v * shade) for v in COL[kind])))
    for _, pts, col in sorted(polys, key=lambda t: -t[0]): d.polygon(pts, fill=col, outline=(18, 14, 24))
def sample(name, t):
    keys = ANIMS[name]["keys"]
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0 or 1)
            return {k: [a[k][i] + (b[k][i] - a[k][i]) * u for i in range(3)] for k in a}
    return keys[-1][1]
def sheet(path, names, cols=7, cell=(190, 200), scale=2.6):
    img = Image.new("RGB", (cols * cell[0], len(names) * cell[1] * 2), (40, 40, 48)); d = ImageDraw.Draw(img)
    for r, nme in enumerate(names):
        L = ANIMS[nme]["length"]
        for v, cam in enumerate([(0.7, 0.35, -1.0), (1.0, 0.15, 0.05)]):
            y = (r * 2 + v) * cell[1] + cell[1] - 16
            d.line([(0, y), (img.width, y)], fill=(90, 92, 100))
            for i in range(cols): draw(d, to_rig(sample(nme, L * i / (cols - 1))), i * cell[0] + cell[0] / 2, y, cam, scale)
        d.text((4, r * 2 * cell[1] + 3), nme, fill=(255, 230, 120))
    img.save(path)

if __name__ == "__main__":
    import sys
    sheet(sys.argv[1], sys.argv[2:] or list(ANIMS))
