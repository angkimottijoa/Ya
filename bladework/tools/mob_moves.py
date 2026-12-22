"""Knight-grade motions for the Arcania field monsters (the Thorn-Crowned King's grammar, scaled to plain mobs).

Every attack is two clips, as the King's: `<move>_a` - the wind-up, held on its last frame for as long as the server wants to
show it - and `<move>_b` - the blow and the recovery, back to rest. Around them: a guard (`ready`), flinch, stagger, stun,
a blade stuck in the ground, parry, three dodges, circling left and right and a stalking walk.

How a clip is made: a list of key poses, each with an easing; every channel is baked to one key per tick (0.05 s) with
- lag: the parts further down a chain (forearm, head, tail, wings) start and stop a little after what carries them,
- spring: forearms, tails, wings and capes are run through a damped spring, so a blow snaps through and settles,
- legs that hang from the body are counter-turned, so the hips twist without the feet sliding.

Rigs: one set of clips per Arcania animation template (biped, quad, spider, flyer, wisp, slime, serpent), each written on
that template's bone names. Joints have several names across the models (arm_r_jt / fore_r / forearm_r ...): every name
gets the same track (a bone a model does not have is ignored by the game). The five one-off rigs reuse the biped clips
on their own bones (ALIAS).

Units as the game's: degrees, model pixels; he faces -z, his right is -x. A limb hanging down: rx < 0 swings it forward and
up; the right arm's rz > 0 lifts it out to the side (the left arm's rz < 0). The body: rx > 0 bows forward, ry > 0 turns to
his right, rz > 0 leans to his left.

    python3 tools/mob_moves.py            writes RP/animations/bw_rpg_mobs.animation.json and BP/scripts/rpg_rigs.js
"""
import glob
import json
import math
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TICK = 0.05
PREFIX = "animation.bw.rm."

# ------------------------------------------------------------------------------------------------------------------
# easing and baking
# ------------------------------------------------------------------------------------------------------------------
EASE = {
    "l": lambda u: u,
    "io": lambda u: u * u * (3 - 2 * u),
    "i": lambda u: u * u * u,
    "o": lambda u: 1 - (1 - u) ** 3,
    "oo": lambda u: 1 - (1 - u) ** 5,                      # a whip: almost all of it in the first ticks
    "ob": lambda u: 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2,   # out, past the mark and back
}

# chain depth -> lag in ticks; and the channels that ride a spring
LAG = {"arm": 0.3, "jt": 0.7, "head": 0.8, "tail": 1.5, "wing": 0.8, "cape": 2.0, "jaw": 0.4}
SPRING = {"jt": (0.7, 0.58), "tail": (0.3, 0.55), "wing": (0.45, 0.6), "cape": (0.25, 0.5), "jaw": (0.6, 0.7)}


def kind(ch):
    n = ch.split(":")[0]
    if n.endswith("_jt") or re.match(r"(fore|forearm|shin)_", n):
        return "jt"
    if n.startswith(("arm_", "leg_")):
        return "arm"
    for k in ("head", "tail", "wing", "cape", "jaw"):
        if n.startswith(k):
            return k
    return None


class Clip:
    """keys: [(tick, ease, {channel: [x, y, z]})]. Channels: bone names (rotation), `bone@p` (position), `bone@s` (scale)."""

    def __init__(self, ticks, keys, loop=False, hold=False, start=None, settle=True):
        self.ticks, self.keys, self.loop, self.hold, self.start, self.settle = ticks, keys, loop, hold, start or {}, settle

    def channels(self):
        out = set(self.start)
        for _, _, p in self.keys:
            out |= set(p or ())
        return out

    def track(self, ch):
        """Piecewise curve for one channel: [(tick, value, ease)], carried over keys that do not mention it."""
        neutral = [1, 1, 1] if ch.endswith("@s") else [0, 0, 0]
        pts = [(0, self.start.get(ch, neutral), "l")]
        for t, e, p in self.keys:
            if p is REST:
                pts.append((t, neutral, e))
            elif ch in p:
                if t == 0:
                    pts[0] = (0, p[ch], "l")
                else:
                    pts.append((t, p[ch], e))
        if pts[-1][0] < self.ticks:
            pts.append((self.ticks, pts[-1][1], "l"))
        return pts


def sample(pts, t, loop, T):
    if loop:
        t %= T
    t = min(max(t, 0), pts[-1][0])
    for (t0, v0, _), (t1, v1, e) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            u = 0 if t1 == t0 else EASE[e]((t - t0) / (t1 - t0))
            return [a + (b - a) * u for a, b in zip(v0, v1)]
    return list(pts[-1][1])


def bake(clip):
    T, out = clip.ticks, {}
    for ch in sorted(clip.channels()):
        pts = clip.track(ch)
        k = kind(ch) if "@" not in ch else None
        lag = LAG.get(k, 0)
        n = T + 1
        vals = [sample(pts, i - lag, clip.loop, T) for i in range(n)]
        if k in SPRING and not ch.endswith(("@p", "@s")):
            kk, dd = SPRING[k]
            y, v = list(vals[0]), [0.0, 0.0, 0.0]
            runs = 3 if clip.loop else 1
            for r in range(runs):
                res = []
                for i in range(n):
                    tgt = vals[i]
                    for j in range(3):
                        a = (tgt[j] - y[j]) * kk - v[j] * dd
                        v[j] += a
                        y[j] += v[j]
                    res.append(list(y))
            vals = res
        if clip.settle and not clip.loop and not clip.hold:          # land exactly where the clip says it ends
            end = pts[-1][1]
            for i in range(max(0, n - 4), n):
                w = (i - (n - 5)) / 4
                vals[i] = [a + (b - a) * w for a, b in zip(vals[i], end)]
        if clip.hold:                                                  # a wind-up ends exactly on its pose (the _b starts there)
            vals[-1] = list(pts[-1][1])
        out[ch] = [[round(x, 2) for x in v] for v in vals]
    return out


def to_json(clip, aliases, legs_in_body=True, body="body", legs=("leg_l", "leg_r")):
    baked = bake(clip)
    if legs_in_body and body in baked:                                 # the hips turn, the feet stay
        b = baked[body]
        for lg in legs:
            cur = baked.get(lg, [[0, 0, 0]] * len(b))
            baked[lg] = [[c[0] - bb[0], c[1] - bb[1], c[2] - bb[2]] for c, bb in zip(cur, b)]
    bones = {}
    for ch, vals in baked.items():
        name, _, what = ch.partition("@")
        key = {"": "rotation", "p": "position", "s": "scale"}[what]
        keys = {}
        for i, v in enumerate(vals):
            if i and i < len(vals) - 1 and vals[i] == vals[i - 1] == vals[i + 1]:
                continue
            keys[f"{i * TICK:.2f}".rstrip("0").rstrip(".") if i else "0.0"] = v
        for nm in [name] + aliases.get(name, []):
            bones.setdefault(nm, {})[key] = keys
    a = {"animation_length": round(clip.ticks * TICK, 2), "bones": bones}
    a["loop"] = True if clip.loop else "hold_on_last_frame" if clip.hold else False
    return a


