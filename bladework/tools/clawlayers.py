"""The White Tiger's claw marks, step 1 of 3: the layer structure only (no colour yet - each layer a flat grey).

Each claw mark is drawn along its own line traced from the owner's front sketch (8d7d9b93: three marks stacked, nearly
level, falling a little to the right; the top one curls in at its start and wavers at its end, the middle one curls in
and steepens down at its end, the bottom one dips in at its start and runs on smoothly).

One claw mark is four layers:
    L1  body     the torn mark: its upper lip near straight (the claw's cutting edge), all the swell on the lower lip;
                 stabbed in sharp (full width by an eighth along), widest a fifth along, then drawn out to a needle;
                 the lower lip chipped in places, a splinter or two leaving it near the end
    L2  gash     the opening: up against the upper lip, widest where the body is, its lower edge jagged
    L3  edge     the lit hairline along the upper lip; while the claw tears, a smear of light ahead of its tip
    L4  debris   flakes torn off the lower lip and speed lines along the swipe (particles, thrown at the bite and as it goes)
Timing (about 1 s): a hairline glint along the whole path first (anticipation); the middle claw tears through first, the
others 0.025 s apart; the body overshoots to 1.25x as it lands, settles, keeps widening slowly while it hangs; then the
gash closes, the edge thins, and it is taken away from its start with a pointed front, flaking as it goes.

    python3 tools/clawlayers.py out.png
"""
import math, sys
import numpy as np
from PIL import Image, ImageDraw

SK = 0.6                                                   # (sketch pixels to sheet pixels)
X0, Y0 = 560, 360                                          # (the sketch's corner the sheet starts at)
W, H = 660, 450
def _design(x0, y0, length, fall, hook=6.0, n=12):
    """One claw's line, designed (the sketch gives the feel, not the line): in from the left with a slight hook, nearly
    level at first, then falling more and more steeply to the right - the same curve for all three, one paw."""
    out = []
    for i in range(n):
        u = i / (n - 1)
        out.append((x0 + length * u, y0 - hook * math.sin(min(u / 0.12, 1) * math.pi / 2) + fall * (0.35 * u + 0.65 * u ** 2.2)))
    return out


LINES = {   # in the sketch's frame (pixels): three marks of one paw, the middle one leading, longest and lowest-starting at left
    "top": _design(650, 425, 930, 215, n=12),
    "mid": _design(615, 585, 990, 265, n=12),
    "bot": _design(650, 805, 900, 235, n=12)}
FAT = {"top": 0.85, "mid": 1.0, "bot": 0.8}               # (the middle claw the fattest)
DELAY = {"mid": 0.0, "top": 0.025, "bot": 0.05}
UP, DN = 9.0, 28.0                                         # (half-widths above and below the line at the widest, sheet px)
L1C, L2C, L3C, L4C, INK, BG = (176, 176, 176), (60, 60, 60), (255, 255, 255), (128, 128, 128), (0, 0, 0), (214, 220, 226)


def _cr(P, n=24):
    P = np.asarray(P, float); P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]]); out = []
    for q in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[q - 1], P[q], P[q + 1], P[q + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return np.array(out)


YY, XX = np.mgrid[0:H, 0:W].astype(float)
FIELD = {}
for name, pts in LINES.items():                            # each pixel: how far along the line (s) and how far below it (d)
    P = (_cr(pts) - [X0, Y0]) * SK
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); L /= L[-1]
    best = np.full(XX.shape, 1e9); S = np.zeros(XX.shape); D = np.zeros(XX.shape)
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; ab = b - a; ln2 = ab @ ab
        u = np.clip(((XX - a[0]) * ab[0] + (YY - a[1]) * ab[1]) / ln2, 0, 1)
        px, py = a[0] + u * ab[0], a[1] + u * ab[1]; dist = np.hypot(XX - px, YY - py)
        m = dist < best; best[m] = dist[m]; S[m] = (L[i] + u * (L[i + 1] - L[i]))[m]
        nx, ny = -ab[1], ab[0]; sg = np.sign((XX - px) * nx + (YY - py) * ny)              # (+ below the line: the screen's y runs down)
        D[m] = (sg * dist)[m]
    FIELD[name] = (S, D, P, L)


