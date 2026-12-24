"""The great performances as models of their own (사신수의 연기): bw:tiger_art (tools/tigermove.py), bw:azure_flight, bw:serpent_flight and bw:black_flight (tools/flightmove.py). Each is a beast's own model
with one long unbroken animation, the way it goes included: the entity is set down once and only stands there, so nothing about the movement depends on how evenly the game sends it.

    BW_DRAGON_SEGS=40 python3 tools/beastart.py --write <RP> <BP> tiger|azure|serpent|black        (each in a process of its own: they share the drawing table, dragon3d.BONES)
"""
import json, os, sys
import numpy as np

ACTS = {"tiger_art": ("White Tiger", "백호", 6.9), "azure_flight": ("Azure Dragon", "청룡", 9.6), "serpent_flight": ("Black Serpent", "현무의 뱀", 10.4), "black_flight": ("Black Dragon", "흑룡", 8.6)}      # (the longest it may stay)
def put(rp, name, tex, geo, anim):
    d = geo["minecraft:geometry"][0]["description"]; d.update({"identifier": f"geometry.bw.{name}", "visible_bounds_width": 160, "visible_bounds_height": 120, "visible_bounds_offset": [0, 6, 0]})
    if tex is not None: tex.save(os.path.join(rp, "textures", "entity", f"bw_{name}.png"))
    json.dump(geo, open(os.path.join(rp, "models", "entity", f"bw_{name}.geo.json"), "w"), separators=(",", ":")); json.dump(anim, open(os.path.join(rp, "animations", f"bw_{name}.animation.json"), "w"), separators=(",", ":"))
def tiger(rp, bp):
    import tigermove as M, dragon3d as D, burnaway
    tex, geo, _ = D.build() if not hasattr(M.BK, "build") else M.BK.build(); anim = M.animation(); put(rp, "tiger_art", tex, geo, anim)
    T, rot, body, size, *_ = M.solve(1 / 60); i = int(M.GONE[0] / T[1]); [im.save(os.path.join(rp, "textures", "entity", f"bw_tiger_art_b{k + 1}.png")) for k, im in enumerate(burnaway.stages("tiger_art", tex, *D.posed({n: tuple(v[i]) for n, v in rot.items()})))]
def flight(rp, bp, which):
    import flightmove as F, dragon3d as D
    if which == "azure": import azure3d; tex, geo, _ = D.build()
    elif which == "black": import black3d; tex, geo, _ = D.build()
    else: import spectacle3d as SP; tex, geo, _ = SP.build("black_serpent"); F.bones.tex = tex
    anim, G = F.animation(which); name = G["F"]["name"]; put(rp, name, None if which != "serpent" else tex, F.geometry(geo, which), anim)
    skin = os.path.join(rp, "textures", "entity", f"bw_{name}.png")
    if which == "azure":                                             # (its own skin, as the lightning lights it: or it would be lost before the sea it swims in)
        from PIL import Image
        a = np.asarray(tex.convert("RGBA")).astype(float); a = np.concatenate([np.clip(255 * (a[..., :3] / 255) ** 0.70 * [1.03, 1.03, 1.0] + [4, 6, 3], 0, 255), a[..., 3:]], 2); Image.fromarray(a.astype(np.uint8), "RGBA").save(skin)
    elif which == "black" and os.path.exists(skin): os.remove(skin)      # (it wears the Dragon's own skin)
if __name__ == "__main__":
    rp, bp, who = sys.argv[2:5]; tiger(rp, bp) if who == "tiger" else flight(rp, bp, who)
