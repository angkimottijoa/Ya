"""The four that fill the sky (사신수 대기술의 초대형 모델): what the great arts of the divine beasts are built round.

  great_wave   a wave as high as a hill: it heaves up out of the ground, its crest runs over into claws of foam, and it falls
storm_bolt   the lightning that rides it
  tiger_ridge  a rent torn by a paw too great to see, and out of it a range of rock, peak after peak, each with a claw's white edge
  ember_sun    a sun with a crust on it like an egg's: it glows through the cracks, and is broken open from within
  stone_eye    the Serpent's eye, that turns to stone what it looks at; stone_patch, stone_crust, crust_burst: what it has looked at, and that broken
  hex_field    the ground become a great shell: six-sided pillars, ring after ring

(Registered with the rest by spectacle3d. None of them dwindles: tools/burnaway.py.)
"""
import math
import numpy as np
import spectacle3d as S
from spectacle3d import T, bone, box, chain, circle, hoop, disc, model, up, yaw, roll, pitch, D
from beastfx3d import SEA, TIGER, FIRE, rgb, about, UP
HM = S.HM
V_ = lambda *a: np.array(a, float)
def ease(t0, t1): p = f"math.clamp(({T} - {t0:.3f}) / {t1 - t0:.3f}, 0, 1)"; return f"({p} * {p} * (3 - 2 * {p}))"

