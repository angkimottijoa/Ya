"""The Azure Dragon's pieces (청룡의 부수 효과): torn off the wave by its passing, as the set "jw", laid out and moved as the Vermilion Bird's are (tools/firemotes.py):
a crescent of the sea, a ribbon of it bent two ways, the scroll of a breaking wave, a scale of the dragon edged with gold, a shred of cloud, a dart of lightning, the burst of a blow, and spray in banks.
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
    """A scale: shield-shaped, blue going deep to its root, ribbed, the rim gold; it turns edge-on and back."""
    a = f / (FR - 1); tw = max(0.16, abs(math.cos(a * math.pi * 1.5))); x = X / tw; w = 0.6 * np.sqrt(np.clip(1 - ((Y + 0.1) / 0.78) ** 2, 0, 1)) * np.where(Y > 0, 1 - 0.55 * np.clip(Y / 0.7, 0, 1) ** 1.6, 1); on = (np.abs(x) < w) & (np.abs(Y + 0.1) < 0.78) & (_noise(5, 9) > 0.55 * a ** 3); e = w - np.abs(x)
    v = 2 + (Y < 0.2) + (Y < -0.3) + (np.abs(np.sin(x * 9)) < 0.22) - (Y > 0.45); im = np.zeros((C, C, 4), np.uint8); im[on, :3] = SEA[np.clip(v, 1, 5).astype(int)][on]; g = on & (e < 0.12 / tw ** 0.3); im[g, :3] = np.where((Y > 0.1)[..., None], (170, 112, 34), (246, 202, 96)).astype(np.uint8)[g]; im[on, 3] = 255
    near = np.zeros_like(on)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, (dy, dx), (0, 1))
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
    if kind == 4: return F.draw(2, f, MIST[::-1])[:, ::-1]
    if kind == 5: return bolt(f)
    return F.draw(kind, f, {2: SEA, 6: SEA, 7: MIST}[kind])
def sheet():
    o = np.zeros((C * KINDS, C * FR, 4), np.uint8)
    for k in range(KINDS):
        for f in range(FR): o[k * C:(k + 1) * C, f * C:(f + 1) * C] = (F.whole if k in (2, 4) and f < 5 else lambda q: q)(F.ink(draw(k, f), SEA[0], 62))
    return Image.fromarray(o, "RGBA")
def write(rp): F.write(rp, "jw", "bw_seamotes", sheet())
if __name__ == "__main__":
    s = sheet(); o = Image.new("RGB", s.size, (60, 74, 66)); o.paste(s, (0, 0), s); o.resize((s.width * 4, s.height * 4), 0).save(sys.argv[1])
