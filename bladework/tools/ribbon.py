"""Slash ribbons as real meshes. Each stroke is a flat pixel-art strip modelled in the player's own model space
(1/16 block; front = -z, the player's right = -x), split into angular sectors that an animation shows from tail
to head and then hides from the tail. A dummy entity carrying the mesh is summoned at the player with the same
yaw, so the strip lies exactly where the blade travels and grows the way the blade moves."""
import math
import numpy as np

CELL = 2.0            # one pixel of the strip, in model units (1/8 block)
SECTORS = 14
PALETTE = [(255, 255, 255), (255, 196, 205), (255, 70, 95), (255, 28, 52), (205, 8, 40), (128, 0, 26), (255, 90, 180), (255, 150, 60)]
WHITE, PALE, BRIGHT, RED, CRIMSON, DEEP, PINK, ORANGE = range(8)

# name: plane ("h" = horizontal, "v" = vertical fore-aft), centre (right, up, forward) in blocks, start direction in the
# plane, radius, sweep degrees, mirror (left-to-right instead of right-to-left), draw time and how long each part stays
STROKES = {
    "r2l":  dict(plane="h", c=(0.0, 1.25, 0.3), start=(0.85, -0.5), r=2.9, sweep=200, mirror=False, time=0.15, hold=0.2),
    "l2r":  dict(plane="h", c=(0.0, 1.30, 0.3), start=(0.85, -0.5), r=2.9, sweep=200, mirror=True, time=0.15, hold=0.2),
    "spin": dict(plane="h", c=(0.0, 1.25, 0.0), start=(1.0, 0.0), r=3.3, sweep=360, mirror=False, time=0.3, hold=0.2),
    "down": dict(plane="v", c=(0.2, 1.40, 0.6), start=(0.8, -0.6), r=3.3, sweep=150, mirror=False, time=0.15, hold=0.22),
}

def _noise(rows, cols, seed):
    rng = np.random.default_rng(seed); g = rng.random((rows, cols))
    def at(a, b):       # a, b in 0..1, bilinear
        x, y = a * (rows - 1), b * (cols - 1); i, j = int(x), int(y); i2, j2 = min(i + 1, rows - 1), min(j + 1, cols - 1); fx, fy = x - i, y - j
        return g[i, j] * (1 - fx) * (1 - fy) + g[i2, j] * fx * (1 - fy) + g[i, j2] * (1 - fx) * fy + g[i2, j2] * fx * fy
    return at

def colour(u, d, strand, flame):
    """Palette index for a point of the stroke (u: 0 tail .. 1 head, d: 0 outer edge .. 1 inner edge), or None if empty."""
    width = min(1.0, u / 0.6) ** 0.75 * min(1.0, (1 - u) / 0.4) ** 0.6 if 0 < u < 1 else 0
    if width <= 0: return None, 0
    return width, flame

