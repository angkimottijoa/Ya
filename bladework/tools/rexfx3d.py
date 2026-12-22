"""What Rex's Masterworks (렉스의 명작) call up: the models of their arts, kind for kind with the great effects of tools/spectacle3d.py and
built with its machinery - and, where an art is the weapon itself grown great, with the very weapon tools/rex3d.py carves.

  the Sea's Trident     tide_crest, tide_shark, tide_trident          the Ice Spear        ice_lance, ice_prison, ice_fall
  the Staff of Judgment star_chain, star_sphere, star_pillar, star_seal   the Hammer of Judgment judge_throw, judge_hammer, judge_quake, judge_bolt
  Nightmare             night_gate, night_eye, night_wraith, night_hands  Leviathan        levi_jaws, leviathan (jointed), abyss_maw
  Balmung               drake_blade, drake_wings, drake_skull, drake_fall

    python3 tools/spectacle3d.py out.png tide_shark ...               (it takes these in as well)
"""
import math
import numpy as np
import dragon3d as D
import spectacle3d as S
import rex3d as W
from dragon3d import chain, rod, bone, frame_of, pitch, yaw, roll, I3, BONES, unit
from spectacle3d import box, disc, hoop, ball, circle, gem, model, up, gone, hold, T, MODELS
from rex3d import ramp5, crystal, blade, spike, shaft, jewel, WEAPONS

X_, Y, Z_ = np.eye(3)
UPR = np.stack([X_, Z_, -Y], axis=1)                                   # (a ring drawn flat, stood up facing the front)
V = lambda *a: np.array(a, float)
lin = lambda a, b: f"math.clamp(({T} - {a:.3f}) / {b - a:.3f}, 0, 1)"
def drop(h, t0, t1): p = lin(t0, t1); return f"{h} * (1 - {p} * {p})"   # (from h blocks' height down to 0, faster and faster)
def show(a, b): return f"({T} > {a:.3f} && {T} < {b:.3f} ? 1 : 0.001)"
S3 = lambda e: [e, e, e]

def great(b, name, s, R=I3, off=(0, 0, 0)):
    """The weapon itself, `s` times its size, turned by R and set at `off` (its grip at the middle, its point along R's y)."""
    k = len(BONES[b]["cubes"]); WEAPONS[name]["fn"](b)
    for q in BONES[b]["cubes"][k:]: q["c"] = R @ (q["c"] * s) + np.asarray(off, float); q["s"] = q["s"] * s; q["F"] = R @ q["F"]
def tinted(mats, col, k):
    """A weapon's materials seen as light: each drawn `k` of the way to `col`, bright as it was."""
    c = V(*(int(col[i:i + 2], 16) for i in (0, 2, 4))); return {n: tuple(tuple(int(v) for v in np.clip(np.array(q) * (1 - k) + c * k * (0.35 + 0.75 * i / 4), 0, 255)) for i, q in enumerate(r)) for n, r in mats.items()}

def shards(mo, n, mats, r0, out, h, t0, t1, seed=1, s=(1.4, 3.4), parent="root", y=3.0, long=1.8):
    """Broken pieces thrown up and out all round."""
    r = np.random.default_rng(seed)
    for k in range(n):
        a = k * 137.5 + r.uniform(-20, 20); u = circle(a); p = u * r0 * r.uniform(0.5, 1.1) + [0, y, 0]; b = bone(f"sh{seed}_{k}", parent, p); w = r.uniform(*s); F = yaw(a) @ pitch(r.uniform(0, 90)) @ roll(30); m = mats[k % len(mats)]
        box(b, p, (w, w * 0.7, w * long), F, m); box(b, p, (w * 0.62, w * 0.9, w * long * 1.35), F, m); q = lin(t0 + 0.02 * (k % 4), t1); o = out * r.uniform(0.6, 1.25); hh = h * r.uniform(0.6, 1.3)
        mo[b] = {"position": [f"{u[0] * o:.1f} * {q}", f"{4 * hh:.0f} * {q} * (1 - {q}) - {y:.0f} * {q}", f"{u[2] * o:.1f} * {q}"], "rotation": [f"{T} * {r.uniform(200, 620):.0f}", f"{T} * {r.uniform(100, 400):.0f}", 0], "scale": f"math.max(0.001, {up(t0, t0 + 0.05)} * {gone(t0 + (t1 - t0) * 0.55, t1)})"}
def fissures(mo, name, n, L, w, mats, t0, t1, seed=2, y=0.5, parent="root"):
    """The ground split from the middle outward, light in the cracks, each crooked and forked."""
    r = np.random.default_rng(seed); b = bone(name, parent, (0, 0, 0))
    for k in range(n):
        a = k * 360 / n + r.uniform(-12, 12); p = circle(a) * 3 + [0, y, 0]; ln = L * r.uniform(0.7, 1.1); m = 6
        for i in range(m):
            f = i / m; d = circle(a + r.uniform(-34, 34)); e = p + d * ln / m; ww = w * (1 - f * 0.85); F = frame_of(d, np.cross(Y, d)); c = (p + e) / 2
            box(b, c - [0, 0.12, 0], (ww * 2.3, 0.5, ln / m * 1.25), F, mats[0]); box(b, c + [0, 0.1, 0], (ww * 1.2, 0.7, ln / m * 1.2), F, mats[1]); box(b, c + [0, 0.3, 0], (ww * 0.45, 0.8, ln / m * 1.15), F, mats[2])
            if i in (2, 3): q = circle(a + (48 if (i + k) % 2 else -48)); box(b, e + q * ln * 0.09, (ww * 0.8, 0.7, ln * 0.18), frame_of(q, np.cross(Y, q)), mats[1])
            p = e
    g = f"math.max(0.001, {up(t0, t0 + 0.22)})"; mo[b] = {"scale": [f"{g} * {show(t0, t1)}", f"math.max(0.01, {gone(t1 - 0.45, t1)})", f"{g} * {show(t0, t1)}"]}; return b
def rays(b, c, n, L, w, mats, tilt=0.35, seed=3, spread=0.5):
    """A burst of light: blades of it standing out all round from `c`."""
    r = np.random.default_rng(seed)
    for k in range(n): a = k * 360 / n + r.uniform(-7, 7); u = circle(a) + Y * (tilt + spread * (k % 3) / 2); ln = L * r.uniform(0.6, 1.1); chain(b, np.asarray(c, float) + unit(u) * 1.5, u, np.cross(u, Y), (w, w * 0.8, w * 0.5, w * 0.2), (w * 0.4, w * 0.35, w * 0.3, 0.5), [ln * 0.3] * 4, 0, 0, mats)

# ================================================================ 바다의 창
SEA = {"abyss": ramp5("04163a", "07224f", "0b3068", "134a8c", "2370b4"), "deep": ramp5("083a78", "0c5098", "146cb8", "2590d6", "4cb4ec"), "sea": ramp5("0f74b4", "1894cc", "2ab6e0", "5cd6f0", "a0f0fb"), "aqua": ramp5("48c6de", "72dcec", "9cecf6", "c4f8fc", "e8ffff"),
       "foam": ramp5("c4e6f2", "dcf2f8", "eefafc", "ffffff", "ffffff"), "white": ramp5("e8f6fa", "f6fcfe", "ffffff", "ffffff", "ffffff"), "hide": ramp5("1a2c48", "24405f", "33587c", "4a769c", "6e9abc"), "belly": ramp5("a8bcc8", "c4d4dc", "dde8ec", "f2f8fa", "ffffff"), "eye": ramp5("4cf0ff", "7ef6ff", "aefaff", "dcfdff", "ffffff"), "maw": ramp5("5a1a2e", "7c2640", "a03a56", "c45a74", "e08a9c")}
SEALIT = ("aqua", "eye", "white")
def fin(b, p, d, L, w, mats, curl=5, sg=1, t=2.0, n=9, wide=Z_):
    """A fin: broad at the root, swept back, drawn out to a point."""
    f = [k / (n - 1) for k in range(n)]; chain(b, p, d, wide, [max(0.5, w * (1 - q) ** 0.72) for q in f], [max(0.5, t * (1 - 0.75 * q)) for q in f], [L / n * 1.28] * n, curl, 0, [mats[min(len(mats) - 1, int(q * len(mats)))] for q in f])
def _curl(b, p0, out, h, w, along, seed=0, n=9, claws=True):
    """One slice of a breaker standing at p0: it climbs, leans out along `out` and curls over, dark at the foot and white at the lip."""
    out = unit(out); prof = D.spline([(0, -3), (h * 0.06, h * 0.3), (h * 0.2, h * 0.66), (h * 0.5, h * 0.94), (h * 0.84, h * 0.94), (h * 1.02, h * 0.74), (h * 0.98, h * 0.56)], n + 1); M = ("abyss", "deep", "deep", "sea", "sea", "aqua", "aqua", "foam", "white")
    for k in range(n):
        p, q = prof[k], prof[k + 1]; d = out * (q[0] - p[0]) + Y * (q[1] - p[1]); c = np.asarray(p0, float) + out * (p[0] + q[0]) / 2 + Y * (p[1] + q[1]) / 2; f = k / (n - 1); l = np.linalg.norm(d); F = frame_of(d, along); t = h * (0.24 - 0.17 * f); m = M[min(8, int(f * 8.9))]
        box(b, c, (w, max(1, t), l * 1.25), F, m)
        for z in (-0.28, 0.22): box(b, c + F[:, 0] * w * z + F[:, 1] * (t * 0.5), (w * 0.12, 0.7, l * 1.2), F, M[min(8, int(f * 8.9) + 2)]); box(b, c + F[:, 0] * w * (z + 0.1) - F[:, 1] * (t * 0.5), (w * 0.12, 0.7, l * 1.2), F, M[min(8, int(f * 8.9) + 2)])
    if claws:
        r = np.random.default_rng(seed); tip = np.asarray(p0, float) + out * prof[-1][0] + Y * prof[-1][1]
        for z in (-0.34, 0, 0.34): L = h * r.uniform(0.2, 0.46); chain(b, tip + unit(along) * w * z + Y * 1.0, -Y + out * r.uniform(-0.1, 0.5), along, (w * 0.26, w * 0.2, w * 0.12, 0.5), (1.6, 1.3, 1.0, 0.5), [L * 0.32] * 4, 0, 26, ("foam", "white", "white", "white"))

@model("tide_crest", 2.6, SEA, lit=SEALIT, pale=("foam",))
def tide_crest():
    """The wave the trident's bearer rides: it parts before them like a ship's bow and rears up in a wing of breakers down either side, highest beside them, foam torn off behind."""
    mo = {}; bone("root", None, (0, 0, 0)); r = np.random.default_rng(3)
    for sg, nm in ((1, "L"), (-1, "R")):
        for i in range(8):
            f = i / 7; p = V(sg * (7 + 19 * f ** 0.8), 0, -30 + 58 * f); out = V(sg * 1.0, 0, 0.35 + 0.2 * f); h = 10 + 25 * math.sin(math.pi * min(1, 0.08 + f * 0.86)) ** 0.9; b = bone(f"cr{nm}{i}", "root", p); along = np.cross(unit(out), Y); _curl(b, p, out, h, 11.5, along, i + 20 * sg + 40)
            t = 0.03 * i; mo[b] = {"scale": [f"math.max(0.001, {up(t, t + 0.25)} * {show(0, 2.5)})", f"math.max(0.01, {up(t, t + 0.3, 0.18)} * (1 + 0.14 * math.sin({T} * 620 - {i * 62})) * {gone(1.95 + 0.04 * i, 2.45)})", f"math.max(0.001, {up(t, t + 0.25)})"], "rotation": [0, 0, f"{-sg * 5} * math.sin({T} * 560 - {i * 70})"]}
        for q in range(9): z = -20 + q * 8; x = sg * (12 + q * 3.2); b = bone(f"sp{nm}{q}", "root", (x, 24, z)); w = r.uniform(1.4, 3.0); box(b, (x, 24, z), (w, w, w * 1.5), yaw(30) @ pitch(40), "white" if q % 3 else "eye"); ph = f"math.mod({T} * 2.1 + {q * 0.37 % 1:.2f}, 1)"; mo[b] = {"position": [f"{sg * 16} * {ph}", f"40 * {ph} * (1 - {ph}) - 14 * {ph}", f"34 * {ph}"], "scale": f"math.max(0.001, (1 - {ph}) * {gone(2.0, 2.4)})"}
    B = bone("bow", "root", (0, 0, -30)); chain(B, (0, 1, -14), (0, 0.75, -1), X_, (15, 12, 7, 2), (5, 4, 3, 1), (11, 10, 9, 7), 0, 16, ("deep", "sea", "aqua", "white")); mo[B] = {"scale": f"math.max(0.001, {up(0, 0.2)} * {gone(2.0, 2.4)})", "rotation": [f"6 * math.sin({T} * 700)", 0, 0]}
    G = bone("wake", "root", (0, 0, 0))
    for k in range(7): z = -22 + 11 * k; w = 12 + 5.6 * k; box(G, (0, 0.6 + 0.05 * k, z), (w, 1.0, 12), I3, "deep" if k % 2 else "sea"); [box(G, (sg * w * 0.46, 1.1, z), (3.4, 1.0, 10), yaw(sg * 18), "foam") for sg in (1, -1)]; box(G, ((-1) ** k * w * 0.18, 1.1, z + 2), (1.8, 0.8, 9), yaw(8 * (-1) ** k), "aqua")
    mo[G] = {"scale": [f"math.max(0.001, {up(0, 0.3)} * {gone(2.0, 2.5)})", 1, f"math.max(0.001, {up(0, 0.3)})"], "position": [0, 0, f"2 * math.sin({T} * 900)"]}
    return mo

