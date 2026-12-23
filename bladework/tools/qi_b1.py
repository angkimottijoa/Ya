"""Sword qi 1-8 (docs/sword_qi_design.md section 4): the first eight swords. See tools/qiart.py for the conventions."""
import math, random
import numpy as np
from qiart import (Canvas, register, stroke, crescent_w, taper, arc_pts, curve, noise, fbm, smooth, ease_out, ease_in,
                   mix, hexc, bands, disc, polygon, blur, dilate, INK)

N = 12


# ---------------------------------------------------------------- ① 월광검 Moonlit Blade: a flying crescent of moonlight
def moon(q):
    """A thin silver crescent, a true moon's sickle: the outer rim a hard white-silver edge with a gleam that runs along
    it, the inner side melting into pale blue moonlight mottled with faint grey 'maria', a crisp light-blue inner rim.
    It is thrown whole (it flies): it flares in, hangs bright as it flies, then dissolves from its trailing horn into
    bright silver grains that drift down and twinkle out."""
    W, H = q["W"], q["H"]; v = q["v"]
    SIL, PALE, BLUE, DEEP, RIM = hexc("f4f7ff"), hexc("cfe2ff"), hexc("7fa6e8"), hexc("2c3f78"), hexc("a9c8ff")
    c_, s_ = W * 0.92, H * 0.6; R = c_ * c_ / (8 * s_) + s_ / 2; half = math.degrees(math.asin(c_ / 2 / R))
    cx, cy = W * 0.5, H * 0.22 + R
    a0, a1 = 270 - half, 270 + half
    pts = arc_pts(cx, cy, R, a0, a1, 64)
    wid0 = lambda u: H * 0.15 * crescent_w(u, 0.5, 0.85)
    r0 = random.Random(1000 + v)
    grains = [(r0.random(), r0.uniform(-0.6, 0.9), r0.uniform(0.55, 1.0), r0.random() < 0.35, r0.uniform(0.5, 1.2)) for _ in range(40)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        grow = ease_out(min(1, (p + 0.06) / 0.2))
        lo, hi = 0.5 - 0.5 * grow, 0.5 + 0.5 * grow
        edge = max(0.0, (p - 0.55) / 0.4) * 1.12             # the dissolve front, from the trailing horn (u = 0)
        thin = [0.45, 0.8][f] if f < 2 else 1.0           # (a sliver from the first frame)
        wid = lambda u: wid0(u) * thin * (np.clip((u - edge) / 0.3, 0, 1) ** 0.8 if edge > 0 else 1)   # (the eroding end stays a point)
        cov, u, ac = stroke(cv, pts, wid, lo, hi)
        if grow < 1: cov = cov * smooth(-0.15, 0.15, np.minimum(u - lo, hi - u) / 0.2 - np.abs(ac))
        lit = mix(BLUE, PALE, smooth(0.6, -0.4, ac))
        mar = smooth(0.5, 0.72, fbm(cv.xx * 0.16 + v * 7 + p * 2, cv.yy * 0.35, 31)) * smooth(0.85, 0.1, np.abs(ac))
        col = mix(lit, BLUE, mar * 0.4)
        col = np.where((ac < -0.45)[..., None], np.asarray(SIL, float), col)
        col = np.where((ac > 0.62)[..., None], np.asarray(RIM, float), col)
        col = np.where((ac > 0.8)[..., None], np.asarray(SIL, float), col)          # (a hard bright inner edge)
        gl = 0.12 + 0.76 * smooth(0.1, 0.85, p)              # a gleam running along the outer edge
        gleam = np.exp(-((u - gl) / 0.07) ** 2) * smooth(0.3, -0.7, ac)
        heat = 1 - smooth(0.1, 0.45, p)
        col = mix(col, (255, 255, 255), np.clip(heat * (1 - np.abs(ac)) * 1.2 + gleam * 1.1, 0, 1))
        cv.over(cov, col)
        cv.outline(DEEP, 1.0, thresh=0.25, alpha=0.75)
        # silver grains: a few along its back while it flies, and the dissolve turning into them
        for k, (uk, off, s, glint, dr) in enumerate(grains):
            if uk > hi or uk < lo: continue
            ang = math.radians(lerp_(a0, a1, uk)); rr = R + H * 0.16 * off
            x, y = cx + rr * math.cos(ang), cy + rr * math.sin(ang)
            if edge > 0 and uk < edge:
                t = min(1.0, (edge - uk) / 0.5)
                x -= t * W * 0.05 * dr; y += t * H * 0.55 * dr
                k_ = 1 - smooth(0.6, 1.0, t)
            elif k % 4 == 0 and off < 0:
                k_ = 0.75; y -= 1.0
            else: continue
            tw = 0.7 + 0.3 * math.sin(f * 2.3 + k)
            m = disc(cv, x, y, (0.65 + 0.45 * s) * k_ * tw)
            if glint and k_ > 0.3: m = np.maximum(m, _star(cv, x, y, 2.4 * k_, 2.4 * k_, 0, 0.3))
            cv.over(m, (255, 255, 255))
        cv.glow(PALE, 2.2, 0.55 * (1 - 0.6 * smooth(0.6, 1, p)))
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


def lerp_(a, b, t): return a + (b - a) * t


register("moon", moon, 160, 36, N, V=1, face="along", life=0.9, length=3.2, material="blend",
         beh={"b": "fly", "speed": 14, "range": 12, "pierce": 2, "every": [3]},
         en="Moonlit Blade", ko="월광검", kind="sword", tint=(0.82, 0.88, 1.0), icon=("#ffffff", "#c8d8f8", "#5a6fa8"), tier="A", module="qi_b1")


# ================================================================ shared bits for ②-⑧
from qiart import polyline, lerp


def _frac(x): return x - np.floor(x)


def _rot(pts, ang, ox, oy, sc=1.0):
    c, s = math.cos(ang), math.sin(ang)
    return [(ox + sc * (x * c - y * s), oy + sc * (x * s + y * c)) for x, y in pts]


def _seg(cv, a, b, w0, w1=0.0, soft=0.6):
    """A tapering straight stroke from a (half-width w0) to b (w1)."""
    cov, u, ac = stroke(cv, [a, b], lambda t: w0 + (w1 - w0) * t, soft=soft)
    return cov


def _star(cv, x, y, rl, rs, ang=0.0, w=0.55):
    """A four-point glint: two crossed needles (long rl, short rs)."""
    c, s = math.cos(ang), math.sin(ang)
    m = np.zeros(cv.a.shape)
    for (dx, dy, r) in ((c, s, rl), (-s, c, rs)):
        m = np.maximum(m, _seg(cv, (x, y), (x + dx * r, y + dy * r), w, 0))
        m = np.maximum(m, _seg(cv, (x, y), (x - dx * r, y - dy * r), w, 0))
    return m


def _sides(cv, pts, hw_up, hw_dn, soft=0.6):
    """A stroke whose upper (y-) and lower (y+) half-widths differ: hw_up(u), hw_dn(u). Returns cov, u, across(-1..1)."""
    d, u, side = polyline(cv, pts)
    hw = np.where(side < 0, hw_up(u), hw_dn(u)); hw = np.maximum(hw, 0)
    cov = np.clip((hw - d) * cv.S / soft + 0.5, 0, 1) * (hw > 0.05)
    return cov, u, np.clip(d / np.maximum(hw, 1e-6), 0, 1) * side


def _end(p, a=0.9): return 1 - smooth(a, 1.0, p)


# ---------------------------------------------------------------- ② 섬영검 Flash Shadow
def flash(q):
    """Iaido. Variant 0 (at the cut): a white hairline drawn in one instant, and riding under it its after-image - a
    band of ink-dark shadow (먹색 잔상), crisp along the light, dry-brushed below. The light thins away from both ends,
    the ink band lingers after it and is swept apart into brush streaks. Variant 1 (the delayed burst on the same
    line): four clean blades of light cross it one after another, each shorter than the last, each with its own ink
    after-image; they thin to hairlines and the ink is swept away."""
    W, H, v = q["W"], q["H"], q["v"]
    WHT, PALE, INKC, SLATE = (255, 255, 255), hexc("dfe9ff"), hexc("10111b"), hexc("3a3e56")
    y0 = H * 0.5; x0, x1 = W * 0.02, W * 0.98
    out = []

    def blade(cv, cx_, cy_, hl, deg, A, hair, ink, age, seed):
        """One cut: its ink after-image band, then the white lens (no outline inside the white)."""
        rd = math.radians(deg); dx, dy = math.cos(rd), math.sin(rd); nx, ny = -dy, dx
        pa, pb = (cx_ - hl * dx, cy_ - hl * dy), (cx_ + hl * dx, cy_ + hl * dy)
        if ink > 0.01:
            off = A * 0.55 + 1.2
            sh = 2.6 * (0.8 + 0.4 * min(1, age / 4))
            qa, qb = (pa[0] + nx * off - dx * 2, pa[1] + ny * off), (pb[0] + nx * off - dx * 2, pb[1] + ny * off)
            c, u, ac = stroke(cv, [qa, qb], lambda t: sh * taper(t, 0.4, 0.62, 1.1, 1.3))
            brush = smooth(0.0, 1.0, ac) * 1.0              # (its lower half is dry-brushed)
            sweep = 0.12 + 0.75 * (1 - ink)
            streak = noise(cv.xx * 0.045 + age * 0.4, cv.yy * 1.5, seed)
            dry = smooth(sweep, sweep + 0.12, streak + 0.35 * (1 - brush))
            cv.over(c * dry * ink, mix(INKC, SLATE, smooth(-0.3, 0.9, ac)))
        wid = lambda t: np.maximum(A * np.sin(np.pi * np.clip(t, 0, 1)) ** 1.5, hair * taper(t, 0.4, 0.6, 1.2, 1.2))
        c, u, ac = stroke(cv, [pa, pb], wid)
        cv.over(c, mix(WHT, PALE, smooth(0.55, 1.0, np.abs(ac))))
        return c

    if v == 0:
        for f in range(q["N"]):
            p = f / (q["N"] - 1); cv = Canvas(W, H)
            head = min(1.0, 0.7 + 0.3 * f)
            # the after-image band: lags the light, lingers after it
            e = smooth(0.4, 0.88, p)
            ink = 1 - smooth(0.55, 1.0, p)
            hl = (x1 - x0) / 2
            cx_ = x0 + hl * head; hl_ = hl * head
            # (its reveal: drawn behind the light's head)
            c_light = None
            sh = 2.7 * (0.85 + 0.3 * p)
            off = 2.2 + 1.2 * p
            c, u, ac = stroke(cv, [(x0 - 2 - 6 * p, y0 + off), (x0 + (x1 - x0) * max(0.0, head - 0.12) - 6 * p, y0 + off)],
                              lambda t: sh * taper(t, 0.35, 0.62, 1.0, 1.4))
            sweep = 0.1 + 0.85 * smooth(0.5, 1.0, p)
            streak = noise(cv.xx * 0.045 + p * 3, cv.yy * 1.5, 5)
            dry = smooth(sweep, sweep + 0.12, streak + 0.4 * (1 - smooth(0.0, 1.0, ac)))
            cv.over(c * dry * ink, mix(INKC, SLATE, smooth(-0.3, 0.9, ac)))
            # the hairline of light, thinning from both ends after the hold
            pts = [(x0, y0), (x1, y0)]
            d, u, side = polyline(cv, pts)
            uu = (u - 0.5) / max(1 - e, 1e-3) + 0.5
            hw = (1.0 if f < 2 else 0.8) * taper(uu, 0.4, 0.6, 1.2, 1.2) * (u <= head) * (np.abs(uu - 0.5) <= 0.5)
            if f == 0: hw = hw * np.clip((head - u) / 0.12, 0, 1)
            ln = np.clip((hw - d) * cv.S / 0.6 + 0.5, 0, 1) * (hw > 0.05)
            cv.over(ln, mix(PALE, WHT, smooth(0.6, 0.0, d / np.maximum(hw, 1e-3))))
            cv.glow(PALE, 1.5, 0.6 * (1 - e), src=ln)
            cv.fade(_end(p, 0.92))
            out.append(cv.frame())
        return out
    cuts = [(0.5, 0.0, 1.0, 1.0, 0), (0.46, 20.0, 0.74, 0.9, 1), (0.54, -18.0, 0.6, 0.8, 2), (0.5, 9.0, 0.44, 0.7, 3)]
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        white = np.zeros(cv.a.shape)
        for i, (uc, deg, ln_, wk, t0) in enumerate(cuts):
            age = f - t0
            if age < 0: continue
            A = wk * H * 0.085 * ([1.1, 1.0, 0.7, 0.45, 0.25, 0.1][age] if age < 6 else 0.0)
            hair = 0.55 * wk * (1 - smooth(5.0, 7.0, age))
            ink = 1 - smooth(3.0, 8.0, age)
            if A < 0.05 and hair < 0.05 and ink < 0.02: continue
            hl = ln_ * (x1 - x0) / 2 * (1 - 0.06 * i)
            c = blade(cv, x0 + uc * (x1 - x0), y0 + (i % 2 - 0.5) * 2.0 * (i > 0), hl, deg, A, hair, ink, age, 31 + i)
            white = np.maximum(white, c)
        if f < 2:                       # the detonation: one white flash over the whole cut
            fl_ = [0.85, 0.4][f]
            ell = smooth(1.0, 0.0, np.hypot((cv.xx - W / 2) / (W * 0.5), (cv.yy - y0) / (H * 0.46)))
            cv.under(ell ** 1.5 * fl_, (255, 255, 255))
            cv.over(smooth(0.55, 0.85, ell) * fl_, (255, 255, 255))
        cv.glow(WHT, 2.6, [0.9, 0.75, 0.6, 0.45, 0.3, 0.15][f] if f < 6 else 0.0, src=white)
        cv.fade(_end(p, 0.86))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- ③ 혈월검 Crimson Moon
def crimson(q):
    """A wound torn in the air: a heavy crimson gash whose lips are torn into teeth of every size - two or three great
    raked fangs among small ragged ones - a white-hot seam at its heart, a thin black-charred rim. It is a mark - it
    stays, its seam throbbing - then a black crust creeps in from both lips, cracked with red, until the scab breaks
    up and crumbles away. No flame: only blood-red heat and char."""
    W, H, v = q["W"], q["H"], q["v"]
    CHAR, CRUST, DEEP, CRIM, HOT, CORE, EMB = hexc("0e0207"), hexc("1d050b"), hexc("5e0717"), hexc("c3142f"), hexc("ff4a5c"), hexc("fff0f2"), hexc("ff2a40")
    path = curve(lambda u: (W * 0.03 + u * W * 0.94, H * 0.36 + u * H * 0.16 + H * 0.1 * math.sin(math.pi * u)), 40)
    def teeth(seed, n_big):
        rr = random.Random(seed); us, vs = [0.0], [0.6]
        x = 0.1
        bigs = set(rr.sample(range(3, 9), n_big))
        i = 0
        while x < 0.86:
            big = i in bigs
            span = rr.uniform(0.1, 0.14) if big else rr.uniform(0.035, 0.07)
            lean = rr.uniform(0.12, 0.45)
            hi = rr.uniform(1.9, 2.3) if big else rr.uniform(0.85, 1.15)
            us += [x + 0.004, x + span * lean, min(0.9, x + span)]; vs += [0.62, hi, 0.62]
            x += span + rr.uniform(0.0, 0.05); i += 1
        us.append(1.0); vs.append(0.6)
        o = np.argsort(us); u_, v_ = np.array(us)[o], np.array(vs)[o]
        return lambda u: np.interp(u, u_, v_)
    j1, j2 = teeth(310 + v, 3), teeth(320 + v, 2)
    base = lambda u: H * 0.15 * crescent_w(u, 0.42, 0.75)
    up = lambda u: base(u) * j1(u)
    dn = lambda u: base(u) * j2(u)
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        head = [0.62, 1.0][f] if f < 2 else 1.0
        cov, u, ac = _sides(cv, path, up, dn)
        cov = cov * (u <= head)
        if f == 0: cov = cov * smooth(0.0, 0.5, (head - u) / 0.15 - np.abs(ac))
        A = np.abs(ac)
        heat = 1 - smooth(0.05, 0.35, p) + 0.35 * (f in (3, 5)) * (1 - smooth(0.4, 0.6, p))
        col = bands(A, [CORE, HOT, CRIM, DEEP, CHAR], [0.05 + 0.15 * heat, 0.15 + 0.12 * heat, 0.45, 0.82])
        # the crust: black char creeping in from both lips, red-cracked, with a bright blood-red front
        crust = smooth(0.38, 0.8, p) * 0.95
        nz = noise(cv.xx * 0.35, cv.yy * 0.7, 40 + v)
        front = 1 - crust + 0.12 * (nz - 0.5)
        if crust > 0:
            crk = (np.abs(noise(cv.xx * 0.22, cv.yy * 0.5, 7 + v) - 0.5) < 0.035)
            cc = np.where(crk[..., None], np.asarray(DEEP, float), np.asarray(CRUST, float))
            col = np.where((A > front)[..., None], cc, col)
            col = np.where(((A > front - 0.08) & (A <= front))[..., None], np.asarray(EMB, float), col)
        # then the scab breaks up and crumbles
        b = smooth(0.74, 1.0, p) * 0.98
        F = 0.55 * (1 - A) + 0.45 * fbm(cv.xx * 0.16, cv.yy * 0.3, 41 + v)
        keep = smooth(b, b + 0.03, F) if b > 0 else 1.0
        cv.over(cov * keep, col)
        cv.outline(CHAR, 0.7, thresh=0.3, alpha=0.95)
        cv.glow(CRIM, 1.3, 0.35 * (1 - smooth(0.3, 0.8, p)))
        cv.fade(_end(p, 0.94))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- ④ 화엽검 Petal Storm
def _petal_win(cv, x, y, ang, l, w, flip, box):
    """Petal shape on a window box=(y0,y1,x0,x1) -> (cover, t 0..1, b -1..1), all window-sized."""
    y0, y1, x0, x1 = box; S = cv.S
    X, Y = cv.xx[y0:y1, x0:x1] - x, cv.yy[y0:y1, x0:x1] - y
    c, s = math.cos(ang), math.sin(ang)
    fl = max(abs(flip), 0.18)
    a = X * c + Y * s; b = (-X * s + Y * c) / fl
    t = a / l + 0.5
    hw = w * 0.5 * np.sin(np.pi * np.clip(t, 0, 1) ** 1.9) ** 0.55 * (t > 0) * (t < 1)
    hw = hw * (t < 0.8 + 1.5 * np.abs(b) / w)       # the notch
    k = np.clip((hw - np.abs(b)) * S * fl / 0.6 + 0.5, 0, 1) * (hw > 0.05)
    return k, np.clip(t, 0, 1), np.clip(b / np.maximum(hw, 1e-3), -1, 1)


def _petal_box(cv, x, y, l, w):
    r = l * 0.6 + w; S = cv.S
    return (max(0, int((y - r) * S)), min(cv.a.shape[0], int((y + r) * S) + 1),
            max(0, int((x - r) * S)), min(cv.a.shape[1], int((x + r) * S) + 1))


def _petal(cv, x, y, ang, l, w, flip=1.0):
    """A cherry petal: a teardrop from a fine root (back) to a broad, deeply notched tip (front)
    -> full-canvas (cover, t along 0..1, b across -1..1)."""
    box = _petal_box(cv, x, y, l, w); y0, y1, x0, x1 = box
    cov = np.zeros(cv.a.shape); tt = np.zeros(cv.a.shape); bb = np.zeros(cv.a.shape)
    if y1 <= y0 or x1 <= x0: return cov, tt, bb
    k, t, b = _petal_win(cv, x, y, ang, l, w, flip, box)
    cov[y0:y1, x0:x1] = k; tt[y0:y1, x0:x1] = t; bb[y0:y1, x0:x1] = b
    return cov, tt, bb


def _over_win(cv, box, al, col):
    """cv.over restricted to a window (same maths as Canvas.over)."""
    y0, y1, x0, x1 = box
    al = np.clip(al, 0, 1); A0 = cv.a[y0:y1, x0:x1]
    col = np.broadcast_to(np.asarray(col, float), al.shape + (3,))
    na = al + A0 * (1 - al)
    wt = np.where(na > 1e-6, al / np.maximum(na, 1e-6), 0)[..., None]
    cv.rgb[y0:y1, x0:x1] = cv.rgb[y0:y1, x0:x1] * (1 - wt) + col * wt; cv.a[y0:y1, x0:x1] = na


ROSE, PINK, BLUSH, PWHITE, PRIM = hexc("e0628a"), hexc("ffa6c2"), hexc("ffd6e3"), hexc("fffafc"), hexc("8a2a4c")

def _paint_petal(cv, x, y, ang, l, w, alpha=1.0, flip=1.0):
    box = _petal_box(cv, x, y, l, w)
    if box[1] <= box[0] or box[3] <= box[2]: return
    cov, t, b = _petal_win(cv, x, y, ang, l, w, flip, box)
    if not cov.any(): return
    _over_win(cv, box, cov * alpha, PRIM)
    inner, t2, b2 = _petal_win(cv, x + math.cos(ang) * l * 0.03, y + math.sin(ang) * l * 0.03, ang, l * 0.86, w * 0.72, flip, box)
    col = mix(mix(ROSE, PINK, smooth(0.0, 0.35, t2)), mix(BLUSH, PWHITE, smooth(0.3, -0.8, b2 * np.sign(flip))), smooth(0.3, 0.8, t2))
    col = mix(col, ROSE, 0.5 * smooth(0.12, 0.0, np.abs(b2)) * smooth(0.6, 0.1, t2))
    _over_win(cv, box, inner * alpha, col)


def petal(q):
    """A swarm of blossom (꽃잎 무리): the cut is a streaming ribbon of overlapping cherry petals, each notched and
    turned its own way, thick in the middle and thinning to single petals at both ends, with one thin bright cutting
    edge of light along its leading side only. The petals flutter and slide along the stream as it hangs; then the
    whole swarm blooms open at once - every petal bursts outward, whirls and scatters."""
    W, H, v = q["W"], q["H"], q["v"]
    r_ = random.Random(410 + v)
    sg = 1 if v == 0 else -1
    yf = lambda u: H * 0.54 - H * 0.08 * math.sin(math.pi * u) + sg * H * 0.05 * math.sin(2 * math.pi * u)
    path = curve(lambda u: (W * 0.03 + u * W * 0.94, yf(u)), 40)
    def at(u):
        x, y = W * 0.03 + u * W * 0.94, yf(u); x2, y2 = W * 0.03 + (u + 0.01) * W * 0.94, yf(u + 0.01)
        return x, y, math.atan2(y2 - y, x2 - x)
    band = lambda u: H * 0.14 * float(taper(np.array(u), 0.3, 0.7, 0.9, 1.1))
    P = []
    n = 30
    for k in range(n):
        u = float(np.clip((k + r_.random()) / n, 0.02, 0.98))
        tw = float(taper(np.array(u), 0.3, 0.7, 0.9, 1.1))
        if r_.random() > 0.55 + 0.45 * tw: continue
        size = 5.4 + 6.2 * tw * r_.uniform(0.8, 1.15)
        ang = math.pi + r_.uniform(-1.3, 1.3) + (r_.random() < 0.25) * math.pi * 0.9    # mostly streaming back, some any way
        bx, by = r_.uniform(-1, 1), 0
        P.append(dict(u=u, ac=r_.uniform(-0.85, 0.55), l=size * 1.3, w=size, ang=ang, ph=r_.uniform(0, 6.28),
                      fl=r_.uniform(0.55, 1.0) * r_.choice((1, -1)), z=r_.random(),
                      bdx=r_.uniform(-1, 1), bdy=r_.uniform(-1, 1), spin=r_.uniform(3, 7) * r_.choice((1, -1))))
    P.sort(key=lambda d: d["z"])
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        head = [0.5, 0.85, 1.0][f] if f < 3 else 1.0
        bloom = smooth(0.58, 0.95, p)                  # the whole swarm bursts at once
        # the cutting edge: a thin bright line along the leading (upper) side of the stream, gone as it blooms
        # the stream's body: a translucent blush ribbon the petals ride in
        for d in P:
            if d["u"] > head + 0.02: continue
            gx, gy, ta = at(min(0.99, d["u"] + 0.015 * math.sin(f * 0.9 + d["ph"])))
            o = d["ac"] * band(d["u"])
            x = gx - math.sin(ta) * o; y = gy + math.cos(ta) * o
            # flutter while it hangs
            x += 0.7 * math.sin(f * 1.8 + d["ph"]) - 2.0 * p; y += 0.5 * math.cos(f * 1.4 + d["ph"])
            ang = ta + d["ang"] + 0.22 * math.sin(f * 1.6 + d["ph"])
            flip = d["fl"] * (0.8 + 0.2 * math.sin(f * 2.1 + d["ph"]))
            # the bloom: thrown outward from the stream, whirling
            if bloom > 0:
                R_ = H * 0.42 * ease_out(bloom)
                x += d["bdx"] * R_ * 1.4 + 3.5 * math.sin(bloom * 6 + d["ph"]) * bloom
                y += (d["bdy"] * 0.8 - 0.35) * R_ + 3.5 * math.cos(bloom * 6 + d["ph"]) * bloom
                ang += d["spin"] * bloom; flip = math.cos(d["spin"] * bloom * 1.3 + d["ph"])
            grow = ease_out(np.clip((head - d["u"]) / 0.3 + 0.08, 0, 1))
            sz = grow * (1 - 0.3 * bloom); al = 1 - smooth(0.55, 1.0, bloom)
            if sz < 0.05 or al < 0.02: continue
            _paint_petal(cv, x, y, ang, d["l"] * sz, d["w"] * sz, al, flip)
        if bloom < 0.6:
            ep = [(x, y - band((x - W * 0.03) / (W * 0.94)) * 0.8 - 0.2) for x, y in path]
            c, u, ac = stroke(cv, ep, lambda t: 0.9 * taper(t, 0.25, 0.75, 1.2, 1.2), 0, head)
            if head < 1: c = c * smooth(0, 1.0, (head - u) / 0.15)
            cv.over(c * (1 - smooth(0.0, 0.6, bloom)), PWHITE)
            edge = c
        cv.glow(BLUSH, 1.8, 0.4 * (1 - 0.6 * p))
        cv.fade(_end(p, 0.95))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- ⑤ 공허검 Void Edge
def void(q):
    """Space torn open: a long faceted tear, its lips broken into straight glassy facets, black inside with violet
    nebula at the lips and cold star specks deep in it; a violet rim with a white hairline edge, cracks running out of
    its corners into the air, splinters of space drawn into it. It ends by folding shut: the lips close to a seam,
    the seam pinches to one point, a violet glint, gone."""
    W, H, v = q["W"], q["H"], q["v"]
    BLK, NEB, VIO, LIL, EDGE, DARK = hexc("040109"), hexc("3b0f74"), hexc("9a4cff"), hexc("d9b8ff"), hexc("fbf4ff"), hexc("170628")
    r_ = random.Random(520 + v)
    n = 15
    xs = np.linspace(-1, 1, n)
    hu = [0] + [(r_.uniform(0.85, 1.2) if i % 2 else r_.uniform(0.45, 0.7)) * (1 - x * x) ** 1.1 for i, x in enumerate(xs[1:-1])] + [0]
    hd = [0] + [(r_.uniform(0.45, 0.7) if i % 2 else r_.uniform(0.8, 1.1)) * (1 - x * x) ** 1.1 for i, x in enumerate(xs[1:-1])] + [0]
    xu = [x + (r_.uniform(-0.06, 0.06) if 0 < i < n - 1 else 0) for i, x in enumerate(xs)]
    xd = [x + (r_.uniform(-0.06, 0.06) if 0 < i < n - 1 else 0) for i, x in enumerate(xs)]
    cx, cy = W * 0.5, H * 0.52; HL, HH = W * 0.48, H * 0.33
    tilt = -0.06
    cracks = []
    for i in range(1, n - 1):
        for sd, hh, xv in ((-1, hu, xu), (1, hd, xd)):
            if r_.random() < 0.3 and hh[i] > 0.6:
                pts = [(xv[i], sd * hh[i])]; ang = math.atan2(sd * 1.0, r_.uniform(-0.6, 0.6))
                for j in range(2):
                    ang += r_.uniform(-0.5, 0.5); L = r_.uniform(3, 5.5) / (1 + j * 0.5)
                    pts.append((pts[-1][0] + math.cos(ang) * L / HL, pts[-1][1] + math.sin(ang) * L / HH))
                cracks.append(pts)
    shards = [(r_.uniform(-0.85, 0.85), r_.choice((-1, 1)) * r_.uniform(1.3, 2.2), r_.uniform(0.6, 1.3), r_.uniform(0, 6.28)) for _ in range(16)]
    stars = [(r_.uniform(-0.8, 0.8), r_.uniform(-0.6, 0.6), r_.uniform(0.25, 0.6)) for _ in range(30)]
    def P(x, y, lf, of):
        X, Y = x * HL * lf, y * HH * of
        return cx + X * math.cos(tilt) - Y * math.sin(tilt), cy + X * math.sin(tilt) + Y * math.cos(tilt)
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        zipk = smooth(0.6, 0.9, p)                 # the lips zip shut from both ends toward the centre
        fold = smooth(0.84, 0.95, p)
        lf = [0.55, 0.9, 1.0][f] if f < 3 else 1.0
        of = ([0.25, 0.75, 1.05][f] if f < 3 else 1.0 + 0.04 * math.sin(f * 1.3)) * (1 - fold) ** 1.4
        zf = lambda x: float(np.clip(((1.2 - zipk * 1.3) - abs(x)) / 0.3, 0, 1)) ** 0.7
        if of > 0.02 and zipk < 0.98:
            poly = [P(x, -h * zf(x), lf, of) for x, h in zip(xu, hu)] + [P(x, h * zf(x), lf, of) for x, h in zip(xd[::-1], hd[::-1])]
            cov = polygon(cv, poly)
            e = blur(cov, 2.4 * cv.S)
            neb = fbm(cv.xx * 0.09 + f * 0.25, cv.yy * 0.2, 61 + v)
            col = mix(BLK, NEB, np.clip(smooth(0.97, 0.7, e) * 0.9 * (0.5 + neb) + (neb - 0.5) * 0.8 * smooth(1.0, 0.8, e), 0, 1))
            col = mix(col, VIO, smooth(0.78, 0.68, e) * 0.6)
            col = np.where((e < 0.66)[..., None], np.asarray(VIO, float), col)
            col = np.where((e < 0.56)[..., None], np.asarray(LIL, float), col)
            col = np.where((e < 0.51)[..., None], np.asarray(EDGE, float), col)
            cv.over(cov, col)
            for (sx, sy, s) in stars:
                X, Y = P(sx * 0.9, sy, lf, of * 0.8)
                tw = 0.5 + 0.5 * math.sin(f * 2.1 + sx * 20)
                cv.over(disc(cv, X, Y, s * (0.6 + 0.5 * tw)) * cov * (e > 0.7), (235, 225, 255))
        # cracks out of its corners into space
        cg = ease_out(min(1, (f + 0.5) / 3)) * (1 - smooth(0.6, 0.8, p))
        if cg > 0.02:
            for pts in cracks:
                Pp = [P(x, y, lf, max(of, 0.05)) for x, y in pts]
                for j in range(len(Pp) - 1):
                    t0 = j / (len(Pp) - 1)
                    if t0 > cg: break
                    a, b = Pp[j], Pp[j + 1]
                    tt = min(1, (cg - t0) * (len(Pp) - 1)); b = (a[0] + (b[0] - a[0]) * tt, a[1] + (b[1] - a[1]) * tt)
                    t1 = (j + 1) / (len(Pp) - 1)
                    cv.over(_seg(cv, a, b, 0.8 * (1 - t0), 0.8 * (1 - t1)), VIO)
        # (the splinters drawn in are the void 'shard' pieces)
        cv.outline(DARK, 0.5, alpha=0.8)
        if zipk > 0:    # the shut seam: a thin violet line where the lips have met, ending as one thin white glint
            L0 = 0.97 * (1 - 0.55 * smooth(0.82, 1.0, p))
            sc = _seg(cv, P(-L0, 0, lf, 1), P(L0, 0, lf, 1), 0.55 * (1 - 0.4 * smooth(0.85, 1.0, p)), 0.55 * (1 - 0.4 * smooth(0.85, 1.0, p)))
            seam = _seg(cv, P(-L0, 0, lf, 1), P(0, 0, lf, 1), 0.0, 0.6) + _seg(cv, P(0, 0, lf, 1), P(L0, 0, lf, 1), 0.6, 0.0)
            ak = smooth(0.0, 0.3, zipk) * (1 - smooth(0.93, 1.0, p))
            cv.under(np.clip(seam, 0, 1) * ak, mix(LIL, EDGE, smooth(0.7, 0.9, p)))   # (behind the still-open part)
            cv.glow(VIO, 1.6, 0.6 * ak * smooth(0.7, 0.85, p))
        cv.glow(VIO, 2.6, 0.6 * (1 - fold))
        cv.fade(_end(p, 0.95))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- ⑥ 염제검 Flame Sovereign
def flame(q):
    """A blade of fire running along the ground: a low, sharp sweep of white-hot fire whose leading end rises to a
    point, crowned with swept-back tongues of flame that grow taller toward the front; flat hard bands of white,
    yellow, orange and red, a soot-dark rim. The tongues lick and flicker as it runs; it ends by burning down - the
    tongues sink into the sweep, the sweep gutters from its tail, embers rise from it."""
    W, H, v = q["W"], q["H"], q["v"]
    SOOT, RED, ORG, AMB, YEL, WHT = hexc("2b0b03"), hexc("b5220d"), hexc("ff6412"), hexc("ffab1f"), hexc("ffe46b"), hexc("fffbe6")
    r_ = random.Random(630 + v)
    by = lambda u: H * 0.86 - H * 0.2 * u ** 2.6
    base = curve(lambda u: (W * 0.02 + u * W * 0.96, by(u)), 40)
    T = []
    for k in range(10):
        u = 0.08 + 0.84 * (k + r_.uniform(-0.25, 0.25)) / 9
        env = math.sin(math.pi * min(1, u ** 1.4 / 0.62 ** 1.4 * 0.5)) if u < 0.62 else 1 - 0.45 * ((u - 0.62) / 0.38) ** 1.5
        T.append((u, H * 0.66 * env * r_.uniform(0.75, 1.05), r_.uniform(-0.3, -0.18), r_.uniform(0, 6.28)))
    embers = [(r_.uniform(0.05, 0.95), r_.uniform(0.5, 1.2), r_.uniform(-0.2, 0.2), r_.uniform(0.35, 0.8)) for _ in range(30)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        head = [0.5, 0.85, 1.0][f] if f < 3 else 1.0
        down = smooth(0.5, 0.88, p)                 # the burn-down
        tail = smooth(0.6, 0.98, p) * 1.1           # the sweep gutters from its tail
        bw = lambda u: H * 0.07 * crescent_w(u, 0.66, 0.65) * (1 - 0.45 * down)
        cov, u, ac = stroke(cv, base, bw, 0, head)
        if f < 2: cov = cov * smooth(0, 0.5, (head - u) / 0.1 - np.abs(ac))
        cov = cov * smooth(tail - 0.02, tail + 0.1, u)
        heat = (1 - np.abs(ac)) * 0.95 * (cov > 0)
        # the wall of fire on the sweep, out of which the tongues rise
        env = lambda u: H * 0.2 * np.sin(np.pi * np.clip(u, 0, 1) ** 1.25) ** 0.9 * (1 - 0.9 * down)
        wl, wu, wa = _sides(cv, base, lambda u: env(u) * (0.8 + 0.3 * noise(u * 14 + f * 0.9, 0.5, 3 + v)), lambda u: env(u) * 0.12)
        wl = wl * (wu <= head) * smooth(tail - 0.02, tail + 0.1, wu)
        if f < 2: wl = wl * smooth(0, 0.3, (head - wu) / 0.25 - np.abs(wa))
        heat = np.where(wl > 0.02, np.maximum(heat, (1 - np.abs(wa)) * 0.9 * (wa > 0) + (wa <= 0) * (1 - np.abs(wa)) ** 1.3 * 0.85), heat)
        cov = np.maximum(cov, wl)
        for (uk, h, lean, ph) in T:
            if uk > head: continue
            rise = ease_out(np.clip((head - uk) / 0.35, 0, 1))
            hk = h * rise * (1 + 0.18 * math.sin(f * 2.3 + ph)) * (1 - 0.95 * down) * (uk > tail - 0.05)
            if hk < 1: continue
            bx, byy = W * 0.02 + uk * W * 0.96, by(uk) - (hk * 0.22 + 1.4) * 0.55
            lk = lean * hk * (1 + 0.15 * math.sin(f * 1.7 + ph * 2))
            wob = 2.0 * math.sin(f * 2.9 + ph)
            pts = curve(lambda t: (bx - lk * t ** 1.6 + wob * math.sin(math.pi * t), byy - hk * t), 14)
            wb = hk * 0.22 + 1.4
            c2, t2, a2 = stroke(cv, pts, lambda t: wb * (1 - t) ** 0.9 * (0.75 + 0.25 * np.sin(np.pi * np.clip(t * 1.6, 0, 1))))
            hh = (1 - np.abs(a2)) * (1 - t2 ** 0.75) * 0.95
            heat = np.where(c2 > 0.02, np.maximum(heat, hh), heat)
            cov = np.maximum(cov, c2)
        heat = heat - 0.3 * down
        col = bands(heat, [RED, ORG, AMB, YEL, WHT], [0.12, 0.27, 0.46, 0.7])
        cv.over(cov, col)
        cv.outline(SOOT, 0.75, alpha=0.9)
        for (uk, sp, dr, s) in embers:            # embers riding the heat up
            t = (p * sp * 1.6 + uk * 0.7) % 1.0
            if uk > head or (uk < tail and p < 0.6): continue
            x = W * 0.02 + uk * W * 0.96 - t * 10 + dr * 20; y = by(uk) - t * H * 0.8 * (0.6 + 0.6 * sp)
            k = (1 - t) * (0.4 + 0.6 * down)
            if k < 0.08: continue
            cv.over(disc(cv, x, y, s * k + 0.15), YEL if t < 0.5 else ORG)
        cv.glow(ORG, 2.4, 0.6 * (1 - 0.6 * down))
        cv.fade(_end(p, 0.93))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- ⑦ 성휘검 Radiant Oath
GOLD_D, GOLD, GOLD_L, GLT, GWHITE = hexc("6e4200"), hexc("e8a21c"), hexc("ffcf4a"), hexc("fff0b5"), (255, 255, 252)


def _lozenge(cv, a, b, wmax, peak=0.45, lo=0.0, hi=1.0, flash=0.0, thin=1.0, dissolve=0.0, seed=0, bar=0.0, cvx=1.1, dfreq=0.5, bow=0.0):
    """A faceted blade of light from a to b: a sharp lozenge (straight-tapered both ways), the upper facet light, the
    lower facet gold, a white ridge down its middle - and engraved into it, like a consecrated blade, a fine inset line
    along both facets and a chain of small diamonds down the ridge. Returns its cover."""
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    wf = lambda u: np.minimum(np.clip(u / peak, 0, 1), np.clip((1 - u) / (1 - peak), 0, 1)) ** cvx
    if bar > 0: wf = lambda u: np.minimum(np.clip(u / bar, 0, 1), np.clip((1 - u) / bar, 0, 1)) ** 0.9   # (a bar with pointed ends)
    wid = lambda u: wmax * thin * wf(u)
    if bow:      # a shallow crescent: the line bows out to one side (+bow: to the left of a->b, i.e. up for a left-to-right cut)
        nx_, ny_ = (a[1] - b[1]) / L, (b[0] - a[0]) / L
        line = [(a[0] + (b[0] - a[0]) * t - nx_ * bow * math.sin(math.pi * t), a[1] + (b[1] - a[1]) * t - ny_ * bow * math.sin(math.pi * t)) for t in np.linspace(0, 1, 24)]
    else: line = [a, b]
    cov, u, ac = stroke(cv, line, wid, lo, hi)
    if hi < 1: cov = cov * smooth(0, 0.4, (hi - u) / 0.12 - np.abs(ac))
    if dissolve > 0: cov = cov * smooth(dissolve, dissolve + 0.08, noise(cv.xx * dfreq, cv.yy * dfreq, 91 + seed) * 0.8 + 0.2 * (1 - np.abs(ac)))
    A = np.abs(ac)
    up = bands(A, [GWHITE, GLT, GLT, GOLD_L], [0.18, 0.5, 0.8])
    dn = bands(A, [GWHITE, GOLD_L, GOLD, GOLD], [0.18, 0.45, 0.8])
    col = np.where((ac < 0)[..., None], up, dn)
    hw = np.maximum(wid(u), 1e-3)
    eng = np.zeros(cov.shape); glo = np.zeros(cov.shape)
    if thin > 0.5 and wmax * thin > 2.0:
        rl = max(4.5, wmax * 0.9) / L                                  # rune half-length (in u)
        runes = [0.24, 0.37, 0.63, 0.76] if bar == 0 else [0.3, 0.7]
        inr = np.zeros(cov.shape, bool)
        for r0 in runes:                                               # 3-4 large engraved rune diamonds on the ridge
            if wf(np.array(r0)) < 0.4: continue
            dm = np.abs(u - r0) / rl + A / 0.55
            eng = np.maximum(eng, ((dm > 0.72) & (dm < 1.0)).astype(float))
            glo = np.maximum(glo, (dm < 0.5).astype(float))
            inr |= dm < 1.0
        # one engraved groove down the centre line, broken by the runes
        eng = np.maximum(eng, ((A * hw < 0.34) & (wf(u) > 0.18) & ~inr).astype(float))
    col = mix(col, GOLD_D, eng * 0.85 * (1 - flash)); col = mix(col, GWHITE, glo * 0.9)
    cv.over(cov, mix(col, GWHITE, flash))
    return cov


def _halo(cv, x, y, s, rot=0.0):
    """A small holy halo where the blade burns brightest: a white sun, a thin gold ring, eight short even rays."""
    if s <= 0.02: return
    for i in range(8):
        a_ = rot + i * math.pi / 4; r0, r1 = 4.2 * s, (6.8 if i % 2 == 0 else 5.8) * s
        cv.over(_seg(cv, (x + math.cos(a_) * r0, y + math.sin(a_) * r0), (x + math.cos(a_) * r1, y + math.sin(a_) * r1), 0.55 * s + 0.15, 0.05), GOLD_L)
    ring = np.clip((0.4 * s + 0.15 - np.abs(np.hypot(cv.xx - x, cv.yy - y) - 3.3 * s)) * cv.S / 0.6 + 0.5, 0, 1)
    cv.over(ring, GOLD_L)
    cv.over(disc(cv, x, y, 2.2 * s), GWHITE)


def radiant(q):
    """A consecrated blade of gold light: a long straight faceted lozenge, sharp at both points, a white ridge with a
    chain of engraved diamonds down it and an engraved line along each facet; a small holy halo burns where it is
    widest. It is struck white-hot, settles to gold, then flares white and dissolves into motes of light."""
    W, H, v = q["W"], q["H"], q["v"]
    r_ = random.Random(740 + v)
    a, b = (W * 0.02, H * 0.6), (W * 0.98, H * 0.42)
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    motes = [(r_.uniform(0.1, 0.9), r_.uniform(-0.6, 0.6), r_.uniform(0.5, 1.1), r_.uniform(0.6, 1.2)) for _ in range(26)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        head = [0.6, 1.0][f] if f < 2 else 1.0
        fl = [0.6, 1.0, 0.5, 0.2][f] if f < 4 else 0.0
        flare = smooth(0.3, 0.72, p) ** 1.4 * (1 - smooth(0.8, 0.94, p))
        dis = smooth(0.72, 0.95, p) * 1.05
        P = lambda u, o: (a[0] + dx * u + nx * o, a[1] + dy * u + ny * o)
        _lozenge(cv, a, b, H * 0.19, 0.5, 0, head, max(fl, flare), 1 + 0.12 * flare, dis, v)
        sx, sy = P(0.5, 0)
        st = [0.5, 1.0, 0.8, 0.74, 0.76, 0.8, 0.87, 0.96, 1.08, 0.55, 0.15, 0][f]
        _halo(cv, sx, sy, st * 1.0, 0.1 * f)
        if dis > 0:                    # it dissolves into motes of light that lift
            for (uk, o, s, sp) in motes:
                t = min(1, dis * 1.3 - (abs(uk - 0.5)) * 0.3)
                if t <= 0: continue
                X, Y = P(uk, o * H * 0.1)
                Y -= t * H * 0.35 * sp; X -= t * 3
                k = 1 - smooth(0.55, 1.0, t)
                cv.over(disc(cv, X, Y, (0.55 + 0.5 * s) * k), GLT if s > 0.8 else GWHITE)
        cv.outline(GOLD_D, 0.6, thresh=0.3, alpha=0.85 * (1 - flare))
        cv.glow(GOLD_L, 2.6, 0.55 + 0.3 * fl + 0.5 * flare)
        cv.fade(_end(p, 0.9))
        out.append(cv.frame())
    return out


def _spark(cv, x, y, s, col=None):
    """A tiny 4-point glint of light."""
    if s <= 0.05: return
    for (dx, dy, l) in ((0, -1, 2.6), (0, 1, 2.6), (1, 0, 1.7), (-1, 0, 1.7)):
        cv.over(_seg(cv, (x, y), (x + dx * l * s, y + dy * l * s), 0.5 * s + 0.1, 0.02), col or GOLD_L)
    cv.over(disc(cv, x, y, 0.55 * s + 0.1), GWHITE)


def radiant_cross(q):
    """The finisher, a true double cut: two separate slashes of consecrated gold light - radiant's needle-ended
    lens - the first drawn along the cut, the second, ~20% shorter, slashing obliquely (~65 deg) through it a moment
    later. Where they meet, a short white flash and a sun-glint for two frames. They hold, cooling from white to
    gold, then each sparkles out along its own line, a few frames apart."""
    W, H, v = q["W"], q["H"], q["v"]
    r_ = random.Random(760 + v)
    # the two slashes cross off-centre (A at 60% of its length, B at 42% of its own), so it reads as two cuts, not a star
    aA, aB = math.radians(-7), math.radians(58)          # 65 deg apart
    LA, LB = W * 0.92, W * 0.92 * 0.79                   # B ~21% shorter
    dA, dB = (math.cos(aA), math.sin(aA)), (math.cos(aB), math.sin(aB))
    A0 = (-dA[0] * LA * 0.6, -dA[1] * LA * 0.6); A1 = (dA[0] * LA * 0.4, dA[1] * LA * 0.4)
    B0 = (-dB[0] * LB * 0.42, -dB[1] * LB * 0.42); B1 = (dB[0] * LB * 0.58, dB[1] * LB * 0.58)
    xs_ = [A0[0], A1[0], B0[0], B1[0]]; ys_ = [A0[1], A1[1], B0[1], B1[1]]
    ox, oy = W / 2 - (min(xs_) + max(xs_)) / 2, H / 2 - (min(ys_) + max(ys_)) / 2
    A0, A1, B0, B1 = [(x + ox, y + oy) for x, y in (A0, A1, B0, B1)]
    cx, cy = ox, oy                                      # the crossing
    jit = [(r_.uniform(-1, 1), r_.uniform(0, 1)) for _ in range(10)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        hA = [0.4, 0.75, 1.0][f] if f < 3 else 1.0
        hB = [0, 0, 0, 0.3, 0.62, 1.0][f] if f < 6 else 1.0
        flA = [1.0, 0.85, 0.7, 0.5, 0.36, 0.24, 0.12][f] if f < 7 else 0.0
        flB = [0, 0, 0, 1.0, 0.85, 0.62, 0.42, 0.26, 0.12][f] if f < 9 else 0.0
        loA = smooth(0.55, 0.82, p) * 1.02                # A sparkles out first, along its own line
        loB = smooth(0.68, 0.94, p) * 1.02                # then B
        for (a, b, wm, hi, fl, lo, sd, bw) in ((A0, A1, H * 0.05, hA, flA, loA, v, H * 0.09), (B0, B1, H * 0.045, hB, flB, loB, v + 5, -H * 0.07)):
            if hi <= 0 or lo >= 0.97: continue
            a2 = (a[0] + (b[0] - a[0]) * lo, a[1] + (b[1] - a[1]) * lo)     # it goes out by retracting to a needle at its tip
            _lozenge(cv, a2, b, wm * (1 - 0.6 * lo), 0.5, 0, hi, fl, 1.0, 0.0, sd, cvx=1.25, bow=bw * (1 - lo))
        cv.outline(GOLD_D, 0.6, thresh=0.3, alpha=0.85)
        # contact: a short white flash and a sun-glint where the second slash crosses the first (2 frames)
        ck = {4: 1.0, 5: 0.55}.get(f, 0.0)
        if ck:
            cv.over(disc(cv, cx, cy, 3.2 * ck) * 0.9, GWHITE)
            _spark(cv, cx, cy, 2.4 * ck, GOLD_L)
            cv.glow(GWHITE, 2.4, 0.8 * ck)
        # the sparkle fronts running down each line as it goes out
        for (a, b, lo, ph) in ((A0, A1, loA, 0), (B0, B1, loB, 1)):
            if 0.02 < lo < 1.0:
                for i, (o, d) in enumerate(jit[:6]):
                    u_ = lo - d * 0.12
                    if u_ < 0: continue
                    x = a[0] + (b[0] - a[0]) * u_ + o * 2.0; y = a[1] + (b[1] - a[1]) * u_ + o * 1.6 * (1 - ph)
                    _spark(cv, x, y, (0.7 + 0.5 * ((i + f) % 2)) * (1 - d * 0.8), GLT)
        cv.glow(GOLD_L, 2.4, 0.5 + 0.3 * max(flA, flB))
        cv.fade(_end(p, 0.94))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- ⑧ 흑룡검 Black Dragon
_HEAD = [(0, -6.5), (7, -8.5), (1, -14.5), (-13, -23.5), (6, -12.5), (10, -10.5), (2, -16), (-6, -19.5), (12, -10.2), (16, -11.5),
         (21, -9), (29, -6.2), (36, -4.4), (37.5, -2.2), (35.5, -0.6), (33.8, -0.6), (33.2, 2.4), (32.2, -0.6), (25, -0.4),
         (17, 2.6), (26, 5.0), (29, 5.4), (29.6, 3.0), (30.6, 5.6), (33, 6.4), (31.5, 8.4), (26, 10.2), (15, 10.2), (7, 8.4), (0, 6.5)]


def blackdragon(q):
    """A black crescent slash with the dragon living inside it: a jet crescent blade, needle-ended, its outer curve a
    violet cutting edge; the body is laid with overlapping black scale plates and its inner (back) curve carries a
    row of small dorsal spines that shrink toward both tips; the leading tip hooks into a bone fang-barb with one violet
    eye-glint behind it. As it opens, a dragon's head flickers over the tip for two frames as an after-image. It ends
    by crumbling to violet-edged scales from the tail forward; the violet eye-glint is the last thing to go."""
    W, H, v = q["W"], q["H"], q["v"]
    JET, STEEL, SHEEN, BLOOD, RED, EYE, FANG = hexc("0a0614"), hexc("2a1e48"), hexc("7a62b0"), hexc("3c1670"), hexc("8046c0"), hexc("c49af0"), hexc("efe6d4")
    r_ = random.Random(850 + v)
    sag = H * (0.34 if v == 0 else 0.3)
    Pf = lambda u: (W * 0.03 + u * W * 0.9, H * 0.7 - sag * math.sin(math.pi * u) ** 0.9 - H * 0.04 * u)
    path = [Pf(u) for u in np.linspace(0, 1, 48)]
    hw = lambda u: H * 0.16 * crescent_w(u, 0.55, 0.8)
    def frame_at(u):
        x, y = Pf(u); x2, y2 = Pf(min(1, u + 0.01)); x1, y1 = Pf(max(0, u - 0.01))
        tx, ty = x2 - x1, y2 - y1; n = math.hypot(tx, ty) + 1e-9; tx, ty = tx / n, ty / n
        return x, y, tx, ty, -ty, tx            # point, tangent, inner (down/back) normal
    PB = [0.0, 0.07, 0.16, 0.27, 0.4, 0.55, 0.72, 1.01]             # 7 plates, longer toward the head
    spines = [0.3, 0.45, 0.58, 0.69, 0.78, 0.86]
    flakes = [(r_.uniform(0, 1.15), r_.uniform(-1, 1), r_.uniform(0.7, 1.4), r_.uniform(0, 6.28)) for _ in range(48)]
    Ls = W * 0.95
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        head = [0.45, 0.8, 1.0][f] if f < 3 else 1.0
        e = smooth(0.42, 0.96, p) * 1.2                 # it crumbles from the tail
        brk = fbm(cv.xx * 0.25, cv.yy * 0.25, 90 + v); rag = noise(cv.xx * 1.3, cv.yy * 1.3, 95 + v)
        edge_x = cv.xx / W + 0.1 * (brk - 0.5) + 0.08 * (rag - 0.5)
        keep = smooth(e - 0.006, e + 0.012, edge_x)
        front = (edge_x > e - 0.004) & (edge_x < e + 0.03) & (e > 0.02)
        cov, u, ac = stroke(cv, path, lambda t: hw(t), 0, head)
        if head < 1: cov = cov * smooth(0, 0.35, (head - u) / 0.1 - np.abs(ac))
        # seven large overlapping armour plates, growing toward the head; each laps back over the one behind it
        bnd = np.zeros(cov.shape); tloc = np.zeros(cov.shape)
        curv = 0.045 * (1 - ac ** 2)                       # plate edges bow toward the head
        uu = u - curv
        for k in range(len(PB) - 1):
            a_, b_ = PB[k], PB[k + 1]
            m = (uu >= a_) & (uu < b_)
            tloc = np.where(m, (uu - a_) / (b_ - a_), tloc)
        col = mix(JET, STEEL, 0.12 + 0.55 * tloc ** 1.6)                    # each plate brightens to its front edge
        col = mix(col, SHEEN, 0.35 * smooth(0.82, 0.97, tloc) * (np.abs(ac) < 0.55))
        col = np.where(((tloc < 0.07) & (u > PB[1] - 0.02))[..., None], mix(col, RED, 0.55), col)   # faint red rim at each lap
        # the violet cutting edge along the outer curve
        col = np.where((ac < -0.62)[..., None], mix(BLOOD, RED, smooth(-0.62, -0.8, ac)), col)
        col = np.where((ac < -0.86)[..., None], mix(RED, np.asarray((255, 196, 190), float), smooth(-0.86, -0.97, ac) * 0.8), col)
        col = np.where(front[..., None], mix(RED, BLOOD, smooth(e + 0.005, e + 0.03, edge_x)), col)
        cv.over(cov * keep, col)
        outer = cov * (ac < -0.55) * keep
        # dorsal spines on the inner (back) curve: few, swept back toward the tail, tallest near the head, red-tipped
        for us in spines:
            if us > head - 0.04: continue
            x, y, tx, ty, nx, ny = frame_at(us)
            hl = hw(us); hh = 1.0 + 4.0 * smooth(0.2, 0.86, us)
            bx0, by0 = x + nx * hl * 0.75 - tx * 1.0, y + ny * hl * 0.75 - ty * 1.0
            bx1, by1 = x + nx * hl * 0.75 + tx * 2.6, y + ny * hl * 0.75 + ty * 2.6
            ax, ay = x + nx * (hl + hh) - tx * hh * 1.25, y + ny * (hl + hh) - ty * hh * 1.25
            sp = polygon(cv, [(bx0, by0), (bx1, by1), (ax, ay)])
            cv.over(sp * keep, mix(JET, STEEL, 0.3))
            tip = polygon(cv, [(ax, ay), (ax * 0.55 + bx0 * 0.45, ay * 0.55 + by0 * 0.45), (ax * 0.55 + bx1 * 0.45, ay * 0.55 + by1 * 0.45)])
            cv.over(tip * keep, RED)
        # the leading tip hooks into a bone fang-barb
        if head > 0.97:
            x, y, tx, ty, nx, ny = frame_at(0.985)
            tipx, tipy = Pf(1.0)
            barb = [(tipx, tipy), (x + nx * 2.0 - tx * 3.0, y + ny * 2.0 - ty * 3.0),
                    (x + nx * 6.5 - tx * 7.5, y + ny * 6.5 - ty * 7.5),          # the barb point, curling back
                    (x + nx * 3.2 - tx * 4.0, y + ny * 3.2 - ty * 4.0), (x - tx * 7.0, y - ty * 7.0)]
            bc = polygon(cv, barb)
            cv.over(bc * keep, FANG)
        cv.outline(RED, 0.5, thresh=0.3, alpha=0.95 * (1 - 0.5 * smooth(0.7, 1.0, p)))
        cv.glow(RED, 2.0, 0.65 * (1 - 0.7 * smooth(0.6, 1.0, p)), src=outer)
        # the after-image: a dragon's head flickers over the tip as the slash opens (two frames only)
        ai = {1: 0.5, 2: 0.5, 3: 0.32}.get(f, 0.0)
        if ai:
            x, y, tx, ty, nx, ny = frame_at(min(head, 1.0) - 0.22)
            ang = math.atan2(ty, tx)
            hp = polygon(cv, _rot(_HEAD, ang, x, y - 2.0, 1.0)) * smooth(x - 1, x + 9, cv.xx)
            hm = hp > 0.5; ring = dilate(hm, max(1, int(round(0.5 * cv.S)))) & ~hm
            cv.over(hp * ai, mix(BLOOD, JET, 0.35))
            cv.over(ring * smooth(x + 3, x + 9, cv.xx) * min(1.0, ai * 1.8), RED)     # (no line across the open neck)
        # the eye-glint: one violet slit behind the barb; burns on after the rest has gone
        if head > 0.9:
            x, y, tx, ty, nx, ny = frame_at(0.9)
            ex, ey = x - nx * 0.6, y - ny * 0.6
            ek = (1 - smooth(0.9, 1.0, p)) * (0.85 + 0.15 * math.sin(f * 2.0))
            eyem = polygon(cv, [(ex - tx * 3.2, ey - ty * 3.2), (ex - nx * 1.1, ey - ny * 1.1), (ex + tx * 2.4, ey + ty * 2.4), (ex + nx * 0.8, ey + ny * 0.8)])
            cv.over(eyem * ek, EYE)
            cv.over(disc(cv, ex + tx * 0.6, ey + ty * 0.6, 0.55) * ek, (255, 240, 232))
            cv.glow(EYE, 1.6, 1.1 * ek, src=eyem)
        # violet-edged black scales shed where it crumbles
        if e > 0:
            for (uk, o, s, a0) in flakes:
                t = (e - uk * 1.05) * 2.2
                if t <= 0 or t > 1: continue
                x, y, tx, ty, nx, ny = frame_at(min(uk, 1.0))
                fx_, fy_ = x - t * 8 + o * 2, y + o * hw(min(uk, 1.0)) - t * 9 * (0.5 + abs(o))
                sz = s * 1.5 * (1 - t); rot = a0 + t * 3; sq = 0.5 + 0.5 * abs(math.cos(a0 + t * 4))
                pts_ = [(fx_ + math.cos(rot + k_ * 1.5708) * sz * (1 if k_ % 2 == 0 else 0.6 * sq), fy_ + math.sin(rot + k_ * 1.5708) * sz * (1 if k_ % 2 == 0 else 0.6 * sq)) for k_ in range(4)]
                cv.over(polygon(cv, pts_), mix(BLOOD, RED, 0.5))
                cv.over(polygon(cv, [(fx_ + (x_ - fx_) * 0.6, fy_ + (y_ - fy_) * 0.6) for x_, y_ in pts_]), JET)
        cv.fade(_end(p, 0.95))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- register ②-⑧
register("flash", flash, 160, 64, N, V=2, face="along", life=0.6, length=3.4, material="blend",
         beh={"b": "delay", "ticks": 8},
         en="Flash Shadow", ko="섬영검", kind="saber", tint=(0.92, 0.94, 1.0), icon=("#ffffff", "#9aa0b4", "#14141e"), tier="A", module="qi_b1")
register("crimson", crimson, 160, 40, N, V=2, face="along", life=1.1, length=3.4, material="blend",
         beh={"b": "stay"},
         en="Crimson Moon", ko="혈월검", kind="longsword", tint=(0.78, 0.12, 0.2), icon=("#ff6a78", "#b0142c", "#3a0510"), tier="A", module="qi_b1")
register("petal", petal, 160, 52, N, V=2, face="along", life=1.2, length=3.2, material="blend",
         beh={"b": "stay"},
         en="Petal Storm", ko="화엽검", kind="sword", tint=(1.0, 0.72, 0.82), icon=("#fff0f5", "#ff8fb3", "#8a2448"), tier="A", module="qi_b1")
register("void", void, 160, 48, N, V=2, face="along", life=1.3, length=4.2, material="blend",
         beh={"b": "stay"},
         en="Void Edge", ko="공허검", kind="greatsword", tint=(0.45, 0.25, 0.75), icon=("#d9b8ff", "#7a3ce0", "#12041f"), tier="A", module="qi_b1")
register("flame", flame, 160, 44, N, V=2, face="along", life=1.0, length=3.6, material="blend",
         beh={"b": "ground", "speed": 10, "range": 10},
         en="Flame Sovereign", ko="염제검", kind="longsword", tint=(1.0, 0.55, 0.18), icon=("#ffe46b", "#ff6412", "#5a1404"), tier="A", module="qi_b1")
register("radiant", radiant, 160, 36, N, V=1, face="along", life=0.8, length=3.2, material="blend",
         beh={"b": "stay", "pair": "radiant_cross"},
         en="Radiant Oath", ko="성휘검", kind="sword", tint=(1.0, 0.86, 0.45), icon=("#fff6d0", "#ffc83a", "#7a4a00"), tier="A", module="qi_b1")
register("radiant_cross", radiant_cross, 128, 88, N, V=1, face="along", life=1.0, length=3.4, material="blend",
         beh={"b": "stay", "every": [3]},
         en="Radiant Oath (cross)", ko="성휘검 십자", kind="sword", tint=(1.0, 0.86, 0.45), icon=("#fff6d0", "#ffc83a", "#7a4a00"), tier="A", module="qi_b1")
register("blackdragon", blackdragon, 160, 48, N, V=2, face="along", life=1.1, length=4.0, material="blend",
         beh={"b": "stay"},
         en="Black Dragon", ko="흑룡검", kind="saber", tint=(0.24, 0.15, 0.36), icon=("#c49af0", "#4a2c86", "#0a0614"), tier="A", module="qi_b1")


# ================================================================ companion pieces (qiart.piece): what comes off each qi
from qiart import piece


def _pframes(q, fn):
    out = []
    for f in range(q["N"]):
        p = f / max(1, q["N"] - 1); cv = Canvas(q["W"], q["H"]); fn(cv, p, f, q["v"]); out.append(cv.frame())
    return out


# ① moon - silver dust: a four-point twinkle that flares, then breaks into two motes and goes out
def moon_dust(q):
    """A bright silver-white grain with a dark rim; variant 1 carries a fine cross glint. It twinkles (brightens and
    dims) as it drifts, then winks out."""
    SIL, PALE, DEEP = hexc("ffffff"), hexc("dfeaff"), hexc("2c3f78")
    def fn(cv, p, f, v):
        c = q["W"] / 2; tw = [0.85, 1.0, 0.7, 1.0, 0.6, 0.0][f]
        if tw <= 0: return
        r = 2.3 * (0.75 + 0.25 * tw)
        cv.over(disc(cv, c, c, r), mix(PALE, SIL, tw))
        cv.over(disc(cv, c - 0.6, c - 0.6, r * 0.45), SIL)
        if v == 1: cv.over(_star(cv, c, c, c * 0.98 * tw, c * 0.98 * tw, 0, 0.45), SIL)
        cv.outline(DEEP, 0.5, thresh=0.3, alpha=0.8)
        cv.fade(0.6 + 0.4 * tw)
    return _pframes(q, fn)


def flash_ink(q):
    """An ink-grey streak shard cut loose by the burst: a sliver with a white leading edge (+x, its flight), the body
    ink-dark; it greys out and frays from the tail as it flies."""
    INKC, SLATE, GREY = hexc("10111b"), hexc("3a3e56"), hexc("8a8ea4")
    def fn(cv, p, f, v):
        W, H = q["W"], q["H"]; y = H / 2; hx = W * 0.9
        L = W * (0.86 - 0.2 * p) * (0.9 + 0.1 * v)
        c, u, ac = stroke(cv, [(hx - L, y + 0.6 * (v - 0.5)), (hx, y)], lambda t: H * 0.22 * np.clip(t, 0, 1) ** 0.8 * (1 - smooth(0.8, 1.0, t)) ** 0.7 + 0.05)
        fray = smooth(0.0, 0.25, u - p * 0.55 + 0.15 * noise(cv.xx * 0.8, cv.yy * 2, 3 + v))
        col = mix(mix(INKC, GREY, smooth(0.15, 0.9, p)), SLATE, smooth(0.2, 1.0, ac) * 0.6)
        col = np.where((u > 0.82)[..., None], mix(np.asarray((255, 255, 255), float), GREY, smooth(0.3, 1.0, p)), col)
        cv.over(c * fray, col)
        cv.fade(1 - smooth(0.6, 1.0, p))
    return _pframes(q, fn)



# ③ crimson - embers torn off the burning lips (a hot streak that dulls to red and breaks), and char flakes that curl
def crimson_drop(q):
    """A drop of blood flung off the lips as the rift opens - clearly liquid: a round glossy bead, dark at its rim and
    bright red through its body with a white specular glint, a thin tapering tail behind it (+x is its flight). The
    tail beads off as it flies; it stays liquid to the end and fades."""
    DEEP, CRIM, HOT = hexc("4a0512"), hexc("c3142f"), hexc("ff4a5c")
    def fn(cv, p, f, v):
        W, H = q["W"], q["H"]; y = H / 2; hx = W * 0.72; r = H * 0.4
        tl = W * (0.5 - 0.25 * p)
        tail = _seg(cv, (hx - tl, y), (hx - r * 0.3, y), 0.05, r * 0.7)
        if p > 0.4:      # the tail beads off
            tail = tail * (np.abs(cv.xx - (hx - tl * 0.55)) > tl * 0.12 * smooth(0.4, 0.8, p))
            cv.over(disc(cv, hx - tl * 0.75, y, r * 0.35 * (1 - p)), CRIM)
        bead = disc(cv, hx, y, r)
        d = np.hypot(cv.xx - hx + r * 0.25, cv.yy - y + r * 0.25) / r
        cv.over(tail, CRIM)
        cv.over(bead, mix(HOT, DEEP, smooth(0.3, 1.25, d)))
        cv.over(disc(cv, hx + r * 0.3, y - r * 0.35, r * 0.28), (255, 240, 242))
        cv.outline(DEEP, 0.4, thresh=0.3, alpha=0.9)
        cv.fade(1 - smooth(0.75, 1.0, p))
    return _pframes(q, fn)


# ④ petal - single cherry petals that turn over as they drift, and their pale backs catch the light
def petal_petal(q):
    """A single cherry petal thrown off the cut: it whirls round a small circle, turning over (its pale back showing),
    then drifts on and fades."""
    def fn(cv, p, f, v):
        Wc = q["W"]; c = Wc / 2
        sw = 1 if v == 0 else -1
        wr = Wc * 0.18 * math.sin(math.pi * min(1, p * 1.5))
        x = c + wr * math.cos(p * 9 * sw); y = c + wr * math.sin(p * 9 * sw)
        ang = -0.6 + p * 5.5 * sw; flip = math.cos(p * math.pi * 3.2 + v)
        al = 1 - smooth(0.75, 1.0, p)
        L = Wc * 0.42
        _paint_petal(cv, x + math.cos(ang) * L * 0.5 - math.cos(ang) * L * 0.5, y, ang, L, L * 0.72, al, flip)
    return _pframes(q, fn)


def void_shard(q):
    """A splinter of space pulled back into the rift: a FILLED black-violet glass shard (jagged quad, point first),
    1 px violet rim, one white glint along its long facet; it holds solid, then shrinks and is swallowed."""
    BLK, NEB, VIO, LIL, EDGE = hexc("040109"), hexc("2a0a55"), hexc("a45cff"), hexc("d9b8ff"), hexc("ffffff")
    def fn(cv, p, f, v):
        W, H = q["W"], q["H"]; cx, cy = W * 0.5, H * 0.5
        s = 1.0 - 0.75 * smooth(0.55, 1.0, p)
        j = [(0.0, 0.0, 0.0), (0.12, -0.08, 0.1)][v]
        A = [(cx + W * 0.46 * s, cy + H * (0.02 + j[1]) * s),
             (cx - W * (0.05 + j[0]) * s, cy - H * 0.44 * s),
             (cx - W * 0.44 * s, cy - H * (0.06 + j[2]) * s),
             (cx - W * 0.2 * s, cy + H * 0.4 * s)]
        m = polygon(cv, A)
        if m.max() <= 0: return
        e = blur(m, 0.8 * cv.S)
        body = mix(NEB, BLK, smooth(0.6, 1.0, e))
        cv.over(m, body)
        cv.outline(VIO, 0.55, thresh=0.3, alpha=0.95)
        # white glint: one hairline along the upper long facet
        g = _seg(cv, (A[1][0] * 0.82 + A[0][0] * 0.18, A[1][1] * 0.82 + A[0][1] * 0.18 + 1.0 * s),
                 (A[0][0] * 0.7 + A[1][0] * 0.3, A[0][1] * 0.7 + A[1][1] * 0.3 + 0.6 * s), 0.5, 0.15) * m
        cv.over(g * (1 - smooth(0.6, 0.95, p)), EDGE)
        cv.glow(VIO, 1.0, 0.35 * (1 - p))
        cv.fade(1 - smooth(0.8, 1.0, p))
    return _pframes(q, fn)


# ⑥ flame - rising embers (a hot bead with a flicker tail that dims to red and winks out) and little flame tongues
#   that lick up off the wall of fire and die
FL = dict(SOOT=hexc("2b0b03"), RED=hexc("b5220d"), ORG=hexc("ff6412"), AMB=hexc("ffab1f"), YEL=hexc("ffe46b"), WHT=hexc("fffbe6"))


def flame_ember(q):
    def fn(cv, p, f, v):
        W, H = q["W"], q["H"]; y = H / 2; hx = W * 0.7
        tl = W * 0.45 * (1 - 0.5 * p) * (0.8 + 0.4 * ((f + v) % 2))
        col = bands(np.array(1 - p), [FL["RED"], FL["ORG"], FL["AMB"], FL["YEL"]], [0.3, 0.55, 0.8])
        cv.over(_seg(cv, (hx - tl, y), (hx, y), 0.0, 1.1) * (1 - smooth(0.8, 1, p)), col)
        cv.over(disc(cv, hx, y, 0.7 * (1 - 0.5 * p)) * (1 - smooth(0.8, 1, p)), FL["WHT"] if p < 0.5 else FL["AMB"])
        cv.outline(FL["SOOT"], 0.4, alpha=0.7)
    return _pframes(q, fn)


def flame_ground(q):
    """A clot of fire dropped from the blade that lands and keeps burning: a low band of flames - three or four short
    tongues on a red-hot bed, hard fire bands and a soot rim - that flickers, then gutters down to a glowing smear."""
    def fn(cv, p, f, v):
        W, H = q["W"], q["H"]; r_ = random.Random(70 + v)
        down = smooth(0.55, 1.0, p)
        by = H * 0.82
        bed, bu, ba = stroke(cv, [(W * 0.06, by), (W * 0.94, by)], lambda t: H * 0.12 * taper(t, 0.3, 0.7, 0.8, 0.8) * (1 - 0.4 * down))
        heat = (1 - np.abs(ba)) * 0.8 * (bed > 0); cov = bed
        for i in range(4):
            u = 0.2 + 0.2 * i + r_.uniform(-0.05, 0.05)
            hk = H * (0.6 + 0.25 * r_.random()) * (0.75 + 0.25 * math.sin(f * 2.4 + i * 1.9)) * math.sin(math.pi * u) ** 0.6 * (1 - 0.95 * down)
            if hk < 1: continue
            bx = W * u; lean = hk * 0.12
            pts = curve(lambda t: (bx - lean * t ** 1.5 + 0.8 * math.sin(t * 3 + f + i), by - hk * t), 10)
            c2, t2, a2 = stroke(cv, pts, lambda t: (hk * 0.26 + 0.8) * (1 - t) ** 0.9)
            heat = np.where(c2 > 0.02, np.maximum(heat, (1 - np.abs(a2)) * (1 - t2 ** 0.75)), heat); cov = np.maximum(cov, c2)
        heat = heat - 0.35 * down
        cv.over(cov, bands(heat, [FL["RED"], FL["ORG"], FL["AMB"], FL["YEL"], FL["WHT"]], [0.12, 0.27, 0.46, 0.7]))
        cv.outline(FL["SOOT"], 0.5, thresh=0.3, alpha=0.9)
        cv.fade(1 - smooth(0.82, 1.0, p))
    return _pframes(q, fn)


def flame_soot(q):
    """A fleck of soot (그을음) lifted off the fire: a dark, ragged flake, ember-edged at first, that curls as it rises
    and thins to grey before it goes."""
    SOOTC, GREY = hexc("1e1410"), hexc("6a5c55")
    def fn(cv, p, f, v):
        c = q["W"] / 2; r = 2.8 * (1 - 0.3 * p); sq = 0.45 + 0.55 * abs(math.cos(p * 3.6 + v))
        pts = [(c - r, c - r * 0.1 * sq), (c - r * 0.3, c - r * 0.75 * sq), (c + r * 0.9, c - r * 0.35 * sq), (c + r * 0.3, c + r * 0.65 * sq), (c - r * 0.7, c + r * 0.45 * sq)]
        m = polygon(cv, pts) * (noise(cv.xx * 0.9, cv.yy * 0.9, 41 + v) > smooth(0.5, 1.0, p) * 0.9)
        rim = m * (blur(m, 0.7 * cv.S) < 0.8)
        cv.over(m, mix(SOOTC, GREY, smooth(0.3, 1.0, p)))
        cv.over(rim * (1 - smooth(0.0, 0.4, p)), FL["ORG"])
        cv.fade(1 - smooth(0.75, 1.0, p))
    return _pframes(q, fn)


# ⑦ radiant - gold glints (a four-point star that blazes and fades) and needles of light shot off the blade
def radiant_mote(q):
    """A mote of holy light: a small crisp 4-point star (long vertical, shorter horizontal), white heart, gold
    points, that twinkles once and fades as it drifts up."""
    def fn(cv, p, f, v):
        c = q["W"] / 2; k = [0.55, 1.0, 0.8, 1.0, 0.65, 0.3][f]
        L1, L2 = 4.4 * k, 2.8 * k
        for (dx, dy, l) in ((0, -1, L1), (0, 1, L1), (1, 0, L2), (-1, 0, L2)):
            cv.over(_seg(cv, (c, c), (c + dx * l, c + dy * l), 0.75 * k + 0.15, 0.02), GOLD_L)
        for (dx, dy, l) in ((0, -1, L1), (0, 1, L1), (1, 0, L2), (-1, 0, L2)):
            cv.over(_seg(cv, (c, c), (c + dx * l * 0.6, c + dy * l * 0.6), 0.4 * k + 0.1, 0.02), GWHITE)
        cv.over(disc(cv, c, c, 0.7 * k + 0.1), GWHITE)
        cv.glow(GOLD_L, 1.0, 0.45 * k)
    return _pframes(q, fn)


def radiant_feather(q):
    """A feather of light: a small curved gold vane with a white quill, drifting up and turning; it frays into light
    from its tip."""
    def fn(cv, p, f, v):
        W, H = q["W"], q["H"]; y = H / 2
        bend = (1.2 if v == 0 else -1.2) * math.sin(p * 4 + v)
        pts = curve(lambda t: (W * 0.1 + t * W * 0.8, y + bend * math.sin(math.pi * t) * 0.8), 12)
        c, u, ac = stroke(cv, pts, lambda t: H * 0.36 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.8) ** 0.8)
        fray = smooth(0.0, 0.15, (1 - u) - p * 0.9 + 0.1)
        barbs = 0.75 + 0.25 * (np.sin(u * 40 - np.abs(ac) * 6) > -0.3)
        col = mix(GOLD_L, GLT, smooth(1.0, 0.0, np.abs(ac)))
        col = np.where((np.abs(ac) < 0.14)[..., None], np.asarray(GWHITE, float), col)
        cv.over(c * fray * barbs, col)
        cv.outline(GOLD_D, 0.4, thresh=0.3, alpha=0.7)
        cv.glow(GOLD_L, 1.0, 0.5 * (1 - p))
        cv.fade(1 - smooth(0.75, 1.0, p))
    return _pframes(q, fn)


def radiant_shard(q):
    """A shard of the oath's light, burst out of the crossing: a slim gold lozenge with a white ridge (+x its flight)
    that thins to a needle and fades."""
    def fn(cv, p, f, v):
        W, H = q["W"], q["H"]; y = H / 2; hl = W * 0.42
        _lozenge(cv, (W / 2 - hl, y), (W / 2 + hl, y), H * 0.4 * (1 - 0.6 * p), 0.65, 0, 1, smooth(0.0, 0.5, p) * 0.6)
        cv.outline(GOLD_D, 0.35, thresh=0.3, alpha=0.7)
        cv.glow(GOLD_L, 1.0, 0.5 * (1 - p))
        cv.fade((p >= 0.2) * (1 - smooth(0.7, 1.0, p)))      # unseen until it is out at the ring's radius
    return _pframes(q, fn)


# ⑧ blackdragon - black scales shed as it breaks (a diamond scale, red-edged, turning and crumbling), and red
#   sparks spat from its jaws
def blackdragon_scale(q):
    """A black dragon scale shed as it breaks: a pointed diamond scale, jet with a violet rim and a steel glint, that
    tumbles (it narrows as it turns edge-on) and crumbles from its rim."""
    JET, SHEEN, BLOOD, RED = hexc("0a0614"), hexc("7a62b0"), hexc("3c1670"), hexc("8046c0")
    def fn(cv, p, f, v):
        c = q["W"] / 2; r = q["W"] * 0.42 * (1 - 0.25 * p); sq = 0.3 + 0.7 * abs(math.cos(p * 3.4 + v))
        pts = [(c, c - r), (c + r * 0.62 * sq, c - r * 0.05), (c, c + r * 0.7), (c - r * 0.62 * sq, c - r * 0.05)]
        m = polygon(cv, pts) * (noise(cv.xx * 0.8, cv.yy * 0.8, 31 + v) > smooth(0.5, 1.0, p) * 0.9)
        e = blur(m, 0.7 * cv.S)
        col = np.where((e < 0.62)[..., None], mix(RED, BLOOD, smooth(0.2, 0.9, p)), np.asarray(JET, float))
        col = np.where(((cv.yy < c - r * 0.3) & (e >= 0.62) & (np.abs(cv.xx - c) < r * 0.15))[..., None], np.asarray(SHEEN, float), col)
        cv.over(m, col)
    return _pframes(q, fn)


def blackdragon_wisp(q):
    """A wisp of the dragon's violet eye-glow, torn off its head and trailing back (+x is its flight): a bright violet
    streak with a white-hot point that curls into a thin smoky ribbon and goes out."""
    RED, EYE, BLOOD = hexc("8046c0"), hexc("c49af0"), hexc("3c1670")
    def fn(cv, p, f, v):
        W, H = q["W"], q["H"]; y = H / 2; sg = 1 if v == 0 else -1
        L = W * (0.85 - 0.25 * p)
        pts = curve(lambda t: (W * 0.94 - (1 - t) * L, y + sg * H * 0.28 * math.sin(math.pi * (1 - t) * (1 + p)) * (1 - t)), 14)
        c, u, ac = stroke(cv, pts, lambda t: H * 0.2 * np.clip(t, 0, 1) ** 0.7 * (1 - 0.5 * p) + 0.1)
        fray = smooth(0.0, 0.25, u - p * 0.7)
        cv.over(c * fray, mix(BLOOD, EYE, smooth(0.3, 1.0, u) * (1 - 0.6 * p)))
        cv.over(disc(cv, W * 0.94, y, H * 0.17 * (1 - p)), (240, 226, 255))
        cv.glow(RED, 1.2, 0.8 * (1 - p))
        cv.fade(1 - smooth(0.7, 1.0, p))
    return _pframes(q, fn)



piece("moon", "dust", moon_dust, 10, 10, N=6, V=2, face="xyz", gravity=0.5, drag=2.0, count=7, speed=(0.3, 0.8),
      size=(0.09, 0.12), life=(0.55, 0.85), at="along", dir="down", spread=0.6, delay=2, stagger=3)
piece("flash", "ink", flash_ink, 32, 8, N=6, V=2, face="dir", gravity=1.0, drag=1.4, count=4, speed=(6.0, 8.5),
      size=(0.75, 1.0), life=(0.3, 0.42), at="tip", dir="fwd", spread=0.25, delay=1, stagger=0, only=[1])
piece("flash", "ink_back", flash_ink, 32, 8, N=6, V=2, face="dir", gravity=1.0, drag=1.4, count=3, speed=(5.0, 7.5),
      size=(0.65, 0.9), life=(0.3, 0.4), at="start", dir="back", spread=0.25, delay=1, stagger=0, only=[1])
piece("crimson", "drop", crimson_drop, 16, 7, N=6, V=2, face="dir", gravity=5.0, drag=1.2, count=5, speed=(1.2, 2.4),
      size=(0.22, 0.3), life=(0.55, 0.85), at="trail", dir="out", spread=0.5, delay=1, stagger=2)
piece("petal", "petal", petal_petal, 24, 24, N=10, V=2, face="xyz", gravity=0.3, drag=2.4, spin=90, count=6, speed=(0.7, 1.5),
      size=(0.3, 0.4), life=(0.9, 1.3), at="along", dir="up", spread=0.8, delay=8, stagger=6)
piece("void", "shard", void_shard, 24, 12, N=8, V=2, face="dir", gravity=0.0, drag=2.6, count=6, speed=(1.6, 2.4),
      size=(0.32, 0.44), life=(0.45, 0.6), at="along", dir="in", spread=0.35, delay=3, stagger=3)
piece("flame", "ember", flame_ember, 14, 6, N=6, V=2, face="dir", gravity=-2.0, drag=1.5, count=4, speed=(1.0, 2.2),
      size=(0.14, 0.2), life=(0.45, 0.75), at="along", dir="up", spread=0.6, delay=2, stagger=3)
piece("flame", "ground", flame_ground, 32, 12, N=10, V=2, face="xyz", gravity=4.0, drag=2.0, count=3, speed=(1.2, 1.8),
      size=(0.55, 0.75), life=(1.0, 1.3), at="along", dir="down", spread=0.3, delay=16, stagger=1)
piece("flame", "soot", flame_soot, 8, 8, N=6, V=2, face="xyz", gravity=-1.0, drag=2.0, spin=150, count=3, speed=(0.5, 1.0),
      size=(0.1, 0.14), life=(0.6, 0.9), at="along", dir="up", spread=0.6, delay=6, stagger=3)
piece("radiant", "mote", radiant_mote, 12, 12, N=6, V=2, face="xyz", gravity=-0.5, drag=2.2, count=4, speed=(0.3, 0.6),
      size=(0.16, 0.22), life=(0.7, 1.0), at="along", dir="up", spread=0.6, delay=3, stagger=3)
piece("radiant_cross", "mote", radiant_mote, 12, 12, N=6, V=2, face="xyz", gravity=-0.5, drag=2.2, count=6, speed=(0.3, 0.6),
      size=(0.16, 0.22), life=(0.6, 0.9), at="along", dir="up", spread=0.6, delay=11, stagger=5)
piece("blackdragon", "scale", blackdragon_scale, 10, 10, N=6, V=2, face="xyz", gravity=1.5, drag=2.0, spin=220, count=6, speed=(0.5, 1.2),
      size=(0.13, 0.18), life=(0.5, 0.8), at="along", dir="out", spread=0.6, delay=9, stagger=10)
piece("blackdragon", "wisp", blackdragon_wisp, 24, 8, N=6, V=2, face="dir", gravity=-0.4, drag=2.5, count=2, speed=(0.8, 1.4),
      size=(0.32, 0.42), life=(0.35, 0.55), at="tip", dir="back", spread=0.4, delay=3, stagger=4)
