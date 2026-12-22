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
        "nose": ((120, 62, 62), (150, 80, 76), (181, 100, 92), (206, 130, 120), (206, 130, 120)), "mouth": ((70, 22, 32), (96, 34, 44), (122, 47, 58), (150, 66, 72), (150, 66, 72)),
        "tongue": ((150, 70, 74), (180, 90, 92), (201, 106, 106), (226, 140, 138), (226, 140, 138)), "tooth": ((208, 196, 162), (230, 220, 188), (246, 238, 208), (255, 250, 232), WHITE),
        "eye": ((30, 130, 215), (48, 160, 235), (63, 180, 240), (143, 220, 255), WHITE), "ear": ((56, 50, 84), (70, 62, 100), (86, 78, 118), (104, 96, 136), (104, 96, 136))}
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
        s.keep = (D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch, D.PALE_K, D.PALE_EXP); D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch, D.PALE_K, D.PALE_EXP = MATS, list(MATS), PALE, LIT, swatch, 0.4, (1.15, 1.45, 0.55); s.w = (D.TEX_W, D.TEX_H); D.TEX_W, D.TEX_H = 1024, 2048
    def __exit__(s, *a): D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch, D.PALE_K, D.PALE_EXP = s.keep; D.TEX_W, D.TEX_H = s.w

def grow(root, k):
    """Makes a bone and everything that hangs from it k times as large, about that bone's pivot."""
    c = BONES[root]["pivot"].copy(); kids = {root}
    for _ in range(6): kids |= {n for n, b in BONES.items() if b["parent"] in kids}
    for n in kids:
        b = BONES[n]; b["pivot"] = c + (b["pivot"] - c) * k
        for q in b["cubes"]: q["c"] = c + (q["c"] - c) * k; q["s"] = q["s"] * k
def mass(b, c, s, frame=I3, mat="fur", sg=1, k=0.68, ends=False):
    """A rounded mass: five cuboids about one centre, stepping from broad-and-low to narrow-and-tall, so that its
    section is nearly round and each step catches its own light. `ends`: its two ends are rounded off as well."""
    w, h, l = s
    for fw, fh, fl in ((1.0, 0.44, 1.0), (0.93, 0.68, 1.01), (0.8, 0.86, 1.02), (0.62, 0.96, 1.01), (0.42, 1.0, 1.0)): box(b, c, (w * fw, h * fh, l * fl), frame, mat, sg)
    if ends: box(b, c, (w * 0.8, h * 0.8, l * 1.12), frame, mat, sg); box(b, c, (w * 0.56, h * 0.56, l * 1.2), frame, mat, sg)
def tuft(b, root, d, wide, k=1.0, mats=("fur", "white"), sg=1, n=3):
    """A lock of fur standing off the body."""
    chain(b, root, d, wide, np.array([3.2, 2.4, 1.4][:n]) * k, np.array([1.8, 1.4, 1.0][:n]) * k, np.array([3.0, 2.6, 2.2][:n]) * k, 0, 8, mats, sg=sg)
def limb(b, a, z, w, t, mat, sg, wide=(1, 0, 0), extra=1.5):
    """A cuboid from a to z (the piece of a leg between two joints)."""
    a, z = np.asarray(a, float), np.asarray(z, float); mass(b, (a + z) / 2, (w, t, np.linalg.norm(z - a) + extra), frame_of(z - a, wide), mat, sg)

COAT = {}                                # the pattern of the coat, made in assemble(): the trunk's lines and the list of stripes
LIFT = 8.5
def make_coat(top, bot, wid, rnd):
    """The stripes, as a real tiger wears them: each starts on the spine and runs out over the back and down the flank,
    leaning back as it falls and curving, thick at first and thinning to a point; some fork, some are short strokes
    between the long ones, some rise from the belly. Each side has its own."""
    S = {1: [], -1: []}; z = -21.0
    while z < 33.5:
        w0 = float(rnd.uniform(1.1, 1.9)); fork = rnd.random() < 0.45; short = rnd.random() < 0.35; gap = float(rnd.uniform(3.2, 4.2) if z < -3 else rnd.uniform(3.8, 5.2))
        for sg in (1, -1):
            lean = float(rnd.uniform(3.0, 8.0)); wave = float(rnd.uniform(-3.5, 3.5)); reach = float(rnd.uniform(0.72, 1.0)); w1 = w0 * float(rnd.uniform(0.85, 1.15))
            if rnd.random() < 0.25: S[sg].append((z, w1, lean, wave, 0.0, reach * 0.5)); S[sg].append((z + lean * 0.62, w1 * 0.9, lean * 0.5, wave, 0.58, reach))     # broken in two
            else: S[sg].append((z, w1, lean, wave, 0.0, reach))
            if fork: S[sg].append((z + lean * 0.35 + 0.8, w1 * 0.7, lean + float(rnd.uniform(4, 7)), wave, 0.33, min(1.0, reach + 0.08)))
            if short: S[sg].append((z + gap * 0.5, w1 * 0.6, lean, wave, 0.0, float(rnd.uniform(0.2, 0.36))))
            if rnd.random() < 0.75: S[sg].append((z + gap * 0.5 + lean * 0.8, w1 * 0.8, float(rnd.uniform(-4, 0)), 0.0, float(rnd.uniform(0.6, 0.74)), 1.06))             # a wedge rising from the belly
        z += gap
    r2 = np.random.default_rng(11); z = -31.0
    while z < -21.5:
        w0 = float(r2.uniform(1.2, 1.7))
        for sg in (1, -1): S[sg].append((z, w0, float(r2.uniform(4.0, 7.0)), float(r2.uniform(-2.0, 2.0)), 0.0, float(r2.uniform(0.8, 1.0))))
        z += float(r2.uniform(3.4, 4.2))
    COAT.update(top=top, bot=bot, wid=wid, S=S)
