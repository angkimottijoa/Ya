"""Rex's Masterworks (렉스의 명작) in dots, and in the round. Line Age came with a picture of each, given one thickness all over; here the same
picture - its outline, its colours, its horns and stones - is given a body: a shaft is round, a blade is a lens, a hammer's head is a block, an orb is an
orb with its claws standing about it on every side. The solid is made of dots, one colour each, light and shadow laid into the picture's own colours, and
then cut into as few boxes as will hold it, their faces carrying the dots.

    python3 tools/rexdot.py out.png [name ...]
"""
import io, json, math, os, re, sys, zipfile
import numpy as np
from PIL import Image, ImageDraw
import dragon3d as D
import spectacle3d                                                       # (first: the others hang on it)
import rex3d as R
import print3d

PX = 0.28; GAME = {"east": "west", "west": "east"}
NAMES = list(R.WEAPONS)

class ndimage:
    """The few things wanted of an image library, in numpy."""
    @staticmethod
    def distance_transform_edt(on):
        o = np.pad(on, 1); H, W = o.shape; rim = np.argwhere(~o & (np.pad(o, 1)[:-2, 1:-1] | np.pad(o, 1)[2:, 1:-1] | np.pad(o, 1)[1:-1, :-2] | np.pad(o, 1)[1:-1, 2:])); out = np.zeros((H, W)); p = np.argwhere(o); out[tuple(p.T)] = np.sqrt(((p[:, None] - rim[None]) ** 2).sum(-1).min(1)); return out[1:-1, 1:-1]
    @staticmethod
    def maximum_filter(a, k): p = np.pad(a, 1); return np.max([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 0)
    @staticmethod
    def _run(a, w):
        r = len(w) // 2
        for ax in range(a.ndim): p = [(0, 0)] * a.ndim; p[ax] = (r, r); q = np.pad(a, p); a = sum(v * np.take(q, range(i, i + a.shape[ax]), axis=ax) for i, v in enumerate(w))
        return a
    @staticmethod
    def gaussian_filter(a, s): w = np.exp(-np.arange(-5, 6) ** 2 / (2 * s * s)); return ndimage._run(a, w / w.sum())
    @staticmethod
    def uniform_filter(a, k): return ndimage._run(a, np.full(k, 1 / k))
    @staticmethod
    def label(M, _):
        lab = np.zeros(M.shape, int); c = 0; D3 = [(a, b, d) for a in (-1, 0, 1) for b in (-1, 0, 1) for d in (-1, 0, 1) if (a, b, d) != (0, 0, 0)]; P = np.pad(M, 1); L = np.zeros(P.shape, int)
        for p in map(tuple, np.argwhere(P)):
            if L[p]: continue
            c += 1; L[p] = c; st = [p]
            while st:
                a = st.pop()
                for d in D3:
                    q = (a[0] + d[0], a[1] + d[1], a[2] + d[2])
                    if P[q] and not L[q]: L[q] = c; st.append(q)
        return L[1:-1, 1:-1, 1:-1], c
    @staticmethod
    def sum(M, lab, ids): return np.bincount(lab.ravel(), minlength=len(ids) + 1)[1:]

# ---- the pictures Line Age came with: each read back off its own model, dot by dot
ORIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "arcania", "orig")
def picture(name):
    """The weapon's own picture (h x w x 4, tip upward), the size of its dot, and where the hand holds it."""
    f = sorted(p for p in os.listdir(ORIG) if p.endswith("_rp.mcpack"))[-1]; z = zipfile.ZipFile(os.path.join(ORIG, f)); find = lambda e: z.read(next(n for n in z.namelist() if n.endswith(f"rpg_w3d_rex_{name}{e}")))
    g = json.loads(re.sub(r"(?m)^\s*//.*$", "", find(".geo.json").decode("utf-8-sig")))["minecraft:geometry"][0]; T = np.asarray(Image.open(io.BytesIO(find(".png"))).convert("RGBA")); C = [c for b in g["bones"] for c in b.get("cubes", [])]
    o = np.array([c["origin"] for c in C]); s = np.array([c["size"] for c in C]); lo = o.min(0); px = s[:, 2].min(); W, H = np.round(((o + s).max(0) - lo)[1:] / px).astype(int); im = np.zeros((H, W, 4), np.uint8); top = np.full((H, W), -1e9); k = T.shape[1] / g["description"]["texture_width"]
    for c, a, b in zip(C, o, s):
        x, y = np.round((a - lo)[1:] / px).astype(int); w, h = np.round(b[1:] / px).astype(int); (u, v), (uw, uh) = c["uv"]["east"]["uv"], c["uv"]["east"]["uv_size"]
        for j in range(h):
            for i in range(w):
                if a[0] + b[0] > top[y + j, x + i]: top[y + j, x + i] = a[0] + b[0]; im[y + j, x + i] = T[int(np.clip((v + uh * (1 - (i + .5) / w)) * k, 0, T.shape[0] - 1)), int(np.clip((u + uw * (1 - (j + .5) / h)) * k, 0, T.shape[1] - 1))]
    return im, px, ((R.GRIP[1] - lo[1]) / px, (R.GRIP[2] - lo[2]) / px)

