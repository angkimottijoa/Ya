"""Line Age's windows, laid out anew (JSON UI). The scripts still send the same marked buttons ([I] item, [T] tab, [C] chip, [S] head, [A] action, [ON] chosen, [R1-5] rarity ...),
so every menu of the add-on - the player's, the shops', the maker's tools - goes through ONE window here instead of the seven that were all built each time a form opened.
  Always in the same place: the bar on top (back at its left, the purses and X at its right), under it the sheets: tabs and the list on the left one, what is chosen on the right one with its buttons at the bottom."""
import json, os, re, shutil
import lineage_ui_art as art, lineage_ui_icons as icons
T = "textures/ui/bwl/"; COLL = "form_buttons"
RS = [f"[R{k}]" for k in range(0, 6)]
QS = ["[Q0]", "[Q1]", "[Q2]", "[Q3]", "[Q4]", "[QF]", "[QE]", "[QG]"]
WITH = {"[T]": ["[ON]"], "[C]": ["[SM]"], "[I]": ["[ON]", "[PT]", "[PH]", "[WON]", *RS, *QS], "[HI]": ["[I]", "[ON]", *RS], "[S]": ["[P]", "[SM]", "[PT]", "[PH]"], "[AW]": ["[PRI]", "[DNG]"], "[AL]": ["[PRI]", "[DNG]"], "[AR]": ["[PRI]", "[DNG]"], "[FL]": ["[ON]"], "[FR]": ["[ON]"], "[FT]": ["[OK]"], "[FG]": ["[NO]"]}      # the marks that can stand before a line's words (each one is a sum to do for every label: only those that can be there)
FLAGS = [f"[RPG:{m}]" for m in "GHLQDJKF"] + ["[GEAR_INFO]", "[HOME]", "[BT]", "[NEW]", "[SWP]", "[LONG]", "[NT]", "[NI]", "[PICK]", "[HUB]"]
def minus(v, words):
    for w in words: v = f"({v} - '{w}')"
    return v
CREAM, INK, SOFT, OCHRE, WARN = [.98, .95, .87], [.25, .165, .125], [.47, .37, .29], [.98, .84, .52], [.66, .16, .10]      # on brown and red; on paper; on paper, less; a name on brown; danger
def at(a, x=0, y=0): return {"anchor_from": a, "anchor_to": a, "offset": [x, y]}
def pic(t, size, a="center", x=0, y=0, layer=1, **k): return {"type": "image", "texture": t if t.startswith(("$", "textures")) else T + t, "size": size, "keep_ratio": False, **at(a, x, y), "layer": layer, **k}      # (the game keeps a picture's own proportions unless told not to: a line 4 x 1 stretched over a window came out 4 long)
def panel(size, kids, a="top_left", x=0, y=0, layer=1, **k): return {"type": "panel", "size": size, **at(a, x, y), "layer": layer, "controls": kids, **k}
TXT = {"binding_name": "#form_button_text", "binding_type": "collection", "binding_collection_name": COLL}
TITLE = {"binding_name": "#title_text"}
def view(src, to="#visible"): return {"binding_type": "view", "source_property_name": src, "target_property_name": to}
def has(m, v="#form_button_text"): return f"(not (({v} - '{m}') = {v}))"
def hasnt(m, v="#form_button_text"): return f"(({v} - '{m}') = {v})"
def when(m): return [TXT, view(has(m))]
def unless(m): return [TXT, view(hasnt(m))]
def title_is(*ms): return [TITLE, view("(" + " or ".join(has(m, "#title_text") for m in ms) + ")")]
def label(size, scale=1.0, col=INK, al="left", a="left_middle", x=0, y=0, layer=6, shadow=False, only=None, no=False, **k):
    return {"type": "label", "text": "#display", "localize": False, "shadow": shadow, "color": col, "size": size, "font_scale_factor": scale, "text_alignment": al, **at(a, x, y), "layer": layer,
            "bindings": [TXT, "MARKS"] + ([view((hasnt if no else has)(only))] if only else []), **k}
def icon(sz, a="center", x=0, y=0, layer=5):
    return {"type": "image", "size": [sz, sz], **at(a, x, y), "layer": layer, "bindings": [{"binding_name": "#form_button_texture", "binding_name_override": "#texture", "binding_type": "collection", "binding_collection_name": COLL},
            {"binding_name": "#form_button_texture_file_system", "binding_name_override": "#texture_file_system", "binding_type": "collection", "binding_collection_name": COLL}, view("(not ((#texture = '') or (#texture = 'loading')))")]}
def button(rest, hot, down=None, layer=2, **k):              # only its ground changes with the finger: the words and the picture stand once, beside it (three times over is what made windows slow to open)
    blank = {"type": "panel", "size": ["100%", "100%"]}; g = lambda t: pic(t, ["100%", "100%"], layer=0) if t else dict(blank)
    return {"$pressed_button_name": "button.form_button_click", "prevent_touch_input": True, "size": ["100%", "100%"], "focus_enabled": True, "sound_name": "random.click", "sound_volume": .5, "layer": layer,
            "bindings": [{"binding_type": "collection_details", "binding_collection_name": COLL}], "controls": [{"default": g(rest)}, {"hover": g(hot)}, {"pressed": g(down or hot)}], **k}
def entry(mark, size, kids, **k): return {"type": "panel", "size": size, "bindings": when(mark), "controls": kids, **k}
def each(ref, size, orient="vertical", **k):
    return {"type": "stack_panel", "orientation": orient, "size": size, "collection_name": COLL, "factory": {"name": "buttons", "control_ids": {"button": "@rpg_form." + ref}}, "bindings": [{"binding_name": "#form_button_contents", "binding_name_override": "#collection_length"}], **k}
def places():                                            # the table the scripts lay a form out by (uikit.js PLACE)
    w = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "arcania/add/bp/scripts/uikit.js"), encoding="utf-8").read(); return json.loads("{" + re.search(r"const PLACE = \{(.*?)\};", w, re.S)[1] + "}")
PLACE = places()
def fixed(ref, size, orient="vertical", mark=None, n=None, at_=0, cell=None, **k):      # the places of one kind of line, each built once as the one thing that can stand there (no list that goes through the whole form; no grid: a telephone put all its cells in one column)
    p = PLACE[mark or "[" + ref.upper().replace("_", "") + "]"]; n = n or p[1]
    return {"type": "stack_panel", "orientation": orient, "size": size, "collection_name": COLL, "controls": [{f"p{i}@rpg_form.{ref}": {"collection_index": p[0] + at_ + i, **({"size": cell} if cell else {})}} for i in range(n)], **k}
def lattice(ref, cols, rows, h, at_=0, size=None, always=False, **k):      # rows of cells; a row whose first place is empty takes no room
    row = lambda r: fixed(ref, ["100%", "100%"], "horizontal", "[I]", cols, at_ + r * cols, [f"{100 / cols:.4f}%", "100%"])
    return {"type": "stack_panel", "orientation": "vertical", "size": size or ["100%", "100%c"], "collection_name": COLL, "controls": [{f"r{r}": {"type": "panel", "size": ["100%", h], "controls": [{"c": row(r)}], **({} if always else {"collection_index": PLACE["[I]"][0] + at_ + r * cols, "bindings": when("[I]")})}} for r in range(rows)], **k}
