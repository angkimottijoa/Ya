"""bw:azure_wave - the Azure Dragon's cut as a breaking wave in three dimensions, a Blockbench model with a keyframed
animation, laid along the cut itself.

The model is a full circle of 30 segments round the cut's centre, in the cut's plane (the model's XZ plane; its Y is the
plane's normal). Segment i stands at angle theta_i from where the blade started, the way it swung. Each one is a
cross-section of a breaking wave standing on the blade's line:
  sheet - the water thrown off the blade, lying in the cut's plane and running outward from the blade's line
          (white at the blade, cyan, blue, navy, foam at its outer edge)
  lip   - its outer edge, hinged there, rearing up out of the plane and curling over, then crashing down
  back  - a smaller lip curling to the other side, so the wave has body seen from either side
  foam  - white foam riding the lip, bursting out as it breaks
  drops - teardrops flung outward off the crest, arcing and falling back
Each segment starts as the blade passes it (tail to head, as the painted cut is drawn), runs outward a little, rises,
curls, breaks into foam and sinks; each is a little early or late, taller or lower, so the water is ragged.

The script places it: bw:rx, bw:ry, bw:rz turn the model's plane onto the cut's (start direction onto the model's X,
direction of travel onto its Z); bw:r is the cut's radius in blocks; bw:sweep how far round the cut swung (segments past
it are not shown). Written into the pack (bw:azure_wave) and, for Blockbench, into blockbench/ and
azure_wave_blockbench.zip (File > Open Model: azure_wave.geo.json, then Animation > Import: azure_wave.animation.json).
"""
import json, math, os, random, zipfile
import numpy as np
from PIL import Image
import waterstyle
from waterstyle import Canvas, WHITE

N = 40                                    # segments round the full circle (9 degrees each)
RB = 32                                   # the blade's line: 2 blocks from the centre (scaled by bw:r / 2)
REVEAL = 0.14                              # seconds for the blade to pass 200 degrees: when each segment starts
T = [0.0, 0.08, 0.2, 0.36, 0.55, 0.75, 0.85, 0.95]                             # keyframe times after a segment starts (s)
OUT = [0, 3, 7, 11, 15, 18, 20, 21]                                          # the segment running outward (1/16 block)
SHEET = [0.3, 0.8, 1.05, 1.1, 1.0, 0.8, 0.45, 0.15]                            # the sheet's length outward (x 16)
CURL = [40, 75, 110, 135, 150, 155, 110, 40]                           # the lip rearing out of the plane and curling over
BACK = [-5, -20, -40, -60, -75, -70, -50, -40]                                       # the lip curling to the other side
FOAM = [0.0, 0.0, 0.0, 0.9, 1.3, 0.6, 0.0, 0.0]                              # foam bursting as it breaks
LENGTH = REVEAL * 360 / 200 + T[-1]
TEX = 256
K = 4                                     # (the painting drawn at K x its UV size: smooth curves, not pixel steps; the UVs are fractions of texture_width, so they hold)


def _tile_sheet():
    """The thrown water, tileable left to right; top row at the blade, bottom its outer edge. Cel bands as the painted
    cut has them - white at the blade, pale, cyan, royal blue, navy - with long ink lines flowing along the cut and a
    black edge on its ragged outer silhouette. No foam in it: the foam rides the crest."""
    from waterstyle import INK, NAVY, DARK, BASE, HI, SKYC
    H_, W_ = 64, 128; img = np.zeros((H_, W_, 4)); yy, xx = np.mgrid[0:H_, 0:W_].astype(float); tw = math.tau / W_
    bot = 60 - 3 * np.abs(np.sin(xx * tw * 3)) - 2 * np.sin(xx * tw * 5 + 1)
    w1 = 4 + 1.5 * np.sin(xx * tw * 2); w2 = 11 + 2 * np.sin(xx * tw * 3 + 1); w3 = 17 + 2 * np.sin(xx * tw * 2 + 2); w4 = 38 + 3 * np.sin(xx * tw * 4)
    col = np.select([yy < w1, yy < w2, yy < w3, yy < w4], [0, 1, 2, 3], 4)
    PAL = np.array([WHITE, SKYC, HI, BASE, NAVY]); img[..., :3] = PAL[col]; img[..., 3] = np.where(yy < bot, 255, 0)
    seam = np.zeros(col.shape, bool); seam[1:] = col[1:] != col[:-1]; img[seam & (col >= 3), :3] = DARK
    for y0, ph, k in ((26, 0.0, 3), (46, 2.0, 2)):                         # long ink lines flowing along it
        m = (np.abs(yy - (y0 + 3 * np.sin(xx * tw * k + ph))) < 0.6) & (np.sin(xx * tw * 2 + ph) > -0.5) & (yy < bot); img[m, :3] = INK
    edge = (yy < bot) & (yy >= bot - 1.6); img[edge, :3] = INK                # (inked outer edge)
    return img


