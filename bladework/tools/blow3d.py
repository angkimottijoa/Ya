"""What a common blow of the divine beasts' weapons, and of the Black Dragon's Sword, throws up where it lands (평타의 입체 효과): set down by BP/scripts/blows.js.
Each is out at once, at its height within three ticks, and burns away (tools/burnaway.py); -z is on, the way the blow went.

  azure_break   breakers standing up in a bow before the blow, one after another along it, going over and coming apart
  tiger_rend    three claws dragged through the ground: slabs of it start up along each, their edges white
  ember_fan     two wings of flame thrown open, feather by feather
  jade_bite     two rows of the serpent's fangs, shut on what stands between them
  black_shatter the air struck like glass: splinters of it start out from one upright crack
"""
import math
import numpy as np
import spectacle3d as S
from spectacle3d import T, bone, box, chain, model, up, yaw, roll, pitch, D
from beastfx3d import SEA, TIGER, FIRE, about, UP
from colossus3d import V_, ease
from domain3d import BK
HM = S.HM; X = V_(1, 0, 0); A = lambda *v: np.array(v, float)

@model("azure_break", 1.15, SEA, lit=("foam", "bolt", "pale"))
def azure_break():
    mo = {}; r = np.random.default_rng(7); bone("root", None, (0, 0, 0)); N = 11
    for k in range(N):
        f = (k - 5) / 5; a = f * 66; u = V_(math.sin(math.radians(a)), 0, -math.cos(math.radians(a))); s = V_(-u[2], 0, u[0]); c = u * 30 - UP * 5; g = 1.28 - 0.62 * abs(f + 0.12) + r.uniform(-0.06, 0.06); b = bone(f"b{k}", "root", c); t0 = 0.02 + 0.022 * k
        W = A(15, 14.6, 13.6, 12, 9.6, 6.6, 3.4) * g; H = A(9.5, 8, 6.4, 5, 3.8, 2.8, 1.8) * g; L = A(9.5, 9.5, 9, 8.2, 7.2, 6.2, 5.2) * g; d = UP - u * 0.28
        chain(b, c, d, s, W, H, L, 0, 17, ("abyss", "deep", "deep", "blue", "blue", "blue", "pale"))
        for q, (w, m) in enumerate(((0.24, ("ink", "ink", "abyss", "deep", "pale", "foam", "foam")), (0.16, ("blue", "blue", "pale", "pale", "foam", "foam", "foam")))): chain(b, c + s * W[0] * (-0.26 + 0.5 * q), d, s, W * w, H + 2.0 * g, L * 1.03, 0, 17, m)
        for q in ((-1, 1) if k % 2 else (0,)):                                         # the claws of foam along its lip
            p = c + (d / np.linalg.norm(d)) * 40 * g + u * 11 * g + s * q * 4.6 * g; chain(b, p, u + UP * 0.2 + s * q * 0.5, s, A(3.2, 2.8, 2.0, 1.0) * g, A(2.6, 2.2, 1.6, 0.9) * g, A(4.8, 4.6, 4.2, 3.8) * g, 0, 26, "foam")
        mo[b] = {"position": [f"{-u[0] * 16:.1f} * {ease(t0, 0.9)}", f"-{62 * g:.0f} * (1 - {up(t0, t0 + 0.20, 0.10)}) - 26 * {ease(0.62, 1.1)}", f"{u[2] * 16:.1f} * {ease(t0, 0.9)}"], "rotation": [f"{-u[2] * 30:.1f} * {ease(0.30, 0.85)}", 0, f"{u[0] * 30:.1f} * {ease(0.30, 0.85)}"]}
    for k in range(26):
        a = r.uniform(-62, 62); u = V_(math.sin(math.radians(a)), 0, -math.cos(math.radians(a))); p = u * r.uniform(26, 34) + UP * r.uniform(8, 34); b = bone(f"s{k}", "root", p); e = r.uniform(1.4, 3.0); F = yaw(r.uniform(0, 90)) @ pitch(r.uniform(0, 90)); box(b, p, (e, e * 0.8, e * 1.5), F, "foam" if k % 3 else "pale"); q = f"math.max(0, {T} - 0.16)"; v = u * r.uniform(18, 52); mo[b] = {"scale": f"({T} > 0.16 ? 1 : 0.001)", "position": [f"{-v[0]:.0f} * {q}", f"{r.uniform(20, 62):.0f} * {q} - 90 * {q} * {q}", f"{v[2]:.0f} * {q}"], "rotation": [f"{r.uniform(-300, 300):.0f} * {q}", 0, 0]}
    return mo

