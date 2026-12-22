"""The small water effects, drawn in the Azure Dragon cut's own style (the mosaic cut the client chose): bodies of water as
bands of navy, deep blue, blue and pale blue with a thin darker line where one band meets the next and a black ink brush
line running through, torn cauliflower clumps of white foam with crack lines and a pale shade underneath, round foam
balls flung ahead, and a black ink outline round it all. Every sprite keeps the size and frame count it had before, so the
particles that show it need no change.

    wave     6 frames  64x40   a hump of water rearing and curling over, foam riding its crest, balls flung off
    geyser   6 frames  48x128  a column of water bursting up, a crown of foam at its top, clumps down its sides
    surge    6 frames  160x48  a thrust of water on its side, head to the right, foam breaking at its point
    rope     6 frames  80x48   a length of the dragon's water body, foam running along its back
    current  7 frames  96x96   a crescent current (the cut itself, drawn small)
    drop     16x16             a drop of water
    bubble   16x16             a ball of foam
"""
import math, random
import numpy as np
from PIL import Image

# the palette of the Azure Dragon's cut (elemfx.stroke_azure_tide), which every water picture follows: deep navy water,
# royal blue, cyan only as thin lines, pale blue-white at the very edge; flat white foam with royal-blue holes
INK = (13, 20, 44); NAVY = (17, 34, 76); DARK = (22, 52, 106); BASE = (32, 82, 146); HI = (124, 178, 206)      # (the inks of azureart.py: an old woodblock print of the sea)
SKYC = (190, 216, 218); WHITE = (246, 240, 222); FOAMSH = (206, 220, 214)


def _noise(x, y, seed=0):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64); xf, yf = x - xi, y - yi
    def h(a, b): v = (a * 374761393 + b * 668265263 + seed * 982451653) & 0xFFFFFFFF; v = (v ^ (v >> 13)) * 1274126177 & 0xFFFFFFFF; return (v & 0xFFFF) / 65535.0
    sx, sy = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return (h(xi, yi) * (1 - sx) + h(xi + 1, yi) * sx) * (1 - sy) + (h(xi, yi + 1) * (1 - sx) + h(xi + 1, yi + 1) * sx) * sy


SCALE = 1          # drawn at SCALE x the sprite's nominal size (same shapes, finer lines); the particle's UVs are fractions, so they hold


class Canvas:
    def __init__(self, w, h):
        k = SCALE; self.w, self.h = w, h; H, W = int(h * k), int(w * k)
        self.img = np.zeros((H, W, 4)); self.yy, self.xx = np.mgrid[0:H, 0:W].astype(float) / k
        self.body = np.zeros((H, W), bool); self.level = np.full((H, W), -1)
    def put(self, m, col):
        self.img[m, :3] = col; self.img[m, 3] = 255

    def water(self, m, g, ink=None):
        """Fill `m` with banded water; `g` runs 0 (the shaded side) to 1 (the lit side). `ink`: a mask for a black brush line."""
        # strands, as the cut draws its water: navy on the shaded side, royal-blue strands above it, each with a navy gap
        # under it and a broken 1px cyan line along its lit edge; the strands meander and end (gaps open, close) along x
        xx, yy = self.xx, self.yy
        k = g * 3.2 + 0.35 * (_noise(xx * 0.07, yy * 0.02, 5) - 0.5) + 0.25 * np.sin(xx * 0.09 + g * 2)
        fr = k % 1.0
        lv = np.where(g < 0.3, 0, 2)
        lv = np.where((g >= 0.3) & (fr < 0.2) & (_noise(xx * 0.05, k, 6) > 0.35), 0, lv)          # (navy gaps between strands)
        lv = np.where((fr > 0.88) & (g >= 0.3) & (_noise(xx * 0.12, k * 3, 7) > 0.45), 3, lv)    # (a broken cyan line on each strand)
        top = m & ~np.roll(m, 1, 0); lv = np.where(top, 3, lv)                                    # (and 1px along the very top edge)
        pal = np.array([NAVY, DARK, BASE, HI, SKYC]); self.img[m, :3] = pal[lv[m]]; self.img[m, 3] = 255
        self.level[m] = lv[m]; self.body |= m
        if ink is not None: self.put(ink & m, INK)

    def clump(self, cx, cy, rad, seed):
        """A clump of foam as the cut draws it: notched scallops with sharp points thrown out of them, flat white,
        royal-blue holes in it, a navy line where it lies over water (the outline elsewhere comes from finish())."""
        r_ = random.Random(seed); xx, yy = self.xx, self.yy; m = np.zeros(xx.shape, bool)
        for q in range(r_.randint(4, 6) + int(rad // 3)):
            ox, oy, rq = (r_.random() - 0.5) * rad * 1.1, (r_.random() - 0.5) * rad * 0.7, rad * (0.3 + r_.random() * 0.3)
            th = np.arctan2(yy - cy - oy, xx - cx - ox); sc = r_.randint(6, 9); ph = r_.uniform(0, 6)
            spk = (1 - np.abs(np.sin(th * (sc + 3) / 2 + ph))) ** 6 * (np.sin(th * 2.3 + ph * 2) > -0.2)
            m |= np.hypot(xx - cx - ox, yy - cy - oy) < rq * (0.82 + 0.18 * np.abs(np.sin(th * sc / 2 + q)) ** 0.35 + 0.5 * spk)
        for q in range(r_.randint(1, 2)):                                               # (sharp tongues thrown off it, so even small ones aren't round)
            a = r_.uniform(0, math.tau); L = rad * r_.uniform(0.55, 0.85); bx, by = cx + math.cos(a) * rad * 0.4, cy + math.sin(a) * rad * 0.4
            al = (xx - bx) * math.cos(a) + (yy - by) * math.sin(a); pe = -(xx - bx) * math.sin(a) + (yy - by) * math.cos(a)
            m |= (al > 0) & (al < L) & (np.abs(pe) < rad * 0.26 * (1 - al / L) + 0.25)
        under = self.img[..., 3] > 0
        self.put(m, WHITE)
        ring = np.zeros(m.shape, bool)
        for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)): ring |= np.roll(m, (dy, dx), (0, 1))
        ring &= ~m & under; self.put(ring, NAVY); self.level[ring] = 0
        for q in range(r_.randint(1, 3) if rad >= 3.5 else 1 if rad >= 2.5 else 0):
            hx, hy = cx + r_.uniform(-0.4, 0.4) * rad, cy + r_.uniform(-0.25, 0.25) * rad
            hole = m & (np.hypot(xx - hx, (yy - hy) * 1.6) < max(0.8, rad * r_.uniform(0.12, 0.22))); self.put(hole, BASE)
        self.level[m] = 9
        return m

    def ball(self, x, y, rad, tail=None):
        """A foam ball; with `tail` (dx, dy) stretched into a teardrop flying that way."""
        xx, yy = self.xx, self.yy
        m = np.hypot(xx - x, yy - y) < rad
        if tail:
            dx, dy = tail; l_ = math.hypot(dx, dy) or 1; dx, dy = dx / l_, dy / l_; al = (xx - x) * -dx + (yy - y) * -dy; pe = (xx - x) * -dy - (yy - y) * -dx
            m |= (al > 0) & (al < rad * 2.2) & (np.abs(pe) < rad * (1 - al / (rad * 2.2)))
        self.put(m, WHITE); self.put(m & (yy > y + rad * 0.35), FOAMSH); self.level[m] = 9

    def finish(self, open_sides=()):
        """The darker line where one band meets the next, then the black outline."""
        img, lv = self.img, self.level; a = img[..., 3] > 0
        edge = np.zeros(a.shape, bool)
        for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            nl = np.roll(lv, (dy, dx), (0, 1)); edge |= self.body & (nl > lv) & (nl < 9) & (lv >= 0)
        img[edge, :3] = (img[edge, :3] * 0.62).astype(int)
        ring = a.copy()
        for _ in range(max(1, int(SCALE))):                                            # (the outline keeps its weight when drawn finer)
            r2 = ring.copy()
            for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)): r2 |= np.roll(ring, (dy, dx), (0, 1))
            ring = r2
        ring &= ~a
        if "x" in open_sides: ring[:, 0] = False; ring[:, -1] = False
        img[ring, :3] = INK; img[ring, 3] = 255
        return img


def _sheet(frames):
    return np.concatenate(frames, axis=1)