def scroll(content, size=("100%", "100%"), a="top_left", x=0, y=0, layer=2):
    return {**at(a, x, y), "size": list(size), "$show_background": False, "$scrolling_content": "rpg_form." + content, "$scroll_size": [2, "100% - 4px"], "$scrolling_pane_size": ["100% - 5px", "100%"], "$scrolling_pane_offset": [0, 0], "$scroll_bar_right_padding_size": [0, 0], "clips_children": True, "layer": layer}
# Every size of screen: the picture and the black of the sheet run to the edges, all that is read or pressed stands in SAFE - on a tablet the whole width, on a long telephone set in from both ends (the camera's hole, the round corners)
SAFE = {"size": ["200%y", "100%"], "max_size": ["100%", "100%"]}
def safe(kids, layer=1, **k): return {"type": "panel", **SAFE, **at("center"), "layer": layer, "controls": kids, **k}
def veil(flag, size, a, x=0, y=0, tex="veil", layer=30, t="#title_text"): return pic(tex, size, a, x, y, layer, alpha=0, anims=["@rpg_form.fade"], bindings=[TITLE, view(has(flag, t))])      # what has changed comes out of the black (without the animation it is simply never there)
def settle(d):                                           # gives each label the sum for the marks its own kind of line can carry
    def walk(n, mark):
        if isinstance(n, dict):
            for b in n.get("bindings", []) if isinstance(n.get("bindings"), list) else []:
                for m in ("[T]", "[C]", "[I]", "[S]", "[AW]", "[AL]", "[AR]", "[HI]", "[HN]", "[HL]", "[HX]", "[HS1]", "[HS2]", "[HS3]", "[HK]", "[HW]", "[HJ]", "[FL]", "[FR]", "[FC]", "[FV]", "[FK]", "[FW]", "[FB]", "[FM]", "[FA]", "[FG]", "[FT]", "[FP]"):
                    if isinstance(b, dict) and mark is None and f"(not ((#form_button_text - '{m}')" in b.get("source_property_name", ""): mark = m
            if "MARKS" in n.get("bindings", []): k = [mark, *WITH.get(mark, [])] if mark else []; n["bindings"] = [view(minus("#form_button_text", k), "#display") if b == "MARKS" else b for b in n["bindings"]]
            for v in list(n.values()): walk(v, mark)
        elif isinstance(n, list): [walk(v, mark) for v in n]
    for k, v in d.items(): walk(v, None)
    return d
