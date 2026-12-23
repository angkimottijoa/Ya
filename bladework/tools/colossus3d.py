"""The four that fill the sky (사신수 대기술의 초대형 모델): what the great arts of the divine beasts are built round.

  great_wave   a wave as high as a hill: it heaves up out of the ground, its crest runs over into claws of foam, and it falls
storm_bolt   the lightning that rides it
  tiger_ridge  a rent torn by a paw too great to see, and out of it a range of rock, peak after peak, each with a claw's white edge
  ember_sun    a sun with a crust on it like an egg's: it glows through the cracks, and is broken open from within
  hex_field    the ground become a great shell: six-sided pillars, ring after ring
  shell_tortoise  a shell that closes over them plate by plate, and gets up: the Tortoise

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

def wave():
    """One sheet of water, thirteen columns to it, each jointed eight times from its foot to its lip: hollow in front, thick at the foot, thin where it goes over, the lip torn into
    claws that hang over the hollow. The lines on it run unbroken from the foot to the claws, as they are cut in the old prints. The curl goes up it and along it."""
    mo = {}; r = np.random.default_rng(31); bone("root", None, (0, 0, 0)); N = 13; w = 12.0; X = V_(1, 0, 0); J = 8
    LEAN = V_(-34, -26, -12, 8, 34, 66, 100, 134)                    # (degrees from upright, toward the front, -z: how it stands at its height)
    mo["root"] = {"position": [0, f"-128 * (1 - {up(0.0, 1.0, 0.04)}) - 40 * {ease(2.3, 3.3)}", f"-46 * {ease(0.1, 2.7)}"]}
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
            early = V_(0, 2, 5, 8, 12, 16, 18, 16)[j]; over = V_(3, 5, 7, 9, 10, 9, 7, 5)[j]; t0 = 1.35 + lag + 0.07 * j; mo[b] = {"rotation": [f"-{early:.1f} * (1 - {ease(0.3 + lag, 1.45 + lag)}) + {over:.1f} * {ease(t0, t0 + 1.0)} + {0.3 + 0.22 * j:.2f} * math.sin({T} * 170 + {24 * k + 38 * j})", 0, 0]}
            p = p + d * L * 0.96
    for k in range(20):                                              # what boils along its foot: sprays of small hooked claws, thrown forward and up, none of them a lump
        x = (k - 9.5) * 8.0; g = r.uniform(0.75, 1.2) * (1.3 if k % 4 == 0 else 0.9); z = -16 + 8 * math.sin(k * 1.7); b = bone(f"boil{k}", "root", (x, 0, z)); c = V_(x, -3, z)
        for s in range(3): a = (s - 1) * 38 + r.uniform(-9, 9); chain(b, c + V_((s - 1) * 3, 0, r.uniform(-3, 3)), V_(math.sin(math.radians(a)), 1.0, -0.55), X, np.array([5.2, 4.8, 3.8, 2.4, 1.1]) * g, np.array([4.0, 3.6, 2.8, 1.9, 1.0]) * g, np.array([6.4, 6.2, 5.8, 5.2, 4.2]) * g, a * 0.26, 19, ("blue", "pale", "foam", "foam", "foam"))
        mo[b] = {"position": [0, f"7 * math.sin({T} * 330 + {77 * k})", f"-5 * math.sin({T} * 260 + {51 * k})"], "rotation": [f"-14 * math.sin({T} * 300 + {63 * k})", 0, 0]}
    return mo
model("great_wave", 3.5, SEA, lit=("foam", "bolt", "pale"))(wave)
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

@model("shell_tortoise", 6.7, HM, lit=("jade", "pale", "eye"), pale=("belly", "claw"))
def shell_tortoise():
    """The shell comes first: plates break up out of the ground all round, go over in an arc and lock together, course upon course, over whoever stands there - and only then does the shell put out a head, a tail and
    four legs, and get up. It stands over them; it rears; it lets all its weight down. At the end the plates come loose one by one and go back into the earth with it. (Its serpent is loose: hyeonmu.js.)"""
    plates = []; old = S._hexplate
    def plate(B, p, *a): n = bone(f"lid{len(plates)}", "heave", p); plates.append((n, np.array(p, float))); old(n, p, *a)
    S._hexplate = plate
    try: mo = S.MODELS["black_tortoise"]["fn"]()
    finally: S._hexplate = old
    B_ = S.BONES
    for n in ("coil", "rear", "shead", "sjaw"): B_.pop(n, None); mo.pop(n, None)
    for n in [n for n in B_ if B_[n]["parent"] == "root" and n != "heave"]: B_.pop(n); mo.pop(n, None)      # (the clods of its old rising: timed for another art)
    r = np.random.default_rng(77); C = V_(0, 21, 0); A = V_(25, 18, 30); LOOSE = 5.15
    for k in range(16):                                              # a course of great plates standing round its rim, the first to come up
        a = math.radians(22.5 * k + 11); o = V_(math.sin(a), 0.34, -math.cos(a)); p = C + A * o * V_(1.0, 1, 1.0); n = D.unit((p - C) / A ** 2); z = D.unit(UP - (UP @ n) * n); b = bone(f"lid{len(plates)}", "heave", p); plates.append((b, p)); old(b, p, np.stack([np.cross(n, z), n, z], axis=1), 6.4, 2.8, 1.1)
    for k, (b, p) in enumerate(plates):                              # a horn of stone to every plate, bowed back toward the tail: the taller, the nearer the crown
        n = D.unit((p - C) / A ** 2); h = max(0.0, (p[1] - C[1]) / A[1])
        if h < 0.75 and k % 2: continue                              # (room between them for the shell to be seen, and for the serpent to lie)
        g = (0.42 if h < 0.5 else 0.5) if h < 0.75 else (0.95, 1.15, 1.25, 1.1, 0.9)[k % 5]; o = D.unit(n + V_(0, 0, 0.55)); t = D.unit(np.cross(o, V_(0, 0, 1)) + V_(1e-3, 0, 0))
        chain(b, p + n * 2, o, t, np.array([6.4, 5.4, 4.2, 2.8, 1.3]) * g, np.array([6.0, 5.0, 3.8, 2.6, 1.3]) * g, np.array([4.6, 4.6, 4.4, 4, 3.4]) * g, 0, 0, ("ink", "rock", "scute", "jade", "pale")); chain(b, p + n * 2 + D.unit(np.cross(n, t)) * 3.4 * g, o, t, np.array([3, 2.2, 1.1]) * g, np.array([3, 2.2, 1.1]) * g, np.array([4, 3.6, 3]) * g, 0, 0, ("rock", "scute", "jade"))
    rear = f"({ease(3.85, 4.45)} * (1 - {ease(4.5, 4.68)}))"; hit = f"math.sin(math.clamp(({T} - 4.68) / 0.5, 0, 1) * 180)"; roar = f"({ease(1.55, 1.8)} * (1 - {ease(2.4, 2.8)}))"; stand = ease(1.3, 1.95); crush = f"{ease(4.5, 4.68)}"
    mo["root"] = {"position": [0, 0, 0]}
    mo["heave"] = {"position": [0, f"-14 * (1 - {stand}) - 13 * {crush} - 2.0 * {hit} - 84 * {ease(5.4, 6.65)}", 0], "rotation": [f"-25 * {rear} + 4 * {hit}", 0, f"math.sin({T} * 1700) * 1.1 * (1 - {ease(1.0, 1.9)})"]}
    q = ease(0.62, 1.05); mo["body"] = {"scale": [f"math.max(0.001, {q})"] * 3}                       # (what is under the plates is there once they have closed)
    out = ease(1.12, 1.5); mo["neck"] = {"position": [0, f"-6 * (1 - {out})", f"24 * (1 - {out})"], "rotation": [f"14 * {rear} - 18 * {roar}", f"math.sin({T} * 90) * 8", 0]}; mo["head"] = {"rotation": [f"-10 * {rear} - 8 * {roar} + 4 * math.sin({T} * 140)", 0, 0]}; mo["tjaw"] = {"rotation": [f"26 * {roar} + 22 * {rear}", 0, 0]}
    t_ = mo["tail"] = {"position": [0, 0, f"-26 * (1 - {out})"], "rotation": [0, f"math.sin({T} * 200) * 14", 0]}
    for n, sx, sz in (("legLF", 1, -1), ("legRF", -1, -1), ("legLB", 1, 1), ("legRB", -1, 1)): mo[n] = {"position": [f"{-sx * 12} * (1 - {out})", 0, f"{-sz * 12} * (1 - {out})"], "rotation": [f"-46 * {rear}" if sz < 0 else f"22 * {rear}", 0, (f"{-sx * 10} * {rear} + " if sz < 0 else "") + f"{sx * 34} * {crush}"]}
    for k, (b, p) in enumerate(plates):                              # rim first, crown last: up, over, and home with a knock
        h = (p[1] - C[1]) / A[1]; u = D.unit(V_(p[0], 0, p[2]) + V_(0, 0, 1e-3)); t0 = 0.02 + 0.62 * max(0, h - 0.3) + 0.012 * (k * 7 % 16); q = f"math.clamp(({T} - {t0:.3f}) / 0.46, 0, 1)"; e = f"({q} * {q} * (3 - 2 * {q}))"; d = 34 + 26 * h
        t1 = LOOSE + r.uniform(0, 0.55) * (1.3 - h); g = f"math.max(0, {T} - {t1:.3f})"; v = r.uniform(26, 44)
        mo[b] = {"position": [f"{u[0] * d:.1f} * (1 - {e}) + {u[0] * v:.1f} * {g}", f"{-(p[1] + 22):.0f} * (1 - {e}) + {46 + 34 * h:.0f} * math.sin(180 * {e}) + {r.uniform(30, 60):.0f} * {g} - 190 * {g} * {g}", f"{u[2] * d:.1f} * (1 - {e}) + {u[2] * v:.1f} * {g}"],
                 "rotation": [f"{u[2] * 150:.0f} * (1 - {e}) + {r.uniform(-150, 150):.0f} * {g}", 0, f"{-u[0] * 150:.0f} * (1 - {e}) + {r.uniform(-150, 150):.0f} * {g}"]}
    return mo

COLOSSI = ("great_wave", "tiger_ridge", "ember_sun", "hex_field", "shell_tortoise", "storm_bolt")
NAMES = {"great_wave": ("The Great Wave", "청룡의 대해일"), "storm_bolt": ("The Dragon's Lightning", "청룡의 벼락"), "tiger_ridge": ("Ridge of Claws", "백호의 산맥"), "ember_sun": ("The Sun's Egg", "주작의 태양"), "hex_field": ("Field of the Shell", "현무의 육각 대지"), "shell_tortoise": ("The Living Shell", "현무의 등껍질")}