# The great wave's way (seconds; units, 16 to a block at size 1): it comes from afar as a swell, grows as it runs, goes over with all its height, and runs out as white water. BP/scripts/descent.js RUN follows the same sums.
WAVE_LIFE = 3.9; WAY = ((26, 0.0, 1.1), (110, 0.55, 2.75), (44, 2.2, 3.7))
def way(t): return sum(a * (lambda p: p * p * (3 - 2 * p))(min(1, max(0, (t - q0) / (q1 - q0)))) for a, q0, q1 in WAY)
def wave():
    """One sheet of water, thirteen columns to it, each jointed eight times from its foot to its lip: hollow in front, thick at the foot, thin where it goes over, the lip torn into
    claws that hang over the hollow. The lines on it run unbroken from the foot to the claws, as they are cut in the old prints. The curl goes up it and along it."""
    mo = {}; r = np.random.default_rng(31); bone("root", None, (0, 0, 0)); N = 13; w = 12.0; X = V_(1, 0, 0); J = 8
    LEAN = V_(-34, -26, -12, 8, 34, 66, 100, 134)                    # (degrees from upright, toward the front, -z: how it stands at its height)
    mo["root"] = {"position": [0, f"-74 * (1 - {ease(0.0, 0.55)}) - 54 * (1 - {ease(0.35, 1.45)}) - 34 * {ease(2.05, 2.6)} - 22 * {ease(2.6, 3.7)}", " - ".join(["0"] + [f"{a} * {ease(q0, q1)}" for a, q0, q1 in WAY])]}
    line = [("deep", "blue", "pale"), ("ink", "blue", "deep"), ("blue", "foam", "deep"), ("deep", "blue", "abyss"), ("pale", "deep", "blue")]
    for k in range(N):
        x = (k - 6) * w; f = (k - 4.6) / 4.6; big = 0.58 + 0.60 * math.exp(-1.1 * f * f) + 0.03 * math.sin(k * 2.4); par = "root"; p = V_(x, -10, 34 * big - 6 + 3 * math.sin(k * 0.8)); lag = 0.035 * abs(k - 4.6); st = line[k % 5]; us = [r.uniform(-0.42, -0.24), r.uniform(-0.08, 0.10), r.uniform(0.26, 0.42)]; ws = [r.uniform(0.16, 0.30) for _ in range(3)]
        for j in range(J):
            a = math.radians(LEAN[j]); d = V_(0, math.cos(a), -math.sin(a)); n = V_(0, -math.sin(a), -math.cos(a)); L = V_(24, 23, 21, 19, 17, 14.5, 12, 9)[j] * big; th = V_(46, 38, 29, 21.5, 15.5, 11, 7.6, 5)[j] * (0.55 + 0.45 * big); b = bone(f"w{k}_{j}", par, p); par = b; F = np.stack([X, n, d], axis=1); c = p + d * L * 0.5 - n * th * 0.36
            # its back is one slope, plate lapping plate from foot to lip: from the back of this joint to the back of the next
            nj = min(j + 1, J - 1); a1 = math.radians(LEAN[nj]); n1 = V_(0, -math.sin(a1), -math.cos(a1)); th1 = V_(46, 38, 29, 21.5, 15.5, 11, 7.6, 5)[nj] * (0.55 + 0.45 * big); q0 = p - n * th * 0.80; q1 = p + d * L * 0.96 - n1 * th1 * 0.80
            if j < J - 1:
                e_ = q1 - q0; le = np.linalg.norm(e_); de = e_ / le; Fb = np.stack([X, np.cross(de, X), de], axis=1); cb = (q0 + q1) / 2; nb = Fb[:, 1] * (1 if Fb[:, 1] @ n < 0 else -1)
                box(b, cb - nb * 2.2, (w * 1.08, 6.4, le * 1.10), Fb, ("abyss", "abyss", "deep", "deep", "blue", "pale", "foam")[j])
                for q in range(3): box(b, cb + nb * 1.1 + X * us[q] * w, (w * ws[q] * 0.9, 1.5 + 0.3 * q, le * 1.12), Fb, {"foam": "blue", "pale": "blue", "ink": "ink"}.get(st[q], st[q]) if j < 5 else ("foam", "blue", "pale")[q])
            box(b, c + n * th * 0.12, (w * 1.05, th * 0.74, L * 1.16), F, ("abyss", "abyss", "deep", "deep", "blue", "blue", "pale", "foam")[j]); fc = c + n * (th * 0.5 + 0.1); bk = c - n * (th * 0.5 + 0.1)
            for q in range(3):
                m = st[q]; m = {5: {"ink": "blue", "abyss": "deep", "deep": "pale", "blue": "foam", "pale": "foam", "foam": "blue"}, 6: {"ink": "blue", "abyss": "blue", "deep": "foam", "blue": "foam", "pale": "foam", "foam": "pale"}}.get(j, {}).get(m, m)
                if j < 7: box(b, fc + X * us[q] * w, (w * ws[q], 2.0 + 0.4 * q, L * 1.40), F, m)
            if j >= 5:                                               # the claws: long, hooked, each with a smaller one off it
                for s in range((2, 3, 4)[j - 5]):
                    q = (s - ((2, 3, 4)[j - 5] - 1) / 2) * 0.34; g = big * r.uniform(0.9, 1.35) * (0.8, 1.0, 1.1)[j - 5]; c0 = p + d * L * (0.4 if j < 7 else 0.9) + X * q * w; dd = d * (0.35 if j < 7 else 1.0) + n * (0.9 if j < 7 else 0.25) + X * q * 0.9
                    chain(b, c0, dd, X, np.array([5.0, 4.8, 4.0, 2.9, 1.4]) * g, np.array([3.6, 3.4, 2.8, 2.0, 1.1]) * g, np.array([6.4, 6.4, 6, 5.2, 4.2]) * g, q * 14, 15, ("pale" if j < 7 and s % 2 else "foam", "foam", "foam", "foam", "foam"))
                    s % 2 == 0 and chain(b, c0 + D.unit(dd) * 9 * g, dd + X * (0.9 if q > 0 else -0.9), X, np.array([3.4, 2.8, 1.4]) * g, np.array([2.6, 2, 1.1]) * g, np.array([5, 4.6, 3.8]) * g, 0, 18, "foam")
            # it stands up straighter while it rises, hangs, and then goes over: the more, the nearer the lip
            early = V_(0, 2, 5, 8, 12, 16, 18, 16)[j]; over = V_(15, 15, 13, 9, 6, 4, 3, 2)[j]; t0 = 1.72 + 2.2 * lag + 0.025 * (7 - j); mo[b] = {"rotation": [f"-{early:.1f} * (1 - {ease(0.5 + lag, 1.7 + lag)}) + {over:.1f} * {ease(t0, t0 + 0.72)} + {0.3 + 0.22 * j:.2f} * math.sin({T} * 170 + {24 * k + 38 * j})", 0, 0]}
            p = p + d * L * 0.96
    for k in range(20):                                              # what boils along its foot: the chop of broken water, nothing in it long enough to look like a limb
        x = (k - 9.5) * 8.0; z = -9 + 5 * math.sin(k * 1.7); b = bone(f"boil{k}", "root", (x, 0, z)); q = r.uniform(0, 1, (16, 6))
        for s in range(16):                                          # (broken water: a low heap of small splinters lapping one another every way, dark beneath and white where it tops)
            h = 1 - abs(q[s, 1] * 2 - 1); hi = (1.0 + 9.5 * h * (0.45 + 0.55 * q[s, 2])) if s < 13 else 11 + 9 * q[s, 2]; F = yaw(q[s, 3] * 150 - 75) @ pitch(-50 * (q[s, 1] - 0.5) + 24 * q[s, 4] - 12) @ roll(56 * q[s, 5] - 28)
            box(b, V_(x + (q[s, 0] - 0.5) * 13, hi - 4, z + (q[s, 1] - 0.5) * 17), (2.6 + 3.0 * q[s, 4], 2.0, 2.0 + 2.0 * q[s, 3]) if s < 13 else (1.6, 1.5, 1.6), F, "foam" if hi > 6.0 else "pale" if hi > 4.2 else "blue" if hi > 2.6 else "deep")
        far = r.uniform(26, 62); mo[b] = {"position": [0, f"7 * math.sin({T} * 330 + {77 * k}) + {r.uniform(16, 30):.1f} * math.sin(180 * {ease(2.15, 3.1)}) + 34 * {ease(2.1, 2.6)} + 20 * {ease(2.6, 3.7)}", f"-5 * math.sin({T} * 260 + {51 * k}) - {far:.1f} * {ease(2.15, 3.5)}"], "rotation": [f"-14 * math.sin({T} * 300 + {63 * k})", 0, 0], "scale": f"1 + {r.uniform(0.9, 1.9):.2f} * {ease(2.05, 2.9)}"}
    return mo
