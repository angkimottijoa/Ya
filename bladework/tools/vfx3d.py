"""Water effects built as Blockbench models instead of flat sprites, so they stand in the world in three dimensions.

bw:azure_flood - the Azure Dragon Palace's last blow: the flood spreading from where the dragon's head struck.
    a ring of torn white foam lying on the ground, and round it a ring of upright walls of breaking water, each facing
    outward. The script grows it: bw:r is the ring's radius in blocks, bw:h the walls' height (they rear up, then
    crash down as it spreads). Drawn with the same pictures as the flat effects (tools/waterstyle.py).

The model, its texture and its animation are written into the resource pack, and a copy of the model and texture is
put into blockbench/ for opening and editing in Blockbench (File > Open Model: azure_flood.geo.json).
"""
import json, math, os, shutil
import numpy as np
from PIL import Image
import waterstyle

WALLS = 20                      # upright walls round the ring
TEX_W, TEX_H = 256, 192         # atlas: the wall (128x128) on the left, the ground ring (128x128) on the right, the foam skirt (128x64) below


def texture():
    wall = waterstyle.wall_frames()[:, 128 * 3:128 * 4]                          # the wall at its tallest
    ring = waterstyle.flood_frames()[:, 256 * 3:256 * 4]                         # the ring of foam, well spread
    ring = np.array(Image.fromarray(np.clip(ring, 0, 255).astype(np.uint8), "RGBA").resize((128, 128), Image.NEAREST)).astype(float)
    atlas = np.zeros((TEX_H, TEX_W, 4)); atlas[:128, :128] = wall; atlas[:128, 128:] = ring; atlas[128:, :128] = waterstyle.skirt(); atlas[128:, 128:] = waterstyle.skirt(seed=3)
    return Image.fromarray(np.clip(atlas, 0, 255).astype(np.uint8), "RGBA")


def geometry():
    """One block = 16 units. Radius 1 block before scaling; the walls are 1 block tall before scaling."""
    bones = [{"name": "root", "pivot": [0, 0, 0]},
             {"name": "ground", "parent": "root", "pivot": [0, 0, 0],
              "cubes": [{"origin": [-21, 0.05, -21], "size": [42, 0, 42],                    # (its foam lies at the walls' feet)
                         "uv": {"up": {"uv": [256, 128], "uv_size": [-128, -128]}, "down": {"uv": [128, 0], "uv_size": [128, 128]}}}]},
             {"name": "walls", "parent": "root", "pivot": [0, 0, 0]}]
    w = 2 * math.pi * 16 / WALLS * 1.25                                           # (each a little wider than its share: no gaps)
    for i in range(WALLS):
        ang = 360 * i / WALLS
        bones.append({"name": f"w{i}", "parent": "walls", "pivot": [0, 0, 0], "rotation": [0, ang, 0],
                      "cubes": [{"origin": [-w / 2, 0, 15.5], "size": [w, 16, 0],
                                 "uv": {"south": {"uv": [0, 0], "uv_size": [128, 128]}, "north": {"uv": [128, 0], "uv_size": [-128, 128]}}}]})
    bones.append({"name": "skirt", "parent": "root", "pivot": [0, 0, 0]})
    FOLDS = WALLS * 2; ws = 2 * math.pi * 17 / FOLDS * 1.5
    for i in range(FOLDS):                                                       # folded like paper: each card tipped out at its own angle, edges overlapping
        ang = 360 * (i + 0.5) / FOLDS; tilt = (38 if i % 2 else 62) + 8 * math.sin(i * 1.7); twist = 14 if i % 2 else -14
        bones.append({"name": f"k{i}", "parent": "skirt", "pivot": [0, 0, 0], "rotation": [0, ang, 0]})
        bones.append({"name": f"f{i}", "parent": f"k{i}", "pivot": [0, 0, 16.5], "rotation": [tilt, twist, 0],
                      "cubes": [{"origin": [-ws / 2, 0, 16.5], "size": [ws, 9, 0],
                                 "uv": {"south": {"uv": [0 if i % 2 else 128, 128], "uv_size": [128, 64]}, "north": {"uv": [128 if i % 2 else 256, 128], "uv_size": [-128, 64]}}}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_flood", "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 32, "visible_bounds_height": 8, "visible_bounds_offset": [0, 2, 0]},
        "bones": bones}]}


def animation():
    return {"format_version": "1.8.0", "animations": {"animation.bw.azure_flood.grow": {"loop": True, "bones": {
        "root": {"scale": ["query.property('bw:r')", 1, "query.property('bw:r')"]},
        "walls": {"scale": [1, "query.property('bw:h')", 1]},
        "skirt": {"scale": [1, "0.6 + query.property('bw:h') * 0.5", 1]}}}}}


