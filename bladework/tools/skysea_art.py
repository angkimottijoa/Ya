"""The sea in the sky (천해), painted: as the old prints paint the sea - long strands of Prussian blue, an ink line between them, bare paper for foam. One sheet, 1024 across:
    rows   0..511   the water itself: one swell of it, joining on to itself every way
    rows 512..1023  two lengths of the foam that breaks along the lips of the great waves
    python3 tools/skysea_art.py out.png"""
import math, random, sys
import numpy as np
from PIL import Image
import azureart as A
from qiart import fbm, noise, smooth

W, SEA, CLAW = 1024, 512, 256; TAU_ = 2 * math.pi; K = 2                          # (painted at twice the size, and brought down)
class Pic(A.Pic):
    """(A long line is painted a short length at a time: each only looks at what is near it.)"""
    def draw(self, pts, wid, col, ink=0.0, ink_col=A.INK):
        pts = np.asarray(pts, float); wid = np.broadcast_to(np.asarray(wid, float), (len(pts),)); n = 5
        for add, c in ((ink, ink_col), (0, col)) if ink else ((0, col),):
            for i in range(0, len(pts) - 1, n): m, _, b = self.line(pts[i:i + n + 1], wid[i:i + n + 1] + add); self.over(m, c, b)
PX_, PY_ = 960, 448                                                       # (what of the water repeats, across and down; the rest is a margin of the same, for the plates to lap over)
def spume(P, line, size, out, sd, step, toward):
    """(foam as it is throughout the Azure Dragon's arts: claw within claw)"""
    line, size = np.asarray(line, float), np.asarray(size, float); ok = np.flatnonzero(size > 0.26)      # (no crumbs of it at the ends)
    if len(ok) < 3: return
    line, size = line[ok[0]:ok[-1] + 1], size[ok[0]:ok[-1] + 1]
    A.foam(P, line, np.tile((0, float(out)), (len(line), 1)), np.tile((1.0, 0), (len(line), 1)), size, toward, random.Random(sd), step=step)
def water(seed=5):
    """One great swell of it (rows: outward; the great crest at the top and bottom, a lesser at four sevenths), which joins on to itself every way: low swells one before another, each with its strands, light on its shoulder and dark in its trough; and foam running along them, most of it by the crests."""
    w, h = W * K, SEA * K; P = Pic(w, h); P.over(np.ones((h, w)), A.NAVY); x = np.linspace(-60, w + 60, 230); f1 = TAU_ / (PX_ * K); per = PY_ * K; m0 = 32 * K; n = 11; gap = per / n; r = random.Random(seed); B = []
    for k in range(n):
        u = (k + 0.5) / n; near = max(math.exp(-((1.0 - u) / 0.16) ** 2), math.exp(-(u / 0.05) ** 2), 0.85 * math.exp(-((4 / 7 - u) / 0.11) ** 2) if u < 0.6 else 0); ph = r.uniform(0, 6.28); a1, a2, a3 = r.choice((2, 3)), r.choice((4, 5)), r.choice((8, 9)); am = (13 + 7 * r.random()) * min(1.0, max(0.12, min(u, 1 - u, abs(u - 4 / 7)) / 0.13 - 0.2))      # (where a breaker stands on it, it lies level: so nothing of it is cut through)
        B.append((k, near, lambda x, ph=ph, a1=a1, a2=a2, a3=a3, am=am: am * np.sin(x * f1 * a1 + ph) + am * 0.5 * np.sin(x * f1 * a2 + ph * 2.1) + 4 * np.sin(x * f1 * a3 + ph), ph, a1, r.randrange(1 << 28)))
    for rep in (-1, 0, 1):
        for k, near, wob, ph, a1, sd in B:
            r = random.Random(sd); line = np.stack([x, m0 + (rep + (k + 0.5) / n) * per + wob(x)], 1); ww = gap * 0.60 * (0.82 + 0.26 * np.sin(x * f1 * a1 + ph * 1.7) ** 2); P.draw(line, ww + 2.6, A.INK); m = 9
            for j in range(m):
                g = -0.86 + 1.72 * (j + 0.5) / m; pal = ((A.CY, A.AZ, A.LCY), (A.AZ, A.ROYAL, A.CY), (A.ROYAL, A.DEEP, A.AZ), (A.DEEP, A.NAVY, A.ROYAL), (A.NAVY, A.NAVY, A.DEEP))[int(np.clip((g + 0.9) * 2.1 + 1.9 * (1 - near) - 0.35, 0, 4))]
                P.draw(line + np.stack([0 * x, ww * g + 2.5 * np.sin(x * f1 * r.choice((3, 4, 5)) + j + ph)], 1), ww / m * 1.02 * (0.60 + 0.70 * np.sin(x * f1 * r.choice((2, 3)) + r.uniform(0, 6.28)) ** 2), pal[r.randrange(3)])
            def part(a, L, dy, th, col):
                for wr in (-1, 0, 1):
                    t = (x - (a + wr) * PX_ * K) / L; k_ = (t >= 0) & (t <= 1)
                    if k_.sum() > 4: P.draw((line + np.stack([0 * x, ww * dy], 1))[k_], th * np.sin(np.pi * t[k_]) ** 0.7 + 0.2, col)
            for q in range(4): part(r.random(), r.uniform(150, 480), r.uniform(-0.75, 0.2), 2.6, A.WHITE if q < 1 + 2 * near else A.LCY)
            for q in range(1 + (near > 0.25) + (near > 0.7)):              # where it breaks
                a, L, z, s2 = r.random(), r.uniform(230, 470) * (1 + 0.4 * near), (0.50 + 0.30 * r.random()) * (1 + 0.55 * near), r.randrange(1 << 28)
                for wr in (-1, 0, 1):
                    X = np.linspace((a + wr) * PX_ * K, (a + wr) * PX_ * K + L, 34)
                    if X[-1] < -40 or X[0] > w + 40: continue
                    t = np.linspace(0, 1, 34); spume(P, np.stack([X, m0 + (rep + (k + 0.5) / n) * per + wob(X) - gap * 0.42], 1), 1.55 * z * np.sin(np.pi * (t ** 1.4 if s2 % 2 else 1 - (1 - t) ** 1.4)) ** 0.8 + 0.05, -1, s2, 30, (X.mean(), h * 3))
    P.grain(); c, a = P.small(W, SEA); o = np.zeros((SEA, W, 4), np.uint8); o[..., :3] = np.clip(c, 0, 255); o[..., 3] = 255; return o