def _tile_lip():
    """The crest: blue water from the hinge (bottom row), torn into white foam, teeth and spray along its top. Tileable."""
    cv = Canvas(128, 64); xx, yy = cv.xx, cv.yy; tw = math.tau / 128
    top = 22 + 5 * np.sin(xx * tw * 3) + 3 * np.sin(xx * tw * 7 + 2)
    m = (yy >= top) & (yy < 63.5)
    g = 0.35 + 0.55 * (1 - (yy - top) / np.maximum(63 - top, 1))
    cv.water(m, g, (np.abs(yy - (44 + 3 * np.sin(xx * tw * 4))) < 0.6))
    r_ = random.Random(31)
    for q in range(16):
        x = (q + 0.5) / 16 * 128 + r_.uniform(-2, 2); t_ = 22 + 5 * math.sin(x * tw * 3) + 3 * math.sin(x * tw * 7 + 2)
        cv.clump(x % 128, t_ + 2, 3.2 + r_.random() * 1.6, 3100 + q)
    for q in range(8):
        x = r_.uniform(6, 122); t_ = 22 + 5 * math.sin(x * tw * 3)
        cv.ball(x, t_ - 4 - r_.random() * 8, 1.2 + r_.random() * 1.0, tail=(0, -1))
    return cv.finish(open_sides="x")


def _band(rows, ink_top=False, ink_bot=False, line=None, ragged=0.0, seed=0, wob=0.75, teeth=0.0, arc=2.0, lace=(), ink_w=1.0):
    """One layer's painting, 128 x 32, tileable left to right: cel bands down its width (the top row at its hinge), an
    ink edge along both long edges, optionally a 1px light line and a ragged outer edge."""
    from waterstyle import INK
    H_, W_ = 32, 128; img = np.zeros((H_ * K, W_ * K, 4)); yy, xx = (np.mgrid[0:H_ * K, 0:W_ * K].astype(float) + 0.5) / K; tw = math.tau / W_
    bot = H_ - ragged * (1 + np.sin(xx * tw * 3 + seed)) - ragged * 0.6 * (1 + np.sin(xx * tw * 7 + 2 * seed))
    if teeth:                                                                         # (each segment's slice ending in a rounded tongue: its edge a scallop, not a step)
        f = ((xx % 16) - 8) / 8; bot = bot - teeth * f * f                            # (a shallow arc across the whole card: neighbours' arcs run on into one scalloped curve)
    acc = 0; img[..., :3] = rows[0][1]
    for frac, col in rows:
        cv_ = lambda a_: a_ * H_ + wob * np.sin(xx * tw * 2 + a_ * 5 + seed) + arc * (1 - np.sqrt(np.clip(1 - (((xx % 16) - 8) / 8) ** 2, 0, 1)))   # (curved: a long swell, and each segment's slice bowed)
        y0 = cv_(acc); acc += frac; y1 = cv_(acc)
        m = (yy >= y0) & ((yy < y1) | (acc > 0.999)); img[m, :3] = col
    img[..., 3] = np.where(yy < bot, 255, 0)
    for q, (pos, col, hw) in enumerate(lace):                                         # foam lacing streaking along the face: thin, wavy, broken into runs
        yl = pos * H_ + 3.0 * np.sin(xx * tw + q * 2.1 + seed)                          # (one long swell across eight segments: continuous)
        run = np.sin(xx * tw * 0.8 * 1 + q) * 0 + np.sin(xx * tw * 1 + 1.3 + q) > -0.9
        img[(np.abs(yy - yl) < hw) & run & (yy < bot), :3] = col
    if line: img[(np.abs(yy - (line[0] + 1.0 * np.sin(xx * tw * 3 + seed))) < 0.6) & (yy < bot), :3] = line[1]
    if ink_top: img[yy < ink_w, :3] = INK
    if ink_bot: img[(yy >= bot - ink_w) & (yy < bot), :3] = INK
    return img