def striped(pos):
    """Whether the coat is dark at a point of the body (model space)."""
    x, y, z = pos[..., 0], pos[..., 1] - LIFT, pos[..., 2]; zc = np.clip(z, -14, 34)
    t, b, w = COAT["top"](zc), COAT["bot"](zc), COAT["wid"](zc); u = np.clip((np.minimum(np.abs(x), w * 0.5) * 0.8 + np.maximum(0, t - y)) / (w * 0.4 + (t - b)), 0, 1.2)       # how far round from the spine (shoulder and thigh count as flank)
    dark = np.zeros(x.shape, bool)
    for sg in (1, -1):
        side = (x * sg) >= 0
        for z0, w0, lean, wave, u0, reach in COAT["S"][sg]:
            f = np.clip((u - u0) / max(0.05, reach - u0), 0, 1); c = z0 + lean * u + wave * np.sin(np.pi * u)
            body = np.where(u0 > 0.5, np.sin(np.pi * f) ** 0.7, (0.5 + 0.5 * np.sin(np.pi * np.clip(f * 0.85 + 0.1, 0, 1))) * (1 - f) ** 0.45)
            half = w0 * body * (0.62 + 0.38 * np.clip(u / 0.28, 0, 1))
            dark |= side & (u >= u0) & (u <= reach) & (np.abs(z - c) < np.maximum(half, 0.3 * (f < 0.96)))
    # below the belly, the legs: bands that wrap, tilted and uneven, fading out towards the paws
    leg = (y < np.where(z > 12, b - 2.5, b + 0.5)) & (np.abs(x) > 5.2) & (pos[..., 1] > 5.2)
    ring = (y * 0.95 + np.where(z > 12, 0.8, 0.3) * z + 0.6 * np.sin(z * 0.5 + x * 0.4)) / np.where(z > 12, 3.9, 3.1); thin = np.clip((pos[..., 1] - 2.0) / 12.0, 0.62, 1.0)
    dark = np.where(leg, ring - np.floor(ring) < (0.36 + 0.08 * np.sin(np.floor(ring) * 2.4)) * thin, dark)
    return dark
HEAD_AT = (np.array([0.0, 11.0, -20.0]), 1.12, np.array([0.0, 5.0 + LIFT, 1.0]))      # the head's pivot, how much it was grown, how far it was moved
def head_marks(pos, front=False):
    """The marks painted on the head and its ruff: stripes sweeping back over the cheek from the eye, and a line down
    the crown with chevrons fanning back from it."""
    piv, k, sh = HEAD_AT; hp = (pos - sh - piv) / k + piv; x, y, z = np.abs(hp[..., 0]), hp[..., 1], hp[..., 2]; s = z + 30.0
    dark = np.zeros(x.shape, bool)
    if front:                                                                            # the cheek seen from in front: the same stripes, fanning out from beside the eye
        r = x - 4.6
        for y0, sl, far in ((11.3, 0.1, 12.0), (9.3, -0.35, 5.5), (7.2, -0.75, 12.0), (5.2, -1.1, 6.5)):
            dark |= (r > 0) & (r < far) & (np.abs(y - (y0 + sl * r)) < 0.75 * (1 - np.clip(r / 11.0, 0, 0.7)) * math.sqrt(1 + sl * sl))
        brow = (y > 13.0 + 0.42 * x) & (x < 6.5)                                          # the forehead: the line down its middle, and chevrons rising out from it
        dark |= brow & (x < 0.38) & (y < 18.5)
        for y0 in (13.5, 15.0, 16.5): dark |= brow & (x > 0.8) & (np.abs(y - (y0 + 0.55 * x)) < 0.5 * (1 - x / 9.0))
        return dark
    for y0, sl, L in ((13.2, 0.32, 12.0), (11.3, 0.06, 14.0), (9.3, -0.2, 17.0), (7.2, -0.45, 17.0), (5.2, -0.7, 13.0)):
        half = 0.85 * (1 - np.clip(s / L, 0, 1) * 0.35) * math.sqrt(1 + sl * sl)
        dark |= (x > 5.6) & (y < 15.6) & (s > 1.2) & (s < L) & (np.abs(y - (y0 + sl * s - 0.045 * s * s * (sl < 0.1) + 0.4 * np.sin(s * 0.45))) < half)
    top = y >= 15.6
    dark |= top & (x < 0.42) & (z > -31) & (z < -18.5)
    for z0 in (-28.8, -25.2, -21.6):
        dark |= top & (x > 0.9) & (x < 7.2) & (np.abs(z - (z0 + 0.62 * x)) < 1.05 * (1 - x / 10.0))
    return dark
def painted(first, kind=True):
    """Marks the cuboids added to the model since `first` as wearing the coat."""
    for b in BONES.values():
        for q in b["cubes"]:
            if id(q) not in first: q["coat"] = kind
def count(): return {id(q) for b in BONES.values() for q in b["cubes"]}      # (the cuboids there are now)

def paw(p, c, w, sg, toes=4):
    """A broad flat paw at c: a slab, rounded toes, and a dark claw on each."""
    box(p, c + [0, 0.2, 1.2], (w, 4.0, w * 0.6), I3, "fur", sg); box(p, c + [0, 2.4, 0.8], (w * 0.8, 2.2, w * 0.5), pitch(-12), "fur", sg); box(p, c + [0, 1.9, -w * 0.3 + 0.9], (w * 0.86, 1.6, 2.6), pitch(-8), "fur", sg)
    for i in range(toes):
        dx = (i - (toes - 1) / 2) * w / toes; fwd = 1.1 if i in (1, 2) else 0
        box(p, c + [dx, -0.3, -w * 0.3 - 0.6 - fwd], (w / toes - 1.1, 2.8, 3.4), I3, "fur", sg); box(p, c + [dx, 0.1, -w * 0.3 - 0.2 - fwd], (w / toes - 1.0, 2.6, 2.4), I3, "fur", sg)
        if i: box(p, c + [dx - w / toes / 2, 0.0, -w * 0.3 - 1.0], (0.35, 2.6, 2.8), I3, "ear", sg)
        box(p, c + [dx, -0.9, -w * 0.3 - 2.5 - fwd], (0.6, 1.0, 1.8 + 0.5 * (i % 2)), pitch(-25), "dark", sg)

