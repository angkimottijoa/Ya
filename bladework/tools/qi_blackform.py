"""The Black Dragon's sword qi (흑룡의 검기), drawn in the shape it is cut in (tools/qiwarp.py asks for it).

Long strands of dark, laid over one another as the strands of the Azure Dragon's sea are, each drawn out to nothing at its ends; the foremost of them the
blade itself, white along its edge. Where that sea would break into foam, here it is space that breaks: a crest of splinters gets up off the edge, wave after
wave, each piece a glass with its own light in it. Behind the crest the strands are cracked through, and do not meet across the cracks, as things do not in a
broken mirror. At the end the pieces part and go out.

Ten frames each: arc and ring lie in the plane of the cut, the edge going from the bottom round +x to the top; lance along +x.

    python3 tools/qi_blackform.py out.png
"""
import math
import numpy as np
from brushes import mist, ss

SIZES = {"arc": (256, 256), "ring": (256, 256), "lance": (320, 128)}
NF, K = 10, 3                                                         # (drawn three times as large, and brought down)
HI = [0.50, 0.86, 1.03]                                               # (how far the edge has come in the first frames)
BROKEN = [0.2, 0.5, 0.8, 1.0, 1.05, 1.1, 1.2, 1.3, 1.4, 1.5]          # (how far the pieces have slipped)
APART = [0, 0, 0, 0.03, 0.09, 0.19, 0.33, 0.50, 0.70, 0.90]           # (how far they have come apart)
RAMP = np.array([[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] for h in ("04020a", "0d061c", "1c0c3a", "341764", "552a96", "7f4cc8", "ab7eea", "d6bcfc", "f6f0ff", "ffffff")])
def tone(v): v = np.clip(v, 0, 1) * 9; i = np.minimum(v.astype(int), 8); f = (v - i)[..., None]; return RAMP[i] * (1 - f) + RAMP[i + 1] * f
def taper(k, peak, p=0.9): return np.sin(np.pi * np.clip(k, 1e-5, 1 - 1e-5) ** (math.log(0.5) / math.log(peak))) ** p
def rnd(i, j, n): return np.modf(np.abs(np.sin(i * 127.1 + j * 311.7 + n * 74.7) * 43758.5453))[0]

def glass(s, t, seed):
    """The plane broken into pieces: for every point the piece it is in (i, j), how far in from that piece's edge it is, and where it lies in the piece."""
    i0, j0 = np.floor(s), np.floor(t); d1 = np.full(s.shape, 9.0); d2 = d1.copy(); c1 = np.zeros(s.shape + (2,)); c2 = c1.copy(); I = np.zeros(s.shape); J = I.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            i, j = i0 + a, j0 + b; x, y = i + 0.06 + 0.88 * rnd(i, j, seed), j + 0.06 + 0.88 * rnd(i, j, seed + 1); d = (s - x) ** 2 + (t - y) ** 2; m = d < d1; n = ~m & (d < d2); c = np.stack([x, y], -1)
            c2 = np.where(m[..., None], c1, np.where(n[..., None], c, c2)); d2 = np.where(m, d1, np.where(n, d, d2)); c1 = np.where(m[..., None], c, c1); d1 = np.where(m, d, d1); I = np.where(m, i, I); J = np.where(m, j, J)
    return I, J, (d2 - d1) / (2 * np.maximum(np.sqrt(((c1 - c2) ** 2).sum(-1)), 1e-3)), s - c1[..., 0], t - c1[..., 1]

