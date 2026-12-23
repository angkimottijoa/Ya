"""The four that fill the sky (사신수 대기술의 초대형 모델): what the great arts of the divine beasts are built round.

  great_wave   a wave as high as a hill: it heaves up out of the ground, its crest runs over into claws of foam, and it falls
  black_wave   the same of the black water the Tortoise brings
  tiger_ridge  a rent torn by a paw too great to see, and out of it a range of rock, peak after peak, each with a claw's white edge
  ember_sun    a sun with a crust on it like an egg's: it glows through the cracks, and is broken open from within
  jade_mount   a mountain of six-sided pillars, set like the plates of a shell; at the end it is split down the middle and goes under

(Registered with the rest by spectacle3d. None of them dwindles: tools/burnaway.py.)
"""
import math
import numpy as np
import spectacle3d as S
from spectacle3d import T, bone, box, chain, circle, hoop, disc, model, up, yaw, roll, pitch, D
from beastfx3d import SEA, TIGER, FIRE, rgb, about, UP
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
            box(b, c, (w * 1.06, th, L * 1.42), F, ("abyss", "abyss", "deep", "deep", "blue", "blue", "pale", "foam")[j]); fc = c + n * (th * 0.5 + 0.1); bk = c - n * (th * 0.5 + 0.1)
            for q in range(3):
                m = st[q]; m = {5: {"ink": "blue", "abyss": "deep", "deep": "pale", "blue": "foam", "pale": "foam", "foam": "blue"}, 6: {"ink": "blue", "abyss": "blue", "deep": "foam", "blue": "foam", "pale": "foam", "foam": "pale"}}.get(j, {}).get(m, m)
                if j < 7: box(b, fc + X * us[q] * w, (w * ws[q], 2.0 + 0.4 * q, L * 1.40), F, m)
            j < 6 and box(b, bk + X * us[1] * w, (w * 0.34, 2.2, L * 1.4), F, "ink" if k % 2 else "deep"); j < 6 and k % 3 == 0 and box(b, bk + X * us[2] * w, (w * 0.14, 2.8, L * 1.4), F, "pale")
            if j == 6: box(b, bk, (w * 1.08, 3.4, L * 1.3), F, "foam")       # the white of it, over the back of the lip
            if j == 5: box(b, bk - d * L * 0.1 + X * r.uniform(-3, 3), (w * 0.6, 3.0, L * 1.1), F, "foam")
            if j >= 5:                                               # the claws: long, hooked, each with a smaller one off it
                for s in range((2, 3, 4)[j - 5]):
                    q = (s - ((2, 3, 4)[j - 5] - 1) / 2) * 0.34; g = big * r.uniform(0.9, 1.35) * (0.8, 1.0, 1.1)[j - 5]; c0 = p + d * L * (0.4 if j < 7 else 0.9) + X * q * w; dd = d * (0.35 if j < 7 else 1.0) + n * (0.9 if j < 7 else 0.25) + X * q * 0.9
                    chain(b, c0, dd, X, np.array([5.0, 4.8, 4.0, 2.9, 1.4]) * g, np.array([3.6, 3.4, 2.8, 2.0, 1.1]) * g, np.array([6.4, 6.4, 6, 5.2, 4.2]) * g, q * 14, 15, ("pale" if j < 7 and s % 2 else "foam", "foam", "foam", "foam", "foam"))
                    s % 2 == 0 and chain(b, c0 + D.unit(dd) * 9 * g, dd + X * (0.9 if q > 0 else -0.9), X, np.array([3.4, 2.8, 1.4]) * g, np.array([2.6, 2, 1.1]) * g, np.array([5, 4.6, 3.8]) * g, 0, 18, "foam")
            # it stands up straighter while it rises, hangs, and then goes over: the more, the nearer the lip
            early = V_(0, 3, 6, 10, 15, 20, 22, 20)[j]; over = V_(3, 5, 7, 10, 13, 15, 14, 12)[j]; t0 = 1.35 + lag + 0.07 * j; mo[b] = {"rotation": [f"{early:.1f} * (1 - {ease(0.3 + lag, 1.45 + lag)}) - {over:.1f} * {ease(t0, t0 + 1.0)} + {0.3 + 0.22 * j:.2f} * math.sin({T} * 170 + {24 * k + 38 * j})", 0, 0]}
            p = p + d * L * 0.96
    for k in range(17):                                              # what boils along its foot, and is flung up off it
        x = (k - 8) * 9.6; g = r.uniform(0.7, 1.3) * (1.15 if k % 3 == 0 else 0.85); z = -20 + 7 * math.sin(k * 1.7); b = bone(f"boil{k}", "root", (x, 0, z)); c = V_(x, -3, z)
        for s in range(3): a = r.uniform(-70, 70); chain(b, c + V_(r.uniform(-5, 5), 0, r.uniform(-4, 4)), V_(math.sin(math.radians(a)), 1.0, -0.5), X, np.array([7.6, 8, 6.6, 4.6, 2.2]) * g, np.array([6, 6, 5, 3.4, 1.8]) * g, np.array([7.6, 7.4, 6.6, 5.6, 4.4]) * g, a * 0.22, 17, ("deep", "blue", "pale", "foam", "foam"))
        mo[b] = {"position": [0, f"9 * math.sin({T} * 330 + {77 * k})", f"-5 * math.sin({T} * 260 + {51 * k})"], "rotation": [f"-14 * math.sin({T} * 300 + {63 * k})", 0, 0]}
    return mo
