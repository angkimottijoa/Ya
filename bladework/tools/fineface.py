"""A face as a sculptor does it: first how far every point of it stands out (height), then what is painted on it, lit by that same height; and it goes into the game as a stack of thin leaves, each cut
where the face is no longer that high. No seams, and the outline of the jaw is as fine as the picture."""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
A = lambda *v: np.array(v, float)
Q = 42; X0, X1, Y0, Y1 = -3.4, 3.4, -1.3, 8.2                              # (worked at 48 to a unit; the picture's bounds, y down from the top of the brow)
yy, xx = np.mgrid[0:int((Y1 - Y0) * Q), 0:int((X1 - X0) * Q)]; X = X0 + (xx + 0.5) / Q; Y = Y0 + (yy + 0.5) / Q; AX = np.abs(X)
g = lambda cx, cy, sx, sy: np.exp(-((AX - cx) / sx) ** 2 - ((Y - cy) / sy) ** 2)
WIDE = np.interp(Y, (-1.0, 0.8, 2.0, 3.0, 3.8, 4.4, 4.9, 5.3, 5.7, 5.95, 6.12, 6.24, 6.3), (1.6, 2.12, 2.20, 2.14, 2.00, 1.83, 1.60, 1.33, 1.00, 0.76, 0.56, 0.32, 0.0))
def smooth(a, n):
    k = np.exp(-np.linspace(-2, 2, 2 * n + 1) ** 2); k /= k.sum(); f = lambda v: np.convolve(np.pad(v, n, mode="edge"), k, "valid"); return np.apply_along_axis(f, 1, np.apply_along_axis(f, 0, a))
WIDE = smooth(WIDE, 4)
def height(soft=1.0):
    r = np.clip(AX / np.maximum(WIDE, 1e-3), 0, 1); h = 1.15 + 1.15 * np.sqrt(1 - r ** 2.6) - 0.10 * np.clip((1.6 - Y) / 1.8, 0, 1) ** 2 * 3 - 0.10 * np.clip((Y - 4.6) / 1.7, 0, 1)
    h += 0.12 * g(1.15, 2.15, 0.85, 0.28) - 0.24 * g(0.72, 2.75, 0.42, 0.42) - 0.10 * g(1.35, 3.0, 0.6, 0.35) + 0.10 * g(1.12, 3.02, 0.42, 0.28) + 0.13 * g(1.62, 3.75, 0.55, 0.42) - 0.12 * g(1.45, 4.75, 0.45, 0.55)
    ridge = np.interp(Y, (1.9, 2.5, 3.2, 3.8, 4.02, 4.22, 4.34), (0.0, 0.14, 0.38, 0.66, 0.68, 0.34, 0.0)); w = np.interp(Y, (2, 3, 3.8, 4.2), (0.18, 0.16, 0.20, 0.22)); h += soft * ridge * np.exp(-(AX / w) ** 2) + soft * 0.16 * g(0.25, 4.06, 0.11, 0.13)
    h += 0.18 * g(0, 4.95, 0.75, 0.42) + 0.13 * np.exp(-(AX / 0.52) ** 4) * np.exp(-((Y - 4.80) / 0.09) ** 2) + 0.17 * np.exp(-(AX / 0.42) ** 4) * np.exp(-((Y - 5.10) / 0.12) ** 2) - 0.06 * np.exp(-(AX / 0.6) ** 4) * np.exp(-((Y - 4.93) / 0.03) ** 2) - 0.08 * g(0, 5.38, 0.4, 0.12) + 0.16 * g(0, 5.80, 0.42, 0.30) - 0.03 * g(0, 4.55, 0.06, 0.2)
    h = smooth(h, 2); h[(AX > WIDE) | (Y > 6.28)] = -9; return h
def bow(*p, n=160):
    t = np.linspace(0, 1, n)[:, None]; p = [A(*q) for q in p]
    while len(p) > 1: p = [(1 - t) * a + t * b for a, b in zip(p, p[1:])]
    return [tuple(q) for q in p[0]]
class Paint:
    def __init__(s, c): s.c = c.astype(float)
    def mask(s, *shapes, blur=0.0):
        k = 2; m = Image.new("L", (X.shape[1] * k, X.shape[0] * k), 0); d = ImageDraw.Draw(m)
        for pts in shapes: d.polygon([((x - X0) * Q * k, (y - Y0) * Q * k) for x, y in pts], fill=255)
        if blur: m = m.filter(ImageFilter.GaussianBlur(blur * Q * k))
        return np.asarray(m.resize((X.shape[1], X.shape[0]), Image.BOX), float) / 255
    def lay(s, m, col, a=1.0): m = np.asarray(m) * a; s.c = s.c * (1 - m[..., None]) + np.asarray(col, float) * m[..., None]