def struck(s, w, blows, seed):
    """Glass struck at a few points: straight lines run out from each, and here and there a break goes across between two of them. The piece each point is in, how far in from its edge, how far from the blow (1: as far as that blow was felt)."""
    I = np.zeros(s.shape); E = np.full(s.shape, 99.0); F = np.full(s.shape, 9.0); G = E.copy()
    for n, (sc, wc, reach, N) in enumerate(blows):
        x, y = s - sc, w - wc; d = np.hypot(x, y) + 1e-6; m = d / reach < F
        if not m.any(): continue
        th = np.arctan2(y, x) + 0.35 * n; g = th / (2 * np.pi) * N; best = np.full(s.shape, 99.0); sec = np.floor(g)
        b = lambda q: q + 0.62 * (rnd(np.mod(q, N), n + 0.0, seed) - 0.5)          # (where the lines lie, unevenly)
        lo, hi_ = b(sec), b(sec + 1); sec = np.where(g < lo, sec - 1, np.where(g > hi_, sec + 1, sec)); lo, hi_ = b(sec), b(sec + 1); best = np.minimum(np.abs(g - lo), np.abs(hi_ - g)) * 2 * np.pi / N * d; sec = np.mod(sec, N); line = np.minimum(np.where(rnd(sec, 3.0, seed + n) > 0.42, np.abs(g - lo), 9), np.where(rnd(np.mod(sec + 1, N), 3.0, seed + n) > 0.42, np.abs(hi_ - g), 9)) * 2 * np.pi / N * d; ring = np.zeros(s.shape)
        mid = (lo + hi_) / 2; half = 2 * np.pi / N * (g - mid); reachS = 0.55 + 0.45 * rnd(sec, 9.0, seed + n)
        for q, rr in enumerate((0.34, 0.72)): R_ = reach * rr * (0.70 + 0.6 * rnd(sec, q + 0.0, seed + 3 + n)); a_ = 0.9 * (rnd(sec, q + 0.0, seed + 6 + n) - 0.5); e_ = d * np.cos(half + a_) - R_; ring += e_ > 0; best = np.minimum(best, np.abs(e_))
        I = np.where(m, sec + 40 * ring + 400 * n, I); E = np.where(m, best, E); G = np.where(m, line, G); F = np.where(m, d / reach, F)
    return I, E, F, G

# the strands, the farthest back first: where along the stroke each begins and ends, how far behind the edge it lies (at its start, its middle, its end), how broad it is, how light
STRANDS = [(0.00, 0.74, 1.10, 0.92, 0.70, 0.065, 0.55), (0.08, 0.90, 0.98, 0.98, 0.84, 0.050, 0.40), (0.02, 0.66, 0.90, 0.72, 0.60, 0.060, 0.85), (0.16, 0.98, 0.86, 0.80, 0.52, 0.085, 0.50), (0.05, 0.84, 0.72, 0.60, 0.42, 0.075, 0.75),
           (0.26, 0.95, 0.74, 0.66, 0.36, 0.040, 1.00), (0.10, 1.00, 0.56, 0.46, 0.22, 0.095, 0.55), (0.00, 0.70, 0.48, 0.36, 0.28, 0.050, 1.00), (0.20, 1.00, 0.42, 0.34, 0.13, 0.055, 0.90), (0.33, 0.93, 0.92, 0.88, 0.62, 0.030, 0.95)]

class Layer:
    def __init__(s, shape): s.P = np.zeros(shape + (4,))
    def over(s, col, al): al = np.clip(al, 0, 1)[..., None]; s.P[..., :3] = s.P[..., :3] * (1 - al) + col * al; s.P[..., 3:] = al + s.P[..., 3:] * (1 - al)      # (premultiplied)
    def light(s, col, al): al = np.clip(al, 0, 1)[..., None]; s.P[..., :3] = 1 - (1 - np.clip(s.P[..., :3], 0, 1)) * (1 - al * np.asarray(col)); s.P[..., 3:] = 1 - (1 - s.P[..., 3:]) * (1 - al)

