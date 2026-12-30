"""The great map's pictures: python3 tools/maptiles.py <top.npz of worldtop.py> <resource pack>
  arcania/add/rp/textures/bwm/<level>_<x>_<z>.png   the map cut in tiles of 192 dots (0: 768 blocks a tile, 1: 384, 2: 192), from (-3840, -3840)
  .../bwm/<8|7>_<x>_<z>.png   tiles of level 2 and 1 again, without the regions' names, where there are any (for the small map on the screen);   9_00_00.png   open sea
  .../bwm/f<1-15>_<x>_<z>.png   the clouds over what one has not seen: by the corners of the tile that are hidden, and its place in a sheet of 10 x 8 tiles;   .../bwm/p_*.png   what is marked on it
  arcania/add/bp/scripts/worldmap_data.js: which tiles there are (the rest is open sea)"""
import json, math, os, shutil, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from worldmap import blur, paint
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(HERE, "arcania/add/rp/textures/bwm"); O, E, T, TP = -3840, 3840, 96, 192; KS = (4, 2, 1); FONT = "/usr/share/fonts/opentype/unifont/unifont_jp.otf"; HOLE = (-384, 80, -48, 416)
TOWNS = ["왕도", "설원 마을", "사막 성곽", "하이브즈", "북쪽 항구", "해안 마을", "섬 마을", "동쪽 산악 도시", "개척 마을", "북쪽 농장", "세계수 숲", "붉은 고원", "북부 사막", "진홍 요새", "북서 해안", "중부 숲", "남동 섬", "달빛 섬", "동쪽 산악", "분화구 호수", "별빛 분화구", "사막 협곡", "왕도 들녘", "서쪽 설원", "저주 섬", "북부 농경지", "하이브즈 강변", "해안 산악", "개척 마을 동부", "북쪽 해안"]
def world(path):                                          # the world on a sheet that ends at (O, E), without strays, its one hole grown over with what lies beside it
    z = np.load(path); X0, Z0 = int(z["x0"]), int(z["z0"]); q = {}
    for n in ("top", "high", "bed", "deep"):
        a = z[n]; o = np.full((E - O, E - O), -99 if n == "high" else 0, a.dtype); lo, hi = -3456, 3584; o[lo - O:hi - O, lo - O:hi - O] = a[lo - X0:hi - X0, lo - Z0:hi - Z0]; x0, z0, x1, z1 = [v - O for v in HOLE]; w = x1 - x0
        west, east = o[x0 - w:x0, z0:z1][::-1], o[x1:x1 + w, z0:z1][::-1]; r = np.random.default_rng(5); wave = np.asarray(Image.fromarray((r.random(12) * 90 - 45).astype("float32")[None]).resize((z1 - z0, 1), Image.BICUBIC))[0]; m = np.arange(w)[:, None] < w / 2 + wave[None] + r.integers(-3, 4, (w, z1 - z0)); o[x0:x1, z0:z1] = np.where(m, west, east); q[n] = o
    return {**q, "x0": O, "z0": O, "names": z["names"]}
def cut(args):
    lv, path, rp = args; k = KS[lv]; im, _ = paint(world(path), rp, k); bare = np.asarray(im).copy(); d = ImageDraw.Draw(im); f = ImageFont.truetype(FONT, 16); W = json.load(open(os.path.join(HERE, "tools/waystones.json"), encoding="utf-8")); used = []
    for n in TOWNS:
        p = [w["pos"] for w in W if w["region"] == n]; x, y = (np.mean([a[0] for a in p]) - O) / k, (np.min([a[2] for a in p]) - O) / k - (22, 34, 60)[lv] if lv else (np.mean([a[2] for a in p]) - O) / k - 22; w = len(n) * 8 + 8; b = (x - w, y - 11, x + w, y + 11)
        if any(b[0] < u[2] and b[2] > u[0] and b[1] < u[3] and b[3] > u[1] for u in used): continue
        used.append(b); d.text((round(x), round(y)), n, font=f, fill=(240, 230, 208), anchor="mm", stroke_width=2, stroke_fill=(44, 36, 32))
    sea = None; got, clean = [], []; n = im.size[0] // TP; a = np.asarray(im); seen = {}
    for x in range(n):
        for z in range(n):
            t = a[z * TP:z * TP + TP, x * TP:x * TP + TP]
            if t.std((0, 1)).max() < 2.6: sea = t if sea is None else sea; continue
            put = lambda t, n: Image.fromarray(t).quantize(64 if lv else 112, method=Image.MEDIANCUT, dither=Image.NONE).save(f"{OUT}/{n}_{x:02}_{z:02}.png", optimize=True); put(t, lv); got.append(f"{x:02}_{z:02}"); u = bare[z * TP:z * TP + TP, x * TP:x * TP + TP]
            if lv and (u != t).any(): put(u, 6 + lv); clean.append(f"{x:02}_{z:02}")
    if lv == 0: Image.fromarray(sea).quantize(16).save(f"{OUT}/sea.png", optimize=True); shutil.copy(f"{OUT}/sea.png", f"{OUT}/9_00_00.png"); Image.new("RGBA", (8, 8)).save(f"{OUT}/f0.png")
    return lv, got, clean
