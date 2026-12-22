"""The Azure Dragon Spear's sneak + attack (bw:azure_coil): coiling streams of water wound round the dash.

One Blockbench model, its whole motion baked into one animation; the script only sets where it stands and which way it
faces. The water is built in layers, each a ribbon of thin cards laid along one 3D curve:
  main    - the broad band, the body of the water
  second  - a narrower band riding inside it, a little behind
  thread  - a thin strand outside, scattering at the end
Each curve loops forward over the top as it runs along the dash (a stretched cycloid), its loops leaning out to one side
so they read as rings from behind and from the side alike; each ribbon twists along its length to show both faces.
Every card is its own bone under the root, keyed in place along the curve (no chains: nothing to stair-step), revealed
from its back edge as the head runs past and thinned away from the tail.

Model space: Blockbench units (16 per block); the dash runs along render -z (the entity's facing), up is +y.
"""
import json, math, os, zipfile
import numpy as np
from PIL import Image
from rig import _rot

FX = np.array([-1.0, 1.0, 1.0])
DT = 0.05                                    # (key spacing)
C1END = 1.9                                  # (the coil itself, drawn to breaking, seconds)
HT0, HDUR, HL = 0.95, 3.0, 16.0               # (then it is drawn on: the horizontal waves - from when, for how long, how far on, blocks)
HD = (3.95, 0.8)                             # (then the horizontal waves break where they lie, from where they began on: when, how long)
KNOT = (3.85, 1.35)                          # (and new water is drawn in beside the wielder: threads winding in from all round and tangling into one knot, turning: when, how long)
DSIZE = 1.0                                  # (the Azure Dragon's size, as it comes out: coil.js the same)
RK = 0.5625 * DSIZE / math.radians(10)       # (the ring its body makes wound round the wielder, 10 degrees a joint: the knot sits on it - elements.js waterDragon reckons the same)
PSIK = 150.0                                 # (where the knot is: degrees from the wielder's right toward their front - at their left, a little ahead)
EMERGE = (5.2, 0.75, 0.0)                   # (out of the knot, as from a gate, the dragon comes head first and runs round behind the wielder: when, how long, then unwinding)
KBURST = (5.95, 0.35)                        # (as its tail comes clear the knot bursts: when, how long)
END = 6.4                                    # (the whole effect, seconds)
TIMES = [round(k * DT, 3) for k in range(int(C1END / DT) + 1)]
L = 12.0                                     # (how far on the wielder flies while drawing it, blocks)
LOOPS = 5.0
BETA = math.radians(60)                      # (how far the loops lean out of the dash's vertical plane)
TEX = 112                                    # (the atlas, nominal: each ribbon painted as one long strip down it)
TEXH = 512
K = 4                                        # (painted at K x: finer lines)
DEBUG = False                                # (stage one: flat colours per layer and face, to judge the shape alone)

# name, segments, radius x, width (blocks), phase (rad), offset along the loops' normal (blocks), time lag (s), start s, twists, spin (rev/s), colour row
STRANDS = [
    ("main",   190, 1.00, 1.00, 0.0,  0.00,  0.00, 0.08, 0.0, 1.0, 0),
    ("second", 120, 0.72, 0.36, 1.0,  0.45,  0.07, 0.10, 1.0, 1.3, 1),
    ("thread", 84, 1.25, 0.12, -0.6, -0.45, 0.03, 0.14, 0.0, 1.6, 2),
]
TH = 0.95                                    # (drawn: the wielder flies on through the air, the spear's point wheeling round them, and
                                             #  the water is left only where the point has been - nothing at first, the line running
                                             #  on and on behind it until it is one great winding coil, done at TH)
HOLD = 1.05                                  # (it holds, wound round and turning, until here)
RISE = (99.0, 100.0)                         # (no lifting)
GATHER = (99.0, 100.0)                       # (no drawing in on itself: the coil keeps its whole size as it turns, lifts and is driven down)
PLUNGE = (99.0, 100.0)                       # (not driven into the ground)
SWEEP = (5.95, 2.3)                          # (then, as it breaks, the wielder goes on spinning, laying wave after wave flat round them: when, how long)
DRAIN = (1.05, 0.8)                          # (then it breaks like a wave, from where it began on to its end: each stretch rearing up, crashing over and gone)


def _ease_out(x): x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 2
def _ease_in(x): x = min(max(x, 0.0), 1.0); return x * x


def _draw(x): x = min(max(x, 0.0), 1.0); return 0.75 * x + 0.25 * x * x * (3 - 2 * x)
def head(t): return _draw(t / TH)                          # (how far along its way the spear's point has drawn it: near even, easing in and out a little)
def tail(t): x = min(max((t - DRAIN[0]) / DRAIN[1], 0.0), 1.0); return 0.8 * x + 0.2 * x * x   # (how far the break has run along it from the start)
def head_inv(h):
    h = min(max(h, 0.0), 1.0); a, b = 0.0, 1.0
    for _ in range(40):
        m = (a + b) / 2
        if _draw(m) < h: a = m
        else: b = m
    return (a + b) / 2 * TH
def tail_inv(h): h = min(max(h, 0.0), 1.0); return DRAIN[0] + DRAIN[1] * (-0.8 + math.sqrt(0.64 + 0.8 * h)) / 0.4
def _ph(t, a, b): return min(max((t - a) / (b - a), 0.0), 1.0)


def axes():
    f = np.array([0.0, 0.0, -1.0]); u = np.array([0.0, 1.0, 0.0]); l = np.array([1.0, 0.0, 0.0])
    n = math.cos(BETA) * l + math.sin(BETA) * (-f)           # (the loops' normal: leaning out to the right and back)
    d = np.cross(u, n); d /= np.linalg.norm(d)
    if d @ f < 0: d = -d                                       # (in the loops' plane, pointing on along the dash)
    return f, u, n, d


def ring_axes(s, t):
    """The plane each loop is drawn in, at s and time t: the way on along it (d), its other axis (e) and its normal (m).
    Laid out across, not up: every loop lies near flat - great horizontal loops, as the cut's water is flung round in the
    air - each tilted a little its own way (rolled and pitched, and yawed so they don't all point one way), so the loops
    cross over and under one another like knotted ribbons; once drawn, as they turn, each rocks a little."""
    f, u, _, _ = axes(); l = np.array([1.0, 0.0, 0.0])
    b = math.radians(30) * math.sin(2 * math.pi * 0.8 * s + 1.4)                          # (yawed)
    dd = math.cos(b) * f + math.sin(b) * l; side = np.cross(dd, u); side /= np.linalg.norm(side)
    k = _ph(t, TH - 0.05, TH + 0.25); k = k * k * (3 - 2 * k)
    a = math.radians(40) * math.sin(2 * math.pi * 1.3 * s + 0.5) * (0.6 + 0.4 * math.sin(2 * math.pi * 0.7 * s + 1.0)) + k * math.radians(12) * math.sin(2 * math.pi * 2.1 * s + 2.2) * (0.6 + 0.4 * math.sin(2 * math.pi * 0.9 * (t - TH)))   # (rolled)
    c = math.radians(28) * math.sin(2 * math.pi * 0.9 * s + 2.0)                         # (pitched)
    e = math.cos(a) * side + math.sin(a) * u
    dd = math.cos(c) * dd + math.sin(c) * u; dd = dd - (dd @ e) * e; dd /= np.linalg.norm(dd)
    m = np.cross(dd, e); m /= np.linalg.norm(m)
    if m @ u < 0: m = -m
    return dd, e, m


def _soft(x, k=0.15): return 0.0 if x <= 0 else x * x / (2 * k) if x < k else x - k / 2     # (a start with no jolt)


def centre(s, t):
    """The middle of the loop being drawn at s: wheeling on ahead and swinging wide from side to side, rising and falling
    a little - slowly against the loops' size, so each loop overlaps the one before (as the cut's water knots on itself)."""
    f, u, _, _ = axes(); l = np.array([1.0, 0.0, 0.0])
    return f * (1.0 + L * s) + l * 3.2 * math.sin(2 * math.pi * 0.6 * s) + u * (2.2 + 0.8 * math.sin(math.pi * min(max(s, 0), 1)))


def rider(t):
    """Where the wielder is while drawing it (what coil.js carries them to, less 1 for the feet): not at the loops' middle -
    the loops are wider than the spear reaches - but in toward it from the point, a spear's reach away, so the point is
    where the water is laid down."""
    h = head(t); q = point(max(h, 0.0), t, SD["main"]); c = centre(h, t); v = q - c; v[1] = 0.0; n = np.linalg.norm(v)
    return c if n < 2.0 else q - v / n * 2.0 + np.array([0.0, c[1] - q[1], 0.0])


def point(s, t, st):
    """Where strand `st` runs at curve parameter s (0 where it was begun, 1 where the drawing ends) at time t, in blocks
    (render space). Its stretch at s is laid down at head_inv(s), where the spear's point is then, and stays."""
    _, _, rx, _, ph, off, lag, _, _, spin, _ = st
    _, u, _, _ = axes(); d, e, n = ring_axes(s, t); tt = t - lag
    gm = _ph(t, *GATHER); gm = gm * gm * (3 - 2 * gm); pl = _ph(t, *PLUNGE)
    R = 2.9 * rx * (0.85 + 0.15 * math.sin(math.pi * min(max(s, 0), 1)) ** 0.5) * (1 - 0.55 * gm)
    phi = 2 * math.pi * LOOPS * s + ph - 2 * math.pi * spin * _soft(tt - TH) - 2 * math.pi * 0.6 * gm * gm     # (turning once it is drawn; faster as it gathers)
    kick = 0.0
    c = centre(s, t)
    # driven down, head first: each stretch of it starting down as the one ahead of it has gone, and on into the ground
    x_ = min(max(pl * 1.6 - 0.6 * (1 - s), 0.0), 1.0); dn = x_ * x_ * x_ * (10 - 15 * x_ + 6 * x_ * x_) * (5.6 + 1.2 * rx)   # (smooth at both ends: no kink)
    c = c - u * dn
    return c + R * (math.sin(phi) * d - math.cos(phi) * e) + n * (off * (1 - 0.6 * gm) + 0.5 * kick * (1 if off >= 0 else -1))


# ---- the horizontal waves (횡 물결): drawn on from where the coil ends, the wielder spinning flat in the air at their middle
#      and the spear's point wheeling round level, laying ring on ring of water lying near flat - each a little tilted -
#      as they fly on; once laid down they stay where they were drawn (static cards) and break from where they began
HSTRANDS = [
    ("hmain",   200, 1.00, 1.15, 0.0,  0.00, 0.00, 0.0, 0.0, 0.0, 0),
    ("hsecond", 120, 0.78, 0.40, 1.0,  0.35, 0.07, 0.0, 1.0, 0.0, 1),
    ("hthread", 80, 1.22, 0.14, -0.6, -0.35, 0.03, 0.0, 0.0, 0.0, 2),
]
def HTURN(x): return 540 * x + 60 * x * x                      # (how far the point has wheeled round, degrees, x s into them: two turns a second rising to three; coilpose and coil.js the same)
PSI0 = 17.0                                                     # (where the held spear's point is, degrees from the right toward the front, the body unturned: coilpose)
def hhead(t): return min(max((t - HT0) / HDUR, 0.0), 1.0)
def htail(t): return min(max((t - HD[0]) / HD[1], 0.0), 1.0)
def htip():
    """Where the spear's point is as the horizontal waves end (the body turned whole turns: as it began), render space."""
    f, u, _, _ = axes(); l = np.array([1.0, 0.0, 0.0]); a = math.radians(PSI0)
    return hcentre(1.0) + 2.1 * (l * math.cos(a) + f * math.sin(a))


