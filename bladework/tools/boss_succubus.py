"""The succubus of the Line Age (rpg:m_succubus), made anew: a grown demon, tall, who takes her time.

Bare shoulders, a laced bodice, black shorts and opaque stockings, long gloves, the tails of a coat behind; horns that sweep back, wings of four fingers with the web between them, a tail with a barb,
and a scythe as tall as she is. The hand is led to the shaft, not the shaft to the hand (reach): the scythe moves as a heavy thing does, and she with it.

    python3 tools/boss_succubus.py out_dir"""
import math, os, sys
import numpy as np
from PIL import Image
import bosskit as K, titans as TT, fineface
from bosskit import A, Rig, Clip
PAL = {"skin": ((238, 212, 200), "skin"), "wine": ((118, 22, 40), "silk"), "wineD": ((70, 14, 30), "silk"), "black": ((30, 26, 38), "silk"), "tights": ((62, 50, 62), "sheer"), "gold": ((196, 152, 78), "trim"), "hair": ((214, 192, 168), "hair"), "horn": ((38, 26, 34), "bone"),
       "tip": ((156, 34, 44), "bone"), "bone": ((36, 28, 40), "bone"), "web": ((112, 20, 36), "silk"), "steel": ((70, 66, 86), "blade"), "edge": ((206, 60, 58), "glow"), "gem": ((226, 46, 56), "glow"), "nail": ((120, 20, 36), "bone")}
D = 3                                                                      # (texels to a unit)
FD = 14; FX0, FY1, FH = -2.4, 43.4, 6.2                                      # (the face is drawn finer than the rest: eight texels to a unit)
def web_art(s, Lo, Ln, delta, a0, a1, wid):
    """The web between one finger and the next: kept inside the angle between them, its hem hanging in a bow; veins run out from the wrist."""
    def art(f, w, h):
        if f not in (1, 3): return np.dstack([np.zeros((h, w, 3)), np.zeros((h, w))])
        a = a1 - (np.arange(h)[:, None] + 0.5) / h * (a1 - a0); b = (np.arange(w)[None] + 0.5) / w * wid; b = b if (s > 0) != (f == 1) else b[:, ::-1]; r = np.hypot(a, b); th = np.degrees(np.arctan2(b, a)) / delta * np.ones((h, w)); u = th.clip(0, 1); hem = (Lo + (Ln - Lo) * u) * (1 - 0.20 * np.sin(np.pi * u)); ok = (th <= 1.06) & (r < hem)
        v = 0.55 + 0.55 * (r / hem) + 0.10 * np.sin(r * 1.9 + u * 5); c = K.mix((78, 14, 32), (164, 34, 44), np.clip(r / hem, 0, 1)) * v[..., None]; c = K.mix(c, (40, 16, 32), (np.abs(u - 0.5) < 0.05) * 0.5); c = K.mix(c, (30, 18, 30), (r > hem - 0.7) * 0.75); return np.dstack([c, ok * 255])
    return art
def inner_art(x0, x1, y0, y1, top, low):
    def art(f, w, h):
        if f not in (1, 3): return np.dstack([np.zeros((h, w, 3)), np.zeros((h, w))])
        x = x0 + (np.arange(w) + 0.5) / w * (x1 - x0); x = x if f == 1 else x[::-1]; x = np.abs(x)[None]; y = (y1 - (np.arange(h) + 0.5) / h * (y1 - y0))[:, None]; t, l = np.interp(x, *top), np.interp(x, *low); ok = (y < t) & (y > l); q = np.clip((t - y) / np.maximum(t - l, 1), 0, 1); c = K.mix((74, 14, 32), (150, 30, 42), q) * (0.62 + 0.5 * q + 0.08 * np.sin(y * 1.6 + x))[..., None]; c = K.mix(c, (30, 18, 30), (y - l < 0.7) * 0.75); return np.dstack([c, ok * 255])
    return art
LEG, HEAD, NECK = 1.20, 0.80, 0.55; UP = 22.4 * (LEG - 1); BROAD = 0.45      # (legs longer, head smaller, neck longer, shoulders broader)
TEX = 1024
SH = (3.75 + BROAD, 35.3 + UP)
def grown(R):
    
    def under(b, tops):
        while b:
            if b in tops: return True
            b = R.bones[b]["parent"]
        return False
    for n, b in R.bones.items():
        if n in ("root", "haft", "scythe"): continue
        if n.split("_")[0] in ("thigh", "shin", "foot", "toe"): f = lambda p: A(p[0], p[1] * LEG, p[2]); k = A(1, LEG, 1)
        elif under(n, ("head",)): f = lambda p: A(p[0], 38.0, 0) * [0, 1, 0] + (A(*p) - A(0, 38.0, 0)) * HEAD + A(0, UP + NECK, 0); k = A(HEAD, HEAD, HEAD)
        elif under(n, ("arm_l", "arm_r")): q = BROAD * (1 if n.endswith("_l") else -1); f = lambda p, q=q: A(p[0] + q, p[1] + UP, p[2]); k = A(1, 1, 1)
        else: f = lambda p: A(p[0], p[1] + UP, p[2]); k = A(1, 1, 1)
        b["pivot"] = tuple(f(b["pivot"]))
        for c in b["cubes"]:
            o, z = f(c["o"]), A(*c["s"]) * k; c["o"], c["s"] = tuple(o), tuple(z)
            if c["pivot"] is not None: c["pivot"] = tuple(f(c["pivot"]))
    X = 3.75 + BROAD; R.cube("chest", (-X + 0.3, 34.4 + UP, -1.2), (2 * X - 0.6, 1.35, 2.5), "skin"); R.cube("neck", (-0.8, 37.6 + UP, -0.8), (1.6, 1.4, 1.6), "skin")
