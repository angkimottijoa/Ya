"""The White Tiger, built anew to stand beside the Azure Dragon (tools/azure3d.py): a tiger out of the old prints - fur the white
of the paper, stripes laid on with a loaded brush, thick where the brush came down and drawn out dry; round golden eyes ringed in
ink; and the wind it commands streaming off its cheeks, shoulders and hocks and off the end of its tail.

Its joints are a tiger's: the back bends in three (chest, loin, hips); the shoulder blade slides over the ribs, and from it hang
upper arm, forearm, wrist and toes; behind, thigh, shin, hock, foot and toes; two to the neck, the jaw, the ears; eight to the tail.

    python3 tools/baekho3d.py out.png        |        python3 tools/baekho3d.py --write <RP> [<blockbench>]
"""
import math, sys
import numpy as np
from PIL import Image
import azure3d as A, dragon3d as D, tiger3d as T_
from dragon3d import box, chain, rod, bone, frame_of, pitch, yaw, roll, I3, sides2, X, BONES, unit, spline
from azure3d import lock, painted, sway, extra, V_

INK, INK2, INK3, SLATE, MIST, PALE, PAPER, CREAM, SNOW = (18, 24, 46), (32, 40, 68), (58, 70, 100), (120, 138, 164), (164, 182, 198), (204, 214, 216), (228, 228, 218), (246, 241, 226), (253, 250, 240)
D.MATS = {"fur": (MIST, PALE, CREAM, SNOW, SNOW), "shade": (SLATE, MIST, PALE, PAPER, CREAM), "wind": (SLATE, MIST, PALE, CREAM, SNOW), "gust": (INK3, SLATE, MIST, PALE, CREAM), "ink": (INK, INK, INK2, INK3, INK3), "pad": (INK2, INK3, (92, 84, 104), (120, 108, 124), (120, 108, 124)),
          "nose": ((122, 62, 58), (150, 80, 70), (182, 104, 86), (212, 140, 116), (212, 140, 116)), "eye": ((150, 100, 34), (204, 146, 46), (240, 188, 72), (255, 226, 140), CREAM), "mouth": ((58, 16, 28), (84, 24, 34), (112, 34, 42), (140, 48, 52), (140, 48, 52)),
          "tongue": ((130, 40, 44), (164, 56, 54), (190, 74, 64), (214, 104, 84), (232, 140, 112)), "tooth": (PALE, PAPER, CREAM, SNOW, SNOW), "claw": ((150, 112, 62), (196, 154, 88), (224, 192, 130), (244, 222, 168), CREAM), "gold": ((134, 92, 40), (164, 120, 60), (206, 166, 96), (240, 212, 150), CREAM)}
D.PALEMATS, D.LIT, D.ORDER, D.NAME, D.TEX_W, D.TEX_H = ("fur", "shade", "wind", "tooth"), ("eye",), list(D.MATS), "white_tiger", 1024, 2048; A.SCALED = (); A.FINE[0] = 1.5

def swatch(mat, rnd):
    c = [np.array(v, float) for v in D.MATS[mat]]; S = D.SW; img = np.zeros((S, S, 3)); img[:] = c[2]; yy, xx = np.mgrid[0:S, 0:S]
    if mat in ("fur", "shade", "wind", "gust"): ph = rnd.uniform(0, 6.28); k = np.mod(yy + 1.4 * np.sin(2 * np.pi * xx / S + ph), 6); img[(k < 1) & (np.sin(4 * np.pi * xx / S + ph) > -0.5)] = c[1]; img[(k > 3) & (k < 4) & (np.sin(4 * np.pi * xx / S + 2 * ph) > 0)] = c[3]
    return img.astype(np.uint8)
D.swatch = swatch

# ---------------------------------------------------------------- the coat, painted where it lies
top = D.prof([-16, -8, 0, 10, 20, 28, 35, 40], [39, 41.6, 39, 37.4, 38, 38.2, 35.6, 32]); bot = D.prof([-16, -8, 2, 12, 22, 30, 35, 40], [22.5, 18.4, 18.2, 20, 23.2, 25.0, 26, 28.6]); wid = D.prof([-16, -8, 2, 12, 22, 30, 35, 40], [13.6, 18.4, 18.0, 15.6, 14.6, 15.4, 11.4, 4.4])
STR = {1: [], -1: []}
def strokes():
    """Where the brush came down: from the spine out and back over the ribs, bowed; some forked, some short between the long, some up from the belly."""
    r = np.random.default_rng(8); [STR[s].clear() for s in STR]; z = -17.0
    while z < 38:
        w = r.uniform(0.95, 1.5); gap = r.uniform(5.4, 7.2)
        for s in (1, -1):
            lean, bow, end = r.uniform(3, 8), r.uniform(-3, 4), r.uniform(0.66, 0.98); STR[s].append((z, w * r.uniform(0.85, 1.15), lean, bow, 0.0, end))
            if r.random() < 0.32: STR[s].append((z + lean * 0.3 + 0.8, w * 0.62, lean + r.uniform(4, 6), bow, 0.28, min(1, end + 0.05)))
            if r.random() < 0.4: STR[s].append((z + gap * 0.5, w * 0.6, lean, bow, 0.0, r.uniform(0.18, 0.34)))
            if r.random() < 0.55: STR[s].append((z + gap * 0.55 + 4, w * 0.8, r.uniform(-4, 0), 0.0, r.uniform(0.62, 0.74), 1.1))
        z += gap
