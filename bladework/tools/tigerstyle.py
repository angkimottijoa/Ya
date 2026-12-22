"""The White Tiger's particles, painted as the Azure cut's debris is (waterstyle): flat bands of colour, a darker line where
one band meets the next, a black ink outline - in the tiger's colours (white, silver, steel, charcoal, an ice-blue lit
line). The tiger is metal and the west wind: steel splinters and sparks, gusts, white wisps of its spirit, tufts of
fur, its black stripes flung off like ink, fang-flashes, the ring of its roar, glints, grit, and little rakes of claw.

    python3 tools/tigerstyle.py out.png      # every piece, every frame, every variant
"""
import math, os, random, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import waterstyle
from waterstyle import Canvas, _noise, _seg, _rows

CHAR, STEEL, SILVER, PALE, ICE, WHITE, INK = (34, 37, 50), (102, 112, 132), (178, 187, 196), (228, 228, 220), (240, 204, 124), (247, 242, 226), (14, 14, 20)


def _fill(cv, m, col, lv):
    cv.put(m, col); cv.level[m] = lv; cv.body |= m


def _shade(cv, m, g):
    """Bands over `m` by `g` (0 shade .. 1 lit): steel, silver, pale, an ice line at the lit edge."""
    _fill(cv, m & (g < 0.3), STEEL, 1); _fill(cv, m & (g >= 0.3) & (g < 0.7), SILVER, 2)
    _fill(cv, m & (g >= 0.7), PALE, 3); _fill(cv, m & (g >= 0.9), ICE, 4)


