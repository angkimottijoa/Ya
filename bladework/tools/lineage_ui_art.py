"""The surfaces of Line Age's windows (tools/lineage_ui.py lays them out): a traveller's album in the game's own pixels, one texel to a unit of the interface. Sheets of cream paper with a brown edge, a brown
bar with a thread of gold over them, pictures taped on, red for what is chosen or to be pressed first. The game's own bag, chests and forms wear the same (vanilla)."""
import json, os
import numpy as np
from PIL import Image
LINE, BAR, WOOD, GOLD, PAPER, PALE, TAN, SAND, RED, INK = (50, 32, 26), (62, 43, 35), (94, 67, 54), (216, 162, 62), (236, 224, 198), (249, 242, 224), (214, 196, 160), (176, 150, 112), (180, 68, 48), (70, 45, 35)
RARE = {1: (150, 138, 118), 2: (98, 140, 84), 3: (74, 118, 168), 4: (132, 88, 158), 5: (196, 92, 48)}
none = lambda h, w: np.zeros((h, w, 4))
mix = lambda a, b, t: tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
shade = lambda c, k: tuple(max(0, min(255, v * k)) for v in c)
def fill(o, c, y0=0, y1=None, x0=0, x1=None, a=1.0): o[y0:y1, x0:x1] = (*(v / 255 for v in c), a); return o
def noise(h, w, ch, cw, seed): r = np.random.default_rng(seed); return np.asarray(Image.fromarray((r.random((max(2, ch), max(2, cw))) * 65535).astype("int32"), "I").convert("F").resize((w, h), Image.BICUBIC), float) / 65535
def box(w, h, c, line=None, top=None, low=None, lip=1, cut=1, a=1.0):      # a plate: its edge, a light thread above, a darker lip below, the corners off
    o = fill(none(h, w), c, a=a); i = 1 if line else 0
    if line: fill(o, line); fill(o, c, 1, h - 1, 1, w - 1, a)
    if top: fill(o, top, i, i + 1, i, w - i)
    if low: fill(o, low, h - i - lip, h - i, i, w - i)
    if cut: o[[0, 0, -1, -1], [0, -1, 0, -1]] = 0
    return o
def ring(o, c, d=0): h, w = o.shape[:2]; fill(o, c, d, d + 1, d, w - d); fill(o, c, h - d - 1, h - d, d, w - d); fill(o, c, d, h - d, d, d + 1); fill(o, c, d, h - d, w - d - 1, w - d); return o
def won():                                                # the seal set on what has been put down
    o = box(13, 13, RED, shade(RED, .5), shade(RED, 1.25), shade(RED, .75))
    for x, y in ((3, 6), (4, 7), (5, 8), (6, 7), (7, 6), (8, 5), (9, 4)): fill(o, PALE, y - 1, y + 1, x, x + 1)
    return o
def smudge(w, h, c, seed):                                # watercolour behind a picture: three flat washes, their edges uneven
    y, x = np.mgrid[0:h, 0:w]; r = np.hypot((x + .5) / w * 2 - 1, (y + .5) / h * 2 - 1) + (noise(h, w, 6, 7, seed) - .5) * .75; o = none(h, w)
    for k, (lim, m) in enumerate(((.86, .16), (.68, .30), (.46, .42))): o[r < lim] = (*(v / 255 for v in mix((246, 238, 218), c, m)), 1)
    return o
def write(folder, n, o, ns=None):
    im = Image.fromarray((o * 255 + .5).clip(0, 255).astype("uint8"), "RGBA"); os.makedirs(os.path.dirname(os.path.join(folder, n)), exist_ok=True); im.save(os.path.join(folder, n + ".png"), optimize=True); j = os.path.join(folder, n + ".json")
    if ns is not None: json.dump({"nineslice_size": ns, "base_size": [im.width, im.height]}, open(j, "w"))
    elif os.path.exists(j): os.remove(j)
