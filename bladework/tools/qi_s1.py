"""Flagship sword qi S1-S5 (docs/sword_qi_design.md section 10-1). See tools/qiart.py for the conventions.

    crane      S1 백학검   a crane's wing: a fan of blade-feathers that unfurls, then sheds them one by one
    galaxy     S2 은하검   a river of night sky with flowing stars; four stars stay pinned on the cut, joined as a constellation
    lotus      S3 빙련검   one faceted ice petal; it cracks along its facets and shatters
    qilin      S4 기린검   a golden lance with a barbed head, a white-fire mane, teal lightning and cloven hoof prints
    ninetails  S5 구미검   a curling fox tail of blue-white foxfire with a brush-tip point; it burns away into wisps
"""
import math, random
import numpy as np
from qiart import (Canvas, register, piece, stroke, polyline, crescent_w, taper, arc_pts, curve, noise, fbm, smooth, ease_out,
                   ease_in, mix, hexc, bands, disc, polygon, blur, dilate, INK)

N = 12


def _lerp(a, b, t): return a + (b - a) * t
def _frac(x): return x - np.floor(x)


# ================================================================ S1 백학검 White Crane
CR_WHITE, CR_PEARL, CR_GREY, CR_SHADE = hexc("fbfcff"), hexc("e3e8f2"), hexc("aab3c6"), hexc("6d7790")
CR_INK, CR_RED, CR_EDGE = hexc("16171f"), hexc("e0303c"), hexc("2a2f45")


def _feather(cv, bx, by, ang, L, w, tip_ink=0.0, alpha=1.0, heat=0.0, bend=0.07, vane=0.62, edge=CR_EDGE):
    """One blade-feather from its quill (bx, by) pointing at `ang` degrees (y down), length L, half-width w: a narrow
    quill, the vane widest at 0.4, a long sharp point; the rachis a fine line; faint barbs; an ink tip on primaries."""
    if alpha <= 0.01 or L < 0.5: return
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    rx, ry = cv.xx - bx, cv.yy - by
    sl = rx * c + ry * s; t = -rx * s + ry * c
    u = sl / L
    t = t - bend * L * np.clip(u, 0, 1) ** 2                      # a gentle curve back
    hw = w * (0.3 + 0.7 * smooth(0, 0.4, u)) * np.clip((1 - u) / 0.62, 0, 1) ** 0.85
    hw = hw * np.where(t > 0, 1.0, vane)                          # the leading vane is the narrow one
    inside = (u >= 0) & (u <= 1)
    cov = np.clip((hw - np.abs(t)) * cv.S / 0.6 + 0.5, 0, 1) * inside
    ring = np.clip((hw + 0.45 - np.abs(t)) * cv.S / 0.6 + 0.5, 0, 1) * inside * (u > 0.02)
    if not cov.any(): return
    ac = np.abs(t) / np.maximum(hw, 1e-3)
    barb = 0.5 + 0.5 * np.sin((u * L * 1.35 + np.abs(t) * 0.9) * 2.2)
    col = mix(CR_WHITE, CR_PEARL, smooth(0.2, 1.0, ac) * 0.9)
    col = mix(col, CR_GREY, smooth(0.55, 1.0, ac) * (t > 0) * 0.55)               # the trailing vane in shade
    col = mix(col, CR_SHADE, (barb * smooth(0.3, 0.9, ac) * 0.22)[..., None] if False else barb * smooth(0.3, 0.9, ac) * 0.22)
    col = mix(col, CR_GREY, (np.abs(t) < 0.35) * (u < 0.85) * 0.7)                  # the rachis
    if tip_ink > 0:
        k = smooth(1 - tip_ink - 0.08, 1 - tip_ink + 0.08, u)
        col = mix(col, mix(CR_INK, hexc("3a3e52"), smooth(0.4, 1.0, ac) * 0.5), k)
    if heat > 0: col = mix(col, (255, 255, 255), heat * (1 - ac))
    cv.over(ring * alpha, edge)
    cv.over(cov * alpha, col)


def crane(q):
    """A crane's wing laid along the cut. The arm (leading edge) arches over the top, a hard white edge; from it hangs a
    fan of fifteen blade-feathers - short secondaries at the start pointing back, long primaries at the end sweeping
    forward to the point, their tips dipped in ink; a single red mark at the wrist. It sweeps in and the feathers unfurl
    from folded; it hangs with a slight flutter; then the feathers come loose one by one from the start and drift down,
    turning, while the arm thins away - the red mark the last to go."""
    W, H = q["W"], q["H"]; v = q["v"]; r_ = random.Random(410 + v)
    n = 19; out = []
    arm = lambda s: (24 + 98 * s, 17.5 - 11.5 * math.sin(math.pi * (0.08 + 0.74 * s)))
    feathers = []
    for i in range(n):
        s = 0.02 + 0.96 * i / (n - 1)
        a = 116 - 8 * s if s < 0.5 else _lerp(112, 12, smooth(0.5, 1.0, s) ** 0.85)
        L = _lerp(26, 46, s ** 1.5)
        bx, by = arm(s)
        ca = math.cos(math.radians(a))
        if ca > 0: L = min(L, (W - 4 - bx) / ca)
        else: L = min(L, (bx - 3) / -ca)
        L = min(L, (H - 4 - by) / max(0.2, math.sin(math.radians(a))))
        w = _lerp(5.0, 3.6, s)
        feathers.append(dict(cov=False, s=s, a=a, L=L, w=w, ink=0.0 if s < 0.55 else _lerp(0.22, 0.42, (s - 0.55) / 0.45),
                             det=0.5 + 0.33 * s + r_.uniform(-0.03, 0.03), spin=r_.choice((-1, 1)) * r_.uniform(25, 55),
                             dx=r_.uniform(-14, -5), dy=r_.uniform(7, 13), ph=r_.uniform(0, 6.28)))
    for i in range(0):                                     # (no covert row: it cluttered the fan) over the flight feathers' quills
        s = 0.03 + 0.9 * i / 11
        bx, by = arm(s)
        feathers.append(dict(cov=True, s=s, a=118 - 40 * s ** 2, L=_lerp(10, 15, s), w=_lerp(3.6, 3.0, s), ink=0.0,
                             det=0.5 + 0.33 * s + r_.uniform(-0.03, 0.03), spin=r_.choice((-1, 1)) * r_.uniform(25, 55),
                             dx=r_.uniform(-10, -4), dy=r_.uniform(5, 9), ph=r_.uniform(0, 6.28)))
    feathers = [F for F in feathers if not F["cov"]][::-1] + [F for F in feathers if F["cov"]][::-1]
    arm_pts = [arm(s) for s in np.linspace(0, 1.0, 40)]
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        grow = ease_out(min(1, (p + 0.05) / 0.22))
        heat = max(0.0, 1 - p / 0.3)
        loose = Canvas(W, H); amap = np.zeros_like(cv.a)       # loose feathers: one opaque layer, each pixel fading
        for F in feathers:                                     # with the feather on top there (no grey overlaps)
            s = F["s"]
            if s > grow + 0.04: continue
            op = ease_out(np.clip((p - 0.02 - 0.12 * s) / 0.2, 0, 1))
            ang = _lerp(186, F["a"], op) + 2.5 * math.sin(f * 1.4 + F["ph"]) * (p > 0.25)
            L = F["L"] * (0.55 + 0.45 * op)
            bx, by = arm(s); al = 1.0
            k = (p - F["det"]) / 0.3
            if k > 0:                                                 # loose: drifts down and back, turning, fading
                ke = ease_out(min(1, k * 0.9))
                bx += F["dx"] * ke; by += F["dy"] * ke + 2 * k * k
                ang += F["spin"] * ke; L *= 1 - 0.3 * ke; al = float(1 - smooth(0.45, 1.0, k))
            if k > 0:                                                 # (a loose feather fades whole, as one layer)
                if al <= 0.01: continue
                Lc = Canvas(W, H); _feather(Lc, bx, by, ang, L, F["w"], F["ink"], 1.0, 0.0)
                loose.over(Lc.a, Lc.rgb); amap = np.where(Lc.a > 0.02, al, amap)
            else:
                _feather(cv, bx, by, ang, L, F["w"] * (0.7 + 0.3 * op), F["ink"], 1.0, heat * 0.8)
        if loose.a.any(): cv.over(loose.a * amap, loose.rgb)
        # the arm: a long sharp covert band, scalloped below, white-hot along its leading edge
        d, u, side = polyline(cv, arm_pts)
        gone = smooth(0.5, 0.86, p)
        lo = gone * 1.05
        hw = 4.4 * crescent_w(u, 0.42, 0.7) * np.where(side > 0, 0.75 + 0.4 * (1 - _frac(u * 13)) ** 1.6, 1.0)
        hw = hw * (1 - 0.5 * gone)
        if grow < 1: hw = hw * np.clip((grow - u) / 0.12, 0, 1) ** 0.7       # the sweeping front comes to a point
        cov = np.clip((hw - d) * cv.S / 0.6 + 0.5, 0, 1) * smooth(lo - 0.08, lo + 0.02, u) * (hw > 0.05)
        ring = np.clip((hw + 0.6 - d) * cv.S / 0.6 + 0.5, 0, 1) * smooth(lo - 0.08, lo + 0.02, u) * (hw > 0.05)
        ac = np.clip(d / np.maximum(hw, 1e-3), 0, 1) * side
        col = mix(CR_PEARL, CR_WHITE, smooth(0.25, -0.55, ac))
        col = mix(col, CR_GREY, smooth(0.3, 1.0, ac) * 0.75)
        col = mix(col, (255, 255, 255), (ac < -0.6) * 1.0)
        # covert scallops: two rows of small overlapping feather-ends across the band
        for row, nn, sh in ((-0.05, 15, 0.0), (0.45, 19, 0.5)):
            sc_ = _frac(u * nn + sh); edge_ = row + 0.42 * (1 - (2 * sc_ - 1) ** 2)
            line_ = np.clip(1 - np.abs(ac - edge_) * np.maximum(hw, 0.5) / 0.3, 0, 1) * (ac > row - 0.05)
            col = mix(col, CR_GREY, line_ * 0.75)
            col = mix(col, CR_GREY, np.clip(1 - (ac - edge_) / 0.3, 0, 1) * (ac > edge_) * 0.45)
        col = mix(col, (255, 255, 255), heat * (1 - np.abs(ac)))
        cv.over(ring, np.where((side < 0)[..., None], np.asarray(CR_INK, float), np.asarray(CR_EDGE, float))); cv.over(cov, col)
        # the red mark at the wrist
        wx, wy = arm(0.985)
        red_a = smooth(0.12, 0.22, p) * (1 - smooth(0.9, 1.0, p))
        dm = np.abs(cv.xx - wx) / 3.0 + np.abs(cv.yy - wy) / 1.9
        cv.over(np.clip((1.0 - dm) * 3 + 0.5, 0, 1) * red_a * (1 + 0 * dm), CR_RED)
        cv.over(np.clip((0.3 - dm) * 4 + 0.5, 0, 1) * red_a * 0.6, hexc("ff8a8a"))
        cv.glow(hexc("dfe8ff"), 1.6, 0.35 * (1 - 0.6 * gone))
        cv.fade(1 - smooth(0.86, 1.0, p))
        out.append(cv.frame())
    return out


def crane_feather(q):
    """One loose crane feather (thrown off along the cut): it swings like a falling leaf, turning, and fades."""
    W, H = q["W"], q["H"]; v = q["v"]; out = []
    r_ = random.Random(77 + v); ph = r_.uniform(0, 6); ink = 0.3 if v == 1 else 0.0
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        sw = math.sin(p * 2 * math.pi * 1.2 + ph)
        cx = W * 0.5 + sw * W * 0.16; cy = H * 0.3 + p * H * 0.32
        ang = 60 + sw * 40 + p * 70
        L = H * 0.62; ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
        bx, by = cx - ca * L * 0.5, cy - sa * L * 0.5
        al = smooth(0.0, 0.12, p) * (1 - smooth(0.7, 1.0, p))
        _feather(cv, bx, by, ang, L, H * 0.09, ink, al, heat=max(0, 1 - p / 0.25) * 0.6, bend=0.1)
        cv.glow(hexc("dfe8ff"), 1.2, 0.3 * al)
        out.append(cv.frame())
    return out


# ================================================================ S2 은하검 Star River
GX_DEEP, GX_NAVY, GX_IND, GX_LAV = hexc("0c1442"), hexc("1f2c80"), hexc("4a58cc"), hexc("b8a8ff")
GX_GOLD = hexc("ffe6a0")
GX_MILK, GX_RIM, GX_VRIM, GX_INK = hexc("fff6e6"), hexc("ffffff"), hexc("dccbff"), hexc("05061a")