def _tile_foam():
    """Torn white foam riding the crest, tileable: scalloped clumps strung along a wavy line, gaps between, drops above."""
    cv = Canvas(128, 64); tw = math.tau / 128; r_ = random.Random(57)
    for q in range(8):                                                                # (big round clouds, merging into one line of foam)
        x = (q + 0.5) / 8 * 128 + r_.uniform(-3, 3); y = 34 + 5 * math.sin(x * tw * 2) + r_.uniform(-4, 4)
        cv.clump(x % 128, y, 11 + r_.random() * 3, 5100 + q)
    for q in range(10): cv.ball(r_.uniform(4, 124), r_.uniform(8, 26), 1.1 + r_.random() * 0.9, tail=(0, 1))
    img = cv.finish(open_sides="x")
    a_ = img[..., 3] > 0; inner = a_.copy()                                          # (solid clouds: no dark holes inside, the ink only round the outside)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): inner &= np.roll(np.roll(a_, dy * K, 0), dx * K, 1)
    dark = img[..., :3].sum(-1) < 400; img[a_ & dark, :3] = waterstyle.FOAMSH          # (no ink at all: it scribbles across the white crest)
    yy = np.mgrid[0:img.shape[0], 0:img.shape[1]][0] / K
    base = (yy > 22) & (img[..., 3] == 0); img[base, :3] = waterstyle.FOAMSH; img[base, 3] = 255   # (the clumps sitting on a foam bed: gaps open only upward, round)
    return img


def _burst(seed):
    """Spray bursting up at an end of the wave, 64 x 64: a mound of round foam lobes (as the 2D foam clumps), smaller ones
    thrown higher; white, shaded on its lower third, inked only round the outside."""
    r_ = random.Random(seed); H_ = 64 * K; yy, xx = (np.mgrid[0:H_, 0:H_].astype(float) + 0.5) / K
    lobes = [(13 + q * 9.5 + r_.uniform(-1, 1), 54 + r_.uniform(-2, 2), 9 + r_.random() * 2) for q in range(5)]
    lobes += [(17 + q * 10 + r_.uniform(-1, 1), 40 + r_.uniform(-2, 2), 8 + r_.random() * 2) for q in range(4)]
    lobes += [(22 + q * 18 + r_.uniform(-2, 2), 27 + r_.uniform(-2, 2), 6.5 + r_.random() * 1.5) for q in range(2)]
    lobes += [(32 + r_.uniform(-3, 3), 15, 4.5)]
    d = np.full((H_, H_), 1e9)
    for x, y, r in lobes: d = np.minimum(d, np.hypot(xx - x, yy - y) - r)
    d = np.maximum(d, yy - 62.5)                                                      # (sitting flat on the cut)
    img = np.zeros((H_, H_, 4)); inside = d < 0; img[inside, 3] = 255; img[inside, :3] = WHITE
    img[inside & (yy > 44), :3] = waterstyle.FOAMSH                                   # (shade on its lower third)
    for x, y, r in lobes:                                                             # (each lobe's own soft shadow line round its lower edge)
        ring = (np.abs(np.hypot(xx - x, yy - y) - r * 0.82) < 0.6) & (yy > y + r * 0.35) & inside & (d < -1.2)
        img[ring, :3] = waterstyle.FOAMSH
    img[inside & (d > -1.0), :3] = waterstyle.INK                                     # (1px ink round the outside only)
    return img


FLAT = False                                  # (the layer pass: each layer one flat colour, to see the wave's build before it is painted)
FLAT_COLS = [(20, 40, 110), (90, 40, 140), (40, 120, 230), (60, 200, 200), (240, 240, 250)]


