"""The Coil Sovereign's moves (docs/bosses.md 4.2): every attack and state clip, baked a key a tick from eased pose functions,
and the hit tracks the server judges with - worked out by forward kinematics on the very keys the game plays.

    TIMING, S1_HITS, S4_HITS, S8_HITS, S4_SPOTS      the table (ticks; 20 ticks = 1 s)
    clips(R)   -> {name: Bedrock animation}          <id>_a wind-up (hold_on_last_frame), <id>_b active + recovery back to rest, and the state clips
    tracks(R)  -> {id: [[t, a, b, radius], ...]}     the striking parts through the active window, t in ticks from the start of <id>_b
    parts(R)   -> {name: {"pos", "r"}}               the hittable parts at rest and in the windows that expose them
    python3 serpent_moves.py OUT                     contact sheets of every clip and the table of checks

Spaces. The rig (titans.Rig) keeps model units: +y up, facing -z, its right is -x, drawn at scale 2. Everything this module gives out is in
BLOCKS in the entity's frame: x to its right, y up from the ground, z forward (x = -mx / 8, y = my / 8, z = -mz / 8). Inside, points are in
the rig's "flipped" space (x to the right, z to the back, model units), which is what Rig.fk works in.

Poses are {bone: (rx, ry, rz)} added to the bind, as Rig.fk and the game both take them, with "pos": {bone: (x, y, z)} and "scale" beside.
"""
import math, re
import numpy as np
from rig import _rot, flip

TIMING = {"s1": (9, 20, 12), "s1x": (9, 12, 12), "s2": (12, 3, 18), "s3": (11, 7, 12), "s4": (10, 26, 18), "s5": (10, 8, 18),
          "s6": (12, 4, 16), "s7": (14, 20, 14), "s8": (32, 72, 40), "s9": (8, 4, 12), "s10": (12, 6, 16),
          "sl1": (5, 3, 8), "sl2": (4, 3, 8), "sl3": (5, 3, 9), "sl4": (6, 3, 12), "sc": (24, 4, 22), "sx": (14, 4, 20),
          "sl5": (6, 3, 10), "sl6": (3, 3, 9), "sl7": (8, 5, 12), "sspring": (14, 4, 14)}
S1_HITS = [0, 8, 16]                  # active ticks at which a swipe's dangerous ticks begin (s1x: the first two)
S1_DANGER = [3, 3, 4]                 # ... and how many of them each swipe has
S4_HITS = [0, 8, 16, 24]              # ... at which scythe 0, 1, 2, 3 comes down (2 dangerous ticks each)
S8_HITS = [0, 24, 48]                 # ... at which a volley leaves; the closing slam lands S8_SLAM ticks into the active part
S8_SLAM = 69
# The heavy moves were written on a slower clock and are played faster: OLD is that clock, RETIME the active ticks that are carried to whole
# ticks of the new one (old, new); between them, and across the wind-up and the recovery, time is squeezed evenly.
OLD = {"s1": (14, 28, 20), "s1x": (14, 16, 20), "s2": (20, 3, 30), "s3": (18, 8, 18), "s4": (16, 32, 30), "s5": (16, 10, 32),
       "s6": (20, 4, 26), "s7": (22, 24, 20), "s8": (44, 72, 56), "s9": (12, 4, 18), "s10": (18, 6, 24)}
A_S1 = [0, 12, 24]; A_S4 = [0, 10, 20, 30]; A_HOLD = 80; A_SQ = [26, 34, 42]; A_THROW = 55
RETIME = {"s1": [(12, 8), (24, 16)], "s1x": [(12, 8)], "s3": [(2, 2)], "s4": [(10, 8), (20, 16), (30, 24)]}
S4_SPOTS = [[1.3, 0.0, 6.0], [-1.3, 0.0, 6.0], [3.8, 0.0, 4.2], [-3.8, 0.0, 4.2]]      # where the point of scythe 0..3 is planted (blocks, entity frame)
S9_LAND = [0.0, 0.3, 9.2]             # where the whip's point comes down (blocks, entity frame)
S10_REACH = [0.0, 0.45, 9.2]          # how far the snare's point shoots
S10_HOLD = 64                         # s10_hold: the catch dragged in (0-11), lifted (11-18), squeezed, thrown at S10_THROW, home at 64
S10_SQUEEZE = [21, 27, 34]
S10_THROW = 44
HOLD_RETIME = [(0, 0), (26, 21), (34, 27), (42, 34), (55, 44), (80, 64)]
S10_BIND = [0.0, 5.4, 3.4]            # about where the bound victim is held (s10_path gives it tick by tick)
STATE = {"scircle_l": 20, "scircle_r": 20, "srear": 14, "sweave": 20, "sguard_a": 8, "sx_hold": 46, "parry": 10, "flinch": 10, "stagger": 18, "s10_hold": S10_HOLD, "dodge_back": 12, "dodge_left": 12, "dodge_right": 12, "s8_roar": 30, "enter": 60, "collapse_a": 24, "collapse_b": 24, "phase": 60, "slither": 20, "death": 140, "scythe_break": 20, "s6_hold": 24, "s6_throw": 14}
U = 8.0                               # model units to a block, at the entity's scale of 2


def blocks(v): return np.array((v[0] / U, v[1] / U, -v[2] / U))
def units(b): return np.array((b[0] * U, b[1] * U, -b[2] * U))


# =====================================================================================================================
# The skeleton: a fast copy of Rig.fk (checked against it in verify()), landmarks read off the cubes, and a small IK
# =====================================================================================================================
class Sk:
    def __init__(self, R):
        self.R = R; B = R.bones; self.names = list(B)
        self.par = {n: B[n]["parent"] for n in B}; self.piv = {n: flip(B[n]["pivot"]) for n in B}; self.bind = {n: np.array(B[n]["bind"], float) for n in B}
        num = lambda pre: sorted((n for n in B if re.fullmatch(pre + r"\d+", n)), key=lambda n: int(n[len(pre):]))
        self.spine, self.coil = num("spine"), num("coil")
        self.tail = []; n = self.coil[-1]                                           # the tail: whatever hangs off the last length of the coil
        while True:
            kids = [c for c in B if self.par[c] == n]
            if not kids: break
            n = kids[0]; self.tail.append(n)
        self.kids = {n: [c for c in B if self.par[c] == n] for n in B}
        self.rest = self.fk({})
        # ---- landmarks: (bone, point in model rest space)
        L = {}
        far = lambda bone, ref: max(self.corners(bone), key=lambda c: np.linalg.norm(c - ref))
        for side in ("right", "left"):
            for suf in ("", "2"):
                h = f"{side}HandArm{suf}"; f = f"{side}Fingers{suf}"
                L[f"wrist{suf}_{side}"] = (h, B[h]["pivot"]); L[f"knuckle{suf}_{side}"] = (h, B[f]["pivot"])
                L[f"elbow{suf}_{side}"] = (f"{side}ForeArm{suf}", B[f"{side}ForeArm{suf}"]["pivot"]); L[f"shoulder{suf}_{side}"] = (f"{side}Arm{suf}", B[f"{side}Arm{suf}"]["pivot"])
                c1 = far(f, np.array(B[h]["pivot"])); d1 = np.linalg.norm(c1 - np.array(B[h]["pivot"]))
                L[f"claw{suf}_{side}"] = (f, tuple(c1))                                      # the longest claw's point, and the point of the claw furthest from it
                L[f"clawB{suf}_{side}"] = (f, tuple(max((c for c in self.corners(f) if np.linalg.norm(c - np.array(B[h]["pivot"])) > d1 - 2.5), key=lambda c: np.linalg.norm(c - c1))))
                L[f"palm{suf}_{side}"] = (h, tuple((np.array(B[h]["pivot"]) + np.array(B[f]["pivot"])) / 2))
        c = self.corners("head"); zmin = c[:, 2].min(); tip = c[c[:, 2] < zmin + 0.6]
        L["snout"] = ("head", (0.0, float(tip[:, 1].mean()), float(zmin))); L["hinge"] = ("head", B["jaw"]["pivot"]); L["skull"] = ("head", B["head"]["pivot"])
        c = self.corners("jaw"); L["chin"] = ("jaw", (0.0, float(c[:, 1].min()), float(c[:, 2].min()) + 2.0))
        L["sting"] = (self.tail[-1], tuple(far(self.tail[-1], np.array(B[self.tail[-1]]["pivot"]))))
        for k, n in enumerate(self.tail): L[f"tail{k}"] = (n, B[n]["pivot"])
        for i in range(4):
            cq = f"scythe{i}c"; pv = np.array(B[cq]["pivot"]); cs = self.corners(cq); tip = max(cs, key=lambda q: np.linalg.norm(q - pv))
            L[f"sbase{i}"] = (f"scythe{i}", B[f"scythe{i}"]["pivot"]); L[f"sb{i}"] = (f"scythe{i}b", B[f"scythe{i}b"]["pivot"]); L[f"sc{i}"] = (cq, B[cq]["pivot"]); L[f"stip{i}"] = (cq, tuple(tip))
            cen = [self.cube_centre(cu) for cu in B[cq]["cubes"] if cu["kind"] == "obsid"] or [pv]
            reach = np.linalg.norm(tip - pv)
            L[f"smid{i}"] = (cq, tuple(min(cen, key=lambda q: abs(np.linalg.norm(q - pv) - 0.6 * reach))))                 # the middle of the blade
        for n in ("chest", "waist", "neck"): L[n] = (n, B[n]["pivot"])
        for n in self.coil: L[n] = (n, B[n]["pivot"])
        self.L = L

    def cube_centre(self, cu):
        M = self.R.cube_mat(np.eye(4), cu); return flip((M @ np.append(flip(np.array(cu["o"]) + np.array(cu["s"]) / 2), 1.0))[:3])

    def corners(self, bone, mat=None):
        """All the corners of a bone's cubes: in model rest space, or through a world matrix (then in flipped space)."""
        out = []
        for cu in self.R.bones[bone]["cubes"]:
            M = self.R.cube_mat(np.eye(4), cu); o, s = np.array(cu["o"]), np.array(cu["s"])
            for i in (0, 1):
                for j in (0, 1):
                    for k in (0, 1): out.append((M @ np.append(flip(o + s * (i, j, k)), 1.0)))
        out = np.array(out).reshape(-1, 4)
        if mat is not None: return (out @ mat.T)[:, :3]
        out = out[:, :3].copy(); out[:, 0] *= -1; return out

    def local(self, n, pose):
        Rm = _rot(*(self.bind[n] + np.asarray(pose.get(n, (0, 0, 0)), float))); p = self.piv[n]; t = p - Rm @ p
        off = pose.get("pos", {}).get(n)
        if off is not None: t = t + flip(off)
        if self.par[n] is None and "root_pos" in pose: t = t + flip(pose["root_pos"])
        M = np.eye(4); M[:3, :3] = Rm; M[:3, 3] = t; return M

    def fk(self, pose, only=None, mats=None):
        """World matrices. `only` (bones, parents first) recomputes just those over the matrices given."""
        out = {} if mats is None else dict(mats)
        for n in (only or self.names):
            M = self.local(n, pose); p = self.par[n]; out[n] = out[p] @ M if p else M
        return out

    def at(self, mats, lm):
        if isinstance(lm, list): return np.mean([self.at(mats, k) for k in lm], axis=0)            # (a list: the middle of several landmarks)
        b, p = self.L[lm] if isinstance(lm, str) else lm
        return (mats[b] @ np.append(flip(p), 1.0))[:3]

    def chain(self, top, leaves):
        """The bones from `top` down to each of `leaves`, parents first."""
        keep = set()
        for n in leaves:
            path = []
            while n is not None and n != top: path.append(n); n = self.par[n]
            if n == top: keep.update(path + [top])
        return [n for n in self.names if n in keep]

    def ik(self, pose, dofs, goals, iters=24, reg=0.02, stiff=None, step=40.0):
        """Damped least squares on Euler offsets. dofs: [(bone, axis)], goals: [(landmark, target in flipped space, weight)].
        `reg` pulls every dof to where it started (the pose given is the hint), `stiff` {(bone, axis): weight} more so. Returns a new pose."""
        pose = {k: (np.array(v, float) if k not in ("pos", "scale") else v) for k, v in pose.items()}
        for b, _ in dofs: pose.setdefault(b, np.zeros(3))
        base = self.fk(pose); tops = [b for b, _ in dofs]; top = next(n for n in self.names if n in tops)
        gb = lambda g: [self.L[k][0] for k in g] if isinstance(g, list) else [self.L[g][0] if isinstance(g, str) else g[0]]
        ch = self.chain(top, [b for g in goals for b in gb(g[0])] + tops)
        q0 = np.array([pose[b][a] for b, a in dofs]); q = q0.copy()
        w = np.array([reg * (1 + (stiff or {}).get(d, 0)) for d in dofs])
        def res(q):
            for (b, a), v in zip(dofs, q): pose[b][a] = v
            m = self.fk(pose, ch, base)
            return np.concatenate([(self.at(m, g[0]) - g[1]) * g[2] for g in goals] + [(q - q0) * w])
        mu = 1e-3; r = res(q); e = float(r @ r)
        for _ in range(iters):
            J = np.empty((len(r), len(q)))
            for k in range(len(q)):
                q[k] += 0.5; J[:, k] = (res(q) - r) / 0.5; q[k] -= 0.5
            for _try in range(6):
                dq = np.linalg.solve(J.T @ J + mu * np.eye(len(q)), -J.T @ r); n = np.abs(dq).max()
                if n > step: dq *= step / n
                r2 = res(q + dq); e2 = float(r2 @ r2)
                if e2 < e: q = q + dq; r, mu = r2, max(mu * 0.4, 1e-6); break
                mu *= 6
            else: break
            done = e - e2 < 1e-7 * (1 + e); e = e2
            if done: break
        res(q)
        return pose


# =====================================================================================================================
# Easing, and a move: keyed poses on one timeline (wind-up, then active + recovery), parts that lag, layers laid over, points pinned
# =====================================================================================================================
def ease(u, kind):
    u = 0.0 if u < 0 else 1.0 if u > 1 else u
    if kind == "lin": return u
    if kind == "io": return u * u * (3 - 2 * u)
    if kind == "io5": return u * u * u * (u * (6 * u - 15) + 10)
    if kind == "in": return u ** 2.4
    if kind == "in4": return u ** 4
    if kind == "out": return 1 - (1 - u) ** 2.4
    if kind == "out4": return 1 - (1 - u) ** 4
    if kind == "back": s = 2.2; v = u - 1; return v * v * ((s + 1) * v + s) + 1               # runs past, settles
    if kind == "sag": return 1 - (1 - u) ** 2 * math.cos(u * math.pi * 2.5)                        # lands, bounces twice
    if kind == "hold": return 0.0 if u < 1 else 1.0
    raise KeyError(kind)


def bump(t, a, b, c=None, d=None):
    """0 before a, 1 from b to c, 0 after d - smooth."""
    if c is None: c, d = b, b + (b - a)
    if t <= a or t >= d: return 0.0
    if t < b: return ease((t - a) / (b - a), "io")
    if t <= c: return 1.0
    return 1 - ease((t - c) / (d - c), "io")


class Move:
    def __init__(self, sk, na, nb=0, loop=False):
        self.sk, self.na, self.nb, self.loop = sk, na, nb, loop
        self.keys, self.lag, self.layers, self.pins, self.wraps = [], {}, [], [], []

    def key(self, t, pose, e="io"):
        self.keys.append((float(t), pose, e)); self.keys.sort(key=lambda k: k[0]); return pose

    def drag(self, bones, ticks):
        for b in ([bones] if isinstance(bones, str) else bones): self.lag[b] = ticks

    def layer(self, fn): self.layers.append(fn)

    def pin(self, t0, t1, dofs, goals, release=4, stiff=None, reg=0.01):
        """From t0 to t1 the landmarks stay on their targets whatever the body does; over `release` ticks after, the chain eases back to the keys."""
        self.pins.append((t0, t1, dofs, goals, release, stiff, reg))

    def _chan(self, t, bone, ch):
        K = self.keys
        zero = (1, 1, 1) if ch == "scale" else (0, 0, 0)
        if t <= K[0][0]: v = (K[0][1].get(ch, {}) if ch else K[0][1]).get(bone); return np.asarray(zero if v is None else v, float)
        for i in range(1, len(K)):
            if t <= K[i][0]:
                u = ease((t - K[i - 1][0]) / (K[i][0] - K[i - 1][0]), K[i][2])
                a, b = ((k[1].get(ch, {}) if ch else k[1]).get(bone) for k in (K[i - 1], K[i]))
                a = np.asarray(zero if a is None else a, float); b = np.asarray(zero if b is None else b, float)
                return a + (b - a) * u
        v = (K[-1][1].get(ch, {}) if ch else K[-1][1]).get(bone)
        return np.asarray(zero if v is None else v, float)

    def bones(self):
        s = set()
        for _, p, _ in self.keys: s.update(k for k in p if k not in ("pos", "scale", "root_pos"))
        return s

    def raw(self, t):
        """The keys and layers at tick t, before the pins."""
        out = {}; pos = {}; sc = {}
        end = self.na + self.nb
        for b in self._bones:
            tb = t - self.lag.get(b, 0.0)
            if self.loop: tb %= end
            out[b] = self._chan(tb, b, None)
        for b in self._pos: pos[b] = self._chan(t, b, "pos")
        for b in self._scale: sc[b] = self._chan(t, b, "scale")
        for fn in self.layers:
            for b, v in (fn(t) or {}).items():
                if b == "pos":
                    for bb, vv in v.items(): pos[bb] = pos.get(bb, np.zeros(3)) + np.asarray(vv, float)
                elif b == "scale":
                    for bb, vv in v.items(): sc[bb] = sc.get(bb, np.ones(3)) * np.asarray(vv, float)
                else: out[b] = out.get(b, np.zeros(3)) + np.asarray(v, float)
        if pos: out["pos"] = pos
        if sc: out["scale"] = sc
        return out

    def bake(self):
        """One pose a tick, 0 .. na + nb, pins solved in order (each tick's answer is the next one's hint)."""
        self._bones = sorted(self.bones()); self._pos = sorted({b for _, p, _ in self.keys for b in p.get("pos", {})}); self._scale = sorted({b for _, p, _ in self.keys for b in p.get("scale", {})})
        n = self.na + self.nb; frames = []; held = {}
        for t in range(n + 1):
            p = self.raw(t)
            for k, (t0, t1, dofs, goals, release, stiff, reg) in enumerate(self.pins):
                if t < t0 or t > t1 + release: continue
                if t <= t1:
                    seed = dict(p)
                    if k in held:
                        for (b, a) in dofs: seed[b] = np.array(seed.get(b, np.zeros(3)), float); seed[b][a] = held[k][(b, a)]
                    g = [(lm, tg(t) if callable(tg) else tg, w) for lm, tg, w in goals]
                    s = self.sk.ik(seed, dofs, g, iters=10, reg=reg, stiff=stiff)
                    held[k] = {(b, a): s[b][a] for b, a in dofs}
                    for b, _ in dofs: p[b] = s[b]
                else:
                    u = ease((t - t1) / release, "io")
                    for (b, a) in dofs:
                        p[b] = np.array(p.get(b, np.zeros(3)), float); p[b][a] = held[k][(b, a)] * (1 - u) + p[b][a] * u
            if self.guard: self._lift(p)
            frames.append(p)
        self.pre = {}
        for T, bone, delta in self.wraps:                                            # a full turn done: from tick T on the same pose is written a turn back
            self.pre[(T, bone)] = np.array(frames[T][bone], float)
            for t in range(T, n + 1): frames[t][bone] = np.array(frames[t][bone], float) + np.asarray(delta, float)
        if not (self.loop or self.hold_end):                                         # the end is the rest pose, exactly
            last = frames[-1]
            for b in list(last):
                if b == "pos": assert all(np.abs(v).max() < 0.05 for v in last[b].values()), "a position does not come home"; last[b] = {k: np.zeros(3) for k in last[b]}
                elif b == "scale": last[b] = {k: np.ones(3) for k in last[b]}
                else:
                    assert np.abs(last[b]).max() < 0.6, f"{b} does not come home: {last[b]}"; last[b] = np.zeros(3)
        self.frames = frames; return frames

    hold_end = False
    guard = True

    def _lift(self, p):
        """Whatever the keys did between two poses, no hand or blade goes down through the ground: the limb that would is raised just clear."""
        sk = self.sk; m = sk.fk(p)
        for side in ("right", "left"):
            for suf in ("", "2"):
                lms = [f"{k}{suf}_{side}" for k in ("wrist", "knuckle", "claw", "clawB")]; low = [lm for lm in lms if sk.at(m, lm)[1] < -0.15 * U]
                if low:
                    dofs = arm_dofs(side, bool(suf)); q = sk.ik(p, dofs, [(lm, np.array((0, 0.1 * U, 0)), np.array((0, 1.0, 0))) for lm in lms if sk.at(m, lm)[1] < 0.1 * U], iters=6, reg=0.05)
                    for b, _ in dofs: p[b] = q[b]
        lms = [f"tail{k}" for k in range(len(sk.tail))] + ["sting"]                                  # ... nor the tail, re-coiling from wherever it lay
        if any(sk.at(m, lm)[1] < -0.04 * U for lm in lms):
            dofs = [(b_, 0) for b_ in sk.tail]; q = sk.ik(p, dofs, [(lm, np.array((0, 0.16 * U, 0)), np.array((0, 1.0, 0))) for lm in lms if sk.at(m, lm)[1] < 0.1 * U], iters=8, reg=0.03)
            for b_, _ in dofs: p[b_] = q[b_]
        for i in range(4):
            lms = [f"stip{i}", f"smid{i}", f"sc{i}"]; low = [lm for lm in lms if sk.at(m, lm)[1] < -0.42 * U]
            if low:
                dofs = [(f"scythe{i}", a) for a in AX] + [(f"scythe{i}b", 2), (f"scythe{i}c", 2)]
                q = sk.ik(p, dofs, [(lm, np.array((0, -0.3 * U, 0)), np.array((0, 1.0, 0))) for lm in low], iters=6, reg=0.05)
                for b, _ in dofs: p[b] = q[b]

    def retime(self, anchors):
        """Play the same move on another clock: anchors [(old tick, new tick), ...] from 0 to the end, time running evenly between them.
        Keys, pins, layers and wraps all follow; mv.f carries an old tick to the new clock."""
        xo = [float(a) for a, _ in anchors]; xn = [float(b) for _, b in anchors]
        f = lambda t: float(np.interp(t, xo, xn)); g = lambda t: float(np.interp(t, xn, xo)); k = xn[-1] / xo[-1]
        self.keys = [(f(t), p, e) for t, p, e in self.keys]; self.lag = {b: v * k for b, v in self.lag.items()}
        self.layers = [(lambda t, fn=fn: fn(g(t))) for fn in self.layers]
        wrapg = lambda tg: (lambda t: tg(g(t))) if callable(tg) else tg
        self.pins = [(f(t0), f(t1), dofs, [(lm, wrapg(tg), w) for lm, tg, w in goals], max(2.0, f(t1 + rel) - f(t1)), stiff, reg) for t0, t1, dofs, goals, rel, stiff, reg in self.pins]
        for T, _, _ in self.wraps: assert abs(f(T) - round(f(T))) < 1e-9, "a wrap must fall on a whole tick"
        self.wraps = [(int(round(f(T))), b, d) for T, b, d in self.wraps]
        if self.nb: self.na, self.nb = int(round(f(self.na))), int(round(xn[-1] - f(self.na)))
        else: self.na = int(round(xn[-1]))
        self.f, self.g = f, g; return self

    f = g = staticmethod(lambda t: float(t))

    def wrap(self, T, bone, delta): self.wraps.append((T, bone, delta))

    # ---- to the game
    def clip(self, t0, t1, loop):
        """Ticks t0..t1 as a Bedrock animation, a key a tick. Bones that never leave rest are left out."""
        F = self.frames; bones = {}
        r2 = lambda v: [round(float(x), 2) + 0.0 for x in v]
        used = [b for b in self._bones + sorted({k for f in F for k in f if k not in ("pos", "scale", "root_pos")} - set(self._bones)) if any(np.abs(f.get(b, np.zeros(3))).max() > 0.004 for f in F)]
        for b in used:
            ks = {}
            for t in range(t0, t1 + 1):
                v = r2(F[t].get(b, (0, 0, 0)))
                if (t, b) in self.pre and t0 < t < t1: v = {"pre": r2(self.pre[(t, b)]), "post": v}
                elif (t, b) in self.pre and t == t1: v = r2(self.pre[(t, b)])
                ks[str(round((t - t0) * 0.05, 2))] = v
            bones[b] = {"rotation": ks}
        for ch, zero in (("pos", 0.0), ("scale", 1.0)):
            for b in sorted({k for f in F for k in f.get(ch, {})}):
                if not any(np.abs(np.asarray(f.get(ch, {}).get(b, (zero,) * 3)) - zero).max() > 0.002 for f in F): continue
                ks = {str(round((t - t0) * 0.05, 2)): [round(float(x), 3) + 0.0 for x in F[t].get(ch, {}).get(b, (zero,) * 3)] for t in range(t0, t1 + 1)}
                bones.setdefault(b, {})["position" if ch == "pos" else "scale"] = ks
        return {"loop": loop, "animation_length": round((t1 - t0) * 0.05, 2), "bones": bones}


def sample(anim, tick):
    """The pose a baked clip shows at a tick (fractions lerp between keys, as the game does)."""
    f = min(max(tick, 0.0), anim["animation_length"] * 20); i = int(math.floor(f + 1e-9)); u = f - i
    n = int(round(anim["animation_length"] * 20)); j = min(i + 1, n); pose = {}
    k = lambda t: str(round(t * 0.05, 2))
    side = lambda v, s: np.asarray(v[s] if isinstance(v, dict) else v, float)
    for b, ch in anim["bones"].items():
        for name, key in (("rotation", None), ("position", "pos"), ("scale", "scale")):
            if name not in ch: continue
            v = side(ch[name][k(i)], "post") if u < 1e-9 else side(ch[name][k(i)], "post") * (1 - u) + side(ch[name][k(j)], "pre") * u
            if key: pose.setdefault(key, {})[b] = v
            else: pose[b] = v
    return pose


# =====================================================================================================================
# Writing poses: the column by its bow, lean and twist; limbs by where their ends should be (chest space or the world)
# =====================================================================================================================
SIDES = (("right", 1), ("left", -1))
AX = (0, 1, 2)


def arm_dofs(side, low=False, hand=True):
    suf = "2" if low else ""
    return [(f"{side}{b}{suf}", a) for b in (("Arm", "ForeArm", "HandArm") if hand else ("Arm", "ForeArm")) for a in AX]