def model():
    R = Rig("succubus", TEX, PAL, D); R.bone("root", None, (0, 0, 0)); R.bone("body", "root", (0, 23, 0)); R.bone("hips", "body", (0, 23, 0))
    def slices(b, rows, kind):                                               # (y0, y1, width, depth, how far forward): a figure in thin courses
        for y0, y1, w, d, z in rows: R.cube(b, (-w / 2, y0, -d / 2 - z), (w, y1 - y0 + 0.05, d), kind, grad=(0.30, 0.31))
    slices("hips", ((20.9, 21.7, 5.7, 3.7, 0), (21.7, 22.6, 5.9, 3.8, 0), (22.6, 23.4, 5.5, 3.6, 0), (23.4, 24.1, 4.9, 3.3, 0), (24.1, 24.9, 4.3, 3.0, 0)), "black"); R.cube("hips", (-2.35, 24.2, -1.7), (4.7, 0.6, 3.4), "gold"); R.cube("hips", (-0.7, 24.0, -2.0), (1.4, 1.5, 0.5), "gold"); R.cube("hips", (-0.35, 24.35, -2.2), (0.7, 0.8, 0.4), "gem")
    for s, sd in ((-1, "r"), (1, "l")):                                     # legs: thigh, shin, foot, toe
        X = 1.45 * s; t = R.bone(f"thigh_{sd}", "hips", (X, 22.4, 0), (0, 0, -2 * s)); [R.cube(t, (X - w / 2, y0, -w * 0.54), (w, y1 - y0 + 0.05, w * 1.08), "tights") for y0, y1, w in ((17.4, 21.0, 2.72), (15.8, 17.4, 2.58), (14.2, 15.8, 2.40), (12.9, 14.2, 2.18), (11.9, 12.9, 2.02))]; R.cube(t, (X - 1.45, 18.8, -1.65), (2.9, 3.4, 3.3), "black"); R.cube(t, (X - 1.52, 18.5, -1.72), (3.04, 0.45, 3.44), "gold")
        k = R.bone(f"shin_{sd}", t, (X, 12.2, 0)); [R.cube(k, (X - w / 2, y0, -w / 2 + z), (w, y1 - y0 + 0.05, w * 1.06), "tights") for y0, y1, w, z in ((10.6, 12.4, 1.95, 0), (9.0, 10.6, 2.02, 0.16), (7.2, 9.0, 2.06, 0.22), (5.6, 7.2, 1.85, 0.16), (4.0, 5.6, 1.58, 0.06), (2.2, 4.0, 1.38, 0))]; f = R.bone(f"foot_{sd}", k, (X, 2.6, 0)); R.cube(f, (X - 0.95, 1.0, -1.4), (1.9, 1.7, 2.9), "black"); R.cube(f, (X - 0.35, -0.1, 0.8), (0.7, 1.4, 0.7), "gold"); R.cube(f, (X - 0.95, 2.5, -1.1), (1.9, 0.5, 2.3), "gold")
        o = R.bone(f"toe_{sd}", f, (X, 0.8, -1.4)); R.cube(o, (X - 0.9, 0.0, -3.1), (1.8, 1.1, 2.1), "black", rot=(-12, 0, 0), pivot=(X, 0.8, -1.4))
    R.bone("spine", "hips", (0, 25, 0)); R.dy = 0; slices("spine", ((24.8, 25.6, 3.75, 2.75, 0), (25.6, 26.6, 3.45, 2.6, 0), (26.6, 27.5, 3.55, 2.7, 0), (27.5, 28.4, 3.9, 2.9, 0), (28.4, 29.1, 4.3, 3.05, 0)), "wine"); R.cube("spine", (-0.45, 25.0, -1.52), (0.9, 4.0, 0.4), "black"); [R.cube("spine", (-0.8, 25.7 + 1.2 * i, -1.72), (1.6, 0.3, 0.3), "gold") for i in range(3)]
    R.bone("chest", "spine", (0, 28.8, 0)); slices("chest", ((28.7, 29.5, 4.5, 3.2, 0), (29.5, 30.3, 4.9, 3.4, 0.12), (30.3, 31.2, 5.2, 3.6, 0.22), (31.2, 32.0, 5.3, 3.6, 0.22)), "wine"); R.cube("chest", (-0.45, 28.8, -2.12), (0.9, 3.3, 0.4), "black"); [R.cube("chest", (-0.9, 29.2 + 1.2 * i, -2.15), (1.8, 0.3, 0.3), "gold") for i in range(3)]
    R.cube("chest", (-2.75, 31.8, -2.05), (5.5, 1.0, 3.8), "black"); R.cube("chest", (-2.85, 32.6, -2.12), (5.7, 0.35, 3.95), "gold"); R.cube("chest", (-2.7, 32.4, -1.55), (5.4, 2.2, 3.1), "skin"); R.cube("chest", (-3.4, 34.3, -1.35), (6.8, 1.5, 2.8), "skin"); R.cube("chest", (-1.8, 35.6, -1.2), (3.6, 0.7, 2.5), "skin"); [R.cube("chest", (-1.0 + 1.6 * q, 35.45, -1.7), (2.0, 0.4, 0.5), "skin", rot=(0, 0, 10 * q), pivot=(0.6 * q, 35.6, -1.5)) for q in (-1, 1)]
    R.bone("neck", "chest", (0, 36.2, 0)); R.cube("neck", (-0.9, 35.8, -0.85), (1.8, 2.6, 1.8), "skin"); R.cube("neck", (-1.05, 36.7, -1.0), (2.1, 0.7, 2.1), "black"); R.cube("neck", (-0.35, 36.3, -1.25), (0.7, 0.9, 0.4), "gem"); R.bone("head", "neck", (0, 38.0, 0))
    def on(o, sz, soft=False):
        def art(f, w, h):
            if f != 1: return np.ones((h, w, 3)) * A(238, 212, 200) * (0.95, 1, 0.95, 0.9, 1.0, 0.86)[f] if soft else None
            X = ((o[0] - FX0) + (np.arange(w) + 0.5) / w * sz[0]) * FD; Y = ((FY1 - o[1] - sz[1]) + (np.arange(h) + 0.5) / h * sz[1]) * FD; return im[np.clip(Y.astype(int), 0, len(im) - 1)][:, np.clip(X.astype(int), 0, im.shape[1] - 1)]
        return art
    hs, ins, cs = fineface.leaves(FD); y = 43.4                              # the face and the hair before it: thin leaves, each cut where it is no longer that high (tools/fineface.py)
    for hh, w, dd in ((3.9, 4.0, 3.0), (0.55, 3.7, 2.9), (0.5, 3.2, 2.7), (0.45, 2.6, 2.4), (0.42, 1.9, 2.1), (0.3, 1.2, 1.8)): y -= hh; R.cube("head", (-w / 2, y, -0.75), (w, hh, dd), "skin")
    for lv in [0.72, 0.9, 1.08, 1.24, 1.38, 1.5, 1.61, 1.71, 1.8, 1.88, 1.95, 2.02, 2.09, 2.16, 2.23, 2.30, 2.37, 2.45, 2.54, 2.63, 2.72, 2.81, 2.89]:
        m = ins & (hs >= lv); ys, xs = np.where(m); q0, q1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; pic_ = np.dstack([cs, m * 255.0])[q0:q1, x0:x1]
        def leaf(f, w, h, im=pic_): return im[np.clip(((np.arange(h) + 0.5) / h * im.shape[0]).astype(int), 0, None)][:, np.clip(((np.arange(w) + 0.5) / w * im.shape[1]).astype(int), 0, None)] if f == 1 else np.zeros((h, w, 4))
        R.cube("head", (fineface.X0 + x0 / FD, FY1 - fineface.Y0 - q1 / FD, -lv - 0.12), ((x1 - x0) / FD, (q1 - q0) / FD, 0.02), "skin", art=leaf, den=FD / HEAD)
    R.cube("head", (-0.08, 39.3, -2.6), (0.16, 0.6, 0.8), "skin")
    R.cube("head", (-2.55, 39.4, -0.75), (5.1, 4.0, 3.75), "hair"); R.cube("head", (-2.15, 43.3, -0.75), (4.3, 0.7, 3.5), "hair"); R.cube("head", (-1.6, 43.9, -0.7), (3.2, 0.5, 2.9), "hair")
    for s in (-1, 1):
        R.cube("head", (-0.5 + 2.9 * s, 40.2, -0.9), (1.0, 1.1, 0.7), "skin", rot=(0, 0, 24 * s), pivot=(2.6 * s, 40.4, -0.6)); R.cube("head", (-0.35 + 3.8 * s, 40.75, -0.75), (0.7, 0.7, 0.5), "skin", rot=(0, 0, 24 * s), pivot=(2.6 * s, 40.4, -0.6))
        p = A(1.9 * s, 44.0, -0.6)                                             # horns: up and out, back, and up again at the tip
        for i, d in enumerate(((0.75, 0.75, 0.15), (0.72, 0.42, 0.62), (0.35, 0.25, 0.95), (0.05, 0.62, 0.80), (-0.12, 1.0, 0.35))): d = A(d[0] * s, d[1], d[2]); d /= np.linalg.norm(d); l = (2.0, 2.0, 1.9, 1.7, 1.7)[i]; w = (1.5, 1.35, 1.1, 0.8, 0.45)[i]; R.spar("head", tuple(p), TT._aim(d), l + 0.35, w, "horn" if i < 3 else "tip"); p = p + d * l
    for q in (-1, 1): R.tail([f"ear{(q + 1) // 2}_{j}" for j in range(2)], "head", (2.75 * q, 40.0, -1.5), (0, -1, 0), (0.9, 1.2), (0.35, 0.55), (0.35, 0.5), "gem" if False else "gold")
    R.cube("head", (-2.0, 40.0, 1.8), (4.0, 3.8, 1.6), "hair")
    for i, (x, z, d, L) in enumerate(((-2.7, 0.3, (-0.10, -1, 0.10), 3.4), (2.7, 0.3, (0.10, -1, 0.10), 3.4), (-2.6, 1.6, (-0.18, -1, 0.30), 4.8), (2.6, 1.6, (0.18, -1, 0.30), 4.8), (-2.0, 2.4, (-0.22, -1, 0.34), 5.4), (2.0, 2.4, (0.22, -1, 0.34), 5.4), (-0.8, 3.0, (-0.08, -1, 0.40), 5.8), (0.8, 3.0, (0.08, -1, 0.40), 5.8))):
        d = A(*d); rest = [d * [1 + (0.4, -0.9, -1.3, 1.0, 2.6)[j], 1, 1 + (0.3, -0.5, -0.9, 0.2, 1.4)[j]] for j in range(5)]; R.tail([f"hair{i}_{j}" for j in range(5)], "head", (x, 43.2, z), d, (L, L, L, L * 0.9, L * 0.8), (2.4, 0.8), (1.3, 0.4), "hair", rest=rest)
    for s, sd in ((-1, "r"), (1, "l")):                                     # arms: bare shoulder, a sleeve fallen to the upper arm, a glove from above the elbow, five fingers
        X = SH[0] * s; a = R.bone(f"arm_{sd}", "chest", (X, SH[1], 0), (0, 0, -8 * s)); R.cube(a, (X - 0.8, 29.4, -0.85), (1.6, 6.4, 1.7), "skin"); R.cube(a, (X - 1.45, 29.5, -1.5), (2.9, 2.2, 3.0), "wine"); R.cube(a, (X - 1.55, 29.1, -1.6), (3.1, 0.5, 3.2), "gold"); R.cube(a, (X - 1.3, 31.6, -1.35), (2.6, 0.5, 2.7), "black"); R.cube(a, (X - 1.05, 28.4, -1.05), (2.1, 1.0, 2.1), "black")
        f = R.bone(f"fore_{sd}", a, (X, 29.4, 0), (-8, 0, 0)); R.cube(f, (X - 0.8, 26.4, -0.8), (1.6, 3.2, 1.6), "black"); R.cube(f, (X - 0.65, 23.4, -0.65), (1.3, 3.1, 1.3), "black"); R.cube(f, (X - 0.85, 23.6, -0.85), (1.7, 0.6, 1.7), "gold"); h = R.bone(f"hand_{sd}", f, (X, 23.4, 0)); R.cube(h, (X - 0.5, 21.5, -0.95), (1.0, 2.1, 1.9), "black")
        for q in range(4): z = -0.72 + 0.48 * q; l = (1.1, 1.3, 1.2, 0.95)[q]; b = R.bone(f"fin{q}_{sd}", h, (X, 21.6, z), (0, 0, 6 * s)); R.cube(b, (X - 0.24, 21.6 - l, z - 0.22), (0.48, l + 0.1, 0.44), "black"); b2 = R.bone(f"fin{q}b_{sd}", b, (X, 21.6 - l, z), (0, 0, 10 * s)); R.cube(b2, (X - 0.2, 21.6 - 2 * l, z - 0.18), (0.4, l + 0.1, 0.36), "black"); R.cube(b2, (X - 0.15, 21.1 - 2 * l, z - 0.13), (0.3, 0.6, 0.26), "nail")
        b = R.bone(f"thumb_{sd}", h, (X, 22.8, -0.9), (32, 0, 0)); R.cube(b, (X - 0.24, 21.2, -1.1), (0.48, 1.7, 0.46), "black")
        # the coat's tails, from the belt, open in front
        for m, (x, z, d, w) in enumerate(((2.5, 0.9, (0.24, -1, 0.26), 3.0), (1.2, 2.0, (0.10, -1, 0.34), 3.0))): R.tail([f"coat{m}{sd}_{j}" for j in range(4)], "hips", (x * s, 24.6, z), (d[0] * s, d[1], d[2]), (4.6, 4.8, 4.8, 4.4), (w * 0.8, w * 1.4), (0.5, 0.35), "wineD" if m else "wine")
        # wings
        P = [A(1.3 * s, 33.0, 2.2), A(6.5 * s, 38.5, 3.6), A(12.5 * s, 43.5, 3.6)]; wa = R.bone(f"wa_{sd}", "chest", P[0]); wb = R.bone(f"wb_{sd}", wa, P[1]); wc = R.bone(f"wc_{sd}", wb, P[2])
        for b, p, q, w in ((wa, P[0], P[1], 1.5), (wb, P[1], P[2], 1.2)): R.spar(b, tuple(p), TT._aim(q - p), float(np.linalg.norm(q - p)) + 0.4, w, "bone")
        R.spar(wc, tuple(P[2]), TT._aim((0.25 * s, 1, -0.2)), 2.4, 0.8, "tip"); top = ([1.3, 6.5, 12.5], [33.0, 38.5, 43.5]); low = ([1.3, 3.0, 5.0, 7.0, 9.0, 12.5], [23.0, 25.5, 26.5, 26.0, 27.0, 43.0])
        for b, x0, x1, y0 in ((wa, 1.3, 6.5, 23.0), (wb, 6.5, 12.5, 25.0)): lo, hi = sorted((x0 * s, x1 * s)); y1 = 38.5 if b is wa else 43.5; R.cube(b, (lo, y0, 3.55), (hi - lo, y1 - y0, 0.2), "web", art=inner_art(lo, hi, y0, y1, top, low))
        an = (78, 112, 143, 170, 200); Ls = (17.0, 19.5, 19.0, 17.5, 17.5)
        for i in range(4):
            d = lambda g: A(math.sin(math.radians(g)) * s, math.cos(math.radians(g)), 0); par = wc; L = Ls[i]; dl = an[i + 1] - an[i]; rot = TT._aim(d(an[i]))
            for j in range(2):
                p = P[2] + d(an[i]) * L / 2 * j; par = R.bone(f"wf{i}{'ab'[j]}_{sd}", par, p); R.spar(par, tuple(p), rot, L / 2 + 0.2, (0.8, 0.5)[j], "bone"); a0, a1 = L / 2 * j, L / 2 * (j + 1); wid = (0.62, 1.0)[j] * L * math.sin(math.radians(dl)); z = 3.5 + 0.03 * i
                R.cube(par, (P[2][0] + (0 if s > 0 else -wid), P[2][1] + a0, z), (wid, a1 - a0, 0.2), "web", rot=rot, pivot=tuple(P[2]), art=web_art(s, L, Ls[i + 1], dl, a0, a1, wid))
            if i == 0: R.spar(par, tuple(P[2] + d(an[i]) * L), rot, 1.4, 0.4, "tip")
    # tail
    n = 9; e = R.tail([f"tail{j}" for j in range(n)], "hips", (0, 23.4, 1.8), (0, -0.4, 1), (2.6,) * n, (1.0, 0.45), (1.0, 0.45), "bone", rest=[(0, math.cos(a), math.sin(a)) for a in np.radians((115, 135, 145, 135, 112, 85, 60, 40, 30))]); b = f"tail{n - 1}"
    for q in (-1, 1): R.cube(b, (e[0] - 0.9, e[1] - 0.2, e[2] - 0.2), (1.8, 1.8, 0.4), "tip", rot=(30, 0, 45), pivot=tuple(e))
    # ---------------- the scythe: drawn upright, its butt at the ground, the blade over to her side
    G = A(-7.0, 0, -3.0); R.bone("scythe", "root", (G[0], 28, G[2])); b = R.bone("haft", "scythe", (G[0], 28, G[2])); g = G[2]; R.cube(b, (G[0] - 0.4, 1.5, g - 0.4), (0.8, 50, 0.8), "bone"); [R.cube(b, (G[0] - 0.55, y, g - 0.55), (1.1, 0.7, 1.1), "gold") for y in (3, 18, 24, 30, 44)]; R.cube(b, (G[0] - 0.3, 0, g - 0.3), (0.6, 1.8, 0.6), "tip")
    R.cube(b, (G[0] - 1.3, 48.5, g - 0.8), (2.6, 3.4, 1.6), "steel"); R.cube(b, (G[0] - 0.7, 49.4, g - 1.0), (1.4, 1.4, 2.0), "gem"); R.spar(b, (G[0] + 1.0, 51.0, g), TT._aim((0.7, 1, 0)), 3.4, 0.8, "steel"); R.spar(b, (G[0], 51.5, g), TT._aim((-0.15, 1, 0)), 3.6, 0.9, "steel")
    p = A(G[0] - 0.6, 50.6, g); N = 11
    for i in range(N):                                                      # the blade: one long bow, broad at the heel, the bright edge on its inner side
        a = math.radians(-78 - 9.2 * i); d = A(math.sin(a), math.cos(a), 0); l = 2.3; w = 4.4 * (1 - (i / N) ** 1.6) + 0.5; m = A(d[1], -d[0], 0) * 1.0; m = m if m[1] < 0 or i > 8 else m; inn = A(-d[1], d[0], 0) * (1 if (-d[1]) * 1 + 0 > -2 else 1); inn = inn if np.dot(inn, A(G[0], 34, g) - p) > 0 else -inn
        R.spar(b, tuple(p + inn * w * 0.32), TT._aim(d), l + 0.5, w, "steel", 0.7); R.spar(b, tuple(p + inn * w * 0.80), TT._aim(d), l + 0.5, max(0.5, w * 0.24), "edge", 0.4); p = p + d * l
    grown(R); return R
