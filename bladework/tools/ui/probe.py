"""A tiny add-on that asks a device what its windows can do (tools/lineage_ui.py would build only the window that is seen, if it can):   python3 probe.py <out.mcaddon>
Rows of the first window, and what stands there if it works: 1 plain list 4 squares, 2 list bound while seen 4, 3 no more than one 1, 4 length out of the title 2, 5 both 2 and 3: 1.
Then two windows that carry the same six thousand hidden things: A builds them, B should not."""
import json, sys, zipfile, zlib, struct
B, TITLE, TXT = "form_buttons", {"binding_name": "#title_text"}, {"binding_name": "#form_button_text", "binding_type": "collection", "binding_collection_name": "form_buttons"}
view = lambda s, t="#visible": {"binding_type": "view", "source_property_name": s, "target_property_name": t}
at = lambda a, x=0, y=0: {"anchor_from": a, "anchor_to": a, "offset": [x, y]}
text = lambda t, x, y, s=1.0, **k: {"type": "label", "text": t, "localize": False, "color": [1, 1, 1], "font_scale_factor": s, "size": ["default", "default"], **at("top_left", x, y), "layer": 5, **k}
count = lambda **k: {"binding_name": "#form_button_contents", "binding_name_override": "#collection_length", **k}
row = lambda bind, **fac: {"type": "stack_panel", "orientation": "horizontal", "size": [120, 14], "collection_name": B, "factory": {"name": "buttons", **fac}, "bindings": bind}
SQ = {"control_ids": {"button": "@bwt.square"}}
tap = lambda i, x: {"type": "stack_panel", "size": [110, 26], **at("bottom_left", x, -12), "collection_name": B, "layer": 6, "controls": [{"b@common.button": {"collection_index": i, "$pressed_button_name": "button.form_button_click", "prevent_touch_input": True, "size": ["100%", "100%"], "bindings": [{"binding_type": "collection_details", "binding_collection_name": B}],
    "controls": [{"default": {"type": "image", "texture": "textures/ui/White", "color": [.45, .2, .15], "size": ["100%", "100%"]}}, {"hover": {"type": "image", "texture": "textures/ui/White", "color": [.65, .3, .2], "size": ["100%", "100%"]}}, {"pressed": {"type": "image", "texture": "textures/ui/White", "color": [.3, .1, .1], "size": ["100%", "100%"]}}, {"t": {"type": "label", "text": "#form_button_text", "localize": False, "color": [1, 1, 1], "layer": 3, "bindings": [TXT]}}]}}]}
ROWS = [("1", row([count()], **SQ)), ("2", row([count(binding_condition="always_when_visible")], **SQ)), ("3", row([count()], max_children_size=1, **SQ)),
        ("4", row([TITLE, view("((#title_text - 'BWT') * 1)", "#collection_length")], **SQ)), ("5", row([count(binding_condition="always_when_visible")], max_children_size=1, **SQ))]
page = lambda kids, cond: {"type": "panel", "size": ["100%", "100%"], "bindings": [TITLE, view(cond)], "controls": kids}; first = "(not ((#title_text - 'BWT') = #title_text))"; second = "((#title_text - 'BWT') = #title_text)"
UI = {"namespace": "bwt", "square": {"type": "panel", "size": [16, 14], "controls": [{"i": {"type": "image", "texture": "textures/ui/White", "color": [.4, .9, .4], "size": [12, 12]}}]},
    "bit": {"type": "label", "text": "#t", "size": [10, 10], "bindings": [TITLE, view("(#title_text - 'zz')", "#t"), view("(not ((#title_text - 'zy') = #title_text))")]},
    "ten": {"type": "stack_panel", "size": [10, 100], "controls": [{f"b{i}@bwt.bit": {}} for i in range(10)]}, "hundred": {"type": "stack_panel", "size": [10, 1000], "controls": [{f"t{i}@bwt.ten": {}} for i in range(10)]},
    "heavy": {"type": "panel", "size": [10, 10], "controls": [{f"h{i}@bwt.hundred": {}} for i in range(60)]},
    "never": {"type": "panel", "size": [0, 0], "bindings": [TITLE, view("(not ((#title_text - 'NEVER') = #title_text))")]},
    "lazy@bwt.never": {"controls": [{"f": {"type": "stack_panel", "size": [10, 10], "collection_name": B, "factory": {"name": "buttons", "max_children_size": 1, "control_ids": {"button": "@bwt.heavy"}}, "bindings": [count(binding_condition="always_when_visible")]}}]},
    "eager@bwt.never": {"controls": [{"h@bwt.heavy": {}}]},
    "long": {"type": "panel", "size": ["100%", "100%"], "controls": [{"bg": {"type": "image", "texture": "textures/ui/White", "color": [.12, .1, .1], "size": ["100% + 120px", "100% + 80px"], "layer": 0}},
        {"one": page([{"h": text("창 시험 1.0  -  이 화면을 찍어 주세요", 12, 8, 1.2)}, *[{f"n{n}": text(n, 14, 28 + 18 * i, 1.2)} for i, (n, _) in enumerate(ROWS)], *[{f"r{n}": {**r, **at("top_left", 34, 27 + 18 * i), "layer": 5}} for i, (n, r) in enumerate(ROWS)], {"a": tap(0, 12)}, {"b": tap(1, 128)}, {"c": tap(2, 244)}], first)},
        {"two": page([{"h": text("나 창", 12, 8, 1.6)}, {"c": tap(2, 12)}], second)}, {"lazy@bwt.lazy": {}}]},
    "modal": {"type": "panel", "size": ["100%", "100%"], "controls": [{"m@server_form.custom_form": {}}, {"eager@bwt.eager": {}}]}}
