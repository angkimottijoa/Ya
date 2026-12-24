"""The phoenix: a Minecraft-style model of small cuboids - a firebird rising, wings raised and spread, every feather a
flame: white-gold at the quill, orange along the vane, red at the tip; long tail plumes streaming down behind it.
Built with the same machinery as the water dragon and the white tiger (tools/dragon3d.py): cuboids in frames, a pixel-art
texture of swatches at five brightnesses, shading baked in. Blockbench opens the geometry as it is.

    python3 tools/phoenix3d.py out.png      # a preview from four sides
"""
import json, math, os
import numpy as np
from PIL import Image
import dragon3d as D
from dragon3d import box, chain, rod, bone, frame_of, pitch, yaw, roll, I3, sides2, X, BONES

MATS = {"core": ((255, 168, 36), (255, 198, 62), (255, 222, 100), (255, 240, 156), (255, 250, 210)),
        "gold": ((240, 116, 10), (252, 146, 16), (255, 176, 30), (255, 192, 50), (255, 206, 72)),
        "amber": ((176, 40, 6), (214, 66, 8), (246, 100, 12), (255, 126, 22), (255, 150, 36)),
        "flame": ((128, 12, 8), (172, 22, 10), (216, 38, 12), (236, 58, 16), (250, 84, 26)),
        "crimson": ((76, 4, 10), (110, 8, 12), (150, 14, 16), (188, 28, 20), (224, 56, 30)),
        "ember": ((44, 6, 10), (62, 8, 12), (88, 12, 14), (118, 20, 18), (152, 36, 24)),
        "beak": ((206, 74, 10), (238, 112, 16), (255, 158, 30), (255, 200, 70), (255, 232, 140)),
        "dark": ((20, 6, 8), (30, 8, 10), (44, 12, 12), (64, 18, 16), (64, 18, 16)),
        "eye": ((255, 170, 30), (255, 196, 50), (255, 222, 90), (255, 236, 130), (255, 246, 170))}
PALE, LIT = (), ("eye", "core")
RAMP = ("core", "gold", "amber", "flame", "crimson", "ember")

def swatch(mat, rnd):
    """A feather's vane: the base colour with barbs - thin streaks a shade lighter or darker running along it."""
    c = [np.array(v) for v in MATS[mat]]; S = D.SW; img = np.zeros((S, S, 3), np.uint8); img[:] = c[2]
    if mat in ("eye", "dark"): return img
    for _ in range(9):
        x, w, y, h = int(rnd.integers(0, S - 1)), int(rnd.integers(1, 3)), int(rnd.integers(0, S - 8)), int(rnd.integers(6, 16))
        img[y:y + h, x:x + w] = (c[2] * 0.55 + c[3 if rnd.random() < 0.6 else 1] * 0.45).astype(np.uint8)
    return img

class _as_phoenix:
    """Lends the dragon module this model's materials for the length of a build."""
    def __enter__(s): s.keep = (D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch); D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch = MATS, list(MATS), PALE, LIT, swatch
    def __exit__(s, *a): D.MATS, D.ORDER, D.PALEMATS, D.LIT, D.swatch = s.keep

def unit(v): v = np.asarray(v, float); return v / np.linalg.norm(v)
def mass(b, c, s, frame=I3, mat="gold", sg=1):
    """A rounded mass: five cuboids about one centre, stepping from broad-and-low to narrow-and-tall."""
    w, h, l = s
    for fw, fh, fl in ((1.0, 0.44, 1.0), (0.93, 0.68, 1.01), (0.8, 0.86, 1.02), (0.62, 0.96, 1.01), (0.42, 1.0, 1.0)): box(b, c, (w * fw, h * fh, l * fl), frame, mat, sg)
def ramp(first, n):
    """n materials running down the flame from `first` (0 = white-hot core) towards the dark ember."""
    return tuple(RAMP[min(len(RAMP) - 1, int(round(first + k * (len(RAMP) - 1 - first) / max(1, n - 0.2))))] for k in range(n))
DETAIL = 0.85             # how finely each flame is cut: 1 is the full model, less is lighter for a phone or tablet to draw
def feather(b, root, d, wide, L, w, first=1, sg=1, curl=3.0, bend=0.0, t=0.7, n=5, last=4.4):
    """One feather, a tongue of flame: a thin vane of n cuboids, broadest a third of the way out and pointed at the tip,
    hot at the quill and cooling to red at the tip."""
    m = max(2, int(round(n * DETAIL))); u = np.linspace(0, 1, m); u6 = np.linspace(0, 1, 6)                                   # (fewer, longer pieces keep the same outline: its width and its bends are resampled)
    sh = np.interp(u, u6, [0.8, 1.0, 0.92, 0.7, 0.42, 0.24]) if m > 2 else np.array([1.0, 0.5]); ln = np.interp(u, u6, [0.24, 0.26, 0.24, 0.2, 0.16, 0.12]); ln = ln / ln.sum() * L * 1.22
    mats = tuple(RAMP[min(len(RAMP) - 1, int(round(first + k * (last - first) / (m - 1))))] for k in range(m))
    chain(b, root, d, wide, sh * w, np.full(m, t), ln, curl * n / m, bend * n / m, mats, sg=sg)

def grow(root, k):
    """Makes a bone and everything that hangs from it k times as large, about that bone's pivot."""
    c = BONES[root]["pivot"].copy(); kids = {root}
    for _ in range(6): kids |= {n for n, b in BONES.items() if b["parent"] in kids}
    for n in kids:
        b = BONES[n]; b["pivot"] = c + (b["pivot"] - c) * k
        for q in b["cubes"]: q["c"] = c + (q["c"] - c) * k; q["s"] = q["s"] * k
def ribbon(b, path, n, wmax, mats, t=(1.6, 0.8), w0=2.6, tw=(0.0, 0.0)):
    """A tail plume: a ribbon of flame along a curve, narrow at the root, swelling to its widest two thirds of the way down, then drawn to a point."""
    P = D.spline(path, n + 1)
    for k in range(n):
        f = k / (n - 1); w = w0 + (wmax - w0) * math.sin(math.pi * min(1.0, f / 0.68) / 2) if f < 0.68 else wmax * max(0.16, 1 - ((f - 0.68) / 0.32) ** 1.4)
        d = P[k + 1] - P[k]; a = tw[0] + tw[1] * f; box(b, (P[k] + P[k + 1]) / 2, (w, t[0] + (t[1] - t[0]) * f, np.linalg.norm(d) * 1.2), frame_of(d, (math.cos(a), 0, math.sin(a))), mats[min(k, len(mats) - 1)])
    return P

