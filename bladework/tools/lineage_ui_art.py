"""The art of Line Age's windows (tools/lineage_ui.py lays them out): lacquer the colour of ink, thin gold, a sea of waves worked into the ground.
Drawn at 4 pixels to a unit of the interface; every frame is a nine-slice, so it keeps its corners at any size."""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
K = 4                                                     # pixels a unit
INK, NIGHT, DEEP, GOLD, PALE, DIM, TEAL, RED = (13, 17, 27), (20, 27, 42), (8, 11, 18), (203, 164, 92), (240, 226, 190), (92, 80, 58), (38, 104, 108), (150, 52, 40)
RARE = {1: (126, 132, 142), 2: (74, 148, 96), 3: (66, 124, 190), 4: (142, 88, 184), 5: (222, 158, 62)}
mix = lambda a, b, t: tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def cut(w, h, c):                                         # a box with its corners cut (units -> mask at K)
    m = Image.new("L", (w * K * 2, h * K * 2)); z = K * 2; W, H, c = w * z - 1, h * z - 1, c * z
    ImageDraw.Draw(m).polygon([(c, 0), (W - c, 0), (W, c), (W, H - c), (W - c, H), (c, H), (0, H - c), (0, c)], fill=255); return np.asarray(m.resize((w * K, h * K), Image.LANCZOS), float) / 255
def inset(w, h, c, d): m = np.zeros((h * K, w * K)); a = cut(w, h, c); n = round(d * K); im = Image.fromarray((a * 255).astype("uint8")); im = im.filter(ImageFilter.MinFilter(2 * n + 1)) if n else im; m = np.asarray(im, float) / 255; e = max(n, 0); f = np.zeros_like(m); f[e:h * K - e or None, e:w * K - e or None] = 1; return m * f
def seigaiha(w, h, r=9):                                  # the wave ground: overlapping rings, 0..1
    y, x = np.mgrid[0:h * K, 0:w * K] / K; out = np.zeros((h * K, w * K)); done = np.zeros_like(out, bool)
    for row in range(int(h / (r / 2)) + 3, -2, -1):
        cy = row * r / 2 + r / 2; off = r if row % 2 else 0
        cx = np.round((x - off) / (2 * r)) * 2 * r + off; d = np.hypot(x - cx, y - cy); hit = (d <= r) & (y <= cy) & ~done
        ring = np.maximum.reduce([np.clip(1 - np.abs(d - q) / .32, 0, 1) for q in (r * .97, r * .72, r * .47, r * .22)]); out[hit] = ring[hit]; done |= hit
    return out
def plate(w, h, c, top, bot, a=1.0, line=GOLD, lw=.5, la=1.0, gap=None, glow=None, ground=0, sheen=.10):
    y, x = np.mgrid[0:h * K, 0:w * K]; t = (y / (h * K))[..., None]; rgb = np.array(top, float) * (1 - t) + np.array(bot, float) * t; m = cut(w, h, c); al = m * a
    if ground: g = seigaiha(w, h)[..., None] * ground * (.35 + .65 * t); rgb = rgb * (1 - g) + np.array(mix(TEAL, PALE, .35)) * g
    if glow: g = np.exp(-((x / (w * K) - .5) ** 2 / .12 + (y / (h * K) - glow[1]) ** 2 / .10))[..., None] * glow[2]; rgb = rgb * (1 - g) + np.array(glow[0], float) * g
    s = np.clip(1 - y / (1.2 * K), 0, 1)[..., None] * sheen; rgb = rgb * (1 - s) + 255 * s
    if lw:
        e = np.clip(m - inset(w, h, c, lw), 0, 1)[..., None] * la; L = np.array(mix(line, PALE, .30)) * (1 - t) + np.array(mix(line, DEEP, .30)) * t; rgb = rgb * (1 - e) + L * e; al = np.maximum(al, m * e[..., 0])
        if gap: e2 = np.clip(inset(w, h, c, gap) - inset(w, h, c, gap + .25), 0, 1)[..., None] * la * .45; rgb = rgb * (1 - e2) + np.array(line, float) * e2
    return np.dstack([rgb, al * 255]).clip(0, 255)
def img(a): return Image.fromarray(a.astype("uint8"), "RGBA")
def corner(im, u, col=GOLD, s=1):                         # a cloud-scroll worked into each corner
    q = Image.new("RGBA", (u * K * 4,) * 2); d = ImageDraw.Draw(q); z = K * 4; c = tuple(int(v) for v in mix(col, PALE, .25)) + (255,)
    d.line([(1.6 * z, (u - 1) * z), (1.6 * z, 6 * z), (6 * z, 1.6 * z), ((u - 1) * z, 1.6 * z)], fill=c, width=round(.55 * z))
    for cx, cy, r, a, b in ((6.6, 6.6, 3.0, 150, 400), (8.0, 7.6, 1.4, 330, 560), (10.9, 4.6, 1.7, 160, 380), (4.6, 10.9, 1.7, 70, 290)): d.arc([(cx - r) * z, (cy - r) * z, (cx + r) * z, (cy + r) * z], a, b, fill=c, width=round(.5 * z))
    d.polygon([(3.2 * z, 4.4 * z), (4.4 * z, 3.2 * z), (5.6 * z, 4.4 * z), (4.4 * z, 5.6 * z)], fill=c)
    q = q.resize((u * K,) * 2, Image.LANCZOS); W, H = im.size
    for fx, fy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        p = q.transpose(Image.FLIP_LEFT_RIGHT) if fx else q; p = p.transpose(Image.FLIP_TOP_BOTTOM) if fy else p; im.alpha_composite(p, (W - p.width if fx else 0, H - p.height if fy else 0))
    return im
