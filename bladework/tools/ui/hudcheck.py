"""What stands on the screen while playing: where each thing falls at the sizes of telephones, tablets and PCs, and whether any two meet. python3 hudcheck.py <rp> [picture.png [a player's telephone picture, a tablet's]]
The game keeps the HUD off the edges of a screen (EDGE: left and right, foot, head; measured from pictures of a tablet and a telephone with a notch); its touch buttons are measured from the same pictures."""
import json, re, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
rp = sys.argv[1]; load = lambda f: json.loads(re.sub(r"(?m)^\s*//.*$", "", open(f"{rp}/ui/{f}", encoding="utf-8").read())); H = load("rpg_hud.json"); M = load("hud_screen.json"); MAP = load("mm_ui/map.json")["root"]["controls"][0]["travel"]
R = {k.split("@")[0]: v for c in H["root"]["controls"] for k, v in c.items()}; R.update({k.split("@")[0]: v for k, v in H.items() if k != "root" and isinstance(v, dict)} | {"rpg_quest_panel": R["rpg_quest_panel"]})
def dim(v, whole, high=0):
    if isinstance(v, (int, float)): return v
    return sum(float(n) * {"%y": high / 100, "%": whole / 100, "px": 1, "": 1}[u] * (-1 if sg == "-" else 1) for sg, n, u in re.findall(r"([+-]?)\s*([\d.]+)(%y|%|px|)", v))
def look(o, k, touch):
    """A property as it stands on this kind of screen."""
    v = o[k]; vars_ = next((x for x in o.get("variables", []) if x["requires"] == "$pocket_edition"), {}) if touch else {}
    return (vars_.get(v) or o[v + "|default"]) if isinstance(v, str) and v.startswith("$") else v
SIZES = {"phone": [(511, 236), (468, 216), (480, 240), (427, 240), (585, 270), (633, 292)], "phone without a notch": [(520, 240), (468, 216), (585, 270)], "tablet": [(477.6, 333.6), (455, 341), (390, 293), (512, 384)], "pc": [(640, 360), (480, 270), (640, 337), (427, 240)]}
EDGE = {"phone": (20.5, 13, 0), "phone without a notch": (10, 3, 0), "tablet": (10, 2.5, 2.5), "pc": (0, 0, 0)}; LINES = 5
def places(kind, W, Hh):
    ex, foot, head = EDGE[kind]; w, h = W - 2 * ex, Hh - foot - head; touch = kind != "pc"
    def put(o, size=None, trim=0):
        sx, sy = size or look(o, "size", touch); sx, sy = dim(sx, w, h), dim(sy, h, h); ox, oy = look(o, "offset", touch); ox, oy = dim(ox, w, h), dim(oy, h, h); a = o["anchor_from"]
        x = ex + ox + (0 if "left" in a else w - sx if "right" in a else (w - sx) / 2); y = head + oy + (0 if "top" in a else h - sy if "bottom" in a else (h - sy) / 2); return [x + trim, y + trim, x + sx - trim, y + sy - trim]
    P = {}; t = look(MAP, "size", touch); x = ex + 4 + dim(t[0], w, h) + 22.88; P["map"] = [x + 3, head + 4, x + 79.7, head + 79]
    P["menu"] = put(M["rpg_menu_slot_panel"], trim=4); P["bag"] = put(R["bag_button"], trim=6); q = R["rpg_quest_panel"]; body = H["quest_popup"]["controls"][0]["content"]["controls"][2]["row"]["controls"][0]["body"]; fs = body["variables"][0]["$rpg_quest_fs"] if touch else body["$rpg_quest_fs|default"]
    mw, mh = look(q, "max_size", touch); qw = min(look(q, "size", touch)[0] if isinstance(look(q, "size", touch)[0], (int, float)) else (q["variables"][0] if touch else {"$rpg_qp_w": q["$rpg_qp_w|default"]})["$rpg_qp_w"], dim(mw, w)); need = LINES * 10 * fs + 10; qh = min(need, dim(mh, h)); P["quest"] = put({**q, "offset": look(q, "offset", touch)}, (qw, qh)); P["quest"][2] = min(P["quest"][2], P["quest"][0] + 4 + 24 * 4 * fs + 6)      # (its lines are cut at 24 half letters)
    r = M["bw_parry_panel"]["controls"][0]["room"]; b = r["controls"][0]["foot"]; px = ex + w - dim(r["size"][0], w, h); py = head + h - max(dim(b["size"][1], h, h), b["min_size"][1]); P["parry"] = [px + 4, py - 36, px + 36, py - 4]
    s = put(R["status_bar"]); P["bars"] = [s[0] + 30, s[1] + 7, s[0] + 275, s[1] + 33]; s = put(M["rpg_detached_hotbar_panel"]); c = s[1] + 98; P["slots"] = [(s[0] + s[2]) / 2 - 91, c - 13, (s[0] + s[2]) / 2 + 91, c + 14]
    P["target"] = put(R["rpg_target_bar"]); s = put(R["rpg_profile"], (90, 38)); P["status"] = s
    if touch: P["jump"] = [W - 70, Hh - 86, W - 32, Hh - 50] if Hh < 300 else [W - 91.4, Hh - 155, W - 46.4, Hh - 110]
    P["game's own"] = [W / 2 - 24, 2, W / 2 + 24, 16]; return P, (qh - 10) / (10 * fs)
if __name__ == "__main__":
    bad = 0
    for kind, sizes in SIZES.items():
        for W, Hh in sizes:
            P, lines = places(kind, W, Hh); said = []
            for a, r in P.items():
                if r[0] < -.6 or r[1] < -.6 or r[2] > W + .6 or r[3] > Hh + .6: said.append(f"{a} leaves the screen {[round(v) for v in r]}")
                for c, k in P.items():
                    slack = 3 if {a, c} == {"map", "quest"} else .5      # (the map is round: the quest's head stands beside its foot)
                    if a < c and min(r[2], k[2]) - max(r[0], k[0]) > .5 and  min(r[3], k[3]) - max(r[1], k[1]) > slack: said.append(f"{a} on {c}")
            if lines < LINES - .01: said.append(f"only {lines:.1f} lines of the quest")
            bad += len(said); print(kind, f"{W}x{Hh}", "map to the edge", round(W - P["map"][2], 1), "slots to the foot", round(Hh - P["slots"][3], 1), "|", "; ".join(said) or "ok")
    print("faults:", bad)