def _board(): o = box(14, 14, PAPER, LINE); ring(o, PALE, 1); fill(o, SAND, 12, 13, 1, 13); o[1, 1] = o[1, -2] = o[-2, 1] = o[-2, -2] = o[0, 5]; return o
BTN = {"btn": (WOOD, 1), "btn_hot": (shade(WOOD, 1.22), 1), "btn_down": (shade(WOOD, .8), 0), "pri": (RED, 1), "pri_hot": (shade(RED, 1.14), 1), "pri_down": (shade(RED, .8), 0), "dng": ((122, 58, 46), 1), "dng_hot": (RED, 1), "tab": (WOOD, 1), "tab_hot": (shade(WOOD, 1.22), 1), "tab_on": (RED, 1)}
def press(c, up): return box(12, 12, c, LINE, shade(c, 1.26 if up else .8), shade(c, .66 if up else 1.1), 2 if up else 1)
def cell(n, c=None, h=None): o = box(n, h or n, mix(TAN, c, .30) if c else (206, 186, 148), mix(SAND, c, .85) if c else SAND, None, mix(PALE, c, .45) if c else (226, 210, 176), cut=0); return fill(o, mix(SAND, c, .75) if c else (186, 162, 122), 1, 2, 1, -1)
def build(out):
    s = lambda n, o, ns=None: write(out, n, o, ns); flat = lambda c, a=1.0: fill(none(4, 4), c, a=a)
    s("dim", flat((16, 10, 8), .84)); s("veil", flat((16, 10, 8))); s("veil_paper", flat(PAPER)); s("paper", flat(PAPER)); s("foot_line", flat(SAND)); s("rule", flat(LINE)); s("gold", flat(GOLD)); s("stripe", flat(shade(PAPER, .955))); s("board", _board(), 4)
    r = np.random.default_rng(5); g = none(360, 480); v = r.random((360, 480)); fill(g, SAND, a=0); g[v < .018] = (*(c / 255 for c in SAND), .22); g[v > .985] = (*(c / 255 for c in PALE), .75); s("grain", g)      # the specks of the paper: laid at their own size, never drawn out
    o = box(12, 26, BAR, None, shade(WOOD, 1.1), None, cut=0); fill(o, GOLD, 24, 25); fill(o, LINE, 25, 26); s("bar", o, [3, 3, 3, 3])
    o = none(23, 30); [fill(o, WOOD, y, y + 1, 0, 28 - y) for y in range(23)]; [fill(o, shade(WOOD, 1.2), y, y + 1, 27 - y, 28 - y) for y in range(23)]; s("bar_lit", o, [2, 2, 28, 2])
    for n, (c, up) in BTN.items(): s(n, press(c, up), [3, 3, 3, 4])
    s("sq", press(WOOD, 1), [3, 3, 3, 4]); s("sq_hot", press(RED, 1), [3, 3, 3, 4])
    s("chip", box(12, 12, (46, 30, 25), LINE, (34, 22, 18), shade(WOOD, 1.05)), 3)
    s("row", box(12, 12, PALE, SAND, None, TAN), 3); s("row_hot", box(12, 12, (255, 249, 234), GOLD, None, TAN), 3); o = box(12, 12, (253, 236, 184), GOLD, (255, 246, 214), (232, 198, 120)); s("row_on", o, 3)
    s("cell", cell(30)); s("cell_hot", ring(cell(30), GOLD)); s("slot_hot", ring(cell(12), GOLD), 2); [s(f"cell_r{k}", cell(30, c)) for k, c in RARE.items()]; s("cell_r0", none(4, 4)); s("slot_r0", none(4, 4)); s("slot", cell(12), 2); [s(f"slot_r{k}", cell(12, c), 2) for k, c in RARE.items()]; s("cell_on", ring(ring(none(12, 12), (150, 52, 34)), (255, 232, 160), 1), 3)
    s("hot", cell(12, (60, 40, 32)), 2)
    # a picture on the album's page: white rim, wash of colour, two strips of tape
    s("stage", box(8, 8, TAN, None, None, None, cut=0)); o = box(20, 20, (246, 238, 218), None, cut=0); ring(o, (255, 252, 244)); ring(o, (255, 252, 244), 1); q = none(21, 21); fill(q, (120, 92, 62), 1, 21, 1, 21, .45); q[:20, :20] = o; s("photo", q, [3, 3, 4, 4])
    o = fill(none(5, 16), (222, 196, 134), a=.92); fill(o, (236, 216, 164), 0, 1, a=.92); s("tape", o); s("won", won()); s("wash", smudge(48, 34, (120, 150, 172), 3)); s("wash_warm", smudge(48, 34, (206, 140, 84), 8))
    for n, on in (("tile", 0), ("tile_hot", 1), ("tile_on", 2)): s(n, box(12, 12, (PALE, (255, 249, 234), (253, 236, 184))[on], (SAND, GOLD, GOLD)[on], None, (TAN, TAN, (232, 198, 120))[on]), 3)
    s("tile_stage", flat(TAN)); q = none(21, 21); fill(q, (120, 92, 62), 1, 21, 1, 21, .45); w = none(20, 20); fill(w, (246, 238, 218)); ring(w, (255, 252, 244)); ring(w, (255, 252, 244), 1)      # a small picture's frame, whole: its shadow, rim, wash and tapes in one (they were four pictures on each of fifteen cards)
    k = none(40, 50); fill(k, (120, 92, 62), 3, 38, 1, 50, .45); fill(k, (255, 252, 244), 2, 37, 0, 49); fill(k, (246, 238, 218), 4, 35, 2, 47); m = smudge(40, 28, (120, 150, 172), 3); k[6:34, 5:45] = np.where(m[..., 3:] > 0, m, k[6:34, 5:45])
    for x in (7, 27): fill(k, (222, 196, 134), 0, 5, x, x + 16, .92); fill(k, (236, 216, 164), 0, 1, x, x + 16, .92)
    s("tile_photo", k)
    # the bag's window
    o = box(16, 16, (56, 38, 31), LINE, cut=0); ring(o, GOLD, 1); ring(o, (40, 26, 21), 2); s("frame", o, 4)
    y, x = np.mgrid[0:12, 0:48]; r = np.hypot((x + .5) / 24 - 1, (y + .5) / 6 - 1); o = none(12, 48); o[r < 1] = (*(c / 255 for c in GOLD), 1); o[r < .84] = (*(c / 255 for c in (104, 72, 52)), 1); s("stand", o)
    o = none(13, 60); fill(o, WOOD); fill(o, shade(WOOD, .66), 12, 13); fill(o, GOLD, x1=2); [o.__setitem__((y, slice(60 - (6 - abs(y - 6)), 60)), 0) for y in range(13)]; s("ribbon", o, [4, 2, 8, 2])
    y, x = np.mgrid[0:35, 0:35]; r = abs(x - 17) + abs(y - 17); o = none(35, 35)
    for lim, c in ((17, LINE), (16, GOLD), (14, LINE), (13, (146, 48, 36))): o[r <= lim] = (*(v / 255 for v in c), 1)
    o[(r <= 13) & (y < 14) & (r > 11)] = (*(v / 255 for v in (186, 78, 58)), 1); s("level", o)
    for n, c in (("a", (206, 84, 68)), ("b", GOLD), ("c", (88, 130, 166))): o = box(12, 14, PALE, SAND, None, TAN, cut=0); fill(o, c, 0, 2); s("card_" + n, o, [3, 3, 3, 3])
    for k in range(21): m = fill(none(5, 122), (40, 26, 21)); w = 6 * k; w and fill(m, (104, 178, 78), 1, 4, 1, 1 + w); w and fill(m, (168, 218, 120), 1, 2, 1, 1 + w); s(f"meter_{k}", m)      # a gauge, by twentieths
    # a talk, and a window of the add-on that has no dress of its own
    s("say", box(12, 12, PALE, LINE, None, SAND, 2), [3, 3, 3, 4]); s("say_hot", box(12, 12, (253, 236, 184), LINE, None, GOLD, 2), [3, 3, 3, 4]); s("wood", ring(box(16, 16, BAR, LINE), shade(WOOD, 1.05), 1), 4)
    def mark(rows, c, dark): h, w = len(rows), len(rows[0]); o = none(h + 1, w + 1); M = np.array([[ch == "#" for ch in r] for r in rows]); o[1:, 1:][M] = (*np.array(dark) / 255, 1); o[:-1, :-1][M] = (*np.array(c) / 255, 1); return o
    X = ["##.....##", "###...###", ".###.###.", "..#####..", "...###...", "..#####..", ".###.###.", "###...###", "##.....##"]; B = [".....#", "...###", ".#####", "######", ".#####", "...###", ".....#"]
    s("i_x", mark(X, PALE, LINE)); s("i_back", mark(B, PALE, LINE)); s("i_go", mark([r[::-1] for r in B], RED, TAN))
