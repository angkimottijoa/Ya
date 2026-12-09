"""The two giants (docs/bosses.md): the Thorn-Crowned King and the Coil Sovereign. Models, textures, idle animations
and offline previews, all made here from code - every joint is a bone.

Conventions are the game's and rig.py's: model units (1/16 block before the entity's scale), +y up, the model faces -z,
its right side is -x. A cube may be turned about a pivot of its own (horns, scythes and thorns are chains of such
cubes). Both models are drawn at twice their authored size (client entity scale 2.0).
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw
from rig import _rot, _mat, flip

SCALE = 2.0


class Rig:
    def __init__(self, name, tex, palette):
        self.name, self.tex, self.pal = name, tex, palette
        self.bones = {}          # name -> dict(parent, pivot, bind, cubes)

    def bone(self, name, parent, pivot, bind=(0, 0, 0)):
        self.bones[name] = dict(parent=parent, pivot=tuple(map(float, pivot)), bind=tuple(map(float, bind)), cubes=[])
        return name

    def cube(self, bone, origin, size, kind, rot=None, pivot=None, inflate=0.0):
        self.bones[bone]["cubes"].append(dict(o=tuple(map(float, origin)), s=tuple(map(float, size)), kind=kind,
                                              rot=tuple(rot) if rot else None, pivot=tuple(pivot) if pivot else None, inflate=inflate))

    def spar(self, bone, p, rot, length, w, kind, d=None):
        """A bar from point p, pointing where `rot` turns +y. Returns its far end."""
        d = d or w
        self.cube(bone, (p[0] - w / 2, p[1], p[2] - d / 2), (w, length, d), kind, rot=rot, pivot=p)
        return tuple(np.array(p) + axis(rot) * length)

    def curve(self, bone, p, rot, n, length, w0, w1, bend, kind, d0=None, d1=None):
        """A horn, a thorn, a blade: n bars end to end, each turned `bend` further and a little thinner."""
        rot = np.array(rot, float); p = np.array(p, float)
        for i in range(n):
            f = i / max(1, n - 1); w = w0 + (w1 - w0) * f
            d = (d0 + (d1 - d0) * f) if d0 is not None else w
            end = self.spar(bone, tuple(p), tuple(rot), length, w, kind, d)
            p = p + (np.array(end) - p) * 0.82; rot = rot + np.array(bend, float)
        return tuple(p), tuple(rot)

    # ---- kinematics
    def fk(self, pose=None):
        pose = pose or {}; out = {}
        def world(n):
            if n in out: return out[n]
            b = self.bones[n]; p = flip(b["pivot"])
            pos = flip(pose.get("root_pos", (0, 0, 0))) if b["parent"] is None else np.zeros(3)
            off = flip(pose.get("pos", {}).get(n, (0, 0, 0)))
            r = np.array(b["bind"]) + np.array(pose.get(n, (0, 0, 0)))
            M = _mat(np.eye(3), p + pos + off) @ _mat(_rot(*r), np.zeros(3)) @ _mat(np.eye(3), -p)
            out[n] = (world(b["parent"]) @ M) if b["parent"] else M
            return out[n]
        for n in self.bones: world(n)
        return out

    def point(self, mats, bone, p):
        v = (mats[bone] @ np.append(flip(p), 1.0))[:3]
        return np.array((-v[0], v[1], v[2]))                  # back in model space (x to the model's left)

    # ---- geometry + texture
    def build(self, identifier, texture_path, bounds=(12, 10)):
        T = self.tex; img = Image.new("RGBA", (T, T), (0, 0, 0, 0)); rnd = random.Random(11)
        cx = cy = shelf = 0; bones = []; count = 0
        for name, b in self.bones.items():
            jb = {"name": name, "pivot": list(b["pivot"])}
            if b["parent"]: jb["parent"] = b["parent"]
            if any(b["bind"]): jb["rotation"] = list(b["bind"])
            cubes = []
            for c in b["cubes"]:
                sx, sy, sz = (max(1, math.ceil(v)) for v in c["s"])
                w, h = 2 * (sx + sz), sz + sy
                if cx + w > T: cx, cy, shelf = 0, cy + shelf, 0
                assert cy + h <= T, f"{self.name}: texture too small"
                paint(img, cx, cy, sx, sy, sz, c["kind"], self.pal, rnd)
                jc = {"origin": [round(v, 3) for v in c["o"]], "size": [round(v, 3) for v in c["s"]], "uv": [cx, cy]}
                if c["rot"]: jc["rotation"] = [round(v, 2) for v in c["rot"]]; jc["pivot"] = [round(v, 3) for v in c["pivot"]]
                if c["inflate"]: jc["inflate"] = c["inflate"]
                cubes.append(jc); cx += w; shelf = max(shelf, h); count += 1
            if cubes: jb["cubes"] = cubes
            bones.append(jb)
        img.save(texture_path)
        self.count = count
        return {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": identifier, "texture_width": T, "texture_height": T,
                            "visible_bounds_width": bounds[0], "visible_bounds_height": bounds[1], "visible_bounds_offset": [0, bounds[1] / 2 - 1, 0]},
            "bones": bones}]}

    # ---- preview
    def draw(self, d, pose, ox, oy, cam, scale, light=(0.35, 0.8, -0.5), gain=1.0):
        m = self.fk(pose); c = np.array(cam, float); c /= np.linalg.norm(c); fwd = -c
        right = np.cross(fwd, (0, 1, 0)); right /= np.linalg.norm(right); upv = np.cross(right, fwd)
        L = np.array(light, float); L /= np.linalg.norm(L); polys = []
        for name, b in self.bones.items():
            for cu in b["cubes"]:
                M = m[name]
                if cu["rot"]:
                    cp = flip(cu["pivot"]); M = M @ _mat(np.eye(3), cp) @ _mat(_rot(*cu["rot"]), np.zeros(3)) @ _mat(np.eye(3), -cp)
                o, s = np.array(cu["o"]) - cu["inflate"], np.array(cu["s"]) + 2 * cu["inflate"]
                cs = [(M @ np.append(flip(o + s * (i, j, k)), 1))[:3] for i in (0, 1) for j in (0, 1) for k in (0, 1)]
                for idx, nrm in FACES:
                    wn = M[:3, :3] @ flip(nrm)
                    if np.dot(wn, fwd) >= 0: continue
                    pts = [cs[i] for i in idx]
                    shade = 0.42 + 0.58 * max(0.0, float(np.dot(wn, L * (-1, 1, 1))))
                    col = self.pal[cu["kind"]][0]
                    if cu["kind"] in GLOWS: shade = 1.0
                    polys.append((np.mean([np.dot(p, fwd) for p in pts]), [(ox + np.dot(p, right) * scale, oy - np.dot(p, upv) * scale) for p in pts],
                                  tuple(min(255, int(v * shade * (1.0 if cu["kind"] in GLOWS else gain))) for v in col)))
        for _, pts, col in sorted(polys, key=lambda t: -t[0]):
            d.polygon(pts, fill=col, outline=tuple(int(v * 0.55) for v in col))


FACES = [((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)),
         ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))]
GLOWS = {"rift", "eye", "ember"}


def axis(rot):
    """Where a cube's +y points once turned by `rot` (model space)."""
    v = _rot(*rot) @ np.array((0.0, 1.0, 0.0))
    return np.array((-v[0], v[1], v[2]))


