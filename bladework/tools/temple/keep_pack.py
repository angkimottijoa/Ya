"""The seven castles as building plans a script can lay block by block.  usage: keep_pack.py <dir with keep1..7.npz> <scripts dir>   -> fief_plan_1.js .. _7.js, fief_data.js
Everything is measured from one fixed spot, the middle of the near edge of the great field (u east, y up from the ground, q away from the keep), so the field never moves while the castle round it grows."""
import sys, json, numpy as np, keeps, walk
from keeps import FIELD, PEN, plot
A64 = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_'
LATE = ('farmland', 'water', 'wheat', 'carrots', 'potatoes', 'lantern', 'iron_chain', 'ladder', 'spruce_trapdoor')          # laid last: they lean on, or run into, their neighbours
SOFT = ('air', 'water', 'wheat', 'carrots', 'potatoes', 'lantern', 'iron_chain', 'ladder', 'spruce_trapdoor', 'iron_bars', 'spruce_fence_gate')
LEAD = {'bricks': 'brick_block', 'nether_bricks': 'nether_brick', 'red_nether_bricks': 'red_nether_brick', 'melon': 'melon_block', 'cobblestone_stairs': 'stone_stairs', 'water': 'water'}
ROOMS = {k: [(i, j) for j in range(n + 1) for i in range(-w, w + 1) if j or not i] for k, (w, n) in {1: (0, 0), 2: (0, 1), 3: (1, 1), 4: (1, 2), 5: (2, 2), 6: (2, 3), 7: (2, 4)}.items()}      # the rooms of the store under the field: the first is always the same, more open off it
def bedrock(n):                                                                                   # -> [id, states]
    b, s = (n.split('|') + [''])[:2]; st = {}
    if b in ('wheat', 'carrots', 'potatoes'): return [b, {'growth': 3}]
    if b == 'farmland': return [b, {'moisturized_amount': 7}]
    if b == 'ladder': return [b, {'facing_direction': 3}]
    if b == 'spruce_trapdoor': return [b, {'upside_down_bit': True, 'direction': 2, 'open_bit': False}]
    if b == 'lantern': return [b, {'hanging': s == 'hang'}]
    if b == 'lectern': return [b, {'minecraft:cardinal_direction': s, 'powered_bit': False}]
    if b == 'spruce_fence_gate': return [b, {'open_bit': False}]
    if b.endswith('_leaves'): return [b, {'persistent_bit': True}]
    if b.endswith('_stairs'): st = {'weirdo_direction': 'EWSN'.index(s[0]), 'upside_down_bit': s.endswith('u')}
    elif b.endswith('_slab'): st = {'minecraft:vertical_half': 'top' if s == 'top' else 'bottom'}
    elif b.endswith('_wall') and s == 'post': st = {'wall_post_bit': True}
    elif b.endswith('_glass') and s in ('x', 'z'): b += '_pane'
    elif b == 'barrel': st = {'facing_direction': 1}
    return [LEAD.get(b, b), st]
def boxes(m):                                                                                     # greedy cuboids of one 64-wide tile (m: x,y,z of numbers, 0 = nothing): widest along x, then z, then up
    X, Y, Z = m.shape; todo = m.copy()
    for y in range(Y):
        if not todo[:, y].any(): continue
        for x, z in np.argwhere(todo[:, y]):
            v = todo[x, y, z]
            if not v: continue
            a = 1
            while x + a < X and a < 63 and todo[x + a, y, z] == v: a += 1
            b = 1
            while z + b < Z and b < 63 and (todo[x:x + a, y, z + b] == v).all(): b += 1
            c = 1
            while y + c < Y and c < 63 and a * b * (c + 1) <= 32768 and (todo[x:x + a, y + c, z:z + b] == v).all(): c += 1
            todo[x:x + a, y:y + c, z:z + b] = 0; yield y, int(v), x, z, a, b, c
