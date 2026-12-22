"""The Azure Dragon's water and its lightning, drawn as an old woodblock print of the sea is: Prussian blue in flat, long
strands, an indigo line, and the bare paper for foam - which breaks into claws, each splitting into smaller ones, each hooked over.
Painted large and brought down to the flower sword-qi's own grain (208 pixels to a cut), so that all the cuts sit together.

    stroke(frame, kind)      one of N_STROKE frames of the cut: "cut", "great", "twin", "streak", "mosaic"
    surge(frame)             the thrust: a wave driven forward, its crests rolling back off its point like a ship's bow wave
    geyser(frame)            a column of water flung up, opening at its top into claws
    wall(frame)              a sea standing up in waves
    bolt(variant)            the N_BOLT frames of a stroke of lightning, from the cloud to the ground
    crawl(variant)           the N_BOLT frames of lightning running along under the cloud

    python3 tools/azureart.py out_dir        # sheets to look at
"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
from qiart import fbm, noise, smooth

INK = (13, 20, 44); NAVY = (17, 34, 76); DEEP = (22, 52, 106); ROYAL = (32, 82, 146); AZ = (62, 124, 180); CY = (124, 178, 206); LCY = (190, 216, 218); WHITE = (246, 240, 222)
SH2 = (132, 172, 194)                                                # (foam in its own shade)
INKS = np.array([INK, NAVY, DEEP, (27, 67, 126), ROYAL, (47, 103, 163), AZ, (93, 151, 193), CY, SH2, (157, 197, 212), LCY, (222, 228, 218), WHITE], float)      # (and the half-tones between them)
HOT = {"NAVY": (12, 30, 92), "ROYAL": (34, 92, 200), "AZ": (70, 150, 236), "CY": (138, 214, 250), "WHITE": (255, 255, 250)}      # (lightning: the same blues, lit)
N_STROKE, SIZE, OUT, SS = 16, 512, 256, 1                             # (painted SIZE across, brought down to OUT)
KINDS = ("cut", "great", "twin", "streak", "mosaic")
LINE = 1.6                                                           # (the outline, in painted pixels: )
D = math.pi / 180


class Pic:
    """A picture w x h pixels, painted at SS times that. Coordinates are in final pixels."""
    def __init__(self, w, h):
        self.w, self.h = w, h; self.oy = 0; self.rgb = np.zeros((h * SS, w * SS, 3)); self.a = np.zeros((h * SS, w * SS))
        self.yy, self.xx = np.mgrid[0:h * SS, 0:w * SS].astype(float); self.xx = (self.xx + 0.5) / SS; self.yy = (self.yy + 0.5) / SS
    def over(self, m, col, box=None):
        b = box or (slice(None), slice(None)); m = np.clip(m, 0, 1); a0 = self.a[b]; a1 = m + a0 * (1 - m); c = np.asarray(col, float)
        self.rgb[b] = np.where(a1[..., None] > 1e-6, (c * m[..., None] + self.rgb[b] * (a0 * (1 - m))[..., None]) / np.maximum(a1, 1e-6)[..., None], 0); self.a[b] = a1
    def _box(self, x0, y0, x1, y1):
        f = lambda v, n: int(max(0, min(n, v))); y0 += self.oy; y1 += self.oy; return (slice(f(math.floor(y0 * SS), self.h * SS), f(math.ceil(y1 * SS), self.h * SS)), slice(f(math.floor(x0 * SS), self.w * SS), f(math.ceil(x1 * SS), self.w * SS)))
    def line(self, pts, wid):
        """Coverage of a line of changing half-width along `pts`: (mask, box) - and how far to its left each pixel lies."""
        pts = np.asarray(pts, float); wid = np.asarray(wid, float); r = wid.max() + 2
        b = self._box(pts[:, 0].min() - r, pts[:, 1].min() - r, pts[:, 0].max() + r, pts[:, 1].max() + r); xx, yy = self.xx[b], self.yy[b]
        best = np.full(xx.shape, -9.0); side = np.zeros(xx.shape)
        if not xx.size: return best, side, b
        for (x0, y0), (x1, y1), w0, w1 in zip(pts[:-1], pts[1:], wid[:-1], wid[1:]):
            dx, dy = x1 - x0, y1 - y0; L = dx * dx + dy * dy or 1e-9; t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L, 0, 1); ex, ey = xx - x0 - t * dx, yy - y0 - t * dy
            w = w0 + (w1 - w0) * t; v = w - np.hypot(ex, ey); k = v > best; best = np.where(k, v, best); side = np.where(k, (dx * ey - dy * ex) / math.sqrt(L) / np.maximum(w, 0.3), side)
        return np.clip(best * SS * 0.7 + 0.5, 0, 1), side, b
    def draw(self, pts, wid, col, ink=0.0, ink_col=INK):
        if ink: m, _, b = self.line(pts, np.asarray(wid, float) + ink); self.over(m, ink_col, b)
        m, s, b = self.line(pts, wid); self.over(m, col, b); return m, s, b
    def grain(self):
        """The block's own grain in the dark inks, pulled a little uneven."""
        dark = 1 - self.rgb.mean(axis=-1) / 255; g = fbm(self.xx * 0.030 + 0.5 * fbm(self.xx * 0.01, self.yy * 0.02, 3, 2), self.yy * 0.55, 91, 3); self.rgb = np.clip(self.rgb * (1 + (g - 0.5) * 0.34 * dark)[..., None] + (dark * np.clip(g - 0.60, 0, 1) * 90)[..., None], 0, 255)
    def small(self, w, h):
        """Brought down to w x h, colours weighed by what covers them."""
        pm = np.concatenate([self.rgb * self.a[..., None], self.a[..., None] * 255], axis=-1).astype(np.float32); q = np.stack([np.asarray(Image.fromarray(pm[..., i]).resize((w, h), Image.BOX)) for i in range(4)], axis=-1); a = q[..., 3] / 255; return q[..., :3] / np.maximum(a, 1e-4)[..., None], a
    def out(self, w, h):
        c, a = self.small(w, h); o = np.zeros((h, w, 4), np.uint8); o[..., :3] = np.clip(c, 0, 255); o[..., 3] = np.clip(a * 255, 0, 255); o[o[..., 3] < 6] = 0; return o
    def pixels(self, w, h):
        """The same picture in pixels: every one of them wholly there or not, in one of the print's own inks, and a line of ink round it all."""
        c, a = self.small(w, h); on = a > 0.42; soft = np.stack([np.asarray(Image.fromarray(c[..., i].astype(np.float32)).resize((w // 3, h // 3), Image.BOX).resize((w, h), Image.BILINEAR)) for i in range(3)], axis=-1)
        c = c + 0.22 * (c - soft); d = ((c[:, :, None, :] - INKS[None, None]) ** 2 * np.array([0.8, 1.2, 1.0])).sum(-1); o = np.zeros((h, w, 4), np.uint8); o[..., :3] = INKS[d.argmin(-1)]; o[..., 3] = on * 255
        ring = np.zeros_like(on)
        for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)): n = np.roll(on, (dy, dx), (0, 1)); ring |= n
        ring &= ~on; ring[[0, -1]] = False; ring[:, [0, -1]] = False; o[ring] = (*INK, 255); o[o[..., 3] == 0] = 0; return o


def _curl(x, y, a, L, turn, n=16):
    """A finger of foam: from (x, y) along angle `a` (radians, y down), curling tighter and tighter through `turn` radians."""
    pts = [(x, y)]
    for i in range(n):
        t = i / (n - 1); a += turn * (0.35 + 1.9 * t * t) / n; x += math.cos(a) * L / n * (1 - 0.35 * t); y += math.sin(a) * L / n * (1 - 0.35 * t); pts.append((x, y))
    return np.array(pts)


def _key(table, frame, n):
    """The keys of a picture's course, taken at frame `frame` of `n`: a smooth curve through them (it never corners, never overshoots). Also returns the frame it would be among the keys."""
    f = frame / (n - 1) * (len(table) - 1); t = np.array(table, float); i = min(len(t) - 2, int(f)); u = f - i; d = np.diff(t, axis=0); pad = np.concatenate([d[:1], d, d[-1:]]); a_, b_ = pad[:-1], pad[1:]
    m = np.where(a_ * b_ > 0, 2 * a_ * b_ / np.where(a_ + b_ == 0, 1, a_ + b_), 0); v = (2 * u ** 3 - 3 * u * u + 1) * t[i] + (u ** 3 - 2 * u * u + u) * m[i] + (3 * u * u - 2 * u ** 3) * t[i + 1] + (u ** 3 - u * u) * m[i + 1]; return [float(x) for x in v], f


def breakers(P, items, side, toward):
    """Foam as it lives. Every item (x, y, way off the water, size, seed, age) is one claw of the crest with a life of its own: it is thrown up,
    splits, hooks over further and further as it rolls on, and from about age 0.6 its root lets go of the water: the hooks fly off on the way they
    were thrown, smaller and smaller, until nothing is left at 1. They are all one white shape inside one thin line, as a block is cut; then a
    few blue lines within it follow their curl, and there is shade under the crest, on the side of `toward`."""
    limbs = []; vein = []; crest = []
    for x, y, a, size, seed, age in items:
        if age <= 0.02 or age >= 1: continue
        fr = random.Random(seed); up = math.sin(math.pi / 2 * min(1, age / 0.36)) ** 1.3; loose = min(1, max(0, (age - 0.5) / 0.5)) ** 1.25; size = size * fr.uniform(0.75, 1.25); sz = size * (0.2 + 0.86 * up) * (1 - 0.6 * loose ** 1.6)
        if sz < 0.14: continue
        a -= side * (0.62 * (age - 0.36) + fr.uniform(-0.08, 0.08)); go = size * 62 * (1 - math.exp(-2.2 * loose)) * fr.uniform(0.75, 1.25); x += math.cos(a - side * 0.5) * go; y += math.sin(a - side * 0.5) * go; bend = fr.uniform(2.7, 3.9) * (0.5 + 0.85 * age); root = 0.75 * loose
        def claw(x, y, a, L, w, depth, bend):
            m_ = 15 if depth == 0 else 10; pts = _curl(x, y, a, L, -bend * side, m_); t = np.linspace(0, 1, len(pts)); i0 = int(root * len(pts)) if depth == 0 else 0; ww = w * (1 - t) ** 0.8 + 0.55
            if i0: ww = ww * np.clip((np.arange(len(pts)) - i0 + 1) / 4, 0, 1)
            limbs.append((pts[i0:], ww[i0:]))
            if depth == 0 and not i0: vein.append((pts[1:m_ - 3], w))
            if depth == 2 or L < 9: return
            for j in range(4 if depth == 0 else 2):                                                                # (off its outer side, one after another towards the tip)
                i = int(len(pts) * (0.16 + 0.19 * j + fr.uniform(-0.04, 0.04))) if depth == 0 else 2 + 3 * j; i = min(i, len(pts) - 2); d = pts[i + 1] - pts[i]; aa = math.atan2(d[1], d[0]) + side * fr.uniform(0.55, 0.95); k_ = (fr.uniform(0.34, 0.5), fr.uniform(0.75, 1.05))
                if i >= i0: claw(*pts[i], aa, L * k_[0] * (1 - 0.1 * j), w * (1 - i / len(pts)) ** 0.8 * 0.72 + 0.4, depth + 1, bend * k_[1])
        claw(x, y, a, 70 * sz, 6.0 * sz, 0, bend)
        if loose < 0.55:
            tx, ty = -math.sin(a), math.cos(a)
            for s_ in (-6, 0, 6): crest.append((x + tx * s_ - math.cos(a) * 7 * sz * fr.random(), y + ty * s_ - math.sin(a) * 7 * sz * fr.random(), 6.4 * sz * fr.uniform(0.6, 1.25) * (1 - 1.7 * loose), fr.random()))
    big = [(np.array([(x, y), (x + 0.1, y)]), np.array([R_, R_])) for x, y, R_, _ in crest if R_ > 0.8] + [(p_, w_) for p_, w_ in limbs if len(p_) > 1]
    for add, col in ((1.25, INK), (0, WHITE)):
        for pts, w in big:
            mk, _, bx = P.line(pts, w + add); P.over(mk, col, bx)
    for x, y, R_, eye in crest:                                                                                    # (under the crest: a thin shade where it leaves the water, and small blue eyes in it)
        if R_ < 0.8: continue
        ix, iy = toward[0] - x, toward[1] - y; l = math.hypot(ix, iy); b_ = P._box(x - R_, y - R_, x + R_, y + R_); d = np.hypot(P.xx[b_] - x, P.yy[b_] - y); d2 = np.hypot(P.xx[b_] - x + ix / l * R_ * 0.5, P.yy[b_] - y + iy / l * R_ * 0.5); P.over(np.clip((R_ - d) * 2, 0, 1) * np.clip((d2 - R_ * 1.12) * 2, 0, 1), SH2, b_)
        if R_ > 3.4 and eye < 0.7: P.draw([(x, y), (x - iy / l * R_ * 0.5, y + ix / l * R_ * 0.5)], [0.9, 0.5], ROYAL)
    for pts, w in vein:
        if w > 2.2:
            tt_ = np.linspace(0, 1, len(pts)); d = np.gradient(pts, axis=0); nn = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
            for o_, wd_ in ((-0.38, 0.75), (0.15, 0.5)): P.draw(pts + nn * (w * (1 - tt_) ** 0.8 * o_ * side)[:, None], wd_ * np.sin(np.pi * np.clip(tt_ * 0.9 + 0.08, 0, 1)) + 0.1, AZ if o_ < 0 else SH2)


def lives(T, born, span=0.6):
    """How far on in its life a claw thrown up at `born` is at time T (0..1 of the picture's course) - and the one that rises in its place as it goes."""
    return ((T - born) / span, 0), ((T - born - span * 0.55) / span, 1)


def foam(P, edge, out, run, size, toward, fr, step=15, T=None):
    """Foam breaking along `edge` (tail to head; `out` and `run` the unit ways off the water and onward, `size` how great it is at each point), at
    time T of its course: crest after crest of it thrown up, rolling over and torn off. Without T it stands as it is at its height."""
    edge, out, run, size = (np.asarray(v, float) for v in (edge, out, run, size)); arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(edge, axis=0).T))]); base = fr.randrange(1 << 28)
    if arc[-1] < 8 or size.max() < 0.12: return
    side = 1 if np.median(run[:, 0] * out[:, 1] - run[:, 1] * out[:, 0]) > 0 else -1; items = []; n = int(arc[-1] / step)
    for k in range(n):                                                     # (counted back from the head, so each keeps its place as the wave runs out)
        r_ = random.Random(base + 31 * k); v = arc[-1] - step * (k + 0.35 + 0.3 * r_.random()); i = int(np.clip(np.searchsorted(arc, v), 0, len(edge) - 1)); z = k / n
        for age, g in ([(0.45, 0)] if T is None else lives(T, -0.10 + 0.30 * (1 - z) + 0.05 * r_.random(), 0.72)):
            lean = 0.45 + 0.5 * r_.random() + 0.35 * z; d = out[i] * math.cos(lean) + run[i] * math.sin(lean); items.append((*(edge[i] - out[i] * 3), math.atan2(d[1], d[0]), size[i] * (1 if not g else 0.85), base + 31 * k + 7 * g, age))
    breakers(P, items, side, toward)


