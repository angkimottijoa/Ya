"""The Vermilion Bird's art (주작), as particles only - the design is tools/jujakfx.py (previewed in previews/jujak_fx.png).

The look is the Ember Dagger's own fire (tools/elemfx.py): pixel flames, white-hot at the heart, gold, orange, a dark red
rim, licking and flickering (its bw_el_flame frames), and its flakes of ember (bw_el_f_ember0).

Writes:
  bw:jj_flame   flames spread over a segment or a quad: emitted at the given point, each particle placed at
                o + a*r1 + b*r2 (its own randoms, by parametric motion). Each holds still until its moment comes,
                d0 + da*r1 + db*r2 - so a quad can crumble away from one edge to the other - then is thrown off along
                (vx, vy, vz), slowing in the air, rising, shrinking and charring. The script lays them over the faces of
                a Minecraft body (the afterimage), along the feathers of the bird's wings, round a ring...
  bw:jj_flake   the same, flakes of ember: what the afterimage crumbles into, scattering.
  bw:jj_cut     a cut of fire: a long thin diamond in the Ember Dagger's colours, a white-hot heart, drawn out in a
                blink along (dx, dy, dz), held, and gone.
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw

RIM, BODY, HEART, WHITE = (150, 22, 4), (255, 112, 20), (255, 212, 80), (255, 250, 225)   # (the Ember Dagger's)
AGE = "variable.particle_age/variable.particle_lifetime"


def blade(path, w=16, h=64):
    """The cut: a long diamond, the length running down the texture (as bw_line's), in flat cel bands."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for y in range(h):
        half = (w / 2) * math.sin(math.pi * (y + 0.5) / h) ** 0.7
        for x in range(w):
            dx = abs(x + 0.5 - w / 2)
            if dx > half: continue
            col = WHITE if dx < half * 0.2 else HEART if dx < half * 0.45 else BODY if dx < half * 0.75 else RIM
            img.putpixel((x, y), col + (255,))
    img.save(path)


def _particle(rp, pid, comps, tex, material="particles_alpha"):
    json.dump({"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": pid, "basic_render_parameters": {"material": material, "texture": "textures/particle/" + tex}},
        "components": comps}}, open(os.path.join(rp, "particles", pid.split(":")[1] + ".particle.json"), "w"), indent=1)


# where a flame is: o + a*r1 + b*r2, held there till its moment D, then thrown along v (+ a jitter j round it), slowed
# by drag 3, rising
D = "(variable.d0+variable.da*variable.particle_random_1+variable.db*variable.particle_random_2)"
T = f"math.max(0,variable.particle_age-{D})"
C = f"math.clamp({T}/variable.life,0,1)"                                   # how far it has burnt, once it goes
S = f"((1-math.exp(-3*{T}))/3)"
POS = [f"variable.a{c}*variable.particle_random_1+variable.b{c}*variable.particle_random_2+(variable.v{c}+variable.j*{jit})*{S}{up}"
       for c, jit, up in (("x", "math.cos(variable.particle_random_3*360)", ""),
                          ("y", "(variable.particle_random_4-0.3)", f"+0.5*variable.rise*{T}*{T}"),
                          ("z", "math.sin(variable.particle_random_3*360)", ""))]


def write(rp, bp):
    tx = os.path.join(rp, "textures", "particle")
    blade(os.path.join(tx, "bw_jj_blade.png"))
    if os.path.exists(os.path.join(tx, "bw_jj_tongue.png")): os.remove(os.path.join(tx, "bw_jj_tongue.png"))
    for stale in ("jj_haze", "jj_line", "jj_feather"):                      # (the old art's, gone)
        p = os.path.join(rp, "particles", stale + ".particle.json")
        if os.path.exists(p): os.remove(p)
    common = {
        "minecraft:emitter_rate_instant": {"num_particles": "variable.n"},
        "minecraft:emitter_lifetime_once": {"active_time": 0.05},
        "minecraft:emitter_shape_point": {},
        "minecraft:particle_lifetime_expression": {"max_lifetime": f"{D}+variable.life*(0.8+0.4*variable.particle_random_4)"},
        "minecraft:particle_motion_parametric": {"relative_position": POS},
        "minecraft:particle_appearance_tinting": {"color": [f"1-0.45*math.pow({C},1.5)", f"1-0.78*math.pow({C},1.5)", f"1-0.88*math.pow({C},1.5)",
                                                           f"math.clamp((1-{C})*3,0,1)"]}}
    grow = f"(1-0.55*{C})*(0.7+0.6*variable.particle_random_2)"
    _particle(rp, "bw:jj_flame", dict(common, **{                          # the Ember Dagger's flame, flickering through its 8 frames
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size*0.33*{grow}", f"variable.size*0.5*{grow}"], "facing_camera_mode": "lookat_y",
            "uv": {"texture_width": 256, "texture_height": 48, "flipbook": {
                "base_UV": [0, 0], "size_UV": [32, 48], "step_UV": [32, 0], "frames_per_second": 14, "max_frame": 8, "loop": True}}}}), "bw_el_flame", "particles_blend")
    _particle(rp, "bw:jj_flake", dict(common, **{                          # its flakes of ember: one of six, spinning
        "minecraft:particle_initial_spin": {"rotation": "math.random(0,360)", "rotation_rate": "math.random(-300,300)"},
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size*{grow}"] * 2, "facing_camera_mode": "lookat_xyz",
            "uv": {"texture_width": 96, "texture_height": 16, "uv": ["math.floor(variable.particle_random_3*6)*16", 0], "uv_size": [16, 16]}}}), "bw_el_f_ember0", "particles_blend")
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
