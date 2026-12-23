"""What the Black Dragon's domain is made of (흑룡의 영역 「용린옥」): registered with the rest by tools/spectacle3d.py, set down by BP/scripts/heukryong.js.

  black_dome    a vault of the dragon's own scales: they come up out of the ground at the edge, course upon course, and close over; the ground within turns to the same black
                scales, lapping outward; at CUT one line goes through all of it, the upper part slides off along that line, and every scale of it falls
  black_cut     one cut, already made: a sliver as thin as paper, black, a pale light at the heart of it; it stands a moment, then parts down its length
  black_rift    the air cut through from top to bottom, and what is behind it
  black_scales  the scales a blow breaks loose
"""
import math
import numpy as np
import spectacle3d as S
from spectacle3d import T, bone, box, chain, hoop, model, up, yaw, roll, pitch, D
from beastfx3d import rgb, about, UP
from colossus3d import V_, ease

BK = {"ink": rgb("08050f 0c0817 120c20 1a1230 261a44"), "jet": rgb("120c20 181029 1f1536 2e1f50 42306c"), "coal": rgb("1a1230 231940 2e2152 422f70 5c4496"), "steel": rgb("2e2152 3c2b66 4d387e 684e9e 8a6ec0"), "lip": rgb("5c4496 7459ae 8d74c4 ab95d8 cabce8"),
      "dye": rgb("2c0e52 38165f 421a70 54268a 5e2c96"), "floor": rgb("05030a 07050d 0a0712 0e0a19 140e24"), "sheen": rgb("0e0a19 140e24 1c1430 261c42 352858"), "violet": rgb("421a70 522684 5e2c96 744098 844eba"), "glow": rgb("844eba 9a68cc ba90de d2b2ec e6d2f6"), "white": rgb("d2b2ec e6d2f6 f4eafb ffffff ffffff")}
LIT = ("violet", "glow", "white", "dye")
R = 48.0; ROWS, COLS = 11, 22; CLOSED = 1.75; CUT = 6.0; N_ = D.unit(V_(0.15, 0.955, -0.26)); C_ = 31.0      # (N_, C_: the plane it is cut along: whatever lies beyond it is the upper part, and slides off forward, away from the wielder)

def scale(b, c, o, d, w, l, big=1.0, hot=False, lip=(), faces=0):
    """One scale at `c`: `o` the way out of the vault, `d` the way its point lies. Seen from within as much as from without: each lies over the next, a cold light down its lip and a keel on it."""
    lip = list(lip); s = D.unit(np.cross(d, o)); F = np.stack([s, o, np.cross(s, o)], 1); F = F if np.linalg.det(F) > 0 else F @ np.diag([-1, 1, 1]); q = lambda x, y, z: c + s * x + o * y + d * z
    lean = F @ pitch(0)
    for z, ww, ll, m in ((-0.20, 1.0, 0.62, "ink"), (0.16, 0.86, 0.36, "jet" if faces >= 0 else "ink"), (0.36, 0.60, 0.24, "jet"), (0.50, 0.32, 0.18, "coal" if faces >= 0 else "jet")): box(b, q(0, 0, z * l), (w * ww, 2.6 * big, l * ll), lean, m)      # (its body: broad at the root, drawn to a point)
    for y in (-1.6 * big, 1.6 * big) if faces == 0 else (1.6 * faces * big,):      # (either face, or the one that shows: a keel, and an edge that catches a little light toward the point; not two alike)
        k = lip.pop(0) if lip else 0; faces >= 0 and box(b, q(0, y, 0.02 * l), (w * 0.09, 1.0, l * 0.84), lean, "coal")
        for e in (1, -1): box(b, q(e * w * 0.27, y, 0.37 * l), (w * 0.42, 0.8, l * (0.05 if faces >= 0 else 0.075)), lean @ yaw(-e * 38), ("steel", "coal", "steel", "coal", "lip")[k] if faces >= 0 else ("steel", "steel", "coal", "steel", "violet")[k])
        if faces >= 0: [box(b, q(e * w * 0.42, y * 0.7, -0.04 * l), (w * 0.05, 0.9, l * 0.42), lean, "coal") for e in (1, -1)]
    if hot: box(b, q(0, -0.3, -0.42 * l), (w * 1.04, 2.2, l * 0.09), lean, "dye"); box(b, q(0, -0.8, -0.42 * l), (w * 0.8, 2.0, l * 0.04), lean, "violet")