def assemble():
    BONES.clear(); rnd = np.random.default_rng(4)
    bone("tiger", None, (0, 0, 0)); B = bone("body", "tiger", (0, 14, 4))
    # the trunk, crouched to spring: deep and broad in front, the shoulders a tall hump - the highest point by far; the back falls away to the haunches
    # (the trunk is lofted: thin slices whose height and width follow a real tiger's lines - deep chest, high withers,
    #  a long level barrel, a slight tuck before the haunch, the rump rounding down to the tail)
    top = D.prof([-14, -6, 3, 15, 25, 30, 34], [26.5, 30, 26.4, 25.6, 24.8, 22.8, 19]); bot = D.prof([-14, -6, 4, 14, 22, 29, 34], [11.5, 7.2, 7.0, 8.6, 10.6, 12.6, 14.5]); wid = D.prof([-14, -6, 5, 16, 27, 31, 34], [13, 19, 17, 11.6, 17, 14, 9])
    make_coat(top, bot, wid, rnd); c0 = count()
    SEC = []
    for z in np.arange(-12.5, 33.6, 2.9):
        t, b_, w = float(top(z)), float(bot(z)), float(wid(z)); SEC.append((float(z), (t + b_) / 2, w, t - b_, 3.4))
    for z, y, w, h, ln in SEC: mass(B, (0, y, z), (w, h, ln), I3, "fur", 1, 0.62)
    painted(c0)
    for q in BONES[B]["cubes"]:
        if q["c"][2] < -11: q["coat"] = "front"                                           # (the chest's front face shows: it is painted too)
    for z, y, w, h, ln in SEC: box(B, (0, y - h * 0.44, z), (w * 0.6, h * 0.16, ln), I3, "shade")
    c0 = count()
    for i, zq in enumerate(np.arange(-12.5, 9, 3.1)):                                     # a low ragged fringe from the nape over the withers, raked back, fading out
        zz, y, w, h, ln = min(SEC, key=lambda q: abs(q[0] - zq)); tuft(B, (0, y + h / 2 - 0.9, float(zq)), (0, 0.42, 0.9), (0, 0.9, -0.42), float(rnd.uniform(0.6, 1.05)) * (1 - 0.07 * i), ("fur", "fur"), n=2)
    painted(c0)
    for zq, k in ((6, 0.6), (11, 0.5), (16, 0.45)): tuft(B, (0, float(bot(zq)) + 0.5, float(zq)), (0, -0.6, 0.8), (0, -0.8, -0.6), k, ("shade", "shade"), n=2)
    for sg in (1, -1):                                                                    # a fringe under the chest, and a bib of fur below the neck
        for zq in (-9, -4): tuft(B, (sg * 3.5, float(bot(zq)) + 0.4, float(zq)), (sg * 0.25, -0.7, 0.66), (0, -0.66, -0.7), 0.8, ("shade", "fur", "white"))
        for k in range(3): c1 = count(); tuft(B, (sg * (2 + k * 2.4), 12.5 - k * 0.6, -14), (sg * 0.2, -0.75, -0.6), (0, -0.6, 0.75), 1.1 - k * 0.12, ("shade", "fur", "fur")); painted(c1, "leg")
    # neck and head: the head hangs low, in front of and below the shoulders
    N = bone("neck", B, (0, 15, -12)); c0 = count(); mass(N, (0, 16, -15.5), (13.5, 15, 10), pitch(-20), "fur"); painted(c0)
    H = bone("head", N, (0, 11, -20))
    c0 = count(); mass(H, (0, 10.5, -24.5), (17, 14, 12.5), I3, "fur", 1, 0.74, ends=True); box(H, (0, 15.6, -19.6), (12.5, 3.6, 4.4), pitch(38), "fur"); box(H, (0, 6.0, -19.4), (12, 4, 4), pitch(-36), "fur"); box(H, (0, 12.9, -18.6), (14, 6, 3), I3, "fur")     # the skull, broad, its back rounding into the neck
    box(H, (0, 16.4, -26), (11, 2.6, 8), pitch(8), "fur"); painted(c0, "head")
    box(H, (0, 5.4, -24.5), (14, 3, 12), I3, "shade")
    box(H, (0, 7.6, -33.5), (7.2, 5, 6.4), I3, "fur"); box(H, (0, 9.8, -33.2), (5.6, 1.6, 6), I3, "fur"); box(H, (0, 11.0, -32.6), (5, 2.4, 5.4), pitch(-14), "fur")                    # muzzle; the bridge of the nose, wrinkled in a snarl
    for zq in (-31.6, -33.4): box(H, (0, 12.5 + (zq + 31.6) * 0.25, zq), (3.6, 0.5, 0.6), pitch(-14), "shade")
    for sg in (1, -1): box(H, (3.7, 7.4, -31.6), (2.4, 5.4, 4.2), yaw(16), "fur", sg); box(H, (5.2, 7.6, -29.8), (2.6, 6.2, 3.2), yaw(24), "fur", sg); box(H, (2.9, 10.5, -31.9), (1.5, 1.6, 4.6), pitch(-12), "fur", sg); box(H, (3.3, 5.6, -33.4), (1.3, 2.6, 5.2), yaw(8), "white", sg)      # (the cheeks stepping back from it to the width of the head)
    box(H, (0, 9.9, -36.8), (2.8, 1.5, 0.8), I3, "nose"); box(H, (0, 8.9, -36.8), (1.4, 0.8, 0.8), I3, "nose"); box(H, (0, 8.2, -36.75), (0.5, 0.7, 0.6), I3, "dark")
    box(H, (0, 4.9, -32.4), (7.0, 1.1, 5.4), I3, "mouth"); box(H, (0, 3.4, -28.4), (5.6, 3.6, 2.4), I3, "mouth"); box(H, (0, 5.0, -36.6), (8.2, 0.5, 0.8), I3, "dark")
    pass                           # the mark on the forehead: a line down the middle,
    def face(sg, n):
        box(H, (0.9, 12.9, -30.85), (0.5, 1.5, 0.5), roll(-24), "dark", sg)                                                              # and a trident above the bridge of the nose
        box(H, (4.6, 11.6, -31.5), (3.6, 1.15, 0.8), roll(22), "eye", sg); box(H, (4.3, 11.5, -31.8), (0.7, 1.15, 0.5), roll(22), "dark", sg); box(H, (3.5, 11.5, -31.85), (0.6, 0.5, 0.4), roll(22), "white", sg)       # a narrow eye slanting down to the nose,
        box(H, (5.2, 12.5, -31.5), (5.6, 0.8, 1.0), roll(22), "dark", sg); box(H, (4.7, 10.8, -31.5), (3.8, 0.5, 0.9), roll(22), "dark", sg); box(H, (2.6, 9.6, -31.6), (0.5, 2.2, 0.6), roll(-10), "dark", sg)      # under a dark brow stripe
        c1 = count(); box(H, (4.9, 14.3, -31.2), (5, 1.6, 2.4), roll(22), "fur", sg); painted(c1, "head")
        c1 = count(); box(H, (6.4, 8.4, -30.6), (4.6, 4.6, 3), I3, "fur", sg); painted(c1, "head")                                                  # the bulge of the cheek
        box(H, (2.4, 7.0, -36.6), (4.0, 3.6, 2.2), I3, "fur", sg); box(H, (2.2, 7.3, -36.9), (3.0, 2.6, 2.0), I3, "fur", sg); box(H, (3.3, 9.4, -31.75), (0.4, 1.7, 0.5), roll(-22), "dark", sg); box(H, (2.8, 5.4, -36.7), (4.2, 0.5, 0.9), roll(8), "dark", sg)            # whisker pad and the line of the lip
        for k in range(3):                                                               # rows of whisker roots
            for m in range(2 - (k == 2)): box(H, (1.5 + m * 1.4 + (k % 2) * 0.5, 8.2 - k * 0.8 - m * 0.25, -38.0), (0.5, 0.25, 0.3), roll(-12), "ear", sg)
        box(H, (0.25, 7.0, -37.7), (0.3, 2.8, 0.6), I3, "dark", sg); box(H, (2.6, 5.6, -37.3), (4.6, 0.6, 1.2), roll(8), "dark", sg)                   # the split of the lip, and its edge
        box(H, (3.75, 5.5, -33.6), (0.3, 0.6, 6.4), I3, "dark", sg); box(H, (5.0, 5.3, -29.6), (2.6, 0.6, 0.6), yaw(-30), "dark", sg); box(H, (3.6, 4.3, -28.8), (1.4, 2.2, 2.8), I3, "mouth", sg)                   # the lip along the jaw, to the corner of the mouth
        box(H, (8.62, 11.4, -29.7), (0.3, 1.3, 2.2), I3, "dark", sg); box(H, (8.7, 11.4, -29.8), (0.3, 0.7, 1.2), I3, "eye", sg)                        # the eye, seen from the side
        box(H, (3.2, 4.3, -36.0), (1.2, 1.8, 1.2), pitch(5), "tooth", sg); box(H, (3.2, 3.1, -35.9), (0.8, 1.0, 0.8), pitch(5), "tooth", sg); box(H, (0.9, 4.75, -36.4), (0.6, 0.6, 0.6), I3, "tooth", sg)           # a short fang at the muzzle's edge, an incisor
        # the ruff: jagged tufts of cheek fur fanning sideways and down, longest at the jaw, each with its dark dashes and a lavender underside
        for k, (y, ln, dn) in enumerate(((12.0, 0.8, -0.05), (9.6, 1.0, -0.25), (7.0, 1.25, -0.45), (4.6, 1.1, -0.7), (2.6, 0.8, -0.95))):
            root = np.array([7.6 - abs(k - 2) * 0.3, y, -24.0 + abs(k - 2) * 0.8]); d = np.array([0.78, dn - 0.18, 0.72]); c1 = count()
            chain(H, root, d, (0, 1, 0), np.array([4.0, 2.9, 1.8, 0.8]) * ln, np.array([2.4, 1.9, 1.3, 0.7]), np.array([3.2, 3.0, 2.8, 2.6]) * ln, -6, 7, ("fur", "fur", "fur", "fur"), sg=sg); painted(c1, "head")
        e = bone(f"ear{n}", H, X(sg, (6.6, 17, -22)))                                    # rounded ears at the corners of the head, spread wide, tipped out
        Fe = roll(-32) @ pitch(40); c = np.array([7.2, 17.9, -21.2]); up = Fe @ np.array([0, 1.0, 0]); bk = Fe @ np.array([0, 0, 1.0])
        box(e, c, (5.6, 2.6, 2.2), Fe, "fur", sg); box(e, c + up * 1.8, (4.2, 0.9, 2.0), Fe, "fur", sg); box(e, c + up * 2.5, (2.6, 0.7, 1.8), Fe, "fur", sg)
        box(e, c + up * 0.25 - bk * 1.0, (3.0, 1.5, 0.5), Fe, "ear", sg); box(e, c + up * 1.25 - bk * 0.95, (1.9, 0.9, 0.5), Fe, "ear", sg); box(e, c + up * 0.6 + bk * 1.0, (2.2, 1.4, 0.4), Fe, "dark", sg)
    sides2(face)
    J = bone("jaw", H, (0, 5.6, -24.5), (25, 0, 0))                                        # the jaw, dropped in a snarl, within the head's outline
    box(J, (0, 3.1, -28.6), (5.8, 3.0, 7), I3, "shade"); box(J, (0, 3.2, -32.2), (4.6, 2.4, 3.4), I3, "fur"); box(J, (0, 2.6, -33.4), (3.2, 1.8, 2.4), I3, "fur"); box(J, (0, 1.9, -31.0), (4.2, 0.8, 5.0), I3, "shade")
    for sg in (1, -1):
        for k in range(2): box(J, (1.5 + k * 0.9, 2.9 - k * 0.7, -34.0 + k * 1.3), (1.1, 0.35, 0.4), roll(-25), "dark", sg)                # ticks of fur on the chin; box(J, (0, 4.4, -30.4), (5.0, 0.7, 6.0), I3, "mouth"); box(J, (0, 4.8, -30.2), (2.8, 0.7, 3.6), I3, "tongue")
    box(J, (0, 1.6, -31.6), (2.6, 1.4, 2.2), pitch(20), "fur"); box(J, (0, 0.9, -30.4), (1.6, 1.0, 1.6), pitch(20), "white")                  # a tuft on the chin
    for sg in (1, -1): box(J, (2.6, 5.4, -33.0), (0.9, 1.6, 0.9), I3, "tooth", sg); box(J, (2.6, 6.6, -33.0), (0.5, 1.2, 0.5), I3, "tooth", sg)
    grow("head", 1.12); BONES["head"]["rot"] = (2, 0, 0)
    kids = {"head"}
    for _ in range(4): kids |= {n for n, b in BONES.items() if b["parent"] in kids}
    for n in kids:
        BONES[n]["pivot"] = BONES[n]["pivot"] + [0, 5.0, 1.0]
        for q in BONES[n]["cubes"]: q["c"] = q["c"] + [0, 5.0, 1.0]
    # it stands: the whole trunk, neck and head are carried on four legs
    for b in BONES.values():
        b["pivot"] = b["pivot"] + [0, LIFT, 0]
        for q in b["cubes"]: q["c"] = q["c"] + [0, LIFT, 0]
    def legs(sg, n):
        # forelegs: heavy shoulders, the legs reaching forward and down, prowling; one a step ahead of the other
        st = -12.0 if sg > 0 else 5.0
        S0 = np.array([8.6, 27.5, -8.5]); E = np.array([9.6, 16.5, -0.5 + st * 0.2]); Wr = np.array([9.8, 6.0, -3.5 + st])
        l = bone(f"legF{n}", B, X(sg, S0)); c1 = count(); mass(l, S0 + [0.0, -1, 0], (7, 14, 12), pitch(-10), "fur", sg); box(l, S0 + [2.6, -3, 0.5], (2.2, 9, 8), pitch(-10) @ roll(6), "fur", sg); limb(l, S0, E, 8.4, 9.4, "fur", sg, extra=3); painted(c1, "leg")
        d = (E - S0) / np.linalg.norm(E - S0)
        tuft(l, E + [0.3, 1.0, 3.6], (0.15, -0.2, 1), (0, 1, 0), 1.2, ("fur", "white"), sg)
        s = bone(f"shinF{n}", l, X(sg, E)); c1 = count(); limb(s, E, Wr, 7.0, 7.6, "fur", sg, extra=3); painted(c1, "leg")
        box(s, E + [0, 0.5, 2.6], (6.4, 6, 4.5), pitch(-20), "fur", sg)                                                          # the point of the elbow
        p = bone(f"pawF{n}", s, X(sg, Wr)); box(p, Wr + [0, -1.0, -0.8], (6.6, 4.4, 6), pitch(-18), "fur", sg); paw(p, Wr + [0, -3.6, -3.4], 10.6, sg)
        # hind legs: a great haunch, the knee forward, the hock back, the paw under it
        st = 8.0 if sg > 0 else -8.0
        Hp = np.array([8.2, 21.5, 26.0]); K = np.array([9.4, 13.0, 19.5 + st * 0.5]); Hk = np.array([9.4, 10.4, 29.5 + st * 0.85]); A = np.array([9.6, 4.4, 27.4 + st * 0.85])
        l = bone(f"legH{n}", B, X(sg, Hp)); c1 = count(); mass(l, Hp + [0.0, -1, 0], (7, 16, 15), pitch(16), "fur", sg, 0.7); box(l, Hp + [2.9, -1.5, 0], (2.6, 12, 11), pitch(16), "fur", sg); limb(l, Hp, K, 8.4, 10.5, "fur", sg, extra=3); painted(c1, "leg")
        s = bone(f"shinH{n}", l, X(sg, K)); c1 = count(); limb(s, K, Hk, 7.4, 8.2, "fur", sg, extra=2.5); painted(c1, "leg"); tuft(s, Hk + [0, 1, 1.0], (0, 0.3, 1), (0, 1, 0), 0.6, ("fur", "fur"), sg, n=2)
        f = bone(f"footH{n}", s, X(sg, Hk)); c1 = count(); limb(f, Hk, A, 5.6, 6, "fur", sg, extra=2); painted(c1, "leg")
        p = bone(f"pawH{n}", f, X(sg, A)); paw(p, A + [0, -2.6, -2.6], 9.6, sg)
    sides2(legs)
    # its coat stands off it in locks, laid back along the body and lapped like tiles, wearing the same stripes: along the flanks, over the shoulders and haunches, down the backs of the legs
    c1 = count(); rf = np.random.default_rng(17)
    for i, (z, y, w, h, ln) in enumerate(SEC):
        for sg in (1, -1):
            for j, a in enumerate((78, 52, 27, 2, -24)):
                r = math.radians(a + float(rf.uniform(-6, 6)) + (12 if i % 2 else 0)); n_ = np.array([sg * math.cos(r) / w, math.sin(r) / h, 0]); n_ = n_ / np.linalg.norm(n_); p = np.array([sg * w * 0.47 * math.cos(r), y + LIFT + h * 0.47 * math.sin(r), z + float(rf.uniform(-0.8, 0.8))]); k = float(rf.uniform(0.75, 1.1))
                d = np.array([0, -0.28 * abs(math.cos(r)), 1.0]) + n_ * 0.2; wd = np.cross(n_, d); chain(B, p, d, wd, np.array([3.6, 2.2]) * k, np.array([1.1, 0.7]), np.array([3.0, 2.2]) * k, 0, 5, ("fur", "fur"))
    painted(c1); c1 = count()
    for sg, n in ((1, "L"), (-1, "R")):
        for nm, c, rx, ry, rz in ((f"legF{n}", (8.6, 26.5, -8.5), 4.6, 7.4, 6.4), (f"legH{n}", (8.4, 20.5, 26.0), 4.8, 8.2, 7.8)):
            for q in range(4):
                for m in range(3): p = X(sg, np.array(c) + [rx * (1 - 0.1 * abs(m - 1)), ry * (0.75 - 0.5 * q), rz * (m - 1) * 0.62]); k = float(rf.uniform(0.8, 1.1)); chain(BONES and nm, p, X(sg, (0.12, -0.75, 0.66)), (0, 0.66, 0.75), np.array([3.8, 2.3]) * k, np.array([1.1, 0.7]), np.array([3.2, 2.4]) * k, 0, 5, ("fur", "fur"))
    for q, (z, w, h, yc) in enumerate(((-17.5, 9.0, 7.0, 26.0), (-15.0, 10.4, 7.8, 26.6), (-12.5, 11.8, 8.6, 27.2))):               # a mane laid over the joint of neck and shoulder, so that the one runs into the other
        for sg in (1, -1):
            for j in range(8): r = math.radians(84 - 19 * j + float(rf.uniform(-5, 5)) + 9 * (q % 2)); n_ = np.array([sg * math.cos(r), math.sin(r), 0]); d = np.array([0, -0.2 * abs(math.cos(r)), 1.0]) + n_ * 0.34; k = float(rf.uniform(0.85, 1.2)); chain(B, np.array([sg * w * math.cos(r), yc + h * math.sin(r), z]), d, np.cross(n_, d), np.array([5.0, 3.0]) * k, np.array([1.2, 0.8]), np.array([4.2, 3.0]) * k, 0, 5, ("fur", "fur"))
    painted(c1, "leg")
    # the tail: leaves the rump low, sweeps out behind and to one side, and curls up into a hook no higher than the shoulders; narrow rings, a dark tip
    path = [(0, 24.5, 32), (0, 20, 38), (0, 13, 43), (0, 7.5, 49.5), (0, 7.5, 56.5), (0, 13.5, 60.5), (0, 20, 58.5), (0, 22.5, 53.5)]; P = D.spline(path, 25); parent = B; ring = ("fur", "fur", "dark", "fur", "fur", "fur", "dark", "dark", "fur", "fur", "dark", "fur", "fur", "dark", "dark", "fur", "fur", "dark", "fur", "dark", "dark", "fur", "dark", "dark"); rt = np.random.default_rng(5)
    for k in range(4):
        a, zz = (0, 7, 14, 19)[k], (7, 14, 19, 24)[k]; t = bone(f"tail{k}", parent, P[a]); rod(t, path, 24, (5.6, 3.4), (5.6, 3.4), (1, 0, 0), ring, a=a, z=zz, overlap=0.2); parent = t
        for i in range(a, zz):                                                  # (its fur stands off it in locks, laid toward the tip, each the colour of its ring)
            d = P[i + 1] - P[i]; d = d / np.linalg.norm(d); sd = np.array([1.0, 0, 0]); u2 = np.cross(d, sd); rr = 2.75 - 0.95 * i / 23
            for j in range(4): h = math.radians(90 * j + 45 * (i % 2) + float(rt.uniform(-12, 12))); o = sd * math.cos(h) + u2 * math.sin(h); g = float(rt.uniform(0.8, 1.15)); chain(t, (P[i] + P[i + 1]) / 2 + o * rr * 0.86, d + o * 0.3, np.cross(o, d), np.array([3.0, 1.7]) * g * (1 - 0.3 * i / 23), np.array([1.1, 0.7]), np.array([2.2, 1.7]) * g, 0, 5, (ring[i], ring[i]))
    return BONES

