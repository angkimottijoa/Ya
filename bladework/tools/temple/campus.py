"""The whole academy: school.py's quadrangle on an upper terrace, and round it a great lower court, a chapel, a duelling ring, a glass dome over a giant tree, a street of houses and the Archive.
usage: campus.py <out.npz>"""
import sys, numpy as np, temple as T, school as C
from temple import *
from school import *
X, Y, Z, LO, UP = 424, 300, 444, 70, 96; CORE = (100, 34, 150)
def core():
    m, h = np.zeros((222, 236, 236), np.uint8), np.zeros((222, 236, 236), np.uint8); C.use(m, h, 62)
    for f in (C.front, C.refectory, C.library, C.join, C.quad, C.clock, C.observatory, C.glasshouse, C.approach): f()
    m[:, 0] = 0; return m, h
def island():
    M = T.M; x, z = np.mgrid[0:X, 0:Z].astype(np.float32); n1, n2, n3 = noise((X, Z), (44, 44), 81), noise((X, Z), (15, 15), 82), noise((X, Z), (5, 5), 83); e = (n1 - .5) * .24 + (n2 - .5) * .10 + (n3 - .5) * .025
    q = (np.abs((x - 212) / 206.) ** 3 + np.abs((z - 206) / 204.) ** 3) ** (1 / 3) + e; far = np.hypot((x - 210) / 44., (z - 404) / 38.) + e; q = np.minimum(q, far + np.clip((z < 372) * 9, 0, 9)); cut = (np.abs(z - 371 - (n2 - .5) * 10) < 9 + (n3 - .5) * 6); q = np.where(cut & (q < 1), .985 + n3 * .05, q)
    sd = np.maximum(np.maximum(26 - x, x - 404), np.maximum(149 - z, z - 446)); t = np.clip((sd + (n2 - .5) * 14 + 6) / 18, 0, 1); lvl = UP - (UP - LO) * t                                 # upper ground, falling to the lower on three sides
    lvl = np.where((z < 149) & (x > 70) & (x < 322), LO, lvl); lvl = np.where((z >= 149) & (x > 26) & (x < 404), UP, lvl); top = lvl - 1 - np.clip((q - .82) / .18, 0, 1) ** 1.5 * 34 * (.35 + n1)
    rid = 1 - np.abs(noise((X, Z), (19, 19), 85) * 2 - 1); low = np.clip(LO - 20 - 46 * np.clip(1 - q, 0, 1) ** .45 - np.clip(rid - .5, 0, 1) * 44 * np.clip((1 - q) * 4, 0, 1) - (n3 - .5) * 7, 1, LO)
    for y in range(1, UP): k = (y <= top) & (y >= low) & (q < 1); M[:, y][k] = ROCK; M[:, y][k & (y > top - 1)] = SOD
    M[(M == ROCK) & (noise((X, Y, Z), (11, 6, 11), 87) > .82)] = AIR
    for a, b, c, d, l in ((100, 322, 150, 352, UP), (128, 292, 28, 150, LO), (36, 100, 158, 346, UP), (326, 398, 196, 268, UP), (182, 238, 382, 430, UP), (76, 118, 44, 140, LO), (296, 398, 44, 142, LO)): box(a, b, l - 16, l - 2, c, d, ROCK); s = M[a:b + 1, l - 1, c:d + 1]; s[(s == AIR) | (s == ROCK)] = SOD
