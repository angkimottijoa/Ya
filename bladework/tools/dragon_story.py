"""A storyboard of the Tide Spear's art, Dragon Tide, drawn offline: the same positions and timings as
BP/scripts/elements.js (waterDragon), with the dragon's model posed as its animation poses it.

    python3 tools/dragon_story.py out.png [stored currents 0..6]
"""
import math, os, sys
import numpy as np
from PIL import Image
import dragon3d as D

SEG_B, COIL, GATHER, TURN, UNWIND, RUN = 9 / 16, 10, 10, 12, 8, 44
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
F, SIDE, UP = np.array([0, 0, -1.0]), np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
FLAT = {"skin": (214, 170, 138), "shirt": (64, 128, 116), "legs": (46, 48, 84), "spear": (190, 196, 206), "ground": (24, 28, 42), "line": (36, 42, 62), "tip": (120, 220, 255)}

def story_texture():
    tex, _, _ = D.build(); A = np.asarray(tex); T = np.zeros((768, 512, 4), np.uint8); T[:512] = A
    st = np.asarray(Image.open(os.path.join(ROOT, "RP", "textures", "particle", "bw_el_stroke_tide.png")).convert("RGBA").resize((7 * 96, 96), Image.NEAREST)); T[512:608, 0:96] = st[:, 192:288]
    for i, c in enumerate(FLAT.values()): T[512:544, 256 + i * 32:288 + i * 32] = (*c, 255)
    su = np.asarray(D.rope_sheet()); T[544:592, 256:336] = su[:, 160:240]
    return T
def flat(name): i = list(FLAT).index(name); return (256 + i * 32 + 4, 516, 256 + i * 32 + 28, 540)

class Scene:
    def __init__(s): s.V, s.UV, s.Q = [], [], []
    def quad(s, corners, uv):
        u0, v0, u1, v1 = uv; i = sum(len(v) for v in s.V); s.V.append(np.asarray(corners, float)); s.UV.append(np.array([[u0, v0], [u1, v0], [u1, v1], [u0, v1]], float)); s.Q.append([[i, i + 1, i + 2, i + 3]])
    def box(s, lo, hi, name):
        (x0, y0, z0), (x1, y1, z1) = lo, hi; uv = flat(name)
        for c in ([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], [(x1, y1, z1), (x0, y1, z1), (x0, y0, z1), (x1, y0, z1)], [(x1, y1, z0), (x1, y1, z1), (x1, y0, z1), (x1, y0, z0)],
                  [(x0, y1, z1), (x0, y1, z0), (x0, y0, z0), (x0, y0, z1)], [(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)]): s.quad(c, uv)
    def mesh(s, V, UV, Q):
        i = sum(len(v) for v in s.V); s.V.append(V); s.UV.append(UV); s.Q.append(Q + i)
    def arrays(s): return np.concatenate(s.V), np.concatenate(s.UV), np.concatenate(s.Q)

def lean(k, t):
    a = k * 2.4 + t * 0.06; tilt = 0.4 + (k % 3) * 0.32; return np.array([math.sin(a) * math.sin(tilt), math.cos(tilt), math.cos(a) * math.sin(tilt)])
def stroke(sc, centre, n, radius, rot):
    n = n / np.linalg.norm(n); a1 = np.cross(n, [0.3, 0.1, 0.95]); a1 /= np.linalg.norm(a1); a2 = np.cross(n, a1); r = math.radians(rot)
    b1, b2 = a1 * math.cos(r) + a2 * math.sin(r), a2 * math.cos(r) - a1 * math.sin(r)
    sc.quad([centre + (-b1 + b2) * radius, centre + (b1 + b2) * radius, centre + (b1 - b2) * radius, centre + (-b1 - b2) * radius], (0.5, 512.5, 95.5, 607.5))

