"""Sword qi S6-S10 (docs/sword_qi_design.md section 10-1): the flagship swords' pictures. See tools/qiart.py for the
conventions. Each has its own silhouette and its own way of ending:
    whale      S6 천경검  a breaking tidal slash: a white-teal cutting rim crowned with clawed foam, a deep sea body
                          under it with vivid glowing markings, a fluke-hooked tip; it sinks, bubbles rising (ground)
    ink        S7 수묵검  one long calligraphy stroke: a sharp angled entry (起筆) pressed wet, then a dramatic dry-brush
                          (飛白) split into needle-pointed bristle trails; it bleeds out into wash rings
    ink_seal              the vermilion seal 斬 stamped on the finisher, with an ink burst and a brush flick (step 3)
    butterfly  S8 호접검  a thin translucent wing-membrane slash, veined, gold-tipped; its three cells unfold as wings
    butterfly_wing        one blade-winged light butterfly thrown off the cut; it bursts into gold dust (scatter)
    aurora     S9 극광검  a ribbon of aurora standing on a razor hem, twisted once, its top hard-cut on a bright
                          diagonal; wide swaying rays; it peels off upward band by band
    glassrose  S10 유리장미검 a crystal saber of a few large crimson/rose/garnet panes in heavy gold leading, a rose
                          medallion and a white ray through it; it breaks along its leading into tumbling panes
"""
import math, random
import numpy as np
from qiart import (Canvas, register, stroke, crescent_w, taper, arc_pts, curve, noise, fbm, smooth, ease_out, ease_in,
                   mix, hexc, bands, disc, polygon, blur, dilate, clamp, piece, polyline, INK)

N = 12


# ---------------------------------------------------------------- small shared shapes
def ellipse(cv, x, y, rx, ry, ang=0.0):
    """An anti-aliased ellipse (ang in radians, rx along ang)."""
    c, s = math.cos(ang), math.sin(ang)
    dx, dy = cv.xx - x, cv.yy - y
    lx, ly = dx * c + dy * s, -dx * s + dy * c
    r = np.hypot(lx / max(rx, 1e-3), ly / max(ry, 1e-3))
    return np.clip((1 - r) * min(rx, ry) * cv.S + 0.5, 0, 1)


def spark(cv, x, y, r, ang=0.0):
    """A four-pointed glint (sharp star)."""
    c, s = math.cos(ang), math.sin(ang)
    dx, dy = cv.xx - x, cv.yy - y
    lx, ly = np.abs(dx * c + dy * s), np.abs(-dx * s + dy * c)
    d = (lx / max(r, 1e-3)) ** 0.5 + (ly / max(r, 1e-3)) ** 0.5
    return np.clip((1 - d) * 2.2, 0, 1)


def drop(cv, x, y, r, ang):
    """A teardrop: round head at (x, y), its tail pointing along ang (radians)."""
    c, s = math.cos(ang), math.sin(ang)
    dx, dy = cv.xx - x, cv.yy - y
    lx, ly = dx * c + dy * s, -dx * s + dy * c
    wid = np.where(lx < 0, np.sqrt(np.clip(1 - (lx / r) ** 2, 0, 1)) * r, r * np.clip(1 - lx / (r * 3.2), 0, 1) ** 1.4)
    inside = np.where(lx < -r, 0, wid - np.abs(ly))
    return np.clip(inside * cv.S + 0.5, 0, 1) * (lx > -r) * (lx < r * 3.2)


def ring(cv, x, y, r, w):
    return np.clip((w - np.abs(np.hypot(cv.xx - x, cv.yy - y) - r)) * cv.S + 0.5, 0, 1)


def frame_pts(fn, n=64):
    P = np.array([fn(u) for u in np.linspace(0, 1, n)])
    T = np.gradient(P, axis=0); T /= np.maximum(np.hypot(T[:, 0], T[:, 1]), 1e-9)[:, None]
    Nn = np.stack([-T[:, 1], T[:, 0]], 1)          # normal pointing to the right of travel (y+ for L->R)
    return P, Nn


def at(P, Nn, u, a):
    """Point at u (0..1) along a sampled curve, offset a (canvas units) along its normal."""
    i = u * (len(P) - 1); i0 = int(min(max(math.floor(i), 0), len(P) - 2)); t = i - i0
    p = P[i0] * (1 - t) + P[i0 + 1] * t; n = Nn[i0] * (1 - t) + Nn[i0 + 1] * t
    return p + n * a


def tangent(P, u):
    i = int(min(max(round(u * (len(P) - 1)), 1), len(P) - 2))
    d = P[i + 1] - P[i - 1]; return d / (np.hypot(*d) or 1)


def _frames(q, fn):
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1); cv = Canvas(q["W"], q["H"]); fn(cv, f, p); out.append(cv.frame())
    return out


def tf(pts, c, dx, dy, rot, sx, sy=1.0):
    """Move a polygon rigidly: scale (sx across its own x, sy) and turn about c, then shift."""
    cr, sr = math.cos(rot), math.sin(rot)
    o = []
    for x, y in pts:
        lx, ly = (x - c[0]) * sx, (y - c[1]) * sy
        o.append((c[0] + dx + lx * cr - ly * sr, c[1] + dy + lx * sr + ly * cr))
    return o


def inset(pts, d):
    c = (sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts))
    o = []
    for x, y in pts:
        L = math.hypot(x - c[0], y - c[1]) or 1
        k = max(0.0, 1 - d / L); o.append((c[0] + (x - c[0]) * k, c[1] + (y - c[1]) * k))
    return o


