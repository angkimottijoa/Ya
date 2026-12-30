"""The game's OWN inventory (what the player opens with its key or the ... button), laid out as the add-on's windows are: on the left who one is and what one can do, on the right the figure, the armour,
the 2 x 2 to craft in, the bag and the slots at hand. Every cell is the game's own (common.container_item on the game's own collections), so dragging, splitting and stacking are untouched.
  The numbers: a screen of the game can not ask a script anything, but it can read what is written on a thing in the bag. arcania/add/bp/scripts/invsheet.js writes them on the tool that is fixed in the ninth slot,
    one to a line with an empty line between; here each is read (#hover_text) and shown through a small window that lets one line be seen. LINES is the order, the same as there.
  What a thing is: the cell that is chosen (touched) has its picture and its words shown in a page of their own, right beside the bag (told).
  A button at the lower left calls up the game's own screen, for its recipe book, in survival and in creative; in creative the switch in the bar calls up the list of all things.
  The game's small chest (and with it the storage, rpg:vchest) wears the same: chest()."""
import json, os
from lineage_ui import pic, panel, at, view, CREAM, INK, SOFT, OCHRE
LINES = ["name", "level", "", "class", "", "bar", "", "xp", "", "hp", "", "atk", "", "def", "", "row", "row", "row", "row", "row", "row"]      # (name: the game's own line on top)
W, H, L, R, BODY = 318, 198, 124, 176, 162; FULL = ["100%", "100%"]; ICO = "textures/ui/rpg/icons/"; SAND_ = [.69, .59, .44]
def text(words, scale=1.0, col=INK, a="left_middle", x=0, y=0, layer=4, **k): return {"type": "label", "text": words, "localize": False, "shadow": False, "color": col, "font_scale_factor": scale, "size": ["default", 10], **at(a, x, y), "layer": layer, **k}
def line(what, w, scale, col, al, x, y, n=1):          # one line (or n) of what is written on the tool
    h = 10 * scale; side = {"left": "top_left", "right": "top_right", "center": "top_middle"}[al]
    return panel([w, h * n + (0 if n > 1 else 2)], [{"t": {"type": "label", "text": "#said", "localize": False, "shadow": False, "color": col, "font_scale_factor": scale, "text_alignment": al, "size": [240, "default"], **at(side, 0, -h * LINES.index(what) + (0 if n > 1 else 1)), "layer": 1,
        "bindings": [{"binding_type": "collection_details", "binding_collection_name": "hotbar_items"}, {"binding_name": "#hover_text", "binding_name_override": "#said", "binding_type": "collection", "binding_collection_name": "hotbar_items", "binding_condition": "always_when_visible"}]}}], "top_left", x, y, 6, clips_children=True)
