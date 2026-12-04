"""The Vermilion Bird's ring of fire in three dimensions, step 1: the layer structure only (no colour yet - every layer a
flat grey), seen from three sides over its timeline.

A band of fire whips round the wielder three times, fast and unevenly (it surges and drags), mostly level - twice it
tips over onto a slant for a moment - and then winds itself up into a ball: the orbit shrinks while it turns ever faster
and its plane rolls over every half-turn, so the band lays itself over a sphere like yarn wound on a ball, and the ball
is left hanging, burning.

One band is five layers:
    L1  band     the ribbon of fire: a flat strip standing across its orbit (its width along the orbit's axis), broad at
                 the head, drawn out to nothing at the tail (the tail lags about two thirds of a turn); its back face darker
    L2  core     the white-hot line along the middle of the band's leading half
    L3  tongues  tongues of flame licking off the band's outer edge, leaning back against the spin
    L4  embers   sparks flung off the head, drifting outward and falling behind it
    L5  ball     the lump it winds into - roughly a sphere, but lumpy and askew: a shell with the band's last turns
                 wrapped over it at odd slants, and its glow round it
Timing (about 1.1 s): 0.70 s three turns; 0.20 s winding up; then the ball hangs (and, later, bursts - not drawn yet).

    python3 tools/jujaklayers.py previews/jujak_layers.png [previews/jujak_layers.gif]
"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

T_SPIN, T_WIND, T_HOLD = 0.70, 0.20, 0.20
T_ALL = T_SPIN + T_WIND + T_HOLD
C = np.array([0.0, 1.1, 0.0])                    # (the centre of the ring: the wielder's middle)
R0, R_BALL = 1.7, 0.55                           # (blocks: the orbit's radius; the ball's)
TAIL = 0.62                                      # (turns the tail lags the head)
WIDTH = 0.42                                     # (blocks: the band's width at its head)


def bump(u, at, w):
    return math.exp(-((u - at) / w) ** 2)


def rot(axis, ang):
    """Rotation matrix about a unit axis."""
    a = np.asarray(axis, float); a /= np.linalg.norm(a)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def frame(t):
    """The band's state at time t (s): (theta, radius, plane rotation, phase). theta in turns."""
    if t <= T_SPIN:
        u = t / T_SPIN
        turns = 3 * (u + 0.025 * math.sin(6 * math.pi * u + 0.4) + 0.008 * math.sin(14 * math.pi * u + 2.0))   # surging and dragging
        r = R0 * (1 + 0.1 * math.sin(10 * math.pi * u + 0.7) + 0.05 * math.sin(26 * math.pi * u))
        tilt = math.radians(38) * bump(u, 0.37, 0.09) + math.radians(28) * bump(u, 0.78, 0.07)                 # twice onto a slant
        axis = (math.cos(1.1), 0, math.sin(1.1)) if u < 0.6 else (math.cos(2.6), 0, math.sin(2.6))
        return turns, r, rot(axis, tilt)
    if t <= T_SPIN + T_WIND:                       # winding up: smaller and faster, the plane rolling over every half-turn
        v = (t - T_SPIN) / T_WIND
        turns = 3 + 2.2 * (v ** 0.8)
        r = R_BALL + (R0 - R_BALL) * (1 - v) ** 1.6
        roll = math.pi * 2.2 * v * 2               # (the plane rolls about a turning axis as it winds)
        axis = (math.cos(turns * 2 * math.pi * 0.5), 0.0, math.sin(turns * 2 * math.pi * 0.5))
        return turns, r, rot(axis, roll * v)
    return 5.2, R_BALL, rot((1, 0, 0), math.pi * 2.2 * 2)


def point(t):
    """Where on the orbit the band is at time t, and the orbit's axis there."""
    turns, r, M = frame(t)
    a = 2 * math.pi * turns
    p = C + M @ np.array([math.cos(a) * r, 0, math.sin(a) * r])
    return p, M @ np.array([0, 1.0, 0]), r


def band(t, n=48):
    """The band at time t: a list of (centre, axis, half width) from tail to head."""
    turns_now = frame(t)[0]
    out = []
    for i in range(n + 1):
        q = i / n                                  # (0 tail, 1 head)
        lag = (1 - q) * TAIL
        # the time the head was that far back (turns are monotone): search back in time
        tt = t
        while tt > 0 and frame(tt)[0] > turns_now - lag: tt -= 0.002
        p, ax, r = point(max(0, tt))
        w = WIDTH * (r / R0) ** 0.6 * (q ** 0.7) * (1 - 0.15 * q ** 6) + 0.005
        out.append((p, ax, w))
    return out


