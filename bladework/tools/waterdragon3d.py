"""The flowing dragon (유룡; azure.js azureFlow), in the round: the water that runs from the point of the spear, and is a dragon. bw:flow_dragon, the whole of the art; bw:flow_again, its second rush.
The cuts of the spear are waves too (bw:flow_rush, flow_cut_r, flow_cut_l, flow_rise): each one stroke of the brush, along the very way the point goes, thin where it begins and where it ends.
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
CW, CH = 512, 256; WIDE = 128                                          # (the picture of the cuts: two of them, one above the other)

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
def slash(seed, k=3):
    """One stroke: a wave cut out of the water. (The point of it to the left.) Its outer edge, above, is the cut: one clean line of foam, breaking into claws behind its front; under that long strokes, pale to dark, which run out one before another towards its tail, and it is the bare air between them."""
    w, h = CW * k, WIDE * k; P = SA.Pic(w, h); r = random.Random(seed); u = np.linspace(0, 1, 150); x = (6 + 498 * u) * k
    body = u ** 0.85 * (1 - u) ** 1.45; body = body / body.max(); edge = (0.36 - 0.10 * np.sin(np.pi * u ** 0.8)) * h; thick = 0.52 * h * body      # (how broad; its outer edge; inward from it)
    n = 9; tone = (WHITE, CY, AZ, CY, AZ, ROYAL, DEEP, ROYAL, NAVY); ends = (1.0, 0.97, 0.90, 0.99, 0.80, 0.93, 0.70, 0.84, 0.60)
    def way_(g, a, b): o = (u >= a) & (u <= b); t = (u[o] - a) / (b - a); return o, t, np.stack([x[o], edge[o] + thick[o] * g + 0.010 * h * np.sin(u[o] * 9 + 7 * g)], 1)
    for i in reversed(range(n)):
        g = (i + 0.3) / n; o, t, q = way_(g, 0.012 * i, ends[i]); e = (thick[o] / n * 0.86 + 0.5 * k) * np.clip((1 - t) / 0.34, 0, 1) ** 0.75 * np.clip(t / 0.05, 0.1, 1) + 0.25; P.draw(q, e + 1.0 * k, INK)
    for i in reversed(range(n)):
        g = (i + 0.3) / n; o, t, q = way_(g, 0.012 * i, ends[i]); e = (thick[o] / n * 0.86 + 0.5 * k) * np.clip((1 - t) / 0.34, 0, 1) ** 0.75 * np.clip(t / 0.05, 0.1, 1) + 0.25; P.draw(q, e, tone[i])
    for j in range(7): g, a = r.uniform(0.12, 0.92), r.uniform(0.08, 0.40); o, t, q = way_(g, a, a + r.uniform(0.22, 0.42)); P.draw(q, r.uniform(0.7, 1.3) * k * np.sin(np.pi * t) ** 0.8 + 0.1, (LCY, WHITE, ROYAL, CY, NAVY)[j % 5])
    for q, z, st in ((0.0, 0.62, 19), (0.03, 0.98, 27)):               # (its foam: one crest, rising behind its front and running out)
        o = (u > 0.07) & (u < (0.74 if q == 0 else 0.46)); t = (u[o] - u[o][0]) / (u[o][-1] - u[o][0]); SA.spume(P, np.stack([x[o], edge[o] + q * h], 1), z * k * np.sin(np.pi * t ** 0.7) ** 0.8 + 0.02, -1, seed + int(q * 100), st * k, (w / 2, h * 4))
    P.grain(); c, a = P.small(CW, WIDE); a = a > 0.45; a[0] = a[-1] = False; return c, a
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
CUT, ROOT = 28, "cut"                                                  # (joints of a stroke)
def stroke():
    m = K.Mesh(); m.bone(ROOT, None, (0, 0, 0)); E = [(0.0, 0.40, 0.20), (0.25, 0.16, 0.05), (0.5, -0.10, -0.03), (0.75, -0.36, -0.02), (1.0, -0.60, 0.06)]      # (down the picture; across, blocks to one of breadth; how far it stands off)
    for v in range(2):
        for i in range(CUT):
            b = m.bone(f"c{v}_{i}", ROOT, (0, 0, 0)); u0, u1 = 6 + 498 * i / CUT, 6 + 498 * (i + 1) / CUT; p = lambda e, z: V(e[1], e[2], -z)
            for a, c in zip(E, E[1:]): m.plate(b, [p(a, 0), p(a, L0), p(c, L0), p(c, 0)], (u0, (v + a[0]) * WIDE, u1, (v + c[0]) * WIDE), thick=0.03, lap=1.02, wide=1.22)
    return m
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
    m = model(); y = dragon_head(m, tex, y); assert y < TH, y
    return tex, m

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
def solve(T, P, keys, length, grow, sway=0.10):
    """keys: how far along its head is (s); length: how much of it is out. -> every joint's place, turning and size, at every moment."""
    o, t, nrm, S = way(P); s = curve(keys, T, 0.05)[:, 0] if np.ndim(curve(keys, T, 0.05)) > 1 else curve(keys, T, 0.05); Lg = curve(length, T, 0.05); Lg = Lg[:, 0] if np.ndim(Lg) > 1 else Lg; pos, rot, sc = {}, {}, {}; q = np.linspace(0, 1, N + 1); X = np.zeros((len(T), N + 1, 3)); H = np.zeros((len(T), N + 1, 3))
    for i in range(len(T)):
        L = min(Lg[i], s[i] - 0.02); nk = 0.55 * min(1, L / 2); a = s[i] - nk - max(L - nk, 0.03) * q; a = np.maximum(a, 0); c = at_(S, o, a); h = at_(S, nrm, a); d = at_(S, t, a); w = np.cross(d, h); e = np.minimum(1, q * 5) * np.minimum(1, (1 - q) * 6 if s[i] - L < 0.05 else 1); k = sway * (1 + 2.2 * q); X[i] = c + w * (k * e * np.sin(a * 1.9 - 5.2 * T[i]))[:, None] + h * (0.8 * k * e * np.sin(a * 1.5 - 4.1 * T[i] + 1))[:, None]; H[i] = h
    for j in range(N):
        d = X[:, j] - X[:, j + 1]; l = np.linalg.norm(d, axis=1); d = d / np.maximum(l, 1e-6)[:, None]; h = H[:, j] - d * (H[:, j] * d).sum(1)[:, None]; h /= np.linalg.norm(h, axis=1)[:, None]; z = -d * SEE; y = h * SEE; x = np.cross(y, z); R = np.stack([x, y, z], 2)
        stretch = l / L0; out = np.clip(l / 0.05, 0.02, 1) * grow; fat = out * np.clip(1 / np.sqrt(np.maximum(stretch, 0.2)), 0.62, 1.12) * (1 + 0.10 * np.sin(TAU * (T * 2.6 - j / 9)))      # (drawn out, it is thinner; and it runs through it in pulses)
        pos[f"s{j}"] = X[:, j] * SEE * U; rot[f"s{j}"] = np.array([angles(r) for r in R]); sc[f"s{j}"] = np.stack([fat, fat, np.maximum(stretch, 0.02) * 1.03], 1)
    a = np.maximum(s, 0); c = at_(S, o, np.maximum(a - 0.25, 0)); d = at_(S, o, a + 0.35) - at_(S, o, np.maximum(a - 0.75, 0)); d /= np.linalg.norm(d, axis=1)[:, None]; return dict(T=T, s=s, L=Lg, S=S, o=o, t=t, n=nrm, X=X, pos=pos, rot=rot, sc=sc, c=c, d=d)