# ------------------------------------------------------------------------------------------------------------------
# helpers to write poses
# ------------------------------------------------------------------------------------------------------------------
def P(**kw):
    """Pose: bone=[rx, ry, rz]; `body_p` -> body position; `x_s` -> scale of x."""
    out = {}
    for k, v in kw.items():
        if k.endswith("_p"):
            out[k[:-2] + "@p"] = v
        elif k.endswith("_s"):
            out[k[:-2] + "@s"] = v
        else:
            out[k] = v
    return out


def merge(*ps):
    o = {}
    for p in ps:
        o.update(p)
    return o


def crouch(a, drop=None):
    """Both knees bent by `a` (thigh forward, shin back) and the body lowered to keep the feet down."""
    drop = drop if drop is not None else -0.11 * a
    return P(leg_l=[-a, 0, 0], leg_r=[-a, 0, 0], leg_l_jt=[2 * a, 0, 0], leg_r_jt=[2 * a, 0, 0], body_p=[0, drop, 0])


def stance(front="l", a=22, b=14, drop=None):
    """A fighting stance: one foot forward (`front`), the other back, both knees soft."""
    f, k = ("leg_l", "leg_r") if front == "l" else ("leg_r", "leg_l")
    drop = drop if drop is not None else -0.06 * (a + b)
    return {f: [-a, 0, 0], f + "_jt": [a * 1.4, 0, 0], k: [b, 0, 0], k + "_jt": [b * 1.1, 0, 0], "body@p": [0, drop, 0]}


REST = None          # every channel back to neutral


