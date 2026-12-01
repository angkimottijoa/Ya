"""Hand-painted (well, code-painted) pixel-art sprites and particle definitions for the elemental weapons:
water (a curling wave crest, droplets, bubbles), fire (a flickering flame), lightning (a jagged bolt) and ice (a crystal
spike that grows out of the ground, snowflakes). Unlike the tinted slash effects these carry their own colours.
Only particle features already used elsewhere in this pack are relied on, plus the `lookat_y` (upright) billboard."""
import math, os, random
from PIL import Image

AGE = "variable.particle_age/variable.particle_lifetime"

def _save(img, folder, name):
    os.makedirs(folder, exist_ok=True); img.save(os.path.join(folder, name + ".png"))

def wave(folder):
    """4 frames, 32x20 each: a wave seen from the side, its crest curling further over in each frame."""
    W, H, N = 32, 20, 4
    img = Image.new("RGBA", (W * N, H), (0, 0, 0, 0)); rnd = random.Random(3)
    for f in range(N):
        for x in range(W):
            u = x / (W - 1)
            top = H - 3 - int((H - 6) * math.sin(math.pi * u) ** 0.7 * (0.85 + 0.15 * math.sin(f * 1.6 + u * 5)))
            for y in range(top, H):
                d = (y - top) / max(1, H - top)
                c = (232, 250, 255) if d < 0.12 else (120, 214, 250) if d < 0.38 else (48, 150, 228) if d < 0.72 else (22, 86, 176)
                if d < 0.3 and rnd.random() < 0.3: c = (255, 255, 255)                      # foam flecks
                img.putpixel((f * W + x, y), c + (255 if d < 0.85 else 190,))
            # the lip of the crest hangs forward
            lip = 2 + f
            if 0.35 < u < 0.8:
                for k in range(lip):
                    xx, yy = x + 1 + k, top + 1 + k // 2
                    if xx < W and yy < H and img.getpixel((f * W + xx, yy))[3] == 0: img.putpixel((f * W + xx, yy), (240, 252, 255, 255))
        for _ in range(5 + f * 2):                                                           # spray above the crest
            x, y = rnd.randrange(4, W - 4), rnd.randrange(0, 6)
            if img.getpixel((f * W + x, y))[3] == 0: img.putpixel((f * W + x, y), (220, 246, 255, 230))
    _save(img, folder, "bw_el_wave")

def flame(folder):
    """6 frames, 16x24 each: a tongue of flame, white-hot at the heart, licking from side to side."""
    W, H, N = 16, 24, 6
    img = Image.new("RGBA", (W * N, H), (0, 0, 0, 0))
    for f in range(N):
        ph = f * math.tau / N
        for y in range(H):
            v = 1 - y / (H - 1)                                    # 0 at the base, 1 at the tip
            half = (0.5 + 5.6 * math.sin(math.pi * min(1, v * 1.25 + 0.12)) ** 0.9) * (1 - 0.55 * v)
            cx = 7.5 + math.sin(ph + v * 4.2) * (0.4 + 2.4 * v)
            for x in range(W):
                d = abs(x - cx) / max(0.6, half)
                if d > 1: continue
                heat = (1 - d) * (1 - 0.55 * v)
                c = (255, 252, 214) if heat > 0.62 else (255, 214, 72) if heat > 0.4 else (255, 132, 28) if heat > 0.2 else (214, 44, 18)
                img.putpixel((f * W + x, y), c + (255,))
        for k in range(3):                                         # a few sparks breaking away
            x, y = int(7.5 + math.sin(ph * 2 + k * 2.1) * 5), (k * 5 + f * 3) % 9
            if img.getpixel((f * W + x, y))[3] == 0: img.putpixel((f * W + x, y), (255, 190, 60, 255))
    _save(img, folder, "bw_el_flame")

def bolt(folder):
    """4 frames, 16x64 each: a different jagged bolt in each, with a short fork; white core, pale electric fringe."""
    W, H, N = 16, 64, 4
    img = Image.new("RGBA", (W * N, H), (0, 0, 0, 0))
    for f in range(N):
        rnd = random.Random(11 + f); x = 8.0; path = []
        for y in range(H):
            if y % 5 == 0: step = rnd.choice([-1.6, -1.0, 1.0, 1.6])
            x = min(12.5, max(3.5, x + step * 0.55 + (rnd.random() - 0.5) * 0.5)); path.append(x)
        def put(px, py, c):
            if 0 <= px < W and 0 <= py < H:
                old = img.getpixel((f * W + px, py))
                if old[3] < c[3]: img.putpixel((f * W + px, py), c)
        for y, bx in enumerate(path):
            ix = int(round(bx))
            put(ix - 2, y, (120, 190, 255, 120)); put(ix + 2, y, (120, 190, 255, 120))
            put(ix - 1, y, (255, 246, 150, 255)); put(ix + 1, y, (255, 246, 150, 255)); put(ix, y, (255, 255, 255, 255))
        y0 = rnd.randrange(14, 34); bx = path[y0]; d = rnd.choice([-1, 1])                   # the fork
        for k in range(14):
            bx += d * 0.5; put(int(round(bx)), y0 + k, (255, 250, 190, 255)); put(int(round(bx)) + d, y0 + k, (130, 200, 255, 130))
    _save(img, folder, "bw_el_bolt")