def _n(x, k):
    """Cheap fixed noise along s, -1..1."""
    return np.sin(x * 37.1 + k * 1.7) * 0.5 + np.sin(x * 91.3 + k * 4.1) * 0.3 + np.sin(x * 13.7 + k) * 0.2


def prof(s):
    """Straight facets in (a hard point), widest at 0.28, still near half its width at 0.7, pinched to a needle over the last 12%."""
    rise = np.where(s < 0.08, s / 0.08 * 0.7, 0.7 + 0.3 * np.clip((s - 0.08) / 0.2, 0, 1) ** 0.6)
    fall = np.where(s < 0.28, 1, np.clip((1 - s) / 0.72, 0, 1) ** 0.85)
    return np.clip(rise, 0, 1) * fall * np.clip((1 - s) / 0.12, 0, 1) ** 0.7


def claw(name, t):
    """The four layers of one claw mark at time t (s): masks L1..L4."""
    S, D, P, L = FIELD[name]; k = list(LINES).index(name); fat = FAT[name]
    tt = t - DELAY[name]
    head = np.clip((tt - 0.03) / 0.09, 0, 1) ** 0.7                                       # (the tip: in at 0.03 s, through at 0.12 s)
    grow = np.interp(tt, [0.03, 0.12, 0.15, 0.22, 0.5, 0.8], [0.6, 1.35, 1.35, 1.0, 1.04, 1.04])
    tail = np.clip((tt - 0.62) / 0.24, 0, 1) ** 1.6 * 1.05                                           # (taken away from its start)
    lag = np.clip((head - S) / 0.1, 0, 1)                                                  # (still opening just behind the tip)
    jag = (0.03 * np.sin(D * 0.22 + k) + 0.012 * np.sin(D * 0.55 + 2 * k)) * np.clip(tail / 0.15, 0, 1)   # (a few broad bites, not a comb)
    front = np.clip((S - tail - jag) / 0.1, 0, 1)                                          # (the ragged front it is taken away by)
    live = (S <= head) & (S >= tail + jag) & (S > 0.003)
    ex = np.clip((tt - 0.55) / 0.15, 0, 1)
    pr = np.maximum(prof(S), ex * 0.5 * np.clip((0.97 - S) / 0.08, 0, 1))
    w = pr * fat * grow * (0.3 + 0.7 * lag) * np.maximum(front, 0.35 * (front > 0))
    chip = 1 - np.clip(_n(S, k) - 0.35, 0, 1) * 0.5 * ((S > 0.3) & (S < 0.8))              # (the lower lip chipped)
    chipU = np.clip(_n(S * 1.3, k + 9) - 0.55, 0, 1) * 2.2 * ((S > 0.2) & (S < 0.75))    # (two or three nicks in the upper lip)
    up, dn = UP * w * (1 - 0.4 * np.clip(chipU, 0, 1)), DN * w * chip
    l1 = live & (D > -up) & (D < dn) & (DN * w > 0.8)
    for q, (s0, ang, ln) in enumerate(((0.6, 0.36, 0.05), (0.7, 0.36, 0.04))[: 1 + (name == "mid")]):   # (splinters off the lower lip)
        v = (S - s0) / ln
        off = DN * prof(np.float64(s0)) * fat * 0.7 + v * ln * 600 * ang * 0.25
        l1 |= live & (v > 0) & (v < 1) & (np.abs(D - off) < 1.8 * (1 - v) * front + 0.3) & (tail < s0) & (head > s0 + ln + 0.08)
    o2 = np.interp(tt, [0.04, 0.14, 0.2, 0.55, 0.66], [0.3, 1.3, 1.0, 1.0, 0.4])
    g2 = np.clip(np.where(S < 0.3, (S - 0.06) / 0.24, (0.95 - S) / 0.65), 0, 1) ** 0.7
    cc = (dn - up) / 2; h2 = (up + dn) / 2 * 0.6 * g2 * o2
    l2 = l1 & (D > cc - h2 * (1 + 0.15 * _n(S * 2.1, k + 3))) & (D < cc + h2 * (1 + 0.3 * _n(S * 1.7, k + 5))) & (h2 > 0.7)
    th = np.interp(tt, [0.03, 0.12, 0.5, 0.7], [1.4, 3.0, 2.6, 0]) * np.clip(pr, 0, 1) ** 0.3
    seg = np.zeros_like(S)
    for a_, b_, k_ in ((0.15, 0.39, 2.0), (0.44, 0.59, 1.0), (0.63, 0.69, 0.8)):
        v = np.clip((S - a_) / (b_ - a_), 0, 1); seg = np.maximum(seg, k_ * np.sin(np.pi * v) ** 0.7 * ((S > a_) & (S < b_)))
    th3 = (th + 1.2) * seg
    l3 = live & (D < -up + th3) & (D > -up - 0.6) & (th3 > 0.5) & (front > 0)
    l4 = np.zeros_like(l1); glint = np.zeros_like(l1); trail = np.zeros_like(l1)
    if 0 < t < 0.03:                                                                       # (the glint along the path before it tears: all three at once)
        g0 = t / 0.03 * 0.12; v = np.clip((S - g0) / 0.15, 0, 1)
        glint = (np.abs(D) < 0.4 + 1.6 * v) & (S > g0) & (S < g0 + 0.15)
        trail = (np.abs(D) < 0.3 + 0.9 * np.clip((S - g0 + 0.12) / 0.12, 0, 1)) & (S > max(0, g0 - 0.12)) & (S <= g0)
        l3 = np.zeros_like(l1)
    if 0.02 < tt < 0.13:                                                                   # (the smear of light ahead of the tip)
        i = int(np.searchsorted(L, head)); i = min(i, len(P) - 2); a, b = P[i], P[min(i + 6, len(P) - 1)]
        T = (b - a) / (np.linalg.norm(b - a) + 1e-9); Nn = np.array([-T[1], T[0]])
        rx, ry = XX - a[0], YY - a[1]; along, across = rx * T[0] + ry * T[1], rx * Nn[0] + ry * Nn[1]
        glint |= (along > -4) & (along < 36) & (np.abs(across) < 4 * (1 - np.clip((along + 4) / 40, 0, 1)) + 0.4)
    rng = np.random.default_rng(10 + k)
    if 0.09 < tt < 0.48:                                                                   # (flakes torn off the chipped lower lip at the bite)
        ph0 = tt; sc = np.linspace(0.3, 0.8, 400); ch = _n(sc, k) - 0.35        # (where the chips are)
        tops = sc[1:-1][(ch[1:-1] > ch[:-2]) & (ch[1:-1] >= ch[2:]) & (ch[1:-1] > 0.1)]
        T0 = P[-1] - P[0]; T0 /= np.linalg.norm(T0)
        for q in range(8):
            sq = 0.3 + 0.5 * (q + rng.uniform(0.1, 0.9)) / 8                                   # (spread along the chipped stretch)
            i = int(np.searchsorted(L, sq)); c = P[min(i, len(P) - 1)]
            dt = rng.uniform(-0.03, 0.03); ph = (ph0 - 0.12 - dt) / 0.3
            thk = (UP + DN) * fat; sp = rng.uniform(0.5, 3.0) * thk * 1.4; ahead = q in (2, 6)
            dx_, dy_ = (T0[0] * 1.2, T0[1] * 1.2 - 0.7) if ahead else (T0[0] * 0.8 + rng.uniform(-0.3, 0.3), T0[1] * 0.8 + 0.6 + rng.uniform(-0.3, 0.3))
            if ahead: sq = rng.uniform(0.7, 0.85); i = int(np.searchsorted(L, sq)); c = P[min(i, len(P) - 1)]
            if not 0 < ph < 1: continue
            big = q % 4 == 0; r = (thk * 0.6 if big else 6.0) * (1 - 0.5 * ph) + 0.6
            cx, cy = c[0] + dx_ * sp * ph + 25 * ph * ph, c[1] + (0 if ahead else DN * prof(np.float64(sq)) * fat * 0.8) + dy_ * sp * ph + 80 * ph * ph
            a_ = math.atan2(dy_, dx_) + ph * rng.uniform(-0.8, 0.8)                            # (aimed the way it flies, turning a little)
            al = (XX - cx) * math.cos(a_) + (YY - cy) * math.sin(a_); ac = -(XX - cx) * math.sin(a_) + (YY - cy) * math.cos(a_)
            u = (al + r) / (2 * r); bulge = 0.35
            l4 |= (u > 0) & (u < 1) & (np.abs(ac + (u - bulge) * r * 0.1) < (r * 2 / 3) / 2 * np.where(u < bulge, u / bulge, (1 - u) / (1 - bulge)) ** 0.8)
    if 0.03 < tt < 0.16 and head > 0.2:                                                                   # (speed lines along the swipe, above and below)
        a0 = max(0.0, head - 0.3); v = np.clip((S - a0) / max(head - a0, 1e-3), 0, 1); fd = np.clip((0.16 - tt) / 0.05, 0, 1)
        l4 |= (np.abs(D + UP * fat * 1.9 - 3) < (0.3 + (DN + UP) * fat * 0.125 * v ** 1.5) * fd) & (S > a0) & (S < head) & (fd > 0.1)
    if 0.6 < tt < 0.85:                                                                    # (flakes off the front as it is taken away)
        i = int(np.searchsorted(L, min(tail, 1))); i = min(i, len(P) - 1); c = P[i]
        for q in range(4):
            cx, cy = c[0] + rng.uniform(-10, 10), c[1] + rng.uniform(2, 22); r = rng.uniform(1.5, 3)
            l4 |= (np.abs(XX - cx) + np.abs(YY - cy) * 1.6) < r
    near = l1.copy()
    for _ in range(3): near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
    heavy = near & ~l1 & (D > 0) & (S > 0.01) & (S < 0.97) & (S > tail + 0.08)
    return l1, l2, l3, l4 & ~l1, heavy, glint, trail