def ground(low, seed):
    """Paper-white above, washed with blue-grey toward the belly, in the fine lines the block was cut with."""
    img = np.zeros(low.shape + (3,)); img[:] = CREAM; w = 0.05 * np.sin(seed); img[low > 0.62 + w] = PAPER; img[low > 0.88 + w] = PALE; img[low > 1.12 + w] = MIST; return img
def trunk(pos, loc, _):
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]; zc = np.clip(z, -16, 36); t, b, w = top(zc), bot(zc), wid(zc); u = np.clip((np.minimum(np.abs(x), w * 0.5) * 0.8 + np.maximum(0, t - y)) / (w * 0.4 + t - b), 0, 1.25); img = ground(u, z * 0.8 + 3 * u); dark = np.zeros(x.shape, bool); soft = dark.copy()
    for s in (1, -1):
        on = x * s >= 0
        for z0, w0, lean, bow, u0, u1 in STR[s]:
            f = np.clip((u - u0) / (u1 - u0), 0, 1); c = z0 + lean * u + bow * np.sin(np.pi * u); body = np.sin(np.pi * f) ** 0.7 if u0 > 0.5 else (0.55 + 0.45 * np.sin(np.pi * np.clip(f * 0.85 + 0.1, 0, 1))) * (1 - f) ** 0.5; half = w0 * body * (0.6 + 0.4 * np.clip(u / 0.25, 0, 1)); d = np.abs(z - c); m = on & (u >= u0) & (u <= u1); dark |= m & (d < np.maximum(half, 0.4 * (f < 0.95))); soft |= m & (d < half + 0.7)
    img[dark] = INK; return img
def limb_coat(pos, loc, data):
    a, z, sg, seed, gap, w = data; d = z - a; L = np.linalg.norm(d); t = ((pos - a) @ d) / L; off = pos - a - (d / L) * t[..., None]; out = np.clip(0.5 + off[..., 0] * sg / w, 0, 1); img = ground(1.15 - 0.75 * out, t * 0.9 + seed)
    v = t / gap + 0.10 * off[..., 2] / w * 5 * 0.3 + 0.30 * off[..., 0] * sg / w + seed * 0.37; k = np.floor(v); fr = np.abs(v - k - 0.5); half = np.maximum(0, 0.02 + 0.22 * out) * (0.72 + 0.28 * np.sin(k * 2.7 + seed)); img[fr < half] = INK; return img
def plain(pos, loc, sg):
    img = ground(0.45 - 0.7 * loc[..., 1], pos[..., 2]); h = (pos - HP) / HK + HP - HC; x, y = np.abs(h[..., 0]), h[..., 1]
    img[(np.abs(np.mod(y + 0.2, 1.1) - 0.5) < 0.26) & (np.abs(np.mod(x + 0.5 * np.floor((y + 0.2) / 1.1), 1.3) - 0.6) < 0.32) & (x > 1.1) & (x < 4.6) & (y > -3.4) & (y < -0.6)] = INK3; return img
def barred(pos, loc, n):
    """A lock of fur with one bar of ink across it, strands drawn along it, and its shade at the root."""
    img = ground(0.42 - 0.5 * loc[..., 2], pos[..., 2]); st = np.mod(loc[..., 0] * 3 + 0.25 * np.sin(loc[..., 2] * 5), 1); img[(st < 0.2) & (loc[..., 2] < 0.1)] = MIST; img[np.abs(loc[..., 2] - 0.05 + 0.10 * np.sin(loc[..., 0] * 6)) < n] = INK; return img
def bars(parent_names, every, n=0.17):
    """Puts the bars on: every so-many-th piece of the locks named."""
    for nm in list(BONES):
        if nm.startswith(parent_names):
            j = int(nm.rsplit("_", 1)[1])
            for k, c in enumerate(BONES[nm]["cubes"]):
                if (k + j) % every == 1: c["coat"] = (barred, n)
