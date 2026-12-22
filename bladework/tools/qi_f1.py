"""Sword qi, repainted: blades of drifting things. A cut here is a stream - fine strands of light drawn out along the
blade's way - and riding it a flock of whatever the sword is made of: rose petals, crane feathers, lotus, cherry, butterflies,
leaves, paper, stone. They lie along the flow while the edge passes, then come loose one after another, turn over in the
air and scatter. Drawn on a straight strip (tools/qiwarp.py bends it round the swordsman), replacing the earlier painters.
"""
import math, random
import numpy as np
from qiart import *
from qiart import QI

W, H, N = 160, 64, 12
AY = 1.35                       # the bend draws the strip out along its length: across it everything is drawn that much taller


# ---------------------------------------------------------------- the stream
def stream(cv, t, seed, strands, core=(255, 255, 255), edge_col=None, y0=0.5, thick=0.34, die=0.45):
    """A crescent of strands: the outer edge sharp and bright, the inner side combed out into streaks. t 0..1 its life."""
    u = cv.xx / W; prof = np.sin(np.pi * np.clip(u, 0, 1) ** 0.86) ** 0.75
    y = cv.yy / H; top = y0 - thick * 0.42 * prof; v = (y - top) / (thick * prof + 1e-4)        # 0 the outer edge .. 1 the inner
    gone = np.clip((t - die) / (1 - die), 0, 1)
    comb = fbm(u * 5 - t * 1.6, v * 7 + seed, seed, 3); fine = noise(u * 9 - t * 3, v * 22 + seed, seed + 5)
    keep = np.clip(1.12 - v * 0.95 - (comb - 0.42) * 1.1, 0, 1) * (v > 0) * (v < 1) * (prof > 0.02)
    left = keep - gone * (0.55 + 0.9 * fine + 0.5 * (1 - u))
    a = np.clip(left * 4.5, 0, 1)
    k = np.clip(v + (fine - 0.5) * 0.5, 0, 0.999); idx = (k * len(strands)).astype(int)
    cv.over(a * (0.9 - 0.45 * v), np.asarray(strands, float)[np.clip(idx, 0, len(strands) - 1)])
    lines = np.clip((fine - 0.68) * 9, 0, 1) * a * (v < 0.85)
    cv.over(lines * 0.7, core)
    w = 0.05 + 0.03 * prof
    rim = np.clip((w - np.abs(v - w)) / w * 2.5, 0, 1) * (prof > 0.06) * np.clip(1.6 - gone * 3.2 - u * gone, 0, 1)
    cv.over(rim, core)
    if edge_col is not None:
        r2 = np.clip((w * 1.3 - np.abs(v - w * 3.2)) / w, 0, 1) * (prof > 0.06) * (1 - gone); cv.over(r2 * 0.8, edge_col)


# ---------------------------------------------------------------- one thing in it
def put(cv, x, y, ang, size, flip, shape, alpha=1.0, ink=None, inkw=0.55, ay=AY):
    """Paint shape(p, q) -> (inside > 0, colour) at x, y (units), turned by ang (degrees), size long; flip -1..1 its turning over."""
    S = cv.S; r = size * 0.75 + 2; x0, x1 = int(max(0, (x - r) * S)), int(min(cv.xx.shape[1], (x + r) * S)); y0, y1 = int(max(0, (y - r * ay) * S)), int(min(cv.xx.shape[0], (y + r * ay) * S))
    if x1 <= x0 or y1 <= y0 or alpha <= 0 or size < 0.8: return
    dx, dy = cv.xx[y0:y1, x0:x1] - x, (cv.yy[y0:y1, x0:x1] - y) / ay; a = math.radians(ang); c, s = math.cos(a), math.sin(a)
    f = flip if abs(flip) > 0.18 else math.copysign(0.18, flip or 1)
    p, q = (dx * c + dy * s) / (size / 2), (-dx * s + dy * c) / (size / 2) / f                      # p -1..1 along it, q across
    d, col = shape(p, q); d = np.minimum(d, 1.0 - np.abs(p))
    px = size / 2 * S * min(1, abs(f) + 0.25)
    cov = np.clip(d * px + 0.5, 0, 1) * alpha
    if f < 0: col = np.asarray(col, float) * 0.78                                                   # its other face, in shadow
    ys, xs = slice(y0, y1), slice(x0, x1)
    def over(al, cl):
        na = al + cv.a[ys, xs] * (1 - al); w = np.where(na > 1e-6, al / np.maximum(na, 1e-6), 0)[..., None]
        cv.rgb[ys, xs] = cv.rgb[ys, xs] * (1 - w) + np.broadcast_to(np.asarray(cl, float), cv.rgb[ys, xs].shape) * w; cv.a[ys, xs] = na
    if ink is not None: over(np.clip((d + inkw * 2 / size) * px + 0.5, 0, 1) * alpha * 0.85, ink)
    over(cov, col)


def ramp(t, *cols):
    t = np.clip(t, 0, 0.9999) * (len(cols) - 1); i = t.astype(int); f = (t - i)[..., None]; c = np.asarray(cols, float)
    return c[i] * (1 - f) + c[np.minimum(i + 1, len(cols) - 1)] * f


def rose(cols, rim, notch=0.10):
    """A broad petal, its lip curled over and caught by the light."""
    def f(p, q):
        w = 0.74 * np.sqrt(np.clip(1 - np.clip((p - 0.18) / 0.84, -1.5, 1) ** 2, 0, 1)) * np.clip((p + 1.02) * 1.15, 0, 1) ** 0.55
        lip = 0.92 - notch * np.exp(-(q / 0.16) ** 2) - 0.12 * q * q
        d = np.minimum(w - np.abs(q), lip - p) - 0.07 * (p < -0.4); shade = (p + 1) / 2 + 0.22 * q - 0.25 * np.exp(-((q + 0.1) / 0.07) ** 2) * (p < 0.4)
        c = ramp(shade, *cols); hi = (d < 0.13) & ((p > 0.35) | (q < 0)); c[hi] = rim
        return d, c
    return f


