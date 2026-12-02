"""Water effects built as Blockbench models instead of flat sprites, so they stand in the world in three dimensions.

bw:azure_flood - the Azure Dragon Palace's last blow: the flood spreading from where the dragon's head struck.
    a ring of torn white foam lying on the ground, and round its edge a skirt of white foam thrown up and folded out like
    paper. The script grows it: bw:r is the ring's radius in blocks, bw:h how high the skirt is thrown (up, then down
    as it spreads). Drawn with the same pictures as the flat effects (tools/waterstyle.py).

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
              "cubes": [{"origin": [-21, 0.05, -21], "size": [42, 0.1, 42],                    # (its foam lies at the walls' feet)
                         "uv": {"up": {"uv": [256, 128], "uv_size": [-128, -128]}, "down": {"uv": [128, 0], "uv_size": [128, 128]}}}]},
             ]
    bones.append({"name": "skirt", "parent": "root", "pivot": [0, 0, 0]})
    FOLDS = WALLS * 2; ws = 2 * math.pi * 17 / FOLDS * 1.5
    for i in range(FOLDS):                                                       # folded like paper: each card tipped out at its own angle, edges overlapping
        ang = 360 * (i + 0.5) / FOLDS; tilt = (38 if i % 2 else 62) + 8 * math.sin(i * 1.7); twist = 14 if i % 2 else -14
        bones.append({"name": f"k{i}", "parent": "skirt", "pivot": [0, 0, 0], "rotation": [0, ang, 0]})
        bones.append({"name": f"f{i}", "parent": f"k{i}", "pivot": [0, 0, 16.5], "rotation": [tilt, twist, 0],
                      "cubes": [{"origin": [-ws / 2, 0, 16.45], "size": [ws, 9, 0.1],
                                 "uv": {"south": {"uv": [0 if i % 2 else 128, 128], "uv_size": [128, 64]}, "north": {"uv": [128 if i % 2 else 256, 128], "uv_size": [-128, 64]}}}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_flood", "texture_width": TEX_W, "texture_height": TEX_H,
                        "visible_bounds_width": 32, "visible_bounds_height": 8, "visible_bounds_offset": [0, 2, 0]},
        "bones": bones}]}


def animation():
    return {"format_version": "1.8.0", "animations": {"animation.bw.azure_flood.grow": {"loop": True, "bones": {
        "root": {"scale": ["query.property('bw:r')", 1, "query.property('bw:r')"]},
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
    """The band's painting (the brushed strands of the cut), 48x320 per side: top side left, underside (navy) right."""
    top = waterstyle.band_streak(); bot = top.copy(); a_ = bot[..., 3] > 0
    bot[a_, :3] = (11, 42, 90); bot[a_ & ~(np.roll(a_, 3, 1) & np.roll(a_, -3, 1)), :3] = (127, 224, 255)
    tex = np.zeros((320, 96, 4)); tex[:, :48] = top; tex[:, 48:] = bot
    return Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8), "RGBA")


def river_geometry():
    """One link of the stream: a flat piece of the band one block long (scaled to the span it covers, bw:len), 1.6
    wide (bw:wid), turned about its length (bw:phase) and pitched (bw:pitch). The script lays one each tick from where
    the last one ended along the wielder's path, so the band grows behind them as they run."""
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "orient", "parent": "root", "pivot": [0, 0, 0],
              "cubes": [{"origin": [-13, -0.05, -8], "size": [26, 0.1, 16],
                         "uv": {"up": {"uv": [0, 0], "uv_size": [48, 16]}, "down": {"uv": [48, 0], "uv_size": [48, 16]}}}]}]
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_river", "texture_width": 96, "texture_height": 320,
                        "visible_bounds_width": 4, "visible_bounds_height": 4, "visible_bounds_offset": [0, 0, 0]},
        "bones": bones}]}


def river_animation():
    return {"format_version": "1.8.0", "animations": {"animation.bw.azure_river.flow": {"loop": True, "bones": {
        "orient": {"rotation": ["query.property('bw:pitch')", 0, "query.property('bw:phase')"],
                   "scale": ["query.property('bw:wid')", 1, "query.property('bw:len')"]}}}}}


def river_controller():
    """Each link shows its own stretch of the painting (bw:v), so the links read as one band painted end to end."""
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.bw.azure_river": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        "uv_anim": {"offset": [0, "query.property('bw:v')"], "scale": [1, 1]}}}}