NIGHT, THREAD = (26, 24, 24), (238, 226, 200)               # what lies on the world itself: dark glass and one thin cream line, never a brown board
def glass(w, h, a=.42, line=.62, cut=1, c=NIGHT, t=THREAD):
    """A sheet of dark glass: the world is seen through it. Its corners are off, its edge one cream line with a dark one outside (so that it reads on snow too)."""
    o = none(h, w); fill(o, c, a=a); ring(o, (12, 11, 11), 0); o[[0, -1], :, 3] = .55; o[:, [0, -1], 3] = .55; ring(o, t, 1); o[[1, -2], 1:-1, 3] = line; o[1:-1, [1, -2], 3] = line
    for k in range(cut + 1):
        for q in range(cut + 1 - k): o[[k, k, -1 - k, -1 - k], [q, -1 - q, q, -1 - q], 3] = 0
    for y, x in ((1, 1), (1, -2), (-2, 1), (-2, -2)): o[y, x] = (*(v / 255 for v in t), line)
    return o
COAL = (15, 13, 15)
def bars():
    """Health, mana, the way to the next level and the level itself: one plate that stands on the row of slots and is as wide as it. A picture for every hundredth, a dot to a unit: 208 x 23 (lineage_ui.py HP)."""
    X0, X1 = 26, 207; ROW = {"h": (1, 11), "m": (12, 19), "x": (20, 22)}; f = none(23, 208); full = lambda c: (*(v / 255 for v in c), 1)
    f[:, X0 - 1:X1 + 1] = (*(v / 255 for v in COAL), .92); f[0, [X0 - 1, X1]] = 0
    for y0, y1 in ROW.values(): f[y0:y1, X0:X1] = (.13, .115, .125, .72); f[y0, X0:X1] = (.05, .045, .05, .8)
    f[:, 2:X0 - 1] = (*(v / 255 for v in COAL), .92); f[1:22, 3:X0 - 1] = (.17, .145, .15, .82); f[1, 3:X0 - 1] = (.30, .26, .25, .85); f[21, 3:X0 - 1] = (.09, .08, .085, .9); f[[0, 22, 0, 22], [2, 2, 3, 3]] = 0; f[[1, 21], 2] = 0; f[[1, 21], 3] = (*(v / 255 for v in COAL), .92); yield "frame", f
    LOOK = {"h": ((226, 104, 92), (190, 48, 50), (176, 40, 46), (156, 32, 42), (120, 24, 36)), "m": ((122, 168, 210), (64, 112, 168), (56, 100, 156), (46, 84, 138), (34, 62, 108)), "x": ((250, 214, 124), (214, 160, 62))}
    for n in "hmtx":
        y0, y1 = ROW["h" if n == "t" else n]
        for k in range(101):
            o = none(23, 208); x = X0 + round((X1 - X0) * k / 100); H = y1 - y0
            for y in range(H) if x > X0 else ():
                c = (226, 176, 150) if n == "t" else LOOK[n][y] if n == "x" else LOOK[n][0] if y == 0 else LOOK[n][4] if y == H - 1 else LOOK[n][1 + min(2, (y - 1) * 3 // (H - 2))]; o[y0 + y, X0:x] = (*(v / 255 for v in c), .7 if n == "t" else 1)
            if n in "hm" and x > X0 + 1: o[y0:y1, x - 1] = full(shade(LOOK[n][0], 1.08))
            yield f"{n}{k:03}", o
    for n, r, c, a in (("low", "h", (255, 96, 76), .9), ("hit", "h", (255, 226, 206), .9), ("heal", "m", (180, 232, 190), .9)):
        y0, y1 = ROW[r]; o = none(23, 208); e = none(y1 - y0 + 2, X1 - X0 + 2); ring(e, c); e[..., 3] *= a; o[y0 - 1:y1 + 1, X0 - 1:X1 + 1] = e; yield n, o
def well():
    """One slot of the row (they stand 26 apart, so neighbours share a line): a hollow in the plate, not a frame."""
    o = none(28, 28); o[1:27, 1:28] = (*(v / 255 for v in COAL), .92); o[2:26, 2:27] = (.15, .135, .145, .66); o[2, 2:27] = (.05, .045, .05, .8); o[3, 2:27] = (.10, .09, .10, .72); o[25, 2:27] = (.30, .27, .27, .7); return o
def held_slot():
    """The one in the hand: gold, with a dark line round it."""
    o = none(28, 28); ring(o, COAL); ring(o, (246, 206, 112), 1); ring(o, (196, 136, 48), 2); o[1, 1:27] = (1, .93, .70, 1); o[3:25, 3:25] = (1, .84, .46, .13); o[[0, 0, -1, -1], [0, -1, 0, -1]] = 0; return o
def map_ring():
    """The small map's rim: a dark band with one thread of gold inside it, a mark at each quarter between the four letters."""
    h, w = 114, 121; yy, xx = np.mgrid[0:h, 0:w]; r = np.hypot(xx - (w - 1) / 2, yy - (h - 1) / 2); o = none(h, w); R = 55.6; put = lambda m, c, a: o.__setitem__(m, (*(v / 255 for v in c), a))
    put((r <= R) & (r > R - 8), COAL, 1); put((r <= R - 1) & (r > R - 6), (40, 35, 37), 1); put((r <= R - 6) & (r > R - 7), GOLD, .9)      # (shut: the painted map's corners end under it, minimap_paint.py)
    for a in (45, 135, 225, 315): put(np.abs(xx - (w - 1) / 2 - (R - 3.8) * np.sin(np.radians(a))) + np.abs(yy - (h - 1) / 2 + (R - 3.8) * np.cos(np.radians(a))) <= 2.2, (246, 206, 112), 1)
    return o
def map_square():
    o = none(114, 121); s = glass(112, 112, 0, .85); s[8:-8, 8:-8, 3] = 0; b = np.zeros((112, 112), bool); b[2:-2, 2:-2] = 1; b[7:-7, 7:-7] = 0; s[b] = (*(v / 255 for v in NIGHT), .62); o[1:113, 4:116] = s; return o
def hud(ui, icons):                                       # on the screen while playing: slots, buttons, the bars of health and mana, the small map's rim
    def on(n, o): b = none(n, n); k = (n - o.shape[0]) // 2; b[k:k + o.shape[0], k:k + o.shape[1]] = o; return b
    for n in ("rpg/hud/diamond_slot_idle", *[f"hotbar_{k}" for k in range(9)]): write(ui, n, well())
    for n in ("rpg/hud/diamond_slot_selected", "selected_hotbar_slot"): write(ui, n, held_slot())
    for n, a, l in (("idle", .5, .30), ("hover", .62, .6), ("pressed", .76, .9)): write(ui, "rpg/hud/diamond_button_" + n, on(42, glass(34, 34, a, l, 2)))
    for n, k in (("bag", "bag"), ("menu", "settings"), ("parry", "armor")): write(ui, f"rpg/hud/{n}_glyph", np.asarray(icons.dots(icons.SET[k]().im), float) / 255)
    for n, o in bars(): write(ui, "rpg/hp/" + n, o)
    mm = os.path.join(ui, "../minimap"); write(mm, "frame_rw", map_ring()); write(mm, "frame_sw", map_square())      # (w: the one everybody has)
def vanilla(ui, icons):                                   # the game's own bag, chests, furnaces: only their pictures change, never a line of how they work - so nothing of them can be lost
    s = lambda n, o, ns=None: write(ui, n, o, ns)
    for n in ("dialog_background_opaque", "dialog_background_opaque_overlap_bottom", "recipe_back_panel", "background_panel"): s(n, _board(), 4)
    c = cell(12); s("cell_image", c, 2); s("cell_image_normal", c, 2); s("cell_image_invert", cell(12, RED), 2); s("highlight_slot", fill(none(1, 1), (255, 236, 176), a=.55), 1)
    s("button_borderless_light", box(12, 12, PALE, LINE, None, SAND, 2), [3, 3, 3, 4]); s("button_borderless_lighthover", press(WOOD, 1), [3, 3, 3, 4])
    for n in ("button_borderless_lightpressed", "button_borderless_lightpressednohover"): s(n, press(RED, 0), [3, 3, 3, 4])
    for n, c in (("button_borderless_dark", WOOD), ("button_borderless_darkhover", shade(WOOD, 1.22)), ("button_borderless_darkpressed", RED)): s(n, press(c, 1), [3, 3, 3, 4])
    def tab(front, w, h, side):                           # the sheet's own colour where it is open, sand where it is not
        o = box(w, h, PAPER if front else TAN, LINE, PALE if front else (226, 210, 176), None)
        if side == "top": fill(o, PAPER if front else TAN, h - 1, h, 1, w - 1); o[-1, [0, -1]] = (*(v / 255 for v in LINE), 1); front or fill(o, LINE, h - 1, h)
        else: fill(o, PAPER if front else TAN, 1, h - 1, 0, 1); o[[0, -1], 0] = (*(v / 255 for v in LINE), 1); front or fill(o, LINE, 0, h, 0, 1)
        return o
    for k in ("Front", "Back"):
        for e in ("", "LeftMost", "RightMost", "Hover", "LeftMostHover", "RightMostHover"): s(f"TabTop{k}{e}", tab(k == "Front", 12, 11, "top"), 4)
        for e in ("", "TopMost", "BottomMost"): s(f"TabRight{k}{e}", tab(k == "Front", 11, 12, "right"), 4)
    for n, c, up in (("default", WOOD, 1), ("hover", RED, 1), ("pressed", shade(RED, .8), 0)):
        o = box(15, 15, c, LINE, shade(c, 1.26 if up else .8), shade(c, .66), 1)
        for k in range(7): o[4 + k, 4 + k] = o[4 + k, 10 - k] = (*(v / 255 for v in PALE), 1)
        s("close_button_" + n, o)
    f = box(16, 16, (56, 38, 31), LINE, cut=0); ring(f, GOLD, 1); s("player_preview_border", f, 3)
    for n, c in (("recipe_book_dark_button", WOOD), ("recipe_book_dark_button_pressed", RED), ("recipe_book_light_button", PALE), ("recipe_book_red_button", RED)): s(n, box(3, 3, c, LINE, cut=0), 1)
    s("recipe_book_item_bg", cell(5), 1)
    s("toolbar_background", box(10, 9, BAR, LINE, shade(WOOD, 1.1), None), 4); s("edit_box_indent", box(6, 6, (112, 84, 68), LINE, cut=0), 2); s("edit_box_indent_hover", box(6, 6, (128, 98, 80), GOLD, cut=0), 2)
    for n, c in (("", PALE), ("hover", (253, 236, 184)), ("pressed", GOLD), ("pressednohover", GOLD)): s("recipe_book_button_borderless_light" + n, box(4, 4, c, LINE, cut=0), 1)
    s("ScrollGutterWithBG", box(3, 3, TAN, SAND, cut=0), 1)
    for a, b in (("helmet", "e_head"), ("chestplate", "e_chest"), ("leggings", "e_legs"), ("boots", "e_feet"), ("shield", "e_off")): s("empty_armor_slot_" + a, icons.ghost(b))
if __name__ == "__main__":
    import sys; build(sys.argv[1])