CHAINS = [[f"ear{i}_{j}" for j in range(2)] for i in (0, 1)] + [[f"hair{i}_{j}" for j in range(5)] for i in range(8)] + [[f"coat{m}{s}_{j}" for j in range(4)] for m in (0, 1) for s in "lr"]
# ---------------------------------------------------------------- motion
def reach(R, c, sd, y, w=None, rest=None):
    """The arm finds the shaft `y` up from its butt, at every moment: shoulder and elbow turned a little at a time until the palm is there; the wrist and the fingers close on it."""
    s = -1 if sd == "r" else 1; ch = [f"arm_{sd}", f"fore_{sd}"]; q = np.array([-30.0, 0, 20.0 * s, -40.0]); out = np.zeros((len(c.T), 4)); palm = np.append(TT.flip((SH[0] * s, 21.9 + UP, -0.3)), 1); grip = np.append(TT.flip((-7.0, y, -3.0)), 1); par = {b: R.bones[b] for b in R.bones if b in ("root", "body", "hips", "spine", "chest", "scythe", *ch, f"hand_{sd}")}; full = R.bones; worst = 0.0
    R.bones = par
    try:
        for i, t in enumerate(c.T):
            base = c.pose(t); base = {k: v for k, v in base.items() if k in par or k == "pos"}
            def err(q): f = R.fk({**base, ch[0]: tuple(q[:3]), ch[1]: (q[3], 0, 0)}); return np.append(((f[f"hand_{sd}"] @ palm) - (f["scythe"] @ grip))[:3], 0.012 * (q - out[i - 1] if i else 0.3 * q))
            for _ in range(40 if i == 0 else 10):
                e = err(q); J = np.stack([(err(q + d) - e) / 0.5 for d in np.eye(4) * 0.5], 1); q = q - np.clip(np.linalg.solve(J.T @ J + 2e-4 * np.eye(4), J.T @ e), -25, 25); q[3] = np.clip(q[3], -140, -2)
            out[i] = q; worst = max(worst, float(np.abs(err(q)[:3]).max()) * (w is None or np.interp(t, *w) > 0.99))
    finally: R.bones = full
    if w is not None: k = np.interp(c.T, *w); k = (k * k * (3 - 2 * k))[:, None]; out = out * k + A(*rest) * (1 - k)
    c.C[ch[0]] = out[:, :3]; c.C[ch[1]] = np.stack([out[:, 3], 0 * out[:, 3], 0 * out[:, 3]], 1); c.miss = max(getattr(c, "miss", 0), worst)
    for k in range(4): c.key(f"fin{k}_{sd}", (0, (0, 0, 58 * s))); c.key(f"fin{k}b_{sd}", (0, (0, 0, 74 * s)))
    return c