# ================================================================ S6 천경검 Sky Whale
def whale(q):
    """A breaking tidal slash. Its outer edge is the cutting rim: hard white, then white-teal, then vivid teal; on it
    rides a crest of clawed foam - white fingers curling back off the rim like a great wave's. Under the rim the
    body deepens through sea-teal to a deep-navy underside, and along it runs a line of vivid teal bioluminescent
    markings (dashes, each with a halo) that a pulse of light travels down. The front runs out to a needle; the far
    end hooks up into a whale's fluke. It surfaces (rising and lengthening), rolls, then sinks: eaten from beneath,
    the rim the last to go, while a few bubbles rise slowly out of it - the reverse rain."""
    W, H = q["W"], q["H"]; v = q["v"]
    WHITE, RIML, RIM, SEA, DEEP, NAVY = hexc("ffffff"), hexc("c6fffa"), hexc("3ff2e6"), hexc("1690b4"), hexc("0c3a78"), hexc("081a46")
    LUM, OUT = hexc("6dfff0"), hexc("04102e")
    rnd = random.Random(600 + v)
    claws = [(uk_ + rnd.uniform(-0.012, 0.012), ln_ * rnd.uniform(0.92, 1.08), rnd.uniform(0, 6.28))
              for uk_, ln_ in ((0.37, 0.42), (0.48, 0.58), (0.585, 0.74), (0.68, 0.92), (0.775, 1.15))]
    spots = [(rnd.uniform(0.07, 0.86), rnd.uniform(0.02, 0.55), rnd.uniform(0.35, 1.0)) for _ in range(19)]
    sprays = [[(rnd.uniform(0.3, 1.1), rnd.uniform(0.7, 1.25), rnd.uniform(0.18, 0.4)) for _ in range(3)] for _ in range(6)]
    bubbles = [(rnd.uniform(0.15, 0.85), rnd.uniform(0.6, 1.3), rnd.uniform(0, 6.28), rnd.uniform(0.0, 0.25)) for _ in range(7)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        rise = ease_out(min(1, p / 0.2))
        sink = max(0.0, (p - 0.55) / 0.45)
        roll = p * 1.3
        def cl(u):
            x = W * (0.03 + 0.9 * u)
            y = H * 0.74 - H * 0.24 * math.sin(math.pi * min(u, 0.78) / 0.78 * 0.92) + H * 0.02 * math.sin(2 * math.pi * (u * 1.3 - roll))
            if u > 0.7:
                k = (u - 0.7) / 0.3
                y -= H * 0.42 * k ** 2.0; x -= W * 0.035 * k ** 3
            return (x, y + (1 - rise) * H * 0.1)
        P, Nn = frame_pts(cl, 72)
        wmax = H * 0.16
        head = 0.4 + 0.6 * rise
        def wid(u):
            w = wmax * np.sin(np.pi * np.clip(u, 0, 1) ** 0.85) ** 1.1
            if head < 1: w = w * np.clip((head - u) / 0.15, 0, 1) ** 0.7
            return w
        cov, u, ac = stroke(cv, [tuple(x) for x in P], wid, 0, head)
        if sink > 0:      # eaten from beneath, the belly first, the rim last
            nz = fbm(cv.xx * 0.12, cv.yy * 0.25, 40 + v)
            front = sink * 1.7 - 0.3
            cov = cov * smooth(front - 0.04, front + 0.1, (1 - ac) * 0.5 + 0.2 * nz)
        pulse_at = -0.2 + p * 1.6
        # across: hard white edge, white-teal, vivid teal rim, sea, deep, navy underside
        col = mix(DEEP, NAVY, smooth(-0.25, 0.75, ac))
        col = mix(col, SEA, smooth(-0.5, -0.72, ac))
        col = mix(col, RIM, smooth(-0.72, -0.82, ac))
        col = mix(col, WHITE, smooth(-0.86, -0.95, ac))
        # flow lines in the sea body (fine, lighter, along the length)
        fl_ = smooth(0.9, 0.98, np.cos(ac * math.pi * 5 + u * 3)) * smooth(-0.2, 0.1, ac) * smooth(0.8, 0.5, ac)
        col = mix(col, SEA, fl_ * 0.3)
        cv.over(cov * 0.97, col)
        # bioluminescent markings: a row of dashes low on the body, vivid teal with halos, a pulse runs down them
        lum = np.zeros(cv.a.shape)
        for k, (uk, aa, sz) in enumerate(spots):
            if uk > head - 0.05: continue
            ww = float(wid(np.array(uk)))
            if ww < 0.8: continue
            c_ = at(P, Nn, uk, ww * aa)
            b = 0.7 + 0.3 * math.exp(-((uk - pulse_at) / 0.1) ** 2)
            b *= 0.8 + 0.2 * math.sin(f * 1.7 + k * 2.3)
            lum = np.maximum(lum, disc(cv, c_[0], c_[1], max(0.6, ww * 0.17 * sz)) * b)
        lum = lum * np.clip(cov * 1.4, 0, 1)
        cv.glow(LUM, 1.8, 1.3 * (1 - 0.5 * sink), src=lum)
        cv.over(np.clip(blur(lum, 1.1 * cv.S) * 1.8, 0, 1) * cov * 0.55, LUM)
        cv.over(np.clip(lum * 1.5, 0, 1), mix(LUM, WHITE, 0.45))
        cv.outline(OUT, 0.7, alpha=0.95)
        cv.glow(RIM, 2.0, 0.4 * (1 - sink))
        # the foam crest: breaking-wave lips - thin tapering hooks, all tilted back the same way, growing toward
        # the fluke, each lip breaking into a few spray dots; white over a cyan shadow
        FOAM = hexc("e6fbff")
        # a low, broken foam line along the front third, so the crest reads as one wave
        fu = np.linspace(0.05, 0.42, 30)
        fpts = [tuple(at(P, Nn, uu, -float(wid(np.array(uu))) - 0.5 - 1.1 * uu / 0.42)) for uu in fu if uu < head - 0.03]
        if len(fpts) > 3:
            fm, fuu, _ = stroke(cv, fpts, lambda uu: 0.4 + 0.7 * np.clip(uu, 0, 1))
            fm = fm * smooth(0.25, 0.4, noise(fuu * 9, 0.5, 120 + v + f)) * (1 - smooth(0.3, 0.6, sink))
            cv.under(np.clip(blur(fm, 0.4 * cv.S) * 1.5, 0, 1) * 0.8, RIM)
            cv.over(fm, FOAM)
        for k, (uk, ln, ph) in enumerate(claws):
            th_ = 0.4 + 0.35 * smooth(0.7, 1.1, ln)     # the tallest lean further back, curling lips
            if uk > head - 0.06: continue
            ww = float(wid(np.array(uk)))
            grow = smooth(0.0, 0.12, head - uk)
            brk = smooth(0.25 + 0.06 * k / 8, 0.55, sink)
            L = H * 0.26 * ln * grow * (1 - brk) * (0.92 + 0.08 * math.sin(f * 1.3 + ph))
            if L < 0.8: continue
            b0 = at(P, Nn, uk, -ww * 0.8)
            t0 = tangent(P, uk); n0 = np.array([t0[1], -t0[0]])          # outward (up) normal
            n_ = n0 * math.cos(th_) - t0 * math.sin(th_); t_ = t0 * math.cos(th_) + n0 * math.sin(th_)   # tilted back
            cu = 0.08 * math.sin(f * 0.9 + ph)
            ctrl = [b0 - t_ * L * 0.45, b0 + n_ * L * 0.3 - t_ * L * 0.1, b0 + n_ * L * 0.72 + t_ * L * 0.1,
                    b0 + n_ * L * (0.7 + cu) + t_ * L * 0.5, b0 + n_ * L * (0.42 + cu) + t_ * L * (0.6 + cu)]
            pts = []
            for j in range(18):                       # a Catmull-Rom through the control points
                tt = j / 17 * (len(ctrl) - 1); i0 = min(int(tt), len(ctrl) - 2); fr = tt - i0
                p0 = ctrl[max(i0 - 1, 0)]; p1 = ctrl[i0]; p2 = ctrl[i0 + 1]; p3 = ctrl[min(i0 + 2, len(ctrl) - 1)]
                pts.append(0.5 * (2 * p1 + (-p0 + p2) * fr + (2 * p0 - 5 * p1 + 4 * p2 - p3) * fr ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * fr ** 3))
            thn = 1 - 0.3 * smooth(0.7, 1.1, ln)
            wf = lambda uu, thn=thn: L * 0.1 * taper(uu, 0.25, 0.35, 0.8, 1.7) * (thn + (1 - thn) * smooth(0.55, 0.85, uu)) + 0.06
            fa = (0.5 + 0.5 * smooth(0.2, 0.6, uk)) * (1 - brk)
            sh, _, _ = stroke(cv, [tuple(x - n0 * 0.6 - t0 * 0.4) for x in pts], wf)
            cv.over(sh * fa, RIM)
            m, _, _ = stroke(cv, [tuple(x) for x in pts], wf)
            cv.over(m * fa, FOAM)
            # the lip breaks into spray: dots flung on past its tip
            dv = pts[-1] - pts[-3]; dv = dv / (np.hypot(*dv) + 1e-6)
            for j in range(3):
                tw = 0.6 + 0.4 * math.sin(f * 2.3 + ph + j * 1.7)
                sp_ = pts[-1] + dv * L * (0.16 + 0.17 * j) + n0 * L * 0.05 * (j - 1) * math.sin(ph + f)
                cv.over(disc(cv, sp_[0], sp_[1], max(0.3, L * (0.055 - 0.012 * j))) * tw * fa, FOAM)
        # the cutting rim, brightest of all, laid over the foam's roots
        cv.over(cov * smooth(-0.8, -0.93, ac) * (1 - 0.6 * sink), mix(RIM, WHITE, 0.45))
        # reverse rain: bubbles rising slowly out of the sinking body
        if sink > 0:
            for k, (uk, sz, ph, dl) in enumerate(bubbles):
                t_ = clamp((sink - dl) / (1 - dl))
                if t_ <= 0: continue
                bx, by = at(P, Nn, uk, 0)
                y = by - H * 0.42 * ease_out(t_) ; x = bx + 1.2 * math.sin(t_ * 6 + ph)
                r = sz * (0.8 + 0.4 * t_)
                a_ = smooth(0.0, 0.15, t_) * (1 - smooth(0.75, 1.0, t_))
                cv.over(ring(cv, x, y, r, 0.32) * a_, RIML)
                cv.over(disc(cv, x - r * 0.35, y - r * 0.35, r * 0.28) * a_, WHITE)
                cv.under(ring(cv, x, y, r + 0.45, 0.3) * a_ * 0.9, OUT)
        cv.fade(1 - smooth(0.9, 1.0, p))
        out.append(cv.frame())
    return out


def whale_spray(q):
    """A fleck of foam flung off the crest or the fluke (it flies head first, +x): a white bead with a teal-lit
    trail and a deep-sea edge; it pulls apart into a bead and two smaller beads, which thin away."""
    W, H = q["W"], q["H"]; v = q["v"]
    FOAM, TEAL, TEAL2, OUT = hexc("ffffff"), hexc("6dfff0"), hexc("1690b4"), hexc("04102e")
    def fn(cv, f, p):
        sp = smooth(0.3, 0.8, p)
        r = H * 0.28 * (1 - 0.35 * sp)
        hx = W * (0.68 + 0.08 * p)
        m = drop(cv, hx, H / 2, r, math.pi)
        if sp > 0:
            m = m * smooth(hx - r * 1.4, hx - r * 0.9, cv.xx)
            for k, (dx, rr) in enumerate(((0.38 + 0.1 * v, 0.55), (0.62, 0.38))):
                m = np.maximum(m, ellipse(cv, hx - W * dx * (0.6 + 0.4 * sp), H / 2 + (k - 0.5) * H * 0.12 * sp, r * rr * 1.3, r * rr, 0) * sp)
        cv.over(m, mix(TEAL, FOAM, 0.55 + 0.45 * smooth(hx - r * 2, hx, cv.xx)))
        cv.outline(OUT, 0.5, alpha=0.85)
        cv.glow(TEAL2, 1.0, 0.4)
        cv.fade(1 - smooth(0.65, 1.0, p))
    return _frames(q, fn)


def whale_bubble(q):
    """A bubble of the reverse rain: a thin teal-white ring with a white highlight, wobbling as it rises, which
    pops into three white flecks."""
    W, H = q["W"], q["H"]; v = q["v"]
    WHITE, RIML, OUT, LUM = hexc("ffffff"), hexc("c6fffa"), hexc("04102e"), hexc("6dfff0")
    def fn(cv, f, p):
        cx, cy = W / 2, H / 2
        pop = smooth(0.7, 0.85, p)
        r = W * 0.3 * (0.75 + 0.25 * p)
        sx = 1 + 0.08 * math.sin(f * 1.7 + v); sy = 2 - sx
        if pop < 1:
            d = np.hypot((cv.xx - cx) / sx, (cv.yy - cy) / sy)
            rg = np.clip((0.55 - np.abs(d - r)) * cv.S + 0.5, 0, 1)
            cv.over(rg * (1 - pop), RIML)
            cv.over(disc(cv, cx - r * 0.4, cy - r * 0.4, r * 0.22) * (1 - pop), WHITE)
            cv.over(disc(cv, cx - r * 0.1, cy - r * 0.6, r * 0.1) * (1 - pop), WHITE)
            cv.outline(OUT, 0.5, alpha=0.8)
        if pop > 0:
            for k in range(3):
                a = -math.pi / 2 + (k - 1) * 1.1 + v
                cv.over(spark(cv, cx + math.cos(a) * r * (1 + pop), cy + math.sin(a) * r * (1 + pop), W * 0.14 * (1 - 0.5 * pop), 0.4 * k)
                        * (1 - smooth(0.85, 1.0, p)), WHITE)
        cv.glow(LUM, 1.2, 0.5)
    return _frames(q, fn)


# ================================================================ S7 수묵검 Ink Wash
def ink(q):
    """One long stroke of a calligraphy brush. It enters with a sharp angled cut (起筆): a needle corner at the top
    left, the brush pressed down behind it into a wet head whose rim has pooled darker, bleeding a little into the
    paper. It sweeps on, thinning, and at its middle the hairs part: the stroke becomes seven separate bristle
    trails (飛白), paper white between them, each running out to its own hard needle point. Drops shaken off the
    trail ends fly on and fall. Then it bleeds into the paper: tide-line wash rings spread out from it, thinning and
    paling, while the ink itself breaks up in feathered patches and is gone."""
    W, H = q["W"], q["H"]; v = q["v"]
    BLACK, CHAR, GREY, RINGC, PAPER = hexc("070609"), hexc("1d1c23"), hexc("57565f"), hexc("8e8d99"), hexc("f3ecdc")
    rnd = random.Random(700 + v)
    K = 7
    trails = []
    pos = sorted(rnd.uniform(-0.9, 0.9) for _ in range(K))
    pos = [pos[0]] + [max(pp, pos[i] + 0.1) for i, pp in enumerate(pos[1:])]
    away = rnd.sample(range(K), 3)
    for k in range(K):
        a_ = pos[k]
        ba = k in away
        trails.append(dict(a=a_, end=0.99 - 0.2 * abs(a_) ** 1.3 - rnd.uniform(0, 0.14), w=rnd.uniform(0.45, 1.35),
                           brk=rnd.uniform(0.58, 0.74), bl=rnd.uniform(0.02, 0.045) if ba else rnd.uniform(0.0, 0.015),
                           drift=(rnd.uniform(0.25, 0.5) * (1 if a_ >= 0 else -1)) if ba else 0.0,
                           brk2=rnd.uniform(0.75, 0.9), bl2=rnd.uniform(0.0, 0.02)))
    drops_ = [(rnd.choice(range(K)), rnd.uniform(-1, 1), rnd.uniform(0.5, 0.85)) for _ in range(5)]
    def cl(u):
        return (W * (0.025 + 0.95 * u), H * 0.56 + H * 0.12 * math.sin(math.pi * u * 1.1) - H * 0.3 * u ** 2.2)
    pts = curve(cl, 80)
    P, Nn = frame_pts(cl, 80)
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        d, u, side = polyline(cv, pts)
        sd = d * side
        wmax = H * 0.155
        # a pressed brush tip: the point comes in at the upper left and swells down into the belly, then thins
        uc = np.clip(u, 0, 1)
        sd = sd + wmax * 0.45 * (1 - smooth(0.0, 0.2, uc)) ** 1.5
        belly = wmax * (1 + 0.3 * np.exp(-((uc - 0.2) / 0.1) ** 2)) * (1 - 0.48 * uc ** 0.9)
        env = belly * np.where(sd < 0, np.clip(uc / 0.16, 0, 1) ** 0.75, np.clip(uc / 0.22, 0, 1) ** 0.6)
        env = env * (1 + 0.07 * (noise(u * 9, np.sign(sd) * 3, 77 + v) - 0.5))
        entry = (u >= 0).astype(float)
        write = ease_out(min(1, p / 0.26))
        head = 0.12 + 0.95 * write
        hw_b = env * (1 - smooth(0.4, 0.56, u))
        body = np.clip((hw_b - np.abs(sd)) * cv.S / 0.6 + 0.5, 0, 1) * entry * smooth(0.05, 0.3, hw_b)
        acb = sd / np.maximum(env, 1e-3)
        # 飛白 starting mid-stroke: a few dry gaps open inside the back half and run on into the split
        gapm = np.zeros(sd.shape)
        for (ga, gu, gw) in ((-0.45, 0.24, 0.12), (0.08, 0.3, 0.09), (0.5, 0.36, 0.11)):
            gwid = env * gw * smooth(gu, gu + 0.12, u) * (0.6 + 0.4 * noise(u * 14, ga * 5, 61 + v))
            gap_ = np.clip((gwid - np.abs(acb - ga) * env) * cv.S / 0.5 + 0.5, 0, 1) * (gwid > 0.05)
            gapm = np.maximum(gapm, gap_ * (u < 0.62))
        body = body * (1 - gapm)
        sm = np.zeros(sd.shape)
        fan = 1 + 0.4 * smooth(0.45, 1.0, u)
        for st in trails:
            c = st["a"] * env * 0.88 * fan + st["drift"] * H * np.clip(u - st["brk"], 0, None) * 0.9
            run = np.clip((st["end"] - u) / max(st["end"] - 0.42, 0.1), 0, 1)
            seg = np.where(u > st["brk"] + st["bl"], np.clip((u - st["brk"] - st["bl"]) / 0.03, 0, 1) ** 0.6, 1.0) if st["drift"] else 1.0
            sw = env / K * 1.2 * st["w"] * (0.06 + 0.94 * run ** 0.85) * (u > 0.3) * seg
            pre = np.clip((st["brk"] - u) / 0.04, 0, 1) ** 0.6 if st["drift"] else 1.0
            sw = sw * np.where(u < st["brk"], pre, 1.0)
            gap = ((np.abs(u - st["brk"]) < st["bl"]) | (np.abs(u - st["brk2"]) < st["bl2"])) * smooth(0.5, 0.7, u)
            m = np.clip((sw - np.abs(sd - c)) * cv.S / 0.5 + 0.5, 0, 1) * (u < st["end"]) * (1 - gap) * smooth(0.02, 0.1, sw)
            sm = np.maximum(sm, m)
        ink = np.maximum(body, sm) * (u <= 1) * (1 - gapm)
        ink = ink * smooth(head, head - 0.025, u + 0.02 * np.abs(acb))
        if p <= 0.5: ink_full = ink
        bleed = max(0.0, (p - 0.5) / 0.5)
        # the paper between the trails, so the split reads on any ground
        between = np.clip(blur(sm, 1.0 * cv.S) * 1.8, 0, 1) * (1 - sm) * smooth(0.48, 0.58, u) * (u < 0.985) * (np.abs(sd) < env * fan * 0.92)
        cv.over(between * 0.55 * (1 - bleed) * smooth(head, head - 0.03, u), PAPER)
        # bleeding out: a front runs back from the tip to the entry; behind it the core thins from its edges
        # while a lighter halo spreads outward from it, paling as it goes - and is gone
        uf = 1.12 - 1.45 * bleed
        fe = fbm(cv.xx * 0.28, cv.yy * 0.28, 90 + v)
        T = u + 0.22 * (fe - 0.5) + 0.05 * np.clip(np.abs(acb), 0, 1.5)
        coreK = 1.0
        if bleed > 0:
            age = clamp((T - uf) / 0.4)
            past = smooth(uf - 0.04, uf + 0.04, T)
            lim = 1.05 - 1.2 * age * past
            coreK = np.clip((lim - np.abs(acb)) / 0.12 + 0.5, 0, 1)
            Hs = blur(ink_full, 1.4 * cv.S) * (1 - age) + blur(ink_full, 3.2 * cv.S) * age
            Hf = Hs * (0.6 + 0.8 * fe)
            halo = smooth(0.04, 0.3, Hf) * past * (1 - age) ** 1.3 * (1 - ink * coreK)
            tide = smooth(0.03, 0.06, Hf) * smooth(0.11, 0.06, Hf) * past * (1 - age) * smooth(0.42, 0.62, fbm(cv.xx * 0.5, cv.yy * 0.5, 93 + v))
            cv.over(halo * 0.55, mix(hexc("8a8994"), hexc("c6c5ce"), age))
            cv.over(tide * 0.45, hexc("5a5964"))
        # the ink: black body, its rim pooled darker on the wet head, fine hair streaks lighter
        hair = noise(u * 3.0, sd * 2.4, 51 + v)
        # 먹 black; blackest where it pools along the belly (lower) edge
        pool = np.clip(smooth(0.45, 0.9, acb) + 0.4 * smooth(0.45, 0.75, noise(u * 7, 0.5, 71 + v)) * smooth(0.6, 0.2, u), 0, 1)
        tone = mix(hexc("1c1b22"), BLACK, pool)
        tone = mix(tone, hexc("3a3942"), smooth(0.7, 0.85, hair) * 0.35 * smooth(0.12, 0.3, u) * (1 - pool))
        # a lighter grey wet bloom just inside the upper rim
        tone = mix(tone, hexc("5a5964"), smooth(-0.92, -0.78, acb) * smooth(-0.5, -0.66, acb) * 0.75 * (u < 0.6))
        al = ink * coreK
        cv.over(al, tone)
        # drops shaken off the trail ends: they fly on and fall, and fade
        if p > 0.2:
            for k, (ti, b_, r) in enumerate(drops_):
                st = trails[ti]
                t_ = (p - 0.2) / 0.55
                if t_ > 1: continue
                x0, y0 = at(P, Nn, st["end"] - 0.01, st["a"] * wmax * 0.5)
                vx, vy = W * (0.04 + 0.03 * b_), -H * (0.15 + 0.1 * b_)
                x = x0 + vx * t_ * (1 if x0 < W * 0.9 else 0.3); y = y0 + vy * t_ + H * 0.9 * t_ * t_
                ang = math.atan2(vy + 2 * H * 0.9 * t_, vx) + math.pi
                m = drop(cv, x, y, r * (1 - 0.4 * t_), ang)
                cv.under(np.clip(blur(m, 0.6 * cv.S) * 2, 0, 1) * 0.4 * (1 - t_), PAPER)
                cv.over(m * (1 - smooth(0.6, 1.0, t_)), BLACK)
        cv.fade(1 - smooth(0.74, 1.0, p))
        out.append(cv.frame())
    return out


def ink_splat(q):
    """A drop of ink flicked off the brush (flies head first): a black bead pulling a hair-thin tail, which beads up
    and greys as it flies; a faint paper halo keeps it legible on dark ground."""
    W, H = q["W"], q["H"]; v = q["v"]
    BLACK, GREY, PAPER = hexc("070609"), hexc("57565f"), hexc("f3ecdc")
    def fn(cv, f, p):
        r = H * 0.26 * (1 - 0.25 * p)
        hx = W * 0.75
        tail = stroke(cv, [(W * (0.08 + 0.3 * p), H / 2 + (0.5 - v) * H * 0.1), (hx, H / 2)], lambda u: r * 0.42 * u ** 1.6)[0]
        bead = smooth(0.35, 0.8, p)
        tail = tail * (1 - bead * smooth(0.4, 0.55, noise(cv.xx * 0.9, 1.0, 3 + v)))
        m = np.maximum(drop(cv, hx, H / 2, r, math.pi), tail)
        cv.over(m, mix(BLACK, GREY, smooth(0.5, 1.0, p) * 0.6))
        cv.under(np.clip(blur(cv.a, 0.8 * cv.S) * 2, 0, 1) * 0.45, PAPER)
        cv.fade(1 - smooth(0.7, 1.0, p))
    return _frames(q, fn)


def ink_drip(q):
    """Ink running off the wet stroke (falls head first): a bead hanging from a hair-thin neck that stretches, snaps
    and leaves the bead falling alone, greying."""
    W, H = q["W"], q["H"]; v = q["v"]
    BLACK, GREY, PAPER = hexc("070609"), hexc("57565f"), hexc("f3ecdc")
    def fn(cv, f, p):
        r = H * 0.26 * (1 - 0.2 * p)
        hx = W * (0.55 + 0.3 * p)
        snap = smooth(0.4, 0.55, p)
        neck0 = W * 0.06 + snap * (hx - W * 0.06) * 0.55
        neck = stroke(cv, [(neck0, H / 2), (hx, H / 2)], lambda u: r * 0.35 * (0.3 + 0.7 * u ** 2))[0] * (1 - smooth(0.55, 0.8, p))
        m = np.maximum(drop(cv, hx, H / 2, r, math.pi), neck)
        cv.over(m, mix(BLACK, GREY, smooth(0.5, 1.0, p) * 0.6))
        cv.under(np.clip(blur(cv.a, 0.8 * cv.S) * 2, 0, 1) * 0.45, PAPER)
        cv.fade(1 - smooth(0.75, 1.0, p))
    return _frames(q, fn)


# 斬 in small seal script, in seal units (-1..1): 車 on the left, 斤 on the right
ZHAN = [
    [(-0.92, -0.86), (-0.06, -0.86)],                                        # 車: top bar
    [(-0.8, -0.58), (-0.18, -0.58), (-0.18, 0.22), (-0.8, 0.22), (-0.8, -0.58)],     # the wheel box
    [(-0.8, -0.18), (-0.18, -0.18)],                                         # its middle bar
    [(-0.49, -0.86), (-0.49, 0.92)],                                         # the axle
    [(-0.92, 0.56), (-0.06, 0.56)],                                          # bottom bar
    [(0.9, -0.86), (0.14, -0.86), (0.14, 0.92)],                             # 斤: the roof and its left post
    [(0.14, -0.52), (0.74, -0.52)],                                          # the short upper bar
    [(0.14, -0.12), (0.92, -0.12)],                                          # the cross bar
    [(0.6, -0.12), (0.6, 0.92)],                                             # the right leg
]


def paint_seal(cv, cx, cy, half, ang, sx, sy, al, v):
    """The vermilion seal 斬: square, slightly turned, chipped and mottled, carved white in relief. Returns its mask."""
    RED, REDL, DARK, PAPER = hexc("c21a12"), hexc("dc3a22"), hexc("5e0806"), hexc("fbeede")
    c_, s_ = math.cos(ang), math.sin(ang)
    dx, dy = cv.xx - cx, cv.yy - cy
    lx, ly = (dx * c_ + dy * s_) / (half * sx), (-dx * s_ + dy * c_) / (half * sy)
    wear = fbm(cv.xx * 0.5, cv.yy * 0.5, 30 + v)
    chips = smooth(0.6, 0.66, noise(cv.xx * 0.35, cv.yy * 0.35, 31 + v)) * 0.1 + 0.03 * noise(cv.xx * 1.4, cv.yy * 1.4, 32 + v)
    edge = np.maximum(np.abs(lx), np.abs(ly)) + chips + 0.03 * (wear - 0.5)
    sq = np.clip((1 - edge) * half * cv.S + 0.5, 0, 1)
    col = mix(RED, DARK, smooth(0.5, 0.8, wear) * 0.5)
    col = mix(col, REDL, smooth(0.38, 0.22, wear) * 0.4)
    cv.over(sq * al, col)
    def g2c(x, y): return (cx + (x * sx * c_ - y * sy * s_) * half * 0.84, cy + (x * sx * s_ + y * sy * c_) * half * 0.84)
    lines = np.zeros(cv.a.shape)
    hv, hh_ = 0.1, 0.12
    for g in ZHAN:
        for (xa, ya), (xb, yb) in zip(g[:-1], g[1:]):
            if abs(xa - xb) < 1e-6:
                y0_, y1_ = min(ya, yb) - hh_, max(ya, yb) + hh_
                quad = [(xa - hv, y0_), (xa + hv, y0_), (xa + hv, y1_), (xa - hv, y1_)]
            else:
                x0_, x1_ = min(xa, xb) - hv, max(xa, xb) + hv
                quad = [(x0_, ya - hh_), (x1_, ya - hh_), (x1_, ya + hh_), (x0_, ya + hh_)]
            lines = np.maximum(lines, polygon(cv, [g2c(*pt) for pt in quad]))
    lines = lines * smooth(0.16, 0.26, fbm(cv.xx * 0.6, cv.yy * 0.6, 33 + v)) * sq
    cv.over(lines * al, PAPER)
    return sq


def ink_seal(q):
    """A great crescent of dry-brush ink cut in one sweep. It is pressed in at the left as a teardrop - a heavy wet
    bead that narrows at its neck and swells again into the belly - while its outer (upper) edge runs as one clean,
    hard arc. Past the crown the hairs part: five bristle trails, clearly separated, of uneven length, each broken by
    a dry gap and running out to its own needle point. As the stroke lands, the small vermilion seal 斬 stamps onto
    the tail: down from large, squash with a flash, spring back. The ink then dries out from the tail back to the
    head in flaking patches, and the seal soaks away last."""
    W, H = q["W"], q["H"]; v = q["v"]
    BLACK, CHAR, SHEEN, PAPER, RED = hexc("070609"), hexc("1d1c23"), hexc("55545e"), hexc("efe8d8"), hexc("c21a12")
    rnd = random.Random(820 + v)
    def cl(u): return (W * (0.06 + 0.88 * u), H * 0.8 - H * 0.52 * math.sin(math.pi * (0.06 + 0.9 * u)))
    pts = curve(cl, 64)
    P, Nn = frame_pts(cl, 64)
    cv0 = Canvas(W, H)
    d, u, side = polyline(cv0, pts)
    sd = d * side
    wmax = H * 0.2
    # outer (upper) edge: a clean thin arc; inner (lower): the teardrop press, its neck, then the belly
    # 側鋒 press-in: the brush lands on a sharp corner at the outer edge and flares down into the belly - widest
    # at ~37% of the length - then thins steadily into the bristles
    up = wmax * 0.34 * np.clip(u / 0.035, 0, 1) ** 0.7 * (1 - smooth(0.42, 0.64, u))
    rise = np.clip(u / 0.37, 0, 1)
    lo = wmax * 1.1 * np.where(u < 0.37, 1 - (1 - rise) ** 1.4, 1 - 0.85 * np.clip((u - 0.37) / 0.27, 0, 1))
    lo = lo * (1 - smooth(0.58, 0.66, u))
    lo = lo * (1 + 0.05 * (noise(u * 30, 1.0, 5 + v) - 0.5))
    body = np.clip((lo - sd) * cv0.S + 0.5, 0, 1) * np.clip((sd + up) * cv0.S * 1.5 + 0.5, 0, 1)
    tt = (sd + up) / np.maximum(up + lo, 1e-3)               # 0 at the outer edge, 1 at the inner
    # 飛白: long dry streaks opening in the back of the body
    dry = smooth(0.7 - 0.08 * smooth(0.2, 0.5, u), 0.76 - 0.08 * smooth(0.2, 0.5, u), noise(u * 4, tt * 7, 7 + v)) * smooth(0.18, 0.32, u) * (tt > 0.15) * (tt < 0.8)
    body = body * (1 - dry)
    # two wide 飛白 gaps on the belly, ragged, opening behind the widest point and running on to the split
    for k, (c_, u0_, gwid) in enumerate(((0.34, 0.22, 1.4), (0.66, 0.27, 1.3))):
        gw_ = gwid * smooth(u0_, u0_ + 0.08, u) * (0.75 + 0.5 * noise(u * 18, k * 3.0, 60 + v))
        cen = -up + c_ * (up + lo) + 0.6 * (noise(u * 9, k * 5.0, 66 + v) - 0.5)
        if k == 1:      # the second gap: short and broken, dry-brush speckle at its ends
            gw_ = gw_ * smooth(u0_ + 0.2, u0_ + 0.13, u) * smooth(0.3, 0.42, noise(u * 34, 7.0, 68 + v))
        gap = np.clip((gw_ - np.abs(sd - cen)) * cv0.S / 0.7 + 0.5, 0, 1) * (gw_ > 0.1)
        if k == 1:
            ends = (np.exp(-((u - u0_ - 0.03) / 0.035) ** 2) + np.exp(-((u - u0_ - 0.2) / 0.035) ** 2)) * (np.abs(sd - cen) < gwid * 2.2)
            gap = np.maximum(gap, ends * smooth(0.6, 0.68, noise(cv0.xx * 2.2, cv0.yy * 2.2, 69 + v)))
        body = body * (1 - gap)
    # five bristle trails: separated, fanning, uneven ends, each with a dry break
    trails = np.zeros(sd.shape)
    spec = [(-0.15, 0.9, 1.0), (0.18, 1.0, 1.1), (0.45, 0.8, 1.15), (0.7, 0.93, 0.95), (0.95, 0.72, 0.85)]
    for k, (tk, end, wk) in enumerate(spec):
        def tl(t, tk=tk):
            base = -wmax * 0.3 + tk * wmax * 1.05 * (1 - 0.45 * smooth(0.42, 1.0, t))
            return base + (tk - 0.4) * H * 0.2 * smooth(0.5, 1.0, t) ** 1.3
        tp = [tuple(at(P, Nn, t, tl(t))) for t in np.linspace(0.38, end, 26)]
        mt, ut, _ = stroke(cv0, tp, lambda s, wk=wk: wk * (1.35 * (1 - np.clip(s, 0, 1)) ** 0.8 + 0.08))
        gu = rnd.uniform(0.15, 0.7); gl = rnd.uniform(0.03, 0.08) if k in (1, 2, 4) else 0.0
        if gl:     # a ragged 飛白 break: torn edges, hairs left standing, specks of dry ink around it
            rag = noise(cv0.xx * 1.1, cv0.yy * 1.1, 40 + k) - 0.5
            hairs_ = smooth(0.62, 0.7, noise(ut * 40, cv0.yy * 2.2 + cv0.xx * 0.3, 44 + k))
            gap_ = smooth(gl, gl * 0.3, np.abs(ut - gu) + gl * 1.2 * rag)
            near_ = smooth(gl * 2.2, gl, np.abs(ut - gu)) * smooth(0.55, 0.7, noise(cv0.xx * 1.6, cv0.yy * 1.6, 48 + k))
            mt = mt * (1 - gap_ * (1 - 0.8 * hairs_)) * (1 - 0.8 * near_)
        trails = np.maximum(trails, mt)
    ink = np.maximum(body, trails)
    sheen = body * smooth(0.35, 0.05, tt) * smooth(0.0, 0.05, u) * (1 - smooth(0.3, 0.45, u))
    pool = body * smooth(0.6, 0.95, tt)
    tone = mix(CHAR, BLACK, np.clip(pool + 0.3, 0, 1))
    tone = mix(tone, SHEEN, sheen * 0.75)
    hairs = smooth(0.7, 0.85, noise(u * 4, tt * 14, 9 + v)) * 0.35 * (1 - pool)
    tone = mix(tone, hexc("3a3942"), hairs)
    fe = fbm(cv0.xx * 0.3, cv0.yy * 0.3, 90 + v)
    # the seal sits on the tail, among the bristles
    scx, scy = at(P, Nn, 0.8, wmax * 0.25)
    half = H * 0.36 / 2
    spl = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(1.15, 1.6), rnd.uniform(0.5, 0.95)) for _ in range(8)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        write = ease_out(min(1, (f + 1) / 4))
        head = 0.12 + 0.95 * write
        reveal = smooth(head, head - 0.04, u)
        dryp = max(0.0, (p - 0.55) / 0.45)
        keep = smooth(-0.03, 0.03, 0.75 * (1 - u) + 0.5 * fe - (1.6 * dryp - 0.1))
        a = ink * reveal * keep
        flip = bool(q.get("flip"))
        # a crisp pale edge so the cut reads on dark ground
        ac = np.clip(blur(a, 0.5 * cv.S) * 2.5, 0, 1)
        edge = np.clip(blur(ac, 0.3 * cv.S) * 3, 0, 1) * (1 - ac)
        cv.over(edge * 0.5 * (1 - 0.5 * dryp), PAPER)
        cv.over(a, mix(tone, hexc("5a5964"), dryp * 0.4))
        if flip:          # the turned-over picture: the ink mirrored top to bottom, the seal stamped un-mirrored
            cv.rgb = np.ascontiguousarray(cv.rgb[::-1]); cv.a = np.ascontiguousarray(cv.a[::-1])
        scy_ = H - scy if flip else scy
        sang = math.radians(188 if flip else -8)      # the level-cut row shows this frame turned half round: pre-turn the seal so 斬 reads upright
        # the seal
        sf = f - 3
        if sf >= 0:
            if sf == 0: sx, sy, al = 1.2, 1.2, 0.6
            elif sf == 1: sx, sy, al = 1.12, 0.86, 1.0
            elif sf == 2: sx, sy, al = 0.96, 1.04, 1.0
            else: sx, sy, al = 1.0, 1.0, 1.0
            soak = max(0.0, (p - 0.72) / 0.28)
            sq = paint_seal(cv, scx, scy_, half, sang, sx, sy, al * (1 - 0.7 * soak), v)
            if sf == 1:
                cv.glow(PAPER, 1.5, 0.7, src=sq)
            if sf >= 1:
                k_ = min(1.0, (sf - 1) / 2.0)
                for an, d_, r in spl:
                    x = scx + math.cos(an) * half * (d_ + 0.3 * k_); y = scy_ + math.sin(an) * half * (d_ + 0.3 * k_)
                    cv.over(drop(cv, x, y, r, an + math.pi) * (1 - smooth(0.4, 0.8, p)), RED)
        cv.fade(1 - smooth(0.8, 1.0, p))
        out.append(cv.frame())
    return out


