"""깨진 종의 원귀 홍련 (rpg:db_temple), made anew. 홍련 is the red lotus.

A bride of the burnt temple whose name was never called again: she and the great bell are one thing now. While it holds, she stands waist deep in it, a rope of straw and paper binding it shut. When it breaks
its twelve staves fall open on their joints, and what was a bell is a lotus, red within, and she is what stands in the middle of it.

    python3 tools/boss_hongryeon.py out_dir"""
import json, math, os, sys
import numpy as np
from PIL import Image
import bosskit as K, titans as TT
from bosskit import A, Rig, Clip
PAL = {"bell": ((104, 96, 66), "bronze"), "bellD": ((62, 66, 54), "bronze"), "gold": ((188, 148, 76), "trim"), "robe": ((146, 34, 40), "silk"), "robeD": ((92, 20, 34), "silk"), "under": ((214, 204, 186), "silk"), "cuff": ((232, 226, 210), "silk"),
       "navy": ((40, 52, 92), "silk"), "ochre": ((190, 138, 62), "silk"), "moss": ((66, 96, 78), "silk"), "hair": ((38, 34, 52), "hair"), "skin": ((230, 218, 206), "skin"), "nail": ((58, 24, 34), "bone"), "rope": ((190, 164, 112), "rope"), "paper": ((232, 220, 186), "paper"),
       "glow": ((214, 44, 40), "glow"), "hot": ((255, 150, 84), "glow"), "dark": ((20, 14, 24), "bone"), "petal": ((172, 34, 48), "silk"), "bead": ((206, 58, 52), "trim")}
N = 12; H0, H1 = 1.0, 22.8
PROF = [(1.0, 8.3), (3.6, 8.55), (7.2, 8.65), (11.2, 8.5), (14.8, 8.1), (18.4, 7.3), (21.0, 6.0), (22.8, 4.2)]
W_ART, H_ART = 120, 46                                                     # (the relief, all the way round and from brink to shoulder, in texels)

def relief():
    """The skin of the bell, unrolled: a band of vine at the brink, one who flies among clouds with her scarves, the four fields of nine studs, a band of petals at the shoulder; green with age in the hollows."""
    y, x = np.mgrid[0:H_ART, 0:W_ART]; h = np.zeros((H_ART, W_ART)); up = H_ART - 1 - y; put = lambda m, v: h.__setitem__(m, np.maximum(h[m], v))      # (up: texels above the brink)
    for a, b in ((0, 1), (7, 8), (27, 28), (40, 41)): h[(up >= a) & (up < b)] = 1.0
    q = (up > 0) & (up < 7); put(q & (np.abs(up - 3.5 - 1.7 * np.sin(x * 2 * math.pi / 15)) < 0.8), 0.9)
    for i in range(16): put(q & (np.hypot((x - i * 7.5 + 60) % 120 - 60, up - (2.0 if i % 2 else 5.0)) < 1.2), 1.0)
    s = up >= 41; h[s] = np.where(np.abs((x[s] % 8) - 3.5) < 3.2 - (up[s] - 41) * 0.55, 0.95, 0.1)
    for f in range(4):
        x0 = 7 + f * 30; m = (up >= 29) & (up < 40) & (x >= x0) & (x < x0 + 16); h[m] = 0.05; h[m & ((up == 29) | (up == 39) | (x == x0) | (x == x0 + 15))] = 0.9
        for i in range(3):
            for j in range(3): cx, cy = x0 + 2.5 + i * 5, 31.5 + j * 3; put((np.abs(x - cx) < 1) & (np.abs(up - cy) < 1), 1.35)
        cx, cy = x0 + 7.5, 17.5; d = np.hypot(x - cx, up - cy); an = np.arctan2(up - cy, x - cx); put(d < 1.6, 1.3); put((d > 2.4) & (d < 5.4) & (np.abs(np.sin(an * 4)) > 0.42), 1.0); put((d > 6.1) & (d < 7.1), 0.95)      # the boss it is struck on: a lotus
        for k, (ox, cy, dr) in enumerate(((22.5, 13, 1), (22.5, 21, -1))):                                                                      # a cloud on either hand: a curl, and what trails from it
            ox += x0; d = np.hypot((x - ox + 60) % 120 - 60, up - cy); put((d > 1.3) & (d < 2.6), 0.95); q = (x - ox + 60) % 120 - 60; put((np.abs(up - cy + 2.0) < 0.8) & (q * dr > -1) & (q * dr < 6.5), 0.95); put((np.abs(up - cy) < 0.6) & (q * dr > 2) & (q * dr < 5), 0.7)
    lit = h - 0.5 * np.roll(h, 1, 1) - 0.5 * np.roll(h, 1, 0); from qiart import fbm; big = np.asarray(fbm(W_ART, H_ART, 14, seed=3)) if False else sum(np.sin(x * a + y * b + c) for a, b, c in ((0.21, 0.13, 1), (-0.11, 0.27, 4), (0.37, -0.19, 2))) / 3; r = np.random.default_rng(5).random((H_ART, W_ART))
    c = K.mix(np.ones((H_ART, W_ART, 3)) * A(50, 74, 70), (64, 104, 92), np.clip(0.4 + 0.6 * big, 0, 1) * 0.8); c = K.mix(c, (150, 128, 80), np.clip(h, 0, 1) * 0.92); c = c * (0.92 + 0.42 * lit.clip(-0.55, 1) + 0.06 * r + 0.22 * (h > 1.1))[..., None]; c = K.mix(c, (30, 30, 46), np.clip((7 - up) / 14, 0, 0.35))
    crack = np.zeros_like(h)                                                # the crack: from the brink to the shoulder, forking; and the lesser ones
    def run(x0, u0, u1, dx, w):
        px = x0; k = 0
        for u in range(int(u0), int(u1)):
            px += dx + (1.0, -1.0, 0, 1.0, 0, -1.0, -1.0, 1.0)[(u * 5 + int(x0)) % 8]; ww = max(0.5, w * (1 - (u - u0) / (u1 - u0))); d = np.abs((x - round(px) + 60) % 120 - 60); k = (up == u) & (d <= ww); crack[k] = np.maximum(crack[k], np.where(d[k] <= ww - 0.8, 2, 1)); crack[(up == u) & (d <= 0.1)] = 2 if w > 0.8 else 1
    for a in ((60, 0, 42, 0.02, 1.7), (60, 12, 30, -0.55, 0.9), (61, 20, 38, 0.6, 0.9), (28, 0, 17, 0.3, 0.9), (92, 0, 24, -0.3, 1.0), (4, 6, 22, 0.3, 0.7)): run(*a)
    c[crack == 1] = (88, 14, 26); c[crack == 2] = (232, 74, 48); e = (np.roll(crack, 1, 1) > 0) & (crack == 0); c[e] = c[e] * 1.3 + 12; return c.clip(0, 255), crack

