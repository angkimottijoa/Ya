"""The White Tiger's axe, as great as a gatepost: the axe its bearer carries (백호의 도끼, the picture Line Age drew of it) worked up in the round.
Everything the picture has is here: the black crescent with its pale edge, gold run through it like lightning, spurs standing out past it; the three black
horns behind with their white tips; the white cross of claws between them; the wild white ruff under the head; the thin dark haft, bound; the furred butt with its fang.
It is modelled as it falls: head down, haft to the sky, the fang of it going into the ground at the origin. (Registered with the rest by spectacle3d.)
"""
import math
import numpy as np
import spectacle3d as S
from spectacle3d import T, bone, box, chain, frame_of, gem, model, pitch, roll, up, yaw, D

MATS = {"ink": ((6, 7, 14), (12, 13, 24), (19, 21, 36), (30, 33, 52), (48, 53, 78)), "coal": ((22, 24, 38), (34, 37, 54), (48, 52, 72), (68, 73, 96), (98, 104, 130)),
        "steel": ((92, 102, 130), (124, 136, 164), (160, 172, 198), (198, 208, 226), (234, 240, 250)), "bone": ((176, 180, 200), (206, 210, 224), (230, 232, 240), (246, 247, 250), (255, 255, 255)),
        "fur": ((168, 176, 202), (204, 210, 228), (232, 236, 246), (248, 249, 253), (255, 255, 255)), "shade": ((112, 120, 152), (140, 148, 178), (168, 176, 202), (194, 201, 221), (220, 225, 238)),
        "gold": ((142, 84, 18), (182, 114, 28), (220, 152, 44), (246, 194, 82), (255, 230, 150)), "glow": ((255, 190, 70), (255, 210, 104), (255, 228, 148), (255, 242, 196), (255, 253, 238)),
        "haft": ((30, 30, 42), (42, 42, 56), (58, 58, 74), (78, 78, 96), (108, 108, 128)), "eye": ((255, 170, 30), (255, 190, 50), (255, 210, 80), (255, 232, 140), (255, 250, 220))}
Z = np.array([0.0, 0, 1])
def flat_(d): d = D.unit(np.asarray(d, float)); x = D.unit(Z - (Z @ d) * d); return np.stack([x, d, np.cross(x, d)], axis=1)      # (a frame lying in the plane of the axe: x through it, y along d)
P3 = lambda x, y, z=0.0: np.array([x, y, z], float)

