"""The White Tiger's claw marks: three gashes a great paw tears through the air, as solid ribbons in 3D.

From the front they read as three tears one above another, nearly level, running down a little to the right (the
owner's front sketch); from above each one bends round toward the onlooker - a little hook where it starts, on nearly
flat, then bending harder and harder until it comes almost straight at them (the owner's top sketch): the paw raked
round whatever it struck. Painted as the Azure cut is painted - flat bands, a darker line where one band meets the next,
a black ink outline, a white-hot line down each while it is fresh, a lit edge, thin white speed lines - in the tiger's
colours: white, silver, steel, charcoal in the depth of each tear, ice blue on the lit edge.

    python3 tools/tigerclaw.py out.png      # a preview: front, top, and from the side
"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# local space, blocks: x to the right, y up, z away from the onlooker (they stand at -z, looking on along +z)
SPAN = 3.4                                   # (how wide the rake is, left to right)
TOP = [(0.02, 0.10), (0.06, 0.02), (0.2, 0.0), (0.36, 0.0), (0.52, 0.05), (0.68, 0.16), (0.82, 0.3), (0.92, 0.46), (0.96, 0.62), (0.95, 0.7)]   # (the top sketch: across, toward the onlooker)
CLAWS = [  # (name, height at its start, how far it falls over its length, start along, end along, width)
    ("c0", 0.58, 0.44, 0.03, 0.97, 0.88),           # (one paw: the three run side by side, evenly spaced, the same bend)
    ("c1", 0.0, 0.46, 0.0, 1.0, 1.0),
    ("c2", -0.58, 0.44, 0.04, 0.95, 0.85),
]
WMAX = 0.34                                  # (the widest a tear opens, blocks)


def _cr(P, n):
    """Catmull-Rom through the points, n samples a span."""
    P = np.asarray(P, float); P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]]); out = []
    for q in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[q - 1], P[q], P[q + 1], P[q + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return np.array(out)


_TOPC = _cr(TOP, 16)
_TL = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_TOPC, axis=0), axis=1))]); _TL /= _TL[-1]


def path(name, s):
    """Claw `name` at s (0 its start, 1 its end): where its middle is."""
    _, y0, fall, a, b, _ = [c for c in CLAWS if c[0] == name][0]
    u = a + (b - a) * s
    p = np.array([np.interp(u, _TL, _TOPC[:, 0]), np.interp(u, _TL, _TOPC[:, 1])])
    x, z = (p[0] - 0.5) * SPAN, -(p[1] - 0.3) * SPAN
    y = y0 - fall * s + 0.04 * math.sin(s * 7 + y0 * 3)
    return np.array([x, y, z])


def frame(name, s):
    """(across, normal, along) at s: across runs up the tear (its width is upright), the face looks out at the onlooker's side."""
    e = 1e-3; T = path(name, min(1, s + e)) - path(name, max(0, s - e)); T /= np.linalg.norm(T)
    A = np.array([0.0, 1.0, 0.0]); A -= (A @ T) * T; A /= np.linalg.norm(A)
    N = np.cross(T, A)
    if N[2] > 0: N = -N                                                       # (facing the onlooker)
    return A, N, T


def width(name, s):
    """Half the tear's width at s: stabbed in at a point, widest a third along, dragged out to a long point."""
    wk = [c for c in CLAWS if c[0] == name][0][5]
    return WMAX / 2 * wk * (min(s / 0.3, 1) ** 0.5) * (min((1 - s) / 0.7, 1) ** 1.2)


# the painting: one strip per claw, its length along x, its width down y (the middle of the strip the middle of the tear)
SW, SH = 640, 112
GASH = 64                                    # (the tear's own band of the strip, px; the rest is for the speed lines)
CHAR, STEEL, SILVER, PALE, ICE, WHITE, INK = (30, 32, 48), (98, 112, 142), (200, 210, 228), (232, 240, 252), (140, 210, 255), (255, 255, 255), (4, 6, 16)


