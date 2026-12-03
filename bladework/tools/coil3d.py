"""The Azure Dragon Spear's sneak + attack (bw:azure_coil): coiling streams of water wound round the dash.

One Blockbench model, its whole motion baked into one animation; the script only sets where it stands and which way it
faces. The water is built in layers, each a ribbon of thin cards laid along one 3D curve:
  main    - the broad band, the body of the water
  second  - a narrower band riding inside it, a little behind
  thread  - a thin strand outside, scattering at the end
Each curve loops forward over the top as it runs along the dash (a stretched cycloid), its loops leaning out to one side
so they read as rings from behind and from the side alike; each ribbon twists along its length to show both faces.
Every card is its own bone under the root, keyed in place along the curve (no chains: nothing to stair-step), revealed
from its back edge as the head runs past and thinned away from the tail.

Model space: Blockbench units (16 per block); the dash runs along render -z (the entity's facing), up is +y.
"""
import json, math, os, zipfile
import numpy as np
from PIL import Image
from rig import _rot

FX = np.array([-1.0, 1.0, 1.0])
DT = 0.05                                    # (key spacing)
END = 1.1                                    # (the whole effect, seconds)
TIMES = [round(k * DT, 3) for k in range(int(END / DT) + 1)]
L = 6.0                                      # (length of the dash, blocks)
LOOPS = 2.5
BETA = math.radians(60)                      # (how far the loops lean out of the dash's vertical plane)
TEX = 64                                     # (the atlas, nominal: each ribbon painted as one long strip down it)
TEXH = 512
K = 2                                        # (painted at K x: finer lines)
DEBUG = False                                # (stage one: flat colours per layer and face, to judge the shape alone)

# name, segments, radius x, width (blocks), phase (rad), offset along the loops' normal (blocks), time lag (s), start s, twists, spin (rev/s), colour row
STRANDS = [
    ("main",   56, 1.00, 0.46, 0.0,  0.00,  0.00, 0.08, 1.0, 1.0, 0),
    ("second", 44, 0.72, 0.22, 1.0,  0.45,  0.07, 0.10, 1.5, 1.3, 1),
    ("thread", 36, 1.25, 0.12, -0.6, -0.45, 0.03, 0.14, 0.0, 1.6, 2),
]
TH = 0.42                                    # (the water's head reaches the end of the curve, s)
TD = 0.5                                     # (the wielder's dash, s)
HOLD = 0.65                                  # (it holds, wound round, until here; then uncoils and drains)
DRAIN = 0.45


def _ease_out(x): x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 2
def _ease_in(x): x = min(max(x, 0.0), 1.0); return x * x


def head(t): return _ease_out(t / TH)                      # (how far along the curve the water has run)
def tail(t): return _ease_in((t - HOLD) / DRAIN)           # (how far it has drained from the start)
def dash(t): return _ease_out(t / TD)                      # (how far the wielder has gone)
def head_inv(h): return (1 - math.sqrt(max(0.0, 1 - min(h, 1.0)))) * TH
def tail_inv(h): return HOLD + DRAIN * math.sqrt(min(max(h, 0.0), 1.0))


def axes():
    f = np.array([0.0, 0.0, -1.0]); u = np.array([0.0, 1.0, 0.0]); l = np.array([1.0, 0.0, 0.0])
    n = math.cos(BETA) * l + math.sin(BETA) * (-f)           # (the loops' normal: leaning out to the right and back)
    d = np.cross(u, n); d /= np.linalg.norm(d)
    if d @ f < 0: d = -d                                       # (in the loops' plane, pointing on along the dash)
    return f, u, n, d


def point(s, t, st):
    """Where strand `st` runs at curve parameter s (0 the spear, 1 the end of the dash) at time t, in blocks (render space)."""
    _, _, rx, _, ph, off, lag, _, _, spin, _ = st
    f, u, n, d = axes(); tt = t - lag
    grow = 0.6 + 0.4 * _ease_out(tt / 0.3)                    # (the rings opening out as they form)
    dr = min(max((t - HOLD + 0.05) / (DRAIN + 0.05), 0.0), 1.0)  # (uncoiling: opening, drifting out, sagging, unwinding)
    R = 1.15 * rx * grow * (1 + 0.15 * _ease_out(tt / 0.4)) * (0.8 + 0.2 * math.sin(math.pi * min(max(s, 0), 1)) ** 0.5) * (1 + 0.5 * dr)
    phi = 2 * math.pi * LOOPS * (1 - 0.3 * dr) * s + ph - 2 * math.pi * spin * tt     # (the loops screwing on along the dash as they turn)
    kick = min(max((s - 0.9) / 0.1, 0.0), 1.0) ** 2                                    # (flung up and out at the end)
    c = f * (1.0 + L * s) + u * (1.15 + 0.85 * rx + 0.5 * kick - 0.6 * dr * dr)
    return c + R * (math.sin(phi) * d - math.cos(phi) * u) + n * (off + (0.5 * dr + 0.5 * kick) * (1 if off >= 0 else -1))


