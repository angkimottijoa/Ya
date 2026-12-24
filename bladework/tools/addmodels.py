#!/usr/bin/env python3
"""Builds only the named models of tools/spectacle3d.py (geometry, skin, animation) and their entities into the packs, as the full build would, without the rest of it:
    python3 tools/addmodels.py azure_break tiger_rend ...
Those that burn away by their age (tools/burnaway.py WHEN) only; whatever is new also needs its life in BP/scripts/spectacle.js LIVES and its name in CFG's list of what is no foe."""
import json, os, re, sys
from multiprocessing import Pool
import spectacle3d as P, burnaway
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RP, BP = os.path.join(ROOT, "RP"), os.path.join(ROOT, "BP")
ALL = dict(P.MODELS)
def one(n):
    P.MODELS = {n: ALL[n]}; P.write(RP); f = os.path.join(RP, "animations", f"bw_{n}.animation.json"); t = open(f, encoding="utf-8").read()
    for q in ("yaw", "pitch", "roll"): t = t.replace(f"query.property('bw:{q}')", f"variable.{q}")
    open(f, "w", encoding="utf-8").write(t); life = P.MODELS[n]["life"]
    e = json.loads(open(os.path.join(RP, "entity", "bw_great_wave.entity.json"), encoding="utf-8").read().replace("great_wave", n)); d = e["minecraft:client_entity"]["description"]
    if n in burnaway.WHEN: d["scripts"]["pre_animation"] = [x for x in d["scripts"]["pre_animation"] if "variable.burn" not in x] + [burnaway.expr(n)]
    else: d["scripts"]["pre_animation"] = [x for x in d["scripts"]["pre_animation"] if "variable.burn" not in x]; d["textures"] = {"default": d["textures"]["default"]}; d["render_controllers"] = ["controller.render.bw.effect3d_lit"]
    json.dump(e, open(os.path.join(RP, "entity", f"bw_{n}.entity.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    b = json.loads(open(os.path.join(BP, "entities", "great_wave.json"), encoding="utf-8").read().replace("great_wave", n)); b["minecraft:entity"]["components"]["minecraft:timer"]["time"] = life; json.dump(b, open(os.path.join(BP, "entities", f"{n}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); return n
if __name__ == "__main__":
    names = sys.argv[1:]
    with Pool(min(4, len(names))) as p: print(*p.map(one, names))
    for i, l in enumerate(("en_US", "ko_KR")):
        f = os.path.join(RP, "texts", l + ".lang"); t = open(f, encoding="utf-8").read(); add = [f"entity.bw:{n}.name={P.RX.NAMES[n][i]}" for n in names if f"entity.bw:{n}.name=" not in t]
        if add: open(f, "w", encoding="utf-8").write(t.rstrip("\n") + "\n" + "\n".join(add) + "\n")
