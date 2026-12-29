"""The marks on the ground where a boss is about to strike (rpg:fx: circle, ring, line, cone, and what fills them), drawn anew: hard-cut texels, muted inks, a brushed edge and a sparse hatch.
Nothing in them is half transparent and their material is the game's plain cut-out one, so that they can hide nothing that stands behind them. The outlines are read from the old pictures: the places struck are the same."""
import json, os
import numpy as np
from PIL import Image
INK = {"red": (186, 58, 42), "purple": (118, 72, 134), "blue": (54, 106, 146), "green": (78, 128, 76), "gold": (214, 160, 62), "white": (232, 222, 200), "pink": (200, 112, 122)}
N = 64
def reach(m, k, wrap):                                   # the mask, k texels thinner
    for _ in range(k):
        p = np.pad(m, 1, mode="wrap" if wrap else "constant"); 
        if wrap: p[:, 0] = p[:, -1] = False
        m = m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return m
def paint(old, kind, ink):
    m = np.asarray(Image.open(old).convert("RGBA").resize((N, N), Image.NEAREST))[..., 3] > 24; wrap = kind.startswith("line"); y, x = np.mgrid[0:N, 0:N]
    o = np.zeros((N, N, 4), np.uint8); c = np.array(ink); dark = (c * .55).astype(int); pale = (c + (np.array((246, 236, 212)) - c) * .5).astype(int)
    if "fill" in kind:                                   # what fills it as the time runs out: a close hatch
        o[m & ((x + y) % 4 < 2) & ((x - y) % 8 < 6)] = (*c, 255); return o
    a, b = reach(m, 2, wrap), reach(m, 3, wrap)
    rough = np.random.default_rng(7).random((N // 4 + 1, N // 4 + 1))[y // 4, x // 4]
    o[b & ((x + y) % 8 == 0)] = (*dark, 255); o[m & ~a] = (*c, 255); o[a & ~b & (rough > .35)] = (*pale, 255); return o
def run(rp):
    T = os.path.join(rp, "textures/fx"); keep = set()
    for kind in ("circle", "fill", "donut", "line", "linefill", "cone", "conefill"):
        for name, ink in INK.items():
            f = os.path.join(T, f"{kind}_{name}.png")
            if os.path.exists(f): Image.fromarray(paint(f, kind, ink), "RGBA").save(f, optimize=True); keep.add(f"{kind}_{name}")
    f = os.path.join(rp, "entity/rpg_fx.entity.json"); d = json.load(open(f)); q = d["minecraft:client_entity"]["description"]
    q["materials"] = {"default": "entity_alphatest", "anim": "entity_alphatest"}; q["textures"] = {k: v if v.split("/")[-1] in keep else "textures/fx/circle_red" for k, v in q["textures"].items()}; json.dump(d, open(f, "w"))
    n = 0
    for p in os.listdir(T):                              # (the old sheets themselves: nothing asks for them any more)
        if p[:-4] not in keep and p.endswith(".png") and not used(rp, p[:-4]): os.remove(os.path.join(T, p)); n += 1
    m = os.path.join(rp, "materials/entity.material")
    if os.path.exists(m) and set(json.load(open(m))["materials"]) <= {"version", "rpg_fx_anim:entity_alphablend"}: os.remove(m)
    return len(keep), n
_all = {}
def used(rp, name):                                      # does anything but that entity ask for it?
    if rp not in _all: _all[rp] = "".join(open(os.path.join(a, f), encoding="utf-8", errors="ignore").read() for a, _, fs in os.walk(rp) for f in fs if f.endswith(".json") and f != "rpg_fx.entity.json")
    return f'textures/fx/{name}"' in _all[rp]
if __name__ == "__main__":
    import sys; print(run(sys.argv[1]))