HEADS = (((0.17, 0.12, 1.0), (0.44, 0.06, 0.55), (0.66, 0.10, 0.80), (0.91, 0.05, 0.45)), ((0.10, 0.06, 0.6), (0.36, 0.13, 1.0), (0.63, 0.05, 0.45), (0.82, 0.09, 0.85)))      # (where, how broad, how great)
def claws(which, seed):
    """The foam along a lip (it joins on to itself): one line of it, nowhere broken; claws and curls in tiers one behind another where it is great, running out fine between; the water dark among them."""
    P = Pic(W * K, CLAW * K); w, h = W * K, CLAW * K; per = PX_ * K; m0 = 32 * K; f1 = TAU_ / per; r = random.Random(seed)
    fat = lambda x: 0.24 + 0.86 * np.minimum(1.0, sum(a * np.exp(-np.abs((((x - m0) / per - c + 0.5) % 1 - 0.5) / b) ** 2.0) for c, b, a in HEADS[which]))
    Y = lambda x: h * 0.62 + 16 * np.sin(x * f1 * 3 + seed) + 8 * np.sin(x * f1 * 7 + 2)
    def along(a, b, up, k, st, sd):
        for wr in (-1, 0, 1):
            X = np.linspace(m0 + (a + wr) * per, m0 + (b + wr) * per, max(12, int(260 * (b - a)))); t = np.linspace(0, 1, len(X)); z = fat(X)
            if X[-1] < -80 or X[0] > w + 80: continue
            e = np.sin(np.pi * t) ** 0.5 if b - a < 0.99 else 1; spume(P, np.stack([X, Y(X) - up * z], 1), k * z * e, -1, sd, st, (X.mean(), h * 5))
    along(0, 1, 92, 1.9, 44, seed + 1)                                    # (farthest back; and nearer, tier by tier, no tier the whole way)
    for c, b, a in HEADS[which]: along(c - b * 1.5, c + b * 1.2, 44, 2.6 * a ** 0.4, 56, seed + int(c * 90)); along(c - b * 1.1, c + b * 1.5, -12, 2.9 * a ** 0.4, 62, seed + int(c * 70) + 5)
    along(0, 1, -6, 1.25, 34, seed + 3)
    P.grain(); c, a = P.small(W, CLAW); o = np.zeros((CLAW, W, 4), np.uint8); o[..., :3] = np.clip(c, 0, 255); o[..., 3] = np.where(a > 0.5, 255, 0); o[0] = o[-1] = 0; return o
def _j(j): return j[0](*j[1:])
JOBS = [(water, 5), (claws, 0, 9), (claws, 1, 31)]
def picture():
    from multiprocessing import Pool
    with Pool(4) as p: q = p.map(_j, JOBS, chunksize=1)
    im = Image.fromarray(np.concatenate(q), "RGBA"); al = im.getchannel("A"); f = im.convert("RGB").quantize(48, method=Image.MEDIANCUT, dither=0).convert("RGB"); f.putalpha(al); return f
if __name__ == "__main__": picture().save(sys.argv[1])
