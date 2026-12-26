"""What the One Blow (일격; tools/tigerblow3d.py, BP/scripts/tiger.js oneBlow) is struck in, and what it does, in the round. Ink, and the white of the paper; no other colour.

  bw:blow_night    a night of ink over the field and on the ground of it, so that the White Tiger is the one white thing there; when the ground is split it is split along the same line, and its halves fall away to either side
  bw:blow_ground   the ground gone in under the paw, in the shape of the paw; the earth thrown up about it, a wave of it going out on every side; and one crack, running

Space here: blocks, x to the wielder's right, y up, z ahead; the origin is where the paw comes down.
    python3 tools/blow3d.py RP BP"""
import json, math, os, random, sys
import numpy as np
from PIL import Image
import skysea3d as K
from qiart import fbm, noise
V = lambda *a: np.array(a, float); ss = K.ss; TAU = 2 * math.pi; U = K.U; TW, TH = 1024, 512
PAPER, WARM, WASH, DEEP, SLATE, NAVY, INK, BLACK = ((255, 253, 246), (236, 232, 220), (196, 205, 212), (140, 156, 174), (84, 98, 122), (44, 52, 80), (24, 27, 48), (11, 11, 22))
def grid(w, h): y, x = np.mgrid[0:h, 0:w].astype(float); return x, y
def tones(q, cols): return np.array(cols, float)[np.clip((np.clip(q, 0, 0.9999) * len(cols)).astype(int), 0, len(cols) - 1)]
def ramp(q, a, b, steps): q = np.floor(np.clip(q, 0, 0.9999) * steps) / (steps - 1); return np.array(a, float) * (1 - q[..., None]) + np.array(b, float) * q[..., None]

# ---------------------------------------------------------------- the night
NIGHT = dict(come=0.75, split=0.42, life=1.7)                            # (s: how long it takes to close; s after the blow that it is split)
R0, MID = 46.0, -4.0
def night_picture():
    """0-300 the sky of one half: across it, from behind the wielder (0) to ahead of them (1024); down it, from straight overhead to the ground. 304-500 the ground, out from the middle."""
    o = np.zeros((TH, TW, 4)); o[..., 3] = 255; x, y = grid(TW, 300); q = y / 300; n = fbm(x * 0.006, y * 0.035, 3, 4); g = fbm(x * 0.004 + 3, y * 0.5, 5, 3)
    c = ramp(np.clip((q - 0.45) / 0.55, 0, 1) ** 1.6 + 0.10 * (n - 0.5), (10, 10, 24), (58, 68, 100), 9); c *= (1 + (g - 0.5) * 0.16)[..., None]; o[:300, :, :3] = c
    x, y = grid(TW, 196); q = y / 196; n = fbm(x * 0.02, y * 0.03, 8, 4); c = ramp(np.clip(1 - q * 1.25, 0, 1) ** 1.2 * 0.8 + 0.22 * (n - 0.5), (13, 13, 27), (52, 58, 84), 7); g = np.abs(fbm(x * 0.012, y * 0.012, 9, 4) - 0.5) < 0.012; c[g] = (30, 32, 54); o[304:500, :, :3] = c; return np.clip(o, 0, 255).astype(np.uint8)
def night():
    M = K.Mesh(); T = np.arange(0, 6.0, 1 / 30); NA, NE = 9, 6; els = [-3, 9, 22, 37, 54, 72, 90]
    for sg, nm in ((1, "R"), (-1, "L")):
        b = M.bone(f"sky{nm}", None, (0, 0, MID))
        def at(i, j): a, e = math.radians(180 - 180 * i / NA), math.radians(els[j]); return V(sg * R0 * math.cos(e) * math.sin(a), R0 * math.sin(e), MID + R0 * math.cos(e) * math.cos(a))
        for i in range(NA):
            for j in range(NE): u = lambda k: 2 + 1020 * k / NA; v = lambda e: 298 - 296 * (els[e] + 3) / 93; M.plate(b, [at(i, j + 1), at(i + 1, j + 1), at(i + 1, j), at(i, j)], (u(i), v(j + 1), u(i + 1), v(j)), thick=0.2, lap=1.06, wide=1.30)
        f = M.bone(f"floor{nm}", None, (0, 0, MID)); rr = [0, 7, 16, 28, R0]
        for i in range(8):
            for j in range(4):
                p = lambda k, m: V(sg * rr[m] * math.sin(math.pi * (1 - k / 8)), 0.03, MID + rr[m] * math.cos(math.pi * (1 - k / 8))); u = lambda k: 2 + 1020 * k / 8; v = lambda m: 306 + 192 * rr[m] / R0
                M.plate(f, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], (u(i), v(j), u(i + 1), v(j + 1)), thick=0.02, lap=1.02, wide=(1.0 if j else 1.9) + (0.45 if j == 1 else 0.25))
    return M, T, {}