def headed(G, look, nod, grow):
    """Where its head is and which way it looks: along its way, or (`look` 0..1) at what is before them."""
    T = G["T"]; n = len(T); R = np.zeros((n, 3)); k = np.zeros(n)
    for i in range(n):
        d = unit(G["d"][i] * (1 - look[i]) + V(0.10 * math.sin(1.7 * T[i]), -0.16 + 0.05 * math.sin(2.6 * T[i]), 1) * look[i]); u = V(0, 1, 0) if abs(d[1]) < 0.9 else G["n"][min(len(G["n"]) - 1, int(G["s"][i] / 0.02))]; z = -d * SEE; y = unit((u - d * (u @ d))) * SEE; R[i] = angles(np.stack([np.cross(y, z), y, z], 1)); k[i] = float(ss((G["s"][i] - 0.3) / 2.2))
    G["pos"]["hd"] = G["c"] * SEE * U; G["rot"]["hd"] = R; G["sc"]["hd"] = np.stack([np.maximum(k, 0.02) * grow] * 3, 1); G["rot"]["h_jaw"] = np.stack([nod, 0 * T, 0 * T], 1); return G
def arc(a0, a1, r0, tilt, up=(0.9, 0.9), lift=50):
    """A swing about them (blocks; angles from straight ahead, to the right; `tilt`: how high its two ends are). -> the way, and which way its foam looks."""
    q = np.linspace(0, 1, 60); a = np.radians(a0 + (a1 - a0) * q); o = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); y = tilt[0] + (tilt[1] - tilt[0]) * q; r_ = r0 * (0.90 + 0.10 * np.sin(np.pi * q)); P = o * r_[:, None]; P[:, 1] = y; c, s_ = math.cos(math.radians(lift)), math.sin(math.radians(lift)); return P, o * c + V(0, 1, 0) * s_