# How each is given its body. axis: the column its shaft stands in. deep: (from row, to row, from column, to column, k) - half as thick through as k times half its
# width there (1: round; a blade is a lens); a slab has the same thickness all over. round: (rows, from and to how far out, turns) what is set about the shaft again, turned,
# so horns and claws stand out to every side. ball: (column, row, radius). Rows and columns are those of the picture.
A = 999
Q = (90,); T = (60, 120)
SHAPE = {
    "trident": dict(axis=30, deep=((0, 58, 0, A, 0.9), (58, A, 0, A, 1.0)), round=((68, 113, 4, 28, Q), (246, 272, 3, 14, Q)), balls=((30.5, 65, 7.0), (29.5, 258, 5.0))),
    "ice_spear": dict(axis=28, deep=((0, 78, 0, A, 0.62), (78, 128, 0, A, 0.75), (128, A, 0, A, 1.0)), round=((84, 122, 5, 20, Q), (178, 212, 3, 10, Q), (274, 304, 3, 14, T)), balls=()),
    "judgment_staff": dict(axis=29, deep=((0, A, 0, A, 1.0),), round=((0, 52, 13, 30, (38, 142)), (52, 72, 3, 30, T), (240, 270, 3, 13, T)), balls=((28.7, 31, 12.2), (29, 106.5, 5.0), (29, 245, 4.6))),
    "judgment_hammer": dict(axis=44, deep=((0, 60, 0, 30, -13), (0, 60, 30, 34, -10), (0, 95, 66, A, 0.32), (0, 60, 34, 66, 0.8), (60, A, 0, A, 1.0)), round=((4, 22, 3, 14, Q), (56, 74, 3, 14, Q), (82, 100, 3, 13, T), (198, 218, 3, 14, Q)), balls=((44, 32, 9.0),)),
    "nightmare": dict(axis=25, deep=((0, 160, 0, A, 0.55), (160, 188, 0, A, 0.8), (188, A, 0, A, 1.0)), round=((258, 280, 3, 12, Q),), balls=((25.7, 211, 7.6), (25.4, 119, 3.6), (26, 163, 4.6), (24.6, 269, 5.4))),
    "leviathan": dict(axis=18, deep=((0, 104, 0, A, 0.55), (104, A, 0, A, 1.0)), round=((162, 176, 3, 12, Q),), balls=((18.4, 125, 5.0),)),
    "balmung": dict(axis=21, deep=((0, 138, 0, A, 0.55), (138, A, 0, A, 1.0)), round=((192, 214, 3, 12, Q),), balls=((21.5, 155, 7.0), (20.4, 206, 5.2), (22, 134, 3.6), (18, 47, 3.0))),
}
def body(on):
    """Half the depth of a thing as round through as it is wide: balls set along its middle."""
    H, W = on.shape; dt = ndimage.distance_transform_edt(np.pad(on, 1))[1:-1, 1:-1]; h = np.zeros((H, W)); mid = on & (dt >= ndimage.maximum_filter(dt, 3) - 0.35)
    for y, x in zip(*np.nonzero(mid)):
        r = dt[y, x] - 0.1; k = int(math.ceil(r)); y0, y1, x0, x1 = max(0, y - k), min(H, y + k + 1), max(0, x - k), min(W, x + k + 1); yy, xx = np.mgrid[y0:y1, x0:x1]; h[y0:y1, x0:x1] = np.maximum(h[y0:y1, x0:x1], np.sqrt(np.maximum(0, r * r - (yy - y) ** 2 - (xx - x) ** 2)))
    return np.where(on, np.maximum(h, 0.9), 0)

