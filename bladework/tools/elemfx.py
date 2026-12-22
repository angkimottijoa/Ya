"""Pixel-art sprites and particle definitions for the elemental weapons, painted from code.

Style: arcade action-RPG effect sprites - a dark outline, a short hard-edged colour ramp running to a white-hot core,
and several frames of animation. Each sprite is described as a scalar field (how "deep inside" the shape a pixel is,
plus scrolling noise for the turbulence) which is then cut into bands of flat colour; nothing is blurred or blended.

Sprites: water (a curling wave crest, a geyser, droplets, bubbles), fire (a flame, a pillar of fire, rising sparks),
lightning (a bolt, a great bolt, static) and ice (a crystal spike and a glacier that grow out of the ground, snow, chips).
Only particle features already used elsewhere in this pack are relied on, plus the `lookat_y` (upright) billboard."""
import math, os, random
import numpy as np
from PIL import Image

AGE = "variable.particle_age/variable.particle_lifetime"

def _save(arr, folder, name):
    os.makedirs(folder, exist_ok=True); Image.fromarray(arr.astype(np.uint8), "RGBA").save(os.path.join(folder, name + ".png"))

def noise(x, y, seed=0):
    """Smooth value noise in 0..1 (bilinear over a hashed lattice)."""
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    def h(a, b):
        n = (a * 374761393 + b * 668265263 + (seed * 2654435761) % 1000003) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
        return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0
    sx, sy = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return (h(xi, yi) * (1 - sx) + h(xi + 1, yi) * sx) * (1 - sy) + (h(xi, yi + 1) * (1 - sx) + h(xi + 1, yi + 1) * sx) * sy

def bands(field, ramp):
    """field -> RGBA: `ramp` is [(threshold, (r, g, b[, a]))...] ascending; below the first threshold is transparent."""
    out = np.zeros(field.shape + (4,), float)
    for th, col in ramp:
        c = tuple(col) + ((255,) if len(col) == 3 else ())
        out[field >= th] = c
    return out

def outline(img, col):
    """Paints every transparent pixel that touches an opaque one: the dark line round the sprite."""
    a = img[..., 3] > 0; n = np.zeros_like(a)
    n[1:, :] |= a[:-1, :]; n[:-1, :] |= a[1:, :]; n[:, 1:] |= a[:, :-1]; n[:, :-1] |= a[:, 1:]
    img[n & ~a] = tuple(col) + ((255,) if len(col) == 3 else ())
    return img

def sheet(frames):
    return np.concatenate(frames, axis=1)

FIRE = [(0.10, (150, 26, 12)), (0.24, (226, 52, 16)), (0.40, (255, 132, 22)), (0.56, (255, 208, 64)), (0.72, (255, 244, 176)), (0.86, (255, 255, 255))]
WATER = [(0.08, (20, 70, 168)), (0.26, (36, 126, 220)), (0.46, (70, 184, 244)), (0.66, (150, 228, 252)), (0.84, (236, 252, 255))]

def flame(folder):
    """8 frames, 32x48: a tongue of flame licking from side to side, torn by the draught, white at the heart."""
    W, H, N = 32, 48, 8; frames = []
    y, x = np.mgrid[0:H, 0:W].astype(float)
    u, v = (x - 15.5) / 16, 1 - y / (H - 1)
    for f in range(N):
        t = f / N
        width = 0.78 * np.sin(np.pi * np.minimum(1, v * 1.12 + 0.1)) ** 0.8 * (1 - 0.62 * v) + 0.04
        sway = 0.3 * v * np.sin(t * math.tau + v * 4.2) + 0.08 * np.sin(t * math.tau * 2 + v * 9)
        shape = 1 - np.abs(u - sway) / width
        field = shape * 0.95 + 0.5 * (noise(x * 0.17, y * 0.13 + t * 6, 3) - 0.5) + 0.25 * (noise(x * 0.4, y * 0.3 + t * 11, 5) - 0.5) - 0.3 * v
        img = bands(np.where(shape > 0, field, 0), FIRE)
        rnd = random.Random(60 + f)
        for _ in range(5):                                           # sparks torn off the tip
            sx, sy = rnd.randrange(4, W - 4), rnd.randrange(1, 18)
            if img[sy, sx, 3] == 0: img[sy, sx] = (255, 214, 90, 255); img[min(H - 1, sy + 1), sx] = (255, 132, 22, 255) if img[min(H - 1, sy + 1), sx, 3] == 0 else img[min(H - 1, sy + 1), sx]
        frames.append(outline(img, (96, 12, 8)))
    _save(sheet(frames), folder, "bw_el_flame")

def flame_variants(folder):
    """The old standing flame, varied: four shapes of it, 8 frames each, 32x48 - leaning one way, leaning the other, forked
    in two, and a low wide bed of it. Same soft banded fire, same draught tearing it; mixed in among the plain flames."""
    W, H, N = 32, 48, 8
    y, x = np.mgrid[0:H, 0:W].astype(float)
    u, v = (x - 15.5) / 16, 1 - y / (H - 1)
    for k in range(4):
        frames = []
        for f in range(N):
            t = f / N; vv = v * (1.55 if k == 3 else 1.0)
            width = (0.78 * np.sin(np.pi * np.minimum(1, vv * 1.12 + 0.1)) ** 0.8 * (1 - 0.62 * np.minimum(vv, 1)) + 0.04) * (1.35 if k == 3 else 1.0)
            sway = 0.26 * vv * np.sin(t * math.tau + vv * 4.2 + k) + 0.08 * np.sin(t * math.tau * 2 + vv * 9)
            if k < 2: sway = sway + (1 if k == 0 else -1) * (0.42 * vv ** 1.6)                  # (leaning in the draught)
            if k == 2:                                                                          # (forked: two tongues from one root, one taller)
                s1 = 1 - np.abs(u - sway - 0.24 * vv ** 0.8) / (width * 0.62)
                s2 = 1 - np.abs(u - sway + 0.22 * vv ** 0.8) / (width * 0.6 * np.clip((1.25 - vv) / 0.4, 0, 1) + 1e-3)
                shape = np.maximum(s1, s2)
            else: shape = 1 - np.abs(u - sway) / width
            shape = np.where(vv > 1.0, -1, shape)
            field = shape * 0.95 + 0.5 * (noise(x * 0.17 + k * 3, y * 0.13 + t * 6, 3 + k) - 0.5) + 0.25 * (noise(x * 0.4, y * 0.3 + t * 11, 5 + k) - 0.5) - 0.3 * np.minimum(vv, 1)
            img = bands(np.where(shape > 0, field, 0), FIRE)
            frames.append(outline(img, (96, 12, 8)))
        _save(sheet(frames), folder, f"bw_el_flamev{k}")

def lick(folder):
    """6 frames, 96x32: a tongue of fire lying on its side - a hot head on the right, a long tail torn to ribbons behind it.
    Laid along a direction, it is fire streaming off a blade or blown back by a dash."""
    W, H, N = 96, 32, 6; frames = []
    y, x = np.mgrid[0:H, 0:W].astype(float)
    u, v = x / (W - 1), (y - 15.5) / 16                                   # u: 0 at the tail .. 1 at the head
    for f in range(N):
        t = f / N
        width = 0.16 + 0.62 * u ** 1.5 * np.clip((1 - u) / 0.1, 0, 1) ** 0.6
        wob = 0.22 * (1 - u) * np.sin(u * 9 - t * math.tau * 2) + 0.1 * (1 - u) * np.sin(u * 21 + t * math.tau * 3)
        shape = 1 - np.abs(v - wob) / width
        tear = noise(x * 0.09 + t * 7, y * 0.3, 41) * 0.6 + noise(x * 0.22 + t * 13, y * 0.5, 43) * 0.4
        field = shape * (0.35 + 0.75 * u) + 0.55 * (tear - 0.5) * (1.15 - u) - 0.12 * (1 - u)
        img = bands(np.where(shape > 0, field, 0), FIRE)
        rnd = random.Random(90 + f)
        for _ in range(9):                                               # sparks left behind
            sx, sy = rnd.randrange(2, 60), rnd.randrange(3, H - 3)
            if img[sy, sx, 3] == 0: img[sy, sx] = rnd.choice([(255, 214, 90), (255, 132, 22)]) + (255,)
        frames.append(outline(img, (96, 12, 8)))
    _save(sheet(frames), folder, "bw_el_lick")

def surge(folder):
    """6 frames, 160x48: a thrust of water lying on its side, head to the right - the same striped stream as the cut,
    snaking as it goes, frayed into streaks at the tail, with curls of foam along its back and breaking at the point."""
    W, H, N = 160, 48, 6; frames = []
    NAVY, DEEP, BLUE, SKY, PALE, WHITE = (10, 26, 90), (18, 58, 168), (34, 108, 224), (92, 190, 248), (186, 232, 253), (255, 255, 255)
    stripes = np.array([DEEP, BLUE, WHITE, SKY, BLUE, NAVY, DEEP, SKY, WHITE, PALE, BLUE])
    yy, xx = np.mgrid[0:H, 0:W].astype(float); u = xx / (W - 1)
    for f in range(N):
        ph = f * math.tau / N; img = np.zeros((H, W, 4)); rnd = random.Random(70 + f)
        mid = 24 + 7.5 * np.sin(u * 7.5 - ph) * (1 - 0.55 * u)                         # it snakes, less and less towards the point
        half = 10.5 * np.clip(u / 0.5, 0, 1) ** 0.7 * np.clip((1 - u) / 0.07, 0, 1) ** 0.6 + 1e-6
        d = (yy - mid) / half
        inside = (np.abs(d) <= 1) & (u > 0.02)
        k = (np.clip((d + 0.86) / 1.72, 0, 0.9999) * len(stripes)).astype(int)
        rgb = stripes[k]; rgb[np.abs(d) > 0.86] = NAVY
        gap = (u < 0.34 * (0.55 + 0.45 * ((k * 7) % 5) / 4)) & (k % 2 == 1)             # the tail comes apart into streaks
        m = inside & ~gap; img[m, :3] = rgb[m]; img[m, 3] = 255
        def curl(cx, cy, rad, turn=1):
            dd = np.hypot(xx - cx, yy - cy)
            img[dd <= rad + 1.3] = NAVY + (255,); img[dd <= rad] = WHITE + (255,)
            for j in range(int(rad * 20)):
                w = j / (rad * 20); rr = rad * 0.8 * (1 - w) ** 0.9; ang = turn * w * 1.8 * math.tau + ph
                qx, qy = int(round(cx + math.cos(ang) * rr)), int(round(cy + math.sin(ang) * rr))
                if 0 <= qx < W and 0 <= qy < H: img[qy, qx] = (NAVY if w < 0.75 else BLUE) + (255,)
        def at_(uu, side):                                                              # a point on the stream's upper or lower edge
            return uu * (W - 1), 24 + 7.5 * math.sin(uu * 7.5 - ph) * (1 - 0.55 * uu) + side * 10.5 * min(1, uu / 0.5) ** 0.7
        for uu, side, rad in ((0.36, -1, 3.6), (0.55, 1, 4.0), (0.72, -1, 4.4)):        # crests along its back
            x, y = at_(uu, side); curl(x, y, rad, side); curl(x + rad * 1.1, y - side * rad * 0.2, rad * 0.6, -side)
        x, y = at_(0.93, 0)                                                              # and the wave breaking at the point
        for ox, oy, rad in ((0, -5, 5.6), (3, 4, 4.8), (-7, 2, 4.0), (8, -1, 3.4), (-3, -11, 3.0)): curl(x + ox, y + oy, rad, 1 if ox > 0 else -1)
        for _ in range(26):                                                              # spray
            sx, sy = rnd.randrange(8, W - 2), rnd.randrange(1, H - 1)
            if img[sy, sx, 3] == 0: img[sy, sx] = WHITE + (255,)
        frames.append(outline(img, NAVY))
    _save(sheet(frames), folder, "bw_el_surge")

def lance(folder):
    """160x48: a spear of ice lying on its side, point to the right - a long faceted crystal, lit above and shadowed
    below, with a white ridge, and smaller crystals grown out of its flanks, all swept back from the point."""
    from PIL import ImageDraw
    W, H = 160, 48; EDGE, DARK, MID, LIGHT, WHITE = (22, 60, 132), (64, 118, 208), (112, 176, 240), (200, 236, 255), (255, 255, 255)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); rnd = random.Random(33)
    def crystal(tail, tip, wide, at=0.7):
        """A crystal from `tail` to `tip`, `wide` across at its thickest (a fraction `at` of the way along)."""
        (x0, y0), (x1, y1) = tail, tip; ax, ay = x1 - x0, y1 - y0; L = math.hypot(ax, ay) or 1; nx, ny = -ay / L * wide, ax / L * wide
        mx, my = x0 + ax * at, y0 + ay * at
        d.polygon([(x0, y0), (mx + nx, my + ny), (x1, y1), (mx - nx, my - ny)], fill=EDGE + (255,))          # the outline, a little larger
        s = 0.8
        up = [(x0 + ax * 0.03, y0 + ay * 0.03), (mx - nx * s, my - ny * s), (x1 - ax * 0.02, y1 - ay * 0.02)]
        lo = [(x0 + ax * 0.03, y0 + ay * 0.03), (mx + nx * s, my + ny * s), (x1 - ax * 0.02, y1 - ay * 0.02)]
        d.polygon(up, fill=LIGHT + (255,)); d.polygon(lo, fill=DARK + (255,))
        d.polygon([(mx - nx * s, my - ny * s), (mx - nx * 0.2, my - ny * 0.2), (x1 - ax * 0.02, y1 - ay * 0.02)], fill=MID + (255,))   # a second facet towards the point
        d.line([(x0 + ax * 0.04, y0 + ay * 0.04), (x1 - ax * 0.03, y1 - ay * 0.03)], fill=WHITE + (255,))    # the ridge
    for k in range(9):                                            # crystals on the flanks first, so the spear lies over their roots
        bx = 34 + k * 12 + rnd.uniform(-3, 3); side = -1 if k % 2 else 1; ln = rnd.uniform(11, 19) * (0.6 + 0.5 * k / 8)
        crystal((bx, 24 + side * 2), (bx - ln * 0.75, 24 + side * (4 + ln * 0.55)), rnd.uniform(2.2, 3.4), at=0.35)
    crystal((4, 24), (157, 24), 7.5, at=0.74)
    img = np.asarray(im).astype(float).copy()
    for _ in range(46):                                           # frost blown back off it
        x, y = rnd.randrange(2, 130), rnd.randrange(2, H - 2)
        if img[y, x, 3] == 0:
            img[y, x] = WHITE + (255,)
            if rnd.random() < 0.25: img[y - 1, x] = img[y + 1, x] = img[y, x - 1] = img[y, x + 1] = LIGHT + (255,)
    _save(img, folder, "bw_el_lance")

def dragon(folder):
    """The water dragon of the Tide Spear's art: the pack author's own drawing, prepared by tools/dragonart.py."""
    import dragonart
    return dragonart.sheets(folder)

def firepillar(folder):
    """6 frames, 48x128: a roaring column, flared at the foot, its edges torn into tongues, narrowing to a point."""
    W, H, N = 48, 128, 6; frames = []
    y, x = np.mgrid[0:H, 0:W].astype(float)
    u, v = (x - 23.5) / 24, 1 - y / (H - 1)
    for f in range(N):
        t = f / N
        width = 0.52 * (1 - 0.9 * np.maximum(0, (v - 0.45) / 0.55) ** 1.5) + 0.36 * np.exp(-v * 9) + 0.07 * np.sin(v * 15 + t * math.tau)
        sway = 0.12 * np.sin(v * 7 - t * math.tau * 2) * v
        shape = 1 - np.abs(u - sway) / np.maximum(0.03, width)
        field = shape * 0.9 + 0.55 * (noise(x * 0.11, y * 0.07 + t * 9, 7) - 0.5) + 0.3 * (noise(x * 0.3, y * 0.2 + t * 17, 9) - 0.5) - 0.18 * v
        img = bands(np.where(shape > 0, field, 0), FIRE)
        rnd = random.Random(80 + f)
        for _ in range(16):
            sx, sy = rnd.randrange(2, W - 2), rnd.randrange(2, 90)
            if img[sy, sx, 3] == 0: img[sy, sx] = (255, 220, 100, 255)
        frames.append(outline(img, (96, 12, 8)))
    _save(sheet(frames), folder, "bw_el_firepillar")

def wave(folder):
    """6 frames, 64x40: a breaking wave from the side, in the same style as the water's cut - no smooth dome, but a
    crest that rears up and hooks forward, its body striped along the line of the swell (deep blue, blue, sky blue,
    white, hard-edged), curls of foam along the top and hanging from the lip, spray thrown ahead."""
    W, H, N = 64, 40, 6; frames = []
    NAVY, DEEP, BLUE, SKY, PALE, WHITE = (10, 26, 90), (18, 58, 168), (34, 108, 224), (92, 190, 248), (186, 232, 253), (255, 255, 255)
    stripes = np.array([WHITE, SKY, BLUE, NAVY, PALE, SKY, BLUE, DEEP, NAVY, SKY, BLUE, DEEP, DEEP, DEEP])
    yy, xx = np.mgrid[0:H, 0:W].astype(float); u = xx / (W - 1); yn = 1 - yy / (H - 1)
    for f in range(N):
        t = f / (N - 1); img = np.zeros((H, W, 4)); rnd = random.Random(30 + f)
        peak = 0.44 + 0.05 * t                                            # the crest travels forward as it rises
        rise = np.sin(np.clip(u / peak, 0, 1) * math.pi / 2) ** 1.5       # a long rounded back...
        fall = np.clip((0.86 - u) / (0.86 - peak), 0, 1) ** 0.5           # ...and a steep face
        top = (0.50 + 0.36 * t ** 0.6) * np.minimum(rise, fall)
        lean = (0.05 + 0.15 * t) * np.clip(yn / 0.8, 0, 1) ** 2           # the higher, the further forward: the hook
        uu = u - lean
        top2 = (0.50 + 0.36 * t ** 0.6) * np.minimum(np.sin(np.clip(uu / peak, 0, 1) * math.pi / 2) ** 1.5, np.clip((0.86 - uu) / (0.86 - peak), 0, 1) ** 0.5)
        depth = top2 - yn                                                 # > 0 inside the water
        inside = (depth > 0) & (uu > 0.02)
        k = np.clip((depth / 0.06).astype(int), 0, len(stripes) - 1)      # stripes follow the surface, hard-edged
        img[inside, :3] = stripes[k[inside]]; img[inside, 3] = 255
        def curl(cx, cy, rad, turn=1):
            dd = np.hypot(xx - cx, yy - cy)
            img[dd <= rad + 1.2] = NAVY + (255,); img[dd <= rad] = WHITE + (255,)
            for j in range(int(rad * 20)):
                w = j / (rad * 20); rr = rad * 0.8 * (1 - w) ** 0.9; ang = turn * w * 1.8 * math.tau
                qx, qy = int(round(cx + math.cos(ang) * rr)), int(round(cy + math.sin(ang) * rr))
                if 0 <= qx < W and 0 <= qy < H: img[qy, qx] = (NAVY if w < 0.75 else BLUE) + (255,)
        def surf(uq):                                                     # pixel on the wave's surface above horizontal position uq
            col = int(uq * (W - 1)); ys = np.where(inside[:, col])[0]
            return (col, int(ys.min())) if len(ys) else None
        for uq, rad in ((peak + 0.10 + 0.14 * t, 3.4 + 1.6 * t), (peak + 0.01 + 0.10 * t, 2.8 + 1.2 * t), (peak - 0.12, 2.4 + 0.8 * t), (peak - 0.26, 2.0), (peak + 0.2 + 0.16 * t, 2.2 + t)):
            q = surf(min(0.97, uq))
            if q: curl(q[0], q[1] + 0.5, rad, 1 if uq > peak else -1)
        for _ in range(8 + f * 3):                                        # spray ahead of the lip and above the crest
            sx, sy = rnd.randrange(int(W * 0.35), W - 2), rnd.randrange(0, int(H * 0.55))
            if img[sy, sx, 3] == 0: img[sy, sx] = WHITE + (255,)
        frames.append(outline(img, NAVY))
    _save(sheet(frames), folder, "bw_el_wave")

