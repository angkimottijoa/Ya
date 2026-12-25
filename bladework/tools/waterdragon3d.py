"""The flowing dragon (유룡; azure.js azureFlow), in the round: the water that runs from the point of the spear, and is a dragon. bw:flow_dragon, the whole of the art; bw:flow_again, its second rush.
With it go two bands of the same water (the cuts of the spear, as waves): they stream from its point beside them, fold back on themselves with every cut, and wind up round the foes the other way.
Its body is a rope of brush strokes laid along one way through the air, from its tail to its head: out of the spear's point, round behind them and over their head; then the rush, the three cuts, and up round whoever is there.
It is drawn out as it goes faster, never cut and never set down; and at the last it comes apart into strokes. Its face is the Azure Dragon's own (tools/dragon3d.py), made of water.
Space here: blocks, x to the wielder's right, y up, z ahead.
    BW_DRAGON_SEGS=40 python3 tools/waterdragon3d.py RP BP"""
import json, math, os, random, sys
os.environ.setdefault("BW_DRAGON_SEGS", "40")
import numpy as np
from PIL import Image
import dragon3d as D, skysea3d as K, azureart as A, skysea_art as SA
from beastmove import curve, angles, unit, bake, track as keyed
from qiart import fbm, noise
V = lambda *a: np.array(a, float); ss = K.ss; TAU = 2 * math.pi; SIZE = 2.0; K.U = U = 16 / SIZE; SEE = V(1, 1, -1)      # (seen: right, up, away -z)
TW, TH = 512, 1024; PER, ROUND, M = 256, 128, 8; LICK = 60                   # (the picture of its body: along it, round it, the margin; how high the licks of its foam)
INK, NAVY, DEEP, ROYAL, AZ, CY, LCY, WHITE = A.INK, A.NAVY, A.DEEP, A.ROYAL, A.AZ, A.CY, A.LCY, A.WHITE      # (the inks of the Dragon's sea: tools/azureart.py)
PAL = np.array([c for c in A.INKS if tuple(c) != A.SH2], float)
BPER, WIDE, SLIM = 480, 128, 72; BAND = {"w": (TH - WIDE - SLIM - 4, WIDE), "t": (TH - SLIM, SLIM)}      # (the bands: along; across, the broad one and the thin; where in the picture)

# ---------------------------------------------------------------- the picture
def layers(P, x, f1, per, rows, r, k):
    """Swells of it one before another, as the prints cut them. rows: (its middle line, half its width, how light it is 0..1)"""
    for y, half, light in rows:
        ph = r.uniform(0, 6.28); a1 = r.choice((1, 2)); ww = half * (0.86 + 0.24 * np.sin(x * f1 * a1 + ph) ** 2); line = np.stack([x, y(x)], 1); P.draw(line, ww + 1.5 * k, INK); m = max(3, int(half / k / 1.5))
        for j in range(m):
            g = -0.86 + 1.72 * (j + 0.5) / m; pal = ((WHITE, LCY, CY), (CY, LCY, AZ), (AZ, CY, ROYAL), (ROYAL, AZ, DEEP), (DEEP, ROYAL, NAVY), (NAVY, DEEP, NAVY))[int(np.clip((g + 0.9) * 1.7 + 3.6 * (1 - light) - 0.3, 0, 5))]
            P.draw(line + np.stack([0 * x, ww * g + 0.9 * k * np.sin(x * f1 * r.choice((2, 3)) + j + ph)], 1), ww / m * (0.66 + 0.62 * np.sin(x * f1 * r.choice((1, 2)) + r.uniform(0, 6.28)) ** 2), pal[r.randrange(3)])
        for q in range(2):                                             # (bare paper, where the light runs along it)
            a, L, dy = r.random(), per * r.uniform(0.25, 0.6), r.uniform(-0.75, -0.1)
            for wr in (-1, 0, 1):
                t = (x - (a + wr) * per) / L; o = (t >= 0) & (t <= 1)
                if o.sum() > 4: P.draw((line + np.stack([0 * x, ww * dy], 1))[o], (1.0 + 0.7 * light) * k * np.sin(np.pi * t[o]) ** 0.7 + 0.2, WHITE if light > 0.4 or q else LCY)
def surf(P, a, L, y, size, sd, step, per, out=-1):
    """Foam breaking along a length of it (it joins on to itself): claw within claw, all of them thrown back the way it came."""
    for wr in (-1, 0, 1):
        X = np.linspace((a + wr) * per, (a + wr) * per + L, max(10, int(L / 14))); t = np.linspace(0, 1, len(X))
        if X[-1] > -90 and X[0] < P.w + 90: SA.spume(P, np.stack([X, y(X)], 1), size * (np.sin(np.pi * t) ** 0.6 if L < per * 0.98 else 1 + 0 * t) + 0.02, out, sd, step, (X.mean(), P.h * (4 if out < 0 else -4)))
