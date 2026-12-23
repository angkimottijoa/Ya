"""The seven sword qi of Rex's Masterworks, each in the shape its own weapon would cut (tools/qi_rex.py has the table, tools/qiwarp.py asks for them).

They are strokes of a great brush: one edge as fine as a razor, burning; behind it the body of the stroke, drawn out in its own hairs until it runs dry and tears. No line is drawn
round anything and nothing sits on them; what tells them apart is how the weapon moves, how the stroke tears, and what light is in it.

  rex_tide   a trident     three strokes side by side, breaking into spray along their edges
  rex_ice    a spear       hardly a stroke at all: a hair of light with splinters standing off it, clear as glass
  rex_star   a staff       no cut: a ring of light brushed in dark ink, and the shaft that goes from it
  rex_judge  a hammer      short, broad, blunt: the air driven together before it, and lightning where it lands
  rex_night  a drawn blade a long black tear with a red edge, smoking
  rex_levi   daggers       three short ones over each other, quick
  rex_drake  a greatsword  the widest: black heat, molten along the edge, its far side blowing away as fire

Dark, muted inks; one bright edge; and from most of them something comes away as the stroke dies, as the butterflies leave theirs: plovers off the sea, crows off the night, scales
and ash off the dragon.

Ten frames each: arc and ring lie in the plane of the cut, the edge going from the bottom round +x to the top; lance along +x; strip stands across its way.
"""
import math, random
import numpy as np
from brushes import mist, ss
from qiart import blur

SIZES = {"arc": (256, 256), "ring": (256, 256), "lance": (320, 120), "strip": (320, 120)}
OUT = {"arc": (208, 208), "ring": (208, 208), "lance": (224, 84), "strip": (224, 84)}      # (what is kept: the same grain as every other qi sword's)
NF = 10
HI = [0.46, 0.84, 1.0]                                                # (how far the edge has come in the first frames)
END = [0, 0, 0, 0.02, 0.07, 0.15, 0.27, 0.42, 0.60, 0.80]             # (how far it has run dry)
rgb = lambda *a: np.array([[int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)] for h in a])
def moon(u, peak=0.62, p=0.8): u = np.clip(u, 1e-4, 1 - 1e-4); return np.sin(np.pi * u ** (math.log(0.5) / math.log(peak))) ** p
def tone(R, t): t = np.clip(t, 0, 1) * (len(R) - 1); i = np.minimum(t.astype(int), len(R) - 2); f = (t - i)[..., None]; return R[i] * (1 - f) + R[i + 1] * f

class Pic:
    """One frame, drawn twice as large. x to the right, y up, from the middle."""
    def __init__(s, mode, i, n=NF):
        s.mode, s.W, s.H = mode, *SIZES[mode]; s.t = i * (NF - 1) / (n - 1); k = s.t; a = int(k); f = k - a; s.end = END[a] * (1 - f) + END[min(9, a + 1)] * f; s.hi = HI[i] if i < 3 else 1.0; yy, xx = np.mgrid[0:s.H * 2, 0:s.W * 2].astype(float); s.x, s.y = (xx + .5) / 2 - s.W / 2, s.H / 2 - (yy + .5) / 2; s.P = np.zeros(s.x.shape + (4,)); s.r, s.a = np.hypot(s.x, s.y), np.degrees(np.arctan2(s.y, s.x))
    def over(s, col, al): al = np.clip(al, 0, 1)[..., None]; s.P[..., :3] = s.P[..., :3] * (1 - al) + col * al; s.P[..., 3:] = al + s.P[..., 3:] * (1 - al)      # (premultiplied)
    def light(s, col, al): s.P[..., :3] = 1 - (1 - np.clip(s.P[..., :3], 0, 1)) * (1 - np.clip(al, 0, 1)[..., None] * np.asarray(col)); s.P[..., 3] = 1 - (1 - s.P[..., 3]) * (1 - np.clip(al, 0, 1))
    # the ways a stroke can lie: how far along (0..1), how far out from its edge
    def arc(s, span, R, tail=0.0): u = (s.a + span / 2) / span; return u, s.r - (R - tail * (1 - np.clip(u, 0, 1)) ** 2)
    def line(s, a, b, bow): L = math.hypot(b[0] - a[0], b[1] - a[1]); d = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); u = ((s.x - a[0]) * d[0] + (s.y - a[1]) * d[1]) / L; q = np.clip(u, 0, 1); w = (s.x - a[0]) * d[1] - (s.y - a[1]) * d[0] - bow * 4 * q * (1 - q); return u, w if bow >= 0 else -w
    def brush(s, u, w, T, R, seed, hi=None, dry=0.62, hairs=(4, 7, 22), warp=0.0, edge=1.0, ew=1.0, ec=(1, 1, 1), end=None, tail=0.55, body=1.0, flick=0.0):
        """One stroke. T(u): how broad; R: its inks from the edge inward; dry: how soon it tears; warp: how far the hairs are blown about; ew: how fine its edge is."""
        hi = s.hi if hi is None else hi; end = s.end if end is None else end; k = np.clip(u / hi, 0, 1); on = ss(0, 0.012, u) * ss(0, 0.012, hi - u); Tw = np.maximum(T(k), 1e-3); q = -w / Tw
        if warp: q = q + warp * np.clip(q, 0, 1) * (mist(u * 7 - s.t * 0.25, q * 2.2 + 5, 7, seed + 90) - 0.5) * 2
        a, b, c = hairs; h = 0.6 * mist(u * a, q * b + 11, a, seed) + 0.4 * mist(u * a * 2 + 0.3, q * c + 3, a * 2, seed + 30); lim = 0.13 + dry * np.clip(q, 0, 2) ** 1.35 + end * (0.65 + 0.55 * (1 - k)) + tail * (1 - k) ** 4
        cov = ss(-0.02, 0.09, h - lim) * ss(-0.35 / np.maximum(Tw, 1), 0.35 / np.maximum(Tw, 1) + 1e-3, q) * on * (q < 1.6) * ss(0.2, 1.2, Tw); t = np.clip(q * 0.80 + (h - 0.5) * 1.15 + 0.06, 0, 1); s.over(tone(R, t), cov * body)
        if edge: e = np.exp(-(np.where(w > 0, w * 1.9, w) / ew) ** 2) * on * ss(0, 0.16, k) * ss(0.2, 2.5, Tw) * ss(end * 1.25 - 0.22, end * 1.25, 0.25 + 0.75 * mist(u * 9, w * 0 + 2, 9, seed + 50) * (0.4 + 0.6 * k)); s.light(ec, e * edge)
        return q, k, on
    def spray(s, u, w, reach, col, seed, amt, hi=None, fine=1.0):
        """Fine drops torn off the edge and driven out from it, thinner the further they go."""
        hi = s.hi if hi is None else hi; c = 2.6 * fine; X, Y = s.x + s.t * 1.3, s.y - s.t * 0.4; i, j = np.floor(X / c), np.floor(Y / c); rn = lambda z: np.modf(np.abs(np.sin(i * 127.1 + j * 311.7 + z * 74.7 + seed) * 43758.5453))[0]; dx, dy = X / c - i - 0.3 - 0.4 * rn(1), Y / c - j - 0.3 - 0.4 * rn(2); rad = 0.10 + 0.26 * rn(3) ** 2; k = np.clip(u / hi, 0, 1); far = np.clip(w / (reach * (0.25 + k)), -0.3, 1.2); p = amt * np.exp(-far * 2.6) * (far > -0.15) * (far < 1) * ss(0.12, 0.6, k) * (u > 0) * (u < hi + 0.02) * (0.3 + 1.2 * ss(0.4, 0.65, mist(u * 14, w / 9 + 2, 14, seed + 3))); s.light(col, (rn(4) < p) * ss(rad + 0.12, rad - 0.05, np.hypot(dx, dy)) * 0.95)
    def bolt(s, pts, w, col, glow, k=1.0):
        d = np.full(s.x.shape, 1e9); n = len(pts) - 1; tw = np.zeros(s.x.shape)
        for q, (a, b) in enumerate(zip(pts, pts[1:])): L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + 1e-9; f = np.clip(((s.x - a[0]) * (b[0] - a[0]) + (s.y - a[1]) * (b[1] - a[1])) / L2, 0, 1); e = np.hypot(s.x - a[0] - f * (b[0] - a[0]), s.y - a[1] - f * (b[1] - a[1])); m = e < d; d = np.where(m, e, d); tw = np.where(m, 1 - 0.75 * (q + f) / n, tw)
        s.light(glow, 0.50 * np.exp(-(d / (w * 4.5)) ** 1.3) * k * (0.4 + 0.6 * tw)); s.light(col, np.exp(-(d / (w * tw + 0.15)) ** 2) * k)
    def done(s, veil, k=0.42, r=7):
        """Down to the grain it is kept at: hard edges, few steps of tone; and a breath of its own dark behind it."""
        m = np.clip(np.minimum(np.minimum(s.x + s.W / 2, s.W / 2 - s.x), np.minimum(s.y + s.H / 2, s.H / 2 - s.y)) / 3, 0, 1)[..., None]; return grain(s.P * m, OUT[s.mode], veil, k * 0.62, r)

