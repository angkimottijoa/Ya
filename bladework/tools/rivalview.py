"""Offline pictures of the three (tools/rivals.py): the body, what is in its hand, and a clip of the pack played on it."""
import json, os
import numpy as np
from PIL import Image
import geoview as G, rivals as H
RP = H.RP
def clips():
    out = {}
    for f in ("bladework", "bw_serion", "bw_mirelle", "bw_garrod"):
        p = os.path.join(RP, "animations", f + ".animation.json")
        if os.path.exists(p): out.update(json.load(open(p))["animations"])
    return out
def at(track, t, sway=0.0):
    num = lambda v: [float(x) if isinstance(x, (int, float)) else 0.0 for x in (v if isinstance(v, list) else [v] * 3)]
    if not isinstance(track, dict): return num(track)
    ks = sorted((float(k), num(v if isinstance(v, list) else v.get("post", v.get("pre")))) for k, v in track.items())
    if t <= ks[0][0]: return ks[0][1]
    for (a, u), (b, w) in zip(ks, ks[1:]):
        if t <= b: return [x + (y - x) * (t - a) / (b - a) for x, y in zip(u, w)]
    return ks[-1][1]
class Man:
    def __init__(s, key, out):
        s.key = key; s.R, s.ch = H.ALL[key](); png = f"{out}/{key}.png"; s.g = s.R.build("geometry.x", png, (5, 4))["minecraft:geometry"][0]; s.atlas = Image.open(png).convert("RGBA"); s.n = len(s.R.bones); s.cubes = sum(len(b["cubes"]) for b in s.R.bones.values())
    def quads(s, clip=None, t=0.0, extra=None, hide=()):
        pose, pos = {}, {}
        for b, c in (clip or {}).get("bones", {}).items():
            if b not in s.R.bones: continue
            if "rotation" in c: pose[b] = at(c["rotation"], t)
            if "position" in c: pos[b] = at(c["position"], t)
        for k, v in (extra or {}).items(): pose[k] = tuple(np.add(pose.get(k, (0, 0, 0)), v))
        return G.quads(s.g, pose, pos, hide)
    def shot(s, clip=None, t=0.0, yaw=30, extra=None, **k): P, U, L = s.quads(clip, t, extra); k = dict(dict(pitch=6, size=(420, 470), centre=(0, 19, 0), scale=10, ss=2), **k); return G.shot(P, U, L, s.atlas, s.atlas.size, yaw=yaw, **k)
def views(key, out):
    m = Man(key, out); C = clips(); idle = C.get(f"animation.bw.rival.{key}.stand") or C["animation.bw." + H.STAND[key] + ".idle"]; print(key, m.n, "bones", m.cubes, "cubes", round(m.R.used, 2))
    big = dict(size=(640, 760), scale=16); G.cells([m.shot(idle, 0, 25, **big), m.shot(idle, 0, 205, **big)], 2).save(f"{out}/{key}_big.png")
    G.cells([m.shot(idle, 0, y) for y in (20, 60, 180)] + [m.shot(idle, 0, 25, scale=30, centre=(0, 31, 0))], 4).save(f"{out}/{key}_view.png")