model("great_wave", WAVE_LIFE, SEA, lit=("foam", "bolt", "pale"))(wave)
@model("tiger_ridge", 3.1, TIGER, lit=("glow", "white", "gold"))
def tiger_ridge():
    """It runs away along -z: seven great claws, low at the near end, highest two thirds of the way, bowed back over the way they came; the rock they broke stands against them in long splinters."""
    mo = {}; r = np.random.default_rng(12); bone("root", None, (0, 0, 0)); N = 7
    for k in range(N):
        z = -8 - 25 * k; g = (0.5, 0.72, 0.95, 1.2, 1.45, 1.2, 0.8)[k]; s0 = 1 if k % 2 else -1; x = 5 * s0; b = bone(f"peak{k}", "root", (x, 0, z)); t0 = 0.085 * k; c = V_(x, -8, z)
        W = np.array([19, 18.6, 17.4, 15.6, 13.4, 11, 8.4, 5.8, 3.4, 1.5]) * g; L = np.array([12, 12, 12, 11.6, 11, 10.2, 9.2, 8, 6.6, 5.2]) * g; d = V_(0.10 * s0, 1, -0.42); wide = V_(0, 0, 1)
        chain(b, c, d, wide, W, W * 0.62, L, 7.4, 0, ("steel", "pale", "white", "white", "white", "white", "white", "white", "glow", "glow"))      # the claw, ridged down its flanks, gold along the root of it
        chain(b, c, d, wide, W * 0.62, W * 0.62 + 2.6 * g, L, 7.4, 0, ("rock", "steel", "pale", "pale", "white", "white", "white", "glow", "glow", "glow")); chain(b, c, d, wide, W[:8] * 0.16, W[:8] * 0.62 + 4.4 * g, L[:8], 7.4, 0, ("ink", "ink", "steel", "steel", "steel", "pale", "pale", "white"))
        for i in range(3): chain(b, c + V_(0, 0, 0), d, wide, W[:2] * (1.22 - 0.10 * i), W[:2] * 0.62 * (1.3 - 0.1 * i), np.array([6 + 4.5 * i, 3.4]) * g, 0, 0, ("gold", "glow") if i == 2 else "rock" if i else "ink")
        for j in range(8):                                           # the splinters of rock: long, sharp, thrown outward, layered like slate
            a = 45 * j + r.uniform(-12, 12); o, t = about(a); e = g * r.uniform(0.6, 1.0) * (1.25 if abs(o[0]) > 0.6 else 0.7); q = c + o * V_(13, 0, 12) * g; dd = UP + o * r.uniform(0.45, 0.95)
            chain(b, q, dd, t, np.array([13, 12.4, 10.6, 8, 5, 2.2]) * e, np.array([8.4, 7.8, 6.6, 5, 3.4, 1.8]) * e, np.array([11, 11, 10.4, 9.6, 8.4, 6.6]) * e, 0, r.uniform(-3, 3), ("ink", "rock", "rock", "steel", "steel", "pale")); chain(b, q + o * 1.6 * e, dd, t, np.array([8, 7.4, 6, 4.2, 2.2]) * e, np.array([8.4, 7.8, 6.6, 5, 3.4]) * e, np.array([11, 11, 10.4, 9.6, 8.4]) * e, 0, 0, ("rock", "steel", "steel", "pale", "pale"))
        mo[b] = {"position": [0, f"-{136 * g:.0f} * (1 - {up(t0, t0 + 0.24, 0.10)})", 0], "rotation": [f"{-16} * (1 - {up(t0 + 0.05, t0 + 0.5, 0.35)})", 0, 0]}
    for k in range(20):                                              # stones flung up along it
        z = -4 - 8.6 * k; s = 1 if k % 2 else -1; e = r.uniform(3, 8); b = bone(f"stone{k}", "root", (s * 8, 3, z)); chain(b, V_(s * 8, 3, z), V_(s, 0.6, 0.2), UP, (e, e * 0.8, e * 0.4), (e * 0.7, e * 0.6, e * 0.3), (e, e * 0.8, e * 0.7), 10, 10, ("rock", "steel", "pale")); t0 = 0.05 + 0.03 * k; q = f"math.clamp(({T} - {t0:.3f}) / 1.2, 0, 1)"; mo[b] = {"position": [f"{s * r.uniform(24, 60):.0f} * {q}", f"{r.uniform(260, 460):.0f} * {q} * (1 - {q}) - 14 * {q}", f"{r.uniform(-20, 20):.0f} * {q}"], "rotation": [f"{r.uniform(300, 700):.0f} * {q}", 0, 0]}
    return mo

