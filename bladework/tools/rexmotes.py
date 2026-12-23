"""The pieces of Rex's Masterworks (렉스의 명작의 부수 효과): what each of the seven throws off, a sheet for each, laid out and moved as the Vermilion Bird's are
(tools/firemotes.py) and in the inks of the weapon itself (tools/rex3d.py).

  rt the Sea's Trident      blades and ribbons of the sea, foam, a leaping fish
  ri the Ice Spear          crystal, splinters, clusters, a snowflake, frost in banks
  rs the Staff of Judgment  stars, crescent and ring of gold, a comet, night in banks
  rj the Hammer of Judgment lightning in scraps, broken plate, a feather of gold, gilded dust
  rn Nightmare              tatters of the dark, a black feather, thorns, slashes
  rl Leviathan              the sea gone to venom, its foam, a scale of the beast, fangs, miasma
  rb Balmung                blood that burns, ruby, a scale of the dragon, ash

    python3 tools/rexmotes.py out.png      # the sheets, side by side
"""
import math, sys
import numpy as np
from PIL import Image
import firemotes as F, seamotes as M
from firemotes import C, FR, KINDS, X, Y, _noise, _stroke
h_ = M.h_
TIDE = h_("0a1c3c", "0b3a72", "146ca8", "2a9cc8", "6cccdc", "cdeee6", "f8f4e2"); ICE = h_("0c1f52", "20509e", "3f82cc", "74b4e6", "aedcf4", "e2f6fb", "fffdf2"); STAR = h_("1c0f4e", "4a2ca4", "8262e0", "c0a8f8", "f0c860", "fbe8a8", "fffbea")
GOLD = h_("2a170c", "7a4412", "c07a1c", "f0ac30", "fcd060", "ffeca8", "fffbe8"); NIGHT = h_("0e0716", "241434", "3e2458", "6a4488", "a01c30", "e03a44", "ffc8b4"); LEVI = h_("06201c", "0c4038", "147058", "3aa070", "8ccc48", "d2ee8c", "f8f8dc"); BLOOD = h_("24040a", "5a0814", "a01626", "dc3438", "f07848", "fcc860", "fff4d0")
bank = lambda *v: h_(*v)
FROST = bank("fffdf2", "e2f6fb", "c6e6f6", "a0d0ee", "7cb6e2", "5a98d0", "3a74b4"); DUSK = bank("c0a8f8", "8262e0", "6040b8", "4a2ca4", "36208a", "281668", "1c0f4e"); GILT = bank("fff4d0", "f4dca0", "dcb878", "b89058", "94703f", "6e5030", "4a3420"); SHADE = bank("6a4488", "54346e", "3e2458", "301a46", "241434", "180c24", "0e0716"); MIASMA = bank("d2ee8c", "a4cc68", "74a458", "4c8050", "2e6048", "1a463c", "0c302c"); ASH = bank("f0a070", "b8503c", "80242c", "581822", "3c1018", "2a0a10", "1a060a"); SPRAY = bank("f8f4e2", "e4f2e8", "c0e4e2", "94ceda", "68b2cc", "4694ba", "2a72a0")

def paint(on, t, R, line=0):
    """Tones to dots, a line of ink round them."""
    im = np.zeros((C, C, 4), np.uint8); im[on, :3] = R[np.clip(t, 0, 6)][on]; im[on, 3] = 255; near = np.zeros_like(on)
    for d in ((1, 0), (-1, 0), (0, 1), (0, -1)): near |= np.roll(on, d, (0, 1))
    r = near & ~on; im[r] = (*R[line], 255); im[0] = im[-1] = 0; im[:, 0] = im[:, -1] = 0; return im
def poly(P):
    """(inside, distance to the edge) of a polygon."""
    m = np.zeros((C, C), bool); d = np.full((C, C), 9.0)
    for (x0, y0), (x1, y1) in zip(P, P[1:] + P[:1]):
        m ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0) * (Y - y0) / ((y1 - y0) or 1e-9) + x0); k = np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2 + 1e-9), 0, 1); d = np.minimum(d, np.hypot(X - x0 - k * (x1 - x0), Y - y0 - k * (y1 - y0)))
    return m, d