def wings(c, *ks):
    """ks: t, how far open (0 folded behind her like a cloak, 1 full), ease."""
    for sd, s in (("r", -1), ("l", 1)):
        k = lambda n, f: c.key(f"{n}_{sd}", *[(t, f(o), e) for t, o, e in ks], late=0.0); k("wa", lambda o: ((1 - o) * -6, s * (12 + 44 * (1 - o)), s * 26 * (1 - o))); k("wb", lambda o: (0, s * (-6 - 20 * (1 - o)), s * 30 * (1 - o)))
        for i in range(4): cl = (62, 40, 20, 6)[i]; c.key(f"wf{i}a_{sd}", *[(t, (0, s * (4 - 10 * (1 - o)), s * cl * (1 - o)), e) for t, o, e in ks], late=0.03 * (i + 1)); c.key(f"wf{i}b_{sd}", *[(t, (0, s * -9 * o, s * 7 * (1 - o)), e) for t, o, e in ks], late=0.05 * (i + 1))
    return c
def tailing(c, amp=9, times=1):
    for j in range(9): c.wave(f"tail{j}", (amp * 0.5, 0, amp), times, (0.25 + j * 0.09, 0, j * 0.10))
    return c
TWIST = 90
def held(R, c, *ks):
    """The middle of the shaft goes where she carries it: (t, a place as her chest sees it, how much of that and not of where it stands by itself)."""
    k = Clip(c.L); k.key("p", *[(t, p, "io") for t, p, w in ks]); k.key("w", *[(t, (w, 0, 0), "io") for t, p, w in ks]); keep = {b: R.bones[b] for b in ("root", "body", "hips", "spine", "chest")}; full, R.bones = R.bones, keep; o = np.zeros((len(c.T), 3)); own = A(-7.0, 28, -3.0)
    for i, t in enumerate(c.T):
        q = c.pose(t); M = R.fk({n: v for n, v in q.items() if n in keep or n == "pos"})["chest"]; w = TT.flip((M @ np.append(TT.flip(k.C["p"][i]), 1))[:3]); o[i] = (A(*w) - own) * k.C["w"][i, 0]
    R.bones = full; c.C["scythe.p"] = o; return c
