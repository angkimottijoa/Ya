"""The great pictures of a weapon skill: what the sword is about, called up whole - the galaxy turning underfoot with its
planets and constellations in the air, the moon rising, the lotus opening, the clock - and the
shockwaves of the divine beasts: the Azure Dragon's ring of curling breakers, the Vermilion Bird's wheel of burning
feathers, the White Tiger's gouged ground. BP/scripts/spectacle.js says where and when.

Each: painter(v, t, X, Y) -> rgba (float, 0..255 / 0..1), X right, Y up, both -1..1; t 0..1 its life.
  kind "flat": lies in a plane (its normal given), and can be spun; "sky": always faces the viewer; "up": stands upright
"""
import math, os, sys
from multiprocessing import get_context
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qiart import fbm, noise

ALL = {}
def spec(kind, W, H, N, V=1, material="blend"):
    def reg(f): ALL[f.__name__] = dict(kind=kind, W=W, H=H, N=N, V=V, material=material, f=f); return f
    return reg


def ramp(t, *cols):
    t = np.clip(t, 0, 0.9999) * (len(cols) - 1); i = t.astype(int); f = (t - i)[..., None]; c = np.asarray(cols, float)
    return c[i] * (1 - f) + c[np.minimum(i + 1, len(cols) - 1)] * f


class Pic:
    def __init__(s, X): s.rgb = np.zeros(X.shape + (3,)); s.a = np.zeros(X.shape)
    def over(s, al, col):
        al = np.clip(al, 0, 1); na = al + s.a * (1 - al); w = np.where(na > 1e-6, al / np.maximum(na, 1e-6), 0)[..., None]
        s.rgb = s.rgb * (1 - w) + np.broadcast_to(np.asarray(col, float), s.rgb.shape) * w; s.a = na
        return s
    def fade(s, k): s.a = s.a * np.clip(k, 0, 1); return s


sm = lambda e0, e1, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - e0) / (e1 - e0), 0, 1))
life = lambda t, a=0.12, b=0.7: sm(0, a, t + 0.03) * (1 - sm(b, 1.0, t))
rnd = lambda i, s=0: (math.sin(i * 127.1 + s * 311.7) * 43758.5453) % 1
polar = lambda X, Y: (np.hypot(X, Y), np.arctan2(Y, X))


def star4(X, Y, x, y, r, k=1.0):
    """A bright star: a small core and four thin rays."""
    dx, dy = np.abs(X - x) / r, np.abs(Y - y) / r; d = np.hypot(dx, dy)
    return np.clip(np.exp(-(d / 0.22) ** 2) * 1.6 + np.clip(1 - d, 0, 1) * (np.exp(-(dx / 0.05) ** 2) + np.exp(-(dy / 0.05) ** 2)), 0, 1) * k


# ---------------------------------------------------------------- the sky
@spec("flat", 224, 224, 8)
def galaxy_disc(v, t, X, Y):
    p = Pic(X); r, th = polar(X, Y); spread = 0.72 + 0.28 * sm(0, 0.35, t); r = r / spread
    arm = 0.5 + 0.5 * np.cos(2 * (th - 3.1 * np.log(r + 0.07)) + 1.4 * (fbm(X * 3 + 5, Y * 3 + 5, 3, 3) - 0.5))
    dust = fbm(X * 6 + 9, Y * 6 + 9, 8, 4); body = np.exp(-(r / 0.52) ** 2) * (1 - sm(0.8, 1.0, r))
    den = np.clip(body * (0.18 + 1.5 * arm ** 2.2) * (0.45 + 1.1 * dust), 0, 1)
    p.over(den * 1.25, ramp(1 - np.clip(r * 1.15 - 0.12 * arm, 0, 1), (46, 22, 120), (92, 52, 214), (86, 142, 255), (214, 176, 255), (255, 250, 236)))
    lane = np.clip(0.5 + 0.5 * np.cos(2 * (th - 3.1 * np.log(r + 0.07)) + 1.3), 0, 1) ** 6 * body * (r > 0.14); p.over(lane * 0.5 * dust, (16, 8, 52))
    pink = noise(X * 9 + 30, Y * 9 + 30, 5) ** 6 * arm * body * 7; p.over(pink * 0.8, (255, 112, 190))
    p.over(np.exp(-(r / 0.1) ** 2) * 1.2, (255, 252, 240))
    for i in range(70):
        a, q = rnd(i) * 6.283, 0.12 + 0.82 * rnd(i, 1); tw = 0.55 + 0.45 * math.sin(t * 14 + i); big = i % 9 == 0
        x, y = q * math.cos(a) * spread, q * math.sin(a) * spread
        p.over(star4(X, Y, x, y, 0.09 if big else 0.032, tw), [(255, 255, 255), (190, 214, 255), (255, 226, 190)][i % 3])
    return p.fade(life(t, 0.2, 0.68))


