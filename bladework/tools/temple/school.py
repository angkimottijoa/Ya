"""A school of magic in brick and dark oak, on its crag at nightfall: a quadrangle, a great library, a clock tower, an observatory and a glass house.
usage: school.py <out.npz>        Uses the building kit of temple.py; nothing is mirrored."""
import sys, numpy as np, temple as T
from temple import *
X, Y, Z, G = T.X, T.Y, T.Z, T.G = 222, 236, 236, 62; T.CX = 110; M = T.M = np.zeros((X, Y, Z), np.uint8); H = T.H = np.zeros((X, Y, Z), np.uint8)
BRICK, OAK, LOG, SHELF, VERD, IVY, PAGE, LAWN, BAND, WARM, DESK = range(30, 41)
def lamp(x, y, z, drop=1):                                                                        # a lantern on its chain
    for i in range(1, drop + 1): put(x, y + i, z, CHAIN, LINK, (AIR,))
    put(x, y, z, LAMP, LANT)
def standard(x, z, h=5):
    put(x, G, z, PLINTH); 
    for i in range(1, h): put(x, G + i, z, IRON if False else PLINTH, POST)
    put(x, G + h, z, LAMP, LANT); put(x, G + h + 1, z, ROOF, SLAB)
def panes(f, w, h, lit=True):                                                                     # a tall window with stone bars, three to a side
    for u in range(-w - 1, w + 2):
        for v in range(-1, h + 2):
            i = abs(u) <= w and 0 <= v < h and not (abs(u) == w and v == h - 1 and w > 1)
            if i: f.put(u, v, 0, AIR); bar = (u % 2 == 0 if w > 1 and w % 2 == 0 else False) or v == h * 2 // 3; f.put(u, v, -1, BAND if bar else WARM, 0 if bar else pan(f)); f.put(u, v, -2, AIR)
            else: f.put(u, v, 0, BAND)
    for u in range(-w - 1, w + 2): f.put(u, -1, 1, BAND, SLABT); f.put(u, h + 1, 1, BAND, SLAB)
def dormer(f, y):                                                                                # a small gabled window in a roof
    for d in range(-6, 1):
        for u in range(-2, 3):
            for v in range(0, 5): f.put(u, y + v, d, BRICK if abs(u) == 2 or d == 0 else OAK)
        for v in range(4): 
            for u in (-3 + v, 3 - v): f.put(u, y + 5 + v - 1, d, ROOF)
            for u in range(-2 + v, 3 - v): f.put(u, y + 4 + v, d, BRICK)
    for u in (-1, 0, 1):
        for v in (1, 2, 3): f.put(u, y + v, 0, WARM, pan(f)); f.put(u, y + v, -1, AIR)
    f.put(0, y + 3, -2, AIR); f.put(0, y + 2, -2, LAMP, LANT)
def chimney(x, z, y0, y1):
    box(x - 1, x + 1, y0, y1, z - 2, z + 2, BRICK); box(x - 2, x + 2, y1 - 3, y1 - 3, z - 3, z + 3, BAND); box(x - 2, x + 2, y1 + 1, y1 + 1, z - 3, z + 3, BAND)
    for a in (-1, 1): put(x, y1 + 2, z + a, PLINTH, POST); put(x, y1 + 3, z + a, PLINTH, POST)
