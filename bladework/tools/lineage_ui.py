"""Line Age's windows, laid out anew (JSON UI). The scripts still send the same marked buttons ([I] item, [T] tab, [C] chip, [S] head, [A] action, [ON] chosen, [R1-5] rarity ...),
so every menu of the add-on - the player's, the shops', the maker's tools - goes through ONE window here instead of the seven that were all built each time a form opened.
  Always in the same place: X top right ([CLOSE]), back top left ([BACK]), tabs left, the list in the middle, what is chosen on the right with its buttons at the bottom."""
import json, os, re, shutil
import lineage_ui_art as art, lineage_ui_icons as icons
T = "textures/ui/bwl/"; COLL = "form_buttons"
RS = [f"[R{k}]" for k in range(1, 6)]; QS = ["[Q0]", "[Q1]", "[Q2]", "[Q3]", "[Q4]", "[QF]", "[QE]", "[QG]"]; HOMES = ["[HOME_" + k + "]" for k in ("HEAD", "CHEST", "LEGS", "FEET", "WEAPON", "ARTIFACT")]
WITH = {"[T]": ["[ON]"], "[C]": ["[SM]"], "[I]": ["[ON]", *RS, *QS], "[S]": ["[P]", "[SM]"], "[A]": ["[PRI]", "[DNG]"], "[FL]": ["[ON]"], "[FR]": ["[ON]"], "[FT]": ["[OK]"], "[FG]": ["[NO]"], "gear": ["[I]", "[ON]", *RS, *HOMES]}      # the marks that can stand before a line's words (each one is a sum to do for every label: only those that can be there)
FLAGS = [f"[RPG:{m}]" for m in "GHLQDJKF"] + ["[GEAR_INFO]", "[HOME]", "[BT]", "[NEW]", "[SWP]", "[LONG]", "[PAIR]", "[P1]", "[P2]", "[P3]", "[P5]"]
def minus(v, words):
    for w in words: v = f"({v} - '{w}')"
    return v
IVORY, SOFT, DARK, OCHRE, ONPRI, WARN, SHADE = [.93, .92, .89], [.58, .575, .56], [.74, .735, .72], [.93, .92, .89], [.97, .97, .96], [.86, .50, .43], False      # what is chosen, titles; what is not; running text; who speaks; on the indigo button; danger; shadows under letters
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
def label(size, scale=1.0, col=IVORY, al="left", a="left_middle", x=0, y=0, layer=6, shadow=False, only=None, no=False, **k):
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
                for m in ("[T]", "[C]", "[I]", "[S]", "[A]", "[HOME_NICK]", "[CAREER_HERO]", "[FL]", "[FR]", "[FC]", "[FV]", "[FK]", "[FW]", "[FB]", "[FM]", "[FA]", "[FG]", "[FT]", "[FP]"):
                    if isinstance(b, dict) and mark is None and f"(not ((#form_button_text - '{m}')" in b.get("source_property_name", ""): mark = m
            if "MARKS" in n.get("bindings", []): k = [mark, *WITH.get(mark, [])] if mark and mark != "gear" else WITH["gear"] if mark else []; n["bindings"] = [view(minus("#form_button_text", k), "#display") if b == "MARKS" else b for b in n["bindings"]]
            for v in list(n.values()): walk(v, mark)
        elif isinstance(n, list): [walk(v, mark) for v in n]
    for k, v in d.items(): walk(v, "gear" if k == "gear" else None)
    return d