mir = lambda pts, s: [(x * s, y) for x, y in pts]
def disc(cx, cy, rx, ry, n=60): t = np.linspace(0, 2 * np.pi, n); return list(zip(cx + rx * np.cos(t), cy + ry * np.sin(t)))
def paint(h, look=(0.0, 0.0)):
    h = height(0.22)                                                       # (drawn, not modelled: of the nose only a breath of shadow)
    hh = np.where(h < 0, 1.15, h); gy, gx = np.gradient(hh, 1 / Q); n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); L = A(-0.38, 0.62, 0.85); L /= np.linalg.norm(L); lit = (n @ L).clip(0, 1)
    lit = lit * 0.75 + 0.25 * smooth(lit, 8); t = np.clip((lit - 0.35) / 0.55, 0, 1)[..., None]; lo, mid, hi = A(238, 202, 194), A(250, 228, 218), A(255, 241, 233); c = np.where(t < 0.55, lo + (mid - lo) * (t / 0.55), mid + (hi - mid) * ((t - 0.55) / 0.45)); P = Paint(c); ink = (32, 14, 26)
    for s in (-1, 1):
        inn, out = (0.44, 3.12), (1.88, 2.74); up, dn = [inn, (0.78, 2.60), (1.44, 2.46), out], [out, (1.66, 3.24), (0.98, 3.42), inn]; M = P.mask(mir(bow(*up) + bow(*dn), s))
        P.lay(P.mask(mir(bow((0.5, 2.95), (0.8, 2.15), (1.5, 2.05), (2.16, 2.46)) + bow((2.16, 2.46), (1.5, 2.6), (0.8, 2.6), (0.5, 2.95)), s), blur=0.09), (206, 104, 120), 0.50); P.lay(P.mask(mir(bow((1.2, 3.50), (1.7, 3.46), (2.06, 2.86)) + bow((2.06, 2.86), (1.6, 3.28), (1.2, 3.50)), s), blur=0.06), (224, 110, 122), 0.5)
        sh = np.clip((Y - 2.56) / 0.30, 0, 1)[..., None]; P.c = P.c * (1 - M[..., None]) + (A(186, 164, 184) + (A(255, 251, 251) - A(186, 164, 184)) * sh) * M[..., None]
        ix, iy = s * 1.17 + look[0], 2.88 + look[1]; rx, ry = 0.31, 0.38; q = np.hypot((X - ix) / rx, (Y - iy) / ry); I = np.clip((1 - q) * 13, 0, 1) * M; k = np.clip((Y - iy + ry) / (2 * ry), 0, 1)[..., None]                                   # the iris: tall, dark above, burning below
        ir = np.where(k < 0.5, A(70, 4, 28) + (A(196, 20, 48) - A(70, 4, 28)) * k / 0.5, A(196, 20, 48) + (A(255, 128, 112) - A(196, 20, 48)) * (k - 0.5) / 0.5); ir = np.where((q > 0.84)[..., None], A(66, 6, 26), ir); P.c = P.c * (1 - I[..., None]) + ir * I[..., None]
        P.lay(np.clip((1 - np.hypot((X - ix) / 0.085, (Y - iy + 0.02) / 0.20)) * 6, 0, 1) * M, (30, 0, 14)); P.lay(P.mask(disc(ix - 0.02, iy + 0.23, 0.17, 0.07), blur=0.03) * M, (255, 178, 150), 0.75); P.lay(P.mask(disc(ix - 0.13, iy - 0.10, 0.075, 0.085)) * M, (255, 255, 255)); P.lay(P.mask(disc(ix + 0.12, iy + 0.12, 0.04, 0.04)) * M, (255, 236, 232))
        lid = bow((0.36, 3.19), (0.74, 2.50), (1.44, 2.28), (2.16, 2.46)); P.lay(P.mask(mir(lid + bow((2.16, 2.46), (1.98, 2.70), (1.88, 2.77)) + bow((1.88, 2.77), (1.44, 2.53), (0.80, 2.66), (0.36, 3.19)), s)), ink)                      # lashes
        for x0, y0, x1, y1 in ((1.80, 2.56, 2.24, 2.24), (1.62, 2.48, 1.98, 2.14)): P.lay(P.mask(mir(bow((x0 - 0.07, y0), ((x0 + x1) / 2 + 0.05, (y0 + y1) / 2 + 0.06), (x1, y1)) + bow((x1, y1), ((x0 + x1) / 2 + 0.12, (y0 + y1) / 2 + 0.14), (x0 + 0.07, y0 + 0.10)), s)), ink)
        P.lay(P.mask(mir(bow((1.02, 3.33), (1.60, 3.24), (1.92, 2.78)) + bow((1.92, 2.78), (1.56, 3.14), (1.02, 3.29)), s)), (132, 44, 62), 0.9); P.lay(P.mask(mir(bow((0.62, 2.52), (1.0, 2.20), (1.5, 2.10), (2.0, 2.24)) + bow((2.0, 2.24), (1.5, 2.15), (1.0, 2.25), (0.62, 2.52)), s)), (170, 86, 98), 0.9)
        P.lay(P.mask(mir(bow((0.46, 2.06), (1.0, 1.80), (1.6, 1.62), (2.08, 1.84)) + bow((2.08, 1.84), (1.6, 1.73), (1.0, 1.93), (0.48, 2.19)), s), blur=0.01), (150, 122, 116), 0.95)
    P.lay(P.mask([(0.02, 4.06), (0.17, 4.12), (0.03, 4.17), (-0.07, 4.13)], blur=0.02), (206, 128, 126), 0.95); P.lay(P.mask(disc(-0.03, 3.90, 0.045, 0.075), blur=0.015), (255, 255, 252), 0.9)
    line = [(-0.50, 4.82), (-0.18, 4.96), (0, 4.89), (0.20, 4.98), (0.62, 4.70)]; rl = line[::-1]
    P.lay(P.mask(bow((-0.46, 4.83), (-0.17, 4.65), (0, 4.74)) + bow((0, 4.74), (0.18, 4.64), (0.54, 4.74)) + bow(*rl)), (196, 58, 78)); P.lay(P.mask(bow(*line) + bow((0.58, 4.72), (0.30, 5.24), (0, 5.22), (-0.24, 5.24), (-0.47, 4.83))), (218, 80, 96)); P.lay(P.mask(bow(*line) + bow(*[(x, y + 0.05) for x, y in rl])), (122, 26, 48)); P.lay(P.mask(disc(0.0, 4.99, 0.13, 0.03), blur=0.012), (255, 214, 210), 0.95)
    P.lay(P.mask(disc(0.02, 5.27, 0.18, 0.03), blur=0.03), (222, 160, 154), 0.8); P.lay(P.mask(disc(0.98, 4.46, 0.045, 0.045)), (120, 60, 66)); return P.c.clip(0, 255)
