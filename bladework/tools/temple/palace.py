"""The great palace-castle: a star of terraces, one within another, built of stacked arcades, pierced screens, inlaid friezes, ribbed domes and hundreds of small kiosks, round a domed hall.
usage: palace.py <out.npz>
Built as an eighth (b <= a, both counted from the middle) and turned about; then set on its rock with a town, gardens and the causeway, which are not mirrored.
Walls are made of stencils: one bay of ornament (u along, v up, d outwards) stamped along each face."""
import sys, numpy as np, temple as T, school as C
from temple import *
QA, QY, C0 = 326, 372, 326; FX, FZ, FC = 652, 772, (326, 446)                                        # an eighth's grid, and the whole with the middle's place in it
L0, L1, L2 = 64, 92, 120
IV, COL, LAT, INB, ING, DOM, RIB, HEDGE, CYP, TILE, PLA, STA, WARM, BASE, PAVE, BED, WALK, BLOOM, PINK, BARK = range(100, 120); KEEP = 255
def og(a, v, w, h):                                                                               # an ogee arch: round at the shoulder, drawn to a point
    a = np.abs(a); s = h - 1.55 * w; t = np.clip((v - s) / np.maximum(h - s, .1), 0, 1); return (v <= h) & (v >= 0) & (a <= w * .5 * (1 + np.cos(np.pi * t ** 1.12)) + .02)
class Sten:
    def __init__(s, P, H, D=6, O=4): s.p, s.D = P // 2, D; s.m = np.full((P + 1, H, D + O + 1), KEEP, np.uint8); s.h = np.zeros_like(s.m); s.H = H
    def __call__(s, u, v, d, m, h=0): s.m[u + s.p, v, d + s.D] = m; s.h[u + s.p, v, d + s.D] = h
TURN = {(1, 0): {}, (-1, 0): {SX: Sx, Sx: SX, TX: Tx, Tx: TX}, (0, 1): {SX: SZ, Sx: Sz, SZ: SX, Sz: Sx, TX: TZ, Tx: Tz, TZ: TX, Tz: Tx, PANX: PANZ, PANZ: PANX}, (0, -1): {SX: Sz, Sx: SZ, SZ: SX, Sz: Sx, TX: Tz, Tx: TZ, TZ: TX, Tz: Tx, PANX: PANZ, PANZ: PANX}}
LUT = {n: np.array([t.get(i, i) for i in range(64)], np.uint8) for n, t in TURN.items()}
def stamp(s, n, x, y, z):                                                                         # middle of the bay's foot, on the wall's face, looking along n
    m, h = s.m, LUT[n][s.h]
    if n[0] < 0 or n[1] < 0: m, h = m[:, :, ::-1], h[:, :, ::-1]; lo = -(m.shape[2] - 1 - s.D)
    else: lo = -s.D
    if n[0]: m, h = m.transpose(2, 1, 0), h.transpose(2, 1, 0); x0, z0 = x + lo, z - s.p
    else: x0, z0 = x - s.p, z + lo
    X, Y, Z = T.M.shape; a, b, c = max(0, -x0), max(0, -y), max(0, -z0); m = m[a:X - x0, b:Y - y, c:Z - z0]; h = h[a:X - x0, b:Y - y, c:Z - z0]
    if not m.size: return
    q = np.s_[x0 + a:x0 + a + m.shape[0], y + b:y + b + m.shape[1], z0 + c:z0 + c + m.shape[2]]; k = m != KEEP; T.M[q][k] = m[k]; T.H[q][k] = h[k]