def lower():
    G = LO; box(196, 224, G - 1, G - 1, 6, 36, FLOOR); box(158, 262, G - 1, G - 1, 52, 122, FLOOR)
    for a, b in ((164, 200), (220, 256)): 
        for c, d in ((58, 80), (90, 112)): box(a, b, G - 1, G - 1, c, d, LAWN); C.ring(a - 1, b + 1, G - 1, c - 1, d + 1, PLINTH)
    wing(140, 194, 36, 52, 31, 'x', 8, 7, 1.4, True, stacks=2, ends=(1, 0)); wing(226, 280, 36, 52, 31, 'x', 8, 7, 1.4, True, stacks=2, ends=(0, 1)); wing(140, 157, 53, 122, 25, 'z', 8, 7, 1.4, True, stacks=3); wing(263, 280, 53, 122, 25, 'z', 8, 7, 1.4, True, stacks=3)
    box(194, 226, G - 1, G + 40, 34, 54, BRICK); box(197, 223, G + 20, G + 38, 37, 51, AIR); box(193, 227, G - 3, G + 2, 33, 55, PLINTH)                     # the great gate: two eight-sided towers and an arch between
    for v in (20, 40): C.ring(193, 227, G + v, 33, 55, BAND)
    for i in range(196, 225): 
        if i % 4 < 2: box(i, i, G + 41, G + 44, 33, 33, BRICK); box(i, i, G + 41, G + 44, 55, 55, BRICK)
    for x in (192, 228):
        for z, h in ((36, 66), (52, 58)):
            disk(x, z, 8, G - 1, G + h, BRICK, '8'); disk(x, z, 6, G, G + h - 2, AIR, '8'); disk(x, z, 9, G - 3, G + 3, PLINTH, '8', 7); disk(x, z, 6, G - 1, G - 1, FLOOR, '8')
            for v in range(20, h, 16): disk(x, z, 9, G + v, G + v, BAND, '8', 7); disk(x, z, 6, G + v - 1, G + v - 1, OAK, '8'); lamp(x, G + v - 6, z, 3)
            for v in range(6, h - 10, 16):
                for n in ((0, -1), (0, 1), (1, 0), (-1, 0)): panes(Face(x + 8 * n[0], G + v, z + 8 * n[1], n), 1, 9)
            crown(x, z, 8, G + h + 1, '8'); spire(x, z, 8, G + h + 3, 30, VERD, '8', 1.4)
    for s, zz in ((-1, 34), (1, 54)):
        portal(Face(210, G, zz, (0, s)), 6, 18, 5, m=BAND); window(Face(210, G + 23, zz, (0, s)), 4, 13, 2, WARM, 1, BAND); [panes(Face(210 + u, G + 24, zz, (0, s)), 1, 9) for u in (-9, 9)]
    for u in range(-6, 7):
        for v in range(0, 19):
            if inside_arch(u, v, 6, 18): box(210 + u, 210 + u, G + v, G + v, 31, 57, AIR)
    box(203, 217, G - 1, G - 1, 30, 58, FLOOR); lamp(210, G + 12, 44, 6); [lamp(210 + a, G + 32, 44, 5) for a in (-8, 0, 8)]
    for z in range(8, 34, 8): standard_(202, z, G); standard_(218, z, G)
    for z in range(58, 118, 12): standard_(206, z, G); standard_(214, z, G)
    # terrace wall and the great double stair
    box(100, 320, G - 2, UP - 1, 146, 150, BRICK); box(100, 320, UP, UP, 145, 146, BAND); box(100, 320, G - 2, G + 3, 145, 145, PLINTH)
    for x in range(100, 321, 11): box(x - 1, x + 1, G - 2, UP - 4, 143, 146, BRICK); box(x - 1, x + 1, UP - 3, UP - 3, 143, 146, BAND); put(x, UP + 1, 146, PLINTH, POST); put(x, UP + 2, 146, LAMP, LANT) if x % 2 else pinnacle(x, UP + 1, 146, 7)
    for x in range(100, 320, 11):
        if abs(x + 5 - 210) > 15:
            for u in range(-3, 4):
                for v in range(17):
                    if inside_arch(u, v, 3, 16): box(x + 5 + u, x + 5 + u, G + v, G + v, 145, 147, AIR); put(x + 5 + u, G + v, 148, PLINTH if v < 2 else BRICK)
            lamp(x + 5, G + 10, 146, 2)
    for i in range(27):
        z = 117 + i + (4 if i > 12 else 0); box(199, 221, G - 1, G - 1 + i, z, 150, BAND); box(199, 221, G - 1 + i, G - 1 + i, z, z, BAND, SZ); box(199, 221, G + i, G + i + 9, z, z, AIR)
        for x in (197, 223): box(x - 1, x + 1, G - 1, G + i + 1, z, 150, BRICK); box(x - 1, x + 1, G + i + 2, G + i + 2, z, z, BAND)
    box(199, 221, G + 12, G + 12, 130, 133, FLOOR); box(199, 221, UP - 1, UP - 1, 146, 162, FLOOR); box(199, 221, UP, UP + 6, 145, 150, AIR)
    for x in (197, 223): box(x - 2, x + 2, G - 1, G + 7, 113, 117, BRICK); box(x - 3, x + 3, G + 8, G + 8, 112, 118, BAND); pinnacle(x, G + 9, 115, 16, 1)