@model("tiger_rend", 1.15, TIGER, lit=("glow", "white", "gold"))
def tiger_rend():
    mo = {}; r = np.random.default_rng(4); bone("root", None, (0, 0, 0))
    # three claws of a paw too great to see, up out of the ground at the near end and dragged on through it: smooth, hooked, each one long curve
    for row in range(3):
        g = (0.98, 1.22, 0.90)[row]; x = (row - 1) * 21; z = (4, -4, 6)[row]; p = V_(x, -10, z); b = bone(f"c{row}", "root", p); d = V_((row - 1) * 0.10, 1, 0.55); w = V_(0, 0, 1)
        W = A(15, 14.8, 14.2, 13.2, 11.8, 10.0, 8.0, 5.8, 3.6, 1.7) * g; L = A(8, 8, 8, 7.8, 7.4, 6.9, 6.3, 5.6, 4.9, 4.2) * g
        chain(b, p, d, w, W, W * 0.50, L, -11, 0, ("steel", "pale", "white", "white", "white", "white", "white", "white", "white", "glow"))
        chain(b, p, d, w, W * 0.66, W * 0.50 + 1.8 * g, L, -11, 0, ("rock", "steel", "steel", "pale", "pale", "white", "white", "white", "glow", "glow")); chain(b, p, d, w, W[:7] * 0.15, W[:7] * 0.50 + 3.0 * g, L[:7], -11, 0, ("ink", "ink", "rock", "steel", "steel", "pale", "white"))
        for q in range(2): chain(b, p, d, w, W[:2] * (1.24 - 0.10 * q), W[:2] * 0.50 * (1.5 - 0.1 * q), A(9 + 4 * q, 3.2) * g, 0, 0, ("ink", "ink") if q == 0 else ("gold", "glow"))
        t0 = 0.01 + 0.03 * row; mo[b] = {"position": [0, f"-{74 * g:.0f} * (1 - {up(t0, t0 + 0.15, 0.06)}) - {52 * g:.0f} * {ease(0.52, 0.98)}", f"-34 * {ease(t0 + 0.04, 0.44)} - 10 * {ease(0.44, 0.98)}"], "rotation": [f"-26 * (1 - {up(t0, t0 + 0.2)}) + 34 * {ease(t0 + 0.10, 0.5)}", 0, 0]}
        for k in range(9):                                           # and the lips of what each has torn, plates of ground folded up along it
            sd = 1 if k % 2 else -1; zz = z - 6 - 5.6 * k; e = r.uniform(0.75, 1.25) * g; q = V_(x + sd * 8 * g, -3, zz); c = bone(f"g{row}_{k}", "root", q); dd = UP * 0.75 + X * sd * 0.9; chain(c, q, dd, V_(0, 0, 1), A(9, 8, 5) * e, A(3.2, 2.6, 1.6) * e, A(4.6, 4.6, 4) * e, r.uniform(-6, 6), 0, ("ink", "rock", "steel")); t1 = t0 + 0.05 + 0.03 * k; mo[c] = {"position": [0, f"-16 * (1 - {up(t1, t1 + 0.12, 0.2)}) - 12 * {ease(0.75, 1.12)}", 0]}
    for k in range(26):
        sd = 1 if k % 2 else -1; p = V_(r.uniform(2, 26) * sd, 3, r.uniform(-56, -4)); b = bone(f"s{k}", "root", p); e = r.uniform(1.6, 3.8); chain(b, p, V_(sd, 0.5, -0.4), UP, (e, e * 0.75, e * 0.35), (e * 0.7, e * 0.5, e * 0.3), (e, e * 0.8, e * 0.7), 8, 8, ("rock", "steel", "white") if k % 3 else ("gold", "glow", "white")); q = f"math.max(0, {T} - {0.05 + 0.008 * k:.2f})"; mo[b] = {"scale": f"({T} > {0.05 + 0.008 * k:.2f} ? 1 : 0.001)", "position": [f"{-sd * r.uniform(18, 62):.0f} * {q}", f"{r.uniform(50, 105):.0f} * {q} - 130 * {q} * {q}", f"{r.uniform(-60, -10):.0f} * {q}"], "rotation": [f"{r.uniform(-500, 500):.0f} * {q}", 0, f"{r.uniform(-400, 400):.0f} * {q}"]}
    return mo

