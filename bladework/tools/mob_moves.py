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
import multiprocessing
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

    def __init__(self, ticks, keys, loop=False, hold=False, start=None, settle=True, gaze=None, at=None, capes=0):
        self.ticks, self.keys, self.loop, self.hold, self.start, self.settle = ticks, keys, loop, hold, start or {}, settle
        self.gaze = gaze        # (kx, ky, kz): the head keeps its eyes on the prey against this share of the body's turn
        self.at = at            # a wind-up: the tick it reaches its pose (it then coils on a little while it is held)
        self.capes = capes      # cape bones (cape_0..) that trail the body's motion on a spring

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
        out[ch] = [[x for x in v] for v in vals]
    n = T + 1
    zero = [[0.0, 0.0, 0.0]] * n
    if clip.gaze and "body" in out:                                    # the head stays on the prey while the body turns
        b, h = out["body"], out.get("head", zero)
        out["head"] = [[hh[j] - clip.gaze[j] * bb[j] for j in range(3)] for hh, bb in zip(h, b)]
    if clip.capes and ("body" in out or "body@p" in out):          # a cape hangs against the bow and streams behind a lunge
        b, bp = out.get("body", zero), out.get("body@p", zero)
        for i in range(clip.capes):
            y, v, res = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], []
            for t in range(n):
                dz = bp[t][2] - bp[max(0, t - 1)][2]
                dy = bp[t][1] - bp[max(0, t - 1)][1]
                dyaw = b[t][1] - b[max(0, t - 1)][1]
                tgt = [-0.7 * b[t][0] - 14 * dz * (1 + 0.25 * i) + 6 * dy, 0.0, -0.35 * b[t][2] - 0.6 * dyaw]
                for j in range(3):
                    a = (tgt[j] - y[j]) * (0.32 - 0.03 * i) - v[j] * 0.42
                    v[j] += a
                    y[j] += v[j]
                res.append(list(y))
            if not clip.loop and not clip.hold:
                for t in range(max(0, n - 4), n):
                    w = (t - (n - 5)) / 4
                    res[t] = [a * (1 - w) for a in res[t]]
            out[f"cape_{i}"] = res
    return {ch: [[round(x, 2) for x in v] for v in vals] for ch, vals in out.items()}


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
# a rig's clip set: attacks are registered with their wind-up, blow, end pose and link tick, so that strings flow
# ------------------------------------------------------------------------------------------------------------------
def neutral(ch):
    return [1, 1, 1] if ch.endswith("@s") else [0, 0, 0]


class Kit:
    def __init__(self, gaze=None, capes=0):
        self.C, self.ATK, self.LINK, self.gaze, self.capes = {}, {}, {}, gaze, capes

    def clip(self, name, ticks, keys, **kw):
        kw.setdefault("gaze", self.gaze)
        kw.setdefault("capes", self.capes)
        self.C[name] = Clip(ticks, keys, **kw)
        return self.C[name]

    def attack(self, name, a_keys, creep, b_ticks, b_keys, end, link):
        """a_keys: the wind-up, its last key the pose it is held in; creep: where it coils on to while held (6 ticks on);
        b_keys: the blow, from that pose; end: its follow-through pose, reached and still held at tick `link` (the next
        move of a string starts from there)."""
        at = a_keys[-1][0]
        self.clip(name + "_a", at + 6, a_keys + [(at + 6, "io", merge(a_keys[-1][2], creep))], hold=True, at=at)
        self.clip(name + "_b", b_ticks, b_keys)
        self.ATK[name] = (a_keys, creep, end)
        self.LINK[name] = link

    def chain(self, prev, nxt):
        """`nxt`'s wind-up begun from `prev`'s follow-through (no snap back to rest between the blows of a string)."""
        if f"{nxt}_a_{prev}" in self.C or prev not in self.ATK or nxt not in self.ATK:
            return
        a_keys, creep, _ = self.ATK[nxt]
        end = self.ATK[prev][2]
        last = a_keys[-1][2]
        fill = {ch: neutral(ch) for ch in end if ch not in last}
        keys = [(t, e, p) for t, e, p in a_keys[:-1] if t > 0] + [(a_keys[-1][0], a_keys[-1][1], merge(fill, last))]
        at = keys[-1][0]
        self.clip(f"{nxt}_a_{prev}", at + 6, keys + [(at + 6, "io", merge(fill, last, creep))], hold=True, at=at, start=end)


def mirror(p):
    """A pose for the other side: _l <-> _r, yaw and roll negated (positions: x negated)."""
    o = {}
    for k, v in p.items():
        k2 = re.sub(r"_([fb]?)([lr])(?=\d|_|@|$)", lambda m: "_" + m.group(1) + ("r" if m.group(2) == "l" else "l"), k)
        if k.endswith("@p"):
            o[k2] = [-v[0], v[1], v[2]]
        elif k.endswith("@s"):
            o[k2] = v
        else:
            o[k2] = [v[0], -v[1], -v[2]]
    return o


def jitter(p, amp, chans, seed):
    """The same pose with a small tremor on some channels (the shudder of an impact, a trembling jaw)."""
    o = dict(p)
    for i, ch in enumerate(chans):
        v = o.get(ch, [0, 0, 0])
        s = 1 if (seed + i) % 2 else -1
        o[ch] = [v[0] + amp * s, v[1] - amp * 0.6 * s, v[2] + amp * 0.4 * s]
    return o


def scale_pose(p, k, chans=None):
    return {ch: ([a * k for a in v] if (chans is None or ch in chans) and not ch.endswith("@s") else v) for ch, v in p.items()}


# ------------------------------------------------------------------------------------------------------------------
# BIPED (87 mobs; 54 with a weapon in the right hand)
# ------------------------------------------------------------------------------------------------------------------
def L(hand, blade, elbow=None):
    return arm(hand, blade, "l", elbow)


def R(hand, blade, elbow=None):
    return arm(hand, blade, "r", elbow)


# directions are (to his right, up, forward); body@p z < 0 is forward
GUARD = merge(stance("l", 16, 10), P(body=[6, 8, 0], head=[-2, 0, 0]), R((0.25, -0.55, 0.8), (-0.15, 0.55, 0.85)),
              L((-0.3, -0.75, 0.6), (0.3, 0.3, 0.9)))
FISTS = merge(R((0.3, -0.45, 0.8), (0, 0.75, 0.6)), L((-0.3, -0.4, 0.8), (0, 0.75, 0.6)))
GAZE_B = (0.6, 0.85, 0.7)


