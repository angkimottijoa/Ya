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

WHITE, FUR, SHADE, LAV, DARK, INKY = (255, 255, 255), (244, 240, 252), (222, 214, 240), (196, 186, 224), (52, 44, 78), (30, 24, 50)
MATS = {"fur": (LAV, SHADE, FUR, WHITE, WHITE), "stripe": (DARK, SHADE, FUR, WHITE, WHITE), "white": (SHADE, FUR, WHITE, WHITE, WHITE), "dark": (INKY, INKY, DARK, (80, 70, 110), (80, 70, 110)),
        "nose": ((120, 60, 60), (160, 90, 84), (196, 118, 106), (220, 150, 136), (220, 150, 136)), "mouth": ((70, 24, 34), (110, 40, 48), (150, 66, 70), (180, 90, 90), (180, 90, 90)),
        "tongue": ((150, 66, 70), (190, 96, 100), (222, 128, 128), (240, 160, 156), (240, 160, 156)), "tooth": ((200, 190, 160), (232, 224, 190), (252, 246, 220), WHITE, WHITE),
        "eye": ((20, 110, 200), (40, 150, 235), (70, 190, 250), (150, 225, 255), WHITE), "ear": ((120, 104, 150), (150, 136, 180), (176, 164, 204), SHADE, SHADE), "claw": ((150, 140, 170), (190, 182, 208), (226, 220, 238), WHITE, WHITE)}
PALE, LIT = ("fur", "stripe", "white", "tooth", "claw"), ("eye",)