# ---------------------------------------------------------------- the ground
def ground_picture():
    """0-170 the wave of earth, its crest uppermost; 176-300 the broken edge of the ground, its torn side uppermost; 306-370 the black under it; 376-506 clods and streaks"""
    o = np.zeros((TH, TW, 4)); w, h = TW, 170; x, y = grid(w, h); q = y / h; cx, cy = np.cos(x / w * TAU) * w / TAU, np.sin(x / w * TAU) * w / TAU
    n = fbm(cx * 0.05, cy * 0.05 + y * 0.012, 6, 4); f = fbm(cx * 0.16 + 9, cy * 0.16 + y * 0.004, 7, 3); c = tones(0.30 + 0.75 * q + 0.55 * (n - 0.5), (WASH, DEEP, SLATE, NAVY, NAVY, INK, INK, (17, 18, 36))); k = np.abs(f * 9 - np.round(f * 9)) < 0.07; c[k] = (14, 14, 28); lip = q < 0.035 + 0.06 * noise(cx * 0.2, cy * 0.2, 8); c[lip] = PAPER; o[:h, :, :3] = c; o[:h, :, 3] = 255
    h = 124; x, y = grid(w, h); q = y / h; tear = 0.05 + 0.24 * fbm(x * 0.05, x * 0, 11, 3) + 0.10 * noise(x * 0.17, x * 0, 12); m = (q - tear) / (1 - tear); st = fbm(x * 0.09, y * 0.02, 13, 3); c = tones(m + 0.40 * (st - 0.5), (PAPER, PAPER, WARM, WASH, DEEP, SLATE, NAVY, INK, INK)); f = np.abs(st * 8 - np.round(st * 8)) < 0.05; c[f & (m > 0.12)] = INK; o[176:300, :, :3] = c; o[176:300, :, 3] = 255 * (m > 0)
    x, y = grid(w, 64); n = fbm(x * 0.02, y * 0.05, 14, 4); o[306:370, :, :3] = np.where((n > 0.62)[..., None], (22, 22, 40), BLACK); o[306:370, :, 3] = 255
    x, y = grid(w, 130); n = fbm(x * 0.04, y * 0.04, 15, 3); o[376:506, :, :3] = tones(n * 1.3 - 0.15, (PAPER, WARM, WASH, DEEP, SLATE, NAVY, INK)); o[376:506, :, 3] = 255; return np.clip(o, 0, 255).astype(np.uint8)