def standard_(x, z, g): C.G = g; standard(x, z, 5)
def chapel():
    G = LO; x0, x1, z0, z1, h = 84, 110, 60, 124, 30; box(x0, x1, G - 1, G + h, z0, z1, BRICK); box(x0 + 2, x1 - 2, G, G + h, z0 + 2, z1 + 4, AIR); C.ring(x0 - 1, x1 + 1, G + h, z0 - 1, z1 + 1, BAND); C.ring(x0 - 1, x1 + 1, G + 1, z0 - 1, z1 + 1, PLINTH); box(x0 + 1, x1 - 1, G - 1, G - 1, z0 + 1, z1 + 1, FLOOR); gable(x0, x1, G + h + 1, z0, z1, 1.7)
    disk(97, z1, 13, G - 1, G + h, BRICK, '8'); disk(97, z1, 11, G, G + h, AIR, '8'); disk(97, z1, 12, G - 1, G - 1, FLOOR, '8'); box(x0 + 2, x1 - 2, G, G + h, z1 - 14, z1, AIR); disk(97, z1, 14, G + h, G + h, BAND, '8', 12); spire(97, z1, 13, G + h + 1, 22, ROOF, '8', 1)
    window(Face(97, G + 6, z1 + 13, (0, 1)), 3, 20, 2, GLASS, 1, BAND)
    for v in range(23): q = 13 - v / 1.7; box(np.ceil(97 - q), np.floor(97 + q), G + h + 1 + v, G + h + 1 + v, z0, z0, BRICK) if q >= 0 else None; [put(u, G + h + 2 + v, z0, BAND) for u in (97 - q, 97 + q)] if q >= 0 else None
    for c in range(z0 + 7, z1 - 4, 10):
        for ox, n in ((x0, -1), (x1, 1)):
            window(Face(ox, G + 7, c, (n, 0)), 2, 18, 2, GLASS, 1, BAND)
            for t in range(4): box(min(ox, ox + n * (4 - t)), max(ox, ox + n * (4 - t)), G - 2 + t * 7, G + 4 + t * 7, c + 4, c + 6, BRICK)
            pinnacle(ox + n * 2, G + h - 2, c + 5, 14, 1)
            for i in range(11): put(ox - n * (2 + i), G + h - 6 + int(i * 1.4), c + 5, LOG); put(ox - n * 2, G + 12 + i, c + 5, LOG)
        lamp(97, G + 20, c, 9)
        for x in (90, 104): box(x - 3, x + 3, G, G, c - 2, c - 2, DESK, SZ); box(x - 3, x + 3, G, G, c + 2, c + 2, DESK, SZ)
    box(88, 106, G, G, 120, 134, FLOOR); box(90, 104, G + 1, G + 1, 124, 134, FLOOR); box(93, 101, G + 2, G + 3, 129, 131, BAND); box(94, 100, G + 4, G + 4, 129, 131, DESK, SLAB); [put(a, G + 4, 130, LAMP, LANT) for a in (93, 101)]; box(96, 98, G + 5, G + 5, 130, 130, PAGE, SLAB)
    for a in (88, 106): [put(a, G + 1 + i, 126, IRON, POST) if False else put(a, G + 1 + i, 126, PLINTH, POST) for i in range(5)]; put(a, G + 6, 126, LAMP, LANT)
    portal(Face(97, G, z0, (0, -1)), 3, 12, 3, m=BAND); box(94, 100, G, G + 6, z0 - 2, z0 + 4, AIR); rose(Face(97, G, z0, (0, -1)), 5, 24); x, z = 80, 62
    box(x - 6, x + 6, G - 2, G + 62, z - 6, z + 6, BRICK); box(x - 7, x + 7, G - 3, G + 3, z - 7, z + 7, PLINTH); [C.ring(x - 7, x + 7, G + v, z - 7, z + 7, BAND) for v in (20, 40, 62)]                                # bell tower and its tall spire
    box(x - 4, x + 4, G + 41, G + 60, z - 4, z + 4, AIR); lamp(x, G + 50, z, 4)
    for n in ((0, -1), (0, 1), (1, 0), (-1, 0)): f = Face(x + 6 * n[0], G, z + 6 * n[1], n); [window(Face(*f.at(u, 44, 0), n), 1, 13, 2, AIR, 0, BAND) for u in (-2, 2)]; window(Face(*f.at(0, 24, 0), n), 1, 11, 2, WARM, 0, BAND)
    for a in (-1, 1): [pinnacle(x + 6 * a, G + 63, z + 6 * b, 14, 1) for b in (-1, 1)]
    spire(x, z, 6, G + 63, 44, VERD, '8', .6); box(77, 140, G - 1, G - 1, 50, 58, FLOOR); box(138, 142, G, G + 5, 53, 57, AIR); box(139, 158, G, G + 4, 54, 56, AIR)
