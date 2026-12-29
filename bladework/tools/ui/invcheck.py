"""The game's own inventory, laid out anew (tools/lineage_inv.py): does all it names stand in the game's own files, and does it fit every screen with nothing on anything else?
  python3 invcheck.py <rp> <folder with the game's ui json (Mojang/bedrock-samples resource_pack/ui)> <the game's textures/..>"""
import json, os, re, sys
rp, van, tex = sys.argv[1:4]; bad = []
def load(f):
    s = open(f, encoding="utf-8-sig").read(); s = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m[1] or "", s, flags=re.S); return json.loads(re.sub(r",(\s*[}\]])", r"\1", s))
ns = {}
for f in os.listdir(van):
    try: d = load(os.path.join(van, f))
    except Exception: continue
    if d.get("namespace"): ns.setdefault(d["namespace"], {}).update({k.split("@")[0]: v for k, v in d.items() if k != "namespace"})
I = load(f"{rp}/ui/bw_inv.json"); ns["bwinv"] = {k.split("@")[0]: v for k, v in I.items()}; refs = set(); pics = set(); asked = set()
def walk(n):
    if isinstance(n, dict):
        for k, v in n.items():
            if "@" in k and not k.split("@")[1].startswith("$"): refs.add(k.split("@")[1])
            if k in ("grid_item_template", "$button_ref", "$background_images", "$cell_overlay_ref", "$highlight_control") or k.endswith("_control") and isinstance(v, str): refs.add(v)
            if k == "texture": pics.add(v)
            if k == "binding_name": asked.add(v)
            walk(v)
    elif isinstance(n, list): [walk(v) for v in n]
walk(I)
for f, a, b in (("inventory_screen.json", "crafting", "inventory_screen"), ("inventory_screen_pocket.json", "crafting_pocket", "inventory_screen_pocket")):
    o = load(f"{rp}/ui/{f}"); k = next(k for k in o if k != "namespace"); was = next(v for q, v in load(f"{van}/{f}").items() if q == k); now = {**was, **o[k]}; diff = {q for q in now if now[q] != was.get(q)}
    if o["namespace"] != a or diff != {"$screen_content"}: bad.append(f"{f}: changes {diff}")
    refs.add(o[k]["$screen_content"]); refs.add(was["$screen_content"])
for r in refs:
    n, _, k = r.partition(".")
    if k not in ns.get(n, {}): bad.append("no such control: " + r)
for p in pics:
    if not any(os.path.exists(f"{r}/{p}.png") or os.path.exists(f"{r}/{p}.tga") for r in (rp, tex)): bad.append("no picture: " + p)
game = json.dumps([v for k, v in ns.items() if k != "bwinv"])
for a in asked:
    if a not in game: bad.append("the game never says " + a)
if "ui/bw_inv.json" not in load(f"{rp}/ui/_ui_defs.json")["ui_defs"]: bad.append("not listed")
h = ns["bwinv"]["ours"]["size"][1]; most = ns["bwinv"]["ours"]["max_size"][0]      # (as wide as the screen lets it be: the page that says what a thing is takes what is left)
for W, H in [(427, 240), (455, 341), (468, 216), (480, 270), (511, 236), (390, 293), (585, 270), (633, 292), (640, 360), (512, 384)]:
    w = min(W - 6, most); left = (W - w) / 2; low = (H - h) / 2
    if low < 5 or w - 324 < 60: bad.append(f"too large for {W}x{H}")
    if left < 47 and low < 14 - 6: bad.append(f"the recipe book's button on what is in the window at {W}x{H}")
def boxes(n, x=0, y=0): 
    for c in n["controls"]:
        for k, v in c.items():
            if isinstance(v.get("size"), list) and all(isinstance(z, (int, float)) for z in v["size"]) and v.get("anchor_from") == "top_left": yield k, v["offset"][0], v["offset"][1], *v["size"], v["layer"]
for part in ("bag", "sheet"):
    B = list(boxes(ns["bwinv"][part])); pw, ph = ns["bwinv"][part]["size"]
    for i, (k, x, y, a, b, l) in enumerate(B):
        if x < 0 or y < 0 or x + a > pw + .1 or y + b > ph + .1: bad.append(f"{part}: {k} runs out")
        for q, x2, y2, a2, b2, l2 in B[i + 1:]:
            if l == l2 == 4 and min(x + a, x2 + a2) - max(x, x2) > .1 and min(y + b, y2 + b2) - max(y, y2) > .1: bad.append(f"{part}: {k} on {q}")
print(len(refs), "controls,", len(pics), "pictures;", "\n".join(bad) or "all there, nothing on anything"); sys.exit(bool(bad))