from waterstyle import NAVY as _NV, DARK as _DK, BASE as _BS, HI as _HI, SKYC as _SK
LAYER_PAINT = [   # a breaking wave, cel-painted, two-sided: inside the curl (the face, the tube) in shadow, deepening up into the tube; outside the
                  # curl (the top and back of the lip) catching the light, cyan to white; a white foot on the blade; foam spilling as it breaks
    lambda: _band([(0.04, WHITE), (0.56, _BS), (0.4, _HI)], ink_top=True, ink_w=0.25, seed=0, arc=0.0),   # body, inside: the face
    lambda: _band([(0.5, _BS), (0.5, _HI)], seed=1, arc=0.0),                                                                                  # body, outside: the back
    lambda: _band([(0.5, _HI), (0.3, _SK), (0.2, WHITE)], teeth=1.2, seed=2, arc=0.0),                                                        # crest, outside: the lit lip
    lambda: _band([(0.7, WHITE), (0.3, waterstyle.FOAMSH)], teeth=6.0, seed=3, arc=0.8),                             # spill: whitewater, lobed
    lambda: _band([(0.25, _HI), (0.4, _BS), (0.23, _SK), (0.12, WHITE)], teeth=1.2, seed=4, arc=0.0),                                       # crest, inside: the tube's roof
]


def texture():
    waterstyle.SCALE = K
    try: return _texture()
    finally: waterstyle.SCALE = 1


def _texture():
    a = np.zeros((TEX * K, TEX * K, 4))
    if FLAT:
        for r, col in enumerate(FLAT_COLS): a[r * 32 * K:(r + 1) * 32 * K, 0:128 * K, :3] = col; a[r * 32 * K:(r + 1) * 32 * K, 0:128 * K, 3] = 255
        a[0:64 * K, 128 * K:256 * K, :3] = (255, 140, 40); a[0:64 * K, 128 * K:256 * K, 3] = 255
    else:
        for r, fn in enumerate(LAYER_PAINT): a[r * 32 * K:(r + 1) * 32 * K, 0:128 * K] = fn()
        a[0:64 * K, 128 * K:256 * K] = _tile_foam()
        a[64 * K:128 * K, 128 * K:192 * K] = _burst(1); a[64 * K:128 * K, 192 * K:256 * K] = _burst(2)
    dr = waterstyle.drop(); rgb = dr[..., :3].copy()
    for src, dst in ((waterstyle.DARK, waterstyle.BASE), (waterstyle.NAVY, waterstyle.DARK), (waterstyle.BASE, waterstyle.HI)): dr[(np.abs(rgb - src).sum(-1) < 8), :3] = dst   # (a shade lighter: read against the sky)
    a[160 * K:176 * K, 0:16 * K] = dr
    from waterstyle import INK, HI, SKYC
    rib = np.zeros((8 * K, 16 * K, 4)); rib[..., 3] = 255; rib[:, :, :3] = HI; rib[2 * K:6 * K, :, :3] = WHITE
    a[160 * K:168 * K, 16 * K:32 * K] = rib; a[168 * K:176 * K, 16 * K:32 * K] = rib
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def _flat(x0, z0, w, l, u, v, uw, vh, y=0.0, v2=None):
    """A thin card lying flat (in the cut's plane), spanning x (along the blade) and z (outward), painted on both sides:
    the painting's top row at z0 (the hinge side)."""
    return {"origin": [x0, y, z0], "size": [w, 0.1, l],
            "uv": {"up": {"uv": [u, round(v + vh, 3)], "uv_size": [uw, -vh]}, "down": {"uv": [u, v if v2 is None else v2], "uv_size": [uw, vh]}}}


def theta(i):
    return (i + 0.5) * 360.0 / N


