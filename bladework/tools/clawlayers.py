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


# ---- revision C: the owner's reference (IMG_3413-3416: white claw slashes in Minecraft) -----------------------------
# Pure white crescents, no ink outline, a soft glow; the outer edge one clean arc, the inner edge stepped and jagged like
# lightning, with little white chips coming off it; thick toward one end, drawn out to a long needle at the other; two or
# three side by side; pixel-blocky; starburst splats of dust on the ground. Layers:
#   L1 slash   the white crescent (smooth outer arc, stepped inner edge)
#   L2 shade   a slightly darker band along the jagged inner edge (the only depth it has)
#   L3 glow    the soft halo round it
#   L4 bits    chips flaking off the jagged edge, the glint before it, starburst splats on the ground (particles)
PIX = 4                                                    # (one Minecraft texel = 4 sheet px)
BGC = (52, 58, 66)


def _designC(x0, y0, length, fall, n=14):
    """A claw's crescent: nearly level where it enters, curving down harder and harder (the curve of a claw)."""
    return [(x0 + length * (i / (n - 1)) ** 0.92, y0 + fall * (i / (n - 1)) ** 2.4) for i in range(n)]


LINES_C = {"top": _designC(660, 430, 900, 330), "mid": _designC(620, 590, 960, 380), "bot": _designC(660, 810, 880, 330)}
FIELD_C = {}
for _n, _pts in LINES_C.items():
    _P = (_cr(_pts) - [X0, Y0]) * SK
    _L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_P, axis=0), axis=1))]); _L /= _L[-1]
    _best = np.full(XX.shape, 1e9); _S = np.zeros(XX.shape); _D = np.zeros(XX.shape)
    for _i in range(len(_P) - 1):
        _a, _b = _P[_i], _P[_i + 1]; _ab = _b - _a; _u = np.clip(((XX - _a[0]) * _ab[0] + (YY - _a[1]) * _ab[1]) / (_ab @ _ab), 0, 1)
        _px, _py = _a[0] + _u * _ab[0], _a[1] + _u * _ab[1]; _d = np.hypot(XX - _px, YY - _py); _m = _d < _best
        _best[_m] = _d[_m]; _S[_m] = (_L[_i] + _u * (_L[_i + 1] - _L[_i]))[_m]
        _D[_m] = (np.sign((XX - _px) * -_ab[1] + (YY - _py) * _ab[0]) * _d)[_m]
    FIELD_C[_n] = (_S, _D, _P, _L)


def profC(s):
    """A needle where it enters, swelling along the claw's drag, fullest at 0.72, then a short hard point."""
    return np.where(s < 0.72, np.clip(s / 0.72, 0, 1) ** 1.3, np.clip((1 - s) / 0.28, 0, 1) ** 0.55)


def clawC(name, t):
    S, D, P, L = FIELD_C[name]; k = list(LINES_C).index(name); fat = FAT[name]
    tt = t - DELAY[name]
    head = np.clip((tt - 0.02) / 0.09, 0, 1) ** 0.7
    grow = np.interp(tt, [0.02, 0.11, 0.15, 0.22], [0.7, 1.3, 1.3, 1.0])
    tail = np.clip((tt - 0.5) / 0.3, 0, 1) ** 1.5 * 1.05                                    # (it goes from its needle end first)
    Wd = 58.0 * fat * grow * profC(S) * np.clip((head - S) / 0.08 + 0.4, 0.4, 1) * np.clip((S - tail) / 0.12, 0, 1)
    live = (S <= head) & (S >= tail) & (Wd > 0.8)
    up = Wd * 0.38                                                                         # (outer edge: one clean arc)
    per = 0.075 + 0.0 * S; fr = (S / per + 0.37 * k) % 1                                              # (inner edge: steps, like lightning)
    deep = 0.18 + 0.38 * np.abs(np.sin(np.floor(S / per + 0.37 * k) * 2.3 + k)) ** 2            # (each tooth its own depth)
    teeth = 1 - deep * np.floor(fr * 4) / 4                                                # (a saw in four pixel steps)
    dn = Wd * 0.62 * np.where((S > 0.06) & (S < 0.9), np.maximum(teeth, 0.08), 1)
    notch = (S > 0.6) & (S < 0.86) & (np.abs(((S - 0.6) / 0.085) % 1 - 0.5) < 0.12)       # (notches nicked out of the thick end)
    up = np.where(notch, up * 0.45, up)
    l1 = live & (D > -up) & (D < dn)
    l2 = l1 & (D > dn - np.maximum(4.0, Wd * 0.16))                                        # (the shade along the jagged edge)
    near = l1.copy()
    for _ in range(4): near = near | np.roll(near, 1, 0) | np.roll(near, -1, 0) | np.roll(near, 1, 1) | np.roll(near, -1, 1)
    l3 = near & ~l1                                                                        # (glow)
    l4 = np.zeros_like(l1); rng = np.random.default_rng(50 + k)
    if 0.0 < t < 0.025:                                                                    # (a hairline glint racing along first)
        g0 = t / 0.025 * 0.5; l4 |= (np.abs(D) < 1.5) & (S > g0) & (S < g0 + 0.25)
    if tt > 0.03:                                                                          # (chips flaking off the jagged edge, flung out and down)
        for q in range(14):
            sq = rng.uniform(0.25, 0.92)
            if sq > head: continue
            ph = np.clip((tt - 0.03 - sq * 0.09 - rng.uniform(0, 0.08)) / 0.45, 0, 1)
            if not 0 < ph < 1: continue
            i = min(int(np.searchsorted(L, sq)), len(P) - 1); T = P[min(i + 3, len(P) - 1)] - P[max(i - 3, 0)]; T = T / (np.linalg.norm(T) + 1e-9)
            nrm = np.array([-T[1], T[0]]); c = P[i] + nrm * (58 * fat * profC(np.float64(sq)) * 0.62 * rng.choice([1, 0.6]) + 6 + ph * rng.uniform(6, 22)) + T * ph * rng.uniform(5, 25) + np.array([0, 40 * ph * ph])
            ln_ = rng.uniform(6, 12) * (1 - 0.5 * ph); al = (XX - c[0]) * T[0] + (YY - c[1]) * T[1]; ac = -(XX - c[0]) * T[1] + (YY - c[1]) * T[0]
            l4 |= (np.abs(al) < ln_) & (np.abs(ac) < 3.2)
    if 0.08 < tt < 0.6:                                                                    # (starburst splats of dust on the ground beneath)
        ph = (tt - 0.08) / 0.52
        for q in range(3):
            sq = 0.35 + 0.25 * q; i = min(int(np.searchsorted(L, sq)), len(P) - 1); cx, cy = P[i][0] + rng.uniform(-30, 30), min(P[i][1] + 150 + rng.uniform(0, 40), H - 30)
            r = 18 * (0.6 + 0.6 * ph) * (1 - ph * 0.5); th = np.arctan2(YY - cy, XX - cx); rr = np.hypot(XX - cx, YY - cy)
            l4 |= (rr < r * (0.45 + 0.55 * (np.abs(np.cos(th * 4 + q)) ** 3))) & (rng.random() < 2)
    return l1, l2, l3, l4 & ~l1, np.zeros_like(l1), np.zeros_like(l1), np.zeros_like(l1)