@model("tide_shark", 9.0, SEA, lit=("eye", "aqua", "white"), pale=("belly",))
def tide_shark():
    """A shark made of the deep, a collar of living water about it: it swims from the shoulders back, its jaw its own."""
    mo = {}; bone("root", None, (0, 0, 0)); C = V(0, 0, 0); seg = [(-19, 7.2, 5.6), (-13, 9.8, 8.2), (-6, 11.4, 10.2), (1, 11.8, 10.8), (8, 10.6, 9.8), (15, 8.4, 8.0), (22, 6.0, 6.2), (28, 4.0, 4.6), (33, 2.8, 3.6)]
    B0 = bone("fore", "root", C); B1 = bone("mid", B0, (0, 0, 8)); B2 = bone("aft", B1, (0, 0, 21)); B3 = bone("tail", B2, (0, 0, 33)); J = bone("jaw", B0, (0, -2.4, -12))
    for i, (z, w, h) in enumerate(seg):
        b = B0 if z < 8 else B1 if z < 21 else B2; l = 8.6
        box(b, (0, 0, z), (w, h * 0.62, l), I3, "hide"); box(b, (0, h * 0.18, z), (w * 0.76, h * 0.66, l), I3, "hide"); box(b, (0, h * 0.34, z), (w * 0.42, h * 0.5, l), I3, "abyss"); box(b, (0, -h * 0.26, z), (w * 0.84, h * 0.44, l), I3, "belly"); box(b, (0, -h * 0.42, z), (w * 0.5, h * 0.3, l), I3, "belly")
        for sg in (1, -1): box(b, (sg * w * 0.49, -h * 0.02, z), (0.7, 0.8, l), I3, "aqua")
    for y, z, w, h, l, a in ((1.3, -25.5, 6.0, 3.6, 8, 8), (1.4, -31, 4.0, 2.6, 6, 13)): box(B0, (0, y, z), (w, h, l), pitch(a), "hide"); box(B0, (0, y - h * 0.45, z + 0.6), (w * 0.9, 1.0, l), pitch(a), "belly")
    box(B0, (0, -1.6, -23.5), (5.2, 0.8, 11), I3, "maw"); box(J, (0, -5.0, -20), (6.2, 1.8, 12), pitch(4), "belly"); box(J, (0, -4.0, -20), (4.6, 0.8, 11), pitch(4), "maw")
    for sg in (1, -1):
        for k in range(5): z = -28 + 2.7 * k; x = sg * (1.5 + 0.35 * k); spike(B0, (x, -1.6, z), (0, -1, 0.15), 3.2, 1.7, "white", n=2); spike(J, (x + sg * 0.2, -4.2, z + 1.2), (0, 1, 0.1), 2.6, 1.5, "white", n=2)
        box(B0, (sg * 4.0, 2.0, -21), (1.0, 1.7, 2.4), yaw(-sg * 10), "eye"); box(B0, (sg * 4.0, 3.2, -21), (1.6, 0.9, 3.6), yaw(-sg * 10) @ pitch(-12), "abyss")
        for k in range(4): box(B0, (sg * 5.4, 0.2, -9.5 + 2.6 * k), (0.7, 5.6 - 0.5 * k, 0.9), pitch(-14), "maw")
        F = bone(f"fin{'LR'[sg < 0]}", B0, (sg * 5, -2, -2)); fin(F, (sg * 4.2, -2.6, -2), (sg * 1, -0.42, 0.35), 25, 11, ("hide", "hide", "deep", "sea", "aqua"), 5); mo[F] = {"rotation": [0, 0, f"{sg * 9} * math.sin({T} * 380)"]}
        fin(B2, (sg * 2.0, -1.4, 24), (sg * 1, -0.4, 0.6), 10, 5, ("hide", "sea", "aqua"), 5, t=1.2, n=6)
    fin(B0, (0, 4.6, 0), (0, 1, 0.3), 22, 14, ("abyss", "hide", "deep", "sea", "aqua"), 5, t=2.2); fin(B2, (0, 2.4, 24), (0, 1, 0.6), 9, 5, ("hide", "sea", "aqua"), 5, t=1.2, n=6)
    fin(B3, (0, -0.5, 33), (0, 1, 0.55), 27, 8, ("hide", "hide", "deep", "sea", "aqua"), 3, t=1.8); fin(B3, (0, 0.5, 33), (0, -1, 0.6), 18, 7, ("hide", "deep", "sea", "aqua"), 3, t=1.6)
    for q, (z, R, w) in enumerate(((-4, 13, 2.2), (14, 11, 1.8), (30, 8.5, 1.4))):                                   # the water that goes with it: broken hoops, turning
        H = bone(f"hoop{q}", (B0, B1, B2)[q], (0, 0, z)); [hoop(H, (0, 0, z), R + 0.7 * k, w, w * 0.6, ("foam", "aqua", "sea")[k], 7, k * 120 + q * 40, k * 120 + q * 40 + 92, F=UPR, taper=True) for k in range(3)]; mo[H] = {"rotation": [0, 0, f"{T} * {(-1) ** q * (420 + 60 * q)}"]}
    s = f"math.sin({T} * 460{{}})"
    mo[B0] = {"rotation": [0, f"5 * {s.format('')}", 0]}; mo[B1] = {"rotation": [0, f"-11 * {s.format(' - 60')}", 0]}; mo[B2] = {"rotation": [0, f"-17 * {s.format(' - 115')}", 0]}; mo[B3] = {"rotation": [0, f"-26 * {s.format(' - 165')}", 0]}; mo[J] = {"rotation": [f"16 + 13 * math.sin({T} * 330)", 0, 0]}; mo["root"] = {"scale": f"math.max(0.001, {up(0, 0.3, 0.15)})"}
    return mo

@model("tide_trident", 2.5, {**{f"w{k}": v for k, v in ()}, **WEAPONS["trident"]["mats"], "abyss": SEA["abyss"], "deep": SEA["deep"], "aqua": SEA["aqua"], "foam": SEA["foam"], "white": SEA["white"]}, lit=("sea", "pearl", "aqua", "white"), pale=("foam",))
def tide_trident():
    """The trident itself, as tall as a tower, cast down out of the sky: the sea leaps up round it in a crown, ring behind ring runs out, water spirals up its shaft - and all of it falls back."""
    mo = {}; bone("root", None, (0, 0, 0)); t = 0.26; H = 230
    w = bone("spear", "root", (0, 0, 0)); great(w, "trident", 1.75, roll(180), (0, 158, 0)); mo[w] = {"position": [0, f"{drop(H, 0.0, t)} - 210 * (1 - {gone(1.75, 2.35)})", 0], "rotation": [f"math.sin({T} * 3000) * 2.2 * {gone(t, 0.62)} * {show(t, 9)}", f"30 * (1 - {up(0, t)})", 0], "scale": show(0, 2.3)}
    for k in range(3): q = bone(f"tail{k}", w, (0, 200, 0)); hoop(q, (0, 214 + 26 * k, 0), 15 - 3 * k, 3, 2, "aqua", 12); mo[q] = {"scale": f"math.max(0.001, {gone(t, t + 0.12)})"}
    for i in range(14):                                                                     # the crown it throws up: two ranks of jets, each curling over at its head
        a = i * 360 / 14; big = i % 2 == 0; u = circle(a); p = u * (18 if big else 27); b = bone(f"jet{i}", "root", p); L = 74 if big else 42; n = 8; m = ("abyss", "deep", "fin", "sea", "sea", "aqua", "foam", "white")
        chain(b, p - [0, 4, 0], u * 0.34 + Y, np.cross(u, Y), [(9.5 if big else 7.5) * (1 - 0.1 * k) for k in range(n)], [(5.4 if big else 4.2) * (1 - 0.1 * k) for k in range(n)], [L / n * 1.3] * n, 0, 15 if big else 19, m)
        for e in (-1, 1): chain(b, p + np.cross(u, Y) * e * 3.4 + [0, L * 0.34, 0], u * 0.7 + Y + np.cross(u, Y) * e * 0.5, np.cross(u, Y), (3.4, 2.6, 1.6, 0.6), (2, 1.6, 1.1, 0.6), [L * 0.12] * 4, 0, 24, ("sea", "aqua", "foam", "white"))
        s = t + 0.02 + 0.012 * (i * 5 % 7) + (0 if big else 0.07); mo[b] = {"scale": [f"math.max(0.001, {up(s, s + 0.16)} * {gone(1.05, 1.5)})", f"math.max(0.001, {up(s, s + 0.36, 0.12)} * {gone(0.72, 1.45)})", f"math.max(0.001, {up(s, s + 0.16)} * {gone(1.05, 1.5)})"], "rotation": [f"{u[2] * 14:.1f} * {lin(s, 1.4)}", 0, f"{-u[0] * -14:.1f} * {lin(s, 1.4)}"]}
    for j in range(3):                                                                      # rings of surf running out along the ground
        b = bone(f"surf{j}", "root", (0, 0, 0)); [hoop(b, (0, 2.0 - 0.4 * k, 0), 30 - 3.8 * k, 4.6, (4.4, 3.2, 1.8)[k], ("white", "aqua", "deep")[k], 34, phase=5 * k) for k in range(3)]
        for k in range(12): a = k * 30 + 11 * j; u = circle(a); chain(b, u * 30 + [0, 2, 0], u + Y * 0.8, np.cross(u, Y), (4.4, 3, 1.4), (1.8, 1.4, 0.8), (4.6, 4, 3.4), 0, 26, ("aqua", "foam", "white"))
        s = t + 0.02 + 0.16 * j; g = f"math.max(0.001, (0.35 + {2.6 - 0.45 * j:.2f} * {up(s, s + 0.95)}) * {show(s, s + 0.98)})"; mo[b] = {"scale": [g, f"math.max(0.01, 1.7 * {gone(s + 0.2, s + 0.95)})", g], "rotation": [0, f"{T} * {(-1) ** j * 30}", 0]}
    for sg in (0, 1):                                                                       # two currents winding up the shaft
        b = bone(f"wind{sg}", "root", (0, 0, 0)); P = [circle(sg * 180 + k * 26) * (15 - 0.18 * k) + [0, 2 + 3.6 * k, 0] for k in range(34)]; rod(b, P, 34, (5.4, 1.2), (3.0, 1.0), (0, 1, 0), ("deep",) * 6 + ("fin",) * 8 + ("sea",) * 8 + ("aqua",) * 8 + ("white",) * 4, 0.35)
        mo[b] = {"rotation": [0, f"-{T} * 420", 0], "scale": [f"math.max(0.001, {up(t + 0.1, t + 0.3)} * {gone(1.5, 1.95)})", f"math.max(0.001, {up(t + 0.1, t + 0.7)})", f"math.max(0.001, {up(t + 0.1, t + 0.3)} * {gone(1.5, 1.95)})"]}
    shards(mo, 26, ("white", "aqua", "foam", "sea"), 16, 76, 62, t, 1.25, 5, (1.8, 4.2), long=1.3)
    return mo

# ================================================================ 얼음의 창
ICE = {**W.ICE, "ink": ramp5("081a48", "0d2662", "15357e", "20509e", "3672c0"), "snow": ramp5("d8eef8", "ecf8fd", "ffffff", "ffffff", "ffffff"), "core": ramp5("a0f0ff", "c4f8ff", "e4fdff", "ffffff", "ffffff")}
ICELIT = ("frost", "clear", "core", "snow")
@model("ice_lance", 7.0, ICE, lit=ICELIT)
def ice_lance():
    """A spear of ice with nobody's hand on it: it points the way it looks, frost turning about it."""
    mo = {}; bone("root", None, (0, 0, 0)); s = bone("spin", "root", (0, 0, 0)); F = pitch(90) if 0 else None
    crystal(s, (0, 0, -2), -Z_, 30, 7.6, ("ice", "clear", "frost"), X_, 8); crystal(s, (0, 0, 0), Z_, 22, 3.6, ("deep", "ice", "clear"), X_, 6)
    for k in range(3): u = roll(k * 120 + 90)[:, 0]; crystal(s, u * 2.4 + V(0, 0, 0), u * 0.55 - Z_, 14, 3.4, ("deep", "ice", "frost"), np.cross(u, Z_), 4); crystal(s, u * 2.2 + V(0, 0, 3), u * 0.9 + Z_ * 0.5, 7, 2.4, ("ice", "clear", "frost"), np.cross(u, Z_), 3)
    R = bone("ring", "root", (0, 0, 2)); hoop(R, (0, 0, 2), 10, 1.0, 1.0, "frost", 18, F=UPR)
    for k in range(6): u = roll(k * 60)[:, 0]; crystal(R, V(0, 0, 2) + u * 9.6, u, 5.4, 2.2, ("ice", "clear", "frost"), Z_, 3); box(R, V(0, 0, 2) + u * 6.4, (0.9, 0.9, 6), frame_of(u, Z_), "clear")
    mo[s] = {"rotation": [0, 0, f"{T} * 160"]}; mo[R] = {"rotation": [0, 0, f"-{T} * 210"], "scale": f"1 + 0.08 * math.sin({T} * 500)"}; mo["root"] = {"scale": f"math.max(0.001, {up(0, 0.28, 0.25)})"}
    return mo

@model("ice_prison", 3.7, ICE, lit=ICELIT)
def ice_prison():
    """A gaol of ice: great crystals burst up in a ring and lean together till their heads cross, lesser ones closing the gaps, frost-flowers over the floor. It holds; it cracks; it flies to pieces."""
    mo = {}; bone("root", None, (0, 0, 0)); r = np.random.default_rng(8); e = 3.05
    for i in range(16):
        big = i % 2 == 0; a = i * 22.5; u = circle(a); p = u * (37 if big else 42); b = bone(f"bar{i}", "root", p); L = (86 if i % 4 == 0 else 74) if big else r.uniform(28, 42); lean = -0.45 if big else 0.18; side = np.cross(u, Y) * (0.16 if big else r.uniform(-0.2, 0.2))
        crystal(b, p - [0, 5, 0], u * lean + Y + side, L, 10.5 if big else 8.5, ("deep", "ice", "frost") if i % 4 else ("ice", "clear", "frost"), np.cross(u, Y), 9 if big else 5)
        crystal(b, p + u * 3 - [0, 3, 0], u * 0.7 + Y, 15, 6.5, ("ink", "ice", "frost"), np.cross(u, Y), 4); crystal(b, p - u * 3 + np.cross(u, Y) * 5 - [0, 3, 0], -u * 0.1 + Y + np.cross(u, Y) * 0.4, 20, 5.6, ("ice", "clear", "frost"), np.cross(u, Y), 4)
        s = 0.02 * (i * 3 % 8) + (0 if big else 0.14); z = lin(e + 0.01 * (i % 4), e + 0.6)
        mo[b] = {"position": [f"{u[0] * 62:.1f} * {z}", f"-{L + 10:.0f} * (1 - {up(s, s + 0.2, 0.12)}) + 90 * {z} * (1 - 1.5 * {z})", f"{u[2] * 62:.1f} * {z}"], "rotation": [f"{u[2] * 17:.1f} * (1 - {up(s + 0.05, s + 0.34)}) + {u[2] * 120:.0f} * {z} + math.sin({T} * 3100) * 1.5 * {show(2.7, e)}", 0, f"{u[0] * 17:.1f} * (1 - {up(s + 0.05, s + 0.34)}) + {u[0] * 120:.0f} * {z}"], "scale": f"math.max(0.001, {up(s, s + 0.05)} * (1 - {z} * {z}))"}
    G = bone("floor", "root", (0, 0, 0))
    for k in range(6):
        u = circle(k * 60 + 15); s_ = np.cross(u, Y); box(G, u * 24 + [0, 0.7, 0], (3.0, 1.2, 46), frame_of(u, s_), "frost"); box(G, u * 24 + [0, 0.45, 0], (6.4, 0.9, 42), frame_of(u, s_), "ice")
        for q, l in ((14, 13), (25, 16), (36, 11)): [box(G, u * q + unit(u + s_ * sg * 1.1) * l / 2 + [0, 0.8, 0], (2.0, 1.0, l), frame_of(u + s_ * sg * 1.1, Y), "clear") for sg in (1, -1)]
    hoop(G, (0, 0.6, 0), 46, 3.2, 1.0, "clear", 36); hoop(G, (0, 0.5, 0), 50, 2.6, 0.9, "ice", 36); g = f"math.max(0.001, {up(0, 0.35)})"; mo[G] = {"scale": [g, f"math.max(0.01, {gone(3.2, 3.65)})", g], "rotation": [0, f"12 * {up(0, 0.6)}", 0]}
    for k in range(18): a = k * 137.5; h = 8 + (k * 11 % 62); p = circle(a) * (14 + k % 5 * 5) + [0, h, 0]; b = bone(f"snow{k}", "root", p); gem(b, p, 2.2 + k % 3 * 0.6, "snow" if k % 2 else "core"); mo[b] = {"position": [f"5 * math.sin({T} * 90 + {k * 50})", f"-7 * {T}", f"5 * math.cos({T} * 90 + {k * 50})"], "rotation": [0, f"{T} * 120", 0], "scale": f"math.max(0.001, {up(0.3 + 0.03 * k, 0.6 + 0.03 * k)} * (0.7 + 0.3 * math.sin({T} * 500 + {k * 70})) * {gone(3.0, 3.4)})"}
    shards(mo, 24, ("frost", "clear", "ice", "core"), 30, 78, 52, e, 3.68, 6, (2.4, 5.4), y=26)
    return mo

