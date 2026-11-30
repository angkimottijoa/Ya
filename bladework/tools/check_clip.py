"""Finds animation frames where the held blade passes through the player's own head, torso, off arm or legs.
Usage: python3 tools/check_clip.py [name-prefix]"""
import os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anims as A
from rig import BONES, fk, flip

LEN = {"onehand": 14, "twohand": 18, "heavy": 22, "spear": 26, "dagger": 8, "saber": 16,
       "sword": 14, "axe": 12, "longsword": 18, "greatsword": 22}
PARTS = ["head", "body", "leftArm", "leftForearm", "rightLeg", "rightShin", "leftLeg", "leftShin"]

def hits(m, bone, p0, p1, margin=0.4):
    inv = np.linalg.inv(m[bone]); a = (inv @ np.append(p0, 1))[:3]; b = (inv @ np.append(p1, 1))[:3]
    for o, s, _, _ in BONES[bone][2]:
        lo = flip(np.array(o, float) + np.array([s[0], 0, 0])) + margin; hi = lo + np.array(s, float) - 2 * margin
        d = b - a; t0, t1 = 0.0, 1.0
        for i in range(3):
            if abs(d[i]) < 1e-9:
                if a[i] < lo[i] or a[i] > hi[i]: t0 = 2; break
            else:
                x, y = (lo[i] - a[i]) / d[i], (hi[i] - a[i]) / d[i]
                t0, t1 = max(t0, min(x, y)), min(t1, max(x, y))
        if t0 <= t1: return True
    return False

def scan(prefix=""):
    report = {}
    for name, a in A.ANIMS.items():
        key = name.split(".")[0]
        if key not in LEN or not name.startswith(prefix): continue
        L = LEN[key]; raw = a.get("raw", set()); n = max(8, int(a["length"] * 30)); bad = {}
        for i in range(n + 1):
            t = a["length"] * i / n
            m = fk(A.to_rig(A.sample(name, t), lift=not raw))
            p0 = (m["rightItem"] @ np.append(flip((-6, 15, -2.5)), 1))[:3]; p1 = (m["rightItem"] @ np.append(flip((-6, 15, 1 - L)), 1))[:3]
            for part in PARTS:
                if hits(m, part, p0, p1): bad.setdefault(part, []).append(round(t, 2))
        if bad: report[name] = (n + 1, bad)
    return report

if __name__ == "__main__":
    src = open(os.path.join(os.path.dirname(__file__), "..", "BP", "scripts", "moves.js"), encoding="utf-8").read()
    A.build_attacks({m.group(1): int(m.group(2)) for m in re.finditer(r'm\("([\w.]+)",\s*(\d+)', src)})
    rep = scan(sys.argv[1] if len(sys.argv) > 1 else "")
    total = 0
    for name, (n, bad) in sorted(rep.items()):
        frames = sorted({t for ts in bad.values() for t in ts}); total += len(frames)
        print(f"{name:22s} {len(frames):2d}/{n:2d}  " + "  ".join(f"{p}:{ts[0]}-{ts[-1]}" for p, ts in bad.items()))
    print(len(rep), "animations clip,", total, "frames")