def cherry(cols, rim):
    def f(p, q):
        w = 0.62 * np.sqrt(np.clip(1 - np.clip((p - 0.2) / 0.82, -1.4, 1) ** 2, 0, 1)) * np.clip((p + 1) * 1.1, 0, 1) ** 0.7
        d = np.minimum(w - np.abs(q), 0.98 - 0.42 * np.exp(-(q / 0.13) ** 2) - p) - 0.07 * (p < -0.4)
        c = ramp((p + 1) / 2 + 0.15 * q, *cols); c[(d < 0.11) & (q < 0)] = rim
        return d, c
    return f


def lotus(cols, rim):
    def f(p, q):
        w = 0.44 * np.clip(1 - np.abs(p) ** 2.1, 0, 1) ** 0.8 * (1 + 0.25 * p) + 0.0
        d = w - np.abs(q + 0.05 * np.cos(p * 2)); vein = np.exp(-((np.abs(q) - w * 0.5) / 0.03) ** 2) * 0.4 + np.exp(-(q / 0.03) ** 2) * 0.5
        c = ramp((p + 1) / 2, *cols); c = c * (1 - 0.35 * vein[..., None]) + np.asarray(rim, float) * 0.35 * vein[..., None]; c[(d < 0.07) & (q < 0)] = rim
        return d, c
    return f


def feather(tip=None):
    """A crane's flight feather: a fine curved shaft, a narrow leading vane and a wide trailing one, a slit or two where the barbs have parted."""
    def f(p, q):
        bow = 0.13 * (1 - p * p); y = q + bow
        up = 0.13 * np.clip(1 - np.clip(p, -1, 1) ** 4, 0, 1) ** 0.7; dn = 0.27 * np.clip(1 - np.clip((p - 0.06) / 0.94, -1.2, 1) ** 4, 0, 1) ** 0.6 * np.clip((p + 0.86) * 3, 0, 1)
        d = np.where(y < 0, up + y, dn - y) * (p > -0.8) + np.where(p <= -0.8, 0.028 - np.abs(y), 0) * (p > -1) - (np.abs(p) > 1) * 1.0
        slit = np.minimum(np.abs((p - 0.42) - y * 0.9), np.abs((p + 0.12) - y * 1.0)) < 0.022
        d = np.where(slit & (y > 0.1), -0.05, d)
        barb = 0.5 + 0.5 * np.sin((p - np.abs(y) * 0.9) * 46)
        c = ramp(np.clip(0.75 - y * 1.7 + 0.14 * barb, 0, 1), (150, 168, 205), (205, 216, 238), (250, 252, 255), (255, 255, 255))
        if tip is not None:
            k = np.clip((p - 0.46 + np.abs(y) * 0.5) * 7, 0, 1)[..., None]; c = c * (1 - k) + np.asarray(tip, float) * k
        c[np.abs(y) < 0.028] = (255, 250, 236)
        return d, c
    return f


def leaf(cols, rim):
    def f(p, q):
        w = 0.36 * np.clip(1 - p * p, 0, 1) ** 0.75 * (1 - 0.35 * p) + 0.035 * np.sin(p * 26) * (np.abs(p) < 0.8)
        d = w - np.abs(q); rib = (np.abs(q) < 0.03) | ((np.abs(((p + np.abs(q) * 0.9) * 5) % 1 - 0.5) > 0.44) & (np.abs(q) < w * 0.8))
        c = ramp((p + 1) / 2 - 0.4 * q, *cols); c[rib] = rim
        return d, c
    return f


def butterfly(cols, dark, spot):
    def f(p, q):
        a = np.abs(q); th = np.arctan2(a, p); r = np.hypot(p, a)
        fore = 0.98 * np.clip(np.cos((th - 0.95) * 1.5), 0, 1) ** 0.55; hind = 0.72 * np.clip(np.cos((th - 2.15) * 1.7), 0, 1) ** 0.6
        wing = np.maximum(fore, hind); d = np.maximum(wing - r, 0.075 - np.hypot(a, np.maximum(np.abs(p) - 0.45, 0)))
        c = ramp(r / (wing + 1e-3), *cols); c[(wing - r < 0.13) | (np.abs(np.sin(th * 9)) < 0.09) & (r > 0.3)] = dark
        c[(np.abs(r - wing * 0.76) < 0.06) & (np.sin(th * 13) > 0.3)] = spot; c[a < 0.07] = dark
        return d, c
    return f


def facets(polys, hem=(255, 255, 255)):
    """A folded thing: flat faces [(points, colour), ...], painted in order, a pale crease along every edge."""
    def f(p, q):
        d = np.full(p.shape, -9.0); c = np.zeros(p.shape + (3,))
        for P, col in polys:
            area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1])); e = np.full(p.shape, 9.0)
            for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
                ex, ey = x1 - x0, y1 - y0; e = np.minimum(e, ((p - x0) * -ey + (q - y0) * ex) / (math.hypot(ex, ey) + 1e-6) * (1 if area > 0 else -1))
            m = e > 0; c[e > -0.04] = col; c[m & (e < 0.045)] = hem; d = np.maximum(d, e)
        return d, c
    return f