@model("ice_fall", 2.6, ICE, lit=ICELIT)
def ice_fall():
    """The Ice Spear grown to a glacier's tooth, dropped point first: it stands in the ground, and the cold runs out from it in ranks of crystal, nearest first, till everything goes to snow."""
    mo = {}; bone("root", None, (0, 0, 0)); t = 0.27; w = bone("spear", "root", (0, 0, 0)); D_ = -Y
    crystal(w, (0, 150, 0), -Y, 156, 34, ("ice", "clear", "frost"), X_, 13); crystal(w, (0, 150, 0), Y, 42, 15, ("deep", "ice", "frost"), X_, 6)
    for k in range(6): u = circle(k * 60); crystal(w, u * 8 + [0, 146, 0], u * 0.62 - Y, 74 if k % 2 else 52, 14 if k % 2 else 11, ("deep", "ice", "frost"), np.cross(u, Y), 7); crystal(w, u * 7 + [0, 150, 0], u * 0.9 + Y * 0.55, 30, 9, ("ice", "clear", "frost"), np.cross(u, Y), 4)
    z = lin(1.8, 2.08); mo[w] = {"position": [0, f"{drop(240, 0, t)} + 20 * {z}", 0], "rotation": [f"math.sin({T} * 3000) * 1.8 * {gone(t, 0.6)} * {show(t, 9)}", f"60 * (1 - {up(0, t)})", 0], "scale": [f"math.max(0.001, 1 - {z})", f"math.max(0.001, 1 - {z} * {z})", f"math.max(0.001, 1 - {z})"]}
    H = bone("halo", w, (0, 150, 0)); hoop(H, (0, 150, 0), 38, 2.6, 2.6, "frost", 30)
    for k in range(6): u = circle(k * 60); box(H, u * 27 + [0, 150, 0], (2.4, 2.4, 24), frame_of(u, Y), "clear"); crystal(H, u * 37 + [0, 150, 0], u, 17, 6.5, ("ice", "clear", "frost"), Y, 4); [box(H, u * 27 + unit(u + np.cross(u, Y) * sg) * 6 + [0, 150, 0], (1.8, 1.8, 12), frame_of(u + np.cross(u, Y) * sg, Y), "frost") for sg in (1, -1)]
    mo[H] = {"rotation": [0, f"{T} * 140", 0]}
    r = np.random.default_rng(12)
    for j, (R, n, L, ww) in enumerate(((26, 7, 36, 11), (44, 10, 32, 10), (64, 13, 26, 8.6))):                          # ranks of crystal, each a little later, leaning out
        for i in range(n):
            a = i * 360 / n + 13 * j + r.uniform(-7, 7); u = circle(a); p = u * R * r.uniform(0.92, 1.08); b = bone(f"rank{j}_{i}", "root", p); l = L * r.uniform(0.75, 1.3); crystal(b, p - [0, 4, 0], u * 0.55 + Y + np.cross(u, Y) * r.uniform(-0.2, 0.2), l, ww, ("deep", "ice", "frost") if i % 3 else ("ice", "clear", "frost"), np.cross(u, Y), 6); crystal(b, p + np.cross(u, Y) * 5 - [0, 3, 0], u * 0.9 + Y * 0.9 + np.cross(u, Y) * 0.5, l * 0.5, ww * 0.6, ("ink", "ice", "frost"), np.cross(u, Y), 4)
            s = t + 0.03 + 0.1 * j + 0.008 * (i * 5 % 7); mo[b] = {"position": [0, f"-{l + 8:.0f} * (1 - {up(s, s + 0.13, 0.2)}) - {l + 8:.0f} * (1 - {gone(1.75 + 0.05 * j, 2.4)})", 0], "scale": show(s, 2.4)}
    G = bone("rime", "root", (0, 0, 0)); [hoop(G, (0, 0.5 + 0.1 * k, 0), 74 - 11 * k, 7 - 0.5 * k, 0.9, ("ice", "clear", "frost", "clear", "ice")[k], 40, phase=4 * k) for k in range(5)]; g = f"math.max(0.001, {up(t, t + 0.4)})"; mo[G] = {"scale": [g, f"math.max(0.01, {gone(1.9, 2.5)})", g]}
    shards(mo, 24, ("frost", "clear", "snow", "ice"), 20, 84, 60, t, 1.3, 7, (2.0, 5.0)); shards(mo, 14, ("snow", "core"), 18, 50, 50, 1.8, 2.58, 9, (2.4, 5.6), y=90)
    return mo

# ================================================================ 심판의 지팡이
ST = {**WEAPONS["judgment_staff"]["mats"], "deep": ramp5("1c0f4e", "2a1770", "3d2496", "5a3cc0", "8262e0"), "pale": ramp5("c8b8ff", "dcd0ff", "eee8ff", "fbf9ff", "ffffff"), "azure": ramp5("5c7cff", "7e9aff", "a4baff", "ccd8ff", "f0f4ff")}
STL = ("violet", "star", "sun", "pale", "azure")
def _star(b, c, r, mats=("star", "violet"), F=I3, n=4):
    """A star with long points in a plane (F's x and z) and short ones through it."""
    c = np.asarray(c, float)
    for k in range(n): u = F @ circle(k * 360 / n); spike(b, c, u, r, r * 0.3, (mats[0], mats[0], mats[1]), n=3, wide=np.cross(u, F[:, 1]), t=0.55); v = F @ circle((k + 0.5) * 360 / n); spike(b, c, v, r * 0.46, r * 0.22, (mats[0], mats[1]), n=2, wide=np.cross(v, F[:, 1]), t=0.55)
    ball(b, c, r * 0.2, mats[0], 4, 5)
def _link(b, c, d, wide, s, mat):
    """A link of chain, long the way `d`."""
    F = frame_of(d, wide)
    for sg in (1, -1): box(b, c + F[:, 0] * sg * s * 0.34, (s * 0.2, s * 0.22, s * 1.0), F, mat); box(b, c + F[:, 2] * sg * s * 0.52, (s * 0.72, s * 0.22, s * 0.2), F, mat)

@model("star_chain", 2.6, ST, lit=STL)
def star_chain():
    """Chains of light out of a seal on the ground: they leap up, cross about whoever stands there, draw tight, a star for the lock; and at the end the lock bursts and every link flies."""
    mo = {}; bone("root", None, (0, 0, 0)); G = bone("seal", "root", (0, 0, 0)); e = 2.0
    hoop(G, (0, 0.6, 0), 21, 1.8, 1.0, "sun", 30); hoop(G, (0, 0.5, 0), 17.6, 0.9, 0.9, "violet", 28); hoop(G, (0, 0.5, 0), 24, 0.9, 0.9, "gold", 30)
    P = [circle(k * 90 + 45) * 17.6 for k in range(4)]; [box(G, (P[k] + P[(k + 1) % 4]) / 2 + [0, 0.7, 0], (1.4, 0.9, 25), frame_of(P[(k + 1) % 4] - P[k], Y), "star") for k in range(4)]; Q = [circle(k * 90) * 17.6 for k in range(4)]; [box(G, (Q[k] + Q[(k + 1) % 4]) / 2 + [0, 0.6, 0], (1.1, 0.8, 25), frame_of(Q[(k + 1) % 4] - Q[k], Y), "violet") for k in range(4)]
    for k in range(8): _star(G, circle(k * 45) * 21 + [0, 1.4, 0], 4.0 if k % 2 else 5.4, ("sun", "gold"))
    g = f"math.max(0.001, {up(0, 0.3, 0.1)} * {gone(2.15, 2.5)})"; mo[G] = {"scale": [g, 1, g], "rotation": [0, f"{T} * 50", 0]}
    L_ = 0
    for i in range(4):
        a = i * 90 + 45; p0 = circle(a) * 21; pts = D.spline([p0, circle(a + 40) * 17 + V(0, 13, 0), circle(a + 105) * 10.5 + V(0, 22 + 3 * i, 0), circle(a + 185) * 10 + V(0, 27 + 2 * i, 0), circle(a + 255) * 9.4 + V(0, 33 - 3 * i, 0), V(0, 27, 0) + circle(a + 300) * 8.5], 16)
        for k in range(15):
            c = (pts[k] + pts[k + 1]) / 2; d = pts[k + 1] - pts[k]; b = bone(f"ln{i}_{k}", "root", c); o = unit(c * [1, 0, 1] + 1e-6); wide = np.cross(unit(d), o) if k % 2 else o; _link(b, c, d, wide, np.linalg.norm(d) * 1.12, ("star", "gold")[k % 2]); s = 0.12 + 0.022 * k; z = lin(e, 2.55)
            mo[b] = {"position": [f"{c[0] * 0.35:.1f} * (1 - {up(0.5, 0.66, 0.2)}) + {o[0] * 44:.0f} * {z}", f"{26 + 5 * (k % 4)} * {z} * (1 - {z}) * 3", f"{c[2] * 0.35:.1f} * (1 - {up(0.5, 0.66, 0.2)}) + {o[2] * 44:.0f} * {z}"], "rotation": [f"{z} * {300 + 40 * k}", f"{z} * 260", 0], "scale": f"math.max(0.001, {up(s, s + 0.06, 0.3)} * (1 - {z} * {z}))"}
    K = bone("lock", "root", (0, 27, -11.5)); _star(K, (0, 27, -11.5), 12, ("star", "violet"), UPR); hoop(K, (0, 27, -11.5), 6.6, 1.6, 1.6, "gold", 18, F=UPR); mo[K] = {"scale": f"math.max(0.001, {up(0.5, 0.7, 0.5)} * (1 + 0.12 * math.sin({T} * 700)) * (1 + 1.6 * {lin(1.95, 2.08)}) * {gone(2.0, 2.2)})", "rotation": [0, 0, f"{T} * 60"]}
    shards(mo, 14, ("star", "sun", "violet"), 9, 46, 36, e, 2.58, 4, (1.4, 3.0), y=26)
    return mo

@model("star_sphere", 11.0, ST, lit=STL)
def star_sphere():
    """The sphere from the staff's head, let off it: rings within rings, each turning its own way, signs of the sky set round the greatest, a star alight at the heart."""
    mo = {}; bone("root", None, (0, 0, 0)); C = V(0, 0, 0)
    for i, (R, w, m, tilt, sp) in enumerate(((23, 2.6, "gold", (74, 0, 0), 60), (18.4, 2.0, "ivory", (20, 0, 52), -96), (14.4, 1.7, "gold", (-38, 0, 24), 140))):
        o = bone(f"tilt{i}", "root", C, tilt); b = bone(f"ring{i}", o, C); hoop(b, C, R, w, w * 0.8, m, 30); hoop(b, C, R - w * 0.62, 0.8, w * 1.0, "sun" if i != 1 else "violet", 30)
        for k in range((12, 8, 6)[i]): u = circle(k * 360 / (12, 8, 6)[i]); box(b, u * R, (w * 1.5, w * 1.25, w * 1.3), frame_of(np.cross(u, Y), u), "night" if k % 3 else "sun"); box(b, u * (R + w * 0.8), (w * 0.8, w * 0.7, w * 0.7), frame_of(np.cross(u, Y), u) @ roll(45), "violet" if k % 3 else "star")
        mo[b] = {"rotation": [0, f"{T} * {sp}", 0]}
        q = circle(40 + 90 * i) * R; ball(b, q, (3.4, 2.7, 2.1)[i], (("sun", "gold", "sun"), ("azure", "pale", "azure"), ("violet", "star", "violet"))[i], 5, 5)
    H = bone("heart", "root", C); [spike(H, C, d, 10.5, 3.6, ("star", "star", "violet"), n=4, wide=X_ if abs(d[0]) < 0.5 else Y, t=1.0) for d in (X_, -X_, Y, -Y, Z_, -Z_)]; [spike(H, C, unit(V(a, b_, c)), 6.4, 2.6, ("star", "violet"), n=3, t=1.0) for a in (1, -1) for b_ in (1, -1) for c in (1, -1)]; ball(H, C, 4.0, "star", 5, 7); mo[H] = {"rotation": [f"{T} * 70", f"{T} * 110", 0], "scale": f"1 + 0.12 * math.sin({T} * 420)"}
    for k in range(10): p = circle(k * 36) * (28 + k % 3 * 2.4) + [0, 5 * math.sin(k * 2.3), 0]; w_ = bone(f"way{k}", "root", C); b = bone(f"mote{k}", w_, p); gem(b, p, 1.8 + k % 3 * 0.7, ("star", "sun", "pale")[k % 3]); mo[w_] = {"rotation": [f"10 * math.sin({T} * 60 + {k * 40})", f"-{T} * {50 + 6 * k}", 0]}; mo[b] = {"scale": f"0.7 + 0.4 * math.sin({T} * 380 + {k * 77})"}
    mo["root"] = {"scale": f"math.max(0.001, {up(0, 0.5, 0.2)})", "position": [0, f"2 * math.sin({T} * 120)", 0]}
    return mo

@model("star_pillar", 1.5, ST, lit=STL)
def star_pillar():
    """A pillar of judgment: a line of light first, thin as a thread; then the whole weight of it, white within and violet without, rings dropping down it; it narrows to a thread again and is gone."""
    mo = {}; bone("root", None, (0, 0, 0)); H = 250; t = 0.16
    th = bone("thread", "root", (0, 0, 0)); box(th, (0, H / 2, 0), (1.6, H, 1.6), yaw(45), "star"); mo[th] = {"scale": [f"{show(0, 1.4)} * (1 + 2 * {gone(1.0, 1.4)})", f"math.max(0.001, {up(0, 0.1)})", f"{show(0, 1.4)} * (1 + 2 * {gone(1.0, 1.4)})"]}
    b = bone("core", "root", (0, 0, 0)); [shaft(b, 0, H, 4.6, "star", 5)]; mo[b] = {"scale": [f"math.max(0.001, {up(t, t + 0.08, 0.5)} * (1 + 0.1 * math.sin({T} * 2400)) * {gone(0.62, 1.15)})", show(t, 1.15), f"math.max(0.001, {up(t, t + 0.08, 0.5)} * (1 + 0.1 * math.sin({T} * 2400)) * {gone(0.62, 1.15)})"]}
    c = bone("shell", "root", (0, 0, 0)); r = np.random.default_rng(4)
    for k in range(14): u = circle(k * 360 / 14); y0 = r.uniform(0, 30); L = r.uniform(110, 215); box(c, u * (9.6 + k % 3 * 1.6) + [0, y0 + L / 2, 0], (2.6 if k % 2 else 1.5, L, 0.9), frame_of(np.cross(Y, u), Y) @ yaw(0) if 0 else np.stack([np.cross(Y, u), Y, u], axis=1), ("violet", "pale", "azure", "sun")[k % 4])
    mo[c] = {"rotation": [0, f"{T} * 260", 0], "scale": [f"math.max(0.001, {up(t, t + 0.14, 0.3)} * {gone(0.5, 1.0)})", f"math.max(0.001, {up(t, t + 0.1)})", f"math.max(0.001, {up(t, t + 0.14, 0.3)} * {gone(0.5, 1.0)})"]}
    for j in range(5): q = bone(f"fall{j}", "root", (0, 0, 0)); hoop(q, (0, 0, 0), 17 - 1.2 * j, 2.4, 2.0, ("gold", "sun")[j % 2], 20); [_star(q, circle(k * 90 + 20 * j) * (17 - 1.2 * j), 4.6, ("sun", "gold")) for k in range(4)]; s = t + 0.06 * j; mo[q] = {"position": [0, f"{drop(190 - 14 * j, s, s + 0.36)} + {2 + 3 * j}", 0], "rotation": [0, f"{T} * {(-1) ** j * 300}", 0], "scale": f"math.max(0.001, {up(s, s + 0.08)} * (1 + 0.9 * {lin(s + 0.36, s + 0.6)}) * {gone(s + 0.38, s + 0.66)})"}
    G = bone("ground", "root", (0, 0, 0)); rays(G, (0, 1.4, 0), 14, 42, 5.2, ("star", "pale", "violet", "violet"), 0.08, 6, 0.24); ball(G, (0, 2, 0), 9, "star", 6, 6); mo[G] = {"scale": f"math.max(0.001, {up(t, t + 0.1, 0.3)} * {gone(0.42, 0.95)})", "rotation": [0, f"{T} * 40", 0]}
    fissures(mo, "burn", 7, 34, 2.4, ("deep", "violet", "star"), t, 1.48, 5); shards(mo, 12, ("star", "violet", "sun"), 8, 48, 50, t, 1.1, 8, (1.6, 3.4))
    return mo

