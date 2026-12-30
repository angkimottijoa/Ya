"""The Castle of the Halted Hour: a castle-temple on a cliff island, shaped as one great sundial. Builds it as a grid of blocks.
usage: temple.py <out.npz>      (views.py draws it, pack.py cuts it into structures)
Built as a half and mirrored about x = CX, then broken and weathered so that the two sides differ.  M = material, H = shape."""
import sys, numpy as np
X, Y, Z, G, CX = 193, 304, 344, 86, 96
DZ = 0                                                                                             # the church and all behind it stand 14 further back than written
AIR, ROCK, SOD, WALL, TRIM, PLINTH, ROOF, GOLD, FLOOR, GLASS, WOOD, LAMP, PALE, CHAIN, INLAY, COPPER, IRON, LEAF, CLOTH, WATER, GLOW, SEAM = range(22)
CUBE, SLAB, SLABT, SX, Sx, SZ, Sz, TX, Tx, TZ, Tz, POST, PANX, PANZ, LANT, LINK = range(16)      # S? stair: the high side faces +x -x +z -z; T? the same upside down
M = np.zeros((X, Y, Z), np.uint8); H = np.zeros((X, Y, Z), np.uint8)
def noise(shape, step, seed):                                                                     # smooth noise 0..1
    r = np.random.default_rng(seed); g = r.random([int(np.ceil(n / s)) + 2 for n, s in zip(shape, step)]).astype(np.float32)
    for a, (n, s) in enumerate(zip(shape, step)):
        t = np.arange(n) / s; i = t.astype(int); f = t - i; f = f * f * (3 - 2 * f); f = f.reshape([-1 if k == a else 1 for k in range(g.ndim)]).astype(np.float32); g = np.take(g, i, a) * (1 - f) + np.take(g, i + 1, a) * f
    return g.astype(np.float32)
def put(x, y, z, m, h=0, only=None):
    x, y, z = int(round(x)), int(round(y)), int(round(z + DZ))
    if 0 <= x < X and 0 <= y < Y and 0 <= z < Z and (only is None or M[x, y, z] in only): M[x, y, z] = m; H[x, y, z] = h
def box(x0, x1, y0, y1, z0, z1, m, h=0):                                                         # both ends included
    s = np.s_[max(0, int(x0)):int(x1) + 1, max(0, int(y0)):int(y1) + 1, max(0, int(z0) + DZ):int(z1) + DZ + 1]; M[s] = m; H[s] = h
def region(cx, cz, r):
    cz = cz + DZ; x0, z0 = max(0, int(cx - r - 2)), max(0, int(cz - r - 2)); x1, z1 = min(X, int(cx + r + 3)), min(Z, int(cz + r + 3)); a, b = np.mgrid[x0:x1, z0:z1]; return x0, x1, z0, z1, a - cx, b - cz
def rad(dx, dz, kind):                                                                           # distance in a circle, an octagon or a square
    if kind == 'o': return np.hypot(dx, dz)
    a, b = np.abs(dx), np.abs(dz); return np.maximum(np.maximum(a, b), (a + b) * .7071) if kind == '8' else np.maximum(a, b)
def disk(cx, cz, r, y0, y1, m, kind='o', inner=None, h=0):
    x0, x1, z0, z1, dx, dz = region(cx, cz, r); q = rad(dx, dz, kind); k = q <= r + .3
    if inner is not None: k &= q > inner + .3
    for y in range(max(0, int(y0)), min(Y, int(y1) + 1)): M[x0:x1, y, z0:z1][k] = m; H[x0:x1, y, z0:z1][k] = h