def paint(img, cx, cy, sx, sy, sz, kind, pal, rnd):
    """One cube's box-UV patch: the kind's colour and pattern, lit from above, every face edged a little darker."""
    base, style = pal[kind]
    faces = [(sz, 0, sx, sz, 1.18), (sz + sx, 0, sx, sz, 0.62),                       # top, bottom
             (0, sz, sz, sy, 0.86), (sz, sz, sx, sy, 1.0), (sz + sx, sz, sz, sy, 0.80), (2 * sz + sx, sz, sx, sy, 0.72)]
    for fx, fy, fw, fh, lit in faces:
        for y in range(fh):
            for x in range(fw):
                v = lit; gx, gy = cx + fx + x, cy + fy + y
                if style == "scale":
                    row = y // 2; off = (row % 2)
                    v *= 0.80 + 0.26 * (((x + off) % 3) != 0) - 0.10 * (y % 2) + 0.08 * rnd.random()
                elif style == "plate":
                    v *= 0.84 + 0.16 * rnd.random() - 0.16 * (rnd.random() < 0.06) + 0.22 * (rnd.random() < 0.03)
                    if fh > 5 and y % 5 == 4: v *= 0.72
                elif style == "flesh":
                    v *= 0.82 + 0.14 * rnd.random() + 0.12 * math.sin(x * 1.3 + y * 0.4)
                elif style == "bone":
                    v *= 0.88 + 0.12 * rnd.random() - 0.10 * (x % 4 == 3)
                elif style == "blade":
                    v *= 0.72 + 0.18 * rnd.random() + 0.5 * (y == 0 or x == 0)
                elif style == "cloth":
                    v *= 0.70 + 0.30 * rnd.random() - 0.16 * (x % 2) - 0.25 * (y / max(1, fh - 1)) * rnd.random()
                elif style == "glow":
                    v = 0.82 + 0.18 * ((x + y) % 2)
                if style != "glow" and (x == 0 or y == 0 or x == fw - 1 or y == fh - 1) and min(fw, fh) > 2: v *= 0.80
                if style != "glow" and fh > 3: v *= 1.06 - 0.16 * y / (fh - 1)
                img.putpixel((gx, gy), tuple(max(0, min(255, int(k * v))) for k in base) + (255,))


def mx(o, s):
    """A cube mirrored to the model's left side."""
    return (-(o[0] + s[0]), o[1], o[2])


def mr(r):
    return (r[0], -r[1], -r[2])


# =====================================================================================================================
# The Thorn-Crowned King: 57.6 units tall as authored (7.2 blocks at scale 2)
# =====================================================================================================================
KING_PAL = {"iron": ((62, 62, 76), "plate"), "dark": ((36, 36, 48), "plate"), "trim": ((122, 96, 58), "plate"), "thorn": ((84, 82, 98), "bone"),
            "blade": ((70, 72, 86), "blade"), "cloth": ((58, 20, 26), "cloth"), "rift": ((120, 200, 255), "glow"), "eye": ((170, 225, 255), "glow"),
            "leather": ((46, 34, 30), "cloth")}


