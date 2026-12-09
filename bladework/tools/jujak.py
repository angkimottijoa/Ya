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
  bw:jujak_ghost  the Ghost Afterimage (below): the body frozen in the blow, burning, dissolving side to side.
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
    ghost(rp, bp)
    fire_river(rp, bp)
    for f in ("bw_jj_puff.png", "bw_jj_feather.png"):
        f = os.path.join(tx, f)
        if os.path.exists(f): os.remove(f)


# ---- the Ghost Afterimage -----------------------------------------------------------------------------------------------
# A frozen copy of the wielder's body in the pose of the blow (geometry.bw.player held at the striking moment of an
# attack animation), burning with tongues of flame rising over it, solid; it holds a
# moment, then dissolves from one side to the other behind a white-hot burning edge. The dissolve is baked: FRAMES
# copies of the texture, each texel gone once the front passes its place on the body (its x across the body in the
# rest pose, a little of its height, and noise), in two directions (from the body's +x side, or its -x side). The script
# picks the frame each tick (bw:f = direction * FRAMES + frame) and removes the ghost when it is gone.
POSES = [("ember.c1", 0.12), ("ember.c3", 0.16), ("ember.graze", 0.22), ("ember.c2", 0.14), ("dagger.f1", 0.08), ("dagger.f2", 0.08),
         ("dagger.f3", 0.1), ("ember.counter", 0.14), ("dagger.air", 0.2)]
FRAMES = 11                     # (frame 0 whole, the last gone; one a tick)
GHOST_PAL = np.array([[150, 22, 4], [235, 72, 14], [255, 132, 30], [255, 202, 72], [255, 246, 196]], float)   # (the Ember Dagger's fire)


def _texel_map(geo_path):
    """For every texel of the player texture: (x, y) on the body in the rest pose (model px), and whether it is on an
    outer layer (the inflated overlays) and on a face's border."""
    geo = json.load(open(geo_path))["minecraft:geometry"][0]
    X = np.full((64, 64), np.nan); Y = np.full((64, 64), np.nan); outer = np.zeros((64, 64), bool); border = np.zeros((64, 64), bool)
    for b in geo["bones"]:
        for c in b.get("cubes", []):
            (x0, y0, z0), (w, h, d), (u0, v0) = c["origin"], c["size"], c["uv"]
            infl = bool(c.get("inflate"))
            # box UV: top, bottom; then the strip: right (-x), front (+z), left (+x), back (-z)
            faces = [((u0 + d, v0, w, d), lambda uu, vv: (x0 + uu, y0 + h)), ((u0 + d + w, v0, w, d), lambda uu, vv: (x0 + uu, y0)),
                     ((u0, v0 + d, d, h), lambda uu, vv: (x0, y0 + h - vv)), ((u0 + d, v0 + d, w, h), lambda uu, vv: (x0 + uu, y0 + h - vv)),
                     ((u0 + d + w, v0 + d, d, h), lambda uu, vv: (x0 + w, y0 + h - vv)), ((u0 + 2 * d + w, v0 + d, w, h), lambda uu, vv: (x0 + w - uu, y0 + h - vv))]
            for (fu, fv, fw, fh), at in faces:
                for j in range(fh):
                    for i in range(fw):
                        u, v = fu + i, fv + j
                        if not (0 <= u < 64 and 0 <= v < 64): continue
                        x, y = at(i + 0.5, j + 0.5)
                        X[v, u], Y[v, u] = x, y; outer[v, u] = infl
                        border[v, u] = i in (0, fw - 1) or j in (0, fh - 1)
    return X, Y, outer, border


def _vnoise(rng, x, y, cell=1.0):
    """Smooth value noise at body coordinates (x, y), wrapping."""
    g = rng.random((40, 40)); x = x / cell; y = y / cell
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - x0, y - y0
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    at = lambda i, j: g[(j % 40), (i % 40)]
    return (at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx) * (1 - fy) + (at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx) * fy


