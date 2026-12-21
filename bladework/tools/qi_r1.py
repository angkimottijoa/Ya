"""Sword qi R1-R10 (docs/sword_qi_design.md section 10-2): ten ordinary (tier A) swords, each with a picture of its own.
See tools/qiart.py for the conventions (along pictures: the blade travels left to right; xyz pictures face the eye).

    R1 wind       풍인검  a thin green wind-crescent wrapped in streaming air lines that curl at their tails; unravels
    R2 chain      사편검  a whip of arrow-head steel links on a red-jointed cable, a wave running down it; reels back in
    R3 earth      지맥검  a jagged ground fissure glowing orange between broken lips, rock chips thrown up; cools, closes
    R4 venom      독아검  two hooked serpent fangs, acid green on black, venom dripping off; corrode away
    R5 mirror     경면검  a saber stroke made of triangular mirror facets, a glint sweeping it; shatters apart
    R6 sand       사막검  a golden dune (lit windward face, shadowed lee, ripples) that erodes and streams away
    R7 magma      용암검  a black crust slab with glowing seams (v0) that bursts in lava and crust shards (v1)
    R8 smoke      연영검  a razor-thin line drawn by a white glint that turns into a curling smoke tail
    R9 swordrain  검우검  a vertical crescent qi blade falling point-first, planting with a held crescent flash, dissolving upward (falls)
    R10 resonance 공명검  a struck silver line along the cut, bronze ripples at the strike; a strong crescent sound wave lifts off it on each of three beats
"""
import math, random
import numpy as np
from qiart import (Canvas, register, piece, stroke, crescent_w, taper, arc_pts, curve, noise, fbm, smooth, ease_out, ease_in,
                   mix, hexc, bands, disc, polygon, blur, dilate, polyline, INK)

N = 12
MOD = "qi_r1"


# ---------------------------------------------------------------- small helpers (bbox-limited, so many are cheap)
def _box(cv, x0, y0, x1, y1):
    S = cv.S; h, w = cv.a.shape
    i0, i1 = max(0, int(y0 * S)), min(h, int(math.ceil(y1 * S)))
    j0, j1 = max(0, int(x0 * S)), min(w, int(math.ceil(x1 * S)))
    if i1 <= i0 or j1 <= j0: return None
    return slice(i0, i1), slice(j0, j1)


def seg(cv, a, b, r0, r1=None, soft=0.6):
    """Coverage of a tapered capsule from a (radius r0) to b (radius r1)."""
    r1 = r0 if r1 is None else r1; R = max(r0, r1) + 1
    out = np.zeros(cv.a.shape)
    bx = _box(cv, min(a[0], b[0]) - R, min(a[1], b[1]) - R, max(a[0], b[0]) + R, max(a[1], b[1]) + R)
    if bx is None: return out
    xx, yy = cv.xx[bx], cv.yy[bx]
    ex, ey = b[0] - a[0], b[1] - a[1]; L2 = ex * ex + ey * ey + 1e-9
    t = np.clip(((xx - a[0]) * ex + (yy - a[1]) * ey) / L2, 0, 1)
    d = np.hypot(xx - a[0] - t * ex, yy - a[1] - t * ey); r = r0 + (r1 - r0) * t
    out[bx] = np.clip((r - d) * cv.S / soft + 0.5, 0, 1) * (r > 0.05)
    return out


def dot(cv, x, y, r):
    return seg(cv, (x, y), (x, y), r)


def cpoly(cv, pts, soft=0.7):
    """Coverage of a convex polygon (anti-aliased by distance to its edges)."""
    P = np.asarray(pts, float); n = len(P)
    area = np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1])
    if area < 0: P = P[::-1]
    out = np.zeros(cv.a.shape)
    bx = _box(cv, P[:, 0].min() - 1, P[:, 1].min() - 1, P[:, 0].max() + 1, P[:, 1].max() + 1)
    if bx is None or abs(area) < 1e-6: return out
    xx, yy = cv.xx[bx], cv.yy[bx]; d = np.full(xx.shape, 1e9)
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]; e = b - a; L = math.hypot(*e) + 1e-9
        d = np.minimum(d, (e[0] * (yy - a[1]) - e[1] * (xx - a[0])) / L)
    out[bx] = np.clip(d * cv.S / soft + 0.5, 0, 1)
    return out


def star(cv, x, y, r, col, a=1.0, ang=0.0, w=0.14):
    """A four-pointed glint."""
    for k in range(2):
        t = math.radians(ang + 90 * k); dx, dy = math.cos(t) * r, math.sin(t) * r
        c = np.maximum(seg(cv, (x, y), (x + dx, y + dy), r * w, 0.0), seg(cv, (x, y), (x - dx, y - dy), r * w, 0.0))
        cv.over(c * a, col)
    cv.over(dot(cv, x, y, r * w * 1.2) * a, (255, 255, 255))


def rot(pts, cx, cy, ang, sc=1.0):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + sc * ((x - cx) * c - (y - cy) * s), cy + sc * ((x - cx) * s + (y - cy) * c)) for x, y in pts]


def bow(W, chord, sag, top):
    """A great-circle arc of chord `chord`, bowed up, its crest at y=top: (cx, cy, R, a0, a1)."""
    R = chord * chord / (8 * sag) + sag / 2; half = math.degrees(math.asin(chord / 2 / R))
    return W * 0.5, top + R, R, 270 - half, 270 + half


def worley(cv, pts):
    """F1, F2 (distances to the nearest and second nearest of `pts`) and the index of the nearest."""
    P = np.asarray(pts, float)
    d = np.hypot(cv.xx[None] - P[:, 0, None, None], cv.yy[None] - P[:, 1, None, None])
    idx = np.argsort(d, axis=0)[:2]
    f1 = np.take_along_axis(d, idx[:1], 0)[0]; f2 = np.take_along_axis(d, idx[1:2], 0)[0]
    return f1, f2, idx[0]


def hash01(i, seed=0):
    v = (np.asarray(i).astype(np.uint64) * np.uint64(2654435761) + np.uint64(seed * 97531)) & np.uint64(0xFFFFFFFF)
    v = ((v ^ (v >> np.uint64(15))) * np.uint64(2246822519)) & np.uint64(0xFFFFFFFF)
    return (v & np.uint64(0xFFFF)).astype(float) / 65535.0


