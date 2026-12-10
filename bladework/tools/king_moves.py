"""The Thorn-Crowned King's moves (docs/bosses.md 3.2): every attack and state clip, made from code, and the hit tracks of his blade.

How a clip is made: a move is a timeline of *channels*, each with its own keys and easings, so that hips, chest, arm and cloth can
lead and lag one another. Most channels are a bone's rotation; a few are goals that are solved every tick:
  g, b    where the sword's grip is (yaw, radius, height about the model's axis) and how its blade lies (yaw, pitch, roll). The right arm,
          forearm and wrist are solved to put it there - the sword itself is never turned inside the fist;
  lf, rf  where each ankle stands (x, lift, z, yaw, pitch): the legs are solved, so feet stay planted while the hips move;
  lgrip   0..1, the left hand on the grip behind the right;
  gaze    0..1, how much neck and head undo the body's twist to keep looking ahead.
The cloak, the tabard and the hip plates are not keyed at all: they are swung by a little spring simulation from how the body moves.
Every tick (0.05 s) is baked to one key (the sword arm gets one more at the half tick where it moves too fast for a straight line between
two ticks; a full turn of the root is kept within +-180 with one pre/post key), and the hit tracks are forward kinematics on those baked
keys, interpolated as the game does, so the game and the tracks agree.

Units: model units as titans.py (1/8 block at the entity's scale 2), +y up, he faces -z, his right is -x. Yaw is in degrees, 0 = ahead,
positive = to his right. Rotations: rx + bows forward (an arm or a thigh swings back), ry + turns to his right, rz + leans to his left.

What it gives: TIMING, K8_HITS, clips(R), tracks(R) - and for the grab KG_HOLD, KG_THROW, KG_CATCH and kg_path(R). Clips: `<id>_a` (wind-up,
held on its last frame) and `<id>_b` (active + recovery, back to rest) for every move in TIMING, and the single clips enter, phase, parried,
death, turn_cut, kg_hold (played from the catch instead of the rest of kg_b), dodge_back / dodge_left / dodge_right, k8_roar (then k8_a),
parry (PARRY_AT at PARRY_TICK), flinch, stagger, kguard_a (a held guard stance), kimp_hold and kslam_hold (two more ends of the grab, with
kimp_path(R) / kslam_path(R)). kc is the charged slash. kl1..kl4 are the light one-handed chain; kl5 (a half-spin
backhand), kl6 (a wide two-handed sweep) and kl7 (a rising cut) are three more plain cuts that start and end as they do.
Getting about (the root never travels in a clip - the server carries him by KLEAP_TRAVEL / KLEAPC_TRAVEL / KSKID_TRAVEL, blocks forward per tick):
kleap (a leap, his weight down at KLEAP_LAND), kleapc (the leap cut), kskid (a low rush, the point dragging at KSKID_TIP) and the loops
kcircle_l / kcircle_r (0.17 blocks a tick sideways) and kstalk (0.14 forward).

    python3 tools/king_moves.py <out dir> [move ...]      contact sheets and the table of checks
"""
import math
import numpy as np
import titans as TT

TICK = 0.05
# (wind-up, active, recovery) in ticks. The heavy moves were written at a giant's pace (AUTHORED) and are played at a duellist's (TIMING):
# every key of a move is carried from the one to the other, phase by phase (RETIME gives the moves that need more than the three phases mapped).
AUTHORED = {"k1": (18, 5, 22), "k2": (10, 4, 26), "k3": (22, 3, 34), "k4": (20, 8, 28), "k5": (12, 2, 16), "k6": (12, 3, 20),
            "k6b": (18, 6, 28), "k7": (14, 60, 20), "k8": (40, 74, 50), "kturn": (12, 4, 20), "kg": (16, 4, 24)}
TIMING = {"k1": (10, 4, 14), "k2": (6, 3, 12), "k3": (12, 3, 18), "k4": (10, 6, 16), "k5": (8, 2, 10), "k6": (7, 3, 12),
          "k6b": (11, 5, 16), "k7": (10, 40, 14), "k8": (30, 74, 36), "kturn": (8, 4, 12), "kg": (10, 4, 16),
          "kl1": (5, 3, 8), "kl2": (4, 3, 8), "kl3": (5, 3, 9), "kl4": (6, 3, 12), "kc": (24, 4, 22),
          "kl5": (7, 4, 11), "kl6": (8, 4, 12), "kl7": (6, 3, 11), "kleapc": (17, 3, 14)}          # kl*: the light one-handed chain, written at this pace
# the grab: `kg_hold` is played from the tick of the catch instead of the rest of kg_b (it starts on kg_b's pose at active tick KG_CATCH);
# the victim rides the palm (kg_path) until the release at tick KG_THROW of kg_hold
KG_HOLD, KG_THROW, KG_CATCH = 44, 25, 3
KG_BEATS = [0, 8, 17, 24, 25, 27, 44]                    # kg_hold: lift to here, held to here, cocked to here, the release, the hand down, the end
# the two other ends of a grab, also played from the catch: impaled and flung off the blade, or lifted and smashed into the ground and stamped on
KIMP_HOLD, KIMP_STAB, KIMP_THROW = 48, 12, 30
KSLAM_HOLD, KSLAM_IMPACT, KSLAM_STOMP = 44, 19, 24
IMPALE = (-8.5, 12.05, -29.0)                            # the place on the blade (in the sword bone) the impaled victim's chest rides
THROAT = 0.35                                            # a victim held by the throat: the chest is this far (blocks) under the palm
LHAND_A = [-2.25, 1.77, -0.94]                                # the left palm on the last frame of kg_a...
KSKID_TIP = [[1.49, 0.15, -4.8], [1.49, 0.14, -4.78], [1.48, 0.15, -4.77], [1.46, 0.15, -4.77], [1.45, 0.14, -4.78], [1.37, 0.09, -4.77]]
                                                                                        # the blade's tip at ticks 3..8 of kskid, where it drags in the ground
KC_TIP = [2.17, 9.64, -2.79]                                 # ...and the blade's tip on the last frame of kc_a (both checked against the baked clips in the table)
PALM = (8.5, 12.4, 0.0)                                   # the middle of the left palm, in the leftHand bone
RETIME = {"k1": ([0, 12, 18, 23, 45], [0, 7, 10, 14, 28]), "k6b": ([0, 12, 18, 24, 52], [0, 7, 11, 16, 32]),            # (the feint is K1 to the tick for 7 ticks)
          "k7": ([0, 14, 34, 54, 74, 94], [0, 10, 23, 37, 50, 64]),                                                      # (its pulses on whole ticks)
          "kimp_hold": ([0, 16, 19, 19 + KIMP_HOLD], [0, 10, 13, 13 + KIMP_HOLD]), "kslam_hold": ([0, 16, 19, 19 + KSLAM_HOLD], [0, 10, 13, 13 + KSLAM_HOLD]),
          "kg_hold": ([0, 16, 19] + [19 + t for t in (10, 22, 30, 31, 33, 56)], [0, 10, 13] + [13 + t for t in KG_BEATS[1:]])}


def _tmap(name):
    if name in RETIME: return RETIME[name]
    if name not in AUTHORED: return None
    (w, a, r), (w2, a2, r2) = AUTHORED[name], TIMING[name]
    return [0, w, w + a, w + a + r], [0, w2, w2 + a2, w2 + a2 + r2]


def _mapt(name, t):
    """A tick of a move as it was written -> the tick it is played at."""
    pts = _tmap(name)
    return float(t) if pts is None else float(np.interp(t, pts[0], pts[1]))


def _b_ticks(name, a, b):
    """A span of ticks of the `_b` clip as written -> the whole ticks inside it as played."""
    w, w2 = AUTHORED[name][0], TIMING[name][0]
    return (int(math.ceil(_mapt(name, a + w) - 1e-6)) - w2, int(math.floor(_mapt(name, b + w) + 1e-6)) - w2)


# k8's active part: the ticks (from the start of k8_b) the three slams strike the ground and the tick the spin begins,
K8_HITS = [6, 28, 42, 64]
K8_WINDOWS = [(3, 6), (25, 28), (39, 42), (64, 74)]      # ...and the ticks the blade is actually dangerous in (falling, falling, falling, spinning)
K7_PULSES = [0, 13, 27]                                  # ticks of k7_b he bears down on the planted sword (the server's three spikes)
# ticks of the `_b` clip during which the blade stands fixed in the ground (the gripping hand is the weak point)
STUCK = {"k3": _b_ticks("k3", 3, 29), "k7": _b_ticks("k7", 0, 63), "k8": _b_ticks("k8", 84, 110), "kc": (4, 16)}
PARRY_TICK = 3                                           # the tick of `parry` the blade meets the blow...
PARRY_AT = [-0.05, 1.37, 2.23]                               # ...and where (blocks, the entity's frame): checked against the baked clip in the table
PARRY_POINT = (-8.5, 12.2, -20.0)                        # (the place on the blade, in the sword bone, that is there)
RIFT_OPEN = {"riftL": [0.0, -14.0, 0.0], "riftR": [0.0, 14.0, 0.0]}     # the breast plates as `phase` leaves them, for a phase-2 layer (the clip itself ends closed)
BLADE = ((-8.5, 12.4, -7.0), (-8.5, 12.0, -33.6))        # in the sword bone: the blade's base at the guard, its point
GRIP = (-8.5, 12.4, 0.0)

# ---------------------------------------------------------------------------------------------------------------------
# kinematics (the same matrices as Rig.fk, without the rest of the rig)
# ---------------------------------------------------------------------------------------------------------------------
def _rot(rx, ry, rz):
    x, y, z = -rx * 0.017453292519943295, -ry * 0.017453292519943295, rz * 0.017453292519943295
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return np.array(((cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx),
                     (sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx),
                     (-sy, cy * sx, cy * cx)))


class Kin:
    def __init__(self, R):
        self.R = R
        self.par = {n: b["parent"] for n, b in R.bones.items()}
        self.piv = {n: np.array((-b["pivot"][0], b["pivot"][1], b["pivot"][2])) for n, b in R.bones.items()}
        self.bind = {n: b["bind"] for n, b in R.bones.items()}

    def local(self, n, r=(0.0, 0.0, 0.0), off=None):
        b = self.bind[n]; p = self.piv[n]; M = np.eye(4)
        Rm = _rot(b[0] + r[0], b[1] + r[1], b[2] + r[2]); M[:3, :3] = Rm; M[:3, 3] = p - Rm @ p
        if off is not None: M[0, 3] -= off[0]; M[1, 3] += off[1]; M[2, 3] += off[2]
        return M

    def rt(self, n, rx, ry, rz):
        """A bone's own turn about its pivot as (R, t) - the inner loop of the solvers."""
        b = self.bind[n]; p = self.piv[n]; Rm = _rot(b[0] + rx, b[1] + ry, b[2] + rz)
        return Rm, p - Rm @ p

    def world(self, pose, bones):
        """World matrices (x flipped, as Rig.fk) of the named bones and their parents."""
        out = {}; pos = pose.get("pos", {})
        def w(n):
            if n in out: return out[n]
            off = pos.get(n)
            if self.par[n] is None and "root_pos" in pose: off = np.array(pose["root_pos"]) + (off if off is not None else 0)
            M = self.local(n, pose.get(n, (0.0, 0.0, 0.0)), off)
            if self.par[n]: M = w(self.par[n]) @ M
            out[n] = M; return M
        for n in bones: w(n)
        return out


def _pt(M, p):
    """A bone-space point (model coordinates) through a world matrix, back in model coordinates."""
    v = M[:3, :3] @ np.array((-p[0], p[1], p[2])) + M[:3, 3]
    return np.array((-v[0], v[1], v[2]))


def _lm(f, x, lo, hi, iters=7):
    """Bounded damped least squares, numeric Jacobian. Small problems (<= 8 unknowns), warm-started every tick."""
    r = f(x); c = float(r @ r); lam = 0.05; n = len(x); eye = np.eye(n)
    for _ in range(iters):
        if c < 1e-7: break
        J = np.empty((len(r), n))
        for i in range(n):
            x2 = x.copy(); h = 0.4 if x2[i] + 0.4 <= hi[i] else -0.4; x2[i] += h; J[:, i] = (f(x2) - r) / h
        A = J.T @ J; g = J.T @ r; done = True
        for _ in range(5):
            xn = np.clip(x + np.linalg.solve(A + lam * (eye + np.diag(np.diag(A))), -g), lo, hi); rn = f(xn); cn = float(rn @ rn)
            if cn < c:
                done = c - cn < 1e-6 * (1 + c); x, r, c = xn, rn, cn; lam = max(1e-4, lam * 0.35); break
            lam *= 5
        if done: break
    return x


# ---------------------------------------------------------------------------------------------------------------------
# the timeline
# ---------------------------------------------------------------------------------------------------------------------
EASE = {"lin": lambda t: t, "in": lambda t: t * t, "in3": lambda t: t ** 3, "in15": lambda t: t ** 1.5, "out": lambda t: 1 - (1 - t) ** 2, "out3": lambda t: 1 - (1 - t) ** 3,
        "io": lambda t: t * t * (3 - 2 * t), "io3": lambda t: t * t * t * (t * (6 * t - 15) + 10),
        "back": lambda t: 1 + 2.2 * (t - 1) ** 3 + 1.2 * (t - 1) ** 2, "step": lambda t: 1.0 if t >= 1 else 0.0}
FOOT_L, FOOT_R = (3.42, 0.0, -0.09, 0.0, 0.0), (-3.42, 0.0, -0.09, 0.0, 0.0)
LEFT = ("leftArm", "leftForearm", "leftHand")
BODY = ("waist", "chest", "neck", "head", "jaw", "leftArm", "leftForearm", "leftHand", "leftFingers", "leftThumb", "riftL", "riftR",
        "leftPauldron", "rightPauldron", "leftPauldronTop", "rightPauldronTop") + tuple(f"crown{i}" for i in range(12))


class Move:
    def __init__(self, n, split=None):
        self.n, self.split, self.ch, self.keep = n, split, {}, False       # keep: the last pose is not the rest pose (held clips)
        self.start = 0                                   # a single clip may begin part way into its move (kg_hold: at the catch)

    def k(self, t, ease="io", **kw):
        for name, v in kw.items():
            ks = self.ch.setdefault(name, []); i = len(ks)
            while i and ks[i - 1][0] > t: i -= 1                 # (kept in order of time; a later key at the same tick goes after)
            ks.insert(i, (float(t), np.atleast_1d(np.array(v, float)), ease))
        return self

    def sword(self, t, ease="io", g=None, b=None):
        if g is not None: self.k(t, ease, g=g)
        if b is not None: self.k(t, ease, b=b)
        return self

    def rest(self, t, ease="io", skip=()):
        """Every channel used so far goes home at tick t."""
        for name in list(self.ch):
            if name not in skip and name != "spin": self.k(t, ease, **{name: self.default[name]})
        return self

    def sample(self, name, t):
        ks = self.ch.get(name)
        if not ks: return self.default[name]
        if t <= ks[0][0]: return ks[0][1] if ks[0][0] == 0 else self.default[name] + (ks[0][1] - self.default[name]) * EASE[ks[0][2]](t / ks[0][0])
        for (t0, v0, _), (t1, v1, e) in zip(ks, ks[1:]):
            if t <= t1: return v0 + (v1 - v0) * EASE[e]((t - t0) / (t1 - t0)) if t1 > t0 else v1
        return ks[-1][1]


def _sword_frame(b):
    """Blade direction and edge direction (model space) from (yaw, pitch, roll). Roll 0: the edge under the blade; +90: the edge leads toward his left."""
    y, p, r = np.radians(b); dh = np.array((-math.sin(y), 0.0, -math.cos(y))); up = np.array((0.0, 1.0, 0.0))
    d = math.cos(p) * dh + math.sin(p) * up; e0 = math.sin(p) * dh - math.cos(p) * up; l = np.array((math.cos(y), 0.0, -math.sin(y)))
    return d, math.cos(r) * e0 + math.sin(r) * l