# The wave is built in layers, as the painted cut is: ribbons of water running the whole length of the cut, one over
# another, each hinged on the one below or on the blade's line, each curling out of the cut's plane at its own pace.
#   name, start (out from the blade, 1/16 block), pieces (each `piece` long), lift off the plane, texture row, curl (total, per key)
LAYERS = [   # name, parent (None: the blade's line; else hinged at the tip of that layer), pieces, piece length, texture row, curl (degrees, total, per key), scale (per key)
    ("body",   None,   3, 7, 0, [0, 14, 52, 70, 62, 38, 12, 0],          None),                       # the face, rising out of the cut's plane
    ("crest",  "body", 4, 6, 4, [25, 60, 120, 150, 195, 200, 195, 195],  [1, 1, 1, 1, 1, 0.4, 0, 0]),   # the crest: rolling over, on past the break, collapsing
    ("spill",  "crest", 1, 8, 3, [0, 0, 0, 0, 0, 0, 0, 0],                  [0, 0, 0, 0.15, 1, 1, 0.3, 0]),    # whitewater spilling off the lip as it breaks
]
SHARE = {"crest": [0.22, 0.24, 0.26, 0.28], "body": [0.15, 0.35, 0.5]}
OUTER = {"body": 1, "crest": 2}                                                       # (the painting of each layer's outer, convex side: the inner side is its own row)
PLEN = {"body": [9, 7, 7]}                                                          # (a wide foot)                                            # (the tip taking the most: standing first, then pitching over)
CURLSIGN = 1                                                                    # (positive curl in LAYERS = up, away from the cut plane)
REVX = -1                                                                       # (which edge of a segment faces the one before it)
TSYNC = 0.02                                                                         # (every segment curls on one clock: neighbours always at the same angle, so no steps; the blade's pass reveals them by scale)
LAG = 0.04                                                                           # (each piece a little behind the one before: a whip)
ROWS = 5                                                                             # texture rows, one per layer (32 px each)


def geometry():
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    for nm in ("cap0", "cap1"):                                                     # spray bursting at each end of the wave: a clean end, hidden in foam
        zc = RB + 10
        bones.append({"name": nm, "parent": "root", "pivot": [0, 0, 0], "rotation": [0, 90, 0]})
        bones.append({"name": nm + "b", "parent": nm, "pivot": [0, 0, RB + 4], "cubes": [
            {"origin": [-12, 0, zc], "size": [24, 22, 0.05], "uv": {"south": {"uv": [128, 64], "uv_size": [64, 64]}, "north": {"uv": [192, 64], "uv_size": [-64, 64]}}},
            {"origin": [0, 0, zc - 12], "size": [0.05, 22, 24], "uv": {"east": {"uv": [192, 64], "uv_size": [64, 64]}, "west": {"uv": [256, 64], "uv_size": [-64, 64]}}}]})
    for i in range(N):
        th = theta(i); sl = (7 - i % 8) * 16; w = 2 * math.pi * RB / N * 1.06; dy = 0.25 * (i % 2)          # (neighbours a hair apart: no flicker where they overlap)
        bones.append({"name": f"s{i}", "parent": "root", "pivot": [0, 0, 0], "rotation": [0, 90 - th, 0]})       # (its +z runs outward at theta)
        bones.append({"name": f"tp{i}", "parent": f"s{i}", "pivot": [0, 0, RB]})                                 # (tapering the cut to points at both ends)
        bones.append({"name": f"r{i}", "parent": f"tp{i}", "pivot": [REVX * w / 2, 0, RB]})                     # (revealed by wiping out from its neighbour's edge: no gaps)
        bones.append({"name": f"e{i}", "parent": f"r{i}", "pivot": [0, 0, RB],                                   # the blade's line: white core, cyan, inked, across the plane
                      "cubes": [{"origin": [-w * 0.75, -1.0, RB - 0.5], "size": [w * 1.5, 4.0, 0.05], "uv": {"south": {"uv": [16, 160], "uv_size": [16, 8]}, "north": {"uv": [32, 160], "uv_size": [-16, 8]}}},
                                _flat(-w * 0.75, RB - 1.0, w * 1.5, 2.0, 16, 168, 16, 8, dy)]})
        bones.append({"name": f"m{i}", "parent": f"r{i}", "pivot": [0, 0, RB]})
        tips = {None: (f"m{i}", RB)}
        for li, (name, par0, n, piece, row, _, _s) in enumerate(LAYERS):
            par, z = tips[par0]; lift = -0.35 if name == "back" else 0.12 * li                  # (the far wall a hair behind the face, never through it)
            for k in range(n):
                piece = PLEN.get(name, [LAYERS[li][3]] * n)[k]
                wd = w * (z + piece / 2) / RB * 1.15                                 # (as wide as the arc is round there: no gaps)
                nm = f"{name}{i}" if k == 0 else f"{name}{i}_{k}"
                vh = 32 / n * ((piece + 2.0) / piece if k < n - 1 else 1)         # (the overlap onto the next piece painted as that piece starts: no steps at the folds)
                bones.append({"name": nm, "parent": par, "pivot": [0, 0, z],
                              "cubes": [_flat(-wd / 2, z, wd, piece + 2.0, sl, row * 32 + 32 * k / n, 16, round(vh, 3), lift + dy * 0.2,
                                                OUTER.get(name, row) * 32 + 32 * k / n)]})
                par = nm; z += piece
            tips[name] = (par, z)
            if name == "crest":                                                  # foam bursting off the crest's tip as it breaks: two crossed cards
                bones.append({"name": f"c{i}", "parent": par, "pivot": [0, 0, z], "cubes": [
                    {"origin": [-w * 0.9, -3, z - 0.5], "size": [w * 1.8, 6, 0.05], "uv": {"south": {"uv": [128 + sl, 0], "uv_size": [16, 32]}, "north": {"uv": [144 + sl, 0], "uv_size": [-16, 32]}}}]})
        for j in range(2 if i % 3 == 0 else (1 if i % 3 == 1 else 0)):
            x = (j - 1) * w * 0.45; zz = RB + 10; yy_ = 26                                  # (from where the crest stands)
            bones.append({"name": f"d{i}_{j}", "parent": f"m{i}", "pivot": [x, yy_, zz],
                          "cubes": [{"origin": [x - 3, yy_ - 3, zz], "size": [6, 6, 0.05], "uv": {"south": {"uv": [0, 160], "uv_size": [16, 16]}, "north": {"uv": [16, 160], "uv_size": [-16, 16]}}},
                                    {"origin": [x - 3, yy_, zz - 3], "size": [6, 0.05, 6], "uv": {"up": {"uv": [0, 160], "uv_size": [16, 16]}, "down": {"uv": [0, 160], "uv_size": [16, 16]}}}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_wave", "texture_width": TEX, "texture_height": TEX,
                        "visible_bounds_width": 16, "visible_bounds_height": 16, "visible_bounds_offset": [0, 0, 0]},
        "bones": bones}]}