def idle(R):
    """Weight on one leg, a hand on the hip, the other on the shaft; she looks down at you, and away."""
    c = Clip(6.0, True); c.wave("body.p", (0, 0.22, 0), 2); c.key("body.p", (0, (0.7, -0.35, 0))); c.key("hips", (0, (0, 0, -7))); c.key("thigh_r", (0, (-3, 0, 9))); c.key("thigh_l", (0, (-20, -6, 9))); c.key("shin_l", (0, (25, 0, 0))); c.key("foot_l", (0, (-6, 0, 0))); c.key("shin_r", (0, (4, 0, 0)))
    c.key("spine", (0, (-2, 0, 8))); c.wave("spine", (1.2, 1.5, 0.8), 1, (0, 0.2, 0.4)); c.key("chest", (0, (-3, 4, 3))); c.wave("chest", (1.6, 0, 0), 2, 0.1); c.key("neck", (0, (2, 0, -3))); c.key("head", (0, (7, -10, 6)), (2.4, (7, -10, 6)), (3.0, (9, 14, -4)), (4.7, (9, 14, -4)), (5.4, (7, -10, 6)), (6, (7, -10, 6)))
    c.key("scythe", (0, (0, 0, 0))); c.wave("scythe", (0.5, 0, 1.0), 1); c.key("arm_l", (0, (24, 0, 44))); c.key("fore_l", (0, (-14, 0, -96))); c.key("hand_l", (0, (0, 0, -30))); [c.key(f"fin{q}_l", (0, (0, 0, 14))) for q in range(4)]
    wings(c, (0, 0.30, "io"), (1.5, 0.40, "io"), (3, 0.30, "io"), (4.5, 0.38, "io"), (6, 0.30, "io")); tailing(c, 8, 1); return reach(R, c, "r", 35)
