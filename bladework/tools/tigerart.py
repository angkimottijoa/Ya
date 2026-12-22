"""The White Tiger's blows, painted as the Azure Dragon's water is (tools/azureart.py: the same brush, the same ink line, brought
down to the same grain): three claws tearing one crescent, fangs breaking up out of the ground, and the wound in the air the beast
itself comes and goes by. Silver and bone on black ink, with a little gold: the metal beast of the west. All original work.
  python3 tools/tigerart.py <folder>    the pictures alone"""
import math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw
from azureart import Pic, fbm, noise, smooth, spline, _key, D
import azureart
INK = (14, 14, 20); COAL = (34, 37, 50); SLATE = (62, 69, 88); STEEL = (102, 112, 132); SILVER = (152, 163, 178); PALE = (204, 210, 212); BONE = (247, 242, 226); GOLD = (206, 152, 62); GOLDL = (240, 204, 124)
INKS = np.array([INK, COAL, (47, 52, 68), SLATE, (82, 90, 110), STEEL, (127, 138, 155), SILVER, (178, 187, 196), PALE, (228, 228, 220), BONE, GOLD, GOLDL], float)
def out(P, w, h):
    was = azureart.INKS; azureart.INKS = INKS
    try: return P.pixels(w, h)
    finally: azureart.INKS = was


def blade(P, line, wid, side, seed, lo=0.0, hi=1.0, strands=6, tear=0.0, hot=0.0, gold=False):
    """One claw's cut along `line`: black outside, strands of steel along it, its bright edge on the inner side (`side`: which side is its back). `tear` 0..1:
    how far the back of it has come apart into long hairs lying along the cut and lifting off it."""
    n = len(line); t = np.linspace(0, 1, n); on = (t >= lo) & (t <= hi)
    if on.sum() < 5: return
    q = np.clip((t - lo) / max(hi - lo, 1e-3), 0, 1); d = np.gradient(line, axis=0); d /= np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-6)[:, None]; nn = np.stack([d[:, 1], -d[:, 0]], 1) * side
    w = wid(t) * np.clip(q / 0.5, 0, 1) ** 1.1 * np.clip((1 - q) / 0.16, 0, 1) ** 0.75; L, u, W, N_ = line[on], t[on], w[on], nn[on]; r_ = random.Random(seed); s0 = np.linspace(0, 1, len(u))
    # hairs of its back: like brushed fur, each a long dark stroke with a pale heart, rooted on the cut and lifting off it further on
    for k in range(9):
        a = r_.uniform(0.05, 0.62); b = min(0.98, a + r_.uniform(0.2, 0.36)); s = (s0 >= a) & (s0 <= b)
        if s.sum() < 4: continue
        z = np.linspace(0, 1, s.sum()); lift = (0.7 + (0.5 + 1.5 * tear) * r_.uniform(0.5, 1.3) * z ** 1.6 + 1.1 * tear); pts = L[s] + N_[s] * (W[s] * lift)[:, None]; ww = W.max() * r_.uniform(0.10, 0.2) * np.sin(np.pi * z ** 0.7) ** 0.8 * (1 - 0.4 * tear)
        P.draw(pts, ww + 0.5, (COAL, INK, SLATE)[k % 3], 1.5); P.draw(pts, ww * 0.42, (SILVER, STEEL, PALE, BONE)[k % 4])
    P.draw(L, W + 0.4, COAL, 1.9); lay = lambda g: L + N_ * (W * g)[:, None]
    for k in range(strands):
        g = -0.5 + 1.3 * (k + 0.5) / strands + 0.07 * np.sin(u * 8 + k * 1.7 + seed); a, b = r_.uniform(0, 0.3), r_.uniform(0.75, 1); s_ = np.clip((s0 - a) / (b - a), 0, 1); P.draw(lay(g), W * (0.8 / strands) * np.sin(np.pi * s_ ** 0.8) ** 0.7, (SLATE, STEEL, COAL, SILVER, SLATE, STEEL)[k % 6])
    # the tiger's stripes: black wedges bitten into it from the back, slanting the way it goes
    for k in range(5):
        a = 0.22 + 0.15 * k + r_.uniform(-0.03, 0.03); i = int(a * (len(L) - 1)); j = min(len(L) - 1, i + max(3, int(0.09 * len(L))))
        if j - i > 2: z = np.linspace(0, 1, j - i); P.draw(L[i:j] + N_[i:j] * (W[i:j] * (1.0 - 1.25 * z))[:, None], W[i:j] * 0.2 * (1 - z) ** 0.8, INK)
    for g0, wd, col in ((-0.52, 0.34 + 0.3 * hot, PALE), (-0.70, 0.27 + 0.4 * hot, BONE)) + (((0.62, 0.05, GOLDL),) if gold else ((0.55, 0.045, BONE),)): P.draw(lay(g0), W * wd * np.sin(np.pi * (0.04 + 0.92 * s0)) ** 0.7, col)


