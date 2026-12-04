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
    "ghost":  dict(life=(0.18, 0.26), size=(0.08, 0.15), drag=9.0, grav=1.5, stretch=0.04, col=FIRE[1:], fade=2.2, blend=True),  # the afterimage body: holds, then shrinks away      # embers drifting up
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


# the Minecraft body, in blocks (1 px = 1/16): head 8x8x8, torso 8x12x4, arms and legs 4x12x4
MC_PARTS = {  # name: (size (x, y, z), pivot (x, y, z), box offset from pivot to its centre)
    "head":  ((0.5, 0.5, 0.5), (0, 1.5, 0), (0, 0.25, 0)),
    "torso": ((0.5, 0.75, 0.25), (0, 1.125, 0), (0, 0, 0)),
    "armR":  ((0.25, 0.75, 0.25), (0.375, 1.375, 0), (0, -0.25, 0)),
    "armL":  ((0.25, 0.75, 0.25), (-0.375, 1.375, 0), (0, -0.25, 0)),
    "legR":  ((0.25, 0.75, 0.25), (0.125, 0.75, 0), (0, -0.375, 0)),
    "legL":  ((0.25, 0.75, 0.25), (-0.125, 0.75, 0), (0, -0.375, 0)),
}
STRIKE = {"armR": -100, "armL": 45, "legR": -30, "legL": 30, "head": 0, "torso": 0}   # pitch of each part, degrees (- swings forward)


def body_points(at, face, reach=None, step=0.14, pose=STRIKE):
    """Points over the surface of a posed Minecraft body (boxy head, torso, arms, legs), `step` blocks apart - the
    afterimage is these filled with flame, so it reads as a Minecraft character, not a stick figure."""
    f = np.array([face[0], 0, face[2]]); f /= np.linalg.norm(f); r = np.array([f[2], 0, -f[0]]); up = np.array([0, 1.0, 0])
    pts = []
    for name, (size, piv, off) in MC_PARTS.items():
        a = math.radians(pose.get(name, 0)); ca, sa = math.cos(a), math.sin(a)
        sx, sy, sz = size; nx, ny, nz = (max(2, int(round(v / step)) + 1) for v in size)
        for i in range(nx):
            for j in range(ny):
                for k in range(nz):
                    if 0 < i < nx - 1 and 0 < j < ny - 1 and 0 < k < nz - 1: continue          # the surface only
                    lx = -sx / 2 + sx * i / (nx - 1) + off[0]; ly = -sy / 2 + sy * j / (ny - 1) + off[1]; lz = -sz / 2 + sz * k / (nz - 1) + off[2]
                    ly, lz = ly * ca + lz * sa, -ly * sa + lz * ca                                 # pitch about the pivot: - swings forward
                    pts.append(at + r * (piv[0] + lx) + up * (piv[1] + ly) + f * (piv[2] + lz))
    return pts