ribbon = lambda words, w, x, y: pic("ribbon", [w, 13], "top_left", x, y, layer=3, controls=[{"t": text(words, .9, CREAM, x=6, layer=2)}])
SIDE = ["100% - 324px", BODY]; WIDE = dict(size=["100% - 6px", H], max_size=[424, H])      # (the page beside the bag: 100 wide, less where the screen is narrow; the rest never gives way)
def told(colls, x=318, size=SIDE):                       # what the chosen thing is, in a page of its own right beside the bag. One leaf a cell, all shut but the chosen one's
    from_ = lambda c, name, to=None: {"binding_name": name, "binding_type": "collection", "binding_collection_name": c, **({"binding_name_override": to} if to else {})}; out = []
    for coll, idx in colls:
        leaf = lambda i: {"type": "panel", "size": FULL, "collection_index": i, "layer": 0, "visible": False, "bindings": [from_(coll, "#is_selected_slot", "#visible")], "controls": [{"page": pic("frame", FULL, layer=0, clips_children=True, controls=[
            {"stage": pic("tile", [24, 24], "top_left", 6, 5, layer=1)}, {"it@common.item_renderer": {"$item_collection_name": coll, "size": [18, 18], **at("top_left", 9, 8), "layer": 3}}, {"cap": text("아이템 설명", .85, OCHRE, "top_left", 36, 13)}, {"rule": pic("chip", ["100% - 14px", 1], "top_left", 7, 31, layer=1)},
            {"words": {"type": "label", "text": "#told", "localize": False, "shadow": False, "color": CREAM, "font_scale_factor": .85, "line_padding": 1, "size": ["100% - 14px", "default"], **at("top_left", 7, 35), "layer": 3,
                "bindings": [{"binding_type": "collection_details", "binding_collection_name": coll}, {**from_(coll, "#hover_text", "#told"), "binding_condition": "visible"}]}}])}]}
        out += [{f"{coll}{i}": {"type": "stack_panel", "orientation": "vertical", "size": FULL, "layer": 0, "collection_name": coll, "controls": [{"leaf": leaf(i)}]}} for i in idx]      # (each in a stack of its own: a plain panel does not hand the number of the cell on, and no leaf ever opened)
    idle = {"idle": pic("frame", FULL, layer=0, controls=[{"cap": text("아이템 설명", .85, OCHRE, "top_middle", 0, 8)}, {"rule": pic("chip", ["100% - 14px", 1], "top_middle", 0, 22, layer=1)}, {"t": text("아이템을 누르면", .8, SAND_, "center", 0, 0)}, {"t2": text("여기에 나옵니다", .8, SAND_, "center", 0, 11)}])}
    return panel(size, [idle, {"leaves": panel(FULL, out, layer=4)}], "top_left", x, 30, 8)
def held():                                              # (what every screen of the game with cells in it has: what is being carried, and the tips)
    return [{"take@common.inventory_take_progress_icon_button": {}}, {"held@common.inventory_selected_icon_button": {}}, {"hold@common.inventory_take_progress_icon_button": {}}, {"named@common.selected_item_details_factory": {}}, {"locked@common.item_lock_notification_factory": {}}, {"flying@common.flying_item_renderer": {"layer": 40}}]
def purse(x):                                            # the money, in the bar
    return {"purse": {"type": "stack_panel", "orientation": "horizontal", "size": [78, 14], **at("top_left", x, 5), "layer": 9, "collection_name": "hotbar_items", "controls": [{"tool": {**panel([78, 14], [{"plate": pic("chip", FULL, layer=0)}, {"coin": pic(ICO + "gold", [11, 11], "left_middle", 3, 0, layer=2)}, {"sum": line_at(15, 58, .9, CREAM, 16, 2)}]), "collection_index": 8}}]}}
def ground(title, icon): return [{"ground": pic("board", FULL, layer=0)}, {"specks": panel(["100% - 4px", "100% - 4px"], [{"g": pic("grain", [480, 360], "top_left", layer=0)}], "center", clips_children=True, layer=1)},
        {"bar": pic("bar", ["100%", 26], "top_left", layer=2, controls=[{"lit": pic("bar_lit", ["46%", 23], "top_left", 1, 1, layer=1)}, {"i": pic(ICO + icon, [16, 16], "left_middle", 8, -1, layer=2)}, title])}, {"shut@common.close_button": {**at("top_right"), "offset": [-3, 2], "layer": 12}}]