@model("star_seal", 4.2, ST, lit=STL)
def star_seal():
    """Judgment by the seven stars: a wheel of light laid on the ground, seven stars kindling over it one after another, a line drawn from each to the next as it wakes; the figure closed, all of it burns."""
    mo = {}; bone("root", None, (0, 0, 0)); G = bone("wheel", "root", (0, 0, 0)); R = 80.0
    for r_, w, m in ((R, 3.0, "gold"), (R - 5.4, 1.2, "sun"), (R * 0.62, 1.8, "violet"), (R * 0.3, 1.6, "gold")): hoop(G, (0, 0.6, 0), r_, w, 1.0, m, 48)
    st = [circle(k * 360 / 7 - 90) * R * 0.86 for k in range(7)]
    for k in range(7): d = st[(k + 3) % 7] - st[k]; box(G, (st[k] + st[(k + 3) % 7]) / 2 + [0, 0.8, 0], (1.7, 0.9, np.linalg.norm(d)), frame_of(d, Y), "violet"); u = circle(k * 360 / 7 - 90); [box(G, u * (R - 9 - 2.4 * q) + [0, 0.7, 0], (6.4 - 2 * q, 0.9, 1.2), np.stack([np.cross(Y, u), Y, u], axis=1), "sun") for q in range(3)]
    for k in range(28): u = circle(k * 360 / 28); box(G, u * (R + 4.4) + [0, 0.6, 0], (1.5, 0.9, 4.6 if k % 4 else 9), np.stack([np.cross(Y, u), Y, u], axis=1), "gold" if k % 2 else "sun")
    g = f"math.max(0.001, {up(0, 0.6, 0.05)})"; mo[G] = {"scale": [f"{g} * {show(0, 4.1)}", f"math.max(0.01, {gone(3.5, 4.1)})", f"{g} * {show(0, 4.1)}"], "rotation": [0, f"-{T} * 16", 0]}
    HT = [(58, 78, 12), (38, 92, -30), (8, 84, -54), (-18, 96, -30), (-28, 80, 8), (-62, 88, 22), (-40, 72, 52)]      # (the seven: a dipper)
    for k, h in enumerate(HT):
        p = V(*h); b = bone(f"star{k}", "root", p); _star(b, p, 15 if k in (0, 3) else 12, ("star", "azure" if k % 2 else "violet"), UPR @ yaw(20 * k)); _star(b, p, 9, ("star", "violet"), I3); hoop(b, p, 7.4, 0.9, 0.9, "sun", 14, F=UPR); s = 0.25 + 0.13 * k; mo[b] = {"scale": f"math.max(0.001, {up(s, s + 0.16, 0.8)} * (1 + 0.14 * math.sin({T} * 460 + {k * 60}) + 0.8 * {lin(1.3, 1.42)} * {gone(1.42, 1.75)}) * {gone(3.3, 3.9)})", "rotation": [0, 0, f"{T} * {30 if k % 2 else -30}"]}
        if k < 6: q = V(*HT[k + 1]); d = q - p; n = bone(f"line{k}", "root", p); L = np.linalg.norm(d); box(n, (p + q) / 2, (1.5, 1.5, L), frame_of(d, X_), "pale"); box(n, (p + q) / 2, (0.8, 3.0, L * 0.96), frame_of(d, X_), "violet"); s2 = s + 0.1; mo[n] = {"scale": f"math.max(0.001, {up(s2, s2 + 0.14)} * {gone(3.4, 3.8)})"}
    for k in range(20): p = circle(k * 137.5) * (18 + 3 * k) + [0, 3, 0]; b = bone(f"mote{k}", "root", p); gem(b, p, 1.6 + k % 3 * 0.7, ("star", "sun", "pale")[k % 3]); ph = f"math.mod({T} * 0.45 + {k * 0.37 % 1:.2f}, 1)"; mo[b] = {"position": [0, f"76 * {ph}", 0], "scale": f"math.max(0.001, math.sin(180 * {ph}) * {up(0.3, 0.9)} * {gone(3.2, 3.8)})", "rotation": [0, f"{T} * 100", 0]}
    return mo

# ================================================================ 심판의 망치
JM = tinted(WEAPONS["judgment_hammer"]["mats"], "ffd873", 0.22); JD = {**JM, "white": ramp5("fff2c0", "fff9e0", "ffffff", "ffffff", "ffffff"), "amber": ramp5("b0580a", "d97a12", "f8a024", "ffc454", "ffe8a0"), "stone": ramp5("2a2622", "3c3630", "544c42", "70665a", "948878"), "char": ramp5("100c0a", "1a1410", "28201a", "3a3026", "54483a")}
JDL = ("sun", "white", "amber")
@model("judge_throw", 7.0, JD, lit=JDL)
def judge_throw():
    """The hammer, thrown: over and over in the air, a wheel of gold light torn out behind its two ends."""
    mo = {}; bone("root", None, (0, 0, 0)); b = bone("spin", "root", (0, 0, 0)); great(b, "judgment_hammer", 0.56, yaw(90), (0, -12, 0)); mo[b] = {"rotation": [f"-{T} * 1080", 0, 0]}
    F = np.stack([Y, X_, -Z_], axis=1); A = bone("arcs", "root", (0, 0, 0))
    for j, (R, w, m) in enumerate(((36, 3.4, "sun"), (32, 2.4, "white"), (39.5, 1.6, "amber"), (24, 1.8, "amber"))): [hoop(A, (0, 0, 0), R, w, 1.0, m, 14, q * 180 + 9 * j, q * 180 + 9 * j + 128 - 14 * j, F=F, taper=True) for q in (0, 1)]
    mo[A] = {"rotation": [f"-{T} * 1080 + 40", 0, 0], "scale": f"1 + 0.05 * math.sin({T} * 1900)"}
    for k in range(5): z = bone(f"zap{k}", "root", (0, 0, 0)); a = k * 72; p = V(0, 0, 0) + F @ circle(a) * 16; [box(z, p + F @ circle(a) * (5 * i) + V((-1) ** i * 2.4, 0, 0), (1.5, 1.5, 7.4), frame_of(F @ circle(a) * 5 + V((-1) ** i * -4.8, 0, 0), X_), "white") for i in range(5)]; mo[z] = {"scale": f"math.sin({T} * {1500 + 170 * k} + {k * 80}) > 0.35 ? 1 : 0.001", "rotation": [f"{T} * 700", 0, 0]}
    return mo

@model("judge_hammer", 2.3, JD, lit=JDL)
def judge_hammer():
    """The hammer of the heavens: it hangs a moment over them, drawn back, vast; then comes over and down on what stands before them, and rises away as light."""
    mo = {}; bone("root", None, (0, 0, 0)); s = 1.95; t0, t1 = 0.36, 0.58; piv = V(0, 26, 22); w = bone("swing", "root", piv); great(w, "judgment_hammer", s, yaw(90), piv + V(0, 32 * s * 0.6, 0))
    p = lin(t0, t1); q = f"({p} * {p})"; mo[w] = {"rotation": [f"-44 + 7 * {lin(0.0, t0)} * -1 + 146 * {q} - 5 * math.sin(180 * {lin(t1, t1 + 0.22)})", 0, 0], "position": [0, f"34 * (1 - {q}) + 130 * {lin(1.35, 2.2)} * {lin(1.35, 2.2)}", 0], "scale": f"math.max(0.001, {up(0, 0.2, 0.1)} * {gone(1.45, 2.2)})"}
    mo[w]["rotation"][0] = f"-51 + 143 * {q} - 6 * {lin(0.0, t0)} * (1 - {q}) - 5 * math.sin(180 * {lin(t1, t1 + 0.22)})"
    Z0 = -148 * s * 0.42; F = np.stack([-Z_, X_, Y], axis=1) if 0 else np.stack([Z_, X_, Y], axis=1)
    A = bone("sweep", "root", piv)                                                                     # the arc its head leaves in the air
    for j, (R, wd, m) in enumerate(((118, 9, "sun"), (109, 6, "white"), (126, 5, "amber"), (99, 3.4, "amber"))): hoop(A, piv, R, wd, 1.6, m, 22, 178 - 5 * j, 62, F=F, taper=True)
    mo[A] = {"scale": f"math.max(0.001, {show(t0 + 0.1, 1.05)} * {gone(t1 + 0.1, 1.05)})", "rotation": [f"14 * {lin(t1, 1.1)}", 0, 0]}
    H = bone("hit", "root", (0, 0, -112)); c = V(0, 2, -112); rays(H, c, 16, 62, 7, ("white", "sun", "sun", "amber"), 0.1, 9, 0.5); ball(H, c, 13, "white", 6, 6); mo[H] = {"scale": f"math.max(0.001, {up(t1 - 0.02, t1 + 0.1, 0.35)} * {gone(t1 + 0.16, t1 + 0.55)})"}
    C_ = bone("halo", "root", (0, 150, 24)); hoop(C_, (0, 150, 24), 44, 3.4, 2.4, "sun", 34, F=UPR); hoop(C_, (0, 150, 24), 37, 1.6, 2.0, "amber", 32, F=UPR); [spike(C_, V(0, 150, 24) + UPR @ circle(k * 22.5) * 46, UPR @ circle(k * 22.5), 24 if k % 2 else 14, 5, ("sun", "sun", "white"), n=4, wide=np.cross(UPR @ circle(k * 22.5), Z_)) for k in range(16)]; mo[C_] = {"scale": f"math.max(0.001, {up(0, 0.3, 0.1)} * {gone(0.7, 1.25)})", "rotation": [0, 0, f"{T} * 70"]}
    return mo

@model("judge_quake", 1.7, JD, lit=JDL)
def judge_quake():
    """The ground under the hammer: broken into slabs that heave up and tip outward, gold light standing out of every crack between them, blades of it flung up in a crown."""
    mo = {}; bone("root", None, (0, 0, 0)); r = np.random.default_rng(23); fissures(mo, "crack", 9, 74, 4.6, ("char", "amber", "white"), 0.0, 1.66, 11)
    for j, (R, n, s) in enumerate(((17, 6, 13), (35, 10, 14), (55, 14, 13))):
        for i in range(n):
            a = i * 360 / n + 17 * j; u = circle(a); p = u * R; b = bone(f"slab{j}_{i}", "root", p); w = s * r.uniform(0.8, 1.2); F = yaw(-a + r.uniform(-14, 14)); box(b, p + [0, -1.0, 0], (w, 5.0, w * 1.05), F, "stone"); box(b, p + [0, 1.4, 0], (w * 0.84, 1.6, w * 0.9), F, "stone"); box(b, p + [0, -3.8, 0], (w * 0.7, 4, w * 0.75), F, "char"); box(b, p + [0, 1.5, 0] - u * w * 0.46, (1.6, 2.0, w * 0.7), F, "sun")
            t = 0.02 + 0.09 * j; hh = (13, 17, 11)[j]; z = f"math.sin(180 * {lin(t, t + 0.42)})"; tl = 33 - 5 * j; mo[b] = {"position": [f"{u[0] * 5:.1f} * {up(t, t + 0.3)}", f"{hh} * {z} - 9 * (1 - {up(t, t + 0.07)}) - 11 * (1 - {gone(1.1 + 0.05 * j, 1.6)})", f"{u[2] * 5:.1f} * {up(t, t + 0.3)}"], "rotation": [f"{u[2] * tl:.1f} * {up(t, t + 0.28, 0.2)}", 0, f"{u[0] * tl:.1f} * {up(t, t + 0.28, 0.2)}"], "scale": f"math.max(0.001, {show(t, 1.6)})"}
    for j, (R, n, L) in enumerate(((24, 9, 46), (46, 12, 30))):
        b = bone(f"crown{j}", "root", (0, 0, 0)); [chain(b, circle(k * 360 / n + 9) * R, circle(k * 360 / n + 9) * 0.55 + Y, np.cross(circle(k * 360 / n + 9), Y), (6.4, 5.2, 3.6, 1.4), (1.8, 1.5, 1.2, 0.6), [L * 0.3 * (1 + 0.3 * (k % 2))] * 4, 0, 3, ("amber", "sun", "white", "white")) for k in range(n)]; t = 0.04 + 0.1 * j; mo[b] = {"scale": [f"math.max(0.001, 0.6 + 0.6 * {up(t, t + 0.4)}) * {show(t, 0.9)}", f"math.max(0.001, {up(t, t + 0.14, 0.2)} * {gone(0.3 + 0.08 * j, 0.85)})", f"math.max(0.001, 0.6 + 0.6 * {up(t, t + 0.4)}) * {show(t, 0.9)}"]}
    q = bone("wave", "root", (0, 0, 0)); hoop(q, (0, 1.6, 0), 40, 4.4, 3.0, "sun", 40); hoop(q, (0, 1.2, 0), 35.4, 2.6, 2.0, "amber", 40); hoop(q, (0, 2.2, 0), 43, 1.8, 2.4, "white", 40); g = f"math.max(0.001, (0.2 + 1.65 * {up(0.02, 0.7)}) * {show(0.02, 0.8)})"; mo[q] = {"scale": [g, f"math.max(0.01, 1.4 * {gone(0.2, 0.78)})", g]}
    shards(mo, 22, ("stone", "sun", "char", "amber"), 16, 78, 58, 0.02, 1.15, 12, (2.0, 5.2), long=1.2)
    return mo
MODELS["judge_bolt"] = dict(MODELS["sky_bolt"], mats={"white": ramp5("fff4c8", "fffbe6", "ffffff", "ffffff", "ffffff"), "cyan": ramp5("ffc23c", "ffd468", "ffe696", "fff4c4", "fffce8"), "blue": ramp5("d8780c", "ee951c", "ffb234", "ffcb66", "ffe4a4"), "violet": ramp5("ff9c28", "ffb450", "ffcc7c", "ffe2ac", "fff4d8"), "char": ramp5("120c06", "1e140a", "2e2012", "46321e", "684c30")})