# ================================================================ S8 호접검 Spirit Butterfly
SKY_, LAV_, GOLD_, WHITE_, VEIN_, MEM_ = hexc("8fd2ff"), hexc("a98cff"), hexc("ffcf4a"), hexc("ffffff"), hexc("241450"), hexc("c9b8ff")


def butterfly_mask(cv, x, y, size, ang, flap, omin=0.3, tail=0.0):
    """A butterfly seen from above, head towards ang: blade-tipped forewings, swallow-tailed hind wings. flap 0..1
    opens/closes them (1 = flat open); omin is how far closed they go."""
    c, s = math.cos(ang), math.sin(ang)
    dx, dy = cv.xx - x, cv.yy - y
    ly = -(dx * c + dy * s) / size           # along the body, head at ly < 0
    lx = (-dx * s + dy * c) / size
    o = omin + (1 - omin) * flap
    ax = np.abs(lx) / o
    fw = [(0.04, -0.1), (0.3, -0.66), (1.18, -1.02), (0.84, -0.5), (0.56, -0.02), (0.06, 0.06)]
    hw = [(0.05, 0.03), (0.56, 0.02), (0.68, 0.32), (0.44, 0.6), (0.34 + tail, 1.2 - abs(tail) * 0.5), (0.2 + tail * 0.4, 0.6), (0.06, 0.4)]
    def sdf(poly):
        Pp = np.asarray(poly); inside = np.zeros(ax.shape, bool); best = np.full(ax.shape, 1e9)
        for i in range(len(Pp)):
            (x0, y0), (x1, y1) = Pp[i], Pp[(i + 1) % len(Pp)]
            ex, ey = x1 - x0, y1 - y0; L2 = ex * ex + ey * ey
            t = np.clip(((ax - x0) * ex + (ly - y0) * ey) / L2, 0, 1)
            best = np.minimum(best, np.hypot(ax - x0 - t * ex, ly - y0 - t * ey))
            cond = ((y0 > ly) != (y1 > ly)) & (ax < (x1 - x0) * (ly - y0) / (y1 - y0 + 1e-12) + x0)
            inside ^= cond
        return np.where(inside, best, -best)
    df, dh = sdf(fw), sdf(hw)
    k = size * cv.S * o
    cf = np.clip(df * k + 0.5, 0, 1); ch = np.clip(dh * k + 0.5, 0, 1)
    body = np.clip((0.028 - np.hypot(lx, np.clip(np.abs(ly + 0.02) - 0.34, 0, None))) * size * cv.S + 0.5, 0, 1)
    ant = np.zeros(ax.shape); club = np.zeros(ax.shape)
    for sgn in (-1, 1):
        t = np.clip((-ly - 0.36) / 0.4, 0, 1)
        d = np.hypot(lx - sgn * (0.03 + 0.2 * t), (-ly - 0.36) - 0.4 * t)
        ant = np.maximum(ant, np.clip((0.008 - d) * size * cv.S + 0.45, 0, 1) * (-ly > 0.34) * (-ly < 0.78))
        club = np.maximum(club, np.clip((0.03 - np.hypot(lx - sgn * 0.23, -ly - 0.78)) * size * cv.S + 0.5, 0, 1))
    r = np.hypot(ax, ly)
    theta = np.arctan2(ly, ax + 0.02)
    return dict(fore=cf, hind=ch, body=np.maximum(body, ant), club=club, r=r, theta=theta, df=df, dh=dh, ax=ax, ly=ly, k=k)


