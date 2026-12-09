"""Blade tracks (docs/blade_physics.md 1): where the blade really is, for every attack clip.

The attack animations are key poses on our own rig, so at build time the blade's base and tip can be sampled at any
moment of a move. Each move gets its track over the stretch that cuts (its hit windows), twice a tick, at three looks
(down 30, level, up 30 degrees: the waist leans 0.6 of the look), and the blade is drawn out past the steel into the
sword-light until its tip reaches 0.85 of the move's authored range - so what is seen is what hits.

Out: BP/scripts/blade_data.js
  BLADES[anim] = { t0, steel, len, hits: [[from, to], ...], s: [down, level, up] }   each look a list of samples
  sample = [bx, by, bz, tx, ty, tz]   (right, up, forward) in blocks from the wielder's feet, two a tick from tick t0
Also checked here (the build fails otherwise): every move reaches a foe standing in front of it, and the table of who
wins a clash is as designed.
"""
import json, math, os, subprocess
import numpy as np
import anims as A
from rig import fk, point

HERE = os.path.dirname(os.path.abspath(__file__))
BASE, DIRN = np.array((-6.0, 15.0, -3.0)), np.array((0.0, 0.0, -1.0))      # on the held item: just past the hand, and the way the blade points
LOOKS = (30, 0, -30)                                                       # the wielder's pitch: down, level, up (Bedrock: looking down is positive)
LEAN = 0.6
STEEL = {"fist": 0.35, "dagger": 0.6, "saber": 1.0, "sword": 1.0, "longsword": 1.2, "spear": 1.9, "axe": 0.9, "greatsword": 1.5}
MASS = {"fist": 0.5, "dagger": 0.6, "saber": 0.9, "sword": 1.0, "longsword": 1.1, "spear": 1.1, "axe": 1.3, "mace": 1.4, "greatsword": 1.55, "shield": 2.5}
REACH = 0.85
THICK = 0.25                                                               # the generous (touch) capsule


def moves():
    return json.loads(subprocess.run(["node", os.path.join(HERE, "moves_dump.mjs")], check=True, capture_output=True, text=True).stdout)


def segment(name, tick, look):
    """The steel's base and unit direction, (right, up, forward) in blocks, at a tick of the clip and a look."""
    pose = A.to_rig(A.sample(name, tick / 20))
    pose = dict(pose); w = list(pose.get("waist", (0, 0, 0))); w[0] += look * LEAN; pose["waist"] = w
    m = fk(pose)
    b, p = point(m, "rightItem", BASE), point(m, "rightItem", BASE + DIRN * 16)
    b, p = np.array((b[0], b[1], -b[2])) / 16, np.array((p[0], p[1], -p[2])) / 16
    d = p - b
    return b, d / (np.linalg.norm(d) or 1)


def track(name, mv):
    hits = [h["t"] for h in mv["hits"]]
    t0, t1 = max(0, min(hits) - 5), min(mv["dur"], max(hits) + 1)
    ticks = [t0 + i / 2 for i in range(int((t1 - t0) * 2) + 1)]
    level = [segment(name, t, 0) for t in ticks]
    want = REACH * max(h["range"] for h in mv["hits"])
    steel = STEEL.get(mv["cls"], 1.0)
    inwin = [any(h - 3 <= t <= h + 1 for h in hits) for t in ticks]
    reach = lambda L: max(math.hypot(*(b + d * L)[[0, 2]]) for (b, d), ok in zip(level, inwin) if ok)
    lo, hi = steel, 8.0
    if reach(lo) >= want: hi = lo
    for _ in range(30):
        mid = (lo + hi) / 2
        if reach(mid) < want: lo = mid
        else: hi = mid
    L = hi
    looks = []
    for look in LOOKS:
        S = []
        for t in ticks:
            b, d = segment(name, t, look); p = b + d * L
            S.append([round(float(v), 2) for v in (*b, *p)])
        looks.append(S)
    return {"t0": t0, "steel": steel, "len": round(L, 2), "hits": [[max(t0, h - 3), min(t1, h + 1)] for h in hits], "s": looks}


# ---- checks -----------------------------------------------------------------------------------------------------
def seg_box(a, b, lo, hi, r):
    """Does the capsule (segment a-b, radius r) touch the box? (slab test against the box grown by r)"""
    lo, hi = lo - r, hi + r; d = b - a; t0, t1 = 0.0, 1.0
    for i in range(3):
        if abs(d[i]) < 1e-9:
            if a[i] < lo[i] or a[i] > hi[i]: return False
        else:
            u, v = (lo[i] - a[i]) / d[i], (hi[i] - a[i]) / d[i]
            if u > v: u, v = v, u
            t0, t1 = max(t0, u), min(t1, v)
            if t0 > t1: return False
    return True


