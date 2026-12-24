"""The Azure Dragon's three arts and the Vermilion Bird's burning, made anew from nothing (v6.31). Registered with the rest by tools/spectacle3d.py.

  azure_sweep, azure_sweep_l  해일참: the sea swept round the wielder on the point of the spear, from the right and from the left (the one is the other's mirror)
  azure_surge     its third stroke: a breaker that runs out round the whole of the field, taller and taller, and falls in on what stands there
  azure_cast      뇌창: the spear thrown as lightning, the way it went still burning in the air, and it standing where it struck
  azure_thunder   the sky's answer, down on the spear: struck three times, never twice alike, and out over the ground
  azure_upwell    강룡: the dragon is gone into the ground with the wielder: the sea it goes into, thrown up, and running out from there on every side
  ember_brush     화조도: a bird painted in fire upon the air, in four strokes of a great brush; and it is alive, and stoops into the wielder
  ember_rebirth   and out from them on every side goes a wall of flame

All of it is of long strokes, as a brush would draw them; no box is to be seen. Drawn at size 5 (3.2 units to a block), looking along -z, the way the wielder does. The times: BP/scripts/azure.js, BP/scripts/jujak.js PAINT.
"""
import math
import numpy as np
from spectacle3d import T, bone, box, model, up, D
from beastfx3d import SEA, FIRE, UP
from colossus3d import V_, ease
from leap3d import lick, seq, A
TAU = 2 * math.pi

def brush(b, P, W, cols, face, thick=0.35, core=None, belly=0.5, r=None):
    """One stroke through the points `P`, fine at both its ends, broadest at `belly` of its way. `b`: its bone, or what gives the bone of the piece at u (0..1). `face`: which way its broad side looks, one for all or for each u."""
    P = np.asarray(P, float); n = len(P) - 1; e = math.log(0.5) / math.log(belly)
    for i in range(n):
        u = (i + 0.5) / n; d = P[i + 1] - P[i]; l = float(np.linalg.norm(d)); f = face(u) if callable(face) else face; w = W * math.sin(math.pi * min(0.985, max(0.02, u)) ** e) ** 0.85 + 0.14; F = D.frame_of(D.unit(d), f); c = (P[i] + P[i + 1]) / 2; q = b(u) if callable(b) else b
        box(q, c, (w, w * thick * 0.5 + 0.28, l * 1.26), F, cols[min(len(cols) - 1, int(u * len(cols)))])
        if core and 0.12 < u < 0.9: box(q, c + F[:, 0] * w * 0.2, (w * 0.30 + 0.05, w * thick * 0.5 + 0.7, l * 1.26), F, core[min(len(core) - 1, int(u * len(core)))])
def after_(t0): return f"math.max(0, {T} - {t0:.3f})"
def on(t0): return f"({T} > {t0:.3f} ? 1 : 0.001)"

# ---------------------------------------------------------------- the sea, on the point of a spear
WATER = (("abyss", "deep", "deep", "blue", "blue"), ("ink", "abyss", "deep", "deep", "blue"), ("deep", "blue", "blue", "pale", "pale"), ("blue", "pale", "pale", "foam", "foam"), ("deep", "deep", "blue", "pale", "foam"))
def sweep(m, seed):
    """`m`: 1 from the wielder's right to their left, -1 the other way. The sea is drawn out behind the point: low where it began, and at its head it stands up higher than they are, and breaks."""
    mo = {}; r = np.random.default_rng(seed); bone("root", None, (0, 0, 0)); K = 12; SPAN = 176.0; A0 = 118.0; GO = (0.03, 0.36); B = []
    ang = lambda f: math.radians(A0 - SPAN * f)                                                # (f: 0 where it began, 1 its head)
    tall = lambda f: 2.2 + 17.5 * f ** 1.25
    def at(f, v):                                                                             # (v: 0 its foot, 1 its lip; hollow, leaning out)
        h = tall(f); a = ang(f); q = 17.5 + 4.5 * f + 8.5 * v * v * (h / 19.7) + 1.2 * math.sin(f * 9 + v * 3); return V_(m * math.sin(a) * q, h * math.sin(v * math.pi / 2 * 0.94), -math.cos(a) * q)
    out = lambda f: V_(m * math.sin(ang(f)), 0, -math.cos(ang(f))); fwd = lambda f: V_(-m * math.cos(ang(f)), 0, -math.sin(ang(f)))
    go = f"(1 - (1 - math.clamp(({T} - {GO[0]}) / {GO[1] - GO[0]:.2f}, 0, 1)) * (1 - math.clamp(({T} - {GO[0]}) / {GO[1] - GO[0]:.2f}, 0, 1)))"
    gone = ease(0.36, 1.05)
    for k in range(K):
        f = (k + 0.5) / K; b = bone(f"w{k}", "root", (0, 0, 0)); B.append(b); heave = f"{(0.6 + 1.4 * f):.2f} * math.sin({T} * 520 - {k * 38})"
        mo[b] = {"scale": on(GO[0]), "rotation": [0, f"{m * SPAN * f:.1f} * ({go} - 1) + {m * (4 + 16 * f):.1f} * {gone}", 0], "position": [0, f"{heave} - {2 + 9 * f:.1f} * {ease(0.55, 1.1)}", 0]}
    who = lambda f: B[max(0, min(K - 1, int(f * K)))]
    for k in range(96):                                                                        # its face: strokes that run along it, and climb toward its lip
        v = ((k * 0.618034) % 1.0) ** 0.8; a = r.uniform(-0.05, 0.62); z = min(1.02, a + r.uniform(0.28, 0.6)); n = 12; w = r.uniform(1.3, 3.3) * (0.55 + 0.6 * v); lift = r.uniform(0.02, 0.24)
        if a < 0: a = 0.0
        g = lambda u: a + (z - a) * u; t = 1 if v < 0.18 else (0, 0, 4, 1)[k % 4] if v < 0.5 else (2, 4, 0, 3)[k % 4] if v < 0.82 else (3, 2, 3, 4)[k % 4]
        brush(lambda u: who(g(u)), [at(g(i / n), min(1.05, v + lift * i / n)) + out(g(i / n)) * r.uniform(-0.12, 0.12) for i in range(n + 1)], w, WATER[t], lambda u: out(g(u)) + UP * 0.35, core=("pale", "foam") if k % 5 == 0 else None, belly=0.62)
    for k in range(56):                                                                        # its lip: it comes apart, in hooks that hang over forward and out, the greater the nearer its head
        f = 0.22 + 0.78 * ((k + r.random()) / 56) ** 0.75; p = at(f, r.uniform(0.86, 1.02)); L = (5 + 13 * f * f) * r.uniform(0.6, 1.25); d = fwd(f) * r.uniform(0.5, 1.1) + UP * r.uniform(0.35, 0.95) + out(f) * r.uniform(0.15, 0.7)
        lick(who(f - 1e-6), p, d, -UP * 0.8 + out(f) * 0.6, L, r.uniform(1.3, 2.7) * (0.5 + 0.6 * f), (("blue", "pale", "foam", "foam"), ("pale", "foam", "foam"), ("deep", "blue", "pale", "foam"))[k % 3], r, n=6, curl=78, wave=8, thick=0.3, wisps=1, k=1)
    for k in range(20):                                                                        # and at its head it stands up and goes over
        v = (k + 0.5) / 20; p = at(0.985, 0.08 + 0.95 * v); d = fwd(1) * (0.9 - 0.2 * v) + UP * (0.10 + 0.85 * v) + out(1) * r.uniform(-0.1, 0.35); lick(B[-1], p, d, -UP + out(1) * 0.2, (8 + 12 * v) * r.uniform(0.8, 1.2), r.uniform(2.2, 3.8), (("abyss", "deep", "blue", "pale", "foam"), ("deep", "blue", "pale", "foam", "foam"))[k % 2], r, n=7, curl=70 + 30 * v, wave=8, thick=0.34, core=("pale", "foam", "foam") if k % 3 == 0 else None, wisps=2, k=1)
    for k in range(30):                                                                        # what it throws off goes on, the way it was going
        f = 0.45 + 0.55 * r.random(); p = at(f, r.uniform(0.7, 1.1)); b = bone(f"s{k}", B[int(f * K) - (1 if f >= 1 else 0)], p); q = after_(0.24 + 0.2 * r.random()); d = fwd(f) * r.uniform(0.5, 1.2) + out(f) * r.uniform(0.3, 1.2); lick(b, p, d + UP * 0.5, UP, r.uniform(3.5, 8), r.uniform(0.6, 1.3), ("foam", "foam", "pale"), r, n=4, curl=30, wave=8, thick=0.5, wisps=0); e = r.uniform(14, 34)
        mo[b] = {"position": [f"{-d[0] * e:.1f} * {q}", f"{r.uniform(12, 34):.0f} * {q} - 52 * {q} * {q}", f"{d[2] * e:.1f} * {q}"]}
    return mo