def bird(hi, mid, lo):
    """A folded paper bird on the wing: neck and beak ahead, two wings thrown up and back, a pointed tail."""
    return facets([([(-0.98, 0.10), (-0.10, -0.10), (-0.02, 0.16)], lo), ([(-0.05, 0.02), (-0.42, -0.72), (0.34, -0.04)], mid), ([(-0.12, 0.14), (0.42, 0.10), (0.10, -0.16)], hi),
                   ([(0.02, 0.02), (0.10, 0.74), (0.40, 0.02)], hi), ([(0.30, 0.08), (0.80, -0.22), (0.44, -0.08)], mid), ([(0.76, -0.24), (0.99, -0.10), (0.72, -0.13)], lo)])


def slip(hi, lo):
    """A torn slip of paper, one corner turned."""
    return facets([([(-0.95, -0.22), (0.50, -0.34), (0.92, 0.02), (0.60, 0.30), (-0.80, 0.26), (-0.66, 0.02)], hi), ([(0.50, -0.34), (0.92, 0.02), (0.46, 0.04)], lo)])


def drop(cols, shine):
    def f(p, q):
        r = 0.36 * np.sqrt(np.clip(1 - ((p - 0.55) / 0.42) ** 2, 0, 1)) * (p > 0.55) + 0.36 * np.clip((p + 1) / 1.55, 0, 1) ** 1.6 * (p <= 0.55)
        d = r - np.abs(q); c = ramp(0.5 + q, *cols); c[np.hypot(p - 0.5, q + 0.12) < 0.09] = shine; return d, c
    return f


def puff(seed, cols):
    rng = random.Random(seed); B = [(rng.uniform(-0.45, 0.45), rng.uniform(-0.3, 0.3), rng.uniform(0.3, 0.5)) for _ in range(6)]
    def f(p, q):
        e = np.max([r - np.hypot(p - x, q - y) for x, y, r in B], axis=0); hgt = np.max([1 - np.hypot(p - x + 0.1, q - y + 0.12) / r for x, y, r in B], axis=0)
        return e, ramp(np.floor(np.clip(hgt, 0, 0.99) * 4) / 3.2, *cols)
    return f


def needle(cols):
    def f(p, q):
        w = 0.13 * np.clip(1 - np.abs(p), 0, 1) ** 1.1; d = w - np.abs(q)
        return d, ramp(np.abs(q) / (w + 0.02), *cols)
    return f


def splinter(hi, mid, lo):
    """A splinter of glass or ice: long, three faces."""
    return facets([([(-0.98, 0.02), (-0.1, -0.26), (0.98, -0.02), (0.05, 0.02)], hi), ([(-0.98, 0.02), (0.05, 0.02), (-0.02, 0.24)], lo), ([(0.05, 0.02), (0.98, -0.02), (-0.02, 0.24)], mid)])


def rock(seed, hot):
    rng = random.Random(seed); an = sorted(rng.uniform(0, 6.283) for _ in range(7)); rr = [rng.uniform(0.62, 0.98) for _ in an]
    P = [(math.cos(a) * r, math.sin(a) * r * 0.62) for a, r in zip(an, rr)]; cx, cy = rng.uniform(-0.2, 0.2), rng.uniform(-0.18, 0.02)
    def f(p, q):
        d = np.full(p.shape, 9.0); c = np.zeros(p.shape + (3,)); th = np.arctan2(q - cy, p - cx); best = np.full(p.shape, -9.0)
        for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
            ex, ey = x1 - x0, y1 - y0; l = math.hypot(ex, ey) + 1e-6; e = ((p - x0) * -ey + (q - y0) * ex) / l; d = np.minimum(d, e)
            g = -(e / (((cx - x0) * -ey + (cy - y0) * ex) / l + 1e-6)); m = g > best; best = np.where(m, g, best); lit = 0.5 + 0.5 * (-ex * 0.75 - ey * 0.4) / l * -1
            c[m] = np.array((92, 74, 62)) * (1 - lit) + np.array((226, 204, 172)) * lit
        c[d < 0.075] = hot; return d, c
    return f


# ---------------------------------------------------------------- the flock
def flock(cv, q, t, k, shapes, n, size, seed, sweep=14, loose=0.3, ink=None, wander=9.0, tumble=1.6, band=0.30, dens=None, drift=10.0, flap=0.0, free=0.0):
    """n of `shapes` riding the stream: laid along it, each leaning `sweep` degrees back off the edge; from `loose` on they come away, tail first."""
    rng = random.Random(seed * 77 + q["v"]); items = []
    for i in range(n):
        u = (i + rng.uniform(0.15, 0.85)) / n; u = u if dens is None else dens(u); prof = math.sin(math.pi * min(1, max(0, u)) ** 0.86) ** 0.75
        items.append((rng.random(), u, prof, rng.uniform(-1, 1), rng.uniform(0.75, 1.2), rng.choice(shapes), rng.uniform(-1, 1), rng.choice((-1, 1)), rng.uniform(0, 6.28), rng.uniform(0, 0.28), rng.random() < free))
    for z, u, prof, o, sz, sh, w, sd, ph, late, fr in sorted(items, key=lambda i: i[0]):
        t0 = loose + late + 0.18 * u; a = max(0.0, t - t0); e = a / max(0.05, 1 - t0)                       # how long, and how far, it has been loose
        born = min(1, 0.55 + t * 5)
        if fr: t0 = 0.0; a = 0.10 + 0.8 * t; e = min(1, t * 1.05 + late * 0.4); sz *= 0.72
        x = u * W + drift * (t + a * 1.4); y = H * (0.5 + band * o * prof * 0.62) + (sd * wander * AY) * (1 - math.exp(-3.2 * a)) + w * 5 * math.sin(a * 7 + ph) * e
        ang = 180 - (sweep + 9 * w) * (1 if o < 0.55 else -0.6) + sd * 150 * tumble * a + 20 * math.sin(ph + a * 8) * min(1, a * 4)
        fl = math.cos(tumble * 7.5 * a + 0) if a > 0 else 1.0
        if flap: fl = 0.45 + 0.55 * abs(math.cos(ph + k * flap)); ang = 180 + 90 * 0 - 180 + sd * (12 + 26 * e) + 14 * math.sin(ph + k)
        s = size * sz * (0.45 + 0.55 * prof) * born * (1 - 0.55 * max(0, e - 0.35) / 0.65)
        put(cv, x, y, ang, s, fl, sh, alpha=min(1, max(0, (1.04 - e) * 4)), ink=ink)