class Poser:
    def __init__(self, sk):
        self.sk = sk

    @staticmethod
    def add(p, bone, x=0.0, y=0.0, z=0.0):
        p[bone] = np.asarray(p.get(bone, (0, 0, 0)), float) + (x, y, z); return p

    def both(self, p, name, x=0.0, y=0.0, z=0.0, only=None):
        """The same turn on the right and (mirrored) on the left bone: right<name>, left<name>."""
        for side, s in SIDES:
            if only in (None, side): self.add(p, side + name, x, s * y, s * z)
        return p

    def col(self, p, fwd=0.0, side=0.0, twist=0.0, lo=1.0, hi=1.0):
        """Bow the column forward by `fwd` degrees in all (side: lean to its right; twist: turn to its right), shared out along it:
        lo and hi weigh its foot against its top."""
        S = self.sk.spine; n = len(S); w = np.array([lo + (hi - lo) * i / (n - 1) for i in range(n)]); w = w / w.sum()
        for b, k in zip(S, w): self.add(p, b, fwd * k, twist * k, -side * k)
        return p

    def wave(self, p, amp, phase, turns=1.0, axis=2):
        """A standing S along the column: amp degrees a joint at most."""
        S = self.sk.spine; n = len(S)
        for i, b in enumerate(S):
            v = [0, 0, 0]; v[axis] = amp * math.sin(phase + turns * 2 * math.pi * i / n); self.add(p, b, *v)
        return p

    def coil(self, p, tight=0.0, amp=0.0, phase=0.0, turns=2.0, lift=0.0, frm=0):
        """The coil: `tight` degrees more turn a joint (it draws in), a ripple of amp degrees, `lift` raising each length a little."""
        C = self.sk.coil; n = len(C)
        for i, b in enumerate(C[frm:], frm):
            self.add(p, b, lift, tight + amp * math.sin(phase + turns * 2 * math.pi * i / n), 0)
        return p

    def tail(self, p, lift=0.0, yaw=0.0, grow=1.0):
        """The tail's joints: each raised by lift and turned by yaw (toward the coil's turn), growing by `grow` a joint."""
        for k, b in enumerate(self.sk.tail): self.add(p, b, max(lift * grow ** k, 0.0 if k == 0 else -8.0), yaw * grow ** k, 0)                # (it cannot go down through the ground)
        return p

    def torso(self, p, chest=None, neck=None, free=(0,), w_neck=0.6, reg=0.03, iters=30, top=1.0):
        """Bend the column so the chest's root (and the neck's) come to world points (blocks). free: the axes the spine may turn about
        (0 bow, 1 twist, 2 lean). The pose given is the hint - a column already bowed one way keeps that way."""
        sk = self.sk; dofs = [(b, a) for b in sk.spine for a in free] + [("waist", 0), ("chest", 0)] + ([("waist", 2), ("chest", 1)] if len(free) > 1 else [])
        goals = []
        if chest is not None: goals.append(("chest", units(chest), 1.0))
        if neck is not None: goals.append(("neck", units(neck), w_neck))
        q = sk.ik(p, dofs, goals, iters=iters, reg=reg, stiff={("waist", 0): 1.5, ("chest", 0): 1.5})
        for b, _ in dofs: p[b] = q[b]
        return p

    # ---- limbs
    def frame(self, mats, origin_lm, s=1):
        """Chest space at a landmark: columns = out (to side s), up, forward - in flipped space, model units a block."""
        Rc = mats["chest"][:3, :3]; o = self.sk.at(mats, origin_lm)
        return o, np.column_stack((Rc[:, 0] * s, Rc[:, 1], -Rc[:, 2])) * U

    def _target(self, mats, v, space, origin, s):
        if v is None: return None
        if space == "w": return units(v)
        o, F = self.frame(mats, origin, s); return o + F @ np.asarray(v, float)

    def arm(self, p, side, wrist=None, elbow=None, tip=None, low=False, space="c", w_el=0.25, iters=30):
        """Put an arm's wrist (and, if given, its elbow near, and its claw tips at) points. space "c": (out, up, forward) blocks from its shoulder
        in the chest's own frame; "w": entity blocks. The pose it is given is the hint for which way the elbow goes."""
        suf = "2" if low else ""; s = 1 if side == "right" else -1; sk = self.sk
        m = sk.fk(p); T = lambda v: self._target(m, v, space, f"shoulder{suf}_{side}", s)
        dofs = [(f"{side}Arm{suf}", a) for a in AX] + [(f"{side}ForeArm{suf}", a) for a in AX]; goals = []
        if wrist is not None: goals.append((f"wrist{suf}_{side}", T(wrist), 1.0))
        if elbow is not None: goals.append((f"elbow{suf}_{side}", T(elbow), w_el))
        if tip is not None:
            dofs += [(f"{side}HandArm{suf}", a) for a in AX]; goals.append((f"claw{suf}_{side}", T(tip), 0.7 if wrist is not None else 1.0))
        q = sk.ik(p, dofs, goals, iters=iters)
        for b, _ in dofs: p[b] = q[b]
        return p

    def arms(self, p, wrist=None, elbow=None, tip=None, low=False, space="c", **k):
        """Both arms, mirrored (chest space; in world space x is mirrored)."""
        for side, s in SIDES:
            mir = (lambda v: v) if space == "c" else (lambda v: None if v is None else (v[0] * s, v[1], v[2]))
            self.arm(p, side, mir(wrist), mir(elbow), mir(tip), low, space, **k)
        return p

    SC_DOF = lambda self, i: [(f"scythe{i}", 0), (f"scythe{i}", 1), (f"scythe{i}", 2), (f"scythe{i}b", 2), (f"scythe{i}c", 2), (f"scythe{i}b", 0), (f"scythe{i}c", 0)]
    SC_STIFF = lambda self, i: {(f"scythe{i}b", 0): 14, (f"scythe{i}c", 0): 14}

    def scy(self, p, i, tip=None, heel=None, knee=None, space="c", w=0.3, iters=30):
        """A scythe-limb: its point at `tip`, the heel of its blade near `heel`, its middle joint near `knee`. Chest space is (out, up, forward) blocks
        from its socket, forward being the chest's front (so the fan at rest is out, up and BACK)."""
        s = 1 if i % 2 == 0 else -1; sk = self.sk; m = sk.fk(p); T = lambda v: self._target(m, v, space, f"sbase{i}", s); goals = []
        if tip is not None: goals.append((f"stip{i}", T(tip), 1.0))
        if heel is not None: goals.append((f"sc{i}", T(heel), w))
        if knee is not None: goals.append((f"sb{i}", T(knee), w))
        dofs = self.SC_DOF(i); q = sk.ik(p, dofs, goals, iters=iters, stiff=self.SC_STIFF(i))
        for b, _ in dofs: p[b] = q[b]
        return p

    def plant_goals(self, p, side, at, yaw=0.0, low=False, h=None):
        """Where a hand's wrist and claw tips go for it to lie on the ground at (x, z) blocks, fingers pointing `yaw` degrees to the right of forward."""
        suf = "2" if low else ""; sk = self.sk; m = sk.fk(p); h = h if h is not None else (0.6 if low else 0.9)
        d = np.linalg.norm(sk.at(m, f"claw{suf}_{side}") - sk.at(m, f"wrist{suf}_{side}")) / U; f = math.sqrt(max(d * d - (h - 0.2) ** 2, 0.01)); a = math.radians(yaw)
        return units((at[0], h, at[1])), units((at[0] + f * math.sin(a), 0.2, at[1] + f * math.cos(a)))

    def plant(self, p, side, at, yaw=0.0, elbow=None, low=False, curl=10.0, h=None):
        """Lay a hand on the ground (world blocks x, z), the elbow near `elbow`."""
        suf = "2" if low else ""; s = 1 if side == "right" else -1
        p[f"{side}Fingers{suf}"] = np.array((0, 0, -curl * s), float); p[f"{side}Thumb{suf}"] = np.array((0, 0, -curl * 0.8 * s), float)
        w, c = self.plant_goals(p, side, at, yaw, low, h); goals = [(f"wrist{suf}_{side}", w, 1.0), (f"claw{suf}_{side}", c, 1.0), (f"clawB{suf}_{side}", c, np.array((0, 1.0, 0)))]
        if elbow is not None: goals.append((f"elbow{suf}_{side}", units(elbow), 0.2))
        dofs = arm_dofs(side, low); q = self.sk.ik(p, dofs, goals, iters=30)
        for b, _ in dofs: p[b] = q[b]
        return p

    def sc(self, p, i, x=0.0, y=0.0, z=0.0, b=0.0, c=0.0):
        """A scythe-limb by hand: z raises it, x swings it forward, y rolls it; b and c open (+) or fold (-) its two further joints."""
        s = 1 if i % 2 == 0 else -1
        self.add(p, f"scythe{i}", x, s * y, s * z); self.add(p, f"scythe{i}b", 0, 0, s * b); self.add(p, f"scythe{i}c", 0, 0, s * c); return p

    def hang(self, p, side, low=True, dx=0.0, dz=0.3, drop=3.9, bend=0.5):
        """Let an arm hang from its shoulder (the world's down, not the chest's): the wrist `drop` blocks below, the elbow out a little."""
        suf = "2" if low else ""; s = 1 if side == "right" else -1; m = self.sk.fk(p); o = blocks(self.sk.at(m, f"shoulder{suf}_{side}"))
        return self.arm(p, side, wrist=(o[0] + s * dx, max(0.35, o[1] - drop), o[2] + dz), elbow=(o[0] + s * (dx * 0.5 + bend), o[1] - drop * 0.5, o[2] + dz * 0.5 - 0.3), low=low, space="w")

    def look(self, p, at, share=0.5, jaw=None):
        """Turn the neck and head so the snout points at a world point (blocks)."""
        sk = self.sk
        for _ in range(3):
            m = sk.fk(p); o = sk.at(m, "skull"); d = units(at) - o; L = np.linalg.norm(sk.at(m, "snout") - o)
            q = sk.ik(p, [("neck", 0), ("neck", 1), ("head", 0), ("head", 1)], [("snout", o + d / np.linalg.norm(d) * L, 1.0)], iters=8, reg=0.05)
            p["neck"], p["head"] = q["neck"], q["head"]
        if jaw is not None: self.add(p, "jaw", jaw)
        return p

    def hands(self, p, curl=0.0, spread=0.0, low=False, only=None):
        """Fingers and thumbs: curl > 0 closes the fist, < 0 splays the claws back."""
        suf = "2" if low else ""
        self.both(p, "Fingers" + suf, z=-curl, only=only); self.both(p, "Thumb" + suf, z=-curl * 0.8 - spread, only=only)
        return p


def cp(p, **over):
    q = {k: (dict(v) if k in ("pos", "scale") else np.array(v, float)) for k, v in p.items()}
    q.update(over); return q


# =====================================================================================================================
# Contact sheets
# =====================================================================================================================
def _cam(cam):
    c = np.array(cam, float); c /= np.linalg.norm(c); fwd = -c; right = np.cross(fwd, (0, 1, 0)); right /= np.linalg.norm(right)
    return right, np.cross(right, fwd)


def render_frame(R, pose, cam, W, H, scale, ox, oy, rings=(3, 4, 5), marks=(), label=None, gain=1.15):
    from PIL import Image, ImageDraw
    bg = (44, 46, 54); right, up = _cam(cam)
    pr = lambda q: (ox + float(np.dot(q, right)) * scale, oy - float(np.dot(q, up)) * scale)
    img = Image.new("RGB", (W, H), bg); d = ImageDraw.Draw(img)
    for r in rings:                                                                    # the ground: rings a block apart, and the way it faces
        pts = [pr(units((r * math.sin(a), 0, r * math.cos(a)))) for a in np.linspace(0, 2 * math.pi, 49)]
        d.line(pts, fill=(84, 88, 100) if r != 3 else (70, 72, 82), width=1)
    for z in range(0, 9): d.line([pr(units((-0.15, 0, z))), pr(units((0.15, 0, z)))], fill=(110, 114, 130))
    d.line([pr(units((0, 0, 0))), pr(units((0, 0, 8)))], fill=(70, 72, 82))
    arr = R.render(pose, cam, scale, W, H, ox, oy, atlas=getattr(R, "atlas", None), gain=gain, bg=bg)
    mask = Image.fromarray(((arr != np.array(bg, np.uint8)).any(2) * 255).astype(np.uint8))
    img.paste(Image.fromarray(arr), (0, 0), mask); d = ImageDraw.Draw(img)
    for mk in marks:
        x, y = pr(units(mk)); d.ellipse([x - 3, y - 3, x + 3, y + 3], outline=(120, 220, 140))
    x, y = pr(units((0, 0, 4.5))); x2, y2 = pr(units((0, 1.8, 4.5)))                    # a player's height, 4.5 blocks ahead
    d.line([(x, y), (x2, y2)], fill=(120, 220, 140), width=2)
    if label: d.text((6, 4), label, fill=(230, 230, 235))
    return img


VIEWS = {"front": (0.55, 0.3, -1.0), "side": (1.0, 0.12, 0.05), "top": (0.02, 1.0, -0.35), "back": (-0.6, 0.35, 1.0), "left": (-1.0, 0.25, -0.55)}


def sheet(R, poses, labels, path, views=("front", "side"), size=(330, 330), scale=2.55, shift=None):
    """Frames across, a camera a row."""
    from PIL import Image
    W, H = size; img = Image.new("RGB", (W * len(poses), H * len(views)), (20, 20, 24))
    for r, v in enumerate(views):
        far = scale < 2.2; dx = (shift or {}).get(v, {"side": 0.3 if far else 0.18, "front": 0.12 if far else 0.0}.get(v, 0.0))
        for c, (p, lab) in enumerate(zip(poses, labels)):
            oy = H * ((0.36 if far else 0.62) if v == "top" else 0.86)
            img.paste(render_frame(R, p, VIEWS[v], W, H, scale, W * (0.5 - dx), oy, label=lab), (c * W, r * H))
    img.save(path)


# =====================================================================================================================
# The moves
# =====================================================================================================================
class Lib:
    """Everything worked out for one rig: skeleton, poser, the moves and their baked frames."""
    def __init__(self, R):
        self.R, self.sk = R, Sk(R); self.P = Poser(self.sk); self.moves = {}

    def body(self, chest, neck=None, twist=0.0, lean=0.0, look=None, jaw=0.0, hint=20.0, roll=0.0, lo=-0.5, hi=2.0, w_neck=0.6):
        """The trunk of a pose: the column bent to carry the chest's root (and the neck's) to world points, twisted to its right by `twist`
        (half in the column, the rest in waist and chest), leaning to its right by `lean`; the head turned to look at a point."""
        P = self.P; p = {}
        P.col(p, fwd=hint, lo=lo, hi=hi, side=lean, twist=twist * 0.5); P.add(p, "waist", y=twist * 0.2); P.add(p, "chest", y=twist * 0.3, z=-roll)
        sk = self.sk; dofs = [(b, 0) for b in sk.spine] + [("waist", 0), ("chest", 0)]; goals = [("chest", units(chest), np.array((0.15, 1, 1)))]
        if neck is not None: goals.append(("neck", units(neck), np.array((0.1, 1, 1)) * w_neck))
        q = sk.ik(p, dofs, goals, iters=30, reg=0.03, stiff={("waist", 0): 1.5, ("chest", 0): 1.5})
        for b, _ in dofs: p[b] = q[b]
        if look is not None: P.look(p, look)
        if jaw: P.add(p, "jaw", jaw)
        return p

    def fan(self, p, lift=0.0, fold=0.0, fwd=0.0, only=None, spread=0.0):
        """The scythes together: lifted, folded in (blades tucked), swung forward; `spread` opens the fan wider."""
        for i in range(4):
            if only is None or i in only: self.P.sc(p, i, x=fwd, z=lift + spread * (0.4 if i < 2 else -0.6), b=-fold * 0.7 + spread * 0.5, c=-fold + spread * 0.6)
        return p


SOFT = {"rightHood": 1.5, "leftHood": 1.5, "rightFingers": 1.0, "leftFingers": 1.0, "rightThumb": 1.0, "leftThumb": 1.0,
        "rightFingers2": 1.0, "leftFingers2": 1.0, "rightThumb2": 1.0, "leftThumb2": 1.0, "jaw": 0.5}


def m_s1(L, three=True):
    """S1 claw flurry: upper arms in turn - right across, left across, then (from phase 2) the right again straight down. The lower arms end limp."""
    sk, P = L.sk, L.P; na, act, rec = OLD["s1" if three else "s1x"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT)
    oth = {"right": "left", "left": "right"}

    def cock(s, high=False, more=0.0):
        side = "right" if s > 0 else "left"
        p = L.body(chest=(0.3 * s, 6.95, -0.25), neck=(0.35 * s, 8.5, -0.1), twist=(12 if high else 34 + more) * s, lean=5 * s, look=(-0.4 * s, 1.3, 5.2), jaw=24, hint=-12)
        if high: P.arm(p, side, wrist=(1.1, 3.1, -0.9), elbow=(1.9, 1.2, -1.0))
        else: P.arm(p, side, wrist=(2.3, 1.6, -1.7), elbow=(2.4, 0.1, -1.5))
        P.arm(p, oth[side], wrist=(0.2, -1.9, 2.4), elbow=(1.5, -1.3, 0.6))
        P.hands(p, curl=-20, spread=-10, only=side); P.hands(p, curl=14, only=oth[side])
        P.arms(p, wrist=(0.45, -1.3, 1.5), elbow=(1.5, -1.1, 0.1), low=True); P.hands(p, curl=25, low=True)
        L.fan(p, lift=12, fold=14, fwd=-10); P.sc(p, 0 if s > 0 else 1, z=8); P.sc(p, 2 if s > 0 else 3, z=10, x=-8)
        P.coil(p, tight=0.8); P.tail(p, lift=3, yaw=-4 * s)
        return p

    def strike(s, u, down=False):
        """u 0: the claws meet the target, 1: the swipe is spent, 2: it has run on past."""
        side = "right" if s > 0 else "left"
        if down:
            chest, neck, tw = zip(((0.1 * s, 5.5, 1.7), (0.1 * s, 5.9, 3.3), 4), ((0.0, 4.7, 2.3), (0.0, 4.5, 3.9), -6), ((0.0, 4.5, 2.35), (0.0, 4.15, 3.95), -8))
            tip = ((0.7 * s, 2.7, 5.2), (0.45 * s, 0.3, 4.9), (0.45 * s, 0.3, 4.75)); el = ((1.9 * s, 5.2, 3.6), (2.3 * s, 3.6, 3.4), (2.4 * s, 3.3, 3.0))
        else:
            chest, neck, tw = zip(((0.0, 5.5, 1.6), (-0.1 * s, 5.9, 3.2), -4), ((-0.35 * s, 4.95, 2.15), (-0.5 * s, 5.0, 3.8), -36), ((-0.4 * s, 5.1, 2.0), (-0.6 * s, 5.3, 3.6), -46))
            tip = ((1.3 * s, 1.9, 5.1), (-2.2 * s, 0.75, 3.9), (-3.1 * s, 1.7, 2.4)); el = ((2.9 * s, 4.4, 3.4), (0.6 * s, 3.4, 4.2), (-0.6 * s, 4.0, 3.9))
        p = L.body(chest=chest[u], neck=neck[u], twist=tw[u] * s, lean=(-4, -9, -8)[u] * s, look=((0.5 * s, 1.4, 8.5), (-1.2 * s, 1.2, 8.0), (-0.9 * s, 1.4, 8.5))[u], jaw=(30, 16, 10)[u], hint=30)
        P.arm(p, side, tip=tip[u], elbow=el[u], space="w"); P.hands(p, curl=(-14, 6, 12)[u], only=side)
        P.arm(p, oth[side], wrist=((1.2, -2.2, -0.2), (1.9, -0.9, -1.2), (2.2, 0.6, -1.6))[u], elbow=((1.9, -1.0, -1.1), (2.4, -0.2, -1.5), (2.5, 0.0, -1.5))[u]); P.hands(p, curl=(10, 0, -12)[u], only=oth[side])
        P.arms(p, wrist=(0.5, -1.6, 1.3), elbow=(1.5, -1.2, 0.0), low=True); P.hands(p, curl=20, low=True)
        L.fan(p, lift=(4, -6, -2)[u], fold=(6, -8, -4)[u], fwd=(-4, 10, 6)[u]); P.sc(p, 0 if s > 0 else 1, x=(0, 12, 8)[u]); P.sc(p, 2 if s > 0 else 3, x=(0, 16, 10)[u], z=-6)
        P.coil(p, tight=(0.4, -0.6, -0.3)[u], amp=1.2, phase=u); P.tail(p, lift=(2, -2, 0)[u], yaw=(2, 7, 5)[u] * s)
        return p

    def slump(s, down, u):
        side = "right" if s > 0 else "left"; d = 0.12 * u
        p = L.body(chest=(-0.3 * s * (not down), 4.6 - d, 2.25), neck=(-0.4 * s * (not down), 4.2 - d * 1.5, 3.9), twist=(-8 if down else -30) * s, lean=-6 * s * (not down), look=(-0.6 * s, 0.5, 8.0), jaw=12 + 6 * u, hint=30)
        if down: P.plant(p, side, (0.45 * s, 3.1), yaw=-8 * s, elbow=(2.4 * s, 3.0, 2.9), curl=8)
        else: P.plant(p, side, (-1.6 * s, 2.9), yaw=-55 * s, elbow=(0.6 * s, 3.2, 3.9), curl=8)
        P.hang(p, oth[side], low=False, dx=0.5, dz=0.2, drop=3.3, bend=0.9); P.hands(p, curl=10, only=oth[side])
        for sd in ("right", "left"): P.hang(p, sd, dx=0.25 + 0.1 * u, dz=0.5, drop=3.7, bend=0.35)
        P.hands(p, curl=-6, spread=6, low=True)
        L.fan(p, lift=-12 - 3 * u, fold=-6, fwd=12); P.coil(p, tight=-0.5); P.tail(p, lift=-3)
        return p

    mv.key(0, {}); mv.key(9, cock(1), "out"); mv.key(na, cock(1, more=5), "lin")
    seq = [(1, False), (-1, False), (1, True)][:3 if three else 2]
    for k, (s, down) in enumerate(seq):
        T = na + A_S1[k]
        mv.key(T + 1.6, strike(s, 0, down), "in"); mv.key(T + 3.6, strike(s, 1, down), "lin"); mv.key(T + 6.5, strike(s, 2, down), "out")
        if k + 1 < len(seq):
            s2, d2 = seq[k + 1]; mv.key(T + 10, cock(s2, d2), "io"); mv.key(T + 12, cock(s2, d2, more=5), "lin")
    T = na + act
    mv.key(T + 5, slump(s, down, 0), "out"); mv.key(T + 11, slump(s, down, 1), "io"); mv.key(T + rec - 1.5, {}, "io"); mv.key(T + rec, {}, "lin")
    return mv


def impulses(times, decay=0.35, freq=1.1):
    """A layer's envelope: a damped ring after each of `times`."""
    def f(t):
        v = 0.0
        for T in times:
            if t >= T: d = t - T; v += math.exp(-decay * d) * math.cos(freq * d)
        return v
    return f


SLAM_AT = (0.55, 0.75, 3.75)          # where a wrist comes down in the double-fist slam (x mirrored; the knuckles and claws lie ahead of it)
SLAM_CURL = 24.0


def hand_pin(L, mv, t0, t1, side, at, yaw, curl, h=None, release=5):
    """Keep an upper hand where plant() put it."""
    ref = {f"{side}Fingers": np.array((0, 0, -curl * (1 if side == "right" else -1)), float)}; w, c = L.P.plant_goals(ref, side, at, yaw, h=h)
    mv.pin(t0, t1, arm_dofs(side), [(f"wrist_{side}", w, 1.0), (f"claw_{side}", c, 1.0), (f"clawB_{side}", c, np.array((0, 1.0, 0)))], release=release, reg=0.02)


def slam(L, mv, T0, T, rec, lift=None, hold=None):
    """The double-fist slam: arms locked overhead by T0 (the caller keys what comes before), the blow lands at T + 3, the hands stay on the
    ground while the body sags and heaves, and everything is home at T + 3 + rec. Returns the pin's last tick."""
    sk, P = L.sk, L.P; hold = hold if hold is not None else rec - 11

    def raised(more=0.0):
        p = L.body(chest=(0, 7.05 + 0.1 * more, -0.55 - 0.15 * more), neck=(0, 8.62 + 0.1 * more, -0.9 - 0.25 * more), look=(0, 3.0 + more, 7.0), jaw=30 + 6 * more, hint=-18, lo=1.5, hi=0.5)
        P.arms(p, wrist=(-1.5, 3.05, -0.5 - 0.3 * more), elbow=(0.9, 2.0, -0.1)); P.hands(p, curl=42, spread=10); P.both(p, "HandArm", z=-18)
        P.arms(p, wrist=(1.4, -2.0, 1.2), elbow=(1.7, -1.0, -0.2), low=True); P.hands(p, curl=-10, low=True)
        L.fan(p, lift=8 + 4 * more, fold=-6, fwd=-14 - 4 * more, spread=6); P.both(p, "Hood", y=10, z=-6); P.coil(p, tight=1.2); P.tail(p, lift=6)
        return p

    def down(u):
        """u 0: halfway down, 1: the blow, 2: the sag after it, 3: heaving, 4: pushing up."""
        chest = ((0, 5.9, 1.3), (0, 3.75, 1.8), (0, 3.45, 1.85), (0, 3.7, 1.8), (0, 4.5, 1.5))[u]; neck = ((0, 6.9, 2.6), (0, 3.4, 3.4), (0, 2.95, 3.45), (0, 3.3, 3.4), (0, 4.6, 3.1))[u]
        p = L.body(chest=chest, neck=neck, look=((0, 0.5, 6.5), (0, 0.6, 7.5), (0, 0.2, 6.5), (0, 0.8, 8.0), (0, 1.4, 9.0))[u], jaw=(34, 20, 8, 14, 10)[u], hint=40, lo=0.4, hi=1.6)
        if u == 0: P.arms(p, wrist=(-1.2, 1.5, 2.9), elbow=(1.1, 1.3, 1.2)); P.hands(p, curl=42, spread=10)
        else:
            for side, s in SIDES: P.plant(p, side, (SLAM_AT[0] * s, SLAM_AT[2]), yaw=5 * s, elbow=(2.6 * s, (2.5, 2.2, 2.5, 3.0)[u - 1], 3.4), curl=SLAM_CURL, h=SLAM_AT[1])
        P.arms(p, wrist=((1.2, -1.9, 1.3), (0.9, -1.7, 1.6), (0.8, -1.9, 1.7), (0.8, -1.8, 1.5), (0.6, -2.2, 1.5))[u], elbow=(1.7, -1.0, 0.0), low=True); P.hands(p, curl=(0, 16, 10, 10, 6)[u], low=True)
        L.fan(p, lift=(6, -14, -8, -6, -2)[u], fold=(4, -14, -6, -2, 0)[u], fwd=(-4, 22, 14, 10, 4)[u]); P.both(p, "Hood", y=(8, -6, 0, 0, 0)[u])
        P.coil(p, tight=(0.6, -1.2, -0.6, -0.3, 0)[u]); P.tail(p, lift=(4, 9, 2, 0, 0)[u], yaw=(0, -5, -2, 0, 0)[u])
        return p

    R1 = raised(1.0)
    if lift is None: lift = raised(0.0)
    mv.key(T0, lift, "out"); mv.key(T, R1, "lin")
    mv.key(T + 1.5, down(0), "in"); mv.key(T + 3, down(1), "lin"); mv.key(T + 5.5, down(2), "out"); mv.key(T + 3 + hold * 0.55, down(3), "io"); mv.key(T + 3 + hold, down(4), "io")
    mv.key(T + 3 + rec - 1, {}, "io"); mv.key(T + 3 + rec, {}, "lin")
    for side, s in SIDES: hand_pin(L, mv, T + 3, T + 3 + hold - 2, side, (SLAM_AT[0] * s, SLAM_AT[2]), 5 * s, SLAM_CURL, h=SLAM_AT[1])
    return T + 3 + hold - 2


def m_s2(L):
    """S2 double-fist slam: both upper arms locked overhead, down in three ticks, the hands left on the ground."""
    na, act, rec = OLD["s2"]; mv = Move(L.sk, na, act + rec); mv.lag.update(SOFT)
    mv.key(0, {}); P = L.P
    dip = L.body(chest=(0, 6.3, 0.7), neck=(0, 7.8, 1.3), look=(0, 1.5, 7), jaw=6, hint=10)                 # a breath in before the arms go up
    P.arms(dip, wrist=(0.5, -2.6, 1.6), elbow=(1.5, -1.3, 0.2)); P.hands(dip, curl=30); L.fan(dip, lift=-6, fold=8); P.coil(dip, tight=0.6)
    mv.key(4, dip, "io"); slam(L, mv, 14, na, rec)
    return mv


def _euler_y(sk, bone, th):
    """Turning a bone about the world's vertical through the origin by th degrees to its right: (its Euler y offset, its position offset)."""
    assert abs(sk.bind[bone][2]) < 1e-6 and sk.par[sk.par[bone]] == "root" or sk.par[bone] == "root"
    p = sk.piv[bone]; off = _rot(0, th, 0) @ p - p
    return (0.0, th, 0.0), flip(off)


def m_s3(L):
    """S3 tail sweep: the whole coil turns once under the column (to its left - the tail trails), the tail's end low on the 4-5 block ring."""
    sk, P = L.sk, L.P; na, act, rec = OLD["s3"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT)
    T = na; tl = sk.tail
    # the tail laid out to trail: found once, in the coil's own turning frame
    pol = lambda r, a, y=0.3: (r * math.sin(math.radians(a)), y, r * math.cos(math.radians(a)))
    m = sk.fk(P.coil({}, tight=1.0)); root = blocks(sk.at(m, "tail0")); a0 = math.degrees(math.atan2(root[0], root[2])); r0 = math.hypot(root[0], root[2])
    out = {}; P.coil(out, tight=1.0); P.tail(out, lift=-6, yaw=-20)
    dofs = [(b, a) for b in tl for a in (0, 1)]; last = len(tl) - 1
    out = sk.ik(out, dofs, [("sting", units(pol(4.72, a0 + 57, 0.32)), 1.0), (f"tail{last}", units(pol(3.5, a0 + 35, 0.3)), 0.6)] + [(f"tail{k}", units((0, 0.2, 0)), np.array((0, 0.5, 0))) for k in range(1, last)], iters=40, reg=0.005)
    out = {b: out[b] for b in tl}; L.s3_az = a0 + 57
    up = {}; P.tail(up, lift=22, yaw=10, grow=1.25)                                    # raised to rattle
    curl = {}; P.tail(curl, lift=3, yaw=7, grow=1.15)                                  # the whip's end, run on past

    def wind(more=0.0):
        p = L.body(chest=(-0.35, 6.75, 0.25), neck=(-0.5, 8.3, 0.5), twist=-30 - 6 * more, lean=-6, look=(0.3, 1.2, 6.0), jaw=10, hint=4)
        P.arm(p, "right", wrist=(-0.6, -1.5, 2.3), elbow=(1.2, -1.2, 0.9)); P.arm(p, "left", wrist=(2.0, -0.7, -1.2), elbow=(1.9, -0.9, -0.9)); P.hands(p, curl=12)
        P.arms(p, wrist=(0.6, -1.5, 1.5), elbow=(1.6, -1.1, 0.1), low=True); P.hands(p, curl=18, low=True)
        L.fan(p, lift=4, fold=8, fwd=-6); P.sc(p, 1, x=-12); P.sc(p, 3, x=-14); P.coil(p, tight=1.3 + 0.3 * more)
        p.update({b: v for b, v in up.items()}); return p

    def swing(u):
        """u 0: mid-sweep, 1: the stop, 2: settling."""
        tw = (16, 34, 12)[u]
        p = L.body(chest=((0.15, 6.2, 0.6), (0.4, 6.35, 0.45), (0.15, 6.5, 0.35))[u], neck=((0.25, 7.7, 1.1), (0.55, 7.9, 0.8), (0.2, 8.1, 0.65))[u], twist=tw, lean=(4, 9, 3)[u], look=(-0.2, 1.2, 6.0), jaw=(26, 14, 6)[u], hint=10)
        P.arm(p, "left", wrist=((0.4, -1.8, 2.3), (-0.4, -1.6, 2.5), (0.5, -2.6, 1.3))[u], elbow=(1.4, -1.3, 0.6)); P.arm(p, "right", wrist=((2.3, -1.6, 0.2), (2.4, -0.9, -1.1), (1.4, -2.6, 0.4))[u], elbow=(1.9, -1.0, -0.6))
        P.hands(p, curl=(-10, 4, 0)[u]); P.arms(p, wrist=((1.0, -2.2, 1.4), (0.7, -2.0, 1.5), (0.3, -3.1, 1.4))[u], elbow=(1.5, -1.2, 0.3), low=True)
        L.fan(p, lift=(-4, 2, 0)[u], fold=(-6, 2, 0)[u]); P.sc(p, 0, x=(10, -6, 0)[u]); P.sc(p, 2, x=(14, -8, 0)[u]); P.sc(p, 1, x=(-12, 8, 0)[u]); P.sc(p, 3, x=(-14, 10, 0)[u])
        P.coil(p, tight=(1.0, 0.4, 0.1)[u]); p.update({b: np.array(v) for b, v in (out if u == 0 else curl if u == 1 else {}).items()}); return p

    mv.key(0, {}); mv.key(10, wind(), "out"); mv.key(T, wind(1.0), "lin")
    s0 = swing(0); mv.key(T + 2.0, cp(s0), "lin"); mv.key(T + 8.4, cp(s0), "lin"); mv.key(T + 11.5, swing(1), "out"); mv.key(T + 15, swing(2), "io")
    mv.key(T + act + rec - 1, {}, "io"); mv.key(T + act + rec, {}, "lin")
    for b in tl: mv.lag[b] = 0.0
    # the turn itself: wound back a little to its right, then once round to its left, running on past and back
    TH = [(0, 0, "io"), (10, 34, "out"), (T, 40, "lin"), (T + 2.0, 22, "in"), (T + 8, -360, "lin"), (T + 10, -377, "out"), (T + 14, -360, "io")]

    def theta(t):
        if t <= 0: return 0.0
        for i in range(1, len(TH)):
            if t <= TH[i][0]: return TH[i - 1][1] + (TH[i][1] - TH[i - 1][1]) * ease((t - TH[i - 1][0]) / (TH[i][0] - TH[i - 1][0]), TH[i][2])
        return TH[-1][1]
    c0 = sk.coil[0]

    def turn(t):
        th = theta(t); rot, pos = _euler_y(sk, c0, th); o = {c0: rot, "pos": {c0: pos}}
        rat = bump(t, 6, 9, T - 0.5, T + 0.8) * 9 * math.sin(t * 2.6)                                   # the rattle
        o[tl[-1]] = (rat * 0.6, rat, 0); o[tl[-2]] = (0, -rat * 0.4, 0)
        e = bump(t, T + 1, T + 3, T + 7.5, T + 10.5)                                                 # the column leans away from the tail as it goes round
        az = math.radians(L.s3_az + th); n = len(sk.spine)
        for b in sk.spine: o[b] = (-math.cos(az) * 9 * e / n, 0, math.sin(az) * 9 * e / n)
        return o
    mv.layer(turn); mv.wrap(T + 14, c0, (0, 360, 0)); mv.theta = theta
    return mv