def geyser(folder):
    """6 frames, 48x128: a column of water driven upward, in the same style as the water's cut - a striped stream on
    end (deep blue, blue, sky blue, white, hard-edged), swaying as it climbs, frayed into separate streaks at its
    foot, with curls of foam peeling off its sides and a crown of them where it breaks at the top; spray all round."""
    W, H, N = 48, 128, 6; frames = []
    NAVY, DEEP, BLUE, SKY, PALE, WHITE = (10, 26, 90), (18, 58, 168), (34, 108, 224), (92, 190, 248), (186, 232, 253), (255, 255, 255)
    stripes = np.array([DEEP, BLUE, WHITE, SKY, BLUE, NAVY, DEEP, SKY, WHITE, PALE, BLUE])
    yy, xx = np.mgrid[0:H, 0:W].astype(float); v = 1 - yy / (H - 1)             # 0 at the foot .. 1 at the top
    for f in range(N):
        ph = f * math.tau / N; img = np.zeros((H, W, 4)); rnd = random.Random(50 + f)
        mid = 23.5 + 4.5 * np.sin(v * 8 - ph) * (0.3 + 0.7 * v)                  # it sways more the higher it goes
        half = 8.5 * np.clip(v / 0.3, 0.45, 1) ** 0.6 * np.clip((0.9 - v) / 0.08, 0, 1) ** 0.6 + 1e-6
        d = (xx - mid) / half
        inside = (np.abs(d) <= 1) & (v < 0.9)
        k = (np.clip((d + 0.86) / 1.72, 0, 0.9999) * len(stripes)).astype(int)
        rgb = stripes[k]; rgb[np.abs(d) > 0.86] = NAVY
        gap = (v < 0.26 * (0.55 + 0.45 * ((k * 7) % 5) / 4)) & (k % 2 == 1)      # the foot comes apart into streaks
        m = inside & ~gap; img[m, :3] = rgb[m]; img[m, 3] = 255
        def curl(cx, cy, rad, turn=1):
            dd = np.hypot(xx - cx, yy - cy)
            img[dd <= rad + 1.3] = NAVY + (255,); img[dd <= rad] = WHITE + (255,)
            for j in range(int(rad * 20)):
                w = j / (rad * 20); rr = rad * 0.8 * (1 - w) ** 0.9; ang = turn * w * 1.8 * math.tau + ph
                qx, qy = int(round(cx + math.cos(ang) * rr)), int(round(cy + math.sin(ang) * rr))
                if 0 <= qx < W and 0 <= qy < H: img[qy, qx] = (NAVY if w < 0.75 else BLUE) + (255,)
        def edge(vv, side):
            return 23.5 + 4.5 * math.sin(vv * 8 - ph) * (0.3 + 0.7 * vv) + side * 8.5, (1 - vv) * (H - 1)
        for vv, side, rad in ((0.36, -1, 3.4), (0.52, 1, 3.8), (0.68, -1, 4.0), (0.78, 1, 3.4)):      # crests peeling off the sides
            x, y = edge(vv, side); curl(x, y, rad, side); curl(x + side * rad * 0.5, y - rad * 1.2, rad * 0.6, -side)
        x, y = edge(0.9, 0)                                                      # the crown where it breaks
        for ox, oy, rad in ((0, -2, 6.0), (-8, 3, 4.8), (8, 2, 5.0), (-4, -9, 4.2), (6, -8, 3.8), (-12, -3, 3.2), (13, -5, 3.0), (1, -14, 3.0)): curl(x + ox, y + oy, rad, 1 if ox >= 0 else -1)
        for _ in range(30):                                                      # spray, most of it near the top
            sx, sy = rnd.randrange(1, W - 1), int(rnd.random() ** 1.6 * (H - 2))
            if img[sy, sx, 3] == 0: img[sy, sx] = WHITE + (255,)
        frames.append(outline(img, NAVY))
    _save(sheet(frames), folder, "bw_el_geyser")

def _bolt(W, H, seed, core, forks):
    """One frame of lightning: distance to a jagged polyline, cut into a white core, a yellow sheath and a blue corona."""
    rnd = random.Random(seed)
    def line(x0, y0, y1, drift, step):
        pts = [(x0, y0)]; x = x0; y = y0
        while y < y1:
            y = min(y1, y + step * (0.6 + rnd.random() * 0.8)); x = min(W - 6, max(6, x + rnd.choice([-1, 1]) * drift * (0.5 + rnd.random())))
            pts.append((x, y))
        return pts
    main = line(W / 2 + rnd.uniform(-3, 3), 0, H - 1, W * 0.16, H * 0.085)
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    def dist(pts):
        d = np.full((H, W), 1e9)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            vx, vy = bx - ax, by - ay; L = vx * vx + vy * vy or 1
            s = np.clip(((xx - ax) * vx + (yy - ay) * vy) / L, 0, 1)
            d = np.minimum(d, np.hypot(xx - (ax + s * vx), yy - (ay + s * vy)))
        return d
    d = dist(main) / core
    for _ in range(forks):
        i = rnd.randrange(2, max(3, len(main) - 3)); ax, ay = main[i]
        d = np.minimum(d, dist(line(ax, ay, min(H - 1, ay + H * rnd.uniform(0.14, 0.28)), W * 0.2, H * 0.05)) / (core * 0.55))
    field = np.clip(1 - d / 5.2, 0, 1)
    img = bands(field, [(0.06, (40, 70, 190, 150)), (0.28, (110, 176, 255, 230)), (0.52, (255, 232, 110)), (0.70, (255, 252, 190)), (0.84, (255, 255, 255))])
    return img

def _wire(W, H, seed):
    """One frame of crawling lightning: a thin, wiry line running the length of the sprite, kinked and humped like a
    spark creeping over the ground, with a couple of hair-thin branches; white, with only a faint blue glow."""
    rnd = random.Random(seed); yy, xx = np.mgrid[0:H, 0:W].astype(float)
    def dist(pts):
        d = np.full((H, W), 1e9)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            vx, vy = bx - ax, by - ay; L = vx * vx + vy * vy or 1
            k = np.clip(((xx - ax) * vx + (yy - ay) * vy) / L, 0, 1)
            d = np.minimum(d, np.hypot(xx - (ax + k * vx), yy - (ay + k * vy)))
        return d
    pts = [(2.0, H / 2)]; x = 2.0; y = H / 2
    while x < W - 3:
        x = min(W - 2.0, x + rnd.uniform(3, 9)); y = min(H - 4.0, max(3.0, y + rnd.uniform(-1, 1) * H * 0.3 * (0.4 + rnd.random())))
        pts.append((x, y))
    d = dist(pts)
    for _ in range(3):                                            # branches: short, thinner, curling away and back
        ax, ay = pts[rnd.randrange(1, len(pts) - 1)]; br = [(ax, ay)]
        for j in range(3): ax += rnd.uniform(2, 6); ay = min(H - 2.0, max(1.0, ay + rnd.uniform(-1, 1) * H * 0.28)); br.append((ax, ay))
        d = np.minimum(d, dist(br) * 1.7)
    edge = np.clip(np.minimum(xx, W - 1 - xx) / 5, 0, 1)          # it thins out to nothing at both ends
    field = np.clip(1 - d / 2.6, 0, 1) * edge ** 0.5
    return bands(field, [(0.12, (70, 120, 230, 110)), (0.36, (170, 210, 255, 220)), (0.62, (236, 246, 255)), (0.8, (255, 255, 255))])

def bolts(folder):
    """6 frames each: the bolt (32x128) and the great bolt (48x128, thicker, more forks) - a different shape every frame."""
    _save(sheet([_bolt(32, 128, 100 + f, 1.0, 2) for f in range(6)]), folder, "bw_el_bolt")
    _save(sheet([_bolt(48, 128, 200 + f, 1.7, 3) for f in range(6)]), folder, "bw_el_greatbolt")
    _save(sheet([_wire(96, 32, 300 + f) for f in range(6)]), folder, "bw_el_wire")

def _crystal(img, tip_x, top, bottom, width, lean, seed):
    """One faceted ice crystal: a lit face, a shadowed face, a bright ridge between them, fracture lines and glints."""
    H, W = img.shape[:2]; rnd = random.Random(seed)
    for y in range(max(0, top), min(H, bottom)):
        v = (y - top) / max(1, bottom - top - 1)
        half = 0.7 + (width * (v / 0.55) ** 0.9 if v < 0.55 else width * (1 - 0.3 * ((v - 0.55) / 0.45)))
        cx = tip_x + lean * v * (bottom - top) * 0.22
        ridge = cx - half * 0.18
        for x in range(W):
            dx = x - cx
            if abs(dx) > half: continue
            edge = abs(dx) > half - 1.2
            if edge: col = (22, 60, 132)
            elif abs(x - ridge) < 0.9: col = (255, 255, 255)
            elif x < ridge: col = (226, 246, 255) if dx < -half * 0.62 else (176, 224, 255)
            else: col = (112, 176, 240) if dx < half * 0.55 else (64, 118, 208)
            if not edge and int(y * 0.5 + (x - cx) * 0.35 + seed) % 11 == 0 and x > ridge: col = (150, 204, 250)        # fractures
            if v < 0.08: col = (255, 255, 255) if not edge else col
            img[y, x] = col + (255,)
    for _ in range(3):                                                # glints: little four-point stars on the lit face
        gy = rnd.randrange(top + 6, max(top + 7, bottom - 6)); v = (gy - top) / max(1, bottom - top - 1)
        gx = int(tip_x + lean * v * (bottom - top) * 0.22 - width * 0.45 * min(1, v / 0.55))
        for ddx, ddy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            if 0 <= gy + ddy < H and 0 <= gx + ddx < W and img[gy + ddy, gx + ddx, 3] > 0: img[gy + ddy, gx + ddx] = (255, 255, 255, 255)

def ice(folder):
    """The spike (32x128) and the glacier (64x128, a cluster of five). Both sit in the TOP half of their sprite only: the
    particle is centred on the ground, so the empty half is underground and the crystal is seen to rise out of it."""
    s = np.zeros((128, 32, 4)); _crystal(s, 15.5, 0, 64, 9.5, 0, 1); _save(s, folder, "bw_el_shard")
    g = np.zeros((128, 64, 4))
    _crystal(g, 12, 26, 64, 7, -1.3, 2); _crystal(g, 52, 20, 64, 8, 1.2, 3); _crystal(g, 22, 34, 64, 6, -0.5, 4); _crystal(g, 43, 30, 64, 6, 0.6, 5)
    _crystal(g, 32, 0, 64, 12, 0, 6)
    _save(g, folder, "bw_el_glacier")

def small(folder):
    """16x16 sprites: droplet, bubble, snowflake, chip of ice, rising spark, static."""
    N = 16; y, x = np.mgrid[0:N, 0:N].astype(float); c = 7.5
    r = np.hypot(x - c, y - c)
    NAVY, BLUE, SKY, WHITE = (10, 26, 90), (34, 108, 224), (92, 190, 248), (255, 255, 255)
    # droplet: in the style of the water's cut - a white drop with a dark line round it and a touch of sky blue,
    # pointed at the top where it was torn off
    w = np.where(y < 9, np.clip(y - 2, 0, None) * 0.5, np.sqrt(np.clip(12.5 - (y - 9.2) ** 2, 0, None)))
    body = (np.abs(x - c) <= w) & (y >= 2) & (y <= 12.7)
    drop = np.zeros((N, N, 4)); drop[body] = WHITE + (255,); drop[body & (x > c + 0.4) & (y > 7.5)] = SKY + (255,)
    _save(outline(drop, NAVY), folder, "bw_el_drop")
    # "bubble": not a ring any more but a little curl of foam, like the ones along the cut - a white disc, a dark line
    # round it, a spiral wound inside
    foam = np.zeros((N, N, 4)); foam[r <= 5.2] = WHITE + (255,)
    for k in range(110):
        u = k / 110; rr = 4.1 * (1 - u) ** 0.9; an = u * 1.8 * math.tau
        qx, qy = int(round(c + math.cos(an) * rr)), int(round(c + math.sin(an) * rr))
        foam[qy, qx] = (NAVY if u < 0.75 else BLUE) + (255,)
    _save(outline(foam, NAVY), folder, "bw_el_bubble")
    ang = np.arctan2(y - c, x - c)
    arm = np.minimum.reduce([np.abs(np.sin(ang - k * math.pi / 3)) * r for k in range(3)])
    barb = (np.abs(r - 4.5) < 0.8) & (arm < 2.2)
    snow = bands(np.where(((arm < 0.75) & (r < 7.2)) | barb | (r < 1.5), 1.0, 0), [(0.5, (240, 250, 255))])
    _save(outline(snow, (90, 150, 220, 200)), folder, "bw_el_snow")
    chip = np.zeros((N, N, 4)); _crystal(chip, 7.5, 1, 15, 4.2, 0.6, 9); _save(chip, folder, "bw_el_chip")
    # a glowing speck torn off the fire: a lopsided lump, hot in the middle, not a star
    ang_ = np.arctan2(y - c, x - c); rim_ = 3.4 + 0.9 * np.sin(ang_ * 2 + 0.7) + 0.5 * np.sin(ang_ * 3 + 2.1)
    speck = np.clip(1 - np.hypot((x - c) / 1.25, (y - c) / 0.85) / rim_, 0, 1) * 1.15
    _save(outline(bands(speck, [(0.08, (150, 34, 10)), (0.3, (232, 96, 18)), (0.55, (255, 176, 52)), (0.8, (255, 236, 160))]), (62, 8, 6)), folder, "bw_el_ash")
    _save(_bolt(16, 16, 7, 0.55, 0), folder, "bw_el_static")

# ---------------------------------------------------------------- the cut itself: a different SHAPE for every element
# Each is painted in the same frame as the ordinary slash stroke (build.py: slash_art): a square, the cut an arc about its
# centre with outer radius R, SPAN degrees long and centred on the +x axis, t = 0 at the tail and 1 at the leading point.
SN, SR_, SPAN = 160, 0.88, 250.0
AZ_GROW = [(0.0, 0.38), (0.0, 0.72), (0.0, 1.0), (0.04, 1.0), (0.16, 1.0), (0.32, 1.0), (0.5, 1.0)]   # the water cut as animation: how much of the arc each frame is drawn over
REVEAL = [(0.0, 0.3), (0.0, 0.62), (0.0, 1.0), (0.2, 1.0), (0.48, 1.0), (0.74, 1.0), (0.9, 1.0)]     # drawn tail to head, then wiped from the tail

def _polar():
    c = (SN - 1) / 2; yy, xx = np.mgrid[0:SN, 0:SN].astype(float)
    dx, dy = (xx - c) / c, (c - yy) / c
    r, a = np.hypot(dx, dy), np.degrees(np.arctan2(dy, dx))
    return xx, yy, r, a, np.clip((a + SPAN / 2) / SPAN, 0, 1), np.abs(a) < SPAN / 2
def _xy(r, t):
    """Pixel position of the point at radius r (0..1) and arc position t (0..1)."""
    a = math.radians(-SPAN / 2 + t * SPAN); c = (SN - 1) / 2
    return c + math.cos(a) * r * c, c - math.sin(a) * r * c
def _taper(t, head=0.5):
    return np.clip(t / 0.5, 0, 1) ** 0.7 * np.clip((1 - t) / head, 0, 1) ** 0.6

def stroke_tide():
    """Water drawn like a woodblock wave. A moderately broad stream made of many parallel stripes - deep blue, blue,
    sky blue and white, each with a hard edge - sweeps round the cut, fraying into separate streaks at its tail; a
    second, slimmer stream crosses over and under it. Curls of white foam ride both edges and break at the head, and
    droplets are flung off. A dark line runs round every shape."""
    xx, yy, r, a, t, on = _polar(); sc = SN / 160.0
    NAVY, DEEP, BLUE, SKY, PALE, WHITE, GREY = (14, 40, 130), (30, 112, 232), (44, 152, 250), (118, 212, 255), (204, 242, 255), (255, 255, 255), (150, 176, 214)
    img = np.zeros((SN, SN, 4))
    def ribbon(off, w0, amp, freq, ph, stripes, tail=0.25, t0=0.02, t1=1.0):
        """A stream: `stripes` lists its colours from the inner edge outwards (None = a dark parting line)."""
        u = np.clip((t - t0) / (t1 - t0), 0, 1)
        mid = SR_ - off - w0 * 0.5 + amp * np.sin(u * freq + ph) * np.clip(u * 3, 0, 1)
        half = w0 * 0.5 * np.clip(u / 0.45, 0, 1) ** 0.75 * np.clip((1 - u) / 0.10, 0, 1) ** 0.6 + 1e-6
        d = (r - mid) / half
        inside = (np.abs(d) <= 1) & on & (t > t0) & (t < t1)
        g = np.clip((d + 0.04 * np.sin(u * 13 + ph) + 0.86) / 1.72, 0, 0.9999)             # 0..1 across the stripes; they sway but stay sharp
        k = (g * len(stripes)).astype(int)
        cols = np.array([c if c else NAVY for c in stripes])
        rgb = cols[k]
        rgb[np.abs(d) > 0.86] = NAVY                                                       # the outline
        # at the tail the stream comes apart into separate streaks: every other stripe drops out, further up for some
        gap = (u < tail * (0.55 + 0.45 * ((k * 7) % 5) / 4)) & (k % 2 == 1)
        img[inside & ~gap, :3] = rgb[inside & ~gap]; img[inside & ~gap, 3] = 255
    # the slim stream first (it passes under the broad one where they cross), then the broad one
    ribbon(0.165, 0.088, 0.070, 7.5, 2.2, [BLUE, WHITE, SKY, None, DEEP, PALE], t0=0.06, t1=0.94)
    ribbon(0.00, 0.166, 0.028, 5.5, 0.4, [DEEP, BLUE, WHITE, SKY, BLUE, None, DEEP, SKY, WHITE, PALE, BLUE], tail=0.34)      # moderately broad: room for every colour
    def curl(cx, cy, rad, turn=1):
        """One curl of foam: a white disc with a dark edge and a spiral line wound inside it."""
        d = np.hypot(xx - cx, yy - cy)
        img[d <= rad + 1.1 * sc] = NAVY + (255,); img[d <= rad] = WHITE + (255,)
        for k in range(int(rad * 20)):
            u = k / (rad * 20); rr = rad * 0.8 * (1 - u) ** 0.9; ang = turn * u * 1.8 * math.tau
            qx, qy = int(round(cx + math.cos(ang) * rr)), int(round(cy + math.sin(ang) * rr))
            if 0 <= qx < SN and 0 <= qy < SN: img[qy, qx] = (NAVY if u < 0.75 else BLUE) + (255,)
    def foam(rr, tt, rad, turn=1):                                       # a clump: one big curl and smaller ones beside it
        x, y = _xy(rr, tt); rad = rad * sc * 0.8
        for ox, oy, k in ((0, 0, 1.0), (rad * 1.05, rad * 0.3, 0.62), (-rad * 0.85, rad * 0.55, 0.55), (rad * 0.2, -rad * 1.0, 0.5)):
            curl(x + ox, y + oy, rad * k, turn)
    rnd = random.Random(5)
    for tt in (0.14, 0.29, 0.45, 0.61, 0.75): foam(SR_ + 0.03 - rnd.random() * 0.03, tt, 4.2 + rnd.random() * 1.8, rnd.choice([-1, 1]))       # riding the outer edge
    for tt in (0.22, 0.5, 0.68): foam(SR_ - 0.325 + rnd.random() * 0.02, tt, 3.4 + rnd.random() * 1.4, rnd.choice([-1, 1]))                    # and the inner
    for rr, tt, rad in ((SR_ - 0.05, 0.91, 7.6), (SR_ - 0.17, 0.955, 6.2), (SR_ + 0.02, 0.84, 5.4), (SR_ - 0.26, 0.89, 4.8), (SR_ - 0.11, 0.99, 4.6)): foam(rr, tt, rad)       # the breaking head
    for _ in range(64):                                                  # droplets, thickest round the head
        tt = rnd.random() ** 0.6; x, y = _xy(SR_ - 0.11 + (rnd.random() - 0.5) * 0.40, tt); x, y = int(x), int(y)
        if 1 <= x < SN - 2 and 1 <= y < SN - 2 and img[y, x, 3] == 0:
            img[y, x] = WHITE + (255,)
            if rnd.random() < 0.4: img[y, x + 1] = WHITE + (255,)
    return outline(img, NAVY)

def fire_tongue(x, y, ang, L, wid, bend=0.0, hot=0.0, shape=None):
    """A tongue of flame in the cut's own fire bands: fat at its root, a long point, curving by `bend` - as a field
    (0 outside) over a picture `shape` (h, w)."""
    h, w = shape; yy, xx = np.mgrid[0:h, 0:w].astype(float); xx -= x; yy -= y
    al = xx * math.cos(ang) + yy * math.sin(ang); pe = -xx * math.sin(ang) + yy * math.cos(ang)
    u = np.clip(al / L, 0, 1); cpe = pe - bend * L * u * u
    wd = wid * (1 - u) ** 1.1 * np.clip((al + wid * 0.5) / (wid * 1.2 + 1e-6), 0, 1) ** 0.5 + 0.3
    m = (al > -wid * 0.6) & (al < L) & (np.abs(cpe) < wd)
    return np.where(m, np.clip((1 - np.abs(cpe) / wd) * (0.95 - 0.55 * u) + hot, 0.11, 1), 0)