def strip(name, seed=0, frame_=3):
    """The tear painted along its strip (the strip wider than the tear: speed lines run past it above and below).
    Torn, not drawn: its lips ragged and uneven (noise, not a saw), the upper one lit and white-hot, the lower in shade
    with flaps of it peeling; inside it, the dark of the opening, nearly black down its depth; it bites in at a hard
    point, opens widest a third along, and its tail frays into two or three thinner scratches running on apart. Frames:
    fresh and white-hot (0-2), wide open (3), closing (4-6)."""
    import waterstyle
    from waterstyle import _noise
    j = [c[0] for c in CLAWS].index(name); rnd = random.Random(40 + 7 * j + seed)
    cv = waterstyle.Canvas(SW, SH); xx, yy = cv.xx, cv.yy; img = cv.img
    def put(m, col, lv=None):
        img[m, :3] = col; img[m, 3] = 255
        if lv is not None: cv.level[m] = lv
    s = xx / (SW - 1); c = (SH - 1) / 2; GW = GASH / 2
    SWD = [0.6, 0.9, 1.0, 1.1, 0.95, 0.75, 0.5][frame_]; LINE = [1.0, 1.0, 0.9, 0.55, 0.3, 0.1, 0.0][frame_]
    wob = (_noise(s * 9, j * 3.1, 11 + j) - 0.5) * 6 + 2.0 * np.sin(s * 5 + j)               # (the tear wanders, as a claw drags)
    pk = [0.3, 0.26, 0.36][j]
    prof = (np.clip(s / pk, 0, 1) ** 0.75) * (np.clip((1 - s) / (1 - pk), 0, 1) ** 1.05) * (1 + 0.22 * (_noise(s * 14, j, 21) - 0.5))
    hw = (GW - 2) * SWD * prof * [0.9, 1.0, 0.82][j]
    d = yy - c - wob                                                                        # (+ down: the lower lip)
    ragU = 1 + 0.55 * (_noise(s * 60, 0.5 + j, 31 + j) - 0.35) ** 2 * 4 * (_noise(s * 160, 2 + j, 41) > 0.35)    # (the upper lip torn ragged)
    ragL = 1 + 0.35 * (_noise(s * 40, 3 + j, 51 + j) - 0.4) * 2
    g = -d / np.maximum(hw * np.where(d < 0, ragU, ragL), 1e-4)                             # (+1 the upper, lit lip)
    main = (np.abs(g) <= 1) & (hw > 0.5)
    # the tail fraying: past three quarters along, it splits into thinner scratches running on apart
    fray = np.zeros(xx.shape, bool)
    for q, (off, ln) in enumerate([(-1.0, 1.0), (0.9, 0.85), (0.15, 0.7)][: 2 + (j == 1)]):
        v = np.clip((s - 0.62) / (0.38 * ln), 0, 1); on = (s > 0.62) & (v < 1)
        cq = c + wob + off * (GW * 0.55) * v ** 1.3; wq = (GW * 0.16) * (1 - v) ** 1.2 * SWD + 0.3
        fray |= on & (np.abs(yy - cq) < wq)
    m = main | fray
    put(m, STEEL, 1); put(m & (g >= -0.4) & (g < 0.55), SILVER, 2); put(m & (g >= 0.55) & main, PALE, 3)
    depth = main & (np.abs(g + 0.1) < 0.42) & (prof > 0.2); put(depth, CHAR, 0)            # (the opening: dark)
    put(main & (np.abs(g + 0.1) < 0.2) & (prof > 0.38), INK, 0)                             # (and black down its depth)
    put(main & (g > 0.78) & (s > 0.03), ICE, 4)                                             # (the lit lip's edge)
    put(main & (g > 0.6) & (g <= 0.78) & (prof > 0.3), WHITE, 9)                            # (white-hot along the lit lip)
    put(fray & (np.abs(yy - c - wob) < 99) & ~main, PALE, 3)
    for q in range(5):                                                                       # flaps peeling off the lower lip
        sq = rnd.uniform(0.12, 0.6); L = rnd.uniform(6, 12); at = int(sq * (SW - 1))
        base_y = c + float(wob[0, at]) + float(hw[0, at]) * 0.95
        al = (xx - at) / L; pe = (yy - base_y) / 4.0
        flap = (al > 0) & (al < 1) & (pe > 0) & (pe < (1 - al) * 1.2) & (s < 0.95); put(flap & ~m, STEEL, 1); m |= flap
    if LINE > 0:                                                                            # white-hot down the middle while fresh
        put(main & (np.abs(d + 0.15 * hw) < 1.4 * LINE * (0.4 + prof)) & (s > 0.02) & (s < 0.96), WHITE, 9)
    cv.body = m
    out = cv.finish()
    # speed lines: thin white and ice streaks running past the tear, before and after it, above and below - not outlined
    sp = np.zeros(xx.shape, bool); spi = np.zeros(xx.shape, bool)
    for q in range(4):
        side = [-1, 1, -1, 1][q]; y0 = c + side * rnd.uniform(GW * 0.75, GW * 1.15); ua = rnd.uniform(-0.05, 0.12); ub = ua + rnd.uniform(0.3, 0.5)
        v = np.clip((s - ua) / (ub - ua), 0, 1); w = 0.9 * np.sin(np.pi * v) ** 0.6 + 0.15
        line = (s > ua) & (s < ub) & (np.abs(yy - y0 - wob * 0.6) < w)
        (sp if q % 3 else spi)[...] |= line
    vis = out[..., 3] == 0
    out[sp & vis, :3] = WHITE; out[sp & vis, 3] = 255 * min(1.0, 0.4 + LINE)
    out[spi & vis, :3] = ICE; out[spi & vis, 3] = 255 * min(1.0, 0.4 + LINE)
    out[:1, :, 3] = 0; out[-1:, :, 3] = 0
    return out