def life(k): return k / (N - 1)


def paint(q, strands, core, edge, shapes, n, size, ink=None, halo=None, seed=1, back=None, thick=0.34, die=0.42, **kw):
    out = []
    for k in range(N):
        t = life(k); cv = Canvas(W, H)
        if strands: stream(cv, t, seed + 11 * q["v"], strands, core, edge, thick=thick, die=die)
        if back: back(cv, t, k)
        flock(cv, q, t, k, shapes, n, size, seed, ink=ink, **kw)
        if halo is not None: cv.glow(halo, 2.2, 0.42)
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- the swords
def glassrose(q):                                      # a rose undone by the cut: petals of wine-red glass, gold at the lip, and splinters of it, streaming off a thread of light
    a = rose([(66, 2, 18), (150, 8, 38), (222, 28, 62), (255, 112, 128)], (255, 214, 138)); b = rose([(92, 4, 30), (190, 18, 52), (246, 74, 98), (255, 178, 176)], (255, 238, 196), 0.02)
    c = splinter((255, 190, 190), (232, 44, 76), (128, 6, 34))
    return paint(q, [(255, 206, 176), (238, 44, 76), (158, 10, 42), (78, 2, 26)], (255, 244, 224), (255, 190, 92), [a, b, a, c], 34, 15.5, ink=(38, 0, 10), halo=(255, 60, 90), seed=3, sweep=24, wander=15, thick=0.46, loose=0.16, free=0.42, band=0.34)


def crane(q):                                          # a crane's wing closing: long flight feathers laid one over the next along the wind it beats, the last few black
    w, b = feather(), feather((22, 24, 36))
    def dens(u): return 0.04 + 0.92 * u
    out = []
    rng = random.Random(5); F = [((i + 0.5) / 15, rng.uniform(-1, 1), rng.uniform(0, 0.25), rng.choice((-1, 1)), rng.uniform(0, 6.28)) for i in range(15)]
    for k in range(N):
        t = life(k); cv = Canvas(W, H); stream(cv, t, 9, [(255, 255, 255), (214, 228, 250), (164, 188, 232), (120, 146, 206)], (255, 255, 255), (190, 214, 255), thick=0.36, die=0.5)
        for i, (u, w0, late, sd, ph) in enumerate(F):                                      # from the tail of the cut to its head: each lies on the one behind
            prof = math.sin(math.pi * u ** 0.86) ** 0.7; t0 = 0.36 + 0.2 * u + late; a = max(0, t - t0); e = a / max(0.05, 1 - t0)
            s = (20 + 20 * prof) * min(1, 0.6 + t * 4) * (1 - 0.4 * e)
            x = u * W * 0.98 + 2 - 4 * prof + 8 * a; y = H * (0.47 + 0.035 * w0) + 6.5 * prof + sd * 13 * AY * (1 - math.exp(-2.4 * a)) + 5 * math.sin(a * 6 + ph) * e
            ang = 180 - (13 + 5 * w0 + 8 * (1 - prof)) + sd * 80 * a + 26 * math.sin(ph + a * 6) * min(1, a * 3)
            put(cv, x, y, ang, s, math.cos(3.2 * a), b if i >= 11 else w, alpha=min(1, (1.03 - e) * 4), ink=(58, 70, 108), inkw=0.4)
        rng2 = random.Random(8)
        for i in range(16):                                                                        # down, shaken loose
            u, o, z0 = rng2.random(), rng2.uniform(-1, 1), rng2.uniform(0.1, 0.6); a = t - z0
            if a > 0: put(cv, u * W + 8 * a, H * 0.5 + o * (10 + 26 * a), 200 * a * o, 4.5 * (1 - a), 1, cherry([(214, 226, 250), (255, 255, 255)], (255, 255, 255)), alpha=min(1, 3 * (1 - a) - 0.6))
        cv.glow((150, 185, 255), 2.0, 0.34); out.append(cv.frame())
    return out


def lotus_bloom(q):                                    # the lotus opens by coming apart: long petals of ice, white at the heart and rose at the point
    a = lotus([(108, 176, 236), (214, 238, 255), (255, 250, 252), (255, 176, 206), (246, 104, 160)], (255, 255, 255)); b = lotus([(84, 150, 222), (178, 220, 255), (236, 250, 255), (196, 214, 255)], (255, 255, 255))
    return paint(q, [(255, 255, 255), (186, 226, 255), (126, 180, 238), (232, 146, 190)], (255, 255, 255), (160, 224, 255), [a, a, b], 20, 19, ink=(38, 62, 128), halo=(150, 210, 255), seed=6, sweep=30, wander=14, tumble=1.0, loose=0.22, free=0.35, thick=0.44)


