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
    def __init__(self, name, tex, palette, density=1):
        self.name, self.tex, self.pal, self.density = name, tex, palette, density       # density: texels per model unit on cubes with a per-face UV
        self.bones = {}          # name -> dict(parent, pivot, bind, cubes)

    def bone(self, name, parent, pivot, bind=(0, 0, 0)):
        self.bones[name] = dict(parent=parent, pivot=tuple(map(float, pivot)), bind=tuple(map(float, bind)), cubes=[])
        return name

    def cube(self, bone, origin, size, kind, rot=None, pivot=None, inflate=0.0, grad=None):
        """`grad` = (from, to): where the cube sits along a longer thing (0 root .. 1 tip of a thorn, 0 top .. 1 hem of a cloth); the painter shades by it."""
        self.bones[bone]["cubes"].append(dict(o=tuple(map(float, origin)), s=tuple(map(float, size)), kind=kind, grad=grad,
                                              rot=tuple(rot) if rot else None, pivot=tuple(pivot) if pivot else None, inflate=inflate))

    def spar(self, bone, p, rot, length, w, kind, d=None, grad=None):
        """A bar from point p, pointing where `rot` turns +y. Returns its far end."""
        d = d or w
        self.cube(bone, (p[0] - w / 2, p[1], p[2] - d / 2), (w, length, d), kind, rot=rot, pivot=p, grad=grad)
        return tuple(np.array(p) + axis(rot) * length)

    def curve(self, bone, p, rot, n, length, w0, w1, bend, kind, d0=None, d1=None):
        """A horn, a thorn, a blade: n bars end to end, each turned `bend` further and a little thinner."""
        rot = np.array(rot, float); p = np.array(p, float); p0 = p.copy()
        for i in range(n):
            f = i / max(1, n - 1); w = w0 + (w1 - w0) * f
            d = (d0 + (d1 - d0) * f) if d0 is not None else w
            end = self.spar(bone, tuple(p), tuple(rot), length, w, kind, d, grad=(i / n, (i + 1) / n))
            self.bones[bone]["cubes"][-1]["chain"] = (bone, tuple(p0), n)                    # (links of one chain do not shade one another)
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
        T = self.tex; img = Image.new("RGBA", (T, T), (0, 0, 0, 0))
        items = [c for b in self.bones.values() for c in b["cubes"]]; occ = self.occlusion()
        for c in items:
            # Bedrock's box UV counts whole texels (it floors each size), so a cube with a fractional or sub-2 side would sample outside its
            # patch: those get a per-face UV instead, which maps any number of texels (never fewer than 2) onto a face of any size.
            c["box"] = self.density == 1 and all(v >= 2 and abs(v - round(v)) < 1e-6 for v in c["s"])
            c["px"] = tuple(int(round(v)) if c["box"] else max(2, int(round(v * (c.get("den") or self.density)))) for v in c["s"])
        cx = cy = shelf = 0
        for k in sorted(range(len(items)), key=lambda k: -(items[k]["px"][1] + items[k]["px"][2])):          # packed in shelves, tallest first
            c = items[k]; sx, sy, sz = c["px"]; w, h = 2 * (sx + sz), sz + sy
            if cx + w > T: cx, cy, shelf = 0, cy + shelf, 0
            assert cy + h <= T, f"{self.name}: texture too small"
            paint(img, cx, cy, sx, sy, sz, c["kind"], self.pal, random.Random(7919 * k + 11), ao=occ[k], grad=c.get("grad"), res=self.density)
            c["uv"] = (cx, cy); cx += w; shelf = max(shelf, h)
        img.save(texture_path)
        self.count, self.used, self.atlas = len(items), (cy + shelf) / T, img
        bones = []
        for name, b in self.bones.items():
            jb = {"name": name, "pivot": list(b["pivot"])}
            if b["parent"]: jb["parent"] = b["parent"]
            if any(b["bind"]): jb["rotation"] = list(b["bind"])
            cubes = []
            for c in b["cubes"]:
                (sx, sy, sz), (u, v) = c["px"], c["uv"]
                jc = {"origin": [round(v_, 3) for v_ in c["o"]], "size": [round(v_, 3) for v_ in c["s"]], "uv": [u, v] if c["box"] else {
                    "east": {"uv": [u, v + sz], "uv_size": [sz, sy]}, "north": {"uv": [u + sz, v + sz], "uv_size": [sx, sy]},
                    "west": {"uv": [u + sz + sx, v + sz], "uv_size": [sz, sy]}, "south": {"uv": [u + 2 * sz + sx, v + sz], "uv_size": [sx, sy]},
                    "up": {"uv": [u + sz, v], "uv_size": [sx, sz]}, "down": {"uv": [u + sz + sx, v + sz], "uv_size": [sx, -sz]}}}     # (the same layout box UV would use)
                if c["rot"]: jc["rotation"] = [round(v_, 2) for v_ in c["rot"]]; jc["pivot"] = [round(v_, 3) for v_ in c["pivot"]]
                if c["inflate"]: jc["inflate"] = c["inflate"]
                cubes.append(jc)
            if cubes: jb["cubes"] = cubes
            bones.append(jb)
        return {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": identifier, "texture_width": T, "texture_height": T,
                            "visible_bounds_width": bounds[0], "visible_bounds_height": bounds[1], "visible_bounds_offset": [0, bounds[1] / 2 - 1, 0]},
            "bones": bones}]}

    @staticmethod
    def cube_mat(M, cu):
        if not cu["rot"]: return M
        cp = flip(cu["pivot"]); return M @ _mat(np.eye(3), cp) @ _mat(_rot(*cu["rot"]), np.zeros(3)) @ _mat(np.eye(3), -cp)

    def occlusion(self, pose=None):
        """For every cube, face and edge of that face's patch (left, right, top, bottom): is the edge buried in, or overhung by, another cube?
        The painter darkens those edges (ambient occlusion) and bevels the free ones."""
        m = self.fk(pose); items = [(self.cube_mat(m[n], c), c) for n, b in self.bones.items() for c in b["cubes"]]; n = len(items)
        pts = np.ones((n, 6, 4, 3, 4))
        for k, (M, cu) in enumerate(items):
            o, s = np.array(cu["o"]), np.array(cu["s"])
            for f, (nrm, p00, du, dv) in enumerate(FACE_UV):
                for e, (a, d) in enumerate(((p00, dv), (p00 + du, dv), (p00, du), (p00 + dv, du))):
                    for j, t in enumerate((0.2, 0.5, 0.8)):
                        pts[k, f, e, j] = M @ np.append(flip(o + s * (a + d * t) + nrm * 0.25), 1)
        P = pts.reshape(-1, 4).T; hit = np.zeros(n * 72, bool); own = np.repeat(np.arange(n), 72)
        chain = [c.get("chain") for _, c in items]
        for k, (M, cu) in enumerate(items):
            q = (np.linalg.inv(M) @ P)[:3].T * (-1, 1, 1)
            inside = np.all((q >= np.array(cu["o"]) - 0.15) & (q <= np.array(cu["o"]) + cu["s"] + 0.15), 1) & (own != k)
            if chain[k] is not None: inside &= np.array([chain[j] != chain[k] for j in range(n)]).repeat(72)
            hit |= inside
        return hit.reshape(n, 6, 4, 3).sum(3) >= 2

    # ---- preview
    def render(self, pose, cam, scale, W, H, ox, oy, atlas=None, light=(0.35, 0.8, -0.5), gain=1.0, bg=(30, 30, 36)):
        """A z-buffered orthographic picture, H x W x 3. With `atlas` (the texture build() painted) every face shows its own texels - holes and all,
        both sides of a face, as the game's alpha-tested material draws them - under the same light as the flat preview."""
        m = self.fk(pose); c = np.array(cam, float); c /= np.linalg.norm(c); fwd = -c
        right = np.cross(fwd, (0, 1, 0)); right /= np.linalg.norm(right); upv = np.cross(right, fwd)
        L = np.array(light, float); L /= np.linalg.norm(L)
        out = np.empty((H, W, 3), np.float32); out[:] = bg; zb = np.full((H, W), np.inf, np.float32)
        A = np.asarray(atlas.convert("RGBA"), np.float32) if atlas is not None else None
        for name, b in self.bones.items():
            for cu in b["cubes"]:
                M = self.cube_mat(m[name], cu); o, s = np.array(cu["o"]) - cu["inflate"], np.array(cu["s"]) + 2 * cu["inflate"]
                glow = cu["kind"] in GLOWS; u0, v0 = cu.get("uv", (0, 0)); rects = patches(*cu.get("px", (1, 1, 1)))
                for (nrm, p00, du, dv), (fx, fy, fw, fh) in zip(FACE_UV, rects):
                    a, bb, cc = ((M @ np.append(flip(o + s * q), 1))[:3] for q in (p00, p00 + du, p00 + dv))
                    sa, sb, sc = (np.array((ox + p @ right * scale, oy - p @ upv * scale, p @ fwd)) for p in (a, bb, cc))
                    e1, e2 = sb - sa, sc - sa; det = e1[0] * e2[1] - e1[1] * e2[0]
                    if abs(det) < 1e-6: continue
                    xs_ = (sa[0], sb[0], sc[0], sb[0] + sc[0] - sa[0]); ys_ = (sa[1], sb[1], sc[1], sb[1] + sc[1] - sa[1])
                    x0, x1, y0, y1 = max(0, int(min(xs_))), min(W, int(max(xs_)) + 2), max(0, int(min(ys_))), min(H, int(max(ys_)) + 2)
                    if x0 >= x1 or y0 >= y1: continue
                    yy, xx = np.mgrid[y0:y1, x0:x1]; dx, dy = xx + 0.5 - sa[0], yy + 0.5 - sa[1]
                    u = (dx * e2[1] - dy * e2[0]) / det; v = (dy * e1[0] - dx * e1[1]) / det
                    ok = (u >= 0) & (u < 1) & (v >= 0) & (v < 1); z = sa[2] + u * e1[2] + v * e2[2]
                    wn = M[:3, :3] @ flip(nrm); shade = 1.0 if glow else (0.42 + 0.58 * max(0.0, float(np.dot(wn, L * (-1, 1, 1))))) * gain
                    if A is not None:
                        t = A[v0 + fy + np.clip((v * fh).astype(int), 0, fh - 1), u0 + fx + np.clip((u * fw).astype(int), 0, fw - 1)]
                        ok &= t[..., 3] > 127; rgb = t[..., :3] * shade
                    else:
                        edge = np.minimum(np.minimum(u, 1 - u) * np.hypot(*e1[:2]), np.minimum(v, 1 - v) * np.hypot(*e2[:2])) < 1.0
                        rgb = np.array(self.pal[cu["kind"]][0], np.float32) * shade * np.where(edge, 0.55, 1.0)[..., None]
                    ok &= z < zb[y0:y1, x0:x1]
                    zb[y0:y1, x0:x1][ok] = z[ok]; out[y0:y1, x0:x1][ok] = (rgb if rgb.ndim == 3 else np.broadcast_to(rgb, ok.shape + (3,)))[ok]
        return np.clip(out, 0, 255).astype(np.uint8)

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
_v = lambda *a: np.array(a, float)
# How a cube's six faces lie in its texture patch - the layout of box UV: (outward normal, the corner at the patch's top left, the way its
# columns run, the way its rows run), in fractions of the cube. In order: -x ("east"), -z ("north", the front), +x, +z, up, down.
FACE_UV = [(_v(-1, 0, 0), _v(0, 1, 1), _v(0, 0, -1), _v(0, -1, 0)), (_v(0, 0, -1), _v(0, 1, 0), _v(1, 0, 0), _v(0, -1, 0)),
           (_v(1, 0, 0), _v(1, 1, 0), _v(0, 0, 1), _v(0, -1, 0)), (_v(0, 0, 1), _v(1, 1, 1), _v(-1, 0, 0), _v(0, -1, 0)),
           (_v(0, 1, 0), _v(0, 1, 1), _v(1, 0, 0), _v(0, 0, -1)), (_v(0, -1, 0), _v(0, 0, 1), _v(1, 0, 0), _v(0, 0, -1))]
FACE_LIT = (0.88, 1.0, 0.84, 0.76, 1.16, 0.62)


def patches(sx, sy, sz):
    """The six rectangles (x, y, w, h) of a cube's patch, in FACE_UV's order."""
    return [(0, sz, sz, sy), (sz, sz, sx, sy), (sz + sx, sz, sz, sy), (2 * sz + sx, sz, sx, sy), (sz, 0, sx, sz), (sz + sx, 0, sx, sz)]