# ---------------------------------------------------------------- R1 풍인검 Gale Edge: a wind crescent that comes back
def _wind_path(W, H, dy=0.0, turns=1.15, n_sp=40, n_tail=48):
    """The wind glyph: a curl (a spiral wound up at the root) that unwinds into a long sweeping crescent tail rising
    to a needle tip. Returns the points and the share of them that is the curl."""
    cx, cy, R1 = W * 0.13, H * 0.5 + dy, H * 0.3
    pts = []
    for s in np.linspace(0, 1, n_sp):
        th = math.pi / 2 + (1 - s) * turns * 2 * math.pi
        r = R1 * (0.18 + 0.82 * s ** 0.9)
        pts.append((cx + r * math.cos(th), cy + r * math.sin(th)))
    P0 = np.array([cx, cy + R1]); P1 = np.array([W * 0.55, cy + R1 + H * 0.02]); P2 = np.array([W * 0.965, H * 0.08 + dy * 0.6])
    for t in np.linspace(0, 1, n_tail)[1:]:
        pts.append(tuple((1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2))
    return pts


def wind(q):
    """The wind glyph as layered air blades: a tight curl at the root (its inner end a fine point) unwinding into a
    long rising crescent tail with a needle tip - white along its lit back, green through the body, deep green under
    it - and above it, across a gap of sky, a second thinner blade of air riding the same curve; fine white streaks
    stream beside them. It whips out from the curl to the tip; the streaks stream forward while it hangs; then it
    unwinds - the curl opens and the blades split into loose strands that drift apart and blow away."""
    W, H, v = q["W"], q["H"], q["v"]
    WHT, PALE, GRN, MID, DEEP = hexc("f8fff6"), hexc("d6fbd0"), hexc("8fe6a0"), hexc("2f9a68"), hexc("0c4231")
    rr = random.Random(11 + v)
    lines = []
    for k in range(2):
        dy = -(H * 0.5 + k * H * 0.09 + rr.random() * H * 0.03)
        lines.append((dy, rr.uniform(0.1, 0.4), rr.uniform(0.2, 0.32), rr.uniform(0.4, 0.6), rr.uniform(0.3, 0.6)))
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        grow = ease_out(min(1, p / 0.22))
        fray = smooth(0.5, 0.92, p)
        live = 1 - smooth(0.82, 1.0, p)
        turns = 1.15 * (1 - 0.75 * fray)
        path = _wind_path(W, H, 0.0, turns)
        sp_share = 0.42
        body = (1 - fray) ** 1.2

        def shade(c, u, ac, tipcol=0.0):
            lit = mix(MID, GRN, smooth(-0.9, -0.1, ac))
            lit = mix(lit, PALE, smooth(-0.1, 0.5, ac))
            col = mix(lit, WHT, np.clip(smooth(0.45, 0.8, ac) + smooth(0.75, 1.0, u) * tipcol
                                        + (1 - smooth(0.05, 0.4, p)) * (1 - np.abs(ac)) * 0.8, 0, 1))
            return mix(col, DEEP, smooth(-0.6, -1.0, ac) * 0.8)
        if body > 0.02:
            def wid(u):
                return (H * 0.12 * body * np.clip(u / 0.5, 0, 1) ** 0.9 * np.clip((1 - u) / 0.45, 0, 1) ** 0.9
                        * np.clip((grow - u) / 0.12, 0, 1) ** 0.7)
            c, u, ac = stroke(cv, path, wid, 0, grow)
            tip = 1.0
            cv.over(c * tip, shade(c, u, ac, 0.6))
            # the second blade of air: thinner, riding above across a gap
            g2 = np.clip((grow - 0.5) / 0.5, 0, 1)
            if g2 > 0.02:
                tail2 = _wind_path(W, H, -H * 0.3, 0.0, 2, 44)[2:]
                lo2, hi2 = 0.16, 0.86; hh = lo2 + (hi2 - lo2) * g2
                c2, u2, ac2 = stroke(cv, tail2, lambda u: H * 0.06 * body * taper((u - lo2) / (hi2 - lo2), 0.35, 0.65, 1.0, 1.1)
                                     * np.clip((hh - u) / 0.12, 0, 1) ** 0.7, lo2, hh)
                cv.over(c2, shade(c2, u2, ac2, 0.8))
        for dy, u0, span, w, sp in lines:
            tail = _wind_path(W, H, dy * (1 + fray * 1.0), 0.0, 2, 40)[2:]
            uu0 = u0 + sp * p - 0.1; uu1 = min(uu0 + span, 1.0, (grow - sp_share) / (1 - sp_share) + 0.05)
            uu0 = max(0.0, uu0)
            if uu1 - uu0 < 0.06: continue
            c, u, ac = stroke(cv, tail, lambda u: w * taper((u - uu0) / (uu1 - uu0), 0.3, 0.6, 1.2, 1.0), uu0, uu1)
            cv.over(c * (0.95 - 0.3 * fray) * live, WHT)
        if fray > 0:
            for k, off in enumerate((-1.0, 0.0, 1.0)):
                tail = _wind_path(W, H, (off - 1) * fray * H * 0.16, turns * 0.6, 20, 40)
                u_lo = fray * 0.45 * (k + 1) / 3 + 0.25
                c, u, ac = stroke(cv, tail, lambda u: (0.75 - 0.15 * abs(off)) * taper((u - u_lo) / (1 - u_lo), 0.3, 0.75) * (1 - 0.4 * fray), u_lo, 1.0)
                cv.over(c * min(1, fray * 3) * live, PALE if off else GRN)
        cv.outline(DEEP, 0.6, alpha=0.95)
        cv.glow(GRN, 0.9, 0.3 * live)
        cv.fade(live)
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- R2 사편검 Linked Fang: a whip of blade segments
def chain(q):
    """The sword's blade come apart into a whip that cuts one clean crescent arc: arrow-head steel links strung on a
    dark cable, each joined to the next by a red-ringed rivet, a pale motion smear along the arc's outer edge and a
    gleaming blade-head at the tip. It lashes out link by link, cracks taut with the wave rolling
    along it, then reels back in towards the hilt, link after link drawn home."""
    W, H, v = q["W"], q["H"], q["v"]
    HI, ST, LO, DK = hexc("f4f7fc"), hexc("a3aec0"), hexc("4c5669"), hexc("12151d")
    RED, RHI, RDK = hexc("d8242c"), hexc("ff9a8a"), hexc("5a0a10")
    nseg = 9; L = 1.0 / nseg
    LS = [0.62 + 0.76 * k / (nseg - 1) for k in range(nseg)]; LS = [x * L * nseg / sum(LS) for x in LS]   # links shorten toward the tip
    CS = [sum(LS[:k]) for k in range(nseg)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        ext = ease_out(min(1, p / 0.3)); ret = ease_in(smooth(0.58, 1.0, p) ** 0.8)
        head = ext * (1 - ret)
        ph = p * 7.0 + v

        wv = 1 - smooth(0.28, 0.45, p)                                       # a small whip wave until it snaps taut

        def P(s):                                                             # one clean crescent arc
            x = W * 0.04 + s * W * 0.86
            y = H * 0.86 - H * 0.6 * math.sin(math.pi * (0.1 + 0.75 * s ** 0.85))
            return (x, y + H * 0.05 * wv * s * math.sin(2 * math.pi * s * 1.4 - ph))
        s0 = max(0.0, head - nseg * L)
        if head - s0 > 0.04:                                                  # the motion smear along the outer edge
            sm_pts = []
            for s_ in np.linspace(s0, head, 50):
                (xa, ya), (xb, yb) = P(max(0.0, s_ - 0.01)), P(s_ + 0.01)
                dx, dy = xb - xa, yb - ya; l_ = math.hypot(dx, dy) + 1e-6
                sm_pts.append((P(s_)[0] + dy / l_ * H * 0.2, P(s_)[1] - dx / l_ * H * 0.2))
            cs, us, as_ = stroke(cv, sm_pts, lambda u: H * 0.075 * crescent_w(u, 0.75, 0.8), soft=1.2)
            cv.over(cs * 0.6 * smooth(0.0, 0.1, p) * (1 - smooth(0.5, 0.75, p)), mix(ST, HI, smooth(0.3, -0.7, as_)))
        if head - s0 > 0.02:
            cable = [P(s) for s in np.linspace(s0, head, 60)]
            c, _, _ = stroke(cv, cable, 0.5)
            cv.over(c, DK)
        joints = []
        for k in range(nseg):
            b = head - CS[k]; a = b - LS[k]
            if b <= 0.01: break
            a_ = max(a, 0.0); vis = (b - a_) / LS[k]
            if vis < 0.25: continue
            gap = 0.2 * LS[k]
            A = np.array(P(a_ + gap)); B = np.array(P(b + (0.5 * LS[0] if k == 0 else 0.0)))
            d = B - A; ln = math.hypot(*d) + 1e-6; d = d / ln; nrm = np.array([-d[1], d[0]])
            h = H * (0.17 if k == 0 else 0.16) * min(1, vis)
            Lp = lambda t, s_: tuple(A + d * ln * t + nrm * h * s_)
            if k == 0:                                                               # the sword's point
                up = [Lp(0, -0.55), Lp(0.35, -0.75), Lp(1.0, -0.05), Lp(0.0, 0.0)]
                dn = [Lp(0.0, 0.0), Lp(1.0, -0.05), Lp(0.35, 0.55), Lp(0, 0.45)]
                edge = (Lp(0.35, -0.7), Lp(0.98, -0.07))
            else:                                                                    # a link with a forward barb
                up = [Lp(0, -0.38), Lp(1.08, -1.1), Lp(0.86, 0.0), Lp(0, 0.0)]
                dn = [Lp(0, 0.0), Lp(0.86, 0.0), Lp(0.62, 0.42), Lp(0, 0.36)]
                edge = (Lp(0.05, -0.36), Lp(1.05, -1.06))
            cu, cd_ = cpoly(cv, up), cpoly(cv, dn)
            cv.over(cd_, mix(ST, LO, 0.72))
            cv.over(cu, mix(ST, HI, 0.45 + 0.3 * math.sin(p * 8 + k)))
            cv.over(seg(cv, Lp(0.02, 0.0), Lp(0.84 if k else 0.98, -0.02), 0.42, 0.12), LO)          # the dark spine
            cv.over(seg(cv, edge[0], edge[1], 0.75 if k == 0 else 0.5, 0.08), (255, 255, 255))      # the cutting edge
            if k == 0: tipx, tipy = Lp(1.0, -0.05)
            joints.append((P(a_ + gap * 0.5), min(1, vis)))
        for (x, y), s in joints:                                                  # dark steel rivets ringed in red
            r = H * 0.06 * s
            cv.over(dot(cv, x, y, r + 0.55), RED)
            cv.over(dot(cv, x, y, r), hexc("2a303c"))
            cv.over(dot(cv, x - r * 0.25, y - r * 0.25, r * 0.55), LO)
            cv.over(dot(cv, x - r * 0.4, y - r * 0.4, r * 0.25), RHI)
        cv.outline(DK, 0.85, alpha=1.0)
        if head > 0.05 and 'tipx' in dir():                                      # the blade-head gleams
            star(cv, tipx - 1.0, tipy + 0.3, H * 0.16, (255, 255, 255), 0.85, 0, w=0.12)
        if head > 0.05:                                                           # the crack of the whip at its tip
            snap = smooth(0.2, 0.3, p) * (1 - smooth(0.3, 0.5, p))
            if snap > 0:
                x, y = P(head)
                star(cv, x + 1.5, y, H * 0.28, RHI, snap, 20)
        cv.glow(RED, 1.0, 0.18)
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- R3 지맥검 Earthvein: a fissure running the ground
def earth(q):
    """A crack torn through the ground: grey-brown rock shards burst up along it - tilted wedges that come to sharp
    points and lean away from the crack, each with a pale lit face and a dark shadowed face split by a hard ridge;
    small dark teeth break downward on the near side - and between them, all along its length, a thin seam of
    orange-yellow light, the only colour in it. It tears along from left to right, the shards punching up behind the
    front with a jolt; the light dulls to red, the shards sink back and crumble, and a thin dark crack-scar is left."""
    W, H, v = q["W"], q["H"], q["v"]
    TOP, MID, SIDE, DRK, INKB = hexc("d8d0c0"), hexc("9a8f7e"), hexc("5a5148"), hexc("342e28"), hexc("15110e")
    YEL, ORG, RED, EMB = hexc("fff2b0"), hexc("ff8a1e"), hexc("c8340e"), hexc("3a1208")
    rr = random.Random(31 + v)
    yc = H * 0.72
    n = 13; xs = np.linspace(W * 0.03, W * 0.97, n) + np.array([0] + [rr.uniform(-3, 3) for _ in range(n - 2)] + [0])
    ys = [H * 0.88 - H * 0.3 * math.sin(math.pi * (xs[i] - W * 0.03) / (W * 0.94)) + (H * rr.uniform(-0.04, 0.04) if 0 < i < n - 1 else 0) for i in range(n)]   # a crescent fissure
    main = list(zip(xs, ys))
    def line_y(x): return float(np.interp(x, xs, ys))
    shards = []
    x = W * 0.1
    while x < W * 0.9:
        w = rr.uniform(8, 19); u = (x + w / 2) / W; tp = float(taper(u, 0.25, 0.75, 0.5, 0.6))
        h = rr.uniform(0.4, 1.0) * H * 0.44 * (0.3 + 0.7 * tp)
        lean = rr.choice((-1, 1)) * rr.uniform(0.25, 0.55) * h
        shards.append(dict(side=-1, x0=x, x1=x + w, h=h, lean=lean, ridge=rr.uniform(0.35, 0.6), u=u, stag=rr.random(), tone=rr.uniform(-0.1, 0.1)))
        if rr.random() < 0.6:
            hw = rr.uniform(5, 8)
            shards.append(dict(side=1, x0=x + w * 0.3, x1=x + w * 0.3 + hw, h=rr.uniform(3, 5.5) * (0.4 + 0.6 * tp), lean=rr.uniform(1, 3),
                               ridge=0.5, u=u, stag=rr.random(), tone=0))
        x += w * rr.uniform(0.9, 1.3)
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        front = ease_out(min(1, p / 0.26)) * 1.04
        heat = 1 - smooth(0.35, 0.8, p)
        close = smooth(0.55, 0.9, p)
        wc = (0.35 + 0.65 * smooth(0, 0.12, p)) * (1 - close)
        o = 1.2 + wc * 1.2
        for sh in shards:
            g = np.clip((front - sh["u"]) * 6, 0, 1)
            if g <= 0: continue
            cr = np.clip((close - sh["stag"] * 0.35) / 0.65, 0, 1)
            lift = (ease_out(g) + 0.2 * math.sin(math.pi * g)) * (1 - 0.9 * cr)
            if lift <= 0.03: continue
            s_ = sh["side"]; x0, x1 = sh["x0"], sh["x1"]
            y0, y1 = line_y(x0) + s_ * o, line_y(x1) + s_ * o
            xm = x0 + (x1 - x0) * sh["ridge"]; ym = line_y(xm) + s_ * o
            ax, ay = xm + sh["lean"] * lift, ym + s_ * sh["h"] * lift
            if s_ < 0:
                lit_side = 0 if sh["lean"] < 0 else 1                       # the face turned toward the light (up-left)
                bx, by = (x1 + ax) / 2 + (x1 - x0) * 0.18, (y1 + ay) / 2 - sh["h"] * lift * 0.05     # a broken shoulder
                ex, ey = (x0 + ax) / 2 - (x1 - x0) * 0.1, (y0 + ay) / 2
                fa = cpoly(cv, [(x0, y0), (xm, ym), (ax, ay), (ex, ey)]); fb = cpoly(cv, [(xm, ym), (x1, y1), (bx, by), (ax, ay)])
                lightc = mix(MID, TOP, 0.8 + sh["tone"]); darkc = mix(SIDE, DRK, 0.25 + 0.4 * cr)
                cv.over(fa, lightc if lit_side == 0 else mix(MID, SIDE, 0.4))
                cv.over(fb, darkc if lit_side == 0 else mix(MID, TOP, 0.45 + sh["tone"]))
                cv.over(seg(cv, (xm, ym), (ax, ay), 0.4, 0.15), mix(TOP, (255, 255, 255), 0.5))   # the hard ridge
                hot = (fa + fb).clip(0, 1) * smooth(2.0, 0.0, np.abs(cv.yy - (y0 + y1) / 2)) * heat * (1 - close)
                cv.over(hot * 0.9, mix(RED, ORG, heat))                       # lit from below by the seam
            else:
                c = cpoly(cv, [(x0, y0), (x1, y1), (ax, ay)])
                cv.over(c, mix(SIDE, DRK, 0.45 + 0.3 * cr))
                cv.over(c * smooth(2.0, 0.0, np.abs(cv.yy - (y0 + y1) / 2)) * heat * (1 - close), ORG)
        # the seam of light along the whole crack, drawn over the feet of the shards; when it is shut, the dark scar
        c, u, ac = stroke(cv, main, lambda u: (1.2 + 1.4 * wc) * (0.06 + 0.94 * taper(u, 0.18, 0.82, 0.8, 0.8)), 0, front)
        core = smooth(0.85, 0.0, np.abs(ac))
        hot = mix(mix(EMB, RED, heat), mix(ORG, YEL, heat), core * heat)
        hot = mix(hot, (255, 255, 255), smooth(0.4, 0.0, np.abs(ac)) * heat * 0.7)      # a white-hot core: the brightest line
        cv.over(c * smooth(front, front - 0.04, u), mix(hot, INKB, close))
        cv.outline(INKB, 0.6, alpha=0.95)
        cv.glow(ORG, 1.2, 0.55 * heat * (1 - close), src=c * (1 - close))
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- R4 독아검 Viper Fang: twin serpent fangs, dripping
def venom(q):
    """A twin-fang bite cut: two parallel crescent slashes, each a near-black blade that grows from a fine trailing
    root, thickens like a fang toward its leading end and hooks visibly inward to a needle point; its inner edge burns
    toxic green and the whole cut glows acid, a dark-green venom bead runs down the inner edge. They bite in
    one after the other (root to point), drip while they hang, then corrode away from the root in an acid front."""
    W, H, v = q["W"], q["H"], q["v"]
    BLK, NBK, DGR, GRN, ACD, TIP = (hexc("050b05"), hexc("142018"), hexc("1d5a1e"), hexc("4ed23a"), hexc("c8ff3c"), hexc("f4ffc0"))
    fangs = []
    for k, (dy, dl) in enumerate(((-H * 0.08, 0.0), (H * 0.2, 0.06))):    # two parallel crescent slashes: a twin-fang bite cut
        P0 = np.array([W * 0.03, H * 0.5 + dy]); P1 = np.array([W * 0.56, H * -0.1 + dy]); P2 = np.array([W * 0.88, H * 0.42 + dy])
        pts = [tuple((1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2) for t in np.linspace(0, 1, 50)]
        tx, ty = 2 * (P2 - P1); th = math.atan2(ty, tx)                   # the needle tip hooks inward like a fang
        x, y = pts[-1]; Lh = W * 0.13
        for i in range(1, 11):
            th += math.radians(9.5); x += math.cos(th) * Lh / 10; y += math.sin(th) * Lh / 10
            pts.append((x, y))
        fangs.append((pts, dl, H * 0.095))
    erodeN = None
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        if erodeN is None:
            erodeN = fbm(cv.xx * 0.22 + v * 5, cv.yy * 0.22, 9); jag = noise(cv.xx * 0.9, cv.yy * 0.9, 17)
        eat = smooth(0.55, 0.95, p) * 1.2 - 0.1
        drops = []
        for pts, dl, hw in fangs:
            grow = ease_out(np.clip((p - dl) / 0.16, 0, 1))
            if grow <= 0: continue
            gw = (lambda u: np.clip((grow - u) / 0.15, 0, 1) ** 0.7) if grow < 1 else (lambda u: 1.0)
            c, u, ac = stroke(cv, pts, lambda u: hw * crescent_w(u, 0.7, 0.8) * gw(u), 0.0, grow)   # thin trailing root, fang-thick near the point
            brk = u
            root = 1.0
            col = mix(BLK, NBK, smooth(-0.9, 0.2, ac))                                          # near-black blade body
            col = mix(col, mix(DGR, GRN, 0.4), smooth(-0.75, -0.95, ac) * 0.8)                  # a dark-green sheen on the back
            col = mix(col, GRN, smooth(0.25, 0.55, ac))                                         # the toxic-green inner edge
            col = mix(col, ACD, smooth(0.5, 0.85, ac))
            col = mix(col, TIP, smooth(0.85, 0.97, u) * smooth(0.2, 0.8, ac))                  # a sour glint at the hooked point
            if eat > -0.09:
                nn = u + (erodeN - 0.5) * 0.18
                keep = smooth(eat - 0.02, eat + 0.02, nn)
                col = mix(col, ACD, smooth(0.06, 0.0, np.abs(nn - eat - 0.04)) * (eat > 0.02))
                c = c * keep
            cv.over(c * root, col)
            if grow >= 1: drops.append((pts[-1], dl))
        cv.outline(BLK, 0.75, alpha=1.0)
        for (x, y), dl in drops:                                                # venom beading at the point and falling
            for j in range(2):
                a = p - (0.3 + dl + 0.22 * j)
                if a < 0: continue
                hang = min(1.0, a / 0.14); fall = max(0.0, a - 0.14)
                yy = y + 0.5 + 2.0 * hang + 220 * fall * fall
                if yy > H - 2: continue
                r = 1.2 + 0.4 * hang
                drop = np.maximum(dot(cv, x, yy, r), seg(cv, (x, yy - r * (1.6 + 6 * min(fall, 0.15))), (x, yy), 0.1, r))
                if fall <= 0: drop = np.maximum(drop, seg(cv, (x, y - 0.5), (x, yy), 0.5, r * 0.8))
                cv.over(drop, ACD); cv.over(dot(cv, x - r * 0.35, yy - r * 0.3, r * 0.35), (255, 255, 255))
        # a dark-green venom bead running down the inner edge during the hang
        for pts, dl, hw in fangs:
            bu = (p - 0.25 - dl) / 0.4
            if 0 < bu < 1:
                j = int((0.3 + 0.6 * bu) * 49); (xa_, ya_), (xb_, yb_) = pts[j - 1], pts[j + 1]
                dx, dy_ = xb_ - xa_, yb_ - ya_; l_ = math.hypot(dx, dy_) + 1e-6
                w_ = hw * float(crescent_w(np.array(j / (len(pts) - 1)), 0.7, 0.8))
                bx, by = pts[j][0] - dy_ / l_ * w_ * 0.75, pts[j][1] + dx / l_ * w_ * 0.75
                cv.over(dot(cv, bx, by, 1.3), DGR); cv.over(dot(cv, bx - 0.3, by - 0.3, 0.5), ACD)
        cv.outline(BLK, 0.45, alpha=0.9)
        cv.glow(ACD, 1.6, 0.45)
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- R5 경면검 Mirrorblade: a stroke of mirror facets
def mirror(q):
    """A blade of mirror: an angular, straight-edged sabre stroke built of eight big flat polished planes. Each plane
    is chrome - white-silver above a hard reflected horizon, sky-blue below it falling to steel - and the horizon
    jumps at every plane edge, so the facets read as tilted mirrors; one hard white specular line cuts across all of
    them in every frame, sliding along. The planes turn in from edge-on one after another (a white flash as each faces
    you) and hang reflecting; then the blade shatters - a glint flash at the break - into bright shards that spin
    apart, still mirror-bright, and fade."""
    W, H, v = q["W"], q["H"], q["v"]
    WSL, SIL, SKY, DSK, STL, NAV = hexc("f8fbff"), hexc("dfe8f4"), hexc("8ccaf4"), hexc("4f8cc4"), hexc("34507a"), hexc("0c1830")
    a, b, c, d = (W * 0.02, H * 0.86), (W * 0.25, H * 0.42), (W * 0.56, H * 0.2), (W * 0.98, H * 0.1)
    e, f_, g, h = (W * 0.63, H * 0.47), (W * 0.31, H * 0.75), (W * 0.41, H * 0.52), (W * 0.76, H * 0.27)
    panels = [[a, b, f_], [b, g, f_], [b, c, g], [g, c, e], [g, e, f_], [c, h, e], [c, d, h], [h, d, e]]
    rr = random.Random(51 + v)
    info = [dict(hz=rr.uniform(-0.25, 0.25), tilt=rr.uniform(-0.35, 0.35), dx=rr.uniform(-1, 1), dy=rr.uniform(-1, 1),
                 spin=rr.uniform(-1.2, 1.2), stag=rr.random()) for _ in panels]
    edge = [a, b, c, d]
    brk = 0.6
    out = []
    for fr in range(q["N"]):
        p = fr / (q["N"] - 1); cv = Canvas(W, H)
        sweep = W * 0.15 + W * 0.7 * smooth(0.0, 0.9, p)
        bd = (cv.xx - sweep) + (cv.yy - H / 2) * 1.2
        spec = smooth(2.0, 0.8, np.abs(bd))                                    # the hard specular line
        halo = smooth(7.0, 1.4, np.abs(bd)) * 0.35
        sh = max(0.0, (p - brk) / (1 - brk))                                   # shatter progress
        for pts, inf in zip(panels, info):
            P = np.asarray(pts); cx, cy = P.mean(0)
            t_in = (p - cx / W * 0.14) / 0.14
            if t_in <= 0: continue
            s_ = math.cos(math.pi / 2 * (1 - ease_out(min(1, t_in))))
            if s_ < 0.04: continue
            Q = [(cx + (x - cx), cy + (y - cy) * s_) for x, y in pts]
            if sh > 0:
                m = ease_out(sh)
                ox = (cx - W / 2) * 0.12 * m + inf["dx"] * 10 * m; oy = (cy - H / 2) * 0.3 * m + inf["dy"] * 6 * m + 10 * sh * sh
                Q = rot(Q, cx, cy, inf["spin"] * m, 1 - 0.3 * sh)
                Q = [(x + ox, y + oy) for x, y in Q]
            cc = np.mean(Q, 0)
            cv.over(cpoly(cv, Q), NAV)
            inset = [(cc[0] + (x - cc[0]) * 0.955, cc[1] + (y - cc[1]) * 0.955) for x, y in Q]
            cov = cpoly(cv, inset)
            hy = cc[1] + H * 0.08 * inf["hz"] + (cv.xx - cc[0]) * inf["tilt"]
            dy = cv.yy - hy
            col = mix(WSL, SIL, smooth(-H * 0.25, 0.0, dy))                    # sky above the horizon
            col = np.where((dy > 0)[..., None], mix(SKY, DSK, smooth(0.0, H * 0.22, dy)), col)
            col = mix(col, STL, smooth(H * 0.2, H * 0.4, dy) * 0.6)
            flash = (1 - s_) ** 2 * 1.4 + math.exp(-((p - brk - 0.03) / 0.05) ** 2) * 0.8
            col = mix(col, (255, 255, 255), np.clip(halo + flash, 0, 1))
            col = mix(col, (255, 255, 255), spec)
            cv.over(cov, col)
        el = smooth(0.08, 0.2, p) * (1 - smooth(brk - 0.05, brk, p))
        if el > 0:
            c_, u, ac = stroke(cv, edge, lambda u: 0.6 * taper(u, 0.08, 0.92))
            cv.over(c_ * el, (255, 255, 255))
        cv.outline(NAV, 0.55, alpha=0.95)
        gl = math.exp(-((p - brk - 0.02) / 0.06) ** 2)
        if gl > 0.05:
            star(cv, W * 0.52, H * 0.4, H * 0.62 * gl, (255, 255, 255), gl, 0, w=0.1)
            star(cv, W * 0.52, H * 0.4, H * 0.3 * gl, SKY, gl * 0.8, 45, w=0.12)
        cv.glow(SKY, 1.0, 0.3 * (1 - smooth(0.7, 1, p)))
        cv.fade(1 - smooth(0.85, 1.0, p))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- R6 사막검 Dune Edge: a dune that blows away
def sand(q):
    """A crescent slash of sand with needle points at both ends: its convex cutting edge is a hard white-gold rim,
    below it a lit windward slope of hot pale gold with fine wavy wind ripples rises to one crisp dune ridge running
    along the blade, and behind that ridge the slip face falls away along the blade's back as a hard-edged flat plane
    of umber shadow, widest at the crest. It sweeps out from its root, then the wind takes it: it erodes from the
    edge down and its sand streams away grain by grain."""
    W, H, v = q["W"], q["H"], q["v"]
    CRS, LIT, GLD, SHD, DRK, HOT = hexc("fff2c8"), hexc("f8d478"), hexc("d39a3a"), hexc("6a3c14"), hexc("3a1f08"), hexc("fffbe6")
    rr = random.Random(61 + v)
    NP = 60
    S_ = np.linspace(0, 1, NP)
    PX = W * 0.04 + S_ * W * 0.92
    PY = H * 0.8 - H * 0.52 * np.sin(np.pi * (0.04 + 0.92 * S_))
    pts = list(zip(PX, PY))
    hw = H * 0.17
    wfn = lambda u: hw * crescent_w(u, 0.6, 0.8)
    grains = []
    for k in range(170):
        t = rr.uniform(0.08, 0.95); tb = rr.uniform(0.22, 0.88)
        grains.append((t, tb, rr.uniform(35, 85), rr.uniform(-25, 0), rr.uniform(0.3, 0.6), rr.random()))
    nz = None
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        if nz is None: nz = fbm(cv.xx * 0.12 + v * 3, cv.yy * 0.3, 4); spk = noise(cv.xx * 3.0, cv.yy * 3.0, 99)
        grow = ease_out(min(1, p / 0.2))
        c, u, ac = stroke(cv, pts, wfn, 0.0, grow)
        c = c * smooth(grow, grow - 0.03, u) if grow < 1 else c
        # ac: -1 at the convex cutting edge (top), +1 at the blade's back (below)
        ridge = 0.1 + 0.28 * np.sin(np.pi * np.clip((u - 0.15) / 0.75, 0, 1)) ** 1.5 * (1 - 0.35 * np.sin(u * 9.0 + v))
        ridge = -ridge * 0.6 + 0.15                                                           # widest lee at the crest
        e = smooth(0.3, 0.95, p) * 2.6
        er = (ac + 1) - e + 0.5 * (nz - 0.5) + 0.25 * (1 - smooth(0.0, 0.25, p))           # erodes from the edge down
        keep = smooth(-0.05, 0.05, er) if e > 0 else 1.0
        sl = np.clip((ac + 1) / np.maximum(ridge + 1, 1e-3), 0, 1)                         # 0 at the edge, 1 at the ridge
        col = mix(HOT, LIT, smooth(0.0, 0.3, sl)); col = mix(col, GLD, smooth(0.45, 1.0, sl))
        rip = np.mod(sl * 4.0 + 0.5 * np.sin(u * 26 + v) + 0.35 * nz, 1.0)
        col = mix(col, mix(GLD, SHD, 0.55), smooth(0.2, 0.04, rip) * 0.75 * smooth(0.15, 0.35, sl) * smooth(0.98, 0.85, sl))
        col = mix(col, (255, 255, 255), smooth(-0.78, -0.95, ac) * 0.9)                     # white-gold rim on the edge
        col = mix(col, CRS, (spk > 0.84) * 0.22 * (ac < ridge))
        lee = np.clip((ac - ridge) * hw * crescent_w(u, 0.6, 0.8) * cv.S / 0.6 + 0.5, 0, 1)  # hard-edged slip face
        plane = mix(SHD, DRK, smooth(ridge, 1.0, ac) * 0.55)
        plane = mix(plane, CRS, smooth(ridge + 0.14, ridge, ac) * 0.85)                      # bright crest line on the ridge
        col = mix(col, plane, lee)
        if e > 0:
            col = mix(col, CRS, smooth(0.14, 0.0, np.abs(er)) * 0.7)
        cv.over(c * keep, col)
        cv.outline(DRK, 0.55, alpha=0.9)
        for t, tb, vx, vy, r, sh in grains:
            a = p - tb
            if a < 0 or a > 0.32: continue
            j = int(t * (NP - 1)); x0 = PX[j]; y0 = PY[j] - wfn(t) * 0.6
            x = x0 + vx * a; y = y0 + vy * a + 120 * a * a
            px, py = x0 + vx * max(0, a - 0.05), y0 + vy * max(0, a - 0.05) + 120 * max(0, a - 0.05) ** 2
            al = (1 - smooth(0.2, 0.32, a)) * smooth(W - 1, W - 8, x) * smooth(1, 5, y) * smooth(H - 1, H - 5, y)
            if al <= 0: continue
            cv.over(seg(cv, (px, py), (x, y), r * 0.3, r) * al, CRS if sh > 0.5 else LIT)
        cv.glow(GLD, 1.4, 0.28 * (1 - smooth(0.6, 1, p)))
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- R7 용암검 Magma Shell: a crust that bursts
def _magma_slab(W, H, v):
    """The crust blade: a crescent arc, about 13% as thick as it is long, tapering to needle points at both ends.
    Returns poly_at(k) (the outline with its thickness scaled by k about the arc's spine), the top edge, the Worley
    seeds laid along the arc, and spine(x) -> (y, nx, ny), the spine height and its downward normal."""
    rr = random.Random(71)
    n = 34
    T = np.linspace(0, 1, n)
    X = W * (0.06 + 0.88 * T)
    Y = H * 0.78 - H * 0.48 * np.sin(np.pi * T)
    dX = np.gradient(X); dY = np.gradient(Y); L = np.hypot(dX, dY)
    NX, NY = -dY / L, dX / L                                                 # unit normal pointing below the arc
    TH = 19.0 * np.sin(np.pi * T) ** 0.75 * (0.75 + 0.25 * np.sin(np.pi * T ** 0.8)) * smooth(0.0, 0.06, T) * smooth(1.0, 0.94, T)
    J = np.array([rr.uniform(-0.9, 0.9) if 0 < i < n - 1 else 0 for i in range(n)])

    def poly_at(k):
        top = [(X[i] - NX[i] * (TH[i] * 0.55 * k + J[i] * 0.4), Y[i] - NY[i] * (TH[i] * 0.55 * k + J[i] * 0.4)) for i in range(n)]
        bot = [(X[i] + NX[i] * (TH[i] * 0.45 * k + J[i] * 0.3), Y[i] + NY[i] * (TH[i] * 0.45 * k + J[i] * 0.3)) for i in range(n)]
        return top + bot[::-1], top

    poly, top = poly_at(1.0)
    seeds = []
    for k in range(30):
        t = (k + rr.uniform(0.15, 0.85)) / 30
        i = min(n - 1, int(t * (n - 1))); o = rr.uniform(-0.5, 0.4) * TH[i]
        sx_, sy_ = X[i] + NX[i] * o, Y[i] + NY[i] * o
        if all(math.hypot(sx_ - a_, sy_ - b_) > 4.5 for a_, b_ in seeds): seeds.append((sx_, sy_))

    def spine(x):
        return np.interp(x, X, Y), np.interp(x, X, NX), np.interp(x, X, NY)
    return poly_at, top, seeds, spine


def magma(q):
    """v0: a curved crescent blade of black, cooled lava crust, tapering to needle points at both ends, laid along the
    cut - angular plates running along the arc, the upper rim lit grey -
    its seams glowing orange and yellow, pulsing hotter and widening, embers rising; at the end it swells red-hot.
    v1 (the burst, laid on the same spot later): a flash of yellow-white fire, black crust plates with burning rims
    flung out along the arc's normal as it cracks open, a spray of lava droplets arcing up and back down, cooling to dark red as they fall."""
    W, H, v = q["W"], q["H"], q["v"]
    CR, CR2, RIM, INKM = hexc("1e1614"), hexc("33261f"), hexc("6e5a50"), hexc("0a0605")
    YEL, ORG, RED, DRED = hexc("fff0a0"), hexc("ff7a12"), hexc("d4300a"), hexc("5a0e04")
    poly_at, top, seeds, spine = _magma_slab(W, H, v); poly = poly_at(1.0)[0]
    rr = random.Random(72 + v)
    out = []
    if v == 0:
        embers = [(rr.uniform(0.1, 0.9) * W, rr.uniform(0.1, 0.8), rr.uniform(-6, 6), rr.uniform(0.5, 0.9)) for _ in range(14)]
        cv0 = Canvas(W, H); slab = polygon(cv0, poly); f1, f2, idx = worley(cv0, seeds)
        edge = f2 - f1; cellv = hash01(idx, 3)
        nz = fbm(cv0.xx * 0.4, cv0.yy * 0.4, 7)
        for f in range(q["N"]):
            p = f / (q["N"] - 1); cv = Canvas(W, H)
            grow = ease_out(min(1, p / 0.18))
            heat = 0.35 + 0.65 * smooth(0.1, 0.85, p) + 0.12 * math.sin(f * 2.3)
            swell = smooth(0.75, 1.0, p)
            m = slab * smooth(W * grow * 1.1, W * grow * 1.1 - 10, cv.xx)
            col = mix(CR, CR2, cellv * 0.8 + nz * 0.3)
            # a bevel: plates lighter near their own top-left, lit grey rim along the slab's top
            d_top = polyline(cv, top)[0]
            col = mix(col, RIM, smooth(2.2, 0.0, d_top) * 0.9)
            wc = 0.35 + 1.1 * heat + 1.2 * swell
            crack = smooth(wc, wc * 0.4, edge)
            core = smooth(wc * 0.45, 0.0, edge)
            ccol = mix(mix(DRED, RED, min(1, heat)), mix(ORG, YEL, min(1, heat)), core)
            col = mix(col, ccol, crack)
            col = mix(col, mix(RED, ORG, swell), swell * 0.6 * (1 - crack))
            cv.over(m, col)
            cv.outline(INKM, 0.6, alpha=0.95)
            for x, y0, vx, r in embers:
                a = (p * 1.6 + y0) % 1.0
                y = float(spine(x)[0]) - 4 - a * H * 0.36; xx_ = x + vx * a
                cv.over(dot(cv, xx_, y, r * (1 - a)) * grow * (1 - a), mix(ORG, YEL, 1 - a))
            cv.glow(ORG, 2.0 + 1.5 * swell, 0.25 + 0.35 * heat + 0.4 * swell, src=m * crack + swell * m)
            cv.fade(1 - smooth(0.9, 1.0, p))
            out.append(cv.frame())
        return out
    # v1: the burst - the same crust plates blown apart over a fountain of fire and lava drops
    cv0 = Canvas(W, H); slab = polygon(cv0, poly); f1, f2, idx = worley(cv0, seeds); edge = f2 - f1
    nz = fbm(cv0.xx * 0.4, cv0.yy * 0.4, 7)
    cells = []
    for i in range(len(seeds)):
        m = slab * (idx == i)
        if m.sum() < 20: continue
        ys_, xs_ = np.nonzero(m > 0.5); cx_, cy_ = xs_.mean() / cv0.S, ys_.mean() / cv0.S
        i0, i1, j0, j1 = ys_.min(), ys_.max() + 1, xs_.min(), xs_.max() + 1
        body = (m * smooth(0.5, 1.0, edge))[i0:i1, j0:j1]
        rim = (m * smooth(1.7, 0.7, edge))[i0:i1, j0:j1]
        sy_, snx, sny = spine(cx_); side = 1.0 if cy_ > sy_ else -1.0                      # burst outward from the arc
        sp = rr.uniform(16, 26)
        cells.append(dict(box=(i0, i1, j0, j1), body=body, rim=rim, cv=hash01(i, 3), nz=nz[i0:i1, j0:j1],
                          vx=snx * side * sp + (cx_ - W * 0.5) * 0.08 + rr.uniform(-4, 4), vy=sny * side * sp * (0.7 if side > 0 else 1.2) - 6,
                          edge=edge[i0:i1, j0:j1], m=m[i0:i1, j0:j1]))
    drops = [dict(x=W * rr.uniform(0.15, 0.85), vx=rr.uniform(-30, 30), vy=-rr.uniform(45, 85), r=rr.uniform(0.9, 1.5), t0=rr.uniform(0, 0.08)) for _ in range(20)]
    for d in drops: d["y"] = float(spine(d["x"])[0])
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H); S = cv.S; h, w = cv.a.shape
        cool = smooth(0.1, 0.75, p)
        fl = 1 - smooth(0.0, 0.2, p)                                             # a short hard flash of the slab
        if fl > 0:
            cv.over(polygon(cv, poly_at(1 + 0.4 * fl)[0]) * fl, mix(ORG, YEL, fl))
            cv.over(polygon(cv, poly_at(0.5)[0]) * fl, (255, 255, 255))
        lt = 1 - smooth(0.12, 0.42, p)                                           # the crack light, closing to the line
        if lt > 0:
            sq = 1.0 - 0.8 * smooth(0.12, 0.42, p)
            cv.over(polygon(cv, poly_at(sq)[0]), mix(ORG, YEL, lt))
            cv.over(polygon(cv, poly_at(sq * 0.4)[0]), mix(YEL, (255, 255, 255), lt))
        for d in drops:
            a = p - d["t0"]
            if a <= 0 or a > 0.55: continue
            x = d["x"] + d["vx"] * a; y = d["y"] + d["vy"] * a + 180 * a * a
            a2 = max(0, a - 0.05); px = d["x"] + d["vx"] * a2; py = d["y"] + d["vy"] * a2 + 180 * a2 * a2
            if y > H - 3 or y < 3 or x < 8 or x > W - 8: continue
            rr_ = d["r"] * (1 - 0.6 * smooth(0.3, 0.55, a))
            cv.over(seg(cv, (px, py), (x, y), rr_ * 0.35, rr_), mix(mix(ORG, YEL, 1 - cool), DRED, smooth(0.2, 0.5, a)))
        layA = np.zeros((h, w)); layC = np.zeros((h, w, 3))
        for c in cells:
            dx = c["vx"] * p; dy = c["vy"] * p + 50 * p * p
            i0, i1, j0, j1 = c["box"]; si, sj = int(round(dy * S)), int(round(dx * S))
            sj = int(np.clip(sj, 8 * S - j0, (W - 8) * S - j1)); si = int(np.clip(si, 3 * S - i0, (H - 3) * S - i1))   # keep a clear margin
            a0, a1, b0, b1 = i0 + si, i1 + si, j0 + sj, j1 + sj
            ca0, ca1, cb0, cb1 = max(a0, 0), min(a1, h), max(b0, 0), min(b1, w)
            if ca1 <= ca0 or cb1 <= cb0: continue
            sub = (slice(ca0 - a0, ca1 - a0), slice(cb0 - b0, cb1 - b0))
            th = 0.5 + 3.5 * smooth(0.35, 0.85, p)                                # plates crumble smaller, staying solid
            ed, mm = c["edge"][sub], c["m"][sub]
            body = mm * smooth(th, th + 0.6, ed); rim = mm * smooth(th + 1.4, th + 0.4, ed) * smooth(th - 0.3, th + 0.2, ed)
            bot = np.clip(body - np.pad(body, ((0, 3), (0, 0)))[3:], 0, 1)        # the underside, still glowing
            top = np.clip(body - np.pad(body, ((3, 0), (0, 0)))[:body.shape[0]], 0, 1)
            hot = mix(mix(YEL, ORG, smooth(0.0, 0.3, p)), RED, cool * 0.8)
            col = mix(mix(CR, CR2, c["cv"] * 0.8 + 0.2), RIM, top * 0.7)
            col = mix(col, hot, np.maximum(rim, bot) * (1 - 0.3 * cool))
            al = np.maximum(body, rim * (1 - 0.5 * cool))
            reg = (slice(ca0, ca1), slice(cb0, cb1))
            layC[reg] = np.where((al > layA[reg])[..., None], col, layC[reg]); layA[reg] = np.maximum(layA[reg], al)
        cv.over(layA, layC)
        cv.outline(INKM, 0.5, alpha=0.9)
        cv.glow(ORG, 2.4, 0.6 * (1 - cool * 0.8))
        cv.fade(1 - smooth(0.88, 1.0, p))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- R8 연영검 Smoke Shadow: a line that turns to smoke
def smoke(q):
    """A narrow slit of white light races across and leaves one razor-straight line behind it; from its oldest end the
    line billows into a slash of opaque charcoal-to-grey smoke hanging beneath a thin, cool grey-white crescent cutting edge with
    needle points at both ends, fattest ahead of its middle, three swept-back billows bulging from its underside and its trailing third
    torn into wisps that drift apart. A faint ghost of it (the shadow-clone) lags behind along the cut, inside its
    silhouette; soft puffs are shed from the trailing edge, and in the end it frays from the tail and drifts away."""
    W, H, v = q["W"], q["H"], q["v"]
    WHT, LGT, GRY, MGY, DGY, INKS = hexc("e4eaf2"), hexc("8a8d97"), hexc("6c6f7a"), hexc("4e515b"), hexc("33353d"), hexc("14141c")
    CHR = hexc("26272e")
    x0, x1, yl = W * 0.05, W * 0.95, H * 0.5
    SAG = W * 0.1                                                        # the cutting edge is a shallow crescent
    arc = lambda x: yl - SAG * np.sin(np.pi * np.clip((x - x0) / (x1 - x0), 0, 1))
    TR = 0.2
    bil = [(0.44, 0.6, 0.8), (0.6, 0.78, 1.0), (0.78, 0.93, 0.65)]   # underside bulges (from, to, depth)
    wisps = [(-0.5, -6.0, 0.0), (0.45, 5.5, 2.0)]               # tail wisps (across, spread px)
    puffs = [(0.3, 0.3), (0.42, 0.45), (0.54, 0.36)]
    nz = None
    nz2_ = [None]

    def path(p):
        head = x0 + (x1 - x0) * ease_out(min(1, p / TR))
        if head - x0 <= 6: return None
        xs = np.linspace(x0, head, 70)
        s = (xs - x0) / (x1 - x0)
        age = np.clip(p - TR * (1 - (1 - s) ** (1 / 3)), 0, None)
        an = np.clip(age / 0.45, 0, 1) ** 0.8
        uu = np.linspace(0, 1, 70)
        hw = 2.7 * (0.4 + 2.6 * an) * taper(uu, 0.58, 0.68, 0.9, 1.3)
        ys = arc(xs) + hw * 0.9                                         # the smoke hangs below the edge
        return xs, ys, hw, head

    def body(p, f):
        pa = path(p)
        if pa is None: return None, None
        xs, ys, hw, head = pa
        sm = Canvas(W, H)
        U = np.linspace(0, 1, 70)
        pts = list(zip(xs, ys))
        c, u, ac = stroke(sm, pts, lambda u: np.interp(u, U, hw), soft=0.6)
        nzt = nz2_[0]
        eat = smooth(0.5, 0.95, p) * 1.15
        keep = smooth(eat - 0.06, eat + 0.06, u + (nz - 0.5) * 0.3) if eat > 0 else 1.0
        tail = smooth(0.36, 0.22, u)                                       # the trailing third tears into wisps
        # the underside: three convex billow bulges hanging down, swept back, with sharp narrow cusps between them
        yc = np.interp(sm.xx, xs, ys); wc = np.maximum(np.interp(sm.xx, xs, hw), 0.8)
        ux = np.clip((sm.xx - x0) / max(head - x0, 1e-3), 0, 1)
        bump = np.zeros(sm.xx.shape); zone = np.zeros(sm.xx.shape)
        for (ua, ub, amp) in bil:
            t = np.clip((ux - ua) / (ub - ua), 0, 1)
            inside = (ux >= ua) & (ux <= ub)
            bump = np.where(inside, amp * np.sin(np.pi * t ** 0.62) ** 0.75, bump)      # steep back (tail) side, gentle front
            zone = np.maximum(zone, inside * 1.0)
        bottom = yc + wc * (1 - zone) + zone * wc * (0.3 + 0.8 * bump)
        upper = c * (sm.yy <= yc)
        lower = np.clip((bottom - sm.yy) * sm.S / 0.6 + 0.5, 0, 1) * (sm.yy > yc) * (sm.xx >= x0) * (sm.xx <= head) * (wc > 0.85)
        mask = np.maximum(upper, lower) * (1 - tail)
        # wisps: the tail splits into strands that drift apart
        j0 = int(0.42 * 69)
        for k, (a0, sp, ph) in enumerate(wisps):
            wp = []
            for i in range(0, j0 + 1, 2):
                t = 1 - i / j0
                wp.append((xs[i] - 4 * t * t, ys[i] + a0 * hw[j0] * (1 - t) * 0.7 + sp * t ** 1.2 * (0.4 + 0.6 * float(np.clip(p / 0.5, 0, 1)))
                           + 1.6 * t * math.sin(t * 7 + ph + p * 5)))
            if len(wp) < 3: continue
            cw, uw, aw = stroke(sm, wp, lambda u: (0.45 + 2.2 * u ** 1.1) * max(0.3, hw[j0] / 7), soft=0.8)
            torn = smooth(0.28, 0.5, fbm(sm.xx * 0.55 + p * 9 + k * 5, sm.yy * 1.3, 31) + 0.4 * uw)
            mask = np.maximum(mask, cw * torn * (0.45 + 0.55 * uw ** 1.2))
        dr = (sm.yy - yc) / wc                                             # -1 at the cutting edge, >0 the underside
        col = mix(LGT, GRY, smooth(-0.95, -0.4, dr))                       # opaque matte smoke: mid-grey under the edge
        col = mix(col, MGY, smooth(-0.3, 0.6, dr))                          # ... sinking to charcoal at the billows
        col = mix(col, DGY, smooth(0.5, 1.3, dr))
        col = mix(col, CHR, smooth(1.0, 1.7, dr) * zone)                    # one step darker under each bulge
        sm.over(mask * keep, col)
        sm.outline(INKS, 0.45, alpha=0.8)
        # the cutting edge: a thin, bright white crescent with needle points at both ends, inked dark
        ed = Canvas(W, H)
        top = [(x, float(arc(x)) - 0.4) for x in xs]
        ce = stroke(ed, top, lambda u: 0.95 * taper(u, 0.22, 0.78, 0.7, 0.7))[0]
        ed.over(ce * keep, WHT); ed.outline(INKS, 0.5, alpha=0.95)
        sm.over(ed.a, ed.rgb)
        return sm, pa

    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        if nz is None: nz = fbm(cv.xx * 0.25 + v * 3, cv.yy * 0.3, 4)
        nz2_[0] = fbm((cv.xx + p * 30) * 0.3, cv.yy * 0.5 - p * 3, 23)
        sm, pa = body(p, f)
        gp = p - 0.14                                                         # the clone: lagging back along the cut
        if gp > 0 and pa is not None:
            g, _ = body(gp, f - 1)
            if g is not None:
                k = int(round(-9 * g.S))
                ga = np.roll(g.a, k, 1); grgb = np.roll(g.rgb, k, 1); ga[:, k:] = 0
                xs, ys, hw, head = pa
                env = np.interp(cv.xx, xs, ys - hw * 0.95 + 1.0, left=1e9, right=1e9)
                envb = np.interp(cv.xx, xs, ys + hw * 0.3, left=-1e9, right=-1e9)
                ga = ga * (cv.yy >= env) * (cv.yy <= np.maximum(envb + 3, env + 4))     # inside the body's envelope, never above it
                cv.over(ga * 0.42, mix(grgb, LGT, 0.2))
        if sm is not None: cv.over(sm.a, sm.rgb)
        # soft puffs shed from the trailing edge during the hang
        if pa is not None:
            xs, ys, hw, head = pa
            for t0, ux in puffs:
                a_ = (p - t0) / 0.34
                if a_ <= 0 or a_ >= 1: continue
                j = int(ux * 69); bx, by = xs[j], ys[j] + hw[j] * 1.0
                px, py = bx - 22 * ease_out(a_), by + 3 * a_
                r = 3.0 + 2.0 * a_
                e = np.hypot((cv.xx - px) / (r * 1.7), (cv.yy - py) / r)
                blob = smooth(1.0, 0.45, e + (nz2_[0] - 0.5) * 0.9)
                lc = mix(LGT, MGY, smooth(py - r, py + r, cv.yy))
                cv.over(blob * 0.7 * (1 - smooth(0.55, 1.0, a_)) * smooth(0.1, 0.3, a_), lc)
        # the line itself and the slit of light at its head
        ln = Canvas(W, H)
        head = x0 + (x1 - x0) * ease_out(min(1, p / TR))
        s_ = np.clip((ln.xx - x0) / (x1 - x0), 0, 1)
        age = np.clip(p - TR * (1 - (1 - s_) ** (1 / 3)), 0, None)
        la = (1 - smooth(0.03, 0.12, age)) * (ln.xx <= head) * (ln.xx >= x0)
        lw = 0.75 * smooth(x0, x0 + 12, ln.xx) * smooth(x1 + 1, x1 - 6, ln.xx)
        ln.over(np.clip((lw - np.abs(ln.yy - arc(ln.xx))) * ln.S / 0.6 + 0.5, 0, 1) * la, WHT)
        g_ = 1 - smooth(TR, TR + 0.1, p)                                     # the slit rides the head, then closes
        if g_ > 0:
            ex = min(max(head, x0 + 10), x1 - 1); ey = float(arc(ex - 5)) - 1.6
            op = smooth(0.0, 0.1, p) * (1 - 0.9 * (f % 5 == 4)) * g_
            if op > 0:
                ln.over(np.maximum(seg(ln, (ex - 11, ey), (ex - 5, ey - 0.2), 0.1, 0.7), seg(ln, (ex - 5, ey - 0.2), (ex - 0.5, ey), 0.7, 0.1)) * op, WHT)
        ln.outline(INKS, 0.55, alpha=0.95)
        cv.over(ln.a, ln.rgb)
        cv.fade(1 - smooth(0.88, 1.0, p))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- R9 검우검 Sword Rain: a falling sword of light
def swordrain(q):
    """A rain of standing crescent slashes (several fall at once): each is a vertical crescent blade of qi - bowed
    to one side, needle-pointed at both ends, no hilt - translucent ice-blue with a white-hot convex cutting edge, a
    deep blue inner curve and a pulsing energy core down its spine. It drops in at speed - after-images and speed streaks trailing above it - strikes with a hard
    white ground flash, a bright crescent cut-flash held across the ring and cracks at its point, stands planted,
    humming, then breaks up from the top
    downwards into rising motes of light."""
    W, H, v = q["W"], q["H"], q["v"]
    WHT, ICE, BLU, LIT, INKS = hexc("ffffff"), hexc("bfe2ff"), hexc("7cc0ff"), hexc("e6f2ff"), hexc("0c1220")
    cx = W * 0.5; top_y, tip = H * 0.05, H * 0.86; BOW = W * 0.22
    rr = random.Random(91 + v)
    motes = [(rr.uniform(-1, 1), rr.uniform(0.0, 1.0), rr.uniform(0.4, 0.9)) for _ in range(26)]
    land = 0.2

    def sword(p, f):
        # a vertical crescent blade of qi: bowed to one side, needle-pointed at both ends, no hilt - a slash standing on end
        sc = Canvas(W, H)
        T = np.linspace(0, 1, 48)
        pts = [(cx + BOW * (math.sin(math.pi * t) - 0.55 * (1 - t)), top_y + (tip - top_y) * t) for t in T]
        c, u, ac = stroke(sc, pts, lambda u: W * 0.13 * crescent_w(u, 0.55, 0.75))
        # ac < 0 is the convex (right) side: the cutting edge; ac > 0 the concave inner curve
        col = mix(LIT, BLU, smooth(-0.5, 0.95, ac) * 0.8)                                    # translucent ice body
        pulse = 0.6 + 0.4 * math.sin(f * 2.1)
        spine = smooth(0.35, 0.0, np.abs(ac + 0.15)) * smooth(0.06, 0.25, u) * smooth(0.94, 0.75, u)
        col = mix(col, WHT, spine * pulse)                                                   # an energy core down the spine
        shim = np.exp(-((u - (p * 3 % 1.0)) / 0.06) ** 2)
        col = mix(col, WHT, shim * 0.45)
        col = mix(col, WHT, smooth(-0.62, -0.88, ac))                                       # the white-hot convex edge
        col = mix(col, mix(BLU, INKS, 0.25), smooth(0.7, 0.95, ac) * 0.8)                   # a deep blue inner edge
        sc.over(c, col)
        sc.outline(INKS, 0.55, alpha=0.95)
        sc.glow(ICE, 2.6, 0.85)
        return sc

    def shifted(sc, dy):
        k = int(round(dy * sc.S)); a = np.roll(sc.a, k, 0); rgb = np.roll(sc.rgb, k, 0)
        if k > 0: a[:k] = 0
        elif k < 0: a[k:] = 0
        return a, rgb

    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        topfade = smooth(2.0, 18.0, cv.yy) ** 1.5                                             # no hard cut at the top
        diss = smooth(0.6, 0.98, p)
        cut_y = H * 0.04 + (tip + 2 - H * 0.04) * diss
        sc = sword(p, f)
        if p < land:                                                                          # the drop
            fall = ease_in(p / land) if land > 0 else 1
            off = -(1 - fall) * H * 0.38
            for k, (ga, gd_) in enumerate(((0.22, 16), (0.45, 8))):                           # after-images
                a, rgb = shifted(sc, off - gd_)
                cv.over(a * ga * topfade * smooth(tip + off - gd_ - 40, tip + off - gd_ - 20, cv.yy), mix(rgb, ICE, 0.6))
            for dx, ln_ in ((0, 1.0), (-W * 0.36, 0.6), (W * 0.38, 0.7), (-W * 0.22, 0.45), (W * 0.24, 0.5)):   # speed streaks
                y1 = off + (H * 0.12 if dx == 0 else tip - H * 0.2 * ln_); y0 = y1 - H * 0.55 * ln_
                cv.over(seg(cv, (cx + dx, max(1.0, y0)), (cx + dx, max(1.5, y1)), 0.1, 0.9 if dx == 0 else 0.5) * topfade, WHT if dx == 0 else ICE)
            a, rgb = shifted(sc, off)
            vis = 34 + 70 * fall                                                              # it materialises behind its point
            comet = smooth(tip + off - vis, tip + off - vis + 20, cv.yy)
            cv.over(a * topfade * comet, rgb)
        else:
            a = sc.a.copy()
            if diss > 0:
                n_ = noise(cv.xx * 0.8, cv.yy * 0.5, 5)
                a = a * (cv.yy + n_ * 4 >= cut_y)
            cv.over(a, sc.rgb)
        # the impact at its point: a hard white flash, a crisp bright ring, cracks struck into the ground
        imp = (p - land) / 0.42
        gy = tip + 1.5
        if imp >= 0:
            ck = (1 - smooth(0.55, 0.85, p))
            for k, (sx, a0) in enumerate(((-1, 0.1), (1, -0.15), (-1, -0.35), (1, 0.3))):
                ln = W * (0.32 if k < 2 else 0.2)
                pts = [(cx, gy), (cx + sx * ln * 0.4, gy + a0 * 2 + 0.6), (cx + sx * ln * 0.7, gy + a0 * 3 - 0.4), (cx + sx * ln, gy + a0 * 4)]
                c, u, ac = stroke(cv, pts, lambda u: 0.6 * (1 - u) + 0.05)
                cv.over(c * ck, mix(INKS, WHT, max(0.0, 1 - imp * 2)))
        if 0 <= imp <= 1:
            fl = 1.0 if imp < 0.25 else max(0.0, 1 - (imp - 0.25) * 2.5)                      # hard flash, held ~2 frames
            lens = np.clip((1 - ((cv.xx - cx) / (W * 0.48)) ** 2 - ((gy - cv.yy) / 3.0) ** 2) * 5, 0, 1)
            cv.over(lens * fl, WHT)
            star(cv, cx, gy, W * (0.45 + 0.15 * imp), WHT, fl, 0, w=0.09)
            a = 1 - imp ** 2
            rad = W * (0.14 + 0.32 * ease_out(imp))
            rd = np.hypot(cv.xx - cx, (cv.yy - gy) * 3.2) - rad
            cv.over(np.clip((1.0 - np.abs(rd)) * cv.S / 0.6 + 0.5, 0, 1) * a, mix(ICE, WHT, smooth(0.6, -0.4, rd)))
            cv.over(np.clip((0.35 - np.abs(rd + 1.6)) * cv.S + 0.5, 0, 1) * a * 0.7, BLU)
            ca_ = 1.0 if imp < 0.55 else max(0.0, 1 - (imp - 0.55) / 0.45) ** 0.7                                                    # the crescent cut-flash across the ring
            if ca_ > 0:
                P0, P1, P2 = np.array([cx - W * 0.48, gy + 1.0]), np.array([cx - W * 0.1, gy - 15.0]), np.array([cx + W * 0.48, gy - 6.0])
                cp = [tuple((1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2) for t in np.linspace(0, 1, 30)]
                cc, cu, cac = stroke(cv, cp, lambda u: 2.6 * crescent_w(u, 0.55, 0.8), 0, min(1.0, 0.4 + imp / 0.15))
                fl_ = Canvas(W, H); fl_.over(cc, mix(ICE, WHT, smooth(0.6, -0.2, cac))); fl_.outline(INKS, 0.4, alpha=0.8)
                cv.over(fl_.a * ca_, fl_.rgb)
        if diss > 0:
            for dx, ph, r in motes:
                a_ = (ph + p * 2.5) % 1.0
                y = cut_y - a_ * H * 0.25; x = cx + dx * W * 0.25 * (0.4 + a_)
                if y < 2: continue
                cv.over(dot(cv, x, y, r * (1 - a_)) * (1 - smooth(0.9, 1.0, p)), ICE if ph > 0.5 else WHT)
        cv.fade(1 - smooth(0.92, 1.0, p))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- R10 공명검 Resonance: rings of a struck bell
def resonance(q):
    """A crescent slash that rings like a struck bell: the cut itself is the brightest thing - a crisp white crescent
    blade with a bronze rim and needle points - and on each of three beats a short bright strike mark flares at its
    crown and one echo of the crescent lifts off it - a silver core in a bronze outer band, sharp at both tips -
    so that two or three parallel ripples stack up and spread outward, shortening and thinning as they go."""
    W, H = q["W"], q["H"]
    WHT, SIL, SL2, BRZ, BR2, INKR = (hexc("ffffff"), hexc("dfe5f0"), hexc("aeb8cc"), hexc("e3a85a"), hexc("9a5f24"),
                                       hexc("120c08"))
    base, xa, xb = H * 0.9, W * 0.03, W * 0.97
    SAG = H * 0.24
    yb = lambda x: base - SAG * np.sin(np.pi * np.clip((x - xa) / (xb - xa), 0, 1))
    beats = (0.0, 0.22, 0.44)
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(W, H)
        for bi, b0 in enumerate(beats):                                       # one echo crescent per beat, lifting off the cut
            age = (p - b0) / 0.56
            if age <= 0 or age >= 1: continue
            e = age ** 0.9
            d = 4 + H * 0.52 * e
            half = (xb - xa) / 2 * (0.82 - 0.4 * e)
            xs = np.linspace(W / 2 - half, W / 2 + half, 48)
            pts = [(x, float(yb(x)) - d) for x in xs]
            w0 = 1.9 * (0.5 + 0.5 * smooth(0.0, 0.15, age)) * (1 - 0.35 * smooth(0.7, 1.0, age))
            cov, u, ac = stroke(cv, pts, lambda u: w0 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.9, soft=0.5)
            col = mix(SIL, SL2, smooth(0.3, 0.9, ac))                         # silver core
            col = mix(col, BRZ, smooth(-0.25, -0.45, ac))                     # bronze outer band
            col = mix(col, BR2, smooth(-0.8, -1.0, ac))
            life = smooth(0.02, 0.1, age) * (1 - smooth(0.85, 1.0, age))
            cv.over(cov * life, col)
        # the cut: a crisp white crescent blade, bronze-rimmed - the brightest arc in the picture
        hum = 1 - smooth(0.72, 0.95, p)
        ring = max([math.exp(-max(0.0, p - b0) * 18) * (p >= b0) for b0 in beats])
        grow = smooth(0.0, 0.12, p)
        if hum > 0 and grow > 0:
            half = (xb - xa) / 2 * grow
            xs = np.linspace(W / 2 - half, W / 2 + half, 64)
            pts = [(x, float(yb(x)) + 0.3 * ring * math.sin(x * 0.2 + f * 2.3)) for x in xs]
            bl = Canvas(W, H)
            c, u, ac = stroke(bl, pts, lambda u: (2.0 + 0.6 * ring) * crescent_w(u, 0.5, 0.7))
            bl.over(c, mix(WHT, BRZ, smooth(0.45, 0.85, ac)))
            bl.glow(WHT, 1.2, 0.35 + 0.4 * ring)
            cv.over(bl.a * hum, bl.rgb)
        for bi, b0 in enumerate(beats):                                       # the strike mark at the crown, on each beat
            a_ = (p - b0) / 0.14
            if a_ < 0 or a_ > 1: continue
            sx = W * 0.5; sy = float(yb(sx)); k_ = 1 - a_
            cv.over(np.maximum(seg(cv, (sx - 14 * (0.6 + 0.4 * k_), sy + 0.8), (sx, sy), 0.1, 2.0 * k_ + 0.4),
                               seg(cv, (sx, sy), (sx + 14 * (0.6 + 0.4 * k_), sy + 0.8), 2.0 * k_ + 0.4, 0.1)) * min(1.0, k_ * 1.5), WHT)
            cv.over(seg(cv, (sx, sy - 5 * k_), (sx, sy + 3 * k_), 0.7 * k_ + 0.1, 0.1) * min(1.0, k_ * 1.5), BRZ)
        cv.outline(INKR, 0.5, alpha=0.9)
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


# ---------------------------------------------------------------- companion pieces (thrown off the cuts)
def _frames(q, draw):
    """Run draw(cv, p, f, rr) for each frame of a piece; returns the frames."""
    out = []
    for f in range(q["N"]):
        p = f / max(1, q["N"] - 1); cv = Canvas(q["W"], q["H"]); rr = random.Random(500 + 31 * q["v"])
        draw(cv, p, f, rr)
        out.append(cv.frame())
    return out


def wind_wisp(q):
    """A little curl of wind, white edged in green, that unwinds and thins away."""
    WHT, GRN, DEEP = hexc("f8fff6"), hexc("8fe6a0"), hexc("0f4a36")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; cx, cy = W * 0.5, H * 0.5; turns = 1.4 * (1 - 0.6 * p); r0 = W * 0.36
        sgn = 1 if q["v"] == 0 else -1
        pts = [(cx + r0 * (1 - 0.8 * s) * math.cos(sgn * s * turns * 6.283), cy + r0 * (1 - 0.8 * s) * math.sin(sgn * s * turns * 6.283)) for s in np.linspace(0, 1, 30)]
        lo = 0.55 * smooth(0.3, 1.0, p)
        c, u, ac = stroke(cv, pts, lambda u: 1.1 * taper(u, 0.15, 0.6, 1.0, 1.2) * (1 - 0.4 * p), lo, 1.0)
        cv.over(c, mix(GRN, WHT, smooth(0.6, -0.6, ac)))
        cv.outline(DEEP, 0.5, alpha=0.9); cv.fade(1 - smooth(0.6, 1.0, p))
    return _frames(q, d)


def wind_leaf(q):
    """A slim green leaf cut loose by the wind, tumbling (it turns edge-on and back), browning a little at the end."""
    LGT, GRN, DRK, DEEP = hexc("d9ffb0"), hexc("6cc85a"), hexc("2f7a3a"), hexc("0f3a22")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; flip = math.cos(f * 1.4 + q["v"]) ; sq = 0.25 + 0.75 * abs(flip)
        ang = 0.6 + q["v"] * 1.2
        pts = curve(lambda u: (W * 0.5 + (u - 0.5) * W * 0.85 * math.cos(ang), H * 0.5 + (u - 0.5) * W * 0.85 * math.sin(ang)), 16)
        c, u, ac = stroke(cv, pts, lambda u: H * 0.24 * sq * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8)
        col = mix(GRN, LGT if flip > 0 else DRK, smooth(0.0, -0.9, ac) * 0.8)
        col = mix(col, DRK, smooth(0.15, 0.0, np.abs(ac)) * 0.7)
        cv.over(c, col); cv.outline(DEEP, 0.5); cv.fade(1 - smooth(0.7, 1.0, p))
    return _frames(q, d)


def chain_spark(q):
    """A spark thrown off as the whip snaps: a long white-hot streak with a red tail, burning down from its tail."""
    WHT, RHI, RED, RDK = hexc("ffffff"), hexc("ffb0a0"), hexc("e0283a"), hexc("3a0608")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; hx = W * 0.95; ln = W * 0.88 * (1 - 0.55 * p)
        cv.over(seg(cv, (hx - ln, H / 2), (hx, H / 2), 0.05, H * 0.36), RED)
        cv.over(seg(cv, (hx - ln * 0.6, H / 2), (hx, H / 2), 0.05, H * 0.22), mix(RHI, WHT, 1 - p))
        cv.over(seg(cv, (hx - ln * 0.3, H / 2), (hx, H / 2), 0.02, H * 0.12), WHT)
        cv.outline(RDK, 0.4, alpha=0.8); cv.fade(1 - smooth(0.6, 1.0, p))
    return _frames(q, d)


def earth_rock(q):
    """A small stone chip thrown up out of the crack: grey with a lit top, its underside still lit orange by the seam,
    cooling as it flies; it crumbles into grit at the end."""
    TOP, MID, SIDE, ORG, INKB = hexc("cfc6b6"), hexc("968b7a"), hexc("5c5349"), hexc("ff8a1e"), hexc("15110e")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; cx, cy = W / 2, H / 2; nv = 5
        shape = [(cx + math.cos(6.283 * j / nv + rr.uniform(-0.3, 0.3)) * W * rr.uniform(0.3, 0.42),
                  cy + math.sin(6.283 * j / nv + rr.uniform(-0.3, 0.3)) * H * rr.uniform(0.28, 0.4)) for j in range(nv)]
        br = smooth(0.65, 1.0, p)
        if br <= 0:
            cov = cpoly(cv, shape); hot = 1 - smooth(0.0, 0.6, p)
            cv.over(cov, MID); cv.over(cov * (cv.yy < cy - 0.4), TOP)
            cv.over(cov * (cv.yy > cy + H * 0.1), mix(SIDE, ORG, hot))
        else:
            for k in range(3):
                a = k * 2.1 + 0.4; x = cx + math.cos(a) * W * 0.3 * br; y = cy + math.sin(a) * H * 0.25 * br + br * H * 0.15
                cv.over(dot(cv, x, y, W * 0.13 * (1 - 0.5 * br)), MID if k else TOP)
        cv.outline(INKB, 0.5); cv.fade(1 - smooth(0.8, 1.0, p))
    return _frames(q, d)


def venom_drop(q):
    """A drop of venom in flight: an acid-green teardrop (its point trailing), black-rimmed with a white glint; at the
    end it bursts into a little crown of droplets."""
    BLK, GRN, ACD, WHT = hexc("0a140a"), hexc("3fbf2a"), hexc("c8ff3c"), hexc("f2ffe0")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; pop = smooth(0.62, 0.85, p)
        if pop < 1:
            r = H * 0.32 * (1 - pop)
            c = np.maximum(dot(cv, W * 0.66, H / 2, r), seg(cv, (W * 0.08 + W * 0.3 * pop, H / 2), (W * 0.66, H / 2), 0.1, r))
            cv.over(c, mix(GRN, ACD, smooth(H * 0.5, H * 0.3, cv.yy)))
            cv.over(dot(cv, W * 0.7, H * 0.38, r * 0.3), WHT)
        if pop > 0:
            for k in range(5):
                a = -1.2 + k * 0.6; rr_ = W * 0.15 + pop * W * 0.25
                cv.over(dot(cv, W * 0.66 + math.cos(a) * rr_ * 0.6, H / 2 + math.sin(a) * rr_, H * 0.12 * (1 - 0.5 * pop)), ACD)
        cv.outline(BLK, 0.5); cv.fade(1 - smooth(0.8, 1.0, p))
    return _frames(q, d)


def venom_bubble(q):
    """A bubble of toxic vapour rising off the fang: a green ring with a glint, that swells and pops into a few specks."""
    BLK, GRN, ACD, WHT = hexc("0a140a"), hexc("3fbf2a"), hexc("c8ff3c"), hexc("f2ffe0")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; cx, cy = W / 2, H / 2; pop = p > 0.66
        r = W * (0.22 + 0.12 * p)
        ring = np.clip((0.7 - np.abs(np.hypot(cv.xx - cx, cv.yy - cy) - r)) * cv.S + 0.5, 0, 1)
        if not pop:
            cv.over(dot(cv, cx, cy, r) * 0.35, GRN); cv.over(ring, ACD); cv.over(dot(cv, cx - r * 0.4, cy - r * 0.4, 0.7), WHT)
        else:
            ang = np.arctan2(cv.yy - cy, cv.xx - cx)
            cv.over(ring * (np.sin(ang * 3 + 1) > 0.3) * (1 - smooth(0.66, 1.0, p)), ACD)
        cv.outline(BLK, 0.4, alpha=0.9); cv.fade(1 - smooth(0.8, 1.0, p))
    return _frames(q, d)


def mirror_shard(q):
    """A large splinter of mirror flung out when the blade shatters: a sharp triangle of chrome - white-silver over a
    hard horizon, sky-blue below - with a navy rim; it flares white with a four-point glint at once, then spins and
    dims as it falls."""
    WSL, SKY, DSK, NAV = hexc("f8fbff"), hexc("a6d8ff"), hexc("4f8cc4"), hexc("0c1830")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]
        pts = [(W * 0.06, H * 0.2), (W * 0.95, H * 0.36), (W * 0.34, H * 0.92)] if q["v"] == 0 else [(W * 0.46, H * 0.05), (W * 0.92, H * 0.86), (W * 0.08, H * 0.64)]
        cov = cpoly(cv, pts); fl = math.exp(-((p - 0.08) / 0.14) ** 2)
        hz = H * (0.5 + 0.1 * math.sin(f * 1.3))
        col = np.where((cv.yy > hz)[..., None], mix(SKY, DSK, smooth(hz, H * 0.95, cv.yy)), np.asarray(WSL, float) * np.ones(cv.yy.shape + (1,)))
        col = mix(col, DSK, smooth(0.5, 1.0, p) * 0.5)
        cv.over(cov, mix(col, (255, 255, 255), fl))
        cv.over(seg(cv, pts[0], pts[1], 0.6, 0.15) * cov.max(), (255, 255, 255))
        cv.outline(NAV, 0.6)
        if fl > 0.2: star(cv, *pts[1], W * 0.5 * fl, (255, 255, 255), fl)
        cv.fade(1 - smooth(0.7, 1.0, p))
    return _frames(q, d)


def sand_stream(q):
    """A streamer of blown sand: a few golden grains strung out along the wind, the lead ones brightest, spreading
    apart and thinning to nothing."""
    CRS, LIT, GLD, DRK = hexc("fff2c8"), hexc("f2c866"), hexc("d39a3a"), hexc("3e240c")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]
        for k in range(8):
            t = k / 7; x = W * (0.12 + 0.8 * t) + (rr.random() - 0.5) * 3
            y = H / 2 + (rr.random() - 0.5) * H * (0.3 + 0.5 * p) + math.sin(t * 5 + p * 4) * H * 0.12
            r = (0.45 + 0.5 * t) * (1 - 0.5 * p)
            al = 1 - smooth(0.4 + 0.5 * t, 0.6 + 0.5 * t, p + (1 - t) * 0.3)
            cv.over(seg(cv, (x - 1.6 * (1 + p), y), (x, y), 0.1, r) * al, CRS if t > 0.6 else (LIT if t > 0.3 else GLD))
        cv.outline(DRK, 0.4, alpha=0.6); cv.fade(1 - smooth(0.85, 1.0, p))
    return _frames(q, d)


def magma_ember(q):
    """An ember rising off the hot crust: a yellow-white core in an orange flake, flickering and dimming to red."""
    YEL, ORG, RED, DRED = hexc("fff0a0"), hexc("ff7a12"), hexc("d4300a"), hexc("3a0a04")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; cx, cy = W / 2, H / 2; fl = 0.8 + 0.2 * math.sin(f * 2.7 + q["v"])
        pts = [(cx, cy - H * 0.38 * fl), (cx + W * 0.24, cy), (cx, cy + H * 0.38 * fl), (cx - W * 0.24, cy)]
        cv.over(cpoly(cv, pts), mix(ORG, RED, p)); cv.over(dot(cv, cx, cy, W * 0.13 * (1 - 0.6 * p)), mix(YEL, ORG, p))
        cv.outline(DRED, 0.4, alpha=0.9); cv.glow(ORG, 1.0, 0.5 * (1 - p)); cv.fade(1 - smooth(0.7, 1.0, p))
    return _frames(q, d)


def magma_glob(q):
    """A gob of lava flung by the burst: a molten teardrop, yellow at its head, that cools as it flies into a black
    clinker with a last red seam."""
    YEL, ORG, RED, CR, INKM = hexc("fff0a0"), hexc("ff7a12"), hexc("d4300a"), hexc("2a1e1a"), hexc("0a0605")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; r = H * 0.34; cool = smooth(0.25, 0.85, p)
        c = np.maximum(dot(cv, W * 0.68, H / 2, r), seg(cv, (W * 0.1 + W * 0.3 * cool, H / 2), (W * 0.68, H / 2), 0.15, r))
        col = mix(mix(ORG, YEL, smooth(W * 0.4, W * 0.8, cv.xx)), CR, cool)
        cv.over(c, col)
        cv.over(c * smooth(0.45, 0.0, np.abs(cv.yy - H / 2 - 0.4)) * cool * (1 - smooth(0.7, 1.0, p)), RED)
        cv.outline(INKM, 0.5); cv.glow(ORG, 1.0, 0.5 * (1 - cool)); cv.fade(1 - smooth(0.8, 1.0, p))
    return _frames(q, d)


def smoke_curl(q):
    """A soft wisp of smoke shed from the trailing edge: a loose, gently waving grey stroke with a pale middle, no
    hook, that stretches, softens and dissolves."""
    PALE, GRY, DGY = hexc("d4d6dc"), hexc("8e909a"), hexc("55575f")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; nz = fbm(cv.xx * 0.4 + q["v"] * 4, cv.yy * 0.4 - p * 3, 3)
        sg = 1 if q["v"] == 0 else -1
        pts = [(W * (0.1 + 0.8 * t), H * 0.5 + sg * H * 0.18 * math.sin(t * 4.0 + p * 2) * (0.5 + 0.5 * t)) for t in np.linspace(0, 1, 24)]
        c, u, ac = stroke(cv, pts, lambda u: H * 0.16 * taper(u, 0.3, 0.6, 1.0, 1.2) * (1 + 0.5 * p), soft=2.0)
        col = mix(GRY, DGY, smooth(0.2, 0.9, ac) * 0.6); col = mix(col, PALE, smooth(0.5, 0.0, np.abs(ac)) * 0.7)
        cv.over(c * smooth(0.15 + 0.5 * p, 0.35 + 0.5 * p, nz + (1 - np.abs(ac)) * 0.55) * 0.75, col)
        cv.fade(1 - smooth(0.6, 1.0, p))
    return _frames(q, d)


def swordrain_glint(q):
    """A mote of sword-light shed by a falling blade: a four-pointed blue-white glint that twinkles and goes out."""
    ICE, INKS = hexc("bfe2ff"), hexc("0c1220")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; tw = (0.6 + 0.4 * math.cos(f * 2.1 + q["v"])) * (1 - smooth(0.6, 1.0, p))
        star(cv, W / 2, H / 2, W * 0.46 * tw + 0.5, ICE, 1.0, 45 * (f % 2) * q["v"])
        cv.outline(INKS, 0.35, alpha=0.6)
    return _frames(q, d)


def resonance_arc(q):
    """A ripple fragment flung beyond the dome: a thin arc at the qi's own stroke weight - a fine white core inside a
    thin bronze band - convex to its flight. It stays hidden while it crosses the dome, appears past the outermost
    wave, widens a little as it travels outward and fades."""
    WHT, SIL, BRZ, INKR = hexc("ffffff"), hexc("e8edf8"), hexc("e3a85a"), hexc("120c08")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; R = W * (1.1 + 0.5 * p); cx = W * 0.72 - R
        half = math.degrees(math.asin(min(0.95, H * (0.3 + 0.12 * p) / R)))
        pts = arc_pts(cx, H / 2, R, -half, half, 24)
        w0 = 1.0
        c, u, ac = stroke(cv, pts, lambda u: w0 * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8, soft=0.5)
        dd = np.hypot(cv.xx - cx, cv.yy - H / 2) - R
        cv.over(c, mix(mix(WHT, SIL, smooth(-0.4, -0.9, dd)), BRZ, smooth(0.1, 0.4, dd)))
        cv.outline(INKR, 0.3, alpha=0.8)
        cv.fade(smooth(0.38, 0.48, p) * (1 - smooth(0.7, 1.0, p)))
    return _frames(q, d)


def wind_gust(q):
    """A gust hook torn off the blade: a comma of air - a fine needle along its flight that hooks round into an open
    curl at its back - white over green with a deep green rim; it opens out and thins away."""
    WHT, PALE, GRN, DEEP = hexc("f8fff6"), hexc("d6fbd0"), hexc("8fe6a0"), hexc("0c4231")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; turn = (1.0 - 0.6 * p) * (1 if q["v"] == 0 else -1)
        cx, cy, r = W * 0.24, H * 0.5, H * 0.3
        hook = [(cx + r * math.cos(math.pi / 2 * (1 if turn > 0 else -1) + s * turn * 4.2), cy + r * math.sin(math.pi / 2 * (1 if turn > 0 else -1) + s * turn * 4.2)) for s in np.linspace(1, 0, 14)]
        sx, sy = hook[-1]
        pts = hook + [(sx + (W * 0.94 - sx) * t, sy + (H * 0.5 - sy) * t * 0.6) for t in np.linspace(0.1, 1, 10)]
        if turn < 0: pts = [(x, H - y) for x, y in pts]
        lo = 0.5 * smooth(0.35, 1.0, p)
        c, u, ac = stroke(cv, pts, lambda u: 0.95 * taper((u - lo) / (1 - lo + 1e-6), 0.25, 0.4, 1.0, 1.3) * (1 - 0.35 * p), lo, 1.0)
        cv.over(c, mix(GRN, WHT, smooth(0.5, -0.5, ac) * 0.9 + 0.1))
        cv.outline(DEEP, 0.45, alpha=0.95); cv.fade(1 - smooth(0.6, 1.0, p))
    return _frames(q, d)


def earth_dust(q):
    """Stone dust rolling out low along the ground: a thin, flat, ground-hugging smear of grey-beige haze that spreads
    sideways and dissolves into streaks."""
    LGT, DUST = hexc("ddd5c6"), hexc("a89e8e")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]
        nz = fbm(cv.xx * 0.4 + q["v"] * 5 - p * 3, cv.yy * 1.2, 3)
        sx = W * (0.28 + 0.2 * p); sy = H * (0.22 + 0.06 * p)
        e = np.clip(1 - ((cv.xx - W / 2) / sx) ** 2 - ((cv.yy - H * 0.62) / sy) ** 2, 0, 1)
        m = smooth(0.0, 0.5, e) * smooth(0.2 + 0.45 * p, 0.45 + 0.45 * p, nz + 0.35)
        cv.over(m * 0.45, mix(DUST, LGT, smooth(H * 0.8, H * 0.4, cv.yy)))
        cv.fade((1 - smooth(0.45, 1.0, p)) * smooth(0.0, 0.15, p))
    return _frames(q, d)


