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
from PIL import Image
from qiart import fbm, noise, smooth

INK = (13, 20, 44); NAVY = (17, 34, 76); DEEP = (22, 52, 106); ROYAL = (32, 82, 146); AZ = (62, 124, 180); CY = (124, 178, 206); LCY = (190, 216, 218); WHITE = (246, 240, 222)
SH2 = (132, 172, 194)                                                # (foam in its own shade)
INKS = np.array([INK, NAVY, DEEP, (27, 67, 126), ROYAL, (47, 103, 163), AZ, (93, 151, 193), CY, SH2, (157, 197, 212), LCY, (222, 228, 218), WHITE], float)      # (and the half-tones between them)
HOT = {"NAVY": (12, 30, 92), "ROYAL": (34, 92, 200), "AZ": (70, 150, 236), "CY": (138, 214, 250), "WHITE": (255, 255, 250)}      # (lightning: the same blues, lit)
N_STROKE, SIZE, OUT, SS = 8, 512, 208, 1                             # (painted SIZE across, brought down to OUT)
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


def foam(P, edge, out, run, size, toward, fr, step=15):
    """Foam breaking along `edge` (tail to head; `out` and `run` the unit ways off the water and onward, `size` how great it is at each point):
    the crest splits into claws, each splitting again, every tip hooked over. All of them are one white shape inside one thin line, as a block
    is cut; then a few blue lines within it follow their curl, and there is shade under the crest, on the side of `toward`."""
    edge, out, run, size = (np.asarray(v, float) for v in (edge, out, run, size)); arc = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(edge, axis=0).T))]); limbs = []; vein = []; crest = []
    if arc[-1] < 8 or size.max() < 0.12: return
    side = 1 if np.median(run[:, 0] * out[:, 1] - run[:, 1] * out[:, 0]) > 0 else -1; at_ = lambda v: int(np.clip(np.searchsorted(arc, v), 0, len(edge) - 1))
    def claw(x, y, a, L, w, depth, bend):
        m_ = 15 if depth == 0 else 10; pts = _curl(x, y, a, L, -bend * side, m_); t = np.linspace(0, 1, len(pts)); limbs.append((pts, w * (1 - t) ** 0.8 + 0.55)); 
        if depth == 0: vein.append((pts[1:m_ - 3], w))
        if depth == 2 or L < 9: return
        for j in range(4 if depth == 0 else 2):                                                                    # (off its outer side, one after another towards the tip)
            i = int(len(pts) * (0.16 + 0.19 * j + fr.uniform(-0.04, 0.04))) if depth == 0 else 2 + 3 * j; i = min(i, len(pts) - 2); d = pts[i + 1] - pts[i]; aa = math.atan2(d[1], d[0]) + side * fr.uniform(0.55, 0.95)
            claw(*pts[i], aa, L * fr.uniform(0.34, 0.5) * (1 - 0.1 * j), w * (1 - i / len(pts)) ** 0.8 * 0.72 + 0.4, depth + 1, bend * fr.uniform(0.75, 1.05))
    n = max(3, int(arc[-1] / step))
    for k in range(n):
        v = arc[-1] * (k + 0.55) / n; i = at_(v); sz = size[i] * fr.uniform(0.75, 1.25)
        if sz < 0.14: continue
        lean = 0.45 + 0.5 * fr.random() + 0.35 * (1 - k / n); d = out[i] * math.cos(lean) + run[i] * math.sin(lean); claw(*edge[i], math.atan2(d[1], d[0]), 56 * sz, 6.2 * sz, 0, fr.uniform(2.7, 3.9))
        for s_ in (-0.4, 0, 0.4):
            j = at_(v + s_ * arc[-1] / n); x, y = edge[j] - out[j] * (1 + 7 * sz * fr.random()); crest.append((x, y, 6.4 * sz * fr.uniform(0.6, 1.25)))
    big = [(np.array([(x, y), (x + 0.1, y)]), np.array([R_, R_])) for x, y, R_ in crest] + limbs
    for add, col in ((1.25, INK), (0, WHITE)):
        for pts, w in big:
            mk, _, bx = P.line(pts, w + add); P.over(mk, col, bx)
    for x, y, R_ in crest:                                                                                         # (under the crest: a thin shade where it leaves the water, and small blue eyes in it)
        ix, iy = toward[0] - x, toward[1] - y; l = math.hypot(ix, iy); b_ = P._box(x - R_, y - R_, x + R_, y + R_); d = np.hypot(P.xx[b_] - x, P.yy[b_] - y); d2 = np.hypot(P.xx[b_] - x + ix / l * R_ * 0.5, P.yy[b_] - y + iy / l * R_ * 0.5); P.over(np.clip((R_ - d) * 2, 0, 1) * np.clip((d2 - R_ * 1.12) * 2, 0, 1), SH2, b_)
        if R_ > 3.4 and fr.random() < 0.7: P.draw([(x, y), (x - iy / l * R_ * 0.5, y + ix / l * R_ * 0.5)], [0.9, 0.5], ROYAL)
    for pts, w in vein:
        if w > 2.2:
            tt_ = np.linspace(0, 1, len(pts)); d = np.gradient(pts, axis=0); nn = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
            for o_, wd_ in ((-0.38, 0.75), (0.15, 0.5)): P.draw(pts + nn * (w * (1 - tt_) ** 0.8 * o_)[:, None], wd_ * np.sin(np.pi * np.clip(tt_ * 0.9 + 0.08, 0, 1)) + 0.1, AZ if o_ < 0 else SH2)


