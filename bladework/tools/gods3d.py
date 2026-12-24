"""What the great arts of the four beasts are staged with, since v6.26 (사신수 새 연출). Registered with the rest by tools/spectacle3d.py.

  dragon_falls  the falls the Azure Dragon climbs (용문): they come down out of the sky, stand, and at the last bow over from the brink and break as one wave
"""
import math
import numpy as np
import spectacle3d as S
from spectacle3d import T, bone, box, chain, model, up, yaw, roll, pitch, D
from beastfx3d import SEA, TIGER, FIRE, about, UP
from colossus3d import V_, ease
HM = S.HM; X = V_(1, 0, 0); A = lambda *v: np.array(v, float)

FALLS_BREAK = 3.05; FALLS_LIFE = FALLS_BREAK + 1.75                       # (s: when the brink begins to go over: BP/scripts/descent.js)
@model("dragon_falls", FALLS_LIFE, SEA, lit=("foam", "bolt", "pale"))
def dragon_falls():
    """At size 4 it is 24 blocks across and 24 high; it looks along -z. A sheet of eleven columns, each jointed six times, hollow toward them; on it the lines of the water, running down without an end;
    at its foot what it beats up, at its brink the foam it comes out of. When it breaks each joint goes over a little further than the one under it: it is then a wave, and comes down before it."""
    mo = {}; r = np.random.default_rng(8); bone("root", None, (0, 0, 0)); N, J, w, h = 11, 6, 9.2, 16.0
    for k in range(N):
        f = (k - (N - 1) / 2) / ((N - 1) / 2); x = f * 46; z0 = -11 * f * f; turn = f * 26; Y = yaw(-turn); tall = 1 - 0.10 * abs(f) + r.uniform(-0.03, 0.03); par = "root"; t0 = 0.02 + 0.10 * abs(f) + r.uniform(0, 0.05); s = Y @ X; out = Y @ V_(0, 0, -1)
        col = bone(f"col{k}", "root", V_(x, 0, z0)); drop = f"math.clamp(({T} - {t0:.3f}) / 0.42, 0, 1)"; mo[col] = {"position": [0, f"{128:.0f} * (1 - {drop} * {drop})", 0]}; par = col
        n = 3 if k % 2 else 4; lines = sorted(r.uniform(-0.42, 0.42, n)); pat = [(q, r.uniform(0.07, 0.15), r.uniform(0, h), r.uniform(0.35, 0.7) * h, m) for q, m in zip(lines, r.permutation(["foam", "pale", "pale", "blue"]))]; sp = r.uniform(66, 84)
        for j in range(J):
            hh = h * tall; y0 = j * hh; c = V_(x, y0, z0); b = bone(f"c{k}_{j}", par, c); par = b; th = 6.4 - 0.62 * j; m = ("abyss", "deep") if k % 2 else ("deep", "blue")
            box(b, c + UP * hh / 2, (w * 1.10, hh * 1.03, th), Y, m[0]); box(b, c + UP * hh / 2 + out * (th / 2 - 0.2), (w * 0.66, hh * 1.04, 1.8), Y, m[1]); box(b, c + UP * hh / 2 + out * (th / 2 + 0.2) + s * w * (0.36 if k % 2 else -0.36), (w * 0.14, hh * 1.04, 2.2), Y, "ink")
            t1 = FALLS_BREAK + 0.05 * abs(f) * 2 + 0.05 * (J - j); g = (12, 14, 18, 24, 32, 38)[j]; mo[b] = {"rotation": [f"{g} * {ease(t1, t1 + 0.72)}", 0, 0]}
            run = bone(f"r{k}_{j}", b, c); mo[run] = {"position": [0, f"-math.mod({T} * {sp:.1f}, {hh:.2f})", 0]}                       # (the lines: the same again every joint's length, so that they run on from one into the next)
            for q, wd, ph, ln, mt in pat:
                yy = y0 + ph % hh + hh * 0.5; box(run, V_(x, yy, z0) + s * w * q + out * (th / 2 + 0.7), (w * wd, ln, 1.9), Y, mt); box(run, V_(x, yy - ln * 0.62, z0) + s * w * q + out * (th / 2 + 0.7), (w * wd * 0.55, ln * 0.34, 1.7), Y, mt)
        # the brink of it: claws of foam, that go over with it
        top = V_(x, J * h * tall, z0)
        box(par, top - UP * 1.0, (w * 1.10, 4.0, 5.6), Y, "blue"); box(par, top - UP * 1.4 + out * 2.0, (w * 0.8, 3.0, 4.0), Y, "pale")
        for q in range(6):                                           # (long and short, thin, each hooked its own way: no two alike)
            g = r.uniform(0.6, 1.25); u_ = (q - 2.5) / 2.5; lean = u_ * 0.45 + r.uniform(-0.2, 0.2); p = top + s * w * 0.46 * u_ - UP * r.uniform(-1.5, 4) + out * r.uniform(0, 3)
            chain(par, p, UP * r.uniform(0.3, 1.0) + out + s * lean, s, A(3.0, 3.2, 2.7, 2.0, 1.4, 0.7) * g, A(2.8, 2.8, 2.3, 1.7, 1.2, 0.6) * g, A(4.2, 4.6, 4.6, 4.4, 4.0, 3.4) * g, u_ * 7, r.uniform(17, 25), ("blue", "pale", "pale", "foam", "foam", "foam") if q % 2 else ("pale", "foam", "foam", "foam", "foam", "foam"))
        # its foot: what it beats up out of the pool, heaving
        for q in range(2):
            p = V_(x, 0, z0) + out * (6 + 6 * q) + s * r.uniform(-3, 3); g = r.uniform(0.8, 1.25); b = bone(f"f{k}_{q}", "root", p - UP * 4); ph = r.uniform(0, 360)
            for a in (-34, 0, 34): chain(b, p - UP * 5, UP + out * 0.5 + s * a / 60, s, A(7, 6.6, 5.2, 3.6, 1.9) * g, A(6, 5.6, 4.4, 3, 1.6) * g, A(4.6, 4.6, 4.4, 4, 3.4) * g, a * 0.35, 22, ("blue" if q else "deep", "pale", "foam", "foam", "foam"))
            mo[b] = {"scale": [f"math.max(0.001, {ease(t0 + 0.38, t0 + 0.55)} * (1 + 0.10 * math.sin({T} * 900 + {ph:.0f})))"] + [f"math.max(0.001, {ease(t0 + 0.38, t0 + 0.55)} * (0.95 + 0.30 * math.sin({T} * 760 + {ph + 70:.0f})))"] + [f"math.max(0.001, {ease(t0 + 0.38, t0 + 0.55)})"], "position": [f"{-out[0] * 34:.1f} * {ease(FALLS_BREAK + 0.45, FALLS_LIFE)}", 0, f"{out[2] * 34:.1f} * {ease(FALLS_BREAK + 0.45, FALLS_LIFE)}"]}
    for k in range(22):                                              # and what flies off it
        q = r.uniform(-1, 1); p = V_(q * 46, r.uniform(2, 10), -11 * q * q - 10); b = bone(f"d{k}", "root", p); e = r.uniform(0.9, 1.7); chain(b, p, V_(r.uniform(-0.6, 0.6), 1, -0.5), X, (e, e * 1.3, e * 0.9, e * 0.4), (e, e * 1.2, e * 0.8, e * 0.4), (e * 1.6, e * 1.8, e * 1.8, e * 1.5), 24, 14, "foam" if k % 3 else "pale"); per = r.uniform(0.9, 1.4); u = f"math.mod({T} + {r.uniform(0, 1.4):.2f}, {per:.2f})"
        mo[b] = {"position": [f"{r.uniform(-12, 12):.0f} * {u}", f"{r.uniform(48, 84):.0f} * {u} - 78 * {u} * {u}", f"{r.uniform(-30, -8):.0f} * {u}"], "scale": f"({T} > 0.55 && {T} < {FALLS_BREAK + 0.9:.2f} ? 1 : 0.001)"}
    return mo

NAMES = {"dragon_falls": ("Dragon Gate Falls", "용문의 폭포")}
VIEW = {"dragon_falls": (160, 4, 1.7, 46)}