def stroke_ember():
    """A crescent of fire: a white-hot leading edge, the inner side torn into tongues that trail back towards the tail;
    off its outer edge a few long tongues of flame sweep back and curl out, a flourish of flame rises off its head, and
    flecks of flame are flung off it - each with a dark line round it."""
    xx, yy, r, a, t, on = _polar(); sc = SN / 160.0; K_ = 0.84; r = r / K_; _xy_ = globals()["_xy"]
    _xy = lambda rr, tt: _xy_(rr * K_, tt)                                   # (drawn at 84% to leave room for the tongues; elementStroke draws it larger to match)
    depth = SR_ - r                                                       # > 0 inside the outer edge
    tongues = noise(t * 46 - depth * 30, depth * 9, 31) * 0.6 + noise(t * 96 - depth * 52, depth * 20, 33) * 0.4      # many narrow tongues, close together
    width = 0.36 * _taper(t) * (0.45 + 1.0 * tongues) + 1e-6
    d = depth / width                                                     # 0 at the rim .. 1 at the flame tips
    field = np.where((d >= 0) & (d <= 1) & on, np.clip(1 - d, 0, 1) ** 0.85 * (0.55 + 0.6 * np.clip(t * 1.4, 0, 1)) + 0.12 * (tongues - 0.5), 0)
    c = (SN - 1) / 2; rnd = random.Random(8); extra = np.zeros(field.shape)
    for j in range(11):                                                   # long tongues swept back off the outer edge, curling out
        tt = 0.22 + 0.74 * (j + rnd.uniform(-0.3, 0.3)) / 10; tp = float(_taper(np.array(tt)))
        if tp < 0.25: continue
        aa = math.radians(-SPAN / 2 + tt * SPAN); x, y = _xy(SR_ - 0.03, tt)
        ang = math.atan2(-math.sin(aa) * 1.0 + math.cos(aa) * 0.55, math.cos(aa) * 1.0 + math.sin(aa) * 0.55)
        extra = np.maximum(extra, fire_tongue(x, y, ang, c * rnd.uniform(0.16, 0.3) * tp, c * rnd.uniform(0.045, 0.07) * tp + sc, bend=rnd.uniform(0.5, 0.9), hot=0.2 * tt, shape=field.shape))
    hx, hy = _xy(SR_ - 0.06, 0.985); ah = math.radians(-SPAN / 2 + 0.985 * SPAN)           # a flourish off the head
    extra = np.maximum(extra, fire_tongue(hx, hy, math.atan2(-math.cos(ah) * 0.8 - math.sin(ah) * 0.6, -math.sin(ah) * 0.8 + math.cos(ah) * 0.6), c * 0.24, c * 0.07, bend=-0.8, hot=0.35, shape=field.shape))
    field = np.where(field > 0, field, extra * (r > SR_ - 0.08))
    for j in range(int(26 * sc)):                                         # flecks of flame flung off, each a little comma
        tt = rnd.uniform(0.15, 1.0); rr = SR_ + rnd.uniform(0.04, 0.22); x, y = _xy(rr, tt)
        aa = math.radians(-SPAN / 2 + tt * SPAN); ang = math.atan2(-math.sin(aa) * 0.6 + math.cos(aa) * 0.8, math.cos(aa) * 0.6 + math.sin(aa) * 0.8)
        fl = fire_tongue(x, y, ang + math.pi, c * rnd.choice((0.02, 0.035, 0.05, 0.07)), c * rnd.uniform(0.012, 0.022) + 0.7, bend=rnd.choice((0.5, 0.9, -0.4)), hot=0.25, shape=field.shape)   # (commas and teardrops of every size)
        field = np.where(field > 0, field, fl)
    img = bands(field, FIRE)
    for _ in range(int(22 * sc)):                                         # sparks shed just inside the inner edge (not out in the hollow)
        tt = rnd.uniform(0.15, 1.0); x, y = _xy(SR_ - 0.36 * float(_taper(np.array(tt))) * 1.1 - rnd.random() * 0.06, tt); x, y = int(x), int(y)
        if img[y, x, 3] == 0: img[y, x] = rnd.choice([(255, 214, 90), (255, 132, 22)]) + (255,)
    return outline(img, (62, 8, 6))

def stroke_storm():
    """Not a smooth arc at all: two jagged lines of lightning chasing each other round the cut, forking outwards."""
    rnd = random.Random(12); yy, xx = np.mgrid[0:SN, 0:SN].astype(float)
    def dist(pts):
        d = np.full((SN, SN), 1e9)
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            vx, vy = bx - ax, by - ay; L = vx * vx + vy * vy or 1
            k = np.clip(((xx - ax) * vx + (yy - ay) * vy) / L, 0, 1)
            d = np.minimum(d, np.hypot(xx - (ax + k * vx), yy - (ay + k * vy)))
        return d
    d = np.full((SN, SN), 1e9)
    for base, jit, core, n in ((SR_ - 0.05, 0.085, 1.0, 17), (SR_ - 0.19, 0.07, 0.7, 14)):
        pts = [_xy(base + (jit if k % 2 else -jit) * (0.5 + rnd.random()) * min(1, k / 2, (n - k) / 2), k / n) for k in range(n + 1)]
        d = np.minimum(d, dist(pts) / core)
        for _ in range(4):                                               # forks: short, kinked, pointing outward and back
            k = rnd.randrange(3, n - 2); x0, y0 = pts[k]; tt = k / n; fork = [(x0, y0)]
            for j in (1, 2, 3): fork.append(_xy(base + 0.05 * j + rnd.uniform(-0.02, 0.03), tt - 0.03 * j + rnd.uniform(-0.015, 0.015)))
            d = np.minimum(d, dist(fork) / (core * 0.55))
    field = np.clip(1 - d / 4.6, 0, 1)
    return bands(field, [(0.08, (40, 70, 190, 160)), (0.3, (110, 176, 255, 235)), (0.52, (255, 232, 110)), (0.70, (255, 252, 190)), (0.84, (255, 255, 255))])

def stroke_storm_blade():
    """The cut itself for the storm, laid under its jagged lines: a slim crescent of light - white at the edge, yellow
    behind it, a blue corona - its inner side bristling with short spikes of discharge that lean back to the tail."""
    xx, yy, r, a, t, on = _polar()
    depth = SR_ + 0.03 - r
    saw = (t * 26) % 1.0                                                  # a row of teeth, each leaning back to the tail
    spikes = saw ** 2.2 * (0.45 + 0.9 * noise(np.floor(t * 26), 0 * t, 51))
    width = (0.085 + 0.20 * spikes) * _taper(t, 0.2) + 1e-6
    d = depth / width
    lead = np.clip(1 - np.abs(depth - 0.012) / (0.022 * _taper(t, 0.2) + 1e-6), 0, 1)            # pure white right on the edge
    field = np.where((d >= -0.2) & (d <= 1) & on, np.clip(1 - np.clip(d, 0, 1), 0, 1) ** 0.9 * (0.6 + 0.4 * np.clip(t * 1.6, 0, 1)), 0)
    field = np.maximum(field, lead * on)
    return bands(field, [(0.05, (40, 70, 190, 130)), (0.2, (110, 176, 255, 220)), (0.42, (255, 226, 96)), (0.66, (255, 250, 180)), (0.85, (255, 255, 255))])

def stroke_storm_body():
    """The storm's cut, under its jagged lines: a crescent of light - pure white on the leading edge, yellow behind it,
    a blue corona - whose inner side is a long row of sharp teeth, every one leaning back towards the tail like the
    edge of a saw in motion. Moderately thick, so it reads at a glance."""
    xx, yy, r, a, t, on = _polar()
    depth = SR_ + 0.03 - r
    saw = (t * 26) % 1.0                                                  # a row of teeth, each leaning back to the tail
    spikes = saw ** 2.2 * (0.45 + 0.9 * noise(np.floor(t * 26), 0 * t, 51))
    width = (0.125 + 0.25 * spikes) * _taper(t, 0.2) + 1e-6
    d = depth / width
    lead = np.clip(1 - np.abs(depth - 0.016) / (0.03 * _taper(t, 0.2) + 1e-6), 0, 1)            # pure white right on the edge
    field = np.where((d >= -0.15) & (d <= 1) & on, np.clip(1 - np.clip(d, 0, 1), 0, 1) ** 0.9 * (0.6 + 0.4 * np.clip(t * 1.6, 0, 1)), 0)
    field = np.maximum(field, lead * on)
    img = bands(field, [(0.05, (56, 96, 214)), (0.2, (110, 176, 255)), (0.42, (255, 226, 96)), (0.66, (255, 250, 180)), (0.85, (255, 255, 255))])
    return outline(img, (24, 30, 110))

def stroke_frost():
    """A hard, thin crescent of ice with crystals standing out of its edge: long spikes that lean back from the cut."""
    xx, yy, r, a, t, on = _polar()
    img = np.zeros((SN, SN, 4)); EDGE, DARK, MID, LIGHT, WHITE = (22, 60, 132), (64, 118, 208), (112, 176, 240), (190, 232, 255), (255, 255, 255)
    width = 0.10 * _taper(t, 0.2) + 1e-6
    d = (SR_ - 0.10 - r) / width + 1                                      # the blade of ice itself: 0 outer .. 1 inner
    inside = (d >= 0) & (d <= 1) & on
    col = np.where(d < 0.22, 4, np.where(d < 0.5, 3, np.where(d < 0.8, 2, 1)))
    col = np.where((np.floor(t * 34) % 5 == 0) & (d > 0.25), np.maximum(col - 1, 1), col)          # facets along its length
    pal = np.array([EDGE, DARK, MID, LIGHT, WHITE]); img[inside, :3] = pal[col[inside]]; img[inside, 3] = 255
    rnd = random.Random(21)
    def spike(tt, length, base_w, lean):
        """A crystal from the crescent's outer edge outwards, its tip dragged back along the arc by `lean`."""
        bx, by = _xy(SR_ - 0.10, tt); tx, ty = _xy(SR_ - 0.10 + length, tt - lean)
        ax, ay = tx - bx, ty - by; L = math.hypot(ax, ay) or 1; ux, uy = ax / L, ay / L
        k = ((xx - bx) * ux + (yy - by) * uy) / L                         # 0 at the base .. 1 at the tip
        s = (xx - bx) * -uy + (yy - by) * ux                              # signed distance from the axis
        half = base_w * np.clip(1 - k, 0, 1) ** 0.9
        m = (k >= -0.05) & (k <= 1) & (np.abs(s) <= half)
        c = np.where(np.abs(s) > half - 1.0, 0, np.where(np.abs(s) < 0.6, 4, np.where(s < 0, 3, 2)))
        c = np.where((k > 0.86) & (c > 0), 4, c)
        img[m, :3] = pal[c[m]]; img[m, 3] = 255
    for i in range(13):
        tt = 0.12 + i * 0.066
        spike(tt, (0.10 + 0.16 * rnd.random()) * (0.5 + _taper(np.array(tt), 0.3)), 2.2 + rnd.random() * 1.6, 0.03 + rnd.random() * 0.05)
    for i in range(7): spike(0.2 + i * 0.1, -(0.06 + 0.07 * rnd.random()), 1.6, 0.04)             # a few short ones inward
    for _ in range(34):                                                   # ice dust
        x, y = _xy(SR_ - 0.1 + (rnd.random() - 0.4) * 0.45, rnd.random()); x, y = int(x), int(y)
        if 0 <= x < SN and 0 <= y < SN and img[y, x, 3] == 0: img[y, x] = rnd.choice([WHITE, LIGHT]) + (255,)
    return outline(img, EDGE)


AZ = dict(INK=(14, 18, 26), NAVY=(10, 60, 150), DEEP=(12, 140, 200), CYAN=(34, 200, 236), CYAN2=(58, 214, 242), LIGHT=(127, 230, 255),
          WHITE=(255, 255, 255), PALE=(200, 244, 255), BOLT=(232, 255, 255), BOLTE=(159, 228, 255))