def write(rp, bp, blockbench=None):
    os.makedirs(os.path.join(rp, "models", "entity"), exist_ok=True); os.makedirs(os.path.join(rp, "textures", "entity"), exist_ok=True)
    geo = geometry(); tex = texture()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_azure_flood.geo.json"), "w"), indent=1)
    tex.save(os.path.join(rp, "textures", "entity", "bw_azure_flood.png"))
    json.dump(animation(), open(os.path.join(rp, "animations", "bw_azure_flood.animation.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:azure_flood", "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/bw_azure_flood"}, "geometry": {"default": "geometry.bw.azure_flood"},
        "animations": {"grow": "animation.bw.azure_flood.grow"}, "scripts": {"animate": ["grow"]},
        "render_controllers": ["controller.render.bw.water_dragon"]}}}, open(os.path.join(rp, "entity", "bw_azure_flood.entity.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:azure_flood", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"bw:r": {"type": "float", "range": [0.05, 24.0], "default": 0.5, "client_sync": True},
                                       "bw:h": {"type": "float", "range": [0.0, 8.0], "default": 0.0, "client_sync": True}}},
        "component_groups": {"bw:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["inanimate", "bw_effect"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:health": {"value": 1000, "max": 1000},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0}, "minecraft:fire_immune": {},
            "minecraft:timer": {"time": 3, "looping": False, "time_down_event": {"event": "bw:despawn"}}},
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "azure_flood.json"), "w"), indent=1)
    if blockbench:
        os.makedirs(blockbench, exist_ok=True)
        json.dump(geo, open(os.path.join(blockbench, "azure_flood.geo.json"), "w"), indent=1)
        tex.save(os.path.join(blockbench, "bw_azure_flood.png"))


# ----------------------------------------------------------------------------------------------------------------------
# bw:azure_river - one length (two blocks) of the stream the Azure Dragon's charge leaves behind it: two strands of water
# twisted round each other in a helix, one twist every four and a half blocks, turning as it flows. The script lays one
# along the wielder's path every other tick, pointed the way they ran, and sets bw:phase so each length carries on the
# twist of the one before; bw:fade shrinks it away.
SEG_LEN, HELIX_R, PITCH, PARTS = 32, 11, 72, 16          # (units of 1/16 block: two blocks long, radius 0.7, a twist every 4.5 blocks)


def river_texture():
    """Atlas 176x128: the braid painted along its length upright (48x128) for the lying card, and lengthwise (128x48)
    for the standing one."""
    b = waterstyle.braid(); b2 = waterstyle.braid(seed=5)
    tex = np.zeros((128, 176, 4))
    tex[:, :48] = np.array(Image.fromarray(np.clip(b, 0, 255).astype(np.uint8), "RGBA").transpose(Image.ROTATE_90)).astype(float)
    tex[:48, 48:176] = b2
    return Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8), "RGBA")


def river_geometry():
    """Two flat cards crossed along the path (one lying, one standing), two blocks long: the stream as a painting in space."""
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "twist", "parent": "root", "pivot": [0, 14, 0],
              "cubes": [{"origin": [-12, 14, -SEG_LEN / 2 - 1], "size": [24, 0, SEG_LEN + 2],
                         "uv": {"up": {"uv": [0, 0], "uv_size": [48, 128]}, "down": {"uv": [0, 128], "uv_size": [48, -128]}}},
                        {"origin": [0, 2, -SEG_LEN / 2 - 1], "size": [0, 24, SEG_LEN + 2],
                         "uv": {"east": {"uv": [48, 0], "uv_size": [128, 48]}, "west": {"uv": [176, 0], "uv_size": [-128, 48]}}}]}]
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_river", "texture_width": 176, "texture_height": 128,
                        "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones}]}


def river_animation():
    return {"format_version": "1.8.0", "animations": {"animation.bw.azure_river.flow": {"loop": True, "bones": {
        "twist": {"rotation": [0, 0, "query.property('bw:phase') * 0.25 + math.sin(query.anim_time * 300) * 18"]},
        "root": {"scale": ["query.property('bw:fade')", "query.property('bw:fade')", 1]}}}}}


def write_river(rp, bp, blockbench=None):
    geo = river_geometry(); tex = river_texture()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_azure_river.geo.json"), "w"), indent=1)
    tex.save(os.path.join(rp, "textures", "entity", "bw_azure_river.png"))
    json.dump(river_animation(), open(os.path.join(rp, "animations", "bw_azure_river.animation.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:azure_river", "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/bw_azure_river"}, "geometry": {"default": "geometry.bw.azure_river"},
        "animations": {"flow": "animation.bw.azure_river.flow"}, "scripts": {"animate": ["flow"]},
        "render_controllers": ["controller.render.bw.water_dragon"]}}}, open(os.path.join(rp, "entity", "bw_azure_river.entity.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:azure_river", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"bw:phase": {"type": "float", "range": [-100000.0, 100000.0], "default": 0.0, "client_sync": True},
                                       "bw:fade": {"type": "float", "range": [0.0, 2.0], "default": 1.0, "client_sync": True}}},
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
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "azure_river.json"), "w"), indent=1)
    if blockbench:
        json.dump(geo, open(os.path.join(blockbench, "azure_river.geo.json"), "w"), indent=1)
        tex.save(os.path.join(blockbench, "bw_azure_river.png"))