def part(gap=0.16, turns=10):
    """No two faces that look the same way may lie in one plane where they overlap: a game cannot tell which is in front, and the
    picture there breaks up into flickering scraps. Of each such pair the smaller cuboid is drawn in by `gap`, until none is left."""
    for _ in range(turns):
        Q, C, N, S_ = [], [], [], []
        for b in BONES.values():
            for q in b["cubes"]:
                for a in range(3):
                    for s in (1, -1): n = q["F"][:, a] * s; Q.append((q, a)); N.append(n); C.append(q["c"] + n * q["s"][a] / 2); S_.append(np.linalg.norm(q["s"]) / 2)
        C, N, S_ = np.array(C), np.array(N), np.array(S_); cut = {}; n_ = 0
        for k in range(len(Q)):
            d = C[k + 1:] - C[k]; m = (N[k + 1:] @ N[k] > 0.9994) & (np.abs(d @ N[k]) < gap * 0.45) & (np.linalg.norm(d, axis=1) < S_[k + 1:] + S_[k])
            for j in np.nonzero(m)[0] + k + 1:
                (q, a), (h, a2) = Q[k], Q[j]
                if q is h or not all(abs((h["c"] - q["c"]) @ q["F"][:, e]) < np.abs(h["F"].T @ q["F"][:, e]) @ (h["s"] / 2) + q["s"][e] / 2 - 0.1 for e in range(3) if e != a): continue
                n_ += 1; p, e = (q, a) if np.prod(q["s"]) < np.prod(h["s"]) else (h, a2); cut[id(p), e] = p
        for (_, e), p in cut.items(): s = p["s"].copy(); s[e] = max(s[e] * 0.55, s[e] - gap); p["s"] = s
        if not n_: break
    part.left = n_

