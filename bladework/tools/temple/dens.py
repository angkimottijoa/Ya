"""Dungeons made for one boss each. usage: dens.py <outdir> [name ...]     -> <outdir>/<name>.npz   (views.py draws them, walk.py checks the way through)
Every den has: the way in, two or three rooms whose device teaches the one thing that beats its boss, and the boss's own floor (30 across or more, flat, no snags)."""
import sys, numpy as np, temple as T, school as C
from temple import *
RAW, LAVA, ICE, WEB, BONE, SAND, PILLAR, HANG, RAIL, HOT, COOL, STEP, MOSS, DARK, SAIL, DAIS, AU1, AU2, AU3, AU4, SHARD, FROST, CRACK, HAY, HOARD, CAP, STEM, CASK, RAG = range(60, 89)
st = C.st
class Den:
    def __init__(s, x, y, z, seed):
        s.d = (x, y, z); C.use(np.zeros(s.d, np.uint8), np.zeros(s.d, np.uint8), 1); T.G = C.G = 1; T.M[:] = ROCK; s.n = noise(s.d, (11, 8, 11), seed); s.f = noise(s.d, (4, 3, 4), seed + 1); s.r = np.random.default_rng(seed); s.led = np.repeat(s.r.random(y // 4 + 2), 4)[:y].astype(np.float32) * .6 + np.repeat(s.r.random(y // 11 + 2), 11)[:y].astype(np.float32) * .4; s.pal = {}; s.start = (0, 0, 0); s.goals = {}
    def hollow(s, cx, cy, cz, rx, ry, rz, rough=.3, floor=None, m=AIR, only=None):                 # a rough egg-shaped room with a flat floor
        a, b = [slice(max(1, int(c - r * 1.3)), min(n - 1, int(c + r * 1.3) + 2)) for c, r, n in ((cx, rx, s.d[0]), (cz, rz, s.d[2]))]; lo = max(2, int(cy - ry * 1.3)) if floor is None else floor; h = slice(lo, min(s.d[1] - 2, int(cy + ry * 1.3) + 2)); x, y, z = np.ogrid[a, h, b]
        q = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 + ((z - cz) / rz) ** 2) + (s.n[a, h, b] - .5) * rough * 1.6 + (s.f[a, h, b] - .5) * rough * .5 + (s.led[h][None, :, None] - .5) * min(.16, rough * .6) * (.4 + s.n[a, h, b]); k = q < 1; v = T.M[a, h, b]
        if only is not None: k &= np.isin(v, only)
        v[k] = m; T.H[a, h, b][k] = 0
    def tunnel(s, pts, r, h, rough=.35):                                                          # a passage through points (x, floor, z); the floor rises a block at a time
        for p, q in zip(pts, pts[1:]):
            p, q = np.array(p, float), np.array(q, float); n = int(np.linalg.norm(q - p) / 1.0) + 1
            for t in np.linspace(0, 1, n): c = p + (q - p) * t; f = int(round(c[1])); s.hollow(c[0], f + h * .35, c[2], r, h * .65, r, rough, f); disk(c[0], c[2], max(1.6, r * .55), f, f + 3, AIR); disk(c[0], c[2], max(1.6, r * .55), f - 1, f - 1, STEP, 'o') if t in (0,) or f != int(round((p + (q - p) * max(0, t - 1 / n))[1])) else None
    def fangs(s, m, n, lo=3, hi=12, up=.35, inside=None, ymin=0):                                      # stone teeth from the roof, stumps from the floor
        M = T.M; X, Y, Z = s.d
        for _ in range(n):
            x, z = s.r.integers(4, X - 4), s.r.integers(4, Z - 4)
            if inside and not inside(x, z): continue
            a = np.nonzero(M[x, :, z] == AIR)[0]
            if len(a) < 14 or a[-1] < ymin: continue
            up_ = s.r.random() < up; L = int(s.r.integers(lo, hi)); y = a[-1] if not up_ else a[0]; w = L / 7.
            for i in range(L): disk(x, z, w * (1 - i / L) ** 1.4 if w > .8 else 0, y + (i if up_ else -i), y + (i if up_ else -i), m)
    def boulders(s, n, m, lo=1.2, hi=4.2, inside=None, y1=999):                                     # fallen rock, heaped where floor meets wall
        M = T.M; X, Y, Z = s.d; k = np.argwhere((M[4:-4, :-3, 4:-4] != AIR) & (M[4:-4, 1:-2, 4:-4] == AIR) & (M[4:-4, 3:, 4:-4] == AIR) & ((M[:-8, 2:-1, 4:-4] == ROCK) | (M[8:, 2:-1, 4:-4] == ROCK) | (M[4:-4, 2:-1, :-8] == ROCK) | (M[4:-4, 2:-1, 8:] == ROCK))); k = k[k[:, 1] < y1]
        for i in s.r.choice(len(k), min(n, len(k)), False):
            x, y, z = k[i] + (4, 0, 4); e = s.r.uniform(lo, hi) * s.r.uniform(.6, 1)
            if inside and not inside(x, z): continue
            sq = s.r.uniform(.6, 1, 3)
            for v in range(-1, int(e * 1.2) + 1): x0, x1, z0, z1, dx, dz = region(x, z, e); q = np.sqrt((dx / sq[0]) ** 2 + (dz / sq[1]) ** 2 + (v / sq[2]) ** 2) + (s.f[x0:x1, min(Y - 1, y + v), z0:z1] - .5) * 2; w = (q < e) & np.isin(M[x0:x1, y + v, z0:z1], (AIR, WATER)); M[x0:x1, y + v, z0:z1][w] = m
    def scatter(s, m, h, n, on, only=(AIR,), y0=0, y1=999, size=None):                             # things lying on floors of the given stuff
        M = T.M; X, Y, Z = s.d; k = np.argwhere(np.isin(M[:, :-2], on) & (M[:, 1:-1] == AIR) & (M[:, 2:] == AIR)); k = k[(k[:, 1] >= y0) & (k[:, 1] <= y1)]
        for i in s.r.choice(len(k), min(n, len(k)), False): x, y, z = k[i]; size(x, y + 1, z) if size else put(x, y + 1, z, m, h, only)
    def save(s, path):
        r = s.r.random(s.d).astype(np.float32); names, out, give = C.giver(T.M, T.H)
        for m, p in s.pal.items():
            k = T.M == m
            if not k.any(): continue
            for i, e in enumerate(p):
                if i == 0: give(k, *(e if isinstance(e, tuple) else (e,)))
                else: b, src, lo, hi = e; v = r if src == 'r' else s.n if src == 'n' else np.arange(s.d[1])[None, :, None] + s.f * 5 + r * 2 if src == 'y' else np.broadcast_to((np.arange(s.d[1])[None, :, None] / 58. + s.n * .22 + s.f * .05) % 1, s.d) if src == 'b' else s.n * .8 + s.f * .15 + r * .05; give(k & (T.H == 0) & (v >= lo) & (v < hi), b)
        left = np.unique(T.M[(T.M != AIR) & (out == 0)]); assert not len(left), f'no block for {left}'
        np.savez_compressed(path, names=np.array(names), grid=out, start=np.array(s.start), goals=np.array(list(s.goals)), at=np.array(list(s.goals.values()))); print(path.split('/')[-1], s.d, len(names), 'blocks')
METAL = {LAMP: ['lantern'], CHAIN: ['iron_chain'], IRON: ['iron_bars'], WATER: ['water'], LAVA: ['lava'], WEB: ['web'], BONE: ['bone_block'], AIR: ['air']}
def line(p, q, m, r=0, h=0, only=None):
    p, q = np.array(p, float), np.array(q, float); n = int(np.abs(q - p).max() * 1.5) + 1
    for t in np.linspace(0, 1, n + 1): c = p + (q - p) * t; (disk(c[0], c[2], r, c[1] - r * .5, c[1] + r * .5, m) if r >= 1 else put(*c, m, h, only))
def gear(c, axis, r, teeth, m, t=1, turn=0., hub=PLINTH, spokes=6):                                 # a cog wheel standing square to an axis
    c = np.array(c, float); R = int(r + 4)
    for a in range(-R, R + 1):
        for b in range(-R, R + 1):
            q = np.hypot(a, b); an = np.arctan2(b, a) + turn; tooth = (an / (2 * np.pi / teeth)) % 1 < .5
            if q <= r - .2 or (tooth and q <= r + 2.4):
                rim = q > r - max(2, r * .2); sp = abs(((an / (2 * np.pi / spokes)) + .5) % 1 - .5) * q * 2 * np.pi / spokes < max(.8, r * .07); hb = q < r * .22
                if rim or sp or hb:
                    for d in range(t + (hb and 1)): v = (d, a, b) if axis == 'x' else (a, d, b) if axis == 'y' else (a, b, d); put(*(c + v), hub if hb and q < r * .12 else m)
def flute(x, z, r, y0, y1, m):
    x0, x1, z0, z1, dx, dz = region(x, z, r); q = np.hypot(dx, dz); k = (q <= r + .3) & ~((q > r - .55) & ((np.arctan2(dz, dx) / (np.pi / 6) + .25) % 1 < .5)); T.M[x0:x1, y0:y1 + 1, z0:z1][np.broadcast_to(k[:, None, :], (k.shape[0], y1 - y0 + 1, k.shape[1]))] = m
def column(x, z, y0, y1, r, m=PILLAR, cap=TRIM, kind='o'):
    if r < 3: disk(x, z, r, y0, y1, m, kind)
    else: flute(x, z, r, y0, y1, m); [disk(x, z, r + .4, y, y, cap, kind) for y in (y0 + 3, y1 - 8)]
    disk(x, z, r + 1, y0, y0 + 1, cap, kind); disk(x, z, r + 2, y0, y0, cap, 's' if r > 2 else kind); 
    for i in range(3 if r > 2 else 1): disk(x, z, r + 1 + i, y1 - 2 + i - (r <= 2), y1 - (r <= 2), cap, 'o')
    disk(x, z, r + (3 if r > 2 else 1), y1, y1, cap, 's')
def broken(x, z, y0, h, r, m=PILLAR, cap=TRIM, seed=0):
    g = np.random.default_rng(seed); disk(x, z, r + 1, y0, y0 + 1, cap); disk(x, z, r + 2, y0, y0, cap, 's')
    for i in range(int(h) + 3): x0, x1, z0, z1, dx, dz = region(x, z, r); k = (np.hypot(dx, dz) <= r + .3) & (i < h + (dx * .5 + dz * .3) + g.random(dx.shape) * 1.2); T.M[x0:x1, y0 + i, z0:z1][k] = m
def lamps(pts, y, drop=3): [C.lamp(x, y, z, drop) for x, z in pts]
def ship(x, y, z, L, turn, heel=.0, masts=2, wood=WOOD, trim=C.LOG, cut=None):                      # a wooden hull: turn = heading, heel = lean
    ca, sa, B, D = np.cos(turn), np.sin(turn), L * .17, L * .2
    def at(u, v, w): v2 = v * np.cos(heel) + w * np.sin(heel); w2 = w * np.cos(heel) - v * np.sin(heel); return x + ca * u - sa * w2, y + v2, z + sa * u + ca * w2
    for u in np.arange(-L / 2, L / 2, .5):
        t = u / (L / 2); half = B * (1 - max(0, t) ** 2.6) * (1 - .35 * max(0, -t) ** 4); rise = D * .55 * abs(t) ** 3 + (D * .45 if t < -.62 else 0)
        if cut and cut(t): continue
        for v in np.arange(0, D + rise, .5):
            w = half * min(1, (v / D + .04) ** .42)
            for s in (-1, 1): put(*at(u, v, s * w), trim if v > D + rise - 1 or abs(v - D * .62) < .4 else wood)
            if abs(v - D * .78) < .3 or (t < -.62 and v > D + rise - 1.2) or v < .5: [put(*at(u, v, q), wood) for q in np.arange(-w, w, .5)]
        if abs(u % 5) < .3: [put(*at(u, v, s * max(0, half * min(1, (v / D + .04) ** .42) - 1)), trim) for v in np.arange(0, D * .75, .5) for s in (-1, 1)]
    for u in np.arange(-L * .3, L * .3, 9): put(*at(u, D * .78 + 1, 0), trim); [put(*at(u + a, D * .78, b), DARK if abs(a) < 2 and abs(b) < 2 else trim) for a in (-2, -1, 0, 1, 2) for b in (-2, -1, 0, 1, 2)]
    for s in (-1, 1): p = at(-L * .46, D * 2.05, s * B * .5); put(*p, LAMP, LANT); [put(*at(u, D * 1.02 + 1, s * B), trim) for u in np.arange(-L * .4, L * .35, 2)]
    for v in np.arange(0, D * 1.6, .5): put(*at(L / 2 + v * .25, v, 0), trim)
    line(at(L / 2, D * 1.35, 0), at(L / 2 + L * .2, D * 1.9, 0), trim)
    for k in range(masts):
        u = L * (.22 - .4 * k); h = L * (.62 - .1 * k); line(at(u, 0, 0), at(u, h, 0), trim, 1 if L > 55 else 0); [line(at(u, h * .93, 0), at(u + a, D * 1.05, s * B * .95), CHAIN) for a in (-4, 4) for s in (-1, 1)]; [put(*at(u + a, h * .9, b), trim) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        for f in (.5, .82): line(at(u, h * f, -B * 1.3), at(u, h * f, B * 1.3), trim)
        for w in np.arange(-B * 1.15, B * 1.15, .5):
            for v in np.arange(h * .53, h * .8, .5):
                if np.sin(w * 1.3 + k) * np.cos(v * .9) < .45 - (h * .8 - v) * .09: put(*at(u + 1.2 * np.sin((v - h * .53) / (h * .27) * np.pi), v, w), SAIL, 0, (AIR,))
# ---------------------------------------------------------------------------------------------------------------- the dens
def pyramid():                                                                                   # Pharaoh: the sun's light is led down into the tomb
    s = Den(200, 140, 262, 11); M = T.M; G = 34; M[:, G:] = AIR; x, z = np.mgrid[0:200, 0:262]; dn = noise((200, 262), (26, 34), 5); e = np.maximum(np.abs(x - 100) / 92., np.abs(z - 128) / 122.); up = G + (np.clip(e - .74, 0, 1) * 60 + (dn - .4) * 16 * np.clip((e - .55) * 4, 0, 1)).astype(int); 
    y = np.arange(140)[None, :, None]; M[y < up[:, None, :]] = SAND; M[:, :G - 14][M[:, :G - 14] == SAND] = ROCK; out = (e + (noise((200, 262), (18, 18), 6) - .5) * .1) > .99; M[np.broadcast_to(out[:, None, :], M.shape)] = AIR; low = 42 - 48 * np.clip(1 - e, 0, 1) ** .5 - np.clip((1 - np.abs(noise((200, 262), (17, 17), 8) * 2 - 1)) - .45, 0, 1) * 30 * np.clip((1 - e) * 5, 0, 1); M[y < low[:, None, :]] = AIR; M[(y < G - 6) & (M == SAND)] = ROCK; M[:, 0] = AIR
    box(88, 112, G - 1, G - 1, 10, 96, FLOOR); cx, cz = 100, 168
    for i in range(60, 0, -5):                                                                    # great courses, each battered, with a bright band
        k = (60 - i) // 5; box(cx - i - 6, cx + i + 6, G + k * 7, G + k * 7 + 6, cz - i - 6, cz + i + 6, WALL); C.ring(cx - i - 6, cx + i + 6, G + k * 7 + 6, cz - i - 6, cz + i + 6, TRIM); C.ring(cx - i - 6, cx + i + 6, G + k * 7, cz - i - 6, cz + i + 6, PLINTH)
        for j in range(-i - 3, i + 4, 6): box(cx + j, cx + j + 1, G + k * 7 + 1, G + k * 7 + 5, cz - i - 7, cz - i - 7, STEP); box(cx - i - 7, cx - i - 7, G + k * 7 + 1, G + k * 7 + 5, cz + j, cz + j + 1, STEP); box(cx + i + 7, cx + i + 7, G + k * 7 + 1, G + k * 7 + 5, cz + j, cz + j + 1, STEP)
    top = G + 84; box(cx - 7, cx + 7, top, top + 1, cz - 7, cz + 7, TRIM); 
    for i in range(7): box(cx - 6 + i, cx + 6 - i, top + 2 + i, top + 2 + i, cz - 6 + i, cz + 6 - i, GOLD)
    zf = cz - 67                                                                                  # stair up the front to a door high in the face
    for i in range(28): box(cx - 8, cx + 8, G, G + i, zf - 3 + i, cz, STEP) if False else box(cx - 8, cx + 8, G - 1, G + i, zf - 20 + i, zf + 34, STEP); [box(a - 1, a + 1, G - 1, G + i + 2, zf - 20 + i, zf + 34, TRIM) for a in (cx - 10, cx + 10)]
    dz = zf + 8; y1 = G + 28; box(cx - 12, cx + 12, y1, y1 + 20, dz + 2, dz + 20, WALL); C.ring(cx - 13, cx + 13, y1 + 20, dz + 1, dz + 21, TRIM); box(cx - 13, cx + 13, y1 + 21, y1 + 22, dz + 1, dz + 21, WALL); box(cx - 10, cx + 10, y1, y1 + 28, dz - 1, dz + 1, AIR)
    for a in (-9, -5, 5, 9): column(cx + a, dz + 1, y1, y1 + 17, 1, PALE)
    box(cx - 3, cx + 3, y1, y1 + 9, dz, dz + 14, AIR); disk(cx, dz + 1, 0, 0, 0, AIR)
    for u in range(-6, 7):                                                                        # a winged sun over the door
        for v in range(-3, 4):
            if u * u + v * v < 9: put(cx + u, y1 + 14 + v, dz + 1, GOLD)
        for w in range(3): [put(cx + sg * (4 + abs(u)), y1 + 15 - w - abs(u) // 4, dz + 1, INLAY if w % 2 else GOLD) for sg in (-1, 1)]
    for sx in (-1, 1):                                                                            # pylon, avenue of obelisks and seated guardians
        for v in range(34): b = v // 7; box(min(cx + sx * 8, cx + sx * (38 - b)), max(cx + sx * 8, cx + sx * (38 - b)), G + v, G + v, 40 + b // 2, 52 - b // 2, WALL if v % 11 else PLINTH)
        box(min(cx + sx * 7, cx + sx * 36), max(cx + sx * 7, cx + sx * 36), G + 34, G + 35, 41, 51, TRIM)
        for a in (14, 24): [put(cx + sx * a + q, G + v, 40 + (v // 14), INLAY if (v // 3 + q) % 3 else GOLD) for v in range(8, 26) for q in (-1, 0, 1)]; box(cx + sx * a - 0, cx + sx * a + 0, G, G + 46, 38, 38, C.LOG); box(cx + sx * a, cx + sx * a + 3, G + 38, G + 45, 38, 38, CLOTH)
        for oz in (22, 64, 80):
            for v in range(24): r = 2 - v // 11; box(cx + sx * 18 - r, cx + sx * 18 + r, G + v, G + v, oz - r, oz + r, PALE)
            put(cx + sx * 18, G + 24, oz, GOLD); box(cx + sx * 18 - 3, cx + sx * 18 + 3, G - 1, G, oz - 3, oz + 3, PLINTH)
        for oz in (32, 72, 88):                                                                    # couched stone beasts
            gx = cx + sx * 15; box(gx - 3, gx + 3, G, G + 1, oz - 5, oz + 5, PLINTH); box(gx - 2, gx + 2, G + 2, G + 5, oz - 1, oz + 4, WALL); box(gx - 2, gx + 2, G + 2, G + 2, oz - 5, oz - 2, WALL); box(gx - 2, gx + 2, G + 5, G + 9, oz - 3, oz, WALL); box(gx - 3, gx + 3, G + 6, G + 9, oz - 1, oz, INLAY); put(gx - 1, G + 7, oz - 4, GOLD); put(gx + 1, G + 7, oz - 4, GOLD)
    box(cx - 7, cx + 7, G + 22, G + 34, 41, 51, WALL); box(cx - 7, cx + 7, G + 24, G + 26, 40, 40, GOLD); box(cx - 7, cx + 7, G, G + 21, 38, 54, AIR)
    # inside: down from the high door, the hall of pillars, the gallery of mirrors, the tomb
    for i in range(30): zz = dz + 14 + i; yy = y1 - i; box(cx - 3, cx + 3, yy - 1, yy - 1, zz, zz, STEP); box(cx - 3, cx + 3, yy, yy + 8, zz, zz, AIR); [put(cx + a, yy + 4, zz, LAMP, LANT) for a in ((-3, 3) if i % 8 == 4 else ())]
    H0 = G - 2; hz = dz + 44; box(cx - 24, cx + 24, H0, H0 + 22, hz, hz + 34, AIR); box(cx - 24, cx + 24, H0 - 1, H0 - 1, hz, hz + 34, FLOOR); C.ring(cx - 24, cx + 24, H0 + 16, hz, hz + 34, INLAY); C.ring(cx - 24, cx + 24, H0 + 17, hz, hz + 34, GOLD)
    for a in (-18, -9, 9, 18):
        for b in (5, 13, 21, 29): column(cx + a, hz + b, H0, H0 + 22, 2, PILLAR); [put(cx + a + q, H0 + v, hz + b + w, INLAY) for v in (5, 6, 14, 15) for q, w in ((2, 0), (-2, 0), (0, 2), (0, -2), (1, 1), (1, -1), (-1, 1), (-1, -1))]
    for b in (2, 9, 17, 25, 32): lamps([(cx - 22, hz + b), (cx + 22, hz + b)], H0 + 8, 13); lamps([(cx - 13, hz + b), (cx + 13, hz + b)], H0 + 9, 12)
    box(cx - 2, cx + 2, H0 + 22, top, hz + 15, hz + 19, AIR)                                              # the shaft of light, through the whole pyramid
    disk(cx, hz + 17, 3, H0, H0, GOLD, '8'); disk(cx, hz + 17, 1, H0 + 1, H0 + 3, PALE); put(cx, H0 + 4, hz + 17, GLOW); [box(cx + a - 1, cx + a + 1, H0, H0 + 1, hz + 17, hz + 17, GOLD) for a in (-22, 22)]
    s.start = (100, G, 14); s.goals = {'gate': (100, G, 46), 'high door': (100, y1, dz + 8), 'pillar hall': (105, H0, hz + 9)}
    k = np.random.default_rng(2).random((49, 35)) < .07; box(cx - 24, cx + 24, H0 + 23, H0 + 23, hz, hz + 34, DARK); T.M[cx - 24:cx + 25, H0 + 23, hz:hz + 35][k] = GOLD; box(cx - 24, cx + 24, H0 + 22, H0 + 22, hz, hz + 34, AIR)      # a painted night, with stars
    for b in (5, 13, 21, 29): box(cx - 24, cx + 24, H0 + 21, H0 + 22, hz + b - 1, hz + b + 1, TRIM)
    box(cx - 2, cx + 2, H0 + 21, top, hz + 15, hz + 19, AIR); fz = Face(cx, H0, hz + 35, (0, -1))
    for u in range(-15, 16):                                                                     # the far wall: the sun in its boat, wings spread
        for v in range(3, 21):
            d = np.hypot(u, v - 13); w = 13 + 4.2 * np.sin(min(1, (abs(u) - 4) / 9.) * 1.9) if abs(u) > 4 else 0
            if d < 3.4: fz.put(u, v, 0, GOLD); fz.put(u, v, 1, GOLD)
            elif d < 4.6: fz.put(u, v, 0, CLOTH)
            elif abs(u) > 4 and w - 5 + abs(u) * .12 < v <= w: fz.put(u, v, 0, GOLD if v > w - 1 else (INLAY, PALE, CLOTH)[(abs(u) + v) % 3])
            elif 3 <= v - abs(u) ** 2 * .02 < 5 and abs(u) < 13: fz.put(u, v, 0, GOLD if v - abs(u) ** 2 * .02 >= 4 else INLAY)
    for sx in (-1, 1):
        for b in range(0, 35): [put(cx + sx * 25, H0 + v, hz + b, (INLAY if (b // 2 + v // 3) % 3 else CLOTH) if b % 8 not in (4, 5) else GOLD if v in (3, 15) else PALE) for v in range(3, 16) if b % 8 not in (0,)]
    B0 = 12; bz = 226 - 42; ex = 46                                                                       # stairs to either side, folding back under the hall
    for sx in (-1, 1):
        for i in range(H0 - B0): zz = hz + 30 - i; yy = H0 - 1 - i; a, b = sorted((cx + sx * 27, cx + sx * 31)); box(a, b, yy, yy + 7, zz, zz, AIR); box(a, b, yy - 1, yy - 1, zz, zz, STEP); [put(cx + sx * 27, yy + 4, zz, LAMP, LANT) if i % 7 == 3 else None]
        a, b = sorted((cx + sx * 24, cx + sx * 31)); box(a, b, H0, H0 + 6, hz + 31, hz + 34, AIR); box(a, b, H0 - 1, H0 - 1, hz + 31, hz + 34, FLOOR)
    bz = hz + 14; disk(cx, bz, 23, B0, B0 + 17, AIR, '8'); disk(cx, bz, 23, B0 - 1, B0 - 1, FLOOR, '8'); box(cx - 32, cx + 32, B0, B0 + 6, hz + 8, hz + 13, AIR); box(cx - 32, cx + 32, B0 - 1, B0 - 1, hz + 8, hz + 13, FLOOR)
    for r, m in ((21, GOLD), (20, FLOOR), (14, INLAY), (13, FLOOR), (6, GOLD), (5, PLINTH)): disk(cx, bz, r, B0 - 1, B0 - 1, m, '8')
    for i in range(12): th = np.pi / 6 * i + .26; column(cx + np.cos(th) * 21.5, bz + np.sin(th) * 21.5, B0, B0 + 17, 1, PILLAR); lamps([(cx + np.cos(th + .26) * 19, bz + np.sin(th + .26) * 19)], B0 + 10, 6)
    k = np.random.default_rng(3).random((47, 47)) < .08; disk(cx, bz, 23, B0 + 18, B0 + 18, DARK, '8'); q = T.M[cx - 23:cx + 24, B0 + 18, bz - 23:bz + 24]; q[k & (q == DARK)] = GOLD; disk(cx, bz, 23, B0 + 17, B0 + 17, TRIM, '8', 20.6); disk(cx, bz, 9, B0 + 17, B0 + 17, GOLD, '8', 7.6)
    ax, az = np.mgrid[0:200, 0:262]; q = rad(ax - cx, az - bz, '8'); w = (q > 23.3) & (q <= 24.6)
    for v in range(2, 15): e_ = w & (T.M[:, B0 + v] != AIR); T.M[ax[e_], B0 + v, az[e_]] = np.where(v in (2, 14), GOLD, np.where((ax[e_] + az[e_]) % 4 < 2, INLAY if v % 4 else PALE, PLINTH if v % 5 else CLOTH))
    box(cx - 5, cx + 5, B0, B0, bz + 14, bz + 20, GOLD); box(cx - 3, cx + 3, B0 + 1, B0 + 10, bz + 18, bz + 20, INLAY); box(cx - 2, cx + 2, B0 + 1, B0 + 9, bz + 18, bz + 18, GOLD); box(cx - 1, cx + 1, B0 + 2, B0 + 8, bz + 18, bz + 18, DARK)           # the open upright coffin
    for sx in (-1, 1): [disk(cx + sx * a, bz + b, r, B0, B0 + 1, SAND) for a, b, r in ((15, 13, 3), (17, -9, 3), (12, 17, 2))]; 
    s.goals.update({'tomb': (cx + 5, B0, bz + 5)}); s.pal = {**METAL, ROCK: ['sandstone', ('cut_sandstone', 'r', 0, .12)], SAND: ['sand', ('sandstone', 'n', .74, 1)], WALL: ['cut_sandstone', ('sandstone', 'r', 0, .45), ('packed_mud', 'm', .74, 1)], TRIM: [('chiseled_sandstone', 'sandstone_stairs', 'sandstone_slab', 'sandstone_wall')], PLINTH: ['mud_bricks', ('packed_mud', 'r', 0, .3)], PALE: ['smooth_stone', ('polished_diorite', 'r', 0, .2)], FLOOR: ['cut_sandstone', ('sandstone', 'r', 0, .3), ('packed_mud', 'm', .74, 1)], STEP: ['sandstone', ('cut_sandstone', 'r', 0, .5)], GOLD: ['gold_block'], INLAY: ['blue_terracotta', ('cyan_terracotta', 'r', 0, .4)], PILLAR: ['cut_sandstone', ('sandstone', 'r', 0, .4)], CLOTH: ['red_terracotta'], C.LOG: ['dark_oak_log'], GLOW: ['ochre_froglight'], DARK: ['blue_concrete']}; return s
def clockwork():                                                                                  # Bronze colossus: turning rings; wind the keys
    s = Den(176, 104, 214, 21); M = T.M; G = 26; cx, cz, R = 88, 112, 66; [disk(cx, cz, 70, y, y, WALL) for y in range(G, G + 60)]; disk(cx, cz, R, G, G + 26, AIR)
    for i in range(44): r = R * np.sqrt(max(0, 1 - (i / 44.) ** 2)); disk(cx, cz, r + 1.5, G + 26 + i, G + 26 + i, WALL); disk(cx, cz, r, G + 26 + i, G + 26 + i, AIR) if r > 3 else None; 
    for a in range(16):                                                                           # ribs of the dome, wall piers
        th = np.pi / 8 * a
        for v in range(26): disk(cx + np.cos(th) * (R - .5), cz + np.sin(th) * (R - .5), 1.6 if v < 24 else 2.4, G + v, G + v, TRIM)
        for i in range(43): r = R * np.sqrt(max(0, 1 - (i / 44.) ** 2)); [put(cx + np.cos(th) * (r - q), G + 26 + i, cz + np.sin(th) * (r - q), COPPER) for q in (0, 1)]
        lamps([(cx + np.cos(th + .196) * (R - 4), cz + np.sin(th + .196) * (R - 4))], G + 13, 11); [lamps([(cx + np.cos(th) * q_, cz + np.sin(th) * q_)], G + 24, int(44 * np.sqrt(max(0, 1 - (q_ / R) ** 2)))) for q_ in (29, 52)]; [put(cx + np.cos(th + .196) * q_, G + 44, cz + np.sin(th + .196) * q_, GLOW) for q_ in (R * .72,)]
    disk(cx, cz, R + 1, G + 25, G + 25, COPPER, 'o', R - 2); disk(cx, cz, R + 1, G + 22, G + 22, TRIM, 'o', R - 5); disk(cx, cz, R + 1, G + 21, G + 21, COPPER, 'o', R - 3); disk(cx, cz, R - 4, G + 23, G + 23, IRON, 'o', R - 5.2, PANX)
    for a in range(32): th = np.pi / 16 * (a + .5); disk(cx + np.cos(th) * (R - 1), cz + np.sin(th) * (R - 1), 1.2, G, G + 20, COPPER) if a % 2 else None; disk(cx, cz, R + 1, G - 1, G - 1, FLOOR)
    n = {58: (.25, 3.3), 46: (1.6, 4.4), 34: (0.3, 2.6, 5.0), 24: (4.71,)}                                 # four walls, each a wheel that can be turned
    ax, az = np.mgrid[0:176, 0:214]; q = np.hypot(ax - cx, az - cz); an = np.arctan2(az - cz, ax - cx) % (2 * np.pi)
    for r, gaps in n.items():
        gap = np.zeros_like(q, bool)
        for g in gaps: gap |= np.abs((an - g + np.pi) % (2 * np.pi) - np.pi) * r < 3.2
        w = (np.abs(q - r) <= 1.5); foot = (np.abs(q - r) <= 2.6)
        for v in range(-1, 12):
            k = (foot if v in (-1, 0, 10) else w) & (~gap | (v == -1)); m = COPPER if v in (-1, 10) else PLINTH if v == 0 else TRIM if (v % 5 == 0) else WALL; M[ax[k], G + v, az[k]] = m
        teeth = (np.abs(q - r) <= 1.5) & ~gap & ((an * r / 4) % 1 < .5); M[ax[teeth], G + 11, az[teeth]] = COPPER
        for g in gaps:
            for sg in (-1, 1): a = g + sg * 4.2 / r; disk(cx + np.cos(a) * r, cz + np.sin(a) * r, 2, G, G + 12, PLINTH); disk(cx + np.cos(a) * r, cz + np.sin(a) * r, 1, G + 13, G + 13, COPPER); put(cx + np.cos(a) * r, G + 14, cz + np.sin(a) * r, LAMP, LANT)
        for i in range(int(r / 4)): a = 2 * np.pi * (i + .3) / int(r / 4); (not any(abs((a - g + np.pi) % (2 * np.pi) - np.pi) * r < 8 for g in gaps)) and [put(cx + np.cos(a) * (r + d), G + 6, cz + np.sin(a) * (r + d), LAMP, LANT) for d in (-2.4, 2.4)]
    for r, a0, a1 in ((52, .9, 1.02), (52, 2.4, 2.5), (40, 3.5, 3.62), (40, 5.7, 5.82), (29, 1.5, 1.62), (29, 3.9, 4.0)):                  # cross walls: dead ends
        k = (np.abs(q - r) < 5.6) & (np.abs((an - (a0 + a1) / 2 + np.pi) % (2 * np.pi) - np.pi) * r < 1.6); [M.__setitem__((ax[k], G + v, az[k]), WALL if v < 9 else COPPER) for v in range(10)]
    for r, a in ((52, 5.3), (40, 1.1), (29, 0.2)):                                                       # the winding keys, one to a ring
        x, z = cx + np.cos(a) * r, cz + np.sin(a) * r; disk(x, z, 2, G, G, PLINTH, '8'); [put(x, G + v, z, COPPER) for v in range(1, 5)]; [put(x + d * np.sin(a), G + 5 + e, z - d * np.cos(a), GOLD) for d, e in ((-2, 0), (-1, 1), (-1, -1), (1, 1), (1, -1), (2, 0), (0, 0))]
    disk(cx, cz, 20, G - 1, G - 1, PLINTH)                                                               # the boss's floor: a dial
    for r, m in ((19, COPPER), (18, FLOOR), (12, GOLD), (11, FLOOR), (5, COPPER), (4, PLINTH)): disk(cx, cz, r, G - 1, G - 1, m)
    for i in range(12): th = np.pi / 6 * i; line((cx + np.cos(th) * 13, G - 1, cz + np.sin(th) * 13), (cx + np.cos(th) * 17, G - 1, cz + np.sin(th) * 17), GOLD)
    for (x, y, z, axis, r, t, tn) in ((cx, G + 48, cz, 'y', 24, 28, 0), (cx + 31, G + 46, cz + 4, 'y', 10, 14, .1), (cx - 27, G + 50, cz - 14, 'y', 9, 12, .2), (cx - 4, G + 51, cz + 30, 'y', 8, 10, 0)): gear((x, y, z), axis, r, t, COPPER if r != 10 else GOLD, 2, tn); [put(x, v, z, CHAIN, LINK, (AIR,)) for v in range(y + 2, 103)]; line((x, y + 2, z), (x, G + 70, z), PLINTH, 1, only=(AIR,)) if r > 20 else None
    disk(cx, cz, 2, G + 40, G + 70, PLINTH); disk(cx, cz, 4, G + 38, G + 41, COPPER); disk(cx, cz, 2, G + 35, G + 37, GLOW); [put(cx + np.cos(a) * 22, G + 46, cz + np.sin(a) * 22, GLOW) for a in np.arange(0, 6.3, .524)]; [lamps([(cx + np.cos(a) * 15, cz + np.sin(a) * 15)], G + 34, 13) for a in np.arange(0, 6.3, .785)]
    for a, r, y in ((.6, 13, 13), (1.35, 10, 15), (2.2, 14, 13), (2.95, 9, 16), (3.9, 13, 14), (5.6, 14, 13)):                       # wheels in the wall
        c = np.array([cx + np.cos(a) * (R - 1), G + y, cz + np.sin(a) * (R - 1)]); 
        for u in np.arange(-r - 3, r + 3.1, .5):
            for v in range(-r - 3, r + 4):
                d = np.hypot(u, v); g_ = np.arctan2(v, u); 
                if (d <= r and (d > r * .76 or d < r * .2 or abs((g_ / (np.pi / 3) + .5) % 1 - .5) * d * 1.05 < 1)) or (d <= r + 2.2 and (g_ / (2 * np.pi / int(r * 1.2))) % 1 < .5): [put(c[0] - np.sin(a) * u - np.cos(a) * w, c[1] + v, c[2] + np.cos(a) * u - np.sin(a) * w, COPPER if d > r * .2 else GOLD) for w in (1, 2)]
    a0 = 3 * np.pi / 2                                                                             # way in, from the north
    box(cx - 4, cx + 4, G, G + 11, 14, cz - R + 6, AIR); box(cx - 4, cx + 4, G - 1, G - 1, 12, cz - R + 6, FLOOR); [(box(cx - 5, cx + 5, G, G + 12, z, z + 1, TRIM), box(cx - 3, cx + 3, G, G + 10, z, z + 1, AIR), lamps([(cx, z + 4)], G + 8, 3)) for z in range(16, 46, 8)]; box(cx - 9, cx + 9, G, G + 13, 8, 15, AIR); box(cx - 9, cx + 9, G - 1, G - 1, 8, 15, FLOOR); lamps([(cx - 6, 11), (cx + 6, 11)], G + 8, 5)
    s.start = (88, G, 10); s.goals = {'outer ring': (88, G, 51), 'key one': (int(cx + 52 * np.cos(5.3)), G, int(cz + 52 * np.sin(5.3)) + 2), 'key two': (int(cx + 40 * np.cos(1.1)), G, int(cz + 40 * np.sin(1.1)) - 2), 'key three': (int(cx + 29 * np.cos(.2)), G, int(cz + 29 * np.sin(.2)) + 3), 'the dial': (cx + 8, G, cz)}
    s.pal = {**METAL, ROCK: ['deepslate', ('tuff', 'n', .62, 1)], WALL: ['tuff_bricks', ('polished_tuff', 'r', 0, .2), ('stone_bricks', 'r', .85, 1)], TRIM: ['polished_deepslate'], PLINTH: ['deepslate_tiles'], COPPER: ['cut_copper', ('exposed_cut_copper', 'n', .50, .70), ('weathered_cut_copper', 'n', .70, 1)], GOLD: ['gold_block'], FLOOR: ['polished_deepslate', ('deepslate_tiles', 'n', .55, 1)], GLOW: ['ochre_froglight']}; return s
def fleet():                                                                                     # Frost giant: hide behind pillars of ice
    s = Den(190, 104, 262, 31); M = T.M; G = 24; s.tunnel([(95, G + 14, 8), (92, G + 14, 26), (80, G + 10, 40), (84, G + 5, 56), (95, G, 70)], 6, 10); s.hollow(90, G + 12, 62, 24, 22, 14, .3, G); s.hollow(95, G + 14, 118, 74, 48, 62, .30, G); s.hollow(95, G + 12, 214, 46, 42, 40, .22, G); s.hollow(95, G + 6, 170, 13, 20, 26, .3, G); s.hollow(30, G + 4, 150, 17, 15, 22, .3, G)
    L = M[:, G - 1]; L[M[:, G] == AIR] = ICE; [M[:, G - k].__setitem__(M[:, G] == AIR, ICE if k < 3 else DARK) for k in (2, 3, 4)]                                      # a frozen lake, black water under it
    rock = (M == ROCK); below = np.zeros_like(rock); below[:, :-1] = rock[:, :-1] & (M[:, 1:] == AIR); below &= (s.n > .42) | (np.arange(104)[None, :, None] < G + 6); M[below] = PALE
    ship(58, G - 5, 116, 80, 1.2, .24, 2); ship(136, G - 7, 112, 64, 1.9, -.34, 2); ship(112, G - 2, 156, 40, -.35, .5, 1, cut=lambda t: -.1 < t < .06)
    s.fangs(COOL, 120, 8, 34, 0, lambda x, z: z > 62); s.boulders(90, COOL, 1.5, 5, lambda x, z: z > 62 and np.hypot(x - 95, z - 214) > 30); s.fangs(COOL, 60, 4, 9, 1, lambda x, z: z > 62 and np.hypot(x - 95, z - 214) > 38)
    for i, (x, z) in enumerate(((112, 84), (92, 96), (106, 128), (82, 150), (50, 86), (40, 130), (148, 134))):                                   # great pillars from floor to roof
        for y in range(G, 90): t = abs((y - G - 22) / 24.); disk(x + np.sin(y * .09 + i) * 1.5, z + np.cos(y * .07 + i) * 1.5, 2.2 + 3 * min(1.6, t) ** 2, y, y, COOL)
    for i in range(6): th = np.pi / 3 * i + .5; x, z = 95 + np.cos(th) * 25, 214 + np.sin(th) * 25; [disk(x, z, 3.6 - (v / 14) * 1.6 + (1.4 if v < 2 else 0), G + v, G + v, COOL, '8') for v in range(13)]; disk(x, z, 1, G + 13, G + 16, COOL)       # the boss's floor: six stumps to hide behind
    for r in (37, 18): disk(95, 214, r, G - 1, G - 1, PALE, 'o', r - 1.2)
    for x, z, r in ((95, 112, 11), (95, 214, 9)):                                                      # holes in the roof: moonlight
        for y in range(G + 24, 104): disk(x + (y - 60) * .3, z, r + (s.f[95, y, int(z)] - .5) * 5, y, y, AIR)
    s.scatter(BONE, 0, 26, (ICE,), size=lambda x, y, z: [line((x, y, z), (x + a, y + 2.5, z + b), BONE) for a, b in ((2, 1),)]); s.scatter(GLOW, 0, 60, (ICE,), size=lambda x, y, z: put(x, y - 3, z, GLOW)); s.scatter(PALE, 0, 240, (ICE,), size=lambda x, y, z: disk(x, z, s.r.random() * 2.4, y - 1, y - 1, PALE))
    for x, z in ((86, 40), (92, 26), (88, 58), (30, 146), (34, 158)): y = next(v for v in range(G, 60) if M[x, v, z] == AIR); disk(x + 3, z, 0, y, y + 3, C.LOG); put(x + 3, y + 4, z, LAMP, LANT)
    ix = 95; [C.tree] ; disk(95, 238, 6, G, G + 1, PALE, '8'); box(91, 99, G + 2, G + 3, 238, 243, COOL); box(91, 99, G + 4, G + 14, 243, 245, COOL); [box(a, a, G + 4, G + 17, 243, 244, GLOW) for a in (90, 100)]; box(90, 91, G + 4, G + 6, 237, 243, COOL); box(99, 100, G + 4, G + 6, 237, 243, COOL)             # a giant's seat
    s.start = (95, G + 8, 10); s.goals = {'the lake': (95, G, 80), 'side grotto': (32, G, 148), 'narrows': (95, G, 172), 'giant\'s floor': (95, G, 208)}
    s.pal = {**METAL, ROCK: ['stone', ('andesite', 'r', 0, .2), ('tuff', 'n', .56, .74), ('packed_ice', 'n', .82, 1)], ICE: ['ice', ('snow_block', 'm', 0, .46)], COOL: ['packed_ice', ('snow_block', 'n', 0, .47)], PALE: ['snow_block'], DARK: ['blue_concrete', ('cyan_terracotta', 'n', .6, 1)], GLOW: ['sea_lantern'], WOOD: ['spruce_planks', ('dark_oak_planks', 'r', 0, .35)], C.LOG: ['dark_oak_log'], SAIL: ['light_gray_wool', ('white_wool', 'n', .55, 1)], STEP: ['snow_block']}; return s
def forge():                                                                                     # Lava lord: get in close, or leap the lash
    s = Den(190, 116, 262, 41); M = T.M; G = 34; s.tunnel([(95, G + 14, 8), (100, G + 14, 28), (106, G + 9, 44), (95, G + 4, 62)], 6, 10); s.hollow(95, G + 14, 122, 76, 52, 66, .3, G - 12); s.hollow(95, G + 14, 216, 44, 44, 36, .16, G - 8)
    for x in range(1, 189): 
        for z in range(1, 261): pass
    low = M[:, G - 12:G - 6] == AIR; M[:, G - 12:G - 6][low] = LAVA
    def rockisle(x, z, r, y=G): [disk(x + np.sin(v) * .6, z + np.cos(v * 1.3) * .6, r * (1 + .09 * v), y - 1 - v, y - 1 - v, HOT if v else FLOOR, '8') for v in range(14)]
    path = [(95, 62, 9), (95, 78, 8), (72, 92, 8), (52, 112, 10), (70, 136, 8), (95, 122, 13), (124, 104, 8), (142, 126, 10), (122, 148, 8), (95, 162, 9)]
    for x, z, r in path: rockisle(x, z, r)
    hop = ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (1, 6), (6, 7), (7, 8), (8, 9), (5, 9), (5, 6))
    for i, j in hop:                                                                              # iron bridges on chains
        (x0, z0, _), (x1, z1, _) = path[i], path[j]; d = np.hypot(x1 - x0, z1 - z0); ux, uz = (x1 - x0) / d, (z1 - z0) / d
        for t in np.arange(0, d, .4):
            y = G - 1; [put(x0 + ux * t - uz * w, y, z0 + uz * t + ux * w, STEP) for w in np.arange(-2, 2.1, .5)]
            if int(t) % 14 == 5 and t % 1 < .4: [([put(x0 + ux * t - uz * w, v, z0 + uz * t + ux * w, CHAIN, LINK, (AIR,)) for v in range(G, 110)], put(x0 + ux * t - uz * w, G, z0 + uz * t + ux * w, PLINTH)) for w in (-2.4, 2.4)]
    box(92, 98, G, G + 9, 156, 188, AIR); box(90, 100, G - 3, G - 1, 158, 190, FLOOR)
    s.boulders(130, ROCK, 1.5, 5, lambda x, z: z > 60)
    # the forge front, cut into the far rock
    f = Face(95, G, 176, (0, -1)); box(58, 132, G - 6, G + 44, 176, 182, WALL); [box(a - 3, a + 3, G - 6, G + 46, 172, 176, PLINTH) for a in (62, 78, 112, 128)]; [box(58, 132, G + v, G + v, 173, 177, TRIM) for v in (0, 28, 45)]; portal(f, 6, 22, 5, m=TRIM); box(89, 101, G, G + 14, 168, 190, AIR); [box(89 + (v - 14), 101 - (v - 14), G + v, G + v, 168, 190, AIR) for v in range(15, 20)]; box(89, 101, G - 1, G - 1, 168, 190, FLOOR)
    for a in (70, 120):                                                                           # two mouths pouring fire
        box(a - 3, a + 3, G + 8, G + 20, 174, 177, AIR); box(a - 2, a + 2, G + 10, G + 18, 178, 178, LAVA); box(a - 1, a + 1, G - 6, G + 9, 172, 172, LAVA); box(a - 2, a + 2, G + 9, G + 9, 172, 177, PLINTH); box(a - 1, a + 1, G + 10, G + 10, 172, 177, LAVA)
        for u in (-3, -1, 1, 3): box(a + u, a + u, G + 17, G + 20, 174, 174, IRON, PANX)
    for x, z, w in ((26, 118, 5), (166, 110, 6), (140, 170, 4)):                                # falls of lava out of the walls
        c = np.nonzero(M[:, G + 20, z] == AIR)[0]; x = (c[0] + 1) if x < 95 else (c[-1] - 1)
        for a in range(-w, w + 1): h = 26 + int(6 * np.cos(a)); box(x - 1, x + 1, G - 7, G + h, z + a, z + a, LAVA)
    s.fangs(ROCK, 200, 6, 22, 0, lambda x, z: z > 60, G + 25)
    for x, z in ((30, 90), (38, 84), (34, 138), (42, 146), (156, 92), (148, 84), (160, 142), (152, 150), (110, 76), (76, 160)):                     # columns of basalt
        for a, b in ((0, 0), (3, 0), (-1, 3), (2, 3), (-3, 1), (0, -3), (-3, -2)): h = s.r.integers(-4, 14); disk(x + a, z + b, 1.5, G - 12, G + h, PILLAR, '8')
    disk(95, 216, 33, G - 8, G - 1, LAVA, 'o'); disk(95, 216, 27, G - 9, G - 2, HOT); disk(95, 216, 27, G - 1, G - 1, FLOOR); disk(95, 216, 27, G - 1, G - 1, TRIM, 'o', 25.6)                                                   # the boss's floor: an anvil ringed with fire
    box(90, 100, G - 3, G - 1, 180, 192, FLOOR); disk(95, 216, 13, G - 1, G - 1, DAIS, 'o', 11.6); disk(95, 216, 4, G - 1, G - 1, PLINTH)
    for i in range(8): th = np.pi / 4 * i + np.pi / 8; line((95 + np.cos(th) * 5, G - 1, 216 + np.sin(th) * 5), (95 + np.cos(th) * 11, G - 1, 216 + np.sin(th) * 11), DAIS); x, z = 95 + np.cos(th) * 31, 216 + np.sin(th) * 31; disk(x, z, 2, G - 9, G + 20, PLINTH, '8'); disk(x, z, 3, G + 14, G + 15, TRIM, '8'); line((x, G + 18, z), (95 + np.cos(th) * 6, G + 34, 216 + np.sin(th) * 6), CHAIN); put(x, G + 21, z, GLOW)
    disk(95, 216, 7, G + 33, G + 36, PLINTH, 'o', 4); disk(95, 216, 4, G + 34, G + 34, LAVA); [put(95, v, 216, CHAIN, LINK, (AIR,)) for v in range(G + 35, 112)]
    x, z = 95, 122; box(x - 5, x + 5, G, G + 1, z - 3, z + 3, PLINTH); box(x - 3, x + 3, G + 2, G + 4, z - 2, z + 2, IRON_ := TRIM); box(x - 6, x + 6, G + 5, G + 7, z - 3, z + 3, PLINTH); box(x - 9, x - 7, G + 6, G + 7, z - 2, z + 2, PLINTH); line((x + 3, G + 8, z), (x + 14, G + 22, z + 2), C.LOG); box(x + 11, x + 18, G + 20, G + 25, z - 1, z + 5, TRIM)          # an anvil as big as a house
    [C.standard(x + sx * (q - 2), z + 3, 4) for x, z, q in path for sx in (-1, 1) if q >= 9 and not setattr(C, 'G', G)]; [C.standard(x, z, 6) for x, z in ((80, 196), (110, 196))];  s.start = (95, G + 8, 10); s.goals = {'first isle': (95, G, 64), 'west isle': (52, G, 112), 'east isle': (142, G, 126), 'anvil isle': (86, G, 118), 'forge gate': (95, G, 178), 'fire anvil': (95, G, 212)}
    s.pal = {**METAL, ROCK: ['basalt', ('smooth_basalt', 'n', .52, 1), ('deepslate', 'n', 0, .30), ('magma_block', 'y', 0, 33)], HOT: ['smooth_basalt', ('magma_block', 'y', 0, 31), ('basalt', 'r', 0, .35)], DAIS: ['magma_block'], ROOF: ['deepslate_tiles', ('deepslate_tiles', 'r', 0, 0)], FLOOR: ['deepslate_tiles', ('cracked_deepslate_tiles', 'r', 0, .25)], WALL: ['polished_blackstone_bricks', ('cracked_polished_blackstone_bricks', 'r', 0, .2)], TRIM: ['polished_blackstone'], PLINTH: ['nether_bricks', ('red_nether_bricks', 'm', .62, 1)], STEP: ['exposed_cut_copper', ('cut_copper', 'r', 0, .5)], PILLAR: ['polished_basalt' if False else 'basalt', ('smooth_basalt', 'r', 0, .2)], PALE: ['polished_blackstone'], GOLD: ['gilded_blackstone'], GLOW: ['shroomlight'], C.LOG: ['dark_oak_log']}; return s
def sunken():                                                                                    # Kraken: keep close, the wave comes from outside. Three valves drop the water
    s = Den(190, 108, 262, 51); M = T.M; G = 26; W = G + 6; s.tunnel([(95, G + 12, 8), (95, G + 12, 30), (95, G + 8, 48)], 6, 11, .2); s.hollow(95, G + 16, 108, 78, 52, 68, .22, G); s.hollow(95, G + 14, 214, 47, 48, 42, .16, G - 6); box(84, 106, G, G + 18, 158, 186, AIR)
    cz = 108; box(24, 166, G - 1, G - 1, 50, 166, FLOOR); M[:, G - 1][M[:, G] == AIR] = FLOOR
    box(83, 107, G, G + 7, 42, 60, WALL); box(86, 104, G + 8, G + 18, 42, 62, AIR); box(84, 106, G + 7, G + 7, 42, 61, FLOOR); [box(90, 100, G + i, G + i, 61, 68 - i, STEP) for i in range(8)]                                  # landing and steps into the water
    for sx in (-1, 1):                                                                            # two rows of great columns; some have fallen
        for i, z in enumerate(range(68, 160, 13)):
            for j, a in enumerate((20, 40)):
                x = 95 + sx * a
                if (i + j * 2 + (sx > 0)) % 5 == 3: broken(x, z, G, 9 + (i * 7) % 11, 3, seed=i); ph = i * 1.3 + sx; [disk(x + np.cos(ph) * (6 + t) , z + np.sin(ph) * (6 + t), 2.6, G, G + 5, PILLAR) for t in range(0, 11) if t % 5 != 4]
                else: column(x, z, G, G + 34, 3); 
                
            lamps([(95 + sx * 12, z + 6)], G + 16 + i % 3 * 3, 26); lamps([(95 + sx * 30, z + 6)], G + 14, 32)
        for a in (20, 40): box(95 + sx * a - 2, 95 + sx * a + 2, G + 35, G + 39, 66, 160, WALL); box(95 + sx * a - 3, 95 + sx * a + 3, G + 40, G + 40, 66, 160, TRIM)
    for z in range(68, 160, 13):
        for u in range(-17, 18): h = 26 + int(9 * np.sqrt(max(0, 1 - (u / 17.) ** 2))); [put(95 + u, G + h + k, z + w, WALL if k < 3 else TRIM) for k in range(4) for w in (-1, 0, 1)] if (z + u * 3) % 31 > 3 else None
    ship(126, G + 1, 112, 66, 2.55, .42, 2, cut=lambda t: -.3 < t < -.12)
    for k, (x, z) in enumerate(((36, 78), (154, 92), (140, 150))):                                          # three drowned chapels, each with its valve
        for v in range(12): (box(x - 7, x + 7, G + v, G + v, z - 7, z + 7, WALL), box(x - 5, x + 5, G + v, G + v, z - 5, z + 5, AIR))
        box(x - 8, x + 8, G + 11, G + 11, z - 8, z + 8, TRIM); C.dome(x, z, 7, G + 12, 7, COPPER, 8); disk(x, z, 5, G + 11, G + 12, AIR); [box(*(x - 2, x + 2, G, G + 8, z - 9, z + 9) if q else (x - 9, x + 9, G, G + 8, z - 2, z + 2), AIR) for q in (0, 1)]; disk(x, z, 2, G, G + 6, PLINTH, '8'); gear((x, G + 8, z), 'y', 3, 8, COPPER, 1); [put(x + a, G + 9, z + b, LAMP, 0) if False else None for a, b in ((0, 0),)]; put(x, G + 9, z, GLOW)
    f = Face(95, G, 166, (0, -1)); box(56, 134, G, G + 42, 166, 170, WALL); [box(56, 134, G + v, G + v, 165, 171, TRIM) for v in (2, 26, 42)]; portal(f, 7, 20, 5); box(88, 102, G, G + 14, 160, 190, AIR); [column(x, 164, G, G + 25, 2) for x in (62, 74, 116, 128)]; [window(Face(x, G + 8, 166, (0, -1)), 2, 13, 2, GLASS) for x in (68, 122)]
    disk(95, 214, 41, G - 6, G - 6, FLOOR); disk(95, 214, 25, G - 6, G - 2, WALL); disk(95, 214, 25, G - 1, G - 1, DAIS); disk(95, 214, 26, G - 1, G - 1, TRIM, 'o', 23.6); box(88, 102, G - 6, G - 1, 170, 196, FLOOR)                                        # the boss's floor: an island in a round pool
    [disk(95, 214, q_, G - 1, G - 1, PLINTH, 'o', q_ - 1.4) for q_ in (20, 16)]; disk(95, 214, 12, G - 1, G - 1, COPPER, 'o', 10.6); disk(95, 214, 4, G - 1, G - 1, COPPER, 'o', 2.6)
    for i in range(10): th = np.pi / 5 * i + .31; x, z = 95 + np.cos(th) * 36, 214 + np.sin(th) * 36; (column(x, z, G - 6, G + 30, 2) if i % 4 != 1 else broken(x, z, G - 6, 14, 2, seed=i)); lamps([(95 + np.cos(th + .31) * 30, 214 + np.sin(th + .31) * 30)], G + 14, 26)
    disk(95, 214, 38, G + 31, G + 34, TRIM, 'o', 33)
    for y in range(G + 40, 108): disk(95 + (y - 70) * .25, 108, 12 + 3 * np.sin(y * .4), y, y, AIR); disk(95, 214, 8, y, y, AIR)
    s.boulders(120, ROCK, 1.5, 5, lambda x, z: 50 < z < 158); s.boulders(40, WALL, 1.5, 3, lambda x, z: 60 < z < 158); k = np.zeros_like(M, bool); k[:, G:W, 50:158] = True; M[k & (M == AIR)] = WATER; k[:] = False; k[:, G - 5:G - 1, 170:] = True; M[k & (M == AIR)] = WATER; box(56, 134, G, G + 2, 158, 163, FLOOR) if False else None
    k[:] = False; k[:, G:W, 158:166] = True; M[k & (M == AIR)] = WATER
    for i in range(7): box(88, 102, G, G + i, 170 - 7 + i, 178, STEP); 
    for i in range(7): box(88, 102, G, G + 6 - i, 178 + i, 178 + i, STEP); box(88, 102, G + 7 - i, G + 16, 178 + i, 178 + i, AIR)
    box(88, 102, G + 7, G + 13, 160, 178, AIR)
    s.scatter(MOSS, 0, 260, (FLOOR, WALL, TRIM), (AIR, WATER), size=lambda x, y, z: put(x, y - 1, z, MOSS)); s.fangs(ROCK, 220, 3, 10, 0, lambda x, z: 50 < z < 160, G + 38)
    x, z = np.nonzero((M[:, 40:].max(1) == ROCK) & (M[:, G + 30] == AIR)); q = [i for i in s.r.choice(len(x), 260, False) if 52 < z[i] < 250]                                   # creepers let down from the roof
    for i in q:
        a = np.nonzero(M[x[i], G:, z[i]] == AIR)[0]; y = G + a[-1] if len(a) and a[-1] < 78 else None
        if y: [put(x[i], y - v, z[i], C.IVY, 0, (AIR,)) for v in range(int(s.r.integers(4, 22)))]
    M[(M == GLOW) & False] = AIR; s.scatter(GLOW, 0, 0, (FLOOR,)); r = s.r; [put(r.integers(25, 165), G - 1, r.integers(62, 164), GLOW, 0, (FLOOR, MOSS)) for _ in range(170)]; [put(95 + np.cos(a) * 33, G - 6, 214 + np.sin(a) * 33, GLOW) for a in np.arange(0, 6.3, .26)]; [put(95 + np.cos(a) * q, G - 1, 214 + np.sin(a) * q, GLOW) for q, w in ((18, .52), (7, .785)) for a in np.arange(0, 6.2, w)]
    s.start = (95, G + 10, 10); s.goals = {'landing': (95, G + 8, 54), 'the nave': (95, None, 110), 'valve one': (32, None, 78), 'valve two': (150, None, 92), 'valve three': (136, None, 150), 'gate': (95, None, 172), 'round pool': (95, G, 210)}; s.goals = {k: (a, -1 if b is None else b, c) for k, (a, b, c) in s.goals.items()}
    s.pal = {**METAL, ROCK: ['tuff', ('stone', 'n', .55, 1), ('mossy_cobblestone', 'n', 0, .30)], WALL: ['tuff_bricks', ('mossy_stone_bricks', 'n', 0, .30), ('polished_tuff', 'r', .8, 1)], PILLAR: ['polished_diorite', ('calcite', 'r', 0, .5), ('dark_prismarine', 'y', 0, 33), ('prismarine', 'y', 33, 37)], TRIM: [('polished_tuff', 'polished_tuff_stairs', 'polished_tuff_slab', 'tuff_brick_wall')], PALE: ['calcite'], GOLD: ['weathered_cut_copper'], PLINTH: ['dark_prismarine'], FLOOR: ['tuff_bricks', ('stone_bricks', 'r', 0, .3), ('mossy_stone_bricks', 'n', 0, .33)], DARK: ['black_concrete'], DAIS: ['prismarine_bricks', ('dark_prismarine', 'n', .58, 1)], STEP: ['stone_bricks', ('mossy_stone_bricks', 'n', 0, .4)], COPPER: ['oxidized_cut_copper', ('weathered_cut_copper', 'n', .55, 1)], C.VERD: ['oxidized_cut_copper'], SEAM: ['weathered_cut_copper'], GLASS: ['light_blue_stained_glass_pane'], MOSS: ['moss_block'], C.IVY: ['vine'], GLOW: ['sea_lantern'], WOOD: ['dark_oak_planks', ('spruce_planks', 'r', 0, .2)], C.LOG: ['dark_oak_log'], SAIL: ['gray_wool', ('green_terracotta', 'n', .6, 1)]}; return s
def spider():                                                                                    # Spider queen: down and down a shaft hung with webs
    s = Den(150, 190, 150, 61); M = T.M; c = 75; r = s.r; B = 14; ph = lambda y: (178 - y) * .062
    for y in range(B + 26, 188): s.hollow(c + 3 * np.sin(y * .05), y, c + 3 * np.cos(y * .04), 30 + 5 * np.sin(y * .09), 3, 30 + 5 * np.cos(y * .075), .34)
    s.hollow(c, B + 14, c, 52, 34, 52, .22, B); M[:, B - 1][M[:, B] == AIR] = FLOOR
    ax, az = np.mgrid[0:150, 0:150]; an = np.arctan2(az - c, ax - c); q = np.hypot(ax - c, az - c)
    for i in range(0, 150 * 6):                                                                    # a ledge winding down the wall
        y = 178 - i / 6; a = i / 6 * .062; yy = int(np.floor(y))
        if y < B + 24: break
        edge = 24; k = (np.abs((an - a + np.pi) % (2 * np.pi) - np.pi) * np.maximum(q, 8) < 1.6) & (q > edge) & (q < 42)
        for v in range(1, 6): M[ax[k], yy + v, az[k]] = AIR
        k &= q < 40; M[ax[k], yy, az[k]] = STEP; M[ax[k], yy - 1, az[k]] = ROCK; M[ax[k], yy - 2, az[k]] = ROCK
    y0 = yy; a0 = a
    for i in range(0, 100):                                                                       # the last of it, a stair standing clear of the wall
        t = i / 4; y = y0 - t; a = a0 + t * .062
        if y < B: break
        k = (np.abs((an - a + np.pi) % (2 * np.pi) - np.pi) * np.maximum(q, 8) < 1.7) & (q > 25) & (q < 32); [M.__setitem__((ax[k], int(y) + v, az[k]), AIR) for v in range(1, 6)]; M[ax[k], int(y), az[k]] = STEP
        k &= (q > 27) & (q < 30); [M.__setitem__((ax[k], v, az[k]), ROCK) for v in range(B, int(y))] if i % 24 < 5 else None
    def web(p, R, n=9, tilt=None):                                                               # an orb web slung between walls
        p = np.array(p, float); u = np.array(tilt or (1, 0, .3), float); u /= np.linalg.norm(u); v = np.cross(u, (.2, 1, .1)); v /= np.linalg.norm(v)
        for i in range(n): a = 2 * np.pi * i / n + .2; line(p, p + (u * np.cos(a) + v * np.sin(a)) * R * 1.35, WEB, only=(AIR,))
        for rr in np.arange(3, R, 3.2):
            for i in range(n): a, b = 2 * np.pi * i / n + .2, 2 * np.pi * (i + 1) / n + .2; line(p + (u * np.cos(a) + v * np.sin(a)) * rr, p + (u * np.cos(b) + v * np.sin(b)) * rr, WEB, only=(AIR,))
    for y, R, a in ((150, 17, .3), (118, 20, 1.9), (84, 18, 3.1), (58, 21, .9)): web((c + 3, y, c + 2), R, 11, (np.cos(a), .25, np.sin(a)))
    def cocoon(x, y, z, L): [disk(x, z, 1.7 * np.sin(np.pi * (i + .6) / (L + 1)), y - i, y - i, PALE) for i in range(L)]; [put(x, y + i, z, WEB, 0, (AIR,)) for i in range(1, 26) if y + i < 188 and M[int(x), int(y + i), int(z)] == AIR]
    for i in range(26): a, d, y = r.uniform(0, 6.28), r.uniform(8, 20), r.integers(B + 30, 165); cocoon(c + np.cos(a) * d, y, c + np.sin(a) * d, int(r.integers(4, 9)))
    for i in range(34):                                                                           # threads across the shaft
        a, y = r.uniform(0, 6.28), r.integers(B + 26, 176); b = a + r.uniform(1.6, 4); line((c + np.cos(a) * 34, y, c + np.sin(a) * 34), (c + np.cos(b) * 34, y + r.integers(-14, 14), c + np.sin(b) * 34), WEB, only=(AIR,))
    for i in range(46):                                                                           # eggs heaped by the walls of the nest
        a = r.uniform(0, 6.28); 
        if abs((a - 1.2 + np.pi) % 6.283 - np.pi) < .25: continue
        d, e = r.uniform(40, 48), r.uniform(1.4, 3.6); x, z = c + np.cos(a) * d, c + np.sin(a) * d; [disk(x, z, e * np.sqrt(max(0, 1 - (v / e / 1.3) ** 2)), B + v + 1, B + v + 1, PALE if e < 2.9 else GLOW if False else PALE) for v in range(int(e * 1.3) + 1)]; put(x, B + 1, z, GLOW) if i % 3 == 0 else None
    for i in range(9): a = 2 * np.pi * i / 9 + .3; line((c + np.cos(a) * 46, B + 1, c + np.sin(a) * 46), (c + np.cos(a) * 34, B + 34, c + np.sin(a) * 34), WEB, 1 if i % 2 else 0, only=(AIR,))
    for v in range(-15, 16): x0, x1, z0, z1, dx, dz = region(c, c, 11); q_ = np.hypot(dx, dz) + (s.f[x0:x1, B + 48 + v, z0:z1] - .5) * 3; k = q_ < 10 * np.sqrt(max(0, 1 - ((v + (3 if v < 0 else 0)) / 15.5) ** 2)); M[x0:x1, B + 48 + v, z0:z1][k] = PALE; k &= (q_ > 6) & (s.r.random(k.shape) < .010); M[x0:x1, B + 48 + v, z0:z1][k] = GLOW          # the great egg, hung over the nest
    for i in range(14): a = 2 * np.pi * i / 14; line((c + np.cos(a) * 7, B + 56, c + np.sin(a) * 7), (c + np.cos(a + .3) * 40, B + 62 + i % 3 * 9, c + np.sin(a + .3) * 40), WEB, 1 if i % 3 == 0 else 0, only=(AIR,))
    s.boulders(80, ROCK, 1.5, 5, lambda x, z: np.hypot(x - c, z - c) > 36, 40)
    disk(c, c, 34, B - 1, B - 1, FLOOR); [disk(c, c, q_, B - 1, B - 1, HOT, 'o', q_ - 1.2) for q_ in (31, 21, 11)]                                                                     # the boss's floor: three rings, the mist spreads from the inner one
    s.scatter(BONE, 0, 60, (FLOOR,), size=lambda x, y, z: (line((x, y, z), (x + r.integers(-2, 3), y, z + r.integers(-2, 3)), BONE), None) if np.hypot(x - c, z - c) > 33 else None)
    for i in range(0, 150, 9): a = i * .062 + .02; y = 178 - i; (disk(c + np.cos(a) * 27, c + np.sin(a) * 27, 0, y, y + 2, C.LOG), put(c + np.cos(a) * 27, y + 3, c + np.sin(a) * 27, LAMP, LANT)) if y > B + 26 else None
    for i in range(90): a, y = r.uniform(0, 6.28), r.integers(B + 4, 175); d = next((d for d in range(20, 60) if not (0 <= int(c + np.cos(a) * d) < 150 and M[int(c + np.cos(a) * d), y, int(c + np.sin(a) * d)] == AIR)), None); [put(c + np.cos(a) * d + u, y + v, c + np.sin(a) * d + w, GLOW, 0, (ROCK,)) for u, v, w in ((0, 0, 0), (0, 1, 0), (0, 0, 1))] if d else None
    M[:, 186:] = AIR; s.start = (c + 30, 178, c + 0); s.goals = {'halfway': (int(c + 30 * np.cos(75 * .062)), 104, int(c + 30 * np.sin(75 * .062))), 'the nest': (c, B, c + 6)}
    s.pal = {**METAL, ROCK: ['deepslate', ('tuff', 'n', .56, 1), ('cobbled_deepslate', 'n', 0, .30)], FLOOR: ['cobbled_deepslate', ('deepslate', 'n', .55, 1)], STEP: ['cobbled_deepslate', ('tuff', 'r', 0, .2)], HOT: ['purple_terracotta'], PALE: ['white_wool', ('light_gray_wool', 'm', .5, 1)], GLOW: ['verdant_froglight'], C.LOG: ['dark_oak_log']}; return s
def aurora():                                                                                    # Lord of the abyss: he draws all things in; where the lights touch the ground a leap carries far
    s = Den(244, 224, 244, 71); M = T.M; r = s.r; cx, cy, cz, R = 122, 110, 122, 82; G = cy - 20
    x, y, z = np.ogrid[0:244, 0:224, 0:244]; dx, dy, dz = x - cx, y - cy, z - cz; q = np.sqrt(dx * dx + dy * dy + dz * dz).astype(np.float32); big = noise(s.d, (30, 26, 30), 72); mid = noise(s.d, (13, 11, 13), 73)
    hill = np.clip(-dy / 70., 0, 1) ** .8 * (6 + 34 * np.clip(big - .28, 0, 1) * (.5 + mid)) + 5 + 7 * mid; ridge = 1 - np.abs(noise(s.d, (24, 24, 24), 74) * 2 - 1)      # hills stand on the inside of the shell, crust is torn above
    face = np.clip((dy * .55 - dz * .75 - dx * .35) / R, 0, 1); torn = (ridge > .95 - .26 * np.clip((dy + 20) / 90., 0, 1) - face * .42) & (q > R - 26)
    out = R + (big - .5) * 9 + (mid - .5) * 4; M[(q > out) | (q < out - hill) | torn] = AIR; rock = M == ROCK
    k = np.zeros_like(rock); k[:, :-1] = rock[:, :-1] & ~rock[:, 1:]; M[k & (q < out - 3) & (dy < 40)] = SOD; M[rock & (q > out - 3.5)] = WALL                                            # what grows within, and the banded crust without
    W = cy - 58; k = (np.broadcast_to(y <= W, M.shape)) & (M == AIR) & (q < R - 4); M[k] = WATER; b = np.zeros_like(k); b[:, 1:] = k[:, 1:] & (M[:, :-1] != WATER); pts = np.argwhere(b); [put(a[0], a[1] - 1, a[2], GLOW) for a in pts[r.choice(len(pts), min(110, len(pts)), False)]]
    for v in range(cy - R + 8, G):                                                                # the stem that holds up the middle ground
        t = (v - (cy - R)) / (G - cy + R); rr = 10 + 9 * (1 - t) ** 3 + 22 * max(0, (t - .72) / .28) ** 1.7; x0, x1, z0, z1, ax, az = region(cx, cz, rr + 4); w = np.hypot(ax, az) < rr + (s.n[x0:x1, v, z0:z1] - .5) * 9 * (t < .985) + 2.2 * np.sin(np.arctan2(az, ax) * 9 + v * .05); M[x0:x1, v, z0:z1][w] = PILLAR
    disk(cx, cz, 32, G - 1, G - 1, FLOOR); disk(cx, cz, 32, G - 1, G - 1, TRIM, 'o', 30.4)               # the boss's floor
    for a, m in ((27, DAIS), (18, TRIM), (9, DAIS)): disk(cx, cz, a, G - 1, G - 1, m, 'o', a - 1.3)
    for i in range(12): th = np.pi / 6 * i; e = 26 if i % 3 == 0 else 17; line((cx + np.cos(th) * 9, G - 1, cz + np.sin(th) * 9), (cx + np.cos(th) * e, G - 1, cz + np.sin(th) * e), TRIM); put(cx + np.cos(th) * (e + 1), G - 1, cz + np.sin(th) * (e + 1), GLOW)
    def crystal(a, b, base, L, lean, rad_=1.6, m=SHARD):                                          # a leaning six-sided spike
        for v in np.arange(0, L, .5): t = v / L; disk(a + lean[0] * v, b + lean[1] * v, max(0, rad_ * min(1, (1 - t) * 2.6)), base + v, base + v, m, '8')
    for i in range(9):
        th = 2 * np.pi * i / 9 + .15
        if abs(((th - 2.05 + np.pi) % (2 * np.pi)) - np.pi) < .3: continue
        crystal(cx + np.cos(th) * 31, cz + np.sin(th) * 31, G - 3, 11 + i * 5 % 9, (np.cos(th) * .28, np.sin(th) * .28), 2); crystal(cx + np.cos(th + .09) * 33, cz + np.sin(th + .09) * 33, G - 4, 7, (np.cos(th + .5) * .4, np.sin(th + .5) * .4), 1.3)
    def isle(a, b, top, rr):                                                                     # a clod of ground adrift
        for v in range(int(rr * 1.5) + 2): x0, x1, z0, z1, ax, az = region(a, b, rr); w = np.hypot(ax, az) < rr * (1 - v / (rr * 1.6 + 2)) ** .75 + (s.f[x0:x1, int(top) - v, z0:z1] - .5) * (2 if v else .6); M[x0:x1, int(top) - v, z0:z1][w] = PILLAR if v > 1 else FLOOR if v == 0 else SOD
    a0, a1, n = -np.pi / 2, 2.05 + 0, 150; y0 = cy + 14; way = []
    for i in range(n + 1): t = i / n; th = a0 + (a1 - a0) * t; rr = 74 - 41 * t ** 1.1; way.append((cx + np.cos(th) * rr, y0 + (G - 1 - y0) * min(1, t * 1.02), cz + np.sin(th) * rr))
    for i, (a, v, b) in enumerate(way):                                                           # the way round and down
        f = int(round(v)); disk(a, b, 3.6, f + 1, f + 6, AIR); disk(a, b, 3.1, f, f, STEP); disk(a, b, 2.2, f - 1, f - 1, PILLAR); disk(a, b, 1.2 + (i % 11 == 5), f - 3 - (i % 11 == 5) * 3, f - 2, PILLAR)
    marks = [way[int(n * t)] for t in (.02, .32, .60, .86)]
    for j, (a, v, b) in enumerate(marks):                                                         # three springs of light on the way
        f = int(round(v)); g = np.array([a - cx, b - cz]); g /= np.linalg.norm(g); o = 0 if j == 0 else 7; A, B = a + g[0] * o, b + g[1] * o; isle(A, B, f, 9); [disk(A, B, 8, f + 1, f + 6, AIR)]
        if j == 0: s.start = (int(A), f, int(B)); box(A - 7, A - 5, f + 1, f + 13, B - 7, B - 5, TRIM); box(A + 5, A + 7, f + 1, f + 13, B - 7, B - 5, TRIM); [[put(A + u, f + 13 + int(5 * np.sqrt(1 - (u / 8.) ** 2)) + w, B - 6, TRIM) for w in (0, 1)] for u in range(-7, 8)]; put(A - 6, f + 14, B - 6, GLOW); put(A + 6, f + 14, B - 6, GLOW); continue
        A += g[0] * 3; B += g[1] * 3; disk(A, B, 3, f + 1, f + 1, TRIM, '8'); disk(A, B, 1, f + 2, f + 2, GLOW); [crystal(A + np.cos(e) * 3, B + np.sin(e) * 3, f + 1, 8, (-np.cos(e) * .16, -np.sin(e) * .16), 1) for e in (.5, 2.6, 4.7)]; s.goals[f'spring {j}'] = (int(a), f + 1, int(b))
    for i in range(13): th = r.uniform(0, 6.28); rr = r.uniform(44, 62); v = r.uniform(cy - 34, cy + 40); (isle(cx + np.cos(th) * rr, cz + np.sin(th) * rr, v, r.uniform(2.5, 5.5)) if min(np.hypot(np.hypot(cx + np.cos(th) * rr - p[0], cz + np.sin(th) * rr - p[2]), (v - p[1]) * .8) for p in way) > 15 else None)
    for b in range(int(s.start[2]) - 3, int(s.start[2]) + 46):                                     # a clear view in from the gate
        t = (b - s.start[2]) / 46.; rr = 10 + 26 * max(0, t); f = int(s.start[1]); X, Y = np.ogrid[0:244, 0:224]; w = (np.hypot(X - cx, (Y - f - 6 + 4 * t) * 1.2) < rr) & (Y > f + 1 - 16 * max(0, t - .3)); s_ = M[:, :, b]; s_[w & np.isin(s_, (ROCK, SOD, WALL)) | w & np.isin(s_, (PILLAR, FLOOR)) & (Y > f + 2)] = AIR
    h = np.array([cx, cy + 40, cz], float)                                                         # the heart: a cracked little moon
    x0, x1, z0, z1, ax, az = region(cx, cz, 13)
    for v in range(-12, 13):
        d = np.sqrt(ax ** 2 + az ** 2 + v * v); cr = np.abs(mid[x0:x1, int(h[1]) + v, z0:z1] - .5) < .035 + .02 * (v < 0); s_ = M[x0:x1, int(h[1]) + v, z0:z1]; s_[d < 11] = FROST; s_[(d < 11) & cr] = AIR; s_[d < 8.2] = GLOW
    for i in range(16): u = r.normal(size=3); u /= np.linalg.norm(u); p = h + u * r.uniform(15, 21); disk(p[0], p[2], r.uniform(.6, 1.9), p[1], p[1] + 1, FROST)
    def curtain(rb, amp, wv, ph, base, tall, span, seed):                                          # a hanging fold of light, green at the hem and violet above
        g = np.random.default_rng(seed); st_ = np.convolve(g.random(2000), np.ones(5) / 5, mode='same')
        for i, th in enumerate(np.arange(span[0], span[1], .0085)):
            rr = rb + amp * np.sin(wv * th + ph) + amp * .35 * np.sin(wv * 2.7 * th + ph * 2); a, b = cx + np.cos(th) * rr, cz + np.sin(th) * rr; edge = min(1, (th - span[0]) * 3, (span[1] - th) * 3); hh = tall * (.45 + .9 * st_[i % 2000]) * edge; f = base + 7 * np.sin(1.7 * th + ph)
            ray = .5 * np.sin(th * 61 + ph) + .5 * np.sin(th * 143 + 2 * ph) + (st_[(i * 3) % 2000] - .5) * 2; pn = PANX if abs(np.sin(th)) > .7 else PANZ                                          # rays: bright threads with dark between
            if abs((th + np.pi / 2 + np.pi) % (2 * np.pi) - np.pi) < .62: continue                             # parted before the gate, so the whole place is seen on entering
            for v in range(int(hh)):
                t = v / tall + g.normal(0, .035) - ray * .05
                if ray < -.55 + t * .9 and v > 1 or g.random() < (t - .35) * 1.1: continue
                put(a, f + v, b, AU1 if t < .07 else AU2 if t < .40 else AU3 if t < .66 else AU4, pn, (AIR,))
    curtain(56, 9, 4, .4, cy + 8, 58, (-.9, 2.5), 1); curtain(48, 8, 5, 2.1, cy + 16, 50, (2.4, 5.1), 2); curtain(52, 10, 3, 1.0, cy - 4, 40, (.2, 2.0), 5); curtain(68, 6, 6, 1.2, cy + 2, 34, (3.3, 5.9), 3); curtain(38, 5, 5, .2, cy + 30, 24, (.4, 2.9), 4)
    k = np.argwhere((M[:, :-3] == SOD) & (M[:, 1:-2] == AIR) & (M[:, 3:] == AIR)); k = k[(np.hypot(k[:, 0] - cx, k[:, 2] - cz) > 36) & (k[:, 1] < cy + 8)]
    for i in r.choice(len(k), min(150, len(k)), False):                                             # glass groves on the hills
        a, v, b = k[i]; L = r.integers(5, 15); u = r.normal(0, .16, 2)
        if min(np.hypot(np.hypot(a - p[0], b - p[2]), max(0, p[1] - v - L)) for p in way[::4]) < 7: continue
        crystal(a, b, v, L, u, r.uniform(.6, 1.9)); crystal(a + 1, b + 1, v, L * .55, -u * 1.8, .8); put(a - 1, v + 1, b, GLOW, 0, (AIR,)) if i % 3 == 0 else None
    n_ = np.array([.32, .93, -.16]); n_ /= np.linalg.norm(n_); d = dx * n_[0] + dy * n_[1] + dz * n_[2]; e = np.sqrt(np.maximum(0, q * q - d * d)); w = (np.abs(d) < 1.1) & (e > 93) & (e < 119) & ~((e > 103) & (e < 106)) & (s.f + (mid - .5) * .8 > .52); M[w & (M == AIR)] = FROST          # its ring of ice and stone
    put(0, 0, 0, AIR); s.goals.update({'middle ground': (cx, G, cz + 6)}); s.pal = {**METAL, ROCK: ['tuff', ('deepslate', 'n', .55, 1), ('cyan_terracotta', 'n', 0, .33)], WALL: ['cyan_terracotta', ('light_blue_terracotta', 'b', 0, .34), ('calcite', 'b', .44, .50), ('blue_terracotta', 'b', .62, .74), ('tuff', 'b', .74, 1)], SOD: ['light_blue_terracotta', ('calcite', 'n', .55, 1), ('cyan_terracotta', 'n', 0, .32)], PILLAR: ['deepslate', ('tuff', 'n', .55, 1), ('light_blue_terracotta', 'n', 0, .24)], FLOOR: ['polished_deepslate', ('deepslate_tiles', 'n', .55, 1)], STEP: ['polished_tuff', ('tuff_bricks', 'r', 0, .3)], TRIM: ['calcite', ('polished_diorite', 'r', 0, .3)], DAIS: ['cyan_terracotta'], GLOW: ['pearlescent_froglight'], SHARD: ['calcite', ('light_blue_terracotta', 'm', .46, .66), ('amethyst_block', 'm', .66, 1)], FROST: ['calcite', ('packed_ice', 'm', .6, 1), ('tuff', 'm', 0, .36)], AU1: ['lime_stained_glass_pane'], AU2: ['green_stained_glass_pane'], AU3: ['cyan_stained_glass_pane'], AU4: ['purple_stained_glass_pane']}; return s
def warren():                                                                                    # Goblin king: a nest of burrows on six levels, with the prison in the midst; you wake in one of its cells
    s = Den(232, 132, 232, 81); M = T.M; r = s.r; HX, HZ, HB = 112, 96, 57; PX, P0, P1, PF = 180, 52, 136, 57; BX, BZ, BF = 116, 118, 13; way = np.zeros(s.d, bool)
    def far_from(p, m=0):                                                                         # keeps burrows out of the great rooms
        x, y, z = p; return np.hypot(x - HX, z - HZ) > 31 + m and not (abs(x - PX) < 28 + m and P0 - 8 - m < z < P1 + 8 + m and PF - 7 < y < PF + 40) and not (y < 54 and np.hypot(np.hypot(x - BX, z - BZ), (y - BF) * .9) < 43 + m)
    def frame(p, d, f, w, lit):                                                                   # pit props: two posts and a beam
        n = np.array([-d[2], d[0]]) / (np.hypot(d[0], d[2]) + 1e-6); a, b = p[0] + n[0] * w, p[2] + n[1] * w; e, g = p[0] - n[0] * w, p[2] - n[1] * w
        for u, v in ((a, b), (e, g)): [put(u, f + i, v, C.LOG) for i in range(-1, 5)]
        line((a, f + 5, b), (e, f + 5, g), C.LOG); put(p[0], f + 4, p[2], LAMP, LANT) if lit else None
    def burrow(p, q, w=2.5, wind=1., lit=True):                                                    # a winding hole from one place to another
        p, q = np.array(p, float), np.array(q, float); L = np.hypot(*(q - p)[[0, 2]]); n = np.array([-(q - p)[2], 0, (q - p)[0]]) / max(L, 1)
        for _ in range(14):
            a, b = r.normal(0, .17, 2) * wind; t = np.linspace(0, 1, int(L * 1.25) + 3)[:, None]; way_ = p + (q - p) * t + n * L * (a * np.sin(np.pi * t) + b * np.sin(2 * np.pi * t)); way_[:, 1] += np.sin(np.pi * t[:, 0]) ** 2 * r.uniform(-.06, .06) * L
            if all(far_from(v) for v in way_ if min(np.hypot(*(v - p)[[0, 2]]), np.hypot(*(v - q)[[0, 2]])) > 6) and way_[:, [0, 2]].min() > 8 and way_[:, [0, 2]].max() < 223: break
        else: return False
        o = None
        for i, v in enumerate(way_):
            f = int(round(v[1])); ww = w + .55 * np.sin(i * .31 + p[0]); s.hollow(v[0], f + 1.7, v[2], ww, 3.1, ww, .42, f); disk(v[0], v[2], 1.6, f, f + 3, AIR); disk(v[0], v[2], 1.7, f - 1, f - 1, STEP, 'o'); o = f
        for i in range(7, len(way_) - 6, 13): d = way_[i + 1] - way_[i - 1]; frame(way_[i], d, int(round(way_[i][1])), 2.3, lit and i % 2 == 1 or i % 39 == 7)
        return True
    # ---- the great shaft, holed like a cheese
    for y in range(HB, 118): t = (y - HB) / 61.; w = 26 + 3.5 * np.sin(y * .13) - 14 * max(0, t - .72) / .28; s.hollow(HX + 2 * np.sin(y * .07), y, HZ + 2 * np.cos(y * .06), w, 3, w, .36, None if y > HB else HB)
    x0, x1, z0, z1, ax, az = region(HX, HZ, 34); k = M[x0:x1, HB, z0:z1] == AIR; M[x0:x1, HB - 1, z0:z1][k] = MOSS; k = np.hypot(ax - 9, az + 8) + (s.f[x0:x1, 5, z0:z1] - .5) * 4 < 8; M[x0:x1, HB - 1, z0:z1][k] = WATER; M[x0:x1, HB - 2, z0:z1][k] = MOSS
    nodes, mouth = [], []
    for j, y in enumerate((57, 69, 80, 90, 101)):
        for i in range(6 if j else 4):
            a = 2 * np.pi * i / (6 if j else 4) + j * .52 + .25; u, v = np.cos(a), np.sin(a); s.hollow(HX + u * 30, y + 2, HZ + v * 30, 5, 3.6, 5, .3, y); p = (HX + u * 34, y, HZ + v * 34)
            for q in np.arange(21, 34, .5): disk(HX + u * q, HZ + v * q, 2.6 if q > 22 else 1.8, y, y + 3, AIR); disk(HX + u * q, HZ + v * q, 2.8 if q > 22 else 1.8, y - 1, y - 1, STEP); disk(HX + u * q, HZ + v * q, 1.6, y - 2 - int(max(0, q - 23) * .5), y - 2, ROCK)
            mouth.append((p, a, y)); d = (u, 0, v); frame((HX + u * 27, y, HZ + v * 27), d, y, 2.6, True)
    def bridge(p, q, sag=2.6):                                                                    # planks on ropes, hung in a bow
        p, q = np.array(p, float), np.array(q, float); L = np.hypot(*(q - p)[[0, 2]]); n = np.array([-(q - p)[2], (q - p)[0]]) / L
        for i, t in enumerate(np.linspace(0, 1, int(L * 2) + 1)):
            v = p + (q - p) * t; f = int(round(v[1] - sag * 4 * t * (1 - t))) - 1; k_ = r.random() < .06 and .1 < t < .9
            for w in (-1, -.5, 0, .5, 1): put(v[0] + n[0] * w, f, v[2] + n[1] * w, WOOD if not (k_ and w > 0) else AIR); [put(v[0] + n[0] * w, f + h, v[2] + n[1] * w, AIR) for h in (1, 2, 3)]
            for w in (-1.9, 1.9): put(v[0] + n[0] * w, f + 1, v[2] + n[1] * w, C.LOG, POST, (AIR,)); (put(v[0] + n[0] * w, f + 2, v[2] + n[1] * w, LAMP, 0, (AIR,)) if i % 26 == 13 and w > 0 else None)
    at = lambda m, q=21: (HX + np.cos(m[1]) * q, m[2], HZ + np.sin(m[1]) * q); G_ = [[m for m in mouth if m[2] == y] for y in (57, 69, 80, 90, 101)]
    tied = [(m, G_[0][0]) for m in G_[0]]
    for j, g in enumerate(G_[1:]):
        for a, b in ((0, 3),) + (((1, 2), (4, 5)) if j % 2 else ((3, 4), (1, 5))): bridge(at(g[a]), at(g[b]), 2.4); tied.append((g[a], g[b]))
    for a, b in ((G_[0][1], G_[1][1]), (G_[1][4], G_[2][4]), (G_[2][1], G_[3][1]), (G_[3][5], G_[4][5]), (G_[1][2], G_[2][2]), (G_[3][2], G_[4][2])):                    # ladders of ledges round the wall, from level to level
        tied.append((a, b)); n = 26; d = ((b[1] - a[1] + np.pi) % (2 * np.pi)) - np.pi
        for i in range(n + 1):
            t = i / n; an = a[1] + d * t; f = int(round(a[2] + (b[2] - a[2]) * t))
            for q in (21.5, 22.5, 23.5, 24.5): u, v = HX + np.cos(an) * q, HZ + np.sin(an) * q; [put(u + e, f - 1, v + g, WOOD) for e in (0, .6) for g in (0, .6)]; [put(u + e, f + h, v + g, AIR) for e in (0, .6) for g in (0, .6) for h in (0, 1, 2)]
            if i % 6 == 3: [put(HX + np.cos(an) * 22, h, HZ + np.sin(an) * 22, C.LOG, 0, (AIR,)) for h in range(f - 7, f - 1)]
    # ---- the rooms
    for y in (28, 42, 60, 74, 88, 102):
        for _ in range(900):
            p = (r.uniform(17, 215), y + r.integers(-3, 4), r.uniform(17, 215))
            if far_from(p, 9) and all(np.hypot(p[0] - q[0], p[2] - q[2]) > 30 or abs(p[1] - q[1]) > 11 and np.hypot(p[0] - q[0], p[2] - q[2]) > 12 for q in nodes): nodes.append(p)
    n0 = len(nodes); size = [(r.uniform(6, 11), r.uniform(4.5, 7), r.uniform(6, 11)) for _ in nodes]
    for (x, y, z), (a, b, e) in zip(nodes, size): s.hollow(x, y + b * .45, z, a, b, e, .34, y)
    gate = [(PX, PF, 41), (PX, PF, 147)]; hole = (PX + 31, PF, 97); s.hollow(PX + 31, PF + 2, 97, 5, 3.6, 6, .3, PF); allp = nodes + [m[0] for m in mouth] + gate + [hole]; N = len(allp); s.rooms = nodes
    near = sorted((np.hypot(allp[a][0] - allp[b][0], allp[a][2] - allp[b][2]) + abs(allp[a][1] - allp[b][1]) * .8, a, b) for a in range(N) for b in range(a) if not (n0 <= a < n0 + len(mouth) and n0 <= b < n0 + len(mouth)) and abs(allp[a][1] - allp[b][1]) < .62 * np.hypot(allp[a][0] - allp[b][0], allp[a][2] - allp[b][2]))
    root = list(range(N)); deg = [0] * N
    def find(a):
        while root[a] != a: a = root[a]
        return a
    for a, b in tied: root[find(n0 + mouth.index(a))] = find(n0 + mouth.index(b))                     # what bridges and ledges join already
    cnt = 0
    for d, a, b in near:
        if d > 78: break
        fresh = find(a) != find(b); extra = d < 46 and deg[a] < 3 and deg[b] < 3 and r.random() < .55 and N - 1 not in (a, b)
        if (fresh or extra) and burrow(allp[a], allp[b], r.uniform(2.1, 3.0)): root[find(a)] = find(b); deg[a] += 1; deg[b] += 1; cnt += 1
    for a in range(n0):                                                                           # no room hangs on one thread
        for d, u, v in near:
            if deg[a] > 1 or d > 60: break
            if a in (u, v) and N - 1 not in (u, v) and burrow(allp[u], allp[v], 2.4): deg[u] += 1; deg[v] += 1; cnt += 1
    blind = 0
    for i in r.permutation(n0)[:26]:                                                              # and holes that lead nowhere
        a = r.uniform(0, 6.28); L = r.uniform(15, 26); p = nodes[i]; q = (p[0] + np.cos(a) * L, p[1] + r.integers(-5, 6), p[2] + np.sin(a) * L)
        if 12 < q[0] < 220 and 12 < q[2] < 220 and far_from(q, 2) and burrow(p, q, 1.9, 1, False): blind += 1; s.hollow(q[0], q[1] + 1.5, q[2], 3.4, 3, 3.4, .3, q[1])
    k = np.zeros_like(M, bool); k[:, :-1] = np.isin(M[:, :-1], (ROCK,)) & (M[:, 1:] == AIR); k &= s.n > .5; M[k] = MOSS                                   # soft earth on the floors
    # ---- what the rooms are for
    def shroom(x, y, z, h, w, m=CAP):
        [put(x, y + i, z, STEM) for i in range(h)]; disk(x, z, w, y + h, y + h, m, 'o'); disk(x, z, w - 1, y + h + 1, y + h + 1, m, 'o'); disk(x, z, w, y + h - 1, y + h - 1, m, 'o', w - 1.2); put(x + 1, y + h - 1, z, GLOW)
    def cask(x, y, z): [put(x + e, y, z + g, CASK, 0, (AIR,)) for e in (0, 1) for g in (0, 1)]; put(x, y + 1, z, CASK, 0, (AIR,))
    def heap(x, y, z, e, m): [disk(x, z, e * (1 - v / (e * .7 + 1)) ** .8 + r.uniform(-.3, .3), y + v, y + v, m) for v in range(int(e * .7) + 1)]
    kinds = {}
    for i, ((x, y, z), (a, b, e)) in enumerate(zip(nodes, size)):
        kind = i % 6; kinds.setdefault(kind, []).append((x, y, z)); ring = lambda q, n, o=.3: [(x + np.cos(o + 2 * np.pi * j / n) * a * q, z + np.sin(o + 2 * np.pi * j / n) * e * q) for j in range(n)]; free = lambda u, v: M[int(u), int(y), int(v)] == AIR and M[int(u), int(y) - 1, int(v)] != AIR
        if kind == 0: [shroom(u, y, v, int(r.integers(2, 5)), r.uniform(1, 2.1)) for j, (u, v) in enumerate(ring(.72, 6)) if free(u, v)]
        elif kind == 1: [cask(u, y, v) for u, v in ring(.75, 7) if free(u, v)]
        elif kind == 2: [(box(u - 1, u, y, y, v - 1, v + 1, HAY), put(u, y, v + 1, RAG)) for u, v in ring(.68, 5) if free(u, v)]
        elif kind == 3: [heap(u, y, v, r.uniform(1.2, 2.6), BONE) for u, v in ring(.7, 4) if free(u, v)]
        elif kind == 4: [heap(u, y, v, r.uniform(1.2, 2.4), CRACK) for u, v in ring(.72, 5) if free(u, v)]; [put(x + j, y, z, IRON, PANZ, (AIR,)) for j in ()]
        else: disk(x, z, 2, y - 1, y - 1, HOT); [put(x + u, y, z + v, CRACK, SLAB) for u, v in ((-3, 0), (3, 0), (0, -3), (0, 3), (2, 2), (-2, 2), (2, -2), (-2, -2))]
        h = next((v for v in range(int(y) + 2, int(y) + 16) if M[int(x), v, int(z)] != AIR), 0)
        if h > y + 5: [put(x, v, z, CHAIN, LINK) for v in range(int(y) + 5, h)]; put(x, y + 4, z, LAMP, LANT)
    # ---- the prison
    s.hollow(PX, PF + 15, (P0 + P1) / 2, 12, 21, 47, .24, PF); box(PX - 12, PX + 12, PF, PF + 27, P0, P1, AIR); box(PX - 22, PX + 22, PF - 1, PF - 1, P0, P1, FLOOR); cells = []
    for q in (-1, 1):
        X_ = lambda a, b: (min(PX + q * a, PX + q * b), max(PX + q * a, PX + q * b))
        box(*X_(13, 22), PF, PF + 28, P0, P1, WALL)
        for t in range(3):
            F = PF + 9 * t
            if t: box(*X_(9, 13), F - 1, F - 1, P0, P1, FLOOR); [put(PX + q * 9, F, z, IRON, PANZ) for z in range(P0, P1 + 1)]; [(put(PX + q * 9, F + v, z, TRIM) for v in (0, 1)) for z in ()]
            for i, z in enumerate(range(P0 + 2, P1 - 6, 8)):
                box(*X_(13, 20), F, F + 4, z, z + 6, AIR); [put(PX + q * 13, F + v, z + w, IRON, PANZ) for v in range(5) for w in range(7)]; box(*X_(14, 20), F - 1, F - 1, z, z + 6, MOSS if (i * 7 + t) % 5 == 0 else FLOOR); [box(*X_(13, 13), F, F + 5, w, w, TRIM) for w in (z - 1, z + 7)]; box(*X_(13, 13), F + 5, F + 5, z, z + 6, C.LOG)
                own = q == 1 and t == 0 and i == 5; opened = (i * 5 + t * 3 + (q > 0)) % 7 in (0, 3) and not own
                if opened: box(*X_(13, 13), F, F + 2, z + 2, z + 4, AIR); [put(PX + q * 12 - 0, F + v, z + 1, IRON, PANX) for v in range(3)] if t == 0 else None
                box(*X_(18, 20), F, F, z, z + 1, HAY); put(PX + q * 19, F, z + 1, RAG); [put(PX + q * 20, F + v, z + 4, CHAIN, LINK) for v in (2, 3, 4)]
                if (i + t) % 3 == 0: put(PX + q * 17, F, z + 5, BONE); put(PX + q * 18, F, z + 5, BONE, SLAB)
                if (i * 3 + t + (q > 0)) % 4 == 0 or own: put(PX + q * 16, F + 4, z + 3, LAMP, LANT)
                if own: s.start = (PX + 16, F, z + 3); box(*X_(20, 31), F, F + 2, z + 2, z + 4, AIR); box(*X_(20, 31), F - 1, F - 1, z + 2, z + 4, MOSS); heap(PX + 18, F, z + 6, 1.6, CRACK)
                cells.append(z)
        for z in range(P0 + 1, P1, 8):                                                             # piers and brackets
            box(*X_(12, 12), PF, PF + 27, z, z, TRIM); [put(PX + q * 11, PF + 9 * t - 2, z, TRIM) for t in (1, 2)]; [put(PX + q * 10, PF + 9 * t - 2, z, TRIM) for t in (1, 2)]; [(put(PX + q * 10, PF + 9 * t - 3, z, LAMP, LANT) if t < 3 else put(PX + q * 11, PF + 25, z, LAMP, LANT)) for t in (1, 2, 3) if (z // 8 + t) % 2 == 0]; put(PX + q * 11, PF + 26, z, TRIM)
            box(*X_(12, 12), PF + 9, PF + 11, z, z, AIR); box(*X_(12, 12), PF + 18, PF + 20, z, z, AIR)
    for t, q, z in ((0, -1, P0 + 14), (1, 1, P1 - 14)):                                             # stairs from tier to tier
        d = 1 if q < 0 else -1
        for i in range(9):
            for w in (6, 7, 8): box(PX + q * w, PX + q * w, PF + 9 * t + (0 if t == 0 else i - 1), PF + 9 * t + i - 1, z + d * i, z + d * i, FLOOR); put(PX + q * w, PF + 9 * t + i, z + d * i, FLOOR, SZ if d > 0 else Sz); [put(PX + q * w, PF + 9 * t + i + v, z + d * i, AIR) for v in (1, 2, 3)]
        e = z + d * 9; box(min(PX + q * 6, PX + q * 9), max(PX + q * 6, PX + q * 9), PF + 9 * t + 8, PF + 9 * t + 8, e if d > 0 else e - 2, e + 2 if d > 0 else e, FLOOR); box(PX + q * 9, PX + q * 9, PF + 9 * t + 9, PF + 9 * t + 9, e if d > 0 else e - 2, e + 2 if d > 0 else e, AIR)
        if t: box(min(PX + q * 6, PX + q * 9), max(PX + q * 6, PX + q * 9), PF + 8, PF + 8, z + 1, z + 4, FLOOR); box(PX + q * 9, PX + q * 9, PF + 9, PF + 9, z + 1, z + 3, AIR)
    for t, z in ((1, 92), (2, 72), (2, 108)):                                                      # ways across
        F = PF + 9 * t; box(PX - 9, PX + 9, F - 1, F - 1, z - 1, z + 1, WOOD); box(PX - 9, PX + 9, F, F, z - 1, z + 1, AIR); [put(PX + u, F, z + w, C.LOG, POST) for u in range(-8, 9) for w in (-2, 2)]; [put(PX + u, F - 1, z + w, C.LOG) for u in range(-8, 9) for w in (-2, 2)]
    for u, z, h in ((-3, 64, 13), (4, 82, 7), (-4, 102, 16), (3, 122, 11)):                           # hanging cages
        f = PF + h; box(PX + u - 2, PX + u + 2, f, f, z - 2, z + 2, WOOD); box(PX + u - 2, PX + u + 2, f + 5, f + 5, z - 2, z + 2, C.LOG)
        for v in range(1, 5): [put(PX + u + a, f + v, z + b, IRON, PANZ if abs(a) == 2 else PANX) for a in range(-2, 3) for b in range(-2, 3) if max(abs(a), abs(b)) == 2]
        [put(PX + u, v, z, CHAIN, LINK, (AIR,)) for v in range(f + 6, PF + 42)]; put(PX + u, f + 1, z, BONE); put(PX + u, f + 4, z, LAMP, LANT) if h % 2 else None
    box(PX - 3, PX + 3, PF, PF, 90, 96, CRACK); box(PX - 2, PX + 2, PF + 1, PF + 1, 91, 95, WOOD); cask(PX - 2, PF + 2, 91); put(PX + 2, PF + 2, 95, LAMP); put(PX + 1, PF + 2, 92, HOARD); s.goals['warden'] = (PX, PF, 86)      # the warden's stand, with the key
    for z, d in ((P0 - 1, -1), (P1 + 1, 1)):                                                       # its two gates
        for i in range(11): s.hollow(PX, PF + 3, z + d * i, 5, 6, 3, .2, PF); disk(PX, z + d * i, 3.6, PF - 1, PF - 1, FLOOR); disk(PX, z + d * i, 3, PF, PF + 4, AIR)
        for u in range(-8, 9): [put(PX + u, PF + v, z, TRIM if not inside_arch(np.float64(u), np.float64(v), 3.6, 7) else AIR) for v in range(-1, 12)]
        for u in range(-3, 4): [put(PX + u, PF + v, z, IRON, PANX) for v in (4, 5, 6) if inside_arch(np.float64(u), np.float64(v), 3.6, 7)]
    # ---- down to the king's hall
    s.hollow(BX, BF + 9, BZ, 37, 25, 37, .2, BF); disk(BX, BZ, 31, BF, BF + 14, AIR); disk(BX, BZ, 33, BF - 1, BF - 1, FLOOR)
    for a, m in ((30, TRIM), (20, HOT), (10, TRIM)): disk(BX, BZ, a, BF - 1, BF - 1, m, 'o', a - 1.4)
    for i in range(12): th = 2 * np.pi * i / 12; [disk(BX + np.cos(th) * q, BZ + np.sin(th) * q, .6, BF - 1, BF - 1, TRIM) for q in np.arange(10, 20, .5)]
    down = [(HX - 8, HB, HZ - 4), (HX - 20, HB, HZ - 6), (74, 50, 82), (56, 40, 100), (54, 30, 128), (66, 21, 156), (92, BF + 1, 168), (BX, BF, 164), (BX, BF, BZ + 30)]
    for p, q in zip(down, down[1:]):
        p, q = np.array(p, float), np.array(q, float); L = int(np.hypot(*(q - p)[[0, 2]]) * 1.3) + 1
        for i in range(L + 1): v = p + (q - p) * i / L; f = int(round(v[1])); s.hollow(v[0], f + 2.4, v[2], 4.2, 4.8, 4.2, .36, f); disk(v[0], v[2], 2.8, f, f + 4, AIR); disk(v[0], v[2], 3, f - 1, f - 1, STEP); (frame(v, q - p, f, 3.6, True) if i % 14 == 7 else None)
    for v in range(0, 12): [put(BX + u, BF + v, 153, IRON if inside_arch(np.float64(u), np.float64(v), 3, 8) and v > 3 else AIR if inside_arch(np.float64(u), np.float64(v), 3, 8) else CRACK if (u * 3 + v) % 5 == 0 else WALL, PANX if inside_arch(np.float64(u), np.float64(v), 3, 8) and v > 3 else 0) for u in range(-6, 7)]
    for i in range(8):                                                                            # timbered columns, his spoils heaped between
        th = 2 * np.pi * (i + .5) / 8; u, v = BX + np.cos(th) * 34, BZ + np.sin(th) * 34; disk(u, v, 2.2, BF, BF + 24, WALL); disk(u, v, 3, BF, BF + 1, TRIM); disk(u, v, 2.8, BF + 9, BF + 9, C.LOG); disk(u, v, 2.8, BF + 17, BF + 17, C.LOG); put(u - np.cos(th) * 3, BF + 8, v - np.sin(th) * 3, LAMP); put(u - np.cos(th) * 3, BF + 9, v - np.sin(th) * 3, C.LOG)
        th += np.pi / 8; u, v = BX + np.cos(th) * 35, BZ + np.sin(th) * 35
        if abs(((th - np.pi / 2 + np.pi) % (2 * np.pi)) - np.pi) > .5: heap(u, BF, v, r.uniform(4, 6.5), HOARD if i % 2 else CASK); heap(u + 3, BF, v + 2, 3, HOARD)
    z = BZ - 27                                                                                   # a throne built of the gates he stole
    for i in range(5): box(BX - 13 + i * 1.5, BX + 13 - i * 1.5, BF + i, BF + i, z - 10, z - i, WALL if i % 2 else TRIM)
    box(BX - 2, BX + 2, BF, BF + 4, z - 5, z, RAG); [box(BX - 2, BX + 2, BF + i, BF + i, z - i, z - i, RAG) for i in range(5)]; [box(BX - 2, BX + 2, BF + i + 1, BF + 4, z - i, z - i, AIR) for i in range(4)]
    for u0, h, w, d in ((0, 27, 6, 9), (-9, 20, 4, 8), (9, 22, 4, 8)):                               # three portcullises on end
        for a in range(-w, w + 1): [put(BX + u0 + a, BF + 5 + v, z - d, C.LOG if abs(a) == w or v % 9 == 0 or not inside_arch(np.float64(a), np.float64(v), w - 1, h - 1) else IRON, 0 if abs(a) == w or v % 9 == 0 or not inside_arch(np.float64(a), np.float64(v), w - 1, h - 1) else PANX) for v in range(h) if inside_arch(np.float64(a), np.float64(v), w, h)]
    box(BX - 4, BX + 4, BF + 5, BF + 7, z - 8, z - 5, WOOD); box(BX - 5, BX - 4, BF + 5, BF + 10, z - 8, z - 5, C.LOG); box(BX + 4, BX + 5, BF + 5, BF + 10, z - 8, z - 5, C.LOG); box(BX - 3, BX + 3, BF + 7, BF + 7, z - 7, z - 5, RAG)
    for a in (-5, 5): box(BX + a - 1, BX + a + 1, BF + 11, BF + 11, z - 7, z - 5, HOARD); put(BX + a, BF + 12, z - 6, LAMP)
    for a in (-11, 11): disk(BX + a, z + 1, 1.6, BF, BF + 6, C.LOG); disk(BX + a, z + 1, 2.4, BF + 7, BF + 7, TRIM); disk(BX + a, z + 1, 1.5, BF + 8, BF + 8, GLOW)
    for a in (-7, 7, -13, 13): [put(BX + a, v, z - 6, CHAIN, LINK, (AIR,)) for v in range(BF + 17, BF + 40)]; put(BX + a, BF + 16, z - 6, LAMP, LANT)
    for a in range(-6, 7): put(BX + a, BF + 32 - abs(a) // 2 + (3 if a % 3 == 0 else 0), z - 9, HOARD); box(BX + a, BX + a, BF + 30 - abs(a) // 2, BF + 32 - abs(a) // 2, z - 9, z - 9, HOARD)      # and the crown over it
    for a, g in ((-10, 3), (10, 2), (-15, 6), (16, 7)): heap(BX + a, BF, z + g, 3.6, HOARD)
    for i in range(3): u, v = BX + (-13, 0, 13)[i], BZ + (-4, 6, -4)[i]; [put(u, y_, v, CHAIN, LINK, (AIR,)) for y_ in range(BF + 17, BF + 40)]; disk(u, v, 3, BF + 16, BF + 16, C.LOG, 'o', 1.6); [put(u + np.cos(a) * 3, BF + 17, v + np.sin(a) * 3, LAMP) for a in np.arange(0, 6.2, 1.05)]; line((u - 3, BF + 16, v), (u + 3, BF + 16, v), C.LOG); line((u, BF + 16, v - 3), (u, BF + 16, v + 3), C.LOG)
    # ---- roots, webs, great mushrooms in the shaft
    k = np.argwhere(np.isin(M[:, 2:], (ROCK, MOSS)) & (M[:, 1:-1] == AIR) & (M[:, :-2] == AIR))
    for i in r.choice(len(k), 2600, False):
        x, y, z = k[i]; y += 1; L = int(r.integers(1, 6)); q = [M[x, y - j, z] == AIR for j in range(L + 4) if y - j > 0]
        if all(q): [put(x, y - j, z, HANG, POST) for j in range(L)]
    for a, d, h, w in ((1.2, 17, 13, 6), (2.6, 19, 9, 4.5), (4.4, 15, 17, 7), (5.5, 20, 7, 4), (.3, 20, 10, 5)): u, v = HX + np.cos(a) * d, HZ + np.sin(a) * d; [disk(u, v, 1, HB + j, HB + j, STEM) for j in range(h)]; [disk(u, v, w * np.cos(j / 4.5 * 1.45), HB + h + j, HB + h + j, CAP) for j in range(4)]; disk(u, v, w, HB + h - 1, HB + h - 1, CAP, 'o', w - 1.4); [put(u + np.cos(b) * w * .55, HB + h - 1, v + np.sin(b) * w * .55, GLOW) for b in (0, 2.1, 4.2)]
    s.scatter(STEM, 0, 60, (MOSS,)); far = [p for p in kinds[4] + kinds[1] + kinds[3]]; far.sort(key=lambda p: -np.hypot(p[0] - HX, p[2] - HZ)); keys = []
    for p in far:
        if len(keys) < 3 and all(np.hypot(p[0] - q[0], p[2] - q[2]) > 90 for q in keys): keys.append(p); disk(p[0], p[2], 1.4, p[1], p[1], TRIM); put(p[0], p[1] + 1, p[2], HOARD)
    s.goals.update({f'key {i + 1}': (int(p[0]), int(p[1]), int(p[2])) for i, p in enumerate(keys)}); s.goals.update({'shaft': (HX - 6, HB, HZ), 'top of shaft': tuple(int(v) for v in G_[4][0][0]), 'third tier': (PX - 11, PF + 18, 100), 'king': (BX, BF, BZ)}); s.goals.update({f'room {i}': (int(p[0]), int(p[1]), int(p[2])) for i, p in enumerate(nodes)})
    print(n0, 'rooms', cnt, 'burrows', blind, 'blind', len(set(map(find, range(N)))), 'parts')
    s.pal = {**METAL, ROCK: ['packed_mud', ('dirt', 'm', .46, .56), ('coarse_dirt', 'm', .56, 1), ('tuff', 'n', 0, .26)], MOSS: ['coarse_dirt', ('rooted_dirt', 'n', .6, 1), ('packed_mud', 'r', 0, .2)], STEP: ['rooted_dirt', ('coarse_dirt', 'r', 0, .35), ('gravel', 'r', .92, 1)], FLOOR: ['cobbled_deepslate', ('deepslate_tiles', 'n', .5, 1), ('gravel', 'r', 0, .04)], WALL: ['stone_bricks', ('cracked_stone_bricks', 'r', 0, .22), ('mossy_stone_bricks', 'n', .64, 1), ('mud_bricks', 'n', 0, .28)], TRIM: ['polished_deepslate'], CRACK: ['cobblestone', ('mossy_cobblestone', 'r', 0, .4)], C.LOG: [('stripped_spruce_log', 'spruce_stairs', 'spruce_slab', 'spruce_fence')], WOOD: ['spruce_planks', ('dark_oak_planks', 'r', 0, .25)], HAY: ['hay_block'], RAG: ['red_terracotta'], HOARD: ['gold_block', ('raw_gold_block', 'r', 0, .55)], CAP: ['brown_mushroom_block'], STEM: ['mushroom_stem'], CASK: ['barrel'], GLOW: ['shroomlight'], HOT: ['red_terracotta', ('magma_block', 'r', 0, .12)], HANG: [('dark_oak_planks', 'dark_oak_stairs', 'dark_oak_slab', 'dark_oak_fence')]}; return s
DENS = dict(pyramid=pyramid, clockwork=clockwork, fleet=fleet, forge=forge, sunken=sunken, spider=spider, aurora=aurora, warren=warren)
if __name__ == '__main__':
    for n in sys.argv[2:] or DENS: DENS[n]().save(f'{sys.argv[1]}/{n}.npz')