def _sample(name, img, n=520, k=70):
    """The ribbon as little quads: (corners in 3D, colour) for each painted texel cell."""
    quads = []
    for i in range(n):
        s0, s1 = i / n, (i + 1) / n
        for q in range(k):
            v0, v1 = q / k, (q + 1) / k
            px = int((s0 + s1) / 2 * (SW - 1)); py = int((v0 + v1) / 2 * (SH - 1)); col = img[py, px]
            if col[3] == 0: continue
            pts = []
            for (s, v) in ((s0, v0), (s1, v0), (s1, v1), (s0, v1)):
                A, N, T = frame(name, s); h = WMAX / 2 * 1.1 * [c for c in CLAWS if c[0] == name][0][5] * 1.0
                pts.append(path(name, s) + A * (0.5 - v) * 2 * (WMAX / 2 + 0.03) * SH / GASH)
            quads.append((np.array(pts), tuple(int(x) for x in col[:3])))
    return quads


def preview(out, frame_=3, sc=110, W_=520, H_=420):
    quads = []
    for name, *_ in CLAWS: quads += _sample(name, strip(name, frame_=frame_))
    views = [("front", np.array([0, 0, 1.0]), np.array([0, 1.0, 0])), ("top", np.array([0, -1.0, 0]), np.array([0, 0, 1.0])),
             ("side", np.array([-0.55, -0.45, 0.7]), np.array([0, 1.0, 0]))]
    sheet = Image.new("RGB", (W_ * len(views), H_ + 30), (70, 80, 90)); dr_ = ImageDraw.Draw(sheet)
    for k, (label, look, up) in enumerate(views):
        f = look / np.linalg.norm(look); r = np.cross(up, f); r /= np.linalg.norm(r); u = np.cross(f, r)
        if label == "top": r = np.array([1.0, 0, 0]); u = np.array([0, 0, 1.0])            # (seen from above: right is right, away is up)
        im = Image.new("RGB", (W_, H_), (70, 80, 90)); d = ImageDraw.Draw(im)
        cx, cy = W_ / 2, H_ / 2
        order = sorted(quads, key=lambda q: -(q[0].mean(0) @ f))
        for pts, col in order:
            d.polygon([(cx + (p @ r) * sc, cy - (p @ u) * sc) for p in pts], fill=col)
        sheet.paste(im, (k * W_, 30)); dr_.text((k * W_ + 10, 8), {"front": "front (as the onlooker sees it)", "top": "from above (they stand below)", "side": "from the left, above"}[label], fill=(255, 255, 255))
    sheet.save(out)


if __name__ == "__main__":
    preview(sys.argv[1] if len(sys.argv) > 1 else "tiger_claw_preview.png")