def venom_fume(q):
    """Venom vapour hissing off a fang's point: a slim S-shaped wisp, pale green with the fangs' dark-green edge,
    rising from a fizzing fleck, swaying and stretching as it climbs, then fading out with alpha."""
    DGR, GRN, ACD, PALE, WHT = hexc("124a16"), hexc("6ad25a"), hexc("c8ff3c"), hexc("e4ffd0"), hexc("ffffff")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; cx, cy = W * 0.5, H * 0.9
        sg = 1 if q["v"] == 0 else -1
        top = H * 0.12 + H * 0.3 * (1 - ease_out(p))
        pts = [(cx + sg * W * 0.2 * math.sin(s * 5.0 + p * 2.5) * (0.3 + 0.7 * s), cy - s * (cy - top)) for s in np.linspace(0, 1, 24)]
        c, u, ac = stroke(cv, pts, lambda u: 1.25 * taper(u, 0.15, 0.7, 0.8, 1.0) * (0.85 + 0.3 * p), soft=0.7)
        sm = Canvas(W, H); sm.over(c, mix(GRN, PALE, smooth(0.6, -0.6, ac))); sm.outline(DGR, 0.5, alpha=0.95)
        cv.over(sm.a * 0.85, sm.rgb)
        if p < 0.3:
            k = 1 - p / 0.3
            cv.over(dot(cv, cx, cy, W * 0.09 * k), ACD); cv.over(dot(cv, cx - 0.4, cy - 0.4, W * 0.035 * k), WHT)
        cv.fade(1 - smooth(0.6, 1.0, p))
    return _frames(q, d)


