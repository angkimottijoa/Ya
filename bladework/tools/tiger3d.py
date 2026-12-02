"""The white tiger: a Minecraft-style model of small cuboids, after the pack author's own picture of it
(a white tiger crouched low to spring, snarling, forepaws reaching, tail curled up; blue eyes, dark stripes).
Built with the same machinery as the water dragon (tools/dragon3d.py): cuboids in frames, a pixel-art texture of
swatches at five brightnesses, shading baked in. Blockbench opens the geometry as it is.

    python3 tools/tiger3d.py out.png      # a preview from four sides
"""
import json, math, os
import numpy as np
from PIL import Image
import dragon3d as D
from dragon3d import box, chain, rod, bone, frame_of, pitch, yaw, roll, I3, sides2, X, BONES

WHITE, FUR, SHADE, LAV, DARK, INKY = (255, 255, 255), (244, 240, 251), (207, 198, 230), (185, 173, 216), (43, 37, 64), (30, 24, 48)
MATS = {"fur": (LAV, SHADE, FUR, WHITE, WHITE), "shade": (LAV, LAV, SHADE, FUR, FUR), "white": (SHADE, FUR, WHITE, WHITE, WHITE), "dark": (INKY, INKY, DARK, (70, 62, 100), (70, 62, 100)),
        "nose": ((110, 56, 58), (140, 76, 74), (168, 96, 92), (196, 124, 116), (196, 124, 116)), "mouth": ((70, 22, 32), (96, 34, 44), (122, 47, 58), (150, 66, 72), (150, 66, 72)),
        "tongue": ((150, 70, 74), (180, 90, 92), (201, 106, 106), (226, 140, 138), (226, 140, 138)), "tooth": ((200, 186, 150), (226, 212, 176), (243, 230, 196), (255, 248, 226), WHITE),
        "eye": ((30, 130, 215), (48, 160, 235), (63, 180, 240), (143, 220, 255), WHITE), "ear": ((100, 94, 130), (122, 116, 150), (141, 134, 168), SHADE, SHADE)}
PALE, LIT = ("fur", "shade", "white", "tooth"), ("eye",)

def swatch(mat, rnd):
    """Clean fur: the base colour with a few soft patches a shade lighter or darker - no speckle (the stripes are cuboids of their own)."""
    c = [np.array(v) for v in MATS[mat]]; S = D.SW; img = np.zeros((S, S, 3), np.uint8); img[:] = c[2]
    for _ in range(5):
        x, y, w, h = int(rnd.integers(0, S - 6)), int(rnd.integers(0, S - 3)), int(rnd.integers(3, 7)), int(rnd.integers(1, 3)); img[y:y + h, x:x + w] = (c[2] * 0.6 + c[1 if rnd.random() < 0.5 else 3] * 0.4).astype(np.uint8)
    return img

class _as_tiger:
    """Lends the dragon module this model's materials for the length of a build."""
    def __enter__(s):
        s.keep = (D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch); D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch = MATS, list(MATS), PALE, LIT, swatch
    def __exit__(s, *a): D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch = s.keep

def grow(root, k):
    """Makes a bone and everything that hangs from it k times as large, about that bone's pivot."""
    c = BONES[root]["pivot"].copy(); kids = {root}
    for _ in range(6): kids |= {n for n, b in BONES.items() if b["parent"] in kids}
    for n in kids:
        b = BONES[n]; b["pivot"] = c + (b["pivot"] - c) * k
        for q in b["cubes"]: q["c"] = c + (q["c"] - c) * k; q["s"] = q["s"] * k
def limb(b, a, z, w, t, mat, sg, wide=(1, 0, 0), extra=1.5):
    """A cuboid from a to z (the piece of a leg between two joints)."""
    a, z = np.asarray(a, float), np.asarray(z, float); box(b, (a + z) / 2, (w, t, np.linalg.norm(z - a) + extra), frame_of(z - a, wide), mat, sg)