def wing(x0, x1, z0, z1, h, along, floor=8, step=7, steep=1.35, dorm=True, skip=(), ends=(1, 1), stacks=2, w=1):
    """a long house: brick over stone, floors of oak, lit windows between buttresses, a steep slate roof"""
    box(x0, x1, G - 1, G + h, z0, z1, BRICK); box(x0 + 2, x1 - 2, G, G + h - 1, z0 + 2, z1 - 2, AIR); box(x0 - 1, x1 + 1, G - 3, G + 1, z0 - 1, z1 + 1, PLINTH); box(x0 + 2, x1 - 2, G, G + 1, z0 + 2, z1 - 2, AIR); box(x0 + 1, x1 - 1, G - 1, G - 1, z0 + 1, z1 - 1, FLOOR)
    fl = list(range(0, h - 4, floor)); a0, a1 = (z0, z1) if along == 'z' else (x0, x1)
    for v in fl[1:]: box(x0 + 2, x1 - 2, G + v - 1, G + v - 1, z0 + 2, z1 - 2, OAK); [box(x0 - (s == 0), x1 + (s == 0), G + v - 1, G + v - 1, z0 - (s == 1), z1 + (s == 1), BAND) if False else None for s in (0, 1)]
    for v in fl[1:]: ring(x0 - 1, x1 + 1, G + v - 1, z0 - 1, z1 + 1, BAND)
    ring(x0 - 1, x1 + 1, G + h, z0 - 1, z1 + 1, BAND)
    for x in (x0, x1):
        for z in (z0, z1):
            for y in range(G + 2, G + h): 
                if (y // 2) % 2: put(x, y, z, BAND)
    sides = [((x0, None), (-1, 0)), ((x1, None), (1, 0))] if along == 'z' else [((None, z0), (0, -1)), ((None, z1), (0, 1))]
    c0 = a0 + (a1 - a0) % step // 2 + step // 2
    for s, ((ox, oz), n) in enumerate(sides):
        if s in skip: continue
        for k, c in enumerate(range(c0, a1 - 2, step)):
            f = Face(ox if ox is not None else c, G, oz if oz is not None else c, n)
            for v in fl: panes(Face(*f.at(0, v + 2, 0), n), w, floor - 4)
            for d in range(1, 3): 
                for v in range(0, h - 2 if d == 1 else h - floor): f.put(step // 2 + (step % 2), v, d, BRICK if v % floor not in (1, 2) or v < 3 else BAND)
            f.put(step // 2 + (step % 2), h - 2, 1, BAND, SLAB); f.put(step // 2 + (step % 2), h - floor, 2, BAND, SLAB)
    mid = ((x0 + x1) // 2, (z0 + z1) // 2)
    for v in fl:
        for c in range(c0, a1 - 2, step):
            for e in ((-1, 1) if (x1 - x0 if along == 'z' else z1 - z0) > 12 else (0,)): q = ((x1 - x0 if along == 'z' else z1 - z0) // 2 - 4) * e; lamp(*((mid[0] + q, G + v + floor - 4, c) if along == 'z' else (c, G + v + floor - 4, mid[1] + q)), 1)
    top = gable(x0, x1, G + h + 1, z0, z1, steep, along); r0, r1 = (x0, x1) if along == 'z' else (z0, z1); hw = (r1 - r0) / 2; c = (r0 + r1) / 2
    for e, zz in enumerate((a0, a1)):                                                              # gable walls standing a little above the roof, stepped
        if not ends[e]: continue
        for v in range(int(hw * steep) + 3):
            q = hw + 1 - v / steep
            for t in (0, 1): (box if q >= 0 else lambda *a: None)(*((np.ceil(c - q), np.floor(c + q), G + h + 1 + v, G + h + 1 + v, zz + t * (1 if e else -1), zz + t * (1 if e else -1)) if along == 'z' else (zz + t * (1 if e else -1), zz + t * (1 if e else -1), G + h + 1 + v, G + h + 1 + v, np.ceil(c - q), np.floor(c + q))), BRICK)
            if q >= 0:
                for u in (c - q, c + q): put(*((u, G + h + 2 + v, zz) if along == 'z' else (zz, G + h + 2 + v, u)), BAND)
        f = Face(*((c, G + h + 5, zz + (1 if e else -1)) if along == 'z' else (zz + (1 if e else -1), G + h + 5, c)), ((0, 1 if e else -1) if along == 'z' else (1 if e else -1, 0))); panes(f, 1, 6); [f.put(0, 4, -k, AIR) for k in (3, 4)]; f.put(0, 4, -3, LAMP, LANT)
    if dorm:
        for (ox, oz), n in sides:
            for c in range(c0 + step, a1 - 5, step * 2): dormer(Face(ox - n[0] * 1 if ox is not None else c, G + h, oz - n[1] * 1 if oz is not None else c, n), 1)
    for i in range(stacks): q = a0 + (a1 - a0) * (i + 1) // (stacks + 1); chimney(*((c + 4, q) if along == 'z' else (q, c + 4)), G + h, top + 7)
    return top
def ring(x0, x1, y, z0, z1, m, h=0):
    box(x0, x1, y, y, z0, z0, m, h); box(x0, x1, y, y, z1, z1, m, h); box(x0, x0, y, y, z0, z1, m, h); box(x1, x1, y, y, z0, z1, m, h)
def dome(cx, cz, r, y, h, m=VERD, ribs=8):
    x0, x1, z0, z1, dx, dz = region(cx, cz, r + 1); q = np.hypot(dx, dz); an = np.arctan2(dz, dx)
    for i in range(h + 1):
        rr = r * np.sqrt(max(0, 1 - (i / h) ** 2.1)); k = (q <= rr + .3) & (q > r * np.sqrt(max(0, 1 - ((i + 1.8) / h) ** 2.1 if (i + 1.8) < h else 0)) - 1.3); M[x0:x1, y + i, z0:z1][k] = m; H[x0:x1, y + i, z0:z1][k] = 0
        for a in range(ribs): th = 2 * np.pi * a / ribs; put(cx + np.cos(th) * (rr + .6), y + i, cz + np.sin(th) * (rr + .6), SEAM)
# ---------------------------------------------------------------------------------------------- the ground
def crag():
    x, z = np.mgrid[0:X, 0:Z]; n1, n2, n3 = noise((X, Z), (27, 27), 41), noise((X, Z), (10, 10), 42), noise((X, Z), (4, 4), 43); q = (np.abs((x - 112) / 104.) ** 3 + np.abs((z - 126) / 108.) ** 3) ** (1 / 3); q = np.minimum(q, np.hypot((x - 110) / 30., (z - 26) / 26.)) + (n1 - .5) * .26 + (n2 - .5) * .10 + (n3 - .5) * .03
    top = G - 1 - np.clip((q - .80) / .2, 0, 1) ** 1.4 * 20 * (.4 + n1); rid = 1 - np.abs(noise((X, Z), (14, 14), 45) * 2 - 1); low = np.clip(G - 14 - 40 * np.clip(1 - q, 0, 1) ** .5 - np.clip(rid - .5, 0, 1) * 34 * np.clip((1 - q) * 4, 0, 1) - (n3 - .5) * 6, 1, G)
    for y in range(1, G): k = (y <= top) & (y >= low) & (q < 1); M[:, y][k] = ROCK; M[:, y][k & (y > top - 1)] = SOD
    M[(M == ROCK) & (noise((X, Y, Z), (9, 5, 9), 47) > .80)] = AIR; box(52, 168, G - 14, G - 2, 56, 196, ROCK); box(168, 200, G - 8, G - 2, 86, 136, ROCK)
def tree(x, z, h, seed):                                                                          # an old bare tree
    r = np.random.default_rng(seed); y0 = G
    while y0 > 20 and M[x, y0 - 1, z] == AIR: y0 -= 1
    def limb(p, d, n, w):
        for i in range(int(n)):
            p = p + d; d = d + np.array([r.normal(0, .16), .05, r.normal(0, .16)]); d /= np.linalg.norm(d); a, b, c = np.round(p).astype(int)
            if w > 1: box(a, a + 1, b, b, c, c + 1, LOG)
            else: put(a, b, c, LOG, 0, (AIR,)); put(a, b - 1, c, LOG, 0, (AIR,)) if w > .5 else None
        if n > 3:
            for _ in range(r.integers(2, 4)): e = d + np.array([r.normal(0, .75), r.uniform(.0, .5), r.normal(0, .75)]); limb(p, e / np.linalg.norm(e), n * .68, w * .6)
    limb(np.array([x, y0 - 2, z], float), np.array([0, 1., 0]), h, 1.6)
    for a, b in ((-1, 0), (2, 0), (0, -1), (1, 2)): put(x + a, y0, z + b, LOG); put(x + a, y0 - 1, z + b, LOG)
# ---------------------------------------------------------------------------------------------- the school
def approach():
    box(105, 115, G - 1, G - 1, 8, 62, FLOOR); box(104, 104, G - 1, G - 1, 8, 62, PLINTH); box(116, 116, G - 1, G - 1, 8, 62, PLINTH)
    for s in (-1, 1):
        x = 110 + 8 * s; box(x - 2, x + 2, G - 3, G + 9, 12, 16, BRICK); box(x - 3, x + 3, G - 3, G + 1, 11, 17, PLINTH); box(x - 3, x + 3, G + 10, G + 10, 11, 17, BAND); spire(x, 14, 2.4, G + 11, 9, ROOF, 's', .6); lamp(x - 3 * s, G + 6, 14, 0); put(x - 3 * s, G + 7, 14, BAND, SLAB)
        for z in range(18, 58): put(110 + 10 * s, G, z, PLINTH); put(110 + 10 * s, G + 1, z, IRON, PANZ); put(110 + 10 * s, G + 2, z, IRON, PANZ) if z % 2 else None
        for z in range(22, 58, 9): box(110 + 10 * s, 110 + 10 * s, G, G + 3, z, z, BAND); standard(110 + 7 * s, z + 4)
    for i in range(-6, 7): y = G + 9 + int(3.2 * np.sqrt(max(0, 1 - (i / 7) ** 2))); put(110 + i, y, 14, IRON, PANX); put(110 + i, y + 1, 14, IRON, PANX)
    for k, (x, z, h) in enumerate(((90, 26, 9), (131, 34, 10), (88, 46, 8), (134, 52, 7), (76, 34, 8), (40, 70, 10), (36, 118, 9), (44, 196, 9), (186, 160, 10), (178, 66, 9), (120, 206, 8), (150, 208, 9))): tree(x, z, h, 60 + k)
def front():
    wing(60, 160, 62, 78, 23, 'x', 8, 7, 1.4, True, stacks=4)
    x, z = 110, 70; box(x - 9, x + 9, G - 1, G + 50, z - 11, z + 9, BRICK); box(x - 7, x + 7, G + 18, G + 48, z - 9, z + 7, AIR); box(x - 10, x + 10, G - 3, G + 2, z - 12, z + 10, PLINTH)
    for v in (18, 34, 50): ring(x - 10, x + 10, G + v, z - 12, z + 10, BAND)
    for sx in (-1, 1):                                                                             # eight-sided turrets on the corners
        for sz in (-11, 9): disk(x + 9 * sx, z + sz, 3, G - 1, G + 56, BRICK, '8'); [disk(x + 9 * sx, z + sz, 4, G + v, G + v, BAND, '8') for v in (3, 18, 34, 50, 57)]; spire(x + 9 * sx, z + sz, 3.2, G + 58, 15, VERD, '8', .6)
    for i in range(-8, 9): (box(x + i, x + i, G + 51, G + 53, z - 12, z - 12, BRICK), box(x + i, x + i, G + 51, G + 53, z + 10, z + 10, BRICK), box(x - 10, x - 10, G + 51, G + 53, z + i, z + i, BRICK), box(x + 10, x + 10, G + 51, G + 53, z + i, z + i, BRICK)) if i % 4 < 2 else None
    box(x - 8, x + 8, G + 49, G + 49, z - 10, z + 8, OAK); disk(x, z - 1, 4, G + 50, G + 58, BRICK, '8'); spire(x, z - 1, 4.6, G + 59, 20, ROOF, '8', 1)
    for s, zz in ((-1, z - 11), (1, z + 9)):
        f = Face(x, G, zz, (0, s)); portal(f, 4, 12, 4, m=BAND); window(Face(x, G + 22, zz, (0, s)), 3, 11, 2, WARM, 1, BAND); 
        for u in (-5, 0, 5): panes(Face(x + u, G + 38, zz, (0, s)), 1, 8)
    box(x - 4, x + 4, G, G + 7, z - 13, z + 11, AIR)
    for u in range(-4, 5):
        for v in range(8, 13):
            if inside_arch(u, v, 4, 12): box(x + u, x + u, G + v, G + v, z - 10, z + 8, AIR)
    box(x - 4, x + 4, G - 1, G - 1, z - 13, z + 11, FLOOR); lamp(x, G + 8, z - 1, 3)
    for a in (-4, 4): lamp(x + a, G + 30, z, 3); lamp(x + a, G + 44, z, 3)
def quad():
    box(78, 142, G - 1, G - 1, 79, 141, FLOOR); disk(110, 110, 27, G - 1, G - 1, LAWN, 's')
    for i in range(-27, 28):
        for w in (-1, 0, 1): put(110 + i, G - 1, 110 + w, FLOOR); put(110 + w, G - 1, 110 + i, FLOOR); put(110 + i, G - 1, 110 + i + w, FLOOR); put(110 + i, G - 1, 110 - i + w, FLOOR)
    disk(110, 110, 8, G - 1, G - 1, FLOOR); disk(110, 110, 6, G, G, BAND, '8', 5); disk(110, 110, 5, G - 1, G - 1, PLINTH, '8'); disk(110, 110, 1, G, G + 2, PLINTH, '8')          # a well of stone with a globe of rings over it
    c = np.array([110, G + 11, 110.]); 
    for ax in ((1, 0, 0), (0, .5, .87), (.5, .3, -.8)):
        a = np.array(ax, float); a /= np.linalg.norm(a); u = np.cross(a, (0, 1, .1)); u /= np.linalg.norm(u); v = np.cross(a, u)
        for t in np.linspace(0, 2 * np.pi, 90): put(*(c + (u * np.cos(t) + v * np.sin(t)) * 6.2), SEAM)
    disk(110, 110, 0, G + 3, G + 4, PLINTH); [put(110 + a, G + 11 + b, 110 + e, GLOW) for a, b, e in ((0, 0, 0), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
    for z0, z1, x0, x1, n in ((84, 137, 79, 79, 'x'), (84, 137, 141, 141, 'X'), (80, 80, 84, 137, 'z')): pass
    def bay(p, out, inn, side):                                                                     # one step of the covered walk; p along, side: which wall
        for k, (dx, dz) in enumerate(side):
            q = (p - 79) % 6; 
            for v in range(0, 10):
                if q == 0 or not inside_arch(q - 3, v, 2, 7.5): put(dx if dx is not None else p, G + v, dz if dz is not None else p, BAND if q == 0 or v > 7 else BRICK)
            if q == 0:
                n = {0: (1, 0), 1: (-1, 0), 2: (0, 1), 3: (0, -1)}[k]; X0, Z0 = dx if dx is not None else p, dz if dz is not None else p; box(X0 + min(n[0], 0), X0 + max(n[0], 0), G, G + 6, Z0 + min(n[1], 0), Z0 + max(n[1], 0), BAND); pinnacle(X0, G + 10, Z0, 5)
            for i in range(6):
                n = {0: (-1, 0), 1: (1, 0), 2: (0, -1), 3: (0, 1)}[k]; a = (dx + n[0] * i if dx is not None else p, dz + n[1] * i if dz is not None else p); put(a[0], G + 10 + i // 2, a[1], ROOF, 0); put(a[0], G + 9, a[1], OAK, 0, (AIR,)) if i else None
            if q == 3: n = {0: (-1, 0), 1: (1, 0), 2: (0, -1), 3: (0, 1)}[k]; lamp((dx if dx is not None else p) + n[0] * 3, G + 7, (dz if dz is not None else p) + n[1] * 3, 1)
    for p in range(84, 137): bay(p, 0, 0, ((83, None), (137, None), (None, 84), (None, 136)))
    for x, z in ((110, 84), (110, 136), (83, 110), (137, 110)): (box(x - 1, x + 1, G, G + 6, z - 1, z + 1, AIR))
def clock():
    x, z = 163, 154; h = 92; box(x - 9, x + 9, G - 2, G + h, z - 9, z + 9, BRICK); box(x - 7, x + 7, G, G + h - 2, z - 7, z + 7, AIR); box(x - 11, x + 11, G - 4, G + 3, z - 11, z + 11, PLINTH); box(x - 7, x + 7, G - 1, G - 1, z - 7, z + 7, FLOOR); box(x - 7, x + 7, G, G + 3, z - 7, z + 7, AIR)
    for v in range(13, 80, 13): box(x - 7, x + 7, G + v, G + v, z - 7, z + 7, OAK); lamp(x, G + v - 4, z, 3)
    for sx in (-1, 1):
        for sz in (-1, 1): 
            for e, t in ((3, 40), (2, 70), (1, h)): box(min(x + 9 * sx, x + (8 + e) * sx), max(x + 9 * sx, x + (8 + e) * sx), G - 2, G + t, z + 9 * sz - 1, z + 9 * sz + 1, BRICK); box(x + 9 * sx - 1, x + 9 * sx + 1, G - 2, G + t, min(z + 9 * sz, z + (8 + e) * sz), max(z + 9 * sz, z + (8 + e) * sz), BRICK)
            pinnacle(x + 9 * sx, G + h, z + 9 * sz, 18, 2)
    for v in (26, 52, 78, h): ring(x - 10, x + 10, G + v, z - 10, z + 10, BAND)
    for n in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        f = Face(x + 9 * n[0], G, z + 9 * n[1], n)
        for v in (8, 30): 
            for u in (-4, 4): panes(Face(*f.at(u, v, 0), n), 1, 14)
        for u in (-4, 0, 4): window(Face(*f.at(u, 80, 0), n), 1, 9, 2, AIR, 0, BAND)
        for u in range(-7, 8):                                                                     # the clock: hands stopped at ten to three
            for v in range(-7, 8):
                q = np.hypot(u, v); a = np.arctan2(u, v) % (2 * np.pi)
                if q < 7.4:
                    t = (a / (np.pi / 6) + .5) % 1 - .5; hand = (q < 5 and abs(np.sin(a - np.radians(300))) * q < .6 and np.cos(a - np.radians(300)) > 0) or (q < 3.6 and abs(np.sin(a - np.radians(85))) * q < .6 and np.cos(a - np.radians(85)) > 0); f.put(u, 65 + v, 1 if q > 6.3 else 0, BAND if q > 6.3 else SEAM if hand or q < .8 or (q > 5 and abs(t) * q * .52 < .4) else PAGE)
    crown_y = G + h + 1; box(x - 8, x + 8, crown_y, crown_y + 5, z - 8, z + 8, BRICK); spire(x, z, 8.4, crown_y + 6, 34, ROOF, 's', 1.4, 8)
    f = Face(x - 9, G, z, (-1, 0)); portal(f, 1, 6, 3, m=BAND); box(x - 12, x - 7, G, G + 4, z - 1, z + 1, AIR)
def observatory():
    x, z = 52, 160; disk(x, z, 12, G - 8, G + 3, PLINTH); disk(x, z, 10, G - 2, G + 74, BRICK); disk(x, z, 8, G, G + 72, AIR); disk(x, z, 8, G - 1, G - 1, FLOOR)
    for v in (16, 32, 48, 64): disk(x, z, 11, G + v, G + v, BAND, 'o', 9); disk(x, z, 8, G + v, G + v, OAK); lamp(x, G + v - 4, z, 3)
    for a in range(12):
        th = np.pi * a / 6; 
        for v in range(-2, 74): put(x + np.cos(th) * 10.9, G + v, z + np.sin(th) * 10.9, BRICK)
    for k in range(4):
        for a in range(6):
            th = np.pi * (a + .5) / 3 + k * .52; 
            for v in range(7):
                for q in (10, 9): put(x + np.cos(th) * q, G + 5 + 16 * k + v, z + np.sin(th) * q, AIR)
                put(x + np.cos(th) * 8.6, G + 5 + 16 * k + v, z + np.sin(th) * 8.6, WARM)
    crown(x, z, 10, G + 75); disk(x, z, 11, G + 75, G + 76, OAK, 'o'); disk(x, z, 10, G + 77, G + 82, BRICK); disk(x, z, 9, G + 77, G + 84, AIR); disk(x, z, 11, G + 83, G + 83, BAND, 'o', 9)
    dome(x, z, 10, G + 84, 11); 
    for i in range(12):                                                                          # the slit, and the great glass looking out of it
        for w in (-1, 0, 1): 
            for q in range(3, 13): 
                if M[x - q, G + 84 + i, z + w] in (VERD, SEAM): M[x - q, G + 84 + i, z + w] = AIR
    for i in range(20): p = np.array([x + 5, G + 80, z]) + np.array([-.80, .60, 0]) * i; disk(p[0], p[2], 1.2 if i > 12 else .8, p[1], p[1] + (1 if i > 12 else 0), COPPER, 'o')
    lamp(x, G + 82, z + 5, 1); lamp(x, G + 82, z - 5, 1)
    box(x + 9, x + 12, G, G + 5, z - 2, z + 2, BRICK); f = Face(x + 12, G, z - 0, (1, 0)); box(x + 8, x + 13, G, G + 4, z - 1, z + 1, AIR)
def refectory():
    x0, x1, z0, z1, h = 142, 164, 79, 142, 22; box(x0, x1, G - 1, G + h, z0, z1, BRICK); box(x0 + 2, x1 - 2, G, G + h, z0 + 2, z1 - 2, AIR); box(x0 - 1, x1 + 1, G - 3, G + 2, z0 - 1, z1 + 1, PLINTH); box(x0 + 2, x1 - 2, G, G + 2, z0 + 2, z1 - 2, AIR); box(x0 + 1, x1 - 1, G - 1, G - 1, z0 + 1, z1 - 1, FLOOR); ring(x0 - 1, x1 + 1, G + h, z0 - 1, z1 + 1, BAND); top = gable(x0, x1, G + h + 1, z0, z1, 1.4)
    for e, zz in ((-1, z0), (1, z1)):
        for v in range(18):
            q = 12 - v / 1.4
            if q >= 0: box(np.ceil(153 - q), np.floor(153 + q), G + h + 1 + v, G + h + 1 + v, zz, zz, BRICK); [put(u, G + h + 2 + v, zz, BAND) for u in (153 - q, 153 + q)]
        window(Face(153, G + 8, zz, (0, e)), 5, 24, 2, WARM, 1, BAND)
    cs = list(range(z0 + 7, z1 - 3, 9))
    for c in cs:
        for ox, n in ((x0, -1), (x1, 1)):
            window(Face(ox, G + (11 if n < 0 else 5), c, (n, 0)), 2, 10 if n < 0 else 16, 2, WARM, 1, BAND)
        for t in range(5): box(x1 + 1, x1 + 3 - t // 2, G - 3 + t * 5, G + 1 + t * 5, c + 4, c + 5, BRICK)
        pinnacle(x1 + 1, G + h, c + 4, 9); z = c + 4                                                # hammer beams
        for s, xx in ((1, x0 + 2), (-1, x1 - 2)):
            for v in range(9, h + 1): put(xx, G + v, z, LOG)
            for i in range(6): put(xx + s * i, G + h - 1, z, LOG); put(xx + s * i, G + h - 6 + i, z, LOG); put(xx + s * 5, G + h + i, z, LOG)
            for i in range(10): put(xx + s * i, G + h + 1 + int(i * 1.3), z, LOG); 
        box(x0 + 9, x1 - 9, G + h + 9, G + h + 9, z, z, LOG); lamp(xx - 5 * 1, G + h - 3, z, 1); lamp(x0 + 7, G + h - 3, z, 1)
    for x in (147, 159):                                                                           # tables and benches
        for z in range(z0 + 8, z1 - 9): put(x, G, z, DESK, POST); put(x, G + 1, z, DESK, SLAB); put(x + 1, G + 1, z, DESK, SLAB); put(x - 1, G + 1, z, DESK, SLAB); put(x - 3, G, z, DESK, Sx); put(x + 3, G, z, DESK, SX); 
        for z in range(z0 + 11, z1 - 10, 6): put(x, G + 2, z, LAMP, LANT)
    box(x0 + 2, x1 - 2, G, G, z1 - 7, z1 - 2, OAK); box(149, 157, G + 1, G + 1, z1 - 5, z1 - 5, DESK, SLABT); box(x0 + 2, x0 + 2, G, G + 8, z0 + 2, z1 - 2, OAK); box(x1 - 2, x1 - 2, G, G + 3, z0 + 2, z1 - 2, OAK); chimney(x1 - 3, 112, G + h, top + 8)
    box(x0 - 2, x0 + 3, G, G + 4, 109, 111, AIR); portal(Face(x0, G, 110, (-1, 0)), 1, 6, 2, m=BAND); box(x0 - 2, x0 + 3, G, G + 3, 109, 111, AIR)
LX, LZ, LR = 110, 174, 29
def library():
    wing(92, 128, 141, 152, 28, 'x', 9, 7, 1.4, False, stacks=0, ends=(1, 1)); wing(70, 88, 160, 188, 24, 'x', 8, 7, 1.4, True, stacks=0, ends=(1, 0)); wing(132, 148, 164, 188, 24, 'x', 8, 7, 1.4, True, stacks=0, ends=(0, 1))
    h = 58; disk(LX, LZ, LR + 2, G - 5, G + 2, PLINTH, '8'); disk(LX, LZ, LR, G - 1, G + h, BRICK, '8'); disk(LX, LZ, LR - 2, G, G + h + 2, AIR, '8'); disk(LX, LZ, LR - 1, G - 1, G - 1, FLOOR, '8')
    for v in (12, 40, h): disk(LX, LZ, LR + 1, G + v, G + v, BAND, '8', LR - 1)
    for a in range(8):
        th = np.pi / 4 * a + np.pi / 8; R = LR / np.cos(np.pi / 8); x, z = LX + np.cos(th) * R, LZ + np.sin(th) * R; disk(x, z, 4, G - 4, G + h + 4, BRICK, '8'); [disk(x, z, 5, G + v, G + v, BAND, '8') for v in (3, 12, 40, h + 5)]; spire(x, z, 4.2, G + h + 6, 17, ROOF, '8', 1)
    for n in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for u in (-7, 0, 7): window(Face(LX + n[0] * LR + (u if n[0] == 0 else 0), G + 16, LZ + n[1] * LR + (u if n[1] == 0 else 0), n), 2, 21, 2, WARM, 1, BAND)
        for u in (-8, -3, 2, 7): panes(Face(LX + n[0] * LR + (u if n[0] == 0 else 0), G + 45, LZ + n[1] * LR + (u if n[1] == 0 else 0), n), 1, 8)
    disk(LX, LZ, LR + 1, G + h + 1, G + h + 3, BRICK, '8', LR - 1.4); disk(LX, LZ, LR + 1, G + h + 4, G + h + 4, BAND, '8', LR - 1.4)
    for i in range(9): r0 = LR - 1 - i; disk(LX, LZ, r0, G + h + 3 + i, G + h + 3 + i, ROOF, '8', r0 - 2.4)
    disk(LX, LZ, 20, G + h + 11, G + h + 20, BRICK, '8', 17); disk(LX, LZ, 21, G + h + 20, G + h + 20, BAND, '8', 17); disk(LX, LZ, 21, G + h + 12, G + h + 12, BAND, '8', 17)
    for n in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for u in (-5, 0, 5): panes(Face(LX + n[0] * 20 + (u if n[0] == 0 else 0), G + h + 14, LZ + n[1] * 20 + (u if n[1] == 0 else 0), n), 1, 5)
    dome(LX, LZ, 20, G + h + 21, 17); y = G + h + 38; disk(LX, LZ, 5, y - 2, y + 8, BAND, '8', 3); disk(LX, LZ, 3, y - 4, y + 7, AIR, '8')
    for a in range(8): th = np.pi / 4 * a; [put(LX + np.cos(th) * q, y + v, LZ + np.sin(th) * q, WARM if q < 4 else AIR) for q in (5, 4, 3.6) for v in range(1, 7)]
    put(LX, y + 3, LZ, LAMP, LANT); put(LX, y + 4, LZ, CHAIN, LINK); spire(LX, LZ, 5, y + 9, 15, VERD, '8', 1.2)
    # inside: six rings of shelves, a well in the middle
    xs, zs = np.mgrid[LX - 28:LX + 29, LZ - 28:LZ + 29]; q = rad(xs - LX, zs - LZ, '8'); an = np.arctan2(zs - LZ, xs - LX); door = (np.abs(xs - LX) < 4) & (zs < LZ); side = (np.abs(zs - LZ) < 3); glassy = ((np.abs(xs - LX) < 10) | (np.abs(zs - LZ) < 10))
    for k in range(6):
        y = G + 9 * k; s = np.s_[LX - 28:LX + 29, y:y + 9, LZ - 28:LZ + 29]; m, hh = M[s], H[s]
        if k: 
            f = (q <= 27.3) & (q > 19.3); m[:, 0][f] = OAK; m[:, 0][(q > 19.3) & (q <= 20.3)] = LOG; e = (q > 19.3) & (q <= 20.3); m[:, 1][e] = DESK; hh[:, 1][e] = POST; m[:, 2][e & ((xs + zs) % 1 == 0)] = DESK; hh[:, 2][e] = SLAB
        cut = (door | side) if k == 0 else np.zeros_like(door); tall = 7
        for v in range(1 if k else 0, tall + (0 if k else 0)):
            w = (q > 25.3) & (q <= 27.3) & ~cut & ~(glassy & (v > 2) & (2 <= k <= 4 or k == 5)); w &= ~((np.abs(np.abs(np.degrees(an)) % 45 - 22.5) < 3)) ; m[:, v][w] = SHELF; hh[:, v][w] = 0
            for a in range(24):                                                                    # shelves that stand out into the gallery
                th = 2 * np.pi * a / 24 + np.pi / 24; rx, rz = LX + np.cos(th) * 24.5, LZ + np.sin(th) * 24.5
                if v < 6 and k < 2 and not (abs(rx - LX) < 5 and rz < LZ) and abs(rz - LZ) > 4: put(rx, y + v, rz, SHELF); put(LX + np.cos(th) * 23.6, y + v, LZ + np.sin(th) * 23.6, SHELF)
        for a in range(8):
            th = np.pi / 4 * a + np.pi / 8; x, z = LX + np.cos(th) * 20.6, LZ + np.sin(th) * 20.6; disk(x, z, 1 if k == 0 else 0, y, y + 8, LOG, 's'); lamp(LX + np.cos(th + .39) * 22.5, y + 6, LZ + np.sin(th + .39) * 22.5, 2)
    t = (an + np.pi / 2 - .35) % (2 * np.pi); st = np.floor(t / .0578).astype(int); rr = np.hypot(xs - LX, zs - LZ)      # a stair winding up behind the galleries' rail, one block to a step
    for i, j in zip(*np.nonzero((rr > 20.7) & (rr < 23.9) & (st < 45))): x, z, y = LX - 28 + i, LZ - 28 + j, G + st[i, j]; box(x, x, y + 1, y + 4, z, z, AIR); put(x, y, z, OAK)
    for r, m in ((18, PLINTH), (17, FLOOR), (12, BAND), (11, SEAM), (10, FLOOR), (4, BAND), (3, SEAM)): disk(LX, LZ, r, G - 1, G - 1, m)
    for a in range(8):                                                                            # reading desks, with a lamp on each
        th = np.pi / 4 * a; x, z = round(LX + np.cos(th) * 14.5), round(LZ + np.sin(th) * 14.5)
        if a == 6: continue
        box(x - 1, x + 1, G, G, z, z, DESK, SLABT); put(x, G + 1, z, LAMP, LANT)
    c = np.array([LX, G + 47, LZ], float)                                                          # the great globe of rings in the well
    for ax, rr in (((1, .2, 0), 9), ((.2, .5, .87), 9), ((.5, .3, -.8), 7.4), ((0, 1, .2), 7.4)):
        a = np.array(ax, float); a /= np.linalg.norm(a); u = np.cross(a, (.1, 1, .13)) ; u /= np.linalg.norm(u); v = np.cross(a, u)
        for t in np.linspace(0, 2 * np.pi, 150): put(*(c + (u * np.cos(t) + v * np.sin(t)) * rr), COPPER)
    for dx, dy, dz in ((0, 0, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1), (-1, 0, 0), (0, 0, -1), (0, -1, 0)): put(LX + dx, G + 47 + dy, LZ + dz, GLOW)
    for y in range(G + 57, G + h + 36): put(LX, y, LZ, CHAIN, LINK)
    for i in range(13):                                                                           # giant books adrift: the way up the well
        th = .9 + i * .95; r = 9.5 + (i % 3); x, y, z = round(LX + np.cos(th) * r), G + 2 + i * 3, round(LZ + np.sin(th) * r); al = i % 2
        for a in range(-2, 3):
            for b in range(-1, 2):
                p = (x + a, z + b) if al else (x + b, z + a); put(p[0], y, p[1], (SEAM, CLOTH, OAK)[i % 3]); put(p[0], y + 1, p[1], PAGE if a else BAND, SLAB) 
    # the way in from the quadrangle
    box(107, 113, G, G + 7, 138, 156, AIR); box(107, 113, G - 1, G - 1, 138, 156, FLOOR); portal(Face(110, G, 141, (0, -1)), 3, 11, 3, m=BAND); box(107, 113, G, G + 6, 139, 156, AIR)
    for z in (140, 153): 
        for x in (106, 114): box(x, x, G, G + 7, z, z, BAND)
    for z in (144, 149): lamp(110, G + 6, z, 1)
    for s, x in ((-1, 82), (1, 137)): box(min(x, LX + 27 * s), max(x, LX + 27 * s), G, G + 4, 173, 175, AIR); box(min(x, LX + 27 * s), max(x, LX + 27 * s), G - 1, G - 1, 173, 175, FLOOR)
def glasshouse():
    x0, x1, z0, z1 = 174, 196, 88, 134; box(x0, x1, G - 3, G - 1, z0, z1, PLINTH); box(x0 + 1, x1 - 1, G - 1, G - 1, z0 + 1, z1 - 1, LAWN); box(183, 187, G - 1, G - 1, z0, z1, FLOOR); box(166, 174, G - 1, G - 1, 109, 113, FLOOR)
    for z in range(z0, z1 + 1):
        rib = (z - z0) % 6 == 0
        for i in range(x0, x1 + 1):
            u = (i - 185) / 11.; yt = 8 + 9 * np.sqrt(max(0, 1 - u * u)); yb = 8 + 9 * np.sqrt(max(0, 1 - min(1, abs(u) + .091) ** 2)) 
            if abs(u) >= .99: 
                for v in range(0, 9): put(i, G + v, z, PLINTH if v < 2 else VERD if rib or v == 8 else BLUEG, 0 if v < 2 or rib or v == 8 else PANZ)
            for v in range(int(yb), int(yt) + 1): put(i, G + v, z, VERD if rib or abs(i - 185) < 1 else BLUEG)
            if z in (z0, z1): 
                for v in range(0, int(yt)): put(i, G + v, z, PLINTH if v < 2 else VERD if (i - x0) % 4 == 1 or v % 6 == 5 else BLUEG, 0 if v < 2 or (i - x0) % 4 == 1 or v % 6 == 5 else PANX)
    for z in (z0, z1): box(184, 186, G, G + 4, z, z, AIR)
    box(x0, x0, G, G + 4, 110, 112, AIR); r = np.random.default_rng(9)
    for z in range(z0 + 5, z1 - 3, 6):
        for x in (179, 191):
            box(x - 2, x + 2, G, G, z - 1, z + 1, PLINTH); box(x - 1, x + 1, G, G, z, z, LAWN)
            for i in range(r.integers(3, 8)): put(x, G + 1 + i, z, LOG, POST)
            disk(x, z, 1.4, G + 1 + i, G + 2 + i, LEAF); 
        lamp(185, G + 11, z, 4)
BLUEG = GLASS
def join():                                                                                       # doors between the houses, stairs inside, a covered bridge
    wing(60, 77, 80, 150, 25, 'z', 8, 7, 1.35, True, stacks=3)
    f = Face(77, G, 110, (1, 0)); box(74, 80, G, G + 4, 109, 111, AIR); [put(77, G + v, z, BAND) for z in (108, 112) for v in range(6)]; box(77, 77, G + 5, G + 5, 108, 112, BAND)
    for i in range(16): box(62, 63, G + i, G + i, 100 - i - (3 if i > 7 else 0), 100 - i - (3 if i > 7 else 0), OAK, Sz); box(62, 63, G + i + 1, G + i + 5, 100 - i - (3 if i > 7 else 0), 100 - i - (3 if i > 7 else 0), AIR)
    box(62, 63, G + 7, G + 7, 90, 92, OAK)
    box(66, 72, G, G + 3, 148, 162, AIR); box(65, 73, G - 1, G - 1, 150, 161, FLOOR); box(65, 66, G, G + 6, 151, 159, BRICK); box(72, 73, G, G + 6, 151, 159, BRICK); gable(65, 73, G + 7, 151, 159, 1.2); lamp(69, G + 4, 155, 1)
    for x in (98, 122): box(x - 1, x + 1, G, G + 3, 76, 82, AIR); [put(x + s, G + v, 78, BAND) for s in (-2, 2) for v in range(5)]; box(x - 2, x + 2, G + 4, G + 4, 78, 78, BAND)
    box(60, 66, G, G + 4, 158, 162, AIR); box(60, 70, G - 1, G - 1, 158, 162, FLOOR); box(140, 156, G, G + 3, 153, 155, AIR); box(138, 156, G - 1, G - 1, 143, 163, FLOOR); box(139, 141, G, G + 3, 140, 152, AIR)
    for z0, x0, x1, y in ((168, 142, 156, G + 22),):                                                 # the bridge from the library to the clock tower
        pass
def ivy():                                                                                       # creeper on the old walls, thick low down
    n = noise((X, Y, Z), (7, 9, 7), 71); y = np.arange(Y)[None, :, None]; k = (n > .56 + np.clip(y - G, 0, 80) * .006) & (y >= G) & (M == AIR); wall = np.isin(M, (BRICK, BAND, PLINTH, WALL)) & (H == 0)
    sky = np.cumsum((M != AIR)[:, ::-1], 1)[:, ::-1] == 0
    for h, (dx, dz) in ((20, (1, 0)), (21, (-1, 0)), (22, (0, 1)), (23, (0, -1))): q = k & np.roll(wall, (-dx, -dz), (0, 2)) & sky & (M == AIR); M[q] = IVY; H[q] = h
def build():
    for f in (crag, front, refectory, library, join, quad, clock, observatory, glasshouse, approach, T.smooth, ivy): f()
    M[:, 0] = AIR; H[M == AIR] = 0; return M, H
def resolve(M, H):
    r = np.random.default_rng(4).random(M.shape).astype(np.float32); n = noise(M.shape, (9, 7, 9), 32).astype(np.float32); y = np.arange(Y, dtype=np.float32)[None, :, None]; names, out, give = giver(M, H)
    k = M == BRICK; give(k, *st('bricks')); give(k & (r < .50), *st('mud_bricks')); q = k & (H == 0); give(q & (n > .57) & (r > .25), 'mud_bricks'); give(q & (n < .30) & (r > .75), 'granite')
    k = M == BAND; give(k, *st('tuff_bricks')); give(k & (H == 0) & (r < .35), 'polished_tuff'); give(k & (H == 0) & (y > G + 40) & (r > .5), 'stone_bricks')
    k = M == PLINTH; give(k, *st('deepslate_bricks')); give(k & (H == 0) & (r < .35), 'polished_deepslate'); give(k & (H == 0) & (n > .62), 'mossy_cobblestone')
    k = M == TRIM; give(k, *st('tuff_bricks')); k = M == WALL; give(k, 'deepslate_bricks'); give(k & (r < .3), 'polished_deepslate'); give(k & (n * .6 + r * .4 > .55), 'tuff_bricks'); give(k & (n < .36) & (r > .55), 'cobbled_deepslate'); give(M == PALE, 'polished_tuff', 'polished_tuff_stairs', 'polished_tuff_slab', 'tuff_brick_wall')
    k = M == ROOF; give(k, *st('deepslate_tiles')); q = k & (H == 0); give(q & (r < .18), 'cracked_deepslate_tiles'); give(q & (n > .6) & (r > .5), 'polished_blackstone')
    k = M == VERD; give(k, 'dark_prismarine', None, None, 'dark_prismarine'); give(k & (n * .7 + r * .3 > .62), 'weathered_cut_copper')
    k = M == FLOOR; give(k, 'polished_andesite'); give(k & (r < .4), 'stone_bricks'); give(k & (r > .82), 'mossy_stone_bricks'); 
    k = M == OAK; give(k, 'dark_oak_planks', 'dark_oak_stairs', 'dark_oak_slab', 'dark_oak_fence'); give(M == DESK, 'dark_oak_planks', 'dark_oak_stairs', 'dark_oak_slab', 'dark_oak_fence'); give(M == LOG, 'dark_oak_log', None, None, 'dark_oak_fence')
    k = M == SHELF; give(k, 'bookshelf'); give(k & (r < .22), 'chiseled_bookshelf')
    k = M == ROCK; give(k, 'stone'); give(k & (r < .3), 'andesite'); give(k & (n > .55), 'tuff'); give(k & (n < .34), 'cobbled_deepslate'); give(k & (y < 34), 'deepslate')
    k = M == SOD; give(k, 'moss_block'); give(k & (r < .30), 'coarse_dirt'); give(k & (n < .42) & (r > .5), 'podzol'); give(M == LAWN, 'moss_block'); give((M == LAWN) & (r < .02), 'podzol')
    k = M == WARM; give(k, 'yellow_stained_glass_pane'); give(k & (r < .22), 'orange_stained_glass_pane'); give(M == GLASS, 'light_gray_stained_glass_pane'); give((M == GLASS) & (H == 0), 'light_gray_stained_glass'); give((M == WARM) & (H == 0), 'yellow_stained_glass')
    k = M == GOLD; give(k, 'exposed_cut_copper', None, None, 'iron_bars')
    for m, b in ((LAMP, 'lantern'), (CHAIN, 'iron_chain'), (IRON, 'iron_bars'), (LEAF, 'dark_oak_leaves'), (CLOTH, 'red_terracotta'), (PAGE, 'calcite'), (IVY, 'vine'), (SEAM, 'polished_deepslate'), (COPPER, 'exposed_cut_copper'), (GLOW, 'ochre_froglight'), (INLAY, 'polished_deepslate')): give(M == m, b, None, 'polished_diorite_slab' if b == 'calcite' else None)
    return names, out
def use(m, h, g=None):                                                                          # builds go into this grid from now on, at this ground level
    global M, H, X, Y, Z, G
    M = T.M = m; H = T.H = h; X, Y, Z = T.X, T.Y, T.Z = m.shape
    if g: G = T.G = g
if __name__ == '__main__':
    m, h = build(); names, g = resolve(m, h); np.savez_compressed(sys.argv[1], names=np.array(names), grid=g); print(g.shape, len(names), 'blocks', int((g > 0).sum()))