def strands(o, u, w, T, L, px, thin, seed):
    """All that is behind the edge. `w`: how far in from it; `T`: how deep the whole of it is; `thin`: how far it has worn away."""
    for n, (a, b, d0, d1, d2, br, lit) in enumerate(STRANDS):
        k = (u - a) / (b - a); kc = np.clip(k, 0, 1); at = (d0 * (1 - kc) ** 2 + 2 * d1 * kc * (1 - kc) + d2 * kc ** 2) * T + 1.2 * np.sin(u * 13 + n * 2.1); h = br * T * taper(kc, 0.60, 1.1) * (1 - 0.75 * thin); q = (w - at) / np.maximum(h, 0.05); on = (k > 0) * (k < 1) * (h > 0.25)
        cov = ss(1.0, 1.0 - 1.6 * px / np.maximum(h, 0.4), np.abs(q)) * on; hair = mist(u * 5 + n, q * 2.6 + n * 7, 5, seed + n) * 0.6 + mist(u * 9, q * 7 + n * 3, 9, seed + 40 + n) * 0.4
        v = 0.07 + 0.34 * lit * np.clip(0.5 - 0.5 * q, 0, 1) ** 1.5 + 0.95 * lit * (hair - 0.47) * (0.4 + 0.6 * np.sin(np.pi * kc)); rim = np.exp(-((q + 0.72) / 0.20) ** 2) * (h > 0.7); v = np.clip(v, 0.03, 0.62) + rim * (0.52 * lit) * ss(0.02, 0.4, kc) * ss(1.0, 0.8, kc)
        o.over(RAMP[0], ss(1.0, 0.0, (np.abs(q) - 1) * h / 1.5) * on * 0.8); c_ = tone(v) * np.array([(1.0, 1.0, 1.0), (0.80, 0.98, 1.06), (1.20, 0.92, 1.0)][n % 3]); o.over(np.clip(c_, 0, 1), cov)

def blade(o, u, w, T, L, px, thin, seed):
    """The foremost strand: black glass, with depths in it, and its edge."""
    k = np.clip(u, 0, 1); h = np.maximum(0.27 * T * (1 - 0.35 * thin), 0.05); q = w / h; on = (u > 0) * (u < 1); dry = mist(u * 7, q * 5 + 9, 7, seed + 70); cov = ss(-0.6 * px, 0.4 * px, w) * ss(1.02, 0.80, q + (dry - 0.5) * 0.5) * on * (h > 0.4)
    deep = mist(u * 6, q * 1.7, 6, seed + 71) * 0.55 + mist(u * 11, q * 6 + 3, 11, seed + 72) * 0.45; v = 0.05 + 0.80 * np.exp(-np.clip(q, 0, 9) / 0.085) + 0.40 * np.exp(-np.clip(q, 0, 9) / 0.30) + 1.15 * np.clip(deep - 0.50, 0, 1) + 0.42 * np.exp(-((q - 0.60) / 0.045) ** 2) * mist(u * 8, q * 0 + 1, 8, seed + 73)
    o.over(RAMP[0], ss(1.5, 0, -w) * on * (w <= 0) * ss(0.3, 1.5, h) * 0.55); o.over(tone(v), cov)
    e = np.exp(-(np.where(w < 0, w * 1.7, w) / (0.55 + 0.75 * taper(k, 0.68))) ** 2) * on * ss(0.0, 0.3, k); o.light((1, 0.97, 1), e); o.light((0.62, 0.36, 0.98), 0.42 * np.exp(-np.abs(w) / 4.2) * on * ss(0.05, 0.5, k) * (w < 2))