# ---- in game: bw:tiger_claw, the three tears as ribbons that a paw rakes in, open, close and wipe away -------------------
ROLL_SIGN = -1                                 # (bw:roll is counter-clockwise as the player sees it; the model's x runs to its left)
FX = np.array([-1.0, 1.0, -1.0])              # (model space: x to the model's left, z to its back - seen in game: +z drew the bend away from the player)
K, M = 32, 4                                   # (segments a claw - each its own bone, so each can appear in turn - and quads a segment)
PICK = list(range(6))                          # (the in-game frames, game_strip: white-hot, opening, open, settled, cracking, cracked)
FR_AT = [0.04, 0.09, 0.2, 0.5, 0.62]           # (when each next frame comes, s)
DELAY = {"c0": 0.015, "c1": 0.0, "c2": 0.03}   # (the middle claw leads, the paw's outer claws a blink behind)
RK = 0.12                                      # (the swipe: how long a claw takes from its start to its end, s)
WIPE0, WIPE1 = 0.68, 0.2                       # (it shatters from its start, beginning at WIPE0, taking WIPE1 to reach its end)
END = 1.0
GW_, GH_ = 640, 80                             # (the in-game painting of one claw)
TW, TH = 480, 60                               # (and as it goes in the texture: three quarters of that)
HW = 0.3                                       # (the ribbon's half-width, blocks: the tear at its widest fills it)
CROSS = 0.55                                   # (the crossed card, lying across the upright one, so it reads from above too: its width, as a share)


def appear(name, s):
    """When the rake reaches s on claw `name` (fast as it bites, slowing as it drags round toward the onlooker)."""
    return DELAY[name] + RK * (1 - math.sqrt(max(0.0, 1 - s)))


def wipe(name, s):
    return DELAY[name] + WIPE0 + WIPE1 * s


def frame_at(t):
    return sum(t > x for x in FR_AT)


def half_w():
    return HW


def game_strip(name, f):
    """One claw's tear as it is drawn in game, frame f (0-5): a clean, bold, tapered gash - stabbed in at a needle point,
    widest a quarter along, drawn out to a long point, its tail splitting in two. White-hot all through as it is torn
    (0), then the dark of the opening shows down its middle (1-2) between a lit ice-white upper lip and a silver lower
    one; it settles (3), cracks across (4) and breaks into pieces (5), shattering away (the script throws the pieces)."""
    import waterstyle
    from waterstyle import _noise
    j = [c[0] for c in CLAWS].index(name); W, H = GW_, GH_
    cv = waterstyle.Canvas(W, H); xx, yy = cv.xx, cv.yy
    def fill(m, col, lv): cv.put(m, col); cv.level[m] = lv; cv.body |= m
    s = xx / (W - 1); c = (H - 1) / 2
    SWD = [0.55, 0.85, 1.0, 0.95, 0.92, 0.9][f]; SLIT = [0.0, 0.07, 0.13, 0.12, 0.12, 0.12][f]
    wob = 1.2 * np.sin(s * 4.5 + j) + (_noise(s * 7, j * 2.3, 61 + j) - 0.5) * 2
    pk = 0.26
    prof = np.clip(s / pk, 0, 1) ** 0.55 * np.clip((1 - s) / (1 - pk), 0, 1) ** 1.25
    hw = (H / 2 - 4) * SWD * prof
    d = yy - c - wob
    rag = 1 + 0.12 * (_noise(s * 50, 1 + j, 71 + j) - 0.5) * (d > 0)                          # (only the lower lip a little torn)
    g = -d / np.maximum(hw * rag, 1e-4)                                                     # (+1 the upper, lit lip; -1 the lower)
    main = (np.abs(g) <= 1) & (hw > 0.6)
    fray = np.zeros(xx.shape, bool)                                                         # (the tail splitting in two)
    for off in (-1, 1):
        v = np.clip((s - 0.7) / 0.3, 0, 1); cq = c + wob + off * (H * 0.16) * v ** 1.4; wq = (H * 0.05) * (1 - v) ** 1.1 * SWD + 0.4
        fray |= (s > 0.7) & (s < 0.995) & (np.abs(yy - cq) < wq)
    m = main | fray
    if f == 0:
        fill(m, WHITE, 9); fill(m & (g > 0.6), ICE, 4)
    else:
        fill(m, SILVER, 2); fill(fray & ~main, PALE, 3)
        fill(main & (g > -0.35), PALE, 3); fill(main & (g > 0.2), WHITE, 9); fill(main & (g > 0.78), ICE, 4)
        fill(main & (g < -0.7), STEEL, 1)
        if f <= 2: fill(main & (np.abs(g - 0.15) < 0.22), WHITE, 9)                           # (still glowing down the middle)
        sl = main & (np.abs(g + 0.05) < SLIT) & (prof > 0.18); fill(sl, CHAR, 0)
        fill(sl & (np.abs(g + 0.05) < SLIT * 0.45) & (prof > 0.4), INK, 0)
    if f >= 4:                                                                              # (cracks across it, then gaps: it is breaking)
        rnd = random.Random(90 + j); cr = np.zeros(xx.shape, bool)
        for q in range(9):
            x0 = rnd.uniform(0.06, 0.9) * W; tilt = rnd.uniform(-0.5, 0.5)
            cr |= np.abs(xx - x0 - tilt * (yy - c) - 1.5 * np.sin(yy * 0.7 + q)) < (0.8 if f == 4 else 2.6)
        if f == 4: fill(m & cr, CHAR, 0)
        else: cv.img[cr & m] = 0; cv.body &= ~cr; cv.level[cr] = -1
    out = cv.finish()
    out[:1, :, 3] = 0; out[-1:, :, 3] = 0
    return out