CW, CH = 10, 8                                            # the clouds repeat only after so many tiles: wider than any screen
def clouds():                                             # (height 0-1, light) of a sheet of clouds that closes on itself
    r = np.random.default_rng(23); W, H = CW * T, CH * T; X, Y = np.meshgrid(np.arange(W, dtype=float), np.arange(H, dtype=float))
    def layer(cx, cy, x, y):
        g = r.random((cy, cx)); u, v = (x / W * cx) % cx, (y / H * cy) % cy; i, j = u.astype(int) % cx, v.astype(int) % cy; q = lambda t: t * t * t * (t * (t * 6 - 15) + 10); a, b = q(u - np.floor(u)), q(v - np.floor(v)); i1, j1 = (i + 1) % cx, (j + 1) % cy
        return (g[j, i] * (1 - a) + g[j, i1] * a) * (1 - b) + (g[j1, i] * (1 - a) + g[j1, i1] * a) * b
    def fbm(cx, cy, x, y, n): return sum(layer(cx << k, cy << k, x, y) * .5 ** k for k in range(n)) / sum(.5 ** k for k in range(n))
    def domes(cx, cy, x, y):                              # round backs side by side, each before or behind the next
        jx, jy, jr = r.random((cy, cx)), r.random((cy, cx)), r.random((cy, cx)); u, v = x / W * cx, y / H * cy; i, j = np.floor(u).astype(int), np.floor(v).astype(int); o = np.zeros_like(x)
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1): a, b = i + di, j + dj; q = (b % cy, a % cx); d2 = (u - a - jx[q]) ** 2 + (v - b - jy[q]) ** 2; R = .72 + .5 * jr[q]; o = np.maximum(o, np.sqrt(np.clip(1 - d2 / (R * R), 0, 1)) * (.62 + .38 * jr[q]))
        return o
    dx, dy = (fbm(9, 8, X, Y, 3) - .5) * 60, (fbm(9, 8, X, Y, 3) - .5) * 44; x, y = X + dx, Y + dy
    big = fbm(6, 6, x, y, 3); h = big * .50 + domes(11, 11, x, y) * .27 + domes(25, 25, x, y) * .15 + domes(58, 56, x, y) * .07; h = np.argsort(np.argsort(h.ravel())).reshape(h.shape) / h.size      # (evenly spread: as much deep as high)
    soft = lambda q, n: q if not n else soft((q + np.roll(q, 1, 0) + np.roll(q, -1, 0) + np.roll(q, 1, 1) + np.roll(q, -1, 1)) / 5, n - 1)
    k = soft(h, 5) * 26; gx, gy = np.roll(k, -1, 1) - np.roll(k, 1, 1), np.roll(k, -1, 0) - np.roll(k, 1, 0); e = domes(17, 15, x, y) * .5 + domes(33, 27, x, y) * .32 + domes(66, 56, x, y) * .18; e = np.argsort(np.argsort(e.ravel())).reshape(e.shape) / e.size; return h, e, np.clip((gx * .5 + gy * .87) / np.sqrt(1.6 + gx * gx + gy * gy), -1, 1)
