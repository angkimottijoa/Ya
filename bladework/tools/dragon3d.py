"""The water dragon as a 2.5D entity model, made from the pack author's own picture
(tools/vendor/user_water_dragon_full.png: the whole dragon, facing left, on a dark ground).

"2.5D": the picture stays flat, like a paper cut-out seen from the side, but
  - it is cut along its length into SEGMENTS, each on a bone of its own, chained head to tail, so the body can bend
    and ripple (see the swim animation) instead of sliding about as one stiff card;
  - its foam and spray are lifted off the body onto two extra layers, one a little to each side, so that from any
    angle but dead side-on the white stands out in front of the blue and shifts against it as the view moves.

Writes a Bedrock geometry (open it in Blockbench with File > Open Model), its texture and its animation.
In model space the dragon faces north (-z), snout at the origin, body trailing away to +z; one block = 16 units.

    python3 tools/dragon3d.py out.png      # a preview of the model, bent as in the swim animation, from the side and from an angle
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "vendor", "user_water_dragon_full.png")
LENGTH = 14.0            # blocks from snout to tail
SEGMENTS = 16
LAYER = 1.4              # how far (model units) the foam layers stand off the body, each side
TEX_W = 1024

def cutout():
    """The picture without its ground: RGBA, cropped to the dragon, at half size (its 'pixels' are several pixels wide)."""
    a = np.asarray(Image.open(SRC).convert("RGB")).astype(int)
    ground = np.median(a[:8].reshape(-1, 3), axis=0)
    near = np.sqrt(((a - ground) ** 2).sum(axis=2)) < 36               # the ground's colour, wherever it shows (through gaps too)
    ys, xs = np.where(~near)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    rgba = np.dstack([a, np.where(near, 0, 255)]).astype(np.uint8)[y0:y1, x0:x1]
    w = TEX_W - 24; h = int(round(rgba.shape[0] * w / rgba.shape[1]))
    small = np.asarray(Image.fromarray(rgba, "RGBA").resize((w, h), Image.NEAREST)).copy()
    small[..., 3] = np.where(small[..., 3] > 127, 255, 0)
    return small

def build():
    """Returns (texture image, geometry dict, animation dict, segments) - segments for the preview."""
    art = cutout(); H, W = art.shape[:2]; solid = art[..., 3] > 0
    foam = solid & (art[..., :3].min(axis=2) > 150)                     # the white of it: foam, spray, the light on the crests
    foam_img = art.copy(); foam_img[~foam, 3] = 0
    tex = np.zeros((2 * H + 8, TEX_W, 4), np.uint8); tex[:H, :W] = art; tex[H + 8:2 * H + 8, :W] = foam_img
    S = LENGTH * 16 / W                                                 # model units per pixel
    head_rows = np.where(solid[:, :40].any(axis=1))[0]; ref = (head_rows.min() + head_rows.max()) / 2     # the snout's height: the model's y = 8
    Y = lambda row: (ref - row) * S + 8
    bounds = [int(round(i * W / SEGMENTS)) for i in range(SEGMENTS + 1)]
    bones = [{"name": "dragon", "pivot": [0, 8, 0]}]; segs = []
    for i in range(SEGMENTS):
        c0, c1 = bounds[i], bounds[i + 1]
        rows = np.where(solid[:, c0:min(W, c1 + 2)].any(axis=1))[0]; r0, r1 = int(rows.min()), int(rows.max()) + 1
        near = np.where(solid[:, max(0, c0 - 4):c0 + 5].any(axis=1))[0]               # the body's middle where this segment begins
        py = Y((near.min() + near.max()) / 2) if i and len(near) else 8.0
        e1 = min(W, c1 + 2)                                             # each plane runs two pixels into the next, so no gap opens when they bend
        def plane(x, v0, faces):
            uv = {}
            if "west" in faces: uv["west"] = {"uv": [c0, v0 + r0], "uv_size": [e1 - c0, r1 - r0]}
            if "east" in faces: uv["east"] = {"uv": [e1, v0 + r0], "uv_size": [-(e1 - c0), r1 - r0]}      # mirrored, so the head is at the front from this side too
            return {"origin": [x, round(Y(r1), 3), round(c0 * S, 3)], "size": [0, round((r1 - r0) * S, 3), round((e1 - c0) * S, 3)], "uv": uv}
        cubes = [plane(0, 0, ("west", "east"))]
        if foam[:, c0:c1].any(): cubes += [plane(-LAYER, H + 8, ("west",)), plane(LAYER, H + 8, ("east",))]
        bones.append({"name": f"seg{i}", "parent": "dragon" if i == 0 else f"seg{i - 1}", "pivot": [0, round(py, 3), round(c0 * S, 3)], "cubes": cubes})
        segs.append(dict(c0=c0, c1=c1, r0=r0, r1=r1, pivot=(py, c0 * S)))
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.water_dragon", "texture_width": TEX_W, "texture_height": tex.shape[0],
                        "visible_bounds_width": 34, "visible_bounds_height": 12, "visible_bounds_offset": [0, 1, 0]},
        "bones": bones}]}
    # the swim: a wave of small turns runs down the chain from head to tail - side to side (the cut-out bending in depth)
    # and up and down - growing towards the tail. The root tilts the whole dragon to the pitch the script sets, and the
    # model swells out of nothing in its first fifth of a second.
    anim_bones = {"dragon": {"rotation": ["query.property('bw:pitch')", 0, 0], "scale": "math.min(1, 0.15 + query.life_time * 4.5)"}}
    for i in range(1, SEGMENTS):
        k = 0.5 + i / SEGMENTS
        anim_bones[f"seg{i}"] = {"rotation": [f"math.cos(query.life_time * 300 - {i * 40}) * {2.6 * k:.2f}", f"math.sin(query.life_time * 380 - {i * 46}) * {5.5 * k:.2f}", 0]}
    anim = {"format_version": "1.8.0", "animations": {"animation.bw.water_dragon.swim": {"loop": True, "bones": anim_bones}}}
    return Image.fromarray(tex, "RGBA"), geo, anim, dict(segs=segs, S=S, H=H, ref=ref, art=art, foam=foam)

def write(rp):
    """Writes the model into a resource pack; returns the texture's size."""
    tex, geo, anim, _ = build()
    for sub in ("models/entity", "textures/entity", "animations"): os.makedirs(os.path.join(rp, sub), exist_ok=True)
    tex.save(os.path.join(rp, "textures", "entity", "bw_water_dragon.png"))
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_water_dragon.geo.json"), "w"), indent=1)
    json.dump(anim, open(os.path.join(rp, "animations", "bw_water_dragon.animation.json"), "w"), indent=1)
    return tex.size