def reap(R):
    """Wings open, up off the ground, the scythe swung back over the shoulder; then down and through, and she is carried round after it."""
    c = Clip(2.2); H = 1.0
    c.key("body.p", (0, (0, 0, 0)), (0.3, (0, -2.2, 0)), (0.75, (0, 7.5, 2), "o"), (0.9, (0, 8, 2)), (H + 0.05, (0, -1.6, -5), "i"), (1.5, (0, -1.4, -5)), (2.2, (0, 0, 0))); c.key("body", (0, (0, 0, 0)), (0.75, (-10, 22, 0), "o"), (0.9, (-10, 24, 0)), (H + 0.08, (18, -14, 0), "i"), (1.5, (13, -18, 0)), (2.2, (0, 0, 0)))
    c.key("spine", (0, (0, 0, 0)), (0.8, (-12, 16, 0), "o"), (H + 0.05, (18, -16, 0), "i"), (1.5, (14, -16, 0)), (2.2, (0, 0, 0))); c.key("head", (0, (6, 0, 0)), (0.8, (8, -28, 0), "o"), (H + 0.1, (-12, 20, 0), "i"), (1.5, (-14, 24, 0)), (2.2, (6, 0, 0)))
    for sd, a, b in (("r", (18, 0, 0), (-38, 0, 0)), ("l", (-34, 0, 0), (28, 0, 0))): c.key(f"thigh_{sd}", (0, (0, 0, 0)), (0.3, (-26, 0, 0)), (0.75, a, "o"), (0.9, a), (H + 0.05, b, "i"), (1.5, b), (2.2, (0, 0, 0))); c.key(f"shin_{sd}", (0, (0, 0, 0)), (0.3, (46, 0, 0)), (0.75, (52, 0, 0), "o"), (0.9, (52, 0, 0)), (H + 0.05, (30, 0, 0), "i"), (1.5, (30, 0, 0)), (2.2, (0, 0, 0))); c.key(f"foot_{sd}", (0, (0, 0, 0)), (0.7, (34, 0, 0)), (H + 0.05, (0, 0, 0), "i"), (2.2, (0, 0, 0)))
    c.key("scythe", (0, (0, 0, 0)), (0.75, (-52, 0, 0), "o"), (0.9, (-60, 0, 0)), (H + 0.05, (96, 0, 0), "i"), (1.2, (112, 0, 0), "o"), (1.5, (110, 0, 0)), (2.2, (0, 0, 0))); c.key("haft", (0, (0, 0, 0)), (0.6, (0, TWIST, 0)), (1.6, (0, TWIST, 0)), (2.2, (0, 0, 0)))
    held(R, c, (0, (-4, 28 + UP, -5), 0), (0.45, (-2.5, 31 + UP, -5.5), 1), (0.75, (0, 37 + UP, -3.6), 1), (0.9, (0, 38 + UP, -3), 1), (H + 0.05, (0, 28 + UP, -7), 1), (1.5, (0, 27 + UP, -6.5), 1), (2.2, (-4, 28 + UP, -5), 0))
    wings(c, (0, 0.35, "io"), (0.3, 0.15, "io"), (0.7, 1.0, "o"), (0.92, 1.0, "io"), (H + 0.1, 0.62, "i"), (1.5, 0.9, "o"), (2.2, 0.35, "io")); tailing(c, 14, 2); reach(R, c, "r", 27); return reach(R, c, "l", 21, ((0, 0.45, 1.5, 2.1), (0, 1, 1, 0)), (24, 0, 44, -60))
