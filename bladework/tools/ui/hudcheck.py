"""What stands on the screen while playing: where each thing falls at the sizes of telephones, tablets and PCs, and whether any two meet. python3 hudcheck.py <rp> [picture.png]
(The game's own touch buttons are measured from a player's telephone and tablet: distances from the edges.)"""
import json, re, sys
from PIL import Image, ImageDraw
rp = sys.argv[1]; load = lambda f: json.loads(re.sub(r"(?m)^\s*//.*$", "", open(f"{rp}/ui/{f}", encoding="utf-8").read())); H = load("rpg_hud.json"); PB = load("hud_screen.json")["bw_parry_panel"]
R = {k.split("@")[0]: v for c in H["root"]["controls"] for k, v in c.items()}
def dim(v, whole):
    if isinstance(v, (int, float)): return v
    return sum((float(m[2][:-1]) * whole / 100 if m[2].endswith("%") else float(m[2].replace("px", ""))) * (-1 if m[1] == "-" else 1) for m in re.finditer(r"([+-]?)\s*([\d.]+(?:px|%)?)", v))
def put(a, off, w, h, W, Hh):
    v, _, s = a.partition("_") if a not in ("center",) else ("middle", "", "middle"); x = {"left": 0, "middle": (W - w) / 2, "right": W - w}[s if s in ("left", "right") else ("left" if v == "left" else "right" if v == "right" else "middle")]; y = {"top": 0, "bottom": Hh - h}.get(v, (Hh - h) / 2)
    return [x + dim(off[0], W), y + dim(off[1], Hh), x + dim(off[0], W) + w, y + dim(off[1], Hh) + h]
def parry(W, Hh):
    """Its place is measured from the screen's height, as the game's jump button is."""
    q = PB["controls"][0]["room"]; edge = W - (float(q["size"][0].split("%y")[0]) * Hh / 100 + float(q["size"][0].split("+")[1].strip(" px"))); b = q["controls"][0]["b"]; y = Hh + dim(b["offset"][1], Hh); return [edge - b["size"][0], y - b["size"][1], edge, y]
SIZES = {"phone": [(511, 236), (468, 216), (480, 240), (427, 240), (585, 270), (633, 292)], "tablet": [(477, 333), (455, 341), (390, 293), (512, 384)], "pc": [(640, 360), (480, 270), (640, 337), (427, 240)]}; LINES = 6; bad = 0; tiles = []
for kind, sizes in SIZES.items():
    for W, Hh in sizes:
        touch = kind != "pc"; q = R["rpg_quest_panel"]; v = q["variables"][0] if touch else {}; fs = .78 if touch else .85; mw, mh = (v.get("$rpg_qp_max") or q["$rpg_qp_max|default"]); w = min(dim(v.get("$rpg_qp_w") or q["$rpg_qp_w|default"], W), dim(mw, W)); need = LINES * 10 * fs + 18
        h = min(need, dim(mh, Hh)); box = put("top_right", q["offset"], w, h, W, Hh); b = H["bag_button@common.button"]; bag = put(b["anchor_from"], b["offset"], *b["size"], W, Hh); bag = [bag[0] + 6, bag[1] + 6, bag[2] - 6, bag[3] - 6]
        t = R["rpg_target_bar"]; P = {"map": [W - 119, 4, W - 42, 80], "bag": bag, "quest": box, "target": put("top_middle", t["offset"], *t["size"], W, Hh), "bars": [W / 2 - 115 + 0, Hh - 72, W / 2 + 115, Hh - 43], "slots": [W / 2 - 90, Hh - 56 + 12, W / 2 + 90, Hh - 31]}
        if touch: P["jump"] = [W - 70, Hh - 86, W - 32, Hh - 50] if Hh < 260 else [W - 91, Hh - 155, W - 46, Hh - 110] if 320 < Hh < 345 else [W - 60, Hh - 86, W - 32, Hh - 60]      # (telephone: 511x236; tablet: 477x333; between and beyond, not measured)
        P["menu"] = [W - 193, 50, W - 159, 84]; P["parry"] = parry(W, Hh); said = []
        for a in ("bag", "quest", "menu", "parry"):
            r = P[a]
            if r[0] < 0 or r[1] < 0 or r[2] > W or r[3] > Hh: said.append(f"{a} leaves the screen")
            for c in P:
                if c != a and min(r[2], P[c][2]) - max(r[0], P[c][0]) > .5 and min(r[3], P[c][3]) - max(r[1], P[c][1]) > .5: said.append(f"{a} on {c}")
        lines = int((h - 16) / (10 * fs)); said += [f"only {lines} lines of the quest"] if lines < min(LINES, 5 if Hh >= 230 else 3) else []; bad += len(said)
        a = P["parry"]; print(f"parry {a[0]:.0f} {a[1]:.0f}", kind, f"{W}x{Hh}", f"quest {w:.0f}x{h:.0f} ({lines} lines, {(w - 8) / (8 * fs):.0f} letters)", "; ".join(said) or "ok")
        im = Image.new("RGB", (W * 2, Hh * 2), (112, 142, 120)); g = ImageDraw.Draw(im)
        for n, r in P.items(): g.rectangle([z * 2 for z in r], fill={"quest": (40, 28, 24), "bag": (120, 70, 50)}.get(n, (70, 80, 78)), outline=(240, 220, 170)); g.text((r[0] * 2 + 4, r[1] * 2 + 3), n, fill=(255, 255, 255))
        tiles.append(im)
if len(sys.argv) > 2:
    s = Image.new("RGB", (1300 * 3, 800 * 5)); [s.paste(im, (i % 3 * 1300, i // 3 * 800)) for i, im in enumerate(tiles)]; s.resize((1950, 2000)).save(sys.argv[2])
print("faults:", bad); sys.exit(bool(bad))