def atlas():
    """Six painted frames side by side (u), the three claws one under another (v)."""
    img = Image.new("RGBA", (TW * len(PICK), TH * len(CLAWS)), (0, 0, 0, 0))
    for fi, f in enumerate(PICK):
        for j, (name, *_) in enumerate(CLAWS):
            a = game_strip(name, f).clip(0, 255).astype(np.uint8)
            im = Image.fromarray(a, "RGBA")
            pre = np.asarray(im).astype(float); pre[..., :3] *= pre[..., 3:] / 255          # (scaled premultiplied, so no dark fringes)
            sm = np.asarray(Image.fromarray(pre.clip(0, 255).astype(np.uint8), "RGBA").resize((TW, TH), Image.BOX)).astype(float)
            al = sm[..., 3:]; sm[..., :3] = np.where(al > 0, sm[..., :3] * 255 / np.maximum(al, 1), 0)
            sm[..., 3] = np.where(al[..., 0] >= 110, 255, 0)                                  # (alpha-tested: in or out)
            img.paste(Image.fromarray(sm.clip(0, 255).astype(np.uint8), "RGBA"), (fi * TW, j * TH))
    return img


def geometry():
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "tilt", "parent": "root", "pivot": [0, 0, 0]}]; W_, H_ = TW * len(PICK), TH * len(CLAWS); hw = half_w()
    for j, (name, *_) in enumerate(CLAWS):
        vt, vb = 1 - j * TH / H_, 1 - (j + 1) * TH / H_                                      # (normalised v counts up from the bottom)
        for k in range(K):
            pos, nor, uvs, polys = [], [], [], []
            for q in range(M + 1):
                s = (k + q / M) / K; A, N, T = frame(name, s); c = path(name, s)
                for card, (X, Y) in enumerate(((A, N), (N, A))):                             # (the upright card, and one lying across it)
                    w_ = hw * (1 if card == 0 else CROSS)
                    for side, vv in ((1, vt), (-1, vb)):
                        pos.append([round(x, 3) for x in (c + X * side * w_) * 16 * FX]); uvs.append([round(s / len(PICK), 5), round(vv, 5)])
                    nor.append([round(x, 4) for x in Y * FX]); nor.append([round(x, 4) for x in -Y * FX])
            for q in range(M):
                for card in (0, 1):
                    a0, b0, a1, b1 = 4 * q + 2 * card, 4 * q + 2 * card + 1, 4 * q + 4 + 2 * card, 4 * q + 5 + 2 * card; n0, n1 = 4 * q + 2 * card, 4 * q + 2 * card + 1
                    polys.append([[a0, n0, a0], [b0, n0, b0], [b1, n0, b1], [a1, n0, a1]])
                    polys.append([[a1, n1, a1], [b1, n1, b1], [b0, n1, b0], [a0, n1, a0]])
            bones.append({"name": f"{name}_{k}", "parent": "tilt", "pivot": [round(x, 3) for x in path(name, k / K) * 16 * FX],
                          "poly_mesh": {"normalized_uvs": True, "positions": pos, "normals": nor, "uvs": uvs, "polys": polys}})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.tiger_claw", "texture_width": W_, "texture_height": H_,
                        "visible_bounds_width": 20, "visible_bounds_height": 16, "visible_bounds_offset": [0, 0, 0]}, "bones": bones}]}


