"""The Vermilion Bird's art (주작): a blur of blinks round the foe, each leaving a burning afterimage of the blow behind
it, then the air fills with red haze and the bird cuts through it as lines of light, too fast to see.

Writes:
  bw:jujak_ghost   the afterimage: the player's own body (geometry.bw.player) in fire, frozen at the instant of a blow
                   (copies of the ember/dagger attack animations held at their striking moment), flaring and gone in 0.5 s
  bw:jj_haze       a slow, soft puff of red smoke
  bw:jj_line       a long thin line of red light, drawn out end to end in a blink, then thinning away
  bw:jj_feather    a burning feather shed off the bird, spinning down
"""
import json, os
import numpy as np
from PIL import Image

# the afterimage's poses: an attack animation, and the moment of it the image is frozen at (s)
POSES = [("ember.c1", 0.12), ("ember.c3", 0.16), ("ember.c4", 0.16), ("ember.c5", 0.3), ("dagger.f1", 0.08), ("dagger.f2", 0.08),
         ("dagger.f3", 0.1), ("ember.c2", 0.12)]
LIFE = 0.5


def ghost_texture(path):
    """A body of fire: white-hot at the heart of every face, yellow, then orange at the edges, torn by streaks of motion."""
    rng = np.random.default_rng(7); n = 64
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    # each 4x4 cell of the skin is near the middle of some face; streaks run sideways (the way the body moved)
    heat = 0.62 + 0.38 * rng.random((n, 1)) ** 0.5                                    # (per-row streaks)
    heat = heat * (0.85 + 0.15 * np.sin(xx * 0.9 + rng.random((n, 1)) * 6))
    heat = np.clip(heat + 0.25 * (rng.random((n, n)) < 0.05), 0, 1)
    pal = np.array([[255, 110, 30], [255, 170, 50], [255, 220, 120], [255, 248, 220]], float)
    idx = np.clip(heat * 3, 0, 2.999); lo = np.floor(idx).astype(int); fr = (idx - lo)[..., None]
    rgb = pal[lo] * (1 - fr) + pal[lo + 1] * fr
    out = np.zeros((n, n, 4), np.uint8); out[..., :3] = rgb; out[..., 3] = 255
    Image.fromarray(out, "RGBA").save(path)


def soft_puff(path, n=32, seed=3):
    rng = np.random.default_rng(seed); yy, xx = np.mgrid[0:n, 0:n]; c = (n - 1) / 2
    r = np.hypot(xx - c, yy - c) / c; th = np.arctan2(yy - c, xx - c)
    edge = 0.78 + 0.12 * np.sin(th * 5 + rng.random() * 6) + 0.08 * np.sin(th * 9 + rng.random() * 6)
    a = np.clip((edge - r) / 0.45, 0, 1) ** 1.3 * (0.75 + 0.25 * rng.random((n, n)))
    out = np.zeros((n, n, 4), np.uint8); out[..., :3] = 255; out[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(path)


def feather(path):
    n = 16; img = np.zeros((n, n, 4), np.uint8)
    for y in range(n):
        w = int(round(3.2 * np.sin(np.pi * (y + 0.5) / n) ** 0.8))
        for x in range(8 - w, 8 + w):
            img[y, x] = (255, 255, 255, 255 if abs(x - 7.5) > 0.6 else 200)
    Image.fromarray(img, "RGBA").save(path)


FADE = "1-variable.particle_age/variable.particle_lifetime"
AGE = "variable.particle_age/variable.particle_lifetime"
ONE = {"minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
       "minecraft:emitter_shape_point": {}}


def _particle(rp, pid, comps, tex, material):
    json.dump({"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": pid, "basic_render_parameters": {"material": material, "texture": "textures/particle/" + tex}},
        "components": comps}}, open(os.path.join(rp, "particles", pid.split(":")[1] + ".particle.json"), "w"), indent=1)