def sand_veil(q):
    """A gust of blinding sand behind the grains: a few broken, tapered wind streaks, each led by a bright grain at its
    head and thinning and fading back along its length, stretching out as they blow."""
    CRS, GLD, DUN = hexc("fff0c0"), hexc("e8b860"), hexc("a8762c")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]
        rk = random.Random(5 + q["v"])
        for k in range(4):
            y = H * (0.22 + 0.19 * k) + rk.uniform(-0.8, 0.8)
            hx = W * rk.uniform(0.7, 0.92) + p * 2; ln = W * rk.uniform(0.35, 0.6) * (0.8 + 0.5 * p)
            pts = [(hx - ln * t, y + 0.8 * math.sin(t * 3 + k) * t) for t in np.linspace(0, 1, 12)]
            c, u, ac = stroke(cv, pts, lambda u: 0.75 * (1 - u) ** 0.8 + 0.05, soft=0.6)
            brk = (np.mod(u * rk.uniform(2.5, 4.0) + k * 0.37, 1.0) < 0.72)                   # broken into dashes
            cv.over(c * brk * (1 - u) ** 1.3 * 0.55, mix(GLD, DUN, u))
            cv.over(dot(cv, hx, y, 0.75), CRS)
        cv.fade((1 - smooth(0.5, 1.0, p)) * smooth(0.0, 0.12, p) * 0.75)
    return _frames(q, d)


