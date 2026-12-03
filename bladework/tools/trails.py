"""Epic Fight-style sword trails - a trial on one move (sword.c1), built two ways to compare in game.

Both start from the same thing: the real path of the blade. The player's attack animations are key poses on our own
rig (anims.py, rig.py), so at build time we can sample where the blade's base and tip are at any moment of a move.

  A  (runtime particles)  the samples go into the script as a table (BP/scripts/trails_data.js). Each tick of the
     swing the script lays fine streak lines (bw:trail_line) along the way the blade moved since the last sample, at
     several points from base to tip - a fan of brushed strands where the blade passed.
  B  (baked model)        the samples become a curved strip mesh (poly_mesh) - the very surface the blade swept - in an
     entity (bw:trail_c1). At the move's start the script sets it down at the player, facing as they face; a texture
     window slides along it with the swing (render controller uv_anim, query.life_time), so it is drawn out behind the
     blade with a bright head and a frayed, fading tail, then wiped away.

Coordinates: rig space has +x to the player's right and -z forward (Bedrock models face north, -z), in 1/16 block.
The table is in blocks as (right, up, forward). Model space is Bedrock's: +x to the model's left, so x = -right.
"""
import json, math, os, re
import numpy as np
from PIL import Image
import anims as A
from rig import fk, point

BASE, TIP = (-6, 15, -3), (-6, 15, -19)            # on the held item (rightItem): the blade from just past the hand to its point
MOVE, T0, T1, HZ = "sword.c1", 0.05, 0.40, 60       # the move, the stretch of it that cuts, samples a second


def samples(name=MOVE, t0=T0, t1=T1, hz=HZ):
    out = []
    for i in range(int(round((t1 - t0) * hz)) + 1):
        t = t0 + i / hz; m = fk(A.to_rig(A.sample(name, t)))
        b, p = point(m, "rightItem", BASE) / 16, point(m, "rightItem", TIP) / 16
        out.append([round(b[0], 3), round(b[1], 3), round(-b[2], 3), round(p[0], 3), round(p[1], 3), round(-p[2], 3)])   # (right, up, forward)
    return out


def line_texture():
    """bw:trail_line: one brushed strand, 64x8 - a white core, cyan about it, frayed ends."""
    W, H = 64, 8; img = np.zeros((H, W, 4)); yy, xx = np.mgrid[0:H, 0:W].astype(float)
    d = np.abs(yy - 3.5) / 3.5; along = np.minimum(xx / 10, (W - 1 - xx) / 22).clip(0, 1)
    rng = np.random.default_rng(4).random((H, W))
    a = (d < 0.95) & (rng < along * 1.15)
    img[a, :3] = (64, 224, 255); img[a & (d < 0.55), :3] = (170, 238, 255); img[a & (d < 0.25), :3] = (255, 255, 255)
    img[a, 3] = 255
    return Image.fromarray(img.astype(np.uint8), "RGBA")


def strip_texture():
    """bw:trail_c1's texture, 256x32: across (u) the time window - a bright head at u=0.5, the body behind it to the
    left, fraying out (dithered) toward u=0.18, clear on both sides; down (v) from the tip (v=0) to the base (v=1) -
    white strands at the tip, cyan, blue toward the base, thin black threads, all running along the sweep."""
    W, H = 256, 32; img = np.zeros((H, W, 4)); yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u = xx / W; v = yy / H
    body = (u <= 0.5) & (u >= 0.18)
    keep = np.clip((u - 0.18) / 0.14, 0, 1) * np.clip((0.5 - u) / 0.015 + 0.6, 0, 1)
    rng = np.random.default_rng(9).random((H, W))
    strand = np.sin(v * 41 + np.sin(u * 37) * 0.6) * 0.5 + 0.5                     # (strands along the sweep)
    a = body & (rng < keep) & (strand > 0.18 + 0.5 * v * v)
    col = np.where((v < 0.3)[..., None], np.array((255, 255, 255)), np.where((v < 0.55)[..., None], np.array((170, 238, 255)),
          np.where((v < 0.8)[..., None], np.array((64, 224, 255)), np.array((30, 110, 255)))))
    img[a, :3] = col[a]; img[a, 3] = 255
    thread = a & ((np.abs(v - 0.42) < 0.02) | (np.abs(v - 0.68) < 0.02)); img[thread, :3] = (10, 14, 34)
    head = (u > 0.47) & (u <= 0.5) & (v < 0.9); img[head, :3] = (255, 255, 255); img[head, 3] = 255
    return Image.fromarray(img.astype(np.uint8), "RGBA")