def axis(rot):
    """Where a cube's +y points once turned by `rot` (model space)."""
    v = _rot(*rot) @ np.array((0.0, 1.0, 0.0))
    return np.array((-v[0], v[1], v[2]))


# Each style's shadows and highlights lean to a hue of their own: (what a shadow adds, what a highlight adds) per unit of darkening / brightening.
TINTS = {"plate": ((2, -3, 15), (30, 38, 50)), "trim": ((8, -6, 10), (40, 30, 10)), "scale": ((12, -10, 26), (72, 30, -12)), "belly": ((10, -8, 12), (30, 24, 10)),
         "flesh": ((14, -8, 16), (44, 22, 6)), "bone": ((2, -6, 16), (30, 30, 22)), "thorn": ((2, -4, 18), (22, 28, 40)), "blade": ((0, 0, 20), (50, 62, 84)),
         "cloth": ((-4, -4, 14), (34, 10, 6)), "wrap": ((0, -2, 8), (30, 18, 8))}
RUST = {"plate": (66, 42, 32), "trim": (58, 98, 86)}            # what gathers low on a plate: rust on iron, verdigris on bronze
# One scale, in texels: a light upper arc, a dark lower edge, all within +-12% (hide, not brickwork). Rows are laid half a scale apart.
SCALLOP = {3: ((0.95, 1.12, 1.05), (0.88, 0.97, 0.90)), 4: ((0.96, 1.08, 1.12, 1.03), (0.94, 1.02, 1.04, 0.98), (0.88, 0.91, 0.92, 0.88))}


def tone(base, v, style):
    """The colour `base` at brightness v: darker leans to the style's shadow hue, brighter to its highlight hue (three tones, not one scaled)."""
    sh, hl = TINTS.get(style, TINTS["plate"]); g = min(1.2, (sum(base) / 3 + 40) / 110)
    k, h = max(0.0, 1 - v) * 1.6 * g, max(0.0, v - 1) * 1.4 * g
    return tuple(max(0, min(255, int(c * v + s * k + l * h))) for c, s, l in zip(base, sh, hl))