@model("azure_sweep", 1.25, SEA, lit=("foam", "bolt", "pale"))
def azure_sweep(): return sweep(1, 71)
@model("azure_sweep_l", 1.25, SEA, lit=("foam", "bolt", "pale"))
def azure_sweep_l(): return sweep(-1, 72)

def lean(d, s): return [f"{-d[2]:.3f} * ({s})", 0, f"{d[0]:.3f} * ({s})"]                    # (turned over toward d, by s degrees)
class Wall:
    """A wall of the sea along a line over the ground: `base(f)` its foot (f: 0..1 along it), `tall(f)`, and which way it hangs: `hang` times as far over as it is high, away from `mid`. Its strokes all run along it, as the grain does in
    a print, and climb; its lip is torn into hooks that go the way it goes. `bones`: K lengths of it, each its own."""
    def __init__(self, name, base, tall, mid, K, r, parent="root", hang=0.5, pivot=None):
        self.base, self.tall, self.mid, self.K, self.r, self.hang = base, tall, mid, K, r, hang; self.B = [bone(f"{name}{k}", parent, base((k + 0.5) / K) if pivot is None else pivot) for k in range(K)]
    def fwd(self, f): a, b = max(0, f - 0.01), min(1, f + 0.01); return D.unit(self.base(b) - self.base(a))
    def out(self, f): t = self.fwd(f); o = np.cross(t, UP); o = o if float(o @ (self.base(f) - self.mid)) > 0 else -o; return D.unit(o)
    def at(self, f, v): f = min(1.0, max(0.0, f)); h = self.tall(f); return self.base(f) + self.out(f) * (self.hang * h * v * v * (0.7 + 0.6 * v) + 0.9 * math.sin(f * 11 + v * 3)) + UP * h * math.sin(v * math.pi / 2 * 0.94)
    def who(self, f): return self.B[max(0, min(self.K - 1, int(f * self.K)))]
    def face(self, n, W=(1.4, 3.4), run=(0.25, 0.55), pal=None, core=("pale", "foam"), v0=0.0):
        r = self.r; pal = pal or WATER
        for k in range(n):
            v = v0 + (1 - v0) * ((k * 0.618034) % 1.0) ** 0.8; L = r.uniform(*run); a = r.uniform(-0.6 * L, 1 - 0.4 * L); a, z = max(0.0, a), min(1.0, a + L); w = r.uniform(*W) * (0.55 + 0.6 * v); climb = r.uniform(0.02, 0.22); m = max(6, int((z - a) * 24)); g = lambda u: a + (z - a) * u; t = 1 if v < 0.18 else (0, 0, 4, 1)[k % 4] if v < 0.5 else (2, 4, 0, 3)[k % 4] if v < 0.82 else (3, 2, 3, 4)[k % 4]
            brush(lambda u: self.who(g(u)), [self.at(g(i / m), min(1.04, v + climb * i / m)) for i in range(m + 1)], w, pal[t], lambda u: self.out(g(u)) + UP * 0.35, core=core if k % 5 == 0 else None, belly=0.6)
    def lip(self, n, L, W, cols, over=0.6, curl=78, lo=0.0, fwd=1.0):
        r = self.r
        for k in range(n):
            f = lo + (1 - lo) * (k + r.random()) / n; h = self.tall(f) / 20; o = self.out(f) * (1 if self.hang > 0 else -1); d = self.fwd(f) * r.uniform(0.4, 1.1) * fwd + UP * r.uniform(0.35, 1.0) + o * r.uniform(0.1, 0.8)
            lick(self.who(f), self.at(f, r.uniform(0.84, 1.02)), d, -UP * 0.8 + o * over, L * h * r.uniform(0.5, 1.3), r.uniform(*W) * (0.4 + 0.6 * h), cols[k % len(cols)], r, n=6, curl=curl, wave=9, thick=0.3, wisps=1, k=1)