def animation():
    bones = {}
    for name, *_ in CLAWS:
        for k in range(K):
            s = k / K; ta, tw = appear(name, s), wipe(name, (k + 1) / K)
            bones[f"{name}_{k}"] = {"scale": {"0.0": 0, f"{max(ta - 0.001, 0):.3f}": 0, f"{ta + 0.02:.3f}": 1, f"{tw:.3f}": 1, f"{tw + 0.04:.3f}": 0}}
    # the strike jars it: a hard jolt along the rake as it bites, settling
    bones["root"] = {"position": {"0.0": [0, 0, 0], "0.06": [0, 0, 0], "0.09": [-1.6, -0.8, 0], "0.13": [0.9, 0.4, 0], "0.18": [-0.35, -0.15, 0], "0.25": [0, 0, 0]}}
    # turned to the swipe's yaw; tilted about the line of sight by bw:roll (degrees, counter-clockwise as the player sees it:
    # model x is the model's left, so the bone turns the other way - ROLL_SIGN) and grown by bw:size (tiger.js)
    face = {"loop": True, "bones": {"root": {"rotation": [0, "query.property('bw:yaw') - query.body_y_rotation", 0]},
                                    "tilt": {"rotation": [0, 0, f"{ROLL_SIGN} * query.property('bw:roll')"],
                                             "scale": "query.property('bw:size')"}}}
    return {"format_version": "1.8.0", "animations": {"animation.bw.tiger_claw.rake": {"animation_length": END, "bones": bones},
                                                       "animation.bw.tiger_claw.face": face}}


def table():
    """For the script: each claw sampled along its length (right, up, forward, and the way it runs), and the timings."""
    out = {}
    for name, *_ in CLAWS:
        pts = []
        for i in range(17):
            s = i / 16; c = path(name, s); T = frame(name, s)[2]
            pts.append([round(float(x), 3) for x in (*c, *T)] + [round(appear(name, s), 3), round(wipe(name, s), 3), round(float(width(name, s)), 3)])
        out[name] = pts
    return out