def build_form():
    d = {"namespace": "rpg_form", "fade": {"anim_type": "alpha", "easing": "out_quad", "duration": .18, "from": 1, "to": 0}}
    slide = lambda n, a, b, s=.14: d.__setitem__(n, {"anim_type": "offset", "easing": "out_cubic", "duration": s, "from": a, "to": b}) or [f"@rpg_form.{n}"]
    def grounds(rest, hot, on, kids, **k): return [{"btn@common.button": button(rest, hot)}, {"on": pic(on, ["100%", "100%"], layer=1, bindings=when("[ON]"))}] + kids
    # -- what repeats
    d["tab"] = entry("[T]", ["100%", 26], [{"in": panel(["100%", 25], [{"btn@common.button": button("", "tab_hot")}, {"on": pic("tab_on", ["100% + 6px", "100%"], "left_middle", -4, layer=1, bindings=when("[ON]"))}, {"icon": icon(16, "left_middle", 5)}, {"name": label(["100% - 26px", "default"], .95, x=25, col=SOFT, only="[ON]", no=True)}, {"chosen": label(["100% - 26px", "default"], .95, x=25, only="[ON]")}])}])
    d["chip"] = entry("[C]", ["100%c + 5px", 14], [{"row": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", 14], **at("left_middle"), "controls": [{"icon": icon(12)}, {"gap": {"type": "panel", "size": [2, 12]}}, {"name": {**label(["default", 10], .8, y=3, shadow=SHADE), "anchor_from": "top_left", "anchor_to": "top_left"}}]}}])
    d["row"] = entry("[I]", ["100%", 32], [{"in": panel(["100%", 31], [{"btn@common.button": button("", "row_hot")}, {"on": pic("row_on", ["100% + 6px", "100% - 1px"], "left_middle", -3, layer=1, bindings=when("[ON]"))}, {"icon": icon(16, "left_middle", 9)}, {"name": label(["100% - 38px", "default"], .98, max_size=["100% - 38px", 30], x=32, col=SOFT, only="[ON]", no=True)}, {"chosen": label(["100% - 38px", "default"], .98, max_size=["100% - 38px", 30], x=32, only="[ON]")}])}])
    cell = lambda pad, kids: {"type": "panel", "size": ["100%", "100%"], "controls": [{"in": {**panel([f"100% - {pad}px", f"100% - {pad}px"], kids, "center"), "bindings": [TXT, view(f"({has('[I]')} and {hasnt('[VOID]')})")]}}]}
    fixed = lambda n, kids: {"type": "panel", "size": ["100%", "100%"], "controls": [{"in": {**panel([n, n], kids, "center"), "bindings": [TXT, view(f"({has('[I]')} and {hasnt('[VOID]')})")]}}]}
    d["cell"] = fixed(40, [{"btn@common.button": button("cell", "cell")}] + [{f"r{r}": pic(f"cell_r{r}", [40, 40], bindings=when(f"[R{r}]"))} for r in range(1, 6)] + [{"lit": pic("cell_lit", [44, 44], layer=2, bindings=when("[ON]"))}, {"icon": icon(24, "center", 0, -4)}, {"count": label(["100% - 6px", 9], .9, IVORY, "right", "bottom_middle", y=-3, shadow=SHADE)}, {"on": pic("cell_on", [44, 44], layer=7, bindings=when("[ON]"))}])
    d["tile"] = cell(5, [{"btn@common.button": button("tile", "tile_on")}, {"on": pic("tile_on", ["100%", "100%"], bindings=when("[ON]"))}, {"icon": icon(32, "top_middle", 0, 7)}, {"name": label(["100% - 8px", "default"], .94, al="center", a="center", y=18, shadow=SHADE)}])
    d["gear"] = cell(0, [{"in": panel([44, 54], [{"sq": panel([40, 40], [{"btn@common.button": button("slot", "slot")}] + [{f"r{r}": pic(f"cell_r{r}", [40, 40], bindings=when(f"[R{r}]"))} for r in range(1, 6)] + [{"icon": icon(24)}, {"on": pic("cell_on", [44, 44], layer=7, bindings=when("[ON]"))}], "top_middle")}, {"name": label(["100% + 16px", 9], .85, SOFT, "center", "bottom_middle", shadow=SHADE)}], "center")}])
    face = lambda rest, hot, down, col: [{"b@common.button": button(rest, hot, down)}, {"t": label(["100% - 12px", "default"], 1.0, col, "center", "center", shadow=SHADE and col is not ONPRI)}]
    d["act"] = entry("[A]", ["100%", 26], [{"in": panel(["100%", 23], [{"plain": panel(["100%", "100%"], face("btn", "btn_hot", "btn_down", IVORY), layer=0, bindings=[TXT, view(f"({hasnt('[PRI]')} and {hasnt('[DNG]')})")])},
        {"first": panel(["100%", "100%"], face("pri", "pri_hot", "pri_down", ONPRI), layer=0, bindings=when("[PRI]"))}, {"danger": panel(["100%", "100%"], face("dng", "dng_hot", "dng", WARN), layer=0, bindings=when("[DNG]"))}])}])
    d["act2"] = {"type": "panel", "size": ["100%", "100%"], "controls": [{"in": {**d["act"]["controls"][0]["in"], "size": ["100% - 4px", 23], "bindings": when("[A]")}}]}
    d["head"] = entry("[S]", ["100%", 50], [{"icon": {**icon(32, "left_middle", 4), "bindings": icon(1)["bindings"][:2] + [TXT, view(f"((not ((#texture = '') or (#texture = 'loading'))) and {hasnt('[P]')})")]}},
        {"doll": panel([34, 46], [{"me": {"type": "custom", "renderer": "live_player_renderer", "property_bag": {"#look_at_cursor": True}, "size": [22, 38], "layer": 3, "offset": [0, -4]}}], "left_middle", 4, bindings=when("[P]"))}, {"name": label(["100% - 72px", "default"], 1.4, x=44, only="[SM]", no=True, shadow=SHADE)}, {"long": label(["100% - 72px", "default"], 1.05, x=44, only="[SM]", shadow=SHADE)}])
    sq = lambda ic: [{"b@common.button": button("sq", "sq_hot", size=[22, 22])}, ic]
    d["close"] = entry("[CLOSE]", [28, 28], sq({"i": pic("i_x", [10, 10], layer=6)})); d["back"] = entry("[BACK]", [28, 28], sq({"i": pic("i_back", [8, 12], x=-1, layer=6)}))
    d["set"] = entry("[HOME_SETTINGS]", [28, 28], sq({"i": icon(16, layer=6)}))
    d["hero"] = entry("[CAREER_HERO]", ["100%", "100%c"], [{"t": label(["100%", "default"], 1, a="top_left")}])
    # -- the parts of the window
    ink = lambda scale=1.0: {"type": "label", "text": "#form_text", "localize": False, "shadow": False, "color": DARK, "size": ["100% - 4px", "default"], **at("top_left", 2, 2), "layer": 3, "font_scale_factor": scale}
    d["tabs"] = each("tab", ["100%", "100%c"], **at("top_left")); d["rows"] = each("row", ["100%", "100%c"], **at("top_left"))
    grid = lambda ref, c, r, h: {"type": "panel", "size": ["100%", r * h], "controls": [{"g": {"type": "grid", **at("top_left"), "size": ["100%", r * h], "grid_dimensions": [c, r], "grid_item_template": "rpg_form." + ref, "collection_name": COLL}}]}
    d["cells"] = grid("cell", 4, 8, 45); d["tiles"] = grid("tile", 3, 5, 88)
    # a sheet's words: one label under the other, each weight in its own size (they are stacked, so however long one gets the next begins below it)
    said = lambda m, scale, col, top, bot: {"type": "panel", "size": ["100%", f"100%c + {top + bot}px"], "bindings": when(m), "controls": [{"t": {**label(["100% - 4px", "default"], scale, col, a="top_left", x=2, y=top), "bindings": [TXT, view(f"(#form_button_text - '{m}')", "#display")]}}]}
    d["said"] = {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], "bindings": when("[W"), "controls": [{"key": said("[W1]", 1.28, IVORY, 0, 7)}, {"part": said("[W2]", 1.1, IVORY, 6, 3)}, {"text": said("[W3]", .96, DARK, 0, 5)},
        {"bar": {"type": "panel", "size": ["100%", 13], "bindings": when("[WB]"), "controls": [{"i": {**icon(3), "keep_ratio": False, "size": ["100% - 6px", 3], **at("top_left", 2, 1)}}]}}]}
    d["words"] = {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], **at("top_left"), "controls": [{"top": {"type": "panel", "size": ["100%", 2]}}, {"all": each("said", ["100%", "100%c"])}, {"room": {"type": "panel", "size": ["100%", 120]}}]}      # (room: so that the last lines can be drawn up from behind the buttons)
    seen = lambda src: {"bindings": [TITLE, view(src)]}; t = "#title_text"
    title = lambda x, y: {"type": "label", "text": "#crumb", "localize": False, "shadow": SHADE, "color": IVORY, "font_scale_factor": 1.3, "size": ["default", 13], **at("top_left", x, y), "layer": 3, "bindings": [TITLE, view(minus(t, FLAGS), "#crumb")]}
    chips = lambda x, y, w: {**panel([w, 14], [{"c": each("chip", ["100%c", 14], "horizontal", **at("left_middle"))}], "top_left", x, y, 3), "clips_children": True}
    middle = [{"grid": panel(["100%", "100%"], [{"s_cells@common.scrolling_panel": scroll("cells")}], **seen(has("[RPG:G]", t)))}, {"tile": panel(["100%", "100%"], [{"in": panel(["100%", "100%"], [{"s_tiles@common.scrolling_panel": scroll("tiles")}], **seen(hasnt("[RPG:K]", t)))}], **seen(f"({hasnt('[RPG:G]', t)} and {hasnt('[RPG:L]', t)} and {hasnt('[RPG:Q]', t)})"))},
              {"list": panel(["100%", "100%"], [{"in": panel(["100%", "100%"], [{"s_rows@common.scrolling_panel": scroll("rows")}], **seen(hasnt("[HOME]", t)))}], **seen(f"({hasnt('[RPG:G]', t)} and {hasnt('[RPG:H]', t)} and {hasnt('[RPG:J]', t)})"))},      # (only sums the game is known to do: three "or" inside an "and" came out false on a tablet, and the list was not there)
              {"home": panel(["100%", "100%"], [{"stand": pic("stand", [128, 32], "center", 0, 58)}, {"me": {"type": "custom", "renderer": "live_player_renderer", "property_bag": {"#look_at_cursor": True}, "size": [72, 124], **at("center", 0, -6), "layer": 4}},
                  {"gear": {"type": "grid", **at("center", 0, -2), "size": ["100%", "100%"], "max_size": ["100%", 204], "grid_dimensions": [2, 3], "grid_item_template": "rpg_form.gear", "collection_name": COLL, "layer": 3}}], **seen(has("[HOME]", t)))}]
    short, long = [TITLE, view(f"({hasnt('[LONG]', t)} and {hasnt('[PAIR]', t)})")], [TITLE, view(has("[LONG]", t))]      # (more than four buttons: they are drawn up and down in their own place, and never push the words out)
    d["acts"] = each("act", ["100%", "100%c"], **at("top_left"))
    # the journal's buttons, two by two: up to two rows stand still, more are drawn up and down (the third looks out from below)
    pairs = lambda r: {"type": "grid", **at("top_left"), "size": ["100% + 4px", r * 26], "grid_dimensions": [2, r], "grid_item_template": "rpg_form.act2", "collection_name": COLL}
    d["pair3"], d["pair5"] = [{"type": "panel", "size": ["100%", r * 26 + 6], "controls": [{"g": pairs(r)}]} for r in (3, 5)]
    fade = {"fade": pic("foot_fade", ["100%", 16], "top_left", 0, -16, layer=0)}
    feet = [{f"foot_p{r}": pic("foot", ["100% + 200px", r * 26 + 14], "bottom_left", layer=8, bindings=[TITLE, view(has(f"[P{r}]", t))], controls=[fade, {"g": panel(["100% - 222px", r * 26], [{"g": pairs(r)}], "top_left", 11, 6)}])} for r in (1, 2)] + [
        {f"foot_p{r}": pic("foot", ["100% + 200px", 78], "bottom_left", layer=8, bindings=[TITLE, view(has(f"[P{r}]", t))], controls=[fade, {f"s_pair{r}@common.scrolling_panel": scroll(f"pair{r}", ("100% - 220px", 66), "top_left", 11, 5)}])} for r in (3, 5)]
    right = [{"bg": pic("sheet", ["100% + 200px", "100% + 80px"], "left_middle", layer=0)}, {"head": {**each("head", ["100% - 20px", 50], **at("top_left", 10, 6), layer=2), "clips_children": True, "anims": slide("in_head", [18, 6], [10, 6])}}, {"text@common.scrolling_panel": {**scroll("words", ("100% - 18px", "100% - 66px"), "top_left", 11, 62), "anims": slide("in_text", [19, 62], [11, 62], .18)}},
             {"foot": pic("foot", ["100% + 200px", "100%c + 18px"], "bottom_left", layer=8, bindings=short, controls=[{"fade": pic("foot_fade", ["100%", 16], "top_left", 0, -16, layer=0)}, {"acts": each("act", ["100% - 222px", "100%c"], **at("top_left", 11, 6))}])},
             {"foot_long": pic("foot", ["100% + 200px", 118], "bottom_left", layer=8, bindings=long, controls=[{"fade": pic("foot_fade", ["100%", 16], "top_left", 0, -16, layer=0)}, {"s_acts@common.scrolling_panel": scroll("acts", ("100% - 220px", 104), "top_left", 11, 5)}])}] + feet
    ground = {"sky": pic("picture", ["100% + 120px", "100% + 80px"], layer=0)}      # (past the edges: on a tablet or a telephone the game sets the whole window in from the screen's edge, and what is behind showed there)
    d["window"] = {"type": "panel", "size": ["100%", "100%"], "bindings": [TITLE, view(f"({has('[RPG:', t)} and {hasnt('[RPG:D]', t)} and {hasnt('[RPG:F]', t)})")], "controls": [ground, {"safe": safe([{"title": title(100, 11)}, {"chips": chips(100, 27, "62% - 106px")}, {"line": pic("rule", ["62% - 106px", 1], "top_left", 100, 44)},
        {"tabs@common.scrolling_panel": scroll("tabs", (84, "100% - 44px"), "top_left", 10, 40)}, {"mid": panel(["62% - 112px", "100% - 52px"], middle, "top_left", 102, 48, 2)}, {"mid_veil": veil("[SWP]", ["62% - 98px", "100% - 46px"], "top_left", 98, 46)}, {"right": panel(["38%", "100%"], right, "top_right", 0, 0, 2)}])}, {"all_veil": veil("[NEW]", ["100% + 120px", "100% + 80px"], "center")}]}
    # -- a talk
    d["saylist"] = each("say", ["100%", "100%c"], **at("top_left"))
    d["say"] = entry("[I]", ["100%", 27], [{"in": panel(["100%", 24], [{"b@common.button": button("say", "say_hot")}, {"icon": icon(16, "left_middle", 6)}, {"name": label(["100% - 42px", "default"], 1, x=26, y=-1, shadow=SHADE)}, {"go": pic("i_go", [6, 8], "right_middle", -8, -1, layer=5)}])}])
    d["talk"] = {"type": "panel", "size": ["100%", "100%"], "bindings": title_is("[RPG:D]"), "controls": [{"wash": pic("wash", ["100% + 120px", "40% + 40px"], "bottom_middle", 0, 40, layer=0)}, {"box": panel(["78%", "100%c"], [{"c": {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], **at("top_left"), "controls": [
        {"name": {"type": "label", "text": "#who", "localize": False, "shadow": SHADE, "color": OCHRE, "font_scale_factor": 1.4, "size": ["100%", 18], "bindings": [TITLE, view(minus(t, FLAGS), "#who")]}},
        {"text": {"type": "label", "text": "#form_text", "localize": False, "shadow": SHADE, "color": IVORY, "font_scale_factor": 1.1, "size": ["100%", "default"]}}]}}], "top_middle", 0, "72%", 2, anims=slide("in_words", [0, "75%"], [0, "72%"], .2))}, {"safe": safe([{"says": {**each("say", ["46%", "100%c"], **at("bottom_right", -14, "-36%"), layer=4, max_size=[280, "default"], bindings=[{"binding_name": "#form_button_contents", "binding_name_override": "#collection_length"}] + short), "anims": slide("in_say", [6, "-36%"], [-14, "-36%"], .2)}}, {"many": panel(["46%", "64% - 36px"], [{"s_saylist@common.scrolling_panel": scroll("saylist")}], "top_right", -14, 36, 4, max_size=[280, "100%"], bindings=long)}], 4)}]}
    # -- any other form of the add-on (its title has no [RPG:): one sheet
    d["line"] = {"type": "panel", "size": ["100%", 34], "bindings": [TXT, view(f"({hasnt('[BACK]')} and {hasnt('[W')})")], "controls": [{"in": panel(["100%", 32], [{"b@common.button": button("btn", "btn_hot", "btn_down")}, {"icon": icon(16, "left_middle", 7, -1)}, {"name": label(["100% - 34px", "default"], .92, DARK, x=28, y=-1)}])}]}
    d["column"] = {"type": "stack_panel", "orientation": "vertical", "size": ["100%", "100%c"], **at("top_left"), "controls": [{"p": each("said", ["100%", "100%c"])}, {"gap": {"type": "panel", "size": ["100%", 4]}}, {"all": each("line", ["100%", "100%c"])}]}
    d["other"] = {"type": "panel", "size": ["100%", "100%"], "bindings": [TITLE, view(hasnt("[RPG:", t))], "controls": [{"dim": pic("dim", ["100% + 120px", "100% + 80px"], layer=0)}, {"win": {**pic("paper", ["72%", "100% - 24px"], layer=1), "max_size": [330, 330], "anims": slide("in_win", [0, 10], [0, 0]), "controls": [{"band": pic("rule", ["100% - 24px", 1], "top_middle", 0, 33)},
        {"title": {"type": "label", "text": "#title_text", "localize": False, "shadow": SHADE, "color": IVORY, "font_scale_factor": 1.25, "size": ["100% - 80px", 12], **at("top_left", 14, 12), "layer": 3, "bindings": [TITLE]}}, {"s_column@common.scrolling_panel": scroll("column", ("100% - 22px", "100% - 48px"), "top_left", 12, 40)},
        {"back": {**each("back", [28, 28], **at("top_right", -32, 4), layer=6), "clips_children": True}}, {"x@rpg_form.exit": {**at("top_right", -4, 4), "layer": 6}}]}}]}
    d["exit@common.button"] = {"$pressed_button_name": "button.menu_exit", "size": [28, 28], "controls": [{"default": pic("sq", [22, 22])}, {"hover": pic("sq_hot", [22, 22])}, {"pressed": pic("sq_hot", [22, 22])}, {"i": pic("i_x", [10, 10], layer=6)}]}
    d["corners"] = {"type": "panel", "size": ["100%", "100%"], "layer": 40, "bindings": [TITLE, view(has("[RPG:", t))], "controls": [{"safe": safe([{"x0@rpg_form.exit": {**at("top_right", -7, 7), "layer": 0}}, {"x": {**each("close", [28, 28], **at("top_right", -7, 7)), "clips_children": True}}, {"back": {**each("back", [28, 28], **at("top_left", 9, 7)), "clips_children": True}}, {"set": {**each("set", [28, 28], **at("top_left", 40, 7)), "clips_children": True}}])}]}
    d["router"] = {"type": "panel", "size": ["100%", "100%"], "controls": [{"other@rpg_form.other": {}}, {"window@rpg_form.window": {}}, {"talk@rpg_form.talk": {}}, {"forge@rpg_form.forge": {}}, {"corners@rpg_form.corners": {}}]}
    # -- the forge
    slot = lambda m: entry(m, ["100%", "100%"], [{"btn@common.button": button("tile", "tile_on")}, {"on": pic("tile_on", ["100%", "100%"], bindings=when("[ON]"))}, {"icon": icon(24, "left_middle", 7)}, {"name": label(["100% - 40px", "default"], .92, x=36, shadow=SHADE)}])
    d["f_l"], d["f_r"] = slot("[FL]"), slot("[FR]"); L = lambda *a, **k: label(*a, shadow=SHADE, **k)
    d["f_c"] = entry("[FC]", ["100%", 72], [{"icon": icon(48, "top_middle", 0, 4)}, {"name": L(["100%", 12], 1.15, al="center", a="bottom_middle", y=-4)}]); d["f_v"] = entry("[FV]", ["100%", 20], [{"t": L(["100%", 18], 1.9, al="center", a="center", y=2)}]); d["f_p"] = entry("[FP]", ["100%", 10], [{"i": {**icon(10), "keep_ratio": False, "size": [104, 9]}}])
    d["f_k"] = entry("[FK]", ["100%", 16], [{"t": L(["100%", 10], 1, SOFT)}]); d["f_w"] = entry("[FW]", ["100%", 16], [{"t": L(["100%", 10], 1, al="right")}]); d["f_b"] = entry("[FB]", ["100%", 34], [{"k": {"type": "label", "text": "성공 확률", "localize": False, "shadow": SHADE, "color": SOFT, "size": ["50%", 10], **at("top_left", 0, 5), "layer": 3}}, {"t": L(["50%", 14], 1.35, al="right", a="top_right", y=2)}, {"bar": {**icon(9, "bottom_middle", 0, -3), "keep_ratio": False, "size": ["100%", 9]}}])
    d["f_m"] = entry("[FM]", ["100%c + 14px", 20], [{"row": {"type": "stack_panel", "orientation": "horizontal", "size": ["100%c", 16], "controls": [{"icon": icon(16)}, {"g": {"type": "panel", "size": [3, 14]}}, {"name": {**L(["default", 10], .95, y=4), "anchor_from": "top_left", "anchor_to": "top_left"}}]}}])
    d["f_go"] = entry("[FG]", ["100%", 28], [{"yes": panel(["100%", "100%"], face("pri", "pri_hot", "pri_down", ONPRI), layer=0, bindings=unless("[NO]"))}, {"no": panel(["100%", "100%"], face("btn", "btn", "btn", SOFT), layer=0, bindings=when("[NO]"))}]); d["f_a"] = entry("[FA]", ["100%", 28], face("btn", "btn_hot", "btn_down", IVORY)); d["f_t"] = entry("[FT]", ["100%", 18], [{"t": L(["100%", 10], 1, OCHRE, al="center", a="center")}])
    d["forge"] = {"type": "panel", "size": ["100%", "100%"], "bindings": title_is("[RPG:F]"), "controls": [ground, {"safe": safe([{"title": title(44, 14)}, {"chips": {**panel(["70%", 14], [{"c": each("chip", ["100%c", 14], "horizontal", **at("right_middle"))}], "top_right", -40, 15, 3), "clips_children": True}}, {"line": pic("rule", ["100% - 28px", 1], "top_middle", 0, 38)}, {"desk": panel(["100%", "100% - 44px"], [
        {"both": panel(["100% - 36px", 134], [{"thing": panel(["42%", "100%"], [{"c": each("f_c", ["100%", 72], **at("top_middle"), layer=2)}, {"v": each("f_v", ["100%", 20], **at("top_middle", 0, 74), layer=3)}, {"p": each("f_p", ["100%", 10], **at("top_middle", 0, 97), layer=3)}, {"t": each("f_t", ["100%", 18], **at("top_middle", 0, 111), layer=3)}])},
            {"facts": panel(["56%", "100%"], [{"l": {**each("f_l", ["50% - 3px", 33], **at("top_left")), "clips_children": True}}, {"r": {**each("f_r", ["50% - 3px", 33], **at("top_right")), "clips_children": True}}, {"k": each("f_k", ["50%", 48], **at("top_left", 0, 37))}, {"w": each("f_w", ["50%", 48], **at("top_right", 0, 37))}, {"b": each("f_b", ["100%", 34], **at("top_left", 0, 82))}, {"m": each("f_m", ["100%c", 20], "horizontal", **at("top_left", 0, 116))}], "top_right", layer=3)}], "center", 0, -17, 2)},
        {"a": each("f_a", ["30%", 28], **at("bottom_left", 18, -9), layer=4)}, {"go": each("f_go", ["58%", 28], **at("bottom_right", -18, -9), layer=4)}], "bottom_left")}])}, {"all_veil": veil("[NEW]", ["100% + 120px", "100% + 80px"], "center")}]}
    return settle(d)