def crest(o, u, w, big, L, px, i, seed):
    """Space, breaking: splinters got up off the edge in waves that lean the way it goes, large at the foot of each and fine as dust at the crest of it."""
    ap, br = APART[i], BROKEN[i]; out = -w / (1 + 0.55 * ap) - 5 * ap; f = np.clip(out / big, -0.4, 2)
    for layer, (n, amp, cell, sh) in enumerate(((4.0, 1.00, 7.2, 0.10), (5.4, 0.74, 5.0, 0.42), (7.0, 0.50, 3.2, 0.75))):                       # (the far waves, dark; the near, lit)
        s = u * L - 1.05 * big * np.clip(f, 0, 2) ** 1.7; us = s / L; ph = us * n + sh; saw = ph - np.floor(ph); high = (0.26 + 0.86 * saw ** 1.4 * ss(1.0, 0.86, saw)) * taper(np.clip((us - 0.10) / 0.92, 0, 1), 0.74, 0.55) * amp * (0.45 + 0.55 * min(1, br)) * (us > 0.1) * (us < 1.0) * (u > 0.06) * (u < 1.0)
        c = cell * (1.18 - 0.45 * np.clip(f, 0, 1)); c = np.where(f < 0.42, cell, cell * 0.62); I, J, e, x, y = glass(s / (c * 1.55) + 13 * layer, out / c + 0.35 * s / c * 0.5, seed + 100 + 9 * layer + (f >= 0.42)); r1, r2, r3 = rnd(I, J, seed + 5), rnd(I, J, seed + 6), rnd(I, J, seed + 7)
        fill = 1.10 - 0.95 * np.clip(f / np.maximum(high, 0.02), 0, 3) ** 1.7; there = (r1 < fill) * (out > 0.4) * (high > 0.06) * (r2 > ap * 1.25 - 0.12); gap = 0.055 + 0.10 * f + 0.42 * ap + 0.10 * r2
        a = r3 * 6.283; face = np.clip(0.5 + (x * np.cos(a) + y * np.sin(a)) * 1.0, 0, 1); two = (x * np.sin(a + 0.4) - y * np.cos(a + 0.4)) > 0.05          # (two planes to each piece, one of them turned to the light)
        base = (0.10, 0.17, 0.26)[layer] + (0.22, 0.34, 0.42)[layer] * r2 ** 2.2; v = base * (0.45 + 0.95 * face) + 0.24 * two * (r3 > 0.35) + 0.12 * layer * np.clip(1 - f / np.maximum(high, .05), 0, 1) + 0.60 * (r1 > 0.90 - 0.05 * layer) * face
        edge = ss(gap + 0.16, gap + 0.03, e) * (0.25 + 0.75 * face); cov = ss(gap - 0.02, gap + 0.05, e) * there
        o.over(RAMP[1], ss(gap - 0.20, gap - 0.02, e) * there * 0.75); o.over(tone(v + edge * (0.34, 0.50, 0.66)[layer]), cov)

def paint(o, u, w, T, L, i, seed, big=30.0, first=True):
    """One stroke of it, at one moment. u: how far along (0..1), w: how far in from the edge (px); T(u): how deep; L: how long (px)."""
    ap, br = APART[i], BROKEN[i]; hi = HI[i] if i < 3 else 9.0; px = 1.0 / K * 1.5; lean = u + 0.10 * np.clip(w, 0, 99) / 50 * 0.3; shown = ss(0.0, 0.012, hi - lean - 0.03 * (np.clip(w, 0, 60) / 40) ** 2) if i < 3 else 1.0
    # behind the crest it is cracked: great pieces, slipped each its own way, so that the strands do not meet
    blows = [(q * L, d_, r_ * min(1, 0.55 + 0.45 * br), n_) for q, d_, r_, n_ in ((0.86, 1, 50, 11), (0.63, 1, 66, 13), (0.40, 1, 40, 9))]; I, ed, far, ray = struck(u * L, w, blows, seed + 200); J = I * 0 + 1.0; r1, r2 = rnd(I, J, seed + 8), rnd(I, J, seed + 9); hurt = ss(1.0, 0.9, far + 0.25 * (r1 - 0.5)); zone = np.ones(u.shape) * 0.8
    U = u + hurt * (r2 - 0.5) * 8 * br / L + ap * (r2 - 0.5) * 16 / L; W = w + hurt * (r1 - 0.5) * 6.0 * br * ss(1.5, 7, w) - ap * (4 + 10 * r1) * ss(0, 6, w) * (r2 - 0.3); B = Layer(u.shape); Tw = np.maximum(T(np.clip(U, 0, 1)), 0.01)
    strands(B, U, W, Tw, L, px, ap, seed); blade(B, U, np.where(hurt > 0, np.where(w < 1.5, w, W), W), Tw, L, px, ap, seed)
    B.P[..., :3] *= (1 + hurt * (r1 / np.maximum(zone, 0.2) - 0.42) * 0.9)[..., None]; B.P[..., :3] += (hurt * np.clip(r2 - 0.72, 0, 1) * 0.55)[..., None] * np.array([0.60, 0.34, 0.98]) * B.P[..., 3:]                                                     # (some of them catch the light)
    crack = ss(1.0, 0.86, far + 0.3 * (r1 - 0.5)); wide = (0.12 + 1.0 * min(1, br) * np.clip(1 - far, 0, 1) ** 1.2 * np.clip(far * 4, 0.2, 1)) * (0.6 + 0.8 * r1); lip = crack * ss(wide + 0.75, wide + 0.1, ed); B.P[..., :3] = B.P[..., :3] * (1 - lip[..., None] * 0.8) + tone(0.50 + 0.38 * r2) * (lip * 0.8)[..., None] * B.P[..., 3:]; slit_ = crack * ss(wide, wide - 0.35, ed); B.P[..., :3] = B.P[..., :3] * (1 - slit_[..., None]) + RAMP[0] * slit_[..., None] * B.P[..., 3:]
    air = crack * (w < 26) * ss(0.02, 0.10, u) * (u < 1) * (1 - min(1, ap * 1.6)) * (1 - np.clip(B.P[..., 3], 0, 1)) * (rnd(np.mod(I, 40), I * 0, 5) > 0.5) * 0 + crack * (w < 1) * ss(0.02, 0.10, u) * (u < 1) * (1 - min(1, ap * 1.6)) * (1 - np.clip(B.P[..., 3], 0, 1)); thin_ = 0.7 * np.clip(1.1 - far, 0, 1); al_ = air * ss(thin_ + 0.55, thin_, ray); B.over(np.where((ray < thin_ * 0.6)[..., None], RAMP[0], RAMP[5]), al_ * 0.9)          # (and on through the empty air beyond it)
    part = ss(9.5 * ap * ap + 1.2 * ap - 0.4, 9.5 * ap * ap + 1.2 * ap + 0.4, ed) if ap > 0.05 else 1.0; B.P *= (part * (r2 > ap * 1.1 - 0.15) * shown)[..., None]
    C = Layer(u.shape); crest(C, u, w, big, L, px, i, seed); C.P *= np.asarray(shown * np.ones(u.shape))[..., None]
    o.P[...] = B.P + o.P * (1 - np.clip(B.P[..., 3:], 0, 1)); o.P[...] = C.P + o.P * (1 - np.clip(C.P[..., 3:], 0, 1))
    if ap < 0.5: k = np.clip(u, 0, 1); o.light((1, 0.95, 1), np.exp(-(w / (0.7 + 0.5 * taper(k, 0.7))) ** 2) * (u > 0.02) * (u < 1) * ss(0.05, 0.4, k) * shown * (1 - 2 * ap) * (0.55 + 0.45 * (mist(u * 23, w * 0, 23, seed + 9) > 0.42)))      # (the edge shows through all of it)