def paint_butterfly(cv, x, y, size, ang, flap, alpha=1.0, omin=0.3, tail=0.0):
    """Translucent membrane wings (sky to lavender), dark veins, blade tips gold, a hard dark outline."""
    m = butterfly_mask(cv, x, y, size, ang, flap, omin, tail)
    wing = np.maximum(m["fore"], m["hind"])
    r = m["r"]
    col = mix(LAV_, SKY_, smooth(0.15, 0.85, r))
    tip = np.clip(m["fore"] * smooth(0.8, 1.1, r) + m["hind"] * smooth(0.95, 1.15, r), 0, 1)
    col = mix(col, GOLD_, tip)
    vein = smooth(0.93, 0.985, np.abs(np.cos(m["theta"] * 6.0))) * smooth(0.12, 0.25, r)
    col = mix(col, VEIN_, vein * 0.8)
    rimd = np.minimum(np.where(m["fore"] > 0, m["df"], 9), np.where(m["hind"] > 0, m["dh"], 9))
    rim = smooth(0.09, 0.04, rimd)
    col = mix(col, WHITE_, rim * 0.55 * (1 - tip))
    # the forewing's leading edge: a white cutting highlight
    lead = m["fore"] * smooth(0.09, 0.02, m["df"]) * (m["ly"] < -0.55 * m["ax"] - 0.15)
    col = mix(col, WHITE_, lead)
    rim = np.maximum(rim, lead)
    a = wing * (0.55 + 0.45 * np.maximum(rim, tip) + 0.25 * vein) * alpha
    cv.over(a, col)
    cv.over(m["body"] * alpha, VEIN_)
    cv.over(m["club"] * alpha, GOLD_)
    return wing * alpha