@spec("sky", 72, 72, 6, V=3)
def planet(v, t, X, Y):
    p = Pic(X); R = 0.46; r = np.hypot(X, Y); lit = np.clip(0.55 + 0.75 * (-X * 0.62 + Y * 0.62) / R, 0, 1); inside = np.clip((R - r) / 0.03, 0, 1)
    ringed = v == 0; tilt = 0.42; rx, ry = X * math.cos(tilt) + Y * math.sin(tilt), (-X * math.sin(tilt) + Y * math.cos(tilt)) / 0.26; rr = np.hypot(rx, ry)
    band = np.clip((0.96 - rr) / 0.03, 0, 1) * np.clip((rr - 0.6) / 0.03, 0, 1) * (0.55 + 0.45 * np.cos(rr * 62)); front = ry < 0
    if ringed: p.over(band * ~front, ramp((rr - 0.6) / 0.36, (255, 236, 190), (214, 160, 104), (150, 104, 92)))
    halo = [(255, 196, 120), (96, 176, 255), (255, 110, 150)][v]; p.over(np.exp(-(np.clip(r - R, 0, 9) / 0.12) ** 2) * 0.55 * (r > R - 0.03), halo)
    yy = Y * math.cos(tilt) - X * math.sin(tilt); s = np.sqrt(np.clip(R * R - r * r, 0, 1)); lon = np.arcsin(np.clip(X / (np.sqrt(np.clip(R * R - Y * Y, 1e-4, 1))), -1, 1)) + t * 1.6
    tex = fbm(lon * 2.2 + 7 * v, yy * (16 if v == 0 else 7) + 5, 4 + v, 4)
    cols = [((120, 66, 44), (206, 138, 76), (250, 214, 150), (255, 244, 214)), ((16, 44, 128), (44, 116, 220), (120, 214, 250), (244, 252, 255)), ((92, 18, 62), (190, 44, 84), (250, 128, 104), (255, 214, 170))][v]
    c = ramp(np.clip(tex * 1.5 - 0.25, 0, 1), *cols) * (0.16 + 0.95 * lit)[..., None] + np.asarray((26, 14, 66)) * (1 - lit)[..., None] * 0.7
    p.over(inside, np.clip(c, 0, 255)); p.over(np.clip((r - R + 0.07) / 0.07, 0, 1) * inside * lit * 0.7, (255, 255, 255))
    if ringed: p.over(band * front, ramp((rr - 0.6) / 0.36, (255, 246, 214), (230, 176, 116), (164, 112, 100)))
    return p.fade(life(t, 0.14, 0.75))


@spec("sky", 48, 48, 8, V=2)
def star(v, t, X, Y):
    p = Pic(X); tw = 0.75 + 0.25 * math.sin(t * 19 + v * 2); c = [(120, 160, 255), (214, 140, 255)][v]; r = np.hypot(X, Y)
    p.over(np.exp(-(r / 0.36) ** 2) * 0.5 * tw, c); p.over(star4(X, Y, 0, 0, 0.95 * tw), (236, 242, 255)); D = 0.7071
    p.over(star4((X + Y) * D, (Y - X) * D, 0, 0, 0.5 * tw, 0.8), c); p.over(np.exp(-(r / 0.13) ** 2) * 1.4, (255, 255, 255))
    return p.fade(life(t, 0.1, 0.7))


@spec("sky", 160, 112, 10, V=2)
def constellation(v, t, X, Y):
    """Seven stars, and the line of light that joins them one after another."""
    pts = [[(-.86, -.3), (-.55, .12), (-.2, .22), (.1, .02), (.42, -.12), (.62, .46), (.88, .2)], [(-.8, .5), (-.42, .1), (-.5, -.5), (0, -.12), (.3, .52), (.55, -.28), (.86, -.02)]][v]
    p = Pic(X); Yq = Y * 0.7; run = np.clip(t * 2.2, 0, 1) * 6
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
        k = min(1, max(0, run - i));
        if k <= 0: break
        y0q, y1q = y0 * 0.7, y1 * 0.7; dx, dy = (x1 - x0) * k, (y1q - y0q) * k; L2 = dx * dx + dy * dy + 1e-6; u = np.clip(((X - x0) * dx + (Yq - y0q) * dy) / L2, 0, 1)
        d = np.hypot(X - x0 - u * dx, Yq - y0q - u * dy); p.over(np.exp(-(d / 0.035) ** 2) * 0.35, (110, 130, 255)); p.over(np.exp(-(d / 0.010) ** 2) * 0.9, (206, 224, 255))
    for i, (x, y) in enumerate(pts):
        on = min(1, max(0, run - i + 1)); tw = 0.8 + 0.2 * math.sin(t * 16 + i * 2)
        if on > 0: p.over(np.exp(-(np.hypot(X - x, Yq - y * 0.7) / 0.07) ** 2) * 0.6 * on, (130, 150, 255)); p.over(star4(X, Yq, x, y * 0.7, (0.17 if i % 3 == 0 else 0.12) * tw, on), (255, 255, 255))
    return p.fade(1 - sm(0.72, 1, t))