@model("ember_sun", 3.4, FIRE, lit=("hot", "gold", "orange"))
def ember_sun():
    mo = {}; r = np.random.default_rng(5); C = V_(0, 0, 0); bone("root", None, C); heart = bone("heart", "root", C); BREAK = 1.75
    [box(heart, C + o_ * 14, (17, 17, 25), D.frame_of(o_, (0.3, 1, 0.2)), ("hot", "gold", "hot")[k % 3]) for k in range(34) for y_ in [1 - 2 * (k + 0.5) / 34] for o_ in [V_(math.sqrt(1 - y_ * y_) * math.cos(k * 2.39996), y_, math.sqrt(1 - y_ * y_) * math.sin(k * 2.39996))]]
    beat = f"(1 + 0.05 * math.sin({T} * 520) + 0.10 * {ease(1.0, BREAK)} * math.sin({T} * 1500))"; mo[heart] = {"scale": [f"math.max(0.001, {up(0.0, 0.7, 0.12)} * {beat} * (1 + 0.9 * {ease(BREAK, BREAK + 0.25)}))"] * 3, "rotation": [0, f"{T} * 60", 0]}
    n = 46                                                           # the crust: plates of char over it, lit at the edges, with fire in the cracks between
    for k in range(n):
        y = 1 - 2 * (k + 0.5) / n; q = math.sqrt(1 - y * y); a = k * 2.39996; o = V_(q * math.cos(a), y, q * math.sin(a)); F = D.frame_of(o, np.cross(o, V_(0.13, 1, 0.07))) @ roll(r.uniform(-30, 30)); b = bone(f"plate{k}", "root", o * 31); w, l = r.uniform(12, 16), r.uniform(11, 15)
        box(b, o * 31.5, (w, l, 6), F, "char"); box(b, o * 31.2, (w * 0.72, l * 1.24, 5.4), F, "char"); box(b, o * 34.4, (w * 0.62, l * 0.62, 2.4), F, "red"); box(b, o * 35.6, (w * 0.3, l * 0.34, 1.8), F, "orange"); box(b, o * 28.6, (w * 1.16, l * 1.16, 2.0), F, "gold")
        t0 = BREAK + 0.10 * (1 - y); q_ = f"math.clamp(({T} - {t0:.3f}) / 1.3, 0, 1)"; fly = f"(1 - (1 - {q_}) * (1 - {q_}))"; g = r.uniform(90, 190); strain = f"{ease(0.9, BREAK)} * (5 + 2 * math.sin({T} * 1300 + {k * 71}))"
        mo[b] = {"position": [f"{o[0]:.3f} * ({strain} + {g:.0f} * {fly})", f"{o[1]:.3f} * ({strain} + {g:.0f} * {fly}) - 120 * {q_} * {q_}", f"{o[2]:.3f} * ({strain} + {g:.0f} * {fly})"], "rotation": [f"{r.uniform(-500, 500):.0f} * {q_}", f"{r.uniform(-300, 300):.0f} * {q_}", 0], "scale": [f"math.max(0.001, {up(0.012 * k, 0.35 + 0.012 * k, 0.15)})"] * 3}
    for g in range(3):                                               # its corona: tongues of fire standing off it on every side, all leaning the one way it turns
        ring = bone(f"corona{g}", "root", C); mo[ring] = {"rotation": [f"{(6, -8, 5)[g]} * math.sin({T} * 90 + {g * 120})", f"{T} * {(70, 95, 55)[g]}", 0], "scale": [f"math.max(0.001, {up(0.35 + 0.1 * g, 1.0 + 0.1 * g, 0.2)} * (1 + 0.06 * math.sin({T} * 700 + {g * 120}) + 0.6 * {ease(BREAK, BREAK + 0.35)}))"] * 3}
        for k in range(g, 42, 3):
            y = 1 - 2 * (k + 0.5) / 42; q0 = math.sqrt(1 - y * y); a = k * 2.39996 + 0.7; o = V_(q0 * math.cos(a), y, q0 * math.sin(a)); t = D.unit(V_(-o[2], 0.35, o[0])); e = (1.2, 0.75, 0.95)[(k // 3) % 3]; d = D.unit(o + t * 0.45)
            for m, q in ((("orange", "orange", "red", "red", "char"), 1.0), (("hot", "gold", "gold", "orange", "orange"), 0.62)): chain(ring, o * 29, d, t, np.array([15, 13.6, 9.8, 5.6, 2.2]) * e * q, np.array([8, 7.2, 5.6, 3.6, 1.8]) * e * (1.2 if q < 1 else 1), np.array([9.4, 9, 8.4, 7.4, 6.2]) * e * (0.88 if q < 1 else 1), 9, 0, m)
    return mo

@model("storm_bolt", 0.95, dict(SEA, white=rgb("dff2ff f0f9ff ffffff ffffff ffffff")), lit=("white", "bolt", "foam", "pale"))
def storm_bolt():
    """Lightning as the old prints cut it: a jagged stroke eleven blocks high, white at the heart, gold about it, edged in deep blue; it forks as it comes, and claws out over whatever it strikes. It is struck twice."""
    mo = {}; bone("root", None, (0, 0, 0))
    def stroke(b, P, w0, w1):
        for k in range(len(P) - 1):
            f = k / max(1, len(P) - 2); w = w0 + (w1 - w0) * f; e = P[k + 1] - P[k]; l = np.linalg.norm(e) + w * 0.5; F = D.frame_of(e, (0.6, 0.1, 0.8)); c = (P[k] + P[k + 1]) / 2
            box(b, c, (w, w, l), F, "white"); box(b, c, (w * 1.7, w * 0.6, l * 0.97), F, "bolt"); box(b, c, (w * 0.6, w * 1.7, l * 0.97), F, "bolt"); box(b, c, (w * 2.3, w * 0.34, l * 0.92), F, "blue"); box(b, c, (w * 0.34, w * 2.3, l * 0.92), F, "blue")
    def road(seed, a, z, n, j):
        q = np.random.default_rng(seed); P = [np.array(a, float) + (np.array(z, float) - a) * k / n for k in range(n + 1)]
        for k in range(1, n): P[k] = P[k] + V_(1 if k % 2 else -1, 0, 0) @ yaw(q.uniform(0, 360)) * j * q.uniform(0.6, 1.2) + V_(0, q.uniform(-4, 4), 0)
        return P
    for g, (t0, t1) in enumerate(((0.05, 0.34), (0.40, 0.90))):
        b = bone(f"stroke{g}", "root", (0, 0, 0)); P = road(40 + g, (14 - 26 * g, 178, 0), (0, 0, 0), 10, 17); stroke(b, P, 7.0, 10.5)
        for k in range(5): p = P[2 + 2 * k - (k > 3)]; a = 80 * k + 50 * g; u = circle(a); ln = 62 - 6 * k; stroke(b, road(60 + k + 9 * g, p, p + u * ln + V_(0, -ln * 0.75, 0), 5, 8), 4.4, 1.2)
        for k in range(7): u = circle(51.4 * k + 25 * g); ln = 48 + 12 * (k % 3); Q = road(80 + k + 9 * g, u * 3, u * ln, 6, 5); stroke(b, [V_(q[0], 1.6 + 3.4 * abs(math.sin(i * 1.9)) * (i < 6), q[2]) for i, q in enumerate(Q)], 4.4, 1.2)
        fl = f"(0.72 + 0.28 * math.sin({T} * 4300 + {90 * g}))"; on = f"({T} > {t0} && {T} < {t1} ? 1 : 0.001)"; mo[b] = {"scale": [f"math.max(0.001, {on} * {fl})", on, f"math.max(0.001, {on} * {fl})"]}
    return mo

@model("hex_field", 2.8, HM, lit=("jade", "pale", "gold"))
def hex_field():
    """The ground turned to a great shell: six-sided pillars that come up ring after ring from the middle outward, each ring higher than the last and leaning out, and go down again the same way."""
    mo = {}; r = np.random.default_rng(3); bone("root", None, (0, 0, 0)); a_ = 13.0
    for i in range(-7, 8):
        for j in range(-7, 8):
            R = max(abs(i), abs(j), abs(i + j)); x, z = a_ * (i + j / 2) * 1.02, a_ * j * 0.883
            if not 1 <= R <= 7 or (R == 7 and r.random() < 0.45): continue
            u = D.unit(V_(x, 0, z)); h = 5 + 1.1 * R ** 1.75 * r.uniform(0.75, 1.25); ax = D.unit(UP + u * 0.05 * R); F = D.frame_of(ax, u); F = np.stack([F[:, 0], F[:, 2], -F[:, 1]], axis=1); p = V_(x, 0, z); b = bone(f"hex{i + 7}_{j + 7}", "root", p); m = ("ink", "scute", "rock")[int(r.integers(0, 3))]
            disc(b, p + ax * (h / 2 - 4), a_ * 0.52, h + 8, m, 3, F); disc(b, p + ax * (h + 0.4), a_ * 0.47, 2.2, "scute", 3, F); disc(b, p + ax * (h + 1.3), a_ * 0.33, 2.0, "moss", 3, F); disc(b, p + ax * (h + 2.0), a_ * 0.17, 1.8, "jade" if (i - j) % 3 else "gold", 3, F)
            t0 = 0.02 + 0.115 * R + r.uniform(0, 0.05); q = f"math.clamp(({T} - {t0:.3f}) / {1.55:.2f}, 0, 1)"; e = f"math.min(1, 1.35 * math.sin(180 * {q}))"; mo[b] = {"position": [0, f"-{h + 12:.0f} * (1 - {e})", 0], "rotation": [0, 0, f"{r.uniform(-5, 5):.1f} * math.sin({T} * 700 + {60 * R}) * {e}"]}
    return mo

@model("stone_eye", 3.7, dict(HM, amber=rgb("7a4a08 a86c10 d89a1c f2c440 ffe88a"), basalt=rgb("0b0f12 12181c 1b2429 27343a 3a4b51")), lit=("amber", "eye", "jade", "pale", "gold"))
def stone_eye():
    """The Serpent's eye, three blocks across the half: lids of lapped scale that draw back above and below; an iris of amber fibres; a pupil that is only a slit. It opens, narrows, blinks once, looks on, and shuts."""
    mo = {}; r = np.random.default_rng(8); bone("root", None, (0, 0, 0)); R = 46.0; ball_ = bone("ball", "root", (0, 0, 0)); front = V_(0, 0, -1)
    def sph(a, b): return V_(math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b))
    for j in range(-4, 5):                                           # the ball: dark, veined with jade toward the rim
        b = math.radians(19 * j); n = max(4, int(round(18 * math.cos(b))))
        for i in range(n):
            a = 2 * math.pi * i / n; o = sph(a, b); box(ball_, o * (R - 5), (2 * math.pi * R * math.cos(b) / n * 1.12, 16.5, 9), D.frame_of(o, UP) @ np.eye(3), "ink" if o @ front > 0.2 else "basalt")
    for ring_, (rad, m, w) in enumerate(((36, "scute", 6), (31.5, "jade", 4), (26, "amber", 8), (18.5, "gold", 7), (11.5, "amber", 7))):      # the iris, ring within ring, standing out like a lens
        for i in range(24): a = 2 * math.pi * i / 24; u = V_(math.cos(a), math.sin(a), 0); z = -math.sqrt(R * R - rad * rad) - 1.2 - 0.8 * ring_; ln = w + (i % 3) * 1.6; box(ball_, u * rad + V_(0, 0, z), (ln, 2 * math.pi * rad / 24 * 1.1, 4), np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]]), ("eye" if i % 2 else m) if m == "amber" else m)
    sl = bone("slit", ball_, (0, 0, -R)); [box(sl, (0, 7.4 * k, -R - 4.6 + 0.09 * k * k), (12.5 - 0.40 * k * k, 8.2, 5), np.eye(3), "ink") for k in range(-5, 6)]; [box(sl, (0, 6.6 * k, -R - 6.8 + 0.09 * k * k), (max(0.8, 3.2 - 0.22 * k * k), 7.4, 3), np.eye(3), "jade") for k in range(-3, 4)]; [box(ball_, V_(-14, 15, -R - 4) + V_(q * 4, -q * 3, 0), (6 - 2 * q, 5 - 1.5 * q, 3), np.eye(3), "pale") for q in range(2)]      # (a light in it)
    open_ = f"({ease(0.10, 0.42)} * (1 - {ease(3.15, 3.42)}) * (1 - 0.92 * math.sin(math.clamp(({T} - 1.62) / 0.26, 0, 1) * 180)))"
    mo[sl] = {"scale": [f"1.9 - 1.35 * {ease(0.35, 0.8)} + 0.7 * {ease(3.0, 3.3)} + 0.07 * math.sin({T} * 700)", 1, 1]}; mo[ball_] = {"rotation": [f"2 * math.sin({T} * 210)", f"3 * math.sin({T} * 160)", 0]}
    for sg, nm in ((1, "lidU"), (-1, "lidD")):                       # the lids: courses of scale from the lash to the brow, each lapped over the next, horned at the edge
        b_ = bone(nm, "root", (0, 0, 0)); mo[b_] = {"rotation": [f"{-sg * 80} * {open_}", 0, 0]}
        for j in range(6):
            b = math.radians(5 + 15.5 * j) * sg; n = max(3, int(round(11 * math.cos(b))))
            for i in range(n):
                a = math.radians(-96 + 192 * (i + 0.5) / n); o = sph(a, b); w = math.radians(192) / n * R * math.cos(b) * 1.2; F = D.frame_of(o, UP); box(b_, o * (R + 6 + 0.7 * (5 - j)), (w, 14.5, 5.5), F, ("scute", "moss", "scute")[(i + j) % 3]); box(b_, o * (R + 9.4 + 0.7 * (5 - j)), (w * 0.62, 8, 2.6), F, "moss" if (i + j) % 2 else "rock")
                if j == 0: box(b_, sph(a, b * 0.2) * (R + 9), (w * 1.02, 4.4, 6), F, "jade"); i % 2 == 0 and chain(b_, sph(a, b) * (R + 9), o * 0.8 + UP * sg * 0.55, UP, (5, 3.6, 1.6), (5, 3.6, 1.6), (6, 6, 6), 0, 0, ("rock", "claw", "pale"))
    mo["root"] = {"position": [0, f"5 * math.sin({T} * 120)", 0]}
    return mo