def mist():
    h, edge, lit = clouds(); t = (np.arange(T) + .5) / T; t = t * t * (3 - 2 * t); a, b = np.meshgrid(t, t); step = lambda x, lo, hi: (lambda q: q * q * (3 - 2 * q))(np.clip((x - lo) / (hi - lo), 0, 1))
    for cx in range(CW):
        for cz in range(CH):
            q = np.s_[cz * T:cz * T + T, cx * T:cx * T + T]; n, e, l = h[q], edge[q], lit[q]
            for m in range(1, 16):                        # bits: the corners not seen (1 left top, 2 right top, 4 left bottom, 8 right bottom)
                p = [(m >> k) & 1 for k in range(4)]; w = (p[0] * (1 - a) + p[1] * a) * (1 - b) + (p[2] * (1 - a) + p[3] * a) * b
                d = w + ((e - .5) * 1.25 + (n - .5) * .45) * np.sqrt(np.clip(4 * w * (1 - w), 0, 1));      # (nothing at a corner that is seen, all of it at one that is not: neighbours always meet)
                al = step(d, .44, .56); rim = step(d, .5, .95); v = np.clip((.12 * n + .07 * l + .04 * (1 - rim) + .07) / .30, 0, 1); under = step(d, .22, .47) * .46      # (their shadow lies on the land before them)
                x = np.where(al > .62, np.round(v * 47), np.where(al > .3, 48 + np.round(v * 15), 64 + np.round(under / .46 * 31))).astype("uint8"); g = Image.fromarray(x, "P"); g.putpalette(PAL[:, :3].tobytes()); g.save(f"{OUT}/f{m}_{cx}_{cz}.png", optimize=False, transparency=bytes(PAL[:, 3].tolist()))
def tones():                                              # one palette for all of them, so that no tile differs from the next: 48 of cloud, 16 of its thin edge, 32 of shadow
    ramp = lambda v: np.array((.555, .60, .635)) * (1 - v) + np.array((.815, .80, .765)) * v; c = [(*ramp(k / 47), 1) for k in range(48)] + [(*(ramp(k / 15) * .8), .82) for k in range(16)] + [(.10, .13, .15, k / 31 * .46) for k in range(32)]; return np.round(np.array(c) * 255).astype("uint8")