# ------------------------------------------------------------------------------------------------------------------
# arm solver: where the hand goes and which way the blade (the forearm's forward) points -> arm and elbow angles
# ------------------------------------------------------------------------------------------------------------------
def _mat(r):
    """The game's rotation of a bone (raw model space), as joints.rot_raw."""
    a, b, c = (math.radians(t) for t in (-r[0], -r[1], r[2]))
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    Rx = [[1, 0, 0], [0, ca, -sa], [0, sa, ca]]
    Ry = [[cb, 0, sb], [0, 1, 0], [-sb, 0, cb]]
    Rz = [[cc, -sc, 0], [sc, cc, 0], [0, 0, 1]]
    F = [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]

    def mm(A, B):
        return [[sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    return mm(F, mm(Rz, mm(Ry, mm(Rx, F))))


def _mv(M, v):
    return [sum(M[i][k] * v[k] for k in range(3)) for i in range(3)]


def _unit(v):
    n = math.sqrt(sum(t * t for t in v)) or 1
    return [t / n for t in v]


def _fk(p):
    rx, ry, rz, fx = p
    Ra = _mat([rx, ry, rz])
    Rf = _mat([fx, 0, 0])
    elbow = _mv(Ra, [0, -1, 0])
    RaRf = [[sum(Ra[i][k] * Rf[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
    hand = [e + f for e, f in zip(elbow, _mv(RaRf, [0, -1, 0]))]
    return hand, _mv(RaRf, [0, 0, -1])


_SOLVED = {}


def arm(hand, blade, side="r", elbow=None):
    """hand, blade: (to his right, up, forward) - the hand's direction from the shoulder and the blade's direction.
    Returns {arm_X: [rx, ry, rz], arm_X_jt: [fx, 0, 0]} for the game."""
    key = (tuple(hand), tuple(blade), side, elbow)
    if key in _SOLVED:
        return dict(_SOLVED[key])
    h = _unit([-hand[0], hand[1], -hand[2]])
    d = _unit([-blade[0], blade[1], -blade[2]])
    reach = 2 * 0.98 if elbow is None else None
    best = None
    import random
    rnd = random.Random(7)

    def cost(p):
        if not (-150 <= p[3] <= 0):
            return 1e9
        hh, dd = _fk(p)
        L = math.sqrt(sum(t * t for t in hh)) or 1
        c = sum((a / L - b) ** 2 for a, b in zip(hh, h)) * 3 + sum((a - b) ** 2 for a, b in zip(dd, d))
        c += ((L - 1.75) ** 2) * 0.3 if elbow is None else ((p[3] - elbow) / 60) ** 2
        c += (p[1] / 300) ** 2 + (p[2] / 400) ** 2
        return c
    for _ in range(40):
        p = [rnd.uniform(-200, 60), rnd.uniform(-90, 90), rnd.uniform(-90, 90), rnd.uniform(-120, 0)]
        c, step = cost(p), 30.0
        while step > 0.05:
            moved = False
            for i in range(4):
                for sgn in (1, -1):
                    q = list(p)
                    q[i] += sgn * step
                    cq = cost(q)
                    if cq < c:
                        p, c, moved = q, cq, True
            if not moved:
                step *= 0.5
        if best is None or c < best[0]:
            best = (c, p)
    rx, ry, rz, fx = (round(t, 1) for t in best[1])
    out = {f"arm_{side}": [rx, ry, rz], f"arm_{side}_jt": [fx, 0, 0]}
    _SOLVED[key] = out
    return dict(out)

# ------------------------------------------------------------------------------------------------------------------
# BIPED (87 mobs; 54 with a weapon in the right hand)
# ------------------------------------------------------------------------------------------------------------------
def L(hand, blade, elbow=None):
    return arm(hand, blade, "l", elbow)


def R(hand, blade, elbow=None):
    return arm(hand, blade, "r", elbow)


# directions are (to his right, up, forward)
GUARD = merge(stance("l", 16, 10), P(body=[6, 8, 0], head=[-4, -8, 0]), R((0.25, -0.55, 0.8), (-0.15, 0.55, 0.85)),
              L((-0.3, -0.75, 0.6), (0.3, 0.3, 0.9)))


def biped():
    C = {}
    C["ready"] = Clip(6, [(6, "o", GUARD)], hold=True)
    # --- forehand diagonal: cocked high over the right shoulder, the blade lying back; down across to the left hip
    CUTR_A = merge(stance("l", 20, 16), P(body=[-6, 34, -6], head=[-6, -26, 4]), R((0.55, 0.8, -0.15), (0.35, 0.25, -0.9)),
                   L((-0.4, -0.6, 0.7), (0, 0, 1)))
    CUTR_HIT = merge(stance("l", 30, 22), P(body=[16, -30, 6], head=[6, 20, -4]), R((-0.1, -0.15, 1), (-0.75, -0.1, 0.65)),
                     L((-0.5, -0.8, -0.2), (0, 0, 1)))
    CUTR_END = merge(stance("l", 30, 22), P(body=[20, -38, 6], head=[8, 24, -4]), R((-0.65, -0.65, 0.4), (-0.55, -0.75, 0.3)),
                     L((-0.4, -0.85, -0.35), (0, 0, 1)))
    C["cut_r_a"] = Clip(6, [(2, "io", merge(GUARD, R((0.5, 0.2, 0.3), (0.2, 0.8, -0.3)))), (6, "o", CUTR_A)], hold=True)
    C["cut_r_b"] = Clip(16, [(0, "l", CUTR_A), (2, "o", CUTR_HIT), (5, "o", CUTR_END), (8, "l", CUTR_END), (16, "io", REST)])
    # --- backhand: from over the left shoulder out to the right
    CUTL_A = merge(stance("r", 18, 14), P(body=[-4, -34, 4], head=[-4, 26, -2]), R((-0.75, 0.55, 0.2), (-0.45, 0.2, -0.85)),
                   L((-0.2, -0.85, 0.4), (0, 0, 1)))
    CUTL_HIT = merge(stance("l", 22, 20), P(body=[12, 34, -4], head=[4, -22, 2]), R((0.2, -0.1, 1), (0.8, 0, 0.55)),
                     L((-0.6, -0.7, -0.2), (0, 0, 1)))
    CUTL_END = merge(stance("l", 22, 20), P(body=[14, 40, -4], head=[4, -26, 2]), R((0.85, -0.3, 0.3), (0.7, -0.35, -0.5)),
                     L((-0.55, -0.75, -0.3), (0, 0, 1)))
    C["cut_l_a"] = Clip(6, [(6, "o", CUTL_A)], hold=True)
    C["cut_l_b"] = Clip(16, [(0, "l", CUTL_A), (2, "o", CUTL_HIT), (5, "o", CUTL_END), (8, "l", CUTL_END), (16, "io", REST)])
    # --- overhead chop: both hands up behind the head, back arched; all the weight down through the blow
    CHOP_A = merge(crouch(14), P(body=[-14, 6, 0], head=[-12, 0, 0]), R((0.1, 1, -0.15), (0, -0.55, -0.85)), L((-0.1, 1, -0.15), (0, -0.55, -0.85)))
    CHOP_HIT = merge(stance("l", 34, 24, -2.0), P(body=[30, 0, 0], head=[-16, 0, 0]), R((0.05, -0.1, 1), (0, -0.45, 0.9)),
                     L((-0.05, -0.1, 1), (0, -0.45, 0.9)))
    CHOP_END = merge(stance("l", 34, 24, -2.0), P(body=[36, 0, 0], head=[-14, 0, 0]), R((0.05, -0.75, 0.65), (0, -0.95, 0.3)),
                     L((-0.05, -0.75, 0.65), (0, -0.95, 0.3)))
    C["chop_a"] = Clip(8, [(3, "io", merge(GUARD, R((0.3, 0.7, 0.4), (0, 0.7, -0.7)), L((-0.3, 0.7, 0.4), (0, 0.7, -0.7)))), (8, "o", CHOP_A)],
                       hold=True)
    C["chop_b"] = Clip(20, [(0, "l", CHOP_A), (2, "o", CHOP_HIT), (4, "o", CHOP_END), (10, "l", CHOP_END), (20, "io", REST)])
    # --- thrust: drawn back on the right hip, the point ahead; then a long lunge
    THR_A = merge(stance("l", 14, 24), P(body=[-2, 40, 0], head=[0, -34, 0]), R((0.45, -0.55, -0.45), (-0.1, 0.05, 1)),
                  L((-0.2, -0.3, 0.9), (0, 0.3, 1)))
    THR_HIT = merge(stance("l", 44, 30, -2.2), P(body=[18, -16, 0], head=[-12, 12, 0]), R((0.05, -0.05, 1), (0, -0.05, 1)),
                    L((-0.6, -0.7, -0.3), (0, 0, 1)))
    C["thrust_a"] = Clip(6, [(6, "o", THR_A)], hold=True)
    C["thrust_b"] = Clip(16, [(0, "l", THR_A), (2, "oo", THR_HIT), (7, "l", THR_HIT), (16, "io", REST)])
    # --- unarmed: a raking swipe from each side and a two-fist hammer
    SWR_A = merge(stance("l", 16, 12), P(body=[-4, 30, -4], head=[-4, -22, 2]), R((0.75, 0.55, 0.0), (0.3, 0.6, 0.6)),
                  L((-0.3, -0.6, 0.7), (0, 0.4, 1)))
    SWR_HIT = merge(stance("l", 26, 18), P(body=[14, -30, 4], head=[4, 20, -2]), R((-0.45, -0.3, 0.85), (-0.5, -0.6, 0.6)),
                    L((-0.4, -0.85, -0.2), (0, 0, 1)))
    C["swipe_r_a"] = Clip(5, [(5, "o", SWR_A)], hold=True)
    C["swipe_r_b"] = Clip(14, [(0, "l", SWR_A), (2, "oo", SWR_HIT), (6, "l", SWR_HIT), (14, "io", REST)])

    def mirror(p):
        o = {}
        for k, v in p.items():
            k2 = k.replace("_r", "_X").replace("_l", "_r").replace("_X", "_l")
            o[k2] = v if "@" in k else [v[0], -v[1], -v[2]]
        return o
    C["swipe_l_a"] = Clip(5, [(5, "o", mirror(SWR_A))], hold=True)
    C["swipe_l_b"] = Clip(14, [(0, "l", mirror(SWR_A)), (2, "oo", mirror(SWR_HIT)), (6, "l", mirror(SWR_HIT)), (14, "io", REST)])
    SLAM_HIT = merge(CHOP_HIT, R((0.15, -0.35, 0.9), (0, -0.8, 0.6)), L((-0.15, -0.35, 0.9), (0, -0.8, 0.6)))
    C["slam_a"] = Clip(8, [(8, "o", CHOP_A)], hold=True)
    C["slam_b"] = Clip(20, [(0, "l", CHOP_A), (2, "oo", SLAM_HIT), (9, "l", merge(SLAM_HIT, {"body": [38, 0, 0]})), (20, "io", REST)])
    # --- reactions
    C["flinch"] = Clip(9, [(2, "oo", P(body=[-14, -8, 4], head=[-22, 6, 0], arm_r=[-26, 0, 24], arm_l=[-20, 0, -26],
                                       leg_r=[10, 0, 0], leg_r_jt=[8, 0, 0])), (9, "io", REST)])
    C["stagger"] = Clip(18, [(3, "oo", merge(stance("r", 10, 30), P(body=[-24, 18, -8], head=[-26, -10, 6], arm_r=[-70, 0, 58],
                                                                    arm_r_jt=[-30, 0, 0], arm_l=[-50, 0, -64], arm_l_jt=[-30, 0, 0]))),
                             (9, "io", merge(crouch(20), P(body=[18, 6, 4], head=[20, 0, 0], arm_r=[-20, 0, 20], arm_l=[-24, 0, -18]))),
                             (18, "io", REST)])
    SLUMP = merge(crouch(24), P(body=[26, 0, 0], head=[34, 0, 0], arm_r=[16, 0, 8], arm_r_jt=[-10, 0, 0], arm_l=[14, 0, -8],
                                arm_l_jt=[-10, 0, 0]))
    C["stun"] = Clip(30, [(0, "l", SLUMP), (8, "io", merge(SLUMP, {"body": [28, 6, 4], "head": [38, -8, 6]})),
                          (22, "io", merge(SLUMP, {"body": [26, -6, -4], "head": [34, 8, -6]})), (30, "io", SLUMP)], loop=True)
    HEAVE = merge(crouch(30), P(body=[48, 0, 0], head=[-20, 0, 0], arm_r=[-64, 0, 6], arm_r_jt=[-10, 0, 0], arm_l=[-62, 0, -6],
                                arm_l_jt=[-12, 0, 0]))
    C["stuck"] = Clip(12, [(0, "l", HEAVE), (5, "io", merge(HEAVE, {"body": [40, 0, 0], "arm_r": [-52, 0, 6], "arm_l": [-50, 0, -6]})),
                           (12, "io", HEAVE)], loop=True)
    PAR = merge(stance("r", 12, 18), P(body=[-6, -20, 0], head=[-4, 16, 0]), R((-0.1, 0.35, 0.9), (-0.95, 0.3, 0.1)),
                L((-0.3, -0.5, 0.8), (0, 0.4, 1)))
    C["parry"] = Clip(10, [(2, "oo", PAR), (4, "l", merge(PAR, {"body": [-12, -28, 0]})), (10, "io", REST)])
    C["dodge_back"] = Clip(9, [(2, "oo", merge(stance("r", 8, 34), P(body=[-18, 0, 0], head=[10, 0, 0], arm_r=[-30, 0, 30], arm_l=[-30, 0, -30]))),
                               (9, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        C["dodge_" + side] = Clip(9, [(2, "oo", merge(crouch(16), P(root=[0, 0, 16 * s], body=[4, 0, -10 * s], head=[0, 0, -8 * s],
                                                                    arm_r=[-30, 0, 30], arm_l=[-30, 0, -30],
                                                                    leg_l=[-16, 0, -18 * s], leg_r=[-16, 0, -18 * s]))),
                                      (9, "io", REST)])
    # circling: a sideways step in guard, the trailing foot crossing behind
    for side, s in (("l", 1), ("r", -1)):
        A = merge(GUARD, P(body=[6, 8, 4 * s], leg_l=[-10, 0, -14 * s], leg_r=[6, 0, -4 * s], leg_l_jt=[16, 0, 0], leg_r_jt=[10, 0, 0], body_p=[0, -1.2, 0]))
        B = merge(GUARD, P(body=[6, 8, -2 * s], leg_l=[6, 0, 4 * s], leg_r=[-10, 0, 14 * s], leg_l_jt=[10, 0, 0], leg_r_jt=[16, 0, 0], body_p=[0, -0.4, 0]))
        C["circle_" + side] = Clip(16, [(0, "l", A), (8, "io", B), (16, "io", A)], loop=True)
    WA = merge(GUARD, P(leg_l=[-26, 0, 0], leg_l_jt=[30, 0, 0], leg_r=[18, 0, 0], leg_r_jt=[8, 0, 0], body_p=[0, -1.4, 0]))
    WB = merge(GUARD, P(leg_l=[18, 0, 0], leg_l_jt=[8, 0, 0], leg_r=[-26, 0, 0], leg_r_jt=[30, 0, 0], body_p=[0, -1.4, 0]))
    C["stalk"] = Clip(16, [(0, "l", WA), (8, "io", WB), (16, "io", WA)], loop=True)
    return C


# ------------------------------------------------------------------------------------------------------------------
# QUAD (33)
# ------------------------------------------------------------------------------------------------------------------
def quad():
    C = {}
    CR = P(body=[8, 0, 0], body_p=[0, -1.5, 0], head=[6, 0, 0], leg_fl=[-22, 0, 0], leg_fr=[-22, 0, 0], leg_fl_jt=[36, 0, 0], leg_fr_jt=[36, 0, 0],
           leg_bl=[-14, 0, 0], leg_br=[-14, 0, 0], leg_bl_jt=[-26, 0, 0], leg_br_jt=[-26, 0, 0], tail=[-20, 0, 0])
    C["ready"] = Clip(6, [(6, "o", CR)], hold=True)
    BITE_A = merge(CR, P(body=[-8, 0, 0], body_p=[0, -1.0, 1.5], head=[-26, 0, 0], jaw=[24, 0, 0], tail=[-34, 0, 0]))
    BITE_HIT = P(body=[12, 0, 0], body_p=[0, -1.4, -3.5], head=[26, 0, 0], jaw=[0, 0, 0], leg_fl=[-40, 0, 0], leg_fr=[-34, 0, 0],
                 leg_fl_jt=[10, 0, 0], leg_fr_jt=[14, 0, 0], leg_bl=[26, 0, 0], leg_br=[22, 0, 0], tail=[10, 0, 0])
    C["bite_a"] = Clip(6, [(6, "o", BITE_A)], hold=True)
    C["bite_b"] = Clip(14, [(0, "l", BITE_A), (2, "oo", merge(BITE_HIT, {"jaw": [30, 0, 0]})), (3, "oo", BITE_HIT),
                            (6, "l", merge(BITE_HIT, {"head": [30, 14, 0]})), (14, "io", REST)])
    SW_A = merge(CR, P(body=[-14, 10, 6], body_p=[0, 0.5, 0], head=[-10, -12, 0], leg_fr=[-96, 0, 18], leg_fr_jt=[50, 0, 0], tail=[-30, 10, 0]))
    SW_HIT = P(body=[14, -10, -4], body_p=[0, -1.4, -1], head=[16, 10, 0], leg_fr=[18, 0, -16], leg_fr_jt=[6, 0, 0], leg_fl=[-10, 0, 0],
               tail=[0, -14, 0])
    C["swipe_a"] = Clip(6, [(6, "o", SW_A)], hold=True)
    C["swipe_b"] = Clip(14, [(0, "l", SW_A), (3, "oo", SW_HIT), (14, "io", REST)])
    PO_A = merge(CR, P(body=[-6, 0, 0], body_p=[0, -2.6, 1.5], leg_bl=[-34, 0, 0], leg_br=[-34, 0, 0], leg_bl_jt=[-44, 0, 0], leg_br_jt=[-44, 0, 0],
                       head=[-8, 0, 0], tail=[-40, 0, 0]))
    PO_AIR = P(body=[-12, 0, 0], body_p=[0, 1.5, -3], leg_fl=[-70, 0, 0], leg_fr=[-70, 0, 0], leg_fl_jt=[20, 0, 0], leg_fr_jt=[20, 0, 0],
               leg_bl=[50, 0, 0], leg_br=[50, 0, 0], leg_bl_jt=[0, 0, 0], leg_br_jt=[0, 0, 0], head=[10, 0, 0], jaw=[26, 0, 0], tail=[20, 0, 0])
    PO_LAND = P(body=[16, 0, 0], body_p=[0, -2, -2], leg_fl=[-30, 0, 0], leg_fr=[-30, 0, 0], leg_fl_jt=[40, 0, 0], leg_fr_jt=[40, 0, 0],
                leg_bl=[10, 0, 0], leg_br=[10, 0, 0], head=[24, 0, 0], jaw=[0, 0, 0])
    C["pounce_a"] = Clip(8, [(8, "o", PO_A)], hold=True)
    C["pounce_b"] = Clip(20, [(0, "l", PO_A), (4, "o", PO_AIR), (8, "oo", PO_LAND), (20, "io", REST)])
    C["flinch"] = Clip(9, [(2, "oo", P(body=[-10, 8, 6], head=[-24, -10, 0], body_p=[0, 0, 1.2], tail=[-26, 0, 0])), (9, "io", REST)])
    C["stagger"] = Clip(18, [(3, "oo", P(body=[-14, 16, 12], head=[-26, -16, 10], body_p=[0, 0, 2], leg_fl=[20, 0, -14], leg_fr=[-10, 0, 10],
                                         tail=[-30, 20, 0])), (9, "io", P(body=[10, -6, -6], head=[16, 6, 0], body_p=[0, -1.4, 0])), (18, "io", REST)])
    LIE = P(body=[0, 0, 0], body_p=[0, -3.2, 0], head=[22, 0, 0], leg_fl=[-60, 0, 10], leg_fr=[-60, 0, -10], leg_fl_jt=[70, 0, 0],
            leg_fr_jt=[70, 0, 0], leg_bl=[60, 0, 10], leg_br=[60, 0, -10], leg_bl_jt=[-70, 0, 0], leg_br_jt=[-70, 0, 0], tail=[30, 0, 0])
    C["stun"] = Clip(30, [(0, "l", LIE), (15, "io", merge(LIE, {"head": [26, 10, 6]})), (30, "io", LIE)], loop=True)
    C["stuck"] = C["stun"]
    C["parry"] = Clip(10, [(2, "oo", P(body=[-10, 0, 0], head=[-20, 0, 0], body_p=[0, 0, 1])), (10, "io", REST)])
    C["dodge_back"] = Clip(9, [(2, "oo", P(body=[-14, 0, 0], body_p=[0, 1, 1], leg_fl=[-30, 0, 0], leg_fr=[-30, 0, 0], leg_bl=[30, 0, 0],
                                           leg_br=[30, 0, 0])), (9, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        C["dodge_" + side] = Clip(9, [(2, "oo", P(body=[0, 10 * s, 14 * s], head=[0, -14 * s, 0], leg_fl=[0, 0, -20 * s], leg_bl=[0, 0, -20 * s],
                                                  leg_fr=[0, 0, -20 * s], leg_br=[0, 0, -20 * s])), (9, "io", REST)])
    for side, s in (("l", 1), ("r", -1)):
        A = merge(CR, P(body=[8, 6 * s, 4 * s], head=[6, -14 * s, 0], leg_fl=[-22, 0, -12 * s], leg_br=[-14, 0, -12 * s], leg_fr=[-18, 0, 4 * s],
                        leg_bl=[-10, 0, 4 * s]))
        B = merge(CR, P(body=[8, 6 * s, -2 * s], head=[6, -14 * s, 0], leg_fl=[-18, 0, 4 * s], leg_br=[-10, 0, 4 * s], leg_fr=[-22, 0, -12 * s],
                        leg_bl=[-14, 0, -12 * s], body_p=[0, -1.1, 0]))
        C["circle_" + side] = Clip(14, [(0, "l", A), (7, "io", B), (14, "io", A)], loop=True)
    A = merge(CR, P(leg_fl=[-34, 0, 0], leg_br=[-26, 0, 0], leg_fr=[-6, 0, 0], leg_bl=[0, 0, 0]))
    B = merge(CR, P(leg_fl=[-6, 0, 0], leg_br=[0, 0, 0], leg_fr=[-34, 0, 0], leg_bl=[-26, 0, 0]))
    C["stalk"] = Clip(16, [(0, "l", A), (8, "io", B), (16, "io", A)], loop=True)
    return C


# ------------------------------------------------------------------------------------------------------------------
# SPIDER (15) - eight legs leg_l1..4 / leg_r1..4 spread sideways; claws on crabs
# ------------------------------------------------------------------------------------------------------------------
def legs8(fn):
    out = {}
    for i in range(1, 5):
        for side, s in (("l", 1), ("r", -1)):
            out[f"leg_{side}{i}"] = fn(i, s)
    return out


def spider():
    C = {}
    LOW = merge(P(body_p=[0, -1, 0]), legs8(lambda i, s: [0, 0, 8 * s]))
    C["ready"] = Clip(6, [(6, "o", LOW)], hold=True)
    REAR = merge(P(body=[-28, 0, 0], body_p=[0, 1.5, 1.5], head=[-10, 0, 0], claw_l=[-60, 0, -20], claw_r=[-60, 0, 20]),
                 legs8(lambda i, s: [0, -10 * s, -52 * s] if i == 1 else [0, -6 * s, -30 * s] if i == 2 else [0, 0, 6 * s]),
                 {f"leg_{sd}1_jt": [0, 0, 40 * s] for sd, s in (("l", 1), ("r", -1))})
    STAB = merge(P(body=[18, 0, 0], body_p=[0, -1.5, -2], head=[12, 0, 0], claw_l=[30, 0, 10], claw_r=[30, 0, -10]),
                 legs8(lambda i, s: [0, 12 * s, 26 * s] if i == 1 else [0, 6 * s, 12 * s] if i == 2 else [0, 0, -4 * s]),
                 {f"leg_{sd}1_jt": [0, 0, -10 * s] for sd, s in (("l", 1), ("r", -1))})
    C["stab_a"] = Clip(7, [(7, "o", REAR)], hold=True)
    C["stab_b"] = Clip(16, [(0, "l", REAR), (3, "oo", STAB), (7, "l", STAB), (16, "io", REST)])
    BA = merge(P(body=[-8, 0, 0], body_p=[0, 0, 1.5], head=[-20, 0, 0], claw_l=[-30, -20, 0], claw_r=[-30, 20, 0]), legs8(lambda i, s: [0, 0, 10 * s]))
    BH = merge(P(body=[14, 0, 0], body_p=[0, -1, -3], head=[24, 0, 0], claw_l=[10, 30, 0], claw_r=[10, -30, 0]),
               legs8(lambda i, s: [0, 14 * s, -6 * s] if i <= 2 else [0, -10 * s, 4 * s]))
    C["bite_a"] = Clip(5, [(5, "o", BA)], hold=True)
    C["bite_b"] = Clip(13, [(0, "l", BA), (2, "oo", BH), (13, "io", REST)])
    C["flinch"] = Clip(9, [(2, "oo", merge(P(body=[-12, 0, 6], body_p=[0, 0.6, 1]), legs8(lambda i, s: [0, 0, -14 * s]))), (9, "io", REST)])
    C["stagger"] = Clip(18, [(3, "oo", merge(P(body=[-16, 20, 14], body_p=[0, 0.8, 2]), legs8(lambda i, s: [0, 18 * s, -20 * s]))),
                             (10, "io", merge(P(body=[8, -6, -6], body_p=[0, -1, 0]), legs8(lambda i, s: [0, -6 * s, 10 * s]))), (18, "io", REST)])
    CURL = merge(P(body_p=[0, -2.5, 0], body=[4, 0, 0]), legs8(lambda i, s: [0, 0, -36 * s]),
                 {f"leg_{sd}{i}_jt": [0, 0, 50 * s] for sd, s in (("l", 1), ("r", -1)) for i in range(1, 5)})
    C["stun"] = Clip(24, [(0, "l", CURL), (12, "io", merge(CURL, {"body": [8, 6, 0]})), (24, "io", CURL)], loop=True)
    C["stuck"] = C["stun"]
    C["parry"] = Clip(10, [(2, "oo", REAR), (10, "io", REST)])
    C["dodge_back"] = Clip(9, [(2, "oo", merge(P(body=[-10, 0, 0], body_p=[0, 1, 1.5]), legs8(lambda i, s: [0, 10 * s, 0]))), (9, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        C["dodge_" + side] = Clip(9, [(2, "oo", merge(P(body=[0, 0, 12 * s]), legs8(lambda i, ss: [0, 0, 18 * s]))), (9, "io", REST)])
    for side, s in (("l", 1), ("r", -1)):
        A = merge(LOW, legs8(lambda i, ss: [0, (14 if i % 2 else -14) * ss, (8 + (16 if i % 2 else 0)) * ss]))
        B = merge(LOW, legs8(lambda i, ss: [0, (-14 if i % 2 else 14) * ss, (8 + (0 if i % 2 else 16)) * ss]))
        C["circle_" + side] = Clip(10, [(0, "l", A), (5, "io", B), (10, "io", A)], loop=True)
    C["stalk"] = C["circle_l"]
    return C


# ------------------------------------------------------------------------------------------------------------------
# FLYER (19): wings, a head that pecks, legs that rake
# ------------------------------------------------------------------------------------------------------------------
def flyer():
    C = {}
    UP = P(wing_l=[0, 10, -50], wing_r=[0, -10, 50], body=[-10, 0, 0], head=[-12, 0, 0], leg_l=[-30, 0, 0], leg_r=[-30, 0, 0], tail=[-12, 0, 0])
    C["ready"] = Clip(6, [(6, "o", UP)], hold=True)
    PECK_A = merge(UP, P(body=[-20, 0, 0], body_p=[0, 1, 2], head=[-34, 0, 0], neck=[-20, 0, 0], jaw=[30, 0, 0]))
    PECK = P(wing_l=[0, -20, 30], wing_r=[0, 20, -30], body=[22, 0, 0], body_p=[0, -1, -4], head=[30, 0, 0], neck=[20, 0, 0], jaw=[0, 0, 0],
             leg_l=[20, 0, 0], leg_r=[20, 0, 0], tail=[20, 0, 0])
    C["peck_a"] = Clip(6, [(6, "o", PECK_A)], hold=True)
    C["peck_b"] = Clip(14, [(0, "l", PECK_A), (2, "oo", PECK), (6, "l", PECK), (14, "io", REST)])
    BUF_A = P(wing_l=[-20, 30, -80], wing_r=[-20, -30, 80], body=[-26, 0, 0], body_p=[0, 2, 1], head=[-10, 0, 0], leg_l=[-60, 0, 0], leg_r=[-60, 0, 0],
              leg_l_jt=[40, 0, 0], leg_r_jt=[40, 0, 0])
    BUF = P(wing_l=[30, -30, 40], wing_r=[30, 30, -40], body=[10, 0, 0], body_p=[0, -1, -2], head=[10, 0, 0], leg_l=[-80, 0, 0], leg_r=[-80, 0, 0],
            leg_l_jt=[-10, 0, 0], leg_r_jt=[-10, 0, 0])
    C["buffet_a"] = Clip(7, [(7, "o", BUF_A)], hold=True)
    C["buffet_b"] = Clip(16, [(0, "l", BUF_A), (3, "oo", BUF), (8, "io", merge(BUF, {"wing_l": [0, 0, -20], "wing_r": [0, 0, 20]})), (16, "io", REST)])
    C["flinch"] = Clip(9, [(2, "oo", P(wing_l=[0, 0, -70], wing_r=[0, 0, 70], body=[-18, 0, 8], head=[-24, 0, 0], body_p=[0, 1, 1])), (9, "io", REST)])
    C["stagger"] = Clip(18, [(3, "oo", P(wing_l=[0, 20, -90], wing_r=[0, -20, 30], body=[-24, 20, 24], head=[-20, -20, 0], body_p=[0, 1.5, 2])),
                             (10, "io", P(wing_l=[0, 0, 20], wing_r=[0, 0, -20], body=[16, -6, -6], body_p=[0, -1, 0])), (18, "io", REST)])
    DOWN = P(wing_l=[0, 0, 40], wing_r=[0, 0, -40], body=[20, 0, 0], body_p=[0, -2.5, 0], head=[30, 0, 0], leg_l=[40, 0, 0], leg_r=[40, 0, 0])
    C["stun"] = Clip(24, [(0, "l", DOWN), (12, "io", merge(DOWN, {"wing_l": [0, 0, 30], "head": [34, 10, 0]})), (24, "io", DOWN)], loop=True)
    C["stuck"] = C["stun"]
    C["parry"] = Clip(10, [(2, "oo", BUF_A), (10, "io", REST)])
    C["dodge_back"] = Clip(9, [(2, "oo", merge(BUF_A, {"body@p": [0, 2, 2]})), (9, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        C["dodge_" + side] = Clip(9, [(2, "oo", P(body=[0, 0, 30 * s], wing_l=[0, 0, -60], wing_r=[0, 0, 60])), (9, "io", REST)])
    for side, s in (("l", 1), ("r", -1)):
        A = merge(UP, P(body=[-10, 0, 14 * s], wing_l=[0, 10, -70], wing_r=[0, -10, 20]))
        B = merge(UP, P(body=[-10, 0, 14 * s], wing_l=[0, 10, -10], wing_r=[0, -10, 70]))
        C["circle_" + side] = Clip(10, [(0, "l", A), (5, "io", B), (10, "io", A)], loop=True)
    C["stalk"] = Clip(10, [(0, "l", merge(UP, {"wing_l": [0, 10, -70], "wing_r": [0, -10, 70]})), (5, "io", merge(UP, {"wing_l": [0, 0, 10], "wing_r": [0, 0, -10]})),
                           (10, "io", merge(UP, {"wing_l": [0, 10, -70], "wing_r": [0, -10, 70]}))], loop=True)
    return C


# ------------------------------------------------------------------------------------------------------------------
# WISP (15) and SLIME (3): one body - squash and stretch;  SERPENT (4): a chain of segments
# ------------------------------------------------------------------------------------------------------------------
def blob(wisp):
    C = {}
    lift = 2 if wisp else 0
    SQ = P(body_s=[1.25, 0.72, 1.25], body_p=[0, lift, 0])
    C["ready"] = Clip(6, [(6, "o", SQ)], hold=True)
    A = P(body_s=[1.35, 0.6, 1.35], body_p=[0, lift - (0 if wisp else 0), 2], body=[-10 if wisp else 0, 0, 0],
          arm_l=[-60, 0, -40], arm_r=[-60, 0, 40], arm_l_jt=[-40, 0, 0], arm_r_jt=[-40, 0, 0])
    HIT = P(body_s=[0.75, 1.3, 1.25] if wisp else [0.8, 1.5, 0.8], body_p=[0, lift + (0 if wisp else 4), -5 if wisp else -2],
            body=[24 if wisp else 0, 0, 0], arm_l=[-90, 0, 10], arm_r=[-90, 0, -10], arm_l_jt=[0, 0, 0], arm_r_jt=[0, 0, 0])
    LAND = P(body_s=[1.45, 0.55, 1.45], body_p=[0, lift, -2])
    name = "dash" if wisp else "slam"
    C[name + "_a"] = Clip(7, [(7, "o", A)], hold=True)
    C[name + "_b"] = Clip(16, [(0, "l", A), (3, "oo", HIT), (6, "o", LAND), (10, "io", P(body_s=[0.92, 1.1, 0.92], body_p=[0, lift, 0])),
                               (16, "io", REST)])
    C["flinch"] = Clip(9, [(2, "oo", P(body_s=[1.2, 0.8, 1.2], body=[-14, 0, 8], body_p=[0, lift, 1])), (5, "io", P(body_s=[0.9, 1.12, 0.9])),
                           (9, "io", REST)])
    C["stagger"] = Clip(18, [(3, "oo", P(body_s=[1.3, 0.7, 1.3], body=[-20, 12, 14], body_p=[0, lift, 2])),
                             (8, "io", P(body_s=[0.85, 1.2, 0.85], body=[10, -6, -8])), (13, "io", P(body_s=[1.1, 0.92, 1.1])), (18, "io", REST)])
    SAG = P(body_s=[1.3, 0.7, 1.3], body_p=[0, -1 if wisp else 0, 0])
    C["stun"] = Clip(24, [(0, "l", SAG), (12, "io", P(body_s=[1.2, 0.78, 1.2], body=[6, 0, 6])), (24, "io", SAG)], loop=True)
    C["stuck"] = C["stun"]
    C["parry"] = Clip(10, [(2, "oo", P(body_s=[0.8, 1.2, 0.8])), (10, "io", REST)])
    C["dodge_back"] = Clip(9, [(2, "oo", P(body_s=[0.8, 1.2, 1.3], body_p=[0, lift, 2])), (9, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        C["dodge_" + side] = Clip(9, [(2, "oo", P(body_s=[1.3, 1.0, 0.8], body=[0, 0, 16 * s])), (9, "io", REST)])
    for side, s in (("l", 1), ("r", -1)):
        C["circle_" + side] = Clip(12, [(0, "l", P(body_s=[1.1, 0.9, 1.1], body=[0, 0, 8 * s])), (6, "io", P(body_s=[0.94, 1.08, 0.94], body=[0, 0, 4 * s])),
                                        (12, "io", P(body_s=[1.1, 0.9, 1.1], body=[0, 0, 8 * s]))], loop=True)
    C["stalk"] = Clip(12, [(0, "l", P(body_s=[1.12, 0.88, 1.12])), (6, "io", P(body_s=[0.92, 1.1, 0.92], body_p=[0, lift + 1, 0])),
                           (12, "io", P(body_s=[1.12, 0.88, 1.12]))], loop=True)
    return C


def serpent():
    C = {}
    SEGS = ["seg_1", "seg_2", "seg_3", "seg_4", "seg_5"]

    def coil(amp, lift, head):
        p = {s: [-lift * (i / 4), amp * (1 if i % 2 else -1), 0] for i, s in enumerate(SEGS)}
        p["head"] = head
        return p
    COIL = coil(28, 10, [-30, 0, 0])
    C["ready"] = Clip(6, [(6, "o", COIL)], hold=True)
    A = merge(coil(40, 22, [-40, 0, 0]), P(jaw=[36, 0, 0], hood_l=[0, 0, 30], hood_r=[0, 0, -30]))
    HIT = merge(coil(6, -6, [30, 0, 0]), P(jaw=[0, 0, 0], hood_l=[0, 0, 10], hood_r=[0, 0, -10], root_p=[0, 0, -3]))
    for nm in ("strike", "spit"):
        C[nm + "_a"] = Clip(7, [(7, "o", A)], hold=True)
        C[nm + "_b"] = Clip(14, [(0, "l", A), (2, "oo", merge(HIT, {"jaw": [30, 0, 0]})), (4, "oo", HIT), (14, "io", REST)])
    C["flinch"] = Clip(9, [(2, "oo", coil(20, -6, [-30, 20, 0])), (9, "io", REST)])
    C["stagger"] = Clip(18, [(3, "oo", coil(36, -10, [-40, -30, 20])), (10, "io", coil(-20, 0, [20, 10, 0])), (18, "io", REST)])
    LIMP = coil(10, -4, [26, 0, 20])
    C["stun"] = Clip(24, [(0, "l", LIMP), (12, "io", coil(14, -4, [30, 10, 24])), (24, "io", LIMP)], loop=True)
    C["stuck"] = C["stun"]
    C["parry"] = Clip(10, [(2, "oo", A), (10, "io", REST)])
    C["dodge_back"] = Clip(9, [(2, "oo", coil(36, 14, [-20, 0, 0])), (9, "io", REST)])
    C["dodge_left"] = Clip(9, [(2, "oo", coil(30, 0, [0, -30, 0])), (9, "io", REST)])
    C["dodge_right"] = Clip(9, [(2, "oo", coil(-30, 0, [0, 30, 0])), (9, "io", REST)])
    for side, s in (("l", 1), ("r", -1)):
        C["circle_" + side] = Clip(16, [(0, "l", coil(24 * s, 8, [-24, -10 * s, 0])), (8, "io", coil(-24 * s, 8, [-24, -10 * s, 0])),
                                        (16, "io", coil(24 * s, 8, [-24, -10 * s, 0]))], loop=True)
    C["stalk"] = C["circle_l"]
    return C


# ------------------------------------------------------------------------------------------------------------------
# rigs, aliases and the move sets the server uses
# ------------------------------------------------------------------------------------------------------------------
JT_ALIAS = {"arm_r_jt": ["fore_r", "forearm_r"], "arm_l_jt": ["fore_l", "forearm_l"], "leg_r_jt": ["shin_r"], "leg_l_jt": ["shin_l"]}
QUAD_ALIAS = {"leg_fl": ["fore_l"], "leg_fr": ["fore_r"], "leg_bl": ["hind_l"], "leg_br": ["hind_r"],
              "leg_fl_jt": ["fore_l_low"], "leg_fr_jt": ["fore_r_low"], "leg_bl_jt": ["hind_l_low"], "leg_br_jt": ["hind_r_low"]}
FLY_ALIAS = {"wing_l": ["wing_l0"], "wing_r": ["wing_r0"], **JT_ALIAS}
# the one-off rigs: their bones -> the biped's (the arm on the model's -x side is the right one, whatever it is called)
ALIAS = {
    "s_skeleton": {"body": ["waist"], "head": [], "arm_r": ["right_arm"], "arm_l": ["left_arm"], "leg_r": ["right_leg"], "leg_l": ["left_leg"]},
    "s_templar": {"body": ["bipedBody"], "head": ["bipedHead"], "arm_r": ["bipedRightArm"], "arm_l": ["bipedLeftArm"], "leg_r": ["bipedRightLeg"],
                  "leg_l": ["bipedLeftLeg"]},
    "s_troll": {"body": ["spine"], "head": [], "arm_r": ["armR0"], "arm_r_jt": ["armR1"], "arm_l": ["armL0"], "arm_l_jt": ["armL1"],
                "leg_r": ["legR0"], "leg_r_jt": ["legR1"], "leg_l": ["legL0"], "leg_l_jt": ["legL1"]},
    "s_golem": {"body": ["redstone_golem_torso"], "head": ["redstone_golem_head"], "arm_r": ["redstone_golem_arm_left"],
                "arm_r_jt": ["redstone_golem_forearm_left"], "arm_l": ["redstone_golem_arm_right"], "arm_l_jt": ["redstone_golem_forearm_right"],
                "leg_r": ["redstone_golem_leg_left"], "leg_l": ["redstone_golem_leg_right"]},
    "s_succubus": {"body": ["waist"], "head": [], "arm_r": ["left_arm"], "arm_r_jt": ["left_forearm"], "arm_l": ["right_arm"],
                   "arm_l_jt": ["right_forearm"], "leg_r": ["left_leg"], "leg_r_jt": ["left_shin"], "leg_l": ["right_leg"], "leg_l_jt": ["right_shin"]},
}
# legs that hang from the body (counter-turned when it twists)
LEGS_IN_BODY = {"biped": True, "s_skeleton": False, "s_templar": False, "s_troll": False, "s_golem": False, "s_succubus": False}


def rename(clipjson, amap, keep):
    """Re-key a baked clip from biped bone names onto a one-off rig's names."""
    bones = {}
    for nm, tr in clipjson["bones"].items():
        if nm in amap:
            for alt in amap[nm]:
                bones[alt] = tr
            if keep.get(nm):
                bones[nm] = tr
        elif nm in ("root",):
            bones[nm] = tr
    return dict(clipjson, bones=bones)


# server side: a rig's attack strings ([[move, ...], ...]) and its reactions; ticks are read from the clips
STRINGS = {
    "armed": [["cut_r", "cut_l"], ["chop"], ["thrust"], ["cut_r", "cut_l", "chop"]],
    "unarmed": [["swipe_r", "swipe_l"], ["slam"], ["swipe_r"]],
    "quad": [["bite"], ["swipe", "bite"], ["pounce"]],
    "spider": [["stab"], ["bite"], ["stab", "bite"]],
    "flyer": [["peck"], ["buffet"], ["peck", "peck"]],
    "wisp": [["dash"]],
    "slime": [["slam"]],
    "serpent": [["strike"], ["strike", "strike"]],
}
# how far and how hard each move reaches (blocks; share of the mob's hit), and its shape
MOVE = {
    "cut_r": dict(hit=3, range=3.0, mult=1.0, high=True), "cut_l": dict(hit=3, range=3.0, mult=1.0, high=True),
    "chop": dict(hit=3, range=3.2, mult=1.45, heavy=True, cone=0.6), "thrust": dict(hit=3, range=4.0, mult=1.2, line=0.9, lunge=dict(t=1, f=0.9)),
    "swipe_r": dict(hit=3, range=2.7, mult=0.9, high=True), "swipe_l": dict(hit=3, range=2.7, mult=0.9, high=True),
    "slam": dict(hit=3, range=3.0, mult=1.4, heavy=True, cone=0.5),
    "bite": dict(hit=2, range=2.8, mult=1.0, lunge=dict(t=0, f=0.7)), "swipe": dict(hit=3, range=2.6, mult=0.9, high=True),
    "pounce": dict(hit=8, range=2.8, mult=1.35, heavy=True, lunge=dict(t=1, f=1.4, up=0.3), arc=360),
    "stab": dict(hit=3, range=2.8, mult=1.15, heavy=True, cone=0.5), "peck": dict(hit=2, range=2.6, mult=1.0, lunge=dict(t=0, f=0.6)),
    "buffet": dict(hit=3, range=3.0, mult=0.9, arc=360), "dash": dict(hit=3, range=3.0, mult=1.1, line=0.8, lunge=dict(t=0, f=1.2)),
    "strike": dict(hit=2, range=3.0, mult=1.1, line=0.7),
}


def template_clips():
    return {"biped": biped(), "quad": quad(), "spider": spider(), "flyer": flyer(), "wisp": blob(True), "slime": blob(False), "serpent": serpent()}


def load_json(b):
    t = b.decode("utf-8-sig")
    try:
        return json.loads(t)
    except ValueError:
        return json.loads(re.sub(r"(?m)^\s*//[^\n]*", "", t))


def arcania_rigs():
    """typeId -> (template, set): read from the Arcania RP (its client entities and models)."""
    rp = zipfile.ZipFile(os.path.join(ROOT, "arcania", "orig", "Arcania_V12.319_rp.mcpack"))
    geos, ents = {}, []
    for n in rp.namelist():
        if n.startswith("models/entity/") and n.endswith(".json"):
            try:
                for g in load_json(rp.read(n)).get("minecraft:geometry", []):
                    geos[g["description"]["identifier"]] = g
            except ValueError:
                pass
        elif n.startswith("entity/m_") and n.endswith(".json"):
            ents.append(load_json(rp.read(n))["minecraft:client_entity"]["description"])
    out = {}
    for d in ents:
        idle = d.get("animations", {}).get("idle", "")
        m = re.match(r"animation\.rpg\.mob\.(\w+)\.idle", idle)
        if not m:
            continue
        tpl = m.group(1)
        g = geos.get(d["geometry"]["default"], {})
        bones = {b["name"]: b for b in g.get("bones", [])}
        live = {n for n, b in bones.items() if b.get("cubes")}
        if tpl.startswith("s_"):
            rig, sett = tpl, ("armed" if {"sword", "club", "bipedRightArm"} & live or tpl == "s_skeleton" else "unarmed")
        elif tpl == "biped":
            w = bones.get("weapon") or bones.get("glaive") or bones.get("lance")
            right = w and (w.get("parent", "").endswith("_r") or w.get("parent", "").endswith("r_jt")) and w.get("pivot", [0])[0] < 0
            held = w and (w.get("cubes") or any(b.get("parent") == w["name"] and b.get("cubes") for b in bones.values()))
            rig, sett = "biped", "armed" if (right and held) or "glaive" in live or "lance" in live else "unarmed"
        else:
            rig, sett = tpl, tpl
        out[d["identifier"]] = (rig, sett)
    return out


def main():
    T = template_clips()
    anims, ticks = {}, {}
    for tpl, clips in T.items():
        alias = {"biped": JT_ALIAS, "quad": QUAD_ALIAS, "flyer": FLY_ALIAS, "spider": {}, "wisp": JT_ALIAS, "slime": {}, "serpent": {}}[tpl]
        for nm, c in clips.items():
            anims[f"{PREFIX}{tpl}.{nm}"] = to_json(c, alias, legs_in_body=(tpl == "biped"))
            ticks[f"{tpl}.{nm}"] = c.ticks
    for rig, amap in ALIAS.items():
        for nm, c in T["biped"].items():
            j = to_json(c, {}, legs_in_body=LEGS_IN_BODY[rig])
            anims[f"{PREFIX}{rig}.{nm}"] = rename(j, amap, {})
            ticks[f"{rig}.{nm}"] = c.ticks
    out = os.path.join(ROOT, "RP", "animations", "bw_rpg_mobs.animation.json")
    json.dump({"format_version": "1.8.0", "animations": anims}, open(out, "w", encoding="utf-8"), separators=(",", ":"))
    rigs = arcania_rigs()
    js = ["// Generated by tools/mob_moves.py - the Arcania field monsters' rigs and the lengths of their motion clips.",
          "/** typeId -> [rig, move set] */",
          "export const RIGS = " + json.dumps({k: list(v) for k, v in sorted(rigs.items())}, separators=(",", ":")) + ";",
          "/** `<rig>.<clip>` -> length in ticks */",
          "export const CLIP_TICKS = " + json.dumps(ticks, separators=(",", ":")) + ";",
          "/** move set -> attack strings */",
          "export const STRINGS = " + json.dumps(STRINGS, separators=(",", ":")) + ";",
          "/** move -> its reach and shape (hit = tick of the _b clip the blow lands on) */",
          "export const MOVE = " + json.dumps(MOVE, separators=(",", ":")) + ";", ""]
    open(os.path.join(ROOT, "BP", "scripts", "rpg_rigs.js"), "w", encoding="utf-8").write("\n".join(js))
    sets = {}
    for r, s in rigs.values():
        sets[(r, s)] = sets.get((r, s), 0) + 1
    print(f"{len(anims)} clips, {len(rigs)} mobs:", ", ".join(f"{r}/{s} {n}" for (r, s), n in sorted(sets.items())))


if __name__ == "__main__":
    main()