def fit(P, size): from PIL import Image; return np.dstack([np.asarray(Image.fromarray(P[..., c].astype(np.float32), "F").resize(size, Image.BOX)) for c in range(4)]).astype(float)
def grain(P, size, veil=(0, 0, 0), k=0.0, r=7, steps=9):
    q = fit(P, size); a = np.clip(q[..., 3], 0, 1); c = np.clip(q[..., :3] / np.maximum(a, 1e-4)[..., None], 0, 1); v = c.max(-1, keepdims=True); c = c * (np.round(v * steps) / steps) / np.maximum(v, 1e-4); hard = ss(0.22, 0.62, a); a = np.where(a > 0.22, np.maximum(hard, a * 0.6), a * 0.75)
    z = size[0] / 256 if size[0] == size[1] else size[0] / 320; b = np.clip(blur(a, r * z) * k + blur(a, r * 2 * z) * k * 0.6, 0, 0.42) * (1 - a); A = a + b; C_ = (c * a[..., None] + np.asarray(veil) * b[..., None]) / np.maximum(A, 1e-5)[..., None]; return np.ascontiguousarray((np.clip(np.dstack([C_, A]), 0, 1) * 255 + 0.5).astype(np.uint8))

# what comes away from them: small, dark, few
def bird(s, x, y, z, an, flap, body, tip, long=1.0):
    """A bird seen from a little above, wings up or down: `body` its ink, `tip` the far half of its wings."""
    c, n = math.cos(an), math.sin(an); X, Y = ((s.x - x) * c + (s.y - y) * n) / z, ((s.y - y) * c - (s.x - x) * n) / z; q = np.abs(Y) / long; lead = 0.16 + 0.55 * np.sin(np.clip(q, 0, 1) * math.pi * 0.75) * (0.45 + 0.55 * flap) - 0.95 * q ** 2 * (1.2 - flap); ch = 0.44 * (1 - np.clip(q, 0, 1)) ** 0.55 * (1 - 0.18 * (np.modf(q * 6)[0] > 0.7) * (q > 0.45)); w = (q < 1) * ss(0.05, -0.05, np.abs(X - lead + ch * 0.5) - ch * 0.5)
    b = ss(0.06, -0.06, np.abs(Y) - 0.17 * np.clip(1 - ((X - 0.05) / 0.72) ** 2, 0, 1) ** 0.6) * (np.abs(X) < 0.8); t = ss(0.05, -0.05, np.abs(Y) - 0.10 - 0.22 * np.clip(-X - 0.55, 0, 1)) * (X < -0.5) * (X > -1.0); s.over(np.where((q > 0.5)[..., None], tip, body), w); s.over(np.array(body), np.maximum(b, t))
def flock(s, pts, body, tip, z=13, seed=1, long=1.0, out=1.0):
    """`pts`: where on the stroke each sits, and which way it leaves (degrees). They lie in it until it begins to die, then go, each in its time, beating."""
    r = random.Random(seed)
    for k, (x, y, an) in enumerate(pts):
        z_, t0, sp = z * r.uniform(0.75, 1.25), 1.2 + 2.6 * r.random(), r.uniform(5, 9) * out; t = s.t - t0; a = math.radians(an + r.uniform(-25, 25) + 5 * max(0, t))
        if t < 0: continue
        bird(s, x + math.cos(a) * sp * t, y + math.sin(a) * sp * t + 0.5 * t, z_ * min(1, 0.55 + 0.3 * t), a, 0.5 + 0.5 * math.sin(t * 2.4 + k * 1.7), body, tip, long)