def hcentre(s):
    f, u, _, _ = axes(); l = np.array([1.0, 0.0, 0.0])
    return centre(1.0, HT0) + u * (0.25 + 0.5 * math.sin(math.pi * s)) + f * HL * s + l * 1.2 * math.sin(2 * math.pi * 0.8 * s)


def hnormal(s):
    f, u, _, _ = axes(); l = np.array([1.0, 0.0, 0.0])
    a = math.radians(28) * math.sin(2 * math.pi * 0.9 * s + 0.7); b = 2 * math.pi * 0.55 * s + 0.8      # (tipped over diagonally, now this way now that)
    m = u * math.cos(a) + (f * math.cos(b) + l * math.sin(b)) * math.sin(a); return m / np.linalg.norm(m)


def hpoint(s, st):
    f, u, _, _ = axes(); l = np.array([1.0, 0.0, 0.0]); m = hnormal(s)
    psi = math.radians(PSI0 + HTURN(s * HDUR)) + st[4]
    D = l * math.cos(psi) + f * math.sin(psi); D = D - (D @ m) * m; D /= np.linalg.norm(D)
    R = 2.25 * st[2] * (1 + 0.15 * s) * (0.94 + 0.06 * math.sin(2 * math.pi * 2.3 * s))
    return hcentre(s) + R * D + m * st[5]


def hframe(s, st):
    e = 1e-4; T = hpoint(s + e, st) - hpoint(s - e, st); T /= np.linalg.norm(T)
    n = hnormal(s); N0 = n - (n @ T) * T; N0 /= np.linalg.norm(N0)
    tw = 2 * math.pi * st[8] * s * 3 + math.radians(25) * math.sin(2 * math.pi * 3.9 * s + st[4])
    N = math.cos(tw) * N0 + math.sin(tw) * np.cross(T, N0)
    return np.stack([np.cross(N, T), N, T], axis=1)


TILT = {}                 # (main leans its face in toward the rings' axis: its bends run partly out of its plane, so its joins don't kink)


def frame(s, t, st):
    """The card's axes at s: across the ribbon (x), its face (y), along the curve (z); turning over along the ribbon."""
    e = 1e-3; T = point(s + e, t, st) - point(s - e, t, st); T /= np.linalg.norm(T)
    n = ring_axes(s, t)[2]
    N0 = n - (n @ T) * T; N0 /= np.linalg.norm(N0)
    tw = 2 * math.pi * st[8] * s + math.radians(25) * math.sin(2 * math.pi * 1.3 * s + st[4]) + TILT.get(st[0], 0.0)
    N = math.cos(tw) * N0 + math.sin(tw) * np.cross(T, N0)
    X = np.cross(N, T)
    return np.stack([X, N, T], axis=1)


def _eulers(R):
    b = -math.asin(max(-1.0, min(1.0, R[2, 0]))); a = math.atan2(R[2, 1], R[2, 2]); c = math.atan2(R[1, 0], R[0, 0])
    e1 = [-math.degrees(a), -math.degrees(b), math.degrees(c)]
    e2 = [-(math.degrees(a) + 180), -(180 - math.degrees(b)), math.degrees(c) + 180]   # (the other angles giving the same turn)
    return e1, e2


def euler(R, near=None):
    """(rx, ry, rz) for rig._rot (Rz . Ry . Rx of -rx, -ry, rz) giving R; of its two forms, the one nearest `near`."""
    best = None
    for e in _eulers(R):
        if near is not None: e = [x + 360 * round((p - x) / 360) for x, p in zip(e, near)]
        dd = 0 if near is None else sum((x - p) ** 2 for x, p in zip(e, near))
        if best is None or dd < best[0]: best = (dd, e)
    return best[1]


def _ang(A, B): return math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(A.T @ B) - 1) / 2))))


# the knot: new threads of water winding in, each from well out, round and round, onto a ball by the spear's point -
# each round a great circle whose axis drifts as it goes, so the turns cross every way, like thread wound into a ball
KSTRANDS = [  # (name, cards, width, strip, delay, seed)
    ("k0", 48, 0.55, "main", 0.00, 1), ("k1", 36, 0.45, "main", 0.08, 2), ("k2", 44, 0.34, "second", 0.12, 3), ("k3", 36, 0.34, "second", 0.22, 4),
    ("k4", 32, 0.24, "second", 0.30, 5), ("k5", 32, 0.24, "second", 0.37, 6), ("k6", 28, 0.13, "thread", 0.44, 7), ("k7", 28, 0.13, "thread", 0.50, 8),
    ("kl0", 40, 0.42, "main", 0.05, 9), ("kl1", 36, 0.30, "second", 0.25, 10), ("kl2", 32, 0.15, "thread", 0.40, 11)]
# (some of the horizontal waves run on into it: these threads begin where those waves ended, at the spear's point, and
#  sweep round in front of the wielder into the knot - the rest of those waves breaking where they lie)
FEED = {"k0": "hmain", "k2": "hsecond"}; UF = 0.3
# (and not all of it is drawn tight: a few looser loops of it wheel round further out, slower)
LOOSE = {"kl0": (2.4, 1.1), "kl1": (2.9, 0.9), "kl2": (2.2, 1.3)}           # (radius, turns)
def kspinf(name): return 0.35 if name in LOOSE else 0.6 if name in FEED else 1.0
def kdrift(t):                                  # (the whole of it moving on ahead a little as it gathers, the wielder with it)
    f, _, _, _ = axes(); x = min(max((t - KNOT[0]) / (EMERGE[0] - KNOT[0]), 0.0), 1.0); return f * 1.8 * x * x * (3 - 2 * x)
KSC = 0.82                                   # (the knot, a little smaller than it was drawn)
KDRAW = 0.6                                  # (how long each thread takes to wind in)
def kgather(name, t):                            # (how far each thread has drawn in: it comes in wide and faint, gathering, and tightens)
    d = [k[4] for k in KSTRANDS if k[0] == name][0]; x = min(max((t - KNOT[0] - d + 0.1) / (KDRAW + 0.5), 0.0), 1.0); return x * x * (3 - 2 * x)
def khub(): return hcentre(1.0)
def kcentre():
    f, u, _, _ = axes(); l = np.array([1.0, 0.0, 0.0]); a = math.radians(PSIK)
    return khub() + RK * (l * math.cos(a) + f * math.sin(a)) + u * 0.1
def _kparams(seed):
    g = np.random.default_rng(seed * 7 + 3)
    a0 = g.normal(size=3); a0 /= np.linalg.norm(a0); b = g.normal(size=3); b -= (b @ a0) * a0; b /= np.linalg.norm(b)
    return dict(a0=a0, b=b, turns=g.uniform(1.7, 2.5), prec=math.radians(g.uniform(60, 120)), ph=g.uniform(0, 2 * math.pi),
                rin=g.uniform(0.85, 1.2), rout=g.uniform(2.4, 3.1), wob=g.uniform(0, 2 * math.pi))
KP = {k[0]: _kparams(k[5]) for k in KSTRANDS}
def _rotv(v, k, a): return v * math.cos(a) + np.cross(k, v) * math.sin(a) + k * (k @ v) * (1 - math.cos(a))
def kpoint(name, u):
    if name in FEED and u < UF:                  # (from the end of the wave it runs on from, round into the knot)
        st = HSD[FEED[name]]; P0 = hpoint(1.0, st); T0 = hpoint(1.0, st) - hpoint(0.995, st); T0 /= np.linalg.norm(T0)
        P1 = _kspiral(name, UF); T1 = _kspiral(name, UF + 1e-4) - _kspiral(name, UF - 1e-4); T1 /= np.linalg.norm(T1)
        c = np.linalg.norm(P1 - P0) * 1.3; x = u / UF
        h00, h10, h01, h11 = 2 * x ** 3 - 3 * x ** 2 + 1, x ** 3 - 2 * x ** 2 + x, -2 * x ** 3 + 3 * x ** 2, x ** 3 - x ** 2
        return h00 * P0 + h10 * c * T0 + h01 * P1 + h11 * c * T1
    return _kspiral(name, u)