def chest():
    """The game's small chest, the same way: its 27 cells over the bag's, and beside them what the chosen thing is. (A telephone's own chest screen, where the game uses that one, is left as it is.)"""
    grid = lambda coll, tmpl, y, dims=(9, 3), **k: {"type": "grid", "size": [162, 18 * dims[1]], **at("top_left", 7, y), "grid_dimensions": list(dims), "grid_item_template": tmpl, "collection_name": coll, "layer": 4, **k}
    right = panel([R, BODY], [{"up": pic("frame", [R, 62], "top_left", 0, 0, layer=2)}, {"box": grid("container_items", "chest.chest_grid_item", 4)}, {"r": ribbon("인벤토리", 60, 0, 65)},
        {"things": grid("inventory_items", "common.grid_item_for_inventory", 80)}, {"belt": pic("frame", [R, 24], "top_left", 0, 138, layer=2)}, {"hand": grid("hotbar_items", "common.grid_item_for_hotbar", 141, (9, 1))}], "top_left", 6, 30, 3)
    title = {"t": {"type": "label", "text": "$container_title", "localize": "$localize_title", "shadow": False, "color": CREAM, "font_scale_factor": 1.1, "size": ["default", 10], **at("left_middle", 30, -1), "layer": 4, "enable_profanity_filter": True}}
    return {"namespace": "chest", "small_chest_panel": {"type": "panel", "controls": [{"pad@common.container_gamepad_helpers": {}}, *held(), {"root_panel@common.root_panel": {"size": [W, H], "layer": 1, "controls": [*ground(title, "bag"), purse(202), {"cells": right}, {"told": told([("container_items", range(27)), ("inventory_items", range(27)), ("hotbar_items", range(8))], 188, [L, BODY])}, {"cursor@common.gamepad_cursor_button": {}}]}}]}}