FX0, FY1 = -2.75, 37.4                                                     # (where the face's picture begins: its left edge and its top, in the head's own measure; two texels to a unit)
def face(open_=False):
    """Years in a burnt temple: white lead gone grey at the edges, two red dots on the cheeks and one on the brow, the eyes shut, and what ran from them."""
    w, h = 11, 15; y, x = np.mgrid[0:h, 0:w]; c = np.ones((h, w, 3)) * A(232, 220, 208); e = np.abs(x - 5) / 5; c = K.mix(c, (138, 112, 138), np.clip(e - 0.5, 0, 1) * 1.1); c = K.mix(c, (138, 112, 138), np.clip((y - 10) / 12, 0, 1) + (y < 3) * 0.25); ink = (30, 18, 30)
    def px(l, col, k=1.0):
        for a, b in l:
            for a_ in {a, 10 - a}: c[b, a_] = c[b, a_] * (1 - k) + A(*col) * k
    px([(1, 5), (2, 4), (3, 4)], (84, 60, 74)); px([(4, 5)], (150, 124, 134)); px([(1, 6), (2, 6), (3, 6), (4, 6), (1, 7), (2, 8), (3, 8)], (128, 92, 116), 0.55)                    # brows; the hollows of the eyes
    if open_: px([(1, 6), (2, 6), (3, 6), (4, 7), (1, 8), (2, 8), (3, 8)], ink); px([(1, 7), (3, 7)], (246, 78, 50)); px([(2, 7)], (255, 220, 160))
    else: px([(1, 7), (4, 7)], (90, 60, 80)); px([(2, 7), (3, 7)], ink)
    px([(2, 8), (2, 9), (2, 10)], (58, 10, 26), 0.85); c[11, 2] = c[12, 2] = A(96, 40, 56); c[8, 7] = A(58, 10, 26); c[9, 7] = c[10, 7] = c[11, 7] = A(80, 20, 38); px([(1, 10)], (178, 40, 44)); c[2, 5] = c[3, 5] = A(182, 40, 44)
    c[8, 5] = A(246, 236, 224); c[9, 5] = A(250, 240, 230); c[9, 4] = A(178, 150, 156); c[10, 5] = A(170, 140, 146); c[12, 4] = c[12, 6] = A(150, 34, 44); c[12, 5] = A(122, 20, 34); c[13, 5] = A(176, 44, 52); return c

def leaf(w, h, a, b):
    """The inside of a stave, which is the upper side of a petal: hot at the heart, crimson, dark at the edge, veined."""
    t = (a + (np.arange(h)[::-1] + 0.5) / h * (b - a))[:, None]; x = (np.arange(w)[None] + 0.5) / w * 2 - 1; q = np.clip(t * 1.05 + 0.10 * x ** 2, 0, 1); c = np.dstack([np.interp(q, (0, 0.12, 0.32, 0.62, 1), v) for v in ((255, 246, 204, 158, 112), (206, 128, 48, 28, 18), (132, 70, 46, 46, 42))]) * np.ones((h, w, 1))
    c = c * (1 - 0.20 * (np.abs(((x * 2.5 + 0.5) % 1) - 0.5) < 0.16) * (t > 0.12))[..., None]; c = K.mix(c, (232, 150, 128), (np.abs(x) > 0.80) * (0.25 + 0.45 * t)); return c