N_CLAW, SIZE, OUT = 13, 512, 256
def claw(frame, v=0):
    """The swipe: three claws one after another, the middle one the greatest, racing round, hanging an instant, then drawn thin from the tail
    while their backs come away in hairs and slivers fly on ahead."""
    P = Pic(SIZE, SIZE); c = SIZE / 2; T = frame / (N_CLAW - 1); at = lambda a, r: (c + math.cos(a * D) * r * c, c - math.sin(a * D) * r * c)
    for j, (R, wd, late, a0, a1) in enumerate(((0.83, 14, 0.07, -58, 96), (0.42, 13, 0.11, -40, 108), (0.62, 21, 0.0, -78, 118))):
        x = (T - late) / (1 - late)
        if x < 0: continue
        x = min(1, x + 0.05); hi = 1 - (1 - min(1, x / 0.3)) ** 2.6; lo = max(0, (x - 0.46) / 0.56) ** 1.4 * 0.97; tear = max(0, (x - 0.34) / 0.6); hot = max(0, 1 - x / 0.35); tt = np.linspace(0, 1, 90); A = a0 + (a1 - a0) * tt + 9 * x
        rr = R + 0.07 * (tt - 0.45) ** 2 * (1 if j != 1 else 0.6) - 0.05 * tt + 0.03 * tear * tt + (0.012 * np.sin(tt * 11 + j * 2 + v) if v else 0); ln = np.array([at(a, r) for a, r in zip(A, rr)])
        blade(P, ln, lambda t: wd * np.sin(np.pi * (0.03 + 0.80 * t)) ** 0.9 * (1 - 0.35 * tear) * (0.9 + 0.35 * hot), -1, 60 + 7 * j + 31 * v, lo, max(0.1, hi), 6 if j == 2 else 5, tear, hot, j == 2)
        # slivers thrown on ahead of it, and off its back as it goes
        r_ = random.Random(300 + j + 9 * v)
        for k in range(9):
            b = r_.uniform(0.12, 0.62); z = (x - b) / 0.36; a_ = a0 + (a1 - a0) * min(1, 0.25 + 0.85 * b * r_.uniform(0.9, 1.25) + 0.1) + 40 * max(0, z) * r_.uniform(0.5, 1); rad = R + (0.05 + 0.2 * max(0, z)) * r_.uniform(0.3, 1); ln_ = r_.uniform(12, 26)
            if 0 < z < 1 and rad < 0.97: p_ = np.array([at(a_ - ln_ * (1 - q) * 0.5 + ln_ * q * 0.5, rad + 0.012 * math.sin(q * 3)) for q in np.linspace(0, 1, 9)]); w_ = r_.uniform(1.6, 4.0) * np.sin(np.pi * np.linspace(0.05, 0.98, 9) ** 1.3) * (1 - z) ** 0.6; P.draw(p_, w_, (BONE, SILVER, BONE, GOLDL)[k % 4], 1.4)
    P.grain(); return out(P, OUT, OUT)