def shed(s, pts, R, z=7, seed=2, fall=1.2, out=1.0):
    """Scales, or flakes of ash: they lift out of the stroke edge first, turn over and drop behind it."""
    r = random.Random(seed)
    for k, (x, y, an) in enumerate(pts):
        z_, t0, sp, w = z * r.uniform(0.5, 1.3), 1.0 + 4.0 * r.random(), r.uniform(2.5, 7) * out, r.uniform(-0.5, 0.5); t = s.t - t0
        if t < 0: continue
        a = math.radians(an + r.uniform(-40, 40)); X, Y = s.x - x - math.cos(a) * sp * t, s.y - y - math.sin(a) * sp * t + fall * t * t * 0.35; b = a + w * t; X, Y = (X * math.cos(b) + Y * math.sin(b)) / z_, (Y * math.cos(b) - X * math.sin(b)) / (z_ * (0.25 + 0.6 * abs(math.cos(t * 0.9 + k)))); f = np.abs(Y) - 0.62 * np.clip((1 - X) / 1.5, 0, 1) ** 0.6 * (X > -0.7); al = ss(0.08, -0.08, f) * (X < 1) * (X > -0.7); s.over(tone(R, 0.25 + 0.5 * (Y < 0) + 0.2 * (X < -0.3)), al * float(np.clip((9.3 - s.t) / 2, 0, 1))); s.light(R[0], al * np.exp(-((X + 0.62) / 0.12) ** 2) * 0.7)
def along(R, a0, a1, n, seed, d=0, turn=0):
    r = random.Random(seed); return [((R - d * r.random()) * math.cos(a), (R - d * r.random()) * math.sin(a), math.degrees(a) + turn) for a in (math.radians(a0 + (a1 - a0) * (k + r.random()) / n) for k in range(n))]

def zig(a, an, L, r, n=7, wild=0.20):
    d = (math.cos(an), math.sin(an)); P = [a]
    for k in range(1, n + 1): j = (r.random() - 0.5) * 2 * wild * L * (0.4 + 0.6 * (k < n)); P.append((a[0] + d[0] * L * k / n - d[1] * j, a[1] + d[1] * L * k / n + d[0] * j))
    return P
def windings(s, R, r0=0.55, turn=390.0, f=None):
    """A stroke wound once round and a little over: the later turn lies over the first."""
    for w_ in (0, 1): u = (((s.a + 160) % 360) + 360 * w_) / turn; f(u, s.r - R * (r0 + (1 - r0) * ss(0, 0.8, np.clip(u, 0, 1))))
def thrust(s, hi, T, R, seed, u0=0.02, y0=0.0, sg=None, **k):
    """A stroke driven straight: burning down its middle, drawn out to either side."""
    u = (s.x + s.W / 2 - 8) / (s.W - 16); y = s.y - y0; u = (u - u0) / (1 - u0); s.brush(u, -np.abs(y) - 0.01, T, R, seed, hi=hi, **k); return u, y

# ---------------------------------------------------------------- the Sea's Trident
TIDE = rgb("e9ece4", "b9ccd0", "7598a8", "406a86", "234763", "152c47", "0b1829"); FOAM = (0.94, 0.96, 0.93)
INKB, PALE = np.array([.10, .15, .22]), np.array([.88, .91, .90])
def tide(mode, i, n=NF):
    s = Pic(mode, i, n)
    if mode == "strip":                                               # a sea getting up, seen from in front: three swells one behind another, their crests blown off
        for q, (a, b, bow, wd, t0) in enumerate((((-150, -52), (96, -50), -62, 40, 0.0), ((-96, -56), (150, -44), -74, 46, 0.5), ((-128, -58), (128, -56), -40, 44, 0.9))):
            k_ = float(np.clip((s.t - t0 + 0.8) / 1.8, 0, 1)); u, w = s.line(a, b, bow); (s.brush(u, w, lambda k: wd * moon(k, 0.66, 0.6), TIDE, 11 + q, hi=k_, dry=0.42, hairs=(4, 6, 20), warp=0.20, ew=1.7, ec=FOAM), s.spray(u, w, 22, FOAM, q, 0.7, hi=k_)) if k_ > 0.05 else None
        flock(s, [(-40, 4, 100), (30, 16, 60), (84, -8, 40)], INKB, PALE, 11, 3)
        return s.done((0.03, 0.07, 0.14))
    if mode == "lance":                                               # the three tines, the middle one ahead
        for y0, hi, a, wd, sd in ((25, 0.84, 0.10, 11, 1), (-25, 0.84, 0.10, 11, 2), (0, 1.0, 0.0, 17, 3)):
            u = (s.x + s.W / 2 - 8) / (s.W - 16); yc = y0 * (0.35 + 0.65 * ss(0, 0.7, u)); u_, y = thrust(s, s.hi * hi, lambda k: wd * moon(k, 0.74, 0.85), TIDE, 20 + sd, a, yc, dry=0.55, hairs=(4, 5, 14), ew=1.5, ec=FOAM); s.spray(u_, np.abs(y) - wd * 0.55 * moon(np.clip(u_ / max(0.1, s.hi * hi), 0, 1), 0.74), 16, FOAM, sd, 0.42, hi=s.hi * hi)
        return s.done((0.03, 0.07, 0.14))
    for q, (R, T, tl) in enumerate(((66, 17, 0.10), (90, 22, 0.05), (117, 31, 0.0))):
        def one(u, w, q=q, T=T, tl=tl): u = (u - tl) / (1 - tl * 1.6); s.brush(u, w, lambda k: T * moon(k, 0.66, 0.8), TIDE, 31 + q, dry=0.60, hairs=(4, 6, 19), warp=0.10, ew=1.5, ec=FOAM); s.spray(u, w, 9 + 3 * q, FOAM, q, 0.55)
        if mode == "arc": one(*s.arc(222 - 8 * (2 - q), R))
        else: windings(s, R, 0.60, 385, one)
    flock(s, along(100, -50, 88, 6, 5, 40, 10) if mode == "arc" else along(100, -120, 200, 8, 6, 30, 30), INKB, PALE, 12, 4)
    return s.done((0.03, 0.07, 0.14))