def two(v): return A64[v >> 6] + A64[v & 63]
def code(bx):                                                                                     # layer: '!' y ; material: '.' mat, count of lone blocks, x z each, count of boxes, x z a b c each
    out = []; bx.sort(key=lambda b: (b[0], b[1])); i = 0; ly = None
    while i < len(bx):
        y, v = bx[i][:2]; j = i
        while j < len(bx) and bx[j][:2] == (y, v): j += 1
        if y != ly: out.append('!' + two(y)); ly = y
        q = bx[i:j]; ones = [b for b in q if b[4:] == (1, 1, 1)]; big = [b for b in q if b[4:] != (1, 1, 1)]
        out.append('.' + two(v) + two(len(ones)) + ''.join(A64[b[2]] + A64[b[3]] for b in ones) + two(len(big)) + ''.join(''.join(A64[k] for k in b[2:]) for b in big)); i = j
    return ''.join(out)
def load(d, k):
    f = np.load(f'{d}/keep{k}.npz'); names = [str(v) for v in f['names']]; g = f['grid'].copy(); c = g.shape[0] // 2; z0 = int(f['z0']); G = int(f['G']); L, R, D = FIELD[k]; o = (c + int(f['x0']), G, c + z0)
    def at(n):
        if n not in names: names.append(n)
        return names.index(n)
    for p in f['bars']: g[tuple(p)] = 0                                                              # in peace the gate stands open
    T = lambda a, b, y0, y1, p, q, n: g.__setitem__((slice(o[0] + a, o[0] + b + 1), slice(G + y0, G + y1 + 1), slice(o[2] + p, o[2] + q + 1)), at(n))
    for i, j in ROOMS[k]: T(8 * i - 4, 8 * i + 4, -10, -3, 8 * j - 1, 8 * j + 7, 'stone_bricks')
    for i, j in ROOMS[k]: a = 8 * i; b = 8 * j; T(a - 3, a + 3, -9, -9, b, b + 6, 'spruce_planks'); T(a - 3, a + 3, -8, -5, b, b + 6, 'air'); T(a - 3, a + 3, -4, -4, b, b + 6, 'dark_oak_planks'); [T(a + e, a + e, -8, -7, b + q, b + q, 'barrel') for e in (-3, 3) for q in range(7) if q != 3 or not j]; [T(a, a, -5, -5, b + q, b + q, 'lantern|hang') for q in (1, 5)]
    for i, j in ROOMS[k]:
        if (i, j + 1) in ROOMS[k]: T(8 * i, 8 * i, -8, -6, 8 * j + 7, 8 * j + 7, 'air')
        if j and (i + 1, j) in ROOMS[k]: T(8 * i + 4, 8 * i + 4, -8, -6, 8 * j + 3, 8 * j + 3, 'air')
    T(-1, 1, -10, -3, -3, -1, 'stone_bricks')
    T(0, 0, -8, -7, -1, -1, 'air'); T(0, 0, -8, -2, -2, -2, 'ladder'); T(0, 0, -1, -1, -2, -2, 'spruce_trapdoor'); T(-1, 1, -2, -2, -3, -1, 'stone_bricks'); T(0, 0, -2, -2, -2, -2, 'ladder')
    for u in (10, 11): T(u, u, 0, 0, 0, 0, 'spruce_fence_gate')                                  # the ranch gate
    for x, y, z, a, b in f['lots']: g[x + int(-b) * 3 + a, y, z + a * 3 + b] = at('lectern|' + {(0, -1): 'north', (0, 1): 'south', (1, 0): 'east', (-1, 0): 'west'}[(int(a), int(b))])          # the desk by each lot
    assert not g[o[0] - L:o[0] + R + 1, G + 2:, o[2]:o[2] + D].any(), ('something hangs over the field', k)
    return names, g, o, (L, R, D), f, json.loads(str(f['goals'])), at
