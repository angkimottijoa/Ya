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

def band(B, z, yc, w, h, slant=24, k=1.0):
    """One stripe: a bar over the back and, down each flank, a wedge that slants back as it falls and thins to a point."""
    sn, cs = math.sin(math.radians(slant)), math.cos(math.radians(slant))
    box(B, (0, yc + h / 2 + 0.2, z - 1.0), (w * 0.8, 0.7, 2.0 * k), I3, "dark")
    for sg in (1, -1):
        box(B, (w / 2 + 0.2, yc + h * 0.22, z), (0.7, h * 0.52, 2.0 * k), pitch(slant), "dark", sg)
        box(B, (w / 2 + 0.2, yc + h * 0.22 - h * 0.4 * cs, z + h * 0.4 * sn), (0.7, h * 0.3, 1.0 * k), pitch(slant), "dark", sg)

def paw(p, c, w, sg, toes=4):
    """A broad flat paw at c: a slab, toes, and a dark claw on each."""
    box(p, c, (w, 3.4, w * 0.8), I3, "white", sg)
    for i in range(toes):
        dx = (i - (toes - 1) / 2) * w / toes
        box(p, c + [dx, -0.3, -w * 0.4 - 1.0], (w / toes - 0.4, 2.8, 2.8), I3, "white", sg); box(p, c + [dx, -0.9, -w * 0.4 - 3.0], (0.9, 1.4, 2.2), pitch(-25), "dark", sg)

