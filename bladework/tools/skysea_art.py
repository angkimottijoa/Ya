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
def breaker(seed, great=False):
    """A breaker unrolled: long bands running along it, broad and calm, closer toward the lip as it steepens (dark under the lip of a `great` one, where it is hollow); the lip all foam; and a few long broken lines of foam that have run back down the face. All of it joins on to itself."""
    w, h = W * K, BRK * K; P = Pic(w, h); r = random.Random(seed); f1 = TAU_ / (PX_ * K); per = PX_ * K; x = np.linspace(-60, w + 60, 260); cy = lambda x: 86 + 13 * np.sin(x * f1 * 2 + seed) + 8 * np.sin(x * f1 * 5 + seed * 2.3); P.over((P.yy > cy(P.xx) - 4).astype(float), A.NAVY); y, j = 0.0, 0; p1, p2 = r.uniform(0, 6.28), r.uniform(0, 6.28)
    roll = lambda x, d: (4 + 12 * d) * np.sin(x * f1 * 2 + p1 + 1.6 * d) + (1 + 3 * d) * np.sin(x * f1 * 3 + p2 - 2.6 * d) + (1 + 2 * d) * np.sin(x * f1 * 7 + p1 * 3 + 4 * d)      # (the bands follow one another: they swell and sink together, and only slowly part)
    def piece(a, L, y0, d, th, col):
        for wr in (-1, 0, 1):
            X = np.linspace(a + wr * per, a + wr * per + L, 40)
            if X[-1] > -40 and X[0] < w + 40: P.draw(np.stack([X, cy(X) + y0 + roll(X, d)], 1), th * np.sin(np.pi * np.linspace(0, 1, 40)) ** 0.7 + 0.2, col)
    while y < h:                                                         # (from the lip down)
        d = y / (h - 86); st = 13 + 20 * min(1, d) + r.uniform(-2, 5); pal = (((A.NAVY, A.DEEP, A.NAVY), (A.DEEP, A.NAVY, A.ROYAL), (A.ROYAL, A.AZ, A.DEEP), (A.AZ, A.CY, A.ROYAL)) if great else ((A.DEEP, A.ROYAL, A.AZ), (A.AZ, A.CY, A.ROYAL), (A.CY, A.AZ, A.LCY), (A.ROYAL, A.AZ, A.ROYAL)))[min(3, int(d * 3.6))]
        P.draw(np.stack([x, cy(x) + y + roll(x, d)], 1), st * (0.50 + 0.22 * np.sin(x * f1 * r.choice((1, 2)) + r.uniform(0, 6.28)) ** 2), pal[j % 3]); y += st * 0.86; j += 1
        for q in range(3): piece(r.uniform(0, per), r.uniform(260, 760), y - st * r.uniform(0.2, 0.7), d, r.uniform(1.6, 5.0), pal[(j + 1 + q) % 3])
        if j % 3 == 0: piece(r.uniform(0, per), r.uniform(220, 520), y - 6, d, 2.4, A.WHITE if r.random() < 0.6 else A.LCY)
    for dy, a, L, z in ((56, 0.10, 0.42, 1.0), (84, 0.66, 0.24, 0.8), (128, 0.40, 0.34, 0.95), (190, 0.86, 0.30, 0.75), (236, 0.18, 0.26, 0.8)):
        for wr in (-1, 0, 1):
            X = np.linspace((a + wr) * per, (a + L + wr) * per, 50); t = np.linspace(0, 1, 50)
            if X[-1] > -40 and X[0] < w + 40: spume(P, np.stack([X, cy(X) + dy + roll(X, dy / (h - 86))], 1), 1.15 * z * np.sin(np.pi * t ** 1.3) ** 0.8 * (0.8 + 0.3 * np.sin(t * 11 + dy)) + 0.05, 1, seed + dy, 26, (X.mean(), -h * 3))
    for up, z0, sd in ((0, 0.72, 1), (h - 104, 0.55, 7)):                # (its lip; and its foot, where it breaks upon the water)
        for wr in (-1, 0, 1):
            X = np.linspace((wr) * per, (wr + 1) * per, 180)
            if X[-1] > -40 and X[0] < w + 40: spume(P, np.stack([X, cy(X) + up], 1), np.maximum(0.12, z0 + (0.25 if sd == 1 else 0.50) * np.sin(X * f1 * 3 + seed) + 0.15 * np.sin(X * f1 * 7)), -1 if sd == 1 else 1, seed + sd, 24, (X.mean(), h * (2 if sd == 1 else -2)))
    P.grain(); c, a = P.small(W, BRK); o = np.zeros((BRK, W, 4), np.uint8); o[..., :3] = np.clip(c, 0, 255); o[..., 3] = np.where(a > 0.5, 255, 0); return o
def claws(seed=9):
    """What falls from the lip, all along it (it joins on to itself): one line of claws, nowhere broken, swelling to great heads where it is thickest and running out fine between them; no two heads alike."""
    P = Pic(W * K, CLAW * K); w, h = W * K, CLAW * K; per = PX_ * K; f1 = TAU_ / per
    fat = lambda x: 0.30 + 0.80 * sum(a * np.exp(-np.abs((((x - m0_) / per - c + 0.5) % 1 - 0.5) / b) ** 2.2) for c, b, a in ((0.20, 0.115, 1.0), (0.47, 0.055, 0.45), (0.70, 0.085, 0.78), (0.92, 0.05, 0.35)))
    Y = lambda x: h - 44 + 9 * np.sin(x * f1 * 4 + 1) + 5 * np.sin(x * f1 * 9)
    for up, k, st in ((38, 2.9, 58), (0, 2.5, 52)):
        for wr in (-1, 0, 1):
            X = np.linspace(m0_ + wr * per, m0_ + (wr + 1) * per + 30, 240); z = fat(X)
            if X[-1] < -60 or X[0] > w + 60: continue
            P.draw(np.stack([X, Y(X) - up * z - 8 * z], 1), 24 * z, A.WHITE); spume(P, np.stack([X, Y(X) - up * z], 1), k * z, -1, seed + st, st, (X.mean(), h * 4))
    P.a[P.yy > Y(P.xx) + 10 * fat(P.xx) + 5 * np.abs(np.sin(P.xx * f1 * 31)) + 3 * np.abs(np.sin(P.xx * f1 * 47))] = 0      # (nothing of it stands up over the wave it falls from)
    P.grain(); c, a = P.small(W, CLAW); o = np.zeros((CLAW, W, 4), np.uint8); o[..., :3] = np.clip(c, 0, 255); o[..., 3] = np.where(a > 0.5, 255, 0); return o
m0_ = 32 * K
def _j(j): return j[0](*j[1:])
JOBS = [(water, 5), (breaker, 11), (breaker, 23, True), (claws, 9)]
def picture():
    from multiprocessing import Pool
    with Pool(4) as p: q = p.map(_j, JOBS, chunksize=1)
    im = Image.fromarray(np.concatenate(q), "RGBA"); al = im.getchannel("A"); f = im.convert("RGB").quantize(48, method=Image.MEDIANCUT, dither=0).convert("RGB"); f.putalpha(al); return f
if __name__ == "__main__": picture().save(sys.argv[1])