def ghost_textures(geo_path, out_dir):
    """The body of fire: tongues of flame rising over it (value noise stretched upward, scrolling up a little every
    frame so it burns), white-gold at the hottest, a darker rim of red where it is thin, nearly opaque; and the dissolve:
    a white-hot edge, behind it a char of deep red, then nothing."""
    rng = np.random.default_rng(5)
    X, Y, outer, border = _texel_map(geo_path)
    used = ~np.isnan(X)
    xs, ys = np.nan_to_num(X) + 20, np.nan_to_num(Y)
    xn = (np.nan_to_num(X) + 8) / 16; yn = ys / 32
    grain = rng.random((64, 64))
    for dr in (0, 1):
        s = (1 - xn if dr == 0 else xn) * 0.62 + (1 - yn) * 0.1 + grain * 0.38          # 0 goes first (speckled: it breaks up ahead of the front)
        s = (s - s[used].min()) / (s[used].max() - s[used].min())
        for k in range(FRAMES):
            up = k * 1.6                                                                  # (the flames rise as it goes)
            f1 = _vnoise(np.random.default_rng(1), xs * 0.5, (ys - up) * 0.18); f2 = _vnoise(np.random.default_rng(2), xs * 1.1, (ys - up * 1.5) * 0.4)
            heat = np.clip(0.15 + 0.55 * f1 + 0.35 * f2 + 0.2 * border - 0.12 * outer, 0, 1)
            idx = np.clip(heat * 3.999, 0, 3.999); lo = np.floor(idx).astype(int); fr = (idx - lo)[..., None]
            rgb = GHOST_PAL[lo] * (1 - fr) + GHOST_PAL[lo + 1] * fr
            alpha = np.where(outer, np.where(f2 > 0.55, 255, 0), 255).astype(float)    # (solid; the overlays: licks of flame round it)
            alpha[~used] = 0
            p = -0.12 + 1.24 * k / (FRAMES - 1)                                       # the burning front
            out = np.zeros((64, 64, 4)); out[..., :3] = rgb; out[..., 3] = alpha
            char = (s >= p) & (s < p + 0.05); edge = (s >= p + 0.05) & (s < p + 0.14)
            out[edge, :3] = GHOST_PAL[4]; out[edge & used, 3] = 255
            out[char, :3] = GHOST_PAL[0]; out[char & used, 3] = 255
            out[s < p, 3] = 0
            Image.fromarray(out.astype(np.uint8), "RGBA").save(os.path.join(out_dir, f"bw_jj_ghost_{dr}_{k}.png"))


def ghost(rp, bp):
    ghost_textures(os.path.join(rp, "models", "entity", "bw_player.geo.json"), os.path.join(rp, "textures", "entity"))
    old = os.path.join(rp, "textures", "entity", "bw_jujak_ghost.png")
    if os.path.exists(old): os.remove(old)
    src = json.load(open(os.path.join(rp, "animations", "bladework.animation.json")))["animations"]
    anims = {}
    for k, (name, at) in enumerate(POSES):
        a = dict(src["animation.bw." + name]); a["loop"] = True; a["anim_time_update"] = str(at)       # (held at the blow)
        anims[f"animation.bw.jujak_ghost.p{k}"] = a
        b = dict(src["animation.bw." + name]); b["loop"] = "hold_on_last_frame"; b.pop("anim_time_update", None)   # (an echo: it strikes)
        anims[f"animation.bw.jujak_ghost.a{k}"] = b
    anims["animation.bw.jujak_ghost.face"] = {"loop": True, "bones": {"root": {"rotation": [0, "query.property('bw:yaw') - query.body_y_rotation", 0]}}}
    json.dump({"format_version": "1.8.0", "animations": anims}, open(os.path.join(rp, "animations", "bw_jujak_ghost.animation.json"), "w"))
    n = 2 * FRAMES
    json.dump({"format_version": "1.8.0", "render_controllers": {"controller.render.bw.jujak_ghost": {
        "arrays": {"textures": {"Array.frames": [f"Texture.f{k}" for k in range(n)]}},
        "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
        "textures": ["Array.frames[query.property('bw:f')]"], "ignore_lighting": True}}},
        open(os.path.join(rp, "render_controllers", "bw_jujak_ghost.render_controllers.json"), "w"), indent=1)
    animate = ["face"] + [{f"p{k}": f"query.property('bw:pose') == {k} && !query.property('bw:live')"} for k in range(len(POSES))] \
        + [{f"a{k}": f"query.property('bw:pose') == {k} && query.property('bw:live')"} for k in range(len(POSES))]
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:jujak_ghost", "materials": {"default": "entity_alphatest"},
        "textures": {f"f{dr * FRAMES + k}": f"textures/entity/bw_jj_ghost_{dr}_{k}" for dr in (0, 1) for k in range(FRAMES)},
        "geometry": {"default": "geometry.bw.player"},
        "animations": dict({"face": "animation.bw.jujak_ghost.face"}, **{f"p{k}": f"animation.bw.jujak_ghost.p{k}" for k in range(len(POSES))},
                           **{f"a{k}": f"animation.bw.jujak_ghost.a{k}" for k in range(len(POSES))}),
        "scripts": {"animate": animate}, "render_controllers": ["controller.render.bw.jujak_ghost"]}}},
        open(os.path.join(rp, "entity", "bw_jujak_ghost.entity.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:jujak_ghost", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"bw:pose": {"type": "int", "range": [0, len(POSES) - 1], "default": 0, "client_sync": True},
                                       "bw:live": {"type": "bool", "default": False, "client_sync": True},
                                       "bw:yaw": {"type": "float", "range": [-720.0, 720.0], "default": 0.0, "client_sync": True},
                                       "bw:f": {"type": "int", "range": [0, n - 1], "default": 0, "client_sync": True}}},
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
            "minecraft:timer": {"time": 2.0, "looping": False, "time_down_event": {"event": "bw:despawn"}}},   # (a backstop: the script removes it)
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "jujak_ghost.json"), "w"), indent=1)


