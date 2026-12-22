"""The stroke every blow really makes, read off its animation: for the sword qi (BP/scripts/qi.js), on moves whose stroke
is not authored in moves.js. In the same terms as an authored one, (right, up, forward) in blocks:
  { n, from, c, r, s }  a cut: its plane's normal (kept square to the way ahead, so the crescent opens forward), where it starts, pivot, radius, degrees
  { a, b }              a thrust: from the hand to the point
"""
import math
import numpy as np
import blades as B

PIVOT = np.array([0.0, 1.25, 0.25])


def stroke(name, hit, mv, prev=-1):
    ts = np.arange(max(0, prev + 1, hit["t"] - 3), min(mv["dur"], hit["t"] + 1.5) + 0.01, 0.5)
    seg = [B.segment(name, t, 0) for t in ts]; reach = min(4.4, max(2.1, hit["range"] * B.REACH))
    L = B.STEEL.get(mv["cls"], 1.0); tip = np.array([b + d * L for b, d in seg]); dirs = np.array([d for _, d in seg])
    i = int(np.argmin(np.abs(ts - hit["t"]))); travel = np.diff(tip, axis=0); path = np.linalg.norm(travel, axis=1).sum()
    net = tip[-1] - tip[0]; at = dirs[max(0, i - 1):i + 2].mean(0)
    p = tip - PIVOT; area = np.cross(p[:-1], p[1:]).sum(0)
    ang = sum(math.degrees(math.acos(np.clip(np.dot(u, v) / (np.linalg.norm(u) * np.linalg.norm(v) + 1e-9), -1, 1))) for u, v in zip(p[:-1], p[1:]))
    if mv["thrust"] or (hit["arc"] <= 60 and at[2] > 0.75 and ang < 80):
        h = seg[i][0]; a = [float(np.clip(h[0], -0.35, 0.35)), float(np.clip(h[1], 0.9, 1.6)), 0.6]
        return {"a": [round(x, 2) for x in a], "b": [round(a[0] * 0.6, 2), round(a[1], 2), round(max(2.4, hit["range"] * 1.0), 2)]}
    n = np.array([area[0], area[1], 0.0])
    ax = n / (np.linalg.norm(n) + 1e-9); e1 = np.array([0, 0, 1.0]); e2 = np.cross(ax, e1)
    turned = abs(np.degrees(np.unwrap(np.arctan2(p @ e2, p @ e1))[[0, -1]] @ np.array([-1, 1])))       # (how far round it really went)
    if hit["arc"] >= 330 or (turned > 300 and hit["arc"] >= 130): return {"n": [0.12, float(np.sign(n[1]) or -1), 0], "from": [0.9, 0.1, -0.4], "c": [0, 1.2, 0], "r": round(reach, 2), "s": 400}
    if np.linalg.norm(n) < 1e-3: n = np.array([1.0, 0.4, 0])
    n /= np.linalg.norm(n)
    # a plane seen edge-on from behind shows nothing of the cut: a blow straight down is laid over a little, to the side it already leans
    if abs(n[1]) < 0.55: n = np.array([np.sign(n[0]) * math.sqrt(1 - 0.55 ** 2), 0.55 * (np.sign(n[1]) or -1), 0])
    # and one dead level, thin from eye height, is raised at the side it comes from
    if abs(n[0]) < 0.3: n = np.array([0.3 * (np.sign(n[0]) or 1), np.sign(n[1]) * math.sqrt(1 - 0.3 ** 2), 0])
    turn = min(230.0, max(170.0, ang * 1.4))
    mid = np.array([0, 0, 1.0]); half = math.radians(turn / 2)                     # it starts half its turn before straight ahead
    frm = mid * math.cos(half) - np.cross(n, mid) * math.sin(half)
    y = 1.35 if abs(n[1]) < 0.7 else 1.08
    return {"n": [round(float(x), 3) for x in n], "from": [round(float(x), 3) for x in frm], "c": [0, round(y, 2), 0.35], "r": round(reach, 2), "s": round(turn)}


def table():
    out = {}
    for name, mv in B.moves().items():
        if name not in B.A.ANIMS or mv["cls"] is None: continue
        prev = -1; out[name] = []
        for h in mv["hits"]: out[name].append(stroke(name, h, mv, prev)); prev = h["t"]
    return out


if __name__ == "__main__":
    import os, re
    src = open(os.path.join(os.path.dirname(B.HERE), "BP", "scripts", "moves.js"), encoding="utf-8").read()
    dur = {m.group(1): int(m.group(2)) for m in re.finditer(r'm\("([\w.]+)",\s*(\d+)', src)}
    B.A.build_attacks(dur); B.A.build_elemental(dur)
    for k, v in table().items(): print(k, v)