@model("ember_fan", 1.1, FIRE, lit=("hot", "gold", "orange", "red"))
def ember_fan():
    mo = {}; r = np.random.default_rng(2); bone("root", None, (0, 0, 0))
    # a wing, not a fan: long pinions of flame laid back along one another, each its own length, hooked at the tip; gaps between them, dark at the quill
    for sd in (1, -1):
        for k, (g, a, back) in enumerate(((0.62, 8, -0.95), (0.86, 24, -0.62), (1.18, 38, -0.30), (0.96, 55, 0.02), (1.28, 66, 0.26))):
            a = math.radians(a + r.uniform(-4, 4)); p = V_(sd * (4 + 1.4 * k), 5 + 2.4 * k, -6 + 2.2 * k); b = bone(f"f{sd}_{k}", "root", p); d = V_(sd * math.cos(a), math.sin(a), back); w = D.unit(V_(sd * math.sin(a) * -1, math.cos(a), 0.25))
            W = A(2.4, 4.6, 6.6, 7.0, 6.0, 4.4, 2.9, 1.5) * g; H = A(2.6, 2.6, 2.4, 2.1, 1.8, 1.5, 1.2, 0.8) * g; L = A(6, 7, 7.6, 7.8, 7.4, 6.8, 6.2, 5.6) * g
            chain(b, p, d, w, W, H, L, -5.5, -4, ("char", "char", "red", "red", "red", "orange", "orange", "gold")); chain(b, p - w * W[3] * 0.30, d, w, W * 0.42, H * 1.5, L, -5.5, -4, ("red", "red", "orange", "orange", "orange", "gold", "gold", "hot")); chain(b, p, d, w, W * 0.13, H * 1.9, L, -5.5, -4, ("red", "orange", "gold", "gold", "hot", "hot", "hot", "hot"))
            for q in range(3):                                       # barbs come loose along its trailing edge
                c = p + D.unit(d) * L[:3 + q].sum() * 0.8 + w * (W[3] * 0.4 + 2.2 * g * q); chain(b, c, d + w * 0.75, w, A(2.8, 2.2, 1.1) * g, A(1.4, 1.2, 0.7) * g, A(5.2, 5, 4.6) * g, 12, 0, ("red", "orange", "gold"))
            t0 = 0.01 + 0.016 * k; op = up(t0, t0 + 0.20, 0.14); mo[b] = {"rotation": [f"-24 * (1 - {op}) + 12 * {ease(0.35, 1.0)}", f"{-sd * 66} * (1 - {op})", f"{sd * (14 + 8 * k)} * (1 - {op}) + {sd * 5} * {ease(0.25, 1.0)}"], "scale": f"math.max(0.001, {up(t0, t0 + 0.12, 0.08)})", "position": [0, f"{5 + k} * {ease(0.3, 1.0)}", f"-16 * {ease(0.05, 0.9)}"]}
    for k in range(22):
        sd = 1 if k % 2 else -1; p = V_(sd * r.uniform(8, 42), r.uniform(8, 44), r.uniform(-20, 4)); b = bone(f"s{k}", "root", p); e = r.uniform(1.2, 2.8); chain(b, p, V_(sd * 0.5, 1, -0.3), X, (e, e * 1.2, e * 0.6), (0.9, 0.8, 0.6), (e * 1.5, e * 1.7, e * 1.5), 16, 10, ("red", "orange", "hot")); q = f"math.max(0, {T} - 0.16)"; mo[b] = {"scale": f"({T} > 0.16 ? 1 : 0.001)", "position": [f"{-sd * r.uniform(8, 40):.0f} * {q}", f"{r.uniform(14, 46):.0f} * {q}", f"{r.uniform(-60, -10):.0f} * {q}"], "rotation": [f"{r.uniform(-260, 260):.0f} * {q}", f"{r.uniform(-260, 260):.0f} * {q}", 0]}
    return mo