@model("black_dome", 8.4, BK, lit=LIT)
def black_dome():
    mo = {}; r = np.random.default_rng(44); bone("root", None, (0, 0, 0)); us = bone("upper", "root", (0, 0, 0)); slope = D.unit(V_(N_[0], 0, N_[2]) * -1 + 0 * UP); down = D.unit(np.cross(np.cross(N_, UP), N_)) * -1; down = down if down[1] < 0 else -down
    q = f"math.clamp(({T} - {CUT + 0.32:.2f}) / 1.5, 0, 1)"; mo[us] = {"position": [f"{down[0] * 46:.1f} * {q} * {q}", f"{down[1] * 46:.1f} * {q} * {q}", f"{down[2] * 46:.1f} * {q} * {q}"]}
    dth = 90 / (ROWS - 0.5)
    for j in range(ROWS):
        lat = math.radians(min(89, dth * (j + 0.25))); n = max(5, int(round(COLS * math.cos(lat) ** 0.9))); w = 2 * math.pi * R * math.cos(lat) / n * 1.30 if j < ROWS - 1 else 13; l = R * math.radians(dth) * 1.75; t0 = 0.10 + (CLOSED - 0.55) * (j / ROWS) ** 0.9
        for i in range(n):
            a = 360 / n * (i + 0.5 * (j % 2)); u, t = about(a); u, t = np.array(u, float), np.array(t, float); o = u * math.cos(lat) + UP * math.sin(lat); d = D.unit(u * math.sin(lat) - UP * math.cos(lat)); c = o * (R + (1.5 if (i + j) % 2 else 0)); high = c @ N_ > C_; par = us if high else "root"
            b = bone(f"s{j}_{i}", par, c); rr = r.uniform(-1, 1, 4); tilt = D.unit(d + o * r.uniform(0.06, 0.24) + np.cross(d, o) * r.uniform(-0.10, 0.10)); scale(b, c, D.unit(np.cross(np.cross(tilt, o), tilt)), tilt, w * r.uniform(0.94, 1.12), l * r.uniform(0.92, 1.16), 1.0, False, r.integers(0, 5, 1), 1)
            ti = D.unit(d - o * r.uniform(0.13, 0.20)); scale(b, c - o * 4.6, D.unit(np.cross(np.cross(ti, o), ti)), ti, w * 1.02, l * 1.08, 1.0, False, r.integers(0, 5, 1), -1)
            # it comes up out of the ground and lies down over the one below; then, once cut, it comes loose and falls, turning, through the ground
            g = f"(1 - {up(t0 + 0.02 * (i % 3), t0 + 0.55 + 0.02 * (i % 3), 0.0)})"; far = 14 + (R * math.sin(lat) + 12) * (1 if j < 2 else 0.45); swing = D.unit(np.cross(o, UP) + 1e-6)
            f0 = (CUT + 0.75 + 0.55 * r.random() + 0.25 * (1 - math.sin(lat))) if high else (CUT + 0.95 + 0.7 * r.random() + 0.35 * math.sin(lat)); z = f"math.max(0, {T} - {f0:.2f})"; v = u * r.uniform(34, 64) + UP * r.uniform(0, 22) + (V_(0, 0, -40) if high else 0); G = 105
            mo[b] = {"position": [f"{v[k] - (0 if k != 1 else 0):.1f} * {z}" + (f" - {G} * {z} * {z} - {far:.0f} * {g}" if k == 1 else f" + {u[k] * 9:.1f} * {g}") for k in range(3)],
                     "rotation": [f"{rr[0] * 210:.0f} * {z} + {swing[0] * 75:.0f} * {g}", f"{rr[1] * 150:.0f} * {z}", f"{rr[2] * 210:.0f} * {z} + {swing[2] * 75:.0f} * {g}"]}
            mo[b]["scale"] = f"({T} > {t0:.2f} ? 1 : 0.001)"
    # the line it is cut along: there at once, all the way round, a moment before anything moves
    F = D.frame_of(np.cross(N_, D.unit(np.cross(N_, V_(0, 0, 1)))), N_); sx = D.unit(np.cross(N_, V_(0, 0, 1))); F = np.stack([sx, N_, np.cross(sx, N_)], 1); F = F if np.linalg.det(F) > 0 else F @ np.diag([-1, 1, 1]); rad = math.sqrt(R * R - C_ * C_)
    for g in range(6):
        b = bone(f"line{g}", "root", N_ * C_); hoop(b, N_ * C_, rad - 1.5, 5.0, 0.9, "white", 5, 60 * g, 60 * g + 60, F=F); hoop(b, N_ * C_, rad - 1.2, 4.0, 2.4, "glow", 5, 60 * g, 60 * g + 60, F=F); hoop(b, N_ * C_, rad - 0.6, 3.0, 4.6, "ink", 5, 60 * g, 60 * g + 60, F=F); t = CUT + 0.03 * min(g, 5 - g)
        mo[b] = {"scale": f"({T} > {t:.2f} && {T} < {CUT + 0.62:.2f} ? 1 : 0.001)"}
    # the ground: scales too, lapping outward from the middle, each a little askew, so that the light lies on it unevenly; violet in the seams
    for j in range(8):
        rad = 3.2 + 6.0 * j; n = 1 if j == 0 else int(round(2 * math.pi * rad / 7.4))
        for i in range(n):
            u, t = (np.array(v_, float) for v_ in about(360 / n * (i + 0.5 * (j % 2)))); u = u if j else V_(0, 0, 0); d = u if j else V_(0, 0, -1); s = V_(-d[2], 0, d[0]); w = 2 * math.pi * rad / n * 1.16 if j else 13; sec = f"g{j}_{i * 6 // n}"
            if sec not in S.BONES: bone(sec, "root", u * rad); t0 = 0.05 + 0.13 * j; mo[sec] = {"position": [0, f"-7 * (1 - {up(t0, t0 + 0.4, 0.3)}) - 9 * {ease(CUT + 1.3 + 0.06 * (7 - j), CUT + 2.2)}", 0], "scale": f"({T} > {t0:.2f} ? 1 : 0.001)"}
            c = u * rad + UP * 0.25; f = np.stack([s, UP, d], 1); f = f if np.linalg.det(f) > 0 else f @ np.diag([-1, 1, 1]); f = f @ pitch(r.uniform(1.0, 3.2)) @ roll(r.uniform(-2, 2)); m = ("floor", "floor", "ink")[int(r.integers(0, 3))]
            box(sec, c - UP * 0.35, (w * 1.12, 0.5, 9.6 if j else 13), S.I3 if not j else np.stack([s, UP, d], 1) if np.linalg.det(np.stack([s, UP, d], 1)) > 0 else np.stack([-s, UP, d], 1), "floor"); box(sec, c, (w, 0.9, 6.6), f, m); box(sec, c + d * 3.4, (w * 0.56, 0.9, 2.2), f, m); box(sec, c + d * 1.0 + UP * 0.30, (w * 0.08, 0.5, 6.0), f, "sheen"); box(sec, c + d * 4.3 + UP * 0.12, (w * 0.5, 0.8, 0.4), f, "sheen" if (i + j) % 7 else "steel"); (i * 3 + j) % 4 == 0 and box(sec, c - d * 3.0 + UP * 0.05, (w * 1.0, 0.8, 0.8), f, "violet")
    return mo