def build():
    d = {"namespace": "bwinv"}
    # what one can do
    card = lambda tex, ic, name, x: pic(tex, [40, 44], "top_left", x, 45, layer=2, controls=[{"i": pic(ICO + ic, [12, 12], "top_middle", 0, 6, layer=2)}, {"n": text(name, .85, SOFT, "top_middle", 0, 19)}])
    rows = ["마나", "근접 피해", "원거리 피해", "마법 피해", "치명타"]; TOP, STEP = 96, 13
    d["sheet"] = panel([L, BODY], [
        {"head": pic("frame", [L, 42], "top_left", 0, 0, layer=2, controls=[{"lv": pic("level", [33, 33], "left_middle", 5, 0, layer=2)}, {"track": pic("chip", [78, 9], "top_left", 42, 16, layer=2)}, {"e": text("EXP", .75, OCHRE, "top_left", 43, 27)}])},
        {"level": line("level", 34, 1, CREAM, "center", 4.5, 15)}, {"class": line("class", 76, .9, CREAM, "left", 43, 5)}, {"bar": line("bar", 76, .72, CREAM, "left", 44, 16)}, {"xp": line("xp", 58, .75, CREAM, "right", 60, 27)},
        {"c1": card("card_a", "hp", "체력", 0)}, {"c2": card("card_b", "class", "공격력", 42)}, {"c3": card("card_c", "armor", "방어력", 84)},
        {"hp": line("hp", 40, .95, INK, "center", 0, 75)}, {"atk": line("atk", 40, .95, INK, "center", 42, 75)}, {"def": line("def", 40, .95, INK, "center", 84, 75)},
        *[{f"g{i}": pic("row", [L, STEP - 1], "top_left", 0, TOP - 3 + i * STEP, layer=2, controls=[{"n": text(n, .9, SOFT, x=6)}])} for i, n in enumerate(rows)],
        *[{f"v{i}": line_at(16 + i, 62, .9, INK, L - 68, TOP - 2 + i * STEP)} for i in range(len(rows))]], layer=2)
    # the bag
    cell = {"$button_ref": "crafting.inventory_container_slot_button", "$background_images": "crafting.container_cell_images"}
    grid = lambda size, dims, coll, tmpl, x, y, **k: {"type": "grid", "size": size, **at("top_left", x, y), "grid_dimensions": dims, "grid_item_template": tmpl, "collection_name": coll, "layer": 4, **cell, **k}
    worn = lambda n, over, px: {f"{n}@common.container_item": {"grid_position": px, "$cell_overlay_ref": over, "$button_ref": "crafting.no_coalesce_container_slot_button"}}
    one = lambda i, **k: {f"a{i}@common.grid_item_for_hotbar": {"collection_index": i, **at("top_left", 18 * i, 0), **cell, **k}}
    d["plain_mark"] = pic("textures/ui/highlight_slot", ["100% - 2px", "100% - 2px"], alpha=.8)
    d["bag"] = panel([R, BODY], [
        {"figure": pic("frame", [54, 74], "top_left", 0, 0, layer=2, controls=[{"stand": pic("stand", [44, 11], "bottom_middle", 0, -6, layer=1)}, {"at": panel([30, 30], [{"me": {"type": "custom", "renderer": "live_player_renderer", "property_bag": {"#look_at_cursor": True}, "layer": 8, **at("center")}}], "center", 0, -12, 2)},
            {"hide@crafting.hide_armor_control": {**at("bottom_left", 5, -5)}}])},
        {"r1": ribbon("갑옷", 44, 57, 0)}, {"wear": pic("frame", [44, 44], "top_left", 57, 11, layer=2)},
        # (the four pieces two by two: the game's collection runs 0 to 3 in the order read)
        {"armour": {"type": "grid", "size": [36, 36], **at("top_left", 61, 15), "layer": 4, "grid_dimensions": [2, 2], "$item_collection_name": "armor_items", "collection_name": "armor_items", "controls": [worn("head", "crafting.armor_overlay_helmet", [0, 0]), worn("chest", "crafting.armor_overlay_chest", [1, 0]), worn("legs", "crafting.armor_overlay_legs", [0, 1]), worn("feet", "crafting.armor_image_feet", [1, 1])]}},
        {"off": {"type": "grid", "size": [18, 18], **at("top_left", 70, 56), "layer": 4, "grid_dimensions": [1, 1], "$item_collection_name": "offhand_items", "collection_name": "offhand_items", "controls": [worn("offhand", "crafting.armor_overlay_shield", [0, 0])]}},
        {"r2": ribbon("제작", 44, 104, 0)}, {"bench": pic("tile", [72, 63], "top_left", 104, 11, layer=2, controls=[{"go": pic("i_go", [8, 9], "center", 9.5, 0, layer=2)}])},
        {"craft": {"type": "grid", "size": [36, 36], **at("top_left", 108, 24.5), "layer": 4, "grid_dimensions": [2, 2], "collection_name": "crafting_input_items", "controls": [{f"c{x}{y}@crafting.crafting_input_grid_item": {"grid_position": [x, y]}} for y in (0, 1) for x in (0, 1)]}},
        {"made@crafting.output_grid_2x2": {**at("top_left", 154, 33.5), "layer": 4}},
        {"things": grid([162, 54], [9, 3], "inventory_items", "common.grid_item_for_inventory", 7, 78)},
        {"belt": pic("frame", [R, 26], "top_left", 0, 136, layer=2)},
        {"hand": {"type": "stack_panel", "orientation": "horizontal", "size": [162, 18], **at("top_left", 7, 140), "layer": 4, "collection_name": "hotbar_items", "controls": [one(i) for i in range(8)] + [one(8, **{"$highlight_control": "bwinv.plain_mark"})]}}], layer=2)
    for o in d["bag"]["controls"][-1]["hand"]["controls"]: [v.update(offset=[0, 0]) for v in o.values()]
    # the window
    d["ours@common.root_panel"] = {**WIDE, "layer": 6, "controls": [*ground({"t": text("인벤토리", 1.2, CREAM, x=30, y=-1)}, "bag"), purse(92),
        {"read": {"type": "stack_panel", "orientation": "horizontal", "size": [L, BODY], **at("top_left", 6, 30), "layer": 3, "collection_name": "hotbar_items", "controls": [{"tool@bwinv.sheet": {"collection_index": 8}}]}},
        {"bag@bwinv.bag": {"offset": [136, 30], "layer": 3}}, {"told": told([("inventory_items", range(27)), ("hotbar_items", range(8)), ("armor_items", range(4)), ("offhand_items", range(1))])}]}
    # the recipe book: a button that stays where it is, whichever of the two is up
    for n, tex in (("off", "btn"), ("off_hot", "btn_hot"), ("on", "pri"), ("on_hot", "pri_hot")):
        d["book_" + n] = pic(tex, FULL, layer=1, controls=[{"t": text("제작책" if n[:3] == "off" else "인벤토리", .8, CREAM, "center", 0, -1)}])
    book = {"bw_book@common.toggle": {"size": ["100%", "100%"], "$toggle_name": "bw_book", "$toggle_binding_type": "none", "$toggle_default_state": False, "$toggle_property_bag": {"#toggle_state": False},
        **{f"${a}{b}_control": f"bwinv.book_{'off' if a == 'unchecked' else 'on'}{'_hot' if 'hover' in b else ''}" for a in ("checked", "unchecked") for b in ("", "_hover", "_locked", "_locked_hover")}}}
    open_ = {"binding_type": "view", "source_control_name": "bw_book", "source_property_name": "#toggle_state", "target_property_name": "#book"}
    # with the classic screens the game has a switch of its own in creative (the list of all things or the bag): that one is used for the list, and stands in the bar; the recipe book has the button at the lower left
    def screen(theirs, extra, own):
        wide = {"binding_name": "#is_creative_layout"}; up = "(#is_creative_layout or #book)" if own else "#book"; ask = [wide, open_] if own else [open_]
        return {"type": "panel", "size": FULL, "controls": [
            {"theirs": {"type": "panel", "size": FULL, "layer": 1, "bindings": [*ask, view(up)], "controls": [{f"own@{theirs}": {}}]}},
            {"new": {"type": "panel", "size": FULL, "layer": 1, "bindings": [*ask, view(f"(not {up})")], "controls": [{"ours@bwinv.ours": {}}, *extra,
                *held()]}},
            {"book": {**panel([44, 14], [book], "bottom_left", 3, 0, 30), **({"bindings": [wide, view("(not #is_creative_layout)")]} if own else {})}}]}
    d["classic"] = screen("crafting.recipe_inventory_screen_content", [{"all": panel(WIDE["size"], [{"on": panel([110, 18], [{"sw@crafting.creative_layout_toggle": {**at("right_middle")}}, {"t": text("전체 아이템", .85, CREAM, "right_middle", -30, 0)}], "top_right", -30, 4, bindings=[{"binding_name": "#is_creative_layout_button_visible", "binding_name_override": "#visible"}])}], "center", layer=20, max_size=WIDE["max_size"])}], True); d["pocket"] = screen("crafting_pocket.recipe_inventory_screen_content_pocket", [{"cursor@common.gamepad_cursor_button": {}}], False)
    return d