def magma_cinder(q):
    """A glowing chunk of crust flung by the burst: an angular cinder white-yellow at heart and orange at its rim,
    cooling as it flies - its glow shrinking to a red seam - into a black clinker."""
    YEL, ORG, RED, CR, RIM, INKM = hexc("fff0a0"), hexc("ff7a12"), hexc("d4300a"), hexc("241a17"), hexc("6e5a50"), hexc("0a0605")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; cx, cy = W / 2, H / 2; nv = 5 + q["v"]
        shape = [(cx + math.cos(6.283 * j / nv + rr.uniform(-0.3, 0.3)) * W * rr.uniform(0.32, 0.44),
                  cy + math.sin(6.283 * j / nv + rr.uniform(-0.3, 0.3)) * H * rr.uniform(0.3, 0.42)) for j in range(nv)]
        cool = smooth(0.1, 0.8, p)
        cov = cpoly(cv, shape)
        cv.over(cov, mix(mix(YEL, ORG, smooth(0, 0.3, p)), CR, cool))
        inner = [(cx + (x - cx) * (0.75 + 0.2 * cool), cy + (y - cy) * (0.75 + 0.2 * cool)) for x, y in shape]
        ci = cpoly(cv, inner)
        cv.over(ci, mix(mix(ORG, RED, cool), CR, smooth(0.0, 0.5, p)))
        cv.over(ci * (cv.yy < cy - H * 0.12) * smooth(0.3, 0.7, p), RIM)
        cv.over(seg(cv, (cx - W * 0.2, cy + 0.5), (cx + W * 0.18, cy - 0.5), 0.5) * ci * (1 - smooth(0.6, 0.95, p)), mix(YEL, RED, cool))
        cv.outline(INKM, 0.5); cv.glow(ORG, 1.0, 0.6 * (1 - cool)); cv.fade(1 - smooth(0.85, 1.0, p))
    return _frames(q, d)