def strip_geometry(S):
    """The swept surface as one poly_mesh: a quad between each pair of neighbouring samples (base and tip edges),
    both faces. u runs along the sweep 0..0.5 (the reveal window slides over it), v from tip (0) to base (1)."""
    pos, uvs, polys = [], [], []
    n = len(S)
    for i, (bx, by, bz, tx, ty, tz) in enumerate(S):
        s = i / (n - 1) * 0.5
        pos += [[-bx * 16, by * 16, -bz * 16], [-tx * 16, ty * 16, -tz * 16]]           # (model space: x = -right, z = -forward)
        uvs += [[s, 0.0], [s, 1.0]]                                                    # (normalised; v measured up from the bottom: the tip row is v=1)
    for i in range(n - 1):
        b0, t0, b1, t1 = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        polys.append([[b0, 0, b0], [t0, 0, t0], [t1, 0, t1], [b1, 0, b1]])
        polys.append([[b1, 1, b1], [t1, 1, t1], [t0, 1, t0], [b0, 1, b0]])            # (and the other face)
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.trail_c1", "texture_width": 256, "texture_height": 32,
                        "visible_bounds_width": 6, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1.5, 0]},
        "bones": [{"name": "root", "pivot": [0, 0, 0], "poly_mesh": {
            "normalized_uvs": True, "positions": pos, "normals": [[0, 1, 0], [0, -1, 0]], "uvs": uvs, "polys": polys}}]}]}


SWING_S = T1 - T0


def write(rp, bp, blockbench=None, particle=None):
    S = samples()
    # A: the table for the script
    with open(os.path.join(bp, "scripts", "trails_data.js"), "w") as fh:
        fh.write("// Generated by tools/trails.py: the blade's base and tip, (right, up, forward) in blocks from the player's feet,\n")
        fh.write(f"// sampled {HZ} times a second from {T0}s to {T1}s into the move's animation.\n")
        fh.write("export const TRAILS = " + json.dumps({MOVE: {"hz": HZ, "t0": T0, "s": S}}) + ";\n")
    os.makedirs(os.path.join(rp, "textures", "particle"), exist_ok=True)
    line_texture().save(os.path.join(rp, "textures", "particle", "bw_trail_line.png"))
    json.dump({"format_version": "1.10.0", "particle_effect": {
        "description": {"identifier": "bw:trail_line", "basic_render_parameters": {"material": "particles_alpha", "texture": "textures/particle/bw_trail_line"}},
        "components": {
            "minecraft:emitter_rate_instant": {"num_particles": 1}, "minecraft:emitter_lifetime_once": {"active_time": 0.05},
            "minecraft:emitter_shape_point": {}, "minecraft:particle_initial_speed": 0, "minecraft:particle_motion_dynamic": {},
            "minecraft:particle_lifetime_expression": {"max_lifetime": "variable.life"},
            "minecraft:particle_appearance_billboard": {
                "size": ["variable.size * 0.5", "variable.size * 0.06 * (1 - variable.particle_age / variable.particle_lifetime)"],
                "facing_camera_mode": "lookat_direction", "direction": {"mode": "custom", "custom_direction": ["variable.dx", "variable.dy", "variable.dz"]},
                "uv": {"texture_width": 64, "texture_height": 8, "uv": [0, 0], "uv_size": [64, 8]}},
            "minecraft:particle_appearance_tinting": {"color": [1, 1, 1, 1]}}}},
        open(os.path.join(rp, "particles", "trail_line.particle.json"), "w"), indent=1)
    # B: the baked strip
    geo = strip_geometry(S); tex = strip_texture()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_trail_c1.geo.json"), "w"), indent=1)
    tex.save(os.path.join(rp, "textures", "entity", "bw_trail_c1.png"))
    json.dump({"format_version": "1.8.0", "render_controllers": {"controller.render.bw.trail_c1": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        "uv_anim": {"offset": [f"0.5 - 0.5 * math.clamp((query.life_time - 0.05) / {SWING_S:.3f}, 0, 1.35)", 0], "scale": [1, 1]}}}},
        open(os.path.join(rp, "render_controllers", "bw_trail_c1.render_controllers.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:trail_c1", "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/bw_trail_c1"}, "geometry": {"default": "geometry.bw.trail_c1"},
        "render_controllers": ["controller.render.bw.trail_c1"]}}}, open(os.path.join(rp, "entity", "bw_trail_c1.entity.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:trail_c1", "is_spawnable": False, "is_summonable": True, "is_experimental": False},
        "component_groups": {"bw:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["inanimate", "bw_effect"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:health": {"value": 1000, "max": 1000},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0}, "minecraft:fire_immune": {},
            "minecraft:timer": {"time": 2, "looping": False, "time_down_event": {"event": "bw:despawn"}}},
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "trail_c1.json"), "w"), indent=1)
    if blockbench:
        json.dump(geo, open(os.path.join(blockbench, "trail_c1.geo.json"), "w"), indent=1); tex.save(os.path.join(blockbench, "bw_trail_c1.png"))
    return S
