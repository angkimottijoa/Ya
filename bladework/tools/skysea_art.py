"""The sea in the sky (천해), painted: as the old prints paint the sea - long strands of Prussian blue, an ink line between them, bare paper for foam. One sheet, 1024 across:
    rows   0..511   the water itself: one swell of it, joining on to itself every way
    rows 512..911   two breakers, each unrolled: from where it leaves the sea (below) to its lip (above)
    rows 912..1023  the foam that falls from the lips
    python3 tools/skysea_art.py out.png"""
import math, random, sys
import numpy as np
from PIL import Image
import azureart as A
from qiart import fbm, noise, smooth

W, SEA, BRK, CLAW = 1024, 512, 200, 112; TAU_ = 2 * math.pi; K = 2                          # (painted at twice the size, and brought down)
class Pic(A.Pic):
    """(A long line is painted a short length at a time: each only looks at what is near it.)"""
    def draw(self, pts, wid, col, ink=0.0, ink_col=A.INK):
        pts = np.asarray(pts, float); wid = np.broadcast_to(np.asarray(wid, float), (len(pts),)); n = 5
        for add, c in ((ink, ink_col), (0, col)) if ink else ((0, col),):
            for i in range(0, len(pts) - 1, n): m, _, b = self.line(pts[i:i + n + 1], wid[i:i + n + 1] + add); self.over(m, c, b)
PX_, PY_ = 960, 448                                                       # (what of the water repeats, across and down; the rest is a margin of the same, for the plates to lap over)
PX_, PY_ = 960, 448                                                       # (what of the water repeats, across and down; the rest is a margin of the same, for the plates to lap over)
def spume(P, line, size, out, sd, step, toward):
    """(foam as it is throughout the Azure Dragon's arts: claw within claw)"""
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
def breaker(seed, great=False):
    """A breaker unrolled: the same strands as the water's, running along it, closer and lighter toward the lip, as it steepens; the lip all foam, and more that has run back down the face."""
    w, h = W * K, BRK * K; P = Pic(w, h); r = random.Random(seed); f1 = TAU_ / (PX_ * K); x = np.linspace(-60, w + 60, 260); cy = lambda x: 86 + 13 * np.sin(x * f1 * 2 + seed) + 8 * np.sin(x * f1 * 5 + seed * 2.3); P.over((P.yy > cy(P.xx) - 4).astype(float), A.NAVY); y, j = 0.0, 0
    while y < h:                                                         # (from the lip down)
        d = y / (h - 86); st = 9 + 17 * min(1, d) + r.uniform(-2, 4); wob = (3 + 11 * d) * np.sin(x * f1 * r.choice((3, 4, 5)) + r.uniform(0, 6.28)) + (1 + 4 * d) * np.sin(x * f1 * 9 + r.uniform(0, 6.28)); pal = (((A.NAVY, A.DEEP, A.NAVY), (A.DEEP, A.NAVY, A.ROYAL), (A.ROYAL, A.AZ, A.DEEP), (A.AZ, A.CY, A.ROYAL)) if great else ((A.DEEP, A.ROYAL, A.AZ), (A.AZ, A.CY, A.ROYAL), (A.CY, A.AZ, A.LCY), (A.ROYAL, A.AZ, A.ROYAL)))[min(3, int(d * 3.6))]
        P.draw(np.stack([x, cy(x) + y + wob], 1), st * (0.42 + 0.34 * np.sin(x * f1 * r.choice((2, 3)) + r.uniform(0, 6.28)) ** 2), pal[r.randrange(3)], 1.2 if j % 3 == 0 else 0); y += st * 0.86; j += 1
        if j % 2 == 0: a, L = r.uniform(0, w), r.uniform(140, 420); k_ = (x > a) & (x < a + L); t = np.linspace(0, 1, max(1, k_.sum())); k_.sum() > 5 and P.draw(np.stack([x, cy(x) + y + wob - 6], 1)[k_], 2.6 * np.sin(np.pi * t) ** 0.7 + 0.2, A.WHITE if r.random() < 0.6 else A.LCY)
    spume(P, np.stack([x, h - 10 - 12 * (0.5 + 0.5 * np.sin(x * f1 * 4 + seed))], 1), np.maximum(0.12, 0.60 + 0.50 * np.sin(x * f1 * 4 + seed) + 0.2 * np.sin(x * f1 * 13)), -1, seed + 7, 20, (w / 2, h * 3))      # (the water breaks along its foot, too)
    for dy, z, st, c in ((150, 0.62, 19, 1.0), (92, 0.80, 20, 2.6), (44, 0.95, 22, 4.4)):      # (each line of it comes and goes along the wave)
        g = np.clip(0.30 + 0.85 * np.sin(x * f1 * 3 + c * seed) * 0.6 + 0.5 * np.sin(x * f1 * 7 + c), 0, 1); spume(P, np.stack([x, cy(x) + dy + 13 * np.sin(x * f1 * 4 + c)], 1), 1.4 * z * g, -1, seed + dy, st * 1.5, (w / 2, h * 2))
    spume(P, np.stack([x, cy(x)], 1), 0.70 + 0.25 * np.sin(x * f1 * 3 + seed), -1, seed + 1, 22, (w / 2, h * 2)); P.grain(); c, a = P.small(W, BRK); o = np.zeros((BRK, W, 4), np.uint8); o[..., :3] = np.clip(c, 0, 255); o[..., 3] = np.where(a > 0.5, 255, 0); return o
def claws(seed=9):
    """What falls from the lip (it joins on to itself): heads of great claws, few and large, since they are seen from far; no two heads as broad or as high, each fine at both its ends, with the blue between."""
    P = Pic(W * K, CLAW * K); h = CLAW * K; per = PX_ * K
    for n, (a, b, z) in enumerate(((0.02, 0.36, 1.0), (0.38, 0.52, 0.66), (0.54, 0.83, 0.92), (0.85, 0.985, 0.6))):
        X = np.linspace(m0_ + a * per, m0_ + b * per, 60); t = np.linspace(0, 1, 60); u = t ** 1.5 if n % 2 else 1 - (1 - t) ** 1.5; Z = z * np.sin(np.pi * u) ** 0.7; Y = h - 74 + 8 * np.sin(t * 9 + n)
        P.draw(np.stack([X, Y - 6 * Z], 1), 15 * Z + 1, A.WHITE)
        for up, k, st in ((34, 2.7, 60), (0, 3.4, 62)): spume(P, np.stack([X, Y - up * Z], 1), k * Z + 0.05, -1, seed + n + st, st, (X.mean(), h * 4))
    P.grain(); c, a = P.small(W, CLAW); o = np.zeros((CLAW, W, 4), np.uint8); o[..., :3] = np.clip(c, 0, 255); o[..., 3] = np.where(a > 0.5, 255, 0); return o
m0_ = 32 * K
def _j(j): return j[0](*j[1:])
JOBS = [(water, 5), (breaker, 11), (breaker, 23, True), (claws, 9)]
def picture():
    from multiprocessing import Pool
    with Pool(4) as p: q = p.map(_j, JOBS, chunksize=1)
    im = Image.fromarray(np.concatenate(q), "RGBA"); al = im.getchannel("A"); f = im.convert("RGB").quantize(48, method=Image.MEDIANCUT, dither=0).convert("RGB"); f.putalpha(al); return f
if __name__ == "__main__": picture().save(sys.argv[1])
