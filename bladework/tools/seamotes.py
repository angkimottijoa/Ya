"""The Azure Dragon's pieces (청룡의 부수 효과): torn off the wave by its passing, as the set "jw", laid out and moved as the Vermilion Bird's are (tools/firemotes.py):
a crescent of the sea, a ribbon of it bent two ways, a piece of a crest breaking up, a scale of the dragon edged with gold, a clot of foam, a dart of lightning, the burst of a blow, and spray in banks.
(No round drops of water among them.)

    python3 tools/seamotes.py out.png
"""
import math, sys
import numpy as np
from PIL import Image
import firemotes as F
from firemotes import C, FR, KINDS, X, Y, _noise, _stroke, _join

h_ = lambda *v: np.array([[int(x[i:i + 2], 16) for i in (0, 2, 4)] for x in v], np.uint8)
# (the inks of the painted waves, tools/azureart.py: indigo, slate blue, and cream for foam - no bright cyan, no pure white)
SEA = h_("0d142c", "16346a", "205292", "3e7cb4", "84acc2", "d4dfd8", "f6f0de"); FOAM = SEA; BOLT = h_("0d142c", "205292", "5d97c1", "bed8da", "f0dca0", "f6f0de", "fffaec"); MIST = h_("f6f0de", "e6e8dc", "c6d8d8", "9dbfca", "7cacc2", "5d97c1", "2f67a3")

def scale(f):
    """A scale of the dragon as the old prints cut them: a round shield hung from its root, arch within arch as the waves of a cloth pattern are - indigo at the root,
    paling to cream at the lip - with a line of ink between each and the next, a ridge down the middle, a thin rim of gold. It turns as it falls, showing a dark back;
    it goes from the root out."""
    a = f / (FR - 1); c = math.cos(0.2 + a * math.pi * 1.55); tw = max(0.2, abs(c)); x = X / tw - 0.10 * Y * math.sin(a * 5); top = 0.86
    def within(k):
        t = (top - Y) / (1.70 * k); w = np.where(t < 0.5, 0.34 + 0.66 * np.sin(np.pi / 2 * np.clip(t / 0.5, 0, 1)) ** 0.8, np.sqrt(np.clip(1 - ((t - 0.5) / 0.5) ** 2, 0, 1))); return (t > 0) & (t < 1) & (np.abs(x) < 0.74 * k ** 0.9 * w)
    K = (1.0, 0.905, 0.76, 0.60, 0.44, 0.27); on = within(1.0); band = sum(within(k).astype(int) for k in K)                    # (1: the rim .. 6: the root)
    on &= (top - Y) / 1.7 + 0.34 * (_noise(5, 9) - 0.5) > 1.08 * a ** 1.8 - 0.2
    tone = np.array([0, 6, 5, 4, 3, 2, 1]) if c > 0 else np.array([0, 3, 2, 2, 1, 1, 1]); im = np.zeros((C, C, 4), np.uint8); col = SEA[tone[band]].copy()
    line = np.zeros_like(on)
    for dy, dx in ((1, 0), (0, 1), (0, -1)): line |= np.roll(band, (dy, dx), (0, 1)) > band
    line &= (band > 1) & (band < 6); col[line] = SEA[0] if c > 0 else SEA[1]
    if c > 0:
        ridge = (np.abs(x + 0.02) < 1.05 / C / tw) & (band > 2); col[ridge] = SEA[6]; hatch = (((np.arange(C)[None, :] + np.arange(C)[:, None]) % 4) == 0) & (x > 0.12) & (band >= 3) & (band <= 5) & ~line; col[hatch] = SEA[np.maximum(tone[band] - 1, 1)][hatch]      # (shaded down its far side, line by line)
        lit = (x < -0.16) & (x > -0.42) & (band == 2) & ~line; col[lit] = SEA[6]
    rim = (band == 1); col[rim] = np.where((x < 0.05)[..., None], (232, 190, 104), (164, 112, 44)).astype(np.uint8)[rim]
    im[on, :3] = col[on]; im[on, 3] = 255; near = np.zeros_like(on)
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, d, (0, 1))
    r = near & ~on; im[r] = (*SEA[0], 255); im[0] = im[-1] = 0; im[:, 0] = im[:, -1] = 0; return im

