"""The White Tiger's pieces (백호의 부수 효과): what its axe and claws throw up. Laid out as the Vermilion Bird's sheet is (tools/firemotes.py) and moved
in the same ways, as the set "jt": broken rock, a sliver of slab, a long splinter, a tuft of its fur with a stripe across it, a pebble, a dart
of gold, the star of a blow, and dust rolled in banks.

    python3 tools/tigermotes.py out.png      # the sheet
"""
import math, sys
import numpy as np
from PIL import Image
import firemotes as F
from firemotes import C, FR, KINDS, X, Y, _noise, _stroke, _join

WHITE = np.array([(14, 14, 20), (34, 37, 50), (82, 90, 110), (127, 138, 155), (204, 204, 196), (247, 242, 226), (255, 250, 236)], np.uint8)
GOLD = np.array([(40, 24, 14), (120, 74, 26), (176, 122, 44), (216, 166, 72), (240, 208, 136), (247, 236, 200), (255, 250, 236)], np.uint8)
DUST = np.array([(247, 242, 226), (222, 219, 208), (190, 192, 192), (152, 160, 172), (112, 121, 140), (82, 90, 110), (62, 69, 88)], np.uint8)      # (dust is lit from above: the smoke's tones turned over)
ROCK = np.array([(14, 14, 20), (34, 37, 50), (62, 69, 88), (102, 112, 132), (154, 160, 168), (222, 219, 208), (216, 166, 72)], np.uint8)

def stone(f, poly, ridge, seed):
    """A broken rock: three faces, each its own tone, cracks of gold in it; it turns over and crumbles from its edges."""
    a = f / (FR - 1); g = 1 - 0.3 * a; m = np.zeros((C, C), bool); d = np.full((C, C), 9.0)
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        x0, y0, x1, y1 = x0 * g, y0 * g, x1 * g, y1 * g; m ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / ((y1 - y0) or 1e-9) + x0); k = np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1); d = np.minimum(d, np.hypot(X - x0 - k * (x1 - x0), Y - y0 - k * (y1 - y0)))
    n, n2 = _noise(seed, 6), _noise(seed + 1, 13); (cx, cy) = ridge; an = np.arctan2(Y - cy * g, X - cx * g); t = np.where((an > 0.35) & (an < 2.5), 4, np.where((an >= 2.5) | (an < -2.0), 3, 2)); t = t + (n2 > 0.72).astype(int) - (n2 < 0.2).astype(int); t = np.where((d < 0.06) & (Y > cy), 5, t); t = np.where((d < 0.05) & (Y < cy), 1, t)
    vein = np.abs(np.sin(X * 4.2 + Y * 2.6 + n * 4)) < 0.07; t = np.where(vein & (d > 0.07), 6 if f < 5 else 1, t); on = m & ~((n * 0.6 + n2 * 0.4 < 0.56 * a ** 1.5) & (d < 0.1 + 0.6 * a)); near = np.zeros_like(on)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, (dy, dx), (0, 1))
    im = np.zeros((C, C, 4), np.uint8); im[on, :3] = ROCK[np.clip(t, 1, 6)][on]; im[on, 3] = 255; rim = near & ~on; im[rim] = (*ROCK[0], 255); im[0] = im[-1] = 0; im[:, 0] = im[:, -1] = 0; return im

def tuft(f):
    """A tuft of white fur, a black stripe across it; it comes apart hair by hair."""
    a = f / (FR - 1); s = np.linspace(0, 1, 30); parts = []; im = np.zeros((C, C, 4), np.uint8); own = np.zeros((C, C)) - 1; best = np.full((C, C), -9.0)
    for k in range(7):
        z = (k - 3) / 3; fan = 0.2 + 0.35 * a; P = [(0.1 * z - 0.05 + z * fan * t + 0.28 * t * t - 0.1, -0.72 + (1.42 - 0.24 * abs(z)) * t) for t in s]; w = (0.105 * np.sin(np.pi * np.clip(s * 0.78 + 0.2, 0, 1)) + 0.012) * (1 - 0.75 * a ** 1.3); h, _ = _stroke(P, w); own = np.where(h > best, k, own); best = np.maximum(best, h)
    v = 0.5 + 0.35 * Y + np.where(own % 2 == 0, 0.12, -0.1); t = np.digitize(v, (0.22, 0.42, 0.62)) + 2; t = np.where(np.abs(Y - 0.12 - 0.35 * X + 0.06 * np.sin(X * 14)) < 0.12, 0, t); t = np.where(np.abs(Y - 0.52 - 0.35 * X) < 0.055, 0, t); on = (best > 0) & (_noise(77, 12) > 0.5 * a ** 2); near = np.zeros_like(on)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, (dy, dx), (0, 1))
    im[on, :3] = WHITE[t][on]; im[on, 3] = 255; rim = near & ~on; im[rim] = (*WHITE[1], 255); im[0] = im[-1] = 0; im[:, 0] = im[:, -1] = 0; return im

def draw(kind, f):
    if kind == 0: return stone(f, [(-0.62, 0.28), (-0.2, 0.66), (0.36, 0.56), (0.7, 0.06), (0.4, -0.52), (-0.24, -0.6), (-0.7, -0.2)], (0.06, 0.08), 3)
    if kind == 1: return stone(f, [(-0.86, 0.02), (-0.3, 0.3), (0.5, 0.36), (0.88, 0.1), (0.3, -0.2), (-0.5, -0.28)], (0.1, 0.1), 11)
    if kind == 4: return stone(f, [(-0.42, 0.2), (0.0, 0.42), (0.44, 0.1), (0.2, -0.36), (-0.34, -0.26)], (0.0, 0.05), 19)
    if kind == 2: return stone(f, [(-0.92, -0.30), (-0.55, -0.12), (0.20, 0.20), (0.92, 0.42), (0.35, 0.02), (-0.35, -0.30)], (0.0, 0.0), 23)
    if kind == 3: return tuft(f)
    return F.draw(kind, f, {5: GOLD, 6: np.concatenate([GOLD[:4], WHITE[4:]]), 7: DUST}[kind])

def sheet():
    o = np.zeros((C * KINDS, C * FR, 4), np.uint8)
    for k in range(KINDS):
        for f in range(FR): o[k * C:(k + 1) * C, f * C:(f + 1) * C] = (lambda q: q)(F.ink(draw(k, f), WHITE[0], 74))
    return Image.fromarray(o, "RGBA")

def write(rp): F.write(rp, "jt", "bw_tigermotes", sheet())

if __name__ == "__main__":
    s = sheet(); o = Image.new("RGB", s.size, (60, 74, 66)); o.paste(s, (0, 0), s); o.resize((s.width * 4, s.height * 4), 0).save(sys.argv[1])