RATIO = 1.5                                                               # (dots of the picture to one of the solid's)
def calm(P, keep, n=13):
    """The dots brought down to a small palette, and those that stand alone in it given to what is round them: planes and lines, no speckle."""
    q = P[keep]; g = q @ (0.3, 0.59, 0.11); hue = q - g[:, None]; cen = q[np.argsort(g + hue[:, 0] * 0.7 - hue[:, 2] * 0.7)][np.linspace(0, len(q) - 1, n).astype(int)]
    for _ in range(14):
        lab = ((q[:, None] - cen[None]) ** 2).sum(-1).argmin(1)
        for i in range(n):
            if (lab == i).any(): cen[i] = q[lab == i].mean(0)
    L = np.full(keep.shape, -1); L[keep] = ((q[:, None] - cen[None]) ** 2).sum(-1).argmin(1)
    for _ in range(2):
        p = np.pad(L, 1, constant_values=-1); nb = np.stack([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx], -1); same = (nb == L[..., None]).sum(-1); votes = np.stack([(nb == i).sum(-1) for i in range(n)], -1); L = np.where(keep & (same < 2), votes.argmax(-1), L)
    return np.where(keep[..., None], cen[np.maximum(L, 0)], P)

def solid(name):
    """The weapon in the round: which dots are there (x, y up, z), the colour of each, and where the hand holds it."""
    im, px, (gx, gy) = picture(name); S_ = SHAPE[name]; T0, L0 = 3, 3; im = np.pad(im, ((T0, 6), (L0, 6), (0, 0))); H, W = im.shape[0] // 3 * 3, im.shape[1] // 3 * 3; im = im[:H, :W]; on = im[..., 3] > 0; h = body(on); k = np.ones((H, W)); slab = np.zeros((H, W)); yy, xx = np.mgrid[0:H, 0:W]; free = np.ones((H, W), bool)
    for y0, y1, x0, x1, q in S_["deep"]:
        r = free & (yy - T0 >= y0) & (yy - T0 < y1) & (xx - L0 >= x0) & (xx - L0 < x1); free &= ~r
        if q < 0: slab[r] = -q
        else: k[r] = q
    dt = ndimage.distance_transform_edt(on); h = np.where(slab > 0, np.minimum(slab, slab - 4 + dt), h * k); h = np.where(on, np.maximum(h, 1.3), 0)
    c = im[..., :3].astype(float); g = c.mean(-1, keepdims=True); c = g + (c - g) * 1.28; c = np.clip((c - 118) * 1.22 + 122, 0, 255)                         # (its colours a little deeper: a solid takes the light its picture was painted with)
    n, m = H * 2 // 3, W * 2 // 3; cell = lambda a: a.repeat(2, 0).repeat(2, 1).reshape(n, 3, m, 3, *a.shape[2:]).swapaxes(1, 2).reshape(n, m, 9, *a.shape[2:]); O, C, HH = cell(on), cell(c), cell(h); cnt = O.sum(-1); keep = cnt >= 4
    # of the dots that become one, the one that stands out most speaks for them: lines and glints are not lost
    mean = (C * O[..., None]).sum(2) / np.maximum(cnt, 1)[..., None]; far = np.where(O, np.abs(C - mean[..., None, :]).sum(-1), -1); pick = far.argmax(-1); P2 = np.take_along_axis(C, pick[..., None, None], 2)[:, :, 0] * 0.55 + mean * 0.45; h2 = np.where(keep, (HH * O).sum(-1) / np.maximum(cnt, 1) / RATIO, 0)
    ax2 = (S_["axis"] + L0 + 0.5) / RATIO; dep = int(math.ceil(max(h2.max(), m - ax2, ax2))) + 2; P2 = calm(P2, keep); zz = np.abs(np.arange(2 * dep) - dep + 0.5); full = (zz[None, None] < np.maximum(h2, 0.95 * keep)[..., None]) & keep[..., None]; up3 = lambda a: a[::-1].swapaxes(0, 1); M = up3(full).copy(); K = up3(np.broadcast_to(P2[:, :, None], (n, m, 2 * dep, 3))).copy()
    balls = [((x + L0 + 0.5) / RATIO, n - (y + T0 + 0.5) / RATIO, r / RATIO) for x, y, r in S_["balls"]]; gx3, gy3, gz3 = np.mgrid[0:m, 0:n, 0:2 * dep] + 0.5; gz3 = gz3 - dep; rnd = np.random.default_rng(sum(map(ord, name)))
    if name == "judgment_staff":                                            # (the orb hangs free: what the picture drew of it is taken away first)
        bx, by, r = balls[0]; M &= ~((np.hypot(gx3 - bx, gy3 - by) < r + 0.8) & (K[..., 2] > K[..., 1] + 14)); M &= ~((np.hypot(gx3 - bx, gy3 - by) < r * 0.93))
    for y0, y1, r0, reach, turns in S_["round"]:                            # (what stands out to either side stands out to the others as well)
        b0, b1 = n - int((y1 + T0) / RATIO), n - int((y0 + T0) / RATIO); src, col = M.copy(), K.copy()
        for a in turns:
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a)); X, Z = gx3[:, 0, :] - ax2, gz3[:, 0, :]; sx, sz = X * ca + Z * sa, -X * sa + Z * ca; ix, iz = np.floor(sx + ax2).astype(int), np.floor(sz + dep).astype(int); ok = (ix >= 0) & (ix < m) & (iz >= 0) & (iz < 2 * dep) & (np.abs(sx) < reach / RATIO) & (np.abs(sx) >= r0 / RATIO)
            for x, z in zip(*np.nonzero(ok)):
                q = src[ix[x, z], b0:b1, iz[x, z]] & ~M[x, b0:b1, z]; M[x, b0:b1, z] |= q; K[x, b0:b1, z][q] = col[ix[x, z], b0:b1, iz[x, z]][q]
    if name in VINE:                                                        # what winds about the shaft, one unbroken strand of it: the picture shows it only where it passes before
        y0, y1, rs, turns, c0, c1, v0, v1 = VINE[name]; lo_, hi_ = n - (y1 + T0) / RATIO, n - (y0 + T0) / RATIO; X, Z = gx3 - ax2, gz3; rr = np.hypot(X, Z); row = (gy3 > lo_) & (gy3 < hi_); M &= ~(row & (rr > rs)); M |= row & (rr <= rs); K = np.where((row & (rr <= rs))[..., None], np.where((np.abs(np.arctan2(Z, X) - 1.0) < 0.5)[..., None], np.array(c1, float), np.array(c0, float)), K)
        u_ = (gy3 - lo_) / (hi_ - lo_); th = 2 * math.pi * turns * (u_ + 0.075 * np.sin(u_ * 8.2 + 0.6) + 0.03 * np.sin(u_ * 19)); fat = 1.35 + 0.65 * np.sin(u_ * 11 + 1.0); w_ = np.angle(np.exp(1j * (np.arctan2(Z, X) - th))); pitch_ = (hi_ - lo_) / turns / (2 * math.pi); off = w_ * pitch_ / math.hypot(1, pitch_ / rs); v = row & (np.abs(off) < fat) & (rr > rs - 1) & (rr < rs + 1.0 + 0.55 * fat); M |= v; K = np.where(v[..., None], np.where((off > 0.35)[..., None], np.array(v1, float), np.array(v0, float)), K)
    for bx, by, r in balls:                                                 # a stone set in it: a cut one, the same on both faces, with nothing standing before it
        if r > 6: continue
        rx, ry = r * 1.0 + 0.7, r * 1.25 + 0.7; q = np.abs(gx3 - bx) / rx + np.abs(gy3 - by) / ry; near = q < 1.0; col = near.any(2); z0 = min(r * 1.35, max(up3(np.broadcast_to(h2[:, :, None], (n, m, 1)))[..., 0][col].max(), r * 0.8)); az = np.abs(gz3); M &= ~((q < 1.25) & (az > z0 + 1.2)); a = near & (az < z0 + 1.6 * (1 - q) + 0.5); cm = np.array(GEM[name], float); M |= a
        lv = np.where(gy3 - by > 0, np.where(gx3 < bx, 4, 3), np.where(gx3 < bx, 2, 1)); lv = np.where(q > 0.72, 1, lv); lv = np.where((q < 0.3), 3, lv); K[a] = cm[lv][a]
    if (slab > 0).any():                                                    # (the flanks of a block: a plain dark band, a pale line along either edge of it)
        sl = up3(np.broadcast_to((np.where(cell(slab) > 0, cell(slab), 0).max(-1) / RATIO)[:, :, None], full.shape)); az = np.abs(gz3); inn = (sl > 0) & M; K = np.where((inn & (az < sl - 2.6))[..., None], np.median(P2[keep], 0) * (0.74, 0.72, 0.72), K); K = np.where((inn & (az >= sl - 4.2) & (az < sl - 2.6))[..., None], np.array((226.0, 190, 140)), K)
    for bx, by, r in balls:                                                 # stones, whole ones: lit from above, a glint on either side
        d = np.sqrt((gx3 - bx) ** 2 + (gy3 - by) ** 2 + gz3 ** 2); a = d < r
        if r <= 6: continue
        cm = np.array(GEM[name], float); t = 0.5 + 0.5 * (gy3 - by) / r; big = r > 6; M |= a
        swirl = np.sin(np.arctan2(gz3, gx3 - bx) * 2 + (gy3 - by) * 0.62) if big else np.full(M.shape, -1.0); lv = np.clip(np.round(0.5 + 2.7 * t + (rnd.random(M.shape) - 0.5) * 0.8), 0, 3).astype(int); s_ = cm[lv]; s_ = np.where((swirl > 0.86)[..., None], cm[3], s_); s_ = np.where((big & (rnd.random(M.shape) > 0.994))[..., None], 255.0, s_)
        gl = np.sqrt((gx3 - bx + r * 0.38) ** 2 + (gy3 - by - r * 0.45) ** 2 + (np.abs(gz3) - r * 0.74) ** 2) < max(0.9, r * 0.24); s_ = np.where(gl[..., None], 255.0, s_); K[a] = s_[a]
    lab, cnt = ndimage.label(M, None); size = ndimage.sum(M, lab, range(1, cnt + 1)); M &= ~np.isin(lab, [i + 1 for i, v in enumerate(size) if v < 10])
    return M, K, np.array([ax2, n - ((im.shape[0] * 0) + gy + T0) / RATIO, dep], float)
