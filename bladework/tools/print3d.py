"""How every 3D effect is painted: as one woodblock print, after the Azure Dragon's own (tools/dragon3d.py, tools/azureart.py).

A model is hundreds of cuboids. Painted one by one, each with a scrap of grain of its own, they read as a pile of toy bricks. Here the
paint goes on the whole form instead: every texel knows where it is, and how the form (not the brick) turns and folds there, so light
runs across the joints, ink settles in the folds between one part and the next, the outer edges catch a line of bare paper, and carved
strokes run along each part. Five flat pigments to a material, hard edges between them, no blends.
"""
import math
import numpy as np
import dragon3d as D

PAPER, SUMI = np.array((246, 240, 222), float), np.array((12, 16, 38), float)
SIZE = 512
GAME = {"east": "west", "west": "east"}                                                    # (a geometry file is mirrored left to right: what lies at +x in it the game calls west)

def pigment(ramp, lit, pale):
    """A material's five colours as pigments on paper: the neon taken out, the darks let down with ink, the whites the white of the paper."""
    out = []
    for i, c in enumerate(np.array(ramp, float)):
        g = c @ (0.3, 0.59, 0.11); c = g + (c - g) * (0.84 if lit else 0.84); c = c * (PAPER / 255) ** 0.85
        c = c * (0.62, 0.76, 0.9, 1.0, 1.0)[i] if not (lit or pale) else c * (0.66, 0.84, 0.95, 1.0, 1.0)[i]
        if not pale: c = c * (1 - (0.2, 0.09, 0.03, 0, 0)[i]) + SUMI * (0.2, 0.09, 0.03, 0, 0)[i]
        if lit and i < 2 and ramp[i][0] > 200 and ramp[i][0] > ramp[i][2] + 90: c = np.array(ramp[i], float) * ((0.86, 0.6, 0.42), (0.98, 0.86, 0.7))[i]          # (fire in shadow is a deeper fire: it goes to orange, not to olive)
        out.append(np.clip(c, 0, 255))
    return np.array(out)

def _hash(a, b, s): v = np.sin(a * 127.1 + b * 311.7 + s * 74.7) * 43758.5453; return v - np.floor(v)
def _noise(x, y, s):
    a, b = np.floor(x), np.floor(y); u, v = x - a, y - b; u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
    return (_hash(a, b, s) * (1 - u) + _hash(a + 1, b, s) * u) * (1 - v) + (_hash(a, b + 1, s) * (1 - u) + _hash(a + 1, b + 1, s) * u) * v

def _blur(a, r):
    for ax in range(3):
        for _ in range(2):
            p = [(0, 0)] * 3; p[ax] = (r + 1, r); c = np.cumsum(np.pad(a, p), axis=ax); n = a.shape[ax]; a = (np.take(c, range(2 * r + 1, 2 * r + 1 + n), axis=ax) - np.take(c, range(0, n), axis=ax)) / (2 * r + 1)
    return a