def wave_frames(W=64, H=40, N=6):
    out = []
    for f in range(N):
        cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; ph = f / N
        px_ = 26 + 10 * ph                                                              # the crest rolls on to the right
        top = H - 5 - 22 * np.exp(-((xx - px_) / 13) ** 2) - 4 * np.exp(-((xx - px_ - 9) / 6) ** 2) * min(1, ph * 2)
        top = np.minimum(top, H - 3 - 2 * np.sin(xx * 0.3 + f))
        m = (yy >= top) & (yy < H - 1) & (xx > 1) & (xx < W - 2)
        g = 1 - (yy - top) / np.maximum(H - 1 - top, 1)
        ink = np.abs(yy - (top + (H - top) * 0.55 + 1.5 * np.sin(xx * 0.25 + f))) < 0.6
        ink &= (xx > px_ - 18) & (xx < px_ + 8)
        cv.water(m, g, ink)
        ct = float(np.interp(px_, xx[0], top[0])); rl = 6.0 + 1.5 * ph; hx, hy = px_ + 3, ct + rl            # (the lip: up over the crest and down in front)
        dh = np.hypot(xx - hx, yy - hy); th = np.mod(np.arctan2(-(yy - hy), xx - hx) - math.pi * 0.95, math.tau)
        prog = np.mod(-(np.arctan2(-(yy - hy), xx - hx) - math.pi * 0.95), math.tau) / math.radians(230)
        lip = (prog <= 1) & (np.abs(dh - rl) < 2.4 * (1 - prog) + 0.6)
        pocket = (dh < rl - 1.5) & (prog <= 1) & (yy > hy - rl * 0.3)
        cv.put(pocket & ~m, NAVY); cv.put(lip, BASE); cv.put(lip & (dh > rl + 1.4 * (1 - prog)), HI)
        cv.level[lip | (pocket & ~m)] = 2; cv.body |= lip | pocket
        r_ = random.Random(40 + f)                                                     # foam riding the crest, and its lip curling over
        for k, ox in enumerate((-13, -6, 0)):
            x = px_ + ox; cv.clump(x, float(np.interp(x, xx[0], top[0])) + 1, 4.2 + 1.2 * (k == 2) + 0.6 * math.sin(f + k), 300 + k + 7 * f)
        cv.clump(hx + rl * 0.6, hy + rl * 0.35, 3.2, 330 + f)                                 # (a foam cap where the lip falls)
        for k in range(3):                                                             # balls flung off ahead
            cv.ball(px_ + 14 + k * 5 + f * 1.5, 6 + k * 2 - f * 0.6, 2.2 - k * 0.5, tail=(1, -0.3))
        out.append(cv.finish())
    return _sheet(out)


def geyser_frames(W=48, H=128, N=6):
    out = []
    for f in range(N):
        cv = Canvas(W, H); xx, yy = cv.xx, cv.yy
        crown = 26 - 3 * math.sin(f * 1.05)                                             # the crown rises and falls
        cx = 24 + 2.2 * np.sin(yy * 0.07 + f * 1.05)
        hw = 2.6 + 2.8 * np.clip((yy - crown) / (H - crown), 0, 1) + 4.0 * np.clip((crown + 10 - yy) / 10, 0, 1) + 0.5 * np.sin(yy * 0.2 - f)
        m = (np.abs(xx - cx) < hw) & (yy > crown - 6) & (yy < H - 2)
        g = 1 - np.abs(xx - cx - hw * 0.25) / np.maximum(hw, 1)                         # lit a little right of centre
        ink = (np.abs(xx - cx + hw * 0.45) < 0.6) & (np.sin(yy * 0.18 + f) > -0.3)
        cv.water(m, g, ink)
        for k in range(5):                                                             # clumps climbing its sides
            y = H - 14 - k * 19 - (f * 3) % 19; side = 1 if k % 2 else -1
            cv.clump(float(24 + side * (3.5 + k * 0.5)), y, 3.0 + k * 0.25, 500 + k + 11 * f)
        for k, (ox, oy, rad) in enumerate(((0, 0, 9.5), (-8, 5, 7), (8, 5, 7.5), (-4, -7, 6.5), (5, -6, 6))):   # the crown of foam
            cv.clump(24 + ox + math.sin(f + k), crown + oy, rad * (1 + 0.07 * math.sin(f * 1.3 + k)), 600 + k + 13 * f)
        r_ = random.Random(80 + f)
        for k in range(5):                                                             # balls flung up and out
            a = -math.pi / 2 + (k - 2) * 0.55; d = 14 + f * 2 + (k % 2) * 4
            cv.ball(24 + math.cos(a) * d, crown + math.sin(a) * d, 2.4 - (k % 3) * 0.5, tail=(math.cos(a), math.sin(a)))
        out.append(cv.finish())
    return _sheet(out)


def surge_frames(W=160, H=48, N=6):
    out = []
    for f in range(N):
        cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; u = xx / (W - 1); ph = f * math.tau / N
        mid = 24 + 6 * np.sin(u * 7.5 - ph) * (1 - 0.6 * u)                              # it snakes, less towards the point
        th = 4 + 13 * np.clip(u / 0.7, 0, 1) ** 0.9 * np.clip((1.0 - u) / 0.12, 0.3, 1)   # a needle at the tail, thick behind the head
        m = (np.abs(yy - mid) < th) & (xx > 2) & (xx < W - 10)
        g = 1 - (yy - (mid - th)) / np.maximum(2 * th, 1)
        tines = (u < 0.18) & (np.abs(((g * 3) % 1) - 0.5) < 0.22 * (1 - u / 0.18))       # the tail frays into strands
        ink = np.abs(yy - (mid + th * 0.15)) < 0.6
        ink &= (u > 0.25) & (u < 0.85) & (np.sin(u * 30 + f) > -0.5)
        cv.water(m & ~tines, g, ink)
        for k in range(2, 6, 1):                                                       # clumps riding its back, gathering toward the head
            uu = 0.3 + k * 0.1 + 0.02 * math.sin(f + k); x = uu * (W - 1)
            cv.clump(x, float(np.interp(x, xx[0], (mid - th)[0])) + 1, 2.6 + k * 0.9, 700 + k + 9 * f)
        hx = 0.9 * (W - 1); hy = float(np.interp(hx, xx[0], mid[0]))                      # the head breaking in foam
        for k, (ox, oy, rad) in enumerate(((0, -4, 8), (5, 4, 6.5), (-6, 3, 6), (9, -2, 5))):
            cv.clump(hx + ox, hy + oy, rad * (1 + 0.08 * math.sin(f + k)), 760 + k + 9 * f)
        for k in range(3):
            cv.ball(hx + 14 + k * 5, hy - 6 + k * 3 + math.sin(f + k), 2.6 - k * 0.6, tail=(1, 0.1))
        out.append(cv.finish())
    return _sheet(out)


def rope_frames(W=80, H=48, N=6):
    """Tiles end to end along the dragon's body: open at both ends, with the same profile there."""
    out = []
    for f in range(N):
        cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; ph = f * math.tau / N
        mid = 24 + 3 * np.sin(xx / W * math.tau - ph)
        th = 15 + 2 * np.sin(xx / W * math.tau * 2 - ph)
        m = np.abs(yy - mid) < th
        g = 1 - (yy - (mid - th)) / np.maximum(2 * th, 1)
        ink = (np.abs(yy - (mid + th * 0.25)) < 0.6) & (np.sin(xx / W * math.tau * 3 - ph) > -0.4)
        cv.water(m, g, ink)
        for k in range(3):                                                             # foam running along its back
            x = ((k + 0.5) / 3 * W + f / N * W / 3) % W
            for xs in (x, x - W, x + W):
                cv.clump(xs, float(np.interp(x, xx[0], (mid - th)[0])) + 1.5, 5.5 + 0.8 * math.sin(f + k), 900 + k)
        out.append(cv.finish(open_sides="x"))
    return _sheet(out)


def current_frames():
    import elemfx
    old = elemfx.SN; elemfx.SN = 96
    try:
        xx, yy, r, a, t, on = elemfx._polar(); tt = (a + elemfx.SPAN / 2) / elemfx.SPAN; out = []
        for k, (lo, hi) in enumerate(elemfx.REVEAL):
            fr = elemfx.stroke_azure_tide(k, "twin", 2)
            out.append(fr)
    finally:
        elemfx.SN = old
    return _sheet(out)


def drop():
    cv = Canvas(16, 16); xx, yy = cv.xx, cv.yy
    m = (np.hypot(xx - 7.5, yy - 10.5) < 4.2) | ((yy < 10.5) & (yy > 0.5) & (np.abs(xx - 7.5) < (yy - 0.5) * 0.42))   # (tapering to a 1px point)
    cv.put(m, BASE); cv.put(m & (yy > 11.5) & (xx > 7), NAVY); cv.put(m & (np.abs(xx - 7.5 + (yy - 10.5) * 0.0 - (-2.6)) < 0.6) & (yy > 7) & (yy < 12), HI)
    cv.put(np.hypot(xx - 6, yy - 9) < 1.2, WHITE)
    return cv.finish()


def bubble():
    cv = Canvas(16, 16); xx, yy = cv.xx, cv.yy
    d = np.hypot(xx - 7.5, yy - 7.5); m = d < 6.2
    cv.put(m, BASE); cv.put(m & (xx + yy > 17), NAVY); cv.put(m & (np.abs(d - 5.6) < 0.6), HI)        # (royal inside, navy shade, a 1px cyan rim)
    cv.put(np.hypot(xx - 5.5, yy - 5.5) < 1.6, WHITE)                                                 # (the glint)
    return cv.finish()