S4_HANDS = (1.6, 0.9, 2.5)            # where the upper hands brace in the scythe rain (x mirrored)


def crouch(L, u=0.0, tw=0.0, arms=True):
    """The scythe rain's stance: hunched far forward on braced upper arms, the back uppermost. u sinks it a little further."""
    P = L.P
    p = L.body(chest=(0, 4.58 - 0.12 * u, 2.58), neck=(0, 4.08 - 0.2 * u, 4.14), twist=tw, look=(0, 1.0, 9.0), jaw=8, hint=40)
    if arms:
        for side, s in SIDES: P.plant(p, side, (S4_HANDS[0] * s, S4_HANDS[2]), yaw=12 * s, elbow=(2.6 * s, 2.4, 2.2), curl=12)
    P.arms(p, wrist=(0.15, -0.7, 1.0), elbow=(0.9, -1.5, 0.5), low=True); P.hands(p, curl=35, low=True)                     # the lower arms folded out of the blades' way
    P.coil(p, tight=0.8)
    return p


def s4_pose(L, p, i, u):
    """Scythe i over the crouch p - u 0: folded up to strike, 1: planted. World targets."""
    x, _, z = S4_SPOTS[i]; s = 1 if x > 0 else -1; P = L.P
    if u == 0:
        if i < 2: P.scy(p, i, tip=(x * 1.5, 7.1, z - 0.9), heel=(x * 1.2, 8.3, z - 3.2), knee=(x * 0.7, 7.2, z - 3.4), space="w")
        else: P.scy(p, i, tip=(x + 1.2 * s, 5.6, z - 0.4), heel=(x + 0.3 * s, 7.3, z - 1.6), knee=(x * 0.55, 6.6, z - 1.3), space="w")
    else:
        if i < 2: P.scy(p, i, tip=(x, -0.3, z), heel=(x * 0.85, 2.65, z - 1.15), space="w")
        else: P.scy(p, i, tip=(x, -0.3, z), heel=(x - 0.95 * s, 2.5, z - 0.5), space="w")
    return p


def m_s4(L):
    """S4 scythe rain: hunched on its hands, the four scythes folded up one after another, then driven into the ground ten ticks apart; they stay there."""
    sk, P = L.sk, L.P; na, act, rec = OLD["s4"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT)
    hits = [na + h for h in A_S4]; end = na + act + rec; free = na + act + rec - 9           # the blades are wrenched out over the last ticks

    ref = crouch(L); sol = {}                                                         # each scythe's two poses, solved once over the plain crouch
    for i in range(4):
        f = s4_pose(L, cp(ref), i, 0); g = s4_pose(L, cp(f), i, 1); bs = (f"scythe{i}", f"scythe{i}b", f"scythe{i}c")
        sol[i] = ({b_: f[b_] for b_ in bs}, {b_: g[b_] for b_ in bs})

    def pose(t_fold, t_plant, u=0.0, arms=True, tw=0.0):
        """The crouch with each scythe folded (if i < t_fold) or planted (if i < t_plant)."""
        p = crouch(L, u, tw, arms)
        for i in range(4):
            if i < t_plant: p.update(cp(sol[i][1]))
            elif i < t_fold: p.update(cp(sol[i][0]))
            else: P.sc(p, i, z=6, b=-6, c=-10)
        return p
    mv.key(0, {})
    half = L.body(chest=(0, 5.6, 1.5), neck=(0, 6.2, 3.0), look=(0, 1.2, 8.0), jaw=14, hint=30)
    P.arms(half, wrist=(1.3, -2.7, 1.3), elbow=(1.9, -1.2, -0.2)); P.arms(half, wrist=(0.3, -1.0, 1.2), elbow=(1.0, -1.5, 0.4), low=True); half.update(cp(sol[0][0])); L.fan(half, lift=6, only=(1, 2, 3))
    mv.key(4, half, "io")
    for k in range(1, 4): mv.key(4 + 3 * k, pose(k + 1, 0, arms=True), "io")                # 7, 10, 13: one more folded each time
    mv.key(na, pose(4, 0, u=-0.5), "lin")
    for i, T in enumerate(hits):
        if i: mv.key(T, pose(4, i, u=-0.4, tw=-3 * (1 if S4_SPOTS[i][0] > 0 else -1)), "io")
        mv.key(T + 2, pose(4, i + 1, u=1.0, tw=5 * (1 if S4_SPOTS[i][0] > 0 else -1)), "lin"); mv.key(T + 5, pose(4, i + 1, u=0.3), "out")
        dofs = P.SC_DOF(i); x, _, z = S4_SPOTS[i]
        mv.pin(T + 2, free, dofs, [(f"stip{i}", units((x, -0.3, z)), 1.0), (f"sc{i}", sk.at(sk.fk(mv.keys[-2][1]), f"sc{i}"), 0.12)], release=7, stiff=P.SC_STIFF(i), reg=0.02)
    mv.key(free - 4, pose(4, 4, u=0.5), "io"); mv.key(free, pose(4, 4, u=1.2), "io")       # a heave down before the wrench
    mv.key(end - 1, {}, "io"); mv.key(end, {}, "lin")
    for side, s in SIDES: hand_pin(L, mv, 8, free, side, (S4_HANDS[0] * s, S4_HANDS[2]), 12 * s, 12, release=4)
    for i in range(4):
        for b, lag in ((f"scythe{i}b", 0.0), (f"scythe{i}c", 0.0)): mv.lag[b] = lag
    jolt = impulses([T + 2 for T in hits], decay=0.45, freq=1.3)
    mv.layer(lambda t: {"head": (jolt(t) * 4, 0, 0), "neck": (jolt(t) * 2, 0, 0), sk.spine[-1]: (jolt(t - 0.5) * 1.5, 0, 0), sk.tail[-1]: (jolt(t - 1) * 6, 0, 0), sk.tail[-2]: (jolt(t - 1) * 4, 0, 0)})
    return mv


def flat(L, head, chest_y=1.75, side=0.0, roll=0.0, jaw=6.0, hint=60.0):
    """Stretched out along the ground ahead: the skull's root at `head` (blocks), the chest low behind it."""
    sk, P = L.sk, L.P; hx, hy, hz = head
    p = L.body(chest=(side * 0.4, chest_y, hz - 3.3), neck=(side * 0.8, max(1.3, hy + 0.5), hz - 1.2 - 0.5), twist=0, lean=side * 14, hint=hint, lo=1.6, hi=0.6, roll=roll)
    q = sk.ik(p, [("neck", 0), ("neck", 1), ("head", 0), ("head", 1), ("chest", 0), (sk.spine[-1], 0), (sk.spine[-2], 0)],
              [("skull", units(head), 1.0), ("snout", units((hx * 1.25, max(0.3, hy - 0.45), hz + 2.3)), 0.6)], iters=30, reg=0.02)
    for b in ("neck", "head", "chest", sk.spine[-1], sk.spine[-2]): p[b] = q[b]
    P.add(p, "head", z=-roll * 0.6); P.add(p, "jaw", jaw)
    return p