def assemble():
    """An eagle of fire: lean and long, a small fierce head on a long neck, great fingered wings, and behind it not feathers but
    streams of flame. Yellow only where it is hottest - the beak, the eye, a spot on the breast, the quills; the rest burns
    orange to crimson to ember."""
    BONES.clear(); rnd = np.random.default_rng(8)
    bone("phoenix", None, (0, 0, 0)); B = bone("body", "phoenix", (0, 46, 0))
    ax = unit((0, 0.82, -0.57)); up = unit((0, 0.57, 0.82)); Fb = frame_of(ax, (1, 0, 0)); C = np.array([0.0, 46.0, 0.0])            # the body's axis runs up and forward: it is rising
    def lick(b, root, d, wide, L, w=3.0, first=1.6, last=4.8, sg=1, n=5):
        """A tongue of flame: like a feather, but it wavers - each piece turns a little, this way then that."""
        feather(b, root, d, wide, L, w, first=first, sg=sg, n=n, t=0.8, curl=float(rnd.uniform(-9, 9)), bend=float(rnd.uniform(-10, 4)), last=last)
    def sparks(b, root, d, n=3, sg=1, z=1.5):
        """Embers breaking away: small cubes drifting off a flame's tip, each smaller and further than the last."""
        p_ = np.asarray(root, float); d = unit(d)
        for q in range(n):
            p_ = p_ + d * float(rnd.uniform(2.2, 4.2)) + np.array([float(rnd.uniform(-1.2, 1.2)), float(rnd.uniform(0.2, 1.8)), float(rnd.uniform(-1.2, 1.2))])
            zz_ = z * float(rnd.choice([0.8, 0.8, 0.9, 0.9, 1.0, 1.2])) * (1 - q * 0.15); box(b, p_, (zz_,) * 3, frame_of(unit(d + [0.3, 0.2, 0.1]), (1, 0, 0)), ("amber", "amber", "flame")[int(rnd.integers(0, 3))], sg)
    def rise(b, root, L, sg=1, lean=(0, 0, 0.45), w=2.8):
        """Fire goes up: a tongue of flame standing off the bird, wavering, with embers leaving its tip."""
        d = unit(np.array([float(rnd.uniform(-0.25, 0.25)), 1.0, 0.0]) + lean); lick(b, root, d, (1, 0, 0), L, w, first=1.6, last=5.0, sg=sg, n=5)
        if rnd.random() < 0.2: sparks(b, np.asarray(root, float) + d * L * 1.05, d, 2, sg, 1.3)
    # the body: lean, a raptor's - a chest no broader than it must be, tapering long to the tail; flames lie down it like feathers
    mass(B, C + ax * 4, (14.5, 15, 18), Fb, "amber"); mass(B, C - ax * 6, (11.5, 11.5, 17), Fb, "amber"); mass(B, C - ax * 15, (8, 8, 14), Fb, "amber")
    mass(B, C + ax * 8 - up * 10.0, (12, 13, 18), Fb, "amber"); mass(B, C + ax * 4 - up * 9.0, (17, 12, 17), Fb, "amber"); mass(B, C - ax * 5 - up * 6.0, (14, 10, 14), Fb, "amber")          # (a deep keel under it)
    for row in range(9):
        s = 10.5 - row * 3.1; rad = (6.8, 7.8, 8.0, 7.5, 6.7, 6.0, 5.3, 4.6, 3.9)[row]; first = 1.2 + row * 0.2
        for j in range(-4, 5):
            a = j * 0.66 + (row % 2) * 0.33 + float(rnd.uniform(-0.1, 0.1)); out = unit(math.sin(a) * np.array([1.0, 0, 0]) - math.cos(a) * up)
            feather(B, C + ax * (s + float(rnd.uniform(-1.6, 1.6))) + out * rad * (0.92 + 0.45 * max(0, math.cos(a)) * (row < 4)), unit(-ax * 0.92 + out * 0.36), np.cross(ax, out), float(rnd.choice([9, 13, 17])), 3.8, first=(1.0 if abs(a) < 0.3 and 1 <= row < 5 else 1.5 + 0.25 * row * (abs(a) < 0.9) + (0.3 + 1.1 * min(1.0, abs(a) / 2.2)) * (abs(a) >= 0.9)), n=4, t=0.7, last=(first + 1.0 if abs(a) < 1.3 and row < 6 else 5.0), curl=float(rnd.uniform(-10, 10)), bend=float(rnd.uniform(-9, 1)))
    for k in range(9):                                                                                                                  # fire streams back off its spine
        lick(B, C + ax * (8 - k * 3.0) + up * (5.4 - k * 0.3) + [float(rnd.uniform(-1.5, 1.5)), 0, 0], unit(up * 0.55 - ax * 0.85), (1, 0, 0), float(rnd.uniform(9, 16)), 3.0, first=2.4, last=5.0)
        rise(B, C + ax * (9 - k * 3.2) + up * (5.0 - k * 0.3) + [float(rnd.uniform(-3, 3)), 0, 0], float(rnd.uniform(8, 15)))
    for row in range(8):                                                                                                                # its breast: broad feathers lapped like tiles over the whole front of it, hot gold at the throat, deepening down the belly
        s = 11.5 - row * 3.0; rad = (11.5, 14.6, 16.2, 15.6, 13.4, 10.8, 8.4, 6.6)[row]
        for j in range(-4, 5):
            a = (j + 0.5 * (row % 2)) * 0.34; out = unit(math.sin(a) * np.array([1.0, 0, 0]) - math.cos(a) * up); d = unit(-ax + out * 0.22); wd = np.cross(ax, out); p = C + ax * s + out * rad; m = min(4, int(1 + row * 0.38 + abs(a) * 0.9))
            box(B, p, (5.6, 1.5, 5.4), D.frame_of(d, wd), RAMP[m]); box(B, p + d * 3.4 - out * 0.35, (3.6, 1.2, 2.6), D.frame_of(d, wd), RAMP[min(4, m + 1)]); box(B, p + out * 0.55 - d * 0.6, (0.9, 1.1, 4.6), D.frame_of(d, wd), RAMP[max(1, m - 1)])
    # the neck: long, an S; a mane of flame streaming back from it. The head small and fierce: a flat crown, a heavy brow over a
    # burning eye, a great hooked beak
    N = bone("neck", B, C + ax * 9); path = [C + ax * 5, (0, 60.5, -10.5), (0, 67.5, -10), (0, 74, -6.5), (0, 81, -6.5)]
    rod(N, path, 9, (13.5, 7.0), (13.5, 7.0), (1, 0, 0), ("amber", "amber", "amber", "amber", "amber", "amber", "amber", "amber", "amber"))
    PN = D.spline(path, 9)
    for k in range(1, 8):
        p = PN[k]; d = unit(PN[k] - PN[k + 1]); r = 5.8 - k * 0.38
        for a in (-2.5, -1.7, -0.9, 0.0, 0.9, 1.7, 2.5, 3.14):
            out = np.array([math.sin(a), 0, -math.cos(a)]); behind = abs(a) > 2
            if behind and k % 2 == 0: lick(N, p + out * r, unit(d * 0.7 + out * 0.6), np.cross(d, out), 15 + (5 if k >= 6 else 0) - k * 0.6, 5.2, first=2.0, last=5.0)
            elif behind: pass
            else: feather(N, p + out * r, unit(d + out * 0.3), np.cross(d, out), float(rnd.choice([8, 11, 15])) - k * 0.3, 3.8, first=1.5, n=4, t=0.8, curl=float(rnd.uniform(-6, 6)), bend=float(rnd.uniform(-3, 1)), last=2.3)
    for k in range(1, 8):                                                                                                               # … and up the throat
        p = PN[k]; d0 = unit(PN[k] - PN[k + 1]); r = 7.4 - k * 0.42
        for j in range(-3, 4):
            a = (j + 0.5 * (k % 2)) * 0.5; out = np.array([math.sin(a), 0, -math.cos(a)]); d = unit(d0 + out * 0.2); wd = np.cross(d, out); m = 1 if abs(a) < 0.6 else 2 if abs(a) < 1.2 else 3; box(N, p + out * r, (4.6 - k * 0.16, 1.4, 5.0), D.frame_of(d, wd), RAMP[m]); box(N, p + out * (r - 0.3) + d * 3.0, (2.8, 1.1, 2.2), D.frame_of(d, wd), RAMP[m + 1])
    H = bone("head", N, (0, 81, -6.5), (6, 14, 0)); hc = np.array([0.0, 82.3, -9.2])
    mass(H, hc, (6.0, 5.0, 8.6), I3, "amber"); box(H, hc + [0, -0.4, -4.4], (4.6, 4.2, 2.6), I3, "amber"); box(H, hc + [0, 1.9, -0.4], (4.6, 1.6, 7.0), pitch(-5), "flame")              # the skull, long and flat-crowned
    box(H, hc + [0, 0.3, -6.9], (2.6, 2.4, 4.8), pitch(-8), "beak"); box(H, hc + [0, -0.3, -10.0], (2.2, 2.1, 3.4), pitch(-24), "beak")                # the beak: longer than tall, tapering forward in steps, the hottest thing on the head,
    box(H, hc + [0, -1.5, -11.9], (1.6, 1.9, 2.0), pitch(-64), "beak"); box(H, hc + [0, -2.7, -12.2], (0.9, 1.3, 0.9), pitch(-84), "crimson")          # its tip hooked down below the jaw;
    box(H, hc + [0, -1.5, -6.4], (1.6, 0.8, 2.8), pitch(3), "flame"); box(H, hc + [0, -1.0, -7.0], (2.3, 0.3, 3.4), pitch(-4), "ember")                 # a small lower mandible set back, the line of the mouth
    def face(sg, n):
        box(H, hc + [2.9, 0.6, -2.2], (0.5, 2.4, 4.6), pitch(10), "ember", sg)                                                                 # the eye: a white-hot slit deep in a dark socket,
        box(H, hc + [3.05, 0.65, -2.5], (0.4, 0.7, 2.6), pitch(-14), "eye", sg); box(H, hc + [3.1, 0.75, -3.2], (0.4, 0.4, 0.8), pitch(-14), "core", sg)
        box(H, hc + [2.5, 1.7, -1.8], (1.8, 1.3, 4.4), pitch(-20), "flame", sg); box(H, hc + [1.6, 1.9, 0.0], (2.6, 1.2, 4.2), pitch(-12), "flame", sg)   # under a heavy raked brow that is part of the skull
        box(H, hc + [2.5, -1.3, -1.4], (1.4, 2.4, 3.6), I3, "amber", sg)
        for k in range(3): lick(H, hc + [2.8, 0.9 - k * 1.3, 0.6], (0.3, 0.3 - k * 0.3, 1), (0, 1, 0), 13 - k * 2, 2.2, first=2.2, last=5.0, sg=sg, n=5)     # flame trailing back from the eye and cheek
    sides2(face)
    for k, (sx, L, ris, zz) in enumerate(((0, 30, 0.62, 0.5), (-1.7, 22, 0.42, 1.2), (1.7, 23, 0.4, 1.2), (-2.6, 15, 0.2, 2.0), (2.6, 16, 0.22, 2.0))):     # the crest: five flames swept back in one curve, the tallest in the middle
        feather(H, hc + [sx, 2.2, zz], (sx * 0.16, ris, 1), (1, 0, 0), L, 3.4, first=1.7, n=6, t=1.0, curl=float(rnd.uniform(-4, 4)), bend=-8.5, last=5.0)
    grow("head", 2.7)
    # the wings: great and long, an eagle's - a deep inner wing, and primaries spread like fingers, every one a tongue of flame
    def wing(sg, n):
        S, E, Wr, T = np.array([7.5, 56.0, 1.0]), np.array([22.0, 64.0, 7.0]), np.array([39.0, 78.0, 3.0]), np.array([52.0, 93.0, 14.0]); WK = 2.3; E, Wr, T = S + (E - S) * WK, S + (Wr - S) * WK, S + (T - S) * WK      # (great wings)
        wa = bone(f"wing{n}", B, X(sg, S)); wb = bone(f"wingB{n}", wa, X(sg, E)); wc = bone(f"wingC{n}", wb, X(sg, Wr))
        rod(wa, [S, E], 5, (8.0, 6.6), (7.0, 6.0), (0, 0, 1), "amber", sg=sg); rod(wb, [E, Wr], 5, (6.6, 5.0), (6.0, 4.8), (0, 0, 1), "amber", sg=sg); rod(wc, [Wr, T], 5, (5.0, 2.6), (4.8, 2.4), (0, 0, 1), "flame", sg=sg)
        mass(B, S + [-1.5, -2.0, 0.5], (13, 13, 14), roll(-30), "amber", sg)                                                                 # the shoulder
        def at(u): return (S + (E - S) * u * 2) if u < 0.5 else (E + (Wr - E) * (u - 0.5) * 2) if u < 1 else Wr + (T - Wr) * (u - 1)
        NS, NP = 19, 14
        for i in range(NS + NP):
            prim = i >= NS; u = (i / NS) if not prim else 1 + (i - NS) / (NP - 1); b = wa if u < 0.5 else wb if u < 1 else wc
            th = math.radians((-84 + 86 * u ** 1.1) if not prim else (6 + 82 * (u - 1) ** 0.9)) + math.radians(float(rnd.uniform(-3, 3)))
            back = 0.9 - 0.3 * min(1.0, u) + 0.4 * max(0.0, u - 1)                                                                        # how far the feather trails behind the wing's plane
            d = np.array([math.cos(th), math.sin(th), back + float(rnd.uniform(-0.6, 0.6))]); wd = np.array([-math.sin(th), math.cos(th), 0.0]); p = at(u); uu = min(1.0, u)
            L = ((54 - 6 * u) * (1 + 0.14 * math.sin(i * 2.1)) if not prim else (50 + 16 * math.sin((u - 1) * math.pi * 0.7))) * float(rnd.uniform(0.72, 1.16)) * 1.75
            feather(b, p + [0, 0, 3.0], d, wd, L, 7.6 if prim else 9.4, first=1.5 + 0.8 * u, sg=sg, n=6, curl=-2.2 + float(rnd.uniform(-8, 8)), bend=-6 + float(rnd.uniform(-8, 6)), last=5.0)       # flight feathers (behind)
            feather(b, p + [0, 0, 0.0], d + [0, 0, -0.2], wd, L * (0.52 if prim else 0.62), float(rnd.uniform(6.4, 8.4)), first=1.6 + 0.9 * u, sg=sg, n=4, curl=float(rnd.uniform(-9, 7)), bend=-5 + float(rnd.uniform(-5, 4)), last=4.6)     # greater coverts
            feather(b, p + [0, 0, -3.0], d + [0, 0, -0.9], wd, L * float(rnd.uniform(0.26, 0.38)), float(rnd.uniform(5.8, 7.6)), first=1.6 + 0.9 * u, sg=sg, n=3, curl=float(rnd.uniform(-8, 8)), bend=-4 + float(rnd.uniform(-5, 3)), last=3.4 + 0.8 * uu)   # lesser coverts
            if i % 2: rise(b, p + [0, 1.0, -1.0], float(rnd.uniform(9, 16)), sg, lean=(0.15, 0, 0.6))                              # fire standing off the wing's upper edge
            if i % 3 == 0: sparks(b, p + unit(d) * L * 1.02 + [0, 0, 3.0], d, 2, sg, 1.6 if prim else 1.3)                                    # embers leaving the feather tips
        for i in range(6):                                                                # loose flames trailing off the hind edge by the body
            th = math.radians(-94 - i * 6); lick(wa, S + [0.5 + i * 0.5, -3 - i * 0.5, 3.0 + i * 0.6], (math.cos(th), math.sin(th), 0.7), (-math.sin(th), math.cos(th), 0), (14, 22, 16, 26, 18, 28)[i], 3.6, first=2.0, last=5.0, sg=sg)
    sides2(wing)
    for k in range(8): rise(B, C + ax * float(rnd.uniform(-16, 9)) + up * 3 + [float(rnd.uniform(-6, 6)), 0, 0], float(rnd.uniform(9, 18)), lean=(0, 0, 0.6))                       # and more fire off its shoulders and rump
    # the legs: feathered thighs, drawn up; great talons
    def leg(sg, n):
        Hp = np.array([4.0, 40.0, 0.0]); K = np.array([4.8, 33.5, -7.0]); A = np.array([5.0, 27.0, -8.5])
        l = bone(f"leg{n}", B, X(sg, Hp)); mass(l, (Hp + K) / 2, (6.0, 6.6, 11), frame_of(K - Hp, (1, 0, 0)), "amber", sg); dk = unit(K - Hp)
        for a in np.arange(0, 6.2, 1.0):
            out = np.array([math.cos(a), 0, math.sin(a)]); feather(l, (Hp + K) / 2 + out * 2.8 + dk * 0.5, unit(dk + out * 0.3), np.cross(dk, out), 8.0, 3.0, first=1.9, sg=sg, n=3, t=0.5, last=4.2, curl=0)
        s_ = bone(f"shank{n}", l, X(sg, K)); rod(s_, [K, A], 3, (2.8, 2.4), (2.8, 2.4), (1, 0, 0), "crimson", sg=sg)
        f = bone(f"foot{n}", s_, X(sg, A)); box(f, A + [0, -0.4, 0], (3.6, 2.6, 3.6), I3, "crimson", sg)
        for a_, ln in ((-32, 9.0), (0, 10.0), (32, 9.0), (180, 7.0)):
            dd = np.array([math.sin(math.radians(a_)), -0.5, -math.cos(math.radians(a_))])
            chain(f, A + [0, -0.6, 0], dd, (0, -1, 0), (2.0, 1.7, 1.2, 0.7), (2.0, 1.7, 1.2, 0.7), (ln * 0.36, ln * 0.3, ln * 0.26, ln * 0.26), 30, 0, ("crimson", "crimson", "ember", "dark"), sg=sg)
    sides2(leg)
    # the tail: not a fan but fire - five long streams trailing straight behind, narrow, each with a hot quill, flames licking off
    # its edges, and a forked tip
    R = C - ax * 19
    for i, sx in enumerate((-2, -1, 0, 1, 2)):
        a = abs(sx); t_ = bone(f"plume{i}", B, R + [sx * 0.7, 0, 0]); Lk = (1.0, 0.82, 0.6)[a] * (1.0 if sx <= 0 else 0.9); sgn = (1 if sx >= 0 else -1) * (1 if i % 2 else -1); ph = float(rnd.uniform(0, 1.5))
        def pt(t):
            return np.array([sx * (0.8 + 9.5 * t ** 0.9) + sgn * 3.6 * math.sin(t * math.pi * 1.8 + ph) * t, R[1] - 120 * Lk * t + ((i * 29) % 5 - 2) * 9.0 * t + sgn * 4 * math.sin(t * math.pi * 1.3 + ph) * t, R[2] + 2 + (72 - a * 4) * t * (1.3 - 0.55 * t) + ((i * 37) % 7 - 3) * 1.4 * t])
        path = [pt(t) for t in np.linspace(0, 1, 7)]; n_ = 12; wm = (13.0, 10.0, 8.0)[a]
        grade = ("gold", "amber", "amber", "flame", "flame", "flame", "crimson", "crimson", "crimson", "crimson", "ember", "ember")
        P = ribbon(t_, path, n_, wm, grade, t=(1.8, 0.9), w0=5.4, tw=(sx * 0.3, sgn * 1.0))
        for q in range(3): lick(B, R + ax * 5 + [sx * 1.6 + float(rnd.uniform(-1, 1)), float(rnd.uniform(-2, 2)), float(rnd.uniform(-2, 2))], unit(P[3] - P[0] + [float(rnd.uniform(-4, 4)), 0, float(rnd.uniform(-4, 4))]), (1, 0, 0), float(rnd.uniform(16, 26)), 4.6, first=1.8, last=4.6)
        ribbon(t_, path, n_, wm * 0.3, ("gold", "gold", "amber", "amber", "amber", "amber", "flame", "flame", "flame", "crimson", "crimson", "crimson"), t=(2.4, 1.4), w0=1.4, tw=(sx * 0.3, sgn * 1.0))                      # (a hot quill at its root only)
        for k in range(3, n_ - 1, 2):                                                                                                    # flames licking off its edges
            d = unit(P[k + 1] - P[k]); side = unit(np.cross(d, (0, 0.3, 1)) + [1e-6, 0, 0]); s2 = 1 if (k // 2 + i) % 2 else -1
            lick(t_, P[k] + side * s2 * wm * 0.3, unit(d * 0.85 + side * s2 * 0.5), side * -s2, float(rnd.uniform(9, 15)), 2.8, first=min(4.0, 1.2 + k * 0.2), last=5.0)
            if k % 4 == 3: sparks(t_, P[k] + side * s2 * (wm * 0.3 + 10), d, 2, 1, 1.4)
        d = unit(P[-1] - P[-2])
        for s2 in (1, -1): lick(t_, P[-2], unit(d + np.array([s2 * 0.35, 0, 0])), (1, 0, 0), 10, 2.2, first=3.0, last=5.0, n=4)             # the forked tip
        sparks(t_, P[-1] + d * 8, d, 4, 1, 1.6)
    part()
    lo = min(float((q["c"][1] - np.abs(q["F"] @ (q["s"] / 2)).max())) for b in BONES.values() for q in b["cubes"]); lift = 3.0 - lo            # it hovers: its lowest flame just clear of the ground
    for b in BONES.values():
        if b["parent"]: b["pivot"] = b["pivot"] + [0, lift, 0]
        for q in b["cubes"]: q["c"] = q["c"] + [0, lift, 0]
    assemble.lift = lift
    return BONES

def animation():
    T = "query.life_time"; bones = {"phoenix": {"rotation": ["query.property('bw:pitch')", 0, "query.property('bw:roll')"]}, "facing": {"rotation": [0, "query.property('bw:yaw') - query.body_y_rotation", 0]}, "body": {"position": [0, f"math.sin({T} * 150) * 1.6", 0], "rotation": [f"math.sin({T} * 150 + 60) * 3", 0, 0]},
             "neck": {"rotation": [f"math.sin({T} * 150 + 120) * 4", f"math.sin({T} * 70) * 6", 0]}, "head": {"rotation": [f"12 + math.sin({T} * 150 + 170) * 5", f"math.sin({T} * 70 + 40) * 8", 0]}}
    for n, s in (("L", 1), ("R", -1)):
        bones[f"wing{n}"] = {"rotation": [0, f"{s} * math.sin({T} * 150 - 40) * 6", f"{-s} * (math.sin({T} * 150) * 22 - 6)"]}
        bones[f"wingB{n}"] = {"rotation": [0, 0, f"{-s} * (math.sin({T} * 150 - 55) * 16)"]}
        bones[f"wingC{n}"] = {"rotation": [0, 0, f"{-s} * (math.sin({T} * 150 - 110) * 14)"]}
        bones[f"leg{n}"] = {"rotation": [f"math.sin({T} * 150 + 30) * 6", 0, 0]}
    for i in range(5): bones[f"plume{i}"] = {"rotation": [f"math.sin({T} * 150 - {60 + i * 23}) * 7", f"math.sin({T} * 95 - {i * 51}) * 6", f"math.sin({T} * 120 - {i * 37}) * 4"]}
    return {"format_version": "1.8.0", "animations": {"animation.bw.phoenix.fly": {"loop": True, "bones": bones}}}

def build():
    with _as_phoenix():
        assemble(); bone("facing", None, (0, 0, 0)); BONES["phoenix"]["parent"] = "facing"; BONES["facing"] = BONES.pop("facing"); keep = dict(BONES); BONES.clear(); BONES["facing"] = keep.pop("facing"); BONES.update(keep); rest = D._rest(); bones = []; n = 0; import print3d; tex = print3d.paint([(q, rest[nm]) for nm, b in BONES.items() for q in b["cubes"]], MATS, LIT, PALE, side=1024, light=lambda n: 0.6 + 0.24 * n[:, 1] - 0.08 * n[:, 0], calm=1.0)      # (painted as its fire and its young are: tools/print3d.py)
        for name, b in BONES.items():
            d = {"name": name, "pivot": [round(float(v), 3) for v in b["pivot"]]}
            if b["parent"]: d["parent"] = b["parent"]
            if any(b["rot"]): d["rotation"] = list(b["rot"])
            cubes = []
            for q in b["cubes"]:
                n += 1; r = D.euler(q["F"])
                e = {"origin": [round(float(v), 3) for v in q["c"] - q["s"] / 2], "size": [round(float(v), 3) for v in q["s"]], "uv": {print3d.GAME.get(nm, nm): {"uv": [u, v], "uv_size": [fw, fh]} for nm, (u, v, fw, fh), _ in q["faces"]}}
                if any(abs(v) > 0.01 for v in r): e["pivot"] = [round(float(v), 3) for v in q["c"]]; e["rotation"] = r
                cubes.append(e)
            if cubes: d["cubes"] = cubes
            bones.append(d)
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.bw.phoenix", "texture_width": 1024, "texture_height": 1024,
           "visible_bounds_width": 26, "visible_bounds_height": 26, "visible_bounds_offset": [0, 9, 0]}, "bones": bones}]}
    build.cubes = n
    return Image.fromarray(tex, "RGBA"), geo, animation()