def spray_frames(W=48, H=48, N=6, seed=0):
    """bw:azure_spray: one burst of spray, drawn in the stroke's style. A crown of water fingers thrown up and out
    (royal blue, a cyan line on each, ink outline) with flat white foam on their tips and blue holes in the foam (0-2);
    the fingers thin and part (3); then only foam chunks and teardrops flying apart, shrinking (4-5)."""
    out = []
    ROYAL, CYAN_ = BASE, HI
    r0 = random.Random(91 + seed); fingers = [(r0.uniform(-0.75, 0.75), r0.uniform(0.7, 1.0), r0.uniform(0.25, 0.45)) for _ in range(5)]
    drops = [(r0.uniform(-0.9, 0.9), r0.uniform(0.6, 1.0), r0.uniform(1.0, 1.8)) for _ in range(7)]
    for f in range(N):
        cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; ph = f / (N - 1)
        bx, by = W / 2, H - 6                                                            # (the burst's root, low in the picture)
        reach = (0.45 + 0.55 * min(1, ph * 2.2)) * (H - 20)
        for k, (a, L, wd) in enumerate(fingers):                                        # water fingers fanning up and out
            if f >= 4: break
            ex, ey = math.sin(a), -math.cos(a); Lk = reach * L
            al = (xx - bx) * ex + (yy - by) * ey; pe = (xx - bx) * -ey + (yy - by) * ex
            pe = pe - 0.12 * al * al / max(Lk, 1) * (1 if a > 0 else -1)                 # (each curling out a little)
            hw = wd * 5 * np.clip(1 - al / max(Lk, 1), 0, 1) ** 0.8 * (1 - 0.35 * (f == 3)) + 0.4
            m = (al > 0) & (al < Lk) & (np.abs(pe) < hw)
            cv.put(m, ROYAL); cv.level[m] = 2; cv.body |= m
            cv.put(m & (pe > hw - 1.0) & (al > Lk * 0.2), CYAN_)
        for k, (a, L, wd) in enumerate(fingers):                                        # foam caps on their tips, then flying free
            ex, ey = math.sin(a), -math.cos(a); d = reach * L * (1 + 0.2 * max(0, ph - 0.5))
            x, y = bx + ex * d, by + ey * d + (8 * (ph - 0.6) ** 2 if ph > 0.6 else 0)
            rad = (2.6 + 1.6 * wd * 3) * (1.15 - 0.6 * max(0, ph - 0.55)) * (0.75 if f == 0 else 1)
            cv.clump(x, y, rad, 300 + k * 7 + seed)
        if f >= 1:                                                                      # teardrops flung out
            for (a, L, rd) in drops[: 3 + f]:
                ex, ey = math.sin(a), -math.cos(a); d = reach * L * (0.6 + 0.6 * ph)
                x, y = bx + ex * d, by + ey * d + (10 * (ph - 0.5) ** 2 if ph > 0.5 else 0)
                if 3 < x < W - 3 and 3 < y < H - 3: cv.ball(x, y, rd * (1.1 - 0.4 * ph), tail=(ex, ey))
        out.append(cv.finish())
    return _sheet(out)


def breaker_frames(W=64, H=48, N=6):
    """bw:azure_breaker: a white wave breaking, thrown off the cut on its own. A crest curls over (white, with a thin
    royal-blue face under it), throws its lip forward and comes apart into clumps, teardrops and flying beads."""
    out = []
    for f in range(N):
        cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; ph = f / (N - 1); fade = max(0.0, (ph - 0.55) / 0.45)
        hx, hy, R = 27 + 4 * ph, 31 - 2 * ph, 11 + 4 * ph
        sweep = math.radians(150 + 95 * min(1.0, ph * 1.7))                            # it curls further over each frame
        ap = np.arctan2(-(yy - hy), xx - hx); tp = np.mod(math.pi - ap, math.tau); tn = np.clip(tp / sweep, 0, 1)
        r = np.hypot(xx - hx, yy - hy); Rt = R * (1 - 0.42 * tn ** 1.3)
        th = (4.6 * (1 - tn) ** 1.2 + 0.9) * (1 - 0.45 * fade)
        lip = (tp <= sweep) & (np.abs(r - Rt) < th)
        if fade > 0: lip &= (np.sin(tp * 9 + f * 1.7) > -0.9 + 1.4 * fade * tn) | (tn < 0.3)      # (breaking apart from the front)
        face = lip & (r < Rt - th * 0.3)                                                  # the water face under the white
        bx0, by0, bx1, by1 = hx - R, hy, hx - R - 5 - 3 * ph, H - 3                    # the wave's back, falling away behind it into spray
        u = np.clip(((xx - bx0) * (bx1 - bx0) + (yy - by0) * (by1 - by0)) / ((bx1 - bx0) ** 2 + (by1 - by0) ** 2), 0, 1)
        dd = np.hypot(xx - bx0 - u * (bx1 - bx0), yy - by0 - u * (by1 - by0))
        back = (dd < (4.4 * (1 - u) ** 0.7 + 0.4) * (1 - 0.5 * fade)) & (yy > hy) & (np.sin(u * 11 + xx * 0.4 + f) > -0.6 + 1.2 * u)
        lip |= back; face |= back & (xx > bx0 + (bx1 - bx0) * u + 1.2)
        cv.water(face, np.clip((Rt - r) / np.maximum(th, 1) * 0.9 + 0.1, 0, 1) * (tp <= sweep) + 0.45 * (tp > sweep))
        cv.put(lip & ~face, WHITE); cv.level[lip & ~face] = 9; cv.body |= lip
        hole = lip & ~face & (np.sin(tp * 13 + r * 0.9 + f) > 0.93) & (np.abs(r - Rt) < th * 0.5); cv.put(hole, BASE)
        for k, q in enumerate((0.12, 0.38, 0.62)):                                      # clumps of foam riding its back
            if q > 1 - fade * 0.8: continue
            a = math.pi - q * sweep; R_ = R * (1 - 0.3 * q)
            cv.clump(hx + math.cos(a) * (R_ + 1.5), hy - math.sin(a) * (R_ + 1.5), (4.6 - 1.0 * k) * (1 - 0.4 * fade), 700 + k + 11 * f)
        ta = math.pi - sweep; tx, ty = hx + math.cos(ta) * R * 0.7, hy - math.sin(ta) * R * 0.7    # the lip's end, throwing forward
        r_ = random.Random(760 + f)
        for k in range(2 + int(5 * ph)):                                                 # beads and teardrops flung off it
            d = 3 + k * 2.6 * (0.6 + ph); ang = -0.5 + r_.uniform(-0.5, 0.7)
            bx, by = tx + 4 + d * math.cos(ang), ty + d * math.sin(ang) - 2
            if 2 < bx < W - 3 and 2 < by < H - 3: cv.ball(bx, by, max(0.8, 2.1 - k * 0.22) * (1 - 0.3 * fade), tail=(math.cos(ang), math.sin(ang)))
        for k in range(int(4 * ph)):                                                     # and spray off the crest, up
            bx, by = hx - R * 0.4 + k * 4 + r_.uniform(-1, 1), hy - R - 3 - k * 1.5 - 4 * ph
            if by > 2: cv.ball(bx, by, 1.3 - 0.15 * k, tail=(0.3, -1))
        out.append(cv.finish())
    return _sheet(out)


# --- the cut's debris: pieces of white water, each its own shape, placed by the script where and when the cut throws them ---

def _seg(cv, x0, y0, x1, y1, w0, w1=None):
    """A tapered stroke from (x0, y0) (width w0) to (x1, y1) (width w1)."""
    xx, yy = cv.xx, cv.yy; dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy or 1
    u = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
    d = np.hypot(xx - x0 - u * dx, yy - y0 - u * dy)
    return d < w0 + ((w0 if w1 is None else w1) - w0) * u


def _rows(rows):
    return np.concatenate([_sheet(r) for r in rows], axis=0)