def band(B, z, yc, w, h, slant=24, k=1.0, reach=1.0, fork=False):
    """One stripe: a bar over the back and, down each flank, a wedge that slants back as it falls and thins to a point
    (the bar meets the wedges at the edge of the back). `fork`: a short second prong splits off it."""
    sn, cs = math.sin(math.radians(slant)), math.cos(math.radians(slant)); up = h * 0.26 * reach
    box(B, (0, yc + h / 2 + 0.2, z - up * sn * 0.9), (w * 0.86, 0.7, 2.2 * k), I3, "dark")
    for sg in (1, -1):
        y1 = yc + h / 2 - up * cs
        box(B, (w / 2 + 0.2, y1, z), (0.7, up * 2, 2.2 * k), pitch(slant), "dark", sg)
        box(B, (w / 2 + 0.2, y1 - up * 1.5 * cs, z + up * 1.5 * sn), (0.7, up * 1.1, 1.3 * k), pitch(slant + 6), "dark", sg)
        box(B, (w / 2 + 0.2, y1 - up * 2.3 * cs, z + up * 2.3 * sn), (0.7, up * 0.6, 0.6 * k), pitch(slant + 12), "dark", sg)
        if fork: box(B, (w / 2 + 0.2, y1 - up * 0.3, z + 1.8 * k), (0.7, up * 1.1, 1.0 * k), pitch(slant - 22), "dark", sg)

def paw(p, c, w, sg, toes=4):
    """A broad flat paw at c: a slab, rounded toes, and a dark claw on each."""
    box(p, c, (w, 3.4, w * 0.8), I3, "white", sg)
    for i in range(toes):
        dx = (i - (toes - 1) / 2) * w / toes; fwd = 0.6 if i in (1, 2) else 0
        box(p, c + [dx, -0.3, -w * 0.4 - 1.0 - fwd], (w / toes - 0.4, 2.8, 2.8), I3, "white", sg); box(p, c + [dx, 0.5, -w * 0.4 - 0.6 - fwd], (w / toes - 1.0, 2.2, 2.2), I3, "white", sg)
        box(p, c + [dx, -0.9, -w * 0.4 - 3.0 - fwd], (0.9, 1.4, 1.8 + 0.5 * (i % 2)), pitch(-25), "dark", sg)