# ---------------------------------------------------------------- drawing
VIEWS = [("3/4", 35, 24), ("top", 0, 89.9), ("side", 0, 0)]
CW, CH, SC, SS = 300, 240, 62, 2                 # (cell size; pixels a block; supersampling)
GREY = {"band": 160, "back": 108, "edge": 52, "core": 240, "tongue": 196, "ember": 78, "ball": 172, "rim": 70, "glow": 222}


def project(p, yaw, pitch):
    y, x = math.radians(yaw), math.radians(pitch)
    R = rot((0, 1, 0), y); P = rot((1, 0, 0), x)
    q = P @ R @ (np.asarray(p) - C)
    return np.array([CW / 2 + q[0] * SC, CH * 0.55 - q[1] * SC]) * SS, q[2]       # (screen xy, depth: larger is nearer)


def draw_cell(t, yaw, pitch, seed=0):
    img = Image.new("L", (CW * SS, CH * SS), 255); d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    pr = lambda p: project(p, yaw, pitch)
    # the ground
    for k in range(9):
        a = 2 * math.pi * k / 9
    gl = [pr(C + np.array([math.cos(a) * 2.6, -1.1, math.sin(a) * 2.6]))[0] for a in np.linspace(0, 2 * math.pi, 49)]
    d.line([tuple(g) for g in gl], fill=225, width=SS)
    items = []                                   # (depth, kind, data) drawn far to near
    wind = t > T_SPIN
    v = min(1, max(0, (t - T_SPIN) / T_WIND))
    ball_k = v ** 2.5 if wind else 0             # (how far it has become a ball)
    if t > T_SPIN + 0.6 * T_WIND:                # L5: the ball (its back half first, the band over it, its front glow last)
        s0, z0 = pr(C); r = R_BALL * SC * SS * min(1, (t - T_SPIN - 0.6 * T_WIND) / (0.4 * T_WIND) * 0.9 + 0.1)
        items.append((z0 - 0.01, "ball", (s0, r)))
    # L4: embers flung off the head in the last 0.25 s, drifting out and falling
    for k in range(26):
        age = rng.uniform(0, 0.25); t0 = t - age
        if t0 < 0 or t0 > T_SPIN + T_WIND * 0.7: continue
        p0, ax, r0 = point(t0); out = p0 - C; out[1] = 0; out /= (np.linalg.norm(out) + 1e-6)
        p = p0 + out * (1.8 * age + rng.uniform(0, 0.2)) + np.array([0, -3 * age * age + rng.uniform(-0.15, 0.15), 0])
        s, z = pr(p); items.append((z, "ember", (s, (1 - age / 0.25) * 3.2 + 1)))
    # L1-L3: the band as quads between successive cross-sections
    B = band(t)
    for i in range(len(B) - 1):
        (p0, a0, w0), (p1, a1, w1) = B[i], B[i + 1]
        quad = [p0 + a0 * w0, p1 + a1 * w1, p1 - a1 * w1, p0 - a0 * w0]
        S = [pr(q) for q in quad]
        z = sum(s[1] for s in S) / 4
        # which face: the band's outward normal against the view
        e = p1 - p0; nrm = np.cross(e, a0); out = (p0 - C); facing = np.dot(nrm, out) > 0
        sxy = [s[0] for s in S]
        cross = (sxy[1][0] - sxy[0][0]) * (sxy[3][1] - sxy[0][1]) - (sxy[1][1] - sxy[0][1]) * (sxy[3][0] - sxy[0][0])
        items.append((z, "quad", ([tuple(s) for s in sxy], cross > 0)))
        q = i / (len(B) - 1)
        if q > 0.45 and i % 1 == 0:                                                     # L2: the core, leading half
            items.append((z + 0.02, "core", (tuple(pr(p0)[0]), tuple(pr(p1)[0]), (q - 0.45) / 0.55)))
        if i % 5 == 2 and q > 0.2 and ball_k < 0.8:                                     # L3: tongues off the outer edge
            outw = p0 - C; outw -= a0 * np.dot(outw, a0); outw /= (np.linalg.norm(outw) + 1e-6)
            back = -(e / (np.linalg.norm(e) + 1e-6))
            L = (0.25 + 0.25 * rng.random()) * (1 - ball_k) * (0.4 + q)
            base0 = p0 + a0 * w0 * 0.8; base1 = p0 + a0 * w0 * 0.1
            tip = p0 + a0 * w0 * 0.6 + outw * L + back * L * 0.8 + a0 * L * 0.5
            T = [pr(x) for x in (base0, tip, base1)]
            items.append((sum(x[1] for x in T) / 3 + 0.01, "tongue", [tuple(x[0]) for x in T]))
    items.sort(key=lambda it: it[0])
    for z, kind, data in items:
        if kind == "quad":
            pts, front = data
            d.polygon(pts, fill=GREY["band"] if front else GREY["back"], outline=GREY["edge"])
        elif kind == "core":
            a, b, k = data; d.line([a, b], fill=GREY["core"], width=int(SS * (1 + 2.5 * k)))
        elif kind == "tongue":
            d.polygon(data, fill=GREY["tongue"], outline=GREY["edge"])
        elif kind == "ember":
            (x, y), r = data; r *= SS; d.ellipse([x - r, y - r, x + r, y + r], fill=GREY["ember"])
        elif kind == "ball":
            (x, y), r = data
            lump = lambda a, k=1.0: r * k * (1 + 0.16 * math.sin(3 * a + 0.6) + 0.1 * math.sin(5 * a + 2.1) + 0.06 * math.sin(9 * a + 4.0))   # (lumpy, not round)
            A = np.linspace(0, 2 * math.pi, 73)
            d.polygon([(x + math.cos(a) * lump(a, 1.32), y + math.sin(a) * lump(a, 1.25) * 0.95) for a in A], outline=GREY["glow"])
            d.polygon([(x + math.cos(a) * lump(a), y + math.sin(a) * lump(a) * 0.9) for a in A], fill=GREY["ball"], outline=GREY["rim"])
            for k in range(-2, 3):                                                      # the band's last turns wrapped over it, askew
                hh = r * 0.33 * k; ww = math.sqrt(max(0, r * r - hh * hh)) * 0.95; sk = 0.25 * k - 0.15
                pts = [(x + math.cos(a) * ww, y + hh + math.sin(a) * ww * 0.3 + math.cos(a) * ww * sk) for a in np.linspace(0.2, math.pi - 0.2, 20)]
                d.line(pts, fill=GREY["rim"], width=SS)
    return img.resize((CW, CH), Image.LANCZOS)