def crown_frames(W=48, H=48, N=6, V=3):
    """bw:azure_crown: where the cut's water strikes the ground - a crown of white spikes thrown up and out from one
    point, their tips breaking off into beads that fall away. Upright; three different crowns."""
    rows = []
    for v in range(V):
        r_ = random.Random(1300 + 17 * v); K = r_.randint(6, 9)
        tilt = (-24, 0, 24)[v % 3]                                                      # (leaning the way the water was going)
        sp = [(math.radians(r_.uniform(-165, -15) + tilt * 0.6), r_.choice((0.35, 0.5, 0.7, 0.9, 1.0)), r_.uniform(1.1, 2.4)) for _ in range(K)]
        sp.append((math.radians(-90 + tilt + r_.uniform(-8, 8)), 1.1, 2.6))                     # (one tall spike near the middle)
        out = []
        for f in range(N):
            cv = Canvas(W, H); ox, oy = W / 2 + r_.uniform(-2, 2) * 0, H - 5
            grow = min(1.0, (f + 2) / 3.0); brk = max(0.0, (f - 2) / (N - 3)); m = np.zeros(cv.xx.shape, bool)
            for k, (a, L, w) in enumerate(sp):
                Lk = (H - 10) * L * grow * (1 - 0.5 * brk); ex, ey = ox + math.cos(a) * Lk * 0.8, oy + math.sin(a) * Lk
                bend = 0.18 * (1 if math.cos(a) > 0 else -1) * Lk                               # (each one leans out as it rises)
                mx, my = (ox + ex) / 2 + bend * 0.4, (oy + ey) / 2
                m |= _seg(cv, ox + math.cos(a) * 2, oy, mx, my, w * 1.25, w * 0.8) | _seg(cv, mx, my, ex, ey, w * 0.8, 0.35)
                if brk > 0:                                                                     # its tip breaks off and flies on
                    dd = 4 + 9 * brk; bx, by = ex + math.cos(a) * dd + bend * 0.3, ey + math.sin(a) * dd + 10 * brk ** 2
                    if 2 < bx < W - 2 and 2 < by < H - 2: cv.ball(bx, by, max(0.9, w * 0.7 * (1 - 0.4 * brk)), tail=(math.cos(a), math.sin(a) + brk))
            rimw = (10 + 2 * v) * (0.6 + 0.4 * grow) * (1 + 0.25 * brk); top = oy - 1.2 - 2.4 * _noise(cv.xx * 0.45, 3.0 * v + 0 * cv.yy, 1330 + v) * (1 - 0.4 * brk)
            m |= (np.abs(cv.xx - ox) < rimw * np.clip(1 - ((cv.yy - oy - 1) / 3.5) ** 2, 0, 1) ** 0.5) & (cv.yy > top) & (cv.yy < oy + 2)   # a low ragged rim of splash, wider than tall
            m &= cv.yy < H - 2
            cv.put(m, WHITE); cv.level[m] = 9; cv.body |= m
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def fan_frames(W=64, H=32, N=6, V=3):
    """bw:azure_fan: a fan of spray torn off the cut's leading edge - broken white streaks and beads spreading forward
    (to the right: the particle turns it to the way it flies) and thinning out."""
    rows = []
    for v in range(V):
        r_ = random.Random(1400 + 23 * v); K = r_.randint(5, 7)
        ln = [(math.radians(r_.uniform(-28, 28) * (0.4 if v == 2 and q_ % 2 else 1) + (14 if v == 2 else 0)), r_.choice((0.45, 0.6, 0.8, 1.0)), r_.uniform(1.3, 2.1), r_.random()) for q_ in range(K)]
        out = []
        for f in range(N):
            cv = Canvas(W, H); ox, oy = 4, H / 2; ph = f / (N - 1); m = np.zeros(cv.xx.shape, bool)
            for a, L, w, q in ln:
                Lk = (W - 10) * L * (0.45 + 0.55 * min(1.0, ph * 1.6)); s0 = Lk * min(0.85, ph * 0.9)      # (the near end lets go first)
                ca, sa = math.cos(a), math.sin(a)
                nj = 2 + int(q * 3)
                for j in range(nj):                                                             # each streak broken in uneven pieces
                    u0, u1 = s0 + (Lk - s0) * (j / nj + 0.05 * q), s0 + (Lk - s0) * ((j + 1) / nj - 0.04 - 0.18 * ((j + q * 7) % 1))
                    if u1 > u0 + 0.8: m |= _seg(cv, ox + ca * u0, oy + sa * u0, ox + ca * u1, oy + sa * u1 + 1.2 * ph * (u1 / W), max(1.3, w * (1 - 0.4 * ph) * (0.75 + 0.25 * j / 2)), 0.6)
                bx, by = ox + ca * (Lk + 3), oy + sa * (Lk + 3) + 2 * ph
                if bx < W - 3 and 2 < by < H - 2: cv.ball(bx, by, w * (1.1 - 0.4 * ph), tail=(ca, sa))
            m &= (cv.yy > 2) & (cv.yy < H - 2) & (cv.xx < W - 2)
            cv.put(m, WHITE); cv.level[m] = 9; cv.body |= m
            if ph < 0.5: cv.clump(ox + 3, oy, 3.8 * (1 - ph * 1.4), 1450 + 23 * v + f)                # (the white it tore from)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def _shard(cv, cx, cy, L, wid, ang, seed, pts=3):
    """An angular shard of foam: a broken polygon of 3-5 corners at uneven reach (straight edges between them), and one
    or two thin spray tails pulled off it."""
    r_ = random.Random(seed); xx, yy = cv.xx - cx, cv.yy - cy
    th = np.mod(np.arctan2(yy, xx) - ang, math.tau); rr = np.hypot(xx, yy)
    nv = r_.randint(3, 5); cs = [(q + r_.uniform(-0.3, 0.3)) * math.tau / nv for q in range(nv)]   # (no gap over half a turn: never a dome)
    rad = [r_.uniform(0.45, 1.0) * L * (0.55 if q % 2 else 1.0) for q in range(nv)]; rad[0] = L
    cs2, rad2 = cs + [cs[0] + math.tau], rad + [rad[0]]
    ths = np.where(th < cs[0], th + math.tau, th); prof = np.zeros(th.shape)
    for q in range(nv):                                                                 # straight edge from corner to corner
        a0, a1, r0, r1 = cs2[q], cs2[q + 1], rad2[q], rad2[q + 1]
        inq = (ths >= a0) & (ths < a1)
        c0, c1 = np.array([r0 * math.cos(a0), r0 * math.sin(a0)]), np.array([r1 * math.cos(a1), r1 * math.sin(a1)])
        nrm = np.array([c1[1] - c0[1], c0[0] - c1[0]]); dd = abs(nrm @ c0) / (np.linalg.norm(nrm) or 1)
        mid = math.atan2(-nrm[1], -nrm[0]) if nrm @ c0 < 0 else math.atan2(nrm[1], nrm[0])
        prof = np.where(inq, dd / np.maximum(np.cos(ths - mid), 0.05), prof)
    m = rr < np.minimum(prof, L * 1.05)
    for q in range(1):                                                                  # one thin spray tail
        a = ang + cs[q] + r_.uniform(-0.3, 0.3); Lt = L * r_.uniform(0.25, 0.45)
        al = xx * math.cos(a) + yy * math.sin(a); pe = -xx * math.sin(a) + yy * math.cos(a)
        m |= (al > 0) & (al < L * 0.8 + Lt) & (np.abs(pe) < 1.1 * (1 - al / (L * 0.8 + Lt)) + 0.25)
        for j in range(2):                                                              # (and it breaks into droplets)
            dj = L * 0.8 + Lt + 1.8 + j * 2.6; m |= np.hypot(xx - dj * math.cos(a), yy - dj * math.sin(a)) < 1.0 - 0.25 * j
    return m