def _kspiral(name, u):
    q = KP[name]
    if name in LOOSE:
        R, tn = LOOSE[name]; ax = _rotv(q["a0"], q["b"], 0.5 * q["prec"] * u)
        ref = np.array([0.0, 1.0, 0.0]) if abs(ax[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
        e1 = np.cross(ax, ref); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1); ph = q["ph"] + 2 * math.pi * tn * u
        d = math.cos(ph) * e1 + math.sin(ph) * e2
        return kcentre() + R * (1 + 0.25 * math.sin(2 * math.pi * 1.5 * u + q["wob"])) * klobe(d) * d + ax * 0.5 * math.sin(2 * math.pi * u)
    ax = _rotv(q["a0"], q["b"], q["prec"] * u)
    ref = np.array([0.0, 1.0, 0.0]) if abs(ax[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(ax, ref); e1 /= np.linalg.norm(e1); e2 = np.cross(ax, e1)
    ph = q["ph"] + 2 * math.pi * q["turns"] * u; w = 1 - min(u / 0.45, 1.0)
    d = math.cos(ph) * e1 + math.sin(ph) * e2
    rad = q["rin"] * klobe(d) * (1 + 0.07 * math.sin(2 * math.pi * 3 * u + q["wob"])) + (q["rout"] - q["rin"]) * w * w
    return kcentre() + rad * d
KN1 = np.array([0.55, 0.62, -0.56]) / np.linalg.norm([0.55, 0.62, -0.56]); KN2 = np.array([-0.7, 0.2, -0.68]) / np.linalg.norm([-0.7, 0.2, -0.68])
def klobe(d):                                    # (not a ball: drawn out one way, pinched another, lumped - a shape of its own)
    a = d @ KN1; b = d @ KN2; c = math.atan2(d @ np.cross(KN1, KN2), b)
    return 1 + 0.42 * (a * a - 0.33) - 0.18 * (b * b - 0.33) + 0.14 * math.cos(3 * c + 0.6) * (1 - a * a)
def kdeform(t):                                  # (and it moves: swelling one way and drawing in another, its axes wheeling, as it turns)
    x = max(0.0, t - KNOT[0])
    p1, p2 = 1.7 * x + 0.3, 1.1 * x + 1.2
    A = np.array([[math.cos(p1), -math.sin(p1), 0], [math.sin(p1), math.cos(p1), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, math.cos(p2), -math.sin(p2)], [0, math.sin(p2), math.cos(p2)]])
    S = np.diag([1 + 0.3 * math.sin(4.2 * x), 1 - 0.22 * math.sin(4.2 * x + 1.1), 1 + 0.2 * math.sin(3.1 * x + 2.3)])
    return A @ S @ A.T
def kframe_t(R0, M):
    T = M @ R0[:, 2]; T /= np.linalg.norm(T); N = M @ R0[:, 1]; N -= (N @ T) * T; N /= np.linalg.norm(N)
    return np.stack([np.cross(N, T), N, T], axis=1)
def kframe(name, u):
    e = 1e-4; T = kpoint(name, u + e) - kpoint(name, u - e); T /= np.linalg.norm(T)
    N = kpoint(name, u) - kcentre(); N -= (N @ T) * T; N /= np.linalg.norm(N)
    return np.stack([np.cross(N, T), N, T], axis=1)
def khi(name, t):
    d = [k[4] for k in KSTRANDS if k[0] == name][0]; return _draw((t - KNOT[0] - d) / KDRAW)
def klo(name, t):                                # (the far end drawn in after it: the thread tightening onto the ball)
    if name in LOOSE: return 0.0
    d = [k[4] for k in KSTRANDS if k[0] == name][0]; x = min(max((t - KNOT[0] - d - 0.3) / (KDRAW + 0.2), 0.0), 1.0); return 0.42 * x * x * (3 - 2 * x)
def kspin(t):                                    # (the knot turning: faster as it tightens, slowing as the dragon comes out of it)
    x = max(0.0, t - KNOT[0]); return math.radians(150 * x + 40 * min(x, 1.4) ** 2)
def kRy(t, k=1.0):
    th = kspin(t) * k; return np.array([[math.cos(th), 0, math.sin(th)], [0, 1, 0], [-math.sin(th), 0, math.cos(th)]])
def kxf(name, P, t, u=1.0):                      # (a point of the thread as drawn, where it is at t: turned, reshaped, moved on, flung out)
    K = kcentre(); bb = kburst(t); e = kgather(name, t)
    cf = 1 + (0.6 if name in LOOSE else 1.3) * (1 - e); sw = kRy(0.0) if e >= 1 else np.array([[math.cos(-1.1 * (1 - e)), 0, math.sin(-1.1 * (1 - e))], [0, 1, 0], [-math.sin(-1.1 * (1 - e)), 0, math.cos(-1.1 * (1 - e))]])
    Q = K + kRy(t, kspinf(name)) @ kdeform(t) @ sw @ (P - K) * cf * KSC * (1 + 1.6 * bb) + np.array([0.0, -0.5, 0.0]) * (1 - e) + np.array([0.0, 0.6, 0.0]) * bb * bb + kdrift(t)
    if name in FEED and u < UF:                  # (where it runs on from the wave it stays put: it is only the knot that turns)
        w = (u / UF) ** 1.5; Q = P + (Q - P) * max(w, bb)
    return Q
def kburst(t): x = min(max((t - KBURST[0]) / KBURST[1], 0.0), 1.0); return 1 - (1 - x) ** 2


def _segs(st):
    n, s0 = st[1], st[7]
    return [(s0 + (1 - s0) * i / n, (1 - s0) / n) for i in range(n)]


COLS = {"main": (0, 16, 16), "second": (32, 40, 8), "thread": (48, 52, 4)}     # (front column, back column, width)


def _uv(st, i, n):
    """Card i of n takes the i-th stretch of its ribbon's strip (and the bit it overlaps its neighbours by): the painting
    runs on unbroken from card to card. The up face is the front; its v runs from +z, so it is given flipped."""
    if DEBUG:
        row = st[10]; return {"up": {"uv": [0, row * 16], "uv_size": [16, 8]}, "down": {"uv": [16, row * 16], "uv_size": [16, 8]}}
    fu, bu, w = COLS[st[0]]; vh = TEXH / n; v0 = max(0.0, i * vh - 0.04 * vh); v1 = min(TEXH, (i + 1) * vh + 0.04 * vh)
    return {"up": {"uv": [fu, round(v1, 3)], "uv_size": [w, -round(v1 - v0, 3)]}, "down": {"uv": [bu, round(v0, 3)], "uv_size": [w, round(v1 - v0, 3)]}}


def geometry():
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    for st in STRANDS:
        name, _, _, wid = st[:4]; row = st[10]; segs = _segs(st)
        for i, (s, ds) in enumerate(segs):
            ln = np.linalg.norm(point(s + ds, 0.5, st) - point(s, 0.5, st)) * 16      # (a card as long as its stretch of curve)
            w = wid * 16                                                                 # (one width all along, so the strands run on unbroken from card to card: the painting narrows its ends)
            bones.append({"name": f"{name}{i}", "parent": "root", "pivot": [0, 0, 0], "cubes": [{
                "origin": [-w / 2, -0.05, -0.04 * ln], "size": [w, 0.1, ln * 1.08],
                "uv": _uv(st, i, len(segs))}]})
    for st in HSTRANDS:
        name, _, _, wid = st[:4]; segs = _segs(st); base = name[1:]
        for i, (s, ds) in enumerate(segs):
            ln = np.linalg.norm(hpoint(s + ds, st) - hpoint(s, st)) * 16; w = wid * 16
            bones.append({"name": f"{name}{i}", "parent": "root", "pivot": [0, 0, 0], "cubes": [{
                "origin": [-w / 2, -0.05, -0.04 * ln], "size": [w, 0.1, ln * 1.08], "uv": _uv(SD[base], i, len(segs))}]})
    for name, n, wid, base, _, _ in KSTRANDS:
        for i in range(n):
            ln = np.linalg.norm(kpoint(name, (i + 1) / n) - kpoint(name, i / n)) * 16; w = wid * 16
            bones.append({"name": f"{name}_{i}", "parent": "root", "pivot": [0, 0, 0], "cubes": [{
                "origin": [-w / 2, -0.05, -0.04 * ln], "size": [w, 0.1, ln * 1.12], "uv": _uv(SD[base], i, n)}]})
    for name, (u, v, cw) in CAPS.items():                                          # (the head breaking: two crossed cards of foam)
        st = SD[name]; w = st[3] * 16 * 1.25; lc = 0.6 * 16
        for k in range(2):
            bones.append({"name": f"{name}_cap{k}", "parent": "root", "pivot": [0, 0, 0], "cubes": [{
                "origin": [-w / 2, -0.05, -0.35 * lc], "size": [w, 0.1, lc],
                "uv": {"up": {"uv": [u, v], "uv_size": [cw, cw]}, "down": {"uv": [u, v + 2 * cw], "uv_size": [cw, -cw]}}}]})
    for j, (s0, ds, w) in enumerate(_crests()):                                    # (main's crest: a wall of water curling over its outer edge)
        ln = np.linalg.norm(point(s0 + ds, 0.5, SD["main"]) - point(s0, 0.5, SD["main"])) * 16
        n = len(_crests()); vh = TEXH / n; v0 = max(0.0, j * vh - 0.04 * vh); v1 = min(TEXH, (j + 1) * vh + 0.04 * vh); cw = CREST[2]
        bones.append({"name": f"crest{j}", "parent": "root", "pivot": [0, 0, 0], "cubes": [{
            "origin": [-CRW * 16, -0.05, -0.04 * ln], "size": [CRW * 16, 0.1, ln * 1.08],
            "uv": {"up": {"uv": [CREST[0], round(v1, 3)], "uv_size": [cw, -round(v1 - v0, 3)]},
                   "down": {"uv": [CREST[1], round(v0, 3)], "uv_size": [cw, round(v1 - v0, 3)]}}}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.bw.azure_coil", "texture_width": TEX, "texture_height": TEX if DEBUG else TEXH,
                        "visible_bounds_width": 80, "visible_bounds_height": 24, "visible_bounds_offset": [0, 4, 0]},
        "bones": bones}]}


def _lerp(a, b, f): return [x + (y - x) * f for x, y in zip(a, b)]


SD = {st[0]: st for st in STRANDS}
HSD = {st[0]: st for st in HSTRANDS}
FINE = sorted(set(TIMES) | {round(DRAIN[0] + k * 0.025, 3) for k in range(int(DRAIN[1] / 0.025) + 1)} | {round(k * 0.025, 3) for k in range(int(TH / 0.025) + 1)})   # (closer keys while it drives down)
CREST_ON = False                                                                # (a row of crest cards on main: tried; flat plates on a curve read as broken blocks, so its rim is painted as thin lines instead)
CRW = 0.15                                                                      # (the crest's height, blocks)
CREST = (96, 104, 8)                                                            # (its strip: front column, back column, width)


def _crests():
    st = SD["main"]; segs = _segs(st)
    return [(segs[3 * j][0], 3 * segs[0][1], st[3]) for j in range(len(segs) // 3)] if CREST_ON else []


def _keys(F, P, times=None):
    """Rotation and position keys for a card whose turn is F(t) and place P(t): on the 0.05 grid, and between any two keys
    whose straight blend strays from the true turn by over 2 degrees, a key more."""
    keys = []; prev = None
    for t in times or TIMES:
        e = euler(F(t), prev); keys.append((t, e)); prev = e
    for _ in range(9):
        out = [keys[0]]
        for (t0, e0), (t1, e1) in zip(keys, keys[1:]):
            tm = (t0 + t1) / 2; em = _lerp(e0, e1, 0.5)
            if _ang(_rot(*em), F(tm)) > 2.5 and t1 - t0 > 0.0002: out.append((tm, euler(F(tm), em)))
            out.append((t1, e1))
        keys = out
    w = max([_ang(_rot(*_lerp(e0, e1, 0.5)), F((t0 + t1) / 2)) for (t0, e0), (t1, e1) in zip(keys, keys[1:])])
    rot = {f"{t:.4f}": [round(x, 1) for x in e] for t, e in keys}
    pos = {f"{t:.4f}": [round(x, 2) for x in P(t) * 16 * FX] for t, _ in keys}
    return rot, pos, [t for t, _ in keys], w


def _curl(t, s):
    """How far main's crest has curled over at s (degrees): rising as the head passes, holding, relaxing as it drains."""
    t0 = head_inv(s) + 0.02; a = 20 + 80 * _ease_out((t - t0) / 0.15)
    return a - 70 * _ph(t, *GATHER)


def _crest_frame(s, t, w):
    F = frame(s, t, SD["main"]); X, N, T = F[:, 0], F[:, 1], F[:, 2]; a = math.radians(_curl(t, s))
    Xc = -X * math.cos(a) + N * math.sin(a); Nc = np.cross(T, Xc)
    return np.stack([Xc, Nc, T], axis=1)


def animation():
    bones = {}; worst = 0
    for st in STRANDS:
        name = st[0]; lag = st[6]
        for i, (s, ds) in enumerate(_segs(st)):
            sm = s + ds / 2
            rot, pos, kt, w = _keys(lambda t: frame(sm, t, st), lambda t: point(s, t, st), FINE); worst = max(worst, w)
            # shown: growing from its back edge as the head runs past it, thinning away as the tail drains past it
            ln0 = np.linalg.norm(point(s + ds, 0.5, st) - point(s, 0.5, st))
            def scale(t):
                g = min(max((head(t - lag) - s) / ds, 0.0), 1.0); th = min(max((s - tail(t - lag)) / 0.18, 0.0), 1.0)
                k = np.linalg.norm(point(s + ds, t, st) - point(s, t, st)) / ln0               # (as long as its stretch of curve is now: no gaps as the rings open)
                return [round(th, 3), 1, round(g * k, 3)] if g > 0 and th > 0 else [0, 0, 0]
            ts = sorted(set(kt) | {head_inv(s + ds * q) + lag for q in (0.0, 0.25, 0.5, 0.75, 1.0)} | {tail_inv(s - 0.18) + lag, tail_inv(s - 0.09) + lag, tail_inv(s) + lag,
                         head_inv(s) + lag - 0.001, tail_inv(s) + lag + 0.001})      # (drawn out as one unbroken stroke: its growing edge keeps pace with the point)
            bones[f"{name}{i}"] = {"position": pos, "rotation": rot, "scale": {f"{t:.4f}": scale(t) for t in ts if 0 <= t <= END}}
    # the heads breaking: riding the head along the curve, growing as it runs, bursting and gone as it arrives
    for name in CAPS:
        st = SD[name]; lag = st[6]; s0 = st[7]
        hs = lambda t: s0 + (1 - s0) * head(t - lag) - 0.004
        ta = lag + TH
        for k in range(2):
            def F(t, k=k):
                M = frame(max(hs(t), s0 + 0.01), t, st)
                return M if k == 0 else np.stack([M[:, 1], -M[:, 0], M[:, 2]], axis=1)
            dense = sorted({round(x * 0.005, 4) for x in range(int((ta + 0.21) / 0.005) + 1)} | set(TIMES))   # (it runs fast: keys closer)
            rot, pos, kt, w = _keys(F, lambda t: point(max(hs(t), s0 + 0.01), t, st), [t for t in dense if t <= END]); worst = max(worst, w)
            def scale(t):
                if t < lag + 0.02 or t >= ta + 0.06: return [0, 0, 0]
                g = 0.6 + 0.4 * min((t - lag) / TH, 1.0) if t <= ta else 1.0 + 0.2 * min((t - ta) / 0.05, 1.0)
                f = 1.0 if t <= ta else max(0.0, 1 - ((t - ta) / 0.06) ** 2)
                return [round(g * f, 3), round(g * f, 3), round(g * (0.5 + 0.5 * f), 3)]
            ts = sorted(set(kt) | {lag + 0.0199, lag + 0.02, ta, ta + 0.02, ta + 0.04, ta + 0.0599, ta + 0.06})
            bones[f"{name}_cap{k}"] = {"position": pos, "rotation": rot, "scale": {f"{t:.4f}": scale(t) for t in ts if 0 <= t <= END}}
    # main's crest: hinged on its outer edge, curling over
    st = SD["main"]
    for j, (s, ds, wd) in enumerate(_crests()):
        sm = s + ds / 2; hw = wd * 0.5 * 0.0
        def P(t, s=s, sm=sm, wd=wd):
            F = frame(sm, t, st); return point(s, t, st) - F[:, 0] * wd / 2 * 1.0
        rot, pos, kt, w = _keys(lambda t: _crest_frame(sm, t, wd), P); worst = max(worst, w)
        ln0 = np.linalg.norm(point(s + ds, 0.5, st) - point(s, 0.5, st))
        def scale(t, s=s, ds=ds, ln0=ln0):
            g = min(max((head(t) - s) / ds, 0.0), 1.0); th = min(max((s - tail(t)) / 0.18, 0.0), 1.0)
            k = np.linalg.norm(point(s + ds, t, st) - point(s, t, st)) / ln0
            return [round(th * (0.6 + 0.4 * g), 3), 1, round(g * k, 3)] if g > 0 and th > 0 else [0, 0, 0]
        ts = sorted(set(kt) | {head_inv(s), head_inv(s + ds), tail_inv(s - 0.18), tail_inv(s), head_inv(s) - 0.001, tail_inv(s) + 0.001})
        bones[f"crest{j}"] = {"position": pos, "rotation": rot, "scale": {f"{t:.4f}": scale(t) for t in ts if 0 <= t <= END}}
    for st in HSTRANDS:
        name, lag = st[0], st[6]
        for i, (s, ds) in enumerate(_segs(st)):
            sm = s + ds / 2; e = euler(hframe(sm, st)); P0 = hpoint(s, st)
            def scale(t, s=s, ds=ds, lag=lag):
                g = min(max((hhead(t - lag) - s) / ds, 0.0), 1.0); th = min(max((s - htail(t - lag)) / 0.12, 0.0), 1.0)
                return [round(th, 3), 1, round(g, 3)] if g > 0 and th > 0 else [0, 0, 0]
            a = HT0 + lag + s * HDUR; b = HD[0] + lag + s * HD[1]
            ts = sorted({0.0, a - 0.001, a, a + ds * HDUR * 0.5, a + ds * HDUR, b - 0.12 * HD[1], b - 0.06 * HD[1], b, b + 0.001, END})
            bones[f"{name}{i}"] = {"position": [round(x, 2) for x in P0 * 16 * FX], "rotation": [round(x, 1) for x in e], "scale": {f"{t:.4f}": scale(t) for t in ts if 0 <= t <= END}}
    # the knot: each card set where its stretch of thread lies, the whole turning about the knot's middle; shown as the
    # thread winds in past it, thinned away as its far end is drawn in; then flung out and gone as it bursts
    K = kcentre()
    for name, n, wid, base, dl, _ in KSTRANDS:
        for i in range(n):
            u0, u1 = i / n, (i + 1) / n; P0 = kpoint(name, u0) - K; R0 = kframe(name, (u0 + u1) / 2)
            ta, tb = KNOT[0] + dl, KNOT[0] + dl + KDRAW
            kt = sorted({round(KNOT[0] + q * 0.075, 3) for q in range(int((END - KNOT[0]) / 0.075) + 1)} | {round(KBURST[0] + KBURST[1] * q / 6, 4) for q in range(7)})
            kt = [t for t in kt if t <= END]
            pos, rot = {"0.0000": [round(x, 2) for x in (K + P0) * 16 * FX]}, {}; prev = None
            for t in kt:
                Q = kxf(name, K + P0, t, u0); Q1 = kxf(name, kpoint(name, u1), t, u1); Tq = Q1 - Q; Tq /= (np.linalg.norm(Tq) or 1.0)
                Nq = kRy(t, kspinf(name)) @ kdeform(t) @ R0[:, 1]   # (near enough: the gathering swirl is slight)
                if name in FEED and u0 < UF: w_ = max((u0 / UF) ** 1.5, kburst(t)); Nq = R0[:, 1] + (Nq - R0[:, 1]) * w_
                Nq = Nq - (Nq @ Tq) * Tq; Nq /= (np.linalg.norm(Nq) or 1.0)
                ee = euler(np.stack([np.cross(Nq, Tq), Nq, Tq], axis=1), prev); prev = ee
                pos[f"{t:.4f}"] = [round(x, 2) for x in Q * 16 * FX]; rot[f"{t:.4f}"] = [round(x, 1) for x in ee]
            rot["0.0000"] = rot[f"{kt[0]:.4f}"]
            def scale(t, name=name, u0=u0, u1=u1):
                g = min(max((khi(name, t) - u0) / (u1 - u0), 0.0), 1.0); th = min(max((u0 - klo(name, t)) / 0.06, 0.0), 1.0)
                fd = 1 - kburst(t)
                ge = 0.3 + 0.7 * kgather(name, t)          # (thin and faint as it comes in, thickening as it gathers)
                return [round(th * fd * ge, 3), round(0.5 + 0.5 * ge, 3), round(g * (0.6 + 0.4 * fd), 3)] if g > 0 and th > 0 and fd > 0.02 else [0, 0, 0]
            # (the times its front edge passes and its far end is drawn in)
            def inv(fn, v, lo=KNOT[0], hi=KBURST[0]):
                for _ in range(40):
                    m = (lo + hi) / 2
                    if fn(m) < v: lo = m
                    else: hi = m
                return (lo + hi) / 2
            tg0 = inv(lambda t: khi(name, t), u0); tg1 = inv(lambda t: khi(name, t), u1)
            ts = {0.0, tg0 - 0.001, tg0, (tg0 + tg1) / 2, tg1, END} | set(kt)
            if klo(name, KBURST[0]) > u0: tl = inv(lambda t: klo(name, t), u0); ts |= {inv(lambda t: klo(name, t), u0 - 0.06), (tl + inv(lambda t: klo(name, t), u0 - 0.06)) / 2, tl, tl + 0.001}
            bones[f"{name}_{i}"] = {"position": pos, "rotation": rot, "scale": {f"{t:.4f}": scale(t) for t in sorted(ts) if 0 <= t <= END}}
    animation.worst = worst
    # turned to face the way it was cast, whatever the entity's own body is turned to (a body turns slowly after a spawn,
    # so it can't be trusted): the root is set to the cast yaw less the body's
    face = {"loop": True, "bones": {"root": {"rotation": [0, "query.property('bw:yaw') - query.body_y_rotation", 0],
                                             "scale": "query.property('bw:fit')"}}}          # (drawn in, the whole of it, to fit where there is room: coil.js)
    return {"format_version": "1.8.0", "animations": {"animation.bw.azure_coil.coil": {"animation_length": END, "bones": bones}, "animation.bw.azure_coil.face": face}}


def texture():
    return _debug_texture() if DEBUG else _paint()


def _debug_texture():
    img = np.zeros((TEX, TEX, 4), np.uint8); img[..., 3] = 255
    cols = [((70, 200, 245), (16, 50, 140)), ((245, 150, 40), (130, 70, 20)), ((250, 250, 250), (150, 150, 160))]
    for r, (front, back) in enumerate(cols):
        img[r * 16:r * 16 + 8, 0:16, :3] = front; img[r * 16:r * 16 + 8, 16:32, :3] = back
        for c in (0, 15, 16, 31): img[r * 16:r * 16 + 8, c, :3] = 10   # (a dark line down each long edge: the ribbon's edges read)
    return Image.fromarray(img, "RGBA")


# The painting, in the Azure Dragon cut's own manner (its palette, waterstyle.py), drawn afresh for a ribbon: across the
# ribbon (x, 0 at its lit edge) an ink line, a white line, a cyan line, then thin strands of royal blue and navy running
# along it (y, toward the head) with deep-navy gaps between, a broken cyan glint here and there; past 0.7 of the width the
# water splits into fingers that end at staggered points, and every so often a lip curls over downstream with a white
# foam cap - the water breaking. Clumps of foam (the cut's own scalloped clumps, flat white, a blue hole or two, an ink
# ring) wrap round it, closer together toward the head, which breaks into a mass of them; the tail splinters into strands.
from waterstyle import INK, NAVY, DARK, BASE, HI, SKYC, WHITE, FOAMSH, _noise
DEEP = (6, 19, 48)


def _grid(W, H_):
    yy, xx = (np.mgrid[0:H_ * K, 0:W * K].astype(float) + 0.5) / K
    return yy, xx


def _clump(xx, yy, cx, cy, r, sc, q):
    d = np.hypot(xx - cx, yy - cy); th = np.arctan2(yy - cy, xx - cx)
    return d < r * (0.82 + 0.18 * np.abs(np.sin(th * sc / 2 + q)) ** 0.35)


def _ring(m):
    g = m.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): g |= np.roll(np.roll(m, dy, 0), dx, 1)
    return g & ~m


def _foam(img, xx, yy, M, rng, holes=(1, 2), back=False):
    """Lay a mass of foam (mask M): flat white, a pale shade only along its downstream rim, a blue hole or two, an ink ring."""
    img[M, :3] = WHITE; img[M, 3] = 255
    rim = M & ~np.roll(M, -1, 0); rim |= np.roll(rim, -1, 0) & M
    img[rim, :3] = FOAMSH
    ys, xs_ = np.nonzero(M)
    if len(ys):
        for _ in range(rng.randint(*holes)):
            j = rng.randrange(len(ys)); hx, hy = xx[ys[j], xs_[j]], yy[ys[j], xs_[j]]; hr = 0.6 + 0.5 * rng.random()
            h = (((xx - hx) / hr) ** 2 + ((yy - hy) / (hr * 1.6)) ** 2 < 1) & M & ~rim
            img[h, :3] = BASE
    R = _ring(M); img[R, :3] = INK; img[R, 3] = 255


def _stroke(M, pts, H_, W):
    """Set the painted pixels a thin line through `pts` (texel x, y; densely sampled) passes over."""
    ix = np.clip((pts[:, 0] * K).astype(int), 0, W * K - 1); iy = np.clip((pts[:, 1] * K).astype(int), 0, H_ * K - 1)
    ok = (pts[:, 0] >= 0) & (pts[:, 0] < W) & (pts[:, 1] >= 0) & (pts[:, 1] < H_)
    M[iy[ok], ix[ok]] = True


def _shard(x, y, ang, ln, wd, rng, H_, W, fork=True):
    """One shard of shattered water, as its own mask: a filled wedge from a root wd wide to a sharp tip ln away, bent
    once or twice by 25-40 degrees, sometimes forking (the cut's own claw-fingers of foam). Also gives its tip."""
    from PIL import Image as _I, ImageDraw as _D
    n = rng.randint(2, 3); pts = [(x, y)]; a = ang; seg = ln / n
    for k in range(n):
        if k: a += math.radians(rng.uniform(25, 40)) * rng.choice((-1, 1)) * 0.6
        pts.append((pts[-1][0] + seg * math.cos(a), pts[-1][1] + seg * math.sin(a)))
    im = _I.new("1", (W * K, H_ * K)); d = _D.Draw(im)
    def poly(pts, wd):
        L, R = [], []; n = len(pts) - 1
        for k, (px, py) in enumerate(pts):
            j0, j1 = max(k - 1, 0), min(k + 1, n); dx, dy = pts[j1][0] - pts[j0][0], pts[j1][1] - pts[j0][1]; dl = math.hypot(dx, dy) or 1
            w = wd / 2 * (1 - k / n) ** 0.8; L.append((px - dy / dl * w, py + dx / dl * w)); R.append((px + dy / dl * w, py - dx / dl * w))
        d.polygon([(u * K, v * K) for u, v in L + R[::-1]], fill=1)
    poly(pts, wd)
    if fork and rng.random() < 0.3 and n >= 2:
        fa = ang + math.radians(rng.uniform(25, 40)) * rng.choice((-1, 1)); fl = ln * rng.uniform(0.4, 0.6); mx, my = pts[1]
        poly([(mx, my), (mx + fl / 2 * math.cos(fa), my + fl / 2 * math.sin(fa)), (mx + fl * math.cos(fa), my + fl * math.sin(fa))], wd * 0.6)
    return np.array(im, bool), pts[-1], (x, y)


def _burst(roots, axis, S, n, rng, H_, W, chips=True):
    """A splash: shards rooted along `roots` (points on the crest, in order), each within 30 degrees of `axis` and at
    least 8 degrees from the others, roots 1.5 apart; most short, a few long; none hiding much of another, white
    kept under half its bounds. Gives the shards (masks, in drawing order) and chips flung past the long ones' tips."""
    out, chip, union, used_r, used_a = [], [], None, [], []
    for _ in range(n * 6):
        if len(out) >= n: break
        i = rng.randrange(len(roots)); rx, ry = roots[i]
        if any(math.hypot(rx - u, ry - v) < 1.5 for u, v in used_r): continue
        a = axis + math.radians(rng.uniform(-30, 30))
        if any(abs(a - b) < math.radians(8) for b in used_a): continue
        long_ = rng.random() < (0.7 if S > 1 else 1.0)                                       # (small fins: long shards only)
        ln = (rng.uniform(9, 14) * max(S, 0.8) / 1.3) if long_ else rng.uniform(5, 7)
        wd = rng.uniform(2.0, 2.4) if S <= 1 else rng.uniform(2.5, 3.0)
        M, tip, rt = _shard(rx, ry, a, ln, wd, rng, H_, W)
        if not M.any(): continue
        if union is not None and (M & union).sum() > 0.35 * M.sum(): continue
        U = M if union is None else (union | M)
        ys, xs_ = np.nonzero(U)
        if len(out) >= 2 and U.sum() > 0.45 * (np.ptp(ys) + 1) * (np.ptp(xs_) + 1): continue
        union = U; out.append((M, rt)); used_r.append((rx, ry)); used_a.append(a)
        if chips and long_ and len(chip) < 2 and rng.random() < 0.6:
            c, _, crt = _shard(tip[0] + 1.3 * math.cos(a), tip[1] + 1.3 * math.sin(a), a + rng.uniform(-0.4, 0.4), rng.uniform(2.5, 4), 1.6, rng, H_, W, False)
            chip.append((c, None))
    return out, chip


def _paint_shards(img, masks, front):
    """Each shard in turn, its own ink outline drawn after its fill, so every one stays separate over those before it."""
    for M, rt in masks:
        O = np.zeros_like(M)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): O |= np.roll(np.roll(M, dy, 0), dx, 1)
        O &= ~M
        O &= np.roll(M, 1, 1) | np.roll(M, -1, 0) | np.roll(np.roll(M, 1, 1), -1, 0)               # (ink on its outward and downstream sides only)
        if rt is not None:                                                                  # (its root left open, joining the crest line)
            H2, W2 = M.shape; yy_, xx_ = (np.mgrid[0:H2, 0:W2] + 0.5) / K
            O &= np.hypot(xx_ - rt[0], yy_ - rt[1]) > 1.6
        _put(img, M, WHITE if front else FOAMSH); _put(img, M & ~np.roll(M, 1, 0) & np.roll(M, -1, 0) & ~np.roll(M, -2, 0), HI if front else BASE)
        _put(img, O, INK)


def _despeck(img, region, front):
    """Ink left as lone specks, or swallowed in foam, taken out: a lone ink pixel takes the colour most of its lit
    neighbours have; ink with five or more foam neighbours becomes foam."""
    c = img[..., :3]; a = img[..., 3] > 0
    ink = (c == INK).all(-1) & a; LT = WHITE if front else FOAMSH; lt = (c == LT).all(-1) & a
    n8 = lambda M: sum(np.roll(np.roll(M, dy, 0), dx, 1).astype(int) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
    ni, nl = n8(ink), n8(lt)
    img[ink & region & (nl >= 5), :3] = LT
    lone = ink & region & (ni <= 1) & (nl < 5)
    if lone.any():
        ys, xs = np.nonzero(lone)
        for y, x in zip(ys, xs):
            nb = [tuple(c[(y + dy) % c.shape[0], (x + dx) % c.shape[1]]) for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                  if (dy or dx) and a[(y + dy) % c.shape[0], (x + dx) % c.shape[1]] and tuple(c[(y + dy) % c.shape[0], (x + dx) % c.shape[1]]) != tuple(INK)]
            if nb: img[y, x, :3] = max(set(nb), key=nb.count)
            else: img[y, x, 3] = 0


def _put(img, M, col, under=None):
    img[M, :3] = col; img[M, 3] = 255


def _strip(W, seed, nstr, front, kind):
    import random as _r
    rng = _r.Random(seed * 7 + (0 if front else 1)); H_ = TEXH; yy, xx = _grid(W, H_)
    img = np.zeros(yy.shape + (4,)); xs = xx / W
    LITE = WHITE if front else HI
    if kind == "thread":                                                              # a thin stream: ink, white line, cyan, royal blue, navy, ink
        img[..., 3] = 255
        for x0, x1, c in ((0, 0.5, INK), (0.5, 1.0, LITE), (1.0, 1.5, HI if front else BASE), (1.5, 2.5, BASE if front else NAVY), (2.5, 3.5, NAVY), (3.5, 4.0, INK)):
            img[(xx >= x0) & (xx < x1), :3] = c
        img[(xx >= 0.5) & (xx < 1.0) & (_noise(yy * 0.08, 1.0, seed) < 0.35), :3] = HI if front else BASE   # (its white line broken)
        img[(yy < 6 * _noise(xx * 0.5, 1.0, seed)) | (yy > H_ - 3), 3] = 0
        return img
    sz = W / 16                                                                       # (sizes below are for main's 16 wide)
    # where the water breaks: a curl every 20-30 along the rim, larger toward the head
    curls = []; v = 40 + rng.uniform(0, 10); big = W >= 16                           # (main curls; the narrow ribbon only throws spray)
    while v < H_ - 30:
        curls.append([v, 1 + 0.6 * (v / H_) ** 2, 0.0]); v += rng.uniform(28, 40) if big else rng.uniform(22, 34)
    # the foam's rhythm: a few great bursts (two or three toward the head, one midway), small ones, and plain lips between
    nc = len(curls); order = list(range(nc)); rng.shuffle(order)
    for j, c in enumerate(curls):
        c[2] = rng.choice((0.0, 0.0, 0.5, 0.6, 0.7, 0.8, 0.6, 0.0)) if big else rng.uniform(0.4, 0.7)
    if big:
        tail_ = [j for j in range(nc) if curls[j][0] > 0.65 * H_]; mid = [j for j in range(nc) if 0.35 * H_ < curls[j][0] < 0.6 * H_]
        for j in rng.sample(tail_, min(3, len(tail_))) + rng.sample(mid, min(1, len(mid))): curls[j][2] = rng.uniform(1.15, 1.35)
    # the outer edge, wavering, leaving a band outside it for the water breaking over
    EW = (0.6 if big else 0.8) * W
    e = EW * (1 + 0.06 * np.sin(yy * 0.045 + seed) + 0.05 * (_noise(yy * 0.03, 3.0, seed) - 0.5))
    rel = xx / EW
    # the body: strands winding along it (some broad, most thin), bending up into each curl at the rim
    m = 0.6 * (_noise(yy * 0.018, xs * 2, seed) - 0.5) + 0.35 * np.sin(yy * 0.017 + xs * 2.0 + seed)
    for vc, g, _ in (curls if big else []): m = m + 0.8 * np.exp(-((yy - vc) / 6) ** 2) * np.clip((rel - 0.8) / 0.15, 0, 1)
    k0 = rel * nstr * 2 + m; k = k0 + 0.35 * np.sin(2 * np.pi * 0.37 * k0)
    b = np.floor(k).astype(int); fr = k - b
    water = (xx < e) & (yy > 2)
    water &= yy > 90 * (1 - (1 - np.clip(rel, 0, 1)) ** 0.7) + 6 * _noise(b * 0.9 + 0.5, 2.0, seed + 4)          # (the tail: outer strands run out first)
    water &= yy < H_ - 6 - 22 * np.clip(rel, 0, 1) ** 1.2 - 4 * _noise(b * 1.1, 3.0, seed + 9)              # (the head likewise)
    img[..., 3] = np.where(water, 255, 0)
    tone = np.where(rel < 0.18, 0, np.where(rel < 0.55, 1, np.where(rel < 0.85, 2, 1)))
    pals = ([HI, BASE, BASE, BASE], [BASE, NAVY, BASE, BASE, NAVY, BASE], [NAVY, DARK, NAVY, BASE]) if front else \
           ([BASE, NAVY, BASE], [NAVY, DARK, NAVY, BASE], [DARK, NAVY, DARK])
    col = np.zeros(yy.shape + (3,))
    for ti, pal in enumerate(pals):
        sel = tone == ti; col[sel] = np.array(pal)[np.mod(b[sel] * 7 + seed, len(pal))]
    img[..., :3] = col
    seam = (fr < 0.16) & (_noise(yy * 0.05, b * 1.9, seed + 1) > 0.42) & (rel > 0.15) & water
    img[seam, :3] = DEEP if front else NAVY
    sn = _noise(yy * 0.07, b * 2.3, seed + 2)
    st_ = (np.abs(fr - 0.55) < 0.13 * np.clip((sn - 0.55) / 0.12, 0, 1)) & (rel > 0.12) & (rel < 0.9) & water   # (streaks thinning to their ends)
    img[st_, :3] = HI if front else BASE
    gl = (np.abs(fr - 0.5) < 0.12) & (_noise(yy * 0.11, b * 3.1, seed + 6) > 0.8) & (rel < 0.45) & water
    if front: img[gl, :3] = WHITE
    # the calm inner edge: ink, a white line, cyan, a broken cyan line a little in (unbroken itself)
    img[water & (xx >= 1.0) & (xx < 1.5), :3] = HI if front else BASE
    img[water & (xx >= 0.5) & (xx < 1.0), :3] = LITE
    img[water & (xx >= 2.0) & (xx < 2.5) & (_noise(yy * 0.06, 4.0, seed + 5) > 0.4), :3] = HI
    # ink round the water
    a = img[..., 3] > 0; out = a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))
    img[out, :3] = INK; img[:, 0][a[:, 0], :3] = INK
    # the outer rim: a broken thin line just inside it
    img[water & ~out & (xx > e - 1.0) & (xx <= e - 0.5) & (_noise(yy * 0.09, 5.0, seed + 7) > 0.3), :3] = LITE
    # the curls: each lip a long convex back rising out of the rim to a crest that hooks over downstream, its tip turned back
    # toward the rim over a dark hollow; a white line over its crest, foam bursting from the hook; spray from the crest
    Wt, Hi_, Dk, Ik, Sw, Sh = [np.zeros(yy.shape, bool) for _ in range(6)]
    SH, CH = [], []
    def ex(y): return float(e[min(max(int(y * K), 0), H_ * K - 1), 0])
    for vc, g, S in curls:
        ec = ex(vc)
        if not big:
            ln = rng.uniform(4, 7) * g; reach = W - ec - 0.8; tt = np.linspace(0, 1, 300)
            sp = np.stack([ec - 0.2 + max(reach, 0.3) * tt ** 1.5, vc - ln * tt], 1)
            _stroke(Sw, sp[:180], H_, W); _stroke(Sh, sp[180:], H_, W); _stroke(Ik, sp + [0.5, 0], H_, W)
            sh, ch = _burst([(ec - 0.3, vc + q * 0.8) for q in range(4)], math.radians(-60), S * 0.6, rng.randint(2, 3), rng, H_, W, False)
            SH += sh; continue
        Hh = (W - ec - 0.6) * rng.uniform(0.78, 0.9); rh = min(2.6, 0.55 * Hh) * min(g, 1.2); Lb = rng.uniform(18, 26) * g
        Cx = ec + Hh - rh
        tb = np.clip((yy - (vc - Lb)) / Lb, 0, 1) + 0.04 * (_noise(yy * 0.3, vc, seed) - 0.5)
        back = (yy >= vc - Lb) & (yy <= vc) & (xx >= ec - 1.5) & (xx <= ec + (Hh - rh) * np.sin(tb * np.pi / 2) + rh * tb ** 3)
        d = np.hypot(xx - Cx, yy - vc); thc = np.degrees(np.arctan2(yy - vc, xx - Cx))
        ring = (d < rh) & (d >= rh - 1.0) & (((thc >= -90) & (thc <= 150)))
        inner = np.hypot(xx - (Cx - 0.3), yy - (vc + 1.4)) < 0.8 * rh                                  # (the curl's mouth, open downstream)
        hollow = (d < rh - 1.0) & (yy >= vc - 0.4 * rh) & (xx >= ec - 1.0) & ~inner
        fill_ = (back | ring | (d < rh - 1.0) & (yy < vc - 0.4 * rh) & ~inner | hollow) & ~water
        img[fill_, :3] = col[fill_]; img[fill_, 3] = 255                                          # (the strands running on up into it)
        img[fill_ & st_, :3] = HI if front else BASE
        img[fill_ & back & (xx > ec + (Hh - rh) * np.sin(tb * np.pi / 2) + rh * tb ** 3 - 1.0) & (yy < vc - 0.5 * rh), :3] = HI if front else BASE   # (a light line along its back)
        img[hollow & fill_, :3] = DEEP
        sol = fill_ | water
        lo = fill_ & ~(np.roll(sol, 1, 0) & np.roll(sol, -1, 0) & np.roll(sol, 1, 1) & np.roll(sol, -1, 1))
        img[lo, :3] = INK
        cav = ring & fill_ & (np.roll(hollow, 1, 0) | np.roll(hollow, -1, 0) | np.roll(hollow, 1, 1) | np.roll(hollow, -1, 1))
        img[cav, :3] = INK                                                                         # (ink along the hook's inner edge only)
        th = np.radians(np.linspace(-90, 115, 300))
        hook = np.stack([Cx + (rh - 0.45) * np.cos(th), vc + (rh - 0.45) * np.sin(th)], 1)
        ys = np.linspace(vc - 0.45 * Lb, vc - rh, 120); tb_ = (ys - (vc - Lb)) / Lb
        crest = np.concatenate([np.stack([ec + (Hh - rh) * np.sin(tb_ * np.pi / 2) + rh * tb_ ** 3 - 0.45, ys], 1), hook])
        _stroke(Wt, crest, H_, W); _stroke(Wt, crest[:120] - [0.5, 0], H_, W)                     # (a two-pixel crest along the back)
        if S > 0:                                                                                 # (foam bursting from the hook, flung out and back)
            roots = [tuple(p) for p in hook[::12]]
            sh, ch = _burst(roots, math.radians(-55), S, rng.randint(10, 13) if S > 1.1 else rng.randint(2, 4), rng, H_, W)
            SH += sh; CH += ch
        ys = np.linspace(vc - Lb, vc - rh, 120); _stroke(Dk, np.stack([np.array([ex(y) for y in ys]) - 1.25, ys], 1), H_, W)
        # spray: from the crest's top, back along the rim and out from it
        ln = rng.uniform(4, 8) * g; reach = W - 0.6 - (Cx + rh)
        tt = np.linspace(0, 1, 300); x0, y0 = Cx + rh - 0.2, vc - 0.3 * rh
        sp = np.stack([x0 + max(reach, 0.3) * tt ** 2, y0 - ln * tt], 1)
        _stroke(Sw, sp[:180], H_, W); _stroke(Sh, sp[180:], H_, W); _stroke(Ik, sp + [0.5, 0], H_, W)
    # the head: strands ending staggered, a few small shards off the outermost
    sh, _ = _burst([(EW * (0.7 + 0.08 * q), H_ - 6 - 22 * (0.7 + 0.08 * q) ** 1.2 - 2) for q in range(4)], math.radians(70), 0.6, 3, rng, H_, W, False)
    SH += sh
    solid = img[..., 3] > 0
    Ik &= ~(Wt | Hi_ | Sw | Sh | solid)
    _put(img, Ik, INK); _put(img, Dk & water, DEEP if front else NAVY)
    _put(img, Hi_, HI if front else BASE); _put(img, Sh, HI if front else BASE); _put(img, Sw | Wt, LITE)
    _paint_shards(img, SH, front)
    _despeck(img, xx > e - 1.0, front)
    # nothing floating free: whatever is painted in the band outside the rim but doesn't join the water goes
    al = img[..., 3] > 0; reach_ = water.copy()
    for _ in range(400):
        g2 = reach_.copy()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): g2 |= np.roll(np.roll(reach_, dy, 0), dx, 1)
        g2 &= al
        if (g2 == reach_).all(): break
        reach_ = g2
    img[al & ~reach_, 3] = 0
    _paint_shards(img, CH, front)                                                                # (then the chips, flung loose on purpose)
    return img