C5 = lambda *h: [tuple(int(x[i:i + 2], 16) for i in (0, 2, 4)) for x in h]
GEM = {"trident": C5("1f4fae", "3f7fe0", "7ab4f8", "c4e4ff", "e8f8ff"), "ice_spear": C5("4a90e8", "7cb8f8", "b0dcff", "e0f6ff", "ffffff"), "judgment_staff": C5("4a2a9c", "7448d4", "a27cf4", "ceb4ff", "f4eaff"), "judgment_hammer": C5("b87828", "e0a848", "f6d484", "fff0c0", "fffbe8"),
       "nightmare": C5("7a0616", "b80e24", "ec2a3c", "ff7470", "ffc0b0"), "leviathan": C5("2e7a14", "56b424", "90e43c", "ccfc84", "f0ffd0"), "balmung": C5("7a0a12", "b81820", "e83434", "ff7a64", "ffc8a8")}

# rows from and to, how thick the shaft is, how often it goes round, the shaft's two colours, the strand's shade and light
VINE = {"trident": (150, 232, 2.6, 2.5, (38, 58, 128), (62, 92, 176), (150, 144, 160), (226, 222, 232)), "judgment_staff": (138, 232, 2.6, 2.5, (150, 124, 160), (206, 188, 210), (132, 92, 72), (212, 176, 146))}