# the thrust's: (where its point is, how far back it runs, how far out it has flared there, how broad, how light)
WAKE = [(0.62, 0.50, 40, 5.0, 0.45), (0.70, 0.60, 30, 6.0, 0.62), (0.80, 0.66, 46, 3.0, 0.90), (0.84, 0.78, 21, 6.5, 0.55), (0.90, 0.74, 33, 3.2, 1.00), (0.94, 0.90, 12, 6.0, 0.80), (0.97, 0.70, 24, 2.2, 0.95), (0.98, 0.42, 34, 3.0, 0.85), (0.93, 0.34, 44, 2.0, 0.70)]
def thrust(o, x, y, i, seed):
    """Driven straight: a needle, its point far out before everything; the strands leave it one after another and are laid back along its way, wider and wider; and where the point has come to, space is struck like glass."""
    ap, br = APART[i], BROKEN[i]; X = x + 156; go = (0.62, 0.95, 1.0)[i] if i < 3 else 1.0; open_ = (0.25, 0.55, 0.82, 1.0, 1.10, 1.22, 1.36, 1.5, 1.62, 1.75)[i]; tip = 288.0 * go; px = 0.5
    I, ed, far, ray = struck(X - tip + 6, y, [(0, 0, 62 * min(1, 0.4 + 0.6 * br), 13)], seed + 60); r1, r2 = rnd(I, I * 0 + 1, seed + 8), rnd(I, I * 0 + 1, seed + 9); hurt = ss(1.0, 0.9, far) * (i > 0); X_ = X + hurt * (r1 - 0.5) * 7 * br + ap * (r2 - 0.5) * 20; Y = y + hurt * (r2 - 0.5) * 5 * br * ss(1.0, 5, np.abs(y)) + ap * (r1 - 0.5) * 18; B = Layer(x.shape)
    for n, (xf, ln, fl, br_, lit) in enumerate(WAKE):
        for sg in (1, -1):
            j = 1 + 0.16 * math.sin(n * 2.3 + sg); x1 = tip * xf + 3 * sg; k = (x1 - X_) / (tip * ln * j); kc = np.clip(k, 0, 1); c = sg * (1.0 + fl * j * open_ * kc ** 1.35); h = br_ * (1 - 0.7 * ap) * taper(kc, 0.36, 0.9) + 0.02; q = (Y - c) / h * sg; on = (k > 0) * (k < 1) * (h > 0.3)
            hair = mist(kc * 6 + n, q * 2.4 + 7 * n + sg, 6, seed + n) ; v = np.clip(0.06 + 0.30 * lit * np.clip(0.5 + 0.5 * q, 0, 1) + 0.9 * lit * (hair - 0.48), 0.03, 0.6) + 0.55 * lit * np.exp(-((q - 0.66) / 0.24) ** 2) * ss(1.0, 0.55, kc)
            B.over(RAMP[0], ss(1.0, 0.0, (np.abs(q) - 1) * h / 1.4) * on * 0.8); B.over(np.clip(tone(v) * np.array([(1.0, 1.0, 1.0), (0.80, 0.98, 1.06), (1.20, 0.92, 1.0)][n % 3]), 0, 1), ss(1.0, 1.0 - 1.4 * px / np.maximum(h, 0.4), np.abs(q)) * on)
    for lay, (cell, amt) in enumerate(((6.5, 0.9), (4.0, 1.0))):                                                          # (splinters, let go along the way it went, and left behind)
        k = (tip - X) / tip; kc = np.clip(k, 0.001, 1); env = 1 + 52 * open_ * kc ** 1.15; f = np.abs(y) / env; I_, J_, e_, a_, b_ = glass((X + 26 * ap) / (cell * 2.3), y / (1 + 0.5 * ap) / cell, seed + 300 + lay); q1, q2, q3 = rnd(I_, J_, 5), rnd(I_, J_, 6), rnd(I_, J_, 7); there = (q1 < amt * 0.42 * np.exp(-((f - 0.62) / 0.26) ** 2) * ss(0.02, 0.2, kc) * ss(1.0, 0.7, kc)) * (q2 > ap * 1.2 - 0.1) * (i > 0); gap = 0.13 + 0.10 * q2 + 0.35 * ap; face = np.clip(0.5 + a_ * np.cos(q3 * 6.28) + b_ * np.sin(q3 * 6.28), 0, 1)
        B.over(RAMP[0], ss(gap - 0.18, gap, e_) * there * 0.7); B.over(tone(0.12 + 0.40 * q3 ** 2 + 0.30 * face + 0.5 * ss(gap + 0.12, gap, e_) * face), ss(gap, gap + 0.05, e_) * there)
    crack = ss(1.0, 0.8, far + 0.3 * (r1 - 0.5)) * hurt * (1 - ap); wide = (0.25 + 0.95 * np.clip(1 - far, 0, 1)) * (0.6 + 0.7 * r1); free = np.clip(B.P[..., 3], 0, 1); g_ = np.where(free > 0.5, ed, ray); m = crack * ss(wide + 0.8, wide + 0.1, g_); B.over(np.where((g_ < wide * 0.7)[..., None], RAMP[0], tone(0.52 + 0.3 * r2)), m)
    if ap > 0.05: B.P *= (ss(8 * ap * ap - 0.4, 8 * ap * ap + 0.6, ed) * (r2 > ap * 1.1 - 0.15))[..., None]
    k = np.clip(X / tip, 0, 1); h = (0.5 + 3.4 * taper(k, 0.80, 0.8)) * (1 - 0.8 * ap); on = ss(0.05, 0.35, k) * (X < tip); B.over(RAMP[1], ss(h + 1.6, h + 0.4, np.abs(y)) * on * (1 - ap)); B.over(tone(0.70 + 0.30 * np.exp(-(y / (h * 0.55)) ** 2)), ss(h, h - 0.5, np.abs(y)) * on * (1 - min(1, 1.3 * ap)))
    B.light((0.55, 0.30, 0.95), 0.55 * np.exp(-np.abs(y) / 5) * on * (1 - ap)); o.P[...] = B.P