def swordrain_splinter(q):
    """A steel splinter kicked out sideways by the landing blade: a white-hot needle of steel with a pale-blue streak
    behind it, dimming to grey steel as it flies."""
    WHT, ICE, STL, INKS = hexc("ffffff"), hexc("bfe2ff"), hexc("7d8aa0"), hexc("0c1220")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; hx = W * 0.95; ln = W * 0.85 * (1 - 0.5 * p)
        cv.over(seg(cv, (hx - ln, H / 2), (hx, H / 2), 0.05, H * 0.34), mix(ICE, STL, p * 0.6))
        cv.over(seg(cv, (hx - ln * 0.45, H / 2), (hx, H / 2), 0.03, H * 0.16), mix(WHT, ICE, p))
        cv.outline(INKS, 0.35, alpha=0.8); cv.fade(1 - smooth(0.6, 1.0, p))
    return _frames(q, d)


def venom_drip(q):
    """A bright bead of venom falling from a fang's point: an acid-green teardrop (point trailing, +x leading) with a
    white glint and a dark-green rim, stretching a little as it falls."""
    DGR, ACD, PALE, WHT = hexc("124a16"), hexc("c8ff3c"), hexc("eaffb0"), hexc("ffffff")
    def d(cv, p, f, rr):
        W, H = q["W"], q["H"]; r = H * 0.3; hx = W * 0.72
        cv.over(np.maximum(dot(cv, hx, H / 2, r), seg(cv, (W * (0.12 + 0.1 * (1 - p)), H / 2), (hx, H / 2), 0.15, r)), mix(ACD, PALE, 0.2))
        cv.over(dot(cv, hx + r * 0.3, H / 2 - r * 0.35, r * 0.35), WHT)
        cv.outline(DGR, 0.45, alpha=0.95); cv.fade(1 - smooth(0.75, 1.0, p))
    return _frames(q, d)