@model("black_cut", 0.62, BK, lit=LIT)
def black_cut():
    """It lies along x, six blocks and a half from end to end, at size 1. It is there all at once; then the two halves of it part, and are gone from the middle outward."""
    mo = {}; bone("root", None, (0, 0, 0)); L = 52.0; n = 13
    for k in range(-n, n + 1):
        f = abs(k) / (n + 0.6); w = 4.4 * (1 - f ** 1.7) + 0.4; x = L * k / n; bow = 5.0 * f * f; seg = L / n * 1.08; b = bone(f"p{k + n}", "root", (x, 0, 0)); t = 0.20 + 0.20 * (1 - f)
        for sg in (1, -1): h = bone(f"h{k + n}{'a' if sg > 0 else 'b'}", b, (x, 0, 0)); box(h, (x, bow + sg * w * 0.52, 0), (seg, w * 0.62, 1.5), roll(math.degrees(math.atan2(2 * bow, abs(x) + 0.1)) * (1 if k > 0 else -1) if k else 0), "ink"); box(h, (x, bow + sg * w * 0.24, 0), (seg, w * 0.34, 2.0), S.I3, "violet"); mo[h] = {"position": [0, f"{sg * 5.5:.1f} * {ease(0.24, 0.6)}", 0]}
        box(b, (x, bow, 0), (seg, max(0.35, w * 0.26), 2.6), S.I3, "white" if f < 0.8 else "glow"); mo[b] = {"scale": [1, f"({T} > {0.022 * f:.3f} ? 1 : 0.001)", 1]}
    return mo