def butterfly(q):
    """A thin, translucent slash of wing membrane: sky-blue at its leading edge going to lavender, crossed by dark
    veins that divide it into three long cells, its two ends drawn to gold-tipped points, a white leading edge and a
    hard dark outline. It holds and a glint runs down it; then each of its three cells unfolds where it lies into a
    pair of wings - a butterfly opening out of the slash - and the three flutter up and away and burst into gold."""
    W, H = q["W"], q["H"]; v = q["v"]
    rnd = random.Random(900 + v)
    us_ = [0.86, 0.68, 0.5, 0.32, 0.15]
    flies = [dict(u=uu, dx=rnd.uniform(0.0, 0.05), dy=rnd.uniform(0.22, 0.32), ph=rnd.uniform(0, 6.28),
                  tilt=rnd.uniform(-0.35, 0.35), sz=rnd.uniform(0.9, 1.1)) for uu in us_]
    motes = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.6, 1.0)) for _ in range(36)]
    def cl(u):
        return (W * (0.04 + 0.92 * u), H * 0.76 - H * 0.24 * math.sin(math.pi * u) + H * 0.06 * math.sin(2 * math.pi * u))
    pts = curve(cl, 60)
    P, Nn = frame_pts(cl, 60)
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        grow = 0.35 + 0.65 * ease_out(min(1, p / 0.16))
        lo, hi = 0.5 - 0.5 * grow, 0.5 + 0.5 * grow
        def wfun(u):
            w = H * 0.132 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.9) ** 0.8
            return w * (np.clip((u - lo) / 0.12, 0, 1) * np.clip((hi - u) / 0.12, 0, 1)) ** 0.6
        cov, u, ac = stroke(cv, pts, wfun, lo, hi)
        # the butterflies peel off it from tip to base; behind them the blade stays as a fading after-image
        front = 1.0 - (p - 0.25) / 0.5
        rag = 0.2 * (fbm(cv.xx * 0.45, cv.yy * 0.45, 905 + v) - 0.5)
        unf = smooth(front - 0.1, front + 0.04, u + rag)
        cov = cov * (1 - unf) * (1 - 0.35 * smooth(0.22, 0.34, p))
        # iridescence: the membrane's hue slides lavender <-> sky along its length, and a bright shimmer band
        # (lavender into sky, with a pearly core) travels down it
        hue = 0.5 + 0.5 * np.sin(2 * np.pi * (u * 1.6 - p * 2.2) + ac * 1.2)
        col = mix(LAV_, SKY_, np.clip(0.25 + 0.6 * hue - 0.25 * ac, 0, 1))
        sb = -0.2 + 1.4 * ((p * 2.6) % 1.0)
        dsb = (u - sb) / 0.09
        band = np.exp(-dsb ** 2)
        col = mix(col, mix(LAV_, SKY_, smooth(-1.0, 1.0, dsb)), band * 0.7)
        col = mix(col, hexc("f4ecff"), np.exp(-(dsb / 0.4) ** 2) * 0.6)
        # veins: a main vein near the leading edge, cross veins at the cell walls, and three long wing-vein curves
        mv = smooth(0.13, 0.04, np.abs(ac + 0.45))
        cw = 0.0
        cv_ = np.zeros(ac.shape)
        for k, (c0_, amp, fq) in enumerate(((-0.05, 0.22, 1.3), (0.3, 0.2, 1.7), (0.62, 0.14, 2.1))):
            yk = c0_ + amp * np.sin(np.pi * (u * fq + k * 0.37))
            cv_ = np.maximum(cv_, smooth(0.09, 0.035, np.abs(ac - yk)))
        vein = np.clip(mv + cw + cv_ * 0.8, 0, 1)
        col = mix(col, VEIN_, vein * 0.75)
        lead = smooth(-0.6, -0.85, ac)
        col = mix(col, WHITE_, lead)
        col = mix(col, GOLD_, smooth(0.55, 0.68, ac) * smooth(0.86, 0.74, ac) * 0.8)   # a gold hem inside the trailing edge
        col = mix(col, hexc("2a1a6c"), smooth(0.78, 0.9, ac))                        # the dark indigo underside edge
        col = mix(col, hexc("ffd9f2"), band * smooth(0.2, -0.3, ac) * 0.35)   # a rose-pearl flash in the shimmer
        tipg = smooth(0.17, 0.09, u) + smooth(0.83, 0.91, u)
        col = mix(col, GOLD_, np.clip(tipg, 0, 1))
        glint = np.exp(-((u - (-0.1 + 1.25 * (p / 0.3))) / 0.06) ** 2) * (p < 0.34)
        col = mix(col, WHITE_, glint * 0.8)
        a = cov * (0.66 + 0.34 * np.clip(vein + lead + tipg + glint + band, 0, 1))
        cv.over(a, col)
        cv.outline(hexc("1c1048"), 1.0, thresh=0.25, alpha=1.0)
        cv.glow(SKY_, 1.5, 0.35, src=cov)
        if 0.0 < front < 1.0:        # gold dust lifting off the dissolving edge
            for j in range(6):
                uu = float(np.clip(front - 0.05 + 0.025 * j + 0.01 * math.sin(f * 3 + j), 0.02, 0.98))
                px_, py_ = at(P, Nn, uu, H * 0.1 * math.sin(j * 2.3 + f) - H * 0.04 * j % 3)
                sm_ = spark(cv, px_, py_ - H * 0.05 * ((f + j) % 3), 1.6 + 0.6 * (j % 2), 0.4 * j)
                cv.over(sm_, GOLD_ if j % 3 else WHITE_)
        # the butterflies: each opens out of the blade as the peel passes it (tip first), rises, and bursts to gold
        for i, fl in enumerate(flies):
            pb = 0.25 + 0.5 * (1 - fl["u"])
            if p < pb - 0.01: continue
            uc = fl["u"]
            bx, by = cl(uc)
            age = (p - pb) / 0.21
            op = ease_out(clamp((p - pb) / 0.09))
            t_ = tangent(P, uc)
            a_cut = math.atan2(t_[1], t_[0])
            a_up = -math.pi / 2 + fl["tilt"] + 0.2 * math.sin(f * 1.1 + i)
            ang = a_cut + (a_up - a_cut) * op
            tt = clamp(age)
            x = bx + W * fl["dx"] * tt + W * 0.015 * math.sin(tt * 7 + fl["ph"]) * op
            y = by - H * fl["dy"] * ease_out(tt) + H * 0.02 * math.sin(tt * 9 + fl["ph"]) * op
            size = W * 0.06 * (1 - op) + H * 0.17 * fl["sz"] * op
            flap = op * (0.55 + 0.45 * math.cos(f * 2.2 + fl["ph"])) if op > 0.99 else op * 0.9
            alive = 1 - smooth(0.75, 1.0, age)
            if alive > 0.01:
                wing = paint_butterfly(cv, x, y, size, ang, flap, alive, omin=0.06)
                cv.glow(SKY_, 1.0, 0.3 * alive, src=wing)
            dis = clamp((age - 0.7) / 0.5)            # burst into gold dust
            if dis > 0:
                for j, (mx, my, mr) in enumerate(motes[i * 7:(i + 1) * 7]):
                    px_ = x + mx * size * (0.4 + 2.0 * dis); py_ = y + my * size * (0.4 + 1.5 * dis) - dis * H * 0.06
                    sm_ = spark(cv, px_, py_, mr * 2.6 * (1 - dis * 0.5), 0.3 * j) * (1 - smooth(0.7, 1.0, dis))
                    cv.glow(GOLD_, 1.0, 0.5, src=sm_)
                    cv.over(sm_, GOLD_ if j % 3 else WHITE_)
        cv.fade(1 - smooth(0.94, 1.0, p))
        out.append(cv.frame())
    return out