def _cap(W, seed):
    """The head of a ribbon bursting: shards rooted at the card's back edge (on the strip's end), flung forward and out to
    the rim side (front toward the top), each outlined on its own."""
    import random as _r
    rng = _r.Random(seed); img = np.zeros((W * K, W * K, 4))
    roots = [(W * (0.3 + 0.06 * q), W - 1.0) for q in range(8)]
    sh, ch = _burst(roots, math.radians(-90 + 30), 1.3 * W / 24, 6, rng, W, W)
    _paint_shards(img, sh + ch, True)
    return img


def _crest_strip(W, seed, front):
    """Main's crest: the water's lip, its far edge (x 0) one thin broken white line, a cyan line under it, royal blue
    darkening to navy at the hinge, thin spray lines peeling off its edge."""
    import random as _r
    rng = _r.Random(seed + (0 if front else 5)); yy, xx = _grid(W, TEXH); img = np.zeros(yy.shape + (4,))
    edge = 1.6 + 0.9 * np.sin(yy * 0.19 + seed) + 0.6 * (_noise(yy * 0.05, 1.0, seed) - 0.5)
    body = (xx > edge) & (yy > 6) & (yy < TEXH - 10)
    img[body, 3] = 255
    img[body, :3] = BASE if front else NAVY
    img[body & (xx > 0.62 * W), :3] = NAVY if front else DARK
    st = (np.floor((xx - edge) * 1.1 + 2 * _noise(yy * 0.03, 2.0, seed)).astype(int) % 3 == 0) & body & (xx > edge + 1.6)
    img[st, :3] = NAVY if front else DARK
    img[body & (xx > edge + 0.5) & (xx < edge + 1.0), :3] = HI
    img[body & (xx <= edge + 0.5) & (_noise(yy * 0.1, 1.0, seed + 3) > 0.2), :3] = WHITE if front else HI
    a = img[..., 3] > 0; out = a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1))
    img[out & (xx > edge + 0.6), :3] = INK
    return img


