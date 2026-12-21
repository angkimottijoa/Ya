"""Sword qi R11-R20 (docs/sword_qi_design.md section 10-2): the ten tier-A devices of the second half.
See tools/qiart.py for the conventions. Each painter has its own silhouette, its own interior language and its own end:

    magnet     자철검   iron shards strung on a blue field line; they fling off (and spin off as scattered shards)
    silk       은사검   hairline silver threads strung taut, a glint running on them; they snap and whip back
    paper      종이검   a folded hanji blade with ink creases, unfolding like a fan; it folds shut (cranes fly off)
    thorn      형극검   a thorny vine growing along the cut, leaves on it; it withers, leaves drop, it crumbles
    obsidian   흑요검   a heavy jagged blade of black glass with violet conchoidal sheen; it shatters and falls
    soul       혼등검   a soul-lantern flame racing forward, a black core in its head; its tongues rise as wisps
    gravity    중력검   a black well with bent violet lens rings drawn inward; it collapses, then one flash ring
    prism      분광검   a white line through a crystal, fanning into a rainbow; the colours peel away
    cloud      운해검   a band of billowing cloud over a razor edge; it lifts and thins into wisps
    clockwork  기계검   a spinning brass gear with steam and sparks (rolls along the ground); it vents and fades
"""
import math, random
import numpy as np
from qiart import (Canvas, register, stroke, crescent_w, taper, arc_pts, curve, noise, fbm, smooth, ease_out, ease_in,
                   mix, hexc, bands, disc, polygon, blur, dilate, polyline, piece, INK)

N = 12
MOD = "qi_r2"


def xf(pts, cx, cy, ang=0.0, s=1.0, sx=1.0):
    """Local points -> canvas: scale (sx on local x), rotate by ang (radians), move to (cx, cy)."""
    c, si = math.cos(ang), math.sin(ang)
    return [(cx + (x * sx * c - y * si) * s, cy + (x * sx * si + y * c) * s) for x, y in pts]


def star(cv, x, y, r, k=1.0):
    """A four-pointed glint: a bright dot with two thin crossed flares."""
    dx, dy = np.abs(cv.xx - x), np.abs(cv.yy - y)
    r = max(r, 0.3)
    a = np.clip(1 - np.hypot(dx, dy) / max(r * 0.35, 0.3), 0, 1)
    a = np.maximum(a, np.clip(1 - dx / r, 0, 1) ** 2 * np.clip(1 - dy * cv.S / 1.2, 0, 1))
    a = np.maximum(a, np.clip(1 - dy / r, 0, 1) ** 2 * np.clip(1 - dx * cv.S / 1.2, 0, 1))
    return a * k


def phase(p, a, b):
    return float(np.clip((p - a) / (b - a), 0, 1))


# ================================================================ R11 자철검 Lodestone: iron shards on a field line
def _shard_local(r_, L, Wd):
    """A sharp iron splinter in local coordinates (long axis x, length 2): a needle point at each end, a kinked back
    (the upper outline breaks at a knee), a shallower belly - it keeps this shape at every size."""
    k = r_.uniform(-0.2, 0.2)
    return [(-1.0, 0.0), (-0.35 + k, -r_.uniform(0.32, 0.42)), (0.25 + k, -r_.uniform(0.16, 0.24)), (1.0, 0.0),
            (0.2 - k, r_.uniform(0.2, 0.28))]


def _iron(cv, pts, alpha=1.0, hot=0.0, lit=(150, 205, 255)):
    """Paint one iron splinter: a near-black belly, a cold steel upper facet (lit from above), an electric spine."""
    P = np.asarray(pts, float)
    full = polygon(cv, pts)
    top = polygon(cv, [pts[0], pts[1], pts[2], pts[3]])
    cv.over(full * alpha, (16, 18, 28))
    yg = smooth(P[:, 1].min(), P[:, 1].max(), cv.yy)
    cv.over(top * alpha, mix((182, 200, 228), (58, 68, 94), yg))
    sp, _, _ = stroke(cv, [pts[0], pts[3]], 0.34)
    cv.over(sp * full * alpha, mix(lit, (255, 255, 255), hot))
    return full


def _iron_batch(cv, shards, belly_col=(16, 18, 28), top_cols=((186, 204, 232), (62, 72, 100))):
    """Paint many iron splinters at once (cheap): `shards` is a list of (pts, alpha, hot); drawn in two interleaved
    layers so neighbours overlap like real filings. Each: a near-black belly, a cold steel upper facet, a blue spine."""
    from PIL import Image, ImageDraw
    h, w = cv.a.shape
    def mask(draw_fn):
        im = Image.new("L", (w * 2, h * 2), 0); d = ImageDraw.Draw(im); draw_fn(d)
        return np.asarray(im.resize((w, h), Image.BILINEAR), float) / 255
    S2 = cv.S * 2
    for grp in (0, 1):
        sel = [sh for k, sh in enumerate(shards) if k % 2 == grp and sh[1] > 0.01]
        if not sel: continue
        belly = mask(lambda d: [d.polygon([(x * S2, y * S2) for x, y in P], fill=int(255 * a)) for P, a, hot in sel])
        top = mask(lambda d: [d.polygon([(x * S2, y * S2) for x, y in P[:4]], fill=int(255 * a)) for P, a, hot in sel])
        spine = mask(lambda d: [d.line([(P[0][0] * S2, P[0][1] * S2), (P[3][0] * S2, P[3][1] * S2)], fill=int(255 * a), width=max(1, int(0.55 * S2)))
                                for P, a, hot in sel])
        hotm = mask(lambda d: [d.line([(P[0][0] * S2, P[0][1] * S2), (P[3][0] * S2, P[3][1] * S2)], fill=int(255 * a * min(1, hot)), width=max(1, int(0.7 * S2)))
                               for P, a, hot in sel if hot > 0.02])
        cv.over(belly, belly_col)
        cv.over(top * 0.95, mix(top_cols[0], top_cols[1], smooth(0.0, cv.H, cv.yy)))
        cv.over(spine * belly * 0.75, (120, 180, 255))
        cv.over(hotm * belly, (235, 246, 255))


def magnet(q):
    """A lodestone cut: two or three crisp blue field arcs bow out between the hilt and the pole, and along the
    field stand ten big iron splinters - each kinked and double-pointed, a bright steel top facet over a cool steel
    belly, a blue-white spine - lined up end to end like filings on a magnet, the field light pulsing through them.
    Each splinter stands tilted across the field line like a filing. The pole rides the cut's leading end: a
    blue-white iron spike, needle-sharp, where every field arc converges. The outermost arc is the cutting edge, a
    white-hot razor line. The field and the splinters
    snap in behind the pole as it runs out; a pulse of field light runs down the arcs; then the field lets go and
    every splinter is flung straight off the cut, stretched along its flight, and is gone."""
    W, H = q["W"], q["H"]; v = q["v"]
    r_ = random.Random(4100 + v)
    BLUE, HALO, EDGE, IRON, IRON2, IRON3 = hexc("3f8cff"), hexc("2a6cff"), hexc("dff0ff"), hexc("1a1d26"), hexc("4a5468"), hexc("9aa9c4")
    x0, x1 = 6.0, W - 26.0
    cyb = H * 0.6
    def Pt(u): return x0 + (x1 - x0) * u, cyb - H * 0.06 * math.sin(math.pi * u)
    arcs = [(-0.4, 0.0), (-0.26, 0.35), (-0.13, 0.7)]          # (bow as a fraction of H, phase of the pulse)
    nS = 10
    sl_ = []
    for k in range(nS):
        u = 0.1 + 0.8 * (k + r_.uniform(-0.35, 0.35)) / (nS - 1)
        e = float(crescent_w(u, 0.6, 0.9))
        sl_.append(dict(u=u, side=(1 if k % 2 else -1), ai=k % 3, L=(5.0 + 4.5 * e) * r_.uniform(0.72, 1.25), off=(0.3 + 0.6 * e) * (1 if k % 2 else -1),
                        tilt=r_.uniform(-0.12, 0.12), loc=[(x_, y_ * 0.62) for x_, y_ in _shard_local(r_, 1, 1)], sd=r_.uniform(0, 6), fd=r_.uniform(0.6, 1.0)))
    knot = [(math.cos(a) * r_.uniform(0.75, 1.0), math.sin(a) * r_.uniform(0.7, 1.0)) for a in np.linspace(0, 2 * math.pi, 8)[:-1]]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        reach = 0.06 + 0.94 * ease_out(phase(p, -0.02, 0.26))
        fl = phase(p, 0.62, 1.0); fe = ease_out(fl)
        pk = 1 - smooth(0.7, 0.95, p)
        pulse = (p - 0.15) * 2.2
        ex, ey = Pt(reach)
        px_, py_ = ex + 6.5 * reach + 2.0, ey + 0.3
        hr = np.hypot(cv.xx - px_, cv.yy - py_)
        # field arcs bowing from the hilt end to the pole
        ak = 1 - smooth(0.0, 0.4, fl)
        arcpaint = []
        def AP(bow, t):
            bx, by = x0 + (px_ - x0) * t, cyb + (py_ - cyb) * t - H * 0.06 * math.sin(math.pi * t) * reach
            return bx, by + bow * H * max(math.sin(math.pi * t), 0.0) ** 0.9 * (0.4 + 0.6 * reach)
        if ak > 0:
            for bow, ph in arcs:
                pts = [AP(bow, t) for t in np.linspace(0, 1, 34)]
                inner = 1.0 if bow == arcs[0][0] else (0.6 if bow == arcs[1][0] else 0.4)
                c_, uu, _ = stroke(cv, pts, lambda u, inner=inner: (0.3 + 0.25 * inner) * taper(u, 0.12, 0.85, 0.8, 0.6) + 0.04)
                gw, _, gac = stroke(cv, pts, lambda u, inner=inner: (1.4 + 1.6 * inner) * taper(u, 0.12, 0.85, 0.8, 0.6) + 0.1)
                arcpaint.append((gw * smooth(1.0, 0.0, np.abs(gac)) ** 1.5 * ak * (0.3 + 0.4 * inner), BLUE))
                hot = np.exp(-((uu - ((pulse + ph) % 1.3)) / 0.07) ** 2)
                arcpaint.append((c_ * ak * (0.85 + 0.15 * math.sin(f * 2.6 + ph * 5)), mix(mix(BLUE, EDGE, 0.35 + 0.65 * (bow == arcs[0][0])), (255, 255, 255), hot)))
        shards = []
        for sl in sl_:
            u = sl["u"]
            a_in = ease_out(phase(reach, u, u + 0.12)) if p < 0.4 else 1.0
            if a_in <= 0: continue
            bow = arcs[2 - sl["ai"]][0]
            tt = min(0.97, max(0.03, u))
            x, y = AP(bow, tt); x2, y2 = AP(bow, tt + 0.01)
            a_ = math.atan2(y2 - y, x2 - x)
            nx, ny = math.sin(a_), -math.cos(a_)
            cx_, cy_ = x, y
            ang = a_ - 0.62 + sl["tilt"] * 0.4 + 0.04 * math.sin(f * 2.3 + sl["sd"]) * (1 - fl)
            sc, sx = sl["L"] * (0.6 + 0.4 * a_in), 1.0
            cy_ += sl["side"] * (1 - a_in) * H * 0.2
            al = a_in
            if fl > 0:
                dirn = -sl["side"]
                d = fe * H * 0.4 * sl["fd"]
                spr = (sl["sd"] - 3) * 0.07
                vx, vy = nx * dirn * math.cos(spr) - ny * dirn * math.sin(spr), nx * dirn * math.sin(spr) + ny * dirn * math.cos(spr)
                cx_ += vx * d; cy_ += vy * d
                na = math.atan2(vy, vx)
                da = (na - ang + math.pi) % (2 * math.pi) - math.pi
                if abs(da) >= math.pi / 2: da = da - math.pi * np.sign(da)
                ang += da * min(1, fe * 2.0)
                sx = 1 + 0.9 * math.sin(math.pi * min(1, fl * 1.5)) * (1 - fl)
                sc *= 1 - 0.25 * fe
                al *= 1 - smooth(0.15, 0.75, fl)
                cx_ = min(max(cx_, 3), W - 3); cy_ = min(max(cy_, 3), H - 3)
            hot = math.exp(-((u - (pulse % 1.3)) / 0.08) ** 2) if fl == 0 else 0.0
            shards.append((xf(sl["loc"], cx_, cy_, ang, sc, sx), al, hot))
        _iron_batch(cv, shards, belly_col=(58, 70, 96), top_cols=((222, 234, 250), (134, 150, 182)))
        # the pole: a blue-white iron spike at the leading end, where the field arcs converge
        sL = 11.0 * (0.6 + 0.4 * reach) * pk
        if sL > 0.5:
            ang0 = math.atan2(py_ - AP(arcs[1][0], 0.93)[1], px_ - AP(arcs[1][0], 0.93)[0]) * 0.6
            SP = xf([(-sL * 0.35, 0), (0, -1.9), (sL, 0.15), (0, 1.6)], px_, py_, ang0)
            cv.over(polygon(cv, SP) * pk, IRON2)
            cv.over(polygon(cv, [SP[0], SP[1], SP[2]]) * pk, mix(IRON3, EDGE, 0.6))
            sc_, su_, _ = stroke(cv, [SP[0], SP[2]], lambda u: 0.35 * (1 - u) + 0.03)
            cv.over(sc_ * pk, (255, 255, 255))
        cv.outline(hexc("0a1030"), 0.45, thresh=0.4)
        for m_, c_ in arcpaint[1::2]: cv.under(m_, c_)
        cv.under(np.exp(-(hr / 7.0) ** 2) * 0.45 * pk * (1 + 0.25 * math.sin(f * 2.2)), HALO)
        for m_, c_ in arcpaint[0::2]: cv.under(m_, c_)
        if sL > 0.5:
            cv.over(star(cv, SP[2][0], SP[2][1], 3.5 + 1.5 * math.sin(f * 2.9), pk * 0.9), (255, 255, 255))
        cv.glow(BLUE, 1.6, 0.45 * (1 - fe))
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