def _keys(t0, vals, before):
    out = {"0.000": before} if t0 > 0.001 else {}
    if t0 > 0.02: out[f"{t0 - 0.01:.3f}"] = before
    for t, v in zip(T, vals): out[f"{t0 + t:.3f}"] = v
    return out


def _at(vals, t):
    """vals (one per key of T) at time t after the start, linearly."""
    if t <= T[0]: return list(vals[0])
    for k in range(len(T) - 1):
        if t <= T[k + 1]: f = (t - T[k]) / (T[k + 1] - T[k]); return [a + (b - a) * f for a, b in zip(vals[k], vals[k + 1])]
    return list(vals[-1])


def heights():
    """The wave's top (local y above the blade line) at each key of T - the same in every segment, all being on one clock:
    the body, then the crest from its tip, each piece taking its share of its layer's curl."""
    lay = {L[0]: L for L in LAYERS}; out = []
    for k in range(len(T)):
        y = top = 0.0; ang = 0.0
        for name in ("body", "crest"):
            _, _, n, piece, _, curl, scl = lay[name]; sh = SHARE.get(name, [1 / n] * n); sc = scl[k] if scl else 1
            for j in range(n):
                piece = PLEN.get(name, [piece] * n)[j]; ang += math.radians(min(curl[k], 200) * sh[j]); y += piece * sc * math.sin(ang); top = max(top, y)
        out.append(top)
    return out