def strands(seed=4, k=3):
    """Its body unrolled: seven swells of it, light to dark, ink between, and foam where they break. It joins on to itself both ways."""
    w, h = (PER + 2 * M) * k, (ROUND + 2 * M) * k; P = SA.Pic(w, h); P.over(np.ones((h, w)), NAVY); r = random.Random(seed); x = np.linspace(-20, w + 20, 130); per = PER * k; f1 = TAU / per; n = 7; gap = ROUND * k / n; B = []
    for i in range(n): ph, a = r.uniform(0, 6.3), r.choice((1, 2)); B.append((lambda x, i=i, ph=ph, a=a: M * k + (i + 0.5) * gap + 3.2 * k * np.sin(x * f1 * a + ph) + 1.4 * k * np.sin(x * f1 * 3 + 2 * ph), (0.80, 0.42, 0.12, 0.62, 0.25, 0.70, 0.05)[i], r.randrange(1 << 28)))
    for rep in (-1, 0, 1):
        for i, (y, light, sd) in enumerate(B):
            q = random.Random(sd); y_ = lambda x, y=y: y(x) + rep * ROUND * k; layers(P, x, f1, per, [(y_, gap * 0.62, light)], q, k)
            if i in (0, 3): surf(P, q.random(), per * q.uniform(0.40, 0.55), lambda x: y_(x) - gap * 0.30, 0.52 * k, sd, 15 * k, per)
    P.grain(); return P.small(PER + 2 * M, ROUND + 2 * M)[0]
def licks(seed, k=3):
    """What breaks from it along an edge: a crest of claws, tier behind tier, and here and there a long one thrown far back; the picture's foot is at the body. (Its tail is to the right.)"""
    w, h = (PER + 2 * M) * k, LICK * k; P = SA.Pic(w, h); r = random.Random(seed); per = PER * k; f1 = TAU / per; x = np.linspace(-20, w + 20, 110); rise = lambda x: h - (9 + 4.5 * np.sin(x * f1 * 2 + seed) + 2 * np.sin(x * f1 * 5)) * k
    L = [((q + r.uniform(0.1, 0.9)) / 3 * per, r.uniform(0.50, 0.84), r.uniform(84, 130), r.uniform(6.4, 9.0)) for q in range(3)]
    def each(fn):
        for x0, hi, run, th in L:
            for wr in (-1, 0, 1):
                t = np.linspace(0, 1, 30); q = np.stack([x0 + wr * per + run * t * k, h - 8 * k - (hi * h - 8 * k) * (np.sin(np.minimum(t * 1.2, 1) * np.pi / 2) ** 1.2 - 0.36 * np.clip((t - 0.6) / 0.4, 0, 1) ** 2)], 1)
                if q[-1, 0] > -60 and q[0, 0] < w + 60: fn(q, th * k * (1 - t) ** 0.65 * (0.8 + 0.4 * np.sin(np.pi * t)) + 0.5)
    each(lambda q, e: P.draw(q, e + 1.1 * k, INK)); each(lambda q, e: (P.draw(q, e, ROYAL), P.draw(q + [0, 0], e * 0.72, AZ), P.draw(q - np.stack([0 * e, e * 0.34], 1), e * 0.52, CY), P.draw(q - np.stack([0 * e, e * 0.52], 1), e * 0.34 + 0.4, WHITE)))
    for x0, hi, run, th in L: surf(P, (x0 / per + 0.30) % 1, run * 0.48 * k, lambda x, x0=x0, hi=hi, run=run: h - 8 * k - (hi * h - 8 * k) * np.sin(np.clip(((x - x0 + per / 2) % per - per / 2) / (run * k) * 1.2, 0.0, 1) * np.pi / 2) ** 1.2, 0.60 * k, seed + int(x0), 17 * k, per)
    P.draw(np.stack([x, 0 * x + h], 1), h - rise(x) + 1.1 * k, INK); P.draw(np.stack([x, 0 * x + h], 1), h - rise(x), CY); P.draw(np.stack([x, 0 * x + h], 1), (h - rise(x)) * 0.6, ROYAL); surf(P, 0, per, lambda x: rise(x) + 5 * k, 0.40 * k, seed + 7, 15 * k, per); c, a = P.small(PER + 2 * M, LICK); return c, a > 0.45
def band(high, seed, k=3):
    """A band of it, spread out: one long wave seen from the side. Its crest is above, claw within claw; under that it is pale, then blue, then the dark of it; and its lower edge runs out in thin torn strokes. It joins on to itself."""
    w, h = (BPER + 2 * M) * k, high * k; P = SA.Pic(w, h); r = random.Random(seed); per = BPER * k; f1 = TAU / per; x = np.linspace(-20, w + 20, 190); z = high / WIDE; top = 0.27 * h; sway = lambda x: 0.035 * h * np.sin(x * f1 * 2 + seed) + 0.02 * h * np.sin(x * f1 * 5 + 1)
    n = 6 if high == WIDE else 4; low = 0.93 * h; gap = (low - top) / n
    for q in range(9 if n == 6 else 6):                                # (its lower edge)
        a, L, y0 = r.random(), per * r.uniform(0.16, 0.34), low - r.uniform(0.3, 1.0) * gap; c = r.choice((DEEP, ROYAL, AZ, NAVY))
        for wr in (-1, 0, 1): t = np.linspace(0, 1, 26); e = np.stack([(a + wr) * per + L * t, y0 + sway((a * per + L * t)) + 0.9 * gap * t ** 1.6], 1); P.draw(e, 3.6 * k * z * np.sin(np.pi * t) ** 0.7 + 0.3, c, 1.0 * k)
    for i in reversed(range(n)): layers(P, x, f1, per, [(lambda x, i=i, ph=r.uniform(0, 6.3): top + (i + 0.5) * gap + sway(x) * (1 - 0.08 * i) + 0.10 * gap * np.sin(x * f1 * 3 + ph), gap * 0.60, (0.88, 0.60, 0.30, 0.55, 0.12, 0.34)[i])], r, k)
    crest = lambda x: top + sway(x)
    surf(P, 0, per, lambda x: crest(x) - 0.02 * h, 0.56 * z * k, seed + 1, 17 * k * z, per)
    for q in range(2): a = (q + r.uniform(0, 0.5)) / 2; surf(P, a, per * 0.22, lambda x: crest(x) + 0.02 * h, 1.05 * z * k, seed + 5 + q, 27 * k * z, per)
    for q in range(1): a = r.random(); surf(P, a, per * 0.15, lambda x, q=q: crest(x) + (1.9 + q) * gap, 0.62 * z * k, seed + 15 + q, 16 * k * z, per)
    P.grain(); c, a = P.small(BPER + 2 * M, high); a = a > 0.45; a[0] = a[-1] = False; return c, a