FOAMS = (("blue", "pale", "foam", "foam"), ("pale", "foam", "foam"), ("deep", "blue", "pale", "foam"))
def through(P):
    """A smooth line through the points: f (0..1) -> where."""
    P = np.array(P, float); X_ = np.concatenate([[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]); n = len(P) - 1; o = []
    for i in range(n):
        p0, p1, p2, p3 = X_[i:i + 4]
        for t in np.linspace(0, 1, 24, endpoint=False): o.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    o.append(P[-1]); o = np.array(o); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]); s /= s[-1]
    return lambda f: np.array([np.interp(f, s, o[:, c]) for c in range(3)])
def bow(R, wide, wob):
    """A ring's way that is open behind (where the wielder's eye is): f 0..1 from one side round the front to the other."""
    return lambda f: (lambda a: V_(math.sin(a), 0, -math.cos(a)) * R * (1 + 0.10 * math.sin(3 * a + 1 + wob) + 0.05 * math.sin(5 * a + wob)))(math.radians(wide) * (f - 0.5))
def ends(f, e=0.16): q = min(1.0, min(f, 1 - f) / e); return 0.22 + 0.78 * q * q * (3 - 2 * q)
def ring_(mo, name, r, R, h0, K, wide, s0, t0, t1, n, m, L=12, seed=0, at=(0, 0, 0), hang=0.55, down=0.62, slope=0.16):
    """The sea running out from `at` in a ring, open behind: it is up at once (t0), runs out to R, and from t1 goes over, here first and there later."""
    c = np.array(at, float); g = f"math.clamp(({T} - {t0:.2f}) / {t1 - t0:.2f}, 0, 1)"; rb = bone(name, "root", at); go = f"({s0} + {1 - s0:.2f} * {g} * (2 - {g}))"; mo[rb] = {"scale": [go, f"math.min(1, 0.35 + 1.6 * {g})", go]}; b_ = bow(R, wide, seed)
    j_ = 0.16 / slope; high = lambda f: h0 * ends(f, slope) * (0.86 + 0.24 * j_ * math.sin(3 * TAU * f + 0.6 + 2 * seed) + 0.13 * j_ * math.sin(7 * TAU * f + seed)); W = Wall(f"{name}_", lambda f: c + b_(f), high, c, K, r, parent=rb, hang=hang)
    for k, b in enumerate(W.B):
        f = (k + 0.5) / K; h = high(f); late = t0 + 0.05 * (1 + math.sin(3 * TAU * f)); end = t1 - 0.15 + 0.16 * math.sin(2 * TAU * f + seed)
        mo[b] = {"scale": on(late), "position": [0, f"-{h * 1.05:.1f} * (1 - {up(late, late + 0.26, 0.14)}) + 1.3 * math.sin({T} * 480 - {k * 60}) - {h * 1.05:.1f} * {ease(end, end + down)}", 0], "rotation": lean(W.out(f), f"-24 * (1 - {ease(late, late + 0.3)}) + 34 * {ease(end - 0.35, end + 0.4)}")}
    W.face(n, W=(1.7, 3.8), run=(0.12, 0.30)); W.lip(m, L, (1.7, 3.2), FOAMS, over=1.0, curl=85); return W
SURGE = (0.04, 0.62)                                                   # (when its head sets out, and is round)
@model("azure_surge", 1.8, SEA, lit=("foam", "bolt", "pale"))
def azure_surge():
    """A breaker that runs out ahead of the wielder on their left, sweeps across behind the whole of the field, taller and taller, comes back round it on the right: and falls in on what stands in the middle."""
    mo = {}; r = np.random.default_rng(81); bone("root", None, (0, 0, 0)); K = 20; MID = V_(0, 0, -29)
    W = Wall("w", through([(13, 0, 3), (24, 0, -11), (27, 0, -29), (17, 0, -46), (-1, 0, -52), (-18, 0, -46), (-26, 0, -32), (-23, 0, -18)]), lambda f: 5 + 21 * math.sin(math.pi * min(1, 0.08 + 0.62 * f)) ** 1.4 * (1 - 0.62 * max(0, (f - 0.74) / 0.26) ** 1.5), MID, K, r, hang=0.10)
    for k, b in enumerate(W.B):
        f = (k + 0.5) / K; t0 = SURGE[0] + (SURGE[1] - SURGE[0]) * f; h = W.tall(f); t = W.fwd(f); inn = -W.out(f); q = f"math.clamp(({T} - {t0:.3f}) / 0.9, 0, 1)"; fall = f"math.clamp(({T} - {0.80 + 0.10 * abs(f - 0.6):.2f}) / 0.42, 0, 1)"; fall = f"{fall} * {fall}"
        L_ = lean(inn, f"-34 * (1 - {ease(t0, t0 + 0.26)}) + 5 * math.sin({T} * 420 - {k * 40}) + 26 * {fall}"); mo[b] = {"scale": on(t0), "position": [f"{-t[0] * 9:.1f} * {q} + {-inn[0] * 15:.1f} * {fall}", f"-{h * 1.05:.1f} * (1 - {up(t0, t0 + 0.24, 0.14)}) + 1.4 * math.sin({T} * 500 - {k * 47}) - {h * 0.95:.1f} * {fall}", f"{t[2] * 9:.1f} * {q} + {inn[2] * 15:.1f} * {fall}"], "rotation": L_}
    W.face(150, W=(1.6, 3.9), run=(0.16, 0.36)); W.hang = -0.10; W.lip(84, 11, (1.5, 2.9), FOAMS, over=1.0, curl=95, lo=0.08); W.hang = 0.10
    for k in range(34):                                                # its head, as it goes: water thrown on before it
        f = 0.12 + 0.88 * (k + r.random()) / 34; t0 = SURGE[0] + (SURGE[1] - SURGE[0]) * f; p = W.at(f, r.uniform(0.3, 1.0)); d = W.fwd(f) + UP * r.uniform(0.2, 0.9) - W.out(f) * r.uniform(-0.2, 0.6); b = bone(f"h{k}", "root", p); q = after_(t0); lick(b, p, d, -UP, r.uniform(8, 18), r.uniform(1.1, 2.4), ("pale", "foam", "foam"), r, n=6, curl=40, wave=9, thick=0.35, wisps=1, k=1)
        mo[b] = {"scale": f"({T} > {t0:.3f} && {T} < {t0 + 0.6:.2f} ? 1 : 0.001)", "position": [f"{-d[0] * 30:.1f} * {q}", f"{26 * d[1]:.0f} * {q} - 48 * {q} * {q}", f"{d[2] * 30:.1f} * {q}"]}
    return mo