@model("jade_bite", 1.15, HM, lit=("jade", "pale", "eye"))
def jade_bite():
    mo = {}; r = np.random.default_rng(9); bone("root", None, (0, 0, 0))
    for sd in (1, -1):
        jaw = bone(f"jaw{sd}", "root", V_(sd * 25, -2, -26)); mo[jaw] = {"rotation": [0, 0, f"{sd * 40} * (1 - {ease(0.13, 0.27)}) - {sd * 30} * {ease(0.15, 0.29)} + {sd * 4} * math.sin(180 * {ease(0.27, 0.42)})"], "position": [0, f"-46 * (1 - {up(0.0, 0.14)}) - 24 * {ease(0.70, 1.12)}", 0]}
        for k in range(7):
            f = (k - 3) / 3; z = -26 + 25 * f; g = (0.62, 0.9, 1.2, 0.78, 1.28, 0.95, 0.66)[k]; p = V_(sd * (25 - 9 * abs(f) ** 2), -4, z + (3 if sd > 0 else -3)); d = V_(sd * 0.5, 1, -0.10 * f); w = V_(0, 0, 1)
            W = A(8.6, 8.2, 7.4, 6.2, 4.7, 3.1, 1.5) * g; H = W * 0.9; L = A(7.2, 7.2, 7, 6.6, 6, 5.4, 4.8) * g; bd = -9.5 * sd
            for w_, h_, m in ((1, 1, ("ink", "scute", "moss", "jade", "pale", "pale", "pale")), (0.60, 1.16, ("ink", "ink", "scute", "moss", "jade", "pale", "pale")), (0.24, 1.32, ("scute", "moss", "jade", "jade", "pale", "pale", "pale"))): chain(jaw, p, d, w, W * w_, H * h_, L, 0, bd, m)
            box(jaw, p + UP * 1.5, A(16, 9, 11) * g, yaw(r.uniform(-20, 20)), "ink"); box(jaw, p + UP * 4.5 * g, A(12.6, 4, 12.4) * g, yaw(r.uniform(-20, 20)), "scute"); box(jaw, p + UP * 6.6 * g, A(11.4, 1.6, 11.4) * g, yaw(r.uniform(-20, 20)), "jade")
    for k in range(24):
        a = k * 15 + r.uniform(-6, 6); u, t = about(a); p = V_(0, 16, -26) + u * 4; b = bone(f"s{k}", "root", p); e = r.uniform(1.8, 4.2); chain(b, p, u + UP * 0.3, t, (e, e * 0.8, e * 0.3), (e * 0.6, e * 0.5, e * 0.3), (e, e, e * 0.9), 0, 0, ("scute", "jade", "pale")); q = f"math.max(0, {T} - 0.26)"; v = u * r.uniform(40, 90); mo[b] = {"scale": f"({T} > 0.26 ? 1 : 0.001)", "position": [f"{-v[0]:.0f} * {q}", f"{r.uniform(10, 60):.0f} * {q} - 100 * {q} * {q}", f"{v[2]:.0f} * {q}"], "rotation": [f"{r.uniform(-400, 400):.0f} * {q}", 0, f"{r.uniform(-400, 400):.0f} * {q}"]}
    return mo