# ---------------------------------------------------------------- the table
register("wind", wind, 160, 40, N, V=1, face="along", life=0.8, length=3.2, material="blend",
         beh={"b": "boomerang", "speed": 12, "range": 8},
         en="Gale Edge", ko="풍인검", kind="sword", tint=(0.75, 1.0, 0.78), icon=("#f0fff0", "#8fe6a0", "#1b5e45"), tier="A", module=MOD)
piece("wind", "gust", wind_gust, 20, 10, N=6, V=2, face="dir", drag=1.6, count=4, speed=(2.5, 4.0), size=(0.46, 0.58),
      life=(0.35, 0.55), at="along", dir="fwd", spread=0.35, delay=2, stagger=4)
register("chain", chain, 160, 48, N, V=1, face="along", life=0.8, length=4.4, material="blend",
         beh={"b": "stay"},
         en="Linked Fang", ko="사편검", kind="longsword", tint=(0.8, 0.82, 0.88), icon=("#f4f7fc", "#a3aec0", "#d8242c"), tier="A", module=MOD)
piece("chain", "spark", chain_spark, 26, 6, N=5, V=1, face="dir", gravity=4, drag=2.0, count=3, speed=(5.0, 8.0), size=(0.55, 0.7),
      life=(0.22, 0.32), at="tip", dir="fwd", spread=0.8, delay=4, stagger=0)