# ---------------------------------------------------------------- lightning
def jag(r, a, z, n, j, bend=None):
    """A road for lightning from a to z: long runs and short ones, always turning back on itself."""
    a, z = np.array(a, float), np.array(z, float); d = D.unit(z - a); s = D.unit(np.cross(d, V_(0.31, 0.17, 0.93))); t = np.cross(d, s); q = np.sort(np.concatenate([[0, 1], (np.arange(1, n) + r.uniform(-0.36, 0.36, n - 1)) / n])); P = [a + (z - a) * v for v in q]
    for k in range(1, n): f = r.uniform(0, TAU); P[k] = P[k] + (s * math.cos(f) + t * math.sin(f) * 0.6) * j * r.uniform(0.35, 1.15) * (1 if k % 2 else -1)
    if bend is not None: P = [p + bend * math.sin(math.pi * v) for p, v in zip(P, q)]
    return P
def bolt(b, P, w0, w1, gold=True, step=None):
    """It is of fine long splinters: white, a hair of gold on either side, and the night's blue behind. `step(i)`: the bone of its i-th run."""
    n = len(P) - 1
    for i in range(n):
        f = i / max(1, n - 1); w = w0 + (w1 - w0) * f; e = P[i + 1] - P[i]; l = float(np.linalg.norm(e)) + w * 0.9; F = D.frame_of(D.unit(e), V_(0.6, 0.1, 0.8)); c = (P[i] + P[i + 1]) / 2; q = step(i) if step else b
        box(q, c, (w, w * 0.8, l), F, "white" if "white" in SKY else "foam")
        if w > 0.3: box(q, c + F[:, 0] * w * 0.62, (w * 0.5, w * 0.6, l * 0.96), F, "bolt"); box(q, c - F[:, 0] * w * 0.95, (w * 0.8, w * 0.5, l * 0.93), F, "blue" if i % 3 else "deep")
SKY = {**SEA, "white": SEA["foam"][2:] + ((255, 255, 255),) * 2 if isinstance(SEA["foam"], tuple) else list(SEA["foam"][2:]) + [(255, 255, 255)] * 2}
FLY = (0.02, 0.17); LONG = 84.0; STOOD = 1.55                          # (the spear's flight; how far, in units: 26 blocks at size 5; till when it stands there)
def spear(b, p, d, L, r, g=1.0):
    """A spear, all of lightning: a long leaf of a head, a shaft as fine as a line, and what streams back off it."""
    d = D.unit(d); s = D.unit(np.cross(d, V_(0.2, 0.9, 0.3))); t = np.cross(d, s); q = lambda a: p - d * a * L
    for i in range(9):                                                 # the head, four-edged, long
        u = (i + 0.5) / 9; w = g * (0.25 + 3.3 * math.sin(math.pi * min(1, u * 0.62 + 0.02)) ** 1.2 * (1 if u < 0.8 else 1 - (u - 0.8) * 3)); c = q(0.30 * u); l = 0.30 * L / 9 * 1.25; F = D.frame_of(d, s)
        box(b, c, (w, 0.5 * g, l), F, "white"); box(b, c, (0.5 * g, w * 0.7, l), F, "white"); box(b, c, (w * 1.5, 0.3 * g, l), F, "bolt"); box(b, c, (w * 2.0, 0.18 * g, l), F, "blue")
    for i in range(10): u = (i + 0.5) / 10; box(b, q(0.28 + 0.72 * u), (0.9 * g * (1 - 0.6 * u), 0.9 * g * (1 - 0.6 * u), 0.72 * L / 10 * 1.2), D.frame_of(d, s), "white"); box(b, q(0.28 + 0.72 * u), (1.7 * g * (1 - 0.6 * u), 0.4 * g, 0.72 * L / 10 * 1.2), D.frame_of(d, s), "bolt")
    for k in range(22):                                                # and off it, streaming back, blue
        a = r.uniform(0, TAU); o = s * math.cos(a) + t * math.sin(a); lick(b, q(r.uniform(0.12, 0.7)) + o * 0.7 * g, -d + o * r.uniform(0.10, 0.42), o, r.uniform(9, 24) * g, r.uniform(0.9, 2.0) * g, (("foam", "pale", "blue", "deep"), ("pale", "blue", "deep", "abyss"), ("bolt", "foam", "pale", "blue"))[k % 3], r, n=6, curl=20, wave=14, thick=0.4, wisps=1)
