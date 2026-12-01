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
    """6 frames, 64x40: a wave from the side, its lip curling further over each frame, foam along the crest, spray above."""
    W, H, N = 64, 40, 6; frames = []
    y, x = np.mgrid[0:H, 0:W].astype(float)
    u, yn = x / (W - 1), 1 - y / (H - 1)                               # yn: 0 at the foot, 1 at the top
    for f in range(N):
        t = f / (N - 1)
        lean = 0.10 + 0.16 * t                                         # the higher up, the further forward: the curl
        uu = u - lean * yn ** 1.6
        h = 0.86 * np.clip(np.sin(np.pi * np.clip(uu * 1.04, 0, 1)), 0, 1) ** 0.62 * (0.9 + 0.1 * np.sin(t * 3 + u * 6))
        depth = h - yn                                                 # > 0 inside the water
        swirl = 0.5 + 0.5 * np.sin((depth * 9 - uu * 7 + t * 2.5) * math.pi)            # bright bands following the face of the wave
        foam = noise(x * 0.3 + t * 3, y * 0.3, 21)
        field = np.where(depth > 0, 0.28 + 0.3 * swirl + 0.45 * np.clip(1 - depth * 2.6, 0, 1) + 0.2 * (foam - 0.5), 0)
        field = np.where((depth > 0) & (depth < 0.1 + 0.08 * foam), 0.95, field)        # the foaming crest
        field = np.where((depth > 0) & (yn < 0.1), np.minimum(field, 0.2), field)        # deep water at the foot
        img = bands(field, WATER)
        rnd = random.Random(30 + f)
        for _ in range(9 + f * 3):                                     # spray
            sx, sy = rnd.randrange(6, W - 3), rnd.randrange(0, 12)
            if img[sy, sx, 3] == 0:
                img[sy, sx] = (236, 252, 255, 255)
                if rnd.random() < 0.5 and sx + 1 < W and img[sy, sx + 1, 3] == 0: img[sy, sx + 1] = (150, 228, 252, 255)
        frames.append(outline(img, (12, 40, 112)))
    _save(sheet(frames), folder, "bw_el_wave")

def geyser(folder):
    """6 frames, 48x128: a column of water driven upward, streaked with light, breaking into a head of foam."""
    W, H, N = 48, 128, 6; frames = []
    y, x = np.mgrid[0:H, 0:W].astype(float)
    u, v = (x - 23.5) / 24, 1 - y / (H - 1)
    for f in range(N):
        t = f / N
        head = np.clip((v - 0.68) / 0.3, 0, 1)
        width = 0.26 + 0.07 * np.sin(v * 22 - t * math.tau * 2) + 0.5 * head ** 0.7 * (1 - 0.9 * np.clip((v - 0.93) / 0.07, 0, 1)) + 0.2 * np.exp(-v * 10)
        shape = 1 - np.abs(u) / width
        streaks = noise(x * 0.5, y * 0.06 + t * 10, 13)
        field = shape * 0.55 + 0.4 * streaks + 0.5 * head * noise(x * 0.25, y * 0.25 - t * 4, 15)
        img = bands(np.where(shape > 0, np.clip(field, 0.09, 1), 0), WATER)
        rnd = random.Random(50 + f)
        for _ in range(22):
            sx, sy = rnd.randrange(1, W - 1), rnd.randrange(0, 46)
            if img[sy, sx, 3] == 0: img[sy, sx] = (214, 246, 255, 255)
        frames.append(outline(img, (12, 40, 112)))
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

def bolts(folder):
    """6 frames each: the bolt (32x128) and the great bolt (48x128, thicker, more forks) - a different shape every frame."""
    _save(sheet([_bolt(32, 128, 100 + f, 1.0, 2) for f in range(6)]), folder, "bw_el_bolt")
    _save(sheet([_bolt(48, 128, 200 + f, 1.7, 3) for f in range(6)]), folder, "bw_el_greatbolt")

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
    # droplet: a teardrop, pointed at the top
    w = np.where(y < 9, (y - 1) * 0.42, np.sqrt(np.clip(16 - (y - 9.5) ** 2, 0, None)))
    drop = bands(np.where((np.abs(x - c) <= w) & (y >= 1) & (y <= 13.5), 0.5 + 0.4 * ((x < c - 0.5) & (y > 7) & (y < 11)), 0), [(0.3, (60, 160, 240)), (0.8, (236, 252, 255))])
    _save(outline(drop, (14, 50, 130)), folder, "bw_el_drop")
    bubble = bands(np.where((r > 5.2) & (r < 6.6), 1.0, np.where((np.hypot(x - 5.5, y - 5) < 1.4), 0.9, 0)), [(0.5, (170, 232, 255)), (0.95, (120, 200, 250))])
    _save(bubble, folder, "bw_el_bubble")
    ang = np.arctan2(y - c, x - c)
    arm = np.minimum.reduce([np.abs(np.sin(ang - k * math.pi / 3)) * r for k in range(3)])
    barb = (np.abs(r - 4.5) < 0.8) & (arm < 2.2)
    snow = bands(np.where(((arm < 0.75) & (r < 7.2)) | barb | (r < 1.5), 1.0, 0), [(0.5, (240, 250, 255))])
    _save(outline(snow, (90, 150, 220, 200)), folder, "bw_el_snow")
    chip = np.zeros((N, N, 4)); _crystal(chip, 7.5, 1, 15, 4.2, 0.6, 9); _save(chip, folder, "bw_el_chip")
    star = np.clip(1 - np.minimum(np.abs(x - c) * 1.6 + np.abs(y - c) * 0.35, np.abs(y - c) * 1.6 + np.abs(x - c) * 0.35) / 4.2, 0, 1)
    _save(outline(bands(star, [(0.15, (255, 132, 22)), (0.45, (255, 214, 80)), (0.75, (255, 252, 210))]), (150, 30, 10)), folder, "bw_el_ash")
    _save(_bolt(16, 16, 7, 0.55, 0), folder, "bw_el_static")