HAIR = (A(150, 122, 116), A(208, 184, 168), A(240, 224, 206), A(255, 249, 240))
def strands():
    """The hair before the face: parted a little to one side, drawn back in two long curtains, and what slips out of them."""
    r = np.random.default_rng(7); o = []; px = 0.55
    for s in (-1, 1):                                                       # crown: from the parting outward, over the temples and down
        for i, u in enumerate(np.linspace(1, 0, 11)):
            top = (px + s * (0.04 + 0.10 * u), -0.95 + 0.10 * u); e = 2.62 + 0.36 * u; o.append(dict(p=bow(top, (px + s * (0.5 + 1.2 * u), -0.95 + 1.15 * (1 - u)), (s * (e + 0.12), 0.9 + 1.6 * (1 - u)), (s * (e - 0.10), 3.6), (s * (e + 0.02), 5.2 + 2.0 * u + r.uniform(-0.3, 0.5))), w=0.36 + 0.10 * u, up=0.10 + 0.16 * (1 - u), t=r.uniform(-0.12, 0.12)))
    T = lambda x: (px + (x - px) * 0.22, -0.92)
    for x1, y1, dx, w, up in ((-2.3, 3.6, -0.25, 0.30, 0.30), (2.42, 3.5, 0.22, 0.28, 0.30), (-1.95, 2.05, -0.10, 0.25, 0.36), (2.10, 1.95, 0.12, 0.24, 0.36), (-1.40, 1.75, 0.18, 0.24, 0.42), (1.55, 1.70, -0.12, 0.22, 0.42), (-0.62, 2.10, 0.20, 0.22, 0.48), (0.98, 1.62, -0.16, 0.19, 0.47), (0.10, 2.45, 0.10, 0.17, 0.53), (0.42, 1.95, -0.10, 0.13, 0.55)): o.append(dict(p=bow(T(x1), (x1 * 0.75 + px * 0.25, 0.0), (x1 - dx * 0.4, y1 * 0.55), (x1, y1)), w=w, up=up, t=r.uniform(-0.05, 0.13)))
    return o