def line_at(k, w, scale, col, x, y):                  # the k-th line, by its number
    p = line("row", w, scale, col, "right", x, y); p["controls"][0]["t"]["offset"] = [0, -10 * scale * k + 1]; return p
def write(rp):
    dump = lambda f, o: json.dump(o, open(os.path.join(rp, "ui", f), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    dump("bw_inv.json", build())
    same = {"send_telemetry": False, "$screen_bg_content": "common.screen_background", "$screen_background_alpha": .4}
    dump("inventory_screen.json", {"namespace": "crafting", "inventory_screen@crafting.inventory_screen_base": {**same, "$screen_content": "bwinv.classic", "$top_half_variant": "crafting.survival_panel_top_half"}})
    dump("inventory_screen_pocket.json", {"namespace": "crafting_pocket", "inventory_screen_pocket@crafting_pocket.inventory_screen_pocket_base": {**same, "$screen_content": "bwinv.pocket", "$top_half_variant": "crafting_pocket.survival_panel_pocket"}})
    dump("chest_screen.json", chest())
    f = os.path.join(rp, "ui/_ui_defs.json"); d = json.load(open(f)); d["ui_defs"] = [u for u in d["ui_defs"] if u != "ui/bw_inv.json"] + ["ui/bw_inv.json"]; json.dump(d, open(f, "w"))
if __name__ == "__main__":
    import sys; write(sys.argv[1])