def chunk_frames(W=32, H=32, N=6, V=3):
    """bw:azure_chunk: a shard of foam broken off the wave's edge - angular, two or three long points - tumbling and
    splitting into smaller shards and beads. Three different shards."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); r_ = random.Random(1500 + 31 * v)
            m = np.zeros(cv.xx.shape, bool)
            if ph < 0.8:
                m |= _shard(cv, W / 2 - 2 * ph, H / 2, 9 * (1 - 0.3 * ph), 7.5 * (1 - 0.3 * ph), 0.4 * v + 0.3 * f, 1500 + 31 * v, 2 + v % 2)
                if ph > 0.25: m |= _shard(cv, W / 2 + 5 + 6 * ph, H / 2 + 5 * ph, 4.5 * (1 - 0.4 * ph), 2.4, 1.3 + v, 1520 + v, 2)
            cv.put(m, WHITE); cv.level[m] = 9; cv.body |= m
            cv.put(m & (np.abs(cv.yy - H / 2 - 0.4 * (cv.xx - W / 2)) < 0.45) & (cv.xx > W / 2 + 1) & (cv.xx < W / 2 + 5), SKYC)   # (a short pale crack, off-centre)
            for k in range(int(5 * ph)):
                a = r_.uniform(0, math.tau); d = 7 + 8 * ph * r_.uniform(0.6, 1.2)
                bx, by = W / 2 + math.cos(a) * d, H / 2 + math.sin(a) * d * 0.8
                if 2 < bx < W - 2 and 2 < by < H - 2: cv.ball(bx, by, max(0.8, 1.6 - ph), tail=(math.cos(a), math.sin(a)))
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def beads_frames(W=48, H=24, N=5, V=3):
    """bw:azure_beads: a string of water flung off the cut - teardrops along a bending line, biggest in front (the
    particle turns it to the way it flies), uneven in size and gap, drawing apart as it goes."""
    rows = []
    for v in range(V):
        r_ = random.Random(1600 + 13 * v); K = r_.randint(4, 7); bend = r_.choice((-1, 1)) * r_.uniform(8, 11)
        sz = [3.0] + sorted([r_.uniform(0.8, 1.5) for _ in range(K - 1)], reverse=True)                    # (one big head, twice the rest)
        gaps = [r_.choice((3.2, 4.0, 5.5, 7.0)) for _ in range(K)]
        out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); x = W - 5
            for k in range(K):
                u = (W - 5 - x) / (W - 8); y = H / 2 - bend / 2 + bend * (u ** 1.6) * (1 + 0.3 * ph) + (k % 2 - 0.5) * r_.uniform(0, 1.2)
                if x > 3 and 2 < y < H - 2: cv.ball(x, y, max(0.7, sz[k] * (1 - 0.25 * ph)), tail=(1, 2 * bend * u / W))
                x -= gaps[k] * (1 + 0.4 * ph)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def mist_frames(W=48, H=48, N=6, V=2):
    """bw:azure_mist: the fine spray hanging where the water passed - white specks and short dashes, a few royal-blue
    ones among them, spreading and going out."""
    rows = []
    for v in range(V):
        r_ = random.Random(1700 + 7 * v)
        pts = [(r_.uniform(0, math.tau), r_.uniform(0.15, 1.0), r_.choice((0.8, 1.0, 1.0, 1.3, 1.6)), r_.random()) for _ in range(26)]
        out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); m = np.zeros(cv.xx.shape, bool); mb = np.zeros(cv.xx.shape, bool)
            for a, d, sz, q in pts:
                if q < ph * 0.7: continue                                                       # (going out a few at a time)
                R = (W / 2 - 4) * d * (0.45 + 0.55 * ph); x, y = W / 2 + math.cos(a) * R, H / 2 + math.sin(a) * R * 0.8 + 3 * ph * d
                r0 = sz * (1 - 0.4 * ph) * 0.75
                mk = _seg(cv, x, y, x + math.cos(a) * sz * 1.6, y + math.sin(a) * sz * 1.6, r0, 0.2) if q > 0.6 else (np.hypot(cv.xx - x, cv.yy - y) < r0)
                if q < 0.18: mb |= mk
                else: m |= mk
            cv.put(m, WHITE); cv.put(mb & ~m, BASE); cv.level[m] = 9; cv.level[mb & ~m] = 2; cv.body |= m | mb
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def lace_frames(W=64, H=24, N=6, V=2):
    """bw:azure_lace: foam left lying where the water came down - an open, jagged crescent of white, a few pale holes in
    it, tearing into pieces and going. Lies flat on the ground."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; ph = f / (N - 1)
            u = np.clip((xx - 4) / (W - 8), 0, 1); mid = H - 6 - (H - 12) * np.sin(u * math.pi) * (0.8 + 0.2 * v)
            wid = (2.6 + 1.6 * np.sin(u * math.pi)) * (1 - 0.35 * ph) * (1 + 0.35 * np.sin(xx * 0.9 + v * 2) * (np.sin(xx * 0.37) > 0))
            band = (np.abs(yy - mid) < wid) & (xx > 4) & (xx < W - 4)
            pk = _noise(xx * 0.35, v * 9.0 + 0 * yy, 1870 + v)
            band |= (yy < mid) & (yy > mid - wid - 4.5 * np.clip((pk - 0.72) / 0.28, 0, 1)) & (xx > 6) & (xx < W - 6)   # (a few uneven points thrown up off it)
            gone = band & (_noise(xx * 0.2, yy * 0.3 + v * 3, 1850 + v) > 0.97 - 0.8 * ph ** 1.2)
            band &= ~gone
            cv.put(band, WHITE); cv.level[band] = 9; cv.body |= band
            holes = band & (_noise(xx * 0.4, yy * 0.6 + v * 7, 1800 + v) > 0.82) & (np.abs(yy - mid) < wid * 0.6); cv.put(holes, SKYC)
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


PALE = (228, 246, 255); SKY = (176, 224, 250); SKYD = (120, 186, 236)    # (foam's sky-blue shading, lit to shadowed)


