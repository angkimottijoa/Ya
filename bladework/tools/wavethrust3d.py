"""The thrust of the Azure Dragon's spear (elements.js elementLine), in the round: a wave, driven forward. Out of the point of the spear it runs as the sea does before the bow of a ship - two walls of water that part from the line
of the thrust, rear, and curl over outward, their foam along the lips - drawn to a point before, higher and wider behind; it overtakes the point, breaks there, and runs dry in strokes. bw:wave_thrust; it wears the winding river's picture (tools/waterdragon3d.py).
Space here: blocks, x to the wielder's right, y up, z ahead; the spear's line is y 0.
    python3 tools/wavethrust3d.py RP BP       (after waterdragon3d.py)"""
import json, math, os, sys
import numpy as np
import skysea3d as K, waterdragon3d as W
from beastmove import bake, track as keyed
V = lambda *a: np.array(a, float); ss = K.ss; TAU = 2 * math.pi; J, LEN, CW, CH = 26, 6.4, W.CW, W.CH      # (joints along it; how long it is, all of it out; the picture)
TEAR, GONE = 0.34, 0.66
def wide(u):
    """Half its breadth, from its point (0) to its tail (1)."""
    return 1.62 * (1 - (1 - np.clip(u, 0, 1)) ** 2.4) ** 0.8 * (1 - 0.35 * np.clip((u - 0.6) / 0.4, 0, 1) ** 1.6) + 0.03
def wall(u, e):
    """A place on the wall to their right: `e` 0 its foot, in the line of the thrust; 1 its lip. (blocks: out, up)"""
    a = math.radians(-14 + 158 * e ** 1.25); n = 24; q = np.linspace(0, e, n + 1); b = np.radians(-14 + 158 * ((q[1:] + q[:-1]) / 2) ** 1.25); w = float(wide(u)); r = 1.10 + 0.16 * math.sin(u * 19) + 0.08 * math.sin(u * 41 + 1)
    return V(np.cos(b).sum() * e / n * w * 1.25, -0.30 * w + np.sin(b).sum() * e / n * w * 1.25 * r)
SPAN = (1.0, 0.86, 0.66, 0.42, 0.20, 0.0)                                # (down the picture: the lip and its foam, and to the foot)
def model():
    m = K.Mesh(); m.bone("thrust", None, (0, 0, 0)); z = lambda j: -LEN * j / J
    for s, n in ((1, "a"), (-1, "b")):                                   # (its two walls: not twins - one runs a little behind the other in the picture)
        for i in range(J):
            b = m.bone(f"{n}{i}", "thrust", (0, 0, 0)); u0, u1 = i / J, (i + 1) / J; sh = 0.0 if s > 0 else 0.035; px = lambda u: 8 + 1008 * min(1, (u * 0.90 + sh)); p = lambda e, u, z_: V(s * wall(u, e)[0], wall(u, e)[1], z_)
            for k, (e0, e1) in enumerate(zip(SPAN, SPAN[1:])):
                y0, y1 = ((0, 46), (46, 74), (74, 98), (98, 120), (120, 146))[k]; m.plate(b, [p(e0, u0, 0), p(e0, u1, -LEN / J), p(e1, u1, -LEN / J), p(e1, u0, 0)], (px(u0), y0, px(u1), y1), thick=0.03, lap=1.05, wide=1.12)
    return m
