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
L = 6.5                                      # (length of the dash, blocks)
LOOPS = 2.5
BETA = math.radians(35)                      # (how far the loops lean out of the dash's vertical plane)
TEX = 64
DEBUG = True                                 # (stage one: flat colours per layer and face, to judge the shape alone)

# name, segments, radius x, width (blocks), phase (rad), offset along the loops' normal (blocks), time lag (s), start s, twist amp (deg), colour row
STRANDS = [
    ("main",   72, 1.00, 0.50, 0.0,  0.00, 0.00, 0.00, 70, 0),
    ("second", 56, 0.78, 0.22, 0.5,  0.22, 0.04, 0.04, 80, 1),
    ("thread", 44, 1.16, 0.08, -0.6, -0.2, 0.02, 0.15, 90, 2),
]


def _ease_out(x): x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 2
def _ease_in(x): x = min(max(x, 0.0), 1.0); return x * x


def head(t): return _ease_out(t / 0.5)                     # (how far along the curve the water has run)
def tail(t): return _ease_in((t - 0.5) / 0.55)             # (how far it has drained from the start)


def axes():
    f = np.array([0.0, 0.0, -1.0]); u = np.array([0.0, 1.0, 0.0]); l = np.array([1.0, 0.0, 0.0])
    n = math.cos(BETA) * l + math.sin(BETA) * (-f)           # (the loops' normal: leaning out to the right and back)
    d = np.cross(u, n); d /= np.linalg.norm(d)
    if d @ f < 0: d = -d                                       # (in the loops' plane, pointing on along the dash)
    return f, u, n, d


def point(s, t, st):
    """Where strand `st` runs at curve parameter s (0 the spear, 1 the end of the dash) at time t, in blocks (render space)."""
    _, _, rx, _, ph, off, lag, _, _, _ = st
    f, u, n, d = axes(); tt = t - lag
    grow = 0.82 + 0.18 * _ease_out(tt / 0.6)                  # (the rings opening out as they form)
    R = 1.3 * rx * grow * (0.5 + 0.5 * math.sin(math.pi * min(max(s, 0), 1)) ** 0.5)
    phi = 2 * math.pi * LOOPS * s + ph
    c = f * (0.6 + L * s) + u * (0.2 + 1.3 * rx * grow * (0.5 + 0.5 * math.sin(math.pi * min(max(s, 0), 1)) ** 0.5))             # (the rings' centres, running along the dash)
    return c + R * (math.sin(phi) * d - math.cos(phi) * u) + n * off


def frame(s, t, st):
    """The card's axes at s: along the curve (z), across the ribbon (x), its face (y); twisted along the ribbon."""
    e = 1e-3; T = point(s + e, t, st) - point(s - e, t, st); T /= np.linalg.norm(T)
    _, u, n, _ = axes()
    N0 = n - (n @ T) * T; N0 /= np.linalg.norm(N0)
    tw = math.radians(st[8]) * math.sin(2 * math.pi * 1.3 * s + st[4])
    N = math.cos(tw) * N0 + math.sin(tw) * np.cross(T, N0)
    X = np.cross(N, T)
    return np.stack([X, N, T], axis=1)


def euler(R):
    """(rx, ry, rz) for rig._rot (Rz . Ry . Rx of -rx, -ry, rz) giving R."""
    b = -math.asin(max(-1.0, min(1.0, R[2, 0]))); a = math.atan2(R[2, 1], R[2, 2]); c = math.atan2(R[1, 0], R[0, 0])
    return [-math.degrees(a), -math.degrees(b), math.degrees(c)]


def _segs(st):
    n, s0 = st[1], st[7]
    return [(s0 + (1 - s0) * i / n, (1 - s0) / n) for i in range(n)]


def geometry():
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    for st in STRANDS:
        name, _, _, wid, *_rest = st; row = st[9]
        for i, (s, ds) in enumerate(_segs(st)):
            ln = np.linalg.norm(point(s + ds, 0.6, st) - point(s, 0.6, st)) * 16      # (a card as long as its stretch of curve)
            w = wid * 16 * (0.35 + 0.65 * math.sin(math.pi * min(1, (i + 0.5) / len(_segs(st)) * 1.15)) ** 0.4)
            bones.append({"name": f"{name}{i}", "parent": "root", "pivot": [0, 0, 0], "cubes": [{
                "origin": [-w / 2, -0.05, -0.15 * ln], "size": [w, 0.1, ln * 1.3],
                "uv": {"up": {"uv": [0, row * 16], "uv_size": [16, 8]}, "down": {"uv": [16, row * 16], "uv_size": [16, 8]}}}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_coil", "texture_width": TEX, "texture_height": TEX,
                        "visible_bounds_width": 12, "visible_bounds_height": 6, "visible_bounds_offset": [0, 1.5, -4]},
        "bones": bones}]}


def _unwrap(seq):
    out = [seq[0]]
    for v in seq[1:]:
        out.append([b + 360 * round((a - b) / 360) for a, b in zip(out[-1], v)])
    return out


def animation():
    bones = {}
    for st in STRANDS:
        name = st[0]; lag = st[6]
        for i, (s, ds) in enumerate(_segs(st)):
            pos, rot, sc = [], [], []
            for t in TIMES:
                p = point(s, t, st) * 16 * FX
                pos.append([round(x, 3) for x in p]); rot.append(euler(frame(s + ds / 2, t, st)))
                grow = min(max((head(t - lag) - s) / ds, 0.0), 1.0)
                thin = min(max((s - tail(t - lag)) / 0.12, 0.0), 1.0)
                sc.append([round(thin, 3), 1, round(grow, 3)] if grow > 0 and thin > 0 else [0, 0, 0])
            rot = [[round(x, 2) for x in r] for r in _unwrap(rot)]
            key = lambda vals: {f"{t:.2f}": v for t, v in zip(TIMES, vals)}
            bones[f"{name}{i}"] = {"position": key(pos), "rotation": key(rot), "scale": key(sc)}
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