def animation():
    bones = {}
    END = math.degrees(math.asin(0.4)) / 180
    for nm, fr in (("cap0", END), ("cap1", 1 - END)):                                # (each bursting as the blade reaches its end, gone with the crest)
        tc = f"(math.min({fr:.4f} * query.property('bw:sweep'), 200) / 200 * {REVEAL})"
        e_ = f"(query.anim_time < {tc} ? 0 : (0.6 + 0.4 * math.clamp((query.anim_time - {tc}) / 0.08, 0, 1)) * math.clamp((0.85 - query.anim_time) / 0.1, 0, 1))"
        bones[nm + "b"] = {"scale": [e_, f"({e_}) * 1.35", e_]}                 # (as tall as the wave: covering its open end)
    for i in range(N):
        r_ = random.Random(900 + i); th = theta(i)
        t0 = min(th, 200) / 200 * REVEAL + 0.012 * math.sin(i * 1.3)               # (starts as the blade passes it)
        amp = 1 + 0.04 * math.sin(i * 0.9 + 1)                                       # (smoothly varying along the cut)
        hid = [0, 0, 0]; last = len(T) - 1
        bones[f"e{i}"] = {"scale": _keys(t0, [[1, 1, 1] if k < 3 else ([1, 0.5, 0.5] if k < 4 else hid) for k in range(len(T))], hid)}
        base = [[(1 + o / RB) * (1 if k < last else 0), 1 if k < last - 1 else 0, 1 if k < last - 1 else (0.15 if k < last else 0)] for k, o in enumerate(OUT)]   # (sinking down into the cut, never shrinking along it: no gaps)
        grow = 0.04                                                                  # (on the shared clock, revealed as the blade passes: wiping out sideways at its full shape over `grow`)
        bones[f"r{i}"] = {"scale": {"0.000": hid, f"{max(t0 - 0.002, 0.001):.3f}": hid, f"{t0:.3f}": [0, 1, 1], f"{t0 + grow:.3f}": [1, 1, 1]}}
        bones[f"m{i}"] = {"position": _keys(TSYNC, [[0, -3 if k == last else 0, o] for k, o in enumerate(OUT)], [0, 0, 0]), "scale": _keys(TSYNC, base, hid)}
        u = (min(th, 400) % 200) / 200 if th < 400 else 1.0
        ft = max(0.3, math.sin(math.pi * u)) ** 0.7                                   # (smaller towards both ends of the cut: the foam only - the wave itself tapers by scale, tp)
        for li, (name, par0, n, piece, row, curl, scl) in enumerate(LAYERS):
            for k in range(n):                                                      # (each piece taking its share of the curl, a little behind the one before)
                nm = f"{name}{i}" if k == 0 else f"{name}{i}_{k}"; lag = LAG * k + 0.015 * li
                keys = {"0.000": [0, 0, 0]}
                sh = SHARE.get(name, [1 / n] * n)[k]
                for q, (t, c) in enumerate(zip(T, curl)): keys[f"{TSYNC + t + lag * (0 < q < last) + (0.1 if name == 'body' and 4 < q < last else 0):.3f}"] = [CURLSIGN * max(-200, min(c, 200)) * sh, 0, 0]
                bones[nm] = {"rotation": keys, "scale": {f"{TSYNC + T[last] - 0.01:.3f}": [1, 1, 1], f"{TSYNC + T[last]:.3f}": [0, 0, 0]}}
                if scl and k == 0: bones[nm]["scale"] = _keys(TSYNC, [[v, v, v] for v in scl], [1, 1, 1])   # (its last key: 0)
        bones[f"c{i}"] = {"scale": _keys(TSYNC, [[(3.0 if 4 <= q <= 5 else 2.0) * f * ft if f > 0 else 0] * 3 for q, f in enumerate(FOAM)], hid)}
        for j in range(2 if i % 3 == 0 else (1 if i % 3 == 1 else 0)):                                    # flung outward and up off the crest, falling back
            ts = t0 + 0.36 + 0.07 * j + 0.05 * r_.random(); vz, vy = 45 + 25 * r_.random(), 40 + 25 * r_.random(); gr = 100 + 25 * r_.random(); ds = 0.6 + 0.6 * r_.random()
            pos, sca = {"0.000": [0, 0, 0], f"{ts - 0.01:.3f}": [0, 0, 0]}, {"0.000": hid, f"{ts - 0.01:.3f}": hid}
            for k in range(8):
                tt = k * 0.07; pos[f"{ts + tt:.3f}"] = [0, vy * tt - 0.5 * gr * tt * tt, vz * tt]; sca[f"{ts + tt:.3f}"] = [(1 - 0.08 * k) * ds] * 3 if k < 7 else hid
            bones[f"d{i}_{j}"] = {"position": pos, "scale": sca}
    place = {"root": {"rotation": ["query.property('bw:rx')", "query.property('bw:ry')", "query.property('bw:rz')"],
                      "scale": ["query.property('bw:r') * 0.5", "query.property('bw:r') * 0.6 * query.property('bw:up')", "query.property('bw:r') * 0.5"]}}
    END = math.degrees(math.asin(0.4)) / 180                                         # (where the cut's ends are hidden: the caps stand there)
    place["cap0"] = {"rotation": [0, f"-{END:.4f} * query.property('bw:sweep')", 0]}
    place["cap1"] = {"rotation": [0, f"-{1 - END:.4f} * query.property('bw:sweep')", 0]}
    for i in range(N):
        th = theta(i); sw = "math.max(query.property('bw:sweep'), 1)"
        place[f"s{i}"] = {"scale": f"query.property('bw:sweep') >= {th - 6:.1f} ? 1 : 0"}
        tq = f"(math.sin(180 * math.min({th:.1f} / {sw}, 1)) < 0.4 ? 0 : 1)"; place[f"tp{i}"] = {"scale": [tq, tq, tq]}     # (to points at both ends of the cut)
    return {"format_version": "1.8.0", "animations": {
        "animation.bw.azure_wave.spread": {"loop": "hold_on_last_frame", "animation_length": round(LENGTH, 3), "bones": bones},
        "animation.bw.azure_wave.place": {"loop": True, "bones": place}}}