RUN = 32.0                                                              # (blocks the crack goes)
def crack_line(s): return V(0.5 + 1.5 * math.sin(s * 7.0) * s + 0.75 * math.sin(s * 19 + 1), 0, 2.6 + RUN * s)
def crack_wide(s): return 3.1 * (1 - s) ** 0.55 * (0.86 + 0.22 * math.sin(s * 26)) + 0.10
def ground():
    M = K.Mesh(); r = random.Random(5); T = np.arange(0, 3.2, 1 / 30); A = {}; z1 = np.zeros_like(T)
    # ---- the print of the paw: a great pad and four toes gone in, the ground broken up about each
    pads = [((0.0, -0.9), (2.9, 2.2), 0.0, 14)] + [((x, z), (1.15, 1.6), a, 9) for x, z, a in ((-3.15, 1.5, -24), (-1.15, 2.9, -7), (1.15, 2.9, 7), (3.15, 1.5, 24))]
    for i, ((cx, cz), (rx, rz), tw, n) in enumerate(pads):
        b = M.bone(f"pad{i}", None, (cx, 0, cz)); a0 = math.radians(tw); rim = lambda a, k=1.0, y=0.0: V(cx + (rx * k * math.cos(a) * math.cos(a0) + rz * k * math.sin(a) * math.sin(a0)), y, cz + (-rx * k * math.cos(a) * math.sin(a0) + rz * k * math.sin(a) * math.cos(a0)))
        for k in range(n):
            a, c = TAU * k / n, TAU * (k + 1) / n; u = r.randrange(0, 900); M.plate(b, [V(cx, 0.09, cz), V(cx, 0.09, cz), rim(c, 1.02, 0.09), rim(a, 1.02, 0.09)], (u, 308, u + 60, 368), thick=0.02, lap=1.02); hh = r.uniform(0.35, 0.75) * (1.25 if i == 0 else 0.9); t = r.uniform(-0.05, 0.05)
            M.plate(b, [rim(a - t, 1.42, hh), rim(c + t, 1.42, hh), rim(c + 0.03, 0.99, 0.0), rim(a - 0.03, 0.99, 0.0)], (u, 178, u + 90, 298), thick=0.16, lap=1.04); M.plate(b, [rim(a - t, 1.42, hh), rim(c + t, 1.42, hh), rim(c, 1.95, 0.0), rim(a, 1.95, 0.0)], (u, 190, u + 90, 298), thick=0.1, lap=1.05)
        on = np.clip((T + 0.034) / 0.07, 0, 1); A[b] = {"scale": np.stack([0.75 + 0.25 * on, on + 0.18 * np.sin(np.pi * np.clip(T / 0.22, 0, 1)), 0.75 + 0.25 * on], 1)}
    # ---- the ground about it: gone down as a bowl does, and what was the ground there heaved up on edge all round, slab against slab, each as it broke
    for w_, (n, ri, rm, ro, hh, t0) in enumerate(((15, 4.4, 6.6, 10.4, 1.9, 0.0), (19, 7.6, 10.4, 14.8, 1.25, 0.05))):
        cut = [math.pi / 2 + TAU * (k + r.uniform(-0.22, 0.22)) / n for k in range(n)]; cut.append(cut[0] + TAU)
        for k in range(n):
            a, c = cut[k], cut[k + 1]; md = (a + c) / 2
            if abs(math.remainder(md - math.pi / 2, TAU)) < (0.26 if w_ == 0 else 0.17): continue      # (there the crack goes out)
            e = lambda q, rr, y: V(rr * math.cos(q), y, rr * math.sin(q)); b = M.bone(f"slab{w_}_{k}", None, tuple(e(md, rm, 0))); h = hh * r.uniform(0.65, 1.35); lean = r.uniform(-0.22, 0.22) * h; r1 = rm * r.uniform(0.93, 1.07); u = r.randrange(0, 860); ww = (c - a) * rm * 14; A0, C0 = h + lean, h - lean
            # its broken face, to the paw: a wall, white where it tore; its top, the ground as it was, sloping away
            m1 = lambda q, y: e(q, ri + (r1 - ri) * 0.62, y * 0.34); M.plate(b, [e(a, r1, A0), e(c, r1, C0), m1(c, C0), m1(a, A0)], (u, 178, u + ww, 244), thick=0.30, lap=1.03, wide=1.0); M.plate(b, [m1(a, A0), m1(c, C0), e(c, ri, 0.02), e(a, ri, 0.02)], (u, 244, u + ww, 299), thick=0.2, lap=1.05, wide=1.12)
            m2 = lambda q, y: e(q, r1 + (ro - r1) * 0.42, y * 0.50); M.plate(b, [e(a, r1, A0), e(c, r1, C0), m2(c, C0), m2(a, A0)], (u, 4, u + ww, 84), thick=0.34, lap=1.02, wide=1.0); M.plate(b, [m2(a, A0), m2(c, C0), e(c, ro, -0.05), e(a, ro, -0.05)], (u, 84, u + ww, 168), thick=0.2, lap=1.04, wide=1.10)
            t1 = t0 + r.uniform(0, 0.03); q = np.clip((T - t1 + 0.034) / 0.09, 0, 1); bob = np.sin(np.pi * np.clip((T - t1) / 0.30, 0, 1)) * r.uniform(0.25, 0.7); d = e(md, 1, 0); push = (0.35 * (q - 1) * 6 + 0.5 * bob); A[b] = {"scale": np.stack([0.8 + 0.2 * q, q * (1 + bob * 0.5) + 0.001, 0.8 + 0.2 * q], 1), "position": np.stack([d[0] * push * 0.5, bob * 0.5 - 0.0 * T, -d[2] * push * 0.5], 1) * U}
    # ---- lesser cracks, out through the slabs
    for k, a in enumerate((0.12, 0.95, 2.25, 3.05, 3.8, 4.7, 5.5)):
        L = r.uniform(9, 15); b = M.bone(f"split{k}", None, (0, 0, 0)); pt = [V(math.cos(a + 0.10 * math.sin(j * 2.3 + k)) * (12.0 + L * j / 6), 0.09, math.sin(a + 0.10 * math.sin(j * 2.3 + k)) * (12.0 + L * j / 6)) for j in range(7)]; sd = V(-math.sin(a), 0, math.cos(a))
        for j in range(6): w0, w1 = 0.42 * (1 - j / 6) + 0.03, 0.42 * (1 - (j + 1) / 6) + 0.03; u = r.randrange(0, 900); M.plate(b, [pt[j] - sd * w0, pt[j] + sd * w0, pt[j + 1] + sd * w1, pt[j + 1] - sd * w1], (u, 180, u + 10, 190), thick=0.02, lap=1.10)
        q = np.clip((T - 0.05) / 0.16, 0, 1); A[b] = {"scale": np.stack([0.001 + q, 0 * T + 1, 0.001 + q], 1)}
    # ---- the crack: black, its edges heaved up in slabs, running away from the paw
    J = 30
    for g in range(10):
        sm = (g + 0.5) / 10; pm = crack_line(sm); b = M.bone(f"crack{g}", None, (pm[0], 0, pm[2])); t0 = 0.05 + 0.36 * sm; q = np.clip((T - t0 + 0.034) / 0.12, 0, 1); A[b] = {"scale": np.stack([0.15 + 0.85 * q, q + 0.45 * np.sin(np.pi * np.clip((T - t0) / 0.28, 0, 1)), 0 * T + 1], 1) * (T >= t0 - 0.034)[:, None]}
        for j in range(3 * g, 3 * g + 3):
            s0, s1 = j / J, (j + 1) / J; p, c = crack_line(s0), crack_line(s1); wa, wc = crack_wide(s0) / 2, crack_wide(s1) / 2; X = V(1, 0, 0); u = r.randrange(0, 930); M.plate(b, [p - X * wa + V(0, 0.10, 0), p + X * wa + V(0, 0.10, 0), c + X * wc + V(0, 0.10, 0), c - X * wc + V(0, 0.10, 0)], (u, 308, u + 60, 368), thick=0.02, lap=1.04)
            for sd in (1, -1):
                h = r.uniform(0.55, 1.25) * (0.5 + wa); h2 = h * r.uniform(0.75, 1.2); o_ = r.uniform(0.35, 0.8) * wa + 0.15; sk = r.uniform(-0.25, 0.25); a_ = lambda pt, w0, d, y: V(pt[0] + sd * (w0 + d), y, pt[2]); top0, top1 = a_(p, wa, o_, h) + V(0, 0, sk), a_(c, wc, o_, h2) + V(0, 0, sk)
                M.plate(b, [top0, top1, a_(c, wc, 0, 0), a_(p, wa, 0, 0)], (u, 178, u + 80, 298), thick=0.18, lap=1.05); M.plate(b, [top0, top1, a_(c, wc, o_ * 3.0 + 0.8, 0), a_(p, wa, o_ * 3.0 + 0.8, 0)], (u, 196, u + 80, 298), thick=0.1, lap=1.06)
    # ---- what flies: clods, turning
    for k in range(26):
        a, el = r.uniform(0, TAU), r.uniform(0.6, 1.25); d = V(math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)); st = V(math.cos(a) * r.uniform(2, 5), 0.4, math.sin(a) * r.uniform(2, 5)); v = r.uniform(11, 23); z = r.uniform(0.25, 0.8); b = M.bone(f"clod{k}", None, tuple(st)); sz = V(z, z * r.uniform(0.5, 1), z * r.uniform(0.6, 1.2)); u, w_ = r.randrange(0, 960), r.randrange(380, 460)
        for f in range(3): ax = [0, 0, 0]; e1, e2 = np.eye(3)[(f + 1) % 3] * sz / 2, np.eye(3)[(f + 2) % 3] * sz / 2; M.plate(b, [st - e1 + e2, st + e1 + e2, st + e1 - e2, st - e1 - e2], (u, w_, u + 24, w_ + 24), thick=float(sz[f]), lap=1.0)
        P = st[None] * 0 + d[None] * v * T[:, None] + V(0, -21, 0)[None] * (T ** 2)[:, None] / 2; land = P[:, 1] < -st[1]; P[:, 1] = np.maximum(P[:, 1], -st[1]); i = int(np.argmax(land)) if land.any() else len(T) - 1; P[i:, 0], P[i:, 2] = P[i, 0], P[i, 2]; sp = V(r.uniform(-400, 400), r.uniform(-300, 300), r.uniform(-400, 400)); tt = np.minimum(T, T[i]); A[b] = {"position": P * U * [1, 1, -1], "rotation": sp[None] * tt[:, None]}
    return M, T, A
MODELS = {"blow_night": (night, night_picture), "blow_ground": (ground, ground_picture)}
def pose(T, A, t):
    i = min(len(T) - 1, int(round(t / T[1]))); o = {}
    for b, c in A.items():
        if "rotation" in c: o[b] = tuple(c["rotation"][i])
        if "scale" in c: o[("scale", b)] = np.where(np.abs(c["scale"][i]) < 1e-4, 1e-4, c["scale"][i])
        if "position" in c: o[("position", b)] = c["position"][i]
    return o
