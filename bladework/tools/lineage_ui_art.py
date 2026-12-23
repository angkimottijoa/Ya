"""The surfaces of Line Age's windows (tools/lineage_ui.py lays them out): a woodblock print set in the game's own pixels - one texel to a unit of the interface, few flat colours, the slots and buttons
bevelled as Minecraft's are. An indigo picture over the whole screen, one sheet of paper at the right, a stroke of the brush for what is chosen. Nothing is a rounded card."""
import json, os
import numpy as np
from PIL import Image, ImageDraw
K = 4
PAPER, INK, INDIGO, SEA, VERM, OCHRE, FOAM = (229, 216, 188), (34, 31, 33), (20, 32, 52), (44, 74, 98), (164, 56, 40), (206, 156, 84), (196, 204, 196)
RARE = {1: (112, 116, 118), 2: (84, 124, 88), 3: (62, 100, 142), 4: (112, 78, 132), 5: (188, 122, 52)}
def noise(h, w, ch, cw, seed):                            # smooth noise, 0..1, about ch by cw blobs
    r = np.random.default_rng(seed); g = r.random((max(2, ch), max(2, cw))); return np.asarray(Image.fromarray((g * 65535).astype("int32"), "I").convert("F").resize((w, h), Image.BICUBIC), float) / 65535