@spec("sky", 160, 160, 8)
def moon(v, t, X, Y):
    p = Pic(X); r = np.hypot(X, Y); R = 0.66
    p.over(np.exp(-(np.clip(r - R, 0, 9) / 0.16) ** 2) * 0.6, (150, 188, 255)); p.over(np.exp(-((r - 0.86) / 0.012) ** 2) * 0.35, (206, 226, 255))
    m = fbm(X * 2.4 + 4, Y * 2.4 + 4, 21, 5); cr = np.zeros_like(r)
    for i in range(16):
        a, q, z = rnd(i, 3) * 6.283, rnd(i, 4) ** 0.6 * 0.56, 0.03 + 0.07 * rnd(i, 5); d = np.hypot(X - q * math.cos(a), Y - q * math.sin(a)) / z
        cr += np.where(d < 1, -0.12, 0) + np.exp(-((d - 1.05) / 0.16) ** 2) * 0.16 * np.sign((-X + Y) - (-(q * math.cos(a)) + q * math.sin(a)) + 1e-3)
    shade = np.clip(0.74 + 0.5 * (m - 0.5) * 1.6 + cr + 0.22 * (-X + Y), 0, 1)
    p.over(np.clip((R - r) / 0.014, 0, 1), ramp(shade, (92, 112, 172), (158, 182, 226), (222, 234, 252), (255, 255, 255))); p.over(np.clip((r - R + 0.05) / 0.05, 0, 1) * (r < R) * 0.55, (255, 255, 255))
    for i in range(3):                                      # thin cloud drawn across its foot
        y0 = -0.36 - 0.13 * i; w = np.exp(-((Y - y0 - 0.03 * np.sin(X * 5 + i)) / 0.035) ** 2) * np.exp(-((X - 0.3 * (i - 1) - t * 0.3) / 0.55) ** 2); p.over(w * 0.65 * (0.4 + noise(X * 6 + i * 9 + 9, Y * 3 + 9, 6)), (214, 226, 250))
    return p.fade(life(t, 0.22, 0.7))


@spec("up", 176, 112, 10)
def aurora(v, t, X, Y):
    p = Pic(X); y = (Y + 1) / 2
    for j in range(3):
        base = 0.12 + 0.07 * j + 0.08 * np.sin(X * (3.2 + j) + t * 5 + j * 2); h = 0.7 - 0.12 * j + 0.2 * fbm(X * 3 + j * 7 + t * 1.5 + 9, X * 0 + 3, 31 + j, 2); u = (y - base) / h
        rays = 0.35 + 0.95 * noise(X * 17 + j * 5 + t * 2.4 + 40, X * 0 + j, 33 + j); a = np.where(u > 0, np.exp(-u * 2.2) * np.clip(1 - u, 0, 1), np.exp(-(u / 0.05) ** 2)) * rays * (1 - np.abs(X) ** 4)
        p.over(a * 0.85, ramp(np.clip(u, 0, 1), (214, 255, 232), (64, 240, 170), (52, 170, 214), (132, 84, 230), (190, 70, 200)))
    return p.fade(life(t, 0.2, 0.65))


# ---------------------------------------------------------------- things that open, turn and swallow
@spec("flat", 208, 208, 10)
def lotus_open(v, t, X, Y):
    p = Pic(X); r, th = polar(X, Y)
    p.over(np.exp(-((r - 0.9) / 0.02) ** 2) * 0.5 * sm(0.1, 0.5, t), (196, 232, 255)); p.over(np.exp(-((r - 0.97 * sm(0, 0.6, t)) / 0.012) ** 2) * 0.6, (236, 250, 255))
    for ring_, (n, L, w, off) in enumerate([(12, 0.94, 0.27, 0), (10, 0.78, 0.29, 0.3), (8, 0.58, 0.30, 0.1), (6, 0.38, 0.32, 0.5)]):
        op = sm(0.04 * (3 - ring_), 0.34 + 0.07 * (3 - ring_), t); L_ = L * (0.25 + 0.75 * op)
        if op <= 0: continue
        for odd in (0, 1):
            a = ((th + off) / (2 * math.pi) * n) % n; k = np.floor(a); m = (k % 2) == odd; d = (a - k - 0.5) * 2 * math.pi / n * r; u = r / L_
            wd = w * L_ * np.sin(np.clip(u, 0, 1) ** 1.35 * math.pi) ** 0.8 * (0.5 + 0.5 * op); e = wd - np.abs(d); on = np.clip(e * 60, 0, 1) * m * (u < 1)
            c = ramp(np.clip(u + 0.22 * np.abs(d) / (wd + 1e-3) - 0.08, 0, 1), (120, 180, 238), (206, 234, 255), (255, 250, 252), (255, 186, 212), (244, 104, 162)); c *= (1 - 0.18 * (d > 0))[..., None]
            p.over(np.clip((e + 0.018) * 60, 0, 1) * m * (u < 1.02) * 0.8, (58, 92, 166)); p.over(on, c); p.over(np.exp(-(d / 0.007) ** 2) * on * 0.5 * (u < 0.85), (255, 255, 255))
    p.over(np.clip((0.1 - r) * 40, 0, 1), (255, 226, 130)); p.over(np.clip(np.cos(th * 9) * np.cos(r * 90), 0, 1) * (r < 0.09) * 0.8, (226, 150, 50))
    return p.fade(1 - sm(0.72, 1, t))