def assemble():
    BONES.clear()
    bone("tiger", None, (0, 0, 0)); B = bone("body", "tiger", (0, 12, 4))
    # the trunk, crouched to spring: the shoulders a tall hump, the highest point; the back falls away to lower haunches
    SEC = ((-7, 15.0, 15, 17, 14), (5, 13.0, 13, 13.5, 12), (16, 12.2, 14.5, 14, 12))          # (z, y, width, height, length)
    for z, y, w, h, ln in SEC:
        box(B, (0, y, z), (w, h, ln), I3, "fur"); box(B, (0, y - h * 0.36, z), (w + 0.5, h * 0.3, ln - 0.4), I3, "shade"); box(B, (0, y + h / 2 + 0.25, z), (0.9, 0.7, ln), I3, "dark")      # (lavender low down; the line of the spine)
    box(B, (0, 21.5, -2), (11, 4, 8), pitch(-22), "fur")                                 # the slope behind the hump
    for z in np.arange(-12.5, 22, 3.4):                                                   # ten stripes and more along the flank
        zz, y, w, h, ln = min(SEC, key=lambda q: abs(q[0] - z)); band(B, float(z), y, w, h, 24, 1.0 if int(z * 10) % 2 else 0.8)
    # neck and head: the head hangs low, in front of and below the shoulders
    N = bone("neck", B, (0, 13, -13)); box(N, (0, 12.5, -16.5), (12, 12.5, 9), pitch(-18), "fur")
    for z in (-14.5, -18): box(N, (0, 18.6 + (z + 14.5) * 0.3, z), (10, 0.7, 1.6), pitch(-18), "dark")
    H = bone("head", N, (0, 11, -20))
    box(H, (0, 10.5, -24.5), (17, 14, 12.5), I3, "fur"); box(H, (0, 5.2, -24.5), (17.4, 3.6, 12.2), I3, "shade")                      # the skull, broad
    box(H, (0, 7.6, -33.5), (9.4, 5, 6.4), I3, "white"); box(H, (0, 11.0, -32.6), (5, 2.4, 5.4), pitch(-14), "fur")                    # muzzle; the bridge of the nose, wrinkled in a snarl
    for z in (-31.6, -33.4): box(H, (0, 12.5 + (z + 31.6) * 0.25, z), (3.6, 0.5, 0.6), pitch(-14), "shade")
    box(H, (0, 9.9, -36.8), (2.8, 1.5, 0.8), I3, "nose"); box(H, (0, 8.9, -36.8), (1.4, 0.8, 0.8), I3, "nose"); box(H, (0, 8.0, -36.75), (0.5, 1.2, 0.6), I3, "dark")
    box(H, (0, 5.0, -33.2), (7.4, 0.9, 5.6), I3, "mouth")
    box(H, (0, 15.2, -30.8), (0.7, 4.2, 0.5), I3, "dark"); box(H, (0, 17.6, -25), (0.8, 0.6, 10), I3, "dark")                          # the mark on the forehead: a line down the middle,
    def face(sg, n):
        for k in range(4):                                                               # with thin stripes fanning out and down from it,
            box(H, (1.7 + k * 1.5, 15.6 - k * 0.5, -30.8), (0.6, 3.0 - k * 0.3, 0.5), roll(-(22 + k * 13)), "dark", sg)
            box(H, (3.6, 17.6, -29.2 + k * 2.6), (4.6, 0.6, 0.7), yaw(-18), "dark", sg)
        box(H, (4.3, 11.6, -30.9), (3.2, 1.3, 0.6), roll(14), "eye", sg); box(H, (4.2, 11.6, -31.1), (0.9, 1.3, 0.5), roll(14), "dark", sg)      # a narrow slanting eye, its pupil,
        box(H, (4.3, 12.5, -30.9), (3.9, 0.5, 0.7), roll(14), "dark", sg); box(H, (4.3, 10.8, -30.9), (3.5, 0.4, 0.7), roll(14), "dark", sg)      # its dark rims,
        box(H, (4.4, 13.5, -31.2), (5, 1.6, 1.6), roll(14), "shade", sg)                                                                        # under a heavy brow
        for k in range(3): box(H, (7.3 + k * 0.5, 10.6 - k * 1.7, -30.8), (2.6, 0.5, 0.5), roll(-(8 + k * 16)), "dark", sg)                      # stripes from the eye's corner across the cheek
        box(H, (2.7, 7.0, -36.75), (3.8, 3.0, 0.9), I3, "white", sg); box(H, (2.7, 5.4, -36.7), (4.0, 0.5, 0.9), roll(8), "dark", sg)            # whisker pad and the line of the lip
        for k in range(3): box(H, (1.8 + k * 1.0, 7.4 - (k % 2) * 0.9, -37.25), (0.4, 0.4, 0.3), I3, "dark", sg)
        box(H, (3.0, 3.5, -36.0), (1.4, 3.8, 1.4), pitch(5), "tooth", sg); box(H, (1.0, 4.5, -36.4), (0.8, 1.2, 0.7), I3, "tooth", sg)           # fang, incisor
        # the ruff: tiers of cheek fur flaring out and down, each tipped with a stripe
        box(H, (9.7, 8.6, -23.5), (3.2, 9.5, 8.5), roll(8), "fur", sg); box(H, (11.6, 6.4, -22.5), (2.6, 7.5, 6.5), roll(16), "fur", sg)
        for k, (y, dn) in enumerate(((11.5, -0.25), (8.0, -0.6), (4.6, -0.95))):
            chain(H, (11.2, y, -22.5), (0.85, dn, 0.3), (0, 1, 0), (3.8, 2.8, 1.5), (2.0, 1.6, 1.1), (3.2, 2.8, 2.4), 0, 5, ("fur", "dark", "white"), sg=sg)
        for k in range(3): box(H, (8.75, 10 - k * 2.4, -25), (0.5, 0.6, 5.5), pitch(10), "dark", sg)
        e = bone(f"ear{n}", H, X(sg, (6.8, 17, -22)))                                    # small round ears, set wide and laid back
        box(e, (7, 18.3, -21.8), (3.8, 2.6, 2), roll(-18) @ pitch(22), "fur", sg); box(e, (7, 18.2, -22.7), (2.2, 1.5, 0.5), roll(-18) @ pitch(22), "ear", sg); box(e, (7.3, 19.6, -21.4), (3.6, 0.5, 2.1), roll(-18) @ pitch(22), "dark", sg)
    sides2(face)
    J = bone("jaw", H, (0, 5.2, -27), (28, 0, 0))                                        # the jaw, dropped wide in a roar
    box(J, (0, 2.6, -32), (7.6, 2.6, 8.4), I3, "white"); box(J, (0, 3.75, -32), (6.2, 0.8, 7.4), I3, "mouth"); box(J, (0, 4.2, -32.8), (3.6, 0.8, 5), I3, "tongue")
    for sg in (1, -1): box(J, (2.7, 5.0, -35.3), (1.2, 2.8, 1.2), I3, "tooth", sg); box(J, (0.9, 4.3, -35.8), (0.8, 1.0, 0.7), I3, "tooth", sg)
    # forelegs: massive, the elbow up beside the chest, the forearm reaching forward and down to a huge flat paw
    def legs(sg, n):
        S0 = np.array([8.2, 13, -9.0]); E = np.array([10.4, 7.5, -7.0]); Wr = np.array([12.0, 3.2, -27.0 if sg > 0 else -23.0])
        l = bone(f"legF{n}", B, X(sg, S0)); box(l, S0 + [0.6, 0, 0.5], (7.5, 11, 10), pitch(-12), "fur", sg); limb(l, S0, E, 7.4, 7.6, "fur", sg)
        for k in range(3): box(l, S0 + [4.5, 2.5 - k * 3, -1 + k * 1.2], (0.6, 0.7, 7 - k), pitch(-18), "dark", sg)
        s = bone(f"shinF{n}", l, X(sg, E)); limb(s, E, Wr, 7.2, 7.4, "fur", sg, extra=3)
        for k in range(4): d = (Wr - E) / np.linalg.norm(Wr - E); c = E + (Wr - E) * (0.2 + k * 0.2); box(s, c + [3.75, 0.5, 0], (0.6, 5.4 - k * 0.5, 1.2), frame_of(d, (1, 0, 0)) @ pitch(20), "dark", sg); box(s, c + [0, 3.85, 0], (5 - k * 0.5, 0.6, 1.2), frame_of(d, (1, 0, 0)), "dark", sg)
        p = bone(f"pawF{n}", s, X(sg, Wr)); paw(p, Wr + [0, -1.4, -4.5], 11, sg)
        # hind legs: a great folded thigh, the paw planted forward under the belly
        Hp = np.array([7.6, 11, 15.0]); Hk = np.array([9.0, 4.4, 20.0]); A = np.array([9.6, 3.0, 9.0])
        l = bone(f"legH{n}", B, X(sg, Hp)); box(l, Hp + [0.9, -1.0, 0], (6.4, 13.5, 13.5), pitch(20), "fur", sg)
        for k in range(4): box(l, Hp + [4.3, 3.6 - k * 2.6, -4.2 + k * 2.8], (0.6, 5.5 - k * 0.4, 1.5), pitch(48), "dark", sg)
        s = bone(f"shinH{n}", l, X(sg, Hk)); limb(s, Hk, A, 4.8, 5, "fur", sg)
        p = bone(f"pawH{n}", s, X(sg, A)); paw(p, A + [0, -1.3, -3.4], 9.5, sg)
    sides2(legs)
    # the tail: leaves the rump low, sweeps back and up into a hook; many narrow rings; its tip no higher than the shoulders
    path = [(0, 15, 21.5), (0, 13.5, 29), (0, 16.5, 35.5), (0, 22.5, 37.5), (0, 26.5, 33.5), (0, 24.5, 29)]; P = D.spline(path, 15); parent = B
    for k in range(4):
        a, z = k * 4, min(14, k * 4 + 4); t = bone(f"tail{k}", parent, P[a]); rod(t, path, 14, (3.8, 3.6), (3.8, 3.6), (1, 0, 0), ("white", "dark") * 7, a=a, z=z, overlap=0.3); parent = t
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
    tex, _, _ = build(); V, UV, Q = D.posed({}); mid = np.array([0.0, 12.0, 0.0])
    a = D.render(V, UV, Q, tex, 142, 16, 13, (1000, 560), mid + [0, 0, -6]); b = D.render(V, UV, Q, tex, 90, 2, 11, (1000, 560), mid)
    c = D.render(V, UV, Q, tex, 172, 6, 20, (1000, 560), mid + [0, -1, -24]); d = D.render(V, UV, Q, tex, 90, 80, 11, (1000, 560), mid)
    out = Image.new("RGB", (2000, 1120), (10, 16, 36)); out.paste(a, (0, 0)); out.paste(b, (1000, 0)); out.paste(c, (0, 560)); out.paste(d, (1000, 560)); out.save(path)

if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "white_tiger_preview.png"); print(build.cubes, "cubes,", len(BONES), "bones")