FORM = {"namespace": "server_form", "main_screen_content": {"size": ["100%", "100%"], "controls": [{"server_form_factory": {"type": "factory", "control_ids": {"long_form": "@bwt.long", "custom_form": "@bwt.modal"}}}]}}
JS = """import { world, system } from "@minecraft/server"; import { ActionFormData, ModalFormData } from "@minecraft/server-ui";
const busy = new Set(); const wait = (n) => new Promise((ok) => system.runTimeout(ok, n));
async function run(p) {
  if (busy.has(p.id)) return; busy.add(p.id);
  try { for (;;) {
    let r; for (let k = 0; k < 60; k++) { r = await new ActionFormData().title("BWT2").body("").button("가 창 열기").button("나 창 열기").button("닫기").button("-").show(p); if (r.cancelationReason !== "UserBusy") break; await wait(10); }
    if (r.canceled || r.selection > 1) return;
    if (r.selection === 0) await new ModalFormData().title("가 창").toggle("가 창").show(p); else await new ActionFormData().title("BWB").body("").button("-").button("-").button("닫기").button("-").show(p);
  } } catch (e) { console.warn(e); } finally { busy.delete(p.id); }
}
world.afterEvents.playerSpawn.subscribe((e) => { if (e.initialSpawn) system.runTimeout(() => run(e.player), 40); });
const low = new Set(); system.runInterval(() => { for (const p of world.getAllPlayers()) { if (p.isSneaking) { if (!low.has(p.id)) run(p); low.add(p.id); } else low.delete(p.id); } }, 4);
"""
U = [f"b7e0c1d4-55a1-4c0e-9f2b-0a6d3e5f7{n:03d}" for n in range(4)]; V = [1, 0, 0]
def man(name, u, mods, deps): return {"format_version": 2, "header": {"name": name, "description": "창 시험 (끝나면 지워도 됩니다)", "uuid": u, "version": V, "min_engine_version": [1, 21, 80]}, "modules": mods, "dependencies": deps}
with zipfile.ZipFile(sys.argv[1], "w", zipfile.ZIP_DEFLATED) as z:
    j = lambda n, d: z.writestr(n, json.dumps(d, ensure_ascii=False, indent=1))
    j("ProbeRP/manifest.json", man("창 시험 RP", U[0], [{"type": "resources", "uuid": U[1], "version": V}], [])); j("ProbeRP/ui/_ui_defs.json", {"ui_defs": ["ui/bwt.json"]}); j("ProbeRP/ui/bwt.json", UI); j("ProbeRP/ui/server_form.json", FORM)
    j("ProbeBP/manifest.json", man("창 시험 BP", U[2], [{"type": "script", "language": "javascript", "entry": "scripts/main.js", "uuid": U[3], "version": V}], [{"uuid": U[0], "version": V}, {"module_name": "@minecraft/server", "version": "2.0.0"}, {"module_name": "@minecraft/server-ui", "version": "2.0.0"}])); z.writestr("ProbeBP/scripts/main.js", JS)