def eaten(f, seed, k=1.0): a = f / (FR - 1); return 0.6 * _noise(seed, 7) + 0.4 * _noise(seed + 1, 15) > 0.02 + 0.72 * k * max(0, a - 0.12) ** 1.4
def prism(ax, L, w, at=(0, 0), tip=0.34):
    """A crystal: six-sided, pointed at both ends, long the way `ax` (degrees). -> its outline, and across it -1..1"""
    c, s = math.cos(math.radians(ax)), math.sin(math.radians(ax)); u = (X - at[0]) * c + (Y - at[1]) * s; v = -(X - at[0]) * s + (Y - at[1]) * c; t = np.abs(u) / L; ww = w * np.where(t < 1 - tip, 1, np.clip((1 - t) / tip, 0, 1)); on = np.abs(v) < ww; return on & (t < 1), v / np.maximum(ww, 1e-3), u / L
def crystals(f, R, parts, seed, core=6):
    """One or several crystals, faceted: a bright face, a middle one, a dark one, an edge of light between; cracks run through and it breaks up."""
    a = f / (FR - 1); T = np.zeros((C, C), int); on = np.zeros((C, C), bool); n = _noise(seed, 9)
    for ax, L, w, at in parts:
        g = 1 - 0.25 * a; m, v, u = prism(ax + 26 * a, L * g, w * g, (at[0] * (1 + 0.5 * a), at[1] * (1 + 0.5 * a))); t = np.where(v > 0.30, 5, np.where(v > -0.28, 3, 2)); t = np.where((v > 0.16) & (v < 0.36), core, t); t = np.where(u > 0.66, t + 1, np.where(u < -0.66, t - 1, t)); t = np.where((np.abs(u - 0.7 * v * 0.3 - 0.1) < 0.03) & (v < 0.16), 1, t); edge = np.roll(m, 1, 1) & ~m & on; T = np.where(edge, 0, np.where(m, t, T)); on |= m
    crack = np.abs(np.sin(X * 5 + 7 * n) + 0.6 * np.sin(Y * 6 - 5 * n)) < 0.10 + 0.35 * a; T = np.where(crack & (f > 1), 1, T); return paint(on & eaten(f, seed + 3), np.clip(T, 1, 6), R)
def flake(f, R):
    """A snowflake seen a little from the side, turning."""
    a = f / (FR - 1); sq = 0.62 + 0.38 * abs(math.cos(1.2 + a * 3)); parts = []; r = 0.86 * (1 - 0.2 * a)
    x, y = X, Y / sq; h = np.full((C, C), -1.0)
    for k in range(6):
        A = math.radians(60 * k + 14 + 50 * a); u, v = x * math.cos(A) + y * math.sin(A), np.abs(-x * math.sin(A) + y * math.cos(A)); h = np.maximum(h, np.where((u > 0) & (u < r), 0.062 - v, -1))
        for q, l in ((0.36, 0.26), (0.60, 0.22)): h = np.maximum(h, np.where((u > q * r) & (u < q * r + l), 0.046 - np.abs(v - (u - q * r) * 1.0), -1))
    h = np.maximum(h, 0.17 - np.hypot(x, y)); on = (h > 0) & eaten(f, 31); t = np.where(h > 0.03, 6, 5); t = np.where(np.hypot(x, y) > 0.6, np.minimum(t, 4), t); return paint(on, t, R, 1)
def star(f, R, n, r1, r0, spin=0, line=1):
    """A star of n points: each point two facets, light and dark; it turns, dwindles from its ends and goes out."""
    a = f / (FR - 1); A = np.arctan2(Y, X) + spin * a; r = np.hypot(X, Y); s = 2 * math.pi / n; q = np.abs((A % s) - s / 2) / (s / 2); g = 1 - 0.45 * a ** 1.5; tw = 1 - 0.35 * (((A / s).astype(int) % 2) == 1); lim = g * r1 * r0 / (r0 + (1 - q) * (r1 - r0) + 1e-6) * (tw if n > 5 else 1); on = r < lim
    side = (A % s) > s / 2; t = np.where(side, 5, 4); t = np.where(r < lim * 0.42, 6, t); t = np.where((r > 0.62 * r1) & ~side, 3, t); return paint(on & eaten(f, 41 + n, 0.7), t, R, line)