@spec("flat", 208, 208, 10)
def clock_dial(v, t, X, Y):
    p = Pic(X); r, th = polar(X, Y); gold = lambda k: ramp(np.clip(k, 0, 1), (104, 60, 24), (196, 136, 56), (250, 214, 122), (255, 250, 222)); g = 0.55 + 0.3 * np.cos(th * 2 - 0.8) + 0.25 * (noise(X * 9 + 9, Y * 9 + 9, 3) - 0.5)
    def wheel(x, y, R, n, ang, hub=0.3):
        q, h = polar(X - x, Y - y); h = h - ang; rim = R * (0.9 + 0.1 * np.clip(np.cos(h * n) * 4, -1, 1)); a = np.clip((rim - q) * 70, 0, 1) * np.clip((q - R * 0.68) * 70, 0, 1)
        a = np.maximum(a, np.clip((R * hub - q) * 70, 0, 1) * np.clip((q - R * 0.1) * 70, 0, 1)); a = np.maximum(a, (np.abs(np.sin(h * 2.5)) * q < R * 0.07) * (q < R * 0.7) * (q > R * 0.2)); p.over(np.clip(a * 1.0, 0, 1), gold(g - 0.1 + 0.3 * (q / R - 0.7)))
    wheel(-0.3, 0.2, 0.33, 12, t * 2.4); wheel(0.25, 0.1, 0.25, 9, -t * 3.2 + 0.2); wheel(0.02, -0.34, 0.29, 10, t * 2.8 + 0.5)
    p.over(np.clip((0.97 - r) * 80, 0, 1) * np.clip((r - 0.86) * 80, 0, 1), gold(g)); p.over(np.exp(-((r - 0.86) / 0.008) ** 2), (92, 50, 18)); p.over(np.exp(-((r - 0.97) / 0.008) ** 2), (255, 250, 222)); p.over(np.exp(-((r - 0.68) / 0.007) ** 2) * 0.8, (255, 226, 150))
    for n, r0, r1, w in ((60, 0.8, 0.84, 0.006), (12, 0.71, 0.84, 0.016)):
        d = np.abs(((th / (2 * math.pi) * n) % 1) - 0.5) - 0.5; p.over((np.abs(d) * 2 * math.pi / n * r < w) * (r > r0) * (r < r1), (255, 244, 200))
    for ang, L, w in ((math.pi / 2 - t * 2 * math.pi * 1.6, 0.8, 0.024), (math.pi / 2 - t * 2 * math.pi * 0.3 - 1, 0.52, 0.036)):
        u, q = X * math.cos(ang) + Y * math.sin(ang), -X * math.sin(ang) + Y * math.cos(ang); e = w * np.clip((L - u) / L * 2.4, 0, 1) - np.abs(q); p.over(np.clip((e + 0.012) * 90, 0, 1) * (u > -0.12) * (u < L), (70, 34, 10)); p.over(np.clip(e * 90, 0, 1) * (u > -0.12) * (u < L), (255, 252, 234))
    p.over(np.clip((0.05 - r) * 80, 0, 1), (255, 240, 190))
    return p.fade(life(t, 0.15, 0.72))


@spec("sky", 160, 160, 8)
def black_hole(v, t, X, Y):
    p = Pic(X); r, th = polar(X, Y); c, s = math.cos(0.32), math.sin(0.32); x, y = X * c + Y * s, (-X * s + Y * c); q = np.hypot(x, y / 0.24); fl = lambda q_, y_: fbm(np.arctan2(y_, x) * 1.6 + 9 - t * 5, q_ * 11 + 5, 51, 3)
    col = lambda k: ramp(k, (255, 250, 255), (236, 176, 255), (150, 74, 240), (58, 18, 120)); disc = np.clip((0.98 - q) * 6, 0, 1) * np.clip((q - 0.4) * 9, 0, 1) * (0.25 + 1.1 * fl(q, y / 0.24))
    p.over(np.exp(-(r / 0.5) ** 2) * 0.55, (40, 10, 90)); lens = np.exp(-((r - 0.41) / 0.035) ** 2); p.over(lens * (0.6 + 0.6 * fl(r * 2, Y)), (240, 206, 255)); p.over(disc * (y > 0) * 0.9, col((q - 0.4) / 0.58))
    p.over(np.clip((0.36 - r) * 40, 0, 1), (4, 0, 10)); p.over(np.exp(-((r - 0.365) / 0.014) ** 2), (255, 244, 255)); p.over(disc * (y <= 0), col((q - 0.4) / 0.58))
    return p.fade(life(t, 0.2, 0.75))