def build(rp, particle):
    """Paints the sprites and writes the particles through the build script's own `particle(id, components, tex, material)`."""
    folder = os.path.join(rp, "textures", "particle")
    flame(folder); firepillar(folder); wave(folder); geyser(folder); bolts(folder); ice(folder); small(folder)
    one = {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
           "minecraft:emitter_shape_point": {}, "minecraft:particle_initial_speed": 0}
    late = f"math.clamp((1-{AGE})*3.5, 0, 1)"                    # fully visible, then gone over the last third
    grow = f"math.clamp({AGE}*9, 0, 1)"
    def flip(w, h, n): return {"texture_width": w * n, "texture_height": h, "flipbook": {
        "base_UV": [0, 0], "size_UV": [w, h], "step_UV": [w, 0], "max_frame": n, "stretch_to_lifetime": True}}
    def upright(pid, tex, material, size, uv, life="variable.life", motion=None):
        particle(pid, dict(one, **{
            "minecraft:particle_motion_dynamic": motion or {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": life},
            "minecraft:particle_appearance_billboard": {"size": size, "facing_camera_mode": "lookat_y", "uv": uv},
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}), tex=tex, material=material)
    def burst(n, speed, accel, drag, life, size, tex, material="particles_blend", radius=0.25):
        particle("bw:" + tex[3:], {
            "minecraft:emitter_rate_instant": {"num_particles": n}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_sphere": {"radius": radius, "direction": "outwards"},
            "minecraft:particle_lifetime_expression": {"max_lifetime": life}, "minecraft:particle_initial_speed": speed,
            "minecraft:particle_motion_dynamic": {"linear_acceleration": accel, "linear_drag_coefficient": drag},
            "minecraft:particle_appearance_billboard": {"size": [size, size], "facing_camera_mode": "lookat_xyz",
                                                        "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]}},
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}, tex=tex, material=material)
    # (billboard sizes are half-extents; `size` is always the sprite's full height or width in blocks)
    # the wave crest: `size` blocks wide; it swells as it comes and sinks as it goes
    upright("bw:el_wave", "bw_el_wave", "particles_blend", ["variable.size*0.5", f"variable.size*0.31*math.sin({AGE}*150+25)"], flip(64, 40, 6), life=0.55)
    # a flame `size` blocks tall that lives for `life` seconds and drifts upward
    upright("bw:el_flame", "bw_el_flame", "particles_blend", [f"variable.size*0.33*(1-0.35*{AGE})", f"variable.size*0.5*(1-0.2*{AGE})"], flip(32, 48, 8),
            motion={"linear_acceleration": [0, 1.2, 0]})
    # pillars `size` blocks tall, centred where they are spawned: they shoot up, stand, and thin away
    for pid, tex, mat in (("bw:el_geyser", "bw_el_geyser", "particles_blend"), ("bw:el_firepillar", "bw_el_firepillar", "particles_blend")):
        upright(pid, tex, mat, [f"variable.size*0.19*(1-0.4*math.pow({AGE},3))", f"variable.size*0.5*math.clamp({AGE}*7, 0.1, 1)"], flip(48, 128, 6))
    # bolts `size` blocks long, centred where they are spawned; six different shapes flicker through their short life
    upright("bw:el_bolt", "bw_el_bolt", "particles_add", ["variable.size*0.125", "variable.size*0.5"], flip(32, 128, 6), life=0.26)
    upright("bw:el_greatbolt", "bw_el_greatbolt", "particles_add", ["variable.size*0.19", "variable.size*0.5"], flip(48, 128, 6), life=0.34)
    # ice `size` blocks tall. Spawn it AT ground level: it grows out of the ground, stands for `life` seconds, and melts away
    upright("bw:el_shard", "bw_el_shard", "particles_blend", [f"variable.size*0.25*{grow}", f"variable.size*{grow}"], {"texture_width": 32, "texture_height": 128, "uv": [0, 0], "uv_size": [32, 128]})
    upright("bw:el_glacier", "bw_el_glacier", "particles_blend", [f"variable.size*0.5*{grow}", f"variable.size*{grow}"], {"texture_width": 64, "texture_height": 128, "uv": [0, 0], "uv_size": [64, 128]})
    burst(12, "math.random(2.5,6)", [0, -13, 0], 1.2, "math.random(0.35,0.7)", 0.11, "bw_el_drop")                    # spray, falling back
    burst(7, "math.random(0.3,1.2)", [0, 2.6, 0], 1.5, "math.random(0.5,1.0)", 0.1, "bw_el_bubble", radius=0.6)      # bubbles, rising
    burst(16, "math.random(1,3.5)", [0, -1.8, 0], 2.2, "math.random(0.6,1.3)", 0.1, "bw_el_snow", radius=0.4)        # snow, drifting down
    burst(22, "math.random(3,8)", [0, -14, 0], 1.0, "math.random(0.4,0.9)", 0.14, "bw_el_chip")                      # ice bursting apart
    burst(14, "math.random(0.5,2.5)", [0, 5, 0], 1.2, "math.random(0.5,1.1)", 0.1, "bw_el_ash", radius=0.7)          # sparks carried up
    burst(12, "math.random(2,6)", [0, 0, 0], 4.0, "math.random(0.12,0.3)", 0.2, "bw_el_static", material="particles_add", radius=0.5)   # crackling static