def sweep(f, twist):
    """A blade of the sea, thin at both its ends: a crescent, or (twist) a ribbon of it bent two ways. Bands of indigo and slate run its whole length, its outer lip
    is foam, and two lines of ink follow the bend; it frays from the tail. (No fingers on it: a wave with fingers looks like a foot.)"""
    a = f / (FR - 1); n = 90; u = np.linspace(0, 1, n)
    if twist: P = np.stack([-0.84 + 1.68 * u, 0.40 * np.sin(6.0 * u - 0.5) * (1 - 0.25 * u) + 0.16 * (u - 0.5)], 1); W = 0.27 * np.sin(np.pi * u) ** 0.8
    else: th = np.radians(200 - 190 * u); P = np.stack([0.80 * np.cos(th) + 0.02, 0.92 * np.sin(th) - 0.42], 1); W = 0.34 * np.sin(np.pi * u ** 0.85) ** 0.9
    W = W * (1 - 0.45 * a) + 0.004; d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; N = np.stack([-d[:, 1], d[:, 0]], 1) * (1 if twist else -1) * (1 if twist else -1)
    q = np.stack([X, Y], -1)[:, :, None] - P[None, None]; k = np.argmin((q ** 2).sum(-1), -1); q = np.take_along_axis(q, k[..., None, None], 2)[:, :, 0]; v = (q * N[k]).sum(-1) / W[k]; al = np.abs((q * d[k]).sum(-1)); r = u[k]      # (v: -1 at its inner edge .. 1 at the lip)
    lip = 0.45 + 0.16 * np.sin(r * 26) * np.sin(np.pi * r); on = (np.abs(v) < 1) & (al < 0.06) & (r > 0.62 * a ** 1.3 + 0.35 * a * (_noise(14 + twist, 9) - 0.5))
    t = np.digitize(v + 0.12 * np.sin(r * 9), (-0.55, -0.1, 0.22)) + 1; t = np.where(np.abs(v + 0.32 - 0.2 * r) < 0.09, 0, t); t = np.where(v > lip, 6, t); t = np.where((v > lip - 0.16) & (v <= lip), 5, t); im = np.zeros((C, C, 4), np.uint8); im[on, :3] = SEA[t][on]; im[on, 3] = 255; near = np.zeros_like(on)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, (dy, dx), (0, 1))
    r_ = near & ~on; im[r_] = (*SEA[0], 255); im[0] = im[-1] = 0; im[:, 0] = im[:, -1] = 0; return im