def frame(mode, i, seed=4):
    W_, H_ = SIZES[mode]; yy, xx = np.mgrid[0:H_ * K, 0:W_ * K].astype(float); x, y = (xx + .5) / K - W_ / 2, H_ / 2 - (yy + .5) / K; r, a = np.hypot(x, y), np.degrees(np.arctan2(y, x)); o = Layer(x.shape)
    if mode == "arc": u = (a + 132) / 262; R = 88.0; paint(o, u, R - 24 * (1 - np.clip(u, 0, 1)) ** 2.2 - r, lambda k: 66 * taper(k, 0.60, 0.8), math.radians(262) * R, i, seed, 42.0)
    elif mode == "ring":
        R = 95.0
        for t in (0, 1): u = (((a + 170) % 360) + 360 * t) / 430; paint(o, u, R * (0.46 + 0.54 * ss(0, 0.9, np.clip(u, 0, 1))) - r, lambda k: 50 * taper(k, 0.68, 0.8), math.radians(430) * R * 0.8, i, seed + 1, 32.0)
    else:
        thrust(o, x, y, i, seed)
    f = o.P.reshape(H_, K, W_, K, 4).mean((1, 3)); A = np.clip(f[..., 3], 0, 1); col = np.clip(f[..., :3] / np.maximum(A, 1e-4)[..., None], 0, 1); v = col.max(-1, keepdims=True); col = col * np.round(v * 12) / 12 / np.maximum(v, 1e-4); hard = np.where(A > 0.2, np.maximum(ss(0.2, 0.6, A), A * 0.7), A * 0.5)
    from qiart import blur
    lum = A * v[..., 0] ** 2; g = np.clip(blur(lum, 3) * 0.8 + blur(lum, 9) * 1.1, 0, 0.5); dark = blur(A, 6) * 0.30; h_ = np.clip(g + dark, 0, 0.55) * (1 - hard); gc = (np.array([0.50, 0.24, 0.92]) * g[..., None] + np.array([0.07, 0.02, 0.16]) * dark[..., None]) / np.maximum(g + dark, 1e-5)[..., None]                          # (its own dark about it, and the light of its edge in that)
    m = np.clip(np.minimum(np.minimum(np.arange(W_)[None] + 0.0, W_ - 1 - np.arange(W_)[None]), np.minimum(np.arange(H_)[:, None] + 0.0, H_ - 1 - np.arange(H_)[:, None])) / 5, 0, 1); al = hard + h_; col = (col * hard[..., None] + gc * h_[..., None]) / np.maximum(al, 1e-5)[..., None]
    return np.ascontiguousarray((np.clip(np.dstack([col, al * m]), 0, 1) * 255 + 0.5).astype(np.uint8))