def write(rp, blockbench=None):
    tex, geo, anim = build()
    for sub in ("models/entity", "textures/entity", "animations"): os.makedirs(os.path.join(rp, sub), exist_ok=True)
    import burnaway
    with _as_phoenix(): faces = D.posed({})
    for i, im in enumerate(burnaway.stages("phoenix", tex, *faces)): im.save(os.path.join(rp, "textures", "entity", f"bw_phoenix_b{i + 1}.png"))
    tex.save(os.path.join(rp, "textures", "entity", "bw_phoenix.png")); json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_phoenix.geo.json"), "w"), separators=(",", ":"))
    json.dump(anim, open(os.path.join(rp, "animations", "bw_phoenix.animation.json"), "w"), indent=1)
    if blockbench:
        os.makedirs(blockbench, exist_ok=True); tex.save(os.path.join(blockbench, "phoenix.png"))
        json.dump(geo, open(os.path.join(blockbench, "phoenix.geo.json"), "w"), indent=1); json.dump(anim, open(os.path.join(blockbench, "phoenix.animation.json"), "w"), indent=1)
    return build.cubes

def preview(path):
    tex, _, _ = build(); lift = assemble.lift
    with _as_phoenix(): V, UV, Q = D.posed({})
    mid = np.array([0.0, 44.0 + lift * 0.45, 8.0]); bg = (14, 6, 8); k = 4.6
    k = 1.5; mid = mid + [0, 44, 14]; a = D.render(V, UV, Q, tex, 150, 6, k, (1000, 800), mid); b = D.render(V, UV, Q, tex, 90, 2, k, (1000, 800), mid)
    c = D.render(V, UV, Q, tex, 180, 0, k, (1000, 800), mid); d = D.render(V, UV, Q, tex, 150, 8, 15, (1000, 800), np.array([0.0, 84.0 + lift, -12.0]))
    out = Image.new("RGB", (2000, 1600), bg)
    for im, xy in ((a, (0, 0)), (b, (1000, 0)), (c, (0, 800)), (d, (1000, 800))): out.paste(im, xy)
    out.save(path)