def moves():
    """It shoots out, front first, and the rest after it; it rears as it goes, and at its end opens, and breaks."""
    # (low at the wielder's end: it stood before their eyes)
    T = np.arange(0, GONE + 0.05, 1 / 30); G = dict(T=T, pos={}, rot={}, sc={}); far = lambda t: 8.2 * (1 - (1 - np.clip(t / 0.30, 0, 1)) ** 2.6) + 1.3 * np.clip(t - 0.2, 0, 1); f = far(T); L = np.minimum(f + 0.15, LEN * (1 - 0.18 * ss((T - 0.36) / 0.3)))
    for n, lag in (("a", 0.0), ("b", 0.5)):
        for i in range(J):
            u = i / J; z = f - L * u; rise = ss((T - 0.02 - 0.05 * u) / 0.16); open_ = 1 + 0.55 * ss((T - 0.26) / 0.36) * (1 - 0.45 * u); beat = 1 + 0.09 * np.sin(TAU * (T * 3.4 - u * 1.6) + lag); G["pos"][f"{n}{i}"] = np.stack([0 * T, -0.35 * ss((T - 0.36) / 0.3), z], 1) * W.SEE * W.U; G["rot"][f"{n}{i}"] = np.zeros((len(T), 3))
            G["sc"][f"{n}{i}"] = np.stack([(0.25 + 0.75 * rise) * open_ * (1.05 - 0.2 * ss((u - 0.5) / 0.5)), (0.18 + 0.82 * rise) * beat * (1 - 0.34 * ss((T - 0.34) / 0.3)) * (1.12 - 0.62 * ss((u - 0.45) / 0.5)), L / LEN * 1.02], 1)
    return G
def write(rp, bp, name="wave_thrust"):
    load = lambda *p: open(os.path.join(*p), encoding="utf-8").read(); save = lambda o, *p, **k: json.dump(o, open(os.path.join(*p), "w", encoding="utf-8"), ensure_ascii=False, **k); tight = dict(separators=(",", ":"))
    m = model(); m.B = {"facing": dict(parent=None, pivot=V(0, 0, 0), rot=(0, 0, 0), cubes=[]), **m.B}; m.B["thrust"]["parent"] = "facing"; K.TW, K.TH = CW, CH; save(m.geo(name, (30, 12)), rp, "models", "entity", f"bw_{name}.geo.json", **tight)
    G = moves(); B = {n: {"position": keyed(G["T"], a * [-1, 1, 1], 0.14), "scale": keyed(G["T"], G["sc"][n], 0.015, 3)} for n, a in G["pos"].items()}; B["facing"] = {"rotation": ["query.property('bw:pitch')", "variable.yaw - query.body_y_rotation", 0]}
    save({"format_version": "1.8.0", "animations": {f"animation.bw.{name}.live": {"animation_length": round(float(G["T"][-1]), 3), "loop": "hold_on_last_frame", "bones": B}}}, rp, "animations", f"bw_{name}.animation.json", **tight)
    e = json.loads(load(rp, "entity", "bw_flow_river.entity.json").replace("animation.bw.flow_river", f"animation.bw.{name}").replace("bw:flow_river", f"bw:{name}").replace("geometry.bw.flow_river", f"geometry.bw.{name}")); d = e["minecraft:client_entity"]["description"]
    d["scripts"]["pre_animation"] = [x for x in d["scripts"]["pre_animation"] if "variable.skin" not in x] + [f"variable.skin = math.clamp(math.ceil((query.life_time - {TEAR}) / {(GONE - TEAR) / 5:.3f}), 0, 5);"]; save(e, rp, "entity", f"bw_{name}.entity.json", indent=1)
    b = json.loads(load(bp, "entities", "flow_river.json").replace("flow_river", name)); b["minecraft:entity"]["components"]["minecraft:timer"]["time"] = GONE + 0.3; save(b, bp, "entities", f"{name}.json", indent=1)
    for l, w in (("en_US", "The Driven Wave"), ("ko_KR", "파도 찌르기")):
        t = load(rp, "texts", l + ".lang")
        if f"entity.bw:{name}.name=" not in t: open(os.path.join(rp, "texts", l + ".lang"), "w", encoding="utf-8").write(t.rstrip("\n") + f"\nentity.bw:{name}.name={w}\n")
    return m
if __name__ == "__main__": m = write(*sys.argv[1:3]); print(m.cubes(), "plates,", len(m.B), "bones")