def arena():
    G = LO; cx, cz = 348, 96; x, z = np.mgrid[0:X, 0:Z]; q = np.hypot(x - cx, z - cz); an = np.arctan2(z - cz, x - cx); n = 32; p = (an / (2 * np.pi / n) + .5) % 1 - .5; u = p * 2 * np.pi * 46 / n; M, H = T.M, T.H
    for v in range(-3, 31):
        y = G + v; lv = v % 10; s = M[:, y]; hs = H[:, y]; k = (q <= 47.3) & (q > 23); s[k] = AIR; hs[k] = 0; wall = (q > 44) & (q <= 47.3); opened = np.zeros_like(wall)
        if v >= 0: opened = inside_arch(np.round(u), lv, 2, 7.6) & (lv < 9) & (v < 20 if True else True)
        w = wall & ~opened; s[w] = PLINTH if v < 2 else BRICK; s[(q > 46.4) & (q <= 48.3) & (np.abs(u) > 3.6)] = BRICK if lv != 9 else BAND
        if lv == 9: s[(q > 43) & (q <= 48.3)] = BAND
        seat = (q > 25) & (q <= 44) & ((q - 25) * .92 >= v - 1); s[seat & (v >= -1)] = PLINTH if v < 1 else FLOOR if v % 2 else BAND
        if v < 0: s[q <= 47.3] = ROCK
        if 0 <= v < 20: tun = (np.abs(z - cz) < 3) & (q > 23) & (v < 6); s[tun] = AIR
        if v > 27: s[(q > 44) & (q <= 47.3) & (np.abs(u) > 2.6)] = BRICK
        if 21 <= v <= 27: s[wall & ~(inside_arch(np.round(u), v - 21, 2, 6))] = BRICK
        if v == 20: s[(q > 37) & (q <= 44)] = FLOOR
    y = G - 1; s = M[:, y]; s[q <= 25] = FLOOR
    for a, b, m in ((24, 23, PLINTH), (18, 17, SEAM), (16.6, 16, COPPER), (6, 5, SEAM)): s[(q <= a) & (q > b)] = m
    for t in np.linspace(0, 2 * np.pi, 700): r = 16.5; pts = [(np.cos(t * 1) * r, np.sin(t) * r)]
    for i in range(7):                                                                            # a seven-pointed star in the floor
        a, b = (2 * np.pi * i / 7, 2 * np.pi * (i + 3) / 7)
        for t in np.linspace(0, 1, 60): put(cx + 16.5 * (np.cos(a) * (1 - t) + np.cos(b) * t), y, cz + 16.5 * (np.sin(a) * (1 - t) + np.sin(b) * t), SEAM)
    for i in range(n):
        th = 2 * np.pi * (i + .5) / n; [put(cx + np.cos(th) * 47.8, G + 31 + j, cz + np.sin(th) * 47.8, BAND if j < 2 else PALE, 0 if j < 3 else POST) for j in range(5)]
        if i % 2 == 0: put(cx + np.cos(th) * 25.6, G + 3, cz + np.sin(th) * 25.6, PLINTH, POST); put(cx + np.cos(th) * 25.6, G + 4, cz + np.sin(th) * 25.6, LAMP, LANT)
        for v in (5, 15): lamp(cx + np.cos(th + .098) * 43.6, G + v + 1, cz + np.sin(th + .098) * 43.6, 0)
    box(262, 304, G - 1, G - 1, 93, 99, FLOOR); box(260, 283, G, G + 4, 95, 97, AIR); box(396, 398, G, G + 5, 94, 98, AIR)