def foam(f, how):
    """Foam as the old prints have it, breaking: scalloped lumps lying one over another, cream above and slate beneath, run together into one ragged mass; it is
    eaten into lace and blown to rags. how 0: a piece of a crest, bowed; 1: a clot of it; 2: the whole splash of a blow, seen face on."""
    a = f / (FR - 1); g = np.random.default_rng(40 + how); L = []
    if how == 0:
        L = [(-0.62, -0.30, 0.13), (-0.46, -0.10, 0.20), (-0.20, 0.10, 0.27), (0.16, 0.30, 0.30), (0.46, 0.22, 0.22), (0.66, 0.02, 0.15), (0.74, -0.18, 0.09), (-0.26, -0.18, 0.15), (0.06, 0.0, 0.18), (0.36, -0.04, 0.13), (-0.02, 0.48, 0.13), (-0.42, 0.14, 0.11), (0.72, 0.28, 0.08)]      # (a crest going over to the right, heavy at its head)
    elif how == 1:
        for i in range(12): t = i * 2.4; q = 0.135 * math.sqrt(i) * 1.15; L.append((q * math.cos(t) * 1.2, q * math.sin(t) * 0.8, 0.27 - 0.011 * i + g.uniform(-0.03, 0.03)))
    else:
        for i in range(12): t = i * 6.283 / 12 + g.uniform(-0.25, 0.25); q = (0.16 + 0.62 * (1 - (1 - a) ** 2)) * g.uniform(0.5, 1.15); L.append((q * math.cos(t), q * math.sin(t), g.uniform(0.11, 0.27)))
        if a < 0.4: L.append((0, 0, 0.42 * (1 - a)))
    a = max(a, 0.09); go = 1 + (0.3 if how < 2 else 0.05) * a; H = np.full((C, C), -9.0); own = np.zeros((C, C), int); h = np.zeros((C, C)); px = 2 / C                    # (one mass of it: lumps run together, inked only round the whole)
    for n, (x, y, R) in enumerate(L):
        d = np.hypot(X - x * go, Y - y * go + 0.14 * a * a) / (R * (0.86 + 0.3 * math.sin(math.pi * min(1, a + 0.25)))); v = (1 - d) * R; m = v > H; H = np.where(m, v, H); own = np.where(m, n, own); h = np.where(m, (Y - y * go) / R - 0.3 * (X - x * go) / R, h)
    n1, n2 = _noise(50 + how, 8), _noise(60 + how, 17); lace = 0.6 * np.roll(n1, -f, 0) + 0.4 * n2                                                     # (it is eaten into lace, and hangs in rags - it does not part into drops)
    on = (H > 0.012) & (lace > 0.1 + 0.62 * a ** 1.25); t = np.where(h > -0.05, 6, np.where(h > -0.42, 5, np.where(h > -0.75, 4, 3))); seam = (np.roll(own, 1, 0) != own) | (np.roll(own, 1, 1) != own); t = np.where(seam & (H > 1.2 * px), np.minimum(t, 4), t); t = np.where((n2 < 0.3) & (H > 1.5 * px), 3, t); t = np.where((lace < 0.17 + 0.62 * a ** 1.25) & (f > 1), 4, t)
    left = np.zeros_like(on)
    for dx in (-1, 0, 1): left = left + sum(np.roll(on, (dy, dx), (0, 1)).astype(int) for dy in (-1, 0, 1))
    on &= left > 3; near = np.zeros_like(on)
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, d, (0, 1))
    im = np.zeros((C, C, 4), np.uint8); im[on, :3] = SEA[t][on]; im[on, 3] = 255; r = near & ~on; im[r] = (*SEA[1], 255); im[0] = im[-1] = 0; im[:, 0] = im[:, -1] = 0; return im

def bolt(f):
    """A dart of lightning, forked."""
    a = f / (FR - 1); rnd = np.random.default_rng(3 + f // 2); xs = np.linspace(0.85, -0.85, 8); ys = np.r_[0, rnd.uniform(-0.26, 0.26, 6), 0]; P = []
    for i in range(7): P += [(xs[i] + (xs[i + 1] - xs[i]) * t, ys[i] + (ys[i + 1] - ys[i]) * t) for t in np.linspace(0, 1, 9)]
    n = len(P); h, q = _join([_stroke(P, np.linspace(0.11, 0.03, n) * (1 - 0.6 * a), (1.4, 0.9)), _stroke([(xs[3] - 0.36 * t, ys[3] + 0.5 * t * (1 if f % 2 else -1)) for t in np.linspace(0, 1, 16)], np.linspace(0.07, 0.01, 16) * (1 - 0.5 * a), (1.1, 0.7))]); on = h > 0; im = np.zeros((C, C, 4), np.uint8); im[on, :3] = BOLT[np.clip(np.digitize(q, (0.1, 0.2, 0.3, 0.45, 0.6)) + 1, 2, 6)][on]; im[on, 3] = 255; near = np.zeros_like(on)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, (dy, dx), (0, 1))
    r = near & ~on; im[r] = (*BOLT[1], 255); im[0] = im[-1] = 0; im[:, 0] = im[:, -1] = 0; return im

def draw(kind, f):
    if kind < 2: return sweep(f, kind)
    if kind == 3: return scale(f)
    if kind in (2, 4, 6): return foam(f, {2: 0, 4: 1, 6: 2}[kind])
    if kind == 5: return bolt(f)
    return F.draw(kind, f, MIST)
def sheet():
    o = np.zeros((C * KINDS, C * FR, 4), np.uint8)
    for k in range(KINDS):
        for f in range(FR): o[k * C:(k + 1) * C, f * C:(f + 1) * C] = draw(k, f) if k in (2, 3, 4, 6) else F.ink(draw(k, f), SEA[0], 62)
    return Image.fromarray(o, "RGBA")
def write(rp): F.write(rp, "jw", "bw_seamotes", sheet())
if __name__ == "__main__":
    s = sheet(); o = Image.new("RGB", s.size, (60, 74, 66)); o.paste(s, (0, 0), s); o.resize((s.width * 4, s.height * 4), 0).save(sys.argv[1])