def shapes(name=None): return {m: [frame(m, i) for i in range(NF)] for m in SIZES}
def _job(a): return frame(*a)

if __name__ == "__main__":
    import sys
    from multiprocessing import Pool
    from PIL import Image
    F = {"arc": (0, 1, 2, 4, 6, 8), "ring": (0, 1, 2, 4, 6, 8), "lance": (1, 2, 4, 6)}; J = [(m, i) for m in F for i in F[m]]
    with Pool(4) as p: R = dict(zip(J, p.map(_job, J, chunksize=1)))
    BG = (128, 146, 162, 255); o = Image.new("RGBA", (256 * 6, 256 * 2 + 128), BG)
    for y, m in enumerate(("arc", "ring")):
        for x, i in enumerate(F[m]): o.alpha_composite(Image.fromarray(R[m, i], "RGBA"), (256 * x, 256 * y))
    for x, i in enumerate(F["lance"]): o.alpha_composite(Image.fromarray(R["lance", i], "RGBA"), (320 * x, 512))
    o.save(sys.argv[1]); a = Image.new("RGBA", (256, 256), BG); a.alpha_composite(Image.fromarray(R["arc", 2], "RGBA")); a.resize((1024, 1024), 0).save(sys.argv[1].replace(".png", "_big.png"))