# the sweep: where its tail and its head are (degrees, counter-clockwise from the right), how full it is, how far its foam has grown, how far gone it is
SWEEP = [(-52, 22, 0.42, 0.12, 0), (-64, 66, 0.8, 0.42, 0), (-72, 98, 1.0, 0.75, 0), (-66, 112, 1.06, 1.0, 0), (-44, 119, 1.0, 1.08, 0.12), (-12, 123, 0.86, 1.05, 0.34), (24, 126, 0.62, 0.9, 0.62), (58, 128, 0.36, 0.66, 0.88)]
FORM = {  # thickness, foam, streamers, strands, radius, phase
    "cut": (0.23, 1.0, 4, 11, 0.62, 0), "great": (0.31, 1.3, 5, 15, 0.60, 3), "twin": (0.15, 0.8, 2, 7, 0.60, 7), "streak": (0.15, 0.62, 6, 9, 0.64, 11), "mosaic": (0.27, 1.45, 3, 12, 0.60, 17)}


def stroke(frame, kind="cut"):
    P = Pic(SIZE, SIZE); c = SIZE / 2; TK, FO, NS, NL, R0, SEED = FORM[kind]; lo, hi, full, foam, gone = SWEEP[frame]; rnd = random.Random(900 + SEED)
    X, Y = P.xx - c, c - P.yy; r = np.hypot(X, Y) / c; ang = np.degrees(np.arctan2(Y, X)); u = (ang - lo) / (hi - lo)
    prof = lambda q: np.clip(q, 0, 1) ** 0.85 * np.clip((1 - q) / 0.2, 0, 1) ** 0.6 * 1.12                 # (a needle at the tail, its belly near the head)
    at = lambda deg, rr: (c + math.cos(deg * D) * rr * c, c - math.sin(deg * D) * rr * c)
    # ---- streamers peeling off the outer side, each its own long blade, lagging and lifting further away the later it is
    for k in range(NS):
        q = (k + 1) / NS; off = TK * full * (0.36 + 0.34 * q) + (0.02 + 0.016 * frame) * q; a0 = lo - 2 + (17 * k * 1.7) % 23; a1 = hi - 14 - (31 * k + 9) % 47
        if a1 - a0 < 14: continue
        t = np.linspace(0, 1, 40); A = a0 + (a1 - a0) * t; rr = R0 + off * (0.55 + 0.5 * np.sin(np.pi * (0.1 + 0.7 * t))) + 0.09 * q * (1 - t) ** 2.2 - 0.03 * (1 - q) * t + 0.014 * np.sin(A * 0.06 + k * 2)
        pts = [at(x, min(0.985, y)) for x, y in zip(A, rr)]; w = (8.5 - 5.2 * q + 3.0 * (k % 2)) * full * np.sin(np.pi * t ** 0.8) ** 0.9 * (1 + TK) + 0.2
        P.draw(pts, w, (DEEP, ROYAL, ROYAL, DEEP, AZ, DEEP)[k % 6], 1.5); P.draw(np.array(pts), w * 0.32, (CY, WHITE, CY, AZ, WHITE, LCY)[k % 6])
    # ---- the body
    def body(shift, phase, tk, dim=1.0):
        q = np.clip(u, 0, 1); th = tk * full * prof(q); wob = shift * np.sin(q * 5.2 + phase) if shift else 0; ri = R0 + 0.03 - tk * 0.55 + wob + 0.02 * (1 - q) ** 2; g = (r - ri) / np.maximum(th, 1e-4); px = 1 / c
        inside = np.minimum((r - ri) / px, (ri + th - r) / px) * 0.9; on = (u > 0) & (u < 1); P.over(np.clip(inside + 2.4, 0, 1) * on * (th > 0.004), INK); m = np.clip(inside + 0.5, 0, 1) * on * (th > 0.004)
        # strands: long, thin, running with the sweep, drifting across it as they go
        arc = np.radians(ang) * 3.0; v = g + 0.10 * (fbm(arc * 1.1, g * 2.0, 5 + SEED, 3) - 0.5) + 0.05 * np.sin(arc * 2.2 + SEED)
        s1 = noise(arc * 0.55 + 3, v * NL * 0.62, 21 + SEED); s2 = noise(arc * 1.0, v * NL * 1.7, 33 + SEED); tone = 0.62 * s1 + 0.38 * s2
        tone = tone + 0.42 * (0.42 - g) * (g < 0.42) * 2 - 0.15 * smooth(0.45, 0.75, g) + 0.18 * smooth(0.86, 1.0, g)       # (light lies on the inner side, the belly is deep, the far rim catches a little)
        for lim, col in ((-9, NAVY), (0.40, DEEP), (0.54, ROYAL), (0.665, AZ), (0.79, CY)): P.over(m * np.clip((tone - lim) * 60, 0, 1), col)
        e = np.abs(((tone - 0.54) % 0.125) - 0.0625); P.over(m * (tone > 0.5) * np.clip((e - 0.056) * 260, 0, 1) * 0.55, NAVY)                     # (a fine dark line where one strand lies over the next)
        # brush lines laid over it: each begins fine, swells, ends fine
        for k in range(NL):
            f0 = 0.16 + 0.74 * (k + rnd.random() * 0.7) / NL; a = rnd.uniform(0.02, 0.42); b = min(0.99, a + rnd.uniform(0.3, 0.55)); t = np.linspace(a, b, 34); th_ = tk * full * prof(t); s_ = (t - a) / (b - a)
            gg = f0 + 0.10 * np.sin(t * 5 + k * 1.7) * (0.4 + t); rr = R0 + 0.03 - tk * 0.55 + (shift * np.sin(t * 5.2 + phase) if shift else 0) + 0.02 * (1 - t) ** 2 + th_ * np.clip(gg, 0.05, 0.95)
            w = np.sin(np.pi * s_ ** 1.25) ** 1.2 * rnd.uniform(1.0, 2.5) * (th_ > 0.02) * min(1, full); mk, _, bx = P.line([at(lo + (hi - lo) * x, y) for x, y in zip(t, rr)], w); P.over(mk * m[bx], (WHITE, LCY, WHITE, CY, INK, WHITE)[k % 6], bx)
        # the edge itself: white, then ice, then cyan, broken once where the blade bites
        for wd, col in ((0.20, CY), (0.135, WHITE)): P.over(m * np.clip((wd * (0.55 + 0.75 * np.sin(np.pi * np.clip(q * 0.94 + 0.05, 0, 1))) - g) * th / px * 0.9 + 0.5, 0, 1), col)
        return ri, th
    if kind == "twin": body(0.05, 0.4, TK * 1.05); body(0.05, 0.4 + math.pi, TK)
    else: body(0, 0, TK)
    # ---- the foam breaking over the head: the crest splits into claws, each splitting again, every tip hooked over. All of them are
    # one white shape inside one thin line, as a block is cut; then a few blue lines within it follow their curl
    rim = lambda q: R0 + 0.03 - TK * 0.55 + 0.02 * (1 - q) ** 2 + TK * full * float(prof(np.array(q)))
    n = int((17 if kind != "streak" else 13) * (0.8 + 0.25 * FO)); fr = random.Random(77 + SEED); limbs = []; vein = []
    def claw(x, y, a, L, w, depth, bend):
        m_ = 15 if depth == 0 else 10; pts = _curl(x, y, a, L, -bend, m_); t = np.linspace(0, 1, len(pts)); limbs.append((pts, w * (1 - t) ** 0.8 + 0.55)); 
        if depth == 0: vein.append((pts[1:m_ - 3], w))
        if depth == 2 or L < 9: return
        for j in range(4 if depth == 0 else 2):                                                                    # (off its outer side, one after another towards the tip)
            i = int(len(pts) * (0.16 + 0.19 * j + fr.uniform(-0.04, 0.04))) if depth == 0 else 2 + 3 * j; i = min(i, len(pts) - 2); d = pts[i + 1] - pts[i]; aa = math.atan2(d[1], d[0]) + fr.uniform(0.55, 0.95)
            claw(*pts[i], aa, L * fr.uniform(0.34, 0.5) * (1 - 0.1 * j), w * (1 - i / len(pts)) ** 0.8 * 0.72 + 0.4, depth + 1, bend * fr.uniform(0.75, 1.05))
    crest = []
    for k in range(n):
        z = (k + 0.5) / n; q = 1.0 - 0.6 * z ** 1.1; size = FO ** 0.8 * foam * (0.42 + 0.7 * math.sin(math.pi * min(1, (1 - z) * 0.74 + 0.2)) ** 1.3) * fr.uniform(0.75, 1.25) * (1 - 0.5 * gone)
        if size < 0.14: continue
        out = -(lo + (hi - lo) * q) * D; x, y = at(lo + (hi - lo) * q, rim(q) - 0.02); lean = 0.45 + 0.5 * fr.random() + 0.35 * z
        claw(x, y, out - lean, 56 * size, 6.2 * size, 0, fr.uniform(2.7, 3.9))
        for s_ in (-1.4, 0, 1.4):
            q2 = q + s_ * 0.6 / n
            if q2 > 0.97 or (k >= n - 2 and s_ <= 0): continue
            x2, y2 = at(lo + (hi - lo) * q2, rim(q2) - 0.025 - 0.03 * size * fr.random()); crest.append((x2, y2, 6.4 * size * fr.uniform(0.6, 1.25)))
    big = [(np.array([(x, y), (x + 0.1, y)]), np.array([R_, R_])) for x, y, R_ in crest] + limbs
    for add, col in ((1.25, INK), (0, WHITE)):
        for pts, w in big:
            mk, _, bx = P.line(pts, w + add); P.over(mk, col, bx)
    for x, y, R_ in crest:                                                                                         # (under the crest: a thin shade where it leaves the water, and small blue eyes in it)
        ix, iy = c - x, c - y; l = math.hypot(ix, iy); b_ = P._box(x - R_, y - R_, x + R_, y + R_); d = np.hypot(P.xx[b_] - x, P.yy[b_] - y); d2 = np.hypot(P.xx[b_] - x + ix / l * R_ * 0.5, P.yy[b_] - y + iy / l * R_ * 0.5); P.over(np.clip((R_ - d) * 2, 0, 1) * np.clip((d2 - R_ * 1.12) * 2, 0, 1), SH2, b_)
        if R_ > 3.4 and fr.random() < 0.7: P.draw([(x, y), (x - iy / l * R_ * 0.5, y + ix / l * R_ * 0.5)], [0.9, 0.5], ROYAL)
    for pts, w in vein:
        if w > 2.2:
            tt_ = np.linspace(0, 1, len(pts)); d = np.gradient(pts, axis=0); nn = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]
            for o_, wd_ in ((-0.38, 0.75), (0.15, 0.5)): P.draw(pts + nn * (w * (1 - tt_) ** 0.8 * o_)[:, None], wd_ * np.sin(np.pi * np.clip(tt_ * 0.9 + 0.08, 0, 1)) + 0.1, AZ if o_ < 0 else SH2)
    # ---- going: it opens from the tail and along its strands
    if gone:
        hole = fbm(np.radians(ang) * 5.0, r * 26, 61 + SEED, 3); k = smooth(gone * 1.02 - 0.13, gone * 1.02 - 0.10, hole * 0.62 + 0.42 * np.clip(u, 0, 1)); P.a *= np.where((u > -0.1) & (u < 1) & (r < R0 + TK * 0.9), k, 1)
    P.grain(); return P.pixels(OUT, OUT)