def paint(layers, which=(1, 2, 3, 4), names=("top", "mid", "bot"), t=0.3, crop=None):
    img = np.zeros((H, W, 3)); img[:] = BG
    def put(m, col, line=True):
        if not m.any(): return
        if not line: img[m] = col; return
        ring = np.zeros_like(m)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)): ring |= np.roll(m, (dy, dx), (0, 1))
        img[ring & ~m] = INK; img[m] = col
    ms = [claw(n, t) for n in names]
    if 1 in which:
        hv = np.zeros((H, W), bool)
        for c in ms: hv |= c[4]
        img[hv] = INK
    for c in ms: img[c[6]] = (236, 238, 240); img[c[5]] = L3C                             # (light: no outline)
    for lay, col in ((1, L1C), (2, L2C), (3, L3C), (4, L4C)):
        if lay in which:
            m = np.zeros((H, W), bool)
            for c in ms: m |= c[lay - 1]
            put(m, col, lay != 4)
    im = Image.fromarray(img.astype(np.uint8))
    return im.crop(crop) if crop else im


def sheet(out):
    pad = 12; tw = 330; im = Image.new("RGB", (pad + 4 * (tw + pad), 1700), (245, 245, 245)); d = ImageDraw.Draw(im); y = 8
    def put(img, x, y_, lab):
        img = img.resize((tw, int(img.height * tw / img.width)), Image.LANCZOS) if img.width != tw else img
        im.paste(img, (x, y_ + 14)); d.text((x, y_), lab, fill=(0, 0, 0)); return img.height + 20
    d.text((pad, y), "1) one claw mark (the middle one) = L1 body / L2 gash / L3 edge / L4 debris (particles)  - held, t=0.3s", fill=(0, 0, 0)); y += 18
    cb = (20, 100, 650, 330)
    hh = 0
    for k, (lab, wh) in enumerate((("L1 body", (1,)), ("L2 gash", (2,)), ("L3 edge", (3,)), ("L1+L2+L3", (1, 2, 3)))):
        hh = put(paint(None, wh, ("mid",), 0.3, cb), pad + k * (tw + pad), y, lab)
    y += hh + 6
    d.text((pad, y), "2) the swipe: three marks of one paw, designed from the feel of the front sketch (middle leads, longest and fattest)", fill=(0, 0, 0)); y += 18
    big = paint(None, (1, 2, 3, 4), t=0.3); im.paste(big, (pad, y)); sk = Image.open("/root/.claude/uploads/d0040987-1536-5be0-98ea-89f6e62f995a/8d7d9b93-image.png").convert("RGB").resize((2000, 1500))
    sk = sk.crop((X0, Y0, X0 + int(W / SK), Y0 + int(H / SK))).resize((W, H)); im.paste(sk.resize((W // 2, H // 2)), (pad + W + 20, y)); d.text((pad + W + 20, y + H // 2 + 4), "(the owner's front sketch)", fill=(0, 0, 0))
    big2 = paint(None, (1, 2, 3, 4), t=0.12); im.paste(big2.resize((W // 2, H // 2)), (pad + W + 20 + W // 2 + 20, y)); d.text((pad + W + 40 + W // 2, y + H // 2 + 4), "(at 0.12s: landing, L4 lines)", fill=(0, 0, 0))
    y += H + 16
    d.text((pad, y), "3) over time (all three): glint, tear (middle first), overshoot, hold, gash closes, taken away from the start", fill=(0, 0, 0)); y += 18
    times = [(0.015, "0.015s glint (anticipation)"), (0.06, "0.06s tearing"), (0.1, "0.10s"), (0.14, "0.14s landed (1.35x, hole widest)"), (0.2, "0.20s settled (1.0x)"),
             (0.35, "0.35s hold (slow widen)"), (0.6, "0.60s gash closing"), (0.7, "0.70s taken away, flaking"), (0.8, "0.80s last of it"), (0.9, "0.90s gone")]
    for k, (t, lab) in enumerate(times):
        x0 = pad + (k % 4) * (tw + pad); y0 = y + (k // 4) * (int(H * tw / W) + 22)
        put(paint(None, (1, 2, 3, 4), t=t), x0, y0, lab)
    y += -(-len(times) // 4) * (int(H * tw / W) + 22) + 6
    im.crop((0, 0, im.width, y)).save(out)


if __name__ == "__main__" and (len(sys.argv) < 3):
    sheet(sys.argv[1] if len(sys.argv) > 1 else "claw_layers.png")


# ---- revision B: the feel of the owner's sword-qi example (a band of bright brushed strands, thin dark lines between them,
# a fringe on its edge, the tail fanning out into dry-brush strands) - as three claw marks of one paw -------------------
STRANDS = 6                                                # (strands across a mark)


def profB(s):
    """Thin where the claw came in (a fan of strands), swelling as it is dragged through, fullest near the end,
    then a quick round-to-pointed end where the claw leaves."""
    return np.clip(s / 0.78, 0, 1) ** 0.9 * np.where(s < 0.78, 1, np.clip((1 - s) / 0.22, 0, 1) ** 0.6)


def clawB(name, t):
    """Layers of one claw mark at time t, revision B: L1 band, L2 dark strand lines, L3 lit core, L4 fringe/flecks."""
    S, D, P, L = FIELD[name]; k = list(LINES).index(name); fat = FAT[name]
    tt = t - DELAY[name]
    head = np.clip((tt - 0.02) / 0.1, 0, 1) ** 0.75                                       # (swept from its start to its end in 0.1 s)
    grow = np.interp(tt, [0.02, 0.12, 0.16, 0.24, 0.5], [0.7, 1.25, 1.25, 1.0, 1.0])
    gone = np.clip((tt - 0.45) / 0.35, 0, 1) ** 1.3                                        # (from 0.45 s the strands thin away, tail first)
    HW = 24.0 * fat * grow                                                                 # (half-width at the fullest, sheet px)
    w = HW * profB(S) * np.clip((head - S) / 0.06 + 0.35, 0.35, 1)                         # (the leading end still opening)
    across = D / np.maximum(w, 1e-3)                                                       # (-1 upper edge .. +1 lower edge)
    live = (S <= head) & (S > 0.0) & (np.abs(across) <= 1) & (w > 0.6)
    # the strands: STRANDS lanes across; in the tail each lane is its own stroke, ending at its own place (dry brush)
    lane = np.clip(((across + 1) / 2 * STRANDS).astype(int), 0, STRANDS - 1)
    rng = np.random.default_rng(30 + k); start = rng.uniform(0.0, 0.3, STRANDS); start[STRANDS // 2] = 0.0
    fade = np.clip(gone * 1.25 - rng.uniform(0, 0.25, STRANDS), 0, 1)                      # (each strand goes in its own time)
    st = start[lane] + fade[lane] * (1.02 - start[lane])
    inlane = np.abs(((across + 1) / 2 * STRANDS) % 1 - 0.5)                                  # (0 mid-lane .. 0.5 between lanes)
    gap = np.clip(0.35 - (S - st) * 2.2, 0, 0.35)                                          # (near its tail a strand narrows to a hair)
    l1 = live & (S >= st) & (inlane < 0.5 - gap)
    # L2: thin dark lines between some lanes, long and broken, running from the tail most of the way to the end
    l2 = np.zeros_like(l1)
    for q in range(1, STRANDS):
        if q % 2 == 0 and q != STRANDS // 2: continue
        a0 = rng.uniform(0.05, 0.25); b0 = rng.uniform(0.6, 0.85)
        brk = (np.sin(S * rng.uniform(30, 55) + q) > -0.75)
        l2 |= l1 & (np.abs((across + 1) / 2 * STRANDS - q) < 0.28 + 0.25 * profB(S)) & (S > a0) & (S < b0) & brk
    # L3: the lit core - the upper-middle lanes over the fullest part, brightest just behind the leading end
    l3 = l1 & ~l2 & (across < 0.15) & (across > -0.75) & (S > 0.4) & (S < 0.97) & (gone < 0.6)
    # L4: the fringe - short flecks off the lower edge and the ends of the strands, and a spray at the leading end
    l4 = np.zeros_like(l1)
    if tt > 0.02:
        for q in range(10):
            sq = rng.uniform(0.15, 0.95); side = 1 if q % 3 else -1
            if sq > head: continue
            ph = np.clip((tt - 0.02 - sq * 0.1) / 0.5, 0, 1)
            i = int(np.searchsorted(L, sq)); c = P[min(i, len(P) - 1)]; T = P[min(i + 3, len(P) - 1)] - P[max(i - 3, 0)]; T = T / (np.linalg.norm(T) + 1e-9)
            nrm = np.array([-T[1], T[0]]); base = c + nrm * side * (HW * profB(np.float64(sq)) + 3) + T * ph * 30 + nrm * side * ph * 14
            ln_ = rng.uniform(6, 16) * (1 - ph); al = (XX - base[0]) * T[0] + (YY - base[1]) * T[1]; ac = -(XX - base[0]) * T[1] + (YY - base[1]) * T[0]
            l4 |= (al > -ln_) & (al < ln_) & (np.abs(ac) < 1.6 * (1 - np.abs(al) / max(ln_, 1e-3)) + 0.2) & (ph < 1)
    glint = np.zeros_like(l1); trail = np.zeros_like(l1)
    if 0.0 < t < 0.03:                                                                     # (a hairline glint racing ahead first)
        g0 = t / 0.03 * 0.15; v = np.clip((S - g0) / 0.15, 0, 1)
        glint = (np.abs(D) < 0.4 + 1.4 * v) & (S > g0) & (S < g0 + 0.15)
    if 0.02 < tt < 0.13 and head < 1:                                                      # (a flash at the leading end as it sweeps)
        i = min(int(np.searchsorted(L, head)), len(P) - 1); c = P[i]
        glint |= np.hypot((XX - c[0]) / 1.8, YY - c[1]) < HW * 0.8
    heavy = np.zeros_like(l1)
    return l1, l2, l3, l4 & ~l1, heavy, glint, trail


def sheetB(out):
    global claw
    claw = clawB
    sheet(out)


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "B":
    sheetB(sys.argv[1])