def rising_():
    """From low before them on the right, up over them to the left."""
    q = np.linspace(0, 1, 60); a = np.radians(-24 + 176 * q); o = np.stack([np.cos(a), np.sin(a), 0.30 * np.sin(a)], 1); P = V(-0.2, 1.5, 2.2) + o * V(3.9, 3.7, 3.7); return P, unit_(o + V(0, 0, 0.45))
def rushing():
    """Beside them, the way they go."""
    q = np.linspace(0, 1, 60); P = np.stack([0.9 + 1.9 * ss(q / 0.35) + 0.25 * np.sin(q * 6), 0.55 + 0.55 * q + 0.22 * np.sin(q * 7), -1.4 + 13.4 * q], 1); return P, np.tile(unit(V(0.75, 0.66, 0)), (60, 1))
def unit_(a): return a / np.linalg.norm(a, axis=1)[:, None]
CUTS = {"flow_rush": (rushing, 0, 1.0, 0.32, 0.34, 0.70), "flow_cut_r": (lambda: arc(-118, 104, 4.5, (0.5, 2.8)), 0, 2.15, 0.17, 0.24, 0.62), "flow_cut_l": (lambda: arc(112, -112, 4.7, (3.0, 0.5)), 1, 2.15, 0.20, 0.27, 0.66), "flow_rise": (rising_, 0, 2.2, 0.17, 0.26, 0.66)}      # (its way; which picture; how broad; it is drawn; it begins to come apart; it is gone: seconds)
def drawn(name):
    """The stroke as it is drawn: its front goes the whole way at once, its tail lets go and comes after a little; and all of it goes on outward, slower and slower."""
    fn, v, broad, took, tear, gone = CUTS[name]; P, f = fn(); S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); T = np.arange(0, gone + 0.05, 1 / 40); e = np.clip(T / took, 0, 1); head = S[-1] * (0.06 + 0.94 * (1 - (1 - e) ** 1.7)); tail = S[-1] * 0.16 * ss((T - took * 0.5) / 0.4); G = dict(T=T, pos={}, rot={}, sc={}); q = np.linspace(0, 1, CUT + 1)
    X = np.zeros((len(T), CUT + 1, 3)); F = np.zeros((len(T), CUT + 1, 3))
    for i in range(len(T)): a = head[i] - (head[i] - tail[i]) * q; X[i] = at_(S, P, a); F[i] = at_(S, f, a)
    for w in range(2):
        for j in range(CUT):
            d = X[:, j] - X[:, j + 1]; l = np.linalg.norm(d, axis=1); d = d / l[:, None]; g = F[:, j] - d * (F[:, j] * d).sum(1)[:, None]; g = unit_(g); z = -d * SEE; x = g * SEE; y = np.cross(z, x); n = f"c{w}_{j}"; on = float(w == v); G["rot"][n] = np.array([angles(R_) for R_ in np.stack([x, y, z], 2)]) * on; G["pos"][n] = X[:, j] * SEE * U * on; G["sc"][n] = np.stack([broad * (0.7 + 0.3 * e), broad * (0.7 + 0.3 * e), l / L0 * 1.02], 1) * on
    go = 1 + 0.20 * (1 - np.exp(-3.5 * np.maximum(0, T - took * 0.6))) * (name != "flow_rush"); G["sc"][ROOT] = np.stack([go, 1 + (go - 1) * 0.3, go], 1); return G