def frame(s, t, st):
    """The card's axes at s: across the ribbon (x), its face (y), along the curve (z); turning over along the ribbon."""
    e = 1e-3; T = point(s + e, t, st) - point(s - e, t, st); T /= np.linalg.norm(T)
    _, u, n, _ = axes()
    N0 = n - (n @ T) * T; N0 /= np.linalg.norm(N0)
    tw = 2 * math.pi * st[8] * s + math.radians(25) * math.sin(2 * math.pi * 1.3 * s + st[4])
    N = math.cos(tw) * N0 + math.sin(tw) * np.cross(T, N0)
    X = np.cross(N, T)
    return np.stack([X, N, T], axis=1)


def _eulers(R):
    b = -math.asin(max(-1.0, min(1.0, R[2, 0]))); a = math.atan2(R[2, 1], R[2, 2]); c = math.atan2(R[1, 0], R[0, 0])
    e1 = [-math.degrees(a), -math.degrees(b), math.degrees(c)]
    e2 = [-(math.degrees(a) + 180), -(180 - math.degrees(b)), math.degrees(c) + 180]   # (the other angles giving the same turn)
    return e1, e2


def euler(R, near=None):
    """(rx, ry, rz) for rig._rot (Rz . Ry . Rx of -rx, -ry, rz) giving R; of its two forms, the one nearest `near`."""
    best = None
    for e in _eulers(R):
        if near is not None: e = [x + 360 * round((p - x) / 360) for x, p in zip(e, near)]
        dd = 0 if near is None else sum((x - p) ** 2 for x, p in zip(e, near))
        if best is None or dd < best[0]: best = (dd, e)
    return best[1]


def _ang(A, B): return math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(A.T @ B) - 1) / 2))))


def _segs(st):
    n, s0 = st[1], st[7]
    return [(s0 + (1 - s0) * i / n, (1 - s0) / n) for i in range(n)]


COLS = {"main": (0, 16, 16), "second": (32, 40, 8), "thread": (48, 52, 4)}     # (front column, back column, width)


def _uv(st, i, n):
    """Card i of n takes the i-th stretch of its ribbon's strip (and the bit it overlaps its neighbours by): the painting
    runs on unbroken from card to card. The up face is the front; its v runs from +z, so it is given flipped."""
    if DEBUG:
        row = st[10]; return {"up": {"uv": [0, row * 16], "uv_size": [16, 8]}, "down": {"uv": [16, row * 16], "uv_size": [16, 8]}}
    fu, bu, w = COLS[st[0]]; vh = TEXH / n; v0 = max(0.0, i * vh - 0.08 * vh); v1 = min(TEXH, (i + 1) * vh + 0.08 * vh)
    return {"up": {"uv": [fu, round(v1, 3)], "uv_size": [w, -round(v1 - v0, 3)]}, "down": {"uv": [bu, round(v0, 3)], "uv_size": [w, round(v1 - v0, 3)]}}


def geometry():
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    for st in STRANDS:
        name, _, _, wid = st[:4]; row = st[10]; segs = _segs(st)
        for i, (s, ds) in enumerate(segs):
            ln = np.linalg.norm(point(s + ds, 0.5, st) - point(s, 0.5, st)) * 16      # (a card as long as its stretch of curve)
            w = wid * 16 * (0.2 + 0.8 * math.sin(math.pi * (i + 0.5) / len(segs)) ** 0.4)   # (tapering to both ends)
            bones.append({"name": f"{name}{i}", "parent": "root", "pivot": [0, 0, 0], "cubes": [{
                "origin": [-w / 2, -0.05, -0.08 * ln], "size": [w, 0.1, ln * 1.16],
                "uv": _uv(st, i, len(segs))}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_coil", "texture_width": TEX, "texture_height": TEX if DEBUG else TEXH,
                        "visible_bounds_width": 12, "visible_bounds_height": 7, "visible_bounds_offset": [0, 1.5, -4]},
        "bones": bones}]}