def petal(q):                                          # cherry blossom on a spring gust: hundreds, small and light, the wind itself showing between them
    a = cherry([(236, 92, 142), (255, 160, 192), (255, 218, 230)], (255, 250, 252)); b = cherry([(246, 128, 166), (255, 200, 216), (255, 244, 248)], (255, 255, 255))
    return paint(q, [(255, 246, 250), (255, 190, 212), (240, 128, 168), (176, 62, 112)], (255, 255, 255), (255, 176, 206), [a, b, b], 48, 10.5, ink=(128, 26, 70), halo=(255, 140, 180), seed=12, sweep=20, wander=15, tumble=2.0, loose=0.14, thick=0.42, free=0.45, band=0.36)


def _bf(q, n, size, seed):
    a = butterfly([(236, 246, 255), (120, 190, 255), (74, 104, 236), (92, 58, 206)], (22, 18, 62), (255, 226, 140)); b = butterfly([(255, 244, 255), (214, 160, 255), (150, 92, 240), (88, 48, 190)], (26, 14, 58), (190, 246, 255))
    return paint(q, [(236, 244, 255), (146, 178, 255), (104, 92, 226), (58, 36, 140)], (255, 255, 255), (166, 206, 255), [a, b], n, size, ink=(18, 12, 48), halo=(130, 130, 255), seed=seed, flap=1.35, wander=16, loose=0.2, drift=22, thick=0.30, die=0.32)


def butterfly_(q): return _bf(q, 15, 17, 21)           # a dream breaking into butterflies: they rise off the cut one by one
def butterfly_wing(q): return _bf(q, 24, 12, 23)


def thorn(q):                                          # briar: two thorned canes wound about each other, leaves and a few red petals torn from them
    lf = leaf([(16, 58, 30), (46, 126, 52), (142, 204, 84)], (206, 240, 140)); rp = rose([(90, 2, 24), (196, 20, 52), (255, 92, 108)], (255, 190, 170))
    def canes(cv, t, k):
        for s, col in ((0, ((14, 40, 22), (52, 108, 48), (150, 190, 92))), (math.pi, ((24, 30, 18), (92, 74, 40), (186, 160, 92)))):
            pr = lambda u: np.sin(np.pi * np.clip(u, 0, 1) ** 0.86) ** 0.6
            y = 0.5 * H + 6.2 * np.sin(cv.xx * 0.115 + s) * pr(cv.xx / W); w = (2.0 * pr(cv.xx / W) + 0.15) * max(0, 1 - max(0, t - 0.55) * 2.3)
            saw = np.abs(((cv.xx + s * 3) / 9.0) % 1 - 0.32); th = np.clip(1 - saw * 5, 0, 1) * 4.6 * np.where((((cv.xx + s * 3) / 9.0).astype(int) % 2) == 0, 1, -1)
            d = (cv.yy - y) / AY; cov = np.maximum(np.clip((w - np.abs(d)) * cv.S + 0.5, 0, 1), (np.sign(th) == np.sign(d)) * (np.abs(d) < np.abs(th) * (w > 0.3)) * 1.0)
            cv.over(dilate(cov > 0.5, 1) * 0.9, (8, 18, 10)); c = np.asarray(col, float); cv.over(cov, ramp(np.clip(0.5 - d / 5, 0, 1), *c))
    return paint(q, [(214, 255, 170), (104, 190, 84), (36, 104, 52), (12, 48, 30)], (244, 255, 214), None, [lf, lf, lf, rp], 17, 12, ink=(6, 26, 14), halo=(110, 220, 90), seed=31, back=canes, sweep=38, wander=15, thick=0.36, loose=0.2, free=0.3)


def paper(q):                                          # the cut folds itself into birds: a flight of paper cranes and torn slips breaking off a white stroke
    a, b = bird((255, 252, 240), (236, 222, 190), (196, 172, 128)), bird((255, 236, 226), (240, 170, 150), (196, 92, 80)); c = slip((255, 250, 236), (222, 200, 160))
    return paint(q, [(255, 255, 250), (244, 232, 204), (214, 184, 134), (150, 108, 72)], (255, 255, 252), (255, 214, 140), [a, a, b, c], 19, 20, ink=(96, 66, 44), halo=(255, 220, 150), seed=41, flap=1.1, wander=15, loose=0.18, thick=0.40, free=0.35, drift=18)


def earth(q):                                          # the ground torn up along the blade: slabs and splinters of rock, the breaks still glowing
    R = [rock(i, (255, 176, 84)) for i in range(5)]
    return paint(q, [(255, 214, 140), (206, 104, 40), (104, 62, 42), (52, 36, 32)], (255, 240, 196), (255, 150, 50), R, 24, 23, ink=(30, 18, 14), halo=(255, 120, 40), seed=52, sweep=22, wander=16, tumble=0.8, loose=0.18, thick=0.40, free=0.35)


def _ink(q, strands, edge, drops, seed, n):
    """One stroke of a loaded brush: wet and black where it lands, dry and split where it leaves, a paper-white edge so it reads against the dark."""
    def dry(cv, t, k):
        u, v = cv.xx / W, cv.yy / H; split = noise(u * 3, v * 40 + seed, seed); cv.erase(np.clip((u - 0.45) * 2.4, 0, 1) * np.clip((split - 0.5) * 7, 0, 1) * 0.95)
    return paint(q, strands, (240, 240, 248), edge, [drop(drops, (250, 250, 255)), drop(drops, (250, 250, 255)), puff(seed, drops)], n, 9.5, ink=(226, 228, 240), halo=(200, 206, 230), seed=seed, back=dry, sweep=8, wander=17, tumble=0.5, loose=0.1, free=0.55, thick=0.46, die=0.4, band=0.36)


def ink(q): return _ink(q, [(16, 16, 24), (30, 30, 42), (54, 54, 70), (104, 106, 126)], (120, 124, 150), [(10, 10, 16), (44, 44, 58)], 61, 26)
def ink_seal(q): return _ink(q, [(20, 8, 14), (88, 8, 22), (184, 18, 38), (240, 74, 74)], (255, 120, 110), [(70, 0, 14), (214, 28, 46)], 67, 32)