def crescent(f, R):
    a = f / (FR - 1); c = 0.36 + 0.10 * a; ring = np.hypot(X, Y); off = np.hypot(X - c * math.cos(0.5 + a), Y - c * math.sin(0.5 + a)); on = (ring < 0.80) & (off > 0.60 - 0.06 * a); t = np.where(ring > 0.70, 5, np.where(ring > 0.56, 4, 3)); t = np.where((off < 0.68) & (ring < 0.7), 2, t); sp = np.hypot(X - 0.34, Y - 0.16); on2 = (np.abs(X - 0.34) * 3.2 + np.abs(Y - 0.16) < 0.24 * (1 - a)) | (np.abs(X - 0.34) + np.abs(Y - 0.16) * 3.2 < 0.24 * (1 - a)); t = np.where(on2, 6, t); return paint((on & eaten(f, 51)) | on2, t, R)
def band(f, R):
    """A hoop of gold off the sphere, signs cut in it, tumbling."""
    a = f / (FR - 1); sq = max(0.2, abs(math.cos(0.5 + 2.6 * a))); lean = 0.5 + a; x, y = X * math.cos(lean) + Y * math.sin(lean), (-X * math.sin(lean) + Y * math.cos(lean)) / sq; r = np.hypot(x, y); on = np.abs(r - 0.66) < 0.15 / (sq ** 0.35); A = np.arctan2(y, x); t = np.where(y * sq > 0, 3, 5); t = np.where(r > 0.72, t - 1, t); t = np.where((np.abs(((A * 8 / 6.283) % 1) - 0.5) < 0.11) & (np.abs(r - 0.66) < 0.08), 1, t); return paint(on & (((A / 6.283 + 0.5) % 1) > 0.9 * max(0, a - 0.2)), t, R)
