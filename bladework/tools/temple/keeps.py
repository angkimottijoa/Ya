"""The seven castles a player grows through, one for each title from lord to monarch. usage: keeps.py <outdir> [rank 1..7 ...]   -> <outdir>/keep<n>.npz   (views.py draws them)
Each is a proper castle: a curtain wall, whose gate is held shut by the Heart of the Wall; behind it the ward, with fields and workshops; and in the midst a keep standing on four arches over the Great Heart.
The higher the title the larger the ground, the more rings of wall, and above all the more land to till.  Attackers come from -z."""
import sys, numpy as np, temple as T, school as C, palace as P, walk
from temple import *
PATH, SOIL, WHEAT, CARROT, POTATO, HAYS, PLAST, BEAM, PLANK, STRIPE, CASKS, HEARTH, BOOKS, SANDY, MARK, WHEART, MHEART, CORE, BEDW, SMITH, SLIT, LEAVES, GOODS, STAKE, RUG = range(130, 155)
UP = {(1, 0): SX, (-1, 0): Sx, (0, 1): SZ, (0, -1): Sz}
# ------------------------------------------------------------------------------------------------ ground plans
def field(poly, n, c):                                                                            # for every cell: how far inside the outline (minus = outside), and how far along it
    x, z = np.mgrid[:n, :n]; x = x - c; z = z - c; best = np.full((n, n), 1e9); along = np.zeros((n, n)); ins = np.zeros((n, n), bool); L = 0
    for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
        l = np.hypot(bx - ax, bz - az); t = ((x - ax) * (bx - ax) + (z - az) * (bz - az)) / l; q = np.clip(t, 0, l); d = np.hypot(x - ax - (bx - ax) * q / l, z - az - (bz - az) * q / l); k = d < best; best[k] = d[k]; along[k] = L + q[k]; L += l
        if az != bz: k = ((az > z) != (bz > z)) & (x < (bx - ax) * (z - az) / (bz - az) + ax); ins ^= k
    return np.where(ins, best, -best), along