def smoke(q):                                          # a blade of smoke: it opens as a hard grey edge and comes apart in rolling puffs
    P = [puff(i, [(92, 96, 114), (138, 143, 160), (188, 193, 206), (240, 242, 248)]) for i in range(4)]
    return paint(q, [(236, 238, 244), (164, 170, 186), (98, 102, 120), (48, 50, 64)], (250, 250, 255), (190, 196, 214), P, 20, 21, seed=71, sweep=0, wander=13, tumble=0.2, loose=0.12, free=0.35, thick=0.44, die=0.3)


def silk(q):                                           # long ribbons let go of: three bands of silk rippling one over another, threads flying from their hems
    out = []
    R = [((255, 252, 255), (206, 214, 250), (128, 142, 214), 0.0, 5.2), ((255, 240, 250), (240, 184, 220), (176, 104, 164), 2.1, 4.2), ((250, 255, 255), (178, 226, 240), (86, 154, 190), 4.2, 3.6)]
    for k in range(N):
        t = life(k); cv = Canvas(W, H); u = cv.xx / W
        for hi, mid, lo, ph, w0 in R[::-1]:
            pr = np.sin(np.pi * np.clip(u, 0, 1) ** 0.86) ** 0.6; amp = (4.5 + 9 * t) * (0.35 + 0.65 * u); a = u * 9.5 - t * 7 + ph
            y = H * 0.5 + amp * np.sin(a) * pr; tw = np.cos(a * 0.8 + 0.7); w = (w0 * AY * (0.35 + 0.65 * np.abs(tw)) * pr + 0.1) * (1 - 0.75 * max(0, t - 0.5) / 0.5)
            e = (cv.yy - y) / np.maximum(w, 1e-3); cut = np.clip((u - (t - 0.55) * 2.4) * 9, 0, 1); cov = np.clip((1 - np.abs(e)) * w * cv.S + 0.5, 0, 1) * (pr > 0.05) * cut
            cv.over(dilate(cov > 0.5, 1) * 0.55, (52, 48, 96)); c = ramp(np.clip(0.5 - 0.5 * e * np.sign(tw) + 0.18 * np.sin(e * 9 + u * 30), 0, 1), lo, mid, hi); cv.over(cov, c); cv.over(cov * (np.abs(np.abs(e) - 0.8) < 0.13), (255, 255, 255))
        flock(cv, q, t, k, [needle([(255, 255, 255), (220, 224, 255)])], 16, 15, 77, wander=17, loose=0.1, free=0.6, tumble=0.3, sweep=8)
        cv.glow((190, 190, 255), 2.2, 0.38); out.append(cv.frame())
    return out


def radiant_cross(q):                                  # the last blow breaks into light: slivers of gold flung out of a white edge
    n = needle([(255, 255, 250), (255, 236, 150), (255, 186, 52)]); c = splinter((255, 255, 244), (255, 224, 128), (240, 158, 40))
    return paint(q, [(255, 255, 246), (255, 234, 150), (255, 186, 60), (206, 116, 20)], (255, 255, 255), (255, 214, 110), [n, n, c], 34, 19, ink=None, halo=(255, 214, 90), seed=83, sweep=12, wander=18, tumble=0.35, loose=0.12, free=0.5, thick=0.38, band=0.36)


def mirror(q):                                         # a mirror struck along its length: splinters of it, each with its own sky, falling out of the line
    a, b = splinter((250, 254, 255), (164, 212, 246), (70, 124, 190)), splinter((222, 242, 255), (120, 180, 232), (52, 92, 160))
    return paint(q, [(255, 255, 255), (190, 226, 252), (108, 168, 224), (52, 92, 158)], (255, 255, 255), (176, 224, 255), [a, b], 28, 21, ink=(24, 48, 98), halo=(160, 214, 255), seed=91, sweep=16, wander=14, tumble=0.9, loose=0.2, free=0.3, thick=0.42)


for _n, _f in dict(glassrose=glassrose, crane=crane, lotus_bloom=lotus_bloom, petal=petal, butterfly=butterfly_, butterfly_wing=butterfly_wing, thorn=thorn, paper=paper, earth=earth, ink=ink, ink_seal=ink_seal, smoke=smoke,
                       silk=silk, radiant_cross=radiant_cross, mirror=mirror).items():
    QI[_n].update(painter=_f, W=W, H=H, N=N, module="qi_f1", own_flip=False)


# ---------------------------------------------------------------- what is thrown off a cut (qiart.piece): the same things, seen close, each turning over as it goes
def gear(p, q):
    r, th = np.hypot(p, q), np.arctan2(q, p); rim = 0.74 + 0.16 * (np.cos(th * 9) > 0.15); hole = 0.2
    d = np.minimum(rim - r, r - hole); spoke = (r < 0.56) & (r > 0.32) & (np.abs(np.sin(th * 2)) > 0.35); d = np.where(spoke, -0.1, d)
    c = ramp(0.5 - 0.45 * np.sin(th + 0.9) * 0.9, (255, 238, 178), (222, 164, 70), (122, 74, 28)); c[np.abs(r - 0.62) < 0.035] = (255, 246, 214); return d, c


def star(cols):
    def f(p, q):
        r = np.hypot(p, q); th = np.arctan2(q, p); e = 0.12 + 0.86 * np.abs(np.cos(th * 2)) ** 14 + 0.34 * np.abs(np.sin(th * 2)) ** 22
        return (e - r) * 0.8, ramp(np.clip(r / 0.75, 0, 1), *cols)
    return f