def model():
    R = Rig("hongryeon", 512, PAL, 2); art, crack = relief(); R.bone("root", None, (0, 0, 0)); R.bone("body", "root", (0, 23, 0))
    # ---------------- the bell, twelve staves of three joints, hinged at the brink
    R.bone("bell", "body", (0, 23, 0)); R.bone("floor", "bell", (0, 1, 0)); R.cube("floor", (-6, 0.7, -6), (12, 0.8, 12), "bellD"); R.cube("floor", (-6, 0.7, -6), (12, 0.8, 12), "bellD", rot=(0, 45, 0), pivot=(0, 1, 0))
    seg = [(a[0], b[0]) for a, b in zip(PROF, PROF[1:])]; part = "aaabbcc"
    for k in range(N):
        yaw = 360 / N * k; y_ = R.bone(f"st{k}", "bell", (0, 0, 0), (0, yaw, 0)); par = y_
        for pn, hy in (("a", 1.0), ("b", 11.2), ("c", 18.4)): par = R.bone(f"st{k}{pn}", par, (0, hy, -float(np.interp(hy, *zip(*PROF)))))
        x0 = int(round((W_ART / 2 + (-1 if False else 1) * 0 + k * W_ART / N - W_ART / N / 2))) % W_ART
        for i, (y0, y1) in enumerate(seg):
            r0, r1 = PROF[i][1], PROF[i + 1][1]; r = (r0 + r1) / 2; w = 2 * max(r0, r1) * math.tan(math.pi / N) + 0.12; L = math.hypot(y1 - y0, r1 - r0); tilt = -math.degrees(math.atan2(r0 - r1, y1 - y0)); mid = A(0, (y0 + y1) / 2, -r); b = f"st{k}{part[i]}"
            u0, u1 = (y0 - H0) / (H1 - H0) * H_ART, (y1 - H0) / (H1 - H0) * H_ART
            def skin_(f, fw, fh, x0=x0, u0=u0, u1=u1):
                if f != 1: return None
                X = (x0 + (np.arange(fw) + 0.5) / fw * W_ART / N).astype(int) % W_ART; Y = np.clip((H_ART - (u0 + (np.arange(fh)[::-1] + 0.5) / fh * (u1 - u0))).astype(int), 0, H_ART - 1); return art[Y][:, X]
            R.cube(b, mid - A(w / 2, L / 2 + 0.06, 0), (w, L + 0.12, 1.0), "bell", rot=(tilt, 0, 0), pivot=mid, art=skin_)
            R.cube(b, mid + A(-w * 0.44, -L / 2, 1.0), (w * 0.88, L, 0.35), "petal", rot=(tilt, 0, 0), pivot=mid, art=lambda f, fw, fh, a=(y0 - H0) / (H1 - H0), b=(y1 - H0) / (H1 - H0): leaf(fw, fh, a, b) if f == 3 else None)          # its inside: red
        for y0, rr, hh, kind in ((0.6, 8.5, 1.0, "gold"), (17.9, 7.55, 0.5, "gold"), (22.2, 4.9, 0.9, "gold")):
            w = 2 * rr * math.tan(math.pi / N) + 0.05; b = f"st{k}" + ("a" if y0 < 9 else "c"); R.cube(b, (-w / 2, y0, -rr - 0.25), (w, hh, 0.9), kind)
        r = PROF[-1][1]
        for y0, w, hh in ((22.9, 1.9, 1.2), (24.0, 1.2, 1.0), (24.9, 0.6, 0.9)): R.cube(f"st{k}c", (-w / 2, y0, -r - 0.05 + (y0 - 22.9) * 0.35), (w, hh, 0.7), "gold")
        # the rope that binds it, and the papers on it: they are gone when it breaks
        b = R.bone(f"p1_rope{k}", f"st{k}b", (0, 13, -8.9)); w = 2 * 9.3 * math.tan(math.pi / N); sag = 0.35 * math.sin(k * 2.1); R.cube(b, (-w / 2 - 0.1, 12.4 + sag, -9.9), (w + 0.2, 1.3, 1.3), "rope"); R.cube(b, (-w / 2 + 0.6, 12.0 + sag, -9.65), (w - 1.6, 0.6, 0.8), "rope", rot=(0, 0, 9), pivot=(0, 12.3 + sag, -9.3))
        if k % 2 == 0: R.tail([f"p1_tag{k}", f"p1_tag{k}_2"], b, (0.4 * (-1) ** (k // 2), 12.4 + sag, -10.0), (0, -1, 0), (2.3, 2.5), (2.4, 2.4), (0.15, 0.12), "paper")
        else: R.tail([f"p1_tag{k}", f"p1_tag{k}_2"], b, (0, 12.4 + sag, -9.9), (0.12, -1, 0), (1.5, 1.5), (0.9, 0.5), (0.5, 0.3), "rope")
    # ---------------- what is in it: a skirt like the heart of the flower
    R.dy = 4; R.bone("heart", "body", (0, 18, 0)); R.cube("heart", (-2.6, 12, -2.2), (5.2, 7, 4.4), "robeD")
    for k in range(10): a = math.radians(36 * k); d = A(math.sin(a) * 0.24, -1, -math.cos(a) * 0.24); R.tail([f"p2_fold{k}_{j}" for j in range(3)], "heart", (2.2 * math.sin(a), 18, -1.8 * math.cos(a)), d, (5, 5.2, 5), (2.4, 4.4), (0.9, 0.5), "robe" if k % 2 else "petal")
    # ---------------- the bride
    R.bone("waist", "body", (0, 18.6, 0)); R.cube("waist", (-2.5, 18.2, -1.8), (5.0, 2.6, 3.6), "robeD"); R.cube("waist", (-2.9, 19.4, -2.2), (5.8, 1.7, 4.4), "gold"); R.cube("waist", (-1.1, 19.0, -2.6), (2.2, 2.4, 0.6), "navy")
    for i, s in enumerate((-1, 1)): R.tail([f"p2_sash{i}_{j}" for j in range(4)], "waist", (0.6 * s, 19.2, -2.5), (0.10 * s, -1, -0.62), (2.4, 2.6, 2.8, 3.0), (1.5, 2.0), (0.35, 0.25), "navy" if i else "robe")
    R.bone("spine", "waist", (0, 21, 0)); R.cube("spine", (-2.3, 20.8, -1.7), (4.6, 4.6, 3.4), "robe"); R.dy = 5.6; R.bone("chest", "spine", (0, 23.4, 0)); R.cube("chest", (-3.0, 23.2, -2.1), (6.0, 4.6, 4.2), "robe"); R.cube("chest", (-2.4, 27.5, -1.7), (4.8, 0.9, 3.4), "robeD")
    for s in (-1, 1):                                                       # the collar, crossed, white over gold
        R.cube("chest", (-0.75 + 1.0 * s, 23.6, -2.55), (1.3, 5.2, 0.6), "gold", rot=(0, 0, 21 * s), pivot=(0.9 * s, 26, -2.3)); R.cube("chest", (-0.45 + 0.45 * s, 24.2, -2.75), (0.8, 4.6, 0.6), "under", rot=(0, 0, 21 * s), pivot=(0.45 * s, 26, -2.4))
        R.cube("chest", (-2.0 + 3.1 * s, 26.6, -2.3), (4.0, 1.4, 4.6), "robe", rot=(0, 0, 16 * s), pivot=(1.6 * s, 27.6, 0)); R.cube("chest", (-1.5 + 3.4 * s, 27.7, -2.0), (3.0, 0.45, 4.0), "gold", rot=(0, 0, 16 * s), pivot=(1.6 * s, 27.6, 0))
    R.bone("neck", "chest", (0, 28, 0)); R.cube("neck", (-0.95, 27.6, -0.95), (1.9, 2.0, 1.9), "skin"); R.bone("neck2", "neck", (0, 29.2, 0)); R.cube("neck2", (-0.9, 29.0, -0.9), (1.8, 1.8, 1.8), "skin")
    R.bone("head", "neck2", (0, 30.6, 0))
    def on(im, o, sz):                                                      # the part of the face's picture that this block of it wears
        def art(f, w, h):
            if f != 1: return None
            X = ((o[0] - FX0) + (np.arange(w) + 0.5) / w * sz[0]) * 2; Y = ((FY1 - o[1] - sz[1]) + (np.arange(h) + 0.5) / h * sz[1]) * 2; return im[np.clip(Y.astype(int), 0, 14)][:, np.clip(X.astype(int), 0, 10)]
        return art
    R.cube("head", (-2.6, 31.6, -2.2), (5.2, 5.6, 4.9), "skin"); R.bone("jaw", "head", (0, 31.6, -0.4))
    for nm, im in (("p1_", face()), ("p2_", face(True))):
        b = R.bone(nm + "face", "head", (0, 33, -2.6)); j = R.bone(nm + "chin", "jaw", (0, 31.4, -2.4))
        for bb, o, sz in ((b, (-2.75, 33.4, -2.75), (5.5, 4.0, 0.9)), (b, (-2.25, 31.7, -2.65), (4.5, 1.8, 0.9)), (b, (-0.4, 32.4, -3.2), (0.8, 1.7, 0.6)), (j, (-1.6, 30.3, -2.6), (3.2, 1.5, 2.4))): R.cube(bb, o, sz, "skin", art=on(im, o, sz))
        for q in (-1, 1): R.cube(b, (-1.0 + 1.5 * q, 34.5, -3.0), (2.0, 0.55, 0.5), "skin", rot=(0, 0, 7 * q), pivot=(1.5 * q, 34.8, -2.8))      # the brow bones, over the eyes
    R.cube("jaw", (-1.2, 31.2, -2.3), (2.4, 0.4, 2.0), "dark")
    R.cube("head", (-2.95, 32.2, -1.3), (5.9, 5.8, 4.5), "hair"); R.cube("head", (-2.7, 37.0, -2.4), (5.4, 1.3, 5.2), "hair")
    for s in (-1, 1): R.cube("head", (-1.65 + 1.6 * s, 36.2, -3.0), (3.3, 1.7, 1.2), "hair", rot=(0, 0, -20 * s), pivot=(0, 37.4, -3)); R.cube("head", (-0.4 + 2.85 * s, 31.0, -2.7), (0.8, 6.0, 1.9), "hair", rot=(0, 0, 3 * s), pivot=(2.8 * s, 37, -2), grad=(0.0, 0.7))
    R.cube("head", (-1.9, 31.4, 2.4), (3.8, 3.4, 2.6), "hair"); R.bone("pin", "head", (0, 32.6, 3.9)); R.cube("pin", (-6.4, 32.2, 3.4), (12.8, 0.8, 0.8), "gold"); [R.cube("pin", (-0.8 + 6.4 * s, 31.8, 3.0), (1.6, 1.6, 1.6), "bead") for s in (-1, 1)]
    for s in (-1, 1): R.tail([f"ribbon{(s + 1) // 2}_{j}" for j in range(5)], "pin", (5.4 * s, 32.1, 3.8), (0.05 * s, -1, 0.02), (2.8,) * 5, (1.7, 2.2), (0.3, 0.2), "robeD", art=None)
    # the crown of a bride, tilted; five strings of beads before the brow
    R.bone("crown", "head", (0, 38, 0), (6, 0, -7))
    for yw in (0, 60, 120): R.cube("crown", (-2.15, 37.9, -1.24), (4.3, 1.5, 2.48), "dark", rot=(0, yw, 0), pivot=(0, 38, 0)); R.cube("crown", (-1.75, 39.3, -1.0), (3.5, 0.9, 2.0), "dark", rot=(0, yw, 0), pivot=(0, 38, 0)); R.cube("crown", (-2.35, 37.7, -1.36), (4.7, 0.5, 2.72), "gold", rot=(0, yw, 0), pivot=(0, 38, 0))
    R.cube("crown", (-0.8, 40.1, -0.8), (1.6, 0.4, 1.6), "gold"); R.cube("crown", (-0.5, 40.4, -0.5), (1.0, 0.9, 1.0), "bead"); R.cube("crown", (-0.55, 38.4, -2.4), (1.1, 1.1, 0.5), "bead")
    for q in (-1, 1): R.cube("crown", (-0.35 + 1.5 * q, 38.5, -2.0), (0.7, 0.8, 0.5), "moss", rot=(0, -38 * q, 0), pivot=(1.5 * q, 38.5, -1.8))
    for i, x in enumerate((-2.0, 2.0)): R.tail([f"bead{i}_{j}" for j in range(3)], "crown", (x, 37.8, -1.9), (0, -1, 0), (1.3, 1.3, 1.5), (0.55, 0.65), (0.5, 0.6), "bead")
    # her hair: loose, longer than she is, moving as if she were under water
    for i, (x, z, d, L) in enumerate(((-2.8, 0.4, (-0.20, -1, 0.04), 3.6), (2.8, 0.4, (0.20, -1, 0.04), 3.6), (-2.6, 1.9, (-0.26, -1, 0.34), 4.3), (2.6, 1.9, (0.26, -1, 0.34), 4.3), (-1.6, 3.0, (-0.12, -1, 0.46), 4.7), (1.6, 3.0, (0.12, -1, 0.46), 4.7), (0, 3.2, (0, -1, 0.42), 5.0), (-2.9, -1.2, (-0.10, -1, -0.10), 3.0), (2.9, -1.2, (0.12, -1, -0.08), 2.4), (-0.9, 3.4, (-0.05, -1, 0.62), 4.2), (0.9, 3.4, (0.05, -1, 0.62), 4.2))):
        d = A(*d); rest = [d * [1 + (0.0, -0.3, -0.5, 0.2, 1.2, 2.2)[j], 1, 1 + (0.2, -0.2, -0.5, -0.2, 0.5, 1.3)[j]] for j in range(6)]; R.tail([f"hair{i}_{j}" for j in range(6)], "head", (x, 36.4 - (0.5 if z > 2.5 else 0), z), d, (L, L, L, L, L * 0.9, L * 0.8), (2.7, 0.9), (1.5, 0.45), "hair", rest=rest)
    # ---------------- arms: collar bone, upper arm, forearm, wrist, five fingers of two joints; and the great sleeves in four lengths
    for s, sd in ((-1, "r"), (1, "l")):
        c = R.bone(f"clav_{sd}", "chest", (1.2 * s, 27.4, 0)); a = R.bone(f"arm_{sd}", c, (3.7 * s, 27.0, 0), (0, 0, -16 * s)); X = 3.7 * s; R.cube(a, (X - 1.3, 21.4, -1.4), (2.6, 6.2, 2.8), "robe"); R.cube(a, (X - 1.6, 23.6, -1.7), (3.2, 1.1, 3.4), "ochre"); R.cube(a, (X - 1.6, 22.4, -1.7), (3.2, 1.1, 3.4), "navy")
        f = R.bone(f"fore_{sd}", a, (X, 21.4, 0), (-24, 0, 0)); R.cube(f, (X - 0.85, 14.6, -0.85), (1.7, 7.2, 1.7), "skin"); R.cube(f, (X - 1.7, 18.6, -1.8), (3.4, 3.4, 3.6), "robe"); R.cube(f, (X - 1.9, 17.4, -2.0), (3.8, 1.3, 4.0), "moss"); R.cube(f, (X - 2.0, 16.4, -2.1), (4.0, 1.1, 4.2), "gold")
        h = R.bone(f"hand_{sd}", f, (X, 14.6, 0)); R.cube(h, (X - 0.65, 12.4, -1.15), (1.3, 2.4, 2.3), "skin")
        for q in range(4): z = -0.95 + 0.62 * q; l = (1.7, 2.0, 1.9, 1.5)[q]; b = R.bone(f"fin{q}_{sd}", h, (X, 12.5, z), (0, 0, 5 * s)); R.cube(b, (X - 0.28, 12.5 - l, z - 0.27), (0.56, l + 0.1, 0.54), "skin"); b2 = R.bone(f"fin{q}b_{sd}", b, (X, 12.5 - l, z), (0, 0, 10 * s)); R.cube(b2, (X - 0.24, 12.5 - 2 * l, z - 0.23), (0.48, l + 0.1, 0.46), "skin"); R.cube(b2, (X - 0.2, 12.5 - 2 * l - 0.9, z - 0.19), (0.4, 1.0, 0.38), "nail")
        b = R.bone(f"thumb_{sd}", h, (X, 13.8, -1.1), (30, 0, 0)); R.cube(b, (X - 0.3, 12.2, -1.4), (0.6, 1.8, 0.6), "skin"); b2 = R.bone(f"thumbb_{sd}", b, (X, 12.2, -1.1), (-14, 0, 0)); R.cube(b2, (X - 0.25, 10.8, -1.35), (0.5, 1.5, 0.5), "skin"); R.cube(b2, (X - 0.2, 10.1, -1.3), (0.4, 0.8, 0.4), "nail")
        par = f                                                             # the sleeve: broad cloth hung under the forearm, banded, its last length white
        for j, (kind, l, d0) in enumerate((("robe", 2.6, 5.4), ("robe", 2.4, 7.2), ("ochre", 1.0, 8.0), ("cuff", 3.4, 8.8))): y = 18.8; z0 = 1.6 + sum((2.6, 2.4, 1.0, 3.4)[:j]); b = R.bone(f"slv{j}_{sd}", par, (X, y, z0)); par = b; R.cube(b, (X - (1.3, 0.95, 0.8, 0.7)[j], y - 3.0 - 0.35 * j, z0 - 0.25), ((2.6, 1.9, 1.6, 1.4)[j], d0 * 0.9, l + 0.5), kind)
    return R
CHAINS = [[f"hair{i}_{j}" for j in range(6)] for i in range(11)] + [[f"ribbon{i}_{j}" for j in range(5)] for i in (0, 1)] + [[f"p2_sash{i}_{j}" for j in range(4)] for i in (0, 1)] + [[f"bead{i}_{j}" for j in range(3)] for i in (0, 1)] + [[f"slv{j}_{s}" for j in range(4)] for s in "lr"] + [[f"p1_tag{k}", f"p1_tag{k}_2"] for k in range(N)]


# ---------------------------------------------------------------- how she moves
def lotus(c, *ks, late=0.04):
    """ks: (t, how far open, ease). The leaves do not all go at once, and every other one goes further: two rings of petals."""
    for k in range(N):
        e = k % 2; d = late * ((k * 5) % 12) / 4; q = [(t + (d if 0 < v < 1.01 else 0), v, r) for t, v, r in ks]
        for pn, w in (("a", 74 if e else 47), ("b", 13 if e else 17), ("c", -26 if e else -16)): c.key(f"st{k}{pn}", *[(t, (w * v, 0, 0), r) for t, v, r in q])
    return c
def arms(c, *ks, late=0.0):
    """ks: t, shoulder (rx, out, twist), elbow, wrist (rx, rz), how closed the fingers are, ease; a third value list for the left if it differs."""
    for sd, s in (("r", -1), ("l", 1)):
        def of(i, f): return [(t + late, f(*(v[1] if sd == "l" and v[1] else v[0])), e) for t, v, e in ks]
        c.key(f"arm_{sd}", *of(0, lambda sh, el, wr, fi: (sh[0], sh[2] * -s, sh[1] * s))); c.key(f"clav_{sd}", *of(0, lambda sh, el, wr, fi: (0, 0, sh[1] * 0.16 * s))); c.key(f"fore_{sd}", *of(0, lambda sh, el, wr, fi: (-el, 0, 0)), late=0.05); c.key(f"hand_{sd}", *of(0, lambda sh, el, wr, fi: (wr[0], 0, wr[1] * -s)), late=0.09)
        for q in range(4): c.key(f"fin{q}_{sd}", *of(0, lambda sh, el, wr, fi: ((q - 1.5) * (1 - fi) * 9, 0, fi * 62 * s)), late=0.10 + 0.02 * q); c.key(f"fin{q}b_{sd}", *of(0, lambda sh, el, wr, fi: (0, 0, fi * 78 * s)), late=0.13 + 0.02 * q)
    return c
HANG = ((-16, -13, 0), 30, (12, 8), 0.28)
def idle(open_=0):
    c = Clip(6.0, True); c.wave("body.p", (0, 0.55, 0), 2); c.wave("body", (1.3, 0, 1.6), 1, (0, 0, 0.2)); c.wave("bell", (1.8, 2.4, 2.4), 1, (0.1, 0.3, 0.35)); c.key("spine", (0, (5, 0, 0))); c.wave("spine", (2.4, 2.5, 1.8), 1, (0.25, 0.1, 0.45)); c.wave("chest", (1.8, 2.0, 1.4), 2, (0.1, 0.2, 0.3)); c.key("neck", (0, (9, 0, 5))); c.wave("neck", (2, 2, 3), 1, (0.4, 0, 0.55))
    c.key("head", (0, (7, 0, 9)), (2.6, (7, 0, 9)), (2.75, (2, 6, -13), "oo"), (4.4, (4, 6, -11)), (4.6, (7, 0, 9), "oo"), (6, (7, 0, 9))); c.wave("jaw", (2.5, 0, 0), 2, 0.2); arms(c, (0, (HANG, ((-26, -20, 6), 44, (20, 4), 0.4)), "io")); c.wave("arm_r", (5, 2, 3), 1, 0.1); c.wave("arm_l", (5, 2, 3), 1, 0.6)
    for sd, p in (("r", 0), ("l", 0.45)):
        c.wave(f"fore_{sd}", (6, 0, 0), 1, p + 0.2)
        for q in range(4): c.wave(f"fin{q}_{sd}", (0, 0, 9), 2, p + q * 0.09); c.wave(f"fin{q}b_{sd}", (0, 0, 12), 2, p + 0.08 + q * 0.09)
    if open_: lotus(c, (0, 1, "l")); [c.wave(f"st{k}a", (2.6, 0, 0), 1, k / N) for k in range(N)]
    return c
def toll(wait=0.0):
    """She throws both arms up, the bell swinging back under her - and brings her palms down on it."""
    late = lambda q: q + wait if q > 0.85 else q; c = Clip(2.4 + wait); key_ = c.key; c.key = lambda ch, *ks, **k: key_(ch, *[(late(a_), *r_) for a_, *r_ in ks], **k); H = 1.0; g = ((-168, 24, 0), 26, (-24, 0), 0.05); hit = ((-6, -30, -10), 20, (-32, 26), 0.0)
    c.key("body.p", (0, (0, 0, 0)), (0.75, (0, 3.6, 0.8), "o"), (0.92, (0, 3.8, 0.8)), (H, (0, -0.6, -0.8), "i"), (1.3, (0, 0.9, 0), "o"), (2.4, (0, 0, 0))); c.key("bell", (0, (0, 0, 0)), (0.8, (22, 0, 5), "io"), (H, (-9, 0, -4), "i"), (1.22, (13, 0, 9), "o"), (1.5, (-9, 0, -7)), (1.8, (6, 0, 4)), (2.1, (-2, 0, -2)), (2.4, (0, 0, 0)))
    c.key("spine", (0, (5, 0, 0)), (0.75, (-20, 0, 0), "o"), (H, (24, 0, 0), "i"), (1.45, (18, 0, 0)), (2.4, (5, 0, 0))); c.key("chest", (0, (0, 0, 0)), (0.8, (-16, 0, 0), "o"), (H + 0.03, (18, 0, 0), "i"), (1.5, (10, 0, 0)), (2.4, (0, 0, 0))); c.key("neck", (0, (9, 0, 5)), (0.75, (-10, 0, 0), "o"), (H + 0.05, (20, 0, 0), "i"), (1.35, (-22, 0, 6), "o"), (1.8, (-18, 0, 0)), (2.4, (9, 0, 5)))
    c.key("head", (0, (7, 0, 9)), (0.8, (-24, 0, 0), "o"), (H + 0.06, (22, 0, 0), "i"), (1.3, (-30, 0, 8), "o"), (1.85, (-24, 0, -4)), (2.4, (7, 0, 9))); c.key("jaw", (0, (0, 0, 0)), (0.9, (6, 0, 0)), (1.15, (6, 0, 0)), (1.32, (34, 0, 0), "o"), (1.85, (30, 0, 0)), (2.3, (0, 0, 0)))
    return arms(c, (0, (HANG, None), "io"), (0.75, (g, None), "o"), (0.9, (g, None), "io"), (H, (hit, None), "i"), (1.45, (hit, None), "io"), (2.4, (HANG, None), "io"))
def bloom(leaves=True):
    """It breaks. The rope goes, and the leaves fall open one after another on their joints; she rises out of the middle of them."""
    c = Clip(3.6); B = 1.45; r = np.random.default_rng(4); clutch = ((-128, 6, 30), 118, (10, 0), 0.7); wide = ((-10, -112, 0), 24, (-34, -10), 0.0); c.key("body.p", (0, (0, 0, 0)), (1.2, (0, -1.4, 0)), (B, (0, -1.8, 0), "i"), (1.9, (0, 5.2, 0), "o"), (2.9, (0, 2.6, 0)), (3.6, (0, 1.2, 0)))
    for ch, a in (("bell", 4.0), ("chest", 3.2), ("head", 4.4)):
        ks = [(0.0, (0, 0, 0), "l")] + [(0.35 + 0.09 * i, tuple(r.uniform(-a, a, 3) * (0.3 + 0.7 * i / 12)), "l") for i in range(13)] + [(1.75, (0, 0, 0), "o")]; c.key(ch, *ks)
    c.key("spine", (0, (5, 0, 0)), (1.2, (26, 0, 0)), (B, (32, 0, 0), "i"), (1.85, (-16, 0, 0), "o"), (2.9, (-9, 0, 0)), (3.6, (2, 0, 0))); c.key("neck", (0, (9, 0, 5)), (1.3, (24, 0, 0)), (1.85, (-22, 0, 0), "o"), (2.9, (-10, 0, 0)), (3.6, (7, 0, 3))); c.key("head", (1.3, (22, 0, 0)), (1.85, (-22, 0, 0), "o"), (2.8, (-10, 0, 0)), (3.6, (4, 0, 5))); c.key("jaw", (1.4, (0, 0, 0)), (1.7, (36, 0, 0), "o"), (2.7, (30, 0, 0)), (3.2, (0, 0, 0)))
    arms(c, (0, (HANG, None), "io"), (0.9, (clutch, None), "io"), (B, (clutch, None), "io"), (1.85, (wide, None), "o"), (2.9, (wide, None), "io"), (3.6, (HANG, None), "io")); return lotus(c, (0, 0, "l"), (B, 0, "l"), (2.05, 1.12, "o"), (2.6, 1, "io")) if leaves else c

# ---------------------------------------------------------------- how she fights. The blow of every clip falls on the tick the script says (WU): what is before it is there to be read
BACK = (HANG, None)
def still(L, loop=False):
    """What she carries herself like when she is about to: the same as at the end of every clip."""
    c = Clip(L, loop); c.key("spine", (0, (5, 0, 0))); c.key("neck", (0, (9, 0, 5))); c.key("head", (0, (7, 0, 9))); return c
def add(c, ch, *ks):
    """Moves told from her own bearing: (t, turn, ease), nothing at either end."""
    return c.key(ch, (0, (0, 0, 0)), *ks, *(() if ks[-1][0] >= c.L else ((c.L, (0, 0, 0)),)))
def walk():
    """The bell swings from side to side and she is carried after it, a tick late."""
    c = still(1.6, True); c.wave("body.p", (0, 0.5, 0), 2); c.wave("body", (0, 5, 0), 1, (0, 0.1, 0)); c.wave("bell", (3, 0, 8), 1, (0.2, 0, 0)); c.key("body", (0, (9, 0, 0))); c.wave("spine", (0, 4, 5), 1, (0, 0.3, 0.42)); c.wave("chest", (2, 3, 3), 1, (0.1, 0.4, 0.5)); c.wave("head", (3, 0, 4), 1, (0, 0, 0.6)); arms(c, (0, (HANG, None), "io")); [c.wave(f"arm_{s}", (12, 0, 4), 1, p) for s, p in (("r", 0.1), ("l", 0.6))]; [c.wave(f"fore_{s}", (10, 0, 0), 1, p) for s, p in (("r", 0.25), ("l", 0.75))]; return c
def sleeve(s, wu, L=1.5):
    """One long swing of the arm: wound up behind the shoulder, held, let go through the whole of her; s: -1 her right."""
    c = still(L); H = wu; tw = 46 * s; wind = ((-62, -104, 0), 62, (24, 0), 0.75); cut = ((-86, -8, 0), 6, (-28, 0), 0.0); past = ((-74, 46, 0), 22, (-10, 0), 0.0)
    g = (lambda a: (HANG, a)) if s > 0 else (lambda a: (a, HANG))
    arms(c, (0, BACK, "io"), (H * 0.62, g(wind), "o"), (H - 0.06, g(wind), "io"), (H + 0.08, g(cut), "i"), (H + 0.26, g(past), "o"), (H + 0.50, g(past), "io"), (L, BACK, "io"))
    add(c, "body", (H * 0.62, (0, -tw * 0.5, 0), "o"), (H - 0.06, (0, -tw * 0.6, 0)), (H + 0.12, (10, tw * 0.7, 0), "i"), (H + 0.5, (6, tw * 0.8, 0), "o")); add(c, "spine", (H * 0.62, (-8, -tw * 0.7, 6 * s), "o"), (H - 0.06, (-10, -tw * 0.8, 7 * s)), (H + 0.10, (16, tw * 0.8, -5 * s), "i"), (H + 0.5, (12, tw * 0.7, 0), "o"))
    add(c, "head", (H * 0.6, (4, tw * 0.8, -12 * s), "o"), (H - 0.05, (4, tw, -12 * s)), (H + 0.14, (8, -tw * 0.5, 6 * s), "i"), (H + 0.5, (0, -tw * 0.4, 0))); add(c, "bell", (H * 0.62, (0, 0, 11 * s), "o"), (H + 0.10, (-8, 0, -14 * s), "i"), (H + 0.4, (4, 0, 8 * s)), (H + 0.7, (0, 0, -4 * s))); add(c, "body.p", (H * 0.6, (0, 0.8, 1.5), "o"), (H + 0.10, (0, -0.6, -4), "i"), (H + 0.5, (0, 0, -3))); return c
def held_toll(): return toll(0.9)
def beckon():
    """Both arms over her shoulder, as one who hauls a rope; she leans out of the way of it and flings them down the line."""
    c = still(2.2); H = 1.1; pull = ((-150, -20, 0), 74, (20, 0), 0.9); fling = ((-84, 6, 0), 4, (-20, 0), 0.0); arms(c, (0, BACK, "io"), (0.45, (((-96, 8, 0), 10, (0, 0), 0.0), None), "o"), (0.95, (pull, None), "io"), (H, (fling, None), "i"), (1.5, (fling, None), "io"), (2.2, BACK, "io"))
    add(c, "spine", (0.45, (14, 0, 0), "o"), (0.95, (-26, -14, 0)), (H + 0.02, (24, 8, 0), "i"), (1.5, (18, 6, 0))); add(c, "body", (0.45, (4, 0, 0)), (0.95, (-10, 0, 10)), (H, (12, 0, 8), "i"), (1.5, (8, 0, 4))); add(c, "neck", (0.95, (-18, 0, 0)), (H + 0.05, (6, 0, 0), "i"), (1.5, (0, 0, 0))); add(c, "bell", (0.95, (14, 0, 0)), (H + 0.1, (-14, 0, 0), "i"), (1.45, (8, 0, 0)), (1.75, (-4, 0, 0))); add(c, "jaw", (0.9, (0, 0, 0)), (H, (30, 0, 0), "i"), (1.5, (24, 0, 0)), (1.8, (0, 0, 0))); return c
def scatter():
    """The papers go up out of her sleeves; her hands stay up and call them down, one beat after another."""
    c = still(3.0); up = ((-158, -26, 0), 14, (-20, 0), 0.0); lo = ((-138, -30, 0), 34, (14, 0), 0.5); q = [(0.35, (((-30, 22, 0), 88, (30, 0), 0.9), None), "o"), (0.6, (up, None), "o")]
    for k in range(4): q += [(0.72 + 0.45 * k, (up, None), "io"), (0.86 + 0.45 * k, (lo, None), "i"), (1.05 + 0.45 * k, (up, None), "o")]
    arms(c, (0, BACK, "io"), *q, (3.0, BACK, "io")); add(c, "spine", (0.35, (20, 0, 0)), (0.6, (-16, 0, 0), "o"), (2.4, (-14, 0, 0))); add(c, "neck", (0.35, (14, 0, 0)), (0.6, (-26, 0, -4), "o"), (2.4, (-24, 0, -4))); add(c, "body.p", (0.35, (0, -1, 0)), (0.6, (0, 2.6, 0), "o"), (2.4, (0, 2.2, 0))); add(c, "bell", (0.35, (6, 0, 0)), (0.7, (-9, 0, 5), "o"), (1.2, (6, 0, -5)), (1.7, (-5, 0, 5)), (2.2, (4, 0, -4))); return c
def clutch():
    """She opens her arms to someone she knows, and is on them; what she holds she draws to her brow."""
    c = still(2.8); H = 1.2; wide = ((-58, -74, 0), 34, (-26, 0), 0.12); shut = ((-78, 26, 0), 46, (20, 0), 0.7); near = ((-96, 30, 0), 92, (26, 0), 0.95); arms(c, (0, BACK, "io"), (0.6, (wide, None), "o"), (H - 0.1, (wide, None), "io"), (H + 0.12, (shut, None), "i"), (1.7, (near, None), "io"), (2.3, (near, None), "io"), (2.8, BACK, "io"))
    add(c, "body", (0.6, (-8, 0, 0)), (H - 0.1, (-14, 0, 0)), (H + 0.1, (26, 0, 0), "i"), (1.7, (10, 0, 0)), (2.3, (4, 0, 0))); add(c, "spine", (0.6, (-14, 0, 0)), (H - 0.1, (-18, 0, 0)), (H + 0.1, (26, 0, 0), "i"), (1.7, (10, 0, 0)), (2.3, (12, 0, 0))); add(c, "head", (0.7, (-6, 0, -26)), (H - 0.1, (-6, 0, -30)), (H + 0.1, (-26, 0, 0), "i"), (1.7, (22, 0, 10)), (2.3, (24, 0, 10))); add(c, "jaw", (H, (0, 0, 0)), (H + 0.1, (34, 0, 0), "i"), (1.6, (4, 0, 0)), (2.3, (0, 0, 0))); add(c, "bell", (H - 0.1, (14, 0, 0)), (H + 0.15, (-18, 0, 0), "i"), (1.7, (6, 0, 0)), (2.1, (-4, 0, 0))); return c
def ram():
    """The bell is swung back under her till its mouth looks at you, stands there longer than it should - and comes."""
    c = still(2.4); H = 1.2; brace = ((-20, -58, 0), 24, (-34, 0), 0.1); arms(c, (0, BACK, "io"), (0.7, (brace, None), "o"), (H, (brace, None), "io"), (H + 0.12, (((28, -46, 0), 12, (-20, 0), 0.0), None), "i"), (1.8, (brace, None), "io"), (2.4, BACK, "io"))
    add(c, "bell", (0.5, (-26, 0, 0)), (0.85, (48, 0, 0), "io"), (H - 0.06, (56, 0, 0)), (H + 0.14, (-52, 0, 0), "i"), (H + 0.38, (-60, 0, 0), "o"), (1.95, (18, 0, 0)), (2.2, (-7, 0, 0))); add(c, "body", (0.5, (8, 0, 0)), (0.85, (-20, 0, 0)), (H - 0.06, (-24, 0, 0)), (H + 0.14, (18, 0, 0), "i"), (1.7, (10, 0, 0))); add(c, "body.p", (0.85, (0, 1.6, 4)), (H - 0.06, (0, 2.0, 5)), (H + 0.12, (0, 1.4, -5), "i"), (1.7, (0, 0.4, -2)))
    add(c, "spine", (0.85, (24, 0, 0)), (H, (28, 0, 0)), (H + 0.14, (-22, 0, 0), "i"), (1.8, (10, 0, 0))); add(c, "head", (0.85, (-8, 0, -14)), (H, (-8, 0, -14)), (H + 0.14, (-14, 0, 0), "i"), (1.8, (0, 0, 0))); return c
def whirl():
    """She winds herself like a top, and lets go: sleeves, ropes and papers all stand out."""
    c = still(1.7); H = 0.55; wrap = ((-50, 50, 0), 96, (10, 0), 0.8); out = ((-20, -92, 0), 6, (-10, 0), 0.0); arms(c, (0, BACK, "io"), (0.4, (wrap, None), "o"), (H - 0.05, (wrap, None), "io"), (H + 0.12, (out, None), "o"), (1.05, (out, None), "io"), (1.7, BACK, "io"))
    c.key("body", (0, (0, 0, 0)), (0.4, (0, -58, 0), "o"), (H - 0.05, (0, -64, 0)), (H + 0.20, (0, 180, 0), "i"), (1.05, (0, 360, 0), "o"), (1.7, (0, 360, 0))); add(c, "body.p", (0.4, (0, -1.6, 0)), (H + 0.15, (0, 2.0, 0), "o"), (1.05, (0, 1, 0))); add(c, "spine", (0.4, (12, -22, 0)), (H + 0.2, (-6, 14, 0), "i"), (1.05, (0, 0, 0))); return c
def snap():
    """(when it is open) The leaves shut over her like a bud. A breath. They burst."""
    c = still(2.4); H = 1.3; hug = ((-70, 44, 0), 118, (20, 0), 0.9); wide = ((-24, -108, 0), 14, (-30, 0), 0.0); arms(c, (0, BACK, "io"), (0.55, (hug, None), "io"), (H, (hug, None), "io"), (H + 0.12, (wide, None), "o"), (1.8, (wide, None), "io"), (2.4, BACK, "io"))
    [add(c, q, (0.55, (0, -8, 0)), (H - 0.1, (0, -10, 0)), (H + 0.1, (0, 1.5, 0), "o"), (1.8, (0, 0.6, 0))) for q in ("waist.p", "heart.p")]; add(c, "spine", (0.55, (28, 0, 0)), (H, (36, 0, 0)), (H + 0.12, (-20, 0, 0), "o"), (1.8, (-12, 0, 0))); add(c, "neck", (0.55, (24, 0, 0)), (H, (28, 0, 0)), (H + 0.12, (-24, 0, 0), "o"), (1.8, (-14, 0, 0))); add(c, "jaw", (H, (0, 0, 0)), (H + 0.12, (34, 0, 0), "o"), (1.7, (24, 0, 0)), (2.0, (0, 0, 0))); r = np.random.default_rng(2); c.key("bell", (0, (0, 0, 0)), (0.7, (0, 0, 0)), *[(0.75 + 0.07 * i, tuple(r.uniform(-1, 1, 3) * (1 + i * 0.5)), "l") for i in range(8)], (H + 0.05, (0, 0, 0)), (2.4, (0, 0, 0)))
    return lotus(c, (0, 0, "l"), (0.5, -0.97, "io"), (H, -1.0, "l"), (H + 0.16, 0.16, "o"), (H + 0.45, 0, "io"))      # (told from the open leaves: -1 is shut)
def call():
    """The last of her: she rises to the mouth of the great bell, and with each toll of it is thrown."""
    c = still(7.4); up = ((-164, -22, 0), 10, (-24, 0), 0.0); hit = ((-150, -60, 0), 40, (20, 0), 0.6); q = [(1.3, (up, None), "o")]; sp = [(1.3, (-18, 0, 0), "o")]; bp = [(1.3, (0, 9, 0), "io")]; hd = [(1.3, (-34, 0, 0), "o")]
    for k, h in enumerate((1.8, 2.9, 4.0, 5.1)): g = 1 if k % 2 else -1; q += [(h - 0.1, (up, None), "io"), (h + 0.08, (hit, None), "i"), (h + 0.6, (up, None), "io")]; sp += [(h - 0.05, (-20, 0, 0), "io"), (h + 0.10, (16, 0, 14 * g), "i"), (h + 0.6, (-18, 0, 0), "io")]; hd += [(h - 0.05, (-34, 0, 0), "io"), (h + 0.12, (-6, 0, 24 * g), "i"), (h + 0.6, (-34, 0, 0), "io")]; bp += [(h, (0, 9.6, 0), "io"), (h + 0.12, (0, 7.2, 0), "i"), (h + 0.5, (0, 9, 0), "io")]
    arms(c, (0, BACK, "io"), *q, (6.2, (((-10, -30, 0), 20, (-30, 0), 0.1), None), "io"), (7.4, BACK, "io")); add(c, "spine", *sp, (6.2, (34, 0, 0))); add(c, "head", *hd, (6.2, (24, 0, 0))); add(c, "body.p", *bp, (6.0, (0, -1, 0), "i"), (6.8, (0, -0.6, 0))); add(c, "jaw", (1.3, (22, 0, 0)), (5.6, (26, 0, 0)), (6.2, (4, 0, 0))); return c
def loose(c, t0, t1):
    """Her hair falls forward over her face, straight down."""
    for i in range(11): [add(c, f"hair{i}_{j}", (t0, (0, 0, 0)), (t1, (a * 1.12, 0, 0), "i"), (t1 + 0.35, (a * 0.92, 0, 0)), (c.L, (a, 0, 0))) for j, a in enumerate((-46, -14, -8, -4, 4, 4))]
def down():
    """Her stance is gone: she hangs over the brink of the bell by the waist, and it rolls under her. (Held for as long as it lasts.)"""
    c = still(4.0); limp = ((-104, -6, 0), 14, (24, 0), 0.2); arms(c, (0, BACK, "io"), (0.16, (((-40, -70, 0), 20, (-40, 0), 0.0), None), "o"), (0.55, (limp, None), "io"), (4.0, (limp, None), "io")); add(c, "spine", (0.14, (-28, 0, 10), "o"), (0.55, (62, 0, 8), "i"), (0.7, (54, 0, 8)), (4.0, (58, 0, 7))); add(c, "chest", (0.14, (-10, 0, 0)), (0.6, (26, 0, 0), "i"), (2.2, (20, 0, 0)), (4.0, (24, 0, 0))); add(c, "head", (0.14, (-24, 0, 20), "o"), (0.62, (30, 0, -12), "i"), (4.0, (26, 0, -12)))
    add(c, "bell", (0.14, (-20, 0, -10), "o"), (0.55, (15, 0, 12), "i"), (1.2, (11, 0, 5)), (2.0, (14, 0, 11)), (3.0, (11, 0, 6)), (4.0, (13, 0, 9))); add(c, "body.p", (0.14, (0, 1.5, 3), "o"), (0.5, (0, -0.8, 0), "i"), (4.0, (0, -0.8, 0))); loose(c, 0.25, 0.7); return c
def death():
    """She looks up, as at someone calling; and folds, and the bell with nobody in it settles."""
    c = still(3.0); out = ((-86, -12, 0), 10, (-10, 0), 0.0); limp = ((-60, 0, 0), 30, (30, 0), 0.4); arms(c, (0, BACK, "io"), (0.9, (out, HANG), "io"), (1.5, (out, HANG), "io"), (2.3, (limp, None), "i"), (3.0, (limp, None), "io")); add(c, "neck", (0.8, (-30, 0, 0)), (1.5, (-34, 0, 0)), (2.3, (20, 0, 0), "i"), (3.0, (24, 0, 0))); add(c, "spine", (0.8, (-10, 0, 0)), (1.5, (-12, 0, 0)), (2.4, (70, 0, 12), "i"), (3.0, (66, 0, 12))); [add(c, q, (1.5, (0, 0.8, 0)), (2.4, (0, -7, 0), "i"), (3.0, (0, -7, 0))) for q in ("waist.p", "heart.p")]; loose(c, 1.7, 2.5); add(c, "bell", (1.5, (0, 0, 0)), (2.2, (0, 0, 16), "io"), (2.5, (0, 0, -7)), (2.75, (0, 0, 3)), (3.0, (0, 0, 0))); return c
def unfold():
    c = Clip(3.6); return lotus(c, (0, 0, "l"), (1.45, 0, "l"), (2.05, 1.12, "o"), (2.6, 1, "io"))
def breathe():
    c = Clip(6.0, True); lotus(c, (0, 1, "l")); [c.wave(f"st{k}a", (2.6, 0, 0), 1, k / N) for k in range(N)]; return c
# state of the body -> its clip; and the tick its blow falls on (arcania/add/bp/scripts/boss2_defs_05.js keeps the same)
CLIPS = {"idle": idle, "walk": walk, "glide": walk, "strike": lambda: sleeve(-1, 0.75), "strike2": lambda: sleeve(1, 0.5), "slam": toll, "slam2": held_toll, "cast": scatter, "log": beckon, "reach": clutch, "ram": ram, "spin": whirl, "snap": snap, "roar": call, "enrage": lambda: bloom(False), "down": down, "death": death, "unfold": unfold, "breathe": breathe}
HOLD = {"down", "death", "unfold", "roar", "reach", "enrage"}
WU = {"strike": 15, "strike2": 10, "slam": 20, "slam2": 38, "log": 22, "reach": 24, "ram": 24, "spin": 11, "snap": 26}
def write(rp, bp):
    """In place of the old one, in the Line Age packs."""
    save = lambda o, *p: json.dump(o, open(os.path.join(*p), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); load = lambda *p: json.load(open(os.path.join(*p), encoding="utf-8")); K_ = "db_temple"; R = model(); chains = [ch for ch in CHAINS]; an = {}
    save(R.build("geometry.rpg." + K_, os.path.join(rp, "textures", "entity", "dboss", K_ + ".png"), (14, 9)), rp, "models", "entity", K_ + ".geo.json")
    for n, f in CLIPS.items():
        c = f(); c = c if n in ("unfold", "breathe") else c.sway(R, chains); j = c.json(1.8)
        if n in HOLD: j["loop"] = "hold_on_last_frame"
        an[f"animation.rpg.{K_}.{n}"] = j
    save({"format_version": "1.8.0", "animations": an}, rp, "animations", K_ + ".animation.json"); e = load(rp, "entity", K_ + ".entity.json"); d = e["minecraft:client_entity"]["description"]; bar = d["animations"]["rpg_hpbar"]
    d["animations"] = {**{n: f"animation.rpg.{K_}.{n}" for n in CLIPS}, "act": f"controller.animation.rpg.{K_}.act", "leaves": f"controller.animation.rpg.{K_}.leaves", "rpg_hpbar": bar}; s = d["scripts"]; s["animate"] = ["act", "leaves", "rpg_hpbar"]; ph = "query.property('rpg:phase')"
    s["initialize"] = [x for x in s.get("initialize", [])] + [f"variable.broken = {ph} == 1 ? 9 : 0;"]; s["pre_animation"] = s.get("pre_animation", []) + [f"variable.broken = {ph} == 1 ? variable.broken + math.min(query.delta_time, 0.1) : 0;"]
    d["render_controllers"] = [f"controller.render.rpg.{K_}"] + [x for x in d["render_controllers"] if x != "controller.render.rpg_dboss"]; save(e, rp, "entity", K_ + ".entity.json")
    save({"format_version": "1.8.0", "render_controllers": {f"controller.render.rpg.{K_}": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], "part_visibility": [{"*": True}, {"p1_*": "variable.broken < 1.45"}, {"p2_*": "variable.broken >= 1.45"}]}}}, rp, "render_controllers", K_ + ".render_controllers.json")
    P = "query.property('rpg:attack_state')"; acts = [n for n in CLIPS if n not in ("idle", "walk", "death", "unfold", "breathe")]; off = f"{P} == 'idle'"; st = {"idle": {"animations": ["idle"], "blend_transition": 0.22, "transitions": [{"dead": "!query.is_alive"}] + [{n: f"{P} == '{n}'"} for n in acts] + [{"walk": "query.modified_move_speed > 0.05"}]}, "walk": {"animations": ["walk"], "blend_transition": 0.22, "transitions": [{"dead": "!query.is_alive"}] + [{n: f"{P} == '{n}'"} for n in acts] + [{"idle": "query.modified_move_speed <= 0.05"}]}, "dead": {"animations": ["death"]}}
    for n in acts: st[n] = {"animations": [n], "blend_transition": 0.12, "transitions": [{"dead": "!query.is_alive"}, {"idle": off}] + [{m: f"{P} == '{m}'"} for m in acts if m != n]}
    save({"format_version": "1.10.0", "animation_controllers": {f"controller.animation.rpg.{K_}.act": {"initial_state": "idle", "states": st}, f"controller.animation.rpg.{K_}.leaves": {"initial_state": "shut", "states": {"shut": {"transitions": [{"open": "variable.broken > 3.4"}, {"opening": "variable.broken > 0"}]}, "opening": {"animations": ["unfold"], "transitions": [{"shut": "variable.broken <= 0"}, {"open": "variable.broken > 3.6"}], "blend_transition": 0.3}, "open": {"animations": ["breathe"], "transitions": [{"shut": "variable.broken <= 0"}]}}}}}, rp, "animation_controllers", K_ + ".animation_controllers.json")
    b = load(bp, "entities", K_ + ".json"); q = b["minecraft:entity"]; q["description"]["properties"]["rpg:attack_state"]["values"] = ["idle"] + acts; q["components"]["minecraft:collision_box"] = {"width": 1.7, "height": 3.9}; save(b, bp, "entities", K_ + ".json"); return len(R.bones), R.count, len(CLIPS)
if __name__ == "__main__":
    import geoview as G
    out = sys.argv[1]; R = model(); g = R.build("geometry.rpg.db_temple", out + "/hr.png", (14, 9))["minecraft:geometry"][0]; print(len(R.bones), "bones", R.count, "cubes", round(R.used, 2), "of the texture"); im = Image.open(out + "/hr.png")
    def pic(c, t, p2=False, yaw=28, pitch=8, size=(520, 720), scale=11, centre=(0, 25, 0)):
        p = c.pose(t); pos = p.pop("pos", {}); hide = [b for b in R.bones if b.startswith("p1_" if p2 else "p2_")]; P, U, L = G.quads(g, p, pos, hide); return G.shot(P, U, L, im, (512, 512), yaw=yaw, pitch=pitch, size=size, scale=scale, centre=centre)
    I = idle().sway(R, CHAINS); To = toll().sway(R, CHAINS); Bl = bloom().sway(R, CHAINS); J = idle(1).sway(R, CHAINS)
    G.cells([pic(I, 1.0, size=(470, 640), centre=(0, 27, 0)), pic(I, 3.4, yaw=0, pitch=4, size=(470, 640), centre=(0, 27, 0)), pic(I, 5, yaw=205, pitch=14, size=(470, 640), centre=(0, 27, 0))], 3).save(out + "/hr_bell.png")
    G.cells([pic(J, 1.0, True, size=(705, 640), centre=(0, 25, 0)), pic(J, 5, True, 320, 32, size=(705, 640), centre=(0, 25, 0))], 2).save(out + "/hr_lotus.png")
    fr = [pic(To, t, yaw=32, size=(480, 560), scale=8.4, centre=(0, 27, 0)) for t in np.arange(0, 2.4, 1 / 15)] + [pic(Bl, t, t > 1.47, yaw=32, pitch=14, size=(480, 560), scale=8.4, centre=(0, 27, 0)) for t in np.arange(0, 3.6, 1 / 15)]; fr[0].save(out + "/hongryeon.gif", save_all=True, append_images=fr[1:], duration=66, loop=0)
    G.cells([fr[int(t * 15)] for t in (0.4, 0.8, 1.07, 1.4)] + [fr[36 + int(t * 15)] for t in (1.35, 1.6, 1.9, 3.3)], 4).save(out + "/hr_moves.png")