GL = [-55, 2, 0, 150, -40, -5, 50, 34, 40]
def _sprites():
    """The Ember Dagger's fire, as the pack already draws it (tools/elemfx.py): flames, licks, the crescent of its stroke, pillars."""
    base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "RP", "textures", "particle"); out = {}
    for key, name, fw in (("flame", "bw_el_flame", 32), ("lick", "bw_el_lick", 96), ("stroke", "bw_el_stroke_ember", 0), ("pillar", "bw_el_firepillar", 48)):
        im = Image.open(os.path.join(base, name + ".png")).convert("RGBA"); a = np.asarray(im).astype(float); a[..., 1] = np.minimum(a[..., 1] * 0.66, 150); a[..., 2] *= 0.28          # (a little deeper, as this bird burns)
        im = Image.fromarray(a.astype(np.uint8), "RGBA"); fw = fw or im.size[1]; out[key] = [im.crop((x, 0, x + fw, im.size[1])) for x in range(0, im.size[0], fw)]
    return out
SPR = {}
def stamp(dst, spr, x, y, scale, angle, alpha=1.0, anchor=(0.5, 0.5), flip=False):
    """Draws a sprite on a picture (a float array): scaled in whole pixels, turned, its anchor at (x, y)."""
    if flip: spr = spr.transpose(Image.FLIP_LEFT_RIGHT); anchor = (1 - anchor[0], anchor[1])
    w, h = max(1, int(spr.size[0] * scale)), max(1, int(spr.size[1] * scale)); im = spr.resize((w, h), Image.NEAREST)
    ax_, ay_ = (anchor[0] - 0.5) * w, (anchor[1] - 0.5) * h; t = math.radians(angle); im = im.rotate(angle, Image.NEAREST, expand=True)
    ox = ax_ * math.cos(t) + ay_ * math.sin(t); oy = -ax_ * math.sin(t) + ay_ * math.cos(t)
    a = np.asarray(im).astype(float); x0 = int(round(x - im.size[0] / 2 - ox)); y0 = int(round(y - im.size[1] / 2 - oy)); H_, W_ = dst.shape[:2]
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W_, x0 + a.shape[1]), min(H_, y0 + a.shape[0])
    if xa >= xb or ya >= yb: return
    sub = a[ya - y0:yb - y0, xa - x0:xb - x0]; al = np.where(sub[..., 3:4] < 170, 0.0, sub[..., 3:4] / 255.0) * alpha; dst[ya:yb, xa:xb] = dst[ya:yb, xa:xb] * (1 - al) + sub[..., :3] * al