def touches(tr, look, window, lo, hi, r=THICK):
    S = tr["s"][look]; a, b = [int(round((t - tr["t0"]) * 2)) for t in window]
    for i in range(max(0, a), min(len(S) - 1, b)):
        P, Q = np.array(S[i]), np.array(S[i + 1])
        for k in range(9):                                                 # the blade between two samples, in eight steps
            X = P + (Q - P) * k / 8
            if seg_box(X[:3], X[3:], lo, hi, r): return True
    return False


def box(w, h, fwd, y=0.0):
    return np.array((-w / 2, y, fwd - w / 2)), np.array((w / 2, y + h, fwd + w / 2))


def q_of(mass, s, speed=1.0):
    """What a blade brings into a contact (3.2): leverage along the blade (floored out in the light), and its speed."""
    return mass * max(0.8, 1.2 - 0.7 * s) * (0.5 + 0.5 * speed)


def verdict(r):
    return "deflect" if r >= 1.6 else "pushed" if r <= 0.62 else "clash"


def win_table():
    rows = []
    def row(a, b, want, sa=0.6, sb=0.6, ka=1.0, kb=1.0):
        r = q_of(MASS[a] * ka, sa) / q_of(MASS[b] * kb, sb); got = verdict(r)
        rows.append((a, b, round(r, 3), got, want)); assert got in want, f"clash table: {a} vs {b} is {got} (r={r:.3f}), wanted {want}"
    row("sword", "sword", ("clash",)); row("greatsword", "dagger", ("deflect",)); row("sword", "greatsword", ("clash",))
    row("sword", "dagger", ("deflect",)); row("dagger", "greatsword", ("pushed",)); row("axe", "sword", ("clash",))
    r = q_of(1.0, 0.15) / q_of(1.0, 0.9)                                   # light on steel: the forte wins by this much
    assert abs(r - 1.375) < 0.01, r; rows.append(("steel(0.15)", "light(0.9)", round(r, 3), verdict(r), ("clash",)))
    return rows


def write(bp, verbose=True):
    M = moves(); out = {}; missed = []
    for name, mv in M.items():
        if name not in A.ANIMS or mv["cls"] is None: continue
        tr = out[name] = track(name, mv)
        if mv["scripted"]: continue                                        # (a pass, a far lane, a burst: judged the old way - 7)
        for win, h in zip(tr["hits"], mv["hits"]):
            near = min(1.5, h["range"] * 0.6)
            cases = {"foe ahead": (1, box(0.6, 1.95, near)), "spider": (0, box(1.4, 0.9, max(near, 1.2))), "phantom": (2, box(0.9, 0.5, near, 2.3))}
            for what, (look, (lo, hi)) in cases.items():
                if not touches(tr, look, win, lo, hi): missed.append((name, h["t"], what))
    rows = win_table()
    with open(os.path.join(bp, "scripts", "blade_data.js"), "w") as fh:
        fh.write("// Generated by tools/blades.py: every attack's blade, base and tip as (right, up, forward) in blocks from the\n")
        fh.write("// wielder's feet, two samples a tick from tick t0; s = [looking down 30, level, up 30]. `steel` of `len` is metal, the rest light.\n")
        fh.write("export const MASS = " + json.dumps(MASS) + ";\n")
        fh.write("export const BLADES = " + json.dumps(out, separators=(",", ":")) + ";\n")
    if verbose:
        print(f"blades: {len(out)} tracks, {os.path.getsize(os.path.join(bp, 'scripts', 'blade_data.js')) // 1024} KB")
        for r in rows: print("  clash", *r)
        for m in missed: print("  MISS", *m)
    return out, missed


if __name__ == "__main__":
    import re, sys
    bp = os.path.join(os.path.dirname(HERE), "BP")
    src = open(os.path.join(bp, "scripts", "moves.js"), encoding="utf-8").read()
    DUR = {m.group(1): int(m.group(2)) for m in re.finditer(r'm\("([\w.]+)",\s*(\d+)', src)}
    A.build_attacks(DUR); A.build_elemental(DUR)
    _, missed = write(bp)
    sys.exit(1 if any(w == "foe ahead" for _, _, w in missed) else 0)