model("great_wave", 3.5, SEA, lit=("foam", "bolt", "pale"))(wave)
BLACK = {"ink": rgb("020604 040a08 06100c 081611 0a1c16"), "abyss": rgb("040a08 07140f 0a1d17 0d2820 10332a"), "deep": rgb("07140f 0c241d 10332a 154438 1b5747"), "blue": rgb("10332a 1b5747 26705c 338a72 4aa68a"), "pale": rgb("338a72 4aa68a 6cc0a2 96d8bc c2ecd6"), "foam": rgb("96d8bc c2ecd6 dcf4e4 eefaf0 fbfff8"), "bolt": rgb("a88a3c c8a850 e4cc80 f4e8b8 fffaec")}
model("black_wave", 3.5, BLACK, lit=("foam", "bolt", "pale"))(wave)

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

STONE = {"stone": rgb("16262a 21383c 2f4e52 44696a 638d88"), "deep": rgb("0d2a29 143e39 1e564d 2f7567 4a9a88"), "jade": rgb("1a8e64 28ac7a 3eca92 68e2ae a0f4d0"), "pale": rgb("84e2ba a4eece c4f7e1 def df0 f6fffb".replace("def df0", "defdf0")), "glow": rgb("a4eece c4f7e1 defdf0 f0fff8 ffffff"), "gold": rgb("96702a b68c36 d4aa4c eac870 fae4a0"), "ink": rgb("06090c 0b1013 11181b 1a2426 283636")}
@model("jade_mount", 4.6, STONE, lit=("jade", "pale", "glow"))
def jade_mount():
    mo = {}; r = np.random.default_rng(9); bone("root", None, (0, 0, 0)); a_ = 15.5
    for s, n in ((-1, "L"), (1, "R")): h = bone(f"half{n}", "root", (s * 60, 0, 0)); q = ease(3.25, 4.5); mo[h] = {"position": [f"{-s * 26} * {q}", f"-96 * {q} * {q}", 0], "rotation": [0, 0, f"{s * 20} * {q}"]}
    cells = [(i, j) for i in range(-5, 6) for j in range(-5, 6) if abs(i + j) <= 5 and max(abs(i), abs(j), abs(i + j)) + 0.3 * math.sin(i * 5 + j * 3) < 5]
    for i, j in cells:
        x, z = a_ * (i + j / 2) * 1.02, a_ * j * 0.883; dist = math.hypot((x + 8) / 1.15, z + 4) / a_; tall = 24 + 118 * math.exp(-0.17 * dist ** 1.75) - 20 * (dist > 4.2); h = tall * r.uniform(0.80, 1.16); p = V_(x, 0, z); par = "halfL" if x < -0.1 or (abs(x) <= 0.1 and z < 0) else "halfR"; b = bone(f"col{i + 5}{j + 5}", par, p); dark = int(r.integers(0, 3)); hi = dist < 1.5
        F = pitch(-z * 0.10) @ roll(x * 0.10); ax = F @ UP                                # (they lean a little together, as pillars of basalt do about a summit)
        m = ("ink", "stone", "deep")[dark]; disc(b, p + ax * (h * 0.5 - 8), a_ * 0.53, h + 16, m, 3, F)
        disc(b, p + ax * (h + 0.4), a_ * 0.47, 3.0, "deep" if dark else "stone", 3, F); disc(b, p + ax * (h + 1.6), a_ * 0.34, 3.0, "jade" if (i + 2 * j) % 4 == 0 else "stone", 3, F)
        for e in range(2): o = circle(60 * int(r.integers(0, 6)) + 30); ln = h * r.uniform(0.25, 0.6); box(b, p + F @ V_(o[0] * a_ * 0.5, h * r.uniform(0.35, 0.65), o[2] * a_ * 0.5), (1.5, ln, 1.5), F, ("jade", "glow", "gold", "deep")[int(r.integers(0, 4))])
        if hi or r.random() < 0.34:                                  # crags on the heights: split stone going up to a point, white where the snow lies
            for e in range(4 if hi else 2):
                o, t = about(r.uniform(0, 360)); g = (1.25 if hi else 0.7) * r.uniform(0.7, 1.15); chain(b, p + ax * (h - 6) + o * a_ * 0.22, ax + o * r.uniform(0.05, 0.35), t, np.array([11, 10.4, 8.8, 6.4, 3.8, 1.7]) * g, np.array([9, 8.2, 6.8, 5, 3.2, 1.6]) * g, np.array([10, 10, 9.4, 8.6, 7.4, 6]) * g, r.uniform(-3, 3), r.uniform(-3, 3), ("ink", "stone", "stone", "deep", "pale" if hi else "jade", "glow" if hi else "pale"))
        t0 = 0.05 + 0.13 * max(0, 5 - dist) + r.uniform(0, 0.08); mo[b] = {"position": [0, f"-{h + 70:.0f} * (1 - {up(t0, t0 + 0.55, 0.04)}) + 1.4 * math.sin({T} * 160 + {(i * 50 + j * 90) % 360})", 0]}
    for k in range(16): o, t = about(22.5 * k); b = bone(f"reef{k}", "root", o * 88); g = r.uniform(0.8, 1.4); chain(b, o * 88 + V_(0, -5, 0), UP + o * 0.7, t, np.array([13, 11, 8, 4]) * g, np.array([10, 8.4, 6, 3]) * g, np.array([12, 11, 9, 7]) * g, r.uniform(-6, 6), r.uniform(-6, 6), ("deep", "stone", "deep", "jade")); t0 = 0.4 + 0.03 * k; mo[b] = {"position": [0, f"-52 * (1 - {up(t0, t0 + 0.3, 0.2)}) - 60 * {ease(3.2, 4.3)}", 0]}
    return mo

COLOSSI = ("great_wave", "black_wave", "tiger_ridge", "ember_sun", "jade_mount")
NAMES = {"great_wave": ("The Great Wave", "청룡의 대해일"), "black_wave": ("The Black Wave", "현무의 흑해"), "tiger_ridge": ("Ridge of Claws", "백호의 산맥"), "ember_sun": ("The Sun's Egg", "주작의 태양"), "jade_mount": ("Mountain of the Tortoise", "현무의 산")}
