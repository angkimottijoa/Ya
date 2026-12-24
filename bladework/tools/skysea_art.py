"""The sea in the sky (천해), painted: as the old prints paint the sea - long strands of Prussian blue, an ink line between them, bare paper for foam. One sheet, 1024 across:
    rows   0..511   the water itself: one swell of it, joining on to itself every way
    rows 512..895   two lengths of the foam that breaks along the lips of the great waves
    rows 896..1023  the same for those far off, smaller
    python3 tools/skysea_art.py out.png"""
import math, random, sys
import numpy as np
from PIL import Image
import azureart as A
from qiart import fbm, noise, smooth

W, SEA, CLAW, FAR = 1024, 512, 192, 128; TAU_ = 2 * math.pi; K = 2                          # (painted at twice the size, and brought down)
class Pic(A.Pic):
    """(A long line is painted a short length at a time: each only looks at what is near it.)"""
    def draw(self, pts, wid, col, ink=0.0, ink_col=A.INK):
        pts = np.asarray(pts, float); wid = np.broadcast_to(np.asarray(wid, float), (len(pts),)); n = 5
        for add, c in ((ink, ink_col), (0, col)) if ink else ((0, col),):
            for i in range(0, len(pts) - 1, n): m, _, b = self.line(pts[i:i + n + 1], wid[i:i + n + 1] + add); self.over(m, c, b)
PX_, PY_ = 960, 448                                                       # (what of the water repeats, across and down; the rest is a margin of the same, for the plates to lap over)
def hook(x, y, a, L, w, bend, n=16):
    """A claw of foam from (x, y): out along `a` (0: straight down; + to the right), `L` long, `w` broad at its root, bending over more and more to its point."""
    t = np.linspace(0, 1, n); th = a + bend * t ** 1.7; return np.stack([x + np.concatenate([[0], np.cumsum(np.sin(th[1:]))]) * L / (n - 1), y + np.concatenate([[0], np.cumsum(np.cos(th[1:]))]) * L / (n - 1)], 1), w * (1 - t) ** 0.8 + 0.5
def tier(P, x, y, z, r, big, run=1, gap=22, under=A.WHITE):
    """One rank of a breaking crest hanging from the line x, y: its mass, claws along its edge, long among short, each with lesser claws off its back down to its point; an ink line about the whole, and a little shade on what is behind."""
    m = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))]); C = []; d = r.uniform(0, gap); base = np.stack([x, y], 1); bw = big * 0.20 * z + 0.4
    while d < m[-1]:
        q = float(np.interp(d, m, z)); X, Y = float(np.interp(d, m, x)), float(np.interp(d, m, y)); s = r.random(); d += gap * (0.5 + 0.6 * q) * r.uniform(0.6, 1.4)
        if q < 0.08: continue
        L = big * q * (0.45 + 0.62 * s ** 1.8); p, wd = hook(X, Y + 0.10 * big * q, r.uniform(-0.45, 0.25) * run, L, L * r.uniform(0.13, 0.18) + 2.2, run * r.uniform(1.9, 3.1)); C.append((p, wd, 0)); k = 5
        while L > 22 and k < 14:                                          # lesser ones, off its back
            da = p[k + 1] - p[k]; ang = math.atan2(da[0], da[1]); l2 = (0.42 - 0.016 * k) * L * r.uniform(0.7, 1.15); C.append((*hook(p[k][0], p[k][1], ang - run * r.uniform(0.5, 1.0), l2, wd[k] * 0.62 + 0.8, run * r.uniform(1.4, 2.4), 9), 1)); k += r.choice((2, 3))
    for p, w, k in C:
        if not k: P.draw(p + [-2 * run, 5], w + 1.5, A.DEEP)
    for p, w, _ in C: P.draw(p, w + np.minimum(1.9, w), A.INK)
    P.draw(base, bw + np.minimum(1.9, bw), A.INK)
    for p, w, _ in C: P.draw(p, w, under)
    P.draw(base, bw, under)
    for p, w, k in C:                                                     # (folds of pale blue, from the lip down into the greater)
        if not k and w[0] > 5: P.draw((p + [-run * w[0] * 0.25, -0.08 * big])[0:11], 0.15 * w[:11] * np.sin(np.pi * np.linspace(0.1, 1, 11)) + 0.2, A.CY if r.random() < 0.5 else A.LCY)