def swatch(mat, rnd):
    c = [np.array(v) for v in MATS[mat]]; S = D.SW; img = np.zeros((S, S, 3), np.uint8); img[:] = c[2]
    if mat in ("fur", "stripe", "white"):                                                # fur: a soft grain of two close tones
        g = rnd.integers(0, 7, (S, S)); img[g == 0] = c[1] if mat != "white" else c[1]; img[g == 1] = c[3]
    if mat == "stripe":                                                                  # the tiger's stripes: thin dark bars across the body, well apart, each tapering to a point
        x = int(rnd.integers(2, 5))
        while x < S - 2:
            w = int(rnd.integers(1, 3)); top = int(rnd.integers(0, 2)); ln = int(rnd.integers(S // 2, S * 3 // 2)); y0 = 0 if top else S - 1; sway = rnd.uniform(-0.1, 0.1)
            for k in range(min(ln, S)):
                y = y0 + k if top else y0 - k; ww = w if k < ln * 0.6 else 1; xs = int(round(x + sway * k)) % S
                img[y, xs:xs + ww] = c[0]
            x += w + int(rnd.integers(4, 7))
    elif mat not in ("fur", "white"):
        for _ in range(10): xx, yy = int(rnd.integers(0, S - 2)), int(rnd.integers(0, S)); img[yy, xx:xx + 2] = c[3]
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

def assemble():
    BONES.clear()
    bone("tiger", None, (0, 0, 0)); B = bone("body", "tiger", (0, 12, 4))
    # the trunk: low at the chest, high at the hips - crouched to spring
    box(B, (0, 10.5, -7), (13, 12.5, 14), pitch(-8), "stripe"); box(B, (0, 12, 4.5), (11.6, 11.4, 12), pitch(-6), "stripe"); box(B, (0, 13.6, 15), (13, 12.4, 12.5), I3, "stripe")
    box(B, (0, 17.4, -6), (9.5, 3, 11), pitch(-10), "stripe"); box(B, (0, 19.6, 14), (9, 2.4, 11), pitch(4), "stripe")              # shoulders and rump standing proud
    box(B, (0, 5.2, 3), (9, 2.2, 24), pitch(-8), "white")                                                                          # the pale belly
    def flank(sg, n):
        box(B, (6.9, 11, -7), (1.6, 9, 11), yaw(-4), "stripe", sg); box(B, (6.2, 12.5, 5), (1.4, 8, 10), I3, "stripe", sg); box(B, (6.9, 14, 15), (1.6, 9.5, 11), yaw(4), "stripe", sg)
    sides2(flank)
    # the neck and head, carried low and thrust forward
    N = bone("neck", B, (0, 11, -13)); box(N, (0, 10.4, -16.5), (9.6, 9.6, 8), pitch(-12), "stripe"); box(N, (0, 14.6, -16), (7, 2, 7), pitch(-14), "stripe")
    H = bone("head", N, (0, 10, -20))
    box(H, (0, 9.6, -24), (12, 10, 9), I3, "stripe"); box(H, (0, 14.2, -23.5), (9, 1.8, 8), pitch(6), "stripe")                    # skull, striped brow
    box(H, (0, 6.6, -30), (7.6, 5.4, 5.6), I3, "white"); box(H, (0, 9.4, -29.6), (4.4, 2.4, 5), pitch(-16), "fur")                 # muzzle, bridge of the nose
    box(H, (0, 8.5, -33), (3.2, 2, 1.2), I3, "nose"); box(H, (0, 4.4, -29.8), (5.6, 0.9, 5.4), I3, "mouth")
    def face(sg, n):
        box(H, (3.5, 10.6, -28.7), (2.8, 1.5, 0.9), roll(16), "eye", sg); box(H, (2.9, 10.4, -29.0), (0.8, 1.5, 0.7), roll(16), "dark", sg)      # a slanting blue eye, its pupil
        box(H, (3.6, 11.8, -28.9), (4.2, 1.2, 1.6), roll(24), "dark", sg)                                                                          # the brow drawn down over it
        box(H, (3.0, 6.0, -32.6), (2.8, 3.2, 1.4), I3, "white", sg); box(H, (4.2, 6.6, -31.5), (1.4, 0.6, 1.6), I3, "dark", sg)                     # whisker pad
        box(H, (6.9, 8.2, -23), (2.6, 8, 7), yaw(14), "stripe", sg)                                                                                 # cheek
        for k, (y, ln, dn) in enumerate(((10.5, 1.0, -0.1), (7.5, 1.15, -0.45), (4.6, 0.9, -0.8))):                                                 # the ruff: tufts of fur flaring from the cheek
            chain(H, (7.6, y, -22), (0.8, dn, 0.45), (0, 1, 0), np.array([3.6, 2.6, 1.4]) * ln, (1.8, 1.4, 1.0), np.array([3.4, 3, 2.6]) * ln, 0, 6, ("stripe", "white", "white"), sg=sg)
        box(H, (2.5, 3.2, -32.2), (1.2, 3.4, 1.2), pitch(6), "tooth", sg); box(H, (1.0, 4.0, -32.6), (0.9, 1.2, 0.8), I3, "tooth", sg)              # fangs
        e = bone(f"ear{n}", H, X(sg, (4.8, 14.4, -21.5))); box(e, (5, 16.4, -21.5), (3.8, 4.2, 1.8), roll(-12), "fur", sg); box(e, (5, 16.2, -22.4), (2.2, 2.6, 0.6), roll(-12), "ear", sg); box(e, (5, 16.6, -20.5), (3, 3, 0.6), roll(-12), "dark", sg)
    sides2(face)
    J = bone("jaw", H, (0, 5.2, -26), (24, 0, 0))                                        # the jaw, dropped in a snarl
    box(J, (0, 3.2, -29.6), (6.2, 2.2, 6.6), I3, "white"); box(J, (0, 4.3, -29.8), (4.8, 0.8, 5.6), I3, "mouth"); box(J, (0, 4.7, -30.4), (3, 0.7, 4), I3, "tongue")
    for sg in (1, -1): box(J, (2.3, 5.2, -32.2), (1.0, 2.4, 1.0), I3, "tooth", sg)
    grow("head", 1.45)
    kids = {"head"}
    for _ in range(4): kids |= {n for n, b in BONES.items() if b["parent"] in kids}
    for n in kids:                                                                       # (and carried a little higher, clear of the ground)
        BONES[n]["pivot"] = BONES[n]["pivot"] + [0, 3.5, 0]
        for q in BONES[n]["cubes"]: q["c"] = q["c"] + [0, 3.5, 0]
    # legs: the forelegs reach forward, low; the hind legs are gathered under the hips
    def legs(sg, n):
        S0 = np.array([6.4, 10, -9.0]); E = S0 + [0.8, -5.2, -6.0]; Wr = E + [0.2, -2.6, -8.0]
        l = bone(f"legF{n}", B, X(sg, S0)); box(l, S0 + [0.3, 0.5, 0], (7, 10, 9.5), pitch(-30), "stripe", sg); limb(l, S0, E, 6.6, 7, "stripe", sg)
        s = bone(f"shinF{n}", l, X(sg, E)); limb(s, E, Wr, 5.8, 6, "stripe", sg)
        p = bone(f"pawF{n}", s, X(sg, Wr)); box(p, Wr + [0, -0.2, -2.6], (8.4, 4, 8), I3, "white", sg)
        for dx in (-3.1, -1.05, 1.05, 3.1): box(p, Wr + [dx, -0.8, -7.2], (1.9, 2.8, 2.6), I3, "white", sg); box(p, Wr + [dx, -1.6, -8.8], (0.9, 1.5, 2), pitch(-25), "claw", sg)
        Hp = np.array([6.4, 13, 15.5]); K = Hp + [1.0, -6.0, -6.5]; Hk = K + [0, -3.4, 6.5]; A = Hk + [0, -2.0, -4.5]
        l = bone(f"legH{n}", B, X(sg, Hp)); box(l, Hp + [0.4, -1.5, -2], (6, 11, 11), pitch(35), "stripe", sg); limb(l, Hp, K, 5.6, 7, "stripe", sg)
        s = bone(f"shinH{n}", l, X(sg, K)); limb(s, K, Hk, 4.2, 4.6, "stripe", sg); limb(s, Hk, A, 3.8, 4, "stripe", sg)
        p = bone(f"pawH{n}", s, X(sg, A)); box(p, A + [0, -0.3, -2.2], (5.8, 3, 6.4), I3, "white", sg)
        for dx in (-2.0, -0.7, 0.7, 2.0): box(p, A + [dx, -0.8, -5.8], (1.3, 2, 2), I3, "white", sg); box(p, A + [dx, -1.3, -7.0], (0.7, 1.1, 1.5), pitch(-25), "claw", sg)
    sides2(legs)
    # the tail: ringed dark and white, curling up and over
    path = [(0, 15.5, 21), (0, 17, 28), (0, 22, 33.5), (0, 29, 34.5), (0, 34.5, 30), (0, 35, 24.5)]; P = D.spline(path, 9); parent = B
    for k in range(4):
        t = bone(f"tail{k}", parent, P[k * 2]); rod(t, path, 8, (4.6, 3.4), (4.6, 3.4), (1, 0, 0), ("white", "dark", "white", "dark", "white", "dark", "white", "dark"), a=k * 2, z=k * 2 + 2); parent = t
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
