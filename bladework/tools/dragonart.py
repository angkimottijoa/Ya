"""The water dragon of the Tide Spear's art.

The dragon is the pack author's own drawing (tools/vendor/user_water_dragon.png: a dragon of water, facing left, on
white). This script turns it into the two textures the game uses, changing nothing in the drawing itself:

  bw_el_dragonhead  the whole drawing, cut out from its white background and turned to face right, on a canvas tall
                    enough that the line from the neck to the snout runs through its middle (the sprite is laid along
                    the dragon's direction of travel, so that line must be the sprite's axis)
  bw_el_dragonbody  a straight length of the dragon's body, taken from the neck of the same drawing: each column of
                    the neck is stood upright, so its stripes and foam run level and lengths can be laid end to end

    python3 tools/dragonart.py out.png      # a preview: head and body strung together along a curve
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor", "user_water_dragon.png")
HEAD_W = 560                      # pixels across the finished head texture
BODY_W, BODY_H = 256, 96

def cutout(path=SRC):
    """White background -> transparent: everything near-white that is connected to the picture's border goes; the soft
    glow round the drawing (light, with no outline between it and the background) becomes partly transparent."""
    a = np.asarray(Image.open(path).convert("RGB")).astype(int); low = a.min(axis=2)
    def flood(light, close=3):
        m = Image.fromarray((light * 255).astype(np.uint8), "L").filter(ImageFilter.MinFilter(close))     # close hairline gaps in the outlines
        W, H = m.size
        for x in range(0, W, 5):
            for y in (0, H - 1):
                if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
        for y in range(0, H, 5):
            for x in (0, W - 1):
                if m.getpixel((x, y)) == 255: ImageDraw.floodfill(m, (x, y), 128)
        grown = np.asarray(Image.fromarray(((np.asarray(m) == 128) * 255).astype(np.uint8), "L").filter(ImageFilter.MaxFilter(close))) > 0
        return grown & light                                            # back out to the outline, but never over the drawing
    bg = flood(low > 236)
    # the palest part of the glow: reached from outside without crossing an outline (the white foam, which is
    # every bit as pale, lies inside outlines and is not touched)
    haze = flood(low > 204, close=7) & ~bg
    alpha = np.where(bg, 0, 255).astype(float)
    alpha[haze] = np.clip((236 - low[haze]) / (236 - 204), 0, 1) * 255
    return np.dstack([a, alpha]).astype(np.uint8)

def _resize(arr, size):
    """Scales an RGBA array without dark or light fringes (colour is weighted by alpha)."""
    f = arr.astype(float); al = f[..., 3:4] / 255
    pre = Image.fromarray(np.dstack([f[..., :3] * al, f[..., 3:4]]).astype(np.uint8), "RGBA").resize(size, Image.LANCZOS)
    p = np.asarray(pre).astype(float); al2 = np.clip(p[..., 3:4] / 255, 1e-6, 1)
    return np.dstack([np.clip(p[..., :3] / al2, 0, 255), p[..., 3:4]]).astype(np.uint8)

def _ends(art):
    """Where the neck leaves the picture and where the snout ends, in pixels. The neck is measured a little way in
    from the picture's edge (the edge itself is cut at a slant once the picture has been turned), taking the body's
    own unbroken thickness there and no stray drops."""
    solid = art[..., 3] > 128; H, W = solid.shape
    cols = np.where(solid.any(axis=0))[0]; left, tip_x = int(cols.min()), int(cols.max())
    x = left + int((tip_x - left) * 0.05); tops, bots = [], []
    for c in range(x - 4, x + 5):
        rows = np.where(solid[:, c])[0]; run = max(np.split(rows, np.where(np.diff(rows) > 6)[0] + 1), key=len)
        tops.append(run.min()); bots.append(run.max())
    top, bot = float(np.median(tops)), float(np.median(bots))
    _ends.thick = bot - top                                             # how thick the neck is there
    tip_rows = np.where(solid[:, max(0, tip_x - 40):tip_x + 1].any(axis=1))[0]
    return (float(x), (top + bot) / 2), (float(tip_x), (tip_rows.min() + tip_rows.max()) / 2)

def head():
    """The drawing, facing right, turned by a few degrees so that the line from the middle of the neck to the tip of
    the snout is level, and set on a canvas with that line through its middle: the sprite is laid along the dragon's
    path, so the body behind must meet the neck exactly on the sprite's axis.
    Returns (image, info): the canvas's height over its width, and where along its length (as fractions from the
    centre) the snout ends and the neck begins."""
    art = cutout()[:, ::-1]                                             # turned to face right
    (nx, ny), (tx, ty) = _ends(art)
    tilt = math.degrees(math.atan2(ty - ny, tx - nx))                   # the snout hangs this far below the neck's line
    f = art.astype(float); al = f[..., 3:4] / 255
    pre = Image.fromarray(np.dstack([f[..., :3] * al, f[..., 3:4]]).astype(np.uint8), "RGBA").rotate(tilt, resample=Image.BICUBIC, expand=True)
    p = np.asarray(pre).astype(float); al2 = np.clip(p[..., 3:4] / 255, 1e-6, 1)
    art = np.dstack([np.clip(p[..., :3] / al2, 0, 255), p[..., 3:4]]).astype(np.uint8)
    solid = art[..., 3] > 128
    cols = np.where(solid.any(axis=0))[0]; rows = np.where(solid.any(axis=1))[0]
    art = art[:, cols.min():cols.max() + 1]                             # trimmed to the drawing, left and right
    (nx, ny), (tx, ty) = _ends(art); axis = (ny + ty) / 2; H, W = art.shape[:2]
    half = int(math.ceil(max(axis, H - axis)))
    canvas = np.zeros((2 * half, W, 4), np.uint8); top = int(round(half - axis)); canvas[top:top + H] = art
    out = _resize(canvas, (HEAD_W, int(round(2 * half * HEAD_W / W))))
    return Image.fromarray(out, "RGBA"), {"aspect": out.shape[0] / out.shape[1], "snout": tx / W - 0.5, "neck": nx / W - 0.5, "tilt": tilt,
                                         "neck_thick": _ends.thick / W}          # as a fraction of the sprite's length

def body():
    """A straight length of body from the drawing's neck. The neck's upper and lower edges are followed with smooth
    curves, and every column between them is stood upright and scaled to one height, so the stripes and the foam along
    the top run level and lengths can be laid end to end."""
    art = cutout()[:, ::-1]; H, W = art.shape[:2]; solid = art[..., 3] > 128
    x0, x1 = int(W * 0.085), int(W * 0.285)                             # the clean run of neck behind the mane (past the splash at its very end)
    xs, tops, bots = [], [], []
    for x in range(x0, x1):
        rows = np.where(solid[:, x])[0]
        if len(rows) < 20: continue
        runs = np.split(rows, np.where(np.diff(rows) > 6)[0] + 1); run = max(runs, key=len)      # the neck itself, not stray drops
        xs.append(x); tops.append(run.min()); bots.append(run.max())
    top = np.poly1d(np.polyfit(xs, tops, 2)); bot = np.poly1d(np.polyfit(xs, bots, 2))
    cols = []
    for x in range(x0, x1):
        a, b = int(round(top(x))) - 3, int(round(bot(x))) + 3
        col = art[max(0, a):min(H, b), x]
        cols.append(np.asarray(Image.fromarray(np.ascontiguousarray(col[:, None, :]), "RGBA").resize((1, BODY_H), Image.LANCZOS))[:, 0, :])
    out = _resize(np.stack(cols, axis=1), (BODY_W, BODY_H))
    edge = np.clip(np.minimum(np.arange(BODY_W), BODY_W - 1 - np.arange(BODY_W)) / 22.0, 0, 1)        # soft ends, so lengths melt into each other
    out[..., 3] = (out[..., 3] * edge[None, :]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")

def sheets(folder):
    """Writes bw_el_dragonhead.png and bw_el_dragonbody.png; returns what the particle definitions need to know."""
    os.makedirs(folder, exist_ok=True)
    h, info = head(); h.save(os.path.join(folder, "bw_el_dragonhead.png")); body().save(os.path.join(folder, "bw_el_dragonbody.png"))
    info.update(head_size=h.size, body_size=(BODY_W, BODY_H))
    return info

HEAD_LEN, NECK, STEP = 14.0, 15, 0.9          # as in BP/scripts/elements.js: the head sprite's length in blocks, and the path's spacing
def preview(path, px=44):
    """The dragon from the side, laid out exactly as the game lays it: body lengths along a path of points 0.9 blocks
    apart, stopping a neck's length short of the snout; the head's picture along the last stretch of that path."""
    h, info = head(); b = body(); W, H = 1560, 760
    body_len = info["neck_thick"] * HEAD_LEN * b.width / b.height        # a body length is as thick as the picture's own neck
    im = Image.new("RGBA", (W, H), (14, 14, 22, 255))
    # a path: fine points along a curve, re-cut every 0.9 blocks
    fine = [(1.0 + t * 0.05, 10.2 - 4.2 * math.sin(t * 0.016) - t * 0.006) for t in range(0, 660)]
    pts = [fine[0]]
    for q in fine:
        if math.hypot(q[0] - pts[-1][0], q[1] - pts[-1][1]) >= STEP: pts.append(q)
    hi = len(pts) - 1
    def lay(sprite, cx, cy, dx, dy, length):
        s = sprite.resize((int(length * px), int(length * px * sprite.height / sprite.width)), Image.LANCZOS).rotate(math.degrees(math.atan2(-dy, dx)), resample=Image.BICUBIC, expand=True)
        im.alpha_composite(s, (int(cx * px - s.width / 2), int(cy * px - s.height / 2)))
    for j in range(0, hi - NECK + 1, 2):
        a, c = pts[max(0, j - 1)], pts[min(hi, j + 1)]
        lay(b, pts[j][0], pts[j][1], c[0] - a[0], c[1] - a[1], body_len)
    back = pts[hi - NECK]; dx, dy = pts[hi][0] - back[0], pts[hi][1] - back[1]; l = math.hypot(dx, dy); dx, dy = dx / l, dy / l
    k = 0.7 - HEAD_LEN * info["snout"]
    lay(h, pts[hi][0] + dx * k, pts[hi][1] + dy * k, dx, dy, HEAD_LEN)
    im.save(path)

if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "dragon_preview.png")