CAPS = {"main": (64, 0, 32), "second": (64, 64, 24)}                                   # (head caps: u, v, size; front, the back below it)


def _paint():
    a = np.zeros((TEXH * K, TEX * K, 4))
    tex = os.path.join(os.path.dirname(__file__), "..", "RP", "textures", "particle")
    for name, nstr, seed in (("main", 8, 1), ("second", 4, 2), ("thread", 1, 3)):
        fu, bu, w = COLS[name]
        band = {"main": (58, 128), "second": (60, 100), "thread": None}[name]        # (main: the whole cut, foam and all; second: its inner strands)
        if band and os.path.exists(tex):
            a[:, fu * K:(fu + w) * K] = _strip_from(_unwrap_tiles(tex, w, *band), w, seed)
            a[:, bu * K:(bu + w) * K] = _strip_from(_unwrap_tiles(tex, w, *band, back=True), w, seed)
            continue
        a[:, fu * K:(fu + w) * K] = _strip(w, seed, nstr, True, name)
        a[:, bu * K:(bu + w) * K] = _strip(w, seed, nstr, False, name)
    a[:, CREST[0] * K:(CREST[0] + 8) * K] = _crest_strip(8, 5, True)
    a[:, CREST[1] * K:(CREST[1] + 8) * K] = _crest_strip(8, 5, False)
    for name, (u, v, w) in CAPS.items():
        c = _cap(w, 11 + len(name)); a[v * K:(v + w) * K, u * K:(u + w) * K] = c
        c2 = c.copy(); c2[(c2[..., :3] == WHITE).all(-1) & (c2[..., 3] > 0), :3] = FOAMSH   # (its back a shade darker)
        a[(v + w) * K:(v + 2 * w) * K, u * K:(u + w) * K] = c2
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def _unwrap_tiles(rp_tex, W, r0, r1, th0=-95.0, th1=25.0, back=False):
    """The Azure cut's own picture (its finished frames), unrolled: the crescent of water round the picture's middle laid
    out straight - inner calm edge at x 0, the foam breaking off its outer edge at x W - so the coil's ribbon is painted
    exactly as the cut is (as the slash's water: banded strands, white foam bursting off it, spray). Several frames and
    kinds of cut give the tiles, so it doesn't repeat."""
    tiles = []
    for name, frames in (("bw_el_stroke_azure_full", (5, 6)), ("bw_el_stroke_azure_twin_full", (6,)), ("bw_el_stroke_azure_great_full", (6,)), ("bw_el_stroke_azure_streak_full", (5,))):
        path = os.path.join(rp_tex, name + ".png")
        if not os.path.exists(path): continue
        im = np.array(Image.open(path).convert("RGBA")).astype(float)
        for fr in frames:
            pic = im[:, 256 * fr:256 * (fr + 1)]
            Wp = W * K; Lp = int(round(math.radians(th1 - th0) * (r0 + r1) / 2 * Wp / (r1 - r0)))
            yy, xx = np.mgrid[0:Lp, 0:Wp].astype(float)
            th = np.radians(th0 + (th1 - th0) * (yy + 0.5) / Lp)
            # (straightened: the crescent swells in its middle and thins to its ends, so across it, at each angle, it runs
            #  from its own inner edge to its own outer edge - the strands lie along the strip, not across it)
            A = pic[..., 3] > 0; gy, gx = np.mgrid[0:256, 0:256]; R_ = np.hypot(gx - 128, gy - 128); T_ = np.degrees(np.arctan2(gy - 128, gx - 128))
            angs = np.linspace(th0, th1, 60); ins, outs = [], []
            for a_ in angs:
                m = A & (np.abs(T_ - a_) < 3) & (R_ > 50)
                ins.append(np.percentile(R_[m], 3) if m.sum() > 10 else r0); outs.append(np.percentile(R_[m], 97) if m.sum() > 10 else r1)
            k_ = np.ones(9) / 9; ins = np.convolve(np.pad(ins, 4, mode="edge"), k_, "valid"); outs = np.convolve(np.pad(outs, 4, mode="edge"), k_, "valid")
            q = (yy + 0.5) / Lp * (len(angs) - 1); ri = np.interp(q, np.arange(len(angs)), ins); ro = np.interp(q, np.arange(len(angs)), outs)
            lo_, hi_ = (r0 - 58) / 70, (r1 - 58) / 70                                    # (the band of it wanted, as a share across)
            r = ri + (ro - ri) * (lo_ + (hi_ - lo_) * (xx + 0.5) / Wp)
            px = np.clip(np.round(128 + r * np.cos(th)).astype(int), 0, 255); py = np.clip(np.round(128 + r * np.sin(th)).astype(int), 0, 255)
            t = pic[py, px].copy()
            if back: t[..., :3] *= 0.72
            tiles.append(t)
    return tiles