def king():
    R = Rig("king", 512, KING_PAL)
    R.bone("root", None, (0, 0, 0))
    # ---- hips and the skirt of plates
    R.bone("waist", "root", (0, 27, 0))
    R.cube("waist", (-4.5, 25, -2.5), (9, 4, 5), "iron"); R.cube("waist", (-5, 27.5, -3), (10, 1.5, 6), "trim")
    R.cube("waist", (-1.5, 24, -3.2), (3, 3, 1), "trim")
    for x, w, h, z in ((-3, 6, 8, -3.2), (-5.4, 2.4, 6.5, -2.2), (3, 2.4, 6.5, -2.2)):
        R.bone(f"tasset{x}", "waist", (x + w / 2, 25, z), (6, 0, 0)); R.cube(f"tasset{x}", (x, 25 - h, z), (w, h, 0.8), "dark"); R.cube(f"tasset{x}", (x, 25 - h - 1.5, z), (w, 1.5, 0.8), "trim")
        R.spar(f"tasset{x}", (x + w / 2, 25 - h - 1.5, z + 0.4), (180, 0, 0), 2.5, 1.0, "thorn")
    R.bone("tassetBack", "waist", (0, 25, 2.6), (-8, 0, 0)); R.cube("tassetBack", (-4, 17, 2.4), (8, 8, 0.8), "dark")
    # ---- the chest, split down the middle, something cold showing through
    R.bone("chest", "waist", (0, 29, 0), (4, 0, 0))
    R.cube("chest", (-4, 28.5, -2.6), (8, 5.5, 5.2), "dark"); R.cube("chest", (-4.4, 30, -2.9), (8.8, 1.2, 5.8), "trim")
    R.cube("chest", (-6.5, 34, -3.6), (13, 8, 7.2), "iron")
    R.cube("chest", (-6.5, 34, -4.1), (5.6, 8, 0.6), "iron"); R.cube("chest", (0.9, 34, -4.1), (5.6, 8, 0.6), "iron")           # two breast plates
    R.cube("chest", (-0.9, 34.5, -3.9), (1.8, 7, 0.5), "rift")
    for i, y in enumerate((35, 37, 39)):                                                                                  # ribs of plate over the rift
        R.cube("chest", (-2.6, y, -4.4), (1.9, 0.8, 0.6), "trim"); R.cube("chest", (0.7, y, -4.4), (1.9, 0.8, 0.6), "trim")
    R.cube("chest", (-6.9, 41.2, -3.9), (13.8, 1.4, 7.8), "trim")                                                        # collar
    for x in (-5.5, -3, 3, 5.5): R.spar("chest", (x, 42.4, 2.5), (-24, 0, -x * 4), 4.5, 1.0, "thorn")                     # thorns off the back of the collar
    for y in (31, 35, 38): R.spar("chest", (0, y, 3.6), (-70, 0, 0), 3.2, 1.0, "thorn")                                   # the spine
    # ---- neck, helm, and the crown it grew into
    R.bone("neck", "chest", (0, 42, 0)); R.cube("neck", (-1.6, 41.5, -1.6), (3.2, 3, 3.2), "dark")
    R.bone("head", "neck", (0, 44, 0))
    R.cube("head", (-3, 44, -3.2), (6, 6.5, 6.2), "iron"); R.cube("head", (-3.3, 46.2, -3.5), (6.6, 1.0, 1.0), "dark")     # helm, brow
    R.cube("head", (-2.2, 45.6, -3.45), (1.6, 0.7, 0.4), "eye"); R.cube("head", (0.6, 45.6, -3.45), (1.6, 0.7, 0.4), "eye")
    R.cube("head", (-0.4, 43.2, -3.9), (0.8, 4.4, 1.0), "trim")                                                           # nasal bar
    R.cube("head", (-3.4, 43.2, -2.8), (1.0, 3.6, 3.2), "dark"); R.cube("head", (2.4, 43.2, -2.8), (1.0, 3.6, 3.2), "dark")  # cheek guards
    R.cube("head", (-3.3, 50, -3.4), (6.6, 1.2, 6.6), "trim")                                                             # the band of the crown
    crown = [(-2.6, -2.6, 6.0, -10, -14), (-0.9, -3.0, 7.5, -12, -4), (1.0, -3.0, 9.5, -10, 6), (2.7, -2.5, 12.0, -8, 14),    # front: taller to its left
             (-3.0, -0.4, 6.5, 0, -18), (3.0, -0.2, 13.5, 2, 12), (-2.8, 1.8, 7.0, 8, -16), (2.9, 1.9, 11.0, 10, 14),
             (-1.2, 2.9, 8.0, 14, -6), (1.1, 2.9, 10.0, 16, 5)]
    for x, z, h, rx, rz in crown:
        R.curve("head", (x, 50.8, z), (rx, 0, rz), 3, h / 2.6, 1.2, 0.45, (rx * 0.25, 0, rz * 0.18), "thorn")
    R.bone("jaw", "head", (0, 44.5, -2)); R.cube("jaw", (-2.4, 42.4, -3.6), (4.8, 2.2, 2.4), "dark")
    for x in (-1.8, -0.6, 0.6, 1.8): R.cube("jaw", (x - 0.25, 42.6, -3.8), (0.5, 1.6, 0.3), "trim")                        # the grille
    # ---- arms (the right holds the sword), layered pauldrons bristling upward
    for s, side in ((-1, "right"), (1, "left")):
        M = (lambda o, sz: o) if s < 0 else mx
        Rr = (lambda r: r) if s < 0 else mr
        X = lambda x: x if s < 0 else -x
        R.bone(f"{side}Pauldron", "chest", (X(-7), 41, 0), Rr((0, 0, 8)))
        for i, (w, y, d) in enumerate(((7, 40.4, 8.4), (6, 42, 7.2), (4.6, 43.4, 5.8))):
            R.cube(f"{side}Pauldron", M((-7.5 - w + 2.6, y, -d / 2), (w, 1.8, d)), (w, 1.8, d), "iron" if i != 1 else "dark")
            R.cube(f"{side}Pauldron", M((-7.5 - w + 2.4, y - 0.5, -d / 2 - 0.2), (0.9, 1.0, d + 0.4)), (0.9, 1.0, d + 0.4), "trim")
        for k, (x, z, h, rz) in enumerate(((-12, -2, 7, 30), (-11, 1.5, 9, 22), (-9.5, -0.5, 11, 12), (-12.5, 2.5, 5, 38))):
            R.curve(f"{side}Pauldron", (X(x), 43.6 if k == 2 else 42.4, z), Rr((-6 + 5 * k, 0, rz)), 3, h / 2.6, 1.3, 0.45, Rr((0, 0, -7)), "thorn")
        R.bone(f"{side}Arm", "chest", (X(-8.5), 39.5, 0), Rr((4, 0, 7)))
        R.cube(f"{side}Arm", M((-10.6, 30.5, -2.1), (4.2, 10, 4.2)), (4.2, 10, 4.2), "dark")
        R.cube(f"{side}Arm", M((-11.1, 33, -2.5), (5.2, 3.2, 5)), (5.2, 3.2, 5), "iron")
        R.bone(f"{side}Forearm", f"{side}Arm", (X(-8.5), 30.5, 0), Rr((-14, 0, 0)))
        R.cube(f"{side}Forearm", M((-10.9, 21, -2.5), (4.8, 10, 5)), (4.8, 10, 5), "iron")
        R.cube(f"{side}Forearm", M((-11.2, 28.4, -2.8), (5.4, 1.4, 5.6)), (5.4, 1.4, 5.6), "trim"); R.cube(f"{side}Forearm", M((-11.2, 21.4, -2.8), (5.4, 1.2, 5.6)), (5.4, 1.2, 5.6), "trim")
        R.curve(f"{side}Forearm", (X(-8.5), 30.6, 2.2), Rr((-58, 0, 0)), 3, 2.6, 1.5, 0.5, Rr((14, 0, 0)), "thorn")              # the elbow's thorn
        for y in (23.5, 26): R.spar(f"{side}Forearm", (X(-11.2), y, 0.4), Rr((-20, 0, 82)), 2.6, 0.9, "thorn")
        R.bone(f"{side}Hand", f"{side}Forearm", (X(-8.5), 21, 0))
        R.cube(f"{side}Hand", M((-10.3, 17.2, -2), (3.6, 4, 4)), (3.6, 4, 4), "dark")
        for k in range(4): R.cube(f"{side}Hand", M((-10.5, 15.4, -2 + k * 1.05), (1.1, 2.2, 0.85)), (1.1, 2.2, 0.85), "iron")   # fingers
        R.cube(f"{side}Hand", M((-7.0, 16.6, -2.1), (1.0, 2.2, 1.0)), (1.0, 2.2, 1.0), "iron")                                  # thumb
    # ---- the saw-toothed greatsword, as long as he is tall: it points forward out of the fist (the arm's rest pose lowers it)
    R.bone("sword", "rightHand", (-8.5, 18.2, 0), (12, 0, 0))
    R.cube("sword", (-9.1, 17.6, -3.4), (1.2, 1.2, 9.4), "leather"); R.cube("sword", (-9.5, 17.2, 6), (2, 2, 1.6), "trim")        # grip, pommel
    R.cube("sword", (-9.3, 14.2, -5.0), (1.6, 8, 1.6), "trim")                                                              # guard
    R.spar("sword", (-8.5, 22.2, -4.2), (-40, 0, 0), 3.2, 1.0, "thorn"); R.spar("sword", (-8.5, 14.2, -4.2), (-140, 0, 0), 3.2, 1.0, "thorn")
    R.cube("sword", (-8.95, 15.4, -48), (0.9, 5.6, 43), "blade"); R.cube("sword", (-8.75, 16.6, -45), (0.5, 3.2, 40), "dark")    # blade, fuller
    R.cube("sword", (-8.95, 16.4, -51), (0.9, 3.6, 3), "blade"); R.cube("sword", (-8.95, 17.4, -53), (0.9, 1.6, 2), "blade")     # point
    for k in range(9):                                                                                                    # teeth along the back edge
        R.spar("sword", (-8.5, 20.8, -9 - k * 4.4), (-62, 0, 0), 2.2, 0.8, "blade")
    R.cube("sword", (-8.75, 17.4, -30), (0.55, 1.6, 6), "rift")                                                             # the fuller cracked through, same cold light
    # ---- legs
    for s, side in ((-1, "right"), (1, "left")):
        M = (lambda o, sz: o) if s < 0 else mx
        Rr = (lambda r: r) if s < 0 else mr
        X = lambda x: x if s < 0 else -x
        R.bone(f"{side}Leg", "root", (X(-2.6), 26, 0), Rr((-3, 0, 2)))
        R.cube(f"{side}Leg", M((-4.9, 14, -2.5), (4.6, 12, 5)), (4.6, 12, 5), "dark"); R.cube(f"{side}Leg", M((-5.2, 18.5, -2.9), (5.2, 5.5, 5.4)), (5.2, 5.5, 5.4), "iron")
        R.bone(f"{side}Shin", f"{side}Leg", (X(-2.6), 14, 0), Rr((6, 0, 0)))
        R.cube(f"{side}Shin", M((-4.7, 3, -2.3), (4.2, 11, 4.6)), (4.2, 11, 4.6), "iron")
        R.cube(f"{side}Shin", M((-5.0, 12.2, -3.3), (4.8, 3.4, 2.2)), (4.8, 3.4, 2.2), "trim")                                    # knee cop
        R.curve(f"{side}Shin", (X(-2.6), 14.6, -3.2), Rr((50, 0, 0)), 3, 2.4, 1.4, 0.5, Rr((-14, 0, 0)), "thorn")                   # the knee's thorn
        R.cube(f"{side}Shin", M((-2.95, 4, 2.0), (0.7, 8, 1.6)), (0.7, 8, 1.6), "trim")                                            # a fin down the calf
        R.bone(f"{side}Foot", f"{side}Shin", (X(-2.6), 3, 0), Rr((-3, 0, 0)))
        R.cube(f"{side}Foot", M((-4.9, 0, -6.4), (4.6, 3, 9)), (4.6, 3, 9), "dark"); R.cube(f"{side}Foot", M((-4.4, 0, -8.4), (3.6, 2, 2.2)), (3.6, 2, 2.2), "iron")
        R.spar(f"{side}Foot", (X(-2.6), 1.6, -8.2), Rr((62, 0, 0)), 2.6, 1.0, "thorn")
    # ---- the cloak: seven strips, two joints each, each its own length
    for i, (x, l1, l2) in enumerate(((-6, 13, 12), (-4, 14, 17), (-2, 15, 20), (0, 15, 23), (2, 15, 19), (4, 14, 21), (6, 13, 13))):
        R.bone(f"cape{i}", "chest", (x, 41.5, 3.9), (9 + abs(x) * 0.6, 0, -x * 0.9))
        R.cube(f"cape{i}", (x - 1.15, 41.5 - l1, 3.7), (2.3, l1, 0.5), "cloth")
        R.bone(f"cape{i}b", f"cape{i}", (x, 41.5 - l1, 3.9), (4, 0, 0))
        R.cube(f"cape{i}b", (x - 1.15, 41.5 - l1 - l2, 3.7), (2.3, l2, 0.5), "cloth")
        R.cube(f"cape{i}b", (x - 0.6, 41.5 - l1 - l2 - 2.2, 3.7), (1.2, 2.2, 0.5), "cloth")                                        # a torn tongue at the end
    return R