def shard_frames(W=32, H=32, N=6, V=3):
    """bw:tiger_shard: a splinter of steel torn off - a broken polygon, lit facet white, shaded facet steel; it flashes
    as it is thrown, then dulls and shrinks."""
    rows = []
    for v in range(V):
        r_ = random.Random(2100 + 13 * v); a0 = r_.uniform(0, math.tau); out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); L = (W / 2 - 4) * (1 - 0.35 * ph)
            m = waterstyle._shard(cv, W / 2, H / 2, L, 1.0, a0, 2150 + 13 * v, pts=4)
            g = 0.5 + 0.5 * np.cos(np.arctan2(cv.yy - H / 2, cv.xx - W / 2) - a0 - 0.6) - 0.3 * ph
            _shade(cv, m, g)
            if ph < 0.25: _fill(cv, m & (np.hypot(cv.xx - W / 2, cv.yy - H / 2) < L * 0.35), WHITE, 9)    # (the flash as it flies)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def spark_frames(W=48, H=16, N=5, V=3):
    """bw:tiger_spark: a spark struck off steel, streaking (to the right: the particle turns it the way it flies) -
    a white-hot line with an ice glow, breaking into dashes as it cools."""
    rows = []
    for v in range(V):
        r_ = random.Random(2200 + 7 * v); k_ = H / 16; bend = r_.uniform(-2.5, 2.5) * k_; out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); m = np.zeros(cv.xx.shape, bool); core = np.zeros(cv.xx.shape, bool)
            L = (W - 6) * (0.55 + 0.45 * min(1, ph * 2)); x0 = W - 3 - L; nd = 1 + int(ph * 3)
            for k in range(nd):
                u0, u1 = k / nd, (k + 1) / nd - (0.18 if nd > 1 else 0)
                xa, xb = x0 + L * u0, x0 + L * u1; ya, yb = H / 2 + bend * u0 ** 2, H / 2 + bend * u1 ** 2
                m |= _seg(cv, xa, ya, xb, yb, (0.6 + 1.5 * u0 * (1 - 0.5 * ph)) * k_, (0.5 + 1.9 * u1 * (1 - 0.5 * ph)) * k_)
                core |= _seg(cv, xa, ya, xb, yb, (0.3 + 0.6 * u0) * k_, (0.3 + 0.9 * u1) * k_)
            _fill(cv, m, ICE, 4); _fill(cv, core, WHITE, 9)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def gust_frames(W=64, H=32, N=6, V=3):
    """bw:tiger_gust: the west wind - two or three curved streaks of white wind running on (to the right), swept in
    from their tails and wiped away after."""
    rows = []
    for v in range(V):
        r_ = random.Random(2300 + 11 * v); k_ = H / 32; ln = [(r_.uniform(-7, 7) * k_, r_.uniform(0.6, 1.0), r_.uniform(1.0, 2.0) * k_, r_.uniform(4, 9) * k_) for _ in range(3 + v % 2)]; out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); m = np.zeros(cv.xx.shape, bool); mi = np.zeros(cv.xx.shape, bool)
            hd = min(1.0, ph * 2.2); tl = max(0.0, ph * 1.6 - 0.6)
            for k, (oy, L, w, cu) in enumerate(ln):
                pts = [(4 + (W - 8) * L * u, H / 2 + oy - cu * math.sin(math.pi * u) * (1 if k % 2 else -1) * 0.5 + cu * u * u * 0.6) for u in np.linspace(tl, hd, 14)]
                if hd - tl < 0.06: continue
                for q in range(len(pts) - 1):
                    u = q / 13; ww = w * math.sin(math.pi * min(1, max(0, (tl + (hd - tl) * u)))) ** 0.6 + 0.35
                    (m if k % 2 == 0 else mi)[...] |= _seg(cv, *pts[q], *pts[q + 1], ww, ww)
            _fill(cv, m, WHITE, 9); _fill(cv, mi & ~m, ICE, 4)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def wisp_frames(W=48, H=48, N=6, V=3):
    """bw:tiger_wisp: a wisp of the tiger's spirit - a white tongue curling up like cold flame, silver and steel in
    its shade, an ice line on its lit side; it rises, curls, thins and is gone."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            cv = Canvas(W, H); t = f / N; xx, yy = cv.xx, cv.yy
            u, vv = (xx - W / 2) / (W / 2), 1 - yy / (H - 1)
            fade = 1 - f / (N + 1)
            width = (0.55 * np.sin(np.pi * np.clip(vv * 1.1 + 0.08, 0, 1)) ** 0.9 * (1 - 0.6 * vv) + 0.03) * fade
            sway = 0.35 * vv * np.sin(t * math.tau + vv * 4 + v * 2) + 0.12 * np.sin(t * math.tau * 2 + vv * 9 + v)
            sh = 1 - np.abs(u - sway) / np.maximum(width, 1e-3)
            sh += 0.3 * (_noise(xx * 0.18, yy * 0.12 + t * 7, 2400 + v) - 0.5)
            m = (sh > 0.08) & (vv > 0.04 + 0.1 * f / N) & (vv < 0.98)
            g = np.clip(0.5 + (u - sway) / np.maximum(width, 1e-3) * 0.6 + 0.3 * vv, 0, 1)
            _shade(cv, m, g); _fill(cv, m & (sh > 0.62), WHITE, 9)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def fur_frames(W=32, H=32, N=6, V=3):
    """bw:tiger_fur: a tuft of white fur torn loose - a few thin hooked hairs from one root, one or two with a black
    stripe, drifting apart."""
    rows = []
    for v in range(V):
        r_ = random.Random(2500 + 5 * v); hs = [(r_.uniform(-1.3, 1.3) - math.pi / 2, r_.uniform(0.55, 1.0), r_.uniform(-0.6, 0.6), r_.random() < 0.28) for _ in range(7 + 2 * v)]; out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); m = np.zeros(cv.xx.shape, bool); mk = np.zeros(cv.xx.shape, bool)
            for a, L, cu, dark in hs:
                a2 = a + cu * ph * 0.8; L2 = (H / 2 - 3) * L; ox, oy = W / 2 + math.cos(a) * W * 0.08 * ph, H * 0.68 + math.sin(a) * W * 0.08 * ph
                mx, my = ox + math.cos(a2) * L2 * 0.5, oy + math.sin(a2) * L2 * 0.5; ex, ey = mx + math.cos(a2 + cu) * L2 * 0.5, my + math.sin(a2 + cu) * L2 * 0.5
                h = _seg(cv, ox, oy, mx, my, W / 40 + 0.3, W / 52 + 0.25) | _seg(cv, mx, my, ex, ey, W / 52 + 0.25, 0.25)
                (mk if dark else m)[...] |= h
            _fill(cv, m, WHITE, 9); _fill(cv, mk & ~m, CHAR, 0)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def stripe_frames(W=48, H=24, N=6, V=3):
    """bw:tiger_stripe: one of the tiger's black stripes flung off like a stroke of ink (to the right) - a tapered
    wedge with a little S in it, a white line along its upper edge; it stretches as it flies, then breaks in two."""
    rows = []
    for v in range(V):
        r_ = random.Random(2600 + 3 * v); s_ = r_.uniform(1.5, 3.5); out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); xx, yy = cv.xx, cv.yy
            L = (W - 8) * (0.6 + 0.4 * min(1, ph * 2)); x0 = (W - L) / 2; u = (xx - x0) / L
            cy = H / 2 + s_ * np.sin(u * math.tau * 0.75 + v)
            wd = (H / 2 - 4) * np.clip(np.sin(np.pi * np.clip(u, 0, 1)), 0, 1) ** 0.7 * (1 - 0.3 * ph) * (0.6 + 0.4 * u)
            m = (u > 0) & (u < 1) & (np.abs(yy - cy) < wd)
            if ph > 0.6: m &= np.abs(u - 0.55) > 0.15 * (ph - 0.6) / 0.4 * 2                                   # (breaking in two)
            _fill(cv, m, INK, 0); _fill(cv, m & (yy - cy < -wd + H / 16) & (u > 0.1), WHITE, 9); _fill(cv, m & (yy - cy > wd - H / 24) & (u > 0.2) & (u < 0.85), CHAR, 0)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def fang_frames(W=48, H=48, N=6, V=2):
    """bw:tiger_fang: a fang-flash - a crescent of white light like a tooth bared, an ice rim, its tips sharp; it opens,
    then thins to a hair and is gone."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); xx, yy = cv.xx, cv.yy; c = W / 2
            R = (W / 2 - 5) * (0.75 + 0.25 * ph); a = np.degrees(np.arctan2(-(yy - c), xx - c)); a0, a1 = 20 + 15 * v, 160 - 10 * v
            uu = (a - a0) / (a1 - a0); rr = np.hypot(xx - c, yy - c)
            th = (W * 0.11) * np.clip(np.sin(np.pi * np.clip(uu, 0, 1)), 0, 1) ** 0.8 * (1 - 0.75 * ph)
            m = (uu > 0) & (uu < 1) & (np.abs(rr - R) < th + 0.3)
            _fill(cv, m, ICE, 4); _fill(cv, m & (np.abs(rr - R) < th * 0.55), WHITE, 9)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def ring_frames(W=64, H=64, N=6, V=2):
    """bw:tiger_ring: the ring its roar drives out - a ragged ring of white, steel inside it, spreading and breaking
    into arcs."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); xx, yy = cv.xx, cv.yy; c = (W - 1) / 2
            rr = np.hypot(xx - c, yy - c); ang = np.arctan2(yy - c, xx - c)
            R = (0.3 + 0.62 * ph ** 0.7) * (W / 2 - 3); th = (W * 0.08) * (1 - 0.7 * ph) + 0.6
            rag = W / 29 * (_noise((ang + 3.2) * 6, f * 0.7 + v * 5, 2700 + v) - 0.5)
            m = np.abs(rr - R - rag) < th
            if ph > 0.25: m &= np.abs(np.sin(ang * (3 + v) + v + ph * 2)) > 0.9 * (ph - 0.25)      # (breaking into arcs)
            g = np.clip((rr - R - rag) / th * 0.5 + 0.5, 0, 1)
            _shade(cv, m, g); _fill(cv, m & (g > 0.75), WHITE, 9)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def glint_frames(W=24, H=24, N=5, V=2):
    """bw:tiger_glint: a glint off steel - a four-pointed star, white with an ice heart, popping and shrinking."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            cv = Canvas(W, H); xx, yy = cv.xx - (W - 1) / 2, cv.yy - (H - 1) / 2; ph = f / (N - 1)
            sz = (W / 2 - 2) * (min(1, ph * 3.5) * (1 - 0.8 * max(0, ph - 0.3) / 0.7) * 0.85 + 0.15)
            if v: xx, yy = (xx + yy) * 0.7071, (yy - xx) * 0.7071
            st = (np.abs(xx) / sz) ** 0.5 + (np.abs(yy) / sz) ** 0.5 < 1
            xr, yr = (xx + yy) * 0.7071, (yy - xx) * 0.7071; s2 = sz * 0.55                        # (and a smaller cross between its points)
            st2 = (np.abs(xr) / s2) ** 0.45 + (np.abs(yr) / s2) ** 0.45 < 1
            _fill(cv, st2 & ~st, SILVER, 2); _fill(cv, st, PALE, 3); _fill(cv, st & ((np.abs(xx) / sz) ** 0.5 + (np.abs(yy) / sz) ** 0.5 < 0.7), WHITE, 9)
            _fill(cv, st & (np.hypot(xx, yy) < sz * 0.16), ICE, 4)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def dust_frames(W=48, H=48, N=6, V=3):
    """bw:tiger_dust: grit and dust where the claws strike - lumpy grey-white clumps, steel underneath, spreading,
    thinning out."""
    rows = []
    for v in range(V):
        r_ = random.Random(2900 + 9 * v); bl = [(r_.uniform(-1, 1), r_.uniform(-0.6, 0.4), r_.uniform(0.35, 0.6)) for _ in range(5 + v)]; out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); xx, yy = cv.xx, cv.yy; m = np.zeros(xx.shape, bool); c = W / 2
            for bx, by, br in bl:
                x, y = c + bx * (W / 2 - 10) * (0.6 + 0.5 * ph), c + by * (H / 2 - 10) * (0.6 + 0.5 * ph); rad = (W / 2 - 8) * br * (1 - 0.45 * ph)
                th = np.arctan2(yy - y, xx - x)
                m |= np.hypot(xx - x, yy - y) < rad * (0.85 + 0.15 * np.abs(np.sin(th * 3.5 + bx * 5)))
            if ph > 0.45: m &= _noise(xx * 0.2, yy * 0.2, 2950 + v + f) > 0.55 * (ph - 0.45) / 0.55
            g = np.clip(0.75 - (yy - c) / (H / 2) * 0.6 + 0.25 * (_noise(xx * 0.12, yy * 0.12, 2960 + v) - 0.5), 0, 1)
            grit = np.zeros(xx.shape, bool)
            for q in range(10 + 2 * v):                                                          # (grit flung out ahead of the cloud)
                gx, gy = c + math.cos(q * 2.4 + v) * (W / 2 - 4) * (0.35 + 0.6 * ph), c + math.sin(q * 2.4 + v) * (H / 2 - 4) * (0.3 + 0.55 * ph) - 6 * ph
                grit |= np.hypot(xx - gx, yy - gy) < max(0.7, 2.2 * (1 - ph))
            _fill(cv, grit & ~m, CHAR, 0)
            _fill(cv, m & (g < 0.45), STEEL, 1); _fill(cv, m & (g >= 0.45), SILVER, 2); _fill(cv, m & (g >= 0.8), PALE, 3)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def rake_frames(W=48, H=48, N=6, V=2):
    """bw:tiger_rake: a small rake of three claw marks, flashed in a blink - drawn in from their tops, white-hot, then
    closing and gone (for the lesser blows, and to scatter round the great one)."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; ph = f / (N - 1); hd = min(1.0, 0.35 + ph * 3); tl = max(0.0, (ph - 0.35) / 0.65) ** 0.8 * 0.92; op = min(1.0, 0.6 + ph * 2) * (1 - 0.7 * max(0, ph - 0.3) / 0.7)
            m = np.zeros(xx.shape, bool); core = np.zeros(xx.shape, bool)
            for k in range(3):
                x0, y0 = W * (0.25 + k * 0.19) + v * 2, H * (0.12 + abs(k - 1) * 0.06); x1, y1 = x0 - W * (0.19 + v * 0.06), H * (0.84 - abs(k - 1) * 0.08)
                u = np.clip(((xx - x0) * (x1 - x0) + (yy - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2), 0, 1)
                d = np.hypot(xx - x0 - u * (x1 - x0), yy - y0 - u * (y1 - y0)); w = W / 15 * op * np.sin(np.pi * u) ** 0.6 * (1 - 0.3 * u) + 0.2
                on = (u >= tl) & (u <= hd); m |= on & (d < w); core |= on & (d < w * 0.4)
            _fill(cv, m, STEEL, 1); _fill(cv, m & ~core & (yy * 0 == 0), SILVER, 2); _fill(cv, core, WHITE, 9)
            _fill(cv, m & ~core & (xx > cv.xx.mean() + 99), ICE, 4)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


TIGER = {  # name: (painter, frame w, h, frames, variants, facing)
    "shard": (shard_frames, 48, 48, 8, 3, "lookat_xyz"), "spark": (spark_frames, 80, 24, 7, 3, "lookat_direction"),
    "gust": (gust_frames, 112, 48, 8, 3, "lookat_direction"), "wisp": (wisp_frames, 72, 72, 8, 3, "lookat_y"),
    "fur": (fur_frames, 48, 48, 8, 3, "lookat_xyz"), "stripe": (stripe_frames, 80, 36, 8, 3, "lookat_direction"),
    "fang": (fang_frames, 80, 80, 8, 2, "lookat_xyz"), "ring": (ring_frames, 112, 112, 8, 2, "emitter_transform_xz"),
    "glint": (glint_frames, 40, 40, 7, 2, "lookat_xyz"), "dust": (dust_frames, 72, 72, 8, 3, "lookat_xyz"),
    "rake": (rake_frames, 72, 72, 8, 2, "lookat_xyz")}
# how each moves once thrown: (gravity, drag, spins?)
MOTION = {"shard": (-12, 1.0, True), "spark": (-9, 1.6, False), "gust": (0, 3.5, False), "wisp": (1.4, 2.6, False), "fur": (-0.6, 4.0, True),
          "stripe": (-2, 2.5, False), "fang": (0, 6, False), "ring": (0, 9, False), "glint": (0, 8, False), "dust": (-1.0, 3.0, True), "rake": (0, 8, True)}


def write(folder):
    """Every piece's frames, one texture per variant: bw_el_t_<name><variant>.png (drawn at 2x, as the water's debris)."""
    waterstyle.SCALE = 2
    try:
        for n_, (fn_, w_, h_, nf_, nv_, face_) in TIGER.items():
            rows_ = fn_(W=w_, H=h_, N=nf_, V=nv_)
            for v_ in range(nv_): waterstyle.save(rows_[v_ * h_ * 2:(v_ + 1) * h_ * 2], os.path.join(folder, f"bw_el_t_{n_}{v_}.png"))
    finally:
        waterstyle.SCALE = 1


if __name__ == "__main__":
    from PIL import Image
    waterstyle.SCALE = 2; blocks = []; WMAXP = max(w * n * 2 for _, w, h, n, v, f in TIGER.values())
    for n_, (fn_, w_, h_, nf_, nv_, face_) in TIGER.items():
        a = np.clip(fn_(W=w_, H=h_, N=nf_, V=nv_), 0, 255); pad = np.zeros((a.shape[0], WMAXP - a.shape[1], 4)) if a.shape[1] < WMAXP else None
        blocks.append(np.concatenate([a, pad], 1) if pad is not None else a); blocks.append(np.zeros((8, WMAXP, 4)))
    sheet = np.concatenate(blocks, 0).astype(np.uint8)
    bg = Image.new("RGBA", (sheet.shape[1], sheet.shape[0]), (70, 80, 90, 255)); bg.alpha_composite(Image.fromarray(sheet, "RGBA"))
    bg.save(sys.argv[1] if len(sys.argv) > 1 else "tiger_particles.png")