def write(rp, bp, root=None):
    geo, tex, anim = geometry(), texture(), animation()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_azure_wave.geo.json"), "w"), indent=1)
    tex.save(os.path.join(rp, "textures", "entity", "bw_azure_wave.png"))
    json.dump(anim, open(os.path.join(rp, "animations", "bw_azure_wave.animation.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:azure_wave", "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/bw_azure_wave"}, "geometry": {"default": "geometry.bw.azure_wave"},
        "animations": {"spread": "animation.bw.azure_wave.spread", "place": "animation.bw.azure_wave.place"}, "scripts": {"animate": ["place", "spread"]},
        "render_controllers": ["controller.render.bw.water_dragon"]}}}, open(os.path.join(rp, "entity", "bw_azure_wave.entity.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:azure_wave", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {k: {"type": "float", "range": rg, "default": d, "client_sync": True} for k, rg, d in
                                       (("bw:rx", [-360.0, 360.0], 0.0), ("bw:ry", [-360.0, 360.0], 0.0), ("bw:rz", [-360.0, 360.0], 0.0), ("bw:r", [0.5, 8.0], 2.0), ("bw:sweep", [0.0, 400.0], 200.0), ("bw:up", [-1.0, 1.0], 1.0))}},
        "component_groups": {"bw:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["inanimate", "bw_effect"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:health": {"value": 1000, "max": 1000},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0}, "minecraft:fire_immune": {},
            "minecraft:timer": {"time": 1.6, "looping": False, "time_down_event": {"event": "bw:despawn"}}},
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "azure_wave.json"), "w"), indent=1)
    if root:
        bb = os.path.join(root, "blockbench"); os.makedirs(bb, exist_ok=True)
        json.dump(geo, open(os.path.join(bb, "azure_wave.geo.json"), "w"), indent=1)
        tex.save(os.path.join(bb, "azure_wave.png"))
        json.dump(anim, open(os.path.join(bb, "azure_wave.animation.json"), "w"), indent=1)
        with zipfile.ZipFile(os.path.join(root, "azure_wave_blockbench.zip"), "w", zipfile.ZIP_DEFLATED) as z:
            for n in ("azure_wave.geo.json", "azure_wave.png", "azure_wave.animation.json"): z.write(os.path.join(bb, n), n)