def king_idle():
    """Always running on the client: breath, the cloak, the weight on the sword arm."""
    b = lambda *r: {"rotation": list(r)}
    out = {"chest": b("math.sin(query.life_time * 70) * 1.4", 0, 0), "head": b("query.target_x_rotation * 0.5 + math.sin(query.life_time * 70 - 40) * 1.2", "query.target_y_rotation * 0.6", 0),
           "rightArm": b("math.sin(query.life_time * 70) * 1.2", 0, "math.sin(query.life_time * 70) * 0.8"), "leftArm": b("-math.sin(query.life_time * 70) * 1.2", 0, "-math.sin(query.life_time * 70) * 0.8"),
           "leftForearm": b("math.sin(query.life_time * 52) * 2.5", 0, 0), "jaw": b("1.5 + math.sin(query.life_time * 70) * 1.5", 0, 0),
           "rightPauldron": b(0, 0, "math.sin(query.life_time * 70) * 0.9"), "leftPauldron": b(0, 0, "-math.sin(query.life_time * 70) * 0.9")}
    for i in range(7):
        ph = i * 38
        out[f"cape{i}"] = b(f"math.sin(query.life_time * 95 + {ph}) * 3.5 + query.modified_move_speed * 22", 0, f"math.sin(query.life_time * 60 + {ph}) * 1.6")
        out[f"cape{i}b"] = b(f"math.sin(query.life_time * 95 + {ph} - 70) * 6 + query.modified_move_speed * 16", 0, 0)
    return {"loop": True, "bones": out}