ST = {}
def bay(kind, H, P=8):
    if (kind, H, P) in ST: return ST[kind, H, P]
    s = ST[kind, H, P] = Sten(P, H); p = P // 2
    for u in range(-p, p + 1):
        a = abs(u)
        for v in range(H):
            if kind == 'frieze':                                                                 # knotted lines of gold on blue
                e = v in (0, H - 1); s(u, v, 0, TRIM if e else ING if (u + v) % 4 == 0 or (u - v) % 4 == 0 else INB); s(u, v, 1, TRIM, 0 if v else Tx) if e else None; continue
            if kind == 'crest':                                                                  # brackets, a walk, and a pierced parapet of pointed leaves
                if v < 3: [s(u, v, d, IV if d < 1 else TRIM, Tx if d == v + 1 else 0) for d in range(-1, v + 2) if d < 1 or u % 2 == 0]
                elif v == 3: [s(u, v, d, TRIM) for d in range(-5, 4)]
                elif v == 4: s(u, v, 3, IV); s(u, v, 4, TRIM, SLAB)
                else:
                    q = min(abs(u - c) for c in (-4, 0, 4)); w = {5: 2, 6: 1.5, 7: 1.5, 8: .5, 9: 0}.get(v, -1)
                    if q <= w: s(u, v, 3, (ING if v == 6 and q == 0 else IV) if v < 9 else GOLD, 0 if v < 9 else POST)
                continue
            if kind == 'base':
                [s(u, v, d, BASE if v < H - 2 else TRIM) for d in range(0, max(1, 4 - v * 4 // H))]
                if v == H - 1: s(u, v, 1, TRIM, Sx)
                if a >= p - 1 and v < H - 1: s(u, v, 2, BASE)
                continue
            hh, w = H - 4, p - 1.2; inn = og(a, v, w, hh); rim = og(a, v, w + 1.05, hh + 1.6) and not inn; s(u, v, 0, IV)
            if inn and kind == 'loggia':
                for d in range(-4, 1): s(u, v, d, AIR)
                s(u, v, -5, WARM if a <= 1 and 2 <= v < hh * .6 and a != 0 else TRIM if a <= 2 and 1 <= v < hh * .6 + 1 else INB if v == int(hh * .6) + 2 else IV, PANZ if a == 1 and 2 <= v < hh * .6 else 0); s(u, v, -6, IV)
                if v == 0: s(u, v, 0, TRIM, POST)
                if v == 1: s(u, v, 0, TRIM, SLAB)
                if a == 0 and v >= hh - 3: s(u, v, -2, LAMP if v == hh - 3 else CHAIN, LANT if v == hh - 3 else LINK)
                if v == 0: [s(u, -0, d, AIR) for d in range(-4, 0)]
            elif inn and kind == 'screen':
                s(u, v, 0, AIR); s(u, v, -2, WARM, PANZ); star = (a + v) % 4 == 0 or (a - v) % 4 == 0
                if v < 3: s(u, v, 0, TRIM if v == 2 else INB if (a + v) % 2 else IV); s(u, v, -1, IV)
                elif v > hh * .58 - .5 * a: s(u, v, -1, LAT if star else WARM, 0 if star else PANZ)
                else: s(u, v, -1, *((COL, POST) if a == 0 and p > 2 else (WARM, PANZ)))
                s(u, v, -3, GLOW if a == 0 and v % 6 == 4 else IV)
            elif inn and kind == 'niche':
                s(u, v, 0, AIR); s(u, v, -1, AIR); s(u, v, -2, INB)
                if a <= 1 and v < 3: s(u, v, -1, TRIM if v == 2 else IV)
                if a == 0 and 3 <= v < 9: s(u, v, -1, STA if v < 8 else GOLD, 0 if v < 7 else POST)
                if a == 1 and v in (5, 6): s(u, v, -1, STA, POST)
            elif rim: s(u, v, 0, TRIM); s(u, v, 1, TRIM, SLAB) if a <= 1 and v >= hh else None
            elif hh * .5 < v < H - 3: s(u, v, 0, ING if (a, v) == (p - 1, H - 5) else INB if abs(a - p + 1) + abs(v - H + 5) == 1 else IV)
            if a == p:
                if v < 2: s(u, v, 1, TRIM); s(u, v, 2, TRIM, 0 if v == 0 else Sx)
                elif v < H - 4: s(u, v, 1, COL)
                elif v == H - 4: s(u, v, 1, TRIM); s(u, v, 2, TRIM, Tx)
            if v == H - 4 and a == 0: s(u, v, 1, ING)
            if v == H - 3: s(u, v, 0, TRIM if u % 2 else IV); (s(u, v, 1, TRIM, Tx) if u % 2 == 0 or a == p else None)
            if v == H - 2: s(u, v, 0, TRIM); s(u, v, 1, TRIM); s(u, v, 2, TRIM, Tx)
            if v == H - 1: s(u, v, 0, IV); s(u, v, 1, IV); s(u, v, 2, TRIM, SLAB)
    return s
def face(n, at, u0, u1, y, rows, P=8):                                                            # rows of ornament up a wall; at = where the wall's face stands
    for kind, H in rows:
        if kind != 'gap':
            for c in range(u0 + P // 2, u1, P): stamp(bay(kind, H, P), n, *((at, y, c) if n[0] else (c, y, at)))
        y += H
    return y
tall = lambda rows: sum(h for _, h in rows)
def drum(cx, cz, r, y, H, n, kind='screen', core=True):                                            # the same orders bent round a tower
    x0, x1, z0, z1, dx, dz = region(cx, cz, r + 4); q = np.hypot(dx, dz); pit = 2 * np.pi * r / n; u = ((np.arctan2(dz, dx) / (2 * np.pi / n) + .5) % 1 - .5) * pit; a = np.abs(u); w = pit / 2 - .9
    for v in range(H):
        if y + v >= T.M.shape[1]: break
        m, h = T.M[x0:x1, y + v, z0:z1], T.H[x0:x1, y + v, z0:z1]
        def s(k, mat, hh=0): m[k] = mat; h[k] = hh
        body = q <= r + .3; s(body & (q > r - 3.6) if not core else body, IV)
        if kind == 'frieze':
            j = np.floor(u + 50).astype(int); s(body & (q > r - .8), INB); s(body & (q > r - .8) & (((j + v) % 4 == 0) | ((j - v) % 4 == 0)), ING)
            if v in (0, H - 1): s(q <= r + 1.3, TRIM)
            continue
        hh = H - 4; inn = og(a, v, w - .3, hh) & (w > .8); rim = og(a, v, w + .8, hh + 1.5) & ~inn; skin = body & (q > r - .8); s(skin & rim, TRIM)
        if kind == 'loggia': s(inn & body & (q > r - 3.2), AIR); s(inn & (q <= r - 3.2) & (q > r - 4.2), WARM); (s(inn & body & (q > r - .8), TRIM, POST if v == 0 else SLAB) if v < 2 else None)
        elif kind == 'screen': s(inn & skin, AIR); j = np.floor(a).astype(int); star = ((j + v) % 4 == 0) | ((j - v) % 4 == 0); g = inn & (q <= r - .8) & (q > r - 1.9); s(g, WARM); s(g & star & (v > hh * .55), LAT); s(inn & skin & (v < 2), TRIM)
        s((a > pit / 2 - .62) & (q > r + .3) & (q <= r + 1.35), COL if 1 < v < H - 4 else TRIM)
        if v >= H - 3: s(body & (q > r - 1), TRIM); s((q > r + .3) & (q <= r + 1.3), TRIM)
        if v == H - 1: s((q > r + 1.3) & (q <= r + 2.3), TRIM, SLAB); s(q <= r + .3, IV)
def rail(cx, cz, r, y, m=TRIM): disk(cx, cz, r, y, y, m, 'o', r - 1, POST); disk(cx, cz, r, y + 1, y + 1, m, 'o', r - 1, SLAB)
PROF = ([0, .08, .22, .40, .58, .74, .87, 1.0], [.90, 1.03, 1.10, 1.04, .80, .48, .20, .05])
def dome(cx, cz, r, y, h, n=0, tip=True, shell=0):                                                 # swelling, then drawn up to a point; ribbed like a melon
    n = n or max(8, int(round(2 * np.pi * r / 5 / 2)) * 2); x0, x1, z0, z1, dx, dz = region(cx, cz, r * 1.2 + 2); q = np.hypot(dx, dz); f = (np.arctan2(dz, dx) / (2 * np.pi / n)) % 1; d = np.minimum(f, 1 - f)
    for v in range(int(h)):
        if y + v >= T.M.shape[1]: return
        R = r * np.interp(v / h, *PROF); lim = R * (1 + (.045 * (np.abs(np.sin(np.pi * f)) - .5) * 2 if r > 5 else 0)); m, hh = T.M[x0:x1, y + v, z0:z1], T.H[x0:x1, y + v, z0:z1]; k = q <= lim + .3
        m[k] = DOM; hh[k] = 0; rib = k & (q > lim - 1.2) & (d * 2 * np.pi * R / n < (.75 if r > 9 else .5)) & (r > 3); m[rib] = RIB
        if v < 2 or (r > 9 and v == int(h * .30)): m[k & (q > lim - 1.5)] = TRIM if v < 2 else RIB
        if shell: m[q <= R - shell] = AIR; e = (q > R - shell) & (q <= R - shell + 1.1); m[e] = INB if v % 9 else ING; m[e & (d * 2 * np.pi * R / n < .7)] = RIB
    if tip:
        for i in range(max(2, int(h // 6))): put(cx, y + h + i, cz, GOLD, 0 if i < h // 12 else POST)
def kiosk(cx, cz, y, r=2, h=5, plinth=2):                                                          # a small dome on pillars
    y = int(round(y))
    if min(cx, cz) < -r - 2: return
    disk(cx, cz, r + .7, y - plinth, y - 1, IV, 'o'); disk(cx, cz, r + .7, y - 1, y - 1, TRIM, 'o'); n = 4 if r < 3 else 8
    for i in range(n): t = 2 * np.pi * (i + (.5 if n == 4 else 0)) / n; [put(cx + np.cos(t) * r * (1.2 if n == 4 else 1), y + v, cz + np.sin(t) * r * (1.2 if n == 4 else 1), COL, 0 if r > 2 else POST) for v in range(h)]
    disk(cx, cz, r + .5, y + h - 1, y + h - 1, TRIM, 'o', r - .8); disk(cx, cz, r + 1.4, y + h, y + h, TRIM, 'o', None, SLAB); disk(cx, cz, r + .3, y + h, y + h, IV, 'o'); put(cx, y + h - 1, cz, LAMP, LANT); dome(cx, cz, r, y + h + 1, max(4, int(r * 2.1)), 8)
def balcony(cx, cz, r, y): disk(cx, cz, r + 1, y - 2, y - 2, TRIM, 'o', r - 1); disk(cx, cz, r + 2, y - 1, y - 1, IV, 'o', r - 1); disk(cx, cz, r + 3, y, y, TRIM, 'o', r - 1); rail(cx, cz, r + 3, y + 1)
def tower(cx, cz, r, y, tiers, n=None, step=1, top=1.0, ring_=0):                                   # storey on storey, each a little slimmer, a gallery between, a dome above
    n = n or max(6, int(round(2 * np.pi * r / 7 / 2)) * 2)
    for i, (k, H) in enumerate(tiers):
        drum(cx, cz, r, y, H, n, k); y += H
        if k != 'frieze' and i < len(tiers) - 1 and tiers[i + 1][0] != 'frieze':
            balcony(cx, cz, r, y); y += 1; r -= step
            if ring_ and i == len(tiers) - 2: [kiosk(cx + np.cos(t) * (r + 2.4), cz + np.sin(t) * (r + 2.4), y + 2, 1, 4) for t in np.arange(ring_) * 2 * np.pi / ring_ + np.pi / ring_]
    balcony(cx, cz, r, y); [put(cx + np.cos(t) * (r + 3), y + 3, cz + np.sin(t) * (r + 3), GOLD, POST) for t in np.arange(8) * np.pi / 4]; h = int(r * 1.0 + 4); k = max(4, int(round(2 * np.pi * (r - 1) / 4.5 / 2)) * 2)
    disk(cx, cz, r - 1, y + 1, y + h, AIR); [disk(cx + np.cos(t) * (r - 1), cz + np.sin(t) * (r - 1), .5 if r > 6 else 0, y + 1, y + h, COL) for t in np.arange(k) * 2 * np.pi / k]; disk(cx, cz, r - 3 if r > 6 else 1, y + 1, y + h, IV); disk(cx, cz, r - 3 if r > 6 else 1, y + 3, y + h - 3, WARM, 'o', r - 4 if r > 6 else 0) if r > 4 else None
    disk(cx, cz, r, y + h, y + h, TRIM, 'o'); disk(cx, cz, r + 1, y + h + 1, y + h + 1, TRIM, 'o', None, SLAB); disk(cx, cz, r - .3, y + h + 1, y + h + 2, INB, 'o'); dome(cx, cz, r * top, y + h + 3, int(r * 2.1 * top)); return y + h + 3 + int(r * 2.1 * top)
def star(segs):                                                                                   # the ground plan: how far out the wall stands, by stretches from the middle to the corner
    a, b = np.ogrid[:QA, :QA]; k = np.zeros((QA, QA), bool)
    for A, b0, b1 in segs: k |= (a <= A) & (b <= b1) | (b <= A) & (a <= b1)
    return k
def ring_wall(segs, y, rows, thick=0, top=None, inner=None, yi=0, fill=IV):
    k = star(segs); t = y + tall(rows) if top is None else top
    if thick: k &= ~star([(A - thick, b0, b1 - thick) for A, b0, b1 in segs])
    T.M[:, y:t][np.broadcast_to(k[:, None, :], (QA, t - y, QA))] = fill
    for i, (A, b0, b1) in enumerate(segs):
        face((1, 0), A, b0, b1, y, rows)
        if i + 1 < len(segs): face((0, 1), b1, segs[i + 1][0], A, y, rows)
        if inner: face((-1, 0), A - thick, b0, b1 - thick // 8 * 8, yi, inner); (face((0, -1), b1 - thick, segs[i + 1][0] - 8, A - 8, yi, inner) if i + 1 < len(segs) else None)
def iwan(A, y, w, h, out=6, deep=11, rise=12, kio=True, thru=0, B=None):                            # the great portal: a tall frame, and within it an arch drawn back in many small steps
    B = B or w + 7; box(A - 4, A + out, y, y + h + rise, 0, B, IV)
    for v in range(0, h + rise + 1):
        for b in range(0, B + 1):
            e = min(B - b, h + rise - v); m = TRIM if e in (0, 5) else (ING if (b + v) % 4 == 0 or (b - v) % 4 == 0 else INB) if 0 < e < 5 else IV; put(A + out, y + v, b, m)
            if e == 0 or e == 5: put(A + out + 1, y + v, b, TRIM)
            if e == 5 and v < 2: put(A + out + 2, y + v, b, TRIM)
            for d in range(deep):                                                                  # rows of little hollows, each deeper than the last
                ww, hh = w - d * .55, h - d * 1.5
                if og(b, v, ww + .4, hh + .4): put(A + out - d, y + v, b, AIR); put(A + out - d - 1, y + v, b, (IV, TRIM, ING)[0 if d % 3 else 1 + (b % 4 == 0)] if v > hh - 1.8 * w and (b + d) % 2 == 0 else IV)
                elif d == 0 and og(b, v, ww + 1.6, hh + 2): put(A + out, y + v, b, TRIM); put(A + out + 1, y + v, b, RIB if (b + v) % 3 == 0 else TRIM)
    dw, dh = min(4, w - 5), int(h * .42)
    for v in range(0, h):                                                                         # door below, a pierced window over it
        for b in range(0, w):
            x = A + out - deep
            if og(b, v, w - deep * .55, h - deep * 1.5): put(x, y + v, b, IV); 
            if og(b, v - dh - 4, dw, h - deep * 1.5 - dh - 7): put(x, y + v, b, LAT if (b + v) % 4 == 0 or (b - v) % 4 == 0 else WARM); put(x - 1, y + v, b, GLOW if (b + v) % 7 == 0 else IV)
            if og(b, v, dw + 1, dh + 1.5): put(x, y + v, b, TRIM)
    for u in range(A + out - deep - (thru or 6), A + out + 1):
        for v in range(0, dh + 1):
            for b in range(0, dw + 1): put(u, y + v, b, AIR) if og(b, v, dw, dh) else None
    for c in range(3, B, 4): [put(A + d, y + h + rise + 1 + v, c + q, IV if v < 3 else GOLD, 0 if v < 3 else POST) for d in (out,) for v, w_ in ((0, 1), (1, 1), (2, 0), (3, 0)) for q in range(-w_, w_ + 1)]
    put(A + out - 3, y + h - deep, 0, LAMP, LANT); box(A - 4, A + out, y - 1, y - 1, 0, B, PAVE)
    if kio: s_ = B - 1; disk(A + out - 3, s_ + 3, 4.4, y, y + h + rise, IV); [disk(A + out - 3, s_ + 3, 5.4, v, v, TRIM, 'o', 3.5) for v in range(y + 12, y + h + rise, 12)]; [[put(A + out - 3 + np.cos(t) * 5, v, s_ + 3 + np.sin(t) * 5, COL) for t in np.arange(8) * np.pi / 4] for v in range(y, y + h + rise)]; balcony(A + out - 3, s_ + 3, 4.4, y + h + rise + 1); kiosk(A + out - 3, s_ + 3, y + h + rise + 4, 3, 7)
def crowd(segs, y, every=16, r=2, h=5, inset=1, skip=0):                                             # kiosks along a parapet
    for i, (A, b0, b1) in enumerate(segs):
        for b in range(max(b0, skip) + every // 2, b1, every): kiosk(A - inset, b, y, r, h)
        if i + 1 < len(segs):
            for a in range(segs[i + 1][0] + every // 2, A, every): kiosk(a, b1 - inset, y, r, h)
def stair(A, y0, y1, w):                                                                          # wide steps up to a gate, on the axis, a balustrade at each side
    n = y1 - y0
    for i in range(n):
        a = A + n - i; box(a, a, y0 - 2, y0 + i - 1, 0, w + 3, IV); box(a, a, y0 + i, y0 + i, 0, w, PAVE, Sx); box(a, a, y0 + i, y0 + i + 1, w + 1, w + 3, TRIM); box(a, a, y0 + i + 2, y0 + i + 2, w + 2, w + 2, TRIM, POST); box(a, a, y0 + i + 3, y0 + i + 3, w + 1, w + 3, TRIM, SLAB)
        for v in range(0, i - 2): put(a, y0 + v, w + 3, AIR if og((a - A) % 10 - 5, v, 3.6, i - 4) and i > 9 else IV if (a + v) % 5 else INB); put(a, y0 + v, w + 2, IV)
    for a in (A + n + 1, A + n // 2): kiosk(a, w + 2, y0 + (0 if a > A + n else n // 2) + 5, 2, 5, 5 + 0)
def fly(p, q, y0, y1, w=2, pend=22):                                                               # a bridge through the air on one leaping arch
    p, q = np.array(p, float), np.array(q, float); L = np.hypot(*(q - p)); d = (q - p) / L; n = np.array([-d[1], d[0]]); N = int(L * 1.6)
    for i in range(N + 1):
        t = i / N; c = p + (q - p) * t; y = y0 + (y1 - y0) * t; low = y - 3 - pend * abs(2 * t - 1) ** 2.4
        for s in np.arange(-w - 1, w + 1.1, .6):
            e = abs(s) > w; x, z = c + n * s
            for v in range(int(low), int(y) + 1): put(x, v, z, TRIM if v == int(low) or v >= int(y) - 1 else (AIR if (i // 2 + v) % 4 == 0 and e else IV)) if v == int(low) or v >= int(y) - 1 or abs(2 * t - 1) > .3 else None
            if e: put(x, y + 1, z, TRIM, POST); put(x, y + 2, z, TRIM, SLAB)
    for t in (.25, .5, .75): [kiosk(*(p + (q - p) * t + n * s * (w + 2.4)), y0 + (y1 - y0) * t + 2, 1, 4, 4) for s in (-1, 1)]
R1 = [(304, 0, 128), (272, 128, 208), (240, 208, 240)]; R2 = [(208, 0, 80), (184, 80, 136), (160, 136, 160)]; R3 = [(128, 0, 48), (112, 48, 80), (96, 80, 96)]; K1 = [(64, 0, 24), (56, 24, 40), (48, 40, 48)]; K2 = [(40, 0, 24), (32, 24, 32)]
W1 = [('base', 12), ('niche', 14), ('frieze', 6), ('screen', 14), ('crest', 10)]
def eighth():
    m, h = np.zeros((QA, QY, QA), np.uint8), np.zeros((QA, QY, QA), np.uint8); C.use(m, h, L0); T.CX = 0
    for segs, a, b in ((R2, L0, L1), (R3, L1, L2)): m[:, a:b][np.broadcast_to(star(segs)[:, None, :], (QA, b - a, QA))] = ROCK
    m[:, L0 - 1][star(R1)] = PAVE; m[:, L1 - 1][star(R2)] = PAVE; m[:, L2 - 1][star(R3)] = PAVE
    # outer wall
    ring_wall(R1, L0 - 14, W1, 11, L0 + 36, [('loggia', 16), ('frieze', 6), ('screen', 14)], L0); crowd(R1, L0 + 42, 32, 2, 5, 5, 32)
    for a, b, r, t in ((301, 128, 9, 3), (269, 208, 9, 3), (237, 237, 15, 4)): drum(a, b, r + 2, L0 - 30, 18, 12, 'x'); tower(a, b, r + 1, L0 - 12, [('screen', 24), ('frieze', 6), ('loggia', 20), ('screen', 16), ('screen', 12)][:t + 1], None, 1, 1, 8 if r > 9 else 0)
    iwan(304, L0, 12, 40, 8, 12, 12, True, 14); 
    # second wall, holding up the gardens
    ring_wall(R2, L0, [('loggia', 18), ('frieze', 6), ('niche', 14), ('crest', 10)], 0, L1); k = star(R2) & ~star([(A - 7, a, b - 7) for A, a, b in R2]); m[:, L1:L1 + 11][np.broadcast_to(k[:, None, :], (QA, 11, QA)) & (m[:, L1:L1 + 11] == AIR)] = IV; [face((-1, 0), A - 7, a, b - 8, L1, [('screen', 11)]) for A, a, b in R2]; crowd(R2, L1 + 17, 16, 2, 5, 3, 24)
    for a, b, r, t in ((205, 80, 8, 3), (181, 136, 8, 3), (157, 157, 13, 4)): tower(a, b, r + 1, L0, [('niche', 24), ('frieze', 6), ('screen', 20), ('loggia', 20), ('screen', 14)][:t + 1], None, 1, 1, 8 if r > 9 else 0)
    stair(213, L0, L1, 9); iwan(208, L1, 11, 36, 5, 11, 11, True, 12)
    # the palace: podium, then a ring of halls four storeys high
    ring_wall(R3, L1, [('base', 8), ('loggia', 20)], 0, L2); rows = [('loggia', 18), ('frieze', 6), ('screen', 16), ('screen', 13), ('crest', 10)]; ring_wall(R3, L2, rows, 24, L2 + 56, [('loggia', 18), ('frieze', 6), ('screen', 16), ('screen', 13), ('crest', 10)], L2)
    hol = star([(A - 7, a, b - 7) for A, a, b in R3]) & ~star([(A - 17, a, b - 17) for A, a, b in R3])
    for f in (0, 24, 40): m[:, L2 + f:L2 + f + 12][np.broadcast_to(hol[:, None, :], (QA, 12, QA))] = AIR
    for f in (12, 36, 52): [put(A - 12, L2 + f - 2, b, LAMP, LANT) for A, a, c in R3 for b in range(a + 4, c, 8)]
    crowd(R3, L2 + 62, 16, 3, 6, 5, 24); crowd([(A - 19, a, b - 19) for A, a, b in R3], L2 + 62, 16, 2, 5, 0, 24)
    for a, b, r in ((108, 66, 11), (104, 34, 8)): drum(a, b, r, L2 + 56, 14, 12 if r > 9 else 8, 'screen'); disk(a, b, r + 1.4, L2 + 70, L2 + 70, TRIM, 'o', None, SLAB); disk(a, b, r - 1, L2 + 70, L2 + 71, INB); dome(a, b, r, L2 + 72, int(r * 2)); [kiosk(a + np.cos(t) * (r + 3), b + np.sin(t) * (r + 3), L2 + 60, 1, 4) for t in np.arange(8) * np.pi / 4]
    for a, b, r, t in ((125, 48, 7, 4), (109, 80, 7, 4), (93, 93, 12, 5)): tower(a, b, r + 1, L1, [('niche', 28), ('loggia', 24), ('frieze', 6), ('screen', 24), ('loggia', 20), ('screen', 16)][:t + 1], None, 1, 1, 8 if r > 9 else 0)
    stair(134, L1, L2, 10); iwan(128, L2, 13, 48, 6, 13, 13, True, 24)
    # the keep
    rows = [('loggia', 22), ('frieze', 6), ('niche', 16), ('screen', 18), ('frieze', 6), ('crest', 10)]; ring_wall(K1, L2, rows, 0, L2 + 70); y1 = L2 + 72; crowd(K1, L2 + 76, 16, 2, 5, 3, 24)
    for a, b, r, t in ((61, 24, 6, 5), (53, 40, 5, 4), (46, 46, 9, 6)): tower(a, b, r + 1, L2, [('niche', 28), ('loggia', 20), ('frieze', 6), ('screen', 26), ('loggia', 20), ('screen', 18), ('loggia', 14)][:t + 1], None, 1, 1, 8 if r > 8 else 0)
    iwan(64, L2, 14, 58, 7, 13, 14, True, 14); rows = [('loggia', 18), ('frieze', 6), ('screen', 16), ('crest', 10)]; ring_wall(K2, y1, rows, 0, y1 + 42); y2 = y1 + 44; crowd(K2, y2 + 4, 8, 1, 4, 2)
    for a, b, r in ((31, 31, 6), (39, 24, 4)): tower(a, b, r + 1, y1, [('screen', 24), ('loggia', 20), ('screen', 16)], None, 1)
    drum(0, 0, 30, y2, 20, 24, 'loggia'); rail(0, 0, 32, y2 + 20); [kiosk(np.cos(t) * 30, np.sin(t) * 30, y2 + 23, 2, 5) for t in np.arange(24) * np.pi / 12 + np.pi / 24]; drum(0, 0, 27, y2 + 20, 6, 24, 'frieze'); drum(0, 0, 26, y2 + 26, 18, 24, 'screen'); rail(0, 0, 28, y2 + 44); drum(0, 0, 25, y2 + 44, 4, 24, 'frieze'); dome(0, 0, 25, y2 + 48, 50, 24, False, 2.5)
    [put(np.cos(t) * 19.5, y2 + w, np.sin(t) * 19.5, LAMP) for t in np.arange(24) * np.pi / 12 for w in (21, 47)]; yt = y2 + 48 + 46; disk(0, 0, 6, yt, yt + 1, TRIM); rail(0, 0, 6, yt + 2); [disk(np.cos(t) * 4, np.sin(t) * 4, .4, yt + 2, yt + 9, COL) for t in np.arange(8) * np.pi / 4]; disk(0, 0, 1.5, yt + 2, yt + 9, GLOW); disk(0, 0, 5.5, yt + 10, yt + 10, TRIM); dome(0, 0, 4.4, yt + 11, 10, 8); print('top', yt + 24)
    fly((62, 34), (106, 34), L2 + 58, L2 + 54); fly((50, 50), (88, 88), L2 + 84, L2 + 72, 2, 30); fly((116, 88), (152, 150), L2 + 34, L1 + 34, 2, 26)
    # within: a round hall open to the dome, galleries about it, and four halls leading in
    R = 21; x0, x1, z0, z1, dx, dz = region(0, 0, R + 6); q = np.hypot(dx, dz); n = 16; pit = 2 * np.pi * R / n; a = np.abs(((np.arctan2(dz, dx) / (2 * np.pi / n) + .5) % 1 - .5) * pit); y = L2
    for v in range(L2, y2 + 50): m[x0:x1, v, z0:z1][q <= R + .3] = AIR
    for H, dep in ((24, 4), (18, 4), (18, 4), (18, 4), (18, 4), (20, 3)):
        for v in range(H):
            s = m[x0:x1, y + v, z0:z1]; hs = h[x0:x1, y + v, z0:z1]; w = (q > R) & (q <= R + 6) & (s != DOM); s[w & (q <= R + dep + 1)] = IV; inn = og(a, v, pit / 2 - 1.1, H - 4); s[w & inn & (q <= R + dep)] = AIR; g = w & inn & (q > R + dep) & (q <= R + dep + 1); s[g] = WARM if v % 5 else TRIM; hs[g] = 0; e = w & (q <= R + 1.2); rim = og(a, v, pit / 2 - .3, H - 3) & ~inn; s[e & rim] = TRIM; s[e & ~rim & ~inn & (v > H * .5)] = ING if v == H - 5 else IV
            s[(q > R - 1) & (q <= R + .3) & (a > pit / 2 - .7)] = COL if v < H - 4 else TRIM
            if v >= H - 2: s[(q > R - 1.2) & (q <= R + 5)] = TRIM
            if v == 0 and y > L2: k_ = (q > R - .7) & (q <= R + .4) & (s == AIR); s[k_] = TRIM; hs[k_] = POST
        [put(np.cos(t) * (R + 2), y + H - 5, np.sin(t) * (R + 2), LAMP) for t in np.arange(n) * 2 * np.pi / n]; y += H
    an = np.arctan2(dz, dx); f = m[x0:x1, L2 - 1, z0:z1]; f[q <= R] = PAVE; st8 = q * np.cos(((an + np.pi / 8) % (np.pi / 4)) - np.pi / 8); st4 = q * np.cos(((an + np.pi / 4) % (np.pi / 2)) - np.pi / 4); st5 = q * np.cos((an % (np.pi / 2)) - np.pi / 4)
    f[(np.abs(q - R + 1) < 1)] = INB; f[np.abs(st4 - 12) < .8] = INB; f[np.abs(st5 - 12) < .8] = ING; f[np.abs(st8 - 6) < .7] = TRIM; f[q < 3] = ING
    for i in range(3): rr = 13 - i * 4; yy = L2 + 34 + i * 5; disk(0, 0, rr, yy, yy, RIB, 'o', rr - 1.2); [put(np.cos(t) * rr, yy + 1, np.sin(t) * rr, LAMP) for t in np.arange(0, 6.28, 2.4 / rr)]
    [put(0, v, 0, CHAIN, LINK) for v in range(L2 + 30, y2 + 80)]; [put(np.cos(t) * 13, v, np.sin(t) * 13, CHAIN, LINK, (AIR,)) for t in np.arange(8) * np.pi / 4 + .39 for v in range(L2 + 35, L2 + 45)]
    for u in range(R - 1, 62):                                                                    # the halls
        for b in range(0, 14):
            for v in range(0, 38):
                if og(b, v, 9, 34): put(u, L2 + v, b, AIR)
                elif og(b, v, 11, 37): put(u, L2 + v, b, TRIM if u % 8 == 0 else INB if u % 8 in (3, 4, 5) and v in (22, 23) else IV)
        if u % 8 == 0: [put(u, L2 + v, 9, COL if v < 16 else TRIM) for v in range(18)]; put(u, L2 + 12, 8, LAMP); put(u, L2 + 11, 8, TRIM, SLABT)
        if u % 8 == 4: put(u, L2 + 26, 0, LAMP, LANT); [put(u, L2 + v, 0, CHAIN, LINK) for v in range(27, 34)]
        box(u, u, L2 - 1, L2 - 1, 0, 9, PAVE); box(u, u, L2 - 1, L2 - 1, 0, 2, INB); put(u, L2 - 1, 3, ING)
    gardens(m, h); return m, h
def steps_from(k, n):                                                                             # how many cells away from the marked ones (square steps)
    d = np.full(k.shape, n, np.int16); d[k] = 0; k = k.copy()
    for i in range(1, n): q = k.copy(); q[1:] |= k[:-1]; q[:-1] |= k[1:]; q2 = q.copy(); q2[:, 1:] |= q[:, :-1]; q2[:, :-1] |= q[:, 1:]; q2 &= True; d[q2 & ~k] = i; k = q2
    return d
def gardens(m, h):
    """the garden goes round the palace in bands, following its plan: a walk under each wall, clipped hedges and flowers, lawn with blossom trees, and in the middle a canal that never breaks"""
    a, b = np.mgrid[:QA, :QA]; own = star([(A - 9, p, q - 9) for A, p, q in R2]) & ~star(R3); di = steps_from(star(R3), 60); do = steps_from(~star([(A - 9, p, q - 9) for A, p, q in R2]), 60); blk = (m[:, L1:L1 + 3] != AIR).any(1); blk |= blk.T; near = steps_from(blk & own, 9)
    f, o, up = m[:, L1 - 1], m[:, L1], h[:, L1]; g = own & ~blk; d = np.minimum(di, do); c = np.abs(di - do); cross = (b % 32 >= 14) & (b % 32 <= 17) & (a > b + 14) | (np.abs(a - b) <= 2); f[g] = WALK
    bed = g & (b > 19) & (near > 4) & (d > 5) & (c > 11) & ~cross; f[bed] = BED; rim = bed & (steps_from(~bed, 3) == 1); o[rim] = HEDGE; fl = bed & (d >= 7) & (d <= 9) & ~rim; o[fl] = BLOOM
    water = g & (c <= 4) & (b > 17) & (near > 3); edge = g & (steps_from(water, 3) == 1) & ~water; f[water] = WATER; f[edge] = TRIM; f[water & cross & (c <= 4)] = TRIM                      # the canal and its little crossings
    q = np.argwhere(bed & (d > 11) & (c > 14)); taken = []
    for x, z in sorted(map(tuple, q), key=lambda p: (abs(d[p] - 18) // 2, p[1] % 11, p[0])):          # trees stand in rows, with room for their crowns
        if near[x, z] > 7 and x >= z - 4 and all(max(abs(x - u), abs(z - v)) > 10 for u, v in taken) and not cross[max(0, x - 3):x + 4, max(0, z - 3):z + 4].any(): taken.append((x, z)); blossom(x, L1, z, 5 + (x * 7 + z * 3) % 3)
    for x, z in ((163, 48), (124, 124)):                                                          # great basins, only where there is room for the whole of them
        big = x == z; R = 15 if big else 13; x0, x1, z0, z1, dx, dz = region(x, z, R + 1); w = np.hypot(dx, dz); s = np.s_[x0:x1, z0:z1]
        for e in range(0, 14): t = m[x0:x1, L1 + e, z0:z1]; k = (w <= R + .3) & np.isin(t, (HEDGE, BLOOM, BED, PINK, BARK)); t[k] = AIR
        f[s][w <= R + .3] = WALK; f[s][(w <= R + .3) & (w > R - .8)] = TRIM; f[s][np.abs(w - R + 3) < .5] = INB
        for t in range(16): u, v = np.cos(t * np.pi / 8), np.sin(t * np.pi / 8); [put(x + u * e, L1 - 1, z + v * e, INB) for e in range(10, R - 2)]
        f[s][w <= 8.3] = WATER; k = (w <= 9.4) & (w > 8.3); o[s][k] = TRIM; up[s][k] = SLAB
        if big:
            disk(x, z, 4.4, L1 - 1, L1, TRIM, '8'); kiosk(x, z, L1 + 2, 3.4, 8, 1); [put(x + u * 7, L1 + e, z + v * 7, AIR if e else TRIM) for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1)) for e in (0,)]
        else:
            for r_, y in ((4.4, 1), (2.8, 4), (1.4, 7)): disk(x, z, .8 if y < 7 else 0, L1 - 1, L1 + y, TRIM); disk(x, z, r_, L1 + y, L1 + y, TRIM, 'o', None, SLABT); disk(x, z, r_ - .8, L1 + y + 1, L1 + y + 1, WATER) if r_ < 0 else disk(x, z, r_, L1 + y + 1, L1 + y + 1, TRIM, 'o', r_ - 1, SLAB)
            disk(x, z, 0, L1 + 1, L1 + 9, TRIM); put(x, L1 + 10, z, GOLD, POST)
    for x in range(20, QA, 1):                                                                     # lanterns along the canal walk
        for z in range(22, x + 1, 1):
            if c[x, z] == 10 and z % 16 == 8 and g[x, z] and o[x, z] == AIR and near[x, z] > 3 and not cross[x, z]: [put(x, L1 + e, z, TRIM, POST) for e in range(3)]; put(x, L1 + 3, z, LAMP)
    p = star([(A - 26, x, y - 26) for A, x, y in R3]) & ~star([(A + 9, x, y + 9) for A, x, y in K1]) & (b > 13); f = m[:, L2 - 1]; free = p & (m[:, L2] == AIR); f[free & ((a // 4 + b // 4) % 2 == 0)] = TRIM; k = free & (np.abs(a - 82) < 5) & (b < 60) & (b > 16); f[k] = WATER
def blossom(x, y, z, H):                                                                          # a round-headed tree in flower
    g = np.random.default_rng(x * 997 + z); put(x, y - 1, z, BED); [put(x, y + i, z, BARK) for i in range(H)]; R = 3.6 + g.random() * .8
    for u in range(-6, 7):
        for v in range(-3, 5):
            for w in range(-6, 7):
                q = np.sqrt(u * u + (v * (1.35 if v > 0 else 1.9)) ** 2 + w * w) + g.random() * .9
                if q < R and not (u == w == 0 and v < 0): put(x + u, y + H + 1 + v, z + w, PINK, 0, (AIR,))
    for u, w in ((1, 0), (-1, 0), (0, 1), (0, -1)): put(x + u, y + H - 1, z + w, BARK, POST, (AIR,)) if g.random() < .6 else None
def cypress(x, y, z, H):                                                                          # slim, and tapering at both ends
    for i in range(1, H + 1): t = i / H; put(x, y + i, z, CYP); [put(x + u, y + i, z + w, CYP) for u, w in ((1, 0), (-1, 0), (0, 1), (0, -1))] if .1 < t < .82 else None; [put(x + u, y + i, z + w, CYP) for u in (-1, 1) for w in (-1, 1) if (i + u + w) % 2] if .22 < t < .5 else None
    put(x, y, z, BARK)
def whole():
    m, h = eighth(); a, b = np.ogrid[:QA, :QA]; up = np.broadcast_to((b > a)[:, None, :], m.shape); mt = m.transpose(2, 1, 0); ht = LUT[0, 1][h].transpose(2, 1, 0); m = np.where(up, mt, m); h = np.where(up, ht, h)
    M, H = np.zeros((FX, QY, FZ), np.uint8), np.zeros((FX, QY, FZ), np.uint8); cx, cz = FC; fx = np.arange(64, dtype=np.uint8); fx[[SX, Sx, TX, Tx]] = [Sx, SX, Tx, TX]; fz = np.arange(64, dtype=np.uint8); fz[[SZ, Sz, TZ, Tz]] = [Sz, SZ, Tz, TZ]
    for i in (0, 1):
        for j in (0, 1):
            q = h if not i else fx[h]; q = q if not j else fz[q]; s = np.s_[cx:cx + QA] if not i else np.s_[cx - QA + 1:cx + 1]; t = np.s_[cz:cz + QA] if not j else np.s_[cz - QA + 1:cz + 1]; M[s, :, t] = m[::-1 if i else 1, :, ::-1 if j else 1][:M[s, :, t].shape[0], :, :M[s, :, t].shape[2]]; H[s, :, t] = q[::-1 if i else 1, :, ::-1 if j else 1][:M[s, :, t].shape[0], :, :M[s, :, t].shape[2]]
    del m, h, mt, ht, up; C.use(M, H, L0); T.CX = cx; land(M, H); town(M, H); causeway(M, H); return M, H
def land(M, H):                                                                                   # the rock beneath
    cx, cz = FC; x, z = np.mgrid[:FX, :FZ].astype(np.float32); dx, dz = np.abs(x - cx), np.abs(z - cz); hi, lo = np.maximum(dx, dz), np.minimum(dx, dz); A = np.where(lo < 128, 304, np.where(lo < 208, 272, 240)); n1, n2, n3 = noise((FX, FZ), (40, 40), 5), noise((FX, FZ), (13, 13), 6), noise((FX, FZ), (5, 5), 7)
    out = np.where(np.minimum(dx, dz) > 240, np.hypot(dx - 240, dz - 240), hi - A) - (n1 - .35) * 26 - (n2 - .5) * 10; q = np.clip(-out / 300, 0, 1); rid = 1 - np.abs(noise((FX, FZ), (21, 21), 8) * 2 - 1)
    top = np.where(out < 0, L0 - 2, L0 - 2 - np.clip(out, 0, 99) * 1.6)
    for y in range(1, L0 - 1):                                                                    # a cliff of ledges and gullies down to the mist
        t = (L0 - y) / L0; lim = 6 + (n2 - .5) * 16 - np.clip(rid - .55, 0, 1) * 60 * t + np.interp((y + n1 * 9) % 17, [0, 4, 9, 17], [5, 1, -2, 3]) - 26 * t ** 1.5; k = (y <= top) & (out < lim) & (M[:, y] == AIR); M[:, y][k] = ROCK; M[:, y][k & (y > top - 1.5) & (n2 > .3)] = SOD
        e = k & (out > lim - 1.2) & (n3 > .62) & (n2 > .5); M[:, y][e] = SOD
def house(x, z, w, d, h, y, g):                                                                    # a town house: plastered, corniced, lit
    kind = g.integers(4); box(x, x + w, y - 1, y + h, z, z + d, PLA); C.ring(x - 1, x + w + 1, y + h, z - 1, z + d + 1, TRIM, SLABT); box(x, x + w, y - 1, y + 1, z, z + d, BASE)
    for v in range(3, h - 3, 5):
        for u in range(2, w - 1, 3): [(put(x + u, y + v + e, zz, WARM), None) for zz in (z, z + d) for e in (0, 1)]; [put(x + u, y + v + 2, zz, TRIM) for zz in (z - 1, z + d + 1)]
        for u in range(2, d - 1, 3): [(put(xx, y + v + e, z + u, WARM), None) for xx in (x, x + w) for e in (0, 1)]; [put(xx, y + v + 2, z + u, TRIM) for xx in (x - 1, x + w + 1)]
    if kind == 0 and min(w, d) > 7: r = min(w, d) / 2 - 1; disk(x + w / 2, z + d / 2, r, y + h + 1, y + h + 3, PLA); dome(x + w / 2, z + d / 2, r, y + h + 4, int(r * 1.7)); C.ring(x, x + w, y + h + 1, z, z + d, TRIM, POST)
    elif kind == 1: C.ring(x, x + w, y + h + 1, z, z + d, PLA); [put(x + a * w, y + h + 2, z + b * d, TRIM, POST) for a in (0, 1) for b in (0, 1)]; kiosk(x + w // 2, z + d // 2, y + h + 3, 2, 4)
    else:
        n = min(w, d) // 2 + 1
        for i in range(n + 1): e = i; (box(x - 1 + e, x + w + 1 - e, y + h + 1 + i * 2 // 3, y + h + 1 + i * 2 // 3, z - 1 + e, z + d + 1 - e, TILE) if w + 2 > 2 * e and d + 2 > 2 * e else None)
def town(M, H):
    g = np.random.default_rng(12); cx, cz = FC; n = 0; F = M[:, L0 - 1]; O = M[:, L0:L0 + 14]; ok = (F == PAVE) & (O == AIR).all(1); x, z = np.mgrid[:FX, :FZ]; ok &= np.maximum(np.abs(x - cx), np.abs(z - cz)) > 150; ok &= (np.minimum(np.abs(x - cx), np.abs(z - cz)) > 24); S = np.pad(np.cumsum(np.cumsum(~ok, 0), 1), ((1, 0), (1, 0)))
    used = np.zeros((FX, FZ), bool)
    for gx in range(16, FX - 20, 17):
        for gz in range(120, FZ - 20, 17):
            w, d, h = int(g.integers(7, 12)), int(g.integers(7, 12)), int(g.integers(9, 22)); a, b = gx + int(g.integers(0, 3)), gz + int(g.integers(0, 3)); p, q, r, t = a - 2, a + w + 3, b - 2, b + d + 3
            if q >= FX or t >= FZ or S[q, t] - S[p, t] - S[q, r] + S[p, r] > 0: continue
            if g.random() < .10: [cypress(a + i, L0, b + j, int(g.integers(9, 15))) for i in (1, 6) for j in (1, 6)]; box(a + 2, a + 5, L0 - 1, L0 - 1, b + 2, b + 5, WATER); continue
            house(a, b, w, d, h, L0, g); n += 1
            if g.random() < .35 and ok[a - 3, b - 3]: cypress(a - 3, L0, b - 3, 10)
            if ok[a - 3, b + 3]: [put(a - 3, L0 + i, b + 3, TRIM, POST) for i in range(3)]; put(a - 3, L0 + 3, b + 3, LAMP)
    print(n, 'houses')
def causeway(M, H):                                                                               # the long bridge to the gate, and the gate at its far end
    cx, z1 = FC[0], FC[1] - 304 - 8; box(cx - 9, cx + 9, L0 - 1, L0 - 1, 8, z1, PAVE); box(cx - 9, cx + 9, L0 - 4, L0 - 2, 8, z1, IV)
    for z in range(8, z1 + 1):
        p = abs((z - 8) % 26 - 13); low = og(p, 0, 11, 1)
        for v in range(0, 56): (box(cx - 9, cx + 9, L0 - 5 - v, L0 - 5 - v, z, z, IV if v % 9 else TRIM) if not og(p, 46 - v, 10.6, 46) and L0 - 5 - v > 3 else None)
        for s in (-1, 1): put(cx + s * 10, L0 - 2, z, TRIM, SLABT); put(cx + s * 10, L0 - 1, z, TRIM); put(cx + s * 10, L0, z, IV); put(cx + s * 10, L0 + 1, z, TRIM, POST); put(cx + s * 10, L0 + 2, z, TRIM, SLAB); put(cx + s * 10, L0 - 3, z, INB if z % 2 else ING); put(cx + s * 10, L0 - 4, z, TRIM, SLABT)
        put(cx, L0 - 1, z, INB); [put(cx + s, L0 - 1, z, ING) for s in (-2, 2)]
    for z in range(8, z1, 26):
        for s in (-1, 1): disk(cx + s * 10, z, 3.4, 8, L0 - 1, IV); [disk(cx + s * 10, z, 4.3, y, y, TRIM) for y in range(16, L0, 12)]; kiosk(cx + s * 11, z, L0 + 3, 3, 7, 4)
    y = L0; box(cx - 24, cx + 24, y - 1, y + 40, 30, 46, IV)
    for zf, n in ((30, (0, -1)), (46, (0, 1))): face(n, zf, cx - 24, cx + 24, y, [('niche', 14), ('frieze', 6), ('screen', 18), ('crest', 10)])
    for v in range(0, 30):
        for b in range(-11, 12):
            for z in range(24, 53):
                k = min(abs(z - 26), abs(z - 50)); w = 7 + max(0, 3 - k // 2)
                if og(b, v, w, 22 + max(0, 3 - k // 2) * 2): put(cx + b, y + v, z, AIR)
                elif og(b, v, w + 1.2, 25 + max(0, 3 - k // 2) * 2) and 27 < z < 49: put(cx + b, y + v, z, TRIM if (b + v) % 3 else RIB)
    for s in (-1, 1):
        for z in (30, 46): drum(cx + s * 24, z, 9, 14, L0 - 14, 12, 'x'); tower(cx + s * 24, z, 8, y, [('niche', 20), ('frieze', 6), ('screen', 22), ('loggia', 18)], None, 1)
    box(cx - 9, cx + 9, y - 1, y - 1, 22, 54, PAVE)
def smp(i, step, seed, shape):                                                                    # smooth noise, only at the cells asked for
    g = np.random.default_rng(seed).random([s // step + 3 for s in shape]).astype(np.float32); p = [c.astype(np.float32) / step for c in i]; o = [np.floor(c).astype(np.int32) for c in p]; f = [(c - q) for c, q in zip(p, o)]; f = [c * c * (3 - 2 * c) for c in f]; r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1): r = r + g[o[0] + a, o[1] + b, o[2] + c] * (f[0] if a else 1 - f[0]) * (f[1] if b else 1 - f[1]) * (f[2] if c else 1 - f[2])
    return r
Q3 = ('quartz_bricks', 'quartz_stairs', 'quartz_slab', 'diorite_wall'); PD = ('polished_diorite', 'polished_diorite_stairs', 'polished_diorite_slab', 'diorite_wall')
PAL = {IV: [('quartz_bricks', 'quartz_stairs', 'quartz_slab', 'diorite_wall'), ('calcite', 'n', .56, 1), ('polished_diorite', 'r', 0, .10), ('polished_andesite', 'w', .62, 1), ('stone_bricks', 'w', .80, 1)], TRIM: [('polished_diorite', 'polished_diorite_stairs', 'polished_diorite_slab', 'diorite_wall'), ('calcite', 'r', 0, .25)], COL: [('quartz_pillar', 0, 0, 'diorite_wall')], LAT: ['calcite'], INB: ['cyan_terracotta', ('deepslate_tiles', 'r', 0, .2)], ING: ['exposed_cut_copper'],
       DOM: ['deepslate_tiles', ('polished_deepslate', 'r', 0, .2)], RIB: ['raw_gold_block'], GOLD: [('gold_block', 0, 0, 'end_rod')], HEDGE: ['azalea_leaves'], CYP: ['spruce_leaves', ('dark_oak_leaves', 'r', 0, .4)], TILE: ['terracotta', ('brown_terracotta', 'r', 0, .3), ('gray_terracotta', 'n', .60, 1)], PLA: ['white_terracotta', ('calcite', 'n', .5, 1), ('sandstone', 'n', 0, .28)],
       STA: [('polished_andesite', 0, 0, 'andesite_wall')], WARM: ['yellow_stained_glass_pane', ('orange_stained_glass_pane', 'n', 0, .22)], BASE: ['stone_bricks', ('polished_andesite', 'n', .5, 1), ('mossy_stone_bricks', 'n', 0, .2)], PAVE: [('polished_andesite', 'polished_andesite_stairs', 'polished_andesite_slab', 0), ('smooth_stone', 'n', .5, 1), ('polished_diorite', 'r', 0, .12)], BED: ['moss_block'], WALK: [('smooth_stone', 'polished_andesite_stairs', 'polished_andesite_slab', 0), ('polished_diorite', 'r', 0, .25)], BLOOM: ['azalea_leaves', ('cherry_leaves', 'r', 0, .30), ('azalea_leaves_flowers', 'r', .30, .75)], PINK: ['cherry_leaves'], BARK: [('spruce_log', 0, 0, 'spruce_fence')], ROCK: ['stone', ('andesite', 'n', .55, 1), ('tuff', 'n', 0, .32), ('cobblestone', 'r', 0, .15)], SOD: ['moss_block', ('mossy_cobblestone', 'r', 0, .2)],
       LAMP: ['lantern'], CHAIN: ['iron_chain'], WATER: ['water'], WOOD: ['spruce_log'], GLOW: ['ochre_froglight'], PALE: [PD]}
def wear(i, n): y = i[1]; d = np.minimum(np.minimum(np.abs(y - L0 - 1 + 6), np.where(y >= L1, y - L1, 99)), np.where(y >= L2, y - L2, 99)); return np.clip(1 - d / 16., 0, 1) * .55 + n * .5
def resolve(M, H):
    names, out = ['air'], np.zeros(M.shape, np.uint16); rng = np.random.default_rng(9)
    def nid(s):
        if s not in names: names.append(s)
        return names.index(s)
    for x in range(0, M.shape[0], 64):                                                             # slab by slab, to keep within memory
        m, h, o = M[x:x + 64], H[x:x + 64], out[x:x + 64]
        for v in np.unique(m):
            if v == AIR: continue
            i = np.nonzero(m == v); hh = h[i]; p = PAL[int(v)]; f = p[0] if isinstance(p[0], tuple) else (p[0], 0, 0, 0); r = rng.random(len(hh)); r2 = rng.random(len(hh)); n = smp((i[0] + x, i[1], i[2]), 11, int(v), M.shape) * .85 + r2 * .15 if any(e[1] in 'nw' for e in p[1:]) else None; wr = wear(i, n) if n is not None else None; val = np.empty(len(hh), np.uint16)
            for s in np.unique(hh):
                k = hh == s; full = f[0]
                if v in (WARM,) and s not in (PANX, PANZ): b = f[0]; t = b + ('|x')
                elif s in (SLAB, SLABT): t = f'{f[2] or full}|{"top" if s == SLABT else "bottom"}' if f[2] else full
                elif SX <= s <= Tz: t = f'{f[1]}|{"EWSN"[(s - SX) % 4]}{"u" if s >= TX else ""}' if f[1] else full
                elif s == POST: t = f'{f[3]}|post' if f[3] else full
                elif s in (PANX, PANZ): t = f'{full}|{"x" if s == PANX else "z"}'
                elif s in (LANT, LINK): t = f'{full}|{"hang" if s == LANT else "y"}'
                else: t = full
                val[k] = nid(t)
                if s in (CUBE, PANX, PANZ):
                    for b, src, lo, hi in p[1:]: q = r if src == 'r' else n if src == 'n' else wr; w = k & (q >= lo) & (q < hi); val[w] = nid(b + ('' if s == CUBE and v != WARM else '|x' if s != PANZ else '|z'))
            o[i] = val
    return names, out
if __name__ == '__main__':
    m, h = whole(); names, g = resolve(m, h); cx, cz = FC; at = {'first gate': (cx, L0, cz - 296), 'town': (cx - 14, L0, cz - 250), 'gardens': (cx, L1, cz - 180), 'palace gate': (cx, L2, cz - 118), 'court': (cx, L2, cz - 84), 'round hall': (cx, L2, cz)}
    np.savez(sys.argv[1], names=np.array(names), grid=g, start=np.array((cx, L0, 12)), goals=np.array(list(at)), at=np.array(list(at.values()))); print(g.shape, len(names), 'blocks', int((g > 0).sum()))