def zig(f, R, seed, fork):
    """A scrap of lightning, thick as a blade, its edge toothed: white within, gold without."""
    a = f / (FR - 1); g = np.random.default_rng(seed + f // 3); xs = np.array([-0.30, 0.20, -0.16, 0.30, -0.02]) + g.uniform(-0.06, 0.06, 5); ys = np.linspace(0.84, -0.84, 5); P = [(xs[i] + (xs[i + 1] - xs[i]) * t, ys[i] + (ys[i + 1] - ys[i]) * t) for i in range(4) for t in np.linspace(0, 1, 9)]; n = len(P); h, _ = _stroke(P, np.interp(np.linspace(0, 1, n), [0, 0.3, 1], [0.05, 0.19, 0.015]) * (1 - 0.7 * a))
    if fork: Q = [(xs[1] + 0.52 * t, ys[1] - 0.5 * t + 0.16 * math.sin(9 * t)) for t in np.linspace(0, 1, 18)]; h = np.maximum(h, _stroke(Q, np.linspace(0.12, 0.012, 18) * (1 - 0.7 * a))[0])
    return paint(h > 0, np.where(h > 0.085, 6, np.where(h > 0.045, 5, 4 if a < 0.6 else 3)), R, 1)
def plate(f, R, seed=3):
    """A piece broken off something of gold: a moulded edge, a line cut in it, a dark back."""
    a = f / (FR - 1); c = math.cos(0.3 + 3.4 * a); tw = max(0.25, abs(c)); m, d = poly([(x * tw, y) for x, y in ((-0.74, 0.30), (-0.2, 0.70), (0.52, 0.52), (0.78, -0.08), (0.30, -0.24), (0.12, -0.66), (-0.40, -0.44))]); t = np.where(X / tw - Y > 0.25, 3, 4); t = np.where((d < 0.12) & (Y > 0), 6, t); t = np.where((d < 0.10) & (Y <= 0), 2, t); t = np.where((np.abs(d - 0.21) < 0.026), 1, t); t = np.where(c < 0, np.maximum(t - 2, 1), t); return paint(m & eaten(f, 61 + seed), t, R)
def chip(f, R, seed, P):
    a = f / (FR - 1); g = 1 - 0.35 * a; w = a * 1.8; Q = [((x * math.cos(w) - y * math.sin(w)) * g, (x * math.sin(w) + y * math.cos(w)) * g) for x, y in P]; m, d = poly(Q); an = np.arctan2(Y - 0.04, X + 0.02); t = np.where((an > 0.4) & (an < 2.6), 5, np.where(np.abs(an) > 2.4, 3, 2)); t = np.where((d < 0.07) & (Y > 0), 6, t); return paint(m & eaten(f, 71 + seed), t, R)
def fang(f, R):
    a = f / (FR - 1); w = 2.2 * a; x, y = X * math.cos(w) + Y * math.sin(w), -X * math.sin(w) + Y * math.cos(w); u = (y + 0.8) / 1.6; cx = 0.42 * u * u - 0.14; ww = 0.30 * np.clip(1 - u, 0, 1) ** 0.7 + 0.01; on = (u > 0) & (u < 1) & (np.abs(x - cx) < ww); v = (x - cx) / ww; t = np.where(v < -0.3, 6, np.where(v < 0.35, 5, 4)); t = np.where(u < 0.16, 2, t); t = np.where(np.abs(u - 0.18) < 0.03, 1, t); return paint(on & eaten(f, 81), t, R)
def quill(f, R):
    """A feather of the dark: long barbs, notched, the shaft alight."""
    a = f / (FR - 1); cx = 0.26 * (1 - Y ** 2) - 0.13 + 0.05 * math.sin(4 * a); t_ = (Y + 0.92) / 1.84; x = X - cx; w = 0.36 * np.interp(t_, [0, 0.14, 0.24, 0.55, 0.84, 1], [0.05, 0.05, 0.6, 1.0, 0.66, 0.0]); b = (t_ * 9 - np.abs(x) * 6) % 1; w = w * np.where((b < 0.25) & (np.abs(x) > 0.5 * w), 0.55, 1); on = (np.abs(x) < w) & (t_ > 0) & (t_ < 1) & (t_ > 1.05 * a ** 2 - 0.1); t = np.where(x < 0, 2, 1); t = np.where(b < 0.2, t - 1, t); t = np.where(np.abs(x) < 0.045, 5, t); t = np.where((np.abs(x) > 0.8 * w) & (t_ > 0.3), 3, t); return paint(on, t, R)
def fish(f, R):
    """A fish of the deep that leaps, bends and is gone to spray."""
    a = f / (FR - 1); bend = 0.35 * math.sin(6.5 * a + 0.6); u = (0.86 - X) / 1.36; cy = bend * (X - 0.1) ** 2 * 1.2 - bend * 0.3; w = 0.30 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.72) ** 0.9; on = (np.abs(Y - cy) < w) & (u > 0) & (u < 1); tail = (X < -0.40) & (X > -0.88) & (np.abs(np.abs(Y - cy) - 0.62 * (-0.38 - X)) < 0.05 + 0.24 * (-0.36 - X)) ; fin = (np.abs(X + 0.02 - 0.5 * (Y - cy - w * 0.9)) < 0.15) & (Y - cy > 0) & (Y - cy < 0.46) & (X < 0.2)
    v = (Y - cy) / np.maximum(w, 1e-3); t = np.where(v > 0.35, 1, np.where(v > -0.05, 3, np.where(v > -0.4, 5, 6))); t = np.where((np.abs(((X * 6) % 1) - 0.5 - 0.2 * v) < 0.10) & (v > -0.05) & (X < 0.42), 2, t); t = np.where(tail | fin, 2, t); t = np.where((tail | fin) & (((X + Y) * 9) % 1 < 0.3), 4, t); t = np.where(np.hypot(X - 0.60, Y - cy - 0.06) < 0.055, 0, t); t = np.where(np.abs(X - 0.42 + 0.9 * (Y - cy) ** 2) < 0.025, 0, t); return paint((on | tail | fin) & eaten(f, 91, 1.1), t, R)