class Baker:
    """Turns a Move into one pose a tick."""
    ARM_LO = np.array((-200.0, -100.0, -30.0, -128.0, -90.0, -75.0, -70.0, -50.0)); ARM_HI = np.array((75.0, 100.0, 160.0, 12.0, 90.0, 55.0, 50.0, 50.0))
    LEG_LO = np.array((-130.0, -60.0, -60.0, -4.0, -70.0, -50.0, -40.0)); LEG_HI = np.array((100.0, 60.0, 60.0, 150.0, 95.0, 50.0, 40.0))
    LARM_LO = np.array((-200.0, -100.0, -160.0, -128.0, -90.0)); LARM_HI = np.array((75.0, 100.0, 30.0, 12.0, 90.0))

    def __init__(self, R):
        self.R, self.K = R, Kin(R); K = self.K
        m = K.world({}, ("sword", "leftFoot", "rightFoot", "leftHand"))
        self.Lsword = K.local("sword"); self.Rs = self.Lsword[:3, :3].copy(); self.ts = self.Lsword[:3, 3].copy(); self.gl = np.array((-GRIP[0], GRIP[1], GRIP[2]))
        gp = _pt(m["sword"], GRIP); d = m["sword"][:3, :3] @ np.array((0, 0, -1.0)); e = m["sword"][:3, :3] @ np.array((0, -1.0, 0)); d[0] *= -1; e[0] *= -1
        yaw, pitch = math.degrees(math.atan2(-d[0], -d[2])), math.degrees(math.asin(d[1]))
        _, e0 = _sword_frame((yaw, pitch, 0)); _, l = _sword_frame((yaw, pitch, 90))
        self.default = {"g": np.array((math.degrees(math.atan2(-gp[0], -gp[2])), math.hypot(gp[0], gp[2]), gp[1])),
                        "b": np.array((yaw, pitch, math.degrees(math.atan2(e @ l, e @ e0)))),
                        "lf": np.array(FOOT_L), "rf": np.array(FOOT_R), "root": np.zeros(3), "spin": np.zeros(1), "lgrip": np.zeros(1), "gaze": np.ones(1),
                        "wind": np.zeros(3), "knee": np.zeros(2), "elbow": np.zeros(1), "flare": np.zeros(1),
                        "flat": np.zeros(1), "lreach": np.zeros(4), "lchest": np.zeros(4), "loose": np.zeros(1), "dg": np.zeros(3), "db": np.zeros(3)}
        for n in R.bones: self.default.setdefault(n, np.zeros(3))
        Move.default = self.default; Move.kin = self.K
        self.foot0 = {s: m[f"{s}Foot"][:3, :3].copy() for s in ("left", "right")}
        self.ankle_y = _pt(m["leftFoot"], R.bones["leftFoot"]["pivot"])[1]

    # ---- the solved parts
    def _sword(self, Mc, x):
        """(R, t) of the sword bone for arm angles x."""
        K = self.K; R = Mc[:3, :3]; t = Mc[:3, 3]
        for n, a, b_, c in (("rightArm", x[0], x[1], x[2]), ("rightForearm", x[3], x[4], 0.0), ("rightHand", x[5], x[6], x[7])):
            Rn, tn = K.rt(n, a, b_, c); t = R @ tn + t; R = R @ Rn
        return R @ self.Rs, R @ self.ts + t

    def arm_cost(self, Mc, g, b, x):
        d, e = _sword_frame(b); y = math.radians(g[0]); R, t = self._sword(Mc, x)
        r = np.concatenate((R @ self.gl + t - (math.sin(y) * g[1], g[2], -math.cos(y) * g[1]), (-R[:, 2] - (-d[0], d[1], d[2])) * 22.0, (-R[:, 1] - (-e[0], e[1], e[2])) * 3.0))
        return float(r @ r)

    def arm_search(self, Mc, g, b, elbow, near, n, seed):
        rng = np.random.default_rng(seed); best = None
        for i in range(n):
            x = near.copy() if i == 0 else rng.uniform(self.ARM_LO, self.ARM_HI)
            for _ in range(3): x = self.arm(Mc, g, b, x, elbow, smooth=0.0)
            c = self.arm_cost(Mc, g, b, x) + 2e-4 * float((x - near) @ (x - near))
            if best is None or c < best[0]: best = (c, x)
        return best[1]

    def arm_track(self, F, seed=None):
        """The arm over a whole move. Each tick starts from the last; where that leaves the sword far from its goal, other ways of holding the arm
        are tried, and a backward pass carries a better way of holding it back to where it first becomes possible - so the arm does not snap."""
        xs = []; x = np.zeros(8); cool = 0; i0 = -1
        if seed is not None:                             # the first half ticks are another move's, taken as they are (kg_hold picks up kg's arm at the catch)
            i0 = seed[1]; xs = [v.copy() for v in seed[0][:i0 + 1]]; x = xs[-1].copy()
        elif np.any(F[0][1] != self.default["g"]) or np.any(F[0][2] != self.default["b"]): x = self.arm_search(*F[0], x, 24, 5)
        for i, (Mc, g, b, el) in enumerate(F):
            if i <= i0: continue
            x = self.arm(Mc, g, b, x, el); c = self.arm_cost(Mc, g, b, x)
            if c > 1.0: x = self.arm(Mc, g, b, x, el); c = self.arm_cost(Mc, g, b, x)
            if c > 9.0 and cool <= 0:
                y = self.arm_search(Mc, g, b, el, x, 7, i)
                for _ in range(2): y = self.arm(Mc, g, b, y, el, smooth=0.0)
                if self.arm_cost(Mc, g, b, y) < 0.5 * c: x = y
                cool = 5
            cool -= 1; xs.append(x.copy())
        for i in range(len(F) - 2, i0, -1):
            Mc, g, b, el = F[i]; c = self.arm_cost(Mc, g, b, xs[i])
            if c < 1.0: continue
            y = self.arm(Mc, g, b, self.arm(Mc, g, b, xs[i + 1], el), el)
            if self.arm_cost(Mc, g, b, y) < c - 0.5: xs[i] = y
        return xs

    def arm(self, Mc, g, b, x0, elbow=0.0, smooth=0.02):
        d, e = _sword_frame(b); y = math.radians(g[0])
        tp = np.array((math.sin(y) * g[1], g[2], -math.cos(y) * g[1])); td = np.array((-d[0], d[1], d[2])); te = np.array((-e[0], e[1], e[2]))      # (flipped space)
        pref = np.zeros(8); pref[1] = elbow; gl = self.gl; sw = self._sword
        def f(x):
            R, t = sw(Mc, x)
            return np.concatenate((R @ gl + t - tp, (-R[:, 2] - td) * 22.0, (-R[:, 1] - te) * 3.0, (x - x0) * smooth, (x - pref) * 0.006))
        return _lm(f, x0.copy(), self.ARM_LO, self.ARM_HI)

    def left_grip(self, Mc, target, x0, fk):
        K = self.K; pl = np.array((-8.5, 12.4, 0.0)); Rc = Mc[:3, :3]; tc = Mc[:3, 3]; Rh, th = K.rt("leftHand", 0.0, 0.0, 0.0)
        def f(x):
            R = Rc; t = tc
            for n, a, b_, c in (("leftArm", x[0], x[1], x[2]), ("leftForearm", x[3], x[4], 0.0)):
                Rn, tn = K.rt(n, a, b_, c); t = R @ tn + t; R = R @ Rn
            return np.concatenate((R @ (Rh @ pl + th) + t - target, (x - x0) * 0.03, (x - fk) * 0.008))
        return _lm(f, x0.copy(), self.LARM_LO, self.LARM_HI)

    def leg(self, side, Mr, ft, x0, knee):
        K = self.K; pr = math.radians(ft[4]); ay = self.ankle_y; auto = ay * math.cos(pr) + (8.2 if pr > 0 else -2.6) * math.sin(pr) - ay      # a pitched foot stands on its toe (or heel)
        tp = np.array((-ft[0], ay + ft[1] + auto, ft[2])); Rt = _rot(0, ft[3], 0) @ _rot(ft[4], 0, 0) @ self.foot0[side]
        pv = K.piv[f"{side}Foot"]; pref = np.array((0, knee, 0, 0, 0, 0, 0.0)); Rr = Mr[:3, :3]; tr = Mr[:3, 3]; names = (f"{side}Leg", f"{side}Shin", f"{side}Foot")
        def f(x):
            R = Rr; t = tr
            for n, a, b_, c in ((names[0], x[0], x[1], x[2]), (names[1], x[3], 0.0, 0.0), (names[2], x[4], x[5], x[6])):
                Rn, tn = K.rt(n, a, b_, c); t = R @ tn + t; R = R @ Rn
            return np.concatenate((R @ pv + t - tp, (R[:, 2] - Rt[:, 2]) * 9.0, (R[:, 0] - Rt[:, 0]) * 9.0, (x - x0) * 0.03, (x - pref) * 0.01))
        return _lm(f, x0.copy(), self.LEG_LO, self.LEG_HI)

    # ---- one move
    def bake(self, mv):
        K = self.K; poses = []
        xa, xl, xlg = np.zeros(8), {"left": np.zeros(7), "right": np.zeros(7)}, np.zeros(5)
        first = True; F = []
        for i in range(2 * mv.n + 1):                     # the sword arm first, over the whole move (it needs to look ahead), at every half tick
            t = i / 2.0; ts = (t,) if i % 2 == 0 else (t - 0.5, t + 0.5)      # between two ticks the body is where the game will draw it: half way along a straight line
            bd = [sum(mv.sample(n, u) for u in ts) / len(ts) for n in ("root", "waist", "chest")]
            Mc = K.local("root", (0, 0, 0), bd[0]) @ K.local("waist", bd[1]) @ K.local("chest", bd[2])
            F.append((Mc, mv.sample("g", t), mv.sample("b", t), float(mv.sample("elbow", t)[0])))
        XA = self.arm_track(F, getattr(mv, "seed", None)); mv.XA = XA
        for t in range(mv.n + 1):
            S = lambda n: mv.sample(n, t)
            pose = {}; root = S("root"); spin = float(S("spin")[0])
            for n in BODY:
                if n in mv.ch: pose[n] = S(n)
            waist, chest = pose.get("waist", np.zeros(3)), pose.get("chest", np.zeros(3)); pose["waist"], pose["chest"] = waist, chest
            gz = float(S("gaze")[0]); yw = float(np.clip((waist[1] + chest[1]) * gz, -80, 80)); pt = float(np.clip((waist[0] + chest[0]) * gz * 0.75, -50, 60))
            pose["neck"] = pose.get("neck", np.zeros(3)) + (-pt * 0.4, -yw * 0.4, 0); pose["head"] = pose.get("head", np.zeros(3)) + (-pt * 0.6, -yw * 0.6, 0)
            Mr = K.local("root", (0, 0, 0), root); Mc = Mr @ K.local("waist", waist) @ K.local("chest", chest)
            xa = XA[2 * t]
            if t < mv.n and np.abs(XA[2 * t + 1] - (xa + XA[2 * t + 2]) / 2).max() > 1.0:      # the arm is moving too fast for a straight line between two ticks:
                h = XA[2 * t + 1]; pose["_half"] = {"rightArm": h[0:3].copy(), "rightForearm": np.array((h[3], h[4], 0.0)), "rightHand": h[5:8].copy()}      # it gets a key between them
            gy = math.radians(S("g")[0]); Ms = Mc @ K.local("rightArm", xa[0:3]) @ K.local("rightForearm", (xa[3], xa[4], 0.0)) @ K.local("rightHand", xa[5:8]) @ self.Lsword
            dd = _sword_frame(S("b"))[0]; pose["_miss"] = (float(np.linalg.norm((Ms @ np.array((-GRIP[0], GRIP[1], GRIP[2], 1.0)))[:3] - (math.sin(gy) * S("g")[1], S("g")[2], -math.cos(gy) * S("g")[1]))),
                                                          math.degrees(math.acos(max(-1.0, min(1.0, float(-Ms[:3, 2] @ np.array((-dd[0], dd[1], dd[2])))))))) 
            pose["rightArm"], pose["rightForearm"], pose["rightHand"] = xa[0:3].copy(), np.array((xa[3], xa[4], 0.0)), xa[5:8].copy()
            fk = np.concatenate((S("leftArm"), S("leftForearm")[:2])); lg = float(S("lgrip")[0]); lr, lc = S("lreach"), S("lchest")
            Mh = Mc @ K.local("rightArm", xa[0:3]) @ K.local("rightForearm", (xa[3], xa[4], 0.0)) @ K.local("rightHand", xa[5:8])
            if lg > 0 or lr[3] > 0 or lc[3] > 0:          # the left hand goes to the grip, to a place in the world, or to a place on his chest
                if lg > 0: target = (Mh @ self.Lsword @ np.array((-GRIP[0], GRIP[1], 5.2, 1.0)))[:3]
                elif lr[3] > 0: target = np.array((-lr[0], lr[1], lr[2])); lg = float(lr[3])
                else: target = (Mc @ np.array((-lc[0], lc[1], lc[2], 1.0)))[:3]; lg = float(lc[3])
                for _ in range(3 if first or not np.any(xlg) else 1): xlg = self.left_grip(Mc, target, xlg if np.any(xlg) else fk, fk)
                v = fk + (xlg - fk) * lg; pose["leftArm"], pose["leftForearm"] = v[0:3], np.array((v[3], v[4], 0.0))
            else: xlg = np.zeros(5)
            kn = S("knee")
            for i, side in enumerate(("left", "right")):
                for _ in range(3 if first else 1): xl[side] = self.leg(side, Mr, S("lf" if side == "left" else "rf"), xl[side], float(kn[i]))
                x = xl[side]; pose[f"{side}Leg"], pose[f"{side}Shin"], pose[f"{side}Foot"] = x[0:3].copy(), np.array((x[3], 0.0, 0.0)), x[4:7].copy()
            pose["root"] = np.array((0.0, spin, 0.0)); pose["root_pos"] = root.copy()
            if float(S("loose")[0]) >= 0.5:               # the sword has left the hand: it is placed in the world, and written as the bone's own turn and shift
                dg, db = S("dg"), S("db"); d, e = _sword_frame(db); y = math.radians(dg[0]); z = np.array((d[0], -d[1], -d[2])); yv = np.array((e[0], -e[1], -e[2]))
                Rw = np.column_stack((np.cross(yv, z), yv, z)); gp = np.array((math.sin(y) * dg[1], dg[2], -math.cos(y) * dg[1]))
                Mw = np.eye(4); Mw[:3, :3] = Rw; Mw[:3, 3] = gp - Rw @ np.array((-GRIP[0], GRIP[1], GRIP[2]))
                Ml = np.linalg.inv(Mh) @ Mw; Rl = Ml[:3, :3]; pv = K.piv["sword"]; off = Ml[:3, 3] - pv + Rl @ pv
                pose["sword"] = np.array((-math.degrees(math.atan2(Rl[2, 1], Rl[2, 2])), math.degrees(math.asin(max(-1.0, min(1.0, Rl[2, 0])))), math.degrees(math.atan2(Rl[1, 0], Rl[0, 0]))))
                pose["pos"] = {"sword": np.array((-off[0], off[1], off[2]))}
            pose["_wind"], pose["_flare"], pose["_flat"] = S("wind"), float(S("flare")[0]), float(S("flat")[0])
            poses.append(pose); first = False
        self.cloth(poses)
        if not mv.keep:                                  # what the solved and simulated bones still have left at the end is taken off them over the last ticks,
            last = {n: np.array(v, float) for n, v in poses[mv.n].items() if n[0] != "_" and n not in ("root", "root_pos", "pos")}      # so the clip ends on the rest pose exactly
            for j in range(6):
                w = EASE["io"](j / 5.0) if j else 0.0; p = poses[mv.n - 5 + j]
                for n in last:
                    if n in p: p[n] = np.array(p[n]) - w * last[n]
                if "_half" in p and j < 5:
                    wh = (w + EASE["io"]((j + 1) / 5.0)) / 2
                    for n in p["_half"]: p["_half"][n] = p["_half"][n] - wh * last[n]
        return poses

    # ---- cloth: seven strips of cloak, the tabard, the hip plates. Each hangs to gravity, trails the way it is carried, and lags.
    def cloth(self, poses):
        K = self.K; R = self.R; n = len(poses)
        strips = [([f"cape{i}", f"cape{i}b", f"cape{i}c"], "chest", (0.55 - 0.02 * (i % 3), 0.36 + 0.015 * (i % 2), 0.27)) for i in range(7)] + [(["tabard", "tabardB"], "waist", (0.6, 0.38))]
        att = {s[0][0]: np.append(K.piv[s[0][0]], 1.0) for s in strips}
        state = {b: [np.zeros(2), np.zeros(2)] for s in strips for b in s[0]}
        prev = {}; W0 = K.world({}, ("chest", "waist")); g0 = {}
        for bones, par, om in strips:                     # the angle each strip hangs at in the rest pose
            el = W0[par][:3, :3].T @ np.array((0.0, -1.0, 0.0)); g0[bones[0]] = (math.degrees(math.atan2(el[2], -el[1])), math.degrees(math.atan2(el[0], -el[1])))
        for t in range(n):
            p = poses[t]; W = K.world(p, ("chest", "waist", "leftLeg", "rightLeg"))
            thigh = {s: float(p[f"{s}Leg"][0]) - float(p["waist"][0]) for s in ("left", "right")}          # > 0: that thigh is behind the hips' line
            for bones, par, om in strips:
                M = W[par]; a = (M @ att[bones[0]])[:3]; v = a - prev.get(bones[0], a); prev[bones[0]] = a
                wind = p["_wind"]; yawm = _rot(0, p["root"][1], 0); v = v + yawm @ np.array((-wind[0], wind[1], -wind[2]))
                spd = float(np.linalg.norm(v)); drag = 0.2 * min(1.0, 10.0 / (spd + 1e-6))
                ge = np.array((0.0, -1.0, 0.0)) - v * drag                 # the pull on the cloth in the world: its weight, and the air it is dragged through
                el = M[:3, :3].T @ ge; flare = p["_flare"]
                # the pull as two angles in the parent's frame, less the angle the strip hangs at in the rest pose
                tx = math.degrees(math.atan2(el[2], -el[1])); tz = math.degrees(math.atan2(el[0], -el[1]))
                tx -= g0[bones[0]][0]; tz -= g0[bones[0]][1]
                cape = par == "chest"
                if cape:
                    tx = tx + flare; i = int(bones[0][4]); x = R.bones[bones[0]]["pivot"][0]
                    tz = tz + flare * 0.5 * x / 9.6
                    lo = -5.0
                    if i == 2: lo = max(lo, thigh["right"] * 0.45)
                    if i == 4: lo = max(lo, thigh["left"] * 0.45)
                    tx = min(105.0, max(lo, tx)); tz = max(-40.0, min(40.0, tz))
                else:
                    hi = 2.0 + min(0.0, min(thigh.values())) * 0.55            # a thigh swung forward pushes the cloth before it
                    tx = max(-100.0, min(hi, tx)); tz = max(-30.0, min(30.0, tz))
                acc = np.zeros(2); raw = np.array((math.degrees(math.atan2(el[2], -el[1])) - g0[bones[0]][0] + (flare if cape else 0.0), tz))
                for j, b in enumerate(bones):
                    s, vel = state[b]; w = om[j]
                    # the top length lies against the body it hangs from; the lengths below the hips are free to hang straight down past them
                    tgt = np.array((tx, tz)) if j == 0 else np.array((max(-100.0, min(105.0, raw[0])) if cape else max(-110.0, min(hi + 4.0, raw[0])), tz))
                    vel += w * w * (tgt * (1.0 - p["_flat"]) - s) - 2 * 0.42 * w * vel; s += vel
                    if j == 0: s[0] = max(s[0], -6.0) if cape else min(s[0], 3.0)
                    rel = s - acc; acc = s.copy()
                    p[b] = np.array((rel[0], 0.0, rel[1]))
            p["tassetFR"] = np.array((min(0.0, thigh["right"]) * 0.8, 0, 0)); p["tassetFL"] = np.array((min(0.0, thigh["left"]) * 0.8, 0, 0))
            p["tassetBack"] = np.array((max(0.0, max(thigh.values())) * 0.7, 0, 0))
            p["tassetSR"] = np.array((0, 0, max(0.0, float(p["rightLeg"][2])) * 0.7)); p["tassetSL"] = np.array((0, 0, min(0.0, float(p["leftLeg"][2])) * 0.7))


# ---------------------------------------------------------------------------------------------------------------------
# the moves
# ---------------------------------------------------------------------------------------------------------------------
def cart(x, y, z):
    """A grip position given as a point (model space) -> the g channel's (yaw, radius, height)."""
    return (math.degrees(math.atan2(-x, -z)), math.hypot(x, z), y)


OVERHEAD = dict(g=cart(-2.0, 50.0, 3.0), b=(0, 118, 0))        # both hands above and behind the crown, the point up and back
LANDED = dict(g=cart(-1.0, 12.6, -19.0), b=(0, -22, 0))        # the blade on the centre line, its point in the ground 6.3 blocks ahead
PLANTED = dict(g=cart(-1.5, 16.0, -13.0), b=(0, -82, 180))       # stood on its point before him


def _kneel(m, t, ease="io", z0=0.0, y=-10.0, x=0.0, front=-6.5, back=11.0):
    """Down on the right knee: hips low, the right ankle behind on its toes, the left foot planted ahead."""
    m.k(t, ease, root=(x, y, z0), rf=(-4.2 + x, 0, z0 + back, 0, 60), lf=(4.6 + x, 0, z0 + front, -4, 0))


def _step(m, ch, t0, t1, to=None, lift=2.5):
    """A foot stays where it is until t0, then is picked up and set down at `to` (home, if not given) at t1."""
    cur = m.sample(ch, t0); to = np.array(m.default[ch] if to is None else to, float); mid = (cur + to) / 2; mid[1] = lift; mid[4] = 8.0
    m.k(t0, "lin", **{ch: cur}); m.k((t0 + t1) / 2.0, "io", **{ch: mid}); m.k(t1, "in", **{ch: to})


def _gs(m, t, off):
    """A grip position given from the right shoulder, as the body stands at tick t (key the body first): an arm's length is 11..19 units."""
    K = Move.kin; Mc = K.local("root", (0, 0, 0), m.sample("root", t)) @ K.local("waist", m.sample("waist", t)) @ K.local("chest", m.sample("chest", t))
    return cart(*(_pt(Mc, (-8.3, 33.4, 0.0)) + np.array(off, float)))


def _k1_windup(m):
    """Ticks 0..12 of K1, shared tick for tick with the feint K6b: the sword is dragged low behind his right, the body coils after it."""
    m.k(4, "io", root=(-0.5, -1.5, 0.5))
    m.k(11, "io", root=(-2.5, -5.0, 2.5), waist=(12, 30, -3), chest=(10, 34, -4))
    m.k(12, "lin", root=(-2.5, -5.1, 2.5), waist=(12, 30.5, -3), chest=(10, 35, -4))
    m.k(5, "io", lf=(4.5, 2.5, -4, -4, 10)); m.k(9, "in", lf=(5, 0, -8, -6, 0)); m.k(12, "lin", lf=(5, 0, -8, -6, 0))
    m.k(3, "io", rf=FOOT_R); m.k(8, "io", rf=(-6, 0, 4, 38, 0)); m.k(12, "lin", rf=(-6, 0, 4, 38, 0))
    m.sword(10, "io", g=(118, 15, 10.6), b=(168, -1, 15)); m.sword(12, "lin", g=(119, 15, 10.5), b=(170, -1, 18))
    m.k(10, "io", leftArm=(-66, 0, 16), leftForearm=(-24, 0, 0), leftHand=(0, 0, -20), leftFingers=(0, 0, -6))
    m.k(12, "lin", leftArm=(-67, 0, 16), leftForearm=(-25, 0, 0), leftHand=(0, 0, -20), leftFingers=(0, 0, -6))
    m.k(10, "io", jaw=(4, 0, 0)); m.k(12, "lin", jaw=(4, 0, 0))


def mv_k1():
    w, a, r = AUTHORED["k1"]; m = Move(w + a + r, w); _k1_windup(m); A = w
    # the held beat: still sinking a hair
    m.k(A, "lin", root=(-2.5, -5.5, 2.5), waist=(12, 32, -3), chest=(10, 37, -4), lf=(5, 0, -8, -6, 0), rf=(-6, 0, 4, 38, 0))
    m.sword(A, "lin", g=(120, 15, 10.4), b=(172, -1, 30))
    m.k(A, "lin", leftArm=(-68, 0, 16), leftForearm=(-26, 0, 0), jaw=(4, 0, 0))
    # the sweep: hips first, chest after, the arm last. Blade level at ~1.2 blocks for two thirds, then down to 0.6
    m.k(A + 2.5, "out", waist=(24, -22, 2)); m.k(A + 5, "lin", waist=(28, -34, 4))
    m.k(A + 3.5, "io", chest=(18, -26, 3)); m.k(A + 5, "lin", chest=(20, -34, 4))
    m.k(A + 3, "io", root=(0.5, -7.0, -3)); m.k(A + 5, "out", root=(2, -7.5, -5))
    m.sword(A + 3.2, "in15", g=(-2, 17.5, 10.0), b=(22, 0, 90)); m.sword(A + 4.2, "lin", g=(-26, 16, 5.6), b=(-30, -1, 90)); m.sword(A + 5, "lin", g=(-42, 15, 5.2), b=(-66, -1, 90))
    m.k(A + 5, "io", rf=(-5, 0, 6, 8, 30)); m.k(A + 5, "lin", lf=(5, 0, -8, -6, 0))
    m.k(A + 2, "lin", leftArm=(-40, 0, -10), leftForearm=(-40, 0, 0)); m.k(A + 5, "out", leftArm=(38, 0, -42), leftForearm=(-22, 0, 0), leftHand=(0, 0, 0), leftFingers=(0, 0, 30))
    m.k(A + 2, "out", jaw=(14, 0, 0))
    # follow-through: the blade wraps round his left, he is bowed over the front foot
    B = A + a
    m.sword(B + 4, "out", g=(-72, 13, 6.5), b=(-128, 3, 90)); m.sword(B + 10, "io", g=(-74, 13, 5.5), b=(-132, -3, 80))
    m.k(B + 4, "out", waist=(24, -38, 4), chest=(16, -38, 4), root=(2.6, -8.0, -6), leftArm=(52, 0, -50), leftForearm=(-30, 0, 0), rf=(-4.5, 0, 6.5, 0, 38))
    m.k(B + 10, "io", waist=(26, -36, 4), chest=(18, -35, 4), root=(2.6, -8.6, -6), leftArm=(40, 0, -40), leftForearm=(-36, 0, 0), jaw=(6, 0, 0))
    # the heavy way back up
    m.sword(B + 15, "io", g=(-40, 14, 9), b=(-70, -12, 40))
    m.k(B + 16, "io", waist=(14, -12, 2), chest=(10, -12, 2), root=(1, -4, -2.5))
    _step(m, "rf", B + 10, B + 16); _step(m, "lf", B + 16, B + 21)
    m.rest(B + r, "io")
    return m