@model("stone_patch", 1.9, HM, lit=("jade", "pale", "gold"))
def stone_patch():
    """Ground that has been looked at: it cracks into six-sided flags, which start up crooked, stand, and settle."""
    mo = {}; r = np.random.default_rng(13); bone("root", None, (0, 0, 0)); a_ = 13.0
    for i in range(-2, 3):
        for j in range(-2, 3):
            R = max(abs(i), abs(j), abs(i + j))
            if R > 2: continue
            x, z = a_ * (i + j / 2) * 1.02, a_ * j * 0.883; h = 7 - 1.6 * R + r.uniform(-1, 2.4); u = V_(x, 0, z); ax = D.unit(UP + u * 0.006 + V_(r.uniform(-0.12, 0.12), 0, r.uniform(-0.12, 0.12))); F = D.frame_of(ax, V_(1, 0, 0.1)); F = np.stack([F[:, 0], F[:, 2], -F[:, 1]], axis=1); p = V_(x, 0, z); b = bone(f"flag{i + 2}_{j + 2}", "root", p)
            disc(b, p + ax * (h / 2 - 5), a_ * 0.50, h + 10, ("rock", "scute", "rock")[(i - j) % 3], 3, F); disc(b, p + ax * (h + 0.4), a_ * 0.40, 1.8, "rock", 3, F); (i + 2 * j) % 3 == 0 and disc(b, p + ax * (h + 1.2), a_ * 0.17, 1.4, "jade", 3, F)
            t0 = 0.03 + 0.05 * R + r.uniform(0, 0.05); mo[b] = {"position": [0, f"-{h + 13:.0f} * (1 - {up(t0, t0 + 0.2, 0.25)}) - {h + 13:.0f} * {ease(1.2 + 0.08 * R, 1.82)}", 0]}
    return mo