def places(names, g, o, goals, gate, rank, at):                                                    # where people stand: near what they are for, on a floor, with room for the head, no two together
    G = o[1]; free = np.isin(g, [i for i, n in enumerate(names) if n == 'air']); bad = [i for i, n in enumerate(names) if n.split('|')[0] in SOFT + ('farmland',) or '|' in n]; used = []
    def near(p, r=6, gap=2):
        p = [int(round(v)) for v in p]; best = None
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                x, y, z = p[0] + dx, p[1], p[2] + dz
                if not (1 < x < g.shape[0] - 2 and 1 < z < g.shape[2] - 2) or not free[x, y:y + 3, z].all() or g[x, y - 1, z] in bad or -FIELD[rank][0] - 2 <= x - o[0] <= PEN[rank][0] + 1 and -4 < z - o[2] <= FIELD[rank][2]: continue
                if any(abs(x - a) < gap and abs(z - b) < gap for a, _, b in used): continue
                if best is None or dx * dx + dz * dz < best[0]: best = (dx * dx + dz * dz, (x, y, z))
        assert best, (rank, p); used.append(best[1]); return best[1]
    P = {}; gx, gy, gz = (int(v) for v in gate); mh = goals['main heart']; wh = goals['wall heart']; back = lambda p: [p[0] - o[0], p[1] - o[1], p[2] - o[2]]
    P['landing'] = near((gx, gy, gz + 1), 3)
    for dx in sorted((*range(-26, -3), *range(4, 27)), key=lambda v: (abs(v), v)):                                                # the golden ring that leads home
        for dz in range(0, 26):
            x, z = gx + dx, gz + dz; q = g[x - 1:x + 2, G - 1, z - 1:z + 2]
            if 'ret' not in P and z > 1 and free[x - 1:x + 2, G:G + 3, z - 1:z + 2].all() and not np.isin(q, bad).any() and (q > 0).all(): P['ret'] = (x, G, z); q[:] = at('raw_gold_block'); q[1, 1] = at('smooth_stone'); used.append((x, G, z))
    assert 'ret' in P, rank
    P['home'] = near(mh); P['ws'] = near(goals['waystone'], 8); P['wsLand'] = near(P['ws'], 4)
    want = {'steward': (mh, 1), 'smith': (goals['smithy'], 1), 'herald': (goals.get('notice house'), 2), 'merchant': (goals.get('market'), 3), 'artifact_smith': (goals.get('alchemist'), 4), 'guard_a': ((gx - 4, gy, wh[2] - 8), 2), 'guard_b': ((gx + 4, gy, wh[2] - 8), 2), 'guard_c': ((mh[0] - 5, mh[1], mh[2]), 5), 'guard_d': ((mh[0] + 5, mh[1], mh[2]), 5)}
    P['staff'] = {k: back(near(p, 10)) for k, (p, r) in want.items() if rank >= r}
    return {k: v if k == 'staff' else back(v) for k, v in P.items()} | {'heart': back([round(v) for v in mh]), 'wallHeart': back([round(v) for v in wh])}