def _lerp(a, b, f): return [x + (y - x) * f for x, y in zip(a, b)]


def animation():
    bones = {}; worst = 0
    for st in STRANDS:
        name = st[0]; lag = st[6]
        for i, (s, ds) in enumerate(_segs(st)):
            sm = s + ds / 2
            # place and turn: on the 0.05 grid, and between any two keys whose straight blend strays from the true turn, a key more
            keys = []; prev = None
            for t in TIMES:
                e = euler(frame(sm, t, st), prev); keys.append((t, e)); prev = e
            for _ in range(5):
                out = [keys[0]]
                for (t0, e0), (t1, e1) in zip(keys, keys[1:]):
                    tm = (t0 + t1) / 2; em = _lerp(e0, e1, 0.5)
                    if _ang(_rot(*em), frame(sm, tm, st)) > 2 and t1 - t0 > 0.003: out.append((tm, euler(frame(sm, tm, st), em)))
                    out.append((t1, e1))
                keys = out
            for (t0, e0), (t1, e1) in zip(keys, keys[1:]):
                worst = max(worst, _ang(_rot(*_lerp(e0, e1, 0.5)), frame(sm, (t0 + t1) / 2, st)))
            rot = {f"{t:.4f}": [round(x, 1) for x in e] for t, e in keys}
            pos = {f"{t:.4f}": [round(x, 2) for x in point(s, t, st) * 16 * FX] for t, _ in keys}
            # shown: growing from its back edge as the head runs past it, thinning away as the tail drains past it
            ln0 = np.linalg.norm(point(s + ds, 0.5, st) - point(s, 0.5, st))
            def scale(t):
                g = min(max((head(t - lag) - s) / ds, 0.0), 1.0); th = min(max((s - tail(t - lag)) / 0.12, 0.0), 1.0)
                k = np.linalg.norm(point(s + ds, t, st) - point(s, t, st)) / ln0               # (as long as its stretch of curve is now: no gaps as the rings open)
                return [round(th, 3), 1, round(g * k, 3)] if g > 0 and th > 0 else [0, 0, 0]
            ts = sorted({t for t, _ in keys} | {head_inv(s) + lag, head_inv(s + ds) + lag, tail_inv(s - 0.12) + lag, tail_inv(s) + lag,
                         head_inv(s) + lag - 0.001, tail_inv(s) + lag + 0.001})
            sc = {f"{t:.4f}": scale(t) for t in ts if 0 <= t <= END}
            bones[f"{name}{i}"] = {"position": pos, "rotation": rot, "scale": sc}
    animation.worst = worst
    return {"format_version": "1.8.0", "animations": {"animation.bw.azure_coil.coil": {"animation_length": END, "bones": bones}}}


def texture():
    return _debug_texture() if DEBUG else _paint()


def _debug_texture():
    img = np.zeros((TEX, TEX, 4), np.uint8); img[..., 3] = 255
    cols = [((70, 200, 245), (16, 50, 140)), ((245, 150, 40), (130, 70, 20)), ((250, 250, 250), (150, 150, 160))]
    for r, (front, back) in enumerate(cols):
        img[r * 16:r * 16 + 8, 0:16, :3] = front; img[r * 16:r * 16 + 8, 16:32, :3] = back
        for c in (0, 15, 16, 31): img[r * 16:r * 16 + 8, c, :3] = 10   # (a dark line down each long edge: the ribbon's edges read)
    return Image.fromarray(img, "RGBA")


# The painting, in the Azure Dragon cut's own manner (its palette, waterstyle.py), drawn afresh for a ribbon: across the
# ribbon (x, 0 at its lit edge) an ink line, a white line, a cyan line, then strands of royal blue, deep blue and navy
# running along it (y) side by side with thin dark gaps, meandering, starting and ending; at the far edge they fray and
# peel off; white foam wraps round the ribbon here and there; its head breaks into foam, its tail splinters into strands.
from waterstyle import INK, NAVY, DARK, BASE, HI, SKYC, WHITE, FOAMSH, _noise