if __name__ == "__main__":
    import geoview as G
    out = sys.argv[1]; R = model(); g = R.build("geometry.rpg.s_succubus", out + "/su.png", (8, 5))["minecraft:geometry"][0]; print(len(R.bones), "bones", R.count, "cubes", round(R.used, 2), "of the texture"); im = Image.open(out + "/su.png")
    def pic(c, t, yaw=28, pitch=6, size=(560, 720), scale=10.8, centre=(0, 28, 0)):
        p = c.pose(t); pos = p.pop("pos", {}); P, U, L = G.quads(g, p, pos); return G.shot(P, U, L, im, (TEX, TEX), yaw=yaw, pitch=pitch, size=size, scale=scale, centre=centre)
    I = idle(R); print("off the shaft by", round(I.miss, 2)); I.sway(R, CHAINS); G.cells([pic(I, 1.0), pic(I, 3.9, yaw=0, pitch=2), pic(I, 5.6, yaw=200, pitch=10)], 3).save(out + "/su_view.png")
    if "still" in sys.argv:
        f = 1 / 0.72; M = Rig("man", 512, {"m": ((150, 156, 160), "bone")}, 1); M.bone("root", None, (0, 0, 0))      # one who plays, beside her, in the game's own measure (she stands there at 0.72)
        for o, z in (((-4, 24, -4), (8, 8, 8)), ((-4, 12, -2), (8, 12, 4)), ((-8, 12, -2), (4, 12, 4)), ((4, 12, -2), (4, 12, 4)), ((-4, 0, -2), (4, 12, 4)), ((0, 0, -2), (4, 12, 4))): M.cube("root", (22 + o[0] * f, o[1] * f, o[2] * f), tuple(v * f - 0.1 for v in z), "m")
        mg = M.build("geometry.man", out + "/man.png")["minecraft:geometry"][0]; mt = Image.new("RGBA", im.size); mt.paste(im); both = Image.new("RGBA", (TEX, TEX + 512)); both.paste(im, (0, 0)); both.paste(Image.open(out + "/man.png"), (0, TEX))
        q = I.pose(1.0); ps = q.pop("pos", {}); P, U, L = G.quads(g, q, ps); P2, U2, L2 = G.quads(mg); U2 = U2 + [0, TEX]; side = G.shot(np.concatenate([P, P2]), np.concatenate([U, U2]), np.concatenate([L, L2]), both, (TEX, TEX + 512), yaw=0, pitch=3, size=(700, 560), scale=8.6, centre=(6, 28, 0))
        G.cells([pic(I, 1.0, 8, 1, (490, 560), 58, (0, 40.5 + UP, 0)), pic(I, 1.0, 42, 3, (490, 560), 58, (0, 40.5 + UP, 0))], 2).save(out + "/su_close.png"); side.save(out + "/su_beside.png"); sys.exit()
    S_ = reap(R); print("off the shaft by", round(S_.miss, 2)); S_.sway(R, CHAINS); fr = [pic(S_, t, yaw=30, pitch=10, size=(560, 520), scale=6.6, centre=(0, 28, 0)) for t in np.arange(0, 2.2, 1 / 15)]; G.cells([fr[int(t * 15)] for t in (0.3, 0.6, 0.87, 0.95, 1.07, 1.4)], 3).save(out + "/su_moves.png")
    fr = [pic(I, t, yaw=22, size=(560, 520), scale=8.4) for t in np.arange(0, 6, 1 / 10)][:30] + fr; fr[0].save(out + "/succubus.gif", save_all=True, append_images=fr[1:], duration=[100] * 30 + [66] * (len(fr) - 30), loop=0)