# the sweep: where its tail and its head are (degrees, counter-clockwise from the right), how full it is, how far its foam has grown, how far gone it is
SWEEP = [(-52, 22, 0.42, 0.12, 0), (-64, 66, 0.8, 0.42, 0), (-72, 98, 1.0, 0.75, 0), (-66, 112, 1.06, 1.0, 0), (-44, 119, 1.0, 1.08, 0.12), (-12, 123, 0.86, 1.05, 0.34), (24, 126, 0.62, 0.9, 0.62), (58, 128, 0.36, 0.66, 0.88)]
FORM = {  # thickness, foam, streamers, strands, radius, phase
    "cut": (0.23, 1.0, 4, 11, 0.62, 0), "great": (0.31, 1.3, 5, 15, 0.60, 3), "twin": (0.15, 0.8, 2, 7, 0.60, 7), "streak": (0.15, 0.62, 6, 9, 0.64, 11), "mosaic": (0.27, 1.45, 3, 12, 0.60, 17)}


def stroke(frame, kind="cut"):
    P = Pic(SIZE, SIZE); c = SIZE / 2; TK, FO, NS, NL, R0, SEED = FORM[kind]; T = frame / (N_STROKE - 1); (lo, hi, full, foam, gone), f7 = _key(SWEEP, frame, N_STROKE); rnd = random.Random(900 + SEED)
    wide = kind in ("great", "mosaic"); R0 *= 0.76 if wide else 0.86; TK, FO = (TK * 0.90, FO * 0.8) if wide else (TK, FO)               # (room for the foam)
    X, Y = P.xx - c, c - P.yy; r = np.hypot(X, Y) / c; ang = np.degrees(np.arctan2(Y, X)); u = (ang - lo) / (hi - lo)
    prof = lambda q: np.clip(q, 0, 1) ** 0.85 * np.clip((1 - q) / 0.2, 0, 1) ** 0.6 * 1.12 * (1 + 0.05 * np.sin(np.clip(q, 0, 1) * 9 - T * 8) * smooth(0.15, 0.4, np.clip(q, 0, 1)))                 # (swells run up it; a needle at the tail, its belly near the head)
    at = lambda deg, rr: (c + math.cos(deg * D) * rr * c, c - math.sin(deg * D) * rr * c)
    # ---- streamers peeling off the outer side, each its own long blade, lagging and lifting further away the later it is
    for k in range(NS):
        q = (k + 1) / NS; off = TK * full * (0.36 + 0.34 * q) + (0.02 + 0.016 * f7) * q; a0 = lo - 2 + (17 * k * 1.7) % 23; a1 = hi - 14 - (31 * k + 9) % 47
        if a1 - a0 < 14: continue
        t = np.linspace(0, 1, 40); A = a0 + (a1 - a0) * t; rr = R0 + off * (0.55 + 0.5 * np.sin(np.pi * (0.1 + 0.7 * t))) + 0.09 * q * (1 - t) ** 2.2 - 0.03 * (1 - q) * t + 0.014 * np.sin(A * 0.06 + k * 2)
        pts = [at(x, min(0.985, y)) for x, y in zip(A, rr)]; w = (8.5 - 5.2 * q + 3.0 * (k % 2)) * full * np.sin(np.pi * t ** 0.8) ** 0.9 * (1 + TK) + 0.2
        P.draw(pts, w, (DEEP, ROYAL, ROYAL, DEEP, AZ, DEEP)[k % 6], 1.5); P.draw(np.array(pts), w * 0.32, (CY, WHITE, CY, AZ, WHITE, LCY)[k % 6])
    # ---- a touch of the open sea: two low waves running along its back, rising out of the water, leaning over and sinking into it again
    rim = lambda q: R0 + 0.03 - TK * 0.55 + 0.02 * (1 - q) ** 2 + TK * full * float(prof(np.array(q))); Rm = R0 + TK * 0.35
    sea = np.array([rim(q) for q in np.linspace(0, 1, 60)]); sea = np.convolve(np.pad(sea, 6, mode="edge"), np.ones(13) / 13, "valid")
    def bent(pts):                                                   # (along the arc in pixels, and up off it) -> on the picture
        A = pts[:, 0] / (Rm * c) / D; q = np.clip((A - lo) / max(1, hi - lo), 0, 1); r_ = np.interp(np.clip(q, 0.02, 0.86), np.linspace(0, 1, 60), sea) - 0.035 - pts[:, 1] / c; return np.stack([c + np.cos(A * D) * r_ * c, c - np.sin(A * D) * r_ * c], 1)
    for k in (1, 0):
        t_ = T - 0.10 - 0.07 * k; h = (46, 32)[k] * {"great": 1.0, "mosaic": 0.9, "cut": 1.0, "twin": 0.8, "streak": 0.7}[kind] * smooth(-0.02, 0.34, t_) * (1 - 0.8 * smooth(0.5, 0.95, t_))
        if h < 5: continue
        head = lo + (hi - lo) * (0.70 - 0.27 * k) + 12 * T; b_, f_ = rear(head * D * Rm * c, 0.42, 0, h, 92 - 16 * k, 52 - 10 * k, 1, 0.1 + 0.85 * smooth(0.2, 0.9, t_)); sheet(P, bent(b_), bent(f_), 37 + SEED + 9 * k, 0.50 * FO ** 0.5 * smooth(0.0, 0.2, t_), T * 6 + k, 0.55, 6, T=max(0.02, 0.05 + 0.95 * t_))
    # ---- the body
    def body(shift, phase, tk, dim=1.0):
        q = np.clip(u, 0, 1); th = tk * full * prof(q); wob = shift * np.sin(q * 5.2 + phase) if shift else 0; ri = R0 + 0.03 - tk * 0.55 + wob + 0.02 * (1 - q) ** 2; g = (r - ri) / np.maximum(th, 1e-4); px = 1 / c
        inside = np.minimum((r - ri) / px, (ri + th - r) / px) * 0.9; on = (u > 0) & (u < 1); P.over(np.clip(inside + 2.4, 0, 1) * on * (th > 0.004), INK); m = np.clip(inside + 0.5, 0, 1) * on * (th > 0.004)
        # strands: long, thin, running with the sweep, drifting across it as they go
        arc = np.radians(ang) * 3.0 - 0.9 * T; v = g + 0.10 * (fbm(arc * 1.1, g * 2.0, 5 + SEED, 3) - 0.5) + 0.05 * np.sin(arc * 2.2 + SEED)
        s1 = noise(arc * 0.55 + 3, v * NL * 0.62, 21 + SEED); s2 = noise(arc * 1.0, v * NL * 1.7, 33 + SEED); tone = 0.62 * s1 + 0.38 * s2
        tone = tone + 0.42 * (0.42 - g) * (g < 0.42) * 2 - 0.15 * smooth(0.45, 0.75, g) + 0.18 * smooth(0.86, 1.0, g)       # (light lies on the inner side, the belly is deep, the far rim catches a little)
        for lim, col in ((-9, NAVY), (0.40, DEEP), (0.54, ROYAL), (0.665, AZ), (0.79, CY)): P.over(m * np.clip((tone - lim) * 60, 0, 1), col)
        e = np.abs(((tone - 0.54) % 0.125) - 0.0625); P.over(m * (tone > 0.5) * np.clip((e - 0.056) * 260, 0, 1) * 0.55, NAVY)                     # (a fine dark line where one strand lies over the next)
        # brush lines laid over it: each begins fine, swells, ends fine
        for k in range(NL):
            f0 = 0.16 + 0.74 * (k + rnd.random() * 0.7) / NL; a = rnd.uniform(0.02, 0.42); b = min(0.99, a + rnd.uniform(0.3, 0.55)); a, b = a + 0.10 * T * (1 - a), b + 0.10 * T * (1 - b); t = np.linspace(a, b, 34); th_ = tk * full * prof(t); s_ = (t - a) / (b - a)
            gg = f0 + 0.10 * np.sin(t * 5 + k * 1.7) * (0.4 + t); rr = R0 + 0.03 - tk * 0.55 + (shift * np.sin(t * 5.2 + phase) if shift else 0) + 0.02 * (1 - t) ** 2 + th_ * np.clip(gg, 0.05, 0.95)
            w = np.sin(np.pi * s_ ** 1.25) ** 1.2 * rnd.uniform(1.0, 2.5) * (th_ > 0.02) * min(1, full); mk, _, bx = P.line([at(lo + (hi - lo) * x, y) for x, y in zip(t, rr)], w); P.over(mk * m[bx], (WHITE, LCY, WHITE, CY, INK, WHITE)[k % 6], bx)
        # the edge itself: white, then ice, then cyan, broken once where the blade bites
        for wd, col in ((0.20, CY), (0.135, WHITE)): P.over(m * np.clip((wd * (0.55 + 0.75 * np.sin(np.pi * np.clip(q * 0.94 + 0.05, 0, 1))) - g) * th / px * 0.9 + 0.5, 0, 1), col)
        return ri, th
    if kind == "twin": body(0.05, 0.4, TK * 1.05); body(0.05, 0.4 + math.pi, TK)
    else: body(0, 0, TK)
    # ---- the foam breaking over the head: the crest splits into claws, each splitting again, every tip hooked over. All of them are
    # one white shape inside one thin line, as a block is cut; then a few blue lines within it follow their curl
    # (each claw is born near the head as it goes by, stays with the water it broke from and falls behind the head with it, and there goes through its life)
    n = int((17 if kind != "streak" else 13) * (0.8 + 0.25 * FO)); items = []; tt = np.linspace(0, 1, 201); hh = np.array([_key(SWEEP, x * (N_STROKE - 1), N_STROKE)[0][1] for x in tt]); hh = np.maximum.accumulate(hh + tt * 1e-3)
    for k in range(n):
        r_ = random.Random(77 + SEED + 13 * k); z = (k + 0.5) / n; A0 = 14 + 112 * z + r_.uniform(-2, 2); born = float(np.interp(A0, hh, tt)) * 0.9 - 0.05 + r_.uniform(-0.02, 0.02)
        age = (T - born) / (0.86 - 0.10 * z + 0.30 * max(0, z - 0.7)); A = A0 - 4 - 9 * max(0, age) + 10 * T; q = min(0.965, (A - lo) / max(1, hi - lo))
        if q < 0.12: continue
        size = 0.86 * FO ** 0.8 * (0.62 + 0.5 * math.sin(math.pi * min(1, 0.16 + 0.80 * z))) * (0.6 + 0.4 * min(1, full))
        out = -A * D; x, y = at(A, rim(q) - 0.025); items.append((x, y, out - 0.62 - 0.25 * r_.random(), size, 77 + SEED + 13 * k, age))
    items.sort(key=lambda i: i[5]); breakers(P, items, 1, (c, c))
    # ---- going: it opens from the tail and along its strands
    if gone:
        hole = fbm(np.radians(ang) * 5.0, r * 26, 61 + SEED, 3); k = smooth(gone * 1.02 - 0.13, gone * 1.02 - 0.10, hole * 0.62 + 0.42 * np.clip(u, 0, 1)); P.a *= k
    P.grain(); return P.pixels(OUT, OUT)