def slash(f, R):
    """A blow face on: three cuts thrown across each other, opening, then gone to threads."""
    a = f / (FR - 1); im = np.full((C, C), -9.0); o = 1 - (1 - a) ** 3
    for k, (ang, off) in enumerate(((0.5, 0.0), (0.72, 0.26), (0.30, -0.27), (2.3, 0.05))):
        u, v = X * math.cos(ang) + Y * math.sin(ang), -X * math.sin(ang) + Y * math.cos(ang) - off - 0.18 * (X * math.cos(ang) + Y * math.sin(ang)) ** 2; L = (0.92, 0.7, 0.7, 0.55)[k]; im = np.maximum(im, np.where(np.abs(u) < L, (0.13, 0.09, 0.09, 0.07)[k] * (1 - (u / L) ** 2) * (1 - 0.9 * a) * min(1, 0.6 + 3 * o) - np.abs(v), -1))
    return paint(im > 0, np.where(im > 0.05, 6, np.where(im > 0.022, 5, 4)), R)
def shatter(f, R):
    """Crystal bursting, face on: spokes of it thrown out round a white heart."""
    a = f / (FR - 1); o = 1 - (1 - a) ** 2.2; T = np.zeros((C, C), int); on = np.zeros((C, C), bool)
    for k in range(11):
        A = 360 / 11 * k + 9 * math.sin(k * 3); L = (0.42, 0.28, 0.36)[k % 3] * (1 - 0.4 * a); r = 0.28 + 0.36 * o; m, v, u = prism(A, L, 0.10 * (1 - 0.5 * a), (r * math.cos(math.radians(A)), r * math.sin(math.radians(A))), 0.7); T = np.where(m, np.where(v > 0.1, 6, np.where(v > -0.4, 4, 3)), T); on |= m
    if a < 0.5: m = np.hypot(X, Y) < 0.34 * (1 - a * 1.7); T = np.where(m, 6, T); on |= m
    return paint(on & eaten(f, 99, 0.8), T, R, 1)

def _sea(P, fn, *a):
    keep = M.SEA; M.SEA = P
    try: return fn(*a)
    finally: M.SEA = keep
CHIP = [(-0.5, 0.16), (-0.06, 0.5), (0.46, 0.2), (0.3, -0.36), (-0.3, -0.34)]
def sea(k, f, P, own, mist):
    if k < 2: return F.ink(_sea(P, M.sweep, f, k), P[0], 62)
    if k in (2, 6): return _sea(P, M.foam, max(f, 1) if k == 6 else f, {2: 0, 6: 2}[k])
    if k == 7: return F.draw(7, f, mist)
    return own(k, f)