HP, HK = V_(0, 32, -22), 0.80; HC = V_(0, 33.0, -28.0)                                              # the middle of the head
def head_coat(pos, loc, _):
    h = (pos - HP) / HK + HP - HC; x, y, z = np.abs(h[..., 0]), h[..., 1], h[..., 2]; img = ground(np.clip((2.5 - y) / 8.5, 0, 1), y * 1.1 + z * 0.4); dark = np.zeros(x.shape, bool)
    # the crown: a line, and arcs opening out and back from it; the cheeks: long strokes from under the eye, sweeping back and down
    up_ = (y > 4.4 + 0.26 * np.maximum(0, -z - 5)) & (z > -10); dark |= up_ & (x < 0.55) & (z > -10.5) & (z < 7)
    for z0 in (-9.2, -6.0, -2.6, 1.0, 4.4): c = z0 + 0.085 * x * x - 0.2 * x; dark |= up_ & (x > 1.3) & (x < 7.6) & (np.abs(z - c) < 1.15 * np.sin(np.pi * np.clip((x - 0.6) / 7.4, 0, 1)) ** 0.6)
    for y0, sl, z0, z1 in ((4.0, 0.12, -7, 7), (0.8, -0.16, -6.4, 7), (-1.9, -0.36, -7.4, 6), (-4.2, -0.5, -7, 4)):
        s = z - z0; f = np.clip(s / (z1 - z0), 0, 1); c = y0 + sl * s - 0.03 * s * s; dark |= ~up_ & (x > 5.2) & (s > 0) & (f < 1) & (np.abs(y - c) < 1.05 * np.sin(np.pi * (0.12 + 0.85 * f)) ** 0.7)
    img[dark] = INK; return img

WIND = ("fur", "wind", "wind", "gust")
def round_(b, c, s, F=I3, coat=None, sg=1, mat="fur", ends=0):
    """A rounded mass: six cuboids about one middle, from broad and low to narrow and tall."""
    n0 = len(BONES[b]["cubes"]); w, h, l = s
    for k, (fw, fh) in enumerate(((1.0, 0.40), (0.95, 0.60), (0.85, 0.77), (0.70, 0.90), (0.50, 0.98), (0.28, 1.03))): box(b, c, (w * fw, h * fh, l * (1 + 0.004 * k) * (1 - ends * abs(k - 1.5) * 0.1)), F, mat, sg)
    if coat: painted(b, n0, coat)

def assemble():
    BONES.clear(); extra.clear(); strokes(); bone("tiger", None, (0, 0, 0)); B = bone("body", "tiger", (0, 22, 10)); C = bone("chest", B, (0, 30, 3)); P = bone("hips", B, (0, 30, 19)); TR = (trunk, None)
    zs = np.arange(-15.0, 39, 3.1)
    for z in zs:                                                     # the trunk, sliced along a tiger's own lines: high withers, a deep chest, a long back, the tuck of the loin
        b = C if z < 3 else B if z < 18.5 else P; t, u, w = float(top(z)), float(bot(z)), float(wid(z)); a = math.degrees(math.atan2(float(top(z + 1.5) - top(z - 1.5)), 3)); round_(b, (0, (t + u) / 2, z), (w, t - u, 4.4), pitch(a * 0.4), TR)
    for b, z in ((B, 3.0), (B, 18.5)): t, u, w = float(top(z)), float(bot(z)), float(wid(z)); round_(b, (0, (t + u) / 2, z), (w * 0.95, (t - u) * 0.95, 8), I3, TR)      # (what the joints of the back turn upon)
    r = np.random.default_rng(3)
    for i, z in enumerate(zs[:-1]):                                  # its fur lies in locks, lapped toward the tail, wearing the same stripes
        b = C if z < 2 else B if z < 17 else P; t, u, w = float(top(z)), float(bot(z)), float(wid(z)); n0 = len(BONES[b]["cubes"])
        for sg in (1, -1):
            for a in (80, 48, 16, -16): q = math.radians(a + r.uniform(-5, 5) + 14 * (i % 2)); n_ = unit((sg * math.cos(q) / w, math.sin(q) / (t - u), 0)); p = V_(sg * w * 0.47 * math.cos(q), (t + u) / 2 + (t - u) * 0.47 * math.sin(q), z); d = V_(0, -0.2 * abs(math.cos(q)), 1) + n_ * 0.24; k = r.uniform(0.85, 1.15); chain(b, p, d, np.cross(n_, d), (4.4 * k, 2.6 * k), (1.2, 0.8), (3.4 * k, 2.8 * k), 0, 6, "fur")
        painted(b, n0, TR)
    N = bone("neck", C, (0, 31, -12)); round_(N, (0, 31.2, -15.4), (15, 18, 9), pitch(-8), TR); round_(N, (0, 32, -20), (13.6, 15.6, 8), pitch(-12), TR)
    head(N); T_.grow("head", HK)
    sides2(lambda sg, n: legs(sg, n, C, P))
    # the tail, eight joints: down from the rump, out, and up into a hook; ringed in ink, blunt and black at its tip
    path = [(0, 33.4, 34), (0, 30, 42), (0, 23, 48), (0, 15.6, 53), (0, 10.6, 60), (0, 10, 68), (0, 13.6, 75), (0, 19.6, 79)]; Q = spline(path, 25); par = P
    for k in range(8):
        b = bone(f"tail{k}", par, Q[3 * k]); par = b
        for i in range(3 * k, 3 * k + 3):
            d = Q[i + 1] - Q[i]; g = 5.8 - 0.062 * i - (1.2 if i == 23 else 0); m = "ink" if i % 4 == 3 or i > 20 else "fur"; F = frame_of(d, (1, 0, 0)); c = (Q[i] + Q[i + 1]) / 2; l = np.linalg.norm(d) * 1.35
            for e, h in ((1.0, 0.5), (0.8, 0.8), (0.5, 1.0)): box(b, c, (g * e, g * h, l), F, m)
    [c.update(coat=(barred, 0.26 if (k + 3 * int(nm[-1]) + int(nm[5])) % 3 == 1 else -1)) for nm in BONES if nm.startswith("ruff") for k, c in enumerate(BONES[nm]["cubes"])]; [(BONES[nm]["cubes"][-1].pop("coat"), BONES[nm]["cubes"][-1].update(mat="wind")) for nm in BONES if nm.startswith("ruff") and nm.endswith("_1") and BONES[nm]["cubes"]]; bars(("hock",), 3); return BONES