def spire(cx, cz, r, y0, h, m=ROOF, kind='o', flare=1.6, ribs=0, tip=GOLD):                       # a steep roof that spreads a little at its foot
    x0, x1, z0, z1, dx, dz = region(cx, cz, r + flare + 1); q = rad(dx, dz, kind); an = np.arctan2(dz, dx)
    for i in range(h):
        t = i / h; rr = r * (1 - t) ** 1.12 + flare * max(0, 1 - i / 4) ** 2; k = q <= rr + .25; y = y0 + i
        if y < Y: M[x0:x1, y, z0:z1][k] = m; H[x0:x1, y, z0:z1][k] = 0
        if ribs and y < Y and i % 9 == 8:
            k = (q <= rr + .9) & (q > rr - .6); M[x0:x1, y, z0:z1][k] = SEAM; H[x0:x1, y, z0:z1][k] = 0
        if False:
            for a in range(ribs):
                th = 2 * np.pi * (a + .5) / ribs; put(cx + np.cos(th) * (rr + .3), y, cz + np.sin(th) * (rr + .3), COPPER)
    for i in range(3 + h // 14): put(cx, y0 + h - 1 + i, cz, tip if i else SEAM, POST)
def inside_arch(u, v, w, h):                                                                     # pointed arch: half width w, whole height h
    s = max(1, h - 1.55 * w); R = 1.75 * w + .5; a = np.abs(u); return (a <= w + .01) & ((v <= s) | ((v - s) ** 2 + (a + R - w - .5) ** 2 <= R * R))
class Face:                                                                                      # a vertical plane: u along it, v up, d outwards
    def __init__(s, ox, oy, oz, n): s.o = (ox, oy, oz); s.n = n; s.t = (-n[1], n[0])
    def at(s, u, v, d): return s.o[0] + s.t[0] * u + s.n[0] * d, s.o[1] + v, s.o[2] + s.t[1] * u + s.n[1] * d
    def put(s, u, v, d, m, h=0): put(*s.at(u, v, d), m, h)
    def up(s, outward=True): k = s.n if outward else (-s.n[0], -s.n[1]); return {(1, 0): SX, (-1, 0): Sx, (0, 1): SZ, (0, -1): Sz}[k]
def pan(f): return PANX if f.n[0] == 0 else PANZ
def window(f, w, h, depth=2, glass=GLASS, mull=1, frame=TRIM, sill=True):                           # traceried window in a pointed arch, cut in from the face
    for u in range(-w - 1, w + 2):
        for v in range(-1, h + 2):
            i = inside_arch(u, v, w, h) and v >= 0; o = inside_arch(u, v + 0, w + 1, h + 1)
            if i:
                for d in range(depth): f.put(u, v, -d, AIR)
                bar = mull and ((w >= 2 and u % (w if w > 3 else 2) == (0 if w != 2 else 0) and v < h - w - 1) or v == h - w - 1 and w > 1 or (v % 7 == 6 and v < h - w - 2 and w > 2)); f.put(u, v, -depth, frame if bar else glass, 0 if bar else pan(f)); f.put(u, v, -depth - 1, AIR)
            elif o and v >= 0: f.put(u, v, 0, frame)
    if sill:
        for u in range(-w - 1, w + 2): f.put(u, -1, 0, frame); f.put(u, -1, 1, frame, {SX: TX, Sx: Tx, SZ: TZ, Sz: Tz}[f.up(False)])
def portal(f, w, h, steps=4, open_=True, m=TRIM):                                                # arch in arches, each one smaller and deeper
    for k in range(steps):
        for u in range(-w - 9, w + 10):
            for v in range(0, h + 10):
                a = w + steps - 1 - k; b = h + 1.5 * (steps - 1 - k)
                if inside_arch(u, v, a + 1, b + 1.5):
                    if inside_arch(u, v, a, b): f.put(u, v, -k, AIR)
                    else: f.put(u, v, -k, (m, PALE, m, GOLD)[k % 4] if (u + v) % 9 or k % 4 != 3 else GOLD)
def rose(f, r, v0, depth=2):                                                                     # round window with twelve petals
    for u in range(-r - 2, r + 3):
        for v in range(-r - 2, r + 3):
            q = np.hypot(u, v); a = (np.arctan2(v, u) / (np.pi / 6)) % 1
            if q <= r + 1.6 and q > r + .4: f.put(u, v0 + v, 0, TRIM); f.put(u, v0 + v, 1, TRIM) if q > r + .9 else None
            elif q <= r + .4:
                for d in range(depth): f.put(u, v0 + v, -d, AIR)
                bar = q < 1.5 or abs(q - r * .5) < .55 or min(a, 1 - a) * q * .52 < .5 and q > r * .5 or q > r - .2; f.put(u, v0 + v, -depth, GOLD if q < 1.5 else TRIM if bar else GLASS, 0 if bar else pan(f)); f.put(u, v0 + v, -depth - 1, AIR)
def crown(cx, cz, r, y, kind='o'):                                                               # a wall head on corbels, with battlements
    disk(cx, cz, r + 1, y - 1, y - 1, TRIM, kind, r - 1); disk(cx, cz, r + 2, y, y + 1, WALL, kind, r - 1); disk(cx, cz, r + 2, y + 2, y + 2, TRIM, kind, r + .7); x0, x1, z0, z1, dx, dz = region(cx, cz, r + 2); q = rad(dx, dz, kind); an = np.arctan2(dz, dx); n = max(8, int(round(2 * np.pi * r / 4))); k = (q <= r + 2.3) & (q > r + 1) & ((an / (2 * np.pi / n)) % 1 < .5)
    for v in (3, 4): M[x0:x1, y + v, z0:z1][k] = WALL; H[x0:x1, y + v, z0:z1][k] = 0
    e = (q <= r + 2.3) & (q > r + 1.3) & ((an / (2 * np.pi / n)) % 1 < .5); M[x0:x1, y - 2, z0:z1][e] = TRIM; H[x0:x1, y - 2, z0:z1][e] = 0
def tower(cx, cz, r, y0, y1, roof, kind='o', slits=True, base=True, belfry=0):
    disk(cx, cz, r, y0, y1, WALL, kind); disk(cx, cz, r - 2, y0 + 1, y1 - 1, AIR, kind)
    if base: disk(cx, cz, r + 2, y0, y0 + 3, PLINTH, kind, r - 1); disk(cx, cz, r + 1, y0 + 4, y0 + 6, PLINTH, kind, r - 1)
    n = 8 if r < 9 else 12
    for a in range(n):                                                                           # flat buttresses up the side
        th = 2 * np.pi * (a + .5) / n
        for y in range(int(y0), int(y1) - 1): put(cx + np.cos(th) * (r + .8), y, cz + np.sin(th) * (r + .8), WALL)
    for y in range(int(y0) + 16, int(y1) - 6, 17): disk(cx, cz, r + 1, y, y, TRIM, kind, r - 1); disk(cx, cz, r + 1, y - 1, y - 1, WALL, kind, r - 1)
    if slits:
        for y in range(int(y0) + 9, int(y1) - 9 - belfry, 17):
            for a in range(0, n, 2):
                th = 2 * np.pi * a / n + (y // 17 % 2) * 2 * np.pi / n; 
                for v in range(5):
                    for q in (r, r - 1): put(cx + np.cos(th) * q, y + v, cz + np.sin(th) * q, AIR)
                    put(cx + np.cos(th) * (r - 1.6), y + v, cz + np.sin(th) * (r - 1.6), GLASS)
    crown(cx, cz, r, y1 + 1, kind); disk(cx, cz, r - 1, y1, y1, FLOOR, kind)
    if roof: disk(cx, cz, r - 1, y1 + 1, y1 + 5, WALL, kind, r - 3); spire(cx, cz, r - .4, y1 + 6, roof, kind=kind, ribs=8 if r > 5 else 0)
def pinnacle(cx, y, cz, h, r=0):                                                                 # slim stone needle with its own little roof
    cx, y, cz = int(round(cx)), int(round(y)), int(round(cz))
    if r: disk(cx, cz, r, y, y + h // 2, TRIM, 's'); disk(cx, cz, r + 1, y + h // 2, y + h // 2, PALE, 's')
    else:
        for i in range(h // 2 + 1): put(cx, y + i, cz, TRIM)
    for i in range(h // 2 + 1, h): put(cx, y + i, cz, PALE, 0 if i < h * .75 else POST)
    if r: spire(cx, cz, r, y + h // 2 + 1, h - h // 2, PALE, 's', 0)
def gable(x0, x1, y, z0, z1, steep, along='z', m=ROOF, over=1, ridge=True):                        # a pitched roof over a long building
    a0, a1 = (x0, x1) if along == 'z' else (z0, z1); c = (a0 + a1) / 2; w = (a1 - a0) / 2 + over; top = int(w * steep); b0, b1 = (z0, z1) if along == 'z' else (x0, x1)
    for i in range(top + 1):
        e = w - i / steep; lo, hi = int(np.ceil(c - e)), int(np.floor(c + e))
        if hi < lo: break
        for s in ((lo, min(hi, lo + 2)), (max(lo, hi - 2), hi)): (box(s[0], s[1], y + i, y + i, b0, b1, m) if along == 'z' else box(b0, b1, y + i, y + i, s[0], s[1], m))
    if ridge:
        for b in range(int(b0), int(b1) + 1): p = (c, y + top + 1, b) if along == 'z' else (b, y + top + 1, c); put(*p, SEAM); (put(p[0], p[1] + 1, p[2], GOLD, POST) if b % 6 == 0 else None)
    return y + top
# ---------------------------------------------------------------------------------------------- the island
def island():
    x, z = np.mgrid[0:X, 0:Z]; n1 = noise((X, Z), (23, 23), 1); n2 = noise((X, Z), (9, 9), 2); n3 = noise((X, Z), (4, 4), 3); dx = (x - CX) / 86.; dz = (z - 214) / 124.
    q = (np.abs(dx) ** 2.6 + np.abs(dz) ** 2.6) ** (1 / 2.6) + (n1 - .5) * .24 + (n2 - .5) * .10 + (n3 - .5) * .03; top = np.where(q < 1, G - 1 - np.clip((q - .86) / .14, 0, 1) ** 1.5 * 16 * (.4 + n1), 0)
    inn = np.clip(1 - q, 0, 1); ridge = 1 - np.abs(noise((X, Z), (15, 15), 5) * 2 - 1); spikes = np.clip(ridge - .55, 0, 1) * 60 * np.clip(inn * 3, 0, 1); depth = 18 + 62 * inn ** .5 + spikes + (n2 - .5) * 16 + (n3 - .5) * 6; low = np.clip(G - depth, 1, G)
    q2 = np.hypot((x - CX) / 22., (z - 16) / 15.) + (n2 - .5) * .35; land = q2 < 1; top = np.where(land, G - 1 - np.clip((q2 - .8) / .2, 0, 1) * 5, top); low = np.where(land, G - 8 - 34 * np.clip(1 - q2, 0, 1) ** .8 - (n3 - .5) * 9, low)
    for y in range(1, G):
        k = (y <= top) & (y >= low) & ((q < 1) | land); M[:, y][k] = ROCK; M[:, y][k & (y > top - 1)] = SOD
    ledge = noise((X, Y, Z), (9, 5, 9), 7); M[(M == ROCK) & (ledge > .80)] = AIR                       # caves and overhangs in the cliff
    box(CX - 14, CX + 14, G - 14, G - 1, 6, 26, ROCK); disk(CX, 214, 64, G - 34, G - 1, ROCK, 's')
# ---------------------------------------------------------------------------------------------- the way in
def way():
    f = Face(CX, G, 26, (0, -1)); box(CX - 11, CX, G - 1, G - 1, 8, 28, FLOOR); box(CX - 10, CX, G, G + 20, 25, 29, WALL); tower(CX - 11, 27, 3, G - 1, G + 22, 12, '8', False)
    portal(Face(CX, G, 25, (0, -1)), 4, 14, 3); portal(Face(CX, G, 29, (0, 1)), 4, 14, 2); box(CX - 4, CX, G, G + 10, 25, 29, AIR); box(CX - 10, CX, G + 21, G + 21, 24, 30, TRIM); gable(CX - 10, CX + 10, G + 22, 25, 29, 1.0, 'x', over=1)
    for z in range(30, 92):                                                                      # the bridge: pointed arches on tall piers
        p = (z - 30) % 21; w = 6; box(CX - w, CX, G - 3, G - 1, z, z, WALL); box(CX - w - 1, CX - w, G - 1, G, z, z, TRIM); box(CX - w + 1, CX, G - 1, G - 1, z, z, FLOOR)
        put(CX - w - 1, G + 1, z, TRIM, POST if z % 3 else 0); put(CX - w - 1, G + 2, z, TRIM, SLAB)
        d = abs(p - 10.5)
        for y in range(0, 26):
            if not inside_arch(d, 25 - 0 - y - 3 + 0, 7.6, 21) or False: 
                if d > 7.4: box(CX - w + 1, CX, G - 4 - y, G - 4 - y, z, z, WALL)
                elif y < (d / 7.6) ** 2.2 * 14 + 1: box(CX - w + 1, CX, G - 4 - y, G - 4 - y, z, z, WALL)
    for z in (30, 51, 72):
        for y in range(28, 62):
            t = y - 26; box(CX - 5 + min(3, t // 16), CX, G - y, G - y, z - 2 + t // 20, z + 2 - t // 20, WALL if t % 9 else TRIM)
        for i in range(3): box(CX - 8 + i, CX - 6, G - 6 - 5 * i, G - 3 - 5 * i, z - 1, z + 1, WALL)                                      # buttress and lamp post over each pier
        box(CX - 8, CX - 7, G - 3, G + 4, z - 1, z + 1, WALL); box(CX - 9, CX - 6, G + 5, G + 5, z - 2, z + 2, TRIM); pinnacle(CX - 7.5, G + 6, z, 16, 1); put(CX - 5, G + 4, z, TRIM, TX); put(CX - 5, G + 3, z, LAMP, LANT)
def gate():
    z = 96; box(CX - 15, CX, G - 14, G - 2, 90, 106, WALL); box(CX - 7, CX, G - 1, G - 1, 88, 106, FLOOR); box(CX - 15, CX, G, G + 28, z - 5, z + 8, WALL); box(CX - 13, CX, G, G + 3, z - 6, z - 6, PLINTH); box(CX - 16, CX, G + 29, G + 30, z - 7, z + 9, TRIM)
    for x in range(CX - 16, CX + 1):
        if x % 4 < 2: box(x, x, G + 31, G + 33, z - 7, z - 6, WALL)
    portal(Face(CX, G, z - 5, (0, -1)), 5, 17, 4); portal(Face(CX, G, z + 8, (0, 1)), 5, 17, 3); box(CX - 5, CX, G, G + 9, z - 7, z + 9, AIR)
    for v in range(10, 18):
        for u in range(-5, 1): 
            if inside_arch(u, v, 5, 17): box(CX + u, CX + u, G + v, G + v, z - 2, z + 6, AIR)
    for u in range(-5, 1):
        for v in range(9, 18): put(CX + u, G + v, z, IRON, PANX, (AIR,))                            # the raised portcullis
    for u in (-9, 0): window(Face(CX + u, G + 20, z - 5, (0, -1)), 1, 6)
    tower(CX - 21, z, 9, G - 2, G + 40, 30); tower(CX - 13, z + 7, 3, G + 28, G + 46, 18, '8', False, False)
    for y in range(G + 9, G + 25): put(CX - 13, y, z - 6, CLOTH); put(CX - 12, y, z - 6, CLOTH) if y > G + 10 else None; put(CX - 14, y, z - 6, CLOTH) if y > G + 10 else None
def wall_run(pts, h=18, t=3):                                                                    # curtain wall with a walk on top, from point to point
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(z1 - z0))); hor = abs(x1 - x0) > abs(z1 - z0)
        for i in range(n + 1):
            x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n; a = (int(round(x)), int(round(x)), int(round(z)) - t, int(round(z)) + t) if hor else (int(round(x)) - t, int(round(x)) + t, int(round(z)), int(round(z)))
            box(a[0], a[1], G - 10, G + h, a[2], a[3], WALL); g = (lambda e: (a[0], a[1], a[2] - e, a[3] + e)) if hor else (lambda e: (a[0] - e, a[1] + e, a[2], a[3])); b = g(1); box(b[0], b[1], G - 12, G + 3, b[2], b[3], PLINTH); box(b[0], b[1], G + h + 1, G + h + 1, b[2], b[3], TRIM); 
            if i % 12 == 6: box(b[0], b[1], G, G + h - 2, b[2], b[3], WALL)
            box(a[0], a[1], G + h + 1, G + h + 1, a[2], a[3], FLOOR)
            for s in (0, 1):
                p = (a[0], b[2] if not s else b[3]) if hor else (b[0] if not s else b[1], a[2]); box(p[0], p[0], G + h + 2, G + h + 2, p[1], p[1], WALL)
                if i % 5 < 3 and not s or i % 7 == 0: box(p[0], p[0], G + h + 3, G + h + 4, p[1], p[1], WALL)
            for v in range(3, h - 1):                                                             # blind arches between the buttresses
                if inside_arch((i + 6) % 12 - 6, v, 4, h - 2):
                    for q in ((g(0)[2], g(0)[3]) if hor else (g(0)[0], g(0)[1])): put(x if hor else q, G + v, q if hor else z, AIR)
            if i % 12 == 0 and 5 < i < n - 5:
                for v in range(5): 
                    for e in range(-t - 1, t + 2): put(x if hor else x + e, G + 10 + v, z + e if hor else z, AIR)
def court():
    box(CX - 44, CX, G - 1, G - 1, 100, 160, FLOOR); wall_run([(CX - 26, 97), (CX - 56, 104)]); wall_run([(CX - 56, 104), (CX - 63, 150), (CX - 63, 220), (CX - 57, 266)]); wall_run([(CX - 57, 266), (CX - 32, 298)])
    for (x, z, r, h, k) in ((CX - 57, 105, 8, 34, 26), (CX - 64, 160, 6, 27, 20), (CX - 64, 220, 7, 34, 24), (CX - 58, 266, 9, 46, 32)): tower(x, z, r, G - 14, G + h, k)
    for z in range(108, 151):                                                                    # covered walk along the side of the court
        p = (z - 108) % 7; box(CX - 53, CX - 43, G - 1, G - 1, z, z, FLOOR); box(CX - 53, CX - 43, G + 12, G + 12, z, z, TRIM)
        for y in range(0, 13):
            if not inside_arch(p - 3 if p <= 6 else 3, y, 2.4, 10): put(CX - 43, G + y, z, TRIM if y > 9 or p in (0,) else WALL)
        if p == 0: pinnacle(CX - 43, G + 13, z, 9); put(CX - 42, G + 10, z, TRIM, Tx); put(CX - 47, G + 11, z, LAMP, LANT)
        for i in range(11): put(CX - 43 - i, G + 13 + i * .8, z, ROOF)
    for r, m in ((21, FLOOR), (20, PALE), (18, FLOOR), (13, GOLD), (12, INLAY), (4, PALE)): disk(CX, 125, r, G - 1, G - 1, m)      # the dial in the pavement
    for a in range(12):
        th = np.pi * a / 6
        for r in range(13, 20): put(CX + np.cos(th) * r, G - 1, 125 + np.sin(th) * r, GOLD)
        x, z = CX + np.cos(th) * 23.5, 125 + np.sin(th) * 23.5; x, z = round(x), round(z)
        if x <= CX + .1 and abs(np.cos(th)) > .2: disk(x, z, 1, G, G + 1, PLINTH, 's'); disk(x, z, 0, G + 2, G + 8, TRIM, 's'); put(x, G + 9, z, PALE); put(x, G + 10, z, LAMP, LANT)
    disk(CX, 125, 5, G, G, PALE, '8'); disk(CX, 125, 4, G + 1, G + 1, TRIM, '8')
    for i in range(26):                                                                          # the pointer: a leaning blade of gold and stone
        y = G + 2 + i; c = 128 - i * .32; w = max(0, 3 * (1 - i / 26)); box(CX - (1 if i < 14 else 0), CX, y, y, round(c - w), round(c + w), GOLD if i % 8 == 7 or i > 22 else PALE)
    for z in (112, 138): 
        x = CX - 33
        for i in range(17): disk(x, z, 2.2 * np.sin(np.pi * min(1, (i + 3) / 20)) ** .7, G + 2 + i, G + 2 + i, LEAF)
        box(x, x, G, G + 3, z, z, WOOD); disk(x, z, 3, G, G, TRIM, '8', 1.8)
# ---------------------------------------------------------------------------------------------- the great church
E0 = G + 19                                                                                        # its floor
def church():
    for i in range(20):                                                                          # the great stair, with a landing half way
        z = 134 + i + (3 if i > 9 else 0); box(CX - 17, CX, G - 1, G - 2 + i, z, 158, TRIM); box(CX - 17, CX, G - 1 + i, G - 1 + i, z, z, PALE, SZ)
        if i == 9: box(CX - 17, CX, G + 8, G + 8, z + 1, z + 3, FLOOR)
    for i in range(24): box(CX - 21, CX - 18, G - 1, G + i, 134 + i, 158, WALL); box(CX - 22, CX - 18, G + i + 1, G + i + 1, 134 + i, 134 + i, TRIM)
    box(CX - 34, CX, G - 4, E0 - 1, 157, 276, PLINTH); box(CX - 35, CX, E0 - 1, E0 - 1, 156, 277, TRIM)
    box(CX - 23, CX - 18, G, G + 9, 130, 136, WALL); box(CX - 24, CX - 17, G + 10, G + 10, 129, 137, TRIM); pinnacle(CX - 20, G + 11, 133, 22, 2); f = Face(CX - 28, G, 156, (0, -1))
    for u in (-3, 5):                                                                             # niches in the terrace wall
        for v in range(15):
            for k in range(-2, 3):
                if inside_arch(k, v, 2, 13): f.put(u + k, v, 0, AIR); f.put(u + k, v, -1, AIR); f.put(u + k, v, -2, WALL)
    nx, ax, z0, z1 = CX - 11, CX - 22, 168, 212; hN, hA = 50, 24
    box(ax, CX, E0, E0 + hA, z0, z1, WALL); box(nx, CX, E0, E0 + hN, z0 - 8, z1, WALL); box(ax + 2, CX, E0, E0 + hA - 2, z0, z1, AIR); box(nx + 2, CX, E0, E0 + hN - 2, z0, z1 + 8, AIR); box(ax, CX, E0 - 1, E0 - 1, z0 - 8, z1 + 6, FLOOR)
    for i in range(12): box(ax - 1 + i, ax + i, E0 + hA + 1 + int(i * .7), E0 + hA + 1 + int(i * .7), z0, z1, ROOF)
    box(ax - 1, ax - 1, E0 + hA, E0 + hA, z0, z1, TRIM); box(nx - 1, nx - 1, E0 + hN, E0 + hN + 1, z0 - 8, z1, TRIM); gable(CX - 11, CX + 11, E0 + hN + 1, z0 - 7, z1 + 4, 1.75)
    bays = range(z0 + 5, z1, 11)
    for z in range(z0, z1 + 1):
        p = (z - z0) % 11
        if p % 4 < 2: put(nx - 1, E0 + hN + 2, z, TRIM, POST)
    for b in bays:
        window(Face(ax, E0 + 5, b, (-1, 0)), 2, 14); window(Face(nx, E0 + 35, b, (-1, 0)), 3, 13)
        z = b + 5                                                                                # pier, flying arch, needle
        if z < z1 - 2 or True:
            box(ax - 5, ax, G - 1, E0 + 8, z - 1, z + 1, WALL); box(ax - 4, ax, E0 + 9, E0 + 20, z - 1, z + 1, WALL); box(ax - 3, ax + 1, E0 + 21, E0 + 33, z - 1, z + 1, WALL); box(ax - 5, ax, E0 + 8, E0 + 8, z - 1, z + 1, TRIM); box(ax - 4, ax, E0 + 20, E0 + 20, z - 1, z + 1, TRIM); box(ax - 4, ax + 2, E0 + 33, E0 + 33, z - 2, z + 2, TRIM); pinnacle(ax - 1, E0 + 34, z, 20, 1)
            for base in (0, 11):
                for i in range(10): y = E0 + 29 + base + i * .9 - (1 - i / 9.) ** 2 * 3 - 0; box(ax + 2 + i, ax + 2 + i, int(y) - 1, int(y), z, z, TRIM); put(ax + 2 + i, int(y) + 1, z, PALE, SLAB)
        if b != bays[-1]:                                                                        # inside: clustered pillars and pointed arcade
            for y in range(0, 17): disk(nx + 1, z, 1, E0 + y, E0 + y, TRIM if y in (0, 16) else WALL, 'o')
            for y in range(17, hN - 2): put(nx + 2, E0 + y, z, TRIM)
            put(nx + 3, E0 + 12, z, LAMP, LANT); put(nx + 3, E0 + 13, z, IRON, PANX)
    for b in bays:
        for u in range(-4, 5):
            for v in range(0, 24):
                k = b + u; 
                if v > 16 or not inside_arch(u, v, 4, 17): box(nx, nx + 1, E0 + v, E0 + v, k, k, TRIM if inside_arch(u, v, 5, 18.5) else WALL)
                else: box(nx, nx + 1, E0 + v, E0 + v, k, k, AIR)
            for v in (25, 26, 27, 28): 
                if u % 3: box(nx, nx + 1, E0 + v, E0 + v, b + u, b + u, AIR)
        window(Face(nx, E0 + 35, b, (-1, 0)), 3, 13)
    for z in range(z0 - 2, z1 + 5):                                                                # the ribbed vault
        p = (z - z0 + 6) % 11; 
        for dx in range(0, 10):
            y = E0 + hN - 3 - int((dx / 9.) ** 2.2 * 11); m = TRIM if p == 5 or abs(abs(p - 5) - dx * .55) < .6 or dx == 0 else PALE; box(CX - dx, CX - dx, y, E0 + hN - 2 if m == PALE else y + 1, z, z, m) if False else (put(CX - dx, y, z, m), put(CX - dx, y + 1, z, m))
    box(CX - 3, CX, E0 - 1, E0 - 1, z0 - 8, z1 + 10, INLAY); box(CX - 4, CX - 4, E0 - 1, E0 - 1, z0 - 8, z1 + 10, GOLD); 
    for b in bays[1::2]:
        for y in range(18, 46): put(CX, E0 + y, b, CHAIN, LINK)
        disk(CX, b, 4, E0 + 17, E0 + 17, SEAM, 'o', 3, SLAB)
        for a in range(8): th = np.pi * a / 4; put(CX + 4 * np.cos(th), E0 + 18, b + 4 * np.sin(th), LAMP, LANT)
        for i in range(-3, 4): put(CX + i, E0 + 17, b, IRON, PANX); put(CX, E0 + 17, b + i, IRON, PANZ)
    # the west front
    zf = 158; box(CX - 26, CX, E0, E0 + 46, zf + 2, zf + 12, WALL); box(CX - 9, CX, E0, E0 + 44, zf + 5, zf + 12, AIR); f = Face(CX, E0, zf + 2, (0, -1)); portal(f, 5, 19, 5); box(CX - 5, CX, E0, E0 + 10, zf, zf + 8, AIR); rose(Face(CX, E0, zf + 2, (0, -1)), 8, 35)
    for v in range(26):                                                                            # the gable between the towers
        w = int(12 - v * .47); 
        if w >= 0: box(CX - w, CX, E0 + 47 + v, E0 + 47 + v, zf + 2, zf + 4, WALL); put(CX - w, E0 + 47 + v, zf + 1, TRIM); put(CX - w - 1, E0 + 47 + v, zf + 2, TRIM); (put(CX - w - 1, E0 + 48 + v, zf + 2, PALE, POST) if v % 3 == 0 else None)
    window(Face(CX, E0 + 50, zf + 2, (0, -1)), 2, 12); box(CX - 12, CX, E0 + 24, E0 + 24, zf + 1, zf + 1, TRIM); box(CX - 12, CX, E0 + 46, E0 + 46, zf + 1, zf + 1, TRIM)
    for u in range(-11, 1, 3): 
        for v in range(5): put(CX + u, E0 + 19 + v , zf + 1, TRIM)
    t = CX - 19; 
    for (r, a, b) in ((8, 0, 34), (7, 35, 68), (6, 69, 88)):                                         # twin towers, each storey a little slimmer
        disk(t, zf + 7, r, G - 1 if a == 0 else E0 + a, E0 + b, WALL, 's'); disk(t, zf + 7, r + 1, E0 + b, E0 + b, TRIM, 's'); disk(t, zf + 7, r - 2, E0 + a, E0 + b - 1, AIR, 's')
        for n in ((0, -1), (-1, 0), (1, 0), (0, 1)):
            fc = Face(t + n[0] * r, E0 + a, zf + 7 + n[1] * r, n)
            for u in (-r, r):
                for v in range(-9 if a == 0 else 0, b - a + 1):
                    for d in range(1, 3 if v < (b - a) * .7 else 2): fc.put(u, v, d, TRIM if v % 11 == 10 else WALL); fc.put(u - np.sign(u), v, d, WALL)
                pinnacle(*(lambda p: (p[0], E0 + b + 1, p[2]))(fc.at(u, 0, 0)), 14 if a else 12, 0)
            if a == 0: window(Face(t + n[0] * r, E0 + 8, zf + 7 + n[1] * r, n), 2, 18)
            elif a == 35:
                for u in (-3, 3): window(Face(t + n[0] * r + (u if n[0] == 0 else 0), E0 + 42, zf + 7 + n[1] * r + (u if n[1] == 0 else 0), n), 1, 20)
            else:
                for u in (-2, 2): window(Face(t + n[0] * r + (u if n[0] == 0 else 0), E0 + 71, zf + 7 + n[1] * r + (u if n[1] == 0 else 0), n), 1, 14, 2, AIR, 0)
    spire(t, zf + 7, 6.2, E0 + 89, 44, kind='8', flare=.8, ribs=8)
    for a in range(4): th = np.pi / 2 * a + np.pi / 4; pinnacle(t + np.cos(th) * 8.5, E0 + 89, zf + 7 + np.sin(th) * 8.5, 20, 0)
    # arms of the cross
    zt = 219; box(CX - 44, CX, E0, E0 + 44, zt - 9, zt + 9, WALL); box(CX - 42, CX, E0, E0 + 41, zt - 7, zt + 7, AIR); box(CX - 44, CX, G - 6, E0 - 1, zt - 10, zt + 10, PLINTH); box(CX - 44, CX, E0 - 1, E0 - 1, zt - 8, zt + 8, FLOOR); box(CX - 45, CX - 20, E0 + 44, E0 + 44, zt - 10, zt + 10, TRIM); gable(CX - 44, CX - 12, E0 + 45, zt - 9, zt + 9, 1.75, 'x')
    for v in range(19):
        w = 9 - v * .52; box(CX - 44, CX - 42, E0 + 45 + v, E0 + 45 + v, int(round(zt - w)), int(round(zt + w)), WALL)
        for s in (-1, 1): box(CX - 45, CX - 42, E0 + 45 + v, E0 + 46 + v, int(round(zt + s * w)), int(round(zt + s * w)), TRIM)
    rose(Face(CX - 44, E0, zt, (-1, 0)), 6, 32); 
    for u in (-5, 0, 5): window(Face(CX - 44, E0 + 5, zt + u, (-1, 0)), 1, 17)
    for s in (-1, 1): tower(CX - 44, zt + s * 10, 3, G - 6, E0 + 52, 20, '8', False)
    for x in (CX - 36, CX - 29): window(Face(x, E0 + 8, zt - 9, (0, -1)), 2, 26) ; window(Face(x, E0 + 8, zt + 9, (0, 1)), 2, 26)
# ---------------------------------------------------------------------------------------------- the round hall under the great spire
RZ = 246
def hall():
    tiers = ((29, 0, 40), (22, 40, 68), (15, 68, 98), (9, 98, 126))
    disk(CX, RZ, 32, G - 6, E0 - 1, PLINTH, '8')
    for i, (r, a, b) in enumerate(tiers):
        disk(CX, RZ, r, E0 + a, E0 + b, WALL, '8'); n = 8
        disk(CX, RZ, r + 1, E0 + b, E0 + b, TRIM, '8'); disk(CX, RZ, r + 1, E0 + a + 3, E0 + a + 3, TRIM, '8', r - 1); disk(CX, RZ, r + 1, E0 + b + 1, E0 + b + 1, TRIM, '8', r - .1)
        if i < 3:                                                                                 # lean-to roof up to the next storey
            r2 = tiers[i + 1][0]
            for k in range(8): disk(CX, RZ, r - 1 - (r - 1 - r2) * k / 8., E0 + b + 1 + k, E0 + b + 1 + k, ROOF, '8')
        ap = r; side = r * .8284
        for (n_, ox, oz) in (((-1, 0), -ap, 0), ((0, -1), 0, -ap), ((0, 1), 0, ap), ((1, 0), ap, 0)):
            w = (3, 3, 2, 1)[i]; hh = (26, 18, 19, 19)[i]; vb = (7, 9, 9, 6)[i]
            for u in ((-7, 0, 7) if i == 0 else (-5, 5) if i == 1 else (-3, 3) if i == 2 else (0,)): window(Face(CX + ox + (u if n_[0] == 0 else 0), E0 + a + vb, RZ + oz + (u if n_[1] == 0 else 0), n_), w if i else 2, hh)
        for a8 in range(8):                                                                       # needles on the corners, arches leaning in from them
            th = np.pi / 4 * a8 + np.pi / 8; R = r / np.cos(np.pi / 8); x, z = CX + np.cos(th) * R, RZ + np.sin(th) * R
            if x > CX + 3: continue
            rr = (3, 2, 1, 0)[i]
            disk(x, z, rr, E0 + a - (14 if i == 0 else 0), E0 + b + 2, WALL, '8' if rr > 1 else 's'); disk(x, z, rr + 1, E0 + b + 2, E0 + b + 2, TRIM, '8' if rr > 1 else 's')
            if i < 2: spire(x, z, rr + .2, E0 + b + 3, (24, 20)[i], ROOF, '8', .8)
            else: pinnacle(x, E0 + b + 3, z, (18, 14)[i - 2], 1 if i == 2 else 0)
            if i < 3:
                R2 = tiers[i + 1][0] / np.cos(np.pi / 8)
                for t in np.linspace(0, 1, 26): q = R + (R2 - R) * t; y = E0 + b + 2 + t * 13 - np.sin(np.pi * t) * 2.5; put(CX + np.cos(th) * q, y, RZ + np.sin(th) * q, TRIM); put(CX + np.cos(th) * q, y + 1, RZ + np.sin(th) * q, TRIM)
    spire(CX, RZ, 9.6, E0 + 127, 58, kind='8', flare=1.2, ribs=8)
    # inside: round floor, ring of pillars, open to the second storey
    disk(CX, RZ, 26, E0, E0 + 37, AIR, '8'); disk(CX, RZ, 19, E0 + 37, E0 + 65, AIR, '8'); box(CX - 8, CX, E0, E0 + 36, 208, 224, AIR); disk(CX, RZ, 27, E0 - 1, E0 - 1, FLOOR, '8')
    for r, m in ((22, GOLD), (21, INLAY), (17, FLOOR), (10, GOLD), (9, PALE), (3, GOLD)): disk(CX, RZ, r, E0 - 1, E0 - 1, m)
    for a in range(12):
        th = np.pi * a / 6
        for r in range(10, 21): put(CX + np.cos(th) * r, E0 - 1, RZ + np.sin(th) * r, GOLD)
    for a in range(16):
        th = np.pi * (a + .5) / 8; x, z = CX + np.cos(th) * 23.5, RZ + np.sin(th) * 23.5
        if x > CX + 1: continue
        if abs(np.cos(th)) < .3 and z < RZ: continue
        disk(x, z, 2, E0, E0 + 1, PLINTH, 's'); disk(x, z, 1, E0 + 2, E0 + 33, TRIM, 'o'); disk(x, z, 2, E0 + 32, E0 + 33, PALE, 's'); put(CX + np.cos(th) * 21, E0 + 9, RZ + np.sin(th) * 21, LAMP, LANT); put(CX + np.cos(th) * 21, E0 + 10, RZ + np.sin(th) * 21, IRON, PANX)
    disk(CX, RZ, 26, E0 + 34, E0 + 37, TRIM, '8', 19)
    for y in range(E0 + 40, E0 + 64): put(CX, y, RZ, CHAIN, LINK)
    disk(CX, RZ, 9, E0 + 40, E0 + 40, SEAM, 'o', 8, SLAB); disk(CX, RZ, 5, E0 + 44, E0 + 44, SEAM, 'o', 4, SLAB)
    for a in range(12): th = np.pi * a / 6; put(CX + 9 * np.cos(th), E0 + 39, RZ + 9 * np.sin(th), LAMP, LANT); put(CX + 5 * np.cos(th), E0 + 43, RZ + 5 * np.sin(th), LAMP, LANT)
    for a in range(4):
        for r in range(9): th = np.pi / 2 * a; put(CX + r * np.cos(th), E0 + 40, RZ + r * np.sin(th), IRON, PANX if a % 2 == 0 else PANZ)
    window(Face(CX, E0 + 6, RZ + 29, (0, 1)), 5, 28)
def hours():                                                                                      # the great broken ring behind the spire
    z = 292 + DZ; cy = E0 + 86; R = 76
    x, y = np.mgrid[0:X, 0:Y]; dx, dy = x - CX, y - cy; q = np.hypot(dx, dy); an = (np.arctan2(dx, dy) / (np.pi / 6)) % 1
    for d in range(-3, 4):
        t = 6 if abs(d) < 3 else 4.6; k = np.abs(q - R) <= t; M[:, :, z + d][k] = WALL; H[:, :, z + d][k] = 0
        for e in (-t, t): kk = np.abs(q - R - e) < .9; M[:, :, z + d][kk] = TRIM
        kk = (np.minimum(an, 1 - an) * R * .5236 < 2.9) & (np.abs(q - R) < 8.4); M[:, :, z + d][kk] = PALE
        kk = (np.minimum(an, 1 - an) * R * .5236 < .8) & (np.abs(q - R) < 9.4); M[:, :, z + d][kk & (abs(d) > 2)] = GOLD
        kk = (np.abs(q - R) < .6) & (np.minimum(an, 1 - an) * R * .5236 > 3); M[:, :, z + d][kk & (abs(d) == 3)] = GOLD
    for i in range(34): disk(CX - 68 + i * .5, 291 - i * .5, 17 - i * .42 + (i * 7 % 5) * .5, G - 36 - i, G - 36 - i, ROCK)
    disk(CX - 67, 291, 17, G - 36, G - 14, ROCK)
    for i in range(11):                                                                           # two stepped cradles hold it up
        disk(CX - 72 + i * .9, 292, 13 - i * .7, G - 36 + i * 9, G - 27 + i * 9, WALL, '8'); disk(CX - 72 + i * .9, 292, 13.7 - i * .7, G - 27 + i * 9, G - 27 + i * 9, TRIM, '8')
    tower(CX - 50, 291, 4, G - 28, G + 30, 20, '8')
    box(CX - 74, CX, G - 34, G - 2, 284, 299, ROCK)
def houses():                                                                                     # chapter houses against the walls
    for (x0, x1, z0, z1, h) in ((CX - 56, CX - 42, 160, 176, 18), (CX - 56, CX - 40, 182, 200, 23), (CX - 53, CX - 41, 236, 250, 20)):
        box(x0, x1, G - 1, G + h, z0, z1, WALL); box(x0 + 1, x1 - 1, G, G + h - 1, z0 + 1, z1 - 1, AIR); box(x0 - 1, x1 + 1, G - 2, G + 2, z0 - 1, z1 + 1, PLINTH); box(x0 + 1, x1 - 1, G - 1, G - 1, z0 + 1, z1 - 1, FLOOR); box(x0 + 1, x1 - 1, G, G + 2, z0 + 1, z1 - 1, AIR); box(x0 - 1, x1 + 1, G + h, G + h, z0 - 1, z1 + 1, TRIM); t = gable(x0, x1, G + h + 1, z0, z1, 1.5)
        for v in range(int((x1 - x0) / 2 * 1.5) + 1):
            w = (x1 - x0) / 2 - v / 1.5; c = (x0 + x1) / 2
            for z in (z0, z1): box(np.ceil(c - w), np.floor(c + w), G + h + 1 + v, G + h + 1 + v, z, z, WALL)
        for z in range(z0 + 4, z1 - 2, 5): window(Face(x1, G + 6, z, (1, 0)), 1, 9)
        c = (z0 + z1) // 2; portal(Face(x1, G, c, (1, 0)), 1, 5, 2); box(x1 - 1, x1 + 1, G, G + 3, c - 1, c + 1, AIR); [put(x0 + 3, G + h - 3, z, LAMP, LANT) or put(x0 + 3, G + h - 2, z, SEAM) for z in range(z0 + 4, z1 - 2, 5)]; put((x0 + x1) // 2, G + h - 2, c, SEAM); put((x0 + x1) // 2, G + h - 3, c, LAMP, LANT)
        window(Face((x0 + x1) // 2, G + 6, z0, (0, -1)), 2, 11); box(x1 - 3, x1 - 1, G + h, t + 7, z1 - 5, z1 - 3, WALL); box(x1 - 4, x1, t + 7, t + 7, z1 - 6, z1 - 2, TRIM)
def stairs():                                                                                      # up to the walk on the wall
    for i in range(20): box(CX - 59, CX - 58, G - 1, G - 2 + i, 167 + i, 167 + i, WALL); box(CX - 59, CX - 58, G - 1 + i, G - 1 + i, 167 + i, 167 + i, TRIM, SZ); box(CX - 59, CX - 58, G + i, G + i + 3, 167 + i, 167 + i, AIR)
    box(CX - 60, CX - 58, G + 18, G + 18, 187, 190, FLOOR); box(CX - 60, CX - 58, G + 19, G + 23, 186, 189, AIR); box(CX - 59, CX - 58, G - 1, G + 17, 187, 190, WALL)
def mirror():
    M[CX + 1:] = M[:CX][::-1]; h = H[:CX][::-1].copy(); a = h.copy()
    for p, q in ((SX, Sx), (TX, Tx)): h[a == p] = q; h[a == q] = p
    H[CX + 1:] = h
def ruin():                                                                                       # time has bitten it: the ring is broken, rubble hangs in the air
    z0 = 292 + 14; cy = E0 + 86; x, y = np.mgrid[0:X, 0:Y]; an = np.degrees(np.arctan2(x - CX, y - cy)) % 360; n = noise((X, Y), (5, 5), 21); n2 = noise((X, Y, Z), (4, 4, 4), 22)
    gap = (an > 28 + (n - .5) * 16) & (an < 83 + (n - .5) * 16); keep = np.zeros((X, Y), bool)
    for c, w in ((44, 4.5), (63, 3.6)): keep |= np.abs(an - c + (n - .5) * 5) < w
    for d in range(-8, 9):
        s = M[:, :, z0 + d]; r = np.hypot(x - CX, y - cy) > 60; s[gap & ~keep & r] = AIR
    part = M[:, :, z0 - 8:z0 + 9].copy(); hp = H[:, :, z0 - 8:z0 + 9].copy()                              # the loose pieces drift out and down
    for c, w, (dx, dy, dz) in ((44, 4.5, (8, 4, -8)), (63, 3.6, (12, -6, 4))):
        k = (np.abs(an - c + (n - .5) * 5) < w) & (np.hypot(x - CX, y - cy) > 60) & gap; i, j = np.nonzero(k)
        M[i, j, z0 - 8:z0 + 9] = AIR
        for a, b in zip(i, j):
            for d in range(17):
                if part[a, b, d]: put(a + dx, b + dy, z0 - 8 + d + dz, part[a, b, d], hp[a, b, d])
    edge = noise((X, Y, Z), (3, 3, 3), 23); e2 = noise((X, Z), (5, 5), 25)
    a, b = np.mgrid[CX + 46:CX + 70, 93:118]; cut = G + 17 + 16 * np.clip((a - CX - 54) / 11., -.4, 1) + e2[a, b] * 16                     # one corner tower has lost its head
    k = np.arange(Y)[None, :, None] > cut[:, None, :]; m = np.s_[CX + 46:CX + 70, :, 93:118]; M[m] = np.where(k & (np.arange(Y)[None, :, None] > G + 22), AIR, M[m])
    m = np.s_[CX - 7:CX + 8, G - 26:G + 3, 56:67]; zz = np.arange(56, 67)[None, None, :]; M[m][(np.abs(zz - 61) < 3.2 + (edge[m] - .5) * 7)] = AIR    # and the bridge its middle
    r = np.random.default_rng(5)
    for _ in range(34):
        a, b, c = r.uniform(CX - 7, CX + 7), r.uniform(G - 9, G + 7), r.uniform(57, 65); disk(a, c, r.choice([0, 1, 1]), b, b + r.integers(0, 2), r.choice([WALL, TRIM, FLOOR]), 'o')
    for z in range(58, 65, 2): disk(CX + (1 if z % 4 else -1), z, 1, G - 1, G - 1, FLOOR, 's')              # stones that still hold you
def smooth():                                                                                    # roofs get stairs on their edges, so slopes run clean
    R = (M == ROOF); A = M == AIR; S = ~A; up = np.zeros_like(A); up[:, :-1] = A[:, 1:]; top = R & up & (H == 0)
    def sh(a, dx, dz): o = np.zeros_like(a); s = [slice(max(0, -d), n - max(0, d)) for d, n in ((dx, X), (dz, Z))]; t = [slice(max(0, d), n - max(0, -d)) for d, n in ((dx, X), (dz, Z))]; o[s[0], :, s[1]] = a[t[0], :, t[1]]; return o
    o = {d: sh(A, *d) for d in ((1, 0), (-1, 0), (0, 1), (0, -1))}
    for d, h in (((1, 0), Sx), ((-1, 0), SX), ((0, 1), Sz), ((0, -1), SZ)): k = top & o[d] & ~o[(-d[0], -d[1])] & (H == 0); H[k] = h
def build():
    global DZ
    for f, d in ((island, 0), (way, 0), (court, 0), (houses, 10), (church, 14), (hall, 14), (hours, 14), (gate, 0), (stairs, 0), (mirror, 0), (ruin, 0), (smooth, 0)): DZ = d; f()
    M[:, 0] = AIR; H[M == AIR] = 0; return M, H
# ---------------------------------------------------------------------------------------------- materials -> blocks of the game
def giver(M, H):                                                                                  # give(where, block, its stairs, its slab, its wall): writes the block that fits each shape
    names = ['air']; out = np.zeros(M.shape, np.uint16)
    def give(k, full, stairs=None, slab=None, post=None):
        for h in np.unique(H[k]):
            q = k & (H == h); s = full
            if h in (SLAB, SLABT): s = f'{slab or full}|{"top" if h == SLABT else "bottom"}'
            elif SX <= h <= Tz: s = f'{stairs or full}|{"EWSN"[(h - SX) % 4]}{"u" if h >= TX else ""}'
            elif h == POST: s = f'{post or full}|post'
            elif h in (PANX, PANZ): s = f'{full}|{"x" if h == PANX else "z"}'
            elif h in (LANT, LINK): s = f'{full}|{"hang" if h == LANT else "y"}'
            elif 20 <= h < 24: s = f'{full}|v{"EWSN"[h - 20]}'                                       # flat against the wall on that side
            if s not in names: names.append(s)
            out[q] = names.index(s)
    return names, out, give
st = lambda b: (b, *(b.replace('bricks', 'brick').replace('tiles', 'tile') + e for e in ('_stairs', '_slab', '_wall')))
def resolve(M, H):
    """-> (names, grid of numbers into names). Colours run from dark at the foot to pale at the top, broken up by noise and by damp."""
    r = np.random.default_rng(3).random(M.shape).astype(np.float32); n = noise(M.shape, (11, 9, 11), 31).astype(np.float32); y = np.arange(Y, dtype=np.float32)[None, :, None]; names, out, give = giver(M, H)
    t = (y - G) / 150 + (n - .5) * .42 + (r - .5) * .20                                                 # height, softened
    w = M == WALL
    for lo, hi, b in ((-9, .02, 'tuff_bricks'), (.02, .26, 'stone_bricks'), (.26, .50, 'polished_andesite'), (.50, .74, 'andesite'), (.74, 9, 'polished_diorite')):
        k = w & (t >= lo) & (t < hi); give(k, *st(b)[:3], 'stone_brick_wall')
    k = w & (H == 0) & (t < .30); a = k & (r < .10); give(a, 'cracked_stone_bricks'); give(k & (r > .86) & (n > .52) & (y < G + 30), 'mossy_stone_bricks')
    k = M == TRIM; give(k, *st('polished_diorite')[:3], 'diorite_wall'); q = k & (y + (n - .5) * 24 < G + 24); give(q, *st('polished_andesite')[:3], 'andesite_wall'); give(k & ~q & (H == 0) & (r > .88), 'diorite')
    k = M == PALE; give(k, 'calcite', 'polished_diorite_stairs', 'polished_diorite_slab', 'diorite_wall'); give(k & (H == 0) & (r < .35), 'polished_diorite')
    k = M == PLINTH; give(k, *st('deepslate_bricks')); give(k & (H == 0) & (r < .3), 'tuff_bricks'); give(k & (H == 0) & (r > .92), 'cracked_deepslate_bricks')
    k = M == ROOF; give(k, *st('deepslate_tiles')); q = k & (H == 0); give(q & (r < .16), 'cracked_deepslate_tiles'); give(q & (n > .60) & (r > .5), 'deepslate_bricks'); give(q & (n < .3) & (r > .6), 'polished_blackstone')
    k = M == FLOOR; give(k, 'polished_andesite'); give(k & (r < .35), 'smooth_stone'); give(k & (r > .8), 'stone_bricks')
    give(M == GOLD, 'exposed_cut_copper', None, None, 'end_rod'); give((M == GOLD) & (H == 0) & (r < .5) & (y > G + 60), 'raw_gold_block'); give(M == INLAY, 'polished_deepslate'); give((M == INLAY) & (r < .3), 'deepslate_tiles'); give(M == COPPER, 'exposed_cut_copper'); give(M == SEAM, 'polished_deepslate')
    k = M == ROCK; give(k, 'stone'); give(k & (r < .30), 'andesite'); give(k & (n > .55), 'tuff'); give(k & (n > .55) & (r < .3), 'cobbled_deepslate'); give(k & (y + (n - .5) * 40 < 52), 'deepslate'); give(k & (y + (n - .5) * 40 < 52) & (r < .35), 'cobbled_deepslate'); give(k & (n < .30), 'cobblestone')
    k = M == SOD; give(k, 'moss_block'); give(k & (r < .12), 'mossy_cobblestone'); give(k & (n > .62), 'mossy_cobblestone')
    k = M == GLASS; give(k, 'yellow_stained_glass_pane'); give(k & (n * .8 + r * .2 < .42), 'orange_stained_glass_pane'); give(k & (n * .8 + r * .2 > .60), 'light_blue_stained_glass_pane')
    for m, b in ((WOOD, 'spruce_log'), (LAMP, 'lantern'), (CHAIN, 'iron_chain'), (IRON, 'iron_bars'), (LEAF, 'spruce_leaves'), (CLOTH, 'blue_terracotta')): give(M == m, b)
    return names, out
if __name__ == '__main__':
    m, h = build(); names, g = resolve(m, h); np.savez_compressed(sys.argv[1], names=np.array(names), grid=g); print(g.shape, len(names), 'blocks', int((g > 0).sum()))