def build(name):
    S = STROKES[name]; R = S["r"]; W = 1.25                       # W: stroke width in blocks at its thickest
    sx, sz = S["start"]; n = math.hypot(sx, sz); sx, sz = sx / n, sz / n
    tx, tz = (-sz, sx) if sx > 0 or True else (sz, -sx)           # a quarter turn on from the start, towards "forward"
    if tz < 0: tx, tz = -tx, -tz
    strand, flame = _noise(40, 7, 3), _noise(2, 30, 5)
    span = int((R + 0.3) / (CELL / 16)) + 1
    cells = {i: [] for i in range(SECTORS)}
    for gi in range(-span, span + 1):
        for gj in range(-span, span + 1):
            a, b = (gi + 0.5) * CELL / 16, (gj + 0.5) * CELL / 16           # position in the plane, blocks from the centre
            r = math.hypot(a, b)
            if r > R + 0.2 or r < R - W - 0.1: continue
            ang = math.degrees(math.atan2(a * tx + b * tz, a * sx + b * sz)) % 360
            if ang > S["sweep"]: continue
            u = ang / S["sweep"]
            ring = S["sweep"] >= 360
            shape = 1.0 if ring else min(1.0, u / 0.6) ** 0.75 * min(1.0, (1 - u) / 0.4) ** 0.6
            width = W * shape * (0.72 + 0.4 * flame(0, u))                  # ragged, flame-like inner edge
            line = abs(r - (R + 0.14)) < 0.045 and (ring or 0.04 < u < 0.97)      # thin outer line running ahead of the stroke
            if width <= 0.05 and not line: continue
            d = (R - r) / max(width, 1e-6)
            if not line and not (0 <= d <= 1): continue
            st = strand(min(1, max(0, d)), u)
            if line: idx = WHITE if (gi + gj) % 3 else PALE
            else:
                if not ring and st < 0.8 - u * 1.5 - (1 - d) * 0.3: continue      # the tail and the inner side break into strands
                if d < 0.09: idx = WHITE
                elif d < 0.2: idx = PALE if st > 0.45 else BRIGHT
                elif st > 0.78 and 0.25 < d < 0.75: idx = PALE                   # white-hot wisps inside the stroke
                elif d > 0.82: idx = DEEP
                elif st > 0.6: idx = BRIGHT
                elif st > 0.42: idx = RED
                elif st > 0.25: idx = CRIMSON if d < 0.6 else PINK
                else: idx = DEEP
            cells[min(SECTORS - 1, int(u * SECTORS))].append((a, b, idx))
    cx, cy, cz = S["c"]; bones = [{"name": "root", "pivot": [0, 0, 0]}]; count = 0
    for i, lst in cells.items():
        cubes = []
        for a, b, idx in lst:
            if S["plane"] == "h":          # a: to the player's right, b: forward
                right, up, fwd = cx + (-a if S["mirror"] else a), cy, cz + b
                X, Y, Z = -right * 16, up * 16, -fwd * 16
                cubes.append({"origin": [round(X - CELL / 2, 2), round(Y, 2), round(Z - CELL / 2, 2)], "size": [CELL, 0, CELL],
                              "uv": {"up": {"uv": [idx, 0], "uv_size": [1, 1]}, "down": {"uv": [idx, 0], "uv_size": [1, 1]}}})
            else:                           # a: up, b: forward
                right, up, fwd = cx, cy + a, cz + b
                X, Y, Z = -right * 16, up * 16, -fwd * 16
                cubes.append({"origin": [round(X, 2), round(Y - CELL / 2, 2), round(Z - CELL / 2, 2)], "size": [0, CELL, CELL],
                              "uv": {"east": {"uv": [idx, 0], "uv_size": [1, 1]}, "west": {"uv": [idx, 0], "uv_size": [1, 1]}}})
        count += len(cubes)
        bones.append({"name": f"s{i}", "parent": "root", "pivot": [0, round(cy * 16, 2), 0], "cubes": cubes})
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.bw.ribbon.{name}", "texture_width": len(PALETTE), "texture_height": 1,
                        "visible_bounds_width": 10, "visible_bounds_height": 8, "visible_bounds_offset": [0, 2, 0]},
        "bones": bones}]}
    # each sector pops in when the blade reaches it and pops out a little later: drawn head-first, wiped from the tail
    anim_bones = {}
    key = lambda t: f"{t:.3f}"
    for i in range(SECTORS):
        t0 = S["time"] * i / SECTORS; t1 = t0 + S["hold"]
        k = {"0.0": [0, 0, 0]}
        if t0 > 0.002: k[key(t0 - 0.001)] = [0, 0, 0]
        k[key(t0)] = [1, 1, 1]; k[key(t1)] = [1, 1, 1]; k[key(t1 + 0.03)] = [0.55, 0.55, 0.55]; k[key(t1 + 0.06)] = [0, 0, 0]
        if i == 0: k = {"0.0": [1, 1, 1], key(t1): [1, 1, 1], key(t1 + 0.03): [0.55, 0.55, 0.55], key(t1 + 0.06): [0, 0, 0]}
        anim_bones[f"s{i}"] = {"scale": k}
    length = S["time"] + S["hold"] + 0.1
    anim = {"animation_length": round(length, 3), "bones": anim_bones}
    return geo, anim, count, length