def head(N):
    H = bone("head", N, (0, 32, -22)); J = bone("jaw", H, HC + V_(0, -3.4, 0.5), (13, 0, 0)); HD = (head_coat, None); short = lambda c: V_(c[0], c[1], c[2] if c[2] > -10 else -10 + (c[2] + 10) * 0.94); Bx = lambda c, s, m, F=I3, sg=1, b=H: box(b, HC + short(c), s, F, m, sg)
    zs = [8, 5, 2, -1, -4, -7, -9.6, -12.4, -15.4, -17.8]; ip = lambda z, v: float(np.interp(-z, [-q for q in zs], v)); Wd = (11.5, 15.0, 16.8, 17.0, 15.8, 12.6, 9.6, 8.4, 8.6, 7.2); Tp = (6.4, 8.2, 9.2, 9.3, 8.5, 6.7, 4.9, 3.5, 2.3, 1.0); Bt = (-5.4, -6.4, -6.6, -6.0, -5.2, -4.2, -3.9, -4.0, -4.4, -3.8)
    for k in range(13): z = 7 - 2.05 * k; t, u = ip(z, Tp), ip(z, Bt); a = math.degrees(math.atan2(ip(z + 1, Tp) - ip(z - 1, Tp), 2)); round_(H, HC + V_(0, (t + u) / 2, z), (ip(z, Wd), t - u, 3.0), pitch(a * 0.35), HD)
    Bx((0, -3.6, -8.4), (6.6, 1.0, 12), "mouth"); Bx((0, 1.9, -18.7), (4.8, 1.4, 1.8), "nose", pitch(-14)); Bx((0, 0.9, -19.1), (4.0, 1.3, 1.6), "nose"); Bx((0, 0.0, -19.2), (2.0, 1.1, 1.4), "nose"); Bx((0, -1.8, -19.4), (0.6, 2.6, 0.7), "ink")
    def side(sg, n):
        b = lambda c, s, m, F=I3, bb=H: Bx(c, s, m, F, sg, bb)
        b((1.5, 0.9, -20.1), (1.0, 0.8, 0.5), "ink", roll(20))
        n0 = len(BONES[H]["cubes"]); [b((2.4, -2.0, -17.0), (w_, h_, l_), "fur", yaw(10) @ pitch(r_)) for r_, w_, h_, l_ in ((0, 4.6, 3.6, 4.6), (45, 4.2, 3.4, 3.4), (0, 3.8, 4.4, 3.8), (0, 5.2, 2.6, 3.8))]; painted(H, n0, (plain, sg))      # the pads of its whiskers, and the lip that lifts over the teeth
        b((2.5, -4.2, -17.1), (4.8, 0.7, 4.2), "ink", yaw(10) @ roll(-7)); b((4.5, -4.5, -12.0), (1.2, 0.8, 7.4), "ink", yaw(10))
        for q in range(3): w = bone(f"whisk{n}{q}", H, X(sg, HC + V_(4.4, -1.4 - 0.8 * q, -16))); rod(w, [HC + V_(4.4, -1.4 - 0.8 * q, -16), HC + V_(8.2, -1.4 - 1.4 * q, -14.4), HC + V_(11.4, -3.0 - 1.9 * q, -11)], 4, (0.5, 0.4), (0.5, 0.4), (0, 1, 0), "tooth", 0.2, sg); extra[w] = {"rotation": [sway(120, 50 * q, 4), 0, 0]}
        # the eye: gold and round, ringed in ink, the ink running down beside the nose; a white brow over it, and a heavy tuft
        E = yaw(-32) @ roll(17); b((4.5, 3.6, -9.9), (5.0, 3.0, 3.0), "ink", E); b((4.6, 3.5, -10.5), (3.2, 1.75, 2.6), "eye", E); b((4.35, 3.6, -10.8), (1.1, 1.5, 2.6), "ink", E); b((4.7, 4.05, -11.0), (0.5, 0.45, 2.5), "tooth", E)
        b((2.7, 1.9, -11.6), (0.8, 2.6, 2.4), "ink", roll(-28)); b((7.0, 4.7, -7.8), (3.0, 1.0, 3.4), "ink", yaw(-26) @ roll(26))      # the ink runs from its corner down the nose, and back over the cheek
        n0 = len(BONES[H]["cubes"]); b((4.7, 5.5, -9.6), (5.6, 1.3, 4.0), "fur", yaw(-24) @ pitch(20) @ roll(19)); b((6.4, 0.6, -7.6), (3.4, 5.2, 5.4), "fur", yaw(-22)); b((6.0, -1.6, -8.4), (3.4, 4.2, 5.6), "fur", yaw(-20)); painted(H, n0, HD)
        for z, L, w in ((-16.2, 6.0, 1.9), (-12.2, 2.0, 1.3), (-10.2, 2.4, 1.4)): chain(H, HC + V_(ip(z, Wd) * 0.36, -3.4, z), (0.03, -1, 0.14), (1, 0, 0), (w, w * 0.7, w * 0.35), (w, w * 0.7, w * 0.35), (L * 0.42,) * 3, 0, -8, "tooth", 0.12, sg)
        b((0.9, -3.8, -18.0), (1.2, 1.2, 0.9), "tooth")
        # the ruff: long locks swept back from the cheek, white barred with ink, and wind at their ends
        for j, (y, z, dy, L, W_) in enumerate(((5.6, 3.4, 0.20, 12, 4.4), (3.2, 1.6, -0.02, 14, 4.8), (0.6, 0.6, -0.20, 16, 5.0), (-2.0, 0.0, -0.42, 17, 5.0), (-4.4, -1.2, -0.72, 16, 4.6), (-6.0, -3.4, -1.05, 13, 4.0), (4.4, 5.6, 0.06, 15, 5.0), (1.0, 4.8, -0.16, 18, 5.4), (-3.0, 3.6, -0.5, 19, 5.4))): lock(f"ruff{n}{j}", H, HC + V_(ip(z, Wd) * 0.44, y, z), (0.56 if j < 6 else 0.42, dy, 0.84), (0, 1, 0), L, W_, 2.0, 16 if j % 2 else -14, 2, 7, ("fur",), 45 * j + 20 * (sg > 0), 4, 0, sg)
        e = bone(f"ear{n}", H, X(sg, HC + V_(6.6, 6.0, 2.4))); F = roll(-30) @ pitch(-8); c = HC + V_(7.0, 8.6, 1.6)      # small, round, and set low at the sides
        for wd, h, y, m, dz in ((5.6, 3.0, -0.4, "fur", 0), (4.8, 2.0, 1.2, "fur", 0), (3.2, 1.1, 2.3, "ink", 0), (3.4, 2.2, 0.2, "pad", -0.95), (3.4, 1.8, 0.7, "ink", 0.95)): box(e, c + F @ V_(0, y, dz), (wd, h, 2.2 if dz == 0 else 0.8), F, m, sg)
        for k in range(5): z = -1.6 - 2.95 * k; w = ip(z, Wd) * 0.74; box(J, HC + V_(w * 0.38, -6.8 + 0.1 * k, z), (3.0, 4.2 - 0.1 * k, 3.4), I3, "shade", sg); box(J, HC + V_(w * 0.42, -4.6, z), (0.9, 0.7, 3.2), I3, "ink", sg)
        for z, L, w in ((-14.8, 4.8, 1.6), (-11.0, 1.8, 1.2), (-8.8, 2.0, 1.3)): chain(J, HC + V_(ip(z, Wd) * 0.27, -4.7, z), (0.05, 1, 0.12), (1, 0, 0), (w, w * 0.7, w * 0.35), (w, w * 0.7, w * 0.35), (L * 0.42,) * 3, 0, 8, "tooth", 0.12, sg)
    sides2(side)
    for k in range(5): z = -1.6 - 2.95 * k; box(J, HC + V_(0, -8.2 + 0.10 * k, z), (ip(z, Wd) * 0.60, 2.2, 3.4), I3, "fur"); box(J, HC + V_(0, -5.4, z), (ip(z, Wd) * 0.54, 1.2, 3.4), I3, "mouth")
    box(J, HC + V_(0, -6.6, -15.0), (5.6, 4.0, 3.0), I3, "fur"); chain(J, HC + V_(0, -4.6, -3), (0, 0.04, -1), (1, 0, 0), (3.6, 3.8, 3.2, 2.0), (1.1, 1.0, 0.9, 0.7), (3.6, 3.6, 3.2, 2.6), 0, -6, "tongue")