def drop_frames(W=28, H=18, N=4, V=6):
    """bw:azure_drop: a glassy drop of water flung off the coil - inked round; royal blue along its shaded underside, sky
    blue through it, the light caught bright low inside it (as through glass), a white glint along its lit top and a
    fleck of white; pointing the way it flies (the particle turns it so), wobbling as it goes. Six: a long teardrop, a
    round drop trailing a droplet, a thin streak, a fat bead, two drops pulling apart, a flattened wobbling drop."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; wob = math.sin(f * 2.1 + v * 1.3)
            r = (4.4, 3.8, 2.6, 5.0, 3.4, 4.6)[v]; hx, hy = W - r - 3, H / 2
            tl = r * ((2.3, 1.1, 4.0, 0.45, 0.9, 0.7)[v] + 0.3 * wob)
            sq = (1.0, 1.0, 1.25, 1.0, 1.0, 1.45 + 0.2 * wob)[v]                              # (squashed across its flight)
            sx = (1.0, 1.0, 1.0, 1.0, 1.0, 0.8 - 0.1 * wob)[v]
            m = np.hypot((xx - hx) / sx, (yy - hy) * sq) < r
            al = hx - xx; pe = yy - hy
            m |= (al > 0) & (al < r + tl) & (np.abs(pe) < r / sq * np.clip(1 - al / (r + tl), 0, 1) ** 0.8)
            if v == 1: m |= np.hypot(xx - (hx - r - tl - 2.4 - 0.5 * f), yy - hy - 0.4 * wob) < 1.3      # (a droplet coming after it)
            if v == 4:                                                                       # (a second drop, pulling away behind on a thinning neck)
                bx = hx - r * 2.1 - 0.6 * f; m |= np.hypot(xx - bx, yy - hy) < r * 0.72
                m |= (xx > bx) & (xx < hx) & (np.abs(yy - hy) < max(0.4, r * (0.42 - 0.08 * f)))
            g = np.clip((hy + r / sq * 0.9 - yy) / (2 * r / sq), 0, 1)                        # (0 its shaded underside, 1 its lit top)
            cv.put(m, BASE); cv.put(m & (g > 0.28), HI); cv.put(m & (g > 0.52), SKYC)
            cv.put(m & (g < 0.12), DARK)
            ins = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
            low = ins & ~(np.roll(ins, -2, 0)) & (g < 0.35) & (xx > hx - r * 0.9)            # (the light caught low inside it, along its underside)
            cv.put(low, HI)
            cau = m & (np.hypot((xx - (hx - r * 0.25)) * 0.8, yy - (hy + r / sq * 0.42)) < r * 0.28)
            cv.put(cau, SKYC)
            gl = m & (np.hypot(xx - (hx + r * 0.12), yy - (hy - r * 0.12 / sq)) < r * 0.66) & ~(np.hypot(xx - (hx - r * 0.12), yy - (hy + r * 0.08 / sq)) < r * 0.64)
            cv.put(gl & (yy < hy), WHITE)                                                    # (the glint: a crescent along its lit top)
            if v not in (2,): cv.put(m & (np.hypot(xx - (hx - r * 0.5), yy - (hy - r * 0.25 / sq)) < 0.7), WHITE)   # (a fleck)
            if al.size and v in (0, 2): cv.put(m & (np.abs(pe + r * 0.15 * (1 - np.clip(al / (r + tl), 0, 1))) < 0.35) & (al > r * 0.6) & (al < r + tl * 0.7), SKYC)   # (a pale line down its tail)
            cv.level[m] = 9; cv.body |= m
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def _splat(cv, cx, cy, R, r_, ph, arms=7, stretch=(1.0, 1.0), drift=(0.0, 0.0)):
    """Foam splashed out: a flat white body with a jagged, notched edge, thin arms thrown out of it, each ending in a
    bead, and bits of it torn off beyond. Returns (body, shade): shade is the sky-blue side of it, away from the light.
    `ph` 0..1: the arms reach out and the body tears into pieces as it goes."""
    xx, yy = cv.xx, cv.yy; sx, sy = stretch; body = np.zeros(xx.shape, bool)
    for q in range(5 + int(R // 2)):                                              # (the body: a few overlapping, ragged blobs)
        ox, oy = r_.uniform(-0.55, 0.55) * R * sx, r_.uniform(-0.4, 0.4) * R * sy; rq = R * r_.uniform(0.35, 0.6) * (1 - 0.35 * ph)
        ox += (ox * 1.4 + drift[0]) * ph; oy += (oy * 1.4 + drift[1]) * ph
        th = np.arctan2(yy - cy - oy, xx - cx - ox); k = r_.randint(5, 9); p0 = r_.uniform(0, 6)
        rr = rq * (0.8 + 0.2 * np.abs(np.sin(th * k / 2 + p0)) ** 0.4 + 0.35 * (1 - np.abs(np.sin(th * (k + 2) / 2 + p0 * 2))) ** 8)
        if ph > 0.55 and r_.random() < (ph - 0.55) * 1.6: continue                    # (pieces of it gone)
        body |= np.hypot((xx - cx - ox) / sx, (yy - cy - oy) / sy) < rr
    for q in range(arms):                                                         # (arms flung out of it, thinning, a bead at the end)
        a = r_.uniform(0, math.tau); L = R * r_.uniform(0.7, 1.4) * (0.75 + 0.6 * ph); w0 = R * r_.uniform(0.12, 0.2) * (1 - 0.4 * ph)
        bx, by = cx + math.cos(a) * R * 0.4 * sx, cy + math.sin(a) * R * 0.4 * sy
        ex, ey = bx + math.cos(a) * L * sx + drift[0] * ph * 3, by + math.sin(a) * L * sy + drift[1] * ph * 3
        bend = r_.uniform(-0.35, 0.35) * L; mx, my = (bx + ex) / 2 - math.sin(a) * bend, (by + ey) / 2 + math.cos(a) * bend
        if ph < 0.62 or (ph < 0.85 and r_.random() < 0.4):                         # (the arms snap as it comes apart)
            body |= _seg(cv, bx, by, mx, my, w0, w0 * 0.55) | _seg(cv, mx, my, ex, ey, w0 * 0.55, 0.3)
        bd = max(0.7, w0 * r_.uniform(0.7, 1.1)); gap = 1.2 + 2.5 * ph
        body |= np.hypot(xx - ex - math.cos(a) * gap, yy - ey - math.sin(a) * gap) < bd    # (the bead, parting from it)
    for q in range(int(3 + 6 * ph)):                                              # (bits torn off, out beyond it)
        a = r_.uniform(0, math.tau); d = R * r_.uniform(1.1, 1.9) * (0.8 + 0.7 * ph)
        px, py = cx + math.cos(a) * d * sx, cy + math.sin(a) * d * sy; rq = r_.uniform(0.6, 1.4) * (1 - 0.3 * ph)
        if r_.random() < 0.5: body |= _seg(cv, px, py, px + math.cos(a) * rq * 2.2, py + math.sin(a) * rq * 2.2, rq * 0.7, 0.25)
        else: body |= np.hypot(xx - px, yy - py) < rq
    lit = (cx - xx) * 0.45 + (cy - yy) * 0.9
    shade = body & (lit < -R * 0.25 + 1.2 * np.sin(xx * 0.7) * np.cos(yy * 0.5))      # (the side of it away from the light, raggedly)
    return body, shade


def puff_frames(W=48, H=48, N=6, V=6):
    """bw:azure_foam: foam splashed off the water, as an animator draws it - flat white, notched and ragged, arms flung
    out of it ending in beads, bits torn off it, sky blue on its shaded side and a pale line or two in it; flying apart as
    it goes. Six: a splash, a streak flung sideways, a crescent, a scatter of small pieces, a heap dripping, a torn sheet."""
    rows = []
    for v in range(V):
        out = []
        for f in range(N):
            cv = Canvas(W, H); ph = f / (N - 1); r_ = random.Random(2500 + 53 * v); m = np.zeros(cv.xx.shape, bool); sh = m.copy()
            def add_(c):
                nonlocal m, sh; b_, s_ = c; m |= b_; sh |= s_
            if v == 0: add_(_splat(cv, W / 2, H / 2, 9, r_, ph, arms=8))
            elif v == 1: add_(_splat(cv, W / 2 + 4, H / 2, 7, r_, ph, arms=6, stretch=(1.9, 0.7), drift=(-2.0, 0.3)))
            elif v == 2:
                for i, a in enumerate(np.linspace(0.3, math.pi - 0.3, 4)):
                    add_(_splat(cv, W / 2 + math.cos(a) * 13, H / 2 + 7 - math.sin(a) * 12, 4.2 + 1.2 * math.sin(a), r_, ph, arms=3))
            elif v == 3:
                for i in range(6):
                    a = i * 1.05 + r_.uniform(-0.3, 0.3); d = r_.uniform(5, 14)
                    add_(_splat(cv, W / 2 + math.cos(a) * d * (1 + 0.4 * ph), H / 2 + math.sin(a) * d * (1 + 0.4 * ph), r_.uniform(2.2, 3.6), r_, ph, arms=2))
            elif v == 4: add_(_splat(cv, W / 2, H / 2 - 4, 8, r_, ph, arms=9, drift=(0.0, 2.5)))
            else:
                for i in range(4): add_(_splat(cv, 8 + i * 10.5, H / 2 + r_.uniform(-3, 3), r_.uniform(3.5, 5), r_, ph, arms=3, stretch=(1.4, 0.8)))
            m &= (cv.xx > 1.5) & (cv.xx < W - 1.5) & (cv.yy > 1.5) & (cv.yy < H - 1.5)
            cv.put(m, WHITE); cv.put(sh & m, SKY)
            ln = m & (np.abs(np.sin(cv.xx * 0.55 + cv.yy * 0.9 + v)) < 0.07) & ~sh & (_noise(cv.xx * 0.2, cv.yy * 0.2, 2600 + v) > 0.55)
            cv.put(ln, PALE)                                                              # (a pale line or two drawn in it)
            edge = sh & m & ~np.roll(sh, 1, 0); cv.put(edge, PALE)
            cv.level[m] = 9; cv.body |= m
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def scatter_frames(W=48, H=48, N=6, V=4):
    """bw:azure_scatter: a spray of water scattering - a burst of small glassy drops (inked, pale inside, a white fleck),
    fine white splinters and a few flecks of foam, flying out from the middle and spreading as it goes, the drops
    thinning out. Lit over everything else: the scattered spray round the coil."""
    rows = []
    for v in range(V):
        r_ = random.Random(2700 + 29 * v); bias = r_.uniform(0, math.tau)
        bits = [(bias + r_.gauss(0, 1.1) if v % 2 else r_.uniform(0, math.tau), r_.uniform(0.25, 1.0) ** 0.7, r_.random(), r_.uniform(0.7, 1.5)) for _ in range(22)]
        out = []
        for f in range(N):
            cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; ph = f / (N - 1); drops = np.zeros(xx.shape, bool); foam = drops.copy()
            for a, d, q, sz in bits:
                if q < ph * 0.6: continue                                               # (thinning out)
                R = (W / 2 - 4) * d * (0.35 + 0.65 * ph ** 0.7); x, y = W / 2 + math.cos(a) * R, H / 2 + math.sin(a) * R + 4 * ph * ph * d
                if q > 0.72:                                                            # (a fine splinter, pointing out)
                    L = 2.5 + 2.5 * sz * (1 - 0.4 * ph); foam |= _seg(cv, x - math.cos(a) * L, y - math.sin(a) * L, x, y, 0.25, 0.55 * sz)
                elif q > 0.55: foam |= np.hypot(xx - x, yy - y) < 0.7 * sz               # (a fleck of foam)
                else: drops |= np.hypot((xx - x), (yy - y)) < 0.75 + 0.6 * sz             # (a drop)
            cv.put(drops, SKYC)
            ins = drops & np.roll(drops, 1, 0) & np.roll(drops, -1, 0) & np.roll(drops, 1, 1) & np.roll(drops, -1, 1)
            cv.put(drops & ~ins & (yy > 0), HI)                                         # (a ring of blue round each drop, inside its ink)
            fl = ins & ~np.roll(ins, 1, 0) & ~np.roll(ins, 1, 1); cv.put(fl, WHITE)       # (the fleck of light on it)
            cv.put(foam, WHITE)
            m = drops | foam; cv.level[m] = 9; cv.body |= m
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


def dissolve_frames(W=64, H=40, N=6, V=3):
    """bw:azure_dissolve: a length of the coil's water coming apart as it breaks - a curved band of banded water (navy
    under, royal blue, a cyan line), foam riding its crest; it tears into pieces along cracks, the pieces fall away and
    shrink into beads and glassy drops, white foam bursting off the tears and flecks flying, until only spray is left.
    Three: a band arched up, one sagging, one with its crest thrown forward."""
    rows = []
    for v in range(V):
        r_ = random.Random(3100 + 41 * v); cuts = sorted(r_.uniform(0.15, 0.85) for _ in range(3 + v % 2))
        out = []
        for f in range(N):
            cv = Canvas(W, H); xx, yy = cv.xx, cv.yy; ph = f / (N - 1)
            u = (xx - 4) / (W - 8)                                                        # (0..1 along the band)
            bend = (-1, 1, -0.4)[v]; mid = H / 2 + bend * 7 * np.sin(np.pi * u) + (2 if v == 2 else 0) * np.sin(2 * np.pi * u)
            thick = (6.5 - 1.5 * v % 2) * (1 - ph) ** 0.8 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.4
            g = np.zeros(xx.shape, bool)
            for c in cuts: g |= np.abs(u - c) < 0.012 + 0.07 * ph ** 1.2              # (the tears opening)
            drop = ph * ph * 10 * (0.5 + 0.5 * np.sin(u * 9 + v))                       # (the pieces falling away)
            band = (np.abs(yy - mid - drop) < thick) & (u > 0.02 + 0.2 * ph) & (u < 0.98) & ~g
            band &= _noise(xx * 0.15, yy * 0.15, 3200 + v + f) > 0.18 + 0.5 * ph         # (holes eating it)
            gg = np.clip((mid + drop - yy) / (2 * np.maximum(thick, 0.5)) + 0.5, 0, 1)
            if band.any(): cv.water(band, gg)
            crest = band & (yy < mid + drop - thick * 0.35) & (_noise(xx * 0.2, yy * 0.3, 3300 + v) > 0.45)
            cv.put(crest, WHITE)                                                          # (foam riding its crest)
            for i in range(10 + 6 * f):                                                   # (foam bursting off the tears, drops and flecks flying)
                c = cuts[i % len(cuts)]; a = r_.uniform(0, math.tau); d = r_.uniform(1, 4 + 14 * ph)
                x = 4 + c * (W - 8) + math.cos(a) * d; y = H / 2 + bend * 7 * math.sin(math.pi * c) + math.sin(a) * d * 0.7 + 6 * ph * ph
                rr = r_.uniform(0.6, 1.6) * (1 - 0.45 * ph)
                if i % 3 == 0 and ph < 0.85: m = np.hypot(xx - x, (yy - y) * 1.2) < rr * 1.7; cv.put(m, WHITE); cv.level[m] = 9; cv.body |= m
                else:
                    m = np.hypot(xx - x, yy - y) < rr; cv.put(m, SKYC); fl = np.hypot(xx - x + rr * 0.3, yy - y + rr * 0.3) < rr * 0.35; cv.put(fl & m, WHITE)
                    cv.level[m] = 9; cv.body |= m
            out.append(cv.finish())
        rows.append(out)
    return _rows(rows)


DEBRIS = {  # name: (painter, frame w, h, frames, variants, facing)
    "crown": (crown_frames, 48, 48, 6, 3, "lookat_y"), "fan": (fan_frames, 64, 32, 6, 3, "lookat_direction"),
    "chunk": (chunk_frames, 32, 32, 6, 3, "lookat_xyz"), "beads": (beads_frames, 48, 24, 5, 3, "lookat_direction"),
    "mist": (mist_frames, 48, 48, 6, 2, "lookat_xyz"), "lace": (lace_frames, 64, 24, 6, 2, "emitter_transform_xz"),
    "drop": (drop_frames, 28, 18, 4, 6, "lookat_direction"), "puff": (puff_frames, 48, 48, 6, 6, "lookat_xyz"),
    "scatter": (scatter_frames, 48, 48, 6, 4, "lookat_xyz"), "dissolve": (dissolve_frames, 64, 40, 6, 3, "lookat_direction")}


def save(arr, path):
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").save(path)


def write_all(folder):
    import os
    for name, fn in (("bw_el_wave", wave_frames), ("bw_el_geyser", geyser_frames), ("bw_el_surge", surge_frames),
                     ("bw_el_rope", rope_frames), ("bw_el_current", current_frames), ("bw_el_drop", drop), ("bw_el_bubble", bubble)):
        save(fn(), os.path.join(folder, name + ".png"))


def flood_frames(S=256, N=7):
    """The flood, seen from above, lying on the ground: a ring of white foam with a torn, toothed edge and crack lines,
    a band of pale blue water just inside it, spreading outward frame by frame, foam balls thrown off its edge, and at
    the end breaking up into clumps (as the references: the splash spreading out over the floor round the blow)."""
    out = []; c = (S - 1) / 2
    for k in range(N):
        cv = Canvas(S, S); xx, yy = cv.xx, cv.yy; r = np.hypot(xx - c, yy - c); ang = np.arctan2(yy - c, xx - c)
        prog = (k + 1) / N
        R = (0.22 + 0.68 * prog ** 0.75) * c
        teeth = 0.05 * c * np.abs(np.sin(ang * 11 + k)) ** 0.35 + 0.08 * c * (1 - np.abs(np.sin(ang * 17 + 2 * k))) ** 6 + 0.02 * c * (_noise((ang + 3.2) * 9, k * 0.7, 21) - 0.5)
        bw = (0.2 - 0.07 * prog) * c; wb = (0.07 + 0.03 * (1 - prog)) * c
        outer = R + teeth; inner = R - bw + 0.04 * c * (_noise((ang + 3.2) * 6, k, 22) - 0.5)
        water = (r < inner) & (r > inner - wb)
        foam = (r >= inner) & (r < outer)
        if k == 0: water = r < inner; foam = (r >= inner) & (r < outer)
        if k >= N - 2:                                                                          # breaking up at the end
            brk = _noise(xx * 0.06, yy * 0.06, 30 + k) > (0.42 if k == N - 2 else 0.55)
            water &= brk; foam &= brk
        g = (r - (inner - wb)) / np.maximum(wb, 1)
        cv.water(water, 0.55 + 0.45 * g)
        cv.put(foam, WHITE); cv.level[foam] = 9
        holes = foam & (np.abs(np.sin(ang * 13 + k)) > 0.93) & (np.abs(r - (inner + outer) / 2) < bw * 0.18)   # (royal-blue holes in the foam)
        cv.put(holes, BASE)
        ring_ = np.zeros(foam.shape, bool)
        for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)): ring_ |= np.roll(foam, (dy, dx), (0, 1))
        cv.put(ring_ & ~foam & water, NAVY)                                                     # (a navy line where it meets the water)
        rnd = random.Random(500 + k)
        for q in range(int(8 + 4 * prog)):                                                    # cauliflower clumps riding the edge
            a = rnd.random() * math.tau; rr = R + rnd.uniform(-0.3, 0.6) * bw
            if k >= N - 2 and rnd.random() < 0.5: continue
            cv.clump(c + math.cos(a) * rr, c + math.sin(a) * rr, (0.05 + 0.035 * rnd.random()) * c, 1000 + q + 37 * k)
        for q in range(16 if k < N - 1 else 8):                                                 # foam balls flung off outward
            a = rnd.random() * math.tau; rr = min(R + bw * 0.4 + (6 + rnd.random() * 18) * (0.5 + prog), c - 6)
            cv.ball(c + math.cos(a) * rr, c + math.sin(a) * rr, 2 + rnd.random() * 3, tail=(math.cos(a), math.sin(a)))
        img = cv.finish(); al_ = img[..., 3] > 0; ring2 = np.zeros(al_.shape, bool)
        for dy, dx in ((1, 0), (0, 1), (-1, 0), (0, -1)): ring2 |= np.roll(al_, (dy, dx), (0, 1))
        ring2 &= ~al_; img[ring2, :3] = INK; img[ring2, 3] = 255                                # (a heavier ink edge: it is drawn large)
        img[:3, :, 3] = 0; img[-3:, :, 3] = 0; img[:, :3, 3] = 0; img[:, -3:, 3] = 0
        out.append(img)
    return _sheet(out)


def wall_frames(S=128, N=7):
    """A wall of water seen from the front, its foot on the ground (the bottom of the picture): it rears up, its crest
    tears into white foam and teeth, then it crashes down into a spread of foam. Set up in a ring of upright pictures
    facing outward, round the blow, it is the flood's breaking wave standing up off the ground as it races out."""
    out = []
    HGT = [0.3, 0.55, 0.78, 0.9, 0.82, 0.5, 0.25]
    for k in range(N):
        cv = Canvas(S, S); xx, yy = cv.xx, cv.yy; h = HGT[k] * S
        top = S - 2 - h * (0.82 + 0.1 * np.sin(xx / S * math.tau * 1.5 + k) + 0.06 * np.sin(xx / S * math.tau * 4 - k))
        side = np.clip(np.minimum(xx, S - 1 - xx) / (S * 0.12), 0, 1)                          # its ends fall away, so walls side by side blend
        top = S - 2 - (S - 2 - top) * side ** 0.7
        m = (yy >= top) & (yy < S - 1)
        g = 1 - (yy - top) / np.maximum(S - 1 - top, 1)
        ink = (np.abs(yy - (top + (S - top) * 0.45 + 2 * np.sin(xx * 0.2 + k))) < 0.7) & (np.sin(xx * 0.09 + k) > -0.2)
        cv.water(m & (k < N - 1 or True), g, ink)
        r_ = random.Random(1300 + k); crest = 5 + 3 * (k >= 3)                                    # the crest tearing into foam
        for q in range(9):
            x = (q + 0.5) / 9 * S + r_.uniform(-4, 4); t_ = float(np.interp(x, xx[0], top[0]))
            if t_ > S - 6: continue
            cv.clump(x, t_ + 2 + (k >= 4) * (S - t_) * 0.25, (crest + r_.random() * 3) * (1.3 if k == 4 else 1), 1400 + q + 17 * k)
        tooth = (yy < top + 2) & (yy > top - 7 - 5 * (k in (2, 3))) & (np.abs(np.sin(xx * 0.55 + k)) > 0.8 - 0.1 * k / N) & (side > 0.5)
        cv.put(tooth, WHITE); cv.level[tooth] = 9
        for q in range(6 if k < N - 1 else 3):                                                     # spray flung up off it
            x = r_.uniform(10, S - 10); t_ = float(np.interp(x, xx[0], top[0]))
            cv.ball(x + r_.uniform(-4, 4), t_ - 8 - r_.random() * 14, 1.8 + r_.random() * 2.4, tail=(0, -1))
        img = cv.finish(); img[:2, :, 3] = 0; img[:, :2, 3] = 0; img[:, -2:, 3] = 0
        out.append(img)
    return _sheet(out)