def frame(tick, stored, T, view):
    size = 0.5 + 0.35 * stored / 6; r = SEG_B * size / math.radians(COIL); off = 1.3 + 0.9 * size; sc = Scene()
    adv = 0 if tick < 10 else 3.0 * min(1, (tick - 10) / 5) ** 0.7 + min(5, max(0, tick - 20)) * 0.45; C = F * adv
    for gx in range(-9, 10): sc.quad([(gx - .03, 0, -16), (gx + .03, 0, -16), (gx + .03, 0, 8), (gx - .03, 0, 8)], flat("line"))
    for gz in range(-16, 9): sc.quad([(-9, 0, gz - .03), (9, 0, gz - .03), (9, 0, gz + .03), (-9, 0, gz + .03)], flat("line"))
    x, z = C[0], C[2]                                                                   # the wielder, as a lay figure with a spear
    sc.box((x - .25, 0, z - .13), (x - .02, .75, z + .13), "legs"); sc.box((x + .02, 0, z - .13), (x + .25, .75, z + .13), "legs"); sc.box((x - .27, .75, z - .14), (x + .27, 1.45, z + .14), "shirt")
    sc.box((x - .22, 1.45, z - .22), (x + .22, 1.9, z + .22), "skin"); sc.box((x + .3, 1.05, z - 1.9), (x + .37, 1.12, z + .7), "spear"); sc.box((x + .27, 1.02, z - 2.3), (x + .4, 1.15, z - 1.9), "tip")
    rings = stored + 3; RING_Y = 0.6
    def on_ring(deg):
        a = math.radians(deg); return C + (F * math.cos(a) + SIDE * math.sin(a)) * r + UP * RING_Y, F * math.sin(a) - SIDE * math.cos(a)
    def stream(a0, a1, n=0, thick=1.0):
        for deg in np.arange(a0, a1 + 1, 20):
            a = math.radians(deg); rr = r * (1 + 0.1 * math.sin(2 * a + n * 0.9)); p = C + (F * math.cos(a) + SIDE * math.sin(a)) * rr + UP * (RING_Y + 0.16 * math.sin(3 * a - n * 0.8)); d = F * math.sin(a) - SIDE * math.cos(a)
            taper = 0.5 if deg > a1 - 20 else 0.78 if deg > a1 - 40 else 1; L = (1.3 + 1.5 * size) * thick * taper * (1 + 0.15 * math.sin(2 * a + n))
            sc.quad([p - d * L / 2 + UP * 0.3 * L, p + d * L / 2 + UP * 0.3 * L, p + d * L / 2 - UP * 0.3 * L, p - d * L / 2 - UP * 0.3 * L], (256.5, 544.5, 335.5, 591.5))
            n2 = np.cross(d, UP); sc.quad([p - d * L / 2 + n2 * 0.3 * L, p + d * L / 2 + n2 * 0.3 * L, p + d * L / 2 - n2 * 0.3 * L, p - d * L / 2 - n2 * 0.3 * L], (256.5, 544.5, 335.5, 591.5))
    if tick < 0:                                                                        # before the art: the stored currents, turning
        for k in range(stored): stroke(sc, C + UP * (0.6 + k * 0.26), lean(k, tick * 7), 1.2 + (k % 3) * 0.25, k * 61)
    else:
        for n in range(max(0, tick - 3), min(tick, GATHER)):                             # strokes drawn in the last few ticks are still there
            e = min(1, ((n + 1) / GATHER) ** 1.3); laid = rings * n // (GATHER - 1); lead = min(340, n * 38)
            for k in range(laid, rings):
                tl = lean(k, n * 3); nn = np.array([tl[0] * (1 - e), tl[1] + (1 - tl[1]) * e, tl[2] * (1 - e)])
                stroke(sc, C + UP * ((0.45 + k / rings * 1.3) * (1 - e) + RING_Y * e), nn, 1.5 + (r - 1.5) * e * 0.8, k * 360 / rings - n * 45 + (tick - n) * 9.5)
            if n >= 1 and n >= tick - 2: stroke(sc, C + UP * RING_Y, UP, r * 1.05, -lead - 30 + (tick - n) * 9.5)
        if 1 <= tick <= GATHER: n = tick - 1; stream(0, min(340, n * 38), n, 0.45 + 0.55 * n / (GATHER - 1))
    if tick >= GATHER:
        life = (tick - GATHER) / 20 + 0.02; k = tick - GATHER
        if tick <= GATHER + TURN:
            deg = 90 + (TURN - k) * 250 / TURN; p, d = on_ring(deg); coil = COIL; grown = max(0, min(30, (25 * k / 20 - 1.5) / 0.3)) * COIL
            if grown < 300: stream(deg + grown + 20, deg + 340, GATHER + k)
        elif tick <= GATHER + TURN + UNWIND:
            u = (1 - math.cos(math.pi * (tick - GATHER - TURN) / UNWIND)) / 2; p = C + F * 0.9 * u + SIDE * (r + (off - r) * u) + UP * (RING_Y + 0.35 * u); d = F; coil = COIL * (1 - u)
        else:
            k = min(RUN, tick - GATHER - TURN - UNWIND); lead = 0.9 + 14 * (k / RUN) ** 1.3
            p = C + F * lead + SIDE * (off + math.sin(k * 0.6) * 0.3) + UP * (1.25 + math.sin(k * 0.7) * 0.4); d = F; coil = 0
            for k2 in range(max(1, k - 5), k + 1):                                    # the cuts of water thrown off beside it
                lat = (0.5 if k2 % 4 == 1 else 1.7) * off; back = 1.5 + (k2 % 3) * 1.6 + 2 * size; out_ = -0.35 if k2 % 4 == 1 else 0.35
                lead2 = 0.9 + 14 * (k2 / RUN) ** 1.3; base = C + F * lead2 + SIDE * off
                stroke(sc, np.array([base[0], 0.5, base[2]]) - F * back + SIDE * (lat - off), SIDE * out_ - F * 0.35 + UP * 0.87, 1.2 + (k2 % 3) * 0.4 + 0.6 * size, k2 * 70 + (k - k2) * 9.5)
        V, UV, Q = D.posed(D.swim(tick / 20, coil, life)); a = math.atan2(-d[0], -d[2]); Ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        sc.mesh(p + (V / 16 * size) @ Ry.T, UV, Q)
    V, UV, Q = sc.arrays(); yaw, pitch, scale, wh, look = view
    return D.render(V, UV, Q, T, yaw, pitch, scale, wh, C * 0.7 + look)

def storyboard(path, stored=4):
    T = story_texture(); ticks = (-1, 4, 7, 10, 14, 20, 26, 36, 50, 70); W, H = 600, 470
    out = Image.new("RGB", (W * 5, H * 2), (10, 16, 36))
    for i, t in enumerate(ticks): out.paste(frame(t, stored, T, (205, 30, 62 if t < 16 else 34, (W, H), np.array([0.3, 1.0, -0.6]) if t < 16 else np.array([1.2, 1.0, -1.5 - (t - 16) * 0.12]))), ((i % 5) * W, (i // 5) * H))
    out.save(path)
    top = Image.new("RGB", (W * 5, H), (10, 16, 36))                                    # the same, from straight above
    for i, t in enumerate((4, 8, 12, 18, 34)): top.paste(frame(t, stored, T, (180, 89, 50 if t < 16 else 30, (W, H), np.array([0.4, 1.0, -1.2]) if t < 12 else np.array([1.0, 1.0, 1.0]))), (i * W, 0))
    top.save(path.replace(".png", "_top.png"))

if __name__ == "__main__":
    storyboard(sys.argv[1] if len(sys.argv) > 1 else "dragon_story.png", int(sys.argv[2]) if len(sys.argv) > 2 else 4)
