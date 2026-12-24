"""What the Black Dragon's domain is made of (흑룡: 공간붕괴, 묵참): registered with the rest by tools/spectacle3d.py, set down by BP/scripts/heukryong.js.

  black_tear    space torn from the sky to the ground: at one stroke, and all that lies about is drawn in
  black_mend    the same, as it shuts
  black_way     the same, from within
  black_realm   what is within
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
      "dye": rgb("2c0e52 38165f 421a70 54268a 5e2c96"), "floor": rgb("05030a 07050d 0a0712 0e0a19 140e24"), "sheen": rgb("0e0a19 140e24 1c1430 261c42 352858"), "violet": rgb("421a70 522684 5e2c96 744098 844eba"), "glow": rgb("844eba 9a68cc ba90de d2b2ec e6d2f6"), "white": rgb("d2b2ec e6d2f6 f4eafb ffffff ffffff"), "light": rgb("dcc8f2 e4d4f6 eadef8 f0e6fb f6f0fd")}
LIT = ("violet", "glow", "white", "dye", "light")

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

def scar(SLASH, TORN, SHUT, tear=False, mend=False, way=False):
    """A scar in space, from the sky to the ground, facing its viewer (heukryong.js: size 4; twenty-seven blocks of it). The sword comes down (SLASH), and there it is: a black that has no end to it, its edges
    broken as a pane breaks; and from every tooth of them cracks run out through the air. It goes on opening (TORN), and what lies near is drawn in. When it shuts (SHUT) all the space about it, cracked through,
    falls out in splinters. `way`: the same from the other side - what shows through it is the light."""
    mo = {}; r = np.random.default_rng(77); bone("root", None, (0, 0, 0)); H, n, y0 = 112.0, 28, 32.0; h = H / n
    mid = lambda y: float(np.interp(y, (0, 17, 39, 58, 82, 112), (-3.0, 1.2, -1.6, 2.2, 0.2, 4.5)))      # (all but straight: it goes over a little, and back, as glass goes)
    EDGE = {1: ((-1, 9, 15, 27, 33, 46, 53, 66, 71, 86, 91, 104, 113), (3, 10, 5, 19, 9, 17, 10, 21, 8, 13, 5, 7, 0)), -1: ((-1, 6, 19, 25, 39, 44, 60, 65, 78, 84, 97, 101, 113), (5, 4, 15, 7, 20, 11, 16, 6, 15, 7, 9, 3, 0))}      # (either side of it broken its own way: straight from tooth to tooth)
    half = lambda y, sg: float(np.interp(y, *EDGE[sg])) + 0.4
    SNAPS = (0.20, 0.42, 0.56)      # (`tear`: the sword has gone by, and there is a line, no more. It cracks; and again, and again, further each time; nothing, for a breath; and then it gives)
    opened = (lambda d, y: f"(0.045 * {ease(SLASH, SLASH + 0.1)}" + "".join(f" + {v} * {ease(q, q + 0.05)}" for q, v in zip(SNAPS, (0.03, 0.045, 0.06))) + f" + 0.62 * {ease(TORN + d * 0.4, TORN + 0.16 + d * 0.4)} + 0.20 * {ease(TORN + 0.2 + d, TORN + 1.9)} + 0.016 * math.sin({T} * 520 + {y * 3:.0f}))") if tear else lambda d, y: f"(({0.07 if way else 0.46} * {ease(SLASH + 0.10 + (H - y) * 0.0012, SLASH + 0.20 + (H - y) * 0.0012)} + {0.93 if way else 0.40} * {ease(TORN + d, TORN + (0.12 if way else 1.1) + d)} + {0 if way else 0.14} * {ease(TORN + 0.9 + d, TORN + 2.4)} + 0.02 * math.sin({T} * 520 + {y * 3:.0f})) * (1 - {ease(SHUT + d * 0.4, SHUT + 0.13 + d * 0.4)}))"
    for k in range(n):
        y = h * (k + 0.5); d = 0.0042 * abs(y - y0); x = mid(y); op = opened(d, y); on = SLASH + (H - y) * 0.0012; there = f"({T} > {on:.3f} && {T} < {SHUT + 0.13 + d * 0.4:.2f} ? 1 : 0.001)"
        for sg in (1, -1):                                                                                              # nothing: as deep as it is wide; then its edge, white, and thin as a hair
            W = half(y, sg); sl = half(y + h / 2, sg) - half(y - h / 2, sg); g = bone(f"v{k}{'a' if sg > 0 else 'b'}", "root", (x, y, 0)); mo[g] = {"scale": [f"{there} * {op}", there, there]}
            box(g, (x + sg * W * 0.55, y, 15), (W * 1.12 + 2, h * 1.03, 1.2), S.I3, "light" if way else "floor"); box(g, (x + sg * (W + 0.7), y, 7.6), (1.4, h * 1.03, 14.6), S.I3, "glow" if way else "floor"); box(g, (x + sg * (W + 0.2), y, 3.2), (1.2, h * 1.03, 1.0), S.I3, "dye")
            e = bone(f"l{k}{'a' if sg > 0 else 'b'}", "root", (x, y, 0)); mo[e] = {"position": [f"{-sg * W:.2f} * {op}", 0, 0], "scale": there}; ln = math.hypot(sl, h) * 1.06; F = roll(math.degrees(math.atan2(sl, h)) * sg); F = F if (F @ UP)[0] * sl * sg >= 0 else F.T
            box(e, (x, y, -0.6), (0.5, ln, 1.4), F, "white" if k % 3 else "glow"); box(e, V_(x, y, 0) + V_(sg * 0.9, 0, 0), (1.3, ln, 1.2), F, "violet")
    AT = []                                                                                                             # the cracks: out of every tooth, black, a hair of violet on them, forking, each with its kin joined across as a pane's are
    def crack(b, p, q, w0, w1):
        d_ = q - p; l = float(np.hypot(*d_[:2])); a_ = math.atan2(d_[1], d_[0]); F = np.array([[math.cos(a_), -math.sin(a_), 0], [math.sin(a_), math.cos(a_), 0], [0, 0, 1]]); m_ = (p + q) / 2
        for f_ in (0, 1): w = (w0 * (0.75 - 0.5 * f_) + w1 * (0.25 + 0.5 * f_)); c = p + d_ * (0.25 + 0.5 * f_); box(b, c, (l * 0.53, w, 1.2), F, "floor"); box(b, c + F @ V_(0, w * 0.5 + 0.18, -0.1), (l * 0.53, 0.42, 1.5), F, "violet" if w > 1.0 else "dye"); w > 1.3 and box(b, c - F @ V_(0, w * 0.5 + 0.10, -0.1), (l * 0.53, 0.28, 1.4), F, "glow")
    for sg in (1, -1):
        prev = None
        for i, (y, a) in enumerate(zip(EDGE[sg][0][1:-1], (-52, -16, -40, 10, -24, 28, -10, 42, 16, 56, 70))):
            d = 0.0042 * abs(y - y0); W = half(y, sg); big = 1.0 if i % 2 else 0.72; stages = []
            for j in range(3):
                g = bone(f"q{i}_{j}{'a' if sg > 0 else 'b'}", "root", (mid(y), y, 0)); t0 = (SLASH + 0.20 + (H - y) * 0.0012 + 0.05 * (i % 3), (TORN - 1.6 + 0.12 * ((i * 5) % 11)) if way else TORN + 0.05 + 0.05 * ((i * 5) % 11), TORN + d + (0.06 if way else 0.8 + 0.06 * ((i * 7) % 11)))[j]; t0 = SNAPS[j] + 0.012 * ((i * 5) % 7) if tear else t0; mo[g] = {"position": [f"{-sg * W:.2f} * {opened(d, y)}", 0, 0], "scale": f"({T} > {t0:.2f} && {T} < {SHUT + 0.20 + 0.2 * (1 - y / H):.2f} ? 1 : 0.001)"}; stages.append(g)
            p = V_(mid(y), y, 0.4 + 0.5 * (i % 3)); A = math.radians(a + r.uniform(-8, 8)); w = 4.4 * big; joints = [p]
            for j, l in enumerate((15, 17, 21)):
                A2 = A + math.radians((1 if (i + j) % 2 else -1) * r.uniform(9, 24)); q = p + V_(sg * math.cos(A2), math.sin(A2), 0) * l * big * r.uniform(0.85, 1.2); q[1] = max(1.5, q[1]); w1 = w * 0.55; crack(stages[j], p, q, w, w1)
                B = A2 + math.radians((-1 if (i + j) % 2 else 1) * r.uniform(34, 58)); f = p + (q - p) * r.uniform(0.35, 0.7); e = f + V_(sg * math.cos(B), math.sin(B), 0) * l * big * r.uniform(0.5, 0.8); e[1] = max(1.0, e[1]); crack(stages[j], f, e, w * 0.5, 0.35)      # (a fork)
                p, w = q, w1; joints.append(p)
            if prev is not None:                                                                                        # (across, from one to the next)
                for j in (1, 2):
                    if (i + j) % 5: m_ = (prev[j] + joints[j]) / 2 + V_(sg * r.uniform(-4, 1), 0, 0); crack(stages[j], prev[j], m_, 0.9, 0.7); crack(stages[j], m_, joints[j], 0.7, 0.9)
            prev = joints
    for k in range(26 if tear else 0):                                  # and along the ground, from where the sword was brought down (sixty units before it) to the foot of it: a rent that runs out ahead of itself, crooked, and throws branches as the air cracks
        z0, z1 = -62 + 62 * k / 26, -62 + 62 * (k + 1) / 26; xs = [2.6 * math.sin(i_ * 2.4) * math.sin(i_ * 0.7 + 1) * min(1, i_ / 3, (26 - i_) / 3) for i_ in (k, k + 1)]; p, q = V_(xs[0], 0.6, z0), V_(xs[1], 0.6, z1); w = 0.9 + 1.5 * math.sin(math.pi * (k + 1) / 28); F = D.frame_of(D.unit(q - p), UP); l = float(np.linalg.norm(q - p)) * 1.15; on = 0.04 + 0.10 * k / 26
        b = bone(f"e{k}", "root", (p + q) / 2); mo[b] = {"scale": [f"({T} > {on:.3f} ? 0.3" + "".join(f" + 0.2 * {ease(q_, q_ + 0.05)}" for q_ in SNAPS) + f" + 0.7 * {ease(TORN, TORN + 0.3)} : 0.001)", 1, 1]}
        box(b, (p + q) / 2, (w, 1.2, l), F, "floor"); box(b, (p + q) / 2 + F[:, 0] * (w * 0.5 + 0.2), (0.5, 1.5, l), F, "violet"); box(b, (p + q) / 2 - F[:, 0] * (w * 0.5 + 0.2), (0.4, 1.4, l), F, "dye")
        if k % 3 == 1 and k < 25:
            j_ = (k // 2) % 3; sg = 1 if k % 2 else -1; g = bone(f"h{k}", "root", q); mo[g] = {"scale": f"({T} > {SNAPS[j_] + 0.01 * (k % 4):.2f} ? 1 : 0.001)"}; c0 = q; a_ = sg * r.uniform(0.35, 0.75)
            for s_ in range(4): a_ += (0.45 if s_ % 2 else -0.4); L_ = r.uniform(4.5, 9); c1 = c0 + V_(math.sin(a_), 0, math.cos(a_)) * L_; F2 = D.frame_of(D.unit(c1 - c0), UP); w2 = 1.5 * (1 - s_ / 4.4); box(g, (c0 + c1) / 2, (w2, 1.0, L_ * 1.12), F2, "floor"); box(g, (c0 + c1) / 2 + F2[:, 0] * (w2 * 0.5 + 0.12), (0.35, 1.3, L_ * 1.12), F2, "violet"); c0 = c1
    for k in range(46 if mend else 0):                                                                                                 # and when it has shut there is nothing to hold them: splinters of space, great and small
        y = r.uniform(6, 100); sg = 1 if k % 2 else -1; x = mid(y) + sg * r.uniform(1, 42) * (1 - 0.4 * abs(y / 56 - 1)); c = V_(x, y, 0); b = bone(f"p{k}", "root", c); l = r.uniform(7, 19) * (1.25 if k % 5 == 0 else 1); w = l * r.uniform(0.28, 0.5); F = roll(r.uniform(-180, 180)); t0 = SHUT + 0.18 + 0.2 * (1 - y / H); m = ("jet", "ink", "coal")[k % 3]; sk = r.uniform(-0.3, 0.3)
        for f0, f1, ww in ((0, 0.26, 1.0), (0.24, 0.50, 0.72), (0.48, 0.76, 0.42), (0.74, 1.0, 0.16)): box(b, c + F @ V_(l * ((f0 + f1) / 2 - 0.45), sk * w * (f0 + f1), 0), (l * (f1 - f0), w * ww, 0.7), F, m)
        q_ = math.atan2(-w * 0.46 + sk * w * 2, l); box(b, c + F @ V_(l * 0.05, sk * w + w * 0.27, 0), (l * 1.02, 0.45, 0.9), F @ np.array([[math.cos(q_), -math.sin(q_), 0], [math.sin(q_), math.cos(q_), 0], [0, 0, 1]]), "violet"); box(b, c + F @ V_(-l * 0.45, 0, 0), (0.45, w, 0.9), F, "lip" if k % 3 else "glow")
        z = f"math.max(0, {T} - {t0:.2f})"; v = V_(-(x - mid(y)) * r.uniform(0.6, 1.9) + r.uniform(-14, 14), r.uniform(-14, 40), r.uniform(-60, 24)); w3 = r.uniform(-330, 330, 3); mo[b] = {"scale": f"({T} > {t0:.2f} ? 1 : 0.001)", "position": [f"{v[0]:.0f} * {z}", f"{v[1]:.0f} * {z} - 150 * {z} * {z}", f"{v[2]:.0f} * {z}"], "rotation": [f"{q:.0f} * {z}" for q in w3]}
    for k in range(0 if way or mend else 13):                                                                                                 # and within, far in, pieces of it hang in the dark, going down
        y = r.uniform(14, 84); c = V_(mid(y) + r.uniform(-0.55, 0.55) * half(y, 1), y, r.uniform(5, 12)); b = bone(f"i{k}", "root", c); l = r.uniform(3, 9); F = roll(r.uniform(-60, 60)) @ yaw(r.uniform(-50, 50)); box(b, c, (l * 0.4, l, 0.6), F, "ink"); box(b, c + F @ V_(0, l * 0.6, 0), (l * 0.2, l * 0.4, 0.6), F, "ink"); box(b, c + F @ V_(l * 0.21, 0, 0), (0.4, l * 1.1, 0.8), F, "dye" if k % 3 else "violet")
        mo[b] = {"scale": f"({T} > {TORN + 0.22:.2f} && {T} < {SHUT + 0.02:.2f} ? 1 : 0.001)", "position": [0, f"-{r.uniform(4, 9):.1f} * ({T} - {TORN})", 0], "rotation": [f"{r.uniform(-40, 40):.0f} * ({T} - {TORN})", 0, f"{r.uniform(-30, 30):.0f} * ({T} - {TORN})"]}
    for k in range(n):                                                                                                  # the line: down out of nothing; it stands, and shivers; and, when all is shut, is there once more for a moment
        y = h * (k + 0.5); x = mid(y); b = bone(f"n{k}", "root", (x, y, 0)); on = SLASH + (H - y) * 0.0012; lean = roll(-math.degrees(math.atan2(mid(y + h / 2) - mid(y - h / 2), h))); lean = lean if (lean @ UP)[0] * (mid(y + h / 2) - mid(y - h / 2)) >= 0 else lean.T
        box(b, (x, y, 0), (0.7, h * 1.10, 1.2), lean, "white"); box(b, (x, y, 0.5), (1.9, h * 1.10, 0.9), lean, "violet"); box(b, (x, y, 1.1), (3.4, h * 1.06, 0.7), lean, "ink")
        first, last = f"({T} > {on:.3f} && {T} < {on + 0.16:.3f})", f"({T} > {SHUT + 0.10:.2f} && {T} < {SHUT + 0.34:.2f})"; there = f"({first} ? 1 : ({last} ? 1 : 0.001))"; mo[b] = {"scale": [f"({first} ? 1.6 : ({last} ? 1.7 * (1 - {ease(SHUT + 0.2, SHUT + 0.34)}) : 0.001))", there, there]}
    for k in range(40 if tear else 0):                                                                                                 # what lies about, drawn in: up off the ground, faster and faster, and gone into it
        a = r.uniform(-1.25, 1.25); R_ = r.uniform(30, 64); s_ = V_(math.sin(a) * R_, r.uniform(0, 6), -math.cos(a) * R_ * 0.8 - 6); y = r.uniform(12, 74); e = V_(mid(y) + r.uniform(-5, 5), y, 20); t0 = TORN + r.uniform(0, 1.5); t1 = t0 + r.uniform(0.55, 0.8); s_[2] = min(s_[2], -4); b = bone(f"d{k}", "root", s_); u = f"math.clamp(({T} - {t0:.2f}) / {t1 - t0:.2f}, 0, 1)"; l = r.uniform(2.5, 6.0); F = D.frame_of(D.unit(r.normal(size=3)), r.normal(size=3))
        box(b, s_, (l * 0.55, l * 0.14, l), F, ("jet", "coal", "ink")[k % 3]); box(b, s_ + F @ V_(0, 0, l * 0.6), (l * 0.28, l * 0.12, l * 0.4), F, "jet"); k % 3 == 0 and box(b, s_ + F @ V_(l * 0.28, 0, 0), (0.4, l * 0.18, l * 0.9), F, "violet")
        g_ = e - s_; w3 = r.uniform(-500, 500, 3); mo[b] = {"scale": f"({T} > {t0:.2f} && {T} < {t1:.2f} ? 1 : 0.001)", "position": [f"{-g_[0]:.1f} * {u} * {u}", f"{g_[1]:.1f} * {u} * (1.5 - 0.5 * {u})", f"{g_[2]:.1f} * {u} * {u}"], "rotation": [f"{q:.0f} * {u}" for q in w3]}
    for k in range(0 if mend else 12):                                                                                                 # the ground at its foot, broken along the same line and forced up
        sg = 1 if k % 2 else -1; a = r.uniform(2, 20); z = r.uniform(-12, 6); b = bone(f"g{k}", "root", (sg * a + mid(0), 0, z)); t0 = SLASH + 0.14 + 0.006 * a; l = r.uniform(5, 9.5); F = yaw(r.uniform(-50, 50)) @ roll(-sg * r.uniform(24, 62)); c = V_(sg * a + mid(0), 1.0, z); box(b, c, (l, 1.7, l * 0.6), F, ("ink", "jet")[k % 3 == 0]); box(b, c + F @ V_(-sg * l * 0.62, 0, 0), (l * 0.34, 1.4, l * 0.32), F, "jet"); box(b, c + F @ V_(0, 0.9, -l * 0.29), (l * 0.96, 0.5, 0.5), F, "violet")
        mo[b] = {"position": [0, f"-9 + 9 * {up(t0, t0 + 0.2, 0.35)} - 14 * {ease(SHUT + 0.7 + 0.02 * k, SHUT + 1.6)}", 0], "scale": f"({T} > {t0:.2f} ? 1 : 0.001)"}
    return mo

@model("black_tear", 32.0, BK, lit=LIT)
def black_tear(): return scar(0.02, 0.80, 90, tear=True)
@model("black_mend", 2.3, BK, lit=LIT)
def black_mend(): return scar(-9, -8, 0.30, mend=True)
@model("black_way", 26.0, BK, lit=LIT)
def black_way(): return scar(0.02, 22.55, 90, way=True)

REIGN = 17.0                                                            # (seconds the wielder has it to themselves: heukryong.js REIGN)
R = 48.0; BREAKS = 5.55 + REIGN
@model("black_realm", 9.0 + REIGN, BK, lit=LIT)
def black_realm():
    """Where the scar leads: the Black Dragon's own space (heukryong.js: size 9; twenty-seven blocks to the wall of it). Its scales stand over it on every side, course upon course, and the ground is the same black, lapping
    outward; broken stones lean about the edge; splinters hang in the air and turn. There is no light but what the cracks let in, and at BREAKS they run through all of it."""
    mo = {}; r = np.random.default_rng(44); bone("root", None, (0, 0, 0)); rows, cols = 9, 20; dth = 90 / (rows - 0.5)
    for j in range(rows):
        lat = math.radians(min(89, dth * (j + 0.25))); n = max(5, int(round(cols * math.cos(lat) ** 0.9))); w = 2 * math.pi * R * math.cos(lat) / n * 1.34 if j < rows - 1 else 14; l = R * math.radians(dth) * 1.8; b = bone(f"s{j}", "root", (0, 0, 0))
        for i in range(n):
            u, t = (np.array(v_, float) for v_ in about(360 / n * (i + 0.5 * (j % 2)))); o = u * math.cos(lat) + UP * math.sin(lat); d = D.unit(u * math.sin(lat) - UP * math.cos(lat)); c = o * (R - (1.6 if (i + j) % 2 else 0)); ti = D.unit(d - o * r.uniform(0.10, 0.20) + np.cross(d, o) * r.uniform(-0.08, 0.08)); F = np.stack([np.cross(ti, o), o, ti], 1); F[:, 0] = D.unit(F[:, 0]); F[:, 1] = np.cross(F[:, 2], F[:, 0]); F = F if np.linalg.det(F) > 0 else F @ np.diag([-1, 1, 1]); big = r.uniform(0.95, 1.1); tone = int(r.integers(0, 3))
            box(b, o * (R + 2.5), (w * 1.35, 1.0, l * 1.1), F, "floor")                                                # (behind them: nothing, and no way through)
            for z_, w_, l_, m_ in ((-0.22, 1.0, 0.50, "ink"), (0.10, 0.92, 0.26, ("jet", "ink", "jet")[tone]), (0.28, 0.74, 0.18, "jet"), (0.41, 0.50, 0.14, "coal"), (0.51, 0.24, 0.10, ("steel", "coal", "coal")[tone])): box(b, c + ti * z_ * l - o * (0.5 + z_), (w * w_ * big, 1.4, l * l_), F, m_)
            for e_ in (1, -1): box(b, c + ti * 0.44 * l + F[:, 0] * e_ * w * 0.12 * big - o * 1.9, (w * 0.34, 0.6, 0.45), F @ yaw(-e_ * 52), "steel" if tone else "violet")
            box(b, c + ti * 0.08 * l - o * 1.5, (0.7, 0.6, l * 0.5), F, "jet")
    def crack(b, p, q, w, m):                                                                                            # (on the inside of it: lit, for what is behind it is the light)
        c = (p + q) / 2; c = c / np.linalg.norm(c) * (R - 5.6); d = D.unit(q - p); o = c / np.linalg.norm(c); s_ = D.unit(np.cross(d, o)); F = np.stack([s_, o, np.cross(s_, o)], 1); l = float(np.linalg.norm(q - p)) * 1.04; box(b, c, (w, 0.8, l), F, m); box(b, c + o * 0.5, (w + 0.7, 0.7, l), F, "violet")
    at = lambda az, el: V_(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)) * (R - 5.6)
    for k in range(9):
        first = k % 3 == 0; b = bone(f"c{k}", "root", (0, 0, 0)); az = k * 0.698 + r.uniform(-0.2, 0.2); el = r.uniform(0.12, 0.3) if first else r.uniform(0.3, 0.9); a = r.uniform(0.2, 2.9); p = at(az, el); wd = 1.0 if first else 0.8; not first and mo.update({b: {"scale": f"({T} > {BREAKS - 1.2 + 0.13 * k:.2f} ? 1 : 0.001)"}})
        for q_ in range(13):
            a2 = a + (1 if q_ % 2 else -1) * r.uniform(0.25, 0.7); az2, el2 = az + 0.10 * math.cos(a2) / max(0.35, math.cos(el)), min(1.45, el + 0.10 * math.sin(a2)); q = at(az2, el2); crack(b, p, q, wd * (1 - q_ / 15), "white" if q_ < 3 else "glow")
            if q_ % 3 == 1: a3 = a2 + (1 if q_ % 2 else -1) * 0.9; crack(b, p, at(az + 0.16 * math.cos(a3) / max(0.35, math.cos(el)), max(0.03, el + 0.16 * math.sin(a3))), wd * 0.4, "violet")
            p, az, el = q, az2, el2
    for j in range(8):                                                                                                  # the ground
        rad = 3.2 + 6.4 * j; n = 1 if j == 0 else int(round(2 * math.pi * rad / 7.6))
        for i in range(n):
            u, t = (np.array(v_, float) for v_ in about(360 / n * (i + 0.5 * (j % 2)))); u = u if j else V_(0, 0, 0); d = u if j else V_(0, 0, -1); s = V_(-d[2], 0, d[0]); w = 2 * math.pi * rad / n * 1.16 if j else 13; g = f"g{j}"
            if g not in S.BONES: bone(g, "root", (0, 0, 0))
            f0 = np.stack([s, UP, d], 1); f0 = f0 if np.linalg.det(f0) > 0 else f0 @ np.diag([-1, 1, 1]); f = f0 @ pitch(r.uniform(0.4, 1.4)) @ roll(r.uniform(-1, 1)); c = u * rad - UP * 0.42; m = ("floor", "floor", "ink")[int(r.integers(0, 3))]
            box(g, c - UP * 0.4, (w * 1.12, 0.5, 10 if j else 13), f0, "floor"); box(g, c, (w, 0.7, 7.0), f, m); box(g, c + d * 3.7, (w * 0.56, 0.7, 2.2), f, m); box(g, c + d * 1.0 + UP * 0.22, (w * 0.06, 0.4, 6.4), f, "sheen"); box(g, c + d * 4.6 + UP * 0.10, (w * 0.5, 0.6, 0.3), f, "sheen" if (i + j) % 4 else "dye")
    for k in range(12):                                                                                                 # broken stones, leaning in
        az = k * 0.5236 + r.uniform(-0.16, 0.16)
        if abs(math.cos(az) + 1) < 0.12: continue                                                                        # (not where the way out stands)
        u = V_(math.sin(az), 0, math.cos(az)); q = r.uniform(31, 38); hh = r.uniform(9, 27) * (1.3 if k % 4 == 0 else 1); w = r.uniform(2.6, 5.2); b = bone(f"t{k}", "root", u * q); ax = D.unit(UP - u * r.uniform(0.05, 0.34) + np.cross(u, UP) * r.uniform(-0.25, 0.25)); s = D.unit(np.cross(ax, u)); F = np.stack([s, ax, np.cross(s, ax)], 1); F = F if np.linalg.det(F) > 0 else F @ np.diag([-1, 1, 1]); F = F @ yaw(r.uniform(-40, 40))
        for f0_, f1, ww, dx in ((-0.05, 0.42, 1.0, 0), (0.38, 0.70, 0.78, 0.08), (0.66, 0.88, 0.50, 0.17), (0.85, 1.0, 0.24, 0.26)): c = u * q + ax * hh * (f0_ + f1) / 2 + F @ V_(dx * w, 0, 0); box(b, c, (w * ww, hh * (f1 - f0_), w * ww * 0.8), F, ("jet", "ink")[k % 2]); box(b, c + F @ V_(w * ww * 0.5, 0, -w * ww * 0.4), (0.35, hh * (f1 - f0_), 0.35), F, "violet" if k % 3 else "lip")
    for k in range(22):                                                                                                 # splinters, hanging
        az = r.uniform(0, 6.28); q = r.uniform(12, 36); c = V_(math.sin(az) * q, r.uniform(9, 34), math.cos(az) * q); b = bone(f"i{k}", "root", c); l = r.uniform(0.9, 3.2); F = D.frame_of(D.unit(r.normal(size=3)), r.normal(size=3)); box(b, c, (l * 0.42, 0.35, l), F, "jet"); box(b, c + F @ V_(0, 0, l * 0.62), (l * 0.2, 0.3, l * 0.36), F, "coal"); box(b, c + F @ V_(l * 0.22, 0, 0), (0.22, 0.45, l), F, "violet")
        v = r.uniform(-1, 1, 3); mo[b] = {"position": [f"{v[0] * 0.8:.2f} * {T}", f"{r.uniform(0.2, 1.0):.2f} * {T} + {r.uniform(20, 50):.0f} * math.max(0, {T} - {BREAKS}) * math.max(0, {T} - {BREAKS})", f"{v[2] * 0.8:.2f} * {T}"], "rotation": [f"{x * 16:.1f} * {T}" for x in v]}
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
COLOSSI = ("black_tear", "black_mend", "black_way", "black_realm", "black_rift")
NAMES = {"black_tear": ("Scar in Space", "공간붕괴"), "black_mend": ("Scar Closing", "공간붕괴"), "black_way": ("Way Out", "공간의 틈"), "black_realm": ("The Black Dragon's Space", "흑룡의 공간"), "black_cut": ("Black Cut", "흑룡의 참격"), "black_rift": ("Black Rift", "묵참"), "black_scales": ("Black Scales", "흑룡의 비늘")}
VIEW = {"black_tear": (160, 4, 1.5, 56), "black_mend": (160, 4, 1.5, 56), "black_way": (160, 4, 1.5, 56), "black_realm": (150, 14, 2.6, 26), "black_cut": (165, 8, 5.0, 0), "black_rift": (165, 5, 2.3, 66), "black_scales": (150, 10, 4.0, 16)}