def _strip(W, seed, nstr, front, edge_white=True, wraps=True, fray=0.3):
    H_ = TEXH; yy, xx = (np.mgrid[0:H_ * K, 0:W * K].astype(float) + 0.5) / K
    img = np.zeros((H_ * K, W * K, 4)); xs = xx / W                                   # (0 the lit edge, 1 the far edge)
    pal = [BASE, DARK, BASE, NAVY, DARK] if front else [DARK, NAVY, DARK, NAVY, NAVY]
    k = xs * nstr + 0.45 * (_noise(yy * 0.025, xs * 3, seed) - 0.5) + 0.25 * np.sin(yy * 0.021 + seed)   # (strands meandering along)
    b = np.floor(k).astype(int); fr = k - b
    col = np.array(pal)[np.mod(b + seed, len(pal))]
    img[..., :3] = col; img[..., 3] = 255
    gap = (fr < 0.16) & (b > 0) & (_noise(yy * 0.04, b * 1.7, seed + 1) > 0.32)          # (thin dark gaps between strands, opening and closing)
    img[gap, :3] = NAVY if front else INK
    hl = (fr > 0.82) & (_noise(yy * 0.06, b * 2.3, seed + 2) > 0.55) & front            # (a broken cyan glint on a strand's lit side)
    img[hl, :3] = HI
    # the lit edge: ink, white, cyan (on the back: ink, cyan)
    e = xx
    if edge_white:
        img[(e >= 0.5) & (e < 1.5), :3] = WHITE if front else HI
        img[(e >= 1.5) & (e < 2.5), :3] = HI if front else BASE
    else:
        img[(e >= 0.5) & (e < 1.5), :3] = HI if front else BASE
    img[e < 0.5, :3] = INK
    # the far edge frays: strands peel away into splinters, gaps go through
    rag = W * (1 - fray * _noise(yy * 0.05, 1.3, seed + 3) ** 1.5)
    cut = (xx > rag) | ((xs > 1 - fray) & gap & (_noise(yy * 0.03, b * 0.9, seed + 4) > 0.5))
    # the tail splinters, the head breaks into foam
    tailcut = yy < 10 * (1 - xs) * _noise(xx * 0.4, 7.7, seed + 5) + 2 * xs * 10 * _noise(xx * 0.9, 3.1, seed + 6)
    cut |= tailcut
    img[cut, 3] = 0
    if wraps:                                                                          # foam wrapping round the ribbon here and there
        for q, y0 in enumerate((70, 190, 300, 410)):
            y0 += 20 * (_noise(np.array([q * 3.1]), np.array([1.0]), seed + 7)[0] - 0.5); hw = 4 + 3 * _noise(np.array([q * 1.7]), np.array([2.0]), seed + 8)[0]
            dy = yy - y0 - 3 * np.sin(xs * math.pi * 1.5 + q) ; m = (np.abs(dy) < hw) & (img[..., 3] > 0)
            img[m, :3] = WHITE if front else FOAMSH
            img[m & (dy > hw * 0.45), :3] = FOAMSH if front else (170, 205, 240)
            img[m & (_noise(xx * 0.5, yy * 0.5, seed + 9 + q) > 0.82), :3] = BASE           # (blue holes in it, as the cut's foam)
            img[(np.abs(np.abs(dy) - hw) < 0.5) & (img[..., 3] > 0), :3] = INK
    head = yy > H_ - 26 + 8 * np.sin(xs * math.pi * 2.3 + seed) - 6 * _noise(xx * 0.3, 5.5, seed + 10)
    hm = head & (img[..., 3] > 0) | (head & (yy < H_ - 4 - 5 * np.abs(np.sin(xx * 0.7 + seed))))
    img[hm, 3] = 255; img[hm, :3] = WHITE if front else FOAMSH
    img[hm & (_noise(xx * 0.45, yy * 0.45, seed + 11) > 0.8), :3] = BASE
    img[head & ~hm, 3] = 0
    # ink round every edge where the water meets nothing
    a = img[..., 3] > 0; edge = a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))
    edge[:, 0] = a[:, 0]; edge[:, -1] = a[:, -1]
    img[edge, :3] = INK
    return img


def _paint():
    a = np.zeros((TEXH * K, TEX * K, 4))
    for name, nstr, ew, fray, seed in (("main", 5, True, 0.35, 1), ("second", 3, True, 0.3, 2), ("thread", 1, True, 0.0, 3)):
        fu, bu, w = COLS[name]
        a[:, fu * K:(fu + w) * K] = _strip(w, seed, nstr, True, ew, name != "thread", fray)
        a[:, bu * K:(bu + w) * K] = _strip(w, seed, nstr, False, ew, name != "thread", fray)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def write(rp, bp, root=None):
    geo, tex, anim = geometry(), texture(), animation()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_azure_coil.geo.json"), "w"))
    tex.save(os.path.join(rp, "textures", "entity", "bw_azure_coil.png"))
    json.dump(anim, open(os.path.join(rp, "animations", "bw_azure_coil.animation.json"), "w"))
