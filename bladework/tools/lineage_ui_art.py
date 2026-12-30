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
    o = fill(none(5, 16), (222, 196, 134), a=.92); fill(o, (236, 216, 164), 0, 1, a=.92); s("tape", o); s("wash", smudge(48, 34, (120, 150, 172), 3)); s("wash_warm", smudge(48, 34, (206, 140, 84), 8))
    for n, on in (("tile", 0), ("tile_hot", 1), ("tile_on", 2)): s(n, box(12, 12, (PALE, (255, 249, 234), (253, 236, 184))[on], (SAND, GOLD, GOLD)[on], None, (TAN, TAN, (232, 198, 120))[on]), 3)
    s("tile_stage", flat(TAN))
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
def hud(ui, icons):                                       # on the screen while playing: slots, the bag's button; the bars of health and mana stay as they were
    def on(n, o): b = none(n, n); k = (n - o.shape[0]) // 2; b[k:k + o.shape[0], k:k + o.shape[1]] = o; return b
    slot = box(25, 25, (52, 36, 30), (34, 22, 18), (42, 28, 23), shade(WOOD, 1.0), cut=0); slot[..., 3] *= .86
    for n in ("rpg/hud/diamond_slot_idle", *[f"hotbar_{k}" for k in range(9)]): write(ui, n, on(28, slot))
    o = ring(ring(none(28, 28), GOLD, 1), (255, 236, 176), 2)
    for n in ("rpg/hud/diamond_slot_selected", "selected_hotbar_slot"): write(ui, n, o)
    for n, c, up in (("idle", WOOD, 1), ("hover", shade(WOOD, 1.22), 1), ("pressed", RED, 0)): write(ui, "rpg/hud/diamond_button_" + n, on(42, box(34, 34, c, LINE, shade(c, 1.26), shade(c, .66), 2)))
    for n, k in (("bag", "bag"), ("menu", "settings"), ("parry", "armor")): write(ui, f"rpg/hud/{n}_glyph", np.asarray(icons.dots(icons.SET[k]().im), float) / 255)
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