def legs(sg, n, C, P):
    V = V_
    def paw(ankle, toes, at, w, seed):
        box(ankle, at + V(0, 0.4, 1.4), (w * 0.86, 4.2, w * 0.66), I3, "fur", sg); box(ankle, at + V(0, 2.2, 0.6), (w * 0.7, 2.6, w * 0.6), pitch(-16), "fur", sg); box(ankle, at + V(0, -1.6, 1.0), (w * 0.72, 0.9, w * 0.6), I3, "pad", sg)
        for i in range(4):
            dx = (i - 1.5) * w * 0.25; f = 1.1 if i in (1, 2) else 0; p = at + V(dx, 0, -w * 0.26 - f)
            for r in (0, 45): box(toes, p + V(0, 0.2, -1.0), (w * 0.25 - r / 200, 3.1, 3.6), pitch(r * 0.5), "fur", sg)
            box(toes, p + V(0, -1.4, -0.8), (w * 0.19, 0.6, 2.6), I3, "pad", sg); chain(toes, p + V(0, 0.3, -2.6), (0, -0.1, -1), (1, 0, 0), (1.2, 0.9, 0.5), (1.5, 1.1, 0.6), (1.8, 1.6, 1.4), 0, 24, "claw", 0.2, sg)
    def part(b, a, z, w, t, seed, gap=4.6, extra_=3.0): d = z - a; round_(b, (a + z) / 2, (w, t, np.linalg.norm(d) + extra_), frame_of(d, (1, 0, 0)), (limb_coat, (X(sg, a), X(sg, z), sg, seed, gap, w)), sg)
    ball = lambda b, p, w, s, m="fur": [box(b, p, (w - r / 90, s, s), pitch(r), m, sg) for r in (0, 45)]
    st = -9.0 if sg > 0 else 4.0; TR = (trunk, None)
    # before: the blade over the ribs, the arm, the forearm, the wrist, the toes
    S0, E, W = V(7.0, 28.0, -9.0), V(7.8, 18.6, -2.0 + st * 0.25), V(7.6, 6.0, -4.0 + st); a = bone(f"scapF{n}", C, X(sg, (6.0, 36, -5))); round_(a, (6.0, 29.4, -7.0), (6.4, 17.5, 12.5), pitch(-14), TR, sg); round_(a, (7.0, 26.0, -8.6), (6.4, 10.5, 9.6), pitch(-14), TR, sg)
    l = bone(f"legF{n}", a, X(sg, S0)); part(l, S0, E, 7.6, 11.6, 1 + sg, 6.4, 4); ball(l, S0, 6.6, 9.4); s = bone(f"shinF{n}", l, X(sg, E)); ball(s, E, 7.0, 7.6); mid = E + (W - E) * 0.42; part(s, E, mid, 7.3, 8.6, 3 * sg, 6.8); part(s, mid, W, 6.7, 7.2, 2 * sg, 6.8)
    p = bone(f"pawF{n}", s, X(sg, W)); ball(p, W, 6.4, 6.2); q = bone(f"toesF{n}", p, X(sg, W + V(0, -3.8, -4.2))); paw(p, q, W + V(0, -3.4, -2.4), 9.2, 1)
    # behind: the haunch, the knee, the hock, the foot, the toes
    st = 7.0 if sg > 0 else -7.0; Hp, K, Hk, A_ = V(6.2, 30.0, 28.0), V(7.8, 19.0, 21.5 + st * 0.5), V(7.6, 13.0, 32.0 + st * 0.85), V(7.6, 4.6, 29.4 + st * 0.85)
    l = bone(f"legH{n}", P, X(sg, Hp)); round_(l, Hp + V(0.2, -2.0, 0), (8.0, 18.5, 17), pitch(14), TR, sg); part(l, Hp + V(0.4, -4, -2), K, 8.0, 14.0, 5 * sg, 6.0, 4); s = bone(f"shinH{n}", l, X(sg, K)); ball(s, K, 7.0, 8.6); part(s, K, Hk, 6.6, 8.6, 7 * sg, 5.6)
    f = bone(f"footH{n}", s, X(sg, Hk)); ball(f, Hk, 5.6, 6.2); part(f, Hk, A_, 5.6, 6.2, 4 * sg, 5.4, 2.5); p = bone(f"pawH{n}", f, X(sg, A_)); ball(p, A_, 5.7, 5.4); q = bone(f"toesH{n}", p, X(sg, A_ + V(0, -2.6, -4.0))); paw(p, q, A_ + V(0, -2.2, -2.2), 8.6, 2)