def _trilin(a, q):
    q = np.clip(q, 0, np.array(a.shape) - 1.001); i = q.astype(int); f = q - i; o = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1): o = o + a[i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz] * (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
    return o

def _pack(rects, side):
    """Shelves, tallest first. None if they do not all go in."""
    order = sorted(range(len(rects)), key=lambda i: (-rects[i][1], -rects[i][0])); at = [None] * len(rects); x = y = h = 0
    for i in order:
        w, k = rects[i]
        if x + w > side: x, y, h = 0, y + h, 0
        if y + k > side or w > side: return None
        at[i] = (x, y); x += w; h = max(h, k)
    return at

def paint(cubes, mats, lit=(), pale=(), side=SIZE, seed=3, light=None, coat=None, calm=0.0):
    """`cubes`: (cube, the turn its bone rests at). Gives each cube its `faces` as D.faces does, and returns the picture they are cut from.
    `light(n)`: how lit a surface turned to n is (0..1), for what has no up or down of its own; `calm` (0..1): how much of the grain is left out, for a form that is busy enough of itself; `coat(P, N, names)`: a second material laid over the first where it says so."""
    C = np.array([q["c"] for q, _ in cubes], float); Sz = np.array([q["s"] for q, _ in cubes], float); F = np.array([q["F"] for q, _ in cubes], float); R = np.array([r for _, r in cubes], float); ext = np.einsum("nij,nj->ni", np.abs(F), Sz / 2)
    lo, hi = (C - ext).min(0) - 6, (C + ext).max(0) + 6; g = max(0.9, float((hi - lo).max()) / 170); dim = np.ceil((hi - lo) / g).astype(int) + 2; occ = np.zeros(dim, np.float32)
    for c, s, f in zip(C, Sz, F):                                                         # the form itself, as filled cells
        n = np.maximum(1, np.ceil(s / (g * 0.7)).astype(int)); ax = [((np.arange(k) + 0.5) / k - 0.5) * v for k, v in zip(n, s)]; p = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3) @ f.T + c; i = ((p - lo) / g).astype(int); occ[i[:, 0], i[:, 1], i[:, 2]] = 1
    fine, broad = _blur(occ, 1), _blur(occ, max(2, round(2.6 / g))); grad = np.stack(np.gradient(broad), 0); cell = lambda p: (p - lo) / g - 0.5
    faces = [(i, j) for i in range(len(cubes)) for j in range(6)]
    def lay(dens):
        return [(max(1, min(side, int(round(cubes[i][0]["s"][D.FACES[j][2]] * dens)))), max(1, min(side, int(round(cubes[i][0]["s"][D.FACES[j][3]] * dens))))) for i, j in faces]
    a, b, best = 0.15, 1.5, None
    for _ in range(9):
        m = (a + b) / 2 if best else a; r = lay(m); at = _pack(r, side)
        if at: best = (m, r, at); a = m
        else: b = m
        if best and b - a < 0.02: break
    dens, rects, at = best; atlas = np.zeros((side, side, 4), np.uint8); atlas[..., :3] = SUMI.astype(np.uint8); atlas[..., 3] = 255
    P, N, UVx, UVy, Id = [], [], [], [], []
    for (i, j), (w, h), (x, y) in zip(faces, rects, at):                                  # every texel's own place on the form
        name = D.FACES[j][0]; k = np.array(D.CORN[name], float) * Sz[i] / 2; u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h); loc = k[0] + u[..., None] * (k[1] - k[0]) + v[..., None] * (k[3] - k[0]); loc = loc.reshape(-1, 3)
        P.append(loc @ F[i].T + C[i]); N.append(np.repeat((F[i] @ np.array(D.FACES[j][1], float))[None], len(loc), 0)); X, Y = np.meshgrid(np.arange(x, x + w), np.arange(y, y + h)); UVx.append(X.ravel()); UVy.append(Y.ravel()); Id.append(np.full(len(loc), i))
    P, N, UVx, UVy, Id = map(np.concatenate, (P, N, UVx, UVy, Id))
    q = cell(P + N * 0.5 * g); gn = -np.stack([_trilin(a_, q) for a_ in grad], 1); ln = np.linalg.norm(gn, axis=1, keepdims=True); gn = np.where(ln > 1e-4, gn / np.maximum(ln, 1e-6), N); n = gn * 0.62 + N * 0.38; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    lam = 0.5 + 0.5 * np.einsum("ni,ni->n", np.einsum("nij,nj->ni", R[Id], n), np.repeat(np.array(D.LIGHT, float)[None], len(n), 0))
    if light: lam = light(n)
    fold, near = _trilin(broad, cell(P + N * 1.2)), _trilin(fine, cell(P + N * 1.1 * g)); buried = _trilin(occ, cell(P + N * 0.9 * g)) > 0.8
    # the strokes: they run along whatever part they are on
    ax_ = np.argmax(Sz, axis=1); T = F[np.arange(len(F)), :, ax_][Id]; T = T * np.where(np.abs(T).max(1) == T.max(1), 1, -1)[:, None]; along = np.einsum("ni,ni->n", P, T); B = np.cross(N, T); lb = np.linalg.norm(B, axis=1, keepdims=True); B = np.where(lb > 0.2, B / np.maximum(lb, 1e-6), np.cross(N, [0.31, 0.9, 0.3])); across = np.einsum("ni,ni->n", P, B)
    unit = 1 / dens; w1 = _noise(along / (24 * max(1, unit)), across / (2.3 * max(1, unit)), seed); w2 = _noise(along / (15 * max(1, unit)) + 7, across / (1.15 * max(1, unit)), seed + 5); br = _noise(P[:, 0] / 17 + P[:, 2] / 23, P[:, 1] / 15, seed + 9)
    seen = ~buried; f0, f1, f2 = np.percentile(fold[seen], (10, 50, 90)) if seen.sum() > 50 else (0.2, 0.4, 0.6); fz = np.clip((fold - f1) / max(1e-3, f2 - f1), -2, 2)
    val = (lam - 0.5) * 1.7 + 0.5 - 0.2 * np.clip(fz, -0.4, 1.4) + ((w1 - 0.5) * 0.36 + (br - 0.5) * 0.22) * (1 - calm)
    names = list(mats); pig = np.array([pigment(mats[m], m in lit, m in pale) for m in names]); mi = np.array([names.index(q["mat"]) for q, _ in cubes])[Id]; isl = np.isin(np.array(names)[mi], list(lit)); isp = np.isin(np.array(names)[mi], list(pale))
    if coat: on, m_ = coat(P, N, np.array(names)[mi]); mi = np.where(on, names.index(m_), mi)
    val = np.where(isl, 0.3 + val * 0.72, np.where(isp, 0.14 + val * 0.84, val)); tone = np.digitize(val, (0.2, 0.4, 0.64, 0.88))
    tone = np.where((np.abs(w2 - 0.5) < 0.045 * (1 - calm)) & (w1 > 0.35), np.maximum(0, tone - 1), tone); tone = np.where((w2 > 0.83 + calm) & (lam > 0.5), np.minimum(4, tone + 1), tone)          # carved lines, and the lines of light beside them
    rim = (fold < f0 + (f1 - f0) * 0.34) & (lam > 0.46) & (w1 > 0.28) & (calm < 0.5); tone = np.where(rim, np.minimum(4, tone + 2), tone); col = pig[mi, tone]
    glow = np.where((pig[:, 2, 0] > pig[:, 2, 2] + 24)[:, None], np.array([255.0, 214, 112]), np.array([112.0, 84, 164]) if "sheen" in names else PAPER)[mi]; rim = rim & (mi != names.index("floor")) if "floor" in names else rim; col = np.where((rim & (lam > 0.62) & (w1 > 0.42))[:, None], col * 0.45 + glow * 0.55, col)          # (paper left bare at the edges; of what is red or burning, gold)
    ink = (fz > 1.05 + 0.45 * calm + 0.5 * (1 - calm) * (w1 - 0.5)) & (near > 0.36); deep = pig[mi, 0] * 0.42 + SUMI * 0.58; deep = np.where(isl[:, None], pig[mi, 0] * 0.8 + SUMI * 0.2, deep); soft = (pig[:, 2] @ (0.3, 0.59, 0.11) > 122)[mi]; deep = np.where(soft[:, None], pig[mi, 1] * 0.55 + pig[mi, 2] * 0.45, deep); col = np.where(ink[:, None], deep, col)          # (in what is pale, a fold is only its own shade)
    atlas[UVy, UVx, :3] = np.clip(col, 0, 255).astype(np.uint8)
    for (i, j), (w, h), (x, y) in zip(faces, rects, at): cubes[i][0].setdefault("_f", {})[j] = (D.FACES[j][0], (x + 0.03, y + 0.03, round(w - 0.06, 2), round(h - 0.06, 2)), D.FACES[j][1])
    for q, _ in cubes: f = q.pop("_f"); q["faces"] = [f[j] for j in range(6)]
    paint.dens = dens; return atlas