def _strip_from(tiles, W, seed):
    import random as _r
    rng = _r.Random(seed); H_ = TEXH * K; out = np.zeros((H_, W * K, 4)); y = 0; order = list(range(len(tiles)))
    t0 = tiles[seed % len(tiles)]; flip = False             # (one tile, laid end to end mirrored each time: every join runs on unbroken)
    while y < H_:
        t = t0[::-1] if flip else t0; flip = not flip
        n = min(len(t), H_ - y); out[y:y + n] = t[:n]; y += n
    out[..., 3] = np.where(out[..., 3] > 127, 255, 0)
    return out


GLOW = {INK: (96, 214, 255), DEEP: (10, 34, 112), NAVY: (18, 58, 168), DARK: (28, 92, 214), BASE: (46, 140, 255), HI: (150, 236, 255)}


def _glow(a):
    """The water lit from within: its ink outline turned to a bright cyan rim (and white where it meets the light), the
    bands lifted to glowing royal and electric blue, a white-hot core line where the cyan streaks run; flecks of light."""
    rgb = a[..., :3].copy(); on = a[..., 3] > 0; out = rgb.copy()
    for c, g in GLOW.items(): out[on & (np.abs(rgb - np.array(c)).sum(-1) < 3)] = g
    ink = on & (np.abs(rgb - np.array(INK)).sum(-1) < 3)
    nb = np.zeros(on.shape, int)
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): nb += np.roll(np.roll(on & ~ink, dy, 0), dx, 1)
    hot = ink & (nb >= 2) & (_noise(np.arange(on.shape[0])[:, None] * 0.05 + 0 * np.arange(on.shape[1])[None, :], 1.0, 77) > 0.55)
    out[hot] = (232, 250, 255)
    hi = on & (np.abs(rgb - np.array(HI)).sum(-1) < 3)
    core = hi & np.roll(hi, 1, 1) & np.roll(hi, -1, 1); out[core] = (236, 252, 255)
    a[..., :3] = out
    return a