def grain(h, w, seed): r = np.random.default_rng(seed); return r.normal(0, 1, (h, w)) * .5 + (noise(h, w, h // 3, w // 40 + 2, seed + 1) - .5) * 2.4      # (paper: fine specks and long fibres of the block)
def over(u, rgb, a): a = np.broadcast_to(a, u.shape[:2]); A = a + u[..., 3] * (1 - a); return np.dstack([(np.array(rgb, float) / 255 * a[..., None] + u[..., :3] * (u[..., 3] * (1 - a))[..., None]) / np.maximum(A, 1e-6)[..., None], A])
def tint(o, g, k): o = o.copy(); o[..., :3] = np.clip(o[..., :3] * (1 + g[..., None] * k), 0, 1); return o
none = lambda h, w: np.zeros((h, w, 4)); smooth = lambda v: np.clip(v, 0, 1) ** 2 * (3 - 2 * np.clip(v, 0, 1))
def cut(w, h, seed, wob=.45, d=0.0):                      # a plate cut by hand: straight, never quite (coverage)
    H, W = h * K, w * K; y, x = np.mgrid[0:H, 0:W] / K; n = lambda s, L: (noise(1, L, 2, L // 14 + 2, seed + s)[0] - .5) * 2 * wob
    return np.clip(np.minimum.reduce([y - .8 - d - n(1, W)[None, :], h - .8 - d - y - n(2, W)[None, :], x - .8 - d - n(3, H)[:, None], w - .8 - d - x - n(4, H)[:, None]]) * K + .5, 0, 1)
def stroke(w, h, seed, dry=.5):                           # one stroke of a wide brush, from left to right, running dry
    H, W = h * K, w * K; y, x = np.mgrid[0:H, 0:W].astype(float); y /= H; x /= W; hair = noise(H, W, H // 3, 5, seed); hair2 = noise(H, W, H // 2, 3, seed + 5)
    start = .012 + .05 * noise(1, H, 2, H // 7, seed + 1)[0][:, None]; end = .99 - .16 * noise(1, H, 2, H // 4, seed + 2)[0][:, None] * dry * 2; top = .07 + .07 * noise(1, W, 2, 9, seed + 3)[0][None, :]; bot = .93 - .07 * noise(1, W, 2, 8, seed + 4)[0][None, :]
    a = np.clip((x - start) * W / 3, 0, 1) * np.clip((end - x) * W / 5, 0, 1) * np.clip((y - top) * H / 1.6, 0, 1) * np.clip((bot - y) * H / 1.6, 0, 1)
    return a * np.clip(1 - np.clip((x - .45) / .55, 0, 1) * dry * 3.4 * np.clip(hair * .6 + hair2 * .4 - .40, 0, 1) * 2, 0, 1)
def picture(W, H, seed=7):                                # the ground of every window: night sea and a far mountain, in few flat inks
    y, x = np.mgrid[0:H, 0:W].astype(float); u, v = x / W, y / H; o = none(H, W); sky = smooth(v / .62)[..., None]; c = np.array((13, 21, 37)) * (1 - sky) + np.array((37, 60, 80)) * sky; o[..., :3] = c / 255; o[..., 3] = 1
    band = lambda yy, k: noise(1, W, 2, k, seed + int(yy * 999))[0]
    o = over(o, (52, 80, 98), np.clip(noise(H, W, 26, 3, seed + 2) - .60, 0, 1) * 1.5 * np.exp(-((v - .34) / .16) ** 2))          # long mists, wiped along the block
    peak = .47 + np.abs(u - .30) ** .82 * .62 + (noise(1, W, 2, 40, 3)[0] - .5) * .02; m = np.clip((v - peak) * H / 1.5, 0, 1) * np.clip((.70 - v) / .16, 0, 1); o = over(o, (25, 42, 62), m)
    snow = np.clip((v - peak) * H / 1.5, 0, 1) * np.clip((.535 + .045 * noise(1, W, 2, 60, 4)[0] - v) * H / 2, 0, 1); o = over(o, (92, 116, 124), snow * .55)
    for i in range(7):                                    # swells, nearer and darker, each with the few long lines of its back
        b = .665 + i * .052; amp = .010 + .007 * i; ph = seed * 1.7 + i * 2.1; f = 3.4 - .32 * i; s = np.sin(u * f * 6.283 + ph); crest = b - amp * (1.6 * np.maximum(s, 0) ** 1.6 - .5 * np.maximum(-s, 0)) - amp * .5 * np.sin(u * 6.283 * 1.3 + ph)
        k = i / 6; o = over(o, tuple((1 - k) * np.array((40, 68, 90)) + k * np.array((15, 27, 45))), np.clip((v - crest) * H / 1.4, 0, 1)); o = over(o, (112, 138, 142), np.clip(1 - np.abs((v - crest) * H - 1.4) / (1.1 + .9 * np.maximum(s, 0)), 0, 1) * (.50 - .035 * i))
        for q in (1, 2, 3): line = crest + q * (.0085 + .0016 * i) * (1 + .5 * s); br = np.clip(noise(1, W, 2, 34, seed + i * 9 + q)[0] * 2.6 - .9, 0, 1); o = over(o, (92, 122, 132), np.clip(1 - np.abs(v - line) * H / 1.0, 0, 1) * br * (.30 - .06 * q))
    return tint(o, grain(H, W, seed), .045)
def paper(w, h, seed=21, edge=True):
    H, W = h * K, w * K; o = over(none(H, W), PAPER, cut(w, h, seed, .5) if edge else 1); f = noise(H, W, H // 2, W // 30 + 2, seed) - .5; return tint(tint(o, grain(H, W, seed), .022), f, .07)
def dots(o, step=14, k=K):                                # to the game's pixels: k by k averaged, colours in steps, edges hard
    h, w = o.shape[0] // k * k, o.shape[1] // k * k; q = o[:h, :w].reshape(h // k, k, w // k, k, 4); a = q[..., 3].mean((1, 3)); c = (q[..., :3] * q[..., 3:]).mean((1, 3)) / np.maximum(a, 1e-6)[..., None]
    c = np.round(c * 255 / step) * step / 255; a = np.where(a < .3, 0, np.where(a > .8, 1, np.round(a * 5) / 5)); return np.dstack([c.clip(0, 1), a])
def bevel(o, up, down, line=None, deep=1):                # light above and left, dark below and right (texels)
    o = o.copy(); c = lambda v: np.array([*np.array(v[:3]) / 255, 1]); i = 1 if line else 0; h, w = o.shape[:2]
    if line: o[0, :] = o[-1, :] = o[:, 0] = o[:, -1] = c(line); o[0, 0] = o[0, -1] = o[-1, 0] = o[-1, -1] = 0
    o[i, i:w - i] = c(up); o[i:h - i, i] = c(up); o[h - i - deep:h - i, i:w - i] = c(down); o[i + 1:h - i, w - i - 1] = c(down); return o
def shade(c, k): return tuple(int(max(0, min(255, v * k))) for v in c)
def build(out):
    os.makedirs(out, exist_ok=True)
    def save(n, o, ns=None, step=14, k=K):                # (k = 0: it is in texels already)
        o = dots(o, step, k) if k else o; im = Image.fromarray((o * 255 + .5).clip(0, 255).astype("uint8"), "RGBA"); im.save(os.path.join(out, n + ".png"), optimize=True)
        if ns: json.dump({"nineslice_size": ns, "base_size": [im.width, im.height]}, open(os.path.join(out, n + ".json"), "w"))
    flat = lambda w, h, c, s, k=.05: tint(over(none(h, w), c, 1), np.round(grain(h, w, s) * 1.2) / 1.2, k)
    save("picture", picture(960, 600), step=9, k=2)
    # the sheet at the right: paper, its left edge torn, its head washed with indigo whose lower edge the brush left open
    W, H = 180, 341; o = dots(paper(W, H, edge=False), 7); x = np.mgrid[0:H, 0:W][1]; left = np.round(1 + 3 * noise(1, H, 2, 60, 31)[0])[:, None]; o[..., 3] = x >= left; o[(x == left)] = (*np.array(shade(PAPER, .62)) / 255, 1); o[(x == left + 1)] = (*np.array(shade(PAPER, 1.1)).clip(0, 255) / 255, 1); save("sheet", o, k=0)
    W, H = 180, 66; w, h = W * K, H * K; y, x = np.mgrid[0:h, 0:w].astype(float); low = h * (.80 + .07 * noise(1, w, 2, 12, 42)[0] + .13 * (noise(1, w, 2, 90, 43)[0] - .5)); o = over(none(h, w), INDIGO, np.clip((low - y) / 4, 0, 1)); g = smooth(y / h)[..., None]; o[..., :3] = (np.array((21, 34, 55)) * (1 - g) + np.array((50, 82, 104)) * g) / 255; o = tint(o, grain(h, w, 44), .06); save("sheet_head", o, step=8)
    save("paper", bevel(flat(32, 32, PAPER, 22, .006), shade(PAPER, 1.08), shade(PAPER, .72), INK, 2), 5, k=0); save("foot", over(none(4, 4), (231, 217, 189), 1), k=0)
    ln = noise(1, 120, 2, 24, 51)[0]
    for n, c in (("rule", FOAM), ("rule_ink", INK)): o = none(1, 120); o[0, :, :3] = np.array(c) / 255; o[0, :, 3] = np.where((np.arange(120) < 6) | (np.arange(120) > 112), .2, np.where(ln > .75, .3, .55)); save(n, o, k=0)
    # strokes: what is chosen, what the finger is on
    for n, c, a, s, dr in (("tab_on", VERM, 1, 61, .5), ("tab_hot", FOAM, .2, 62, .5), ("row_on", VERM, 1, 63, .42), ("row_hot", FOAM, .2, 64, .42)): t = stroke(150 if "row" in n else 84, 30 if "row" in n else 26, s, dr); save(n, tint(over(none(*t.shape), c, t * a), noise(*t.shape, t.shape[0] // 4, 4, s + 1) - .5, .30), step=12)
    # buttons, as the game's own: a dark line around, light from above, a thick lower lip (pressed: the lip is gone)
    def slip(n, c, s, down=False): o = bevel(flat(60, 24, c, s), shade(c, .8 if down else 1.28), shade(c, 1.1 if down else .66), (12, 12, 16), 1 if down else 3); save(n, o, [4, 3, 4, 5], k=0)
    P = (212, 196, 162); slip("btn", P, 71); slip("btn_hot", (236, 224, 194), 71); slip("btn_down", (184, 168, 136), 71, True); slip("pri", (44, 72, 104), 72); slip("pri_hot", (64, 100, 138), 72); slip("pri_down", (30, 50, 74), 72, True); slip("dng", VERM, 73); slip("dng_hot", (196, 82, 58), 73); slip("say", (30, 44, 66), 74); slip("say_hot", VERM, 74)
    # slots, sunk into the board as a chest's are; the rare ones lie on their own colour, a slip of paper below carries the number
    def cell(c, s): o = over(none(160, 160), tuple(np.array(c) * .42 + np.array((14, 20, 30)) * .4), 1); y = np.mgrid[0:160, 0:160][0] / 160; o = over(o, c, smooth(y * 1.25 - .1) * .85); o = over(o, FOAM, np.clip(noise(160, 160, 40, 4, s) - .62, 0, 1) * .5); o = dots(tint(o, grain(160, 160, s), .05), 12); o[30:] = dots(paper(40, 40, s, False), 8)[30:]; o[30] = (*np.array(shade(c, .45)) / 255, 1); return bevel(o, shade(c, .34), shade(c, 1.35), None)
    for r, c in RARE.items(): save(f"cell_r{r}", cell(c, 80 + r), k=0)
    save("cell", cell((58, 74, 92), 80), k=0); save("slot", bevel(flat(24, 24, (22, 33, 50), 90, .06), (9, 14, 23), (74, 98, 118), None), 3, k=0); save("cell_hot", over(none(8, 8), (255, 255, 255), .2), k=0)
    o = none(42, 42); o[:2] = o[-2:] = (1, .96, .84, 1); o[:, :2] = o[:, -2:] = (1, .96, .84, 1); o[2, 2:-2] = o[-3, 2:-2] = (*np.array(OCHRE) / 255, 1); o[2:-2, 2] = o[2:-2, -3] = (*np.array(OCHRE) / 255, 1); o[[0, 0, -1, -1], [0, -1, 0, -1]] = 0; save("cell_on", o, 4, k=0)
    save("tile", bevel(flat(32, 32, (28, 42, 63), 92, .06), (62, 86, 106), (12, 19, 31), (9, 13, 22), 2), 5, k=0); save("tile_on", bevel(flat(32, 32, VERM, 93, .07), shade(VERM, 1.35), shade(VERM, .6), (24, 10, 10), 2), 5, k=0)
    def mark(rows, c, dark): h, w = len(rows), len(rows[0]); o = none(h + 1, w + 1); M = np.array([[ch == "#" for ch in r] for r in rows]); o[1:, 1:][M] = (*np.array(dark) / 255, 1); o[:-1, :-1][M] = (*np.array(c) / 255, 1); return o
    X = ["##.....##", "###...###", ".###.###.", "..#####..", "...###...", "..#####..", ".###.###.", "###...###", "##.....##"]; Bk = [".....##", "....###", "...###.", "..###..", ".###...", "###....", ".###...", "..###..", "...###.", "....###", ".....##"]
    save("i_x", mark(X, PAPER, (10, 14, 22)), k=0); save("i_back", mark(Bk, PAPER, (10, 14, 22)), k=0); save("i_go", mark([r[::-1] for r in ["...##", "..##.", ".##..", "##...", ".##..", "..##.", "...##"]], PAPER, (10, 14, 22)), k=0)
    for n, c in (("sq", (34, 52, 76)), ("sq_hot", VERM)): save(n, bevel(flat(22, 22, c, 95), shade(c, 1.45), shade(c, .55), (9, 12, 20), 2), 5, k=0)
    y, x = np.mgrid[0:64, 0:256]; r = np.hypot(x / 127.5 - 1, y / 31.5 - 1); save("stand", over(none(64, 256), (8, 13, 22), np.clip(1.05 - r, 0, 1) ** .6 * .8), step=8, k=2)
    w, h = 960, 320; y, x = np.mgrid[0:h, 0:w].astype(float); top = h * (.17 + .11 * noise(1, w, 2, 9, 98)[0] + .06 * noise(1, w, 2, 90, 99)[0]); a = np.clip((y - top) / 9, 0, 1); hair = noise(h, w, 80, 6, 100); a *= np.clip(.93 - np.clip(hair - .55, 0, 1) * 2.4 * np.clip(1 - (y - top) / 90, 0, 1), 0, 1); save("wash", tint(over(none(h, w), (15, 23, 38), a), grain(h, w, 101), .06), step=6, k=2)
    save("dim", over(none(4, 4), (8, 12, 20), .55), k=0)
def hud(ui, icons):                                       # on the screen while playing: slots sunk like the game's own, the bag's button; the bars of health and mana stay as they were
    put = lambda o, *names: [Image.fromarray((o * 255 + .5).clip(0, 255).astype("uint8"), "RGBA").save(os.path.join(ui, n + ".png"), optimize=True) for n in names]
    plate = lambda w, c, s, a=1.0: (lambda o: (o.__setitem__((..., 3), o[..., 3] * a), o)[1])(bevel(tint(over(none(w, w), c, 1), np.round(grain(w, w, s) * 1.2) / 1.2, .06), shade(c, .45), shade(c, 1.7), (9, 12, 20)))
    def on(n, o): b = none(n, n); k = (n - o.shape[0]) // 2; b[k:k + o.shape[0], k:k + o.shape[1]] = o; return b
    put(on(28, plate(25, (30, 43, 62), 110)), "rpg/hud/diamond_slot_idle", *[f"hotbar_{k}" for k in range(9)])
    o = none(28, 28); o[1:-1, 1:-1] = (1, .96, .84, 1); o[2:-2, 2:-2] = (*np.array(OCHRE) / 255, 1); o[3:-3, 3:-3] = 0; o[[1, 1, -2, -2], [1, -2, 1, -2]] = 0; put(o, "rpg/hud/diamond_slot_selected", "selected_hotbar_slot")
    for n, c in (("idle", (34, 52, 76)), ("hover", (52, 80, 112)), ("pressed", VERM)): put(on(42, bevel(tint(over(none(34, 34), c, 1), np.round(grain(34, 34, 111) * 1.2) / 1.2, .06), shade(c, 1.45), shade(c, .55), (9, 12, 20), 3)), "rpg/hud/diamond_button_" + n)
    b = np.asarray(icons.dots(icons.SET["bag"]().im), float) / 255; put(on(22, b), "rpg/hud/bag_glyph")
def quiet(out, theme):                                    # the restrained dress: one metal, thin lines, no torn paper, no loud plates ("ink": dark; "snow": light)
    dark = theme == "ink"; G = (201, 172, 118) if dark else (120, 92, 54); LINE = (104, 100, 92) if dark else (150, 144, 132); BASE = (13, 15, 20) if dark else (236, 233, 225); FILL = (22, 25, 32) if dark else (246, 244, 238); RED = (168, 84, 70)
    def save(n, o, ns=None): im = Image.fromarray((o * 255 + .5).clip(0, 255).astype("uint8"), "RGBA"); im.save(os.path.join(out, n + ".png"), optimize=True); j = os.path.join(out, n + ".json"); os.path.exists(j) and os.remove(j); ns and json.dump({"nineslice_size": ns, "base_size": [im.width, im.height]}, open(j, "w"))
    def box(w, h, c, a, line=None, la=1.0): o = over(none(h, w), c, a); e = np.ones((h, w)); e[1:-1, 1:-1] = 0; return over(o, line, e * la) if line else o
    steps = lambda v, n: np.round(v * n) / n
    o = picture(960, 600); lum = (o[..., :3] * (.3, .59, .11)).sum(-1, keepdims=True)
    if dark: o[..., :3] = (lum * .72 + o[..., :3] * .28) * .62 + np.array((8, 9, 13)) / 255
    else: v = np.clip((lum - .05) / .38, 0, 1); o[..., :3] = np.array((206, 205, 199)) / 255 + v * np.array((32, 30, 27)) / 255
    save("picture", dots(o, 5 if dark else 4, 2))
    y = np.linspace(0, 1, 341)[:, None]; o = none(341, 180); o = over(o, BASE, .82 if dark else .90); e = np.zeros((341, 180)); e[:, 0] = np.clip(np.minimum(y, 1 - y)[:, 0] * 5, 0, 1); save("sheet", over(o, G, steps(e, 8) * .8)); save("sheet_head", none(4, 4)); save("foot", over(none(4, 4), BASE, 1 if not dark else 1))
    save("paper", box(12, 12, BASE, .97, G, .8), 3); save("dim", over(none(4, 4), (6, 7, 10), .6))
    x = np.linspace(0, 1, 120)[None, :]; [save(n, over(none(1, 120), c, steps(np.clip(1.05 - x, 0, 1), 12) * a)) for n, c, a in (("rule", LINE, .8), ("rule_ink", LINE, .8))]
    def lit(w, h, a): g = steps(np.clip(1 - np.linspace(0, 1, w), 0, 1) ** 1.2, 14)[None, :]; o = over(none(h, w), G, np.repeat(g, h, 0) * a); e = np.zeros((h, w)); e[0] = e[-1] = g[0]; return over(o, G, e * (a * 2.6 if a < .3 else 1))
    save("tab_on", lit(84, 26, .26)); save("row_on", lit(150, 30, .24)); save("tab_hot", lit(84, 26, .10)); save("row_hot", lit(150, 30, .10))
    for n, c, a, l in (("btn", FILL, .9, LINE), ("btn_hot", G, .22, G), ("btn_down", G, .36, G), ("pri", G, 1, shade(G, 1.2)), ("pri_hot", shade(G, 1.13), 1, shade(G, 1.3)), ("pri_down", shade(G, .8), 1, G), ("dng", FILL, .9, RED), ("dng_hot", RED, .5, RED), ("say", BASE, .84, LINE), ("say_hot", shade(BASE, 1.6 if dark else .92), .95, G), ("tile", FILL, .78, LINE), ("tile_on", mixc(FILL, G, .28), .95, G), ("slot", FILL, .8, LINE), ("sq", BASE, .7, LINE), ("sq_hot", G, .35, G)): save(n, box(12, 12, c, a, l, 1 if l != LINE else .75), 3)
    y = np.linspace(0, 1, 40)[:, None]
    for n, c in (("cell", None), *((f"cell_r{r}", c) for r, c in RARE.items())):
        o = box(40, 40, FILL, .86, LINE, .6)
        if c: q = mixc(c, (128, 128, 128), .25); k = np.zeros((40, 40)); k[1:-1, 1:-1] = np.repeat(steps(np.clip(y * 1.5 - .5, 0, 1), 7), 40, 1)[1:-1, 1:-1]; o = over(o, q, k * .5); e = np.zeros((40, 40)); e[-2:, 1:-1] = 1; o = over(o, shade(q, 1.25), e)
        save(n, o)
    o = none(44, 44); e = np.zeros((44, 44)); e[1, 1:-1] = e[-2, 1:-1] = e[1:-1, 1] = e[1:-1, -2] = 1
    for a in (slice(0, 6), slice(-6, None)):
        for b in (0, -1): e[b, a] = e[a, b] = 1
    save("cell_on", over(o, shade(G, 1.15), e)); c = (232, 226, 212) if dark else (52, 48, 44)
    for n in ("i_x", "i_back", "i_go"): p = os.path.join(out, n + ".png"); a = np.asarray(Image.open(p), float) / 255; m = (a[..., :3].mean(-1) > .4) & (a[..., 3] > .5); save(n, over(none(*m.shape), c, m * 1.0))
    t = steps(np.clip(np.linspace(0, 1, 160) * 2.4, 0, 1) ** 1.1, 16)[:, None]; save("wash", over(none(160, 8), BASE, np.repeat(t, 8, 1) * .93)); y, x = np.mgrid[0:32, 0:128]; save("stand", over(none(32, 128), (0, 0, 0), steps(np.clip(1.05 - np.hypot(x / 63.5 - 1, y / 15.5 - 1), 0, 1), 5) * (.7 if dark else .22)))
def mixc(a, b, t): return tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
def hush(folder, theme):                                  # icons: most of their colour taken out, so that the things in the bag are what shines
    for d in ("icons", "quest", "forge"):
        for f in os.listdir(os.path.join(folder, d)):
            if d == "forge" and not f.startswith("node_"): continue
            p = os.path.join(folder, d, f); a = np.asarray(Image.open(p).convert("RGBA"), float) / 255; l = (a[..., :3] * (.3, .59, .11)).sum(-1, keepdims=True); w = np.array((1.06, 1.0, .88)); a = a.copy(); a[..., :3] = np.clip((l * w) * .80 + a[..., :3] * .20, 0, 1); Image.fromarray((a * 255 + .5).astype("uint8"), "RGBA").save(p, optimize=True)
if __name__ == "__main__":
    import sys; build(sys.argv[1])