def m_s5(L):
    """S5 lunging bite: the column folded back into an S, jaws wide; thrown out flat and low (the server carries it 12 blocks), the head left on the ground."""
    sk, P = L.sk, L.P; na, act, rec = OLD["s5"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na

    def fold(more=0.0):
        p = L.body(chest=(0, 6.2 - 0.1 * more, -1.0 - 0.3 * more), neck=(0, 7.75 - 0.1 * more, -1.5 - 0.3 * more), hint=-30, lo=-2.0, hi=3.0)
        P.wave(p, 5, 0.4, 1.0, axis=2); P.look(p, (0, 1.4, 8.0)); P.add(p, "jaw", 40 + 6 * more); P.add(p, "head", -8)
        P.arms(p, wrist=(1.6, -1.1, -1.5), elbow=(2.2, -0.6, -1.6)); P.hands(p, curl=-18)
        P.arms(p, wrist=(1.3, -1.7, 0.2), elbow=(1.6, -0.9, -0.8), low=True); P.hands(p, curl=-12, low=True)
        L.fan(p, lift=-10, fold=24, fwd=-22); P.both(p, "Hood", y=16, z=-8); P.coil(p, tight=1.8 + 0.4 * more); P.tail(p, lift=8, yaw=6)
        return p

    def dart(u):
        """u 0: launched, jaws wide at a man's height; 1: at full stretch, the jaws shut; 2: the head come down; 3: lying; 4: gathering itself."""
        p = flat(L, ((0, 2.0, 5.4), (0, 1.55, 6.7), (0, 0.75, 6.6), (0.25, 0.7, 6.35), (0.1, 1.5, 5.6))[u], chest_y=(3.2, 2.3, 1.75, 1.7, 2.4)[u], jaw=(46, 2, 4, 12, 6)[u], roll=(0, 0, 6, 14, 6)[u], side=(0, 0, 0.3, 0.6, 0.3)[u])
        if u < 2:                                                                      # arms swept back along the body
            P.arms(p, wrist=((1.2, -2.6, -2.2), (1.0, -2.2, -2.9))[u], elbow=(1.9, -1.2, -1.3)); P.hands(p, curl=(-10, 20)[u])
            P.arms(p, wrist=((0.8, -1.3, -1.6), (0.7, -0.9, -2.2))[u], elbow=(1.5, -0.4, -0.9), low=True)
        else:                                                                          # thrown down beside the head
            for side, s in SIDES:
                P.plant(p, side, (2.7 * s + 0.2, (4.9, 4.7, 4.3)[u - 2] - 0.5 * s), yaw=18 * s, elbow=(3.3 * s, 1.7, 3.0), curl=(0, 8, 14)[u - 2])
                P.plant(p, side, (1.5 * s, (2.9, 2.8, 2.7)[u - 2]), yaw=30 * s, elbow=(2.3 * s, 1.3, 1.6), low=True, curl=6)
        L.fan(p, lift=(-14, -18, 8, -6, -4)[u], fold=(26, 30, -12, 4, 6)[u], fwd=(-26, -30, 20, 10, 6)[u]); P.both(p, "Hood", y=(-10, -14, 6, 0, 0)[u])
        P.coil(p, tight=(-1.4, -2.2, -1.8, -1.2, -0.5)[u], amp=(0, 1.5, 1, 0, 0)[u]); P.tail(p, lift=(-4, -8, 6, 0, 0)[u], yaw=(-8, -14, -6, -3, 0)[u])
        return p

    mv.key(0, {}); mv.key(10, fold(), "out"); mv.key(T, fold(1.0), "lin")
    mv.key(T + 2.5, dart(0), "in"); mv.key(T + 5.5, dart(1), "out"); mv.key(T + 9.5, dart(2), "in"); mv.key(T + 13, dart(3), "out")
    mv.key(T + act + 19, dart(3), "lin"); mv.key(T + act + 24, dart(4), "io"); mv.key(T + act + rec - 1, {}, "io"); mv.key(T + act + rec, {}, "lin")
    thud = impulses([T + 9.5], decay=0.5, freq=1.4)
    mv.layer(lambda t: {sk.tail[-1]: (thud(t) * 8, 0, 0), sk.tail[-2]: (thud(t) * 5, 0, 0), "rightHorn": (0, 0, 0)})
    mv.rest_tick = T + 16
    return mv


S6_GRIP = [0.0, 1.1, 3.9]             # where the lower hands close (blocks): the grab's centre
S6_HELD = [0.0, 4.3, 3.3]             # ... and where they hold what they caught, through s6_hold


def s6_pose(L, u):
    """u 0: lower arms wide, 1: closed on the spot, 2: overbalanced after a miss, 3: the catch lifted before the face."""
    P = L.P
    chest, neck = (((0, 5.75, 1.25), (0, 6.75, 2.55)), ((0, 4.5, 2.05), (0, 5.0, 3.6)), ((0, 4.25, 2.1), (0, 4.5, 3.65)), ((0, 6.45, 0.25), (0, 8.0, 0.75)))[u]
    p = L.body(chest=chest, neck=neck, look=((0, 1.2, 5.5), (0, 0.9, 4.6), (0, 0.3, 6.0), (0, S6_HELD[1] + 0.9, S6_HELD[2] + 0.3))[u], jaw=(20, 30, 10, 34)[u], hint=(20, 40, 40, 0)[u])
    if u == 0: P.arms(p, wrist=(2.6, -1.7, 1.9), elbow=(1.9, -0.9, 0.2), low=True); P.hands(p, curl=-26, spread=-14, low=True)
    elif u == 3:
        for side, s in SIDES: P.arm(p, side, wrist=(0.45 * s, S6_HELD[1], S6_HELD[2] - 0.15), elbow=(2.0 * s, S6_HELD[1] - 0.5, 1.9), low=True, space="w")
        P.hands(p, curl=34, low=True)
    else:
        g = S6_GRIP if u == 1 else (0, 0.75, 4.1)
        for side, s in SIDES: P.arm(p, side, wrist=(0.42 * s, g[1], g[2] - 0.15), elbow=(1.9 * s, g[1] + 1.9, g[2] - 1.7), low=True, space="w")
        P.hands(p, curl=(34 if u == 1 else 16), low=True)
    P.arms(p, wrist=((2.4, 0.4, -1.3), (2.2, -1.6, -0.9), (1.4, -2.7, 0.6), (2.5, -0.3, -0.4))[u], elbow=((2.3, -0.5, -1.2), (2.0, -0.8, -1.3), (1.8, -1.3, -0.3), (2.2, -0.9, -0.9))[u]); P.hands(p, curl=(-16, 10, 6, -10)[u])
    L.fan(p, lift=(10, -8, -12, 6)[u], fold=(10, -6, -4, 0)[u], fwd=(-10, 14, 12, -4)[u], spread=(6, 0, 0, 8)[u]); P.both(p, "Hood", y=(12, -4, 0, 12)[u])
    P.coil(p, tight=(1.0, -0.8, -0.5, 0.6)[u]); P.tail(p, lift=(4, -2, 0, 3)[u])
    return p


def m_s6(L):
    """S6 grab: the lower arms flung wide, then clapped shut low in front; after a miss they hang there."""
    na, act, rec = OLD["s6"]; mv = Move(L.sk, na, act + rec); mv.lag.update(SOFT); T = na
    w = s6_pose(L, 0); w2 = cp(w); L.P.both(w2, "Arm2", z=4); L.fan(w2, lift=3)
    mv.key(0, {}); mv.key(11, w, "out"); mv.key(T, w2, "lin")
    mv.key(T + 3.2, s6_pose(L, 1), "in"); mv.key(T + 7, s6_pose(L, 2), "out"); mv.key(T + act + 14, s6_pose(L, 2), "lin")
    mv.key(T + act + rec - 1, {}, "io"); mv.key(T + act + rec, {}, "lin")
    return mv


def m_s6_hold(L):
    """What follows a catch (from the closed hands of s6_b's fourth tick): lifted before the face, shaken, thrown at tick 22. The last frame is held."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["s6_hold"]); mv.hold_end = True; mv.lag.update(SOFT)
    held = s6_pose(L, 3)
    back = cp(held); P.arms(back, wrist=(0.35, -1.5, 0.9), elbow=(1.5, -1.3, -0.4), low=True); P.add(back, "chest", -8); P.add(back, "neck", -6)
    thrown = L.body(chest=(0, 5.9, 1.2), neck=(0, 7.0, 2.4), look=(0, 3.0, 9.0), jaw=40, hint=20)
    P.arms(thrown, wrist=(0.9, -0.9, 3.6), elbow=(1.3, -0.9, 1.7), low=True); P.hands(thrown, curl=-28, spread=-10, low=True)
    P.arms(thrown, wrist=(2.3, -1.3, -1.2), elbow=(2.0, -0.7, -1.3)); L.fan(thrown, lift=-6, fwd=16, fold=-8)
    mv.key(0, s6_pose(L, 1)); mv.key(7, held, "io"); mv.key(16, cp(held), "lin"); mv.key(19.5, back, "io"); mv.key(22, thrown, "in"); mv.key(24, cp(thrown), "out")
    sh = lambda t: bump(t, 7, 9, 15, 18)
    mv.layer(lambda t: {"chest": (0, math.sin(t * 2.1) * 5 * sh(t), 0), "head": (math.sin(t * 2.1 + 1) * 4 * sh(t), 0, math.sin(t * 2.1) * 5 * sh(t)), "jaw": (math.sin(t * 2.1) * 5 * sh(t), 0, 0)})
    return mv


def m_s6_throw(L):
    """(an extra) from s6_hold's last frame back to rest."""
    mv = Move(L.sk, 14); mv.lag.update(SOFT); mv.key(0, m_s6_hold(L).keys[-1][1]); mv.key(13, {}, "io"); mv.key(14, {}, "lin"); return mv


S7_FAN = (-30.0, 30.0)                # the breath's heading (degrees to its right of forward) at the start and end of the active part; it turns evenly


def m_s7(L):
    """S7 breath: neck reared back and the throat swollen; then the head, low and jaws wide, sweeps from its left to its right."""
    sk, P = L.sk, L.P; na, act, rec = OLD["s7"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na

    def rear(more=0.0):
        p = L.body(chest=(-0.25, 6.95, -0.6 - 0.2 * more), neck=(-0.4, 8.45, -1.2 - 0.3 * more), twist=-16, lean=-4, hint=-20)
        P.add(p, "neck", -24 - 6 * more, -8); P.add(p, "head", -6 + 14 * more, -8); P.add(p, "jaw", 4 + 8 * more)
        P.arms(p, wrist=(1.9, -2.2, -0.6), elbow=(2.1, -0.9, -1.1)); P.hands(p, curl=24)
        P.arms(p, wrist=(1.0, -2.2, 1.0), elbow=(1.6, -1.0, -0.3), low=True); P.hands(p, curl=20, low=True)
        L.fan(p, lift=8, fold=6, fwd=-10, spread=4); P.both(p, "Hood", y=20 + 6 * more, z=-10); P.coil(p, tight=1.0); P.tail(p, lift=5)
        k = 1 + 0.25 * more; p["scale"] = {"throat": (1.35 * k, 1.1, 1.8 * k), "chest": (1.03, 1.0, 1.06)}
        return p

    def spew(yaw, u=1.0):
        a = math.radians(yaw); sx, cz = math.sin(a), math.cos(a)
        p = L.body(chest=(0.9 * sx, 5.6, 0.7 + 0.7 * cz), neck=(1.7 * sx, 6.45, 0.6 + 1.8 * cz), twist=yaw * 0.55, lean=yaw * 0.2, hint=24)
        P.look(p, (9 * sx, 0.3, 9 * cz)); P.add(p, "jaw", 44 * u + 4); P.add(p, "head", z=-yaw * 0.25)
        P.arm(p, "right", wrist=(2.0 + 0.4 * sx, -1.9, 0.2 - 0.6 * sx), elbow=(2.2, -0.8, -0.9)); P.arm(p, "left", wrist=(2.0 - 0.4 * sx, -1.9, 0.2 + 0.6 * sx), elbow=(2.2, -0.8, -0.9)); P.hands(p, curl=-14)
        P.arms(p, wrist=(1.5, -2.3, 0.9), elbow=(1.7, -1.0, -0.2), low=True); P.hands(p, curl=-10, low=True)
        L.fan(p, lift=-4, fold=-4, fwd=6, spread=5); P.sc(p, 0, x=10 * sx); P.sc(p, 2, x=14 * sx); P.sc(p, 1, x=-10 * sx); P.sc(p, 3, x=-14 * sx)
        P.both(p, "Hood", y=26, z=-12); P.coil(p, tight=-0.4, amp=1.0, phase=yaw * 0.05); P.tail(p, lift=2, yaw=-yaw * 0.25)
        p["scale"] = {"throat": (1.25, 1.05, 1.5), "chest": (1.0, 1.0, 1.0)}
        return p

    mv.key(0, {}); mv.key(13, rear(), "out"); mv.key(T - 2, rear(1.0), "lin"); mv.key(T, spew(S7_FAN[0], 1.0), "in")
    n = 6
    for k in range(1, n + 1): mv.key(T + act * k / n, spew(S7_FAN[0] + (S7_FAN[1] - S7_FAN[0]) * k / n), "lin")
    droop = L.body(chest=(0.5, 5.9, 0.9), neck=(0.8, 7.0, 1.9), twist=14, lean=4, look=(2.5, 0.5, 7.0), jaw=14, hint=20)
    P.arms(droop, wrist=(1.2, -2.9, 0.6), elbow=(1.6, -1.4, -0.2)); P.arms(droop, wrist=(0.4, -3.2, 1.1), elbow=(1.2, -1.5, 0.5), low=True); L.fan(droop, lift=-8, fwd=6)
    droop["scale"] = {"throat": (0.95, 1.0, 0.9)}
    mv.key(T + act + 7, droop, "out"); mv.key(T + act + rec - 1, {}, "io"); mv.key(T + act + rec, {}, "lin")
    mv.lag["head"] = 0.0; mv.lag["jaw"] = 0.0
    puls = lambda t: bump(t, T - 1, T + 1, T + act - 1, T + act + 3)
    mv.layer(lambda t: {"scale": {"throat": (1 + 0.06 * math.sin(t * 2.4) * puls(t), 1, 1 + 0.12 * math.sin(t * 2.4) * puls(t))}, "jaw": (math.sin(t * 2.4) * 2.5 * puls(t), 0, 0),
                        "tongue": (0, math.sin(t * 3.1) * 6 * puls(t), 0)})
    return mv


def m_s8(L):
    """S8 the thousand scythes: gathers, rears to its full height with every blade spread and holds; three casts of the blades; then the slam."""
    sk, P = L.sk, L.P; na, act, rec = OLD["s8"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na

    def tall(u, cast=0.0, lead=0):
        """Upright. u 0..1: how far the fan has opened; cast 1: the blades thrown forward (lead +1 / -1: its right / left pair further)."""
        p = L.body(chest=(0, 7.35 - 0.5 * cast, -0.3 + 0.9 * cast), neck=(0, 8.95 - 0.55 * cast, -0.55 + 1.6 * cast), twist=-10 * lead * cast, look=(0, 2.0 + 3 * (1 - cast), 8.0), jaw=22 + 22 * cast * 0 + 14 * u, hint=-14 + 30 * cast, lo=1.5, hi=0.5)
        P.arms(p, wrist=(2.9 - 0.6 * cast, 0.9 - 1.6 * cast, -0.9 + 1.6 * cast), elbow=(2.3, -0.3, -1.0)); P.hands(p, curl=-22 + 20 * cast, spread=-10)
        P.arms(p, wrist=(0.1, -0.9, 1.0), elbow=(1.1, -1.5, 0.2), low=True); P.hands(p, curl=30, low=True)                 # the lower arms crossed on the breast, clear of the blades
        for i in range(4):
            s = 1 if i % 2 == 0 else -1; k = 1.0 + 0.35 * (lead * s) if lead else 1.0; c = cast * k
            if i < 2: P.sc(p, i, x=-6 * u + 46 * c, z=(22 * u) * (1 - c) - 10 * c, b=14 * u * (1 - c) + 26 * c, c=20 * u * (1 - c) + 34 * c)
            else: P.sc(p, i, x=-10 * u + 58 * c, z=(-8 * u) * (1 - c) + 14 * c, b=16 * u * (1 - c) + 22 * c, c=22 * u * (1 - c) + 30 * c)
        P.both(p, "Hood", y=24 * u, z=-12 * u); P.coil(p, tight=0.6 - 1.4 * cast, lift=0); P.tail(p, lift=10 * u - 6 * cast, yaw=4)
        return p
    gather = L.body(chest=(0, 5.5, 1.3), neck=(0, 6.3, 2.75), look=(0, 0.8, 6.0), jaw=4, hint=30)
    P.arms(gather, wrist=(-0.6, -1.6, 1.6), elbow=(1.4, -1.5, 0.5)); P.hands(gather, curl=36); P.arms(gather, wrist=(-0.2, -1.3, 1.1), elbow=(1.0, -1.6, 0.4), low=True); P.hands(gather, curl=30, low=True)
    L.fan(gather, lift=-16, fold=34, fwd=6); P.both(gather, "Hood", y=-8); P.coil(gather, tight=2.4); P.tail(gather, lift=-2, yaw=8)
    mv.key(0, {}); mv.key(13, gather, "io"); mv.key(16, cp(gather), "lin")
    mv.key(27, tall(0.35), "out"); mv.key(36, tall(1.0), "back"); mv.key(T, tall(1.08), "lin")
    for k, h in enumerate(S8_HITS):
        t0 = T + h; lead = (1, -1, 0)[k]
        if k: mv.key(t0 - 5, tall(1.0), "io"); mv.key(t0, tall(1.1), "lin")
        mv.key(t0 + 3, tall(1.0, 1.0, lead), "in"); mv.key(t0 + 7, tall(1.0, 0.8, lead), "out")
    ts = T + S8_SLAM - 3                                                                # the arms are overhead by here; the blow lands 3 ticks on
    up = tall(0.7, 0.15); P.arms(up, wrist=(-1.5, 3.05, -0.5), elbow=(0.9, 2.0, -0.1)); P.hands(up, curl=42, spread=10); P.both(up, "HandArm", z=-18)
    slam(L, mv, ts - 5, ts, rec + (act - S8_SLAM), lift=up, hold=rec + (act - S8_SLAM) - 15)
    sh = lambda t: bump(t, 30, 36, T - 1, T + 2) * 1.0
    q = lambda t: math.sin(t * 2.7)
    def tremble(t):
        e = sh(t); o = {"chest": (0, q(t) * 1.2 * e, 0), "head": (q(t + 1) * 1.5 * e, 0, 0), "jaw": (q(t) * 3 * e, 0, 0)}
        for i in range(4): o[f"scythe{i}c"] = (0, 0, math.sin(t * 2.9 + i * 1.7) * 3.5 * e)
        return o
    mv.layer(tremble)
    return mv


# ---------------------------------------------------------------------------------------------------------------------
# States
# ---------------------------------------------------------------------------------------------------------------------
def m_enter(L):
    """Entrance: a tight low coil, the head laid on it; the column rises swaying, the arms open, the scythes unfold last."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["enter"]); mv.lag.update(SOFT)

    def low(u):
        """u 0: asleep on its coil, 1: head lifted, 2: half risen, 3: up, arms still folded."""
        p = L.body(chest=((0, 3.55, 0.7), (0, 3.9, 0.5), (0.3, 5.5, 0.2), (0, 6.6, 0.15))[u], neck=((0, 3.2, 2.25), (0, 4.4, 1.95), (0.4, 7.05, 0.75), (0, 8.2, 0.3))[u],
                   lean=(0, 0, 8, -3)[u], twist=(0, 10, -14, 4)[u], hint=(-10, -10, -6, 0)[u], lo=(3.0, 3.0, 1.5, 1)[u], hi=(-2.0, -2.0, 0, 1)[u])
        P.look(p, ((0, 1.6, 6.0), (1.5, 3.0, 8.0), (-1.0, 3.0, 8.0), (0, 3.5, 9.0))[u]); P.add(p, "jaw", (0, 4, 10, 6)[u])
        f = (1.0, 1.0, 0.85, 0.5)[u]
        P.arms(p, wrist=(-0.9 * f + 0.8 * (1 - f), -1.3 * f - 3.1 * (1 - f), 1.5 * f + 0.8 * (1 - f)), elbow=(1.4, -1.5, 0.4)); P.hands(p, curl=40 * f)
        P.arms(p, wrist=(-0.3 * f + 0.1 * (1 - f), -1.2 * f - 3.3 * (1 - f), 1.1 * f + 1.3 * (1 - f)), elbow=(1.0, -1.6, 0.5), low=True); P.hands(p, curl=36 * f, low=True)
        L.fan(p, lift=-22, fold=40, fwd=4); P.both(p, "Hood", y=-10); P.coil(p, tight=(2.6, 2.4, 1.6, 0.6)[u]); P.tail(p, lift=(-8, -6, 2, 4)[u], yaw=(10, 8, 4, 0)[u])
        return p
    mv.key(0, low(0)); mv.key(8, low(0), "lin"); mv.key(18, low(1), "io"); mv.key(29, low(2), "io"); mv.key(38, low(3), "io")
    opened = {}; L.fan(opened, lift=-22, fold=40, fwd=4); P.coil(opened, tight=0.2)
    over = {}; L.fan(over, lift=6, fold=-10, spread=4); P.both(over, "Hood", y=14); P.add(over, "jaw", 22); P.add(over, "neck", -8); P.add(over, "head", -6)
    mv.key(43, opened, "io"); mv.key(47, over, "out"); mv.key(49, {}, "io"); mv.key(60, {}, "lin")
    for i in range(4):                                                                # the scythes one by one, each joint a little after the one before
        for bb, lag in zip((f"scythe{i}", f"scythe{i}b", f"scythe{i}c"), (0, 1, 2)): mv.lag[bb] = 3 * i + lag
    return mv


COLLAPSE_HEAD = (0.7, 1.0, 5.6)       # where the skull's root lies when it is down (blocks)


def fallen(L, u=1.0):
    """Stance broken: flat on the ground ahead, head rolled on its side, everything limp. u < 1: not all the way down."""
    P = L.P; hx, hy, hz = COLLAPSE_HEAD
    p = flat(L, (hx * u, hy + (1 - u) * 2.2, hz - (1 - u) * 1.2), chest_y=1.75 + (1 - u) * 2.0, side=0.7 * u, roll=15 * u, jaw=9)
    P.add(p, "tongue", -14); P.add(p, "tongue2", -14)
    lift = (1 - u) * 2.0
    P.plant(p, "right", (3.0, 4.2), yaw=24, elbow=(3.4, 1.5 + lift, 2.9), curl=4, h=0.9 + lift); P.plant(p, "left", (-2.9, 1.3 + 1.5 * (1 - u)), yaw=-70, elbow=(-3.3, 1.6 + lift, 2.6), curl=16, h=0.9 + lift)
    P.plant(p, "right", (1.9, 2.6), yaw=40, elbow=(2.3, 1.2 + lift, 1.7), low=True, curl=4, h=0.6 + lift); P.plant(p, "left", (-1.2, 3.1), yaw=-12, elbow=(-2.0, 1.1 + lift, 2.2), low=True, curl=10, h=0.6 + lift)
    L.fan(p, lift=-20, fold=-16, fwd=26); P.sc(p, 0, x=14); P.sc(p, 3, z=-10); P.both(p, "Hood", y=-10); P.coil(p, tight=-1.2); P.tail(p, lift=-8, yaw=-6)
    return p


def m_collapse_a(L):
    """Stance broken: jolted back, then the whole upper body comes down ahead; the head lies on the ground. The last frame is held."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["collapse_a"]); mv.hold_end = True; mv.lag.update(SOFT)
    jolt = L.body(chest=(-0.3, 6.9, -0.7), neck=(-0.5, 8.4, -1.4), twist=-14, lean=-6, hint=-20); P.add(jolt, "neck", -20); P.add(jolt, "head", -16, 0, 10); P.add(jolt, "jaw", 36)
    P.arms(jolt, wrist=(2.7, -0.4, 0.6), elbow=(2.2, -0.8, -0.8)); P.hands(jolt, curl=-24); P.arms(jolt, wrist=(1.9, -1.6, 1.4), elbow=(1.7, -0.9, 0.0), low=True); P.hands(jolt, curl=-20, low=True)
    L.fan(jolt, lift=12, fold=-12, fwd=-16, spread=6); P.both(jolt, "Hood", y=18); P.coil(jolt, tight=-0.8); P.tail(jolt, lift=12)
    sway = L.body(chest=(0.3, 6.2, 0.9), neck=(0.5, 7.4, 2.0), twist=10, lean=6, hint=14); P.add(sway, "head", 26, 0, -14); P.add(sway, "jaw", 18)
    P.arms(sway, wrist=(1.2, -3.0, 0.9), elbow=(1.6, -1.5, 0.0)); P.arms(sway, wrist=(0.5, -3.3, 1.2), elbow=(1.2, -1.6, 0.5), low=True); L.fan(sway, lift=-12, fold=-8, fwd=10)
    mv.key(0, {}); mv.key(4, jolt, "out"); mv.key(10, sway, "io"); mv.key(15.5, fallen(L, 0.55), "in"); mv.key(18, fallen(L, 1.0), "lin")
    dn = fallen(L, 1.0); P.add(dn, "jaw", 3); mv.key(24, dn, "out")
    thud = impulses([18], decay=0.4, freq=1.5)
    def f(t):
        o = {sk.tail[-1]: (thud(t) * 10, 0, 0), sk.tail[-2]: (thud(t) * 6, 0, 0)}
        for i in range(4): o[f"scythe{i}b"] = (0, 0, thud(t - 1) * 4 * (1 if i % 2 == 0 else -1)); o[f"scythe{i}c"] = (0, 0, thud(t - 2) * 6 * (1 if i % 2 == 0 else -1))
        return o
    mv.layer(f)
    return mv


def m_collapse_b(L):
    """Heaves itself back up from the held last frame of collapse_a."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["collapse_b"]); mv.lag.update(SOFT); a = m_collapse_a(L)
    start = a.bake()[-1]; start = {k: v for k, v in start.items() if k not in ("pos", "scale")}
    push = L.body(chest=(0.3, 3.7, 1.9), neck=(0.5, 3.6, 3.5), twist=8, lean=4, look=(0.6, 0.3, 6.5), jaw=14, hint=40); P.add(push, "head", z=-10)
    for side, s in SIDES: P.plant(push, side, (2.2 * s + 0.3, 3.4), yaw=10 * s, elbow=(3.0 * s, 2.6, 3.0), curl=14)
    for side, s in SIDES: P.hang(push, side, dx=0.2, dz=0.3, drop=2.6); L.fan(push, lift=-16, fold=-10, fwd=18); P.coil(push, tight=0.6)
    half = L.body(chest=(0.1, 5.7, 1.2), neck=(0.1, 6.9, 2.3), look=(0, 0.8, 7.0), jaw=20, hint=24)
    P.arms(half, wrist=(1.3, -2.9, 1.0), elbow=(1.7, -1.4, -0.1)); P.arms(half, wrist=(0.3, -3.2, 1.2), elbow=(1.1, -1.5, 0.5), low=True); L.fan(half, lift=-8, fwd=8); P.coil(half, tight=1.0)
    mv.key(0, start); mv.key(8, push, "io"); mv.key(16, half, "io"); mv.key(23, {}, "io"); mv.key(24, {}, "lin")
    mv.lag.update({"head": 1.5, "neck": 1.0})
    return mv


def m_phase(L):
    """The moult at half health: the coil draws tight and the body hunches into itself, shudders harder and harder as it arches back, then flares."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["phase"]); mv.lag.update(SOFT)
    hug = L.body(chest=(0, 5.6, 1.1), neck=(0, 6.2, 2.6), look=(0, 0.5, 4.5), jaw=2, hint=30)
    P.arms(hug, wrist=(-1.1, -1.5, 1.6), elbow=(1.3, -1.6, 0.6)); P.hands(hug, curl=40); P.arms(hug, wrist=(-0.3, -1.2, 1.1), elbow=(1.0, -1.6, 0.4), low=True); P.hands(hug, curl=36, low=True)
    L.fan(hug, lift=-20, fold=38, fwd=8); P.both(hug, "Hood", y=-10); P.coil(hug, tight=3.0); P.tail(hug, lift=-4, yaw=12)
    arch = L.body(chest=(0, 7.1, -0.75), neck=(0, 8.6, -1.5), hint=-24, lo=0.5, hi=1.5); P.add(arch, "neck", -34); P.add(arch, "head", -30); P.add(arch, "jaw", 30)
    P.arms(arch, wrist=(1.6, -2.0, -1.6), elbow=(2.1, -0.8, -1.4)); P.hands(arch, curl=30); P.arms(arch, wrist=(1.1, -2.6, 0.2), elbow=(1.5, -1.2, -0.6), low=True); P.hands(arch, curl=30, low=True)
    L.fan(arch, lift=-6, fold=22, fwd=-18); P.both(arch, "Hood", y=6); P.coil(arch, tight=3.4); P.tail(arch, lift=14, yaw=8)
    flare = L.body(chest=(0, 6.9, 0.35), neck=(0, 8.45, 0.9), look=(0, 2.5, 8.0), jaw=48, hint=0)
    P.arms(flare, wrist=(3.1, -0.1, 0.4), elbow=(2.5, -0.6, -0.8)); P.hands(flare, curl=-28, spread=-12); P.arms(flare, wrist=(2.7, -1.6, 1.5), elbow=(1.9, -0.9, 0.1), low=True); P.hands(flare, curl=-26, spread=-12, low=True)
    L.fan(flare, lift=10, fold=-16, spread=10, fwd=4); P.both(flare, "Hood", y=30, z=-14); P.coil(flare, tight=-2.2); P.tail(flare, lift=10, yaw=-8)
    roar = cp(flare); P.add(roar, "chest", 4); P.add(roar, "jaw", -8); L.fan(roar, lift=-4)
    mv.key(0, {}); mv.key(14, hug, "io"); mv.key(20, cp(hug), "lin"); mv.key(38, arch, "io"); mv.key(42, cp(arch), "lin"); mv.key(45, flare, "in"); mv.key(51, roar, "out"); mv.key(59, {}, "io"); mv.key(60, {}, "lin")
    amp = lambda t: bump(t, 12, 40, 42, 44) * (0.25 + 0.75 * max(0.0, min(1.0, (t - 12) / 28))) + 0.5 * bump(t, 44, 46, 49, 55)
    def shudder(t):
        e = amp(t); o = {}; n = len(sk.spine)
        for i, b in enumerate(sk.spine): o[b] = (math.sin(t * 3.3 + i * 1.3) * 1.6 * e, 0, math.sin(t * 2.9 + i * 0.9) * 2.2 * e)
        o["chest"] = (0, math.sin(t * 3.1) * 3 * e, 0); o["head"] = (math.sin(t * 3.7) * 3 * e, 0, math.sin(t * 3.3) * 4 * e); o["jaw"] = (abs(math.sin(t * 1.9)) * 6 * e, 0, 0)
        for i in range(4): o[f"scythe{i}"] = (0, 0, math.sin(t * 3.5 + i * 2) * 3 * e)
        for i, b in enumerate(sk.coil): o[b] = (0, math.sin(t * 2.8 + i * 0.8) * 0.8 * e, 0)
        return o
    mv.layer(shudder)
    return mv


def m_slither(L):
    """Moving: a 20-tick loop - the coil's lengths ripple round, the column leans into the way it goes and sways a little."""
    sk, P = L.sk, L.P; n = STATE["slither"]; mv = Move(sk, n, loop=True); mv.key(0, {}); w = 2 * math.pi / n
    def f(t):
        o = {}; C = sk.coil; S = sk.spine
        for i, b in enumerate(C): o[b] = (0, math.sin(w * t - i * 0.9) * (1.6 + 1.2 * i / len(C)), 0)
        for k, b in enumerate(sk.tail): o[b] = (math.sin(w * t - k * 0.8 - 1.0) * 3, math.sin(w * t - k * 0.9 - len(C) * 0.9) * (5 + 2 * k), 0)
        for i, b in enumerate(S): o[b] = (12.0 / len(S) + math.sin(2 * w * t - i * 0.5) * 0.5, 0, math.sin(w * t - i * 0.7) * 1.8)
        o["chest"] = (-4 + math.sin(2 * w * t - 3.5) * 1.0, math.sin(w * t - 2.0) * 2.5, 0); o["neck"] = (-5, -math.sin(w * t - 2.0) * 1.5, 0); o["head"] = (-3, -math.sin(w * t - 2.0) * 1.0, math.sin(w * t - 3) * 1.5)
        for side, s in SIDES:
            o[f"{side}Arm"] = (-6 + math.sin(w * t - 3 + s) * 3, 0, 0); o[f"{side}ForeArm"] = (-6 + math.sin(w * t - 4 + s) * 4, 0, 0)
            o[f"{side}Arm2"] = (-5 + math.sin(w * t - 3.5 - s) * 3, 0, 0); o[f"{side}ForeArm2"] = (math.sin(w * t - 4.5 - s) * 5, 0, 0)
        for i in range(4):
            s = 1 if i % 2 == 0 else -1; ph = w * t - 4 - i * 0.6
            o[f"scythe{i}"] = (-8 + math.sin(ph) * 2, 0, s * math.sin(ph) * 3); o[f"scythe{i}b"] = (0, 0, s * math.sin(ph - 0.8) * 4); o[f"scythe{i}c"] = (0, 0, s * math.sin(ph - 1.6) * 5)
        return o
    mv.layer(f)
    return mv


def m_death(L):
    """Death: thrashes, strains up once more as the scythes go slack one by one, topples forward and lies still. The last frame is held."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["death"]); mv.hold_end = True; mv.lag.update(SOFT)

    def thrash(s, back, jaw=40):
        p = L.body(chest=(0.9 * s, 6.5 - 0.3 * back, 0.3 - 1.0 * back), neck=(1.6 * s, 7.9 - 0.2 * back, 0.6 - 1.7 * back), twist=30 * s, lean=14 * s, hint=4 - 20 * back)
        P.add(p, "neck", -14 * back, 10 * s); P.add(p, "head", -20 * back + 8, 14 * s, -16 * s); P.add(p, "jaw", jaw)
        P.arm(p, "right", wrist=(2.6, 0.9 * s, 0.3 - s), elbow=(2.3, -0.4, -0.9)); P.arm(p, "left", wrist=(2.6, -0.9 * s, 0.3 + s), elbow=(2.3, -0.4, -0.9)); P.hands(p, curl=-20)
        P.arm(p, "right", wrist=(1.8, -1.5 + 0.6 * s, 1.3), elbow=(1.7, -0.9, 0), low=True); P.arm(p, "left", wrist=(1.8, -1.5 - 0.6 * s, 1.3), elbow=(1.7, -0.9, 0), low=True); P.hands(p, curl=-16, low=True)
        L.fan(p, lift=6, fold=-10, spread=6); P.sc(p, 0, x=18 * s); P.sc(p, 2, x=22 * s); P.sc(p, 1, x=-18 * s); P.sc(p, 3, x=-22 * s)
        P.both(p, "Hood", y=20); P.coil(p, tight=-1.0 * s, amp=2.5, phase=s); P.tail(p, lift=12 + 6 * s, yaw=-12 * s)
        return p
    strain = L.body(chest=(0, 7.2, -0.5), neck=(0, 8.75, -1.0), hint=-18, lo=1.4, hi=0.6); P.add(strain, "neck", -30); P.add(strain, "head", -24); P.add(strain, "jaw", 46)
    P.arms(strain, wrist=(2.4, 1.3, -0.5), elbow=(2.4, -0.3, -0.9)); P.hands(strain, curl=-26); P.arms(strain, wrist=(1.6, -1.9, 1.2), elbow=(1.7, -1.0, -0.1), low=True); P.hands(strain, curl=-18, low=True)
    L.fan(strain, lift=10, fold=-8, spread=8); P.both(strain, "Hood", y=26); P.coil(strain, tight=1.4); P.tail(strain, lift=16)
    limp = cp(strain); P.add(limp, "neck", 24); P.add(limp, "head", 40, 0, 12); P.add(limp, "jaw", -26)
    for i in range(4): P.sc(limp, i, x=10, z=-54 if i < 2 else -34, b=-22, c=-26)
    P.arms(limp, wrist=(0.9, -3.3, 0.4), elbow=(1.4, -1.6, -0.3)); P.hands(limp, curl=10); P.arms(limp, wrist=(0.3, -3.4, 1.0), elbow=(1.1, -1.6, 0.4), low=True)
    lie = fallen(L, 1.0)
    for i in range(4): P.sc(lie, i, z=-16, b=-10, c=-10)
    P.add(lie, "jaw", 3); P.coil(lie, tight=-1.2); P.tail(lie, lift=-4, yaw=-10)
    still = cp(lie); P.add(still, "jaw", -8); P.tail(still, lift=-4)
    mv.key(0, {})
    for k, (t, s, b) in enumerate(((7, 1, 0.6), (17, -1, 0.2), (26, 1, 0.9), (36, -1, 0.5), (46, 1, 0.1))): mv.key(t, thrash(s, b, 44 - 4 * k), "io")
    mv.key(60, strain, "io"); mv.key(72, cp(strain), "lin"); mv.key(88, limp, "io"); mv.key(101, fallen(L, 0.5), "in"); mv.key(105, lie, "lin"); mv.key(114, cp(lie), "out"); mv.key(134, still, "io"); mv.key(140, cp(still), "lin")
    for i in range(4):                                                                # the scythes go slack one after another
        for bb in (f"scythe{i}", f"scythe{i}b", f"scythe{i}c"): mv.lag[bb] = 0.0
    droop = [62, 67, 72, 77]
    def f(t):
        o = {}; e = bump(t, 56, 62, 80, 90); thud = math.exp(-0.35 * (t - 105)) * math.cos(1.3 * (t - 105)) if t >= 105 else 0.0
        for i in range(4):                                                            # (laid over the keyed strain: each limb drops early by its own clock)
            s = 1 if i % 2 == 0 else -1; d = ease((t - droop[i]) / 9.0, "sag") * bump(t, 60, 62, 84, 88)
            o[f"scythe{i}"] = (6 * d, 0, s * (-44 if i < 2 else -28) * d + s * thud * 4); o[f"scythe{i}b"] = (0, 0, s * (-18 * d + thud * 5)); o[f"scythe{i}c"] = (0, 0, s * (-20 * d + thud * 7))
        tw = bump(t, 108, 112, 122, 132)
        o[sk.tail[-1]] = (thud * 10 + math.sin(t * 1.9) * 6 * tw, math.sin(t * 2.3) * 8 * tw, 0); o[sk.tail[-2]] = (thud * 6, math.sin(t * 2.3 - 1) * 5 * tw, 0)
        o["chest"] = (0, math.sin(t * 2.6) * 2.5 * e, 0); o["head"] = (math.sin(t * 3.0) * 2.5 * e, 0, 0); o["rightFingers"] = (0, 0, math.sin(t * 1.7) * 6 * tw); o["leftFingers2"] = (0, 0, math.sin(t * 2.1) * 6 * tw)
        return o
    mv.layer(f)
    return mv


def m_scythe_break(L):
    """A scythe shattered: flinches back from it with a shriek, and gathers itself. (Generic: the server hides the broken limb.)"""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["scythe_break"]); mv.lag.update(SOFT)
    rec = L.body(chest=(-0.3, 6.85, -0.75), neck=(-0.55, 8.35, -1.5), twist=-18, lean=-7, hint=-22); P.add(rec, "neck", -22, -6); P.add(rec, "head", -20, 0, 12); P.add(rec, "jaw", 44)
    P.arm(rec, "right", wrist=(2.5, 0.3, 0.4), elbow=(2.3, -0.6, -0.9)); P.arm(rec, "left", wrist=(2.0, -1.2, 1.2), elbow=(2.1, -0.8, -0.6)); P.hands(rec, curl=-24)
    P.arms(rec, wrist=(1.8, -1.7, 1.3), elbow=(1.7, -0.9, 0.0), low=True); P.hands(rec, curl=-20, low=True)
    L.fan(rec, lift=14, fold=16, fwd=-18); P.both(rec, "Hood", y=22); P.coil(rec, tight=1.6); P.tail(rec, lift=14, yaw=6)
    sag = L.body(chest=(0.2, 6.2, 0.8), neck=(0.3, 7.5, 1.8), twist=8, lean=3, look=(0.5, 0.8, 6.5), jaw=14, hint=14)
    P.arms(sag, wrist=(1.0, -3.0, 0.9), elbow=(1.5, -1.5, 0.0)); P.arms(sag, wrist=(0.3, -3.3, 1.2), elbow=(1.1, -1.6, 0.5), low=True); L.fan(sag, lift=-8, fwd=8, fold=-4); P.coil(sag, tight=-0.4)
    mv.key(0, {}); mv.key(3, rec, "out4"); mv.key(6, cp(rec), "lin"); mv.key(12, sag, "io"); mv.key(19, {}, "io"); mv.key(20, {}, "lin")
    q = lambda t: bump(t, 2, 3, 6, 9)
    mv.layer(lambda t: {"head": (math.sin(t * 3.4) * 4 * q(t), 0, 0), "jaw": (math.sin(t * 3.4) * 4 * q(t), 0, 0), "chest": (0, math.sin(t * 3.0) * 2 * q(t), 0)})
    return mv


# ---------------------------------------------------------------------------------------------------------------------
# The tail as a limb: the coil's outer lengths unrolled, laid along a curve
# ---------------------------------------------------------------------------------------------------------------------
WHIP_N = 5                            # how many of the coil's last lengths come off the pile with the tail


class Whip:
    def __init__(self, L):
        sk = self.sk = L.sk; self.L = L; self.bones = sk.coil[-WHIP_N:] + sk.tail
        self.lms = sk.coil[-WHIP_N:] + [f"tail{k}" for k in range(len(sk.tail))] + ["sting"]
        P = [sk.at(sk.rest, lm) for lm in self.lms]; self.cum = np.concatenate(([0.0], np.cumsum([np.linalg.norm(P[i + 1] - P[i]) for i in range(len(P) - 1)]))) / U
        self.length = float(self.cum[-1]); self.base = blocks(P[0]); self.dofs = [(b, a) for b in self.bones for a in (0, 1)]
        self.loop = [f"tail{k}" for k in range(1, len(sk.tail))] + ["sting"]                    # the end that winds round a victim

    def lay(self, seed, curve, w_mid=0.5, floor=None, iters=40, keep=None, reg=0.004, flat=False):
        """The unrolled tail laid along a polyline (blocks, from the pile outward; its first point is the joint it leaves by). A curve shorter than
        the tail leaves it lying in bends, so the curves below are drawn about as long as the tail (Whip.length, some 11 blocks). floor: keep the joints at this height. Returns {bone: offsets} for the tail's bones, hinted by `seed`."""
        sk = self.sk; pts = [np.array(self.base)] + [np.array(c, float) for c in curve]; seg = [np.linalg.norm(pts[i + 1] - pts[i]) for i in range(len(pts) - 1)]; tot = sum(seg)
        def on(d):
            for i, l in enumerate(seg):
                if d <= l or i == len(seg) - 1: return pts[i] + (pts[i + 1] - pts[i]) * min(d / l, 1.0)
                d -= l
        goals = []; n = len(self.lms) - (len(keep) if keep else 0)                    # (with joints kept wound, the curve runs to where the loop begins)
        for k, lm in enumerate(self.lms[1:n], 1):
            last = k == n - 1; goals.append((lm, units(on(self.cum[k] / self.cum[n - 1] * tot)), 1.0 if last else w_mid))
            if floor is not None and not last: goals.append((lm, units((0, floor, 0)), np.array((0, 0.6, 0))))
        p = {b: np.array(seed.get(b, (0, 0, 0)), float) for b in self.bones}
        dofs = [d for d in self.dofs if not keep or d[0] not in keep]
        if flat:                                                                       # on the ground the coil's lengths only turn: then they stay on it all the way home
            dofs = [d for d in dofs if d[1] == 1 or d[0] in sk.tail]
            for b in sk.coil[-WHIP_N:]: p[b][0] = 0.0
        q = sk.ik(p, dofs, goals, iters=iters, reg=reg)
        return {b: q[b] for b in self.bones}

    def curl(self, p, deg, lift=0.0):
        """Wind the tail's end into a loop (deg a joint)."""
        t = self.sk.tail; q = {b: np.array(p.get(b, (0, 0, 0)), float) for b in self.bones}
        for b in t[1:]: q[b] = q[b] + (0, deg, 0)
        q[t[0]] = q[t[0]] + (lift, 0, 0); q[t[1]] = q[t[1]] + (-lift, 0, 0)
        return q

    def hold(self, seed, at, floor=None, iters=40):
        """Carry the loop (as wound in `seed`) so its middle is at a point; only the lengths before the loop move."""
        sk = self.sk; p = {b: np.array(seed.get(b, (0, 0, 0)), float) for b in self.bones}; dofs = [d for d in self.dofs if d[0] not in sk.tail[1:]]
        goals = [(self.loop, units(at), 1.0)]
        if floor is not None: goals += [(lm, units((0, floor, 0)), np.array((0, 0.5, 0))) for lm in self.lms[1:-len(self.loop)]]
        q = sk.ik(p, dofs, goals, iters=iters, reg=0.006)
        return {b: q[b] for b in self.bones}


def whip(L):
    if not hasattr(L, "_whip"): L._whip = Whip(L)
    return L._whip


def _rattle(mv, on, amp=9.0):
    t2, t1 = mv.sk.tail[-1], mv.sk.tail[-2]
    mv.layer(lambda t: {t2: (math.sin(t * 2.6) * amp * 0.6 * on(t), math.sin(t * 2.6) * amp * on(t), 0), t1: (0, -math.sin(t * 2.6) * amp * 0.4 * on(t), 0)})


def m_s9(L):
    """S9 tail whip: the coil's outer loop comes off the pile and the tail rears high over its right shoulder; it cracks down along the centre line ahead."""
    sk, P = L.sk, L.P; na, act, rec = OLD["s9"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na; W = whip(L); bx, _, bz = W.base
    out = W.lay({}, [(bx + 2.4, 0.5, bz + 0.2), (4.2, 1.4, -1.0), (4.6, 2.6, -3.6), (3.4, 3.4, -5.6)])
    rear = W.lay(out, [(bx + 1.9, 2.2, bz - 0.2), (3.1, 5.6, -0.4), (2.9, 8.6, -2.2), (1.9, 10.2, -4.4)])
    rear2 = W.lay(rear, [(bx + 1.9, 2.4, bz - 0.4), (3.0, 5.9, -0.9), (2.6, 8.9, -2.9), (1.5, 10.0, -5.2)])
    over = W.lay(rear, [(2.6, 2.6, 2.2), (1.4, 6.6, 3.6), (0.2, 7.2, 6.6), (0.0, 6.0, 7.6)])
    down = W.lay(over, [(3.0, 0.3, 1.9), (2.6, 0.3, 3.6), (0.3, 0.3, 4.4), tuple(S9_LAND)], floor=0.3, flat=True)                # the slack lies in an S by the pile; from 4.4 blocks out it is on the centre line
    drag = W.lay(down, [(bx + 2.0, 0.35, bz + 0.2), (3.0, 0.3, 3.2), (1.8, 0.3, 4.6), (0.8, 0.3, 5.6)], floor=0.3, flat=True)

    def wind(more=0.0):
        p = L.body(chest=(-0.45, 6.6, 0.3), neck=(-0.65, 8.15, 0.55), twist=24 + 6 * more, lean=-7, look=(0.0, 1.3, 7.0), jaw=14, hint=6)
        P.arm(p, "left", wrist=(-0.3, -1.6, 2.4), elbow=(1.3, -1.2, 0.8)); P.arm(p, "right", wrist=(2.1, -0.9, -1.2), elbow=(1.9, -0.9, -0.9)); P.hands(p, curl=12)
        P.arms(p, wrist=(0.6, -1.5, 1.5), elbow=(1.6, -1.1, 0.1), low=True); L.fan(p, lift=6, fold=10, fwd=-8); P.sc(p, 0, z=-14, x=10); P.sc(p, 2, z=-18, x=14)       # the right-hand blades lean out of the tail's way
        return p

    def cast(u):
        p = L.body(chest=((0.1, 6.0, 1.1), (0.3, 5.7, 1.35), (0.15, 6.2, 0.8))[u], neck=((0.1, 7.2, 2.2), (0.4, 6.8, 2.6), (0.2, 7.6, 1.6))[u], twist=(-6, -22, -8)[u], lean=(2, 6, 2)[u], look=(0, 1.0, 9.0), jaw=(30, 22, 8)[u], hint=20)
        P.arm(p, "right", wrist=((1.2, -1.2, 2.4), (0.2, -2.4, 2.2), (0.6, -2.8, 1.2))[u], elbow=(1.5, -1.2, 0.6)); P.arm(p, "left", wrist=((2.2, -1.2, -0.6), (2.3, -0.6, -1.3), (1.3, -2.7, 0.3))[u], elbow=(2.0, -0.9, -0.8)); P.hands(p, curl=(-8, 8, 0)[u])
        P.arms(p, wrist=(0.8, -2.1, 1.5), elbow=(1.5, -1.2, 0.2), low=True); L.fan(p, lift=(-2, -8, -2)[u], fold=(-4, -8, 0)[u], fwd=(6, 14, 4)[u])
        return p
    k = lambda body, tail: {**body, **cp(tail)}
    mv.key(0, {}); mv.key(4, k(wind(), out), "io"); mv.key(9, k(wind(), rear), "out"); mv.key(T, k(wind(1.0), rear2), "lin")
    mv.key(T + 1.5, k(cast(0), over), "in"); mv.key(T + 3, k(cast(1), down), "lin"); mv.key(T + 5, k(cast(1), down), "lin"); mv.key(T + act + 8, k(cast(2), drag), "io")
    mv.key(T + act + rec - 1, {}, "io"); mv.key(T + act + rec, {}, "lin")
    for b in W.bones: mv.lag[b] = 0.0
    _rattle(mv, lambda t: bump(t, 5, 8, T - 0.5, T + 0.5))
    snap = lambda t: math.exp(-0.6 * (t - T - 3)) * math.sin(1.6 * (t - T - 3)) if t > T + 3 else 0.0                         # the point jumps off the ground after the crack
    mv.layer(lambda t: {sk.tail[-1]: (snap(t) * 14, 0, 0), sk.tail[-2]: (snap(t) * 8, 0, 0)})
    return mv


def _snare_out(L, seed=None):
    W = whip(L); bx, _, bz = W.base
    return W.lay(seed or {}, [(3.0, 0.35, 1.9), (2.6, 0.35, 3.6), (0.3, 0.4, 4.4), tuple(S10_REACH)], floor=0.4, flat=True)


def m_s10(L):
    """S10 tail snare: the tail drawn back low beside the coil, its point at the prey, the body leaning away; shot out along the ground; dragged back empty."""
    sk, P = L.sk, L.P; na, act, rec = OLD["s10"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na; W = whip(L); bx, _, bz = W.base
    out = W.lay({}, [(bx + 2.4, 0.4, bz + 0.3), (4.0, 0.5, -0.6), (4.4, 0.6, -3.2), (3.4, 0.8, -4.6)], floor=0.5)
    cock = W.lay(out, [(bx + 2.2, 0.35, bz - 0.2), (3.9, 0.4, -1.6), (3.5, 0.5, -3.9), (2.5, 0.8, -3.2), (2.3, 1.2, -0.6), (2.0, 1.5, 1.3)])
    cock2 = W.lay(cock, [(bx + 2.2, 0.35, bz - 0.3), (4.0, 0.4, -1.9), (3.5, 0.5, -4.3), (2.5, 0.8, -3.7), (2.2, 1.2, -1.1), (1.9, 1.5, 0.9)])
    shot = _snare_out(L, cock)
    drag = W.lay(shot, [(bx + 2.0, 0.35, bz + 0.2), (3.0, 0.3, 3.0), (2.0, 0.3, 4.6), (1.0, 0.35, 5.8)], floor=0.3, flat=True)
    L._s10_shot = shot

    def away(more=0.0):
        p = L.body(chest=(-0.7, 6.65, -0.45 - 0.15 * more), neck=(-1.1, 8.15, -0.75 - 0.2 * more), twist=18, lean=-10 - 2 * more, look=(0.0, 1.2, 7.0), jaw=16 + 6 * more, hint=-10)
        P.arm(p, "left", wrist=(2.3, -0.9, 0.2), elbow=(2.2, -0.8, -0.8)); P.arm(p, "right", wrist=(1.6, -2.2, 0.8), elbow=(1.9, -1.0, -0.4)); P.hands(p, curl=-10)
        P.arms(p, wrist=(1.2, -2.0, 1.2), elbow=(1.6, -1.0, -0.1), low=True); L.fan(p, lift=8, fold=6, fwd=-10, spread=4); P.sc(p, 0, z=-8); P.sc(p, 2, z=-12); P.both(p, "Hood", y=14)
        return p

    def thrust(u):
        p = L.body(chest=((0.3, 6.1, 1.0), (0.15, 6.35, 0.6))[u], neck=((0.45, 7.35, 2.1), (0.2, 7.9, 1.3))[u], twist=(-16, -6)[u], lean=(5, 2)[u], look=(0, 0.8, 9.0), jaw=(28, 10)[u], hint=18)
        P.arm(p, "right", wrist=((0.8, -1.4, 2.5), (0.7, -2.8, 1.1))[u], elbow=(1.5, -1.2, 0.6)); P.arm(p, "left", wrist=((2.3, -1.4, -0.9), (1.2, -2.8, 0.4))[u], elbow=(2.0, -0.9, -0.8))
        P.arms(p, wrist=(0.8, -2.1, 1.5), elbow=(1.5, -1.2, 0.2), low=True); L.fan(p, lift=(-6, -2)[u], fwd=(12, 4)[u], fold=(-6, 0)[u])
        return p
    k = lambda body, tail: {**body, **cp(tail)}
    mv.key(0, {}); mv.key(6, k(away(), out), "io"); mv.key(13, k(away(), cock), "out"); mv.key(T, k(away(1.0), cock2), "lin")
    mv.key(T + 3, k(thrust(0), shot), "lin"); mv.key(T + act + 2, k(thrust(0), shot), "lin"); mv.key(T + act + 12, k(thrust(1), drag), "io")
    mv.key(T + act + rec - 1, {}, "io"); mv.key(T + act + rec, {}, "lin")
    for b in W.bones: mv.lag[b] = 0.0
    _rattle(mv, lambda t: bump(t, 8, 11, T - 0.5, T + 0.5), amp=7.0)
    return mv


def m_s10_hold(L):
    """After a catch (from s10_b's fifth active tick, the tail at full stretch): the tail winds round the victim and drags them in, lifts them before
    its face, squeezes three times, whips them down and away, and comes home."""
    sk, P = L.sk, L.P; mv = Move(sk, A_HOLD); mv.lag.update(SOFT); W = whip(L); bx, _, bz = W.base
    s10 = L.moves.get("s10") or build(L, "s10")
    if not hasattr(s10, "frames"): s10.bake()
    start = {k: np.array(v, float) for k, v in s10.frames[s10.na + 5].items() if k not in ("pos", "scale")}
    shot = {b: start[b] for b in W.bones}
    grab = W.curl(shot, 78, lift=6); grab = W.hold(grab, (0.0, 0.9, 8.3))
    drawn = W.hold(W.lay(grab, [(2.4, 0.3, 1.8), (3.4, 0.3, 3.4), (2.6, 0.35, 4.8), (1.2, 0.6, 4.4), (0.6, 0.9, 3.9)], keep=sk.tail[1:]), (0.0, 0.95, 3.9))
    up = W.hold(W.lay(drawn, [(2.6, 0.4, 2.2), (2.9, 2.4, 3.6), (1.6, 4.6, 4.0), (0.6, S10_BIND[1], S10_BIND[2] + 0.2)], keep=sk.tail[1:]), S10_BIND)
    back = W.hold(up, (0.5, 6.7, 2.4)); fling = W.hold(W.curl(up, -40), (0.0, 2.6, 6.6))
    flat = _snare_out(L, fling)

    def lean(u, sq=0.0):
        """u 0: hauling back as it drags, 1: bent over the catch, jaws open."""
        p = L.body(chest=((-0.3, 6.75, -0.3), (0.0, 6.3 - 0.1 * sq, 0.75 + 0.1 * sq))[u], neck=((-0.45, 8.3, -0.4), (0.0, 7.75 - 0.15 * sq, 1.6 + 0.2 * sq))[u], twist=(10, 0)[u], lean=(-5, 0)[u], hint=(-8, 12)[u])
        P.look(p, (0, 0.9, 5.0) if u == 0 else (S10_BIND[0], S10_BIND[1] + 0.5, S10_BIND[2] + 0.4)); P.add(p, "jaw", (12, 34 + 10 * sq)[u])
        P.arms(p, wrist=((1.9, -2.0, 0.2), (2.5, -0.9, 1.1))[u], elbow=(2.1, -0.9, -0.8)); P.hands(p, curl=(10, -18)[u])
        P.arms(p, wrist=((1.0, -2.2, 1.0), (1.9, -1.6, 1.6))[u], elbow=(1.6, -1.0, -0.1), low=True); P.hands(p, curl=(10, -16)[u], low=True)
        L.fan(p, lift=(4, 8)[u], fold=(8, -4)[u], fwd=(-8, 6)[u], spread=(0, 6)[u]); P.sc(p, 0, z=-10); P.sc(p, 2, z=-14); P.both(p, "Hood", y=(6, 22)[u])
        return p
    flung = L.body(chest=(0.1, 5.9, 1.2), neck=(0.1, 7.0, 2.4), twist=-10, look=(0, 1.5, 9.0), jaw=40, hint=20)
    P.arms(flung, wrist=(2.2, -1.6, 0.6), elbow=(2.0, -0.9, -0.8)); P.arms(flung, wrist=(1.2, -2.2, 1.4), elbow=(1.6, -1.1, 0.0), low=True); L.fan(flung, lift=-8, fwd=14, fold=-6)
    k = lambda body, tail: {**body, **cp(tail)}
    mv.key(0, start); mv.key(5, k(lean(0), grab), "io"); mv.key(14, k(lean(0), drawn), "io"); mv.key(22, k(lean(1), up), "io"); mv.key(50, k(lean(1), up), "lin")
    mv.key(53, k(lean(1, 0.5), back), "io"); mv.key(A_THROW, k(flung, fling), "in"); mv.key(58, k(flung, flat), "out"); mv.key(66, k(lean(0), flat), "io"); mv.key(79, {}, "io"); mv.key(80, {}, "lin")
    for b in W.bones: mv.lag[b] = 0.0
    sq = lambda t: sum(bump(t, T - 1.5, T, T + 1.5, T + 5) for T in A_SQ); tails = sk.tail

    def squeeze(t):
        e = sq(t); o = {b: (0, 9 * e, 0) for b in tails[1:]}; n = len(sk.spine)
        for i, b in enumerate(sk.spine): o[b] = (math.sin(t * 3.2 + i * 1.1) * 1.4 * e, 0, math.sin(t * 2.8 + i) * 1.8 * e)
        o["chest"] = (3 * e, math.sin(t * 3.0) * 2.0 * e, 0); o["neck"] = (4 * e, 0, 0); o["jaw"] = (8 * e, 0, 0); o["head"] = (0, 0, math.sin(t * 3.4) * 3 * e)
        o["scale"] = {"throat": (1 + 0.15 * e, 1, 1 + 0.3 * e)}
        for i, b in enumerate(sk.coil[:-WHIP_N]): o[b] = (0, 0.5 * e, 0)
        return o
    mv.layer(squeeze)
    return mv


def s10_path(R):
    """Where the bound victim is (the middle of the tail's loop) at each tick of s10_hold from 0 to S10_THROW: [[x, y, z], ...], blocks, entity frame."""
    L = lib(R); W = whip(L); c = L.clips["s10_hold"]
    return [_r(blocks(L.sk.at(L.sk.fk(sample(c, t)), W.loop))) for t in range(S10_THROW + 1)]


def m_dodge(L, way):
    """A dodge (the server slides it; this sells it): way "back" rears away, arms and blades flung forward; "left" / "right" whip the column out of the line."""
    sk, P = L.sk, L.P; mv = Move(sk, 12); mv.lag.update(SOFT)
    if way == "back":
        p = L.body(chest=(0, 6.45, -1.5), neck=(0, 7.8, -2.4), look=(0, 1.5, 7.0), jaw=18, hint=-34, lo=1.5, hi=0.5)
        P.arms(p, wrist=(1.2, -0.6, 3.0), elbow=(1.7, -1.0, 1.2)); P.hands(p, curl=-22); P.arms(p, wrist=(0.9, -1.2, 3.2), elbow=(1.4, -1.2, 1.4), low=True); P.hands(p, curl=-18, low=True)
        L.fan(p, lift=-6, fold=-10, fwd=34); P.both(p, "Hood", y=16); P.tail(p, lift=10, yaw=-6)
        q = L.body(chest=(0, 6.5, 0.6), neck=(0, 8.0, 1.2), look=(0, 1.5, 7.0), jaw=6, hint=8); P.arms(q, wrist=(1.0, -2.9, 0.4), elbow=(1.5, -1.5, -0.3)); L.fan(q, lift=4, fwd=-10, fold=4)
    else:
        s = 1 if way == "right" else -1
        p = L.body(chest=(1.5 * s, 6.0, 0.1), neck=(2.5 * s, 7.2, 0.25), twist=-22 * s, lean=26 * s, hint=4); P.look(p, (0, 1.5, 7.0)); P.add(p, "jaw", 16); P.add(p, "head", z=10 * s)
        near, far = ("right", "left") if s > 0 else ("left", "right")
        P.arm(p, near, wrist=(1.3, -2.6, 0.8), elbow=(1.8, -1.2, -0.3)); P.arm(p, far, wrist=(2.9, 0.4, 0.2), elbow=(2.3, -0.5, -0.6)); P.hands(p, curl=-14)
        P.arm(p, near, wrist=(0.5, -2.9, 1.2), elbow=(1.2, -1.4, 0.4), low=True); P.arm(p, far, wrist=(2.3, -1.6, 1.0), elbow=(1.8, -0.9, 0.0), low=True)
        for i in range(4):
            o = 1 if (i % 2 == 0) == (s > 0) else -1; P.sc(p, i, z=(-16 if o > 0 else 14), x=8, b=(-8 if o > 0 else 8), c=(-10 if o > 0 else 10))
        P.both(p, "Hood", y=12); P.tail(p, lift=8, yaw=10 * s)
        q = L.body(chest=(-0.3 * s, 6.5, 0.3), neck=(-0.45 * s, 8.1, 0.6), twist=6 * s, lean=-5 * s, look=(0, 1.5, 7.0), jaw=4, hint=2)
    n = len(sk.coil); rip = lambda t: bump(t, 0, 2, 5, 11)
    mv.key(0, {}); mv.key(3.5, p, "out"); mv.key(5.5, cp(p), "lin"); mv.key(9, q, "io"); mv.key(11.5, {}, "io"); mv.key(12, {}, "lin")
    mv.layer(lambda t: {b: (0, math.sin(t * 1.3 - i * 0.9) * 3.0 * rip(t), 0) for i, b in enumerate(sk.coil)})
    return mv


def m_s8_roar(L):
    """The ultimate's herald (it ends on rest, which is where s8_a begins): hood wide, all four arms spread, the blades fanned to their full height,
    the head thrown back, then snapped forward - jaws wide, tongue out, throat swollen."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["s8_roar"]); mv.lag.update(SOFT)

    def spread(u):
        """u 0: head thrown back, 1: snapped forward roaring."""
        p = L.body(chest=((0, 7.25, -0.6), (0, 6.95, 0.55))[u], neck=((0, 8.8, -1.1), (0, 8.4, 1.3))[u], hint=(-20, 6)[u], lo=1.4, hi=0.6)
        if u == 0: P.add(p, "neck", -30); P.add(p, "head", -34); P.add(p, "jaw", 14)
        else: P.look(p, (0, 3.0, 9.0)); P.add(p, "jaw", 52); P.add(p, "tongue", -6); P.add(p, "tongue2", 10)
        P.arms(p, wrist=((2.8, 1.4, -0.8), (3.2, 0.2, 0.5))[u], elbow=(2.4, -0.3, -0.9)); P.hands(p, curl=-28, spread=-12)
        P.arms(p, wrist=((2.3, -1.2, 0.9), (2.8, -1.5, 1.6))[u], elbow=(1.9, -0.9, 0.0), low=True); P.hands(p, curl=-26, spread=-12, low=True)
        for i in range(4):
            if i < 2: P.sc(p, i, x=(-8, 4)[u], z=(20, 26)[u], b=(10, 16)[u], c=(14, 22)[u])
            else: P.sc(p, i, x=(-12, 2)[u], z=(4, -6)[u], b=(12, 18)[u], c=(16, 24)[u])
        P.both(p, "Hood", y=(18, 32)[u], z=(-8, -16)[u]); P.coil(p, tight=(1.2, -1.0)[u]); P.tail(p, lift=(8, 14)[u])
        p["scale"] = {"throat": ((1.3, 1.1, 1.7), (1.4, 1.05, 1.9))[u], "tongue": (1, 1, (1.0, 1.7)[u]), "chest": ((1.04, 1, 1.07), (1.0, 1, 1.0))[u]}
        return p
    r = spread(1); r2 = cp(r); P.add(r2, "chest", 3); P.add(r2, "jaw", -6)
    mv.key(0, {}); mv.key(9, spread(0), "io"); mv.key(11, spread(0), "lin"); mv.key(13.5, r, "in"); mv.key(22, r2, "lin"); mv.key(29, {}, "io"); mv.key(30, {}, "lin")
    sh = lambda t: bump(t, 13, 14.5, 21, 25)
    def roar(t):
        e = sh(t); o = {"head": (math.sin(t * 3.6) * 3 * e, 0, math.sin(t * 3.1) * 4 * e), "jaw": (math.sin(t * 3.6) * 4 * e, 0, 0), "chest": (0, math.sin(t * 3.0) * 1.5 * e, 0),
                        "tongue": (math.sin(t * 4.1) * 6 * e, math.sin(t * 3.3) * 9 * e, 0), "tongue2": (math.sin(t * 4.4) * 10 * e, 0, 0)}
        for i in range(4): o[f"scythe{i}c"] = (0, 0, math.sin(t * 3.0 + i * 1.7) * 4 * e)
        return o
    mv.layer(roar)
    return mv


# ---------------------------------------------------------------------------------------------------------------------
# The quick blows it chains (written on the game's clock), the parry, and being hit
# ---------------------------------------------------------------------------------------------------------------------
def _quick(mv, na, act, rec, wind, blows, wind_at=0.65):
    """A light blow's timeline: cocked by wind_at of the wind-up, the blows [(active tick, pose, ease), ...], then straight home - most of the way in the
    recovery's first three ticks, so the next blow can cut in."""
    T = na; mv.key(0, {}); mv.key(na * wind_at, wind(0.0), "out"); mv.key(T, wind(1.0), "lin")
    for t, p, e in blows: mv.key(T + t, p, e)
    mv.key(T + act + rec - 1, {}, "out4"); mv.key(T + act + rec, {}, "lin")
    return mv


def m_rake(L, s):
    """SL1 (s 1: the upper right arm) / SL2 (s -1: the left): a claw rake diagonally down across the front at a man's height, the column thrown into it."""
    sk, P = L.sk, L.P; na, act, rec = TIMING["sl1" if s > 0 else "sl2"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT)
    side, oth = ("right", "left") if s > 0 else ("left", "right")

    def wind(more):
        p = L.body(chest=(0.3 * s, 6.75, 0.0 - 0.1 * more), neck=(0.4 * s, 8.3, 0.1 - 0.15 * more), twist=(24 + 6 * more) * s, lean=4 * s, look=(-0.3 * s, 1.4, 5.5), jaw=20, hint=-6)
        P.arm(p, side, wrist=(2.4, 1.3, -0.9), elbow=(2.5, -0.1, -1.2)); P.hands(p, curl=-22, spread=-10, only=side)
        P.arm(p, oth, wrist=(0.6, -1.9, 2.0), elbow=(1.6, -1.3, 0.5)); P.hands(p, curl=12, only=oth)
        P.arms(p, wrist=(0.5, -1.4, 1.4), elbow=(1.5, -1.1, 0.1), low=True); P.hands(p, curl=22, low=True)
        L.fan(p, lift=8, fold=10, fwd=-8); P.sc(p, 0 if s > 0 else 1, z=8); P.coil(p, tight=0.6); P.tail(p, lift=3, yaw=-4 * s)
        return p

    def rake(u):
        """u 0: the claws come into reach high on its own side, 1: across the middle, at full stretch, 2: spent low on the far side."""
        p = L.body(chest=((0.15 * s, 5.35, 1.85), (-0.15 * s, 4.85, 2.35), (-0.35 * s, 4.95, 2.25))[u], neck=((0.1 * s, 5.7, 3.45), (-0.25 * s, 4.85, 3.95), (-0.55 * s, 5.0, 3.85))[u],
                   twist=(8, -18, -38)[u] * s, lean=(-3, -8, -9)[u] * s, look=((1.0 * s, 1.4, 7.5), (-0.3 * s, 1.2, 8.0), (-1.2 * s, 1.2, 8.0))[u], jaw=(30, 22, 12)[u], hint=30)
        P.arm(p, side, tip=((2.5 * s, 2.15, 4.7), (0.1 * s, 1.35, 5.75), (-2.3 * s, 0.7, 4.3))[u], elbow=((2.9 * s, 4.3, 3.6), (1.5 * s, 3.4, 4.4), (0.0, 3.3, 4.3))[u], space="w"); P.hands(p, curl=(-16, -4, 10)[u], only=side)
        P.arm(p, oth, wrist=((1.4, -2.0, 0.0), (2.0, -0.9, -1.1), (2.2, -0.2, -1.4))[u], elbow=((1.9, -1.0, -1.0), (2.4, -0.3, -1.4), (2.5, 0.0, -1.5))[u]); P.hands(p, curl=(8, 0, -10)[u], only=oth)
        P.arms(p, wrist=(0.5, -1.6, 1.3), elbow=(1.5, -1.2, 0.0), low=True); P.hands(p, curl=20, low=True)
        L.fan(p, lift=(2, -6, -3)[u], fold=(4, -8, -4)[u], fwd=(0, 10, 7)[u]); P.sc(p, 0 if s > 0 else 1, x=(4, 12, 8)[u]); P.coil(p, tight=(0.2, -0.6, -0.4)[u]); P.tail(p, lift=(1, -2, 0)[u], yaw=(2, 6, 4)[u] * s)
        return p
    if s > 0: L._rake_spent = rake(2)
    return _quick(mv, na, act, rec, wind, [(0.4, rake(0), "in"), (1.6, rake(1), "lin"), (3.0, rake(2), "lin")])


SL3_AT = (0.4, 1.2, 6.5)              # where the lower claws drive to in the double stab (x mirrored)


def m_stab(L):
    """SL3: both lower arms drawn back to the hips, then driven straight ahead at a man's chest - the whole column lunging behind them. Also the riposte."""
    sk, P = L.sk, L.P; na, act, rec = TIMING["sl3"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT)

    def wind(more):
        p = L.body(chest=(0, 6.6, -0.15 - 0.15 * more), neck=(0, 8.15, -0.1 - 0.2 * more), look=(0, 1.3, 6.5), jaw=14, hint=-4)
        P.arms(p, wrist=(1.0, -1.3, -0.5 - 0.2 * more), elbow=(1.6, -0.5, -1.5), low=True); P.hands(p, curl=-14, low=True)
        P.arms(p, wrist=(2.3, -1.2, 0.6), elbow=(2.3, -0.8, -0.8)); P.hands(p, curl=10)
        L.fan(p, lift=6, fold=10, fwd=-8); P.both(p, "Hood", y=8); P.coil(p, tight=0.8); P.tail(p, lift=3)
        return p

    def stab(u):
        """u 0: the claws on their way at arm's length, 1: driven home, 2: leaning on it."""
        p = L.body(chest=((0, 5.1, 1.9), (0, 4.2, 2.75), (0, 4.1, 2.8))[u], neck=((0, 5.3, 3.5), (0, 3.85, 4.35), (0, 3.7, 4.4))[u], look=(0, 1.2, 9.0), jaw=(26, 16, 12)[u], hint=40)
        z = (4.6, SL3_AT[2], SL3_AT[2] + 0.05)[u]
        for sd, sg in SIDES: P.arm(p, sd, tip=(SL3_AT[0] * sg, (1.6, SL3_AT[1], SL3_AT[1] - 0.05)[u], z), elbow=(1.5 * sg, (3.3, 2.5, 2.4)[u], z - 2.4), low=True, space="w")
        P.hands(p, curl=-8, spread=-6, low=True)
        P.arms(p, wrist=((2.3, -0.6, -1.0), (2.2, 0.3, -1.7), (2.2, 0.2, -1.6))[u], elbow=((2.3, -0.4, -1.3), (2.4, 0.2, -1.6), (2.4, 0.2, -1.6))[u]); P.hands(p, curl=-14)
        L.fan(p, lift=(-4, -10, -8)[u], fold=(6, 14, 12)[u], fwd=(-8, -16, -14)[u]); P.both(p, "Hood", y=(0, -8, -6)[u]); P.coil(p, tight=(-0.4, -1.2, -1.0)[u]); P.tail(p, lift=(0, 5, 2)[u])
        return p
    return _quick(mv, na, act, rec, wind, [(0.5, stab(0), "in"), (1.5, stab(1), "lin"), (3.0, stab(2), "out")])


SL4_AT = [(-0.55, 0.15, 5.3), (0.55, 0.15, 4.5)]     # where the points of scythes 0 and 1 land in the crossing chop


def m_chop(L):
    """SL4: the upper scythes thrown up and back, then chopped down crossing in an X on the centre line."""
    sk, P = L.sk, L.P; na, act, rec = TIMING["sl4"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT)

    def wind(more):
        p = L.body(chest=(0, 6.95, -0.2 - 0.15 * more), neck=(0, 8.5, -0.25 - 0.2 * more), look=(0, 1.2, 5.5), jaw=18, hint=-10)
        for i in (0, 1): P.sc(p, i, x=14 + 4 * more, z=24 + 4 * more, b=8, c=12)
        for i in (2, 3): P.sc(p, i, x=-8, z=-4, b=-6, c=-8)
        P.arms(p, wrist=(2.2, -1.6, 0.4), elbow=(2.2, -0.8, -0.8)); P.hands(p, curl=14); P.arms(p, wrist=(0.6, -1.4, 1.3), elbow=(1.5, -1.1, 0.1), low=True); P.hands(p, curl=20, low=True)
        P.both(p, "Hood", y=10); P.coil(p, tight=0.8); P.tail(p, lift=4)
        return p

    def body(u):
        p = L.body(chest=((0, 5.6, 1.6), (0, 4.75, 2.4), (0, 4.65, 2.45))[u], neck=((0, 6.1, 3.2), (0, 4.5, 4.0), (0, 4.3, 4.05))[u], look=(0, 0.8, 8.0), jaw=(28, 16, 10)[u], hint=36)
        P.arms(p, wrist=((2.4, -0.9, -0.6), (2.3, -0.2, -1.5), (2.3, -0.3, -1.4))[u], elbow=(2.4, -0.3, -1.4)); P.hands(p, curl=-10)
        P.arms(p, wrist=(0.3, -0.9, 1.0), elbow=(1.0, -1.5, 0.4), low=True); P.hands(p, curl=30, low=True)
        for i in (2, 3): P.sc(p, i, x=(0, 10, 8)[u], z=(-8, -14, -12)[u], b=-4, c=-6)
        P.coil(p, tight=(-0.3, -1.0, -0.8)[u]); P.tail(p, lift=(0, 6, 2)[u])
        return p
    low = body(1); sol = {}
    for i in (0, 1):                                                                    # the blades' landing, solved once over the body at the blow
        x, y, z = SL4_AT[i]; sg = 1 if i == 0 else -1; q = cp(low); P.sc(q, i, x=40, z=-10)
        L.P.scy(q, i, tip=(x, y, z), heel=(x + 1.75 * sg, 2.7, z - 0.9), space="w"); sol[i] = {b: q[b] for b in (f"scythe{i}", f"scythe{i}b", f"scythe{i}c")}
    w1 = wind(1.0)

    def blow(u):
        p = body(u)
        for i in (0, 1):
            for b in sol[i]: p[b] = np.array(sol[i][b], float) if u else (np.asarray(w1[b], float) + np.array(sol[i][b], float)) / 2
        return p
    b2 = blow(2)
    _quick(mv, na, act, rec, wind, [(0.6, blow(0), "in"), (1.5, blow(1), "lin"), (3.0, b2, "out")])
    for i in (0, 1):
        x, y, z = SL4_AT[i]; mv.pin(na + 1.5, na + 3, P.SC_DOF(i), [(f"stip{i}", units((x, y, z)), 1.0)], release=3, stiff=P.SC_STIFF(i), reg=0.02)
        for b in (f"scythe{i}b", f"scythe{i}c"): mv.lag[b] = 0.0
    return mv


PARRY_AT = [0.0, 1.7, 2.75]           # where the crossed blades meet a blow at tick PARRY_TICK of `parry` (blocks, entity frame)
PARRY_TICK = 3


def m_parry(L):
    """The guard: the upper scythes snapped across each other before the chest to catch a blow from the front; the column gives a little under it."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["parry"]); mv.lag.update(SOFT)

    def guard(u):
        """u 0: the blades crossed, braced; 1: driven back by the blow."""
        p = L.body(chest=((0, 5.0, 0.5), (0, 5.05, 0.15))[u], neck=((0, 6.15, 1.65), (0, 6.35, 1.15))[u], look=(0, 1.6, 5.0), jaw=(10, 22)[u], hint=24, lo=1.5, hi=0.6)
        P.arms(p, wrist=(2.5, -1.0, 0.2), elbow=(2.4, -0.6, -0.9)); P.hands(p, curl=-12); P.arms(p, wrist=(1.3, -1.9, 0.9), elbow=(1.7, -1.0, -0.2), low=True); P.hands(p, curl=16, low=True)
        for i in (2, 3): P.sc(p, i, x=-6, z=4, b=-6, c=-8)
        P.both(p, "Hood", y=(10, 18)[u]); P.coil(p, tight=(0.9, 1.5)[u]); P.tail(p, lift=(4, 9)[u])
        return p
    g0 = guard(0)
    for i in (0, 1):
        sg = 1 if i == 0 else -1; dz = 0.12 * sg; P.sc(g0, i, x=40, z=-10)
        P.scy(g0, i, tip=(-1.0 * sg, 1.9 - 0.85, 2.6 + 0.0 + dz), heel=(1.0 * sg, 1.9 + 0.85, 2.6 - 0.25 + dz), space="w")
    g1 = guard(1)
    for i in (0, 1):
        for b in (f"scythe{i}", f"scythe{i}b", f"scythe{i}c"): g1[b] = np.array(g0[b], float)
        P.sc(g1, i, x=-7, z=3)
    mv.key(0, {}); mv.key(2.4, g0, "out"); mv.key(PARRY_TICK, cp(g0), "lin"); mv.key(4.6, g1, "out4"); mv.key(6, cp(g0), "io"); mv.key(8.5, {}, "io"); mv.key(10, {}, "lin")
    for i in (0, 1):
        for b in (f"scythe{i}b", f"scythe{i}c"): mv.lag[b] = 0.0
    ring = impulses([PARRY_TICK], decay=0.5, freq=2.2)
    mv.layer(lambda t: {"scythe0c": (0, 0, ring(t) * 3), "scythe1c": (0, 0, -ring(t) * 3), "head": (ring(t) * 3, 0, 0), sk.tail[-1]: (ring(t - 1) * 6, 0, 0)})
    return mv


def m_flinch(L):
    """Struck: the column jerks back from the blow, hood wide, arms snatched in."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["flinch"]); mv.lag.update(SOFT)
    p = L.body(chest=(-0.15, 6.8, -0.7), neck=(-0.3, 8.3, -1.25), twist=-8, lean=-3, hint=-20); P.add(p, "neck", -14); P.add(p, "head", -12, 0, 6); P.add(p, "jaw", 30)
    P.arms(p, wrist=(1.0, -1.1, 1.5), elbow=(1.9, -1.3, -0.2)); P.hands(p, curl=30); P.arms(p, wrist=(0.5, -1.0, 1.3), elbow=(1.4, -1.2, 0.0), low=True); P.hands(p, curl=30, low=True)
    L.fan(p, lift=10, fold=18, fwd=-14); P.both(p, "Hood", y=26, z=-10); P.coil(p, tight=1.4); P.tail(p, lift=10, yaw=4)
    q = L.body(chest=(0.05, 6.5, 0.45), neck=(0.1, 8.05, 0.85), twist=3, look=(0, 1.4, 7.0), jaw=8, hint=6); P.arms(q, wrist=(1.0, -2.8, 0.7), elbow=(1.5, -1.5, -0.2)); L.fan(q, lift=-3, fwd=4)
    mv.key(0, {}); mv.key(2, p, "out4"); mv.key(3.5, cp(p), "lin"); mv.key(6.5, q, "io"); mv.key(8.5, {}, "io"); mv.key(10, {}, "lin")
    e = lambda t: bump(t, 1, 2, 3.5, 6)
    mv.layer(lambda t: {"head": (math.sin(t * 3.6) * 3 * e(t), 0, 0), "jaw": (math.sin(t * 3.6) * 4 * e(t), 0, 0)})
    return mv


def m_stagger(L):
    """Its guard broken: reels back and to its left, sways across to the right, catches itself."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["stagger"]); mv.lag.update(SOFT)

    def reel(u):
        """u 0: thrown back and to its left, 1: swayed across to its right, sagging."""
        s = (-1, 1)[u]
        p = L.body(chest=((-1.1, 6.45, -1.2), (0.9, 6.15, 0.2))[u], neck=((-1.8, 7.8, -2.0), (1.5, 7.55, 0.6))[u], twist=(-22, 14)[u], lean=(-18, 14)[u], hint=(-30, 4)[u], lo=1.4, hi=0.6)
        P.add(p, "neck", (-18, 8)[u], 0, 0); P.add(p, "head", (-20, 10)[u], (10, -8)[u], (16, -12)[u]); P.add(p, "jaw", (40, 20)[u])
        P.arm(p, "right", wrist=((2.6, 0.9, 0.8), (1.6, -2.6, 0.6))[u], elbow=(2.3, -0.5, -0.7)); P.arm(p, "left", wrist=((1.7, -2.3, 0.9), (2.8, 0.2, 0.6))[u], elbow=(2.2, -0.8, -0.6)); P.hands(p, curl=-24, spread=-10)
        P.arm(p, "right", wrist=((2.2, -1.3, 1.3), (0.9, -2.9, 1.0))[u], elbow=(1.8, -0.9, 0.0), low=True); P.arm(p, "left", wrist=((1.0, -2.8, 1.0), (2.2, -1.4, 1.2))[u], elbow=(1.7, -1.0, 0.0), low=True); P.hands(p, curl=-18, low=True)
        for i in range(4):
            o = 1 if (i % 2 == 0) == (s > 0) else -1; P.sc(p, i, z=(-14 if o > 0 else 16), x=(-12, 8)[u], b=(-8 if o > 0 else 8), c=(-10 if o > 0 else 12))
        P.both(p, "Hood", y=(24, 8)[u], z=(-10, 0)[u]); P.coil(p, tight=(1.6, -0.8)[u], amp=1.5, phase=u * 2.0); P.tail(p, lift=(14, 2)[u], yaw=(-8, 8)[u])
        return p
    q = L.body(chest=(-0.2, 6.4, 0.5), neck=(-0.3, 7.95, 0.95), twist=-4, lean=-3, look=(0, 1.2, 7.0), jaw=8, hint=8); P.arms(q, wrist=(1.0, -2.9, 0.6), elbow=(1.5, -1.5, -0.2)); L.fan(q, lift=-4, fwd=4)
    mv.key(0, {}); mv.key(3, reel(0), "out4"); mv.key(5, cp(mv.keys[-1][1]), "lin"); mv.key(10.5, reel(1), "io"); mv.key(14, q, "io"); mv.key(16.5, {}, "io"); mv.key(18, {}, "lin")
    e = lambda t: bump(t, 1, 3, 6, 12); n = len(sk.coil)
    mv.layer(lambda t: {"head": (math.sin(t * 3.2) * 4 * e(t), 0, 0), "jaw": (math.sin(t * 3.2) * 5 * e(t), 0, 0), **{b: (0, math.sin(t * 1.1 - i * 0.8) * 2.5 * e(t), 0) for i, b in enumerate(sk.coil)}})
    return mv


# ---------------------------------------------------------------------------------------------------------------------
# The guard stance, the charged slash (all four blades), the impaling thrust and what follows a catch
# ---------------------------------------------------------------------------------------------------------------------
def _blade(L, p, i, tip, heel, seed=(40, -10)):
    """Scythe i's point and heel put at world points over the pose p (seeded swung forward, so the limb comes round the front); returns its bones."""
    if seed is not None:
        for b in (f"scythe{i}", f"scythe{i}b", f"scythe{i}c"): p.pop(b, None)
        L.P.sc(p, i, x=seed[0], z=seed[1])
    L.P.scy(p, i, tip=tip, heel=heel, space="w"); return {b: np.array(p[b], float) for b in (f"scythe{i}", f"scythe{i}b", f"scythe{i}c")}


def m_sguard(L):
    """The guard stance (held): the column drawn back, the upper scythes crossed low before the chest, the upper claws spread wide, hood flared."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["sguard_a"]); mv.hold_end = True; mv.lag.update(SOFT)

    def stance(more):
        p = L.body(chest=(0, 6.45, -0.55 - 0.1 * more), neck=(0, 7.95, -0.8 - 0.15 * more), look=(0, 1.5, 7.0), jaw=8, hint=-14, lo=1.4, hi=0.6)
        P.arms(p, wrist=(3.1, 0.2, 0.5), elbow=(2.5, -0.3, -0.8)); P.hands(p, curl=-26, spread=-12); P.arms(p, wrist=(1.2, -1.9, 1.0), elbow=(1.7, -1.0, -0.2), low=True); P.hands(p, curl=16, low=True)
        for i in (0, 1):
            sg = 1 if i == 0 else -1; dz = 0.12 * sg; _blade(L, p, i, (-1.15 * sg, 2.5, 1.75 + dz), (1.0 * sg, 4.3, 1.2 + dz))
        for i in (2, 3): P.sc(p, i, x=-8, z=8, b=8, c=10)
        P.both(p, "Hood", y=28 + 4 * more, z=-12); P.coil(p, tight=1.0 + 0.3 * more); P.tail(p, lift=6 + 2 * more)
        return p
    mv.key(0, {}); mv.key(5.5, stance(0.0), "out"); mv.key(8, stance(1.0), "io")
    for i in (0, 1):
        for b in (f"scythe{i}b", f"scythe{i}c"): mv.lag[b] = 0.0
    return mv


SC_LAND = [(-0.7, -0.3, 6.4), (0.7, -0.3, 6.1), (-0.6, -0.3, 5.4), (0.6, -0.3, 5.1)]      # where the points of scythes 0..3 are driven in by the charged slash
SC_STUCK = 12                         # recovery ticks the blades stay in the ground (the opening)
SC_TIPS = [[3.59, 11.06, -4.78], [-4.42, 10.75, -4.67], [6.22, 7.84, -3.39], [-6.77, 7.44, -3.15]]      # the four points at the end of sc_a (the tell)


def m_sc(L):
    """SC charged slash: all four scythes raised high and fanned behind the head, the column coiled back and held, trembling; then all of them down
    together in one great X on the centre line. They stay in the ground through the opening, and are wrenched out."""
    sk, P = L.sk, L.P; na, act, rec = TIMING["sc"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na; free = T + act + SC_STUCK

    def wind(more):
        p = L.body(chest=(0.3, 6.85 + 0.05 * more, -0.9 - 0.2 * more), neck=(0.35, 8.35 + 0.05 * more, -1.5 - 0.3 * more), twist=-5, look=(0, 1.3, 6.5), jaw=16 + 10 * more, hint=-26, lo=1.5, hi=0.5)      # (leaning back turns it a little; the twist squares the fan up again)
        for i in range(4):
            if i < 2: P.sc(p, i, x=30 - 3 * more, z=24 + 5 * more, b=12 + 3 * more, c=18 + 4 * more)
            else: P.sc(p, i, x=28 - 3 * more, z=18 + 8 * more, b=14 + 3 * more, c=20 + 4 * more)
        P.arms(p, wrist=(1.3, -1.0, 1.4), elbow=(2.0, -1.2, -0.2)); P.hands(p, curl=28); P.arms(p, wrist=(0.6, -1.2, 1.3), elbow=(1.5, -1.1, 0.0), low=True); P.hands(p, curl=26, low=True)
        P.both(p, "Hood", y=20 + 10 * more, z=-8 - 6 * more); P.coil(p, tight=0.0, amp=1.0 + 0.6 * more); P.tail(p, lift=8 + 6 * more, yaw=4)
        return p
    low = crouch(L, 0.6); sol = {}
    for i in range(4):
        x, y, z = SC_LAND[i]; sg = 1 if i % 2 == 0 else -1
        sol[i] = _blade(L, cp(low), i, (x, y, z), ((x + 1.6 * sg, 2.7, z - 0.95) if i < 2 else (x + 2.0 * sg, 2.5, z - 0.5)))
    w1 = wind(1.0)

    def blow(u, half=False):
        p = crouch(L, u, arms=not half)
        if half:
            q = L.body(chest=(0, 5.7, 1.3), neck=(0, 6.3, 2.9), look=(0, 0.8, 8.0), jaw=34, hint=30); q.update({k: v for k, v in p.items() if "Arm2" in k or "Fingers2" in k or "Thumb2" in k}); p = q
            P.arms(p, wrist=(1.3, -2.6, 1.5), elbow=(1.9, -1.2, -0.1))
        for i in range(4):
            for b in sol[i]: p[b] = np.array(sol[i][b], float)
            sg = 1 if i % 2 == 0 else -1
            if half: _blade(L, p, i, (1.3 * sg, 5.6, 5.4) if i < 2 else (2.4 * sg, 4.2, 4.4), (1.7 * sg, 8.2, 3.4) if i < 2 else (2.8 * sg, 6.4, 2.8), seed=None)
        return p
    mv.key(0, {}); mv.key(11, wind(0.0), "io"); mv.key(14, wind(0.7), "out"); mv.key(T, w1, "lin")
    mv.key(T + 1.0, blow(0, half=True), "in"); mv.key(T + 2.0, blow(1.0), "lin"); mv.key(T + 5, blow(0.3), "out"); mv.key(free - 4, blow(0.5), "io"); mv.key(free, blow(1.2), "io")
    mv.key(T + act + rec - 1, {}, "io"); mv.key(T + act + rec, {}, "lin")
    for i in range(4):
        mv.pin(T + 2, free, P.SC_DOF(i), [(f"stip{i}", units(SC_LAND[i]), 1.0), (f"sc{i}", sk.at(sk.fk(blow(1.0)), f"sc{i}"), 0.12)], release=5, stiff=P.SC_STIFF(i), reg=0.02)
        for b in (f"scythe{i}b", f"scythe{i}c"): mv.lag[b] = 0.0
    for side, s in SIDES: hand_pin(L, mv, T + 2, free, side, (S4_HANDS[0] * s, S4_HANDS[2]), 12 * s, 12, release=4)
    e = lambda t: bump(t, 12, 15, T - 2.5, T - 0.2); jolt = impulses([T + 2], decay=0.4, freq=1.3)

    def tense(t):
        a = e(t); o = {f"scythe{i}c": (0, 0, math.sin(t * 3.1 + i * 1.7) * 2.5 * a) for i in range(4)}
        o["head"] = (jolt(t) * 4, 0, math.sin(t * 3.4) * 1.5 * a); o["jaw"] = (math.sin(t * 3.0) * 2 * a, 0, 0); o["neck"] = (jolt(t) * 2, 0, 0)
        o[sk.tail[-1]] = (jolt(t - 1) * 6, math.sin(t * 2.6) * 8 * a, 0); o[sk.tail[-2]] = (jolt(t - 1) * 4, 0, 0)
        return o
    mv.layer(tense)
    return mv


SX_REACH = (0.35, 1.2, 6.0)           # where the lower scythes' points drive to (x mirrored)
SX_CATCH = 3                          # the active tick of sx_b from whose pose sx_hold starts
SX_HOLD = 46                          # sx_hold: impaled at 2, lifted by 8, bitten at SX_BITE, shaken 20-26, flung at SX_THROW, home at 46
SX_BITE = 16
SX_THROW = 28
SX_UP = (0.0, 5.6, 4.2)               # about where the skewered victim is held up (sx_path gives it tick by tick)
SX_TELL = [[1.59, 2.4, 0.89], [-1.59, 2.4, 0.89]]       # the two lower scythes' points at the end of sx_a


def _sx_low(L, p, tip, heel, seed=(40, -10)):
    for i in (2, 3):
        sg = 1 if i == 2 else -1; _blade(L, p, i, (tip[0] * sg, tip[1], tip[2]), (heel[0] * sg, heel[1], heel[2]), seed)
    return p


def _sx_thrust(L, u, seed=None):
    """u 0: the points on their way, 1: driven home, 2: leaning on them."""
    P = L.P
    p = L.body(chest=((0, 5.3, 1.7), (0, 4.5, 2.5), (0, 4.4, 2.55))[u], neck=((0, 5.6, 3.3), (0, 4.3, 4.1), (0, 4.15, 4.15))[u], look=(0, 1.2, 9.0), jaw=(30, 18, 12)[u], hint=38)
    P.arms(p, wrist=((2.3, -0.6, -0.9), (2.3, 0.2, -1.6), (2.3, 0.1, -1.5))[u], elbow=(2.4, -0.1, -1.5)); P.hands(p, curl=-16)
    P.arms(p, wrist=(0.3, -0.9, 1.0), elbow=(1.0, -1.5, 0.4), low=True); P.hands(p, curl=30, low=True)
    for i in (0, 1): P.sc(p, i, x=-10, z=(4, 10, 8)[u], b=-8, c=-12)
    if seed: p.update(cp(seed))
    z = (4.2, SX_REACH[2], SX_REACH[2] + 0.05)[u]; _sx_low(L, p, (SX_REACH[0], (1.7, SX_REACH[1], SX_REACH[1])[u], z), (1.0, (2.9, 2.3, 2.25)[u], z - 2.7), seed=None if seed else (40, -10))
    P.both(p, "Hood", y=(0, -8, -6)[u]); P.coil(p, tight=(-0.4, -1.2, -1.0)[u]); P.tail(p, lift=(0, 6, 2)[u])
    return p


def m_sx(L):
    """SX impaling thrust: quite still, the lower scythes drawn back low at its sides, points forward, the head tilting after the prey; then both
    driven out along the centre line with the whole column behind them."""
    sk, P = L.sk, L.P; na, act, rec = TIMING["sx"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na

    def wind(more):
        p = L.body(chest=(0, 6.7, 0.0 - 0.15 * more), neck=(0, 8.3, 0.15 - 0.2 * more), look=(0, 1.4, 6.0), jaw=6 + 6 * more, hint=-4)
        P.add(p, "head", z=8)
        _sx_low(L, p, (1.6, 2.4, 1.1 - 0.2 * more), (1.9, 3.7, -1.5 - 0.2 * more), seed=(20, -30))
        for i in (0, 1): P.sc(p, i, x=-6, z=6, b=-6, c=-8)
        P.arms(p, wrist=(2.2, -1.7, 0.5), elbow=(2.2, -0.8, -0.8)); P.hands(p, curl=8); P.arms(p, wrist=(0.5, -1.4, 1.3), elbow=(1.5, -1.1, 0.1), low=True); P.hands(p, curl=24, low=True)
        P.both(p, "Hood", y=10 + 6 * more); P.coil(p, tight=0.6 + 0.4 * more); P.tail(p, lift=4)
        return p
    w0 = wind(0.0); w1 = wind(1.0); seed = {b: w1[b] for i in (2, 3) for b in (f"scythe{i}", f"scythe{i}b", f"scythe{i}c")}
    t1 = _sx_thrust(L, 1); s1 = {b: t1[b] for b in seed}; t0 = _sx_thrust(L, 0, seed=s1); t2 = _sx_thrust(L, 2, seed=s1)
    mv.key(0, {}); mv.key(7, w0, "io"); mv.key(T, w1, "io")
    mv.key(T + 0.9, t0, "in"); mv.key(T + 2.0, t1, "lin"); mv.key(T + 4, t2, "out"); mv.key(T + act + 5, cp(t2), "lin"); mv.key(T + act + rec - 1, {}, "io"); mv.key(T + act + rec, {}, "lin")
    for b in seed: mv.lag[b] = 0.0
    e = lambda t: bump(t, 2, 6, T - 1, T + 0.5)
    mv.layer(lambda t: {"head": (0, math.sin(t * 0.55) * 5 * e(t), math.sin(t * 0.55 + 1.2) * 7 * e(t)), "neck": (0, math.sin(t * 0.55 - 0.5) * 3 * e(t), 0), "tongue": (0, math.sin(t * 2.4) * 8 * e(t), 0),
                        sk.tail[-1]: (0, math.sin(t * 2.6) * 8 * e(t), 0)})
    return mv


def m_sx_hold(L):
    """After the thrust catches (from sx_b's active tick SX_CATCH): the victim run through on both blades, lifted before the face, bitten, shaken, and flung
    off forward and down."""
    sk, P = L.sk, L.P; mv = Move(sk, SX_HOLD); mv.lag.update(SOFT)
    sx = L.moves.get("sx") or build(L, "sx")
    if not hasattr(sx, "frames"): sx.bake()
    start = {k: np.array(v, float) for k, v in sx.frames[sx.na + SX_CATCH].items() if k not in ("pos", "scale")}
    low = [b for i in (2, 3) for b in (f"scythe{i}", f"scythe{i}b", f"scythe{i}c")]; seed = {b: start[b] for b in low}
    deep = _sx_thrust(L, 2, seed=seed); _sx_low(L, deep, (0.3, 1.25, SX_REACH[2] + 0.45), (1.0, 2.3, SX_REACH[2] - 2.3), seed=None)

    def held(u, at=SX_UP, heel=None):
        """u 0: lifted, the head drawn back, jaws wide; 1: the bite; 2: hauled up and back to throw."""
        p = L.body(chest=((0, 6.7, -0.2), (0, 6.35, 0.6), (0, 6.9, -0.6))[u], neck=((0, 8.25, -0.5), (0, 7.55, 1.6), (0, 8.4, -1.0))[u], hint=(-10, 14, -20)[u])
        P.look(p, (at[0], at[1] + 0.3, at[2] + 0.3)); P.add(p, "jaw", (46, 6, 30)[u])
        P.arms(p, wrist=((2.6, -0.2, 0.6), (2.2, -1.0, 1.6), (2.7, 0.6, 0.0))[u], elbow=(2.3, -0.6, -0.8)); P.hands(p, curl=(-22, 20, -20)[u])
        P.arms(p, wrist=(1.4, -1.8, 1.1), elbow=(1.7, -1.0, -0.1), low=True); P.hands(p, curl=10, low=True)
        for i in (0, 1): P.sc(p, i, x=(-8, 6, -14)[u], z=(14, 4, 18)[u], b=(6, -4, 8)[u], c=(8, -6, 12)[u])
        p.update(cp(seed)); _sx_low(L, p, (0.3, at[1], at[2]), heel or (1.0, at[1] + 0.25, at[2] - 2.7), seed=None)
        P.both(p, "Hood", y=(18, 26, 12)[u]); P.coil(p, tight=(0.8, -0.3, 1.2)[u]); P.tail(p, lift=(6, 10, 8)[u])
        return p
    up = held(0); bite = held(1); back = held(2, at=(0.0, 6.7, 3.0))
    flung = _sx_thrust(L, 1, seed=seed); _sx_low(L, flung, (0.5, 1.9, 6.0), (1.1, 3.0, 3.4), seed=None); P.add(flung, "jaw", 20)
    spent = _sx_thrust(L, 2, seed=seed); _sx_low(L, spent, (0.7, 0.7, 5.6), (1.2, 2.1, 3.1), seed=None)
    mv.key(0, start); mv.key(2, deep, "out"); mv.key(8, up, "io"); mv.key(13, cp(up), "lin"); mv.key(SX_BITE, bite, "in4"); mv.key(20, cp(bite), "lin"); mv.key(26, back, "io")
    mv.key(SX_THROW, flung, "in"); mv.key(30.5, spent, "out"); mv.key(34, cp(spent), "lin"); mv.key(45, {}, "io"); mv.key(46, {}, "lin")
    for b in low: mv.lag[b] = 0.0
    sh = lambda t: bump(t, 19.5, 21, 24.5, 26); chomp = impulses([SX_BITE], decay=0.5, freq=1.6)

    def shake(t):
        a = sh(t); w = math.sin((t - 20) * 2.2); o = {"head": (chomp(t) * 4, w * 10 * a, w * 14 * a), "neck": (chomp(t) * 3, w * 8 * a, 0), "chest": (0, w * 4 * a, 0)}
        for i in (2, 3): o[f"scythe{i}"] = (0, w * 5 * a, w * 3 * a)
        return o
    mv.layer(shake)
    return mv


def sx_path(R):
    """Where the impaled victim is (midway between the two lower scythes' points) at each tick of sx_hold from 0 to SX_THROW: [[x, y, z], ...], blocks."""
    L = lib(R); c = L.clips["sx_hold"]; out = []
    for t in range(SX_THROW + 1):
        m = L.sk.fk(sample(c, t)); out.append(_r((blocks(L.sk.at(m, "stip2")) + blocks(L.sk.at(m, "stip3"))) / 2))
    return out


# ---------------------------------------------------------------------------------------------------------------------
# More quick blows: the tail's flick, the off-hand stab, the twisting double rake
# ---------------------------------------------------------------------------------------------------------------------
def m_flick(L):
    """SL5: the tail slipped off the pile round its right side and snapped across the front at knee height, right to left. The arms hardly move."""
    sk, P = L.sk, L.P; na, act, rec = TIMING["sl5"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na; W = whip(L); bx, _, bz = W.base
    out = W.lay({}, [(bx + 2.4, 0.5, bz + 0.2), (4.2, 0.8, -0.8), (4.8, 1.0, -3.2), (4.0, 1.2, -5.0)], flat=True)
    side = W.lay(out, [(bx + 2.4, 0.5, bz + 0.0), (4.6, 0.7, 0.0), (5.9, 1.0, 1.6), (5.2, 1.1, 4.0)], flat=True)
    front = W.lay(side, [(bx + 2.4, 0.5, bz + 0.2), (4.0, 0.6, 1.2), (3.6, 0.9, 3.8), (0.3, 1.0, 5.5)], flat=True)
    left = W.lay(front, [(bx + 2.2, 0.5, bz + 0.4), (3.4, 0.6, 2.6), (1.0, 0.8, 4.6), (-3.2, 0.8, 4.2)], flat=True)

    def body(tw, lean=0.0, jaw=8.0, dz=0.0):
        p = L.body(chest=(-0.02 - 0.3 * lean, 6.6, 0.28 + dz), neck=(-0.02 - 0.45 * lean, 8.2, 0.53 + dz * 1.6), twist=tw, lean=-5 * lean, look=(0, 1.3, 6.5), jaw=jaw, hint=4)
        P.sc(p, 0, z=-10 * max(lean, 0), x=6 * max(lean, 0)); P.sc(p, 2, z=-14 * max(lean, 0), x=10 * max(lean, 0))             # the right-hand blades lean out of the tail's way
        return p
    k = lambda b, tail: {**b, **cp(tail)}
    mv.key(0, {}); mv.key(3.5, k(body(8, 0.6), out), "io"); mv.key(T - 0.4, k(body(16, 1.0), side), "in")
    mv.key(T + 1.4, k(body(-4, 0.3, jaw=22, dz=0.3), front), "lin"); mv.key(T + 3, k(body(-16, -0.3, jaw=16, dz=0.3), left), "lin")
    mv.key(T + act + rec - 1, {}, "out4"); mv.key(T + act + rec, {}, "lin")
    for b in W.bones: mv.lag[b] = 0.0
    return mv


SL6_AT = (-0.2, 1.3, 5.5)             # where the left lower scythe's point drives to in the off-hand stab


def m_offhand(L):
    """SL6: the other hand, when the rake was stopped - from sl1's spent pose (the right claw still out across the front) the left lower scythe
    is driven straight ahead."""
    sk, P = L.sk, L.P; na, act, rec = TIMING["sl6"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na
    if not hasattr(L, "_rake_spent"): m_rake(L, 1)
    spent = cp(L._rake_spent); blade = ("scythe3", "scythe3b", "scythe3c")
    for b in blade: spent.pop(b, None)
    drawn = _blade(L, spent, 3, (-1.9, 1.9, 2.3), (-2.3, 3.1, -0.3), seed=(20, -30))    # drawn back low at its left side, the point forward
    arm = [b for b, _ in arm_dofs("right")]

    def thrust(u):
        """u 0: the point driven home, 1: leaning on it."""
        p = L.body(chest=((-0.1, 4.6, 2.5), (-0.1, 4.5, 2.55))[u], neck=((-0.1, 4.4, 4.1), (-0.1, 4.25, 4.15))[u], twist=(6, 10)[u], lean=-3, look=(0, 1.2, 9.0), jaw=(26, 14)[u], hint=36)
        for b in arm + ["rightFingers", "rightThumb"]: p[b] = np.array(spent.get(b, (0, 0, 0)), float)
        P.arm(p, "right", tip=((-1.5, 0.9, 4.2), (-1.3, 0.8, 4.0))[u], elbow=((0.6, 3.0, 4.0), (0.7, 2.9, 3.9))[u], space="w")       # the first hand stays out where it was stopped
        P.arm(p, "left", wrist=(2.3, -0.2, -1.4), elbow=(2.4, 0.0, -1.5)); P.hands(p, curl=-12, only="left")
        P.arms(p, wrist=(0.5, -1.6, 1.3), elbow=(1.5, -1.2, 0.0), low=True); P.hands(p, curl=20, low=True)
        for i in (0, 1, 2): P.sc(p, i, x=4, z=-4, b=-6, c=-8)
        p.update(cp(drawn)); _blade(L, p, 3, (SL6_AT[0], SL6_AT[1], SL6_AT[2] + 0.05 * u), (-1.0, 2.45, SL6_AT[2] - 2.7), seed=None)
        P.coil(p, tight=-0.8); P.tail(p, lift=3, yaw=-5)
        return p
    s2 = cp(spent); P.sc(s2, 3, x=-4)
    mv.key(0, {}); mv.key(2, spent, "out"); mv.key(T, s2, "lin"); mv.key(T + 1.4, thrust(0), "in"); mv.key(T + 3, thrust(1), "out")
    mv.key(T + act + rec - 1, {}, "out4"); mv.key(T + act + rec, {}, "lin")
    for b in blade[1:]: mv.lag[b] = 0.0
    return mv


SL7_HITS = [1, 3]                     # active ticks at which the right claw, then the left, crosses the centre line
SL7_R = 5.0                           # how far out the claws' tips run on their arc (blocks), at SL7_Y up
SL7_Y = 1.3


def m_twist(L):
    """SL7: the column wound hard round to its right, then let go - the right claw and, two ticks behind it, the left rake across the whole front."""
    sk, P = L.sk, L.P; na, act, rec = TIMING["sl7"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na
    on = lambda az, r=SL7_R, y=SL7_Y: (r * math.sin(math.radians(az)), y, r * math.cos(math.radians(az)))

    def wound(more):
        p = L.body(chest=(0.55, 6.5, 0.0), neck=(0.85, 8.0, 0.0), twist=44 + 10 * more, lean=8, look=(0.6, 1.3, 5.5), jaw=18, hint=0)
        P.arm(p, "right", wrist=(2.5, 0.7, -1.0), elbow=(2.5, -0.3, -1.3)); P.arm(p, "left", wrist=(-0.6, -0.9, 2.3), elbow=(1.3, -1.0, 1.0)); P.hands(p, curl=-22, spread=-10)
        P.arms(p, wrist=(0.5, -1.4, 1.4), elbow=(1.5, -1.1, 0.1), low=True); P.hands(p, curl=22, low=True)
        L.fan(p, lift=8, fold=12, fwd=-8); P.coil(p, tight=0.9); P.tail(p, lift=4, yaw=-6)
        return p
    # a pose a tick through the unwinding: (twist, right claw's bearing or None once it is spent, the left's or None before it starts)
    plan = [(26, 58, None), (2, 0, 46), (-16, -44, 34), (-30, None, 0), (-46, None, -48), (-56, None, -80)]
    prev = wound(1.0); keys = []
    for a, (tw, azr, azl) in enumerate(plan):
        t = math.radians(tw)
        p = L.body(chest=(-1.1 * math.sin(t) * 0.6, 4.8, 2.45), neck=(-1.6 * math.sin(t) * 0.7, 4.7, 4.05), twist=tw, lean=-tw * 0.18, look=(-math.sin(t) * 3.0, 1.2, 8.0), jaw=(30, 26, 22, 26, 20, 12)[a], hint=30)
        for side, az in (("right", azr), ("left", azl)):
            s = 1 if side == "right" else -1
            for b, _ in arm_dofs(side): p[b] = np.array(prev.get(b, (0, 0, 0)), float)
            if az is None:
                if side == "right": P.arm(p, side, wrist=(0.2, -1.7, 2.1), elbow=(1.5, -1.3, 0.6)); P.hands(p, curl=12, only=side)        # spent: folded in across the belly
                else: P.arm(p, side, wrist=(-0.2, -0.6, 2.6), elbow=(1.5, -0.8, 1.2)); P.hands(p, curl=-20, spread=-10, only=side)         # not yet: carried across the chest
            else:
                x, y, z = on(az, SL7_R if abs(az) < 50 else SL7_R - 0.5); P.arm(p, side, tip=(x, y, z), elbow=(x * 0.5 + 0.9 * s, 3.5, z * 0.62), space="w"); P.hands(p, curl=-12, only=side)
        P.arms(p, wrist=(0.5, -1.6, 1.3), elbow=(1.5, -1.2, 0.0), low=True); P.hands(p, curl=20, low=True)
        L.fan(p, lift=-4, fold=-6, fwd=8); P.sc(p, 0, x=10); P.sc(p, 1, x=10); P.coil(p, tight=-0.5 - 0.1 * a, amp=1.0, phase=a * 0.7); P.tail(p, lift=2, yaw=-tw * 0.15)
        keys.append((a if a else 0.3, p, "lin" if a else "in")); prev = p
    return _quick(mv, na, act, rec, wound, keys, wind_at=0.6)


# ---------------------------------------------------------------------------------------------------------------------
# Moving about (the server carries the entity; nothing here moves the root): the spring-rake, circling, rearing, weaving in
# ---------------------------------------------------------------------------------------------------------------------
SSPRING_TRAVEL = [0.0] * 9 + [2.11, 3.94, 5.48, 6.75, 7.73, 8.44, 8.86, 9.0, 9.0, 9.0]      # blocks forward the server has carried it by each tick of sspring_a + the active part (0..18)
SSPRING_AT = (0.4, 0.5, 5.3)          # where the upper claws come down together (x mirrored)


def m_spring(L):
    """SSPRING: a long squeeze - the coil wound tight, the column drawn far back and down, head low, blades folded - then let go: chest and head thrown out
    low ahead, the coil paying out behind; arriving, both upper claws rake down and in onto the centre line."""
    sk, P = L.sk, L.P; na, act, rec = TIMING["sspring"]; mv = Move(sk, na, act + rec); mv.lag.update(SOFT); T = na

    def squeeze(more):
        p = L.body(chest=(0, 5.0 - 0.25 * more, -1.35 - 0.2 * more), neck=(0, 5.75 - 0.35 * more, -0.45 - 0.15 * more), look=(0, 1.2, 7.0), jaw=6 + 6 * more, hint=-30, lo=-2.0, hi=3.0)
        P.arms(p, wrist=(1.2, -1.2, 1.2), elbow=(2.0, -1.0, -0.6)); P.hands(p, curl=30); P.arms(p, wrist=(0.6, -1.0, 1.2), elbow=(1.5, -1.0, -0.2), low=True); P.hands(p, curl=30, low=True)
        L.fan(p, lift=-10 - 4 * more, fold=26 + 6 * more, fwd=-18); P.both(p, "Hood", y=-8); P.coil(p, tight=1.6 + 0.8 * more); P.tail(p, lift=6 + 6 * more, yaw=8)
        return p

    def flight(u):
        """u 0: let go, the chest thrown out; 1: stretched, the claws thrown up to strike."""
        p = flat(L, ((0, 3.2, 4.2), (0, 2.7, 5.5))[u], chest_y=(3.8, 3.3)[u], jaw=(20, 38)[u], hint=50)
        P.arms(p, wrist=((2.0, 0.6, -1.4), (2.2, 2.2, -0.4))[u], elbow=((2.3, -0.2, -1.6), (2.6, 0.6, -1.2))[u]); P.hands(p, curl=-24, spread=-12)
        P.arms(p, wrist=(1.0, -1.2, -1.6), elbow=(1.6, -0.4, -1.0), low=True); P.hands(p, curl=10, low=True)
        L.fan(p, lift=-14, fold=26, fwd=-26); P.both(p, "Hood", y=-12); P.coil(p, tight=(-1.6, -2.4)[u], amp=1.5, phase=u * 1.5); P.tail(p, lift=-4, yaw=(-8, -14)[u])
        return p

    def rake(u):
        """u 0: the claws at the top of the blow, 1: brought down together, 2: leaning on them."""
        p = L.body(chest=((0, 5.2, 2.0), (0, 4.5, 2.55), (0, 4.4, 2.6))[u], neck=((0, 5.5, 3.6), (0, 4.2, 4.15), (0, 4.05, 4.2))[u], look=(0, 0.8, 9.0), jaw=(40, 20, 12)[u], hint=38)
        x, y, z = SSPRING_AT
        P.arms(p, tip=((2.3, 3.4, 5.0), (x, y, z), (x, y - 0.1, z - 0.1))[u], elbow=((3.0, 5.0, 3.6), (2.3, 3.0, 3.9), (2.4, 2.8, 3.8))[u], space="w"); P.hands(p, curl=(-18, 4, 10)[u])
        P.arms(p, wrist=(0.9, -1.5, -0.4), elbow=(1.6, -0.6, -0.8), low=True); P.hands(p, curl=14, low=True)
        L.fan(p, lift=(-8, 4, 2)[u], fold=(14, -6, -2)[u], fwd=(-14, 14, 10)[u]); P.coil(p, tight=(-2.0, -1.4, -1.0)[u]); P.tail(p, lift=(0, 8, 2)[u], yaw=(-10, -4, -2)[u])
        return p
    mv.key(0, {}); mv.key(6, squeeze(0.0), "io"); mv.key(8, squeeze(1.0), "lin"); mv.key(10.5, flight(0), "in"); mv.key(T, flight(1), "lin")
    mv.key(T + 0.8, rake(0), "lin"); mv.key(T + 2, rake(1), "in"); mv.key(T + 4, rake(2), "out"); mv.key(T + act + 3, cp(mv.keys[-1][1]), "lin")
    mv.key(T + act + rec - 1, {}, "io"); mv.key(T + act + rec, {}, "lin")
    e = lambda t: bump(t, 2, 5, 7.5, 8.5); thud = impulses([T + 2], decay=0.5, freq=1.4)
    mv.layer(lambda t: {sk.tail[-1]: (thud(t) * 6, math.sin(t * 2.6) * 9 * e(t), 0), sk.tail[-2]: (thud(t) * 4, -math.sin(t * 2.6) * 4 * e(t), 0), "head": (thud(t) * 3, 0, math.sin(t * 3.2) * 1.5 * e(t))})
    return mv


def m_circle(L, s):
    """SCIRCLE_L (s -1) / SCIRCLE_R (s 1): sidling to that side, a 20-tick loop - the coil rippling that way, the column leaning into it and swaying,
    chest and head kept square to the front, blades up and ready."""
    sk, P = L.sk, L.P; n = STATE["scircle_l"]; mv = Move(sk, n, loop=True); mv.key(0, {}); w = 2 * math.pi / n; C, S = sk.coil, sk.spine

    def f(t):
        o = {}; lean = 13.0
        for i, b in enumerate(C): o[b] = (0, math.sin(w * t - s * i * 0.9) * (2.0 + 1.4 * i / len(C)), 0)
        for k, b in enumerate(sk.tail): o[b] = (2 + math.sin(w * t - k * 0.8) * 3, s * 4 + math.sin(w * t - s * (k * 0.9 + len(C) * 0.9)) * (5 + 2 * k), 0)
        for i, b in enumerate(S): o[b] = (4.0 / len(S) + math.sin(2 * w * t - i * 0.5) * 0.4, 0, -s * lean / len(S) + math.sin(w * t - i * 0.8) * 1.6)
        sway = math.sin(w * t - 0.8 * len(S)) * 1.6 * 0.5
        o["waist"] = (0, 0, s * lean * 0.35 - sway); o["chest"] = (-2 + math.sin(2 * w * t - 3.5) * 0.8, 0, s * lean * 0.4 - sway); o["neck"] = (-2, 0, s * lean * 0.15); o["head"] = (math.sin(2 * w * t - 4) * 1.0, 0, s * lean * 0.1)
        o["jaw"] = (6 + math.sin(2 * w * t) * 2, 0, 0)
        for side, sg in SIDES:
            o[f"{side}Arm"] = (-10 + math.sin(w * t - 3 + sg) * 2, 0, sg * (8 + math.sin(w * t - 2) * 2)); o[f"{side}ForeArm"] = (-14 + math.sin(w * t - 4 + sg) * 3, 0, 0); o[f"{side}Fingers"] = (0, 0, sg * 14)
            o[f"{side}Arm2"] = (-6 + math.sin(w * t - 3.5 - sg) * 2, 0, 0); o[f"{side}ForeArm2"] = (-8 + math.sin(w * t - 4.5 - sg) * 3, 0, 0)
            o[f"{side}Hood"] = (0, sg * 10, 0)
        for i in range(4):
            sg = 1 if i % 2 == 0 else -1; ph = w * t - 4 - i * 0.6
            o[f"scythe{i}"] = (12 + math.sin(ph) * 2, 0, sg * (8 + math.sin(ph) * 2)); o[f"scythe{i}b"] = (0, 0, sg * (6 + math.sin(ph - 0.8) * 3)); o[f"scythe{i}c"] = (0, 0, sg * (8 + math.sin(ph - 1.6) * 4))
        return o
    mv.layer(f)
    return mv


def _raise(L, p, h, k=6):
    """Lift the column's foot h blocks off the pile: the coil's top lengths (its first k) rise with it as a ramp, the rest of the pile stays where it lies."""
    sk = L.sk; rest = [sk.at(sk.rest, c) for c in sk.coil]
    p["pos"] = {**p.get("pos", {}), sk.spine[0]: np.array((0, h * U, 0.0)), sk.coil[0]: np.array((0, h * U, 0.0))}
    q = sk.ik(p, [(c, a) for c in sk.coil[:k] for a in (0, 1)], [(sk.coil[j], rest[j], 1.0) for j in range(k, k + 4)], iters=60, reg=0.004)
    for c in sk.coil[:k]: p[c] = q[c]
    return p


SREAR_LIFT = 1.5                      # blocks the column's foot rises off the pile in srear


def m_rear(L):
    """SREAR (held): the threat before a big move - reared to its full height, hood wide, all four blades and the upper claws spread, the tail's end up and rattling."""
    sk, P = L.sk, L.P; mv = Move(sk, STATE["srear"]); mv.hold_end = True; mv.lag.update(SOFT)
    dip = L.body(chest=(0, 6.2, 0.7), neck=(0, 7.7, 1.3), look=(0, 1.5, 7.0), jaw=4, hint=12); P.arms(dip, wrist=(0.8, -2.6, 1.4), elbow=(1.6, -1.3, 0.1)); L.fan(dip, lift=-6, fold=10); P.coil(dip, tight=0.8)

    def tall(more):
        p = L.body(chest=(0.5, 8.6 + 0.2 * more, 0.3), neck=(0.6, 10.2 + 0.2 * more, 0.4), twist=-8, lean=4, look=(0, 1.5, 6.0), jaw=22 + 8 * more, hint=0)      # (drawn up straight it turns a little; twist and lean square it)
        P.arms(p, wrist=(3.1, 0.5, 0.4), elbow=(2.5, -0.2, -0.8)); P.hands(p, curl=-28, spread=-12); P.arms(p, wrist=(2.6, -1.4, 1.3), elbow=(1.9, -0.9, 0.0), low=True); P.hands(p, curl=-24, spread=-10, low=True)
        for i in range(4):
            if i < 2: P.sc(p, i, x=4, z=24 + 3 * more, b=14, c=20)
            else: P.sc(p, i, x=2, z=-4, b=16, c=22)
        P.both(p, "Hood", y=30 + 4 * more, z=-14); P.tail(p, lift=13 + 2 * more, yaw=4, grow=1.2)
        return _raise(L, p, SREAR_LIFT * (0.9 + 0.1 * more))
    mv.key(0, {}); mv.key(3.5, dip, "io"); mv.key(10, tall(0.0), "out"); mv.key(14, tall(1.0), "io")
    e = lambda t: bump(t, 5, 8, 13.4, 14.0)
    mv.layer(lambda t: {sk.tail[-1]: (math.sin(t * 2.9) * 6 * e(t), math.sin(t * 2.9) * 12 * e(t), 0), sk.tail[-2]: (0, -math.sin(t * 2.9) * 5 * e(t), 0), "tongue": (0, math.sin(t * 2.4) * 8 * e(t), 0)})
    return mv


def m_weave(L):
    """SWEAVE: coming on, a 20-tick loop - the head low and forward, the column weaving from side to side in an S that runs up it, blades swept back."""
    sk, P = L.sk, L.P; n = STATE["sweave"]; mv = Move(sk, n, loop=True); mv.key(0, {}); w = 2 * math.pi / n; C, S = sk.coil, sk.spine

    def f(t):
        o = {}; yaw = 0.0
        for i, b in enumerate(C): o[b] = (0, math.sin(w * t - i * 0.9) * (2.2 + 1.6 * i / len(C)), 0)
        for k, b in enumerate(sk.tail): o[b] = (math.sin(w * t - k * 0.8 - 1.0) * 3, math.sin(w * t - k * 0.9 - len(C) * 0.9) * (6 + 2 * k), 0)
        for i, b in enumerate(S):
            a = math.sin(w * t - i * 0.85) * (3.0 + 2.5 * i / len(S)); o[b] = (58.0 / len(S), a, -a * 0.5); yaw += a
        o["waist"] = (-6, -yaw * 0.4, 0); o["chest"] = (-18 + math.sin(2 * w * t - 3.5) * 1.0, -yaw * 0.4, 0); o["neck"] = (-16, -yaw * 0.2, 0); o["head"] = (-8, 0, math.sin(w * t - 3) * 3)
        o["jaw"] = (10 + math.sin(2 * w * t) * 4, 0, 0); o["tongue"] = (0, math.sin(3 * w * t) * 8, 0)
        for side, sg in SIDES:
            o[f"{side}Arm"] = (-16 + math.sin(w * t - 3 + sg) * 5, 0, 0); o[f"{side}ForeArm"] = (-10 + math.sin(w * t - 4 + sg) * 5, 0, 0)
            o[f"{side}Arm2"] = (-10 + math.sin(w * t - 3.5 - sg) * 4, 0, 0); o[f"{side}ForeArm2"] = (-6 + math.sin(w * t - 4.5 - sg) * 5, 0, 0); o[f"{side}Hood"] = (0, -sg * 8, 0)
        for i in range(4):
            sg = 1 if i % 2 == 0 else -1; ph = w * t - 4 - i * 0.6
            o[f"scythe{i}"] = (-18 + math.sin(ph) * 3, 0, sg * (-8 + math.sin(ph) * 3)); o[f"scythe{i}b"] = (0, 0, sg * (-10 + math.sin(ph - 0.8) * 4)); o[f"scythe{i}c"] = (0, 0, sg * (-14 + math.sin(ph - 1.6) * 5))
        return o
    mv.layer(f)
    return mv


MOVES = {"s1": lambda L: m_s1(L, True), "s1x": lambda L: m_s1(L, False), "s2": m_s2, "s3": m_s3, "s4": m_s4, "s5": m_s5, "s6": m_s6, "s7": m_s7, "s8": m_s8,
         "s9": m_s9, "s10": m_s10, "s10_hold": m_s10_hold, "s6_hold": m_s6_hold, "s6_throw": m_s6_throw, "enter": m_enter, "collapse_a": m_collapse_a, "collapse_b": m_collapse_b,
         "phase": m_phase, "slither": m_slither, "death": m_death, "scythe_break": m_scythe_break,
         "dodge_back": lambda L: m_dodge(L, "back"), "dodge_left": lambda L: m_dodge(L, "left"), "dodge_right": lambda L: m_dodge(L, "right"), "s8_roar": m_s8_roar,
         "sl1": lambda L: m_rake(L, 1), "sl2": lambda L: m_rake(L, -1), "sl3": m_stab, "sl4": m_chop, "parry": m_parry, "flinch": m_flinch, "stagger": m_stagger,
         "sguard_a": m_sguard, "sc": m_sc, "sx": m_sx, "sx_hold": m_sx_hold, "sl5": m_flick, "sl6": m_offhand, "sl7": m_twist,
         "sspring": m_spring, "scircle_l": lambda L: m_circle(L, -1), "scircle_r": lambda L: m_circle(L, 1), "srear": m_rear, "sweave": m_weave}


# =====================================================================================================================
# What the build and the brain take
# =====================================================================================================================
IDS = ("s1", "s1x", "s2", "s3", "s4", "s5", "s6", "s7", "s8", "s9", "s10", "sl1", "sl2", "sl3", "sl4", "sc", "sx", "sl5", "sl6", "sl7", "sspring")
HOLDS = ("collapse_a", "death", "s6_hold", "sguard_a", "srear")


def build(L, n):
    """A move made and set to the game's clock (not yet baked)."""
    mv = MOVES[n](L)
    if n in OLD:
        (a0, c0, r0), (a1, c1, r1) = OLD[n], TIMING[n]
        mv.retime([(0, 0), (a0, a1)] + [(a0 + x, a1 + y) for x, y in RETIME.get(n, [])] + [(a0 + c0, a1 + c1), (a0 + c0 + r0, a1 + c1 + r1)])
    elif n == "s10_hold": mv.retime(HOLD_RETIME)
    return mv


def lib(R):
    """Bake everything for this rig, once."""
    L = getattr(R, "_serpent_moves", None)
    if L is None:
        L = Lib(R); L.clips = {}
        for n in MOVES:
            mv = build(L, n); mv.bake(); L.moves[n] = mv
            if n in IDS:
                L.clips[n + "_a"] = mv.clip(0, mv.na, "hold_on_last_frame"); L.clips[n + "_b"] = mv.clip(mv.na, mv.na + mv.nb, False)
            else: L.clips[n] = mv.clip(0, mv.na, True if mv.loop else "hold_on_last_frame" if n in HOLDS else False)
        R._serpent_moves = L
    return L


def clips(R):
    """{name: Bedrock animation}: <id>_a / <id>_b for s1, s1x, s2 .. s8; enter, collapse_a, collapse_b, phase, slither, death, scythe_break, s6_hold (and s6_throw)."""
    return lib(R).clips


def _bt(L, n, t):
    """A tick of <n>_b on the old clock, on the game's (whole ticks)."""
    return int(round(L.moves[n].f(OLD[n][0] + t) - TIMING[n][0]))


def _half(a, b): return [x * 0.5 for x in range(int(round(a * 2)), int(round(b * 2)) + 1)]
def _r(v): return [round(float(x), 3) + 0.0 for x in v]


def tracks(R):
    """{id: [[t, a, b, radius], ...]}: the striking parts while they are dangerous. t: ticks from the start of <id>_b, in half ticks; a, b: the ends of the
    capsule's axis, blocks, entity frame."""
    L = lib(R); sk = L.sk; out = {}
    def run(n, ts, segs):
        rows = []; c = L.clips[n + "_b"]
        for t in ts:
            m = sk.fk(sample(c, t))
            for a, b, r in (segs(m, t) if callable(segs) else segs): rows.append([t, _r(blocks(sk.at(m, a)) if isinstance(a, str) else a), _r(blocks(sk.at(m, b)) if isinstance(b, str) else b), r])
        return rows
    for n in ("s1", "s1x"):
        rows = []
        for k, h in enumerate(S1_HITS[:3 if n == "s1" else 2]):
            side = "right" if k % 2 == 0 else "left"; rows += run(n, _half(h, h + S1_DANGER[k]), [(f"elbow_{side}", f"claw_{side}", 0.8)])
        out[n] = rows
    fists = [(f"wrist_{side}", f"knuckle_{side}", 1.2) for side, _ in SIDES]
    out["s2"] = run("s2", _half(0, TIMING["s2"][1]), fists)
    def tail(m, t):                                                                   # the tail's end, from where it crosses 4.4 blocks out to its point
        pts = [blocks(sk.at(m, f"tail{len(sk.tail) - 2}")), blocks(sk.at(m, f"tail{len(sk.tail) - 1}")), blocks(sk.at(m, "sting"))]
        rr = [math.hypot(p[0], p[2]) for p in pts]; a = pts[1]
        for i in (1, 0):
            if rr[i] < 4.4 <= rr[i + 1]: u = (4.4 - rr[i]) / (rr[i + 1] - rr[i]); a = pts[i] + (pts[i + 1] - pts[i]) * u; break
            if rr[i] >= 4.4: a = pts[i]
        return [(a, pts[2], 0.6)]
    out["s3"] = run("s3", _half(2.0, TIMING["s3"][1]), tail)
    out["s4"] = [row for i, h in enumerate(S4_HITS) for row in run("s4", _half(h, h + 2), [(f"sc{i}", f"stip{i}", 0.5)])]
    out["s4"].sort(key=lambda r: r[0])
    out["s5"] = run("s5", _half(0, TIMING["s5"][1]), [("hinge", "snout", 1.0)])
    out["s6"] = run("s6", _half(0, TIMING["s6"][1]), [("palm2_right", "palm2_left", 1.0)])
    out["s7"] = []
    W = whip(L); tl = [f"tail{k}" for k in range(len(sk.tail))] + ["sting"]
    out["s9"] = run("s9", _half(0, TIMING["s9"][1]), [(W.lms[-len(tl) - 1], tl[0], 0.6)] + [(tl[i], tl[i + 1], 0.6) for i in range(len(tl) - 1)])
    out["s10"] = run("s10", _half(0, TIMING["s10"][1]), [(tl[-2], tl[-1], 0.9)])
    out["s8"] = run("s8", _half(S8_SLAM, S8_SLAM + 3), fists)
    out["sl1"] = run("sl1", _half(0, TIMING["sl1"][1]), [("elbow_right", "claw_right", 0.8)])
    out["sl2"] = run("sl2", _half(0, TIMING["sl2"][1]), [("elbow_left", "claw_left", 0.8)])
    out["sl3"] = run("sl3", _half(0, TIMING["sl3"][1]), [(f"wrist2_{side}", f"claw2_{side}", 0.7) for side, _ in SIDES])
    out["sc"] = run("sc", _half(0, TIMING["sc"][1]), [(f"sc{i}", f"stip{i}", 0.5) for i in range(4)])
    out["sx"] = run("sx", _half(0, TIMING["sx"][1]), [(f"smid{i}", f"stip{i}", 0.7) for i in (2, 3)])
    out["sl5"] = run("sl5", _half(0, TIMING["sl5"][1]), [(tl[i], tl[i + 1], 0.6) for i in range(len(tl) - 1)])
    out["sl6"] = run("sl6", _half(0, TIMING["sl6"][1]), [("smid3", "stip3", 0.7)])
    out["sl7"] = sorted(run("sl7", _half(0, SL7_HITS[0] + 2), [("elbow_right", "claw_right", 0.8)]) + run("sl7", _half(SL7_HITS[1] - 2, TIMING["sl7"][1]), [("elbow_left", "claw_left", 0.8)]), key=lambda r: r[0])
    out["sspring"] = run("sspring", _half(0, TIMING["sspring"][1]), [(f"elbow_{side}", f"claw_{side}", 0.8) for side, _ in SIDES])
    out["sl4"] = run("sl4", _half(0, TIMING["sl4"][1]), [(f"sc{i}", f"stip{i}", 0.5) for i in (0, 1)])
    return out


def _s4_free(L):
    """The last tick of s4_b at which the scythes are still in the ground."""
    a, c, r = OLD["s4"]; return int(math.floor(L.moves["s4"].f(a + c + r - 9) - TIMING["s4"][0] + 1e-9))


def parts(R):
    """{name: {"pos": [x, y, z] (or a list of them), "r": radius}}: the hittable parts at rest, and where they lie in the windows that expose them."""
    L = lib(R); sk = L.sk; m = sk.rest
    mid = lambda m, a, b: _r((blocks(sk.at(m, a)) + blocks(sk.at(m, b))) / 2)
    at = lambda clip, t: sk.fk(sample(L.clips[clip], t))
    out = {"head": {"pos": mid(m, "hinge", "snout"), "r": 1.0}, "handR": {"pos": _r(blocks(sk.at(m, "palm_right"))), "r": 0.8}, "handL": {"pos": _r(blocks(sk.at(m, "palm_left"))), "r": 0.8},
           "lowerArms": {"pos": mid(m, "palm2_right", "palm2_left"), "r": 1.2}, "tailTip": {"pos": mid(m, f"tail{len(sk.tail) - 1}", "sting"), "r": 0.8}}
    for i in range(4): out[f"scythe{i}"] = {"pos": _r(blocks(sk.at(m, f"smid{i}"))), "r": 0.9}
    a2, a4, a5 = OLD["s2"][1], OLD["s4"][1], OLD["s5"][1]; bt = lambda n, t: _bt(L, n, t)                # (the windows were set on the old clock)
    h = at("s2_b", bt("s2", a2 + 8)); out["s2_hands"] = {"pos": [_r(blocks(sk.at(h, "palm_right"))), _r(blocks(sk.at(h, "palm_left")))], "r": 0.9, "from": bt("s2", a2), "to": bt("s2", a2 + 17)}
    h = at("s5_b", bt("s5", a5 + 8)); out["s5_head"] = {"pos": mid(h, "hinge", "snout"), "r": 1.1, "from": bt("s5", a5 + 2), "to": bt("s5", a5 + 19)}
    h = sk.fk(sample(L.clips["collapse_a"], STATE["collapse_a"])); out["collapse_head"] = {"pos": mid(h, "hinge", "snout"), "r": 1.1}
    h = at("s4_b", bt("s4", a4 + 6)); out["s4_scythes"] = {"pos": [_r(blocks(sk.at(h, f"smid{i}"))) for i in range(4)], "r": 0.9, "from": [x + 2 for x in S4_HITS], "to": _s4_free(L)}
    # (beyond the contract) the other windows
    for n in ("s1", "s1x", "s6"):
        a = OLD[n][1]; h = at(n + "_b", bt(n, a + 8)); out[n + "_lowerArms"] = {"pos": mid(h, "palm2_right", "palm2_left"), "r": 1.2, "from": bt(n, a + 3), "to": bt(n, a + 13)}
    a8 = S8_SLAM + 3; h = at("s8_b", bt("s8", a8 + 10)); out["s8_hands"] = {"pos": [_r(blocks(sk.at(h, "palm_right"))), _r(blocks(sk.at(h, "palm_left")))], "r": 0.9, "from": a8, "to": bt("s8", a8 + 40)}
    h = at("s3_b", bt("s3", OLD["s3"][1] + 15)); out["s3_tailTip"] = {"pos": mid(h, f"tail{len(sk.tail) - 1}", "sting"), "r": 0.8}
    h = sk.fk(sample(L.clips["collapse_a"], STATE["collapse_a"])); out["collapse_lowerArms"] = {"pos": mid(h, "palm2_right", "palm2_left"), "r": 1.2}
    return out


# =====================================================================================================================
# Checks
# =====================================================================================================================
def verify(R, out=print):
    """The numbers the design asks for, from the baked clips. Returns (table rows, list of failures)."""
    L = lib(R); sk = L.sk; C = L.clips; TR = tracks(R); bad = []; rows = []
    def say(name, val, ok=True):
        rows.append((name, val, ok)); out(f"  {'ok  ' if ok else 'FAIL'} {name:34s} {val}")
        if not ok: bad.append(name)
    f3 = lambda v: "(" + ", ".join(f"{x:.2f}" for x in v) + ")"
    rng = np.random.default_rng(3); pose = {n: rng.uniform(-40, 40, 3) for n in sk.names}; pose["pos"] = {sk.coil[0]: (1.0, 2.0, -3.0)}
    a, b = R.fk(pose), sk.fk(pose); e = max(np.abs(a[n] - b[n]).max() for n in sk.names); say("fk agrees with Rig.fk", f"{e:.1e}", e < 1e-9)
    # ---- clips join and come home
    val = lambda v, s: np.asarray(v[s] if isinstance(v, dict) else v, float)
    for n in IDS:
        A, B = C[n + "_a"], C[n + "_b"]; na, act, rec = TIMING[n]
        ok = abs(A["animation_length"] * 20 - na) < 1e-6 and abs(B["animation_length"] * 20 - act - rec) < 1e-6 and set(A["bones"]) == set(B["bones"]); gap = home = 0.0
        for bn in A["bones"]:
            for ch in A["bones"][bn]:
                ka, kb = A["bones"][bn][ch], B["bones"][bn][ch]; z = 1.0 if ch == "scale" else 0.0
                gap = max(gap, float(np.abs(val(ka[str(round(na * 0.05, 2))], "post") - val(kb["0.0"], "pre")).max())); home = max(home, float(np.abs(val(kb[str(round((act + rec) * 0.05, 2))], "post") - z).max()))
        say(f"{n}: a {na} + b {act + rec} ticks", f"join gap {gap:.3f}, end offset {home:.3f}, {len(A['bones'])} bones", ok and gap < 1e-6 and home < 1e-6)
    for n in MOVES:
        if n not in IDS:
            c = C[n]; say(f"{n}: {STATE[n]} ticks", f"loop={c['loop']}, {len(c['bones'])} bones", abs(c["animation_length"] * 20 - STATE[n]) < 1e-6)
    # ---- S3
    P3 = np.array([r[2] for r in TR["s3"]]); rr = np.hypot(P3[:, 0], P3[:, 2]); az = np.unwrap(np.arctan2(P3[:, 0], P3[:, 2]))
    A3 = np.array([r[1] for r in TR["s3"]]); ra = np.hypot(A3[:, 0], A3[:, 2])
    say("s3 tail point: ring radius", f"{rr.min():.2f} .. {rr.max():.2f} blocks (inner end of the capsule {ra.min():.2f} .. {ra.max():.2f})", rr.min() >= 4.0 and rr.max() <= 5.0 and ra.min() >= 3.9)
    say("s3 tail point: height", f"{P3[:, 1].min():.2f} .. {P3[:, 1].max():.2f} blocks", P3[:, 1].min() > 0.05 and P3[:, 1].max() < 0.7)
    say("s3 sweep", f"{abs(math.degrees(az[-1] - az[0])):.0f} deg between active ticks {TR['s3'][0][0]} and {TR['s3'][-1][0]}", abs(math.degrees(az[-1] - az[0])) >= 360)
    # ---- S9, S10
    tip = lambda n, t: blocks(sk.at(sk.fk(sample(C[n], t)), "sting"))
    p = tip("s9_b", 3); hi = max(tip("s9_a", t)[1] for t in range(TIMING["s9"][0] + 1))
    say("s9 whip lands (active tick 3)", f"{f3(p)}; reared to {hi:.1f} blocks", 7.0 <= p[2] <= 10.0 and abs(p[0]) < 0.4 and p[1] < 0.8 and np.linalg.norm(p - np.array(S9_LAND)) < 0.4)
    zs = [tip("s10_b", t) for t in range(TIMING["s10"][1] + 1)]
    say("s10 snare's point, active 0..6", "  ".join(f"{q[2]:.1f}" for q in zs) + f"  (y {min(q[1] for q in zs):.2f}..{max(q[1] for q in zs):.2f}, x at full stretch {zs[5][0]:.2f})", zs[5][2] > 8.5 and abs(zs[5][0]) < 0.4 and zs[5][1] < 1.0)
    path = np.array(s10_path(R)); hf = lambda t: int(round(L.moves["s10_hold"].f(t))); f = lambda t: f"t{hf(t)} {f3(path[hf(t)])}"
    say("s10_hold bind point", "  ".join(f(t) for t in (0, 5, 14, 22, 40, 53, 55)), abs(path[hf(14)][0]) < 0.6 and 3.0 <= path[hf(14)][2] <= 4.6 and 5.0 <= path[hf(30)][1] <= 6.0 and 3.0 <= path[hf(30)][2] <= 4.0)
    say("s10_hold longest step of the bind point", f"{np.linalg.norm(np.diff(path, axis=0), axis=1).max():.2f} blocks in a tick", True)
    # ---- the quick blows: where the striking end goes through the active ticks, and how much of the way home the first 3 recovery ticks take it
    for n in ("sl1", "sl2", "sl3", "sl4"):
        na, act, rec = TIMING[n]; E = np.array([r[2] for r in TR[n]]); far = E[np.argmax(E[:, 2])]; end = [r[2] for r in TR[n] if r[0] == act]
        d = lambda t: math.sqrt(sum(float(np.sum(np.square(v))) for b, v in sample(C[n + "_b"], t).items() if b not in ("pos", "scale")))
        okk = {"sl1": E[:, 2].max() >= 5.5 and E[:, 1].min() >= 0.4, "sl2": E[:, 2].max() >= 5.5 and E[:, 1].min() >= 0.4, "sl3": far[2] >= 6.2 and 0.8 <= far[1] <= 1.7, "sl4": all(3.8 <= q[2] <= 5.7 and q[1] < 0.5 for q in end)}[n]
        say(f"{n}: a {na} + b {act + rec}; striking end", f"x {E[:, 0].min():.1f}..{E[:, 0].max():.1f}  y {E[:, 1].min():.2f}..{E[:, 1].max():.2f}  z {E[:, 2].min():.1f}..{E[:, 2].max():.1f}; furthest {f3(far)}; at the last active tick " + " ".join(f3(q) for q in end) + f"; {100 * (1 - d(act + 3) / d(act)):.0f}% home 3 ticks into recovery", okk)
    for n in ("sl5", "sl6", "sl7"):
        na, act, rec = TIMING[n]; E = np.array([r[2] for r in TR[n]]); T_ = np.array([r[0] for r in TR[n]]); far = E[np.argmax(np.hypot(E[:, 0], E[:, 2]))]; az = np.degrees(np.arctan2(E[:, 0], E[:, 2]))
        d = lambda t: math.sqrt(sum(float(np.sum(np.square(v))) for b, v in sample(C[n + "_b"], t).items() if b not in ("pos", "scale")))
        if n == "sl5":
            tipr = [(t, blocks(sk.at(sk.fk(sample(C["sl5_b"], t)), "sting"))) for t in _half(0, act)]
            val = "point: " + "  ".join(f"t{t:g} {f3(q)}" for t, q in tipr if t == int(t)) + f"; bearing {math.degrees(math.atan2(tipr[0][1][0], tipr[0][1][2])):.0f} .. {math.degrees(math.atan2(tipr[-1][1][0], tipr[-1][1][2])):.0f} deg; furthest ahead {max(q[2] for _, q in tipr):.2f}; height {min(q[1] for _, q in tipr):.2f}..{max(q[1] for _, q in tipr):.2f}"
            okk = max(q[2] for _, q in tipr) >= 5.0 and max(q[1] for _, q in tipr) < 2.0 and tipr[0][1][0] > 2 and tipr[-1][1][0] < -1
        elif n == "sl6":
            q0 = blocks(sk.at(sk.fk(sample(C["sl6_a"], na)), "claw_right")); q1 = blocks(sk.at(sk.fk(sample(C["sl1_b"], TIMING["sl1"][1])), "claw_right")); end = E[-1]
            val = f"point at active 0..3: " + " ".join(f3(e) for e, t in zip(E, T_) if t == int(t)) + f"; right claw at the end of sl6_a {f3(q0)} (sl1 spent {f3(q1)})"; okk = 5.2 <= end[2] <= 5.8 and 0.9 <= end[1] <= 1.7 and np.linalg.norm(q0 - q1) < 0.5
        else:
            g = lambda t, lm: blocks(sk.at(sk.fk(sample(C["sl7_b"], t)), lm)); cr, cl = g(SL7_HITS[0], "claw_right"), g(SL7_HITS[1], "claw_left")
            ar = [math.degrees(math.atan2(*g(t, "claw_right")[[0, 2]])) for t in (0, SL7_HITS[0] + 2)]; al = [math.degrees(math.atan2(*g(t, "claw_left")[[0, 2]])) for t in (SL7_HITS[1] - 2, act)]
            val = f"right claw at active {SL7_HITS[0]} {f3(cr)}, bearing {ar[0]:.0f} .. {ar[1]:.0f}; left at active {SL7_HITS[1]} {f3(cl)}, bearing {al[0]:.0f} .. {al[1]:.0f}; tips' reach {np.hypot(E[:, 0], E[:, 2]).min():.1f}..{np.hypot(E[:, 0], E[:, 2]).max():.1f}, height {E[:, 1].min():.2f}..{E[:, 1].max():.2f}"
            okk = abs(cr[0]) < 0.5 and abs(cl[0]) < 0.5 and cr[2] > 4.5 and cl[2] > 4.5 and ar[0] - al[1] >= 130
        say(f"{n}: a {na} + b {act + rec}", val + f"; {100 * (1 - d(act + 3) / d(act)):.0f}% home 3 ticks into recovery", okk)
    # ---- moving about
    g = lambda c, t, lm: blocks(sk.at(sk.fk(sample(C[c], t)), lm)); na, act, rec = TIMING["sspring"]; rest = lambda lm: blocks(sk.at(sk.rest, lm))
    say("sspring: a 14 + b 18; claws at active 0..4", "  ".join(f"{f3(g('sspring_b', t, 'claw_right'))}" for t in range(act + 1)) + f"; left at active 2 {f3(g('sspring_b', 2, 'claw_left'))}",
        all(4.5 <= g("sspring_b", 2, f"claw_{sd}")[2] <= 6.0 and abs(g("sspring_b", 2, f"claw_{sd}")[0]) < 0.8 and g("sspring_b", 2, f"claw_{sd}")[1] < 1.0 for sd, _ in SIDES))
    say("sspring: skull through the wind-up", "  ".join(f"t{t} {f3(g('sspring_a', t, 'skull'))}" for t in (0, 4, 8, 11, 14)) + f"; chest at 8 {f3(g('sspring_a', 8, 'chest'))}, at 14 {f3(g('sspring_a', 14, 'chest'))}", g("sspring_a", 8, "skull")[1] < 7.0 and g("sspring_a", 14, "skull")[2] > 4.5)
    say("SSPRING_TRAVEL", " ".join(f"{v:g}" for v in SSPRING_TRAVEL), len(SSPRING_TRAVEL) == na + act + 1 and SSPRING_TRAVEL[8] == 0 and abs(SSPRING_TRAVEL[na + 2] - 9.0) < 0.01 and all(b >= a for a, b in zip(SSPRING_TRAVEL, SSPRING_TRAVEL[1:])))
    for n in ("scircle_l", "scircle_r", "sweave"):
        c = C[n]; N = STATE[n]; ch = np.array([g(n, t, "chest") for t in range(N)]); skl = np.array([g(n, t, "skull") for t in range(N)])
        fw = np.array([sk.fk(sample(c, t))["chest"][:3, 2] for t in range(N)]); hd = np.array([g(n, t, "snout") - g(n, t, "skull") for t in range(N)]); yawc = np.degrees(np.arctan2(fw[:, 0], fw[:, 2])); yawh = np.degrees(np.arctan2(hd[:, 0], hd[:, 2]))
        yawc = yawc - np.degrees(math.atan2(sk.rest["chest"][0, 2], sk.rest["chest"][2, 2])); seam = max(float(np.abs(np.asarray(sample(c, 0)[b]) - np.asarray(sample(c, N)[b])).max()) for b in c["bones"])
        val = f"chest x {ch[:, 0].min():.2f}..{ch[:, 0].max():.2f} y {ch[:, 1].min():.2f}..{ch[:, 1].max():.2f} z {ch[:, 2].min():.2f}..{ch[:, 2].max():.2f}; skull x {skl[:, 0].min():.2f}..{skl[:, 0].max():.2f} y {skl[:, 1].min():.2f}..{skl[:, 1].max():.2f} z {skl[:, 2].min():.2f}..{skl[:, 2].max():.2f}; chest turned {np.abs(yawc).max():.1f} deg at most, snout {np.abs(yawh).max():.1f}; loop seam {seam:.3f}"
        okk = seam < 1e-6 and np.abs(yawh).max() < 12 and (ch[:, 0].mean() < -0.3 if n == "scircle_l" else ch[:, 0].mean() > 0.3 if n == "scircle_r" else (skl[:, 1].max() < 7.2 and skl[:, 2].min() > 3.0 and ch[:, 0].max() - ch[:, 0].min() > 0.5))
        say(f"{n}: {N}-tick loop", val, okk)
    m = sk.fk(sample(C["srear"], STATE["srear"])); gg = lambda lm: blocks(sk.at(m, lm))
    say("srear: held pose", f"skull {f3(gg('skull'))} (rest {f3(rest('skull'))}: +{gg('skull')[1] - rest('skull')[1]:.2f}); chest {f3(gg('chest'))}; blade points " + " ".join(f3(gg(f'stip{i}')) for i in range(4)) + f"; upper claws {f3(gg('claw_right'))} {f3(gg('claw_left'))}; tail's point {f3(gg('sting'))} (rest {f3(rest('sting'))})", gg("skull")[1] - rest("skull")[1] >= 1.8)
    m = sk.fk(sample(C["parry"], PARRY_TICK)); g = lambda lm: blocks(sk.at(m, lm)); uu = np.linspace(0, 1, 41)[:, None]; A1, B1 = g("stip0"), g("stip1")
    PA, PB = (np.vstack([g(a + str(i)) + (g(b + str(i)) - g(a + str(i))) * uu for a, b in (("sc", "smid"), ("smid", "stip"))]) for i in (0, 1)); D = np.linalg.norm(PA[:, None] - PB[None], axis=2); i, j = np.unravel_index(D.argmin(), D.shape); X = (PA[i] + PB[j]) / 2
    say(f"parry: blades cross at tick {PARRY_TICK}", f"{f3(X)} (blades {D.min():.2f} apart there; points {f3(A1)} {f3(B1)})", np.linalg.norm(X - np.array(PARRY_AT)) < 0.35 and D.min() < 0.6)
    # ---- the guard, the charged slash, the impaling thrust
    g = lambda c, t, lm: blocks(sk.at(sk.fk(sample(C[c], t)), lm)); na, act, rec = TIMING["sc"]
    m = sk.fk(sample(C["sguard_a"], STATE["sguard_a"])); gg = lambda lm: blocks(sk.at(m, lm)); uu = np.linspace(0, 1, 41)[:, None]
    PA, PB = (np.vstack([gg(a + str(i)) + (gg(b + str(i)) - gg(a + str(i))) * uu for a, b in (("sc", "smid"), ("smid", "stip"))]) for i in (0, 1)); D = np.linalg.norm(PA[:, None] - PB[None], axis=2); i, j = np.unravel_index(D.argmin(), D.shape)
    say("sguard_a: blades cross", f"{f3((PA[i] + PB[j]) / 2)} ({D.min():.2f} apart); points {f3(gg('stip0'))} {f3(gg('stip1'))}; upper claws {f3(gg('claw_right'))} {f3(gg('claw_left'))}; chest {f3(gg('chest'))}", D.min() < 0.6)
    tips = [g("sc_a", na, f"stip{i}") for i in range(4)]; say("sc tips at the end of sc_a (SC_TIPS)", " ".join(f3(q) for q in tips), max(np.linalg.norm(q - np.array(w)) for q, w in zip(tips, SC_TIPS)) < 0.1)
    for t in (1, 2, 4, 4 + SC_STUCK, 4 + SC_STUCK + 4):
        tips = [g("sc_b", t, f"stip{i}") for i in range(4)]
        say(f"sc tips at b-tick {t}", " ".join(f3(q) for q in tips), t in (1, 4 + SC_STUCK + 4) or all(np.linalg.norm(q - np.array(w)) < 0.15 and 5.0 <= q[2] <= 6.5 for q, w in zip(tips, SC_LAND)))
    na, act, rec = TIMING["sx"]; tips = [g("sx_a", na, f"stip{i}") for i in (2, 3)]
    say("sx tips at the end of sx_a (SX_TELL)", " ".join(f3(q) for q in tips), max(np.linalg.norm(q - np.array(w)) for q, w in zip(tips, SX_TELL)) < 0.1)
    for t in range(act + 1):
        tips = [g("sx_b", t, f"stip{i}") for i in (2, 3)]; say(f"sx tips at active tick {t}", " ".join(f3(q) for q in tips), t < 2 or all(5.6 <= q[2] <= 6.4 and 0.9 <= q[1] <= 1.5 and abs(q[0]) < 0.7 for q in tips))
    path = np.array(sx_path(R)); say("sx_hold victim's path", "  ".join(f"t{t} {f3(path[t])}" for t in (0, 2, 5, 8, 13, 16, 20, 23, 26, 27, 28)), 5.0 <= path[12][1] <= 6.2 and abs(path[12][0]) < 0.3)
    say("sx_hold longest step", f"{np.linalg.norm(np.diff(path, axis=0), axis=1).max():.2f} blocks in a tick; points apart {min(np.linalg.norm(g('sx_hold', t, 'stip2') - g('sx_hold', t, 'stip3')) for t in range(SX_THROW + 1)):.2f}..{max(np.linalg.norm(g('sx_hold', t, 'stip2') - g('sx_hold', t, 'stip3')) for t in range(SX_THROW + 1)):.2f}", True)
    m = sk.fk(sample(C["sx_hold"], SX_BITE)); say(f"sx_hold bite (tick {SX_BITE})", f"snout {f3(blocks(sk.at(m, 'snout')))}  victim {f3(path[SX_BITE])}", np.linalg.norm(blocks(sk.at(m, "snout")) - path[SX_BITE]) < 1.6)
    # ---- S4
    free = _s4_free(L)
    for i, h in enumerate(S4_HITS):
        p0 = blocks(sk.at(sk.fk(sample(C["s4_b"], h + 2)), f"stip{i}")); worst = 0.0
        for t in range(h + 2, free + 1): worst = max(worst, float(np.linalg.norm(blocks(sk.at(sk.fk(sample(C["s4_b"], t)), f"stip{i}")) - p0)))
        d = np.hypot(p0[0] - S4_SPOTS[i][0], p0[2] - S4_SPOTS[i][2])
        say(f"s4 scythe {i} planted at", f"{f3(p0)}  r {math.hypot(p0[0], p0[2]):.2f}  off its spot {d:.2f}  drifts {worst:.3f} until b-tick {free}", d < 0.15 and worst < 0.12 and 4.0 <= math.hypot(p0[0], p0[2]) <= 7.0)
    # ---- S2, S5, collapse
    m = sk.fk(sample(C["s2_b"], 3)); k = [blocks(sk.at(m, f"knuckle_{s}")) for s, _ in SIDES]; w = blocks(sk.at(m, "wrist_right"))
    say("s2 fists land (knuckles)", f"{f3(k[0])} {f3(k[1])}  wrist y {w[1]:.2f}", all(3.0 <= q[2] <= 5.5 and -0.3 < q[1] < 0.6 for q in k))
    lo = min(blocks(sk.at(sk.fk(sample(C["s2_b"], t)), "knuckle_right"))[1] for t in _half(0, 3)); say("s2 fists' lowest", f"{lo:.2f}", lo > -0.4)
    m = sk.fk(sample(C["s8_b"], S8_SLAM + 3)); k = [blocks(sk.at(m, f"knuckle_{s}")) for s, _ in SIDES]
    say("s8 closing slam lands", f"{f3(k[0])} {f3(k[1])} at active tick {S8_SLAM + 3}", all(3.0 <= q[2] <= 5.5 and -0.3 < q[1] < 0.6 for q in k))
    m = sk.fk(sample(C["s5_b"], _bt(L, "s5", OLD["s5"][1] + 8))); sn, sku = blocks(sk.at(m, "snout")), blocks(sk.at(m, "skull"))
    say(f"s5 head lying (b-tick {_bt(L, 's5', OLD['s5'][1] + 8)})", f"skull {f3(sku)} snout {f3(sn)}", sku[1] < 2.0 and sn[1] < 2.0 and sn[2] > 5)
    m = sk.fk(sample(C["collapse_a"], STATE["collapse_a"])); sn, sku = blocks(sk.at(m, "snout")), blocks(sk.at(m, "skull")); md = (blocks(sk.at(m, "hinge")) + sn) / 2
    say("collapse head lying", f"skull {f3(sku)} snout {f3(sn)} middle {f3(md)}", sku[1] < 2.0 and sn[1] < 2.0 and 5.0 <= md[2] <= 7.0)
    for n in ("s1", "s6"):
        m = sk.fk(sample(C[n + "_b"], _bt(L, n, OLD[n][1] + 8))); q = (blocks(sk.at(m, "palm2_right")) + blocks(sk.at(m, "palm2_left"))) / 2; say(f"{n} lower hands hanging", f3(q), q[1] < 2.6)
    for n, hits in (("s1", S1_HITS),):
        for k_, h in enumerate(hits):
            pts = np.array([r[2] for r in TR[n] if h <= r[0] <= h + S1_DANGER[k_]]); say(f"s1 swipe {k_ + 1} claws", f"z {pts[:, 2].min():.1f}..{pts[:, 2].max():.1f}  lowest {pts[:, 1].min():.2f}  x {pts[:, 0].min():.1f}..{pts[:, 0].max():.1f}", pts[:, 1].min() < 1.5 and pts[:, 2].max() > 3.5)
    pts = np.array([r[2] for r in TR["s5"]]); say("s5 snout through the bite", f"y {pts[:, 1].min():.2f}..{pts[:, 1].max():.2f}  z up to {pts[:, 2].max():.2f}", True)
    pts = np.array([(np.array(r[1]) + np.array(r[2])) / 2 for r in TR["s6"]]); say("s6 hands' middle through the grab", f"ends {f3(pts[-1])}; gap {np.linalg.norm(np.array(TR['s6'][-1][1]) - np.array(TR['s6'][-1][2])):.2f}", abs(pts[-1][0]) < 0.3)
    # ---- nothing under the ground or out of sight; scythes clear of the lower arms
    cn = {n: np.hstack((sk.corners(n) * (-1, 1, 1), np.ones((len(sk.corners(n)), 1)))) for n in sk.names if R.bones[n]["cubes"]}
    worst = (0, "", 0); ext = np.zeros(3); step = (0, "", "")
    for n, c in C.items():
        N = int(round(c["animation_length"] * 20)); lo = 9.0; prev = None
        for t in range(N + 1):
            p = sample(c, t); m = sk.fk(p)
            for bn, q in cn.items():
                w = (q @ m[bn].T)[:, :3]; y = w[:, 1].min() / U
                if y < lo: lo, where = y, (bn, t)
                ext = np.maximum(ext, (np.abs(w[:, 0]).max() / U, w[:, 1].max() / U, np.abs(w[:, 2]).max() / U))
            if prev is not None:
                for bn in c["bones"]:
                    if "rotation" in c["bones"][bn] and not isinstance(c["bones"][bn]["rotation"][str(round(t * 0.05, 2))], dict):
                        d = float(np.abs(p[bn] - prev[bn]).max())
                        if d > step[0]: step = (d, n, f"{bn} @ {t}")
            prev = p
        if lo < worst[0]: worst = (lo, n, where)
        if lo < -0.45: say(f"{n}: lowest point", f"{lo:.2f} ({where[0]} @ tick {where[1]})", lo >= -0.6)
    say("lowest point of any clip", f"{worst[0]:.2f} blocks ({worst[1]}: {worst[2]})", worst[0] >= -0.6)
    say("furthest reach of any clip", f"|x| {ext[0]:.1f}  y {ext[1]:.1f}  |z| {ext[2]:.1f} blocks", ext[0] <= 12 and ext[1] <= 14 and ext[2] <= 12)
    say("fastest joint", f"{step[0]:.0f} deg in a tick ({step[1]}: {step[2]})", True)
    def clear(n, which=(0, 1, 2, 3)):
        best = (9.0, 0, 0); c = C[n + "_b"]; N = int(round(c["animation_length"] * 20)); u = np.linspace(0, 1, 6)[:, None]
        for t in _half(0, N):
            m = sk.fk(sample(c, t)); g = lambda lm: sk.at(m, lm)
            arm = np.vstack([g(a) + (g(b) - g(a)) * u for side, _ in SIDES for a, b in ((f"shoulder2_{side}", f"elbow2_{side}"), (f"elbow2_{side}", f"wrist2_{side}"), (f"wrist2_{side}", f"claw2_{side}"))])
            for i in which:
                sc = np.vstack([g(a) + (g(b) - g(a)) * u for a, b in ((f"sb{i}", f"sc{i}"), (f"sc{i}", f"smid{i}"), (f"smid{i}", f"stip{i}"))])
                d = np.linalg.norm(sc[:, None] - arm[None], axis=2).min() / U
                if d < best[0]: best = (d, i, t)
        return best
    for n in ("s4", "s8"):
        d, i, t = clear(n); say(f"{n}: scythes clear of the lower arms", f"nearest {d:.2f} blocks (scythe {i}, b-tick {t})", d > 0.4)
    return rows, bad


SHEET = {"s1": [0, 9, 14, 16, 18, 28, 30, 40, 42, 50], "s1x": [0, 9, 14, 16, 18, 28, 30, 37, 44], "s2": [0, 4, 14, 20, 21.5, 23, 28, 40, 48], "s3": [0, 10, 18, 20, 22, 24, 26, 29, 36],
         "s4": [4, 10, 16, 18, 28, 38, 48, 60, 72, 75], "s5": [0, 10, 16, 18, 21, 26, 30, 45, 52], "s6": [0, 11, 20, 22, 23, 27, 40, 46], "s7": [0, 13, 20, 22, 28, 34, 40, 46, 53, 60],
         "s8": [0, 13, 27, 44, 47, 51, 68, 71, 92, 108, 112, 116, 130, 162], "s6_hold": [0, 4, 7, 12, 19, 22, 24], "s6_throw": [0, 5, 10, 14], "enter": [0, 14, 22, 30, 38, 46, 50, 54, 60],
         "collapse_a": [0, 4, 10, 15, 18, 24], "collapse_b": [0, 4, 8, 12, 16, 20, 24], "phase": [0, 8, 14, 26, 38, 42, 45, 51, 56], "slither": [0, 3, 5, 8, 10, 13, 15, 18],
         "death": [0, 7, 17, 36, 60, 76, 88, 101, 105, 140], "scythe_break": [0, 2, 3, 6, 9, 12, 16, 20],
         "s9": [0, 4, 9, 12, 13, 14, 15, 16, 24, 30], "s10": [0, 6, 13, 18, 20, 21, 24, 36, 44], "s10_hold": [0, 5, 10, 14, 18, 22, 34, 53, 55, 58, 68],
         "dodge_back": [0, 2, 4, 6, 9, 12], "dodge_left": [0, 2, 4, 6, 9, 12], "dodge_right": [0, 2, 4, 6, 9, 12], "s8_roar": [0, 5, 9, 12, 14, 18, 24, 30],
         "sl1": [0, 3, 5, 5.5, 6.5, 8, 9, 11, 16], "sl2": [0, 3, 4, 4.5, 5.5, 7, 8, 10, 15], "sl3": [0, 3, 5, 5.5, 6.5, 8, 9, 11, 17], "sl4": [0, 4, 6, 6.5, 7.5, 9, 10, 12, 21],
         "sguard_a": [0, 2, 4, 6, 8], "sc": [0, 6, 11, 14, 24, 25, 26, 28, 34, 40, 44, 50], "sx": [0, 4, 7, 14, 15, 16, 18, 24, 30, 38], "sx_hold": [0, 2, 5, 8, 13, 16, 20, 22, 24, 26, 28, 30, 38, 46],
         "sl5": [0, 3, 6, 7, 7.5, 8, 9, 11, 13, 19], "sl6": [0, 2, 3, 4, 4.5, 6, 7, 9, 15], "sl7": [0, 5, 8, 9, 10, 11, 12, 13, 14, 16, 25],
         "sspring": [0, 4, 8, 10, 12, 14, 15, 16, 18, 22, 27, 32], "scircle_l": [0, 3, 5, 8, 10, 13, 15, 18], "scircle_r": [0, 3, 5, 8, 10, 13, 15, 18], "srear": [0, 3, 6, 8, 10, 12, 14], "sweave": [0, 3, 5, 8, 10, 13, 15, 18],
         "parry": [0, 1, 2, 3, 4, 5, 7, 10], "flinch": [0, 1, 2, 3, 5, 7, 10], "stagger": [0, 2, 3, 5, 8, 11, 14, 18]}
SHEET_VIEWS = {"s3": ("front", "top"), "s7": ("front", "top"), "slither": ("front", "top"), "s9": ("front", "side", "top"), "s10": ("front", "top"), "s10_hold": ("front", "side", "top"), "sc": ("front", "side", "top"), "sl5": ("front", "top"), "sl7": ("front", "top"), "sspring": ("front", "side", "top"), "scircle_l": ("front", "top"), "scircle_r": ("front", "top"), "sweave": ("front", "side", "top")}
SHEET_SCALE = {"s9": 1.9, "s10": 1.9, "s10_hold": 1.9}


def _one_sheet(n):
    import os
    R, out_dir, size, scale = _CTX; L = lib(R); mv = L.moves[n]; ts = SHEET[n]; lab = []
    if n in OLD or n == "s10_hold": ts = sorted({round(mv.f(t) * 2) / 2 for t in ts})                # (those lists are on the old clock)
    for t in ts:
        if n in IDS: na, act, rec = TIMING[n]; lab.append(f"{n} {t:g}  " + ("wind-up" if t <= na else f"active {t - na:g}" if t <= na + act else f"recovery {t - na - act:g}"))
        else: lab.append(f"{n} {t:g}")
    if n in IDS: poses = [sample(L.clips[n + "_a"], t) if t <= mv.na else sample(L.clips[n + "_b"], t - mv.na) for t in ts]
    else: poses = [sample(L.clips[n], t) for t in ts]
    path = os.path.join(out_dir, f"moves_{n}.png"); sheet(R, poses, lab, path, views=SHEET_VIEWS.get(n, ("front", "side")), size=size, scale=SHEET_SCALE.get(n, scale))
    return path


def sheets(R, out_dir, only=None, size=(300, 300), scale=2.45, jobs=4):
    """A contact sheet a move: frames across the wind-up, the active part and the recovery, two cameras."""
    global _CTX
    L = lib(R); _CTX = (R, out_dir, size, scale); names = [n for n in L.moves if not only or n in only]
    if jobs > 1 and len(names) > 1:
        import multiprocessing as mp
        try:
            with mp.get_context("fork").Pool(jobs) as pool: return pool.map(_one_sheet, names, chunksize=1)
        except (ValueError, OSError): pass
    return [_one_sheet(n) for n in names]


if __name__ == "__main__":
    import sys, os, time, json
    import titans
    out_dir = sys.argv[1]; only = sys.argv[2:] or None; os.makedirs(out_dir, exist_ok=True)
    R = titans.serpent(); t = time.time(); C = clips(R); TR = tracks(R); PT = parts(R); took = time.time() - t
    print(f"{len(C)} clips, tracks and parts in {took:.1f} s")
    for n, c in C.items(): print(f"  {n:14s} {int(round(c['animation_length'] * 20)):4d} ticks  loop={c['loop']!s:19s} {len(c['bones']):3d} bones")
    print("tracks:", ", ".join(f"{k} {len(v)}" for k, v in TR.items()))
    print("checks:"); rows, bad = verify(R)
    print("parts:"); [print(f"  {k:20s} {v}") for k, v in PT.items()]
    print("S9_LAND", S9_LAND, "| S10_HOLD", S10_HOLD, "S10_SQUEEZE", S10_SQUEEZE, "S10_THROW", S10_THROW)
    print("s10_path:", " ".join(f"{t}:({p[0]:.1f},{p[1]:.1f},{p[2]:.1f})" for t, p in enumerate(s10_path(R)) if t % 3 == 0 or t == S10_THROW))
    print("TIMING", TIMING); print("S1_HITS", S1_HITS, "S1_DANGER", S1_DANGER, "| S4_HITS", S4_HITS, "| S8_HITS", S8_HITS, "| PARRY_AT", PARRY_AT, "PARRY_TICK", PARRY_TICK, "| SL3_AT", SL3_AT, "SL4_AT", SL4_AT)
    print("SSPRING_TRAVEL", SSPRING_TRAVEL, "SSPRING_AT", SSPRING_AT)
    print("SL6_AT", SL6_AT, "| SL7_HITS", SL7_HITS, "SL7_R", SL7_R, "SL7_Y", SL7_Y)
    print("SC_TIPS", SC_TIPS, "SC_LAND", SC_LAND, "SC_STUCK", SC_STUCK, "| SX_TELL", SX_TELL, "SX_CATCH", SX_CATCH, "SX_HOLD", SX_HOLD, "SX_BITE", SX_BITE, "SX_THROW", SX_THROW)
    print("sx_path:", " ".join(f"{t}:({p[0]:.1f},{p[1]:.1f},{p[2]:.1f})" for t, p in enumerate(sx_path(R)) if t % 2 == 0))
    print("S4_SPOTS", S4_SPOTS, "| S6_GRIP", S6_GRIP, "S6_HELD", S6_HELD, "| S7_FAN", S7_FAN, "| S8_SLAM", S8_SLAM)
    with open(os.path.join(out_dir, "serpent_moves_table.txt"), "w") as f:
        for name, v, ok in rows: f.write(f"{'ok  ' if ok else 'FAIL'} {name:34s} {v}\n")
    if "--no-sheets" not in sys.argv:
        R.build("geometry.bw.coil_sovereign", os.path.join(out_dir, "serpent_moves_tex.png"))
        only = [x for x in (only or []) if not x.startswith("--")] or None
        for p in sheets(R, out_dir, only): print("wrote", p)
    print("FAILED: " + ", ".join(bad) if bad else "all checks pass")