def table():
    """The coil, sampled every tick for the script that throws its foam (BP/scripts/coil_data.js): for each strand, points
    at fixed s along it (right, up, forward, blocks from where it was cast), the way out from its rings' axis there, and
    the s-range of it showing (head to tail)."""
    out = {"hz": 20, "end": END, "ph": {"th": TH, "hold": HOLD, "rise": RISE, "gather": GATHER, "plunge": PLUNGE, "drain": DRAIN, "sweep": SWEEP}, "strands": {}}
    rnd = lambda v: [round(float(v[0]), 2), round(float(v[1]), 2), round(float(-v[2]), 2)]      # (render x, y, z -> right, up, forward)
    for st in STRANDS:
        name, lag = st[0], st[6]; NS = 24 if name == "main" else 16; ticks = []
        for k in range(int(C1END * 20) + 1):
            t = k / 20; pts = []
            for j in range(NS + 1):
                s = j / NS; P = point(s, t, st)
                c = np.mean([point(s + (q / 8 - 0.5) / LOOPS, t, st) for q in range(8)], axis=0)   # (its rings' axis, near enough: the mean over one turn)
                o = P - c; o /= (np.linalg.norm(o) or 1.0)
                pts.append(rnd(P) + rnd(o))
            lo = tail(t - lag) if t >= DRAIN[0] else 0.0; hi = head(t - lag) if t > lag else 0.0
            ticks.append({"lo": round(lo, 3), "hi": round(hi, 3), "p": pts})
        out["strands"][name] = {"lag": lag, "ticks": ticks}
    for st in HSTRANDS:                                                                  # (the horizontal waves: where they are drawn, once - they stay - and how much shows each tick)
        name, lag = st[0], st[6]; NS = 48 if name == "hmain" else 32; pts = []
        for j in range(NS + 1):
            s = j / NS; P = hpoint(s, st); o = P - hcentre(s); o = o - (o @ hnormal(s)) * hnormal(s); o /= (np.linalg.norm(o) or 1.0)
            pts.append(rnd(P) + rnd(o))
        ticks = [{"lo": round(htail(k / 20 - lag), 3), "hi": round(hhead(k / 20 - lag), 3)} for k in range(int((HD[0] + HD[1] + 0.3) * 20) + 1)]
        out["strands"][name] = {"lag": lag, "static": pts, "ticks": ticks}
    out["h"] = {"t0": HT0, "dur": HDUR, "psi0": PSI0, "tip": rnd(htip())}
    # the knot: its threads every tick it is there (points along each, turning with it, and how much of each shows)
    K = kcentre(); kt = []
    for k in range(int(KNOT[0] * 20), int((KBURST[0] + KBURST[1]) * 20) + 1):
        t = k / 20; row = {}
        for name, *_ in KSTRANDS:
            row[name] = {"lo": round(klo(name, t), 3), "hi": round(khi(name, t), 3), "p": [rnd(kxf(name, kpoint(name, j / 12), t, j / 12)) for j in range(13)]}
        kt.append({"c": rnd(K + kdrift(t)), "s": row})
    out["knot"] = {"t0": KNOT[0], "dur": KNOT[1], "at": rnd(K + kdrift(9)), "hub": rnd(khub() + kdrift(9)), "rk": RK, "psik": PSIK, "size": DSIZE, "emerge": EMERGE, "burst": KBURST, "ticks": kt,
                   "src": [rnd(hpoint(0.5 + 0.05 * j, HSD[h])) for h in ("hmain", "hsecond") for j in range(11)]}     # (the ends of the waves it is drawn in from)
    out["rider"] = [rnd(rider(k / 20) if k / 20 <= TH else hcentre(hhead(k / 20)) - np.array([0.0, 0.25, 0.0]) + kdrift(k / 20)) for k in range(int(SWEEP[0] * 20) + 1)]      # (and held there, by the knot, until the charge)      # (where the wielder is, flying it: the rings' middle at the head)
    return out