def inked(c): return PAL[((c[..., None, :] - PAL) ** 2 * V(0.8, 1.2, 1.0)).sum(-1).argmin(-1)]
def wet(c, nm='', n=0):
    """A patch of the Dragon's own skin -> the same in water: its gold is foam, its red the deep of it; and what is foam is drawn in strokes along itself."""
    c = c.astype(float); r, g, b = c[..., 0], c[..., 1], c[..., 2]; l = (0.3 * r + 0.55 * g + 0.15 * b) / 255; gold = (r > b + 24) & (g > 90); red = (r > g + 40) & ~gold; v = np.clip(l * 1.25 + 0.04, 0, 1); v = np.where(gold, 0.80 + 0.3 * l, v); v = np.where(red, 0.12, v)
    if v.mean() > 0.62 and min(v.shape) > 1 and nm not in ("north", "south"):
        q = v.T if nm in ("up", "down") else v; m = q.shape[0]; q[:] = 0.96; q[-1] = 0.60      # (along the part: white, and one line of blue under it, which runs on from part to part)
        if m > 3: q[m // 2] = 0.78
    elif not gold.any(): v = v.mean() + (v - v.mean()) * 0.40
    i = v * (len(PAL) - 1); a = np.clip(i.astype(int), 0, len(PAL) - 2); return inked(PAL[a] + (PAL[a + 1] - PAL[a]) * (i - a)[..., None])

# ---------------------------------------------------------------- the model
N, L0 = 60, 0.25                                                       # (joints of its body, and how long each is made)
HEAD = 0.036                                                           # (a dot of the Dragon's head, in blocks)
def girth(u):
    """How thick it is (blocks, from its middle), from its neck (0) to its tail (1): it swells and draws in, as a stroke does, and runs out to a point."""
    return (0.40 + 0.16 * np.sin(np.pi * np.clip(u * 1.5, 0, 1)) + 0.05 * np.sin(u * 23 + 1)) * (1 - np.clip((u - 0.42) / 0.58, 0, 1) ** 1.5 * 0.86)
def model():
    m = K.Mesh(); m.bone("flow", None, (0, 0, 0)); g = random.Random(6)
    for i in range(N):
        r0, r1 = girth(i / N), girth((i + 1) / N); b = m.bone(f"s{i}", "flow", (0, 0, 0)); u0 = M + (i % 16) * PER / 16; u1 = u0 + PER / 16; n = 8
        for k in range(n):                                              # (round it)
            a0, a1 = TAU * k / n, TAU * (k + 1) / n; v0, v1 = (M + ROUND * q / n for q in (k, k + 1)); c = lambda a, r, z: V(r * math.sin(a), r * math.cos(a), -z); m.plate(b, [c(a0, r0, -0.02), c(a0, r1, L0 + 0.05), c(a1, r1, L0 + 0.05), c(a1, r0, -0.02)], (u0, v0, u1, v1), thick=0.05, lap=1.03, wide=1.42)
        for k, (a, hi) in enumerate(((0.10, 0.92), (3.3, 0.48))):      # (what flies off it: along its back most)
            a += 0.30 * math.sin(i * 0.20 + 1.9 * k); h = (0.12 + 1.02 * min(r0, 0.5) / 0.5) * hi * (1.0 + 0.28 * math.sin(i * 0.27 + 2 * k)); top = ROUND + 2 * M + 4 + (k % 3) * (LICK + 4); d = lambda q, z: V(q * math.sin(a), q * math.cos(a), -z); e0, e1 = r0 * 0.80, r1 * 0.80
            m.plate(b, [d(e0 + h, 0), d(e1 + h, L0 + 0.02), d(e1, L0 + 0.02), d(e0, 0)], (u0, top, u1, top + LICK), thick=0.03, lap=1.0, wide=1.72)
    return m
BANDS = {"w": (46, 0.34, 1.90, WIDE), "t": (30, 0.40, 0.72, SLIM)}       # (joints; how long each is made; how broad, in blocks)
def spread(u): return np.clip(u / 0.16, 0.05, 1) ** 0.7 * (1 - 0.94 * np.clip((u - 0.40) / 0.60, 0, 1) ** 1.35)
def bands(m):
    """Each a strip of plates, four across, hollow as a wave is, its crest curling over."""
    for w, (n, l0, broad, high) in BANDS.items():
        step = BPER / round(BPER / (l0 * 62)); y0 = BAND[w][0]; per = round(BPER / step); E = [(0.0, 0.52, 0.30), (0.26, 0.24, 0.05), (0.52, -0.03, -0.04), (0.78, -0.28, -0.02), (1.0, -0.50, 0.10)]      # (down the picture; across; how far it stands off)
        for i in range(n):
            b = m.bone(f"{w}{i}", "flow", (0, 0, 0)); g0, g1 = broad * spread(i / n), broad * spread((i + 1) / n); u0 = M + (i % per) * step; p = lambda e, g, z: V(e[1] * g, e[2] * g, -z)
            for a, c in zip(E, E[1:]): m.plate(b, [p(a, g0, -0.02), p(a, g1, l0 + 0.03), p(c, g1, l0 + 0.03), p(c, g0, -0.02)], (u0, y0 + a[0] * high, u0 + step, y0 + c[0] * high), thick=0.035, lap=1.02, wide=1.36)
def dragon_head(m, tex, top):
    """Its head and all that hangs from it, taken as it is, and dyed. -> how far down the picture it reaches."""
    import azure3d
    T = np.asarray(D.build()[0].convert("RGBA")); B = D.BONES; keep = lambda n: n == "head" or (B[n]["parent"] and keep(B[n]["parent"])) if n not in ("dragon",) else False
    m.bone("hd", "flow", (0, 0, 0)); names = [n for n in B if keep(n)]; k = HEAD * U; x, y, row = 0, top, 0; seen = {}
    for n in names:
        b = B[n]; o = []
        for q in b["cubes"]:
            fs = []
            for nm, (u, v, w, h), nl in q["faces"]:
                a, b_, c, d = int(math.floor(u)), int(math.floor(v)), max(1, int(math.ceil(w))), max(1, int(math.ceil(h))); key = (a, b_, c, d)
                if key not in seen:
                    if x + c + 1 > TW: x, y, row = 0, y + row + 1, 0
                    p = T[b_:b_ + d, a:a + c]; tex[y:y + d, x:x + c, :3] = wet(p[..., :3], nm, len(seen)); tex[y:y + d, x:x + c, 3] = p[..., 3]; seen[key] = (x, y); x += c + 1; row = max(row, d)
                fs.append((nm, (*seen[key], c, d), None))
            o.append(dict(c=q["c"] * k, s=q["s"] * k, F=q["F"], faces=fs))
        m.B["h_" + n] = dict(parent="hd" if n == "head" else "h_" + b["parent"], pivot=np.asarray(b["pivot"], float) * k, rot=tuple(b["rot"]), cubes=o)
    return y + row
def picture_and_model():
    tex = np.zeros((TH, TW, 4), np.uint8); c = strands(); tex[:ROUND + 2 * M, :PER + 2 * M, :3] = inked(c); tex[:ROUND + 2 * M, :PER + 2 * M, 3] = 255; y = ROUND + 2 * M + 4
    for i in range(3): c, a = licks(20 + i); tex[y:y + LICK, :PER + 2 * M, :3] = inked(c); tex[y:y + LICK, :PER + 2 * M, 3] = a * 255; y += LICK + 4
    m = model(); y = dragon_head(m, tex, y); assert y < BAND["w"][0], y
    for w, sd in (("w", 11), ("t", 23)): y0, h = BAND[w]; c, a = band(h, sd); tex[y0:y0 + h, :BPER + 2 * M, :3] = inked(c); tex[y0:y0 + h, :BPER + 2 * M, 3] = a * 255
    bands(m); return tex, m

# ---------------------------------------------------------------- how it goes
POINT = V(0.85, 0.24, -1.95); C = V(0, 0, 12.5)                            # (the point of the spear, drawn back; the middle of where the foes are)
def way(P, step=0.02):
    import flightmove as F; o = F.soft(F.spline(P, step), 0.22, step); o = F.even(o, step); t = np.gradient(o, step, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]; n = np.zeros_like(o); u = V(0, 1, 0)
    for i in range(len(o)): w = unit(V(0, 1, 0) - t[i] * t[i][1]) if abs(t[i][1]) < 0.94 else u; u = unit(u - t[i] * (u @ t[i])); u = unit(u + 0.03 * (w - u)); u = unit(u - t[i] * (u @ t[i])); n[i] = u
    return o, t, n, np.arange(len(o)) * step
def whole():
    coil = [C + V(math.sin(a) * r, y, math.cos(a) * r) for a, r, y in [(-2.3 - 1.35 * TAU * q, 3.0 - 0.6 * q, 2.9 + 5.9 * q) for q in np.linspace(0, 1, 13)]]
    P = [POINT, V(1.35, 0.42, -3.2), V(2.2, 1.1, -3.7), V(2.6, 2.4, -3.2), V(2.2, 3.4, -2.1), V(1.3, 3.75, -0.9), V(0.3, 3.4, 0.1), V(-0.5, 2.65, 0.9), V(-0.85, 2.05, 1.9), V(-0.55, 1.7, 4.2), V(0.2, 1.6, 7.5), V(0.6, 1.5, 11.5), V(2.6, 2.6, 14.8), V(0.4, 3.6, 17.0), V(-2.9, 4.0, 16.0), V(-3.8, 3.7, 13.6), V(-1.2, 3.7, 12.0), V(2.4, 4.0, 12.2), V(4.2, 4.4, 14.0), V(2.2, 4.2, 16.4), V(-1.2, 3.8, 16.4), V(-3.4, 3.2, 14.0)] + coil + [C + V(0.2, 9.0, 1.4), C + V(0.1, 8.3, -0.6), C + V(0, 7.0, -1.0)]
    return P
def at_(S, A_, s): return np.stack([np.interp(s, S, A_[:, k]) for k in range(3)], -1)
def solve(T, P, keys, length, grow, sway=0.10, N=N, nm="s", L0=L0, neck=0.55, roll=None):
    """keys: how far along its head is (s); length: how much of it is out. -> every joint's place, turning and size, at every moment."""
    o, t, nrm, S = way(P); s = curve(keys, T, 0.05)[:, 0] if np.ndim(curve(keys, T, 0.05)) > 1 else curve(keys, T, 0.05); Lg = curve(length, T, 0.05); Lg = Lg[:, 0] if np.ndim(Lg) > 1 else Lg; pos, rot, sc = {}, {}, {}; q = np.linspace(0, 1, N + 1); X = np.zeros((len(T), N + 1, 3)); H = np.zeros((len(T), N + 1, 3))
    for i in range(len(T)):
        L = min(Lg[i], s[i] - 0.02); nk = neck * min(1, L / 2); a = s[i] - nk - max(L - nk, 0.03) * q; a = np.maximum(a, 0); c = at_(S, o, a); h = at_(S, nrm, a); d = at_(S, t, a); w = np.cross(d, h); e = np.minimum(1, q * 5) * np.minimum(1, (1 - q) * 6 if s[i] - L < 0.05 else 1); k = sway * (1 + 2.2 * q); X[i] = c + w * (k * e * np.sin(a * 1.9 - 5.2 * T[i]))[:, None] + h * (0.8 * k * e * np.sin(a * 1.5 - 4.1 * T[i] + 1))[:, None]; H[i] = h
        if roll is not None: g = np.radians(roll(a, T[i]))[:, None]; w /= np.linalg.norm(w, axis=1)[:, None]; H[i] = h * np.cos(g) + w * np.sin(g)
    for j in range(N):
        d = X[:, j] - X[:, j + 1]; l = np.linalg.norm(d, axis=1); d = d / np.maximum(l, 1e-6)[:, None]; h = H[:, j] - d * (H[:, j] * d).sum(1)[:, None]; h /= np.linalg.norm(h, axis=1)[:, None]; z = -d * SEE; y = h * SEE; x = np.cross(y, z); R = np.stack([x, y, z], 2)
        stretch = l / L0; out = np.clip(l / 0.05, 0.02, 1) * grow; fat = out * np.clip(1 / np.sqrt(np.maximum(stretch, 0.2)), 0.62, 1.12) * (1 + 0.10 * np.sin(TAU * (T * 2.6 - j / 9)))      # (drawn out, it is thinner; and it runs through it in pulses)
        pos[f"{nm}{j}"] = X[:, j] * SEE * U; rot[f"{nm}{j}"] = np.array([angles(r) for r in R]); sc[f"{nm}{j}"] = np.stack([fat, fat, np.maximum(stretch, 0.02) * 1.03], 1)
    a = np.maximum(s, 0); c = at_(S, o, np.maximum(a - 0.25, 0)); d = at_(S, o, a + 0.35) - at_(S, o, np.maximum(a - 0.75, 0)); d /= np.linalg.norm(d, axis=1)[:, None]; return dict(T=T, s=s, L=Lg, S=S, o=o, t=t, n=nrm, X=X, pos=pos, rot=rot, sc=sc, c=c, d=d)
def headed(G, look, nod, grow):
    """Where its head is and which way it looks: along its way, or (`look` 0..1) at what is before them."""
    T = G["T"]; n = len(T); R = np.zeros((n, 3)); k = np.zeros(n)
    for i in range(n):
        d = unit(G["d"][i] * (1 - look[i]) + V(0.10 * math.sin(1.7 * T[i]), -0.16 + 0.05 * math.sin(2.6 * T[i]), 1) * look[i]); u = V(0, 1, 0) if abs(d[1]) < 0.9 else G["n"][min(len(G["n"]) - 1, int(G["s"][i] / 0.02))]; z = -d * SEE; y = unit((u - d * (u @ d))) * SEE; R[i] = angles(np.stack([np.cross(y, z), y, z], 1)); k[i] = float(ss((G["s"][i] - 0.3) / 2.2))
    G["pos"]["hd"] = G["c"] * SEE * U; G["rot"]["hd"] = R; G["sc"]["hd"] = np.stack([np.maximum(k, 0.02) * grow] * 3, 1); G["rot"]["h_jaw"] = np.stack([nod, 0 * T, 0 * T], 1); return G
def banded(G, P, keys, length, grow, roll):
    """The two bands: the broad one the way of the spear's point, the thin one after it, about it."""
    T = G["T"]; Q = [p + V(0.75 * math.sin(1.3 * i + 1), 0.55 * math.cos(1.1 * i) + 0.35, 0.5 * math.cos(1.7 * i)) * min(1, i / 3) for i, p in enumerate(P)]; S0, S1 = way(P)[3][-1], way(Q)[3][-1]
    for nm, p, k, lag, part, g in (("w", P, 1.0, 0.0, 1.0, 1.0), ("t", Q, S1 / S0, 0.05, 0.86, 1.0)):
        n, l0 = BANDS[nm][:2]; ks = [(t + lag * (t > 0), min(v * k, k * S0 - 0.05)) for t, v in keys]; B = solve(T, p, ks, [(t, v * part) for t, v in length], grow * g, sway=0.13, N=n, nm=nm, L0=l0, neck=0.0, roll=lambda a, t, nm=nm: roll(a, t) + (28 if nm == "t" else 0))
        for q in ("pos", "rot", "sc"): G[q].update(B[q])
    return G
def marks(P, idx):
    """How far along the way through `P` its points are."""
    o, _, _, S = way(P); out = []; lo = 0
    for i in idx: k = int(np.argmin(np.linalg.norm(o - P[i], axis=1) + 99 * ((S < lo) | (S > lo + 16)))); lo = float(S[k]); out.append(lo)
    return out, float(S[-1]) - 0.1
def flow():
    """(ticks: 0 they go down, and it runs out of the spear; 12 the rush; 18 the cuts; 32 up round them; 42 the lightning; 47 it comes apart)"""
    T = np.arange(0, 2.9, 1 / 30); o, t, n, S = way(whole()); near = lambda p, lo=0, hi=1e9: float(S[np.argmin(np.linalg.norm(o - p, axis=1) + 99 * ((S < lo) | (S > hi)))]); st = near(V(-0.8, 2.12, 1.7)); r = near(V(0.6, 1.5, 11.5), st); w1 = near(V(-3.8, 3.7, 13.6), r); w2 = near(V(2.2, 4.2, 16.4), w1 + 4); up = near(V(-3.4, 3.2, 14.0), w2); end = S[-1] - 0.5
    keys = [(0, 0.05), (0.06, 0.3), (0.40, st * 0.93), (0.52, st), (0.60, st - 0.30), (0.64, st + 0.1), (0.86, r), (1.06, r + (w1 - r) * 0.62), (1.22, w1 + 2.5), (1.42, w2), (1.60, up + 1), (1.84, up + (end - up) * 0.52), (2.08, end - 1.6), (2.30, end - 0.4), (2.9, end)]
    grow = 1 + 0.42 * ss((T - 0.62) / 0.3); G = solve(T, whole(), keys, [(0, 0.1), (0.5, st), (0.62, st + 0.2), (0.9, 17.5), (1.3, 16.0), (1.6, 17.5), (2.1, 21.0), (2.9, 21.4)], grow); look = ss((T - 0.40) / 0.14) * (1 - ss((T - 0.62) / 0.08)); jaw = curve([(0, 10), (0.4, 8), (0.56, 16), (0.66, 40), (0.95, 30), (1.3, 14), (1.6, 34), (2.0, 20), (2.12, 42), (2.9, 40)], T, 0.04); jaw = jaw[:, 0] if np.ndim(jaw) > 1 else jaw; G = headed(G, look, jaw, grow)
    P = [V(0.85, 0.24, -1.95), V(0.3, 0.45, -3.5), V(0.7, 1.2, -4.6), V(2.1, 1.6, -4.7), V(3.2, 1.3, -3.0), V(3.2, 0.9, -0.8), V(3.2, 1.6, 4.0), V(2.9, 0.9, 8.0), V(3.4, 1.2, 10.4),      # 5: beside them, ready; 8: with them
         V(5.0, 2.4, 11.6), V(3.4, 2.5, 13.2), V(-0.6, 1.5, 13.9), V(-5.0, 0.8, 13.0), V(-6.6, 1.0, 11.9), V(-4.8, 1.6, 12.0), V(-0.2, 1.7, 13.2), V(4.8, 2.9, 13.0), V(6.5, 3.2, 11.9), V(4.9, 2.7, 11.4), V(0.4, 1.5, 12.4), V(-4.4, 0.7, 12.7)]      # 12, 16, 20: the three cuts
    P += [C + V(math.sin(a) * q_, y, math.cos(a) * q_) for a, q_, y in [(-1.15 + 1.35 * TAU * q, 5.2 - 1.5 * q, 1.2 + 5.2 * q) for q in np.linspace(0, 1, 14)]]; (a0, a1, a2, c1, c2, c3), e = marks(P, (5, 6, 8, 12, 16, 20))
    return banded(G, P, [(0, 0.05), (0.10, 0.9), (0.40, a0 - 0.4), (0.54, a0), (0.60, a0 - 0.3), (0.64, a0), (0.76, a1), (0.90, a2), (0.96, a2 + 1.4), (1.10, c1), (1.18, c1 + 1.6), (1.30, c2), (1.38, c2 + 1.6), (1.50, c3), (1.62, c3 + 1.8), (1.86, c3 + (e - c3) * 0.6), (2.12, e - 1.2), (2.30, e - 0.3), (2.9, e)], [(0, 0.1), (0.54, a0), (0.62, a0), (0.9, 13.5), (1.2, 15.0), (1.5, 17.5), (2.0, 17.0), (2.9, 17.0)], 0.62 + 0.75 * ss((T - 0.60) / 0.28), lambda a, t: 66 + 24 * np.sin(0.42 * a - 1.2 * t))
def again():
    """Its second rush (ticks: 2 away; 8 there, and at once up round them; 21 the lightning; 26 it comes apart)"""
    c = V(0, 0, 9.0); T = np.arange(0, 1.75, 1 / 30); P = [V(0.8, 0.5, -3.4), V(1.3, 1.3, -2.6), V(0.7, 2.1, -1.0), V(0.1, 1.9, 1.2), V(0.1, 1.5, 4.5), V(0.7, 1.4, 8.0), V(2.4, 1.4, 11.2), V(0.6, 1.5, 12.9), V(-2.4, 1.6, 11.6)] + [c + V(math.sin(a) * r, y, math.cos(a) * r) for a, r, y in [(-1.35 - 1.5 * TAU * q, 3.5 - 1.0 * q, 1.7 + 7.0 * q ** 1.15) for q in np.linspace(0, 1, 14)]] + [c + V(0.2, 9.1, 1.4), c + V(0.1, 8.4, -0.6), c + V(0, 7.1, -1.0)]
    o, t, n, S = way(P); near = lambda p: float(S[np.argmin(np.linalg.norm(o - p, axis=1))]); a = near(V(0.1, 1.9, 1.2)); b = near(V(0.7, 1.4, 8.0)); e = near(V(-2.4, 1.6, 11.6)); end = S[-1] - 0.5
    grow = np.full(len(T), 1.5); G = solve(T, P, [(0, 1.6), (0.10, a), (0.36, b), (0.52, e), (0.80, e + (end - e) * 0.55), (1.06, end - 1.4), (1.25, end - 0.4), (1.75, end)], [(0, 1.5), (0.1, a - 0.1), (0.4, 14.0), (0.7, 18.0), (1.1, 23.0), (1.75, 23.4)], grow); jaw = curve([(0, 36), (0.4, 38), (0.6, 16), (0.95, 22), (1.08, 42), (1.75, 40)], T, 0.04); G = headed(G, 0 * T, jaw[:, 0] if np.ndim(jaw) > 1 else jaw, grow)
    P = [V(0.85, 0.3, -2.4), V(1.7, 0.5, -2.0), V(2.6, 0.8, -0.4), V(3.5, 1.7, 2.0), V(3.5, 1.1, 5.6), V(4.9, 1.9, 9.0), V(2.8, 1.4, 12.6), V(-1.2, 1.1, 13.4), V(-4.8, 2.0, 11.6)] + [c + V(math.sin(a) * q_, y, math.cos(a) * q_) for a, q_, y in [(-1.6 + 1.5 * TAU * q, 5.0 - 1.2 * q, 2.4 + 6.0 * q) for q in np.linspace(0, 1, 15)]]; (a0, a1, a2), e = marks(P, (2, 4, 8))
    return banded(G, P, [(0, 0.8), (0.10, a0), (0.38, a1), (0.56, a2), (0.82, a2 + (e - a2) * 0.55), (1.08, e - 1.2), (1.25, e - 0.3), (1.75, e)], [(0, 0.7), (0.1, a0), (0.4, 12.0), (0.7, 17.0), (1.75, 18.0)], np.full(len(T), 1.55), lambda a, t: 66 + 24 * np.sin(0.42 * a - 1.2 * t))
def pose(G, t):
    i = min(len(G["T"]) - 1, int(round(t / G["T"][1]))); p = {n: tuple(v[i]) for n, v in G["rot"].items()}
    for n, v in G["pos"].items(): p[("position", n)] = v[i]
    for n, v in G["sc"].items(): p[("scale", n)] = v[i]
    return p
def verts(m, p, tex=None):
    W = K.world(m.B, p); VV, UV, Q = [], [], []
    for n, b in m.B.items():
        for q in b["cubes"]:
            for nm, (u, v, w, h), _ in q["faces"]:
                loc = np.array(D.CORN[nm], float) * q["s"] / 2; r = (q["c"] + loc @ q["F"].T) * [-1, 1, 1]; i = 4 * len(VV); VV.append((W[n][:3, :3] @ r.T).T + W[n][:3, 3]); e = 0.02; UV.append([[u + e, v + e * np.sign(h)], [u + w - e * np.sign(w), v + e * np.sign(h)], [u + w - e * np.sign(w), v + h - e * np.sign(h)], [u + e, v + h - e * np.sign(h)]]); Q.append([i, i + 1, i + 2, i + 3])
    return np.concatenate(VV) / U, np.concatenate(UV), np.array(Q)

# ---------------------------------------------------------------- into the packs
FRAMES, TEARS = 6, 4                                                   # (the water running in it; how it comes apart)
ACTS = {"flow_dragon": (flow, 2.10, 2.32, 2.85), "flow_again": (again, 1.08, 1.30, 1.70)}      # (the lightning in it; it begins to come apart; it is gone)
def skins(tex):
    o = {}
    for i in range(FRAMES):
        t = tex.copy(); d = -(PER * i // FRAMES)
        for y0, y1 in [(0, ROUND + 2 * M)] + [(ROUND + 2 * M + 4 + q * (LICK + 4), ROUND + 2 * M + 4 + q * (LICK + 4) + LICK) for q in range(3)]: k = tex[y0:y1, M:M + PER]; t[y0:y1, :PER + 2 * M] = k[:, (np.arange(PER + 2 * M) - M - d) % PER]
        for y0, h in BAND.values(): k = tex[y0:y0 + h, M:M + BPER]; t[y0:y0 + h, :BPER + 2 * M] = k[:, (np.arange(BPER + 2 * M) - M + BPER * i // FRAMES) % BPER]
        o["default" if i == 0 else f"f{i}"] = t
    lift = {tuple(int(v) for v in PAL[i]): PAL[min(len(PAL) - 1, i + 4 + (i > 2))] for i in range(len(PAL))}; h = tex.copy(); c = h[..., :3].reshape(-1, 3)
    for a, b in lift.items(): h[..., :3].reshape(-1, 3)[(tex[..., :3].reshape(-1, 3) == a).all(1)] = b
    o["hot"] = h; yy, xx = np.mgrid[0:TH, 0:TW].astype(float); n = fbm(xx * 0.035, yy * 0.30, 7, 3); q = slice(ROUND + 2 * M + 4 + 3 * (LICK + 4), BAND["w"][0]); n[q] = fbm(xx * 0.11, yy * 0.11, 9, 3)[q]; n = np.argsort(np.argsort(n.ravel())).reshape(n.shape) / n.size      # (it tears along itself, in strokes)
    for i in range(1, TEARS + 1): t = tex.copy(); p = i / (TEARS + 0.6); t[n < p + 0.10, :3] = WHITE; t[n < p, 3] = 0; o[f"t{i}"] = t
    return o
def controller():
    A_ = ["Texture.default"] + [f"Texture.f{i}" for i in range(1, FRAMES)] + ["Texture.hot"] + [f"Texture.t{i}" for i in range(1, TEARS + 1)]
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.bw.flowing": {"arrays": {"textures": {"Array.flow": A_}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Array.flow[variable.skin]"], "ignore_lighting": True}}}
def track(G, bolt):
    """For the script: where its head is at every tick, and where its body lies when the lightning runs through it (from its tail)."""
    t = np.arange(0, G["T"][-1], 0.05); H = np.stack([np.interp(t, G["T"], G["c"][:, k]) for k in range(3)], 1); i = int(bolt * 30); return {"head": [round(float(v), 2) for v in H.ravel()], "body": [round(float(v), 2) for v in G["X"][i][::-6].ravel()]}