# ----------------------------------------------------------------------------------------------------------------------
# bw:jujak_river - the Vermilion Bird's stream of fire: the Azure Dragon's twisted stream (tools/vfx3d.py, bw:azure_river:
# the same model, its links turned by bw:phase, pitched, stretched by bw:len and bw:wid) painted over in the Ember
# Dagger's fire - its white strands white-hot, its blues flame, its navy underside char.
FIRE_OF = {(11, 42, 90): (120, 16, 4), (127, 224, 255): (255, 150, 40), (255, 255, 255): (255, 236, 150),
           (30, 110, 255): (230, 60, 10), (64, 224, 255): (255, 120, 25), (11, 31, 79): (90, 12, 3),
           (4, 6, 16): (34, 6, 2), (170, 238, 255): (255, 196, 80), (26, 70, 210): (200, 40, 8)}


def fire_river(rp, bp):
    from PIL import Image
    src = np.array(Image.open(os.path.join(rp, "textures", "entity", "bw_azure_river.png")).convert("RGBA"))
    out = src.copy(); rgb = src[..., :3].astype(int)
    ramp = np.array(sorted(FIRE_OF.values(), key=lambda c: sum(c)), float)          # (any colour not in the table: by its lightness)
    k = np.clip((rgb @ np.array([0.2, 0.5, 0.3])) / 255 * (len(ramp) - 1), 0, len(ramp) - 1)
    lo = np.floor(k).astype(int); hi = np.minimum(lo + 1, len(ramp) - 1); t = (k - lo)[..., None]
    out[..., :3] = (ramp[lo] * (1 - t) + ramp[hi] * t).astype(np.uint8)
    for w, f in FIRE_OF.items():
        out[(rgb == w).all(-1), :3] = f
    Image.fromarray(out, "RGBA").save(os.path.join(rp, "textures", "entity", "bw_jujak_river.png"))
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:jujak_river", "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/bw_jujak_river"}, "geometry": {"default": "geometry.bw.azure_river"},
        "animations": {"flow": "animation.bw.azure_river.flow"}, "scripts": {"animate": ["flow"]},
        "render_controllers": ["controller.render.bw.azure_river"]}}}, open(os.path.join(rp, "entity", "bw_jujak_river.entity.json"), "w"), indent=1)
    e = json.load(open(os.path.join(bp, "entities", "azure_river.json")))
    e["minecraft:entity"]["description"]["identifier"] = "bw:jujak_river"
    json.dump(e, open(os.path.join(bp, "entities", "jujak_river.json"), "w"), indent=1)