def write(rp, bp, root=None):
    with open(os.path.join(bp, "scripts", "coil_data.js"), "w") as f_:
        f_.write("// Generated by tools/coil3d.py - the Azure coil, sampled every tick, for the foam thrown off it.\nexport const COIL = " + json.dumps(table(), separators=(",", ":")) + ";\n")
    geo, tex, anim = geometry(), texture(), animation()
    json.dump(geo, open(os.path.join(rp, "models", "entity", "bw_azure_coil.geo.json"), "w"))
    tex.save(os.path.join(rp, "textures", "entity", "bw_azure_coil.png"))
    json.dump(anim, open(os.path.join(rp, "animations", "bw_azure_coil.animation.json"), "w"))
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "bw:azure_coil", "materials": {"default": "entity_alphatest"},
        "textures": {"default": "textures/entity/bw_azure_coil"}, "geometry": {"default": "geometry.bw.azure_coil"},
        "animations": {"coil": "animation.bw.azure_coil.coil", "face": "animation.bw.azure_coil.face"}, "scripts": {"animate": ["coil", "face"]},
        "render_controllers": ["controller.render.bw.water_dragon"]}}}, open(os.path.join(rp, "entity", "bw_azure_coil.entity.json"), "w"), indent=1)
    json.dump({"format_version": "1.21.0", "minecraft:entity": {
        "description": {"identifier": "bw:azure_coil", "is_spawnable": False, "is_summonable": True, "is_experimental": False,
                        "properties": {"bw:yaw": {"type": "float", "range": [-720.0, 720.0], "default": 0.0, "client_sync": True},
                                       "bw:fit": {"type": "float", "range": [0.2, 1.0], "default": 1.0, "client_sync": True}}},
        "component_groups": {"bw:gone": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["inanimate", "bw_effect"]},
            "minecraft:collision_box": {"width": 0.1, "height": 0.1},
            "minecraft:health": {"value": 1000, "max": 1000},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:knockback_resistance": {"value": 1.0}, "minecraft:fire_immune": {},
            "minecraft:timer": {"time": END + 0.5, "looping": False, "time_down_event": {"event": "bw:despawn"}}},
        "events": {"bw:despawn": {"add": {"component_groups": ["bw:gone"]}}}}}, open(os.path.join(bp, "entities", "azure_coil.json"), "w"), indent=1)
    if root:
        os.makedirs(root, exist_ok=True)
        json.dump(geo, open(os.path.join(root, "azure_coil.geo.json"), "w")); tex.save(os.path.join(root, "bw_azure_coil.png"))


# ---------------------------------------------------------------- the same water, laid where its wielder goes (BP/scripts/flow.js)
# bw:azure_arc - a stretch of the coil, an arc of it: the same three strands, the same painting, the same widths, on eight joints that
# bend alike. The script lays one behind the spear's point every other tick, bent and drawn out to the way the point has
# really gone; laid end to end they are the coil - but one that nobody drew beforehand. bw:azure_knot - the knot, on its own.
ARC_N, ARC_LN, ARC_ALL = 8, 10.6, 16         # (joints; the length of one, units; how many arcs run through the painting from end to end)
def arc_models():
    vh = TEXH / ARC_ALL / ARC_N; bones = [{"name": "face", "pivot": [0, 0, 0]}, {"name": "tip", "parent": "face", "pivot": [0, 0, 0]}, {"name": "lean", "parent": "tip", "pivot": [0, 0, 0]}]; an = {}; T_ = "query.life_time"
    P = lambda n: f"query.property('bw:{n}')"
    an["face"] = {"rotation": [0, f"{P('yaw')} - query.body_y_rotation", 0], "scale": P("fit")}; an["tip"] = {"rotation": [P("pitch"), 0, 0]}; an["lean"] = {"rotation": [0, 0, P("roll")]}
    for j in range(ARC_N):
        bones.append({"name": f"j{j}", "parent": f"j{j - 1}" if j else "lean", "pivot": [0, 0, round(ARC_LN * j, 2)]})
        an[f"j{j}"] = {} if not j else {"rotation": [P("bend"), 0, 0], "position": [0, 0, f"{ARC_LN} * ({P('len')} - 1)"]}
        for st, lift, kr in ((STRANDS[0], 0.0, 1.0), (STRANDS[1], -0.25 * 2.4 * 16, 0.76), (STRANDS[2], 0.22 * 2.4 * 16, 1.23)):
            name, wid = st[0], (HSD["h" + st[0]][3] + st[3]) / 2; w = wid * 16; ln = ARC_LN * kr; off = st[5] * 16 * 0.8; fu, bu, cw = COLS[name]
            z = ARC_LN * j; v0, v1 = max(0, j * vh - 0.04 * vh), (j + 1) * vh + 0.04 * vh
            bones.append({"name": f"{name}{j}", "parent": f"j{j}", "pivot": [round(off, 2), round(lift, 2), round(z, 2)], "cubes": [{"origin": [round(off - w / 2, 2), round(lift - 0.05 + 0.03 * (j % 2), 2), round(z - 0.12 * ln, 2)], "size": [round(w, 2), 0.1, round(ln * 1.24, 2)],
                "uv": {"up": {"uv": [fu, round(v1, 3)], "uv_size": [cw, -round(v1 - v0, 3)]}, "down": {"uv": [bu, round(v0, 3)], "uv_size": [cw, round(v1 - v0, 3)]}}}]})
            # (tilt: the band lies in the plane its loop is drawn in, like the coil's, rocking a little - `turn` over the length of one piece)
            # it runs out along itself as it is laid; at the end it breaks, the far end first: rears a little, thins, and is gone
            t = f"math.clamp(({T_} - {P('hold')} - {0.0125 * j:.4f}) / 0.32, 0, 1)"; lag = {"main": 0, "second": 0.05, "thread": 0.02}[name]
            an[f"{name}{j}"] = {"rotation": [0, 0, f"{P('tilt')} + {P('turn')} * {j / ARC_N:.4f}"], "scale": [f"1 - {t} * {t}", 1, f"{T_} >= {0.0125 * j + lag:.4f} ? {P('len')} : 0"], "position": [0, f"{t} * (1 - {t}) * 14 - {t} * {t} * 6", 0]}
    geo = {"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.bw.azure_arc", "texture_width": TEX, "texture_height": TEXH, "visible_bounds_width": 16, "visible_bounds_height": 16, "visible_bounds_offset": [0, 0, 0]}, "bones": bones}]}
    return geo, {"format_version": "1.8.0", "animations": {"animation.bw.azure_arc.live": {"loop": True, "bones": an}}}

def knot_models(geo, anim):
    """The knot alone, cut from the coil: its cards, their motion begun at once, about its own middle."""
    names = {f"{k[0]}_{i}" for k in KSTRANDS for i in range(k[1])}; K = (kcentre() + kdrift(9)) * 16 * FX; t0 = KNOT[0]
    g = json.loads(json.dumps(geo)); d = g["minecraft:geometry"][0]; d["description"].update(identifier="geometry.bw.azure_knot", visible_bounds_width=14, visible_bounds_height=14); d["bones"] = [b for b in d["bones"] if b["name"] in names or b["name"] == "root"]
    out = {}
    for n, b in anim["animations"]["animation.bw.azure_coil.coil"]["bones"].items():
        if n not in names: continue
        e = {}
        for ch, keys in b.items():
            ks = sorted((float(t), v) for t, v in keys.items()); shift = [(max(0.0, round(t - t0, 4)), v) for t, v in ks if t >= t0 - 0.001 or t == 0.0]
            if ch == "position": shift = [(t, [round(a - c, 2) for a, c in zip(v, K)]) for t, v in shift]
            e[ch] = {f"{t:.4f}": v for t, v in shift}
        out[n] = e
    face = {"root": {"rotation": [0, "query.property('bw:yaw') - query.body_y_rotation", 0], "scale": "query.property('bw:fit')"}}
    return g, {"format_version": "1.8.0", "animations": {"animation.bw.azure_knot.live": {"animation_length": round(END - t0, 3), "bones": out}, "animation.bw.azure_knot.face": {"loop": True, "bones": face}}}

def write_flow(rp, bp):
    e0 = json.load(open(os.path.join(bp, "entities", "azure_coil.json"))); geo, anim = geometry(), animation(); fl = lambda a, b, d: {"type": "float", "range": [float(a), float(b)], "default": float(d), "client_sync": True}
    rc = {"format_version": "1.8.0", "render_controllers": {"controller.render.bw.azure_arc": {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"], "ignore_lighting": True,
          "uv_anim": {"offset": [0, "query.property('bw:v')"], "scale": [1, 1]}}}}
    json.dump(rc, open(os.path.join(rp, "render_controllers", "bw_azure_arc.render_controllers.json"), "w"), indent=1)
    for name, (g, a), props, life, anims, ctl in (
        ("azure_arc", arc_models(), {"bw:yaw": fl(-720, 720, 0), "bw:pitch": fl(-90, 90, 0), "bw:roll": fl(-180, 180, 0), "bw:bend": fl(-45, 45, 0), "bw:len": fl(0.05, 4, 1), "bw:tilt": fl(-180, 180, 0), "bw:turn": fl(-90, 90, 0), "bw:v": fl(0, 1, 0), "bw:hold": fl(0, 9, 0.8), "bw:fit": fl(0.2, 1.5, 1)}, 3.0, {"live": "animation.bw.azure_arc.live"}, "controller.render.bw.azure_arc"),
        ("azure_knot", knot_models(geo, anim), {"bw:yaw": fl(-720, 720, 0), "bw:fit": fl(0.2, 1.5, 1)}, END - KNOT[0] + 0.3, {"live": "animation.bw.azure_knot.live", "face": "animation.bw.azure_knot.face"}, "controller.render.bw.water_dragon")):
        json.dump(g, open(os.path.join(rp, "models", "entity", f"bw_{name}.geo.json"), "w")); json.dump(a, open(os.path.join(rp, "animations", f"bw_{name}.animation.json"), "w"))
        json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {"identifier": f"bw:{name}", "materials": {"default": "entity_alphatest"}, "textures": {"default": "textures/entity/bw_azure_coil"},
            "geometry": {"default": f"geometry.bw.{name}"}, "animations": anims, "scripts": {"animate": list(anims)}, "render_controllers": [ctl]}}}, open(os.path.join(rp, "entity", f"bw_{name}.entity.json"), "w"), indent=1)
        e = json.loads(json.dumps(e0)); d = e["minecraft:entity"]; d["description"].update(identifier=f"bw:{name}", properties=props); d["components"]["minecraft:timer"]["time"] = round(life, 2)
        json.dump(e, open(os.path.join(bp, "entities", f"{name}.json"), "w"), indent=1)