def build(rp):                                              # rp: the unpacked resource pack of Line Age
    out = os.path.join(rp, T); art.build(out); icons.build(rp); art.quiet(out); art.hush(os.path.join(rp, 'textures/ui/rpg')); ui = os.path.join(rp, "textures/ui")      # the forms with fields stay the game's own, on the same paper with the same buttons
    for a, b in (("dialog_background_opaque", "paper"), ("dialog_background_opaque_overlap_bottom", "paper"), ("button_borderless_light", "pale"), ("button_borderless_lighthover", "btn_hot"), ("button_borderless_lightpressed", "btn_down")): [shutil.copy(f"{out}/{b}.{e}", f"{ui}/{a}.{e}") for e in ("png", "json")]
    g = os.path.join(rp, "ui/_global_variables.json"); v = json.load(open(g)); v.update({"$title_text_color": IVORY}); json.dump(v, open(g, "w"), indent=1)      # (the game's own windows stand on the same black: their titles were dark grey)
    h = os.path.join(rp, "ui/rpg_hud.json"); w = open(h, encoding="utf-8").read(); w2 = re.sub(r'("bag_button@common\.button"\s*:\s*\{.*?"offset"\s*:\s*\[)\s*10\s*,', r"\1 -14,", w, count=1, flags=re.S); assert w != w2; open(h, "w", encoding="utf-8").write(w2)      # (the bag stood half in the round corner of a telephone)
    art.hud(os.path.join(rp, "textures/ui"), icons)
    json.dump(build_form(), open(os.path.join(rp, "ui/rpg_form.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    f = os.path.join(rp, "ui/_ui_defs.json"); d = json.load(open(f)); d["ui_defs"] = [u for u in d["ui_defs"] if u != "ui/rpg_forge.json"]; json.dump(d, open(f, "w")); g = os.path.join(rp, "ui/rpg_forge.json"); os.path.exists(g) and os.remove(g)
if __name__ == "__main__":
    import sys; build(sys.argv[1])