def butterfly_wing(q):
    """A crescent cut whose blade is a butterfly's wings drawn out along the arc: a small dark body at the crown,
    and from it, to either side, a long swept forewing whose leading edge is the cut's sharp outer edge (a white
    hairline), with a lobed hind wing swelling beneath near the body and trailing a swallow tail. Translucent
    lavender to sky, veins drawn as dark lines that run along the wing to its point, gold blade tips at both ends
    and a gold eye on each hind wing. It opens from the body outward, flutters once (the wings fold in and spread
    again), then breaks from the tips inward into gold dust, loosing small butterflies that flutter up and away."""
    W, H = q["W"], q["H"]; v = q["v"]
    OUTL = hexc("1c1048")
    rnd = random.Random(960 + v)
    def cl(u): return (W * (0.04 + 0.92 * u), H * 0.8 - H * 0.5 * math.sin(math.pi * u))
    pts = curve(cl, 64)
    P, Nn = frame_pts(cl, 64)
    cv0 = Canvas(W, H)
    d, u, side = polyline(cv0, pts)
    sd = d * side
    s = np.abs(u - 0.5) / 0.5                     # 0 at the body, 1 at the blade tips
    sg = np.sign(u - 0.5)
    fe = fbm(cv0.xx * 0.25, cv0.yy * 0.25, 70 + v)
    bugs = [(((j % 3) * 0.3 + rnd.uniform(0.15, 0.3)) * (1 if j % 2 else -1), rnd.uniform(-0.5, -1.6), rnd.uniform(0.0, 6.28), rnd.uniform(0.8, 1.15)) for j in range(6)]
    motes = [(rnd.uniform(0.05, 1.0) * rnd.choice((-1, 1)), rnd.uniform(-0.4, 1.0), rnd.uniform(0.5, 1.0)) for _ in range(26)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        # flutter once: the wings fold toward the line and spread again
        # flutter once, as a ripple running out along the blade (no hinge at a body)
        env = math.sin(math.pi * clamp((p - 0.12) / 0.32))
        k = 1 - 0.5 * env * (0.5 + 0.5 * np.sin(2 * np.pi * (s * 1.4 - p * 4.5)))
        up = H * 0.05 * (1 - s ** 1.6) * (0.7 + 0.3 * k)
        lf = H * 0.067 * (1 - s) ** 0.9 * k
        lh = (H * 0.15 * np.exp(-((s - 0.12) / 0.28) ** 2) * (1 + 0.035 * np.sin(s * 46))
              + H * 0.05 * np.exp(-((s - 0.47) / 0.04) ** 2)) * k
        fore = np.clip((lf - sd) * cv.S + 0.5, 0, 1) * np.clip((sd + up) * cv.S + 0.5, 0, 1)
        hind = np.clip((lh - sd) * cv.S + 0.5, 0, 1) * np.clip((sd - lf + 0.5) * cv.S, 0, 1) * (lh > lf)
        # open from the body outward; break from the tips inward
        open_ = 0.12 + 1.0 * ease_out(min(1, (f + 1) / 3.5))
        brk = max(0.0, (p - 0.5) / 0.4)
        front = 1.05 - 1.45 * brk + 0.3 * (fe - 0.5)
        live = smooth(open_, open_ - 0.06, s) * smooth(-0.02, 0.02, front - s)
        fore = fore * live; hind = hind * live
        wing = np.maximum(fore, hind)
        tt = (sd + up) / np.maximum(up + lf, 1e-3)
        lower = np.maximum(lf, lh)
        tb = np.clip((sd + up) / np.maximum(up + lower, 1e-3), 0, 1)     # 0 at the cutting edge, 1 at the trailing edge
        # two-tone: sky blue at the hairline edge to lilac at the trailing edge
        col = mix(SKY_, hexc("b99cff"), smooth(0.05, 0.85, tb))
        # veins fanning out from the crown
        vein = np.zeros(sd.shape)
        for c_ in (0.3, 0.52, 0.72, 0.9):
            tk = 0.08 + (c_ - 0.08) * np.clip(s / 0.45, 0, 1) ** 0.6
            vein = np.maximum(vein, np.clip(1 - np.abs(tb - tk) * (up + lower) * cv.S / 0.9, 0, 1) * smooth(0.0, 0.05, s) * smooth(0.95, 0.75, s))
        vein = vein * wing
        col = mix(col, hexc("3a1f86"), vein * 0.8)
        # a darker violet margin band along the trailing edge, with a row of tiny white dots
        mg = smooth(lower - H * 0.045, lower - H * 0.03, sd) * wing * smooth(0.95, 0.8, s)
        col = mix(col, hexc("4b2a9e"), mg * 0.9)
        per = H * 0.07
        along = s * W * 0.46
        dots = np.clip(1 - np.hypot((along % per) - per / 2, sd - (lower - H * 0.021)) / 0.55, 0, 1) * mg * smooth(0.05, 0.1, s)
        col = mix(col, WHITE_, smooth(0.1, 0.5, dots))
        tip = smooth(0.78, 0.92, s)
        col = mix(col, GOLD_, tip * fore)
        tail = np.clip(1 - np.abs(s - 0.47) / 0.04, 0, 1) * hind
        col = mix(col, GOLD_, tail * smooth(0.6, 1.0, sd / np.maximum(lh, 1e-3)))
        # eye-spots: gold ring, dark centre
        # eye-spots: unequal (1 : 0.7), at different distances out, low toward the trailing edge
        ex = np.where(sg > 0, 0.30, 0.45); erad = np.where(sg > 0, 1.0, 0.7) * H * 0.05
        ey = lower - H * 0.058 * np.where(sg > 0, 1.0, 0.8)
        er = np.hypot((s - ex) * W * 0.46, sd - ey) / erad
        eye = smooth(1.05, 0.9, er) * wing
        col = mix(col, GOLD_, eye * 0.95)
        col = mix(col, hexc("1d3aa8"), smooth(0.62, 0.5, er) * wing)              # a deep blue centre
        col = mix(col, WHITE_, smooth(0.32, 0.15, np.hypot((s - ex) * W * 0.46 + erad * 0.2, sd - ey + erad * 0.2) / erad) * wing)
        # the flutter: a bright highlight band travelling out along the blade
        sb = -0.15 + 1.4 * clamp((p - 0.08) / 0.4)
        hb = np.exp(-((s - sb) / 0.07) ** 2) * (p < 0.52)
        col = mix(col, hexc("f2eeff"), hb * 0.75 * wing)
        a = wing * (0.62 + 0.2 * smooth(0.6, 0.0, tb) + 0.3 * vein + 0.5 * tip + 0.35 * eye + 0.3 * mg + 0.3 * hb)
        cv.over(a, col)
        # the leading edge: a white razor hairline, the brightest line on it
        cv.outline(OUTL, 0.5, thresh=0.3, alpha=0.6)
        # the cutting edge: one continuous bright hairline crescent running out to needle tips
        hw = 0.5 * (1 - s ** 2) + 0.12
        lead = np.clip(1 - np.abs(sd + up) * cv.S / (hw * cv.S + 0.5), 0, 1) * live * (s < 1)
        cv.over(lead, WHITE_)
        cv.glow(WHITE_, 0.8, 0.35, src=lead)
        # the crown: only a small gold glint
        bx, by = at(P, Nn, 0.5, -float(H * 0.05))
        gl_ = (0.6 + 0.4 * math.cos(f * 1.7)) * smooth(0.0, 0.1, open_) * (1 - smooth(0.6, 0.85, brk))
        cv.over(spark(cv, bx, by, H * 0.07 * gl_, 0.0) * gl_, GOLD_)
        cv.glow(SKY_, 1.4, 0.35 * (1 - brk), src=wing)
        # gold dust from the breaking front
        if brk > 0:
            for j, (mu, ma, mr) in enumerate(motes):
                t0 = abs(mu); born = clamp((1.05 - t0) / 1.45)
                age = (brk - born) * 2.5
                if age <= 0 or age > 1: continue
                x, y = at(P, Nn, 0.5 + 0.5 * mu, H * 0.1 * ma)
                y = y - H * 0.25 * age; x = x + W * 0.03 * age * (1 if mu > 0 else -1)
                cv.over(spark(cv, x, y, mr * 3.4 * (1 - 0.5 * age), 0.3 * j) * (1 - age), GOLD_ if j % 3 else WHITE_)
            for j, (bu, bv, bp_, bs) in enumerate(bugs):
                born = clamp((1.05 - abs(bu)) / 1.45)
                age = (brk - born) * 1.6
                if age <= 0 or age > 1: continue
                x0, y0 = at(P, Nn, 0.5 + 0.5 * bu, H * 0.08)
                x = x0 + W * (0.06 + 0.1 * abs(bu)) * age * (1 if bu > 0 else -1) + 2.5 * math.sin(age * 9 + bp_)
                y = y0 + H * 0.45 * bv * age
                fl = 0.5 + 0.5 * math.cos(age * 18 + bp_)
                paint_butterfly(cv, x, y, H * 0.11 * bs, -math.pi / 2 + 0.3 * math.sin(age * 5 + bp_), fl, 1 - smooth(0.6, 1.0, age))
        cv.fade(1 - smooth(0.88, 1.0, p))
        out.append(cv.frame())
    return out


def butterfly_glitter(q):
    """A fleck of gold glitter shaken from the wings: a four-pointed glint that twinkles twice and winks out."""
    W, H = q["W"], q["H"]; v = q["v"]
    def fn(cv, f, p):
        tw = 0.45 + 0.55 * abs(math.cos(f * 1.3 + v))
        g = 1 - smooth(0.6, 1.0, p)
        cv.over(spark(cv, W / 2, H / 2, W * 0.46 * tw, 0.2 * f) * g, GOLD_)
        cv.over(disc(cv, W / 2, H / 2, W * 0.09) * g, WHITE_)
        cv.glow(GOLD_, 0.8, 0.4 * g)
    return _frames(q, fn)


# ================================================================ S9 극광검 Aurora
def aurora(q):
    """A long, low aurora curtain. Its hem is the cut itself - a razor white-green line with an ink edge beneath -
    folded twice into S-ripples where the curtain twists, each fold lit by a brighter rim. Its top is a sharp
    slanted blade edge with a thin bright rim, rippled, tapering to points at both ends. Inside, irregular rays -
    hairline to broad, dim to bright, with three white-green flare rays - that sway across frames: green at the
    hem, teal above, only the top fringe violet. It unfurls from hilt to point; then ray by ray the curtain peels
    upward: each ray lifts off the cut and thins into a vertical ribbon as it rises, and is gone."""
    W, H = q["W"], q["H"]; v = q["v"]
    CORE, GREEN, TEAL, VIOL, RIMV, OUT, NIGHT = (hexc("e6fff0"), hexc("14e05a"), hexc("08b4a8"), hexc("9a5cff"),
                                                hexc("e8fff4"), hexc("061820"), hexc("0a1638"))
    rnd = random.Random(1000 + v)
    x0, x1 = W * 0.02, W * 0.98
    NRAY = 26
    xs_ = sorted(rnd.uniform(x0 + 2, x1 - 2) for _ in range(NRAY))
    flares = set(rnd.sample(range(3, NRAY - 3), 3))
    rays_ = [dict(x=x, w=(rnd.uniform(1.4, 2.2) if k in flares else rnd.uniform(0.5, 2.4)),
                  b=(1.6 if k in flares else rnd.uniform(0.4, 1.1)), dl=0.2 * (x - x0) / (x1 - x0) + rnd.uniform(0.0, 0.07), ph=rnd.uniform(0, 6.28))
             for k, x in enumerate(xs_)]
    streaks = sorted(flares) + rnd.sample([k for k in range(4, NRAY - 4) if k not in flares], 2)
    slen = [0.36, 0.22, 0.3, 0.17, 0.27]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        xx, yy = cv.xx, cv.yy
        qx = np.clip((xx - x0) / (x1 - x0), 0, 1)
        inside_x = (xx > x0) & (xx < x1)
        unf = ease_out(min(1, p / 0.24))
        ph = p * 2.4
        # the cutting edge: a deep crescent arc, its right end swept higher, pointed at both ends
        hem = H * 0.5 + H * 0.36 * np.sin(np.pi * qx) ** 0.9 - H * 0.2 * qx ** 1.3 + H * 0.006 * np.sin(2 * np.pi * (qx * 1.5 - ph * 0.45) + v)
        hem0 = hem.copy()
        tw = 0.72 + 0.008 * math.sin(ph * 2)
        twist = np.exp(-((qx - tw) / 0.028) ** 2)                      # the ribbon turns over here
        foldl = twist
        litb = 0.55 * np.exp(-((qx - 0.38) / 0.045) ** 2)
        shdb = 0.45 * np.exp(-((qx - 0.44) / 0.04) ** 2)
        # the top: a long, flat, rippled blade edge pointed at both ends
        h = H * 0.25 * crescent_w(qx, 0.5, 0.6) * (1 - 0.25 * twist)
        h = h * (1 + 0.02 * np.sin(2 * np.pi * (qx * 1.6 - p * 0.8))) * (0.3 + 0.7 * unf)
        front = 0.3 + 0.75 * unf
        h = h * np.clip((front - qx) / 0.2, 0, 1) ** 0.9
        drawn = smooth(0.0, 0.02, front - qx)
        sway = 0.45 * math.sin(p * 5.0 + v)
        vv0 = np.clip((hem - yy) / np.maximum(h, 1e-3), 0, 1.5)
        xsw = xx + vv0 * 5.0 * sway                  # the rays lean more the higher they go
        # each pixel belongs to its nearest ray (for the peel)
        dist = np.stack([np.abs(xsw - r["x"]) for r in rays_])
        near = np.argmin(dist, axis=0)
        lifts = np.array([smooth(0.56 + r["dl"], 0.84 + r["dl"], p) for r in rays_])
        wts = np.exp(-(dist / 4.0) ** 2) + 1e-6
        lift = (wts * lifts[:, None, None]).sum(0) / wts.sum(0)          # smoothed across neighbours: no hard steps
        hemy = hem - lift * H * 0.45
        top = hem0 - h - lift * H * 0.12
        hh = np.maximum(hemy - top, 0)
        vv = (hemy - yy) / np.maximum(hh, 1e-3)
        # the rays: irregular widths and brightness, three flares; each thins into a ribbon as it lifts
        ray = np.zeros(xx.shape); flare = np.zeros(xx.shape)
        for k, r in enumerate(rays_):
            lk = lifts[k]
            wk = r["w"] * (1 - 0.65 * lk * np.clip(vv, 0, 1)) * (1 - 0.3 * lk)
            bk = r["b"] * (0.85 + 0.15 * math.sin(f * 1.3 + r["ph"]))
            prof = np.exp(-((xsw - r["x"]) / np.maximum(wk, 0.2)) ** 2) * bk * (near == k)
            ray = np.maximum(ray, prof)
            if k in flares: flare = np.maximum(flare, prof / 1.6)
        ripple = 0.88 + 0.12 * np.sin(vv * 9 - p * 14 + xsw * 0.2)
        inn = np.clip((yy - top) * cv.S + 0.5, 0, 1) * np.clip((hemy - yy) * cv.S + 0.5, 0, 1) * inside_x * smooth(0.2, 2.0, hh)
        base = 0.46 * (1 - smooth(0.0, 0.15, lift))           # the curtain between the rays goes first
        a = inn * (base * (1 - 0.35 * smooth(0.2, 1.0, vv)) + 0.85 * np.clip(ray, 0, 1.4) * ripple * (1 - 0.35 * smooth(0.1, 1.0, vv))) * drawn
        a = a * (1 - smooth(0.55, 1.0, lift)) * (1 - smooth(0.0, 0.5, lift) * smooth(0.5, 0.0, vv)) * (1 - smooth(0.0, 0.4, lift) * smooth(0.55, 1.0, vv))
        a = np.clip(a, 0, 1)
        col = mix(GREEN, TEAL, smooth(0.25, 0.7, vv))
        col = mix(col, VIOL, smooth(0.8, 0.97, vv) * 0.85)
        col = mix(col, CORE, smooth(0.08, 0.0, vv) * 0.6)
        col = mix(col, CORE, flare * smooth(0.85, 0.1, vv) * 0.75)
        # the ribbon twist: a bright diagonal turn-over band, and past it the ribbon's darker teal back
        dg = (qx - tw) * W * 0.96 + (vv - 0.5) * hh * 0.9
        col = mix(col, hexc("0a8f86"), smooth(0.0, 4.0, dg) * smooth(26.0, 14.0, dg) * 0.45)
        col = mix(col, CORE, np.exp(-(dg / 1.6) ** 2) * 0.75)
        col = mix(col, CORE, litb * smooth(1.0, 0.0, vv) * 0.55)        # soft gradient ridges, not seams
        col = mix(col, hexc("0a6a5a"), shdb * smooth(1.0, 0.2, vv) * 0.6)
        cv.over(a * (1 + 0.35 * litb * (1 - lift)), col)
        # tall thin ray streaks rising past the fringe at uneven heights, feathered, fading upward
        for j, k in enumerate(streaks):
            r = rays_[k]; lk = lifts[k]
            L_ = H * slen[j] * (0.85 + 0.15 * math.sin(f * 0.9 + r["ph"])) * (1 - smooth(0.0, 0.5, lk)) * unf
            if L_ < 0.5: continue
            up = top - yy
            xc = r["x"] - 5.0 * sway - 3.0 * sway * up / max(L_, 1e-3)
            fall = np.clip(1 - up / L_, 0, 1) ** 1.6
            wsp = (0.75 + 0.35 * (k in flares)) * (0.5 + 0.5 * fall)
            spk = np.exp(-((xx - xc) / wsp) ** 2) * smooth(-2.5, 0.5, up) * (up < L_) * fall * drawn
            cv.over(spk, mix(mix(TEAL, VIOL, smooth(0.0, 0.7, up / L_)), CORE, 0.35 * (k in flares)))
        live = (1 - smooth(0.0, 0.15, lift))
        rimm = np.clip(1 - np.abs(yy - top - 0.3) * cv.S / 0.9, 0, 1) * inside_x * (hh > 0.3) * drawn * live
        cv.over(rimm * 0.9, RIMV)
        hw_ = (0.12 + 0.95 * np.sin(np.pi * qx) ** 0.7) * (1 + 0.5 * foldl)
        hemline = np.clip(1 - np.abs(yy - hemy + 0.3) * cv.S / (hw_ * cv.S * 0.55 + 0.5), 0, 1) * inside_x * drawn * live
        cv.over(hemline, CORE)
        under = np.clip(1 - np.abs(yy - hemy - 0.7) * cv.S / 0.9, 0, 1) * inside_x * drawn * live * (1 - 0.85 * foldl)
        cv.under(under * 0.9, OUT)
        cv.glow(GREEN, 1.4, 0.55, src=hemline)
        cv.under(np.clip(blur(cv.a, 1.5 * cv.S) * 1.2, 0, 1) * 0.3, NIGHT)
        cv.fade(1 - smooth(0.92, 1.0, p))
        out.append(cv.frame())
    return out


def aurora_ray(q):
    """A needle of aurora light shed upward (flies head first): violet at its point, teal, green at its tail, with a
    white core; it burns away from the tail forward and the violet point is the last to go."""
    W, H = q["W"], q["H"]; v = q["v"]
    CORE, GREEN, TEAL, VIOL, NIGHT = hexc("f0fff2"), hexc("2ef07a"), hexc("12c2b4"), hexc("8a4dff"), hexc("0a1638")
    def fn(cv, f, p):
        lo = smooth(0.15, 0.95, p) * 0.85
        m, u, ac = stroke(cv, [(W * 0.04, H / 2), (W * 0.96, H / 2)], lambda u: H * 0.28 * taper(u, 0.72, 0.74, 1.2, 1.25), lo, 1.0)
        m = m * smooth(lo, lo + 0.12, u)
        col = mix(GREEN, TEAL, smooth(0.3, 0.6, u)); col = mix(col, VIOL, smooth(0.6, 0.85, u))
        col = mix(col, CORE, smooth(0.5, 0.0, np.abs(ac)) * 0.8 * smooth(0.95, 0.7, u))
        cv.over(m, col)
        cv.glow(GREEN, 1.0, 0.45)
        cv.under(np.clip(blur(cv.a, 1.0 * cv.S) * 1.5, 0, 1) * 0.3, NIGHT)
        cv.fade(1 - smooth(0.75, 1.0, p))
    return _frames(q, fn)


def aurora_star(q):
    """A star glimpsed through the curtain: a four-pointed white-green glint with a violet cross-glint, twinkling
    twice before it fades."""
    W, H = q["W"], q["H"]; v = q["v"]
    CORE, GREEN, VIOL, NIGHT = hexc("f0fff2"), hexc("7dffb0"), hexc("a77bff"), hexc("0a1638")
    def fn(cv, f, p):
        tw = 0.55 + 0.45 * abs(math.sin(f * 1.4 + v))
        g = smooth(0.0, 0.15, p + 0.05) * (1 - smooth(0.7, 1.0, p))
        cv.over(spark(cv, W / 2, H / 2, W * 0.34 * tw, math.radians(45)) * g * 0.85, VIOL)
        cv.over(spark(cv, W / 2, H / 2, W * 0.5 * tw, 0.0) * g, GREEN)
        cv.over(disc(cv, W / 2, H / 2, W * 0.1 * tw) * g, CORE)
        cv.under(np.clip(blur(cv.a, 0.8 * cv.S) * 1.5, 0, 1) * 0.35, NIGHT)
    return _frames(q, fn)


# ================================================================ S10 유리장미검 Glass Rose
def glassrose(q):
    """A crystal saber of stained glass: its outline cut in straight facets - a long needle at the hilt end, a
    faceted convex cutting edge, a clipped saber point. It is made of only a few large panes, each its own value
    (light crimson, rose, deep garnet, crimson) and lit from above, set in heavy gold leading; at its widest a rose
    medallion. A white ray of light streaks through it and the rose flares. Then it breaks along its leading: the
    panes come away whole, hilt end first, each splitting once and tumbling flat as it falls, glinting, gone."""
    W, H = q["W"], q["H"]; v = q["v"]
    GOLD, GOLDL, GOLDD, WHITE, OUT = hexc("e8b13c"), hexc("fff0b0"), hexc("8a5a10"), hexc("ffffff"), hexc("240106")
    LIGHT, ROSE, CRIM, GARN, DEEP = hexc("e0304e"), hexc("f06a86"), hexc("a80c28"), hexc("5e051c"), hexc("3a010c")
    rnd = random.Random(1100 + v)
    def cl(u):
        return (W * (0.03 + 0.93 * u), H * 0.66 - H * 0.42 * math.sin(math.pi * u * 0.9) + H * 0.05 * u)
    P, Nn = frame_pts(cl, 80)
    us = [0.0, 0.2, 0.4, 0.55, 0.7, 0.84, 0.93, 1.0]
    hw = [0.0, 0.42, 0.78, 1.0, 0.92, 0.62, 0.4, 0.0]
    HW = H * 0.2
    T = [tuple(at(P, Nn, uu, -HW * w * (1.0 if i != 6 else 0.55))) for i, (uu, w) in enumerate(zip(us, hw))]   # cutting edge (top)
    B = [tuple(at(P, Nn, uu, HW * w * 0.8)) for uu, w in zip(us, hw)]                                        # back (bottom)
    T[-1] = B[-1] = tuple(at(P, Nn, 1.0, HW * 0.1))
    mid = lambda a, b, t=0.5: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    m1a, m3a = mid(T[1], B[1], 0.34), mid(T[3], B[3], 0.2)
    panes = [
        dict(pts=[T[0], T[1], B[1]], col=GARN),
        dict(pts=[T[1], T[2], T[3], m3a, m1a], col=LIGHT),          # one long sliver along the cutting edge
        dict(pts=[m1a, m3a, B[2]], col=CRIM),
        dict(pts=[m1a, B[2], B[1]], col=DEEP),
        dict(pts=[m3a, B[3], B[2]], col=ROSE),
        dict(pts=[T[3], T[4], B[4], B[3]], col=GARN),                 # (the rose window sits here)
        dict(pts=[T[4], T[5], B[4]], col=LIGHT),
        dict(pts=[T[5], B[5], B[4]], col=DEEP),
        dict(pts=[T[5], T[6], T[7], B[5]], col=CRIM),
    ]
    for i, pn in enumerate(panes):
        pn["u"] = sum(at_u for at_u in [us[min(i, len(us) - 1)]]) if False else (i + 0.5) / len(panes)
        c = (sum(x for x, _ in pn["pts"]) / len(pn["pts"]), sum(y for _, y in pn["pts"]) / len(pn["pts"]))
        pn["c"] = c
        # its two shards (split once through its centroid, from its first vertex)
        ps = pn["pts"]
        if len(ps) == 3: halves = [[ps[0], ps[1], mid(ps[1], ps[2])], [ps[0], mid(ps[1], ps[2]), ps[2]]]
        else: k_ = len(ps) // 2; halves = [ps[:k_ + 1], [ps[0]] + ps[k_:]]
        pn["shards"] = []
        for hp in halves:
            hc = (sum(x for x, _ in hp) / len(hp), sum(y for _, y in hp) / len(hp))
            pn["shards"].append(dict(pts=hp, c=hc, vx=rnd.uniform(-0.2, 1.0) * W * 0.05, vy=rnd.uniform(-0.9, -0.2) * H * 0.3,
                                     w=rnd.uniform(-2.2, 2.2), tw=rnd.uniform(4, 8), ph=rnd.uniform(0, 3)))
    rc = at(P, Nn, 0.62, HW * 0.12); RR = HW * 1.18
    medal = [(rc[0] + RR * math.cos(2 * math.pi * k / 20), rc[1] + RR * math.sin(2 * math.pi * k / 20)) for k in range(20)]
    out = []
    for f in range(q["N"]):
        p = f / (q["N"] - 1)
        cv = Canvas(W, H)
        reveal = 1.05
        shat = max(0.0, (p - 0.5) / 0.5)
        acc_rgb = np.zeros(cv.rgb.shape); acc_a = np.zeros(cv.a.shape)
        def put(m, col):
            nonlocal acc_rgb, acc_a
            m = np.clip(m, 0, 1); na = m + acc_a * (1 - m)
            w = np.where(na > 1e-6, m / np.maximum(na, 1e-6), 0)[..., None]
            col = np.broadcast_to(np.asarray(col, float), acc_rgb.shape)
            acc_rgb = acc_rgb * (1 - w) + col * w; acc_a = na
        def pane_fill(pts, col, al, lit=0.0):
            # lit from above: lighter toward the pane's top, deeper at its foot
            # an inner glow: light at the pane's heart, dark at its rim (and lit a little from above)
            pm = polygon(cv, inset(pts, 1.0))
            g = blur(pm, 2.6 * cv.S) * pm
            g = g / (g.max() + 1e-6)
            ys = [y for _, y in pts]; y0, y1 = min(ys), max(ys)
            c = mix(mix(col, GARN, 0.78), mix(col, hexc("ff4f74"), 0.45 + lit), smooth(0.3, 1.0, g) * (1 - 0.25 * smooth(y0, y1 + 0.01, cv.yy)))
            put(pm * al, c)
        for i, pn in enumerate(panes):
            if pn["u"] > reveal: continue
            if shat == 0:
                put(polygon(cv, pn["pts"]), GOLD)
                pane_fill(pn["pts"], pn["col"], 1.0)
            else:
                for j, sh in enumerate(pn["shards"]):
                    t = max(0.0, shat * 1.3 - pn["u"] * 0.3)
                    if t <= 0:
                        put(polygon(cv, sh["pts"]), GOLD); pane_fill(sh["pts"], pn["col"], 1.0); continue
                    dx = sh["vx"] * t; dy = sh["vy"] * t + H * 0.75 * t * t
                    tumble = math.cos(sh["tw"] * t + sh["ph"] * 0)
                    pts = tf(sh["pts"], sh["c"], dx, dy, sh["w"] * t, 0.15 + 0.85 * abs(tumble), 1 - 0.3 * t)
                    al = 1 - smooth(0.55, 0.95, t)
                    if al <= 0.01: continue
                    put(polygon(cv, pts) * al, GOLDL if tumble < -0.85 else GOLD)
                    pane_fill(pts, pn["col"], al, lit=0.45 if abs(tumble) > 0.96 else 0.0)
        # light: an inner glow behind the rose, and thin white rays crossing the panes
        if shat < 0.4:
            la = (1 - smooth(0.0, 0.4, shat)) * acc_a
            rr_ = np.hypot(cv.xx - rc[0], cv.yy - rc[1])
            put(np.exp(-(rr_ / (RR * 1.9)) ** 2) * 0.55 * la, hexc("ff8fa6"))
            for k, (off, wd) in enumerate(((-W * 0.24, 0.45), (-W * 0.2, 0.25), (W * 0.1, 0.35), (W * 0.31, 0.3))):
                s_ = (cv.xx - W * 0.5 - off) + (cv.yy - H * 0.5) * 0.6
                put(np.clip((wd - np.abs(s_)) * cv.S + 0.5, 0, 1) * 0.5 * la, WHITE)
        # the rose window: a round of eight petals in gold leading
        if shat < 0.14:
            ma = 1 - smooth(0.0, 0.14, shat)
            put(disc(cv, rc[0], rc[1], RR + 0.6) * ma, GOLDD)
            put(disc(cv, rc[0], rc[1], RR) * ma, GOLD)
            put(ring(cv, rc[0], rc[1], RR - 0.45, 0.22) * ma, GOLDL)
            rr_ = np.hypot(cv.xx - rc[0], cv.yy - rc[1])
            put(disc(cv, rc[0], rc[1], RR - 1.1) * ma, mix(mix(GARN, DEEP, 0.3), hexc("ff8fa6"), np.exp(-(rr_ / (RR * 0.55)) ** 2) * 0.55))
            for k in range(8):
                a0 = 2 * math.pi * k / 8 - math.pi / 2
                px, py = rc[0] + RR * 0.52 * math.cos(a0), rc[1] + RR * 0.52 * math.sin(a0)
                put(ellipse(cv, px, py, RR * 0.36, RR * 0.2, a0) * ma, GOLD)
                put(ellipse(cv, px, py, RR * 0.36 - 0.6, RR * 0.2 - 0.55, a0) * ma, mix(LIGHT, CRIM, 0.45) if k % 2 == 0 else mix(CRIM, GARN, 0.3))   # one value step down: panes and glints lead
            put(disc(cv, rc[0], rc[1], RR * 0.22) * ma, GOLD)
            put(disc(cv, rc[0], rc[1], RR * 0.14) * ma, mix(ROSE, WHITE, 0.5))
        cv.over(acc_a, acc_rgb)
        body = cv.a.copy()
        # the white ray streaking through it (and a little beyond, as light does)
        if p < 0.52:
            ray_x = W * (-0.1 + 1.25 * smooth(0.06, 0.46, p))
            s_ = (cv.xx - ray_x) + (cv.yy - H * 0.5) * 0.55
            beam = np.exp(-(s_ / 4.5) ** 2) + 0.6 * np.exp(-((s_ + 9) / 1.6) ** 2)
            core = np.clip((0.9 - np.abs(s_)) * cv.S * 0.6, 0, 1)
            ra = 1 - smooth(0.4, 0.52, p)
            cv.over(np.clip(beam, 0, 1) * body * 0.8 * ra, hexc("ffe6ea"))
            cv.over(core * body * ra, WHITE)
        # the cutting edge: a gold-white line along the top while whole
        if shat == 0:
            edge, _, _ = stroke(cv, T[:7], lambda uu: 0.45 * taper(uu, 0.15, 0.8), 0, 1)
            cv.over(edge * smooth(reveal * W, reveal * W - 4, cv.xx), GOLDL)
        # two white specular glints across the band
        if shat < 0.2:
            ga = 1 - smooth(0.0, 0.2, shat)
            for gu_, gl_ in ((0.3, 1.0), (0.8, 0.7)):
                gc = at(P, Nn, gu_, -HW * 0.3)
                gm, _, _ = stroke(cv, [(gc[0] - HW * 0.5, gc[1] + HW * 0.9), (gc[0] + HW * 0.5, gc[1] - HW * 0.9)],
                                  lambda uu: 0.55 * gl_ * taper(uu, 0.3, 0.7) + 0.05)
                cv.over(gm * body * 0.9 * ga, WHITE)
                cv.over(spark(cv, gc[0] + HW * 0.12, gc[1] - HW * 0.25, HW * 0.45 * gl_, 0.2) * body * ga, WHITE)
        cv.outline(OUT, 0.7, thresh=0.3, alpha=0.95)
        cv.glow(hexc("ff3a52"), 1.8, 0.3 * (1 - shat))
        gle = smooth(0.14, 0.3, p) * (1 - smooth(0.42, 0.55, p))
        if gle > 0.01:
            cv.over(spark(cv, rc[0], rc[1], H * 0.42 * gle, math.radians(12)) * gle, WHITE)
            cv.over(spark(cv, rc[0], rc[1], H * 0.2 * gle, math.radians(57)) * gle * 0.7, GOLDL)
        cv.fade(1 - smooth(0.92, 1.0, p))
        out.append(cv.frame())
    return out


def glassrose_shard(q):
    """A splinter of the rose's stained glass: a translucent crimson facet in gold leading, tumbling as it falls (it
    narrows edge-on and widens again), flashing white each time it faces the eye; it dims and goes."""
    W, H = q["W"], q["H"]; v = q["v"]
    GOLD, GOLDL, WHITE, OUT = hexc("e8b13c"), hexc("fff0b0"), hexc("ffffff"), hexc("240106")
    REDS = [hexc("c4153a"), hexc("a80c28"), hexc("6e0620")]
    shapes = [[(0.12, 0.2), (0.88, 0.42), (0.3, 0.9)], [(0.2, 0.12), (0.85, 0.3), (0.72, 0.86), (0.14, 0.62)]]
    def fn(cv, f, p):
        turn = math.cos(f * 1.1 + v)
        k = 0.2 + 0.8 * abs(turn)
        pts = [(W / 2 + (x - 0.5) * W * k, H * y) for x, y in shapes[v % 2]]
        outer, inner = polygon(cv, pts), polygon(cv, inset(pts, 0.6))
        cv.over(inner * 0.92, mix(REDS[v % 3], hexc("ff4f74"), 0.25 * (turn > 0)))     # translucent crimson, not over the gold
        cv.over(np.clip(outer - inner, 0, 1), GOLD)
        if abs(turn) > 0.92:
            c = (sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts))
            cv.over(polygon(cv, inset(pts, 1.2)) * 0.4, hexc("ff6f8e")); cv.over(spark(cv, c[0], c[1], W * 0.45, 0.3), WHITE)
        cv.outline(OUT, 0.5, alpha=0.9)
        cv.fade(1 - smooth(0.65, 1.0, p))
    return _frames(q, fn)