def write_river(rp, bp, blockbench=None):
    geo = river_geometry(); tex = river_texture()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_azure_river.geo.json"), "w"), indent=1)
    tex.save(os.path.join(rp, "textures", "entity", "bw_azure_river.png"))
    json.dump(river_animation(), open(os.path.join(rp, "animations", "bw_azure_river.animation.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:azure_river", "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/bw_azure_river"}, "geometry": {"default": "geometry.bw.azure_river"},
        "animations": {"flow": "animation.bw.azure_river.flow"}, "scripts": {"animate": ["flow"]},
        "render_controllers": ["controller.render.bw.azure_river"]}}}, open(os.path.join(rp, "entity", "bw_azure_river.entity.json"), "w"), indent=1)
    json.dump(river_controller(), open(os.path.join(rp, "render_controllers", "bw_azure_river.render_controllers.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:azure_river", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"bw:phase": {"type": "float", "range": [-100000.0, 100000.0], "default": 0.0, "client_sync": True},
                                       "bw:pitch": {"type": "float", "range": [-90.0, 90.0], "default": 0.0, "client_sync": True},
                                       "bw:len": {"type": "float", "range": [0.0, 8.0], "default": 1.0, "client_sync": True},
                                       "bw:wid": {"type": "float", "range": [0.0, 2.0], "default": 1.0, "client_sync": True},
                                       "bw:v": {"type": "float", "range": [0.0, 1.0], "default": 0.0, "client_sync": True},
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


# ----------------------------------------------------------------------------------------------------------------------
# bw:azure_stream - the Azure Dragon's charge as one continuous ribbon of water trailing from the wielder: a single flat
# band 1.3 blocks wide and 8 long, built as a chain of 32 short links (each the child of the one before, like a spine),
# every link turned a little about the band's length so the whole band twists round once along it, the twist rolling
# down it as it flows. The script keeps it at the wielder's back, pointed the way they run, and sets bw:bend (degrees per
# link) so the trailing band follows the curve of the path they have run - a river bending behind them.
LINKS, LINK_LEN, BAND_W, TWIST = 80, 4.0, 30.0, 360.0       # (80 links of a quarter block: 20 blocks; nearly 2 wide; two half-turns along it)


def stream_texture():
    """64x256: the band's top side (32x256) and its underside (32x256, darker), seamless along its length."""
    top = waterstyle.band_streak(); bot = top.copy(); a_ = bot[..., 3] > 0              # (painted as the brushed strands of the cut)
    bot[a_, :3] = (11, 42, 90); edge = a_ & ~(np.roll(a_, 3, 1) & np.roll(a_, -3, 1)); bot[edge, :3] = (127, 224, 255)     # (the underside: solid navy with a pale rim, so each flip reads)
    bot[a_ & ~(np.roll(a_, 1, 1) & np.roll(a_, -1, 1)), :3] = (4, 6, 16)
    tex = np.zeros((320, 96, 4)); tex[:, :48] = top; tex[:, 48:] = bot
    return Image.fromarray(np.clip(tex, 0, 255).astype(np.uint8), "RGBA")


def taper(i):
    v = i / (LINKS - 1)
    return max(0.08, min(1, v / 0.12, (1 - v) / 0.13)) ** 0.7                              # (to a point at both ends, over two and a half blocks)


def stream_geometry():
    bones = [{"name": "root", "pivot": [0, 16, 0]}, {"name": "spin", "parent": "root", "pivot": [0, 16, 0]}]
    vstep = 320 / LINKS
    for i in range(LINKS):
        z0 = -i * LINK_LEN; w = BAND_W * taper(i)
        bones.append({"name": f"l{i}", "parent": "spin" if i == 0 else f"l{i - 1}", "pivot": [0, 16, z0], "rotation": [0, 0, TWIST / LINKS],
                      "cubes": [{"origin": [-w / 2, 15.95, z0 - LINK_LEN - 0.15], "size": [w, 0.1, LINK_LEN + 0.3],
                                 "uv": {"up": {"uv": [0, i * vstep], "uv_size": [48, vstep]}, "down": {"uv": [48, i * vstep], "uv_size": [48, vstep]}}}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_stream", "texture_width": 96, "texture_height": 320,
                        "visible_bounds_width": 48, "visible_bounds_height": 10, "visible_bounds_offset": [0, 1, -10]},
        "bones": bones}]}


def stream_animation():
    bones = {"root": {"scale": ["query.property('bw:fade')", "query.property('bw:fade')", 1]}}
    for i in range(1, LINKS):                                                      # each link bends on the last (the path's curve) and curls a little, slowly
        bones[f"l{i}"] = {"rotation": [f"math.sin(query.anim_time * 140 - {i * 7}) * 1.2", f"query.property('bw:bend') + math.sin(query.anim_time * 110 - {i * 5}) * 0.6", 0]}   # (it rolls up and over and down as it flows)
    return {"format_version": "1.8.0", "animations": {"animation.bw.azure_stream.flow": {"loop": True, "bones": bones}}}


def stream_controller():
    """Its own render controller: the band's painting scrolls down it toward the tail, faster than the wielder runs."""
    return {"format_version": "1.8.0", "render_controllers": {"controller.render.bw.azure_stream": {
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"],
        }}}


def write_stream(rp, bp, blockbench=None):
    geo = stream_geometry(); tex = stream_texture()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_azure_stream.geo.json"), "w"), indent=1)
    tex.save(os.path.join(rp, "textures", "entity", "bw_azure_stream.png"))
    json.dump(stream_animation(), open(os.path.join(rp, "animations", "bw_azure_stream.animation.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:azure_stream", "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/bw_azure_stream"}, "geometry": {"default": "geometry.bw.azure_stream"},
        "animations": {"flow": "animation.bw.azure_stream.flow"}, "scripts": {"animate": ["flow"]},
        "render_controllers": ["controller.render.bw.azure_stream"]}}}, open(os.path.join(rp, "entity", "bw_azure_stream.entity.json"), "w"), indent=1)
    os.makedirs(os.path.join(rp, "render_controllers"), exist_ok=True)
    json.dump(stream_controller(), open(os.path.join(rp, "render_controllers", "bw_azure_stream.render_controllers.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:azure_stream", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"bw:bend": {"type": "float", "range": [-30.0, 30.0], "default": 0.0, "client_sync": True},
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
            "minecraft:timer": {"time": 8, "looping": False, "time_down_event": {"event": "bw:despawn"}}},
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "azure_stream.json"), "w"), indent=1)
    if blockbench:
        json.dump(geo, open(os.path.join(blockbench, "azure_stream.geo.json"), "w"), indent=1)
        tex.save(os.path.join(blockbench, "bw_azure_stream.png"))