N_FANG, FANG, FANG_OUT = 12, (460, 360), (204, 160)
def fangs(frame):
    """Fangs driven up out of the ground in a ring as the paw lands: they shoot up leaning outward, stand, and crumble from their roots; black dust rolls out below."""
    P = Pic(*FANG); W, H = FANG; T = frame / (N_FANG - 1); r_ = random.Random(5); order = sorted(range(9), key=lambda k: abs(k - 4) % 2 * 10 - abs(k - 4)); sink = max(0, (T - 0.55) / 0.45)
    for k in order:
        s = (k - 4) / 4; back = abs(k - 4) % 2; late = 0.05 * abs(k - 4); up = 1 - (1 - min(1, max(0, (T - late) / 0.2))) ** 3; r2 = random.Random(70 + k); h = (250 - 120 * abs(s) - 30 * back) * r2.uniform(0.85, 1.1) * up * (1 - 0.55 * sink ** 2); x0 = W / 2 + s * 150; lean = s * 86
        if h < 8: continue
        ln = spline([(x0, H + 10), (x0 + lean * 0.2, H - h * 0.45), (x0 + lean * 0.72, H - h * 0.82), (x0 + lean * 1.25, H - h)], 50); blade(P, ln, lambda t: (30 - 9 * abs(s)) * (1 - t) ** 0.72 * 1.5 + 0.5, 1 if s >= 0 else -1, 90 + k, -0.9, 1.12, 5, 0.25 * sink, max(0, 1 - T / 0.25), back == 0)
    for sd in (-1, 1):                                                   # the dust rolling out along the ground
        for k in range(7):
            r3 = random.Random(200 + k + 9 * sd); z = (T - 0.03 * k) / 0.9
            if not 0 < z < 1: continue
            x = W / 2 + sd * (30 + 190 * z ** 0.6 * r3.uniform(0.5, 1.05)); y = H - 6 - 30 * z * r3.uniform(0.2, 1); pts = azureart._curl(x, y, math.pi if sd < 0 else 0, 62 * (0.4 + 0.6 * math.sin(math.pi * min(1, z + 0.2))), -sd * 4.6, 18); w = 9 * math.sin(math.pi * min(1, z * 0.9 + 0.1)) * (1 - np.linspace(0, 1, 19)[:len(pts)]) ** 0.6 + 0.4; P.draw(pts, w, SLATE, 1.6); P.draw(pts, w * 0.45, PALE)
    if sink: hole = fbm(P.xx * 0.05, P.yy * 0.03, 23, 3); P.a *= smooth(sink * 1.05 - 0.14, sink * 1.05 - 0.10, hole * 0.6 + 0.4 * (1 - P.yy / H))
    P.grain(); return out(P, *FANG_OUT)