def king_walk():
    w = "variable.bw_walk"
    b = lambda *r: {"rotation": list(r)}
    return {"loop": True, "bones": {
        "rightLeg": b(f"{w} * 0.8", 0, 0), "leftLeg": b(f"-{w} * 0.8", 0, 0),
        "rightShin": b(f"math.max(0, -{w}) * 0.7", 0, 0), "leftShin": b(f"math.max(0, {w}) * 0.7", 0, 0),
        "rightFoot": b(f"math.min(0, {w}) * 0.3", 0, 0), "leftFoot": b(f"math.min(0, -{w}) * 0.3", 0, 0),
        "waist": b(0, f"{w} * 0.14", f"{w} * 0.05"), "chest": b(f"math.abs({w}) * 0.06", f"-{w} * 0.2", 0),
        "leftArm": b(f"{w} * 0.45", 0, 0), "rightArm": b(f"-{w} * 0.18", 0, 0)}}


# =====================================================================================================================
# The Coil Sovereign: about 86 units to the tips of its scythes as authored (10.8 blocks at scale 2)
# =====================================================================================================================
SERP_PAL = {"scale": ((120, 34, 28), "scale"), "ridge": ((66, 18, 18), "scale"), "belly": ((176, 168, 170), "bone"), "skin": ((136, 52, 40), "flesh"),
            "pale": ((168, 150, 156), "flesh"), "bone": ((222, 208, 180), "bone"), "obsid": ((30, 28, 36), "blade"), "eye": ((255, 190, 60), "glow"),
            "maw": ((70, 14, 20), "flesh"), "ember": ((255, 120, 40), "glow")}
COIL_N, COLUMN_N = 26, 5