@spec("flat", 208, 208, 8)
def sun_seal(v, t, X, Y):
    p = Pic(X); r, th = polar(X, Y); op = sm(0, 0.4, t); r = r / (0.4 + 0.6 * op)
    for n, r0, r1, w, o in ((16, 0.42, 0.98, 0.5, 0.0), (16, 0.42, 0.76, 0.42, 0.5)):
        a = ((th / (2 * math.pi) * n + o + t * 0.25) % 1 - 0.5) * 2; u = (r - r0) / (r1 - r0); e = w * np.clip(1 - u, 0, 1) - np.abs(a); p.over(np.clip(e * 9, 0, 1) * (u > 0), ramp(u, (255, 255, 246), (255, 226, 120), (255, 168, 46)))
    for R, w in ((0.4, 0.02), (0.33, 0.008), (0.99, 0.007)): p.over(np.exp(-((r - R) / w) ** 2), (255, 252, 226))
    p.over(np.exp(-(r / 0.22) ** 2) * 0.9, (255, 250, 220)); b = np.abs(np.sin(th * 4 - t * 1.5)) ** 14 * (r < 0.33) * (r > 0.08); p.over(b * 0.8, (255, 216, 110))
    return p.fade(life(t, 0.1, 0.65))


# ---------------------------------------------------------------- the shockwaves of the divine beasts
@spec("flat", 256, 256, 12)
def azure_shock(v, t, X, Y):
    """A ring of breakers running out, each crest curling over in claws of foam, water dragged in streaks behind, lightning forking through."""
    p = Pic(X); r, th = polar(X, Y); R = 0.16 + 0.74 * (1 - (1 - t) ** 2.2); die = sm(0.55, 1, t); wob = 0.05 * (fbm(np.cos(th) * 2 + 5, np.sin(th) * 2 + 5, 11, 3) - 0.5) * 2; q = r - R - wob * R
    n = 14; a = (th / (2 * math.pi) * n + 0.9 * q / 0.16 + t * 0.6); k = np.floor(a); u = a - k; jag = 0.10 * (0.7 + 0.6 * ((np.sin(k % n * 12.9) * 43758.5) % 1))      # each crest a hook leaning over
    hook = jag * (u ** 2.6) * np.clip((1 - u) * 9, 0, 1); tail = np.clip((q + 0.36 * (0.5 + t)) / (0.36 * (0.5 + t)), 0, 1); st = fbm(th * 9 / 6.283 * 4 + 20, r * 3 - t * 3 + 9, 12, 3); th0 = noise(np.cos(th) * 16 + 20, np.sin(th) * 16 + 20, 14)
    body = (q < hook) * tail ** 1.5 * np.clip(0.35 + 1.5 * (st - 0.36) + 0.5 * tail, 0, 1) * (1 - die * (0.6 + 0.8 * st)); p.over(body * 0.92, ramp(tail - 0.1 + 0.35 * (st - 0.5), (14, 52, 140), (26, 110, 206), (74, 186, 240), (176, 238, 255)))
    lines = np.clip((th0 - 0.62) * 8, 0, 1) * tail * (q < 0) * (1 - die); p.over(lines * 0.7, (214, 246, 255))
    foam = np.exp(-((q - hook * 0.92) / 0.018) ** 2) * (1 - die * 0.8); lip = np.clip((hook - q) * 40, 0, 1) * (q > -0.028 - 0.02 * st); p.over(lip * (1 - die), (255, 255, 255)); p.over(foam, (255, 255, 255)); p.over(np.exp(-((q + 0.055) / 0.011) ** 2) * 0.8 * (1 - die) * (st > 0.42), (12, 40, 116))
    for i in range(9):                                       # forks of lightning running out through the water
        a0 = i * 0.698 + 0.3; j = 0.16 * (noise(r * 11 + i * 7 + 3, r * 0 + i + math.floor(t * 12), 17) - 0.5) + 0.05 * (noise(r * 37 + i * 3, r * 0 + 2, 18) - 0.5); d = np.abs((th - a0 - j + math.pi) % (2 * math.pi) - math.pi) * r; on = (r < R + 0.03) * (r > 0.1) * (1 - sm(0.3, 0.6, t)); p.over(np.exp(-(d / 0.022) ** 2) * 0.5 * on, (90, 150, 255)); p.over(np.exp(-(d / 0.006) ** 2) * on, (240, 250, 255))
    for i in range(46):                                      # drops flung ahead of it
        a1, z = rnd(i, 21) * 6.283, 0.008 + 0.014 * rnd(i, 22); rr = R + 0.03 + 0.14 * rnd(i, 23) * (0.3 + t); d = np.hypot(X - rr * math.cos(a1), Y - rr * math.sin(a1)); p.over(np.clip((z - d) * 130, 0, 1) * (1 - die), (226, 250, 255))
    return p.fade(1 - sm(0.85, 1, t))