def cut_skins():
    tex = np.zeros((CH, CW, 4), np.uint8)
    for v, sd in enumerate((11, 29)): c, a = slash(sd); tex[v * WIDE:(v + 1) * WIDE, :, :3] = inked(c); tex[v * WIDE:(v + 1) * WIDE, :, 3] = a * 255
    o = {"default": tex}; yy, xx = np.mgrid[0:CH, 0:CW].astype(float); n = fbm(xx * 0.016, yy * 0.34, 17, 3); n = np.argsort(np.argsort(n.ravel())).reshape(n.shape) / n.size; n = 0.62 * n + 0.38 * (1 - xx / CW) - 0.10 * (yy % WIDE < 40); n = np.argsort(np.argsort(n.ravel())).reshape(n.shape) / n.size      # (as a brush runs dry: from its tail, along itself)
    for i in range(1, 6): t = tex.copy(); t[n < i / 5.7, 3] = 0; o[f"t{i}"] = t
    return o
def flow():
    """(ticks: 0 they go down, and it runs out of the spear; 12 the rush; 18 the cuts; 32 up round them; 42 the lightning; 47 it comes apart)"""
    T = np.arange(0, 2.9, 1 / 30); o, t, n, S = way(whole()); near = lambda p, lo=0, hi=1e9: float(S[np.argmin(np.linalg.norm(o - p, axis=1) + 99 * ((S < lo) | (S > hi)))]); st = near(V(-0.8, 2.12, 1.7)); r = near(V(0.6, 1.5, 11.5), st); w1 = near(V(-3.8, 3.7, 13.6), r); w2 = near(V(2.2, 4.2, 16.4), w1 + 4); up = near(V(-3.4, 3.2, 14.0), w2); end = S[-1] - 0.5
    keys = [(0, 0.05), (0.06, 0.3), (0.40, st * 0.93), (0.52, st), (0.60, st - 0.30), (0.64, st + 0.1), (0.86, r), (1.06, r + (w1 - r) * 0.62), (1.22, w1 + 2.5), (1.42, w2), (1.60, up + 1), (1.84, up + (end - up) * 0.52), (2.08, end - 1.6), (2.30, end - 0.4), (2.9, end)]
    grow = 1 + 0.42 * ss((T - 0.62) / 0.3); G = solve(T, whole(), keys, [(0, 0.1), (0.5, st), (0.62, st + 0.2), (0.9, 17.5), (1.3, 16.0), (1.6, 17.5), (2.1, 21.0), (2.9, 21.4)], grow); look = ss((T - 0.40) / 0.14) * (1 - ss((T - 0.62) / 0.08)); jaw = curve([(0, 10), (0.4, 8), (0.56, 16), (0.66, 40), (0.95, 30), (1.3, 14), (1.6, 34), (2.0, 20), (2.12, 42), (2.9, 40)], T, 0.04); jaw = jaw[:, 0] if np.ndim(jaw) > 1 else jaw; return headed(G, look, jaw, grow)