@model("black_shatter", 1.05, BK, lit=("violet", "glow", "white", "dye"))
def black_shatter():
    mo = {}; r = np.random.default_rng(21); C = V_(0, 20, -20); bone("root", None, (0, 0, 0))
    b = bone("line", "root", C); P = [V_(r.uniform(-2.6, 2.6), y, -20 + r.uniform(-1.5, 1.5)) for y in np.linspace(-2, 46, 9)]
    for p, q in zip(P, P[1:]):
        e = q - p; F = D.frame_of(e, (0, 0, 1)); l = np.linalg.norm(e) * 1.12; c = (p + q) / 2; wd = 1 - abs(c[1] - 22) / 34; box(b, c, (1.2, 1.2, l), F, "white"); box(b, c, (4.4 * wd, 1.0, l), F, "glow"); box(b, c, (1.0, 4.4 * wd, l), F, "glow"); box(b, c, (7.6 * wd, 0.7, l), F, "violet"); box(b, c, (0.7, 7.6 * wd, l), F, "violet")
    mo[b] = {"scale": [f"math.max(0.001, 1.5 - 0.5 * {up(0, 0.1)} - {ease(0.5, 0.95)} * 0.4)", f"math.max(0.001, {up(0, 0.05)})", f"math.max(0.001, 1.5 - 0.5 * {up(0, 0.1)})"]}
    for k in range(34):                                              # splinters: long, flat, each a sliver of glass with its light down one edge
        a = math.radians(r.uniform(-168, 168) + 90 * 0); el = math.radians(r.uniform(-34, 52)); o = V_(math.sin(a) * math.cos(el), math.sin(el), math.cos(a) * math.cos(el)); o = o * [1.15, 1, 0.8]; o /= np.linalg.norm(o); y = 20 + r.uniform(-15, 17); p = V_(0, y, -20) + o * r.uniform(2, 5); g = r.uniform(0.7, 1.45) * (1.3 if k % 5 == 0 else 1); w = D.unit(np.cross(o, r.normal(size=3))); b = bone(f"s{k}", "root", p); sk = r.uniform(-7, 7)
        W = A(2.6, 6.4, 7.4, 5.4, 2.6) * g; H = A(1.6, 1.8, 1.6, 1.3, 0.9) * g; L = A(4.4, 5.6, 6.4, 6.4, 5.8) * g
        chain(b, p, o, w, W, H, L, sk, 0, ("jet", "ink", "jet", "coal", "steel")); chain(b, p + w * 0.8 * g, o, w, W * 0.5, H * 1.25, L, sk, 0, ("ink", "jet", "coal", "steel", "lip")); chain(b, p - w * 1.6 * g, o, w, A(0.9, 0.9, 0.8, 0.8, 0.7), H * 1.5, L * 1.03, sk, 0, ("violet", "violet", "glow", "glow", "white"))
        t0 = 0.02 + 0.003 * k; q = f"math.max(0, {T} - {t0:.3f})"; v = o * r.uniform(14, 40); w3 = r.uniform(-130, 130, 3); mo[b] = {"scale": f"math.max(0.001, {up(t0, t0 + 0.09, 0.10)})", "position": [f"{-v[0]:.0f} * {q}", f"{v[1]:.0f} * {q} - 26 * {q} * {q}", f"{v[2]:.0f} * {q}"], "rotation": [f"{c:.0f} * {q} * {q}" for c in w3]}
    return mo

BLOWS = {"azure_break": ("Breakers", "청룡의 물마루"), "tiger_rend": ("Rent Ground", "백호의 할퀸 땅"), "ember_fan": ("Wings of Flame", "주작의 불깃"), "jade_bite": ("Jade Fangs", "현무의 독니"), "black_shatter": ("Shattered Air", "깨진 허공")}
VIEW = {"azure_break": (150, 14, 3.4, 18), "tiger_rend": (150, 18, 3.4, 14), "ember_fan": (165, 10, 3.6, 22), "jade_bite": (150, 16, 3.4, 18), "black_shatter": (150, 8, 3.6, 22)}