def glassrose_petal(q):
    """A rose petal of glass drifting down: a pointed cupped petal of translucent rose-crimson in a gold rim, lighter
    at its lip; it turns (its width breathes), catches a glint, and fades."""
    W, H = q["W"], q["H"]; v = q["v"]
    GOLD, ROSE, CRIM, WHITE, OUT = hexc("e8b13c"), hexc("e0304e"), hexc("8e0a24"), hexc("ffffff"), hexc("240106")
    def fn(cv, f, p):
        curl = 0.6 + 0.4 * math.cos(f * 0.8 + v * 1.3)
        cx = W / 2
        def edge(t): return W * 0.4 * curl * math.sin(math.pi * min(1, t * 0.9 + 0.05)) ** 0.8 * (1 - 0.15 * t)
        ts = np.linspace(0, 1, 16)
        left = [(cx - edge(t), H * (0.9 - 0.78 * t)) for t in ts]
        right = [(cx + edge(t), H * (0.9 - 0.78 * t)) for t in ts][::-1]
        pts = [(cx, H * 0.95)] + left + [(cx, H * 0.06)] + right
        m = polygon(cv, pts); inner = polygon(cv, inset(pts, 0.6))
        t = clamp((H * 0.95 - cv.yy) / (H * 0.9))
        col = mix(CRIM, ROSE, smooth(0.3, 0.9, t))
        cv.over(inner * 0.9, col)
        cv.over(np.clip(m - inner, 0, 1), GOLD)
        cv.over(stroke(cv, [(cx, H * 0.85), (cx, H * 0.25)], lambda u: 0.25 * taper(u, 0.2, 0.6))[0] * 0.6 * m, GOLD)
        if curl > 0.95: cv.over(spark(cv, cx + 1, H * 0.35, W * 0.35, 0.4), WHITE)
        cv.outline(OUT, 0.5, alpha=0.9)
        cv.fade(1 - smooth(0.7, 1.0, p))
    return _frames(q, fn)