def serpent():
    R = Rig("serpent", 512, SERP_PAL)
    R.bone("root", None, (0, 0, 0))
    R.bone("base", "root", (0, 0, 0))
    # ---- the coil on the ground: a chain spiralling out from under the body, every segment a joint
    def seg(bone, p, w, h, L, ridge=True):
        """One length of serpent running back (+z) from p: scales above, the pale belly below, a keel of spines."""
        R.cube(bone, (p[0] - w / 2, p[1], p[2] - 1.2), (w, h, L + 2.4), "scale")
        R.cube(bone, (p[0] - w / 2 - 0.3, p[1] - 0.3, p[2] - 1.0), (w + 0.6, h * 0.42, L + 2.0), "belly")
        R.cube(bone, (p[0] - w * 0.3, p[1] + h - 0.2, p[2] - 0.6), (w * 0.6, 0.9, L + 1.2), "ridge")
        if ridge and w > 4: R.spar(bone, (p[0], p[1] + h + 0.5, p[2] + L * 0.5), (-28, 0, 0), max(1.6, w * 0.28), 0.9, "obsid")
    prev, p = "base", np.array((0.0, 0.0, 4.0))
    for i in range(COIL_N):
        f = i / (COIL_N - 1); w = 12.5 - 9.2 * f ** 1.3; h = 9.5 - 6.6 * f ** 1.2; L = 9.5 - 2.5 * f
        yaw = 48 - 26 * f ** 0.9 if i else 70                         # (tight under the body, opening out: a spiral, not a ring)
        name = R.bone(f"coil{i}", prev, tuple(p), (0, yaw, 0))
        seg(name, p, w, h, L)
        prev, p = name, p + (0, 0, L)
    R.curve(prev, tuple(p + (0, 1.2, 0)), (-80, 0, 0), 4, 2.6, 1.8, 0.5, (-6, 0, 0), "obsid")                    # the tail's sting
    # ---- the column that rises out of the coil's middle, swaying
    prev, p = "base", np.array((0.0, 3.0, 2.0)); pitch = [-58, 16, 22, 16, 10]
    for i in range(COLUMN_N):
        w = 12.5 - 0.9 * i; d = 10 - 0.8 * i; L = 10.5
        name = R.bone(f"spine{i}", prev, tuple(p), (pitch[i], 0, 0))
        R.cube(name, (p[0] - w / 2, p[1] - 1.2, p[2] - d / 2), (w, L + 2.4, d), "scale")
        R.cube(name, (p[0] - w * 0.36, p[1] - 1.0, p[2] - d / 2 - 0.5), (w * 0.72, L + 2.0, d * 0.4), "belly")            # the belly scutes face forward here
        for k in range(3): R.cube(name, (p[0] - w * 0.4, p[1] + 0.6 + k * 3.1, p[2] - d / 2 - 0.8), (w * 0.8, 0.7, 0.5), "bone")
        R.spar(name, (p[0], p[1] + L * 0.5, p[2] + d / 2), (-62, 0, 0), 2.8, 1.1, "obsid")
        prev, p = name, p + (0, L, 0)
    # ---- the torso: a wasp waist of bare ribs, then the great chest
    top = p
    R.bone("waist", prev, tuple(top), (8, 0, 0))
    R.cube("waist", (-3.6, top[1] - 1, top[2] - 3), (7.2, 9, 6), "skin")
    for k in range(4):
        y = top[1] + 0.4 + k * 2.0; wr = 5.2 + k * 0.7
        R.spar("waist", (-3.2, y, top[2] - 1.5), (0, 0, 74), wr, 0.7, "bone"); R.spar("waist", (3.2, y, top[2] - 1.5), (0, 0, -74), wr, 0.7, "bone")
        R.cube("waist", (-0.5, y - 0.2, top[2] - 3.5), (1, 1.0, 0.6), "ember")                                               # the heat between its ribs
    cy = top[1] + 8
    R.bone("chest", "waist", (0, cy, top[2]), (6, 0, 0))
    z0 = top[2]
    R.cube("chest", (-9.5, cy, z0 - 5), (19, 12, 10), "skin")
    R.cube("chest", (-8.6, cy + 3.5, z0 - 6.1), (7.8, 7.2, 1.4), "pale"); R.cube("chest", (0.8, cy + 3.5, z0 - 6.1), (7.8, 7.2, 1.4), "pale")      # the breast muscles
    R.cube("chest", (-5.6, cy - 0.6, z0 - 5.4), (11.2, 4.2, 1.2), "pale")
    R.cube("chest", (-11.5, cy + 8, z0 - 4), (23, 5, 8.6), "skin")                                                                           # the yoke of the shoulders
    for k in range(5): R.spar("chest", (0, cy + 1.5 + k * 2.4, z0 + 4.6), (-66 + k * 4, 0, 0), 3.0 + k * 0.3, 1.2, "obsid")                    # spines down the back
    # ---- neck and head: the long skull, the swept horns, the crest
    R.bone("neck", "chest", (0, cy + 12.5, z0 - 0.5), (10, 0, 0)); R.cube("neck", (-2.8, cy + 12, z0 - 3), (5.6, 5, 5.6), "skin")
    R.bone("neck2", "neck", (0, cy + 16.5, z0 - 0.5), (10, 0, 0)); R.cube("neck2", (-2.4, cy + 16, z0 - 2.8), (4.8, 4.4, 5.2), "skin")
    hy = cy + 20
    R.bone("head", "neck2", (0, hy, z0 - 0.5), (-6, 0, 0))
    R.cube("head", (-3.6, hy - 0.5, z0 - 5), (7.2, 5.6, 7.6), "scale")                                                        # the skull
    R.cube("head", (-2.6, hy + 0.2, z0 - 10.5), (5.2, 3.8, 6), "scale"); R.cube("head", (-1.7, hy + 0.4, z0 - 13.2), (3.4, 2.6, 3), "ridge")    # the snout, narrowing
    R.cube("head", (-3.9, hy + 2.6, z0 - 6.4), (1.8, 1.3, 1.6), "eye"); R.cube("head", (2.1, hy + 2.6, z0 - 6.4), (1.8, 1.3, 1.6), "eye")
    R.cube("head", (-4.1, hy + 3.9, z0 - 7.4), (8.2, 1.1, 4.4), "ridge")                                                      # the brow
    for k in range(5): R.spar("head", (0, hy + 4.6, z0 - 8 + k * 2.2), (-22 - k * 7, 0, 0), 2.4 + k * 0.5, 0.9, "obsid")        # the crest
    for s in (-1, 1):
        rr = (lambda r: r) if s < 0 else mr
        R.curve("head", (s * 3.2, hy + 3.6, z0 - 1.8), rr((-52, 0, 52)), 5, 4.6, 2.4, 0.6, rr((16, 0, -12)), "obsid")           # the great horns: out, back, and up again
        R.curve("head", (s * 3.4, hy + 0.6, z0 - 3.2), rr((-100, 0, 62)), 3, 2.8, 1.4, 0.5, rr((-18, 0, -8)), "obsid")          # tusks below them, hooking forward
        for k in range(3): R.cube("head", (s * 2.1 - 0.35, hy - 1.3, z0 - 12.6 + k * 2.4), (0.7, 1.6, 0.7), "bone")              # upper fangs
    R.bone("jaw", "head", (0, hy + 0.4, z0 - 3.5), (10, 0, 0))
    R.cube("jaw", (-2.6, hy - 1.8, z0 - 12), (5.2, 1.8, 9), "ridge"); R.cube("jaw", (-2.0, hy - 0.4, z0 - 11), (4, 0.6, 7.4), "maw")
    for s in (-1, 1):
        for k in range(3): R.cube("jaw", (s * 2.0 - 0.3, hy - 0.2, z0 - 11.4 + k * 2.4), (0.6, 1.4, 0.6), "bone")
        R.curve("jaw", (s * 2.4, hy - 1.4, z0 - 6), (lambda r: r if s < 0 else mr(r))((150, 0, 30)), 3, 2.2, 1.0, 0.4, (0, 0, 0), "bone")   # the mandible's hooks
    # ---- four arms
    def arm(tag, parent, sh, bind_up, bind_fore, L1, L2, w1, w2, kind, claw_len):
        for s, side in ((-1, "right"), (1, "left")):
            M = (lambda o, sz: o) if s < 0 else mx
            rr = (lambda r: r) if s < 0 else mr
            X = lambda x: x if s < 0 else -x
            u, f, hnd = f"{side}{tag}", f"{side}Fore{tag}", f"{side}Hand{tag}"
            R.bone(u, parent, (X(sh[0]), sh[1], sh[2]), rr(bind_up))
            R.cube(u, M((sh[0] - w1 / 2, sh[1] - L1, sh[2] - w1 / 2), (w1, L1, w1)), (w1, L1, w1), kind)
            R.cube(u, M((sh[0] - w1 / 2 - 0.8, sh[1] - L1 * 0.62, sh[2] - w1 / 2 - 0.6), (w1 + 1.4, L1 * 0.5, w1 + 1.2)), (w1 + 1.4, L1 * 0.5, w1 + 1.2), "skin")     # the swell of the muscle
            R.cube(u, M((sh[0] - w1 / 2 - 1.2, sh[1] - 2.2, sh[2] - w1 / 2 - 1), (w1 + 2.4, 4, w1 + 2)), (w1 + 2.4, 4, w1 + 2), "scale")                         # scaled shoulder
            R.spar(u, (X(sh[0] - w1 / 2 - 0.6), sh[1] + 0.8, sh[2]), rr((0, 0, 40)), 3.0, 1.1, "obsid")
            e = (sh[0], sh[1] - L1, sh[2])
            R.bone(f, u, (X(e[0]), e[1], e[2]), rr(bind_fore))
            R.cube(f, M((e[0] - w2 / 2, e[1] - L2, e[2] - w2 / 2), (w2, L2, w2)), (w2, L2, w2), "pale" if kind == "skin" else kind)
            R.cube(f, M((e[0] - w2 / 2 - 0.5, e[1] - L2 * 0.5, e[2] - w2 / 2 - 0.4), (w2 + 1, L2 * 0.45, w2 + 0.8)), (w2 + 1, L2 * 0.45, w2 + 0.8), kind)
            R.curve(f, (X(e[0]), e[1] + 0.4, e[2] + w2 / 2), rr((-60, 0, 0)), 2, 2.4, 1.3, 0.6, rr((16, 0, 0)), "obsid")                                        # elbow spur
            hp = (e[0], e[1] - L2, e[2])
            R.bone(hnd, f, (X(hp[0]), hp[1], hp[2]), rr((-12, 0, 0)))
            R.cube(hnd, M((hp[0] - w2 / 2 - 0.4, hp[1] - 3.4, hp[2] - w2 / 2 - 0.3), (w2 + 0.8, 3.8, w2 + 0.6)), (w2 + 0.8, 3.8, w2 + 0.6), "pale" if kind == "skin" else kind)
            for k in range(4):                                                                                                                          # four long claws
                zc = hp[2] - w2 / 2 + (k + 0.5) * (w2 / 4)
                R.curve(hnd, (X(hp[0] - 0.4 + 0.2 * k), hp[1] - 3.2, zc), rr((178 + (k - 1.5) * 5, 0, -6)), 3, claw_len / 2.5, 0.95, 0.35, rr((-12, 0, 0)), "obsid")
            R.curve(hnd, (X(hp[0] + w2 / 2), hp[1] - 1.5, hp[2] - w2 / 2), rr((150, 0, -50)), 2, claw_len / 2.6, 0.9, 0.4, rr((-10, 0, 0)), "obsid")           # thumb
    arm("Arm", "chest", (-12.2, cy + 11, z0), (-8, 0, 34), (-52, 0, 12), 15, 15, 5.6, 4.8, "skin", 7.0)
    arm("Arm2", "chest", (-9.2, cy + 3.5, z0 - 1.5), (-38, 0, 20), (-58, 0, 0), 12, 13, 3.4, 3.0, "pale", 5.0)
    # ---- the four scythe-limbs fanned from its back: three joints, then the crescent
    for i, (x, y, rx, rz, L, brz, crz) in enumerate(((-5, cy + 10.5, -30, 42, 16, 22, 38), (5, cy + 10.5, -30, -42, 16, 22, 38),
                                                     (-6.5, cy + 6, -50, 74, 14, 14, 30), (6.5, cy + 6, -50, -74, 14, 14, 30))):
        s = -1 if x < 0 else 1
        rr = (lambda r: r) if s < 0 else mr
        a, bq, c = f"scythe{i}", f"scythe{i}b", f"scythe{i}c"
        base = (x, y, z0 + 4)
        R.bone(a, "chest", base, (rx, 0, rz))                                                                            # (fanned out wide: each reaches up and away, and the blade hooks down)
        e1 = R.spar(a, base, (0, 0, 0), L, 2.4, "skin"); R.cube(a, (base[0] - 1.6, base[1] + L * 0.3, base[2] - 1.6), (3.2, L * 0.36, 3.2), "scale")
        R.spar(a, (base[0], base[1] + L * 0.5, base[2] + 1.2), (-70, 0, 0), 2.2, 0.9, "obsid")
        R.bone(bq, a, e1, rr((8, 0, brz)))
        e2 = R.spar(bq, e1, (0, 0, 0), L * 0.9, 1.9, "skin"); R.cube(bq, (e1[0] - 1.3, e1[1] - 0.9, e1[2] - 1.3), (2.6, 2.2, 2.6), "bone")
        R.spar(bq, (e1[0], e1[1] + L * 0.4, e1[2] + 1.0), (-70, 0, 0), 1.8, 0.8, "obsid")
        R.bone(c, bq, e2, rr((6, 0, crz)))
        R.cube(c, (e2[0] - 1.1, e2[1] - 0.8, e2[2] - 1.1), (2.2, 2.4, 2.2), "bone")
        R.curve(c, e2, (0, 0, 0), 8, 4.6, 2.8, 0.5, rr((0, 0, 15)), "obsid", d0=0.9, d1=0.5)                                   # the crescent
        R.curve(c, (e2[0], e2[1] + 0.5, e2[2]), rr((0, 0, -70)), 2, 2.4, 1.3, 0.5, rr((0, 0, -14)), "obsid", d0=0.8, d1=0.5)     # a barb off its back
    return R