def snow(p, q):
    r, th = np.hypot(p, q), np.arctan2(q, p); a = (th + math.pi / 6) % (math.pi / 3) - math.pi / 6; x, y = r * np.cos(a), np.abs(r * np.sin(a))
    d = np.maximum(0.05 - y, np.maximum(0.045 - np.abs(y - (x - 0.38) * 0.9) * (x > 0.38) - (x < 0.38) * 9, 0.04 - np.abs(y - (x - 0.62) * 0.9) * (x > 0.62) - (x < 0.62) * 9)); d = np.minimum(d, 0.96 - x) ; d = np.where(y > 0.24, -0.1, d)
    return d, ramp(np.clip(r, 0, 1), (255, 255, 255), (214, 240, 255), (134, 192, 244))


def thrown(shapes, ink=None, halo=None, turn=2.2, roll=0.0, grow=False, nf=12, flap=0):
    """A piece's painter: one of `shapes` (by variant), turning over `turn` times, rolling `roll` degrees, gone small at the end."""
    def f(pc):
        out = []; sh = shapes[pc["v"] % len(shapes)]; S_ = min(pc["W"], pc["H"] * 1.6)
        for k in range(nf):
            t = k / (nf - 1); cv = Canvas(pc["W"], pc["H"]); fl = 1.0 if not turn else math.cos(2 * math.pi * turn * t * 0.5 + 0.5 + pc["v"])
            if flap: fl = 0.35 + 0.65 * abs(math.cos(k * flap + pc["v"]))
            s = S_ * 0.86 * ((0.6 + 0.4 * t) if grow else min(1, 0.7 + t * 3) * (1 - 0.62 * max(0, t - 0.55) / 0.45))
            put(cv, pc["W"] / 2, pc["H"] / 2, roll * t, s, fl, sh, alpha=min(1, (1.05 - t) * 5), ink=ink, inkw=0.7, ay=1.0)
            if halo is not None: cv.glow(halo, 1.6, 0.5 * (1 - 0.5 * t))
            out.append(cv.frame())
        return out
    return f


_R = [rose([(66, 2, 18), (150, 8, 38), (222, 28, 62), (255, 112, 128)], (255, 214, 138)), rose([(92, 4, 30), (190, 18, 52), (246, 74, 98), (255, 178, 176)], (255, 238, 196), 0.02)]
_C = [cherry([(236, 92, 142), (255, 160, 192), (255, 218, 230)], (255, 250, 252)), cherry([(246, 128, 166), (255, 200, 216), (255, 244, 248)], (255, 255, 255))]
_L = [lotus([(108, 176, 236), (214, 238, 255), (255, 250, 252), (255, 176, 206), (246, 104, 160)], (255, 255, 255)), lotus([(84, 150, 222), (178, 220, 255), (236, 250, 255), (196, 214, 255)], (255, 255, 255))]
_B = [butterfly([(236, 246, 255), (120, 190, 255), (74, 104, 236), (92, 58, 206)], (22, 18, 62), (255, 226, 140)), butterfly([(255, 244, 255), (214, 160, 255), (150, 92, 240), (88, 48, 190)], (26, 14, 58), (190, 246, 255))]
_P = [bird((255, 252, 240), (236, 222, 190), (196, 172, 128)), bird((255, 236, 226), (240, 170, 150), (196, 92, 80))]
_GLASS = [splinter((250, 254, 255), (164, 212, 246), (70, 124, 190)), splinter((222, 242, 255), (120, 180, 232), (52, 92, 160))]