CRUST = dict(HM, slate=rgb("3c4348 50595e 667074 7f898b 9aa3a2"))
def crust(mo_of):
    """Stone grown up over whoever stands there, two blocks high: plate on plate from the feet to the crown."""
    mo = {}; r = np.random.default_rng(21); bone("root", None, (0, 0, 0))
    for lv in range(6):
        y = 1 + 6.0 * lv; rad = (8.6, 7.8, 7.4, 7.8, 6.6, 4.2)[lv]; n = (7, 6, 6, 6, 5, 4)[lv]
        for i in range(n):
            a = 360 / n * (i + 0.5 * (lv % 2)) + r.uniform(-9, 9); o, t = about(a); p = o * rad + V_(0, y, 0); b = bone(f"crust{lv}_{i}", "root", p); d = D.unit(UP - o * (0.05 + 0.10 * lv * (lv > 3))); g = r.uniform(0.85, 1.25); m = ("slate", "rock", "slate", "scute")[(i + lv) % 4]
            chain(b, p - V_(0, 2, 0), d, t, np.array([8.6, 8.2, 5.2]) * g, np.array([4.4, 4.2, 3.0]) * g, np.array([4, 4.4, 3.2]) * g, 0, 0, (m, m, "slate")); box(b, p + o * 2.2 * g + UP * 1.4, (4.4 * g, 4.8 * g, 1.6), D.frame_of(UP, o), "slate" if m != "slate" else "rock"); i % 3 == lv % 3 and box(b, p + o * 2.9 * g + UP * 1.2, (1.0, 6.4 * g, 1.0), roll(r.uniform(-30, 30)), "jade")
            mo[b] = mo_of(lv, i, o, p, r)
    return mo