def mv_k2():
    """The return cut, left to right and rising. Its wind-up drops into K1's last pose (so K1 -> K2 chains) and turns the wrist over."""
    w, a, r = AUTHORED["k2"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(5, "io", root=(2.6, -7.5, -5), waist=(24, -36, 4), chest=(16, -36, 4), lf=(5, 0, -8, -6, 0), rf=(-4.5, 0, 6.5, 0, 38), leftArm=(46, 0, -46), leftForearm=(-32, 0, 0))
    m.sword(5, "io", g=(-72, 13, 6.5), b=(-128, 0, 0)); m.k(2, "io", b=(-60, -8, 60))
    m.sword(A, "io", g=(-76, 13, 6.2), b=(-136, -2, -60))                           # the wrist rolls: the edge now faces the way back
    m.k(A, "io", root=(2.8, -8.4, -5), waist=(26, -40, 4), chest=(18, -40, 5), leftArm=(50, 0, -48), leftForearm=(-34, 0, 0), jaw=(5, 0, 0))
    m.k(A, "lin", lf=(5, 0, -8, -6, 0), rf=(-4.5, 0, 6.5, 0, 38))
    # the cut: up and across
    m.sword(A + 2, "in15", g=(-10, 17, 9.5), b=(-30, 5, -90)); m.sword(B, "lin", g=(62, 17, 15.5), b=(92, 12, -90))
    m.k(A + 2, "out", waist=(18, -5, 0)); m.k(B, "lin", waist=(6, 28, -2)); m.k(A + 3, "io", chest=(6, 4, 0)); m.k(B, "lin", chest=(-4, 30, -3))
    m.k(B, "io", root=(-1, -3.5, -1.5), rf=(-6, 0, 3, 30, 0), leftArm=(-30, 0, -30), leftForearm=(-50, 0, 0)); m.k(A + 2, "out", jaw=(14, 0, 0))
    # follow-through: the blade carries high over his right shoulder, he is pulled upright after it
    m.k(B + 4, "out", waist=(-2, 40, -3), chest=(-10, 40, -4), root=(-2.2, -1.5, 1), leftArm=(-58, 0, -4), leftForearm=(-56, 0, 0), lf=(5, 0, -7, -6, 0))
    m.k(B + 11, "io", waist=(0, 37, -3), chest=(-7, 36, -4), root=(-2.2, -2.4, 1), jaw=(5, 0, 0))
    m.sword(B + 4, "out", g=_gs(m, B + 4, (-6, 13, 3)), b=(150, 40, -90)); m.sword(B + 11, "io", g=_gs(m, B + 11, (-6, 11.5, 4)), b=(156, 33, -90))
    m.k(B + 19, "io", waist=(4, 14, 0), chest=(2, 12, 0), root=(-1, -1.5, 0.3), leftArm=(-14, 0, -6), leftForearm=(-18, 0, 0))
    m.sword(B + 19, "io", g=_gs(m, B + 19, (-10, -8, -8)), b=(60, 4, 0))
    _step(m, "rf", B + 13, B + 19); _step(m, "lf", B + 19, B + 25)
    m.rest(B + r, "io")
    return m


def _raise(m, t0, t1, tall=1.0):
    """From wherever the sword is to both hands overhead, the body stretched up and back after it."""
    tm = t0 + (t1 - t0) * 0.5
    m.k(t1, "io", waist=(-8 * tall, 0, 0), chest=(-15 * tall, 0, 0), head=(-18, 0, 0), root=(0, 0.3, 0.5), jaw=(3, 0, 0))
    m.sword(tm, "in", g=_gs(m, tm, (0, 2, -14)), b=(4, 44, 0)); m.sword(t1, "out", **OVERHEAD)


def _slam(m, t0, t1, reach=0.0, deep=1.0):
    """Overhead to the ground on the centre line in t1 - t0 ticks; the whole body folds onto it."""
    g = cart(-1.0, 12.6, -19.0 - reach)
    m.sword(t0 + (t1 - t0) * 0.45, "in", g=cart(-2.0, 43, -10 - reach * 0.5), b=(0, 58, 0)); m.sword(t1, "lin", g=g, b=(0, -22, 0))
    m.k(t1, "in", waist=(38 * deep, 0, 0), chest=(28 * deep, 0, 0), head=(6, 0, 0), root=(0, -7 * deep, -5 - reach), jaw=(16, 0, 0))
    m.k(t1 + 3, "out", root=(0, -8.6 * deep, -5.4 - reach), waist=(41 * deep, 0, 0)); m.k(t1 + 7, "io", root=(0, -7.6 * deep, -5 - reach), waist=(38 * deep, 0, 0), jaw=(7, 0, 0))
    m.sword(t1 + 7, "lin", g=g, b=(0, -22, 0))


def mv_k3():
    w, a, r = AUTHORED["k3"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(5, "io", root=(0, -2.5, 0), waist=(8, 4, 0), chest=(6, 6, 0)); m.k(3, "io", lgrip=0); m.k(8, "io", lgrip=1)
    m.sword(5, "io", g=cart(-8, 16, -6), b=(10, -6, 0))
    _raise(m, 5, 15)
    m.k(10, "io", lf=(3.6, 2.5, -4, 0, 8)); m.k(14, "in", lf=(3.8, 0, -7, -3, 0)); m.k(15, "io", rf=(-3.8, 0, 2.5, 14, 14))
    m.k(A, "io", waist=(-10, 0, 0), chest=(-19, 0, 0), head=(-24, 0, 0), root=(0, 0.6, 1.0), rf=(-3.8, 0, 2.5, 14, 18), lf=(3.8, 0, -7, -3, 0), jaw=(3, 0, 0))    # the held beat: still stretching
    m.sword(A, "io", g=cart(-2.0, 51, 4.0), b=(0, 125, 0))
    _slam(m, A, B)
    m.k(A + 1.2, "io", lf=(4.2, 3, -9, -3, -8)); m.k(A + 2.6, "in", lf=(4.4, 0, -11, -3, 0)); m.k(B, "io", rf=(-4, 0, 5, 8, 34))
    # stuck: two heaves that do not free it, a third that does
    for t in (B + 11, B + 18):
        m.k(t, "io", root=(0, -7.6, -5), chest=(28, 0, 0)); m.k(t + 3, "out", root=(0, -6.0, -3.2), chest=(20, 0, 0), head=(-6, 0, 0)); m.k(t + 6, "io", root=(0, -7.6, -5), chest=(28, 0, 0), head=(6, 0, 0))
    m.sword(B + 26, "lin", **LANDED)
    m.k(B + 26, "io", root=(0, -7.8, -5), waist=(38, 0, 0), chest=(28, 0, 0), lgrip=1, lf=(4.4, 0, -11, -3, 0), rf=(-4, 0, 5, 8, 34))
    m.sword(B + 30, "in", g=cart(-6, 16, -10), b=(12, -4, 0)); m.k(B + 30, "io", lgrip=0)
    _step(m, "rf", B + 26, B + 30); _step(m, "lf", B + 30, B + 34, lift=2.0)
    m.rest(B + r, "io")
    return m


THRUST_BACK = (-4.0, 9.7, 8.4)             # the grip drawn back beside the right hip, on the line the point will take
THRUST_SET = dict(root=(6.0, -6.8, 4.6), rf=(0.8, 0, 10, 14, 0), lf=(9.6, 0, -6, -4, 0))        # ...which he stands to the left of, sighting along the blade


def _line(m, t0, t1, p0, p1, ease="lin"):
    """The grip carried along a straight line (a key every half tick: the g channel is cylindrical, and would arc)."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    for i in range(1, int(round((t1 - t0) * 2)) + 1):
        t = t0 + i / 2.0; m.k(t, "lin", g=cart(*(p0 + (p1 - p0) * EASE[ease]((t - t0) / (t1 - t0)))))


def _thrust(m, A, a, r, wind=8.0):
    """The lunge itself (the server carries him forward): a deep drive off the back foot, the point level at 1.2 blocks, then the long skid."""
    B = A + a
    _line(m, A, A + 2.5, THRUST_BACK, (-3.0, 9.7, -35.0), "out"); m.k(A + 2.5, "lin", b=(-2, 0, 0)); m.sword(B, "lin", g=cart(-3.0, 9.7, -36.0), b=(-2, 0, 0))
    m.k(A + 1.6, "out", waist=(26, -24, 0)); m.k(B, "lin", waist=(29, -30, 0)); m.k(A + 2.2, "out", chest=(18, -26, 0)); m.k(B, "lin", chest=(21, -32, 0))
    m.k(A + 2.4, "out", root=(3, -7.5, -9)); m.k(B, "lin", root=(3, -8, -10))
    m.k(A + 1, "io", lf=(8.4, 3, -9, 0, -10)); m.k(A + 2.6, "in", lf=(7.4, 0, -15, 0, 0)); m.k(B, "lin", lf=(7.4, 0, -15, 0, 0))
    m.k(A + 2.4, "out", rf=(0.8, 0, 9.5, 10, 42)); m.k(B, "lin", rf=(0.8, 0, 10, 10, 46))
    m.k(A + 2.6, "out", leftArm=(58, 0, -34), leftForearm=(-18, 0, 0), leftHand=(0, 0, 0), leftFingers=(0, 0, 30)); m.k(B, "lin", leftArm=(62, 0, -38), leftForearm=(-16, 0, 0))
    m.k(A, "lin", wind=(0, 0, 0)); m.k(A + 1.5, "in", wind=(0, 0, wind)); m.k(B - 1, "lin", wind=(0, 0, wind)); m.k(B + 3, "out", wind=(0, 0, 0))
    m.k(A + 2, "out", jaw=(14, 0, 0))
    # the skid: the point drops and ploughs, the back foot is dragged up, he hangs over the front knee
    m.sword(B + 5, "out", g=cart(-3.5, 8.5, -33.0), b=(-4, -13, 0)); m.sword(B + 14, "io", g=cart(-4.5, 9.0, -30.0), b=(-2, -14, 0))
    m.k(B + 5, "out", waist=(36, -24, 2), chest=(26, -24, 2), root=(3, -9.0, -11), rf=(0.4, 0, 6.5, 6, 40), leftArm=(30, 0, -44), leftForearm=(-30, 0, 0))
    m.k(B + 14, "io", waist=(34, -20, 2), chest=(26, -18, 2), root=(2.6, -8.4, -10.5), leftArm=(16, 0, -30), leftForearm=(-40, 0, 0), jaw=(6, 0, 0))
    m.sword(B + 21, "io", g=cart(-8, 12, -14), b=(8, -16, 0))
    m.k(B + 21, "io", waist=(14, -8, 0), chest=(10, -6, 0), root=(1.2, -4, -5))
    _step(m, "rf", B + 15, B + 21); _step(m, "lf", B + 21, B + 27)
    m.rest(B + r, "io")


def mv_k4():
    w, a, r = AUTHORED["k4"]; m = Move(w + a + r, w); A = w
    # he steps off the line to his left and draws the sword back level beside the right hip, the blade already lying along the line; the left hand sights down it
    m.k(4, "io", root=(0.5, -1.5, 0.5)); m.k(13, "io", root=(5.8, -6, 4), waist=(14, 30, 0), chest=(8, 22, 0))
    m.k(2, "lin", lf=FOOT_L); m.k(5, "io", lf=(7, 2.5, -3, -2, -6)); m.k(8, "in", lf=(9.6, 0, -6, -4, 0))
    m.k(8, "lin", rf=FOOT_R); m.k(10.5, "io", rf=(-1.5, 2.5, 5, 10, 10)); m.k(13, "in", rf=THRUST_SET["rf"])
    m.sword(5, "io", g=cart(-10, 14, -3), b=(10, -6, 0)); m.sword(13, "io", g=cart(-4.4, 9.8, 7.4), b=(-2, 0, 0))
    m.k(13, "io", leftArm=(-84, 0, 14), leftForearm=(-6, 0, 0), leftHand=(-30, 0, -10), leftFingers=(0, 0, -10), jaw=(3, 0, 0))
    m.k(A, "io", waist=(15, 33, 0), chest=(9, 25, 0), leftArm=(-86, 0, 15), leftForearm=(-4, 0, 0), **THRUST_SET)
    m.sword(A, "io", g=cart(*THRUST_BACK), b=(-3, 0, 0))
    _thrust(m, A, a, r)
    return m


def mv_k6b():
    """The feint: K1's wind-up to the tick, then in the last six the point comes round to the front and he shifts left of the line it lies on."""
    w, a, r = AUTHORED["k6b"]; m = Move(w + a + r, w); _k1_windup(m); A = w
    m.sword(A - 1, "io", g=cart(-4.6, 9.8, 7.6), b=(3, 0, 0)); m.sword(A, "lin", g=cart(*THRUST_BACK), b=(-3, 0, 0)); m.k(15, "in", b=(96, -4, 20))
    m.k(A, "io", waist=(14, 33, -2), chest=(9, 30, -2), leftArm=(-84, 0, 14), leftForearm=(-8, 0, 0), jaw=(4, 0, 0), root=THRUST_SET["root"])
    m.k(14.5, "io", lf=(7.5, 2, -7, -5, 0)); m.k(17, "in", lf=THRUST_SET["lf"]); m.k(A, "lin", lf=THRUST_SET["lf"])
    m.k(13, "lin", rf=(-6, 0, 4, 38, 0)); m.k(15, "io", rf=(-3, 2, 7, 26, 6)); m.k(17, "in", rf=THRUST_SET["rf"]); m.k(A, "lin", rf=THRUST_SET["rf"])
    _thrust(m, A, a, r, wind=10.7)
    return m


def mv_k5():
    """The stomp: the left knee comes up high, he hangs on the right leg, and the whole weight goes down through the heel."""
    w, a, r = AUTHORED["k5"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(3, "io", root=(-1.5, -2.0, 0.3)); m.k(8, "out", root=(-3.4, 0.2, 1.2), waist=(-6, -6, -5), chest=(-10, -4, -4), head=(16, 0, 0))
    m.k(3, "io", lf=FOOT_L); m.k(8, "out", lf=(4.6, 17, -6, 0, -14)); m.k(A, "io", lf=(4.6, 19, -6.5, 0, -18), root=(-3.6, 0.5, 1.4), waist=(-8, -6, -6), chest=(-12, -4, -5), head=(18, 0, 0))
    m.k(8, "out", leftArm=(-24, 0, -62), leftForearm=(-46, 0, 0), leftFingers=(0, 0, 30)); m.k(A, "io", leftArm=(-28, 0, -68), leftForearm=(-48, 0, 0))
    m.sword(8, "out", g=_gs(m, 8, (-13, 2, -3)), b=(78, 56, 90)); m.sword(A, "io", g=_gs(m, A, (-13, 3, -3)), b=(80, 60, 90)); m.k(8, "io", jaw=(3, 0, 0))
    m.k(A + 1.7, "in3", lf=(4.8, 0, -7, 0, 0)); m.k(B, "lin", lf=(4.8, 0, -7, 0, 0))
    m.k(B, "in", root=(0.5, -6.5, -2.5), waist=(24, 4, 2), chest=(18, 2, 0), head=(4, 0, 0), leftArm=(18, 0, -34), leftForearm=(-30, 0, 0), jaw=(15, 0, 0))
    m.sword(B, "in", g=(88, 15, 16), b=(40, -8, 0))
    m.k(B + 3, "out", root=(0.6, -8.2, -2.8), waist=(28, 4, 2), chest=(21, 2, 0)); m.k(B + 8, "io", root=(0.5, -6.8, -2.5), waist=(24, 4, 2), chest=(17, 2, 0), jaw=(6, 0, 0))
    m.sword(B + 8, "io", g=(86, 15, 15), b=(36, -10, 0))
    _step(m, "lf", B + 10, B + 15)
    m.rest(B + r, "io")
    return m


def mv_k6():
    """The shoulder check: he turns side on, the left shoulder dropped and the arm folded under it, and drives through a guard."""
    w, a, r = AUTHORED["k6"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(8, "io", root=(0, -6, 3.5), waist=(18, 56, 0), chest=(12, 26, 16), leftArm=(-16, 0, 22), leftForearm=(-112, 0, 0), leftFingers=(0, 0, 40), leftThumb=(0, 0, -20))
    m.k(A, "io", root=(0, -7.5, 4.5), waist=(22, 60, 0), chest=(16, 28, 20), leftArm=(-16, 0, 24), leftForearm=(-116, 0, 0), jaw=(3, 0, 0))
    m.k(4, "io", lf=(3.4, 2, -2, 14, 0)); m.k(8, "in", lf=(3.2, 0, -5, 34, 0)); m.k(8, "io", rf=(-5, 0, 6.5, 62, 0)); m.k(A, "lin", lf=(3.2, 0, -5, 34, 0), rf=(-5, 0, 6.5, 62, 0))
    m.sword(8, "io", g=(140, 13, 13), b=(172, -12, 0)); m.sword(A, "io", g=(142, 13, 12.5), b=(176, -12, 0))
    # the drive: one long step, everything behind the shoulder
    m.k(A + 2.6, "out", root=(0, -8.5, -15)); m.k(B, "lin", root=(0, -8.6, -16))
    m.k(A + 2.6, "out", waist=(34, 66, 0), chest=(20, 26, 22)); m.k(B, "lin", waist=(35, 67, 0), chest=(20, 26, 23))
    m.k(A + 1.2, "io", lf=(3.2, 3, -11, 34, -8)); m.k(A + 2.6, "in", lf=(3.2, 0, -19, 36, 0)); m.k(B, "lin", lf=(3.2, 0, -19, 36, 0)); m.k(B, "out", rf=(-5, 0, -2, 62, 40))
    m.sword(B, "out", g=_gs(m, B, (-4, -13, 10)), b=(172, -20, 0)); m.k(A + 2, "out", jaw=(12, 0, 0))
    m.k(A, "lin", wind=(0, 0, 0)); m.k(A + 2, "lin", wind=(0, 0, 4)); m.k(B + 2, "out", wind=(0, 0, 0))
    # he overruns, catches himself on the front leg, and comes back heavily
    m.k(B + 4, "out", root=(0, -9.2, -18), waist=(38, 58, 0), chest=(22, 22, 16), rf=(-5, 0, -4, 50, 42)); m.k(B + 9, "io", root=(0, -8.2, -17), waist=(34, 50, 0), chest=(18, 20, 12), jaw=(6, 0, 0))
    m.sword(B + 4, "out", g=_gs(m, B + 4, (-4, -13, 8)), b=(168, -24, 0)); m.sword(B + 9, "io", g=_gs(m, B + 9, (-5, -13, 8)), b=(160, -22, 0))
    m.k(B + 9, "io", leftArm=(-10, 0, 6), leftForearm=(-70, 0, 0))
    m.k(B + 15, "io", root=(0, -3, -6), waist=(12, 20, 0), chest=(6, 8, 4))
    _step(m, "lf", B + 8, B + 13, to=(3.4, 0, -8, 10, 0)); _step(m, "rf", B + 12, B + 17); _step(m, "lf", B + 16, B + 20, lift=2.0)
    m.rest(B + r, "io")
    return m


def mv_k7():
    """Thorn burst: the sword stood on its point before him, driven in as he drops to a knee; he bears down on it for each of the three spikes."""
    w, a, r = AUTHORED["k7"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(2, "io", lgrip=0); m.k(7, "io", lgrip=1)
    m.sword(6, "io", g=cart(-2.5, 30, -12), b=(0, -70, 150)); m.sword(10.5, "io", g=cart(-1.5, 38, -12.5), b=(0, -84, 180)); m.sword(A, "in3", **PLANTED)
    m.k(6, "io", root=(0, -1, 0), waist=(4, 0, 0), chest=(2, 0, 0)); m.k(10.5, "io", root=(0, 0.4, 0.5), waist=(-5, 0, 0), chest=(-8, 0, 0), head=(-8, 0, 0))
    m.k(8, "io", rf=FOOT_R, lf=FOOT_L); m.k(10.5, "io", lf=(4.4, 1.5, -3, -2, 0))
    _kneel(m, A, "in"); m.k(A, "in", waist=(24, 0, 0), chest=(20, 0, 0), head=(14, 0, 0), jaw=(12, 0, 0), gaze=0.4)
    m.k(A + 3, "out", root=(0, -11.0, 0), waist=(28, 0, 0)); m.k(A + 7, "io", root=(0, -10, 0), waist=(24, 0, 0), jaw=(4, 0, 0))
    for t in (20, 40):
        t += A
        m.k(t - 4, "io", root=(0, -9.4, 0.4), waist=(18, 0, 0), chest=(12, 0, 0), head=(4, 0, 0), jaw=(4, 0, 0))
        m.k(t, "in", root=(0, -10.8, 0), waist=(28, 0, 0), chest=(22, 0, 0), head=(16, 0, 0), jaw=(13, 0, 0)); m.k(t + 7, "io", root=(0, -10, 0), waist=(24, 0, 0), chest=(20, 0, 0), head=(14, 0, 0), jaw=(4, 0, 0))
    m.sword(B, "lin", **PLANTED); m.k(B, "lin", lgrip=1, gaze=0.4, root=(0, -10, 0), waist=(24, 0, 0), chest=(20, 0, 0), head=(14, 0, 0))
    _kneel(m, B, "lin")
    # he drags it out and stands
    m.sword(B + 3, "io", **PLANTED); m.sword(B + 10, "io", g=cart(-2.5, 34, -12), b=(0, -78, 180)); m.k(B + 10, "io", root=(0, -5, 0), waist=(6, 0, 0), chest=(0, 0, 0), head=(0, 0, 0))
    m.k(B + 16, "io", root=(0, -1, 0), waist=(2, 0, 0)); m.sword(B + 16, "io", g=_gs(m, B + 16, (-6, -9, -11)), b=(8, -36, 40))
    m.k(B + 9, "io", lgrip=1); m.k(B + 14, "io", lgrip=0)
    _step(m, "rf", B + 9, B + 14); _step(m, "lf", B + 14, B + 19)
    m.rest(B + r, "io")
    return m


def mv_k8():
    """The King's Judgement: the sword raised before the crown in both hands, three overhead blows on three different beats, then the full turn."""
    w, a, r = AUTHORED["k8"]; m = Move(w + a + r, w); A = w; B = A + a; h1, h2, h3, sp = (A + t for t in K8_HITS)
    # the salute: point to the sky before his face, the cloak lifting as the crown takes light
    m.k(2, "io", lgrip=0); m.k(8, "io", lgrip=1)
    m.sword(10, "io", g=cart(-1.5, 29, -9.5), b=(0, 86, 0)); m.sword(26, "io", g=cart(-1.5, 37, -9), b=(0, 89, 0))
    m.k(10, "io", root=(0, -1.5, 0), waist=(5, 0, 0), chest=(4, 0, 0), head=(10, 0, 0)); m.k(26, "io", root=(0, 0.5, 0), waist=(-3, 0, 0), chest=(-7, 0, 0), head=(-10, 0, 0), jaw=(8, 0, 0))
    m.k(8, "lin", flare=0); m.k(26, "io", flare=34); m.k(A, "io", flare=46)
    m.k(8, "io", lf=(4.6, 0, -0.1, -8, 0), rf=(-4.6, 0, -0.1, 8, 0))
    m.sword(32, "in", g=cart(-3.5, 44, -6), b=(0, 100, 0)); m.sword(A, "out", g=cart(-2.0, 51, 4.0), b=(0, 124, 0))
    m.k(A, "io", root=(0, 0.6, 1.0), waist=(-10, 0, 0), chest=(-19, 0, 0), head=(-24, 0, 0), jaw=(4, 0, 0))
    m.k(30, "io", lf=(4.6, 2.5, -3, -4, 6)); m.k(35, "in", lf=(4, 0, -7, -3, 0)); m.k(A, "io", rf=(-4, 0, 2.5, 14, 16), lf=(4, 0, -7, -3, 0))
    # one: straight down off the held beat
    _slam(m, h1 - 3, h1); m.k(h1 - 3, "lin", waist=(-10, 0, 0), chest=(-19, 0, 0), root=(0, 0.6, 1.0), head=(-24, 0, 0)); m.sword(h1 - 3, "lin", g=cart(-2.0, 51, 4.0), b=(0, 124, 0))
    m.k(h1 - 2, "io", lf=(4.2, 2.5, -9, -3, -8)); m.k(h1 - 0.4, "in", lf=(4.4, 0, -11, -3, 0)); m.k(h1, "io", rf=(-4, 0, 5, 8, 34))
    m.k(h1, "out", flare=6)
    # two: a long heave, held at the top
    m.sword(h1 + 4, "lin", **LANDED); _raise(m, h1 + 4, h2 - 8, tall=1.25); m.k(h1 + 4, "io", root=(0, -7.6, -5), waist=(38, 0, 0), chest=(28, 0, 0), head=(6, 0, 0))
    m.k(h2 - 8, "io", rf=(-4, 0, 3, 10, 18)); m.k(h2 - 3, "io", root=(0, 0.8, 1.4), waist=(-12, 0, 0), chest=(-22, 0, 0), head=(-26, 0, 0), flare=22); m.sword(h2 - 3, "io", g=cart(-2.0, 51, 4.6), b=(0, 128, 0))
    _slam(m, h2 - 3, h2, deep=1.08); m.k(h2, "io", rf=(-4, 0, 5, 8, 36), flare=4)
    # three: snatched up and thrown straight back down
    m.sword(h2 + 3, "lin", **LANDED); _raise(m, h2 + 3, h3 - 3, tall=0.7); m.k(h2 + 3, "io", root=(0, -8, -5), waist=(40, 0, 0), chest=(30, 0, 0), head=(6, 0, 0))
    _slam(m, h3 - 3, h3, deep=1.12); m.k(h3 - 3, "io", flare=14); m.k(h3, "io", flare=0)
    # the turn: torn out of the ground to his right and wound up low, then all the way round at one block
    m.k(h3 + 4, "io", lgrip=1); m.k(h3 + 9, "io", lgrip=0)
    m.sword(h3 + 5, "lin", **LANDED); m.sword(h3 + 15, "io", g=(118, 15, 9.0), b=(160, -1, 70)); m.sword(sp, "io", g=(122, 15, 8.6), b=(172, 0, 88))
    m.k(h3 + 5, "io", root=(0, -7.8, -5), waist=(40, 0, 0), chest=(30, 0, 0), head=(6, 0, 0)); m.k(h3 + 15, "io", root=(-2.5, -6, 0), waist=(14, 32, -3), chest=(10, 36, -4), head=(0, 0, 0), jaw=(5, 0, 0))
    m.k(sp, "io", root=(-2.8, -6.8, 0.5), waist=(15, 36, -3), chest=(11, 40, -4))
    m.k(h3 + 15, "io", leftArm=(-66, 0, 14), leftForearm=(-28, 0, 0)); m.k(sp, "io", leftArm=(-70, 0, 14), leftForearm=(-28, 0, 0))
    m.k(h3 + 6, "io", lf=(4.4, 0, -11, -3, 0), rf=(-4, 0, 5, 8, 36)); m.k(h3 + 10, "io", rf=(-5, 2, 3, 20, 10)); m.k(h3 + 14, "in", rf=(-6, 0, 2, 36, 0)); m.k(h3 + 15, "io", lf=(5, 0, -7, -6, 0)); m.k(sp, "lin", lf=(5, 0, -7, -6, 0), rf=(-6, 0, 2, 36, 0))
    m.k(sp, "lin", spin=0); m.k(B, "in15", spin=-360)
    m.sword(sp + 4, "out", g=(70, 18, 8.2), b=(86, 0, 90)); m.sword(B, "lin", g=(50, 18, 8.2), b=(62, 0, 90))
    m.k(sp + 4, "out", waist=(20, 0, 0), chest=(14, -4, 0), root=(0, -6.5, 0), leftArm=(10, 0, -66), leftForearm=(-24, 0, 0)); m.k(B, "lin", waist=(20, -14, 0), chest=(14, -18, 0), root=(0, -6.5, 0))
    m.k(sp + 3, "io", lf=(5.5, 3, -3, -10, 8)); m.k(sp + 6, "io", lf=(5.5, 1, -2, -10, 4)); m.k(B, "io", lf=(5, 0, -5, -6, 0), rf=(-5, 0, 3, 20, 0)); m.k(sp + 5, "io", rf=(-5, 0, 2, 30, 26))
    m.k(sp + 1, "out", jaw=(18, 0, 0)); m.k(sp, "lin", flare=0); m.k(sp + 4, "out", flare=30); m.k(B + 6, "io", flare=0)
    # spent: the blade runs on into the ground at his left and he goes down on a knee over it
    m.sword(B + 5, "out", g=(-30, 15, 9), b=(-56, -16, 60)); m.sword(B + 10, "io", g=cart(1.5, 17.5, -13), b=(-14, -64, 0)); m.sword(B + 36, "lin", g=cart(1.5, 17.5, -13), b=(-14, -64, 0))
    m.k(B + 5, "out", waist=(26, -30, 0), chest=(18, -30, 0), root=(1, -7.5, -2), leftArm=(30, 0, -44), leftForearm=(-30, 0, 0))
    _kneel(m, B + 11, "io", z0=-1.0, y=-10.4); m.k(B + 11, "io", waist=(30, -6, 0), chest=(24, -4, 0), head=(14, 0, 0), gaze=0.3, jaw=(10, 0, 0)); m.k(B + 8, "io", lgrip=0); m.k(B + 13, "io", lgrip=1)
    for i, t in enumerate(range(B + 13, B + 34, 7)):                  # heaving for breath
        m.k(t, "io", root=(0, -10.4, -1), chest=(24, -4, 0), head=(14, 0, 0), jaw=(10, 0, 0)); m.k(t + 3.5, "io", root=(0, -9.7, -0.7), chest=(18, -4, 0), head=(10, 0, 0), jaw=(3, 0, 0))
    m.k(B + 36, "io", root=(0, -10.4, -1), waist=(30, -6, 0), chest=(24, -4, 0), head=(14, 0, 0), lgrip=1, gaze=0.3); _kneel(m, B + 36, "lin", z0=-1.0, y=-10.4)
    m.k(B + 43, "io", root=(0, -4, -0.5), waist=(10, 0, 0), chest=(6, 0, 0), head=(0, 0, 0))
    m.sword(B + 43, "io", g=_gs(m, B + 43, (-5, -9, -11)), b=(6, -40, 0)); m.k(B + 40, "io", lgrip=0)
    _step(m, "rf", B + 38, B + 44); _step(m, "lf", B + 44, B + 49)
    m.rest(B + r, "io")
    return m


def mv_kturn():
    """Someone is behind him: he looks over his right shoulder, drops the blade to his left and comes round to the right with a rising cut through his rear."""
    w, a, r = AUTHORED["kturn"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(6, "io", root=(1, -5, 0), waist=(14, -16, 0), chest=(10, -20, 0), head=(0, 60, 0), gaze=0.0, leftArm=(-30, 0, -30), leftForearm=(-50, 0, 0), jaw=(4, 0, 0))
    m.sword(6, "io", g=_gs(m, 6, (6, -15, -9)), b=(-46, -4, 0))
    m.k(6, "lin", spin=0); m.k(A, "in", spin=100); m.k(B, "lin", spin=205); m.k(B + 12, "out", spin=360)
    m.k(A, "io", root=(0, -6, 0), waist=(16, 10, 0), chest=(10, 4, 0), head=(0, 50, 0)); m.sword(A, "io", g=_gs(m, A, (2, -17, -11)), b=(-6, 0, -70))
    m.k(B, "lin", waist=(8, 26, -2), chest=(-2, 28, -3), root=(-1, -3.5, 0), head=(0, 20, 0), leftArm=(-34, 0, -34), leftForearm=(-46, 0, 0)); m.k(A + 1, "out", jaw=(14, 0, 0))
    m.sword(B, "lin", g=_gs(m, B, (-9, -13, -8)), b=(58, 10, -90))
    m.k(5, "io", lf=FOOT_L, rf=FOOT_R); m.k(9, "io", lf=(5, 3, -3, 10, 8)); m.k(A, "in", lf=(5, 0, -4, 0, 0)); m.k(A + 2, "io", rf=(-5, 2.5, 2, 10, 10)); m.k(B, "in", rf=(-6, 0, 3, 20, 0))
    m.k(B + 4, "out", waist=(0, 36, -3), chest=(-8, 36, -4), root=(-2, -2, 0.5), leftArm=(-56, 0, -6), leftForearm=(-54, 0, 0), gaze=1, head=(0, 0, 0))
    m.k(B + 10, "io", waist=(0, 34, -3), chest=(-6, 33, -4), root=(-2, -2.6, 0.5))
    m.sword(B + 4, "out", g=_gs(m, B + 4, (-6, 13, 3)), b=(140, 40, -90)); m.sword(B + 10, "io", g=_gs(m, B + 10, (-6, 11.5, 4)), b=(148, 33, -90))
    m.k(B + 6, "io", lf=(5, 2.5, -2, 0, 6)); m.k(B + 10, "in", lf=(4, 0, -1, 0, 0)); m.k(B + 13, "io", rf=(-5, 2, 1, 10, 6))
    m.k(B + 15, "io", waist=(4, 12, 0), chest=(2, 10, 0), root=(-1, -1.5, 0), leftArm=(-12, 0, -6), leftForearm=(-18, 0, 0), jaw=(4, 0, 0))
    m.sword(B + 15, "io", g=_gs(m, B + 15, (-10, -8, -8)), b=(60, 4, 0))
    m.rest(B + r, "io")
    return m


def mv_enter():
    """He has knelt here a long time, both hands on the sword stood in the ground. He looks up, draws it, and rises."""
    m = Move(60)
    K = dict(waist=(24, 0, 0), chest=(20, 0, 0), head=(26, 0, 0), gaze=0.0, lgrip=1, jaw=(0, 0, 0))
    m.k(0, "lin", **K); _kneel(m, 0, "lin"); m.sword(0, "lin", **PLANTED)
    m.k(8, "lin", **K); m.k(17, "io", head=(-4, 0, 0), gaze=1.0, chest=(16, 0, 0)); m.k(8, "lin", flare=0)
    m.sword(17, "lin", **PLANTED); _kneel(m, 17, "lin")
    m.k(22, "io", root=(0, -10.8, 0), waist=(28, 0, 0), chest=(22, 0, 0), jaw=(6, 0, 0)); m.sword(22, "lin", **PLANTED)      # he bears down before the pull
    m.sword(34, "io", g=cart(-2, 40, -12), b=(0, -80, 180)); m.k(34, "io", root=(0, -9, 0), waist=(4, 0, 0), chest=(-8, 0, 0), head=(-12, 0, 0), jaw=(10, 0, 0))
    m.k(34, "io", rf=(-4.2, 0, 11, 0, 60), lf=(4.6, 0, -6.5, -4, 0), lgrip=1)
    m.k(47, "io", root=(0, -1, -2.5), waist=(-4, 0, 0), chest=(-8, 0, 0)); m.k(41, "io", rf=(-4, 3, 6, 0, 30)); m.k(47, "in", rf=(-3.6, 0, -1.5, 0, 0)); m.k(40, "lin", flare=0); m.k(46, "out", flare=26); m.k(56, "io", flare=0)
    m.sword(44, "io", g=cart(-4, 44, -8), b=(0, -60, 150)); m.k(40, "io", lgrip=1); m.k(46, "io", lgrip=0)
    m.sword(52, "in", g=_gs(m, 52, (-6, -9, -11)), b=(10, -34, 40))
    m.k(52, "io", lf=(4.6, 0, -6.5, -4, 0)); m.k(56, "io", lf=(3.8, 2, -3, -2, 4))
    m.rest(60, "io")
    return m


def mv_collapse():
    """Stance broken: he drops onto the right knee, caught on the sword's point and the left hand, the head hung low before him. 20 ticks down, 20 up."""
    m = Move(40, 20)
    m.k(3, "out", waist=(-6, 0, 0), chest=(-12, 4, 0), head=(-14, 0, 0), root=(0, -0.5, 1.5), jaw=(16, 0, 0))
    _kneel(m, 12, "in", z0=-3.0, y=-10.6, front=-7.5); m.k(4, "io", rf=FOOT_R, lf=FOOT_L)
    m.sword(4, "io", g=(80, 15, 22), b=(40, 10, 0)); m.sword(12, "in", g=cart(-15, 3.8, -21), b=(50, -2, 90))
    m.k(12, "in", waist=(46, 0, -3), chest=(38, 0, 0), neck=(14, 0, 0), head=(18, 0, 4), gaze=0.0, jaw=(8, 0, 0))
    m.k(5, "io", leftArm=(-40, 0, -30), leftForearm=(-40, 0, 0)); m.k(12, "in", lreach=(11, 2.2, -19, 1)); m.k(5, "lin", lreach=(11, 2.2, -19, 0))
    m.k(14.5, "out", root=(0, -11.6, -3.4), waist=(50, 0, -3), chest=(42, 0, 0), head=(24, 0, 4)); m.k(20, "io", root=(0, -10.8, -3.2), waist=(48, 0, -3), chest=(40, 0, 0), head=(22, 0, 4), jaw=(5, 0, 0))
    m.sword(20, "lin", g=cart(-15, 3.8, -21), b=(50, -2, 90)); m.k(20, "lin", lreach=(11, 2.2, -19, 1)); _kneel(m, 20, "lin", z0=-3.0, y=-10.8, front=-7.5)
    # up again
    m.k(25, "io", root=(0, -11.4, -3.2), waist=(44, 0, 0), chest=(34, 0, 0), head=(4, 0, 0), gaze=1.0, jaw=(8, 0, 0)); m.k(26, "lin", lreach=(11, 2.2, -19, 1)); m.k(30, "io", lreach=(11, 2.2, -19, 0))
    m.sword(26, "lin", g=cart(-15, 3.8, -21), b=(50, -2, 90)); m.sword(34, "io", g=cart(-13, 18, -12), b=(24, -26, 20))
    m.k(34, "io", root=(0, -3, -1.5), waist=(10, 0, 0), chest=(4, 0, 0), neck=(0, 0, 0), leftArm=(-10, 0, -10), leftForearm=(-24, 0, 0)); _step(m, "rf", 28, 34); _step(m, "lf", 35, 39.5, lift=2.0)
    m.rest(40, "io")
    return m


def mv_phase():
    """Half his life gone: he kneels, sets his left hand in the rift of his breastplate and tears it open; then stands in the burst."""
    m = Move(50)
    _kneel(m, 10, "io", z0=0.0, y=-10.0); m.k(10, "io", waist=(14, 0, 0), chest=(8, 0, 0), head=(14, 0, 0), gaze=0.3)
    m.sword(10, "io", g=cart(-15.5, 22.5, -13), b=(26, -76, 180)); m.sword(28, "lin", g=cart(-15.5, 22.5, -13), b=(26, -76, 180))
    m.k(6, "io", leftArm=(-30, 0, 10), leftForearm=(-60, 0, 0)); m.k(8, "lin", lchest=(2.6, 32.2, -6.6, 0)); m.k(15, "io", lchest=(2.6, 32.2, -6.6, 1), leftFingers=(0, 0, 40), leftThumb=(0, 0, -20), leftHand=(0, -40, 0))
    m.k(19, "io", waist=(20, 0, 0), chest=(16, 0, 0), head=(22, 0, 0), jaw=(2, 0, 0), root=(0, -10.6, 0))                  # he gathers over it
    m.k(19, "lin", riftL=(0, 0, 0), riftR=(0, 0, 0), lchest=(2.6, 32.2, -6.6, 1))
    m.k(27, "in", riftL=(0, -50, -4), riftR=(0, 30, 3), lchest=(7.5, 32.6, -9.5, 1)); m.k(31, "out", riftL=(0, -44, -4), riftR=(0, 36, 3))
    m.k(27, "in", waist=(-4, -6, 0), chest=(-22, -10, 0), head=(-30, 6, 0), gaze=0.0, jaw=(28, 0, 0), root=(0, -9.4, 0.6)); m.k(19, "lin", flare=0); m.k(27, "in", flare=30)
    _kneel(m, 28, "lin", z0=0.6, y=-9.4)
    # the burst: up in one movement, arms thrown wide
    m.k(34, "out3", root=(0, 0.6, 0), waist=(-8, 0, 0), chest=(-20, 0, 0), head=(-22, 0, 0), flare=64); m.k(31, "io", rf=(-5, 3, 5, 10, 20)); m.k(34, "in", rf=(-6.4, 0, 1, 14, 0), lf=(6.2, 0, -1.5, -12, 0))
    m.k(29, "lin", lchest=(7.5, 32.6, -9.5, 1)); m.k(31, "io", lchest=(7.5, 32.6, -9.5, 0)); m.k(34, "out3", leftArm=(14, 0, -78), leftForearm=(-14, 0, 0), leftHand=(0, 0, 0), leftFingers=(0, 0, -10), leftThumb=(0, 0, 0))
    m.sword(34, "out3", g=_gs(m, 34, (-15, 2, 0)), b=(92, 55, 90))
    m.k(40, "io", root=(0, 0.2, 0), chest=(-16, 0, 0), head=(-16, 0, 0), jaw=(20, 0, 0), flare=50, leftArm=(10, 0, -70), riftL=(0, -40, -3), riftR=(0, 32, 2)); m.sword(40, "io", g=_gs(m, 40, (-15, 0, 0.5)), b=(94, 48, 90))
    _step(m, "lf", 41, 45, lift=2.0); _step(m, "rf", 45, 49, lift=2.0)
    m.rest(50, "io")
    return m


def mv_parried():
    """Three parries: the sword is beaten out wide of him and the whole king rocks back off it."""
    m = Move(40)
    m.k(3, "out3", waist=(-10, 16, -3), chest=(-16, 30, -6), head=(-12, -10, 6), root=(-1, -1, 4), leftArm=(-52, 0, -44), leftForearm=(-40, 0, 0), leftFingers=(0, 0, -10), jaw=(20, 0, 0))
    m.k(9, "io", waist=(-7, 12, -2), chest=(-10, 24, -4), head=(-4, 0, 3), root=(-1.5, -2.5, 6), leftArm=(-36, 0, -50), leftForearm=(-30, 0, 0))
    m.sword(3, "out3", g=_gs(m, 3, (-13, 5, 4)), b=(150, 34, 0)); m.sword(9, "io", g=_gs(m, 9, (-13, 3, 5)), b=(160, 22, 0))
    m.k(1, "lin", rf=FOOT_R); m.k(4, "io", rf=(-5, 3, 5, 14, -6)); m.k(7, "in", rf=(-5.5, 0, 9, 22, 0)); m.k(9, "io", lf=(3.6, 0, -0.1, 0, 0)); m.k(13, "io", lf=(4, 2, 2.5, 0, 6)); m.k(16, "in", lf=(4, 0, 4, 0, 0))
    m.k(20, "io", waist=(10, 14, 0), chest=(8, 16, 0), head=(6, 0, 0), root=(-1.5, -5, 6.5), leftArm=(-10, 0, -20), leftForearm=(-30, 0, 0), jaw=(8, 0, 0))    # he sags, the point drops
    m.sword(20, "io", g=_gs(m, 20, (-12, -7, 1)), b=(136, -6, 0))
    m.sword(30, "io", g=(96, 14, 15), b=(60, -18, 0)); m.k(30, "io", waist=(4, 4, 0), chest=(4, 4, 0), root=(-0.5, -2, 3), rf=(-5.5, 0, 9, 22, 0), lf=(4, 0, 4, 0, 0))
    m.k(33, "io", rf=(-4, 2, 4, 8, 4)); m.k(36, "io", lf=(3.8, 1.5, 2, 0, 0))
    m.rest(40, "io")
    return m


def mv_death():
    """The collapse entity's six seconds: struck, down onto both knees, the sword lets go of him, he sways, and falls on his face."""
    m = Move(120); m.keep = True
    m.k(5, "out", waist=(-6, 6, 0), chest=(-14, 10, 0), head=(-20, 0, 6), root=(0, -0.5, 1.5), jaw=(22, 0, 0), leftArm=(-20, 0, -24), leftForearm=(-30, 0, 0))
    m.k(12, "io", waist=(6, 0, 0), chest=(6, 0, 0), head=(4, 0, 0), root=(0, -2, 0.5))
    m.k(10, "lin", rf=FOOT_R, lf=FOOT_L); m.k(22, "in", rf=(-4.2, 0, 10, 0, 60)); m.k(22, "lin", lf=(4.6, 0, -4, -4, 0)); m.k(34, "in", lf=(4.4, 0, 10.5, 0, 60))
    m.k(22, "in", root=(-1, -8, -0.5), waist=(20, 0, -4), chest=(14, 0, 0)); m.k(25, "out", root=(-1, -9, -0.5)); m.k(34, "in", root=(0, -10.3, -1.5), waist=(16, 0, 0), chest=(16, 0, 0), head=(18, 0, 0), jaw=(8, 0, 0))
    m.k(37, "out", root=(0, -11.2, -1.5), waist=(24, 0, 0)); m.k(46, "io", root=(0, -10.5, -1.2), waist=(12, 0, 3), chest=(18, 0, 2), head=(26, 0, 4), gaze=0.0)
    m.k(34, "io", leftArm=(-4, 0, -8), leftForearm=(-10, 0, 0), leftFingers=(0, 0, 10))
    # the sword: the arm goes slack, the point finds the ground, the hand opens and it topples away to his right
    m.sword(22, "io", g=(84, 14, 18), b=(40, -30, 0)); m.sword(34, "io", g=cart(-13, 13, -4), b=(30, -34, 0))
    m.k(34, "step", loose=0); m.k(34.5, "step", loose=1); m.k(34, "step", dg=cart(-13, 13, -4), db=(30, -34, 0))
    m.k(46, "in", dg=cart(-17, 1.6, -3), db=(58, -1, 84)); m.k(49, "out", dg=cart(-17.5, 2.6, -3), db=(60, 1, 86)); m.k(52, "in", dg=cart(-18, 1.4, -3), db=(61, 0, 88))
    m.sword(44, "io", g=cart(-11, 9, 1), b=(20, -60, 0)); m.sword(118, "lin", g=cart(-11, 9, 1), b=(20, -60, 0))
    # he sways there
    m.k(60, "io", waist=(8, 0, -4), chest=(22, 0, -3), head=(30, 0, -4), root=(0.6, -10.5, -1.0)); m.k(74, "io", waist=(4, 0, 2), chest=(16, 0, 2), head=(24, 0, 2), root=(-0.3, -10.4, -0.6), jaw=(3, 0, 0))
    # and goes over
    m.k(80, "io", waist=(-2, 0, 0), chest=(10, 0, 0), root=(0, -10.3, 0))
    m.k(96, "in", root=(0, -17.6, -7.5), waist=(52, 0, 0), chest=(34, 0, 0), neck=(-10, 0, 0), head=(-14, 40, 0), jaw=(10, 0, 0)); m.k(99, "out", root=(0, -16.6, -7.5), waist=(49, 0, 0)); m.k(103, "in", root=(0, -17.8, -7.6), waist=(53, 0, 0), chest=(35, 0, 0), head=(-10, 46, 0), jaw=(2, 0, 0))
    m.k(80, "lin", rf=(-4.2, 0, 10, 0, 60), lf=(4.4, 0, 10.5, 0, 60)); m.k(96, "in", rf=(-4.6, 0, 12.5, 8, 84), lf=(5.2, 0, 12.5, -12, 84))
    m.k(80, "io", leftArm=(-20, 0, -10), leftForearm=(-20, 0, 0)); m.k(96, "in", leftArm=(-150, 0, -24), leftForearm=(-30, 0, 0), leftFingers=(0, 0, 20)); m.k(103, "io", leftArm=(-156, 0, -28), leftForearm=(-24, 0, 0))
    m.k(80, "lin", flare=0); m.k(92, "io", flare=40); m.k(104, "io", flare=0); m.k(88, "lin", flat=0); m.k(99, "io", flat=1)
    return m


# ---- the grab
def _kg_common(m):
    """The grab up to the tick of the catch (A + KG_CATCH): kg and kg_hold are the same to here, every channel pinned on that tick."""
    A = AUTHORED["kg"][0]; C = A + KG_CATCH
    # the tell: he sinks, wide, the open left hand drawn back at the hip, the sword trailing out to his right
    m.k(5, "io", root=(0.4, -3.5, 1.5), waist=(6, -10, 0), chest=(4, -8, 0)); m.k(13, "io", root=(0.8, -8.5, 3.5), waist=(12, -22, 0), chest=(8, -18, 0), jaw=(6, 0, 0))
    m.k(A, "io", root=(0.8, -9.2, 4.0), waist=(13, -25, 0), chest=(9, -21, 0), jaw=(8, 0, 0))
    m.k(1, "lin", rf=FOOT_R); m.k(4, "io", rf=(-5, 2.5, -3, 6, -6)); m.k(7, "in", rf=(-6, 0, -6, 10, 0)); m.k(C, "lin", rf=(-6, 0, -6, 10, 0))
    m.k(7, "lin", lf=FOOT_L); m.k(9.5, "io", lf=(6, 2, 2, -20, 6)); m.k(12, "in", lf=(7, 0, 5, -30, 0)); m.k(A, "lin", lf=(7, 0, 5, -30, 0))
    m.k(3, "lin", lreach=(11, 16, -1, 0)); m.k(8, "io", lreach=(15, 15, 1, 1)); m.k(13, "io", lreach=(17.5, 14.5, 6, 1)); m.k(A, "io", lreach=(18, 14.2, 7.5, 1))
    m.k(10, "io", leftHand=(0, 0, 0), leftFingers=(0, 0, -24), leftThumb=(0, 0, 26)); m.k(A, "lin", leftHand=(0, 0, 0), leftFingers=(0, 0, -30), leftThumb=(0, 0, 30))
    m.sword(6, "io", g=_gs(m, 6, (-11, -9, -6)), b=(60, -24, 40)); m.sword(13, "io", g=_gs(m, 13, (-14, -8, 0)), b=(108, -14, 90)); m.sword(A, "io", g=_gs(m, A, (-14.5, -7.5, 1)), b=(114, -12, 90))
    m.k(A, "lin", wind=(0, 0, 0), flare=0, head=(0, 0, 0), gaze=1.0, elbow=0, leftArm=(0, 0, 0), leftForearm=(0, 0, 0))
    # the snatch: the whole left side goes forward behind the hand
    m.k(A + 1, "in", lreach=(9, 13.5, -12, 1)); m.k(A + 2, "lin", lreach=(1.5, 11, -31, 1)); m.k(C, "out", lreach=(0, 10.6, -36.5, 1))
    m.k(A + 1.5, "lin", leftFingers=(0, 0, -30), leftThumb=(0, 0, 30)); m.k(C, "in", leftFingers=(0, 0, 58), leftThumb=(0, 0, -34), leftHand=(0, 0, 0))
    m.k(C, "lin", root=(0, -9.6, -10.5), waist=(22, 24, 0), chest=(14, 26, 0), jaw=(20, 0, 0))
    m.k(A + 1, "io", lf=(5.5, 3, -6, -6, -10)); m.k(A + 2.5, "in", lf=(4.6, 0, -17, 0, 0)); m.k(C, "lin", lf=(4.6, 0, -17, 0, 0))
    m.sword(C, "out", g=_gs(m, C, (-12, -10, 6)), b=(150, -16, 90))
    m.k(C, "in", wind=(0, 0, 9))
    for n in list(m.ch): m.k(C, "lin", **{n: m.sample(n, C)})
    return A, C


def mv_kg():
    """The grab: a red, unblockable tell unlike anything else he does, then the left hand shot out along the line at chest height."""
    w, a, r = AUTHORED["kg"]; m = Move(w + a + r, w); A, C = _kg_common(m); B = A + a
    m.k(B, "lin", lreach=(0, 10.4, -37.2, 1), root=(0, -9.8, -11.2), waist=(24, 26, 0), chest=(16, 28, 0), rf=(-6, 0, -6, 10, 14), wind=(0, 0, 6))
    # nothing in the hand: it carries him on a half step, he catches himself, and comes back up
    m.k(B + 5, "out", root=(0.5, -10.4, -15), waist=(36, 30, 0), chest=(24, 34, 0), head=(8, 0, 0), jaw=(10, 0, 0), wind=(0, 0, 0))
    m.k(B + 2, "lin", lreach=(0, 10.4, -37.2, 1)); m.k(B + 6, "io", lreach=(-5, 9, -36, 1)); m.k(B + 10, "io", lreach=(-5, 11, -30, 0))
    m.k(B + 10, "io", leftArm=(-20, 0, -8), leftForearm=(-50, 0, 0), leftFingers=(0, 0, 50)); m.k(B + 16, "io", leftArm=(4, 0, -8), leftForearm=(-24, 0, 0), leftFingers=(0, 0, 14), leftThumb=(0, 0, -6))
    _step(m, "rf", B + 1, B + 6, to=(-5, 0, -21, 4, 0), lift=2.0)
    m.sword(B + 6, "io", g=_gs(m, B + 5, (-12, -9, 6)), b=(140, -24, 90))
    m.k(B + 12, "io", root=(0.3, -8, -14), waist=(26, 12, 0), chest=(18, 12, 0), head=(0, 0, 0)); m.sword(B + 13, "io", g=_gs(m, B + 12, (-10, -12, -2)), b=(60, -10, 40))
    m.k(B + 18, "io", root=(0, -3.5, -8), waist=(8, 2, 0), chest=(6, 2, 0), jaw=(4, 0, 0)); m.sword(B + 19, "io", g=_gs(m, B + 18, (-6, -10, -10)), b=(14, -26, 0))
    _step(m, "lf", B + 11, B + 16); _step(m, "rf", B + 16, B + 21)
    m.rest(B + r, "io")
    return m


def mv_kg_hold():
    """He has someone: lifted one-handed to his eye, looked at, cocked back over the shoulder, and thrown down in front of him."""
    m = Move(AUTHORED["kg"][0] + KG_CATCH + 56); A, C = _kg_common(m); m.start = C; T = lambda t: C + t
    # 0..10 the lift
    m.k(T(4), "io", lreach=(0.5, 22, -34, 1)); m.k(T(10), "out", lreach=(2.5, 47.5, -17, 1))
    m.k(T(10), "io", root=(0, -1.8, -10.5), waist=(-5, 12, 0), chest=(-9, 14, 0), head=(-6, 0, 0), jaw=(6, 0, 0), wind=(0, 0, 0))
    m.k(T(10), "io", rf=(-6, 0, -6, 10, 0), lf=(4.6, 0, -17, 0, 0), leftFingers=(0, 0, 58), leftThumb=(0, 0, -34))
    m.sword(T(10), "io", g=_gs(m, T(10), (-10, -13, 1)), b=(70, -22, 40))
    # 10..22 held at his eye; the crowned head comes in to look
    m.k(T(16), "io", lreach=(2.5, 47.0, -15.5, 1), root=(0, -1.6, -11.5), waist=(0, 12, 0), chest=(2, 14, 0), head=(6, -8, -9), gaze=0.7, jaw=(16, 0, 0))
    m.k(T(22), "io", lreach=(2.5, 47.6, -16, 1), root=(0, -1.8, -11), waist=(-1, 12, 0), chest=(0, 14, 0), head=(8, -10, -10), gaze=0.7, jaw=(4, 0, 0))
    m.sword(T(22), "io", g=_gs(m, T(22), (-10.5, -12.5, 2)), b=(76, -20, 40))
    # 22..30 cocked back over the left shoulder
    m.k(T(30), "io", lreach=(9.5, 50.5, 2.0, 1), root=(0, -2.6, -7.5), waist=(-9, -22, 0), chest=(-13, -26, 0), head=(-4, 0, 0), gaze=1.0, jaw=(10, 0, 0))
    m.k(T(26), "io", rf=(-6, 0, -6, 10, 0)); m.k(T(30), "io", lf=(4.6, 0, -17, 0, -6))
    m.sword(T(30), "io", g=_gs(m, T(30), (-8, -12, -9)), b=(20, -22, 0))
    # 30..33 the throw: released at 31, high; the hand goes on down to the ground ahead
    m.k(T(31), "in", lreach=(6.5, 49, -11, 1)); m.k(T(32), "lin", lreach=(3.5, 33, -30, 1)); m.k(T(33), "out", lreach=(2, 13, -37, 1))
    m.k(T(30.5), "lin", leftFingers=(0, 0, 58), leftThumb=(0, 0, -34)); m.k(T(31.5), "lin", leftFingers=(0, 0, -26), leftThumb=(0, 0, 28))
    m.k(T(33), "in", root=(0, -8.2, -12.5), waist=(34, 24, 0), chest=(24, 28, 0), head=(4, 0, 0), jaw=(26, 0, 0), rf=(-6, 0, -6, 10, 30), lf=(4.6, 0, -17, 0, 0))
    m.sword(T(33), "in", g=_gs(m, T(33), (-11, -4, 11)), b=(150, 10, 0)); m.k(T(30), "lin", wind=(0, 0, 0)); m.k(T(32), "in", wind=(0, 0, 9)); m.k(T(36), "out", wind=(0, 0, 0))
    # 33..56 he hangs over the throw, then straightens and steps back to his stance
    m.k(T(37), "out", root=(0, -9.0, -13), waist=(38, 26, 0), chest=(27, 30, 0), jaw=(12, 0, 0)); m.k(T(35), "lin", lreach=(2, 11, -36, 1)); m.k(T(40), "io", lreach=(3, 12, -30, 0))
    m.k(T(40), "io", leftArm=(-24, 0, -10), leftForearm=(-30, 0, 0), leftFingers=(0, 0, 0), leftThumb=(0, 0, 0)); m.sword(T(38), "out", g=_gs(m, T(37), (-12, -6, 9)), b=(144, -8, 0))
    m.k(T(45), "io", root=(0, -4.5, -10), waist=(12, 6, 0), chest=(8, 6, 0), head=(0, 0, 0), jaw=(4, 0, 0)); m.sword(T(46), "io", g=_gs(m, T(45), (-8, -11, -7)), b=(30, -24, 0))
    _step(m, "rf", T(38), T(43), to=(-3.8, 0, -8, 4, 0), lift=2.0); _step(m, "lf", T(43), T(48)); _step(m, "rf", T(48), T(53))
    m.k(T(51), "io", root=(0, -1, -2), waist=(3, 0, 0), chest=(2, 0, 0))
    m.rest(T(56), "io")
    return m


# ---- the dodges (the server slides him; the root stays over the entity)
def mv_dodge_back():
    """A heavy hop back: off both feet, the cloak and tabard flung forward, the sword dragged; knees deep on landing."""
    m = Move(12)
    m.k(1.5, "out", root=(0, -3.2, 0), waist=(14, 0, 0), chest=(8, 0, 0)); m.k(3.5, "out", root=(0, 3.6, 0), waist=(20, 0, 0), chest=(12, 0, 0), jaw=(10, 0, 0))
    m.k(5.5, "in", root=(0, -1.6, 0), waist=(22, 0, 0), chest=(14, 0, 0)); m.k(7, "out", root=(0, -6.6, 0), waist=(30, 0, 0), chest=(18, 0, 0), head=(4, 0, 0), jaw=(16, 0, 0))
    m.k(1.5, "lin", lf=FOOT_L, rf=FOOT_R); m.k(3.5, "out", lf=(4.2, 7.0, -7.0, -4, 18), rf=(-4.2, 5.6, -3.5, 6, 10)); m.k(5.5, "in", lf=(5.0, 0, -3.2, -10, 0), rf=(-5.0, 0, 3.0, 16, 0))
    m.k(7, "lin", lf=(5.0, 0, -3.2, -10, 0), rf=(-5.0, 0, 3.0, 16, 0))
    m.k(0, "lin", wind=(0, 0, 0)); m.k(2, "io", wind=(0, 0, -10)); m.k(5.5, "lin", wind=(0, 0, -8)); m.k(8, "out", wind=(0, 0, 0))
    m.sword(3.5, "out", g=_gs(m, 3.5, (-5, -9, -12)), b=(8, -34, 0)); m.sword(7, "io", g=_gs(m, 7, (-6, -5, -13)), b=(10, -27, 0))
    m.k(3.5, "out", leftArm=(-56, 0, -22), leftForearm=(-22, 0, 0), leftFingers=(0, 0, -14)); m.k(7, "io", leftArm=(-34, 0, -30), leftForearm=(-40, 0, 0))
    m.rest(12, "io"); m.k(9.5, "lin", root=(0, -1.5, 0))          # (the hips come up ahead of the legs straightening, so the feet stay on the ground)
    return m


def _dodge_side(s):
    """s = +1: a sidestep to his left; -1: to his right. He leans out of the line and pivots to keep his front, and the sword, to where he was."""
    m = Move(12); lead, trail = ("lf", "rf") if s > 0 else ("rf", "lf"); hl, ht = 3.42 * s, -3.42 * s
    m.k(1.5, "out", root=(0, -2.8, 0), waist=(6, 4 * s, -4 * s), chest=(4, 4 * s, -2 * s))
    m.k(4, "io", root=(0, -1.2, 0), waist=(8, 12 * s, 11 * s), chest=(6, 14 * s, 9 * s), jaw=(8, 0, 0))
    m.k(7, "io", root=(0, -5.6, 0), waist=(12, 18 * s, 13 * s), chest=(8, 20 * s, 8 * s), jaw=(12, 0, 0))
    m.k(1, "lin", **{lead: m.default[lead]}); m.k(3, "out", **{lead: (hl + 4.5 * s, 3.2, -1.0, -16 * s, -8)}); m.k(5, "in", **{lead: (hl + 4.0 * s, 0, -2.0, -22 * s, 0)}); m.k(7, "lin", **{lead: (hl + 4.0 * s, 0, -2.0, -22 * s, 0)})
    m.k(3.5, "lin", **{trail: m.default[trail]}); m.k(5.2, "io", **{trail: (ht + 2.6 * s, 2.6, 1.5, 6 * s, 10)}); m.k(7, "in", **{trail: (ht + 3.2 * s, 0, 2.6, 10 * s, 0)})
    m.k(1, "lin", wind=(0, 0, 0)); m.k(3, "in", wind=(10 * s, 0, 0)); m.k(5.5, "lin", wind=(9 * s, 0, 0)); m.k(8, "out", wind=(0, 0, 0))
    if s > 0:      # the line is now to his right: the sword stands up on that side, the left arm out for balance
        m.sword(4, "out", g=_gs(m, 4, (-3, -11, -12)), b=(18, 50, -30)); m.sword(7, "io", g=_gs(m, 7, (-4, -9, -12)), b=(26, 58, -40))
        m.k(4, "out", leftArm=(-8, 0, -46), leftForearm=(-26, 0, 0)); m.k(7, "io", leftArm=(-16, 0, -34), leftForearm=(-40, 0, 0))
    else:          # the line is now to his left: the blade is laid across his front, the left hand comes up behind it
        m.sword(4, "out", g=_gs(m, 4, (2, -10, -13)), b=(-36, 40, 40)); m.sword(7, "io", g=_gs(m, 7, (3, -8, -13)), b=(-44, 48, 50))
        m.k(4, "out", leftArm=(-36, 0, -10), leftForearm=(-50, 0, 0)); m.k(7, "io", leftArm=(-44, 0, -6), leftForearm=(-64, 0, 0))
    m.rest(12, "io"); m.k(9.5, "lin", root=(0, -1.3, 0))
    return m


def mv_dodge_left(): return _dodge_side(1)
def mv_dodge_right(): return _dodge_side(-1)


def mv_k8_roar():
    """The opening of the King's Judgement: the sword driven point down before him in both hands, the head thrown back, the rift bursting wide, the crown shaking."""
    m = Move(30); up = cart(-1.5, 31.6, -13.0)
    m.sword(3, "io", g=cart(-4, 37, -11), b=(4, -52, 120)); m.sword(7, "in", g=up, b=(0, -82, 180)); m.sword(23, "lin", g=up, b=(0, -82, 180))
    m.k(2, "lin", lgrip=0); m.k(6, "io", lgrip=1); m.k(22, "lin", lgrip=1); m.k(25, "io", lgrip=0)
    m.k(4, "io", root=(0, 0.6, 0), waist=(-2, 0, 0), chest=(-4, 0, 0)); m.k(7, "in", root=(0, -3.6, 0), waist=(10, 0, 0), chest=(8, 0, 0), head=(10, 0, 0), gaze=0.0, jaw=(4, 0, 0))
    m.k(9, "out", root=(0, -4.4, 0), waist=(12, 0, 0), chest=(10, 0, 0), head=(14, 0, 0))
    m.k(13, "out3", root=(0, -2.6, 0.6), waist=(-5, 0, 0), chest=(-20, 0, 0), head=(-30, 0, 0), jaw=(34, 0, 0))
    m.k(22, "lin", root=(0, -2.4, 0.8), waist=(-6, 0, 0), chest=(-22, 0, 0), head=(-32, 0, 0), jaw=(30, 0, 0))
    m.k(6, "io", lf=(5.2, 0, -0.1, -10, 0), rf=(-5.2, 0, -0.1, 10, 0)); m.k(22, "lin", lf=(5.2, 0, -0.1, -10, 0), rf=(-5.2, 0, -0.1, 10, 0))
    m.k(9, "lin", riftL=(0, 0, 0), riftR=(0, 0, 0), flare=0); m.k(13, "out3", riftL=(0, -54, -5), riftR=(0, 46, 4), flare=58)
    m.k(22, "lin", riftL=(0, -50, -4), riftR=(0, 42, 4), flare=44)
    for t in range(10, 24):                               # the crown: every thorn on its own beat, the head trembling under it
        amp = min(1.0, (t - 9) / 3.0, (24 - t) / 2.0)
        for i in range(12): m.k(t, "lin", **{f"crown{i}": (amp * 7 * math.sin(t * 2.4 + i * 1.9), 0, amp * 7 * math.sin(t * 2.9 + i * 2.6 + 1))})
        if 13 < t < 22: m.k(t, "lin", head=(-31 + 2.0 * math.sin(t * 2.6), 2.4 * math.sin(t * 3.1 + 1), 1.6 * math.sin(t * 2.2)), jaw=(32 + 3 * math.sin(t * 2.8), 0, 0))
    m.k(24, "lin", **{f"crown{i}": (0, 0, 0) for i in range(12)})
    m.sword(26, "io", g=cart(-4, 36, -11), b=(4, -60, 130))
    m.rest(30, "io")
    return m


# ---- the light chain: one hand, fast, written at the pace it is played (the server carries him a block forward with each)
def mv_kl1():
    """Right to left, level, at a man's chest: the opening cut."""
    w, a, r = TIMING["kl1"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(A - 1, "out", root=(0, -4.2, 0), waist=(8, 24, -2), chest=(6, 28, -3), jaw=(4, 0, 0)); m.k(A, "lin", root=(0, -4.6, 0), waist=(8, 26, -2), chest=(6, 31, -3))
    m.sword(A - 1, "out", g=(98, 14.5, 11.6), b=(138, 2, 30)); m.sword(A, "lin", g=(102, 14.5, 11.4), b=(146, 2, 34))
    m.k(1, "lin", lf=FOOT_L); m.k(2.5, "io", lf=(3.8, 2.2, -2.5, -3, 8)); m.k(4, "in", lf=(4.0, 0, -4.5, -4, 0)); m.k(B, "lin", lf=(4.0, 0, -4.5, -4, 0))
    m.k(A, "io", leftArm=(-44, 0, 12), leftForearm=(-28, 0, 0))
    m.sword(A + 1.6, "in15", g=(-2, 14.5, 11.0), b=(20, 0, 90)); m.sword(A + 2.4, "lin", g=(-24, 14, 10.6), b=(-28, 0, 90)); m.sword(B, "lin", g=(-40, 13.5, 10.2), b=(-60, -1, 90))
    m.k(A + 1.5, "out", waist=(18, -12, 2)); m.k(B, "lin", waist=(22, -24, 3)); m.k(A + 2, "io", chest=(13, -16, 2)); m.k(B, "lin", chest=(16, -27, 3))
    m.k(B, "out", root=(0, -6.2, 0), rf=(-3.6, 0, 0.6, 4, 22), leftArm=(30, 0, -36), leftForearm=(-24, 0, 0), jaw=(12, 0, 0))
    # the blade runs on a hand's breadth and is already coming home
    m.sword(B + 1, "out", g=(-50, 13.5, 10.2), b=(-76, -2, 84)); m.k(B + 1, "out", waist=(21, -27, 3), chest=(15, -29, 3), root=(0, -6.0, 0))
    _step(m, "lf", B + 3, B + 6, lift=1.8)
    m.rest(B + r, "io")
    return m


def mv_kl2():
    """The backhand: from low at his left, rising left to right."""
    w, a, r = TIMING["kl2"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(A - 1, "out", root=(0, -5.6, 0), waist=(20, -27, 3), chest=(14, -30, 3), jaw=(4, 0, 0)); m.k(A, "lin", root=(0, -6.0, 0), waist=(21, -30, 3), chest=(15, -33, 3))
    m.sword(1.5, "io", g=(-24, 13.5, 10), b=(-40, -8, 50)); m.sword(A - 1, "out", g=(-62, 13.5, 5.2), b=(-112, -5, -40)); m.sword(A, "lin", g=(-66, 13.5, 4.8), b=(-120, -5, -60))
    m.k(1, "lin", lf=FOOT_L); m.k(2, "io", lf=(3.8, 2.0, -2.5, -3, 6)); m.k(3.2, "in", lf=(4.0, 0, -4.5, -4, 0)); m.k(B, "lin", lf=(4.0, 0, -4.5, -4, 0))
    m.k(A, "io", leftArm=(34, 0, -36), leftForearm=(-28, 0, 0))
    m.sword(A + 1.5, "in15", g=(-8, 14.5, 9.6), b=(-28, 3, -90)); m.sword(B, "lin", g=(58, 14.5, 13.6), b=(88, 6, -90))
    m.k(A + 1.4, "out", waist=(14, -4, 0)); m.k(B, "lin", waist=(5, 24, -2)); m.k(A + 2, "io", chest=(7, 2, 0)); m.k(B, "lin", chest=(-3, 26, -3))
    m.k(B, "io", root=(0, -3.0, 0), rf=(-4.4, 0, 0.8, 16, 0), leftArm=(-30, 0, -26), leftForearm=(-46, 0, 0)); m.k(A + 1.5, "out", jaw=(12, 0, 0))
    m.sword(B + 1, "out", g=(70, 14.5, 15.0), b=(104, 9, -84)); m.k(B + 1, "out", waist=(4, 27, -2), chest=(-4, 29, -3), root=(0, -2.8, 0))
    _step(m, "lf", B + 3, B + 6, lift=1.8)
    m.rest(B + r, "io")
    return m


def mv_kl3():
    """The thrust (and the riposte): half a step off the line, the blade laid on it at the hip, and straight out to six and a half blocks."""
    w, a, r = TIMING["kl3"]; m = Move(w + a + r, w); A = w; B = A + a; back, out = (-4.0, 9.7, 4.0), (-2.5, 9.7, -19.0)
    m.k(A - 1, "out", root=(4.3, -5.8, 2.0), waist=(12, 33, 0), chest=(8, 27, 0), jaw=(3, 0, 0)); m.k(A, "lin", root=(4.5, -6.0, 2.0), waist=(12, 34, 0), chest=(8, 28, 0))
    m.k(0.5, "lin", rf=FOOT_R); m.k(2.2, "io", rf=(-1.6, 2.0, 4, 8, 8)); m.k(3.8, "in", rf=(-0.4, 0, 7.5, 14, 0)); m.k(A, "lin", rf=(-0.4, 0, 7.5, 14, 0))
    m.sword(2, "io", g=cart(-9, 13, -3), b=(6, -8, 0)); m.sword(A - 1, "out", g=cart(-4.3, 9.8, 3.4), b=(-2, 0, 0)); m.sword(A, "lin", g=cart(*back), b=(-3, 0, 0))
    m.k(A, "io", leftArm=(-72, 0, 12), leftForearm=(-10, 0, 0), leftFingers=(0, 0, -10))
    _line(m, A, A + 2, back, out, "out"); m.k(A + 2, "lin", b=(-1.5, 0, 0)); m.sword(B, "lin", g=cart(-2.5, 9.7, -19.4), b=(-1.5, 0, 0))
    m.k(A + 1.5, "out", waist=(22, -20, 0)); m.k(B, "lin", waist=(24, -24, 0)); m.k(A + 2, "out", chest=(14, -24, 0)); m.k(B, "lin", chest=(15, -27, 0))
    m.k(A + 2, "out", root=(2.2, -7.0, -1.0)); m.k(B, "lin", root=(2.2, -7.2, -1.2))
    m.k(A, "lin", lf=FOOT_L); m.k(A + 0.9, "io", lf=(4.6, 2.4, -4, 0, -8)); m.k(A + 2, "in", lf=(5.2, 0, -8.5, 0, 0)); m.k(B, "lin", lf=(5.2, 0, -8.5, 0, 0))
    m.k(A + 2, "out", rf=(-0.4, 0, 7.5, 10, 34), leftArm=(48, 0, -30), leftForearm=(-18, 0, 0), jaw=(12, 0, 0)); m.k(B, "lin", rf=(-0.4, 0, 7.8, 10, 36))
    m.sword(B + 1, "io", g=cart(-3.2, 10.0, -16.0), b=(-1, -2, 0)); m.k(B + 1, "io", root=(2.0, -6.6, -0.8), waist=(22, -20, 0), chest=(13, -22, 0))
    _step(m, "rf", B + 1, B + 4.5, lift=2.0); _step(m, "lf", B + 4.5, B + 8, lift=2.0)
    m.rest(B + r, "io")
    return m


def mv_kl4():
    """The chain's end: the sword whipped up over the right shoulder in one hand and chopped down the centre line."""
    w, a, r = TIMING["kl4"]; m = Move(w + a + r, w); A = w; B = A + a
    body = dict(root=(0, -5.2, 0.8), waist=(4, 0, 0), chest=(2, -4, 0))
    m.sword(2.5, "in", g=_gs(m, 0, (-3, 3, -13)), b=(6, 50, 0)); m.sword(A - 1, "out", g=cart(-8.5, 48.6, 2.6), b=(4, 114, 0)); m.sword(A, "lin", g=cart(-8.5, 49.4, 3.4), b=(4, 120, 0))
    m.k(A - 1, "out", root=(0, 0.3, 0), waist=(-6, 8, 0), chest=(-11, 10, 0), head=(-8, 0, 0), jaw=(4, 0, 0)); m.k(A, "lin", root=(0, 0.5, 0), waist=(-7, 9, 0), chest=(-13, 11, 0), head=(-10, 0, 0))
    m.k(1.5, "lin", lf=FOOT_L); m.k(3.2, "io", lf=(3.6, 2.4, -3, 0, 8)); m.k(4.8, "in", lf=(3.8, 0, -6, -3, 0)); m.k(B, "lin", lf=(3.8, 0, -6, -3, 0))
    m.k(A, "io", leftArm=(-52, 0, -10), leftForearm=(-28, 0, 0))
    m.k(B, "in", head=(4, 0, 0), **body); down = dict(g=_gs(m, B, (7, -2, -14)), b=(0, -50, 60))
    m.sword(A + 1.3, "in", g=cart(-4.5, 42, -9), b=(1, 54, 20)); m.sword(B, "lin", **down)
    m.k(B, "in", jaw=(14, 0, 0), rf=(-3.6, 0, 0.8, 6, 24), leftArm=(26, 0, -30), leftForearm=(-30, 0, 0))
    m.sword(B + 1, "lin", **down); m.k(B + 1, "out", root=(0, -5.6, 0.8), waist=(5, 0, 0))
    m.sword(B + 6, "io", g=_gs(m, B + 6, (-5, -9, -11)), b=(6, -38, 0))
    _step(m, "lf", B + 5, B + 9, lift=2.0)
    m.rest(B + r, "io")
    return m


def mv_kl5():
    """The half-spin cut: he turns away to his right with the blade folded across his body, and whirls on round - a backhand that goes from his right,
    round behind him, to his left front. The whole turn is in the clip (the root comes round to 0 again), most of it in the four active ticks."""
    w, a, r = TIMING["kl5"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(1, "lin", spin=0); m.k(A - 1, "out", spin=56); m.k(A, "lin", spin=60); m.k(B, "lin", spin=250); m.k(B + 8, "out", spin=360)
    m.k(A - 1, "out", root=(0, -4.2, -1.0), waist=(8, 27, -2), chest=(6, 31, -3), jaw=(4, 0, 0)); m.k(A, "lin", root=(0, -4.6, -1.2), waist=(8, 28, -2), chest=(6, 33, -3))
    m.k(A - 1, "out", gaze=0, head=(0, -62, 0)); m.k(A, "lin", gaze=0, head=(0, -66, 0))                 # over the left shoulder, at whoever is before him
    m.sword(3, "io", g=(60, 11, 15), b=(40, -4, -30)); m.sword(A - 1, "out", g=(69, 10, 16.6), b=(-6, -9, -84)); m.sword(A, "lin", g=(70, 10, 17), b=(-10, -10, -90))
    m.k(1, "lin", lf=FOOT_L); m.k(3, "io", lf=(3.6, 2.2, -3, 0, 8)); m.k(5, "in", lf=(3.8, 0, -5.5, -4, 0)); m.k(A, "lin", lf=(3.8, 0, -5.5, -4, 0), rf=FOOT_R)
    m.k(A, "io", leftArm=(-30, 0, 10), leftForearm=(-70, 0, 0))
    # the whirl: the arm opens as he comes round, the blade trailing the hand
    m.sword(A + 1.5, "in15", g=(74, 12.5, 12.5), b=(-2, -3, -90)); m.sword(A + 3, "lin", g=(82, 12.5, 11.5), b=(18, -2, -90)); m.sword(B, "lin", g=(85, 12, 11.5), b=(30, -2, -90))
    m.k(A + 2, "io", waist=(12, 12, 0), chest=(8, 10, 0)); m.k(B, "lin", waist=(12, 4, 2), chest=(6, 2, 2), root=(0, -5.2, -1.0))
    m.k(A + 1.6, "lin", head=(0, -66, 0)); m.k(A + 2.4, "io", head=(0, 60, 0)); m.k(B, "lin", head=(0, 64, 0), gaze=0)      # the head whips round ahead of the body
    m.k(A + 1.5, "io", rf=(-4.6, 2.4, 1.5, 14, 8)); m.k(B, "in", rf=(-5.2, 0, 2.5, 22, 0)); m.k(B, "lin", lf=(3.8, 0, -5.5, -4, 0))
    m.k(A + 2, "out", leftArm=(14, 0, -62), leftForearm=(-22, 0, 0), leftFingers=(0, 0, 30), jaw=(13, 0, 0)); m.k(B, "lin", leftArm=(18, 0, -58), leftForearm=(-24, 0, 0))
    m.k(A, "lin", flare=0); m.k(A + 2, "out", flare=28); m.k(B, "lin", flare=24); m.k(B + 7, "io", flare=0)
    # spent: the blade runs on a little, the cloak overtakes him, he comes round to his front
    m.sword(B + 1.5, "out", g=(88, 12, 12), b=(46, -4, -84)); m.k(B + 1.5, "out", waist=(11, -2, 2), chest=(5, -5, 2))
    m.k(B + 5, "io", waist=(8, -6, 0), chest=(4, -8, 0), root=(0, -3.4, -0.6), head=(0, 20, 0), gaze=0.5, leftArm=(4, 0, -30), leftForearm=(-26, 0, 0), jaw=(5, 0, 0))
    m.sword(B + 5, "io", g=(80, 13, 13), b=(50, -10, -40))
    _step(m, "rf", B + 3, B + 6.5, lift=2.0); _step(m, "lf", B + 6.5, B + 10, lift=1.8)
    m.rest(B + r, "io")
    return m


def mv_kl6():
    """The wide sweep: both hands, flat, from far out at his right to far out at his left, the whole body leant into it."""
    w, a, r = TIMING["kl6"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(1.5, "lin", lgrip=0); m.k(5, "io", lgrip=1)
    m.k(A - 1, "out", root=(-1.2, -6.0, 1.0), waist=(14, 31, -2), chest=(10, 33, -3), jaw=(4, 0, 0)); m.k(A, "lin", root=(-1.3, -6.4, 1.2), waist=(14, 32, -2), chest=(10, 35, -3))
    m.sword(3, "io", g=(50, 11, 15), b=(60, 6, 30)); m.sword(A - 1, "out", g=(67, 11, 12.8), b=(96, 2, 76)); m.sword(A, "lin", g=(68, 11, 12.5), b=(100, 2, 80))
    m.k(1, "lin", lf=FOOT_L); m.k(3, "io", lf=(4.0, 2.4, -3.5, -3, 8)); m.k(5.5, "in", lf=(4.4, 0, -7, -5, 0)); m.k(B, "lin", lf=(4.4, 0, -7, -5, 0))
    m.k(2, "lin", rf=FOOT_R); m.k(A, "io", rf=(-4.8, 0, 2.5, 26, 0))
    m.sword(A + 2.0, "in15", g=(10, 13.5, 12.5), b=(20, 0, 90)); m.sword(A + 3.0, "lin", g=(-24, 13, 12.5), b=(-36, 0, 90)); m.sword(B, "lin", g=(-56, 11, 12.5), b=(-80, -1, 90))
    m.k(A + 1.8, "out", waist=(20, -6, 0)); m.k(B, "lin", waist=(22, -30, 3)); m.k(A + 2.5, "io", chest=(13, -10, 0)); m.k(B, "lin", chest=(14, -32, 3))
    m.k(A + 2.5, "io", root=(0.6, -7.0, -3.0)); m.k(B, "out", root=(1.4, -7.4, -4.0), rf=(-4.4, 0, 3.5, 6, 30), jaw=(14, 0, 0))
    m.k(A, "lin", wind=(0, 0, 0)); m.k(A + 2, "in", wind=(0, 0, 6)); m.k(B + 3, "out", wind=(0, 0, 0))
    # the blade carries on round his left and drags him after it
    m.sword(B + 1.5, "out", g=(-64, 11, 12.2), b=(-98, -3, 86)); m.k(B + 1.5, "out", waist=(22, -34, 3), chest=(14, -36, 3), root=(1.6, -7.6, -4.2))
    m.sword(B + 6, "io", g=(-40, 12, 12), b=(-66, -12, 50)); m.k(B + 6, "io", waist=(14, -16, 2), chest=(9, -16, 2), root=(0.8, -4.5, -2.4), jaw=(5, 0, 0))
    m.k(B + 3, "lin", lgrip=1); m.k(B + 6.5, "io", lgrip=0)
    _step(m, "rf", B + 4, B + 8, lift=2.0); _step(m, "lf", B + 8, B + 11.5, lift=2.0)
    m.rest(B + r, "io")
    return m


def mv_kl7():
    """The rising cut: the point trailed in the dust behind his right heel, then up from low at his right to high at his left - it finds whoever has jumped."""
    w, a, r = TIMING["kl7"]; m = Move(w + a + r, w); A = w; B = A + a
    m.k(A - 1, "out", root=(-1.0, -6.6, 1.0), waist=(16, 27, -3), chest=(12, 30, -4), jaw=(4, 0, 0)); m.k(A, "lin", root=(-1.0, -7.0, 1.2), waist=(17, 28, -3), chest=(13, 32, -4))
    m.sword(2.5, "io", g=(110, 13, 12), b=(120, -20, 20)); m.sword(A - 1, "out", g=(146, 12.5, 12.4), b=(164, -17, 46)); m.sword(A, "lin", g=(150, 12.5, 12), b=(168, -17, 50))
    m.k(1, "lin", lf=FOOT_L); m.k(2.6, "io", lf=(3.8, 2.2, -3, -3, 8)); m.k(4.4, "in", lf=(4.0, 0, -5.5, -4, 0)); m.k(B, "lin", lf=(4.0, 0, -5.5, -4, 0))
    m.k(A, "io", leftArm=(-46, 0, 10), leftForearm=(-30, 0, 0))
    m.sword(A + 1.3, "in15", g=(48, 14, 11.5), b=(58, -9, 90)); m.sword(A + 2.2, "lin", g=(4, 13.5, 19), b=(4, 14, 90)); m.sword(B, "lin", g=cart(3, 28, -13), b=(-28, 38, 80))
    m.k(A + 1.4, "out", waist=(14, -2, 0), root=(0, -5.5, 0)); m.k(B, "lin", waist=(-2, -16, 2), root=(0.4, 0.2, -0.6)); m.k(A + 1.6, "io", chest=(8, 0, 0)); m.k(B, "lin", chest=(-9, -20, 3))
    m.k(B, "out", rf=(-3.8, 0, 1.2, 8, 22), leftArm=(26, 0, -40), leftForearm=(-26, 0, 0), head=(-8, 0, 0)); m.k(A + 1.4, "out", jaw=(13, 0, 0))
    # it carries up past his left shoulder, he stands tall under it, and it comes down home
    m.sword(B + 1.5, "out", g=cart(5.5, 31.5, -11), b=(-44, 50, 74)); m.k(B + 1.5, "out", waist=(-4, -19, 2), chest=(-11, -23, 3), root=(0.4, 0.5, -0.6), head=(-10, 0, 0))
    m.sword(B + 6, "io", g=_gs(m, 0, (0, -8, -12)), b=(-10, -6, 40)); m.k(B + 6, "io", waist=(2, -6, 0), chest=(0, -6, 0), root=(0, -1.5, 0), head=(0, 0, 0), jaw=(4, 0, 0))
    _step(m, "lf", B + 4, B + 8, lift=1.8)
    m.rest(B + r, "io")
    return m



# ---- getting about. The root never travels in these clips (the server carries him: the *_TRAVEL tables); it only rises and sinks.
def _leap_y(t, t0, t1, top=20.0):
    """How high the hips are carried at tick t of a leap that leaves the ground at t0 and comes down at t1."""
    return 0.0 if not t0 < t < t1 else top * (1.0 - ((t - (t0 + t1) / 2.0) / ((t1 - t0) / 2.0)) ** 2)


def _leap(m, t1, two):
    """The crouch (0..5), the push off the back foot (5..7) and the flight to tick t1, the sword high in one hand or overhead in both."""
    low = dict(g=(140, 12.5, 7.5), b=(166, -13, 40))
    m.k(4, "io", root=(0, -8.4, 0), waist=(27, 14, 0), chest=(17, 16, 0), head=(4, 0, 0), jaw=(4, 0, 0)); m.k(5, "lin", root=(0, -9.0, 0), waist=(28, 15, 0), chest=(18, 17, 0))
    m.k(0.5, "lin", rf=FOOT_R); m.k(2, "io", rf=(-4.0, 2.0, 3, 6, 8)); m.k(3.5, "in", rf=(-4.2, 0, 6, 10, 14)); m.k(5, "lin", rf=(-4.2, 0, 6, 10, 24), lf=FOOT_L)
    m.k(4, "io", leftArm=(-74, 0, -8), leftForearm=(-14, 0, 0), leftFingers=(0, 0, -20)); m.k(5, "lin", leftArm=(-78, 0, -8), leftForearm=(-12, 0, 0))
    if two: m.sword(4, "io", g=cart(-9, 13, 3), b=(60, -20, 0)); m.sword(5, "lin", g=cart(-9, 12.6, 3.4), b=(64, -21, 0)); m.k(5, "lin", lgrip=0); m.k(9, "io", lgrip=1)
    else: m.sword(4, "io", **low); m.sword(5, "lin", g=(141, 12.5, 7.3), b=(167, -13, 42))
    m.k(7, "in", root=(0, 0.0, 0), waist=(6, 4, 0), chest=(0, 4, 0), head=(-6, 0, 0), jaw=(12, 0, 0), rf=(-4.2, 1.0, 7, 8, 56), lf=(3.8, 3.5, -6, 0, -18))
    m.k(5, "lin", wind=(0, 0, 0)); m.k(7, "in", wind=(0, 0, 7)); m.k(t1, "lin", wind=(0, 0, 7))
    m.k(5, "lin", **{f"crown{i}": (0, 0, 0) for i in range(12)}); m.k(8, "out", **{f"crown{i}": (-13, 0, 0) for i in range(12)}); m.k(t1, "lin", **{f"crown{i}": (-11, 0, 0) for i in range(12)})
    mid = (7 + t1) / 2.0
    m.k(mid, "out", waist=(-6, 0 if two else 7, 0), chest=(-12 if two else -11, 0 if two else 9, 0), head=(-4, 0, 0)); m.k(t1, "io", waist=(4, 0, 0), chest=(-4, 0, 0), head=(4, 0, 0))
    if not two: m.k(mid, "out", leftArm=(-50, 0, -40), leftForearm=(-20, 0, 0)); m.k(t1, "io", leftArm=(-30, 0, -50), leftForearm=(-30, 0, 0))
    for h in range(15, 2 * t1 + 1):                       # in the air everything is keyed against the hips' height
        t = h / 2.0; y = _leap_y(t, 7, t1); f = (t - 7) / (t1 - 7.0); u = math.sin(math.pi * f)
        if h % 2 == 0 and t > 7: m.k(t, "lin", root=(0, y, 0), lf=(3.8, y + 3.5 * (1 - f) + 4.0 * u, -6 - 1.5 * u, 0, -18 + 8 * f), rf=(-4.2, y + 1.0 + 9.0 * u + 1.0 * f, 7 - 4 * f, 8, 56 - 30 * f))
        if t >= 9:
            e = EASE["io"](min(1.0, (t - 9) / 3.0))
            if two and t > t1 - 2: pass                   # (the cut has begun)
            elif two: m.sword(t, "lin", g=cart(-2.0, 49.5 + 1.5 * f + y, 3.0 + 1.0 * f), b=(0, 116 + 8 * f, 0))
            else: m.sword(t, "lin", g=cart(-8.5, 47.6 + y, 2.6 + f), b=(4, 110 + 10 * f, 0))
    if two: m.sword(7, "in", g=cart(-7, 24, -8), b=(10, 30, 0)); m.sword(8, "lin", g=cart(-4.5, 40 + _leap_y(8, 7, t1), -7), b=(4, 76, 0))
    else: m.sword(7, "in", g=cart(-12, 22, -2), b=(40, 10, 20)); m.sword(8, "lin", g=cart(-10.5, 38 + _leap_y(8, 7, t1), 0), b=(14, 70, 6))


def _leap_travel(n, t1, d, slide=0.0):
    """Cumulative forward travel (blocks) per tick: nothing until tick 6, level flight to the landing at t1, a short slide after."""
    return [round(0.0 if t <= 6 else d * (0.055 + 0.945 * (t - 7) / (t1 - 7.0)) if t <= t1 else d + slide * min(1.0, (t - t1) / 2.0) ** 0.7, 2) for t in range(n + 1)]


KLEAP_LAND = 18                                          # the tick of `kleap` his weight comes down (the feet touch at 17)
KLEAP_TRAVEL = _leap_travel(22, 17, 9.0, 0.5)
KLEAPC_TRAVEL = _leap_travel(sum(TIMING["kleapc"][:2]), 19, 9.0)       # (he comes down at active tick 2, the blade a tick after)
KSKID_TRAVEL = [0.0, 0.2, 0.7, 1.6, 2.6, 3.6, 4.6, 5.6, 6.4, 6.8, 6.95, 7.0, 7.0]


def mv_kleap():
    """The leap: a deep crouch with the left hand out before him, off the back foot, a long flat arc with the sword high, and down hard onto a hand."""
    m = Move(22); _leap(m, 17, False)
    m.k(17, "lin", root=(0, 0, 0), lf=(4.2, 0, -5.0, -4, 0), rf=(-4.2, 1.2, 3.0, 10, 20)); m.k(18, "in", rf=(-4.4, 0, 3.4, 12, 16)); m.k(19, "lin", lf=(4.2, 0, -5.0, -4, 0), rf=(-4.4, 0, 3.4, 12, 20))
    m.k(18.6, "out", root=(0, -11.0, 0), waist=(36, -6, 0), chest=(24, -8, 0), head=(8, 0, 0), jaw=(15, 0, 0)); m.k(19, "lin", root=(0, -10.6, 0))
    m.sword(18.6, "out", g=(118, 14, 8.5), b=(150, -10, 40)); m.sword(19.4, "io", g=(112, 14, 9), b=(140, -12, 36))
    m.k(17, "lin", lreach=(9.5, 14, -9, 0)); m.k(18.6, "out", lreach=(9.5, 2.4, -12.5, 1)); m.k(19.2, "lin", lreach=(9.5, 2.6, -12.5, 1)); m.k(20.6, "io", lreach=(9, 10, -9, 0))
    m.k(18.6, "out", leftFingers=(0, 0, 20), wind=(0, 0, -3), **{f"crown{i}": (9, 0, 0) for i in range(12)}); m.k(20.5, "io", wind=(0, 0, 0))
    _step(m, "rf", 19, 20.6, lift=1.2); _step(m, "lf", 20.4, 22, lift=1.2)
    m.rest(22, "io")
    return m


def mv_kleapc():
    """The leap cut: the same leap with the sword overhead in both hands, and he comes down behind it - the blade is in the ground a tick after his feet."""
    w, a, r = TIMING["kleapc"]; m = Move(w + a + r, w); A = w; B = A + a; land = dict(g=cart(-1.0, 12.6, -11.5), b=(0, -22, 0))
    _leap(m, B - 1, True)
    m.sword(A + 1.5, "in", g=cart(-2.0, 45 + _leap_y(A + 1.5, 7, B - 1), -8), b=(0, 60, 0)); m.sword(B, "lin", **land)
    m.k(B - 1, "lin", root=(0, 0, 0), lf=(3.8, 0, -7, -3, 0), rf=(-4.0, 0, 5, 8, 26), waist=(14, 0, 0), chest=(8, 0, 0))
    m.k(B, "in", root=(0, -7.2, 0), waist=(38, 0, 0), chest=(28, 0, 0), head=(6, 0, 0), jaw=(16, 0, 0), rf=(-4.0, 0, 5, 8, 34), wind=(0, 0, -3), **{f"crown{i}": (9, 0, 0) for i in range(12)})
    m.k(B + 2, "out", root=(0, -8.8, 0), waist=(41, 0, 0)); m.k(B + 5, "io", root=(0, -7.6, 0), waist=(38, 0, 0), jaw=(7, 0, 0), wind=(0, 0, 0))
    m.sword(B + 5, "lin", **land); m.k(B + 5, "lin", lgrip=1, lf=(3.8, 0, -7, -3, 0), rf=(-4.0, 0, 5, 8, 34))
    m.sword(B + 9, "in", g=cart(-6, 16, -8), b=(12, -4, 0)); m.k(B + 9, "io", lgrip=0, root=(0, -4, 0), waist=(14, 0, 0), chest=(10, 0, 0), head=(0, 0, 0))
    _step(m, "rf", B + 6.5, B + 10, lift=2.0); _step(m, "lf", B + 10, B + 13.5, lift=2.0)
    m.rest(B + r, "io")
    return m


def mv_kskid():
    """The rush: kicked off the back foot, he goes forward low over the front knee with the point dragging in the ground behind him, and brakes on the front foot."""
    m = Move(12); drag = dict(g=(140, 10, 13), b=(170, -20.5, 30))
    m.k(2, "out", root=(0, -7.6, 0), waist=(36, 6, 0), chest=(22, 8, 0), head=(6, 0, 0), jaw=(8, 0, 0)); m.k(3, "lin", root=(0, -8.0, 0), waist=(38, 6, 0), chest=(24, 8, 0))
    m.k(0.4, "lin", lf=FOOT_L); m.k(1.4, "io", lf=(3.8, 2.0, -5, 0, -10)); m.k(2.6, "in", lf=(3.8, 0.5, -9.5, 0, -4)); m.k(8, "lin", lf=(3.8, 0.4, -9.5, 0, 0))
    m.k(1, "lin", rf=(-3.6, 0, 1.0, 4, 20)); m.k(2.6, "out", rf=(-4.0, 1.0, 10, 8, 62)); m.k(8, "lin", rf=(-4.0, 0.8, 10.5, 8, 64))
    m.sword(1.6, "io", g=(120, 13, 9), b=(140, -24, 20)); m.sword(3, "out", **drag); m.sword(8, "lin", g=(141, 10, 13), b=(171, -20.5, 30))
    m.k(3, "out", leftArm=(-46, 0, -14), leftForearm=(-64, 0, 0), leftFingers=(0, 0, 20)); m.k(8, "lin", leftArm=(-48, 0, -14), leftForearm=(-64, 0, 0))
    for t in (4.25, 5.5, 6.75): m.k(t, "io", root=(0, -7.5 if t == 5.5 else -8.3, 0))
    m.k(8, "io", root=(0, -8.0, 0), waist=(38, 6, 0), chest=(24, 8, 0))
    m.k(0.5, "lin", wind=(0, 0, 0)); m.k(3, "in", wind=(0, 0, 10)); m.k(7.5, "lin", wind=(0, 0, 10)); m.k(9.5, "out", wind=(0, 0, -5)); m.k(11.5, "io", wind=(0, 0, 0))
    m.k(3, "out", **{f"crown{i}": (-12, 0, 0) for i in range(12)}); m.k(7.5, "lin", **{f"crown{i}": (-12, 0, 0) for i in range(12)}); m.k(9.5, "out", **{f"crown{i}": (8, 0, 0) for i in range(12)})
    # the brake: the front foot bites, he rocks back over it and the sword comes round
    m.k(8.6, "in", lf=(3.8, 0, -9.5, 0, 0)); m.k(9.5, "out", root=(0, -6.4, 0), waist=(8, 4, 0), chest=(0, 4, 0), head=(0, 0, 0), jaw=(12, 0, 0), leftArm=(-30, 0, -30), leftForearm=(-40, 0, 0))
    m.sword(9.8, "io", g=(110, 14, 10), b=(120, -20, 20))
    _step(m, "rf", 8.4, 10.6, lift=1.6); m.k(10.4, "lin", lf=(3.8, 0, -9.5, 0, 0)); m.k(12, "io", lf=FOOT_L)
    m.rest(12, "io")
    return m


LOOP = 16                                                # the looped walks: three turns of the cycle are baked and the middle one is the clip


def _loop(body):
    m = Move(3 * LOOP); m.start, m.stop, m.keep, m.loop = LOOP, 2 * LOOP, True, True
    for o in (0, LOOP, 2 * LOOP): body(m, o)
    return m


def _circle(s):
    """Sideways round his man, s = +1 to his left, -1 to his right (0.17 blocks a tick): the leading foot reaches out, the other crosses before it; the guard never leaves the front."""
    v = 0.17 * 8; lead, trail = ("lf", "rf") if s > 0 else ("rf", "lf")
    def body(m, o):
        m.k(o, "lin", **{lead: (10.0 * s, 0, 1.0, -8 * s, 0)}); m.k(o + 9, "lin", **{lead: ((10.0 - 9 * v) * s, 0, 1.0, -8 * s, 0)})
        m.k(o + 12.5, "io", **{lead: (4.5 * s, 2.4, 0.6, -10 * s, 6)}); m.k(o + 16, "in", **{lead: (10.0 * s, 0, 1.0, -8 * s, 0)})
        m.k(o + 1, "lin", **{trail: ((3.5 - 9 * v) * s, 0, -1.5, 6 * s, 0)}); m.k(o + 4.5, "io", **{trail: (-2.5 * s, 2.6, -5.0, 4 * s, 6)}); m.k(o + 8, "in", **{trail: (3.5 * s, 0, -4.0, 4 * s, 0)})
        if o == 2 * LOOP: m.k(o + 17, "lin", **{trail: ((3.5 - 9 * v) * s, 0, -1.5, 6 * s, 0)})
        for i, t in enumerate((0, 4, 8, 12, 16)):
            dn = i % 2 == 0; y = -4.4 if dn else -3.2
            m.k(o + t, "io", root=(0, y, 0), waist=(3, 12, -2.5 * s if dn else 0), chest=(1, 9, -1.5 * s if dn else 0))
            m.sword(o + t, "io", g=cart(-7, 22.8 + 0.6 * (y + 3.8), -13.8), b=(-10, -17 - (0.8 if dn else -0.8), 0))
            m.k(o + t, "io", leftArm=(-62 - (2 if dn else -2), 0, -14), leftForearm=(-22, 0, 0), leftFingers=(0, 0, -24), leftThumb=(0, 0, 26), jaw=(2, 0, 0), wind=(6 * s, 0, 0))
    return _loop(body)


def mv_kcircle_l(): return _circle(1)
def mv_kcircle_r(): return _circle(-1)


def mv_kstalk():
    """The slow advance (0.14 blocks a tick): low on bent knees, the blade drawn back at the hip with its point to the front, the head down."""
    v = 0.14 * 8
    def body(m, o):
        m.k(o, "lin", lf=(3.9, 0, -6.0, -6, 0)); m.k(o + 9, "lin", lf=(3.9, 0, -6.0 + 9 * v, -6, 10)); m.k(o + 12.5, "io", lf=(3.9, 2.4, -1.5, -6, 12)); m.k(o + 16, "in", lf=(3.9, 0, -6.0, -6, 0))
        m.k(o + 1, "lin", rf=(-3.9, 0, -6.0 + 9 * v, 8, 10)); m.k(o + 4.5, "io", rf=(-3.9, 2.4, -1.5, 8, 12)); m.k(o + 8, "in", rf=(-3.9, 0, -6.0, 8, 0))
        if o == 2 * LOOP: m.k(o + 17, "lin", rf=(-3.9, 0, -6.0 + 9 * v, 8, 10))
        for i, t in enumerate((0, 4, 8, 12, 16)):
            dn = i % 2 == 0; y = -6.2 if dn else -5.0; sw = (0, 1, 0, -1, 0)[i]          # (the hips sink as each foot takes the weight; the shoulders roll against the step)
            m.k(o + t, "io", root=(0, y, 0), waist=(15, 14 + 3 * sw, 1.5 * sw), chest=(9, 12 + 3 * sw, 0), head=(9, 0, 0), gaze=0.45, jaw=(3, 0, 0))
            m.sword(o + t, "io", g=cart(-9.0, 12.4 + 0.7 * (y + 5.6), 1.5 - 0.5 * sw), b=(-4, -1 + sw, 0))
            m.k(o + t, "io", leftArm=(-22 - 5 * sw, 0, -12), leftForearm=(-34, 0, 0), leftFingers=(0, 0, 26), leftThumb=(0, 0, -10), wind=(0, 0, 1.5))
    return _loop(body)



# ---- answers to being struck
def mv_parry():
    """The blade snapped across his front, point down, to take a blow from ahead on its flat; half a step back off it."""
    m = Move(10); T = PARRY_TICK
    m.k(T, "out3", root=(0, -3.0, 2.5), waist=(4, -14, 0), chest=(2, -18, -3), head=(4, 0, 0), jaw=(6, 0, 0), leftArm=(-34, 0, -22), leftForearm=(-64, 0, 0))
    m.sword(T, "out3", g=cart(-12.2, 27.1, -10.5), b=(-60, -45, 90))
    m.k(0.5, "lin", rf=FOOT_R); m.k(2, "io", rf=(-4.0, 2.0, 3, 8, 6)); m.k(3.5, "in", rf=(-4.2, 0, 5.5, 14, 0))
    m.k(T + 1.5, "out", root=(0, -3.8, 3.2), waist=(6, -10, 0), chest=(0, -13, -2)); m.sword(T + 1.5, "out", g=cart(-11.6, 26.4, -8.6), b=(-56, -47, 90))      # the blow taken
    m.rest(10, "io")
    return m


def mv_flinch():
    """Struck in the body: chest and head jerk back, the left arm comes up before him, the knees give a little."""
    m = Move(10)
    m.k(2, "out3", root=(0, -2.6, 1.6), waist=(-8, 6, 0), chest=(-14, 10, 2), head=(-12, -8, 5), gaze=0.6, jaw=(18, 0, 0), leftArm=(-74, 0, -18), leftForearm=(-84, 0, 0), leftFingers=(0, 0, -16))
    m.sword(2, "out3", g=_gs(m, 2, (-9, -6, -7)), b=(44, 12, 0))
    m.k(5, "io", root=(0, -1.6, 0.9), waist=(-3, 3, 0), chest=(-6, 5, 1), head=(-3, -2, 2), jaw=(8, 0, 0), leftArm=(-50, 0, -14), leftForearm=(-66, 0, 0))
    m.sword(5, "io", g=_gs(m, 5, (-8, -8, -8)), b=(30, 0, 0))
    m.rest(10, "io")
    return m


def mv_stagger():
    """A harder hit: he reels a step back off it, the sword's point dropping to the ground, and gathers himself."""
    m = Move(18)
    m.k(3, "out3", root=(-0.8, -1.6, 3.0), waist=(-10, 14, -3), chest=(-16, 24, -5), head=(-10, -8, 5), gaze=0.6, jaw=(20, 0, 0), leftArm=(-50, 0, -40), leftForearm=(-40, 0, 0), leftFingers=(0, 0, -10))
    m.sword(3, "out3", g=_gs(m, 3, (-13, 3, 4)), b=(146, 24, 0))
    m.k(1, "lin", rf=FOOT_R); m.k(3, "io", rf=(-5, 3, 4.5, 14, -6)); m.k(5.5, "in", rf=(-5.5, 0, 8, 20, 0)); m.k(11, "lin", rf=(-5.5, 0, 8, 20, 0))
    m.k(6, "lin", lf=FOOT_L); m.k(8, "io", lf=(3.8, 2, 2, 0, 6)); m.k(10, "in", lf=(3.8, 0, 3.5, 0, 0))
    m.k(9, "io", root=(-1.0, -4.8, 4.5), waist=(9, 12, 0), chest=(7, 14, 0), head=(6, 0, 0), gaze=1.0, jaw=(8, 0, 0), leftArm=(-12, 0, -20), leftForearm=(-30, 0, 0))      # he sags, the point drops
    m.sword(9, "io", g=_gs(m, 9, (-12, -8, 1)), b=(128, -31, 0))
    m.k(13, "io", root=(-0.5, -2.4, 3.2), waist=(4, 4, 0), chest=(3, 4, 0)); m.sword(13, "io", g=(96, 14, 15), b=(60, -18, 0))
    m.k(12.5, "io", rf=(-4.4, 2, 4, 8, 4)); m.k(15.5, "io", lf=(3.6, 1.5, 1.6, 0, 0))
    m.rest(18, "io")
    return m


# ---- round 4: the guard, the charged slash, two more ends of the grab
def mv_kguard_a():
    """The guard he waits in: weight on the back foot, the blade held out low with its point at a man's chest, the open left hand before him."""
    m = Move(8); m.keep = True
    m.k(6, "io", root=(0, -3.4, 2.2), waist=(3, 11, 0), chest=(1, 8, 0), jaw=(2, 0, 0)); m.k(8, "out", root=(0, -3.6, 2.4), waist=(3, 12, 0), chest=(1, 9, 0))
    m.k(0.5, "lin", rf=FOOT_R); m.k(2.5, "io", rf=(-4.4, 2.2, 3, 16, 6)); m.k(4.5, "in", rf=(-5.0, 0, 6.5, 30, 0)); m.k(8, "lin", rf=(-5.0, 0, 6.5, 30, 0))
    m.k(4, "lin", lf=FOOT_L); m.k(5.5, "io", lf=(3.6, 1.6, -3, -3, 4)); m.k(7, "in", lf=(3.6, 0, -5.5, -4, 0)); m.k(8, "lin", lf=(3.6, 0, -5.5, -4, 0))
    m.sword(3, "io", g=cart(-9, 20, -8), b=(4, -26, 0)); m.sword(6.5, "out", g=cart(-7, 23.4, -11), b=(-9, -17, 0)); m.sword(8, "io", g=cart(-7, 23, -11.4), b=(-10, -18, 0))
    m.k(6.5, "out", leftArm=(-62, 0, -14), leftForearm=(-22, 0, 0), leftHand=(0, 0, 0), leftFingers=(0, 0, -24), leftThumb=(0, 0, 26)); m.k(8, "io", leftArm=(-64, 0, -14), leftForearm=(-20, 0, 0))
    return m


def mv_kc():
    """The charged slash: both hands, the sword wound up high behind the right of his head and held there, then all of him down the line."""
    w, a, r = TIMING["kc"]; m = Move(w + a + r, w); A = w; B = A + a; top = dict(g=cart(-5.5, 49, 4.5), b=(-30, 124, 0))
    m.k(3, "io", lgrip=0); m.k(8, "io", lgrip=1)
    m.k(5, "io", root=(0, -2.5, 0), waist=(8, 6, 0), chest=(6, 8, 0)); m.sword(5, "io", g=cart(-8, 16, -6), b=(10, -6, 0))
    m.sword(9.5, "in", g=_gs(m, 9.5, (0, 2, -14)), b=(2, 46, 0)); m.sword(14, "out", **top)
    m.k(14, "io", root=(0, 0.2, 0.8), waist=(-8, 18, 0), chest=(-15, 22, 0), head=(-12, 0, 0), jaw=(3, 0, 0))
    m.k(9, "io", lf=(3.6, 2.5, -4, 0, 8)); m.k(13, "in", lf=(3.8, 0, -7, -3, 0)); m.k(14, "io", rf=(-4.4, 0, 2.5, 22, 12)); m.k(8, "lin", flare=0)
    for t in range(15, A):                                # the held beat: still winding, the blade shivering with it
        f = (t - 14) / (A - 14.0); q = 0.9 * math.sin(t * 2.7)
        m.k(t, "lin", root=(0, 0.2 + 0.5 * f, 0.8 + 0.5 * f), waist=(-8 - 3 * f, 18 + 4 * f, 0), chest=(-15 - 5 * f + q * 0.4, 22 + 5 * f, 0), head=(-12 - 8 * f, 0, 0), flare=30 * f)
        m.sword(t, "lin", g=cart(-5.5 - 0.6 * f, 49 + 1.6 * f, 4.5 + 1.0 * f), b=(-30 - 4 * f + q, 124 + 4 * f + q, 0))
    m.k(A, "lin", root=(0, 0.7, 1.3), waist=(-11, 22, 0), chest=(-20, 27, 0), head=(-20, 0, 0), jaw=(6, 0, 0), flare=30, rf=(-4.4, 0, 2.5, 22, 16), lf=(3.8, 0, -7, -3, 0))
    m.sword(A, "lin", g=cart(-6.1, 50.6, 5.5), b=(-34, 128, 0))
    _slam(m, A, B, reach=-5.0, deep=1.0); m.k(A + 1.8, "in", b=(-14, 58, 0)); m.k(B, "out", flare=0, rf=(-4, 0, 5, 8, 34))
    # bitten in: he heaves at it twice, and the third pull frees it
    land = dict(g=cart(-1.0, 12.6, -14.0), b=(0, -22, 0)); low = dict(root=(0, -7.6, 0), waist=(38, 0, 0), chest=(28, 0, 0))
    for t in (B + 7, B + 11.5):
        m.k(t, "io", head=(6, 0, 0), **low); m.k(t + 2, "out", root=(0, -6.0, 1.6), waist=(38, 0, 0), chest=(20, 0, 0), head=(-6, 0, 0)); m.k(t + 4.5, "io", head=(6, 0, 0), **low)
    m.sword(B + 16, "lin", **land); m.k(B + 16, "io", lgrip=1, lf=(3.8, 0, -7, -3, 0), rf=(-4, 0, 5, 8, 34))
    m.sword(B + 19, "in", g=cart(-6, 16, -8), b=(12, -4, 0)); m.k(B + 19, "io", lgrip=0, root=(0, -4, 0), waist=(14, 0, 0), chest=(10, 0, 0), head=(0, 0, 0))
    _step(m, "rf", B + 16, B + 19, lift=2.0); _step(m, "lf", B + 18.5, B + 21.5, lift=2.0)
    m.rest(B + r, "io")
    return m


def mv_kimp_hold():
    """The grab's cruel end: held up by the throat, dragged down onto the point at his hip, lifted on the blade over his head and flung off it."""
    m = Move(AUTHORED["kg"][0] + KG_CATCH + KIMP_HOLD); A, C = _kg_common(m); m.start = C; T = lambda t: C + t
    stance = dict(lf=(4.6, 0, -17, 0, 0), rf=(-6, 0, -6, 10, 0)); shut = dict(leftFingers=(0, 0, 58), leftThumb=(0, 0, -34))
    # 0..8 lifted to his chest at arm's length, the sword drawn right back
    m.k(T(4), "io", lreach=(0.3, 20, -35, 1)); m.k(T(8), "out", lreach=(0.5, 30, -30, 1))
    m.k(T(8), "io", root=(0, -2.5, -6), waist=(0, 28, 0), chest=(-4, 30, 0), head=(0, 0, 0), jaw=(8, 0, 0), wind=(0, 0, 0), **stance, **shut)
    m.sword(T(4), "io", g=_gs(m, T(4), (-11, -8, 2)), b=(70, -10, 40)); m.sword(T(8), "io", g=cart(-12, 20.5, 10), b=(-17, 0, 0)); m.sword(T(9), "lin", g=cart(-12.2, 20.5, 10.6), b=(-17, 0, 0))
    # 8..14 the victim is pulled on as the point is driven through
    m.k(T(9), "lin", lreach=(0.5, 30, -30, 1)); m.k(T(KIMP_STAB), "in", lreach=(0.5, 22.6, -24, 1)); m.k(T(14), "out", lreach=(0.5, 22.7, -23.6, 1))
    m.k(T(9), "lin", root=(0, -2.4, -5.6), waist=(0, 30, 0), chest=(-4, 32, 0)); m.k(T(KIMP_STAB), "in", root=(0, -3.5, -7.5), waist=(6, -6, 0), chest=(4, -8, 0), jaw=(22, 0, 0))
    m.k(T(14), "out", root=(0, -3.6, -7.9), waist=(6, -8, 0), chest=(3, -9, 0))
    m.sword(T(KIMP_STAB), "in", g=cart(-11, 19.8, 2.6), b=(-23.4, 0, 0)); m.sword(T(14), "out", g=cart(-10.8, 19.8, 1.8), b=(-23.4, 0.5, 0))
    # 14..26 raised on the blade in both hands until it stands upright over him
    m.k(T(14), "lin", **shut); m.k(T(15.5), "io", leftFingers=(0, 0, -10), leftThumb=(0, 0, 10)); m.k(T(14.5), "lin", lreach=(0.5, 22.7, -23.6, 1)); m.k(T(17), "io", lreach=(2, 24, -18, 0))
    m.k(T(17), "lin", lgrip=0); m.k(T(20.5), "io", lgrip=1); m.k(T(21), "io", leftFingers=(0, 0, 30))
    m.sword(T(20), "in", g=cart(-5, 31, -21), b=(-6, 44, 0)); m.sword(T(26), "out", g=cart(-1.5, 40, -18.5), b=(0, 87, 0))
    m.k(T(20), "io", root=(0, -3.0, -8.5), waist=(2, 0, 0), chest=(-2, 0, 0), head=(-8, 0, 0)); m.k(T(26), "out", root=(0, -1.4, -9.0), waist=(-6, 0, 0), chest=(-13, 0, 0), head=(-18, 0, 0), jaw=(10, 0, 0), **stance)
    # 26..32 flung off it forward (the blade lets go of them at 30)
    m.sword(T(27.5), "io", g=cart(-1.5, 41, -17), b=(0, 101, 0)); m.sword(T(KIMP_THROW), "in", g=cart(-1.5, 39, -24), b=(0, 40, 0)); m.sword(T(32), "lin", g=cart(-1.5, 17, -26), b=(0, -22, 0))
    m.k(T(27.5), "io", root=(0, -1.2, -8.6), waist=(-8, 0, 0), chest=(-17, 0, 0)); m.k(T(32), "in", root=(0, -5.5, -11), waist=(26, 0, 0), chest=(18, 0, 0), head=(2, 0, 0), jaw=(24, 0, 0), rf=(-6, 0, -6, 10, 30))
    m.k(T(27.5), "lin", wind=(0, 0, 0)); m.k(T(31), "in", wind=(0, 0, 8)); m.k(T(35), "out", wind=(0, 0, 0))
    # 32..48 back up and back to his stance
    m.sword(T(34), "out", g=cart(-1.5, 16.4, -26.4), b=(0, -24, 0)); m.k(T(34), "out", root=(0, -6.0, -11.2)); m.k(T(34), "lin", lgrip=1); m.k(T(37), "io", lgrip=0)
    m.k(T(40), "io", root=(0, -3.2, -6.5), waist=(9, 0, 0), chest=(6, 0, 0), jaw=(4, 0, 0)); m.sword(T(40), "io", g=_gs(m, T(40), (-6, -9, -11)), b=(6, -32, 0))
    _step(m, "lf", T(35), T(40)); _step(m, "rf", T(40), T(45))
    m.k(T(44), "io", root=(0, -1, -1.5), waist=(3, 0, 0), chest=(2, 0, 0))
    m.rest(T(KIMP_HOLD), "io")
    return m


def mv_kslam_hold():
    """The grab's brutal end: hoisted over his head by the throat, held, driven into the ground before him and stamped on."""
    m = Move(AUTHORED["kg"][0] + KG_CATCH + KSLAM_HOLD); A, C = _kg_common(m); m.start = C; T = lambda t: C + t
    stance = dict(lf=(4.6, 0, -17, 0, 0), rf=(-6, 0, -6, 10, 0)); shut = dict(leftFingers=(0, 0, 58), leftThumb=(0, 0, -34)); I = KSLAM_IMPACT
    m.k(T(4), "io", lreach=(0.5, 24, -33, 1)); m.k(T(10), "out", lreach=(4, 52, -12, 1))
    m.k(T(10), "io", root=(0, -1.5, -10.5), waist=(-6, 10, 0), chest=(-10, 12, 0), head=(-14, -8, 0), gaze=0.6, jaw=(8, 0, 0), wind=(0, 0, 0), **stance, **shut)
    m.sword(T(10), "io", g=_gs(m, T(10), (-10, -13, 1)), b=(70, -22, 40))
    for t in range(11, 16):                               # the pause: the arm shaking with the weight
        q = math.sin(t * 2.5); m.k(T(t), "lin", lreach=(4 + 0.5 * q, 52.2 + 0.3 * q, -11.5 + 0.4 * math.sin(t * 3.1), 1), jaw=(12 + 4 * q, 0, 0))
    m.k(T(16), "io", lreach=(4.5, 52.6, -10.0, 1), root=(0, -1.0, -9.6), waist=(-9, 8, 0), chest=(-14, 10, 0), head=(-16, -8, 0), jaw=(8, 0, 0), **stance)
    m.sword(T(16), "io", g=_gs(m, T(16), (-10.5, -12.5, 2)), b=(76, -20, 40))
    # 16..20 down: the whole body goes over the arm
    m.k(T(17.5), "in", lreach=(3, 41, -25, 1)); m.k(T(I), "lin", lreach=(1, 4.5, -21, 1)); m.k(T(20.5), "lin", lreach=(1, 4.2, -21, 1))
    m.k(T(I), "in", root=(0, -9.5, -11), waist=(44, 14, 0), chest=(30, 16, 0), head=(6, 0, 0), gaze=1.0, jaw=(28, 0, 0), rf=(-6, 0, -6, 10, 30), lf=(4.6, 0, -17, 0, 0))
    m.sword(T(I), "in", g=_gs(m, T(I), (-11, -4, 11)), b=(150, 10, 0)); m.k(T(16), "lin", wind=(0, 0, 0)); m.k(T(18.5), "in", wind=(0, 0, 9)); m.k(T(21), "out", wind=(0, 0, 0))
    m.k(T(I + 1), "out", root=(0, -10.0, -11.2), waist=(46, 14, 0)); m.k(T(I + 1), "lin", **shut)
    # 20..26 he straightens, lifts the right boot and brings it down on them
    m.k(T(21.5), "io", leftFingers=(0, 0, -10), leftThumb=(0, 0, 10)); m.k(T(23), "io", lreach=(4, 14, -20, 0)); m.k(T(23), "io", leftArm=(-14, 0, -22), leftForearm=(-36, 0, 0))
    m.k(T(22), "io", root=(1.2, -4.6, -13), waist=(18, 4, 0), chest=(10, 6, 0), head=(14, 0, 0)); m.k(T(KSLAM_STOMP), "in", root=(0.6, -7.6, -14.5), waist=(27, 0, 0), chest=(15, 0, 0), head=(18, 0, 0), jaw=(22, 0, 0))
    m.k(T(20), "lin", rf=(-6, 0, -6, 10, 30)); m.k(T(22), "io", rf=(-3, 9.5, -15, 4, -18)); m.k(T(KSLAM_STOMP), "in", rf=(-1.5, 0, -20.5, 0, 0)); m.k(T(27), "lin", rf=(-1.5, 0, -20.5, 0, 0))
    m.k(T(25.5), "out", root=(0.6, -8.2, -14.6)); m.sword(T(KSLAM_STOMP), "io", g=_gs(m, T(KSLAM_STOMP), (-12, -6, 8)), b=(140, -4, 40))
    # 26..44 recovery
    m.k(T(31), "io", root=(0, -4.5, -11), waist=(12, 0, 0), chest=(7, 0, 0), head=(0, 0, 0), jaw=(4, 0, 0), leftArm=(0, 0, -8), leftForearm=(-20, 0, 0)); m.sword(T(32), "io", g=_gs(m, T(31), (-8, -11, -7)), b=(30, -24, 0))
    _step(m, "rf", T(27), T(32), to=(-3.8, 0, -8, 4, 0), lift=2.0); _step(m, "lf", T(32), T(36.5)); _step(m, "rf", T(36.5), T(41))
    m.k(T(39), "io", root=(0, -1, -2), waist=(3, 0, 0), chest=(2, 0, 0))
    m.rest(T(KSLAM_HOLD), "io")
    return m


MOVES = {"k1": mv_k1, "k2": mv_k2, "k3": mv_k3, "k4": mv_k4, "k5": mv_k5, "k6": mv_k6, "k6b": mv_k6b, "k7": mv_k7, "k8": mv_k8, "kturn": mv_kturn,
         "enter": mv_enter, "collapse": mv_collapse, "phase": mv_phase, "parried": mv_parried, "death": mv_death,
         "kg": mv_kg, "kg_hold": mv_kg_hold, "dodge_back": mv_dodge_back, "dodge_left": mv_dodge_left, "dodge_right": mv_dodge_right, "k8_roar": mv_k8_roar,
         "kl1": mv_kl1, "kl2": mv_kl2, "kl3": mv_kl3, "kl4": mv_kl4, "kl5": mv_kl5, "kl6": mv_kl6, "kl7": mv_kl7, "kleap": mv_kleap, "kleapc": mv_kleapc, "kskid": mv_kskid, "kcircle_l": mv_kcircle_l, "kcircle_r": mv_kcircle_r, "kstalk": mv_kstalk,
         "parry": mv_parry, "flinch": mv_flinch, "stagger": mv_stagger,
         "kguard_a": mv_kguard_a, "kc": mv_kc, "kimp_hold": mv_kimp_hold, "kslam_hold": mv_kslam_hold}


# ---------------------------------------------------------------------------------------------------------------------
# baking, clips, tracks
# ---------------------------------------------------------------------------------------------------------------------
_CACHE = {}


def _retime(mv, name):
    pts = _tmap(name)
    if pts is None: return
    f = lambda t: float(np.interp(t, pts[0], pts[1]))
    mv.ch = {n: [(f(t), v, e) for t, v, e in ks] for n, ks in mv.ch.items()}
    mv.n = int(round(f(mv.n))); mv.start = int(round(f(mv.start)))
    if mv.split is not None: mv.split = int(round(f(mv.split)))


def baked(R):
    """{move: (Move, [pose per tick])} - computed once per rig."""
    key = id(R)
    if key not in _CACHE:
        B = Baker(R); out = {}
        for name, fn in MOVES.items():
            mv = fn(); _retime(mv, name)
            if name in ("kg_hold", "kimp_hold", "kslam_hold"): mv.seed = (out["kg"][0].XA, 2 * mv.start)
            out[name] = (mv, B.bake(mv))
            if getattr(mv, "loop", False):                # a looped clip: what the last frame still differs from the first by is taken off over its last six ticks
                a, b = mv.start, mv.stop; poses = out[name][1]
                d = {n: np.array(poses[b][n], float) - np.array(poses[a][n], float) for n in poses[b] if n[0] != "_" and n != "pos" and n in poses[a]}
                for j in range(1, 7):
                    p = poses[b - 6 + j]
                    for n in d: p[n] = np.array(p[n], float) - j / 6.0 * d[n]
                    if "_half" in p and j < 6:
                        for n in p["_half"]: p["_half"][n] = p["_half"][n] - (j + 0.5) / 6.0 * d[n]
        _CACHE.clear(); _CACHE[key] = out
    return _CACHE[key]


def _clip(poses, t0, t1, hold):
    bones = {}
    names = sorted({n for p in poses for n in p if n[0] != "_" and n not in ("root_pos", "pos")})
    for n in names:
        vals = [[round(float(v), 2) + 0.0 for v in p.get(n, (0, 0, 0))] for p in poses]
        if not any(any(v) for v in vals): continue
        keys = {}
        if n == "root":                                   # a spin: kept within +-180, the wrap written as a discontinuous key
            off = 0.0
            for t in range(t0, t1 + 1):
                v = vals[t]; y = v[1] - off
                if abs(y) > 180.0:
                    w = math.copysign(360.0, y); keys[_tk(t - t0)] = {"pre": [v[0], round(y, 2), v[2]], "post": [v[0], round(y - w, 2), v[2]]}; off += w
                else: keys[_tk(t - t0)] = [v[0], round(y, 2), v[2]]
        else:
            for t in range(t0, t1 + 1):
                keys[_tk(t - t0)] = vals[t]
                if t < t1 and n in poses[t].get("_half", ()): keys[_tk(t - t0 + 0.5)] = [round(float(v), 2) + 0.0 for v in poses[t]["_half"][n]]
        bones[n] = {"rotation": keys}
    rp = [[round(float(v), 3) + 0.0 for v in p["root_pos"]] for p in poses]
    if any(any(v) for v in rp): bones.setdefault("root", {})["position"] = {_tk(t - t0): rp[t] for t in range(t0, t1 + 1)}
    sp = [[round(float(v), 3) + 0.0 for v in p.get("pos", {}).get("sword", (0, 0, 0))] for p in poses]
    if any(any(v) for v in sp): bones.setdefault("sword", {})["position"] = {_tk(t - t0): sp[t] for t in range(t0, t1 + 1)}
    return {"loop": True if hold == "loop" else "hold_on_last_frame" if hold else False, "animation_length": round((t1 - t0) * TICK, 2), "bones": bones}


def _tk(t):
    return repr(round(t * TICK, 3))


SINGLE = ("enter", "phase", "parried", "death", "kg_hold", "dodge_back", "dodge_left", "dodge_right", "k8_roar", "parry", "flinch", "stagger", "kguard_a", "kimp_hold", "kslam_hold",
          "kleap", "kskid", "kcircle_l", "kcircle_r", "kstalk")
HOLDS = ("death", "kguard_a")
LOOPS = ("kcircle_l", "kcircle_r", "kstalk")


def clips(R):
    out = {}
    for name, (mv, poses) in baked(R).items():
        if name in SINGLE: out[name] = _clip(poses, mv.start, getattr(mv, "stop", mv.n), "loop" if name in LOOPS else name in HOLDS)
        else:
            out[name + "_a"] = _clip(poses, 0, mv.split, True); out[name + "_b"] = _clip(poses, mv.split, mv.n, False)
            if name == "kturn": out["turn_cut"] = _clip(poses, 0, mv.n, False)
    return out


_KEYS = {}


def _keys(keys):
    """A channel's keys as sorted (time, value arriving, value leaving)."""
    k = id(keys)
    if k not in _KEYS or _KEYS[k][0] is not keys:
        rows = sorted((float(t), np.array(v["pre"] if isinstance(v, dict) else v, float), np.array(v["post"] if isinstance(v, dict) else v, float)) for t, v in keys.items())
        _KEYS[k] = (keys, [r[0] for r in rows], rows)
    return _KEYS[k][1], _KEYS[k][2]


def clip_pose(clip, t):
    """The pose a clip shows at tick t (keys interpolated straight, as the game does) - in the form Rig.fk and preview() take."""
    import bisect
    pose = {}; s = max(0.0, min(clip["animation_length"], t * TICK))
    for b, ch in clip["bones"].items():
        for kind, keys in ch.items():
            ts, rows = _keys(keys); i = bisect.bisect_right(ts, s + 1e-9) - 1
            if i >= len(rows) - 1: v = rows[-1][2]
            elif i < 0: v = rows[0][1]
            else: f = (s - ts[i]) / (ts[i + 1] - ts[i]); v = rows[i][2] * (1 - f) + rows[i + 1][1] * f
            if kind == "rotation": pose[b] = tuple(v)
            elif b == "root": pose["root_pos"] = tuple(v)
            else: pose.setdefault("pos", {})[b] = tuple(v)
    return pose


def _blocks(p):
    return [round(float(-p[0]) / 8.0, 3) + 0.0, round(float(p[1]) / 8.0, 3) + 0.0, round(float(-p[2]) / 8.0, 3) + 0.0]


TRACKED = {"k5": (("leftFoot", (2.7, 1.2, 2.0)), ("leftFoot", (2.7, 1.2, -8.5)), 0.9),
           "k6": (("leftArm", (8.3, 33.4, 0.0)), ("leftPauldron", (13.5, 36.5, 0.0)), 1.2),
           "kg": (("leftHand", (8.3, 16.8, 0.0)), ("leftHand", (9.6, 9.0, 0.0)), 0.9)}           # the grabbing hand, wrist to fingertips


def tracks(R):
    K = Kin(R); C = clips(R); out = {}
    for mid, (w, a, r) in TIMING.items():
        if mid == "k7" or mid + "_b" not in C: out[mid] = []; continue
        (ba, pa), (bb, pb), rad = TRACKED.get(mid, (("sword", BLADE[0]), ("sword", BLADE[1]), 0.45)); rows = []
        for h in range(2 * a + 1):
            m = K.world(clip_pose(C[mid + "_b"], h / 2.0), (ba, bb))
            rows.append([h / 2.0, _blocks(_pt(m[ba], pa)), _blocks(_pt(m[bb], pb)), rad])
        out[mid] = rows
    return out


def parry_at(R):
    """Where the blade is at the contact tick of `parry` (blocks, the entity's frame) - PARRY_AT, from the baked clip."""
    return _blocks(_pt(Kin(R).world(clip_pose(clips(R)["parry"], PARRY_TICK), ("sword",))["sword"], PARRY_POINT))


def _at(R, clip, t, bone, p):
    return _blocks(_pt(Kin(R).world(clip_pose(clips(R)[clip], t), (bone,))[bone], p))


def lhand_a(R):
    """LHAND_A from the baked clip: the left palm on the last frame of kg_a."""
    return _at(R, "kg_a", TIMING["kg"][0], "leftHand", PALM)


def kc_tip(R):
    """KC_TIP from the baked clip: the blade's tip on the last frame of kc_a."""
    return _at(R, "kc_a", TIMING["kc"][0], "sword", BLADE[1])


def kskid_tip(R):
    """KSKID_TIP from the baked clip: the blade's tip at ticks 3..8 of kskid (the entity's frame: it is carried along with him)."""
    return [_at(R, "kskid", t, "sword", BLADE[1]) for t in range(3, 9)]


def kimp_path(R):
    """The victim's chest at ticks 0..KIMP_THROW of kimp_hold: under the hand at its throat until the blade goes in, then on the blade."""
    out = []
    for t in range(KIMP_THROW + 1):
        if t < KIMP_STAB: p = _at(R, "kimp_hold", t, "leftHand", PALM); p[1] = round(p[1] - THROAT, 3)
        else: p = _at(R, "kimp_hold", t, "sword", IMPALE)
        out.append(p)
    return out


def kslam_path(R):
    """The victim at ticks 0..26 of kslam_hold: in the hand until it is driven into the ground, then lying where it struck."""
    out = []
    for t in range(27):
        p = _at(R, "kslam_hold", min(t, KSLAM_IMPACT), "leftHand", PALM); p[1] = max(p[1], 0.0); out.append(p)
    return out


def kg_path(R):
    """Where the victim is held: the middle of the left palm at ticks 0..KG_THROW of kg_hold - [x, y, z] in blocks, the entity's frame."""
    K = Kin(R); c = clips(R)["kg_hold"]
    return [_blocks(_pt(K.world(clip_pose(c, t), ("leftHand",))["leftHand"], PALM)) for t in range(KG_THROW + 1)]


# ---------------------------------------------------------------------------------------------------------------------
# checks and pictures
# ---------------------------------------------------------------------------------------------------------------------
_BOXES = (("chest", (-6.5, 24.2, -3.5), (6.5, 36.0, 3.5)), ("waist", (-4.1, 19.6, -2.8), (4.1, 25.0, 2.8)), ("head", (-3.0, 37.8, -3.1), (3.0, 45.0, 3.1)),
          ("leftLeg", (0.2, 11.4, -2.5), (5.2, 24.5, 2.5)), ("rightLeg", (-5.2, 11.4, -2.5), (-0.2, 24.5, 2.5)),
          ("leftShin", (0.5, 2.2, -2.3), (4.9, 13.0, 2.3)), ("rightShin", (-4.9, 2.2, -2.3), (-0.5, 13.0, 2.3)),
          ("leftArm", (5.9, 24.6, -2.4), (10.7, 35.6, 2.4)), ("leftForearm", (6.3, 15.3, -2.1), (10.3, 25.0, 2.1)))
_SOLES = [(s, (x * (1 if s == "leftFoot" else -1), 0.0, z)) for s in ("leftFoot", "rightFoot") for x in (0.7, 4.7) for z in (-10.0, 2.6)] + \
         [(s, (x * (1 if s == "leftShin" else -1), y, z)) for s in ("leftShin", "rightShin") for x in (0.5, 4.9) for y, z in ((13.0, -3.5), (10.6, -3.5), (2.2, 2.3))]


def audit(R, clip):
    """(lowest point of feet and knees, ticks the blade is inside the body, which parts) over a clip."""
    K = Kin(R); n = int(round(clip["animation_length"] / TICK)); low = 1e9; bad = 0; parts = set()
    for t in range(n + 1):
        p = clip_pose(clip, t); m = K.world(p, [b for b, _, _ in _BOXES] + ["sword", "leftFoot", "rightFoot"])
        low = min(low, min(_pt(m[b], q)[1] for b, q in _SOLES)); hit = False
        if not p.get("pos"):
            for f in np.linspace(0.0, 1.0, 9):
                q = _pt(m["sword"], np.array(BLADE[0]) * (1 - f) + np.array(BLADE[1]) * f); qf = np.array((-q[0], q[1], q[2], 1.0))
                for b, lo, hi in _BOXES:
                    v = np.linalg.inv(m[b]) @ qf; v = (-v[0], v[1], v[2])
                    if all(lo[i] + 0.3 < v[i] < hi[i] - 0.3 for i in range(3)): hit = True; parts.add(b)
        bad += hit
    return low, bad, parts


def sheet(R, path, frames, views, cell=(380, 330), scale=3.3, cols=4, gain=1.7):
    """frames: [(label, pose)]; one block of rows per view."""
    from PIL import Image, ImageDraw
    W, H = cell; rows = -(-len(frames) // cols); img = Image.new("RGB", (W * cols, H * rows * len(views)), (30, 30, 36)); d = ImageDraw.Draw(img)
    for vi, cam in enumerate(views):
        top = abs(cam[1]) > 2 * math.hypot(cam[0], cam[2]); oy = H * (0.5 if top else 0.86)
        for i, (label, pose) in enumerate(frames):
            x0, y0 = (i % cols) * W, (vi * rows + i // cols) * H
            img.paste(TT.Image.fromarray(R.render(pose, cam, scale, W, H, W / 2, oy, atlas=R.atlas, gain=gain, bg=(44, 46, 54))), (x0, y0))
            if not top: d.line([(x0, y0 + oy), (x0 + W, y0 + oy)], fill=(90, 92, 100))
            d.rectangle([x0, y0, x0 + W - 1, y0 + H - 1], outline=(20, 20, 24)); d.text((x0 + 6, y0 + 4), label, fill=(235, 235, 160))
    img.save(path)


VIEWS = {"front": (0.45, 0.28, -1.0), "side": (1.0, 0.12, -0.25), "top": (0.0, 1.0, -0.12), "back": (-0.5, 0.3, 1.0), "right": (-1.0, 0.15, -0.3)}
SHEET_VIEWS = {"k1": ("front", "top"), "k2": ("front", "top"), "k3": ("front", "side"), "k4": ("front", "side"), "k5": ("front", "side"), "k6": ("front", "side"),
               "k6b": ("front", "top"), "k7": ("front", "side"), "k8": ("front", "side", "top"), "kturn": ("front", "top"), "enter": ("front", "side"),
               "collapse": ("front", "side"), "phase": ("front", "side"), "parried": ("front", "side"), "death": ("front", "side"),
               "kg": ("front", "side", "top"), "kg_hold": ("front", "side"), "dodge_back": ("front", "side"), "dodge_left": ("front", "top"), "dodge_right": ("front", "top"),
               "k8_roar": ("front", "side"), "kl1": ("front", "top"), "kl2": ("front", "top"), "kl3": ("front", "top"), "kl4": ("front", "side"), "kl5": ("front", "top"), "kl6": ("front", "top"), "kl7": ("front", "side"),
               "parry": ("front", "side"), "flinch": ("front", "side"), "stagger": ("front", "side"),
               "kc": ("front", "side"), "kguard_a": ("front", "side"), "kimp_hold": ("front", "side"), "kslam_hold": ("front", "side"),
               "kleap": ("side",), "kleapc": ("side", "front"), "kskid": ("side",), "kcircle_l": ("front",), "kcircle_r": ("front",), "kstalk": ("side", "front")}


def sheet_frames(name, mv, n=8):
    """Which ticks to show: wind-up start/middle/end, the swing, the follow-through, the recovery."""
    if name in TIMING:
        w, a, r = TIMING[name]
        played = lambda ts: [round(_mapt(name, t) * 2) / 2 for t in ts]                # (ticks as written -> as played)
        if name == "k8": return played([0, 14, 28, 40, 44.5, 46, 55, 64, 68, 80, 82, 96, 104, 107, 110, 114, 120, 132, 150, 158])
        if name == "k7": return played([0, 7, 14, 16, 36, 74, 82, 94])
        if name == "kg": return played([0, 8, 16, 17, 18, 19, 20, 24, 30, 38])
        if name == "kc": return [0, 7, 14, 24, 25, 26, 27, 28, 32, 36, 41, 46]
        if name == "kleapc": return [0, 5, 7, 10, 13, 17, 18, 19, 20, 22, 26, 30]
        if name.startswith("kl"): return [0, round(w / 2), w, w + 1, w + 2, w + a, w + a + 1, w + a + 2, w + a + 3, w + a + 3 + (r - 3) // 2]
        if name in ("k4", "k6b"): return [0, round(w * 0.5), w - 3, w - 1, w, w + 1, w + 2, w + a, w + a + 6, round(w + a + r * 0.6)]
        return [0, round(w * 0.5), w, w + a * 0.4, w + a * 0.75, w + a, w + a + min(5, r // 4), round(w + a + r * 0.6)]
    if name == "kg_hold": return [round(_mapt(name, 19 + t) * 2) / 2 - mv.start for t in (0, 5, 10, 16, 22, 27, 30, 31, 32, 33, 38, 48)]
    if name in ("parry", "flinch"): return [0, 1, 2, 3, 4, 5, 7, 9]
    if name == "kguard_a": return [0, 3, 5, 8]
    if name == "kleap": return [0, 3, 5, 6, 7, 9, 12, 15, 17, 18, 19, 22]
    if name == "kskid": return [0, 1, 2, 3, 5, 8, 9, 10, 11, 12]
    if name in LOOPS: return [0, 2, 4, 6, 8, 10, 12, 14]
    if name == "kimp_hold": return [0, 4, 8, 10, 12, 14, 20, 26, 28, 30, 32, 40]
    if name == "kslam_hold": return [0, 5, 10, 16, 17.5, 19, 20, 22, 24, 26, 32, 38]
    if name == "stagger": return [0, 2, 3, 5, 8, 10, 12, 14, 16, 18]
    if name.startswith("dodge"): return [0, 2, 3, 4, 5, 6, 7, 8, 10, 12]
    if name == "k8_roar": return [0, 3, 5, 7, 9, 12, 16, 20, 24, 27]
    return [round((mv.n - mv.start) * i / (n - 1)) for i in range(n)]


def _pose_at(R, name, t):
    mv, poses = baked(R)[name]; C = clips(R)
    if name in SINGLE: return clip_pose(C[name], t)
    return clip_pose(C[name + "_a"], t) if t <= mv.split else clip_pose(C[name + "_b"], t - mv.split)


def checks(R):
    """The numbers the design asks for, as printable rows."""
    T = tracks(R); C = clips(R); rows = []
    def yaw(p): return math.degrees(math.atan2(p[0], p[2]))
    for mid, tr in T.items():
        if not tr: rows.append(f"{mid:6s} (no track: the server's)"); continue
        w, a, r = TIMING[mid]
        ys = [(q[1][1] + q[2][1]) / 2 for q in tr]; tip = [q[2] for q in tr]; base = [q[1] for q in tr]
        rows.append(f"{mid:6s} t=0..{a}: tip yaw {yaw(tip[0]):+5.0f} -> {yaw(tip[-1]):+5.0f} deg | tip reach {min(math.hypot(p[0], p[2]) for p in tip):.1f}..{max(math.hypot(p[0], p[2]) for p in tip):.1f}"
                    f" | blade y: first 2/3 {min(min(b[1], p[1]) for b, p in zip(base[:len(tr) * 2 // 3], tip[:len(tr) * 2 // 3])):.2f}..{max(max(b[1], p[1]) for b, p in zip(base[:len(tr) * 2 // 3], tip[:len(tr) * 2 // 3])):.2f},"
                    f" last 1/3 {min(min(b[1], p[1]) for b, p in zip(base[len(tr) * 2 // 3:], tip[len(tr) * 2 // 3:])):.2f}..{max(max(b[1], p[1]) for b, p in zip(base[len(tr) * 2 // 3:], tip[len(tr) * 2 // 3:])):.2f}"
                    f" | end base ({base[-1][0]:+.1f},{base[-1][1]:.2f},{base[-1][2]:+.1f}) tip ({tip[-1][0]:+.1f},{tip[-1][1]:.2f},{tip[-1][2]:+.1f})")
    K = Kin(R); rows.append("")
    def at(clip, t, bone, p): return _blocks(_pt(K.world(clip_pose(C[clip], t), (bone,))[bone], p))
    # K8: where each slam lands, and the spin
    tr = T["k8"]; pick = lambda t: tr[int(round(t * 2))]
    for i, h in enumerate(K8_HITS[:3]): rows.append(f"k8 slam {i + 1} lands t={h}: base {pick(h)[1]} tip {pick(h)[2]} (top of the fall t={K8_WINDOWS[i][0]}: tip y {pick(K8_WINDOWS[i][0])[2][1]:.1f})")
    sp = [q for q in tr if K8_WINDOWS[3][0] <= q[0] <= K8_WINDOWS[3][1]]; ang = [yaw(q[2]) for q in sp]
    turn = sum(abs((b - a + 180) % 360 - 180) for a, b in zip(ang, ang[1:]))
    rows.append(f"k8 spin t={K8_WINDOWS[3][0]}..{K8_WINDOWS[3][1]}: the tip turns {turn:.0f} deg | blade y {min(min(q[1][1], q[2][1]) for q in sp):.2f}..{max(max(q[1][1], q[2][1]) for q in sp):.2f} | tip reach {min(math.hypot(q[2][0], q[2][2]) for q in sp):.1f}..{max(math.hypot(q[2][0], q[2][2]) for q in sp):.1f}")
    # the hand on a sword stuck in the ground, the head of a broken stance
    for mid, (a, b) in STUCK.items():
        hs = [at(mid + "_b", t, "sword", GRIP) for t in range(a, b + 1)]; tips = [at(mid + "_b", t, "sword", BLADE[1]) for t in range(a, b + 1)]
        rows.append(f"{mid} stuck t={a}..{b} of {mid}_b: gripping hand y {min(h[1] for h in hs):.2f}..{max(h[1] for h in hs):.2f} at ({hs[0][0]:+.1f}, z {hs[0][2]:+.1f}) | the point moves {max(math.dist(q, tips[0]) for q in tips):.2f} blocks")
    hd = at("collapse_a", 20, "head", (0, 41.5, 0)); rows.append(f"collapse_a last frame: head at y {hd[1]:.2f}, {hd[2]:+.2f} ahead, {hd[0]:+.2f} to his right")
    same = max(abs(a - b) for bn, ch in C["k1_a"]["bones"].items() for kind, keys in ch.items() for tk, v in keys.items() if float(tk) <= 7 * TICK + 1e-6
               for a, b in zip(v, C["k6b_a"]["bones"].get(bn, {}).get(kind, {}).get(tk, [9e9] * 3)))
    rows.append(f"k6b_a against k1_a, ticks 0..7: biggest difference {same:.3f} deg")
    # round 2: the thrusts stay on the line, the grab, the hold, the dodges, the roar
    for mid in ("k4", "k6b"):
        rows.append(f"{mid} active: blade |x| at most {max(max(abs(q[1][0]), abs(q[2][0])) for q in T[mid]):.2f} blocks off the centre line (base and tip, every half tick)")
    pm = [at("kg_b", h / 2.0, "leftHand", PALM) for h in range(2 * TIMING["kg"][1] + 1)]
    rows.append("kg palm, active half ticks: " + " ".join(f"({p[0]:+.1f},{p[1]:.2f},{p[2]:.1f})" for p in pm))
    a_, b_ = clip_pose(C["kg_b"], KG_CATCH), clip_pose(C["kg_hold"], 0)
    rows.append(f"kg_hold first frame against kg_b tick {KG_CATCH}: biggest difference {max(abs(x - y) for n in set(a_) | set(b_) if n != 'pos' for x, y in zip(a_.get(n, (0, 0, 0)), b_.get(n, (0, 0, 0)))):.3f} (deg / units)")
    kp = kg_path(R); rows.append("kg_path (palm, blocks): " + " ".join(f"t{t}=({kp[t][0]:+.1f},{kp[t][1]:.2f},{kp[t][2]:+.1f})" for t in (0, 4, 8, 12, 17, 21, 24, 25)))
    pe = [at("kg_hold", t, "leftHand", PALM) for t in (26, 27, 28)]; rows.append("kg_hold palm after the release, t=26,27,28: " + " ".join(f"({p[0]:+.1f},{p[1]:.2f},{p[2]:+.1f})" for p in pe))
    ip, sp = kimp_path(R), kslam_path(R); fmt = lambda p: f"({p[0]:+.1f},{p[1]:.2f},{p[2]:+.1f})"
    rows.append("kimp_path (chest, blocks): " + " ".join(f"t{t}={fmt(ip[t])}" for t in (0, 4, 8, 11, 12, 14, 20, 26, 28, 30)) + f" | at the stab the hand has it at {fmt([v - (THROAT if i == 1 else 0) for i, v in enumerate(_at(R, 'kimp_hold', KIMP_STAB, 'leftHand', PALM))])}")
    rows.append("kslam_path (victim, blocks): " + " ".join(f"t{t}={fmt(sp[t])}" for t in (0, 5, 10, 16, 17, 18, 19, 26)) + " | the stamping foot at t24: " + fmt(_at(R, "kslam_hold", KSLAM_STOMP, "rightFoot", (-2.7, 1.2, -3.0))))
    for nm in ("kimp_hold", "kslam_hold"):
        a_, b_ = clip_pose(C["kg_b"], KG_CATCH), clip_pose(C[nm], 0)
        rows.append(f"{nm} first frame against kg_b tick {KG_CATCH}: biggest difference {max(abs(x - y) for n in set(a_) | set(b_) if n != 'pos' for x, y in zip(a_.get(n, (0, 0, 0)), b_.get(n, (0, 0, 0)))):.3f}")
    la, kt = lhand_a(R), kc_tip(R)
    rows.append(f"LHAND_A {LHAND_A} (baked: {la}, off by {math.dist(la, LHAND_A):.2f}) | KC_TIP {KC_TIP} (baked: {kt}, off by {math.dist(kt, KC_TIP):.2f})")
    gt = [_at(R, "kguard_a", 8, "sword", q) for q in (GRIP, BLADE[1])]; rows.append(f"kguard_a last frame: grip {fmt(gt[0])} point {fmt(gt[1])}")
    pa = parry_at(R); rows.append(f"parry: the blade at tick {PARRY_TICK} is at ({pa[0]:+.2f},{pa[1]:.2f},{pa[2]:+.2f}); PARRY_AT says {PARRY_AT} (off by {math.dist(pa, PARRY_AT):.2f} blocks)")
    for name in ("dodge_back", "dodge_left", "dodge_right", "k8_roar", "kg_hold", "parry", "flinch", "stagger", "kimp_hold", "kslam_hold", "kleap", "kskid"):
        c = C[name]; n = int(round(c["animation_length"] / TICK)); last = clip_pose(c, n); rp = c["bones"].get("root", {}).get("position", {})
        rows.append(f"{name}: {n} ticks | last frame furthest from rest {max([abs(v) for b, val in last.items() if b != 'pos' for v in val] + [0.0]):.3f} | root x/z travel {max([max(abs(v[0]), abs(v[2])) for v in rp.values()] + [0.0]):.2f} units, y {min([v[1] for v in rp.values()] + [0.0]) / 8:+.2f}..{max([v[1] for v in rp.values()] + [0.0]) / 8:+.2f} blocks")
    for name in LOOPS + ("kleapc_a", "kleapc_b"):
        c = C[name]; n = int(round(c["animation_length"] / TICK)); a_, b_ = clip_pose(c, 0), clip_pose(c, n); rp = c["bones"].get("root", {}).get("position", {})
        rows.append(f"{name}: {n} ticks, loop {c['loop']} | last frame against first {max(abs(x - y) for k in set(a_) | set(b_) if k != 'pos' for x, y in zip(a_.get(k, (0, 0, 0)), b_.get(k, (0, 0, 0)))):.3f}"
                    f" | root x/z travel {max([max(abs(v[0]), abs(v[2])) for v in rp.values()] + [0.0]):.2f} units, y {min([v[1] for v in rp.values()] + [0.0]) / 8:+.2f}..{max([v[1] for v in rp.values()] + [0.0]) / 8:+.2f} blocks")
    st = kskid_tip(R); rows.append("KSKID_TIP t3..8 baked: " + " ".join(fmt(q) for q in st) + f" | off the constant by {max(math.dist(x, y) for x, y in zip(st, KSKID_TIP)):.2f}")
    rows.append(f"KLEAP_TRAVEL {KLEAP_TRAVEL}"); rows.append(f"KLEAPC_TRAVEL {KLEAPC_TRAVEL}"); rows.append(f"KSKID_TRAVEL {KSKID_TRAVEL}")
    f0 = clip_pose(C["k8_a"], 0); rows.append(f"k8_a first frame furthest from rest {max([abs(v) for b, val in f0.items() if b != 'pos' for v in val] + [0.0]):.3f}")
    rows.append("")
    for name, c in C.items():
        low, bad, parts = audit(R, c)
        rows.append(f"{name:11s} {int(round(c['animation_length'] / TICK)):4d} ticks, {len(c['bones']):3d} bones | lowest foot/knee y {low / 8:+.2f} blocks | blade inside body: {bad} ticks {sorted(parts) if parts else ''}")
    return rows


if __name__ == "__main__":
    import sys, os, time
    out = sys.argv[1]; only = sys.argv[2:]; os.makedirs(out, exist_ok=True)
    t0 = time.time(); R = TT.king(); R.build("geometry.bw.thorn_king", os.path.join(out, "_king_tex.png"))
    t1 = time.time(); B = baked(R); C = clips(R); T = tracks(R); print(f"clips + tracks: {time.time() - t1:.1f} s ({len(C)} clips)")
    for name, (mv, poses) in B.items():
        if only and name not in only: continue
        ticks = sheet_frames(name, mv); w, a, r = TIMING.get(name, (0, 0, 0)); fr = []
        for t in ticks:
            tag = "" if name not in TIMING else "wind-up" if t < w else "ACTIVE" if t <= w + a else "recovery"
            if name == "kimp_hold": tag = "lift" if t < 8 else "STAB" if t <= 14 else "raise" if t < 26 else "FLING" if t <= 32 else "recovery"
            if name == "kslam_hold": tag = "lift" if t < 10 else "pause" if t < 16 else "SMASH" if t <= 20 else "STAMP" if t <= 26 else "recovery"
            if name == "kg_hold": tag = "lift" if t < KG_BEATS[1] else "hold" if t < KG_BEATS[2] else "cock" if t < KG_BEATS[3] else "THROW" if t <= KG_BEATS[5] else "recovery"
            fr.append((f"{name} t={t:g} {tag}", _pose_at(R, name, t)))
        big = len(fr) > 8
        for v in SHEET_VIEWS.get(name, ("front", "side")):
            sheet(R, os.path.join(out, f"{name}_{v}.png"), fr, [VIEWS[v]], cols=5 if big else 4, cell=(376, 330) if big else (470, 400), scale=3.3 if big else 4.3, gain=2.3 if v == "side" else 1.7)
    print("\n".join(checks(R)))
    print(f"total {time.time() - t0:.1f} s")