# qi, piece: (painter, W, H, what else changes). A petal sails (little weight, much drag); stone and glass drop.
_THROWN = {
    ("glassrose", "petal"): (thrown(_R, (38, 0, 10), turn=2.4, roll=120), 32, 32, dict(count=9, gravity=0.9, drag=2.2, size=(0.24, 0.42), life=(0.9, 1.5), delay=2, stagger=6, spin=60)),
    ("glassrose", "shard"): (thrown([splinter((255, 200, 196), (232, 44, 76), (128, 6, 34)), splinter((255, 236, 200), (250, 176, 90), (176, 60, 40))], (38, 0, 10), turn=3), 32, 20, dict(count=7, size=(0.2, 0.36), delay=1)),
    ("crane", "feather"): (thrown([feather(), feather()], (70, 84, 124), turn=0.7, roll=70), 44, 28, dict(count=6, V=2, size=(0.5, 0.8), delay=3, stagger=9, gravity=0.55)),
    ("crane", "quill"): (thrown([feather((22, 24, 36))], (70, 84, 124), turn=0.7, roll=-60), 44, 28, dict(count=2, delay=4)),
    ("crane", "down"): (thrown([puff(3, [(176, 196, 236), (226, 236, 252), (255, 255, 255)]), puff(5, [(196, 210, 240), (240, 246, 255), (255, 255, 255)])], None, (170, 200, 255), turn=0.5, roll=90), 20, 20, dict(count=9, size=(0.12, 0.22), life=(0.8, 1.4))),
    ("lotus", "sliver"): (thrown(_L, (38, 62, 128), turn=1.6, roll=60), 36, 24, dict(count=7, size=(0.3, 0.5), life=(0.8, 1.3), delay=3, gravity=0.8, drag=2.2)),
    ("lotus", "frost"): (thrown([snow, snow], (60, 110, 190), (170, 220, 255), turn=0, roll=80), 26, 26, dict(size=(0.14, 0.26))),
    ("lotus_bloom", "sliver"): (thrown(_L, (38, 62, 128), turn=1.6, roll=60), 36, 24, dict(count=12, size=(0.32, 0.55), life=(0.8, 1.4), delay=4, stagger=3, at="along", gravity=0.8, drag=2.2)),
    ("petal", "petal"): (thrown(_C, (150, 40, 90), turn=2.6, roll=140), 24, 24, dict(count=14, size=(0.14, 0.26), life=(0.9, 1.7), delay=1, stagger=6, gravity=0.5, drag=2.0)),
    ("butterfly", "glitter"): (thrown([star([(255, 255, 255), (190, 220, 255), (120, 130, 255)]), star([(255, 255, 255), (240, 200, 255), (170, 100, 255)])], None, (150, 150, 255), turn=0, roll=30), 24, 24, dict(count=8, size=(0.12, 0.24))),
    ("thorn", "leaf"): (thrown([leaf([(16, 58, 30), (46, 126, 52), (142, 204, 84)], (206, 240, 140)), leaf([(66, 70, 20), (142, 146, 44), (214, 206, 96)], (240, 236, 160))], (6, 26, 14), turn=2, roll=90), 32, 24, dict(count=8, size=(0.22, 0.38), life=(0.8, 1.4), delay=2)),
    ("thorn", "chip"): (thrown(_R, (38, 0, 10), turn=2.4, roll=120), 28, 28, dict(V=2, count=4, size=(0.16, 0.28), life=(0.8, 1.4), gravity=0.9, drag=2.2)),
    ("paper", "crane"): (thrown(_P, (96, 66, 44), turn=0, flap=1.2), 40, 32, dict(V=2, count=6, size=(0.4, 0.62), life=(0.9, 1.5), delay=2, stagger=7)),
    ("paper", "scrap"): (thrown([slip((255, 250, 236), (222, 200, 160)), slip((250, 236, 206), (206, 170, 120))], (110, 80, 54), turn=2.8, roll=110), 28, 24, dict(count=8, size=(0.14, 0.26))),
    ("earth", "rock"): (thrown([rock(1, (255, 176, 84)), rock(3, (190, 150, 110))], (30, 18, 14), turn=0, roll=200), 32, 26, dict(V=2, count=10, size=(0.18, 0.4))),
    ("mirror", "shard"): (thrown(_GLASS, (24, 48, 98), turn=3), 36, 22, dict(V=2, count=9, size=(0.24, 0.46))),
    ("smoke", "curl"): (thrown([puff(i, [(74, 78, 94), (126, 131, 148), (180, 185, 198), (232, 235, 242)]) for i in (1, 2)], None, turn=0, roll=50, grow=True), 32, 32, dict(count=7, size=(0.4, 0.75), life=(0.6, 1.1))),
    ("clockwork", "tooth"): (thrown([gear, gear], (58, 32, 12), turn=1.2, roll=240), 32, 32, dict(count=6, size=(0.22, 0.42))),
    ("clockwork", "steam"): (thrown([puff(i, [(150, 160, 176), (196, 204, 216), (236, 240, 246)]) for i in (6, 7)], None, turn=0, roll=40, grow=True), 32, 32, dict()),
    ("moon", "dust"): (thrown([star([(255, 255, 255), (214, 232, 255), (132, 172, 255)])], None, (160, 200, 255), turn=0, roll=40), 24, 24, dict(count=10, size=(0.14, 0.3), delay=2, stagger=6)),
    ("radiant_cross", "mote"): (thrown([needle([(255, 255, 250), (255, 236, 150), (255, 186, 52)]), star([(255, 255, 255), (255, 240, 170), (255, 190, 70)])], None, (255, 214, 90), turn=0, roll=20), 32, 24, dict(V=2, count=12, size=(0.24, 0.5))),
    ("ink", "splat"): (thrown([drop([(10, 10, 16), (54, 54, 70)], (250, 250, 255)), drop([(16, 16, 24), (70, 72, 92)], (250, 250, 255))], (214, 218, 232), turn=0), 32, 20, dict(count=9)),
}
for (_q, _p), (_f, _w, _h, _o) in _THROWN.items():
    _hit = [pc for pc in PIECES[_q] if pc["name"] == _p]
    assert _hit, (_q, _p)
    _hit[0].update(dict(painter=_f, W=_w, H=_h, N=12, **_o))
piece("butterfly", "flutter", thrown(_B, (18, 12, 48), (130, 130, 255), turn=0, flap=1.35), 32, 32, N=12, V=2, face="xyz", gravity=-0.5, drag=1.4, spin=18, count=6,
      speed=(0.7, 1.5), size=(0.26, 0.44), life=(0.9, 1.6), at="along", dir="up", spread=0.9, delay=3, stagger=8)
piece("butterfly_wing", "flutter", thrown(_B, (18, 12, 48), (130, 130, 255), turn=0, flap=1.35), 32, 32, N=12, V=2, face="xyz", gravity=-0.5, drag=1.4, spin=18, count=5,
      speed=(0.7, 1.5), size=(0.2, 0.36), life=(0.9, 1.6), at="along", dir="up", spread=0.9, delay=3, stagger=8)
piece("ink_seal", "drop", thrown([drop([(70, 0, 14), (214, 28, 46)], (255, 236, 236)), drop([(16, 10, 16), (80, 30, 44)], (255, 236, 236))], (255, 214, 214), turn=0), 32, 20, N=12, V=2, face="dir", gravity=6.0, drag=1.0, count=10,
      speed=(2.0, 4.2), size=(0.2, 0.36), life=(0.4, 0.7), at="along", dir="out", spread=0.5, delay=1, stagger=4)

QI["magma"]["thick"] = 0.64                              # (its crust, bent, would fill the whole ring)
PIECES["qilin_hoof"] = [dict(pc, qi="qilin_hoof") for pc in PIECES["qilin"]]      # (its partner's sparks and scales)