# ---------------------------------------------------------------- the table
register("whale", whale, 160, 52, N, V=1, face="along", life=1.4, length=4.6, material="blend",
         beh={"b": "ground", "speed": 9, "range": 11},
         en="Sky Whale", ko="천경검", kind="greatsword", tint=(0.25, 0.75, 0.85), icon=("#c6fffa", "#1690b4", "#081a46"),
         tier="S", module="qi_s2")
piece("whale", "crest", whale_spray, 24, 12, N=6, V=2, face="dir", gravity=4.0, drag=1.4, count=4, speed=(1.4, 2.4),
      size=(0.3, 0.45), life=(0.45, 0.7), at="along", dir="up", spread=0.25, delay=2, stagger=6)
piece("whale", "fluke", whale_spray, 24, 12, N=6, V=2, face="dir", gravity=4.0, drag=1.2, count=4, speed=(2.0, 3.2),
      size=(0.34, 0.5), life=(0.5, 0.8), at="tip", dir="up", spread=0.4, delay=5, stagger=6)
piece("whale", "bubble", whale_bubble, 16, 16, N=8, V=2, face="xyz", gravity=-0.6, drag=2.5, count=3, speed=(0.3, 0.7),
      size=(0.2, 0.3), life=(1.0, 1.4), at="along", dir="up", spread=0.3, delay=12, stagger=4)

register("ink", ink, 160, 40, N, V=1, face="along", life=1.3, length=4.6, material="blend",
         beh={"b": "stay", "pair": "ink_seal"},
         en="Ink Wash", ko="수묵검", kind="sword", tint=(0.22, 0.22, 0.26), icon=("#f3ecdc", "#3a3a44", "#0b0a0d"),
         tier="S", module="qi_s2")
piece("ink", "splat", ink_splat, 24, 12, N=6, V=2, face="dir", gravity=6.0, drag=1.0, count=4, speed=(2.5, 4.5),
      size=(0.2, 0.32), life=(0.45, 0.7), at="tip", dir="fwd", spread=0.6, delay=4, stagger=3)
piece("ink", "drip", ink_drip, 24, 12, N=6, V=2, face="dir", gravity=5.0, drag=1.0, count=3, speed=(0.4, 1.0),
      size=(0.18, 0.28), life=(0.6, 0.9), at="trail", dir="down", spread=0.3, delay=5, stagger=5)

register("ink_seal", ink_seal, 160, 56, N, V=1, face="along", life=1.2, length=4.2, material="blend", own_flip=True,
         beh={"b": "multi", "every": [3], "layout": [[1.2, 0.05, 0.95, 14, 4]]},
         en="Ink Wash Seal", ko="수묵검 낙관", kind="sword", tint=(0.85, 0.15, 0.12), icon=("#fbeede", "#d8261e", "#6a0a0a"),
         tier="S", module="qi_s2")

register("butterfly", butterfly, 128, 56, N, V=1, face="along", life=1.2, length=3.0, material="blend",
         beh={"b": "stay", "pair": "butterfly_wing"},
         en="Spirit Butterfly", ko="호접검", kind="dagger", tint=(0.66, 0.72, 1.0), icon=("#ffcf4a", "#a98cff", "#241450"),
         tier="S", module="qi_s2")
piece("butterfly", "glitter", butterfly_glitter, 10, 10, N=6, V=2, face="xyz", gravity=0.8, drag=2.5, count=6,
      speed=(0.5, 1.4), size=(0.08, 0.13), life=(0.5, 0.8), at="along", dir="out", spread=0.9, delay=7, stagger=3)

register("butterfly_wing", butterfly_wing, 160, 56, N, V=1, face="along", life=1.3, length=4.0, material="blend",
         beh={"b": "multi", "layout": [[-1.2, 0.0, 0.9, -12, 3]]},
         en="Spirit Butterfly Wing", ko="호접검 나비", kind="dagger", tint=(0.66, 0.72, 1.0), icon=("#ffcf4a", "#8fd2ff", "#241450"),
         tier="S", module="qi_s2")

register("aurora", aurora, 160, 72, N, V=1, face="along", life=1.3, length=4.4, material="blend",
         beh={"b": "stay"},
         en="Aurora", ko="극광검", kind="longsword", tint=(0.35, 1.0, 0.7), icon=("#f0fff2", "#12c2b4", "#8a4dff"),
         tier="S", module="qi_s2")
piece("aurora", "ray", aurora_ray, 32, 8, N=8, V=2, face="dir", gravity=-1.0, drag=1.5, count=4, speed=(1.8, 3.0),
      size=(0.5, 0.8), life=(0.5, 0.8), at="along", dir="up", spread=0.15, delay=5, stagger=6)
piece("aurora", "star", aurora_star, 12, 12, N=8, V=2, face="xyz", gravity=0.0, drag=3.0, count=3, speed=(0.3, 0.8),
      size=(0.16, 0.26), life=(0.7, 1.1), at="along", dir="up", spread=0.8, delay=3, stagger=5)

register("glassrose", glassrose, 160, 48, N, V=1, face="along", life=1.1, length=4.2, material="blend",
         beh={"b": "stay"},
         en="Glass Rose", ko="유리장미검", kind="saber", tint=(0.85, 0.12, 0.2), icon=("#fff0b0", "#b8102c", "#240106"),
         tier="S", module="qi_s2")
piece("glassrose", "shard", glassrose_shard, 16, 16, N=8, V=2, face="xyz", gravity=7.0, drag=1.0, spin=240, count=8,
      speed=(1.2, 2.6), size=(0.18, 0.3), life=(0.6, 0.9), at="along", dir="out", spread=0.8, delay=11, stagger=4)
piece("glassrose", "petal", glassrose_petal, 16, 16, N=8, V=2, face="xyz", gravity=1.2, drag=2.5, spin=70, count=4,
      speed=(0.5, 1.2), size=(0.22, 0.32), life=(1.0, 1.4), at="centre", dir="out", spread=0.9, delay=9, stagger=2)
