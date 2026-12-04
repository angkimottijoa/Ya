"""The claw slashes in 3D: the front-view design (clawlayers, revision E/F) laid onto a surface that bends round the
one who strikes - the ends of each slash come in toward them, as the paw drags through - with the splats lying on the
ground. Renders it from the player's eye, from the side, from above and from the one struck, to check the bend.

  python3 tools/claw3d.py previews/tiger_claw_3d.png
"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clawlayers as cl

TS = 3.6 / cl.EW                  # (a design texel, in blocks: the swipe ~3.6 blocks across)
Z0 = 2.6                          # (how far in front of the player the middle of the swipe hangs)
BEND = 0.26                       # (how hard it bends round the player: the ends come in toward them)
BEND_Y = 0.5                      # (and, less, top and bottom)


def surface(px, py):
    """Design texel (x across, y down) -> world (x right, y up, z ahead of the player)."""
    X = (px - cl.EW * 0.5) * TS; Y = (cl.EGROUND - py) * TS
    Z = Z0 - BEND * (X ** 2 + BEND_Y * (Y - 1.2) ** 2)
    return np.stack([X, Y, Z], -1)


def layers(t):
    """The design at time t, split: opaque texels (core, edges, chips, glint), additive glow, and ground splats."""
    rgb = np.asarray(cl.paintF(t=t, back="black"), float)[cl.PIX // 2::cl.PIX, cl.PIX // 2::cl.PIX]
    ms = [cl.clawE(n, t) for n in ("top", "mid", "bot")]
    M = lambda k: np.any([c[k] for c in ms], 0)
    opaque = M("l1") | M("chips") | M("glint")
    splat = M("sw") | M("sd")
    glow = (rgb.sum(-1) > 3) & ~opaque & ~splat
    return rgb, opaque, glow, splat


class Cam:
    def __init__(self, eye, at, W, H, fov=1.0, up=(0, 1, 0)):
        self.e = np.array(eye, float); f = np.array(at, float) - self.e; self.f = f / np.linalg.norm(f)
        r = np.cross(np.array(up, float), self.f); self.r = r / np.linalg.norm(r); self.u = np.cross(self.f, self.r)
        self.W, self.H, self.F = W, H, W / 2 / np.tan(fov / 2)
    def proj(self, P):
        d = P - self.e; z = d @ self.f
        return self.W / 2 + (d @ self.r) / z * self.F, self.H / 2 - (d @ self.u) / z * self.F, z


def render(cam, t, sky=True):
    W, H = cam.W, cam.H
    img = np.zeros((H, W, 3)); zb = np.full((H, W), 1e9)
    if sky:
        g = np.linspace(0, 1, H)[:, None, None]; img[:] = np.array([60, 52, 66]) * (1 - g) + np.array([100, 90, 92]) * g
    # the ground: grass, a grid of blocks
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    dirs = (cam.f[None, None, :] + ((xx - W / 2) / cam.F)[..., None] * cam.r + (-(yy - H / 2) / cam.F)[..., None] * cam.u)
    tg = np.where(dirs[..., 1] < -1e-6, -cam.e[1] / np.minimum(dirs[..., 1], -1e-6), 1e9); hit = tg < 1e8
    gp = cam.e + dirs * tg[..., None]; dz = tg * (dirs @ cam.f)
    grid = (np.abs(gp[..., 0] - np.round(gp[..., 0])) < 0.02) | (np.abs(gp[..., 2] - np.round(gp[..., 2])) < 0.02)
    gcol = np.where(grid[..., None], np.array([70, 112, 58]), np.array([62, 104, 52]))
    img[hit] = gcol[hit]; zb[hit] = dz[hit]
    # the player: a block-figure, 0.6 wide, 1.8 tall, at the origin
    def box(c0, c1, col):
        x0, y0, z0 = c0; x1, y1, z1 = c1
        faces = [[(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
                 [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
                 [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]]
        out = []
        for k, fc in enumerate(faces):
            P = np.array(fc, float); sx, sy, sz = cam.proj(P)
            if np.any(sz < 0.05): continue
            out.append((sz.mean(), [(a, b) for a, b in zip(sx, sy)], tuple(int(v * (0.75 + 0.06 * k)) for v in col)))
        return out
    polys = box((-0.3, 0, -0.3), (0.3, 1.4, 0.3), (60, 70, 120)) + box((-0.25, 1.4, -0.25), (0.25, 1.9, 0.25), (190, 150, 120))
    # the design
    rgb, opaque, glow, splat = layers(t)
    ys, xs = np.nonzero(opaque | glow)
    P = surface(xs + 0.5, ys + 0.5); sx, sy, sz = cam.proj(P)
    sz_px = TS * cam.F / np.maximum(sz, 0.05) * 1.15
    gy, gx = np.nonzero(splat)                                                             # (splats lie flat on the ground, under the swipe)
    G = surface(gx + 0.5, np.full(gx.shape, cl.EGROUND, float)); G[:, 1] = 0.02; G[:, 2] += (gy - cl.EGROUND) * TS * 3 + 0.4
    gsx, gsy, gsz = cam.proj(G)
    layer = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(layer)
    for zm, pts, col in sorted(polys, key=lambda q: -q[0]):
        d.polygon(pts, fill=col)
        mk = Image.new("L", (W, H), 0); ImageDraw.Draw(mk).polygon(pts, fill=255); mk = np.asarray(mk) > 0
        zb[mk] = np.minimum(zb[mk], zm)                                                    # (the player hides what is behind them)
    img = np.asarray(layer, float).copy()
    def splat_px(x, y, s, col, z, add=False):
        h = max(0.5, s / 2); x0, x1 = int(np.floor(x - h)), int(np.ceil(x + h)); y0, y1 = int(np.floor(y - h)), int(np.ceil(y + h))
        x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
        if x0 >= x1 or y0 >= y1: return
        if add:
            img[y0:y1, x0:x1] = np.minimum(255, img[y0:y1, x0:x1] + col)
        else:
            m = zb[y0:y1, x0:x1] > z; img[y0:y1, x0:x1][m] = col; zb[y0:y1, x0:x1][m] = z
    for k in np.argsort(-gsz):
        if gsz[k] > 0.05: splat_px(gsx[k], gsy[k], TS * cam.F / gsz[k] * 1.2, rgb[gy[k], gx[k]], gsz[k])
    op = opaque[ys, xs]
    for k in np.argsort(-sz):
        if sz[k] > 0.05 and op[k]: splat_px(sx[k], sy[k], sz_px[k], rgb[ys[k], xs[k]], sz[k])
    for k in np.nonzero(~op)[0]:                                                           # (the glow, additive, over everything)
        if sz[k] > 0.05 and zb[int(np.clip(sy[k], 0, H - 1)), int(np.clip(sx[k], 0, W - 1))] >= sz[k] - 0.05: splat_px(sx[k], sy[k], sz_px[k], rgb[ys[k], xs[k]] * 0.9, sz[k], add=True)
    return Image.fromarray(img.astype(np.uint8))


VIEWS = [("player's eye (3rd person, just behind)", dict(eye=(-1.6, 3.0, -3.0), at=(0.2, 1.2, 2.2))),
         ("from the side (bends round toward the player)", dict(eye=(6.5, 1.6, 1.2), at=(0, 1.1, 1.6))),
         ("from above (top view: the ends wrap in)", dict(eye=(0, 8.0, 1.4), at=(0, 0, 1.4), up=(0, 0, 1))),
         ("from the one struck (looking back)", dict(eye=(0.3, 1.5, 7.5), at=(0, 1.1, 1.5)))]


def sheet(out, W=520, H=390):
    pad = 10; times = [0.06, 0.13, 0.4, 0.7]
    im = Image.new("RGB", (pad + 4 * (W + pad), 40 + 2 * (H + 24)), (245, 245, 245)); d = ImageDraw.Draw(im)
    d.text((pad, 6), "the claw in 3D (t=0.4s held) - the front-view design laid on a surface bending round the player; splats on the ground. Grid = 1 block.", fill=(0, 0, 0))
    for k, (lab, kw) in enumerate(VIEWS):
        x = pad + k * (W + pad); d.text((x, 24), lab, fill=(0, 0, 0)); im.paste(render(Cam(W=W, H=H, **kw), 0.4), (x, 38))
    y = 38 + H + 8; d.text((pad, y), "over time, from the player's eye: drawing in, landed, held, thinning", fill=(0, 0, 0))
    for k, t in enumerate(times):
        x = pad + k * (W + pad); d.text((x, y + 14), f"{t:.2f}s", fill=(0, 0, 0)); im.paste(render(Cam(W=W, H=H, **VIEWS[0][1]), t), (x, y + 28))
    im.save(out)


if __name__ == "__main__":
    sheet(sys.argv[1] if len(sys.argv) > 1 else "previews/tiger_claw_3d.png")