def crest(P, x, y, z, seed, big=62, run=1, trail=True):
    """A crest as it breaks, hanging from the line x, y (as they lie on the picture; `z`: how great, 0..1, all along it): rank upon rank of claws one before another, the hindmost in the shade, under a lip that is whole and smooth; and streaks of foam run back over it."""
    r = random.Random(seed); bump = lambda f, a: 1 + a * np.sin(x * f + r.uniform(0, 6.28))
    for k in range(9 if trail else 0):
        a = r.uniform(0.05, 0.8); i0 = int(a * len(x)); i1 = min(len(x) - 1, i0 + r.randrange(14, 34)); t = np.linspace(0, 1, i1 - i0 + 1); zz = z[i0:i1 + 1]
        P.draw(np.stack([x[i0:i1 + 1], y[i0:i1 + 1] - (14 + 44 * r.random()) * zz - 6 * np.sin(np.pi * t)], 1), 2.6 * np.sin(np.pi * t) ** 0.8 * zz + 0.1, A.WHITE if k % 3 else A.LCY)
    n = max(3, round(big / 24)); cl = min(big, 58)                        # (the greater it is, the more ranks: never the longer claws)
    for k in range(n - 1, -1, -1):
        u = k / (n - 1); reach = bump(0.017 + 0.004 * k, 0.30 * u) * bump(0.041, 0.16 * u); tier(P, x + 9 * math.sin(k * 2.4), y + (0.02 + 0.62 * u) * (big - 20) * z ** 0.7 * reach, z ** (0.6 + 0.25 * u) * bump(0.024, 0.22), r, cl * (0.70 if k == 0 else 1.0), run, 17, A.LCY if k == n - 1 or k % 3 == 2 else A.WHITE)
def water(seed=5):
    """One great swell of it (rows: outward; the great crest at the top and bottom, a lesser at four sevenths), which joins on to itself every way: low swells one before another, each with its strands, light on its shoulder and dark in its trough; and foam running along them, most of it by the crests."""
    w, h = W * K, SEA * K; P = Pic(w, h); P.over(np.ones((h, w)), A.NAVY); x = np.linspace(-60, w + 60, 230); f1 = TAU_ / (PX_ * K); per = PY_ * K; m0 = 32 * K; n = 11; gap = per / n; r = random.Random(seed); B = []; LATE = []
    for k in range(n):
        u = (k + 0.5) / n; near = max(math.exp(-((1.0 - u) / 0.16) ** 2), math.exp(-(u / 0.05) ** 2), 0.85 * math.exp(-((4 / 7 - u) / 0.11) ** 2) if u < 0.6 else 0); ph = r.uniform(0, 6.28); a1, a2, a3 = r.choice((2, 3)), r.choice((4, 5)), r.choice((8, 9)); am = (13 + 7 * r.random()) * min(1.0, max(0.12, min(u, 1 - u, abs(u - 4 / 7)) / 0.13 - 0.2))      # (where a breaker stands on it, it lies level: so nothing of it is cut through)
        B.append((k, near, lambda x, ph=ph, a1=a1, a2=a2, a3=a3, am=am: am * np.sin(x * f1 * a1 + ph) + am * 0.5 * np.sin(x * f1 * a2 + ph * 2.1) + 4 * np.sin(x * f1 * a3 + ph), ph, a1, r.randrange(1 << 28)))
    for rep in (-1, 0, 1):
        for k, near, wob, ph, a1, sd in B:
            r = random.Random(sd); line = np.stack([x, m0 + (rep + (k + 0.5) / n) * per + wob(x)], 1); ww = gap * (0.56 + 0.16 * near) * (0.82 + 0.26 * np.sin(x * f1 * a1 + ph * 1.7) ** 2); P.draw(line, ww + 2.6, A.INK); m = 5 + int(5 * near)
            for j in range(m):
                g = -0.86 + 1.72 * (j + 0.5) / m; pal = ((A.CY, A.AZ, A.LCY), (A.AZ, A.ROYAL, A.CY), (A.ROYAL, A.DEEP, A.AZ), (A.DEEP, A.NAVY, A.ROYAL), (A.NAVY, A.NAVY, A.DEEP))[int(np.clip((g + 0.9) * 2.1 + 2.5 * (1 - near) - 0.45, 0, 4))]
                P.draw(line + np.stack([0 * x, ww * g + 2.5 * np.sin(x * f1 * r.choice((3, 4, 5)) + j + ph)], 1), ww / m * 1.02 * (0.60 + 0.70 * np.sin(x * f1 * r.choice((2, 3)) + r.uniform(0, 6.28)) ** 2), pal[r.randrange(3)])
            def part(a, L, dy, th, col):
                for wr in (-1, 0, 1):
                    t = (x - (a + wr) * PX_ * K) / L; k_ = (t >= 0) & (t <= 1)
                    if k_.sum() > 4: P.draw((line + np.stack([0 * x, ww * dy], 1))[k_], th * np.sin(np.pi * t[k_]) ** 0.7 + 0.2, col)
            for q in range(1 + int(3.5 * near)): part(r.random(), r.uniform(150, 480), r.uniform(-0.75, 0.2), 2.6, A.WHITE if q < 1 + 2 * near else A.LCY)
            for q in range((near > 0.12) + (near > 0.7)):              # where it breaks
                a, L, z, s2 = r.random(), r.uniform(460, 760) * (1 + 0.5 * near), (0.55 + 0.25 * r.random()) * (1 + 0.45 * near), r.randrange(1 << 28)
                for wr in (-1, 0, 1):
                    X = np.linspace((a + wr) * PX_ * K, (a + wr) * PX_ * K + L, 90)
                    if X[-1] < -40 or X[0] > w + 40: continue
                    t = np.linspace(0, 1, 90); LATE.append((X, m0 + (rep + (k + 0.5) / n) * per + wob(X) - gap * 0.10, z * np.sin(np.pi * (t ** 1.4 if s2 % 2 else 1 - (1 - t) ** 1.4)) ** 0.75, s2))
    for q in LATE: crest(P, *q, 54)                                       # (over all of the water: it hangs before the next swell)
    P.grain(); c, a = P.small(W, SEA); o = np.zeros((SEA, W, 4), np.uint8); o[..., :3] = np.clip(c, 0, 255); o[..., 3] = 255; return o