def _feather(p, X, Y, a, r0, L, w, k, burn, seed):
    """One burning feather along direction a, from r0 out, L long; `burn` 0..1 eaten back from its tip."""
    u = (X * math.cos(a) + Y * math.sin(a) - r0) / L; q = (-X * math.sin(a) + Y * math.cos(a)) / L; q = q - 0.10 * np.sin(u * 3.0) * (1 if seed % 2 else -1)
    vane = w * np.sin(np.clip(u, 0, 1) ** 0.72 * math.pi) ** 0.62 * (1 - 0.16 * (np.abs(((u * 13 + np.abs(q) * 16) % 1) - 0.5) < 0.12)); e = vane - np.abs(q); on = np.clip(e * L * 70, 0, 1) * (u > 0) * (u < 1)
    eat = noise(u * 7 + seed * 3, q * 18 + 9, 61); left = np.clip((1.15 - burn * 1.5 - u * burn * 0.6 - (1 - eat) * burn) * 6, 0, 1); hot = 1 - np.clip(np.abs(q) / (vane + 1e-3), 0, 1)
    p.over(np.clip((e + 0.03) * L * 40, 0, 1) * (u > -0.02) * (u < 1.03) * left * k * 0.75, (150, 16, 12)); p.over(on * left * k, ramp(np.clip(0.25 + 0.8 * hot - 0.35 * u + 0.25 * burn, 0, 1), (196, 24, 18), (246, 88, 22), (255, 172, 48), (255, 238, 150)))
    eye = np.hypot((u - 0.76) / 0.11, q / (w * 0.55)); p.over(np.clip((1 - eye) * 5, 0, 1) * left * k, (255, 224, 120)); p.over(np.clip((0.62 - eye) * 6, 0, 1) * left * k, (176, 12, 40)); p.over(np.clip((0.28 - eye) * 8, 0, 1) * left * k, (255, 250, 220)); p.over(np.exp(-(q / 0.010) ** 2) * (u > -0.12) * (u < 0.94) * left * k, (255, 248, 206))


@spec("flat", 256, 256, 12)
def ember_shock(v, t, X, Y):
    """The Vermilion Bird's wheel: two rounds of tail feathers thrown open, burning back from their tips, a ring of fire running out under them."""
    p = Pic(X); r, th = polar(X, Y); R = 0.2 + 0.74 * (1 - (1 - t) ** 2.4); die = sm(0.5, 1, t); fl = fbm(th * 3 / 6.283 * 6 + 20, r * 5 - t * 6 + 20, 71, 4); q = r - R; tongue = 0.12 * np.clip(fl - 0.35, 0, 1) * 2; tail = np.clip((q + 0.26) / 0.26, 0, 1)
    fire = (q < tongue) * tail ** 1.6 * np.clip(0.2 + 1.6 * (fl - 0.3), 0, 1) * (1 - die); p.over(fire, ramp(np.clip(tail * 0.7 + 0.5 * (fl - 0.4), 0, 1), (120, 10, 10), (220, 48, 16), (255, 140, 34), (255, 226, 120))); p.over(np.exp(-((q - tongue * 0.6) / 0.014) ** 2) * (1 - die), (255, 248, 206))
    op = sm(0, 0.38, t)
    for n, L, w, off, late in ((12, 0.72, 0.10, 0.0, 0.0), (12, 0.46, 0.12, 0.5, 0.05)):
        for i in range(n): _feather(p, X, Y, (i + off) * 2 * math.pi / n + 0.25 * op, 0.12 + 0.12 * op, L * (0.25 + 0.75 * sm(late, 0.38 + late, t)), w, min(1, op * 3), sm(0.42, 0.98, t), i + 20 * (off > 0))
    p.over(np.exp(-(r / (0.10 + 0.05 * (1 - t))) ** 2) * (1 - die) * 1.2, (255, 250, 222))
    for i in range(50): a1, z = rnd(i, 31) * 6.283, 0.006 + 0.011 * rnd(i, 32); rr = (0.25 + 0.7 * rnd(i, 33)) * (0.55 + 0.5 * t); d = np.hypot(X - rr * math.cos(a1), Y - rr * math.sin(a1)); p.over(np.clip((z - d) * 130, 0, 1) * sm(0.35, 0.6, t), [(255, 214, 96), (255, 120, 30)][i % 2])
    return p.fade(1 - sm(0.88, 1, t))