@model("black_scales", 1.3, BK, lit=LIT)
def black_scales():
    """A dozen of them, struck loose: each its own way, turning over, and down through the ground."""
    mo = {}; r = np.random.default_rng(9); bone("root", None, (0, 0, 0))
    for k in range(14):
        u, t = (np.array(v_, float) for v_ in about(k * 137.5)); p = u * r.uniform(1, 5) + UP * r.uniform(8, 24); b = bone(f"k{k}", "root", p); l = r.uniform(5, 10); d = D.unit(u + UP * r.uniform(-0.6, 0.8)); scale(b, p, D.unit(np.cross(d, t)), d, l * 0.72, l, 0.42, k % 3 == 0); v = u * r.uniform(26, 62); h = r.uniform(40, 110); w = r.uniform(-500, 500, 3)
        mo[b] = {"position": [f"{v[0]:.0f} * {T}", f"{h:.0f} * {T} - 150 * {T} * {T}", f"{v[2]:.0f} * {T}"], "rotation": [f"{x:.0f} * {T}" for x in w]}
    return mo

@model("black_rift", 1.5, BK, lit=LIT)
def black_rift():
    """The air itself cut through, facing its viewer: one great slit from high on one side to the ground on the other, two lesser ones across it - long and thin as a razor's, nothing at all within them, a hair of violet along each lip. They run open from end to end; then what was cut slips along the cut, and comes down in splinters."""
    mo = {}; r = np.random.default_rng(31); bone("root", None, (0, 0, 0))
    for g, (cx, cy, z, ang, L, W, t0, t1) in enumerate(((0, 66, 0, 62, 164, 8.4, 0.0, 0.66), (-5, 74, 3.0, 118, 118, 5.0, 0.07, 0.72), (6, 50, -3.0, 17, 104, 4.4, 0.13, 0.78))):
        a = math.radians(ang); d, u = V_(math.cos(a), math.sin(a), 0), V_(-math.sin(a), math.cos(a), 0); n = max(9, int(L / 9)); F = roll(ang); F = F if abs((F @ V_(1, 0, 0)) @ d) > 0.99 else roll(-ang)
        for k in range(n):
            f = 2 * (k + 0.5) / n - 1; w = W * (1 - abs(f) ** 1.7) + 0.7; bow = 7.0 * (1 - f * f) * (1 if g % 2 else -1) * L / 164; l = L / n * 1.10; tilt = roll((1 if (F @ V_(1, 0, 0)) @ d > 0 else -1) * 0) @ F
            for sg in (1, -1):                                              # its two lips: each its own side of the cut
                c = V_(cx, cy, z) + d * (f * L / 2) + u * bow; b = bone(f"c{g}_{k}_{'a' if sg > 0 else 'b'}", "root", c); box(b, c + u * sg * w * 0.26, (l, w * 0.54, 1.6), tilt, "floor"); box(b, c + u * sg * (w * 0.5 + 0.35), (l * 1.02, 0.95, 2.6), tilt, "violet"); abs(f) < 0.9 and box(b, c + u * sg * (w * 0.5 - 0.15), (l * 1.02, 0.35, 3.0), tilt, "glow" if g else "white")
                on = t0 + 0.055 * (1 - f); tf = t1 + 0.16 * (1 - (c[1] / 140)) + r.uniform(0, 0.05); q = f"math.max(0, {T} - {tf:.2f})"; sl = f"{sg * (5.0 if not g else 3.4):.1f} * {ease(t0 + 0.20, t0 + 0.34)}"; v = u * sg * r.uniform(14, 40) + d * r.uniform(-12, 12); up_ = r.uniform(0, 30)
                mo[b] = {"scale": [f"({T} > {on:.3f} ? 1 : 0.001)"] * 3, "position": [f"{d[0]:.3f} * {sl} + {v[0]:.0f} * {q}", f"{d[1]:.3f} * {sl} + {v[1] + up_:.0f} * {q} - {r.uniform(300, 420):.0f} * {q} * {q}", f"{r.uniform(-30, 30):.0f} * {q}"], "rotation": [f"{r.uniform(-300, 300):.0f} * {q}", f"{r.uniform(-120, 120):.0f} * {q}", f"{r.uniform(-240, 240):.0f} * {q}"]}
    for k in range(22):                                                     # what is struck out of it: thin splinters of the dark, each with one lit edge
        a = math.radians((62, 118, 17)[k % 3]); f = r.uniform(-0.8, 0.8); c = V_((0, -5, 6)[k % 3], (66, 74, 50)[k % 3], 0) + V_(math.cos(a), math.sin(a), 0) * f * 62; o = D.unit(V_(-math.sin(a), math.cos(a), 0) * (1 if k % 2 else -1) + r.normal(size=3) * 0.45); l = r.uniform(6, 15); w = l * r.uniform(0.16, 0.30); b = bone(f"s{k}", "root", c); F = D.frame_of(o, r.normal(size=3))
        box(b, c, (w, 0.8, l), F, "ink"); box(b, c + o * l * 0.58, (w * 0.5, 0.7, l * 0.34), F, "jet"); box(b, c + F @ V_(w * 0.5, 0, 0), (0.6, 1.0, l * 0.9), F, "violet"); t0 = (0.0, 0.07, 0.13)[k % 3] + 0.05; q = f"math.max(0, {T} - {t0:.2f})"; v = o * r.uniform(60, 150); v[1] += r.uniform(10, 50)
        mo[b] = {"scale": [f"({T} > {t0:.2f} ? 1 : 0.001)"] * 3, "position": [f"{v[0]:.0f} * {q}", f"{v[1]:.0f} * {q} - 170 * {q} * {q}", f"{v[2]:.0f} * {q}"], "rotation": [f"{x:.0f} * {q}" for x in r.uniform(-420, 420, 3)]}
    return mo
COLOSSI = ("black_dome", "black_rift")
NAMES = {"black_dome": ("Vault of Scales", "용린옥"), "black_cut": ("Black Cut", "흑룡의 참격"), "black_rift": ("Black Rift", "묵참"), "black_scales": ("Black Scales", "흑룡의 비늘")}
VIEW = {"black_dome": (150, 14, 2.6, 26), "black_cut": (165, 8, 5.0, 0), "black_rift": (165, 5, 2.3, 66), "black_scales": (150, 10, 4.0, 16)}