@model("azure_cast", 1.75, SKY, lit=("white", "foam", "bolt", "pale"))
def azure_cast():
    mo = {}; r = np.random.default_rng(91); bone("root", None, (0, 0, 0)); O = V_(0, 5.0, -3); Z = V_(0, 3.0, -LONG); d = D.unit(Z - O); fly = f"math.clamp(({T} - {FLY[0]}) / {FLY[1] - FLY[0]:.2f}, 0, 1)"
    b = bone("spear", "root", O); mo[b] = {"scale": f"({T} > {FLY[0]} && {T} < {FLY[1] + 0.02:.2f} ? 1 : 0.001)", "position": [0, f"{(Z - O)[1]:.1f} * {fly}", f"{(Z - O)[2]:.1f} * {fly}"], "rotation": [0, 0, f"900 * {T}"]}; spear(b, O + d * 8, d, 34, r, 1.0)
    M = 8; RD = [bone(f"t{i}", "root", O + (Z - O) * i / M) for i in range(M)]                    # the way it went: three threads wound about each other, and they jump
    for i, q in enumerate(RD):
        t0 = FLY[0] + (FLY[1] - FLY[0]) * (i + 0.6) / M; end = 0.62 + 0.24 * i / M
        mo[q] = {"scale": [f"({T} > {t0:.3f} && {T} < {end:.2f} ? 1 : 0.001) * (0.75 + 0.45 * math.sin({T} * {3900 + 170 * i}))", f"({T} > {t0:.3f} && {T} < {end:.2f} ? 1 : 0.001) * (0.75 + 0.45 * math.cos({T} * {3300 + 130 * i}))", f"({T} > {t0:.3f} && {T} < {end:.2f} ? 1 : 0.001)"], "rotation": [0, 0, f"math.floor({T} * 16) * {67 + 11 * i}"]}
    for s_ in range(3):
        n = 24; P = jag(r, O, Z, n, 2.3 + 0.9 * s_); L_ = LONG
        bolt(None, P, 1.25 - 0.35 * s_, 0.9 - 0.25 * s_, step=lambda i: RD[min(M - 1, i * M // n)])
    for k in range(18):                                                # splinters off it, forward
        u = (k + 0.5) / 18; p = O + (Z - O) * u; a = r.uniform(0, TAU); o = V_(math.cos(a), math.sin(a) * 0.8 + 0.2, 0); bolt(RD[min(M - 1, int(u * M))], jag(r, p, p + (o + d * 0.9) * r.uniform(7, 15), 4, 1.6), 0.6, 0.15)
    for k in range(40):                                                # and what it tore through: the air is drawn after it in long strokes, blue
        u = (k + r.random()) / 40; p = O + (Z - O) * u; a = r.uniform(0, TAU); o = V_(math.cos(a), math.sin(a), 0); q = bone(f"v{k}", "root", p); t0 = FLY[0] + (FLY[1] - FLY[0]) * u + 0.01; lick(q, p + o * r.uniform(1, 3.5) + V_(0, 1, 0), d + o * r.uniform(0.02, 0.18), o, r.uniform(14, 30), r.uniform(1.2, 2.8), (("deep", "blue", "pale", "foam"), ("abyss", "deep", "blue", "pale"), ("blue", "pale", "foam", "foam"))[k % 3], r, n=7, curl=14, wave=9, thick=0.35, wisps=1); e = after_(t0)
        mo[q] = {"scale": f"({T} > {t0:.3f} && {T} < {0.55 + 0.3 * r.random():.2f} ? 1 : 0.001)", "position": [f"{-o[0] * 7:.1f} * {e}", f"{o[1] * 7:.1f} * {e}", f"-26 * {e}"]}
    for sd in (-1, 1):                                                 # it goes so fast that it parts the sea: two walls of it are flung up along its way, one after another, lean out, and fall away to either side
        K = 12; W = Wall(f"p{'l' if sd < 0 else 'r'}", (lambda sd: lambda f: V_(sd * (4.5 + 5.0 * f + 1.5 * math.sin(5 * f + sd)), 0, -3 - (LONG - 8) * f))(sd), lambda f: 5 + 19 * math.sin(math.pi * min(1, 0.08 + 0.72 * f)) ** 1.2, V_(0, 0, -40), K, r, hang=0.55)
        for k, b in enumerate(W.B):
            f = (k + 0.5) / K; t0 = FLY[0] + (FLY[1] - FLY[0]) * f + 0.02; h = W.tall(f); q = f"math.clamp(({T} - {t0:.3f}) / 0.8, 0, 1)"
            mo[b] = {"scale": f"({T} > {t0:.3f} && {T} < 1.15 ? 1 : 0.001)", "position": [f"{-sd * 12:.0f} * {q}", f"-{h * 1.1:.1f} * (1 - {up(t0, t0 + 0.15, 0.2)}) + 1.2 * math.sin({T} * 520 - {k * 50}) - {h * 1.15:.1f} * {ease(0.52 + 0.1 * f, 1.12)}", 0], "rotation": lean(V_(sd, 0, 0), f"-30 * (1 - {ease(t0, t0 + 0.2)}) + 38 * {ease(0.40, 1.1)}")}
        W.face(56, W=(1.3, 3.0), run=(0.25, 0.6)); W.lip(30, 11, (1.4, 2.6), FOAMS, over=0.9, curl=70)
    st = bone("stood", "root", Z); mo[st] = {"scale": f"({T} > {FLY[1]:.2f} && {T} < {STOOD} ? 1 : 0.001)", "rotation": [f"7 * math.exp(-6 * {after_(FLY[1])}) * math.sin({after_(FLY[1])} * 2600)", 0, 0]}; spear(st, V_(0, -1.5, -LONG - 3.4), V_(0, -0.86, -0.42), 27, r, 0.95)      # it stands where it struck, quivering
    for g in range(4):                                                 # and lightning goes round it and over the ground there, now here, now there
        q = bone(f"c{g}", "root", Z); mo[q] = {"scale": f"({T} > {FLY[1]:.2f} && {T} < {STOOD} && math.mod(math.floor({T} * 14), 4) == {g} ? 1 : 0.001)"}; F0 = V_(0, 0, -LONG)
        for k in range(5): a = TAU * k / 5 + g * 0.7; o = V_(math.cos(a), 0, math.sin(a)); bolt(q, jag(r, F0 + o * 1.5 + UP * 0.8, F0 + o * r.uniform(11, 20) + UP * 0.8, 6, 1.7), 0.8, 0.2)
        for k in range(3): a = TAU * k / 3 + g; o = V_(math.cos(a), 0, math.sin(a)); bolt(q, jag(r, F0 + o * 4 + UP * 1, F0 + V_(0, 21, 9) + o * 1.5, 6, 2.2), 0.6, 0.35)
    return mo

HITS = ((0.03, 0.20), (0.25, 0.40), (0.46, 0.92))                       # (the three strokes)
@model("azure_thunder", 1.75, SKY, lit=("white", "foam", "bolt", "pale"))
def azure_thunder():
    mo = {}; r = np.random.default_rng(97); bone("root", None, (0, 0, 0)); H = 112.0
    for g, (t0, t1) in enumerate(HITS):
        b = bone(f"h{g}", "root", (0, 0, 0)); big = (0.8, 0.62, 1.35)[g]; hot = f"({T} > {t0} && {T} < {t1} ? 1 : 0.001)"; fl = f"(0.7 + 0.42 * math.sin({T} * {4300 + 400 * g}))"; mo[b] = {"scale": [f"math.max(0.001, {hot} * {fl})", hot, f"math.max(0.001, {hot} * {fl})"]}
        top = V_((26, -34, 8)[g], H, (-20, -8, -14)[g]); P = jag(r, top, (0, 0, 0), 17, 5.2, bend=V_((10, -12, -7)[g], 0, 0)); bolt(b, P, 2.6 * big, 1.9 * big)
        if g == 2: [bolt(b, jag(r, top + V_((-18, 12, 27)[q], 0, (6, -9, 3)[q]), (0, 0, 0), 15, 6.0, bend=V_((-9, 7, 13)[q], 0, 0)), 0.6, 1.1) for q in range(3)]      # (others come down with it, to the one place)
        if g == 2: P2 = [p + V_(r.uniform(-2.6, 2.6), 0, r.uniform(-2.6, 2.6)) * (1 if 0 < i < 17 else 0) for i, p in enumerate(P)]; bolt(b, P2, 0.8, 1.3)
        for k in range(7):                                             # it forks, and what forks off forks again
            i = 1 + 2 * k; p = P[i]; a = 2.4 * k + g; o = V_(math.cos(a), 0, math.sin(a) * 0.7); L = r.uniform(20, 44) * (1 - 0.35 * i / 17); z = p + o * L * r.uniform(0.35, 0.7) - UP * L * r.uniform(0.8, 1.2); z[1] = max(6, z[1]); Q = jag(r, p, z, 7, 3.4); bolt(b, Q, 1.1 * big, 0.25)
            for h in (2, 4): o2 = V_(math.cos(a + (1 if h == 2 else -1)), -0.7, math.sin(a + 0.8)); bolt(b, jag(r, Q[h], Q[h] + o2 * L * 0.42, 4, 2.0), 0.55 * big, 0.14)
    for k in range(13):                                                # out over the ground, running from the place: each run of it after the one before
        a = TAU * k / 13 + r.uniform(-0.15, 0.15); o = V_(math.cos(a), 0, math.sin(a)); L = r.uniform(26, 46); n = 9; P = jag(r, o * 1.5 + UP, o * L + UP, n, 3.6); P = [V_(p[0], max(0.6, 1.0 + 1.4 * abs(math.sin(i * 1.7 + k))), p[2]) for i, p in enumerate(P)]; J = []
        for h in range(3): b = bone(f"g{k}_{h}", "root", P[h * 3]); J.append(b); t0 = 0.05 + 0.055 * h + 0.44 * (k % 2); mo[b] = {"scale": f"({T} > {t0:.3f} && {T} < {t0 + 0.42 + 0.1 * r.random():.3f} && math.mod(math.floor({T} * 22 + {k}), 5) != 0 ? 1 : 0.001)"}
        bolt(None, P, 1.7, 0.35, step=lambda i: J[min(2, i // 3)])
        for h in (3, 5): o2 = V_(math.cos(a + 0.9 * (1 if h == 3 else -1)), 0, math.sin(a + 0.9 * (1 if h == 3 else -1))); bolt(J[h // 3], jag(r, P[h], P[h] + o2 * L * 0.3, 4, 1.6), 0.8, 0.15)
    ring_(mo, "sea", r, 25, 17, 18, 300, 0.20, 0.47, 1.12, 84, 60, L=12, seed=1.4, down=0.5)      # and the sea it wakes there
    return mo

# ---------------------------------------------------------------- the sea the dragon goes into
@model("azure_upwell", 2.7, SKY, lit=("white", "foam", "bolt", "pale"))
def azure_upwell():
    """Three walls of it, one within the other, the inmost the first and the tallest: it stands up round the place as the ground does round a great stone, and all of it runs out, and goes over."""
    mo = {}; r = np.random.default_rng(103); bone("root", None, (0, 0, 0))
    ring_(mo, "in", r, 22, 27, 16, 236, 0.34, 0.0, 0.85, 90, 60, L=10, seed=2, hang=0.5, down=0.6, slope=0.4); ring_(mo, "mid", r, 32, 23, 18, 236, 0.24, 0.14, 1.25, 96, 60, L=11, seed=0.7, slope=0.3); ring_(mo, "out", r, 43, 18, 22, 226, 0.20, 0.34, 1.65, 110, 74, L=14, seed=4, slope=0.24)
    for k in range(40):                                                # what is torn off its lips goes on up and out
        a = math.radians(230 * ((k * 0.618034) % 1.0) - 115); o = V_(math.sin(a), 0, -math.cos(a)); p = o * r.uniform(10, 20) + UP * r.uniform(12, 26); b = bone(f"s{k}", "root", p); t_ = 0.16 + 0.35 * r.random(); q = after_(t_); d = o * r.uniform(0.5, 1.1) + UP * r.uniform(0.5, 1.4); lick(b, p, d, -UP, r.uniform(8, 19), r.uniform(1.2, 2.6), FOAMS[k % 3], r, n=6, curl=46, wave=10, thick=0.35, wisps=1, k=1); v = r.uniform(14, 30)
        mo[b] = {"scale": on(t_), "position": [f"{-o[0] * v:.1f} * {q}", f"math.max(-60, {r.uniform(24, 52):.0f} * {q} - 62 * {q} * {q})", f"{o[2] * v:.1f} * {q}"], "rotation": lean(o, f"62 * math.min(1.6, {q})")}
    for k in range(9):                                                 # and lightning in it
        a = TAU * k / 9; o = V_(math.sin(a), 0, -math.cos(a)); t_ = 0.04 + 0.06 * (k % 4); b = bone(f"l{k}", "root", o * 3); mo[b] = {"scale": f"({T} > {t_:.2f} && {T} < {t_ + 0.45:.2f} && math.mod(math.floor({T} * 20 + {k}), 3) != 0 ? 1 : 0.001)"}; bolt(b, jag(r, o * 3 + UP * 2, o * r.uniform(20, 32) + UP * r.uniform(14, 36), 8, 4), 1.5, 0.3)
    return mo

# ---------------------------------------------------------------- a bird, painted in fire
KILN = {**FIRE}; BURN = (("hot", "gold", "orange", "red"), ("gold", "orange", "red", "red"), ("orange", "red", "red", "red"), ("hot", "hot", "gold", "orange"), ("char", "red", "red", "orange"))
STROKES = ((0.04, 0.26), (0.30, 0.50), (0.54, 0.74), (0.78, 0.94)); LIVES_, STOOP, IN = 1.05, 1.42, 1.80      # (s: each stroke of the brush; it is alive; it stoops; it is in them. jujak.js PAINT)
def bundle(name, par, C, wide, n, r, t0, t1, M, mo, pal=BURN, W=(1.4, 3.2), face=V_(0, 0, 1), tail=(), side=None):
    """One great stroke of the brush, of `n` fine ones that run together: along C (f -> where), `wide(f)` broad. It is laid down from its beginning to its end (t0..t1), in M lengths. -> its bones"""
    B = [bone(f"{name}{i}", par, C((i + 0.5) / M)) for i in range(M)]; who = lambda f: B[max(0, min(M - 1, int(f * M)))]
    for i, b in enumerate(B): t_ = t0 + (t1 - t0) * i / M; mo[b] = {"scale": on(t_)}
    def fr(f): t = D.unit(C(min(1, f + 0.02)) - C(max(0, f - 0.02))); fc = face(f) if callable(face) else face; s_ = D.unit(np.cross(fc, t)); return t, s_, D.unit(np.cross(t, s_))
    for k in range(n):
        v = 2 * ((k * 0.618034) % 1.0) - 1; L = r.uniform(0.35, 0.95); a = max(0.0, r.uniform(-0.25, 1 - L * 0.8)); z = min(1.0, a + L); m = max(6, int((z - a) * 18)); dep = r.uniform(-1, 1) * 1.6; q = abs(v); t = (3, 0, 1, 2, 4)[min(4, int(q * 3.4 + r.uniform(0, 1.5)))]; g = lambda u: a + (z - a) * u
        P = []
        for i in range(m + 1): f = g(i / m); _, s_, n_ = fr(f); P.append(C(f) + s_ * wide(f) * v * (1 + 0.12 * math.sin(7 * f + k)) + n_ * dep)
        brush(lambda u: who(g(u)), P, r.uniform(*W), pal[t], lambda u: fr(g(u))[2], thick=0.4, core=("hot", "hot", "gold") if t in (0, 1, 3) and k % 2 else None, belly=0.42)
    return B
@model("ember_brush", 1.95, KILN, lit=("hot", "gold", "orange"))
def ember_brush():
    """The Vermilion Bird, painted in fire upon the air before the wielder, in four strokes of a great brush: its body, up out of the ground from their feet through the field; one wing; the other; the plumes of its tail. Then it is alive:
    it lifts its wings, and stoops upon the wielder, through all that stands between."""
    mo = {}; r = np.random.default_rng(131); O = V_(0, 24, -36); bone("root", None, (0, 0, 0)); bird = bone("bird", "root", O)
    mo[bird] = {"position": [0, seq((LIVES_, 0), (LIVES_ + 0.22, 7), (STOOP, 9), (IN, -20)), f"-3 * {ease(LIVES_, STOOP)} + 37 * math.clamp(({T} - {STOOP}) / {IN - STOOP:.2f}, 0, 1) * math.clamp(({T} - {STOOP}) / {IN - STOOP:.2f}, 0, 1)"], "rotation": [seq((LIVES_, 0), (STOOP - 0.05, 8), (STOOP + 0.16, -34)), 0, f"2 * math.sin({T} * 330)"], "scale": f"1 + 0.05 * math.sin({T} * 700) * {ease(LIVES_, LIVES_ + 0.1)}"}
    spine = through([(17, 1, -3), (13, 2, -16), (3, 7, -29), (-4, 16, -37), (0, 27, -40), (5, 37, -39), (3, 46, -36), (-3, 50, -32), (-8, 47.5, -28)])
    bundle("b", bird, spine, lambda f: 0.6 + 6.2 * math.sin(math.pi * min(1, max(0, (f - 0.05) / 0.80))) ** 1.6 + (1.7 if 0.78 < f < 0.95 else 0), 46, r, *STROKES[0], 9, mo, W=(1.6, 3.6), face=V_(0.1, 0.25, 1))
    for k in range(9): lick("b8", spine(0.90 + 0.012 * k), V_(0.9 - 0.1 * k, 0.75 + 0.05 * k, -0.6), V_(0, 1, 0), 15 - k * 0.8, 1.7, BURN[(3, 0, 1)[k % 3]], r, n=8, curl=34, wave=9, thick=0.4, wisps=1, k=-1)      # (its crest, blown back)
    for z in (-1, 1): box("b8", spine(0.955) + V_(0.2, 1.0, 1.9 * z), (2.2, 0.7, 0.6), D.frame_of(V_(0, 0, 1), V_(0.35, 1, 0)), "hot")      # (its eye: one short stroke, slanting)
    lick("b8", spine(1.0), V_(-1, -0.42, 0.55), V_(0, -1, 0), 7.5, 3.0, ("gold", "orange", "red", "char"), r, n=6, curl=46, wave=0, thick=0.7, wisps=0, k=1)      # (its beak)
    for w_, (sg, (t0, t1)) in enumerate(((-1, STROKES[1]), (1, STROKES[2]))):
        sh = V_(sg * 3.5, 30, -39); pv = bone(f"wing{w_}", bird, sh); lead = through([(sg * 2, 27, -39), (sg * 11, 36, -36), (sg * 22, 47 + 3 * w_, -30), (sg * 34, 49 + 5 * w_, -23), (sg * 44, 43 + 6 * w_, -17)]); M = 7
        beat = seq((t1, 0), (LIVES_, 0), (LIVES_ + 0.18, -14), (LIVES_ + 0.30, 20), (STOOP - 0.02, -20), (STOOP + 0.16, 30), (IN, 48)); mo[pv] = {"rotation": [0, f"{-sg} * ({seq((STOOP, 0), (IN, 34))})", f"{sg} * ({beat}) + {sg} * 2 * math.sin({T} * 400)"]}
        B = bundle(f"l{w_}_", pv, lead, lambda f: 3.6 * (1 - 0.65 * f), 22, r, t0, t1, M, mo, W=(1.7, 3.3), face=V_(0, 0.2, 1))
        for k in range(75):                                            # its feathers: each runs out along the wing with the rest, and then parts from it, down and out, the outer the longer
            f = 0.04 + 0.96 * ((k + 0.6 * r.random()) / 75); rank = k % 3; p0 = lead(max(0, f - 0.16)); p1 = lead(f); t_ = D.unit(lead(min(1, f + 0.02)) - lead(max(0, f - 0.02))); dn = D.unit(V_(sg * (0.10 + 0.75 * f), -1.05 + 0.75 * f, 0.10 + 0.10 * rank)); L = (30 - 8.5 * rank) * (0.55 + 0.55 * math.sin(math.pi * min(1, 0.25 + 0.55 * f))) * r.uniform(0.88, 1.1); C = [p0, (p0 + p1) / 2 + UP * 0.6]; q = p1; d = t_
            for i in range(9): d = D.unit(d * 0.62 + dn * 0.45 + UP * (0.10 * (i / 8) ** 2)); C.append(q); q = q + d * L / 9
            C.append(q); b = bone(f"f{w_}_{k}", B[min(M - 1, int(f * M))], p1); mo[b] = {"scale": on(t0 + (t1 - t0) * f + 0.03), "rotation": [f"{(3 + 5 * f):.1f} * math.sin({T} * 520 - {k * 16})", 0, f"{sg} * {(2 + 5 * f):.1f} * math.sin({T} * 470 - {k * 19} + {rank * 40})"]}
            C = [np.array(c) + V_(0, 0, 1.3 * rank - 1.2) for c in C]; brush(b, C, r.uniform(4.4, 6.2) * (0.72 + 0.4 * f) - 0.9 * rank, ((("char", "red", "red", "orange"), ("red", "red", "orange", "gold"), ("orange", "gold", "gold", "orange"))[rank]), V_(0, 0.15, 1), thick=0.35, core=(("orange", "gold", "hot", "gold"), ("gold", "hot", "gold"), ("hot", "hot", "gold"))[rank] if k % 2 else None, belly=0.55)
    ST = STROKES[3]
    for j, Q in enumerate(([(1, 13, -36), (-9, 6, -30), (-20, 3.5, -20), (-27, 7, -9), (-34, 15, -4)], [(2, 12, -36), (8, 4, -34), (20, 3, -28), (30, 7, -18), (36, 17, -13)], [(0, 12, -37), (-5, 3, -36), (-17, 2.5, -34), (-31, 6, -30), (-40, 15, -27)])):      # the plumes of its tail: long, one to each side and one behind, their ends turned up
        pv = bone(f"tail{j}", bird, Q[0]); mo[pv] = {"rotation": [0, f"{4 + j} * math.sin({T} * 300 + {j * 90})", f"3 * math.sin({T} * 260 + {j * 70})"]}; C = through(Q); B = bundle(f"t{j}_", pv, C, lambda f: 0.5 + 2.5 * math.sin(math.pi * min(1, 0.1 + 0.8 * f)), 15, r, ST[0] + 0.03 * j, ST[1] + 0.03 * j, 6, mo, W=(1.2, 2.6), face=V_(0, 1, 0.5))
        for k in range(13): f = 0.35 + 0.65 * (k + 0.5) / 13; lick(B[min(5, int(f * 6))], C(f), D.unit(C(min(1, f + 0.03)) - C(f - 0.03)) + UP * r.uniform(-0.1, 0.8) * (1 if k % 2 else 0.4), UP * (1 if k % 2 else -1), r.uniform(7, 13), r.uniform(1.4, 2.4), BURN[(0, 1, 2)[k % 3]], r, n=6, curl=42, wave=12, thick=0.4, wisps=1, k=1)
    return mo

@model("ember_rebirth", 1.75, KILN, lit=("hot", "gold", "orange"))
def ember_rebirth():
    """And it is in them: a wall of flame goes out from the wielder on every side, its tongues blown back up over it."""
    mo = {}; r = np.random.default_rng(117); bone("root", None, (0, 0, 0)); FW = (("char", "red", "red", "orange"), ("char", "char", "red", "red"), ("red", "orange", "orange", "gold"), ("orange", "gold", "hot", "hot"), ("red", "red", "orange", "gold")); FL = (("orange", "gold", "orange", "red"), ("gold", "orange", "red", "red", "char"), ("hot", "gold", "orange", "red"), ("red", "red", "char"))
    for ring, (R, h0, K, s0, t0, t1, n, m) in enumerate(((36.0, 11.0, 20, 0.16, 0.0, 0.95, 90, 96), (19.0, 15.0, 14, 0.22, 0.10, 1.05, 52, 60))):
        g = f"math.clamp(({T} - {t0:.2f}) / {t1 - t0:.2f}, 0, 1)"; rb = bone(f"ring{ring}", "root", (0, 0, 0)); go = f"({s0} + {1 - s0:.2f} * {g} * (2 - {g}))"; mo[rb] = {"scale": [go, f"math.min(1, 0.4 + 2 * {g})", go]}
        base = bow(R, 250 - 20 * ring, ring + 2); high = (lambda h0, ring: lambda f: h0 * ends(f) * (0.85 + 0.30 * math.sin(2 * TAU * f + ring) + 0.2 * math.sin(5 * TAU * f)))(h0, ring)
        W = Wall(f"w{ring}_", base, high, V_(0, 0, 0), K, r, parent=rb, hang=0.45)
        for k, b in enumerate(W.B): f = (k + 0.5) / K; h = high(f); mo[b] = {"position": [0, f"-{h * 1.05:.1f} * (1 - {up(t0, t0 + 0.2, 0.2)}) + 1.2 * math.sin({T} * 640 - {k * 70})", 0], "rotation": lean(W.out(f), f"22 * (1 - {ease(t0, t0 + 0.4)}) + 5 * math.sin({T} * 560 - {k * 80})")}
        W.face(n, W=(1.5, 3.3), run=(0.10, 0.26), pal=FW, core=("gold", "hot"))
        for k in range(m):                                             # its flames: all blown one way along it and up, the long and the short
            f = (k + r.random()) / m; long_ = (1.0, 0.55, 0.75)[k % 3] * r.uniform(0.75, 1.25); lick(W.who(f), W.at(f, r.uniform(0.35, 0.95)), W.fwd(f) * r.uniform(0.5, 1.0) + UP * r.uniform(0.9, 1.5) + W.out(f) * r.uniform(-0.1, 0.5), W.fwd(f) + UP * 0.2, (21 if ring else 17) * long_ * (0.35 + 0.65 * ends(f)), r.uniform(2.2, 4.4), FL[k % 4], r, n=8, curl=38, wave=13, thick=0.35, core=("hot", "gold", "orange") if k % 4 in (0, 2) else None, wisps=1, k=1)
    return mo

NAMES = {"azure_sweep": ("The Swept Sea", "휩쓰는 바다"), "azure_sweep_l": ("The Swept Sea", "휩쓰는 바다"), "azure_surge": ("The Breaker", "내달리는 파도"), "azure_cast": ("The Thunder Spear", "뇌창"), "azure_thunder": ("The Sky's Answer", "하늘의 벼락"), "azure_upwell": ("The Sea Thrown Open", "터지는 바다"), "ember_brush": ("The Painted Bird", "화조도"), "ember_rebirth": ("The Wall of Flame", "번지는 불")}
VIEW = {k: (180, 12, 5, 24) for k in NAMES}