def siege(names, g, o, f, k):                                                                       # a siege: where each heart can be struck from, where its guards stand, and the stops on the way in
    shut = g.copy(); bar = names.index(next(n for n in names if n.startswith('iron_bars')))
    for p in f['bars']: shut[tuple(p)] = bar
    start = tuple(int(v) for v in f['gate']); out = {}; H = {bool(h[0]): [int(v) for v in h[1:]] for h in f['hearts']}; A, B = walk.flood(names, shut, start), walk.flood(names, g, start); flat = lambda F, p: all((p[0] + a, p[1], p[2] + b) in F for a in (-1, 0, 1) for b in (-1, 0, 1)); back = lambda p: [int(p[i]) - int(o[i]) for i in range(3)]
    for key, F in ((True, A), (False, B)):
        if key not in H: continue
        x, y, z, e, top = H[key]; cells = [p for p in F if abs(p[1] - y) < 3 and np.hypot(p[0] - x, p[2] - z) < 20 and flat(F, p)]
        rim = lambda p: max(abs(p[0] - x), abs(p[2] - z)); weak = []
        for p in sorted(cells, key=lambda p: (rim(p), F[p])):
            if rim(p) < e + 2 or rim(p) > e + 7: continue
            if all(np.hypot(p[0] - a[0], p[2] - a[2]) > max(3, e) for a in weak): weak.append(p)
            if len(weak) == 4: break
        post = []
        for p in sorted(cells, key=lambda p: abs(np.hypot(p[0] - x, p[2] - z) - e - 7)):
            if all(np.hypot(p[0] - a[0], p[2] - a[2]) > 2.5 for a in post + weak): post.append(p)
            if len(post) == 8: break
        assert len(weak) > 1 and len(post) >= 4, (k, key, len(weak), len(post)); out['wall' if key else 'main'] = {'box': [*back((x - e - 1, y, z - e - 1)), *back((x + e + 1, top, z + e + 1))], 'weak': [back(p) for p in weak], 'post': [back(p) for p in post]}
    mx, my, mz, *_ = H[False]; goal = min(B, key=lambda p: abs(p[0] - mx) + abs(p[2] - mz) + 3 * abs(p[1] - my)); rev = walk.flood(names, g, goal); L = B[goal]; out['mid'] = []; n = (0, 0, 0, 1, 1, 2, 2, 3)[k]; lead = min(B[p] for p in B if p[2] > f['bars'][0][2] + 3)
    for i in range(n):
        w = lead + (L - lead) * (i + 1) / (n + 1); near = [p for p in B if p in rev and abs(B[p] - w) < 12 and flat(B, p)]; c = min(near, key=lambda p: abs(B[p] - w) + abs(rev[p] - (L - w)) * 2); post = []
        for p in sorted((p for p in B if abs(p[0] - c[0]) < 9 and abs(p[2] - c[2]) < 9 and abs(p[1] - c[1]) < 3 and flat(B, p)), key=lambda p: abs(np.hypot(p[0] - c[0], p[2] - c[2]) - 4)):
            if all(np.hypot(p[0] - a[0], p[2] - a[2]) > 2.5 for a in post): post.append(p)
            if len(post) == 5: break
        out['mid'].append({'at': back(c), 'post': [back(p) for p in post]})
    return out