def animation():
    bones = {"head": {"rotation": ["math.sin(query.life_time * 90) * 2", "math.sin(query.life_time * 60) * 4", 0]}, "jaw": {"rotation": ["math.sin(query.life_time * 140) * 4", 0, 0]},
             "body": {"position": [0, "math.sin(query.life_time * 120) * 0.25", 0]}}
    for k in range(4): bones[f"tail{k}"] = {"rotation": [f"math.sin(query.life_time * 150 - {k * 50}) * 5", f"math.sin(query.life_time * 110 - {k * 60}) * 9", 0]}
    for n in "LR": bones[f"ear{n}"] = {"rotation": [0, 0, f"math.sin(query.life_time * 400) > 0.96 ? {'-' if n == 'R' else ''}12 : 0"]}
    # the pounce (백호의 도끼 ④ 천붕, tiger.js apex): gathered, then flung out long - forelegs reaching, claws spread, hind legs
    # thrown back, jaw wide, tail streaming up - and the forepaws raking down as it lands. (Bedrock x: minus swings a limb forward.)
    K = lambda *kv: {f"{t:.2f}": v for t, v in kv}
    # A leap in the round: coiled in the wound it comes out of; the hind legs drive and it is stretched out flat, one foreleg a
    # little ahead of the other, never the pair of them stiff together; it gathers in the air, turns a shoulder, reaches down.
    pounce = {"body": {"rotation": K((0, [-14, 0, 0]), (0.12, [-20, 0, 0]), (0.3, [-4, 4, 5]), (0.46, [14, 6, 9]), (0.6, [22, 4, 6])),
                       "position": K((0, [0, -6, 6]), (0.12, [0, -2, 2]), (0.3, [0, 0, 0]), (0.6, [0, 0, 0]))},
              "neck": {"rotation": K((0, [16, 0, 0]), (0.12, [10, 0, 0]), (0.3, [-4, 0, 0]), (0.6, [-14, 0, 0]))},
              "head": {"rotation": K((0, [14, 0, 0]), (0.12, [4, 0, 0]), (0.3, [-8, -4, -4]), (0.6, [-10, -5, -6]))},
              "jaw": {"rotation": K((0, [0, 0, 0]), (0.16, [20, 0, 0]), (0.36, [32, 0, 0]), (0.6, [36, 0, 0]))}}
    for k in range(4): pounce[f"tail{k}"] = {"rotation": K((0, [-12 + 4 * k, 0, 0]), (0.14 + 0.03 * k, [26 - 9 * k, 8, 0]), (0.36 + 0.04 * k, [12 - 10 * k, -10, 0]), (0.6, [18 - 12 * k, 6, 0]))}
    for n, lag, r in (("R", 0.0, 1.0), ("L", 0.05, 0.78)):                             # (the right forepaw leads: it is the one that strikes)
        pounce[f"legF{n}"] = {"rotation": K((0, [34, 0, 0]), (0.12 + lag, [-30 * r, 0, 0]), (0.28 + lag, [-84 * r, 0, 0]), (0.46, [-96 * r, 0, 0]), (0.6, [-78 * r, 0, 0]))}
        pounce[f"shinF{n}"] = {"rotation": K((0, [-58, 0, 0]), (0.12 + lag, [-46, 0, 0]), (0.28 + lag, [-6, 0, 0]), (0.46, [-26 if n == "R" else -12, 0, 0]), (0.6, [4, 0, 0]))}
        pounce[f"pawF{n}"] = {"rotation": K((0, [26, 0, 0]), (0.14 + lag, [34, 0, 0]), (0.3 + lag, [-20, 0, 0]), (0.6, [-38, 0, 0]))}
        pounce[f"legH{n}"] = {"rotation": K((0, [-46, 0, 0]), (0.14 + lag, [30, 0, 0]), (0.28 + lag, [62 - 10 * lag / 0.05, 0, 0]), (0.46, [38, 0, 0]), (0.6, [-6 - 60 * lag, 0, 0]))}
        pounce[f"shinH{n}"] = {"rotation": K((0, [52, 0, 0]), (0.14 + lag, [6, 0, 0]), (0.28 + lag, [-8, 0, 0]), (0.46, [30, 0, 0]), (0.6, [38, 0, 0]))}
        pounce[f"footH{n}"] = {"rotation": K((0, [-34, 0, 0]), (0.14 + lag, [18, 0, 0]), (0.28 + lag, [34, 0, 0]), (0.6, [-14, 0, 0]))}
    # where it lands (bw:pose 2): the fall taken in the shoulders, the right paw flung up and raked down across, the weight
    # rolling after it; then it lifts its head and roars, and stands over them
    strike = {"body": {"rotation": K((0, [20, 0, 0]), (0.08, [12, 0, 0]), (0.24, [-24, 12, 6]), (0.36, [16, -14, -8]), (0.5, [14, -12, -6]), (0.72, [-6, 0, 0]), (1.25, [-8, 0, 0]), (1.5, [0, 0, 0])),
                       "position": K((0, [0, 0, 0]), (0.08, [0, -5, 0]), (0.24, [0, 3, 0]), (0.36, [0, -5, -5]), (0.5, [0, -5, -5]), (0.72, [0, -1, 0]), (1.5, [0, 0, 0]))},
              "neck": {"rotation": K((0, [-14, 0, 0]), (0.24, [6, -8, 0]), (0.36, [-12, 10, 0]), (0.5, [-10, 8, 0]), (0.72, [-20, 0, 0]), (1.25, [-24, 0, 0]), (1.5, [0, 0, 0]))},
              "head": {"rotation": K((0, [-8, 0, 0]), (0.24, [10, -10, 0]), (0.36, [0, 10, 4]), (0.5, [4, 6, 4]), (0.72, [-18, 0, 0]), (0.85, [-22, 6, 0]), (1.0, [-20, -6, 0]), (1.25, [-22, 4, 0]), (1.5, [0, 0, 0]))},
              "jaw": {"rotation": K((0, [36, 0, 0]), (0.24, [22, 0, 0]), (0.36, [34, 0, 0]), (0.5, [8, 0, 0]), (0.72, [40, 0, 0]), (1.25, [38, 0, 0]), (1.5, [2, 0, 0]))},
              "legFR": {"rotation": K((0, [-60, 0, 0]), (0.08, [-20, 0, 0]), (0.24, [-120, 0, 22]), (0.36, [-34, 0, -22]), (0.5, [-26, 0, -20]), (0.72, [0, 0, 0]), (1.5, [0, 0, 0]))},
              "shinFR": {"rotation": K((0, [0, 0, 0]), (0.24, [-44, 0, 0]), (0.36, [6, 0, 0]), (0.5, [2, 0, 0]), (0.72, [0, 0, 0]))}, "pawFR": {"rotation": K((0, [-30, 0, 0]), (0.24, [-44, 0, 0]), (0.36, [18, 0, 0]), (0.72, [0, 0, 0]))},
              "legFL": {"rotation": K((0, [-52, 0, 0]), (0.08, [-14, 0, 0]), (0.24, [22, 0, 0]), (0.36, [-16, 0, 0]), (0.5, [-14, 0, 0]), (0.72, [6, 0, 0]), (1.5, [0, 0, 0]))}, "shinFL": {"rotation": K((0, [0, 0, 0]), (0.08, [-18, 0, 0]), (0.24, [2, 0, 0]), (0.36, [-10, 0, 0]), (0.72, [0, 0, 0]))}}
    for n, lag in (("R", 0.0), ("L", 0.04)):
        strike[f"legH{n}"] = {"rotation": K((0, [-6, 0, 0]), (0.08 + lag, [-30, 0, 0]), (0.24 + lag, [22, 0, 0]), (0.36 + lag, [-20, 0, 0]), (0.72, [6, 0, 0]), (1.5, [0, 0, 0]))}
        strike[f"shinH{n}"] = {"rotation": K((0, [38, 0, 0]), (0.08 + lag, [34, 0, 0]), (0.24 + lag, [0, 0, 0]), (0.36 + lag, [26, 0, 0]), (0.72, [0, 0, 0]))}
        strike[f"footH{n}"] = {"rotation": K((0, [-14, 0, 0]), (0.08 + lag, [-14, 0, 0]), (0.24 + lag, [2, 0, 0]), (0.36 + lag, [-20, 0, 0]), (0.72, [0, 0, 0]))}
    for k in range(4): strike[f"tail{k}"] = {"rotation": K((0, [18 - 12 * k, 0, 0]), (0.2 + 0.03 * k, [-6, 18, 0]), (0.38 + 0.03 * k, [8, -22, 0]), (0.72, [22 - 6 * k, 10, 0]), (1.1, [20 - 6 * k, -12, 0]), (1.5, [0, 0, 0]))}
    return {"format_version": "1.8.0", "animations": {"animation.bw.white_tiger.idle": {"loop": True, "bones": bones},
                                                       "animation.bw.white_tiger.pounce": {"animation_length": 0.6, "loop": "hold_on_last_frame", "bones": pounce},
                                                       "animation.bw.white_tiger.strike": {"animation_length": 1.5, "loop": "hold_on_last_frame", "bones": strike}}}