register("earth", earth, 160, 56, N, V=1, face="along", life=1.0, length=4.4, material="blend",
         beh={"b": "ground", "speed": 10, "range": 10},
         en="Earthvein", ko="지맥검", kind="greatsword", tint=(0.72, 0.55, 0.38), icon=("#ffb24a", "#7a5032", "#2a160a"), tier="A", module=MOD)
piece("earth", "rock", earth_rock, 8, 8, N=6, V=2, face="xyz", spin=260, gravity=14, drag=0.5, count=3, speed=(3.5, 5.0),
      size=(0.16, 0.22), life=(0.5, 0.7), at="along", dir="up", spread=0.5, delay=1, stagger=6)
piece("earth", "dust", earth_dust, 24, 8, N=6, V=2, face="xyz", drag=2.5, count=2, speed=(0.6, 1.0),
      size=(0.6, 0.8), life=(0.6, 0.9), at="along", dir="fwd", spread=0.15, delay=3, stagger=6)
register("venom", venom, 160, 52, N, V=1, face="along", life=0.9, length=2.6, material="blend",
         beh={"b": "stay"},
         en="Viper Fang", ko="독아검", kind="dagger", tint=(0.55, 0.95, 0.35), icon=("#c8ff3c", "#3fbf2a", "#0a140a"), tier="A", module=MOD)
piece("venom", "fume", venom_fume, 16, 24, N=6, V=2, face="xyz", gravity=-0.6, drag=1.8, count=3, speed=(0.5, 1.0),
      size=(0.4, 0.46), life=(0.8, 1.1), at="tip", dir="up", spread=0.5, delay=6, stagger=3)
piece("venom", "drip", venom_drip, 10, 6, N=5, V=1, face="dir", gravity=12, drag=0.3, count=1, speed=(0.2, 0.5),
      size=(0.22, 0.26), life=(0.45, 0.6), at="tip", dir="down", spread=0.1, delay=8, stagger=0)
register("mirror", mirror, 150, 44, N, V=1, face="along", life=0.8, length=3.4, material="blend",
         beh={"b": "echo", "ticks": 10},
         en="Mirrorblade", ko="경면검", kind="saber", tint=(0.85, 0.93, 1.0), icon=("#f2f7ff", "#9fd4ff", "#3c5a82"), tier="A", module=MOD)
piece("mirror", "shard", mirror_shard, 20, 20, N=6, V=2, face="xyz", spin=300, gravity=6, drag=1.0, count=4, speed=(2.0, 3.5),
      size=(0.5, 0.62), life=(0.45, 0.65), at="along", dir="out", spread=0.7, delay=10, stagger=0)
register("sand", sand, 160, 40, N, V=1, face="along", life=1.0, length=3.4, material="blend",
         beh={"b": "stay"},
         en="Dune Edge", ko="사막검", kind="sword", tint=(0.95, 0.8, 0.5), icon=("#fff2c8", "#d39a3a", "#5a3410"), tier="A", module=MOD)
piece("sand", "veil", sand_veil, 32, 14, N=6, V=2, face="xyz", drag=1.5, count=2, speed=(0.8, 1.4), size=(0.8, 1.0),
      life=(0.6, 0.9), at="trail", dir="fwd", spread=0.3, delay=6, stagger=6)
piece("sand", "stream", sand_stream, 24, 8, N=6, V=2, face="dir", gravity=0.8, drag=1.0, count=6, speed=(2.0, 3.5),
      size=(0.45, 0.6), life=(0.4, 0.7), at="along", dir="fwd", spread=0.35, delay=5, stagger=8)
register("magma", magma, 160, 64, N, V=2, face="along", life=1.0, length=4.2, material="blend",
         beh={"b": "delay", "ticks": 20},
         en="Magma Shell", ko="용암검", kind="greatsword", tint=(0.35, 0.25, 0.22), icon=("#ffb040", "#ff7a12", "#1e1614"), tier="A", module=MOD)
piece("magma", "ember", magma_ember, 8, 8, N=6, V=2, face="xyz", gravity=-1.2, drag=1.5, count=4, speed=(0.6, 1.4),
      size=(0.16, 0.22), life=(0.6, 0.9), at="along", dir="up", spread=0.5, delay=3, stagger=4, only=[0])
piece("magma", "cinder", magma_cinder, 10, 10, N=6, V=2, face="xyz", spin=240, gravity=10, drag=0.5, count=5, speed=(3.0, 5.0),
      size=(0.34, 0.44), life=(0.55, 0.8), at="along", dir="out", spread=0.6, delay=0, stagger=1, only=[1])
register("smoke", smoke, 144, 56, N, V=1, face="along", life=0.9, length=3.0, material="blend",
         beh={"b": "echo", "ticks": 8},
         en="Smoke Shadow", ko="연영검", kind="dagger", tint=(0.62, 0.62, 0.68), icon=("#ffffff", "#9a9caa", "#2a2a34"), tier="A", module=MOD)
piece("smoke", "curl", smoke_curl, 24, 10, N=6, V=2, face="xyz", spin=0, gravity=-0.3, drag=1.8, count=2, speed=(0.5, 0.9),
      size=(0.5, 0.6), life=(0.6, 0.9), at="trail", dir="back", spread=0.3, delay=4, stagger=4)
register("swordrain", swordrain, 48, 120, N, V=1, face="xyz", life=0.9, length=1.5, material="blend",
         beh={"b": "fall", "count": 5, "height": 6, "every": [3]},
         en="Sword Rain", ko="검우검", kind="sword", tint=(0.8, 0.86, 0.96), icon=("#ffffff", "#bfe2ff", "#3a4458"), tier="A", module=MOD)
piece("swordrain", "splinter_l", swordrain_splinter, 20, 5, N=5, V=1, face="dir", gravity=5, drag=1.5, count=1, speed=(4.0, 6.5),
      size=(0.5, 0.62), life=(0.2, 0.32), at="centre", dir="back", spread=0.5, delay=4, stagger=0)
piece("swordrain", "splinter_r", swordrain_splinter, 20, 5, N=5, V=1, face="dir", gravity=5, drag=1.5, count=1, speed=(4.0, 6.5),
      size=(0.5, 0.62), life=(0.2, 0.32), at="centre", dir="fwd", spread=0.5, delay=4, stagger=0)
register("resonance", resonance, 160, 52, 12, V=1, face="along", life=0.9, length=2.6, material="blend",
         beh={"b": "stay"},
         en="Resonance", ko="공명검", kind="longsword", tint=(0.9, 0.78, 0.55), icon=("#f6f8ff", "#e0a456", "#5a3210"), tier="A", module=MOD)
piece("resonance", "arc1", resonance_arc, 16, 24, N=8, V=1, face="dir", drag=0.6, count=1, speed=(4.5, 5.5),
      size=(0.5, 0.56), life=(0.5, 0.6), at="centre", dir="up", spread=0.2, delay=2, stagger=0)
piece("resonance", "arc2", resonance_arc, 16, 24, N=8, V=1, face="dir", drag=0.6, count=1, speed=(4.5, 5.5),
      size=(0.5, 0.56), life=(0.5, 0.6), at="centre", dir="up", spread=0.2, delay=6, stagger=0)
piece("resonance", "arc3", resonance_arc, 16, 24, N=8, V=1, face="dir", drag=0.6, count=1, speed=(4.5, 5.5),
      size=(0.5, 0.56), life=(0.5, 0.6), at="centre", dir="up", spread=0.2, delay=10, stagger=0)