def serpent_idle():
    b = lambda *r: {"rotation": list(r)}
    t = "query.life_time"
    out = {"waist": b(f"math.sin({t} * 60) * 2", f"math.sin({t} * 34) * 3", 0), "chest": b(f"math.sin({t} * 60 - 30) * 2.4", f"math.sin({t} * 34 - 30) * 3", 0),
           "neck": b(f"math.sin({t} * 60 - 60) * 2", "query.target_y_rotation * 0.25", 0), "neck2": b(0, "query.target_y_rotation * 0.25", 0),
           "head": b("query.target_x_rotation * 0.5", "query.target_y_rotation * 0.3", f"math.sin({t} * 45) * 2"), "jaw": b(f"5 + math.sin({t} * 60) * 4", 0, 0)}
    for i in range(COLUMN_N): out[f"spine{i}"] = b(f"math.sin({t} * 40 - {i * 34}) * 1.8", 0, f"math.sin({t} * 34 - {i * 40}) * 2.6")
    for i in range(COIL_N): out[f"coil{i}"] = b(0, f"math.sin({t} * 46 - {i * 42}) * {2.2 + i * 0.22:.2f} + query.modified_move_speed * math.sin({t} * 300 - {i * 55}) * 9", 0)
    for side, s in (("right", 1), ("left", -1)):
        out[f"{side}Arm"] = b(f"math.sin({t} * 60) * 2", 0, f"{s} * math.sin({t} * 60) * 2.5"); out[f"{side}ForeArm"] = b(f"math.sin({t} * 60 - 50) * 4", 0, 0)
        out[f"{side}HandArm"] = b(f"math.sin({t} * 90) * 6", 0, 0)
        out[f"{side}Arm2"] = b(f"math.sin({t} * 75 + 40) * 5", 0, f"{s} * math.sin({t} * 50) * 4"); out[f"{side}ForeArm2"] = b(f"math.sin({t} * 75) * 7", 0, 0)
        out[f"{side}HandArm2"] = b(f"math.sin({t} * 120) * 9", 0, 0)
    for i in range(4):
        s = 1 if i % 2 == 0 else -1
        out[f"scythe{i}"] = b(f"math.sin({t} * 38 + {i * 80}) * 3", 0, f"{s} * math.sin({t} * 38 + {i * 80}) * 5")
        out[f"scythe{i}b"] = b(0, 0, f"{s} * math.sin({t} * 38 + {i * 80} - 50) * 7"); out[f"scythe{i}c"] = b(0, 0, f"{s} * math.sin({t} * 38 + {i * 80} - 100) * 9")
    return {"loop": True, "bones": out}