D.assemble = assemble

def animation():
    a = T_.animation()["animations"]; idle, pounce, strike = (a[f"animation.bw.white_tiger.{n}"]["bones"] for n in ("idle", "pounce", "strike")); K = lambda *kv: {f"{t:.2f}": v for t, v in kv}
    idle.update(extra); T = "query.life_time"                        # it stands, breathing: the ribs swell, the weight goes from one shoulder blade to the other, the tail writes slowly in the air
    idle.update({"chest": {"rotation": [sway(120, 0, 1.0), sway(45, 0, 1.6), 0], "scale": [f"1 + 0.012 * math.sin({T} * 120)", f"1 + 0.016 * math.sin({T} * 120)", 1]}, "hips": {"rotation": [sway(120, 60, 0.6), sway(45, 40, -1.4), 0]}, "neck": {"rotation": [sway(120, 40, 1.6), sway(45, 30, 3), 0]}})
    for sg, n in ((1, "L"), (-1, "R")): idle[f"scapF{n}"] = {"position": [0, sway(45, 90 + 90 * sg, 0.5, 0.2), 0], "rotation": [sway(45, 90 + 90 * sg, 2), 0, 0]}; idle[f"toesF{n}"] = {"rotation": [sway(45, 90 + 90 * sg, 4), 0, 0]}
    for k in range(8): idle[f"tail{k}"] = {"rotation": [sway(100, 32 * k, 2.4 + 0.5 * k), sway(72, 38 * k, 3 + 1.1 * k), 0]}
    # the leap and the blow (tools/tiger3d.py), carried on through the joints it did not have: the back winds and springs, the blades slide, the toes spread and hook, the tail follows joint by joint
    loose = {k: v for k, v in extra.items() if k not in idle or True}
    for an in (pounce, strike):
        for k, v in loose.items(): an.setdefault(k, v)
    pounce.update({"chest": {"rotation": K((0, [16, 0, 0]), (0.12, [10, 0, 0]), (0.3, [-10, 2, 0]), (0.46, [-6, 4, 0]), (0.6, [10, 3, 0]))}, "hips": {"rotation": K((0, [-24, 0, 0]), (0.12, [-14, 0, 0]), (0.3, [14, 0, 0]), (0.46, [4, 0, 0]), (0.6, [-14, 0, 0]))}})
    strike.update({"chest": {"rotation": K((0, [8, 0, 0]), (0.08, [14, 0, 0]), (0.24, [-12, 14, 6]), (0.36, [12, -16, -6]), (0.5, [10, -12, -4]), (0.72, [-8, 0, 0]), (1.25, [-9, 0, 0]), (1.5, [0, 0, 0]))}, "hips": {"rotation": K((0, [-14, 0, 0]), (0.08, [-20, 0, 0]), (0.24, [8, -10, 0]), (0.36, [-10, 12, 0]), (0.5, [-8, 9, 0]), (0.72, [4, 0, 0]), (1.5, [0, 0, 0]))}})
    for n, lag in (("R", 0.0), ("L", 0.05)):
        pounce[f"scapF{n}"] = {"rotation": K((0, [18, 0, 0]), (0.12 + lag, [-8, 0, 0]), (0.3 + lag, [-22, 0, 0]), (0.6, [-16, 0, 0])), "position": K((0, [0, 1.5, 1]), (0.3, [0, 0, -2]), (0.6, [0, 0, -1.5]))}
        for q in "FH": pounce[f"toes{q}{n}"] = {"rotation": K((0, [-10, 0, 0]), (0.14 + lag, [22, 0, 0]), (0.32 + lag, [-26, 0, 0]), (0.6, [-34 if q == "F" else -8, 0, 0]))}
        strike[f"scapF{n}"] = {"rotation": K((0, [-8, 0, 0]), (0.08, [10, 0, 0]), (0.24, [-24, 0, 0] if n == "R" else [8, 0, 0]), (0.36, [8, 0, 0]), (0.72, [0, 0, 0])), "position": K((0, [0, 0, 0]), (0.08, [0, 2, 0]), (0.36, [0, 1.6, 0]), (0.72, [0, 0, 0]))}
        strike[f"toesF{n}"] = {"rotation": K((0, [-30, 0, 0]), (0.08, [0, 0, 0]), (0.24, [-34, 0, 0] if n == "R" else [0, 0, 0]), (0.36, [30, 0, 0] if n == "R" else [0, 0, 0]), (0.72, [0, 0, 0]))}
    for an, keys in ((pounce, ((0, -6, 0), (0.14, 13, 5), (0.36, 4, -7), (0.6, 7, 4))), (strike, ((0, 7, 0), (0.2, -4, 10), (0.38, 4, -12), (0.72, 10, 6), (1.1, 9, -7), (1.5, 0, 0)))):
        for k in range(8): an[f"tail{k}"] = {"rotation": K(*[(round(t + (0.02 * k if 0 < t < keys[-1][0] else 0), 3), [x * (1.2 - 0.16 * k), y * (0.5 + 0.12 * k), 0]) for t, x, y in keys])}
    # when the leap lasts longer than a pounce (tiger.js apex) it tips over at the top, and comes down head and forepaws first
    pounce["body"]["rotation"].update(K((0.68, [30, 0, 0]), (0.78, [66, 0, 0]), (0.9, [58, 0, 0]))); [pounce[n]["rotation"].update(K((0.78, v), (0.9, v))) for n, v in (("neck", [-34, 0, 0]), ("head", [-26, 0, 0]), ("legFR", [-118, 0, 8]), ("legFL", [-104, 0, -8]), ("legHR", [44, 0, 0]), ("legHL", [34, 0, 0]))]; a["animation.bw.white_tiger.pounce"]["animation_length"] = 0.9
    out = {"format_version": "1.8.0", "animations": a}
    for v in a.values():
        for n in [n for n in v["bones"] if n not in BONES]: del v["bones"][n]
    return out