def biped():
    K = Kit(GAZE_B, capes=5)
    K.clip("ready", 8, [(3, "io", merge(GUARD, P(body_p=[0, -1.7, 0], body=[8, 8, 0]))), (8, "o", GUARD)], hold=True)

    # --- forehand diagonal: the hips lead, the shoulder follows, the blade whips last; it carries through low to the left
    GR = merge(stance("l", 18, 18, -1.7), P(body=[2, 18, -2]), R((0.55, 0.35, 0.35), (0.3, 0.85, -0.2)), L((-0.35, -0.6, 0.65), (0.1, 0.2, 1)))
    A = merge(stance("l", 20, 20, -1.3), P(body=[-6, 36, -6], body_p=[0, -1.3, 0.8], head=[-4, 0, 3]), R((0.55, 0.8, -0.15), (0.35, 0.25, -0.9)),
              L((-0.45, -0.5, 0.7), (0, 0.1, 1)))
    LEAD = merge(stance("l", 26, 20, -1.6), P(body=[4, 14, 0], body_p=[0, -1.6, -0.6]), R((0.6, 0.7, 0.25), (0.3, 0.5, -0.8)),
                 L((-0.5, -0.7, 0.3), (0, 0, 1)))
    HIT = merge(stance("l", 32, 22, -2.0), P(body=[16, -30, 6], body_p=[0, -2.0, -1.8], head=[4, 0, -2]), R((-0.1, -0.15, 1), (-0.75, -0.1, 0.65)),
                L((-0.55, -0.8, -0.15), (0, 0, 1)))
    END = merge(stance("l", 32, 22, -2.0), P(body=[22, -42, 8], body_p=[0, -2.1, -1.9]), R((-0.65, -0.65, 0.4), (-0.55, -0.75, 0.3)),
                L((-0.4, -0.85, -0.35), (0, 0, 1)))
    REC = merge(stance("l", 22, 16, -1.5), P(body=[10, -14, 2], body_p=[0, -1.4, -0.9]), R((-0.1, -0.6, 0.75), (-0.3, 0.2, 0.9)),
                L((-0.35, -0.75, 0.5), (0.2, 0.2, 0.9)))
    K.attack("cut_r", [(3, "io", GR), (7, "o", A)], P(body=[-9, 43, -7], body_p=[0, -1.5, 1.1]), 18,
             [(0, "l", A), (1, "i", LEAD), (3, "oo", HIT), (5, "o", END), (8, "l", END), (12, "io", REC), (18, "io", REST)], END, 8)

    # --- backhand: from over the left shoulder, out and away to the right
    GL = merge(stance("r", 16, 14, -1.5), P(body=[2, -18, 2]), R((-0.3, 0.3, 0.6), (-0.5, 0.7, -0.2)), L((-0.2, -0.8, 0.5), (0, 0, 1)))
    A = merge(stance("r", 18, 16, -1.2), P(body=[-4, -36, 4], body_p=[0, -1.2, 0.6], head=[-4, 0, -3]), R((-0.75, 0.55, 0.2), (-0.45, 0.2, -0.85)),
              L((-0.25, -0.8, 0.4), (0, 0, 1)))
    LEAD = merge(stance("l", 20, 18, -1.5), P(body=[2, -14, 0], body_p=[0, -1.5, -0.5]), R((-0.6, 0.5, 0.5), (-0.3, 0.3, -0.9)),
                 L((-0.4, -0.8, 0.2), (0, 0, 1)))
    HIT = merge(stance("l", 26, 20, -1.9), P(body=[12, 34, -4], body_p=[0, -1.9, -1.6]), R((0.2, -0.1, 1), (0.8, 0, 0.55)),
                L((-0.6, -0.7, -0.2), (0, 0, 1)))
    END = merge(stance("l", 26, 20, -1.9), P(body=[14, 46, -5], body_p=[0, -2.0, -1.7]), R((0.85, -0.3, 0.3), (0.7, -0.35, -0.5)),
                L((-0.55, -0.75, -0.3), (0, 0, 1)))
    REC = merge(stance("l", 18, 14, -1.4), P(body=[8, 18, 0], body_p=[0, -1.3, -0.8]), R((0.4, -0.55, 0.7), (0.2, 0.3, 0.9)),
                L((-0.35, -0.75, 0.5), (0.2, 0.2, 0.9)))
    K.attack("cut_l", [(3, "io", GL), (7, "o", A)], P(body=[-6, -42, 5], body_p=[0, -1.4, 0.9]), 18,
             [(0, "l", A), (1, "i", LEAD), (3, "oo", HIT), (5, "o", END), (8, "l", END), (12, "io", REC), (18, "io", REST)], END, 8)

    # --- overhead chop: both hands, the back arched; the whole weight drops through the blow and the ground shudders
    G = merge(crouch(10), P(body=[4, 4, 0]), R((0.3, 0.5, 0.6), (0, 0.8, -0.5)), L((-0.3, 0.5, 0.6), (0, 0.8, -0.5)))
    A = merge(crouch(14), P(body=[-14, 6, 0], body_p=[0, -1.5, 0.6], head=[-6, 0, 0]), R((0.1, 1, -0.15), (0, -0.55, -0.85)),
              L((-0.1, 1, -0.15), (0, -0.55, -0.85)))
    LEAD = merge(stance("l", 24, 18, -1.4), P(body=[-2, 2, 0], body_p=[0, -1.0, -0.6]), R((0.1, 0.95, 0.3), (0, 0.3, -0.95)),
                 L((-0.1, 0.95, 0.3), (0, 0.3, -0.95)))
    HIT = merge(stance("l", 36, 24, -2.2), P(body=[30, 0, 0], body_p=[0, -2.4, -1.8]), R((0.05, -0.1, 1), (0, -0.45, 0.9)),
                L((-0.05, -0.1, 1), (0, -0.45, 0.9)))
    IMP = merge(HIT, P(body=[34, 0, 0], body_p=[0, -2.9, -1.9]))
    END = merge(stance("l", 36, 24, -2.2), P(body=[36, 0, 0], body_p=[0, -2.5, -1.9]), R((0.05, -0.75, 0.65), (0, -0.95, 0.3)),
                L((-0.05, -0.75, 0.65), (0, -0.95, 0.3)))
    REC = merge(crouch(10), P(body=[12, 0, 0]), R((0.2, -0.55, 0.75), (0, 0.3, 0.95)), L((-0.2, -0.55, 0.75), (0, 0.3, 0.95)))
    K.attack("chop", [(3, "io", G), (8, "o", A)], P(body=[-19, 6, 0], body_p=[0, -1.2, 1.0]), 22,
             [(0, "l", A), (1, "i", LEAD), (2, "oo", HIT), (3, "o", IMP), (5, "o", END), (6, "l", jitter(END, 1.6, ["body", "head"], 0)),
              (7, "l", jitter(END, 1.0, ["body", "head"], 1)), (8, "l", jitter(END, 0.5, ["body"], 0)), (11, "l", END), (15, "io", REC),
              (22, "io", REST)], END, 11)

    # --- thrust: drawn back on the hip, the back foot drives, the arm and blade go out in one line, then are pulled back
    G = merge(stance("l", 12, 18, -1.4), P(body=[0, 20, 0]), R((0.4, -0.3, 0.2), (0, 0.3, 1)), L((-0.2, -0.4, 0.85), (0, 0.3, 1)))
    A = merge(stance("l", 14, 26, -1.6), P(body=[-2, 40, 0], body_p=[0, -1.6, 1.0]), R((0.45, -0.55, -0.45), (-0.1, 0.05, 1)),
              L((-0.2, -0.3, 0.9), (0, 0.3, 1)))
    PUSH = merge(stance("l", 30, 10, -1.8), P(body=[8, 20, 0], body_p=[0, -1.8, -0.6]), R((0.35, -0.45, 0.2), (-0.05, 0, 1)),
                 L((-0.35, -0.5, 0.6), (0, 0.2, 1)))
    HIT = merge(stance("l", 46, 30, -2.4), P(body=[18, -16, 0], body_p=[0, -2.4, -2.6]), R((0.05, -0.05, 1), (0, -0.05, 1)),
                L((-0.6, -0.7, -0.3), (0, 0, 1)))
    OVER = merge(HIT, P(body=[20, -18, 0], body_p=[0, -2.5, -3.0]))
    PULL = merge(stance("l", 28, 20, -1.8), P(body=[8, 6, 0], body_p=[0, -1.7, -1.2]), R((0.3, -0.5, 0.6), (0, 0.2, 1)),
                 L((-0.4, -0.7, 0.4), (0, 0.2, 1)))
    K.attack("thrust", [(2, "io", G), (6, "o", A)], P(body=[-3, 46, 0], body_p=[0, -1.8, 1.4]), 18,
             [(0, "l", A), (1, "i", PUSH), (2, "oo", HIT), (4, "o", OVER), (8, "io", HIT), (12, "io", PULL), (18, "io", REST)], HIT, 8)

    # --- rising cut: the blade drops low behind the right hip and comes up through the guard
    G = merge(crouch(14), P(body=[10, 16, 0]), R((0.4, -0.6, 0.4), (0.2, -0.3, 0.9)), L((-0.35, -0.6, 0.6), (0, 0.2, 1)))
    A = merge(stance("l", 22, 18, -2.0), P(body=[16, 32, -4], body_p=[0, -2.2, 0.6]), R((0.55, -0.75, -0.3), (0.3, -0.55, -0.75)),
              L((-0.4, -0.5, 0.7), (0, 0.2, 1)))
    HIT = merge(stance("l", 28, 18, -1.2), P(body=[-6, -18, 4], body_p=[0, -0.8, -1.4]), R((-0.05, 0.45, 0.9), (-0.25, 0.85, 0.45)),
                L((-0.5, -0.8, -0.1), (0, 0, 1)))
    END = merge(stance("l", 22, 16, -0.6), P(body=[-14, -26, 4], body_p=[0, -0.3, -1.4], head=[-6, 0, 0]), R((-0.2, 0.95, 0.2), (-0.2, 0.5, -0.85)),
                L((-0.45, -0.85, -0.2), (0, 0, 1)))
    REC = merge(stance("l", 18, 14, -1.2), P(body=[4, -8, 0]), R((0.1, -0.4, 0.85), (0, 0.5, 0.85)), L((-0.35, -0.75, 0.5), (0.2, 0.2, 0.9)))
    K.attack("rise", [(3, "io", G), (7, "o", A)], P(body=[18, 38, -5], body_p=[0, -2.4, 0.8]), 18,
             [(0, "l", A), (2, "oo", HIT), (4, "o", END), (8, "l", END), (12, "io", REC), (18, "io", REST)], END, 8)

    # --- great sweep: the body wound far round, the off hand thrown across; one flat cut through everything in front
    G = merge(stance("l", 16, 16, -1.4), P(body=[2, 30, -4]), R((0.7, 0.2, 0.2), (0.4, 0.4, -0.8)), L((-0.1, -0.5, 0.8), (0, 0.2, 1)))
    A = merge(stance("l", 22, 24, -2.0), P(body=[-2, 62, -8], body_p=[0, -1.9, 1.2]), R((0.8, 0.2, -0.5), (0.6, 0.1, -0.8)),
              L((0.2, -0.3, 0.9), (0.3, 0.1, 0.95)))
    MID = merge(stance("l", 28, 22, -2.1), P(body=[8, 26, -2], body_p=[0, -2.1, -0.8]), R((0.85, 0.0, 0.5), (0.8, 0.0, 0.6)),
                L((-0.4, -0.6, 0.6), (0, 0.2, 1)))
    HIT = merge(stance("l", 32, 22, -2.2), P(body=[12, -8, 0], body_p=[0, -2.2, -1.4]), R((0.0, 0.0, 1), (-0.3, 0, 0.95)),
                L((-0.6, -0.6, 0.3), (0, 0, 1)))
    END = merge(stance("l", 32, 22, -2.2), P(body=[14, -54, 4], body_p=[0, -2.2, -1.5]), R((-0.85, -0.1, 0.45), (-0.9, -0.1, 0.2)),
                L((-0.5, -0.8, -0.3), (0, 0, 1)))
    REC = merge(stance("l", 20, 16, -1.4), P(body=[8, -16, 0]), R((-0.1, -0.6, 0.75), (-0.3, 0.2, 0.9)), L((-0.35, -0.75, 0.5), (0.2, 0.2, 0.9)))
    K.attack("sweep", [(4, "io", G), (9, "o", A)], P(body=[-4, 70, -9]), 22,
             [(0, "l", A), (2, "i", MID), (3, "oo", HIT), (5, "o", END), (9, "l", END), (14, "io", REC), (22, "io", REST)], END, 9)

    # --- front kick: the knee chambers, the foot snaps out, he lands forward on it
    def kick(arms):
        G = merge(crouch(8), P(body=[2, -4, 0]), arms)
        A = merge(P(leg_l=[-70, 0, 0], leg_l_jt=[95, 0, 0], leg_r=[4, 0, 0], leg_r_jt=[12, 0, 0], body=[-8, -6, 0], body_p=[0, -0.8, 0.6]), arms)
        HIT = merge(P(leg_l=[-88, 0, 0], leg_l_jt=[4, 0, 0], leg_r=[8, 0, 0], leg_r_jt=[4, 0, 0], body=[-20, -10, 0], body_p=[0, -0.3, -0.6]),
                    arms, R((0.6, -0.3, 0.4), (0.1, 0.6, 0.8)) if arms is GUARD else {}, L((-0.7, -0.1, 0.3), (0, 0.4, 0.9)))
        END = merge(HIT, P(leg_l=[-80, 0, 0], leg_l_jt=[30, 0, 0]))
        LAND = merge(stance("l", 24, 14, -1.4), P(body=[6, 0, 0], body_p=[0, -1.5, -1.4]), arms)
        return [(3, "io", G), (6, "o", A)], P(leg_l=[-76, 0, 0], leg_l_jt=[100, 0, 0]), \
            [(0, "l", A), (1, "oo", HIT), (4, "l", END), (7, "io", LAND), (13, "io", REST)], LAND
    a, c, b, e = kick(GUARD)
    K.attack("kick", a, c, 13, b, e, 7)
    a, c, b, e = kick(FISTS)
    K.attack("kick_u", a, c, 13, b, e, 7)

    # --- unarmed: a raking swipe (from either side), a two-fist hammer and a shoulder charge
    GR = merge(stance("l", 14, 14, -1.4), P(body=[0, 16, -2]), R((0.55, 0.1, 0.4), (0.2, 0.8, 0.4)), L((-0.3, -0.5, 0.7), (0, 0.5, 0.8)))
    A = merge(stance("l", 16, 14, -1.2), P(body=[-6, 32, -4], body_p=[0, -1.2, 0.7]), R((0.8, 0.55, -0.1), (0.3, 0.7, 0.5)),
              L((-0.3, -0.5, 0.75), (0, 0.5, 0.85)))
    LEAD = merge(stance("l", 22, 16, -1.5), P(body=[4, 10, 0], body_p=[0, -1.5, -0.6]), R((0.7, 0.45, 0.4), (0.1, 0.4, 0.9)),
                 L((-0.4, -0.7, 0.4), (0, 0.3, 0.9)))
    HIT = merge(stance("l", 28, 18, -1.8), P(body=[16, -30, 4], body_p=[0, -1.8, -1.6]), R((-0.4, -0.3, 0.85), (-0.5, -0.6, 0.6)),
                L((-0.45, -0.85, -0.1), (0, 0, 1)))
    END = merge(stance("l", 28, 18, -1.8), P(body=[20, -40, 6], body_p=[0, -1.9, -1.7]), R((-0.7, -0.6, 0.3), (-0.4, -0.85, 0.2)),
                L((-0.4, -0.85, -0.3), (0, 0, 1)))
    REC = merge(stance("l", 20, 14, -1.3), P(body=[8, -10, 0]), FISTS)
    sw_a, sw_c = [(3, "io", GR), (6, "o", A)], P(body=[-8, 38, -5])
    sw_b = [(0, "l", A), (1, "i", LEAD), (3, "oo", HIT), (5, "o", END), (7, "l", END), (11, "io", REC), (16, "io", REST)]
    K.attack("swipe_r", sw_a, sw_c, 16, sw_b, END, 7)
    mk = lambda ks: [(t, e, p if p is REST else mirror(p)) for t, e, p in ks]
    K.attack("swipe_l", mk(sw_a), mirror(sw_c), 16, mk(sw_b), mirror(END), 7)

    G = merge(crouch(10), P(body=[4, 0, 0]), R((0.3, 0.5, 0.6), (0, 0.8, -0.4)), L((-0.3, 0.5, 0.6), (0, 0.8, -0.4)))
    A = merge(crouch(16), P(body=[-16, 0, 0], body_p=[0, -1.6, 0.6], head=[-8, 0, 0]), R((0.15, 1, -0.1), (0, 0.2, -0.95)),
              L((-0.15, 1, -0.1), (0, 0.2, -0.95)))
    HIT = merge(stance("l", 34, 22, -2.3), P(body=[34, 0, 0], body_p=[0, -2.6, -1.6]), R((0.15, -0.35, 0.9), (0, -0.8, 0.6)),
                L((-0.15, -0.35, 0.9), (0, -0.8, 0.6)))
    IMP = merge(HIT, P(body=[40, 0, 0], body_p=[0, -3.1, -1.7]))
    REC = merge(crouch(10), P(body=[12, 0, 0]), FISTS)
    K.attack("slam", [(3, "io", G), (8, "o", A)], P(body=[-21, 0, 0], body_p=[0, -1.3, 1.0]), 22,
             [(0, "l", A), (2, "oo", HIT), (3, "o", IMP), (5, "l", jitter(IMP, 1.8, ["body", "head"], 0)), (6, "l", jitter(IMP, 1.1, ["body", "head"], 1)),
              (7, "l", jitter(IMP, 0.5, ["body"], 0)), (10, "l", IMP), (15, "io", REC), (22, "io", REST)], IMP, 10)

    A = merge(crouch(18), P(body=[22, -28, 0], body_p=[0, -2.0, 1.2], head=[-14, 0, 0]), R((0.3, -0.6, 0.6), (-0.4, 0.5, 0.7)),
              L((-0.45, -0.4, 0.75), (0.3, 0.6, 0.7)))
    HIT = merge(stance("l", 40, 30, -2.4), P(body=[30, -34, 0], body_p=[0, -2.4, -3.0]), R((0.3, -0.7, 0.55), (-0.5, 0.4, 0.75)),
                L((-0.5, -0.5, 0.6), (0.3, 0.6, 0.7)))
    END = merge(HIT, P(body=[22, -20, 0], body_p=[0, -2.0, -2.4]))
    K.attack("charge", [(4, "io", merge(crouch(10), P(body=[10, -12, 0]), FISTS)), (8, "o", A)], P(body=[24, -32, 0], body_p=[0, -2.2, 1.6]), 18,
             [(0, "l", A), (2, "oo", HIT), (6, "l", HIT), (9, "io", END), (18, "io", REST)], END, 9)

    # --- hit reactions: from the front, from his left, from his right; a stagger; a stun; a blade stuck in the ground
    FL = merge(P(body=[-16, -6, 3], body_p=[0, -0.4, 1.0], head=[-14, 0, 0], leg_r=[12, 0, 0], leg_r_jt=[10, 0, 0]),
               R((0.45, -0.4, 0.5), (0, 0.6, 0.7)), L((-0.5, -0.45, 0.45), (0, 0.5, 0.8)))
    K.clip("flinch", 10, [(1, "oo", FL), (4, "o", scale_pose(FL, 0.45)), (10, "io", REST)])
    FS = merge(P(body=[-6, 16, -14], body_p=[-1.0, -0.3, 0.2], head=[-8, 10, -6], leg_r=[0, 0, -10], leg_l=[-6, 0, 0], leg_l_jt=[10, 0, 0]),
               L((-0.35, 0.35, 0.75), (0.4, 0.8, 0.2)), R((0.6, -0.6, 0.3), (0.3, 0.2, 0.9)))
    K.clip("flinch_l", 10, [(1, "oo", FS), (4, "o", scale_pose(FS, 0.45)), (10, "io", REST)])
    K.clip("flinch_r", 10, [(1, "oo", mirror(FS)), (4, "o", scale_pose(mirror(FS), 0.45)), (10, "io", REST)])
    REEL = merge(stance("r", 10, 30, -1.0), P(body=[-24, 18, -8], body_p=[0, -1.0, 1.8], head=[-20, 0, 6]),
                 R((0.85, 0.2, 0.2), (0.8, 0.5, -0.2)), L((-0.85, 0.35, 0.1), (-0.6, 0.6, -0.3)))
    STEP = merge(stance("r", 4, 36, -1.6), P(body=[-10, 10, -4], body_p=[0, -1.6, 2.4], head=[-6, 0, 0]),
                 R((0.6, -0.4, 0.4), (0.3, 0.3, 0.8)), L((-0.6, -0.3, 0.4), (0, 0.4, 0.8)))
    SAG = merge(crouch(20), P(body=[18, 6, 4], head=[16, 0, 0]), R((0.2, -0.9, 0.3), (0, -0.4, 0.9)), L((-0.2, -0.9, 0.3), (0, -0.4, 0.9)))
    K.clip("stagger", 18, [(2, "oo", REEL), (6, "io", STEP), (10, "io", SAG), (13, "io", merge(SAG, P(head=[10, 12, 0]))),
                           (15, "io", merge(SAG, P(head=[10, -8, 0]))), (18, "io", REST)])
    SL = merge(crouch(24), P(body=[26, 0, 0], head=[22, 0, 0]), R((0.15, -1, 0.1), (0, -0.9, 0.3)), L((-0.15, -1, 0.1), (0, -0.9, 0.3)))
    K.clip("stun", 32, [(0, "l", SL), (8, "io", merge(SL, P(body=[28, 7, 5], head=[26, -10, 8], leg_l_jt=[56, 0, 0]))),
                        (16, "io", merge(SL, P(body=[24, 0, 0], head=[18, 0, -4], body_p=[0, -3.0, 0]))),
                        (24, "io", merge(SL, P(body=[27, -7, -5], head=[24, 10, -8], leg_r_jt=[56, 0, 0]))), (32, "io", SL)], loop=True, gaze=None)
    HV = merge(crouch(30), P(body=[48, 0, 0], head=[-20, 0, 0]), R((0.1, -0.7, 0.7), (0, -0.95, 0.2)), L((-0.1, -0.7, 0.7), (0, -0.95, 0.2)))
    TUG = merge(HV, P(body=[36, 0, 0], body_p=[0, -2.6, 0.8]), R((0.1, -0.5, 0.85), (0, -0.85, 0.5)), L((-0.1, -0.5, 0.85), (0, -0.85, 0.5)))
    K.clip("stuck", 14, [(0, "l", HV), (3, "oo", TUG), (5, "io", HV), (7, "l", jitter(HV, 1.5, ["body"], 0)), (9, "oo", TUG), (14, "io", HV)],
           loop=True, gaze=None)

    # --- parry: the blade turned across, the clash shudders through the arm, then a shove
    PAR = merge(stance("r", 12, 18), P(body=[-6, -20, 0], body_p=[0, -1.2, 0.6]), R((-0.1, 0.35, 0.9), (-0.95, 0.3, 0.1)),
                L((-0.3, -0.5, 0.8), (0, 0.4, 1)))
    SHOVE = merge(stance("l", 22, 14), P(body=[10, 6, 0], body_p=[0, -1.4, -1.0]), R((0.1, 0.0, 1), (-0.6, 0.5, 0.6)),
                  L((-0.3, -0.5, 0.8), (0, 0.4, 1)))
    K.clip("parry", 12, [(1, "oo", PAR), (2, "l", jitter(PAR, 2.5, ["arm_r", "body"], 0)), (3, "l", jitter(PAR, 1.2, ["arm_r", "body"], 1)),
                         (5, "o", SHOVE), (12, "io", REST)])
    # --- dodges: a crouched push, a landing that absorbs it
    BK = merge(stance("r", 6, 36, -1.0), P(body=[-18, 0, 0], body_p=[0, 0.4, 2.0]), R((0.6, -0.2, 0.5), (0.2, 0.5, 0.8)),
               L((-0.6, -0.2, 0.5), (0, 0.5, 0.8)))
    BL = merge(crouch(20), P(body=[12, 0, 0], body_p=[0, -2.4, 0.8]), {k: v for k, v in GUARD.items() if k.startswith("arm")})
    K.clip("dodge_back", 11, [(1, "io", merge(crouch(12), P(body=[6, 0, 0]))), (3, "oo", BK), (6, "o", BL), (11, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        SD = merge(crouch(16), P(body=[4, 0, -14 * s], body_p=[1.6 * s, -1.6, 0], leg_l=[-16, 0, -20 * s], leg_r=[-16, 0, -20 * s]),
                   R((0.5, -0.3, 0.6), (0, 0.6, 0.8)), L((-0.5, -0.3, 0.6), (0, 0.6, 0.8)))
        LD = merge(crouch(18), P(body=[10, 0, 6 * s], body_p=[0.6 * s, -2.0, 0]), {k: v for k, v in GUARD.items() if k.startswith("arm")})
        K.clip("dodge_" + side, 11, [(1, "io", merge(crouch(10), P(body=[4, 0, 4 * s]))), (3, "oo", SD), (6, "o", LD), (11, "io", REST)])

    # --- circling in guard: the trailing foot crosses behind, the body rises and sinks; stalking: a heavy forward walk
    for side, s in (("l", 1), ("r", -1)):
        st = lambda ll, lr, jl, jr, y, rz: merge(GUARD, P(body=[6, 8, rz * s], body_p=[0, y, 0], leg_l=[ll[0], 0, ll[1] * s],
                                                         leg_r=[lr[0], 0, lr[1] * s], leg_l_jt=[jl, 0, 0], leg_r_jt=[jr, 0, 0]))
        A = st((-14, -14), (8, -4), 24, 10, -1.6, 4)
        M1 = st((-4, -4), (-4, 6), 12, 30, -0.8, 1)
        B = st((6, 6), (-12, 14), 10, 22, -1.4, -2)
        M2 = st((-4, 4), (-2, -6), 30, 10, -0.8, 1)
        K.clip("circle_" + side, 16, [(0, "l", A), (4, "io", M1), (8, "io", B), (12, "io", M2), (16, "io", A)], loop=True)
    WA = merge(GUARD, P(body=[10, 12, 3], leg_l=[-26, 0, 0], leg_l_jt=[30, 0, 0], leg_r=[18, 0, 0], leg_r_jt=[8, 0, 0], body_p=[0, -1.6, 0]))
    WM = merge(GUARD, P(body=[10, 8, 0], leg_l=[-4, 0, 0], leg_l_jt=[10, 0, 0], leg_r=[-6, 0, 0], leg_r_jt=[40, 0, 0], body_p=[0, -0.8, 0]))
    WB = merge(GUARD, P(body=[10, 4, -3], leg_l=[18, 0, 0], leg_l_jt=[8, 0, 0], leg_r=[-26, 0, 0], leg_r_jt=[30, 0, 0], body_p=[0, -1.6, 0]))
    WN = merge(GUARD, P(body=[10, 8, 0], leg_l=[-6, 0, 0], leg_l_jt=[40, 0, 0], leg_r=[-4, 0, 0], leg_r_jt=[10, 0, 0], body_p=[0, -0.8, 0]))
    K.clip("stalk", 20, [(0, "l", WA), (5, "io", WM), (10, "io", WB), (15, "io", WN), (20, "io", WA)], loop=True)

    # --- taunts: the armed point their blade at the prey and flick it; the unarmed throw their arms wide and roar
    PT = merge(stance("l", 18, 12), P(body=[2, -10, 0], head=[-4, 0, 8]), R((0.15, 0.15, 1), (0, 0.05, 1)), L((-0.4, -0.7, 0.4), (0, 0, 1)))
    FLK = merge(stance("l", 16, 12), P(body=[4, 12, 0]), R((0.75, -0.55, 0.3), (0.6, -0.6, 0.5)), L((-0.4, -0.7, 0.4), (0, 0, 1)))
    TW = merge(stance("l", 16, 12), P(body=[4, 8, 0]), R((0.5, 0.2, 0.6), (0.2, 0.9, 0.2)), L((-0.4, -0.7, 0.4), (0, 0, 1)))
    K.clip("taunt", 26, [(4, "io", PT), (9, "l", merge(PT, P(head=[-2, 0, 12]))), (12, "oo", FLK), (16, "io", TW), (21, "io", GUARD), (26, "io", REST)])
    RO = merge(stance("l", 14, 10), P(body=[-14, 0, 0], body_p=[0, -0.6, 0.4], head=[-24, 0, 0]), R((0.9, 0.3, 0.2), (0.8, 0.55, 0.1)),
               L((-0.9, 0.3, 0.2), (-0.8, 0.55, 0.1)))
    K.clip("taunt_u", 24, [(5, "io", RO)] + [(6 + i, "l", jitter(RO, 2.2 - i * 0.18, ["body", "head", "arm_r", "arm_l"], i)) for i in range(10)] +
           [(19, "io", merge(crouch(8), P(body=[8, 0, 0]), FISTS)), (24, "io", REST)])
    return K


# ------------------------------------------------------------------------------------------------------------------
# QUAD (33)
# ------------------------------------------------------------------------------------------------------------------
def fore(l, r=None, jl=0, jr=None):
    r, jr = l if r is None else r, jl if jr is None else jr
    return P(leg_fl=[l, 0, 0], leg_fr=[r, 0, 0], leg_fl_jt=[jl, 0, 0], leg_fr_jt=[jr, 0, 0])


def hind(l, r=None, jl=0, jr=None):
    r, jr = l if r is None else r, jl if jr is None else jr
    return P(leg_bl=[l, 0, 0], leg_br=[r, 0, 0], leg_bl_jt=[jl, 0, 0], leg_br_jt=[jr, 0, 0])


def quad():
    K = Kit((0.5, 0.7, 0.5))
    LOW = merge(P(body=[8, 0, 0], body_p=[0, -1.5, 0], head=[8, 0, 0], tail=[-20, 0, 0]), fore(-22, jl=36), hind(-14, jl=-26))
    K.clip("ready", 8, [(3, "io", merge(LOW, P(body_p=[0, -2.0, 0.4]))), (8, "o", LOW)], hold=True)

    # --- bite: gathered on the haunches, the jaws open in the air, snap shut, and the head worries what it holds
    A = merge(LOW, P(body=[-8, 0, 0], body_p=[0, -1.4, 1.8], head=[-24, 0, 0], jaw=[20, 0, 0], tail=[-34, 0, 0]), hind(-24, jl=-40))
    SPR = merge(P(body=[0, 0, 0], body_p=[0, -0.6, -1.2], head=[-8, 0, 0], jaw=[34, 0, 0], tail=[-6, 0, 0]), fore(-44, -36, 20), hind(22))
    OPEN = merge(P(body=[12, 0, 0], body_p=[0, -1.4, -3.8], head=[20, 0, 0], jaw=[36, 0, 0], tail=[10, 0, 0]), fore(-42, -34, 10, 14), hind(28, 22))
    SNAP = merge(OPEN, P(head=[32, 0, 0], jaw=[0, 0, 0]))
    END = merge(SNAP, P(head=[24, 0, 0], body_p=[0, -1.5, -3.0]))
    K.attack("bite", [(2, "io", LOW), (6, "o", A)], P(body_p=[0, -1.8, 2.4], jaw=[27, 0, 0]), 18,
             [(0, "l", A), (1, "i", SPR), (2, "oo", OPEN), (3, "oo", SNAP), (5, "io", merge(SNAP, P(head=[30, 20, 12], body=[12, -5, 0], tail=[8, 14, 0]))),
              (7, "io", merge(SNAP, P(head=[30, -18, -12], body=[12, 5, 0], tail=[8, -14, 0]))), (9, "io", END), (18, "io", REST)], END, 9)

    # --- swipe: the weight on the left, the right paw hooked back and raked down across
    A = merge(LOW, P(body=[-14, 12, 7], body_p=[0.5, 0.2, 0.8], head=[-4, 0, 0], leg_fr=[-96, 0, 20], leg_fr_jt=[54, 0, 0], tail=[-30, 12, 0]), hind(-20, jl=-30))
    HIT = merge(P(body=[12, -10, -4], body_p=[-0.4, -1.5, -2.0], head=[10, 0, 0], jaw=[12, 0, 0], tail=[0, -16, 0]), fore(-14, -34, 10, 4), hind(16))
    HIT["leg_fr"] = [-34, 0, -20]
    END = merge(HIT, P(body=[16, -18, -6], leg_fr=[14, 0, -26], leg_fr_jt=[14, 0, 0], jaw=[4, 0, 0]))
    K.attack("swipe", [(3, "io", merge(LOW, P(body=[-2, 6, 3], leg_fr=[-50, 0, 8], leg_fr_jt=[60, 0, 0]))), (6, "o", A)],
             P(body=[-18, 15, 8], leg_fr=[-104, 0, 22]), 16,
             [(0, "l", A), (3, "oo", HIT), (5, "o", END), (7, "l", END), (16, "io", REST)], END, 7)

    # --- maul: reared up on the hind legs, both paws and all the weight brought down
    G = merge(LOW, P(body=[14, 0, 0], body_p=[0, -2.4, 0.6]), fore(-26, jl=48), hind(-22, jl=-36))
    A = merge(P(body=[-40, 0, 0], body_p=[0, 2.4, 1.6], head=[4, 0, 0], jaw=[28, 0, 0], tail=[-14, 0, 0], leg_fl=[-92, 0, -10], leg_fr=[-78, 0, 10],
                leg_fl_jt=[50, 0, 0], leg_fr_jt=[62, 0, 0]), hind(34, 28, -34))
    TOP = merge(A, P(body=[-46, 0, 0], body_p=[0, 3.0, 0.8], leg_fl=[-112, 0, -8], leg_fr=[-104, 0, 8]))
    HIT = merge(P(body=[18, 0, 0], body_p=[0, -2.2, -2.6], head=[14, 0, 0], jaw=[0, 0, 0], tail=[18, 0, 0]), fore(-30, -24, 14, 18), hind(18, 14, -10))
    K.attack("maul", [(3, "io", G), (9, "o", A)], P(body=[-44, 0, 0], body_p=[0, 2.8, 1.4]), 22,
             [(0, "l", A), (2, "io", TOP), (4, "oo", HIT), (5, "l", jitter(HIT, 2.0, ["body", "head"], 0)), (6, "l", jitter(HIT, 1.2, ["body", "head"], 1)),
              (7, "l", jitter(HIT, 0.5, ["body"], 0)), (11, "l", HIT), (22, "io", REST)], HIT, 11)

    # --- pounce: the haunches wriggle, a long flat leap, the landing sinks and slides
    A = merge(LOW, P(body=[-5, 0, 0], body_p=[0, -2.6, 1.6], head=[-2, 0, 0], tail=[-40, 0, 0]), hind(-34, jl=-46), fore(-30, jl=44))
    AIR = merge(P(body=[-14, 0, 0], body_p=[0, 1.6, -3], head=[8, 0, 0], jaw=[28, 0, 0], tail=[22, 0, 0]), fore(-78, -66, 18, 26), hind(52, 46))
    TIP = merge(AIR, P(body=[8, 0, 0], body_p=[0, 1.0, -3.6], jaw=[34, 0, 0]), fore(-58, -50, 6, 10), hind(30, 24, -20))
    LAND = merge(P(body=[16, 0, 0], body_p=[0, -2.6, -2.4], head=[14, 0, 0], jaw=[0, 0, 0], tail=[-10, 0, 0]), fore(-34, -28, 48, 44), hind(-10, -4, -30))
    K.attack("pounce", [(3, "io", A), (5, "io", merge(A, P(body=[-5, 5, 0], tail=[-40, 16, 0]))), (7, "io", merge(A, P(body=[-5, -5, 0], tail=[-40, -16, 0]))),
                        (9, "io", A)], P(body_p=[0, -3.0, 2.2]), 22,
             [(0, "l", A), (3, "o", AIR), (6, "io", TIP), (8, "oo", LAND), (12, "o", merge(LAND, P(body_p=[0, -2.0, -2.0]))), (22, "io", REST)], LAND, 12)

    # --- reactions
    FL = merge(P(body=[-12, 0, 4], head=[-18, 0, 6], body_p=[0, -0.4, 1.6], tail=[-26, 0, 0], jaw=[14, 0, 0]), fore(14, 8, 8), hind(10, 14, -16))
    K.clip("flinch", 10, [(1, "oo", FL), (4, "o", scale_pose(FL, 0.45)), (10, "io", REST)])
    FS = merge(P(body=[-4, 12, -14], head=[-10, 16, -8], body_p=[-1.4, -0.4, 0], tail=[-16, -20, 0], jaw=[14, 0, 0], leg_fl=[0, 0, 12], leg_bl=[0, 0, 12],
                 leg_fr=[-8, 0, -8], leg_br=[8, 0, -8]))
    for nm, p in (("flinch_l", FS), ("flinch_r", mirror(FS))):
        K.clip(nm, 10, [(1, "oo", p), (4, "o", scale_pose(p, 0.45)), (10, "io", REST)])
    REEL = merge(P(body=[-16, 16, 14], head=[-16, 0, 10], body_p=[0.8, 0, 2.2], tail=[-30, 20, 0], jaw=[20, 0, 0]), fore(20, -14, 6, 30), hind(-6, 16, -20))
    BUCK = merge(P(body=[16, -6, -8], head=[10, 0, -6], body_p=[-0.6, -2.4, 1.6], tail=[-10, -10, 0]), fore(-30, -24, 56, 48), hind(-10, -4, -24))
    K.clip("stagger", 18, [(2, "oo", REEL), (7, "io", BUCK), (11, "io", merge(BUCK, P(head=[6, 16, 0], body_p=[0, -1.8, 1.0]))),
                           (14, "io", merge(LOW, P(head=[6, -12, 0]))), (18, "io", REST)])
    LIE = merge(P(body=[4, 0, 5], body_p=[0, -3.4, 0], head=[24, 0, 6], tail=[26, 0, 0], jaw=[8, 0, 0]), fore(-58, -52, 78, 72), hind(48, 40, -66, -56))
    K.clip("stun", 32, [(0, "l", LIE), (8, "io", merge(LIE, P(head=[20, 12, 10], body_p=[0, -3.0, 0]))), (16, "io", merge(LIE, P(head=[28, 0, 0], tail=[20, 10, 0]))),
                        (24, "io", merge(LIE, P(head=[20, -12, 2], body_p=[0, -3.0, 0]))), (32, "io", LIE)], loop=True, gaze=None)
    K.C["stuck"] = K.C["stun"]
    PR = merge(P(body=[-12, 0, 0], head=[-6, 14, 10], body_p=[0, -0.6, 1.4], jaw=[26, 0, 0], tail=[-30, 0, 0]), fore(6, -40, 6, 60), hind(-10, jl=-20))
    K.clip("parry", 12, [(1, "oo", PR), (3, "l", jitter(PR, 2, ["body", "head"], 0)), (12, "io", REST)])
    HOP = merge(P(body=[-10, 0, 0], body_p=[0, 1.2, 2.0], head=[4, 0, 0], tail=[14, 0, 0]), fore(-40, jl=30), hind(-26, jl=-20))
    DOWN = merge(LOW, P(body=[10, 0, 0], body_p=[0, -2.4, 0.8], jaw=[16, 0, 0]))
    K.clip("dodge_back", 11, [(1, "io", LOW), (3, "oo", HOP), (6, "o", DOWN), (11, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        SD = P(body=[0, 10 * s, 13 * s], body_p=[1.6 * s, 0.6, 0], tail=[0, -24 * s, 0],
               **{f"leg_{f}{x}": [(-16 if f == "f" else 12), 0, -20 * s] for f in "fb" for x in "lr"}, leg_fl_jt=[26, 0, 0], leg_fr_jt=[26, 0, 0])
        K.clip("dodge_" + side, 11, [(1, "io", LOW), (3, "oo", SD), (6, "o", merge(DOWN, P(body=[8, 4 * s, -5 * s]))), (11, "io", REST)])

    # --- circling: a trot on crossed diagonals, eyes on the prey; stalking: shoulders rolling, belly low
    def trot(a, b, ja, jb, side, y, roll):
        return merge(LOW, P(leg_fl=[-16 - a, 0, side], leg_br=[-8 - a, 0, side], leg_fr=[-16 - b, 0, -side], leg_bl=[-8 - b, 0, -side], leg_fl_jt=[ja, 0, 0],
                            leg_br_jt=[-ja * 0.8, 0, 0], leg_fr_jt=[jb, 0, 0], leg_bl_jt=[-jb * 0.8, 0, 0], body_p=[0, y, 0], body=[8, 0, roll], tail=[-20, roll * 3, 0]))
    for side, s in (("l", 1), ("r", -1)):
        T = [merge(p, P(head=[6, -16 * s, 0])) for p in (trot(-10, 8, 24, 24, 10 * s, -1.9, 2), trot(0, 0, 24, 58, 0, -1.0, 0),
                                                          trot(8, -10, 24, 24, -10 * s, -1.9, -2), trot(0, 0, 58, 24, 0, -1.0, 0))]
        K.clip("circle_" + side, 12, [(0, "l", T[0]), (3, "io", T[1]), (6, "io", T[2]), (9, "io", T[3]), (12, "io", T[0])], loop=True)
    T = [merge(p, P(head=[14, 0, 0])) for p in (trot(18, -14, 26, 30, 0, -2.4, 3), trot(2, 2, 26, 60, 0, -2.0, 0), trot(-14, 18, 30, 26, 0, -2.4, -3), trot(2, 2, 60, 26, 0, -2.0, 0))]
    K.clip("stalk", 20, [(0, "l", T[0]), (5, "io", T[1]), (10, "io", T[2]), (15, "io", T[3]), (20, "io", T[0])], loop=True)
    # --- taunt: the front goes down, the head comes low and long, the jaws tremble
    GR = merge(LOW, P(body=[12, 0, 0], body_p=[0, -2.2, 0.8], head=[10, 0, 0], jaw=[16, 0, 0], tail=[-44, 0, 0]), fore(-34, -26, 52, 46))
    K.clip("taunt", 26, [(5, "io", GR)] + [(6 + i * 2, "io", merge(GR, P(jaw=[12 + 9 * (i % 2), 0, 0], head=[10, 5 * (-1) ** (i // 2), 3 * (-1) ** (i // 2)]))) for i in range(6)] +
           [(18, "oo", merge(GR, P(body_p=[0, -1.4, -1.6], head=[2, 0, 0], jaw=[36, 0, 0]))), (20, "l", merge(GR, P(jaw=[0, 0, 0], body_p=[0, -1.6, -1.2]))), (26, "io", REST)])
    return K


# ------------------------------------------------------------------------------------------------------------------
# SPIDER (15) - eight legs leg_l1..4 / leg_r1..4 spread sideways; claws on crabs
# ------------------------------------------------------------------------------------------------------------------
def legs8(fn, jt=None):
    """fn(i, s) -> rotation of leg i on side s (1 left, -1 right); jt(i, s) -> its lower half. rz * s < 0 lifts a leg."""
    out = {}
    for i in range(1, 5):
        for side, s in (("l", 1), ("r", -1)):
            out[f"leg_{side}{i}"] = fn(i, s)
            if jt:
                out[f"leg_{side}{i}_jt"] = [0, 0, jt(i, s) * s]
    return out


def spider():
    K = Kit()
    LOW = merge(P(body_p=[0, -1, 0]), legs8(lambda i, s: [0, 0, 8 * s], lambda i, s: 0))
    K.clip("ready", 8, [(3, "io", merge(LOW, P(body_p=[0, -1.8, 0.4]))), (8, "o", LOW)], hold=True)
    REAR = merge(P(body=[-28, 0, 0], body_p=[0, 1.5, 1.5], head=[8, 0, 0], claw_l=[-60, 0, -20], claw_r=[-60, 0, 20]),
                 legs8(lambda i, s: [[0, -10 * s, -52 * s], [0, -6 * s, -30 * s], [0, 0, 6 * s], [0, 6 * s, 10 * s]][i - 1], lambda i, s: [40, 22, 0, 0][i - 1]))
    UP = merge(REAR, P(body=[-34, 0, 0], body_p=[0, 2.2, 0.8]), legs8(lambda i, s: [[0, -4 * s, -66 * s], [0, -2 * s, -42 * s], [0, 0, 8 * s], [0, 8 * s, 12 * s]][i - 1],
                                                                         lambda i, s: [18, 10, 0, 0][i - 1]))
    STAB = merge(P(body=[18, 0, 0], body_p=[0, -1.6, -2.6], head=[4, 0, 0], claw_l=[30, 0, 10], claw_r=[30, 0, -10]),
                 legs8(lambda i, s: [[0, 14 * s, 24 * s], [0, 8 * s, 12 * s], [0, 0, -4 * s], [0, -8 * s, -4 * s]][i - 1], lambda i, s: [-12, -6, 0, 0][i - 1]))
    PULL = merge(LOW, P(body=[4, 0, 0], body_p=[0, -1.2, -1.0]), legs8(lambda i, s: [0, 4 * s, (-14 if i == 1 else 6) * s], lambda i, s: 14 if i == 1 else 0))
    K.attack("stab", [(3, "io", merge(LOW, P(body_p=[0, -2.0, 0.6]))), (8, "o", REAR)], P(body=[-32, 0, 0]), 18,
             [(0, "l", REAR), (1, "io", UP), (3, "oo", STAB), (4, "l", jitter(STAB, 1.8, ["body", "head"], 0)), (5, "l", jitter(STAB, 0.8, ["body"], 1)), (8, "l", STAB),
              (12, "io", PULL), (18, "io", REST)], STAB, 8)
    A = merge(P(body=[-10, 0, 0], body_p=[0, -0.6, 2.0], head=[-16, 0, 0], claw_l=[-30, -24, 0], claw_r=[-30, 24, 0]), legs8(lambda i, s: [0, -8 * s, 14 * s], lambda i, s: 6))
    OPEN = merge(P(body=[8, 0, 0], body_p=[0, -0.6, -2.6], head=[-10, 0, 0], claw_l=[-10, -34, 0], claw_r=[-10, 34, 0]), legs8(lambda i, s: [0, 14 * s, -8 * s], lambda i, s: 0))
    HIT = merge(OPEN, P(body=[16, 0, 0], body_p=[0, -1.4, -3.4], head=[24, 0, 0], claw_l=[14, 32, 0], claw_r=[14, -32, 0]))
    CHEW = merge(HIT, P(head=[14, 8, 0], claw_l=[8, 20, 0], claw_r=[8, -20, 0]))
    K.attack("bite", [(2, "io", LOW), (6, "o", A)], P(body_p=[0, -1.0, 2.6]), 16,
             [(0, "l", A), (2, "oo", OPEN), (3, "oo", HIT), (5, "io", CHEW), (7, "io", merge(HIT, P(head=[22, -8, 0]))), (16, "io", REST)], HIT, 7)
    # --- leap: all eight legs fold, throw it, and it comes down forelegs first
    A = merge(P(body=[6, 0, 0], body_p=[0, -2.6, 1.2], head=[-8, 0, 0]), legs8(lambda i, s: [0, 0, -20 * s], lambda i, s: 34))
    AIR = merge(P(body=[-18, 0, 0], body_p=[0, 2.4, -2], head=[0, 0, 0], claw_l=[-40, -20, 0], claw_r=[-40, 20, 0]),
                legs8(lambda i, s: [[0, 18 * s, -50 * s], [0, 10 * s, -32 * s], [0, -8 * s, 14 * s], [0, -20 * s, 18 * s]][i - 1], lambda i, s: [10, 10, -10, -10][i - 1]))
    LAND = merge(STAB, P(body=[12, 0, 0], body_p=[0, -2.4, -2.4]), legs8(lambda i, s: [0, [16, 6, -4, -10][i - 1] * s, [12, -4, -12, -12][i - 1] * s], lambda i, s: [0, 16, 24, 24][i - 1]))
    K.attack("leap", [(4, "io", A), (9, "l", A)], P(body_p=[0, -3.0, 1.6]), 22,
             [(0, "l", A), (3, "oo", AIR), (6, "l", merge(AIR, P(body=[4, 0, 0]))), (8, "oo", LAND), (12, "o", merge(LAND, P(body_p=[0, -1.8, -2.0]))), (22, "io", REST)], LAND, 12)
    FL = merge(P(body=[-14, 0, 6], body_p=[0, 0.4, 1.8], head=[-12, 0, 0]), legs8(lambda i, s: [0, 6 * s, (-22 if i < 3 else 8) * s], lambda i, s: 14 if i < 3 else 0))
    K.clip("flinch", 10, [(1, "oo", FL), (4, "o", scale_pose(FL, 0.45)), (10, "io", REST)])
    FS = merge(P(body=[-2, 12, -14], body_p=[-1.6, 0, 0], head=[0, 14, 0]), legs8(lambda i, s: [0, 0, (-26 if s == 1 else 12) * s], lambda i, s: 20 if s == 1 else 0))
    for nm, p in (("flinch_l", FS), ("flinch_r", mirror(FS))):
        K.clip(nm, 10, [(1, "oo", p), (4, "o", scale_pose(p, 0.45)), (10, "io", REST)])
    REEL = merge(P(body=[-20, 20, 14], body_p=[0, 1.0, 2.4], head=[-10, -14, 0]), legs8(lambda i, s: [0, 14 * s, (-34 if (i + (s > 0)) % 2 else -8) * s], lambda i, s: 20))
    SPL = merge(P(body=[8, -6, -6], body_p=[0, -2.4, 1.2], head=[10, 0, 0]), legs8(lambda i, s: [0, -6 * s, -16 * s], lambda i, s: 10))
    K.clip("stagger", 18, [(2, "oo", REEL), (7, "io", SPL), (12, "io", merge(SPL, P(body=[4, 4, 4], body_p=[0, -1.8, 0.6]))), (18, "io", REST)])
    CURL = merge(P(body_p=[0, -2.5, 0], body=[4, 0, 0], head=[14, 0, 0]), legs8(lambda i, s: [0, 0, -36 * s], lambda i, s: 50))
    TW = lambda k: legs8(lambda i, s: [0, 0, (-36 - (7 if (i + (s > 0) + k) % 3 == 0 else 0)) * s], lambda i, s: 50 + (9 if (i + (s > 0) + k) % 3 == 0 else 0))
    K.clip("stun", 24, [(0, "l", CURL), (6, "io", merge(CURL, TW(0), P(body=[7, 5, 0]))), (12, "io", merge(CURL, TW(1))), (18, "io", merge(CURL, TW(2), P(body=[5, -5, 0]))),
                        (24, "io", CURL)], loop=True)
    K.C["stuck"] = K.C["stun"]
    K.clip("parry", 12, [(1, "oo", REAR), (3, "l", jitter(REAR, 2, ["body"], 0)), (12, "io", REST)])
    K.clip("dodge_back", 11, [(1, "io", merge(LOW, P(body_p=[0, -2, 0]))), (3, "oo", merge(P(body=[-10, 0, 0], body_p=[0, 1.4, 1.8]), legs8(lambda i, s: [0, 14 * s, -14 * s], lambda i, s: 14))),
                              (6, "o", merge(LOW, P(body_p=[0, -2.0, 0.6]))), (11, "io", REST)])
    for side, s0 in (("left", 1), ("right", -1)):
        K.clip("dodge_" + side, 11, [(1, "io", merge(LOW, P(body_p=[0, -2, 0]))),
                                     (3, "oo", merge(P(body=[0, 0, 13 * s0], body_p=[1.6 * s0, 0.8, 0]), legs8(lambda i, s: [0, 0, (-24 if s == s0 else 10) * s], lambda i, s: 12))),
                                     (6, "o", merge(LOW, P(body_p=[0.6 * s0, -2.0, 0]))), (11, "io", REST)])

    # the gait: legs 1, 3 of one side step with 2, 4 of the other; a stepping leg lifts, bends and swings, the rest push
    def gait(ph, sw, lean):
        def leg(i, s):
            a = ph + (0 if (i % 2 == 1) == (s == 1) else math.pi)
            return [0, sw * math.cos(a) * s, (6 - 26 * max(0, math.sin(a))) * s]
        return merge(P(body_p=[0, -1.2 + 0.35 * math.cos(2 * ph), 0], body=[2, 0, lean + 1.5 * math.sin(ph)]),
                     legs8(leg, lambda i, s: 26 * max(0, math.sin(ph + (0 if (i % 2 == 1) == (s == 1) else math.pi)))))
    for nm, sw, lean in (("circle_l", 15, 4), ("circle_r", -15, -4), ("stalk", 18, 0)):
        K.clip(nm, 8, [(t, "l", gait(t / 8 * 2 * math.pi, sw, lean)) for t in range(9)], loop=True)
    WV = lambda a, b: merge(REAR, {"leg_l1": [0, -10, -52 - a], "leg_r1": [0, 10, 52 + b], "leg_l1_jt": [0, 0, 40 + b], "leg_r1_jt": [0, 0, -40 - a]},
                            P(claw_l=[-60 - a / 2, 0, -20], claw_r=[-60 - b / 2, 0, 20], body=[-28, 0, (a - b) / 6]))
    K.clip("taunt", 26, [(5, "io", REAR), (8, "io", WV(24, 0)), (11, "io", WV(0, 24)), (14, "io", WV(24, 0)), (17, "io", WV(0, 24)), (20, "oo", merge(LOW, P(body_p=[0, -2, -1]))),
                         (26, "io", REST)])
    return K


# ------------------------------------------------------------------------------------------------------------------
# FLYER (19): wings that beat through everything, a head that pecks, legs that rake
# ------------------------------------------------------------------------------------------------------------------
def wings(up, sweep=0, tilt=0, roll=0):
    """up > 0 raises both wings, sweep > 0 draws them back, roll dips one side."""
    return P(wing_l=[tilt, sweep, -up - roll], wing_r=[tilt, -sweep, up - roll])


def flyer():
    K = Kit((0.6, 0.6, 0.7))
    legs = lambda a, j: P(leg_l=[a, 0, 0], leg_r=[a, 0, 0], leg_l_jt=[j, 0, 0], leg_r_jt=[j, 0, 0])
    UP = merge(wings(50, 10), P(body=[-10, 0, 0], head=[-8, 0, 0], tail=[-12, 0, 0]), legs(-30, 20))
    K.clip("ready", 8, [(4, "io", merge(UP, wings(-10, 5), P(body_p=[0, 0.8, 0]))), (8, "o", UP)], hold=True)
    A = merge(wings(62, 14), P(body=[-22, 0, 0], body_p=[0, 1.6, 2.2], head=[-22, 0, 0], neck=[-22, 0, 0], jaw=[30, 0, 0], tail=[-20, 0, 0]), legs(-40, 34))
    HIT = merge(wings(-34, -20), P(body=[20, 0, 0], body_p=[0, -1, -4.2], head=[22, 0, 0], neck=[22, 0, 0], jaw=[34, 0, 0], tail=[22, 0, 0]), legs(24, 0))
    SNAP = merge(HIT, P(head=[30, 0, 0], jaw=[0, 0, 0]))
    END = merge(SNAP, wings(6, -4), P(body=[12, 0, 0], body_p=[0, -0.4, -2.6]))
    K.attack("peck", [(3, "io", merge(wings(-16), P(body=[-8, 0, 0], body_p=[0, 0.4, 1]), legs(-20, 20))), (7, "o", A)], P(body_p=[0, 2.2, 2.6], neck=[-28, 0, 0]), 18,
             [(0, "l", A), (2, "oo", HIT), (3, "oo", SNAP), (7, "io", END), (11, "io", merge(wings(48, 8), P(body=[-8, 0, 0], body_p=[0, 0.8, -0.6]), legs(-20, 10))),
              (14, "io", merge(wings(-16), P(body_p=[0, 0.8, 0]))), (18, "io", REST)], END, 7)
    A = merge(wings(82, 28, -18), P(body=[-28, 0, 0], body_p=[0, 2.4, 1.2], head=[-4, 0, 0], jaw=[20, 0, 0], tail=[-24, 0, 0]), legs(-60, 42))
    HIT = merge(wings(-44, -30, 28), P(body=[10, 0, 0], body_p=[0, 0.4, -2], head=[8, 0, 0], jaw=[30, 0, 0], tail=[16, 0, 0]), legs(-82, -10))
    B2 = merge(wings(44, 14), P(body=[-6, 0, 0], body_p=[0, 1.2, -1], head=[0, 0, 0], jaw=[10, 0, 0]), legs(-50, 20))
    K.attack("buffet", [(3, "io", merge(wings(10), P(body=[-8, 0, 0], body_p=[0, -0.6, 0]), legs(-20, 20))), (8, "o", A)], merge(wings(90, 32, -20), P(body_p=[0, 3.0, 1.4])), 22,
             [(0, "l", A), (3, "oo", HIT), (6, "l", HIT), (9, "io", B2), (11, "oo", merge(HIT, wings(-26, -16, 14))), (15, "io", wings(26, 4)), (22, "io", REST)], HIT, 6)
    # --- swoop: up and over, wings folded back, talons first
    A = merge(wings(70, 20), P(body=[-30, 0, 0], body_p=[0, 4.4, 2.6], head=[10, 0, 0], tail=[-26, 0, 0]), legs(-20, 50))
    DIVE = merge(wings(26, 62), P(body=[42, 0, 0], body_p=[0, 2.0, -1.6], head=[-6, 0, 0], jaw=[24, 0, 0], tail=[6, 0, 0]), legs(10, 30))
    HIT = merge(wings(56, 10), P(body=[-16, 0, 0], body_p=[0, -1.4, -4.4], head=[10, 0, 0], jaw=[32, 0, 0], tail=[28, 0, 0]), legs(-96, 16))
    END = merge(wings(-40, -10), P(body=[-22, 0, 0], body_p=[0, 0.6, -3.0], head=[6, 0, 0], tail=[14, 0, 0]), legs(-40, 50))
    K.attack("swoop", [(3, "io", merge(wings(-30), P(body=[4, 0, 0], body_p=[0, -1, 0.6]))), (6, "io", merge(wings(40), P(body_p=[0, 1.6, 1.4], body=[-14, 0, 0]))), (10, "o", A)],
             P(body_p=[0, 5.2, 3.0]), 24,
             [(0, "l", A), (2, "io", DIVE), (4, "oo", HIT), (8, "io", END), (12, "io", merge(wings(56, 8), P(body=[-14, 0, 0], body_p=[0, 1.6, -1.4]), legs(-30, 20))),
              (17, "io", merge(wings(-14), P(body_p=[0, 1.0, 0]))), (24, "io", REST)], END, 8)
    FL = merge(wings(64), P(body=[-20, 0, 8], head=[-16, 0, 0], body_p=[0, 1, 1.8], tail=[-20, 0, 0], jaw=[20, 0, 0]), legs(24, 16))
    K.clip("flinch", 10, [(1, "oo", FL), (4, "io", merge(wings(-20), P(body=[-6, 0, 0], body_p=[0, 0.8, 0.8]))), (10, "io", REST)])
    FS = merge(wings(34, 0, 0, 34), P(body=[-6, 14, -24], body_p=[-1.8, 0.2, 0], head=[-8, 14, 0], tail=[0, -20, 0], jaw=[20, 0, 0]))
    for nm, p in (("flinch_l", FS), ("flinch_r", mirror(FS))):
        K.clip(nm, 10, [(1, "oo", p), (4, "io", merge(scale_pose(p, 0.4), wings(-16))), (10, "io", REST)])
    K.clip("stagger", 18, [(2, "oo", merge(wings(56, 20, 0, 34), P(body=[-26, 20, 26], head=[-10, 0, 0], body_p=[0, 1.4, 2.4], jaw=[26, 0, 0], tail=[-20, 24, 0]), legs(30, 10))),
                           (5, "io", merge(wings(-20, 0, 0, -30), P(body=[4, 6, -18], body_p=[0, -2.0, 1.6]))), (8, "io", merge(wings(64, 0, 0, 10), P(body=[-12, 0, 10], body_p=[0, -1.4, 1]))),
                           (11, "io", merge(wings(-30), P(body=[4, 0, -6], body_p=[0, 0.4, 0.6]))), (14, "io", wings(40)), (18, "io", REST)])
    DN = merge(wings(-40, 10), P(body=[20, 0, 0], body_p=[0, -2.5, 0], head=[30, 0, 0], jaw=[12, 0, 0], tail=[16, 0, 0]), legs(40, 20))
    K.clip("stun", 24, [(0, "l", DN), (6, "io", merge(DN, wings(-26, 6, 0, 8), P(head=[26, 12, 8]))), (12, "io", merge(DN, P(body_p=[0, -2.1, 0]))),
                        (18, "io", merge(DN, wings(-26, 6, 0, -8), P(head=[26, -12, -8]))), (24, "io", DN)], loop=True, gaze=None)
    K.C["stuck"] = K.C["stun"]
    SH = merge(wings(20, -58), P(body=[-12, 0, 0], body_p=[0, 0.6, 1], head=[14, 0, 0]), legs(-50, 30))
    K.clip("parry", 12, [(1, "oo", SH), (3, "l", jitter(SH, 2.5, ["body", "wing_l", "wing_r"], 0)), (5, "oo", merge(wings(40, 20), P(body=[-14, 0, 0]))), (12, "io", REST)])
    K.clip("dodge_back", 11, [(1, "io", wings(50)), (3, "oo", merge(wings(-46, -20), P(body=[-24, 0, 0], body_p=[0, 2, 2.4]), legs(-50, 30))), (7, "io", merge(wings(40), P(body_p=[0, 1, 0.8]))),
                              (11, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        K.clip("dodge_" + side, 11, [(1, "io", wings(46)), (3, "oo", merge(wings(4, 24), P(body=[0, 0, 38 * s], body_p=[2.0 * s, 0.8, 0], tail=[0, -20 * s, 0]), legs(20, 20))),
                                     (7, "io", merge(wings(44), P(body=[0, 0, 10 * s]))), (11, "io", REST)])
    bt = lambda ph, lean: merge(wings(12 + 48 * math.cos(ph), 8 + 10 * math.sin(ph), -12 * math.sin(ph)),
                                P(body=[-10, 0, lean], body_p=[0, 0.8 - 0.9 * math.cos(ph - 0.8), 0], tail=[-10 + 8 * math.sin(ph), 0, 0], head=[-4, 0, 0]), legs(-30 + 6 * math.sin(ph), 20))
    for nm, lean in (("circle_l", 15), ("circle_r", -15), ("stalk", 0)):
        K.clip(nm, 10, [(t, "l", bt(t / 10 * 2 * math.pi, lean)) for t in range(11)], loop=True)
    SC = merge(wings(34, -24, -10), P(body=[-24, 0, 0], body_p=[0, 1.6, 0.6], head=[-20, 0, 0], neck=[-14, 0, 0], jaw=[40, 0, 0], tail=[-24, 0, 0]), legs(-50, 20))
    K.clip("taunt", 24, [(2, "io", wings(-20)), (6, "oo", SC)] + [(7 + i, "l", jitter(SC, 2.6, ["wing_l", "wing_r", "head", "jaw"], i)) for i in range(9)] +
           [(19, "io", merge(wings(-24), P(jaw=[0, 0, 0]))), (24, "io", REST)])
    return K


# ------------------------------------------------------------------------------------------------------------------
# WISP (15) and SLIME (3): one body - squash and stretch that rings like jelly;  SERPENT (4): a wave down a chain
# ------------------------------------------------------------------------------------------------------------------
def sq(y, **kw):
    """Squashed or stretched to `y` of its height, the volume kept."""
    r = round(1 / math.sqrt(y), 3)
    return P(body_s=[r, y, r], **kw)


def ring_down(t0, amp, n, step, lift=0):
    """A damped wobble: squash, stretch, squash ... each a little less."""
    return [(t0 + i * step, "io", sq(1 + amp * (-0.55) ** i, body_p=[0, lift * (0.5 ** (i + 1)), 0], body=[0, 0, 0])) for i in range(n)]


def blob(wisp):
    K = Kit()
    lift = 2 if wisp else 0
    ARM = lambda a, j, out=0: P(arm_l=[a, 0, -out], arm_r=[a, 0, out], arm_l_jt=[j, 0, 0], arm_r_jt=[j, 0, 0]) if wisp else {}
    K.clip("ready", 8, [(3, "io", sq(1.12, body_p=[0, lift, 0])), (8, "o", merge(sq(0.8, body_p=[0, lift, 0]), ARM(-30, -30, 14)))], hold=True)
    if wisp:
        A = merge(sq(0.72, body_p=[0, lift + 0.6, 2.6], body=[-16, 0, 0]), ARM(-50, -60, 44))
        HIT = merge(P(body_s=[0.8, 0.95, 1.5], body_p=[0, lift, -5.5], body=[26, 0, 0]), ARM(-94, 0, -8))
        OVER = merge(P(body_s=[1.2, 0.95, 0.85], body_p=[0, lift, -4.4], body=[-10, 0, 0]), ARM(-60, -20, 30))
        K.attack("dash", [(3, "io", sq(1.15, body_p=[0, lift + 0.8, 0.6])), (7, "o", A)], P(body_p=[0, lift + 0.8, 3.4]), 20,
                 [(0, "l", A), (3, "oo", HIT), (6, "o", OVER)] + ring_down(9, -0.14, 3, 3, lift) + [(20, "io", REST)], OVER, 6)
    else:
        A = sq(0.56, body_p=[0, 0, 1.0], body=[0, 0, 0])
        JUMP = sq(1.55, body_p=[0, 4, -1.0], body=[-8, 0, 0])
        SPLAT = sq(0.46, body_p=[0, 0, -2.0], body=[0, 0, 0])
        K.attack("slam", [(3, "io", sq(1.14)), (8, "o", A)], sq(0.5, body_p=[0, 0, 1.2]), 20,
                 [(0, "l", A), (1, "oo", JUMP), (2, "l", merge(sq(1.2, body_p=[0, 5, -1.8]), P(body=[10, 0, 0]))), (3, "oo", SPLAT)] + ring_down(6, 0.34, 4, 3)
                 + [(20, "io", REST)], sq(1.34, body_p=[0, 0, 0], body=[0, 0, 0]), 6)
    FL = merge(sq(0.78, body=[-16, 0, 8], body_p=[0, lift, 1.6]), ARM(-20, -30, 40))
    K.clip("flinch", 12, [(1, "oo", FL), (4, "io", sq(1.16)), (7, "io", sq(0.93)), (12, "io", REST)])
    FS = merge(P(body_s=[0.76, 1.1, 1.1], body=[0, 10, -18], body_p=[-1.6, lift, 0]), ARM(-20, -30, 40))
    for nm, p in (("flinch_l", FS), ("flinch_r", mirror(FS))):
        K.clip(nm, 12, [(1, "oo", p), (4, "io", P(body_s=[1.14, 0.95, 0.95], body=[0, 0, 5 if nm[-1] == "l" else -5])), (7, "io", sq(0.96)), (12, "io", REST)])
    K.clip("stagger", 18, [(2, "oo", merge(sq(0.62, body=[-22, 14, 16], body_p=[0, lift, 2.2]), ARM(-70, -20, 50))), (5, "io", sq(1.3, body=[10, -6, -10], body_p=[0, lift, 1]))] +
           ring_down(8, -0.24, 3, 3) + [(18, "io", REST)])
    SAG = merge(sq(0.62, body_p=[0, -1 if wisp else 0, 0], body=[0, 0, 0]), ARM(10, -6, 6))
    K.clip("stun", 28, [(0, "l", SAG), (7, "io", merge(SAG, sq(0.68), P(body=[4, 0, 6]))), (14, "io", merge(SAG, sq(0.6))), (21, "io", merge(SAG, sq(0.68), P(body=[4, 0, -6]))),
                        (28, "io", SAG)], loop=True)
    K.C["stuck"] = K.C["stun"]
    K.clip("parry", 12, [(1, "oo", merge(P(body_s=[1.3, 1.15, 0.6], body_p=[0, lift, 0.8]), ARM(-100, -60, -20)))] + ring_down(4, 0.18, 2, 3) + [(12, "io", REST)])
    K.clip("dodge_back", 11, [(1, "io", sq(0.76)), (3, "oo", merge(P(body_s=[0.8, 1.05, 1.35], body_p=[0, lift + 1, 2.6], body=[-12, 0, 0]), ARM(-60, 0, 20))), (6, "io", sq(0.82)),
                              (11, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        K.clip("dodge_" + side, 11, [(1, "io", sq(0.76)), (3, "oo", merge(P(body_s=[1.35, 0.95, 0.8], body_p=[2.0 * s, lift + 0.6, 0], body=[0, 0, 18 * s]), ARM(-30, 0, 40))),
                                     (6, "io", sq(0.84, body=[0, 0, -5 * s])), (11, "io", REST)])
    hop = lambda ph, lean: merge(sq(1 + 0.13 * math.sin(ph), body_p=[0, lift * 0.5 + (1.2 if wisp else 1.4) * max(0, math.sin(ph - 0.5)), 0], body=[4 * math.cos(ph), 0, lean + 3 * math.cos(ph)]),
                                 ARM(-24 + 10 * math.sin(ph), -24, 16))
    for nm, lean in (("circle_l", 8), ("circle_r", -8), ("stalk", 0)):
        K.clip(nm, 12, [(t, "l", hop(t / 12 * 2 * math.pi, lean)) for t in range(13)], loop=True)
    PF = merge(P(body_s=[1.24, 1.24, 1.24], body_p=[0, lift, 0]), ARM(-120, -20, 40))
    K.clip("taunt", 24, [(3, "io", sq(0.8)), (7, "oo", PF)] + [(8 + i, "l", merge(PF, P(body_s=[1.24 + 0.07 * (-1) ** i, 1.24 - 0.07 * (-1) ** i, 1.24 + 0.07 * (-1) ** i], body=[0, 0, 3 * (-1) ** i])))
                                                               for i in range(8)] + ring_down(17, -0.16, 2, 3) + [(24, "io", REST)])
    return K


def serpent():
    K = Kit()
    S = [f"seg_{i}" for i in range(1, 6)]

    def body(yaw, pitch, head, **kw):                     # yaw(i), pitch(i): each joint's turn, from the neck (0) to the tail (4)
        p = {s: [pitch(i), yaw(i), 0] for i, s in enumerate(S)}
        p["head"] = head
        return merge(p, P(**kw))
    zig = lambda a: lambda i: a * (1 if i % 2 else -1)
    fall = lambda a: lambda i: -a * i / 4
    COIL = body(zig(28), fall(10), [-22, 0, 0])
    K.clip("ready", 8, [(4, "io", body(zig(14), fall(4), [-8, 0, 0])), (8, "o", COIL)], hold=True)
    HOOD = P(hood_l=[0, 0, 30], hood_r=[0, 0, -30])
    A = merge(body(zig(42), fall(24), [-34, 0, 0], jaw=[22, 0, 0], root_p=[0, 0, 1.6]), HOOD)
    HIT = body(zig(4), fall(-4), [10, 0, 0], jaw=[42, 0, 0], root_p=[0, 0, -4.4], hood_l=[0, 0, 10], hood_r=[0, 0, -10])
    SNAP = merge(HIT, P(head=[26, 0, 0], jaw=[0, 0, 0], root_p=[0, 0, -4.8]))
    REC = body(zig(24), fall(10), [-10, 0, 0], jaw=[0, 0, 0], root_p=[0, 0, -1.0])
    for nm in ("strike", "spit"):
        K.attack(nm, [(3, "io", COIL), (8, "o", A)], P(root_p=[0, 0, 2.2], jaw=[28, 0, 0]), 18,
                 [(0, "l", A), (2, "oo", HIT), (3, "oo", SNAP), (5, "l", SNAP), (9, "io", REC), (18, "io", REST)], REC, 9)
    # --- lash: the length of it is drawn to one side and cracked across, the tail last
    A = body(lambda i: 16 + 5 * i, fall(8), [-10, -30, 0], root_p=[0, 0, 0.8])
    END = body(lambda i: -18 - 4 * i, fall(2), [0, 28, 0], root_p=[0, 0, -1.0])
    lag = lambda k: body(lambda i: (16 + 5 * i) + (-34 - 9 * i) * min(1, max(0, k * 1.6 - i * 0.15)), fall(5), [-6, -30 + 58 * k, 0])
    K.attack("lash", [(3, "io", COIL), (8, "o", A)], P(root_p=[0, 0, 1.4]), 20,
             [(0, "l", A), (1, "l", lag(0.3)), (2, "l", lag(0.6)), (3, "l", lag(0.9)), (4, "l", lag(1.0)), (6, "o", END), (9, "l", END), (20, "io", REST)], END, 9)
    FL = body(zig(20), fall(-6), [-30, 0, 0], jaw=[24, 0, 0], root_p=[0, 0, 1.6])
    K.clip("flinch", 10, [(1, "oo", FL), (4, "o", scale_pose(FL, 0.45)), (10, "io", REST)])
    FS = body(lambda i: 14 - 8 * i, fall(4), [-12, 34, -12], jaw=[24, 0, 0], root_p=[-1.4, 0, 0])
    for nm, p in (("flinch_l", FS), ("flinch_r", mirror(FS))):
        K.clip(nm, 10, [(1, "oo", p), (4, "o", scale_pose(p, 0.45)), (10, "io", REST)])
    K.clip("stagger", 18, [(2, "oo", body(zig(36), fall(16), [-40, -26, 20], jaw=[36, 0, 0], root_p=[0, 0, 2])), (7, "io", body(zig(-24), fall(-4), [22, 14, -8], jaw=[6, 0, 0], root_p=[0, 0, 1])),
                           (12, "io", body(zig(12), fall(0), [12, -12, 0])), (18, "io", REST)])
    LIMP = lambda k: body(lambda i: 10 * math.sin(i * 1.3 + k), fall(-4), [26, 10 * math.sin(k), 20 + 5 * math.cos(k)], jaw=[12, 0, 0])
    K.clip("stun", 24, [(t, "io", LIMP(t / 24 * 2 * math.pi)) for t in (0, 6, 12, 18, 24)], loop=True)
    K.C["stuck"] = K.C["stun"]
    WARD = merge(body(zig(44), fall(22), [-30, 20, 0], jaw=[30, 0, 0]), HOOD)
    K.clip("parry", 12, [(1, "oo", WARD), (3, "l", jitter(WARD, 2.5, ["head", "seg_1"], 0)), (12, "io", REST)])
    K.clip("dodge_back", 11, [(3, "oo", body(zig(44), fall(16), [-20, 0, 0], root_p=[0, 0, 3])), (6, "io", COIL), (11, "io", REST)])
    for side, s in (("left", 1), ("right", -1)):
        K.clip("dodge_" + side, 11, [(3, "oo", body(zig(32 * s), fall(4), [0, -30 * s, 0], root_p=[2.2 * s, 0, 0])), (6, "io", COIL), (11, "io", REST)])
    wave = lambda ph, a, lift, turn: body(lambda i: a * math.sin(ph - i * 1.25), fall(lift), [-18, turn - 0.6 * a * math.sin(ph + 0.4), 0])
    for nm, a, turn in (("circle_l", 26, -12), ("circle_r", 26, 12), ("stalk", 20, 0)):
        K.clip(nm, 16, [(t, "l", wave((1 if nm != "circle_r" else -1) * t / 16 * 2 * math.pi, a, 10, turn)) for t in range(0, 17)], loop=True)
    TA = lambda k: merge(body(zig(34), fall(28), [-26, 16 * math.sin(k), 6 * math.sin(k)], jaw=[34, 0, 0]), HOOD)
    keys = [(6, "o", TA(0))]
    for i in range(1, 13):
        p = TA(i / 12 * 4 * math.pi)
        p["seg_5"] = [p["seg_5"][0], p["seg_5"][1] + 10 * (-1) ** i, 0]        # the tail rattles
        keys.append((6 + i, "l", p))
    K.clip("taunt", 26, keys + [(26, "io", REST)])
    return K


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
    "armed": [["cut_r", "cut_l"], ["chop"], ["thrust"], ["cut_r", "rise"], ["kick", "thrust"], ["sweep"], ["cut_r", "cut_l", "chop"], ["rise", "cut_l", "sweep"]],
    "unarmed": [["swipe_r", "swipe_l"], ["slam"], ["kick_u", "swipe_r"], ["charge"], ["swipe_r", "swipe_l", "slam"], ["swipe_l", "kick_u", "charge"]],
    "quad": [["bite"], ["swipe", "bite"], ["pounce"], ["maul"], ["bite", "swipe", "maul"]],
    "spider": [["stab"], ["bite"], ["bite", "stab"], ["leap"], ["bite", "bite", "stab"]],
    "flyer": [["peck"], ["buffet"], ["peck", "peck"], ["swoop"], ["peck", "peck", "buffet"]],
    "wisp": [["dash"], ["dash", "dash"]],
    "slime": [["slam"], ["slam", "slam"], ["slam", "slam", "slam"]],
    "serpent": [["strike"], ["strike", "strike"], ["lash"], ["lash", "strike", "strike"]],
}


def arc(t, n, c, r, s=200):
    return dict(t=t, n=n, c=c, r=r, s=s)


def claw(t, n, c, r, k=3):
    return dict(t=t, n=n, c=c, r=r, k=k, s=200)


def ln(t, a, b):
    return dict(t=t, a=a, b=b)


# how far and how hard each move reaches (blocks; share of the mob's hit), its shape, and the light it draws:
# steel for blades, claw marks for claws; `dust` = the ground jumps where it lands. `strong`: only for monsters of level 60 and up
MOVE = {
    "cut_r": dict(hit=3, range=3.0, mult=1.0, high=True, theme="steel", vfx=[arc(2, [0.7, -0.7, 0], [0, 1.25, 0.3], 2.7)]),
    "cut_l": dict(hit=3, range=3.0, mult=1.0, high=True, theme="steel", vfx=[arc(2, [0.35, 0.94, 0], [0, 1.2, 0.3], 2.7)]),
    "chop": dict(hit=3, range=3.2, mult=1.45, heavy=True, cone=0.6, theme="steel", dust=1.5, vfx=[arc(1, [1, 0, 0], [0.1, 1.2, 0.4], 2.7)]),
    "thrust": dict(hit=3, range=4.0, mult=1.2, line=0.9, lunge=dict(t=1, f=0.9), theme="steel", vfx=[ln(2, [0.2, 1.15, 0.6], [0.2, 1.15, 3.6])]),
    "rise": dict(hit=3, range=3.0, mult=1.1, cone=0.45, theme="steel", vfx=[arc(1, [-0.9, -0.4, 0], [0, 1.1, 0.4], 2.6)]),
    "sweep": dict(hit=3, range=3.4, mult=1.35, high=True, heavy=True, cone=-0.1, strong=True, theme="steel", vfx=[arc(2, [0.06, -1, 0], [0, 1.15, 0.2], 3.1)]),
    "kick": dict(hit=2, range=2.4, mult=0.6, noStuck=True), "kick_u": dict(hit=2, range=2.4, mult=0.6, noStuck=True),
    "swipe_r": dict(hit=3, range=2.7, mult=0.9, high=True, theme="claw", vfx=[claw(2, [0.6, -0.8, 0], [0, 1.2, 0.4], 2.0)]),
    "swipe_l": dict(hit=3, range=2.7, mult=0.9, high=True, theme="claw", vfx=[claw(2, [0.6, 0.8, 0], [0, 1.2, 0.4], 2.0)]),
    "slam": dict(hit=3, range=3.0, mult=1.4, heavy=True, cone=0.5, dust=1.8),
    "charge": dict(hit=3, range=3.0, mult=1.3, heavy=True, line=1.0, lunge=dict(t=0, f=1.5)),
    "bite": dict(hit=3, range=2.8, mult=1.0, lunge=dict(t=0, f=0.7)),
    "swipe": dict(hit=3, range=2.6, mult=0.9, high=True, theme="claw", vfx=[claw(2, [0.6, -0.8, 0], [0, 0.9, 0.5], 1.9)]),
    "maul": dict(hit=4, range=2.8, mult=1.4, heavy=True, cone=0.5, dust=1.6, theme="claw", vfx=[claw(3, [1, -0.1, 0], [0, 1.0, 0.6], 2.0)]),
    "pounce": dict(hit=8, range=2.8, mult=1.35, heavy=True, lunge=dict(t=1, f=1.4, up=0.3), arc=360, dust=1.5),
    "stab": dict(hit=3, range=2.8, mult=1.15, heavy=True, cone=0.5, dust=1.0),
    "leap": dict(hit=8, range=2.8, mult=1.35, heavy=True, lunge=dict(t=1, f=1.4, up=0.32), arc=360, dust=1.6),
    "peck": dict(hit=3, range=2.6, mult=1.0, lunge=dict(t=0, f=0.6)), "buffet": dict(hit=3, range=3.0, mult=0.9, arc=360, dust=2.2),
    "swoop": dict(hit=4, range=2.9, mult=1.35, heavy=True, line=0.9, lunge=dict(t=1, f=1.5), theme="claw", vfx=[claw(3, [1, 0, 0], [0, 1.0, 0.8], 1.9)]),
    "dash": dict(hit=3, range=3.0, mult=1.1, line=0.8, lunge=dict(t=0, f=1.2)),
    "strike": dict(hit=3, range=3.0, mult=1.1, line=0.7, lunge=dict(t=0, f=0.5)),
    "lash": dict(hit=3, range=3.0, mult=1.0, cone=-0.1, dust=1.6),
}
THEMES = {"steel": dict(main=[0.8, 0.88, 1], alt=[1, 1, 1], deep=[0.25, 0.3, 0.45]), "claw": dict(main=[1, 0.42, 0.32], alt=[1, 0.86, 0.72], deep=[0.42, 0.07, 0.05])}
KIT_SETS = {"biped": ("armed", "unarmed")}


KITS = {"biped": biped, "quad": quad, "spider": spider, "flyer": flyer, "wisp": lambda: blob(True), "slime": lambda: blob(False), "serpent": serpent}


def template_kit(tpl):
    """One template's clips, with the wind-ups that link the blows of its strings."""
    K = KITS[tpl]()
    for sett in KIT_SETS.get(tpl, (tpl,)):
        for st in STRINGS[sett]:
            assert all(m in K.ATK and m in MOVE for m in st), (tpl, st)
            for a, b in zip(st, st[1:]):
                K.chain(a, b)
    return K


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
    with multiprocessing.get_context("fork").Pool(min(7, os.cpu_count() or 1)) as pool:
        kits = dict(zip(KITS, pool.map(template_kit, KITS)))
    T = {k: v.C for k, v in kits.items()}
    anims, ticks, links = {}, {}, {}
    for tpl, K in kits.items():
        for r in [tpl] + (list(ALIAS) if tpl == "biped" else []):
            links.update({f"{r}.{m}": t for m, t in K.LINK.items()})
    for tpl, clips in T.items():
        alias = {"biped": JT_ALIAS, "quad": QUAD_ALIAS, "flyer": FLY_ALIAS, "spider": {}, "wisp": JT_ALIAS, "slime": {}, "serpent": {}}[tpl]
        for nm, c in clips.items():
            anims[f"{PREFIX}{tpl}.{nm}"] = to_json(c, alias, legs_in_body=(tpl == "biped"))
            ticks[f"{tpl}.{nm}"] = c.at or c.ticks
    for rig, amap in ALIAS.items():
        for nm, c in T["biped"].items():
            j = to_json(c, {}, legs_in_body=LEGS_IN_BODY[rig])
            anims[f"{PREFIX}{rig}.{nm}"] = rename(j, amap, {})
            ticks[f"{rig}.{nm}"] = c.at or c.ticks
    out = os.path.join(ROOT, "RP", "animations", "bw_rpg_mobs.animation.json")
    json.dump({"format_version": "1.8.0", "animations": anims}, open(out, "w", encoding="utf-8"), separators=(",", ":"))
    rigs = arcania_rigs()
    js = ["// Generated by tools/mob_moves.py - the Arcania field monsters' rigs and the lengths of their motion clips.",
          "/** typeId -> [rig, move set] */",
          "export const RIGS = " + json.dumps({k: list(v) for k, v in sorted(rigs.items())}, separators=(",", ":")) + ";",
          "/** `<rig>.<clip>` -> length in ticks (of a wind-up `_a`: the tick it reaches its pose; it coils on while held) */",
          "export const CLIP_TICKS = " + json.dumps(ticks, separators=(",", ":")) + ";",
          "/** `<rig>.<move>` -> tick of its _b clip from which the next move of a string takes over (its wind-up is `<next>_a_<move>`) */",
          "export const LINKS = " + json.dumps(links, separators=(",", ":")) + ";",
          "export const THEMES = " + json.dumps(THEMES, separators=(",", ":")) + ";",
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