def again():
    """Its second rush (ticks: 2 away; 8 there, and at once up round them; 21 the lightning; 26 it comes apart)"""
    c = V(0, 0, 9.0); T = np.arange(0, 1.75, 1 / 30); P = [V(0.8, 0.5, -3.4), V(1.3, 1.3, -2.6), V(0.7, 2.1, -1.0), V(0.1, 1.9, 1.2), V(0.1, 1.5, 4.5), V(0.7, 1.4, 8.0), V(2.4, 1.4, 11.2), V(0.6, 1.5, 12.9), V(-2.4, 1.6, 11.6)] + [c + V(math.sin(a) * r, y, math.cos(a) * r) for a, r, y in [(-1.35 - 1.5 * TAU * q, 3.5 - 1.0 * q, 1.7 + 7.0 * q ** 1.15) for q in np.linspace(0, 1, 14)]] + [c + V(0.2, 9.1, 1.4), c + V(0.1, 8.4, -0.6), c + V(0, 7.1, -1.0)]
    o, t, n, S = way(P); near = lambda p: float(S[np.argmin(np.linalg.norm(o - p, axis=1))]); a = near(V(0.1, 1.9, 1.2)); b = near(V(0.7, 1.4, 8.0)); e = near(V(-2.4, 1.6, 11.6)); end = S[-1] - 0.5
    grow = np.full(len(T), 1.5); G = solve(T, P, [(0, 1.6), (0.10, a), (0.36, b), (0.52, e), (0.80, e + (end - e) * 0.55), (1.06, end - 1.4), (1.25, end - 0.4), (1.75, end)], [(0, 1.5), (0.1, a - 0.1), (0.4, 14.0), (0.7, 18.0), (1.1, 23.0), (1.75, 23.4)], grow); jaw = curve([(0, 36), (0.4, 38), (0.6, 16), (0.95, 22), (1.08, 42), (1.75, 40)], T, 0.04); return headed(G, 0 * T, jaw[:, 0] if np.ndim(jaw) > 1 else jaw, grow)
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
        o["default" if i == 0 else f"f{i}"] = t
    lift = {tuple(int(v) for v in PAL[i]): PAL[min(len(PAL) - 1, i + 4 + (i > 2))] for i in range(len(PAL))}; h = tex.copy(); c = h[..., :3].reshape(-1, 3)
    for a, b in lift.items(): h[..., :3].reshape(-1, 3)[(tex[..., :3].reshape(-1, 3) == a).all(1)] = b
    o["hot"] = h; yy, xx = np.mgrid[0:TH, 0:TW].astype(float); n = fbm(xx * 0.035, yy * 0.30, 7, 3); q = slice(ROUND + 2 * M + 4 + 3 * (LICK + 4), None); n[q] = fbm(xx * 0.11, yy * 0.11, 9, 3)[q]; n = np.argsort(np.argsort(n.ravel())).reshape(n.shape) / n.size      # (it tears along itself, in strokes)
    for i in range(1, TEARS + 1): t = tex.copy(); p = i / (TEARS + 0.6); t[n < p + 0.10, :3] = WHITE; t[n < p, 3] = 0; o[f"t{i}"] = t
    return o
def controller():
    A_ = ["Texture.default"] + [f"Texture.f{i}" for i in range(1, FRAMES)] + ["Texture.hot"] + [f"Texture.t{i}" for i in range(1, TEARS + 1)]
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.bw.flowing": {"arrays": {"textures": {"Array.flow": A_}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Array.flow[variable.skin]"], "ignore_lighting": True}, "controller.render.bw.flow_cut": {"arrays": {"textures": {"Array.cut": ["Texture.default"] + [f"Texture.t{i}" for i in range(1, 6)]}}, "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Array.cut[variable.skin]"], "ignore_lighting": True}}}
def track(G, bolt):
    """For the script: where its head is at every tick, and where its body lies when the lightning runs through it (from its tail)."""
    t = np.arange(0, G["T"][-1], 0.05); H = np.stack([np.interp(t, G["T"], G["c"][:, k]) for k in range(3)], 1); i = int(bolt * 30); return {"head": [round(float(v), 2) for v in H.ravel()], "body": [round(float(v), 2) for v in G["X"][i][::-6].ravel()]}