def _hash_stars(n, seed):
    r_ = random.Random(seed)
    return [(r_.random(), r_.uniform(-0.92, 0.92), r_.random() ** 3, r_.uniform(0, 6.28)) for _ in range(n)]


def _sparkle(cv, x, y, r, a, col=(255, 255, 255), w=0.11):
    """A four-pointed star: a hot point with thin long rays, short diagonals."""
    dx, dy = np.abs(cv.xx - x), np.abs(cv.yy - y)
    ray = np.maximum(np.clip(1 - dx / r, 0, 1) * np.clip(1 - dy / (w * r + 0.25), 0, 1),
                     np.clip(1 - dy / r, 0, 1) * np.clip(1 - dx / (w * r + 0.25), 0, 1))
    dg = np.clip(1 - (dx + dy) / (0.5 * r), 0, 1) * np.clip(1 - np.abs(dx - dy) / (0.1 * r + 0.25), 0, 1) * 0.8
    core = np.clip(1 - np.hypot(dx, dy) / (0.2 * r + 0.4), 0, 1)
    cv.over(np.clip(np.maximum(np.maximum(ray, dg) ** 1.2, core * 1.6), 0, 1) * a, col)


def galaxy(q):
    """A river of stars laid along the cut: a long S-curved blade of deep night, rimmed on both edges by a hard bright
    white-violet line, with the Milky Way running through it - a bright dusty lane of star-cloud, split by a dark rift,
    weaving from edge to edge - and a dense field of stars flowing along. Over it a constellation: five large four-point
    stars on either side of the river, joined by bright lines, which light up as the river opens. It ends by the river
    drying to a bright hairline and going out; the constellation stays a beat longer, then its stars wink out."""
    W, H = q["W"], q["H"]; v = q["v"]; out = []
    x0, x1 = 3.0, W - 3.0
    yc = lambda u: H * 0.62 - 6.0 * math.sin(2 * math.pi * (u * 0.85 + 0.08)) * (0.6 + 0.4 * u)
    pts = [(_lerp(x0, x1, u), yc(u)) for u in np.linspace(0, 1, 56)]
    hwf = lambda u: 10.0 * crescent_w(u, 0.55, 0.72)
    stars = _hash_stars(240, 900 + v)
    # the Dipper, hung above the river: a three-star handle trailing back, a four-star bowl ahead
    pins = [(0.1, 1.0, 5.0), (0.22, 4.0, 5.5), (0.34, 5.0, 6.0), (0.46, 3.0, 6.5), (0.6, 1.0, 8.5), (0.665, 9.0, 6.5), (0.51, 10.5, 6.0)]
    order = [0, 1, 2, 3, 4, 5, 6, 3]
    if v == 1: pins = [(1.04 - u, h, r) for u, h, r in pins]
    pinxy = [(_lerp(x0, x1, u), float(max(yc(u) - hwf(u) - 5.5 - 4.0 * max(0.0, 0.4 - min(u, 1 - u)) / 0.4 - h, 3.5)), r) for u, h, r in pins]
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        d, u, side = polyline(cv, pts)
        grow = ease_out(min(1, (p + 0.05) / 0.22))
        opn = 0.3 + 0.7 * ease_out(min(1, (p + 0.03) / 0.26))
        dry = smooth(0.5, 0.86, p)
        hw = hwf(u) * opn * (1 - 0.9 * dry)
        if grow < 1: hw = hw * np.clip((grow - u) / 0.1, 0, 1) ** 0.7
        cov = np.clip((hw - d) * cv.S / 0.6 + 0.5, 0, 1) * (hw > 0.08)
        ac = np.clip(d / np.maximum(hw, 1e-3), 0, 1) * side
        dep = 1 - np.abs(ac)
        col = mix(GX_IND, GX_NAVY, smooth(0.0, 0.45, dep))
        col = mix(col, GX_DEEP, smooth(0.45, 1.0, dep))
        # the Milky Way: a bright dusty lane weaving across the river, a dark rift along it
        acl = 0.55 * np.sin(2 * np.pi * (u * 1.15 + 0.12 + 0.3 * v))
        lane = np.exp(-((ac - acl) / 0.24) ** 2)
        grain = smooth(0.3, 0.7, fbm(cv.xx * 0.35 - f * 0.9, cv.yy * 0.5 + v * 3, 7))
        rift = np.exp(-((ac - acl - 0.06) / 0.07) ** 2) * smooth(0.42, 0.6, fbm(cv.xx * 0.12 - f * 0.4, cv.yy * 0.2, 9))
        col = mix(col, mix(GX_LAV, GX_MILK, smooth(0.2, 0.7, lane * (0.5 + 0.8 * grain))), np.clip(lane * (0.75 + 0.6 * grain), 0, 1))
        col = mix(col, GX_DEEP, rift * lane * 0.8)
        # the flowing star field (stamped points), denser and brighter in the lane
        st = np.zeros(cv.a.shape)
        for (su, sa, sb, sph) in stars:
            uu = (su + p * 0.16 * (0.6 + sb)) % 1.0
            x = _lerp(x0, x1, uu); hh = hwf(uu) * opn * (1 - 0.9 * dry); y = yc(uu) + sa * hh
            ix, iy = int(x * cv.S), int(y * cv.S)
            if 0 <= iy < st.shape[0] and 0 <= ix < st.shape[1] and uu <= grow:
                b = 0.5 + 0.5 * sb * (0.7 + 0.3 * math.sin(f * 1.9 + sph))
                st[iy, ix] = max(st[iy, ix], b)
                if sb > 0.3:
                    for oy, ox in ((0, 1), (1, 0), (0, -1), (-1, 0)):
                        if 0 <= iy + oy < st.shape[0] and 0 <= ix + ox < st.shape[1]: st[iy + oy, ix + ox] = max(st[iy + oy, ix + ox], b * 0.5)
        col = mix(col, (255, 255, 255), np.clip(st * 1.3, 0, 1) * (np.abs(ac) < 0.7) * (1 - smooth(0.3, 0.7, dry)))
        # the rims: hard bright lines on both edges
        col = mix(col, GX_LAV, ((np.abs(ac) > 0.56) & (np.abs(ac) <= 0.7)) * 0.8)
        col = np.where((ac < -0.7)[..., None], np.asarray(GX_RIM, float), col)
        col = np.where((ac > 0.7)[..., None], np.asarray(GX_VRIM, float), col)
        heat = max(0.0, 1 - p / 0.3)
        col = mix(col, (255, 255, 255), heat * smooth(0.6, 1.0, dep) * 0.85)
        col = mix(col, mix(GX_RIM, GX_VRIM, smooth(-0.3, 0.6, ac)), smooth(0.4, 0.8, dry))
        cv.over(cov, col)
        cv.outline(GX_INK, 0.6, alpha=0.95)
        cv.glow(hexc("a8b8ff"), 1.8, 0.45 * (1 - dry * 0.7))
        # stars spilled from the drying river drift on
        if dry > 0:
            for (su, sa, sb, sph) in stars[::4]:
                uu = (su + p * 0.16 * (0.6 + sb)) % 1.0
                if uu > grow: continue
                x = _lerp(x0, x1, uu) + dry * 10 * sb; y = yc(uu) + sa * hwf(uu) * opn * (1 + 0.5 * dry)
                a = smooth(0.0, 0.25, dry) * (1 - smooth(0.6, 1.0, dry)) * (0.5 + 0.5 * math.sin(f * 2.3 + sph))
                if a > 0.02: cv.over(disc(cv, x, y, 0.45 + 0.4 * sb) * a, GX_RIM if sb > 0.3 else GX_LAV)
        # the constellation: bright lines, then the large stars on them
        lit = smooth(0.14, 0.3, p) * (1 - smooth(0.88, 0.99, p))
        if lit > 0:
            ln = np.zeros_like(cv.a); lg = np.zeros_like(cv.a)       # each line drawn whole, star to star, once both shine
            for ka, kb in zip(order[:-1], order[1:]):
                sa_ = smooth(0.1 + 0.05 * max(ka, kb), 0.2 + 0.05 * max(ka, kb), p)
                if sa_ <= 0: continue
                d2, _, _ = polyline(cv, [pinxy[ka][:2], pinxy[kb][:2]])
                lg = np.maximum(lg, np.clip((0.9 - d2) * cv.S / 0.8 + 0.5, 0, 1) * sa_)
                ln = np.maximum(ln, np.clip((0.26 - d2) * cv.S / 0.5 + 0.5, 0, 1) * sa_)
            cv.over(lg * lit * 0.35, GX_GOLD)
            cv.over(ln * lit * 0.95, GX_RIM)
        for i, (x, y, pr) in enumerate(pinxy):
            app = smooth(0.08 + 0.05 * i, 0.16 + 0.05 * i, p)
            end = 1 - smooth(0.86 + 0.02 * i, 0.98, p)
            if app * end <= 0: continue
            tw = 0.8 + 0.2 * math.sin(f * 2.1 + i * 1.7)
            r = 1.25 * pr * tw * (1.3 if abs(p - (0.12 + 0.05 * i)) < 0.06 else 1.0)
            cv.over(disc(cv, x, y, r * 0.38) * 0.35 * app * end, GX_GOLD)
            _sparkle(cv, x, y, r + 2.0, 0.6 * app * end, GX_GOLD, 0.12)
            _sparkle(cv, x, y, r, app * end, (255, 255, 255), 0.09)
            cv.over(disc(cv, x, y, 0.7 + r * 0.1) * app * end, (255, 255, 255))
        cv.fade(1 - smooth(0.92, 1.0, p))
        out.append(cv.frame())
    return out


# ================================================================ S3 빙련검 Ice Lotus
IC_HI, IC_MID, IC_DEEP, IC_WHITE = hexc("eef9ff"), hexc("a3d2f2"), hexc("3a6fb8"), hexc("ffffff")
IC_PINK, IC_ROSE, IC_INK = hexc("ff8cb8"), hexc("ffc4da"), hexc("1d3c70")
IC_LIGHT = IC_HI


def _petal_hw(u, hwmax, side):
    q_ = np.clip(u, 0, 1) ** (math.log(0.5) / math.log(0.56))
    return hwmax * np.sin(np.pi * q_) ** 1.1 * np.where(side < 0, 1.12, 0.82)


def _petal_paint(u, ac, hwv, glint=None, heat=0.0, pink=1.0, rime=None):
    """The colour of a smooth ice petal at (u along, ac across -1 top .. 1 bottom): lit icy body, a deeper blue shadow
    along the lower edge, a curved white centre vein with soft parallel veins, the outer third blushing hard pink,
    a hard white upper rim."""
    t = (ac + 1) / 2
    col = mix(IC_HI, IC_MID, smooth(-0.1, 0.42, t))
    col = mix(col, IC_DEEP, smooth(0.58, 0.98, t) * 0.92)
    acv = 0.14 * np.sin(np.pi * u)                                         # the centre vein bows a little
    vm = smooth(0.02, 0.1, u) * smooth(0.97, 0.86, u)
    col = mix(col, IC_DEEP, np.clip(1 - np.abs(ac - acv - 0.11) * hwv / 0.6, 0, 1) * vm * 0.9)   # its shade below
    col = mix(col, IC_MID, np.clip(1 - np.abs(ac - acv + 0.08) * hwv / 0.5, 0, 1) * vm * 0.7)
    col = mix(col, IC_WHITE, np.clip(1 - np.abs(ac - acv) * hwv / 0.62, 0, 1) * vm)           # the hard white vein
    for k in (-0.62, -0.3, 0.32, 0.62):                                    # soft parallel veins
        col = mix(col, IC_WHITE, np.exp(-((ac - k - acv * (1 - abs(k))) * hwv / 0.32) ** 2) * 0.38 * smooth(0.06, 0.25, u))
    if rime is not None:                                                   # frost feathers along the lower edge
        col = mix(col, IC_WHITE, rime * smooth(0.04, 0.2, u) * smooth(0.92, 0.7, u) * 0.95)
    pk = smooth(0.5, 0.74, u) * pink
    col = mix(col, mix(IC_ROSE, IC_PINK, smooth(0.62, 0.95, u)), pk * (0.72 + 0.25 * np.abs(ac)))
    col = mix(col, IC_ROSE, smooth(0.25, 0.5, u) * smooth(0.75, 0.98, np.abs(ac)) * (1 - pk) * 0.55 * pink)
    col = np.where((ac < -0.8)[..., None], mix(IC_WHITE, IC_ROSE, pk * 0.35), col)
    col = mix(col, IC_ROSE, (ac > 0.9) * 0.4)
    if glint is not None: col = mix(col, IC_WHITE, np.exp(-((u + 0.06 * ac - glint) / 0.035) ** 2) * 0.75)
    if heat > 0: col = mix(col, IC_WHITE, heat * (1 - np.abs(ac)) * 0.9)
    return col