def assemble():
    BONES.clear(); rnd = np.random.default_rng(4)
    bone("tiger", None, (0, 0, 0)); B = bone("body", "tiger", (0, 14, 4))
    # the trunk, crouched to spring: deep and broad in front, the shoulders a tall hump - the highest point by far; the back falls away to the haunches
    SEC = ((-6, 19.0, 18, 22, 13), (4.5, 15.5, 14.5, 15, 10), (13.5, 14.0, 15.5, 15, 11))      # (z, y, width, height, length)
    for z, y, w, h, ln in SEC: box(B, (0, y, z), (w, h, ln), I3, "fur"); box(B, (0, y - h * 0.38, z), (w + 0.5, h * 0.26, ln - 0.4), I3, "shade")
    box(B, (0, 26.2, 0.5), (13, 5, 9), pitch(-34), "fur"); box(B, (0, 27.5, -12), (13, 5, 6), pitch(28), "fur")                    # the slopes of the hump, behind and before
    z = -11.0
    while z < 18.5:                                                                       # stripes: a dozen and more, no two alike
        zz, y, w, h, ln = min(SEC, key=lambda q: abs(q[0] - z))
        band(B, z, y, w, h, float(rnd.uniform(14, 34)), float(rnd.uniform(0.6, 1.35)), float(rnd.uniform(0.75, 1.15)), rnd.random() < 0.3); z += float(rnd.uniform(1.9, 3.1))
    # neck and head: the head hangs low, in front of and below the shoulders
    N = bone("neck", B, (0, 15, -12)); box(N, (0, 14.5, -15.5), (14, 15, 9), pitch(-24), "fur")
    for zq in (-13.5, -17): box(N, (0, 22.4 + (zq + 13.5) * 0.45, zq), (11, 0.7, 1.5), pitch(-24), "dark")
    H = bone("head", N, (0, 11, -20))
    box(H, (0, 10.5, -24.5), (17, 14, 12.5), I3, "fur"); box(H, (0, 5.2, -24.5), (17.4, 3.6, 12.2), I3, "shade")                      # the skull, broad
    box(H, (0, 7.6, -33.5), (9.8, 5, 6.4), I3, "white"); box(H, (0, 11.0, -32.6), (5, 2.4, 5.4), pitch(-14), "fur")                    # muzzle; the bridge of the nose, wrinkled in a snarl
    for zq in (-31.6, -33.4): box(H, (0, 12.5 + (zq + 31.6) * 0.25, zq), (3.6, 0.5, 0.6), pitch(-14), "shade")
    box(H, (0, 9.9, -36.8), (2.8, 1.5, 0.8), I3, "nose"); box(H, (0, 8.9, -36.8), (1.4, 0.8, 0.8), I3, "nose"); box(H, (0, 8.2, -36.75), (0.5, 0.7, 0.6), I3, "dark")
    box(H, (0, 5.0, -33.2), (8, 0.9, 5.6), I3, "mouth")
    box(H, (0, 15.2, -30.8), (0.7, 4.2, 0.5), I3, "dark"); box(H, (0, 17.6, -26), (0.7, 0.6, 9), I3, "dark")                           # the mark on the forehead: a line down the middle,
    def face(sg, n):
        for k in range(4):                                                               # with chevrons fanning out and down from it, carried back over the crown,
            box(H, (1.7 + k * 1.5, 15.6 - k * 0.5, -30.8), (0.6, 3.0 - k * 0.3, 0.5), roll(-(22 + k * 13)), "dark", sg)
            if k < 3: box(H, (2.6, 17.6, -29 + k * 2.8), (3.6, 0.6, 0.5), yaw(-38), "dark", sg)
        box(H, (4.2, 11.7, -30.9), (2.5, 1.2, 0.6), roll(22), "eye", sg); box(H, (3.7, 11.5, -31.1), (0.7, 1.2, 0.5), roll(22), "dark", sg)       # a narrow eye slanting down to the nose,
        box(H, (4.3, 12.6, -30.9), (3.6, 0.6, 0.8), roll(22), "dark", sg); box(H, (4.3, 10.8, -30.9), (3.0, 0.4, 0.7), roll(22), "dark", sg)      # under a dark brow stripe
        box(H, (4.6, 13.6, -31.1), (4.6, 1.0, 1.4), roll(22), "shade", sg)
        for k in range(4): box(H, (7.4 + k * 0.4, 11.4 - k * 1.6, -30.8), (4.2, 0.55, 0.5), roll(-(6 + k * 13)), "dark", sg)                      # stripes from the eye's corner out across the cheek
        box(H, (2.8, 7.0, -36.75), (4.0, 3.0, 0.9), I3, "white", sg); box(H, (2.8, 5.4, -36.7), (4.2, 0.5, 0.9), roll(8), "dark", sg)            # whisker pad and the line of the lip
        for k in range(2): box(H, (2.0 + k * 1.4, 7.4 - k * 0.8, -37.25), (0.35, 0.35, 0.3), I3, "dark", sg)
        box(H, (3.7, 4.1, -36.0), (1.3, 2.4, 1.3), pitch(5), "tooth", sg); box(H, (1.0, 4.6, -36.4), (0.8, 1.0, 0.7), I3, "tooth", sg)           # a short fang at the muzzle's edge, an incisor
        # the ruff: jagged tufts of cheek fur fanning sideways and down, longest at the jaw, each with its dark dashes and a lavender underside
        for k, (y, ln, ang) in enumerate(((13.5, 5.5, 4), (10.2, 7, 22), (6.6, 8.5, 40), (3.2, 6.5, 62))):
            a = math.radians(ang); c = np.array([8 + math.cos(a) * ln / 2, y - math.sin(a) * ln / 2, -23.0 + k * 0.6])
            box(H, c, (ln, 3.4, 7 - k * 0.6), roll(-ang), "fur", sg); box(H, c + [-math.sin(a) * 1.5, -math.cos(a) * 1.5, 0], (ln * 0.9, 0.8, 6 - k * 0.6), roll(-ang), "shade", sg)
            for q in (0.35, 0.7): box(H, c + [math.cos(a) * ln * (q - 0.5), -math.sin(a) * ln * (q - 0.5), -3.6 + k * 0.3], (0.6, 2.4 - q, 0.5), roll(-ang + 20), "dark", sg)
        e = bone(f"ear{n}", H, X(sg, (6.6, 17, -22)))                                    # rounded ears at the corners of the head, spread wide, tipped out
        box(e, (7, 19.0, -21.8), (5, 3.8, 2.2), roll(-20) @ pitch(14), "fur", sg); box(e, (7, 18.8, -22.9), (3.2, 2.2, 0.5), roll(-20) @ pitch(14), "ear", sg)
    sides2(face)
    J = bone("jaw", H, (0, 5.2, -27), (17, 0, 0))                                        # the jaw, dropped in a snarl, within the head's outline
    box(J, (0, 3.3, -31.6), (8.6, 2.4, 7.4), I3, "white"); box(J, (0, 4.4, -31.6), (7, 0.7, 6.6), I3, "mouth"); box(J, (0, 4.8, -32.2), (3.8, 0.7, 4.6), I3, "tongue")
    for sg in (1, -1): box(J, (3.2, 5.3, -34.6), (1.2, 1.9, 1.2), I3, "tooth", sg); box(J, (1.0, 4.9, -35.0), (0.8, 0.9, 0.7), I3, "tooth", sg)
    grow("head", 1.2)
    kids = {"head"}
    for _ in range(4): kids |= {n for n, b in BONES.items() if b["parent"] in kids}
    for n in kids:
        BONES[n]["pivot"] = BONES[n]["pivot"] + [0, 2.2, -1]
        for q in BONES[n]["cubes"]: q["c"] = q["c"] + [0, 2.2, -1]
    def legs(sg, n):
        # forelegs: thick, coming down out of the high shoulders, bent at the elbow, the forearm reaching forward to a huge flat paw; set wide, one ahead of the other
        S0 = np.array([9.6, 21, -7.0]); E = np.array([12.0, 10.0, -4.0]); Wr = np.array([14.5, 3.4, -25.0 if sg > 0 else -19.5])
        l = bone(f"legF{n}", B, X(sg, S0)); box(l, S0 + [0.4, 0, 0], (6, 12, 11), pitch(-14), "fur", sg); limb(l, S0, E, 8, 8.4, "fur", sg, extra=3)
        d = (E - S0) / np.linalg.norm(E - S0)
        for k in range(3): box(l, S0 + (E - S0) * (0.25 + k * 0.25) + [4.2, 0, 0], (0.6, 1.3, 6.5 - k * 0.6), frame_of(d, (1, 0, 0)) @ pitch(90 - 20), "dark", sg)
        s = bone(f"shinF{n}", l, X(sg, E)); limb(s, E, Wr, 7.6, 7.8, "fur", sg, extra=3.5); d = (Wr - E) / np.linalg.norm(Wr - E)
        for k in range(4): c = E + (Wr - E) * (0.22 + k * 0.19); box(s, c + [3.95, 0.4, 0], (0.6, 5.6 - k * 0.5, 1.2), frame_of(d, (1, 0, 0)) @ pitch(20), "dark", sg); box(s, c + [0.6, 4.05, 0], (5.4 - k * 0.5, 0.6, 1.2), frame_of(d, (1, 0, 0)), "dark", sg)
        p = bone(f"pawF{n}", s, X(sg, Wr)); paw(p, Wr + [0, -1.6, -4.5], 11.5, sg)
        # hind legs: a great rounded haunch standing higher than the loins, the shin folded under it, the paw planted forward
        Hp = np.array([8.4, 14, 14.0]); K = np.array([10.4, 7.0, 7.5]); A = np.array([10.8, 3.2, 9.5])
        l = bone(f"legH{n}", B, X(sg, Hp)); box(l, Hp + [0.2, 1.0, 0.5], (6.4, 15.5, 14), pitch(18), "fur", sg); box(l, Hp + [2.4, 0.5, 0.5], (4, 12, 10.5), pitch(18), "fur", sg)
        for k in range(5): box(l, Hp + [4.7, 5.2 - k * 2.3, -3.6 + k * 2.2], (0.6, 5.8 - k * 0.5, 1.6 - k * 0.15), pitch(28 + k * 11), "dark", sg)       # stripes that follow its roundness
        s = bone(f"shinH{n}", l, X(sg, K)); limb(s, Hp + [1.5, -5, -3], K, 5.8, 6.2, "fur", sg); limb(s, K, A, 5.2, 5.4, "fur", sg, extra=2.5)
        p = bone(f"pawH{n}", s, X(sg, A)); paw(p, A + [0.3, -1.5, -4.5], 9.5, sg)
    sides2(legs)
    # the tail: leaves the rump low, sweeps out behind and to one side, and curls up into a hook no higher than the shoulders; narrow rings, a dark tip
    path = [(0, 15, 18.5), (2.5, 12, 26), (6.5, 11.5, 32.5), (9.5, 15, 36.5), (10, 21, 36.5), (8, 24.5, 32.5)]; P = D.spline(path, 17); parent = B
    for k in range(4):
        a, zz = k * 4, k * 4 + 4; t = bone(f"tail{k}", parent, P[a]); rod(t, path, 16, (3.9, 3.5), (3.9, 3.5), (1, 0, 0), ("white", "dark") * 8, a=a, z=zz, overlap=0.3); parent = t
    return BONES