def magnet_shard(q):
    """One iron splinter flung off the field, turning end over end (foreshortened), a blue spark tail behind it."""
    W, H = q["W"], q["H"]; v = q["v"]
    r_ = random.Random(4200 + v); loc = _shard_local(r_, 1, 1)
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        ang = 0.6 + p * 6.0
        L = W * 0.42 * (1 - 0.4 * smooth(0.6, 1.0, p))
        sxk = 0.55 + 0.45 * abs(math.cos(p * 7))
        for i in range(5):
            pa = ang - 0.2 * (i + 1)
            x, y = W / 2 + math.cos(pa) * L * 0.9, H / 2 + math.sin(pa) * L * 0.9
            cv.over(disc(cv, x, y, 0.9 - i * 0.13) * (0.8 - i * 0.14) * (1 - smooth(0.4, 0.9, p)), (150, 210, 255))
        pts = xf([(lx * sxk, ly) for lx, ly in loc], W / 2, H / 2, ang, L)
        _iron(cv, pts, 1.0, 0.6 * (1 - p))
        cv.outline(hexc("0c1838"), 0.55, thresh=0.4)
        cv.glow(hexc("3f8cff"), 1.4, 0.5)
        cv.fade(1 - smooth(0.6, 1.0, p))
        out.append(cv.frame())
    return out


# ================================================================ R12 은사검 Silk Thread: hairlines strung taut
def silk(q):
    """Four silver hairlines laid along one shallow arc cut, bowed apart into a thin lens that closes to a
    needle point at each end - so fine they are near invisible, each with a whisker of shadow so it still reads
    on bright sky. They shoot from the first anchor to the second; they hang thrumming, one bright glint running
    along each; then each parts at one point, and its two halves whip back toward their anchors as long, thin
    S-curves that fade out."""
    W, H = q["W"], q["H"]; v = q["v"]
    SIL, SIL2, WHITE, SHADE, GL = hexc("d4e2f6"), hexc("8fa9d6"), hexc("ffffff"), hexc("2e3a58"), hexc("a9c8f2")
    PIN, PIN2 = hexc("5d6f92"), hexc("eef4ff")
    r_ = random.Random(4300 + v)
    A, B = (4.0, H * 0.74), (W - 4.0, H * 0.74)
    ARC = H * 0.46
    th = [dict(b=b, snap=r_.uniform(0.35, 0.7), d=d, ph=r_.uniform(0, 6), g=r_.uniform(0, 1), sg=sg)
          for b, d, sg in ((-0.1, 0.0, 1), (-0.035, 0.03, -1), (0.04, 0.06, 1), (0.11, 0.09, -1))]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        sparks = []
        rv = ease_out(phase(p, -0.08, 0.3)) * (1 - smooth(0.5, 0.75, p))
        if rv > 0:
            sp = [(A[0] + (B[0] - A[0]) * u, A[1] - ARC * math.sin(math.pi * u) + 0.002 * H) for u in np.linspace(0, rv, 18)]
            vc, vu, _ = stroke(cv, sp, lambda u: H * 0.1 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8 + 0.02, soft=1.5)
            cv.over(vc * 0.16, SIL)
            ec, eu, _ = stroke(cv, [(x, y - H * 0.095 * math.sin(math.pi * (x - A[0]) / (B[0] - A[0])) ** 0.8) for x, y in sp],
                               lambda u: 0.55 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.6 + 0.03, soft=0.6)
            cv.over(ec * 0.9, WHITE)
        for k, t in enumerate(th):
            reach = ease_out(phase(p, t["d"] - 0.08, t["d"] + 0.2))
            if reach <= 0: continue
            brk = phase(p, 0.56 + t["d"], 0.96)
            thr = 1.0
            jit = 0.5 * math.sin(f * 2.9 + t["ph"] * 3)
            gu = (t["g"] + p * 1.4) % 1.0

            def P(u, t=t, thr=thr, gu=gu, jit=jit):
                hum = jit * math.sin(math.pi * u) ** 0.5
                return (A[0] + (B[0] - A[0]) * u, A[1] - ARC * math.sin(math.pi * u) + t["b"] * H * thr * math.sin(math.pi * u) ** 0.8 + hum * 0.6)
            if brk <= 0:
                pieces = [([P(u) for u in np.linspace(0, reach, 18)], None)]
            else:
                e = ease_out(brk); s_ = t["snap"]
                pieces = []
                for lo, hi, end in ((0.0, s_, 1), (s_, 1.0, -1)):
                    keep = 1 - 0.6 * e                                   # (each half pulls back toward its anchor)
                    if end == 1: hi_ = lo + (hi - lo) * keep; us = np.linspace(lo, hi_, 16)
                    else: lo_ = hi - (hi - lo) * keep; us = np.linspace(lo_, hi, 16)
                    pts = []
                    for u in us:
                        x, y = P(u)
                        w_ = (u - us[0]) / (us[-1] - us[0] + 1e-9)
                        w_ = w_ if end == 1 else 1 - w_                  # 0 at the anchor .. 1 at the free end
                        y += (1 if t["b"] > 0 else -1) * end * H * 0.13 * e * math.sin(w_ * math.pi * 1.5) * w_ ** 1.5
                        pts.append((x, y))
                    pieces.append((pts, end))
                if brk < 0.3: sparks.append((P(s_), 1 - brk / 0.3))
            for pts, end in pieces:
                fade = (1 - brk ** 1.3) if end is not None else 1.0
                if end is None:
                    wf = lambda u: 0.42 * (0.35 + 0.65 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.4)
                elif end == 1:
                    wf = lambda u: 0.4 * (1 - u) + 0.04
                else:
                    wf = lambda u: 0.4 * u + 0.04
                cov, uu, ac = stroke(cv, [(x, y + 0.6) for x, y in pts], wf, soft=0.8)
                cv.over(cov * 0.5 * fade, SHADE)
                cov, uu, ac = stroke(cv, pts, wf, soft=0.7)
                col = mix(SIL2, SIL, 0.5 + 0.5 * np.cos(uu * 7 + f + t["ph"]))
                if end is None and reach >= 1:
                    col = mix(col, WHITE, np.exp(-((uu - gu) / 0.05) ** 2))
                cv.over(cov * fade, col)
            if reach < 1:
                sparks.append((P(reach), 1.0))
            elif brk <= 0:
                sparks.append((P(gu), 1.0))
        k_a = min(1.0, p * 8) * (1 - smooth(0.75, 0.95, p))
        for (ax, ay), kk in ((A, k_a), (B, k_a * smooth(0.1, 0.2, p))):
            if kk <= 0: continue
            cv.over(disc(cv, ax, ay, 0.9) * kk, WHITE)
            cv.over(star(cv, ax, ay, 3.2, kk * (0.7 + 0.3 * math.sin(f * 2.3 + ax))), WHITE)
        cv.glow(GL, 1.2, 0.45)
        for (x, y), k in sparks:
            cv.over(star(cv, x, y, 5.0, k), WHITE)
        cv.glow(GL, 0.8, 0.3)
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


# ================================================================ R13 종이검 Folded Paper: an origami blade
def paper(q):
    """A blade folded from warm hanji, pleated like a fan: one crisp crescent cutting edge arching over a curved back that
    sweeps to a point, the paper creased into diagonal pleats that alternate mountain (lit cream) and valley (shaded
    bone), mountain folds inked, valley folds soft; a red seal stamped near the heel. It opens from the hilt like a
    fan, pleat after pleat springing open; a sheen slides along the edge; then it closes again pleat by pleat, from
    the point back into the hilt."""
    W, H = q["W"], q["H"]
    LIGHT, LIGHT2, VALLEY, VALLEY2 = hexc("fdf8ea"), hexc("f1e6cc"), hexc("dccba3"), hexc("c4b088")
    INKC, SEAL = hexc("15141a"), hexc("c22a22")
    n = 15
    wts = [1.0 + 0.25 * math.sin(i * 1.7) for i in range(n)]
    tot = sum(wts); U = [0.0]
    for w_ in wts: U.append(U[-1] + w_ / tot)
    def YT(x): return H * 0.1 + H * 0.3 * (2 * x / W - 1) ** 2   # the cutting edge is a crescent arc, high in the middle
    def hb(u): return H * 0.4 * (0.4 + 0.6 * math.sin(math.pi * min(u, 1.0)) ** 0.8) * max(0.0, 1 - u) ** 0.4 * min(1.0, (u + 0.015) / 0.14) ** 0.9
    def zz(k): return (0.8 if k % 2 == 0 else -0.4)   # the back edge steps out at mountain folds, in at valleys
    SL = 0.55
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        op = []
        for i in range(n):
            a = ease_out(phase(p, -0.06 + i * 0.016, 0.06 + i * 0.016))
            c = 1 - ease_in(phase(p, 0.58 + (n - 1 - i) * 0.018, 0.68 + (n - 1 - i) * 0.018))
            op.append(max(0.0, min(a, c)))
        closing = p > 0.5
        if p > 0.97 or (p < 0.02 and max(op) < 0.02):
            out.append(cv.frame()); continue
        # folded pleats are not gone: they stack up tight, like the slats of a closed fan
        PK = 0.7
        xs = [5.0]
        for i in range(n): xs.append(xs[-1] + (W - 10.0) * wts[i] / tot * op[i] + PK * (1 - op[i]))
        grain = fbm(cv.xx * 0.5, cv.yy * 2.2, 7) - 0.5
        sheen = np.exp(-((cv.xx - (W * (p * 1.6 - 0.25))) / 10.0) ** 2) * 0.55
        mount = np.zeros(cv.a.shape); soft_ = np.zeros(cv.a.shape)
        for i in range(n):
            xa, xb = xs[i], xs[i + 1]
            hk = max(op[i], 0.8)
            ha, hb_ = hb(U[i]) * hk + zz(i) * op[i], hb(U[i + 1]) * hk + zz(i + 1) * op[i]
            if i == n - 1: hb_ = 0.0
            if i == 0: ha = max(0.3, hb(U[0]) * hk)
            ya, yb = YT(xa), YT(xb)
            P = [(xa, ya), (xb, yb), (max(xb - SL * hb_, xa - SL * ha + 0.01), yb + hb_), (max(xa - SL * ha, 2.0), ya + ha)]
            pg = polygon(cv, P)
            t_ = smooth(0, H * 0.33, cv.yy - YT(cv.xx))
            tilt = 1 - op[i]
            # each pleat is two faces: a lit mountain triangle and a shaded valley triangle
            tA = polygon(cv, [P[0], P[1], P[2]]) if i % 2 == 0 else polygon(cv, [P[0], P[2], P[3]])
            lit = mix(LIGHT, LIGHT2, t_ * 0.6)
            shd = mix(VALLEY, VALLEY2, t_ * 0.5)
            col = mix(mix(shd, lit, 0.4), lit, np.clip(tA * 1.0, 0, 1))
            col = mix(col, LIGHT2, 0.55 * tilt)
            col = mix(col, (255, 255, 255), sheen * (0.4 + 0.6 * tA)) + grain[..., None] * 10
            cv.over(pg, col)
            if i > 0:
                c_, _, _ = stroke(cv, [(xa - SL * ha * 0.04, ya + ha * 0.04), (xa - SL * ha * 0.93, ya + ha * 0.93)], 0.26 if i % 2 == 0 else 0.2, soft=0.8)
                if i % 2 == 0: mount = np.maximum(mount, c_)
                else: soft_ = np.maximum(soft_, c_)
        body = cv.a > 0.5
        cv.over(soft_ * body * 0.6, VALLEY2)
        late = 1 - smooth(0.7, 0.88, p)
        cv.over(mount * body * 0.45 * late, INKC)
        # the seal, stamped near the heel
        if op[2] > 0.5 and op[3] > 0.3:
            x0 = (xs[2] + xs[4]) / 2 - 2.0; y0 = YT(x0) + hb(U[3]) * 0.55
            sz = 2.1 * min(1, (op[2] - 0.5) * 3)
            sq = polygon(cv, xf([(-1, -1), (1, -1), (1, 1), (-1, 1)], x0, y0, -0.12, sz))
            cv.over(sq * body * 0.92, SEAL)
            for a_, b_ in (((-0.55, -0.5), (0.55, -0.5)), ((0.45, -0.5), (0.45, 0.1)), ((-0.5, 0.1), (0.45, 0.1)),
                           ((-0.5, 0.1), (-0.5, 0.6)), ((-0.5, 0.6), (0.55, 0.6))):
                g_, _, _ = stroke(cv, xf([a_, b_], x0, y0, -0.12, sz), 0.2, soft=0.8)
                cv.over(g_ * sq, (255, 236, 226))
        # the straight cutting edge: a crisp bright line
        xe = xs[-1]
        if xe > 8:
            e_, eu, _ = stroke(cv, [(x_, YT(x_) + 0.35) for x_ in np.linspace(5.5, xe - 1.0, 24)], lambda u: 0.32 * taper(u, 0.05, 0.9, 0.5, 0.8) + 0.02)
            cv.over(e_ * body, mix((255, 255, 255), (255, 252, 240), eu))
        # an ink-black crease running the length of the blade, just under the edge
        xe = xs[-1]
        if xe > 10:
            ck, cu_, _ = stroke(cv, [(x_, YT(x_) + H * 0.07) for x_ in np.linspace(7.0, xe - 6.0, 24)], lambda u: 0.3 * taper(u, 0.08, 0.85, 0.6, 0.6) + 0.02)
            cv.over(ck * body * 0.85 * late, INKC)
            e2, _, _ = stroke(cv, [(x_, YT(x_) + 0.25) for x_ in np.linspace(5.5, xe - 1.0, 24)], lambda u: 0.5 * taper(u, 0.04, 0.92, 0.5, 0.8) + 0.02)
            cv.over(e2 * body, (255, 255, 255))
        cv.outline(mix(VALLEY2, INKC, late), 0.7, thresh=0.45)
        # one continuous bright white rim along the whole cutting edge
        if xe > 8:
            rp = [(x_, YT(x_) - 0.1) for x_ in np.linspace(3.0, xe + 0.5, 30)]
            rc, ru, _ = stroke(cv, rp, lambda u: 0.55 * taper(u, 0.06, 0.94, 0.6, 0.6) + 0.04)
            cv.over(rc, (255, 255, 255))
        cv.glow((255, 250, 236), 1.4, 0.45)
        cv.fade(1 - smooth(0.86, 0.97, p))
        out.append(cv.frame())
    return out