D.animation = animation

def at(bones, t, E={"sind": lambda x: math.sin(math.radians(x))}):
    """A pose out of an animation file, for the preview."""
    pose = {}; ev = lambda v: float(eval(str(v).replace("query.life_time", str(t)).replace("math.sin", "sind"), E)) if "?" not in str(v) else 0.0
    for n, d in bones.items():
        r = d.get("rotation")
        if r is None: continue
        if isinstance(r, dict): ts = sorted((float(k), v) for k, v in r.items()); pose[n] = tuple(float(np.interp(t, [q[0] for q in ts], [q[1][i] for q in ts])) for i in range(3))
        else: pose[n] = tuple(ev(v) for v in r)
    return pose
def preview(path):
    tex, _, an = D.build(); an = an["animations"]; o = Image.new("RGB", (1800, 1650), (10, 16, 36)); idle = at(an["animation.bw.white_tiger.idle"]["bones"], 0.5)
    for pos, sz, pose, y, p, sc, c in (((0, 0), (1000, 560), idle, 90, 4, 7.0, (0, 28, 16)), ((1000, 0), (800, 560), idle, 180, 6, 15, (0, 30, -20)), ((0, 560), (900, 560), idle, 142, 14, 7.0, (0, 26, 14)), ((900, 560), (900, 560), idle, 150, 10, 17, (0, 31, -26)),
                                       ((0, 1120), (900, 530), at(an["animation.bw.white_tiger.pounce"]["bones"], 0.36), 100, 6, 6.4, (0, 26, 14)), ((900, 1120), (900, 530), at(an["animation.bw.white_tiger.strike"]["bones"], 0.27), 130, 8, 6.4, (0, 26, 8))):
        V, U, Q = D.posed(pose); o.paste(D.render(V, U, Q, tex, y, p, sc, sz, np.array(c, float), ss=1), pos)
    o.save(path)
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--head":
        tex, _, an = D.build(); K = {"neck", "chest"}
        for _ in range(6): K |= {n for n, b in BONES.items() if b["parent"] in K and not n.startswith(("scap", "gust", "withers"))}
        o = Image.new("RGB", (1500, 1400))
        for i, (y, p, jaw) in enumerate(((180, 6, 0), (148, 10, 0), (90, 4, 0), (145, 0, 22))): V, U, Q = D.posed({"jaw": (jaw, 0, 0)}, lambda n: n in K); o.paste(D.render(V, U, Q, tex, y, p, 21, (750, 700), HP + (HC - HP) * HK + [0, 0, -3], ss=1), (i % 2 * 750, i // 2 * 700))
        o.save(sys.argv[2]); sys.exit(0)
    if len(sys.argv) > 2 and sys.argv[1] == "--write": print("white_tiger", D.write(*sys.argv[2:4])); sys.exit(0)
    preview(sys.argv[1]); print(D.build.cubes, "cubes,", len(BONES), "bones, texture to row", A.ATLAS[2])