# ---------------------------------------------------------------- waves along any line
def spline(ctl, n=70):
    """A smooth line through the control points (Catmull-Rom), its points evenly spaced."""
    c = np.array([ctl[0]] + list(ctl) + [ctl[-1]], float); out = []
    for i in range(1, len(c) - 2):
        for t in np.linspace(0, 1, 24, endpoint=False): p0, p1, p2, p3 = c[i - 1:i + 3]; out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out = np.array(out + [c[-2]]); d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(out, axis=0).T))]); q = np.linspace(0, d[-1], n); return np.stack([np.interp(q, d, out[:, 0]), np.interp(q, d, out[:, 1])], 1)


def wave(P, line, wid, side, seed, lo=0.0, hi=1.0, crest=0.0, ph=0.0, fo=0.55, strands=9, root=False):
    """A length of water along `line`, `wid` its half-width (a function of 0..1), drawn from `lo` to `hi` of it: flat strands of ink, a bare edge
    on its hollow side (`side` -1 or 1: which side is the back), and `crest` the size of the foam breaking along the back over its last `fo`."""
    n = len(line); t = np.linspace(0, 1, n); q = np.clip((t - lo) / max(hi - lo, 1e-3), 0, 1); on = (t >= lo) & (t <= hi)
    if on.sum() < 5: return
    d = np.gradient(line, axis=0); d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]; nn = np.stack([d[:, 1], -d[:, 0]], 1) * side; w = wid(t) * (1 if root and lo == 0 else np.clip(q / 0.35, 0, 1) ** 0.8) * np.clip((1 - q) / (0.16 + 0.5 * max(0, 0.7 - crest) * (hi < 1)), 0, 1) ** 0.6
    L, T, W, N_ = line[on], t[on], w[on], nn[on]; rnd = random.Random(seed); P.draw(L, W + 0.4, NAVY, LINE); lay = lambda g: L + N_ * (W * g)[:, None]
    K = strands
    for k in range(K):                                               # the strands, from the hollow side out to the back
        g0 = -0.62 + 1.42 * (k + 0.5) / K; tone = noise(np.array([k * 0.9 + seed]), np.array([1.5]), 5)[0]; col = (DEEP, ROYAL, DEEP, AZ, ROYAL)[int(tone * 4.99)]; g = g0 + 0.09 * np.sin(T * 9 + k * 1.3 - ph); a = rnd.uniform(0, 0.25); b_ = rnd.uniform(0.8, 1.0); s_ = np.clip((np.linspace(0, 1, len(T)) - a) / (b_ - a), 0, 1)
        P.draw(lay(g), W * (0.86 / K) * np.sin(np.pi * s_ ** 0.8) ** 0.7, col)
    for g0, wd, col in ((-0.64, 0.24, CY), (-0.80, 0.18, WHITE), (0.34, 0.045, WHITE), (-0.05, 0.05, LCY)):
        s_ = np.linspace(0, 1, len(T)); P.draw(lay(g0 + (0.07 * np.sin(T * 7 - ph) if g0 > -0.5 else 0)), W * wd * np.sin(np.pi * (0.04 + 0.92 * s_)) ** 0.7, col)
    if crest < 0.12: return
    k = slice(int(len(T) * (1 - fo)), None); e_ = np.linspace(0, 1, len(T[k])); foam(P, (L + N_ * W[:, None] * 0.7)[k], N_[k], d[on][k], crest * (0.42 + 0.72 * np.sin(np.pi * np.clip(0.1 + 0.68 * e_, 0, 1))) * np.clip(e_ / 0.12, 0.2, 1), tuple(L[len(L) // 2] - N_[len(L) // 2] * 60), random.Random(seed + 77))


def _tear(P, gone, along, seed=61):
    """It goes from `along` = 0 to 1, along its strands."""
    if gone: hole = fbm(P.xx * 0.02, P.yy * 0.05, seed, 3); P.a *= smooth(gone * 1.05 - 0.13, gone * 1.05 - 0.10, hole * 0.5 + 0.55 * np.clip(along, 0, 1))


# ---------------------------------------------------------------- the thrust: a great wave running at the foe, rearing at its head and falling over it, its foot a blade
N_SURGE, SURGE, SURGE_OUT = 8, (580, 250), (215, 93)
#        drawn to, from, crest, gone
RUN = [(0.42, 0, 0.0, 0), (0.70, 0, 0.45, 0), (0.92, 0, 0.8, 0), (1.0, 0, 1.0, 0), (1.0, 0.06, 1.1, 0), (1.0, 0.16, 1.1, 0.2), (1.0, 0.3, 0.95, 0.46), (1.0, 0.48, 0.7, 0.76)]
def surge(frame):
    P = Pic(*SURGE); P.yy -= 24; P.oy = 24; hi, lo, cr, gone = RUN[frame]; ph = frame * 0.7; f = frame; bend = min(1, max(0, (f - 1) / 3)); top = 58 - 10 * bend
    foot = spline([(6, 168), (150, 176 + 4 * math.sin(ph)), (330, 172), (470, 180), (554, 186)]); wave(P, foot, lambda t: 7 + 15 * np.sin(np.pi * np.clip(t, 0, 1) ** 1.4), 1, 11, lo, hi, 0, ph, strands=5)      # (the blade along the ground)
    back = spline([(20, 128), (120, 134 + 5 * math.sin(ph + 1)), (230, 112), (300, 78), (346, 64), (378, 70 + 4 * bend)]); wave(P, back, lambda t: 5 + 15 * t, 1, 23, lo, min(1, hi * 1.05), cr * 0.62, ph, 0.5, 5)      # (the one behind it)
    main = spline([(4, 150), (130, 158 + 5 * math.sin(ph)), (270, 142), (370, 96), (432, top), (492, top + 8), (524, 92 + 14 * bend), (528, 112 + 26 * bend)]); wave(P, main, lambda t: 9 + 23 * np.sin(np.pi * np.clip(t * 0.92, 0, 1) ** 1.25), 1, 37, lo, hi, cr, ph, 0.52, 8)
    _tear(P, gone, P.xx / SURGE[0]); P.grain(); return P.pixels(*SURGE_OUT)


# ---------------------------------------------------------------- the column: three waves thrown up, wound about each other, each falling over its own way
N_GEYSER, GEYSER, GEYSER_OUT = 8, (340, 560), (126, 208)
LEAP = [(0.36, 0, 0.0, 0), (0.66, 0, 0.45, 0), (0.9, 0, 0.85, 0), (1.0, 0, 1.05, 0), (1.0, 0.04, 1.15, 0.05), (1.0, 0.16, 1.1, 0.28), (1.0, 0.32, 0.9, 0.54), (1.0, 0.5, 0.65, 0.8)]
def geyser(frame):
    P = Pic(*GEYSER); P.yy -= 48; P.oy = 48; hi, lo, cr, gone = LEAP[frame]; ph = frame * 0.7; W, H = GEYSER[0], GEYSER[1] - 48; c = W / 2; dr = min(1, max(0, (frame - 1) / 4)) * 16; sw = 5 * math.sin(ph)
    for ctl, wd, side, seed, cs, fo in (
            ([(c + 34, H - 2), (c + 24, 400), (c - 22 + sw, 300), (c - 30, 205), (c - 62, 150), (c - 100, 158 + dr), (c - 112, 190 + dr)], 17, -1, 53, 0.72, 0.42),
            ([(c - 36, H - 2), (c - 22, 390), (c + 26 - sw, 280), (c + 32, 180), (c + 64, 122), (c + 102, 128 + dr), (c + 114, 164 + dr)], 18, 1, 67, 0.8, 0.42),
            ([(c, H - 2), (c - 10, 380), (c + 14 + sw, 260), (c - 14, 130), (c + 4, 56), (c + 48, 34 + dr * 0.4), (c + 78, 62 + dr)], 25, 1, 71, 1.0, 0.45)):
        ln = spline(ctl); wave(P, ln, lambda t, w=wd: w * (1.15 - 0.3 * np.sin(np.pi * t)) * (1 + 0.9 * (1 - t) ** 4), side, seed, lo, hi, cr * cs, ph, fo, 7, True)
    if frame and gone < 0.4:                                         # (torn up where it leaves the ground)
        for sd in (-1, 1): x = np.linspace(0, 1, 20); foam(P, np.stack([c + sd * (10 + 84 * x), H - 4 - 0 * x], 1), np.array([[0, -1.0]] * 20), np.array([[sd, 0.0]] * 20), min(1, cr + 0.2) * (0.85 - 0.35 * x), (c, H + 60), random.Random(47 + sd))
    _tear(P, gone, 1 - P.yy / H); P.grain(); return P.pixels(*GEYSER_OUT)


# ---------------------------------------------------------------- the wall: a sea standing up, two rows of great waves breaking across each other
N_WALL = 8
STAND = [(0.40, 0.0, 0), (0.68, 0.45, 0), (0.9, 0.85, 0), (1.0, 1.05, 0), (1.0, 1.1, 0), (1.0, 1.05, 0.14), (1.0, 0.9, 0.42), (1.0, 0.7, 0.74)]
def wall(frame):
    P = Pic(SIZE, SIZE); hi, cr, gone = STAND[frame]; ph = frame * 0.7; H = SIZE; dr = min(1, max(0, (frame - 1) / 4)) * 18; sink = 90 * gone ** 1.5
    for x, y1, w, sd, seed, cs in ((150, 178, 44, 1, 83, 0.7), (372, 150, 48, -1, 89, 0.75), (70, 262, 50, 1, 97, 0.8), (300, 214, 62, 1, 101, 1.15), (478, 290, 48, -1, 103, 0.8)):      # (far to near; each climbs, curls and falls its own way)
        y1 = y1 + sink; X = lambda v: x + sd * v; sw = 5 * math.sin(ph + x)
        wave(P, spline([(X(-96), H + 30), (X(-88), H - 60), (X(-66) + sw, (y1 + H) / 2 + 20), (X(-30), y1 + 62), (X(8), y1 + 14), (X(48), y1 + 8 + dr * 0.4), (X(76), y1 + 34 + dr), (X(80), y1 + 62 + dr)]), lambda t, w=w: w * (0.62 + 1.0 * (1 - t) ** 1.6), sd, seed, 0, hi, cr * cs, ph, 0.5, 8, True)
    for y, w, seed in ((H - 34, 40, 107), (H - 6, 34, 109)): t_ = [(-60, y), (90, y - 14 * math.sin(ph)), (256, y + 8), (420, y - 12 * math.cos(ph)), (580, y)]; wave(P, spline(t_), lambda t, w=w: w + 0 * t, 1, seed, 0, 1, 0, ph, strands=6, root=True)      # (the swell they stand in)
    _tear(P, gone, 0.9 - 0.55 * P.yy / H); P.grain(); return P.pixels(OUT, OUT)


# ---------------------------------------------------------------- the flood, seen from above: a ring of breakers running out over the ground
N_FLOOD = 8
SPREAD = [(0.24, 0.35, 0), (0.42, 0.65, 0), (0.56, 0.9, 0), (0.67, 1.0, 0), (0.74, 1.05, 0.08), (0.79, 1.0, 0.3), (0.82, 0.85, 0.55), (0.84, 0.7, 0.8)]
def flood(frame):
    P = Pic(SIZE, SIZE); R, cr, gone = SPREAD[frame]; c = SIZE / 2; ph = frame * 0.5; an = np.linspace(0, 2 * math.pi, 181); un = np.stack([np.cos(an), np.sin(an)], 1); tan = np.stack([-np.sin(an), np.cos(an)], 1)
    wob = lambda a_, k: 1 + 0.035 * np.sin(5 * a_ + ph + k) + 0.02 * np.sin(11 * a_ - ph * 1.7 + k); rn = random.Random(3)
    for k in range(9):                                               # long strands of water drawn round behind it, broken here and there
        rr = R * c * (0.97 - 0.085 * k); 
        if rr < 14: continue
        for j in range(3):
            a0 = rn.uniform(0, 6.28) + ph * 0.15; a_ = a0 + np.linspace(0, rn.uniform(1.5, 2.6), 60); r_ = rr * wob(a_, k * 0.4); t = np.linspace(0, 1, 60); w = (9.5 - 0.8 * k) * (0.5 + 0.5 * cr) * np.sin(np.pi * t) ** 0.6; pts = np.stack([c + r_ * np.cos(a_), c + r_ * np.sin(a_)], 1); P.draw(pts, w + 0.4, (NAVY, ROYAL, DEEP)[(j + k) % 3], LINE); P.draw(pts, w * 0.3, (CY, WHITE, AZ)[(j + 2 * k) % 3])
    r_ = R * c * 0.98 * wob(an, 0); edge = np.stack([c + r_ * un[:, 0], c + r_ * un[:, 1]], 1); P.draw(edge, np.full(181, 9.0 * cr), NAVY, LINE); P.draw(edge - un * 2, np.full(181, 4.5 * cr), ROYAL)
    fr = random.Random(19); d = tan * 0.55 + un * 0.45; foam(P, edge, un, d / np.hypot(d[:, 0], d[:, 1])[:, None], cr * (0.72 + 0.28 * np.sin(an * 7 + ph)), (c, c), fr, 17)
    if gone: hole = fbm(P.xx * 0.03, P.yy * 0.03, 61, 3); P.a *= smooth(gone - 0.12, gone - 0.09, hole * 0.9 + 0.08)
    P.grain(); return P.pixels(OUT, OUT)


# ---------------------------------------------------------------- small pieces torn off: a crown thrown up where water strikes, a tongue of it flying, a clump of foam
#        painted, finished, frames, variants, how it faces
BITS = {"crown": ((140, 120), (56, 48), 7, 3, "lookat_y"), "fan": ((190, 90), (76, 36), 7, 3, "lookat_direction"), "puff": ((110, 110), (44, 44), 7, 4, "lookat_xyz")}
BIT_GROW = [(0.5, 0), (0.85, 0), (1.0, 0), (1.05, 0.12), (1.0, 0.36), (0.9, 0.6), (0.8, 0.82)]
def bit(kind, v, frame):
    (W, H), out, *_ = BITS[kind]; P = Pic(W, H); g, gone = BIT_GROW[frame]; fr = random.Random(300 + 17 * v + ord(kind[0])); x = np.linspace(0, 1, 24)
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
