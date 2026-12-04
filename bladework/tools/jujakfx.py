"""The Vermilion Bird's art, designed as particles and previewed offline before it goes in game.

Everything is particles - no models: the afterimage is a body of flame flecks (head, chest, arms, legs) streaming away
behind each blink and gone in under half a second; the bird is drawn by feathers of flame laid along sine curves (two
wings sweeping open, a long tail); the cuts are lines of gold fire with a vermilion glow.

This file is the design: one list of emitters over time (TIMELINE), each a kind of particle and a shape it emits in. The
preview renders them (an additive particle simulation, Minecraft-like pixel sprites) from the player's 3rd-person view.

  python3 tools/jujakfx.py previews/jujak_fx.png [gif]
"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw

RNG = np.random.default_rng(11)
TICK = 0.05

# ---- palette: white-gold heart, gold, vermilion, crimson, gone --------------------------------------------------------
FIRE = [(0.0, (255, 205, 130)), (0.07, (255, 115, 35)), (0.35, (255, 58, 16)), (0.75, (228, 38, 8)), (1.0, (200, 30, 0))]   # nothing darker than #C81E00: no smoke


def grad(stops, u):
    u = min(max(u, 0.0), 1.0)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if u <= b:
            f = (u - a) / (b - a); return tuple(ca[i] + (cb[i] - ca[i]) * f for i in range(3))
    return stops[-1][1]


# ---- particle kinds (the same numbers go to the game's particle files) ------------------------------------------------
# life (s), size (blocks), drag, gravity (+up), stretch (streak length per block/s of speed), alpha falloff power
KINDS = {
    "flick":  dict(life=(0.30, 0.48), size=(0.13, 0.20), drag=3.0, grav=4.5, stretch=0.11, col=FIRE, fade=1.1, blend=True),   # afterimage flame flecks
    "plume":  dict(life=(0.22, 0.34), size=(0.13, 0.19), drag=6.0, grav=0.8, stretch=0.09, col=FIRE, fade=1.0, blend=True),   # feathers of flame (wings, tail)
    "spark":  dict(life=(0.25, 0.55), size=(0.05, 0.08), drag=1.5, grav=-6.0, stretch=0.05, col=[(0, (255, 170, 70)), (1, (200, 40, 10))], fade=1.0),  # sparks
    "ember":  dict(life=(0.2, 0.3), size=(0.05, 0.08), drag=1.2, grav=1.4, stretch=0.0, col=FIRE, fade=0.8),
    "edge":   dict(life=(0.16, 0.24), size=(0.06, 0.08), drag=4.0, grav=0.5, stretch=0.06, col=[(0, (255, 240, 190)), (0.25, (255, 120, 40)), (1, (255, 58, 16))], fade=1.5, blend=True),   # the 검기's white-hot cutting edge
    "blade":  dict(life=(0.20, 0.32), size=(0.14, 0.22), drag=4.0, grav=2.5, stretch=0.08, col=[(0, (255, 85, 22)), (0.5, (240, 45, 12)), (1, (200, 30, 0))], fade=1.3, blend=True),     # its body of flame
    "ghost":  dict(life=(0.20, 0.30), size=(0.11, 0.15), drag=9.0, grav=1.5, stretch=0.04, col=FIRE[1:], fade=2.2, blend=True),  # the afterimage body: holds, then shrinks away      # embers drifting up
    "flare":  dict(life=(0.10, 0.14), size=(0.6, 0.9), drag=0, grav=0, stretch=0, col=[(0, (255, 140, 50)), (1, (220, 40, 15))], fade=1.0),
}


class Sim:
    def __init__(self):
        self.p = []          # [kind, pos(3), vel(3), age, life, size, seed]
        self.lines = []      # [a, b, t0, life, width, core]

    def emit(self, kind, pos, vel, n=1, life_k=1.0):
        K = KINDS[kind]
        for _ in range(n):
            self.p.append([kind, np.array(pos, float), np.array(vel, float), 0.0, RNG.uniform(*K["life"]) * life_k, RNG.uniform(*K["size"])])

    def line(self, a, b, life, width):
        self.lines.append([np.array(a, float), np.array(b, float), 0.0, life, width])

    def step(self, dt=TICK, sub=2):
        for _ in range(sub):
            h = dt / sub
            for q in self.p:
                K = KINDS[q[0]]; q[2] = q[2] * math.exp(-K["drag"] * h); q[2][1] += K["grav"] * h; q[1] = q[1] + q[2] * h; q[3] += h
        self.p = [q for q in self.p if q[3] < q[4]]
        for l in self.lines: l[2] += dt
        self.lines = [l for l in self.lines if l[2] < l[3]]


# ---- the choreography -------------------------------------------------------------------------------------------------
FOE = np.array([0.0, 0.0, 3.2])
START = np.array([0.0, 0.0, 0.0])
GAPS = [4, 4, 3, 3, 3, 3, 2, 2, 2, 2, 2, 2]


def body_points(at, face, reach, lean=0.25):
    """Where a body is in a striking pose: (point, weight) - head, chest, the striking arm reaching `reach` blocks along
    `face`, the other arm thrown back, legs in a lunge."""
    f = np.array([face[0], 0, face[2]]); f /= np.linalg.norm(f); r = np.array([f[2], 0, -f[0]]); up = np.array([0, 1.0, 0])
    hip = at + up * 0.9; chest = hip + up * 0.55 + f * lean * 0.6; head = chest + up * 0.45 + f * lean * 0.4
    pts = []
    def seg(a, b, n): n *= 2; return [a + (b - a) * (k + 0.5) / n for k in range(n)]
    pts += [head + np.array([math.cos(a) * 0.2, math.sin(a) * 0.22, 0]) @ np.array([r, up, f]) * 0 + head + r * math.cos(a) * 0.2 + up * math.sin(a) * 0.22 - head for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)]
    pts += seg(hip, chest, 5)
    pts += seg(chest + r * 0.2, chest + r * 0.2 + f * reach + up * 0.05, 5)          # striking arm
    pts += seg(chest - r * 0.2, chest - r * 0.35 - f * 0.45 - up * 0.2, 3)          # the other thrown back
    pts += seg(hip + r * 0.1, at + f * 0.45 + r * 0.15, 4) + seg(hip - r * 0.1, at - f * 0.5 - r * 0.15, 4)
    return pts


def afterimage(sim, at, face, motion):
    """A body of fire left where they were: a dense outline of the pose (head, torso, arms, legs) that holds for a few
    ticks and burns away, flames licking off it the way they went."""
    m = np.array(motion, float); m = m / (np.linalg.norm(m) + 1e-9)
    for p in body_points(at, face, 0.75):
        for _ in range(4):
            sim.emit("ghost", p + RNG.normal(0, 0.028, 3), np.array([0, 0.35, 0]) - m * 0.3 + RNG.normal(0, 0.08, 3))
        if RNG.random() < 0.4: sim.emit("flick", p, -m * RNG.uniform(1.0, 2.0) + np.array([0, 1.2, 0]) + RNG.normal(0, 0.3, 3))
    sim.emit("flare", at + np.array([0, 1.0, 0]), [0, 0, 0])


def wings(sim, at, face, span=1.6, open_t=1.0, n=9, lift=1.35, life_k=1.0, beat=0.0):
    """Two wings of flame behind the shoulders, feathered: the leading edge an arch, y = sin(pi*u) - u^2 (high near the
    shoulder, drooping at the tip), and from it three rows of feathers hanging down and back, longest at the tip - each
    feather a streak of flame thrown along its own line. `beat` (radians) flaps the whole wing: the edge rises sin(beat)*u.
    open_t (0-1) how far it has swept open."""
    f = np.array([face[0], 0, face[2]]); f /= np.linalg.norm(f); r = np.array([f[2], 0, -f[0]]); up = np.array([0, 1.0, 0])
    root = at + up * lift - f * 0.25
    for side in (1, -1):
        for k in range(n):
            u = (k + 0.5) / n
            if u > open_t: break
            y = span * (0.42 * math.sin(math.pi * u * 0.9) - 0.18 * u * u + 0.25 * math.sin(beat) * u)
            edge = root + r * side * span * u + up * y - f * 0.3 * u * span
            for row in range(3):
                L = span * (0.10 + 0.32 * u) * (0.55 + 0.25 * row)
                d = r * side * (0.15 + 0.5 * u) - up * (1.0 - 0.15 * row) - f * (0.35 + 0.4 * u); d /= np.linalg.norm(d)
                p = edge + d * L * (0.25 + 0.3 * row) + RNG.normal(0, 0.03, 3)
                sim.emit("plume", p, d * L * 7 + RNG.normal(0, 0.1, 3), 1, life_k)
            if RNG.random() < 0.35: sim.emit("spark", edge, (d - up * 0.2) * 3 + RNG.normal(0, 0.8, 3))


def slash(sim, centre, face, R=1.2, sweep=170, roll=0.0, n=34, speed=2.0):
    """A 검기 of fire: a crescent cut, its thickness sin(pi*u) along the arc (fat in the middle, needle-thin at both tips),
    a white-hot inner edge, a body of vermilion flame behind it, flames tearing off its back. It flies out from the centre
    at `speed` and spreads; `roll` turns the plane of the cut about the facing (0 flat, pi/2 upright)."""
    f = np.array([face[0], 0, face[2]]); f /= np.linalg.norm(f); r = np.array([f[2], 0, -f[0]]); up = np.array([0, 1.0, 0])
    a1 = r * math.cos(roll) + up * math.sin(roll); a2 = f                       # the cut's plane
    for k in range(n):
        u = k / (n - 1); a = math.radians(-sweep / 2 + sweep * u)
        rad = a1 * math.sin(a) + a2 * math.cos(a)                                # out from the centre, crescent bulging along f
        tan = a1 * math.cos(a) - a2 * math.sin(a)
        th = 0.38 * math.sin(math.pi * u) ** 0.8 * R
        p = centre + rad * R
        sim.emit("edge", p + rad * 0.02, rad * speed + tan * 1.5)
        for j in range(1, 4):
            q = p - rad * th * j / 3
            sim.emit("blade", q + RNG.normal(0, 0.03, 3), rad * speed * (1 - 0.15 * j) + tan * 1.2 + up * 0.3 * j)
        if RNG.random() < 0.3: sim.emit("flick", p - rad * th, -rad * 0.5 + up * 1.8 + RNG.normal(0, 0.3, 3))
        if k % 5 == 0: sim.emit("spark", p, rad * 6 + RNG.normal(0, 1, 3))


def phoenix(sim, centre, face, beat=0.0, span=3.0):
    """The Vermilion Bird itself, drawn in flame behind the foe: head and crest, a breast, two wings (feathered, flapping
    by `beat`), and three tail plumes flowing back along sine curves."""
    f = np.array([face[0], 0, face[2]]); f /= np.linalg.norm(f); r = np.array([f[2], 0, -f[0]]); up = np.array([0, 1.0, 0])
    head = centre + up * 0.9 + f * 0.5
    for a in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        sim.emit("ghost", head + r * math.cos(a) * 0.16 + up * math.sin(a) * 0.16, up * 0.3)
    for k in range(4): sim.emit("edge", head + f * (0.18 + 0.07 * k) - up * 0.03 * k, f * 0.5)          # beak
    for _ in range(6): sim.emit("edge", head - up * 0.75 - f * 0.1 + RNG.normal(0, 0.1, 3), up * 0.3)   # a white-hot heart in the breast
    for k in range(5):                                                                           # crest swept back
        u = k / 4; sim.emit("plume", head + up * (0.15 + 0.25 * u) - f * (0.2 + 0.35 * u), -f * 2 + up * 1.2)
    for k in range(8):                                                                           # neck and breast
        u = k / 7; sim.emit("ghost", head - up * (0.25 + 0.8 * u) - f * 0.3 * u * u + RNG.normal(0, 0.05, 3), up * 0.2, 2)
    wings(sim, centre - up * 0.35, face, span, 1.0, 13, 0.6, 1.2, beat=beat)
    for side in (-1, 0, 1):                                                                      # tail plumes
        for k in range(16):
            u = k / 15
            p = centre - up * (0.6 + 1.2 * u) - f * (0.4 + 2.4 * u) + r * (side * 0.5 * u + 0.25 * math.sin(math.pi * 2 * u + beat + side))
            sim.emit("plume", p, -up * 1.5 - f * 0.8 + r * side * 0.4)


def timeline():
    """[(tick, fn(sim, state))] - the whole art, tick by tick, and where the wielder is ([pos, face, visible])."""
    ev = []; st = {"pos": START.copy(), "face": FOE - START, "vis": True}
    ev.append((0, lambda s, S: [s.emit("ember", START + np.array([math.cos(a) * 1.2, 0.2 + a * 0.12, math.sin(a) * 1.2]),
                                          np.array([-math.cos(a), 0.6, -math.sin(a)]) * 1.4) for a in np.linspace(0, 12, 26)]))   # gathering: a helix of embers drawn in
    ev.append((1, lambda s, S: wings(s, START, FOE - START, 1.3, 1.0, 8)))
    t = 0; ang = math.atan2(START[2] - FOE[2], START[0] - FOE[0])
    for k, gap in enumerate(GAPS):
        t += gap; ang += math.pi + RNG.uniform(-0.9, 0.9)
        high = k % 4 == 3; rr = 1.1 if high else RNG.uniform(1.3, 1.8)
        to = FOE + np.array([math.cos(ang) * rr, 1.8 if high else 0, math.sin(ang) * rr])
        def blink(s, S, to=to, k=k):
            frm = S["pos"].copy(); afterimage(s, frm, FOE - frm, to - frm)
            S["pos"] = to; S["face"] = FOE - to
            slash(s, FOE + np.array([0, 1.1, 0]) - (FOE - to) / np.linalg.norm(FOE - to) * 0.9, FOE - to, 1.0, 160, RNG.uniform(-1.3, 1.3), 26, 2.5)
            s.emit("flare", FOE + np.array([0, 1.1, 0]), [0, 0, 0])
            for _ in range(6): s.emit("spark", FOE + np.array([0, 1.1, 0]), RNG.normal(0, 3, 3))
        ev.append((t, blink))
        for q in range(1, gap):                                  # flame on the body in between
            ev.append((t + q, lambda s, S: [s.emit("flick", S["pos"] + np.array([0, RNG.uniform(0.2, 1.7), 0]) + RNG.normal(0, 0.15, 3), np.array([0, 1.2, 0]) + RNG.normal(0, 0.4, 3)) for _ in range(4)]))
    # the volley: lines of fire through the foe, all within a few ticks, the wielder gone along them
    t += 4
    def vanish(s, S):
        frm = S["pos"].copy(); afterimage(s, frm, FOE - frm, [0, 1, 0]); S["vis"] = False
    ev.append((t - 1, vanish))
    for k in range(7):
        def cut(s, S, k=k):
            ang = [0.2, 2.9, 1.0, 2.2, 0.0, 3.1, 1.6][k] + math.pi * (k % 2) * 0 ; face = np.array([math.cos(ang), 0, math.sin(ang)]); side = np.array([face[2], 0, -face[0]])
            slash(s, FOE + np.array([0, 1.1, 0]) - face * 1.6 + side * RNG.uniform(-0.3, 0.3), face, 1.8, 140, RNG.uniform(-1.3, 1.3), 44, 4.0)
            for _ in range(5): s.emit("spark", FOE + np.array([0, 1.1, 0]), RNG.normal(0, 3, 3))
        ev.append((t + round(k * 0.7), cut))
    t += 2
    # the bird rises behind the foe, one wingbeat, and bursts
    PH = FOE + np.array([0, 2.6, 1.6])
    for q in range(8):
        ev.append((t + q, lambda s, S, q=q: phoenix(s, PH, START - FOE, beat=0.9 * math.cos(q / 7 * math.pi), span=2.2 + 0.15 * q)))
    t += 8
    def burst(s, S):
        S["vis"] = True; S["pos"] = FOE - (FOE - START) / np.linalg.norm(FOE - START) * 3; S["face"] = FOE - S["pos"]
        for k in range(56):                                                                     # a thin ring of flame racing out over the ground
            a = k / 56 * 2 * math.pi; d = np.array([math.cos(a), 0, math.sin(a)])
            s.emit("edge", FOE + d * 1.3 + np.array([0, 0.15, 0]), d * 7)
            if k % 2: s.emit("blade", FOE + d * 1.2 + np.array([0, 0.15, 0]), d * 6.5 + np.array([0, 1.0, 0]))
        s.emit("flare", FOE + np.array([0, 1.1, 0]), [0, 0, 0])
        for k in range(60):
            a = RNG.uniform(0, 2 * math.pi); e = RNG.uniform(-0.4, 1.0)
            s.emit("plume", PH + RNG.normal(0, 0.5, 3), np.array([math.cos(a), e, math.sin(a)]) * RNG.uniform(3, 7))
    ev.append((t, burst))
    return ev, t + 10


# ---- the preview: an additive particle render, pixel sprites -----------------------------------------------------------
class Cam:
    def __init__(self, eye, at, W, H, fov=1.05):
        self.e = np.array(eye, float); f = np.array(at, float) - self.e; self.f = f / np.linalg.norm(f)
        r = np.cross([0, 1.0, 0], self.f); self.r = r / np.linalg.norm(r); self.u = np.cross(self.f, self.r)
        self.W, self.H, self.F = W, H, W / 2 / math.tan(fov / 2)

    def proj(self, P):
        d = np.asarray(P) - self.e; z = d @ self.f
        return self.W / 2 + (d @ self.r) / z * self.F, self.H / 2 - (d @ self.u) / z * self.F, z


def backdrop(cam):
    W, H = cam.W, cam.H; yy, xx = np.mgrid[0:H, 0:W].astype(float)
    dirs = cam.f[None, None] + ((xx - W / 2) / cam.F)[..., None] * cam.r + (-(yy - H / 2) / cam.F)[..., None] * cam.u
    img = np.zeros((H, W, 3)); sky = np.clip(dirs[..., 1] * 2 + 0.3, 0, 1)[..., None]
    img[:] = np.array([120, 160, 230]) * (1 - sky) + np.array([150, 185, 240]) * sky                         # (a day sky, as in game)
    tg = np.where(dirs[..., 1] < -1e-6, -cam.e[1] / np.minimum(dirs[..., 1], -1e-6), 1e9); hit = tg < 1e8
    gp = cam.e + dirs * tg[..., None]
    chk = ((np.floor(gp[..., 0] * 4) + np.floor(gp[..., 2] * 4)) % 2)[..., None]
    img[hit] = (np.array([84, 122, 56]) + chk * np.array([8, 10, 6]))[hit]
    return img


def figure(d, cam, at, face, col, z_off=0):
    f = np.array([face[0], 0, face[2]]); f /= np.linalg.norm(f) + 1e-9; r = np.array([f[2], 0, -f[0]])
    for (c0, c1, cc) in (((-0.25, 0, -0.15), (0.25, 1.4, 0.15), col), ((-0.22, 1.4, -0.22), (0.22, 1.85, 0.22), (200, 160, 130))):
        corners = [at + r * x + np.array([0, y, 0]) + f * z for x in (c0[0], c1[0]) for y in (c0[1], c1[1]) for z in (c0[2], c1[2])]
        P = [cam.proj(c) for c in corners]
        if min(p[2] for p in P) < 0.1: continue
        xs, ys = [p[0] for p in P], [p[1] for p in P]
        d.rectangle((min(xs), min(ys), max(xs), max(ys)), fill=cc)


def render(sim, S, cam, foe=True):
    img = backdrop(cam)
    base = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(base)
    if foe: figure(d, cam, FOE, START - FOE, (70, 120, 70))
    if S["vis"]: figure(d, cam, S["pos"], S["face"], (60, 70, 130))
    img = np.asarray(base, float).copy(); add = np.zeros_like(img)
    for (A, B, age, life, w) in sim.lines:
        u = age / life; a = (1 - u) ** 0.6
        (ax, ay, az), (bx, by, bz) = cam.proj(A), cam.proj(B)
        if az < 0.2 or bz < 0.2: continue
        draw_len = min(1.0, age / 0.05)
        bx, by = ax + (bx - ax) * draw_len, ay + (by - ay) * draw_len
        wpx = max(3, w * cam.F / max(az, 1) * 1.0)
        lay = Image.new("L", (cam.W, cam.H), 0); ImageDraw.Draw(lay).line((ax, ay, bx, by), fill=255, width=int(round(wpx)))
        m_ = np.asarray(lay, float)[..., None] / 255 * 0.85 * a; img = img * (1 - m_) + np.array([255, 58, 16]) * m_
        lay = Image.new("L", (cam.W, cam.H), 0); ImageDraw.Draw(lay).line((ax, ay, bx, by), fill=255, width=max(1, int(round(wpx * 0.35))))
        add += np.asarray(lay, float)[..., None] / 255 * np.array(grad([(0, (255, 250, 220)), (1, (255, 160, 60))], u)) * a
    for q in sorted([q for q in sim.p if KINDS[q[0]].get("blend")], key=lambda q: -cam.proj(q[1])[2]):
        kind, pos, vel, age, life, size = q; K = KINDS[kind]; u = age / life
        x, y, z = cam.proj(pos)
        if z < 0.15: continue
        col = np.array(grad(K["col"], u)); a = min(1.0, (1 - u) ** K["fade"] * 0.85)
        px = max(1.0, size * (1 - 0.55 * u) * cam.F / z); sp = np.linalg.norm(vel); ln = K["stretch"] * sp * cam.F / z
        vx, vy, _ = cam.proj(pos + vel * 0.02); dx, dy = vx - x, vy - y; dn = math.hypot(dx, dy) + 1e-9
        steps = max(1, int(ln / max(px * 0.5, 1)))
        for s_ in range(steps):
            k_ = s_ / steps; cx, cy = x - dx / dn * ln * k_, y - dy / dn * ln * k_; h = px / 2 * (1 - 0.6 * k_)
            x0, x1, y0, y1 = max(int(cx - h), 0), min(int(cx + h + 1), cam.W), max(int(cy - h), 0), min(int(cy + h + 1), cam.H)
            if x0 < x1 and y0 < y1:
                cc = np.array(grad(K["col"], min(1, u + 0.4 * k_))); img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - a) + cc * a
    for q in sim.p:
        kind, pos, vel, age, life, size = q; K = KINDS[kind]; u = age / life
        if K.get("blend"): continue
        x, y, z = cam.proj(pos)
        if z < 0.15 or not (0 <= x < cam.W and 0 <= y < cam.H): continue
        col = np.array(grad(K["col"], u)); a = (1 - u) ** K["fade"]
        px = max(1.0, size * cam.F / z)
        if kind == "flare": px *= 0.4 + 0.8 * u
        sp = np.linalg.norm(vel); ln = K["stretch"] * sp * cam.F / z
        vx, vy, _ = cam.proj(pos + vel * 0.02); dx, dy = vx - x, vy - y; dn = math.hypot(dx, dy) + 1e-9
        steps = max(1, int(ln / max(px * 0.6, 1)))
        for s_ in range(steps):
            cx, cy = x - dx / dn * ln * s_ / steps, y - dy / dn * ln * s_ / steps
            h = px / 2; x0, x1, y0, y1 = int(cx - h), int(cx + h + 1), int(cy - h), int(cy + h + 1)
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, cam.W), min(y1, cam.H)
            if x0 < x1 and y0 < y1: add[y0:y1, x0:x1] += col * a * 0.32 * (1 - 0.5 * s_ / steps)
            g = int(h * 2.2) + 1; gx0, gx1, gy0, gy1 = max(int(cx) - g, 0), min(int(cx) + g + 1, cam.W), max(int(cy) - g, 0), min(int(cy) + g + 1, cam.H)
            if gx0 < gx1 and gy0 < gy1: add[gy0:gy1, gx0:gx1] += np.array([255, 110, 40]) * a * 0.025         # (a soft glow round each)
    out = np.clip(img + add, 0, 255)
    return Image.fromarray(out.astype(np.uint8))


def run(frames_at, cams, W=480, H=320):
    RNG.__init__(np.random.PCG64(11)) if False else None
    sim = Sim(); S = {"pos": START.copy(), "face": FOE - START, "vis": True}
    ev, end = timeline(); ev.sort(key=lambda e: e[0]); i = 0; shots = {}
    for tick in range(end + 1):
        while i < len(ev) and ev[i][0] <= tick: ev[i][1](sim, S); i += 1
        if tick in frames_at: shots[tick] = [render(sim, {**S, "pos": S["pos"].copy()}, Cam(W=W, H=H, **c)) for c in cams]
        sim.step()
    return shots, end


VIEW = dict(eye=(-2.2, 3.0, -4.4), at=(0, 2.0, 3.2))
SIDE = dict(eye=(7.5, 2.4, 1.8), at=(0, 1.4, 2.4))

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "previews/jujak_fx.png"
    _, end = timeline()
    picks = sorted({int(round(v)) for v in np.linspace(2, end - 2, 16)})
    shots, end = run(set(picks), [VIEW])
    W, H = 480, 320; cols = 4; pad = 8
    sheet = Image.new("RGB", (cols * (W + pad) + pad, ((len(picks) + cols - 1) // cols) * (H + 22) + pad), (245, 245, 245)); d = ImageDraw.Draw(sheet)
    for k, t in enumerate(picks):
        x, y = pad + (k % cols) * (W + pad), pad + (k // cols) * (H + 22)
        d.text((x, y), f"{t / 20:.2f}s (tick {t})", fill=(0, 0, 0)); sheet.paste(shots[t][0], (x, y + 14))
    sheet.save(out)
    if len(sys.argv) > 2:
        shots, end = run(set(range(0, end + 1)), [VIEW])
        ims = [shots[t][0].convert("P", palette=Image.ADAPTIVE, colors=200) for t in sorted(shots)]
        ims[0].save(sys.argv[2], save_all=True, append_images=ims[1:], duration=50, loop=0)
    print("end tick", end)