@spec("flat", 256, 256, 10)
def tiger_shock(v, t, X, Y):
    """The White Tiger's: the ground raked open in threes all round, gold light in the gouges, a ring of cold steel running out over them."""
    p = Pic(X); r, th = polar(X, Y); go = 1 - (1 - min(1, t * 2.6)) ** 2; die = sm(0.6, 1, t)
    for i in range(7):
        a0 = i * 0.8976 + 0.3 * math.sin(i * 5)
        for j in (-1, 0, 1):
            L = (0.97 - 0.16 * abs(j)) * (0.66 + 0.34 * rnd(i, 41)) * go; a = a0 + j * 0.115; u = X * math.cos(a) + Y * math.sin(a); q = -X * math.sin(a) + Y * math.cos(a) - 0.16 * (u - 0.2) ** 2 * (1 if i % 2 else -1) - 0.030 * (noise(u * 9 + i * 7, u * 0 + j + 3, 44) - 0.5); s = (u - 0.10 - 0.05 * abs(j)) / max(0.05, L - 0.10)
            w = 0.026 * np.sin(np.clip(s, 0, 1) ** 0.45 * math.pi) ** 0.8 + 0.010 * (noise(u * 30 + i * 9, q * 4 + j, 43) - 0.5); e = w - np.abs(q); on = (s > 0) * (s < 1)
            p.over(np.clip((e + 0.013) * 90, 0, 1) * on * 0.95, (244, 248, 255)); p.over(np.clip((e + 0.007) * 90, 0, 1) * on, (52, 54, 74)); p.over(np.clip((w * 0.42 - np.abs(q)) * 120, 0, 1) * on * (1 - die), ramp(np.clip(np.abs(q) / (w * 0.42 + 1e-3), 0, 1), (255, 252, 226), (255, 198, 80), (190, 104, 30)))
    R = 0.18 + 0.78 * (1 - (1 - t) ** 2.3); q = r - R; br = fbm(th * 4 / 6.283 * 5 + 20, r * 4 + 9, 45, 3); w = 0.075 * (1 - 0.6 * t); ringa = np.clip((w - np.abs(q)) * 30, 0, 1) * np.clip((br - 0.34 - 0.4 * die) * 7, 0, 1); p.over(ringa * 0.9, ramp(np.clip((q + w) / (2 * w), 0, 1), (120, 134, 172), (206, 218, 240), (255, 255, 255)))
    a = (th / (2 * math.pi) * 40) % 1; k = np.floor(th / (2 * math.pi) * 40) % 40; h = (np.sin(k * 12.9 + 3) * 43758.5) % 1; sp = (np.abs(a - 0.5) < 0.24 * np.clip(1 - (r - R) / (0.2 * h + 0.04), 0, 1)) * (r > R) * (h > 0.45); p.over(sp * (1 - die) * 0.9, (255, 255, 255))
    p.over(np.exp(-(r / 0.13) ** 2) * (1 - sm(0.15, 0.5, t)) * 1.3, (255, 250, 230)); return p.fade(1 - sm(0.8, 1, t))


@spec("up", 112, 112, 10, V=2)
def azure_crest(v, t, X, Y):
    """One breaker standing up out of the ground, curling over, falling to spray."""
    p = Pic(X); X = X if v == 0 else -X; h = math.sin(min(1, t * 1.5 + 0.12) * math.pi / 2) * (1 - 0.35 * sm(0.55, 1, t)); die = sm(0.5, 1, t); x, y = X, (Y + 1) / (2 * h)
    r, a = polar(x - 0.2, (y - 0.56) * 1.1); barrel = 0.29 + 0.05 * np.sin(a * 2); outer = 0.60 - np.hypot(x - 0.0, (y - 0.42) * 1.06)      # the crest a disc, the barrel cut out of it, thinner and thinner to the lip
    back = np.where(y < 0.42, 0.60 - 0.02 + 0.55 * np.clip(0.42 - y, 0, 1) ** 1.3 + x, outer); wall = np.where(y < 0.30, 0.02 + 2.6 * np.clip(0.30 - y, 0, 1) ** 1.5 - x + 0.08, 9.0)
    d = np.minimum(np.minimum(np.where(y < 0.42, back, outer), r - barrel), wall); d = np.where((x > 0.2) & (y < 0.52 - 0.12 * (x - 0.2)) & (y >= 0.30), -1, d); s = fbm(x * 3 + a * 1.2 + 9, y * 9 - t * 3 + 9, 81, 3); keep = np.clip(1.25 - die * 1.6 * (0.4 + s), 0, 1); g = (Y > -1) * (y > 0)
    p.over(np.clip((d + 0.03) * 40, 0, 1) * g * keep, (250, 255, 255)); p.over(np.clip(d * 40, 0, 1) * g * keep, ramp(np.clip(d * 3.2 + 0.7 * (s - 0.35), 0, 1), (206, 248, 255), (96, 206, 244), (34, 126, 214), (16, 58, 150))); p.over(np.clip((noise(a * 5 + y * 6 + 20, r * 22 + 9, 83) - 0.6) * 9, 0, 1) * np.clip(d * 30, 0, 1) * g * keep * 0.8, (230, 252, 255))
    for i in range(30): f = (rnd(i, 51) * 0.5 + t * 1.1); ang = 0.2 + 1.3 * rnd(i, 52); q = 0.5 + 0.55 * f; xx, yy = 0.2 + q * math.cos(ang) * 0.8, -1 + 2 * h * 0.56 + q * math.sin(ang) - 1.3 * f * f * t; z = 0.012 + 0.03 * rnd(i, 53); dd = np.hypot(x - xx, Y - yy); p.over(np.clip((z - dd) * 70, 0, 1) * (1 - sm(0.8, 1, t)), (238, 253, 255))
    return p.fade(1 - sm(0.85, 1, t))