def line_h(w, h, col, dia=True):                          # a rule that dies away at both ends
    a = np.zeros((h * K, w * K, 4)); x = np.linspace(-1, 1, w * K); a[..., :3] = mix(col, PALE, .2); mid = h * K // 2; a[mid - 1:mid + 1, :, 3] = 255 * np.clip(1.15 - np.abs(x), 0, 1) ** .8; im = img(a)
    if dia: d = ImageDraw.Draw(im); c = w * K // 2; r = h * K // 2 - 1; d.polygon([(c - r, mid), (c, mid - r), (c + r, mid), (c, mid + r)], fill=tuple(int(v) for v in PALE) + (255,))
    return im
def icon(kind, col=PALE, u=16):
    z = 16; im = Image.new("RGBA", (u * z,) * 2); d = ImageDraw.Draw(im); c = tuple(int(v) for v in col) + (255,); L = lambda p, w=1.5: (d.line([(x * z, y * z) for x, y in p], fill=c, width=round(w * z), joint="curve"), [d.ellipse([(x - w / 2) * z, (y - w / 2) * z, (x + w / 2) * z, (y + w / 2) * z], fill=c) for x, y in p])
    if kind == "x": L([(4.4, 4.4), (11.6, 11.6)], 1.7); L([(11.6, 4.4), (4.4, 11.6)], 1.7)
    if kind == "back": L([(9.6, 3.6), (5.2, 8), (9.6, 12.4)], 1.8)
    if kind == "go": L([(6.4, 4.2), (10.2, 8), (6.4, 11.8)], 1.6)
    if kind == "crest":                                   # a wave in a ring
        d.ellipse([1 * z, 1 * z, 15 * z, 15 * z], outline=c, width=round(.8 * z))
        for k in range(3): d.arc([(3 + k * 1.3) * z, (4.4 + k * 1.3) * z, (12.4 - k * 1.3) * z, (13.8 - k * 1.3) * z], 175, 330 - k * 12, fill=c, width=round(.95 * z))
        d.arc([8.6 * z, 6.6 * z, 13.6 * z, 11.4 * z], 60, 200, fill=c, width=round(.8 * z))
    return im.resize((u * K,) * 2, Image.LANCZOS)