# the streaks across the body, inner (concave) edge to outer: cyan water with white and black brush streaks in its outer half
AZ_STREAKS = ["NAVY", "DEEP", "DEEP", "CYAN", "CYAN2", "CYAN", "LIGHT", "CYAN", "CYAN2", "INK", "WHITE", "WHITE", "CYAN", "INK", "WHITE", "LIGHT", "INK", "WHITE", "WHITE", "PALE"]
def stroke_azure(frame=2, kind="cut"):
    """The Azure Dragon's cut, after the anime's water breathing: a thick crescent of flat saturated cyan water, deep
    blue at its inner edge; a few long white and black brush streaks of different lengths run through it, breaking and
    forking, and at its tail it splinters into bristles. Its outer edge tears into white foam - tongues peeling off it
    and leaning back along the cut - and at its head the water rears up into a lip of foam that curls over and breaks
    forward, throwing spray of every size ahead and outward. Heavy jagged black ink outside and on the foam, cracks in
    the foam running with the flow. `frame` (0..6): the lip rises (1-2), curls over and breaks (3), bursts ahead (4),
    and the whole comes apart into flying spray (5-6). `kind`: "cut", "great" (a heavier wave for finishers) or "twin"
    (two slimmer streams wound about each other, for spins)."""
    xx, yy, r, a, t, on = _polar(); c = (SN - 1) / 2; px = 1 / c
    tt = (a + SPAN / 2) / SPAN; u = np.clip(tt, 0, 1)
    img = np.zeros((SN, SN, 4)); rnd = random.Random(41 + frame * 17 + len(kind))
    def put(m, col): img[m, :3] = AZ[col] if isinstance(col, str) else col; img[m, 3] = 255
    big = {"cut": 1.0, "great": 1.25, "twin": 0.6}[kind]; RM = 0.6
    stage = [0.0, 0.35, 0.75, 0.95, 1.25, 1.25, 1.25][frame]              # how far the head has reared, curled and slammed down
    REAR, CURL, SLAM = [(0, 0, 0), (0.45, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 1, 1), (1, 1, 1)][frame]
    lo, hi = REVEAL[frame]
    if frame == 5: lo = 0.4                                                                                  # (the tearing body keeps more of itself)
    def crescent(RM, thick, ph=0.0, wob=0.0, rim=True):
        prof = np.clip(u / 0.5, 0, 1) ** 1.7 * np.where(u > 0.72, 1 - 0.15 * ((u - 0.72) / 0.28), 1) * np.clip((1.0 - u) / 0.08, 0, 1) ** 0.5
        prof = prof * (0.72 if SLAM and frame == 4 else 1) * np.clip((u - lo) / 0.22, 0, 1) ** 1.3 * (np.clip((hi - u) / 0.07, 0, 1) ** 0.6 if hi < 1 else 1)
        TH = thick * prof; mid = RM + wob * np.sin(u * 7 + ph) * np.clip(u * 3, 0, 1)
        inner, outer = mid - TH * 0.5, mid + TH * 0.5; g = (r - inner) / np.maximum(TH, 1e-4)
        body = (g >= 0) & (g <= 1) & (tt >= 0) & (tt <= 1) & (TH > 1.5 * px)
        keep = body & ~((u < 0.2) & (np.abs(((g * 3) % 1) - 0.5) < 0.12 * (1 - u / 0.2)))                       # the tail parts into three clean tines
        put(keep, "CYAN"); pin = np.sin(np.pi * np.clip((u - 0.08) / 0.9, 0, 1)) ** 1.5 * 1.4; put(keep & (g < (0.1 + 0.2 * noise(u * 6, 1, 35)) * pin) & (g > 0.04), "DEEP"); put(keep & (g < (0.06 + 0.06 * noise(u * 5, 2, 36)) * pin), (32, 64, 192))
        for k, (gc, w, u0, u1, col) in enumerate(((0.38, 4.4, 0.1, 0.48, "WHITE"), (0.43, 4.0, 0.52, 0.8, "WHITE"), (0.47, 1.6, 0.14, 0.46, "INK"), (0.52, 2.4, 0.45, 0.92, "INK"),
                                                   (0.64, 3.6, 0.3, 0.7, "WHITE"), (0.68, 1.4, 0.32, 0.66, "INK"), (0.66, 3.0, 0.74, 0.97, "WHITE"), (0.8, 2.2, 0.25, 0.8, "LIGHT"))):
            v = np.clip((u - u0) / (u1 - u0), 0, 1); swell = v ** 1.3 * np.clip((1 - v) / 0.15, 0, 1) ** 0.6                                # each stroke swells and thins along its length
            gl = gc + 0.09 * (noise(u * 3.5, k, 40 + k) - 0.5) + 0.05 * np.sin(u * 6 + k * 2)                     # and wanders, now crossing another
            m = keep & (np.abs(r - (inner + gl * TH)) < w * px * swell) & (u > u0) & (u < u1)
            m &= ~((v < 0.25) & (noise(u * 50, k * 4, 50 + k) > 0.55))                                              # dry-brush skips where it begins
            put(m, col)
        if rim:                                                                                                    # sheets of white tearing off the outer edge, leaning back along the cut
            for k, (uc, du, L) in enumerate(((0.62, 0.04, 7), (0.76, 0.05, 10), (0.87, 0.04, 8))):
                L = L * big * (0.6 + 0.5 * min(stage, 1)) * (1 - 0.45 * SLAM); dd = (r - outer) / px
                v = (tt - (uc - du)) / (2 * du) - dd / max(L, 1) * 0.55                                            # (the sheet leans back as it leaves the edge)
                m = (v > 0) & (v < 1) & (dd > -TH / px * 0.15) & (dd < L * np.sin(np.pi * np.clip(v, 0, 1)) ** 0.8 * (1 - 0.6 * v) * (0.75 + 0.5 * noise(tt * 90, k, 64))) & (tt > 0.2)      # (torn at its edge)
                put(m, "WHITE")
            fr_ = random.Random(300 + frame)
            for k in range(int(6 * big)):                                                                         # white flicks flying off all along the rim, and blobs of foam beyond them
                uc = 0.58 + 0.4 * (k + fr_.random() * 0.8) / (6 * big)
                if uc > hi or uc < lo + 0.05: continue
                ang = math.radians(-SPAN / 2 + uc * SPAN); thk = 0.42 * big * min(1, uc / 0.5) ** 1.7; ro = (RM + thk * 0.5) * c
                L = (4 + fr_.random() * 5) * big * (0.6 + 0.6 * min(stage, 1)); bk = -0.3 - fr_.random() * 0.5
                ox, oy = c + math.cos(ang) * ro, c - math.sin(ang) * ro; dx, dy = math.cos(ang) * 0.8 - math.sin(ang) * bk * -0.6, -math.sin(ang) * 0.8 - math.cos(ang) * bk * 0.6
                dl = math.hypot(dx, dy); dx, dy = dx / dl, dy / dl; al = (xx - ox) * dx + (yy - oy) * dy; pe = -(xx - ox) * dy + (yy - oy) * dx
                put((al > -1) & (al < L) & (np.abs(pe - 0.012 * al * al) < 1.9 * (1 - np.clip(al / L, 0, 1)) + 0.4), "WHITE")
                if fr_.random() < 0.6:
                    bx, by = ox + dx * (L + 3 + frame * 1.5), oy + dy * (L + 3 + frame * 1.5); br = 1.5 + fr_.random() * 2.5 * big
                    al2 = (xx - bx) * dx + (yy - by) * dy; pe2 = -(xx - bx) * dy + (yy - by) * dx                  # a teardrop: round ahead, tail pointing back along its flight
                    put((np.hypot(al2, pe2) < br) | ((al2 < 0) & (al2 > -br * 2.6) & (np.abs(pe2) < br * (1 + al2 / (br * 2.6)))), "WHITE")
        if rim:                                                                                                    # spray off the inner edge and the tail, too
            fr2 = random.Random(400 + frame)
            for k in range(0):
                uc = lo + 0.1 + (min(hi, 0.95) - lo - 0.1) * fr2.random()
                ang = math.radians(-SPAN / 2 + uc * SPAN); thk = 0.42 * big * min(1, uc / 0.5) ** 1.7; ro = (RM - thk * 0.5) * c
                if thk < 0.03: ro = RM * c
                dx, dy = -math.cos(ang) * 0.7 - math.sin(ang) * 0.7, math.sin(ang) * 0.7 - math.cos(ang) * 0.7; dl = math.hypot(dx, dy); dx, dy = dx / dl, dy / dl
                L = 4 + fr2.random() * 8 * big; ox, oy = c + math.cos(ang) * ro, c - math.sin(ang) * ro
                al = (xx - ox) * dx + (yy - oy) * dy; pe = -(xx - ox) * dy + (yy - oy) * dx
                put((al > -1) & (al < L) & (np.abs(pe) < 1.6 * (1 - np.clip(al / L, 0, 1)) + 0.3), "WHITE")
                if fr2.random() < 0.5: bx, by = ox + dx * (L + 3), oy + dy * (L + 3); put(np.hypot(xx - bx, yy - by) < 1.6 + fr2.random() * 1.5, "PALE")
        return inner, outer, TH
    if kind == "twin":
        crescent(RM, 0.2, 0.0, 0.1); inner, outer, TH = crescent(RM, 0.2, math.pi, 0.1)          # two streams winding about each other
    else:
        inner, outer, TH = crescent(RM - 0.02, 0.5 * big)
    # the lip at the head: rears up off the outer edge (1-2), curls over the body (3) and slams down (4); a few big flat shapes of foam
    THh = 0.42 * big * 0.85 * c
    def at_(uu, rr): ang = math.radians(-SPAN / 2 + uu * SPAN); return c + math.cos(ang) * rr * c, c - math.sin(ang) * rr * c
    lip = np.zeros(r.shape, bool); core = np.zeros(r.shape, bool); pts = []
    rear, curl, slam = REAR, CURL, SLAM
    n_ = 72
    for q in range(n_ + 1):                                                                                      # reared: standing tall; curled: rolled forward over the body; slammed: flattened down ahead of it
        sv = q / n_ * min(1.0, 0.45 + 0.55 * rear)
        uu = 0.8 + (0.04 + 0.2 * curl + 0.12 * slam) * sv; rise = (0.46 - 0.22 * curl - 0.3 * slam) * math.sin(math.pi * min(sv / (0.85 - 0.3 * curl), 1) * 0.5) * rear
        down = (0.5 * max(0, sv - 0.4) ** 1.2 * 2.2) * curl * (1 + 1.0 * slam)
        w = THh * (0.24 * (1 - sv) ** 0.7 + 0.03) * (1 + 0.25 * slam) * np.clip((1 - sv) / 0.18 + 0.35, 0, 1); rr = min(0.97 - w / c * 1.15, RM + 0.42 * big * 0.4 + (rise - down) * big); rr = max(rr, RM + 0.04) if slam > 0.5 else rr; x, y = at_(uu, rr); pts.append((x, y, w))
        d = np.hypot(xx - x, yy - y); ang = np.arctan2(yy - y, xx - x)
        lip |= d < w * (1 + 0.3 * np.clip(np.sin(ang * 4 + q * 1.3), 0, 1) * (np.hypot(xx - c, yy - c) > rr * c))    # solid, saw-toothed on its outer side
        core |= d < w * 0.22
    if stage > 0:
        put(lip, "WHITE"); lipink = np.zeros(r.shape, bool)
        for q in range(6, n_ - 6, 3):                                                                              # short ink strokes inside the foam, following the curl
            if (q // 3) % 3 == 2: continue
            x0_, y0_, w0 = pts[q]; x1_, y1_, _ = pts[q + 3]; dx_, dy_ = x1_ - x0_, y1_ - y0_; L_ = math.hypot(dx_, dy_) or 1
            nx_, ny_ = -dy_ / L_, dx_ / L_; off = w0 * (0.35 if q % 2 else -0.1)
            al = ((xx - x0_ - nx_ * off) * dx_ + (yy - y0_ - ny_ * off) * dy_) / L_; pe = -(xx - x0_ - nx_ * off) * ny_ * -1 + 0
            pe = (xx - x0_ - nx_ * off) * nx_ + (yy - y0_ - ny_ * off) * ny_
            lipink |= (al > 0) & (al < L_ * 1.2) & (np.abs(pe) < 0.9)
        put(lipink & lip, "INK")
        under = lip & (np.hypot(xx - c, yy - c) < (RM + 0.2) * c) & ~(np.roll(lip, -2, 0) & np.roll(lip, 2, 0) & np.roll(lip, 2, 1) & np.roll(lip, -2, 1))
        put(under, "DEEP")
        if curl > 0.5 and slam < 0.5:                                                                               # the shadow pocket under the curl
            x, y, _ = pts[int(n_ * 0.7)]; x2, y2, _ = pts[int(n_ * 0.35)]; px_, py_ = (x + x2) / 2, (y + y2) / 2
            pocket = (np.hypot(xx - px_, yy - py_) < THh * 0.16) & ~lip & (img[..., 3] > 0); put(pocket, (32, 64, 192))                       # flat shapes: white over, pale sky blue under
        if slam > 0.5:                                                                                            # where it lands: a low, wide skirt of foam thrown out sideways along the line of the cut, both ways
            x, y, _ = pts[-1]; ta = math.radians(-SPAN / 2 + 1.1 * SPAN); tx, ty = -math.sin(ta), -math.cos(ta); nx_, ny_ = math.cos(ta), -math.sin(ta)
            for sgn in (1, -1):
                for q in range(4):
                    L = (26 - 5 * q) * big; hgt = (12 - 2.5 * q) * big; ox_, oy_ = x + nx_ * q * 2.5, y + ny_ * q * 2.5
                    al = ((xx - ox_) * tx + (yy - oy_) * ty) * sgn; pe = (xx - ox_) * nx_ + (yy - oy_) * ny_
                    lobe = (al > 0) & (al < L) & (pe > -3) & (pe < hgt * np.sin(np.pi * np.clip(al / L, 0, 1)) ** 0.6 * (0.7 + 0.5 * noise(al * 0.4, q + 3 * sgn, 65)))
                    put(lobe, "WHITE"); put(lobe & (pe < 2.5), "LIGHT")
        if False:                                                                             # claws of foam reaching forward from the end of the curl
            x, y, _ = pts[-1]
            for q in range(4):
                aa = math.radians(SPAN / 2 + 95 + q * 18); L = (7 + 4 * q) * big * (1 + 0.4 * slam); dx, dy = math.cos(aa), -math.sin(aa)
                al = (xx - x) * dx + (yy - y) * dy; pe = -(xx - x) * dy + (yy - y) * dx
                put((al > 0) & (al < L) & (np.abs(pe + 0.02 * al * al / L * 6) < 2.6 * (1 - al / L) + 0.6), "WHITE")
    # spray thrown ahead and outward off the lip and the torn edge: shards of every size, further each frame
    for q in range(int((5 + 6 * stage) * big) if frame >= 2 else 0):
        src = rnd.random(); uu = (0.84 if q % 2 else 1.02) + rnd.gauss(0, 0.035); fly = (frame - 1.5) * (3 + 10 * src) * big
        x0, y0 = at_(min(uu, 1.08), RM + 0.42 * big * 0.5 + 0.04 + rnd.random() * 0.12)
        out = math.radians(-SPAN / 2 + uu * SPAN); dirx, diry = math.cos(out + 0.5), -math.sin(out + 0.5)
        x0 += dirx * fly + rnd.uniform(-3, 3); y0 += diry * fly + (frame - 4) * 2.5 * (frame > 4)
        L = (8 - 4 * src) * big; W = max(1.5, L * 0.45)
        al = (xx - x0) * dirx + (yy - y0) * diry; pe = -(xx - x0) * diry + (yy - y0) * dirx
        drop = (np.hypot(al - L * 0.4, pe) < W * 1.1) | ((al < L * 0.4) & (al > -L) & (np.abs(pe) < W * 1.1 * (al + L) / (L * 1.4)))   # teardrops flying outward
        put(drop, "WHITE" if q % 3 else "LIGHT")
    if frame == 5:                                                                                               # it tears apart: the body broken into ribbons and clumps, each flung outward along the swing
        src = img.copy(); img[:] = 0; cuts = [lo + (1.3 - lo) * f_ for f_ in (0, 0.3, 0.55, 0.74, 0.87, 1.0)]; jag = 0.35 * (r - RM) + 0.03 * (noise(xx * 0.15, yy * 0.15, 77) - 0.5)
        for q in range(5):
            u0, u1 = cuts[q] + 0.04, cuts[q + 1] - 0.05                                                        # ragged gaps between the chunks
            m = (src[..., 3] > 0) & (tt + jag >= u0) & (tt + jag < u1) & np.any(src[..., :3] != AZ["INK"], axis=-1); ys_, xs_ = np.nonzero(m)
            if len(xs_) == 0: continue
            am = math.radians(-SPAN / 2 + (u0 + u1) / 2 * SPAN); sh = 7 + 6 * q; ox, oy = int(round(math.cos(am + 0.7) * sh)), int(round(-math.sin(am + 0.7) * sh))
            tx, ty = np.clip(xs_ + ox, 0, SN - 1), np.clip(ys_ + oy, 0, SN - 1); img[ty, tx] = src[ys_, xs_]
    if frame == 6:                                                                                               # the last of it: scraps of foam and drops of water flung wide
        img[:] = 0; br_ = random.Random(506)
        for q in range(int(6 * big)):
            cl = (0.62, 0.86, 1.04)[q % 3]; dq = br_.random(); uc = cl + br_.uniform(-0.07, 0.07) - dq * 0.1; ang = math.radians(-SPAN / 2 + min(uc, 1.1) * SPAN)
            ro = (RM + 0.1) * c + 2 + dq * 20 + br_.uniform(-6, 6)
            x, y = c + math.cos(ang) * ro, c - math.sin(ang) * ro; rad = (7 - 3 * dq) * big
            out_ = ang + 0.5 + br_.uniform(-0.3, 0.3); dx, dy = math.cos(out_), -math.sin(out_)
            al = (xx - x) * dx + (yy - y) * dy; pe = -(xx - x) * dy + (yy - y) * dx; ang2 = np.arctan2(pe, al)
            scrap = (np.hypot(al, pe) < rad * (1 + 0.3 * np.sin(ang2 * 3 + q))) | ((al < 0) & (al > -rad * 3) & (np.abs(pe) < rad * 0.6 * (1 + al / (rad * 3))))
            put(scrap, ("WHITE", "WHITE", "CYAN", "LIGHT")[q % 4])
    # heavy jagged black ink outside (2-3 px), thin inside; broken here and there
    a_ = img[..., 3] > 0
    def ring_(m):
        n = np.zeros_like(m); n[1:, :] |= m[:-1, :]; n[:-1, :] |= m[1:, :]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; return n & ~m
    e1 = ring_(a_); gaps = np.zeros(a_.shape, bool)
    gaps |= tt < 0.06; put(e1 & ~gaps, "INK"); e2 = ring_(a_ | e1) & ~gaps; put(e2, "INK")
    e3 = ring_(a_ | e1 | e2) & (r > RM + 0.1) & (noise(xx * 0.35, yy * 0.35, 14) > 0.45); put(e3, "INK")
    white = np.all(img[..., :3] == AZ["WHITE"], axis=-1) & a_; water = a_ & ~white & ~np.all(img[..., :3] == AZ["INK"], axis=-1)
    seam = water & ((np.roll(white, 1, 0) | np.roll(white, -1, 0) | np.roll(white, 1, 1) | np.roll(white, -1, 1)))      # where foam meets water: a heavy black line between
    put(seam, "INK"); seam2 = water & (np.roll(seam, 1, 0) | np.roll(seam, -1, 0) | np.roll(seam, 1, 1) | np.roll(seam, -1, 1)); put(seam2, "INK")
    out1 = ring_(a_) & ((tt > 0.05) | (tt < -0.5)); put(out1, "INK"); out2 = ring_(a_ | out1) & (tt > 0.08); put(out2, "INK"); out3 = ring_(a_ | out1 | out2) & (noise(xx * 0.25, yy * 0.25, 18) > 0.3) & (tt > 0.2); put(out3, "INK")
    out4 = ring_(a_ | out1 | out2 | out3) & (noise(xx * 0.25, yy * 0.25, 19) > 0.62) & (tt > 0.2); put(out4, "INK")                           # heavy jagged ink round it all, 2-4 px
    return img

def stroke_azure_mosaic(frame=2, kind="cut"):
    """The Azure Dragon's cut, as the client chose it: a crescent of deep blue and cyan cut into a mosaic of tiles by black
    ink and charged zigzag lines, white and sky-blue ribbons in its outer half, cauliflower foam riding its outer edge and
    foam balls flung ahead. Drawn like a brush stroke: a needle at the tail that frays into strands, swelling to its belly;
    bands peel off its outer edge; heavy ink all round. Over the frames it surges (0-2), its head rears into a lip that
    rolls forward and down over the arc (2-3), crashes in a burst of spray (4), tears into pieces flung outward (5) and
    leaves scraps and drops (6). `kind`: "cut", "great" (heavier) or "twin" (slimmer)."""
    xx, yy, r, a, t, on = _polar(); c = (SN - 1) / 2; px = 1 / c
    tt = (a + SPAN / 2) / SPAN
    from waterstyle import INK, BASE, DARK, NAVY, HI, SKYC, WHITE, FOAMSH                 # (the cut's palette, shared by all the water)
    BOLT, BOLTE, SPARK = (255, 255, 255), (159, 240, 255), (255, 247, 160)
    img = np.zeros((SN, SN, 4)); rnd = random.Random(23 + 101 * (frame % 3))
    def put(m, col): img[m, :3] = col; img[m, 3] = 255
    big = {"cut": 1.0, "great": 1.2, "twin": 0.65}[kind]
    RISE, CURL, CRASH = [(0, 0, 0), (0.3, 0, 0), (0.8, 0.2, 0), (1, 0.75, 0), (1, 1, 1), (1, 1, 1), (1, 1, 1)][frame]
    SURGE = [0.0, 0.3, 0.7, 1.0, 1.0, 1.0, 1.0][frame]
    u = np.clip(tt, 0, 1); RM = 0.62; LO = REVEAL[frame][0] if frame < 5 else 0.0
    def thick(uu):                                                                                     # a needle at the tail, swelling to 1.6x at the belly
        uu = np.clip(uu, 0, 1)
        return np.clip((uu - LO) / 0.22, 0, 1) ** 0.8 * 0.2 * big * np.clip(uu / 0.1, 0, 1) ** 0.7 * (0.3 + 0.7 * np.clip(uu / 0.5, 0, 1)) * (1 + 0.6 * np.exp(-((uu - 0.62) / 0.17) ** 2)) * np.clip((1.03 - uu) / 0.07, 0, 1) ** 0.4
    TH = thick(u); mid = RM + 0.015 * np.sin(u * 6); inner = mid - TH * 0.42; outer = mid + TH * 0.58
    g = (r - inner) / np.maximum(outer - inner, 1e-4)
    body = (g >= 0) & (g <= 1) & (tt >= 0) & (tt <= 1.0) & (TH > 0.01)
    LINES = [0.12, 0.3, 0.48, 0.64, 0.8]
    wob = lambda k: 0.012 * np.sin(u * 5 + 1.0) + 0.006 * np.sin(u * 9 + k)                         # the bands flow together, gently
    rib = np.zeros(r.shape, int)
    for k, gl in enumerate(LINES): rib += (g > gl + wob(k))
    n1 = noise(u * 5, rib * 1.7 + 0.5, 4)                                                          # long streaks along each band
    bell = lambda a_, b_: np.sin(np.pi * np.clip((u - a_) / (b_ - a_), 0, 1))
    tp = lambda a_, b_: np.clip((u - a_) / 0.08, 0, 1) * np.clip((b_ - u) / 0.12, 0, 1)                 # a band that starts and ends in a point
    # three clear zones, light outside, mid blue, dark inside, each swelling and pinching along the arc; one light streak
    # crosses into the mid blue; a navy core along the inner edge
    lw = (0.08 + 0.24 * np.clip((u - 0.15) / 0.6, 0, 1) ** 1.2) * tp(0.12, 1.05)                     # light band: a hair at the tail, wide under the crest
    dw = np.interp(u, [0, 0.18, 0.27, 0.42, 0.66, 0.88, 1], [0.05, 0.2, 0.05, 0.24, 0.36, 0.3, 0.2])  # dark band: wide at the top, pinched near 5 o'clock
    xs = np.clip((u - 0.5) / 0.3, 0, 1); xg = 0.86 - 0.42 * xs; xw = 0.07 * np.sin(np.pi * xs) ** 0.7   # a light streak diving across the mid blue
    col = np.where((g < dw * 0.32)[..., None], np.array(NAVY), np.where((g < dw)[..., None], np.array(DARK),
          np.where(((g > 1 - lw) | (np.abs(g - xg) < xw))[..., None], np.array(HI), np.array(BASE))))
    tv = np.clip((u - LO) / 0.2, 0, 1); tines = (u < LO + 0.2) & (np.abs(g - 0.5) < 0.14 * (1 - tv))   # the tail: two strands merging into one point
    keep = body & ~tines
    put(keep, col[keep])
    cb = img[..., :3].astype(int); edge = np.zeros(r.shape, bool)                                      # a thin line where one blue meets another
    for dy_, dx_ in ((1, 0), (0, 1)):
        nb = np.roll(cb, (dy_, dx_), (0, 1)); okn = np.roll(keep, (dy_, dx_), (0, 1))
        edge |= keep & okn & np.any(cb != nb, axis=-1) & (cb.sum(-1) < nb.sum(-1))
    em = edge & (u > LO + 0.12 + 0.06 * noise(g * 3, 1, 91)); img[em, :3] = (img[em, :3] * 0.55 + np.array([4, 30, 90]) * 0.45 * 0.6).astype(int); img[em, 3] = 255
    for k, (u0, u1, g0, g1, wd) in enumerate(((0.3, 0.86, 0.22, 0.36, 1.5), (0.6, 0.72, 0.62, 0.56, -1.0))):
        v = np.clip((u - u0) / (u1 - u0), 0, 1); lr = inner + (g0 + (g1 - g0) * v) * (outer - inner)   # brush strokes: a fat head at the leading end, a point behind
        m = keep & (u > u0) & (u < u1) & (np.abs(r - lr) * c < (wd * np.sin(np.pi * v ** 0.8) ** 0.9 if wd > 0 else -wd * v ** 0.9 * np.clip((1 - v) / 0.08, 0, 1) ** 0.5) + 0.3)
        put(m, INK)
    rp = random.Random(77)                                                                             # sheen: short glints on the pale side, ripple strokes in the mid blue
    # the white, as the client chose it: torn clumps of foam riding the outer edge, a crashing head of foam, foam balls flung ahead;
    # it billows a little from frame to frame (each clump drifts and breathes)
    def clump(cx, cy, rad, seed):
        rr_ = random.Random(seed); m = np.zeros(r.shape, bool)
        for q in range(rr_.randint(5, 8)):
            ox, oy, rq = (rr_.random() - 0.5) * rad * 0.9, (rr_.random() - 0.5) * rad * 0.7, rad * (0.4 + rr_.random() * 0.4)
            d = np.hypot(xx - cx - ox, yy - cy - oy); ang = np.arctan2(yy - cy - oy, xx - cx - ox)
            sc = rr_.randint(6, 9); ph = rr_.uniform(0, 6); spk = (1 - np.abs(np.sin(ang * (sc + 3) / 2 + ph))) ** 6 * (np.sin(ang * 2.3 + ph * 2) > -0.2)
            m |= d < rq * (0.82 + 0.18 * np.abs(np.sin(ang * sc / 2 + q)) ** 0.35 + 0.5 * spk)          # (the cut's foam: notched, points thrown out)
        return m
    foam = np.zeros(r.shape, bool)
    for j, uu in enumerate((0.36, 0.47, 0.57, 0.66, 0.75, 0.83)):
        if uu < LO + 0.03: continue
        thk = 0.3 * min(1, uu / 0.75) ** 0.85 * c; ang_ = math.radians(-SPAN / 2 + uu * SPAN); ro = (RM + 0.04 + 0.3 * min(1, uu / 0.75) ** 0.85 * 0.5) * c
        dr = 1.2 * math.sin(frame * 1.3 + j * 2.1); dt = math.radians(1.2 * frame * (0.5 + j / 6))      # (drifting forward and bobbing)
        cx, cy = c + math.cos(ang_ + dt) * (ro + dr), c - math.sin(ang_ + dt) * (ro + dr)
        foam |= clump(cx, cy, thk * (0.32 + 0.16 * j / 5) * (1 + 0.08 * math.sin(frame * 1.7 + j)), 500 + j * 7 + 31 * (frame % 3))
    th_head = 0.3 * c
    for q in range(0, 7, 3):
        v = q / 6; ang_ = math.radians(-SPAN / 2 + (0.9 + 0.09 * math.sin(v * 2.6)) * SPAN + 1.0 * frame * v); ro = (RM + 0.17 - 0.2 * v) * c + 0.8 * math.sin(frame * 1.5 + q)
        foam |= clump(c + math.cos(ang_) * ro, c - math.sin(ang_) * ro, th_head * (0.5 - 0.2 * v) * (1 + 0.07 * math.sin(frame * 2.1 + q)), 900 + q + 17 * (frame % 3))
    if frame < 2: foam &= tt <= REVEAL[frame][1] + 0.08
    shade = foam & (np.hypot(xx - c, yy - c) < (RM + 0.05) * c)
    put(foam, WHITE)
    holes = foam & (noise(xx * 0.25, yy * 0.25, 2 + frame) > 0.78) & ~np.roll(~foam, 2, 0) & ~np.roll(~foam, -2, 0) & ~np.roll(~foam, 2, 1) & ~np.roll(~foam, -2, 1)
    put(holes, BASE)                                                                                   # (royal-blue holes, as the cut's foam)
    for q in range(5):
        a0 = math.radians(SPAN / 2 - 8 + q * 7); d0 = (RM + 0.2 + 0.05 * q) * c + frame * 6 + q * 4; sz = 3 + (q * 5) % 6
        cx, cy = c + math.cos(a0) * d0 + frame * 3, c - math.sin(a0) * d0
        if 0 < cx < SN and 0 < cy < SN and 2 <= frame <= 4: put(clump(cx, cy, sz, 1200 + q + frame), WHITE)
    def bolt(pts_):
        for (x0, y0), (x1, y1) in zip(pts_, pts_[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2 + 1)
            for k in range(n + 1):
                x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n; put((np.abs(xx - x) <= 1.9) & (np.abs(yy - y) <= 1.9), INK)
            for k in range(n + 1):
                x, y = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                put((np.abs(xx - x) <= 1.2) & (np.abs(yy - y) <= 1.2), BOLTE); put((np.abs(xx - x) <= 0.6) & (np.abs(yy - y) <= 0.6), BOLT)
    def along(gpos, ua, ub, seed):
        rr_ = random.Random(seed); out = []; uu = ua
        while uu < ub:
            thk = float(thick(uu)); inn = RM + 0.015 * math.sin(uu * 6) - thk * 0.42; rad_ = (inn + gpos * thk) * c + (rr_.random() - 0.5) * thk * c * 0.18
            ang_ = math.radians(-SPAN / 2 + uu * SPAN); out.append((c + math.cos(ang_) * rad_, c - math.sin(ang_) * rad_)); uu += 0.03 + rr_.random() * 0.025
        return out
    if False:                                                                                          # (the lightning comes from the storm overlay in game, so the water stays clean)
        bolt(along(0.42, 0.34, min(0.86, REVEAL[frame][1]), 70 + frame)); bolt(along(0.62, 0.46, min(0.92, REVEAL[frame][1]), 90 + frame))
    a_ = img[..., 3] > 0
    def ring_(m):
        n = np.zeros_like(m); n[1:, :] |= m[:-1, :]; n[:-1, :] |= m[1:, :]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; return n & ~m
    if frame <= 4:                                                                                     # heavy continuous ink: 2 px all round, 3 px on the outer belly
        e1 = ring_(a_) & ~((r < RM) & (np.abs(tt - 0.36) < 0.015)); put(e1, INK); e2 = ring_(a_ | e1) & ((tt > 0.08) | (tt < -0.3)) & ((r > RM) | (tt > 0.45)); put(e2, INK)
        e2b = ring_(a_ | e1 | e2) & (r < RM) & (tt > 0.72) & (tt < 0.97); put(e2b, INK)
        e3 = ring_(a_ | e1 | e2) & (r > RM) & (tt > 0.38) & (tt < 0.88); put(e3, INK)
        nearfoam = np.all(img[..., :3] == np.array(WHITE), axis=-1) | np.all(img[..., :3] == np.array(FOAMSH), axis=-1)       # (the foam keeps its black)
        for _ in range(3): nearfoam |= ring_(nearfoam)
        cont = (e1 | e2 | e3) & ~nearfoam; put(cont, (11, 42, 85)); inn_ = (e2 | e3) & ~nearfoam & (r < RM); img[inn_, 3] = 0
    if frame == 5:                                                                                     # it tears: pieces cut along the curve, each flung outward and tilted
        e1 = ring_(a_); put(e1, INK); e2 = ring_(a_ | e1) & (r > RM) & (tt > 0.08); put(e2, INK)
        src = img.copy(); img[:] = 0
        pinch = np.minimum(np.clip(np.abs(tt - 0.52) / 0.12, 0, 1), np.clip(np.abs(tt - 0.8) / 0.1, 0, 1)) ** 0.9   # it thins to points where it tears
        torn = (np.abs(tt - 0.52) < 0.012) | (np.abs(tt - 0.8) < 0.012)
        thin = (np.abs(g - 0.5) < 0.5 * pinch) | ((g > 1) & (pinch > 0.7)); thin &= ~torn & (pinch > 0.1)
        S_ = 1.05; sx = np.clip(np.round(c + (xx - c) / S_).astype(int), 0, SN - 1); sy = np.clip(np.round(c + (yy - c) / S_).astype(int), 0, SN - 1)   # flung a little outward
        hit = thin[sy, sx] & (src[sy, sx, 3] > 0); img[hit] = src[sy[hit], sx[hit]]
        a2 = img[..., 3] > 0; br5 = random.Random(55)
        for tk in (0.52, 0.8):                                                                        # drops pulling away from each tear, along the flow
            for q in range(3):
                uu = tk + (q - 1) * 0.02; ang_ = math.radians(-SPAN / 2 + uu * SPAN); rr = (RM + 0.04) * c * S_ + 5 + 4 * q
                bx, by = c + math.cos(ang_) * rr, c - math.sin(ang_) * rr; sz = (3 - 0.7 * q) * big
                fx, fy = -math.sin(ang_ + 0.4), -math.cos(ang_ + 0.4); al = (xx - bx) * fx + (yy - by) * fy; pe = -(xx - bx) * fy + (yy - by) * fx
                dr = (np.hypot(al, pe) < sz) | ((al < 0) & (al > -sz * 3.5) & (np.abs(pe) < sz * (1 + al / (sz * 3.5))))
                put(dr & ~a2, (BASE, HI)[q % 2])
        a2 = img[..., 3] > 0
        put(ring_(a2), INK)
    if frame == 6:                                                                                     # scraps of foam and tile and drops, about a third of it, flung wide
        src = img.copy(); img[:] = 0
        br_ = random.Random(606)
        for q in range(9):                                                                            # blobs and streaks keeping the arc's flow, flung outward
            uu = (0.42, 0.72, 0.95)[q % 3] - 0.045 * (q // 3) + br_.uniform(-0.01, 0.01); ang_ = math.radians(-SPAN / 2 + uu * SPAN); rr = (RM + 0.1 + 0.08 * br_.random()) * c + 12
            bx, by = c + math.cos(ang_) * rr, c - math.sin(ang_) * rr; sz = (5.5 - 1.6 * (q // 3)) * big * (0.6 + 0.5 * uu)
            fx, fy = -math.sin(ang_), -math.cos(ang_); al = (xx - bx) * fx + (yy - by) * fy; pe = -(xx - bx) * fy + (yy - by) * fx
            put((np.hypot(al, pe) < sz) | ((al < 0) & (al > -sz * 5) & (np.abs(pe) < sz * (1 + al / (sz * 5)))), (HI, BASE)[(q // 3) % 2])
        mist = np.zeros(r.shape, bool)
        for q in range(5):                                                                             # mist puffs, big and pale, no ink
            uu = 0.45 + 0.12 * q; ang_ = math.radians(-SPAN / 2 + uu * SPAN); rr = (RM + 0.05) * c
            m = clump(c + math.cos(ang_) * rr, c - math.sin(ang_) * rr, 9 * big, 800 + q); mist |= m & (noise(xx * 0.2, yy * 0.2, 90 + q) > 0.35)
        for q, (ua, ub, ro, w0) in enumerate(((0.35, 0.62, 0.1, 4.6), (0.58, 0.86, 0.14, 5.4), (0.82, 1.02, 0.18, 4.0))):   # long wisps carrying on the arc
            v = np.clip((tt - ua) / (ub - ua), 0, 1); rr = (RM + ro) * c + 6 * v; d_ = np.hypot(xx - c, yy - c) - rr
            w_ = w0 * big * np.sin(np.pi * v) ** 0.8; m = (tt > ua) & (tt < ub) & (np.abs(d_) < w_)
            m &= (noise(tt * 26, q, 120 + q) > 0.38 + 0.25 * (1 - v)); put(m, BASE); put(m & (d_ < -w_ * 0.2), DARK); put(m & (d_ > w_ * 0.55), NAVY)
            put(m & (np.abs(d_) < 0.8) & (np.abs(v - 0.55) < 0.12), INK)
        a2 = img[..., 3] > 0; put(ring_(a2), INK)
    return img

def stroke_azure_streak(frame=2, kind="cut"):
    """Another Azure Dragon cut: a long crescent (150 degrees) made of a dozen brushed strands with clear gaps between them -
    deep blue on the inside, a white core, cyan and sky on the outside, a bright white ridge along the cutting edge - long
    fine black lines running between the strands, a cyan bloom and a smear dragged behind. Thickest a third of the way
    from its head, tapering to needles at both ends; the strands end at staggered points so both ends feather. A swell
    rolls along it. Over the frames the head sweeps on while the tail thins and peels away (0-4), then the strands shorten
    and thin to nothing (5-6). Drawn at twice the size and averaged down, so its curves are smooth."""
    ss = 2; N_ = SN * ss; c = (SN - 1) / 2
    yy, xx = (np.mgrid[0:N_, 0:N_].astype(float) + 0.5) / ss - 0.5
    R_ = np.hypot(xx - c, yy - c) / c; ang = np.degrees(np.arctan2(-(yy - c), xx - c))
    A0, A1 = -55.0, 105.0; w_ = (ang - A0) / (A1 - A0)                                                 # 0 at the tail, 1 at the head
    img = np.zeros((N_, N_, 4)); big = {"cut": 1.0, "great": 1.25, "twin": 0.7}[kind]
    INK = (10, 14, 34); NAVY = (20, 44, 120); DEEP = (26, 70, 210); BLUE = (30, 110, 255); CYAN = (64, 224, 255); SKY = (170, 238, 255); WHITE = (255, 255, 255)
    def puta(m, col, al=255):
        img[m, :3] = col; img[m, 3] = np.maximum(img[m, 3], al)
    HEAD = [0.3, 0.5, 0.72, 0.9, 1.0, 1.0, 1.0][frame]; TAIL = [0.0, 0.0, 0.04, 0.16, 0.32, 0.55, 0.75][frame]
    FADE = [1, 1, 1, 1, 1, 0.7, 0.4][frame]
    RC = 0.7; ph = frame * 1.6
    def TH(ww):
        ww = np.clip(ww, 0, 1)
        return 0.18 * big * np.sin(np.pi * ww) ** 0.6 * (1 + 0.55 * np.exp(-((ww - 0.68) / 0.16) ** 2)) * (1 + 0.1 * np.sin(ww * 14 - ph)) + 0.002
    def ctr(ww, k=0): return RC + 0.02 * big * np.sin(ww * 9 - ph - 0.22 * k) * np.sin(np.pi * np.clip(ww, 0, 1)) ** 0.5                                       # the swell rolling along
    rnd = random.Random(616 + (5 if kind == "great" else 0))
    NS = 20
    pal = lambda g: (WHITE,) if g < 0.46 else (WHITE, SKY) if g < 0.6 else (SKY, CYAN) if g < 0.76 else (CYAN, BLUE) if g < 0.88 else (DEEP, BLUE)   # white core on the inside, deep blue only at the outer rim
    body = np.zeros(xx.shape, bool)
    for k in range(NS):
        g0 = (k + 0.5) / NS + rnd.uniform(-0.015, 0.015); col = rnd.choice(pal(g0))
        hd = HEAD + 0.05 * (g0 - 0.5) + rnd.uniform(-0.05, 0.02) - (rnd.uniform(0, 0.15) if g0 > 0.8 else 0); tl = TAIL + rnd.uniform(0.0, 0.3) * (0.4 + abs(g0 - 0.5))   # comb-toothed ends
        if hd <= tl + 0.04: continue
        v = np.clip((w_ - tl) / (hd - tl), 0, 1)
        fan = (g0 - 0.5) * 0.08 * np.clip((tl + 0.25 - w_) / 0.25, 0, 1)                                # fanning apart toward the tail
        rr = ctr(w_, k) + (g0 - 0.5) * TH(w_) + 0.004 * np.sin(w_ * rnd.uniform(8, 14) + k) + fan
        thick = TH(w_) * c / NS * rnd.uniform(0.45, 0.85) * FADE * np.clip(v / 0.3, 0.08, 1) ** 0.8 * np.clip((1 - v) / 0.1, 0.15, 1) ** 0.7 + 0.25
        m = (w_ > tl) & (w_ < hd) & (np.abs(R_ - rr) * c < thick)
        al_ = 255 * np.clip(v / 0.2, 0.0, 1) ** 0.7; puta(m, col, al_ if False else 255); img[m & (v < 0.2), 3] = al_[m & (v < 0.2)]; body |= m
        if rnd.random() < 0.3:                                                                        # a hair alongside, for the brushed look
            g1 = g0 + rnd.choice((-1, 1)) * 0.5 / NS; rr1 = ctr(w_, k) + (g1 - 0.5) * TH(w_)
            h1 = min(hd, tl + (hd - tl) * rnd.uniform(0.5, 1.0)); v1 = np.clip((w_ - tl) / max(h1 - tl, 1e-3), 0, 1)
            puta((w_ > tl) & (w_ < h1) & (np.abs(R_ - rr1) * c < 0.45 * np.sin(np.pi * v1) ** 0.5 * FADE + 0.1), col if col != WHITE else SKY)
    # a bright white ridge along the cutting edge
    if frame <= 5:
        l0 = max(TAIL + 0.1, 0.25); v = np.clip((w_ - l0) / max(HEAD - l0, 1e-3), 0, 1); rr = ctr(w_, 0) - 0.47 * TH(w_)      # (the crisp white edge on the inside, the leading side)
        puta((w_ > l0) & (w_ < HEAD) & (np.abs(R_ - rr) * c < 1.5 * np.sin(np.pi * v ** 1.4) ** 0.6 * FADE + 0.2), WHITE)
    # long fine black lines between the strands, toward the inside
    for k, (gc, l0, l1) in enumerate(((2 / NS, 0.08, 0.95), (4 / NS, 0.15, 0.98), (6 / NS, 0.1, 0.9), (8 / NS, 0.25, 0.97))):
        if frame >= 6: break
        l0 = max(l0, TAIL + 0.04); l1 = min(l1, HEAD - 0.03)
        if l1 <= l0 + 0.05: continue
        v = np.clip((w_ - l0) / (l1 - l0), 0, 1); rr = ctr(w_, gc * NS) + (gc - 0.5) * TH(w_)
        puta((w_ > l0) & (w_ < l1) & (np.abs(R_ - rr) * c < 0.75 * np.sin(np.pi * v) ** 0.5 + 0.1), INK if k % 2 == 0 else NAVY)
    # a smear dragged back along the curve, tinted blue
    src = img.copy()
    for d_, k_al in ((0.025, 0.55), (0.055, 0.33), (0.09, 0.16)):
        ra = np.radians(ang + d_ * (A1 - A0)); sx = np.clip(np.round((c + np.cos(ra) * R_ * c + 0.5) * ss - 0.5).astype(int), 0, N_ - 1); sy = np.clip(np.round((c - np.sin(ra) * R_ * c + 0.5) * ss - 0.5).astype(int), 0, N_ - 1)
        sm = (src[sy, sx, 3] > 0) & (img[..., 3] < 30); img[sm, :3] = (src[sy[sm], sx[sm], :3] * 0.5 + np.array(BLUE) * 0.5).astype(int); img[sm, 3] = (src[sy[sm], sx[sm], 3] * k_al).astype(int)
    # spray: a few drops off the cutting edge and the head
    sp = random.Random(77 + frame)
    for q in range(int(14 * big) if 1 <= frame <= 5 else 0):
        ww = HEAD - 0.35 * sp.random()
        if ww < TAIL: continue
        a_r = math.radians(A0 + ww * (A1 - A0)); rr = (ctr(ww) + float(TH(ww)) * 0.5) * c + 3 + sp.random() * (4 + 2 * frame)
        x, y = c + math.cos(a_r) * rr, c - math.sin(a_r) * rr; L = 1.5 + sp.random() * 3; fx, fy = -math.sin(a_r), -math.cos(a_r)
        al = (xx - x) * fx + (yy - y) * fy; pe = -(xx - x) * fy + (yy - y) * fx
        puta((np.abs(al) < L) & (np.abs(pe) < 0.6 * (1 - np.abs(al) / L) + 0.2), (WHITE, SKY, CYAN)[q % 3])
    # down to size: average each 2x2 block (alpha-weighted colour)
    blk = img.reshape(SN, ss, SN, ss, 4); A = blk[..., 3]; As = A.sum(axis=(1, 3))
    out = np.zeros((SN, SN, 4)); out[..., 3] = As / (ss * ss)
    for ch in range(3): out[..., ch] = (blk[..., ch] * A).sum(axis=(1, 3)) / np.maximum(As, 1e-6)
    # a cyan bloom round it all
    a_ = out[..., 3] > 40
    def ring_(m):
        n = np.zeros_like(m); n[1:, :] |= m[:-1, :]; n[:-1, :] |= m[1:, :]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; return n & ~m
    cur = a_
    for al in (45, 30, 16):
        nx = ring_(cur) & (out[..., 3] < al); out[nx, :3] = CYAN; out[nx, 3] = al * (0.8 if frame >= 5 else 1); cur = cur | ring_(cur)
    out[:4, :, 3] = 0; out[-4:, :, 3] = 0; out[:, :4, 3] = 0; out[:, -4:, 3] = 0
    return out

def stroke_azure_surf(frame=2, kind="cut"):
    """The Azure Dragon's cut in its final form: the brushed-strand sweep (stroke_azure_streak) with foam bursting at
    its head as the water strikes - blocky cauliflower clumps of white foam with crack lines and a heavy ink outline
    (the mosaic cut's foam) held on the blade's point, a fan of spray streaks and drops popping off it, and the last
    stretch of the core flashing white. Over the frames the foam gathers on the point (0-2), bursts with spray (3-4),
    and the clump shrinks and scatters where it is while flecks fly on (5-6)."""
    import waterstyle
    from waterstyle import INK, WHITE, FOAMSH
    img = stroke_azure_streak(frame, kind); c = (SN - 1) / 2
    A0, A1, RC = -55.0, 105.0, 0.7
    HEAD = [0.3, 0.5, 0.72, 0.9, 1.0, 1.0, 1.0][frame]
    big = {"cut": 1.0, "great": 1.25, "twin": 0.7}[kind]
    a_ = math.radians(A0 + HEAD * (A1 - A0)); hx, hy = c + math.cos(a_) * RC * c, c - math.sin(a_) * RC * c
    fx, fy = -math.sin(a_), -math.cos(a_)                                                    # (the way the head is travelling, on the picture)
    ox, oy = math.cos(a_), -math.sin(a_)                                                     # (outward, away from the centre)
    cv = waterstyle.Canvas(SN, SN); xx, yy = cv.xx, cv.yy; rnd = random.Random(70 + frame)
    # the point flashes: the last stretch of the core drawn bright white with a thin cyan halo
    CRACK = (14, 40, 96)
    def clump(x, y, rad, seed, lobes=None):                                                  # cauliflower: overlapping round lobes of different sizes, a crack line where each meets the
        r_ = random.Random(seed); m = np.zeros(xx.shape, bool)                                #   ones behind it, a crack or two inside, pale cyan on the side toward the stroke
        n = lobes or r_.randint(3, 5)
        for q in range(n):
            ang0 = q / n * math.tau + r_.uniform(-0.4, 0.4); off = rad * (0.15 + 0.3 * r_.random()) * (q > 0)
            lx, ly = x + math.cos(ang0) * off, y + math.sin(ang0) * off; lr = rad * (0.62 if q == 0 else r_.uniform(0.38, 0.55))
            ang = np.arctan2(yy - ly, xx - lx); d = np.hypot(xx - lx, yy - ly)
            lobe = d < lr * (1 + 0.09 * np.sign(np.sin(ang * r_.randint(5, 7) + q)))
            if q > 0: cv.put(lobe & m & (np.abs(d - lr) < 0.9), CRACK)                       # (the line where this lobe lies over the ones behind it)
            body = lobe & ~(m & (np.abs(d - lr) < 0.9))
            cv.put(lobe & ~m, WHITE); cv.put(lobe & m & (d < lr - 0.9), WHITE); m |= lobe
            cv.put(lobe & (((xx - lx) * -fx + (yy - ly) * -fy) > lr * 0.35) & (d < lr - 0.9), FOAMSH)   # (pale on the side toward the stroke)
        cv.level[m] = 9
        for q in range(r_.randint(1, 2) if rad > 5 else 0):                                  # a crack or two inside
            ca = r_.uniform(0, math.tau); cx0, cy0 = x + math.cos(ca) * rad * 0.15, y + math.sin(ca) * rad * 0.15; L = r_.uniform(0.3, 0.5) * rad
            al = (xx - cx0) * math.cos(ca + 0.8) + (yy - cy0) * math.sin(ca + 0.8); pe = -(xx - cx0) * math.sin(ca + 0.8) + (yy - cy0) * math.cos(ca + 0.8)
            cv.put(m & (al > 0) & (al < L) & (np.abs(pe - 0.18 * al * al / max(L, 1)) < 0.6), CRACK)
        return m
    core = [0.75, 0.9, 1.1, 1.35, 1.3, 0.85, 0.5][frame] * big
    def scallop(x, y, rad, seed, n):                                                         # a clump whose edge is a chain of round lobes of mixed sizes (the mosaic's cauliflower)
        r_ = random.Random(seed); m = np.zeros(xx.shape, bool)
        for q in range(n):
            a0 = q / n * math.tau + r_.uniform(-0.3, 0.3); rr = rad * r_.uniform(0.32, 0.62); off = rad * 0.72 - rr * 0.35
            lx, ly = x + math.cos(a0) * off, y + math.sin(a0) * off; d = np.hypot(xx - lx, yy - ly)
            if q > 0: cv.put((d < rr) & m & (np.abs(d - rr) < 0.9), CRACK)
            cv.put((d < rr - 0.9) | ((d < rr) & ~m), WHITE); m |= d < rr
        d = np.hypot(xx - x, yy - y); fill = d < rad * 0.5; cv.put(fill & ~(np.abs(d - rad * 0.62) < 0.9), WHITE); m |= fill
        cv.put(m & (((xx - x) * -fx + (yy - y) * -fy) > rad * 0.62) & (np.hypot(xx - x, yy - y) > rad * 0.8), (196, 236, 255))   # (a little pale shade at its back, toward the strands)
        for q in range(2 if rad > 6 else 1):                                                 # a crack or two inside
            ca = r_.uniform(0, math.tau); L = rad * 0.45; cx0, cy0 = x + math.cos(ca) * rad * 0.1, y + math.sin(ca) * rad * 0.1
            al = (xx - cx0) * math.cos(ca + 0.9) + (yy - cy0) * math.sin(ca + 0.9); pe = -(xx - cx0) * math.sin(ca + 0.9) + (yy - cy0) * math.cos(ca + 0.9)
            cv.put(m & (al > 0) & (al < L) & (np.abs(pe - 0.2 * al * al / L) < 0.6), CRACK)
        cv.level[m] = 9; return m
    if frame == 0:                                                                           # first no foam at all
        pass
    elif frame == 1:                                                                         # then a small clump of a few lobes
        scallop(hx + fx * 2, hy + fy * 2, 7 * big, 3050, 4)
    elif frame <= 5:
        scallop(hx + fx * 6 * core, hy + fy * 6 * core, 13 * core, 3000 + frame, 7)            # the core clump, its back overlapping the strands' head, its edge all round lobes
        for q in range(2):                                                                   # two lesser clumps beside it
            spread = (q * 2 - 1) * 9 * core; d_ = 12 * core
            scallop(hx + fx * d_ + ox * spread, hy + fy * d_ + oy * spread, 6.5 * core, 3010 + q + 7 * frame, 6)
    else:                                                                                    # at the end it breaks into a few small lobes, fading out with the drops
        for q in range(3): scallop(hx + fx * (4 + 7 * q) + ox * (q - 1) * 7, hy + fy * (4 + 7 * q) + oy * (q - 1) * 7, 3.5 * big, 3070 + q, 4)
    if frame >= 2:                                                                           # spray: separate drops and dots flying off the foam, further each frame
        gap = [0, 0, 3, 6, 10, 15, 21][frame]; sr = random.Random(91)
        for q in range(9):
            cone = 35 if q < 7 else 80                                                        # (most thrown forward, the way the blade travels)
            ang = math.atan2(fy, fx) + math.radians(sr.uniform(-cone, cone)); d_ = 19 * core + 3 + gap * sr.uniform(0.7, 1.5) + 5 * (q % 3)
            x, y = hx + math.cos(ang) * d_, hy + math.sin(ang) * d_
            if not (6 < x < SN - 6 and 6 < y < SN - 6): continue
            if q % 4 == 3:                                                                   # (a few short streaks)
                L = 7 * big; al = (xx - x) * math.cos(ang) + (yy - y) * math.sin(ang); pe = -(xx - x) * math.sin(ang) + (yy - y) * math.cos(ang)
                mm = (al > -L) & (al < 0) & (np.abs(pe) < 1.3 * (1 + al / L) + 0.3); cv.put(mm, WHITE); cv.level[mm] = 9
            else: cv.ball(x, y, max(0.9, (4.2 - 0.07 * (d_ - 19 * core)) * sr.uniform(0.7, 1.0) * big * (1 - 0.12 * max(0, frame - 3))), tail=(math.cos(ang), math.sin(ang)))   # (smaller the further they fly)
    foam = cv.finish(); a2 = foam[..., 3] > 0; ring = np.zeros(a2.shape, bool)
    for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)): ring |= np.roll(a2, (dy, dx), (0, 1))
    ring &= ~a2; foam[ring, :3] = INK; foam[ring, 3] = 255                                   # (a second ring: a heavy ink outline)
    m = foam[..., 3] > 0; img[m] = foam[m]
    img[:4, :, 3] = 0; img[-4:, :, 3] = 0; img[:, :4, 3] = 0; img[:, -4:, 3] = 0
    return img

def stroke_azure_tide(frame=0, kind="cut", seed=0, grow=False):
    """The Azure Dragon's cut as the anime draws water breathing (matched to the owner's video). A bright blade line
    (0-1, short then full); foam bursts at its point (1-2); then a crescent of water pours out of it, built of long
    tapering strands - navy nearest the blade, royal blue, a cyan line along each strand, thin white speed lines -
    swelling to its widest at mid-arc and tapering to points at both ends, its tail splitting into fingers (3-5); flat
    white foam with ink outlines, sharp scalloped edges and blue holes breaking on its outer crest and at its tail;
    teardrop drops flung the way it moves; at the end it tears apart (6). The blade line stays bright through it."""
    import waterstyle
    from waterstyle import WHITE
    c = (SN - 1) / 2; cv = waterstyle.Canvas(SN, SN); xx, yy = cv.xx, cv.yy; img = cv.img
    big = {"cut": 1.0, "great": 1.2, "twin": 0.7}[kind]
    R_ = np.hypot(xx - c, yy - c) / c; ang = np.degrees(np.arctan2(-(yy - c), xx - c))
    A0, A1, RC = -50.0, 100.0, 0.5
    if grow: RC = [0.45, 0.46, 0.47, 0.5, 0.53, 0.55, 0.56][frame]                  # (the wave front pushing outward as it goes)
    if grow:                       # drawn as animation: the water is laid down afresh over just the part of the arc it has reached,
        lo_, hi_ = AZ_GROW[frame]; A0, A1 = A0 + lo_ * 150.0, A0 + hi_ * 150.0      # its ends re-tapered each frame (never a cut edge), the tip's foam riding the head
    u = (ang - A0) / (A1 - A0); span = (u >= 0) & (u <= 1.0)
    ph_ = 0.9 * frame if grow else 0.0                                                     # (and its strands writhing from frame to frame)
    NAVY_, ROYAL, CYAN_, PALE = waterstyle.NAVY, waterstyle.BASE, waterstyle.HI, waterstyle.SKYC
    def put(m, col): img[m, :3] = col; img[m, 3] = 255
    LINE = [0.6, 1.0, 1.0, 1.0, 0.9, 0.75, 0.4][frame]
    U0 = 0.0 if grow else [0.5, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0][frame]                                         # (the first frame: a short line, at the point)
    WAVE = ([0.0, 0.07, 0.17, 0.29, 0.23, 0.25, 0.22] if grow else [0.0, 0.0, 0.05, 0.17, 0.25, 0.3, 0.28])[frame] * big                             # the crescent's width at mid-arc
    uc = np.clip(u, 0, 1); w = WAVE * np.sin(np.pi * uc) ** 0.9                              # (a lens: widest at mid-arc, to points at both ends)
    g = (R_ - RC) / np.maximum(w, 1e-4)
    body = np.zeros(xx.shape, bool)
    if WAVE > 0:
        rnd = random.Random(410 + frame + 97 * seed)
        env = span & (g >= 0.02) & (g <= 0.62) & (w > 0.006); put(env, NAVY_); cv.level[env] = 0; body |= env      # (navy depth, the inner part)
        STR = ((0.17, 0.17, 0.0, 1.0, 0.0, NAVY_), (0.4, 0.12, 0.05, 0.93, 0.25, NAVY_), (0.6, 0.08, 0.14, 0.56, -0.3, ROYAL), (0.76, 0.13, 0.1, 0.98, 0.15, ROYAL), (0.95, 0.06, 0.3, 0.8, -0.2, ROYAL))   # (g, half-width, start, end, slope: uneven, some crossing)
        for k, (g0, hw, ua, ub_, sl, col) in enumerate(STR):                                          # long strands along the arc, each tapering to a point
            ua = ua + rnd.uniform(0, 0.04); ub = ub_; v = np.clip((uc - ua) / (ub - ua), 0, 1)
            spread = (0.35 + 0.3 * k) * (1 - v) ** 3          # (only the strands reaching the tail fan out there)                                         # (the tail splitting into fingers)
            gc = g0 + spread + sl * (v - 0.5) + 0.05 * np.sin(uc * 9 + k * 1.7 + ph_)
            if grow and k >= 5 - [0, 0, 1, 3, 4, 5, 5][frame]:                                         # (strands peeling off one after another, outermost first, tips curling further each frame)
                gc = gc + (0.25 + 0.2 * (frame - 2) + 0.1 * (4 - k)) * np.clip((v - 0.45) / 0.55, 0, 1) ** 2
            hk = hw * np.sin(np.pi * v) ** 0.6 * (1 + 0.6 * (1 - v) ** 2)
            dk = g - gc; m = span & (uc > ua) & (uc < ub) & (np.abs(dk) < hk) & (w > 0.004)
            put(m, col); cv.level[m] = 0 if col == NAVY_ else 2; body |= m
            if col == ROYAL: seam = m & (dk < -hk + 2.0 / np.maximum(w * c, 1e-3)); put(seam, NAVY_)          # (a 2px navy seam under each)
            line = m & (dk > hk - 0.9 / np.maximum(w * c, 1e-3)) & (v > 0.15)                # (a 1px cyan line along each strand's outer edge)
            put(line, CYAN_)
        for (g0, sl, ua, ub, px) in ((0.12, 0.35, 0.18, 0.62, 3.0), (0.5, -0.45, 0.3, 0.88, 2.0), (0.3, 0.1, 0.55, 0.95, 1.2)):   # (three highlight ribbons, crossing, pinching)
            v = np.clip((uc - ua) / (ub - ua), 0, 1); ww = (px * np.sin(np.pi * v) ** 0.8 + 0.3) / np.maximum(w * c, 1e-3)
            m = body & (uc > ua) & (uc < ub) & (np.abs(g - g0 - sl * v - 0.04 * np.sin(uc * 8)) < ww / 2); put(m, ROYAL); put(m & (np.abs(g - g0 - sl * v - 0.04 * np.sin(uc * 8)) < ww / 5), CYAN_)
        g0_, sl_, ub_ = STR[-1][0], STR[-1][4], STR[-1][3]                                 # (the outermost strand, curling over at its end, back toward the blade)
        ae = math.radians(A0 + ub_ * (A1 - A0)); we = WAVE * math.sin(math.pi * ub_) ** 0.9
        re_ = (RC + we * (g0_ + sl_ * 0.5 + 0.05 * math.sin(ub_ * 9 + 4 * 1.7 + ph_))) * c; rh = max(5.0, 6.0 * big * WAVE / 0.3)
        px_, py_ = c + math.cos(ae) * re_, c - math.sin(ae) * re_; hx, hy = px_ - math.cos(ae) * rh, py_ + math.sin(ae) * rh
        th = np.mod(np.arctan2(-(yy - hy), xx - hx) - ae, math.tau); prog = th / math.radians(220)
        dh = np.hypot(xx - hx, yy - hy); half = (STR[-1][1] * we * c * 0.6) * (1 - prog) + 0.6
        hook = (prog <= 1) & (np.abs(dh - rh * (1 - 0.25 * prog)) < half)
        put(hook, ROYAL); put(hook & (dh > rh * (1 - 0.25 * prog) + half - 1.0), CYAN_); cv.level[hook] = 2; body |= hook
        CURL = (hx + math.cos(ae + math.radians(220)) * rh * 0.75, hy - math.sin(ae + math.radians(220)) * rh * 0.75)
        for k in range(3 if frame < 6 else 1):                                               # thin white speed lines
            g0 = rnd.uniform(0.45, 0.85); ua = rnd.uniform(0.15, 0.35); ub = ua + rnd.uniform(0.4, 0.6); v = np.clip((uc - ua) / (ub - ua), 0, 1)
            m = body & (uc > ua) & (uc < ub) & (np.abs(g - g0 - 0.04 * np.sin(uc * 7 + k)) < 0.7 / np.maximum(w * c, 1e-3) * np.sin(np.pi * v) ** 0.5 + 0.004)
            put(m, WHITE)
        if frame == 6:
            tear = body & (np.abs(np.sin(uc * 4 * math.pi + 0.6 * np.sin(g * 3))) < 0.28) & (g > 0.1); img[tear, 3] = 0; body &= ~tear; cv.level[tear] = -1
        cv.body = body
    if LINE > 0:                                                                            # the blade line, drawn over the water: white core, cyan rim
        d = np.abs(R_ - RC) * c; hl = span & (u >= U0) & (u < 1.0)
        tp = 0.45 + 0.75 * np.sin(np.pi * uc) ** 0.7
        put(hl & (d < 2.6 * LINE * big * tp), CYAN_); put(hl & (d < 1.7 * LINE * big * tp), PALE); put(hl & (d < 1.0 * LINE * big * tp + 0.2), WHITE)
        cv.level[hl & (d < 2.6 * LINE * big * tp)] = 9
    def foam(x, y, rad, seed, mv, long_=1.0, trail=False):
        """Flat white foam: an elongated mass of sharp-tipped scallops, a few hooks thrown off it, blue holes in it."""
        r_ = random.Random(seed); m = np.zeros(xx.shape, bool); ea = math.atan2(mv[1], mv[0])
        ca, sa = math.cos(ea), math.sin(ea)
        for q in range(r_.randint(6, 9)):
            px_, py_ = r_.uniform(-1, 1) * rad * 0.9 * long_, r_.uniform(-0.45, 0.45) * rad / long_
            lx, ly = x + px_ * ca - py_ * sa, y + px_ * sa + py_ * ca; rr = rad * r_.uniform(0.25, 0.45)
            th = np.arctan2(yy - ly, xx - lx); sc = r_.randint(5, 8)
            m |= np.hypot(xx - lx, yy - ly) < rr * (1 + 0.32 * (np.abs(np.sin(th * sc / 2 + q)) ** 0.25 - 0.7))   # (scallops ending in points)
        for q in range(r_.randint(3, 4) if rad > 9 else 0):                                  # spray tongues shot along the motion
            a = ea + r_.uniform(-0.35, 0.35); L = r_.uniform(6, 10) * max(1, rad / 12); bx_, by_ = x + math.cos(a) * rad * 0.7, y + math.sin(a) * rad * 0.7
            al = (xx - bx_) * math.cos(a) + (yy - by_) * math.sin(a); pe = -(xx - bx_) * math.sin(a) + (yy - by_) * math.cos(a)
            m |= (al > -1) & (al < L) & (np.abs(pe) < 1.1 * (1 - al / L) + 0.3)
        for q in range(3 if trail else 0):                                                  # trailing tongues, breaking into drops
            a = ea + math.pi + (q - 1) * 0.35; L = rad * 0.9; bx_, by_ = x + math.cos(a) * rad * 0.8 * long_, y + math.sin(a) * rad * 0.8 * long_
            al = (xx - bx_) * math.cos(a) + (yy - by_) * math.sin(a); pe = -(xx - bx_) * math.sin(a) + (yy - by_) * math.cos(a)
            m |= (al > -1) & (al < L) & (np.abs(pe) < 1.6 * (1 - al / L) + 0.3)
            cv.ball(bx_ + math.cos(a) * (L + 3), by_ + math.sin(a) * (L + 3), 1.4, tail=(math.cos(a), math.sin(a)))
        for q in range(r_.randint(3, 5)):                                                    # hooks flicked off, curving back
            a = ea + r_.uniform(-1.2, 1.2) + (math.pi if q == 0 else 0); L = rad * r_.uniform(0.5, 0.9)
            bx_, by_ = x + math.cos(a) * rad * 0.6, y + math.sin(a) * rad * 0.6
            al = (xx - bx_) * math.cos(a) + (yy - by_) * math.sin(a); pe = -(xx - bx_) * math.sin(a) + (yy - by_) * math.cos(a)
            m |= (al > 0) & (al < L) & (np.abs(pe - 0.35 * al * al / L) < rad * 0.13 * (1 - al / L) + 0.45)
        put(m, WHITE); cv.level[m] = 9
        ring = np.zeros(m.shape, bool)
        for dy_, dx_ in ((1, 0), (0, 1), (-1, 0), (0, -1)): ring |= np.roll(m, (dy_, dx_), (0, 1))
        ring &= ~m & (img[..., 3] > 0); put(ring, NAVY_); cv.level[ring] = 0          # (a navy outline where it lies over water)
        for q in range(r_.randint(3, 5) if rad > 5 else 1):                                  # blue holes
            hx = x + r_.uniform(-0.6, 0.6) * rad * ca; hy = y + r_.uniform(-0.6, 0.6) * rad * sa + r_.uniform(-0.2, 0.2) * rad
            e = np.hypot((xx - hx) * ca + (yy - hy) * sa, ((xx - hx) * -sa + (yy - hy) * ca) * 2.0)
            hole = m & (e < r_.uniform(1.0, 2.6) * max(1, rad / 9)); put(hole, ROYAL); cv.level[hole] = 2
    rnd = random.Random(520 + frame + 97 * seed); tipa = math.radians(A0 + (A1 - A0) * 0.985)
    tx, ty = c + math.cos(tipa) * RC * c, c - math.sin(tipa) * RC * c; fx, fy = -math.sin(tipa), -math.cos(tipa)
    TIP = [0, 7, 11, 14, 16, 17, 14][frame] * big                                              # the burst at the point (early), then the crest
    if TIP: foam(tx + fx * 12, ty + fy * 12, TIP, 700 + frame, (fx, fy))
    CREST = [0, 0, 1, 3, 4, 5, 4][frame]
    for k in range(CREST):                                                                    # breaking on the outer crest, a band of it
        uu = 0.8 - 0.11 * k + (0.06 * (frame - 2) if grow else 0); a = math.radians(A0 + uu * (A1 - A0)); rr = RC + WAVE * max(0.15, math.sin(math.pi * min(uu, 1.0))) ** 0.9 * 1.02 + (0.05 if frame == 5 and k % 2 else 0)
        foam(c + math.cos(a) * rr * c, c - math.sin(a) * rr * c, (12 - 1.2 * k + 2 * (frame >= 5)) * big, 710 + k + 13 * frame, (-math.sin(a), -math.cos(a)))
        fx_, fy_ = c + math.cos(a) * (rr + 0.08) * c, c - math.sin(a) * (rr + 0.08) * c
        for q in range(2): cv.ball(fx_ + rnd.uniform(-5, 5), fy_ + rnd.uniform(-5, 5), 1.0, tail=(-math.sin(a), -math.cos(a)))
    if WAVE > 0 and frame >= 3: foam(CURL[0], CURL[1], 3.5 * big, 790 + frame, (0, -1))
    if frame >= 3:                                                                            # and a burst at its tail
        a = math.radians(A0 + 0.07 * (A1 - A0)); foam(c + math.cos(a) * (RC + 0.06) * c, c - math.sin(a) * (RC + 0.06) * c, [0, 0, 0, 7, 9, 10, 10][frame] * big, 760 + frame, (-math.sin(a), -math.cos(a)), 1.6, True)
    if frame >= 1:                                                                            # teardrops flung the way it moves
        for k in range(4 + 3 * frame):
            spread = math.radians(rnd.gauss(0, 14)); dd = (18 + rnd.random() * 26) * (0.6 + 0.2 * frame)
            a = math.atan2(fy, fx) + spread
            if k % 3 == 2:                                                                    # (some off the crest instead)
                uu = rnd.uniform(0.3, 0.9); aa = math.radians(A0 + uu * (A1 - A0)); rr = RC + WAVE * 1.1 + rnd.uniform(0.03, 0.12)
                x, y = c + math.cos(aa) * rr * c, c - math.sin(aa) * rr * c; a = math.atan2(-math.cos(aa), -math.sin(aa)) + rnd.uniform(-0.5, 0.3)
            else: x, y = tx + math.cos(a) * dd, ty + math.sin(a) * dd
            if 6 < x < SN - 6 and 6 < y < SN - 6: cv.ball(x, y, rnd.uniform(1.5, 2.4) * big * (1.3 - 0.5 * min(1, dd / 60)), tail=(math.cos(a), math.sin(a)))
    out = cv.finish()
    out[:4, :, 3] = 0; out[-4:, :, 3] = 0; out[:, :4, 3] = 0; out[:, -4:, 3] = 0
    return out

def stroke_tiger(frame=0, kind="cut", seed=0):
    """The White Tiger's claw marks: not a cut along an arc but the tear a great paw leaves raked through the air - four
    gashes side by side, running down from upper right to lower left, nearly straight with a slight hook, fanning a
    little apart as the claws drag. Drawn as the Azure cut draws its water (flat bands, a darker line where one band
    meets the next, a black ink outline, a white-hot line down each while it is fresh, a lit edge line, white speed
    lines) in the tiger's colours: white, silver, steel, charcoal in the depth of each tear, an ice-blue lit edge. Each
    gash stabs in at a point, opens widest a third of the way down and drags out to a long tail; its edges are torn
    into teeth and flaps; splinters and wisps of white are flung off along the rake. Frames: raked in (0-2), wide open
    (3), closing from the top (4-5), torn into slivers and gone (6)."""
    import waterstyle
    from waterstyle import WHITE, INK
    c = (SN - 1) / 2; cv = waterstyle.Canvas(SN, SN); xx, yy = cv.xx, cv.yy; img = cv.img
    big = {"cut": 1.0, "great": 1.2, "twin": 0.75}[kind]
    CHAR, STEEL, SILVER, ICE, PALE = (30, 32, 48), (98, 112, 142), (200, 210, 228), (140, 210, 255), (232, 240, 252)
    def put(m, col, lv=None):
        img[m, :3] = col; img[m, 3] = 255
        if lv is not None: cv.level[m] = lv
    rnd = random.Random(860 + 31 * seed + frame)
    # the curve each claw follows (the owner's sketch, seen from above): a little hook at its start, on nearly flat,
    # then bending down harder and harder until it falls almost straight at its end
    CP = np.array([(0.02, 0.10), (0.06, 0.02), (0.2, 0.0), (0.36, 0.0), (0.52, 0.05), (0.68, 0.16), (0.82, 0.3), (0.92, 0.46), (0.96, 0.62), (0.95, 0.7)])
    def _cr(P, n):                                                                          # (Catmull-Rom through the points)
        P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]]); out = []
        for q in range(1, len(P) - 2):
            p0, p1, p2, p3 = P[q - 1], P[q], P[q + 1], P[q + 2]
            for t in np.linspace(0, 1, n, endpoint=False):
                out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
        out.append(P[-2]); return np.array(out)
    cur = _cr(CP, 24); cur = cur * np.array([0.82, 0.82]) * SN * big + np.array([0.08, 0.2]) * SN + np.array([0.09, 0.0]) * SN * (1 - big)
    seg = np.diff(cur, axis=0); sl = np.concatenate([[0], np.cumsum(np.hypot(seg[:, 0], seg[:, 1]))]); L0 = sl[-1]
    tan = np.vstack([seg, seg[-1:]]); tan /= np.linalg.norm(tan, axis=1, keepdims=True); nor = np.stack([-tan[:, 1], tan[:, 0]], 1)    # (normal: toward the inside of the bend)
    P = np.stack([xx.ravel(), yy.ravel()], 1); best = np.full(len(P), 1e9); bi = np.zeros(len(P), int)
    for q in range(0, len(cur), 8):                                                         # (nearest point of the curve to each pixel)
        C = cur[q:q + 8]; dd = ((P[:, None, :] - C[None]) ** 2).sum(-1); k_ = dd.argmin(1); v_ = dd[np.arange(len(P)), k_]
        upd = v_ < best; best[upd] = v_[upd]; bi[upd] = q + k_[upd]
    sa = (sl[bi] / L0).reshape(xx.shape); b_ = ((P - cur[bi]) * nor[bi]).sum(1).reshape(xx.shape)     # (how far along, 0..1; and across, px)
    HEAD = [0.38, 0.72, 1.0, 1.0, 1.0, 1.0, 1.0][frame]; TAIL = [0.0, 0.0, 0.0, 0.0, 0.25, 0.52, 0.7][frame]
    SW = [0.6, 0.9, 1.0, 1.12, 0.9, 0.7, 0.5][frame]; LINE = [1.0, 1.0, 0.9, 0.55, 0.3, 0.1, 0.0][frame]
    CL = [(-1.5, 0.1, 0.84, 0.72), (-0.5, 0.0, 1.0, 1.0), (0.5, 0.03, 0.97, 0.95), (1.5, 0.12, 0.86, 0.74)]    # (across, start, end, width): the middle claws the longest
    GAP = 0.075 * SN * big                                                                  # (between the claws)
    def at(sv, k):                                                                          # (a point of claw k, sv along)
        q = min(len(cur) - 1, int(sv * (len(cur) - 1))); bc = k * GAP * (1 + 0.2 * sv); return cur[q] + nor[q] * bc, tan[q]
    body = np.zeros(xx.shape, bool); ends = []
    for j, (k, ua, ub, wk) in enumerate(CL):
        ua2 = ua + (ub - ua) * TAIL; ub2 = ua + (ub - ua) * HEAD
        if ub2 - ua2 < 0.02: continue
        v = np.clip((sa - ua) / (ub - ua), 0, 1)
        prof = (np.clip(v / 0.3, 0, 1) ** 0.5) * (np.clip((1 - v) / 0.7, 0, 1) ** 1.2)      # (stabs in, widest a third down, a long tail)
        tv = np.clip((sa - ua2) / max(ub2 - ua2, 1e-3), 0, 1)
        prof = prof * np.clip(tv / 0.1, 0, 1) ** 0.6 * np.clip((1 - tv) / 0.1, 0, 1) ** 0.6
        hw = 0.037 * SN * wk * big * SW * prof                                             # (half-width, px)
        bc = k * GAP * (1 + 0.2 * sa) + 1.0 * np.sin(sa * 11 + j)                                 # (side by side along the curve, fanning a little, a waver)
        d = b_ - bc
        teeth = 1 + 0.35 * (np.abs(np.sin(sa * (70 + 11 * j) + j)) ** 3) * (d > 0) + 0.2 * (np.abs(np.sin(sa * (37 + 7 * j) + 2 * j)) ** 5) * (d < 0)   # (torn: teeth on one side, flaps on the other)
        g = d / np.maximum(hw * teeth, 1e-4)
        inside = (sa >= ua2) & (sa <= ub2) & (hw > 0.4)
        m = inside & (np.abs(g) <= 1); body |= m
        put(m & (g < -0.4), STEEL, 1); put(m & (g >= -0.4) & (g < 0.5), SILVER, 2); put(m & (g >= 0.5), PALE, 3)
        put(m & (np.abs(g + 0.08) < 0.34) & (prof > 0.22), CHAR, 0)                          # (the tear's depth, dark down its middle)
        put(m & (np.abs(g + 0.08) < 0.1) & (prof > 0.5), INK, 0)
        put(m & (g > 0.8) & (v > 0.06), ICE, 4)                                              # (the lit edge)
        if LINE > 0: put(inside & (np.abs(d) < 1.2 * LINE * big * (0.5 + prof)) & (tv > 0.02) & (tv < 0.98), WHITE, 9)    # (white-hot while fresh)
        ends.append((float(k), ua2, ub2, j))
    for q in range(4 if frame < 6 else 2):                                                  # thin white speed lines down the claws
        k = rnd.choice([-1.5, -0.5, 0.5, 1.5]); ua = rnd.uniform(0.1, 0.35); ub = ua + rnd.uniform(0.3, 0.5)
        if ub > HEAD or ua < TAIL: continue
        v = np.clip((sa - ua) / (ub - ua), 0, 1); bc = k * GAP * (1 + 0.2 * sa) + rnd.uniform(-1.5, 1.5)
        m = body & (sa > ua) & (sa < ub) & (np.abs(b_ - bc) < 0.6 * np.sin(np.pi * v) ** 0.5 + 0.2); put(m, WHITE, 9)
    if frame == 6:
        tear = body & (np.abs(np.sin(sa * 6 * math.pi + 0.8 * np.sin(b_ * 0.3))) < 0.35); img[tear, 3] = 0; body &= ~tear; cv.level[tear] = -1
    cv.body = body
    for (k, ua2, ub2, j) in ends:                                                          # splinters flung on off each claw's end, the way it rakes
        if frame < 1: break
        (ex, ey), (tdx, tdy) = at(ub2, k)
        for q in range(1 + (frame >= 2) + (frame >= 4)):
            ax = math.atan2(tdy, tdx) + rnd.gauss(0, 0.3); dd = rnd.uniform(5, 14) * (0.6 + 0.15 * frame)
            px_, py_ = ex + math.cos(ax) * dd, ey + math.sin(ax) * dd
            if 8 < px_ < SN - 8 and 8 < py_ < SN - 8:
                m = waterstyle._shard(cv, px_, py_, rnd.uniform(3.5, 6.0) * big, 1.0, ax, 900 + 7 * j + q + 31 * frame); put(m, WHITE, 9)
                put(m & np.roll(m, -2, 0) & ~np.roll(m, 2, 0), SILVER, 9)
    for q in range(2 + frame if 1 <= frame <= 5 else 0):                                    # wisps of white torn off the outer claws' edges, curling back
        k = rnd.choice([-1.5, 1.5]); sv = rnd.uniform(max(TAIL, 0.15), min(HEAD, 0.85))
        (bx, by), (tdx, tdy) = at(sv, k + np.sign(k) * 0.6); q_ = min(len(cur) - 1, int(sv * (len(cur) - 1))); nx_, ny_ = nor[q_]
        ox, oy = nx_ * np.sign(k) * 0.7 - tdx * 0.7, ny_ * np.sign(k) * 0.7 - tdy * 0.7
        Lw = rnd.uniform(8, 14) * big; al = (xx - bx) * ox + (yy - by) * oy; pe = -(xx - bx) * oy + (yy - by) * ox
        m = (al > 0) & (al < Lw) & (np.abs(pe - 0.3 * al * al / Lw * np.sign(k)) < 0.9 * (1 - al / Lw) + 0.3); put(m, WHITE, 9)
    out = cv.finish()
    out[:4, :, 3] = 0; out[-4:, :, 3] = 0; out[:, :4, 3] = 0; out[:, -4:, 3] = 0
    return out

STROKE_SIZE = {"azure": 256, "azure_great": 256, "azure_twin": 256, "azure_mosaic": 256, "azure_streak": 256, "azure_flood": 256, "azure_wall": 208, "tide": 256, "ember": 256, "storm": 160, "storm_body": 192, "frost": 160, "tiger": 256, "tiger_great": 256}        # pixels across; the water is the most finely drawn
AZ_ANIM = {"azure": lambda k: stroke_azure_tide(k, grow=True), "azure_great": lambda k: stroke_azure_tide(k, "great", grow=True),
           "azure_twin": lambda k: stroke_azure_tide(k, "twin", grow=True), "azure_streak": lambda k: stroke_azure_tide(k, grow=True)}
def strokes(folder):
    global SN
    TIDE = ("azure", "azure_great", "azure_twin", "azure_streak", "tide")                 # (all drawn as the one water cut the owner chose)
    for el, paint in (("azure", stroke_azure_tide), ("azure_great", lambda k: stroke_azure_tide(k, "great")), ("azure_twin", lambda k: stroke_azure_tide(k, "twin")), ("azure_mosaic", stroke_azure_mosaic), ("azure_streak", stroke_azure_tide), ("tide", lambda k: stroke_azure_tide(k, "cut", 1)), ("ember", stroke_ember), ("storm", stroke_storm), ("storm_body", stroke_storm_body), ("frost", stroke_frost)):
        SN = STROKE_SIZE[el]; xx, yy, r, a, t, on = _polar()
        if el == "azure_mosaic": continue                                                   # (azureart.py)
        if el.startswith("azure") or el == "tide":                              # (painted afresh for every frame: its foam churns and its spray flies)
            if el in AZ_ANIM:                                                           # (and the whole picture each frame, for the Codex's "no cutting" test)
                _save(sheet([paint(k) for k in range(len(REVEAL))]), folder, "bw_el_stroke_" + el + "_full")
                continue                                                                    # (the cut itself, drawn as it goes: azureart.py. This older painting of it, whole, is what the coil's and the dragon's water is cut from)
            frames = []
            for k, (lo, hi) in enumerate(REVEAL):
                f = paint(k); tt = (a + SPAN / 2) / SPAN
                if k < 5 and el not in TIDE: f[(tt < lo) | ((tt > hi + 0.02) & (hi < 1))] = 0       # (the streak draws its own sweep)           # (the last two frames are the torn-apart spray: all of it shown)
                frames.append(f)
            _save(sheet(frames), folder, "bw_el_stroke_" + el); continue
        src = paint(); frames = []
        if el == "ember":                                                             # (its ends come to a point as it is drawn and wiped, never a square cut)
            pt_ = 0.16 * np.clip(np.abs(r / 0.84 - 0.72) / 0.18, 0, 1.4)
            for lo, hi in REVEAL:
                f = src.copy(); f[~((t >= lo + pt_ * (lo > 0)) & (t <= hi - pt_ * (hi < 1)) & on) & (r / 0.84 < SR_ + 0.02)] = 0
                if lo > 0: f[(r / 0.84 >= SR_ + 0.02) & (t < lo - 0.05)] = 0                # (the tongues and flecks off it go with it)
                if hi < 1: f[(r / 0.84 >= SR_ + 0.02) & (t > hi + 0.05)] = 0
                frames.append(f)
            _save(sheet(frames), folder, "bw_el_stroke_" + el); continue
        for lo, hi in REVEAL:
            f = src.copy(); f[~((t >= lo) & (t <= hi) & on)] = 0; frames.append(f)
        _save(sheet(frames), folder, "bw_el_stroke_" + el)


def restyle_water(path):
    """Repaints a water sprite (a PNG, frames side by side) in the Azure Dragon cut's drawing style: its tones gathered into
    the cut's five blues and white - navy, deep, blue, pale and foam white - with a thin darker line where one tone meets
    the next, and a black ink outline round it all."""
    im = np.array(Image.open(path).convert("RGBA")).astype(float); a = im[..., 3] > 24
    if not a.any(): return
    lum = im[..., 0] * 0.3 + im[..., 1] * 0.59 + im[..., 2] * 0.11
    q = np.percentile(lum[a], [14, 38, 66, 86]); lvl = np.digitize(lum, q)
    PAL = np.array([(11, 58, 138), (10, 111, 194), (30, 174, 232), (127, 224, 255), (255, 255, 255)])
    out = im.copy(); out[a, :3] = PAL[lvl[a]]
    edge = np.zeros(a.shape, bool)
    for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        nl = np.roll(lvl, (dy, dx), (0, 1)); na = np.roll(a, (dy, dx), (0, 1))
        edge |= a & na & (nl > lvl)                                                   # (the darker side of each meeting)
    big = min(a.shape) >= 24
    if big: out[edge, :3] = (out[edge, :3] * 0.6 + np.array([4, 30, 90]) * 0.4 * 0.6)
    ring = np.zeros(a.shape, bool)
    for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)): ring |= np.roll(a, (dy, dx), (0, 1))
    ring &= ~a; out[ring, :3] = (4, 6, 16); out[ring, 3] = 255; out[a, 3] = np.maximum(out[a, 3], 200)
    Image.fromarray(out.astype(np.uint8), "RGBA").save(path)

WATER_SPRITES = ("bw_el_wave", "bw_el_geyser", "bw_el_surge", "bw_el_drop", "bw_el_bubble")

def build(rp, particle):
    """Paints the sprites and writes the particles through the build script's own `particle(id, components, tex, material)`."""
    folder = os.path.join(rp, "textures", "particle")
    flame(folder); flame_variants(folder); lick(folder); surge(folder); lance(folder); DRAGON = dragon(folder); firepillar(folder); wave(folder); geyser(folder); bolts(folder); ice(folder); small(folder)
    import waterstyle                                                                    # (all the water drawn as the Azure Dragon's cut is)
    waterstyle.SCALE = 2                                                                 # (the small water sprites drawn at twice their size: finer lines)
    for n_, fn_ in (("bw_el_wave", waterstyle.wave_frames), ("bw_el_drop", waterstyle.drop), ("bw_el_bubble", waterstyle.bubble)):
        waterstyle.save(fn_(), os.path.join(folder, n_ + ".png"))
    waterstyle.SCALE = 1
    one = {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
           "minecraft:emitter_shape_point": {}, "minecraft:particle_initial_speed": 0}
    late = f"math.clamp((1-{AGE})*3.5, 0, 1)"                    # fully visible, then gone over the last third
    ch_ = f"math.clamp(({AGE}-0.5)*2.6, 0, 1)"                   # fire chars as it dies: dull red, then sooty, before it fades
    CHAR = [f"1-0.45*{ch_}", f"1-0.78*{ch_}", f"1-0.88*{ch_}"]       # to a deep red-brown: dying embers, not dirt
    CHAR_L = [f"1-0.3*{ch_}", f"1-0.5*{ch_}", f"1-0.6*{ch_}"]        # the small pieces only dim a little
    grow = f"math.clamp({AGE}*9, 0, 1)"
    def flip(w, h, n): return {"texture_width": w * n, "texture_height": h, "flipbook": {
        "base_UV": [0, 0], "size_UV": [w, h], "step_UV": [w, 0], "max_frame": n, "stretch_to_lifetime": True}}
    def upright(pid, tex, material, size, uv, life="variable.life", motion=None, char=False):
        particle(pid, dict(one, **{
            "minecraft:particle_motion_dynamic": motion or {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": life},
            "minecraft:particle_appearance_billboard": {"size": size, "facing_camera_mode": "lookat_y", "uv": uv},
            "minecraft:particle_appearance_tinting": {"color": (CHAR if char else [1, 1, 1]) + [late]}}), tex=tex, material=material)
    def burst(n, speed, accel, drag, life, size, tex, material="particles_blend", radius=0.25, char=False):
        extra_ = {"minecraft:particle_initial_spin": {"rotation": "math.random(-180, 180)", "rotation_rate": "math.random(-90, 90)"}} if char else {}
        particle("bw:" + tex[3:], dict(extra_, **{
            "minecraft:emitter_rate_instant": {"num_particles": n}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_sphere": {"radius": radius, "direction": "outwards"},
            "minecraft:particle_lifetime_expression": {"max_lifetime": life}, "minecraft:particle_initial_speed": speed,
            "minecraft:particle_motion_dynamic": {"linear_acceleration": accel, "linear_drag_coefficient": drag},
            "minecraft:particle_appearance_billboard": {"size": [size, size], "facing_camera_mode": "lookat_xyz",
                                                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]}},
            "minecraft:particle_appearance_tinting": {"color": (CHAR if char else [1, 1, 1]) + [late]}}), tex=tex, material=material)
    # (billboard sizes are half-extents; `size` is always the sprite's full height or width in blocks)
    # the wave crest: `size` blocks wide; it swells as it comes and sinks as it goes
    upright("bw:el_wave", "bw_el_wave", "particles_blend", ["variable.size*0.5", f"variable.size*0.31*math.sin({AGE}*150+25)"], flip(64, 40, 6), life=0.55)
    # a flame `size` blocks tall that lives for `life` seconds and drifts upward
    upright("bw:el_flame", "bw_el_flame", "particles_blend", [f"variable.size*0.33*(1-0.35*{AGE})", f"variable.size*0.5*(1-0.4*{AGE})"], flip(32, 48, 8),
            motion={"linear_acceleration": [0, 1.2, 0]}, char=True)
    for k in range(4):                                                    # (the old flame, varied: leaning, forked, a low bed)
        upright(f"bw:el_flamev{k}", f"bw_el_flamev{k}", "particles_blend", [f"variable.size*0.33*(1-0.35*{AGE})", f"variable.size*0.5*(1-0.4*{AGE})"], flip(32, 48, 8),
                motion={"linear_acceleration": [0, 1.0, 0]}, char=True)
    # pillars `size` blocks tall, centred where they are spawned: they shoot up, stand, and thin away
    import azureart
    upright("bw:el_geyser", "bw_el_geyser", "particles_blend", [f"variable.size*{0.5 * azureart.GEYSER_OUT[0] / azureart.GEYSER_OUT[1]:.4f}", "variable.size*0.5"], flip(*azureart.GEYSER_OUT, azureart.N_GEYSER))
    # lightning from the cloud to the ground, `size` blocks tall, centred where it is spawned; and running `size` blocks along under the cloud
    for v_ in range(azureart.BOLTS):
        upright(f"bw:sky_bolt{v_}", f"bw_sky_bolt{v_}", "particles_blend", ["variable.size*0.2*variable.wide", "variable.size*0.5"], flip(azureart.BOLT[0] // 2, azureart.BOLT[1] // 2, azureart.N_BOLT))
        particle(f"bw:sky_crawl{v_}", dict(one, **{"minecraft:particle_motion_dynamic": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
            "minecraft:particle_appearance_billboard": {"size": ["variable.size*0.5", f"variable.size*{0.5 * azureart.CRAWL[1] / azureart.CRAWL[0]:.4f}"], "facing_camera_mode": "lookat_direction",
                "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}, "uv": flip(azureart.CRAWL[0] // 2, azureart.CRAWL[1] // 2, azureart.N_BOLT)},
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}), tex=f"bw_sky_crawl{v_}", material="particles_blend")
    for pid, tex, mat in (("bw:el_firepillar", "bw_el_firepillar", "particles_blend"),):
        upright(pid, tex, mat, [f"variable.size*0.19*(1-0.4*math.pow({AGE},3))", f"variable.size*0.5*math.clamp({AGE}*7, 0.1, 1)"], flip(48, 128, 6))
    # bolts `size` blocks long, centred where they are spawned; six different shapes flicker through their short life
    upright("bw:el_bolt", "bw_el_bolt", "particles_add", ["variable.size*0.125", "variable.size*0.5"], flip(32, 128, 6), life=0.26)
    upright("bw:el_greatbolt", "bw_el_greatbolt", "particles_add", ["variable.size*0.19", "variable.size*0.5"], flip(48, 128, 6), life=0.34)
    # a tongue of fire `size` blocks long lying along (dx, dy, dz), head first; it streams and gutters out over `life` seconds
    particle("bw:el_lick", dict(one, **{
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.8, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size*0.5*(1-0.25*{AGE})", f"variable.size*0.17*(1-0.3*{AGE})"], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}, "uv": flip(96, 32, 6)},
        "minecraft:particle_appearance_tinting": {"color": CHAR + [late]}}), tex="bw_el_lick", material="particles_blend")
    # a thrust of water, and a spear of ice: `size` blocks long, lying along (dx, dy, dz) with the point leading.
    # The water streams for `life` seconds; the ice shoots out to its full length at once, stands, and is gone.
    particle("bw:el_surge", dict(one, **{
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {"size": ["variable.size*0.5", f"variable.size*{0.5 * azureart.SURGE_OUT[1] / azureart.SURGE_OUT[0]:.4f}"], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}, "uv": flip(*azureart.SURGE_OUT, azureart.N_SURGE)},      # (it runs out, rears and falls in the picture itself)
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, 1]}}), tex="bw_el_surge", material="particles_blend")
    particle("bw:el_lance", dict(one, **{
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size*0.5*math.clamp({AGE}*10, 0.15, 1)", "variable.size*0.15"], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]},
            "uv": {"texture_width": 160, "texture_height": 48, "uv": [0, 0], "uv_size": [160, 48]}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}), tex="bw_el_lance", material="particles_blend")
    # the water dragon: the drawing of its head and neck, and a length of its body, each lying along (dx, dy, dz) with
    # the head leading. `size` is the sprite's length in blocks.
    hw, hh = DRAGON["head_size"]; bw_, bh = DRAGON["body_size"]
    particle("bw:el_dragonhead", dict(one, **{
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {"size": ["variable.size*0.5", f"variable.size*{0.5 * hh / hw:.4f}"], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]},
            "uv": {"texture_width": hw, "texture_height": hh, "uv": [0, 0], "uv_size": [hw, hh]}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"math.clamp((1-{AGE})*5, 0, 1)"]}}), tex="bw_el_dragonhead", material="particles_blend")
    particle("bw:el_dragonbody", dict(one, **{            # it thins away as it ages: the dragon's tail is simply its oldest part
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {"size": ["variable.size*0.5", f"variable.size*{0.5 * bh / bw_:.4f}*(1-0.75*math.pow({AGE},2))"], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]},
            "uv": {"texture_width": bw_, "texture_height": bh, "uv": [0, 0], "uv_size": [bw_, bh]}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}), tex="bw_el_dragonbody", material="particles_blend")
    # crawling lightning: a wire of light `size` blocks long, lying along (dx, dy, dz); six shapes crackle through `life` seconds
    particle("bw:el_wire", dict(one, **{
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {"size": ["variable.size*0.5", "variable.size*0.17"], "facing_camera_mode": "lookat_direction",
            "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}, "uv": flip(96, 32, 6)},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}), tex="bw_el_wire", material="particles_add")
    # ice `size` blocks tall. Spawn it AT ground level: it grows out of the ground, stands for `life` seconds, and melts away
    upright("bw:el_shard", "bw_el_shard", "particles_blend", [f"variable.size*0.25*{grow}", f"variable.size*{grow}"], {"texture_width": 32, "texture_height": 128, "uv": [0, 0], "uv_size": [32, 128]})
    upright("bw:el_glacier", "bw_el_glacier", "particles_blend", [f"variable.size*0.5*{grow}", f"variable.size*{grow}"], {"texture_width": 64, "texture_height": 128, "uv": [0, 0], "uv_size": [64, 128]})
    # the cut: a painted arc lying in the plane of the cut (normal n), drawn tail to head and wiped, turning as it goes -
    # the same mechanics as the ordinary stroke (bw:stroke_body), but a picture of its own for each element, in full colour
    strokes(folder)
    import waterstyle
    import azureart; azureart.write_all(folder)                                             # (the cut, the thrust, the column, the wall of water and the lightning)
    new_ = {"azure" + ("" if k == "cut" else "_" + k): azureart.N_STROKE for k in azureart.KINDS} | {"azure_wall": azureart.N_WALL, "azure_flood": azureart.N_FLOOD}
    for el in ("azure", "azure_great", "azure_twin", "azure_mosaic", "azure_streak", "azure_flood", "azure_wall", "tide", "ember", "storm", "storm_body", "frost", "azure_full", "azure_great_full", "azure_twin_full", "azure_streak_full"):
        particle("bw:el_stroke_" + el, dict(one, **{
            "minecraft:emitter_shape_point": {"direction": ["variable.vx", 0, "variable.vz"]}, "minecraft:particle_initial_speed": "variable.ride",      # (it runs on with whoever makes it: util.js withPace)
            "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 5},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
            "minecraft:particle_initial_spin": {"rotation": "variable.rot", "rotation_rate": "variable.rate"},
            "minecraft:particle_appearance_billboard": {"size": ["variable.size", "variable.size"], "facing_camera_mode": "direction_z",
                "direction": {"mode": "custom", "custom_direction": ["variable.nx", "variable.ny", "variable.nz"]},
                "uv": flip(azureart.OUT, azureart.OUT, new_[el]) if el in new_ else flip(STROKE_SIZE[el.replace("_full", "")], STROKE_SIZE[el.replace("_full", "")], len(REVEAL))},
            "minecraft:particle_appearance_tinting": {"color": ["variable.color.r", "variable.color.g", "variable.color.b", 1]}}),
            tex="bw_el_stroke_" + el, material="particles_add" if el == "storm" else "particles_blend")
    burst(12, "math.random(2.5,6)", [0, -13, 0], 1.2, "math.random(0.35,0.7)", 0.11, "bw_el_drop")                    # spray, falling back
    # the Azure Dragon's spray, apart from its cut: one burst of water thrown off along (dx, dy, dz) at `speed`, falling
    # back under gravity as it plays out - a crown of water fingers with foam on their tips, breaking into foam and drops
    waterstyle.SCALE = 2; waterstyle.save(waterstyle.spray_frames(), os.path.join(folder, "bw_el_spray.png")); waterstyle.SCALE = 1
    import firebits                                                                      # the Vermilion Bird's embers: each piece its own shape, a few variants each
    for n_, (fn_, w_, h_, nf_, nv_, face_) in firebits.EMBERS.items():
        rows_ = fn_()
        for v_ in range(nv_): _save(rows_[v_ * h_:(v_ + 1) * h_], folder, f"bw_el_f_{n_}{v_}")
    import tigerstyle; tigerstyle.write(folder)                                         # the White Tiger's pieces (steel, wind, fur, stripes...)
    import tigermark; tigermark.write(folder)                                           # (and its claw mark, one gash: three make a swipe)
    waterstyle.SCALE = 2; _bk = waterstyle.breaker_frames(); waterstyle.SCALE = 1
    waterstyle.save(_bk, os.path.join(folder, "bw_el_breaker.png"))
    waterstyle.save(np.concatenate([fr[:, ::-1] for fr in np.split(_bk, 6, axis=1)], axis=1), os.path.join(folder, "bw_el_breaker_l.png"))   # (the same, breaking the other way)
    particle("bw:azure_spray", {
        "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {"direction": ["variable.dx", "variable.dy", "variable.dz"]},
        "minecraft:particle_initial_speed": "variable.speed",
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -9, 0], "linear_drag_coefficient": 1.6},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_initial_spin": {"rotation": "math.random(-25, 25)", "rotation_rate": "math.random(-40, 40)"},
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size*(0.75+0.5*{AGE})", f"variable.size*(0.75+0.5*{AGE})"], "facing_camera_mode": "lookat_xyz", "uv": flip(48, 48, 6)},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"math.clamp((1-{AGE})*4, 0, 1)"]}}, tex="bw_el_spray", material="particles_alpha")
    # the Vermilion Bird's embers (see firebits.EMBERS), thrown like the water's debris: along (dx, dy, dz) at `speed`
    import firebits
    for n_, (fn_, w_, h_, nf_, nv_, face_) in firebits.EMBERS.items():
        acc_ = {"spark": -7, "ember": 1.2, "cinder": 0.8, "afterflame": 0, "flare": 0.5, "curl": -1.5, "smoke": 1.6}[n_]
        drag_ = {"spark": 1.4, "ember": 2.0, "cinder": 2.6, "afterflame": 9, "flare": 4, "curl": 2.4, "smoke": 2.2}[n_]
        bb_ = {"size": ["variable.size*0.5", f"variable.size*{0.5 * h_ / w_:.4f}"], "facing_camera_mode": face_, "uv": flip(w_, h_, nf_)}
        if face_ == "lookat_direction": bb_["direction"] = {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}
        for v_ in range(nv_):
            comp_ = {
                "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_point": {"direction": ["variable.dx", "variable.dy", "variable.dz"]},
                "minecraft:particle_initial_speed": "variable.speed",
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, acc_, 0], "linear_drag_coefficient": drag_},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
                "minecraft:particle_appearance_billboard": bb_,
                "minecraft:particle_appearance_tinting": {"color": ([1, 1, 1] if n_ == "smoke" else CHAR_L) + [f"math.clamp((1-{AGE})*{3 if n_ == 'smoke' else 5}, 0, 1)*{0.7 if n_ == 'smoke' else 1}"]}}
            if n_ in ("ember", "cinder", "flare", "smoke"): comp_["minecraft:particle_initial_spin"] = {"rotation": "math.random(-180, 180)", "rotation_rate": "math.random(-120, 120)" if n_ == "ember" else "math.random(-30, 30)"}
            particle(f"bw:vermilion_{n_}{v_}", comp_, tex=f"bw_el_f_{n_}{v_}", material="particles_alpha" if n_ == "smoke" else "particles_blend")
    # the cut's debris (see azureart.BITS): thrown along (dx, dy, dz) at `speed`, `size` blocks across, for `life` s;
    # a fan points the way it is thrown, a crown stands upright (no drops, no beads: the owner's wish)
    for n_, (_, (w_, h_), nf_, nv_, face_) in azureart.BITS.items():
        grav_ = {"thread": -3.5, "hook": -7, "crown": -2, "fan": -6, "chunk": -9, "beads": -10, "mist": -1.5, "lace": 0, "drop": -14, "puff": -0.8, "scatter": -3, "dissolve": -2.5}[n_]
        drag_ = {"thread": 2.2, "hook": 1.8, "crown": 4, "fan": 3, "chunk": 1.4, "beads": 1.2, "mist": 3.5, "lace": 6, "drop": 0.5, "puff": 2.6, "scatter": 2.5, "dissolve": 2.0}[n_]
        bb_ = {"size": ["variable.size*0.5", f"variable.size*{0.5 * h_ / w_:.4f}"], "facing_camera_mode": face_, "uv": flip(w_, h_, nf_)}
        if face_ == "lookat_direction": bb_["direction"] = {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}
        for v_ in range(nv_):
            comp_ = {
                "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_point": {"direction": ["variable.dx", "variable.dy", "variable.dz"]},
                "minecraft:particle_initial_speed": "variable.speed",
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, grav_, 0], "linear_drag_coefficient": drag_},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
                "minecraft:particle_appearance_billboard": bb_,
                "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"math.clamp((1-{AGE})*4, 0, 1)"]}}
            if n_ in ("puff", "hook"): comp_["minecraft:particle_initial_spin"] = {"rotation": "math.random(-180, 180)", "rotation_rate": "math.random(-90, 90)"}
            particle(f"bw:azure_{n_}{v_}", comp_, tex=f"bw_el_d_{n_}{v_}", material="particles_alpha")
    # the White Tiger's pieces (see tigerstyle.TIGER), thrown the same way; sparks, gusts and stripes point the way they fly
    import tigerstyle
    for n_, (fn_, w_, h_, nf_, nv_, face_) in tigerstyle.TIGER.items():
        grav_, drag_, spin_ = tigerstyle.MOTION[n_]
        grow_ = {"ring": "(0.4+1.2*%s)" % AGE, "fang": "(0.9+0.3*%s)" % AGE, "wisp": "(0.8+0.5*%s)" % AGE, "dust": "(0.7+0.7*%s)" % AGE}.get(n_, "1")
        bb_ = {"size": [f"variable.size*0.5*{grow_}", f"variable.size*{0.5 * h_ / w_:.4f}*{grow_}"], "facing_camera_mode": face_, "uv": flip(w_, h_, nf_)}
        if face_ == "lookat_direction": bb_["direction"] = {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]}
        for v_ in range(nv_):
            comp_ = {
                "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
                "minecraft:emitter_shape_point": {"direction": ["variable.dx", "variable.dy", "variable.dz"]},
                "minecraft:particle_initial_speed": "variable.speed",
                "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, grav_, 0], "linear_drag_coefficient": drag_},
                "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
                "minecraft:particle_appearance_billboard": bb_,
                "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"math.clamp((1-{AGE})*4, 0, 1)"]}}
            if spin_: comp_["minecraft:particle_initial_spin"] = {"rotation": "math.random(-180, 180)", "rotation_rate": "math.random(-150, 150)" if n_ in ("shard", "fur") else "math.random(-40, 40)"}
            particle(f"bw:tiger_{n_}{v_}", comp_, tex=f"bw_el_t_{n_}{v_}", material="particles_alpha")
    # the White Tiger's blows (tools/tigerart.py): the claws' cut, lying in the plane of the blow; the fangs, `size` blocks tall, standing on the
    # point they are spawned at; and the wound in the air, `size` blocks tall, facing the way n: it opens, stays (a loop), closes
    import tigerart; tigerart.write_all(folder)
    quad_ = lambda w, h, n, sx, sy, loop=None: {"size": [sx, sy], "facing_camera_mode": "direction_z", "direction": {"mode": "custom", "custom_direction": ["variable.nx", "variable.ny", "variable.nz"]},
        "uv": flip(w, h, n) if not loop else {"texture_width": w * n, "texture_height": h, "flipbook": {"base_UV": [0, 0], "size_UV": [w, h], "step_UV": [w, 0], "frames_per_second": loop, "max_frame": n, "loop": True}}}
    for v_ in (0, 1):
        particle(f"bw:tiger_cut{v_}", dict(one, **{
            "minecraft:emitter_shape_point": {"direction": ["variable.vx", 0, "variable.vz"]}, "minecraft:particle_initial_speed": "variable.ride", "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 5},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"}, "minecraft:particle_initial_spin": {"rotation": "variable.rot", "rotation_rate": "variable.rate"},
            "minecraft:particle_appearance_billboard": quad_(tigerart.OUT, tigerart.OUT, tigerart.N_CLAW, "variable.size", "variable.size"),
            "minecraft:particle_appearance_tinting": {"color": ["variable.color.r", "variable.color.g", "variable.color.b", 1]}}), tex=f"bw_tiger_cut{v_}", material="particles_blend")
    fw_, fh_ = tigerart.FANG_OUT; upright("bw:tiger_fangs", "bw_tiger_fangs", "particles_blend", [f"variable.size*{0.5 * fw_ / fh_:.4f}", "variable.size*0.5"], flip(fw_, fh_, tigerart.N_FANG))
    rw_, rh_ = tigerart.REND_OUT
    for ph_ in ("open", "hold", "shut"):
        particle(f"bw:tiger_rend_{ph_}", dict(one, **{"minecraft:particle_motion_dynamic": {}, "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
            "minecraft:particle_appearance_billboard": quad_(rw_, rh_, tigerart.N_REND, f"variable.size*{0.5 * rw_ / rh_:.4f}", "variable.size*0.5", 12 if ph_ == "hold" else None),
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, 1]}}), tex=f"bw_tiger_rend_{ph_}", material="particles_blend")
    # the thunderhead 청룡 강림 gathers: soft dark puffs rolling over a disc `r` blocks wide for `life` seconds (the game's own puff, as the old cloud was), and the
    # same puffs lit from within when lightning runs through them
    puff_ = {"facing_camera_mode": "lookat_xyz", "uv": {"texture_width": 128, "texture_height": 128, "uv": ["(6 + math.floor(variable.particle_random_3 * 1.99)) * 8", 0], "uv_size": [8, 8]}}
    particle("bw:storm_puff", {"minecraft:emitter_rate_steady": {"spawn_rate": "variable.r * variable.rate", "max_particles": 420}, "minecraft:emitter_lifetime_once": {"active_time": "variable.life"},
        "minecraft:emitter_shape_disc": {"plane_normal": "y", "radius": "variable.r", "offset": [0, "math.random(-1.3, 1.3)", 0], "direction": "outwards"},
        "minecraft:particle_initial_speed": "math.random(0.2, 0.6)", "minecraft:particle_motion_dynamic": {"linear_drag_coefficient": 0.6}, "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)", "rotation_rate": "math.random(-9, 9)"},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "2.2 + variable.particle_random_4 * 1.6"},
        "minecraft:particle_appearance_billboard": dict(puff_, size=[f"(2.8 + variable.particle_random_1 * 3.4) * (0.6 + math.sin({AGE} * 90) * 0.5)"] * 2),
        "minecraft:particle_appearance_tinting": {"color": ["0.17 + variable.particle_random_2 * 0.14", "0.20 + variable.particle_random_2 * 0.15", "0.29 + variable.particle_random_2 * 0.17", f"math.sin({AGE} * 180) * 0.9"]}}, tex="particles", material="particles_blend")
    particle("bw:storm_flash", {"minecraft:emitter_rate_instant": {"num_particles": 7}, "minecraft:emitter_lifetime_once": {"active_time": 0.05}, "minecraft:emitter_shape_disc": {"plane_normal": "y", "radius": "variable.r", "direction": "outwards"},
        "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {}, "minecraft:particle_initial_spin": {"rotation": "math.random(0, 360)"}, "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": dict(puff_, size=["3.2 + variable.particle_random_1 * 2.6"] * 2),
        "minecraft:particle_appearance_tinting": {"color": [0.50, 0.72, 1.0, f"math.pow(1 - {AGE}, 1.5) * (0.75 + 0.25 * math.sin(variable.particle_age * 2600))"]}}, tex="particles", material="particles_add")
    # the White Tiger's claw mark (tools/tigermark.py): one gash lying along the way the claw travels (dx, dy, dz), facing
    # the eye as best it can; `size` its length in blocks. It does not move: the frames tear it in, hold it and break it.
    import tigermark
    for v_ in range(tigermark.V):
        particle(f"bw:tiger_mark{v_}", {
            "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_point": {}, "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
            "minecraft:particle_appearance_billboard": {"size": ["variable.size*0.5", f"variable.size*{0.5 * tigermark.ASPECT:.4f}"],
                "facing_camera_mode": "lookat_direction", "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]},
                "uv": {"texture_width": tigermark.W * 2 * tigermark.N, "texture_height": tigermark.H * 2, "flipbook": {
                    "base_UV": [0, 0], "size_UV": [tigermark.W * 2, tigermark.H * 2], "step_UV": [tigermark.W * 2, 0], "max_frame": tigermark.N, "stretch_to_lifetime": True}}},
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, 1]}}, tex=f"bw_el_t_mark{v_}", material="particles_blend")
    for pid_, tex_ in (("bw:azure_breaker", "bw_el_breaker"), ("bw:azure_breaker_l", "bw_el_breaker_l")):   # white waves breaking, thrown off the cut
        particle(pid_, {
            "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_point": {"direction": ["variable.dx", "variable.dy", "variable.dz"]},
            "minecraft:particle_initial_speed": "variable.speed",
            "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -4, 0], "linear_drag_coefficient": 2.2},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
            "minecraft:particle_initial_spin": {"rotation": "math.random(-12, 12)", "rotation_rate": "math.random(-15, 15)"},
            "minecraft:particle_appearance_billboard": {"size": [f"variable.size*(0.8+0.45*{AGE})", f"variable.size*0.75*(0.8+0.45*{AGE})"], "facing_camera_mode": "lookat_xyz", "uv": flip(64, 48, 6)},
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"math.clamp((1-{AGE})*3.5, 0, 1)"]}}, tex=tex_, material="particles_alpha")
    burst(7, "math.random(0.3,1.2)", [0, 2.6, 0], 1.5, "math.random(0.5,1.0)", 0.1, "bw_el_bubble", radius=0.6)      # bubbles, rising
    burst(16, "math.random(1,3.5)", [0, -1.8, 0], 2.2, "math.random(0.6,1.3)", 0.1, "bw_el_snow", radius=0.4)        # snow, drifting down
    burst(22, "math.random(3,8)", [0, -14, 0], 1.0, "math.random(0.4,0.9)", 0.14, "bw_el_chip")                      # ice bursting apart
    burst(8, "math.random(0.4,1.6)", [0, 2.2, 0], 1.6, "math.random(0.7,1.4)", 0.085, "bw_el_ash", radius=0.6, char=True)          # specks carried up on the heat
    burst(12, "math.random(2,6)", [0, 0, 0], 4.0, "math.random(0.12,0.3)", 0.2, "bw_el_static", material="particles_add", radius=0.5)   # crackling static
