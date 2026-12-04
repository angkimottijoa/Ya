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
    ("c0", 0.62, 0.42, 0.05, 0.97, 0.85),
    ("c1", 0.0, 0.5, 0.0, 1.0, 1.0),
    ("c2", -0.78, 0.4, 0.03, 0.93, 0.8),
]
WMAX = 0.28                                  # (the widest a tear opens, blocks)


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
SW, SH = 512, 64
CHAR, STEEL, SILVER, PALE, ICE, WHITE, INK = (30, 32, 48), (98, 112, 142), (200, 210, 228), (232, 240, 252), (140, 210, 255), (255, 255, 255), (4, 6, 16)


def strip(name, seed=0, frame_=3):
    """The tear painted along its strip. Frames as the stroke: fresh and white-hot (0-2), wide open (3), closing (4-6)."""
    import waterstyle
    j = [c[0] for c in CLAWS].index(name); rnd = random.Random(40 + 7 * j + seed)
    cv = waterstyle.Canvas(SW, SH); xx, yy = cv.xx, cv.yy; img = cv.img
    def put(m, col, lv=None):
        img[m, :3] = col; img[m, 3] = 255
        if lv is not None: cv.level[m] = lv
    s = xx / (SW - 1); c = (SH - 1) / 2
    SWD = [0.6, 0.9, 1.0, 1.1, 0.9, 0.7, 0.5][frame_]; LINE = [1.0, 1.0, 0.9, 0.55, 0.3, 0.1, 0.0][frame_]
    prof = (np.clip(s / 0.3, 0, 1) ** 0.5) * (np.clip((1 - s) / 0.7, 0, 1) ** 1.2)
    hw = (SH / 2 - 5) * SWD * prof
    d = yy - c - 1.2 * np.sin(s * 23 + j)                                                  # (+ down the strip: the lower lip)
    teeth = 1 + 0.32 * (np.abs(np.sin(s * (95 + 13 * j) + j)) ** 3) * (d < 0) + 0.2 * (np.abs(np.sin(s * (52 + 9 * j) + 2 * j)) ** 5) * (d > 0)   # (torn: teeth on the upper lip, flaps on the lower)
    g = -d / np.maximum(hw * teeth, 1e-4)                                                  # (+1 the upper, lit lip)
    m = (np.abs(g) <= 1) & (hw > 0.5)
    put(m & (g < -0.4), STEEL, 1); put(m & (g >= -0.4) & (g < 0.5), SILVER, 2); put(m & (g >= 0.5), PALE, 3)
    put(m & (np.abs(g + 0.08) < 0.34) & (prof > 0.22), CHAR, 0); put(m & (np.abs(g + 0.08) < 0.1) & (prof > 0.5), INK, 0)
    put(m & (g > 0.8) & (s > 0.05), ICE, 4)
    if LINE > 0: put(m & (np.abs(d) < 1.6 * LINE * (0.5 + prof)) & (s > 0.02) & (s < 0.98), WHITE, 9)
    for q in range(3):                                                                     # white speed lines
        ua = rnd.uniform(0.08, 0.3); ub = ua + rnd.uniform(0.35, 0.55); o = rnd.uniform(-0.5, 0.5)
        v = np.clip((s - ua) / (ub - ua), 0, 1)
        put(m & (s > ua) & (s < ub) & (np.abs(-g - o) * hw < 0.6 * np.sin(np.pi * v) ** 0.5 + 0.2), WHITE, 9)
    cv.body = m
    out = cv.finish()
    out[:2, :, 3] = 0; out[-2:, :, 3] = 0
    return out


def _sample(name, img, n=420, k=40):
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
                pts.append(path(name, s) + A * (0.5 - v) * 2 * (WMAX / 2 + 0.06) * 1.05)
            quads.append((np.array(pts), tuple(int(x) for x in col[:3])))
    return quads


def preview(out, frame_=3):
    quads = []
    for name, *_ in CLAWS: quads += _sample(name, strip(name, frame_=frame_))
    views = [("front", np.array([0, 0, 1.0]), np.array([0, 1.0, 0])), ("top", np.array([0, -1.0, 0]), np.array([0, 0, 1.0])),
             ("side", np.array([-0.55, -0.45, 0.7]), np.array([0, 1.0, 0]))]
    W_, H_ = 520, 420; sheet = Image.new("RGB", (W_ * len(views), H_ + 30), (70, 80, 90)); dr_ = ImageDraw.Draw(sheet)
    for k, (label, look, up) in enumerate(views):
        f = look / np.linalg.norm(look); r = np.cross(up, f); r /= np.linalg.norm(r); u = np.cross(f, r)
        if label == "top": r = np.array([1.0, 0, 0]); u = np.array([0, 0, 1.0])            # (seen from above: right is right, away is up)
        im = Image.new("RGB", (W_, H_), (70, 80, 90)); d = ImageDraw.Draw(im)
        sc = 110; cx, cy = W_ / 2, H_ / 2
        order = sorted(quads, key=lambda q: -(q[0].mean(0) @ f))
        for pts, col in order:
            d.polygon([(cx + (p @ r) * sc, cy - (p @ u) * sc) for p in pts], fill=col)
        sheet.paste(im, (k * W_, 30)); dr_.text((k * W_ + 10, 8), {"front": "front (as the onlooker sees it)", "top": "from above (they stand below)", "side": "from the left, above"}[label], fill=(255, 255, 255))
    sheet.save(out)


if __name__ == "__main__":
    preview(sys.argv[1] if len(sys.argv) > 1 else "tiger_claw_preview.png")