def build(out):
    os.makedirs(out, exist_ok=True)
    def save(n, im, ns=None):
        im = img(im) if isinstance(im, np.ndarray) else im; im.save(os.path.join(out, n + ".png"), optimize=True)
        if ns: json.dump({"nineslice_size": ns, "base_size": [im.width // K, im.height // K]}, open(os.path.join(out, n + ".json"), "w"))
    save("window", corner(img(plate(96, 96, 5, (24, 32, 50), (10, 14, 23), .97, gap=1.6, ground=.0)), 18), 20)
    save("waves", img(np.dstack([np.full((72 * K, 144 * K, 3), mix(TEAL, PALE, .3)), seigaiha(144, 72, 12) * 255 * .20 * (np.mgrid[0:72 * K, 0:144 * K][0] / (72 * K)) ** 1.6])))
    save("header", plate(64, 28, 3, (34, 45, 68), (17, 23, 37), .96, lw=0, sheen=.05, ground=.12), 5)
    save("well", plate(32, 32, 3, (7, 10, 17), (12, 17, 28), .74, line=DIM, lw=.5, la=.75, sheen=0), 5)
    save("card", plate(64, 64, 3, (27, 36, 55), (13, 18, 30), .96, line=DIM, lw=.5, la=.9, sheen=.06), 6)
    save("foot", plate(32, 24, 2, (13, 18, 30), (17, 24, 38), 1.0, lw=0, sheen=0), 4)
    for n, t, b, l, la in (("row", (30, 40, 60), (20, 27, 42), DIM, .55), ("row_hot", (44, 60, 86), (28, 40, 60), GOLD, .75), ("row_on", (56, 92, 104), (24, 52, 64), GOLD, 1)): save(n, plate(40, 26, 2, t, b, .95, line=l, lw=.6 if n == "row_on" else .5, la=la), 6)
    for n, t, b, l, la in (("tab", (22, 30, 46), (16, 22, 35), DIM, .35), ("tab_hot", (40, 54, 78), (26, 36, 55), GOLD, .7), ("tab_on", (58, 96, 108), (26, 56, 68), GOLD, 1)):
        im = img(plate(40, 26, 2, t, b, .95, line=l, la=la))
        if n == "tab_on": ImageDraw.Draw(im).rectangle([K, 5 * K, 2 * K + 1, 21 * K], fill=tuple(int(v) for v in PALE) + (255,))
        save(n, im, 6)
    for n, t, b, l, la in (("btn", (50, 62, 86), (30, 39, 58), DIM, 1), ("btn_hot", (72, 90, 120), (46, 60, 86), GOLD, 1), ("btn_down", (24, 31, 47), (36, 46, 68), GOLD, 1), ("pri", (190, 146, 74), (122, 84, 36), PALE, .9), ("pri_hot", (222, 180, 104), (152, 108, 50), PALE, 1), ("pri_down", (112, 78, 34), (146, 104, 48), PALE, 1), ("dng", (112, 48, 42), (70, 28, 28), (190, 100, 80), .8), ("dng_hot", (150, 64, 52), (98, 38, 34), (230, 140, 110), 1)): save(n, plate(40, 24, 3, t, b, 1, line=l, la=la, sheen=.22), 7)
    save("cell", plate(38, 38, 3, (9, 12, 20), (24, 32, 49), .95, line=DIM, la=.9, sheen=0), 6)
    for r, c in RARE.items(): save(f"cell_r{r}", plate(38, 38, 3, mix(c, INK, .86), mix(c, INK, .42), .96, line=c, la=.95, glow=(mix(c, PALE, .25), 1.0, .38), sheen=0), 6)
    f = np.zeros((38 * K, 38 * K, 4)); m = cut(38, 38, 3) - inset(38, 38, 3, 1.1); f[..., :3] = mix(GOLD, PALE, .55); f[..., 3] = m.clip(0, 1) * 255; im = img(f); g = im.filter(ImageFilter.GaussianBlur(K * 1.4)); g.putalpha(g.getchannel("A").point(lambda v: int(v * .8))); g.alpha_composite(im); save("cell_on", g, 6)
    f[..., :3] = PALE; f[..., 3] = cut(38, 38, 3) * 34 + (cut(38, 38, 3) - inset(38, 38, 3, .6)).clip(0, 1) * 150; save("cell_hot", f, 6)
    save("frame", corner(img(plate(48, 48, 4, (10, 14, 23), (32, 44, 66), .96, glow=((90, 150, 150), .62, .32), sheen=0)), 12, s=.6), 13)
    save("chip", plate(28, 16, 4, (9, 13, 21), (16, 22, 35), .9, line=DIM, la=.8, sheen=0), 5)
    for n, t, b, l in (("sq", (40, 52, 76), (22, 30, 46), GOLD), ("sq_hot", (150, 58, 44), (96, 34, 30), PALE), ("sqb_hot", (58, 96, 108), (26, 56, 68), PALE)): save(n, plate(24, 24, 4, t, b, 1, line=l, la=.9, sheen=.15), 6)
    save("rule", line_h(120, 5, GOLD)); save("rule_dim", line_h(120, 3, DIM, False))
    for k in ("x", "back", "go", "crest"): save("i_" + k, icon(k, PALE if k != "crest" else mix(GOLD, PALE, .35)))
    save("name", plate(64, 20, 4, (62, 98, 108), (22, 46, 58), 1, gap=1.3), 6); save("talk", corner(img(plate(96, 72, 5, (22, 30, 47), (9, 12, 20), .95, gap=1.6)), 18), 20)
    y, x = np.mgrid[0:128, 0:128] / 63.5 - 1; d = np.hypot(x, y); h = np.zeros((128, 128, 4)); h[..., :3] = mix(TEAL, PALE, .5); ang = np.arctan2(y, x); h[..., 3] = (np.clip(1 - d, 0, 1) ** 1.5 * 150 + np.clip(1 - np.abs(d - .82) / .012, 0, 1) * 200 + np.clip(1 - np.abs(d - .70) / .008, 0, 1) * 110 + (np.abs(d - .76) < .035) * (np.cos(ang * 24) > .72) * 120).clip(0, 255); save("halo", h)
    v = np.zeros((90, 160, 4)); yy, xx = np.mgrid[0:90, 0:160]; r = np.hypot(xx / 80 - 1, yy / 45 - 1); v[..., :3] = DEEP; v[..., 3] = (120 + 90 * np.clip(r / 1.3, 0, 1)); save("dim", v)
    fl = Image.new("RGBA", (120 * K, 110 * K)); a = np.zeros((110 * K, 120 * K, 4)); yy, xx = np.mgrid[0:110 * K, 0:120 * K]; r = np.hypot((xx / K - 60) / 52, (yy / K - 96) / 12); a[..., :3] = mix(TEAL, PALE, .4); a[..., 3] = np.clip(1 - np.abs(r - .95) / .035, 0, 1) * 200 + np.clip(1 - np.abs(r - .72) / .03, 0, 1) * 110 + np.clip(1 - r, 0, 1) * 90; save("stand", a)
if __name__ == "__main__":
    import sys; build(sys.argv[1])
