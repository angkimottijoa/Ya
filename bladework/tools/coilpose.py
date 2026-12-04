"""The wielder's body for Coiling Tide (azure.coil): solved so that the spear's point really is where the water is being
laid down. While the coil is drawn the wielder rides at the middle of its rings (coil.js carries them there), and
the point has to be at coil3d.point(head(t), t) - out on the ring, wheeling round them at the ring's slant. Each key is
solved from the one before (small steps, so the body flows): the whole body turns and tumbles with the point, the
waist twists, the arm reaches, the wrist sets the shaft pointing out along the reach."""
import math
import numpy as np
import coil3d
from rig import fk, point

TIP, BUTT = (-6, 13, -28), (-6, 13, 8)          # (on the held spear, rightItem space: its point, and the shaft behind the hand)
SHOULDER = ("rightArm", (-5, 22, 0))
KEYS = 0.0125                                    # (a key every so often: the point wheels round fast)
# what is solved: root tumble (x), root turn (y), waist lean, waist twist, arm (x, y, z), forearm, wrist (x)
LO = np.array([-75.0, -1e9, -25, -70, -200, -60, -40, -110, -60])
HI = np.array([75.0, 1e9, 35, 70, 70, 60, 140, 0, 90])
SCALE = np.array([1.0, 0.6, 1.4, 1.0, 0.7, 1.2, 0.8, 1.0, 1.0])     # (how readily each moves, for smoothness)


def _pose(P, base, v):
    return P(base, root=[v[0], v[1], 0], w=[v[2], v[3], 0], ra=[v[4], v[5], v[6]], rf=v[7], it=[v[8], 0, 0], grip=False)


def _tip(to_rig, p):
    m = fk(to_rig(p))
    return point(m, "rightItem", TIP), point(m, "rightItem", BUTT), point(m, *SHOULDER)


def target(t):
    """Where the point must be at t, in pixels from the wielder's feet (rig space: x right, y up, -z forward)."""
    st = coil3d.SD["main"]; h = coil3d.head(t)
    c = coil3d.rider(t); q = coil3d.point(max(h, 0.0), t, st)
    return (q - c + np.array([0.0, 1.0, 0.0])) * 16


def solve(P, to_rig, base, v0, goal, prev):
    def cost(v):
        tip, butt, sh = _tip(to_rig, _pose(P, base, v))
        e = np.linalg.norm(tip - goal)
        sd = tip - butt; sd /= np.linalg.norm(sd) or 1; rd = goal - sh; rd /= np.linalg.norm(rd) or 1
        return e + 6.0 * (1 - sd @ rd) + 0.015 * float(np.sum(((v - prev) * SCALE) ** 2)) ** 0.5 * 4
    v = np.clip(np.array(v0, float), LO, HI); best = cost(v); step = 24.0
    while step > 0.5:
        moved = False
        for i in range(len(v)):
            for sgn in (1, -1):
                w = v.copy(); w[i] = np.clip(w[i] + sgn * step, LO[i], HI[i]); c = cost(w)
                if c < best - 1e-4: v, best, moved = w, c, True
        if not moved: step /= 2
    return v, best