def animation():
    bones = {"head": {"rotation": ["math.sin(query.life_time * 90) * 2", "math.sin(query.life_time * 60) * 4", 0]}, "jaw": {"rotation": ["math.sin(query.life_time * 140) * 4", 0, 0]},
             "body": {"position": [0, "math.sin(query.life_time * 120) * 0.25", 0]}}
    for k in range(4): bones[f"tail{k}"] = {"rotation": [f"math.sin(query.life_time * 150 - {k * 50}) * 5", f"math.sin(query.life_time * 110 - {k * 60}) * 9", 0]}
    for n in "LR": bones[f"ear{n}"] = {"rotation": [0, 0, f"math.sin(query.life_time * 400) > 0.96 ? {'-' if n == 'R' else ''}12 : 0"]}
    return {"format_version": "1.8.0", "animations": {"animation.bw.white_tiger.idle": {"loop": True, "bones": bones}}}

def build():
    with _as_tiger():
        assemble(); tex = D.texture(); rest = D._rest(); bones = []; n = 0
        for name, b in BONES.items():
            d = {"name": name, "pivot": [round(float(v), 3) for v in b["pivot"]]}
            if b["parent"]: d["parent"] = b["parent"]
            if any(b["rot"]): d["rotation"] = list(b["rot"])
            cubes = []
            for q in b["cubes"]:
                n += 1; q["faces"] = D.faces(q, rest[name], n); r = D.euler(q["F"])
                e = {"origin": [round(float(v), 3) for v in q["c"] - q["s"] / 2], "size": [round(float(v), 3) for v in q["s"]], "uv": {nm: {"uv": [u, v], "uv_size": [fw, fh]} for nm, (u, v, fw, fh), _ in q["faces"]}}
                if any(abs(v) > 0.01 for v in r): e["pivot"] = [round(float(v), 3) for v in q["c"]]; e["rotation"] = r
                cubes.append(e)
            if cubes: d["cubes"] = cubes
            bones.append(d)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.bw.white_tiger", "texture_width": D.TEX_W, "texture_height": D.TEX_H,
           "visible_bounds_width": 6, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1, 0]}, "bones": bones}]}
    build.cubes = n
    return Image.fromarray(tex, "RGBA"), geo, animation()