PAL = tones()
def marks():
    D, C = (30, 25, 26), (236, 224, 196)
    def new(): im = Image.new("RGBA", (24, 24)); return im, ImageDraw.Draw(im)
    def gem(n, col, dim=False):
        im, d = new(); d.polygon([(12, 2), (19, 12), (12, 22), (5, 12)], fill=D); d.polygon([(12, 4), (17, 12), (12, 20), (7, 12)], fill=col); d.polygon([(12, 8), (14, 12), (12, 16), (10, 12)], fill=tuple(int(c * .62) for c in col)); im.save(f"{OUT}/p_{n}.png")
    gem("ws", (124, 182, 194)); gem("ws0", (126, 124, 122))
    def disc(n, col, draw): im, d = new(); d.ellipse((3, 3, 20, 20), fill=D); d.ellipse((4, 4, 19, 19), fill=col); draw(d); im.save(f"{OUT}/p_{n}.png")
    disc("quest", (206, 164, 84), lambda d: (d.rectangle((11, 7, 12, 13), fill=D), d.rectangle((11, 15, 12, 16), fill=D))); disc("npc", (122, 142, 104), lambda d: (d.rectangle((10, 7, 13, 10), fill=C), d.rectangle((8, 12, 15, 16), fill=C))); disc("shop", (178, 120, 76), lambda d: (d.rectangle((8, 9, 15, 15), fill=C), d.rectangle((10, 7, 13, 8), fill=C), d.rectangle((11, 11, 12, 13), fill=D))); disc("place", (118, 112, 146), lambda d: d.polygon([(12, 6), (17, 16), (6, 16)], fill=C)); disc("flag", (160, 74, 60), lambda d: (d.rectangle((9, 7, 10, 17), fill=C), d.polygon([(11, 7), (16, 9), (11, 12)], fill=C)))
    f = ImageFont.truetype(FONT, 16)
    for n in range(2, 11): im, d = new(); d.ellipse((1, 1, 22, 22), fill=D); d.ellipse((2, 2, 21, 21), fill=(206, 190, 154)); d.ellipse((4, 4, 19, 19), fill=(66, 56, 54)); d.text((12, 12), str(n) if n < 10 else "9+", font=f, fill=C, anchor="mm"); im.save(f"{OUT}/p_n{n}.png")
    im, d = new(); d.ellipse((0, 0, 23, 23), outline=(250, 236, 196), width=2); im.save(f"{OUT}/p_sel.png")
    im, d = new(); d.ellipse((4, 4, 19, 19), outline=D, width=4); d.ellipse((5, 5, 18, 18), outline=(232, 190, 96), width=2); d.rectangle((11, 11, 12, 12), fill=(232, 190, 96)); im.save(f"{OUT}/p_goal.png")
    for k in range(16):
        big = Image.new("RGBA", (192, 192)); d = ImageDraw.Draw(big); a = k * math.pi / 8; q = lambda pts: [(96 + (x * math.cos(a) - y * math.sin(a)) * 8, 96 + (x * math.sin(a) + y * math.cos(a)) * 8) for x, y in pts]; d.polygon(q([(0, -11), (8, 9), (0, 5), (-8, 9)]), fill=D); d.polygon(q([(0, -9), (6.4, 7), (0, 3.6), (-6.4, 7)]), fill=(246, 240, 226)); d.polygon(q([(0, -5.6), (3.8, 4), (0, 2), (-3.8, 4)]), fill=(186, 68, 54)); im = big.resize((24, 24), Image.BOX); a_ = np.array(im); a_[..., 3] = np.where(a_[..., 3] > 110, 255, 0); Image.fromarray(a_).save(f"{OUT}/p_me{k}.png")
    for n, c in (("u_d", (28, 24, 27, 208)), ("u_dh", (74, 60, 52, 226)), ("u_b", (92, 72, 54, 226)), ("u_r", (150, 58, 46, 240)), ("u_rh", (182, 78, 60, 245)), ("u_g", (186, 150, 88, 235))): Image.new("RGBA", (4, 4), c).save(f"{OUT}/{n}.png")
    L = (232, 220, 194)
    for n, pts in (("plus", [(10, 4, 13, 19), (4, 10, 19, 13)]), ("minus", [(4, 10, 19, 13)])): im, d = new(); [d.rectangle(q, fill=L) for q in pts]; im.save(f"{OUT}/i_{n}.png")
    im, d = new(); d.ellipse((4, 4, 19, 19), outline=L, width=3); d.rectangle((10, 10, 13, 13), fill=L); im.save(f"{OUT}/i_me.png")
    im, d = new(); [d.rectangle((3 + k, 16 - 2 * k, 20 - k, 17 - 2 * k), fill=L) for k in range(0, 8)]; [im.rotate(a).save(f"{OUT}/i_{n}.png") for n, a in (("up", 0), ("left", 90), ("down", 180), ("right", 270))]
    LV = json.load(open(os.path.join(HERE, "tools/bosslevels.json"))); F = os.path.join(HERE, "arcania/add/rp/textures/bwc")
    for n in sorted(os.listdir(F)):
        s = Image.open(f"{F}/{n}").convert("RGBA").resize((40, 40), Image.BOX); im = Image.new("RGBA", (48, 48)); d = ImageDraw.Draw(im); dark = n.endswith("_x.png"); d.ellipse((1, 1, 46, 46), fill=D); d.ellipse((2, 2, 45, 45), fill=(112, 104, 100) if dark else (150, 60, 50)); d.ellipse((4, 4, 43, 43), fill=(58, 46, 48)); m = Image.new("L", (40, 40)); ImageDraw.Draw(m).ellipse((0, 0, 39, 39), fill=255); b = Image.new("RGBA", (40, 40), (58, 46, 48)); b.alpha_composite(s); im.paste(b, (4, 4), m); lab = Image.new("RGBA", (48, 60)); lab.paste(im, (0, 0)); k = n[:-4].removesuffix("_x")
        if k in LV: ImageDraw.Draw(lab).text((24, 52), f"Lv.{LV[k]}", font=ImageFont.truetype(FONT, 16), fill=(238, 228, 206), anchor="mm", stroke_width=1, stroke_fill=D)
        lab.save(f"{OUT}/b_{n}", optimize=True)
def tall():
    for n in os.listdir(OUT):
        if n.startswith("p_") and not n.startswith(("p_me", "p_sel")): i = Image.open(f"{OUT}/{n}"); o = Image.new("RGBA", (24, 30)); o.paste(i, (0, 0)); o.save(f"{OUT}/{n}")
if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT); marks(); tall()
    with ProcessPoolExecutor(3) as ex: j = ex.submit(mist); G = {l: (g, c) for l, g, c in ex.map(cut, [(l, *sys.argv[1:3]) for l in (2, 1, 0)])}; j.result()
    open(os.path.join(HERE, "arcania/add/bp/scripts/worldmap_data.js"), "w").write("// made by tools/maptiles.py: the tiles of the great map that are more than open sea, by level\nexport const TILES = [" + ", ".join(f'new Set("{" ".join(G[l][0])}".split(" "))' for l in (0, 1, 2)) + "];\n// (those that carry a region's name have a second picture without it)\nexport const BARE = {" + ", ".join(f'{l}: new Set("{" ".join(G[l][1])}".split(" "))' for l in (1, 2)) + "};\n")
    print({l: len(g) for l, g in G.items()}, sum(os.path.getsize(f"{OUT}/{f}") for f in os.listdir(OUT)) // 1024, "KB", len(os.listdir(OUT)))