def _hash(a, b, c=0):
    n = (a * 374761393 + b * 668265263 + c * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65536.0


def paint(img, cx, cy, sx, sy, sz, kind, pal, rnd, ao=None, grad=None, res=1):
    """One cube's patch (box-UV layout), painted face by face with features sized to the face: plates get a bevel, rivets, scratches and rust
    low down; scales lie in offset rows of scallops; bellies in scute bands; flesh in fibres; blades have one bright edge; thorns run dark root
    to pale tip; cloth is woven and holed toward its hem (alpha 0: the material is alpha-tested); lights have a rimmed core.
    `ao`: per face, which patch edges (left, right, top, bottom) are buried in other cubes - those are shaded, the free ones bevelled."""
    base, style = pal[kind][:2]; seed = rnd.randrange(1 << 20); rust = RUST.get(style)
    g0, g1 = grad if grad else ((0.1, 0.95) if style in ("thorn", "bone", "blade") else (0.0, 1.0))
    wide = max(sx, sz)
    for f, (fx, fy, fw, fh) in enumerate(patches(sx, sy, sz)):
        lit = FACE_LIT[f]; oL, oR, oT, oB = ao[f] if ao is not None else (0, 0, 0, 0); side = f < 4; tall = fh >= fw; small = min(fw, fh)
        marks = set()                                                    # scratches on a plate, veins in flesh, one glint on a blade
        if style == "plate" and small >= 6:
            for _ in range(1 + (fw * fh >= 90)):
                x0, y0, n, d = rnd.randrange(1, fw - 3), rnd.randrange(1, fh - 3), rnd.randrange(3, small - 1), rnd.choice((1, -1))
                marks |= {(x0 + i if d > 0 else x0 + n - i, y0 + i) for i in range(n) if 0 < x0 + i < fw - 1 and y0 + i < fh - 1}
        elif style == "flesh" and fw >= 6 and side:
            for _ in range(1 + (fw >= 10)):
                x0 = rnd.randrange(1, fw - 1)
                for y in range(rnd.randrange(0, fh // 2 + 1), fh):
                    marks.add((x0, y)); x0 = max(1, min(fw - 2, x0 + rnd.choice((0, 0, 0, 1, -1))))
        elif style == "blade" and max(fw, fh) >= 8 and small >= 3:
            k = rnd.randrange(max(fw, fh) // 4, max(fw, fh) // 2)
            marks = {(k + j, j) for j in range(fh)} if not tall else {(j, k + j) for j in range(fw)}
        seams = {round(fh * i / (fh // 6)) for i in range(1, fh // 6)} if style in ("plate",) and side and fh >= 12 else set()
        for y in range(fh):
            for x in range(fw):
                u = x / (fw - 1) if fw > 1 else 0.5; t = y / (fh - 1) if fh > 1 else 0.5
                along = g0 + (g1 - g0) * ((1 - t) if side else (1.0 if f == 4 else 0.0))        # root .. tip, for the upright things
                v = lit; alpha = 255; mix = None; n1 = _hash(seed + f, x, y)
                if style in ("plate", "trim"):
                    if small >= 3:
                        if y == 0 and not oT: v *= 1.24
                        elif x == 0 and not oL: v *= 1.12
                        if y == fh - 1 and not oB: v *= 0.72
                        elif x == fw - 1 and not oR: v *= 0.82
                    if style == "plate":
                        if small >= 5 and x in (1, fw - 2) and y in (1, fh - 2): v *= 1.42                       # rivets
                        if y in seams: v *= 0.64                                                               # a seam between lames,
                        elif y - 1 in seams: v *= 1.16                                                          # and the lip of the one below
                        if (x, y) in marks: v *= 1.24
                        if n1 < 0.035: v *= 0.80                                                                # pitting
                        if side and t > 0.6: mix = (rust, (t - 0.6) / 0.4 * (0.25 + 0.5 * _hash(seed, x // 2, y)))
                    else:
                        if small >= 5 and (x in (1, fw - 2) or y in (1, fh - 2)) and 0 < x < fw - 1 and 0 < y < fh - 1: v *= 0.70   # an engraved line
                        elif small <= 2 and (x if fw > fh else y) % 4 == 1 and (y if fw > fh else x) == 0: v *= 1.25               # studs along a band
                        if n1 < 0.10 + 0.14 * t * side: mix = (rust, 0.6)                                         # verdigris flecks
                    v *= 0.96 + 0.08 * _hash(seed + 7, x, y)
                elif style == "scale":
                    tile = SCALLOP[4 if small >= 10 * res else 3]; w_, h_ = len(tile[0]), len(tile); row = y // h_      # (big scales on the coil and column, small on the rest)
                    v *= tile[y % h_][(x + (row % 2) * w_ // 2 + (row % 2) * (w_ == 3 and row % 4 == 1)) % w_] * (0.98 + 0.04 * n1)
                    if not side: v *= 1.0 if f == 4 else 0.9
                elif style == "belly":
                    v *= (1.16, 1.0, 0.64)[y % 3] * (0.9 + 0.2 * (1 - abs(2 * u - 1))) * (0.97 + 0.06 * n1)
                elif style == "flesh":
                    v *= (0.94 + 0.10 * (1 - abs(2 * u - 1))) * (0.95 + 0.10 * _hash(seed + f, x, 0)) * (0.78 if (x, y) in marks else 1.0) * (0.98 + 0.04 * n1)   # fibres: each column its own tone
                elif style == "bone":
                    c_ = (1 - abs(2 * u - 1)) if tall else (1 - abs(2 * t - 1))
                    v *= (0.86 + 0.22 * c_) * (1.05 if (x if tall else y) % 3 == 1 else 1.0) * (0.82 if n1 < 0.04 else 1.0) * ((0.84 + 0.3 * along) if grad else 1.0)
                elif style == "thorn":
                    v *= (0.60 + 0.92 * (along if tall or not side else u)) * ((1.2 if x == 0 else 0.86 if x == fw - 1 and fw > 2 else 1.0) if tall and side else 1.0)   # tip 1.5x the root, one lit edge
                elif style == "blade":
                    if tall or not side:                                         # an upright blade: its edge is the cube's -x side
                        v *= (0.80 + 0.26 * along) * (1.6 if (f == 1 and x == 0) or (f == 3 and x == fw - 1) else 1.0)
                        if f in (0, 2): v *= (1.25, 0, 0.86)[f] if fw <= 2 else 1.5 if x == (fw - 1 if f == 0 else 0) else 1.0     # (a broad tooth: its leading edge)
                    else:                                                        # one lying along: its edge is below
                        v *= (0.86 + 0.24 * (u if f == 0 else 1 - u)) * (1.6 if y == fh - 1 else 0.78 if y == 0 and fh >= 4 else 1.0)
                    if (x, y) in marks: v *= 1.16
                elif style == "cloth":
                    v *= (1.05 if x % 2 else 0.90) * (0.93 if y % 4 == 3 else 1.0) * (0.96 + 0.08 * n1)
                    down = g0 + (g1 - g0) * t
                    if side: v *= (1.06 - 0.36 * down) * (1 - 0.32 * max(0.0, (down - 0.66) / 0.34))          # darkest in the lowest third
                    if side and fw == wide and fh >= 5 and fw >= 2:
                        xc = x if f in (0, 1) else fw - 1 - x; r = _hash(seed, xc, y)          # (the same hole through front and back)
                        if (down > 0.7 and r < (down - 0.7) / 0.3 * 0.40) or r < 0.012: alpha = 0
                        if g1 > 0.999 and ((y == fh - 1 and r < 0.55) or (y == fh - 2 and r < 0.28)): alpha = 0     # the frayed hem
                elif style == "wrap":
                    v *= (0.68, 1.0, 1.12)[(x + y) % 3] * (0.96 + 0.08 * n1)
                if style == "glow":
                    core = 1 - max(abs(2 * u - 1), abs(2 * t - 1))
                    rim = (fw >= 3 and x in (0, fw - 1)) or (fh >= 3 and y in (0, fh - 1))
                    col = tuple(int(c * 0.58) for c in base) if rim else tuple(int(c + (255 - c) * 0.55 * core) for c in base)
                else:
                    if side and fh >= 4 and style not in ("thorn", "blade", "cloth"): v *= 1.10 - 0.30 * t           # lit from above
                    for o_, d_, n_ in ((oL, x, fw), (oR, fw - 1 - x, fw), (oT, y, fh), (oB, fh - 1 - y, fh)):          # ambient occlusion
                        if o_ and d_ < 2: v *= (0.86, 1.0)[d_] if style == "flesh" else (0.60, 0.82)[d_] if n_ >= 4 else (0.76, 1.0)[d_]     # (flesh: a thin crease only, no frame)
                    col = tone(base, v, style)
                    if mix and mix[0]: col = tuple(int(c + (m * min(1.2, v) - c) * mix[1]) for c, m in zip(col, mix[0]))
                img.putpixel((cx + fx + x, cy + fy + y), col + (alpha,))


def mx(o, s):
    """A cube mirrored to the model's left side."""
    return (-(o[0] + s[0]), o[1], o[2])


def mr(r):
    return (r[0], -r[1], -r[2])


# =====================================================================================================================
# The Thorn-Crowned King: 57.6 units tall as authored, ground to the tip of the tallest thorn of his crown (7.2 blocks at scale 2)
# =====================================================================================================================
KING_PAL = {"iron": ((69, 71, 90), "plate"), "steel": ((88, 92, 114), "plate"), "frac": ((150, 156, 180), "bone"), "dark": ((28, 28, 40), "plate"), "void": ((11, 11, 17), "plate"), "trim": ((82, 58, 38), "trim"),
            "thorn": ((66, 69, 88), "thorn"), "blade": ((62, 66, 84), "blade"), "cloth": ((66, 22, 30), "cloth"), "clothD": ((50, 16, 25), "cloth"), "leather": ((50, 35, 28), "wrap"),
            "rift": ((120, 200, 255), "glow"), "eye": ((170, 225, 255), "glow")}
# The crown, one bone a thorn (the stance gauge breaks them off one by one): (x, z, length, lean forward, lean to his left, broad side on).
# His left is the tall side; the right is short, and two of its thorns are already stumps.
KING_CROWN = [(2.75, -0.7, 14.3, 0, 6, 1), (2.2, -2.6, 12.4, 13, 13, 1), (2.8, 1.5, 10.4, -34, 20, 0), (0.5, -3.0, 9.0, 14, 3, 1),
              (-1.3, -3.0, 7.0, 13, -7, 1), (1.0, 2.9, 10.0, -40, 7, 1), (-1.0, 2.9, 8.0, -42, -8, 1), (-2.5, -2.3, 6.0, 10, -20, 1),
              (-3.0, -0.3, 5.0, -2, -26, 0), (-2.6, 1.9, 4.2, -36, -22, 0), (-2.9, -1.4, 2.0, 4, -18, 0), (-1.9, 2.7, 2.2, -30, -10, 1)]
KING_PLATES = ((9.0, 9.5), (8.0, 8.6), (7.0, 7.7), (5.6, 6.9), (4.2, 6.0))        # the five leaves of a pauldron, lowest first: (reach, depth)
KING_CAPE = ((-9.6, 3.0, 2.6, 13.0), (-6.5, 3.6, 3.7, 5.0), (-3.3, 3.8, 4.1, 1.0), (0.0, 4.2, 4.5, 3.4), (3.3, 3.8, 4.1, 1.6), (6.5, 3.6, 3.7, 8.0),
             (9.6, 3.0, 2.6, 20.0))                                                # the cloak's seven strips: (x, width, z, how low the cloth reaches)
KING_SWORD_BIND = (0.0, 0.0, 0.0)        # the sword sits square in the fist (grip across the palm, fingers round it); the arm and the wrist carry it low, point to the ground ahead


def turn(rot, v):
    """The model-space vector v, turned as a cube with rotation `rot` is."""
    w = _rot(*rot) @ flip(v)
    return np.array((-w[0], w[1], w[2]))


def king():
    R = Rig("king", 512, KING_PAL, density=2)
    def tools(s):
        """The right side is authored (x < 0); these mirror a cube, a point and a rotation to the left."""
        def C(bone, o, sz, kind, rot=None, pivot=None, **kw):
            if s > 0: o, rot, pivot = mx(o, sz), mr(rot) if rot else None, (-pivot[0], pivot[1], pivot[2]) if pivot else None
            R.cube(bone, o, sz, kind, rot=rot, pivot=pivot, **kw)
        return C, (lambda p: (p[0] * -s, p[1], p[2])), (lambda r: r if s < 0 else mr(r))
    R.bone("root", None, (0, 0, 0))
    # ---- hips: belt, plates hung over each thigh and each hip, the torn tabard between
    R.bone("waist", "root", (0, 23.5, 0))
    R.cube("waist", (-3.75, 21.3, -2.4), (7.5, 3.6, 4.8), "iron"); R.cube("waist", (-4.1, 23.3, -2.8), (8.2, 1.3, 5.6), "trim")       # (narrow: the torso is a V), belt
    R.cube("waist", (-1.1, 22.8, -3.3), (2.2, 2.2, 0.7), "trim"); R.cube("waist", (-0.5, 23.4, -3.5), (1.0, 1.0, 0.4), "rift")       # buckle, and a cold stone set in it
    R.cube("waist", (-1.5, 19.6, -2.2), (3.0, 2.0, 4.4), "dark")
    for s, side in ((-1, "R"), (1, "L")):
        C, P, Rr = tools(s)
        b = R.bone(f"tassetF{side}", "waist", P((-3.0, 22.4, -2.9)), Rr((-7, 0, 3)))                                             # over the thigh: two lames and a point
        C(b, (-5.1, 16.4, -3.2), (4.2, 6.0, 0.7), "dark"); C(b, (-4.9, 18.2, -3.6), (3.8, 4.0, 0.6), "iron")
        C(b, (-4.3, 15.2, -3.15), (2.6, 1.3, 0.6), "dark"); C(b, (-3.6, 14.2, -3.1), (1.2, 1.1, 0.5), "dark")
        R.spar(b, P((-3.0, 14.6, -2.85)), Rr((180, 0, 0)), 2.2, 0.8, "thorn", d=0.5)
        b = R.bone(f"tassetS{side}", "waist", P((-4.6, 22.4, 0)), Rr((0, 0, 9)))                                                  # over the hip, facing sideways
        C(b, (-5.5, 15.6, -2.6), (0.7, 7.0, 5.2), "dark"); C(b, (-5.9, 17.4, -2.3), (0.6, 5.0, 4.6), "iron"); C(b, (-5.45, 14.6, -1.3), (0.6, 1.2, 2.6), "dark")
    R.bone("tassetBack", "waist", (0, 22.4, 2.6), (8, 0, 0))
    R.cube("tassetBack", (-4, 15.6, 2.4), (8, 7, 0.7), "dark"); R.cube("tassetBack", (-3.4, 17.6, 2.9), (6.8, 4.8, 0.6), "iron")
    R.bone("tabard", "waist", (0, 22.2, -3.9), (-5, 0, 0))
    R.cube("tabard", (-2.25, 13.4, -4.2), (4.5, 8.8, 0.5), "cloth", grad=(0.0, 0.45))
    R.bone("tabardB", "tabard", (0, 13.4, -3.9), (4, 0, 0))
    R.cube("tabardB", (-2.25, 6.0, -4.2), (4.5, 7.6, 0.5), "cloth", grad=(0.45, 0.88))
    for x, w, l in ((-2.25, 1.5, 2.6), (-0.5, 1.2, 1.2), (0.95, 1.3, 3.6)): R.cube("tabardB", (x, 6.0 - l, -4.2), (w, l, 0.5), "cloth", grad=(0.88, 1.0))   # torn into tongues
    # ---- the chest: wide over a narrow middle, split down the front, something cold showing through
    R.bone("chest", "waist", (0, 25, 0), (3, 0, 0))
    R.cube("chest", (-3.5, 24.2, -2.4), (7, 5.2, 4.8), "dark"); R.cube("chest", (-5.0, 27.6, -3.0), (10, 2.0, 6.0), "dark")
    R.cube("chest", (-3.2, 26.5, -2.85), (6.4, 1.7, 0.6), "iron"); R.cube("chest", (-2.9, 24.8, -2.75), (5.8, 1.8, 0.5), "iron")              # lames over the belly
    R.cube("chest", (-6.5, 29, -3.5), (13, 7, 7), "iron"); R.cube("chest", (-5.5, 29.6, 3.3), (11, 5.6, 0.6), "dark")                         # the chest, its back plate
    R.cube("chest", (-1.25, 29.3, -3.58), (2.5, 6.5, 0.2), "void")
    for (w, x), y in zip(((0.8, -0.3), (1.8, 0.2), (1.2, -0.4), (2.4, 0.0), (1.0, 0.3)), (29.5, 30.7, 31.9, 33.1, 34.3)):                    # the rift: a jagged crack, not a stripe
        R.cube("chest", (x - w / 2, y, -3.78), (w, 1.2, 0.3), "rift")
    for s, side in ((-1, "R"), (1, "L")):                                                                                             # the two breast plates can be pried apart
        C, P, Rr = tools(s)
        b = R.bone(f"rift{side}", "chest", P((-6.5, 32.5, -3.6)))
        C(b, (-6.6, 29.2, -4.3), (5.4, 6.7, 0.8), "iron"); C(b, (-6.2, 33.0, -4.75), (4.4, 2.2, 0.5), "dark", rot=(0, 0, -10), pivot=(-4, 34, -4.5)); C(b, (-6.0, 30.4, -4.65), (3.8, 1.3, 0.4), "dark", rot=(0, 0, -10), pivot=(-4, 31, -4.5))
        for y, l in ((30.3, 0.8), (32.4, 0.5), (34.4, 0.9)) if s < 0 else ((29.6, 0.5), (31.5, 0.9), (33.6, 0.6)):                    # its inner edge is broken teeth
            C(b, (-1.2, y, -4.25), (l, 0.8, 0.7), "iron")
    R.cube("chest", (-6.9, 35.4, -3.8), (13.8, 1.2, 7.6), "trim")                                                                      # collar
    R.cube("chest", (-2.75, 35.9, -2.75), (5.5, 1.0, 5.5), "iron"); R.cube("chest", (-2.4, 36.7, -2.4), (4.8, 0.9, 4.8), "dark")            # gorget, stepped up the neck
    R.cube("chest", (-7.0, 35.0, 2.2), (14, 2.0, 2.5), "cloth", grad=(0, 0.1)); R.cube("chest", (-5.0, 36.6, 2.5), (10, 1.0, 2.0), "cloth", grad=(0, 0.1))   # the mantle the cloak hangs from
    for y, l in ((26.2, 3.0), (27.9, 3.6), (29.8, 4.4), (31.4, 5.0), (33.0, 4.2), (34.4, 3.4)):                                         # the spine
        R.curve("chest", (0, y, 3.6), (-62, 0, 0), 2, l / 1.82, 1.5, 0.5, (-10, 0, 0), "thorn", d0=0.7, d1=0.4)
    # ---- neck, the open helm (he looks at you), and the crown it grew into
    R.bone("neck", "chest", (0, 36.4, 0)); R.cube("neck", (-1.6, 36, -1.6), (3.2, 2.6, 3.2), "dark"); R.cube("neck", (-2.1, 37.4, -2.1), (4.2, 0.8, 4.2), "iron")
    R.bone("head", "neck", (0, 38, 0))
    R.cube("head", (-3, 39.4, -3.1), (6, 4.4, 6.2), "iron"); R.cube("head", (-2.5, 43.8, -2.6), (5, 1.6, 5.2), "iron")                   # helm, tapering to its top,
    R.cube("head", (-2.2, 37.8, -2.9), (4.4, 1.8, 5.4), "dark")                                                                       # and to a narrow lower face
    R.cube("head", (-2.3, 39.9, -3.3), (4.6, 2.4, 0.4), "void")                                                                       # the opening,
    R.cube("head", (-1.9, 40.8, -3.45), (1.4, 0.8, 0.3), "eye"); R.cube("head", (0.5, 40.8, -3.45), (1.4, 0.8, 0.3), "eye")              # two cold eyes in it
    for s in (-1, 1):
        C, P, Rr = tools(s)
        C("head", (-3.4, 42.0, -3.9), (3.5, 1.1, 1.3), "steel", rot=(0, 0, 9), pivot=(0, 42.4, -3.3))                                  # the brow, drawn down in the middle
        C("head", (-3.3, 38.2, -3.5), (1.1, 2.9, 3.6), "steel"); C("head", (-3.36, 41.0, -3.6), (0.95, 1.2, 0.8), "steel")                  # cheek guards
        for z in (-0.6, 1.5): C("head", (-3.35, 40.6, z - 0.5), (0.8, 3.2, 1.0), "thorn", rot=(0, 0, -4), pivot=(-3, 43.8, z), grad=(0, 0.45))   # roots of the crown down the helm
        C("head", (-1.5, 40.6, 2.75), (1.0, 3.2, 0.8), "thorn", rot=(-4, 0, 0), pivot=(-1, 43.8, 3.1), grad=(0, 0.45))
    R.cube("head", (-0.45, 39.2, -3.7), (0.9, 3.4, 0.6), "steel")                                                                      # nasal bar
    R.cube("head", (-2.8, 37.5, 1.7), (5.6, 2.8, 1.5), "dark", rot=(-12, 0, 0), pivot=(0, 40, 3))                                      # the tail of the helm over the nape
    R.cube("head", (-3.3, 43.2, -3.4), (6.6, 1.0, 6.8), "dark")                                                                       # the band: iron now, the crown grows out of it
    for i, (x, z, ln, rx, rz, broad) in enumerate(KING_CROWN):
        b = R.bone(f"crown{i}", "head", (x, 43.9, z)); w, d, w1, d1 = (2.2, 1.0, 0.6, 0.6) if i < 3 else (1.6, 0.7, 0.4, 0.3)       # (the three great ones of his left are thicker)
        if not broad: w, d, w1, d1 = d, w, d1, w1
        if ln < 3:                                                                                                                 # broken off: a thick stump, flat-topped, its break pale,
            w, d = (2.2, 1.4) if broad else (1.4, 2.2)
            e = R.spar(b, (x, 43.4, z), (rx, 0, rz), 2.9, w, "thorn", d=d, grad=(0, 0.25))
            R.spar(b, tuple(np.array(e) - axis((rx, 0, rz)) * 0.15), (rx, 0, rz), 0.4, w - 0.4, "frac", d=d - 0.4)
            R.spar(b, tuple(np.array(e) + turn((rx, 0, rz), (w / 2 - 0.3, -0.2, d / 2 - 0.3) if broad else (w / 2 - 0.3, -0.2, 0.3 - d / 2))), (rx, 0, rz), 1.1, 0.5, "frac")   # one splinter left standing
        else:
            R.curve(b, (x, 43.5, z), (rx, 0, rz), 4, ln / 3.46, w, w1, (-6, 0, -rz * 0.12), "thorn", d0=d, d1=d1)
    for x, z, ln, rx, rz in ((1.4, -3.1, 3.4, 16, 8), (-0.4, -3.1, 2.6, 18, -2), (3.1, 0.5, 3.5, -4, 24), (0.0, 3.1, 3.2, -40, 0), (2.0, 2.8, 2.8, -26, 16)):
        R.spar("head", (x, 43.9, z), (rx, 0, rz), ln, 0.8, "thorn", d=0.6, grad=(0.2, 0.9))                                           # lesser thorns between
    R.curve("head", (3.2, 43.6, -1.6), (10, 0, 150), 3, 2.4, 1.3, 0.4, (12, 0, 12), "thorn", d0=0.7, d1=0.3)                           # one grown down over his left cheek
    R.bone("jaw", "head", (0, 39.6, -1.5)); R.cube("jaw", (-2.5, 37.5, -4.2), (5.0, 2.3, 2.9), "dark"); R.cube("jaw", (-0.7, 36.8, -4.0), (1.4, 0.9, 1.8), "iron")
    for x in (-1.8, -0.6, 0.6, 1.8): R.cube("jaw", (x - 0.25, 37.8, -4.45), (0.5, 1.7, 0.3), "steel")                                   # the grille
    # ---- arms: pauldrons of five fanned leaves bristling upward, long thin limbs, a hand that can close
    for s, side in ((-1, "right"), (1, "left")):
        C, P, Rr = tools(s); k = 1.0 if s < 0 else 1.25                                                                             # (the left bristles taller, like the crown)
        lo = R.bone(f"{side}Pauldron", "chest", P((-6.2, 36.0, 0)))
        hi = R.bone(f"{side}PauldronTop", lo, P((-6.4, 38.4, 0)))
        leaf = lambda i: ((-5.8 - 0.25 * i, 36.9 + 1.4 * i, 0.0), (0, 0, 14.0 * i - 10))
        for i, (w, d) in enumerate(KING_PLATES):
            pv, rot = leaf(i); b = lo if i < 2 else hi; kind = ("iron", "dark")[i % 2]
            C(b, (pv[0] - w, pv[1] - 1.1, -d / 2), (w, 2.2, d), kind, rot=rot, pivot=pv)
            C(b, (pv[0] - w + 1.0, pv[1] - 2.3, -d * 0.3), (w, 1.4, d * 0.6), "dark" if i % 2 == 0 else "void", rot=rot, pivot=pv)        # and a liner under it: no daylight between the leaves
            tip = np.array(pv) + turn(rot, (-w + 0.4, 0, 0))
            R.curve(b, P(tip), Rr((0, 0, -68 + 14 * i)), 2, 1.5, 2.2, 0.7, Rr((0, 0, 28)), kind, d0=d * 0.5, d1=1.0)                    # each leaf ends in a hooked point
        C(lo, (-14.9, 35.9, -4.95), (1.0, 1.0, 9.9), "trim", rot=(0, 0, -10), pivot=(-5.8, 36.9, 0))                                                                         # (only the lowest keeps its bronze lip)
        for i, f, z, ln, rz, rx in ((4, 0.45, 0.4, 5.0, -27, -4), (3, 0.6, -1.6, 5.3, -39, 12), (3, 0.5, 2.0, 5.3, -35, -24), (2, 0.62, 0.2, 6.5, -36, 2),
                                    (2, 0.55, -2.8, 5.0, -38, 25), (2, 0.72, 2.7, 4.0, -46, -25), (2, 0.92, -0.4, 3.0, -58, 4)):
            pv, rot = leaf(i); base = np.array(pv) + turn(rot, (-KING_PLATES[i][0] * f, 0.4, z)); n = 3 if ln > 5.2 else 2
            R.curve(hi, P(base), Rr((rx, 0, rz)), n, ln * k / (1 + 0.82 * (n - 1)), 1.5, 0.45, Rr((-rx * 0.12, 0, 8)), "thorn", d0=0.7, d1=0.35)
        a = R.bone(f"{side}Arm", "chest", P((-8.3, 33.4, 0)), Rr((8, 0, 9) if s < 0 else (3, 0, 8)))
        C(a, (-10.7, 31.0, -2.4), (4.8, 4.6, 4.8), "dark"); C(a, (-10.1, 24.6, -1.8), (3.6, 9.6, 3.6), "dark"); C(a, (-10.5, 27.0, -2.2), (4.4, 3.6, 4.4), "iron")   # shoulder ball, arm, its plate
        fa = R.bone(f"{side}Forearm", a, P((-8.3, 25.5, 0)), Rr((-14, 0, 0) if s < 0 else (-12, 0, 0)))
        C(fa, (-10.3, 16.6, -2.1), (4.0, 10.2, 4.2), "iron"); C(fa, (-9.8, 15.3, -1.7), (3.0, 1.7, 3.4), "dark"); C(fa, (-10.8, 23.8, -2.5), (5, 3.4, 5), "dark")                           # forearm, and a cop that closes the elbow
        C(fa, (-11.0, 21.4, -2.8), (5.4, 1.4, 5.6), "trim"); C(fa, (-10.7, 19.5, -2.5), (4.8, 1.9, 5.0), "iron")                        # the gauntlet's flared cuff
        R.curve(fa, P((-8.3, 25.6, 2.2)), Rr((-58, 0, 0)), 3, 2.4, 1.4, 0.5, Rr((14, 0, 0)), "thorn", d0=0.8, d1=0.4)                    # the elbow's thorn
        for y in (18.2, 20.2): R.spar(fa, P((-10.2, y, 0.5)), Rr((-20, 0, -80)), 2.5, 0.9, "thorn", d=0.6)
        h = R.bone(f"{side}Hand", fa, P((-8.3, 16.8, 0)), (24, 18, 0) if s < 0 else (0, 0, 0))     # (the sword hand cocks its wrist down and out: the blade stays square in the fist)
        C(h, (-9.9, 12.4, -2.0), (3.2, 4.8, 4.0), "dark"); C(h, (-10.3, 13.2, -2.2), (0.8, 3.4, 4.4), "iron")                           # palm, the plate on its back
        fi = R.bone(f"{side}Fingers", h, P((-9.6, 12.6, 0))); th = R.bone(f"{side}Thumb", h, P((-7.2, 13.4, -1.6)))
        for q in range(4):
            z = -2.0 + q * 1.05
            if s < 0:                                                                                                              # the sword hand, closed round the grip
                C(fi, (-10.15, 11.2, z), (1.05, 1.9, 0.85), "iron"); C(fi, (-10.0, 10.9, z + 0.03), (2.1, 0.9, 0.79), "iron")      # (down the back of the grip, then under it)
            else:
                C(fi, (-10.1, 10.7, z), (1.0, 1.9, 0.85), "iron"); C(fi, (-10.0, 9.1 + 0.2 * (q % 3 == 0), z), (0.9, 1.8, 0.8), "iron", rot=(0, 0, -16), pivot=(-9.6, 10.8, z))
        if s < 0: C(th, (-7.9, 10.95, -2.25), (1.0, 2.9, 1.1), "iron")                                                                      # the thumb closes the ring on the near side
        else: C(th, (-7.2, 11.0, -2.2), (1.0, 2.6, 1.0), "iron", rot=(0, 0, 14), pivot=(-6.8, 13.2, -1.7))
    # ---- the saw-backed greatsword, 44 long. It is authored pointing forward out of the fist; its rest pose carries it low, point to the ground ahead
    R.bone("sword", "rightHand", (-8.5, 12.4, 0), KING_SWORD_BIND)
    R.cube("sword", (-9.1, 11.8, -3.0), (1.2, 1.2, 11.0), "leather"); R.cube("sword", (-9.4, 11.5, 8.0), (1.8, 1.8, 1.6), "trim")             # grip (room for both hands), pommel
    R.cube("sword", (-8.9, 12.0, 9.4), (0.8, 0.8, 1.3), "thorn")
    R.cube("sword", (-9.5, 10.5, -4.8), (2.0, 3.8, 1.8), "trim")                                                                       # guard, its quillons two thorn branches hooked at the blade
    R.curve("sword", (-8.5, 14.0, -3.9), (12, 0, 0), 3, 2.5, 1.2, 0.45, (24, 0, 0), "thorn", d0=1.2, d1=0.5)
    R.curve("sword", (-8.5, 10.8, -3.9), (168, 0, 0), 3, 2.5, 1.2, 0.45, (-24, 0, 0), "thorn", d0=1.2, d1=0.5)
    R.cube("sword", (-8.9, 10.8, -7.0), (0.8, 3.2, 2.3), "dark")                                                                      # ricasso: a notch before the edge begins
    for z0, z1, y, hgt in ((-15, -7, 9.15, 6.5), (-24, -15, 9.65, 5.5), (-30, -24, 10.4, 4.0),                                     # the blade, narrowing in three lengths,
                           (-31.3, -30, 10.5, 3.2), (-32.4, -31.3, 10.7, 2.4), (-33.2, -32.4, 11.0, 1.6), (-33.6, -33.2, 11.3, 0.8)):     # then stepping to the point
        R.cube("sword", (-8.95, y, z0), (0.9, hgt, z1 - z0), "blade")
    R.cube("sword", (-9.05, 11.6, -14.2), (1.1, 1.6, 6.6), "dark"); R.cube("sword", (-9.05, 11.7, -23.4), (1.1, 1.4, 8.6), "dark"); R.cube("sword", (-9.02, 11.9, -28.5), (1.04, 1.0, 4.4), "dark")   # the fuller,
    for z, l, y, hgt in ((-17.1, 2.2, 11.9, 1.0), (-20.2, 2.7, 12.25, 0.8), (-23.0, 1.9, 11.8, 0.9)): R.cube("sword", (-9.12, y, z), (1.24, hgt, l), "rift")                                      # cracked through: the same cold light
    z = -8.2
    for q, (gap, hgt) in enumerate(((0, 3.4), (2.3, 4.2), (1.9, 3.2), (2.2, 4.4), (1.8, 3.6), (2.4, 4.0), (1.9, 3.0), (2.1, 3.8), (1.8, 3.0), (2.0, 3.2), (1.7, 2.6), (1.7, 2.2))):
        z -= gap                                                                                                                    # twelve teeth along the back, raked to the point, unevenly set
        R.spar("sword", (-8.5, (15.1 if z > -15 else 14.6 if z > -24 else 13.9) - 0.3, z), (38, 0, 0), hgt, 0.8, "blade", d=2.0 if hgt > 3 else 1.6, grad=(0.3, 1.0))
    for z in (-24.6, -26.8, -28.8): R.spar("sword", (-8.5, 10.7, z), (146, 0, 0), 1.9, 0.7, "blade", d=1.3, grad=(0.3, 1.0))             # three small ones under the point
    # ---- legs: long, plated, a thorn at each knee and toe
    for s, side in ((-1, "right"), (1, "left")):
        C, P, Rr = tools(s)
        l = R.bone(f"{side}Leg", "root", P((-2.7, 22.5, 0)), Rr((-3, 0, 2)))
        C(l, (-5.2, 20.5, -2.5), (5, 4, 5), "dark"); C(l, (-4.7, 11.4, -2.1), (4.0, 10.6, 4.2), "dark")                                 # a block that closes the hip, the thigh
        C(l, (-5.0, 14.4, -2.5), (4.6, 5.6, 4.9), "iron"); C(l, (-4.8, 18.4, -2.75), (4.2, 2.2, 0.6), "dark")                            # cuisse
        sh = R.bone(f"{side}Shin", l, P((-2.7, 12, 0)), Rr((6, 0, 0)))
        C(sh, (-4.6, 2.2, -2.0), (3.8, 10.6, 4.0), "iron"); C(sh, (-4.9, 8.8, -2.3), (4.4, 2.6, 4.6), "dark")                           # greave
        C(sh, (-5.2, 10.6, -3.5), (5.0, 3.0, 2.4), "iron"); C(sh, (-4.5, 13.0, -3.4), (3.6, 1.5, 1.0), "dark", rot=(-14, 0, 0), pivot=(-2.7, 13.2, -3.0))   # knee cop, its pointed upper lame,
        R.curve(sh, P((-2.7, 12.4, -3.3)), Rr((46, 0, 0)), 3, 2.3, 1.4, 0.5, Rr((-14, 0, 0)), "thorn", d0=0.8, d1=0.4)                   # and the knee's thorn
        C(sh, (-3.1, 3.0, -2.6), (0.8, 7.6, 1.2), "iron"); C(sh, (-3.05, 4.4, 1.8), (0.7, 6.2, 1.3), "dark")                             # a crest down the shin, a fin down the calf
        C(sh, (-4.85, 2.3, -2.25), (4.3, 1.2, 4.5), "dark")
        ft = R.bone(f"{side}Foot", sh, P((-2.7, 2.6, 0)), Rr((-3, 0, 0)))
        C(ft, (-4.7, 0, -1.2), (4.0, 3.0, 3.8), "dark")
        C(ft, (-4.9, 0, -4.2), (4.4, 2.6, 3.0), "iron"); C(ft, (-4.6, 0, -6.4), (3.8, 2.0, 2.2), "dark"); C(ft, (-4.2, 0, -8.2), (3.0, 1.4, 1.8), "iron")   # the sabaton in three stepped lames
        R.curve(ft, P((-2.7, 0.7, -7.9)), Rr((72, 0, 0)), 2, 2.3, 1.1, 0.5, Rr((-16, 0, 0)), "thorn", d0=0.7, d1=0.4)
        R.spar(ft, P((-2.7, 1.6, 2.3)), Rr((-58, 0, 0)), 1.8, 0.9, "thorn", d=0.6)
    # ---- the cloak: seven strips hung on an arc under the pauldrons, three joints each, each its own length, torn and slit
    for i, (x, w, z, low) in enumerate(KING_CAPE):
        z += 0.3 * (i % 2); top = 35.4; tongues = ((0.0, 0.34, 1.0), (0.4, 0.24, 0.35), (0.68, 0.32, 0.7)) if i % 2 == 0 else ((0.0, 0.42, 0.55), (0.55, 0.45, 1.0))
        ck = ("cloth", "clothD")[i % 2]; tl = 2.2 + 0.5 * (i % 3); total = top - low - tl; ls = (total * 0.36, total * 0.34, total * 0.30); y = top; par = "chest"; g = 0.0
        for j, (L, bind) in enumerate(zip(ls, ((8 + abs(x) * 0.35, x * 2.6, -x * 0.5), (3, 0, 0), (-4, 0, 0)))):
            b = R.bone(f"cape{i}" + ("", "b", "c")[j], par, (x, y, z + 0.25), bind); par = b; g1 = g + L / (total + tl)
            if j == 1 and i in (1, 3, 5):                                                                                           # a slit up the middle length
                R.cube(b, (x - w / 2, y - L * 0.4, z), (w, L * 0.4, 0.5), ck, grad=(g, g + (g1 - g) * 0.4))
                for x0, w0 in ((x - w / 2, w / 2 - 0.5), (x + 0.5, w / 2 - 0.5)): R.cube(b, (x0, y - L, z), (w0, L * 0.6, 0.5), ck, grad=(g + (g1 - g) * 0.4, g1))
            else:
                R.cube(b, (x - w / 2, y - L, z), (w, L, 0.5), ck, grad=(g, g1))
            y -= L; g = g1
        for f0, fw, fl in tongues: R.cube(par, (x - w / 2 + f0 * w, y - tl * fl, z), (fw * w, tl * fl, 0.5), ck, grad=(g, g + (1 - g) * fl))
    return R


def king_idle():
    """Always running on the client: breath, the cloak and tabard, the weight of the sword, a restless left hand."""
    b = lambda *r: {"rotation": list(r)}
    t = "query.life_time"
    out = {"chest": b(f"math.sin({t} * 70) * 1.4", 0, 0), "head": b(f"query.target_x_rotation * 0.5 + math.sin({t} * 70 - 40) * 1.2", "query.target_y_rotation * 0.6", 0),
           "rightArm": b(f"math.sin({t} * 70) * 1.2", 0, f"math.sin({t} * 70) * 0.8"), "leftArm": b(f"-math.sin({t} * 70) * 1.2", 0, f"-math.sin({t} * 70) * 0.8"),
           "rightForearm": b(f"math.sin({t} * 70 - 30) * 1.5", 0, 0), "sword": b(f"math.sin({t} * 70 - 60) * 1.2", 0, 0),
           "leftForearm": b(f"math.sin({t} * 52) * 2.5", 0, 0), "leftHand": b(0, 0, f"math.sin({t} * 52 - 40) * 3"),
           "leftFingers": b(0, 0, f"8 + math.sin({t} * 41) * 8"), "leftThumb": b(0, 0, f"-4 - math.sin({t} * 41 - 30) * 5"),
           "jaw": b(f"1.5 + math.sin({t} * 70) * 1.5", 0, 0),
           "rightPauldron": b(0, 0, f"math.sin({t} * 70) * 0.9"), "leftPauldron": b(0, 0, f"-math.sin({t} * 70) * 0.9"),
           "rightPauldronTop": b(0, 0, f"math.sin({t} * 70 - 35) * 0.7"), "leftPauldronTop": b(0, 0, f"-math.sin({t} * 70 - 35) * 0.7"),
           "tabard": b(f"math.sin({t} * 80) * 2.0 - math.max(query.modified_move_speed, query.property('bw:gait')) * 14", 0, f"math.sin({t} * 47) * 1.2"),
           "tabardB": b(f"math.sin({t} * 80 - 70) * 3.5 - math.max(query.modified_move_speed, query.property('bw:gait')) * 12", 0, 0),
           "tassetBack": b(f"math.max(query.modified_move_speed, query.property('bw:gait')) * 10", 0, 0)}
    for i in range(7):
        ph = i * 38
        out[f"cape{i}"] = b(f"math.sin({t} * 95 + {ph}) * 3.0 + math.max(query.modified_move_speed, query.property('bw:gait')) * 20", 0, f"math.sin({t} * 60 + {ph}) * 1.4")
        out[f"cape{i}b"] = b(f"math.sin({t} * 95 + {ph} - 70) * 4.5 + math.max(query.modified_move_speed, query.property('bw:gait')) * 14", 0, 0)
        out[f"cape{i}c"] = b(f"math.sin({t} * 95 + {ph} - 140) * 6 + math.max(query.modified_move_speed, query.property('bw:gait')) * 10", 0, f"math.sin({t} * 60 + {ph} - 90) * 2")
    return {"loop": True, "bones": out}


def king_walk():
    w = "variable.bw_walk"
    b = lambda *r: {"rotation": list(r)}
    return {"loop": True, "bones": {
        "rightLeg": b(f"{w} * 0.8", 0, 0), "leftLeg": b(f"-{w} * 0.8", 0, 0),
        "rightShin": b(f"math.max(0, -{w}) * 0.7", 0, 0), "leftShin": b(f"math.max(0, {w}) * 0.7", 0, 0),
        "rightFoot": b(f"math.min(0, {w}) * 0.3", 0, 0), "leftFoot": b(f"math.min(0, -{w}) * 0.3", 0, 0),
        "waist": b(0, f"{w} * 0.14", f"{w} * 0.05"), "chest": b(f"math.abs({w}) * 0.06", f"-{w} * 0.2", 0),
        "leftArm": b(f"{w} * 0.45", 0, 0), "rightArm": b(f"-{w} * 0.18", 0, 0), "leftForearm": b(f"math.min(0, {w}) * 0.3", 0, 0),
        "tassetFR": b(f"math.min(0, {w}) * 0.7", 0, 0), "tassetFL": b(f"math.min(0, -{w}) * 0.7", 0, 0),          # the thigh plates ride up on the leg that swings forward
        "tassetSR": b(0, 0, f"math.abs({w}) * 0.08"), "tassetSL": b(0, 0, f"-math.abs({w}) * 0.08"),
        # Cloth has no collision: whatever swings a thigh must also push the cloth off it, by about half the thigh's angle - the tabard forward
        # with the leading leg, the cloak strip behind each leg (cape2 right, cape4 left) back with the trailing one. Attack clips: the same rule.
        "tabard": b(f"-math.abs({w}) * 0.4", 0, 0), "cape2": b(f"math.max(0, {w}) * 0.4", 0, 0), "cape4": b(f"math.max(0, -{w}) * 0.4", 0, 0)}}


# =====================================================================================================================
# The Coil Sovereign: about 86 units to the tips of its scythes as authored (10.8 blocks at scale 2)
# =====================================================================================================================
SERP_PAL = {"scale": ((126, 36, 28), "scale"), "ridge": ((70, 20, 20), "scale"), "belly": ((182, 172, 176), "belly"), "bellyD": ((150, 140, 145), "belly"), "skin": ((140, 54, 40), "flesh"),
            "skinD": ((104, 36, 32), "flesh"), "skinL": ((162, 72, 50), "flesh"), "pale": ((172, 154, 160), "flesh"), "paleD": ((138, 120, 130), "flesh"),
            "bone": ((222, 208, 180), "bone"), "rattle": ((176, 150, 112), "bone"), "obsid": ((30, 28, 36), "blade"), "edge": ((74, 72, 92), "blade"), "horn": ((40, 36, 44), "thorn"),
            "eye": ((255, 190, 60), "glow"), "maw": ((70, 14, 20), "flesh"), "tongue": ((150, 30, 44), "flesh"), "ember": ((255, 120, 40), "glow")}
COIL_N, TAIL_N, COLUMN_N = 21, 4, 7
# the coil's centre line, in turns from where the column leaves it: (turn, radius, height of the underside, width of the body, its middle's x and z,
# how its plane tips toward +x and +z) - three loops, none level with or centred on another
_COIL = ((0.00, 7.0, 11.8, 10.0, 0.0, 1.2, 0.11, -0.06), (0.45, 7.8, 11.4, 10.2, 0.0, 1.2, 0.11, -0.06), (0.70, 11.0, 6.8, 11.0, -2.0, -1.8, -0.10, 0.08),
         (1.40, 11.8, 5.6, 12.0, -2.0, -1.8, -0.10, 0.08), (1.62, 12.8, 0.5, 13.0, 0.6, 0.4, 0, 0), (2.00, 14.2, 0.0, 12.4, 0.6, 0.4, 0, 0),
         (2.34, 15.4, 0.0, 9.5, 0.6, 0.4, 0, 0), (2.56, 18.8, 0.0, 6.0, 0.3, 0.2, 0, 0), (2.70, 20.4, 0.0, 4.4, 0, 0, 0, 0), (2.78, 20.6, 2.4, 3.6, 0, 0, 0, 0),
         (2.86, 19.8, 9.0, 3.0, 0, 0, 0, 0))
_COIL_END = 2.86                                                         # ...which leaves the rattle raised at its front left
_COLUMN = ((-40, 8), (-34, -4), (-14, -10), (10, -4), (20, 7), (10, 6), (-2, 0))     # each segment's lean forward and to its left, from upright


def _euler(M):
    """The bone rotation that rig._rot turns back into the matrix M."""
    b = -math.asin(max(-1.0, min(1.0, M[2, 0])))
    return (round(-math.degrees(math.atan2(M[2, 1], M[2, 2])), 2), round(-math.degrees(b), 2), round(math.degrees(math.atan2(M[1, 0], M[0, 0])), 2))


def _aim(d):
    """The rotation that points a cube's +y along d (model space)."""
    d = np.array(d, float); d /= np.linalg.norm(d)
    return (-math.degrees(math.asin(max(-1.0, min(1.0, d[2])))), 0.0, math.degrees(math.atan2(d[0], d[1])))


def _frame(up, out):
    """A bone rotation for a right-side limb drawn straight up: +y goes to `up`, its outer side (-x) leans to `out`."""
    y = flip(up); y /= np.linalg.norm(y); o = flip(out); x = o - y * np.dot(o, y); x /= np.linalg.norm(x)
    return _euler(np.column_stack((x, y, np.cross(x, y))))


def _coil_at(u):
    k = np.array(_COIL); r, y, w, cx, cz, tx, tz = (float(np.interp(u, k[:, 0], k[:, i])) for i in range(1, 8)); a = math.radians(-360 * u)
    dx, dz = r * math.sin(a), -r * math.cos(a)
    return np.array((cx - 0.9 + dx, y + tx * dx + tz * dz, cz - 0.8 + dz)), r, w


def _coil_path():
    """The joints of the coil and tail: marched along the centre line in chords that suit the bend, scaled to end where the line does."""
    def march(g):
        u, out = 0.0, []
        for i in range(COIL_N + TAIL_N):
            p, r, w = _coil_at(u); L = g * (min(0.66 * r, 9.6) if i < COIL_N else 6.4); lo, hi = u, u + 0.4
            for _ in range(40):
                mid = (lo + hi) / 2
                if np.linalg.norm(_coil_at(mid)[0] - p) < L: lo = mid
                else: hi = mid
            out.append((p, w, _coil_at(lo)[0], u)); u = lo
        return out, u
    lo, hi = 0.6, 1.6
    for _ in range(40):
        mid = (lo + hi) / 2
        if march(mid)[1] < _COIL_END: lo = mid
        else: hi = mid
    return march(lo)[0]


def serpent():
    R = Rig("serpent", 1024, SERP_PAL, density=2)
    R.bone("root", None, (0, 0, 0))
    R.bone("base", "root", (0, 0, 0))

    def bar(bone, a, b, w, kind, d=None, ext=0.0, grad=None, turn=False):
        """A bar from a to b (both in the bone's rest space). `turn` swaps its two flat edges (a blade is lit along its -x one)."""
        a, b = np.array(a, float), np.array(b, float); v = b - a; L = float(np.linalg.norm(v)); v /= L
        R.spar(bone, tuple(a - v * ext), _euler(_rot(*_aim(v)) @ _rot(0, 180, 0)) if turn else _aim(v), L + 2 * ext, w, kind, d, grad=grad)

    def chain(bone, pts, w0, w1, kind, d0=None, d1=None, ext=0.3):
        """Bars end to end through the points, thinning: a horn, a claw, a fang."""
        n = len(pts) - 1
        for i in range(n):
            f = i / max(1, n - 1)
            bar(bone, pts[i], pts[i + 1], w0 + (w1 - w0) * f, kind, None if d0 is None else d0 + (d1 - d0) * f, ext, grad=(i / n, (i + 1) / n))
            R.bones[bone]["cubes"][-1]["chain"] = (bone, tuple(pts[0]), n)                 # (links of one chain do not shade one another)

    def bez(p, n):
        p = [np.array(q, float) for q in p]
        return [tuple((1 - t) ** 3 * p[0] + 3 * (1 - t) ** 2 * t * p[1] + 3 * (1 - t) * t * t * p[2] + t ** 3 * p[3]) for t in (i / n for i in range(n + 1))]

    # ---- the coil: three loops stacked on one another, every length of it a joint, the tail lying out along the ground
    path = _coil_path()
    prev, world, q = "base", np.eye(3), np.array(path[0][0])
    for i, (p, w, nxt, u) in enumerate(path):
        t = flip(nxt - p); L = float(np.linalg.norm(t)); t /= L
        x = np.cross((0, 1, 0), t); x /= np.linalg.norm(x); W = np.column_stack((x, np.cross(t, x), t))
        name = f"coil{i}" if i < COIL_N else "tailTip" if i == COIL_N else f"tail{i - COIL_N - 1}"
        R.bone(name, prev, tuple(q), _euler(world.T @ W))
        h = 0.69 * w; ext = 0.19 * w + 0.3; z = q[2]; inf = 0.04 * (i % 2)
        o = 1 if np.dot(flip(W @ flip((1, 0, 0))), (p[0], 0, p[2])) > 0 else -1                                      # which side is the outside of the bend
        R.cube(name, (q[0] - w / 2, q[1] + 0.14 * h, z - ext), (w, 0.6 * h, L + 2 * ext), "scale", inflate=inf)
        R.cube(name, (q[0] - 0.36 * w, q[1], z - ext + 0.2), (0.72 * w, h, L + 2 * ext - 0.4), "scale", inflate=inf)
        R.cube(name, (q[0] - 0.2 * w, q[1] + h - 0.1, z - ext * 0.5), (0.4 * w, 0.6, L + ext), "ridge")
        bh = 0.35 * h if q[1] > 0.5 or i >= COIL_N else 1.5                                                           # the belly: one unbroken band low on the flank
        R.cube(name, (q[0] - w / 2 - 0.5, q[1], z - ext), (w + 1.0, bh, L + 2 * ext), "bellyD", inflate=inf)
        if i < COIL_N: R.cube(name, (q[0] - w / 2 - 0.3, q[1] + bh, z - 0.8), (w + 0.6, 0.82 * h - bh, 1.6), "ridge")           # a collar over the joint, above it
        top = u < 0.5; lean = 12 if top else 40 if u < 1.5 else 0; sl = 4.6 - 2.0 * i / COIL_N
        if i >= COIL_N: sl = 2.2
        for k in range(2 if top else 1 if u < 1.5 or i >= COIL_N else 0):                                                                           # the keel: blades raked toward the tail
            sx = q[0] + o * (0.0 if lean < 20 else 0.3 * w if lean < 50 else 0.46 * w); sy = q[1] + (h if lean < 50 else 0.8 * h)
            R.spar(name, (sx, sy - 0.4, z + L * (0.5 if not top else 0.25 + 0.5 * k)), (-38, 0, o * lean), sl * (1.0 - 0.2 * k), 0.8, "obsid", d=min(1.8, 0.3 * w + 0.4))
        prev, world, q = name, W, q + (0, 0, L)
    for k, rw in enumerate((3.0, 2.6, 2.2, 1.6)):                                                                 # the rattle, and the sting
        R.cube(prev, (q[0] - rw / 2, q[1] + 0.9 - rw / 2, q[2] + 0.2 + k * 1.5), (rw, rw, 1.6), "rattle" if k % 2 else "bone")
    R.spar(prev, (q[0], q[1] + 0.9, q[2] + 6.0), (-90, 0, 0), 3.2, 0.9, "horn")

    # ---- the column: a cobra's S rising from the front of the coil, swaying back over its middle
    S0 = np.array((0.0, 12.4, -6.2)); L = 5.0
    prev, world, p = "base", np.eye(3), S0.copy()
    for i in range(COLUMN_N):
        w = (11.8, 11.6, 11.2, 10.6, 10.8, 11.2, 10.4)[i]; d = 10.0 - 0.4 * i; ext = 1.3
        W = _rot(_COLUMN[i][0], 0, _COLUMN[i][1])
        name = R.bone(f"spine{i}", prev, tuple(p), _euler(world.T @ W))
        R.cube(name, (-w / 2, p[1] - ext, p[2] - 0.26 * d), (w, L + 2 * ext, 0.62 * d), "scale", inflate=0.04 * (i % 2))
        R.cube(name, (-0.36 * w, p[1] - ext + 0.2, p[2] - d / 2), (0.72 * w, L + 2 * ext - 0.4, d), "scale", inflate=0.04 * (i % 2))
        R.cube(name, (-w / 2 - 0.5, p[1] - 1.0, p[2] - 0.26 * d - 0.5), (w + 1.0, 2.0, 0.62 * d + 1.0), "ridge")           # the collar that hides the joint
        for k in range(2):                                                                                       # belly scutes: chevrons, each lapping the next
            y = p[1] + 0.2 + k * 2.8
            for s in (-1, 1):
                R.cube(name, (0 if s > 0 else -0.37 * w, y, p[2] - d / 2 - 0.55 - 0.04 * k), (0.37 * w, 3.5, 0.7), "belly", rot=(0, 0, -12 * s), pivot=(0, y, p[2] - d / 2))
        R.spar(name, (0, p[1] + 1.6, p[2] + d / 2 - 0.3), (-56, 0, 0), 4.2, 0.8, "obsid", d=2.6)
        prev, world, p = name, W, p + (0, L, 0)
    yT, z0 = p[1], p[2]
    for s, side in ((-1, "right"), (1, "left")):                                                                 # the hood under the ribs
        M = (lambda o, sz: o) if s < 0 else mx
        rr = (lambda r: r) if s < 0 else mr
        h = R.bone(f"{side}Hood", prev, (s * 4.6, yT - 6, z0 - 0.5), rr((0, -14, 20)))
        R.cube(h, M((-9.4, yT - 11.5, z0 - 1.0), (5.2, 12, 1.0)), (5.2, 12, 1.0), "scale")
        R.cube(h, M((-11.6, yT - 8.5, z0 - 0.7), (3.0, 8.5, 0.8)), (3.0, 8.5, 0.8), "ridge")
        R.cube(h, M((-9.0, yT - 10.8, z0 - 1.4), (4.2, 10.4, 0.5)), (4.2, 10.4, 0.5), "paleD")
        for k in range(2): R.cube(h, M((-11.2, yT - 8.6 + k * 4.2, z0 - 1.6), (6.4, 0.6, 0.5)), (6.4, 0.6, 0.5), "bone")

    # ---- the wasp waist: bare ribs hooked round a core of embers
    R.bone("waist", prev, (0, yT, z0), (2, 0, 0))
    R.cube("waist", (-3.0, yT - 1.2, z0 - 2.0), (6.0, 10.4, 5.0), "skinD")
    R.cube("waist", (-4.4, yT - 1.6, z0 - 3.2), (8.8, 2.6, 7.0), "skin")                                          # where the scales end
    for k in range(6):
        y = yT + 1.6 + k * 1.25
        R.cube("waist", (-0.75, y, z0 - 2.7), (1.5, 0.9, 0.9), "ember")
        if k % 2: R.cube("waist", (-0.9, y - 0.6, z0 + 2.6), (1.8, 1.6, 1.3), "bone")                               # vertebrae
        g = 0.82 + 0.07 * k
        for s in (-1, 1):
            a = (s * 2.4, y + 0.6, z0 + 0.6); b = (s * (2.4 + 4.0 * g), y + 0.1, z0 - 1.4); c = (s * (2.4 + 4.6 * g), y - 0.5, z0 - 1.4 - 3.0 * g)
            bar("waist", a, b, 1.1, "bone", ext=0.2); bar("waist", b, c, 0.9, "bone", ext=0.3)

    # ---- the chest: twice the column across, slabs of muscle over it
    cy = yT + 8.4
    R.bone("chest", "waist", (0, cy, z0), (2, 0, 0))
    R.cube("chest", (-7.5, cy - 2.4, z0 - 4.4), (15, 3.4, 9.0), "skinD")                                           # the taper into the waist
    R.cube("chest", (-11, cy, z0 - 5.4), (22, 7, 11), "skin")
    R.cube("chest", (-13, cy + 5, z0 - 6), (26, 8.6, 12), "skin")
    R.cube("chest", (-17, cy + 9.4, z0 - 4.6), (34, 5.2, 9.6), "skin")                                             # the yoke of the shoulders
    for s in (-1, 1):
        M = (lambda o, sz: o) if s < 0 else mx
        rr = (lambda r: r) if s < 0 else mr
        c = lambda o, sz, kind, rot=None, piv=None: R.cube("chest", M(o, sz), sz, kind, rot=rr(rot) if rot else None, pivot=(s * -piv[0], piv[1], piv[2]) if piv else None)
        c((-12.4, cy + 13.2, z0 - 3.2), (9, 5, 7), "skinD", (0, 0, 25), (-3.4, cy + 15.5, z0))                       # trapezius, sloping from the neck
        pv = (-0.5, cy + 8, z0 - 6.2)
        c((-11.6, cy + 10.2, z0 - 7.7), (11.1, 3.4, 2.0), "skinL", (0, -8, 0), pv)                                   # the breast, in three bands
        c((-12.0, cy + 7.4, z0 - 8.1), (11.5, 3.0, 2.4), "skin", (0, -8, 0), pv)
        c((-11.2, cy + 5.2, z0 - 7.7), (10.4, 2.4, 2.0), "pale", (0, -8, 0), pv)
        for k in range(3):                                                                                       # serratus, stepping down into the ribs
            c((-11.6 + k * 1.3, cy + 3.2 - k * 1.9, z0 - 6.3 + 0.2 * k), (4.6, 1.6, 2.2), "paleD" if k % 2 else "pale", (0, 0, -18), (-9.3 + k * 1.3, cy + 4 - k * 1.9, z0 - 5))
        c((-12.4, cy + 2.4, z0 + 3.2), (10.4, 9.0, 3.6), "skinD")                                                   # the back
        c((-10.0, cy + 6, z0 + 5.6), (7.0, 6.0, 2.0), "scale")
    for k, wd in enumerate((4.6, 5.6, 6.4)): R.cube("chest", (-wd / 2, cy - 2.0 + k * 2.3, z0 - 6.0 - 0.3 * k), (wd, 2.1, 1.4), "pale" if k != 1 else "paleD")   # the belly's plates
    R.cube("chest", (-0.5, cy + 5.4, z0 - 6.9), (1.0, 8.0, 1.2), "skinD")                                          # breastbone
    for k in range(6):                                                                                           # the crest runs on down the back
        R.spar("chest", (0, cy + 0.5 + k * 2.6, z0 + 6.8 - 0.25 * k), (-64 + k * 3, 0, 0), 3.4 + 0.5 * k, 0.8, "obsid", d=2.2)

    # ---- one length of neck, and the head carried low in front of the shoulders
    ny = cy + 13.0
    R.bone("neck", "chest", (0, ny, z0 - 1.5), (20, 0, 0))
    R.cube("neck", (-3.6, ny - 2.2, z0 - 5.2), (7.2, 8.0, 7.6), "skin"); R.cube("neck", (-3.0, ny - 0.5, z0 + 1.8), (6.0, 5.6, 1.4), "scale")
    for k in range(2): R.spar("neck", (0, ny + 1.0 + k * 2.4, z0 + 3.0), (-52 + k * 8, 0, 0), 5.0 + 0.5 * k, 0.8, "obsid", d=2.2)
    R.bone("throat", "neck", (0, ny + 1.0, z0 - 4.6))
    R.cube("throat", (-2.6, ny - 2.0, z0 - 6.1), (5.2, 6.4, 1.6), "pale")
    for k in range(3): R.cube("throat", (-2.9, ny - 1.4 + k * 2.0, z0 - 6.4), (5.8, 0.6, 0.6), "paleD")
    hy, hz, HS = ny + 5.8, z0 - 4.8, 1.25
    H = lambda x, y, z: (x * HS, hy + y * HS, hz + z * HS)                                                         # the head is drawn small and scaled up
    def hc(bone, o, sz, kind, s=-1, rot=None, piv=None):
        o = (o[0], o[1], o[2]) if s < 0 else (-(o[0] + sz[0]), o[1], o[2])
        R.cube(bone, H(*o), tuple(v * HS for v in sz), kind, rot=(rot if s < 0 else mr(rot)) if rot else None, pivot=H(-s * piv[0], piv[1], piv[2]) if piv else None)
    R.bone("head", "neck", (0, hy, hz), (11, 0, 0))
    hc("head", (-3.25, -1.0, -6.0), (6.5, 5.0, 7.0), "scale")                                                      # the skull
    hc("head", (-2.5, -0.6, -10.0), (5.0, 3.7, 4.4), "scale"); hc("head", (-2.0, -0.4, -13.6), (4.0, 3.0, 4.0), "scale")
    hc("head", (-1.5, -0.2, -17.0), (3.0, 2.3, 3.6), "ridge")                                                      # the snout, in three steps
    hc("head", (-0.5, 2.5, -16.4), (1.0, 0.7, 10.0), "ridge")                                                      # a keel down the nose
    hc("head", (-2.6, 3.6, -5.0), (5.2, 1.0, 6.6), "ridge")                                                        # the crown of the skull
    for s, side in ((-1, "right"), (1, "left")):
        P = lambda x, y, z: H(s * -x, y, z)
        hc("head", (-4.2, 0.2, -6.4), (1.7, 3.3, 4.8), "scale", s)                                                 # the orbit
        hc("head", (-4.36, 1.55, -6.56), (1.8, 1.0, 1.2), "eye", s)
        hc("head", (-4.7, 3.0, -7.0), (3.7, 1.3, 4.2), "ridge", s, (0, 0, -12), (-1.2, 3.3, -6))                     # the brow, hanging over it
        hc("head", (-1.7, 1.6, -17.2), (0.7, 0.5, 0.5), "maw", s)                                                  # nostril
        for k in range(4): hc("head", (-2.2 + 0.14 * k, -1.5, -9.4 - k * 1.5), (0.6, 1.0, 0.7), "bone", s)           # teeth
        chain("head", [P(-1.3, -0.1, -16.2), P(-1.45, -1.9, -16.5), P(-1.45, -3.4, -15.9), P(-1.3, -4.4, -14.9)], 1.2, 0.5, "bone")           # the long fangs
        for k in range(2): chain("head", [P(-3.6, 1.0 + 1.6 * k, -0.2), P(-5.4, 0.8 + 2.1 * k, 2.4), P(-5.9, 1.4 + 2.6 * k, 4.6)], 1.3, 0.6, "horn")   # spines behind the jaw's hinge
        g = R.bone(f"{side}Horn", "head", P(-2.9, 3.0, -1.8))                                                     # the great horns: out and back, then up and forward
        chain(g, bez([P(-2.9, 3.0, -1.8), P(-10.5, 2.6, 2.6), P(-12.6, 7.4, 4.4), P(-9.8, 11.4, -0.6)], 7), 3.8, 0.8, "horn", ext=0.5)
        g = R.bone(f"{side}Horn2", "head", P(-3.4, 0.6, -2.2))                                                    # a lesser pair, hooking down past the jaw
        chain(g, bez([P(-3.4, 0.4, -2.2), P(-9.0, 1.2, 0.5), P(-11.0, -2.4, -4.0), P(-9.0, -3.8, -9.4)], 4), 2.5, 0.7, "horn", ext=0.4)
    for k in range(5): R.spar("head", H(0, 3.5, -8.6 + k * 2.3), (-34 - k * 7, 0, 0), 2.4 + k * 0.4, 0.8, "obsid", d=2.2)   # the crest
    jy, jz = -0.8, -2.6
    R.bone("jaw", "head", H(0, jy, jz), (-12, 0, 0))
    hc("jaw", (-2.9, jy - 2.0, jz - 4.4), (5.8, 2.4, 5.0), "ridge"); hc("jaw", (-2.3, jy - 1.7, jz - 8.2), (4.6, 1.7, 4.2), "ridge")
    hc("jaw", (-1.8, jy - 1.5, jz - 11.4), (3.6, 1.4, 3.6), "ridge"); hc("jaw", (-1.3, jy - 1.3, jz - 13.8), (2.6, 1.2, 2.8), "ridge")
    hc("jaw", (-1.6, jy - 0.3, jz - 12.6), (3.2, 0.5, 11.0), "maw")
    for s in (-1, 1):
        P = lambda x, y, z: H(s * -x, jy + y, jz + z)
        for k in range(3): hc("jaw", (-2.0, jy - 0.2, jz - 6.0 - k * 1.7), (0.6, 0.9, 0.6), "bone", s)
        chain("jaw", [P(-0.95, -0.4, -13.3), P(-1.05, 1.2, -13.7), P(-1.0, 2.5, -13.2)], 0.9, 0.45, "bone")             # lower hooks
        chain("jaw", [P(-2.7, -1.2, -2.6), P(-3.5, -3.0, -3.8), P(-3.4, -4.1, -5.4), P(-3.0, -4.4, -6.8)], 1.5, 0.6, "bone")   # the mandible's hooks
    R.bone("tongue", "jaw", H(0, jy - 0.1, jz - 9.0))
    hc("tongue", (-0.6, jy - 0.1, jz - 15.6), (1.2, 0.4, 6.6), "tongue")
    R.bone("tongue2", "tongue", H(0, jy + 0.1, jz - 15.4))
    hc("tongue2", (-0.5, jy - 0.1, jz - 17.6), (1.0, 0.4, 2.4), "tongue")
    for s in (-1, 1): hc("tongue2", (-0.55, jy - 0.1, jz - 20.4), (0.5, 0.4, 3.0), "tongue", s, (0, 16, 0), (-0.3, jy, jz - 17.4))

    # ---- four arms: the upper pair heavy, the lower pair thin and long
    for s, side in ((-1, "right"), (1, "left")):
        M = (lambda o, sz: o) if s < 0 else mx
        rr = (lambda r: r) if s < 0 else mr
        X = lambda p: (s * -p[0], p[1], p[2])
        c = lambda bone, o, sz, kind, **k: R.cube(bone, M(o, sz), sz, kind, **k)
        sy = cy + 12.0; L1, L2 = 15.0, 15.0
        rel = lambda a, b: rr(_euler(_rot(*a).T @ _rot(*b)))                                                        # a joint's rest turn, from the leans of the two parts it joins
        A1, A2, A3 = (2, 0, 38), (-28, 0, -12), (-40, 0, -2)
        u = R.bone(f"{side}Arm", "chest", X((-15, sy, z0)), rr(A1))
        c(u, (-18, sy - L1, z0 - 3), (6, L1, 6), "skin")
        c(u, (-19.6, sy - 4.6, z0 - 4.5), (9, 8, 9), "scale"); c(u, (-18.8, sy + 3.0, z0 - 3.5), (7.2, 1.4, 7), "ridge")       # the cap of the shoulder
        c(u, (-18.3, sy - 11.6, z0 - 4.5), (6.2, 7.2, 2.6), "skinL"); c(u, (-18.5, sy - 13.4, z0 + 1.9), (6.6, 7.6, 2.6), "skinD")   # biceps before, triceps behind and lower
        c(u, (-18.8, sy - L1 + 1.5, z0 - 2.0), (1.0, L1 - 6, 4), "scale")
        for k in range(2): bar(u, X((-18.6 + 2 * k, sy + 3.6, z0 + 1.6 - 3 * k)), X((-21.6 + 2.4 * k, sy + 6.4 - k, z0 + 2.6 - 4 * k)), 1.3, "horn")
        ey = sy - L1
        f = R.bone(f"{side}ForeArm", u, X((-15, ey, z0)), rel(A1, A2))
        c(f, (-18.1, ey - 3.0, z0 - 3.1), (6.2, 6.0, 6.2), "skinD")                                                 # the elbow, round the joint
        c(f, (-18.25, ey - 8.0, z0 - 3.25), (6.5, 7.6, 6.5), "skin"); c(f, (-17.6, ey - L2, z0 - 2.6), (5.2, 7.6, 5.2), "skin")
        for k in range(3): c(f, (-18.9 + 0.3 * k, ey - 6.2 - k * 3.2, z0 - 2.5 + 0.3 * k), (0.9, 3.6, 5.0 - 0.6 * k), "scale")   # scales down its back
        c(f, (-12.5, ey - L2 + 0.6, z0 - 2.0), (1.2, L2 - 3.4, 4.0), "pale")                                         # the soft inside
        chain(f, [X((-15, ey - 0.5, z0 + 2.6)), X((-15, ey + 1.6, z0 + 5.2)), X((-15, ey + 4.6, z0 + 6.4))], 1.7, 0.7, "horn")   # elbow spur
        wy = ey - L2
        hd = R.bone(f"{side}HandArm", f, X((-15, wy, z0)), rel(A2, A3))
        c(hd, (-17.0, wy - 4.8, z0 - 3.5), (3.4, 5.6, 7.0), "skin"); c(hd, (-13.9, wy - 4.4, z0 - 3.0), (0.6, 4.6, 6.0), "pale")
        fg = R.bone(f"{side}Fingers", hd, X((-15.3, wy - 4.6, z0)), rr((0, 0, -14)))
        for k in range(4):
            zc = z0 - 2.85 + k * 1.9; zs = (k - 1.5) * 1.1
            c(fg, (-16.6, wy - 7.8, zc - 0.7), (1.7, 3.6, 1.4), "skin")
            chain(fg, [X((-15.7, wy - 7.2, zc)), X((-15.2, wy - 12.0, zc + zs * 0.6)), X((-12.9, wy - 15.9, zc + zs))], 1.4, 0.6, "horn")
        th = R.bone(f"{side}Thumb", hd, X((-14.4, wy - 1.6, z0 - 3.4)), rr((0, 0, -10)))
        bar(th, X((-14.6, wy - 1.4, z0 - 3.2)), X((-13.6, wy - 3.6, z0 - 5.4)), 1.6, "skin")
        chain(th, [X((-13.6, wy - 3.4, z0 - 5.3)), X((-12.6, wy - 6.2, z0 - 6.2)), X((-11.0, wy - 8.4, z0 - 5.6))], 1.3, 0.5, "horn")
        # the lower pair
        sy, sz = cy + 0.6, z0 - 5.6; L1, L2 = 16.0, 17.0
        X = lambda p: (s * (1.0 - p[0]), p[1], p[2]); c = lambda bone, o, sz, kind, **k: R.cube(bone, M((o[0] - 1.0, o[1], o[2]), sz), sz, kind, **k)   # (set one unit further out than drawn)
        A1, A2, A3 = (-25, 0, 34), (-14, 0, -26), (-24, 0, -50)
        u = R.bone(f"{side}Arm2", "chest", X((-8, sy, sz)), rr(A1))
        c(u, (-9.4, sy - L1, sz - 1.4), (2.8, L1 + 0.6, 2.8), "skin"); c(u, (-9.8, sy - 1.9, sz - 1.7), (3.8, 3.8, 3.6), "skinD")
        c(u, (-9.8, sy - 8.5, sz - 1.8), (3.4, 5.5, 3.4), "skinL")
        ey = sy - L1
        f = R.bone(f"{side}ForeArm2", u, X((-8, ey, sz)), rel(A1, A2))
        c(f, (-9.4, ey - 1.4, sz - 1.4), (2.8, 2.8, 2.8), "skinD")
        c(f, (-9.2, ey - L2, sz - 1.2), (2.4, L2 + 0.4, 2.4), "skin"); c(f, (-7.0, ey - L2 + 0.6, sz - 0.8), (0.5, L2 - 3, 1.6), "pale")
        c(f, (-9.5, ey - L2 - 0.2, sz - 1.5), (3.0, 2.2, 3.0), "scale")
        chain(f, [X((-8, ey - 0.2, sz + 1.2)), X((-8, ey + 1.4, sz + 3.0)), X((-8, ey + 3.4, sz + 3.6))], 1.1, 0.5, "horn")
        wy = ey - L2
        hd = R.bone(f"{side}HandArm2", f, X((-8, wy, sz)), rel(A2, A3))
        c(hd, (-9.1, wy - 3.2, sz - 2.1), (2.2, 3.6, 4.2), "skin")
        fg = R.bone(f"{side}Fingers2", hd, X((-8.2, wy - 3.0, sz)), rr((0, 0, -12)))
        for k in range(3):
            zc = sz - 1.5 + k * 1.5; zs = (k - 1) * 1.4
            c(fg, (-8.9, wy - 5.6, zc - 0.5), (1.1, 2.8, 1.0), "pale")
            chain(fg, [X((-8.4, wy - 5.2, zc)), X((-8.0, wy - 9.6, zc + zs * 0.6)), X((-6.2, wy - 12.8, zc + zs))], 1.0, 0.45, "horn")
        th = R.bone(f"{side}Thumb2", hd, X((-7.4, wy - 1.0, sz - 2.0)), rr((0, 0, -10)))
        chain(th, [X((-7.4, wy - 0.8, sz - 2.0)), X((-6.4, wy - 3.6, sz - 3.8)), X((-4.4, wy - 6.8, sz - 3.6))], 1.1, 0.45, "horn")

    # ---- the four scythe-limbs fanned from its back: three joints, then the crescent
    SC = ((4.0, cy + 11.0, 31, 0.46, 11.2, 11.0, 20, 22), (7.0, cy + 7.6, 75, 0.30, 13.0, 11.0, 4, 28))
    for i in range(4):
        bx, by, ang, back, La, Lb, brz, crz = SC[i // 2]; s = -1 if i % 2 == 0 else 1
        rr = (lambda r: r) if s < 0 else mr
        a, bq, cq = f"scythe{i}", f"scythe{i}b", f"scythe{i}c"; bz = z0 + 5.4
        P = lambda p, q, dz=0.0: (s * (bx + p), by + q, bz + dz)                                                    # p: toward the limb's outer side, q: along it
        A = math.radians(ang)
        R.cube("chest", (s * bx - 2.3, by - 2.0, bz - 2.0), (4.6, 3.6, 4.2), "skinD")                               # the socket stays when the limb is gone
        R.bone(a, "chest", P(0, 0), rr(_frame((-math.sin(A), math.cos(A), back), (-1, 0, 0.5))))
        bar(a, P(0, -0.6), P(0, La * 0.5), 3.6, "skin", ext=0.3); bar(a, P(0, La * 0.5), P(0, La + 0.6), 2.9, "skin", ext=0.3)
        R.cube(a, (s * bx - 2.0, by - 1.4, bz - 2.0), (4.0, 3.2, 4.0), "rattle")
        bar(a, P(-1.2, La * 0.3), P(-3.6, La * 0.3 + 2.2), 1.0, "horn"); bar(a, P(0, La * 0.62, 1.0), P(0, La * 0.62 + 1.8, 3.2), 1.0, "horn")
        R.bone(bq, a, P(0, La), (0, 0, s * brz))
        bar(bq, P(0, La - 0.6), P(0, La + Lb * 0.5), 2.8, "skin", ext=0.3); bar(bq, P(0, La + Lb * 0.5), P(0, La + Lb + 0.4), 2.1, "skin", ext=0.3)
        R.cube(bq, (s * bx - 1.7, by + La - 1.5, bz - 1.7), (3.4, 3.0, 3.4), "rattle")
        bar(bq, P(-0.9, La + Lb * 0.35), P(-3.0, La + Lb * 0.35 + 2.0), 0.9, "horn"); bar(bq, P(0, La + Lb * 0.66, 0.8), P(0, La + Lb * 0.66 + 1.6, 2.8), 0.9, "horn")
        ty = La + Lb
        R.bone(cq, bq, P(0, ty), (0, 0, s * crz))
        R.cube(cq, (s * bx - 1.4, by + ty - 1.3, bz - 1.4), (2.8, 2.6, 2.8), "rattle")
        n, sl, bend = 9, 3.7, math.radians(13)
        sp = [np.array((-1.5, ty - 0.4))]
        for k in range(n): sp.append(sp[-1] + sl * np.array((math.sin(k * bend), math.cos(k * bend))))
        for k in range(n):                                                                                       # the crescent: a broad heel narrowing to a point, its inner edge bevelled
            nrm = np.array((math.cos(k * bend), -math.sin(k * bend))); wd = 5.5 - 4.5 * k / (n - 1)
            p0, p1 = sp[k] + nrm * wd / 2, sp[k + 1] + nrm * wd / 2
            bar(cq, P(*p0), P(*p1), wd, "obsid", d=0.9, ext=0.45, grad=(k / n, (k + 1) / n), turn=s > 0)
            e0, e1 = sp[k] + nrm * (wd + 0.05), sp[k + 1] + nrm * (wd + 0.05)
            if k < n - 2: bar(cq, P(*e0), P(*e1), max(0.7, 0.34 * wd), "edge", d=0.5, ext=0.4, grad=(k / n, (k + 1) / n), turn=s > 0)
            if k in (2, 4, 6): bar(cq, P(*(sp[k] + nrm * 0.4)), P(*(sp[k] - nrm * (2.6 - 0.25 * k) - (sp[k + 1] - sp[k]) * 0.45)), 1.1, "obsid", d=0.7)
        chain(cq, [P(-1.2, ty + 1.2), P(-3.6, ty + 2.4), P(-5.6, ty + 1.6), P(-6.6, ty - 0.6)], 1.9, 0.6, "obsid", d0=0.8, d1=0.5)   # the hook at its heel
    return R


def serpent_idle():
    t = "query.life_time"
    b = lambda *r: {"rotation": list(r)}
    out = {"waist": b(f"math.sin({t} * 60) * 1.6", f"math.sin({t} * 34) * 3", 0), "chest": b(f"math.sin({t} * 60 - 30) * 2.2", f"math.sin({t} * 34 - 30) * 3", 0),
           "neck": b(f"math.sin({t} * 60 - 60) * 2", "query.target_y_rotation * 0.4", 0),
           "head": b("query.target_x_rotation * 0.5", "query.target_y_rotation * 0.4", f"math.sin({t} * 45) * 2"), "jaw": b(f"-3 - math.sin({t} * 60) * 3", 0, 0),
           "tongue": b(f"math.sin({t} * 900) * 5 * math.clamp(math.sin({t} * 110) * 4 - 3, 0, 1)", f"math.sin({t} * 1300) * 7 * math.clamp(math.sin({t} * 110) * 4 - 3, 0, 1)", 0),
           "tongue2": b(f"math.sin({t} * 1100) * 12 * math.clamp(math.sin({t} * 110) * 4 - 3, 0, 1)", 0, 0)}
    out["tongue"]["scale"] = [1, 1, f"0.35 + 0.65 * math.clamp(math.sin({t} * 110) * 4 - 3, 0, 1)"]            # mostly drawn in; flicked out now and then
    out["chest"]["scale"] = [f"1 + math.sin({t} * 60) * 0.012", 1, f"1 + math.sin({t} * 60) * 0.02"]              # breath
    out["throat"] = {"scale": [f"1 + math.sin({t} * 60 - 40) * 0.05", 1, f"1 + math.sin({t} * 60 - 40) * 0.18"]}
    for i in range(COLUMN_N): out[f"spine{i}"] = b(f"math.sin({t} * 40 - {i * 34}) * 1.6", 0, f"math.sin({t} * 34 - {i * 40}) * 2.2")
    for i in range(COIL_N): out[f"coil{i}"] = b(0, f"math.sin({t} * 46 - {i * 42}) * {0.5 + i * 0.05:.2f} + math.max(query.modified_move_speed, query.property('bw:gait')) * math.sin({t} * 300 - {i * 55}) * 3", 0)
    out["tailTip"] = b(f"math.sin({t} * 50) * 3", f"math.sin({t} * 46) * 4", 0)
    for i in range(TAIL_N - 1): out[f"tail{i}"] = b(f"math.sin({t} * 50 - {i * 40 + 40}) * {3 + i}", f"math.sin({t} * 46 - {i * 50 + 50}) * {5 + 2 * i}", 0)
    for side, s in (("right", 1), ("left", -1)):
        out[f"{side}Hood"] = b(0, f"{s} * (2 + math.sin({t} * 60 - 20) * 3)", f"{s} * math.sin({t} * 60 - 20) * -2")
        out[f"{side}Horn"] = b(0, 0, 0)
        out[f"{side}Arm"] = b(f"math.sin({t} * 60) * 2", 0, f"{s} * math.sin({t} * 60) * 2.5"); out[f"{side}ForeArm"] = b(f"math.sin({t} * 60 - 50) * 4", 0, 0)
        out[f"{side}HandArm"] = b(f"math.sin({t} * 90) * 5", 0, 0)
        out[f"{side}Fingers"] = b(0, 0, f"{s} * (4 + math.sin({t} * 90 - 60) * 9)"); out[f"{side}Thumb"] = b(0, 0, f"{s} * (3 + math.sin({t} * 90 - 100) * 7)")
        out[f"{side}Arm2"] = b(f"math.sin({t} * 75 + 40) * 4", 0, f"{s} * math.sin({t} * 50) * 4"); out[f"{side}ForeArm2"] = b(f"math.sin({t} * 75) * 6", 0, 0)
        out[f"{side}HandArm2"] = b(f"math.sin({t} * 120) * 8", 0, 0)
        out[f"{side}Fingers2"] = b(0, 0, f"{s} * (5 + math.sin({t} * 120 - 60) * 12)"); out[f"{side}Thumb2"] = b(0, 0, f"{s} * (4 + math.sin({t} * 120 - 100) * 9)")
    for i in range(4):
        s = -1 if i % 2 == 0 else 1; ph = i * 80
        out[f"scythe{i}"] = b(f"math.sin({t} * 38 + {ph}) * 2.5", 0, f"{s} * math.sin({t} * 38 + {ph}) * 4")
        out[f"scythe{i}b"] = b(0, 0, f"{s} * math.sin({t} * 38 + {ph} - 50) * 6"); out[f"scythe{i}c"] = b(0, 0, f"{s} * math.sin({t} * 38 + {ph} - 100) * 8")
    return {"loop": True, "bones": out}


# ---------------------------------------------------------------------------------------------------------------------
ORTHO = [(0, 0, -1), (1, 0, 0), (0, 0, 1)]            # front, side, back


def preview(R, path, views, size=(900, 900), scale=7.0, ground=0.86, pose=None, man=True, gain=1.0, tex=None):
    """Views side by side. tex=True draws the model with the texture its build() painted (the atlas sampled texel by texel); otherwise flat colours."""
    W, H = size
    img = Image.new("RGB", (W * len(views), H), (30, 30, 36)); d = ImageDraw.Draw(img)
    for i, cam in enumerate(views):
        ox, oy = i * W + W / 2, H * ground
        if tex:
            img.paste(Image.fromarray(R.render(pose or {}, cam, scale, W, H, W / 2, oy, atlas=R.atlas if tex is True else tex, gain=gain, bg=(44, 46, 54))), (i * W, 0))
        d.line([(i * W, oy), ((i + 1) * W, oy)], fill=(70, 72, 80))
        if not tex: R.draw(d, pose or {}, ox, oy, cam, scale, gain=gain)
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
    # the same with the painted textures, and front / side / back sheets (the king's atlas is dark: his pictures are brightened to be read)
    preview(K, os.path.join(out, "king_tex_view.png"), V, scale=11.0, gain=1.7, tex=True)
    preview(S, os.path.join(out, "serpent_tex_view.png"), V, scale=7.4, gain=1.15, tex=True)
    preview(K, os.path.join(out, "king_ortho.png"), ORTHO, scale=11.0, gain=1.7, tex=True)
    preview(S, os.path.join(out, "serpent_ortho.png"), ORTHO, scale=7.4, gain=1.15, tex=True)