def write(rp, blockbench=None):
    tex, geo, anim = build()
    for sub in ("models/entity", "textures/entity", "animations"): os.makedirs(os.path.join(rp, sub), exist_ok=True)
    tex.save(os.path.join(rp, "textures", "entity", "bw_white_tiger.png")); json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_white_tiger.geo.json"), "w"), separators=(",", ":"))
    json.dump(anim, open(os.path.join(rp, "animations", "bw_white_tiger.animation.json"), "w"), indent=1)
    if blockbench:
        os.makedirs(blockbench, exist_ok=True); tex.save(os.path.join(blockbench, "white_tiger.png"))
        json.dump(geo, open(os.path.join(blockbench, "white_tiger.geo.json"), "w"), indent=1); json.dump(anim, open(os.path.join(blockbench, "white_tiger.animation.json"), "w"), indent=1)
    return build.cubes

def preview(path):
    tex, _, _ = build(); V, UV, Q = D.posed({}); mid = np.array([0.0, 14.0, 0.0])
    a = D.render(V, UV, Q, tex, 142, 16, 13, (1000, 560), mid + [0, 0, -6]); b = D.render(V, UV, Q, tex, 90, 2, 11, (1000, 560), mid)
    c = D.render(V, UV, Q, tex, 172, 6, 20, (1000, 560), mid + [0, -1, -24]); d = D.render(V, UV, Q, tex, 90, 80, 11, (1000, 560), mid)
    out = Image.new("RGB", (2000, 1120), (10, 16, 36)); out.paste(a, (0, 0)); out.paste(b, (1000, 0)); out.paste(c, (0, 560)); out.paste(d, (1000, 560)); out.save(path)

if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "white_tiger_preview.png"); print(build.cubes, "cubes,", len(BONES), "bones")