HIT = 0.6
@model("tiger_axe", 2.45, MATS, lit=("glow", "gold", "bone", "fur", "eye"))
def tiger_axe():
    mo = {}; bone("root", None, (0, 0, 0)); A = bone("axe", "root", (0, 0, 0)); rnd = np.random.default_rng(12); H = P3(0, 40)
    # ---- the great crescent: slab by slab about its heart, black within, a gold line, the ground steel, the white edge of it, scalloped as if bitten
    C = P3(7, 40); N = 30
    for k in range(N):
        u = (k + 0.5) / N; a = -98 + 190 * u; r = math.radians(a); e = abs(2 * u - 1); d = P3(math.cos(r), math.sin(r) * 1.12); dl = np.linalg.norm(d); d = d / dl
        R0 = (10 + 17 * e ** 1.7) * dl; R1 = (37 + 14 * e ** 4 - 2.6 * abs(math.sin(u * math.pi * 5))) * dl; th = 8.4 * (1 - 0.62 * e ** 1.6); F = flat_(d); arc = 2 * math.pi * 190 / 360 / N * 1.14
        for f0, f1, t, m in ((0, 0.40, 1.0, "ink"), (0.36, 0.60, 0.82, "coal" if k % 5 else "ink"), (0.57, 0.80, 0.56, "steel"), (0.77, 1.0, 0.26, "bone")):
            a0, a1 = R0 + (R1 - R0) * f0, R0 + (R1 - R0) * f1; box(A, C + d * (a0 + a1) / 2, (th * t, a1 - a0, arc * (a0 + a1) / 2), F, m)
        g = R0 + (R1 - R0) * 0.585; box(A, C + d * g, (th * 0.86, 1.3, arc * g), F, "gold")                      # (the line of gold between black and steel)
        if k % 3 == 1: q = R0 + (R1 - R0) * 0.7; box(A, C + d * q, (th * 0.62, (R1 - R0) * 0.3, 1.5), F @ pitch(18), "ink")      # (the tiger's stripes, let into the steel)
    # gold run through the black of it like lightning, on both faces, its joints alight
    for sg in (1, -1):
        bolt = [(12, 41), (19, 47), (22, 42), (28, 55), (25, 58), (32, 70)]; bolt2 = [(19, 40), (25, 35), (23, 30), (31, 21), (29, 15)]; bolt3 = [(22, 42), (29, 43), (31, 39)]
        for B in (bolt, bolt2, bolt3):
            for i in range(len(B) - 1):
                p, q = P3(*B[i], sg * 4.4), P3(*B[i + 1], sg * (4.4 - 1.5 * (i + 1) / len(B))); d = q - p; box(A, (p + q) / 2, (1.2, np.linalg.norm(d) * 1.06, 1.5), flat_(d), "gold"); box(A, (p + q) / 2 + Z * sg * 0.5, (1.2, np.linalg.norm(d) * 0.8, 0.6), flat_(d), "glow")
        box(A, P3(22, 42, sg * 4.5), (4.6, 4.6, 2.6), roll(45), "gold"); box(A, P3(22, 42, sg * 5.3), (2.8, 2.8, 2.2), roll(45), "glow")
    # its horns, drawn on past the blade, and the spurs that stand out of the edge
    for y, s in ((79, 1), (4, -1)): chain(A, P3(9 if s > 0 else 6, y - 2 * s), P3(-1, 0.42 * s), P3(0, s), (7.4, 6, 4.6, 3.2, 1.6), (4.6, 3.8, 3, 2.2, 1.2), (7, 6.5, 6, 5.5, 5), 16, 0, ("ink", "coal", "steel", "bone", "bone"))
    for a, ln in ((52, 15), (8, 19), (-14, 12), (-56, 14)): r = math.radians(a); d = P3(math.cos(r), math.sin(r)); chain(A, C + d * 33, d, P3(-d[1], d[0]), (6, 4.8, 3.2, 1.4), (3.6, 3, 2.2, 1.2), (ln * 0.34, ln * 0.32, ln * 0.3, ln * 0.26), 9 * (1 if a > 0 else -1), 0, ("ink", "ink", "coal", "bone"))
    # ---- behind: three horns, hooked, black with white points, and white fur at their roots
    for x, y, d, ln, c in ((-11, 50, (-0.75, 0.75), 42, 13), (-13, 41, (-1, 0.12), 38, 12), (-11, 31, (-0.8, -0.62), 34, 11)):
        W = np.array([11, 10, 8.8, 7.2, 5.4, 3.6, 1.6]); L = np.array([0.2, 0.2, 0.19, 0.17, 0.15, 0.13, 0.11]) * ln * 1.18; chain(A, P3(x, y), P3(*d), P3(0, 1 if y > 35 else -1), W, W * 0.72, L, c, 0, ("ink", "ink", "coal", "steel", "bone", "bone", "bone")); chain(A, P3(x, y), P3(*d), P3(0, 1 if y > 35 else -1), W * 0.34, W * 0.72 + 1.2, L[:4], c, 0, ("gold", "gold", "gold", "glow"))
        n = P3(-d[1], d[0]); [chain(A, P3(x, y) + D.unit(P3(*d)) * (6 + 5 * j) + n * s * 4 + Z * z, P3(*d) + n * s * 0.8 + Z * z * 0.05, n * s, (4.2, 3.4, 2.2, 1), (3, 2.4, 1.6, 0.8), (4.4, 4, 3.4, 2.8), -12, 0, ("shade", "fur", "fur", "bone")) for j, (s, z) in enumerate(((1, 1.6), (-1, -1.6), (1, -1.4)))]
    # ---- the fang it falls on: a long blade of bone out of a black jaw, and a talon to either side
    for k, (y, w, t, m) in enumerate(((22, 13, 9, "ink"), (17, 11.6, 8, "ink"), (12.4, 10.6, 7, "steel"), (7.6, 9.4, 6, "bone"), (2.8, 7.8, 5, "bone"), (-2, 6, 4, "bone"), (-6.6, 4, 2.8, "bone"), (-10.6, 2, 1.6, "bone"))): box(A, P3(0, y), (w * 0.76, 5.6, t * 0.76), yaw(45), m); (1 < k < 7) and box(A, P3(0, y), (1.6, 5.4, t * 1.18), yaw(0), "gold")
    for s in (1, -1): chain(A, P3(s * 6, 20), P3(s * 0.55, -1), P3(-s, 0), (6.4, 5.6, 4.6, 3.2, 1.6), (5, 4.4, 3.6, 2.6, 1.4), (6, 5.6, 5, 4.6, 4), 13, 0, ("ink", "coal", "steel", "bone", "bone"))
    # ---- the socket; and on either face of it the white cross of the picture: four claws closed upon a stone, tufts of white behind them
    box(A, H, (25, 30, 11), np.eye(3), "ink"); box(A, H, (21, 34, 9.6), np.eye(3), "coal"); box(A, H, (20, 20, 12.4), roll(45), "ink"); [box(A, H + P3(0, y), (22, 2.2, 12), np.eye(3), "gold") for y in (-16, 16)]
    for sg in (1, -1):
        for a in (45, 135, 225, 315):
            r = math.radians(a); d = P3(math.cos(r), math.sin(r)); n = P3(-d[1], d[0]); q = H + d * 19 + Z * sg * 5
            chain(A, q, -d + Z * sg * 0.62, Z * -sg, (3.2, 4.2, 4.4, 4.0, 3.0, 1.6), (5.4, 6.4, 6.2, 5.2, 3.8, 1.8), (4.4, 4.4, 4.2, 4, 3.6, 3), 17, 0, ("ink", "shade", "fur", "bone", "bone", "bone"))      # (a claw, arched over to the stone)
            box(A, H + d * 16.4 + Z * sg * 6.4, (7.6, 2.0, 3.4), np.stack([n, d, np.cross(n, d)], axis=1), "gold")
            for m in (-1, 1): chain(A, H + d * 15 + n * m * 3.4 + Z * sg * 4.6, d + n * m * 0.75 + Z * sg * 0.12, n * m, (4.2, 3.6, 2.4, 1), (2.6, 2.2, 1.6, 0.8), (4.6, 4.2, 3.6, 3), -11, 0, ("shade", "fur", "fur", "bone"))
        for w, z, m, t in ((14, 5.8, "gold", 45), (11, 6.8, "ink", 45), (8.4, 8, "gold", 0), (7.4, 8.8, "eye", 45), (4.4, 10, "glow", 45)): box(A, H + Z * sg * z, (w, w, 2.4), roll(t), m)      # (the stone, stepped)
        for y in (-12.4, 12.4): box(A, H + P3(0, y, sg * 5.6), (3.4, 3.4, 2.4), roll(45), "gold"); box(A, H + P3(0, y, sg * 6.4), (1.9, 1.9, 2), roll(45), "glow")
        for x in (-10.4, 10.4): box(A, H + P3(x, 0, sg * 5.4), (1.5, 9, 2), np.eye(3), "gold")
    # ---- over it the collar with its stones, the wild ruff thrown up along the haft
    for y, w, m in ((58, 15, "ink"), (61, 17, "gold"), (64, 14, "ink"), (67, 12, "coal"), (70, 13.4, "gold"), (73, 9.6, "ink")): box(A, P3(0, y), (w * 0.8, 3.4, w * 0.8), yaw(45), m); box(A, P3(0, y), (w * 0.8, 3.2, w * 0.8), np.eye(3), m)
    for a in range(4): d = S.circle(90 * a + 45); box(A, P3(0, 64) + d * 7.4, (4.6, 4.6, 3), np.stack([np.cross([0, 1.0, 0], d), [0, 1, 0], d], axis=1) @ roll(45), "gold"); box(A, P3(0, 64) + d * 8.4, (2.9, 2.9, 2.4), np.stack([np.cross([0, 1.0, 0], d), [0, 1, 0], d], axis=1) @ roll(45), "glow")
    for ring, (y, n, ln, lean) in enumerate(((56, 9, 20, 1.15), (62, 9, 25, 0.75), (69, 8, 27, 0.42))):
        for k in range(n): d = S.circle(360 * (k + 0.5 * (ring % 2)) / n + rnd.uniform(-9, 9)); l_ = ln * rnd.uniform(0.75, 1.25); chain(A, P3(0, y) + d * 5.4, d * lean + [0, 1, 0], np.cross(d, [0, 1.0, 0]), (6, 5.6, 4.6, 3.2, 1.4), (3.4, 3, 2.4, 1.8, 1), np.array([0.27, 0.26, 0.24, 0.2, 0.16]) * l_, 0, 13 if k % 2 else 9, ("shade", "fur", "ink" if k % 3 == 1 else "fur", "fur", "bone"))
    # ---- the haft: dark, a little crooked, bound in black and gold; the butt of it, furred, with a fang to the sky
    bow = lambda y: P3(1.6 * math.sin((y - 74) / 13), y, 0.9 * math.sin((y - 74) / 9))
    for k in range(14): y0, y1 = 74 + 5.2 * k, 74 + 5.2 * (k + 1); d = bow(y1) - bow(y0); F = frame_of(d, (1, 0, 0)); c = (bow(y0) + bow(y1)) / 2; box(A, c, (4.6, 4.6, 5.9), F, "haft"); box(A, c, (4.4, 4.4, 5.7), F @ roll(45), "haft"); (k % 3 == 1) and [box(A, c + D.unit(d) * q, (6.4, 6.4, 1.2), F @ roll(20 * q), m) for q, m in ((-1.8, "ink"), (0, "gold"), (1.8, "ink"))]
    B = bow(147)
    for y, w, m in ((0, 9, "gold"), (3.4, 12, "ink"), (7, 14, "ink"), (10.6, 12, "coal"), (13.6, 9.6, "gold")): box(A, B + [0, y, 0], (w * 0.8, 3.9, w * 0.8), yaw(45), m); box(A, B + [0, y, 0], (w * 0.8, 3.7, w * 0.8), np.eye(3), m)
    for sg in (1, -1): box(A, B + [0, 6.8, sg * 6.4], (4.4, 4.4, 2.4), roll(45), "gold"); box(A, B + [0, 6.8, sg * 7.2], (2.7, 2.7, 2), roll(45), "glow")
    chain(A, B + [0, 13, 0], (0, 1, 0), (1, 0, 0), (6, 5.2, 4, 2.6, 1.2), (6, 5.2, 4, 2.6, 1.2), (6, 6, 5.6, 5, 4), 5, 0, ("steel", "bone", "bone", "bone", "bone"))
    for k in range(9): d = S.circle(40 * k + 12); l_ = rnd.uniform(13, 20); chain(A, B + [0, 3, 0] + d * 5, d * 0.95 + [0, -0.7 if k % 2 else 0.6, 0], np.cross(d, [0, 1.0, 0]), (5, 4.4, 3.2, 1.4), (3, 2.6, 2, 1), np.array([0.32, 0.3, 0.26, 0.22]) * l_, 0, 12 if k % 2 else -10, ("shade", "fur", "fur", "bone"))
    # ---- it stands in the sky a breath, turning once to face them, and drops; it drives in, shudders, and stands
    p = f"math.clamp(({T} - 0.3) / {HIT - 0.3}, 0, 1)"; j = f"math.clamp(({T} - {HIT}) / 0.45, 0, 1)"
    mo[A] = {"position": [0, f"{T} < {HIT} ? 190 * (1 - {p} * {p} * {p}) + 9 * math.sin(math.clamp({T} / 0.3, 0, 1) * 180) : -5 * math.sin({j} * 180) * (1 - {j})", 0],
             "rotation": [f"{T} > {HIT} ? math.sin({T} * 5200) * 2.2 * (1 - {j}) : 0", f"-200 * (1 - {up(0, 0.32)})", f"{T} > {HIT} ? 4 * {up(HIT, HIT + 0.08)} + math.cos({T} * 4600) * 1.6 * (1 - {j}) : 0"], "scale": [f"math.max(0.001, {up(0, 0.16, 0.2)})"] * 3}
    return mo