def braid(L=128, W=48, seed=0):
    """A flat painting of the stream (2.5D): two strands of banded water twisting over and under each other along its
    length (left to right), foam where they cross, ink round it - for flat cards laid along the path."""
    cv = Canvas(L, W); xx, yy = cv.xx, cv.yy; c = W / 2
    for strand, ph in ((0, 0.0), (1, math.pi)):
        mid = c + 13 * np.sin(xx / L * math.tau * 2 + ph)
        th = 6.5 + 3 * np.cos(xx / L * math.tau * 2 + ph)                            # (thicker where it comes over the other)
        front = np.cos(xx / L * math.tau * 2 + ph) > 0
        m = (np.abs(yy - mid) < th) & ((front) | (cv.level < 0))
        g = 1 - (yy - (mid - th)) / np.maximum(2 * th, 1)
        cv.water(m, g, (np.abs(yy - mid - th * 0.3) < 0.6) & front)
    r_ = random.Random(77 + seed)
    for q in range(4):                                                             # foam where they cross
        x = (q + 0.25) / 4 * L + r_.uniform(-3, 3); cv.clump(x, c + r_.uniform(-3, 3), 4.5 + r_.random() * 1.5, 1700 + q + seed)
    for q in range(6): cv.ball(r_.uniform(4, L - 4), r_.choice((4.0, W - 4.0)), 1.6 + r_.random(), tail=(-1, 0))
    img = cv.finish(open_sides="x"); return img