# ---------------------------------------------------------------- the Ice Spear
ICE = rgb("f7fafb", "d9e6ec", "a9c2d0", "7596ad", "4a6a86", "2c4460", "172639")
def splinters(s, u, w, K, L, seed, hi, lean=0.6, wide=1.0):
    """Blades of clear ice standing off a line, leaning the way it went: each two planes meeting in a bright ridge, the light going through."""
    r = random.Random(seed); arc = {"arc": 380.0, "ring": 560.0}.get(s.mode, s.W); up = 1 - s.end
    for k in range(K):
        c = 0.10 + 0.86 * (k + 0.5 * r.random()) / K; H = L(c) * (0.45 + 0.75 * r.random() ** 1.3); g = float(np.clip((hi - c) * 3.0 + 0.10, 0, 1)); W_ = (1.5 + H * 0.072) * wide
        if g <= 0.02 or r.random() < s.end * 1.1: continue
        H *= g; o = w - 13 * s.end * r.random(); f = o / H; X = (u - c) * arc - o * lean; m = np.abs(X) / (W_ * np.where(f < 0.62, 0.62 + 0.6 * f, np.maximum(1e-3, (1 - f) / 0.38) * 0.99)); al = ss(1.06, 0.92, m) * (f > -0.12) * (f < 1); left = X < W_ * 0.12
        col = np.where(left[..., None], tone(ICE, 0.10 + 0.42 * (1 - f)), tone(ICE, 0.50 + 0.40 * (1 - f))); s.over(col, al * (0.62 + 0.30 * np.clip(f, 0, 1))); s.light((1, 1, 1), np.exp(-((X - W_ * 0.12) / 0.45) ** 2) * (f > 0) * (f < 1) * al * 0.9); s.light((0.85, 0.96, 1), np.exp(-((m - 0.95) / 0.10) ** 2) * (f > 0) * (f < 1) * left * 0.55)
def ice(mode, i, n=NF):
    s = Pic(mode, i, n)
    if mode in ("lance", "strip"):
        hi = s.hi; u = (s.x + s.W / 2 - 8) / (s.W - 16); splinters(s, u, np.abs(s.y) - 1.5, 17, lambda c: 34 * math.sin(math.pi * min(1, c * 1.05 + 0.08)) ** 0.8 * (1 - 0.35 * c), 4 + 0, hi * 0.80, 1.55, 0.9) ; thrust(s, hi, lambda k: 8.0 * moon(k, 0.40, 0.55), ICE, 41, dry=0.30, hairs=(3, 4, 9), ew=1.5, tail=0.2); d = np.abs(s.y); m = ss(hi, hi - 0.02, u) * (u > 0.0); tip = 7.5 * np.clip((hi - u) / 0.42, 0, 1) ** 0.8 * ss(0, 0.5, u); s.over(tone(ICE, 0.12 + 0.55 * (s.y < 0)), ss(0.4, -0.4, d - tip) * m * (1 - ss(0.3, 0.75, s.end + 0.3 * mist(u * 8, s.y / 8, 8, 5)))); s.light((1, 1, 1), np.exp(-(s.y / 0.8) ** 2) * m * (1 - s.end))
        s.spray(u, d - 5, 40, (0.9, 0.97, 1), 5, 0.12, hi=hi); return s.done((0.08, 0.14, 0.24), 0.36)
    def one(u, w): splinters(s, u, w, 23 if mode == "arc" else 32, lambda c: 8 + 36 * float(ss(0.0, 0.85, np.array(c))) ** 1.2, 8, s.hi); s.brush(u, w, lambda k: 11 * moon(k, 0.7, 0.8), ICE, 43, dry=0.5, hairs=(4, 4, 11), ew=1.35); s.spray(u, w, 34, (0.9, 0.97, 1), 7, 0.13); s.spray(u, -w - 6, 26, (0.8, 0.93, 1), 8, 0.08)
    one(*s.arc(214, 88)) if mode == "arc" else windings(s, 86, 0.62, 375, one); return s.done((0.08, 0.14, 0.24), 0.36)

# ---------------------------------------------------------------- the Staff of Judgment
VOW = rgb("f3eedd", "c4bda8", "83849a", "4a5074", "2a3054", "181c38", "0d0f22"); OATH, DUSK = (0.99, 0.95, 0.82), (0.66, 0.56, 0.36)
def needles(s, w, A, K, L, seed, live, thin=1.0):
    """Fine rays standing out from a line, each its own length: a nimbus."""
    r = random.Random(seed); E = np.zeros(s.x.shape)
    for k in range(K): a = (k + 0.6 * (r.random() - 0.5)) / K; l = L * (0.25 + 0.75 * r.random() ** 2) * (1.25 if k % 4 == 0 else 0.7); d = np.abs((A - a + 0.5) % 1 - 0.5) * 2 * math.pi * s.r; f = np.clip(1 - w / l, 0, 1); E = np.maximum(E, ss(1, 0, d / (1.3 * thin * f + 0.05)) * (w > -3) * (f > 0) * (0.35 + 0.65 * f))
    s.light(OATH, E * live)