# ---------------------------------------------------------------- waves along any line
def spline(ctl, n=70):
    """A smooth line through the control points (Catmull-Rom), its points evenly spaced."""
    c = np.array([ctl[0]] + list(ctl) + [ctl[-1]], float); out = []
    for i in range(1, len(c) - 2):
        for t in np.linspace(0, 1, 24, endpoint=False): p0, p1, p2, p3 = c[i - 1:i + 3]; out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out = np.array(out + [c[-2]]); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(out, axis=0).T))]); q = np.linspace(0, d[-1], n); return np.stack([np.interp(q, d, out[:, 0]), np.interp(q, d, out[:, 1])], 1)


def wave(P, line, wid, side, seed, lo=0.0, hi=1.0, crest=0.0, ph=0.0, fo=0.55, strands=9, root=False, T=None):
    """A length of water along `line`, `wid` its half-width (a function of 0..1), drawn from `lo` to `hi` of it: flat strands of ink, a bare edge
    on its hollow side (`side` -1 or 1: which side is the back), and `crest` the size of the foam breaking along the back over its last `fo`."""
    n = len(line); t = np.linspace(0, 1, n); q = np.clip((t - lo) / max(hi - lo, 1e-3), 0, 1); on = (t >= lo) & (t <= hi)
    if on.sum() < 5: return
    d = np.gradient(line, axis=0); d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]; nn = np.stack([d[:, 1], -d[:, 0]], 1) * side; w = wid(t) * (1 if root and lo == 0 else np.clip(q / 0.35, 0, 1) ** 0.8) * np.clip((1 - q) / (0.16 + 0.5 * max(0, 0.7 - crest) * (hi < 1)), 0, 1) ** 0.6
    L, tv, W, N_ = line[on], t[on], w[on], nn[on]; rnd = random.Random(seed); P.draw(L, W + 0.4, NAVY, LINE); lay = lambda g: L + N_ * (W * g)[:, None]
    K = strands
    for k in range(K):                                               # the strands, from the hollow side out to the back
        g0 = -0.62 + 1.42 * (k + 0.5) / K; tone = noise(np.array([k * 0.9 + seed]), np.array([1.5]), 5)[0]; col = (DEEP, ROYAL, DEEP, AZ, ROYAL)[int(tone * 4.99)]; g = g0 + 0.09 * np.sin(tv * 9 + k * 1.3 - ph); a = rnd.uniform(0, 0.25); b_ = rnd.uniform(0.8, 1.0); s_ = np.clip((np.linspace(0, 1, len(tv)) - a) / (b_ - a), 0, 1)
        P.draw(lay(g), W * (0.86 / K) * np.sin(np.pi * s_ ** 0.8) ** 0.7, col)
    for g0, wd, col in ((-0.64, 0.24, CY), (-0.80, 0.18, WHITE), (0.34, 0.045, WHITE), (-0.05, 0.05, LCY)):
        s_ = np.linspace(0, 1, len(tv)); P.draw(lay(g0 + (0.07 * np.sin(tv * 7 - ph) if g0 > -0.5 else 0)), W * wd * np.sin(np.pi * (0.04 + 0.92 * s_)) ** 0.7, col)
    if crest < 0.12: return
    k = slice(int(len(tv) * (1 - fo)), None); e_ = np.linspace(0, 1, len(tv[k])); foam(P, (L + N_ * W[:, None] * 0.7)[k], N_[k], d[on][k], crest * (0.42 + 0.72 * np.sin(np.pi * np.clip(0.1 + 0.68 * e_, 0, 1))) * np.clip(e_ / 0.12, 0.2, 1), tuple(L[len(L) // 2] - N_[len(L) // 2] * 60), random.Random(seed + 77), T=getattr(P, 'T', None) if T is None else T)


def _tear(P, gone, along, seed=61, up=False):
    """It goes from `along` = 0 to 1, parting along its strands (which run across the picture, or `up` it) into threads."""
    if gone: hole = fbm(P.xx * (0.12 if up else 0.028) + (0 if up else P.yy * 0.022), P.yy * (0.018 if up else 0.075) + (0 if up else P.xx * 0.020), seed, 3); P.a *= smooth(gone * 1.1 - 0.16, gone * 1.1 - 0.10, hole * 0.6 + 0.5 * np.clip(along, 0, 1))


def sheet(P, back, front, seed, crest=0.0, ph=0.0, fo=0.5, strands=9, T=None, lip=1.0, foot=True):
    """A body of water, not a rope of it: all that lies between its `back` (the long slope it climbs by) and its `front` (the hollow it
    curls over), two curves from the ground to the lip. The strands run between them, close together at the lip and spread wide at the foot, so it
    swells out of the sea it stands in; light along the hollow, dark in the belly. `crest`: the foam breaking along the back's last `fo` and over the lip."""
    n = len(back); t = np.linspace(0, 1, n); gap = np.hypot(*(front - back).T); at = lambda g: back + (front - back) * np.asarray(g)[..., None]; r_ = random.Random(seed)
    def fill(grow, col):
        im = Image.new("L", (P.w * 2, P.h * 2)); c = np.concatenate([back, front[::-1]]); ImageDraw.Draw(im).polygon([((x) * 2, (y + P.oy) * 2) for x, y in c], fill=255); m = np.asarray(im.resize((P.w, P.h), Image.BOX)).astype(float) / 255
        P.over(m, col); return m
    for c_ in (back, front): P.draw(c_, np.full(n, LINE + 0.5), INK)
    body = fill(0, NAVY)
    for k in range(strands):                                             # long flat strands, each widening toward the foot, weaving a little as they flow
        g0 = (k + 0.5) / strands; tone = noise(np.array([k * 0.9 + seed]), np.array([1.5]), 5)[0]; a, b_ = r_.uniform(0, 0.25), r_.uniform(0.82, 1.0); u = np.clip((t - a) / (b_ - a), 0, 1); g = np.clip(g0 + 0.055 * np.sin(t * 7 + k * 1.4 - ph) * (0.4 + t), 0.03, 0.97)
        P.draw(at(g), gap * (0.44 / strands) * np.sin(np.pi * u ** 0.8) ** 0.6, (DEEP, ROYAL, DEEP, AZ, ROYAL, DEEP)[int(tone * 5.99)])
    for k in range(strands):                                             # and fine brush lines over them
        g0 = r_.uniform(0.05, 0.8); a = r_.uniform(0, 0.45) ; u = np.clip((t - a) / r_.uniform(0.35, 0.6), 0, 1); g = np.clip(g0 + 0.06 * np.sin(t * 6 + k * 2.1 - ph), 0.02, 0.98); P.draw(at(g), r_.uniform(0.9, 2.2) * np.sin(np.pi * u) ** 1.2 - 0.3 * (u <= 0), (WHITE, CY, INK, LCY, CY, WHITE)[k % 6])
    for g0, wd, col in ((0.86, 0.085, AZ), (0.915, 0.07, CY), (0.965, 0.055, WHITE)):   # (the light in its hollow)
        P.draw(at(np.full(n, g0) + 0.01 * np.sin(t * 5 - ph)), np.minimum(gap * wd, 9) * np.sin(np.pi * np.clip(t * 0.86 + 0.12, 0, 1)) ** 0.6, col)
    P.a *= 1
    if crest < 0.12: return
    k0 = int(n * (1 - fo)); L = back[k0:]; d = np.gradient(back, axis=0)[k0:]; d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]; o = L - front[k0:]; nn = np.stack([d[:, 1], -d[:, 0]], 1); nn = nn * np.sign((nn * o).sum(1).sum() or 1); e_ = np.linspace(0, 1, len(L))
    foam(P, L, nn, d, crest * (0.40 + 0.75 * np.sin(np.pi * np.clip(0.08 + 0.70 * e_, 0, 1))) * np.clip(e_ / 0.15, 0.15, 1), tuple(L[len(L) // 2] - nn[len(L) // 2] * 60), random.Random(seed + 77), T=getattr(P, "T", None) if T is None else T)


def _swell(x0, x1, y, amp, ph, n=60): x = np.linspace(x0, x1, n); return np.stack([x, y + amp * np.sin(x * 0.021 + ph) + amp * 0.5 * np.sin(x * 0.047 - ph * 1.3)], 1)
def rear(x, foot, y, h, wide, over, sd=1, fall=0.0):
    """The two curves of a wave standing on the line `foot`..: its crest `h` high above it at `x`, its foot `wide` behind and before, its lip thrown `over` to side `sd` and let down by `fall` (0..1)."""
    X = lambda v: x + sd * v; dn = h * (0.20 + 0.62 * fall)
    back = spline([(X(-wide * 1.25), y + 6), (X(-wide * 0.80), y - h * 0.13), (X(-wide * 0.36), y - h * 0.55), (X(-wide * 0.02), y - h * 0.93), (X(over * 0.45), y - h * (1.0 - 0.04 * fall)), (X(over * 0.86), y - h * (0.90 - 0.20 * fall)), (X(over * (1.04 + 0.05 * fall)), y - h + dn)], 90)
    front = spline([(X(wide * foot), y + 6), (X(wide * foot * 0.62), y - h * 0.10), (X(wide * 0.18), y - h * 0.40), (X(wide * 0.14 + over * 0.10), y - h * 0.68), (X(over * 0.44), y - h * 0.86), (X(over * 0.74), y - h * (0.84 - 0.18 * fall)), (X(over * (1.0 + 0.05 * fall)), y - h + dn)], 90)
    return back, front


# ---------------------------------------------------------------- the thrust: a great wave running at the foe. It swells out of the ground behind, climbs, rears at its head and falls over
N_SURGE, SURGE, SURGE_OUT = 15, (600, 280), (264, 123)
def surge(frame):
    P = Pic(*SURGE); T = (frame + 0.6) / N_SURGE; P.T = 0.04 + 0.92 * T; ph = T * 6; e = 1 - (1 - min(1, T / 0.55)) ** 2.2; gone = max(0, (T - 0.60) / 0.40); y = 262 + 26 * gone ** 1.6; x = 150 + 268 * e + 22 * max(0, T - 0.55); h = (70 + 148 * smooth(0.0, 0.48, T)) * (1 - 0.34 * gone ** 1.5); fall = smooth(0.34, 0.95, T); cr = smooth(0.02, 0.3, T) * 1.15
    P.yy -= 0
    # those that follow it: lower, further back, each a little later in its rise
    for k, (dx, kh, w, seed) in enumerate(((-208, 0.40, 88, 29), (-118, 0.62, 104, 23))):
        T2 = max(0, T - 0.10 * (2 - k)); b, f = rear(x + dx + 26 * T, 0.75, y, max(24, h * kh * smooth(0, 0.3, T2 + 0.08)), w, 74 * kh + 26, 1, smooth(0.3, 1.0, T2) * 0.9); sheet(P, b, f, seed, cr * 0.62 * kh ** 0.3, ph + k, 0.5, 6, T=max(0.02, P.T - 0.06 * (2 - k)))
    b, f = rear(x, 0.62, y, h, 168, 122, 1, fall); b[:, 0] = np.maximum(b[:, 0], 4 + 0.2 * (b[:, 0] - 4)); sheet(P, b, f, 37, cr, ph, 0.56, 12)
    # the sea it runs on, drawn thin before and behind
    for q, (dy, w, col) in enumerate(((-3, 8, 13), (6, 9, 17))):
        ln = _swell(max(6, x - 330 - 20 * q), min(590, x + 150 + 26 * q), y + dy - 4, 3, ph + q * 2); wave(P, ln, lambda t, w=w: w * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.7, 1, col, 0, 1, 0, ph, strands=4)
    _tear(P, gone, 0.25 + 0.75 * P.xx / SURGE[0]); P.grain(); return P.pixels(*SURGE_OUT)


# ---------------------------------------------------------------- the burst: water thrown straight up, a crown of sheets opening like a flower, each falling over outward
N_GEYSER, GEYSER, GEYSER_OUT = 16, (380, 560), (161, 237)
def geyser(frame):
    P = Pic(*GEYSER); T = (frame + 0.6) / N_GEYSER; P.T = 0.05 + 0.9 * T; W, H = GEYSER; c = W / 2; ph = T * 6; rise = 1 - (1 - min(1, T / 0.42)) ** 2.4; drop = max(0, T - 0.46) / 0.54; H = H + 200 * drop ** 2.2; cr = smooth(0.0, 0.25, T) * 1.1; opn = 0.35 + 0.65 * smooth(0.05, 0.75, T); gone = max(0, (T - 0.66) / 0.34)
    for x0, wb, h, lean, sd, seed, cs, late in ((-20, 58, 330, 104, -1, 53, 0.75, 0.05), (22, 60, 372, 112, 1, 67, 0.78, 0.03), (0, 78, 470, 74, 1, 71, 1.0, 0.0), (-30, 62, 224, 88, -1, 83, 0.62, 0.09), (34, 62, 196, 92, 1, 89, 0.62, 0.11)):
        r2 = 1 - (1 - min(1, max(0, T - late) / 0.42)) ** 2.4; hh = h * r2; L = lean * opn; x = c + x0; X = lambda v: x + sd * v; f_ = smooth(0.3, 0.95, T - late)
        if hh < 20: continue
        back = spline([(X(-wb), H + 6), (X(-wb * 0.62), H - hh * 0.22), (X(-wb * 0.40), H - hh * 0.55), (X(-wb * 0.10 + L * 0.12), H - hh * 0.86), (X(L * 0.52), H - hh), (X(L * 0.94), H - hh * (0.95 - 0.10 * f_)), (X(L * 1.22), H - hh * (0.84 - 0.22 * f_))], 90)
        front = spline([(X(wb), H + 6), (X(wb * 0.60), H - hh * 0.20), (X(wb * 0.46), H - hh * 0.50), (X(wb * 0.40 + L * 0.22), H - hh * 0.74), (X(L * 0.66), H - hh * 0.89), (X(L * 0.96), H - hh * (0.88 - 0.10 * f_)), (X(L * 1.18), H - hh * (0.83 - 0.22 * f_))], 90)
        sheet(P, back, front, seed, cr * cs, ph, 0.46, 8 if h > 300 else 6, T=max(0.02, P.T - late))
    for sd in (-1, 1): x = np.linspace(0, 1, 26); foam(P, np.stack([c + sd * (8 + (60 + 90 * rise) * x), GEYSER[1] - 5 - 0 * x], 1), np.array([[0, -1.0]] * 26), np.array([[sd, 0.0]] * 26), min(1, cr + 0.2) * (0.85 - 0.4 * x) * (1 - 0.6 * gone), (c, GEYSER[1] + 60), random.Random(47 + sd), T=P.T)
    _tear(P, gone, 1 - P.yy / GEYSER[1], up=True); P.grain(); return P.pixels(*GEYSER_OUT)


# ---------------------------------------------------------------- the wall: a sea standing up, great waves one behind another, breaking across each other
N_WALL = 16
def wall(frame):
    P = Pic(SIZE, SIZE); T = (frame + 0.6) / N_WALL; P.T = 0.04 + 0.92 * T; ph = T * 6; up = 1 - (1 - min(1, T / 0.5)) ** 2.2; gone = max(0, (T - 0.64) / 0.36); H = SIZE - 20 + 130 * gone ** 1.8; cr = smooth(0.0, 0.3, T) * 1.1
    P.over(np.clip(P.yy - (H - 90 * up + 10 * np.sin(P.xx * 0.02 + ph)), 0, 1), NAVY)
    for x, h, w, ov, sd, seed, cs, late in ((176, 372, 150, 104, 1, 83, 0.7, 0.05), (384, 400, 150, 104, -1, 89, 0.75, 0.08), (66, 262, 130, 96, 1, 97, 0.75, 0.02), (292, 318, 172, 128, 1, 101, 1.1, 0.0), (470, 236, 124, 92, -1, 103, 0.75, 0.05)):      # (far to near; each climbs, curls and falls its own way)
        u2 = 1 - (1 - min(1, max(0, T - late) / 0.5)) ** 2.2; b, f = rear(x + sd * 24 * T, 0.8, H, max(30, h * u2), w, ov, sd, smooth(0.32, 0.98, T - late) * 0.85); sheet(P, b, f, seed, cr * cs, ph + x, 0.5, 10, T=max(0.02, P.T - late))
    for q, y in enumerate((H - 30, H - 6, H + 14)): wave(P, _swell(-60, 572, y, 7, ph + q * 2), lambda t: 20 + 0 * t, 1, 107 + q, 0, 1, 0, ph, strands=5, root=True)      # (the swell they stand in)
    _tear(P, gone, 0.9 - 0.6 * P.yy / SIZE); P.grain(); return P.pixels(OUT, OUT)


# ---------------------------------------------------------------- the flood, seen from above: a ring of breakers running out over the ground
N_FLOOD = 16
SPREAD = [(0.24, 0.35, 0), (0.42, 0.65, 0), (0.56, 0.9, 0), (0.67, 1.0, 0), (0.74, 1.05, 0.08), (0.79, 1.0, 0.3), (0.82, 0.85, 0.55), (0.84, 0.7, 0.8)]
def flood(frame):
    P = Pic(SIZE, SIZE); (R, cr, gone), f = _key(SPREAD, frame, N_FLOOD); c = SIZE / 2; ph = f * 0.5; P.T = f / 7; an = np.linspace(0, 2 * math.pi, 181); un = np.stack([np.cos(an), np.sin(an)], 1); tan = np.stack([-np.sin(an), np.cos(an)], 1)
    wob = lambda a_, k: 1 + 0.035 * np.sin(5 * a_ + ph + k) + 0.02 * np.sin(11 * a_ - ph * 1.7 + k); rn = random.Random(3)
    for k in range(9):                                               # long strands of water drawn round behind it, broken here and there
        rr = R * c * (0.97 - 0.085 * k); 
        if rr < 14: continue
        for j in range(3):
            a0 = rn.uniform(0, 6.28) + ph * 0.15; a_ = a0 + np.linspace(0, rn.uniform(1.5, 2.6), 60); r_ = rr * wob(a_, k * 0.4); t = np.linspace(0, 1, 60); w = (9.5 - 0.8 * k) * (0.5 + 0.5 * cr) * np.sin(np.pi * t) ** 0.6; pts = np.stack([c + r_ * np.cos(a_), c + r_ * np.sin(a_)], 1); P.draw(pts, w + 0.4, (NAVY, ROYAL, DEEP)[(j + k) % 3], LINE); P.draw(pts, w * 0.3, (CY, WHITE, AZ)[(j + 2 * k) % 3])
    r_ = R * c * 0.98 * wob(an, 0); edge = np.stack([c + r_ * un[:, 0], c + r_ * un[:, 1]], 1); P.draw(edge, np.full(181, 9.0 * cr), NAVY, LINE); P.draw(edge - un * 2, np.full(181, 4.5 * cr), ROYAL)
    fr = random.Random(19); d = tan * 0.55 + un * 0.45; foam(P, edge, un, d / np.hypot(d[:, 0], d[:, 1])[:, None], cr * (0.72 + 0.28 * np.sin(an * 7 + ph)), (c, c), fr, 17, P.T)
    if gone: an_ = np.arctan2(P.yy - c, P.xx - c); hole = fbm(np.cos(an_) * 1.6 + 5, np.sin(an_) * 1.6 + np.hypot(P.yy - c, P.xx - c) * 0.20, 61, 2); P.a *= smooth(gone * 1.05 - 0.16, gone * 1.05 - 0.10, hole)
    P.grain(); return P.pixels(OUT, OUT)


# ---------------------------------------------------------------- small pieces torn off: a crown thrown up where water strikes, a tongue of it flying, a clump of foam
#        painted, finished, frames, variants, how it faces
BITS = {"crown": ((140, 120), (56, 48), 7, 3, "lookat_y"), "fan": ((190, 90), (76, 36), 7, 3, "lookat_direction"), "puff": ((110, 110), (44, 44), 7, 4, "lookat_xyz"),
        "thread": ((210, 90), (90, 39), 9, 4, "lookat_direction"), "hook": ((80, 80), (32, 32), 9, 4, "lookat_xyz")}
BIT_GROW = [(0.5, 0), (0.85, 0), (1.0, 0), (1.05, 0.12), (1.0, 0.36), (0.9, 0.6), (0.8, 0.82)]
def bit(kind, v, frame):
    (W, H), out, *_ = BITS[kind]; P = Pic(W, H); N = BITS[kind][2]; (g, gone), _ = _key(BIT_GROW, frame, N); P.T = 0.12 + 0.75 * frame / (N - 1); fr = random.Random(300 + 17 * v + ord(kind[0])); x = np.linspace(0, 1, 24)
    if kind == "thread":                                                 # (a strand let go: it runs on, bends, curls at its end and is drawn out to nothing)
        T = (frame + 0.7) / N; sd = 1 if v % 2 else -1; L = 176 * (1 - (1 - T) ** 2.2); turn = sd * (0.5 + 2.6 * T); x0 = 14 + 40 * T; pts = [(x0, H / 2 + sd * 10)]; a = -sd * 0.25; m = 30
        for i in range(m): u = i / m; a += turn / m * (0.3 + 2.0 * u * u); pts.append((pts[-1][0] + math.cos(a) * L / m, pts[-1][1] + math.sin(a) * L / m))
        z = np.linspace(0, 1, m + 1); w = (5.6 + 1.6 * (v > 1)) * np.sin(np.pi * z ** 0.75) ** 0.9 * (1 - T ** 1.6) * min(1, T / 0.2) + 0.25; P.draw(pts, w + 0.4, (ROYAL, DEEP)[v % 2], LINE); P.draw(np.array(pts) - [0, 0.6], w * 0.42, (WHITE, CY)[v // 2]); return P.pixels(*out)
    if kind == "hook":                                                   # (a claw of the crest torn off whole, rolling up smaller and smaller)
        T = (frame + 0.7) / N; r2 = random.Random(620 + v); breakers(P, [(W / 2 + 6 * math.cos(q), H / 2 + 8 + 6 * math.sin(q), -1.9 + 0.5 * q + 1.2 * T, 0.62 * (1 - 0.55 * T ** 1.4) * (1.1 if j == 0 else 0.7), 640 + 9 * v + j, 0.16 + 0.30 * T) for j, q in enumerate((0, 2.1))][:1 + (v % 2)], 1, (W / 2, H)); return P.pixels(*out)
    if kind == "crown":
        c = W / 2
        for k in range(5): z = (k - 2) / 2 + fr.uniform(-0.1, 0.1); h = g * (92 - 34 * abs(z)) * fr.uniform(0.8, 1.1); sd = 1 if z > 0 else -1; wave(P, spline([(c + z * 18, H + 4), (c + z * 26, H - h * 0.55), (c + z * 40, H - h * 0.92), (c + z * 40 + sd * 13 * g, H - h), (c + z * 40 + sd * 21 * g, H - h * 0.86)], 40), lambda t: 6.5 - 1.5 * t, sd, 200 + k + 9 * v, 0, 1, 0.42 * g, frame, 0.5, 3, True)
        along = 1 - P.yy / H
    elif kind == "fan":
        b = fr.uniform(-14, 14); wave(P, spline([(6, H / 2 + b), (60, H / 2 + b * 0.2), (60 + 70 * g, H / 2 - 8), (76 + 92 * g, H / 2 + 6 * g)], 40), lambda t: 5 + 7 * t, 1, 240 + v, 0, 1, 0.5 * g, frame, 0.6, 4); along = P.xx / W
    else:
        a0 = fr.uniform(0, 6.28); an = a0 + x * 3.6; R = 20 * g; un = np.stack([np.cos(an), np.sin(an)], 1); foam(P, np.stack([W / 2, H / 2]) + un * R * (1 - 0.35 * x)[:, None], un, np.stack([-np.sin(an), np.cos(an)], 1), 0.55 * g * (0.6 + 0.5 * x), (W / 2, H / 2), fr, 13); along = 0.5 + 0 * P.xx
    if gone: hole = fbm(P.xx * 0.06, P.yy * 0.06, 61 + v, 3); P.a *= smooth(gone - 0.12, gone - 0.09, hole * 0.62 + 0.36 * along)
    return P.pixels(*out)


# ---------------------------------------------------------------- lightning
N_BOLT = 7                                                           # (painted at BOLT and CRAWL, brought down to the same grain as the water)
def _jag(x0, y0, x1, y1, rough, rnd, depth=6):
    """A broken line from one point to the other: halved again and again, each middle thrown aside, less each time."""
    pts = [(x0, y0), (x1, y1)]; amp = rough
    for _ in range(depth):
        n = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            l = math.hypot(bx - ax, by - ay) or 1; k = rnd.uniform(-1, 1) * amp * l; t = rnd.uniform(0.3, 0.7); n += [(ax + (bx - ax) * t - (by - ay) / l * k, ay + (by - ay) * t + (bx - ax) / l * k), (bx, by)]
        pts = n; amp *= 0.98
    return np.array(pts)


def _tree(W, H, rnd, down=True, trunk=5.2):
    """The bolt's branches: (points, half-width, order, where along the trunk it leaves). The trunk first."""
    x0, x1 = W * rnd.uniform(0.42, 0.58), W * 0.5; tr = _jag(x0, 0, x1, H - 3, 0.15, rnd, 6) if down else _jag(3, H * rnd.uniform(0.35, 0.6), W - 3, H * rnd.uniform(0.35, 0.65), 0.11, rnd, 6)
    tr[:, 0] = np.clip(tr[:, 0], 8, W - 8); tr[:, 1] = np.clip(tr[:, 1], 0, H); out = [(tr, trunk, 0, 0.0)]
    def limb(src, w, order, s0):
        n = len(src)
        for _ in range((8 if order == 1 else 2)):
            i = int(n * rnd.uniform(0.06, 0.82)); j = min(n - 1, i + 3); d = src[j] - src[max(0, i - 1)]; a = math.atan2(d[1], d[0]) + rnd.choice((-1, 1)) * rnd.uniform(0.45, 1.0); L = (H if down else W) * rnd.uniform(0.12, 0.34) / order ** 1.1
            ex, ey = src[i][0] + math.cos(a) * L, src[i][1] + math.sin(a) * L; 
            if not (8 < ex < W - 8 and 4 < ey < H - 8): continue
            b = _jag(src[i][0], src[i][1], ex, ey, 0.17, rnd, 4); s = s0 + (i / n if order == 1 else 0.05); out.append((b, w, order, s))
            if order < 3: limb(b, w * 0.55, order + 1, s)
    limb(tr, trunk * 0.5, 1, 0.0); return out


def _bolt_frames(W, H, seed, down=True, trunk=5.2):
    rnd = random.Random(seed); A = _tree(W, H, rnd, down, trunk); B = _tree(W, H, rnd, down, trunk * 0.9); fr = []
    # the leader feels its way; the stroke; it burns; dims; strikes again (another road, hotter still); thins; beads of light
    for k, (T, reach, w, glow, hot) in enumerate(((A, 0.62, 0.34, 0.25, 0), (A, 1, 1.5, 1.0, 1), (A, 1, 1.0, 0.8, 1), (A, 1, 0.5, 0.35, 0), (B, 1, 1.35, 0.95, 1), (B, 1, 0.62, 0.45, 0), (B, 1, 0.3, 0.15, 0))):
        P = Pic(W, H); base = {}
        for pas in range(4):                                                                       # (rim, blue, cyan, core - each over all the branches, so that they join cleanly)
            for pts, wd, order, s in T:
                if s > reach: continue
                n = len(pts); m = max(2, int(n * (reach if order == 0 else 1))); p = pts[:m]; t = np.linspace(0, 1, n)[:m]; ww = wd * w * (1 - (0.35 if order == 0 else 0.86) * t) + 0.35
                ww = ww * (0.92 + 0.12 * np.sin(np.arange(m) * 0.7 + s * 9)); add, col = ((2.6, HOT["NAVY"]), (1.4, HOT["ROYAL"]), (0.0, HOT["CY"] if hot else HOT["AZ"]), (None, HOT["WHITE"]))[pas]
                if order == 3 and pas == 0: add = 1.4
                if add is None: ww = ww * (0.62 if hot else 0.4) - (0.0 if hot else 0.1)
                else: ww = ww + add * (1 if order < 2 else 0.6)
                if k == 6: keep = (np.arange(m) // 5) % 2 == 0; ww = np.where(keep, ww, 0)
                q, _, b = P.line(p, np.maximum(ww, 0)); P.over(q * (1 if pas else 0.9) * (ww.max() > 0.2), col, b)
        im = P.out(W // 2, H // 2).astype(float); ow, oh = W // 2, H // 2
        if glow:                                                                                   # a halo of blue about it
            a = np.asarray(Image.fromarray(im[..., 3].astype(np.uint8)).resize((max(1, W // 12), max(1, H // 12)), Image.BOX).resize((ow, oh), Image.BICUBIC), float) / 255; g = np.clip(a * 0.9, 0, 1) * glow * 150; al = im[..., 3]
            o = al + g * (1 - al / 255); im[..., :3] = np.where(o[..., None] > 0, (im[..., :3] * al[..., None] + np.array(HOT["AZ"]) * (g * (1 - al / 255))[..., None]) / np.maximum(o, 1e-6)[..., None], 0); im[..., 3] = o
        fr.append(np.clip(im, 0, 255).astype(np.uint8))
    return fr


BOLT, CRAWL, BOLTS = (256, 640), (512, 160), 3
def bolt(v): return _bolt_frames(*BOLT, 40 + 7 * v)
def crawl(v): return _bolt_frames(*CRAWL, 140 + 5 * v, down=False, trunk=3.4)


# ---------------------------------------------------------------- writing
def _job(j):
    what, a, b = j; return stroke(b, a) if what == "stroke" else surge(b) if what == "surge" else geyser(b) if what == "geyser" else wall(b) if what == "wall" else flood(b) if what == "flood" else np.concatenate([bit(a, b, f) for f in range(BITS[a][2])], axis=1) if what == "bit" else np.concatenate((bolt if what == "bolt" else crawl)(b), axis=1)
def write_all(folder):
    from multiprocessing import Pool
    jobs = [("stroke", k, f) for k in KINDS for f in range(N_STROKE)] + [("surge", "", f) for f in range(N_SURGE)] + [("geyser", "", f) for f in range(N_GEYSER)] + [("wall", "", f) for f in range(N_WALL)] + [("flood", "", f) for f in range(N_FLOOD)] + [("bit", k, v) for k in BITS for v in range(BITS[k][3])] + [(w, "", v) for w in ("bolt", "crawl") for v in range(BOLTS)]
    with Pool(min(4, os.cpu_count() or 2)) as p: done = p.map(_job, jobs, chunksize=1)
    sheets = {}
    for (w, k, f), im in zip(jobs, done): sheets.setdefault({"stroke": "bw_el_stroke_azure" + ("" if k == "cut" else "_" + k), "surge": "bw_el_surge", "geyser": "bw_el_geyser", "wall": "bw_el_stroke_azure_wall", "flood": "bw_el_stroke_azure_flood", "bit": f"bw_el_d_{k}{f}"}.get(w, f"bw_sky_{w}{f}"), []).append(im)
    for n, fr in sheets.items(): Image.fromarray(np.concatenate(fr, axis=1)).save(os.path.join(folder, n + ".png"), optimize=True)


if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True); write_all(sys.argv[1])