def paper_crane(q):
    """A small folded crane (side on), flapping: inked creases on white paper, one wing lit, one in shade; it rises
    and fades as it flies."""
    W, H = q["W"], q["H"]; v = q["v"]
    PAPER, SHADE, INKC, SEAL = hexc("f6ecd3"), hexc("c8b48a"), hexc("1c1c24"), hexc("c8322b")
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        ap = ease_out(phase(p, -0.4, 0.25))
        fl = 0.3 + 0.7 * math.sin(f * 2.1 + v)                         # -0.4 (just below level) .. 1 (up)
        sc = W / 40 * (0.6 + 0.4 * ap)
        cx, cy = W * 0.5, H * 0.66
        L = lambda pts: xf(pts, cx, cy, -0.08, sc)
        body = L([(-6, 0), (0, -2.6), (7, 0), (0, 3.2)])
        neck = L([(4, -0.6), (15, -12), (16.5, -11.5), (6.5, 0.4)])
        head = L([(15, -12), (19.5, -10.2), (16.5, -11.5)])
        tail = L([(-4, -0.4), (-15, -10), (-6, 1.2)])
        wy = -15 * fl
        far = L([(-2.5, -1.2), (4, -1.2), (-1 + 2 * fl, -1.2 + wy * 0.8)])
        near = L([(-3.5, -0.4), (4.5, -0.4), (-2 + 3 * fl, -0.4 + wy)])
        cv.over(polygon(cv, far), SHADE)
        for pg, c in ((tail, PAPER), (neck, PAPER), (head, PAPER), (body, mix(PAPER, SHADE, 0.35))):
            cv.over(polygon(cv, pg), c)
        cv.over(polygon(cv, near), mix(PAPER, SHADE, 0.15 if fl > 0 else 0.5))
        for a_, b_ in ((body[0], body[2]), (near[0], near[2]), (neck[0], neck[2])):
            c_, _, _ = stroke(cv, [a_, b_], 0.2, soft=0.8); cv.over(c_ * (cv.a > 0.5) * 0.8, INKC)
        cv.over(disc(cv, *L([(16.3, -11.6)])[0], 0.7 * sc) * (cv.a > 0.3), SEAL)
        cv.outline(INKC, 0.55, thresh=0.45)
        cv.fade(ap * (1 - smooth(0.6, 1.0, p)))
        out.append(cv.frame())
    return out