N_REND, REND, REND_OUT = 10, (420, 620), (176, 260)
def rend(frame, phase):
    """Three wounds ripped in the air from above, too big to see the paw: long, straight, sharp at both ends; the night behind them shows black. Their lips
    are torn, all the tatters pointing down the way the claws went, white where the light of the world is cut through. They open, breathe, and close to a line."""
    P = Pic(*REND); W, H = REND; T = frame / (N_REND - 1); ph = T * 2 * math.pi
    def fill(pts, col):
        im = Image.new("L", (P.w * 2, P.h * 2)); ImageDraw.Draw(im).polygon([(x * 2, y * 2) for x, y in pts], fill=255); P.over(np.asarray(im.resize((P.w, P.h), Image.BOX)).astype(float) / 255, col)
    for j, (x0, h0, h1, late, big) in enumerate(((112, 74, 500, 0.18, 0.80), (318, 46, 530, 0.3, 0.86), (214, 12, 610, 0.0, 1.25))):
        lo = 0.0; hi = 1.0
        if phase == "open": x = min(1, max(0, (T - late) / (1 - late))); hi = 1 - (1 - min(1, x / 0.45)) ** 2.5; wide = 0.10 + 0.90 * smooth(0.25, 1, x)
        elif phase == "hold": wide = 1 + 0.05 * math.sin(ph + j * 2)
        else: x = min(1, max(0, (T - late * 0.6) / (1 - late * 0.6))); wide = max(0, 1 - x / 0.7) ** 1.3; lo = 0.92 * smooth(0.6, 1.0, x)
        if hi < 0.05 or lo > 0.9: continue
        r_ = random.Random(40 + j); mid = lambda t: x0 + 46 * (1 - t) ** 1.6 - 30 * t; Y = lambda t: h0 + (h1 - h0) * t; belly = lambda t: 34 * big * wide * np.sin(np.pi * np.clip((t - lo) / (hi - lo), 0, 1) ** 0.72) ** 1.15
        def lip(sd):
            """One edge from top to bottom, as pairs (outer white, inner dark): tatter after tatter, each running out along the edge to a point and cut back sharply under it."""
            r2 = random.Random(70 + j * 5 + sd); o = [(mid(lo), Y(lo) - 10)]; i_ = [(mid(lo), Y(lo))]; t = lo + 0.02
            while t < hi - 0.03:
                d = r2.uniform(0.035, 0.085); e = min(hi - 0.02, t + d); w0, w1 = float(belly(t)), float(belly(e)); jut = r2.uniform(3, 11) * (0.35 + 0.65 * min(1, wide)) * math.sin(math.pi * (0.15 + 0.7 * (t - lo) / max(0.05, hi - lo))); lt = 2.4 + 3.4 * min(1, wide)
                i_ += [(mid(t) + sd * w0 * 0.97, Y(t)), (mid(e) + sd * (w1 + jut * 0.35), Y(e))]; o += [(mid(t) + sd * (w0 + lt), Y(t) + 2), (mid(e) + sd * (w1 + lt + jut), Y(e) + 9 + jut)]
                t = e + 0.004
            return o + [(mid(hi), Y(hi) + 16)], i_ + [(mid(hi), Y(hi))]
        (lo_, li), (ro, ri) = lip(-1), lip(1); outer = lo_ + ro[::-1]; inner = li + ri[::-1]
        for a_ in (lo_, ro): P.draw(np.array(a_), np.full(len(a_), 2.0), INK)
        fill(outer, BONE); 
        for a_, sd in ((li, -1), (ri, 1)): P.draw(np.array(a_), np.full(len(a_), 1.3), SILVER if sd < 0 else PALE)
        if wide > 0.05:
            fill(inner, INK); t = np.linspace(lo + 0.06, hi - 0.06, 40); q = np.sin(np.pi * np.linspace(0, 1, 40))
            P.draw(np.stack([mid(t) - belly(t) * 0.42, Y(t)], 1), belly(t) * 0.26 * q, COAL)                                    # (the depth of it: one wall catches a little light)
            for k in range(5):                                       # (something moves in the dark: long pale hairs of light running down it)
                a = r_.random(); z = np.linspace(0, 1, 18); i0 = ((a + (T if phase == "hold" else 0.3 * T)) % 1) * 0.66 + 0.06; tt = lo + (hi - lo) * (i0 + 0.24 * z); f = r_.uniform(-0.6, 0.6); P.draw(np.stack([mid(tt) + belly(tt) * f, Y(tt)], 1), 1.5 * np.sin(np.pi * z) * min(1, wide), (STEEL, SILVER, GOLD)[k % 3])
        for k in range(9):                                            # slivers torn off and hanging by the lips
            t = lo + (hi - lo) * r_.uniform(0.12, 0.85); sd = 1 if k % 2 else -1; ln = r_.uniform(16, 38) * (0.4 + 0.6 * min(1, wide)); z = np.linspace(0, 1, 8); X_ = float(mid(t)) + sd * (float(belly(t)) + r_.uniform(9, 20) * min(1, wide + 0.2)); P.draw(np.stack([X_ + sd * ln * 0.22 * z - 5 * z * z, Y(t) + ln * z], 1), 3.0 * np.sin(np.pi * (0.1 + 0.88 * z)) * min(1, 0.3 + wide), BONE, 1.4)
    P.grain(); return out(P, *REND_OUT)


def _job(j): w, a, f = j; return claw(f, a) if w == "claw" else fangs(f) if w == "fangs" else rend(f, a)
def write_all(folder):
    from multiprocessing import Pool
    J = [("claw", v, f) for v in (0, 1) for f in range(N_CLAW)] + [("fangs", 0, f) for f in range(N_FANG)] + [("rend", p, f) for p in ("open", "hold", "shut") for f in range(N_REND)]
    with Pool(min(8, os.cpu_count() or 2)) as p: got = p.map(_job, J, chunksize=1)
    rows = {}
    for (w, a, f), im in zip(J, got): rows.setdefault({"claw": f"bw_tiger_cut{a}", "fangs": "bw_tiger_fangs", "rend": f"bw_tiger_rend_{a}"}[w], []).append(im)
    for n, r in rows.items(): Image.fromarray(np.concatenate(r, axis=1), "RGBA").save(os.path.join(folder, n + ".png"))
if __name__ == "__main__": os.makedirs(sys.argv[1], exist_ok=True); write_all(sys.argv[1])