def coat_face(tex, q, face, pack):
    """Paints one face of a coated cuboid into a tile of its own: fur at that face's brightness, with the stripes that cross it."""
    if face[0] == "south": return face                                 # (the ends of a slice are hidden, or plain fur)
    name, (u, v, fw, fh), nl = face; tw, th = int(math.ceil(fw * 2)), int(math.ceil(fh * 2)); level = (int(v) % 256) // D.SW
    if pack[0] + tw > D.TEX_W: pack[0], pack[1], pack[2] = 330, pack[1] + pack[2], 0
    assert pack[1] + th <= 2048, "the tiger's coat does not fit its texture"
    x0, y0 = pack[0], pack[1]; pack[0] += tw; pack[2] = max(pack[2], th)
    c = np.array(D.CORN[name], float) * q["s"] / 2; a = (np.arange(tw) + 0.5)[None, :, None] / tw; b = (np.arange(th) + 0.5)[:, None, None] / th
    loc = c[0] + (c[1] - c[0]) * a + (c[3] - c[0]) * b; pos = q["c"] + loc @ q["F"].T
    k = 1 - (1 - D.SHADES[level]) * 0.4; fur = np.array(FUR) * np.array([k ** 1.15, k ** 1.45, k ** 0.55]); tile = np.zeros((th, tw, 4), np.uint8); tile[..., :3] = fur; tile[..., 3] = 255
    head = q["coat"] == "head"
    if name == "up": tile[..., :3] = np.clip(np.array((253, 251, 255)) * k ** 0.6, 0, 255)
    if head:                                                                             # the head darkens under the cheeks and the jaw
        yh = pos[..., 1] - LIFT - 5.0; g = np.clip((9.5 - yh) / 6.0, 0, 1) * 0.5
        tile[..., :3] = (tile[..., :3] * (1 - g[..., None]) + np.array(SHADE) * (k ** 1.2) * g[..., None]).astype(np.uint8)
    if not head:                                                                         # the flanks darken towards the belly, and the inner faces of the legs are in shade
        yb = (pos[..., 1] - LIFT) - COAT["bot"](np.clip(pos[..., 2], -14, 34)); g = np.clip((4.5 - yb) / 7.0, 0, 1) * 0.55
        if name == "down": g = np.maximum(g, 0.6)
        tile[..., :3] = (tile[..., :3] * (1 - g[..., None]) + np.array(SHADE) * (k ** 1.2) * g[..., None]).astype(np.uint8)
    low = (not head) & ((pos[..., 1] - LIFT) < COAT["bot"](np.clip(pos[..., 2], -14, 34)) + 1.6) & ((pos[..., 1] - LIFT) > COAT["bot"](np.clip(pos[..., 2], -14, 34)) - 1.2) & (np.abs(pos[..., 0]) < COAT["wid"](np.clip(pos[..., 2], -14, 34)) * 0.5 + 0.3); tile[low, :3] = (np.array(SHADE) * np.array([k ** 1.15, k ** 1.45, k ** 0.55])).astype(np.uint8)    # lavender along the belly
    dark = head_marks(pos, name == "north") if head else striped(pos)
    if name == "north" and not head and q["c"][2] < -6:                                  # the faces that look forward on the neck, chest and shoulders: bars carrying on from the cheek's
        ax = np.abs(pos[..., 0]); yy = pos[..., 1] - LIFT; v = (yy + ax * 0.45 + 0.6 * np.sin(ax * 0.7)) / 3.7; fr = v - np.floor(v)
        dark = (fr < 0.34 * (0.55 + 0.45 * np.sin(np.clip(ax / 11.0, 0, 1) * np.pi))) & (ax > 1.5) & (yy > COAT["bot"](-10.0) + 3.0)
    tile[dark, :3] = DARK
    tex[y0:y0 + th, x0:x0 + tw] = tile
    return (name, (x0, y0, tw, th), nl)