# ================================================================ R14 형극검 Thorn Briar: a vine that withers
def thorn(q):
    """A briar laid along one shallow arc cut: a dark bottle-green stem, thin as a sprout at the hilt, thickest mid-stroke and
    drawn out to a needle at its leading point, a bright sap-green cutting edge running along its convex side;
    long hooked thorns raked back against the motion, most of them under the arc, dark brown with pale tips; three leaves. It sprouts from the hilt and lashes out to the point; it
    sways; then it withers - green to straw and ash from the hilt on, the leaves drop - and it breaks into a few
    pieces of stem and thorn that tumble down and fade."""
    W, H = q["W"], q["H"]; v = q["v"]
    G0, G1, G2, BR, BR2, STRAW, ASH, INKC = (hexc(c) for c in ("173f1e", "2f6e2e", "86c060", "3e1c0c", "c9935c", "a68a4a", "5a5248", "0c140c"))
    r_ = random.Random(4400 + v)
    sgn = 1 if v == 0 else -1

    def C(u, sway=0.0):
        x = 4 + (W - 7) * u
        y = H * 0.66 - H * (0.34 if sgn > 0 else 0.3) * math.sin(math.pi * u) + sway * math.sin(u * 7) * u * 0.5
        return x, y
    width = lambda u: 3.3 * crescent_w(np.clip(u, 0, 1), 0.42, 0.75) + 0.05
    thorns = []
    big = set(r_.sample(range(9), 3))
    for k in range(9):
        u = 0.1 + 0.8 * (k + r_.uniform(-0.3, 0.3)) / 8
        thorns.append((u, 1 if (k % 2 == 0) else -1, 1.4 * (r_.uniform(1.1, 1.3) if k in big else r_.uniform(0.6, 0.95))))
    leaves = [(0.2, -1, 1.15), (0.42, 1, 1.25), (0.6, -1, 1.2), (0.8, 1, 1.0)]
    cuts = [0.0] + sorted(r_.uniform(0.12, 0.9) for _ in range(5)) + [1.0]
    segs = [(cuts[i], cuts[i + 1], r_.uniform(-1, 1), r_.uniform(0.6, 1.2)) for i in range(len(cuts) - 1)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        grow = 0.1 + 0.9 * float(smooth(0.0, 0.3, p))
        sway = H * 0.03 * math.sin(f * 0.9)
        wth = phase(p, 0.48, 0.78)
        brk = phase(p, 0.7, 1.0); be = ease_in(brk) * 0.6 + brk * 0.4
        def dry(u): return float(np.clip((wth * 1.4 - u) / 0.3, 0, 1))

        def T(x, y, k):
            """A point of segment k as it falls when the vine breaks."""
            if brk <= 0: return x, y
            lo, hi, rot, fall = segs[k]
            cx_, cy_ = C((lo + hi) / 2, sway)
            a = rot * 1.1 * be
            dx, dy = x - cx_, y - cy_
            return (cx_ + dx * math.cos(a) - dy * math.sin(a) + rot * W * 0.02 * be,
                    cy_ + dx * math.sin(a) + dy * math.cos(a) + fall * H * 0.4 * be)
        seg_of = lambda u: max(0, min(len(segs) - 1, int(np.searchsorted(cuts, u, side="right") - 1)))
        fadeseg = 1 - smooth(0.5, 1.0, brk)
        # thorns: long hooks raked back against the motion
        for (tu, side, sz) in thorns:
            if tu > grow - 0.03: continue
            k = seg_of(tu)
            pop = min(1.0, (grow - tu) / 0.1)
            x, y = C(tu, sway); x2, y2 = C(min(1, tu + 0.01), sway)
            a = math.atan2(y2 - y, x2 - x); nx, ny = -math.sin(a) * side, math.cos(a) * side
            ax, ay = math.cos(a), math.sin(a)
            cw_ = float(crescent_w(tu, 0.42, 0.75))
            w0 = 1.0 + 1.6 * cw_                                   # a rose thorn: wide base on the vine
            vt = 2 * float(width(tu))                               # the vine's thickness here
            L = min((6.0 + 3.0 * cw_) * sz, 1.5 * vt / 0.6 + 1.0) * pop   # height kept under ~1.5x the vine
            tip = (x + nx * L * 0.6 - ax * L * 0.8, y + ny * L * 0.6 - ay * L * 0.8)
            b1 = (x + ax * w0 - nx * 0.6, y + ay * w0 - ny * 0.6); b2 = (x - ax * w0 - nx * 0.6, y - ay * w0 - ny * 0.6)
            mid1 = ((b1[0] + tip[0]) / 2 + nx * 0.25, (b1[1] + tip[1]) / 2 + ny * 0.25)   # a slight concave sweep, straight point
            side1 = [b1, mid1, tip]; side2 = [tip, b2]
            P = [T(px_, py_, k) for px_, py_ in side1 + side2[1:]]
            pg = polygon(cv, P)
            tx, ty = T(*tip, k); bx, by = T(x, y, k)
            gr = np.clip(np.hypot(cv.xx - bx, cv.yy - by) / max(L, 1), 0, 1)
            d_ = dry(tu)
            cv.over(pg * fadeseg, mix(mix(mix(BR, BR2, gr ** 1.5), hexc("f6ecc8"), smooth(0.6, 0.9, gr)), mix(ASH, STRAW, gr), d_ * 0.7))
        for k, (lo, hi, rot, fall) in enumerate(segs):
            lo_, hi_ = lo, min(hi, grow)
            if hi_ - lo_ < 0.004: continue
            gap = 0.006 * (brk > 0)
            us = np.linspace(lo_ + gap, hi_ - gap, max(4, int((hi_ - lo_) * 70)))
            pts = [T(*C(u, sway), k) for u in us]
            wf = lambda uu, lo_=lo_, hi_=hi_: width(lo_ + (hi_ - lo_) * uu) * (1 - 0.35 * dry(lo_)) * (np.clip((grow - (lo_ + (hi_ - lo_) * uu)) / 0.12, 0, 1) ** 0.6 if grow < 1 else 1)
            cov, u, ac = stroke(cv, pts, wf)
            ug = lo_ + (hi_ - lo_) * u
            dd = np.clip((wth * 1.4 - ug) / 0.3, 0, 1)
            green = mix(mix(hexc("0e2a14"), G0, smooth(0.6, -0.5, ac)), G1, (ac < -0.55) * 0.5)
            dead = mix(ASH, STRAW, smooth(0.6, -0.5, ac))
            cv.over(cov * fadeseg, mix(green, dead, dd))
        # leaves
        for (lu, side, sz) in leaves:
            if lu > grow - 0.02: continue
            pop = ease_out(min(1.0, (grow - lu) / 0.12))
            x, y = C(lu, sway); x2, y2 = C(lu + 0.01, sway)
            d_ = dry(lu)
            fall = max(0.0, d_ - 0.3) / 0.7
            x += -W * 0.02 * fall; y += H * 0.45 * fall ** 1.5
            a = math.atan2(y2 - y, x2 - x) + side * 0.8 + side * 1.6 * fall + 0.12 * math.sin(f * 0.8 + lu * 9)
            Ls = 9.0 * sz * pop
            pts_l = [(0, 0), (Ls * 0.12, 0)] + [(Ls * (0.12 + 0.88 * t), -math.sin(math.pi * t ** 0.8) * Ls * 0.24) for t in np.linspace(0.05, 1, 10)] + \
                    [(Ls * (0.12 + 0.88 * t), math.sin(math.pi * t ** 0.8) * Ls * 0.24) for t in np.linspace(1, 0.05, 10)]
            P = xf(pts_l, x, y, a)
            pg = polygon(cv, P)
            lx = cv.xx - x; ly = cv.yy - y
            half = np.sign(-lx * (P[11][1] - y) + ly * (P[11][0] - x) + 1e-9)
            lg = mix(mix(G1, G2, 0.3), G0, (half > 0) * 0.55)
            cv.over(pg * (1 - fall), mix(lg, mix(STRAW, ASH, 0.3), d_))
            vn, _, _ = stroke(cv, [(x, y), P[11]], 0.2)
            cv.over(vn * pg * (1 - fall), mix(G2, (230, 215, 160), d_))
        cv.outline(INKC, 0.6, thresh=0.45)
        sap = np.zeros(cv.a.shape)
        for k, (lo, hi, rot, fall) in (enumerate(segs) if brk > 0 else [(0, (0.0, 1.0, 0, 0))]):
            lo_, hi_ = max(lo, 0.03), min(hi, grow - 0.02)
            if hi_ - lo_ < 0.02 or dry(lo_) > 0.95: continue
            us = np.linspace(lo_ + 0.01, hi_ - 0.01, max(4, int((hi_ - lo_) * 60)))
            pts = []
            for u in us:
                x, y = C(u, sway); x2, y2 = C(min(1, u + 0.01), sway)
                a = math.atan2(y2 - y, x2 - x); o = float(width(u)) * 0.6
                pts.append(T(x + math.sin(a) * o, y - math.cos(a) * o, k))
            c_, uu, _ = stroke(cv, pts, lambda t: 0.3 * np.sin(np.pi * np.clip(t, 0, 1)) ** 0.35 + 0.02)
            sap = np.maximum(sap, c_ * np.clip(1 - np.interp(uu, [0, 1], [dry(lo_), dry(hi_)]) * 1.4, 0, 1))
        sap *= fadeseg
        cv.over(sap, hexc("e8ff7a"))
        cv.glow(hexc("b6f04a"), 0.9, 0.18 * (1 - wth))
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out

# ================================================================ R15 흑요검 Obsidian: heavy volcanic glass
def obsidian(q):
    """A heavy crescent of black volcanic glass: a white razor edge along its concave underside, a chipped and stepped
    back, split into great shards by lit fracture lines, with thin cracks branching off them at random angles. In
    the glass, two or three shell-like ripple fans spread from where blows struck the edge (conchoidal fracture),
    each fan off-centre and broken by the grain of the glass. It grows up out of the edge over two frames; a violet
    sheen sweeps along it; then it shatters - the shards part, tumble down and shrink, splinters spraying."""
    W, H = q["W"], q["H"]; v = q["v"]
    BLK, BLK2, VIO, VIO2, WHITE, INKC = hexc("0d0a14"), hexc("231a33"), hexc("8a5cff"), hexc("d6c2ff"), hexc("ffffff"), hexc("050308")
    r_ = random.Random(4500 + v)
    x0, x1 = 3.0, W - 3.0
    ey = lambda x: H * 0.9 - H * 0.36 * math.sin(math.pi * (x - x0) / (x1 - x0)) ** 0.9
    def back(x):
        u = (x - x0) / (x1 - x0)
        return ey(x) - H * 0.5 * (np.clip(u / 0.38, 0, 1) ** 0.7) * (np.clip((1 - u) / 0.62, 0, 1) ** 1.25)
    bx = list(np.linspace(x0, x1, 15)); bpts = []
    for i, x in enumerate(bx):
        y = back(x)
        if 0 < i < len(bx) - 1: y += r_.uniform(-1, 1) * H * 0.035
        bpts.append((x, y))
        if 0 < i < len(bx) - 2:
            xm = x + (bx[1] - bx[0]) * r_.uniform(0.35, 0.65); bpts.append((xm, back(xm) - H * r_.uniform(0.02, 0.08) * (1 if i % 2 else 0.4)))
    cuts = [x0 + (0.13 + 0.75 * (k + r_.uniform(-0.25, 0.25)) / 5) * (x1 - x0) for k in range(6)]
    rake = [r_.uniform(-0.12, 0.12) * H for _ in cuts]

    def shard_poly(i):
        xa = cuts[i - 1] if i > 0 else x0; xb = cuts[i] if i < len(cuts) else x1
        ra = rake[i - 1] if i > 0 else 0; rb = rake[i] if i < len(cuts) else 0
        top = [(xa + ra, back(xa + ra) if i > 0 else ey(x0))] + [pt for pt in bpts if xa + ra < pt[0] < xb + rb] + [(xb + rb, back(xb + rb) if i < len(cuts) else ey(x1))]
        bot = [(x, ey(x)) for x in np.linspace(xb, xa, 6)]
        return top + bot
    polys = [shard_poly(i) for i in range(len(cuts) + 1)]
    drift = [(r_.uniform(-0.4, 0.6), r_.uniform(0.6, 1.2), r_.uniform(-0.5, 0.5)) for _ in polys]
    fans = []
    for k in range(3):
        fx = x0 + (x1 - x0) * (0.18 + 0.3 * k + r_.uniform(-0.06, 0.06))
        fans.append((fx, ey(fx), -math.pi / 2 + r_.uniform(-0.7, 0.7), r_.uniform(0.6, 0.9), r_.uniform(0.9, 1.3)))
    cracks = []
    for k in range(7):
        c = r_.choice(cuts); yy = r_.uniform(back(c) + 3, ey(c) - 3)
        a = r_.choice((0, math.pi)) + r_.uniform(-0.9, 0.9); pts = [(c, yy)]
        for i in range(r_.randint(3, 5)):
            a += r_.uniform(-0.7, 0.7); L = r_.uniform(2.0, 4.0)
            pts.append((pts[-1][0] + math.cos(a) * L, pts[-1][1] + math.sin(a) * L))
        cracks.append(pts)
        if r_.random() < 0.6:
            j = r_.randint(1, len(pts) - 1); a2 = a + r_.choice((-1, 1)) * r_.uniform(0.8, 1.4)
            cracks.append([pts[j], (pts[j][0] + math.cos(a2) * 3, pts[j][1] + math.sin(a2) * 3)])
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        slam = float(smooth(0.0, 0.2, p))
        brk = phase(p, 0.58, 1.0)
        rip = np.zeros(cv.a.shape)
        for fx, fy, fa, fs, fq in fans:
            dx, dy = cv.xx - fx, cv.yy - fy
            rr = np.hypot(dx, dy) + 2.5 * fbm(cv.xx * 0.12, cv.yy * 0.12, 61)
            ang = np.arctan2(dy, dx) - fa
            ang = (ang + np.pi) % (2 * np.pi) - np.pi
            sector = smooth(fs, fs * 0.5, np.abs(ang))
            band = smooth(0.55, 0.95, 0.5 + 0.5 * np.sin(rr * fq))
            rip = np.maximum(rip, band * sector * np.exp(-rr / (H * 0.5)) * 1.3)
        lines = np.zeros(cv.a.shape)
        for i, P in enumerate(polys):
            P = np.asarray(P, float)
            cxp, cyp = P[:, 0].mean(), P[:, 1].mean()
            Q = P.copy(); Q[:, 1] = ey_arr(Q[:, 0], ey) + (Q[:, 1] - ey_arr(Q[:, 0], ey)) * slam
            if brk > 0:
                e = ease_in(brk) * 0.7 + brk * 0.3
                dx, dy, rt = drift[i]
                sc = 1 - 0.9 * ease_in(brk) - 0.1 * brk
                Q = np.asarray(xf([(x - cxp, y - cyp) for x, y in Q], cxp + dx * W * 0.06 * e + (cxp - W / 2) * 0.1 * e,
                                  cyp + dy * H * 0.45 * e - H * 0.15 * math.sin(math.pi * e), rt * 2.2 * e, sc))
            if slam < 0.05: continue
            pg = polygon(cv, [tuple(t) for t in Q])
            sweep = np.exp(-((cv.xx - W * (-0.2 + 1.5 * phase(p, 0.15, 0.6))) / 12.0) ** 2) * (brk == 0)
            top_ = smooth(Q[:, 1].min() + H * 0.25, Q[:, 1].min(), cv.yy)
            spec = np.exp(-((cv.yy - (Q[:, 1].min() + 2.2 + (cv.xx - cxp) * 0.25)) / 0.9) ** 2) * 0.5
            rp = rip if brk == 0 else 0.3 * rip
            col = mix(BLK, BLK2, top_ * 0.8)
            col = mix(col, VIO, np.clip(rp * 0.5 + sweep * 0.45, 0, 1))
            col = mix(col, VIO2, np.clip(sweep * rp * 0.9, 0, 1))
            col = mix(col, WHITE, np.clip(spec * (0.4 + 0.6 * sweep), 0, 1))
            cv.over(pg, col)
            ring = pg * (1 - polygon(cv, [tuple(t) for t in shrink(Q, 0.94)]))
            lines = np.maximum(lines, ring)
        heat = 1 - smooth(0.12, 0.4, p)
        cv.over(lines * 0.75, mix(VIO2, WHITE, heat))
        if brk == 0 and slam > 0.3:
            body = cv.a > 0.5
            for c in cracks:
                cc, _, _ = stroke(cv, c, lambda u: 0.32 * (1 - u) + 0.08)
                cv.over(cc * body * smooth(0.3, 0.9, slam) * 0.8, VIO2)
        if brk == 0:
            rv = min(1.0, 0.55 + p * 8)
            ce, _, _ = stroke(cv, [(x, ey(x) - 0.4) for x in np.linspace(x0, x1, 40)], lambda u: 0.5 * taper(u, 0.1, 0.9, 0.6, 0.6) + 0.08 * (1 - slam), 0.5 - 0.5 * rv, 0.5 + 0.5 * rv)
            cv.over(ce, WHITE)
        if brk > 0:
            r2 = random.Random(4550 + v)
            for k in range(22):
                sx, sy = r2.uniform(x0 + 8, x1 - 8), r2.uniform(H * 0.3, H * 0.7)
                e = brk
                x, y = sx + r2.uniform(-1, 1) * W * 0.12 * e, sy + r2.uniform(-0.6, 0.8) * H * 0.5 * e
                L = r2.uniform(1.2, 2.6) * (1 - e)
                if L < 0.3: continue
                pg = polygon(cv, xf([(-1, 0), (0, -0.45), (1, 0), (0, 0.4)], x, y, r2.uniform(0, 6) + e * 4, L))
                cv.over(pg, mix(BLK2, VIO2, r2.random() * 0.6))
        cv.outline(INKC, 0.7, thresh=0.4)
        cv.glow(VIO, 1.8, 0.35 * (1 - brk))
        cv.fade(1 - smooth(0.88, 1.0, p))
        out.append(cv.frame())
    return out


def ey_arr(xs, ey): return np.array([ey(x) for x in xs])


def shrink(Q, k):
    c = Q.mean(axis=0); return [tuple(c + (t - c) * k) for t in Q]


# ================================================================ R16 혼등검 Soul Lantern: a ghost flame with a black core
def _flame(cv, x, y, r, sway=0.0, tall=2.7, lean=0.0):
    """Coverage of a candle flame: a round foot of radius r at (x, y), rising to a needle tip `tall` radii above,
    the tip swaying sideways by `sway` radii (and the whole flame leaning back by `lean`)."""
    lx, ly = cv.xx - x, cv.yy - y
    t = np.clip(-ly / (tall * r), 0, 1)                                  # 0 at the foot's centre .. 1 at the tip
    cx = (sway * t ** 2 + lean * t) * r
    hw = np.where(ly >= 0, np.sqrt(np.clip(r * r - ly * ly, 0, None)), r * (1 - t) ** 1.25 * (1 + 0.35 * np.sin(np.pi * t)))
    return np.clip((hw - np.abs(lx - cx)) * cv.S + 0.5, 0, 1) * (ly > -tall * r) * (ly < r) * (hw > 0.02)


def soul(q):
    """A crescent slash of blue soul-fire: a razor-white cutting edge along its outer arc, a full belly of flame
    under it, deep blue at the rim, pale cyan inside, white at the heart, closing to a needle point at the hilt and a
    sharp flame point at the tip. Near the tip the fire brightens from inside, like a lantern held in the blade.
    Flames rise off the back of the arc and lean back toward the hilt, flickering - every frame their length and
    curl change - with soft fire-light between them so it all reads as one blaze. It ignites at the hilt and races
    to the point; it burns; then the flames tear loose and rise as wisps while the slash gutters out from the hilt."""
    W, H = q["W"], q["H"]; v = q["v"]
    WHITE, CYAN, PALE, BLUE, DEEP, CORE = (hexc(c) for c in ("ffffff", "c9f6ff", "7fd6f0", "2f7fc0", "0a1630", "0b1a3c"))
    TG = [(0.86, 0.62, 0.0), (0.74, 1.0, 1.3), (0.62, 0.8, 2.6), (0.5, 0.7, 3.9), (0.38, 0.55, 5.2), (0.26, 0.42, 6.5), (0.15, 0.3, 7.8)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        run = ease_out(phase(p, -0.05, 0.28))
        die = phase(p, 0.55, 1.0); de = ease_out(die)
        hx = 14 + (W - 18) * run
        tail = 4.0
        cy = H * 0.72
        def S_(u):
            # the flame runs along a crescent: the slash's arc, bowing up between hilt and point
            x = tail + (hx - tail) * u
            xn = min(1.0, max(0.0, (x - 4.0) / (W - 8.0)))
            return (x, cy - H * 0.3 * math.sin(math.pi * xn) + H * 0.03 * math.sin(u * 6.0 - f * 1.3) * (1 - u))
        L0 = [np.zeros(cv.a.shape) for _ in range(3)]
        ek = 1 - smooth(0.0, 0.15, die)
        Hm = H * 0.09 * (1 - 0.8 * de)
        if ek > 0:
            pts = [S_(u) for u in np.linspace(0, 1, 36)]
            # the slash itself: a crescent of blue fire, razor on its outer (upper) edge, a full belly under it
            cw = lambda u: crescent_w(np.clip(u, 0, 1), 0.7, 0.8)
            CB = H * 0.2 * (1 - 0.7 * de) * (0.12 + 0.88 * run ** 2.2)   # frame 0: a thin needle arc
            c0, u, rel = _flamebody(cv, pts, lambda u: CB * 0.18 * cw(u) + 0.25, lambda u: CB * cw(u) + 0.2)
            L0[0] = np.maximum(L0[0], c0 * ek)
            c1, _, _ = _flamebody(cv, pts, lambda u: CB * 0.1 * cw(u) + 0.1, lambda u: CB * 0.62 * cw(u))
            L0[1] = np.maximum(L0[1], c1 * ek)
            c2, _, _ = _flamebody(cv, pts, lambda u: CB * 0.06 * cw(u), lambda u: CB * 0.18 * cw(u))
            L0[2] = np.maximum(L0[2], c2 * ek)
            # the lantern: the fire brightens from inside, just behind the tip
            lant = c1 * np.exp(-((u - 0.8) / 0.11) ** 2) * ek * (0.85 + 0.15 * math.sin(f * 2.3))
            L0[2] = np.maximum(L0[2], lant)
        # the fire on the back of the arc: one blaze whose crest breaks into leaning flame points
        fire = [np.zeros(cv.a.shape) for _ in range(3)]
        if ek > 0 or de < 1:
            CBs = H * 0.2 * (1 - 0.7 * de) * (0.12 + 0.88 * run ** 2.2)
            us_ = np.linspace(0, 1, 64)
            ex_ = np.array([S_(u)[0] for u in us_]); ey_ = np.array([S_(u)[1] for u in us_]) - CBs * 0.18 * crescent_w(us_, 0.7, 0.8)
            ye = np.interp(cv.xx, ex_, ey_)
            uu_ = np.clip((cv.xx - tail) / max(hx - tail, 1e-3), 0, 1)
            lift = H * 0.32 * de                                   # as it dies the blaze tears loose and rises
            r = ye - lift - cv.yy                                  # height above the back of the arc
            env = crescent_w(uu_, 0.72, 0.7) * (cv.xx <= hx)
            gr_ = 0.12 + 0.88 * run ** 2.2                     # frame 0 is a thin needle arc: everything grows with the run
            base = H * 0.07 * env * (1 - 0.8 * de) * gr_
            for k, (tu, sz, sd) in enumerate(TG):
                if tu > run * 0.97: continue
                xk = S_(tu)[0]
                fl = 0.72 + 0.22 * math.sin(f * 2.9 + sd * 1.7) + 0.12 * math.sin(f * 5.3 + sd)
                Lk = H * 0.6 * sz * gr_ * fl * min(1, (run * 0.97 - tu) / 0.12 + 0.2) * (1 - 0.35 * de)
                curl = 0.5 + 0.5 * math.sin(f * 2.1 + sd * 2.3)
                rr = np.clip(r / max(Lk, 1e-3), 0, 1)
                cxk = xk - (0.4 + 0.55 * curl * rr) * r + 2.0 * np.sin(rr * 4.5 + f * 1.9 + sd) * rr
                hw = H * 0.2 * sz * (0.3 + 0.7 * gr_) * (1 - rr) ** 0.75 * (1 - 0.55 * de) * (0.85 + 0.3 * curl)
                inside = smooth(-2.5 - 4 * (1 - de), 1.0 + Lk * 0.45 * de, r) * (r < Lk) * (cv.xx > tail) * (cv.xx < hx + 2)
                d = np.abs(cv.xx - cxk)
                for li, fac in enumerate((1.0, 0.6, 0.3)):
                    c_ = np.clip((hw * fac - d) * cv.S / 1.2 + 0.5, 0, 1) * inside * (1 - rr) ** (0.35 + 0.4 * li)
                    fire[li] = np.maximum(fire[li], c_)
            bandc = np.clip((base - np.abs(r - base * 0.3)) * cv.S / 1.5 + 0.5, 0, 1) * (base > 0.05) * (1 - smooth(0.0, 0.3, die))
            fire[0] = np.maximum(fire[0], bandc); fire[1] = np.maximum(fire[1], bandc * 0.7)
            fk = (1 - smooth(0.5, 0.95, die))
            fire = [fi * fk for fi in fire]
        cv.over(L0[0], mix(DEEP, BLUE, 0.4 + 0.6 * smooth(H * 0.95, H * 0.2, cv.yy)))
        cv.over(L0[1], mix(PALE, CYAN, 0.5))
        cv.over(L0[2], WHITE)
        cv.outline(DEEP, 0.35, thresh=0.45, alpha=0.7)
        cv.under(fire[2] * 0.95, WHITE)
        cv.under(fire[1] * 0.9, mix(PALE, CYAN, 0.6))
        cv.under(fire[0] * 0.8, mix(BLUE, PALE, 0.35))
        if ek > 0:
            ep = [S_(u) for u in np.linspace(0, 1, 30)]
            ec, eu, _ = stroke(cv, [(x, y - CB * 0.12 * float(cw(uu))) for (x, y), uu in zip(ep, np.linspace(0, 1, 30))],
                               lambda uu: 0.45 * taper(uu, 0.1, 0.9, 0.8, 0.6) + 0.02)
            cv.over(ec * ek, WHITE)
        # one fire, not barbs on a stick: a soft mantle of flame light wrapping the spine and the tongue roots
        if ek > 0 or run > 0:
            mk = 1 - smooth(0.0, 0.5, die)
            mp = [S_(u) for u in np.linspace(0, 1, 30)]
            menv = lambda u: np.clip(u, 0, 1) ** 0.9 * (1 + 0.15 * np.sin(u * 17 - f * 2.2))
            m0, mu, mrel = _flamebody(cv, mp, lambda u: H * 0.4 * menv(u) * (0.25 + 0.75 * run ** 2) + 0.3, lambda u: H * 0.16 * menv(u) * (0.25 + 0.75 * run ** 2) + 0.3)
            soft = m0 * smooth(1.0, 0.0, np.abs(mrel)) ** 0.9 * mk
            cv.under(soft * 0.85, mix(BLUE, PALE, 0.6))
        cv.glow(hexc("4fb8e8"), 2.2, 0.6 * (1 - de * 0.6))
        cv.fade(1 - smooth(0.88, 1.0, p))
        out.append(cv.frame())
    return out


# ================================================================ R17 중력검 Gravity Well: bent lens rings (faces the eye)
def gravity(q):
    """A cut that bends space: along the cut a narrow trough of deep violet-black opens, and the grid of space on
    both sides is warped into it - a few crisp violet lines running along the cut and short curved lines crossing
    them, all pinched in toward the trough's heart and brightening as they bend. The trough opens from the middle
    out; the grid keeps sliding in and each line is swallowed at the trough's lip; then the whole grid is crushed
    into the trough - it collapses to one violet seam - with a sharp lavender implosion flash."""
    W, H = q["W"], q["H"]; v = q["v"]
    VIO, VIO2, LAV, BLK = hexc("6a2cff"), hexc("9b6bff"), hexc("e6dcff"), hexc("07030f")
    x0, x1 = 4.0, W - 4.0
    cx = (x0 + x1) / 2
    us = np.linspace(0, 1, 30)
    def yc(u): return H * 0.64 - H * 0.24 * np.sin(np.pi * u)
    def dip(u): return np.exp(-((np.clip(u, 0, 1) - 0.5) / 0.2) ** 2)
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        op = ease_out(phase(p, -0.025, 0.3))
        crush = ease_in(phase(p, 0.62, 0.84))
        flash = phase(p, 0.76, 1.0)
        ws = op * (1 - crush)
        th = lambda u: H * 0.11 * max(ws, 0.12) * crescent_w(np.clip(u, 0, 1), 0.5, 0.9)
        pinch = 0.5 + 0.45 * op
        lines = np.zeros(cv.a.shape); hot = np.zeros(cv.a.shape)
        reach = min(1.0, 0.55 + op * 0.8)
        lo, hi = 0.5 - 0.5 * reach, 0.5 + 0.5 * reach
        # lines along the cut, sliding in from both sides and swallowed at the lip
        for s_, n_, far in ((-1, 2, H * 0.44), (1, 2, H * 0.36)):
            for k in range(n_):
                fr = ((k / n_) + p * 0.55 + (0.17 if s_ > 0 else 0)) % 1.0
                d = far * (1 - fr) * (1 - crush)
                ys = yc(us) + s_ * (th(us) + 0.6 + d * (1 - pinch * dip(us)))
                pts = [(x0 + (x1 - x0) * uu, float(yy)) for uu, yy in zip(us, ys)]
                cov, u, ac = stroke(cv, pts, lambda uu, fr=fr: (0.45 + 0.75 * fr ** 1.5) * (0.7 + 0.3 * dip(uu)), lo, hi)
                a = smooth(0.0, 0.15, fr) * smooth(1.0, 0.82, fr)
                cov = cov * a * np.clip((u - lo) / 0.15, 0, 1) * np.clip((hi - u) / 0.15, 0, 1)
                lines = np.maximum(lines, cov)
                hot = np.maximum(hot, cov * (0.25 + 0.75 * fr ** 1.5) * (0.5 + 0.5 * np.exp(-((u - 0.5) / 0.2) ** 2)))
        gk = 1 - smooth(0.8, 0.95, p)
        cv.over(lines * gk, mix(mix(VIO, VIO2, 0.5), LAV, np.clip(hot * 1.5, 0, 1)))
        # the trough: soft-edged violet-black, no hard rim
        pts = [(x0 + (x1 - x0) * uu, float(yc(uu))) for uu in us]
        c0, u, rel = _flamebody(cv, pts, lambda u: th(u) * 0.45, lambda u: th(u) * 1.45)   # crescent: razor top, full belly
        tro = c0 * np.clip((u - lo) / 0.08, 0, 1) * np.clip((hi - u) / 0.08, 0, 1)
        cv.over(tro * min(1, 0.5 + op * 1.6), mix(BLK, VIO, smooth(0.35, 1.0, np.abs(rel)) * 0.9))
        # the lensing rim: a thin bright white-lilac ring of bent light hugging the trough's edge
        for sg in (-1, 1):
            rp = [(x_, y_ + sg * float(th(uu)) * (0.47 if sg < 0 else 1.5)) for (x_, y_), uu in zip(pts, us)]
            rc, ru, _ = stroke(cv, rp, lambda uu: (0.45 if sg < 0 else 0.3) * taper(uu, 0.12, 0.88, 0.8, 0.8) + 0.02, lo, hi)
            em = np.clip((ru - lo) / 0.12, 0, 1) * np.clip((hi - ru) / 0.12, 0, 1)
            cv.over(rc * em * min(1, 0.3 + op * 1.6) * (1 - crush) * ((0.85 + 0.15 * np.exp(-((ru - 0.5) / 0.25) ** 2)) if sg < 0 else 0.5 * np.exp(-((ru - 0.5) / 0.25) ** 2)), LAV if sg < 0 else hexc("f4eeff"))
        seam, su, _ = stroke(cv, pts, lambda uu: (0.3 + 0.4 * crush) * taper(uu, 0.2, 0.8, 0.8, 0.8), lo, hi)
        seam = seam * np.clip((su - lo) / 0.12, 0, 1) * np.clip((hi - su) / 0.12, 0, 1)
        cv.over(seam * (0.6 + 0.4 * crush) * (1 - flash), VIO2)
        if flash > 0:
            yv = float(yc(0.5))
            fl, _, _ = stroke(cv, [(x0 + 4, float(yc(0.05))), (cx, yv), (x1 - 4, float(yc(0.95)))], lambda uu: 0.8 * taper(uu, 0.5, 0.5, 1.5, 1.5) * (1 - flash) + 0.02)
            cv.over(fl * (1 - flash), LAV)
            cv.over(star(cv, cx, yv, H * 0.4 * (1 - flash ** 0.5) + 0.3, 1 - flash), LAV)
        cv.glow(VIO, 2.0, 0.45 * op * (1 - flash))
        cv.fade(1 - smooth(0.88, 1.0, p))
        out.append(cv.frame())
    return out


# ================================================================ R18 분광검 Spectrum: white light split by a prism
SPEC = [hexc(c) for c in ("ff3b3b", "ff9a2e", "ffe23a", "3fe06a", "35c6ff", "4a6dff", "a24bff")]


PRISM3 = [(hexc("ff3d6e"), hexc("ffb36b")), (hexc("39e58a"), hexc("e8ff70")), (hexc("5a6bff"), hexc("b86bff"))]


def prism(q):
    """An arc slash of white light, needle-sharp at the hilt, sweeps up to a small faceted crystal set at the top of
    the arc and leaves it split three ways: three thin curved blades of coloured light that carry on the arc's sweep,
    fanning slightly apart, each with a white-hot core, warm to cool along its length, ending in a needle. The crystal
    flares as the light splits; glints run along the blades; then the blades slip free of the crystal and fly apart
    as coloured needles while the white cut drains away."""
    W, H = q["W"], q["H"]; v = q["v"]
    WHITE, GLASS, GLASS2, INKC = hexc("ffffff"), hexc("e6f6ff"), hexc("9fc4e0"), hexc("15151f")
    UC = 0.44
    def A(u): return (4 + (W - 8) * u, H * 0.74 - H * 0.5 * math.sin(math.pi * u))
    px, py = A(UC)
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        shoot = ease_out(phase(p, -0.05, 0.16))
        fan = ease_out(phase(p, 0.1, 0.32))
        part = phase(p, 0.58, 0.95); pe = ease_in(part)
        flare = math.sin(math.pi * phase(p, 0.08, 0.4))
        lo_ = pe
        us = np.linspace(0, UC, 22)
        wl = [A(u) for u in us]
        cov, u, ac = stroke(cv, wl, lambda u: 0.85 * np.clip((u - lo_) / 0.5, 0, 1) ** 1.1 + 0.05, lo_, shoot)
        cv.over(cov, WHITE)
        k_ = 1 - pe
        cx_, cy_ = A(UC * shoot)                       # the crystal grows at the arc's leading point until it sets
        if True:
            sh = [(0, -4.6), (2.2, -1.4), (1.5, 3.2), (0, 4.8), (-1.5, 3.2), (-2.2, -1.4)]
            P = xf(sh, cx_, cy_, 1.57, 1.25 * (0.35 + 0.65 * shoot))
            pg = polygon(cv, P)
            cv.over(pg * 0.95 * k_, mix(GLASS, GLASS2, smooth(cy_ - 6, cy_ + 6, cv.yy) * 0.7 * (1 - flare)))
            for a_, b_ in zip(P, P[1:] + P[:1]):
                e_, _, _ = stroke(cv, [a_, b_], 0.22)
                cv.over(e_ * 0.8 * k_, hexc("7fa8cc"))
            for j, (a_, b_) in enumerate(zip(P, P[1:] + P[:1])):
                if j % 2 == 0:
                    fc = polygon(cv, [a_, b_, (cx_, cy_)])
                    cv.over(fc * 0.55 * k_, WHITE if j == 0 else hexc("cfe8ff"))
        if fan > 0:
            for k, (c0, c1) in enumerate(PRISM3):
                kk = k - 1
                t0 = 0.55 * pe
                t1 = (0.2 + 0.8 * fan) * (1 - 0.15 * abs(kk)) * (1 - 0.1 * pe)
                if t1 - t0 < 0.03: continue
                ts = np.linspace(t0, t1, 22)
                pts = []
                for t in ts:
                    x, y = A(UC + (1 - UC) * t)
                    y += kk * H * (0.2 * fan + 0.22 * pe) * t ** 1.25
                    x += pe * W * 0.06 * (1 + kk * 0.5)
                    pts.append((x, y))
                wmax = 2.3 * (1 - 0.5 * part)
                hw = lambda uu: wmax * (0.45 + 0.55 * np.clip(uu / 0.12, 0, 1)) * (1 - uu) ** 0.85 if pe < 0.05 else wmax * np.sin(np.pi * np.clip(uu, 0, 1)) ** 0.6 * (1 - uu) ** 0.5
                hal, u, ac = stroke(cv, pts, lambda uu: hw(uu) * 3.2 + 0.6)
                cv.under(hal * 0.55 * smooth(1.0, 0.0, np.abs(ac)) ** 1.3, mix(c0, c1, u))
                cov, u, ac = stroke(cv, pts, hw)
                core = smooth(0.6, 0.0, np.abs(ac))
                glint = np.exp(-((u - ((p * 2.0 + k * 0.2) % 1.2)) / 0.06) ** 2) * (part == 0)
                hue = mix(mix(c0, c1, smooth(0.0, 0.85, u)), WHITE, smooth(0.2, 0.0, u) * 0.5)
                col = mix(hue, WHITE, np.clip(core * (1.0 - 0.6 * u) + glint * 0.8, 0, 1))
                cv.under(cov, col)
        if True:
            cv.over(star(cv, cx_, cy_ - 0.5, 4.0 + 8.0 * flare, k_ * (0.6 + 0.4 * max(flare, math.sin(f * 1.7)))), WHITE)
        cv.glow((255, 255, 255), 1.6, 0.4 * (1 - part) + 0.3 * flare)
        cv.glow((214, 200, 255), 2.6, 0.3 * fan * (1 - part))
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


# ================================================================ R19 운해검 Sea of Clouds: a cloud band over a razor edge
def cloud(q):
    """A sea-of-clouds band riding a razor edge: the underside is one crisp, bright cutting line, longer than the cloud
    and sharp at both ends; above it the cloud is swept back along the motion like a wave - big heads near the front,
    smaller ones trailing back to a point at the hilt, every head leaning back - sunlit white on top, a deep sky-blue
    underside and blue folds between the heads, a slate line keeping it crisp against the sky. The edge slashes
    across and the cloud boils up out of it; it rolls; then it is drawn out backward into long flat wisps that thin
    away, the edge fading from its ends."""
    W, H = q["W"], q["H"]; v = q["v"]
    WHITE, LIT, SKY, SKY2, EDGE, INKC = hexc("ffffff"), hexc("f4f8ff"), hexc("8fc3ef"), hexc("4f8fd0"), hexc("e8fbff"), hexc("2f5385")
    r_ = random.Random(4800 + v)
    x0, x1 = 3.0, W - 3.0
    ey = lambda x: H * 0.82 - H * 0.12 * math.sin(math.pi * (x - x0) / (x1 - x0))
    def env(u): return float(np.clip(u / 0.72, 0, 1) ** 1.3 * np.clip((1 - u) / 0.28, 0, 1) ** 0.7)
    bil = []
    for k in range(20):
        u = 0.1 + 0.82 * (k + r_.uniform(-0.4, 0.4)) / 19
        front = k % 3 == 0
        bil.append(dict(u=u, r=(1.6 + H * 0.26 * env(u)) * r_.uniform(0.6, 1.15) * (0.7 if front else 1.0),
                        up=(0.25 if front else 0.75) + r_.uniform(0, 0.3), ph=r_.uniform(0, 6)))
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        slash = ease_out(phase(p, -0.05, 0.15))
        swell = ease_out(phase(p, 0.05, 0.36))
        lift = phase(p, 0.55, 1.0)
        ex = np.clip((cv.xx - x0) / (x1 - x0), 0, 1)
        edge_y = H * 0.82 - H * 0.12 * np.sin(np.pi * ex)
        body = np.zeros(cv.a.shape)
        for b in sorted(bil, key=lambda b: -b["up"]):
            if b["u"] > slash + 0.02: continue
            x = x0 + (x1 - x0) * b["u"] + 1.0 * math.sin(f * 0.6 + b["ph"]) - lift * W * 0.12 * (1 - b["u"])
            r = b["r"] * swell
            if r < 0.3: continue
            y = ey(x0 + (x1 - x0) * b["u"]) - r * b["up"] - lift * H * 0.1 * b["up"]
            sx_ = 1.15 + 2.2 * lift; sy_ = 1 - 0.6 * lift
            lx = (cv.xx - x) / (r * sx_); ly = (cv.yy - y) / (r * sy_)
            lx = lx + ly * 0.45
            d = np.hypot(lx, ly) * r
            m = np.clip((r - d) * cv.S + 0.5, 0, 1)
            if lift > 0:
                st = fbm(cv.xx * 0.03 + b["ph"], cv.yy * 0.7, 5)
                m = m * smooth(lift * 0.8, lift * 0.8 + 0.25, st + 0.35 - 0.35 * np.abs(ly))
            sh = smooth(0.0, 0.95, ly + lx * 0.15)
            col = mix(mix(WHITE, LIT, 0.4), SKY, sh)
            col = mix(col, SKY2, smooth(0.65, 1.0, sh) * 0.65)
            col = mix(col, (255, 255, 255), smooth(-0.3, -0.85, ly - lx * 0.3) * 0.8)
            rim = np.clip(1 - np.abs(r - d) * cv.S / 1.1, 0, 1) * smooth(-0.7, 0.1, ly) * body
            cv.over(m, col)
            cv.over(rim * (1 - lift) * 0.85, SKY2)
            body = np.maximum(body, m)
        cv.erase(smooth(-0.4, 0.4, cv.yy - edge_y) * (1 - lift))
        near = smooth(6, 0, edge_y - cv.yy) * (1 - lift) * (cv.a > 0)
        cv.over(near * 0.7, SKY2)
        hold = 1 - smooth(0.5, 0.8, p)
        lo_ = 0.5 * ease_in(lift); hi_ = 1 - 0.5 * ease_in(lift)
        pts = [(x, ey(x)) for x in np.linspace(x0, x1, 60)]
        ce, u, ac = stroke(cv, pts, lambda u: 0.85 * taper(u, 0.22, 0.78, 0.8, 0.8) + 0.02, max(0, lo_), min(slash, hi_))
        cv.over(ce * hold, mix(EDGE, WHITE, 1 - np.abs(ac)))
        cv.outline(INKC, 0.55, thresh=0.35, alpha=0.85 * (1 - smooth(0.6, 0.85, p)))
        cv.glow(SKY, 1.4, 0.25 * (1 - smooth(0.6, 0.85, p)))
        cv.fade(1 - smooth(0.8, 1.0, p))
        out.append(cv.frame())
    return out


def _puff(cv, x, y, r, seed, a=1.0, thin=0.0, STEAM=(244, 246, 248), SHADE=(172, 186, 204)):
    """A puff of steam: a little cluster of round heads, lit white on top, grey-blue underneath; `thin` (0..1) breaks
    it up into rags as it disperses."""
    r_ = random.Random(seed)
    m = np.zeros(cv.a.shape)
    for k in range(4):
        ox, oy = r_.uniform(-0.6, 0.6) * r, r_.uniform(-0.35, 0.3) * r
        rk = r * r_.uniform(0.45, 0.7) * (1.0 if k == 0 else 0.85)
        m = np.maximum(m, disc(cv, x + ox, y + oy, rk))
    if thin > 0:
        nz = fbm(cv.xx * 0.4 + seed, cv.yy * 0.4, 3)
        m = m * smooth(thin * 0.7, thin * 0.7 + 0.15, nz)
    col = mix(STEAM, SHADE, smooth(y - r * 0.4, y + r * 0.7, cv.yy))
    return m * a, col


# ================================================================ R20 기계검 Clockwork: a brass gear rolling on steam
def clockwork(q):
    """A clockwork slash: a crescent cut whose outer, cutting edge is an arc of one giant gear - a row of sharp
    steel teeth running along the arc - with a band of dark brass inside it, pierced by partial spoke windows and
    studded with rivets, pointed at both ends like any slash. The gear turns along the cut: the teeth, windows and
    rivets scroll in the cut direction every frame, steel smear arcs trailing behind the teeth and orange sparks
    spraying off the leading edge. It sweeps out along the arc; it grinds; then it seizes - the teeth stop dead, a
    single vent of steam blows out of it - and it fades out."""
    W, H = q["W"], q["H"]; v = q["v"]
    BR1, BR2, STEEL0, STEEL, STEEL2, SPARK, INKC = (hexc(c) for c in ("5a4018", "a8843f", "4a5562", "9aa8b8", "eef4fa", "ffae3a", "120c06"))
    STEAM, SSHADE = (250, 252, 255), hexc("b9d3ea")
    R1 = W * 0.625
    cx, cy1 = W / 2, H * 0.2 + R1                   # the giant gear's centre, far below the frame
    dy2 = W * 0.434; R2 = R1 + dy2 - H * 0.3         # the inner circle that cuts the crescent to points at both ends
    nT = 56; pitch = 2 * math.pi / nT
    Ht = H * 0.085
    out = []
    cv0 = Canvas(W, H)
    dx, dyy = cv0.xx - cx, cv0.yy - cy1
    rr = np.hypot(dx, dyy); th = np.arctan2(dyy, dx)
    rr2 = np.hypot(cv0.xx - cx, cv0.yy - (cy1 + dy2))
    # the angular span of the crescent (where the two circles cross)
    xs_ = np.linspace(0, W, 400)
    def top1(x): return cy1 - np.sqrt(np.maximum(R1 ** 2 - (x - cx) ** 2, 0))
    def top2(x): return cy1 + dy2 - np.sqrt(np.maximum(R2 ** 2 - (x - cx) ** 2, 0))
    inside = xs_[top1(xs_) < top2(xs_)]
    xa, xb = float(inside.min()) + 1.0, float(inside.max()) - 1.0
    tha, thb = math.atan2(top1(xa) - cy1, xa - cx), math.atan2(top1(xb) - cy1, xb - cx)
    span = np.clip((th - tha) / (thb - tha), 0, 1)
    thick = np.clip(rr2 - R2, 0, None)              # distance inside the crescent from its inner edge
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        reach = ease_out(phase(p, -0.04, 0.24))
        seize = phase(p, 0.6, 0.66)
        fstop = min(f, int(0.62 * (q["N"] - 1)))
        ph = fstop * 0.5 * pitch                     # half a tooth pitch a frame, in the cut direction
        spd = (1 - seize) * min(1.0, reach * 2)
        rev = smooth(reach + 0.02, reach - 0.04, span)          # revealed along the cut
        endt = np.clip(np.minimum(span, 1 - span) / 0.18, 0, 1) ** 0.8   # teeth and body taper to points at both ends
        ft = np.clip((reach - span) / 0.14, 0, 1) ** 0.8 if reach < 0.999 else 1.0   # the growing end is a point too
        endt = endt * ft
        kk = ((th - tha - ph) / pitch) % 1.0
        tooth = np.clip(1 - np.abs(kk - 0.42) / 0.36, 0, 1) ** 1.25 * (kk < 0.78)
        rout = R1 + Ht * tooth * endt
        body = np.clip((rout - rr) * cv.S + 0.5, 0, 1) * np.clip((rr2 - R2) * cv.S + 0.5, 0, 1) * rev
        frac = thick / (thick + np.clip(R1 - rr, 0, None) + 1e-3)          # 0 at the inner edge .. 1 at the outer
        body = body * np.clip((frac - (1 - ft)) * 6 + 0.5, 0, 1)
        light = smooth(R1 + Ht, R1 - H * 0.2, rr)
        steel_band = rr > R1 - H * 0.07
        col = np.where(steel_band[..., None], mix(STEEL, STEEL2, np.clip(0.4 + 0.6 * tooth, 0, 1)), mix(BR1, BR2, light * 0.8))
        hb_ = np.exp(-((rr - (R1 - H * 0.155)) / (H * 0.014)) ** 2) * (thick > H * 0.04) * (1 - steel_band)
        col = mix(col, (246, 214, 140), hb_ * 0.85)                      # a polished brass highlight band
        col = mix(col, STEEL0, smooth(R1 - H * 0.055, R1 - H * 0.075, rr) * smooth(R1 - H * 0.095, R1 - H * 0.075, rr))
        # partial spoke windows and rivets, scrolling with the gear
        kw = ((th - tha - ph) / (pitch * 5)) % 1.0
        win = np.clip(np.minimum(np.minimum(rr - (R1 - H * 0.24), (R1 - H * 0.11) - rr), thick - H * 0.03) * cv.S + 0.5, 0, 1) * \
              np.clip((0.3 - np.abs(kw - 0.5)) * pitch * 5 * rr * cv.S * 0.5, 0, 1)
        win2 = np.clip(np.minimum(np.minimum(rr - (R1 - H * 0.24) - 0.9, (R1 - H * 0.11) - rr - 0.9), thick - H * 0.03 - 0.9) * cv.S + 0.5, 0, 1) * \
               np.clip((0.3 - np.abs(kw - 0.5)) * pitch * 5 * rr * cv.S * 0.5 - 1.6, 0, 1)
        cv.over(body * (1 - win * 0.92), col)
        bev = np.clip(win - win2, 0, 1) * body                            # bevelled window edges: lit above, shaded below
        cv.over(bev * 0.9, np.where((rr > R1 - H * 0.175)[..., None], np.array([250, 226, 160], float), np.array([52, 34, 12], float)))
        kr = ((th - tha - ph) / (pitch * 5)) % 1.0
        for (rk, ko) in ((R1 - H * 0.09, 0.0),):
            ang_c = tha + ph + (np.floor((th - tha - ph) / (pitch * 5)) + ko) * pitch * 5
            rx, ry = cx + np.cos(ang_c) * rk, cy1 + np.sin(ang_c) * rk
            rv = np.clip((H * 0.022 - np.hypot(cv.xx - rx, cv.yy - ry)) * cv.S + 0.5, 0, 1)
            cv.over(rv * body * (thick > H * 0.05), mix(BR2, (255, 226, 160), 0.4))
        cv.outline(INKC, 0.55, thresh=0.45)
        # smear arcs trailing behind the teeth, and ghost teeth
        if spd > 0.05:
            for j in range(1, 3):
                kj = ((th - tha - ph + j * 0.16 * pitch) / pitch) % 1.0
                tj = np.clip(1 - np.abs(kj - 0.42) / 0.36, 0, 1) ** 1.25 * (kj < 0.78)
                gj = np.clip((R1 + Ht * tj * endt - rr) * cv.S + 0.5, 0, 1) * (rr > R1 - 0.5) * rev
                cv.under(gj * spd * (0.45 - 0.15 * j), STEEL2)
            for k3 in range(3):
                a0 = tha + (thb - tha) * (reach * 0.92 - 0.22 - 0.25 * k3) + (f % 2) * 0.01
                a1 = a0 + (thb - tha) * 0.16
                rr3 = R1 + Ht * (1.25 + 0.25 * k3)
                arc = [(cx + math.cos(a) * rr3, cy1 + math.sin(a) * rr3) for a in np.linspace(a0, a1, 16)]
                c3, u3, _ = stroke(cv, arc, lambda u: 0.55 * u ** 1.2 + 0.04)
                cv.over(c3 * spd * u3 ** 0.8 * 0.9, (255, 255, 255))
        # sparks off the leading edge
        if spd > 0.2 and reach > 0.3:
            r2 = random.Random(4950 + f)
            ah = tha + (thb - tha) * min(reach, 0.97)
            bx, by = cx + math.cos(ah) * (R1 + Ht), cy1 + math.sin(ah) * (R1 + Ht)
            for i in range(5):
                a = ah + math.pi / 2 + r2.uniform(-0.5, 0.5) - math.pi; L = r2.uniform(3, 7); d0 = r2.uniform(0, 2)
                sp, _, _ = stroke(cv, [(bx + math.cos(a) * d0, by + math.sin(a) * d0), (bx + math.cos(a) * (d0 + L), by + math.sin(a) * (d0 + L))],
                                  lambda u: 0.4 * (1 - u) + 0.05)
                cv.over(sp * spd, mix(SPARK, (255, 250, 220), 0.5))
        # the seize: one vent of steam blown back out of the crescent's belly
        cv.glow(STEEL2, 1.2, 0.25)
        cv.fade(1 - smooth(0.76, 0.95, p))
        end = phase(p, 0.52, 1.0)
        if end > 0:
            ve = ease_out(phase(end, 0.0, 0.8))
            am = tha + (thb - tha) * 0.5
            bx, by = cx + math.cos(am) * (R1 - H * 0.12), cy1 + math.sin(am) * (R1 - H * 0.12)
            for k2 in range(5):
                t2 = (k2 + 1) / 5.0
                sx, sy = bx - W * 0.2 * ve * t2, by - H * 0.35 * ve * t2 ** 1.3
                pa = 0.95 * (1 - t2 * 0.4) * math.sin(math.pi * min(1, end * 1.15) ** 0.7)
                m, c = _puff(cv, sx, sy, H * (0.07 + 0.11 * t2) * (0.6 + 0.4 * ve), 70 + k2, pa, 0.3 * ve * t2, STEAM, SSHADE)
                cv.over(m * 0.85 * (1 - smooth(0.88, 1.0, p)), c)
        out.append(cv.frame())
    return out

def _flamebody(cv, pts, wt, wb):
    """Coverage of a shape lying along `pts` whose half-width above the line is wt(u) and below it wb(u)."""
    d, u, side = polyline(cv, pts)
    hw = np.where(side < 0, wt(u), wb(u))
    return np.clip((hw - d) * cv.S + 0.5, 0, 1) * (hw > 0.05), u, d / np.maximum(hw, 1e-3)



def pc_violet_streak(q):
    return pc_streak(q, core=hexc("efe6ff"), halo=hexc("8a5cff"))



def pc_soul_tongue(q):
    """Soul: a flame tongue torn loose from the tail - a pale cyan S-curved lick, white at its heart and deep blue at
    its rim, curling tighter as it flies and thinning out."""
    W, H, v, n = _pf(q); out = []
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        c_ = (1 if v == 0 else -1) * (0.6 + 1.6 * p)
        pts = [(W - 2 - (W - 4) * t, H / 2 + c_ * H * 0.28 * math.sin(math.pi * t * 1.3) * t) for t in np.linspace(0, 1, 24)]
        wd = lambda u: H * 0.3 * (1 - 0.55 * p) * np.clip(u / 0.25, 0, 1) ** 0.6 * (1 - u) ** 1.3
        c0, u, ac = stroke(cv, pts, wd)
        c1, _, _ = stroke(cv, pts, lambda u: wd(u) * 0.55)
        cv.over(c0, mix(hexc("2f7fc0"), hexc("7fd6f0"), 1 - u))
        cv.over(c1, mix(hexc("ffffff"), hexc("c9f6ff"), u))
        cv.outline(hexc("0a1630"), 0.45, thresh=0.45)
        cv.glow(hexc("4fb8e8"), 1.0, 0.5)
        cv.fade(1 - smooth(0.5, 1.0, p)); out.append(cv.frame())
    return out



def pc_prism_needle(q):
    """Spectrum: a thin needle of one beam's colour spinning out, a white core down its length, dimming at the end."""
    W, H, v, n = _pf(q); out = []
    c0, c1 = PRISM3[v % 3]
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        L = (W - 2) * (1 - 0.4 * p)
        cov, u, ac = stroke(cv, [(W / 2 - L / 2, H / 2), (W / 2 + L / 2, H / 2)], lambda u: H * 0.4 * np.sin(np.pi * u) ** 0.8 * (1 - 0.4 * p))
        cv.over(cov, mix(mix(c1, c0, u), (255, 255, 255), smooth(0.6, 0.0, np.abs(ac)) * 0.8))
        cv.glow(c0, 0.8, 0.6)
        cv.fade(1 - smooth(0.5, 1.0, p)); out.append(cv.frame())
    return out



def pc_saw_tooth(q):
    """Clockwork: a steel saw tooth snapped off the seizing wheel, tumbling, a glint on its edge."""
    W, H, v, n = _pf(q); out = []
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        P = xf([(-1.0, 0.7), (1.0, 0.7), (0.7, -1.0)], W / 2, H / 2, p * 6 + v, W * 0.36)
        pg = polygon(cv, P)
        cv.over(pg, mix(hexc("eef4fa"), hexc("6b7888"), smooth(0, H, cv.yy)))
        cv.over(star(cv, P[2][0], P[2][1], 2.6, 1 - p), (255, 255, 255))
        cv.outline(hexc("120c06"), 0.45, thresh=0.45)
        cv.fade(1 - smooth(0.6, 1.0, p)); out.append(cv.frame())
    return out


# ================================================================ companion pieces (qiart.piece)
def _pf(q):
    return q["W"], q["H"], q["v"], q["N"]


def pc_spark_arc(q):
    """Magnet: a tiny blue electric spark - a zigzag that flickers, breaks into two and goes out."""
    W, H, v, n = _pf(q); r_ = random.Random(5100 + v); out = []
    pts0 = [(1.5 + (W - 3) * t, H / 2 + (r_.uniform(-1, 1) * H * 0.32 if 0 < i < 5 else 0)) for i, t in enumerate(np.linspace(0, 1, 6))]
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        pts = [(x, y + (r_.uniform(-0.6, 0.6) if 0 < i < 5 else 0)) for i, (x, y) in enumerate(pts0)]
        gap = smooth(0.4, 1.0, p)
        for lo, hi in ((0, 0.5 - 0.25 * gap), (0.5 + 0.25 * gap, 1)):
            c, u, ac = stroke(cv, pts, lambda uu: 0.55 * (1 - 0.6 * p), lo, hi)
            cv.over(c, mix((255, 255, 255), (150, 205, 255), np.abs(ac)))
        cv.glow((63, 140, 255), 1.0, 0.7)
        cv.fade(1 - smooth(0.6, 1.0, p)); out.append(cv.frame())
    return out


def pc_magnet_needle(q):
    """Lodestone: a loose iron splinter dragged in toward the edge, nose first - the same kinked, double-pointed
    splinter as the blade's, a blue field streak behind it; it snaps into the edge and is gone."""
    W, H, v, n = _pf(q); r_ = random.Random(4250 + v); loc = _shard_local(r_, 1, 1); out = []
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        sm, u, _ = stroke(cv, [(W * 0.05, H / 2), (W * 0.55, H / 2)], lambda u: H * 0.16 * u + 0.05)
        cv.over(sm * u * 0.8 * (1 - p), hexc("6fb0ff"))
        _iron_batch(cv, [(xf(loc, W * 0.68, H / 2, 0.0, W * 0.27, 1.0 + 0.3 * p), 1.0, 0.5 + 0.5 * p)])
        cv.outline(hexc("0a1030"), 0.4, thresh=0.4)
        cv.glow(hexc("3f8cff"), 0.9, 0.55)
        cv.fade(1 - smooth(0.65, 1.0, p)); out.append(cv.frame())
    return out


def pc_magnet_shard(q):
    """Magnet: one iron splinter flung off the field, turning end over end, a blue spark tail; it dims to cold iron."""
    return magnet_shard(q)


def pc_glint(q, cols=None):
    """A star glint that blooms, turns a little and closes."""
    W, H, v, n = _pf(q); out = []
    cols = cols or [((255, 255, 255), (207, 230, 255))]
    core, halo = cols[v % len(cols)]
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        k = math.sin(math.pi * min(1, p * 1.15)) ** 0.7
        cv.over(star(cv, W / 2, H / 2, W * 0.46 * k + 0.3, 1.0), halo)
        cv.over(star(cv, W / 2, H / 2, W * 0.3 * k + 0.2, 1.0), core)
        cv.glow(halo, 0.8, 0.5 * k)
        out.append(cv.frame())
    return out


def pc_silk_fiber(q):
    """Silk: a snapped strand end, whipping into a tightening curl as it drifts, thinning away."""
    W, H, v, n = _pf(q); out = []; sg = 1 if v == 0 else -1
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        e = ease_out(p); pts = [(W - 2.0, H / 2)]; a_ = math.pi; Lr = (W - 4) * (1 - 0.35 * e)
        for i in range(1, 30):
            sab = i / 29
            a_ = math.pi + sg * (1 + 6 * e) * sab ** 2
            pts.append((pts[-1][0] + math.cos(a_) * Lr / 29, pts[-1][1] + math.sin(a_) * Lr / 29))
        c, u, ac = stroke(cv, pts, lambda uu: 0.4 * (1 - 0.6 * uu), soft=0.7)
        sh, _, _ = stroke(cv, [(x, y + 0.5) for x, y in pts], 0.3, soft=0.8)
        cv.over(sh * 0.5, (58, 66, 86)); cv.over(c, (236, 240, 248))
        cv.glow((207, 230, 255), 0.8, 0.4)
        cv.fade(1 - smooth(0.5, 1.0, p)); out.append(cv.frame())
    return out


def pc_paper_crane(q):
    """Paper: a small folded crane, wings beating, rising away; it goes faint as it flies off."""
    return paper_crane(q)


def pc_paper_scrap(q):
    """Paper: a torn scrap of hanji with an ink crease, tumbling (its face turning edge-on and back) and fading."""
    W, H, v, n = _pf(q); r_ = random.Random(5300 + v); out = []
    loc = [(-1, -0.7), (0.9, -0.9), (0.6, 0.8), (-0.8, 0.5)]
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        fl = math.cos(p * 7 + v); sx = 0.25 + 0.75 * abs(fl)
        P = xf([(x * sx, y) for x, y in loc], W / 2, H / 2, 0.4 + p * 2, W * 0.38)
        pg = polygon(cv, P)
        cv.over(pg, mix((251, 248, 240), (185, 193, 210), 0.15 if fl > 0 else 0.55))
        c, _, _ = stroke(cv, [P[0], P[2]], 0.22); cv.over(c * pg * 0.8, (28, 28, 36))
        if v == 1: cv.over(disc(cv, *P[1], 0.9) * pg, (200, 50, 43))
        cv.outline((28, 28, 36), 0.5, thresh=0.45)
        cv.fade(1 - smooth(0.6, 1.0, p)); out.append(cv.frame())
    return out


def pc_thorn_leaf(q):
    """Briar: a leaf torn off the withering vine, green going to straw as it turns over and curls."""
    W, H, v, n = _pf(q); out = []
    G, G2, ST, ASH, INKC = hexc("3f8a3a"), hexc("a8dc6e"), hexc("a68a4a"), hexc("5a5248"), hexc("0e1a10")
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        fl = math.cos(p * 5 + v * 1.3); sy = 0.3 + 0.7 * abs(fl); curl = 0.25 * p
        Ls = W * 0.8
        pts = [(Ls * (t - 0.5), -math.sin(math.pi * t ** 0.8) * Ls * 0.22 * sy + curl * Ls * (t - 0.5) ** 2 * 2) for t in np.linspace(0, 1, 10)] + \
              [(Ls * (t - 0.5), math.sin(math.pi * t ** 0.8) * Ls * 0.22 * sy + curl * Ls * (t - 0.5) ** 2 * 2) for t in np.linspace(1, 0, 10)]
        P = xf(pts, W / 2, H / 2, -0.5 + v * 0.8 + p * 1.2)
        pg = polygon(cv, P)
        dry = smooth(0.15, 0.85, p)
        col = mix(mix(G, G2, 0.35 if fl > 0 else 0.0), mix(ST, ASH, 0.3 if fl > 0 else 0.6), dry)
        cv.over(pg, col)
        c, _, _ = stroke(cv, [P[0], P[9]], 0.22); cv.over(c * pg, mix(G2, (230, 215, 160), dry))
        cv.outline(INKC, 0.5, thresh=0.45)
        cv.fade(1 - smooth(0.65, 1.0, p)); out.append(cv.frame())
    return out


def pc_thorn_chip(q):
    """Briar: a broken-off hooked thorn with a stub of dry stem, tumbling down and dimming."""
    W, H, v, n = _pf(q); out = []
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        ang = p * 3.5 + v * 2
        stem = xf([(-1.0, -0.22), (0.2, -0.28), (0.25, 0.25), (-1.0, 0.2)], W / 2, H / 2, ang, W * 0.38)
        hook = xf([(-0.2, -0.2), (0.25, -0.25), (0.85, -1.0), (0.3, -0.45)], W / 2, H / 2, ang, W * 0.38)
        cv.over(polygon(cv, stem), mix(hexc("a68a4a"), hexc("6b5a34"), smooth(0, H, cv.yy)))
        cv.over(polygon(cv, hook), mix(hexc("3e1c0c"), hexc("c9935c"), smooth(H * 0.7, H * 0.1, cv.yy)))
        cv.outline(hexc("0c140c"), 0.45, thresh=0.45)
        cv.fade(1 - smooth(0.6, 1.0, p)); out.append(cv.frame())
    return out


def pc_obsidian_shard(q):
    """Obsidian: a black glass needle flying out of the shatter, a violet sheen running along it and a white glint
    at its point; it splits into two splinters and goes dark."""
    W, H, v, n = _pf(q); out = []
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        sp = smooth(0.45, 1.0, p) * 2.0
        for half, (lo, hi) in enumerate(((-1, 0.0), (0.0, 1))):
            off = (half - 0.5) * sp
            P = [(W / 2 + lo * (W / 2 - 1.5) + off, H / 2 + 0.2 * off), (W / 2 + 0.0 + off, H / 2 - H * 0.28 + 0.3 * off),
                 (W / 2 + hi * (W / 2 - 1.5) + off, H / 2 + 0.2 * off), (W / 2 + off, H / 2 + H * 0.2 + 0.3 * off)]
            if half == 0: P = [(W / 2 - (W / 2 - 1.5) + off, H / 2), (W / 2 + off, H / 2 - H * 0.28), (W / 2 + off, H / 2 + H * 0.2)]
            else: P = [(W / 2 + off, H / 2 - H * 0.28), (W - 1.5 + off * 0, H / 2), (W / 2 + off, H / 2 + H * 0.2)]
            pg = polygon(cv, P)
            sweep = np.exp(-((cv.xx - W * (0.2 + p)) / 2.5) ** 2)
            cv.over(pg, mix(hexc("0d0a14"), hexc("8a5cff"), np.clip(sweep * 0.8 + smooth(H / 2, H / 2 - H * 0.28, cv.yy) * 0.3, 0, 1)))
        cv.over(star(cv, W - 3, H / 2, 2.4, 1 - p), (255, 255, 255))
        cv.outline(hexc("050308"), 0.45, thresh=0.4)
        cv.fade(1 - smooth(0.6, 1.0, p)); out.append(cv.frame())
    return out


def pc_streak(q, core=(255, 255, 255), halo=(214, 194, 255)):
    """A spark streak: a white-hot needle with a coloured tail that shortens and cools."""
    W, H, v, n = _pf(q); out = []
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        L = (W - 2) * (1 - 0.6 * p)
        c, u, ac = stroke(cv, [(W - 0.5 - L, H / 2), (W - 0.5, H / 2)], lambda uu: H * 0.36 * taper(uu, 0.8, 0.93, 0.9, 0.6) * (1 - 0.4 * p) + 0.03)
        cv.over(c, mix(halo, core, smooth(0.4, 1.0, u)))
        cv.glow(halo, 0.6, 0.5)
        cv.fade(1 - smooth(0.5, 1.0, p)); out.append(cv.frame())
    return out


def pc_soul_wisp(q):
    """Soul: a small loose soul flame, black-cored, rising; it stretches into a thin tongue and goes out."""
    W, H, v, n = _pf(q); out = []
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        r = W * 0.24 * (1 - 0.6 * p); tall = 2.4 + 2.5 * p
        fl = _flame(cv, W / 2, H * 0.78, r, 0.8 * math.sin(f * 1.7 + v), tall, 0)
        cv.over(fl, mix(hexc("c6ecff"), hexc("5fb4ff"), smooth(H * 0.78 - tall * r, H * 0.78 + r, cv.yy) * 0.85))
        if p < 0.6:
            cv.over(_flame(cv, W / 2, H * 0.8, r * 0.62, 0.5 * math.sin(f * 1.7 + v), tall * 0.6) * fl, (255, 255, 255))
            cv.over(_flame(cv, W / 2, H * 0.82, r * 0.42, 0.4 * math.sin(f * 1.7 + v), tall * 0.55) * fl * (1 - p / 0.6), hexc("05060c"))
        cv.outline(hexc("0a1430"), 0.5, thresh=0.45)
        cv.glow(hexc("5fb4ff"), 1.2, 0.5)
        cv.fade(1 - smooth(0.55, 1.0, p)); out.append(cv.frame())
    return out


def pc_gravity_grit(q):
    """Gravity: a sliver of rock torn loose and dragged toward the well, stretched out along its pull: a violet-dark
    stone needle with a hard bright violet rim and a long lavender smear behind it; it thins and splits as it is
    swallowed."""
    W, H, v, n = _pf(q); r_ = random.Random(5700 + v); out = []
    loc = [(1.0, 0.0), (0.35, -0.55 - 0.2 * r_.random()), (-0.4, -0.75), (-0.9, -0.2), (-0.7, 0.6), (0.2, 0.7 + 0.2 * r_.random())]
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        st = 1 + 0.6 * p
        P = [(W * 0.66 + x * W * 0.2 * st, H / 2 + y * H * 0.32 * (1 - 0.4 * p)) for x, y in loc]
        pg = polygon(cv, P)
        nz = fbm(cv.xx * 0.6 + v * 3, cv.yy * 2.0, 31)
        k = smooth(0.5, 1.0, p)
        pg = pg * smooth(k * 0.9 - 0.05, k * 0.9 + 0.1, nz + 0.2)
        cv.over(pg, mix(hexc("6a4c9a"), hexc("1e1030"), smooth(H * 0.25, H * 0.75, cv.yy)))
        sm, u, _ = stroke(cv, [(W * 0.04, H / 2), (W * 0.52, H / 2)], lambda u: H * 0.16 * u ** 1.2 + 0.05)
        cv.under(sm * (0.85 - 0.5 * p) * u, hexc("c9b0ff"))
        cv.outline(hexc("b48cff"), 0.5, thresh=0.4)
        cv.glow(hexc("9b6bff"), 0.8, 0.5)
        cv.fade(1 - smooth(0.7, 1.0, p)); out.append(cv.frame())
    return out

def pc_prism_glint(q):
    """Spectrum: a stray glint of one pure colour, blooming and closing (each variant its own colour)."""
    return pc_glint(q, PRISM_GLINT)


def pc_cloud_wisp(q):
    """Clouds: a long flat wisp drawn off the band - a white streak with a sky-blue underside, tapering to points,
    stretching thinner until it is gone."""
    W, H, v, n = _pf(q); out = []
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        L = (W - 3) * (0.7 + 0.3 * p)
        pts = [(W / 2 - L / 2 + L * t, H * 0.55 + H * 0.12 * math.sin(t * 3 + v)) for t in np.linspace(0, 1, 20)]
        c0, u, rel = _flamebody(cv, pts, lambda u: H * 0.34 * (1 - 0.5 * p) * crescent_w(u, 0.4, 0.8), lambda u: H * 0.16 * (1 - 0.5 * p) * crescent_w(u, 0.4, 0.8))
        col = mix((255, 255, 255), hexc("8fc3ef"), smooth(0.0, 1.0, (cv.yy - H * 0.5) / (H * 0.25)))
        cv.over(c0, col)
        cv.outline(hexc("2f5385"), 0.45, thresh=0.4, alpha=0.85 * (1 - p))
        cv.glow((255, 255, 255), 0.8, 0.35)
        cv.fade(1 - smooth(0.55, 1.0, p)); out.append(cv.frame())
    return out


def pc_steam(q):
    """Clockwork: a jet-puff of steam, swelling and breaking into rags."""
    W, H, v, n = _pf(q); out = []
    for f in range(n):
        p = f / (n - 1); cv = Canvas(W, H)
        m, col = _puff(cv, W / 2, H / 2, W * 0.25 + W * 0.17 * ease_out(p), 90 + v, 1.0, 0.45 * smooth(0.5, 1.0, p),
                       (250, 252, 255), hexc("b9d3ea"))
        cv.over(m, col)
        cv.outline(hexc("7f9bbd"), 0.35, thresh=0.4, alpha=0.6)
        cv.fade(0.9 * (1 - smooth(0.55, 1.0, p))); out.append(cv.frame())
    return out


def pc_cog_spark(q):
    return pc_streak(q, core=(255, 250, 220), halo=hexc("ffae3a"))


# ================================================================ the table
reg = dict(module=MOD, tier="A")
register("magnet", magnet, 160, 44, N, V=1, face="along", life=1.0, length=3.6, material="blend",
         beh={"b": "stay"},
         en="Lodestone Axe", ko="자철검", kind="axe", tint=(0.45, 0.55, 0.75), icon=("#bfe4ff", "#3f8cff", "#141824"), **reg)
piece("magnet", "drawn", pc_magnet_needle, 20, 6, N=6, V=2, face="dir", drag=0.4, count=4, speed=(2.2, 3.2),
      size=(0.3, 0.38), life=(0.32, 0.42), at="along", dir="in", spread=0.35, delay=0, stagger=3)
piece("magnet", "arc", pc_spark_arc, 16, 6, N=6, V=2, face="dir", drag=3.0, count=2, speed=(0.8, 1.6), size=(0.28, 0.4),
      life=(0.2, 0.3), at="along", dir="out", spread=0.8, delay=2, stagger=5)
register("silk", silk, 160, 40, N, V=2, face="along", life=1.2, length=4.0, material="blend",
         beh={"b": "stay"},
         en="Silkthread Saber", ko="은사검", kind="saber", tint=(0.92, 0.94, 1.0), icon=("#ffffff", "#e6ecf6", "#7d8aa3"), **reg)
piece("silk", "glint", pc_glint, 12, 12, N=6, V=1, face="xyz", drag=0.5, count=3, speed=(1.2, 2.0), size=(0.36, 0.48),
      life=(0.45, 0.6), at="start", dir="fwd", spread=0.15, delay=4, stagger=0)
register("paper", paper, 160, 40, N, V=1, face="along", life=0.9, length=2.8, material="blend",
         beh={"b": "stay"},
         en="Folded Paper Dagger", ko="종이검", kind="dagger", tint=(1.0, 0.98, 0.94), icon=("#fffdf7", "#c9cfdc", "#1c1c24"), **reg)
piece("paper", "crane", pc_paper_crane, 24, 24, N=6, V=2, face="xyz", gravity=-0.6, drag=1.0, count=2, speed=(1.4, 2.2),
      size=(0.55, 0.7), life=(0.8, 1.0), at="start", dir="up", spread=0.7, delay=9, stagger=3)
piece("paper", "scrap", pc_paper_scrap, 10, 10, N=6, V=2, face="xyz", gravity=2.5, drag=2.0, count=2, speed=(1.0, 2.0),
      size=(0.16, 0.22), life=(0.5, 0.7), at="along", dir="out", spread=0.6, delay=9, stagger=3)
register("thorn", thorn, 160, 44, N, V=2, face="along", life=1.3, length=3.6, material="blend",
         beh={"b": "stay"},
         en="Briar Sword", ko="형극검", kind="sword", tint=(0.3, 0.5, 0.25), icon=("#86c060", "#2f6e2e", "#3e1c0c"), **reg)
piece("thorn", "leaf", pc_thorn_leaf, 14, 14, N=6, V=2, face="xyz", gravity=1.5, drag=2.5, spin=240, count=2, speed=(0.5, 1.0),
      size=(0.32, 0.42), life=(0.6, 0.8), at="along", dir="down", spread=0.6, delay=12, stagger=5)
piece("thorn", "chip", pc_thorn_chip, 12, 12, N=6, V=2, face="xyz", gravity=6.0, drag=1.0, spin=200, count=3, speed=(0.4, 1.0),
      size=(0.2, 0.26), life=(0.35, 0.5), at="along", dir="down", spread=0.8, delay=18, stagger=4)
register("obsidian", obsidian, 160, 48, N, V=2, face="along", life=1.1, length=4.0, material="blend",
         beh={"b": "stay"},
         en="Obsidian Greatsword", ko="흑요검", kind="greatsword", tint=(0.3, 0.22, 0.45), icon=("#d6c2ff", "#3a2a55", "#0d0a14"), **reg)
piece("obsidian", "shard", pc_obsidian_shard, 18, 8, N=6, V=1, face="dir", gravity=6.0, drag=1.0, count=5, speed=(2.0, 4.0),
      size=(0.3, 0.42), life=(0.4, 0.6), at="along", dir="out", spread=0.7, delay=13, stagger=3)
piece("obsidian", "spark", pc_violet_streak, 16, 4, N=6, V=1, face="dir", gravity=2.0, drag=2.0, count=3, speed=(3.0, 5.0),
      size=(0.28, 0.36), life=(0.18, 0.25), at="along", dir="out", spread=0.5, delay=13, stagger=2)
register("soul", soul, 160, 56, N, V=1, face="along", life=1.0, length=3.8, material="blend",
         beh={"b": "fly", "speed": 11, "range": 10, "pierce": 1},
         en="Soul Lantern Longsword", ko="혼등검", kind="longsword", tint=(0.75, 0.92, 1.0), icon=("#c9f6ff", "#7fd6f0", "#020308"), **reg)
piece("soul", "tongue", pc_soul_tongue, 20, 10, N=6, V=2, face="dir", gravity=-1.5, drag=1.5, count=3, speed=(0.8, 1.4),
      size=(0.5, 0.62), life=(0.5, 0.7), at="along", dir="up", spread=0.6, delay=11, stagger=5)
register("gravity", gravity, 160, 60, N, V=1, face="along", life=1.1, length=3.8, material="blend",
         beh={"b": "stay"},
         en="Gravity Mace", ko="중력검", kind="mace", tint=(0.5, 0.3, 0.85), icon=("#e6dcff", "#5a24c8", "#06040c"), **reg)
piece("gravity", "grit", pc_gravity_grit, 20, 6, N=6, V=2, face="dir", drag=0.3, count=4, speed=(1.6, 2.6),
      size=(0.34, 0.42), life=(0.5, 0.7), at="along", dir="in", spread=0.5, delay=2, stagger=8)
piece("gravity", "crush", pc_violet_streak, 16, 4, N=6, V=1, face="dir", drag=2.0, count=3, speed=(3.5, 5.0),
      size=(0.32, 0.42), life=(0.16, 0.22), at="centre", dir="out", spread=0.8, delay=17, stagger=0)
register("prism", prism, 160, 44, N, V=1, face="along", life=0.9, length=3.8, material="blend",
         beh={"b": "stay"},
         en="Spectrum Sword", ko="분광검", kind="sword", tint=(0.95, 0.97, 1.0), icon=("#ffffff", "#39e58a", "#5a6bff"), **reg)
piece("prism", "needle", pc_prism_needle, 20, 4, N=6, V=3, face="dir", drag=1.5, count=2, speed=(2.5, 4.0),
      size=(0.32, 0.42), life=(0.3, 0.4), at="tip", dir="fwd", spread=1.4, delay=10, stagger=3)
register("cloud", cloud, 160, 40, N, V=2, face="along", life=1.4, length=3.8, material="blend",
         beh={"b": "stay"},
         en="Sea of Clouds Longsword", ko="운해검", kind="longsword", tint=(0.9, 0.95, 1.0), icon=("#ffffff", "#8fc3ef", "#2f5385"), **reg)
piece("cloud", "wisp", pc_cloud_wisp, 28, 8, N=6, V=2, face="dir", drag=1.5, count=3, speed=(0.8, 1.4),
      size=(0.7, 0.9), life=(0.6, 0.9), at="along", dir="back", spread=0.3, delay=14, stagger=4)
register("clockwork", clockwork, 160, 48, N, V=1, face="along", life=1.0, length=3.6, material="blend",
         beh={"b": "stay"},
         en="Clockwork Axe", ko="기계검", kind="axe", tint=(0.6, 0.65, 0.7), icon=("#eef4fa", "#9aa8b8", "#6e5022"), **reg)
piece("clockwork", "spark", pc_cog_spark, 12, 4, N=6, V=1, face="dir", gravity=6.0, drag=1.0, count=4, speed=(3.0, 5.0),
      size=(0.2, 0.28), life=(0.2, 0.3), at="along", dir="back", spread=0.6, delay=1, stagger=10)
piece("clockwork", "tooth", pc_saw_tooth, 10, 10, N=6, V=2, face="xyz", gravity=6.0, drag=0.8, count=2, speed=(2.5, 4.0),
      size=(0.14, 0.2), life=(0.4, 0.55), at="centre", dir="random", spread=1.0, delay=13, stagger=0)
piece("clockwork", "steam", pc_steam, 16, 16, N=6, V=2, face="xyz", gravity=-1.2, drag=2.0, count=2, speed=(0.8, 1.4),
      size=(0.4, 0.55), life=(0.6, 0.8), at="centre", dir="up", spread=0.5, delay=12, stagger=2)