def skirt(W=128, H=64, seed=0):
    """The white foam thrown out round the foot of the flood's wall, folded like paper: a band of torn white foam with
    a ragged inked top, crack lines, and a strip of the pale water it rose from along its foot."""
    cv = Canvas(W, H); xx, yy = cv.xx, cv.yy
    top = 6 + 10 * _noise(xx * 0.12, seed, 61) + 6 * np.abs(np.sin(xx * 0.31 + seed))
    side = np.clip(np.minimum(xx, W - 1 - xx) / 10, 0, 1); top = H - 1 - (H - 1 - top) * side ** 0.6
    m = (yy >= top) & (yy < H - 1)
    cv.put(m, WHITE); cv.level[m] = 9; cv.put(m & (yy > H - 14), FOAMSH)
    cv.put(m & (np.abs(_noise(xx * 0.1 + seed, yy * 0.1, 62) - 0.5) < 0.025), INK)
    cv.water((yy >= H - 7) & (yy < H - 1) & (side > 0.2), 0.75 + 0.2 * np.sin(xx * 0.2))
    return cv.finish()


def ribbon(W=64, L=96, back=False):
    """One length of the 2.5D stream (as the anime draws it): a broad flat band of water, its width across the picture
    and its length up it - deep blue to pale in bands across, ink lines running along, torn white foam along both edges,
    seamless at both ends so lengths join into one twisting ribbon. `back`: the band's underside, darker."""
    cv = Canvas(W, L); xx, yy = cv.xx, cv.yy; t = yy / L * math.tau
    e0 = 6 + 3 * np.sin(t * 2 + 0.7) + 2 * np.sin(t * 5); e1 = W - 7 - 3 * np.sin(t * 3 + 1.9) - 2 * np.sin(t * 4)   # (periodic along its length: it joins up)
    m = (xx >= e0) & (xx <= e1)
    g = (xx - e0) / np.maximum(e1 - e0, 1)
    g = 1 - np.abs(g - 0.62) * 1.9 if not back else 0.45 - np.abs(g - 0.5) * 0.8
    cv.water(m, np.clip(g, 0, 1), ((np.abs(xx - (W * 0.42 + 4 * np.sin(t * 2))) < 0.7) | (np.abs(xx - (W * 0.7 + 3 * np.sin(t * 3 + 1))) < 0.6)))
    foam = ((xx < e0 + 4) & (xx > e0 - 3 - 3 * np.abs(np.sin(t * 7)))) | ((xx > e1 - 4) & (xx < e1 + 3 + 3 * np.abs(np.sin(t * 6 + 1))))
    cv.put(foam & (yy > -1), WHITE); cv.level[foam] = 9
    cv.put(foam & (np.abs(np.sin(t * 9)) < 0.12), FOAMSH)
    img = cv.finish(); img[0, :, :] = img[1, :, :]; img[-1, :, :] = img[-2, :, :]          # (no ink across its ends: lengths run on into each other)
    return img


def band(W=48, L=256):
    """The stream's band: deep blue at both edges shading in bands to pale cyan along the middle, a continuous white rim
    of foam on both sides with a soft wavy inner edge, a thin ink line along both outer edges - seamless along its
    length (it scrolls)."""
    img = np.zeros((L, W, 4)); yy, xx = np.mgrid[0:L, 0:W].astype(float); t = yy / L * math.tau
    x0 = 2.0 + 0.6 * np.sin(t * 4); x1 = W - 3.0 - 0.6 * np.sin(t * 4 + 2)
    inside = (xx >= x0) & (xx <= x1); g = (xx - x0) / np.maximum(x1 - x0, 1); c = np.abs(g - 0.5) * 2      # (0 in the middle, 1 at the edges)
    g2 = g + 0.04 * np.sin(t * 2)                                                              # (one low, slow waver along it; otherwise shaded across only)
    col = np.where((np.abs(g2 - 0.38) < 0.05)[..., None], np.array(NAVY), np.where((g2 < 0.5)[..., None], np.array(HI), np.array(BASE)))
    img[inside, :3] = col[inside]; img[inside, 3] = 255
    rim = 0.12 + 0.035 * np.sin(t * 5) + 0.02 * np.sin(t * 11 + 1)                              # (the foam rim, its inner edge softly waving)
    foam = inside & ((g < rim) | (g > 1 - rim - 0.02 * np.sin(t * 6 + 2))); img[foam, :3] = WHITE
    img[foam & ((g < rim - 0.07) | (g > 1 - rim + 0.05)) & (np.sin(t * 9) > 0.3), :3] = FOAMSH
    edge = inside & ~(np.roll(inside, 1, 1) & np.roll(inside, -1, 1)); img[edge, :3] = INK          # (a thin ink line along both edges)
    return img


def band_streak(W=48, L=320, seed=11):
    """The stream's band in the brushed-strands style of the Azure cut: dozens of strands of different widths running
    along it - white along one side, then sky and cyan, then blue, deep navy along the other side - each of its own
    length, starting and ending at its own places and thinning out into specks at its ends (dithered, so it frays
    rather than stops square); the outermost strands break into dashes and specks; a few long thin black threads.
    Seamless along its length (it scrolls)."""
    img = np.zeros((L, W, 4)); yy, xx = np.mgrid[0:L, 0:W].astype(float); t = yy / L * math.tau
    r_ = random.Random(seed); SKY_ = (170, 238, 255); CY = (64, 224, 255); BL = (30, 110, 255); DP = (26, 70, 210)
    dith = np.array(Image.effect_noise((W, L), 64)).astype(float) / 255.0 if hasattr(Image, "effect_noise") else np.random.default_rng(3).random((L, W))
    def colour(g):
        q = r_.random()
        if g < 0.25: return (WHITE, WHITE, SKY_)[int(q * 3)]
        if g < 0.5: return (SKY_, CY, CY, WHITE)[int(q * 4)]
        if g < 0.78: return (BL, BL, CY, DP)[int(q * 4)]
        return (NAVY, DP, NAVY)[int(q * 3)]
    strands = []
    for k in range(52):
        g = r_.random(); edge = min(g, 1 - g)
        strands.append((g, colour(g), r_.uniform(0.5, 1.6), r_.randint(1, 3), r_.uniform(0, 6.3), r_.uniform(0.6, 1.0), edge))
    order = {NAVY: 0, DP: 0, BL: 1, CY: 2, SKY_: 3, WHITE: 4}
    strands.sort(key=lambda s_: order.get(s_[1], 2))
    for g, col, w, n, ph, frac, edge in strands:
        x = 3 + g * (W - 6) + 0.9 * np.sin(t * n + ph)
        cyc = ((t * n / (2 * math.pi) + ph / 6.3) % 1.0)                                       # (where along its own run each point is: 0..1, n runs round the band)
        on = cyc < frac; fade = np.clip(np.minimum(cyc / 0.2, (frac - cyc) / (0.28 * frac)), 0, 1)
        if edge < 0.08: on &= np.sin(t * 23 + ph * 3) > -0.1                                    # (the outermost break into dashes and specks)
        m = (np.abs(xx - x) < w) & on & (dith < fade)
        img[m, :3] = col; img[m, 3] = 255
    for k, (g, ph) in enumerate(((0.3, 0.4), (0.55, 2.1), (0.7, 4.0), (0.88, 1.2))):           # long thin black threads, unbroken
        x = 3 + g * (W - 6) + 0.9 * np.sin(t * 1 + ph); m = (np.abs(xx - x) < 0.45) & (img[..., 3] > 0)
        img[m, :3] = INK
    return img