def write(rp, bp, root=None):
    import json, tigerstyle
    with open(os.path.join(bp, "scripts", "tiger_data.js"), "w") as f_:
        f_.write("// Generated by tools/tigerclaw.py - the White Tiger's claw marks: each claw along its length as\n// [right, up, forward, run right, run up, run forward, rakes in at s, wiped at s, half-width], and how many of each piece.\n")
        f_.write("export const CLAW = " + json.dumps(table(), separators=(",", ":")) + ";\n")
        f_.write("export const PIECES = " + json.dumps({n: v[4] for n, v in tigerstyle.TIGER.items()}) + ";\n")
    geo, tex, anim = geometry(), atlas(), animation()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_tiger_claw.geo.json"), "w"))
    tex.save(os.path.join(rp, "textures", "entity", "bw_tiger_claw.png"))
    json.dump(anim, open(os.path.join(rp, "animations", "bw_tiger_claw.animation.json"), "w"))
    fr = "+".join(f"(query.life_time > {x})" for x in FR_AT)
    json.dump({"format_version": "1.8.0", "render_controllers": {"controller.render.bw.tiger_claw": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], "ignore_lighting": True,
        "uv_anim": {"offset": [f"({fr}) / {len(PICK)}", 0], "scale": [1, 1]}}}},
        open(os.path.join(rp, "render_controllers", "bw_tiger_claw.render_controllers.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:tiger_claw", "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/bw_tiger_claw"}, "geometry": {"default": "geometry.bw.tiger_claw"},
        "animations": {"rake": "animation.bw.tiger_claw.rake", "face": "animation.bw.tiger_claw.face"}, "scripts": {"animate": ["rake", "face"]},
        "render_controllers": ["controller.render.bw.tiger_claw"]}}}, open(os.path.join(rp, "entity", "bw_tiger_claw.entity.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:tiger_claw", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"bw:yaw": {"type": "float", "range": [-720.0, 720.0], "default": 0.0, "client_sync": True},
                                       "bw:roll": {"type": "float", "range": [-360.0, 360.0], "default": 0.0, "client_sync": True},
                                       "bw:size": {"type": "float", "range": [0.1, 6.0], "default": 1.0, "client_sync": True}}},
        "component_groups": {"bw:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["inanimate", "bw_effect"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:health": {"value": 1000, "max": 1000},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "breathes_lava": True, "breathes_solids": True, "suffocate_time": -1, "total_supply": 9999},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0}, "minecraft:fire_immune": {},
            "minecraft:timer": {"time": END + 0.4, "looping": False, "time_down_event": {"event": "bw:despawn"}}},
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "tiger_claw.json"), "w"), indent=1)
    if root:
        os.makedirs(root, exist_ok=True)
        json.dump(geo, open(os.path.join(root, "tiger_claw.geo.json"), "w")); tex.save(os.path.join(root, "bw_tiger_claw.png"))


def preview_anim(out, times=(0.02, 0.05, 0.08, 0.12, 0.2, 0.4, 0.6, 0.72, 0.8, 0.88), sc=110, W_=440, H_=330, eye=(0, 0.6, -3.0)):
    """The claw over time, as the one who struck sees it (a little above, from behind): a strip of moments."""
    tex = np.asarray(atlas()); hw = half_w(); n = 240
    sheet = Image.new("RGB", (W_ * 5, (H_ + 20) * 2), (70, 80, 90)); dr_ = ImageDraw.Draw(sheet)
    eye = np.array(eye, float); f = -eye / np.linalg.norm(eye); r = np.cross(np.array([0, 1.0, 0]), f); r /= np.linalg.norm(r); u = np.cross(f, r)
    for i, t in enumerate(times):
        im = Image.new("RGB", (W_, H_), (70, 80, 90)); d = ImageDraw.Draw(im); quads = []
        fi = frame_at(t)
        for j, (name, *_) in enumerate(CLAWS):
            for a in range(n):
                s0, s1 = a / n, (a + 1) / n; kk = min(K - 1, int(s0 * K))
                if t < appear(name, kk / K) or t > wipe(name, (kk + 1) / K) + 0.035: continue
                for q in range(0, TH, 2):
                    v0, v1 = q / TH, (q + 2) / TH
                    px = int(((s0 + s1) / 2 + fi) * TW); py = int(j * TH + (v0 + v1) / 2 * TH); col = tex[min(py, tex.shape[0] - 1), min(px, tex.shape[1] - 1)]
                    if col[3] == 0: continue
                    for card in (0, 1):
                        pts = [path(name, s) + frame(name, s)[card] * (1 - 2 * v) * hw * (1 if card == 0 else CROSS) for (s, v) in ((s0, v0), (s1, v0), (s1, v1), (s0, v1))]
                        quads.append((pts, tuple(int(x) for x in col[:3])))
        for pts, col in sorted(quads, key=lambda q: -(np.mean(q[0], 0) - eye) @ f):
            P = [((p - eye) @ r, (p - eye) @ u, (p - eye) @ f) for p in pts]
            d.polygon([(W_ / 2 + x / z * sc * 3, H_ / 2 - y / z * sc * 3) for x, y, z in P], fill=col)
        sheet.paste(im, ((i % 5) * W_, (i // 5) * (H_ + 20) + 20)); dr_.text(((i % 5) * W_ + 6, (i // 5) * (H_ + 20) + 4), f"{t:.2f}s", fill=(255, 255, 255))
    sheet.save(out)
