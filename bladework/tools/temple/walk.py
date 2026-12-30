"""Can a player walk from the landing to the round hall? One block up, three down, and jumps over a gap of up to two. usage: walk.py <temple.npz>"""
import sys, numpy as np
from collections import deque
d = np.load(sys.argv[1]); g = d['grid']; n = [str(v) for v in d['names']]; soft = [i for i, v in enumerate(n) if v == 'air' or v.startswith(('lantern', 'iron_chain'))]; free = np.isin(g, soft); X, Y, Z = g.shape
ok = np.zeros_like(free); ok[:, 1:-1] = free[:, 1:-1] & free[:, 2:] & ~free[:, :-2]; start = next((96, y, 14) for y in range(80, 100) if ok[96, y, 14]); far = {start: 0}; q = deque([start])
while q:
    x, y, z = p = q.popleft()
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        for r in (1, 2, 3):
            a, c = x + dx * r, z + dz * r
            if not (0 <= a < X and 0 <= c < Z) or not (free[a, y, c] or r == 1 and free[a, y + 1, c]): break
            for b in (y + 1, y, y - 1, y - 2, y - 3):
                if 0 < b < Y - 1 and ok[a, b, c] and (b <= y or free[x, y + 2, z]) and (r == 1 or b <= y) and (a, b, c) not in far: far[(a, b, c)] = far[p] + r; q.append((a, b, c)); break
            if r == 1 and ok[a, y, c]: break
goal = {'gate': (96, 97), 'court': (96, 140), 'church': (96, 190), 'hall': (96, 260), 'chapter house': (47, 204), 'cloister': (47, 130), 'wall walk': (33, 180)}
for k, (a, c) in goal.items(): e = [(v, p) for p, v in far.items() if abs(p[0] - a) < 2 and abs(p[2] - c) < 2]; print(f'{k:14}', f'{min(e)[0]} blocks from the start, at height {min(e)[1][1]}' if e else 'NOT REACHED')