def write(rp, bp):
    tex, m = picture_and_model(); m.B = {"facing": dict(parent=None, pivot=V(0, 0, 0), rot=(0, 0, 0), cubes=[]), **m.B}; m.B["flow"]["parent"] = "facing"; K.TW, K.TH = TW, TH; js = {}
    load = lambda *p: open(os.path.join(*p), encoding="utf-8").read(); save = lambda o, *p, **k: json.dump(o, open(os.path.join(*p), "w", encoding="utf-8"), ensure_ascii=False, **k); tight = dict(separators=(",", ":")); sk = skins(tex)
    for n, t in sk.items(): Image.fromarray(t, "RGBA").save(os.path.join(rp, "textures", "entity", "bw_flow_dragon" + ("" if n == "default" else "_" + n) + ".png"), optimize=True)
    save(m.geo("flow_dragon", (80, 40)), rp, "models", "entity", "bw_flow_dragon.geo.json", **tight); save(controller(), rp, "render_controllers", "bw_flowing.render_controllers.json", indent=1)
    for name, (fn, bolt, tear, gone) in ACTS.items():
        G = fn(); B = bake(G["T"], G["rot"], tol=1.0); P_ = {n: {"position": keyed(G["T"], np.asarray(v) * [-1, 1, 1], 0.14)} for n, v in G["pos"].items()}; C_ = {n: {"scale": keyed(G["T"], v, 0.02, 3)} for n, v in G["sc"].items()}      # (near enough: a sixtieth of a block; and it is a third of the size)
        for q in (P_, C_):
            for n, v in q.items(): B.setdefault(n, {}).update(v)
        for n in m.B:
            if n[-2:] in ("_1", "_2", "_3") or n[-1] in "123" and "whisker" in n: k = 5 if n[-1] == "1" else 8; a = 40 * int(n[-1]) + (90 if "R" in n else 0) + 17 * (sum(map(ord, n)) % 7); B[n] = {"rotation": [f"{k} * math.sin(query.life_time * 420 - {a})", f"{k * 0.7:.1f} * math.sin(query.life_time * 330 - {a + 50})", 0]}
        B["facing"] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}; save({"format_version": "1.8.0", "animations": {f"animation.bw.{name}.live": {"animation_length": round(float(G["T"][-1]), 3), "loop": "hold_on_last_frame", "bones": B}}}, rp, "animations", f"bw_{name}.animation.json", **tight)
        e = json.loads(load(rp, "entity", "bw_sky_sea.entity.json").replace("sky_sea", name)); d = e["minecraft:client_entity"]["description"]; d["geometry"] = {"default": "geometry.bw.flow_dragon"}; d["textures"] = {n: "textures/entity/bw_flow_dragon" + ("" if n == "default" else "_" + n) for n in sk}; d["render_controllers"] = ["controller.render.bw.flowing"]
        d["scripts"]["pre_animation"] = [x for x in d["scripts"]["pre_animation"] if "variable.skin" not in x and "variable.tear" not in x] + [f"variable.tear = math.max(query.property('bw:burn'), math.clamp((query.life_time - {tear}) / {gone - tear:.2f}, 0, 1));", f"variable.skin = variable.tear > 0.01 ? {FRAMES + 1} + math.min({TEARS - 1}, math.floor(variable.tear * {TEARS})) : (query.life_time > {bolt} && query.life_time < {bolt + 0.2:.2f} && math.mod(math.floor(query.life_time * 20), 2) < 1 ? {FRAMES} : math.mod(math.floor(query.life_time * 12), {FRAMES}));"]; save(e, rp, "entity", f"bw_{name}.entity.json", indent=1)
        b = json.loads(load(bp, "entities", "sky_sea.json").replace("sky_sea", name)); q = b["minecraft:entity"]; q["description"]["properties"]["bw:burn"] = {"type": "float", "range": [0.0, 1.0], "default": 0.0, "client_sync": True}; q["components"]["minecraft:timer"]["time"] = gone + 0.3; save(b, bp, "entities", f"{name}.json", indent=1); js[name] = {"bolt": round(bolt * 20), "tear": round(tear * 20), "life": gone, **track(G, bolt)}
        for l, w in (("en_US", "The Flowing Dragon"), ("ko_KR", "유룡")):
            t = load(rp, "texts", l + ".lang")
            if f"entity.bw:{name}.name=" not in t: open(os.path.join(rp, "texts", l + ".lang"), "w", encoding="utf-8").write(t.rstrip("\n") + f"\nentity.bw:{name}.name={w}\n")
    open(os.path.join(bp, "scripts", "flowpath.js"), "w").write("// Generated by tools/waterdragon3d.py: 유룡 - where its head is at every tick (x to the wielder's right, y up, z ahead; blocks, at full size), and where its body lies as the lightning runs through it, from the tail.\nexport const FLOW = " + json.dumps(js, **tight) + ";\n"); return m
if __name__ == "__main__": m = write(*sys.argv[1:3]); print(m.cubes(), "parts,", len(m.B), "bones")