def sheet(path, times):
    font = ImageFont.load_default()
    W = 70 + CW * len(times); H = 40 + CH * len(VIEWS) + 120
    out = Image.new("L", (W, H), 255); d = ImageDraw.Draw(out)
    for j, t in enumerate(times):
        ph = "spin" if t <= T_SPIN else "wind" if t <= T_SPIN + T_WIND else "ball"
        d.text((70 + CW * j + 8, 12), f"{t:.2f}s  {ph}", fill=0, font=font)
    for i, (name, yaw, pitch) in enumerate(VIEWS):
        d.text((8, 40 + CH * i + CH // 2), name, fill=0, font=font)
        for j, t in enumerate(times):
            out.paste(draw_cell(t, yaw, pitch, seed=j), (70 + CW * j, 40 + CH * i))
            d.rectangle([70 + CW * j, 40 + CH * i, 70 + CW * (j + 1) - 1, 40 + CH * (i + 1) - 1], outline=200)
    y = 40 + CH * len(VIEWS) + 10
    for k, (g, txt) in enumerate([(GREY["band"], "L1 band (front)"), (GREY["back"], "L1 band (back face)"), (GREY["core"], "L2 core (white-hot line)"),
                                  (GREY["tongue"], "L3 tongues"), (GREY["ember"], "L4 embers"), (GREY["ball"], "L5 ball")]):
        x = 70 + (k % 3) * 360; yy = y + (k // 3) * 26
        d.rectangle([x, yy, x + 30, yy + 16], fill=g, outline=0); d.text((x + 40, yy + 2), txt, fill=0, font=font)
    d.text((70, y + 62), "0-0.70 s: three uneven turns, level, tipping onto a slant at ~0.26 s and ~0.55 s; 0.70-0.90 s: winds up into a ball (plane rolling over); then it hangs", fill=0, font=font)
    out.save(path)


def gif(path, yaw=35, pitch=24, fps=25):
    frames = [draw_cell(t, yaw, pitch, seed=k).convert("P") for k, t in enumerate(np.arange(0, T_ALL, 1 / fps))]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=int(1000 / fps) * 2, loop=0)    # (at half speed)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "previews/jujak_layers.png"
    sheet(out, [0.06, 0.18, 0.26, 0.40, 0.55, 0.68, 0.76, 0.84, 0.95])
    if len(sys.argv) > 2: gif(sys.argv[2])