# ---------------------------------------------------------------------------------------------------------------------
def preview(R, path, views, size=(900, 900), scale=7.0, ground=0.86, pose=None, man=True, gain=1.0):
    W, H = size
    img = Image.new("RGB", (W * len(views), H), (30, 30, 36)); d = ImageDraw.Draw(img)
    for i, cam in enumerate(views):
        ox, oy = i * W + W / 2, H * ground
        d.line([(i * W, oy), ((i + 1) * W, oy)], fill=(70, 72, 80))
        R.draw(d, pose or {}, ox, oy, cam, scale, gain=gain)
        if man:                                                   # a player for size: 1.8 blocks = 14.4 authored units at scale 2
            x = ox + W * 0.36
            d.rectangle([x - 2.4 * scale, oy - 14.4 * scale, x + 2.4 * scale, oy], outline=(120, 220, 140), width=2)
            d.text((x - 16, oy + 6), "player", fill=(120, 220, 140))
    img.save(path)


if __name__ == "__main__":
    import sys, os
    out = sys.argv[1]
    K, S = king(), serpent()
    K.build("geometry.bw.thorn_king", os.path.join(out, "king_tex.png")); S.build("geometry.bw.coil_sovereign", os.path.join(out, "serpent_tex.png"))
    print("king", len(K.bones), "bones", K.count, "cubes | serpent", len(S.bones), "bones", S.count, "cubes")
    V = [(0.55, 0.25, -1.0), (1.0, 0.15, 0.15), (-0.6, 0.35, 1.0)]
    preview(K, os.path.join(out, "king.png"), V, scale=11.0, gain=1.9)
    preview(S, os.path.join(out, "serpent.png"), V, scale=7.4)
