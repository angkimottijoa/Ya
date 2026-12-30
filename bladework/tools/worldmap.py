"""The map of the world as a painted sheet: python3 tools/worldmap.py <top.npz of worldtop.py> <resource pack> <out.png> [blocks a pixel] [x0 z0 x1 z1]"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from placeshots import Looks
def blur(a, r):                                           # a mean over (2r + 1) squares, twice
    for _ in range(2):
        for ax in (0, 1): p = np.pad(a, [(r + 1, r) if k == ax else (0, 0) for k in range(a.ndim)], "edge").cumsum(ax, dtype="float64"); n = a.shape[ax]; i = np.arange(n); a = ((np.take(p, i + 2 * r + 1, ax) - np.take(p, i, ax)) / (2 * r + 1)).astype("float32")
    return a
def paint(z, rp, k=8, box=None, light=1.0):
    X0, Z0 = int(z["x0"]), int(z["z0"]); x0, z0, x1, z1 = box or (X0, Z0, X0 + z["top"].shape[0], Z0 + z["top"].shape[1]); s = np.s_[x0 - X0:x1 - X0, z0 - Z0:z1 - Z0]; top, high, deep, bed = [z[n][s].T for n in ("top", "high", "deep", "bed")]
    L = Looks(rp); names = {str(n): i for i, n in enumerate(z["names"])}; L.kinds(names); pics = L.tex; a = pics[..., 3:]; mean = (pics[..., :3] * a).sum((1, 2)) / np.maximum(a.sum((1, 2)), 1e-6); col = mean[L.face[:, 0]].astype("float32"); wood = np.array(["leaves" in n for n in names]); col[wood] *= .78; water = L.water
    H, W = top.shape[0] // k, top.shape[1] // k; cut = lambda q: q[:H * k, :W * k]; m = lambda q: cut(q).reshape(H, k, W, k, *q.shape[2:]).mean((1, 3)) if q.ndim > 2 else cut(q).reshape(H, k, W, k).mean((1, 3)); land = m((top > 0).astype("float32")); wet = m((water[top] & (deep > 0)).astype("float32")); h = m(np.where(top > 0, high, 40).astype("float32")); dp = m(np.where(water[top], deep, 0).astype("float32"))
    rows = [col[cut(top)[i * k:(i + 1) * k]].reshape(k, W, k, 3).mean((0, 2)) for i in range(H)]; c = np.stack(rows); lum = c.mean(2, keepdims=True); c = lum + (c - lum) * .92; near = blur(c, 1); c = c * .6 + near * .4      # (a brush, not a photograph)
    gy, gx = np.gradient(h); sc = 5.0 / k; shade = np.clip(1 + (gx + gy) * .16 * sc, .68, 1.24); broad = blur(h, max(2, 40 // k)); by, bx = np.gradient(broad); shade *= np.clip(1 + (bx + by) * .32 * sc, .82, 1.14); shade *= .90 + .18 * np.clip((h - 20) / 190, 0, 1); c *= shade[..., None]
    line = (np.floor(h / 24) != np.floor(np.roll(h, 1, 0) / 24)) | (np.floor(h / 24) != np.floor(np.roll(h, 1, 1) / 24)); c[line & (wet < .5)] *= .90                          # lines of one height
    sea = np.clip(dp / 26, 0, 1)[..., None]; shoal = np.array((.46, .59, .60)); far = np.array((.19, .29, .37)); w = shoal + (far - shoal) * (np.floor(sea ** .6 * 5) / 5); dist = blur((wet < .5).astype("float32"), max(1, 24 // k))[..., None]; w = w + dist * np.array((.12, .13, .10)); ripple = ((np.add.outer(np.arange(H) * 2, np.arange(W)) % 23) < 2)[..., None] * .025; w = w + ripple * (dist < .1); t = np.clip((wet - .35) / .3, 0, 1)[..., None]; c = c * (1 - t) + w * t
    e = (wet < .5) & (land > .5); edge = e & ~(np.roll(e, 1, 0) & np.roll(e, -1, 0) & np.roll(e, 1, 1) & np.roll(e, -1, 1)); c[edge] = c[edge] * .55
    out = land < .5; far_ = np.array((.15, .23, .30)); fade = blur(land, max(2, 160 // k))[..., None]; c = np.where(out[..., None], far_ + (np.array((.19, .29, .37)) - far_) * np.clip(fade * 2, 0, 1), c)
    v = c.mean(2, keepdims=True); d = c - v; n = np.abs(d).max(2, keepdims=True); d *= np.where(n > .07, .07 + .11 * np.tanh((n - .07) / .16), n) / np.maximum(n, 1e-6)      # no colour shouts: the strong ones are held back, the quiet stay
    v = np.where(v > .60, .60 + (v - .60) * .45, v); c = v * .90 + .035 + d; c = c * np.array((1.03, 1.0, .93)) * light      # old paper under it
    return Image.fromarray((c.clip(0, 1) * 255).astype("uint8")), (x0, z0, k)
if __name__ == "__main__":
    k = int(sys.argv[4]) if len(sys.argv) > 4 else 8; box = tuple(map(int, sys.argv[5:9])) if len(sys.argv) > 8 else None; paint(np.load(sys.argv[1]), sys.argv[2], k, box)[0].save(sys.argv[3])
