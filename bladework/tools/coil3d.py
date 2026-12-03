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
TEX = 64
DEBUG = True                                 # (stage one: flat colours per layer and face, to judge the shape alone)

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


def geometry():
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    for st in STRANDS:
        name, _, _, wid = st[:4]; row = st[10]; segs = _segs(st)
        for i, (s, ds) in enumerate(segs):
            ln = np.linalg.norm(point(s + ds, 0.5, st) - point(s, 0.5, st)) * 16      # (a card as long as its stretch of curve)
            w = wid * 16 * (0.2 + 0.8 * math.sin(math.pi * (i + 0.5) / len(segs)) ** 0.4)   # (tapering to both ends)
            bones.append({"name": f"{name}{i}", "parent": "root", "pivot": [0, 0, 0], "cubes": [{
                "origin": [-w / 2, -0.05, -0.08 * ln], "size": [w, 0.1, ln * 1.16],
                "uv": {"up": {"uv": [0, row * 16], "uv_size": [16, 8]}, "down": {"uv": [16, row * 16], "uv_size": [16, 8]}}}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_coil", "texture_width": TEX, "texture_height": TEX,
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
    img = np.zeros((TEX, TEX, 4), np.uint8); img[..., 3] = 255
    cols = [((70, 200, 245), (16, 50, 140)), ((245, 150, 40), (130, 70, 20)), ((250, 250, 250), (150, 150, 160))]
    for r, (front, back) in enumerate(cols):
        img[r * 16:r * 16 + 8, 0:16, :3] = front; img[r * 16:r * 16 + 8, 16:32, :3] = back
        for c in (0, 15, 16, 31): img[r * 16:r * 16 + 8, c, :3] = 10   # (a dark line down each long edge: the ribbon's edges read)
    return Image.fromarray(img, "RGBA")


def write(rp, bp, root=None):
    geo, tex, anim = geometry(), texture(), animation()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_azure_coil.geo.json"), "w"))
    tex.save(os.path.join(rp, "textures", "entity", "bw_azure_coil.png"))
    json.dump(anim, open(os.path.join(rp, "animations", "bw_azure_coil.animation.json"), "w"))