def afterimage(sim, at, face, motion):
    """A body of fire left where they were: a dense outline of the pose (head, torso, arms, legs) that holds for a few
    ticks and burns away, flames licking off it the way they went."""
    m = np.array(motion, float); m = m / (np.linalg.norm(m) + 1e-9)
    for p in body_points(at, face):
        if RNG.random() < 0.2: continue                                  # gaps, so the boxes show through
        sim.emit("ghost", p + RNG.normal(0, 0.015, 3), np.array([0, 0.35, 0]) - m * 0.3 + RNG.normal(0, 0.06, 3))
        if RNG.random() < 0.12: sim.emit("flick", p, -m * RNG.uniform(1.0, 2.0) + np.array([0, 1.2, 0]) + RNG.normal(0, 0.3, 3))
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
    for a in np.linspace(0, 2 * math.pi, 14, endpoint=False):                                  # a clean breast
        sim.emit("ghost", head - up * 0.8 - f * 0.1 + r * math.cos(a) * 0.28 + up * math.sin(a) * 0.4, up * 0.2)
    for _ in range(6): sim.emit("edge", head - up * 0.75 - f * 0.1 + RNG.normal(0, 0.1, 3), up * 0.3)   # a white-hot heart in the breast
    for k in range(5):                                                                           # crest swept back
        u = k / 4; sim.emit("plume", head + up * (0.15 + 0.25 * u) - f * (0.2 + 0.35 * u), -f * 2 + up * 1.2)
    for k in range(8):                                                                           # neck and breast
        u = k / 7; sim.emit("ghost", head - up * (0.2 + 0.35 * u) - f * 0.18 * math.sin(math.pi * u), up * 0.2)   # an S-curved neck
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
            d = np.cross(FOE - to, [0, 1, 0]); d = d / np.linalg.norm(d) + np.array([0, RNG.uniform(-0.8, 0.8), 0]); d /= np.linalg.norm(d)
            c = FOE + np.array([0, 1.1, 0]); s.line(c - d * 1.6, c + d * 1.6, 0.2, 0.16)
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
    lines = []
    for k in range(7):
        a = k / 7 * math.pi + RNG.uniform(-0.15, 0.15); tl = RNG.uniform(-0.45, 0.45)
        d = np.array([math.cos(a) * math.cos(tl), math.sin(tl), math.sin(a) * math.cos(tl)])
        mid = FOE + np.array([0, 1.1, 0]) + RNG.normal(0, 0.15, 3); A, B = mid - d * 7, mid + d * 7; lines.append((A, B))
        def cut(s, S, A=A, B=B):
            s.line(A, B, 0.4, 0.3)
            for u in np.linspace(0.35, 0.65, 8): s.emit("flick", A + (B - A) * u, np.array([0, 1.6, 0]) + RNG.normal(0, 0.4, 3))
            for _ in range(4): s.emit("spark", FOE + np.array([0, 1.1, 0]), RNG.normal(0, 3, 3))
        ev.append((t + k // 2, cut))
    t += 2
    t += 5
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


CEL = [(176, 24, 0), (255, 58, 16), (255, 214, 92)]          # anime cel flame: red rim, vermilion body, yellow heart
CEL_HOT = [(176, 24, 0), (255, 58, 16), (255, 248, 215)]    # the cutting edge: a white heart


def tongue(d, cx, cy, rad, tx, ty, fill):
    """A flame tongue: a round base and a point thrown along (tx, ty)."""
    n = math.atan2(ty, tx); pts = []
    for k in range(9):
        a = n + math.pi / 2 + math.pi * k / 8
        pts.append((cx + math.cos(a) * rad, cy + math.sin(a) * rad))
    pts.append((cx + tx * rad * 2.6, cy + ty * rad * 2.6)); d.polygon(pts, fill=fill)


def render(sim, S, cam, foe=True):
    base = Image.fromarray(backdrop(cam).astype(np.uint8)); d = ImageDraw.Draw(base)
    if foe: figure(d, cam, FOE, START - FOE, (70, 120, 70))
    if S["vis"]: figure(d, cam, S["pos"], S["face"], (60, 70, 130))
    cel = [q for q in sim.p if KINDS[q[0]].get("blend") or q[0] == "flare"]
    cel.sort(key=lambda q: -cam.proj(q[1])[2])
    for layer in range(3):                                        # all rims, then all bodies, then all hearts: flat cel bands
        for q in cel:
            kind, pos, vel, age, life, size = q; u = age / life
            x, y, z = cam.proj(pos)
            if z < 0.15 or not (-50 <= x < cam.W + 50 and -50 <= y < cam.H + 50): continue
            keep = (1.0, 0.8, 0.35)[layer]
            if u > keep: continue
            px = size * (1 - 0.6 * u) * cam.F / z * (0.5 if kind == "flare" else 1)
            if px < 1.5: continue
            vx, vy, _ = cam.proj(pos + vel * 0.02); dx, dy = vx - x, vy - y; dn = math.hypot(dx, dy) + 1e-9
            sp = min(1.0, np.linalg.norm(vel) / 4); tx, ty = 0 + dx / dn * sp, -1.0 * (1 - sp) + dy / dn * sp; tn = math.hypot(tx, ty) + 1e-9
            pal = CEL_HOT if kind in ("edge", "flare") else CEL
            sc = (1.0, 0.66, 0.24)[layer] * (0.6 + 0.8 * ((id(q) >> 4) % 97) / 96) * (1 - 0.5 * u if layer else 1)
            tongue(d, x, y + px * 0.2 * layer, px / 2 * sc, tx / tn, ty / tn, pal[layer])
    for (A, B, age, life, w) in sim.lines:                        # cel blade lines: a long thin diamond, red rim, white-hot heart
        u = age / life; draw_len = min(1.0, age / 0.05)
        if u > 0.75: continue
        (ax, ay, az), (bx, by, bz) = cam.proj(A), cam.proj(B)
        if az < 0.2 or bz < 0.2: continue
        bx, by = ax + (bx - ax) * draw_len, ay + (by - ay) * draw_len
        L = math.hypot(bx - ax, by - ay) + 1e-9; nx, ny = -(by - ay) / L, (bx - ax) / L; mx, my = (ax + bx) / 2, (ay + by) / 2
        zm = cam.proj((A + B) / 2)[2]; hw = min(9.0, max(3.0, w * cam.F / max(zm, 2) * 0.9)) * (1 - u * 0.6)
        for sc, cc in ((1.0, CEL_HOT[0]), (0.7, CEL_HOT[1]), (0.18, CEL_HOT[2])):
            d.polygon([(ax, ay), (mx + nx * hw * sc, my + ny * hw * sc), (bx, by), (mx - nx * hw * sc, my - ny * hw * sc)], fill=cc)
    img = np.asarray(base, float).copy(); add = np.zeros_like(img)
    for q in sim.p:                                               # sparks and embers: small additive points
        kind, pos, vel, age, life, size = q
        if KINDS[kind].get("blend") or kind == "flare": continue
        K = KINDS[kind]; u = age / life; x, y, z = cam.proj(pos)
        if z < 0.15: continue
        px = max(1.0, size * cam.F / z); h = px / 2
        x0, x1, y0, y1 = max(int(x - h), 0), min(int(x + h + 1), cam.W), max(int(y - h), 0), min(int(y + h + 1), cam.H)
        if x0 < x1 and y0 < y1: add[y0:y1, x0:x1] += np.array(grad(K["col"], u)) * (1 - u)
    return Image.fromarray(np.clip(img + add, 0, 255).astype(np.uint8))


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