def stars(mode, i, n=NF):
    """No cut, and nothing of the sky's furniture: one ring of light brushed in dark ink, its rays standing out of it, and what goes from it, a shaft burning white down its middle with the ink torn along both sides."""
    s = Pic(mode, i, n); live = float(np.clip(1.1 - s.end * 1.5, 0, 1)); d = np.abs(s.y)
    if mode == "strip":                                               # one length of the shaft; the next begins where it ends
        ph = i * 0.23; u = (s.x + s.W / 2) / s.W; o = (0.35, 0.8, 1.15)[i] if i < 3 else 1.0; T = o * 23 * (0.62 + 0.76 * mist(u * 3 - ph, s.y * 0 + 2 + 3 * (s.y > 0), 3, 91)); q = d / np.maximum(T, 1); side = 9.0 * (s.y > 0); h = 0.55 * mist(u * 3 - ph * 2, q * 4 + side, 3, 92) + 0.45 * mist(u * 7 - ph * 5, q * 9 + side, 7, 93); s.over(tone(VOW, 0.10 + 0.95 * q + (0.5 - h) * 0.7), ss(0, 0.07, h - (0.16 + 0.42 * q + s.end * 1.05)) * (q < 1.7)); core = o * 2.5 * (0.75 + 0.5 * mist(u * 5 - ph * 4, s.y * 0, 5, 94)); gap = ss(s.end * 1.3 - 0.2, s.end * 1.3 - 0.02, mist(u * 6 - ph, s.y * 0 + 4, 6, 95)) if s.end else 1.0; s.light(DUSK, 0.60 * np.exp(-(d / (core * 3.4)) ** 1.5) * gap); s.light(OATH, np.exp(-(d / core) ** 2) * gap); [s.light(OATH, 0.8 * np.exp(-((s.y - y_ - 3.0 * np.sin(2 * math.pi * (u - ph) + y_)) / 0.55) ** 2) * ss(0.48, 0.62, mist(u * 4 - ph * 3, s.y * 0 + y_ + 20, 4, 96)) * gap) for y_ in (-13, 9, 17)]; P = s.P; return grain(P, OUT[mode], (0.03, 0.03, 0.07), 0.24, 7)
    if mode == "lance":                                               # the same, let go: gathered to a point, the ink streaming off behind
        u = (s.x + s.W / 2 - 8) / (s.W - 16); hi = max(s.hi, 0.8); k = np.clip(u / hi, 0, 1); s.brush(u, -d - 0.01, lambda k: 21 * moon(k, 0.80, 0.8), VOW, 97, hi=hi, dry=0.58, hairs=(4, 5, 15), warp=0.10, edge=0, tail=0.6); on = (u > 0) * (u < hi) * live; g = 3.2 * moon(k, 0.86, 1.1) + 0.3; s.light(DUSK, 0.65 * np.exp(-(d / (g * 3.2)) ** 1.5) * on * k); s.light(OATH, np.exp(-(d / g) ** 2) * on * ss(0, 0.3, k)); X = (hi * (s.W - 16) + 8 - s.W / 2) - 26; s.light(OATH, np.exp(-(np.abs(s.x - X) / 1.1) ** 2) * np.clip(1 - d / 34, 0, 1) ** 1.5 * live); s.light(OATH, np.exp(-(np.hypot(s.x - X, s.y) / 6) ** 2) * live); s.spray(u, d - 5, 24, (0.86, 0.78, 0.60), 9, 0.16, hi=hi); return s.done((0.03, 0.03, 0.07), 0.40)
    if mode == "arc": u, w = s.arc(196, 88); s.brush(u, w, lambda k: 24 * moon(k, 0.6, 0.8), VOW, 98, dry=0.5, hairs=(4, 6, 18), ew=1.4, ec=OATH); needles(s, w, s.a / 360 + 0.5, 34, 34, 5, live * ss(0, 0.2, u) * ss(s.hi, s.hi - 0.15, u)); return s.done((0.03, 0.03, 0.07), 0.38)
    g = (0.66, 0.88, 1.0)[i] if i < 3 else 1.0 + 0.012 * (s.t - 2); R = 76 * g
    for q, (R_, T_, a0) in enumerate(((R * 0.66, 11, 40), (R, 27, 215))):      # (two strokes of the brush, the inner lighter; each closes on its own beginning)
        A = ((s.a - a0) % 360) / 360; u = A * 1.0; w = s.r - R_ * (1 + 0.035 * (A - 0.5)); s.brush(u, w, lambda k: T_ * (0.45 + 0.75 * np.sin(math.pi * np.clip(k, 0, 1)) ** 0.7), VOW, 99 + q, hi=min(1, s.hi + 0.001), dry=0.50, hairs=(5, 6, 18), warp=0.12, ew=1.3, ec=OATH, tail=0.25)
    needles(s, s.r - R * 1.02, s.a / 360 + 0.5, 28, 46 * g, 6, live * (ss(s.hi, s.hi - 0.1, ((s.a - 215) % 360) / 360) if s.hi < 1 else 1)); s.light(DUSK, 0.35 * np.exp(-np.abs(s.r - R) / 8) * live); return s.done((0.03, 0.03, 0.07), 0.38)

# ---------------------------------------------------------------- the Hammer of Judgment
GOLD = rgb("f6eed8", "ddc592", "a98a52", "6f5630", "43331f", "282019", "151210"); HOT, AMB = (0.98, 0.95, 0.86), (0.72, 0.52, 0.26)
def fissures(s, u, q, T, live, seed):
    """Light in the cracks of something heavy."""
    m = mist(u * 7, q * 2.4 + 3, 7, seed); m2 = mist(u * 15, q * 5 + 9, 15, seed + 4); s.light(AMB, 0.55 * np.exp(-((m - 0.5) / 0.030) ** 2) * T * live); s.light(HOT, np.exp(-((m - 0.5) / 0.009) ** 2) * T * live); s.light(HOT, 0.55 * np.exp(-((m2 - 0.5) / 0.008) ** 2) * T * live * ss(0.5, 0.6, m))