def dome_tree():
    G = UP; cx, cz, R = 368, 236, 32; disk(cx, cz, R + 2, G - 3, G - 1, PLINTH, 'o'); disk(cx, cz, R - 2, G - 1, G - 1, LAWN); M = T.M; x0, x1, z0, z1, dx, dz = region(cx, cz, R + 2); q = np.hypot(dx, dz); an = np.arctan2(dz, dx); p = np.abs((an / (2 * np.pi / 20)) % 1 - .5) * 2 * np.pi * R / 20 
    for v in range(0, 14 + R):
        rr = R if v < 14 else R * np.sqrt(max(0, 1 - ((v - 14) / R) ** 2)); r2 = R if v < 13 else R * np.sqrt(max(0, 1 - ((v - 13) / R) ** 2)); s = M[x0:x1, G + v, z0:z1]; h = T.H[x0:x1, G + v, z0:z1]; shell = (q <= rr + .4) & (q > min(rr - 1, r2 - .6)); rib = (p * rr / R > (np.pi * R / 20 - .75) * rr / R) | (v % 9 == 8) | (v < 3)
        s[(q <= rr - 1)] = AIR; s[shell] = GLASS; s[shell & rib] = PLINTH if v < 3 else VERD; h[q <= rr + .5] = 0
    y = G + 13 + R; disk(cx, cz, 5, y - 1, y + 7, VERD, '8', 4); disk(cx, cz, 4, y - 2, y + 6, AIR, '8'); spire(cx, cz, 5.4, y + 8, 14, VERD, '8', 1)
    for n in ((-1, 0), (0, -1)): f = Face(cx + n[0] * R, G, cz + n[1] * R, n); [box(*sorted((cx + n[0] * (R - 3) + (n[0] == 0) * a, cx + n[0] * (R + 2) + (n[0] == 0) * a)), G, G + 5, *sorted((cz + n[1] * (R - 3) + (n[1] == 0) * a, cz + n[1] * (R + 2) + (n[1] == 0) * a)), AIR) for a in range(-2, 3)]
    [standard_(cx + round(np.cos(t) * 20), cz + round(np.sin(t) * 20), G) for t in np.arange(.4, 6.3, .785)]; r = np.random.default_rng(12)                                                                 # the tree: older than the school, and still growing
    for i in range(26): a = i / 26; disk(cx + np.sin(a * 3) * 3, cz + np.cos(a * 2.4) * 2 - 2, 4.6 * (1 - a) ** .7 + 2, G - 1 + i, G - 1 + i, LOG)
    for k in range(9):
        th = 2 * np.pi * k / 9; p_ = np.array([cx, G + 1.5, cz]); d = np.array([np.cos(th), -.02, np.sin(th)])
        for i in range(17): d += r.normal(0, .10, 3) * (1, .2, 1); p_ = p_ + d; disk(p_[0], p_[2], 1.4 if i < 8 else .7, max(G - 1, p_[1] - 1 - i * .12), p_[1] + .8 - i * .12, LOG)
        p_ = np.array([cx + .5, G + 14 + k % 3 * 5., cz - 1.]); d = np.array([np.cos(th + .3), .55, np.sin(th + .3)])
        for i in range(17): d += r.normal(0, .12, 3); p_ = p_ + d; disk(p_[0], p_[2], 1 if i < 9 else .5, p_[1], p_[1] + 1, LOG)
        for _ in range(4):
            c = p_ + r.normal(0, 3.4, 3) * (1, .6, 1); hh = 3.4
            for v in range(-3, 4): 
                a0, a1, b0, b1, ex, ez = region(c[0], c[2], 5); yy = int(c[1] + v); ok = (np.hypot(ex, ez) < 5 * np.sqrt(max(0, 1 - (v / 3.8) ** 2)) - r.random(ex.shape) * 1.6) & (np.hypot(np.arange(a0, a1)[:, None] - cx, np.arange(b0, b1)[None] - cz) < (R - 3 if yy < G + 14 else max(0, R * np.sqrt(max(0, 1 - ((yy - G - 14) / R) ** 2)) - 3))); s = M[a0:a1, yy, b0:b1]; s[ok & (s == AIR)] = LEAF
            put(c[0], c[1] - 4, c[2], LAMP, LANT, (AIR,))
    for i in range(34): th = i * .42; rr = 9 + (i % 2); put(cx + np.cos(th) * rr, G + i // 1.4, cz + np.sin(th) * rr, OAK); [put(cx + np.cos(th) * (rr + a), G + i // 1.4, cz + np.sin(th) * (rr + a), OAK, 0, (AIR, LEAF)) for a in (-1, 1)]
    box(322, 338, G - 1, G - 1, 233, 239, FLOOR); box(cx - 3, cx + 3, G - 1, G - 1, 190, 204, FLOOR); box(296, 336, G - 1, G - 1, 258, 262, FLOOR)
def houses():
    C.G = UP; w = lambda *a, **k: wing(*a, **k)
    w(34, 52, 164, 196, 33, 'z', 8, 7, 1.7, True, stacks=2); w(34, 50, 206, 240, 26, 'z', 8, 7, 1.7, True, stacks=2); w(36, 56, 250, 282, 41, 'z', 8, 7, 1.7, True, stacks=2); w(34, 50, 292, 324, 28, 'z', 8, 7, 1.7, True, stacks=2)
    w(78, 94, 176, 212, 25, 'z', 8, 7, 1.7, True, stacks=2); w(76, 94, 226, 254, 33, 'z', 8, 7, 1.7, True, stacks=1); w(76, 92, 268, 292, 25, 'z', 8, 7, 1.7, True, stacks=1)
    box(60, 70, UP - 1, UP - 1, 154, 336, FLOOR); [standard_(x, z, UP) for z in range(162, 334, 14) for x in (59, 71)]; box(70, 112, UP - 1, UP - 1, 216, 222, FLOOR); box(70, 160, UP - 1, UP - 1, 152, 158, FLOOR)
    for z in (180, 223, 266, 308): box(49, 58, UP, UP + 3, z - 1, z + 1, AIR); box(52, 60, UP - 1, UP - 1, z - 2, z + 2, FLOOR)
    for z in (194, 240, 280): box(72, 80, UP, UP + 3, z - 1, z + 1, AIR); box(70, 78, UP - 1, UP - 1, z - 2, z + 2, FLOOR)
    for x, z, h in ((34, 201, 58), (57, 286, 70), (96, 260, 52)):                                    # stair towers among the houses
        disk(x, z, 6, UP - 14, UP + h, BRICK, '8'); disk(x, z, 4, UP, UP + h - 1, AIR, '8'); disk(x, z, 4, UP - 1, UP - 1, FLOOR, '8'); [disk(x, z, 7, UP + v, UP + v, BAND, '8', 5) for v in range(3, h, 14)]; [panes(Face(x + 6 * n[0], UP + v, z + 6 * n[1], n), 1, 7) for v in range(8, h - 9, 14) for n in ((0, 1), (0, -1), (1, 0), (-1, 0))]; [lamp(x, UP + v, z, 2) for v in range(10, h - 3, 14)]; crown(x, z, 6, UP + h + 1, '8'); spire(x, z, 6, UP + h + 3, 24, VERD, '8', 1.2)
def archive():                                                                                    # the last tower: all the books nobody may read
    G = UP; x, z = 210, 404; storeys = ((19, 0, 52), (16, 52, 98), (12, 98, 134)); disk(x, z, 23, G - 40, G + 3, PLINTH, 's')
    for k, (r, a, b) in enumerate(storeys):
        box(x - r, x + r, G + a, G + b, z - r, z + r, BRICK); box(x - r + 3, x + r - 3, G + a, G + b - 1, z - r + 3, z + r - 3, AIR); C.ring(x - r - 1, x + r + 1, G + b, z - r - 1, z + r + 1, BAND); C.ring(x - r - 1, x + r + 1, G + b + 1, z - r - 1, z + r + 1, BAND); C.ring(x - r - 1, x + r + 1, G + (a + b) // 2, z - r - 1, z + r + 1, BAND)
        box(x - r + 3, x + r - 3, G + a - 1, G + a - 1, z - r + 3, z + r - 3, FLOOR if k == 0 else OAK); disk(x, z, 5, G + a - 1, G + a - 1, AIR, '8') if k else None
        for n in ((0, -1), (0, 1), (1, 0), (-1, 0)):
            f = Face(x + r * n[0], G, z + r * n[1], n)
            for u in ((-9, 0, 9), (-7, 0, 7), (-4, 4))[k]: window(Face(*f.at(u, a + 8, 0), n), 2, (34, 30, 22)[k], 3, WARM, 1, BAND) if not (k == 0 and n == (0, -1) and u == 0) else window(Face(*f.at(u, a + 20, 0), n), 2, 22, 3, WARM, 1, BAND)
            for u in ((-9, 0, 9), (-7, 0, 7), (-4, 4))[k]: [f.put(u, q, -2, LAMP, LANT) for q in range(a + 11, a + 34 - 5 * k, 5) if not (k == 0 and n == (0, -1) and u == 0 and q < 120 and q < a + 21)]
            for u in ((-14, -5, 5, 14), (-11, 11), (0,))[k]:                                          # ribs up the face, stepping back
                for v in range(a - (6 if k == 0 else 0), b + 3): e = 3 if v < a + (b - a) * .45 else 2 if v < a + (b - a) * .8 else 1; [f.put(u + s, v, d, BRICK if v % 17 else BAND) for d in range(1, e + 1) for s in ((0, 1) if u < 0 else (-1, 0))]
        for sx in (-1, 1):
            for sz in (-1, 1): disk(x + sx * r, z + sz * r, 4 - k, G + a - (10 if k == 0 else 0), G + b + 6, BRICK, '8'); [disk(x + sx * r, z + sz * r, 5 - k, G + v, G + v, BAND, '8') for v in (a + 3, (a + b) // 2, b, b + 7)]; spire(x + sx * r, z + sz * r, 4.2 - k, G + b + 8, 20 - 3 * k, VERD, '8', .8)
        for v in range(a, b - 8, 9):
            if v > a: 
                for t in (0, 1, 2): C.ring(x - r + 3 + t, x + r - 3 - t, G + v, z - r + 3 + t, z + r - 3 - t, OAK)
                C.ring(x - r + 6, x + r - 6, G + v + 1, z - r + 6, z + r - 6, DESK, POST)
            for w in range(1 if v > a else 0, 7): 
                for s in (-1, 1):
                    for e in range(-r + 3, r - 2): 
                        if abs(abs(e) - (0 if k < 2 else 4)) > 3 and abs(abs(e) - (9, 7, 4)[k]) > 2: put(x + e, G + v + w, z + s * (r - 3), SHELF); put(x + s * (r - 3), G + v + w, z + e, SHELF)
            [lamp(x + a_ * (r - 5), G + v + 6, z + b_ * (r - 5), 2) for a_ in (-1, 1) for b_ in (-1, 1)]
    t = G + 135; disk(x, z, 11, t, t + 12, BRICK, '8'); disk(x, z, 9, t, t + 12, AIR, '8'); disk(x, z, 12, t + 12, t + 13, BAND, '8'); disk(x, z, 9, t - 1, t - 1, OAK, '8')
    for n in ((0, -1), (0, 1), (1, 0), (-1, 0)): [window(Face(x + 11 * n[0] + (u if n[0] == 0 else 0), t + 1, z + 11 * n[1] + (u if n[1] == 0 else 0), n), 1, 9, 2, AIR, 0, BAND) for u in (-3, 3)]
    disk(x, z, 2, t + 3, t + 7, GLOW, '8'); disk(x, z, 1, t, t + 2, PLINTH); spire(x, z, 11.6, t + 14, 48, VERD, '8', 1.4, 8)
    for v in range(4, 128, 1): put(x, G + v, z, CHAIN, LINK) if v > 60 else None
    for i in range(19):                                                                          # books adrift up the shaft
        th = i * 1.25; rr = 8 if i < 8 else 6 if i < 14 else 4; a_, y, b_ = round(x + np.cos(th) * rr), G + 3 + i * 6, round(z + np.sin(th) * rr)
        for a in range(-2, 3):
            for b in range(-1, 2): p = (a_ + a, b_ + b) if i % 2 else (a_ + b, b_ + a); put(p[0], y, p[1], (SEAM, CLOTH, OAK)[i % 3], 0, (AIR,)); put(p[0], y + 1, p[1], PAGE if a else BAND, SLAB, (AIR,))
    portal(Face(x, G, z - 19, (0, -1)), 3, 13, 4, m=BAND); box(x - 3, x + 3, G, G + 8, z - 23, z - 14, AIR); box(x - 4, x + 4, G - 1, G - 1, 352, z - 14, FLOOR)
    for zz in range(354, 382):                                                                    # the long bridge over the gap
        p = (zz - 354) % 14; box(x - 6, x + 6, G - 4, G - 1, zz, zz, BRICK); box(x - 5, x + 5, G - 1, G - 1, zz, zz, FLOOR); [box(e, e, G, G, zz, zz, BAND) for e in (x - 6, x + 6)]
        for v in range(24): 
            if v < 1 + abs(p - 7) ** 2.4 * .16: box(x - 5, x + 5, G - 5 - v, G - 5 - v, zz, zz, BRICK)
        if p == 0: box(x - 6, x + 6, G - 50, G - 4, zz - 1, zz + 1, BRICK); [(put(e, G + 1, zz, PLINTH), put(e, G + 2, zz, PLINTH, POST), put(e, G + 3, zz, LAMP, LANT)) for e in (x - 6, x + 6)]
    box(150, 156, G - 1, G - 1, 340, 352, FLOOR); box(150, 214, G - 1, G - 1, 348, 354, FLOOR); box(144, 156, G - 1, G - 1, 300, 352, FLOOR)
def conifer(x, z, h, y0):
    for i in range(h): put(x, y0 + i, z, LOG)
    for i in range(3, h + 3): disk(x, z, max(0, (h + 3 - i) * .30 * (1 if i % 3 else .55)), y0 + i, y0 + i, LEAF, 'o', None) if i > 2 else None
    for i in range(h - 1): put(x, y0 + i, z, LOG)
def woods():
    r = np.random.default_rng(77); M = T.M; n = 0; built = np.isin(M, (BRICK, BAND, FLOOR, PLINTH, VERD, ROOF, GLASS, OAK)).any(1)
    for _ in range(4000):
        x, z = r.integers(8, X - 8), r.integers(8, Z - 8)
        if built[x - 5:x + 6, z - 5:z + 6].any(): continue
        c = np.nonzero(M[x, :, z] == SOD)[0]
        if not len(c) or (M[x - 3:x + 4, c[-1] + 2, z - 3:z + 4] != AIR).any(): continue
        n += 1; conifer(x, z, int(r.integers(12, 24)), c[-1] + 1) if r.random() < .72 else (setattr(C, 'G', int(c[-1]) + 1), tree(x, z, int(r.integers(6, 10)), int(r.integers(1e6))))
        if n > 210: break
def build():
    cm, ch = core(); C.use(np.zeros((X, Y, Z), np.uint8), np.zeros((X, Y, Z), np.uint8), UP); island()
    s = np.s_[CORE[0]:CORE[0] + 222, CORE[1]:CORE[1] + 236, CORE[2]:CORE[2] + 236]; k = cm != AIR; k[:, :20] = False; T.M[s][k] = cm[k]; T.H[s][k] = ch[k]
    C.G = LO; lower(); C.G = LO; q = T.M.copy(); chapel(); C.G = UP; archive(); T.M[(T.M == BRICK) & (q != BRICK)] = WALL; arena(); dome_tree(); houses(); woods(); C.G = T.G = LO; T.smooth(); C.ivy(); T.M[:, 0] = AIR; T.H[T.M == AIR] = 0; return T.M, T.H
if __name__ == '__main__':
    m, h = build(); C.G = UP; names, g = C.resolve(m, h); np.savez_compressed(sys.argv[1], names=np.array(names), grid=g); print(g.shape, len(names), 'blocks', int((g > 0).sum()))