def paintC(which=(1, 2, 3, 4), names=("top", "mid", "bot"), t=0.3, crop=None):
    img = np.zeros((H, W, 3)); img[:] = BGC
    ms = [clawC(n, t) for n in names]
    cols = {3: (74, 80, 90), 1: (250, 250, 250), 2: (196, 200, 208), 4: (236, 236, 236)}
    for lay in (3, 1, 2, 4):
        if lay in which:
            m = np.zeros((H, W), bool)
            for c in ms: m |= c[lay - 1]
            if lay == 3 and 1 in which:
                for c in ms: m &= ~c[0]
            img[m] = cols[lay]
    small = img[PIX // 2::PIX, PIX // 2::PIX]                                              # (blocky, as a Minecraft texture is)
    img = np.repeat(np.repeat(small, PIX, 0), PIX, 1)[:H, :W]
    im = Image.fromarray(img.astype(np.uint8))
    return im.crop(crop) if crop else im


def sheetC(out):
    pad = 12; tw = 330; im = Image.new("RGB", (pad + 4 * (tw + pad), 1800), (245, 245, 245)); d = ImageDraw.Draw(im); y = 8
    def put(img, x, y_, lab):
        img = img.resize((tw, int(img.height * tw / img.width)), Image.NEAREST) if img.width != tw else img
        im.paste(img, (x, y_ + 14)); d.text((x, y_), lab, fill=(0, 0, 0)); return img.height + 20
    d.text((pad, y), "1) one claw slash (the middle one) = L1 slash / L2 shade on the jagged edge / L3 glow / L4 bits (particles) - held, t=0.3s", fill=(0, 0, 0)); y += 18
    cb = (0, 80, 660, 450); hh = 0
    for k, (lab, wh) in enumerate((("L1 slash", (1,)), ("L1+L2 shade", (1, 2)), ("L1+L2+L3 glow", (1, 2, 3)), ("all + L4 bits", (1, 2, 3, 4)))):
        hh = put(paintC(wh, ("mid",), 0.3, cb), pad + k * (tw + pad), y, lab)
    y += hh + 6
    d.text((pad, y), "2) the swipe: three claw slashes side by side (one paw), next to the owner's reference", fill=(0, 0, 0)); y += 18
    im.paste(paintC(t=0.3), (pad, y))
    ref = Image.open("/root/.claude/uploads/d0040987-1536-5be0-98ea-89f6e62f995a/de15d197-image.png").convert("RGB").crop((600, 400, 1250, 980)).resize((W // 2 + 60, H // 2 + 60))
    im.paste(ref, (pad + W + 20, y)); d.text((pad + W + 20, y + H // 2 + 64), "(the owner's reference)", fill=(0, 0, 0))
    y += H + 16
    d.text((pad, y), "3) over time: glint, swipe (middle first), 1.3x on landing, hold, goes from its needle end", fill=(0, 0, 0)); y += 18
    times = [(0.012, "0.012s glint"), (0.05, "0.05s swiping"), (0.09, "0.09s"), (0.13, "0.13s landed (1.3x)"), (0.22, "0.22s settled"),
             (0.4, "0.40s hold"), (0.6, "0.60s going (from the needle)"), (0.72, "0.72s"), (0.85, "0.85s gone")]
    for k, (t, lab) in enumerate(times):
        x0 = pad + (k % 4) * (tw + pad); y0 = y + (k // 4) * (int(H * tw / W) + 22)
        put(paintC(t=t), x0, y0, lab)
    y += -(-len(times) // 4) * (int(H * tw / W) + 22) + 6
    im.crop((0, 0, im.width, y)).save(out)


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "C":
    sheetC(sys.argv[1])


# ---- revision D: drawn on the texel grid itself (one Minecraft texel = PIX sheet px) --------------------------------
# Each slash is an arc of ~70 deg: a needle where the claw enters, swelling steadily to a fat end that stops hard on a
# slanted chisel cut. The outer (convex) edge is one clean arc; the inner (concave) edge is 5 deliberate lightning
# teeth, each ramping back toward the fat end and dropping sheer, shrinking toward the needle.
TW_, TH_ = W // PIX, (H - 2) // PIX                        # (165 x 112 texels)
TY, TX = np.mgrid[0:TH_, 0:TW_].astype(float) + 0.5
CEN = (54.0, 128.0)
SL_D = {"top": (86.0, 118.0, 46.0, 0.9), "mid": (70.0, 112.0, 40.0, 1.0), "bot": (54.0, 106.0, 34.0, 0.85)}   # (radius, from, to deg, fat)
_RR = np.hypot(TX - CEN[0], TY - CEN[1]); _PH = np.degrees(np.arctan2(CEN[1] - TY, TX - CEN[0]))
GROUND = TH_ - 9                                            # (the ground line the splats lie on)


def clawD(name, t):
    R, a0, a1, fat = SL_D[name]; k = list(SL_D).index(name); tt = t - DELAY[name]
    s = (a0 - _PH) / (a0 - a1)                              # (0 at the needle, 1 at the fat end)
    off = _RR - R                                           # (+ outward, toward the clean arc; - inward, the teeth)
    grow = np.interp(tt, [0.02, 0.11, 0.15, 0.22], [0.75, 1.3, 1.3, 1.0])
    peak = 0.16 * R * np.radians(a0 - a1) * fat * grow    # (peak width ~13% of the length)
    w = peak * np.clip(s, 0, 1) ** 1.15
    up, dn0 = w * 0.42, w * 0.58
    n_t = 5; u = (s - 0.18) / (1.02 - 0.18) * n_t; f = u % 1; idx = np.floor(u)
    size = np.clip((idx + 1) / n_t, 0, 1) ** 0.7 * (0.4 + 0.2 * ((idx * 7 + k) % 3) / 2)   # (each tooth 40-60% deep, smaller to the needle)
    dn = np.where((u >= 0) & (u < n_t), np.maximum(dn0 * (1 - 3.0 * size * f), 1.2 - up), dn0)                  # (ramp back to the fat end, then sheer)
    across = np.clip(off / np.maximum(w, 1e-3), -1, 1)
    head = np.clip((tt - 0.02) / 0.09, 0, 1) * 1.08
    tail = np.clip((tt - 0.5) / 0.3, 0, 1) ** 1.4 * 1.1
    body = (off < up) & (off > -dn) & (s > 0.06) & (s < 1.0 - 0.07 * (across + 1))       # (the chisel: a slanted hard cut)
    front = s < head - 0.06 * (across + 1)                                                 # (a hard angled cut while it's drawn in)
    back = s > tail + 0.06 * (1 - across)
    l1 = body & front & back & (w > 0.6)
    l2 = l1 & (off < -dn + 2.0)                                                            # (the shade, 2 texels on the jagged edge)
    g1 = l1 | np.roll(l1, 1, 0) | np.roll(l1, -1, 0) | np.roll(l1, 1, 1) | np.roll(l1, -1, 1)
    g2 = g1 | np.roll(g1, 1, 0) | np.roll(g1, -1, 0) | np.roll(g1, 1, 1) | np.roll(g1, -1, 1)
    l3a, l3b = g1 & ~l1, g2 & ~g1                                                          # (glow: a bright texel ring, a dim one)
    chips = np.zeros_like(l1); splat_w = np.zeros_like(l1); splat_d = np.zeros_like(l1); rng = np.random.default_rng(70 + k)
    if 0 < tt < 0.03:                                                                      # (a hairline glint racing ahead)
        g0 = tt / 0.03; chips |= (np.abs(off) < 0.6) & (s > g0 - 0.3) & (s < g0)
    for q in range(n_t):                                                                    # (a chip or two shed from each tooth tip)
        st = 0.18 + (q + 1) / n_t * 0.84 - 0.01
        for m in range(2):
            t0 = 0.02 + st * 0.09 + rng.uniform(0, 0.12); ph = (tt - t0) / 0.4
            if not (0 < ph < 1) or st > head: continue
            phi = np.radians(a0 - st * (a0 - a1)); dn_tip = 0.16 * R * np.radians(a0 - a1) * fat * st ** 1.15 * 0.58
            rad = R - dn_tip - 1.5 - ph * rng.uniform(3, 8)
            phi_c = phi + np.radians(ph * rng.uniform(6, 14))                              # (trailing back behind the swing)
            cx, cy = CEN[0] + rad * np.cos(phi_c), CEN[1] - rad * np.sin(phi_c) + 6 * ph * ph
            tx, ty = np.sin(phi_c), np.cos(phi_c); ln_ = rng.integers(1, 4) * (1 - 0.6 * ph) * 0.5 + 0.5
            al = (TX - cx) * tx + (TY - cy) * ty; ac = -(TX - cx) * ty + (TY - cy) * tx
            chips |= (np.abs(al) < ln_) & (np.abs(ac) < 0.5)
    if 0.13 <= t < 0.6:                                                                    # (starburst splats lying on the ground beneath)
        ph = (t - 0.13) / 0.47
        for q in range(2):
            cx = CEN[0] + R * np.cos(np.radians(a0 - (0.45 + 0.35 * q) * (a0 - a1))) + rng.uniform(-4, 4); cy = GROUND + rng.uniform(-2, 3)
            dx, dy = (TX - cx), (TY - cy) * 1.8                                             # (flattened: it lies on the ground)
            rr = np.hypot(dx, dy); th = np.arctan2(dy, dx); r = (3.5 + 2.0 * ph) * (1 - 0.7 * max(0, ph - 0.6) / 0.4)
            star = rr < r * (0.35 + 0.65 * np.abs(np.cos(th * 4 + q)) ** 4)
            (splat_w if (q + k) % 2 else splat_d)[...] |= star & (ph < 0.97)
    return dict(l1=l1, l2=l2, l3a=l3a, l3b=l3b, chips=chips & ~l1, sw=splat_w, sd=splat_d)


def paintD(which=(1, 2, 3, 4), names=("top", "mid", "bot"), t=0.3, crop=None):
    img = np.zeros((TH_, TW_, 3)); img[:] = BGC
    img[GROUND - 1:] = (62, 68, 74)                                                        # (the ground, faintly)
    ms = [clawD(n, t) for n in names]
    def lay(key, col):
        m = np.zeros((TH_, TW_), bool)
        for c in ms: m |= c[key]
        img[m] = col
    if 4 in which: lay("sd", (22, 24, 30)); lay("sw", (236, 238, 242))
    if 3 in which: lay("l3b", (96, 104, 116)); lay("l3a", (160, 168, 180))
    if 1 in which: lay("l1", (252, 252, 252))
    if 2 in which:
        m = np.zeros((TH_, TW_), bool)
        for c in ms: m |= c["l2"]
        img[m] = (206, 212, 222)
    if 4 in which: lay("chips", (244, 246, 250))
    img = img[:, ::-1]                                                                     # (mirrored: fat end low on the left, needle up to the right, as in the reference)
    im = Image.fromarray(np.repeat(np.repeat(img, PIX, 0), PIX, 1).astype(np.uint8))
    return im.crop(crop) if crop else im


def sheetD(out):
    pad = 12; tw = 330; im = Image.new("RGB", (pad + 4 * (tw + pad), 1900), (245, 245, 245)); d = ImageDraw.Draw(im); y = 8
    def put(img, x, y_, lab):
        img = img.resize((tw, int(img.height * tw / img.width)), Image.NEAREST) if img.width != tw else img
        im.paste(img, (x, y_ + 14)); d.text((x, y_), lab, fill=(0, 0, 0)); return img.height + 20
    d.text((pad, y), "1) one claw slash (the middle one), t=0.3s: L1 slash / +L2 shade on the teeth / +L3 glow / +L4 chips & ground splats (particles)", fill=(0, 0, 0)); y += 18
    hh = 0
    for k, (lab, wh) in enumerate((("L1 slash", (1,)), ("L1+L2 shade", (1, 2)), ("L1+L2+L3 glow", (1, 2, 3)), ("all + L4 bits", (1, 2, 3, 4)))):
        hh = put(paintD(wh, ("mid",), 0.3), pad + k * (tw + pad), y, lab)
    y += hh + 6
    d.text((pad, y), "2) the swipe: three claw slashes, one paw (t=0.3s), next to the owner's reference", fill=(0, 0, 0)); y += 18
    full = paintD(t=0.3); im.paste(full, (pad, y))
    ref = Image.open("/root/.claude/uploads/d0040987-1536-5be0-98ea-89f6e62f995a/de15d197-image.png").convert("RGB").crop((600, 400, 1250, 980)).resize((W // 2 + 60, H // 2 + 60))
    im.paste(ref, (pad + W + 20, y)); d.text((pad + W + 20, y + H // 2 + 64), "(the owner's reference)", fill=(0, 0, 0))
    y += full.height + 16
    d.text((pad, y), "3) over time: glint, drawn in needle-first with a hard front (middle first), 1.3x on landing, splats on the ground, goes from the needle", fill=(0, 0, 0)); y += 18
    times = [(0.012, "0.012s glint"), (0.05, "0.05s drawing in"), (0.09, "0.09s"), (0.13, "0.13s landed (1.3x)"), (0.22, "0.22s settled"),
             (0.4, "0.40s hold"), (0.6, "0.60s going (from the needle)"), (0.72, "0.72s"), (0.85, "0.85s gone")]
    rh = int(full.height * tw / full.width) + 22
    for k, (t, lab) in enumerate(times):
        put(paintD(t=t), pad + (k % 4) * (tw + pad), y + (k // 4) * rh, lab)
    y += -(-len(times) // 4) * rh + 6
    im.crop((0, 0, im.width, y)).save(out)


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "D":
    sheetD(sys.argv[1])


# ---- revision E: one scythe-shaped curve, translated (not nested) into three parallel slashes ----------------------
# The curve: fat end low-left, starting fairly flat, hooking up steeply into a needle high-right (chord ~55 deg), concave
# side up-left. Three copies of exactly the same slash, offset ~1.2x the peak width across and ~12% along.
EW, EH = 220, 150                                           # (texels)
EY, EX = np.mgrid[0:EH, 0:EW].astype(float) + 0.5
EGROUND = EH - 8


def _bez(F, C, N, n=120):
    u = np.linspace(0, 1, n)[:, None]; return (1 - u) ** 2 * np.array(N) + 2 * u * (1 - u) * np.array(C) + u * u * np.array(F)   # (0 at the needle)


E_BASE = _bez(F=(50, 120), C=(104, 121), N=(150, 22))
_ch = E_BASE[0] - E_BASE[-1]; E_LEN = float(np.sum(np.linalg.norm(np.diff(E_BASE, axis=0), axis=1)))
E_ALONG = _ch / np.linalg.norm(_ch); E_ACROSS = np.array([E_ALONG[1], -E_ALONG[0]])     # (across: down-right)
E_PEAK = E_LEN / 10.0
E_SLASH = {"top": (-1, 0.1), "mid": (0, 0.0), "bot": (1, -0.1)}                     # (across steps, along fraction)


def _fieldE(P):
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); L /= L[-1]
    best = np.full(EX.shape, 1e9); S = np.zeros(EX.shape); D = np.zeros(EX.shape)
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; ab = b - a; u = np.clip(((EX - a[0]) * ab[0] + (EY - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        px, py = a[0] + u * ab[0], a[1] + u * ab[1]; d = np.hypot(EX - px, EY - py); m = d < best
        best[m] = d[m]; S[m] = (L[i] + u * (L[i + 1] - L[i]))[m]; D[m] = (np.sign((EX - px) * -ab[1] + (EY - py) * ab[0]) * d)[m]
    mid = (P[0] + P[-1]) / 2; j = int(np.argmin(np.linalg.norm(P - mid, axis=1)))                 # (the chord's middle is on the concave side)
    ab = P[min(j + 1, len(P) - 1)] - P[max(j - 1, 0)]; cs = np.sign((mid[0] - P[j][0]) * -ab[1] + (mid[1] - P[j][1]) * ab[0])
    return S, D * -cs, P, L                                                                 # (D > 0 on the convex side, < 0 toothed)


FIELD_E = {n: _fieldE(E_BASE + E_ACROSS * a * 2.0 * E_PEAK + E_ALONG * b * E_LEN + np.array([4, -2])) for n, (a, b) in E_SLASH.items()}


def clawE(name, t):
    S, D, P, L = FIELD_E[name]; k = list(E_SLASH).index(name); tt = t - DELAY[name]
    grow = np.interp(tt, [0.02, 0.11, 0.15, 0.22], [0.75, 1.3, 1.3, 1.0])
    thin = 1 - np.clip((tt - 0.58) / 0.22, 0, 1) ** 1.2                                    # (it thins to nothing as it breaks up)
    Sc = np.clip(S, 0, 1)
    prof = np.where(Sc < 0.35, 0.62 * (Sc / 0.35) ** 0.9, np.where(Sc < 0.8, 0.62 + 0.38 * ((Sc - 0.35) / 0.45) ** 0.7, np.clip((1.0 - Sc) / 0.2, 0, 1) ** 0.9))
    w = E_PEAK * grow * thin * prof                                                        # (a needle; held fat from 0.35; a long wedge point at the fat end)
    up, dn0 = w * np.where(Sc > 0.8, 0.62, 0.45), w * np.where(Sc > 0.8, 0.38, 0.55)          # (the wedge leans toward the clean arc, pointing down-left)
    n_t = 5; u = (S - 0.22) / (0.8 - 0.22) * n_t; f = u % 1; idx = np.floor(u)
    size = 0.4 + 0.15 * ((idx * 2 + k) % 3) / 2                                             # (each step 30-45% of the width deep)
    dn = np.where((u >= 0) & (u < n_t), np.maximum(dn0 - size * w * (1 - f) ** 1.3, 1.0 - up), dn0)   # (a long ramp, then a sheer drop: shingles leaning to the needle)
    nick = (S > 0.06) & (S < 0.3) & (((S * E_LEN / 3.5) + 0.4 * k) % 1 < 0.3)                # (finer 1-texel nicks toward the needle)
    dn = np.where(nick, dn - 1.0, dn)
    across = np.clip(D / np.maximum(w, 1e-3), -1, 1)
    head = np.clip((tt - 0.02) / 0.09, 0, 1) * 1.1
    tail = np.clip((tt - 0.45) / 0.35, 0, 1) ** 1.1 * 1.1
    body = (D < up) & (D > -dn) & (S > 0.03) & (S < 1.0)
    l1 = body & (S < head - 0.05 * (1 - across)) & (S > tail) & (w > 0.7)                  # (a hard angled front while drawn in)
    l2 = l1 & (D < -dn + 2.0)
    g1 = l1 | np.roll(l1, 1, 0) | np.roll(l1, -1, 0) | np.roll(l1, 1, 1) | np.roll(l1, -1, 1)
    g2 = g1 | np.roll(g1, 1, 0) | np.roll(g1, -1, 0) | np.roll(g1, 1, 1) | np.roll(g1, -1, 1)
    outer = D > 0
    l3a = g1 & ~l1 & outer; l3b = ((g2 & ~g1) & outer) | (g1 & ~l1 & ~outer)               # (glow mostly on the clean arc; faint on the teeth)
    bits = np.zeros_like(l1); sw = np.zeros_like(l1); sd = np.zeros_like(l1); rng = np.random.default_rng(90 + k)
    if 0.0 < tt < 0.11:                                                                    # (the glint, on the slash's own path, just ahead of the front)
        h = np.clip((tt - 0.02) / 0.09, 0, 1) * 1.1; bits |= (np.abs(D) < 0.8) & (S > h - 0.01) & (S < h + 0.05) & (S < 0.97) & (S > 0.02)
    def chip(sq, t0, kick, tick):
        ph = (tt - t0) / 0.42
        if not 0 < ph < 1 or sq > head: return
        i = min(int(np.searchsorted(L, sq)), len(P) - 1); T = P[min(i + 2, len(P) - 1)] - P[max(i - 2, 0)]; T = T / np.linalg.norm(T)
        c = P[i] + E_ACROSS * (E_PEAK * 0.45 + 2 + ph * kick * 0.6) - T * ph * kick + np.array([0, -ph * rng.uniform(4, 10) + 14 * ph * ph])   # (drifting up and back, then falling)
        hw, hh = (1.5, 0.5) if tick else (1.0, rng.choice([1.0, 1.5]))                       # (2x2 / 2x3 squares, and 3x1 ticks)
        bits[...] |= (np.abs(EX - c[0]) < hw * (1 - 0.3 * ph) + 0.01) & (np.abs(EY - c[1]) < hh + 0.01)
    for q in range(6):                                                                     # (5-6 chips a slash, mostly off the fat end)
        sq = rng.uniform(0.55, 0.92); chip(sq, 0.02 + sq * 0.09 + rng.uniform(0.0, 0.08), rng.uniform(6, 14), q % 3 == 0)
    for q in range(3):                                                                     # (as it thins away, its last bits burst off the fat end)
        chip(0.7 + 0.08 * q, 0.6 + 0.03 * q, rng.uniform(6, 12), q == 1)
    if 0.13 <= t < 0.6:                                                                    # (starburst splats on the ground)
        ph = (t - 0.13) / 0.47
        for q in range(3):
            if ph < 0.25 * q * rng.uniform(0.5, 1.2): continue                                # (each its own moment)
            cx = P[-1][0] + rng.uniform(-6, 16) * (1 + 0.4 * q); cy = EGROUND + 1 + rng.uniform(-1, 2)   # (clustered under the fat end)
            dx, dy = EX - cx, (EY - cy) * 2.0; rr = np.hypot(dx, dy); th = np.arctan2(dy, dx); r = rng.uniform(4.8, 8.4) * (0.55 + 0.45 * min(1.0, ph * 9)) * (1 - 0.7 * max(0, ph - 0.6) / 0.4)
            (sw if (q + k) % 2 else sd)[...] |= (rr < r * (0.35 + 0.65 * np.abs(np.cos(th * 4 + q)) ** 4)) & (ph < 0.97)
    corner = l1 & (D < -dn + 2.0) & (u >= 0) & (u < n_t) & (f < 0.3)                       # (the notch corners, for the shade in colour)
    edge = l1 & (D < -dn + 1.0)                                                            # (the toothed edge itself, one texel)
    rim = l1 & (D > up - 1.0)                                                              # (the clean arc's outermost texel)
    streak = np.zeros_like(l1)                                                             # (broken 1-texel speed streaks along the arc, fat end and teeth)
    fr_ = np.random.default_rng(120 + k)                                                  # (a few warm-grey flecks inside the core, near the teeth)
    for _ in range(5):
        sq = fr_.uniform(0.3, 0.8); i = min(int(np.searchsorted(L, sq)), len(P) - 1)
        cxy = P[i] + E_ACROSS * E_PEAK * fr_.uniform(0.05, 0.25)
        streak |= l1 & (np.abs(EX - cxy[0]) < 0.5) & (np.abs(EY - cxy[1]) < 0.5)
    return dict(D=D, S=S, streak=streak & ~edge, l1=l1, l2=l2, l3a=l3a, l3b=l3b, chips=bits & ~l1, sw=sw, sd=sd, corner=corner, edge=edge, rim=rim, glint=bits & ~l1 & (tt < 0.12))


def paintE(which=(1, 2, 3, 4), names=("top", "mid", "bot"), t=0.3):
    img = np.zeros((EH, EW, 3)); img[:] = BGC; img[EGROUND - 1:] = (62, 68, 74)
    ms = [clawE(n, t) for n in names]
    def lay(key, col):
        m = np.zeros((EH, EW), bool)
        for c in ms: m |= c[key]
        img[m] = col
    if 4 in which: lay("sd", (22, 24, 30)); lay("sw", (236, 238, 242))
    if 3 in which: lay("l3b", (90, 98, 110)); lay("l3a", (160, 168, 180))
    if 1 in which: lay("l1", (252, 252, 252))
    if 2 in which: lay("l2", (206, 212, 222))
    if 4 in which: lay("chips", (244, 246, 250))
    return Image.fromarray(np.repeat(np.repeat(img, PIX, 0), PIX, 1).astype(np.uint8))


def sheetE(out):
    pad = 12; tw = 330; im = Image.new("RGB", (pad + 4 * (tw + pad), 2400), (245, 245, 245)); d = ImageDraw.Draw(im); y = 8
    def put(img, x, y_, lab):
        img = img.resize((tw, int(img.height * tw / img.width)), Image.NEAREST)
        im.paste(img, (x, y_ + 14)); d.text((x, y_), lab, fill=(0, 0, 0)); return img.height + 20
    d.text((pad, y), "1) one claw slash (the middle one), t=0.3s: L1 slash / +L2 shade on the teeth / +L3 glow / +L4 chips & ground splats (particles)", fill=(0, 0, 0)); y += 18
    for k, (lab, wh) in enumerate((("L1 slash", (1,)), ("L1+L2 shade", (1, 2)), ("L1+L2+L3 glow", (1, 2, 3)), ("all + L4 bits", (1, 2, 3, 4)))):
        hh = put(paintE(wh, ("mid",), 0.3), pad + k * (tw + pad), y, lab)
    y += hh + 6
    d.text((pad, y), "2) the swipe: three parallel claw slashes, one paw (t=0.3s), next to the owner's reference", fill=(0, 0, 0)); y += 18
    full = paintE(t=0.3).resize((EW * 3, EH * 3), Image.NEAREST); im.paste(full, (pad, y))
    ref = Image.open("/root/.claude/uploads/d0040987-1536-5be0-98ea-89f6e62f995a/de15d197-image.png").convert("RGB").crop((600, 400, 1250, 980))
    ref.thumbnail((im.width - full.width - 3 * pad, full.height - 20))
    im.paste(ref, (2 * pad + full.width, y)); d.text((2 * pad + full.width, y + ref.height + 4), "(the owner's reference)", fill=(0, 0, 0))
    y += full.height + 16
    d.text((pad, y), "3) over time: glint just ahead, drawn in needle-first with a hard front (middle first), 1.3x on landing, splats, thins away into chips", fill=(0, 0, 0)); y += 18
    times = [(0.03, "0.03s glint leads"), (0.06, "0.06s drawing in"), (0.1, "0.10s"), (0.13, "0.13s landed (1.3x)"), (0.22, "0.22s settled"),
             (0.4, "0.40s hold"), (0.6, "0.60s going (from the needle)"), (0.7, "0.70s thinning, bursting"), (0.85, "0.85s gone")]
    rh = int(EH * PIX * tw / (EW * PIX)) + 22
    for k, (t, lab) in enumerate(times):
        put(paintE(t=t), pad + (k % 4) * (tw + pad), y + (k // 4) * rh, lab)
    y += -(-len(times) // 4) * rh + 6
    im.crop((0, 0, im.width, y)).save(out)


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "E":
    sheetE(sys.argv[1])


# ---- stage 2, detail & colour (on revision E's structure) -----------------------------------------------------------
# The punch is a near-white body: the core stays pure white; the steel and ice-blue live only in the shade (notch
# corners and the toothed edge) and in the glow rim. Chips white with an ice edge; splats white frost and dark soot.
F_WHITE = (255, 253, 248); F_EDGE = (220, 234, 250); F_CORNER = (210, 220, 234); F_STREAK = (217, 222, 232); F_BLOOM = (210, 232, 255); F_RIM = (236, 246, 255)
F_GLOW1 = (150, 210, 255); F_GLOW2 = (70, 120, 190); F_CHIP = (246, 250, 255); F_CHIPE = (170, 214, 255)
F_FROST = (232, 240, 252); F_SOOT = (90, 100, 130)


def _backdrop(kind):
    img = np.zeros((EH, EW, 3))
    if kind == "black":
        return img
    if kind == "dark":
        img[:] = BGC; img[EGROUND - 1:] = (62, 68, 74); return img
    rng = np.random.default_rng(3)                                                         # (a dusk sky and grass, in texels)
    sky = np.linspace(0, 1, EGROUND)[:, None]
    img[:EGROUND] = (np.array([70, 58, 70]) * (1 - sky) + np.array([110, 96, 92]) * sky)[:, None, :].repeat(EW, 1)
    g = np.array([62, 104, 52]) + rng.integers(-10, 10, (EH - EGROUND + 30, EW, 1))
    img[EGROUND - 30:] = g; img[EGROUND - 30:EGROUND - 28] = (78, 124, 64)
    return img


def paintF(which=(1, 2, 3, 4), names=("top", "mid", "bot"), t=0.3, back="dark"):
    img = _backdrop(back)
    ms = [clawE(n, t) for n in names]
    def M(key):
        m = np.zeros((EH, EW), bool)
        for c in ms: m |= c[key]
        return m
    def put(m, col, a=1.0): img[m] = img[m] * (1 - a) + np.array(col) * a
    l1 = M("l1")
    if 4 in which:
        put(M("sd"), F_SOOT, 0.35); put(M("sw"), F_FROST, 1.0)
    if 3 in which:                                                                         # (bloom: screened on, soft, lighter outward to nothing - never an outline;
        A = np.zeros(l1.shape)                                                             #  wide off the clean arc, barely 2 texels on the teeth, none at the wedge's tip)
        for c in ms:
            reach = c["l1"].copy(); dist = np.full(l1.shape, 99.0); dist[reach] = 0
            for r in range(1, 7):
                reach = reach | np.roll(reach, 1, 0) | np.roll(reach, -1, 0) | np.roll(reach, 1, 1) | np.roll(reach, -1, 1)
                dist[reach & (dist > 98)] = r
            outer = np.clip(0.42 * (1 - (dist - 0.5) / 6.0), 0, 0.42) ** 1.2
            inner = np.clip(0.2 * (1 - (dist - 0.5) / 2.0), 0, 0.2)
            a = np.where(c["D"] > 0, outer, inner) * np.clip((0.97 - c["S"]) / 0.12, 0, 1) * (dist < 99)
            A = np.maximum(A, a)
        A = A * ~l1
        img[:] = 255 - (255 - img) * (1 - A[..., None] * np.array(F_BLOOM)[None, None, :] / 255 * 1.6).clip(0, 1)
        put(M("l3a") & ~l1, F_RIM, 0.65)
    if 1 in which:
        put(l1, F_WHITE)
    if 2 in which:
        put(M("streak") & ~M("edge"), (232, 228, 222)); put(M("edge"), F_EDGE); put(M("corner"), F_CORNER)
    if 4 in which:
        ch = M("chips"); put(ch, F_CHIP)
        e = (np.roll(ch, 1, 0) | np.roll(ch, -1, 1)) & ~ch & ~l1; put(e, F_CHIPE, 0.55)     # (an ice edge under each chip)
        gl = M("glint"); put(gl, F_WHITE)
        put((np.roll(gl, 1, 1) | np.roll(gl, -1, 1)) & ~gl & ~l1, F_GLOW1, 0.6)
    return Image.fromarray(np.repeat(np.repeat(img, PIX, 0), PIX, 1).astype(np.uint8))


def sheetF(out):
    pad = 12; tw = 330; im = Image.new("RGB", (pad + 4 * (tw + pad), 2600), (245, 245, 245)); d = ImageDraw.Draw(im); y = 8
    def put(img, x, y_, lab):
        img = img.resize((tw, int(img.height * tw / img.width)), Image.NEAREST)
        im.paste(img, (x, y_ + 14)); d.text((x, y_), lab, fill=(0, 0, 0)); return img.height + 20
    d.text((pad, y), "1) detail & colour, built up (middle slash, t=0.3s): white core / + steel-ice shade on the notch corners & edge / + ice glow rim / + chips, glint, frost & soot splats", fill=(0, 0, 0)); y += 18
    for k, (lab, wh) in enumerate((("L1 white core", (1,)), ("+L2 shade (corners, edge, flecks)", (1, 2)), ("+L3 bloom (additive)", (1, 2, 3)), ("+L4 bits", (1, 2, 3, 4)))):
        hh = put(paintF(wh, ("mid",), 0.3), pad + k * (tw + pad), y, lab)
    y += hh + 6
    d.text((pad, y), "2) the swipe in colour, t=0.3s: on the night and over grass at dusk, next to the owner's reference", fill=(0, 0, 0)); y += 18
    a = paintF(t=0.3, back="grass").resize((EW * 3, EH * 3), Image.NEAREST); im.paste(a, (pad, y))
    ref = Image.open("/root/.claude/uploads/d0040987-1536-5be0-98ea-89f6e62f995a/de15d197-image.png").convert("RGB").crop((600, 400, 1250, 980))
    ref.thumbnail((im.width - a.width - 3 * pad, a.height - 20)); im.paste(ref, (2 * pad + a.width, y))
    d.text((2 * pad + a.width, y + ref.height + 4), "(the owner's reference)", fill=(0, 0, 0))
    b = paintF(t=0.3, back="dark"); b = b.resize((ref.width, int(b.height * ref.width / b.width)), Image.NEAREST)
    if ref.height + 24 + b.height <= a.height: im.paste(b, (2 * pad + a.width, y + ref.height + 22))
    y += a.height + 16
    d.text((pad, y), "3) over time in colour (over grass): glint, draw-in, 1.3x landing, hold, going from the needle, thinning into chips", fill=(0, 0, 0)); y += 18
    times = [(0.03, "0.03s glint leads"), (0.06, "0.06s drawing in"), (0.1, "0.10s"), (0.13, "0.13s landed (1.3x)"), (0.22, "0.22s settled"),
             (0.4, "0.40s hold"), (0.6, "0.60s going (from the needle)"), (0.7, "0.70s thinning, bursting"), (0.85, "0.85s gone")]
    rh = int(EH * tw / EW) + 22
    for k, (t, lab) in enumerate(times):
        put(paintF(t=t, back="grass"), pad + (k % 4) * (tw + pad), y + (k // 4) * rh, lab)
    y += -(-len(times) // 4) * rh + 6
    im.crop((0, 0, im.width, y)).save(out)


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[2] == "F":
    sheetF(sys.argv[1])