HEADS = (((0.02, 0.54, 1.0), (0.47, 0.74, 0.5), (0.70, 1.03, 0.78)), ((0.04, 0.36, 0.72), (0.30, 0.88, 0.95), (0.82, 1.06, 0.5)), ((0.03, 0.42, 1.0), (0.50, 0.70, 0.7), (0.76, 0.99, 0.85)))      # (from where to where, how great)
def claws(which, seed, tall, big):
    """The foam that hangs from a lip (it joins on to itself): a few long crests of it, one running out where the next begins, no two alike. (The last is for the far ones.)"""
    P = Pic(W * K, tall * K); w, h = W * K, tall * K; per = PX_ * K; f1 = TAU_ / per
    for q, (a, b, z) in enumerate(HEADS[which]):
        for wr in (-1, 0, 1):
            X = np.linspace(32 * K + (a + wr) * per, 32 * K + (b + wr) * per, 110); t = np.linspace(0, 1, 110); u = t ** 1.35 if (q + which) % 2 else 1 - (1 - t) ** 1.35
            if X[-1] < -80 or X[0] > w + 80: continue
            crest(P, X, h * 0.27 + 9 * np.sin(X * f1 * 3 + seed) + 5 * np.sin(X * f1 * 5), z * np.sin(np.pi * u) ** 0.75, seed + 7 * q, big, 1, False)
    P.grain(); c, a = P.small(W, tall); o = np.zeros((tall, W, 4), np.uint8); o[..., :3] = np.clip(c, 0, 255); o[..., 3] = np.where(a > 0.5, 255, 0); o[0] = o[-1] = 0; return o
def _j(j): return j[0](*j[1:])
JOBS = [(water, 5), (claws, 0, 3, CLAW, 124), (claws, 1, 14, CLAW, 112), (claws, 2, 25, FAR, 60)]
def picture():
    from multiprocessing import Pool
    with Pool(4) as p: q = p.map(_j, JOBS, chunksize=1)
    im = Image.fromarray(np.concatenate(q), "RGBA"); al = im.getchannel("A"); f = im.convert("RGB").quantize(48, method=Image.MEDIANCUT, dither=0).convert("RGB"); f.putalpha(al); return f
if __name__ == "__main__": picture().save(sys.argv[1])