def tones(name, M, K):
    """Light and shadow laid into the picture's own colours: pale where the form turns out, deep where two meet, under what hangs over, and along its foot."""
    on = M.astype(np.float32); wide = ndimage.gaussian_filter(on, 1.5); near = ndimage.uniform_filter(on, 3); g = -np.stack(np.gradient(wide), -1); g /= np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-6); rnd = np.random.default_rng(len(name) + 40); grain = np.repeat(rnd.random((M.shape[0], M.shape[1] // 4 + 2, M.shape[2])), 4, 1)[:, :M.shape[1]]
    t = 0.90 + 0.16 * np.abs(g[..., 2]) + 0.16 * g[..., 1] - 0.05 * g[..., 0] + 0.30 * np.clip((0.55 - near) / 0.3, -0.7, 0.8) + (grain - 0.5) * 0.05 + (rnd.random(M.shape) - 0.5) * 0.02; t = np.round(t / 0.09) * 0.09; cool = np.clip(1 - t, 0, 1)[..., None]
    return np.clip(K * t[..., None] * (1 - cool * (0.18, 0.12, 0.0)), 0, 255).astype(np.uint8)

def boxes(on):
    """The solid cut into boxes: from every dot not yet held, the largest that will go."""
    left = on.copy(); out = []; n = on.shape
    pad = np.pad(on, 1); shown = on & ~(pad[:-2, 1:-1, 1:-1] & pad[2:, 1:-1, 1:-1] & pad[1:-1, :-2, 1:-1] & pad[1:-1, 2:, 1:-1] & pad[1:-1, 1:-1, :-2] & pad[1:-1, 1:-1, 2:])
    for p in np.argwhere(on):
        if not left[tuple(p)]: continue
        best = None
        for order in ((1, 0, 2), (0, 1, 2), (2, 1, 0), (1, 2, 0)):
            a, b = p.copy(), p + 1
            for ax in order:
                while b[ax] < n[ax]:
                    s = [slice(x, y) for x, y in zip(a, b)]; s[ax] = slice(b[ax], b[ax] + 1)
                    if not left[tuple(s)].all(): break
                    b[ax] += 1
            v = int(np.prod(b - a))
            if best is None or v > best[0]: best = (v, a, b)
        _, a, b = best; s = tuple(slice(x, y) for x, y in zip(a, b)); left[s] = False
        if shown[s].any(): out.append((a, b))
    return out

def build(name):
    on, K, org = solid(name); C = tones(name, on, K); lo = -org; bx = boxes(on); pad = np.pad(on, 1); L = R.LAY.astype(int); faces = []; cubes = []
    for a, b in bx:
        c = R.GRIP + L @ ((a + b) / 2 + lo) * PX; s = np.abs(L @ (b - a)) * PX; k = len(cubes); cubes.append({"origin": [round(float(v), 3) for v in c - s / 2], "size": [round(float(v), 3) for v in s], "uv": {}})
        for nm, nl, ia, ib in D.FACES:
            nd = L.T @ np.array(nl); ax = int(np.argmax(np.abs(nd))); q = [slice(x, y) for x, y in zip(a, b)]; e = (b[ax] if nd[ax] > 0 else a[ax] - 1) + 1; r = [slice(x + 1, y + 1) for x, y in zip(a, b)]; r[ax] = slice(e, e + 1)
            if pad[tuple(r)].all(): continue                              # (nothing of it to be seen)
            K = np.array(D.CORN[nm], float) * np.abs(L @ (b - a)) / 2; du, dv = L.T @ (K[1] - K[0]), L.T @ (K[3] - K[0]); w, h = int(round(np.abs(du).max())), int(round(np.abs(dv).max())); o = (a + b) / 2 + L.T @ K[0]
            u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h); p = np.floor(o + u[..., None] * du + v[..., None] * dv - nd * 0.5).astype(int); faces.append((k, nm, C[p[..., 0], p[..., 1], p[..., 2]]))
    side = 64
    while True:
        at = print3d._pack([(f[2].shape[1], f[2].shape[0]) for f in faces], side)
        if at: break
        side *= 2
    tex = np.zeros((side, side, 4), np.uint8); tex[..., 3] = 255
    for (k, nm, px), (x, y) in zip(faces, at): h, w = px.shape[:2]; tex[y:y + h, x:x + w, :3] = px; cubes[k]["uv"][GAME.get(nm, nm)] = {"uv": [x, y], "uv_size": [w, h]}
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "waist", "parent": "root", "pivot": [0, 12, 0]}, {"name": "body", "parent": "waist", "pivot": [0, 24, 0]}] + [{"name": n, "parent": p, "pivot": list(v)} for n, p, v in R.BONEUP]; bones[-1]["cubes"] = cubes
    return Image.fromarray(tex, "RGBA"), {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": f"geometry.rpg_w3d_rex_{name}", "texture_width": side, "texture_height": side, "visible_bounds_width": 8, "visible_bounds_height": 8, "visible_bounds_offset": [0, 1.5, 0]}, "bones": bones}]}, (on, C)

def look(M, C, yw, k=6, tilt=0.32, W=None, H=None):
    """The solid as it looks from a yaw, dot by dot."""
    on = np.pad(M, 1); ca, sa, ct, st = math.cos(yw), math.sin(yw), math.cos(tilt), math.sin(tilt); n = M.shape; mid = np.array(n) / 2; T = np.array([[ca, 0, -sa], [-sa * st, ct, -ca * st], [sa * ct, st, ca * ct]]); W = W or int(k * (np.abs(T[0]) @ n) + 20); H = H or int(k * (np.abs(T[1]) @ n) + 20); im = Image.new("RGB", (W, H), (74, 84, 96)); d = ImageDraw.Draw(im); polys = []
    for ax in range(3):
        sg = 1 if T[2, ax] > 0 else -1; s = [slice(1, -1)] * 3; s[ax] = slice(2, None) if sg > 0 else slice(0, -2); seen = M & ~on[tuple(s)]; l = (0.80, 1.0, 0.94)[ax] if sg > 0 else 0.66; i, j = [t for t in range(3) if t != ax]
        for p in np.argwhere(seen):
            q = []
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)): v = p.astype(float); v[ax] += sg > 0; v[i] += a; v[j] += b; q.append(T @ (v - mid))
            polys.append((np.mean([x[2] for x in q]), [(W / 2 + x[0] * k, H / 2 - x[1] * k) for x in q], tuple(int(c * l) for c in C[tuple(p)])))
    for _, q, c in sorted(polys, key=lambda t: t[0]): d.polygon(q, fill=c)
    return im

def write(arc_rp):
    """Puts the seven in the place of the ones Line Age came with."""
    for name in NAMES:
        im, geo, (M, C) = build(name); g = os.path.join(arc_rp, "models", "entity", f"rpg_w3d_rex_{name}.geo.json"); t = os.path.join(arc_rp, "textures", "models", f"rpg_w3d_rex_{name}.png"); assert os.path.exists(g) and os.path.exists(t), name
        json.dump(geo, open(g, "w"), separators=(",", ":")); im.save(t)                # (their pictures for the bag stay as they came)

if __name__ == "__main__":
    k = 5; ims = []
    for n in sys.argv[2:] or NAMES:
        im, geo, (M, C) = build(n); print(n, M.shape, "dots", int(M.sum()), "boxes", len(geo["minecraft:geometry"][0]["bones"][-1]["cubes"]), im.size); ims += [look(M, C, a, k) for a in (0.0, 0.75)]
    o = Image.new("RGB", (sum(i.width for i in ims), max(i.height for i in ims)), (74, 84, 96)); x = 0
    for i in ims: o.paste(i, (x, 0)); x += i.width
    o.save(sys.argv[1])