def shard(folder):
    """16x64: a faceted ice crystal in the TOP half only (the particle is centred on the ground, so only this half shows)."""
    W, H = 16, 64
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for y in range(32):
        v = y / 31
        half = 0.6 + (5.6 * (v / 0.7) if v < 0.7 else 5.6 - 2.4 * ((v - 0.7) / 0.3))
        for x in range(W):
            dx = x - 7.5
            if abs(dx) > half: continue
            edge = abs(dx) > half - 1
            c = (36, 84, 150) if edge else (238, 250, 255) if -half * 0.55 < dx < -half * 0.3 else (176, 226, 255) if dx < 0 else (104, 170, 232)
            if not edge and abs(dx) < 0.6: c = (70, 128, 200)                                 # the ridge between the two faces
            if not edge and (x + y * 2) % 13 == 0: c = (255, 255, 255)                        # glints
            img.putpixel((x, y), c + (255,))
    _save(img, folder, "bw_el_shard")

def small(folder):
    """8x8 sprites: a droplet, a bubble and a snowflake."""
    drop = ["...b....", "...b....", "..bcb...", "..bwcb..", ".bwccb..", ".bcccb..", "..bbb...", "........"]
    bubble = ["..bbbb..", ".b....b.", "b.w....b", "b.w....b", "b......b", "b......b", ".b....b.", "..bbbb.."]
    snow = ["...w....", ".w.w.w..", "..www...", "wwwwwww.", "..www...", ".w.w.w..", "...w....", "........"]
    pal = {"b": (40, 120, 210, 255), "c": (110, 205, 250, 255), "w": (255, 255, 255, 255), ".": (0, 0, 0, 0)}
    for name, rows, over in (("bw_el_drop", drop, {}), ("bw_el_bubble", bubble, {"b": (150, 220, 255, 220)}), ("bw_el_snow", snow, {"w": (236, 248, 255, 255)})):
        img = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        for y, row in enumerate(rows):
            for x, ch in enumerate(row): img.putpixel((x, y), over.get(ch, pal[ch]))
        _save(img, folder, name)

def build(rp, particle):
    """Paints the sprites and writes the particles through the build script's own `particle(id, components, tex, material)`."""
    folder = os.path.join(rp, "textures", "particle")
    wave(folder); flame(folder); bolt(folder); shard(folder); small(folder)
    one = {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
           "minecraft:emitter_shape_point": {}, "minecraft:particle_initial_speed": 0}
    late = f"math.clamp((1-{AGE})*3.5, 0, 1)"                    # fully visible, then gone over the last third
    def flip(w, h, n): return {"texture_width": w * n, "texture_height": h, "flipbook": {
        "base_UV": [0, 0], "size_UV": [w, h], "step_UV": [w, 0], "max_frame": n, "stretch_to_lifetime": True}}
    def burst(n, speed, accel, drag, life, size, tex, material="particles_blend", radius=0.25):
        particle("bw:" + tex[3:], {
            "minecraft:emitter_rate_instant": {"num_particles": n}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_sphere": {"radius": radius, "direction": "outwards"},
            "minecraft:particle_lifetime_expression": {"max_lifetime": life}, "minecraft:particle_initial_speed": speed,
            "minecraft:particle_motion_dynamic": {"linear_acceleration": accel, "linear_drag_coefficient": drag},
            "minecraft:particle_appearance_billboard": {"size": [size, size], "facing_camera_mode": "lookat_xyz",
                                                        "uv": {"texture_width": 8, "texture_height": 8, "uv": [0, 0], "uv_size": [8, 8]}},
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}, tex=tex, material=material)
    # the wave crest: an upright sprite as wide as `size` blocks; it swells as it comes and sinks as it goes
    particle("bw:el_wave", dict(one, **{
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.5},
        "minecraft:particle_appearance_billboard": {"size": ["variable.size*0.5", f"variable.size*0.3*math.sin({AGE}*160+20)"], "facing_camera_mode": "lookat_y",
                                                    "uv": flip(32, 20, 4)},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}), tex="bw_el_wave", material="particles_blend")
    # a flame `size` blocks tall that lives for `life` seconds and drifts upward
    particle("bw:el_flame", dict(one, **{
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 1.4, 0]},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size*0.33*(1-0.5*{AGE})", f"variable.size*0.5*(1-0.3*{AGE})"], "facing_camera_mode": "lookat_y",
                                                    "uv": flip(16, 24, 6)},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}), tex="bw_el_flame", material="particles_add")
    # a bolt `size` blocks long, centred where it is spawned; four different shapes flicker through its short life
    particle("bw:el_bolt", dict(one, **{
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": 0.24},
        "minecraft:particle_appearance_billboard": {"size": ["variable.size*0.125", "variable.size*0.5"], "facing_camera_mode": "lookat_y", "uv": flip(16, 64, 4)},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}), tex="bw_el_bolt", material="particles_add")
    # an ice spike `size` blocks tall. Spawn it AT ground level: the sprite's lower half is empty, so it is seen to grow
    # out of the ground, stand for `life` seconds, and melt away
    grow = f"math.clamp({AGE}*9, 0, 1)"
    particle("bw:el_shard", dict(one, **{
        "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size*0.25*{grow}", f"variable.size*{grow}"], "facing_camera_mode": "lookat_y",
                                                    "uv": {"texture_width": 16, "texture_height": 64, "uv": [0, 0], "uv_size": [16, 64]}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, late]}}), tex="bw_el_shard", material="particles_blend")
    burst(12, "math.random(2.5,6)", [0, -13, 0], 1.2, "math.random(0.35,0.7)", 0.08, "bw_el_drop")           # spray, falling back
    burst(7, "math.random(0.3,1.2)", [0, 2.6, 0], 1.5, "math.random(0.5,1.0)", 0.07, "bw_el_bubble", radius=0.6)   # bubbles, rising
    burst(16, "math.random(1,3.5)", [0, -1.8, 0], 2.2, "math.random(0.6,1.3)", 0.07, "bw_el_snow", radius=0.4)     # snow, drifting down
    return ["bw:el_wave", "bw:el_flame", "bw:el_bolt", "bw:el_shard", "bw:el_drop", "bw:el_bubble", "bw:el_snow"]