def particles(rp):
    tx = os.path.join(rp, "textures", "particle")
    soft_puff(os.path.join(tx, "bw_jj_puff.png")); feather(os.path.join(tx, "bw_jj_feather.png"))
    _particle(rp, "bw:jj_haze", dict(ONE, **{   # red smoke: swells in, hangs, thins away; drifts a little
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_initial_speed": 0.25, "minecraft:particle_initial_spin": {"rotation": "math.random(0,360)", "rotation_rate": "math.random(-12,12)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, 0.08, 0], "linear_drag_coefficient": 0.6},
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size*(0.7+0.5*{AGE})"] * 2, "facing_camera_mode": "rotate_xyz",
            "uv": {"texture_width": 32, "texture_height": 32, "uv": [0, 0], "uv_size": [32, 32]}},
        "minecraft:particle_appearance_tinting": {"color": ["variable.color.r", "variable.color.g", "variable.color.b",
            f"variable.color.a*math.clamp({AGE}*7,0,1)*math.clamp(({FADE})*2.2,0,1)"]}}), "bw_jj_puff", "particles_blend")
    _particle(rp, "bw:jj_line", dict(ONE, **{   # a line of light: drawn end to end in 0.05 s, held, thinning away
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {},
        "minecraft:particle_appearance_billboard": {"size": [f"variable.size*math.clamp(variable.particle_age/0.05,0.05,1)",
                                                             f"variable.width*math.pow({FADE},0.6)+0.01"],
            "facing_camera_mode": "lookat_direction", "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]},
            "uv": {"texture_width": 8, "texture_height": 64, "uv": [0, 0], "uv_size": [8, 64]}},
        "minecraft:particle_appearance_tinting": {"color": ["variable.color.r", "variable.color.g", "variable.color.b", f"math.clamp(({FADE})*1.6,0,1)"]}}),
        "bw_line", "particles_add")
    _particle(rp, "bw:jj_feather", dict(ONE, **{   # a burning feather: thrown out, spinning, slowed by the air, drifting down
        "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
        "minecraft:particle_initial_speed": "variable.speed",
        "minecraft:emitter_shape_point": {"direction": ["variable.dx", "variable.dy", "variable.dz"]},
        "minecraft:particle_initial_spin": {"rotation": "math.random(0,360)", "rotation_rate": "math.random(-400,400)"},
        "minecraft:particle_motion_dynamic": {"linear_acceleration": [0, -2.2, 0], "linear_drag_coefficient": 3.2},
        "minecraft:particle_appearance_billboard": {"size": ["variable.size*0.45", "variable.size"], "facing_camera_mode": "rotate_xyz",
            "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]}},
        "minecraft:particle_appearance_tinting": {"color": {"interpolant": AGE,
            "gradient": {"0.0": "#FFFFF0C0", "0.25": "#FFFFA030", "0.7": "#E0E03010", "1.0": "#00401008"}}}}), "bw_jj_feather", "particles_add")


def write(rp, bp):
    particles(rp)
    ghost_texture(os.path.join(rp, "textures", "entity", "bw_jujak_ghost.png"))
    src = json.load(open(os.path.join(rp, "animations", "bladework.animation.json")))["animations"]
    anims = {}
    for k, (name, at) in enumerate(POSES):
        a = dict(src["animation.bw." + name]); a["loop"] = True; a["anim_time_update"] = str(at)       # (held at the blow)
        anims[f"animation.bw.jujak_ghost.p{k}"] = a
    anims["animation.bw.jujak_ghost.flare"] = {"loop": "hold_on_last_frame", "animation_length": LIFE, "bones": {
        "root": {"scale": {"0.0": [1.12, 1.12, 1.12], "0.08": [1.0, 1.0, 1.0], f"{LIFE * 0.6}": [0.96, 0.98, 0.96], f"{LIFE}": [0.2, 1.08, 0.2]}}}}
    anims["animation.bw.jujak_ghost.face"] = {"loop": True, "bones": {"root": {"rotation": [0, "query.property('bw:yaw') - query.body_y_rotation", 0]}}}
    json.dump({"format_version": "1.8.0", "animations": anims}, open(os.path.join(rp, "animations", "bw_jujak_ghost.animation.json"), "w"))
    animate = ["face", "flare"] + [{f"p{k}": f"query.property('bw:pose') == {k}"} for k in range(len(POSES))]
    json.dump({"format_version": "1.8.0", "render_controllers": {"controller.render.bw.jujak_ghost": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], "ignore_lighting": True}}},
        open(os.path.join(rp, "render_controllers", "bw_jujak_ghost.render_controllers.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:jujak_ghost", "materials": {"default": "entity_emissive"},
        "textures": {"default": "textures/entity/bw_jujak_ghost"}, "geometry": {"default": "geometry.bw.player"},
        "animations": dict({"flare": "animation.bw.jujak_ghost.flare", "face": "animation.bw.jujak_ghost.face"}, **{f"p{k}": f"animation.bw.jujak_ghost.p{k}" for k in range(len(POSES))}),
        "scripts": {"animate": animate}, "render_controllers": ["controller.render.bw.jujak_ghost"]}}},
        open(os.path.join(rp, "entity", "bw_jujak_ghost.entity.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:jujak_ghost", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"bw:pose": {"type": "int", "range": [0, len(POSES) - 1], "default": 0, "client_sync": True},
                                       "bw:yaw": {"type": "float", "range": [-720.0, 720.0], "default": 0.0, "client_sync": True}}},
        "component_groups": {"bw:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["inanimate", "bw_effect"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:health": {"value": 1000, "max": 1000},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:breathable": {"breathes_air": True, "breathes_water": True, "breathes_lava": True, "breathes_solids": True, "suffocate_time": -1, "total_supply": 9999},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0}, "minecraft:fire_immune": {},
            "minecraft:timer": {"time": LIFE, "looping": False, "time_down_event": {"event": "bw:despawn"}}},
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "jujak_ghost.json"), "w"), indent=1)
    return len(POSES)