def lotus(q):
    """One ice-lotus petal laid along the cut: a broad smooth almond of clear ice, its upper side fuller, sharp at both
    ends, the tip lifting; a curved white centre vein with soft veins beside it, a lit icy body shading to deep blue
    along its lower edge, the outer third flushed rose-pink, a hard white rim and a steel-blue outline. It grows out of
    the cut (white-hot, a pointed front), a glint runs down it; then frost cracks race across it from the vein, and it
    peels away from its edges into curling ice flakes that drift off and fall."""
    W, H = q["W"], q["H"]; v = q["v"]; out = []
    r_ = random.Random(520 + v)
    pts = curve(lambda u: (_lerp(4, W - 3, u), H * 0.62 - H * 0.06 * u - H * 0.24 * u ** 3.2), 48)
    P = np.asarray(pts); hwmax = H * 0.33
    def at(u, ac):
        fi = min(len(P) - 1.001, max(0.0, u * (len(P) - 1))); i = int(fi); fr_ = fi - i
        x, y = P[i] * (1 - fr_) + P[i + 1] * fr_
        h = float(_petal_hw(np.array(u), hwmax, np.array(-1.0 if ac < 0 else 1.0)))
        return x, y + ac * h
    cracks = []                     # straight ice fractures from the vein to the rim, each with one or two straight branches
    for k in range(7):
        u0 = 0.14 + 0.115 * k + r_.uniform(-0.02, 0.02); sg = -1 if k % 2 == 0 else 1
        du = r_.uniform(0.03, 0.08)
        a0, a1 = at(u0, 0.12 * sg), at(min(0.95, u0 + du), 0.97 * sg)
        cracks.append(([a0, a1], 0.0))
        for b in range(1 + (k % 2)):
            t0 = r_.uniform(0.35, 0.6); bx, by = _lerp(a0[0], a1[0], t0), _lerp(a0[1], a1[1], t0)
            ex = at(min(0.96, u0 + du * t0 + r_.choice((-1, 1)) * r_.uniform(0.04, 0.07)), 0.9 * sg)
            cracks.append(([(bx, by), ex], t0))
    flakes = [(r_.uniform(0.06, 0.96), r_.choice((-1, 1)), r_.uniform(0.0, 0.75), r_.uniform(0, 6.28), r_.uniform(0.7, 1.3)) for _ in range(34)]
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        grow = ease_out(min(1, (p + 0.05) / 0.24)); heat = max(0.0, 1 - p / 0.32)
        glint = _lerp(-0.1, 1.1, smooth(0.25, 0.5, p)) if 0.22 < p < 0.55 else None
        d, u, side = polyline(cv, pts)
        hw = _petal_hw(u, hwmax * (0.6 + 0.4 * grow), side)
        if grow < 1: hw = hw * smooth(grow, grow - 0.45, u) ** 0.8
        ac = np.clip(d / np.maximum(hw, 1e-3), 0, 1) * side
        peel = smooth(0.56, 0.95, p)
        keep = 1.0
        if peel > 0:
            front = 1.02 - peel * 1.15 + (noise(cv.xx * 0.16, cv.yy * 0.3, 13) - 0.5) * 0.25 - 0.25 * smooth(0.6, 1.0, u) * peel
            keep = smooth(front + 0.03, front - 0.03, np.abs(ac))
        cov = np.clip((hw - d) * cv.S / 0.6 + 0.5, 0, 1) * (hw > 0.05) * keep
        # rime: frost needles growing in from the lower edge, slanting toward the tip, of uneven length
        ph = u * 66.0 + (1 - ac) * 4.0
        cell = np.floor(ph); nl = 0.2 + 0.3 * _frac(np.sin(cell * 12.9898) * 43758.5)
        rime = np.clip(1 - np.abs(_frac(ph) - 0.5) * 4.0, 0, 1) * smooth(1 - nl - 0.04, 1 - nl + 0.04, ac)
        rime = np.maximum(rime, smooth(0.9, 0.97, ac) * 0.8) * (ac > 0)
        col = _petal_paint(u, ac, hw, glint, heat, rime=rime)
        # ice: a jagged white crystal rim along the upper edge, and flat facet glints sliding along the petal
        tooth = 1 - np.abs(_frac(u * 70) - 0.5) * 2
        col = mix(col, IC_WHITE, (ac < -0.84 + 0.1 * tooth) * smooth(0.03, 0.12, u) * smooth(0.98, 0.9, u))
        fz = smooth(0.24, 0.32, p) * (1 - smooth(0.5, 0.6, p))
        if fz > 0:
            for k_, (o_, w_) in enumerate(((0.1, 0.022), (0.43, 0.03), (0.74, 0.018))):
                gu = _frac(o_ + p * 0.55)
                dd = np.abs(u + 0.07 * ac - gu) / (w_ * 1.6) + np.abs(ac + 0.25 * k_ - 0.25) / 0.75   # a facet diamond,
                fac = np.clip((1 - dd) * 6, 0, 1)                                                     # pointed both ways
                col = mix(col, IC_WHITE, fac * fz * 0.85)
        alpha = cov * (0.9 + 0.1 * smooth(0.55, 0.9, np.abs(ac)))
        cv.over(alpha, col)
        hl = smooth(0.3, 0.36, p) * (1 - smooth(0.62, 0.7, p))       # hairline cracks set the break up a beat early
        if hl > 0:
            for cp, t0 in cracks:
                d2, _, _ = polyline(cv, cp)
                cv.over(np.clip((0.13 - d2) * cv.S / 0.4 + 0.5, 0, 1) * cov * hl * 0.75, IC_WHITE)
        # frost cracks race out from the vein
        ck = smooth(0.42, 0.6, p)
        if ck > 0:
            for i, (cp, t0) in enumerate(cracks):
                reach = np.clip((ck * 1.5 - (i // 2) * 0.06 - t0 * 0.5) / 0.6, 0, 1)
                if reach <= 0: continue
                d2, u2, _ = polyline(cv, cp)
                m = (u2 <= reach) * cov
                cv.over(np.clip((0.6 - d2) * cv.S / 0.5 + 0.5, 0, 1) * m * 0.8, IC_DEEP)
                cv.over(np.clip((0.24 - d2) * cv.S / 0.5 + 0.5, 0, 1) * m, IC_WHITE)
        cv.outline(IC_INK, 0.75, alpha=0.95)
        # flakes peel off the receding edge, curling (they narrow and widen as they turn) as they drift and fall
        if peel > 0:
            for (fu, sg, k0, ph, sz) in flakes:
                a_ = (peel - k0) / 0.3
                if a_ <= 0 or a_ >= 1: continue
                x, y = at(fu, sg * (1 - k0) * 0.95)
                x += -a_ * 4 + math.sin(ph + a_ * 3) * 1.5; y += sg * a_ * 4 + a_ * a_ * 7
                ang = math.radians(ph * 57 + a_ * 160 * sg)
                Lf = 3.6 * sz; curl = 0.2 + 0.8 * abs(math.cos(ph + a_ * 5))
                fp = [(x - math.cos(ang) * Lf, y - math.sin(ang) * Lf), (x, y + 0.6 * curl), (x + math.cos(ang) * Lf, y + math.sin(ang) * Lf)]
                c, uu, aa = stroke(cv, fp, lambda t: 1.3 * sz * curl * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.9)
                al_ = 1 - smooth(0.55, 1.0, a_)
                fc = mix(mix(IC_HI, IC_MID, smooth(-0.6, 1.0, aa)), IC_PINK, smooth(0.6, 0.95, fu) * 0.7)
                cv.over(np.clip(blur(c, 0.35 * cv.S) * 3, 0, 1) * al_ * 0.85, IC_INK)
                cv.over(c * al_, fc)
        cv.glow(hexc("bfe6ff"), 1.6, 0.4 * (1 - smooth(0.55, 0.9, p)))
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


def _petal_local(cv, cx, cy, ang, L, w, op=1.0, heat=0.0, bend=0.0, sheen=None, pink=1.0):
    """A smooth blade-pointed ice petal from (cx, cy) outward at `ang`: widest at 0.38 of its length, long sharp point,
    bowed by `bend`; painted like the lotus petal (vein, veins, shadow side, pink outer third, white rim, steel outline)."""
    if op <= 0.01 or L < 0.5: return
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    full = cv                                                           # work in the petal's bounding box only (speed)
    ex, ey = cx + c * L, cy + s * L; m = w + abs(bend) * L + 2
    x0 = max(0, int((min(cx, ex) - m) * cv.S)); x1 = min(cv.a.shape[1], int((max(cx, ex) + m) * cv.S) + 1)
    y0 = max(0, int((min(cy, ey) - m) * cv.S)); y1 = min(cv.a.shape[0], int((max(cy, ey) + m) * cv.S) + 1)
    if x1 <= x0 or y1 <= y0: return
    class _V: pass
    cv = _V(); cv.S = full.S; cv.xx = full.xx[y0:y1, x0:x1]; cv.yy = full.yy[y0:y1, x0:x1]
    cv.rgb = full.rgb[y0:y1, x0:x1]; cv.a = full.a[y0:y1, x0:x1]
    rx, ry = cv.xx - cx, cv.yy - cy
    sl = rx * c + ry * s; t = -rx * s + ry * c
    u = sl / max(L, 1e-3)
    t = t - bend * L * np.clip(u, 0, 1) ** 2
    qq = np.clip(u, 0, 1) ** (math.log(0.5) / math.log(0.38))
    hw = w * np.sin(np.pi * qq) ** 1.25
    inside = (u > 0) & (u < 1)
    cov = np.clip((hw - np.abs(t)) * cv.S / 0.6 + 0.5, 0, 1) * inside * (hw > 0.05)
    ring = np.clip((hw + 0.65 - np.abs(t)) * cv.S / 0.6 + 0.5, 0, 1) * inside * (hw > 0.05)
    ac = np.clip(t / np.maximum(hw, 1e-3), -1, 1)
    col = _petal_paint(u, ac, hw, sheen, heat, pink)
    Canvas.over(cv, ring * op, IC_INK); Canvas.over(cv, cov * op * 0.95, col)
    full.rgb[y0:y1, x0:x1] = cv.rgb; full.a[y0:y1, x0:x1] = cv.a


def lotus_bloom(q):
    """The finisher: a crescent slash of clear ice with an ice lotus opening at its middle. The crescent runs thin and
    sharp, bare needle horns at both ends; in the middle ~55% of it, nine petals rise from one shared, cupped base
    (a soft white-gold glow at the receptacle) - five broad outer petals with rose-pink tips behind, four paler inner
    ones in front - each leaning progressively farther out from the centre (the outer pair at ~55 degrees), so the
    silhouette is a cup. The flower comes up as a closed bud just after the cut passes and opens over 2-3 frames,
    tips curling in. After a beat with a sheen across it, the petals are thrown out radially from the heart of the
    flower at varied angles, each with a short tapered streak and two fading ghosts, while the crescent fades."""
    W, H = q["W"], q["H"]; v = q["v"]; out = []
    c_, s_ = W * 0.88, 12.0; R = c_ * c_ / (8 * s_) + s_ / 2; half = math.degrees(math.asin(c_ / 2 / R))
    cx, cy = W * 0.5, H - 14.0 + R - s_
    a0, a1 = 270 - half, 270 + half
    pts = arc_pts(cx, cy, R, a0, a1, 48)
    def on(u, off):
        ang = math.radians(_lerp(a0, a1, u)); rr = R + off
        return cx + rr * math.cos(ang), cy + rr * math.sin(ang), ang
    # (lean from vertical in degrees, length, width, row): back to front - outer pair, then inward, the centre on top
    petals = [(-58, 30.0, 8.0, 0), (58, 30.0, 8.0, 0), (-32, 34.0, 8.2, 0), (32, 34.0, 8.2, 0), (0, 36.0, 8.4, 0),
              (-45, 21.0, 6.4, 1), (45, 21.0, 6.4, 1), (-16, 24.0, 6.6, 1), (16, 24.0, 6.6, 1)]
    hx, hy, hang = on(0.5, 1.5)                                          # the receptacle, on the blade
    up = math.degrees(hang)                                               # straight out from the arc at mid-blade
    r0 = random.Random(530 + v)
    jit = [r0.uniform(-14, 14) for _ in petals]; far = [r0.uniform(0.85, 1.3) for _ in petals]
    tpass = 0.12                                                          # when the cut reaches mid-blade
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        grow = ease_out(min(1, (p + 0.06) / 0.26)); heat = max(0.0, 1 - p / 0.28)
        fly = float(np.clip((p - 0.6) / 0.28, 0, 1))
        sheen = _lerp(-0.2, 1.2, (p - 0.3) / 0.25) if 0.3 < p < 0.55 else None
        bud = smooth(tpass - 0.04, tpass + 0.06, p)                       # the bud rises
        op_ = smooth(tpass + 0.04, tpass + 0.24, p)                       # and opens over 2-3 frames
        def petal(k, lean, L_, w_, row):
            if bud <= 0.01: return
            u = 0.5 + lean / 58.0 * 0.11                                  # bases overlap in one cupped base
            x_, y_, _ = on(u, 1.5 + (0.8 if row else 0.0) - abs(lean) / 58.0 * 0.6)
            a_ = up + lean * (0.18 + 0.82 * op_)                           # closed bud -> open cup
            L0 = L_ * (0.4 + 0.25 * bud + 0.35 * op_)
            wd = w_ * (0.6 + 0.4 * op_)
            cup = -0.09 * (lean / 58.0) * op_                              # tips curl back in toward the centre
            pink = 1.0 if row == 0 else 0.3
            if fly > 0:
                da = a_ + jit[k] * fly; ar = math.radians(da)
                L = L0 * (1 - 0.35 * fly); w2 = wd * (1 - 0.45 * fly)
                dist = L0 * far[k] * (1.0 if row == 0 else 0.85) * (0.45 + 0.55 * abs(lean) / 58.0) * fly
                opa = 1 - smooth(0.86, 0.99, p)
                for g, ga in ((0.55, 0.2), (0.78, 0.4)):
                    gd = dist * g
                    _petal_local(cv, x_ + math.cos(ar) * gd, y_ + math.sin(ar) * gd, da, L * 1.05, w2 * 0.7, opa * ga, 0.7, 0.0, None, pink)
                sx0 = max(L0 * 0.5, dist - L * 0.45); sx1 = dist + L * 0.3
                if sx1 - sx0 > 1.0:
                    cst, _, _ = stroke(cv, [(x_ + math.cos(ar) * sx0, y_ + math.sin(ar) * sx0), (x_ + math.cos(ar) * sx1, y_ + math.sin(ar) * sx1)],
                                       lambda t_: 0.05 + 0.5 * t_ ** 1.5)
                    cv.over(cst * opa * 0.85, IC_WHITE)
                _petal_local(cv, x_ + math.cos(ar) * dist, y_ + math.sin(ar) * dist, da, L, w2, opa, 0.0, cup * (1 - fly), None, pink)
                return
            sh = None
            if sheen is not None: sh = _lerp(-0.2, 1.2, (sheen - u) / 0.12 + 0.5)
            _petal_local(cv, x_, y_, a_, L0, wd, bud, heat * 0.7, cup, sh, pink)
        for k, (lean, L_, w_, row) in enumerate(petals):
            if row == 0: petal(k, lean, L_, w_, row)
        # the crescent blade itself: a thin sharp sliver of clear ice along the arc, bare needle horns
        d, uu, side = polyline(cv, pts)
        hw = 3.0 * crescent_w(uu, 0.5, 0.75) * (1 - smooth(0.66, 0.9, p))
        if grow < 1: hw = hw * smooth(grow, grow - 0.25, uu)
        cov = np.clip((hw - d) * cv.S / 0.6 + 0.5, 0, 1) * (hw > 0.05)
        ac = np.clip(d / np.maximum(hw, 1e-3), 0, 1) * side
        col = mix(IC_WHITE, IC_MID, smooth(-0.2, 1.0, ac))
        col = mix(col, IC_WHITE, heat)
        cr = np.clip((hw + 0.6 - d) * cv.S / 0.6 + 0.5, 0, 1) * (hw > 0.05)
        cv.over(cr, IC_INK); cv.over(cov, col)
        for k, (lean, L_, w_, row) in enumerate(petals):
            if row == 1: petal(k, lean, L_, w_, row)
        # the receptacle: a soft white-gold glow where the petals meet
        rg = bud * (1 - fly) * (0.75 + 0.25 * math.sin(f * 1.7))
        if rg > 0.01:
            dr = np.hypot((cv.xx - hx) / 2.0, cv.yy - hy + 1.5)
            cv.over(np.exp(-(dr / 4.0) ** 2) * 0.7 * rg, hexc("fff1c4"))
            cv.over(np.exp(-(dr / 1.4) ** 2) * 0.9 * rg, IC_WHITE)
        cv.glow(hexc("bfe6ff"), 1.8, 0.4 * (1 - fly))
        cv.fade(1 - smooth(0.92, 1.0, p))
        out.append(cv.frame())
    return out


# ================================================================ S4 기린검 Qilin
QL_DARK, QL_AMB, QL_ORG, QL_GOLD, QL_PALE, QL_WHITE = hexc("4a2206"), hexc("b8650c"), hexc("f09a1c"), hexc("ffc640"), hexc("ffeaa0"), hexc("fffdf2")
QL_TEAL, QL_TEALL, QL_INK = hexc("12c4bc"), hexc("a8fff6"), hexc("4a2206")
QL_GOLDD, QL_GOLDL = QL_AMB, QL_PALE


def _bolt(r_, x0, y0, x1, y1, step=5.0, jit=3.0):
    n = max(2, int(math.hypot(x1 - x0, y1 - y0) / step)); pts = [(x0, y0)]
    nx, ny = -(y1 - y0), (x1 - x0); ln = math.hypot(nx, ny) or 1; nx, ny = nx / ln, ny / ln
    for i in range(1, n):
        t = i / n; j = r_.uniform(-jit, jit)
        pts.append((_lerp(x0, x1, t) + nx * j, _lerp(y0, y1, t) + ny * j))
    pts.append((x1, y1)); return pts


def _draw_bolt(cv, pts, a, core=0.32, glow=1.4):
    d, u, _ = polyline(cv, pts)
    cv.over(np.clip(blur(np.clip((glow - d) * cv.S / 0.8 + 0.5, 0, 1), 0.5 * cv.S) * 1.3, 0, 1) * a * 0.55, QL_TEAL)
    cv.over(np.clip((core + 0.42 - d) * cv.S / 0.6 + 0.5, 0, 1) * a, QL_TEAL)
    cv.over(np.clip((core - d) * cv.S / 0.6 + 0.5, 0, 1) * a, QL_WHITE)


def qilin(q):
    """A golden crescent slash, thick and tapered sharp at both horns: a deep amber-brown outline, an orange-gold body,
    a pale gold outer edge with a white-hot line, faint scale chevrons in its midband. Along its outer edge a mane of
    swept-back blade fins (flames turned to blades), the largest near the leading horn. Bold forked teal lightning
    crackles across it and beyond its edges, struck anew every frame. It tears in from its trailing horn, holds
    crackling, then burns away from the trailing horn (a white-orange ember front), the leading horn last in a flash."""
    W, H = q["W"], q["H"]; v = q["v"]; out = []
    c_, s_ = W * 0.9, 16.8; R = c_ * c_ / (8 * s_) + s_ / 2; half = math.degrees(math.asin(c_ / 2 / R))
    cx, cy = W * 0.5, H - 25.6 + R
    a0, a1 = 270 - half, 270 + half
    pts = arc_pts(cx, cy, R, a0, a1, 64)
    wmax = 8.6
    wid = lambda u: wmax * crescent_w(u, 0.58, 0.8)
    r0 = random.Random(610 + v)
    fins = []
    for i, (fu, Lf) in enumerate(((0.24, 11.0), (0.37, 18.0), (0.5, 24.0), (0.62, 20.0), (0.74, 13.0))):
        fins.append((fu + r0.uniform(-0.015, 0.015), Lf * r0.uniform(0.92, 1.08), r0.uniform(0, 6)))
    def on(u, off):                                     # a point on the crescent: off > 0 inward (down), in units
        ang = math.radians(_lerp(a0, a1, u)); rr = R - off
        return cx + rr * math.cos(ang), cy + rr * math.sin(ang), ang
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H); r_ = random.Random(700 + 31 * f + v)
        grow = ease_out(min(1, (p + 0.05) / 0.2)); heat = max(0.0, 1 - p / 0.28)
        burn = smooth(0.42, 0.9, p) * 1.15
        body = Canvas(W, H)
        d, u, side = polyline(body, pts)
        hw = wid(u)
        if grow < 1: hw = hw * np.clip((grow - u) / 0.3, 0, 1)
        cov = np.clip((hw - d) * cv.S / 0.6 + 0.5, 0, 1) * (hw > 0.05)
        ac = np.clip(d / np.maximum(hw, 1e-3), 0, 1) * side
        # the fins: swept-back blades rising off the outer edge (they share the body's outline)
        fcov = np.zeros_like(cov); facr = np.zeros_like(cov); tips = []
        for (fu, Lf, ph) in fins:
            if fu > grow - 0.15: continue
            g = smooth(fu * 0.2, fu * 0.2 + 0.18, p)
            if Lf * g < 2.0: continue
            x0_, y0_, ang = on(fu, -wid(fu) * 0.6)
            tx, ty = -math.sin(ang), math.cos(ang)               # tangent (direction of travel)
            nx, ny = math.cos(ang), math.sin(ang)                # outward normal is -n (up)
            L = Lf * g * (1 + 0.08 * math.sin(f * 1.7 + ph))
            wv = lambda t: 0.6 * math.sin(t * 5.0 + f * 1.3 + ph) * t * (1 - t) * 4      # a flame's flicker
            for sub, (ls, sw, lag) in enumerate(((1.0, 1.0, 0.0), (0.55, 0.7, 0.35))):    # a tongue and a lesser one
                Ls = L * ls
                fp = [(x0_ - tx * (Ls * (0.15 * t + 0.85 * t * t) + lag * 4) + nx * (Ls * (1.05 * t - 0.4 * t * t) + wv(t)),
                       y0_ - ty * (Ls * (0.15 * t + 0.85 * t * t) + lag * 4) + ny * (Ls * (1.05 * t - 0.4 * t * t) + wv(t))) for t in np.linspace(0, 1, 11)]
                c2, u2, a2 = stroke(body, fp, lambda t: (1.0 + 0.1 * Lf) * sw * (1 - t) ** 1.3)
                if sub == 0: tips.append((fu, fp[-1]))
                fcov = np.maximum(fcov, c2); facr = np.where(c2 > 0.5, a2, facr)
        allc = np.maximum(cov, fcov * (cov < 0.5))
        if burn > 0:
            fr = burn + (noise(cv.xx * 0.15, cv.yy * 0.25, 61) - 0.5) * 0.1
            ub = np.clip((cv.xx - pts[0][0]) / (pts[-1][0] - pts[0][0]), 0, 1)
            allc = allc * smooth(fr - 0.01, fr + 0.04, ub)
            ember = np.exp(-((ub - fr - 0.04) / 0.03) ** 2)
            # hard chipped notches bitten into the edges just ahead of the burn front
            for k_, (dn, sg, wn, dp) in enumerate(((0.05, -1, 0.035, 1.05), (0.11, 1, 0.028, 0.9), (0.18, -1, 0.022, 0.75))):
                un = burn + 0.04 + dn
                if un > 0.97: continue
                e_ = 1 + sg * ac                                         # 0 at the chipped edge, 2 at the far edge
                hard = smooth(0.0, 0.06, burn) * smooth(0.97, 0.9, un)
                notch = (np.abs(ub - un) < wn * hard * (1 - e_ / dp)) & (cov > 0.05)
                allc = allc * (~notch)
                ember = np.maximum(ember, (np.abs(np.abs(ub - un) - wn * hard * (1 - e_ / dp)) < 0.006) * (e_ < dp) * 0.8)
        else: ember = np.zeros_like(cov)
        # colour: outer pale gold with a white-hot line, orange-gold midband, deep amber inner side
        col = mix(QL_PALE, QL_GOLD, smooth(-0.75, -0.35, ac))
        col = mix(col, hexc("ffc93c"), smooth(-0.35, 0.05, ac))              # yellow-gold midtones
        col = mix(col, QL_ORG, smooth(0.35, 0.72, ac))                       # orange only in the shadow band
        col = mix(col, QL_AMB, smooth(0.7, 1.0, ac))
        col = mix(col, QL_WHITE, np.exp(-((ac + 0.62) / 0.12) ** 2) * 0.9)
        # faint gold scales over the midband and inner side
        sy = cv.yy / 2.6; row = np.floor(sy); sx = cv.xx / 3.4 + 0.5 * (row % 2)
        sr = np.hypot(_frac(sx) - 0.5, (_frac(sy) - 0.05) * 1.25)
        scl = np.clip(1 - np.abs(sr - 0.5) * 9, 0, 1) * (_frac(sy) > 0.05)
        col = mix(col, QL_PALE, scl * smooth(-0.35, 0.0, ac) * smooth(0.95, 0.5, ac) * 0.55)
        col = mix(col, QL_AMB, np.clip(1 - np.abs(sr - 0.6) * 9, 0, 1) * smooth(-0.2, 0.1, ac) * smooth(0.95, 0.5, ac) * 0.35)
        # the white-hot flame core: a long streak tapering into both horns
        core = np.exp(-((ac + 0.12) / (0.17 + 0.05 * np.sin(u * 23 - f * 2.1))) ** 2) * smooth(0.08, 0.3, u) * smooth(0.97, 0.72, u)
        col = mix(col, QL_PALE, np.clip(core * 1.6, 0, 1) * 0.8)
        col = mix(col, QL_WHITE, smooth(0.45, 0.85, core))
        fcol = mix(QL_PALE, QL_GOLD, smooth(-0.4, 0.5, facr))
        fcol = mix(fcol, QL_ORG, smooth(0.5, 1.0, facr) * 0.7)
        fcol = mix(fcol, QL_WHITE, np.clip(1 - np.abs(facr + 0.15) / 0.35, 0, 1) * 0.9)
        col = np.where((cov < 0.5)[..., None], fcol, col)
        col = mix(col, QL_WHITE, heat * (1 - np.abs(ac)) * (cov > 0.5))
        col = mix(col, QL_PALE, np.clip(ember * 1.1, 0, 1))
        cv.over(allc, col)
        cv.outline(QL_DARK, 0.75, alpha=1.0)
        # bold forked teal bolts across and beyond the edges
        lit = smooth(0.0, 0.1, p) * (1 - smooth(0.8, 0.93, p))
        if lit > 0:
            # one long bolt running the length of the blade just over its back, arcing off the leading tip
            ua = max(0.3, burn + 0.08) + r_.uniform(0, 0.1); ue = min(grow, 1.0)
            if ue - ua > 0.12:
                base = [on(uu_, -wid(uu_) - 1.5 - 2.5 * math.sin(math.pi * (uu_ - ua) / (ue - ua)))[:2] for uu_ in np.linspace(ua, ue, 14)]
                if grow >= 1:
                    tx_, ty_ = -math.sin(math.radians(a1)), math.cos(math.radians(a1)); ex_, ey_ = on(1.0, 0)[:2]
                    base += [(ex_ + tx_ * k_ * 3.2 - ty_ * k_ * k_ * 0.35, ey_ + ty_ * k_ * 3.2 + tx_ * k_ * k_ * 0.35) for k_ in (1, 2, 3)]
                main = [base[0]]
                for (xa_, ya_), (xb_, yb_) in zip(base[:-1], base[1:]):
                    main += _bolt(r_, xa_, ya_, xb_ + r_.uniform(-1, 1), yb_ + r_.uniform(-1.5, 1.5), 1.8, 1.6)[1:]
                _draw_bolt(cv, main, lit, 0.4, 1.7)
                k = r_.randrange(3, len(main) - 3); fx, fy = main[k]
                _draw_bolt(cv, _bolt(r_, fx, fy, fx + r_.uniform(4, 9), fy - r_.uniform(3, 6), 2.2, 1.2), lit, 0.24, 1.0)
            # one bolt jumping between two fin tips
            live = [t_ for fu_, t_ in tips if fu_ > burn + 0.05]
            if len(live) >= 2:
                i_ = r_.randrange(len(live) - 1); (xa, ya), (xb, yb) = live[i_], live[i_ + 1]
                xm, ym = (xa + xb) / 2, min(ya, yb) - r_.uniform(1.5, 4)
                _draw_bolt(cv, _bolt(r_, xa, ya, xm, ym, 2.2, 1.1) + _bolt(r_, xm, ym, xb, yb, 2.2, 1.1)[1:], lit, 0.28, 1.2)
        fl = math.exp(-((p - 0.82) / 0.06) ** 2)
        if fl > 0.05:
            hx, hy, _ = on(0.9, 0)
            _flash(cv, hx, hy, 6 * fl + 2, fl)
        cv.glow(hexc("ffb43a"), 1.6, 0.45 * (1 - smooth(0.6, 0.9, p)))
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


def _hoofprint(cv, px, py, R, ang, st, cool, crk, seed, op=1.0):
    """One cloven hoof print scorched flat into the ground at (px, py), toes pointing along `ang` (degrees), seen low
    (about 2:1). Two cloven toes - each a teardrop with a rounded heel and a pointed toe tip - splay either side of a
    true wedge of open ground (hairline at the heel, ~3-4 px at the toes), so the whole print is heart-shaped; two
    short slanted dewclaw dashes sit behind. It is a hollow scorch, not a solid shape: a dark char rim, a lighter
    translucent centre and ember-orange cracks inside. `st` stamps it (molten gold at first), `cool` chars it, `crk`
    breaks it apart, `op` fades it. Returns the two toe tips."""
    if st <= 0.01 or op <= 0.01: return []
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    sc_ = 0.8 + 0.2 * st
    L, Wm, gt, gh = 1.7 * R * sc_, 0.62 * R * sc_, 0.42 * R * sc_, 0.06 * R * sc_
    pad = 2.0
    x0 = max(0, int((px - L * 0.75 - pad) * cv.S)); x1 = min(cv.a.shape[1], int((px + L * 0.6 + pad) * cv.S) + 1)
    y0 = max(0, int((py - gt - Wm * 1.4 - pad) * cv.S)); y1 = min(cv.a.shape[0], int((py + gt + Wm * 1.4 + pad) * cv.S) + 1)
    xx, yy = cv.xx[y0:y1, x0:x1], cv.yy[y0:y1, x0:x1]
    rx, ry = xx - px, yy - py
    al = rx * c + ry * s; b = -rx * s + ry * c                       # along (toward the toes) and across
    t = (al + L * 0.5) / L                                           # 0 at the heel, 1 at the toe tip
    tc = np.clip(t, 0, 1)
    g = gh + (gt - gh) * tc ** 1.3                                        # the wedge of open ground
    wd = Wm * 1.5 * tc ** 0.4 * (1 - tc) ** 0.75                    # rounded heel, pointed toe
    ab_ = np.abs(b)
    ed = np.minimum(ab_ - g, g + wd - ab_)                           # inside > 0 (screen units)
    ed = np.minimum(ed, np.minimum(t, 1 - t) * L * 0.6)
    a_ = st * op
    cov = np.clip(ed * cv.S / 0.5 + 0.5, 0, 1) * (wd > 0.05)
    depth = np.clip(ed / np.maximum(wd * 0.5, 0.3), 0, 1)            # 0 at the rim, 1 in the middle
    gap = np.ones_like(cov)
    if crk > 0:
        nc = noise(xx * 0.5, yy * 0.9, seed)
        gap = (np.abs(nc - 0.5) > crk * 0.14).astype(float)
    # hot: molten gold rim, pale-gold centre; cooled: char rim, a lighter warm centre, ember cracks
    rimc = mix(QL_ORG, hexc("1c0c03"), cool)
    midc = mix(QL_GOLD, hexc("8a4a14"), cool)
    rim = 1 - smooth(0.2, 0.45, depth)
    nv = noise(xx * 0.45, yy * 0.8, seed + 7)
    ember = np.clip(1 - np.abs(nv - 0.5) / 0.045, 0, 1) * smooth(0.3, 0.6, depth) * (1 - crk)
    col = mix(midc, rimc, rim)
    col = mix(col, mix(QL_ORG, QL_GOLD, 0.35), ember * cool)
    alpha = cov * (rim + (1 - rim) * (0.5 - 0.22 * cool) + ember * cool * 0.6)
    sub = type("V", (), {})(); sub.rgb = cv.rgb[y0:y1, x0:x1]; sub.a = cv.a[y0:y1, x0:x1]
    Canvas.over(sub, np.clip(alpha, 0, 1) * gap * a_, col)
    for sg in (-1, 1):                                              # dewclaws: short slanted dashes behind
        cxd, cyd = -L * 0.5 - 0.22 * R, sg * (gh + 0.2 * R)
        dxl, dyl = -0.92, sg * 0.4
        qx, qy = al - cxd, b - cyd
        tt = np.clip(qx * dxl + qy * dyl, -0.07 * R, 0.07 * R)
        dd = np.hypot(qx - dxl * tt, qy - dyl * tt) - 0.45
        Canvas.over(sub, np.clip(-dd * cv.S / 0.5 + 0.5, 0, 1) * a_ * gap, rimc)
    cv.rgb[y0:y1, x0:x1] = sub.rgb; cv.a[y0:y1, x0:x1] = sub.a
    toes = []
    for sg in (-1, 1):
        la, lb = L * 0.36, sg * (gt * 0.9 + Wm * 0.25)
        toes.append((px + la * c - lb * s, py + la * s + lb * c))
    return toes


def qilin_hoof(q):
    """The qilin's stride (finisher): a low golden crescent slash skimming the ground, thin and sharp at both horns, a
    white-hot upper edge and teal lightning crackling along its lower edge. As it passes, three burning cloven hoof
    prints stamp into its path (each with a flat ground flash), toes pointing the way it runs, flames rising off the
    toes and leaning back as if at a gallop. The blade thins away from its trailing horn; the prints burn on, cool to a
    char with ember cracks, then break apart and fade."""
    W, H = q["W"], q["H"]; v = q["v"]; out = []
    x0, x1 = 4.0, W - 4.0
    yc = lambda u: H * 0.5 - 9.0 * math.sin(math.pi * u)
    pts = [(_lerp(x0, x1, u), yc(u)) for u in np.linspace(0, 1, 48)]
    wfn = lambda u: 4.6 * crescent_w(u, 0.6, 0.8)
    Rp = 9.0
    prints = [(0.24, 0.05, 1), (0.5, 0.11, 2), (0.76, 0.17, 3)]       # (u, stamp time, seed)
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H); r_ = random.Random(1200 + 17 * f + v)
        grow = ease_out(min(1, (p + 0.06) / 0.24)); heat = max(0.0, 1 - p / 0.3)
        thin = smooth(0.52, 0.93, p)
        pop = 1 - smooth(0.52, 0.72, p)                              # prints fade before the cut does
        # prints (under the blade): stamp as the blade passes, burn, cool to char, crack
        toes_all = []
        for i, (pu, t0, sd) in enumerate(prints):
            if grow < pu: continue
            stp = ease_out(min(1, (p - t0) / 0.1)) if p > t0 else 0.0
            if stp <= 0: continue
            px_, py_ = _lerp(x0, x1, pu), yc(pu) + 17.0 + (1.5 if i % 2 else -1.0)
            fl2 = max(0.0, 1 - (p - t0) / 0.18)
            if fl2 > 0:                                              # a flat ground flash, wider than the print
                rf = Rp * (1.3 + 1.2 * (1 - fl2))
                de = np.hypot(cv.xx - px_, (cv.yy - py_ - 2) * 3.0) - rf
                cv.over(np.clip(-de / (Rp * 1.2), 0, 1) ** 0.6 * np.clip((0.5 - de) * cv.S / 0.6 + 0.5, 0, 1) * fl2 * 0.45, QL_PALE)
                cv.over(np.clip((0.7 * fl2 + 0.2 - np.abs(de)) * cv.S / 0.6 + 0.5, 0, 1) * fl2, QL_TEALL)
            age = p - t0; cool = smooth(0.08, 0.26, age); crk = smooth(0.36, 0.56, age)
            toes_all.append((_hoofprint(cv, px_, py_, Rp, 0.0, stp, cool, crk, 70 + sd * 11 + v, pop), age))
        # the blade
        d, u, side = polyline(cv, pts)
        lo = thin * 1.05
        if lo > 0.02:                                                # its scorch: a hot seam left where it has passed
            sa = 0.85 * (1 - smooth(0.8, 0.97, p))
            sw = 0.55 * smooth(lo + 0.02, lo - 0.25, u) * smooth(0.02, 0.12, u)
            scov = np.clip((sw - d) * cv.S / 0.6 + 0.5, 0, 1) * (sw > 0.05) * (u < lo + 0.02)
            cv.over(np.clip((sw + 0.5 - d) * cv.S / 0.6 + 0.5, 0, 1) * (sw > 0.05) * (u < lo + 0.02) * sa * 0.8, QL_DARK)
            cv.over(scov * sa, mix(QL_GOLD, QL_ORG, smooth(lo, lo - 0.3, u)))
        hw = wfn(u) * (1 - 0.75 * thin)
        if grow < 1: hw = hw * smooth(grow, grow - 0.3, u)
        cov = np.clip((hw - d) * cv.S / 0.6 + 0.5, 0, 1) * (hw > 0.05) * smooth(lo - 0.02, lo + 0.06, u)
        ac = np.clip(d / np.maximum(hw, 1e-3), 0, 1) * side
        col = mix(QL_PALE, QL_GOLD, smooth(-0.7, -0.2, ac))
        col = mix(col, hexc("ffc93c"), smooth(-0.2, 0.3, ac))
        col = mix(col, QL_ORG, smooth(0.4, 0.95, ac))
        col = mix(col, QL_WHITE, np.exp(-((ac + 0.55) / 0.16) ** 2) * 0.95)
        col = mix(col, QL_WHITE, heat * (1 - np.abs(ac)))
        blade = Canvas(W, H); blade.over(cov, col); blade.outline(QL_DARK, 0.6, alpha=1.0)
        cv.over(blade.a, blade.rgb)
        # teal lightning along the lower (ground) edge
        lit = smooth(0.0, 0.08, p) * (1 - smooth(0.66, 0.82, p))
        if lit > 0:
            ua, ue = max(lo + 0.05, 0.05), min(grow, 0.98)
            if ue - ua > 0.1:
                base = [(_lerp(x0, x1, uu_), yc(uu_) + float(wfn(np.array(uu_))) * (1 - 0.75 * thin) + 1.2) for uu_ in np.linspace(ua, ue, 10)]
                main = [base[0]]
                for (xa_, ya_), (xb_, yb_) in zip(base[:-1], base[1:]):
                    main += _bolt(r_, xa_, ya_, xb_, yb_ + r_.uniform(-1.2, 1.2), 1.8, 1.4)[1:]
                _draw_bolt(cv, main, lit, 0.36, 1.5)
                k = r_.randrange(2, len(main) - 2); fx, fy = main[k]
                _draw_bolt(cv, _bolt(r_, fx, fy, fx - r_.uniform(4, 8), fy + r_.uniform(3, 6), 2.0, 1.1), lit, 0.22, 1.0)
        # short upward flickers off the toes while the prints are hot
        for toes, age in toes_all:
            fl = smooth(0.0, 0.06, age) * (1 - smooth(0.2, 0.32, age)) * pop
            if True: continue
            for k, (tx_, ty_) in enumerate(toes):
                h_ = (2.6 + 1.4 * abs(math.sin(f * 2.3 + k * 1.7 + tx_))) * fl
                tp = [(tx_ + 0.5 * math.sin(f * 3.1 + k + t * 4) * t, ty_ - 0.5 - h_ * t) for t in np.linspace(0, 1, 5)]
                tc, _, _ = stroke(cv, tp, lambda uu: 0.75 * (1 - uu) ** 0.8)
                cv.over(tc * fl, mix(QL_PALE, QL_GOLD, 0.3))
        cv.glow(hexc("ffb43a"), 1.5, 0.4 * (1 - thin))
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


def _flash(cv, x, y, r, a):
    dx, dy = np.abs(cv.xx - x), np.abs(cv.yy - y)
    ray = np.maximum(np.clip(1 - dx / (r * 1.25), 0, 1) * np.clip(1 - dy / 0.6, 0, 1), np.clip(1 - dy / r, 0, 1) * np.clip(1 - dx / 0.6, 0, 1))
    cv.over(np.clip(ray * 1.3, 0, 1) * a, QL_TEALL)
    cv.over(disc(cv, x, y, r * 0.3) * a, QL_WHITE)


# ================================================================ S5 구미검 Nine Tails
NT_WHITE, NT_CYAN, NT_BLUE, NT_COB, NT_IND = hexc("ffffff"), hexc("bff3ff"), hexc("4f86ff"), hexc("2a44d8"), hexc("1a1a7a")
NT_VIO, NT_VIOL, NT_INK = hexc("9a3fe6"), hexc("dcaaff"), hexc("0e0a36")
NT_PALE, NT_DEEP = NT_CYAN, NT_COB


def _foxflame(cv, x, y, r, a, ph, vio=0.0, curl=1.0, tongue=True):
    """A foxfire wisp from its foot at (x, y): a flame that swells just above a narrow foot and rises into a long thin
    tip hooking over at the end, a lesser tongue licking off its side; white heart, blue body, the tip purple; a soft
    cobalt glow (no ink: it is light)."""
    if a <= 0.01 or r < 0.3: return
    sgn = 1 if math.sin(ph * 0.7) >= 0 else -1
    def path(x0, y0, hd, Ln, cu, n=12):
        P = [(x0, y0)]; px, py = x0, y0
        for i in range(1, n + 1):
            t = i / n; hd += cu * 0.75 * t ** 2.2 * sgn + 0.12 * math.sin(ph * 1.7 + t * 5) * t
            px += math.cos(hd) * Ln / n; py += math.sin(hd) * Ln / n; P.append((px, py))
        return P
    hd = -math.pi / 2 + 0.2 * math.sin(ph)
    pts = path(x, y, hd, r * 4.6 * (1 + 0.08 * math.sin(ph * 2.3)), curl)
    side = path(pts[3][0] - sgn * r * 0.3, pts[3][1], hd - sgn * 0.5, r * 2.0, -curl * 0.6, 7)
    wmain = lambda uu: r * np.sin(np.pi * np.clip(uu / 0.5, 0, 1) * 0.5 + 0.0) ** 0.5 * (1 - uu) ** 1.1 * (0.55 + 0.45 * smooth(0, 0.2, uu))
    c, u, ac = stroke(cv, pts, wmain)
    if tongue: c2, u2, ac2 = stroke(cv, side, lambda uu: r * 0.45 * np.clip(uu / 0.15, 0, 1) ** 0.5 * (1 - uu) ** 1.2)
    else: c2, u2, ac2 = np.zeros_like(c), u, ac
    if not (c.any() or c2.any()): return
    allc = np.maximum(c, c2)
    uu = np.where(c >= c2, u, 0.3 + 0.7 * u2); aa = np.where(c >= c2, ac, ac2)
    col = mix(NT_BLUE, NT_CYAN, smooth(1.0, 0.45, np.abs(aa)))
    col = mix(col, NT_WHITE, smooth(0.7, 0.15, np.abs(aa)) * smooth(0.55, 0.15, uu))
    col = mix(col, mix(hexc("7a2ee0"), hexc("c08cff"), smooth(1.0, 0.3, np.abs(aa)) * 0.5), smooth(0.45, 0.62, uu))
    cv.over(np.clip(blur(allc, 0.6 * cv.S) * 1.5, 0, 1) * a * 0.7, NT_COB)
    cv.over(allc * a, col)


def _stroke2(cv, pts, wfn, extra=0.7, soft=0.6):
    """stroke() and its outline ring in one pass: (cov, ring, u, across)."""
    d, u, side = polyline(cv, pts)
    hw = np.maximum(wfn(u), 0)
    ok = hw > 0.05
    cov = np.clip((hw - d) * cv.S / soft + 0.5, 0, 1) * ok
    ring = np.clip((hw + extra - d) * cv.S / soft + 0.5, 0, 1) * ok
    return cov, ring, u, np.clip(d / np.maximum(hw, 1e-6), 0, 1) * side


def ninetails(q):
    """A fox's tail of foxfire laid along the cut: a short root swelling at once into a fat, bushy plume built of four
    overlapping fire-licks (each its own pointed flame, outlined, the next one laid over it), narrowing to a long
    brush-tip point that flicks up. Inside each lick, blue-white flame strata stream toward the tip around a white-hot
    core; the last third burns violet. Behind it a ghost of a second tail follows, offset and faint. It sweeps in, the
    licks waver as it hangs, then it burns from the root toward the tip, the burnt part loosing curling foxfire wisps."""
    W, H = q["W"], q["H"]; v = q["v"]; out = []
    r_ = random.Random(880 + v)
    turn = math.radians((78, 66, 90)[v % 3])
    # the spine: integrated heading - a low sweep that dips, then curls hard upward into the brush tip
    n_ = 200; hd = math.radians(4); px, py = 0.0, 0.0; tab = [(px, py)]
    for i in range(1, n_ + 1):
        t = i / n_
        h = math.radians(4) - math.radians(10) * math.sin(math.pi * min(1, t / 0.5)) - turn * smooth(0.5, 1.0, t) ** 1.6
        px += math.cos(h); py += math.sin(h); tab.append((px, py))
    tab = np.asarray(tab); xs, ys = tab[:, 0], tab[:, 1]
    sc = (W - 10) / (xs.max() - xs.min()); x_off = 4 - xs.min() * sc; y_off = H - 16 - ys[:n_ // 2].max() * sc
    tab = np.stack([xs * sc + x_off, ys * sc + y_off], 1)
    def spine(u):
        fi = min(n_ - 1e-3, max(0.0, u * n_)); i = int(fi); fr_ = fi - i
        x, y = tab[i] * (1 - fr_) + tab[i + 1] * fr_
        return float(x), float(y)
    SP = [spine(u) for u in np.linspace(0, 1, 18)]
    hmax = 8.6
    env = lambda u: hmax * smooth(0.0, 0.42, u) ** 1.5 * np.clip((1 - u) / 0.66, 0, 1) ** 1.7     # the tail's envelope
    licks = [(0.0, 0.5, 0.18, -1), (0.12, 0.7, -0.22, 1), (0.3, 0.86, 0.16, -1), (0.48, 1.0, -0.06, 1)]
    wisps = [(r_.uniform(0.05, 0.85), r_.uniform(-0.6, 0.6), r_.uniform(0.8, 1.25), r_.uniform(0, 6)) for _ in range(10)]
    def lick_pts(a, b, o, sg, wob, g=1.0):
        P = []
        for t in np.linspace(0, 1, 7):
            uu = _lerp(a, b, t); x, y = spine(uu)
            x2, y2 = spine(min(1, uu + 0.01)); tx, ty = x2 - x, y2 - y; ln = math.hypot(tx, ty) or 1
            nx, ny = -ty / ln, tx / ln
            off = (o + sg * 0.8 * t ** 2.0 + wob * math.sin(t * 3.0)) * float(env(np.array(min(uu, 0.8)))) if b < 1 else (o + wob * 0.3 * math.sin(t * 3)) * float(env(np.array(uu)))
            if g < 1: off *= float(smooth(g, g - 0.3, uu)) ** 0.9
            P.append((x + nx * off, y + ny * off))
        return P
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        grow = ease_out(min(1, (p + 0.05) / 0.22)); heat = max(0.0, 1 - p / 0.28)
        lo = smooth(0.45, 0.92, p) * 1.04
        # the ghost tail behind
        ga = 0.34 * smooth(0.1, 0.28, p) * (1 - smooth(0.5, 0.72, p))
        if ga > 0:                                                         # the ghost of a second tail, behind
            gp = [(x * 0.94 + 1, y - 7 - 3 * math.sin(i / 17 * 3.1)) for i, (x, y) in enumerate(SP)]
            gc, gr, gu, gac = _stroke2(cv, gp, lambda uu: env(uu) * 0.62 * (uu <= grow), 0.5)
            gcol = mix(mix(NT_COB, NT_BLUE, smooth(0.8, 0.0, np.abs(gac))), NT_VIO, smooth(0.55, 0.85, gu) * 0.7)
            cv.over(gr * ga, NT_IND); cv.over(gc * ga, gcol)
        for li in range(len(licks) - 1, -1, -1):
            a, b, o, sg = licks[li]
            if a > grow: continue
            wob = 0.06 * math.sin(f * 1.3 + li * 1.9)
            lp = lick_pts(a, b, o, sg, wob, grow)
            span = b - a
            def wfn(t, a=a, span=span, b=b):
                uu = a + t * span
                base = env(uu) * (0.95 if b < 1 else 0.85) * (smooth(grow, grow - 0.3, uu) ** 0.9 if grow < 1 else 1.0)
                if lo > 0: base = base * smooth(lo, lo + 0.2, uu) ** 0.9         # the burnt end tapers to a point
                return base * (np.clip(t / 0.12, 0, 1) ** 0.5 if a > 0 else 1.0) * np.clip((1 - t) / 0.55, 0, 1) ** (1.3 if b < 1 else 1.0)
            c, cr, t_, ac = _stroke2(cv, lp, wfn, 0.8, 1.1)
            uu = a + t_ * span
            m = (uu <= grow) * smooth(lo, lo + 0.012, uu - 0.05 * np.abs(ac))
            c = c * m
            cr = cr * m
            # strata: wavy bands streaming along the lick, a white-hot core
            band = np.abs(ac) + 0.08 * np.sin(t_ * 14 - f * 1.4 + li)          # graded flame tones, soft-edged
            col = mix(NT_WHITE, NT_CYAN, smooth(0.0, 0.32, band))
            col = mix(col, hexc("8cc4ff"), smooth(0.22, 0.5, band))
            col = mix(col, NT_BLUE, smooth(0.42, 0.72, band))
            col = mix(col, NT_COB, smooth(0.66, 0.95, band))
            col = mix(col, NT_IND, smooth(0.88, 1.0, np.abs(ac)) * 0.5)
            vio = smooth(0.55, 0.85, uu)
            vcol = mix(mix(hexc("c49cff"), NT_VIO, smooth(0.1, 0.45, band)), hexc("4a18a0"), smooth(0.55, 1.0, band))
            col = mix(col, vcol, vio * 0.9)
            col = mix(col, NT_WHITE, heat * smooth(0.8, 0.2, np.abs(ac)) * smooth(0.04, 0.2, uu) * smooth(grow, grow - 0.2, uu))
            if lo > 0: col = mix(col, mix(NT_VIO, NT_COB, 0.5), smooth(lo + 0.06, lo + 0.01, uu - 0.05 * np.abs(ac)) * 0.85)
            cv.over(cr * 0.55, NT_COB)
            cv.over(c, col)
        # the white-hot core streak down the spine
        cc, cu, _ = stroke(cv, SP, lambda uu: 0.85 * np.sin(np.pi * np.clip((uu - 0.08) / 0.72, 0, 1)) ** 0.8)
        cc = cc * np.clip((grow - cu) / 0.12, 0, 1) * smooth(lo + 0.08, lo + 0.12, cu) * (cu < 0.8) * (smooth(0.03, 0.1, cu) if lo <= 0 else 1)
        cv.over(cc * 0.9, NT_WHITE)
        cv.outline(NT_INK, 0.6, alpha=0.9)
        # fire licks off the top edge: laid back nearly along the blade, a new shape every frame, forked, breaking
        # up into flecks and fading out toward their tips (no outline of their own)
        for j, (tu_, Lt_, t0_) in enumerate(((0.2, 18.0, 0.04), (0.32, 26.0, 0.09), (0.45, 21.0, 0.14), (0.57, 14.0, 0.19))):
            rise = ease_out(float(np.clip((p - t0_) / 0.16, 0, 1)))
            if tu_ > grow - 0.05 or lo > tu_ - 0.04 or rise <= 0.15: continue
            rf = random.Random(4000 + f * 37 + j * 11 + v)
            bx_, by_ = spine(tu_); x2_, y2_ = spine(tu_ + 0.01); tx_, ty_ = x2_ - bx_, y2_ - by_; ln_ = math.hypot(tx_, ty_) or 1
            tx_, ty_ = tx_ / ln_, ty_ / ln_; nx_, ny_ = ty_, -tx_                       # n points up (outer side)
            e_ = float(env(np.array(tu_))); bx_ += nx_ * e_ * 0.8; by_ += ny_ * e_ * 0.8
            Lt = Lt_ * rise * rf.uniform(0.72, 1.12)
            lift = rf.uniform(0.3, 0.48); wig = rf.uniform(-0.12, 0.12); ph_ = rf.uniform(0, 6.28)
            def P_(t, Lt=Lt, lift=lift, wig=wig, ph_=ph_, bx_=bx_, by_=by_, tx_=tx_, ty_=ty_, nx_=nx_, ny_=ny_):
                up = Lt * (lift * t - 0.1 * t * t) + Lt * wig * math.sin(3.5 * t + ph_) * t
                back = Lt * (0.9 * t + 0.15 * t * t)
                return (bx_ + nx_ * up - tx_ * back, by_ + ny_ * up - ty_ * back)
            tp_ = [P_(t) for t in np.linspace(0, 1, 8)]
            tf = rf.uniform(0.4, 0.6); fx_, fy_ = P_(tf); Lb = Lt * rf.uniform(0.3, 0.5)  # the fork, off the top side
            bp_ = [(fx_ + (nx_ * (0.55 * t) - tx_ * (0.8 * t)) * Lb, fy_ + (ny_ * (0.55 * t) - ty_ * (0.8 * t)) * Lb) for t in np.linspace(0, 1, 5)]
            allp = tp_ + bp_
            xs_ = [x for x, _ in allp]; ys_ = [y for _, y in allp]               # drawn in a small patch (speed)
            ox, oy = int(max(0, min(xs_) - 5)), int(max(0, min(ys_) - 5))
            pw, ph2 = int(min(W, max(xs_) + 6)) - ox, int(min(H, max(ys_) + 6)) - oy
            if pw < 2 or ph2 < 2: continue
            sub = Canvas(pw, ph2)
            wb = 0.1 * e_ + 1.0
            c_t, u_t, a_t = stroke(sub, [(x - ox, y - oy) for x, y in tp_], lambda t: wb * (0.55 + 0.45 * (1 - t)) * (1 - t) ** 0.7)
            c_b, u_b, a_b = stroke(sub, [(x - ox, y - oy) for x, y in bp_], lambda t: wb * 0.55 * (1 - tf) * (1 - t) ** 1.1)
            uu_ = np.where(c_b > c_t, tf + u_b * (1 - tf), u_t); aa_ = np.where(c_b > c_t, a_b, a_t)
            cc_ = np.maximum(c_t, c_b)
            nz = noise(sub.xx * 0.7 + f * 3.3 + j * 5, sub.yy * 0.7 - f * 2.1, 90 + j)
            brk = smooth(0.12 + 0.55 * uu_, 0.26 + 0.55 * uu_, nz)                   # breaks into flecks toward the tip
            fade = smooth(0.0, 0.12, uu_) * (1 - 0.85 * smooth(0.55, 1.0, uu_))
            colt = mix(NT_WHITE, NT_CYAN, smooth(0.0, 0.3, np.abs(aa_) * 0.7 + uu_))
            colt = mix(colt, NT_BLUE, smooth(0.3, 0.7, np.abs(aa_) * 0.8 + uu_ * 0.4))
            colt = mix(colt, mix(hexc("c49cff"), NT_VIO, smooth(0.2, 0.8, np.abs(aa_))), smooth(0.35, 0.7, uu_))
            sub.over(cc_ * fade * np.maximum(brk, smooth(0.62, 0.35, uu_)), colt)
            S_ = cv.S; ys2, xs2 = slice(oy * S_, oy * S_ + sub.a.shape[0]), slice(ox * S_, ox * S_ + sub.a.shape[1])
            cv.rgb[ys2, xs2] = mix(cv.rgb[ys2, xs2], sub.rgb, sub.a / np.maximum(sub.a + cv.a[ys2, xs2] * (1 - sub.a), 1e-6))
            cv.a[ys2, xs2] = sub.a + cv.a[ys2, xs2] * (1 - sub.a)
        cv.glow(hexc("5f8cff"), 2.0, 0.45 * (1 - smooth(0.7, 0.95, p)))
        # foxfire wisps loosed from the burnt stretch
        for (wu, wa, ws, wph) in wisps:
            if lo <= wu: continue
            k = min(1.0, (lo - wu) / 0.4)
            x, y = spine(wu)
            x += math.sin(wph + k * 4) * 2.5 - k * 4; y += wa * 5 - k * 13 * ws
            ox, oy = int(max(0, min(W - 24, x - 12))), int(max(0, min(H - 24, y - 20)))   # in a 24x24 patch
            sub = Canvas(24, 24)
            _foxflame(sub, x - ox, y - oy, 2.4 * ws * (1 - 0.45 * k), (1 - k) ** 0.8, wph + f * 1.2, k, tongue=False)
            if sub.a.any():
                S_ = cv.S; ys_, xs_ = slice(oy * S_, oy * S_ + sub.a.shape[0]), slice(ox * S_, ox * S_ + sub.a.shape[1])
                al_ = np.zeros_like(cv.a); al_[ys_, xs_] = sub.a; rg_ = np.zeros_like(cv.rgb); rg_[ys_, xs_] = sub.rgb
                cv.over(al_, rg_)
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


# ================================================================ companion pieces (thrown off the cuts)
def _frames(q, draw):
    out = []
    for f in range(q["N"]):
        p = f / max(1, q["N"] - 1); cv = Canvas(q["W"], q["H"]); draw(cv, p, f, q["v"]); out.append(cv.frame())
    return out


def pc_crane_down(q):
    """A wisp of crane down: a tiny curled white plume with a grey quill line; it uncurls and thins away."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H; cx, cy = W * 0.5, H * 0.5
        curl = _lerp(1.0, 0.35, p) * (1 if v == 0 else -1)
        pts = [(cx - W * 0.36 + W * 0.72 * t, cy + math.sin(t * 3.0 + 0.6) * H * 0.18 * curl * (1 + t)) for t in np.linspace(0, 1, 10)]
        c, u, ac = stroke(cv, pts, lambda uu: H * 0.2 * np.sin(np.pi * np.clip(uu, 0, 1) ** 0.7) * (0.6 + 0.4 * np.cos(uu * 40 + f) ** 2))
        al = 1 - smooth(0.55, 1.0, p)
        cv.over(c * al, mix(CR_WHITE, CR_PEARL, smooth(0.2, 1.0, np.abs(ac))))
        cv.over(np.clip((0.35 - np.abs(ac) * H * 0.2) * cv.S, 0, 1) * c * al * 0.7, CR_GREY)
        cv.outline(CR_EDGE, 0.4, alpha=0.6 * al)
    return _frames(q, d)


def pc_galaxy_star(q):
    """A star mote spilled off the river: a large four-point sparkle with a violet halo that twinkles (pulses twice,
    its rays flaring and shrinking) and winks out."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H
        tw = (0.6 + 0.4 * math.cos(p * 2 * math.pi * 2 + v * 1.7)) * (1 - smooth(0.65, 1.0, p)) * smooth(0, 0.1, p)
        _sparkle(cv, W / 2, H / 2, W * 0.5 * (0.5 + 0.5 * tw), 0.7 * tw, GX_GOLD, 0.12)
        _sparkle(cv, W / 2, H / 2, W * 0.44 * (0.55 + 0.45 * tw), min(1.0, tw * 1.4), (255, 255, 255), 0.08)
        cv.over(disc(cv, W / 2, H / 2, 0.9 + 0.6 * tw) * min(1.0, tw * 1.5), (255, 255, 255))
    return _frames(q, d)


def pc_galaxy_comet(q):
    """A meteor streak flung off the river (faces its flight): a hair-thin line, a small white-hot head, a long violet
    tail that lengthens, then burns out from the back."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H; hx = W - 2.0; y = H / 2
        Lt = (W - 4) * (0.45 + 0.55 * smooth(0, 0.35, p)) * (1 - 0.7 * smooth(0.55, 1.0, p))
        c, u, ac = stroke(cv, [(hx - Lt, y), (hx, y)], lambda uu: 0.12 + 0.55 * uu ** 2.2)
        al = 1 - smooth(0.75, 1.0, p)
        cv.over(np.clip(blur(c, 0.4 * cv.S) * 1.6, 0, 1) * al * 0.6, GX_LAV)
        cv.over(c * al, mix(GX_LAV, GX_RIM, smooth(0.55, 1.0, u)))
        cv.over(disc(cv, hx - 0.6, y, 0.9) * al, (255, 255, 255))
    return _frames(q, d)


def pc_lotus_sliver(q):
    """A single tapered sliver peeled off the ice petal: icy on its lit side, deep blue below, a white vein, rose at
    its tip; it curls as it turns (narrowing to an edge and opening again) and melts away."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H
        curl = 0.18 + 0.82 * abs(math.cos(p * math.pi * 1.6 + v * 1.1))
        al = smooth(0, 0.08, p) * (1 - smooth(0.7, 1.0, p))
        pts = [(1.2, H * 0.6), (W * 0.5, H * 0.5 - 0.6), (W - 1.2, H * 0.36)]
        c, u, ac = stroke(cv, pts, lambda t: H * 0.36 * curl * np.sin(np.pi * np.clip(t, 0, 1) ** 0.8) ** 1.1)
        cr, _, _ = stroke(cv, pts, lambda t: H * 0.36 * curl * np.sin(np.pi * np.clip(t, 0, 1) ** 0.8) ** 1.1 + 0.95)
        hwv = H * 0.36 * curl
        col = _petal_paint(u, ac, hwv, None, 0.0, 1.0 if v == 1 else 0.6)
        cv.over(cr * al, IC_INK); cv.over(c * al, col)
    return _frames(q, d)


def pc_crane_quill(q):
    """A full flight quill with an ink tip, shed whole (two per cut, the counterpart of the wing's primaries)."""
    return crane_feather(dict(q, v=1))


def pc_lotus_frost(q):
    """A frost flake: a six-armed ice star with a white heart; its arms grow, glint and melt back."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H; cx, cy = W / 2, H / 2
        g = ease_out(min(1, p / 0.3)) * (1 - smooth(0.6, 1.0, p) * 0.8); al = 1 - smooth(0.7, 1.0, p)
        for k in range(6):
            a = math.radians(k * 60 + 15 * v + p * 30); R = W * 0.44 * g
            pts = [(cx, cy), (cx + math.cos(a) * R, cy + math.sin(a) * R)]
            c, u, ac = stroke(cv, pts, lambda uu: 0.9 * (1 - uu) ** 0.8 + 0.1)
            cv.over(c * al, mix(IC_WHITE, IC_MID, smooth(0.3, 1.0, u)))
            bx, by = cx + math.cos(a) * R * 0.55, cy + math.sin(a) * R * 0.55
            for sg in (-1, 1):
                b2 = a + sg * math.radians(50)
                c2, _, _ = stroke(cv, [(bx, by), (bx + math.cos(b2) * R * 0.3, by + math.sin(b2) * R * 0.3)], lambda uu: 0.6 * (1 - uu) + 0.05)
                cv.over(c2 * al, IC_LIGHT)
        cv.over(disc(cv, cx, cy, 1.1 * g + 0.2) * al, IC_WHITE)
        cv.outline(IC_INK, 0.75, alpha=al)
    return _frames(q, d)


def pc_qilin_ember(q):
    """A flake of white fire off the mane: a pointed flame tongue, white core in a gold skin, flickering as it rises
    and burning down to a gold spark."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H; cx = W / 2
        Lf = H * 0.75 * (1 - 0.7 * p); base = H * 0.82
        sw = math.sin(f * 1.9 + v * 2) * W * 0.08
        pts = [(cx + sw * t * t, base - Lf * t) for t in np.linspace(0, 1, 8)]
        c, u, ac = stroke(cv, pts, lambda uu: W * 0.26 * (1 - uu) ** 1.1 * (0.5 + 0.5 * smooth(0, 0.3, uu)))
        al = 1 - smooth(0.75, 1.0, p)
        cv.over(np.clip(blur(c, 0.4 * cv.S) * 1.8, 0, 1) * al, QL_GOLD)
        cv.over(c * al, mix(QL_WHITE, QL_GOLDL, smooth(0.15, 0.9, np.abs(ac)) + smooth(0.6, 1.0, p) * 0.5))
        cv.outline(QL_INK, 0.4, alpha=0.6 * al)
    return _frames(q, d)


def pc_qilin_spark(q):
    """A forked teal spark leaping off the lance (faces its flight): a jagged two-pronged bolt, white core, that
    flickers and breaks into dashes."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H; r_ = random.Random(v * 13 + f // 2)
        main = _bolt(r_, W * 0.06, H * 0.5, W * 0.94, H * 0.5 + r_.uniform(-1, 1) * H * 0.15, W * 0.16, H * 0.18)
        fork_i = len(main) // 2; fx, fy = main[fork_i]
        fork = _bolt(r_, fx, fy, fx + W * 0.3, fy + r_.choice((-1, 1)) * H * 0.35, W * 0.1, H * 0.1)
        al = 1 - smooth(0.6, 1.0, p)
        for b, wd in ((main, 0.35), (fork, 0.25)):
            dd, u, _ = polyline(cv, b)
            brk = (np.sin(u * 30 + f) > 0.2 - 1.2 * (1 - p)) if p > 0.4 else 1
            cv.over(np.clip((wd + 0.4 - dd) * cv.S / 0.6 + 0.5, 0, 1) * al * brk, QL_TEAL)
            cv.over(np.clip((wd * 0.6 - dd) * cv.S / 0.6 + 0.5, 0, 1) * al * brk, QL_TEALL)
    return _frames(q, d)


def pc_qilin_scale(q):
    """A golden scale flake shed by the qilin: a rounded fan with a point at its root, a pale rim, two ridges, a white
    glint; it turns over (narrowing to an edge and opening again) and dims to bronze."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H
        flip = 0.12 + 0.88 * abs(math.cos(p * math.pi * 2.2 + v))
        ox, oy = W / 2, H * 0.94
        dx, dy = (cv.xx - ox) / flip, oy - cv.yy
        r = np.hypot(dx, dy * 1.15); th = np.arctan2(dx, np.maximum(dy, 1e-3))
        R = H * 0.86
        c = np.clip((R - r) * cv.S / 0.6 + 0.5, 0, 1) * np.clip((0.8 - np.abs(th)) * 6, 0, 1) * (dy > -0.3)
        col = mix(QL_GOLD, QL_ORG, smooth(0.1, 0.9, 1 - r / R))
        col = mix(col, QL_PALE, smooth(0.72, 0.95, r / R))
        for k in (-0.32, 0.32):
            col = mix(col, QL_AMB, np.clip(1 - np.abs(th - k) * r * 0.9, 0, 1) * smooth(0.2, 0.5, r / R) * 0.7)
        col = mix(col, QL_WHITE, np.clip(1 - np.hypot(th + 0.25, (r / R - 0.7) * 2.5) * 3, 0, 1) * flip)
        col = mix(col, QL_AMB, smooth(0.5, 1.0, p) * 0.6)
        al = 1 - smooth(0.75, 1.0, p)
        cv.over(c * al, col); cv.outline(QL_INK, 0.5, alpha=0.9 * al)
    return _frames(q, d)


def pc_ninetails_foxfire(q):
    """A foxfire wisp loosed from the burning tail: a fat blue-white teardrop whose tip curls over as it rises,
    flickering, turning violet as it shrinks away."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H
        sz = 1 - 0.55 * smooth(0.35, 1.0, p); al = smooth(0, 0.1, p) * (1 - smooth(0.8, 1.0, p))
        al = al * (0.8 + 0.2 * math.sin(f * 2.7 + v))                     # flicker
        _foxflame(cv, W * 0.5, H * 0.94, W * 0.26 * sz, al, f * 1.1 + v * 2.5, smooth(0.25, 0.9, p), 0.9 + 0.5 * p)
    return _frames(q, d)


def pc_ninetails_glint(q):
    """A violet glint off the brush-tip: a thin four-point star in violet and white that spins half a turn and fades."""
    def d(cv, p, f, v):
        W, H = cv.W, cv.H
        tw = smooth(0, 0.15, p) * (1 - smooth(0.5, 1.0, p))
        _sparkle(cv, W / 2, H / 2, W * 0.46 * tw + 0.5, 0.5 * tw, NT_VIO)
        _sparkle(cv, W / 2, H / 2, W * 0.3 * tw + 0.3, tw, (255, 255, 255))
    return _frames(q, d)


# ================================================================ the table
register("crane", crane, 160, 48, N, V=1, face="along", life=1.2, length=4.6, material="blend",
         beh={"b": "stay"},
         en="White Crane", ko="백학검", kind="longsword", tint=(0.96, 0.97, 1.0), icon=("#ffffff", "#e3e8f2", "#16171f"), tier="S", module="qi_s1")
piece("crane", "feather", crane_feather, 32, 32, N=16, V=2, face="xyz", gravity=0.7, drag=2.6, spin=35, count=5,
      speed=(0.4, 1.0), size=(0.5, 0.75), life=(1.1, 1.6), at="along", dir="down", spread=0.7, delay=11, stagger=8)
piece("crane", "quill", pc_crane_quill, 32, 32, N=16, V=1, face="xyz", gravity=0.9, drag=2.2, spin=50, count=2,
      speed=(0.6, 1.2), size=(0.8, 1.0), life=(1.0, 1.4), at="along", dir="down", spread=0.6, delay=12, stagger=6)
piece("crane", "down", pc_crane_down, 16, 10, N=8, V=2, face="xyz", gravity=0.15, drag=2.0, spin=60, count=5,
      speed=(0.6, 1.4), size=(0.32, 0.46), life=(0.6, 1.0), at="along", dir="out", spread=0.6, delay=1, stagger=4)
register("galaxy", galaxy, 160, 52, N, V=2, face="along", life=1.3, length=4.4, material="blend",
         beh={"b": "stay"},
         en="Star River", ko="은하검", kind="sword", tint=(0.45, 0.5, 0.95), icon=("#eef3ff", "#3a3f9a", "#070a24"), tier="S", module="qi_s1")
piece("galaxy", "star", pc_galaxy_star, 24, 24, N=8, V=2, face="xyz", gravity=0.0, drag=1.8, count=5,
      speed=(0.3, 1.0), size=(0.7, 0.95), life=(0.7, 1.3), at="along", dir="out", spread=0.8, delay=2, stagger=4)
piece("galaxy", "meteor", pc_galaxy_comet, 32, 6, N=8, V=1, face="dir", gravity=0.4, drag=0.6, count=3,
      speed=(3.5, 5.0), size=(0.8, 1.1), life=(0.4, 0.6), at="along", dir="fwd", spread=0.5, delay=12, stagger=6)
register("lotus", lotus, 160, 44, N, V=2, face="along", life=1.0, length=4.0, material="blend",
         beh={"b": "stay", "pair": "lotus_bloom"},
         en="Ice Lotus", ko="빙련검", kind="sword", tint=(0.7, 0.9, 1.0), icon=("#dcf3ff", "#9fd3f5", "#ffb3cf"), tier="S", module="qi_s1")
piece("lotus", "sliver", pc_lotus_sliver, 20, 8, N=8, V=2, face="xyz", gravity=1.6, drag=1.6, spin=140, count=6,
      speed=(0.8, 1.6), size=(0.3, 0.42), life=(0.6, 0.9), at="along", dir="out", spread=0.7, delay=12, stagger=4)
piece("lotus", "frost", pc_lotus_frost, 14, 14, N=8, V=2, face="xyz", gravity=0.25, drag=2.2, spin=45, count=5,
      speed=(0.3, 0.8), size=(0.16, 0.26), life=(0.7, 1.1), at="along", dir="out", spread=0.8, delay=1, stagger=4)
register("lotus_bloom", lotus_bloom, 160, 84, N, V=1, face="along", life=1.3, length=4.4, material="blend",
         beh={"b": "stay", "every": [3]},
         en="Ice Lotus bloom", ko="빙련검 개화", kind="sword", tint=(0.7, 0.9, 1.0), icon=("#dcf3ff", "#9fd3f5", "#ffb3cf"), tier="S", module="qi_s1")
piece("lotus_bloom", "sliver", pc_lotus_sliver, 20, 8, N=8, V=2, face="xyz", gravity=1.5, drag=1.2, spin=200, count=8,
      speed=(2.0, 3.2), size=(0.25, 0.4), life=(0.5, 0.8), at="centre", dir="random", spread=1.0, delay=16, stagger=0)
register("qilin", qilin, 160, 52, N, V=2, face="along", life=1.0, length=4.6, material="blend",
         beh={"b": "fly", "speed": 16, "range": 12, "pierce": 3, "pair": "qilin_hoof"},
         en="Qilin", ko="기린검", kind="spear", tint=(1.0, 0.82, 0.35), icon=("#ffe48a", "#e8b030", "#19c8c0"), tier="S", module="qi_s1")
piece("qilin", "spark", pc_qilin_spark, 24, 10, N=6, V=2, face="dir", gravity=0.0, drag=3.0, count=5,
      speed=(2.5, 4.0), size=(0.35, 0.5), life=(0.2, 0.32), at="along", dir="out", spread=0.6, delay=2, stagger=4)
piece("qilin", "scale", pc_qilin_scale, 14, 10, N=8, V=2, face="xyz", gravity=1.4, drag=1.6, spin=140, count=6,
      speed=(1.2, 2.2), size=(0.2, 0.28), life=(0.6, 0.9), at="along", dir="out", spread=0.7, delay=3, stagger=5)
register("qilin_hoof", qilin_hoof, 160, 64, 12, V=1, face="along", life=1.4, length=4.6, material="blend",
         beh={"b": "stay"},
         en="Qilin hoof print", ko="기린검 발굽", kind="spear", tint=(1.0, 0.82, 0.35), icon=("#ffe48a", "#e8b030", "#19c8c0"), tier="S", module="qi_s1")
register("ninetails", ninetails, 160, 64, N, V=3, face="along", life=1.1, length=4.2, material="blend",
         beh={"b": "multi", "layout": [[-1.2, 0.0, 0.85, -12, 0], [0, 0.15, 1.0, 0, 1], [1.2, 0.0, 0.85, 12, 2]]},
         en="Nine Tails", ko="구미검", kind="saber", tint=(0.75, 0.85, 1.0), icon=("#c8e6ff", "#6fa8ff", "#8a46e0"), tier="S", module="qi_s1")
piece("ninetails", "foxfire", pc_ninetails_foxfire, 16, 24, N=8, V=2, face="xyz", gravity=-0.9, drag=1.4, count=6,
      speed=(0.3, 0.8), size=(0.36, 0.5), life=(0.6, 0.9), at="along", dir="up", spread=0.5, delay=10, stagger=9)
piece("ninetails", "glint", pc_ninetails_glint, 12, 12, N=6, V=1, face="xyz", gravity=0.0, drag=2.0, spin=200, count=2,
      speed=(0.2, 0.6), size=(0.2, 0.3), life=(0.4, 0.6), at="tip", dir="out", spread=0.8, delay=4, stagger=0)