def keys(P, to_rig, S):
    """The key poses of azure.coil: drawing the coil (0 .. TH), then the spear flung out wide as it breaks, and back to the
    stance."""
    base = P(S, la=[-40, 0, -70], lf=-20, **dict(ll=[-40, -6, -3], ls=70, rl=[-10, 16, 5], rs=60))   # (off arm out for balance, knees drawn up in the air)
    out = []; v = np.array([0.0, 0.0, 8, 0, -90, 0, 60, -20, 20]); prev = v.copy(); worst = 0.0
    n = int(round(coil3d.TH / KEYS))
    for i in range(n + 1):
        t = i * KEYS; goal = target(t)
        v, c = solve(P, to_rig, base, v, goal, prev)
        tip = _tip(to_rig, _pose(P, base, v))[0]; worst = max(worst, float(np.linalg.norm(tip - goal)))
        prev = v.copy(); out.append((round(t, 3), _pose(P, base, [round(float(x), 1) for x in v])))
    keys.worst = worst
    turn = round(float(v[1]) / 360) * 360       # (the nearest whole turn to where it ended)
    # then the horizontal waves (coil3d.HSTRANDS): the wielder spins flat at their middle, the spear held straight out to the
    # right at the chest, so its point wheels round level where the water is laid (coil3d.HTURN; +root y turns it
    # clockwise seen from above, so the body turns by -HTURN to carry the point counter-clockwise)
    spin = P(base, root=[0, turn, 0], w=[6, 0, 0], ra=[-90, 0, -90], rf=0, it=[0, 0, 0], grip=False, **dict(ll=[-30, -6, -3], ls=50, rl=[-6, 16, 5], rs=40))
    h0, hd = coil3d.HT0, coil3d.HDUR
    out.append((round(h0 + 0.04, 3), P(spin, root=[0, turn - coil3d.HTURN(0.04), 0])))
    n = int(round(hd / 0.05))
    for i in range(1, n + 1):
        x = i * 0.05
        sx = min(x / hd, 1.0); st = coil3d.HSD["hmain"]
        dh = float((coil3d.hpoint(sx, st) - coil3d.hcentre(sx))[1])                  # (the loop tipped: the point is above or below the chest there - the arm follows it)
        ax = -90 - math.degrees(math.asin(max(-0.95, min(0.95, (dh + 0.25) / 2.1))))
        out.append((round(h0 + x, 3), P(spin, root=[3 * math.sin(i * 0.6), turn - coil3d.HTURN(x), 0], w=[6 + 3 * math.sin(i * 0.4), 8 * math.sin(i * 0.27), 0], ra=[ax, 0, -90])))
    turn -= coil3d.HTURN(hd)                    # (nine whole turns: facing as before)
    # then the knot (coil3d.KNOT): the spear swung round to the left, held out into the water winding in there; as the
    # dragon comes out of it and runs round behind them, the point follows its head round (coil3d.EMERGE, the same easing
    # as coil.js); then the charge: facing on ahead, leaning into it, the spear held out low at their side - no spinning
    kk = coil3d.PSIK - coil3d.PSI0; e0, ec, eu = coil3d.EMERGE
    sm = lambda x: x * x * (3 - 2 * x)
    for i in range(9):
        x = i / 8; out.append((round(h0 + hd + 0.05 + 0.4 * x, 3), P(spin, root=[0, turn - kk * sm(x), 0], w=[6 + 6 * x, -10 * sm(x), 0], ra=[-90 + 8 * x, 0, -90])))
    for i in range(1, int(round((e0 - h0 - hd - 0.45) / 0.1)) + 1):
        t = h0 + hd + 0.45 + i * 0.1
        out.append((round(t, 3), P(spin, root=[2 * math.sin(i * 0.9), turn - kk + 6 * math.sin(i * 0.5), 0], w=[12 + 2 * math.sin(i * 0.7), -10, 0], ra=[-82 + 4 * math.sin(i * 1.1), 0, -90])))
    for i in range(1, 16):
        x = i / 15; e = x ** 1.3
        out.append((round(e0 + ec * x, 3), P(spin, root=[0, turn - kk - (360 - kk) * e, 0], w=[12 - 4 * x, -10 * (1 - x), 0], ra=[-82, 0, -90])))
    turn -= 360
    # then the charge (coil3d.SWEEP; coil.js the same): the dragon goes on ahead first while the wielder makes ready;
    # then they go after it spinning flat and fast (SPIN2), laying horizontal wave on wave; then, the two together, the
    # dragon dives over their head to the ground ahead, and they rise and drive the cut down into the ground
    t0, dur = coil3d.SWEEP; c0, c1, wu, hit = t0 + 0.25, t0 + 1.8, t0 + 1.92, t0 + 2.15
    out.append((round(t0 + 0.12, 3), P(spin, root=[0, turn, 0], w=[14, 0, 0], ra=[-84, 0, -90])))
    for i in range(1, int(round((c1 - c0) / 0.05)) + 1):
        x = i * 0.05
        out.append((round(c0 + x, 3), P(spin, root=[3 * math.sin(i * 0.7), turn - SPIN2(x), 0], w=[8 + 4 * math.sin(i * 0.45), 8 * math.sin(i * 0.3), 0], ra=[-90 + 6 * math.sin(i * 0.9), 0, -90])))
    turn -= SPIN2(c1 - c0)                       # (six whole turns: facing on ahead as before)
    g = dict(grip=True, it=[0, 0, 0])
    air = dict(ll=[-70, 0, 0], ls=95, rl=[-30, 8, 0], rs=85); low = dict(ll=[-40, 0, 0], ls=30, rl=[20, 8, 0], rs=50)
    out += [(round(wu, 3), P(S, root=[0, turn, 0], ra=[-205, 0, 10], rf=-72, w=[14, -16, 0], **air, **g)),                 # (up: the spear high over the head)
            (round(hit - 0.08, 3), P(S, root=[0, turn, 0], ra=[-150, 0, 8], rf=-40, w=[6, -6, 0], **air, **g)),
            (round(hit, 3), P(S, root=[0, turn, 0], ra=[-62, 0, 2], rf=-10, w=[-6, 24, 0], **low, **g)),                    # (and down, driven into the ground)
            (round(hit + 0.06, 3), P(S, root=[0, turn, 0], ra=[-22, 0, 2], rf=-6, w=[-10, 34, 0], **low, **g)),
            (round(hit + 0.35, 3), P(S, root=[0, turn, 0], ra=[-18, 0, 2], rf=-8, w=[-10, 34, 0], **low, **g)),
            (round(hit + 0.7, 3), P(S, root=[0, turn, 0]))]
    return out


def SPIN2(x):
    """How far the body has turned (degrees) x seconds into the spin of the charge: two and a half turns a second rising
    to nearly five, six whole turns in 1.55 s. coil.js reckons the same."""
    T = 1.55; return 2160 * (0.75 * x / T + 0.25 * (x / T) ** 2)


def spin_angle(x):
    """How far the body has turned (degrees, counter-clockwise seen from above) x seconds into the horizontal waves:
    two turns a second, rising to three toward the end. coil.js reckons the same (SPIN)."""
    return 720 * x + 120 * x * x
