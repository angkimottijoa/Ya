"""Draws the game's own inventory as tools/lineage_inv.py lays it out, with the game's cells stood in for. python3 invview.py <rp> <out.png> <WxH> [creative|-] [the chosen cell, e.g. hotbar_items:0] [chest]  (VANILLA as for uiview.py)"""
import sys, os
from uiview import Pack, View, scene
rp, out, size = sys.argv[1:4]; W, H = map(int, size.split("x")); p = Pack(rp)
SAID = "모험가의 도구\n§r37\n§r \n§r모험가\n§r \n§r§a" + "|" * 19 + "§8" + "|" * 21 + "\n§r \n§r8,120/1.7만\n§r \n§r1,240\n§r \n§r2,480\n§r \n§r315\n§r \n§r16만G\n§r460\n§r+10%\n§r+7%\n§r+10%\n§r5% x1.5"
im = lambda t, n=16, **k: {"type": "image", "size": [n, n], "texture": t, "keep_ratio": False, **k}
bwb = lambda n: "textures/bwb/" + n
THINGS = {("inventory_items", i): t for i, t in enumerate([f for f in ("log", "chest", "crafting_table", "grass", "dirt", "oak_stairs") ])}
C = p.ns["common"]; X = p.ns.setdefault("crafting", {})
cell = lambda coll: (None, {"type": "panel", "size": [18, 18], "controls": [{"bg": im("textures/ui/cell_image", 18, layer=1)}, {"it": im("#pic", 16, layer=7, bindings=[{"binding_name": "#pic", "binding_type": "mock", "coll": coll}])}, {"over@$cell_overlay_ref": {"layer": 3}}]})
C.update({"container_item": cell("worn"), "grid_item_for_inventory": cell("inventory_items"), "grid_item_for_hotbar": cell("hotbar_items"), "root_panel": (None, {"type": "panel"}), "close_button": (None, im("textures/ui/close_button_default", 15)),
    "toggle": (None, {"type": "panel", "controls": [{"u@bwinv.book_off": {}}]}), **{k: (None, {"type": "panel", "size": [0, 0]}) for k in ("inventory_take_progress_icon_button", "inventory_selected_icon_button", "selected_item_details_factory", "item_lock_notification_factory", "flying_item_renderer", "gamepad_cursor_button")}})
for k, t in (("helmet", "helmet"), ("chest", "chestplate"), ("legs", "leggings"), ("shield", "shield")): X["armor_overlay_" + k] = (None, im("textures/ui/empty_armor_slot_" + t))
X["armor_image_feet"] = (None, im("textures/ui/empty_armor_slot_boots")); X["hide_armor_control"] = (None, {"type": "panel", "size": [0, 0]}); X["crafting_input_grid_item"] = cell("craft"); X["output_grid_2x2"] = (None, {"type": "panel", "size": [18, 18], "controls": [{"c@common.container_item": {}}]})
X["creative_layout_toggle"] = (None, im("textures/ui/recipe_book_button_borderless_light", 18, size=[25, 18])); X["recipe_inventory_screen_content"] = (None, {"type": "panel", "size": [0, 0]})
MODE, SEL, CHEST = (sys.argv + ["-", "-", ""][len(sys.argv) - 4:])[4:7]; SEL = SEL.split(":")
WORDS = "청룡의 창 §7+7\n§8──────────────\n§f공격력 §e246\n§f치명타 §e+6%\n\n§b〈건기〉 §7파도와 함께 앞으로 꿰뚫는다\n§b〈승룡〉 §7폭풍을 부르고 번개로 내려꽂는다\n\n§8강화하면 공격력이 오릅니다"
import json
p.ns["chest"] = {k.split("@")[0]: (k.split("@")[1] if "@" in k else None, v) for k, v in json.load(open(os.path.join(rp, "ui/chest_screen.json"))).items() if isinstance(v, dict)}; p.ns["chest"]["chest_grid_item"] = cell("container_items"); C["container_gamepad_helpers"] = (None, {"type": "panel"}); C["item_renderer"] = (None, im("textures/items/rpg/cheongryong_sword", 20, layer=7)); p.glob.update({"$container_title": "가상 상자", "$localize_title": False})
class Inv(View):
    def make(s, key, spec, vars_, env, idx, ns):
        if key == "root@rpg_form.router": key = "root@chest.small_chest_panel" if CHEST else "root@bwinv.classic"
        idx = spec.get("collection_index", idx); env = {**env, "#is_creative_mode": MODE == "creative", "#book": False, "#is_creative_layout": False, "#visible": True, "#toggle_state": False, "#said": SAID}
        n = super().make(key, spec, vars_, env, idx, ns)
        if n and n.type == "label" and n.d.get("text") == "#said": n.env["#said"] = SAID
        if n and n.name == "it": n.env["#texture"] = bwb(THINGS_AT.get(idx, "")) if n.d.get("bindings", [{"coll": ""}])[0]["coll"] == "inventory_items" and idx in THINGS_AT else ITEMS.get((n.d.get("bindings", [{"coll": ""}])[0].get("coll"), idx), "")
        if n and n.d.get("text") == "#told": n.env["#told"] = WORDS
        if n and any(b.get("binding_name") == "#is_selected_slot" for b in n.d.get("bindings", []) if isinstance(b, dict)): n.vis = [n.d["bindings"][0]["binding_collection_name"], str(idx)] == SEL
        return n
names = os.listdir(os.path.join(rp, "textures/bwb")); THINGS_AT = {i: next((n[:-4] for n in names if n[:-4] == t or n[:-4].startswith(t)), "") for (_, i), t in THINGS.items()}
ITEMS = {("hotbar_items", 0): "textures/items/rpg/cheongryong_sword", ("hotbar_items", 8): "textures/items/rpg/menu", ("hotbar_items", 1): "textures/items/rpg/enh_stone_1"}
v = Inv(p, {"title": "", "body": "", "buttons": [["", ""]] * 40}, (W, H)); v.draw(scene(W, H)).convert("RGB").save(out); print(*dict.fromkeys(v.warn), sep="\n")
