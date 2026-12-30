"""Can a player walk from the entry to every part? One block up, three down, and jumps over a gap of up to two; water may be swum. usage: walk.py <temple.npz>"""
import sys, numpy as np
from collections import deque
SOFT = ('air', 'lantern', 'iron_chain', 'vine', 'water', 'moss_carpet')
def flood(names, g, start):
    X, Y, Z = g.shape; free = np.isin(g, [i for i, v in enumerate(names) if v.split('|')[0] in SOFT]); wet = np.isin(g, [i for i, v in enumerate(names) if v == 'water']); hot = np.isin(g, [i for i, v in enumerate(names) if v == 'lava'])
    ok = np.zeros_like(free); ok[:, 1:-1] = free[:, 1:-1] & free[:, 2:] & (~free[:, :-2] & ~hot[:, :-2] | wet[:, 1:-1]); sx, sy, sz = start; start = next((sx, y, sz) for y in range(sy, Y - 2) if ok[sx, y, sz]); far = {start: 0}; q = deque([start])
    while q:
        x, y, z = p = q.popleft()
        if wet[x, y, z]:
            for b in (y + 1, y - 1):
                if 0 < b < Y - 1 and ok[x, b, z] and (x, b, z) not in far: far[(x, b, z)] = far[p] + 1; q.append((x, b, z))
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for r in (1, 2, 3):
                a, c = x + dx * r, z + dz * r
                if not (0 <= a < X and 0 <= c < Z) or not (free[a, y, c] or r == 1 and free[a, y + 1, c]): break
                for b in (y + 1, y, y - 1, y - 2, y - 3):
                    if 0 < b < Y - 1 and ok[a, b, c] and (b <= y or free[x, y + 2, z]) and (r == 1 or b <= y) and free[a, b:y + 1, c].all() and (a, b, c) not in far: far[(a, b, c)] = far[p] + r; q.append((a, b, c)); break
                if r == 1 and ok[a, y, c]: break
    return far
def report(far, goal):
    miss = 0
    for k, (a, y, c) in goal.items():
        e = [(v, p) for p, v in far.items() if abs(p[0] - a) < 3 and abs(p[2] - c) < 3 and (y is None or y < 0 or abs(p[1] - y) < 4)]; miss += not e; print(f'  {k:16}', f'{min(e)[0]} blocks from the start, at height {min(e)[1][1]}' if e else 'NOT REACHED')
    return miss
if __name__ == '__main__':
    d = np.load(sys.argv[1]); g = d['grid']; n = [str(v) for v in d['names']]
    if 'start' in d: far = flood(n, g, tuple(int(v) for v in d['start'])); goal = {str(k): tuple(int(q) for q in v) for k, v in zip(d['goals'], d['at'])}
    elif g.shape[0] > 400: far = flood(n, g, (210, 60, 10)); goal = {'gate': (210, None, 44), 'lower court': (210, None, 85), 'chapel': (97, None, 100), 'duel ring': (348, None, 96), 'terrace': (210, None, 156), 'quadrangle': (200, None, 252), 'library floor': (212, None, 330), 'fifth gallery': (190, 141, 340), 'refectory': (253, None, 250), 'glass house': (285, None, 260), 'west wing': (170, None, 262), 'observatory': (152, None, 311), 'clock tower': (263, None, 304), 'tree dome': (355, None, 236), 'street': (65, None, 240), 'house': (44, None, 180), 'archive': (210, None, 398)}
    else: far = flood(n, g, (96, 80, 14)); goal = {'gate': (96, None, 97), 'court': (96, None, 140), 'church': (96, None, 190), 'hall': (96, None, 260), 'chapter house': (47, None, 204), 'cloister': (47, None, 130), 'wall walk': (33, None, 180)}
    sys.exit(report(far, goal))