if __name__ == '__main__':
    src, out = sys.argv[1:3]; MATS = ['air']; TIERS = [None]; fields = None
    for k in range(1, 8):
        names, g, o, F, f, goals, at = load(src, k); war = siege(names, g, o, f, k); P = places(names, g, o, goals, f['gate'], k, at)
        full = np.zeros(len(names), bool); full[[i for i, n in enumerate(names) if '|' not in n and n not in SOFT and 'leaves' not in n and 'glass' not in n and n != 'farmland']] = True
        s = np.pad(full[g], 1); hid = s[1:-1, 1:-1, 1:-1] & s[2:, 1:-1, 1:-1] & s[:-2, 1:-1, 1:-1] & s[1:-1, 2:, 1:-1] & s[1:-1, :-2, 1:-1] & s[1:-1, 1:-1, 2:] & s[1:-1, 1:-1, :-2]
        g[hid & ~np.isin(g, [i for i, n in enumerate(names) if n in ('grass_block', 'dirt')])] = at('stone')            # what nobody sees is plain stone
        soil = {(u, q): names[g[o[0] + u, o[1] - 1, o[2] + q]] for u in range(-F[0], F[1] + 1) for q in range(F[2])}; assert all((v == 'farmland') == (plot(*p) == 2) for p, v in soil.items())
        for n in names:
            if n not in MATS: MATS.append(n)
        m = np.array([MATS.index(n) for n in names], np.uint16)[g]; late = np.isin(m, [i for i, n in enumerate(MATS) if n.split('|')[0] in LATE]); ys = np.nonzero(m.any((0, 2)))[0]; y0, y1 = int(ys[0]), int(ys[-1]); xs, zs = (np.nonzero(m.any(v))[0] for v in ((1, 2), (0, 1))); m = m[xs[0]:xs[-1] + 1, :, zs[0]:zs[-1] + 1]; late = late[xs[0]:xs[-1] + 1, :, zs[0]:zs[-1] + 1]; x0, z0 = int(xs[0]) - o[0], int(zs[0]) - o[2]; T = []; nb = 0
        for a in range(x0 // 64, (x0 + m.shape[0] - 1) // 64 + 1):
            for b in range(z0 // 64, (z0 + m.shape[2] - 1) // 64 + 1):
                X, Z = a * 64 - x0, b * 64 - z0; q = [np.zeros((64, y1 - y0 + 1, 64), np.uint16) for _ in (0, 1)]; xa, xb, za, zb = max(X, 0), min(X + 64, m.shape[0]), max(Z, 0), min(Z + 64, m.shape[2])
                for i in (0, 1): q[i][xa - X:xb - X, :, za - Z:zb - Z] = np.where(late[xa:xb, y0:y1 + 1, za:zb] == bool(i), m[xa:xb, y0:y1 + 1, za:zb], 0)
                c = [list(boxes(v)) for v in q]; nb += len(c[0]) + len(c[1])
                if c[0] or c[1]: T.append([a, b, code(c[0]), code(c[1])])
        top = [y - y0 for y in (y0, y1)]; js = f'// made by tools/temple/keep_pack.py: castle {k}, tile by tile: [tile x, tile z, solid parts, parts laid last]\nexport default {json.dumps(T, separators=(",", ":"))};\n'; open(f'{out}/fief_plan_{k}.js', 'w').write(js)
        TIERS.append({'lo': [x0, y0 - o[1], z0], 'hi': [x0 + m.shape[0] - 1, y1 - o[1], z0 + m.shape[2] - 1], 'field': F, 'pen': PEN[k], 'rooms': ROOMS[k], 'lots': [[int(x) - o[0], int(y) - o[1], int(z) - o[2], [(0, -1), (0, 1), (1, 0), (-1, 0)].index((int(a), int(b)))] for x, y, z, a, b in f['lots']], 'soil': sum(v == 'farmland' for v in soil.values()), 'siege': war, 'bars': [[int(v) - e for v, e in zip(p, o)] for p in f['bars']], **P})
        print(k, 'tiles', len(T), 'boxes', nb, 'KB', len(js) // 1024, TIERS[-1]['lo'], TIERS[-1]['hi'], 'soil', TIERS[-1]['soil'], flush=True)
    B = {}
    for kind, fn in keeps.SHOPS.items():                                                          # the buildings, each looking four ways, measured from the middle of the lot's street side
        B[kind] = []
        for n in ((0, -1), (0, 1), (1, 0), (-1, 0)):
            s = keeps.Castle(4, 32, 40, 1); fn(keeps.Lot(s, 32, 32, n, s.G)); names, g = keeps.names_of(s); [MATS.append(v) for v in names if v not in MATS]; m = np.array([MATS.index(v) for v in names], np.uint16)[g][:64, s.G - 2:, :64]; late = np.isin(m, [i for i, v in enumerate(MATS) if v.split('|')[0] in LATE]); B[kind].append([code(list(boxes(np.where(late == bool(i), m, 0)))) for i in (0, 1)])
    print('buildings', {k: sum(len(q) for f in v for q in f) for k, v in B.items()}, 'blocks', len(MATS))
    open(f'{out}/fief_build.js', 'w').write('// made by tools/temple/keep_pack.py: what can stand on a lot; four facings (-z, +z, +x, -x); origin 32, two below the ground, 32\nexport default ' + json.dumps(B, separators=(',', ':')) + ';\n')
    open(f'{out}/fief_data.js', 'w').write('// made by tools/temple/keep_pack.py\nexport const MATS = ' + json.dumps([bedrock(n) for n in MATS], separators=(',', ':')) + ';\nexport const TIERS = ' + json.dumps(TIERS, separators=(',', ':')) + ';\n')