@spec("up", 72, 128, 10, V=2)
def ember_plume(v, t, X, Y):
    """A tail feather of fire shooting up, swaying, burning away from its tip."""
    p = Pic(X); g = sm(0, 0.3, t); y = (Y + 1) / 2; x = X * 0.5625 - (0.16 if v else -0.16) * np.sin(y * 2.6 + t * 2) * y
    _feather(p, y, x, 0.0, 0.02, 0.95 * (0.2 + 0.8 * g), 0.20, 1.0, sm(0.4, 1, t), v * 2)
    for i in range(18): yy = (rnd(i, 61) + t * 0.6) % 1; xx = (rnd(i, 62) - 0.5) * 0.9; d = np.hypot(X * 0.5625 - xx * 0.5, y - yy) ; p.over(np.clip((0.008 + 0.012 * rnd(i, 63) - d) * 110, 0, 1) * sm(0.2, 0.5, t), (255, 196, 74))
    return p.fade(1 - sm(0.85, 1, t))


@spec("up", 80, 112, 8, V=2)
def tiger_fang(v, t, X, Y):
    """A fang of cold steel driven up through the ground, and cracking away."""
    p = Pic(X); g = 1 - (1 - min(1, t * 4 + 0.15)) ** 3; y = (Y + 1) / (2 * g); x = X * 0.71 - (0.24 if v else -0.24) * np.clip(y, 0, 1) ** 2; w = 0.30 * np.clip(1 - y, 0, 1) ** 0.72; d = np.where(y < 1, w - np.abs(x), -1); br = fbm(X * 4 + 9 + v, Y * 4 + 9, 91, 3); k = np.clip((1.15 - 1.5 * sm(0.5, 1, t) - br + 0.4) * 8, 0, 1) * (y > 0)
    fac = np.where(x + 0.05 * np.sin(y * 9) < 0, 0.85, 0.32) + 0.25 * (noise(x * 6 + 9, y * 9 + 9, 92) - 0.5); p.over(np.clip((d + 0.022) * 60, 0, 1) * k, (40, 42, 62)); p.over(np.clip(d * 60, 0, 1) * k, ramp(np.clip(fac, 0, 1), (70, 80, 116), (150, 164, 200), (228, 236, 250), (255, 255, 255)))
    crack = np.abs(noise(x * 5 + 30, y * 7 + 30, 93) - 0.5); p.over((crack < 0.022) * (d > 0.02) * k * sm(0.15, 0.4, t), (255, 206, 96)); p.over(np.exp(-(x + 0.05 * np.sin(y * 9)) ** 2 / 0.0002) * (d > 0) * k, (255, 255, 255))
    p.over(np.exp(-((Y + 1) / 0.10) ** 2) * (1 - np.abs(X)) * 0.8 * (1 - sm(0.3, 0.9, t)), (196, 184, 160)); return p.fade(1 - sm(0.82, 1, t))


def frames(name, v):
    s = ALL[name]; W, H, N = s["W"], s["H"], s["N"]; Y, X = np.mgrid[0:H * 2, 0:W * 2]; X = (X + 0.5) / W - 1; Y = 1 - (Y + 0.5) / H; out = []
    for i in range(N):
        p = s["f"](v, i / (N - 1) * 0.97 + 0.015, X, Y); a = np.clip(p.a, 0, 1); pm = np.dstack([p.rgb * a[..., None], a * 255.0]).reshape(H, 2, W, 2, 4).mean((1, 3)); al = pm[..., 3:] / 255
        out.append(np.dstack([np.clip(pm[..., :3] / np.maximum(al, 1e-4), 0, 255), pm[..., 3]]).astype(np.uint8))
    return out


def _one(job):
    name, v, folder = job; Image.fromarray(np.hstack(frames(name, v)), "RGBA").save(os.path.join(folder, f"bw_sp_{name}{v}.png"), optimize=True)


def write(folder):
    jobs = [(n, v, folder) for n, s in ALL.items() for v in range(s["V"])]
    with get_context("fork").Pool(os.cpu_count() or 1) as pool: pool.map(_one, jobs, chunksize=1)


if __name__ == "__main__":                                  # a contact sheet: python3 tools/spectacle.py out.png
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        write(d); rows = []
        for n, s in ALL.items():
            for v in range(s["V"]):
                im = Image.open(os.path.join(d, f"bw_sp_{n}{v}.png")); w = s["W"]; ks = [int(x * (s["N"] - 1)) for x in (0.1, 0.3, 0.5, 0.7, 0.9)]; row = Image.new("RGBA", (800, 160), (58, 66, 82, 255))
                for j, k in enumerate(ks): f = im.crop((k * w, 0, k * w + w, s["H"])); f.thumbnail((158, 158)); row.alpha_composite(f, (j * 160, 0))
                rows.append(row)
        half = (len(rows) + 1) // 2; sh = Image.new("RGBA", (1610, half * 162), (20, 22, 28, 255))
        for i, r in enumerate(rows): sh.paste(r, (810 * (i // half), 162 * (i % half)))
        sh.convert("RGB").save(sys.argv[1])