def build():
    with _as_tiger():
        assemble(); tex = D.texture(); rest = D._rest(); bones = []; n = 0; pack = [330, 0, 0]
        for name, b in BONES.items():
            d = {"name": name, "pivot": [round(float(v), 3) for v in b["pivot"]]}
            if b["parent"]: d["parent"] = b["parent"]
            if any(b["rot"]): d["rotation"] = list(b["rot"])
            cubes = []
            for q in b["cubes"]:
                n += 1; q["faces"] = D.faces(q, rest[name], n); r = D.euler(q["F"])
                if q.get("coat"): q["faces"] = [coat_face(tex, q, f, pack) for f in q["faces"]]
                e = {"origin": [round(float(v), 3) for v in q["c"] - q["s"] / 2], "size": [round(float(v), 3) for v in q["s"]], "uv": {nm: {"uv": [u, v], "uv_size": [fw, fh]} for nm, (u, v, fw, fh), _ in q["faces"]}}
                if any(abs(v) > 0.01 for v in r): e["pivot"] = [round(float(v), 3) for v in q["c"]]; e["rotation"] = r
                cubes.append(e)
            if cubes: d["cubes"] = cubes
            bones.append(d)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.bw.white_tiger", "texture_width": 1024, "texture_height": 2048,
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
    tex, _, _ = build(); V, UV, Q = D.posed({}); mid = np.array([0.0, 15.0, 12.0])
    a = D.render(V, UV, Q, tex, 135, 12, 9.0, (1000, 560), mid); b = D.render(V, UV, Q, tex, 90, 2, 9.0, (1000, 560), mid)
    c = D.render(V, UV, Q, tex, 168, 6, 17, (1000, 560), np.array([0.0, 24.0, -26.0])); d = D.render(V, UV, Q, tex, 90, 80, 9.0, (1000, 560), mid)
    out = Image.new("RGB", (2000, 1120), (10, 16, 36)); out.paste(a, (0, 0)); out.paste(b, (1000, 0)); out.paste(c, (0, 560)); out.paste(d, (1000, 560)); out.save(path)

if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "white_tiger_preview.png"); print(build.cubes, "cubes,", len(BONES), "bones")
