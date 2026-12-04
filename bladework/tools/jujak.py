"""The Vermilion Bird's art (주작), as particles only - the design is tools/jujakfx.py (previewed in previews/jujak_fx.png).

The look is anime cel fire: every flame a tongue of flat colour, a crimson rim, a vermilion body and a small yellow heart,
hard-edged (alpha-tested, no glow), dropping its heart and then its body as it burns out.

Writes:
  bw:jj_flame   flames of cel fire spread over a segment or a quad: emitted at the given point, each particle placed at
                o + a*r1 + b*r2 (its own randoms, by parametric motion), thrown off along (vx, vy, vz) slowing in the air,
                rising. The script lays them over the faces of a Minecraft body (the afterimage), along the feathers of
                the bird's wings, round a ring...
  bw:jj_cut     a cut of cel fire: a long thin diamond, crimson rim, vermilion body, a thin white-hot heart, drawn out in a
                blink along (dx, dy, dz), held, and gone.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw

RIM, BODY, HEART, WHITE = (176, 24, 0), (255, 58, 16), (255, 214, 92), (255, 248, 215)
AGE = "variable.particle_age/variable.particle_lifetime"


def tongue_sheet(path, n=16, k=8):
    """Three frames of a flame tongue (full / no heart / a last rim), in two rows: yellow heart, white-hot heart."""
    big = n * k; img = Image.new("RGBA", (3 * big, 2 * big), (0, 0, 0, 0)); d = ImageDraw.Draw(img)

    def tongue(ox, oy, sc, fill):
        cx, cy, r = ox + big / 2, oy + big * 0.68, big * 0.3 * sc
        pts = [(cx + math.cos(a) * r, cy + math.sin(a) * r) for a in np.linspace(0, math.pi, 12)]
        pts += [(cx - r * 0.95, cy - r * 0.9), (cx - r * 0.25, cy - r * 1.6), (cx + r * 0.05, cy - r * 2.55 * (0.8 + 0.2 * sc)),
                (cx + r * 0.55, cy - r * 1.45), (cx + r * 0.95, cy - r * 0.6)]
        d.polygon(pts, fill=fill)
    for row, heart in enumerate((HEART, WHITE)):
        oy = row * big
        for frame, bands in enumerate(([(1.0, RIM), (0.68, BODY), (0.28, heart)], [(0.85, RIM), (0.5, BODY)], [(0.55, RIM)])):
            for sc, col in bands: tongue(frame * big, oy, sc, col + (255,))
    img.resize((3 * n, 2 * n), Image.NEAREST).save(path)


def blade(path, w=16, h=64):
    """The cut: a long diamond, the length running down the texture (as bw_line's), in flat cel bands."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y in range(h):
        half = (w / 2) * math.sin(math.pi * (y + 0.5) / h) ** 0.7
        for x in range(w):
            dx = abs(x + 0.5 - w / 2)
            if dx > half: continue
            col = WHITE if dx < half * 0.22 else BODY if dx < half * 0.7 else RIM
            img.putpixel((x, y), col + (255,))
    img.save(path)


def _particle(rp, pid, comps, tex):
    json.dump({"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": pid, "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/" + tex}},
        "components": comps}}, open(os.path.join(rp, "particles", pid.split(":")[1] + ".particle.json"), "w"), indent=1)


# where a flame is: o + a*r1 + b*r2, then thrown along v (+ a jitter j round it), slowed by drag 3, rising
S = "((1-math.exp(-3*variable.particle_age))/3)"
POS = [f"variable.a{c}*variable.particle_random_1+variable.b{c}*variable.particle_random_2+(variable.v{c}+variable.j*{jit})*{S}{up}"
       for c, jit, up in (("x", "math.cos(variable.particle_random_3*360)", ""),
                          ("y", "(variable.particle_random_4-0.3)", "+0.5*variable.rise*variable.particle_age*variable.particle_age"),
                          ("z", "math.sin(variable.particle_random_3*360)", ""))]


def write(rp, bp):
    tx = os.path.join(rp, "textures", "particle")
    tongue_sheet(os.path.join(tx, "bw_jj_tongue.png")); blade(os.path.join(tx, "bw_jj_blade.png"))
    for stale in ("jj_haze", "jj_line", "jj_feather"):                      # (the old art's, gone)
        p = os.path.join(rp, "particles", stale + ".particle.json")
        if os.path.exists(p): os.remove(p)
    _particle(rp, "bw:jj_flame", {
        "minecraft:emitter_rate_instant": {"num_particles": "variable.n"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life*(0.8+0.4*variable.particle_random_4)"},
        "minecraft:particle_motion_parametric": {"relative_position": POS},
        "minecraft:particle_appearance_billboard": {
            "size": [f"variable.size*(0.6+0.8*variable.particle_random_2)*(1-0.55*{AGE})"] * 2, "facing_camera_mode": "lookat_y",
            "uv": {"texture_width": 48, "texture_height": 32, "flipbook": {
                "base_UV": [0, "variable.hot*16"], "size_UV": [16, 16], "step_UV": [16, 0], "max_frame": 3, "stretch_to_lifetime": True}}}}, "bw_jj_tongue")
    _particle(rp, "bw:jj_cut", {
        "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {}, "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_appearance_billboard": {
            "size": ["variable.len*math.clamp(variable.particle_age/0.05,0.05,1)", f"variable.width*(1-0.6*{AGE})"],
            "facing_camera_mode": "lookat_direction", "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]},
            "uv": {"texture_width": 16, "texture_height": 64, "uv": [0, 0], "uv_size": [16, 64]}},
        "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, f"{AGE}<0.75"]}}, "bw_jj_blade")
    # the old afterimage entity's files go
    for p in (("animations", "bw_jujak_ghost.animation.json"), ("entity", "bw_jujak_ghost.entity.json"),
              ("render_controllers", "bw_jujak_ghost.render_controllers.json"), ("textures", "entity", "bw_jujak_ghost.png")):
        f = os.path.join(rp, *p)
        if os.path.exists(f): os.remove(f)
    f = os.path.join(bp, "entities", "jujak_ghost.json")
    if os.path.exists(f): os.remove(f)
    for f in ("bw_jj_puff.png", "bw_jj_feather.png"):
        f = os.path.join(tx, f)
        if os.path.exists(f): os.remove(f)