def build_form():
    d = {"namespace": "rpg_form", "fade": {"anim_type": "alpha", "easing": "out_quad", "duration": .18, "from": 1, "to": 0}}
    slide = lambda n, a, b, s=.14: d.__setitem__(n, {"anim_type": "offset", "easing": "out_cubic", "duration": s, "from": a, "to": b}) or [f"@rpg_form.{n}"]
    full = ["100%", "100%"]; t = "#title_text"; seen = lambda src: {"bindings": [TITLE, view(src)]}; hold = lambda h: {"gap": {"type": "panel", "size": ["100%", h]}}
    lit = lambda tex, **k: {"on": pic(tex, full, layer=3, bindings=when("[ON]"), **k)}
    def board(size, kids, a="top_left", x=0, y=0, layer=2, **k):      # a sheet of the album: its paper is one picture drawn out, its specks another that is not, clipped to the sheet
        return panel(size, [{"bg": pic("board", full, layer=0)}, {"specks": panel(["100% - 4px", "100% - 4px"], [{"g": pic("grain", [480, 360], "top_left", layer=0)}], "center", clips_children=True, layer=1)}, *kids], a, x, y, layer, **k)
    ribbon = lambda words, w, a="top_left", x=0, y=0: {"ribbon": pic("ribbon", [w, 13], a, x, y, layer=3, controls=[{"t": {"type": "label", "text": words, "localize": False, "shadow": False, "color": CREAM, "font_scale_factor": .9, "size": ["default", 10], **at("left_middle", 6, 0), "layer": 2}}])}
    def photo(ic, kids=(), size=("150%y", "100% - 7px"), tex="wash"):   # a picture taped to the page
        return panel(list(size), [{"p": pic("photo", full, layer=1)}, {"w": pic(tex, ["100% - 10px", "100% - 8px"], layer=2)}, {"t1": pic("tape", [16, 5], "top_left", 7, -2, layer=5)}, {"t2": pic("tape", [16, 5], "top_right", -7, -2, layer=5)}, *([{"icon": ic}] if ic else []), *kids], "center", 0, 1, 1)
    # -- what repeats
    d["tab"] = entry("[T]", ["100%", 24], [{"in": panel(["100%", 22], [{"btn@common.button": button("tab", "tab_hot")}, lit("tab_on"), {"icon": icon(16, "left_middle", 4, -1)}, {"name": label(["100% - 24px", "default"], .9, CREAM, max_size=["100% - 24px", 20], x=22, y=-1)}])}])
    d["chip"] = entry("[C]", ["100%c + 3px", 16], [{"box": pic("chip", ["100%c + 8px", 16], "left_middle", layer=0, controls=[{"row": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", 16], **at("left_middle", 4), "layer": 2, "controls": [{"icon": icon(12)}, {"gap": {"type": "panel", "size": [3, 12]}}, {"name": {**label(["default", 10], .9, CREAM), "layer": 3}}]}}])}])
    d["row"] = entry("[I]", ["100%", 38], [{"in": panel(["100%", 36], [{"btn@common.button": button("row", "row_hot")}, lit("row_on"), {"icon": icon(16, "left_middle", 8)}, {"name": label(["100% - 34px", "default"], .9, max_size=["100% - 34px", 36], x=30)}])}])
    held = lambda n, kids: {"type": "panel", "size": full, "controls": [{"in": {**panel(["100% - 1px", n], kids, "center", max_size=[n, n]), "bindings": [TXT, view(f"({has('[I]')} and {hasnt('[VOID]')})")]}}]}
    # (a cell's words begin "[I][R3]": the sixth letter is how rare it is, and names the picture - one, where five stood waiting in every cell)
    code = lambda pre: [{"r": {"type": "image", "texture": "#texture", "size": full, **at("center"), "layer": 1, "keep_ratio": False, "bindings": [TXT, view("(('%.6s' * #form_button_text) - ('%.5s' * #form_button_text))", "#code"), view(f"('{T}{pre}_r' + #code)", "#texture")]}}]
    rare = lambda pre: [{f"r{k}": pic(f"{pre}_r{k}", full, bindings=when(f"[R{k}]"))} for k in range(1, 6)]
    d["cell"] = held(30, [{"btn@common.button": button("cell", "cell_hot")}, *code("cell"), {"icon": icon(20, "center", 0, -2)}, {"count": label(["100% + 2px", 9], .85, CREAM, "right", "bottom_middle", x=-1, y=-2, layer=8, shadow=True)}, {"on": pic("cell_on", ["100% + 2px", "100% + 2px"], layer=7, bindings=when("[ON]"))}])
    d["mine"] = entry("[HI]", full, [{"in": panel(["100% - 1px", "100% - 1px"], [{"btn@common.button": button("slot", "slot_hot")}, *code("slot"), {"icon": icon(16)}, {"count": label(["100% - 2px", 9], .85, CREAM, "right", "bottom_middle", y=0, layer=8, shadow=True)}, {"on": pic("cell_on", ["100% + 1px", "100% + 1px"], layer=7, bindings=when("[ON]"))}], "center")}])
    d["tile"] = {"type": "panel", "size": full, "controls": [{"in": {**panel(["100% - 4px", "100% - 4px"], [{"btn@common.button": button("tile", "tile_hot")}, lit("tile_on"), {"stage": pic("tile_stage", ["100% - 4px", 38], "top_middle", 0, 2, layer=2, controls=[{"ph": photo({**icon(24), "bindings": icon(24)["bindings"][:2] + [TXT, view(f"((not ((#texture = '') or (#texture = 'loading'))) and {hasnt('[PT]')} and {hasnt('[PH]')})")]}, [{"shot": {**icon(33), "size": [42, 28], "keep_ratio": False, "bindings": icon(33)["bindings"][:2] + [TXT, view(f"((not ((#texture = '') or (#texture = 'loading'))) and {has('[PH]')})")]}}, {"face": {**icon(33), "bindings": icon(33)["bindings"][:2] + [TXT, view(f"((not ((#texture = '') or (#texture = 'loading'))) and {has('[PT]')})")]}}, {"won": pic("won", [12, 12], "bottom_right", 3, 3, layer=8, bindings=when("[WON]"))}], size=(50, 36))}])}, {"name": label(["100% - 6px", "default"], .92, max_size=["100% - 6px", 20], al="center", a="center", y=20)}], "center"), "bindings": when("[I]")}}]}
    def face(rest, hot, down, col): return [{"b@common.button": button(rest, hot, down)}, {"t": label(["100% - 6px", "default"], 1.0, col, "center", "center", y=-1, max_size=["100% - 6px", 21])}]
    for n in "wlr": m = f"[A{n.upper()}]"; d["act_" + n] = entry(m, ["100%", 25], [{"in": panel(["100%", 23], [{"b@common.button": {**button("btn", "btn_hot", "btn_down", layer=0), "controls": [{"default": pic("btn", full, layer=0)}, {"hover": pic("btn_hot", full, layer=3)}, {"pressed": pic("btn_down", full, layer=3)}]}}, {"first": pic("pri", full, layer=1, bindings=when("[PRI]"))}, {"danger": pic("dng", full, layer=1, bindings=when("[DNG]"))}, {"t": label(["100% - 6px", "default"], 1.0, CREAM, "center", "center", y=-1, max_size=["100% - 6px", 21])}])}])
    pictured = icon(1)["bindings"][:2] + [TXT, view(f"((not ((#texture = '') or (#texture = 'loading'))) and {hasnt('[P]')} and {hasnt('[PT]')} and {hasnt('[PH]')})")]
    portrait = pictured[:3] + [view(has('[PT]'))]; shot = pictured[:3] + [view(has('[PH]'))]
    doll = lambda size: {"me": {"type": "custom", "renderer": "live_player_renderer", "property_bag": {"#look_at_cursor": True}, "size": size, "layer": 6}}
    d["head"] = entry("[S]", full, [{"stage": panel(["100%", "100% - 21px"], [{"tan": pic("stage", full, layer=0)}, {"edge": pic("rule", ["100%", 1], "bottom_left", layer=1)}, {"ph": photo({**icon(1, layer=6), "size": ["100%y", "62%"], "bindings": pictured}, [{"face": {**icon(1, layer=6), "size": ["88%y", "88%"], "bindings": portrait}}, {"shot": {**icon(1, layer=6), "size": ["100% - 8px", "100% - 6px"], "keep_ratio": False, "bindings": shot}}, {"doll": panel([24, "100% - 6px"], [doll([20, 34])], "center", bindings=when("[P]"), layer=3)}])}], "top_left")},
        {"name": label(["100% - 12px", "default"], 1.25, a="bottom_left", x=7, y=-3, only="[SM]", no=True, max_size=["100% - 12px", 13])}, {"long": label(["100% - 12px", "default"], .95, a="bottom_left", x=7, y=-1, only="[SM]", max_size=["100% - 12px", 20])}])
    d["big"] = entry("[S]", full, [{"ph": photo({**icon(1, layer=6), "size": ["100%y", "56%"], "bindings": pictured}, [{"doll": panel([60, "100% - 10px"], [doll([50, 84])], "center", bindings=when("[P]"), layer=3)}], size=("100% - 24px", "72%"), tex="wash_warm")}])
    sq = lambda ic: [{"b@common.button": button("sq", "sq_hot", size=[22, 20])}, ic]
    d["close"] = entry("[CLOSE]", [26, 24], sq({"i": pic("i_x", [10, 10], y=-1, layer=6)})); d["back"] = entry("[BACK]", [26, 24], sq({"i": pic("i_back", [7, 8], y=-1, layer=6)}))
    d["set"] = entry("[HOME_SETTINGS]", [26, 24], sq({"i": icon(14, y=-1, layer=6)}))
    # -- the parts of the window
    d["tabs"] = fixed("tab", ["100%", "100%c"], mark="[T]", **at("top_left")); d["rows"] = fixed("row", ["100%", "100%c"], mark="[I]", n=30, **at("top_left"))
    d["cells"] = lattice("cell", 5, 6, 32, **at("top_left")); d["tiles"] = lattice("tile", 3, 5, 68, **at("top_left"))
    # a sheet's words: one label under the other, each weight in its own size (they are stacked, so however long one gets the next begins below it)
    said = lambda m, scale, col, top, bot: {"type": "panel", "size": ["100%", f"100%c + {top + bot}px"], "bindings": when(m), "controls": [{"t": {**label(["100% - 4px", "default"], scale, col, a="top_left", x=2, y=top), "bindings": [TXT, view(f"(#form_button_text - '{m}')", "#display")]}}]}
    d["said"] = {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], "bindings": when("[W"), "controls": [{"key": said("[W1]", 1.2, WARN, 0, 5)}, {"part": said("[W2]", 1.05, INK, 5, 3)}, {"text": said("[W3]", .95, SOFT, 0, 5)},
        {"bar": {"type": "panel", "size": ["100%", 12], "bindings": when("[WB]"), "controls": [{"i": {**icon(5), "keep_ratio": False, "size": ["100% - 6px", 5], **at("top_left", 2, 1)}}]}}]}
    d["words"] = {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], **at("top_left"), "controls": [{"top": {"type": "panel", "size": ["100%", 2]}}, {"all": fixed("said", ["100%", "100%c"], mark="[W]")}, {"room": {"type": "panel", "size": ["100%", 100]}}]}      # (room: so that the last lines can be drawn up from behind the buttons)
    chips = lambda w: {"chips": {**panel([w, 16], [{"c": fixed("chip", ["100%c", 16], "horizontal", "[C]", **at("right_middle"))}], "right_middle", -28, -1, 4), "clips_children": True}}
    words = lambda src, scale, col, **k: {"type": "label", "text": src, "localize": False, "shadow": False, "color": col, "font_scale_factor": scale, "size": ["default", 13], "layer": 5, **k}
    def bar(wallet="100% - 180px", emblem=True, x=32): return {"bar": pic("bar", ["100%", 26], "top_left", 0, 3, layer=3, controls=[{"lit": pic("bar_lit", ["46%", 23], "top_left", 1, 1, layer=1)}, *([{"mark": pic("textures/ui/rpg/icons/bag", [16, 16], "left_middle", 8, -1, layer=2)}] if emblem else []),
        {"title": {**words("#crumb", 1.25, CREAM), **at("left_middle", x, 0), "bindings": [TITLE, view(minus(t, FLAGS), "#crumb")]}}, chips(wallet)])}
    BODY = "100% - 36px"; body = lambda kids, **k: panel(["100%", BODY], kids, "top_left", 0, 33, 2, **k)
    middle = [{"grid": panel(full, [{"s_cells@common.scrolling_panel": scroll("cells")}], **seen(f"({has('[RPG:G]', t)} and {hasnt('[NI]', t)})"))}, {"tile": panel(full, [{"in": panel(full, [{"s_tiles@common.scrolling_panel": scroll("tiles")}], **seen(hasnt("[RPG:K]", t)))}], **seen(f"({hasnt('[RPG:G]', t)} and {hasnt('[RPG:L]', t)} and {hasnt('[RPG:Q]', t)})"))},
              {"list": panel(full, [{"in": panel(full, [{"s_rows@common.scrolling_panel": scroll("rows")}], **seen(hasnt("[NI]", t)))}], **seen(f"({hasnt('[RPG:G]', t)} and {hasnt('[RPG:H]', t)} and {hasnt('[RPG:J]', t)})"))},      # (only sums the game is known to do: three "or" inside an "and" came out false on a tablet, and the list was not there)
              {"none": panel(full, [{"b": fixed("big", full, mark="[S]", **at("top_left"))}], **seen(has("[NI]", t)))}]
    long = [TITLE, view(has("[LONG]", t))]; short = [TITLE, view(hasnt("[LONG]", t))]
    d["acts"] = fixed("act_w", ["100%", "100%c"], mark="[AW]", **at("top_left"))
    foot = lambda h, kids, b: pic("paper", ["100% - 6px", h], "bottom_middle", 0, -3, layer=24, bindings=b, controls=kids); edge = {"edge": pic("foot_line", ["100%", 1], "top_left", 0, 0, layer=1)}
    feet = [{"foot": foot("100%c + 6px", [{"in": {"type": "stack_panel", "orientation": "vertical", "size": ["100% - 8px", "100%c"], **at("top_middle", 0, 5), "layer": 2, "controls": [{"w": fixed("act_w", ["100%", "100%c"], mark="[AW]", n=4)}, {"two": {"type": "panel", "size": ["100%", "100%cm"], "controls": [{"l": fixed("act_l", ["50% - 1px", "100%c"], mark="[AL]", **at("top_left"))}, {"r": fixed("act_r", ["50% - 1px", "100%c"], mark="[AR]", **at("top_right"))}]}}]}}], short)}, {"foot_long": foot(88, [edge, {"s_acts@common.scrolling_panel": scroll("acts", ("100% - 6px", 82), "top_left", 4, 5)}], long)}]      # (more buttons than can stand still are drawn up and down in their own place, and never push the words out)
    right = [{"head": panel(["100% - 6px", "40%"], [{"h": fixed("head", full, mark="[S]", **at("top_left"))}], "top_middle", 0, 3, 3, clips_children=True)}, {"text@common.scrolling_panel": {**scroll("words", ("100% - 12px", "60% - 9px"), "top_left", 6, "40% + 5px", 3), "anims": slide("in_text", [12, "40% + 5px"], [6, "40% + 5px"], .16)}}, *feet]
    ground = {"sky": pic("dim", ["100% + 120px", "100% + 80px"], layer=0)}      # (past the edges: on a tablet or a telephone the game sets the whole window in from the screen's edge)
    rail = {"rail": {"type": "panel", "size": [80, "100%"], **seen(hasnt("[NT]", t))}}      # (its room; the sections themselves stand once for every window: `tabs` below)
    left = {"in": {"type": "stack_panel", "orientation": "horizontal", "size": ["100% - 12px", "100% - 12px"], **at("center"), "layer": 3, "controls": [rail, {"mid": panel(["fill", "100%"], middle)}]}}
    # -- the bag's window: the sections, what one is, what one wears and carries
    one = lambda m, size, kids, **k: entry(m, size, kids, **k)
    d["hn"] = one("[HN]", ["100%", 17], [{"t": label(["100%", "default"], .85, CREAM, max_size=["100%", 18])}]); d["hl"] = one("[HL]", [35, 35], [{"b": pic("level", [35, 35], layer=1)}, {"t": label([31, 11], 1.05, CREAM, "center", "center", y=1)}])
    d["hx"] = one("[HX]", ["100%", 18], [{"bar": {**icon(5), "keep_ratio": False, "size": ["100%", 5], **at("top_left")}}, {"k": words("EXP", .8, OCHRE, **at("bottom_left", 0, 1), size=[20, 10])}, {"t": label(["100% - 17px", 10], .8, CREAM, "right", "bottom_right", y=1)}])
    cards = [{f"c{k}": pic(f"card_{'abc'[k - 1]}", ["33.3% - 2px", "100%"], ("top_left", "top_middle", "top_right")[k - 1], layer=1, controls=[{"e": fixed(f"hs{k}", full, **at("top_left"))}])} for k in (1, 2, 3)]
    for k in (1, 2, 3): d[f"hs{k}"] = one(f"[HS{k}]", full, [{"i": icon(14, "top_middle", 0, 4)}, {"t": label(["100%", 18], .82, INK, "center", "bottom_middle", y=-3)}])
    d["hk"] = one("[HK]", ["100%", 13], [{"t": label(["100% - 4px", 10], .9, SOFT, x=3)}, {"u": pic("foot_line", ["100%", 1], "bottom_left", layer=1)}]); d["hw"] = one("[HW]", ["100%", 13], [{"t": label(["100% - 4px", 10], .9, INK, "right", "right_middle", x=-3)}, {"u": pic("foot_line", ["100%", 1], "bottom_left", layer=1)}])
    for k in (1, 2): d[f"hg{k}"] = one(f"[HG{k}]", ["33.3%", "100%"], [{"in": panel(["100% - 1px", "100% - 1px"], [{"btn@common.button": button("slot", "slot_hot")}, *rare("slot"), {"i": icon(16)}], "center", max_size=["100% - 1px", 27])}])
    d["hj"] = one("[HJ]", full, [{"p": pic("frame", full, layer=0)}, {"b@common.button": {**button("", ""), "layer": 7}}, {"i": icon(16, "center", 0, -15)}, {"t": label(["100% - 5px", 17], .78, CREAM, "center", "center", y=3)}, {"go": pic("pri", ["100% - 4px", 13], "bottom_middle", 0, -2, layer=2, controls=[{"t": words("스킬", .82, CREAM, size=["default", 9], **at("center", 0, -1))}])}])
    me = panel(["37%", BAGH], [{"f": pic("frame", full, layer=0)}, {"s": pic("stand", ["72%", 11], "bottom_middle", 0, -5, layer=2)}, doll(["36%y", "64%"])], "top_left", clips_children=True)
    d["hub"] = entry("[I]", full, [{"in": panel(["100% - 4px", "100% - 4px"], [{"btn@common.button": button("btn", "btn_hot", "btn_down")}, {"icon": icon(20, "center", 0, -8)}, {"name": label(["100% - 4px", 11], 1.0, CREAM, "center", "center", y=12)}], "center")}])
    line_ = lambda ref, a, c: fixed(ref, full, "horizontal", "[I]", c, a, [f"{100 / c:.4f}%", "100%"])
    pile = lambda refs, h, size, c=9, **k: {"type": "stack_panel", "orientation": "vertical", "size": size, "layer": 3, "controls": [{f"r{r}": {"type": "panel", "size": ["100%", h], "controls": [{"c": line_(ref, r * c, c)}]}} for r, ref in enumerate(refs)], **k}
    stats = [{"who": pic("frame", ["100% - 6px", 44], "top_middle", 0, 3, layer=2, controls=[{"l": fixed("hl", [35, 35], **at("left_middle", 3), layer=2)}, {"n": fixed("hn", ["100% - 44px", 17], **at("top_left", 41, 4), layer=2)}, {"x": fixed("hx", ["100% - 45px", 18], **at("top_left", 41, 22), layer=2)}])},
        {"cards": panel(["100% - 8px", 42], cards, "top_middle", 0, 50, 2)}, {"facts": panel(["100% - 8px", "100% - 98px"], [{"k": fixed("hk", ["55%", "100%c"], **at("top_left"))}, {"w": fixed("hw", ["45%", "100%c"], **at("top_right"))}], "top_middle", 0, 95, 2, clips_children=True)}]
    worn = [{"me": me}, {"worn": panel(["63% - 4px", BAGH], [ribbon("장비", 44), {"set": panel(["60%", "100% - 15px"], [{"f": pic("frame", full, layer=0)}, {"in": panel(["100% - 8px", "100% - 8px"], [{"a": fixed("hg1", ["100%", "50%"], "horizontal", **at("top_left"))}, {"b": fixed("hg2", ["100%", "50%"], "horizontal", **at("bottom_left"))}], "center", max_size=["100% - 8px", 96])}], "bottom_left")}, {"job": panel(["40% - 3px", "100% - 15px"], [{"j": fixed("hj", full, **at("top_left"))}], "bottom_right")}], "top_right")}, {"all": pile(["mine"] * 4, 22, ["100%", 88], **at("bottom_left"))}]
    carried = panel(["100% - 10px", "100% - 10px"], worn, "center", layer=3)
    # the window: a list and the sheet of what is chosen in it; for the bag, its places instead of the list, and what one is until a thing is chosen
    d["window"] = {"type": "panel", "size": full, "bindings": [TITLE, view(f"({has('[RPG:', t)} and {hasnt('[RPG:D]', t)} and {hasnt('[RPG:F]', t)})")], "controls": [ground, {"safe": safe([bar(), {"body": body([
        {"left": panel([LEFT, "100%"], [{"b": board(full, [left, {"veil": veil("[SWP]", ["100% - 8px", "100% - 8px"], "center", tex="veil_paper")}])}], **seen(hasnt("[HOME]", t)))},
        {"bag": panel([LEFT, "100%"], [{"nav": board([80, "100%"], [])}, {"all": board(["100% - 83px", "100%"], [{"in": carried}], "top_right")}], **seen(f"({has('[HOME]', t)} and {hasnt('[HUB]', t)})"))},
        {"hub": panel([LEFT, "100%"], [{"b": board(full, [{"all": {**pile(["hub"] * 4, "25%", ["100% - 10px", "100% - 10px"], 3), **at("center")}}])}], **seen(has("[HUB]", t)))},
        {"stats": panel([RIGHT, "100%"], [{"b": board(full, stats)}], "top_right", **seen(f"({has('[HOME]', t)} and {hasnt('[PICK]', t)})"))},
        {"right": panel([RIGHT, "100%"], [{"b": board(full, right)}], "top_right", **seen(f"({hasnt('[HOME]', t)} or {has('[PICK]', t)})"))},
        {"sections": {"type": "panel", "size": [78, "100% - 10px"], **at("top_left", 5, 5), "layer": 8, **seen(hasnt("[NT]", t)), "controls": [{"tabs@common.scrolling_panel": scroll("tabs", (74, "100%"), "top_left")}]}}])}])}, {"all_veil": veil("[NEW]", ["100% + 120px", "100% + 80px"], "center")}]}
    # -- a talk
    d["say"] = entry("[I]", ["100%", 26], [{"in": panel(["100%", 24], [{"b@common.button": button("say", "say_hot")}, {"icon": icon(16, "left_middle", 6, -1)}, {"name": label(["100% - 34px", "default"], 1, x=12, y=-1, max_size=["100% - 34px", 21])}, {"go": pic("i_go", [7, 8], "right_middle", -8, -1, layer=5)}])}]); d["saylist"] = fixed("say", ["100%", "100%c"], mark="[I]", n=12, **at("top_left"))
    d["speech"] = {"type": "panel", "size": ["100%", "100%c + 4px"], **at("top_left"), "controls": [{"text": {"type": "label", "text": "#form_text", "localize": False, "shadow": False, "color": INK, "font_scale_factor": 1.05, "size": ["100% - 6px", "default"], **at("top_left", 2, 2), "layer": 3}}]}
    d["talk"] = {"type": "panel", "size": full, "bindings": title_is("[RPG:D]"), "controls": [{"safe": safe([{"box": board(["100%", "33%"], [{"name": pic("bar", ["100%c + 20px", 18], "top_left", 10, -10, layer=5, controls=[{"t": {**words("#who", 1.15, OCHRE), "size": ["default", 11], **at("center", 0, 0), "bindings": [TITLE, view(minus(t, FLAGS), "#who")]}}])}, {"s_speech@common.scrolling_panel": scroll("speech", ("100% - 20px", "100% - 18px"), "top_left", 12, 12, 4)}], "bottom_left", 0, -3, anims=slide("in_talk", [0, 8], [0, -3], .18))},
        {"says": {**fixed("say", ["44%", "100%c"], mark="[I]", n=5, **at("bottom_right", -4, "-33% - 14px"), layer=4), "bindings": short, "anims": slide("in_say", [10, "-33% - 14px"], [-4, "-33% - 14px"], .18)}}, {"many": panel(["44%", "67% - 46px"], [{"s_saylist@common.scrolling_panel": scroll("saylist")}], "bottom_right", -4, "-33% - 14px", 4, bindings=long)}])}]}
    # -- any other form of the add-on (its title has no [RPG:): one sheet
    d["told"] = {"type": "panel", "size": ["100%", "100%c + 4px"], "bindings": when("[W"), "controls": [{f"t{k}": {**label(["100% - 4px", "default"], sc, col, a="top_left", x=2, y=0), "bindings": [TXT, view(f"(#form_button_text - '[W{k}]')", "#display"), view(has(f"[W{k}]"))]}} for k, sc, col in ((1, 1.2, WARN), (2, 1.05, INK), (3, .95, SOFT))]}
    d["line"] = {"type": "panel", "size": ["100%", 32], "bindings": [TXT, view(f"({hasnt('[-]')} and not (#form_button_text = ''))")], "controls": [{"in": panel(["100%", 30], [{"b@common.button": button("row", "row_hot", "row_on")}, {"icon": icon(16, "left_middle", 7)}, {"name": label(["100% - 36px", "default"], .95, x=28, max_size=["100% - 36px", 29])}])}]}
    d["column"] = {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], **at("top_left"), "controls": [{"p": fixed("told", ["100%", "100%c"], mark="[RAWW]")}, {"gap": {"type": "panel", "size": ["100%", 4]}}, {"all": fixed("line", ["100%", "100%c"], mark="[RAW]")}]}
    d["other"] = {"type": "panel", "size": full, "bindings": [TITLE, view(hasnt("[RPG:", t))], "controls": [ground, {"win": {"type": "panel", "size": ["80%", "100% - 10px"], "max_size": [340, 340], **at("center"), "layer": 1, "anims": slide("in_win", [0, 8], [0, 0]), "controls": [{"bar": pic("bar", ["100%", 26], "top_left", layer=3, controls=[{"lit": pic("bar_lit", ["70%", 23], "top_left", 1, 1, layer=1)},
        {"title": {**words("#title_text", 1.25, CREAM), **at("left_middle", 32, 0), "bindings": [TITLE]}}, {"mark": pic("textures/ui/rpg/icons/map", [16, 16], "left_middle", 8, -1, layer=2)}, {"back": fixed("back", [26, 24], mark="[CLOSE]", **at("left_middle", 2, -1), layer=6)}, {"x@rpg_form.exit": {**at("right_middle", -2, -1), "layer": 6}}])}, {"page": board(["100%", "100% - 29px"], [{"s_column@common.scrolling_panel": scroll("column", ("100% - 14px", "100% - 12px"), "top_left", 7, 6, 3)}], "bottom_left")}]}}]}
    d["exit@common.button"] = {"$pressed_button_name": "button.menu_exit", "size": [26, 24], "controls": [{"default": pic("sq", [22, 20])}, {"hover": pic("sq_hot", [22, 20])}, {"pressed": pic("sq_hot", [22, 20])}, {"i": pic("i_x", [10, 10], y=-1, layer=6)}]}
    d["corners"] = {"type": "panel", "size": full, "layer": 40, "bindings": [TITLE, view(has("[RPG:", t))], "controls": [{"safe": safe([{"x0@rpg_form.exit": {**at("top_right", -2, 3), "layer": 0}}, {"x": fixed("close", [26, 24], **at("top_right", -2, 3))}, {"back": fixed("back", [26, 24], **at("top_left", 3, 3))}, {"set": fixed("set", [26, 24], mark="[HOME_SETTINGS]", **at("top_left", 3, 3))}])}]}
    d["router"] = {"type": "panel", "size": full, "controls": [{"other@rpg_form.other": {}}, {"window@rpg_form.window": {}}, {"talk@rpg_form.talk": {}}, {"forge@rpg_form.forge": {}}, {"corners@rpg_form.corners": {}}]}
    # -- the forge
    slot = lambda m: entry(m, full, [{"btn@common.button": button("row", "row_hot")}, lit("row_on"), {"icon": icon(24, "left_middle", 5)}, {"name": label(["100% - 36px", "default"], .9, x=33, max_size=["100% - 36px", 30])}])
    d["f_l"], d["f_r"] = slot("[FL]"), slot("[FR]"); L = label
    d["f_c"] = entry("[FC]", full, [{"ph": photo({**icon(1, layer=6), "size": ["100%y", "62%"]}, size=("100% - 18px", "72%"), tex="wash_warm")}, {"name": L(["100%", 12], 1.1, al="center", a="bottom_middle", y=1)}]); d["f_v"] = entry("[FV]", ["100%", 18], [{"t": L(["100%", 18], 1.6, WARN, al="center", a="center", y=1)}]); d["f_p"] = entry("[FP]", ["100%", 10], [{"i": {**icon(10), "keep_ratio": False, "size": [104, 9]}}])
    d["f_k"] = entry("[FK]", ["100%", 14], [{"t": L(["100%", 10], .95, SOFT)}]); d["f_w"] = entry("[FW]", ["100%", 14], [{"t": L(["100%", 10], .95, al="right")}]); d["f_b"] = entry("[FB]", ["100%", 28], [{"k": {"type": "label", "text": "성공 확률", "localize": False, "shadow": False, "color": SOFT, "size": ["50%", 10], **at("top_left", 0, 4), "layer": 3}}, {"t": L(["50%", 14], 1.3, al="right", a="top_right", y=1)}, {"bar": {**icon(9, "bottom_middle", 0, -2), "keep_ratio": False, "size": ["100%", 9]}}])
    d["f_m"] = entry("[FM]", ["100%c + 10px", 18], [{"row": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", 16], "controls": [{"icon": icon(16)}, {"g": {"type": "panel", "size": [3, 14]}}, {"name": L(["default", 10], .92)}]}}])
    d["f_go"] = entry("[FG]", ["100%", 26], [{"yes": panel(full, face("pri", "pri_hot", "pri_down", CREAM), layer=0, bindings=unless("[NO]"))}, {"no": panel(full, face("btn", "btn", "btn", [.78, .68, .58]), layer=0, bindings=when("[NO]"))}]); d["f_a"] = entry("[FA]", ["100%", 26], face("btn", "btn_hot", "btn_down", CREAM)); d["f_t"] = entry("[FT]", ["100%", 14], [{"t": L(["100%", 10], .95, WARN, al="center", a="center")}])
    d["forge"] = {"type": "panel", "size": full, "bindings": title_is("[RPG:F]"), "controls": [ground, {"safe": safe([bar("100% - 112px"), {"body": body([
        {"thing": board(["40%", "100%"], [{"tan": pic("stage", ["100% - 4px", "62%"], "top_middle", 0, 2, layer=2)}, {"c": fixed("f_c", ["100% - 8px", "72%"], **at("top_middle", 0, 4), layer=3)}, {"v": fixed("f_v", ["100%", 18], **at("bottom_middle", 0, -28), layer=3)}, {"p": fixed("f_p", ["100%", 10], **at("bottom_middle", 0, -17), layer=3)}, {"t": fixed("f_t", ["100%", 14], **at("bottom_middle", 0, -3), layer=3)}])},
        {"facts": board(["60% - 4px", "100%"], [{"in": panel(["100% - 16px", "100% - 12px"], [{"l": {**fixed("f_l", ["50% - 2px", 32], **at("top_left")), "clips_children": True}}, {"r": {**fixed("f_r", ["50% - 2px", 32], **at("top_right")), "clips_children": True}}, {"k": fixed("f_k", ["50%", 42], **at("top_left", 0, 36))}, {"w": fixed("f_w", ["50%", 42], **at("top_right", 0, 36))}, {"b": fixed("f_b", ["100%", 28], **at("top_left", 0, 79))}, {"m": fixed("f_m", ["100%c", 18], "horizontal", **at("top_left", 0, 110))},
            {"a": fixed("f_a", ["36% - 2px", 26], **at("bottom_left"), layer=4)}, {"go": fixed("f_go", ["64% - 2px", 26], mark="[FG]", **at("bottom_right"), layer=4)}], "center", layer=3)}], "top_right")}])}])}, {"all_veil": veil("[NEW]", ["100% + 120px", "100% + 80px"], "center")}]}
    # -- a form with fields: the game's own, whose words are white, on dark wood
    d["wood@common_dialogs.dialog_background_common"] = {"texture": T + "wood"}; d["modal@server_form.custom_form"] = {"$custom_background": "rpg_form.wood", "$title_text_color": CREAM}
    return settle(d)
LEFT, RIGHT = "62%", "38% - 4px"
BAGH = "100% - 93px"                                      # (what stands over the bag's four rows)
def great_map(f):
    # it was 251 high, and a telephone's screen is 216 to 236: the bar with the X stood above the edge. Now the map with its own bar, and the buttons beside it; behind it the game is covered
    d = json.loads(re.sub(r"(?m)^\s*//.*$", "", open(f, encoding="utf-8").read())); w = d["world_map"]; parts = {k.split("@")[0]: (k, v) for c in w["controls"] for k, v in c.items()}; keep = lambda n: {parts[n][0]: parts[n][1]}
    mark = lambda t, col=CREAM: {"t": {"type": "label", "text": t, "localize": False, "shadow": True, "color": col, "font_scale_factor": 1.1, "size": ["default", 10], **at("center", 0, -1), "layer": 6}}
    def key(slot, face, a, x, y, size=(28, 24)): return {"type": "stack_panel", "size": list(size), **at(a, x, y), "layer": 220, "collection_name": "hotbar_items", "controls": [{"cell": {"type": "panel", "size": list(size), "collection_index": slot, "controls": [
        {"btn@hud.gui_hotbar_slot_button_prototype": {"$hotbar_select": f"button.slot_{slot + 1}", "$item_collection_name": "hotbar_items", "$hotbar_collection_name": "hotbar_items", "size": ["100%", "100%"], **at("center"), "prevent_touch_input": True, "layer": 1}}, {"bg": pic("sq", ["100% - 2px", "100% - 2px"], layer=2)}, face]}}]}
    parts["info"][1]["offset"] = [0, 205]
    title = {"title_bar": panel([318, 24], [{"bar": pic("bar", ["100%", "100%"], layer=0)}, {"icon": pic("textures/ui/rpg/icons/map", [16, 16], "left_middle", 7, -1, layer=2)}, {"title": {"type": "label", "text": "전체 지도", "localize": False, "shadow": False, "color": CREAM, "font_scale_factor": 1.1, "size": ["default", 11], **at("left_middle", 28, -1), "layer": 2}},
        {"tip": {"type": "label", "text": "쉬프트: 확대", "localize": False, "shadow": False, "color": OCHRE, "font_scale_factor": .8, "size": ["default", 9], **at("right_middle", -36, -1), "layer": 2}}], "top_middle", 0, 0, 215)}
    sheet = panel([318, 216], [keep("window"), keep("frame"), keep("info"), title, {"close_x": key(8, {"i": pic("i_x", [10, 10], y=-1, layer=6)}, "top_right", -1, 0, (32, 24))}], "center")
    side = lambda x, l: [{f"k{s}": key(s, mark(t), "center", x, y)} for s, t, y in l]
    d["world_map"] = {"type": "panel", "size": ["100%", "100%"], "layer": 200, "bindings": w["bindings"], "controls": [{"behind": pic("textures/ui/Black", ["100% + 200px", "100% + 120px"], layer=0, alpha=.94)}, {"sheet": sheet}, *side(-177, [(1, "▲", -92), (3, "◀", -66), (4, "▶", -40), (2, "▼", -14)]), *side(177, [(5, "＋", -92), (6, "－", -66)])]}
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
def low(o, y): o.update({"offset": "$bw_foot", "$bw_foot|default": [0, y + 18], "variables": [*o.get("variables", []), {"requires": "$pocket_edition", "$bw_foot": [0, y + 20]}]})      # nearer the foot of the screen
def lists(o):
    if isinstance(o, list): yield o
    for v in (o.values() if isinstance(o, dict) else o if isinstance(o, list) else ()): yield from lists(v)
def build(rp):                                              # rp: the unpacked resource pack of Line Age
    shutil.copytree(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "arcania/add/rp/textures/bwb"), os.path.join(rp, "textures/bwb"), dirs_exist_ok=True)      # (the blocks, standing: tools/blockicons.py)
    shutil.copytree(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "arcania/add/rp/textures/bwp"), os.path.join(rp, "textures/bwp"), dirs_exist_ok=True)      # (the stones' places: tools/placeshots.py)
    shutil.copytree(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "arcania/add/rp/textures/bwc"), os.path.join(rp, "textures/bwc"), dirs_exist_ok=True)      # (the bosses' portraits: tools/portraits.py)
    out = os.path.join(rp, T); os.path.isdir(out) and shutil.rmtree(out); art.build(out); icons.build(rp); art.vanilla(os.path.join(rp, "textures/ui"), icons)
    g = os.path.join(rp, "ui/_global_variables.json"); v = json.load(open(g)); v.update({"$title_text_color": INK}); json.dump(v, open(g, "w"), indent=1)      # (the names over the game's own bag and chests: brown ink on the paper)
    f = os.path.join(rp, "ui/server_form.json"); w = open(f, encoding="utf-8").read()
    if "rpg_form.modal" not in w: assert w.count('"@server_form.custom_form"') == 1; open(f, "w", encoding="utf-8").write(w.replace('"@server_form.custom_form"', '"@rpg_form.modal"'))
    # on the screen while playing: the map at the right edge and the quest straight under it, small; the menu's and the bag's buttons in the top left corner; the bars and the slots at the very foot
    # (the game keeps everything here off the edges of a screen you touch - about 10 on a tablet, 20 on a telephone - so what is to touch the edge there is pushed that much further: $pocket_edition)
    h = os.path.join(rp, "ui/rpg_hud.json"); w = open(h, encoding="utf-8").read(); d = json.loads(re.sub(r"(?m)^\s*//.*$", "", w))
    b = d["bag_button@common.button"]; assert b["size"] == [58, 58]; b.update({**at("top_left", 36, -1), "size": [46, 46]})
    word = lambda t: {"name": {"type": "label", "text": t, "localize": False, "shadow": True, "color": CREAM, "font_scale_factor": .7, "size": ["default", 8], **at("bottom_middle", 0, -7), "layer": 3}}
    face = b["controls"][0]["background"]; face["controls"][0]["icon"].update({"size": [18, 18], "offset": [0, -4]}); face["controls"].append(word("가방"))
    # the menu's button stood under the game's jump button on a telephone: beside the bag's, with a face of its own, so that it is there whatever lies in the ninth slot (it chooses that slot, and that opens the menu)
    hs = os.path.join(rp, "ui/hud_screen.json"); m = json.loads(re.sub(r"(?m)^\s*//.*$", "", open(hs, encoding="utf-8").read())); m["rpg_menu_slot_panel"].update({**at("top_left", 0, 1), "size": [42, 42]}); m["rpg_menu_slot_collection"]["size"] = [42, 42]
    g = m["rpg_menu_style_hotbar_item"]["controls"][0]["hotbar_item_wrapper"]["controls"][0]["gui_hotbar_grid_item"]; tap = next(c for c in g["controls"] if any(k.startswith("hotbar_slot_button@") for k in c)); next(iter(tap.values()))["size"] = [38, 40]
    g["controls"] = [tap, {"face": {**json.loads(json.dumps(face)), "layer": 1}}]; f2 = g["controls"][1]["face"]["controls"]; f2[0]["icon"]["texture"] = "textures/ui/rpg/hud/menu_glyph"; f2[1] = word("메뉴")
    # the parry button: the eighth slot's, the same way, just above the jump button and a little to its right (the jump button stands higher and further in on a tablet: both are measured from the height of the screen), and half seen through (choosing that slot is the press: tools/build_arcania.py)
    p = json.loads(json.dumps({"i": m["rpg_menu_style_hotbar_item"], "c": m["rpg_menu_slot_collection"], "p": m["rpg_menu_slot_panel"]})); fp = p["i"]["controls"][0]["hotbar_item_wrapper"]["controls"][0]["gui_hotbar_grid_item"]["controls"]
    next(iter(fp[0].values())).update({"$hotbar_select": "button.slot_8", "size": ["100%", "100%"]}); fp[1]["face"].update(size=["100%", "100%"]); fp[1]["face"]["controls"][0]["icon"].update({"texture": "textures/ui/rpg/hud/parry_glyph", "size": [20, 20]}); fp[1]["face"]["controls"][1] = word("패링"); fp[1]["face"]["controls"][0]["icon"].update(alpha=.85); fp[1]["face"]["controls"][1]["name"].update(alpha=.9)
    big = lambda o: [big(v) for v in (o.values() if isinstance(o, dict) else o)] and (isinstance(o, dict) and o.get("size") == [42, 42] and o.update(size=["100%", "100%"])) if isinstance(o, (dict, list)) else None; big(p)
    m["bw_parry_item"] = p["i"]; m["bw_parry_collection"] = {**p["c"], "controls": [{"slot_8@hud.bw_parry_item": {"collection_index": 7, "$hotbar_item_offset": [0, 0]}}]}; m["bw_parry_panel"] = {**p["p"], **at("bottom_right"), "offset": [0, 0], "size": ["100%", "100%"], "controls": [
        {"room": {"type": "panel", **at("bottom_right"), "size": ["26.5%y - 23px", "100%"], "controls": [{"foot": {"type": "panel", **at("bottom_left"), "size": [40, "74.1% - 95px"], "min_size": [40, 68], "controls": [{"b": {"type": "panel", "anchor_from": "top_left", "anchor_to": "bottom_left", "size": [40, 40], "controls": [{"c@hud.bw_parry_collection": {}}]}}]}}]}}]}
    put = [i.insert(k + 1, {"bw_parry@hud.bw_parry_panel": {}}) for i in lists(d) for k, v in enumerate(list(i)) if isinstance(v, dict) and any(q.startswith("menu_slot@hud.rpg_menu_slot_panel") for q in v)]; assert len(put) == 1, put
    assert m["rpg_detached_hotbar_panel"]["offset"] == [0, -48] and m["hud_actionbar_text"]["offset"] == [0, "50%-92px"]; low(m["rpg_detached_hotbar_panel"], -48); m["hud_actionbar_text"]["offset"] = [0, "50% - 74px"]
    slot = json.dumps(m); assert slot.count('diamond_slot_idle') == 1; [c["slot_background_idle"].update({"alpha": 1}) for l in lists(m) for c in l if isinstance(c, dict) and "slot_background_idle" in c]
    m["root_panel/chat_stack"] = {"offset": [88, 0]}      # (what is said, beside the two buttons and not under them)
    json.dump(m, open(hs, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    q = next(c[k] for c in d["root"]["controls"] for k in c if k.startswith("rpg_quest_panel")); assert q["offset"] == [-44, 97]; sd = next(v for c in d["root"]["controls"] for k, v in c.items() if k.startswith("rpg_profile")); assert sd["offset"] == [2, "30%"]
    q.update({"offset": "$rpg_qp_at", "$rpg_qp_at|default": [4, 78], "$rpg_qp_max|default": [112, "100% - 150px"], "$rpg_qp_w|default": 112, "variables": [{"requires": "$pocket_edition", "$rpg_qp_at": ["6.3% - 8.8%y + 7px", 77], "$rpg_qp_max": [104, "90% - 120px"], "$rpg_qp_w": 104}], "min_size": [80, 16]})
    c = d["quest_popup"]["controls"][0]["content"]; c["offset"] = [0, 1]; c["controls"][0]["header"]["size"] = ["100%", 8]; c["controls"][1]["pad"]["size"] = ["100%", 1]; c["controls"][0]["header"]["controls"][0]["icon"]["size"] = [7, 7]; c["controls"][0]["header"]["controls"][1]["label"].update({"font_scale_factor": .7, "offset": [11, 0]})
    b = c["controls"][2]["row"]["controls"][0]["body"]; b["$rpg_quest_fs|default"] = .7; b["variables"][0]["$rpg_quest_fs"] = .6
    next(v for c in d["status_bar"]["controls"] for k, v in c.items() if k == "level_value")["color"] = CREAM
    for c in d["status_bar"]["controls"]:      # the plate of health and mana: as wide as the row of slots and standing on it (its foot is the row's own upper line)
        for k, v in c.items():
            if v["type"] == "image": v.update({"size": [208, 23], "offset": [44, 12]})
            else: v.update({"hp_value": {"offset": [68, 13], "size": [185, 10], "font_scale_factor": .72}, "mp_value": {"offset": [68, 23], "size": [185, 9], "font_scale_factor": .6}, "level_value": {"offset": [39, 18], "size": [38, 11], "font_scale_factor": .85}}[k])
    for k, y in (("status_bar", -35), ("mission_box", -74)): assert d[k]["offset"] == [0, y]; low(d[k], y)
    json.dump(d, open(h, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    art.hud(os.path.join(rp, "textures/ui"), icons)
    json.dump(build_form(), open(os.path.join(rp, "ui/rpg_form.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    f = os.path.join(rp, "ui/_ui_defs.json"); d = json.load(open(f)); d["ui_defs"] = [u for u in d["ui_defs"] if u != "ui/rpg_forge.json"]; json.dump(d, open(f, "w")); g = os.path.join(rp, "ui/rpg_forge.json"); os.path.exists(g) and os.remove(g)
    great_map(os.path.join(rp, "ui/mm_ui/world.json"))
    f = os.path.join(rp, "ui/mm_ui/map.json"); d = json.loads(re.sub(r"(?m)^\s*//.*$", "", open(f, encoding="utf-8").read())); t = d["root"]["controls"][0]["travel"]; assert t["size"] == ["100% - 129px", "100% - 143px"]
    t.update({"size": "$bw_travel", "$bw_travel|default": ["100% - 107px", "100% - 143px"], "variables": [{"requires": "$pocket_edition", "$bw_travel": ["106.3% - 8.8%y - 97px", "100% - 143px"]}]}); json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))      # the map, to the right edge
    import lineage_inv; lineage_inv.write(rp)      # (the game's own inventory)
if __name__ == "__main__":
    import sys; build(sys.argv[1])