def ngon(r, k, turn=.5, sx=1., sz=1.): return [(r * sx * np.sin(2 * np.pi * (i + turn) / k), -r * sz * np.cos(2 * np.pi * (i + turn) / k)) for i in range(k)]
FIELD = {1: (2, 2, 5), 2: (13, 4, 14), 3: (31, 4, 27), 4: (40, 4, 41), 5: (67, 4, 54), 6: (103, 4, 81), 7: (130, 4, 108)}      # how far to the left, to the right, and back from the fixed spot. Each lies wholly within the next, cell upon cell
PEN = {1: (14, 7), 2: (20, 12), 3: (28, 20), 4: (34, 28), 5: (46, 40), 6: (58, 54), 7: (72, 70)}                          # the ranch beside it: from the fence at 7 to its right fence, and its back fence; it too only grows
SHEDS = ((3, 21, 3), (4, 21, 13), (5, 36, 4), (5, 36, 22), (6, 48, 8), (6, 22, 42), (7, 61, 12), (7, 50, 58), (7, 24, 58))        # roofs for the beasts: from which castle on, and where
AXIS = {k: (PEN[k][0] - FIELD[k][0]) // 2 for k in FIELD}                                          # where the middle of the castle lies
def plot(u, q): return 1 if u % 9 == 0 and q % 9 == 4 else 2                               # 1 water, 2 soil: one spring wets the nine by nine round it, nothing is wasted on ditches or paths; the same rule for all, so a field only ever grows
def back(p, f): return [(x, z * f if z > 0 else z) for x, z in p]
def rear(p, new): k = [i for i, (x, z) in enumerate(p) if z > 25]; return p[:k[0]] + new + [(-x, z) for x, z in new[::-1]] + p[k[-1] + 1:]      # another back to the same front: wide enough for the farm
class Castle:
    def __init__(s, rank, half, top, seed):
        s.rank = rank; s.n = n = 2 * half + 1; s.c = c = half; s.G = 46; s.r = np.random.default_rng(seed); C.use(np.zeros((n, s.G + top, n), np.uint8), np.zeros((n, s.G + top, n), np.uint8), s.G); T.CX = c; T.DZ = 0
        s.busy = np.zeros((n, n), bool); s.floor = np.full((n, n), s.G); s.road = np.zeros((n, n), bool); s.goals = {}; s.fields = 0; s.lots = []; s.hearts = []; s.gates = []; s.walks = []
    # ------------------------------------------------------------------------------------------------ earth
    def island(s, poly, out, front=24):
        d, _ = field(poly, s.n, s.c); n = s.n; x, z = np.mgrid[:n, :n]; f = np.clip((s.c - z) / 30., 0, 1) * np.clip(1 - np.abs(x - s.c) / 26., 0, 1); a, b, e = (noise((n, n), (q, q), 40 + i) for i, q in enumerate((17, 7, 3))); d = d + out + f * front + (a - .5) * 9 + (b - .5) * 4; k = d > 0; s.land = d
        ridge = 1 - np.abs(noise((n, n), (14, 14), 7) * 2 - 1); low = s.G - 4 - 36 * (1 - np.exp(-np.clip(d, 0, 99) / 24.)) + (b - .5) * 12 - np.clip(ridge - .6, 0, 1) * 30 * np.clip(d / 12, 0, 1) + (e - .5) * 5
        for y in range(1, s.G): q = k & (y >= low) & (y < s.G - np.clip(3 - d, 0, 3) * a); T.M[:, y][q] = ROCK; T.M[:, y][q & (y > s.G - 3)] = SOD
        s.busy |= d < 5
    def moat(s, poly, near, wide):
        d, _ = field(poly, s.n, s.c); w = (d < -near) & (d > -near - wide); e = (d < -near + 1.2) & (d > -near - wide - 1.2)
        for y in range(s.G - 7, s.G): T.M[:, y][e] = PLINTH; T.M[:, y][w] = AIR if y > s.G - 3 else WATER if y > s.G - 7 else PLINTH
        s.busy |= e
    def raise_(s, poly, y):
        d, _ = field(poly, s.n, s.c); k = d > 0
        for v in range(int(s.floor[k].min()) - 1, y): T.M[:, v][k] = SOD
        s.floor[k] = y
    # ------------------------------------------------------------------------------------------------ walls
    def wall(s, poly, y0, h, t, walk=None, arcade=True, wood=False):                              # y0 = foot outside, walk = height of the ward within
        d, a = field(poly, s.n, s.c); y1 = y0 + h; yi = walk or y0; s.walks.append((d, t, y1)); M, H = T.M, T.H; body = np.abs(d) <= t; s.busy |= np.abs(d) <= t + 2.5
        def fill(y, k, m, h=0): M[:, y][k] = m; H[:, y][k] = h
        for y in range(y0 - 9, y1):
            v = y - y0; fill(y, body, (PLINTH if v < 1 else STAKE if (wood and v >= 3) else WALL)); out = (d < -t) & (d >= -t - max(0, (5 - v) * .45)) if v < 5 else np.zeros_like(body); fill(y, out, PLINTH)
            if v >= 0 and v < h - 4: fill(y, (d < -t) & (d >= -t - 1.05) & (a % 12 < 2.4), STAKE if wood else WALL)
        if wood:                                                                                  # a stockade: sharpened logs on a stone foot
            for y in range(y1 - 3, y1 + 3): fill(y, (d < -t + 1.2) & (d >= -t) & ((np.floor(a) % 3 + (y - y1)) < 3), STAKE, 0 if y < y1 + 1 else POST)
            fill(y1 - 1, body, PLANK); return d, a
        fill(y0 + int(h * .55), (d < -t) & (d >= -t - 1.05), TRIM)
        for v0 in (4, int(h * .55) + 3):                                                          # arrow loops, splayed
            for v in range(v0, min(v0 + 4, h - 4)): fill(y0 + v, (np.floor(a) % 12 == 7) & (d < -t + 1.3) & (d >= -t - .3), AIR); fill(y0 + v, (np.floor(a) % 12 == 7) & (d >= -t + 1.3) & (d < -t + 2.4), SLIT)
        fill(y1 - 3, (d < -t) & (d >= -t - 1.05) & (np.floor(a) % 3 != 0), WALL, 0); fill(y1 - 2, (d < -t) & (d >= -t - 1.05), WALL); fill(y1 - 2, (d < -t - 1.05) & (d >= -t - 2.05) & (np.floor(a) % 3 != 0), TRIM, 0)
        head = (d <= t + .1) & (d >= -t - 2.05); fill(y1 - 1, head, TRIM); par = (d < -t - .7) & (d >= -t - 2.05); fill(y1, par, WALL); tooth = par & (np.floor(a) % 6 < 3.5)
        for v in (1, 2): fill(y1 + v, tooth, WALL)
        fill(y1 + 3, tooth, TRIM, SLAB); fill(y1, (d > t - .9) & (d <= t + .1) & (np.floor(a) % 2 == 0), TRIM, POST); fill(y1 - 1, (d > -t - .7) & (d < t - .9), FLOOR)
        if arcade and y1 - yi > 8:                                                                # blind arches along the inner side
            u = np.abs((a % 9) - 4.5)
            for v in range(0, y1 - yi - 5): w = 3.2 if v < y1 - yi - 9 else 3.2 - (v - (y1 - yi - 9)) * .8; fill(yi + v, (u < w) & (d > t - 1.3) & (d <= t + .1), AIR)
        lamp = (np.floor(a) % 18 == 9) & (d > t - 1.3) & (d <= t - .2); fill(yi + 3, lamp, LAMP, LANT); return d, a
    def wallstair(s, d, a, a0, yi, y1, t, w=2.2, turn=1):                                          # steps up the inside of the wall
        for i in range(y1 - yi):
            k = (d > t) & (d <= t + w) & (np.floor((a - a0) * turn) == i)
            for y in range(yi - 1, yi + i + 1): T.M[:, y][k] = WALL if y < yi + i else TRIM
            for y in range(yi + i + 1, yi + i + 5): T.M[:, y][k] = AIR
            T.H[:, yi + i][k] = 0
        k = (d > t - 1) & (d <= t + w) & (np.floor((a - a0) * turn) >= y1 - yi - 1) & (np.floor((a - a0) * turn) < y1 - yi + 3); T.M[:, y1 - 1][k] = TRIM; T.M[:, y1][k] = AIR; s.busy |= (d > 0) & (d < t + w + 1.5) & (np.abs((a - a0) * turn - (y1 - yi) / 2) < (y1 - yi) / 2 + 4)
    def up(s, da, W, z0, h, t): d, a = da; s.wallstair(d, a, a[s.c + W, s.c + z0], s.G, s.G + h, t); s.wallstair(d, a, a[s.c - W, s.c - z0], s.G, s.G + h, t); s.goals['wall walk'] = (s.c + W, s.G + h, s.c + z0 + h + 1)
    def tower(s, x, z, r, y0, h, kind='o', roof=True, tall=1.5, hoard=False, wood=False):
        x, z = x + s.c, z + s.c; y1 = y0 + h; b = STAKE if wood else WALL; disk(x, z, r, y0 - 9, y1, WALL, kind)
        if wood: disk(x, z, r, y0 + 3, y1, STAKE, kind)
        for v in range(6): disk(x, z, r + (6 - v) * .4, y0 - 2 + v, y0 - 2 + v, PLINTH, kind)
        disk(x, z, r - 2, y1 - 6, y1, AIR, kind)
        if not wood: [disk(x, z, r + 1, y, y, TRIM, kind, r - 1) for y in range(y0 + 12, y1 - 5, 12)]
        for y in range(y0 + 6, y1 - 6, 9):                                                        # loops, and lit windows under the crown
            for i in range(6):
                th = i * np.pi / 3 + (y // 9 % 2) * np.pi / 6
                for v in range(4): put(x + np.cos(th) * r, y + v, z + np.sin(th) * r, AIR); put(x + np.cos(th) * (r - 1), y + v, z + np.sin(th) * (r - 1), SLIT)
        for i in range(8):
            th = (i + .5) * np.pi / 4
            for v in range(3): put(x + np.cos(th) * r * (1.2 if kind == 's' and i % 1 else 1), y1 - 4 + v, z + np.sin(th) * r, GLASS)
        put(x, y1 - 2, z, GLOW)
        if hoard or wood:                                                                         # a timber fighting gallery hung out from the head
            disk(x, z, r + 2, y1, y1, PLANK, kind); disk(x, z, r + 2, y1 + 1, y1 + 1, BEAM, kind, r + 1); disk(x, z, r + 2, y1 + 2, y1 + 3, AIR, kind, r + 1)
            x0, x1, z0, z1, dx, dz = region(x, z, r + 2); q = rad(dx, dz, kind); k = (q <= r + 2.3) & (q > r + 1.3) & ((dx + dz) % 3 == 0)
            for v in (2, 3): T.M[x0:x1, y1 + v, z0:z1][k] = BEAM
            disk(x, z, r + 1, y1 - 1, y1 - 1, BEAM, kind, r); spire(x, z, r + 1.6, y1 + 4, max(4, int(r * tall)), ROOF, kind, 1.2)
        else:
            crown(x, z, r, y1 + 1, kind)
            if roof: disk(x, z, r - 1, y1 + 1, y1 + 4, WALL, kind, r - 3); [put(x + a, y1 + 3, z + b_, GLASS) for a, b_ in ((r - 1, 0), (1 - r, 0), (0, r - 1), (0, 1 - r))]; spire(x, z, r - .2, y1 + 5, int(r * tall) + 3, ROOF, kind, 1.7, s.rank // 7)
        s.flag(x, y1 + (int(r * tall) + 8 if roof else 4), z); q = rad(*(np.mgrid[:s.n, :s.n] - np.array([x, z])[:, None, None]), kind); s.busy |= q < r + 3
    def flag(s, x, y, z):                                                                          # a pole and a pennon flying to the east
        e = 5 + s.rank // 2; [put(x, y + i, z, BEAM, POST) for i in range(e)]; [put(x + u, y + e - 1 - v, z, CLOTH if v != 1 else (CLOTH if s.rank < 5 else GOLD), PANX) for u in range(1, 3 + s.rank // 2) for v in range(3) if u + v < 4 + s.rank // 2]
    def banner(s, f, u, v, w, h, d=1):                                                             # hanging cloth with a swallowtail and a chevron
        for a in range(-w, w + 1):
            for b in range(h):
                if b == 0 and abs(a) < max(1, w): continue
                f.put(u + a, v + b, d, (CLOTH, GOLD, PALE)[1 if (b == h - 2 or abs(b - h // 2 - abs(a)) < 1 and s.rank > 2) else 0], pan(f))
    # ------------------------------------------------------------------------------------------------ gates
    def gate(s, x, z, n, y0, w, ah, r, H, heart=0, rise=0, wood=False):                             # w = half the passage, ah = its height, r = flanking towers; heart = size of the crystal that holds it shut
        x, z = x + s.c, z + s.c; f = Face(x, y0, z, n); D = max(5, r + 1); tx, tz = f.t; e = w + 2 * r - 1; b = STAKE if wood else WALL
        for u in range(-w - r, w + r + 1):
            for d in range(-D, D - 1):
                for v in range(-7, H): f.put(u, v, d, PLINTH if v < 1 else b if v > 3 else WALL)
                f.put(u, H, d, TRIM)
        for q in (-1, 1): px, _, pz = f.at(q * (w + r), 0, 1); s.tower(px - s.c, pz - s.c, r, y0, H + 5 + s.rank, 's' if wood or s.rank == 2 else 'o', True, 2.2 if s.rank < 3 else 1.7, s.rank == 2, wood)
        for u in range(-w - 2, w + 3):                                                            # the head between the towers: corbels, parapet
            for d in (D - 1, D): f.put(u, H - 1, d, TRIM, 0 if u % 2 else SLABT); f.put(u, H, d, TRIM); f.put(u, H + 1, D, WALL); (f.put(u, H + 2, D, WALL), f.put(u, H + 3, D, TRIM, SLAB)) if u % 3 else None
        for u in range(-w - 3, w + 4):
            for v in range(0, ah + 4):
                for d in range(-D - 3, D + 6):
                    if inside_arch(u, v, w, ah): f.put(u, v, d, AIR)
                    elif inside_arch(u, v, w + 1, ah + 1) and d in (-D, 0, D - 2, D - 1): f.put(u, v, d, TRIM)
        for u in range(-w, w + 1): [f.put(u, -1, d, FLOOR) for d in range(-D - 2, D + 4)]
        if H - ah > 9: [window(Face(*f.at(u, ah + 4, D - 2), n), 1, min(6, H - ah - 6), 1) for u in ((0,) if w < 4 else (-3, 3))]
        for v in range(ah + 1):                                                                   # the portcullis: down if a heart holds it, else drawn up
            for u in range(-w, w + 1):
                if inside_arch(u, v, w, ah) and (heart or v > ah - 3): f.put(u, v, -2, IRON, pan(f))
        for q in (-1, 1): [f.put(q * w, 3, d, LAMP, LANT) for d in (-D + 1, D - 3)]; s.banner(Face(*f.at(q * (w + r), 0, 1), n), 0, ah - 1, 1 if r < 6 else 2, max(6, ah - 2), r + 1)
        if heart: hx, _, hz = f.at(0, 0, 2); s.heart(hx, y0, hz, heart, WHEART); s.goals['wall heart'] = f.at(0, 0, D + 2); s.gates.append((f, w, ah))
        cells = [f.at(u, 0, d) for u in range(-w - 1, w + 2) for d in range(-D - 6, D + 10)]
        for a, _, c in cells: a, c = int(round(a)), int(round(c)); (0 <= a < s.n and 0 <= c < s.n) and s.busy.__setitem__((a, c), True)
        if rise:                                                                                  # inside, a stair in a cutting leads up to the higher ward
            for i in range(rise + 1):
                for u in range(-w - 1, w + 2):
                    d = -D - 1 - i
                    for v in range(0, H): f.put(u, v, d, AIR) if v >= i and abs(u) <= w else f.put(u, v, d, FLOOR if abs(u) <= w else WALL) if v < i else (f.put(u, v, d, WALL if v < rise else TRIM, 0 if v < rise else POST) if v <= rise and abs(u) > w else None)
                    if abs(u) <= w and i < rise: f.put(u, i, d, FLOOR, UP[(-n[0], -n[1])])
                    a, _, c = f.at(u, 0, d); s.busy[int(a) - 1:int(a) + 2, int(c) - 1:int(c) + 2] = True
        inn = f.at(0, 0, -D - 3 - rise); return (inn[0] - s.c, inn[2] - s.c), f
    def heart(s, x, y, z, e, m):                                                                  # a hovering crystal on a stepped foot, with four splinters round it
        x, z = int(round(x)), int(round(z)); hh = e * 1.75; cy = y + 2 + int(np.ceil(hh)); s.hearts.append((m == WHEART, x, y, z, e, cy + int(hh) + 3)); lift = 1 if e < 3 else 2; disk(x, z, e * .7, y, y, TRIM, '8'); disk(x, z, 0, y + 1, y + 1, GOLD, 's')
        if e > 3: disk(x, z, e + 3, y - 1, y - 1, GOLD, '8', e + 2); disk(x, z, e + 1, y - 1, y - 1, RUG, '8')
        a, b, c = np.mgrid[-e - 1:e + 2, -int(hh) - 2:int(hh) + 3, -e - 1:e + 2]; k = np.maximum(np.maximum(np.abs(a), np.abs(c)), (np.abs(a) + np.abs(c)) * .75) / (e + .1) + np.abs(b) / (hh + .3)
        for p in np.argwhere(k <= 1): u, v, w = p - (e + 1, int(hh) + 2, e + 1); q = k[tuple(p)]; put(x + u, cy + v, z + w, CORE if q < .42 or e < 3 and u == w == 0 and abs(v) < hh - 1 else m)
        if e > 2: [put(x + a * (e + 1), cy + v + (a + b), z + b * (e + 1), m, 0) for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)) for v in (range(-1, 2) if e < 5 else range(-2, 3))]
    # ------------------------------------------------------------------------------------------------ the keep
    def keep(s, y, r, a, hall, over, tr, spires=0):                                                # r = half its width, a = height of the arches, hall = height of the throne hall, over = (inset, height) blocks above it
        c = s.c; t = 2 if r < 9 else 3; wood = s.rank == 1; b = WALL; sp = max(2, int(round(r * .52))); y2 = y + a; y3 = y2 + hall; inn = r - t
        disk(c, c, r + 3, y - 2, y - 2, PLINTH, 's'); box(c - r - 2, c + r + 2, y - 1, y - 1, c - r - 2, c + r + 2, FLOOR); box(c - r, c + r, y, y3, c - r, c + r, b); box(c - inn, c + inn, y, y2 - 1, c - inn, c + inn, AIR); box(c - inn, c + inn, y2 + 1, y3 - 1, c - inn, c + inn, AIR); box(c - inn, c + inn, y2, y2, c - inn, c + inn, PLANK)
        for n in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            f = Face(c + n[0] * r, y, c + n[1] * r, n)
            for u in range(-r, r + 1):
                f.put(u, 0, 1, PLINTH) if abs(u) > sp + 1 else None; f.put(u, 1, 1, PLINTH) if abs(u) > sp + 1 else None; f.put(u, a, 1, TRIM); f.put(u, a - 1, 1, TRIM, SLABT)
                for v in range(a):
                    if inside_arch(u, v, sp, a - 2): [f.put(u, v, d, AIR) for d in range(-t, 2)]
                    elif inside_arch(u, v, sp + 1, a - 1): f.put(u, v, 0, TRIM); f.put(u, v, 1, TRIM)
            for u in ([0] if r < 8 else [-r // 2 + 1, r // 2 - 1] if r < 12 else [-r // 2 - 1, 0, r // 2 + 1]): window(Face(*f.at(u, a + 3, 0), n), 1, hall - 6, t - 1)
            if r >= 7: s.banner(Face(*f.at(0, 0, 0), n), 0, a + 1 if r < 8 or r >= 12 else a + 2, 1, min(hall - 3, 7), 1) if not (r >= 12) else [s.banner(f, q * (r // 4 + 1), a + 2, 1, hall - 4) for q in (-1, 1)]
            for u in range(-r - 1, r + 2): f.put(u, a + hall - 1, 1, TRIM if u % 2 else WALL, 0 if u % 2 else SLABT); f.put(u, a + hall, 1, TRIM); f.put(u, a + hall + 1, 1, WALL); [f.put(u, a + hall + v, 1, WALL, 0) for v in (2, 3) if u % 5 < 3]; f.put(u, a + hall + 4, 1, TRIM, SLAB) if u % 5 < 3 else None
        for u in range(-inn, inn + 1):                                                            # ribs under the vault
            for q in (-1, 1): e = abs(u) / inn; [put(c + u, y2 - 1 - v, c + q * u, TRIM) for v in range(int(1 + e ** 3 * a * .45))]
        s.heart(c, y, c, max(2, int(r * .26) + (s.rank > 1)), MHEART); s.goals['main heart'] = (c, y, c - r - 1)
        [put(c + i * (inn - 1), y2 - 2, c + j * (inn - 1), LAMP, LANT) for i in (-1, 1) for j in (-1, 1)]
        h = 5 if s.rank < 3 else 7                                                                # the throne on its steps, at the far end of the hall
        for i in range(2): box(c - sp + 1 + i, c + sp - 1 - i, y2 + 1 + i, y2 + 1 + i, c + inn - 3 + i, c + inn, TRIM)
        box(c - 1, c + 1, y2 + 3, y2 + 3, c + inn - 1, c + inn, RUG); box(c - 1, c + 1, y2 + 4, y2 + 2 + h, c + inn, c + inn, RUG); [box(c + q * 2, c + q * 2, y2 + 3, y2 + 3 + h, c + inn, c + inn, GOLD) for q in (-1, 1)]; box(c - 1, c + 1, y2, y2, c - inn + 1, c + inn - 4, RUG); [put(c + u, y2 - 1, c + w, TRIM, 0, (AIR,)) for u in (-1, 0, 1) for w in range(-inn + 1, inn - 3)]
        for w in range(-inn, inn + 1):                                                            # beams across the ceiling, pilasters and hangings down the walls
            if w % 4 == 0: box(c - inn, c + inn, y3 - 1, y3 - 1, c + w, c + w, BEAM)
            for q in (-1, 1):
                if r > 7 and w % 6 == 3 and abs(w) < inn - 2: box(c + q * inn, c + q * inn, y2 + 1, y3 - 2, c + w, c + w, TRIM); put(c + q * (inn - 1), y3 - 2, c + w, TRIM, SLABT); put(c + q * (inn - 1), y3 - 3, c + w, LAMP, LANT)
                if r >= 14 and w % 6 == 3 and abs(w) < inn - 5: x = c + q * (inn - 5); box(x, x, y2 + 1, y3 - 2, c + w, c + w, TRIM); disk(x, c + w, 1, y2 + 1, y2 + 1, TRIM, 's'); disk(x, c + w, 1, y3 - 2, y3 - 2, TRIM, 's'); [put(x - q, y2 + hall // 2 - v, c + w, CLOTH if v else GOLD, PANZ) for v in range(4)]
        [put(c + i * inn * .55, y3 - 1 - v, c + j * inn * .5, CHAIN if v < 2 else LAMP, POST if v < 2 else LANT) for i in (-1, 1) for j in (-1, 1) for v in range(3)]; s.goals['throne'] = (c, y2 + 1, c)
        top = y3 + 1; e = r
        for k, (cut, hh) in enumerate(over):                                                      # blocks set back one above another
            e = e - cut; box(c - e, c + e, top, top + hh, c - e, c + e, b); box(c - e + 2, c + e - 2, top + 1, top + hh - 1, c - e + 2, c + e - 2, AIR); put(c, top + hh - 2, c, GLOW)
            for n in ((0, -1), (1, 0), (0, 1), (-1, 0)):
                f = Face(c + n[0] * e, top, c + n[1] * e, n)
                for u in ([0] if e < 6 else [-e // 2, e // 2] if e < 10 else [-e // 2 - 1, 0, e // 2 + 1]): window(Face(*f.at(u, 3, 0), n), 1, max(3, hh - 6), 1)
                for u in range(-e, e + 1): f.put(u, hh - 1, 1, TRIM if u % 2 else WALL, 0 if u % 2 else SLABT); f.put(u, hh, 1, TRIM); f.put(u, hh + 1, 1, WALL); (f.put(u, hh + 2, 1, WALL), f.put(u, hh + 3, 1, TRIM, SLAB)) if u % 4 < 2 else None
            top += hh + 1
            if spires and k < len(over) - 0:
                for i in (-1, 1):
                    for j in (-1, 1): s.turret(c + i * e, c + j * e, 2 if e < 9 else 3, top - hh // 2, hh // 2 + 5 + 2 * s.rank // 3)
        spire(c, c, e - .6, top, int(e * (1.5 if s.rank < 7 else 2.3)) + 2, ROOF, 's', 0, s.rank // 7); s.flag(c, top + int(e * (1.5 if s.rank < 7 else 2.3)) + 2, c)
        for i in (-1, 1):                                                                         # corner towers, the one on the left at the back holding the stair
            for j in (-1, 1):
                x, z = c + i * r, c + j * r; hi = y3 + 7 + s.rank if tr > 3 else y3 + 6
                if wood: [box(x - 1, x + 1, v, v, z - 1, z + 1, BEAM) for v in range(y, y3)] if not (i < 0 and j > 0) else None
                if not wood and not (i < 0 and j > 0): disk(x, z, tr, y - 3, hi, WALL); disk(x, z, tr + 1, y - 1, y + 1, PLINTH, 'o', tr); [disk(x, z, tr + 1, q, q, TRIM, 'o', tr - 1) for q in (y2, y3)]; s.loops(x, z, tr, y + 4, hi - 4); crown(x, z, tr, hi + 1); disk(x, z, tr - 1, hi + 1, hi + 3, WALL); spire(x, z, tr, hi + 4, int(tr * 2.2) + 3, ROOF, 'o', 1.4, s.rank // 7); s.flag(x, hi + int(tr * 2.2) + 7, z) if s.rank > 4 else None
        q = max(4, tr); x, z = c - r - q + 1, c + r + q - 1; x, z = c - r - 1, c + r + 1; hi = y3 + 7 + s.rank; disk(x, z, q, y - 3, hi, WALL); disk(x, z, q + 1, y - 1, y + 1, PLINTH, 'o', q); [disk(x, z, q + 1, v, v, TRIM, 'o', q - 1) for v in (y2, y3)]; s.loops(x, z, q, y + 6, hi - 4); disk(x, z, q - 1, y, hi - 1, AIR); x0, x1, z0, z1, dx, dz = region(x, z, q); N = hall; ang = np.floor((np.arctan2(dz, dx) / (2 * np.pi) + 1.25) % 1 * N).astype(int); ph = (a - int(.125 * N)) % N; rr = np.hypot(dx, dz); ring = (rr <= q - .7) & (rr > .4)
        for v in range(y, y3 + 1): k = ring & ((v - y - ph) % N == ang); T.M[x0:x1, v, z0:z1][k] = FLOOR; T.H[x0:x1, v, z0:z1][k] = 0
        for v in range(y, hi): put(x, v, z, BEAM)
        crown(x, z, q, hi + 1); disk(x, z, q - 1, hi + 1, hi + 3, WALL); spire(x, z, q, hi + 4, int(q * 2.2) + 3, ROOF, 'o', 1.4, s.rank // 7)
        for yy, (u, w) in ((y, (-1, 0)), (y2 + 1, (1, -1)), (y3 + 1, (1, -1))):                    # its doors: from the court, into the hall, on to the roof
            for i in np.arange(1.5, q + (2.5 if u < 0 else 6), .5):
                l = np.hypot(u, w)
                for v in range(3): [put(x + u / l * i + g * (-w / l), yy + v, z + w / l * i + g * (u / l), AIR, 0, (WALL, TRIM, PLINTH, GLASS, ROOF, SLIT, IRON, BEAM, STAKE)) for g in ((-.5, 0, .5) if u > 0 else (0,))]
                [put(x + u / l * i + g * (-w / l), yy - 1, z + w / l * i + g * (u / l), FLOOR, 0) for g in ((-.5, 0, .5) if u > 0 else (0,))] if i > q - 1.6 and u > 0 else None
        s.goals['keep roof'] = (c - r + 2, y3 + 1, c + r - 2); g = np.maximum(*np.abs(np.mgrid[:s.n, :s.n] - c)); s.busy |= g < r + tr + 4; s.road |= (g < r + tr + 4); s.top = top
    def loops(s, x, z, r, y0, y1):
        for y in range(y0, y1, 8):
            for i in range(8):
                th = i * np.pi / 4 + (y // 8 % 2) * np.pi / 8
                for v in range(3): put(x + np.cos(th) * r, y + v, z + np.sin(th) * r, SLIT)
    def turret(s, x, z, r, y, h): [disk(x, z, r - 3 + i, y - 3 + i, y - 3 + i, TRIM) for i in range(1, 3)]; disk(x, z, r, y, y + h, WALL); disk(x, z, r + 1, y + h, y + h, TRIM); [put(x + a * r, y + h - 3 - v, z + b * r, GLASS) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) for v in range(3)]; spire(x, z, r, y + h + 1, int(r * 3.2) + 3, ROOF, 'o', 1.0)
    # ------------------------------------------------------------------------------------------------ the ward
    def way(s, pts, w):                                                                            # a paved way through points, from the middle of the castle
        x, z = np.mgrid[:s.n, :s.n]
        for p, q in zip(pts, pts[1:]):
            d = np.array(q, float) - p; l = max(1e-6, d @ d); t = np.clip(((x - s.c - p[0]) * d[0] + (z - s.c - p[1]) * d[1]) / l, 0, 1); s.road |= np.hypot(x - s.c - p[0] - t * d[0], z - s.c - p[1] - t * d[1]) <= w
    def pave(s): 
        top = T.M[np.arange(s.n)[:, None], s.floor - 1, np.arange(s.n)[None]]; k = s.road & (top == SOD); x, z = np.nonzero(k); T.M[x, s.floor[x, z] - 1, z] = PATH; s.busy |= s.road
    def free(s, x, z, w, d): 
        x0, x1, z0, z1 = x - w, x + w + 1, z - d, z + d + 1
        return x0 > 0 and z0 > 0 and x1 < s.n and z1 < s.n and s.I[x1, z1] - s.I[x0, z1] - s.I[x1, z0] + s.I[x0, z0] == 0
    def sums(s, wild=False): e = np.zeros_like(s.busy) if wild else s.inside < 0; e |= s.floor != np.roll(s.floor, 1, 0); e |= s.floor != np.roll(s.floor, 1, 1); s.I = np.pad(np.cumsum(np.cumsum((s.busy | e).astype(np.int32), 0), 1), ((1, 0), (1, 0)))
    def spot(s, at, a, D, face=None, y=None, far=999):                                              # the free ground nearest to a place, for a building 2a+1 wide and D deep; it looks towards the nearest way
        s.sums(); best = None; x, z = np.mgrid[:s.n, :s.n]; q = np.hypot(x - s.c - at[0], z - s.c - at[1]); order = np.argsort(q, axis=None)
        for n in ([face] if face else [(0, -1), (0, 1), (1, 0), (-1, 0)] if at[0] ** 2 < at[1] ** 2 and at[1] > 0 else [(0, 1), (0, -1), (1, 0), (-1, 0)] if at[0] ** 2 < at[1] ** 2 else [(-1, 0) if at[0] > 0 else (1, 0), (0, -1), (0, 1)]):
            w, d = (a + 1, D // 2 + 2) if n[0] == 0 else (D // 2 + 2, a + 1); W, E = w, d; J = s.I; k = np.zeros((s.n, s.n), bool); k[W:s.n - W, E:s.n - E] = (J[2 * W + 1:, 2 * E + 1:] - J[:-2 * W - 1, 2 * E + 1:] - J[2 * W + 1:, :-2 * E - 1] + J[:-2 * W - 1, :-2 * E - 1]) == 0
            if y is not None: k &= s.floor == y
            if k.any():
                qq = np.where(k, q, 1e9); i = np.unravel_index(np.argmin(qq), qq.shape)
                if best is None or qq[i] < best[0] - 6: best = (qq[i], i, n, w, d)
        if best is None and face: return s.spot(at, a, D, None, y, far)
        if best is None or best[0] > far: return None
        _, (x, z), n, w, d = best; s.busy[x - w:x + w + 1, z - d:z + d + 1] = True; return Lot(s, x + n[0] * (D // 2), z + n[1] * (D // 2), n, int(s.floor[x, z]))
    def land_(s, z0):                                                                              # the field and the ranch, always in the same place: their near edge lies z0 behind the keep's middle
        L, R, D = FIELD[s.rank]; P, B = PEN[s.rank]; s.z0 = z0; c = s.c; s.x0 = ox = -AXIS[s.rank]; X = c + ox; Z = c + z0; a, b, d = X - L - 1, X + P + 1, max(D, B + 1); s.clear_ = (a, b, d)
        q = s.busy[a:b + 1, Z - 3:Z + d + 1]; assert not q.any(), ('something stands on the farm', s.rank, [(int(x) - L - 1, int(z) - 3) for x, z in np.argwhere(q)[[0, -1]]])
        box(a, b, s.G - 3, s.G - 1, Z - 3, Z + d, SOD); box(a, b, s.G, s.G + 8, Z - 3, Z + d, AIR); s.floor[a:b + 1, Z - 3:Z + d + 1] = s.G; s.busy[a - 1:b + 2, Z - 4:Z + d + 2] = True
        for u in range(-L - 1, R + 2):
            for q in range(-3, D + 1):
                k = plot(u, q) if -L <= u <= R and 0 <= q < D else 0; x, z = X + u, Z + q; put(x, s.G - 1, z, (PATH, WATER, SOIL)[k]); (put(x, s.G - 2, z, GLOW if k == 1 else PLINTH), put(x, s.G, z, (WHEAT, CARROT, POTATO)[((u + 4) // 9 + q // 9) % 3])) if k else None; put(x, s.G, z, AIR) if k == 1 else None; s.fields += k == 2
        for u in range(R + 2, P + 2): [put(X + u, s.G - 1, Z + q, PATH) for q in (-3, -2, -1)]
        for u in range(-5 - L // 9 * 9, R + 2, 9): (put(X + u, s.G, Z - 1, BEAM, POST), put(X + u, s.G + 1, Z - 1, LAMP)) if u >= -L - 1 and s.rank > 1 else None
        for u in range(7, P + 1):
            for q in range(B + 1):
                e = u in (7, P) or q in (0, B); (put(X + u, s.G, Z + q, BEAM, POST)) if e and not (q == 0 and u in (10, 11)) else None
                if u in (7, P) and q in (0, B): put(X + u, s.G + 1, Z + q, LAMP)
        [put(X + 8, s.G - 1, Z + q, WATER) for q in (2, 3, 4)]; [put(X + 8, s.G - 2, Z + q, PLINTH) for q in (2, 3, 4)]; put(X + 13, s.G, Z + 1, HAYS)          # a trough and some hay
        for k, u, q in SHEDS:
            if s.rank < k: continue
            for x in (0, 5): [put(X + u + x, s.G + v, Z + q + z, BEAM, 0) for v in range(3) for z in (0, 6)]
            for x in range(-1, 7):
                for z in range(-1, 8): put(X + u + x, s.G + 3 + min(x + 1, 6 - x), Z + q + z, ROOF)
            for x, z, h in ((1, 1, 2), (2, 1, 1), (4, 5, 1), (4, 1, 1)): [put(X + u + x, s.G + v, Z + q + z, HAYS) for v in range(h)]
        s.goals['fields'] = (X + R + 1, s.G, Z); s.goals['ranch'] = (X + 11, s.G, Z + 4)
    def trees(s, n, lo=4):
        s.sums(True); x, z = np.mgrid[:s.n, :s.n]; s.busy |= (np.abs(x - s.c) < 12 + s.rank) & (z < s.c) & (s.inside < 0); s.sums(True); q = np.argwhere(~s.busy & (s.land > 6)); s.r.shuffle(q); done = []
        for x, z in q:
            if len(done) >= n: break
            if s.free(x, z, 2, 2) and all(abs(x - a) + abs(z - b) > 8 for a, b in done): done.append((x, z)); s.tree(int(x), int(s.floor[x, z]), int(z))
    def tree(s, x, y, z):
        h = 5 + int(s.r.integers(4)); [put(x, y + i, z, BEAM) for i in range(h)]
        for u in range(-3, 4):
            for v in range(-3, 4):
                for w in range(-3, 4):
                    if (u * u + v * v * 1.3 + w * w) ** .5 + s.r.random() * .9 < 3.3: put(x + u, y + h + v, z + w, LEAVES, 0, (AIR,))
    def save(s, path):
        n = s.n; c = s.c; nm, g = names_of(s); np.savez_compressed(path, names=np.array(nm), grid=g, z0=s.z0, x0=s.x0, G=s.G); return nm, g
class Lot:                                                                                        # a building plot: u across the front, w back from the street, v up
    def __init__(b, s, x, z, n, y): b.s = s; b.o = (x, z); b.n = n; b.y = y; b.t = (-n[1], n[0])
    def at(b, u, v, w): return b.o[0] + b.t[0] * u - b.n[0] * w, b.y + v, b.o[1] + b.t[1] * u - b.n[1] * w
    def put(b, u, v, w, m, h=0, only=None): put(*b.at(u, v, w), m, h, only)
    def box(b, u0, u1, v0, v1, w0, w1, m, h=0): [b.put(u, v, w, m, h) for u in range(u0, u1 + 1) for v in range(v0, v1 + 1) for w in range(w0, w1 + 1)]
    def st(b, du, dw, under=False): return UP[(b.t[0] * du - b.n[0] * dw, b.t[1] * du - b.n[1] * dw)] + (4 if under else 0)
    def goal(b, k, u=0, w=-1): b.s.goals.setdefault(k, b.at(u, 0, w))
def house(b, a, D, h, stone=False, open_=False, chimney=True, roof=ROOF, steep=1):                    # timber-framed (or stone) house, its gable to the street
    fill = WALL if stone else PLAST; post = TRIM if stone else BEAM
    b.box(-a, a, -2, -1, 0, D - 1, PLINTH); b.box(-a + 1, a - 1, -1, -1, 1, D - 2, PLANK); b.box(-a, a, 0, h - 1, 0, D - 1, fill); b.box(-a, a, 0, 0, 0, D - 1, PLINTH); b.box(-a + 1, a - 1, 0, h - 1, 1, D - 2, AIR)
    for v in range(h):
        for u in range(-a, a + 1):
            for w in (0, D - 1):
                if abs(u) == a or (v == h - 1) or (v == 3 and h > 5) or (not stone and v > 0 and a > 3 and abs(u) == a // 2 + 1): b.put(u, v, w, post)
        for w in range(D):
            for u in (-a, a):
                if w in (0, D - 1) or w % 4 == 0 or v == h - 1 or (v == 3 and h > 5): b.put(u, v, w, post)
    for w in range(2, D - 1, 4): [b.put(u, 1 + v + q, w, GLASS, 0) for u in (-a, a) for v in (0,) + ((3,) if h > 6 else ()) for q in (0, 1)]
    if a > 2: [b.put(u, 1 + v, 0, GLASS) for u in (-a // 2, (a + 1) // 2) for v in ((0, 1) if not open_ else ()) if abs(u) > 1]
    for i in range(a + 2):                                                                        # the roof
        e = a + 1 - i
        for w in range(-1, D + 1):
            for q in (-1, 1): b.put(q * e, h - 1 + i, w, roof, b.st(-q, 0) if e else 0); (b.put(q * e, h - 2 + i, w, post, b.st(-q, 0, True)) if w in (-1, D) and i else None)
        if 0 < i: [b.put(u, h - 1 + i, w, fill if abs(u) != 0 or stone else post) for u in range(-e + 1, e) for w in (0, D - 1)]
    [b.put(0, h + a + 1 - 1, w, roof, SLAB) for w in range(-1, D + 1)]; b.put(0, h + 1, 0, GLASS); b.put(0, h + 2, 0, GLASS) if a > 3 else None
    if open_: b.box(-a + 1, a - 1, 0, min(3, h - 2), 0, 0, AIR); [b.put(u, 0, 0, FLOOR, SLAB) for u in ()]
    else: b.box(0, 0, 0, 1, 0, 0, AIR); [b.put(q, v, 0, post) for q in (-1, 1) for v in range(3)]; b.put(0, 2, 0, post); b.put(1, 2, -1, LAMP, LANT); b.put(1, 3, -1, post, SLABT)
    b.put(0, -1, 0, FLOOR); b.put(0, h - 2, D // 2, LAMP, LANT); b.put(0, h - 1, D // 2, BEAM)
    if chimney: [b.put(a - 1, v, D - 2, HEARTH if v == 0 else PLINTH) for v in range(0, h + a + 2)]
def smithy(b, big):
    a, D = (4, 9) if big else (2, 6); house(b, a, D, 5, open_=True); b.box(-a + 1, -a + 2, 0, 0, D - 2, D - 2, HEARTH); b.put(-a + 1, 1, D - 2, CORE); b.put(-1, 0, 2, SMITH); b.put(1, 0, 3, IRON); b.put(1, 0, 2, SMITH); b.put(a - 1, 0, 1, CASKS); b.goal('smithy')
def store(b, a, D, h): house(b, a, D, h, chimney=False); [b.put(q * (a - 1), v, w, CASKS) for q in (-1, 1) for w in range(1, D - 1) for v in range(1 + (w * 3 + q) % 3 // 2 + (h > 5)) if w % 4]; b.goal('storehouse')
def stable(b, a, D): house(b, a, D, 5, open_=True, chimney=False); [b.put(u, 0, w, BEAM, POST) for u in range(-a + 1, a) if u % 4 == 0 for w in range(2, D - 1)]; [b.put(u, 0, D - 2, HAYS) for u in range(-a + 1, a) if u % 4]; b.goal('stable')
def barracks(b, a, D): house(b, a, D, 7, stone=True); [(b.put(q * (a - 1), 0, w, RUG), b.put(q * (a - 1), 0, w + 1, BEDW)) for q in (-1, 1) for w in range(1, D - 3, 3)]; b.goal('barracks')
def notice(b): house(b, 3, 7, 5); b.box(-2, 2, 0, 0, 4, 4, PLANK); b.box(-3, -3, 0, 2, -1, -1, BEAM, POST); [b.put(u, v, 5, BOOKS) for u in (-2, -1, 1, 2) for v in range(3)]; b.goal('notice house')
def books(b): house(b, 5, 13, 8, stone=True); [b.put(q * u, v, w, BOOKS) for q in (-1, 1) for u in (4,) for w in range(1, 11) for v in range(5) if w % 4 != 2]; [b.put(q * 2, 0, w, BOOKS) for q in (-1, 1) for w in (4, 5, 8, 9)]; b.goal('library')
def chapel(b, a=4, D=17):
    house(b, a, D, 9, stone=True, chimney=False)
    for w in range(2, D - 1, 4): [b.put(u, v, w, GLASS) for u in (-a, a) for v in range(2, 7)]; [b.box(q * (a + 1), q * (a + 1), 0, 6, w + 2, w + 2, WALL) for q in (-1, 1)]
    b.box(-2, 2, 9, 16 + a, 0, 4, WALL); b.box(-1, 1, 13 + a - 2, 15 + a, 0, 4, AIR); b.box(-2, 2, 13 + a - 2, 15 + a, 1, 3, AIR); b.put(0, 14 + a, 2, GOLD); [b.box(-2 - 1 + i, 3 - i, 17 + a + i * 2, 18 + a + i * 2, -1 + i, 5 - i, ROOF) for i in range(4)]; b.box(-1, 1, 0, 0, D - 3, D - 2, TRIM); [b.box(q * 2, q * 2 + (q > 0) - (q < 0) * 0, 0, 0, w, w, PLANK, SLAB) for q in (-1, 1) for w in range(5, D - 4, 2)]; b.box(0, 0, -1, -1, 0, D - 3, RUG); b.goal('chapel')
def brewer(b):                                                                                    # the alchemist's round tower
    x, y, z = b.at(0, 0, 4); disk(x, z, 4, y - 2, y + 12, WALL); disk(x, z, 3, y, y + 10, AIR); disk(x, z, 5, y - 1, y - 1, PLINTH); disk(x, z, 5, y + 6, y + 6, TRIM, 'o', 3); disk(x, z, 3, y + 6, y + 6, PLANK, 'o', 1); disk(x, z, 5, y + 13, y + 13, TRIM); spire(x, z, 4.4, y + 14, 12, ROOF); [[b.put(u, v, w, GLASS) for v in (3, 4, 8, 9, 10)] for u, w in ((4, 4), (-4, 4), (0, 0), (0, 8))]; b.box(0, 0, 0, 1, -1, 1, AIR); b.put(0, -1, 0, FLOOR); b.put(-2, 0, 5, HEARTH); b.put(2, 0, 5, CASKS); b.put(0, 5, 4, LAMP, LANT); b.put(1, 2, -1, LAMP, LANT); b.goal('alchemist')
def shop(b):                                                                                       # what a lord may put on an empty lot, all 7 wide and 8 deep: a shop with its counter to the street under a striped awning
    house(b, 3, 7, 5, chimney=False); b.box(-2, 2, 0, 2, 0, 0, AIR); b.box(-2, 0, 0, 0, 0, 0, PLANK); b.box(-3, 3, 3, 3, -1, -1, STRIPE, SLAB); [b.put(u, 3, -1, BEDW, SLAB) for u in (-2, 0, 2)]
    [b.put(u, v, 5, (CASKS, BOOKS, GOODS)[(u + v) % 3]) for u in range(-2, 3) for v in range(2)]; b.put(2, 0, 2, CASKS); b.put(2, 1, 2, LAMP)
def bank(b):                                                                                       # stone, pillars before the door, and the gold behind bars
    house(b, 3, 8, 6, stone=True, chimney=False); b.box(-1, 1, 0, 2, 0, 0, AIR); [b.box(q * 2, q * 2, 0, 4, 0, 0, TRIM) for q in (-1, 1)]; b.box(-3, 3, 5, 5, 0, 0, TRIM); b.put(0, 5, 0, GOLD); b.box(-1, 1, -1, -1, 1, 6, RUG)
    b.box(-2, 2, 0, 3, 5, 5, IRON, PANX if b.n[0] == 0 else PANZ); [b.put(u, 0, 6, GOLD) for u in (-2, -1, 1, 2)]; b.put(-1, 1, 6, GOLD); [b.put(q * 2, 0, 2, LAMP) for q in (-1, 1)]
def grocer(b):                                                                                     # open to the street, sacks and harvest piled up
    house(b, 3, 7, 5, open_=True, chimney=False); b.box(-2, 2, 0, 2, 0, 0, AIR); [b.put(u, 0, 4 + (u % 2), HAYS) for u in (-2, -1, 1, 2)]; b.put(-2, 1, 5, HAYS); [b.put(u, 0, 1, GOODS) for u in (-2, 2)]; [b.put(u, 0, 2, CASKS) for u in (-2, 2)]; b.put(2, 1, 2, LAMP)
def drover(b):                                                                                     # the beast dealer: a barn with a rail across the front
    house(b, 3, 8, 6, open_=True, chimney=False); b.box(-2, 2, 0, 3, 0, 0, AIR); [b.put(u, 0, 0, BEAM, POST) for u in (-2, 2)]; [b.put(u, 0, 5, BEAM, POST) for u in (-2, -1, 1, 2)]; [b.put(u, 0, 6, HAYS) for u in range(-2, 3)]; b.put(-2, 1, 6, HAYS); b.put(2, 0, 2, CASKS); b.put(2, 1, 2, LAMP)
def lot_(b): b.box(-3, 3, -1, -1, 0, 7, PATH); [b.put(u, -1, w, PLINTH) for u in range(-3, 4) for w in range(8) if abs(u) == 3 or w in (0, 7)]; [b.put(u, 0, w, BEAM, POST) for u in (-3, 3) for w in (0, 7)]
SHOPS = {'empty': lot_, 'shop': shop, 'bank': bank, 'grocer': grocer, 'drover': drover}
def lots(s, n, at, y=None):                                                                        # empty lots, for the lord to build on
    for i in range(n):
        b = s.spot(at[i % len(at)], 3, 8, y=y or s.G, far=70)
        if not b: print('  no room for a lot', i, at[i % len(at)]); continue
        lot_(b); b.goal(f'lot {len(s.lots)}'); s.lots.append((*b.at(0, 0, 0), *b.n))
def stall(b, k=0):
    for u in range(-2, 3):
        for w in range(0, 4): b.put(u, 3 + (w > 0), w, STRIPE if u % 2 else PALE if False else BEDW, SLAB if w % 2 else 0)
    [b.put(u, v, w, BEAM, POST) for u in (-2, 2) for w in (0, 3) for v in range(3 + (w > 0))]; [b.put(u, 0, 1, (CASKS, GOODS, HAYS)[(u + k) % 3]) for u in range(-2, 3)]; b.goal('market', 0, -1)
def yard(b, a, D):                                                                                 # drill yard: straw men and butts
    b.box(-a, a, -1, -1, 0, D - 1, SANDY); [b.put(u, 0, w, BEAM, POST) for u in range(-a, a + 1) for w in range(D) if (abs(u) == a or w in (0, D - 1)) and not (w == 0 and abs(u) < 2)]
    for u in range(-a + 3, a - 1, 4): b.put(u, 0, D - 4, BEAM, POST); b.put(u, 1, D - 4, HAYS); b.put(u, 2, D - 4, GOODS); [b.put(u + q, 1, D - 4, BEAM, POST) for q in (-1, 1)]
    for u in range(-a + 2, a - 1, 5): b.put(u, 0, D - 2, HAYS); b.put(u, 1, D - 2, MARK)
    b.goal('drill yard', 0, 1)
def waystone(b, R=4): x, y, z = b.at(0, 0, R); disk(x, z, R, y - 1, y - 1, FLOOR); disk(x, z, R - 2, y - 1, y - 1, GOLD, 'o', R - 3); [[put(x + np.cos(t) * R, y + v, z + np.sin(t) * R, TRIM if v < 3 else LAMP) for v in range(4)] for t in np.arange(6) * np.pi / 3 + .52]; [put(x, y + v, z, TRIM if v < 2 else GLOW) for v in range(3)]; b.goal('waystone', 0, 1)
def garden(b):                                                                                    # box hedges round a fountain
    for u in range(-5, 6):
        for w in range(11): b.put(u, -1, w, FLOOR if u == 0 or w == 5 or max(abs(u), abs(w - 5)) == 5 else SOD); (b.put(u, 0, w, LEAVES) if max(abs(u), abs(w - 5)) == 4 and u and w != 5 else None)
    x, y, z = b.at(0, 0, 5); disk(x, z, 2, y - 1, y, TRIM, '8', 1); disk(x, z, 1, y - 1, y, WATER, 's'); [put(x, y + v, z, TRIM if v < 3 else GLOW, POST if v < 3 else 0) for v in range(4)]; b.goal('garden')
def well(b): x, y, z = b.at(0, 0, 2); disk(x, z, 2, y - 1, y, PLINTH, 's', 1); disk(x, z, 1, y - 1, y - 1, WATER, 's'); [put(x + i * 2, y + v, z, BEAM, POST) for i in (-1, 1) for v in (1, 2)]; disk(x, z, 2, y + 3, y + 3, ROOF, 's'); disk(x, z, 1, y + 4, y + 4, ROOF, 's'); b.goal('well')
def mill(b):
    x, y, z = b.at(0, 0, 5); [disk(x, z, 4.6 - v * .12, y + v, y + v, WALL if v < 5 else PLAST) for v in range(-2, 15)]; [disk(x, z, 3.4 - v * .1, y + v, y + v, AIR) for v in range(0, 14)]; disk(x, z, 5, y + 5, y + 5, BEAM, 'o', 3); spire(x, z, 3.6, y + 15, 7, ROOF); b.box(0, 0, 0, 1, 0, 2, AIR); b.put(0, -1, 0, FLOOR); b.put(1, 0, 6, CASKS); b.put(-1, 0, 6, HAYS)
    for i in range(-9, 10):                                                                       # the sails
        for k in (0, 1): u, v = (i, 0) if k == 0 else (0, i); u, v = int(round((u - v) * .7071)), int(round((u + v) * .7071)); b.put(u, 12 + v, 0, BEAM); [b.put(u + g[0], 12 + v + g[1], 0, BEDW, pan(Face(0, 0, 0, b.n))) for g in (((1, 0) if k == 0 else (0, 1)), ((2, 0) if k == 0 else (0, 2))) if abs(i) > 2]
    b.put(0, 12, 1, BEAM); b.put(0, 12, 2, BEAM); b.goal('mill')
def ring(b, R):                                                                                   # a duelling ring with raised seats
    x, y, z = b.at(0, 0, R + 1); disk(x, z, R, y - 1, y - 1, PLINTH); [disk(x, z, R, y, y + i, WALL if i % 2 else TRIM, 'o', R - 4 + i) for i in range(3, -1, -1)]; disk(x, z, R - 5, y - 1, y - 1, SANDY); disk(x, z, R - 4.4, y, y, TRIM, 'o', R - 5.4); disk(x, z, R - 5.4, y, y + 4, AIR)
    for q in (0, 2 * R): b.box(-1, 1, 0, 5, q + (0 if q else 0) - (2 if q else 0), q + (6 if q == 0 else 3), AIR); b.box(-1, 1, 0, 0, 5 if q == 0 else q - 3, 5 if q == 0 else q - 3, AIR)
    b.box(-1, 1, 0, 0, 2 * R - 4, 2 * R + 2, AIR); [[put(x + np.cos(t) * R, y + v, z + np.sin(t) * R, BEAM if v < 7 else LAMP) for v in range(8)] for t in np.arange(8) * np.pi / 4 + .39]; b.goal('duel ring', 0, R + 1)
def fits(f):
    def g(b, *a): return f(b, *a) if b else print('  no room for', f.__name__)
    return g
smithy, store, stable, barracks, notice, books, chapel, brewer, stall, yard, waystone, well, mill, ring, garden = map(fits, (smithy, store, stable, barracks, notice, books, chapel, brewer, stall, yard, waystone, well, mill, ring, garden))
# ------------------------------------------------------------------------------------------------ stuffs: each title has its own stone and roof
SB, CB, DB = ('stone_bricks', 'stone_brick_stairs', 'stone_brick_slab', 'stone_brick_wall'), ('cobblestone', 'cobblestone_stairs', 'cobblestone_slab', 'cobblestone_wall'), ('deepslate_bricks', 'deepslate_brick_stairs', 'deepslate_brick_slab', 'deepslate_brick_wall')
AN, PDI, SPR, DOK = ('polished_andesite', 'polished_andesite_stairs', 'polished_andesite_slab', 'andesite_wall'), ('polished_diorite', 'polished_diorite_stairs', 'polished_diorite_slab', 'diorite_wall'), ('spruce_planks', 'spruce_stairs', 'spruce_slab', 'spruce_fence'), ('dark_oak_planks', 'dark_oak_stairs', 'dark_oak_slab', 'dark_oak_fence')
GREY = [SB, ('andesite', 'r', 0, .10), ('cracked_stone_bricks', 'r', .10, .18), ('mossy_stone_bricks', 'w', .74, 1), ('stone', 'n', .60, .72)]
ROOFS = {1: [SPR, ('stripped_spruce_log', 'r', 0, .15)], 2: [DOK, ('spruce_planks', 'r', 0, .12)], 3: [('deepslate_tiles', 'deepslate_tile_stairs', 'deepslate_tile_slab', 'deepslate_tile_wall'), ('polished_deepslate', 'r', 0, .2)], 4: [('bricks', 'brick_stairs', 'brick_slab', 'brick_wall'), ('brown_terracotta', 'r', 0, .25), ('granite', 'r', .25, .33)],
         5: [('nether_bricks', 'nether_brick_stairs', 'nether_brick_slab', 'nether_brick_wall'), ('red_nether_bricks', 'n', .5, 1), ('polished_blackstone_bricks', 'r', 0, .12)], 6: [('dark_prismarine', 'dark_prismarine_stairs', 'dark_prismarine_slab', 0), ('deepslate_tiles', 'r', 0, .16)], 7: [('deepslate_tiles', 'deepslate_tile_stairs', 'deepslate_tile_slab', 'deepslate_tile_wall'), ('polished_blackstone_bricks', 'r', 0, .25)]}
WALLS = {1: [CB, ('mossy_cobblestone', 'n', 0, .35), ('andesite', 'r', 0, .2)], 2: [CB, ('stone', 'r', 0, .18), ('andesite', 'n', .5, 1), ('mossy_cobblestone', 'w', .7, 1)], 3: GREY, 4: [SB, ('stone', 'r', 0, .12), ('andesite', 'n', .55, 1), ('mossy_stone_bricks', 'w', .74, 1)], 5: [('stone_bricks', 'stone_brick_stairs', 'stone_brick_slab', 'stone_brick_wall'), ('tuff_bricks', 'n', .5, 1), ('polished_andesite', 'r', 0, .14), ('mossy_stone_bricks', 'w', .78, 1)],
         6: [PDI, ('calcite', 'n', .5, 1), ('stone_bricks', 'w', .62, 1), ('smooth_stone', 'r', 0, .16)], 7: [('quartz_bricks', 'quartz_stairs', 'quartz_slab', 'diorite_wall'), ('calcite', 'n', .52, 1), ('polished_diorite', 'r', 0, .18), ('stone_bricks', 'w', .74, 1)]}
def names_of(s):
    k = s.rank; P.PAL = {ROCK: ['stone', ('andesite', 'n', 0, .35), ('tuff', 'n', .62, 1), ('mossy_cobblestone', 'r', .95, 1)], SOD: ['grass_block', ('moss_block', 'n', .66, 1)], WALL: WALLS[k], ROOF: ROOFS[k], TRIM: [CB if k == 1 else AN if k < 6 else SB if k == 6 else PDI], PLINTH: [CB if k < 3 else SB, ('mossy_cobblestone' if k < 3 else 'mossy_stone_bricks', 'n', 0, .32), ('cobblestone', 'r', 0, .2)],
        GOLD: [('raw_gold_block' if k > 3 else 'cut_copper', 0, 0, 'iron_chain')], SEAM: ROOFS[k], FLOOR: [AN if k > 3 else CB, ('stone_bricks', 'n', .5, 1), ('gravel' if k < 3 else 'smooth_stone', 'r', 0, .2)], GLASS: ['yellow_stained_glass', ('orange_stained_glass', 'n', 0, .2)], WOOD: ['spruce_log'], LAMP: ['lantern'], PALE: ['white_wool'], CHAIN: ['iron_chain'], IRON: ['iron_bars'], CLOTH: ['red_wool'], WATER: ['water'], GLOW: ['ochre_froglight'],
        PATH: ['gravel', ('coarse_dirt', 'n', 0, .5), ('dirt', 'r', 0, .2)] if k < 3 else ['cobblestone', ('gravel', 'n', 0, .4), ('andesite', 'r', 0, .3)] if k < 5 else ['polished_andesite', ('stone_bricks', 'n', .5, 1), ('smooth_stone', 'r', 0, .15)], SOIL: ['farmland'], WHEAT: ['wheat'], CARROT: ['carrots'], POTATO: ['potatoes'], HAYS: ['hay_block'], PLAST: ['white_terracotta', ('calcite', 'n', .5, 1)] if k > 2 else ['packed_mud', ('mud_bricks', 'n', .55, 1)],
        BEAM: [('dark_oak_log' if k > 1 else 'spruce_log', 'dark_oak_stairs', 0, 'dark_oak_fence')], PLANK: [SPR], STRIPE: [('red_wool', 0, 0, 0)], CASKS: ['barrel'], HEARTH: ['furnace'], BOOKS: ['bookshelf'], SANDY: ['sand', ('coarse_dirt', 'n', .55, 1)], MARK: ['target'], WHEART: ['orange_stained_glass'], MHEART: ['red_stained_glass'], CORE: ['shroomlight'], BEDW: ['white_wool'], SMITH: ['smithing_table'], LEAVES: ['azalea_leaves', ('dark_oak_leaves', 'n', .5, 1)], GOODS: ['melon', ('pumpkin', 'r', 0, .5)],
        STAKE: [('spruce_log', 0, 0, 'spruce_fence'), ('stripped_spruce_log', 'r', 0, .18)], RUG: ['red_wool'], SLIT: ['polished_blackstone']}
    P.PAL[SEAM] = P.PAL[GOLD] if k == 7 else P.PAL[ROOF]; P.wear = lambda i, n: np.clip(1 - np.abs(i[1] - s.G) / 14., 0, 1) * .55 + n * .5; return P.resolve(T.M, T.H)
def finish(s, out):
    for d, t, y1 in s.walks:
        if s.rank == 1: continue
        k = np.abs(d + .2) <= max(1, t - 1.2)
        for v in range(3): q = k & np.isin(T.M[:, y1 + v], (WALL, TRIM, PLINTH, ROOF, SLIT, GLASS, STAKE, BEAM)); T.M[:, y1 + v][q] = AIR; T.H[:, y1 + v][q] = 0
        T.M[:, y1 - 1][k & (T.M[:, y1 - 1] == AIR)] = FLOOR
    s.trees(5 * s.rank); nm, g = s.save(f'{out}/keep{s.rank}.npz'); s.gate_z = int(np.argmax(g[s.c, s.G - 1] > 0)) + 4; start = (s.c, s.G, s.gate_z); bars = [i for i, v in enumerate(nm) if v.startswith('iron_bars')]; f, w, ah = s.gates[0]; shut = walk.flood(nm, g, start); print(f'keep {s.rank}: grid {g.shape}, wall {2 * s.half} across, {s.fields} furrows, {len(s.lots)} lots, top {s.top - s.G}, {int((g > 0).sum())} blocks')
    c = tuple(int(round(v)) for v in s.goals['main heart']); near = [p for p in shut if abs(p[0] - s.c) < 14 and abs(p[2] - s.c) < 14 and s.rank > 1 or s.floor[p[0], p[2]] > s.G]; inside, _ = field(s.poly, s.n, s.c); leak = [p for p in shut if inside[p[0], p[2]] > 6 and p[1] < s.G + 30]; print('  shut gate:', 'held' if not leak else f'LEAK {len(leak)} e.g. {leak[0]}')
    import json; cells = [tuple(int(round(q)) for q in f.at(u, v, -2)) for v in range(ah + 1) for u in range(-w, w + 1) if inside_arch(u, v, w, ah)]
    np.savez_compressed(f'{out}/keep{s.rank}.npz', names=np.array(nm), grid=g, z0=s.z0, x0=s.x0, G=s.G, bars=np.array(cells), gate=np.array([s.c, s.G, s.gate_z]), lots=np.array(s.lots), hearts=np.array(s.hearts, int), goals=json.dumps({k: [float(q) for q in v] for k, v in s.goals.items()}))
    for p in cells: g[p] = 0
    print('  past the heart:', 'open' if tuple(int(round(q)) for q in s.goals['main heart']) in (lambda t: {tuple(q) for q in t})(walk.flood(nm, g, start)) else 'BLOCKED')
    hx, _, hz = f.at(0, 0, 2); e = 5; box_ = g[int(hx) - w:int(hx) + w + 1, s.G:s.G + ah, int(hz) - e:int(hz) + e + 1]; box_[np.isin(box_, [i for i, v in enumerate(nm) if v.split('|')[0] in ('orange_stained_glass', 'shroomlight')])] = 0
    walk.report(walk.flood(nm, g, start), s.goals)
# ------------------------------------------------------------------------------------------------ the seven
def begin(rank, half, margin, top, poly, wh, t, moat=0, front=26):
    s = Castle(rank, half + margin, top, rank * 7); s.poly = poly; s.half = half; s.island(poly, 9 + (moat + 5 if moat else 0), front)
    if moat: s.moat(poly, t + 4, moat)
    s.inside, _ = field(poly, s.n, s.c); s.gate_z = 6; return s
def outer(s, z, w, ah, r, H, heart, moat, wood=False):                                              # the front gate, the road to it, and a bridge if there is a moat
    k = np.abs(np.arange(s.n) - s.c) <= w; inn, f = s.gate(0, z, (0, -1), s.G, w, ah, r, H, heart, 0, wood); zz = z + s.c - max(5, r + 1)
    if moat:
        a, b = zz - moat - 8, zz + 2
        for q in range(a, b): box(s.c - w - 1, s.c + w + 1, s.G - 1, s.G - 1, q, q, PLANK); [put(s.c + e * (w + 1), s.G - 1, q, BEAM) for e in (-1, 1)]; [put(s.c + e * (w + 1), s.G + (0 if (q - a) % 4 else 0), q, BEAM, POST) for e in (-1, 1)]; box(s.c - w - 1, s.c + w + 1, s.G - 2, s.G - 2, q, q, BEAM) if (q - a) % 4 == 0 else None
        for e in (-1, 1): [put(s.c + e * (w + 1), s.G + 1 + i, zz - i - 0, CHAIN, POST) for i in range(min(moat, 10))] if False else None
    s.way([(0, -s.c), (0, z)], w + 1); return inn
def one():
    p = back(ngon(36, 8, .5, 1.06, 1.0), 1.18); s = begin(1, 37, 34, 60, p, 6, 1); z = -round(36 * np.cos(np.pi / 8)); d, a = s.wall(p, s.G, 6, 1, wood=True)
    for x, w in (p[2], p[3], p[4], p[5]): s.tower(x, w, 2, s.G, 8, 's', wood=True, tall=2.4)
    inn = outer(s, z, 2, 5, 2, 7, 1, 0, True)
    yk = s.G + 4; x, w = np.mgrid[:s.n, :s.n]; q = np.hypot(x - s.c, w - s.c) + (noise((s.n, s.n), (6, 6), 3) - .5) * 2                    # the keep stands on a mound
    for i in range(4): T.M[:, s.G + i][q < 17.4 - i * 1.2] = SOD
    s.floor[q < 13.5] = yk; s.busy |= q < 18
    for i in range(5): box(s.c - 2, s.c + 2, s.G, s.G + i - 1, s.c - 18 + i, s.c - 18 + i, FLOOR) if i else None; box(s.c - 2, s.c + 2, s.G + i, s.G + i + 4, s.c - 18 + i, s.c - 18 + i, AIR)
    box(s.c - 2, s.c + 2, yk - 1, yk - 1, s.c - 14, s.c - 6, FLOOR); s.keep(yk, 5, 8, 7, [(1, 4)], 2); s.land_(24); s.way([(0, z), (0, -17)], 2); s.pave(); lots(s, 1, [(20, -14)])
    smithy(s.spot((-15, -15), 2, 6, (1, 0)), 0); store(s.spot((16, -15), 2, 6, (-1, 0)), 2, 6, 4); waystone(s.spot((20, 4), 2, 5), 2); (lambda b: (yard(b, 3, 6)) if b else None)(s.spot((-20, 2), 3, 6, (1, 0)))
    return s
def two():
    p = [(-24, -36), (24, -36), (47, -16), (47, 26), (22, 39), (-22, 39), (-47, 26), (-47, -16)]; p = back(p, 1.18); s = begin(2, 47, 30, 74, p, 10, 2); d, a = s.wall(p, s.G, 10, 2)
    for x, w in p: s.tower(x, w, 4, s.G, 13, 's', hoard=True, tall=2.2)
    s.up((d, a), 47, -7, 10, 2); outer(s, -36, 2, 7, 4, 12, 2, 0); s.keep(s.G, 8, 10, 9, [(2, 6)], 3); s.land_(19); s.way([(0, -36), (0, 0)], 3); s.way([(-24, 0), (24, 0)], 1); s.pave()
    smithy(s.spot((-22, -14), 4, 9, (1, 0)), 1); store(s.spot((22, -14), 3, 8, (-1, 0)), 3, 8, 5); notice(s.spot((12, -21), 3, 7)); waystone(s.spot((-11, -20), 3, 7), 3); yard(s.spot((-24, 9), 4, 9, (1, 0)), 4, 9); stable(s.spot((24, 10), 4, 7, (-1, 0)), 4, 7); well(s.spot((13, 16), 2, 5)); lots(s, 2, [(22, -14), (-14, -18)]); return s
def three():
    p = [(-48, -44), (48, -44), (48, 62), (-48, 62)]; s = begin(3, 48, 46, 92, p, 12, 2, 7); d, a = s.wall(p, s.G, 12, 2)
    for x, w in p: s.tower(x, w, 7, s.G, 19, tall=1.7)
    for x, w in ((48, 1), (-48, 1), (0, 62)): s.tower(x, w, 5, s.G, 15, tall=1.7)
    s.up((d, a), 48, -28, 12, 2); outer(s, -44, 3, 9, 6, 16, 2, 7); s.keep(s.G, 10, 12, 10, [(3, 8)], 4, 1); s.land_(24); s.way([(0, -44), (0, 0)], 3); s.way([(-32, 0), (32, 0)], 2); s.pave()
    smithy(s.spot((-28, -18), 4, 9, (1, 0)), 1); store(s.spot((29, -22), 4, 11, (-1, 0)), 4, 11, 7); notice(s.spot((13, -27), 3, 7, (-1, 0))); waystone(s.spot((-12, -26), 4, 9)); yard(s.spot((-29, 11), 6, 11, (1, 0)), 6, 11); stable(s.spot((30, -6), 5, 8, (-1, 0)), 5, 8); barracks(s.spot((-28, -30), 4, 12, (0, 1)), 4, 12); [stall(s.spot((14, -14 - 6 * i), 2, 5, (-1, 0)), i) for i in range(2)]; well(s.spot((18, 6), 2, 5)); mill(s.spot((31, 14), 5, 10, (-1, 0))); lots(s, 4, [(29, -22), (-14, -34), (29, -34)]); return s
def four():
    p = [(-29, -58), (29, -58), (60, -29), (60, 31), (31, 60), (-31, 60), (-60, 31), (-60, -29)]; p = rear(p, [(60, 58), (41, 85)]); s = begin(4, 60, 58, 108, p, 14, 3, 8, 34); d, a = s.wall(p, s.G, 14, 3)
    for x, w in p: s.tower(x, w, 7, s.G, 21, tall=1.8)
    for x, w in ((60, 1), (-60, 1), (0, 85)): s.tower(x, w, 5, s.G, 17, '8', tall=1.7)
    s.up((d, a), 60, -20, 14, 3); inn = outer(s, -58, 3, 10, 7, 20, 3, 8)
    for q in (-1, 1): s.tower(q * 10, -85, 4, s.G, 12, tall=1.8)
    s.keep(s.G, 12, 14, 12, [(3, 9), (3, 7)], 5, 1); s.land_(25); s.way([(0, -58), (0, 0)], 4); s.way([(-42, 0), (42, 0)], 2); s.way([(0, 0), (0, 42)], 2); s.pave()
    chapel(s.spot((30, -28), 5, 17, (0, 1))); barracks(s.spot((-34, -22), 5, 15, (1, 0)), 5, 15); smithy(s.spot((-20, -36), 4, 9, (1, 0)), 1); notice(s.spot((14, -40), 3, 7, (-1, 0))); store(s.spot((38, -10), 5, 13, (-1, 0)), 5, 13, 7); waystone(s.spot((-12, -22), 4, 9)); yard(s.spot((-38, 12), 7, 13, (1, 0)), 7, 13); stable(s.spot((40, 8), 6, 9, (-1, 0)), 6, 9); brewer(s.spot((22, 10), 4, 9, (0, -1))); [stall(s.spot((13, -16 - 6 * i), 2, 5, (-1, 0)), i) for i in range(4)]; well(s.spot((-20, 12), 2, 5)); mill(s.spot((40, 26), 5, 10, (-1, 0))); lots(s, 6, [(38, -10), (20, -34), (-34, -4)]); return s
def five():
    p = [(-46, -88), (46, -88), (90, -46), (90, 50), (50, 92), (-50, 92), (-90, 50), (-90, -46)]; p = rear(p, [(90, 84), (67, 131)]); i = [(-48, -46), (48, -46), (48, 48), (-48, 48)]; s = begin(5, 90, 70, 124, p, 15, 3, 9, 34); d, a = s.wall(p, s.G, 15, 3)
    for x, w in p: s.tower(x, w, 8, s.G, 23, tall=1.8)
    for x, w in ((90, 2), (-90, 2), (0, 131), (68, -67), (-68, -67), (80, 104), (-80, 104)): s.tower(x, w, 5, s.G, 18, '8', tall=1.8)
    s.up((d, a), 90, -30, 15, 3); outer(s, -88, 4, 12, 7, 23, 3, 9); y = s.G + 6; s.raise_(i, y); e, b = s.wall(i, s.G, 20, 2, y)
    for x, w in i: s.tower(x, w, 6, s.G, 30, tall=1.9)
    s.wallstair(e, b, 60, y, s.G + 20, 2); s.gate(48, 0, (1, 0), s.G, 3, 9, 5, 24, 0, 6)
    s.keep(y, 13, 15, 13, [(3, 10), (3, 9)], 5, 1); s.land_(60); s.way([(0, -88), (0, -57), (58, -57), (59, 0), (48, 0)], 3); s.way([(0, -57), (-57, -57), (-57, 0)], 2); s.pave()
    barracks(s.spot((-26, -52), 5, 17, (1, 0)), 5, 17); smithy(s.spot((-16, -58), 4, 9, (1, 0)), 1); notice(s.spot((14, -57), 3, 7, (-1, 0))); store(s.spot((36, -52), 5, 13), 5, 13, 7); stable(s.spot((59, -18), 7, 9, (-1, 0)), 7, 9); [stall(s.spot((16 + 6 * k, -41), 2, 5, (0, -1)), k) for k in range(4)]; yard(s.spot((-59, -8), 8, 13, (1, 0)), 8, 13); mill(s.spot((-60, 20), 5, 10, (1, 0))); well(s.spot((-44, -36), 2, 5))
    chapel(s.spot((-24, -8), 4, 17, y=y)); brewer(s.spot((20, 22), 4, 9, (0, -1), y)); waystone(s.spot((20, -22), 4, 9, (0, 1), y)); books(s.spot((-34, 34), 5, 13, None, y)); garden(s.spot((30, -30), 5, 11, None, y)); lots(s, 6, [(36, -58), (-40, -64), (60, -40), (-60, -36)]); lots(s, 4, [(32, 32), (0, 36)], y); return s
def six():
    p = rear(ngon(118, 12, .5, 1.02, 1.0), [(118, 62), (105, 158), (42, 190)]); i = [(-58, -56), (58, -56), (58, 58), (-58, 58)]; j = ngon(42, 8, .5); s = begin(6, 118, 104, 150, p, 16, 3, 9, 36); z = -round(118 * np.cos(np.pi / 12)); d, a = s.wall(p, s.G, 16, 3)
    for k, (x, w) in enumerate(p): s.tower(x, w, 8 if k % 2 else 6, s.G, 26 if k % 2 else 22, 'o' if k % 2 else '8', tall=1.9)
    s.up((d, a), 116, -20, 16, 3); outer(s, z, 4, 13, 8, 26, 4, 9); y = s.G + 6; s.raise_(i, y); e, b = s.wall(i, s.G, 20, 2, y); y2 = y + 6; s.raise_(j, y2); g, h = s.wall(j, y, 18, 2, y2)
    for x, w in i: s.tower(x, w, 7, s.G, 31, tall=2.0)
    for x, w in ((0, 58), (-58, 0)): s.tower(x, w, 5, s.G, 26, '8', tall=1.9)
    for x, w in j: s.tower(x, w, 4, y, 25, tall=2.2)
    s.wallstair(e, b, 30, y, s.G + 20, 2); s.gate(58, 0, (1, 0), s.G, 3, 10, 6, 25, 0, 6); s.gate(0, -39, (0, -1), y, 3, 9, 4, 22, 0, 6)
    s.keep(y2, 14, 16, 14, [(3, 11), (3, 10)], 5, 1); s.land_(73); s.way([(0, z), (0, -69), (69, -68), (70, 0), (58, 0)], 4); s.way([(0, -69), (-68, -68), (-68, 0)], 2); s.way([(47, 0), (46, -30), (30, -46), (0, -46)], 2); s.pave()
    barracks(s.spot((-26, -72), 5, 17), 5, 17); smithy(s.spot((14, -70), 4, 9, (-1, 0)), 1); notice(s.spot((-13, -68), 3, 7, (1, 0))); store(s.spot((42, -62), 5, 15), 5, 15, 8); stable(s.spot((74, -14), 8, 9, (-1, 0)), 8, 9); [stall(s.spot((14 + 6 * k, -53), 2, 5, (0, -1)), k) for k in range(5)]; yard(s.spot((-72, -16), 9, 13, (1, 0)), 9, 13); ring(s.spot((-54, -38), 10, 23, (1, 0)), 10); mill(s.spot((72, 20), 5, 10, (-1, 0))); mill(s.spot((-72, 24), 5, 10, (1, 0))); well(s.spot((52, -30), 2, 5))
    chapel(s.spot((-38, -4), 4, 17, y=y)); books(s.spot((-32, 34), 5, 13, y=y)); brewer(s.spot((38, 22), 4, 9, (0, -1), y)); waystone(s.spot((36, -36), 4, 9, None, y)); garden(s.spot((-36, -36), 5, 11, None, y)); lots(s, 10, [(42, -70), (-40, -78), (50, -84)]); lots(s, 4, [(-50, 10), (40, 30)], y); return s
def seven():
    p = [(-40, -140), (40, -140), (84, -120), (124, -82), (140, -34), (140, 38), (122, 88), (84, 124), (38, 140), (-38, 140), (-84, 124), (-122, 88), (-140, 38), (-140, -34), (-124, -82), (-84, -120)]; p = rear(p, [(140, 84), (135, 172), (112, 222), (46, 246)]); i = [(-40, -72), (40, -72), (74, -38), (74, 40), (40, 74), (-40, 74), (-74, 40), (-74, -38)]; j = ngon(45, 8, .5)
    s = begin(7, 140, 130, 200, p, 18, 4, 10, 38); d, a = s.wall(p, s.G, 18, 4)
    for k, (x, w) in enumerate(p): s.tower(x, w, 9 if k % 2 else 7, s.G, 30 if k % 2 else 25, tall=2.1)
    s.up((d, a), 140, -20, 18, 4); outer(s, -140, 5, 16, 9, 31, 4, 10); y = s.G + 7; s.raise_(i, y); e, b = s.wall(i, s.G, 23, 3, y); y2 = y + 8; s.raise_(j, y2); g, h = s.wall(j, y, 21, 2, y2)
    for q in (-1, 1): s.tower(q * 14, -172, 5, s.G, 17, tall=2.2)
    for k, (x, w) in enumerate(i): s.tower(x, w, 7, s.G, 36, tall=2.2)
    for x, w in j: s.tower(x, w, 5, y, 32, tall=2.5)
    s.wallstair(e, b, 20, y, s.G + 23, 3); s.gate(74, 0, (1, 0), s.G, 4, 12, 7, 30, 0, 7); s.gate(-42, 0, (-1, 0), y, 3, 11, 5, 26, 0, 8)
    s.keep(y2, 17, 20, 17, [(4, 14), (3, 12), (3, 10)], 6, 1); s.land_(90); s.way([(0, -140), (0, -87), (46, -87), (89, -44), (90, 0), (74, 0)], 5); s.way([(0, -87), (-46, -86), (-88, -44), (-88, 0)], 3); s.way([(60, 0), (54, -24), (24, -52), (-24, -52), (-54, -24), (-56, 0), (-42, 0)], 3); s.pave()
    barracks(s.spot((-24, -90), 6, 19), 6, 19); barracks(s.spot((-50, -84), 5, 17), 5, 17); smithy(s.spot((13, -92), 4, 9, (-1, 0)), 1); notice(s.spot((-13, -92), 3, 7, (1, 0))); store(s.spot((46, -86), 6, 17), 6, 17, 8); stable(s.spot((94, -20), 9, 9, (-1, 0)), 9, 9); [stall(s.spot((14 + 7 * k, -69), 2, 5, (0, -1)), k) for k in range(7)]; [stall(s.spot((18 + 7 * k, -86), 2, 5, (0, 1)), k + 1) for k in range(4)]
    ring(s.spot((-78, -56), 13, 29, (1, 0)), 13); yard(s.spot((-94, -14), 10, 13, (1, 0)), 10, 13); mill(s.spot((94, 22), 5, 10, (-1, 0))); mill(s.spot((-94, 22), 5, 10, (1, 0))); mill(s.spot((40, 92), 5, 10, (0, -1))); well(s.spot((68, -50), 2, 5))
    chapel(s.spot((0, 53), 5, 17, None, y)); books(s.spot((30, -40), 5, 13, None, y)); brewer(s.spot((-34, -40), 4, 9, None, y)); waystone(s.spot((52, 14), 4, 9, None, y)); garden(s.spot((40, 34), 5, 11, None, y)); garden(s.spot((-40, 34), 5, 11, None, y)); lots(s, 14, [(46, -90), (-40, -104), (60, -96), (100, -50), (-100, -50)]); lots(s, 8, [(0, 56), (40, 44), (-40, 44), (-30, -56)], y); return s
ALL = [one, two, three, four, five, six, seven]
if __name__ == '__main__':
    for k in [int(v) for v in sys.argv[2:]] or range(1, 8): finish(ALL[k - 1](), sys.argv[1])