def write(rp, bp):
    tex, m = picture_and_model(); m.B = {"facing": dict(parent=None, pivot=V(0, 0, 0), rot=(0, 0, 0), cubes=[]), **m.B}; m.B["flow"]["parent"] = "facing"; K.TW, K.TH = TW, TH; js = {}
    load = lambda *p: open(os.path.join(*p), encoding="utf-8").read(); save = lambda o, *p, **k: json.dump(o, open(os.path.join(*p), "w", encoding="utf-8"), ensure_ascii=False, **k); tight = dict(separators=(",", ":")); sk = skins(tex)
    for n, t in sk.items(): Image.fromarray(t, "RGBA").save(os.path.join(rp, "textures", "entity", "bw_flow_dragon" + ("" if n == "default" else "_" + n) + ".png"), optimize=True)
    save(m.geo("flow_dragon", (80, 40)), rp, "models", "entity", "bw_flow_dragon.geo.json", **tight); save(controller(), rp, "render_controllers", "bw_flowing.render_controllers.json", indent=1)
    for name, (fn, bolt, tear, gone) in ACTS.items():
        G = fn(); B = bake(G["T"], G["rot"], tol=1.0); P_ = {n: {"position": keyed(G["T"], np.asarray(v) * [-1, 1, 1], 0.14)} for n, v in G["pos"].items()}; C_ = {n: {"scale": keyed(G["T"], v, 0.02, 3)} for n, v in G["sc"].items()}      # (near enough: a sixtieth of a block)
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
    cs = stroke(); cs.B = {"facing": dict(parent=None, pivot=V(0, 0, 0), rot=(0, 0, 0), cubes=[]), **cs.B}; cs.B[ROOT]["parent"] = "facing"; K.TW, K.TH = CW, CH; save(cs.geo("flow_cut", (24, 14)), rp, "models", "entity", "bw_flow_cut.geo.json", **tight); ck = cut_skins()
    for n, t in ck.items(): Image.fromarray(t, "RGBA").save(os.path.join(rp, "textures", "entity", "bw_flow_cut" + ("" if n == "default" else "_" + n) + ".png"), optimize=True)
    for name, (_, v, _, _, tear, gone) in CUTS.items():
        G = drawn(name); on = lambda n: n == ROOT or n.startswith(f"c{v}"); B = bake(G["T"], {n: a for n, a in G["rot"].items() if on(n)}, tol=1.0)
        for n, a in G["pos"].items(): on(n) and B[n].update(position=keyed(G["T"], a * [-1, 1, 1], 0.10))
        for n, a in G["sc"].items(): B.setdefault(n, {})["scale"] = keyed(G["T"], a, 0.02, 3) if on(n) else 0
        B["facing"] = {"rotation": [0, "variable.yaw - query.body_y_rotation", 0]}; save({"format_version": "1.8.0", "animations": {f"animation.bw.{name}.live": {"animation_length": round(float(G["T"][-1]), 3), "loop": "hold_on_last_frame", "bones": B}}}, rp, "animations", f"bw_{name}.animation.json", **tight)
        e = json.loads(load(rp, "entity", "bw_sky_sea.entity.json").replace("sky_sea", name)); d = e["minecraft:client_entity"]["description"]; d["geometry"] = {"default": "geometry.bw.flow_cut"}; d["textures"] = {n: "textures/entity/bw_flow_cut" + ("" if n == "default" else "_" + n) for n in ck}; d["render_controllers"] = ["controller.render.bw.flow_cut"]
        d["scripts"]["pre_animation"] = [x for x in d["scripts"]["pre_animation"] if "variable.skin" not in x and "variable.tear" not in x] + [f"variable.skin = math.clamp(math.ceil((query.life_time - {tear}) / {(gone - tear) / 5:.3f}), 0, 5);"]; save(e, rp, "entity", f"bw_{name}.entity.json", indent=1)
        b = json.loads(load(bp, "entities", "sky_sea.json").replace("sky_sea", name)); b["minecraft:entity"]["components"]["minecraft:timer"]["time"] = gone + 0.2; save(b, bp, "entities", f"{name}.json", indent=1)
        for l, w in (("en_US", "The Wave Cut"), ("ko_KR", "파도 베기")):
            t = load(rp, "texts", l + ".lang")
            if f"entity.bw:{name}.name=" not in t: open(os.path.join(rp, "texts", l + ".lang"), "w", encoding="utf-8").write(t.rstrip("\n") + f"\nentity.bw:{name}.name={w}\n")
    open(os.path.join(bp, "scripts", "flowpath.js"), "w").write("// Generated by tools/waterdragon3d.py: 유룡 - where its head is at every tick (x to the wielder's right, y up, z ahead; blocks, at full size), and where its body lies as the lightning runs through it, from the tail.\nexport const FLOW = " + json.dumps(js, **tight) + ";\n"); return m
if __name__ == "__main__": m = write(*sys.argv[1:3]); print(m.cubes(), "parts,", len(m.B), "bones")