def flight(path, frames=12, size=(640, 720)):
    """The phoenix in flight, as a looping picture: on the left it rises out of a bed of fire, beating its wings; on the right it
    flies, seen from the side. Around it the fire the game adds with particles, in the model's own square pixels: a banded
    aura and hard rays behind, tongues of flame trailing off wings, crest and tail, embers of every size."""
    tex, _, _ = build(); lift = assemble.lift; W, H = size; BG = np.array((10, 16, 36)); G = 4; rnd = np.random.default_rng(3); out = []; SPR.update(_sprites())
    def pose(ph, glide):
        s_ = lambda a: math.sin(ph + math.radians(a)); P = {"neck": (s_(120) * 4, 0, 0), "head": (s_(170) * 5, 0, 0)}; amp = 26 if not glide else 12
        for n, sg in (("L", 1), ("R", -1)):
            P[f"wing{n}"] = ((GL[8] if glide else 0), sg * (s_(-40) * 6 + (GL[2] if glide else 0)), -sg * (s_(0) * amp - (6 if not glide else (GL[0] if sg > 0 else GL[1])))); P[f"wingB{n}"] = (0, 0, -sg * s_(-55) * 16); P[f"wingC{n}"] = (0, 0, -sg * s_(-110) * 14)
            P[f"leg{n}"] = (s_(30) * 6 + (58 if glide else 0), 0, 0)
        for i in range(5): P[f"plume{i}"] = (s_(-60 - i * 23) * 7 + (4 if glide else 0), s_(-i * 51) * 6, s_(-i * 37) * 4)
        if glide:                                                                         # an eagle's glide: the body level, the wings laid flat and swept a little back, beating slowly
            P["body"] = (GL[6], 0, 0); P["neck"] = (GL[4] + s_(120) * 4, 0, 0); P["head"] = (GL[5] + s_(170) * 4, 0, 0)
            Fl = np.diag([-1.0, 1, 1]); Rb = Fl @ D._rot(GL[6], 0, 0) @ Fl; a = math.radians(GL[0]); ca, sa = math.cos(a), math.sin(a)
            for n, sg in (("L", 1), ("R", -1)):
                dh = math.radians(GL[1] + 5 * s_(0)); e1 = np.array([math.cos(dh), math.sin(dh), 0.0]); e2 = np.array([0.0, 0.0, -1.0]); e3 = np.cross(e1, e2)
                G = np.stack([e1, e2, e3], 1) @ np.array([[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]])
                if sg < 0: G = Fl @ G @ Fl
                P[f"wing{n}"] = tuple(D.euler(Rb.T @ G)); P[f"wingB{n}"] = (0, 0, -sg * s_(-55) * 5); P[f"wingC{n}"] = (0, 0, -sg * s_(-110) * 6)
        return P
    views = ((False, 155, 8, 1.3, np.array([0.0, 100 + lift * 0.42, 24.0]), np.array([0.12, -1.0])), (True, GL[3], GL[7], 1.42, np.array([0.0, 44 + lift, 50.0]), np.array([0.5, -0.87])))    # (… and which way the fire trails)
    def heat(v):                                                                        # a flame's colour along its length: white-gold, gold, orange, red, crimson
        stops = ((0.0, (255, 244, 170)), (0.16, (255, 200, 50)), (0.4, (255, 104, 14)), (0.68, (206, 26, 10)), (1.0, (84, 4, 12)))
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if v <= b: f = (v - a) / (b - a); return np.array(ca) * (1 - f) + np.array(cb) * f
        return np.array(stops[-1][1], float)
    def blk(img, x, y, z, col, add=False):
        x, y, z = int(x) // G * G, int(y) // G * G, max(G, int(z) // G * G)
        if x + z <= 0 or y + z <= 0 or x >= W or y >= H: return
        sl = (slice(max(0, y), y + z), slice(max(0, x), x + z)); img[sl] = (img[sl] + col) if add else col
    tongues = [[dict(u=rnd.random(), ph=rnd.random() * 6.28, L=float(rnd.choice([24, 34, 46, 60, 60, 60, 130, 180])), wd=rnd.uniform(14, 34), sw=rnd.uniform(-1, 1), sp=int(rnd.integers(1, 3))) for _ in range(46)] for _ in views]
    embers = [[dict(x=rnd.normal(0, 0.22), y=rnd.normal(0.12, 0.26), ph=rnd.random(), sp=int(rnd.integers(1, 3)), z=int(rnd.choice([4, 4, 4, 8])), front=rnd.random() < 0.25) for _ in range(120)] for _ in views]
    smoke = [[dict(x=rnd.uniform(-0.5, 0.5), y=rnd.uniform(-0.5, 0.4), r=rnd.uniform(18, 46), ph=rnd.random(), sp=1) for _ in range(16)] for _ in views]
    bedt = [[dict(x=rnd.random(), h=rnd.uniform(0.3, 1.0), w=rnd.uniform(26, 70), lean=rnd.uniform(-0.5, 0.5), ph=rnd.random() * 6.28, sp=int(rnd.integers(1, 3)), far=q < 14, mid=q >= 26) for q in range(31)] for _ in views]
    for k in range(frames):
        ph = 2 * math.pi * k / frames; frame = np.zeros((H, W * 2 + 12, 3), np.uint8)
        for vi, (glide, yw, pt, sc, mid, trail) in enumerate(views):
            with _as_phoenix(): V, UV, Q = D.posed(pose(ph, glide))
            im = np.asarray(D.render(V, UV, Q, tex, yw, pt, sc, (W, H), mid).convert("RGB")).astype(float); mask = np.abs(im - BG).sum(-1) > 12
            ys, xs = np.nonzero(mask); cx, cy = xs.mean(), ys.mean(); span = max(np.ptp(xs), np.ptp(ys))
            C8 = 8; m8 = mask[::C8, ::C8].copy(); dist = np.full(m8.shape, 99.0); dist[m8] = 0; cur = m8                                    # the aura hugs the bird: three bands of fire about its outline, their edges licking
            for it in range(1, 20):
                nx = cur | np.roll(cur, 1, 0) | np.roll(cur, -1, 0) | np.roll(cur, 1, 1) | np.roll(cur, -1, 1); dist[nx & ~cur] = it; cur = nx
            gy, gx = np.mgrid[0:m8.shape[0], 0:m8.shape[1]]; dist = dist + 1.6 * np.sin(gx * 0.9 + gy * 0.5 + ph) + 1.2 * np.sin(gy * 1.1 - gx * 0.3 - 2 * ph) - trail[0] * 0.0
            tx, ty = trail / max(abs(trail[0]), abs(trail[1])); base = dist.copy()
            for st in range(1, 3):                                                                                                      # … drawn out behind its motion into tips of flame
                sh = np.roll(base, (int(round(ty * st)), int(round(tx * st))), (0, 1)); pen = st * (0.42 + 0.3 * np.sin((gx * ty - gy * tx) * 1.3 + ph + st * 0.4) ** 2)
                dist = np.minimum(dist, sh + pen)
            band = np.zeros(dist.shape, int)
            pal = np.array([(12, 2, 9), (36, 3, 12), (76, 6, 10), (150, 22, 8), (62, 5, 10)], float)
            back = np.kron(pal[band], np.ones((C8, C8, 1)))[:H, :W]
            back = back * np.clip(1.2 - np.hypot((np.arange(W)[None, :] - W / 2) / W, (np.arange(H)[:, None] - H / 2) / H) * 0.8, 0.5, 1)[..., None]
            NB = 9; yy, xx = np.mgrid[0:H, 0:W]; qx, qy = (xx // 4) * 4 + 2.0, (yy // 4) * 4 + 2.0; hx, hy = cx, cy - span * 0.04
            for j in range(NB):                                                                                                         # beams of red light breaking out of its heart, turning slowly, each of its own length
                a_ = j * math.tau / NB + 0.37 * math.sin(j * 2.3) + (k / frames) * math.tau / NB; Lb = span * (0.75 + 0.45 * math.sin(j * 1.7 + ph))
                al_ = np.cos(a_) * (qx - hx) + np.sin(a_) * (qy - hy); pe = np.abs(-np.sin(a_) * (qx - hx) + np.cos(a_) * (qy - hy))
                on = (al_ > 6) & (al_ < Lb) & (pe < 2 + al_ * (0.028 + 0.012 * math.sin(j * 3.1)))
                back[on] += (np.floor((1 - al_[on] / Lb) * 5) / 5)[:, None] ** 0.8 * np.array((210, 40, 22)) * (0.75 + 0.25 * math.sin(ph * 2 + j))
            for sm in smoke[vi]:                                                                                                        # and red smoke rolling up off it
                life = (k / frames * sm["sp"] + sm["ph"]) % 1.0; sx_ = cx + sm["x"] * span * 0.9 + trail[0] * life * 160; sy_ = cy + sm["y"] * span * 0.5 + trail[1] * life * 220; r_ = sm["r"] * (0.5 + life)
                for q_ in range(3):
                    on = np.hypot(qx - sx_ - (q_ - 1) * r_ * 0.7, qy - sy_ - (q_ % 2) * r_ * 0.5) < r_ * (0.8 - q_ * 0.12); back[on] = back[on] * 0.84 + np.array((120, 12, 18)) * 0.16 * (1 - life) ** 0.7 * 2.0
            fr = int(k / frames * 96)                                                                                                    # (the sprites' own frames, stepped through the loop)
            if not glide:                                                                                                               # the fire it rises from: the dagger's pillars of flame, near and far
                for q, bt in enumerate(sorted(bedt[vi], key=lambda b_: not b_["far"])):
                    sc_ = (0.5 + 1.2 * bt["h"] ** 2) * (0.7 if bt["far"] else 1.0) * (1.6 - 2.2 * abs(bt["x"] * W - cx) / W)
                    stamp(back, SPR["pillar"][(fr // 8 + q) % 6], bt["x"] * W, H + 6, max(0.35, sc_), 0.0, (0.5 if bt["far"] else 0.95), anchor=(0.5, 1.0))
            for q, (sgx, ang0) in enumerate(((-1, 150), (1, 30))):                                                                    # a great crescent of flame behind each wing: the dagger's own stroke
                f7 = (fr // 14 + q * 3) % 7; wx = cx + sgx * span * (0.2 if not glide else 0.24); wy = cy - span * (0.16 if not glide else 0.1)
                stamp(back, SPR["stroke"][f7], wx, wy, span / 420.0, ang0 + (sgx * 20 if glide else 0), 0.5, flip=sgx < 0)
            for q, tg in enumerate(tongues[vi]):                                                                                        # flames rooted on its outline, licking away behind it; long tongues streaming off the wings
                i0 = int(tg["u"] * (len(xs) - 1)); x, y = float(xs[i0]), float(ys[i0])
                while 0 <= int(y) < H and 0 <= int(x) < W and mask[int(y), int(x)]: x += trail[0] * 3; y += trail[1] * 3
                x -= trail[0] * 10; y -= trail[1] * 10
                if q % 2: continue
                if tg["L"] > 100: stamp(back, SPR["lick"][(fr // 8 + q) % 6], x, y, 0.8 + tg["wd"] / 50.0, math.degrees(math.atan2(trail[1], -trail[0])), 0.9, anchor=(0.86, 0.5))
                else: stamp(back, SPR["flame"][(fr // 6 + q) % 8], x, y, 0.8 + tg["wd"] / 30.0, math.degrees(math.atan2(-trail[0], -trail[1])), 0.85, anchor=(0.5, 0.94))
            comp = np.clip(back, 0, 255); comp[mask] = np.clip(im[mask] * 1.22 + 10, 0, 255)
            rim = mask & ~np.roll(mask, 2, 0); comp[rim] = np.clip(comp[rim] * 1.1 + 20, 0, 255)                                         # lit from within: its upper edges burn bright
            for e in embers[vi]:                                                                                                         # embers, large and small, thick about it and thinning away, each with a short tail
                life = (k / frames * e["sp"] + e["ph"]) % 1.0
                if glide: ex = cx + 40 + e["x"] * W * 0.9 + trail[0] * life * 420 + 10 * math.sin(life * 7 + e["ph"] * 9); ey = cy - 30 + trail[1] * life * 420 + e["y"] * 90       # streaming back along its trail,
                else: ex = cx + e["x"] * W * (1.6 + 0.8 * life) + 14 * math.sin(life * 7 + e["ph"] * 9); ey = H * 0.92 - life * H * 0.85                                           # or rising from the bed in a plume
                if not e["front"] and 0 <= int(ey) < H and 0 <= int(ex) < W and mask[int(ey), int(ex)]: continue
                c = heat(0.22 + life * 0.5) * (1 - life) ** 0.9 * (1.25 if e['z'] > 4 else 0.8)
                if life > 0.7 or ex > W - 30 or ex < 20 or ey < 16: continue
                for q in range(2): blk(comp, ex, ey + q * e["z"] * 1.1, e["z"] * (1 - q * 0.3), c * (1 - q * 0.4), add=True)
            frame[:, vi * (W + 12):vi * (W + 12) + W] = np.clip(comp, 0, 255).astype(np.uint8)
        out.append(Image.fromarray(frame))
    out[0].save(path, save_all=True, append_images=out[1:], duration=75, loop=0, optimize=False)
    out[min(2, len(out) - 1)].save(os.path.splitext(path)[0] + "_still.png")

if __name__ == "__main__":
    import sys
    preview(sys.argv[1] if len(sys.argv) > 1 else "phoenix_preview.png"); print(build.cubes, "cubes,", len(BONES), "bones")
    if len(sys.argv) > 2: flight(sys.argv[2], frames=int(sys.argv[3]) if len(sys.argv) > 3 else 12)
