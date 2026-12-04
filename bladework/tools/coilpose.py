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
    c = coil3d.centre(h, t); q = coil3d.point(max(h, 0.0), t, st)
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
    # then the horizontal waves: the wielder spins on, flat, the spear held straight out to the right at the chest, so its
    # point sweeps round level - two turns a second, faster toward the end - and the water it throws is laid down there
    # (coil.js: each wave starts where the point is, SPIN_AT); then lands in the stance
    t0, dur = coil3d.SWEEP
    spin = P(base, root=[0, turn, 0], w=[6, 0, 0], ra=[-90, 0, 90], rf=-6, it=[0, 0, 0], grip=False, **dict(ll=[-30, -6, -3], ls=50, rl=[-6, 16, 5], rs=40))
    out.append((round(t0 + 0.06, 3), spin))
    n = int(round(dur / 0.05))
    for i in range(1, n + 1):
        t = t0 + 0.06 + i * 0.05
        out.append((round(t, 3), P(spin, root=[4 * math.sin(i * 0.7), turn + spin_angle(t - t0 - 0.06), 0], w=[6 + 4 * math.sin(i * 0.45), 10 * math.sin(i * 0.3), 0])))
    end = t0 + 0.06 + n * 0.05; last = turn + spin_angle(end - t0 - 0.06); land = round(last / 360) * 360
    out += [(round(end + 0.15, 3), P(spin, root=[0, land, 0], w=[-6, 0, 0], ra=[-60, 0, 60])), (round(end + 0.45, 3), P(S, root=[0, land, 0]))]
    return out


def spin_angle(x):
    """How far the body has turned (degrees, counter-clockwise seen from above) x seconds into the horizontal waves:
    two turns a second, rising to three toward the end. coil.js reckons the same (SPIN)."""
    return 720 * x + 120 * x * x