def comb(h, c):
    """Lays the hair over the face: its height, its colour lit by it."""
    H, C = h.copy(), c.copy(); rr = np.clip(np.hypot(AX / 2.95, np.clip(1.6 - Y, 0, None) / 3.1), 0, 1); dome = 0.75 + 1.55 * np.sqrt(np.clip(1 - rr ** 2.6, 0, 1)); cov = np.zeros(h.shape, bool)
    under = (Y < np.where(X < 0.55, -0.85 + 1.0 * ((0.55 - X) / 2.7).clip(0) ** 0.8 * 1.5, -0.85 + 1.6 * ((X - 0.55) / 2.0).clip(0) ** 0.8)) & (rr < 1); H[under] = dome[under] + 0.05; C[under] = HAIR[0] * 0.9
    for k, st in enumerate(strands()):
        q = np.array(st["p"]); d2 = np.full(h.shape, 9e9); at = np.zeros(h.shape); side = np.zeros(h.shape); tan = np.gradient(q, axis=0); tan /= np.linalg.norm(tan, axis=1, keepdims=True)
        for i, ((a, b), (tx, ty)) in enumerate(zip(q, tan)): d = (X - a) ** 2 + (Y - b) ** 2; m = d < d2; d2[m] = d[m]; at[m] = i / (len(q) - 1); side[m] = ((X - a) * -ty + (Y - b) * tx)[m]
        w = st["w"] * np.interp(at, (0, 0.12, 0.6, 1), (0.55, 1, 0.92, 0.10)); u = side / w; m = (np.sqrt(d2) <= w * 1.02) & (np.abs(u) <= 1); z = dome + st["up"] + 0.10 * np.sqrt(np.clip(1 - u ** 2, 0, 1)); z = np.where(rr >= 1, np.maximum(z, 0.80 + st["up"]), z); m &= z > H - 0.25
        f = 0.5 + st["t"] + 0.11 * np.sin(u * 4.5 + k) + 0.05 * np.sin(u * 8 + 2 * k) - 0.42 * np.abs(u) ** 3 + 0.34 * np.exp(-((Y - 0.35 - 0.12 * np.sin(u * 5 + k)) / 0.42) ** 2) + 0.16 * np.exp(-((Y - 4.2) / 0.7) ** 2) - 0.16 * np.clip((Y - 5) / 3, 0, 1); f = np.clip(f, 0, 1)[..., None]
        col = np.where(f < 0.4, HAIR[0] + (HAIR[1] - HAIR[0]) * f / 0.4, np.where(f < 0.75, HAIR[1] + (HAIR[2] - HAIR[1]) * (f - 0.4) / 0.35, HAIR[2] + (HAIR[3] - HAIR[2]) * (f - 0.75) / 0.25)); H[m] = z[m]; C[m] = col[m]; cov |= m
    hair = cov | under; sh = smooth(np.roll(np.roll(hair * 1.0, 5, 0), 3, 1), 6) * ~hair; C = C * (1 - 0.30 * sh[..., None] * A(0.7, 1, 0.95)); gap = under & (np.abs(X - 0.55) < 0.9) & (Y > -0.85); H[(Y < 0.4) & ~hair] = -9; H[under & ~cov & ~gap] = -9; return H, C
def leaves(fd=14):
    h = height(); H, C = comb(h, paint(h)); w, l = int(round((X1 - X0) * fd)), int(round((Y1 - Y0) * fd)); f = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, l), Image.BOX)); ins = f((H > 0) * 1.0); k = np.maximum(ins, 1e-3); return f(np.where(H < 0, 0, H)) / k, ins > 0.5, np.dstack([f(C[..., i] * (H > 0)) / k for i in range(3)])
if __name__ == "__main__":
    hs, ins, cs = leaves(); cs = cs.clip(0, 255).copy(); cs[~ins] = (203, 211, 214); a = Image.fromarray(cs.astype(np.uint8)); a.resize((a.width * 8, a.height * 8), 0).save("face.png"); print(cs.shape, hs.max())