# ================================================================ 악몽
NM = {**WEAPONS["nightmare"]["mats"], "void": ramp5("020104", "050209", "0a0410", "140a1e", "24143a"), "smoke": ramp5("160c22", "221334", "32204a", "4a3268", "6c4e90"), "glow": ramp5("ff2038", "ff4458", "ff7480", "ffb0b4", "ffe8e8"), "vein": ramp5("4a0414", "70081e", "9c1028", "c82638", "f05058")}
NML = ("blood", "eye", "glow")
def _tendril(b, p, d, L, w, mats=("void", "void", "smoke", "smoke", "vein"), bend=9, curl=5, n=7, wide=X_): chain(b, p, d, wide, [w * (1 - k / n) + 0.5 for k in range(n)], [w * 0.8 * (1 - k / n) + 0.5 for k in range(n)], [L / n * 1.25] * n, curl, bend, [mats[min(len(mats) - 1, k * len(mats) // n)] for k in range(n)])
@model("night_gate", 2.6, NM, lit=NML)
def night_gate():
    """The nightmare's door: two horned posts grow up out of a pool of dark and lock over an eye; between them nothing but night going round; claws feel out past its edge. It shuts like a lid."""
    mo = {}; bone("root", None, (0, 0, 0)); r = np.random.default_rng(6)
    for sg, nm in ((1, "L"), (-1, "R")):
        b = bone(f"post{nm}", "root", (sg * 22, 0, 0)); rod(b, [(sg * 21, -4, 0), (sg * 25, 16, 0), (sg * 24, 38, 0), (sg * 15, 56, 0), (sg * 3, 63, 0)], 14, (9.6, 5.0), (9.6, 5.4), Z_, ("ink", "steel", "ink", "steel", "ink", "steel", "ink"), 0.35); rod(b, [(sg * 18.4, 0, -2), (sg * 21, 18, -3), (sg * 19.6, 38, -3), (sg * 11.6, 53, -2)], 10, (2.4, 1.6), (6, 4), Z_, "vein", 0.3)
        for k, (y, x, L) in enumerate(((8, 27, 15), (22, 29, 18), (36, 28, 20), (49, 22, 17))): spike(b, (sg * x, y, 0), (sg * 1, 0.55 + 0.1 * k, 0), L, 6.4, ("ink", "steel", "steel", "bone"), curl=-sg * 9, n=6)
        spike(b, (sg * 9, 61, 0), (sg * 0.55, 1, 0), 32, 8, ("ink", "steel", "bone", "bone"), curl=-sg * 9, n=8, t=0.85); [spike(b, (sg * (20 - 3 * k), 6 + 12 * k, -6), (-sg * 0.8, 0.2, -0.8), 9, 3, ("steel", "bone"), n=4) for k in range(4)]
        t = 0.0 if sg > 0 else 0.03; mo[b] = {"position": [0, f"-66 * (1 - {up(t, t + 0.3, 0.05)}) - 72 * (1 - {gone(2.0, 2.5)})", 0], "rotation": [0, 0, f"{sg * 16} * (1 - {up(t + 0.1, t + 0.4, 0.2)})"], "scale": show(0.0, 2.48)}
    E = bone("eye", "root", (0, 66, -3)); C = V(0, 66, -3); ball(E, C, 8.6, "bone", 6, 7); disc(E, C - Z_ * 7.2, 5.6, 3.0, "blood", 6, UPR); disc(E, C - Z_ * 8.4, 3.8, 2.0, "eye", 6, UPR); box(E, C - Z_ * 9.6, (1.7, 7.0, 1.2), I3, "void"); [spike(E, C + V(8.4 * math.cos(math.radians(a)), 8.4 * math.sin(math.radians(a)), -1), V(math.cos(math.radians(a)), math.sin(math.radians(a)), -0.25), 10, 3.0, ("ink", "steel", "bone"), n=4) for a in (20, 55, 90, 125, 160, 200, 340)]
    mo[E] = {"scale": [f"math.max(0.001, {up(0.28, 0.48, 0.3)} * {gone(1.9, 2.2)})", f"math.max(0.001, {up(0.28, 0.48, 0.3)} * (math.sin({T} * 330) > 0.985 ? 0.4 : 1) * {gone(1.8, 2.05)})", f"math.max(0.001, {up(0.28, 0.48, 0.3)} * {gone(1.9, 2.2)})"], "rotation": [0, f"14 * math.sin({T} * 260)", 0]}
    N = bone("night", "root", (0, 30, 1)); C = V(0, 30, 1); F = UPR.copy(); F[:, 2] = F[:, 2] * 1.0
    def oval(b, R, w, h, m, a0, a1, z, tap=True, n=14):
        st = (a1 - a0) / n
        for k in range(n): a, e = math.radians(a0 + k * st), math.radians(a0 + (k + 1) * st); p, q = V(R * math.cos(a) * 0.72, R * math.sin(a), z), V(R * math.cos(e) * 0.72, R * math.sin(e), z); f = math.sin(math.pi * min(1, (k + 0.6) / n) ** 0.6) if tap else 1; box(b, C + (p + q) / 2, (w * max(0.15, f), h, np.linalg.norm(q - p) * 1.25), frame_of(q - p, np.cross(q - p, Z_)), m)
    for k in range(7): a = k * 180 / 7; hw = 29; [box(N, C + V(0, y, 1.6), (2 * 21 * math.sqrt(max(0, 1 - (y / 31) ** 2)), 6.4, 1.6), I3, "void") for y in range(-28, 30, 6)] if k == 0 else None
    mo[N] = {"scale": [f"math.max(0.001, {up(0.18, 0.5)} * {gone(1.75, 2.15)})", f"math.max(0.001, {up(0.18, 0.42)})", 1]}
    for j in range(4): b = bone(f"swirl{j}", N, C); [oval(b, 27 - 6 * j, 3.4 - 0.4 * j, 1.2, m, q * 180 + 40 * j, q * 180 + 40 * j + 132, -0.6 - 0.7 * j) for q, m in ((0, ("smoke", "vein", "smoke", "blood")[j]), (1, ("vein", "smoke", "blood", "glow")[j]))]; mo[b] = {"rotation": [0, 0, f"{T} * {(-1) ** 0 * (110 + 70 * j)}"], "scale": f"0.96 + 0.06 * math.sin({T} * 300 + {j * 80})"}
    P = bone("pool", "root", (0, 0, 0)); [hoop(P, (0, 0.4 + 0.1 * k, 0), 34 - 7 * k, 7.6, 0.8, "void" if k % 2 == 0 else "smoke", 30) for k in range(5)]; g = f"math.max(0.001, {up(0, 0.25)} * {gone(2.1, 2.55)})"; mo[P] = {"scale": [g, 1, g]}
    for k in range(9): a = k * 40; b = bone(f"tend{k}", "root", circle(a) * 30); _tendril(b, circle(a) * 30, circle(a) * 0.6 + Y, 26 + 5 * (k % 3), 4.4, wide=np.cross(circle(a), Y)); mo[b] = {"rotation": [f"16 * math.sin({T} * 240 + {k * 57})", 0, f"16 * math.cos({T} * 210 + {k * 91})"], "scale": f"math.max(0.001, {up(0.1 + 0.02 * k, 0.4 + 0.02 * k)} * {gone(1.9, 2.4)})"}
    return mo

@model("night_eye", 11.0, NM, lit=NML)
def night_eye():
    """An eye that hangs in the air and does not look away: bloodshot, slit, lidded in black iron, thorns for lashes, arms of dark trailing under it."""
    mo = {}; bone("root", None, (0, 0, 0)); B = bone("ball", "root", (0, 0, 0)); ball(B, (0, 0, 0), 13, "bone", 7, 11)
    F = lambda a, b_: yaw(a) @ pitch(b_)
    for k in range(9): a = k * 40; u = UPR @ circle(a); P = [unit(u * math.sin(q) - Z_ * math.cos(q)) * 13.3 for q in np.linspace(1.5, 0.55, 5)]; P = [p + np.cross(p, Z_) * 0.06 * (-1) ** i for i, p in enumerate(P)]; rod(B, P, 5, (1.6, 0.6), (0.8, 0.6), np.cross(u, Z_), "vein", 0.3)
    I = bone("iris", B, (0, 0, 0)); disc(I, (0, 0, -11.4), 7.4, 2.6, "vein", 7, UPR); disc(I, (0, 0, -12.3), 6.4, 2.4, "blood", 7, UPR); disc(I, (0, 0, -13.0), 4.2, 2.0, "glow", 6, UPR); [box(I, V(0, 0, -13.4) + UPR @ circle(k * 30) * 5.2, (0.9, 0.8, 2.6), frame_of(UPR @ circle(k * 30), Z_), "eye" if k % 2 else "ink") for k in range(12)]; box(I, (0, 0, -14.0), (2.3, 9.4, 1.4), I3, "void"); box(I, (0, 0, -14.0), (3.4, 5.0, 1.2), I3, "void"); box(I, (2.4, 3.0, -14.4), (1.4, 1.4, 0.8), I3, "eye")
    mo[B] = {"rotation": [f"7 * math.sin({T} * 170)", f"12 * math.sin({T} * 130 + 30)", 0]}; mo[I] = {"scale": f"1 + 0.05 * math.sin({T} * 500)"}
    for sg, nm in ((1, "up"), (-1, "dn")):                                                       # its lids, each a hood of plates with thorns along the edge
        b = bone(f"lid{nm}", "root", (0, 0, 0))
        for row, (el, m) in enumerate(((34, "steel"), (56, "ink"), (78, "ink"), (102, "steel"), (126, "ink"))):
            for k in range(-4, 5):
                az = k * 21; e = math.radians(el); q = math.radians(az); d = V(math.sin(q) * math.cos(0.3 * e if row == 0 else 0.0) * max(0.25, math.cos(e) if el < 90 else 0.6 * abs(math.cos(e)) + 0.3), sg * math.sin(e), -math.cos(q) * math.cos(e)); d = unit(d); box(b, d * 14.8, (6.8, 1.9, 7.2), frame_of(np.cross(d, X_), X_ - d * d[0]) if 0 else np.stack([unit(X_ - d * d[0]), d, np.cross(unit(X_ - d * d[0]), d)], axis=1), m)
        for k in range(-3, 4): q = math.radians(k * 24); d = unit(V(math.sin(q), sg * 0.62, -math.cos(q))); spike(b, d * 14.6, unit(d + V(0, sg * 0.5, -0.5)), 13 - abs(k) * 1.4, 3.4, ("ink", "steel", "bone", "bone"), n=5, bend=0, t=0.8)
        blink = f"(math.mod({T}, 2.6) < 0.22 ? math.sin(math.mod({T}, 2.6) / 0.22 * 180) : 0)"; mo[b] = {"rotation": [f"{sg * -33} * math.max({blink}, 1 - {up(0.15, 0.45, 0.1)})", 0, 0]}
    H = bone("horns", "root", (0, 0, 0)); [spike(H, (sg * 11, 9, 4), (sg * 0.9, 0.8, 0.3), 27, 7, ("ink", "steel", "steel", "bone"), curl=-sg * 11, n=8, t=0.85) for sg in (1, -1)]
    for k in range(7): a = k * 51.4 + 10; p = circle(a) * 7 + V(0, -11, 3); b = bone(f"arm{k}", "root", p); _tendril(b, p, circle(a) * 0.5 - Y + V(0, 0, 0.25), 32 + 5 * (k % 3), 4.6, bend=5 * (-1) ** k, wide=np.cross(circle(a), Y)); mo[b] = {"rotation": [f"13 * math.sin({T} * 200 + {k * 57})", 0, f"13 * math.cos({T} * 170 + {k * 83})"]}
    mo["root"] = {"scale": f"math.max(0.001, {up(0, 0.35, 0.25)})", "position": [0, f"2.4 * math.sin({T} * 140)", 0]}
    return mo

@model("night_wraith", 6.0, NM, lit=NML)
def night_wraith():
    """A fright let loose: a hood with nothing in it but two eyes and a torn mouth, long hands reaching before it, its body smoke that streams away behind."""
    mo = {}; bone("root", None, (0, 0, 0)); H = bone("hood", "root", (0, 0, 0)); par = "root"
    for z, w, h, y, m in ((-5, 9.0, 9.6, 1, "ink"), (0, 11.6, 11.4, 0.6, "smoke"), (5, 11, 10.4, 0, "ink"), (9, 9, 8.6, -0.4, "smoke")): box(H, (0, y, z), (w, h * 0.8, 6.2), I3, m); box(H, (0, y, z), (w * 0.72, h * 1.05, 6.0), I3, m)
    box(H, (0, 0.6, -7.6), (7.0, 7.4, 2.6), I3, "void"); spike(H, (0, 5.4, -4), (0, 0.55, 1), 17, 6, ("ink", "smoke", "smoke"), n=6)
    for sg in (1, -1): box(H, (sg * 2.0, 2.0, -9.2), (2.3, 1.3, 1.0), roll(sg * 24), "glow"); box(H, (sg * 2.0, 2.0, -9.5), (1.0, 0.9, 0.8), roll(sg * 24), "eye"); box(H, (sg * 5.0, 1.6, -7.2), (2.0, 8.4, 3.0), roll(-sg * 12), "steel")
    for k in range(5): box(H, (-2.6 + 1.3 * k, -2.4 - 0.5 * (k % 2), -9.1), (0.8, 2.4, 0.8), roll(12 * (-1) ** k), "blood")
    prev = "root"
    for i in range(6):
        z = 11 + 7.4 * i; b = bone(f"tail{i}", prev, (0, 0, z - 3)); g = 1 - i / 7; [box(b, (0, -0.4 * i, z), (12 * g * (1 if q else 0.7), 9.6 * g * (0.62 if q else 1), 8.8), roll(30 * i), ("smoke", "ink")[(i + q) % 2]) for q in (0, 1)]
        for q in range(3): u = roll(q * 120 + 40 * i)[:, 0]; chain(b, u * 4.6 * g + V(0, -0.4 * i, z), u * 0.4 + Z_, np.cross(u, Z_), (4 * g, 2.8 * g, 1.2), (1.2, 1.0, 0.6), (7, 6, 5), 0, 8, ("ink", "smoke", "vein"))
        mo[b] = {"rotation": [f"8 * math.sin({T} * 420 - {i * 50})", f"12 * math.sin({T} * 360 - {i * 55})", 0]}; prev = b
    for sg, nm in ((1, "L"), (-1, "R")):
        b = bone(f"arm{nm}", "root", (sg * 5, -1, 1)); rod(b, [(sg * 5, -1, 1), (sg * 11, -2.6, -4), (sg * 9, -3, -14)], 6, (3.6, 2.0), (3.2, 1.8), Y, ("ink", "ink", "smoke"), 0.35); [spike(b, (sg * (9 + 1.4 * (k - 1.2)), -3, -14), (sg * 0.24 * (k - 1.4), -0.12, -1), 10 - abs(k - 1.5), 1.7, ("steel", "bone", "bone"), curl=0, bend=5, n=5) for k in range(4)]; mo[b] = {"rotation": [f"14 * math.sin({T} * 380 + {90 * (sg > 0)})", f"{sg * 9} * math.sin({T} * 300)", 0]}
    mo["root"] = {"scale": f"math.max(0.001, {up(0, 0.2, 0.2)})"}; return mo

@model("night_hands", 2.5, NM, lit=NML)
def night_hands():
    """Two hands as big as houses come up out of a pool of dark on either side, spread their claws over whoever stands between, and close."""
    mo = {}; bone("root", None, (0, 0, 0)); r = np.random.default_rng(2); shut = 0.74
    for sg, nm in ((1, "L"), (-1, "R")):
        base = V(sg * 46, 0, 0); A = bone(f"arm{nm}", "root", base); P = lambda x, y, z: V(sg * x, y, z)
        rod(A, [P(58, -10, 0), P(57, 14, 0), P(52, 36, 0)], 7, (19, 15), (17, 13), Z_, ("void", "ink", "ink", "smoke", "ink"), 0.35); [rod(A, [P(66, -4, z), P(65, 14, z), P(59, 34, z)], 5, (2.0, 1.4), (3, 2), Z_, "vein", 0.3) for z in (-6, 0, 6)]
        [spike(A, P(66, 8 + 9 * k, (-1) ** k * 4), P(1, 0.8, 0), 16, 5.4, ("ink", "steel", "bone"), curl=-sg * 6, n=5) for k in range(3)]
        H = bone(f"hand{nm}", A, P(52, 38, 0)); box(H, P(49, 48, 0), (13, 25, 29), roll(sg * 13), "ink"); box(H, P(50.5, 47, 0), (13, 22, 24), roll(sg * 13), "smoke"); box(H, P(41.5, 48, 0), (2.4, 17, 19), roll(sg * 13), "vein"); disc(H, P(40.4, 49, 0), 5.4, 1.6, "blood", 6, roll(90)); disc(H, P(39.6, 49, 0), 3.0, 1.6, "eye", 5, roll(90)); box(H, P(38.8, 49, 0), (0.9, 5.0, 1.5), I3, "void")
        t1 = lin(shut - 0.16, shut); g = f"({t1} * {t1})"; go = f"{gone(1.75, 2.3)}"
        for k in range(5):
            th = k == 4; z = (-13 + 8.6 * k) if not th else -15; q0 = P(44, 60, z) if not th else P(45, 44, -15); L = (19, 21.5, 20.5, 17)[k] if not th else 16; d = unit(P(-0.3, 1, 0.05 * (k - 1.5))) if not th else unit(P(-0.6, 0.5, -0.9)); par = H; p = q0
            for j in range(3):
                b = bone(f"f{nm}{k}{j}", par, p); l = L * (1, 0.82, 0.8)[j]; w = (7.2, 6.0, 4.6)[j] * (1.1 if th else 1)
                if j < 2: box(b, p + d * l / 2, (w, w, l * 1.12), frame_of(d, Z_), "ink" if j else "smoke"); box(b, p + d * l / 2, (w * 0.7, w * 1.24, l * 0.8), frame_of(d, Z_), "ink"); box(b, p, (w * 1.2, w * 1.2, w * 1.1), frame_of(d, Z_), "steel"); box(b, p + d * l / 2 + P(3.3, 0.6, 0), (1.4, 1.4, l * 0.9), frame_of(d, Z_), "vein")
                else: spike(b, p - d * 2, d, l * 1.55, w * 1.15, ("steel", "steel", "bone", "bone", "blood"), curl=0, bend=0, n=6, wide=Z_, t=0.8)
                open_, shut_ = ((-16, 44), (6, 42), (12, 34))[j] if not th else ((-6, 24), (4, 26), (8, 24))[j]; mo[b] = {"rotation": [0, 0, f"{-sg} * ({open_} + {shut_ - open_} * {g} + 3 * math.sin({T} * 800 + {40 * k}) * {show(0.2, shut - 0.16)})"]}; par = b; p = p + d * l
                d = unit(d + P(-0.34, -0.08, 0)) if not th else unit(d + P(-0.4, 0, 0.3))
        mo[A] = {"position": [f"{sg * -11} * {g}", f"-112 * (1 - {up(0.03, 0.36, 0.05)}) - 122 * (1 - {go})", 0], "rotation": [0, 0, f"{sg * 13} * (1 - {g}) + {-sg * 9} * {g}"], "scale": show(0.03, 2.35)}; mo[H] = {"rotation": [0, 0, f"{sg * 12} * (1 - {g}) + {-sg * 16} * {g}"]}
    P_ = bone("pool", "root", (0, 0, 0)); [hoop(P_, (0, 0.4 + 0.12 * k, 0), 78 - 11 * k, 11.6, 0.9, "void" if k % 2 == 0 else "ink", 40) for k in range(7)]; g = f"math.max(0.001, {up(0, 0.3)} * {gone(1.95, 2.45)})"; mo[P_] = {"scale": [g, 1, g]}
    b = bone("whorl", "root", (0, 0, 0)); [hoop(b, (0, 1.4, 0), 70 - 12 * k, 2.6, 0.9, ("vein", "blood", "smoke")[k % 3], 14, k * 73 + q * 180, k * 73 + q * 180 + 120, taper=True) for k in range(5) for q in (0, 1)]; mo[b] = {"rotation": [0, f"-{T} * 170", 0], "scale": [g, 1, g]}
    X = bone("burst", "root", (0, 40, 0)); rays(X, (0, 40, 0), 14, 52, 6, ("eye", "glow", "blood", "vein"), -0.2, 5, 0.8); ball(X, (0, 40, 0), 9, "glow", 5, 6); mo[X] = {"scale": f"math.max(0.001, {up(shut - 0.02, shut + 0.1, 0.3)} * {gone(shut + 0.12, shut + 0.45)})"}
    for k in range(8): a = k * 45 + 20; q = circle(a) * 66; b = bone(f"tend{k}", "root", q); _tendril(b, q, circle(a) * 0.5 + Y, 34 + 7 * (k % 3), 5.6, wide=np.cross(circle(a), Y)); mo[b] = {"rotation": [f"15 * math.sin({T} * 230 + {k * 57})", 0, f"15 * math.cos({T} * 200 + {k * 91})"], "scale": f"math.max(0.001, {up(0.1, 0.4)} * {gone(1.7, 2.2)})"}
    shards(mo, 14, ("blood", "ink", "smoke"), 14, 62, 30, shut, 1.5, 13, (2.0, 4.6), y=38); return mo

# ================================================================ 레비아탄
LV = {"ink": ramp5("030b0d", "07161a", "0c2428", "16383c", "265456"), "scute": ramp5("05282a", "0a3c3e", "105454", "1c7470", "349c92"), "moss": ramp5("0c4c44", "126658", "1a846e", "2caa8a", "58d0ae"), "jade": ramp5("5cb80c", "7ed81c", "a4f03c", "caff78", "eeffc4"), "pale": ramp5("c8f07c", "defaa0", "eeffc8", "f9ffe8", "ffffff"), "belly": ramp5("6c7c58", "8ea074", "b2c494", "d2e2b6", "eef6dc"),
      "claw": ramp5("a8a888", "c6c6a6", "e0e0c4", "f4f4e0", "ffffff"), "eye": ramp5("ff9c10", "ffb838", "ffd468", "ffeca4", "ffffff"), "mouth": ramp5("4c0c30", "701640", "982854", "c04870", "e47c98"), "water": ramp5("03282e", "063c42", "0b5558", "147674", "2c9e94"), "foam": ramp5("88e0c0", "aef0d4", "d0fae6", "effff8", "ffffff")}
LVL = ("jade", "pale", "eye")
def _head(b, J, s, C=(0, 0, 0), wide=1.0):
    """The Leviathan's head, looking down -z: a long ridged skull, eyes under horned brows, fins thrown back from the jaw, teeth in ranks. `J`: the bone of its lower jaw."""
    C = np.asarray(C, float); q = lambda x, y, z: C + V(x * wide, y, z) * s; B = lambda bb, x, y, z, sz, m, R=I3: box(bb, q(x, y, z), V(*sz) * s * [wide, 1, 1], R, m)
    for x, y, z, sz, m, a in ((0, 1.6, 4, (9.6, 7, 9), "scute", 0), (0, 2.2, -3, (9.8, 6, 9), "scute", -6), (0, 1.7, -10, (8.0, 4.6, 8), "scute", -9), (0, 1.0, -16.4, (6.6, 3.8, 7), "scute", -8), (0, 0.6, -21.5, (5.2, 3.0, 5), "moss", -8), (0, 5.2, -2, (4.2, 2.2, 15), "ink", -7), (0, 3.4, -13, (3.0, 2.0, 12), "ink", -10)): B(b, x, y, z, sz, m, pitch(a))
    for k in range(6): spike(b, q(0, 5.6 - 0.75 * k, 1 - 4.4 * k), (0, 1, 0.75), (9 - 0.9 * k) * s, 3.0 * s, ("ink", "jade", "pale"), n=4, wide=X_, t=0.6)
    for sg in (1, -1):
        B(b, 4.6 * sg, 4.0, -6.0, (2.6, 2.0, 8.4), "ink", yaw(-9 * sg) @ pitch(-13)); B(b, 4.7 * sg, 2.4, -6.6, (1.2, 2.0, 3.4), "eye", pitch(-10)); B(b, 5.2 * sg, 2.4, -6.8, (0.6, 1.9, 0.7), "ink", pitch(-10)); B(b, 1.9 * sg, 1.9, -23.4, (1.0, 0.8, 1.4), "ink"); B(b, 4.2 * sg, 0.4, -12, (0.7, 0.9, 18), "jade", yaw(5 * sg))
        spike(b, q(4 * sg, 4.8, 1), (0.55 * sg, 0.6, 1), 22 * s, 4.4 * s, ("ink", "scute", "claw", "claw"), n=7, curl=-6 * sg, t=0.9); spike(b, q(4.6 * sg, 2.6, 3), (0.9 * sg, 0.1, 1), 15 * s, 3.4 * s, ("ink", "scute", "claw"), n=6, t=0.9)
        for k in range(5): chain(b, q(4.8 * sg, 1.2 - 1.2 * k, 5), V(sg * 1, 0.62 - 0.42 * k, 0.75), Y, [v * s for v in (3.6, 3.0, 2.2, 0.9)], [v * s for v in (1.2, 0.9, 0.7, 0.5)], [v * s * (1 - 0.08 * k) for v in (6, 5.4, 4.8, 4)], 0, 6 * sg, ("scute", "moss", "jade", "pale"))
        for k in range(8): L = (7.5, 4.4, 5.6, 3.8, 4.6, 3.4, 3.8, 3.0)[k]; z = -22.6 + 2.7 * k; x = sg * (1.9 + 0.36 * k); spike(b, q(x, -0.6, z), (0.1 * sg, -1, 0.2), L * s, 1.6 * s, "claw", n=3, t=0.9); spike(J, q(x + 0.2 * sg, -3.6, z + 1.3), (0.12 * sg, 1, 0.1), L * 0.85 * s, 1.5 * s, "claw", n=3, t=0.9)
        B(J, 3.6 * sg, -4.4, -9, (1.6, 2.4, 20), "scute", yaw(6 * sg)); [spike(J, q((2.4 + 0.5 * k) * sg, -5.4, -17 + 7 * k), (0.4 * sg, -1, 0.7), 6.4 * s, 2.2 * s, ("scute", "jade", "pale"), n=4) for k in range(3)]
    B(b, 0, -0.7, -10, (6.6, 0.8, 20), "mouth"); B(J, 0, -4.9, -7, (7.4, 2.2, 14), "belly", pitch(2)); B(J, 0, -4.7, -17.5, (5.4, 2.0, 9), "belly", pitch(-3)); B(J, 0, -3.5, -10, (5.6, 0.8, 19), "mouth"); B(J, 0, -2.9, -9, (2.4, 1.0, 13), "mouth", pitch(-5)); B(b, 0, -2.4, 3.6, (7, 6.4, 1.4), "mouth")

@model("levi_jaws", 1.5, LV, lit=LVL)
def levi_jaws():
    """The Leviathan's head and nothing more of it, out of black water: it comes on with its mouth wide, and the mouth shuts."""
    mo = {}; bone("root", None, (0, 0, 0)); s = 1.75; C = V(0, 20, 14); H = bone("head", "root", C + [0, 0, 8]); U = bone("upper", H, C + [0, -2, 6]); J = bone("jaw", H, C + [0, -4, 6]); _head(U, J, s, C); t = 0.3
    for i in range(6): g = 1 - 0.1 * i; z = C[2] + 13 + 9 * i; b = bone(f"neck{i}", H, (0, 20, z)); y = 20 + 1.6 * s - 2.4 * i; box(b, (0, y, z), (16 * g, 11 * g, 12), pitch(-8), "scute"); box(b, (0, y + 1, z), (11 * g, 15 * g, 12), pitch(-8), "scute"); box(b, (0, y - 6 * g, z), (11 * g, 5 * g, 12), pitch(-8), "belly"); spike(b, (0, y + 7 * g, z), (0, 1, 0.9), 12 * g, 5, ("ink", "jade", "pale"), n=4); [box(b, (e * 8 * g, y + 1, z + q), (2.0, 7 * g, 5.4), yaw(-9 * e), "moss" if q > 0 else "ink") for e in (1, -1) for q in (-3, 3)]; mo[b] = {"scale": f"math.max(0.001, {gone(0.55 + 0.06 * (5 - i), 1.0 + 0.05 * (5 - i))})", "position": [f"2 * math.sin({T} * 600 - {i * 50})", 0, 0]}
    op = f"({up(0.02, 0.16)} * (1 - {lin(t - 0.07, t)}))"; mo[U] = {"rotation": [f"-46 * {op}", 0, 0]}; mo[J] = {"rotation": [f"44 * {op}", 0, 0]}
    mo[H] = {"position": [0, f"-9 * (1 - {up(0, 0.2)}) + 3 * math.sin(180 * {lin(t, t + 0.16)})", f"50 - 50 * {up(0, t)} + 34 * (1 - {gone(0.75, 1.4)})"], "scale": f"math.max(0.001, {up(0, 0.1, 0.1)} * {gone(0.9, 1.4)})", "rotation": [f"math.sin({T} * 2600) * 2.4 * {show(t, 0.6)}", 0, f"math.sin({T} * 1300) * 7 * {show(t, 0.7)}"]}
    for k in range(14): a = k * 360 / 14; u = circle(a); p = V(u[0] * 19, 0, 10 + u[2] * 26); b = bone(f"spl{k}", "root", p); L = 22 + 8 * (k % 3); chain(b, p, u * 0.6 + Y, np.cross(u, Y), (7.4, 6, 4.2, 2), (3.4, 2.8, 2, 1), [L * 0.32] * 4, 0, 16, ("water", "water", "moss", "foam")); q = 0.02 * (k % 5); mo[b] = {"scale": [f"math.max(0.001, {up(q, q + 0.12)} * {gone(0.5, 0.95)})", f"math.max(0.001, {up(q, q + 0.24)} * {gone(0.36, 0.95)})", f"math.max(0.001, {up(q, q + 0.12)} * {gone(0.5, 0.95)})"]}
    P = bone("pool", "root", (0, 0, 8)); [hoop(P, (0, 0.5, 8), 32 - 7 * k, 7.4, 0.9, ("foam", "water", "ink", "water", "ink")[k], 26) for k in range(5)]; g = f"math.max(0.001, {up(0, 0.2)} * {gone(0.9, 1.4)})"; mo[P] = {"scale": [g, 1, g]}
    X = bone("snap", "root", C + V(0, -4, -26)); rays(X, C + V(0, -4, -26), 12, 34, 5, ("pale", "jade", "jade", "moss"), -0.3, 6, 0.9); mo[X] = {"scale": f"math.max(0.001, {up(t - 0.01, t + 0.08, 0.3)} * {gone(t + 0.08, t + 0.34)})"}
    shards(mo, 14, ("jade", "foam", "moss"), 12, 48, 34, t, 1.1, 21, (1.8, 3.8), y=18, long=1.2); return mo

@model("leviathan", 14.0, {k: v for k, v in LV.items() if k not in ("water", "foam")}, lit=LVL, pale=("belly",))
def leviathan():
    """The Leviathan from end to end, jointed like the Black Tortoise's serpent (the game bends it along the way its head has gone), but a thing of the deep: finned down its back and flanks, horned, lit from within."""
    mo = {}; par = None; PR = "query.property('bw:{}')".format; LINKS, LINK = S.LINKS, S.LINK
    for i in range(LINKS):
        z = i * LINK; f = i / (LINKS - 1); b = bone(f"link{i}", par, (0, 0, z)); x = f * 6; j = min(5, int(x)); w = x - j
        if i: mo[b] = {"rotation": [f"{PR(f'q{j}')} * {1 - w:.3f} + {PR(f'q{j + 1}')} * {w:.3f}", f"{PR(f'k{j}')} * {1 - w:.3f} + {PR(f'k{j + 1}')} * {w:.3f}", 0]}
        k = bone(f"skin{i}", b, (0, 0, z)); g = float(np.interp(f, [0, 0.08, 0.32, 0.65, 1], [0.8, 0.86, 1.08, 0.78, 0.14])); W_ = 9.4 * g; c = V(0, 0, z + LINK / 2); l = LINK * 1.34
        box(k, c, (W_, W_ * 0.6, l), I3, "scute"); box(k, c + [0, 0.07 * W_, 0], (W_ * 0.7, W_ * 0.94, l), I3, "scute"); box(k, c + [0, -0.38 * W_, 0], (W_ * 0.64, W_ * 0.34, l), I3, "belly")
        for q in (-0.27, 0.22):
            zz = q * LINK; m = "ink" if (i + (q > 0)) % 2 else "moss"
            for sg in (1, -1): box(k, c + [sg * 0.47 * W_, 0.1 * W_, zz], (W_ * 0.15, W_ * 0.44, LINK * 0.54), yaw(-12 * sg), m); box(k, c + [sg * 0.27 * W_, 0.43 * W_, zz], (W_ * 0.4, W_ * 0.13, LINK * 0.52), roll(-32 * sg) @ pitch(9), m)
        for sg in (1, -1): box(k, c + [sg * 0.5 * W_, -0.17 * W_, 0], (W_ * 0.08 + 0.2, W_ * 0.09 + 0.2, l), I3, "jade")
        if g > 0.24: chain(k, c + [0, 0.5 * W_, -1], (0, 1, 0.8), Z_, (LINK * 0.95, LINK * 0.8, LINK * 0.5, 0.8), (1.6, 1.2, 0.9, 0.6), [W_ * (0.3 + 0.16 * math.sin(i * 1.1) ** 2)] * 4, 6, 0, ("ink", "moss", "jade", "pale"))        # (a sail down its back)
        if i in (3, 4, 11, 12, 20, 21, 28): [chain(k, c + [sg * 0.46 * W_, -0.05 * W_, 0], (sg * 1, 0.25 if i % 2 else -0.2, 0.9), Z_, (6 * g, 5.4 * g, 4 * g, 1.2), (1.4, 1.1, 0.9, 0.5), [W_ * 0.42] * 4, 5, 0, ("scute", "moss", "jade", "pale")) for sg in (1, -1)]
        mo[k] = {"scale": f"math.max(0.001, math.clamp({PR('emerge')} - {i}, 0, 1))", "rotation": [0, 0, f"math.sin({T} * 180 - {i * 24}) * 8"]}; par = b
    chain("skin35", (0, 0, 286), (0, 0.5, 1), Y, (9, 8, 5, 1.4), (1.4, 1.1, 0.9, 0.5), (8, 7, 6, 5), 0, 0, ("scute", "moss", "jade", "pale")); chain("skin35", (0, 0, 286), (0, -0.5, 1), Y, (8, 7, 4, 1.2), (1.3, 1.1, 0.9, 0.5), (7, 6, 5, 4), 0, 0, ("scute", "moss", "jade", "pale"))
    h = bone("head", "skin0", (0, 0, 2)); jw = bone("jaw", h, (0, -1.8, 1)); _head(h, jw, 0.92, (0, 0, -2)); mo[jw] = {"rotation": [f"{PR('gape')} * 40", 0, 0]}; mo[h] = {"rotation": [f"-{PR('gape')} * 20", 0, 0]}
    return mo

@model("abyss_maw", 4.4, LV, lit=LVL)
def abyss_maw():
    """A whirlpool of black water with a mouth at the bottom of it: arms of venom wound in to the middle, everything on it going round and down; then teeth stand up all round the rim, and it closes."""
    mo = {}; bone("root", None, (0, 0, 0)); shut = 3.3; r = np.random.default_rng(15); GO = gone(3.75, 4.3); g = f"math.max(0.001, {up(0, 0.5, 0.05)} * {GO})"
    for j in range(7):                                                                 # the funnel: rings, the outer ones heaped up, each quicker than the last
        R = 84 - 11.5 * j; b = bone(f"whirl{j}", "root", (0, 0, 0)); y = 9.0 * math.exp(-j * 0.55) + 0.7; m = ("water", "scute", "water", "ink", "scute", "ink", "ink")[j]; hoop(b, (0, y * 0.5, 0), R, 12.2, y, m, 40 - 3 * j, phase=7 * j)
        for q in range(3): a = q * 120 + 47 * j; hoop(b, (0, y + 0.5, 0), R + 2, 2.8 - 0.2 * j, 1.2, "foam" if j < 2 else "jade" if j % 2 else "moss", 11, a, a + 74, taper=True); hoop(b, (0, y + 0.4, 0), R - 4, 1.7, 1.0, "moss" if j % 2 else "jade", 9, a + 50, a + 104, taper=True)
        mo[b] = {"rotation": [0, f"-{T} * {70 + 52 * j}", 0], "scale": [g, f"math.max(0.01, {up(0.1, 0.6)} * {GO} * (1 + 0.12 * math.sin({T} * 400 + {j * 60})))", g]}
    for i in range(5): b = bone(f"arm{i}", "root", (0, 0, 0)); P = [circle(i * 72 + a) * (82 - 70 * (a / 190) ** 0.85) + [0, 8.0 * math.exp(-a / 45) + 2.2, 0] for a in range(0, 191, 19)]; rod(b, P, 22, (5.4, 1.6), (1.8, 1.0), Y if 0 else V(0, 0.01, 1), ("foam",) * 3 + ("pale",) * 4 + ("jade",) * 9 + ("moss",) * 6, 0.35); mo[b] = {"rotation": [0, f"-{T} * 165", 0], "scale": [g, f"math.max(0.01, {GO})", g]}
    W0 = bone("well", "root", (0, 0, 0)); disc(W0, (0, 1.6, 0), 12, 1.4, "ink", 7); disc(W0, (0, 2.6, 0), 8, 0.8, "mouth", 6); disc(W0, (0, 3.1, 0), 4.4, 0.8, "ink", 6); hoop(W0, (0, 2.6, 0), 13, 2.0, 1.8, "jade", 20); mo[W0] = {"rotation": [0, f"-{T} * 400", 0], "scale": [g, 1, g]}
    for i in range(14):                                                                # the teeth, two ranks, gums of black hide at their feet
        big = i % 2 == 0; a = i * 360 / 14; u = circle(a); p = u * (70 if big else 60); b = bone(f"tooth{i}", "root", p); L = 66 if big else 44; n = 8; chain(b, p - [0, 5, 0], u * 0.42 + Y, np.cross(u, Y), [(13.5 if big else 10) * (1 - (k / n) ** 1.6) + 0.8 for k in range(n)], [(9.5 if big else 7) * (1 - (k / n) ** 1.6) + 0.8 for k in range(n)], [L / n * 1.3] * n, 0, -9, ("belly", "claw", "claw", "claw", "claw", "claw", "claw", "pale"))
        box(b, p + [0, 2, 0], (19 if big else 14, 11, 13), np.stack([np.cross(Y, u), Y, u], axis=1), "scute"); box(b, p + [0, 5, 0], (15 if big else 11, 11, 10), np.stack([np.cross(Y, u), Y, u], axis=1) @ pitch(12), "mouth"); chain(b, p + u * 6, u + Y * 0.8, np.cross(u, Y), (8, 6, 4, 1.4), (2, 1.6, 1.2, 0.7), (8, 7, 6, 5), 0, 8, ("scute", "moss", "jade", "pale"))
        s = 1.9 + 0.05 * (i * 3 % 7); c = lin(shut - 0.2, shut); mo[b] = {"position": [f"{-u[0] * 26:.1f} * {c} * {c}", f"-{L + 14} * (1 - {up(s, s + 0.4, 0.1)}) - {L + 14} * (1 - {gone(3.7, 4.2)})", f"{-u[2] * 26:.1f} * {c} * {c}"], "rotation": [f"{-u[2] * 44:.1f} * {c} * {c}", 0, f"{-u[0] * 44:.1f} * {c} * {c}"], "scale": show(s, 4.25)}
    for k in range(12): a = k * 137.5; p = circle(a) * (30 + 4.2 * k) + [0, 9, 0]; w = bone(f"way{k}", "root", (0, 0, 0)); b = bone(f"bub{k}", w, p); s_ = r.uniform(2, 4.4); ball(b, p, s_, ("jade", "foam", "moss")[k % 3], 4, 5); ph = f"math.mod({T} * 0.7 + {k * 0.29 % 1:.2f}, 1)"; mo[w] = {"rotation": [0, f"-{T} * 150 - 120 * {ph}", 0], "scale": f"math.max(0.001, 1.1 - 0.85 * {ph})"}; mo[b] = {"position": [0, f"16 * math.sin(180 * {ph})", 0], "scale": f"math.max(0.001, math.sin(180 * {ph}) * {gone(3.1, 3.4)})"}
    X = bone("snap", "root", (0, 34, 0)); rays(X, (0, 34, 0), 16, 72, 7, ("pale", "jade", "jade", "moss"), 0.0, 6, 0.9); mo[X] = {"scale": f"math.max(0.001, {up(shut - 0.02, shut + 0.1, 0.25)} * {gone(shut + 0.12, shut + 0.5)})"}
    shards(mo, 24, ("jade", "foam", "scute", "pale"), 24, 88, 66, shut, 4.35, 31, (2.2, 5.0), long=1.2, y=20); return mo

# ================================================================ 발뭉
BL = {**WEAPONS["balmung"]["mats"], "white": ramp5("fff0c0", "fff8dc", "ffffff", "ffffff", "ffffff"), "clot": ramp5("2c0208", "46040e", "6c0a18", "981a28", "cc3a3e"), "ruby": ramp5("a80a1c", "d01a2a", "f03c40", "ff7468", "ffc0b0"), "bone": ramp5("8a7458", "b29a76", "d6c29c", "f0e2c2", "fffaec"), "amber": ramp5("c06a10", "e08c1c", "fcb034", "ffd068", "ffeeb4")}
BLL = ("blood", "sun", "white", "ruby", "amber")
@model("drake_blade", 9.0, tinted(BL, "ffcf60", 0.16), lit=BLL)
def drake_blade():
    """Balmung's shade: the sword itself in gold light, point foremost, a ring of runes turning at its guard."""
    mo = {}; bone("root", None, (0, 0, 0)); b = bone("blade", "root", (0, 0, 0)); great(b, "balmung", 0.42, pitch(-90) if 0 else np.stack([X_, -Z_, Y], axis=1), (0, 0, 12)); R = bone("ring", "root", (0, 0, 6)); hoop(R, (0, 0, 6), 12.5, 1.2, 1.0, "amber", 22, F=UPR); [box(R, V(0, 0, 6) + UPR @ circle(k * 45) * 12.5, (2.2, 1.6, 2.2), roll(k * 45) @ yaw(0), "white" if k % 2 else "ruby") for k in range(8)]
    mo[R] = {"rotation": [0, 0, f"{T} * 240"]}; mo["root"] = {"scale": f"math.max(0.001, {up(0, 0.25, 0.25)})"}; return mo

@model("drake_wings", 11.0, BL, lit=BLL)
def drake_wings():
    """The dragon's curse worn on the back: wings of blood gone hard as ruby, gold in the bones of them, dripping, beating slowly."""
    mo = {}; bone("root", None, (0, 0, 0))
    for sg, nm in ((1, "L"), (-1, "R")):
        O = V(sg * 3, 22, 5); W0 = bone(f"arm{nm}", "root", O); el = V(sg * 17, 33, 11); wr = V(sg * 31, 42, 12); W1 = bone(f"fore{nm}", W0, el); W2 = bone(f"hand{nm}", W1, wr)
        rod(W0, [O, (O + el) / 2 + V(0, 2, 0), el], 5, (4.6, 3.8), (4.4, 3.6), Z_, ("clot", "gold", "clot", "gold", "gold"), 0.35); rod(W1, [el, (el + wr) / 2 + V(0, 1.6, 0), wr], 5, (3.8, 3.0), (3.6, 2.8), Z_, ("gold", "clot", "gold"), 0.35); spike(W2, wr, (sg * 0.3, 1, -0.1), 14, 3.8, ("gold", "gold", "sun"), curl=-sg * 9, n=6); spike(W1, el + Y * 1.5, (sg * -0.2, 1, 0), 8, 3.0, ("gold", "sun"), n=4)
        F = [(W2, wr, V(sg * 66, 47, 17)), (W2, wr, V(sg * 62, 22, 18)), (W2, wr, V(sg * 47, 2, 17)), (W1, el, V(sg * 27, -4, 14))]                  # its fingers, and the skin between each and the next
        for q, (b, p, e) in enumerate(F): m = (p + e) / 2 + V(sg * 2.6, 3.4, 1.5); rod(b, [p, m, e], 8, (2.8, 1.0), (2.6, 1.0), Z_, ("gold", "gold", "clot", "clot", "gold", "gold", "sun", "sun"), 0.3); spike(b, e, e - m, 7, 2.0, ("sun", "white"), n=3)
        def web(b, p, a, c, n=9, m0="ruby"):
            for k in range(n):
                f = (k + 0.5) / n; e = a + (c - a) * f; L = np.linalg.norm(e - p) * (1 - 0.24 * math.sin(math.pi * f)); d = unit(e - p); wd = np.linalg.norm(c - a) / n * 1.14
                for s in range(4): f0, f1 = 0.06 + 0.235 * s, 0.06 + 0.235 * (s + 1); box(b, p + d * L * (f0 + f1) / 2, (max(1.2, wd * f1), 0.9, L * 0.25), frame_of(d, c - a), ("clot", "blood", "blood", "ruby")[s] if k % 3 else ("clot", "clot", "blood", "ruby")[s])
                if k % 3 == 1: chain(b, p + d * L * 0.98, d * 0.5 - Y, c - a, (1.8, 1.4, 0.7), (0.9, 0.8, 0.6), (4, 3.4, 3), 0, 0, ("ruby", "ruby", "white"))
        web(W2, wr, F[0][2], F[1][2]); web(W2, wr, F[1][2], F[2][2]); web(W1, wr, F[2][2], F[3][2], 9); web(W1, F[3][2] + V(0, 1, 0), el + V(0, -2, 0), wr + V(0, -2, 0), 6); web(W0, el, F[3][2], V(sg * 7, 5, 8), 7)
        o = f"(1 - {up(0.05, 0.65, 0.12)})"; s = f"math.sin({T} * 150{{}})"; mo[W0] = {"rotation": [0, f"{sg} * (16 + 11 * {s.format('')} + 46 * {o})", f"{sg} * (8 * {s.format('')} - 34 * {o})"]}; mo[W1] = {"rotation": [0, f"{sg} * (9 * {s.format(' - 40')} + 40 * {o})", f"{sg} * (6 * {s.format(' - 40')})"]}; mo[W2] = {"rotation": [0, f"{sg} * (12 * {s.format(' - 80')} + 50 * {o})", f"{sg} * (6 * {s.format(' - 80')})"]}
    for k in range(10): p = V((-1) ** k * (14 + 5 * k), 12 + 3 * (k % 4), 14); b = bone(f"drop{k}", "root", p); box(b, p, (1.6, 2.8, 1.6), yaw(45), "ruby" if k % 2 else "blood"); box(b, p + [0, 1.8, 0], (0.8, 1.8, 0.8), yaw(45), "ruby"); ph = f"math.mod({T} * 0.9 + {k * 0.37 % 1:.2f}, 1)"; mo[b] = {"position": [0, f"-20 * {ph} * {ph}", 0], "scale": f"math.max(0.001, (1 - {ph}) * {up(0.6, 0.9)})"}
    mo["root"] = {"scale": f"math.max(0.001, {up(0, 0.4, 0.1)})"}; return mo

def _skull(b, J, s, C):
    """A dragon's skull, looking down -z."""
    C = np.asarray(C, float); q = lambda x, y, z: C + V(x, y, z) * s; B = lambda bb, x, y, z, sz, m, R=I3: box(bb, q(x, y, z), V(*sz) * s, R, m)
    for x, y, z, sz, m, a in ((0, 3, 3, (11, 8, 9), "bone", 0), (0, 4.4, -2, (9, 7, 9), "bone", -8), (0, 2.6, -9, (7.4, 5, 9), "bone", -12), (0, 1.4, -16.5, (6.4, 4, 8), "bone", -6), (0, 1.2, -21.6, (5.2, 3.6, 4), "bone", -4), (0, 5.4, -8, (2.4, 2.0, 16), "gold", -13), (0, 1.0, 2, (8, 6, 8), "clot", 0)): B(b, x, y, z, sz, m, pitch(a))
    for sg in (1, -1):
        B(b, 4.8 * sg, 4.0, -3.4, (2.6, 4.2, 5.4), "clot", yaw(-7 * sg)); B(b, 5.4 * sg, 3.8, -3.8, (1.8, 2.4, 3.0), "ruby", yaw(-7 * sg)); B(b, 5.8 * sg, 3.8, -4.0, (1.5, 1.1, 1.3), "white", yaw(-7 * sg)); B(b, 4.8 * sg, 6.8, -3.6, (3.0, 1.8, 7.6), "gold", pitch(-16) @ yaw(-8 * sg)); B(b, 4.6 * sg, 0.4, -2, (2.0, 2.4, 9), "bone", yaw(-6 * sg)); B(b, 1.8 * sg, 2.4, -22.4, (1.4, 1.5, 2.2), "clot")
        spike(b, q(3.6 * sg, 6.6, 3), (0.42 * sg, 0.72, 1), 31 * s, 5.4 * s, ("gold", "bone", "bone", "bone", "sun"), n=9, bend=0, curl=-4 * sg, t=0.95); spike(b, q(5.2 * sg, 4.0, 5), (0.9 * sg, 0.25, 1), 20 * s, 4.2 * s, ("gold", "bone", "bone", "sun"), n=7, t=0.95); [spike(b, q(5.4 * sg, 0.6 - 1.6 * k, 4), (1 * sg, -0.25 - 0.3 * k, 0.8), (12 - 2 * k) * s, 3 * s, ("bone", "bone", "sun"), n=5) for k in range(3)]
        for k in range(8): L = (6.2, 4.0, 5.2, 3.4, 4.2, 3.0, 3.4, 2.6)[k]; z = -22 + 2.7 * k; x = sg * (2.0 + 0.26 * k); spike(b, q(x, -0.4, z), (0.06 * sg, -1, 0.12), L * s, 1.7 * s, "bone", n=3, t=0.9); spike(J, q(x, -3.6, z + 1.3), (0.1 * sg, 1, 0.08), L * 0.85 * s, 1.5 * s, "bone", n=3, t=0.9)
        B(J, 3.2 * sg, -4.4, -9, (1.9, 2.8, 22), "bone", yaw(5 * sg)); B(J, 4.6 * sg, -1.6, 2.4, (2.2, 7, 5), "bone", pitch(10)); spike(J, q(2.2 * sg, -5.4, -17), (0.3 * sg, -1, 0.7), 7 * s, 2.4 * s, ("bone", "sun"), n=4)
    B(J, 0, -4.8, -19, (4.6, 2.2, 5), "bone"); B(J, 0, -4.2, -9, (4.6, 0.8, 16), "clot")

@model("drake_skull", 2.3, BL, lit=BLL)
def drake_skull():
    """The skull of the dragon Balmung slew, risen in a storm of its own blood: it rears, its jaw falls open, light roars out of it, and it breaks up into rubies."""
    mo = {}; bone("root", None, (0, 0, 0)); s = 2.0; C = V(0, 40, 6); H = bone("skull", "root", C); J = bone("jaw", H, C + V(0, -4, 6)); _skull(H, J, s, C); t = 0.42; z = lin(1.6, 2.25)
    mo[H] = {"position": [0, f"-46 * (1 - {up(0, 0.34, 0.08)}) + 16 * {z}", f"-8 * {up(t, t + 0.2)}"], "rotation": [f"-24 * {up(0.05, 0.3)} * (1 - {lin(t - 0.06, t + 0.08)}) + math.sin({T} * 2400) * 2 * {show(t, 1.1)}", 0, 0], "scale": f"math.max(0.001, {up(0, 0.2, 0.1)} * (1 - {z} * {z}))"}; mo[J] = {"rotation": [f"6 + 36 * {up(t - 0.06, t + 0.08, 0.2)} * {gone(1.1, 1.5)}", 0, 0]}
    R = bone("roar", "root", (0, 38, -22))
    for j in range(5): b = bone(f"wave{j}", R, (0, 38, -30)); hoop(b, (0, 38, -30), 12 + 4 * j, 2.6 - 0.3 * j, 2.0, ("white", "sun", "ruby", "amber", "blood")[j], 24, F=UPR); a = t + 0.07 * j; mo[b] = {"position": [0, 0, f"-{52 + 6 * j} * {lin(a, a + 0.5)}"], "scale": f"math.max(0.001, (0.5 + 1.1 * {lin(a, a + 0.5)}) * {show(a, a + 0.5)} * {gone(a + 0.2, a + 0.5)})", "rotation": [0, 0, f"{T} * {(-1) ** j * 160}"]}
    b = bone("breath", R, (0, 36, -26)); [chain(b, (0, 36, -26), V(0.28 * math.cos(k * 0.785), 0.28 * math.sin(k * 0.785), -1), V(-math.sin(k * 0.785), math.cos(k * 0.785), 0), (6, 6.4, 5, 2), (2.0, 1.8, 1.4, 0.8), (17, 16, 15, 12), 5, 0, ("white", "sun", "ruby", "blood")) for k in range(8)]; mo[b] = {"scale": [f"math.max(0.001, {up(t, t + 0.12)} * {gone(0.95, 1.35)})", f"math.max(0.001, {up(t, t + 0.12)} * {gone(0.95, 1.35)})", f"math.max(0.001, {up(t, t + 0.2)})"], "rotation": [0, 0, f"{T} * 260"]}
    for i in range(3): b = bone(f"coil{i}", "root", (0, 0, 0)); P = [circle(i * 120 + k * 24) * (31 - 0.5 * k) + [0, 1 + 3.4 * k, 6] for k in range(20)]; rod(b, P, 20, (6.6, 1.2), (2.6, 0.9), Y, ("clot",) * 6 + ("blood",) * 7 + ("ruby",) * 7, 0.35); mo[b] = {"rotation": [0, f"-{T} * 260", 0], "scale": [f"math.max(0.001, {up(0, 0.25)} * (1 + 0.5 * {lin(1.0, 1.7)}) * {gone(1.1, 1.7)})", f"math.max(0.001, {up(0, 0.4)})", f"math.max(0.001, {up(0, 0.25)} * (1 + 0.5 * {lin(1.0, 1.7)}) * {gone(1.1, 1.7)})"]}
    shards(mo, 22, ("ruby", "bone", "amber", "blood"), 14, 60, 34, 1.6, 2.28, 41, (2.4, 5.4), y=44); return mo

@model("drake_fall", 2.6, BL, lit=BLL)
def drake_fall():
    """The dragonslayer's stroke: Balmung as tall as a keep, driven down to the guard's length; the ground cracks gold, and the dragon's blood comes up through it in a crown of rubies."""
    mo = {}; bone("root", None, (0, 0, 0)); t = 0.26; w = bone("sword", "root", (0, 0, 0)); great(w, "balmung", 1.75, roll(180), (0, 152, 0)); z = lin(1.95, 2.25)
    mo[w] = {"position": [0, f"{drop(250, 0, t)} + 40 * {z}", 0], "rotation": [f"math.sin({T} * 3000) * 2.0 * {gone(t, 0.6)} * {show(t, 9)}", f"-70 * (1 - {up(0, t)})", 0], "scale": [f"math.max(0.001, 1 - {z} * {z})", f"math.max(0.001, 1 - {z} * {z})", f"math.max(0.001, 1 - {z} * {z})"]}
    a_ = bone("aura", "root", (0, 0, 0)); [box(a_, circle(k * 45) * 17 + [0, 80, 0], (1.7, 150 + 24 * (k % 3), 1.0), np.stack([np.cross(Y, circle(k * 45)), Y, circle(k * 45)], axis=1), ("amber", "sun", "ruby", "sun")[k % 4]) for k in range(8)]; mo[a_] = {"rotation": [0, f"{T} * 200", 0], "scale": [f"math.max(0.001, (0.6 + 0.8 * {up(t, t + 0.5)}) * {show(t, 1.0)})", f"math.max(0.001, {up(t, t + 0.12)} * {gone(0.4, 1.0)})", f"math.max(0.001, (0.6 + 0.8 * {up(t, t + 0.5)}) * {show(t, 1.0)})"]}
    fissures(mo, "crack", 9, 84, 5.2, ("clot", "amber", "white"), t, 2.55, 17); r = np.random.default_rng(3)
    for j, (R, n, L, ww) in enumerate(((25, 7, 48, 11), (44, 10, 38, 9.6), (65, 12, 24, 8))):
        for i in range(n):
            a = i * 360 / n + 19 * j; u = circle(a); p = u * R * r.uniform(0.93, 1.07); b = bone(f"ruby{j}_{i}", "root", p); l = L * r.uniform(0.75, 1.25); sd = np.cross(u, Y); crystal(b, p - [0, 4, 0], u * 0.6 + Y + sd * r.uniform(-0.2, 0.2), l, ww, ("clot", "blood", "ruby") if i % 3 else ("blood", "ruby", "white"), sd, 6); crystal(b, p + sd * 5 - [0, 3, 0], u * 0.9 + Y + sd * 0.5, l * 0.5, ww * 0.6, ("clot", "ruby", "sun"), sd, 4)
            s = t + 0.05 + 0.1 * j + 0.008 * (i * 5 % 7); mo[b] = {"position": [0, f"-{l + 8:.0f} * (1 - {up(s, s + 0.14, 0.2)}) - {l + 8:.0f} * (1 - {gone(1.75 + 0.05 * j, 2.4)})", 0], "scale": show(s, 2.42)}
    q = bone("wave", "root", (0, 0, 0)); hoop(q, (0, 1.6, 0), 40, 4.6, 3.0, "sun", 40); hoop(q, (0, 1.2, 0), 35, 2.8, 2.0, "blood", 40); hoop(q, (0, 2.0, 0), 43.4, 1.6, 2.4, "white", 40); g = f"math.max(0.001, (0.2 + 1.9 * {up(t, t + 0.7)}) * {show(t, t + 0.78)})"; mo[q] = {"scale": [g, f"math.max(0.01, 1.4 * {gone(t + 0.15, t + 0.76)})", g]}
    shards(mo, 24, ("ruby", "amber", "blood", "sun"), 18, 86, 62, t, 1.4, 19, (2.0, 5.0)); shards(mo, 16, ("sun", "amber", "white", "ruby"), 12, 56, 46, 1.95, 2.58, 20, (2.4, 6.0), y=80); return mo

NAMES = {"tide_crest": ("Tide's Crest", "조류의 물마루"), "tide_shark": ("Shark of the Deep", "심해 상어"), "tide_trident": ("Trident of the Sea", "해신의 삼지창"), "ice_lance": ("Lance of Ice", "빙창"), "ice_prison": ("Gaol of Ice", "얼음 감옥"), "ice_fall": ("Glacier's Tooth", "빙하의 송곳니"),
         "star_chain": ("Holy Chains", "성스러운 사슬"), "star_sphere": ("Armillary Sphere", "별의 천구"), "star_pillar": ("Pillar of Judgment", "심판의 빛기둥"), "star_seal": ("Seven Stars", "일곱 별자리"), "judge_throw": ("Thrown Judgment", "던져진 심판"), "judge_hammer": ("Hammer of Heaven", "하늘의 망치"), "judge_quake": ("Holy Quake", "성광 진동"), "judge_bolt": ("Golden Lightning", "금빛 벼락"),
         "night_gate": ("Nightmare's Gate", "악몽의 문"), "night_eye": ("Eye of Dread", "공포의 눈"), "night_wraith": ("Wraith", "원혼"), "night_hands": ("Hands of Night", "악몽의 손"), "levi_jaws": ("Leviathan's Jaws", "레비아탄의 턱"), "abyss_maw": ("Maw of the Abyss", "심연의 아가리"),
         "drake_blade": ("Balmung's Shade", "발뭉의 환영"), "drake_wings": ("Wings of Blood", "피의 날개"), "drake_skull": ("Dragon's Skull", "용의 해골"), "drake_fall": ("Dragonslayer", "용살검")}
S.VIEW.update({"tide_crest": (150, 24, 4.6, 14), "tide_shark": (125, 14, 5.2, 0), "tide_trident": (150, 12, 1.55, 90), "ice_lance": (120, 14, 7.0, 0), "ice_prison": (150, 20, 3.0, 34), "ice_fall": (150, 14, 1.7, 80), "star_chain": (150, 20, 5.0, 22), "star_sphere": (150, 12, 5.4, 0), "star_pillar": (150, 10, 1.6, 100), "star_seal": (150, 26, 1.9, 40),
    "judge_throw": (120, 10, 3.6, 0), "judge_hammer": (110, 10, 1.35, 90), "judge_quake": (150, 26, 2.4, 14), "judge_bolt": (150, 6, 1.6, 110), "night_gate": (160, 8, 3.4, 42), "night_eye": (155, 6, 5.0, -4), "night_wraith": (135, 14, 5.6, 0), "night_hands": (160, 14, 2.1, 50), "levi_jaws": (125, 14, 3.2, 22), "leviathan": (120, 20, 1.4, 0), "abyss_maw": (150, 26, 2.1, 22), "drake_blade": (125, 20, 5.0, 0), "drake_wings": (20, 8, 3.0, 22), "drake_skull": (135, 10, 2.7, 40), "drake_fall": (150, 12, 1.55, 90)})
AIR = ("tide_shark", "ice_lance", "star_sphere", "judge_throw", "night_eye", "night_wraith", "leviathan", "drake_blade")              # (models that hang in the air: the preview shows them under y = 0 too)