@model("stone_crust", 7.0, CRUST, lit=("jade",))
def stone_crust(): return crust(lambda lv, i, o, p, r: {"scale": f"math.max(0.001, {up(0.02 + 0.11 * lv + 0.012 * i, 0.16 + 0.11 * lv + 0.012 * i, 0.25)})"})
@model("crust_burst", 1.5, CRUST, lit=("jade",))
def crust_burst():
    """The same stone, struck: every plate of it flies its own way, turning, and goes down through the ground."""
    def go(lv, i, o, p, r): v = o * r.uniform(46, 96) + V_(r.uniform(-14, 14), 0, r.uniform(-14, 14)); u = r.uniform(60, 130) + 10 * lv; w = r.uniform(-420, 420, 3); return {"position": [f"{v[0]:.0f} * {T}", f"{u:.0f} * {T} - 165 * {T} * {T}", f"{v[2]:.0f} * {T}"], "rotation": [f"{x:.0f} * {T}" for x in w]}
    return crust(go)

COLOSSI = ("great_wave", "tiger_ridge", "ember_sun", "hex_field", "stone_eye", "storm_bolt")
NAMES = {"great_wave": ("The Great Wave", "청룡의 대해일"), "storm_bolt": ("The Dragon's Lightning", "청룡의 벼락"), "tiger_ridge": ("Ridge of Claws", "백호의 산맥"), "ember_sun": ("The Sun's Egg", "주작의 태양"), "hex_field": ("Field of the Shell", "현무의 육각 대지"), "stone_eye": ("Eye of Stone", "석화의 눈"), "stone_patch": ("Petrified Ground", "굳은 땅"), "stone_crust": ("Turned to Stone", "석화"), "crust_burst": ("Shattered Stone", "부서진 돌")}