SETS = {
  "rt": lambda k, f: sea(k, f, TIDE, lambda k, f: fish(f, TIDE) if k == 3 else _sea(TIDE, M.foam, f, 1) if k == 4 else F.ink(F.draw(5, f, TIDE), TIDE[0], 70), SPRAY),
  "ri": lambda k, f: [lambda: crystals(f, ICE, [(62, 0.86, 0.30, (0, 0))], 1), lambda: crystals(f, ICE, [(28, 0.94, 0.15, (0, 0)), (75, 0.40, 0.11, (0.1, -0.2))], 5), lambda: crystals(f, ICE, [(120, 0.62, 0.17, (-0.28, 0.0)), (55, 0.60, 0.16, (0.30, -0.02)), (88, 0.84, 0.21, (0.02, 0.02))], 9), lambda: flake(f, ICE), lambda: chip(f, ICE, 1, CHIP), lambda: crystals(f, ICE, [(0, 0.92, 0.13, (0, 0))], 13), lambda: shatter(f, ICE), lambda: F.draw(7, f, FROST)][k](),
  "rs": lambda k, f: [lambda: star(f, STAR, 4, 0.94, 0.17, 0.6), lambda: star(f, STAR, 8, 0.88, 0.24, -0.8), lambda: crescent(f, STAR), lambda: band(f, STAR), lambda: star(f, STAR, 4, 0.60, 0.20, 2.0), lambda: F.ink(F.draw(5, f, STAR), STAR[0], 80), lambda: star(min(7, f), STAR, 12, 0.62 + 0.34 * min(1, f / 3), 0.20, 0.3), lambda: F.draw(7, f, DUSK)][k](),
  "rj": lambda k, f: [lambda: zig(f, GOLD, 5, False), lambda: zig(f, GOLD, 9, True), lambda: plate(f, GOLD), lambda: F.ink(F.draw(3, f, GOLD), GOLD[0], 70), lambda: chip(f, GOLD, 3, CHIP), lambda: F.ink(F.draw(5, f, GOLD), GOLD[0], 70), lambda: star(f, GOLD, 10, 0.60 + 0.36 * min(1, f / 3), 0.24, 0.2), lambda: F.draw(7, f, GILT)][k](),
  "rn": lambda k, f: [lambda: F.draw(0, f, NIGHT), lambda: F.draw(1, f, NIGHT), lambda: fang(f, NIGHT[[0, 1, 2, 3, 3, 2, 5]]), lambda: quill(f, NIGHT), lambda: chip(f, NIGHT[[0, 1, 1, 2, 3, 3, 5]], 5, CHIP), lambda: F.draw(5, f, NIGHT), lambda: slash(f, NIGHT), lambda: F.draw(7, f, SHADE)][k](),
  "rl": lambda k, f: sea(k, f, LEVI, lambda k, f: _sea(LEVI, M.scale, f) if k == 3 else fang(f, LEVI) if k == 4 else F.ink(F.draw(5, f, LEVI), LEVI[0], 70), MIASMA),
  "rb": lambda k, f: [lambda: F.ink(F.draw(0, f, BLOOD), BLOOD[0], 70), lambda: F.ink(F.draw(1, f, BLOOD), BLOOD[0], 70), lambda: crystals(f, BLOOD, [(118, 0.60, 0.16, (-0.24, 0.0)), (64, 0.86, 0.22, (0.08, 0.02))], 21), lambda: _sea(BLOOD, M.scale, f), lambda: chip(f, BLOOD, 7, CHIP), lambda: F.ink(F.draw(5, f, BLOOD), BLOOD[0], 70), lambda: slash(f, BLOOD), lambda: F.draw(7, f, ASH)][k](),
}
BLACK = h_("08050f", "1a1230", "2e2152", "522684", "844eba", "d2b2ec", "f4eafb"); GLOOM = bank("6e52a0", "4d387e", "38285e", "281c46", "1a1230", "110b20", "08050f")
def lamella(f):
    """One of its scales: the sea's, with no gold on it."""
    a = _sea(BLACK, M.scale, f).copy(); c = a[..., :3].astype(int); g = (c[..., 0] > c[..., 2] + 20) & (a[..., 3] > 0); l = c.sum(-1); a[g, :3] = BLACK[np.digitize(l[g], (330, 480)) + 3]; return a
SETS["jb"] = lambda k, f: [lambda: F.draw(0, f, BLACK), lambda: F.draw(1, f, BLACK), lambda: crystals(f, BLACK, [(118, 0.60, 0.16, (-0.24, 0.0)), (64, 0.86, 0.22, (0.08, 0.02))], 21), lambda: lamella(f), lambda: chip(f, BLACK[[0, 1, 1, 2, 3, 4, 5]], 7, CHIP), lambda: F.draw(5, f, BLACK), lambda: slash(f, BLACK), lambda: F.draw(7, f, GLOOM)][k]()      # (the Black Dragon's: heukryong.js)
def sheet(n):
    o = np.zeros((C * KINDS, C * FR, 4), np.uint8)
    for k in range(KINDS):
        for f in range(FR): o[k * C:(k + 1) * C, f * C:(f + 1) * C] = SETS[n](k, f)
    return Image.fromarray(o, "RGBA")
def write(rp):
    for n in SETS: F.write(rp, n, f"bw_rexmotes_{n}", sheet(n))
if __name__ == "__main__":
    o = Image.new("RGB", (C * 4 * len(SETS), C * KINDS), (70, 84, 96))
    for i, n in enumerate(SETS):
        s = sheet(n)
        for j, f in enumerate((0, 2, 4, 6)): c = s.crop((f * C, 0, f * C + C, C * KINDS)); o.paste(c, (C * (4 * i + j), 0), c)
    o.resize((o.width * 2, o.height * 2), 0).save(sys.argv[1])