def preview(path, t=0.4):
    """The model posed as at time `t` of the swim, seen from the side (top) and from in front and above (bottom)."""
    _, _, _, m = build(); art, foam, S, ref = m["art"], m["foam"], m["S"], m["ref"]; segs = m["segs"]
    def rot(ax, deg):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]]) if ax == "x" else np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    pts, cols = [], []; M = np.eye(3); T = np.zeros(3)                  # each bone's transform: p -> M @ (p - pivot) + T
    for i, sg in enumerate(segs):
        piv = np.array([0.0, sg["pivot"][0], sg["pivot"][1]])
        if i:
            k = 0.5 + i / SEGMENTS
            R = rot("y", math.sin(math.radians(t * 380 - i * 46)) * 5.5 * k) @ rot("x", math.cos(math.radians(t * 300 - i * 40)) * 2.6 * k)
            T = M @ (piv - prev) + T; M = M @ R
        prev = piv
        sub = art[:, sg["c0"]:min(art.shape[1], sg["c1"] + 2)]; ys, xs = np.where(sub[..., 3] > 0)
        for x_off, mask in ((0.0, None), (-LAYER, foam), (LAYER, foam)):
            sel = np.ones(len(ys), bool) if mask is None else mask[ys, xs + sg["c0"]]
            p = np.stack([np.full(sel.sum(), x_off), (ref - ys[sel]) * S + 8, (xs[sel] + sg["c0"]) * S], axis=1)
            pts.append((M @ (p - piv).T).T + T); cols.append(sub[ys[sel], xs[sel], :3])
    P = np.concatenate(pts); C = np.concatenate(cols)
    W, H = 1500, 900; img = np.zeros((H, W, 3), np.uint8); img[:] = (14, 14, 22)
    def view(yaw, pitch, ox, oy, scale):
        V = rot("x", pitch) @ rot("y", yaw); q = (V @ P.T).T
        order = np.argsort(q[:, 0])                                     # far side first
        sx = (ox + q[order, 2] * scale).astype(int); sy = (oy - q[order, 1] * scale).astype(int); c = C[order]
        for dx in (0, 1):
            for dy in (0, 1):
                ok = (sx + dx >= 0) & (sx + dx < W) & (sy + dy >= 0) & (sy + dy < H); img[sy[ok] + dy, sx[ok] + dx] = c[ok]
    view(0, 0, 40, 260, 6.2)
    view(-42, 14, 250, 700, 6.2)
    Image.fromarray(img, "RGB").save(path)

if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "water_dragon_model_preview.png")