def judge(mode, i, n=NF):
    """Iron, not gold: dark, broad and blunt, with the light only in its front and in its cracks."""
    s = Pic(mode, i, n); r = random.Random(70 + i // 2); live = float(np.clip(1.15 - s.end * 1.7, 0, 1)); IRON = rgb("8a7044", "4a3a28", "2c241e", "1b1714", "110f0e", "1f1a18", "38302a"); STONE = IRON
    def rubble(pts, z): shed(s, pts, IRON, z, 77, 2.4, 1.5)
    if mode == "strip":                                               # the ground struck: a black wall of it thrown up, light coming through from under
        g = float(ss(-1.5, 1.6, np.array(s.t))); u = s.x / s.W + 0.5; b = np.sin(np.pi * np.clip(u, 0, 1)); h = np.maximum(1, (12 + 100 * b ** 1.5 * (0.45 + 1.0 * mist(u * 9, s.y * 0 + 2, 9, 71))) * g); f = (s.y + s.H / 2) / h; q = mist(u * 16, f * 1.1 - s.t * 0.08, 16, 72) * 0.6 + 0.4 * mist(u * 44, f * 1.8 + 5, 44, 73); al = ss(0, 0.07, q - (0.10 + 0.52 * np.clip(f, 0, 2) ** 2 + s.end * 0.8)) * ss(0, 0.1, b); s.over(tone(IRON, 0.10 + 0.55 * f + (0.5 - q) * 1.1), al); fissures(s, u, f, al * ss(1, 0.2, f), live, 85); s.light(AMB, 0.7 * np.exp(-((s.y + s.H / 2) / 9) ** 2) * live * b); rubble([(x, 6, 90) for x in range(-90, 91, 13)], 9); return s.done((0.05, 0.04, 0.03), 0.45)
    if mode == "lance":                                               # the air driven together before a blunt head, dust and all dragged after it
        hi = s.hi; X0 = -s.W / 2 + 14 + 268 * hi; bowed = X0 + 20 - (s.y / 46) ** 2 * 22; w = s.x - bowed; v = np.abs(s.y) / 48; q = np.clip(-w / (90 + 170 * hi), 0, 1); h = 0.6 * mist(s.y / 11 + 40, q * 1.6, 64, 74) + 0.4 * mist(s.y / 3.6 + 60, q * 2.6 + 4, 128, 75); al = ss(0, 0.07, h - (0.10 + 0.62 * q + 0.42 * v ** 3 + s.end * 0.9)) * (w < 0) * ss(1.0, 0.95, v); s.over(tone(IRON, 0.02 + q * 0.95 + (0.5 - h) * 1.0), al); fissures(s, q * 1.5, v, al * ss(0.7, 0.2, q), live, 86); s.light(HOT, np.exp(-(w / 1.5) ** 2) * ss(1.0, 0.7, v) * live); s.light(AMB, 0.6 * np.exp(-np.abs(w) / 6) * ss(1.05, 0.5, v) * live); return s.done((0.05, 0.04, 0.03), 0.42)
    if mode == "ring":                                                # it lands: the ground rolls away from it in a black broken ring, split to the middle
        g = float(0.46 + 0.54 * ss(-0.6, 3.5, np.array(s.t))); A = (s.a / 360 + 0.5); R = 100 * g * (1 + 0.20 * (mist(A * 11, s.r * 0 + 1, 11, 87) - 0.5)); w = s.r - R; q = np.clip(-w / (R * 0.62), 0, 1.6); h = 0.6 * mist(A * 26, q * 1.3, 26, 76) + 0.4 * mist(A * 70, q * 2.4 + 3, 70, 77); al = ss(0, 0.07, h - (0.10 + 0.70 * q ** 0.9 + s.end * 0.85)) * (w < 0); s.over(tone(IRON, 0.02 + 0.80 * q + (0.5 - h) * 1.0), al); s.light(HOT, np.exp(-(w / 1.2) ** 2) * live * ss(0.40, 0.6, mist(A * 9, s.r * 0, 9, 78))); s.light(AMB, 0.40 * np.exp(-np.abs(w) / 6) * live * ss(0.35, 0.6, mist(A * 9, s.r * 0, 9, 78)))
        r = random.Random(71); [s.bolt(zig((0, 0), 2 * math.pi * k / 6 + 0.7 * r.random(), 100 * g * (0.70 + 0.30 * r.random()), r, 9, 0.10), 1.5, HOT, AMB, live) for k in range(6)]; rubble(along(96, -180, 180, 26, 78, 30), 10); return s.done((0.05, 0.04, 0.03), 0.40)
    # brought round short: as broad as the head of it from the first, and it stops against something
    u, w = s.arc(142, 116); hi = s.hi; k = np.clip(u / hi, 0, 1); T = lambda k: 74 * (0.34 + 0.66 * k) * ss(0, 0.14, k); s.brush(u, w, T, IRON, 79, dry=0.40, hairs=(3, 7, 24), tail=0.9, ew=1.4, ec=HOT, edge=0.85); q = -w / np.maximum(T(k), 1); on = (u > 0) * (u < hi) * (w < 0) * (q < 1); fissures(s, u * 0.9, q, on * ss(0.25, 0.6, k) * ss(1.0, 0.6, q), live, 88); front = (u - hi) * math.radians(142) * s.r; band = ss(117, 113, s.r) * ss(38, 48, s.r); s.light(HOT, np.exp(-(np.where(front > 0, front * 1.8, front) / 1.7) ** 2) * band * live * ss(0.30, 0.55, mist(s.r / 9, s.r * 0, 40, 89))); s.light(AMB, 0.5 * np.exp(-np.abs(front) / 7) * band * live)
    if i >= 2: a = math.radians(-71 + 142 * hi); c = lambda R: (math.cos(a) * R, math.sin(a) * R); r = random.Random(73); [s.bolt(zig(c(R), a + math.pi / 2 + t, L, r, 7, 0.10), 1.3, HOT, AMB, live) for R, t, L in ((104, -0.45, 40), (76, 0.05, 62), (54, 0.55, 42))]; rubble([(*c(R), math.degrees(a) + 90) for R in range(44, 116, 6)] + along(100, -10, 60, 6, 79, 50), 9)
    return s.done((0.05, 0.04, 0.03), 0.42)

# ---------------------------------------------------------------- Nightmare
NIGHT = rgb("4a1219", "241017", "140b10", "0c070b", "070508", "100b13", "221b29"); RED = (0.78, 0.13, 0.12)
def night(mode, i, n=NF):
    s = Pic(mode, i, n)
    def one(u, w, T): s.brush(u, w + 1, lambda k: T * 1.25 * moon(k, 0.60, 0.65), rgb("2c1420", "221624", "19111d", "100b13"), 51, dry=0.52, hairs=(5, 4, 13), warp=0.75, edge=0, body=0.72); s.brush(u, w, lambda k: T * moon(k, 0.64, 0.7), NIGHT, 52, dry=0.42, hairs=(4, 6, 24), warp=0.28, ew=1.5, ec=RED); k = np.clip(u / s.hi, 0, 1); q = -w / np.maximum(T * moon(k, 0.64, 0.7), 1); on = (u > 0) * (u < s.hi); s.light(RED, 0.8 * np.exp(-((q - 0.30 - 0.12 * np.sin(k * 9)) * T / 0.9) ** 2) * on * ss(0.2, 0.5, k) * ss(1, 0.8, k) * ss(0.45, 0.62, mist(u * 11, q * 0, 11, 55)) * (1 - s.end)); s.light((0.75, 0.05, 0.10), 0.42 * np.exp(-np.abs(w) / 5) * on * ss(0, 0.2, k) * (1 - s.end)); s.light((1, .85, .75), 0.8 * np.exp(-(w / 0.5) ** 2) * on * ss(0.35, 0.7, k) * ss(1, 0.9, k) * (1 - s.end) ** 2)
    CROW = np.array([.045, .035, .055]), np.array([.12, .09, .14])
    if mode == "arc": one(*s.arc(268, 112, 34), 40); flock(s, along(100, -90, 120, 9, 7, 34, 25), *CROW, 17, 8, 1.15, 1.25)
    elif mode == "ring": windings(s, 112, 0.50, 400, lambda u, w: one(u, w, 34)); flock(s, along(96, -150, 190, 11, 9, 26, 60), *CROW, 16, 9, 1.15)
    else:                                                             # a slit opened down the air: black within, red along both lips
        thrust(s, s.hi, lambda k: 42 * moon(k, 0.62, 0.8), rgb("0a050a", "10070f", "1c0c22", "2a1236"), 53, dry=0.42, hairs=(5, 5, 18), warp=0.6, edge=0, body=0.85); u = (s.x + s.W / 2 - 8) / (s.W - 16); k = np.clip(u / s.hi, 0, 1); on = (u > 0) * (u < s.hi); g = 13 * moon(k, 0.62, 0.9) * (0.75 + 0.5 * mist(k * 9, s.y * 0 + (s.y > 0) * 3, 9, 54)) * (1 + 0.25 * s.end); d = np.abs(s.y); s.over(np.array([0.02, 0.01, 0.025]), ss(0.6, -0.6, d - g) * on * (1 - ss(0.45, 0.9, s.end))); lip = (1 - s.end) * on * ss(0, 0.1, k); s.light(RED, np.exp(-((d - g) / 1.3) ** 2) * lip); s.light((0.8, 0.05, 0.1), 0.5 * np.exp(-np.abs(d - g) / 5) * lip); s.light((1, .85, .75), 0.6 * np.exp(-((d - g) / 0.5) ** 2) * lip * ss(0.4, 0.8, k)); flock(s, [(-20, 12, 140), (30, -14, -120), (70, 12, 110), (0, -10, -150), (100, 0, 80)], *CROW, 14, 10, 1.15, 0.8)
    return s.done((0.10, 0.01, 0.05), 0.5)

# ---------------------------------------------------------------- Leviathan
LEVI = rgb("e6eee2", "a9c3b3", "5f8a80", "325f5c", "1c4143", "11292e", "091619"); LIME = (0.90, 0.97, 0.90)
def levi(mode, i, n=NF):
    s = Pic(mode, i, n); T = s.t
    def cut(a, b, bow, wd, t0, sd):
        k = float(np.clip((T - t0 + 0.9) / 1.3, 0, 1)); e = float(np.interp(T - t0 * 0.6, range(10), END))
        if k > 0.05: u, w = s.line(a, b, bow); s.brush(u, w, lambda q: wd * moon(q, 0.60, 0.9), LEVI, 60 + sd, hi=k, end=e, dry=0.50, hairs=(3, 5, 16), ew=1.4, ec=LIME, tail=0.35); s.spray(u, w, 15, (0.72, 0.86, 0.78), sd, 0.24, hi=k)
    if mode in ("lance", "strip"): cut((-148, 30), (150, -7), 15, 17, 0, 1); cut((-148, -30), (150, 7), -15, 17, 0.5, 2); cut((-96, 0), (156, 0), 0.01, 11, 1.1, 3)
    elif mode == "ring":
        for q in range(8): a = -2.4 + q * 2 * math.pi / 8 * 3; b = a + math.radians(128); cut((112 * math.cos(a), 112 * math.sin(a)), (116 * math.cos(b), 116 * math.sin(b)), -16, 13, q * 0.33, q)      # (from every side, across one another)
    else: cut((-34, -92), (104, 78), 20, 20, 0.0, 1); cut((104, -80), (-26, 98), -18, 18, 0.8, 2); cut((-58, 2), (122, -14), 16, 15, 1.6, 3)
    shed(s, along(70, -100, 110, 14, 15, 60) if mode == "arc" else along(80, -180, 180, 16, 16, 40) if mode == "ring" else [(x, 0, 90 * (1 if x % 2 else -1)) for x in range(-60, 121, 23)], LEVI[1:6], 6, 17, 0.6, 0.8); return s.done((0.02, 0.07, 0.07), 0.40)

# ---------------------------------------------------------------- Balmung
DRAKE = rgb("f7e8c4", "dea763", "b0602c", "74301c", "401a16", "201012", "0d090b"); GLOW = (0.98, 0.88, 0.66)
def drake(mode, i, n=NF):
    s = Pic(mode, i, n)
    def one(u, w, T):
        fl = s.t * 0.10; s.brush(u + 0.0, w + 2, lambda k: T * 1.22 * moon(k, 0.60, 0.6), rgb("4a1712", "8a3a1c", "b3642c", "6e2a18", "2c1210"), 61, dry=0.46, hairs=(6, 3, 9), warp=0.95, edge=0, body=0.88)      # (the fire blown off the back of it)
        s.brush(u, w, lambda k: T * 0.92 * moon(k, 0.62, 0.62), rgb("d9964a", "93411f", "431712", "1e0d0e", "100809", "0c0708", "22100f"), 62, dry=0.36, hairs=(4, 7, 26), warp=0.22, ew=2.3, ec=GLOW); k = np.clip(u / s.hi, 0, 1); q = -w / np.maximum(T * moon(k, 0.62, 0.62), 1); on = (u > 0) * (u < s.hi); m = mist(u * 9 - fl, q * 7, 9, 63); s.light((1.0, 0.50, 0.12), 0.85 * np.exp(-((m - 0.5) / 0.022) ** 2) * on * ss(0.05, 0.2, q) * ss(0.85, 0.5, q) * ss(0.1, 0.4, k) * (1 - s.end)); s.light((1, 0.42, 0.08), 0.45 * np.exp(-np.abs(w) / 6) * on * ss(0, 0.2, k) * (1 - s.end))      # (cracks in it, and what burns under them)
        s.spray(u, w - 1, 20, (0.95, 0.66, 0.34), 6, 0.14); s.spray(u, -w - T * 0.8, 40, (0.85, 0.45, 0.20), 9, 0.17)
    ASH = rgb("d9964a", "6b2c1a", "2a1412", "120b0c")
    if mode == "arc": one(*s.arc(232, 118), 60); shed(s, along(108, -90, 100, 22, 12, 46), ASH, 8, 11)
    elif mode == "ring": windings(s, 118, 0.62, 380, lambda u, w: one(u, w, 48)); shed(s, along(104, -160, 190, 26, 13, 36), ASH, 8, 14)
    else: 
        u = (s.x + s.W / 2 - 8) / (s.W - 16); d = np.abs(s.y); thrust(s, s.hi, lambda k: 50 * moon(k, 0.60, 0.75), rgb("d9964a", "93411f", "5c2216", "331210", "180b0c"), 64, dry=0.52, hairs=(6, 4, 11), warp=0.8, edge=0, body=0.9); thrust(s, s.hi, lambda k: 30 * moon(k, 0.70, 0.75), rgb("f7e8c4", "c98440", "431712", "180b0c", "100809"), 65, dry=0.40, hairs=(4, 7, 22), warp=0.2, ew=2.2, ec=GLOW); s.spray(u, d - 16, 34, (0.9, 0.52, 0.24), 6, 0.18)
    return s.done((0.08, 0.02, 0.02), 0.45)

# ---------------------------------------------------------------- what flies on from them, each a thing of its own in the air (qi_rex.py pieces)
class Bit(Pic):
    def __init__(s, S, i, n): s.mode, s.W, s.H, s.t, s.end, s.hi = "bit", 32, 32, i, 0, 1; yy, xx = np.mgrid[0:S * 2, 0:S * 2].astype(float); k = 16 / S; s.x, s.y = (xx + .5) * k - 16, 16 - (yy + .5) * k; s.P = np.zeros(s.x.shape + (4,)); s.r, s.a = np.hypot(s.x, s.y), np.degrees(np.arctan2(s.y, s.x))
def bird_bit(body, tip, long=1.0):
    def f(q):
        out = []
        for i in range(q["N"]): s = Bit(q["W"] * 2, i, q["N"]); f_ = 0.5 + 0.5 * math.cos(2 * math.pi * (i + 3 * q["v"]) / q["N"]); bird(s, 0, 0.8 * (f_ - 0.5), 13.0 / max(1, long), math.radians((64, 118)[q["v"] % 2]), f_, np.array(body), np.array(tip), long); out.append(grain(s.P, (q["W"] * 2,) * 2))
        return out
    return f
def flake_bit(R, hot=None, thin=0.62):
    """A flake with two sides to it, turning over."""
    def f(q):
        out = []; r = random.Random(q["v"] * 7 + 3); C_ = [(12 * (0.65 + 0.4 * r.random()) * math.cos(a), 12 * thin * (0.6 + 0.5 * r.random()) * math.sin(a)) for a in (2 * math.pi * (k + 0.5 * r.random()) / 6 for k in range(6))]
        for i in range(q["N"]):
            s = Bit(q["W"] * 2, i, q["N"]); t = 2 * math.pi * i / q["N"]; f_ = math.cos(t); a = 0.5 + q["v"] + 0.3 * math.sin(t); X, Y = s.x * math.cos(a) + s.y * math.sin(a), (s.y * math.cos(a) - s.x * math.sin(a)) / (max(0.16, abs(f_)) * (1 if f_ >= 0 else -1)); ins = np.full(s.x.shape, 1e9)
            for (ax, ay), (bx, by) in zip(C_, C_[1:] + C_[:1]): L = math.hypot(bx - ax, by - ay); ins = np.minimum(ins, ((bx - ax) * (Y - ay) - (by - ay) * (X - ax)) / L)
            al = ss(-0.4, 0.4, ins); s.over(tone(R, 0.30 + 0.35 * (Y < X * 0.25) + 0.22 * (f_ < 0) - 0.18 * f_), al); s.light(np.array(hot if hot is not None else R[0]), al * np.exp(-((ins - 0.5) / 0.7) ** 2) * (Y > 0) * (0.9 if hot is not None else 0.6)); out.append(grain(s.P, (q["W"] * 2,) * 2))
        return out
    return f

PAINT = {"rex_tide": tide, "rex_ice": ice, "rex_star": stars, "rex_judge": judge, "rex_night": night, "rex_levi": levi, "rex_drake": drake}
def shapes(name): return {m: [PAINT[name](m, i) for i in range(NF)] for m in ("arc", "ring", "lance")}
def strip(name, n): return [PAINT[name]("strip", i, n) for i in range(n)]
def _one(n, m, i): return PAINT[n](m, i, 12 if m == "strip" else NF)

if __name__ == "__main__":
    import sys
    from multiprocessing import Pool
    from PIL import Image
    names = sys.argv[2:] or list(PAINT); F = {"arc": (0, 1, 3, 6, 8), "ring": (1, 3, 6), "lance": (1, 3, 6), "strip": (3,)}; jobs = [(n, m, i) for n in names for m in F for i in F[m]]
    with Pool() as p: R = dict(zip(jobs, p.starmap(_one, jobs, chunksize=1)))
    o = Image.new("RGBA", (208 * 8 + 224 * 2, 208 * len(names)), (78, 92, 108, 255))
    for y, n in enumerate(names):
        for x, (m, i) in enumerate([(m, i) for m in ("arc", "ring") for i in F[m]]): o.alpha_composite(Image.fromarray(R[n, m, i], "RGBA"), (x * 208, y * 208))
        for q, j in enumerate([(n, "lance", 1), (n, "lance", 3), (n, "lance", 6), (n, "strip", 3)]): o.alpha_composite(Image.fromarray(R[j], "RGBA"), (1664 + 224 * (q % 2), y * 208 + 12 + 96 * (q // 2)))
    o.save(sys.argv[1])
